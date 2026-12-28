"""Recover first-voyage rows and independent dial answers from DOS observations."""

import argparse
import csv
import sys
from pathlib import Path

from scenarios import ROOT, stage
from stations import STATIONS, verify
from dos_controls import questions

sys.path.insert(0, str(ROOT / "tools"))
from inspect_dos import DOS, load_dos
from question_banks import rows


def observed(name, puzzles):
    folder = STATIONS / name
    level, row, first, second, _ = verify(name, folder)
    events = [line.split() for line in (folder / "lessons.log").read_text().splitlines()]
    # Match the actual 47 bytes in DOS memory to the original data record.
    assert (folder / "station.bin").read_bytes() == list(rows(puzzles[40+level]))[row]
    dials = [int(e[3]) for e in events if e[2] == "dial"]
    assert all(d % 4 == 0 for d in dials)
    slots = [(-d//4) % 8 for d in dials]
    assert slots == [first, second]
    answers = questions(*stage(name))
    events = [e for e in events if e[2] == "lesson"]
    assert [int(e[0]) for e in events[:-1]] == [int(q["tick"]) for q in answers]
    selections = {}
    for event, q in zip(events[:-1], answers, strict=True):
        difficulty, topic = divmod(int(event[3]), 256)
        assert difficulty == level and 1 <= topic <= 33
        signal = int(q["signal"])
        pair = 40+topic*4+level, int(event[4])
        assert selections.setdefault(signal, pair) == pair, (name, signal, pair)
    selections[0] = (40+level, row)
    return selections, slots


def export(target, names):
    puzzles = load_dos(DOS)[2]
    selections, slots = [], []
    for name in names:
        found, positions = observed(name, puzzles)
        selections.extend((name, signal, bank, row) for signal, (bank, row) in found.items())
        slots.append((name, *positions))
    target.mkdir(parents=True, exist_ok=True)
    for filename, header, content in (
        ("first_voyage.csv", ("run", "signal", "bank", "row"), selections),
        ("station_slots.csv", ("run", "first", "second"), slots),
    ):
        with (target / filename).open("w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(header)
            writer.writerows(content)
    print(f"Verified {len(selections)} distinct selections and {len(slots)} station pairs.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=STATIONS)
    parser.add_argument("names", nargs="*")
    args = parser.parse_args()
    export(args.output, args.names or [f"{m}{i:02}" for m in "ve" for i in range(15)])
