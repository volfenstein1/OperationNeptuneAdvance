"""Capture the DOS sound driver and the matching release GBA mixer."""

import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import os
import re
import struct
import subprocess

import presentation_check
import record
import scenes
import voyage
from scenarios import ROOT, ROM, HERE, OUT

DEST = ROOT / "build/audio4"
SCENES = ("v15", "e15", "intro")
DIVES = ("tide", "fish", "v00")


def dos(name):
    if name in SCENES:
        scenes.trace(name)
    elif name == "v00":
        record.run_dos(
            name,
            OUT / "dosbox-probe",
            DEST,
            voyage.controls(name)[0],
            (HERE / "dialogs/v00.txt").read_text(),
            True,
        )
    else:
        record.run_dos(name, OUT / "dosbox-probe", DEST)


def mixer():
    # The GBA soundbank starts with three words and an array of MAS offsets.
    # Each WAV has an 8-byte MAS prefix and a 12-byte GBA sample header.
    symbols = {}
    for line in subprocess.check_output(
        ["nm", "-C", ROM.with_suffix(".elf")], text=True
    ).splitlines():
        fields = line.split(maxsplit=2)
        if len(fields) == 3 and re.fullmatch("[0-9a-f]+", fields[0]):
            symbols[fields[2]] = int(fields[0], 16)
    os.environ["NEPTUNE_MIXER"] = " ".join(
        f"{symbols[s]:x}"
        for s in (
            "mm_mix_channels",
            "mm_mixch_end",
            "reef::sound::phase",
            "reef::sound::score_room",
            "reef::sound::muted",
        )
    )
    bank = symbols["bn_audio_soundbank_bin"]
    with ROM.open("rb") as f:
        f.seek(bank - 0x08000000)
        (count,) = struct.unpack("<I", f.read(4))
        assert f.read(8) == b"*maxmod*"
        offsets = struct.unpack(f"<{count}I", f.read(4 * count))
    names = re.findall(
        r"sound_item (\w+)\((\d+)\);", (ROOT / "build/bn_sound_items.h").read_text()
    )
    assert len(names) == count
    return {bank + offsets[int(idx)] + 20: name for name, idx in names}


def gba(name):
    folder = DEST / name
    if name in SCENES:
        args, script = presentation_check.scenario(name, folder, False)
        subprocess.run(
            [DEST / "movie", *args],
            input=script,
            text=True,
            cwd=folder,
            check=True,
            stdout=subprocess.DEVNULL,
        )
    elif name == "v00":
        record.run_gba(name, DEST, *voyage.controls(name))
    else:
        record.run_gba(name, DEST)


def read_mix(folder, mapping):
    for row in (folder / "gba.sound").read_text().splitlines():
        v, s, r, p, m, *channels = row.split()
        active = {}
        for channel in channels:
            slot, src, cursor, vol = channel.split(",")
            active[int(slot)] = mapping[int(src, 16)], int(cursor), int(vol)
        yield int(v), int(s), int(r), int(p), int(m), active


def changes(folder, mapping):
    before = {}
    for v, s, r, p, m, active in read_mix(folder, mapping):
        for k, (name, at, vol) in active.items():
            old = before.get(k)
            if not old or old[0] != name or at < old[1]:
                yield v, s, r, p, m, name, at, vol
        before = active


def controls(name, mapping):
    """Navigate to the audio rows while a loop is audible, then skip the scene."""
    folder = DEST / (name + "-mute")
    folder.mkdir(exist_ok=True)
    if name == "room":
        # Pause, mute, cross the phrase boundary in silence, unmute and resume.
        args = [ROM]
        script = (
            "20 0 -\n2 8 -\n10 0 -\n2 8 -\n12 0 -\n1 8 -\n58 0 -\n2 8 -\n55 0 -\n"
            "3 128 -\n9 0 -\n3 128 -\n9 0 -\n3 16 -\n58 0 -\n"
            "3 32 -\n15 0 -\n3 2 -\n15 0 -\n2 8 -\n60 0 -\n"
        )
    else:
        args, script = presentation_check.scenario(name, folder, False)
        keys = []
        for line in script.splitlines():
            count, key, _ = line.split()
            keys.extend([int(key)] * int(count))
        marker = {"v15": "fx_45", "e15": "ending_1", "intro": "fx_42"}[name]
        start = next(
            v for v, *_, cue, pos, vol in changes(DEST / name, mapping) if cue == marker
        )
        # Eleven startup frames precede the first input. Mute Expert across
        # the first orchestration change and skip after the second.
        if name == "e15":
            presses = [(313, 128), (329, 128), (345, 16), (414, 32), (430, 2), (825, 8)]
        else:
            # Open settings, go up to effects, then up to music. Restore both.
            presses = [
                (8, 128), (20, 64), (28, 64), (36, 16), (56, 64), (72, 16), (116, 32),
                (133, 128), (149, 32), (170, 2), (207, 8),
            ]
        for offset, key in presses:
            at = start + offset - 11
            assert keys[at : at + 2] == [0, 0]
            keys[at : at + 2] = [key, key]
        script = "".join(f"1 {key} -\n" for key in keys[: at + 65])
    subprocess.run(
        [DEST / "movie", *args],
        input=script,
        text=True,
        cwd=folder,
        check=True,
        stdout=subprocess.DEVNULL,
    )


def capture(reuse):
    DEST.mkdir(exist_ok=True)
    digest = sha256(ROM.read_bytes()).hexdigest()
    stamp = DEST / "rom.sha256"
    stamp.write_text("incomplete\n")
    os.environ["NEPTUNE_AUDIO"] = "1"
    scenes.DEST = DEST
    with ThreadPoolExecutor(4) as pool:
        if not reuse:
            list(pool.map(dos, (*DIVES, *SCENES)))
        mapping = mixer()
        record.build_player(DEST)
        subprocess.run(
            [
                "cc",
                "-DENABLE_DIRECTORIES",
                HERE.parent / "playthrough.c",
                "-lmgba",
                "-o",
                DEST / "movie",
            ],
            check=True,
        )
        list(pool.map(gba, (*DIVES, *SCENES)))
        list(pool.map(lambda name: controls(name, mapping), (*SCENES, "room")))
    for name in (*DIVES, *SCENES):
        folder = DEST / name
        (folder / "gba.cues").write_text(
            "".join(
                " ".join(map(str, line)) + "\n" for line in changes(folder, mapping)
            )
        )
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    stamp.write_text(digest + "\n")
    print("Captured mixer and mute tests for", digest)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reuse-dos", action="store_true")
    parser.add_argument(
        "--voyages",
        action="store_true",
        help="also trace all long GBA dives against cached DOS inputs",
    )
    args = parser.parse_args()
    capture(args.reuse_dos)
    if args.voyages:
        import sys

        subprocess.run(
            [sys.executable, "-B", HERE / "voyage.py", "--reuse-dos", "-j3"], check=True
        )
