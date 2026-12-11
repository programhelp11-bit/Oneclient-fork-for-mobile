#!/usr/bin/env python3
"""Modrinth modpack + GitHub release sync helper (stdlib only).

Reads sync/sources.json, downloads the latest .mrpack from Modrinth,
verifies sha512 hashes, extracts mods/overrides into build/profile and
writes sync/lock/manifest.lock.json.
"""
import hashlib
import json
import pathlib
import sys
import urllib.parse
import urllib.request
import zipfile

UA = {"User-Agent": "oneclient-mobile-sync/0.1"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "profile"


def get_json(url):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)


def download(url, dest, sha512=None):
    dest.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=120) as r:
        data = r.read()
    if sha512 and hashlib.sha512(data).hexdigest() != sha512:
        raise RuntimeError(f"Hash mismatch: {dest.name}")
    dest.write_bytes(data)


def latest_mrpack(cfg):
    q = urllib.parse.urlencode({
        "game_versions": json.dumps([cfg["game_version"]]),
        "loaders": json.dumps([cfg["loader"]]),
    })
    url = f"https://api.modrinth.com/v2/project/{cfg['modrinth_project']}/version?{q}"
    versions = get_json(url)
    if not versions:
        sys.exit("No matching Modrinth version found")
    v = versions[0]
    f = next((f for f in v["files"] if f.get("primary")), v["files"][0])
    return v["version_number"], f


def is_blocked(path, blocklist):
    name = pathlib.PurePosixPath(path).name.lower()
    return any(b.lower() in name for b in blocklist)


def sync_modpack(cfg):
    ver, f = latest_mrpack(cfg)
    pack = ROOT / "build" / "pack.mrpack"
    download(f["url"], pack, f["hashes"].get("sha512"))
    blocklist = cfg.get("mobile_blocklist", [])
    lock = {"pack_version": ver, "files": [], "skipped": []}
    with zipfile.ZipFile(pack) as z:
        index = json.loads(z.read("modrinth.index.json"))
        for e in index["files"]:
            if e.get("env", {}).get("client") == "unsupported":
                continue  # server-only
            if is_blocked(e["path"], blocklist):
                lock["skipped"].append(e["path"])
                continue
            download(e["downloads"][0], OUT / e["path"], e["hashes"]["sha512"])
            lock["files"].append(e["path"])
        for name in z.namelist():
            for prefix in ("overrides/", "client-overrides/"):
                if name.startswith(prefix) and not name.endswith("/"):
                    dest = OUT / name[len(prefix):]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(name))
    return lock


def sync_github(repo):
    rel = get_json(f"https://api.github.com/repos/{repo}/releases/latest")
    for a in rel.get("assets", []):
        if a["name"].endswith(".jar"):
            download(a["browser_download_url"], OUT / "mods" / a["name"])
    return rel["tag_name"]


def main():
    cfg = json.loads((ROOT / "sync" / "sources.json").read_text())
    if "<" in json.dumps(cfg):
        sys.exit("Fill in sync/sources.json first (placeholders still present).")
    lock = sync_modpack(cfg)
    lock["github"] = {r: sync_github(r) for r in cfg["github_repos"]}
    lock_dir = ROOT / "sync" / "lock"
    lock_dir.mkdir(parents=True, exist_ok=True)
    (lock_dir / "manifest.lock.json").write_text(json.dumps(lock, indent=2))
    print("Sync done:", lock["pack_version"], f"({len(lock['files'])} mods)")


if __name__ == "__main__":
    main()
