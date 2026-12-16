# Sunset Stereo port-1338 animation overlay

This branch contains the animation patch, not the compiled game or its math books.
Apply `index.html` and the runtime files under `design/` to the existing
`sunset-stereo-redesign` static distribution. Keep its `assets/`, `vps/`,
Spine player and atlas/texture, fonts and other design assets in place.

- **Beach:** `design/cartoon/beach-motion.js` places separate palm crowns,
  foreground bushes and clouds over a generated beach plate. CSS sways the
  foliage around its roots, drifts the clouds and animates the sun's reflection.
  A still of the same scene is the reduced-motion and load fallback.
  Rebuild the plate, sprites and placement data with
  `python design/cartoon/build-generated-beach.py /path/to/generated-assets`
  (Pillow, NumPy and OpenCV). The directory must contain
  `plate2-gen.png`, `palm-west-gen.png`, `palm-east-gen.png`,
  `bush-big-gen.png`, `bush-small-gen.png` and `clouds-blue-gen.png`.
- **Spine:** `python design/baba/build-replacement.py /path/to/illustration.png`
  rebuilds the replacement character's weighted mesh, atlas and three clips
  (Pillow, NumPy and OpenCV). The shipped runtime remains Spine Web Player 3.8.
  The previous character rig and its timeline builder remain available.
- **Coins:** `art/sunset-coin.blend` has the double-sided token and its 24-frame
  flip. To recreate the atlas, run
  `blender -b -P design/cartoon/render-coins.py -- /path/to/output` (the output
  directory must exist), then
  `python design/cartoon/pack-coins.py /path/to/output`.

The browser smoke check in `checks/check-sunset.py` uses Playwright and
Chromium. Set `SUNSET_BOOKS` to the existing deployment's local `vps/` directory
and `CHROMIUM_EXECUTABLE` if using system Chromium. Run
`python checks/check-sunset.py http://localhost:1338 /path/to/screenshots`.
It routes existing books into the native replay UI locally in the browser;
no live bet, server-side replay data, wallet or math is changed.
