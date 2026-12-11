#!/usr/bin/env python3
"""OneClient bundle sync helper (stdlib only).

Primary source: the same catalog the official OneLauncher uses
  {meta_url_base}/oneclient/bundles/{channel}/metadata.json
  -> {"versions": {mc: {loader: [{"path", "sha1"}]}}}
Each entry is a zip ("polymrpack") holding modrinth.index.json plus overrides.

Fallback: latest .mrpack of a Modrinth project (mode "modrinth").
Output: build/profile/ and sync/lock/manifest.lock.json
"""
import hashlib
import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request
import zipfile

UA = {"User-Agent": "oneclient-mobile-sync/0.2"}
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "build" / "profile"
BUILD = ROOT / "build"


def fetch(url):
    headers = dict(UA)
    token = os.environ.get("GITHUB_TOKEN")
    if token and "api.github.com" in url:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=120) as r:
        return r.read()


def get_json(url):
    return json.loads(fetch(url))


def check_hashes(data, hashes, name):
    for algo in ("sha512", "sha1"):
        want = (hashes or {}).get(algo)
        if want:
            if hashlib.new(algo, data).hexdigest() != want:
                raise RuntimeError(f"{algo} mismatch: {name}")
            return


def download(url, dest, hashes=None):
    data = fetch(url)
    check_hashes(data, hashes, dest.name)
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_bytes(data)


def is_blocked(path, blocklist):
    name = pathlib.PurePosixPath(path).name.lower()
    return any(b.lower() in name for b in blocklist)


def install_archive(pack, cfg, lock):
    """Install files from a modrinth.index.json style archive."""
    blocklist = cfg.get("mobile_blocklist", [])
    with zipfile.ZipFile(pack) as z:
        index = json.loads(z.read("modrinth.index.json"))
        lock["pack_name"] = index.get("name")
        lock["pack_version_id"] = index.get("versionId")
        lock["dependencies"] = index.get("dependencies", {})
        for e in index.get("files", []):
            if e.get("env", {}).get("client") == "unsupported":
                continue
            if "enabled" in e and not e["enabled"] and not cfg.get("include_optional"):
                lock["optional_skipped"].append(e["path"])
                continue
            if is_blocked(e["path"], blocklist):
                lock["blocked"].append(e["path"])
                continue
            if not e.get("downloads"):
                lock["no_download_url"].append(e["path"])
                continue
            download(e["downloads"][0], OUT / e["path"], e.get("hashes"))
            lock["files"].append(e["path"])
        for name in z.namelist():
            for prefix in ("overrides/", "client-overrides/"):
                if name.startswith(prefix) and not name.endswith("/"):
                    dest = OUT / name[len(prefix):]
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(z.read(name))


def sync_bundles(cfg, lock):
    base = cfg["meta_url_base"].rstrip("/")
    meta = get_json(f"{base}/oneclient/bundles/{cfg['channel']}/metadata.json")
    entries = meta["versions"].get(cfg["game_version"], {}).get(cfg["loader"], [])
    if not entries:
        avail = {v: sorted(l) for v, l in meta["versions"].items()}
        sys.exit(f"No bundles for {cfg['game_version']}/{cfg['loader']}. Available: {avail}")
    lock["bundles"] = []
    for entry in entries:
        pack = BUILD / "bundles" / pathlib.PurePosixPath(entry["path"]).name
        download(base + entry["path"], pack, {"sha1": entry["sha1"]})
        install_archive(pack, cfg, lock)
        lock["bundles"].append(entry["path"])


def sync_modrinth(cfg, lock):
    fb = cfg["modrinth_fallback"]
    q = urllib.parse.urlencode({
        "game_versions": json.dumps([cfg["game_version"]]),
        "loaders": json.dumps([fb["loader"]]),
    })
    versions = get_json(f"https://api.modrinth.com/v2/project/{fb['project']}/version?{q}")
    if not versions:
        sys.exit("No matching Modrinth version found")
    f = next((f for f in versions[0]["files"] if f.get("primary")), versions[0]["files"][0])
    pack = BUILD / "pack.mrpack"
    download(f["url"], pack, f["hashes"])
    install_archive(pack, cfg, lock)
    lock["modrinth_version"] = versions[0]["version_number"]


def sync_github(repo):
    rel = get_json(f"https://api.github.com/repos/{repo}/releases/latest")
    return {"tag": rel["tag_name"], "assets": [a["name"] for a in rel.get("assets", [])]}


def main():
    cfg = json.loads((ROOT / "sync" / "sources.json").read_text())
    lock = {"mode": cfg["mode"], "game_version": cfg["game_version"], "files": [],
            "optional_skipped": [], "blocked": [], "no_download_url": []}
    (sync_bundles if cfg["mode"] == "bundles" else sync_modrinth)(cfg, lock)
    lock["github"] = {}
    for r in cfg.get("github_repos", []):
        try:
            lock["github"][r] = sync_github(r)
        except Exception as exc:  # informational only, must not fail the build
            lock["github"][r] = {"error": str(exc)}
    lock_dir = ROOT / "sync" / "lock"
    lock_dir.mkdir(parents=True, exist_ok=True)
    (lock_dir / "manifest.lock.json").write_text(json.dumps(lock, indent=2))
    print(f"Sync done: {len(lock['files'])} files, {len(lock['optional_skipped'])} optional skipped")


if __name__ == "__main__":
    main()
