"""Build review sheets from verified calculator recordings at 2x nearest-neighbor scale."""

from hashlib import sha256

from calculator_check import BASE, DOS, ROM, TAPE
from PIL import Image, ImageDraw
from video import DIM, GOLD, LIGHT, MINT, font
from voyage_video import snapshot


def frame(folder, tag):
    original = folder == DOS
    events = (folder / ("dos.events" if original else "gba.events")).read_text().splitlines()
    (index,) = (i for i, line in enumerate(events) if line.split()[1] == tag)
    shot = snapshot(folder, index, original)
    return shot.resize((shot.width * 2, shot.height * 2), Image.Resampling.NEAREST)


def gallery():
    assert (BASE / "rom.sha256").read_text().strip() == sha256(ROM.read_bytes()).hexdigest()
    gba = BASE / "e10"
    samples = (
        ("Memory", "Store 16.97, clear, then multiply 9 by the recalled value.", "12.3+4.67=SCC9xR="),
        ("Mixed numbers", "Add 1/6 to 2 1/3. Both calculators show 2 1/2.", "2F1/3+F1/6="),
        ("Division by zero", "The warning leaves oxygen and the answer unchanged.", "CC1/0="),
    )
    out = Image.new("RGB", (1192, 56 + len(samples) * 490), "#081422")
    draw = ImageDraw.Draw(out)
    draw.text((24, 14), "DOS", fill=MINT, font=font(22))
    draw.text((688, 14), "GAME BOY ADVANCE", fill=GOLD, font=font(22))
    for i, (title, note, keys) in enumerate(samples):
        tag = f"k{TAPE.index(keys) + len(keys)}"
        y = 56 + i * 490
        draw.line((24, y, 1168, y), "#25425a", 2)
        draw.text((24, y + 14), title, fill=LIGHT, font=font(24))
        draw.text((285, y + 16), note, fill=DIM, font=font(21))
        out.paste(frame(DOS, tag), (24, y + 60))
        out.paste(frame(gba, tag), (688, y + 100))
    out.save(BASE / "calculator-dos.png")

    samples = (
        ("Read the ship’s question", "message"),
        ("Check the starting speed", "entry"),
        ("Press Select, then 4 + 3 Frac 3 / 4", f"k{TAPE.index('4+3F3/4') + 7}"),
        ("Choose x 4 = to finish the calculation", f"k{len(TAPE) - 1}"),
        ("Press Start to copy 19", "copied"),
        ("Press Start again to submit", "accepted"),
    )
    out = Image.new("RGB", (1032, 3 * 390 + 12), "#081422")
    draw = ImageDraw.Draw(out)
    for i, (title, tag) in enumerate(samples):
        x, y = 24 + (i % 2) * 504, (i // 2) * 390
        draw.text((x, y + 16), f"0{i + 1}", fill=MINT, font=font(22, "IBM Plex Mono"))
        draw.text((x + 44, y + 15), title, fill=LIGHT, font=font(22))
        out.paste(frame(gba, tag), (x, y + 52))
    out.save(BASE / "calculator.png")


if __name__ == "__main__":
    gallery()
