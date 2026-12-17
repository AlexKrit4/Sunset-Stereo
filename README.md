# Sunset Stereo

Frontend and visual layer of the Sunset Stereo slot for Stake Engine.

## Contents

- `assets/` — compiled Svelte/PixiJS frontend
- `design/` — cartoon UI, bonus scenes and animated character
- `tools/` — helper scripts and visual references
- `dl/` — frontend release archives
- `compose.yaml`, `nginx.conf` — local preview server on port 1338
- `index.html` — preview entry point
- `AGENTS.md` — working constraints for the project

Math is intentionally not included in this repository: the `vps/` book pools and `Sunset-Stereo-math.zip` are kept outside Git.

## Local preview

```bash
docker compose up -d
```

Open `http://localhost:1338`.
