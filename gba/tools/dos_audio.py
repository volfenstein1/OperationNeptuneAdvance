"""Render the supplied AdLib records using the driver's tables from ON.EXE."""
from array import array
import csv
from collections import Counter
from fractions import Fraction
from pathlib import Path
import struct
import sys
import wave

from inspect_dos import blocks, require

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / ".deps/opl"))
import pyopl

RATE = 13379
DS = 0x26a30


def word(data, pos):
    return int.from_bytes(data[pos:pos+2], "little")


def stream(data):
    """AdLib events from ON.EXE 0x20317, 0x203f9. Time is in timer IRQs."""
    require(data[0] == 3 and data[82] == 1, "expected single AdLib sequence")
    pos = word(data, 83)
    tick = status = 0
    while pos < len(data):
        delay = data[pos]
        pos += 1
        if delay == 255:
            delay = word(data, pos)
            pos += 2
        tick += delay
        if data[pos] >= 128:
            status = data[pos]
            pos += 1
        if status == 255:
            require(data[pos:] in (b"\x01\0", b"\x01\0\0\xff\x01\0"), "unexpected AdLib section")
            yield tick, 15, 0, b""
            return
        op, channel = divmod(status, 16)
        size = {8: 0, 9: 2, 12: 1, 14: 2}[op]
        require(channel < 11, "unknown FM voice")
        yield tick, op, channel, data[pos:pos+size]
        pos += size
    raise ValueError("missing end of AdLib sequence")


def render(data, ds, mask=0x7ff, shift=0):
    # The DOS mixer drives one OPL2 in rhythm mode with six melodic voices.
    # Render independently so the GBA can mix a new effect at any time.
    opl = pyopl.opl(RATE, 2, 1)
    write = opl.writeReg
    rhythm = 0x20
    write(1, 32)
    write(0xbd, rhythm)
    high = [0]*6
    pitch = [0]*11
    note = [128]*11
    pcm = bytearray()

    def advance(ticks):
        remaining = round(ticks*16384*RATE/1193182) - len(pcm)//2
        while remaining > 0:
            size = min(remaining, 512)
            buffer = bytearray(2*size)
            opl.getSamples(buffer)
            pcm.extend(buffer)
            remaining -= size

    for tick, op, ch, args in stream(data):
        advance(tick)
        if op == 15:
            break
        if not mask & (1 << ch):
            continue
        first, second = ds[0x3443+2*ch:0x3445+2*ch]
        voice = ch if ch < 9 else 17-ch
        if op == 12:
            # 0x1fbb6. Patches contain one or two five-register operators.
            pos = word(data, 88+2*args[0])
            for slot in (first, second):
                if slot == 255:
                    break
                for reg in ds[0x346b:0x3470]:
                    write(reg+ds[0x3459+slot], data[pos])
                    pos += 1
                if slot == first and ch not in (7, 9):
                    write(0xc0+voice, data[pos])
                    pos += 1
            continue
        if op == 8:
            note[ch] = 128
            if ch < 6:
                write(0xb0+ch, high[ch] & 0xdf)
            else:
                rhythm &= ~(1 << (10-ch))
                write(0xbd, rhythm)
            continue
        if op == 9:
            note[ch], volume = args
            carrier = first if second == 255 else second
            write(0x40+ds[0x3459+carrier], volume)
        else:
            pitch[ch] = int.from_bytes(args, "little", signed=True)
        if note[ch] >= 128:
            continue
        # 0x1fc84. The low byte selects an F-number table, the signed
        # high byte an offset in semitones. Use the actual driver values.
        key = max(0, min(95, note[ch]+shift+(pitch[ch]>>8)-12))
        offset = 0x35b0 + 24*(pitch[ch]&255) + 2*ds[0x34f0+key]
        freq = word(ds, offset) | ds[0x3470+key]<<10
        require(0 < freq < 8192, "invalid OPL frequency")
        write(0xa0+voice, freq&255)
        if ch < 6:
            high[ch] = 32 | freq>>8
            write(0xb0+ch, high[ch])
        else:
            write(0xb0+voice, freq>>8)
            rhythm |= 1 << (10-ch)
            write(0xbd, rhythm)
    advance(tick+10)
    samples = array("h", pcm)
    if sys.byteorder != "little":
        samples.byteswap()
    return samples


def export(folder, name, pcm, music=False, reference=None, start=0):
    # Signed 16-bit mixer output to mono unsigned PCM. Leave headroom for
    # concurrent effects, and fade the very end to avoid clicks on release.
    level = pcm if reference is None else reference
    peak = max(map(abs, level))
    require(peak > 0, f"silent audio record {name}")
    gain = min(105/peak, (15 if music else 21)/(sum(x*x for x in level)/len(level))**0.5)
    samples = bytearray(128+round(x*gain) for x in pcm)
    for i in range(1, 129):
        samples[-i] = 128+round((samples[-i]-128)*i/128)
    with wave.open(str(folder / (name+".wav")), "wb") as out:
        out.setparams((1, 1, RATE, 0, "NONE", "not compressed"))
        # Normalize and fade the complete take before dropping a prefix.
        # Sample i in the retained part must match sample start+i exactly.
        require(0 <= start < len(samples), f"invalid cue start for {name}")
        out.writeframes(samples[start:])


def prepare_audio(root, exe, common, game, puzzles):
    folder = root / "dos_audio"
    folder.mkdir(exist_ok=True)
    ds = exe[DS:]
    effects = blocks(common[6], 2)
    require(len(effects) == 48, "missing sound effects")
    for i, record in enumerate(effects):
        require(record.startswith(b"S\0"), "unknown sound header")
        export(folder, f"fx_{i}", render(record[2:], ds))
    # ON.EXE 0xb686 selects NEP000[17 + device]. The ship reuses the
    # Voyager score, initially with voices 7 and 10 disabled (0xb49a).
    opening = [record[2:] for record in blocks(common[19], 2)]
    require(len(opening) == 3 and opening[1] == puzzles[229], "unexpected title scores")
    opening_periods = [list(stream(record))[-1][0] for record in opening]
    for i, record in enumerate(opening):
        mask = 0x7ff ^ 0x480 if i == 1 else 0x7ff
        export(folder, f"opening_{i}", render(record, ds, mask), True)

    # Read the entire recovery cycle directly from the supplied driver.
    # Three selections repeat. Share their PCM and keep one gain throughout.
    order = struct.unpack_from("<9H", ds, 0xa54)
    masks = list(dict.fromkeys(order))
    require(len(masks) == 6, "unexpected Expert voice table")
    phrases = [1 + masks.index(mask) for mask in order]
    ending_periods = [list(stream(puzzles[i]))[-1][0] for i in (229, 233)]
    require(ending_periods[1] == word(ds, 0xa2c), "unexpected Expert phrase length")
    export(folder, "ending_0", render(puzzles[229], ds), True)
    rescue = [render(puzzles[233], ds, mask) for mask in masks]
    reference = sum(rescue, array("h"))
    for i, pcm in enumerate(rescue):
        export(folder, f"ending_{i+1}", pcm, True, reference)

    # ON.EXE 0x735a / 0x7379 adds the audio device number to both tables.
    # Device 2 is AdLib. The room records select voices and transposition.
    arrangements = {}
    rooms = []
    charts = []
    periods = []
    attacks = []
    # The dock runs for 29 swimming steps before the instruction screen.
    # Resuming it does not replay a note that was released under that screen.
    dock_ticks = 29*6
    for level in (*range(15), 30, *range(15, 30), 31):
        song = word(ds, 0x900+2*level) - 0x1000 + 2
        config = word(ds, 0x940+2*level) - 0x1000 + 2
        require(song in range(99, 124, 4) and config in range(127, 180, 4), "invalid music table")
        count = 5 if level == 30 else 11 if level == 31 else 12
        events = list(stream(game[song]))
        period = events[-1][0]
        periods.append(period)
        chart = []
        for room in range(count):
            section, mask, _, shift, duration = struct.unpack_from("<HHHbH", game[config], 9*room)
            require(not section and duration == period, "unexpected music section")
            if not room:
                attacks.append(next(t for t, op, ch, _ in events
                                    if t >= dock_ticks and op == 9 and mask & (1 << ch)))
            key = song, mask, shift
            chart.append(key)
            if key not in arrangements:
                name = f"mix_{len(arrangements)}"
                export(folder, name, render(game[song], ds, mask, shift), True)
                arrangements[key] = name
            rooms.append(arrangements[key])
        charts.append(chart)

    # 0x7672 applies the destination mask now. 0x73c1 sets its key at
    # the next phrase. Reuse any matching mix across the whole cartridge.
    # Additional full-length clips must share 32 MiB with the VGA scenes.
    # Cover all exits from the starting room, then favor combinations used
    # by more directed exits per byte. Use the maps, independent of replays.
    links = (root / "data/links.bin").read_bytes()
    uses = Counter()
    extra = set()
    lengths = {}
    for sector, chart in enumerate(charts):
        for i, dest in enumerate(links[sector*48:sector*48+48]):
            if not dest:
                continue
            song, mask, _ = chart[(dest-1) % 12]
            key = song, mask, chart[i % 12][2]
            if key not in arrangements:
                lengths[song] = periods[sector] + 10
                uses[key] += 1
                if i % 12 == 0:
                    extra.add(key)

    def rank(key):
        return Fraction(uses[key], lengths[key[0]]), uses[key], key

    def size(key):
        return round(lengths[key[0]]*16384*RATE/1193182)

    remaining = 2850000 - sum(map(size, extra))
    require(remaining >= 0, "launch audio exceeds transition budget")
    for key in sorted(uses.keys() - extra, key=rank, reverse=True):
        if size(key) <= remaining:
            extra.add(key)
            remaining -= size(key)
    # Keep the original full-length bank, including every launch exit.
    # Additional arrangements are only entered mid-phrase. Profile the
    # earliest such entry across both campaigns, keeping at least 2,048
    # samples of lead-in and more for frequently revisited combinations.
    starts = dict.fromkeys(extra, 0)
    possible = {(song, mask, shift) for chart in charts
                for song, mask, _ in chart for _, _, shift in chart}
    with Path(__file__).with_name("bridge_usage.csv").open(newline="") as source:
        for row in csv.DictReader(source):
            key = tuple(int(row[k]) for k in ("song", "mask", "shift"))
            require(key in possible and key not in arrangements, "invalid transition profile")
            lead = 2048 + 256 * (int(row["crossings"]) - 1)
            starts.setdefault(key, max(0, (int(row["first_sample"]) - lead) // 256 * 256))

    bridges = []
    offsets = []
    for key, start in sorted(starts.items()):
        song, mask, shift = key
        name = f"bridge_{len(bridges)}"
        export(folder, name, render(game[song], ds, mask, shift), True, start=start)
        arrangements[key] = name
        bridges.append(name)
        offsets.append(start)
    # A missing held key uses the destination arrangement at the current
    # sample position. The next boundary always starts its native key.
    lookup = rooms + bridges
    held = []
    for chart in charts:
        for song, mask, _ in chart:
            row = [arrangements.get((song, mask, shift)) for _, _, shift in chart]
            held.append([lookup.index(name) if name else -1 for name in row])

    def table(name, entries):
        return ("inline constexpr bn::sound_item " + name + "[] = {\n" +
                "".join(f"    bn::sound_items::{entry},\n" for entry in entries) + "};\n")

    (root / "sound_items.h").write_text(
        '#pragma once\n#include "bn_sound_items.h"\nnamespace reef::sound {\n' +
        f"inline constexpr unsigned dock_ticks = {dock_ticks};\n" +
        "inline constexpr unsigned attacks[] = {" + ", ".join(map(str, attacks)) + "};\n" +
        "inline constexpr unsigned periods[] = {" + ", ".join(map(str, periods)) + "};\n" +
        table("music", rooms) + table("fx", [f"fx_{i}" for i in range(len(effects))]) +
        table("endings", [f"ending_{i}" for i in range(1 + len(masks))]) +
        "inline constexpr unsigned recovery_order[] = {" + ", ".join(map(str, phrases)) + "};\n" +
        table("opening", [f"opening_{i}" for i in range(3)]) +
        "inline constexpr unsigned ending_periods[] = {" + ", ".join(map(str, ending_periods)) + "};\n" +
        "inline constexpr unsigned opening_periods[] = {" + ", ".join(map(str, opening_periods)) + "};\n" +
        table("bridges", bridges) +
        "inline constexpr unsigned bridge_start[] = {" + ", ".join(map(str, offsets)) + "};\n" +
        "inline constexpr short held[][12] = {\n" +
        "".join("    {" + ", ".join(map(str, row)) + "},\n" for row in held) + "};\n}\n")
    print(f"AdLib audio: {len(arrangements)-len(bridges)} room mixes, {len(bridges)} transitions, "
          f"3 opening and 7 ending arrangements, {len(effects)} effects")
