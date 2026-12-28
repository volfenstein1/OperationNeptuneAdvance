"""Exercise onboarding on a fresh cartridge, then replay each tip in context."""

import os
import struct
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from inspect_dos import DOS, load_dos
from PIL import Image
from readers import readers, script
from record import build_player, run_gba
from scenarios import ROM, ROOT
from transmission_check import FONT
from voyage import controls
from voyage_video import snapshot

BASE = ROOT / "build/education/guide"
WHITE = (31, 31, 31)


def width(c):
    return 4 if c == " " else 6 if c.isdigit() else len(FONT[c]) + 1


def pixels(line, x, y, bold=False):
    for c in line:
        for dx, value in enumerate(FONT[c]):
            for dy in range(8):
                if value & (1 << dy):
                    yield (x + dx, y + dy)
                    if bold:
                        yield (x + dx + 1, y + dy)
        x += width(c) + bold
    assert x <= 225


def check_body(img, body, top, bottom, spacing=9):
    expected = {
        point for i, line in enumerate(body.splitlines()) for point in pixels(line, 18, top + i * spacing)
    }
    actual = {
        (x, y)
        for x in range(15, 225)
        for y in range(top, bottom)
        if tuple(ch >> 3 for ch in img.getpixel((x, y))) == WHITE
    }
    assert actual == expected, (body, len(expected - actual), len(actual - expected))


def first_dive(puzzles, pages):
    folder = BASE / "start"
    folder.mkdir(parents=True, exist_ok=True)
    subprocess.run(
        ["cc", "-DENABLE_DIRECTORIES", ROOT / "tests/playthrough.c", "-lmgba", "-o", folder / "first"],
        check=True,
    )

    def play(keys, save=None):
        tape = ["26 0 -", "2 8 -", "10 0 -"]  # Open Files.
        for mask, name in keys:
            tape += [f"2 {mask} -", f"10 0 {name}.rgb" if name else "10 0 -"]
        args = [folder / "first", ROM]
        if save:
            (folder / "seed").write_bytes(save)
            args.append(folder / "seed")
        subprocess.run(
            args,
            cwd=folder,
            input="\n".join(tape) + "\n",
            text=True,
            env={**os.environ, "NEPTUNE_FIRST_DIVE": "1"},
            check=True,
            stdout=subprocess.DEVNULL,
        )

    def image(name):
        return Image.frombytes("RGB", (240, 160), (folder / (name + ".rgb")).read_bytes())

    def same(a, b):
        assert image(a).tobytes() == image(b).tobytes(), (a, b)

    # Start skips the opening, leaving the first-dive prompt intact.
    play([(8, "opening"), (8, "question"), (16, "decline"), (1, "off"), (-1, None)] + [(0, None)] * 2 + [(8, None), (8, "off_reload")])
    check_body(image("question"), script(puzzles)[0], 35, 80, 10)
    assert image("question").tobytes() != image("decline").tobytes()
    same("off", "off_reload")
    play(
        [(1, None), (8, "ask"), (1, "tip"), (1, "on"), (8, "pause"), (256, "guide0")]
        + [(16, f"guide{i}") for i in range(1, len(pages))]
        + [
            (16, "wrap"),
            (32, "last"),
            (2, "back"),
            (128, "settings"),
            (64, "tips_on"),
            (16, "tips_off"),
            (2, None),
            (1, None),
            (-1, None),
            (0, None),
            (0, None),
            (8, None),  # Files after reset
            (64, None), (16, None), (1, None),  # Open Settings on the bottom row
            (64, "persisted"),
        ]
    )
    same("question", "ask")
    same("pause", "back")
    same("wrap", "guide0")
    same("last", f"guide{len(pages) - 1}")
    same("tips_off", "persisted")
    assert image("tips_on").tobytes() != image("tips_off").tobytes()
    for i, (_, body) in enumerate(pages):
        check_body(image(f"guide{i}"), body, 32, 123)
    check_body(image("tip"), pages[0][1], 46, 129)
    play([(1, None), (8, None), (1, None), (1, None), (-1, None), (0, None), (0, None), (8, None), (8, "seen")])
    same("off_reload", "seen")
    # An old Voyager checkpoint must also suppress the prompt when starting Expert.
    legacy = struct.pack("<I", 0x4F4E6001) + bytes(28)
    play([(16, None), (8, None), (8, "legacy")], legacy)
    play([(16, None), (8, None), (8, None), (32, None), (1, "expert")])
    same("legacy", "expert")
    print(f"Verified both first-dive choices, saved preferences, legacy SRAM and {len(pages)} guide pages.")


def context(tip, name, tick, buttons, destination, body):
    out = BASE / f"tip{tip}"
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    if not (out / "play").exists():
        (out / "play").symlink_to(BASE / "play")
    keys, tape = controls(name)
    for filename in ("request.bin", "keys.bin"):
        (folder / filename).write_bytes(keys[:tick])
    commands = [s for s in tape.splitlines() if int(s.split()[0]) < tick]
    for button in buttons:
        commands += [f"{tick} 7 0 -", f"{tick} 2 {button} -"]
    commands += [f"{tick} 8 0 tip", f"{tick} 120 0 held", f"{tick} 2 1 -", f"{tick} 4 0 back"]
    os.environ["NEPTUNE_UNREAD_TIP"] = str(tip)
    try:
        run_gba(name, out, keys[:tick], "\n".join(commands) + "\n")
    finally:
        del os.environ["NEPTUNE_UNREAD_TIP"]
    events = [s.split() for s in (folder / "gba.events").read_text().splitlines()]
    opened, held, back = events[-3:]
    assert [int(s[4]) for s in events[-3:]] == [18, 18, destination], events[-3:]
    assert opened[5:] == held[5:]
    assert opened[7:17] == back[7:17]
    img = snapshot(folder, len(events) - 3, False)
    check_body(img, body, 46, 129)
    img.save(out / "tip.png")


def verify():
    digest = sha256(ROM.read_bytes()).hexdigest()
    BASE.mkdir(parents=True, exist_ok=True)
    puzzles = load_dos(DOS)[2]
    pages = list(readers(puzzles))
    first_dive(puzzles, pages)
    build_player(BASE)
    for tip, name, tick, buttons, destination in (
        (1, "v04", 336, [], 0),
        (2, "v00", 506, [], 15),
        (3, "v01", 172, [1], 3),
        (4, "v01", 172, [1, 4], 14),
        (5, "v00", 384, [], 0),
        (6, "v14", 903, [1], 3),
    ):
        context(tip, name, tick, buttons, destination, pages[tip][1])
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    (BASE / "rom.sha256").write_text(digest + "\n")
    print("All seven tutorials opened at their triggers and returned to the expected screen.")


if __name__ == "__main__":
    verify()
