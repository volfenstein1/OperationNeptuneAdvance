"""Account for DOS story records and compare every delivered dispatch with mGBA."""

import subprocess
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from guidance_check import WHITE, check_body, pixels, width
from inspect_dos import DOS, blocks, load_dos
from PIL import Image
from readers import script
from scenarios import ROM, ROOT
from voyage import OUT
from voyage_video import snapshot


def story_text(raw):
    return [r[2:-1].replace(b"\x0c", b"~").decode("ascii") for r in blocks(raw, 2) if r[:2] == b"S\0"]


def check_dispatch(image, lines):
    expected = {
        point
        for i, text in enumerate(lines)
        for point in pixels(text, 120 - (sum(width(c) for c in text) - 1) // 2, 45 + 9 * i)
    }
    actual = {
        (x, y)
        for x in range(12, 228)
        for y in range(43, 102)
        if tuple(c >> 3 for c in image.getpixel((x, y))) == WHITE
    }
    assert expected == actual, (lines, len(expected - actual), len(actual - expected))


def verify():
    common, _, puzzles = load_dos(DOS)
    cartridge = ROM.read_bytes()
    digest = sha256(cartridge).hexdigest()
    symbols = subprocess.check_output(["nm", ROM.with_suffix(".elf")], text=True).splitlines()
    (first,) = (int(s.split()[0], 16) - 0x08000000 for s in symbols if s.endswith(" R story_bin"))
    pages = []
    for page in range(45):
        start = first + 288 * page
        body = cartridge[start : start + 288]
        assert len(body) == 288
        pages.append([body[i : i + 32].rstrip(b"\0").decode("ascii") for i in range(0, 288, 32) if body[i]])

    def compare(bank, start, count, stride=1, rows=9):
        records = story_text(bank)
        assert len(records) == count
        for i, text in enumerate(records):
            # The surface-ship heading is part of the GBA frame. A and
            # Start replace the original ENTER instruction.
            if start == 42:
                text = text.removeprefix("Surface Ship Message:\n").removesuffix("Press ENTER to continue.")
            group = pages[start + stride * i : start + stride * (i + 1)]
            assert all(0 < len(p) <= rows for p in group)
            # A DOS hyphen may coincide with a line break (high-tech).
            body = "\n".join(line for p in group for line in p).replace("-\n", "-")
            assert body.split() == text.split(), (i, text)

    compare(common[14], 0, 6, rows=4)
    compare(common[15], 6, 3, stride=2, rows=6)
    compare(puzzles[211], 12, 30, rows=6)
    compare(puzzles[220], 42, 3, rows=5)
    print(
        "All 45 story pages account for six radar alerts, three briefings, 30 dispatches and three Voyager closing messages."
    )
    for i in range(30):
        prefix = "v" if i < 15 else "e"
        folder = OUT / f"{prefix}{i % 15:02}"
        assert (folder / "rom.sha256").read_text().strip() == digest
        events = (folder / "gba.events").read_text().splitlines()
        (index,) = (j for j, s in enumerate(events) if s.split()[1] == "delivered")
        check_dispatch(snapshot(folder, index, False), pages[12 + i])
    # The partial-cargo replay leaves one pickup in Dragon Reef room ten.
    with Image.open(ROOT / "build/playthrough/missing.png") as screen:
        check_body(screen.convert("RGB"), script(puzzles)[2][0], 32, 78)
    print("All 30 automatic dispatches and the incomplete-cargo warning matched the expected pixels.")


if __name__ == "__main__":
    verify()
