"""Run both emulators headlessly against isolated copies of the supplied game."""

import argparse
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from scenarios import EXE_HASH, HERE, OUT, ROM, ROOT, RUNS, dos_code, request, stage


def run_dos(name, emulator, output=OUT, keys=None, dialogs=None, depart=False):
    folder = output / name
    if keys is None:
        keys = request(name)
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        work = Path(temp)
        drive = work / "dos"
        drive.mkdir()
        with ZipFile(ROOT.parent / "Operation-Neptune_DOS_EN.zip") as archive:
            for file in ("ON.EXE", "NEP000.DAT", "NEP001.DAT", "NEP002.DAT"):
                (member,) = (m for m in archive.namelist() if Path(m).name.upper() == file)
                data = archive.read(member)
                if file == "ON.EXE" and sha256(data).hexdigest() != EXE_HASH:
                    raise ValueError("DOS probe offsets require the measured English version")
                (drive / file).write_bytes(data)
        cfg = (HERE / "dosbox.conf").read_text()
        if code := dos_code(name):
            cfg = cfg.replace("\non\n", f"\non /P{code}\n")
        (work / "dos.conf").write_text(cfg)
        # Docking starts a new sector without reading another thrust key.
        (work / "request.bin").write_bytes(keys + bytes(int(depart)))
        if dialogs is not None:
            (work / "dos.inputs").write_text(dialogs)
        with (folder / "emulator.log").open("w") as log:
            subprocess.run(
                [emulator, "-conf", "dos.conf", "-noconsole"],
                cwd=work,
                env=dict(os.environ, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy"),
                check=True,
                stdout=log,
                stderr=log,
                timeout=900 if dialogs is not None else 150,
            )
        assert (work / "keys.bin").stat().st_size == len(keys), name
        files = ["request.bin", "keys.bin", "dos.log", "dos.actors", "dos.vga", "dos.pcm"]
        if os.getenv("NEPTUNE_AUDIO"):
            files.append("dos.sound")
        if dialogs is not None:
            files.extend(("dos.inputs", "dos.menus", "dos.events"))
        if depart:
            (work / "request.bin").write_bytes(keys)
            for suffix, stride in (("log", 0), ("vga", 64000), ("actors", 987)):
                path = work / ("dos." + suffix)
                with path.open("r+b") as stream:
                    if stride:
                        stream.seek(stride * (len(keys) + 1))
                    else:
                        for _ in range(len(keys) + 1):
                            stream.readline()
                    end = stream.tell()
                    (folder / ("departure." + suffix)).write_bytes(stream.read())
                    stream.truncate(end)
        for f in files:
            (work / f).replace(folder / f)
    print("Captured DOS", name, flush=True)


def offsets():
    # Read the field layout of this build rather than depending on an old
    # stack address. The probe only observes state after starting the dive.
    dump = subprocess.check_output(
        ["readelf", "--debug-dump=info", ROM.with_suffix(".elf")],
        text=True,
        env=dict(os.environ, LC_ALL="C"),
    )
    fields = {
        "Sub": "x y room pose horizontal vertical",
        "Mission": "oxygen ink collected recorded reserves passed docked dive",
        "Patrols": "actors flags",
        "InkShot": "x y direction frame",
        "Actor": (
            "x y pc resume loops room frame flip low high contact paused hidden "
            "interrupted old_x old_y old_frame old_flip"
        ),
        "Encounter": "tick last_sub patrols projectiles grace screen stage dial mistakes answer negative signals lesson timer passes place weights weight_cursor",
        "Lesson": "bank row",
        "Signals": "question remaining",
    }
    result = {}
    for cls, names in fields.items():
        match = re.search(
            r" <(\d+)><\w+>: [^\n]*DW_TAG_(?:structure|class)_type\)\n"
            rf"[^\n]*DW_AT_name +: [^\n]*\b{cls}\n[^\n]*DW_AT_byte_size +: (\d+)",
            dump,
        )
        if not match:
            raise ValueError(f"Missing debug information for {cls}")
        level, size = match.groups()
        end = re.compile(rf"^ <{level}><", re.MULTILINE).search(dump, match.end())
        body = dump[match.end() : end.start()]
        if cls in ("Actor", "InkShot"):
            result[cls.lower() + "_size"] = int(size)
        for name in names.split():
            member = re.search(
                r"DW_TAG_member\)\n[^\n]*DW_AT_name +: [^\n]*\b"
                + name
                + r"\n(?:[^\n]+\n){1,5}?[^\n]*DW_AT_data_member_location: (\d+)",
                body,
            )
            if not member:
                raise ValueError(f"Could not find {cls}::{name}")
            prefix = cls.lower() + "_" if cls in ("Actor", "InkShot") else "offset_"
            result[prefix + name] = int(member.group(1))
    return result


def build_player(output=OUT):
    layout = offsets()
    # Capture.actor decodes this raw structure, including the saved pose.
    expected = {
        "size": 32,
        "x": 0,
        "y": 2,
        "pc": 4,
        "resume": 6,
        "loops": 8,
        "room": 14,
        "frame": 15,
        "flip": 16,
        "low": 17,
        "high": 18,
        "contact": 19,
        "paused": 20,
        "hidden": 21,
        "interrupted": 22,
        "old_x": 24,
        "old_y": 26,
        "old_frame": 28,
        "old_flip": 29,
    }
    for member, offset in expected.items():
        assert layout["actor_" + member] == offset, ("Actor layout changed", member)
    (output / "offsets.h").write_text("".join(f"#define {k} {v}\n" for k, v in layout.items()))
    subprocess.run(
        [
            "cc",
            "-I",
            output,
            "-DENABLE_DIRECTORIES",
            HERE / "gba_probe.c",
            "-lmgba",
            "-o",
            output / "play",
        ],
        check=True,
    )


def run_gba(name, output=OUT, keys=None, dialogs=None, voyage=0):
    folder = output / name
    if keys is None:
        keys = request(name)
    assert keys == (folder / "request.bin").read_bytes() == (folder / "keys.bin").read_bytes(), name
    if dialogs is not None:
        (folder / "gba.inputs").write_text(dialogs)
    expert, sector = stage(name)
    # Resume through the preceding dock using an in-memory save. Sector
    # records contain a one-byte cargo count at offset one.
    table = (ROOT / "generated/data/sectors.bin").read_bytes()
    count = table[6 * (expert * 16 + sector - 1) + 1] if sector else 0
    with (folder / "mgba.log").open("w") as log:
        subprocess.run(
            [output / "play", ROM, str(sector), str(expert), str(count), str(voyage)],
            cwd=folder,
            check=True,
            stdout=log,
            stderr=log,
            timeout=180 if dialogs is not None else 30,
        )
    assert "rate 32768" in (folder / "mgba.log").read_text()
    if os.getenv("NEPTUNE_MIXER"):
        # An ordinary later replay can replace the video and game log while
        # leaving the optional channel trace behind. Bind that trace separately.
        assert (folder / "gba.sound").stat().st_size
        (folder / "mixer.sha256").write_text(sha256(ROM.read_bytes()).hexdigest() + "\n")
    print("Captured GBA", name, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--reuse-dos", action="store_true", help="Replay the existing local DOS reference"
    )
    parser.add_argument("-j", type=int, default=2)
    args = parser.parse_args()
    OUT.mkdir(parents=True, exist_ok=True)
    build_player()
    digest = sha256(ROM.read_bytes()).hexdigest()
    # Invalidate earlier results if a capture fails partway through.
    (OUT / "rom.sha256").write_text("incomplete\n")
    with ThreadPoolExecutor(args.j) as pool:
        if not args.reuse_dos:
            list(pool.map(lambda name: run_dos(name, OUT / "dosbox-probe"), RUNS))
        list(pool.map(run_gba, RUNS))
    assert digest == sha256(ROM.read_bytes()).hexdigest(), "Cartridge changed during capture"
    (OUT / "rom.sha256").write_text(digest + "\n")
