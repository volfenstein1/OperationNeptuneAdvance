"""Check incorrect entries, calculator, alternate inputs, help and rescue on mGBA."""

from hashlib import sha256
from record import build_player, run_gba
from scenarios import ROOT, ROM
from voyage import controls
from dos_controls import answer_keys

BASE = ROOT / "build/education/errors"
BUTTONS = dict(zip("ABSTRLUD", (1, 2, 4, 8, 16, 32, 64, 128)))
BUTTONS["H"] = 256  # R shoulder, distinct from D-pad right.
CASES = {
    "correction": ("v01", 172),
    "help": ("v01", 172),
    "calculator": ("v01", 172),
    "distance": ("v02", 82),
    "ballast": ("v02", 233),
    "sequence": ("v00", 506),
    "fraction": ("v14", 903),
    "lock": ("v01", 748),
    "timeout": ("v01", 748),
    "lock2": ("v00", 694),
    "ballast-help": ("v02", 233),
    "empty": ("v04", 592),
}


def replay(case):
    name, tick = CASES[case]
    out = BASE / case
    folder = out / name
    folder.mkdir(parents=True, exist_ok=True)
    if not (out / "play").exists():
        (out / "play").symlink_to(BASE / "play")
    keys, script = controls(name)
    keys = keys[:tick]
    for filename in ("request.bin", "keys.bin"):
        (folder / filename).write_bytes(keys)
    commands = [line+"\n" for line in script.splitlines() if int(line.split()[0]) < tick]
    commands.extend((f"{tick} 6 0 transmission\n", f"{tick} 2 1 -\n", f"{tick} 6 0 initial\n"))
    reviews = []

    def reread(before, close=1):
        # Stay on the message longer than two dial stops. The answer,
        # cursor, checked weights and dial should all survive the round trip.
        reviews.append(before)
        commands.extend((f"{tick} 2 512 -\n", f"{tick} 196 0 read_{before}\n",
                         f"{tick} 2 {close} -\n", f"{tick} 4 0 back_{before}\n"))

    def press(buttons, tag="-"):
        for i, button in enumerate(buttons):
            label = tag if i == len(buttons)-1 else "-"
            commands.extend((f"{tick} 3 {BUTTONS[button]} -\n", f"{tick} 4 0 {label}\n"))

    def enter(number, tag):
        press("".join(answer_keys({"answer": number, "panel": ""})), tag)

    def retry():
        press("A", "retry")
        press("H", "reopened")
        press("H", "unchanged")

    if case in ("correction", "help"):
        press("LLU", "hundred")
        reread("hundred")
        press("A", "hint")
        reread("hint", 512)
        retry()
        press("LLU", "entered")
        press("H", "entry_hint")
        press("A", "entry_back")
        press("U" if case == "help" else "UUUU")
        press("A", "second")
        if case == "help":
            reread("second")
            press("A", "assisted")
    elif case == "calculator":
        press("S", "calculator")
        # Cursor starts at zero. Type 500 and copy it into the graph.
        press("RUUALDDAAT", "copied")
        reread("copied")
        press("A", "done")
    elif case in ("distance", "sequence"):
        enter("10" if case == "distance" else "1", "wrong")
        press("A", "hint")
        reread("hint")
        retry()
        enter("20" if case == "distance" else "2", "wrong2")
        press("A", "second")
        reread("second")
        press("A", "assisted")
    elif case == "ballast-help":
        press("BA", "hint")
        retry()
        press("B", "weight")
        press("H", "weight_hint")
        press("A", "weight_back")
        press("A", "second")
        press("B", "diagram")
        press("B", "steps")
        press("H", "second_hint")
        press("A", "second_back")
        press("A", "assisted")
    elif case == "ballast":
        # Choose the first two ones, first five and first 25. The normal
        # route uses the last two ones, second five and last 25.
        press("BDBDDDBRDDDB", "alternate")
        reread("alternate")
        press("A", "done")
    elif case == "fraction":
        enter("3/4", "reduced")
        reread("reduced")
        press("A", "done")
    elif case == "lock":
        reread("initial")
        press("S", "paused")
        commands.append(f"{tick} 65 0 still\n")
        press("B", "resumed")
        commands.append(f"{tick} 90 0 wrong_slot\n")
        press("A", "help")
        reread("help")
        press("A", "assisted")
        press("A", "lock2")
        reread("lock2")
        commands.append(f"{tick} 90 0 correct_slot\n")
        press("A", "done")
    elif case == "timeout":
        commands.extend((f"{tick} 500 0 first_pass\n", f"{tick} 290 0 help\n"))
        press("A", "assisted")
    elif case == "lock2":
        commands.append(f"{tick} 270 0 correct_slot\n")
        press("A", "accepted")
        press("A", "lock2")
        press("A", "help")
        press("A", "done")
    elif case == "empty":
        press("BLU", "signed")
        reread("signed")
        press("BDR")
        enter("10", "unsigned")
        reread("unsigned")
        press("A", "depleted")
        commands.extend((f"{tick} 30 1024 -\n", f"{tick} 2 8 -\n", f"{tick} 10 0 -\n",
                         f"{tick} 1 8 -\n",
                         f"{tick} 25 0 reloaded\n", f"{tick} 1 8 -\n", f"{tick} 3 0 rescued\n"))

    digest = sha256(ROM.read_bytes()).hexdigest()
    run_gba(name, out, keys, "".join(commands))
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    (folder/"rom.sha256").write_text(digest+"\n")
    states, frames, details = {}, {}, {}
    events = (folder / "gba.events").read_text().splitlines()
    pixels = (folder / "gba.menus").read_bytes()
    size = 240*160*4
    for i, line in enumerate(events):
        fields = line.split()
        if int(fields[0]) == tick:
            details[fields[1]] = tuple(map(int, fields[17:]))
            frames[fields[1]] = pixels[i*size:(i+1)*size]
            # Screen, oxygen, mistakes, digits, dial, reserve tanks, cargo.
            states[fields[1]] = tuple(int(fields[i]) for i in (4, 7, 15, 16, 14, 8, 10))
    initial = states["initial"]
    assert states["transmission"][:2] == (15, initial[1])
    for before in reviews:
        assert states["read_"+before][0] == 15
        assert states["read_"+before][1:] == states[before][1:]
        assert states["back_"+before] == states[before]
        assert frames["back_"+before] == frames[before], (case, before)
        # Compare timers, pass count, place value, weights, bank and row.
        assert details["read_"+before] == details[before], (case, before)
        if states[before][0] != 8:
            assert details["back_"+before] == details[before], (case, before)
        # Oxygen can change after a mistake and the lock action becomes Resume.
        footer = 124 * 240 * 4
        assert frames["read_"+before][:footer] == frames["transmission"][:footer], (case, before)
    if case in ("correction", "help"):
        assert states["hundred"][:4] == (3, 3, 0, 100)
        assert states["hint"][:4] == (16, 2, 1, 0)
        assert frames["entered"] == frames["entry_back"]
        assert states["entry_hint"][3] == 100
        if case == "correction":
            assert states["second"][:4] == (5, 2, 1, 500)
    if "retry" in states:
        assert states["retry"][0] == 3 and states["reopened"][0] == 16
        assert frames["hint"] == frames["reopened"]
        assert frames["retry"] == frames["unchanged"]
        assert details["retry"] == details["reopened"] == details["unchanged"]
    if case == "ballast-help":
        assert frames["weight"] == frames["weight_back"]
        assert states["diagram"][0] == 17 and states["second_hint"][0] == 16
        assert frames["steps"] == frames["second"] == frames["second_back"]
    if case in ("help", "sequence", "distance", "ballast-help"):
        assert states["hint"][1:4] == (initial[1]-1, 1, 0)
        assert states["second"][:3] == (4, initial[1]-2, 2)
        assert states["assisted"][:2] == (6 if case == "sequence" else 5, initial[1]-2)
    if case in ("lock", "timeout", "lock2"):
        assert states["help"][:3] == (10, 2, 1)
        if case != "lock2":
            assert states["assisted"][:2] == (9, 2)
        if case != "timeout":
            assert states["done"][:2] == (12, 4)
    if case == "lock":
        assert states["paused"][0] == 14 and states["still"][4] == states["resumed"][4] == 7
        assert states["lock2"][:3] == (8, 2, 0)
    if case == "timeout":
        assert states["first_pass"][:3] == (8, 3, 0)
    if case == "empty":
        assert states["unsigned"][3] == 10 and initial[1] == 1
        assert states["depleted"][:2] == states["reloaded"][:2] == (11, 0)
        assert states["rescued"][:2] == (0, 4)
        assert states["rescued"][5:] == (initial[5]-1, initial[6])
    if case == "calculator":
        assert states["calculator"][0] == 14 and states["copied"][:4] == (3, 3, 0, 500)
    if case in ("calculator", "ballast", "fraction"):
        assert states["done"][:3] == (6 if case == "fraction" else 5, initial[1], 0)


if __name__ == "__main__":
    import sys
    BASE.mkdir(parents=True, exist_ok=True)
    build_player(BASE)
    for case in sys.argv[1:] or CASES:
        replay(case)
        print("Passed", case, flush=True)
