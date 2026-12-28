"""Capture title, radar and both endings from the supplied English game."""

import os
import subprocess
from concurrent.futures import ThreadPoolExecutor
from zipfile import ZipFile

from scenarios import HERE, KEYS, OUT, ROOT, dos_code

DEST = ROOT / "build/presentation"


def trace(name):
    start = {"intro": 0, "v15": 20000, "e15": 38000}[name]
    folder = DEST / name
    drive = folder / "dos"
    drive.mkdir(exist_ok=True, parents=True)
    with ZipFile(ROOT.parent / "Operation-Neptune_DOS_EN.zip") as archive:
        for member in archive.namelist():
            file = member.split("/")[-1].upper()
            if file in ("ON.EXE", "NEP000.DAT", "NEP001.DAT", "NEP002.DAT"):
                (drive / file).write_bytes(archive.read(member))
    cfg = (HERE / "dosbox.conf").read_text()
    if start:
        cfg = cfg.replace("\non\n", f"\non /P{dos_code(name)}\n")
        moves = (
            (HERE.parent / ("dos_expert.txt" if name == "e15" else "dos_voyager.txt"))
            .read_text()
            .splitlines()[-1]
        )
        (folder / "request.bin").write_bytes(
            bytes(KEYS[c.lower()] + c.isupper() for c in moves)
        )
        (folder / "dos.inputs").touch()
    (folder / "dos.conf").write_text(cfg)
    with (folder / "emulator.log").open("w") as log:
        subprocess.run(
            [OUT / "dosbox-probe", "-conf", "dos.conf", "-noconsole"],
            cwd=folder,
            env=dict(
                os.environ,
                SDL_AUDIODRIVER="dummy",
                SDL_VIDEODRIVER="dummy",
                NEPTUNE_SCENE=str(start),
                **({"NEPTUNE_RECOVERY": "1"} if name == "e15" else {}),
            ),
            stdout=log,
            stderr=log,
            check=True,
        )
    expected = {"intro": 3125, "v15": 1001, "e15": 1601}[name]
    assert (folder / "scene.vga").stat().st_size == expected * 64000


if __name__ == "__main__":
    with ThreadPoolExecutor(3) as pool:
        list(pool.map(trace, ("intro", "v15", "e15")))
