"""Build controller inputs for a real seeded file from the DOS records."""

import sys
from functools import lru_cache

from dos_controls import TESTS, questions, route

sys.path.insert(0, str(TESTS.parent / "tools"))
from education import program, selection
from inspect_dos import DOS, load_dos
from question_banks import decode, rows


@lru_cache
def tables():
    levels, options = selection(program())
    return levels, options, load_dos(DOS)[2]


def mix(state):
    state &= 0xFFFFFFFF
    state = ((state ^ (state >> 16))*0x7FEB352D) & 0xFFFFFFFF
    state = ((state ^ (state >> 15))*0x846CA68B) & 0xFFFFFFFF
    return state ^ (state >> 16)


def pick(seed, delivery, signal, voyage=0):
    levels, choices, puzzles = tables()
    level = levels[delivery // 3]
    options = choices[signal*8+level*2:signal*8+level*2+2]
    previous = None
    for sector in range(levels.index(level)*3, delivery+1):
        state = mix((voyage*30 + sector)*62 + signal + seed*0x9E3779B9)

        def draw():
            nonlocal state
            state = (state*0x015A4E35+1) & 0xFFFFFFFF
            return (state >> 16) & 0x7FFF

        bank = 40 + 4*options[draw() % 2] + level
        count = puzzles[bank][0]
        index = draw() % count
        if (bank, index) == previous and count > 1:
            index = (index + 1 + draw() % (count-1)) % count
        previous = (bank, index)
    return bank, index, list(rows(puzzles[bank]))[index]


def seeded_route(expert, sector, seed):
    if sector == 15:
        return route(expert, sector)
    delivery = sector + 15*expert
    prompts = []
    for item in questions(expert, sector):
        signal = int(item["signal"])
        bank, _, raw = pick(seed, delivery, signal)
        value, _, weights = decode(bank, raw)[4:7]
        panel = ("", "small", "binary", "cents")[weights]
        prompts.append({"signal": str(signal), "answer": str(value), "panel": panel})
    _, _, pair = pick(seed, delivery, 0)
    slots = [next(pair[start+k+1] for k in (1, 3, 5, 7) if not pair[start+k])
             for start in (1, 24)]
    return route(expert, sector, prompts, slots)
