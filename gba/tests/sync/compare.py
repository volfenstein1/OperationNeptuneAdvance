"""Compare matched simulation steps and guard measured DOS behavior against regressions."""

import csv
import itertools
import json
from hashlib import sha256

from audio_sync import current_beats, effects, first_sound, score_lag
from capture import Capture
from PIL import ImageChops
from scenarios import OUT, ROM, RUNS, dos_code, stage

RGB5 = [i >> 3 for i in range(256)] * 3


def slots(row):
    return ((row.x0, row.y0, row.dir0, row.mode0), (row.x1, row.y1, row.dir1, row.mode1))


def changes(rows, field):
    return [b.tick for a, b in itertools.pairwise(rows) if getattr(a, field) != getattr(b, field)]


def check_finale(name, c, result):
    # Contact, disappearance, and the script flag read at 0xC9B4 can occur
    # on different ticks. Check the actual two games' flags, not just the art.
    d = c.dos
    voyager = name == "v15"
    contact, recovered = (108, 110) if voyager else (428, 429)
    assert result["rooms"] == list(range(1, 6 if voyager else 12))
    assert d[contact].contact == (14 if voyager else 18)
    for rows in (d, c.gba):
        assert [r.tick for r in rows if r.flags & 0x8000] == list(range(recovered, len(d)))
    result["target_contact_tick"] = contact
    result["recovery_flag_tick"] = recovered
    if voyager:
        assert changes(c.gba, "recorded") == [contact]  # SRAM progress starts at contact.
        assert result["room_changes"] == [20, 37, 66, 91, 129]
        assert d[-1].room == 3
        for system in (0, 1):
            source = [c.actor(t, 0)[system] for t in range(107, 111)]
            assert [s.hidden for s in source] == [0, 0, 1, 1]
            assert [bool(s.interrupted) for s in source] == [False, True, True, True]
        return

    assert result["room_changes"][-1] == 392 and d[401].contact == 17
    assert all(not key for key in c.keys[392:])  # Only the current moves the sub.
    assert (d[-1].x, d[-1].y, d[-1].ink) == (116, 98, 0)
    # A second pellet can hit on the very tick the shark resumes. Find
    # each cloud sequence independently, even when the return address stays set.
    hits = []
    for i in range(2, c.actor_count):
        states = [c.actor(t, i)[0] for t in range(len(d))]
        for t, actor in enumerate(states):
            if actor.frame != 32 or not actor.interrupted:
                continue
            start = t - 3
            sequence = states[start : start + 7]
            frame = sequence[0].frame
            assert 40 <= frame <= 44
            assert [s.frame for s in sequence] == [frame] * 3 + [32, 33, 34, 30]
            assert all(s.interrupted == actor.interrupted for s in sequence)
            assert 40 <= states[start + 7].frame <= 44
            hits.append((start, i))
    assert len({i for _, i in hits}) == 5
    ticks = sorted(t for t, _ in hits)
    assert ticks == [56, 74, 153, 195, 235, 243, 250, 257, 268, 275, 297]
    result["shark_hit_ticks"] = ticks
    result["shark_reaction_ticks"] = 7
    result["beam_contact_tick"] = 401


def compare(name, c, writer):
    exact = pixels = actors = positions = poses = 0
    worst = offscreen_reactions = 0
    for t, (d, g, (a, b)) in enumerate(zip(c.dos, c.gba, c.frames(), strict=True)):
        assert d.sector == dos_code(name)
        assert d.room + c.origin == g.room, (name, t, "room")
        assert (d.vx, d.vy, d.pose, d.frame, d.cargo) == (g.vx, g.vy, g.pose, g.frame, g.cargo), (
            name,
            t,
        )
        assert (d.x, d.y) == (g.x, g.y), (name, t, "center", d.x, d.y, g.x, g.y)
        exact += 1
        assert (d.oxygen, d.grace, d.ink) == (g.oxygen, g.grace, g.ink), (name, t, "supplies")
        assert d.flags == g.flags, (name, t, "patrol flags", d.flags, g.flags)
        assert d.shots == g.shots, (name, t, "slots")
        for index, (ds, gs) in enumerate(zip(slots(d), slots(g))):
            if d.shots & (1 << index):
                assert (ds[0] - 4, ds[1] - 12, *ds[2:]) == gs, (name, t, index, ds, gs)

        for i in range(c.actor_count):
            u, v = c.actor(t, i)
            assert u.room + c.origin == v.room, (name, t, i, "actor room")
            assert u[1:] == v[1:], (name, t, i, "patrol or reaction", u, v)
            if u.room != d.room:
                offscreen_reactions += bool(u.interrupted)
                continue
            actors += 1
            positions += u[1:3] == v[1:3]
            poses += u[1:6] == v[1:6]

        diff = ImageChops.difference(a.point(RGB5), b.point(RGB5))
        r, green, blue = diff.split()
        mismatch = 240 * 144 - ImageChops.lighter(r, ImageChops.lighter(green, blue)).histogram()[0]
        pixels += mismatch
        worst = max(worst, mismatch)
        # Check the whole camera crop, including overlapping effects, pickup
        # glints and animated foreground plants, at hardware color depth.
        assert mismatch == 0, (name, t, mismatch, diff.getbbox())
        writer.writerow(
            [
                name,
                t,
                0 if not t else c.keys[t - 1],
                round((d.sample - c.dos[0].sample) / 44.1, 2),
                round((g.sample - c.gba[0].sample) / 32.768, 2),
                d.room + 1,
                d.x,
                d.y,
                g.x,
                g.y,
                d.vx,
                d.vy,
                d.flow_x,
                d.flow_y,
                d.pose,
                d.frame,
                d.oxygen,
                g.oxygen,
                d.grace,
                g.grace,
                d.ink,
                g.ink,
                d.shots,
                *[v for slot in slots(g) for v in slot],
                d.cargo,
                d.contact,
                d.flags,
                g.flags,
                mismatch,
            ]
        )

    result = {
        "pairs": len(c.dos),
        "exact_xy": exact,
        "rooms": sorted({r.room + 1 for r in c.dos}),
        "room_changes": changes(c.dos, "room"),
        "cargo_ticks": changes(c.dos, "cargo"),
        "patrol_samples": len(c.dos) * c.actor_count,
        "offscreen_reactions": offscreen_reactions,
        "actor_samples": actors,
        "actor_xy": positions,
        "actor_xy_and_pose": poses,
        "mean_different_pixels": round(pixels / len(c.dos), 1),
        "max_different_pixels": worst,
    }
    d, g = c.dos, c.gba
    fired = changes(d, "ink")
    if fired:
        result["firing_poses"] = [d[t].pose for t in fired]
        result["ink_spent_ticks"] = fired
    if name == "v05":
        # The Snapper spans two hardware objects. Guard the turn, the
        # 80-pixel open mouth and the closing animation against script drift.
        for system in (0, 1):
            snapper = [c.actor(t, 3)[system] for t in range(85, 90)]
            assert [s.frame for s in snapper] == [37, 38, 39, 38, 37]
            assert [s.flip for s in snapper] == [1, 0, 0, 0, 0]
            assert all(not s.hidden for s in snapper)
        result["snapper_open_tick"] = 87
    if name == "e03":
        assert changes(d, "oxygen") == [96]
        assert c.actor(96, 2)[0].interrupted and c.actor(100, 2)[0].frame == 39
        result["snapper_contact_tick"] = 96
    if name in ("v15", "e15"):
        check_finale(name, c, result)
    if name == "motion":
        assert d[0].y - d[28].y == 64 and d[54].x - d[28].x == 50
    if name == "edge":
        assert result["room_changes"] == [56, 81]
        for t in range(81, len(d)):
            a, b = c.actor(t, 1)
            assert a[1:6] == b[1:6], (name, t, "puffer after return")
    if name == "tide":
        assert result["room_changes"] == [43]
        assert {(r.flow_x, r.flow_y) for r in d} == {(0, 0), (0, 6), (6, 0)}
    if name in ("hit", "edge"):
        damage = [changes(rows, "oxygen") for rows in (d, g)]
        assert damage[0] == ([40, 70] if name == "hit" else [40, 95])
        assert damage[1] == damage[0]
        assert damage[1][1] == (damage[1][0] + 30 if name == "hit" else 95)
        for rows, losses in zip((d, g), damage):
            assert all(rows[t].grace == 30 for t in losses)
            if name == "hit":
                assert [r.grace for r in rows[losses[0] : losses[1]]] == list(range(30, 0, -1))
        result["oxygen_loss_ticks"] = damage
    if name == "fish":
        for t in range(19, 23):
            assert (d[t].x0 - 4, d[t].y0 - 12) == (g[t].x0, g[t].y0) == (94 + 12 * (t - 19), 49)
        intervals = []
        for k in (0, 1):
            active = [t for t in range(len(d)) if c.actor(t, 1)[k].interrupted]
            assert active == list(range(active[0], active[0] + 65))
            intervals.append([active[0], active[-1] + 1])
        assert intervals[0][0] == 24 and intervals[1] == intervals[0]
        result["stun_start_and_resume"] = intervals
    if name in ("burst", "dive"):
        t = 37 if name == "burst" else 10
        travel = [
            [d[t + 1].x0 - d[t].x0, d[t + 1].y0 - d[t].y0],
            [g[t + 1].x0 - g[t].x0, g[t + 1].y0 - g[t].y0],
        ]
        assert travel[0] == [12, -3 if name == "burst" else 3]
        assert travel[1] == travel[0]
        result["shot_step"] = travel
        if name == "burst":
            assert d[10].shots == 3 and d[62].dir0 == 3 and d[62].mode0 != 0
            assert g[7].ink == 20 and g[-1].ink == 15
    if name == "port":
        assert result["firing_poses"] == [5, 3, 1, 0]
        for t, dy in ((56, -3), (77, 3)):
            assert (d[t + 1].x0 - d[t].x0, d[t + 1].y0 - d[t].y0) == (-12, dy)
    if name == "salvo":
        assert fired == [19, 21]
        assert d[25].x0 == d[25].x1 and d[25].y0 == d[25].y1
        assert [d[t].shots for t in range(24, 28)] == [3, 3, 3, 2]
        assert all(not d[t].mode1 and c.actor(t, 1)[0].interrupted for t in range(24, 30))
    if name == "clean":
        for i, period in enumerate((19, 30)):
            states = [c.actor(t, i) for t in range(len(d))]
            assert all(a[0] == b[0] for a, b in zip(states[10:], states[10 + period :]))
            result[("clam", "puffer")[i] + "_matching_frames"] = sum(
                a.frame == b.frame for a, b in states
            )
        assert result["puffer_matching_frames"] == result["clam_matching_frames"] == len(d)
    return result


def main():
    sha = sha256(ROM.read_bytes()).hexdigest()
    assert sha == (OUT / "rom.sha256").read_text().strip(), "Record the current ROM first"
    results = {}
    with (OUT / "timeline.csv").open("w", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(
            [
                "run",
                "tick",
                "input",
                "dos_ms",
                "gba_ms",
                "room",
                "dos_x",
                "dos_y",
                "gba_x",
                "gba_y",
                "vx",
                "vy",
                "flow_x",
                "flow_y",
                "pose",
                "frame",
                "dos_o2",
                "gba_o2",
                "dos_grace",
                "gba_grace",
                "dos_ink",
                "gba_ink",
                "dos_shot_mask",
                *[f"slot{i}_{field}" for i in (0, 1) for field in ("x", "y", "direction", "mode")],
                "cargo_mask",
                "dos_contact",
                "dos_flags",
                "gba_flags",
                "different_pixels",
            ]
        )
        for name in RUNS:
            results[name] = compare(name, Capture(name), writer)
    assert {p for r in results.values() for p in r.get("firing_poses", [])} == set(range(9))
    stages = {stage(name) for name in results}
    assert stages == set(itertools.product(range(2), range(16)))
    rooms = {(stage(name), room) for name, run in results.items() for room in run["rooms"]}
    pairs = sum(r["pairs"] for r in results.values())
    coverage = {
        "runs": len(results),
        "stages": len(stages),
        "rooms": len(rooms),
        "crossings": sum(len(r["room_changes"]) for r in results.values()),
        "cargo_pickups": sum(len(r["cargo_ticks"]) for r in results.values()),
        "pairs": pairs,
        "pixel_pairs": 240 * 144 * pairs,
        "max_different_pixels": max(r["max_different_pixels"] for r in results.values()),
        "patrol_samples": sum(r["patrol_samples"] for r in results.values()),
        "in_room_samples": sum(r["actor_samples"] for r in results.values()),
        "offscreen_reactions": sum(r["offscreen_reactions"] for r in results.values()),
    }
    assert coverage["rooms"] >= 78 and coverage["cargo_pickups"] >= 23
    audio = {system: effects(system) for system in ("dos", "gba")}
    assert 390 <= audio["dos"]["travel_ms"] <= 440
    assert abs(audio["gba"]["travel_ms"] - audio["dos"]["travel_ms"]) < 20
    windows = score_lag()
    assert all(abs(w["dos_later_ms"]) <= 30 and w["zero_lag_similarity"] > 0.88 for w in windows)
    onset = {system: first_sound(system) for system in ("dos", "gba")}
    assert abs(onset["gba"] - onset["dos"]) < 20
    beats = {system: current_beats(system) for system in ("dos", "gba")}
    delays = [b - a for a, b in zip(beats["dos"], beats["gba"], strict=True)]
    assert max(map(abs, delays)) < 25 and max(delays) - min(delays) < 2
    report = {
        "rom": sha,
        "coverage": coverage,
        "runs": results,
        "effects": audio,
        "first_sound_ms": onset,
        "room_two_percussion_ms": beats,
        "music": windows,
    }
    (OUT / "results.json").write_text(json.dumps(report, indent=2) + "\n")
    print(f"{pairs} matching playfields in {len(rooms)} rooms across {len(results)} replays.")
    print(f"{coverage['patrol_samples']} matching patrol states. See {OUT / 'results.json'}")


if __name__ == "__main__":
    main()
