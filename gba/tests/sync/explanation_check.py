"""Read the shipped guide tables back from ROM, then check recorded screen pixels."""

import csv
import re
import struct
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "tools"))

from explanations import explain, lock_guides
from guidance_check import WHITE, pixels, width
from inspect_dos import DOS, load_dos
from mission_data import ASSISTED_BANKS
from mistakes import BASE
from question_banks import decode, rows
from scenarios import ROM, ROOT
from transmissions import catalog
from voyage_video import snapshot

GOLD, ICE = (31, 26, 6), (18, 24, 28)


def size(line, bold=False):
    return sum(width(c) + bold for c in line) - 1


def render(prose, steps, hint):
    """Independent pixel masks for the three text colors on the console."""
    count = len(prose) + len(steps)
    columns = hint and len(steps) == 4 and all(size(s, True) <= 96 for s in steps)
    rows_used = count - 2 if columns else count
    y = 54 if rows_used < 6 else 50
    spacing = min(12, 17 - rows_used)
    masks = {c: set() for c in (WHITE, GOLD, ICE)}
    for line in prose:
        masks[WHITE].update(pixels(line, 17, y))
        y += spacing
    y += 5 if rows_used <= 6 else 0
    for i, line in enumerate(steps):
        accent = hint or i == len(steps) - 1
        bold = accent and size(line, True) <= 206
        cx = (68, 172)[i % 2] if columns else 120
        masks[GOLD if accent else ICE].update(pixels(line, cx - size(line, bold) // 2, y, bold))
        if not columns or i % 2:
            y += spacing
    assert all(17 <= x <= 223 and 49 <= y < 124 for mask in masks.values() for x, y in mask)
    return masks


def check_page(image, masks, case, tag):
    actual = {c: set() for c in masks}
    for y in range(48, 124):
        for x in range(14, 226):
            c = tuple(ch >> 3 for ch in image.getpixel((x, y)))
            if c in actual:
                actual[c].add((x, y))
    assert actual == masks, (
        case,
        tag,
        [(k, len(v - actual[k]), len(actual[k] - v)) for k, v in masks.items()],
    )


def verify(recordings=True, sweep=None):
    data = ROM.read_bytes()
    digest = sha256(data).hexdigest()
    assert len(data) <= 32 * 1024 * 1024
    symbols = {}
    for line in subprocess.check_output(["nm", "-C", ROM.with_suffix(".elf")], text=True).splitlines():
        if re.match("^[0-9a-f]{8} ", line):
            address, _, name = line.split(maxsplit=2)
            symbols[name] = int(address, 16) - 0x08000000
    puzzles = load_dos(DOS)[2]
    messages = catalog(puzzles)
    base = "reef::guides::"
    seen, native = set(), {}

    def read_page(location):
        pos = symbols[base + "pages"] + location * 2
        header = struct.unpack_from("<H", data, pos)[0]
        intro, count = divmod(header, 16)
        assert 1 <= intro <= count <= 8
        result = []
        for i in struct.unpack_from(f"<{count}H", data, pos + 2):
            start = struct.unpack_from("<I", data, symbols[base + "lines"] + 4 * i)[0] - 0x08000000
            assert 0 <= start < len(data)
            text = data[start : data.index(0, start)].decode("ascii")
            assert text and size(text) <= 206, text
            result.append(text)
        return result[:intro], result[intro:]

    def check(table, index, expected, answer):
        offsets = struct.unpack_from("<HH", data, symbols[base + table] + 4 * index)
        for i, source in enumerate(expected):
            if not source:
                assert offsets[i] == 0 and table == "station" and i == 0
                continue
            prose, steps = read_page(offsets[i])
            assert " ".join(prose + steps).split() == source.split(), (table, index, source)
            if (offsets[i], i) not in seen:
                render(prose, steps, i == 0)
                seen.add((offsets[i], i))
            if i == 1:
                # Match the entire final value, including signs, denominator,
                # any leading clock zeros and the handheld decimal precision.
                last = source.splitlines()[-1].removesuffix(".")
                assert re.search(r"(?<![-\d./])" + re.escape(answer) + r"(?![\d./])", last), (
                    table,
                    index,
                    last,
                    answer,
                )
        return offsets

    for table, banks in (
        ("bank", range(44, 176)),
        ("codes", (44, 45)),
        ("alerts", (52, 53, 65)),
        ("extra", [b for group in ASSISTED_BANKS for b in group]),
    ):
        idx = 0
        for bank in banks:
            for row, r in enumerate(rows(puzzles[bank])):
                if table == "bank":
                    answer = decode(bank, r)[-1].split("=")[-1].strip()
                elif table == "codes":
                    value, op = struct.unpack_from("<HH", data, symbols["codes_bin"] + 14 * idx + 10)
                    answer = f"{value}/{op >> 8}" if op >> 8 else str(value)
                else:
                    record = (
                        symbols["alerts_bin"] + idx * 8 + 6
                        if table == "alerts"
                        else symbols["questions_bin"] + 32 + idx * 130 + 128
                    )
                    answer = str(struct.unpack_from("<H", data, record)[0])
                offsets = check(table, idx, explain(messages, bank, r, table != "bank"), answer)
                if table == "bank":
                    native[bank, row] = offsets
                idx += 1
        print(f"Verified {idx} {table} rows.")
    stations = []
    for assisted in (False, True):
        table = "assisted_station" if assisted else "station"
        for index, expected in enumerate(lock_guides(messages, puzzles, assisted)):
            start = symbols["locks_bin" if assisted else "station_dials_bin"]
            family, stride, slot = data[start + 67 * index + 64 : start + 67 * index + 67]
            if assisted:
                answer = str(family + stride * slot)
            else:
                pos = start + 116 * 67 + (family * 8 + slot) * 6
                answer = data[pos : pos + 6].split(b"\0")[0].decode()
            offsets = check(table, index, expected, answer)
            if not assisted:
                stations.append(offsets)
        print(f"Verified {index + 1} {table} stages.")
    print(f"{len(seen)} distinct hint or solution layouts fit the console and match their source.")
    if sweep is not None:
        with sweep.open("rb") as source:
            for key, pages in native.items():
                for i, offset in enumerate(pages):
                    expected = bytearray(212 * 76)
                    masks = render(*read_page(offset), i == 0)
                    for value, color in enumerate((WHITE, GOLD, ICE), 1):
                        for x, y in masks[color]:
                            expected[(y - 48) * 212 + x - 14] = value
                    actual = source.read(len(expected))
                    assert actual == expected, (key, "solution" if i else "hint",
                                                  sum(a != b for a, b in zip(actual, expected)))
            assert not source.read(1)
        print(f"All {len(native)} rendered hints and {len(native)} worked solutions matched.")
    if not recordings:
        return
    with (ROOT / "tools/first_voyage.csv").open() as stream:
        dials = {
            r["run"]: (int(r["bank"]), int(r["row"])) for r in csv.DictReader(stream) if r["signal"] == "0"
        }
    samples = 0
    for case in ("correction", "help", "distance", "sequence", "ballast-help", "lock", "timeout", "lock2"):
        (folder,) = (BASE / case).glob("v??")
        assert (folder / "rom.sha256").read_text().strip() == digest
        for j, event in enumerate((folder / "gba.events").read_text().splitlines()):
            row = event.split()
            screen = int(row[4])
            if screen not in (4, 10, 16):
                continue
            if screen == 10:
                bank, index = dials[folder.name]
                position = sum(puzzles[i][0] for i in range(40, bank)) + index
                pair = stations[2 * position + int(row[13])]
            else:
                pair = native[int(row[21]), int(row[22])]
            masks = render(*read_page(pair[screen != 16]), screen == 16)
            check_page(snapshot(folder, j, False), masks, case, row[1])
            samples += 1
    assert samples >= 12
    print(f"{samples} captured hints, rereads and solutions matched every expected glyph pixel.")


if __name__ == "__main__":
    verify()
