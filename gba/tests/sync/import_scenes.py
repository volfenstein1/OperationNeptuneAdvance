"""Archive the native indexed animation and unscaled instruments from DOS traces."""

import argparse
import csv
import struct
import tempfile
from pathlib import Path

from capture import program
from PIL import Image
from record import run_dos
from scenarios import HERE, ROOT, monitor_references
from scenarios import OUT as PROBES
from scenes import DEST
from voyage import OUT, controls

ART = ROOT / "presentation"
PAL = bytes((v << 2) | (v >> 4) for v in program()[0x26B6C:0x26E6C])


def frame(path, i):
    with path.open("rb") as f:
        f.seek(64000 * i)
        im = Image.frombytes("P", (320, 200), f.read(64000))
        im.putpalette(PAL)
        return im


def film(name, start, stop):
    # 25 Hz. Store a dictionary of exact 8x8 tiles and a list of changed
    # cells per frame. Keep the high-speed water and rotor animation.
    tiles, changes, last = {}, bytearray(), {}
    for i in range(start, stop):
        im = frame(DEST / name / "scene.vga", i)
        if name == "intro":
            if i >= 1950:
                # Omit the PC Enter legend. The second ocean band fills its place.
                im.paste(
                    im.crop((0, 148, 320, 164)).resize(
                        (320, 36), Image.Resampling.NEAREST
                    ),
                    (0, 164),
                )
            im = im.resize((240, 144), Image.Resampling.NEAREST)
        else:
            im = im.crop((40, 16, 280, 160))
        for y in range(18):
            for x in range(30):
                raw = im.crop((8 * x, 8 * y, 8 * x + 8, 8 * y + 8)).tobytes()
                pos = y * 30 + x
                if last.get(pos) != raw:
                    last[pos] = raw
                    changes.extend(
                        struct.pack("<HH", pos, tiles.setdefault(raw, len(tiles)))
                    )
        changes.extend(struct.pack("<HH", 65535, 0))
    header = struct.pack("<II", stop - start, len(tiles))
    colors = b"".join(
        struct.pack("<H", (r >> 3) | (g >> 3) << 5 | (b >> 3) << 10)
        for r, g, b in zip(PAL[::3], PAL[1::3], PAL[2::3])
    )
    data = header + colors + b"".join(tiles) + changes
    print(name, len(tiles), len(data))
    (ART / (name + ".bin")).write_bytes(data)


def capture_legend():
    # One independent VGA crop supplies the pie chart labels. The panel
    # importer recovers the other monitors without a GBA comparison ROM.
    name, tick = monitor_references()[109, 1]
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as temp:
        keys, _ = controls(name)
        dialogs = (HERE / "dialogs" / f"{name}.txt").read_text()
        run_dos(name, PROBES / "dosbox-probe", Path(temp), keys, dialogs)
        folder = Path(temp) / name
        for i, line in enumerate((folder / "dos.events").read_text().splitlines()):
            if line.split()[:2] == [tick, "answer"]:
                panel = frame(folder / "dos.menus", i).crop((7, 16, 167, 160))
                panel.convert("RGB").save(ART / "instrument_109_1.png")
                return
        raise ValueError(f"Missing DOS pie chart in {name} at tick {tick}")


def instruments():
    with (ROOT / "verification/2026-12-27-m2-selections.csv").open() as f:
        cards = list(csv.DictReader(f))
    with (OUT / "prompts.csv").open() as f:
        shots = {(r["run"], r["tick"]): r["paired screen"] for r in csv.DictReader(f)}
    for row in cards:
        key = row["Run"], row["Tick"]
        source = Image.open(OUT / shots[key]).resize(
            (576, 200), Image.Resampling.NEAREST
        )
        source.crop((7, 16, 167, 160)).save(
            ART / f"instrument_{row['DOS bank']}_{row['DOS row']}.png"
        )
    frame(OUT / "v00/dos.menus", 4).crop((168, 16, 312, 200)).save(ART / "keypad.png")
    frame(OUT / "v00/dos.vga", 0).crop((7, 162, 313, 198)).save(ART / "hud.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--first-build", action="store_true", help="capture the legend without a GBA ROM"
    )
    args = parser.parse_args()
    ART.mkdir(exist_ok=True)
    if args.first_build:
        capture_legend()
    else:
        instruments()
    frame(ROOT / "build/stations/v00/station.vga", 0).crop((7, 16, 167, 160)).save(
        ART / "station.png"
    )
    frame(DEST / "v15/scene.vga", 352).crop((7, 16, 167, 160)).save(ART / "ship.png")
    for i, name in [(2050, "logo"), (2400, "brief")]:
        frame(DEST / "intro/scene.vga", i).save(ART / (name + ".png"))
    film("intro", 1107, 2050)
    film("v15", 23, 283)
    film("e15", 140, 1580)
