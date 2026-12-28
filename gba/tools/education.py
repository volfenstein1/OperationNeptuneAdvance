"""Read the English DOS question selector and both station dials."""

import argparse
import csv
import struct
from fractions import Fraction
from pathlib import Path
from zipfile import ZipFile

from inspect_dos import DOS, load_dos, require
import question_banks
import transmissions

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "generated/data"
DS = 0x26A30
COUNTS = (15, 15, 13, 15)


def program():
    with ZipFile(DOS) as archive:
        member, = (s for s in archive.namelist() if Path(s).name.upper() == "ON.EXE")
        return archive.read(member)


def selection(exe):
    # 0x594b sets a difficulty per zone. 0xf812 indexes two topics for
    # each (signal, difficulty), 0xf929 selects the corresponding bank.
    levels = exe[DS + 0x94:DS + 0x9E]
    choices = exe[DS + 0x1AD9:DS + 0x1AD9 + 62*8]
    require(levels == bytes([0,0,1,1,1,2,2,2,3,3]), "unrecognized DOS difficulty progression")
    require(max(choices) <= 33 and choices[:8] == bytes(8), "invalid topic table")
    return levels, choices


def dial_strings(exe, base):
    # Segment-relative far pointers share the same data segment.
    result = []
    for i in range(96):
        address = DS + struct.unpack_from("<H", exe, DS + base + i*4)[0]
        value = exe[address:address+6].split(b"\0",1)[0].decode("ascii")
        require(0 < len(value) <= 5, "invalid dial label")
        result.append(value)
    return [result[i:i+8] for i in range(0, 96, 8)]


def number(text):
    if text.endswith("%"):
        return Fraction(text[:-1])/100
    return Fraction(text)


def station_data(exe, puzzles):
    inner = dial_strings(exe, 0x2145)
    outer = dial_strings(exe, 0x22C5)
    output = bytearray()
    for bank, count in enumerate(COUNTS, 40):
        raw = puzzles[bank]
        require(len(raw) == 1+47*count and raw[0] == count, "unexpected station bank")
        for offset in range(1, len(raw), 47):
            row = raw[offset:offset+47]
            family = row[0]
            for start in (1, 24):
                stage = row[start:start+23]
                terms = inner[family]
                equation = terms[stage[0]]
                value = number(equation)
                hint = equation
                for k in (1, 3, 5, 7):
                    op, index = stage[k:k+2]
                    if not op:
                        break
                    token = ("", "+", "-", "x")[op]
                    term = terms[index]
                    rhs = number(term)
                    hint = f"{value} {token} {term}"
                    equation += f" {token} {term}"
                    value = (value, value+rhs, value-rhs, value*rhs)[op]
                require(not op and index < 8, "invalid lock stage")
                expected = number(outer[family][index])
                require(value == expected, f"bank {bank} row {offset//47} {equation} != {expected}")
                require(max(len(equation), len(hint)) < 32, "lock equation too long")
                output.extend(struct.pack("<32s32sBBB", equation.encode(), hint.encode(), family, 0, index))
    for labels in outer:
        for text in labels:
            output.extend(struct.pack("<6s", text.encode()))
    return output


def inventory(puzzles, choices, target):
    """List stored rows separately from rows reachable via the selector."""
    topics = (
        "Station locks", "Canister sequences", "Average speed", "Travel time",
        "Pressure", "Power use", "Sounder", "Mass", "Depth conversion",
        "Coordinates", "Volcano", "Radio", "Refrigeration", "Temperature conversion",
        "Barnacles", "Rounding", "Distance", "Pie chart", "Oil", "Crack length",
        "Toxicity graph", "Water supply", "Heading", "Side ballast", "Clock",
        "Toxicity trend", "Speed change", "Speed adjustment", "Ballast", "Ballast",
        "Food storage", "Search area", "Search fraction", "Search fraction",
    )
    with target.open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(("Bank", "Topic", "Description", "Level", "Rows", "Bytes per row", "Signals"))
        for bank in range(40, 176):
            topic, level = divmod(bank - 40, 4)
            signals = [str(i) for i in range(62)
                       if topic in choices[i*8+level*2:i*8+level*2+2]]
            raw = puzzles[bank]
            count = raw[0]
            require(count or not signals, f"empty bank {bank} in selector")
            if count:
                size, extra = divmod(len(raw)-1, count)
                require(size and not extra, f"irregular bank {bank}")
                writer.writerow((bank, topic, topics[topic], level, count, size, " ".join(signals)))


def initial_rows(puzzles, levels, choices):
    # First visit per signal. Unobserved entries are filled by the selector.
    table = bytearray([255]) * (30*62*2)
    with Path(__file__).with_name("first_voyage.csv").open() as source:
        for record in csv.DictReader(source):
            name = record["run"]
            dive = int(name[1:]) + 15*(name[0] == "e")
            signal, bank, row = (int(record[key]) for key in ("signal", "bank", "row"))
            topic, level = divmod(bank-40, 4)
            base = signal*8 + 2*level
            require(level == levels[dive//3] and topic in choices[base:base+2],
                    f"{name} signal {signal} cannot select bank {bank}")
            require(0 <= row < puzzles[bank][0], "row outside DOS bank")
            offset = 2*(dive*62+signal)
            require(table[offset] == 255, "duplicate signal")
            table[offset:offset+2] = bytes((bank, row))
    return table


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inventory", type=Path)
    args = parser.parse_args()
    exe = program()
    puzzles = load_dos(DOS)[2]
    levels, choices = selection(exe)
    if args.inventory:
        inventory(puzzles, choices, args.inventory)
    DATA.mkdir(parents=True, exist_ok=True)
    (DATA/"station_dials.bin").write_bytes(station_data(exe, puzzles)+levels+choices+initial_rows(puzzles, levels, choices))
    question_banks.build(puzzles, DATA.parent / "lesson_bank.h")
    transmissions.build(puzzles, DATA.parent / "transmissions.h")
    print("Validated 116 lock stages, 12 dial families and 62 signal records.")
