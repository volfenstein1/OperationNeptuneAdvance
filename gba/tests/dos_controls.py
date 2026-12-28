"""Expand recorded DOS steering inputs to frame durations for mGBA."""
import csv
from pathlib import Path

TESTS = Path(__file__).resolve().parent
DATA = TESTS.parent / "generated" / "data"
# Idle, cardinal directions and diagonals. Capital letters also press A.
DIRECTIONS = dict(zip("irludwesc", ("", "R", "L", "U", "D", "LU", "RU", "LD", "RD")))


def moves_for(expert, sector):
    name = "dos_expert.txt" if expert else "dos_voyager.txt"
    return (TESTS / name).read_text().splitlines()[sector+1]


with (TESTS / "education.csv").open() as source:
    REFERENCE = list(csv.DictReader(source))


def questions(expert, sector):
    name = ("e" if expert else "v") + f"{sector:02}"
    return [row for row in REFERENCE if row["run"] == name]


def packed_answer(value):
    """Convert a printed answer to the signed digits held by the game."""
    if "/" in value:
        whole, _, fraction = value.rpartition(" ")
        num, den = fraction.split("/")
        value = whole + num.zfill(2) + den.zfill(2)
    return int(value.replace(".", ""))


def answer_keys(row):
    """Encode recorded DOS answers independently of the cartridge tables."""
    value = row["answer"]
    if row["panel"]:
        masses = list(1 << i for i in range(10)) if row["panel"] == "binary" else [
            1, 1, 1, 1, 5, 5, 10, 25, 25, 25
        ]
        rest = int(value.replace(".", ""))
        cursor = 0
        for i in reversed(range(10)):
            if masses[i] <= rest:
                if cursor//5 != i//5:
                    yield "R"
                yield from "D" * ((i-cursor) % 5)
                yield "B"
                rest -= masses[i]
                cursor = i
        assert not rest
        return
    if value.startswith("-"):
        yield "B"
        value = value[1:]
    if "/" in value:
        whole, _, fraction = value.rpartition(" ")
        num, den = fraction.split("/")
        value = whole + num.zfill(2) + den.zfill(2)
    for pos, digit in enumerate(reversed(value.replace(".", ""))):
        if pos:
            yield "L"
        d = int(digit)
        yield from ("U" if d <= 5 else "D") * min(d, 10-d)


with (TESTS / "station_slots.csv").open() as source:
    SLOTS = {r["run"]: (int(r["first"]), int(r["second"])) for r in csv.DictReader(source)}


def lock_slot(expert, sector, stage):
    name = ("e" if expert else "v") + f"{sector:02}"
    return SLOTS[name][stage]


def lock_wait(expert, sector, stage):
    start = lock_slot(expert, sector, 0) if stage else 0
    return ((start-1-lock_slot(expert, sector, stage)) % 8)*90+5


def route(expert, sector):
    moves = moves_for(expert, sector)
    prompts = iter(questions(expert, sector))
    # On an empty file, release Start before using it to skip the opening.
    out = ["2 T", "12 -", "1 T"] if sector == 0 else ["1 T"]
    tick = elapsed = 0
    for index, button in enumerate(moves):
        if button == "+":
            rescue = f"dosRescue{sector}_{moves[:index].count('+')}"
            out.extend((f"15 - {rescue}", "1 T"))
            tick = elapsed = 0
            continue
        if button in "!?":
            # Canisters (!) and incoming ship messages (?) freeze the clock.
            row = next(prompts)
            assert (button == "!") == (row["signal"] == "1")
            out.extend(("6 -", "2 A", "4 -"))
            for key in answer_keys(row):
                out.extend((f"3 {key}", "3 -"))
            # Closing with B leaves A available even on the first tick back.
            close = "1 B" if moves[index + 1:index + 2].isupper() else "1 A"
            out.extend(("4 A", "4 -", close))
            continue
        tick += 1
        # Change direction midway between updates. Release A between shots.
        end = ((tick << 32) + 872812632)//872812633 + 2
        key = DIRECTIONS[button.lower()]
        if button.isupper():
            out.append(f"2 {key}A")
            elapsed += 2
        out.append(f"{end-elapsed} {key or '-'}")
        elapsed = end
    if sector == 15:
        out += ["200 -", "4 T", "410 -"] if expert else ["60 -", "4 T", "30 -"]
    else:
        assert moves.count("!") == 1
        out.extend(("6 -", "2 A", "6 -"))
        for stage in range(2):
            out.extend((f"{lock_wait(expert, sector, stage)} -", "4 A"))
            if not stage:
                out.extend(("6 -", "4 A"))
    out.extend((f"10 - dosDock{sector}", f"60 X dosReload{sector}"))
    return "\n".join(out) + "\n"
