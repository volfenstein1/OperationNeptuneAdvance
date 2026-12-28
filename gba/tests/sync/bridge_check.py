"""Vary a real crossing's timing and mute across the stored music boundary."""

import re
from hashlib import sha256

from audio_cues import mixer, read_mix
from audio_report import score
from record import build_player, run_gba
from scenarios import ROM, ROOT
from voyage import controls

OUT = ROOT / "build/bridge-check"


def check():
    digest = sha256(ROM.read_bytes()).hexdigest()
    OUT.mkdir(exist_ok=True)
    mapping = mixer()
    build_player(OUT)
    # Voyager Dragon Reef 2, enter room 3 from room 2. Pausing leaves
    # the score running. Vary the entry point without changing the route.
    name = "v01"
    folder = OUT / name
    folder.mkdir(exist_ok=True)
    keys = controls(name)[0][:166]
    for file in ("request.bin", "keys.bin"):
        (folder / file).write_bytes(keys)
    header = (ROOT / "generated/sound_items.h").read_text()
    starts = list(map(int, re.search(r"bridge_start\[\] = \{([^}]+)\}", header)[1].split(",")))
    origin = starts[125]
    assert origin > 0
    for delay, use_clip, wrapped in ((40, False, False), (220, True, False), (290, True, True)):
        # Pause again on arrival. Turn music off for 160 frames in
        # Settings, then restore it and check the active mixer address.
        script = f"""100 2 8 -
100 {delay} 0 -
100 1 8 -
165 3 8 -
165 12 0 -
165 3 128 -
165 9 0 -
165 3 128 -
165 9 0 -
165 3 16 -
165 160 0 -
165 3 32 -
165 15 0 -
165 3 2 -
165 15 0 -
165 2 8 -
"""
        run_gba(name, OUT, keys, script)
        rows = [
            (phase * 752483 >> 28, mute, score(active))
            for _, _, room, phase, mute, active in read_mix(folder, mapping)
            if room == 14
        ]
        first, _, initial = rows[0]
        assert (first >= origin) == use_clip
        expected = "bridge_125" if use_clip else "mix_13"
        assert initial == [(expected, first - (origin if use_clip else 0))]
        quiet = [i for i, (_, mute, _) in enumerate(rows) if mute]
        assert len(quiet) >= 160 and all(not rows[i][2] for i in quiet)
        resumed, mute, actual = rows[quiet[-1] + 1]
        assert not mute and (resumed < first) == wrapped
        if wrapped:
            assert actual == [("mix_13", resumed)]
        else:
            assert resumed >= origin
            assert actual == [(expected, resumed - (origin if use_clip else 0))]
        print(
            f"Pause {delay} frames, entered at {first} on {initial}, resumed at {resumed} on {actual}."
        )
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    print(digest)


if __name__ == "__main__":
    check()
