"""Summarize when the recorded voyages first need each additional arrangement."""

import csv
import struct
import sys
from collections import defaultdict
from contextlib import redirect_stdout

from scenarios import ROOT
from voyage import OUT

sys.path.insert(0, str(ROOT / "tools"))
from education import program
from inspect_dos import DOS, load_dos


def profile():
    ds = program()[0x26A30:]
    with redirect_stdout(sys.stderr):
        _, game, _ = load_dos(DOS)
    charts = []
    native = set()
    for level in (*range(15), 30, *range(15, 30), 31):
        song, table = (struct.unpack_from("<H", ds, p + 2 * level)[0] - 4094 for p in (0x900, 0x940))
        for i in range(5 if level == 30 else 11 if level == 31 else 12):
            mask, shift = struct.unpack_from("<Hxxb", game[table], 9 * i + 2)
            charts.append((song, mask, shift))
            native.add(charts[-1])

    needed = defaultdict(list)
    runs = [f"{p}{i:02d}" for p in "ve" for i in range(15)] + ["rescue"]
    total = 0
    digests = set()
    for name in runs:
        folder = OUT / name
        digests.add((folder / "mixer.sha256").read_text().strip())
        prev, last_phase = -1, 0
        for line in (folder / "gba.sound").read_text().splitlines():
            frame, _, room, phase, _ = map(int, line.split()[:5])
            if frame < 12:
                continue
            if prev < 0 or phase < last_phase:
                key = charts[room][2]
            if prev >= 0 and room >= 0 and room != prev:
                total += 1
                mix = (*charts[room][:2], key)
                if mix not in native:
                    needed[mix].append(phase * 752483 >> 28)
            prev, last_phase = room, phase
    assert total == 520 and len(digests) == 1
    output = csv.writer(sys.stdout, lineterminator="\n")
    output.writerow(["song", "mask", "shift", "crossings", "first_sample"])
    for mix, starts in sorted(needed.items()):
        output.writerow([*mix, len(starts), min(starts)])


if __name__ == "__main__":
    profile()
