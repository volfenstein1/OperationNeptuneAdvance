"""Rebuild the indexed monitor source from the local DOS release (optional)."""

import argparse
import lzma
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from scenarios import HERE, OUT, ROOT
from stations import prepare
from voyage import controls

sys.path.insert(0, str(ROOT / "tools"))
from inspect_dos import DOS, load_dos
from instruments import ARCHIVE, fingerprint, native_panels, panel_keys


def capture(probe, folder, keys):
    if not keys:
        return
    prepare("v02", folder, controls("v02", include_station=False)[0][:90])
    (folder / "dos.inputs").write_text((HERE / "dialogs/v02.txt").read_text())
    (folder / "panels.txt").write_text("".join(f"{b} {r}\n" for b, r in keys))
    subprocess.run(
        [probe, "-conf", "dos.conf", "-noconsole"],
        cwd=folder,
        check=True,
        env=dict(os.environ, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy"),
        timeout=3600,
    )
    for b, r in keys:
        assert (folder / f"{b}_{r}.vga").stat().st_size == 64000, (b, r)


def archive(folder, puzzles):
    raw = bytearray(fingerprint(puzzles))
    files = {p.stem: p for p in folder.glob("worker*/[0-9]*.vga")}
    for bank, row in panel_keys(puzzles):
        screen = files[f"{bank}_{row}"].read_bytes()
        assert len(screen) == 64000
        for y in range(16, 160):
            raw += screen[y * 320 + 7 : y * 320 + 167]
    # Verify the independent gameplay captures before publishing the import.
    panels = native_panels(puzzles, raw)
    ARCHIVE.write_bytes(lzma.compress(raw))
    print(f"Archived {len(panels)} native panels in {ARCHIVE.stat().st_size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", type=Path, default=OUT / "dosbox-panels")
    parser.add_argument("-j", type=int, default=4)
    args = parser.parse_args()
    puzzles = load_dos(DOS)[2]
    keys = list(panel_keys(puzzles))
    with (
        tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp,
        ThreadPoolExecutor(args.j) as pool,
    ):
        jobs = [
            pool.submit(
                capture,
                args.probe.resolve(),
                Path(tmp) / f"worker{i}",
                keys[i :: args.j],
            )
            for i in range(args.j)
        ]
        for job in jobs:
            job.result()
        archive(Path(tmp), puzzles)
