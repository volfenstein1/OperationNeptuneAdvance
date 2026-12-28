"""Capture release-ROM timings without modifying the cartridge or its replays."""

import argparse
import os
import re
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path
from shutil import copyfile

from audio_cues import mixer
from record import offsets
from scenarios import HERE, OUT, ROM, ROOT, RUNS, request, stage
from voyage import OUT as LONG
from voyage import controls

WORK = ROOT / "build/perf"
DIGEST = sha256(ROM.read_bytes()).hexdigest()
NAMES = ["v10"] + [f"{p}{i:02}" for p in "ve" for i in range(15) if (p, i) != ("v", 10)] + ["rescue"]


def build():
    WORK.mkdir(exist_ok=True)
    layout = offsets()
    (WORK / "offsets.h").write_text("".join(f"#define {k} {v}\n" for k, v in layout.items()))
    for target, source in [("play", HERE / "gba_probe.c"), ("session", HERE.parent / "playthrough.c")]:
        subprocess.run(
            [
                "cc",
                "-O2",
                "-DENABLE_DIRECTORIES",
                "-DNEPTUNE_PROFILE",
                "-I",
                WORK,
                source,
                "-lmgba",
                "-o",
                WORK / target,
            ],
            check=True,
        )
    symbols = subprocess.check_output(["nm", "-C", ROM.with_suffix(".elf")], text=True)

    def addr(name):
        [value] = [
            int(line.split()[0], 16) for line in symbols.splitlines() if line.endswith(" " + name)
        ]
        return value

    # This Butano build publishes last_ticks using STMIA at data_buffer + 16.
    # Check the member offset and timer prescaler before accepting a new build.
    debug = subprocess.check_output(
        ["readelf", "--debug-dump=info", ROM.with_suffix(".elf")], text=True
    )
    assert re.search(
        r"DW_AT_name .*: last_ticks\n(?:[^\n]*\n){1,6}[^\n]*DW_AT_data_member_location: 16\n", debug
    )
    core = addr("bn::core::(anonymous namespace)::data_buffer") + 16
    art = "reef::room_art::(anonymous namespace)::"
    # The calibration pass discards its trace. Its initial address only
    # needs to be readable until gba_probe locates the live Encounter.
    addresses = [core, 0x03006000, addr(art + "state"), addr(art + "visible"), addr("reef::expert")]
    for manager, field in [("sprite_tiles", "free_tiles_count"), ("bg_blocks", "free_blocks_count")]:
        [offset] = re.findall(
            r"DW_AT_name .*: "
            + field
            + r"\n(?:[^\n]*\n){1,5}[^\n]*DW_AT_data_member_location: (\d+)\n",
            debug,
        )
        addresses.append(
            addr(f"bn::{manager}_manager::(anonymous namespace)::data_buffer") + int(offset)
        )
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        tmp = Path(tmp)
        run(tmp, "v00", b"", "", addresses)
        addresses[1] = int(re.search(r"encounter (\w+)", (tmp / "probe.log").read_text())[1], 16)
    (WORK / "probe.txt").write_text(DIGEST + "\n" + env(addresses)["NEPTUNE_TIMING"] + "\n")
    return addresses


def env(addresses):
    return dict(os.environ, NEPTUNE_TIMING=" ".join(f"{v:x}" for v in addresses))


def run(folder, name, keys, script, addresses):
    (folder / "keys.bin").write_bytes(keys)
    if script:
        (folder / "gba.inputs").write_text(script)
    expert, sector = stage(name)
    data = (ROOT / "generated/data/sectors.bin").read_bytes()
    cargo = data[6 * (16 * expert + sector - 1) + 1] if sector else 0
    with (folder / "probe.log").open("w") as log:
        result = subprocess.run(
            [WORK / "play", ROM, str(sector), str(expert), str(cargo), "0"],
            cwd=folder,
            check=False,
            env=env(addresses),
            stdout=subprocess.DEVNULL,
            stderr=log,
            timeout=240,
        )
    if result.returncode:
        raise RuntimeError((folder / "probe.log").read_text()[-1000:])
    if keys:
        assert f"encounter {addresses[1]:x}" in (folder / "probe.log").read_text()


def compare(a, b):
    with a.open("rb") as f, b.open("rb") as g:
        while block := f.read(1024 * 1024):
            assert block == g.read(len(block)), (a, b, f.tell())
        assert not g.read(1), b


def capture(case, addresses):
    suite, name = case.split("-")
    long = suite == "full"
    ref = (LONG if long else OUT) / name
    assert ((ref if long else OUT) / "rom.sha256").read_text().strip() == DIGEST
    keys, script = controls(name) if long else (request(name), "")
    assert keys == (ref / "keys.bin").read_bytes()
    if script:
        assert script == (ref / "gba.inputs").read_text()
    dest = WORK / case
    dest.mkdir(exist_ok=True)
    (dest / "verified").write_text("incomplete")
    with tempfile.TemporaryDirectory(dir=WORK) as tmp:
        tmp = Path(tmp)
        run(tmp, name, keys, script, addresses)
        for ext in ["log", "rgb", "actors", "pcm"] + (["events", "menus"] if script else []):
            compare(tmp / ("gba." + ext), ref / ("gba." + ext))
        copyfile(tmp / "timing.log", dest / "timing.log")
        copyfile(tmp / "launch.rgb", dest / "launch.rgb")
        copyfile(tmp / "seams.log", dest / "seams.log")
        copyfile(tmp / "gba.sound", dest / "gba.sound")
    (dest / "verified").write_text(DIGEST)
    print(case, "matched", flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*")
    parser.add_argument("-j", type=int, default=3)
    args = parser.parse_args()
    addresses = build()
    mixer()
    cases = args.cases or ["full-" + n for n in NAMES] + ["short-" + n for n in RUNS]
    with ThreadPoolExecutor(args.j) as pool:
        list(pool.map(lambda c: capture(c, addresses), cases))
