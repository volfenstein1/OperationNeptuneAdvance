"""Audit mGBA frame counters, rendered transfers and pressure runs."""

import csv
from array import array
from collections import Counter, defaultdict, namedtuple
from itertools import pairwise

from audio_cues import mixer, read_mix
from audio_report import score
from performance import DIGEST, LONG, NAMES, OUT, ROOT, RUNS, WORK
from PIL import Image, ImageChops
from scenarios import stage

Frame = namedtuple(
    "Frame",
    "video cpu blank missed expert room screen phase x y ink oxygen shot1 shot2 keys art rows slots cargo reserves free_tiles free_blocks",
)
SCREENS = [
    "swim",
    "pause",
    "manifest",
    "entry",
    "solution",
    "recorded",
    "log",
    "missing",
    "lock",
    "accepted",
    "assist",
    "rescue",
    "dock",
    "dispatch",
    "calculator",
    "transmission",
    "hint",
    "diagram",
    "tip",
    "guide",
]
CPU, BLANK = 4389, 1309  # 280896 and 83776 cycles at TM2 / 64
MOTION = {"swim", "between ticks", "crossing"}


def read(folder):
    with (folder / "timing.log").open() as source:
        for line in source:
            yield Frame(*map(int, line.split()))


def classify(prev, r, active):
    if not active:
        return "boot/title"
    if not prev:
        return "load " + SCREENS[r.screen]
    if r.screen != prev.screen:
        return SCREENS[prev.screen] + " to " + SCREENS[r.screen]
    if r.screen:
        if r.screen == 3 and r.missed:
            return "redraw answer"
        if r.screen == 15 and r.missed:
            return "prepare instrument"
        return SCREENS[r.screen]
    if r.room != prev.room:
        return "crossing"
    return "swim" if r.phase != prev.phase else "between ticks"


def summary(samples):
    case, peak = max(samples, key=lambda pair: pair[1].cpu)
    _, vb = max(samples, key=lambda pair: pair[1].blank)
    return [
        len(samples),
        sum(r.missed for _, r in samples),
        max(r.missed for _, r in samples),
        peak.cpu,
        round(peak.cpu * 100 / CPU, 2),
        vb.blank,
        round(vb.blank * 100 / BLANK, 2),
        sum(r.blank > BLANK for _, r in samples),
        min(r.free_tiles for _, r in samples),
        min(r.free_blocks for _, r in samples),
        case,
        peak.video,
        peak.phase,
    ]


def routes():
    groups = defaultdict(list)
    actions = defaultdict(list)
    rooms = set()
    mapping = mixer()
    seams = launches = rescues = 0
    over = Counter()
    for suite, names in [("short", RUNS), ("full", NAMES)]:
        for name in names:
            case = suite + "-" + name
            folder = WORK / case
            assert (folder / "verified").read_text() == DIGEST
            reference = (OUT if suite == "short" else LONG) / name
            expert, sector = stage(name)
            log = [
                list(map(int, line.split()))
                for line in (reference / "gba.log").read_text().splitlines()
            ]
            # Each input changing the room must have a first frame and a
            # following frame with the very same 240x144 playfield.
            moves = [(b[1], b[0], b[3], 1) for a, b in pairwise(log) if a[3] != b[3]]
            checks = [
                tuple(map(int, l.split())) for l in (folder / "seams.log").read_text().splitlines()
            ]
            assert checks == moves, (name, checks, moves)
            seams += len(checks)
            if suite == "full" and name != "rescue":
                next_case = name[0] + f"{sector + 1:02}"
                first = (OUT if sector == 14 else LONG) / next_case
                with (first / "gba.rgb").open("rb") as f:
                    view = f.read(240 * 144 * 4)
                strip = 240 * 160 * 4
                tail = (folder / "launch.rgb").read_bytes()
                assert len(tail) == 5 * strip and len(view) == 240 * 144 * 4
                assert all(tail[i * strip : i * strip + len(view)] == view for i in range(4)), name
                launches += 1
            active = False
            prev = None
            by_video = {}
            for r in read(folder):
                if not r.cpu:  # Constructor on first boot and hard resets
                    active = False
                    prev = r
                    continue
                assert prev and r.video - prev.video == 1 + r.missed, (case, r, prev)
                assert 0 <= r.free_tiles <= 1024 and 0 <= r.free_blocks <= 32
                by_video[r.video] = r
                entering = not active and r.shot1 == r.shot2 == -1 and r.ink > 0
                active |= entering
                action = classify(None if entering else prev, r, active)
                location = ("-", 0, 0)
                if active:
                    assert r.expert == expert and 0 <= r.room < 192, (case, r)
                    location = ("Expert" if expert else "Voyager", r.room // 12 + 1, r.room % 12 + 1)
                    if action in MOTION:
                        assert not r.missed and r.art == r.room + 185 * expert and r.rows == 18, (
                            case,
                            action,
                            r,
                        )
                        rooms.add(location)
                        if action == "crossing":
                            assert r.phase == (prev.phase + 1) % 120
                if r.blank > BLANK:
                    over[action] += 1
                    assert r.art != prev.art and r.rows == 18, (case, prev, r)
                groups[(*location, action)].append((case, r))
                actions[action].append((case, r))
                prev = r
            channels = {row[0]: row for row in read_mix(folder, mapping)}
            rescue_ticks = {
                int(row[0]) for line in (reference / "gba.events").read_text().splitlines()
                if (row := line.split())[1] == "rescue"
            } if suite == "full" else set()
            for tick, video, room, _ in moves:
                # Use the controller event to distinguish a rescue from a
                # crossing. A fast rescue can have resumed the score already
                # when the probe samples the first visible playfield.
                _, _, music_room, _, _, playing = channels[video - 1]
                if tick in rescue_ticks:
                    r = by_video.get(video - 1, by_video[video])
                    assert r.screen == 0 and r.oxygen == 4, (case, tick, r)
                    prev = by_video[r.video - 1 - r.missed]
                    assert prev.screen == 11 and not prev.oxygen
                    assert channels[r.video - 1][2] == -1
                    assert channels[r.video][2] == room + 185 * expert
                    assert any(n == "fx_29" for n, _, _ in playing.values())
                    rescues += 1
                else:
                    assert music_room == room + 185 * expert and len(score(playing)) == 1, (
                        case,
                        tick,
                        playing,
                    )
                    r = by_video[video - 1]
                assert r.room == room and r.rows == 18, (case, tick, r)
    assert len(rooms) == 376 and launches == 30 and seams == 575 and rescues == 4
    assert not over, over
    fields = [
        "updates",
        "missed_frames",
        "max_consecutive_misses",
        "peak_cpu_ticks",
        "peak_cpu_pct",
        "peak_vblank_ticks",
        "peak_vblank_pct",
        "over_vblank",
        "min_free_obj_tiles",
        "min_free_bg_blocks",
        "cpu_peak_replay",
        "cpu_peak_video",
        "cpu_peak_phase",
    ]
    with (WORK / "rooms.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["campaign", "sector", "room", "action", *fields, "sha256"])
        for key, items in sorted(groups.items()):
            writer.writerow([*key, *summary(items), DIGEST])
    with (WORK / "actions.csv").open("w") as f:
        writer = csv.writer(f)
        writer.writerow(["action", *fields, "sha256"])
        for key, items in sorted(actions.items()):
            writer.writerow([key, *summary(items), DIGEST])
    all_samples = [item for rows in actions.values() for item in rows]
    motion = [item for key, rows in actions.items() if key in MOTION for item in rows]
    # Every miss during a run must belong to a known load, redraw or switch.
    for key, items in actions.items():
        if any(r.missed for _, r in items):
            assert (
                " to " in key
                or key.startswith("load ")
                or key == "boot/title"
            ), key
    print("All updates", summary(all_samples))
    print("Motion", summary(motion))
    print("Peak motion", max(motion, key=lambda x: x[1].cpu))
    print("Peak VBlank", max(all_samples, key=lambda x: x[1].blank))
    print("Transfers exceeding VBlank", dict(over))
    print("Matched", len(rooms), "rooms,", seams, "transfer pairs,", launches, "departures.")


def stress():
    assert (WORK / "pressure.sha256").read_text() == DIGEST
    for name in ("burst/v10", "assisted", "assisted-shots", "seam/reverse", "panels"):
        peak = max(read(WORK / name), key=lambda r: r.blank)
        assert peak.blank <= BLANK, (name, peak)
    mapping = mixer()
    for name in ("burst/v10", "assisted", "assisted-shots"):
        folder = WORK / name
        room = [r for r in read(folder) if r.room == 130 and not r.screen]
        assert room and all(
            not r.missed and r.art == 130 and r.rows == 18 and r.free_tiles > 0 for r in room
        )
        trace = {v: (s, active) for v, s, _, _, _, active in read_mix(folder, mapping)}
        # The final four probe frames are for the launch stability check.
        # Restrict the test to the actual recorded audio interval.
        audio = array("h", (folder / "gba.pcm").read_bytes())
        levels = []
        shots = 0
        for r in room:
            if r.video not in trace:
                assert r.video > max(trace) and r.video <= max(trace) + 4
                continue
            end, active = trace[r.video]
            begin = trace[r.video - 1][0]
            assert 546 <= end - begin <= 552 and len(score(active)) == 1, (name, r, active)
            levels.append(max(map(abs, audio[begin * 2 : end * 2])))
            if r.shot1 == r.shot2 == 0:
                shots += 1
        assert min(levels) > 0
        if name != "assisted":
            assert shots and any(
                sum(n == "fx_24" for n, _, _ in trace[r.video][1].values()) == 2
                for r in room
                if r.video in trace
            )
        print(
            name,
            len(levels),
            "audio frames, minimum peak",
            min(levels),
            "dual flying",
            shots,
            "peak CPU",
            max(r.cpu for r in room),
            "min free tiles",
            min(r.free_tiles for r in room),
        )

    def image(folder, tag):
        return Image.frombytes("RGB", (240, 160), (WORK / folder / (tag + ".rgb")).read_bytes()).crop(
            (0, 0, 240, 144)
        )

    for tag in ("pair", "moving"):
        diff = ImageChops.difference(image("assisted", tag), image("assisted-shots", tag))
        # Two distinct moving ink pellets. All scenery and actors outside
        # these two 8x8 footprints must be pixel-identical to the control.
        left, top, right, bottom = diff.getbbox()
        print(tag, "shot bounds", left, top, right, bottom)
        for x, y in ((left, bottom - 8), (right - 8, top)):
            assert diff.crop((x, y, x + 8, y + 8)).getbbox()
            diff.paste((0, 0, 0), (x, y, x + 8, y + 8))
        assert not diff.getbbox()
    reverse = WORK / "seam/reverse"
    crossings = [tuple(map(int, l.split())) for l in (reverse / "seams.log").read_text().splitlines()]
    assert len(crossings) == 16 and all(
        t == 62 + 3 * i and ok for i, (t, _, _, ok) in enumerate(crossings)
    )
    by_video = {r.video: r for r in read(reverse)}
    assert all(not by_video[v - 1].missed and by_video[v - 1].rows == 18 for _, v, _, _ in crossings)
    swaps = defaultdict(list)
    for a, b in pairwise(read(WORK / "panels")):
        if (a.screen, b.screen) in [(3, 14), (14, 3), (4, 17), (17, 4)]:
            swaps[a.screen, b.screen].append(b)
    assert len(swaps) == 4
    for key, frames in swaps.items():
        assert len(frames) == 50 and len({(r.free_tiles, r.free_blocks) for r in frames}) == 1
        # Bound the delay rather than requiring each transition to drop
        # exactly two frames. Entering the calculator now costs at most one.
        missed = Counter(r.missed for r in frames)
        assert max(missed) <= (1 if key == (3, 14) else 2), (key, missed)
        print("Screen swap", key, "ticks", min(r.cpu for r in frames), max(r.cpu for r in frames),
              "missed-frame counts", dict(missed))


def endurance():
    folder = WORK / "endurance"
    assert (folder / "rom.sha256").read_text() == DIGEST
    tags = {k: int(v) for k, v in map(str.split, (folder / "tags").read_text().splitlines())}
    saves = {}
    for line in (folder / "saves.txt").read_text().splitlines():
        key, *data = line.split()
        saves[key[:-4]] = tuple(int(v, 16) for v in data)

    def screen(tag):
        data = (folder / (tag + ".rgb")).read_bytes()
        assert len(data) == 240 * 160 * 3
        return data

    layouts = (ROOT / "generated/data/sectors.bin").read_bytes()
    frames = {r.video: r for r in read(folder)}
    peak = max(frames.values(), key=lambda r: r.blank)
    assert peak.blank <= BLANK, peak

    def at(tag):
        return frames[tags[tag]]

    assert sum(r.cpu == 0 for r in frames.values()) == 2
    for a, b in pairwise(frames.values()):
        if b.cpu:
            assert b.video - a.video == b.missed + 1
            if a.screen == b.screen == 0 and a.shot1 == -1 and a.ink > 0 and a.reserves > 0:
                assert b.missed == 0, (a, b)
    for mode in (0, 1):
        offset = 3 * mode
        for sector in range(16):
            key = f"p{mode}Dock{sector}"
            d, s, c = saves[key][offset : offset + 3]
            count = layouts[6 * (16 * mode + sector) + 1]
            expected = 0xA800E000 | (sector << 16) | ((sector & 3) << 11) | ((1 << count) - 1)
            assert d == (expected if sector < 15 else 0xA80FD800) and s >> 17 == sector >> 2
            assert d ^ s ^ c == 0xFFFFFFFF and at(key).screen == 12
            if sector in (4, 9, 14, 15):
                reload = f"p{mode}Reload{sector}"
                assert saves[key] == saves[reload] and screen(key) == screen(reload)
        assert saves[f"new{mode}"][offset : offset + 2] == (0xA8100000, 0x150E)
        assert saves[f"shot{mode}"][offset : offset + 2] == (0xA8100000, 0x140E)
    deaths = [key for key in tags if "Rescue" in key]
    assert len(deaths) == 5
    for key in deaths:
        empty = at(key)
        assert not empty.oxygen and empty.screen == 11
        resumed = next(
            frames[v]
            for v in range(empty.video + 1, empty.video + 10)
            if v in frames and frames[v].screen == 0
        )
        assert (
            resumed.oxygen == 4
            and resumed.reserves == empty.reserves - 1
            and resumed.cargo == empty.cargo
        )
    for mode in (0, 1):
        indices = range(mode, 100, 2)
        for prefix in ("dive", "pause", "back"):
            keys = [prefix + str(i) for i in indices]
            assert len({screen(key) for key in keys}) == 1
            assert len({(at(key).free_tiles, at(key).free_blocks) for key in keys}) == 1
            assert all(saves[key] == saves["shot1"] and at(key).expert == mode for key in keys)
        cycles = []
        for i in indices:
            end = tags["back" + str(i)]
            start = tags["back" + str(i - 1)] if i else tags["title1"]
            cycles.append([frames[v] for v in range(start + 1, end + 1) if v in frames])
        misses = {sum(r.missed for r in cycle) for cycle in cycles}
        assert len(misses) == 1 and len({len(cycle) for cycle in cycles}) == 1
        loads = [max(r.cpu for r in cycle if r.screen == 0) for cycle in cycles]
        assert max(loads) - min(loads) <= 1
        print(
            "Campaign",
            mode,
            "50 returns, misses per cycle",
            misses,
            "load ticks",
            min(loads),
            max(loads),
        )
    assert screen("cold") == screen("dive99") and saves["cold"] == saves["shot1"]
    print(
        "Endurance",
        max(frames),
        "frames,",
        round(max(frames) * 280896 / 16777216, 2),
        "seconds,",
        "minimum free OBJ tiles / BG blocks",
        min(r.free_tiles for r in frames.values()),
        min(r.free_blocks for r in frames.values()),
    )


if __name__ == "__main__":
    routes()
    stress()
    endurance()
