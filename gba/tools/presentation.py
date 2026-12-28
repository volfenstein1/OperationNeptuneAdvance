"""Convert the DOSBox instrument crops to 4-bit Butano panels."""

import re
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ART = Path(__file__).resolve().parents[1] / "presentation"
BLACK, NAVY, GRAY, RIM, CYAN = "#000000", "#000040", "#383838", "#888888", "#00fafa"


def indexed(image, count=15):
    # Reserve palette entry zero for transparency, including on Pillow
    # versions that trim unused entries when remapping indexed images.
    q = image.quantize(count, dither=Image.Dither.NONE)
    out = Image.frombytes("P", q.size, bytes(i + 1 for i in q.tobytes()))
    out.putpalette(([255, 0, 255] + q.getpalette() + [0] * 768)[:768])
    return out


def paint():
    return Image.new("RGB", (240, 160), GRAY)


def recess(d, box, color=BLACK):
    x, y, r, b = box
    d.rectangle(box, color)
    d.line((x, b, x, y, r, y), BLACK, 2)
    d.line((x, b, r, b, r, y), RIM)
    d.line((x + 1, b - 1, r - 1, b - 1, r - 1, y + 1), "#606060")


def panel():
    im = paint()
    d = ImageDraw.Draw(im)
    recess(d, (4, 4, 235, 27), NAVY)
    recess(d, (4, 30, 235, 145))
    for x in (10, 229):
        for y in (15, 152):
            d.ellipse((x - 2, y - 2, x + 2, y + 2), "#606060", outline=BLACK)
            d.line((x - 1, y + 1, x + 1, y - 1), RIM)
    return im


def split(left):
    im = paint()
    im.paste(left, (0, 0))
    d = ImageDraw.Draw(im)
    recess(d, (160, 0, 239, 143))
    recess(d, (0, 144, 239, 159), NAVY)
    return im


def instrument_image(left):
    """Project the native monitor into the same palette as the handheld frame."""
    out = Image.new("RGB", (256, 256))
    out.paste(split(left.convert("RGB")), (8, 48))
    return indexed(out).crop((8, 48, 168, 192))


def keypad_legends(draw):
    # Pre-render the 16 large keys once. Painting them on every D-pad press
    # delayed the return to the speed question by a frame on the GBA.
    src = ART.parent / "src"
    table = (src / "ui.cpp").read_text().split("letters[][5] = {")[1].split("};")[0]
    font = re.findall(r"{([0-9,]*)}", table)
    keys = (src / "calculator.h").read_text().split('char keys[] = "')[1][:16]
    assert len(font) == 95 and len(keys) == 16
    for i, key in enumerate(keys):
        columns = [int(c) for c in font[ord(key) - 32].split(",")]
        x = 121 + i % 4 * 31 - (5 if key.isdigit() else len(columns))
        y = 36 + i // 4 * 22
        color = "#50f0f8" if key in "+-x/=" else "#f8d030"
        for dx, bits in enumerate(columns):
            for dy in range(8):
                if bits & (1 << dy):
                    a, b = x + 2*dx, y + 2*dy
                    draw.rectangle((a, b, a+1, b+1), color)


def build(root, save):
    def bg(name, im):
        # One color bank is free alongside even the largest scrolling rooms.
        out = Image.new("RGB", (256, 256))
        out.paste(im, (8, 48))
        save(name, indexed(out), "regular_bg")

    bg("console", panel())
    # Retain the original ocean and logo without the PC keyboard legend.
    logo = Image.open(ART / "logo.png").convert("RGB")
    title = logo.crop((20, 18, 300, 148)).resize((240, 112), Image.Resampling.NEAREST)
    sky = logo.crop((0, 148, 320, 168)).resize((240, 160), Image.Resampling.NEAREST)
    sky.paste(title)
    brief = Image.open(ART / "brief.png").convert("RGB").crop((40, 20, 280, 180))
    d = ImageDraw.Draw(brief)
    d.rounded_rectangle(
        (9, 15, 230, 141), radius=4, fill="#003365", outline="#00cfff", width=2
    )
    brief.paste(sky.crop((0, 143, 240, 160)), (0, 143))
    for name, image in [("title_sea", sky), ("brief_sea", brief)]:
        out = Image.new("RGB", (256, 256))
        out.paste(image, (8, 48))
        dest = root / "graphics" / name
        indexed(out, 239).save(dest.with_suffix(".bmp"))
        dest.with_suffix(".json").write_text(
            '{"type":"regular_bg","bpp_mode":"bpp_8","colors_count":240,"compression":"none"}\n'
        )

    im = panel()
    ship = Image.open(ART / "ship.png").convert("RGB")
    d = ImageDraw.Draw(im)
    d.rectangle((5, 5, 234, 68), NAVY)
    im.paste(
        ship.crop((10, 24, 150, 136)).resize((80, 64), Image.Resampling.NEAREST),
        (80, 5),
    )
    bg("debrief", im)

    dot = Image.new("P", (8, 8))
    dot.putpalette([255, 0, 255, 245, 0, 0] + [0] * 762)
    ImageDraw.Draw(dot).rectangle((3, 3, 4, 4), 1)
    save("trail_dot", dot, "sprite", height=8)
    im = panel()
    d = ImageDraw.Draw(im)
    recess(d, (7, 6, 232, 26))
    recess(d, (8, 32, 101, 53), "#00152a")
    for i in range(22):
        if i < 16:
            x, y, w = 106 + 31 * (i % 4), 32 + 22 * (i // 4), 29
        else:
            x, y, w = 9 + 47 * (i % 2), 54 + 22 * ((i - 16) // 2), 45
        recess(d, (x, y, x + w, y + 20), "#151515")
        d.line((x + 2, y + 2, x + w - 2, y + 2), "#484848")
    recess(d, (8, 122, 231, 140), NAVY)
    recess(d, (0, 143, 239, 159), NAVY)
    keypad_legends(d)
    bg("keypad", im)

    im = panel()
    d = ImageDraw.Draw(im)
    for i in range(10):
        x, y = 28 + 96 * (i // 5), 26 + 12 * (i % 5)
        recess(d, (x, y, x + 88, y + 11), "#003868")
    bg("ballast", im)

    im = Image.open(ART / "station.png").convert("RGB")
    d = ImageDraw.Draw(im)
    # Cut the printed sample labels out of the ring. The live numbers
    # follow the current family and physical rotation in both campaigns.
    for y in range(16, 124):
        for x in range(12, 148):
            if min(im.getpixel((x, y))) >= 155 and not (
                70 <= x <= 90 and 53 <= y <= 80
            ):
                outer = ((x - 80) / 45) ** 2 + ((y - 69) / 38) ** 2 > 1
                im.putpixel((x, y), (101,) * 3 if outer else (134,) * 3)
    # The bright pointer must remain visible against the grey wheel.
    d.polygon(
        [(80, 55), (73, 62), (77, 62), (77, 66), (83, 66), (83, 62), (87, 62)], CYAN
    )
    bg("wheel", split(im))
    # The center ring is fixed. Its labels are the eight equation terms
    # of each DOS family, independently of the rotating answer slots.
    from education import dial_strings, program

    marks = dial_strings(program(), 0x2145)
    glyphs = dict(
        zip(
            "0123456789./",
            (
                "75557",
                "26227",
                "71747",
                "71717",
                "55711",
                "74717",
                "74757",
                "71111",
                "75757",
                "75717",
                "00002",
                "11244",
            ),
            strict=True,
        )
    )
    positions = [
        (80, 42),
        (103, 51),
        (112, 69),
        (103, 87),
        (80, 96),
        (57, 87),
        (48, 69),
        (57, 51),
    ]
    for family, labels in enumerate(marks):
        wheel = im.copy()
        for (cx, cy), label in zip(positions, labels, strict=True):
            for k, char in enumerate(label):
                for j, bits in enumerate(glyphs[char]):
                    for bit in range(3):
                        if int(bits) & (4 >> bit):
                            wheel.putpixel(
                                (cx - len(label) * 2 + 4 * k + bit, cy - 2 + j),
                                (255, 255, 255),
                            )
        bg(f"wheel_{family}", split(wheel))
    with (root / "instruments.h").open("w") as f:
        for family in range(12):
            print(f'#include "bn_regular_bg_items_wheel_{family}.h"', file=f)
        print(
            "namespace reef { inline constexpr const bn::regular_bg_item* wheels[] = {",
            file=f,
        )
        for family in range(12):
            print(f"&bn::regular_bg_items::wheel_{family},", file=f)
        print("}; }", file=f)
    for name in ("v15", "e15", "intro"):
        shutil.copyfile(ART / (name + ".bin"), root / "data" / (name + ".bin"))
