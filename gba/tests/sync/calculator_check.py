"""Replay calculator inputs on the English DOS game and on the release GBA ROM."""

import argparse
import csv
import os
import subprocess
from collections import deque
from hashlib import sha256

from guidance_check import FONT, check_body, width
from record import build_player, run_gba
from scenarios import HERE, OUT, ROM, ROOT
from stations import prepare
from voyage import controls
from voyage_video import snapshot

BASE = ROOT / "build/education/calculator"
DOS = BASE / "dos"
RETRY = BASE / "retry-reference"
# Each tuple starts with a clean entry. Store survives both Clear presses.
# F starts a fraction, N negates, B deletes a digit and ! dismisses an error.
CASES = (
    ("decimal", "12.3+4.67=SCC9xR=", "152.73"),
    ("replace", "N2.50SCCRx3=", "-7.5"),
    ("mixed", "2F1/3+F1/6=", "2 1/2"),
    ("fraction_memory", "F2/4+F1/4=SCCRx2=", "1 1/2"),
    ("proper", "F1/3x3=", "1"),
    ("decimal_third", "1/3=x3=", ".999999999"),
    ("round_down", "1/1024=", ".000976562"),
    ("round_up", "3/1024=", ".002929688"),
    ("precision", "8/3=x3=", "8.00000001"),
    ("negative", "N2F1/3+3=", "2/3"),
    ("signed", "F5/6-F7/8=", "-1/24"),
    ("convert", "F2/3+0.5=", "1.16666667"),
    ("hundredths", "F1/100+F1/100=", "1/50"),
    ("reduce", "F1/30+F1/40=", "7/120"),
    ("wide", "F1/99+F1/98=", ".020305092"),
    ("precedence", "2+3x4=", "14"),
    ("chain", "7+2x3-4/2=", "11"),
    ("edit", "123.456BB4=", "123.44"),
    ("clear_entry", "9+3C2=", "11"),
    ("clear_all", "9+3CC2=", "2"),
    ("store_operand", "3+4S+R=", "11"),
    ("repeat_recall", "R+R=", "8"),
    ("zero_memory", "0SCC5+R=", "5"),
    ("incomplete", "2F1/0=!4=", "2 1/4"),
    ("zero_divisor", "1/0=!5=", "5"),
    ("overflow", "999999999+1=!42=", "42"),
    ("limits", "12F345/6789=", "12 34/678"),
    ("digits", ".012345678901=", ".012345678"),
    ("speed", "4+3F3/4x4=S", "19"),
)
TAPE = "CC".join(keys for _, keys, _ in CASES)


def dos_script():
    lines = (HERE / "dialogs/e10.txt").read_text().splitlines()[:3]
    keyboard = str.maketrans("FN.x-B!", "Hnw*pbe")
    for i, key in enumerate(TAPE.translate(keyboard) + "e"):
        lines.append(f"65 {13421 + i * 250} {key} k{i}")
    return lines + ["344 15921 R new", "344 16921 36e recall"]


def retry_script():
    # Voyager, Dragon Reef 2. Store 400 and submit it, then acknowledge
    # the hint. Observe memory both before and after pressing Recall.
    return (HERE / "dialogs/v01.txt").read_text().splitlines()[:2] + [
        "172 13201 400S store",
        "172 14501 e send",
        "172 19601 e hint",
        "172 25601 R retry",
        "172 26601 500e recall",
        "172 30201 e confirm",
    ]


def capture_dos(folder, route, tick, lines):
    keys = controls(route, include_station=False)[0][:tick]
    prepare(route, folder, keys)
    (folder / "dos.inputs").write_text("\n".join(lines) + "\n")
    (folder / "feedback.flag").touch()
    with (folder / "emulator.log").open("w") as log:
        subprocess.run(
            [OUT / "dosbox-probe", "-conf", "dos.conf", "-noconsole"],
            cwd=folder,
            env=dict(os.environ, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy"),
            check=True,
            timeout=900,
            stdout=log,
            stderr=log,
        )
    assert (folder / "dos.menus").stat().st_size == len(lines) * 64000


def record_dos():
    capture_dos(DOS, "e10", 344, dos_script())
    capture_dos(RETRY, "v01", 172, retry_script())
    print(f"Observed {len(TAPE)} calculator keys and the following question in DOS.", flush=True)


def path(origin, target):
    # The two function columns sit beside the bottom three rows of the pad.
    grid = ("  789/", "FN456x", "SR123-", "BC0.=+")
    todo = deque([(origin, [])])
    seen = {origin}
    while todo:
        key, steps = todo.popleft()
        if key == target:
            return steps
        for group, first in ((grid, 16), (zip(*grid), 128)):
            row = next("".join(g).strip() for g in group if key in g)
            for direction, button in ((1, first), (-1, first ^ (48 if first == 16 else 192))):
                other = row[(row.index(key) + direction) % len(row)]
                if other not in seen:
                    seen.add(other)
                    todo.append((other, [*steps, button]))
    raise AssertionError((origin, target))


class Replay:
    def __init__(self, name, tick, output):
        self.name = name
        self.tick = tick
        self.out = output
        self.cursor = "0"
        self.folder = output / name
        self.folder.mkdir(parents=True, exist_ok=True)
        if not (output / "play").exists():
            (output / "play").symlink_to(BASE / "play")
        # Long controller scripts need only the menu frames.
        for ext in ("rgb", "pcm"):
            f = self.folder / ("gba." + ext)
            if not f.is_symlink():
                f.symlink_to(os.devnull)
        keys, script = controls(name)
        self.keys = keys[:tick]
        self.script = [
            line.rsplit(" ", 1)[0] + " -" for line in script.splitlines() if int(line.split()[0]) < tick
        ]
        self.wait(6, "message")
        self.tap(1, "entry")

    def wait(self, frames, tag="-"):
        self.script.append(f"{self.tick} {frames} 0 {tag}")

    def tap(self, mask, tag="-", *, hold=3):
        self.script.append(f"{self.tick} {hold} {mask} -")
        self.wait(4, tag)

    def type(self, sequence, tag="-", every=False):
        for i, key in enumerate(sequence):
            if key != "!":
                for button in path(self.cursor, key):
                    self.tap(button)
                self.cursor = key
            self.tap(1, f"k{i + 1}" if every else tag if i == len(sequence) - 1 else "-")

    def run(self):
        for f in ("keys.bin", "request.bin"):
            (self.folder / f).write_bytes(self.keys)
        run_gba(self.name, self.out, self.keys, "\n".join(self.script) + "\n")
        self.frames = {}
        self.state = {}
        for i, line in enumerate((self.folder / "gba.events").read_text().splitlines()):
            _, tag, *event = line.split()
            self.frames[tag] = i
            # Screen, oxygen, mistakes, signed input, place, weights and weight cursor.
            self.state[tag] = tuple(int(event[j - 2]) for j in (4, 7, 15, 16, 25, 26, 27))
        assert self.state["entry"][0] == 3

    def image(self, tag):
        return snapshot(self.folder, self.frames[tag], False)


def record_gba():
    BASE.mkdir(parents=True, exist_ok=True)
    build_player(BASE)
    test = Replay("e10", 65, BASE)
    test.tap(4, "k0")
    test.type(TAPE, every=True)
    test.tap(2, "back")
    test.tap(512, "read")
    test.tap(1, "again")
    test.tap(4, "reopened")
    test.tap(8, "copied")
    test.tap(8, "accepted")
    # Follow the regular route to the next quiz. Both games reset memory.
    test.script.append("65 1 1 -")
    test.tick = 344
    test.keys = controls("e10")[0][:344]
    test.wait(6, "next")
    test.tap(1)
    test.tap(4, "new")
    test.cursor = "0"
    test.type("R", "recall")
    test.run()
    assert test.state["copied"][:4] == (3, 4, 0, 19)
    assert test.state["accepted"][:4] == (5, 4, 0, 19)
    assert test.state["entry"] == test.state["back"] == test.state["again"]
    assert test.image("reopened").tobytes() == test.image(f"k{len(TAPE)}").tobytes()
    # Keep the copy shortcut in the footer only, below the result status.
    result = test.image(f"k{len(TAPE) - 1}")
    cue = "Result ready."
    assert screen_pixels(result, (10, 126, 229, 139), (18, 24, 28)) == set(
        glyphs(cue, 120 - ink_width(cue) // 2, 128, 1)
    )
    assert screen_pixels(result, (120, 145, 229, 158), (31, 31, 31)) == set(
        glyphs("Copy", 152 + ink_width("START") + 10, 148, 1)
    )
    return test


# Read the original seven-pixel DOS digit shapes directly from VGA color 10.
# A decimal point sits between two cells. The operation and M flag are separate.
NUMBERS = {
    (0, 0, 0, 0, 0): " ",
    (124, 130, 130, 124, 0): "0",
    (132, 254, 128, 0, 0): "1",
    (228, 146, 146, 140, 0): "2",
    (68, 130, 146, 108, 0): "3",
    (14, 16, 16, 254, 0): "4",
    (142, 146, 146, 98, 0): "5",
    (124, 146, 146, 96, 0): "6",
    (6, 226, 18, 14, 0): "7",
    (108, 146, 146, 108, 0): "8",
    (12, 146, 146, 124, 0): "9",
    (64, 32, 16, 8, 4): "/",
    (16, 16, 16, 16, 0): "-",
}
OPERATORS = {(0, 0, 0): "", (8, 28, 8): "+", (20, 8, 20): "x", (16, 8, 4): "/", (8, 8, 8): "-"}
# Independent captures of the three DOS calculator alerts on the speed question.
ERRORS = {
    "041e72fda4faedea69d3462e32a90f57c7b8738ecb1aab162b5842b25362a792": 0,
    "8a82855bb599ce1cbd9426089fc810bf236a771fa23c165b29b34d493d551eeb": 1,
    "99c7e9d9c5dd5be9e75656073a20ee5a4d8ddb072cf4f295242f378974503b8e": 2,
}


def dos_readout(frame):
    def columns(x, n):
        return tuple(
            sum((frame[320 * y + a] == 10) << (y - 142) for y in range(142, 151)) for a in range(x, x + n)
        )

    text = ""
    for x in range(192, 264, 8):
        if columns(x - 3, 1) == (128,):
            text += "."
        text += NUMBERS[columns(x, 5)]
    if columns(261, 1) == (128,):
        text += "."
    flags = columns(182, 1)[0]
    return text.strip(), OPERATORS[columns(177, 3)], bool(flags & 1), bool(flags & 32)


def glyphs(text, x, y, zoom):
    for c in text:
        for i, bits in enumerate(FONT[c]):
            for bit in range(8):
                if bits & (1 << bit):
                    for a in range(zoom):
                        for b in range(zoom):
                            yield x + i * zoom + a, y + bit * zoom + b
        x += width(c) * zoom


def screen_pixels(image, rect, color):
    pixels = image.load()
    x0, y0, x1, y1 = rect
    return {
        (x, y)
        for y in range(y0, y1)
        for x in range(x0, x1)
        if tuple(v >> 3 for v in pixels[x, y]) == color
    }


def ink_width(text):
    return sum(map(width, text)) - 1


def errors():
    import json

    contents = (
        (ROOT / "generated/readers.h").read_text().split("calculator_errors[] = {")[1].split("};")[0]
    )
    messages = [json.loads(line.strip().rstrip(",")) for line in contents.strip().splitlines()]
    assert len(messages) == 4
    from inspect_dos import DOS as ARCHIVE
    from inspect_dos import blocks, load_dos

    source = [b[2:-1].decode().replace("\x0e", "/") for b in blocks(load_dos(ARCHIVE)[2][5], 2)]
    assert [s.split() for s in messages[:3]] == [s.split() for s in source]
    return messages


def check_display(screen, tag, readout, memory):
    number, op, has_memory, fraction = readout
    assert has_memory == bool(memory), (tag, memory)
    green = (11, 30, 16)
    expect = set(glyphs(number, 224 - 2 * ink_width(number), 9, 2))
    actual = screen_pixels(screen, (9, 6, 232, 26), green)
    assert expect == actual, (tag, number, len(expect - actual), len(actual - expect))
    indicators = set(glyphs(op, 76 - ink_width(op), 9, 2))
    if fraction:
        indicators.update(glyphs("F", 53, 12, 1))
    assert screen_pixels(screen, (9, 6, 232, 26), (31, 26, 6)) == indicators, (tag, op)
    assert screen_pixels(screen, (22, 34, 100, 51), green) == set(
        glyphs(memory, 96 - ink_width(memory), 39, 1)
    ), (tag, memory)
    assert bool(screen_pixels(screen, (9, 34, 22, 51), green)) == has_memory, tag


def compare(test, messages):
    events = [line.split() for line in (DOS / "dos.events").read_text().splitlines()]
    assert (DOS / "dos.inputs").read_text().splitlines() == dos_script()
    assert [(e[0], e[1], e[4]) for e in events] == [
        (tick, name, keys) for tick, _, keys, name in map(str.split, dos_script())
    ]
    original = (DOS / "dos.menus").read_bytes()
    assert len(original) == len(events) * 64000
    memory = ""
    seen = set()
    summary = []
    ends = {}
    n = 0
    for case, sequence, value in CASES:
        n += len(sequence)
        ends[f"k{n}"] = case, sequence, value
        n += 2
    for i, (_, tag, *_) in enumerate(events):
        if tag == "tutorial":
            continue
        assert test.state[tag][0] == 14
        if tag.startswith("k"):
            assert test.state[tag][1:4] == (4, 0, 0), tag
        frame = original[i * 64000 : (i + 1) * 64000]
        screen = test.image(tag)
        anomaly = ERRORS.get(sha256(frame).hexdigest())
        if anomaly is not None:
            check_body(screen, messages[anomaly], 44, 115, 11)
            seen.add(anomaly)
            continue
        number, op, has_memory, fraction = dos_readout(frame)
        if tag == "new":
            memory = ""
        if tag in {"new", "recall"}:
            assert (number, op, has_memory) == ("0", "", False)
        if tag.startswith("k") and tag != "k0" and TAPE[int(tag[1:]) - 1] == "S":
            memory = number if number != "0" else ""
        check_display(screen, tag, (number, op, has_memory, fraction), memory)
        if tag in ends:
            case, sequence, result = ends[tag]
            assert number == result and not op, (case, number, result, op)
            summary.append((case, sequence, number, memory, tag))
    assert len(summary) == len(CASES) and seen == {0, 1, 2}
    with (BASE / "comparisons.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(["Case", "Keys", "DOS and GBA result", "Memory", "Frame"])
        writer.writerows(summary)
    print(
        f"Matched DOS and GBA after {len(TAPE)} keys across {len(summary)} calculations, "
        "including all three alerts, and verified memory reset on the next question."
    )


def transfer_checks(messages):
    # Hold Start across the return to the problem. Only a fresh press may submit.
    for name, tick, sequence, digits, accepted in (
        ("e00", 165, "15/100", 15, 6),
        ("e04", 54, "65.92", 6592, 5),
        ("v04", 592, "N10", -10, 5),
        ("v07", 606, "23F1/5", 230105, 5),
        ("v14", 903, ".75", 304, 6),
    ):
        test = Replay(name, tick, BASE / "copy")
        test.tap(64, "edited")
        test.tap(4)
        test.type("1/3=", "rounded")
        test.tap(8, "rejected")
        test.tap(1, "continue")
        test.tap(2, "cancelled")
        test.tap(4, "kept")
        test.type("CC" + sequence, "ready")
        test.tap(8, "copied", hold=45)
        test.tap(8, "submitted")
        test.run()
        st = test.state
        oxygen = st["entry"][1]
        assert st["edited"][:4] == (3, oxygen, 0, 1)
        assert st["edited"] == st["cancelled"]
        assert st["rejected"][:4] == (14, oxygen, 0, 1)
        check_body(test.image("rejected"), messages[3], 44, 115, 11)
        assert test.image("edited").tobytes() == test.image("cancelled").tobytes()
        for tag in ("continue", "kept"):
            assert test.image(tag).tobytes() == test.image("rounded").tobytes()
        assert st["copied"][:5] == (3, oxygen, 0, digits, 1), (name, st["copied"])
        assert st["submitted"][:3] == (accepted, oxygen, 0)

    # There is no numeric answer field on the ballast console. Start must
    # leave both the highlighted switch and the actual weight selection alone.
    ballast = Replay("v02", 233, BASE / "copy")
    ballast.tap(1)
    ballast.tap(128, "selected")
    ballast.tap(4)
    ballast.type("32", "result")
    ballast.tap(8, "ignored")
    ballast.tap(4, "back")
    ballast.run()
    assert ballast.state["selected"] == ballast.state["back"]
    assert ballast.state["ignored"][0] == 14
    assert ballast.state["selected"][5:] == (1, 1)
    assert ballast.image("result").tobytes() == ballast.image("ignored").tobytes()
    assert ballast.image("selected").tobytes() == ballast.image("back").tobytes()
    print(
        "Five correct transfers and five rejected copies passed. Ballast selections survived Start and Select."
    )


def retry_check():
    # Dragon Reef 2. Match the original retry with a trip back through
    # the answer field, where the handheld submits the copied value.
    assert (RETRY / "dos.inputs").read_text().splitlines() == retry_script()
    feedback = [line.split() for line in (RETRY / "feedback.log").read_text().splitlines()]
    assert [row[:3] for row in feedback] == [
        [tick, delay, tag] for tick, delay, _, tag in map(str.split, retry_script())
    ]
    raw = (RETRY / "dos.menus").read_bytes()
    assert len(raw) == len(feedback) * 64000
    observed = {
        tag: (int(oxygen), dos_readout(raw[i * 64000 : (i + 1) * 64000]))
        for i, (_, _, tag, oxygen, *_) in enumerate(feedback)
        if tag in {"send", "hint", "retry", "recall"}
    }
    assert observed["send"] == (3, ("400", "", True, False))
    assert observed["hint"][0] == 2
    assert observed["retry"] == observed["recall"] == (2, ("0", "", False, False))

    test = Replay("v01", 172, BASE / "retry")
    test.tap(4, "blank")
    test.type("400S", "stored")
    test.tap(8, "copy")
    test.tap(8, "hint")
    test.tap(1, "retry")
    test.tap(4, "back")
    test.cursor = "0"
    test.type("R", "recall")
    test.type("500")
    test.tap(8, "correct")
    test.tap(8, "accepted")
    test.run()
    st = test.state
    assert st["copy"][:4] == (3, 3, 0, 400)
    assert st["hint"][:3] == (16, 2, 1)
    assert st["retry"][:4] == (3, 2, 1, 0)
    assert test.image("blank").tobytes() == test.image("back").tobytes()
    for tag, source, memory in (
        ("stored", "send", "400"),
        ("back", "retry", ""),
        ("recall", "recall", ""),
    ):
        oxygen, readout = observed[source]
        assert st[tag][:2] == (14, oxygen)
        check_display(test.image(tag), tag, readout, memory)
    assert st["correct"][:4] == (3, 2, 1, 500)
    assert st["accepted"][:4] == (5, 2, 1, 500)
    print("Matched the DOS retry after storing 400. Recall returned zero and 500 was accepted.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reuse-dos", action="store_true", help="Read the existing local keyboard recording."
    )
    args = parser.parse_args()
    digest = sha256(ROM.read_bytes()).hexdigest()
    if not args.reuse_dos:
        record_dos()
    alerts = errors()
    compare(record_gba(), alerts)
    transfer_checks(alerts)
    retry_check()
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    (BASE / "rom.sha256").write_text(digest + "\n")
    print(digest)
