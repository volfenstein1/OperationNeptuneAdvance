"""Resolve the DOS instructional text and arithmetic for each playable question."""

import json
import math
import re
import struct
from itertools import pairwise

from education import ROOT, dial_strings, program
from education import number as dial_value
from inspect_dos import DOS, load_dos, require
from mission_data import ASSISTED_BANKS
from question_banks import decode, display, number, rows
from transmissions import catalog, lines


def fill(template, values):
    text = re.sub(r"[\x80-\x8f]", lambda m: str(values[ord(m[0]) - 128]), template)
    # The original highlights individual terms with FF. The reader uses
    # color for the steps and final answer, including the entire expression.
    text = text.replace("\xff", "").strip()
    require(text and all(c == "\n" or 32 <= ord(c) < 127 for c in text), repr(text))
    return text


def explain(messages, bank, r, assisted=False):
    """Each topic numbers its own substitutions. Hint and answer can differ."""
    topic, level = divmod(bank - 40, 4)
    text = messages[topic]

    def pair(h, s, hint=(), solution=None):
        return fill(text[h], hint), fill(text[s], hint if solution is None else solution)

    def u(i):
        return int.from_bytes(r[i : i + 2], "little")

    def n(i):
        return number(r, i)

    def d(i):
        return display(n(i), r[i] == 1)

    if topic == 1:
        op = r[28]
        positions = (0, 7, 14, 21, 36, 29)
        values = [d(i) for i in positions]
        if assisted and r[29]:
            # Assisted asks for the numerator over a fixed denominator.
            den = math.lcm(*(r[i + 4] or 1 for i in positions))
            values = [f"{int(n(i) * den)}/{den}" for i in positions]
        if op < 4:
            if n(29) < 0:
                values[5] = f"({values[5]})"
            return pair((6 if not level else 1) + op, 9 + op, values[:4] + values[5:], values)
        steps = [display(n(b) - n(a)) for a, b in pairwise(positions[:5])]
        return pair(5, 13, values[:4] + steps, values[:5] + steps)
    if topic == 2:
        return pair(1, 2, [*r[:6], sum(r[:6]), d(7)])
    if topic == 3:
        return pair(1 + level, 5 + level, [r[0], r[1], d(2), int(n(2) * 60)])
    if topic == 4:
        return pair(1, 2, [u(0), u(2)])
    if topic == 5:
        return pair(2 + bool(level), 4 + bool(level), {0: d(0), 1: d(7), 4: d(14), 5: d(21)})
    if topic == 6:
        return pair(1, 2, [d(0), d(7), d(14)])
    if topic == 7:
        variant = (0, 2, 1, 2)[level]
        total = sum(n(i) for i in range(0, 35, 7))
        return pair(3 + variant, 6 + variant, [display(total, bool(r[35])), d(42)])
    if topic == 8:
        unit = ("inches", "yards", "feet", "kilometers", "fathoms")[r[0]]
        return pair(1 + r[0], 6 + r[0], [unit], [d(1), d(8)])
    if topic == 9:
        axis = "latitude" if r[0] else "longitude"
        i = 1 + 7 * r[0]
        a, b = sorted((i, i + 14), key=n)
        hint, solution = pair(
            1,
            2,
            ["approximate " if level else "", axis],
            ["Approximate d" if level else "D", axis, d(a), d(b), d(29)],
        )
        # The original describes one subtraction order even when the chart
        # runs the other way. The accepted answer is an unsigned distance.
        if a != i:
            hint += " Use the positive difference."
        return hint, solution
    if topic == 10:
        return pair(1, 2, [d(0), d(7), display(n(0) - n(7), bool(r[21])), d(14), d(28)])
    if topic == 11:
        variant = {(0, 0): 2, (1, 1): 3, (0, 2): 4, (2, 1): 5}[r[2], r[3]]
        unit = ("hour", "day", "week")[r[2]]
        return pair(
            1,
            variant,
            [u(0), unit, ("minutes", "hours", "seconds")[r[3]], "an hour" if not r[2] else "a " + unit],
            [u(0), u(4)],
        )
    if topic == 12:
        start, change, end = struct.unpack("bbb", r)
        if assisted:
            start, change, end = change, -min(start, end), max(start, end)
        down = end < start
        return pair(2 + down, 4 + down, [change], [start, change, end])
    if topic == 13:
        return pair(2 + r[14], 4 + r[14], [d(0), d(7)])
    if topic == 14:
        pct = level != 1
        return pair(2 + pct, 4 + pct, [r[1], r[0], d(2), display(n(2) / 100) if pct else ""])
    if topic == 15:
        return pair(4 + r[7], 9 + r[7], [d(0), d(8)])
    if topic == 16:
        extra = bool(u(2))
        return pair(
            1 + extra,
            3 + extra,
            {
                0: u(0),
                3: d(12),
                4: display(u(0) * n(12), bool(r[12])),
                5: u(2),
                8: d(19),
                9: display(u(2) * n(19), bool(r[19])),
                10: d(40),
            },
        )
    if topic == 17:
        variant = 2 * (level == 3) + (r[1] == 0)
        food = text[13:15]
        return pair(4 + variant, 8 + variant, food + [("1/3", "1/2", "1/4")[r[0]]], food + [d(1)])
    if topic == 18:
        return pair(1, 2, [f"{r[0]}/10", u(1), d(10)])
    if topic == 19:
        variant = {116: int(r[0] != 0), 117: 2, 118: 4 if r[0] == 2 else 3, 119: 6 if r[0] == 1 else 5}[
            bank
        ]
        a, b = sorted((1, 8), key=n)
        return pair(
            2 + variant, 9 + variant, {0: d(b), 1: d(a), 5: display(n(36)) if bank == 117 else d(36)}
        )
    if topic == 20:
        today, yesterday = (u(2), u(0)) if assisted else (u(0), u(2))
        variant = 2 * (today > yesterday) + bool(level)
        return pair(4 + variant, 8 + variant, [today, yesterday, u(4), display(n(13) / 100), d(13)])
    if topic == 21:
        variant = (0, 2, 4, 5)[level] + bool(u(0))
        return pair(6 + variant, 12 + variant, [u(2 * i) for i in range(7)])
    if topic == 22:
        angle = u(2) + (1 if r[4] else -1) * u(0)
        variant = r[4] + 2 * (angle != u(5))
        hint, solution = pair(2 + variant, 6 + variant, [u(0), u(5), u(2)])
        if angle != u(5):
            first = f"{u(2)}~ {'+' if r[4] else '-'} {u(0)}~ = {angle}~"
            step = f"{angle}~ {'+' if angle < u(5) else '-'} 360~ = "
            solution = solution.replace("\n", f"\n{first}\n{step}", 1)
        return hint, solution
    if topic == 23:
        port = not assisted and r[3]
        return pair(2 + port, 4, [r[0], u(1)], ["port" if port else "starboard", u(1), f"{r[0]:02}", d(11)])
    if topic == 24:
        arrival = bool(r[0])
        time = f"{u(9):04}"
        return pair(
            2 + arrival,
            4 + arrival,
            [d(2), time, r[0], r[1], "", ""],
            [d(2), time, f"{u(11):04}", r[0], r[1], "", ""],
        )
    if topic == 25:
        variant = 2 if level else int(bool(r[18]))
        return pair(3 + variant, 6 + variant, [u(14), u(16)])
    if topic in (26, 27):
        gain = topic == 27
        variant = level - 1
        values = [r[0], d(1), r[-2], r[-2] if gain else r[-1], r[-1]]
        return pair(2 + gain + variant, 4 + 2 * gain + variant, [d(1)], values)
    if topic in (28, 29):
        # Match the selected boxes in Lesson::ballast_solution.
        weights = [1, 1, 1, 1, 5, 5, 10, 25, 25, 25] if level in (0, 2) else [1 << i for i in range(10)]
        mass = lambda v: f"0.{v:02}" if level == 2 else str(v)
        left, terms = u(0), []
        for weight in reversed(weights):
            if left >= weight:
                terms.append(mass(weight))
                left -= weight
        require(not left, "no ballast solution")
        return pair(
            1 + bool(level), 3, [mass(u(0))], ["", " = " + mass(u(0)), " + ".join(terms)] + [""] * 9
        )
    if topic == 30:
        variant = (0, 0, 1, 3)[level]
        return pair(
            2 + variant,
            6 + variant,
            {0: r[0], 1: r[1], 2: r[2], 3: math.prod(r[:3]), 8: u(10), 9: r[12] if level == 3 else 0},
        )
    if topic == 31:
        return pair(10 + r[9], 20 + r[9], r)
    if topic in (32, 33):
        ratio = f"{r[0]}/{r[1]}"
        return pair(2 + bool(r[9]), 5 + (ratio != d(9)) if r[9] else 4, [r[0], r[1], ratio, d(9)])
    raise ValueError(bank)


def lock_guides(messages, puzzles, assisted):
    """Expand both numbers of each combination in station_data/locks.bin order."""
    exe = program()
    inner, outer = dial_strings(exe, 0x2145), dial_strings(exe, 0x22C5)
    for bank in range(40, 42 if assisted else 44):
        for row in rows(puzzles[bank]):
            family = row[0]
            for begin in (1, 24):
                stage = row[begin : begin + 23]
                # Assisted uses the numerators alone on the twelfths dial.
                nums = [s.split("/")[0] if assisted else s for s in inner[family]]
                fields = [nums[stage[0]]]
                value = dial_value(fields[0])
                partial = []
                for k in (1, 3, 5, 7):
                    op, index = stage[k : k + 2]
                    if not op:
                        break
                    term = nums[index]
                    fields.extend(["?+-x"[op], term])
                    rhs = dial_value(term)
                    value = (None, value + rhs, value - rhs, value * rhs)[op]
                    partial.append(display(value, family in (3, 6, 9, 10)))
                result = outer[family][index]
                if assisted:
                    result = result.split("/")[0]
                require(dial_value(result) == value, f"wrong lock answer {fields}")
                template = messages[0][4 + family]
                if family == 3:
                    if assisted:
                        template = "Combination number:\n\x80 \x81 \x82\n= \x83"
                        partial = [result]
                    else:
                        # The DOS fraction bar spans the numerator on the
                        # next line. Typeset it horizontally on the handheld.
                        template = template.replace(
                            "\xff\x83 \x81 \x84\xff\n   \x85", "(\x83 \x81 \x84)/\x85"
                        )
                        partial = [fields[0].split("/")[0], fields[2].split("/")[0], 12, result]
                elif len(fields) == 3:
                    # Show the unreduced ratio in the intermediate step.
                    if family in (6, 9, 10):
                        den = 10 if family == 6 else stage[13]
                        require(den and (value * den).denominator == 1, "bad intermediate denominator")
                        partial = [f"{int(value * den)}/{den}"]
                    partial.append(result)
                else:
                    partial[-1] = result
                worked = fill(template, fields + partial)
                hint = ""
                if assisted:
                    step = fields[0] if len(fields) == 3 else partial[-2]
                    hint = "Check the last step. Stop the wheel on the correct answer.\n"
                    hint += " ".join([step, *fields[-2:], "= ?"])
                yield hint, messages[0][1] + "\n" + worked


def layout(text, intro):
    """Keep the source equation breaks, then wrap prose within the console."""
    source = text.splitlines()
    prose = lines(" ".join(source[:intro]), 206)
    # Keep the final operand attached to the words describing it.
    if len(prose) > 1 and len(prose[-1]) < 9:
        left = prose[-2].split()
        while len(left) > 1 and len(prose[-1]) < 14:
            candidate = left[-1] + " " + prose[-1]
            if len(lines(candidate, 206)) != 1:
                break
            prose[-1] = candidate
            left.pop()
        prose[-2] = " ".join(left)
    steps = [line for step in source[intro:] for line in lines(step, 206)]
    require(len(prose) + len(steps) <= 8, f"guide exceeds panel: {text!r}")
    require(" ".join(prose + steps).split() == text.split(), f"guide lost words: {text!r}")
    return prose, steps


def build(puzzles, destination):
    messages = catalog(puzzles)
    # Share entire pages (many prompts are independent of the row) and
    # repeated lines. Each page starts with the prose and total line counts.
    pool, index, pages = {}, {}, []

    def page(text, intro):
        prose, steps = layout(text, intro)
        words = tuple(prose + steps)
        key = (len(prose), words)
        if key not in index:
            index[key] = len(pages)
            pages.append(16 * len(prose) + len(words))
            pages.extend(pool.setdefault(s, len(pool)) for s in words)
        return index[key]

    def cards(banks, assisted=False):
        for bank in banks:
            for row, r in enumerate(rows(puzzles[bank])):
                hint, worked = explain(messages, bank, r, assisted)
                if not assisted:
                    answer = decode(bank, r)[-1].split("=")[-1].strip()
                    require(answer in worked.splitlines()[-1], f"wrong result {bank}/{row}: {worked}")
                hint_intro = 1 if bank < 48 else len(hint.splitlines())
                yield page(hint, hint_intro), page(worked, 1)

    def locks(assisted):
        for hint, worked in lock_guides(messages, puzzles, assisted):
            yield page(hint, 1) if hint else 0, page(worked, 2)

    output = [
        "// Generated from NEP002.DAT and ON.EXE by tools/explanations.py.",
        "namespace reef::guides {",
        "struct Guide { unsigned short hint, worked; };",
    ]
    counts = []
    for name, table in (
        ("bank", cards(range(44, 176))),
        ("codes", cards((44, 45), True)),
        ("alerts", cards((52, 53, 65))),
        ("extra", cards([b for group in ASSISTED_BANKS for b in group], True)),
        ("station", locks(False)),
        ("assisted_station", locks(True)),
    ):
        values = list(table)
        counts.append(len(values))
        output.append(f"inline constexpr Guide {name}[] = {{")
        output.extend(f"    {{{a}, {b}}}," for a, b in values)
        output.append("};")
    require(max(len(pages), len(pool)) < 65536, "guide index overflow")
    output.append("inline constexpr unsigned short pages[] = {")
    for i in range(0, len(pages), 16):
        output.append("    " + ", ".join(map(str, pages[i : i + 16])) + ",")
    output.extend(["};", "inline constexpr const char* lines[] = {"])
    output.extend("    " + json.dumps(line) + "," for line in pool)
    output.extend(["};", "}", ""])
    destination.write_text("\n".join(output))
    print(
        f"Built {counts[0]} question guides, {sum(counts[1:4])} Assisted rows, "
        f"{sum(counts[4:])} lock guides, {len(pool)} distinct lines."
    )


if __name__ == "__main__":
    build(load_dos(DOS)[2], ROOT / "generated/explanations.h")
