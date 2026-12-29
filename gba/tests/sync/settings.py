"""Check the live HUD, cargo grid and Settings against uninterrupted dives."""

import argparse
import os
from concurrent.futures import ThreadPoolExecutor
from filecmp import cmp
from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory

from record import build_player, run_gba
from scenarios import ROM, ROOT
from voyage import OUT, controls


def pixel(frame, x, y):
    index = 4 * (240 * y + x)
    return tuple(channel >> 3 for channel in frame[index : index + 3])


def check_oxygen(frame, x, y, oxygen, name, tick):
    dark = (2, 8, 18)
    lit = (31, 12, 9) if oxygen == 1 else (31, 26, 6) if oxygen == 2 else (11, 30, 16)
    bars = [pixel(frame, x + 19 + 6 * i, y + 4) for i in range(4)]
    assert bars == [lit] * oxygen + [dark] * (4 - oxygen), (name, tick, oxygen, bars)


def check_strip(strip, row, name):
    tick, oxygen, ink = int(row[1]), int(row[9]), int(row[10])
    check_oxygen(strip, 55, 4, oxygen, name, tick)
    dark = (2, 8, 18)
    shots = [pixel(strip, 150 + 2 * (i // 3), 11 - 3 * (i % 3)) for i in range(21)]
    assert shots == [(22, 10, 31)] * ink + [dark] * (21 - ink), (name, tick, ink, shots)


def location(strip):
    stride = 240 * 4
    return b"".join(strip[y * stride : y * stride + 50 * 4] for y in range(16))


def check_grid(frame, name, room, cargo):
    sector = int(name[1:])
    expert = name.startswith("e")
    assets = ROOT / "generated/data"
    sectors = (assets / "sectors.bin").read_bytes()
    offset = (16 * expert + sector) * 6
    first, count = sectors[offset : offset + 2]
    first += 142 * expert
    items = (assets / "salvage.bin").read_bytes()
    for index in range(12):
        left = 13 + 18 * index
        here = pixel(frame, left, 55) == (10, 30, 31)
        assert here == (index == room % 12), (name, room, index, here)
        missing = [
            j
            for j in range(count)
            if items[4 * (first + j) + 3] % 12 == index and not cargo & (1 << j)
        ]
        gold, red = (31, 26, 6), (31, 12, 9)
        dots = [pixel(frame, x, 73) for x in range(left + 1, left + 16)]
        assert dots.count(red) == 3 * (0 in missing), (name, room, index, missing)
        assert dots.count(gold) + dots.count(red) == 3 * len(missing), (
            name,
            room,
            index,
            missing,
        )


def check(name, work, digest):
    reference = OUT / name
    assert (reference / "rom.sha256").read_text().strip() == digest, (
        name,
        "Run voyage.py --reuse-dos for the current cartridge first",
    )
    keys, script = controls(name)
    commands = script.splitlines()
    busy = {int(line.split()[0]) for line in commands}
    rows = [line.split() for line in (reference / "gba.log").read_text().splitlines()]
    visits = {}
    for tick, row in enumerate(rows):
        room = int(row[3])
        if tick < 4 or tick + 6 >= len(rows) or room in visits:
            continue
        # Let the room finish loading. Stay clear of dialogs, rescues and docking.
        if (
            row[3] != rows[tick - 3][3]
            or not int(row[9])
            or any(t in busy for t in range(tick - 1, tick + 3))
        ):
            continue
        visits[room] = tick
        for frames, key, tag in (
            (3, 4, "-"),
            (9, 0, "grid"),
            (1, 4, "-"),
            (3, 8, "-"),
            (8, 0, "pause"),
            (4, 128, "-"),
            (10, 0, "settings"),
            (4, 2, "-"),
            (9, 0, "return"),
            (1, 8, "-"),
        ):
            commands.append(f"{tick} {frames} {key} {tag}")
    assert len(visits) == 12, (name, visits)
    commands.sort(key=lambda line: int(line.split()[0]))

    with TemporaryDirectory(dir=work) as directory:
        output = Path(directory)
        (output / "play").symlink_to(work / "play")
        folder = output / name
        folder.mkdir()
        for path in ("keys.bin", "request.bin"):
            (folder / path).write_bytes(keys)
        run_gba(name, output, keys, "\n".join(commands) + "\n")
        events = [
            line.split() for line in (folder / "gba.events").read_text().splitlines()
        ]
        screens = {}
        gauges = 0
        with (folder / "gba.menus").open("rb") as stream:
            for event in events:
                tick, label = event[:2]
                frame = stream.read(240 * 160 * 4)
                if label in ("grid", "pause", "settings", "return"):
                    screens[int(tick), label] = frame
                elif label in ("transmission", "briefing"):
                    check_oxygen(frame, 179, 126, int(event[7]), name, tick)
                    gauges += 1
                elif label in ("ship", "canister", "lock1", "lock2"):
                    # The dial, ballast buttons and full instrument each
                    # leave a different part of the screen free for oxygen.
                    if label.startswith("lock"):
                        x, y = 180, 80
                    elif 152 <= int(event[21]) < 160:
                        x, y = 191, 129
                    else:
                        x, y = 198, 148
                    check_oxygen(frame, x, y, int(event[7]), name, tick)
                    gauges += 1
        with (folder / "gba.hud").open("rb") as stream:
            for row in rows:
                strip = stream.read(240 * 16 * 4)
                check_strip(strip, row, name)
                tick = int(row[1])
                # Only a gold B MSG button can replace the launch label
                # during a regular dive, including after a room crossing.
                if tick == 0:
                    sector_label = location(strip)
                if pixel(strip, 5, 3) != (31, 26, 6):
                    assert location(strip) == sector_label, (name, tick, "sector")
                if (tick, "pause") in screens:
                    # Pause restores the sector even while B MSG is flashing.
                    frozen = screens[tick, "pause"][-len(strip) :]
                    assert location(frozen) == sector_label, (name, tick, "pause")
                    for y in range(16):
                        start, end = (240 * y + 50) * 4, (240 * y + 240) * 4
                        assert frozen[start:end] == strip[start:end], (name, tick, y)
            assert not stream.read(1)
        for room, tick in visits.items():
            check_grid(screens[tick, "grid"], name, room, int(rows[tick][11]))
            settings = screens[tick, "settings"]
            # Check the cyan top border of the selected steering row.
            start = 4 * (32 * 240 + 30)
            assert settings[start : start + 3] == bytes((82, 247, 255)), (
                name,
                room,
                "settings",
            )
            assert screens[tick, "pause"] == screens[tick, "return"] != settings, (
                name,
                room,
                "back",
            )
        # gba.rgb contains just the 240 x 144 playfield at each simulation tick.
        for data in ("gba.rgb", "gba.actors"):
            assert cmp(folder / data, reference / data, shallow=False), (name, data)
    return len(visits), len(rows), gauges


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*")
    parser.add_argument("-j", type=int, default=2)
    args = parser.parse_args()
    runs = args.runs or [f"{mode}{n:02}" for mode in ("v", "e") for n in range(15)]
    digest = sha256(ROM.read_bytes()).hexdigest()
    os.environ["NEPTUNE_HUD"] = "1"
    with TemporaryDirectory(dir=ROOT / "build") as directory:
        work = Path(directory)
        build_player(work)
        with ThreadPoolExecutor(args.j) as pool:
            results = list(pool.map(lambda name: check(name, work, digest), runs))
    rooms, ticks, gauges = zip(*results)
    if not args.runs:
        assert sum(gauges) == 111 + 60 + 111 + 30
    print(
        f"HUD location, oxygen and ink matched on {sum(ticks)} frames. Oxygen matched on {sum(gauges)} math screens."
    )
    print(f"Cargo, Pause and Settings passed in {sum(rooms)} rooms.")
    print(f"All resumed playfields and actors match. ROM {digest}")


if __name__ == "__main__":
    main()
