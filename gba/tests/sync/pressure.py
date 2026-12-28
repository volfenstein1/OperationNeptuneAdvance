"""Sea Forest, rapid reversals and repeated changes of math screen."""

import csv
import struct

from audio_cues import mixer
from capture import Capture
from compare import compare
from endurance import addresses, play
from performance import DIGEST, HERE, OUT, ROOT, WORK, controls, run
from record import run_dos
from scenarios import request
from voyage import compare_swimming


def burst(reuse=False):
    dest = WORK / "burst"
    folder = dest / "v10"
    folder.mkdir(exist_ok=True, parents=True)
    keys, script = controls("v10")
    keys = bytearray(keys[:929])
    for tick in (920, 922):
        assert not keys[tick - 1] & 1
        keys[tick - 1] |= 1
    dialogs = (HERE / "dialogs/v10.txt").read_text()
    dialogs = "".join(l for l in dialogs.splitlines(True) if int(l.split()[0]) <= 929)
    script = "".join(l for l in script.splitlines(True) if int(l.split()[0]) <= 929)
    run(folder, "v10", keys, script, addresses())
    if not reuse:
        run_dos("v10", OUT / "dosbox-probe", dest, bytes(keys), dialogs)
    else:
        assert (folder / "dos.inputs").read_text() == dialogs
    c = Capture("v10", dest, bytes(keys))
    with (dest / "comparison.csv").open("w") as f:
        result = compare_swimming("v10", c, csv.writer(f))
    assert not result["issues"], result["issues"][:1]
    print(result)
    assert c.gba[922].shots == 3


def assisted(shot=False):
    data, supply = 0xA8096800 | 511, 0x4150E
    seed = struct.pack("<III", data, supply, 0xFFFFFFFF ^ data ^ supply) + bytes(20)
    voyage = (ROOT / "tests/voyage.txt").read_text()
    front = voyage.split("1 T\n", 1)[0] + "2 T\n28 - dock\n"
    route = voyage.split("# Sector 11. Sea Forest.\n")[1].split("167 LD room132")[0]
    # Same heading throughout this window. Tap A on movement updates two ticks apart.
    window = "55 RD\n2 RD{a}\n8 RD\n2 RD{a}\n6 RD pair\n5 RD moving\n11 RD\n"
    route = route.replace("89 RD\n29 RU", window.format(a="A" if shot else "") + "29 RU")
    folder = WORK / ("assisted-shots" if shot else "assisted")
    play(folder, front + route, seed, pcm=True)
    return folder


def reversal(reuse=False):
    name = "reverse"
    dest = WORK / "seam"
    folder = dest / name
    folder.mkdir(exist_ok=True, parents=True)
    keys = request("edge")[:52] + bytes(
        32 if c == "l" else 16 for c in "l" * 9 + "r" + "lllrrr" * 7 + "lll"
    )
    run(folder, name, keys, "", addresses())
    if not reuse:
        run_dos(name, OUT / "dosbox-probe", dest, keys)
    c = Capture(name, dest, keys)
    with (dest / "comparison.csv").open("w") as f:
        result = compare(name, c, csv.writer(f))
    print(result)
    assert len(result["room_changes"]) >= 16


def panels():
    name = "v01"
    folder = WORK / "panels"
    folder.mkdir(exist_ok=True)
    keys, script = controls(name)
    tick = 172
    parts = [s for s in script.splitlines(True) if int(s.split()[0]) < tick]
    parts.extend([f"{tick} 6 0 transmission\n", f"{tick} 2 1 -\n", f"{tick} 6 0 initial\n"])

    def press(key, tag="-"):
        parts.extend([f"{tick} 3 {key} -\n", f"{tick} 6 0 {tag}\n"])

    for _ in range(50):
        press(4, "calculator")
        press(2, "entry")
    for key in (32, 32, 64, 1, 1, 32, 32, 64, 64):
        press(key)
    press(1, "solution")
    for _ in range(50):
        press(2, "diagram")
        press(2, "solution")
    run(folder, name, keys[:tick], "".join(parts), addresses())
    frames = {}
    with (folder / "gba.menus").open("rb") as f:
        for line in (folder / "gba.events").read_text().splitlines():
            _, tag, _, _, screen, *_rest = line.split()
            frame = f.read(240 * 160 * 4)
            assert (
                int(screen)
                == {
                    "transmission": 15,
                    "initial": 3,
                    "entry": 3,
                    "calculator": 14,
                    "solution": 4,
                    "diagram": 17,
                }[tag]
            ), line
            assert frames.setdefault(tag, frame) == frame, tag
        assert not f.read(1)
    assert frames["entry"] == frames["initial"]
    print("50 calculator round trips and 50 solution/diagram round trips matched.")


if __name__ == "__main__":
    import sys

    reuse = "--reuse-dos" in sys.argv
    (WORK / "pressure.sha256").write_text("incomplete")
    mixer()
    panels()
    assisted()
    assisted(True)
    reversal(reuse)
    burst(reuse)
    (WORK / "pressure.sha256").write_text(DIGEST)
