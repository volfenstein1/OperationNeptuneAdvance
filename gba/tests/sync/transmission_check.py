"""Compare the readable text with DOS captures and check every drawn GBA glyph."""

import re
import sys
from hashlib import sha256

from scenarios import ROM, ROOT
from voyage import OUT
from voyage_video import snapshot

sys.path.insert(0, str(ROOT / "tools"))
from inspect_dos import DOS, blocks, load_dos
from question_banks import rows
from transmissions import catalog, layout, resolve


def font_columns():
    # Read the actual cockpit typeface but place each pixel independently
    # of Butano, the renderer, OBJ tile allocation and the display hardware.
    code = (ROOT / "src/ui.cpp").read_text().split("letters[][5] = {")[1].split("};")[0]
    glyphs = re.findall(r"{([0-9,]*)}", code)
    assert len(glyphs) == 95
    return {chr(32+i): bytes(int(c) for c in glyph.split(",") if c)
            for i, glyph in enumerate(glyphs)}


FONT = font_columns()


def check_text(image, text, y, color, *, centered=False, bold=False, log=False):
    # Check the whole region, including the blank space beside each line.
    stop = 48 if bold else 120 if centered and not log else 125
    expected = set()
    for line in text.splitlines():
        steps = [(4 if c == " " else 6 if c.isdigit() else len(FONT[c])+1) + bold for c in line]
        # The log uses Butano text sprites, which include the trailing
        # spacing pixel in the centered width.
        x = 120 - (sum(steps) - (0 if log else 1))//2 if centered else 20
        for c, step in zip(line, steps, strict=True):
            for dx, bits in enumerate(FONT[c]):
                for dy in range(8):
                    if bits & (1 << dy):
                        expected.add((x+dx, y+dy))
                        if bold:
                            expected.add((x+dx+1, y+dy))
            x += step
        assert x <= 227 and y+8 <= stop, line
        y += 9 if log else 12 if line.endswith(".") and not centered else 10
    pixels = image.load()
    top = 32 if bold or log else 83 if centered else 52
    actual = {(x, yy) for yy in range(top, stop) for x in range(12, 228)
              if tuple(c >> 3 for c in pixels[x, yy]) == color}
    assert actual == expected, (text, len(expected-actual), len(actual-expected))


def dos_letters(buf):
    # The white DOS glyphs in the right panel sit on ten-pixel baselines.
    # A blank column separates characters. Ignore line and space widths.
    for y in range(25, 126, 10):
        columns = bytes(sum((buf[(y+j)*320+x] == 15) << j for j in range(8))
                        for x in range(180, 307))
        yield from re.findall(rb"[^\x00]+", columns)


def verify():
    digest = sha256(ROM.read_bytes()).hexdigest()
    puzzles = load_dos(DOS)[2]
    messages = catalog(puzzles)
    glyphs, letters = {}, {}
    prompts = replies = stations = 0
    for mode in ("v", "e"):
        for n in range(15):
            folder = OUT / f"{mode}{n:02}"
            assert (folder / "rom.sha256").read_text().strip() == digest
            dos = [line.split() for line in (folder / "dos.events").read_text().splitlines()]
            events = [line.split() for line in (folder / "gba.events").read_text().splitlines()]
            for i, event in enumerate(events):
                tick, tag = event[:2]
                if tag not in ("transmission", "briefing", "recorded"):
                    continue
                bank, row = map(int, event[21:23])
                if tag == "briefing":
                    bank, raw = 40, b""
                    stations += 1
                else:
                    raw = list(rows(puzzles[bank]))[row]
                card = resolve(messages, bank, raw)
                title, body, reply = layout(card)
                image = snapshot(folder, i, False)
                if tag == "recorded":
                    assert reply
                    check_text(image, reply, 86, (18, 24, 28), centered=True)
                    replies += 1
                    continue
                check_text(image, title, 35, (31, 26, 6), bold=True)
                check_text(image, body, 56, (31, 31, 31))
                if tag == "briefing":
                    continue
                # Match the entire DOS title and body, including substituted
                # numbers and units. Require one consistent mapping in both
                # directions over all 111 recordings, including repeat letters.
                choices = [k for k, v in enumerate(dos) if v[0] == tick
                           and v[1] in ("ship", "search", "canister", "answer") and v[4].strip("e")]
                k = choices[0] if choices else next(k for k, v in enumerate(dos) if v[0] == tick)
                with (folder / "dos.menus").open("rb") as stream:
                    stream.seek(k*64000)
                    bitmap = stream.read(64000)
                text = title + card[1]
                if bank in (154, 158):  # GBA weights show 0.16 where DOS shows .16.
                    text = text.replace(" 0.", " .")
                for c, columns in zip(text.replace(" ", ""), dos_letters(bitmap), strict=True):
                    assert letters.setdefault(columns, c) == c, (folder, tick, c)
                    assert glyphs.setdefault(c, columns) == columns, (folder, tick, c)
                prompts += 1
    assert (prompts, replies, stations) == (111, 81, 30)
    print(f"{prompts} DOS prompts matched. Verified GBA pixels for all prompts, {replies} replies and {stations} station briefings.")

    logs = (ROOT / "generated/data/flight_log.bin").read_bytes()
    campaign_size = 15 + 15*288
    for mode, prefix in enumerate(("v", "e")):
        entries = blocks(puzzles[208+mode], 2)
        start = mode * campaign_size
        for index, number in enumerate(logs[start:start+15]):
            pos = start + 15 + index*288
            page = logs[pos:pos+288]
            actual = page.replace(b"\0", b" ")
            original = entries[number-1][2:-1].split(b": ", 1)[1]
            # bytes.split() treats the DOS degree as whitespace.
            assert actual.split() == original.replace(b"\x0c", b"~").split()
            folder = OUT / f"{prefix}{index:02}"
            events = (folder / "gba.events").read_text().splitlines()
            i, = (i for i, event in enumerate(events) if event.split()[1] == "log")
            lines = [page[j:j+32].rstrip(b"\0").decode("ascii") for j in range(0, 288, 32)]
            check_text(snapshot(folder, i, False), "\n".join(lines).rstrip(), 43, (31, 31, 31),
                       centered=True, log=True)
    print("All 30 flight logs match the supplied records and rendered pixels, including the degree sign.")


if __name__ == "__main__":
    verify()
