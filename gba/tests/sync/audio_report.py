"""Check audio calls, sample positions and recorded PCM for the audio milestone."""

from collections import Counter
from csv import writer
from hashlib import sha256
import json
from math import sqrt
import re

from audio_cues import DEST, DIVES, SCENES, mixer, read_mix, changes
from audio_sync import RATES, read_pcm, sample_times
from scenarios import ROM, ROOT
from voyage import OUT as VOYAGES


def rows(folder, file):
    return [line.split() for line in (folder / file).read_text().splitlines()]


def score(active):
    return [
        (name, pos)
        for name, pos, vol in active.values()
        if not name.startswith("fx_") and vol
    ]


def check_controls(mapping):
    for name, expected in (
        ("room", "mix_0"),
        ("intro", "opening_1"),
        ("v15", "ending_0"),
        ("e15", "ending_2"),
    ):
        folder = DEST / (name + "-mute")
        trace = list(read_mix(folder, mapping))
        pcm = read_pcm(folder, "gba")
        silent = [i for i, row in enumerate(trace) if row[4] & 1]
        start, end = min(silent), max(silent) + 1
        assert silent == list(range(start, end)) and end - start >= 40
        # Allow queued mixer buffers to drain. Sample both the emulated
        # channels and the actual output before and after the mute.
        lo, hi = trace[start + 6][1], trace[end - 2][1]
        assert max(map(abs, pcm[lo:hi])) == 0, name
        assert not any(score(row[5]) for row in trace[start:end])
        _, _, _, phase, _, active = trace[end]
        [(cue, pos)] = score(active)
        assert cue == expected and pos == phase * 752483 >> 28 and pos > 1000, (
            name,
            cue,
            pos,
            phase,
        )
        assert max(map(abs, pcm[trace[end + 5][1] : trace[end + 58][1]])) > 500
        if name in ("v15", "intro"):
            effect = "fx_45" if name == "v15" else "fx_42"
            muted = [i for i, row in enumerate(trace) if row[4] & 2]

            def playing(n):
                return any(
                    cue == effect and vol for cue, _, vol in trace[n][5].values()
                )

            assert playing(min(muted) - 2) and playing(max(muted) + 3)
            assert not any(playing(n) for n in muted)
            assert score(trace[min(muted) + 6][5])
        if name in ("v15", "e15"):
            assert not any(row[5] for row in trace[-32:]), (name, "skip")
            assert not any(pcm[trace[-24][1] :]), (name, "skip PCM")
        elif name == "intro":
            assert score(trace[-1][5])[0][0] == "opening_0"
        print(
            f"{name} muted {end-start} frames, silent PCM, resumed {cue} at sample {pos}"
        )


def envelope(folder, start, seconds):
    # RMS in 20 ms windows. Use amplitude contours so that near-silent
    # percussion rests don't count as a different instrument on 8-bit GBA.
    tracks = []
    for system, offset in zip(("dos", "gba"), start):
        pcm = read_pcm(folder, system)
        rate = RATES[system]
        series = []
        for j in range(int(seconds * 50)):
            chunk = pcm[offset + j * rate // 50 : offset + (j + 1) * rate // 50]
            series.append(sqrt(sum(x * x for x in chunk) / len(chunk)))
        tracks.append(series)
    d, g = tracks

    def similarity(delay):
        xs, ys = d[6:-6], g[6 + delay : len(g) - 6 + delay]
        return sum(a * b for a, b in zip(xs, ys)) / sqrt(
            sum(a * a for a in xs) * sum(b * b for b in ys)
        )

    peak, delay = max((similarity(i), i) for i in range(-5, 6))
    assert peak > 0.8, (folder.name, peak)
    print(
        f"{folder.name} {seconds}s RMS envelope, zero lag {similarity(0):.3f}, best {peak:.3f} at GBA {delay*20:+d} ms"
    )


def compare(mapping, digest):
    result = []
    for name in (*DIVES, *SCENES):
        folder = DEST / name
        calls = rows(folder, "dos.sound")
        assert calls and all(len(row) == 10 for row in calls), name
        events = list(changes(folder, mapping))

        def dos(kind, arg=None):
            return [
                int(r[1])
                for r in calls
                if r[3] == kind and (arg is None or int(r[4]) == arg)
            ]

        def gba(cue):
            return [row[1] for row in events if row[5] == cue]

        def pair(label, d, g, limit):
            delta = round(1000 * (g / 32768 - d / 44100), 1)
            assert abs(delta) <= limit, (name, label, delta)
            result.append(
                [
                    name,
                    label,
                    round(d * 1000 / 44100, 1),
                    round(g * 1000 / 32768, 1),
                    delta,
                    digest,
                ]
            )

        if name == "tide":
            d0, g0 = [sample_times(folder, sys)[0] for sys in ("dos", "gba")]
            (room,) = dos("room")
            (phrase,) = dos("phrase")
            assert [int(r[6]) for r in calls if r[3] in ("launch", "room")] == [
                16,
                1040,
            ]
            assert [int(r[7]) for r in calls if r[3] in ("launch", "room")] == [-3, -1]
            (bridge,) = [ev for ev in events if ev[5].startswith("bridge_")]
            assert bridge[6] > 70000
            pair("Second room voices from control", room - d0, bridge[1] - g0, 100)
            pair("Next phrase from control", phrase - d0, gba("mix_83")[0] - g0, 100)
        if name in ("fish", "v00", "v15", "e15"):
            # Exclude startup, instructions and the second sector launch.
            cutoff = next(
                (int(r[1]) for r in calls if r[3] == "stop" and int(r[2]) >= 0), 1 << 31
            )
            triggers = [
                int(r[4])
                for r in calls
                if r[3] == "fx" and int(r[2]) >= 0 and int(r[1]) < cutoff
            ]
            for id in (13, 15, 22, 24, 25, 26, 27, 47):
                assert triggers.count(id) == len(gba(f"fx_{id}")), (
                    name,
                    id,
                    triggers.count(id),
                    len(gba(f"fx_{id}")),
                )
            if name == "fish":
                d0, g0 = [sample_times(folder, sys)[0] for sys in ("dos", "gba")]
                for id, label in ((24, "Shot"), (25, "Impact")):
                    pair(
                        label + " trigger from control",
                        dos("fx", id)[0] - d0,
                        gba(f"fx_{id}")[0] - g0,
                        100,
                    )
        if name == "v00":
            trace = list(read_mix(folder, mapping))
            station = [r for r in calls if int(r[2]) == 694]
            assert station[0][3] == "stop"
            # The DOS dial spins through setup before each player-controlled
            # stage. Compare playable substeps from the final setup clunk.
            labels = {r[1]: int(r[3]) for r in rows(folder, "gba.events")}
            passed = gba("fx_32")[-2:]
            assert len(gba("fx_39")) == 2 and len(dos("fx", 39)) == 6
            assert all(
                not score(r[5])
                for r in trace
                if labels["station"] <= r[1] <= labels["delivered"]
            )
            assert not gba("fx_23") and gba("fx_29")
            for i in (0, 1):
                start = dos("fx", 39)[i * 3 + 2]
                d = [t for t in dos("fx", 38) if start < t < dos("fx", 32)[-2 + i]]
                g = [t for t in gba("fx_38") if gba("fx_39")[i] <= t < passed[i]]
                assert len(d) == [16, 24][i] and len(g) >= len(d) - 2, (d, g)
                for j in (1, 2, 3, 4):
                    pair(
                        f"Lock {i+1} click {j+1} from first click",
                        d[j] - d[0],
                        g[j] - g[0],
                        30,
                    )
                pair(
                    f"Lock {i+1} accepted from first click",
                    dos("fx", 32)[-2 + i] - d[0],
                    passed[i] - g[0],
                    400,
                )
                print(f"Lock {i+1} playable clicks DOS {len(d)}, GBA {len(g)}")
            assert len(dos("fx", 32)) == len(gba("fx_32")) == 5
        if name in ("v15", "e15"):
            d0 = dos("play", 49)[0]
            g0 = gba("ending_0" if name == "v15" else "ending_1")[0]
            if name == "v15":
                pair(
                    "Surface from score start",
                    dos("fx", 44)[0] - d0,
                    gba("fx_44")[0] - g0,
                    25,
                )
                pair(
                    "Flyover from score start",
                    dos("repeat", 45)[0] - d0,
                    gba("fx_45")[0] - g0,
                    25,
                )
                assert len(gba("fx_45")) == 3 and len(gba("ending_0")) >= 3
                # DOS records cancellation at the stop call. Compare the
                # first mixer frame without the effect after its final loop.
                final_loop = gba("fx_45")[-1]
                stopped = next(
                    r[1]
                    for r in read_mix(folder, mapping)
                    if r[1] > final_loop
                    and not any(ch[0] == "fx_45" for ch in r[5].values())
                )
                pair(
                    "Flyover stop from score start",
                    dos("cancel", 45)[0] - d0,
                    stopped - g0,
                    40,
                )
            else:
                masks = [int(r[6]) for r in calls if r[3] == "orchestration"]
                assert len(masks) >= 10 and masks[9] == masks[0]
                unique = list(dict.fromkeys(masks[:9]))
                recovery = [e for e in events if e[5].startswith("ending_")]
                assert [unique[int(e[5][7:])-1] for e in recovery[:9]] == masks[:9]
                for i in range(1, 9):
                    pair(
                        f"Voice mask {masks[i]:#05x} from score start",
                        dos("orchestration", i)[0] - d0,
                        recovery[i][1] - g0,
                        30,
                    )
                assert not gba("fx_45") and not gba("fx_27")
            envelope(folder, [d0, g0], 10.3 if name == "v15" else 57.5)
        if name == "intro":
            assert len(gba("fx_41")) == len(dos("fx", 41)) == 21
            d0 = dos("play", 49)[0]
            g0 = gba("opening_1")[0]
            assert len(gba("fx_42")) >= 20
            pair(
                "Ship effect from approach",
                dos("fx", 43)[0] - d0,
                gba("fx_43")[0] - g0,
                100,
            )
            assert len(gba("opening_2")) == 3
            for i, (d, g) in enumerate(
                zip(dos("play", 50), gba("opening_2"), strict=True)
            ):
                pair(f"Logo accent {i+1} from approach", d - d0, g - g0, 120)
    with (DEST / "timings.csv").open("w", newline="") as f:
        w = writer(f)
        w.writerow(
            [
                "Run",
                "Event and reference",
                "DOS ms",
                "GBA ms",
                "GBA minus DOS ms",
                "ROM SHA-256",
            ]
        )
        w.writerows(result)
    for row in result:
        print(*row[:-1])


def crossings(mapping, digest):
    header = (ROOT / "generated/sound_items.h").read_text()
    names = re.findall(r"bn::sound_items::(\w+)", header)
    lookup = names[:376] + [n for n in names if n.startswith("bridge_")]
    starts = list(map(int, re.search(r"bridge_start\[\] = \{([^}]+)\}", header)[1].split(",")))
    assert len(starts) == len(lookup) - 376
    held = [
        list(map(int, row.split(",")))
        for row in re.findall(
            r"\{([-0-9, ]+)\},", header.split("short held[][12] = {")[1]
        )
    ]
    data = json.loads((VOYAGES / "results.json").read_text())
    assert data["rom"] == digest and data["coverage"]["issues"] == 0
    records = []
    for name, run in data["runs"].items():
        folder = VOYAGES / name
        assert (folder / "rom.sha256").read_text().strip() == digest
        assert (folder / "mixer.sha256").read_text().strip() == digest
        timeline = rows(folder, "gba.log")
        trace = list(read_mix(folder, mapping))
        origin = 185 if name.startswith("e") else 0
        transitions = {}
        prev, last_phase = -1, 0
        key = 0
        for frame, s, room, phase, muted, active in trace:
            if frame < 12:
                continue
            local = (room - origin) % 12
            if prev < 0 or phase < last_phase:
                key = local
            if prev >= 0 and room >= 0 and prev != room:
                pos = held[room][key]
                sample = phase * 752483 >> 28
                start = starts[pos - 376] if pos >= 376 else 0
                if sample < start:
                    pos = -1
                    start = 0
                take = lookup[pos if pos >= 0 else room]
                sounding = score(active)
                assert len(sounding) == 1 and sounding[0][0] == take, (
                    name,
                    frame,
                    take,
                    sounding,
                )
                assert sounding[0][1] + start == sample, (name, frame, sounding, start, sample)
                method = (
                    "early key"
                    if pos < 0
                    else "transition mix" if pos >= 376 else "room mix"
                )
                transitions[frame] = [
                    prev - origin,
                    room - origin,
                    key + 1,
                    take,
                    method,
                ]
            prev, last_phase = room, phase
        for tick in run["crossings"]:
            video = int(timeline[tick][0])
            before, after = int(timeline[tick - 1][3]), int(timeline[tick][3])
            candidates = [
                f
                for f, t in transitions.items()
                if t[:2] == [before, after] and abs(f - video) <= 3
            ]
            if not candidates:
                # The rescue sequence can replace a room without playing a
                # seam. Its new score starts after the reserve prompt.
                assert any(
                    int(e[0]) == tick and e[1] == "rescue"
                    for e in rows(folder, "gba.events")
                ), (name, tick, video, before, after)
                records.append(
                    [
                        name,
                        tick,
                        before % 12 + 1,
                        after % 12 + 1,
                        "",
                        "",
                        "rescue",
                        digest,
                    ]
                )
                continue
            info = transitions.pop(candidates[0])
            records.append(
                [name, tick, before % 12 + 1, after % 12 + 1, *info[2:], digest]
            )
        assert not transitions, (name, transitions)
    assert len(records) == 524
    assert sum(row[-2] == "rescue" for row in records) == 4
    with (DEST / "crossings.csv").open("w", newline="") as f:
        w = writer(f)
        w.writerow(
            [
                "Run",
                "Tick",
                "From room",
                "To room",
                "Phrase began in room",
                "GBA sample",
                "Routing",
                "ROM SHA-256",
            ]
        )
        w.writerows(records)
    print(len(records), "crossings", dict(Counter(row[-2] for row in records)))
    assert all(row[-2] != "early key" for row in records)


if __name__ == "__main__":
    digest = sha256(ROM.read_bytes()).hexdigest()
    assert (DEST / "rom.sha256").read_text().strip() == digest
    print("ROM", digest)
    mapping = mixer()
    check_controls(mapping)
    compare(mapping, digest)
    crossings(mapping, digest)
