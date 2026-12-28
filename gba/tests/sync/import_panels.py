"""Rebuild the indexed monitor source from the local DOS release (optional)."""

import argparse
import lzma
import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor, wait
from contextlib import nullcontext
from hashlib import sha256
from pathlib import Path

from scenarios import HERE, OUT, ROOT, monitor_references
from stations import prepare
from voyage import controls

sys.path.insert(0, str(ROOT / "tools"))
from inspect_dos import DOS, load_dos
from instruments import ARCHIVE, decode_panels, fingerprint, native_panels, panel_keys

# SHA-256 of the 88 independent first-voyage DOS captures used for RC4,
# concatenating the RGB pixels of each 160 x 144 monitor in bank/row order.
REFERENCE = "7e6ea580ad620337da3ccf92ab63d158c6dcaa81f7186d9236c9fb7d80cc6dc0"
# Uncompressed, ordered DOS source including its game-data fingerprint.
SOURCE = "96a89c4c7c2f7dc0078cdb7e5a795534ecbe52fe7ce217f551eaee352228fc0c"


def restore_references(puzzles, raw):
    # These panels use their own palettes when the GBA tiles are compiled.
    # Recover exactly that set without needing a prior GBA build or 30 dives.
    panels = decode_panels(puzzles, raw)
    images = {key: panels[key].convert("RGB") for key in sorted(monitor_references())}
    digest = sha256()
    for image in images.values():
        digest.update(image.tobytes())
    if len(images) != 88 or digest.hexdigest() != REFERENCE:
        raise ValueError("Rendered instruments do not match the RC4 DOS references")
    for (bank, row), image in images.items():
        path = ARCHIVE.parent / f"instrument_{bank}_{row}.png"
        if not path.exists():
            image.save(path)


def capture(probe, folder, keys, *, timeout=3600):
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
        timeout=timeout,
    )
    for b, r in keys:
        assert (folder / f"{b}_{r}.vga").stat().st_size == 64000, (b, r)


def completed(folder):
    return {p.stem: p for p in folder.glob("worker*/[0-9]*.vga") if p.stat().st_size == 64000}


def archive(folder, puzzles, first_build=False):
    raw = bytearray(fingerprint(puzzles))
    files = completed(folder)
    for bank, row in panel_keys(puzzles):
        screen = files[f"{bank}_{row}"].read_bytes()
        assert len(screen) == 64000
        for y in range(16, 160):
            raw += screen[y * 320 + 7 : y * 320 + 167]
    if first_build:
        if sha256(raw).hexdigest() != SOURCE:
            raise ValueError(
                f"Unexpected DOS panel data. Check the English release and move aside {folder} to retry."
            )
        restore_references(puzzles, raw)
    panels = native_panels(puzzles, raw)
    pending = ARCHIVE.with_suffix(".tmp")
    pending.write_bytes(lzma.compress(raw))
    pending.replace(ARCHIVE)
    print(f"Archived {len(panels)} native panels in {ARCHIVE.stat().st_size:,} bytes")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe", type=Path, default=OUT / "dosbox-panels")
    parser.add_argument(
        "--first-build", action="store_true", help="restore and check the RC4 monitor references"
    )
    parser.add_argument("-j", type=int, default=4)
    args = parser.parse_args()
    puzzles = load_dos(DOS)[2]
    if args.first_build and ARCHIVE.is_file():
        raw = lzma.decompress(ARCHIVE.read_bytes())
        if sha256(raw).hexdigest() != SOURCE:
            raise ValueError(f"Cannot recover references from a modified {ARCHIVE}")
        restore_references(puzzles, raw)
        native_panels(puzzles, raw)
        print("Restored the first-voyage references from the local monitor archive.")
        sys.exit(0)
    keys = list(panel_keys(puzzles))
    # Preserve whole frames on the first build. The standalone research
    # command always replays the game independently of this cache.
    work = (
        nullcontext(ROOT / "build/first-build-panels")
        if args.first_build
        else tempfile.TemporaryDirectory(dir=ROOT / "build")
    )
    with work as tmp, ThreadPoolExecutor(args.j) as pool:
        total = len(keys)
        done = completed(Path(tmp))
        keys = [(b, r) for b, r in keys if f"{b}_{r}" not in done]
        print(f"Rendering DOS instruments. {total - len(keys)}/{total} ready.", flush=True)
        jobs = [
            pool.submit(
                capture,
                args.probe.resolve(),
                Path(tmp) / f"worker{i}",
                keys[i :: args.j],
                timeout=None if args.first_build else 3600,
            )
            for i in range(args.j)
        ]
        while wait(jobs, timeout=30).not_done:
            print(f"DOS instruments: {len(completed(Path(tmp)))}/{total}", flush=True)
        for job in jobs:
            job.result()
        archive(Path(tmp), puzzles, args.first_build)
