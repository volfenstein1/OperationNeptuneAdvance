"""Check the PCM bank, room routing and real-time mixer with a local DOS copy."""
import re
import struct
import subprocess
import sys
import tempfile
import wave
from array import array
from pathlib import Path
from zipfile import ZipFile

TESTS = Path(__file__).resolve().parent
ROOT = TESTS.parent
ASSETS = ROOT / "generated"
sys.path.insert(0, str(ROOT / "tools"))

from dos_audio import export, render, stream
from inspect_dos import DOS, blocks, load_dos


def check_clip(name, record, start=0):
    # Include the ten timer ticks allowed for the release of the last note.
    tick, op, _, _ = list(stream(record))[-1]
    assert op == 15
    with wave.open(str(ASSETS / "dos_audio" / (name+".wav")), "rb") as wav:
        assert (wav.getnchannels(), wav.getsampwidth(), wav.getframerate()) == (1, 1, 13379)
        expected = round((tick+10)*16384*13379/1193182)
        expected -= start
        assert wav.getnframes() == expected, name
        pcm = wav.readframes(expected)
        assert len(pcm) == expected and pcm[-1] == 128, name
        assert 0 < min(pcm) < max(pcm) < 255, name


def check_bank():
    common, game, puzzles = load_dos(DOS)
    with ZipFile(DOS) as archive:
        exe, = (n for n in archive.namelist() if Path(n).name.upper() == "ON.EXE")
        ds = archive.read(exe)[0x26a30:]
    header = (ASSETS / "sound_items.h").read_text()
    names = re.findall(r"bn::sound_items::(\w+)", header)
    assert "dock_ticks = 174;" in header
    def timing(name, count=32):
        values = re.search(rf"{name}\[\] = \{{([^}}]+)\}}", header)
        result = list(map(int, values[1].split(",")))
        assert len(result) == count
        return result

    periods, attacks = timing("periods"), timing("attacks")
    starts = timing("bridge_start", 186)
    assert len(names) == 376+48+7+3+len(starts)
    assert names[376:424] == [f"fx_{i}" for i in range(48)]
    assert names[424:431] == [f"ending_{i}" for i in range(7)]
    assert names[431:434] == [f"opening_{i}" for i in range(3)]
    assert names[434:] == [f"bridge_{i}" for i in range(len(starts))]
    effects = blocks(common[6], 2)
    assert len(effects) == 48
    for name, record in zip(names[376:424], effects):
        check_clip(name, record[2:])
    assert timing("ending_periods", 2) == [350, 466]
    assert timing("opening_periods", 3) == [736, 350, 46]
    check_clip("ending_0", puzzles[229])
    for name in names[425:431]:
        check_clip(name, puzzles[233])
    for name, record in zip(names[431:434], blocks(common[19], 2), strict=True):
        check_clip(name, record[2:])

    # Two rooms share a render exactly when the original score, voice
    # selection and transposition agree. The mix numbers can be arbitrary.
    rooms = iter(names[:376])
    mixes = {}
    charts = []
    for index, level in enumerate((*range(15), 30, *range(15, 30), 31)):
        song = struct.unpack_from("<H", ds, 0x900+level*2)[0] - 0x1000 + 2
        table = struct.unpack_from("<H", ds, 0x940+level*2)[0] - 0x1000 + 2
        opening = struct.unpack_from("<H", game[table], 2)[0]
        notes = [t for t, op, ch, _ in stream(game[song]) if op == 9 and opening & (1 << ch)]
        assert attacks[index] == min(t for t in notes if t >= 174)
        chart = []
        for room in range(5 if level == 30 else 11 if level == 31 else 12):
            mask, shift, duration = struct.unpack_from("<HxxbH", game[table], room*9+2)
            assert periods[index] == duration
            name = next(rooms)
            chart.append((song, mask, shift))
            assert mixes.setdefault((song, mask, shift), name) == name, (level, room)
        charts.append(chart)
    assert len(mixes) == len(set(mixes.values())) == 152
    for (song, _, _), name in mixes.items():
        check_clip(name, game[song])

    # Validate every addressable combination against the source mask and the
    # key of the room where the phrase began. Never accept a wrong-key alias.
    rows = re.findall(r"\{([-0-9, ]+)\},", header.split("short held[][12] = {")[1])
    assert len(rows) == 376
    lookup = names[:376] + names[434:]
    extra = {}
    missing = set()
    links = (ASSETS / "data/links.bin").read_bytes()
    for sector, chart in enumerate(charts):
        exits = {(n-1) % 12 for n in links[sector*48:sector*48+48:12] if n}
        for room, (song, mask, _) in enumerate(chart):
            row = list(map(int, rows.pop(0).split(",")))
            assert len(row) == len(chart)
            for origin, (index, (_, _, shift)) in enumerate(zip(row, chart)):
                key = song, mask, shift
                if index == -1:
                    assert room != origin and (origin or room not in exits)
                    missing.add(key)
                elif 0 <= index < 376:
                    assert lookup[index] == mixes[key]
                else:
                    assert 376 <= index < len(lookup) and key not in mixes
                    assert extra.setdefault(key, lookup[index]) == lookup[index]
                    if origin == 0 and room in exits:
                        assert starts[index-376] == 0
    assert len(extra) == len(starts) and set(extra.values()) == set(names[434:])
    assert missing.isdisjoint(mixes) and missing.isdisjoint(extra)
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        result = Path(tmp)
        for (song, mask, shift), name in extra.items():
            start = starts[int(name.split("_")[1])]
            assert 0 <= start and start % 256 == 0
            check_clip(name, game[song], start)
            # An independent full render must have identical samples after
            # seeking to the saved prefix length, including its release fade.
            export(result, name, render(game[song], ds, mask, shift), True)
            with wave.open(str(result / (name+".wav")), "rb") as full, \
                    wave.open(str(ASSETS / "dos_audio" / (name+".wav")), "rb") as clip:
                full.setpos(start)
                assert full.readframes(full.getnframes()) == clip.readframes(clip.getnframes()), name
        original = struct.unpack_from("<9H", ds, 0xa54)
        masks = list(dict.fromkeys(original))
        assert tuple(masks[i-1] for i in timing("recovery_order", 9)) == original
        assert len(masks) == 6
        parts = [render(puzzles[233], ds, mask) for mask in masks]
        reference = sum(parts, array("h"))
        for name, pcm in zip(names[425:431], parts, strict=True):
            export(result, name, pcm, True, reference)
        for name in names[425:431]:
            path = name + ".wav"
            assert (result/path).read_bytes() == (ASSETS/"dos_audio"/path).read_bytes(), name


def check_mixer():
    # From File 1, Up and Right highlight Settings. Down returns to File 1 after closing.
    # Interrupt the pellet cue, restore the score, then mute FX on their own.
    def press(*buttons):
        return "".join(f"4 {button} -\n6 0 -\n" for button in buttons)

    down, up, right, left, back, start = 128, 64, 16, 32, 2, 8
    shot = "10 1 effect\n"
    cut_fx = "2 8 -\n3 0 -\n3 128 -\n4 0 -\n2 64 -\n2 0 -\n2 64 -\n2 0 -\n4 16 -\n6 0 -\n"
    keys = (
        "20 0 -\n" + press(start, up, right, 1, down, right, back, down, start, start) + "7 0 -\n" +
        shot + cut_fx + "8 0 cut\n" + press(up, left) + "30 0 score\n" +
        press(down, left, back, start) + "25 0 -\n10 1 mix\n" +
        cut_fx + "20 0 still\n" + press(up, right) + "10 0 silence\n"
    )
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as tmp:
        player = Path(tmp) / "play"
        subprocess.run(["cc", "-DENABLE_DIRECTORIES", TESTS / "playthrough.c",
                        "-lmgba", "-o", player], check=True)
        subprocess.run([player, ROOT / "OperationNeptuneAdvance.gba"], cwd=tmp, check=True,
                       input=keys, text=True, stdout=subprocess.DEVNULL)
        levels = (Path(tmp) / "levels.txt").read_text().splitlines()
        peaks = {name: int(hi)-int(lo) for name, lo, hi in map(str.split, levels)}
        assert peaks["cut"] == peaks["silence"] == 0, peaks
        assert all(peaks[name] > 1000 for name in ("effect", "score", "mix", "still")), peaks


if __name__ == "__main__":
    check_bank()
    check_mixer()
    print("376 rooms, 152 mixes, 186 transition mixes, 48 effects, 3 opening and 7 ending arrangements, live muting passed.")
