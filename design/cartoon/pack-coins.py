from pathlib import Path
import sys

from PIL import Image

directory = Path(sys.argv[1])
atlas = Image.new("RGBA", (96 * 6, 96 * 4))
for index in range(24):
    with Image.open(directory / f"coin-{index + 1:04}.png") as frame:
        atlas.paste(frame, (index % 6 * 96, index // 6 * 96))
atlas.save(Path(__file__).with_name("sunset-coins.webp"), lossless=True)
