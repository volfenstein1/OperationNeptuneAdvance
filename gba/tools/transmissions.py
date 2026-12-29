"""Resolve DOS alert templates against the same rows as the GBA instruments."""

import json
import re
import struct

from inspect_dos import blocks, require
from mission_data import ASSISTED_BANKS
from question_banks import display, number, rows


def catalog(puzzles):
    # NEP002 text records 6..39 correspond to the 34 groups of four banks.
    return [[entry[2:-1].replace(b"\x0c", b"~").decode("latin1")
             for entry in blocks(puzzles[i], 2)] for i in range(6, 40)]


def resolve(messages, bank, r, assisted=False):
    topic, level = divmod(bank - 40, 4)
    text = messages[topic]
    variant, reply, fields = 0, -1, {}

    def u(i):
        return int.from_bytes(r[i:i+2], "little")

    def d(i):
        return display(number(r, i), r[i] == 1)

    # Each topic has its own field numbering and variants. The last record
    # is normally the ship's confirmation. Some banks end with unit labels.
    if topic in (0, 1):
        reply = None
    elif topic == 3:
        fields = {0: r[0], 1: r[1], 2: "minutes" if level else "hours"}
    elif topic == 4:
        fields = {0: u(0)}
    elif topic == 5:
        variant = int(level != 0)
        fields = {0: d(0), 1: d(7)}
    elif topic == 7:
        variant = (0, 2, 1, 2)[level]
        reply = 10 if variant == 2 else 9
    elif topic == 8:
        fields = {0: ("inches", "yards", "feet", "kilometers", "fathoms")[r[0]]}
    elif topic == 9:
        fields = {0: "approximate " if level else "", 1: "latitude" if r[0] else "longitude"}
    elif topic == 11:
        fields = {0: u(0), 1: ("hour", "day", "week")[r[2]],
                  2: ("minutes", "hours", "seconds")[r[3]]}
    elif topic == 12:
        start, change, end = struct.unpack("bbb", r)
        if assisted:
            # The unsigned Assisted exercise uses the middle operand as
            # its initial reading and asks for the positive difference.
            variant, fields = 1, {0: -min(start, end)}
        else:
            variant, fields = int(end < start), {0: change}
    elif topic == 13:
        variant = r[14]
    elif topic == 14:
        variant = int(level != 1)
    elif topic == 15:
        variant = r[7] - 1
    elif topic == 17:
        variant = 2 * (level == 3) + (r[1] == 0)
        fields = {0: text[13], 1: text[14]}
        reply = 12
    elif topic == 19:
        variant = int(bank == 118 and r[0] == 2)
        fields = {0: text[17 + r[0]]}
        reply = 16
    elif topic == 20:
        # The Assisted panel lists these readings in reverse order.
        increase = u(2) > u(0) if assisted else u(0) > u(2)
        variant = 2 * increase + (level != 0)
    elif topic == 21:
        variant = (0, 2, 4, 5)[level] + bool(u(0))
    elif topic == 22:
        variant = r[4]
        fields = {0: u(0), 2: u(2)}
    elif topic == 23:
        variant = 0 if assisted else r[3]
        fields = {0: r[0], 1: u(1)}
    elif topic == 24:
        variant = int(bool(r[0]))
        fields = {0: d(2), 1: f"{u(9):04}", 2: r[0], 3: r[1], 5: ""}
    elif topic == 25:
        variant = 2 if level else int(bool(r[18]))
    elif topic in (26, 27):
        variant = level - 1
        fields = {0: d(1)}
    elif topic in (28, 29):
        fields = {0: f"0.{u(0):02}" if level == 2 else u(0)}
    elif topic == 30:
        variant = int(level == 2)
    elif topic == 31:
        variant = r[9]
    elif topic in (32, 33):
        variant = int(bool(r[9]))
    else:
        require(topic in (2, 6, 10, 16, 18), f"unknown transmission topic {topic}")

    prompt = re.sub(r"[\x80-\x8f]", lambda m: str(fields[ord(m[0])-128]), text[variant])
    if topic == 0:
        # The footer says Begin on arrival and Resume lock on a reread.
        prompt = prompt.removesuffix("\nPress ENTER to begin.").replace("SPACEBAR", "A or Start")
    heading, body = prompt.split("\n", 1)
    return heading, " ".join(body.split()), text[reply] if reply is not None else ""


def lines(s, limit):
    # Conservative upper bound for the 5x7 cockpit font. Leave numbers,
    # punctuation and units intact. Never split or discard an overlong word.
    widths = {" ": 4, "i": 2, "l": 3, ".": 3, ",": 3, "'": 2, "!": 2}
    result, used = [], 0
    for word in s.split():
        size = sum(widths.get(c, 6) for c in word)
        require(size <= limit, f"oversize word {word}")
        if not result or used + 4 + size > limit:
            result.append(word)
            used = size
        else:
            result[-1] += " " + word
            used += 4 + size
    return result


def layout(message):
    heading, body, reply = message
    require(all(32 <= ord(c) < 127 for c in heading+body+reply), f"unsupported glyph in {message!r}")
    require(heading.endswith(":") and len(heading)*7 <= 200, f"invalid heading {heading}")
    # Start each sentence on its own line when space allows.
    page = [line for sentence in re.split(r"(?<=[.?!]) (?=[A-Z])", body)
            for line in lines(sentence, 200)]
    if len(page) > 6:
        page = lines(body, 200)
    response = lines(reply, 208)
    require(len(page) <= 6 and len(response) <= 3, f"transmission overflow {message}")
    require(" ".join(page) == body and " ".join(response) == reply, f"missing text in {message}")
    return heading, "\n".join(page), "\n".join(response)


def build(puzzles, destination):
    messages = catalog(puzzles)

    def card(bank, r, assisted=False):
        values = layout(resolve(messages, bank, r, assisted))
        if assisted:
            require(values[2].count("\n") <= 1, "no space for Assisted calculation")
        return "{" + ", ".join(map(json.dumps, values)) + "}"

    def cards(banks, assisted=False):
        return [card(bank, r, assisted) for bank in banks for r in rows(puzzles[bank])]

    # Match bank_lessons and both packed Assisted directories exactly. C++
    # pools the repeated strings across all three tables.
    lessons = cards(range(44, 176))
    alerts = cards((52, 53, 65))
    extra = cards([bank for group in ASSISTED_BANKS for bank in group], True)
    output = ["// Generated from NEP002.DAT by tools/transmissions.py.", "namespace reef {",
              "struct Transmission { const char* title; const char* body; const char* reply; };",
              "inline constexpr Transmission station_message = " + card(40, b"") + ";"]
    for name, table in (("bank_messages", lessons), ("alert_messages", alerts), ("extra_messages", extra)):
        output.append(f"inline constexpr Transmission {name}[] = {{")
        output.extend(f"    {entry}," for entry in table)
        output.append("};")
    output.extend(["}", ""])
    destination.write_text("\n".join(output))
    print(f"Validated {len(lessons)} DOS transmissions, {len(alerts)+len(extra)} Assisted rows and station alert.")
