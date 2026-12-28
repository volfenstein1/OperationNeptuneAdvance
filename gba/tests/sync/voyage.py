"""Long replays use the same cartridge, ELF layout and camera crop as the short tests."""

import sys

from scenarios import HERE, KEYS, ROOT, stage

sys.path.insert(0, str(HERE.parent))
from dos_controls import answer_keys, lock_slot, lock_wait, moves_for, packed_answer, questions

OUT = ROOT / "build" / "voyage"


def controls(name, include_station=True):
    expert, sector = stage(name)
    moves = moves_for(expert, sector)
    if name == "rescue":
        # Swim away from the normal route after the first half is clear.
        # Losing oxygen, resetting the cartridge and using one reserve test the
        # checkpoint through the same menus a player uses.
        moves = (
            moves[:403]
            + "u" * 15
            + "?"
            + "u" * 3
            + "s" * 12
            + "u" * 13
            + "i" * 26
            + "ee+"
            + "i" * 16
        )
    prompts = iter(questions(expert, sector))
    keys = bytearray()
    commands = []

    def add(frames, mask=0, tag="-"):
        commands.append(f"{len(keys)} {frames} {mask} {tag}\n")

    def press(mask):
        add(3, mask)
        add(3)

    for index, char in enumerate(moves):
        if char == "+":
            add(12, tag="empty")
            if name == "rescue":
                add(30, 1024)
                press(8)  # Open Files before resuming the rescue.
                add(1, 8)
                add(25, tag="reloaded")
            add(1, 8)
            add(2, tag="rescue")
        elif char in "!?":
            add(6, tag="transmission")
            add(2, 1)
            add(6, tag="canister" if char == "!" else "ship")
            row = next(prompts)
            assert int(row["tick"]) == len(keys) and (char == "!") == (row["signal"] == "1")
            for key in answer_keys(row):
                press({"B": 2, "R": 16, "L": 32, "U": 64, "D": 128}[key])
            add(3, tag="answer")
            add(4, 1)
            add(4, tag="log" if char == "!" else "recorded")
            # Close with B to leave A available for a shot on the next tick.
            add(1, 2 if moves[index + 1 : index + 2].isupper() else 1)
        else:
            keys.append(KEYS[char.lower()] + char.isupper())

    if name == "rescue":
        assert len(keys) == 490
    elif sector != 15 and include_station:
        add(6, tag="briefing")
        add(2, 1)
        add(6, tag="station")
        for number in range(2):
            wait = lock_wait(expert, sector, number)
            if wait > 600:
                add(600)
                wait -= 600
            add(wait, tag=f"lock{number + 1}")
            add(4, 1)
            add(6, tag="delivered" if number else "accepted")
            if not number:
                add(4, 1)
        add(1, 8)
        add(2, tag="departure")
    return bytes(keys), "".join(commands)


def check_events(name, folder, swimming, script):
    """Check the menu outcomes separately, since these screens have different layouts."""
    swim = swimming[-1]
    events = []
    fields = [
        "screen",
        "room",
        "dive",
        "oxygen",
        "reserves",
        "ink",
        "cargo",
        "passed",
        "docked",
        "stage",
        "dial",
        "mistakes",
        "answer",
        "question",
        "x",
        "y",
        "phase",
        "bank",
        "row",
        "timer",
        "passes",
        "place",
        "weights",
        "weight_cursor",
    ]
    labels = {
        "transmission": 15,
        "briefing": 15,
        "ship": 3,
        "canister": 3,
        "answer": 3,
        "recorded": 5,
        "log": 6,
        "empty": 11,
        "reloaded": 11,
        "rescue": 0,
        "station": 8,
        "lock1": 8,
        "accepted": 9,
        "lock2": 8,
        "delivered": 12,
        "departure": 0,
    }
    for line in (folder / "gba.events").read_text().splitlines():
        tick, tag, video, sample, *row = line.split()
        state = dict(zip(fields, map(int, row), strict=True))
        assert state["screen"] == labels[tag] and not state["mistakes"], (name, line)
        events.append(dict(tick=int(tick), tag=tag, video=int(video), sample=int(sample), **state))
    requested = [line.split() for line in script.splitlines() if not line.endswith(" -")]
    assert [(int(t), tag) for t, _, _, tag in requested] == [(e["tick"], e["tag"]) for e in events]
    assert (folder / "gba.menus").stat().st_size == len(events) * 240 * 160 * 4

    dialog = (HERE / "dialogs" / f"{name}.txt").read_text()
    assert (folder / "dos.inputs").read_text() == dialog, (name, "stale DOS script")
    dos = [line.split() for line in (folder / "dos.events").read_text().splitlines()]
    assert (folder / "dos.menus").stat().st_size == len(dos) * 320 * 200
    assert [
        (t, tag, swimming[int(t)].ms + int(delay), keys)
        for t, delay, keys, tag in map(str.split, dialog.splitlines())
    ] == [(t, tag, int(ms), keys) for t, tag, ms, _, keys in dos], (name, "DOS dialog input")
    pauses = {int(row[0]) for row in dos}
    for i, e in enumerate(events):
        t = e["tick"]
        d = swimming[t]
        if e["tag"] in ("ship", "canister", "station"):
            page = events[i-1]
            assert page["tag"] == ("briefing" if e["tag"] == "station" else "transmission")
            assert all(page[k] == e[k] for k in ("tick", "oxygen", "ink", "cargo", "bank", "row", "phase"))
        if e["tag"] in ("ship", "canister"):
            assert t in pauses, (name, t, "no DOS dialog at the GBA prompt")
            got_code = bool(d.cargo & 1 and not swimming[t - 1].cargo & 1)
            assert got_code == (e["tag"] == "canister"), (name, t, "wrong prompt type")
            assert e["cargo"] == d.cargo
        if e["tag"] == "rescue":
            prev = events[i - 1]
            assert prev["oxygen"] == 0 and e["oxygen"] == 4
            assert prev["reserves"] == e["reserves"] + 1
            assert (e["cargo"], e["ink"]) == (prev["cargo"], prev["ink"])
            assert e["room"] % 12 == (6 if prev["passed"] else 0)
            assert (d.room, d.x, d.y, d.cargo, d.ink, d.oxygen) == (
                e["room"] % 12,
                e["x"],
                e["y"],
                e["cargo"],
                e["ink"],
                4,
            )
        if e["tag"] == "station":
            assert e["tick"] == swim.tick and e["cargo"] == swim.cargo and swim.room == 11
            assert e["cargo"] == (1 << cargo_count(name)) - 1
            assert 6 <= swim.pose <= 8 and swim.x >= 188 and 82 <= swim.y <= 114
        if e["tag"] == "delivered":
            assert e["docked"] and (e["oxygen"], e["ink"]) == (4, 21)
    expected = questions(*stage(name))
    if name == "rescue":
        expected = expected[:1]
    assert [(e["tick"], e["question"]) for e in events if e["tag"] == "answer"] == [
        (int(row["tick"]), int(row["signal"])) for row in expected
    ], (name, "question selection")
    answers = [e for e in events if e["tag"] == "answer"]
    source = ROOT / "build/stations" / ("v00" if name == "rescue" else name) / "lessons.log"
    if source.exists():
        draws = [line.split() for line in source.read_text().splitlines() if " lesson " in line]
        dos_choices = [(int(t), 40+4*(int(k)%256)+int(k)//256, int(r))
                       for t, _, _, k, r in draws if int(k)%256]
        if name == "rescue":
            dos_choices = dos_choices[:1]
        assert [(e["tick"], e["bank"], e["row"]) for e in answers] == dos_choices, name
    for event, row in zip(answers, expected, strict=True):
        assert event["answer"] == packed_answer(row["answer"]), (name, event, row)
        event["submitted"] = row["answer"]
    if name == "rescue":
        assert [e["tag"] for e in events[-3:]] == ["empty", "reloaded", "rescue"]
        for e in events[-3:]:
            assert (e["tick"], e["cargo"], e["ink"], e["passed"]) == (474, 0x32E, 19, 1)
        assert (events[-1]["room"], events[-1]["x"], events[-1]["y"]) == (6, 50, 30)
    if name != "rescue":
        mode, sector = stage(name)
        g = events[-1]
        assert g["tag"] == "departure" and g["dive"] == sector+1
        assert (g["room"], g["x"], g["y"], g["ink"], g["oxygen"], g["cargo"]) == (
            12*(sector+1), 64, 98, 21, 4, 0
        ), (name, g)
        assert [(e["stage"], e["dial"]) for e in events if e["tag"] in ("lock1", "lock2")] == [
            (i, lock_slot(mode, sector, i)) for i in range(2)
        ]
    if name == "v00":
        from capture import DOS

        assert [
            (e["tick"], e["question"], e["answer"]) for e in events if e["tag"] == "answer"
        ] == [(418, 30, 5), (506, 1, 9), (618, 4, 76)]
        assert [(e["stage"], e["dial"]) for e in events if e["tag"] in ("lock1", "lock2")] == [
            (0, 4),
            (1, 6),
        ]
        d = DOS(*map(int, (folder / "departure.log").read_text().split()))
        g = events[-1]
        assert d.tick == swim.tick + 1 and d.sector == 2 and g["dive"] == 1
        assert (d.room, d.x, d.y, d.oxygen, d.ink, d.cargo) == (0, 64, 98, 4, 21, 0)
        assert (g["room"] - 12, g["x"], g["y"], g["oxygen"], g["ink"], g["cargo"]) == (
            d.room,
            d.x,
            d.y,
            d.oxygen,
            d.ink,
            d.cargo,
        )
        assert (folder / "departure.vga").stat().st_size == 64000
    return events


def cargo_count(name):
    expert, sector = stage(name)
    return (ROOT / "generated/data/sectors.bin").read_bytes()[6 * (16 * expert + sector) + 1]


def compare_run(name, writer):
    from capture import Capture
    keys, script = controls(name)
    c = Capture(name, OUT, expected=keys)
    events = check_events(name, c.path, c.dos, script)
    result = compare_swimming(name, c, writer)
    if name != "rescue":
        assert result["rooms"] == list(range(1, 13)), (name, result["rooms"])
    result["events"] = events
    return result


def compare_swimming(name, c, writer):
    """Compare a full voyage or a recorded prefix, including midpoint sector flags."""
    from compare import RGB5, slots
    from PIL import ImageChops
    from scenarios import dos_code

    issues = []
    rooms, crossings, returns, pickups = set(), [], [], []
    for t, (d, g, (a, b)) in enumerate(zip(c.dos, c.gba, c.frames(), strict=True)):
        errors = []
        if (d.sector & ~1) != dos_code(name) or d.room + c.origin != g.room:
            errors.append("room")
        for key in (
            "x",
            "y",
            "vx",
            "vy",
            "pose",
            "frame",
            "cargo",
            "oxygen",
            "ink",
            "grace",
            "flags",
            "shots",
        ):
            if getattr(d, key) != getattr(g, key):
                errors.append(key)
        for i, (ds, gs) in enumerate(zip(slots(d), slots(g))):
            if d.shots & (1 << i) and (ds[0] - 4, ds[1] - 12, *ds[2:]) != gs:
                errors.append(f"shot{i}")
        for i in range(c.actor_count):
            u, v = c.actor(t, i)
            if u.room + c.origin != v.room or u[1:] != v[1:]:
                errors.append(f"actor{i}")
        room = d.room + 1
        if t and d.room != c.dos[t - 1].room:
            crossings.append(t)
            if room in rooms:
                returns.append(t)
        rooms.add(room)
        if t and d.cargo != c.dos[t - 1].cargo:
            pickups.append(t)
        diff = ImageChops.difference(a.point(RGB5), b.point(RGB5))
        red, green, blue = diff.split()
        pixels = 240 * 144 - ImageChops.lighter(red, ImageChops.lighter(green, blue)).histogram()[0]
        mask = c.keys[t - 1] if t else 0
        if pixels or errors:
            if not issues:
                for label, image in (("dos", a), ("gba", b)):
                    image.save(c.path / f"first-{t}-{label}.png")
            issues.append(
                {
                    "room": room,
                    "tick": t,
                    "input": mask,
                    "fields": errors,
                    "pixels": pixels,
                    "bounds": diff.getbbox(),
                }
            )
        writer.writerow(
            [
                name,
                t,
                mask,
                room,
                d.x,
                d.y,
                g.x,
                g.y,
                d.oxygen,
                g.oxygen,
                d.ink,
                g.ink,
                d.cargo,
                g.cargo,
                d.shots,
                g.shots,
                pixels,
                " ".join(errors),
            ]
        )
    return {
        "pairs": len(c.dos),
        "rooms": sorted(rooms),
        "crossings": crossings,
        "returns": returns,
        "pickups": pickups,
        "patrol_samples": c.actor_count * len(c.dos),
        "issues": issues,
    }


def main():
    import argparse
    import csv
    import json
    from concurrent.futures import ThreadPoolExecutor
    from hashlib import sha256

    from record import build_player, run_dos, run_gba
    from scenarios import OUT as SHORT
    from scenarios import ROM

    all_runs = [prefix + f"{i:02}" for prefix in "ve" for i in range(15)] + ["rescue"]
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "names", nargs="*", help="e.g. v00 rescue or e08, default all regular dives"
    )
    parser.add_argument("-j", type=int, default=2, help="number of simultaneous emulator pairs")
    parser.add_argument("--reuse-dos", action="store_true", help="reuse matching DOS captures")
    parser.add_argument("--report-only", action="store_true", help="verify existing recordings")
    args = parser.parse_args()
    names = args.names or all_runs
    if len(set(names)) != len(names) or not set(names) <= set(all_runs):
        parser.error("choose distinct runs from " + ", ".join(all_runs))
    OUT.mkdir(parents=True, exist_ok=True)
    digest = sha256(ROM.read_bytes()).hexdigest()
    if not args.report_only:
        build_player(OUT)

    def replay(name):
        keys, script = controls(name)
        folder = OUT / name
        folder.mkdir(exist_ok=True)
        stamp = folder / "rom.sha256"
        if args.report_only:
            assert stamp.read_text().strip() == digest, (name, "stale GBA run")
            assert (folder / "gba.inputs").read_text() == script
            return
        stamp.write_text("incomplete\n")
        dialog = (HERE / "dialogs" / f"{name}.txt").read_text()
        if not args.reuse_dos:
            run_dos(name, SHORT / "dosbox-probe", OUT, keys, dialog, name == "v00")
        assert (folder / "dos.inputs").read_text() == dialog
        run_gba(name, OUT, keys, script)
        assert sha256(ROM.read_bytes()).hexdigest() == digest
        stamp.write_text(digest + "\n")

    stem = "subset-" if args.names else ""
    path = OUT / (stem + "results.json")
    path.write_text(json.dumps({"status": "incomplete", "rom": digest}) + "\n")
    with ThreadPoolExecutor(max_workers=args.j) as pool:
        list(pool.map(replay, names))
    runs = {}
    with (OUT / (stem + "timeline.csv")).open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "run",
                "tick",
                "input",
                "room",
                "dos_x",
                "dos_y",
                "gba_x",
                "gba_y",
                "dos_oxygen",
                "gba_oxygen",
                "dos_ink",
                "gba_ink",
                "dos_cargo",
                "gba_cargo",
                "dos_shots",
                "gba_shots",
                "different_pixels",
                "fields",
            ]
        )
        for name in names:
            r = runs[name] = compare_run(name, writer)
            print(name, r["pairs"], "frames,", len(r["issues"]), "differences", flush=True)
    rooms = {(stage(n), room) for n, r in runs.items() for room in r["rooms"]}
    summary = {
        "rooms": len(rooms),
        "pairs": sum(r["pairs"] for r in runs.values()),
        "patrol_samples": sum(r["patrol_samples"] for r in runs.values()),
    }
    for field in ("crossings", "returns", "pickups", "issues"):
        summary[field] = sum(len(r[field]) for r in runs.values())
    summary["different_pixels"] = sum(i["pixels"] for r in runs.values() for i in r["issues"])
    summary["state_differences"] = sum(
        bool(i["fields"]) for r in runs.values() for i in r["issues"]
    )
    summary["regular_cargo"] = sum(len(r["pickups"]) for n, r in runs.items() if n != "rescue")
    for label in ("ship", "canister", "rescue", "delivered", "departure"):
        summary[label] = sum(e["tag"] == label for r in runs.values() for e in r["events"])
    if not args.names:
        assert len(rooms) == 360 and summary["canister"] == summary["delivered"] == 30
        assert summary["regular_cargo"] == 275 and summary["rescue"] == 6
        ref = SHORT / "results.json"
        if ref.exists():
            short = json.loads(ref.read_text())
            if short["rom"] == digest:
                rooms.update(
                    (stage(n), room) for n, r in short["runs"].items() for room in r["rooms"]
                )
                summary["including_short_suite"] = len(rooms)
                assert len(rooms) == 376
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    path.write_text(json.dumps({"rom": digest, "coverage": summary, "runs": runs}, indent=2) + "\n")
    print(summary)
    if summary["issues"]:
        raise SystemExit(f"See {path} for all differences and each run's first frame pair")


if __name__ == "__main__":
    main()
