# OneClient Mobile (fork for Android)

Mobile Minecraft Java Edition client for Android: customized PojavLauncher + Fabric,
based on the official OneClient Modrinth modpack and GitHub repositories.

## Layout

```
android-launcher/   PojavLauncher fork (UI theme, auto-profile, default.json touch layout)
client-layer/       Fabric mod: draggable HUD modules, touch ClickGUI
sync/               Modrinth + GitHub sync tooling
  sources.json      official project slug, MC version, repos, mobile blocklist
  sync.py           downloads .mrpack, verifies sha512, writes manifest.lock.json
scripts/            build helpers
```

## Setup

1. Fill in `sync/sources.json` with the official Modrinth slug, MC version and GitHub repos.
2. Run `python3 sync/sync.py` -> output in `build/profile/`.
3. Mods that do not work on Android (shaders, native-lib mods) go into `mobile_blocklist`.

## Status

- [x] sync helper
- [x] HUD module base + drag manager
- [ ] Fabric render hook (needs target MC version)
- [ ] Touch ClickGUI
- [ ] default.json touch layout
- [ ] PojavLauncher fork wiring

## Renderer notes

- GL4ES: most compatible, weak with Sodium-style mods
- Zink (Vulkan): faster on modern phones, driver dependent
- VirGL: least stable, fallback only

Check the upstream licenses before redistributing any assets or code.
