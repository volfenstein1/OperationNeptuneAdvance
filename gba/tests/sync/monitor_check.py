"""Exercise every monitor, retry and solution in an isolated release-ROM replay."""

import re
import subprocess
import sys
from hashlib import sha256

import explanation_check
from guidance_check import FONT, width
from PIL import Image
from record import offsets
from scenarios import HERE, ROM, ROOT
from voyage import controls
from voyage_video import snapshot

sys.path.insert(0, str(ROOT / "tools"))
from inspect_dos import DOS, load_dos
from instruments import indexed_panels
from question_banks import decode, rows

OUT = ROOT / "build/education/monitors"
WHITE, GOLD, ICE = (31, 31, 31), (31, 26, 6), (18, 24, 28)
SHIFT = bytes(i >> 3 for i in range(256))


def capture(cards):
    OUT.mkdir(parents=True, exist_ok=True)
    layout = offsets()
    (OUT / "offsets.h").write_text(
        "".join(f"#define {k} {v}\n" for k, v in layout.items())
    )
    subprocess.run(
        [
            "cc",
            "-DENABLE_DIRECTORIES",
            "-DNEPTUNE_MONITOR_TEST",
            "-I",
            OUT,
            HERE / "gba_probe.c",
            "-lmgba",
            "-o",
            OUT / "sweep",
        ],
        check=True,
    )
    symbols = subprocess.check_output(["nm", "-SC", ROM.with_suffix(".elf")], text=True)
    start, length = re.findall(
        r"^(\w+) (\w+) \w reef::bank_lessons$", symbols, re.MULTILINE
    )[0]
    stride, extra = divmod(int(length, 16), len(cards))
    assert not extra and stride > 0
    commands = [
        f"{int(start, 16) + i * stride:x} {b} {r} {int(card[4] == 0)}\n"
        for i, ((b, r), card) in enumerate(cards.items())
    ]
    (OUT / "sweep.txt").write_text("".join(commands))
    # Room 80 occupies 20 tile blocks, the largest playfield in either campaign.
    # Run through the first question normally and snapshot the second message.
    keys, script = controls("v06", include_station=False)
    before = [
        line.rsplit(" ", 1)[0] + " -"
        for line in script.splitlines()
        if int(line.split()[0]) < 607
    ]
    (OUT / "keys.bin").write_bytes(keys[:607])
    (OUT / "gba.inputs").write_text("\n".join([*before, "607 6 0 sweep", ""]))
    count = (ROOT / "generated/data/sectors.bin").read_bytes()[5 * 6 + 1]
    with (OUT / "mgba.log").open("w") as log:
        subprocess.run(
            [OUT / "sweep", ROM, "6", "0", str(count), "0"],
            cwd=OUT,
            check=True,
            timeout=350,
            stdout=subprocess.DEVNULL,
            stderr=log,
        )
    assert (OUT / "gba.menus").stat().st_size == len(cards) * 2 * 240 * 160 * 4


def wrap(s):
    lines = []
    for word in s.split():
        assert sum(map(width, word)) <= 69, word
        if lines and sum(map(width, lines[-1] + " " + word)) <= 69:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return lines


def draw(text, top):
    coords = set()
    for line in wrap(text):
        x = 166
        for c in line:
            for dx, value in enumerate(FONT[c]):
                for dy in range(8):
                    if value & (1 << dy):
                        coords.add((x + dx, top + dy))
            x += width(c)
        top += 10
    return top, coords


def verify_text(im, key, card, solved):
    _, prompt, caption, hint, _, _, _, worked = card
    y, white = draw(prompt, 23)
    y, gold = draw(worked if solved else caption, y + 11)
    expected = {WHITE: white, GOLD: gold}
    if solved:
        y, expected[ICE] = draw(hint, y + 8)
    stop = 144 if solved else 98
    assert y <= stop, (key, y, stop)
    data = im.load()
    actual = {color: set() for color in expected}
    for y in range(19, stop):
        for x in range(160, 240):
            color = data[x, y]
            if color in actual:
                actual[color].add((x, y))
    assert actual == expected, (key, solved, prompt, caption, worked)


def verify_panel(image, key, card, panel, solved):
    pixels, palette = panel
    reference = Image.frombytes("P", (160, 144), pixels)
    reference.putpalette(bytes((c >> k) & 31 for c in palette for k in (0, 5, 10)))
    im = Image.frombytes("RGB", image.size, image.tobytes().translate(SHIFT))
    assert im.crop((0, 0, 160, 144)).tobytes() == reference.convert("RGB").tobytes(), (key, solved)
    verify_text(im, key, card, solved)


def verify(puzzles, cards):
    panels = {
        key: (pixels, palette) for _, key, pixels, palette in indexed_panels(puzzles)
    }
    assert set(panels) == {key for key, card in cards.items() if not card[6]}
    for i, (key, card) in enumerate(cards.items()):
        if not card[6]:
            for solved in (False, True):
                image = snapshot(OUT, i * 2 + solved, False)
                verify_panel(image, key, card, panels[key], solved)
        assert sum(map(width, card[-1])) <= 215, (key, card[-1])
    print(
        f"Matched {len(panels)} entry and solution diagrams and their side text. "
        f"Checked retry and solution controls for all {len(cards)} rows."
    )


if __name__ == "__main__":
    digest = sha256(ROM.read_bytes()).hexdigest()
    puzzles = load_dos(DOS)[2]
    cards = {
        (b, j): decode(b, r)
        for b in range(44, 176)
        for j, r in enumerate(rows(puzzles[b]))
    }
    capture(cards)
    verify(puzzles, cards)
    explanation_check.verify(recordings=False, sweep=OUT / "guide_pixels.bin")
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    (OUT / "rom.sha256").write_text(digest + "\n")
    print(digest)
