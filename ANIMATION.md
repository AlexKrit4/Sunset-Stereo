# Sunset Stereo port-1338 animation overlay

This branch contains the animation patch, not the compiled game or its math books.
Apply `index.html` and the runtime files under `design/` to the existing
`sunset-stereo-redesign` static distribution. Keep its `assets/`, `vps/`,
Spine player and atlas/texture, fonts and other design assets in place.

- **Beach:** `design/cartoon/beach-motion.js` registers cropped transparent PNGs
  against a repainted plate at their original coordinates. CSS rotates palm
  fronds independently at their attachment points, drifts three cloud banks
  at different speeds, and moves the foam and glints in the sun's reflection.
  The original art is the fallback for reduced motion or failed loads.
  Rebuild the plate, sprites and placement data with
  `python design/cartoon/build-beach-layers.py /path/to/beach-scene6.jpg`
  (Pillow, NumPy, OpenCV and SciPy).
- **Spine:** `design/baba/build-timelines.py` applies the authored timelines to
  `baba.json`. The shipped runtime remains Spine Web Player 3.8.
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
