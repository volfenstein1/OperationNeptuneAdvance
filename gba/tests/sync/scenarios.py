"""Input measured in six-interrupt DOS swimming steps, starting at the dock."""

import csv
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / "build" / "comparison"
ROM = ROOT / "OperationNeptuneAdvance.gba"
EXE_HASH = "b9f05bedaae7efb5dee504887c11e38cb07448c4c5eb09a734206b20abbd66f8"
# Uppercase adds a Space press. All directions correspond to physical keys.
KEYS = dict(zip("irludwesc", (0, 16, 32, 64, 128, 96, 80, 160, 144), strict=True))
ZONES = ("Dragon Reef", "Fossil Trench", "Limestone Ridge", "Sea Forest", "Hammerhead")
RUNS = {
    "motion": (
        "Thrust and coast",
        "i" * 5 + "u" * 7 + "i" * 16 + "r" * 8 + "i" * 18 + "l" * 7 + "i" * 9,
    ),
    "brake": (
        "Reverse thrust",
        "r" * 9 + "l" * 11 + "r" * 5 + "i" * 15 + "u" * 4 + "d" * 6 + "i" * 14,
    ),
    "reef": (
        "Rock contact",
        "u" * 18 + "i" * 3 + "l" * 20 + "i" * 3 + "d" * 23 + "i" * 3 + "r" * 20,
    ),
    "edge": ("Room crossing and return", "u" * 6 + "i" * 14 + "r" * 39 + "l" * 43 + "i" * 4),
    "tide": ("Expert downcurrent", "r" * 13 + "i" * 18 + "d" * 14 + "i" * 29),
    "hit": ("Repeat enemy contact", "u" * 6 + "i" * 14 + "r" * 10 + "i" * 62),
    "fish": ("Ink hit and recovery", "u" * 6 + "i" * 12 + "I" + "i" * 83),
    "burst": (
        "Rapid fire and turning",
        "i" * 6 + "IiiIiiI" + "i" * 18 + "u" * 5 + "U" + "u" * 3 + "i" * 20 + "lLlLlL" + "i" * 17,
    ),
    "dive": ("Downward fire", "i" * 6 + "d" * 3 + "D" + "i" * 26),
    "port": (
        "Left-facing fire",
        "r" * 13 + "i" * 22 + "LlLll" + "u" + "i" * 13 + "uU" + "i" * 19 + "dD" + "i" * 19,
    ),
    "salvo": ("Two shots at one target", "u" * 6 + "i" * 12 + "IiI" + "i" * 72),
    "clean": ("Music and idle patrols", "u" * 6 + "i" * 96),
}


# Sector numbers within a campaign are zero based. The binary orders
# the fifteen regular sectors of each campaign before the two finales.
STAGES = {"tide": 23}
for index, script in enumerate((HERE / "dives.txt").read_text().splitlines()):
    expert, sector = divmod(index, 16)
    name = ("e" if expert else "v") + f"{sector:02}"
    zone, part = divmod(sector, 3)
    title = ("Expert" if expert else "Voyager") + "  /  "
    if sector == 15:
        title += "Sharks and the artifact" if expert else "Substance X"
    else:
        title += f"{ZONES[zone]} {part + 1}"
    STAGES[name] = index
    RUNS[name] = (title, script)
assert index == 31 and all(script for _, script in RUNS.values())


def stage(name):
    return divmod(STAGES.get(name, 0), 16)


def dos_code(name):
    expert, sector = stage(name)
    return 60 + 2 * expert if sector == 15 else 30 * expert + 2 * sector


def request(name):
    return bytes(KEYS[ch.lower()] + ch.isupper() for ch in RUNS[name][1])


def monitor_references():
    """Map each static first-voyage instrument to its last recorded appearance."""
    with (ROOT / "verification/2026-12-27-m2-selections.csv").open() as source:
        return {
            (int(row["DOS bank"]), int(row["DOS row"])): (row["Run"], row["Tick"])
            for row in csv.DictReader(source)
            if not 152 <= int(row["DOS bank"]) < 160  # Interactive ballast switches.
        }
