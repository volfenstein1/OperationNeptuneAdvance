"""Build the DOS playfield, handheld interface and AdLib audio."""
import argparse
import json
from pathlib import Path
import shutil

from PIL import Image, ImageDraw
from dos_assets import prepare

ROOT = Path(__file__).resolve().parents[1] / "generated"
SPRITES = ("ff00ff", "111827", "21324a", "3e5e70", "81acb8", "d7fbf2",
           "8f421f", "cd702e", "f7af43", "ffdf82", "754466", "b76781",
           "ed9d9c", "316b6c", "56a58f", "a8dac0")


def indexed(size, colors, fill=0):
    image = Image.new("P", size, fill)
    palette = bytes.fromhex("".join(colors))
    image.putpalette(palette + bytes(768 - len(palette)))
    return image


def save_graphics(name, image, kind, **settings):
    stem = ROOT / "graphics" / name
    image.save(stem.with_suffix(".bmp"))
    stem.with_suffix(".json").write_text(json.dumps({
        "type": kind, "bpp_mode": "bpp_4", "colors_count": 16,
        "compression": "none" if kind == "sprite" else "auto", **settings
    }) + "\n")


def plot_questions():
    # Coordinates use the same centered 256-pixel map as the console.
    # The axes are labelled with the cartridge font at runtime.
    for name in ("toxicity", "power"):
        image = indexed((256, 256), SPRITES, 1)
        draw = ImageDraw.Draw(image)
        draw.rounded_rectangle((13, 54, 242, 201), radius=7, fill=2, outline=14, width=2)
        draw.rectangle((34, 80, 136, 140), 1)
        draw.rectangle((147, 109, 233, 137), 1)
        if name == "toxicity":
            # Yesterday and today in the recorded Dragon Reef 2 graph.
            for y in range(80, 141, 15):
                draw.line((34, y, 136, y), 3)
            for x, ppm, color in ((61, 1500, 8), (112, 1000, 12)):
                draw.rectangle((x-12, 140-ppm*60//2000, x+12, 139), color)
        else:
            for x in range(38, 135, 12):
                draw.line((x, 80, x, 140), 3)
            for y in range(80, 141, 12):
                draw.line((38, y, 134, y), 3)
            points = [(38+6*energy, 140-speed*12//5)
                      for energy, speed in ((0, 0), (1, 5), (2, 10), (4, 15), (8, 20), (16, 25))]
            draw.line(points, 8)
            for x, y in points[1:]:
                draw.rectangle((x-1, y-1, x+1, y+1), 9)
        save_graphics(name + "_plot", image, "regular_bg")


def build(butano):
    for folder in ("data", "graphics"):
        (ROOT / folder).mkdir(parents=True, exist_ok=True)
    prepare(ROOT)
    plot_questions()
    from presentation import build as build_panels
    build_panels(ROOT, save_graphics)
    for extension in ("bmp", "json"):
        name = "common_variable_8x8_font." + extension
        shutil.copyfile(butano / "common" / "graphics" / name, ROOT / "graphics" / name)

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("butano", type=Path, help="Butano repository root")
    build(parser.parse_args().butano)
