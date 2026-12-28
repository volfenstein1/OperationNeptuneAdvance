"""Replay the regular routes through both DOS locks using keyboard input."""

import argparse
import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from scenarios import EXE_HASH, HERE, OUT, ROOT, dos_code
from voyage import controls
from capture import DOS

STATIONS = ROOT / "build" / "stations"


def prepare(name, folder, keys):
    drive = folder / "dos"
    drive.mkdir(exist_ok=True, parents=True)
    with ZipFile(ROOT.parent / "Operation-Neptune_DOS_EN.zip") as archive:
        for file in ("ON.EXE", "NEP000.DAT", "NEP001.DAT", "NEP002.DAT"):
            member, = (m for m in archive.namelist() if Path(m).name.upper() == file)
            data = archive.read(member)
            if file == "ON.EXE":
                assert sha256(data).hexdigest() == EXE_HASH
            (drive / file).write_bytes(data)
    cfg = (HERE / "dosbox.conf").read_text()
    if code := dos_code(name):
        cfg = cfg.replace("\non\n", f"\non /P{code}\n")
    (folder / "dos.conf").write_text(cfg)
    (folder / "request.bin").write_bytes(keys + bytes(1))
    for ext in ("pcm", "vga", "actors"):
        target = folder / f"dos.{ext}"
        if not target.is_symlink():
            target.symlink_to(os.devnull)


def capture(name, emulator):
    keys, _ = controls(name, include_station=False)
    folder = STATIONS / name
    prepare(name, folder, keys)
    (folder / "station.flag").touch()
    script = (HERE / "dialogs" / (name + ".txt")).read_text()
    (folder / "dos.inputs").write_text("".join(
        line for line in script.splitlines(True) if int(line.split()[0]) < len(keys)
    ))
    with (folder / "emulator.log").open("w") as log:
        subprocess.run([emulator, "-conf", "dos.conf", "-noconsole"], cwd=folder,
            stdout=log, stderr=log, timeout=1000, check=True,
            env=dict(os.environ, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy"))
    verify(name, folder)
    print("Delivered", name, flush=True)


def verify(name, folder):
    keys, _ = controls(name, include_station=False)
    assert (folder / "keys.bin").read_bytes() == keys
    events = [line.split() for line in (folder / "lessons.log").read_text().splitlines()]
    assert [e[3] for e in events if e[2] == "accepted"] == ["1", "2"]
    station, = [e for e in events if e[2] == "lesson" and int(e[0]) == len(keys)]
    level, topic = divmod(int(station[3]), 256)
    row = int(station[4])
    assert topic == 0 and level in range(4) and 0 <= row < (15, 15, 13, 15)[level]
    pair = (0, 15, 30, 43)[level] + row
    data = (ROOT / "generated/data/station_dials.bin").read_bytes()
    assert level == data[116*67+12*8*6+dos_code(name)//6]
    slots = [data[(pair*2+i)*67+66] for i in range(2)]
    # The DOS dial moves clockwise in four substeps per outer mark.
    assert [(int(e[3]), int(e[4])) for e in events if e[2] == "dial"] == [
        ((-slot*4) % 32, (-slot*4) % 32) for slot in slots
    ]
    launch = DOS(*map(int, (folder / "dos.log").read_text().splitlines()[-1].split()))
    assert launch.tick == len(keys)+1
    next_run = name[0] + f"{int(name[1:])+1:02}"
    assert launch.sector == dos_code(next_run) and launch.room == 0
    assert (launch.x, launch.y, launch.oxygen, launch.ink, launch.cargo) == (64, 98, 4, 21, 0)
    return level, row, *slots, launch.sector


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("runs", nargs="*")
    parser.add_argument("-j", type=int, default=3)
    parser.add_argument("--probe", type=Path, default=OUT / "dosbox-probe")
    args = parser.parse_args()
    names = [f"{m}{s:02}" for m in "ve" for s in range(15)]
    assert set(args.runs) <= set(names)
    with ThreadPoolExecutor(args.j) as pool:
        jobs = [pool.submit(capture, n, args.probe.resolve()) for n in args.runs or names]
        for job in jobs:
            job.result()
