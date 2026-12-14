"""Extract the dial from a 1920 x 1080 desktop capture for the project README."""
from pathlib import Path
import sys
from PIL import Image

with Image.open(sys.argv[1]) as screen:
    scale = screen.height / 1080
    box = tuple(round(value * scale) for value in (558, 96, 1352, 1040))
    if box[2] > screen.width:
        raise ValueError('The capture does not include the entire dial')
    panel = screen.crop(box)
    panel.thumbnail((684, 814), Image.Resampling.LANCZOS)
    panel.save(Path(__file__).with_name('preview.webp'), quality=94)
