"""Check Start and A during the opening and endings on a release ROM."""

from hashlib import sha256
import subprocess

from PIL import Image

from audio_cues import mixer, read_mix
from presentation_check import scenario
from scenarios import ROOT, ROM

OUT = ROOT / "build/scene-controls"


def press(key, label):
    return f"2 {key} -\n24 0 {label}.rgb\n"


def run(scene, name, buttons, sounds):
    folder = OUT / name
    folder.mkdir(exist_ok=True)
    args, tape = scenario(scene, folder, False)
    # Stop just before the long idle period in the existing movie replay.
    tape = tape.rsplit("\n", 2)[0] + "\n" + buttons
    subprocess.run([OUT / "play", *args], cwd=folder, input=tape, text=True,
                   check=True, stdout=subprocess.DEVNULL)
    pictures = {}
    records = {}
    for row in (folder / "saves.txt").read_text().splitlines():
        path, *slots = row.split()
        img = Image.frombytes("RGB", (240, 160), (folder / path).read_bytes())
        img.save(folder / path.replace(".rgb", ".png"))
        pictures[path[:-4]] = img.tobytes()
        records[path[:-4]] = slots
    # Ignore mixer channel allocation and the exact playback cursor.
    trace = list(read_mix(folder, sounds))
    active = [sorted(s[0] for s in t[-1].values() if s[2]) for t in trace[-5:]]
    assert len(trace) > 5 and all(a == active[0] for a in active), (name, active)
    print(name, len(set(pictures.values())), "distinct screens, final mix", active[0], flush=True)
    assert active[0] == (["opening_0"] if scene == "intro" else []), name
    assert all(record == records["done"] for record in records.values()), name
    return (pictures["done"], records["done"], active[0]), pictures


def verify(sounds):
    def play(scene, name, buttons):
        return run(scene, name, buttons, sounds)

    replay_button, _ = play("intro", "radar-skip", "30 0 radar.rgb\n" + press(8, "done"))
    radar = "20 0 radar0.rgb\n" + "".join(press(1, f"radar{i}") for i in range(1, 6))
    # A on the last alert must open the ship sequence before the briefing.
    advance = radar + press(1, "shipStart")
    briefing = "".join(press(1, f"brief{i}") for i in range(6))
    result, pages = play("intro", "briefing", advance + briefing + press(1, "done"))
    assert result == replay_button and len(set(pages.values())) == 14
    result, _ = play("intro", "briefing-skip", advance + press(1, "first") + press(8, "done"))
    assert result == replay_button
    # Let the last alert expire on its own as well.
    result, ship = play("intro", "ship-skip", radar + "520 0 ship.rgb\n" + press(8, "done"))
    assert result == replay_button and ship["ship"] not in pages.values()
    result, jump = play("intro", "ship-advance", radar + "520 0 ship.rgb\n" +
                       press(1, "first") + press(8, "done"))
    assert result == replay_button and jump["first"] == pages["brief0"]
    for scene in ("v15", "e15"):
        closing = press(1, "second") + press(1, "third") + press(1, "done")
        follow = "1400 0 first.rgb\n" + closing if scene == "v15" else "3800 0 done.rgb\n"
        complete, normal = play(scene, scene + "-full", follow)
        assert len(set(normal.values())) == (4 if scene == "v15" else 1)
        movie = "330 0 movie.rgb\n"
        result, early = play(scene, scene + "-skip", movie + press(8, "done"))
        assert result == complete and early["movie"] not in normal.values()
        advance = press(1, "first") + press(8, "done") if scene == "v15" else press(1, "done")
        result, early = play(scene, scene + "-advance", movie + advance)
        assert result == complete
        if scene == "v15":
            assert early["first"] == normal["first"]
        else:
            # The crew walks on after the old cut. Early exits and the
            # closing hold both have to return to the same saved result.
            result, late = play(scene, "e15-late-skip", "1950 0 walking.rgb\n" + press(8, "done"))
            assert result == complete and late["walking"] != late["done"]
            result, held = play(scene, "e15-deck",
                                "3200 0 deck.rgb\n200 0 hold.rgb\n" + press(1, "done"))
            assert result == complete and held["deck"] == held["hold"] != held["done"]
            # The closing hold replaces the Skip caption with the recovery result.
            strip = 240 * 144 * 3
            assert late["walking"][:strip] != held["deck"][:strip]
            assert late["walking"][strip:] == early["movie"][strip:] != held["deck"][strip:]
    print("Played, advanced and skipped. Destination screens, campaign records and active audio agree.")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    print("ROM", sha256(ROM.read_bytes()).hexdigest(), flush=True)
    subprocess.run(["cc", "-DENABLE_DIRECTORIES", ROOT / "tests/playthrough.c", "-lmgba",
                    "-o", OUT / "play"], check=True)
    verify(mixer())
