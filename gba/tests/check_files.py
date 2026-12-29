"""Exercise the release ROM's file manager with controller input and disposable SRAM."""

import tempfile
from hashlib import sha256
from pathlib import Path

from check_saves import ROM, ROOT, SIZE, build, question_seed, record, replay
from PIL import Image

OUT = ROOT / "build/files"
MASK = dict(zip("ABSTRLUD-", (1, 2, 4, 8, 16, 32, 64, 128, 0), strict=True))
MASK.update(Q=512, W=256)  # GBA L and R shoulders.
FRAME = 240 * 160 * 4
FRESH = record(0xA8000000, 0x150E)


def run(tmp, initial, buttons, label=None):
    # Use named holds for timed cinematic checks and short taps everywhere else.
    steps = [(32, 0, True)]
    for press in buttons:
        if isinstance(press, tuple):
            frames, key = press
            steps.append((frames, MASK[key], True))
        else:
            steps += [(2, MASK[press], False), (14, 0, True)]
    pixels, result, writes = replay(tmp, initial, steps)
    assert len(pixels) == (len(buttons) + 1) * FRAME
    frames = [pixels[i:i + FRAME] for i in range(0, len(pixels), FRAME)]
    if label:
        for i, raw in enumerate(frames):
            Image.frombytes("RGB", (240, 160), raw, "raw", "RGBX").save(OUT / f"{label}-{i}.png")
    return frames, result, writes


def install(image, mode, file, data):
    offset = 80 * file + 16 * mode
    for copy in (offset, offset + 48):
        image[copy:copy + len(data)] = data


def new_file(image, actual, mode, file, data=FRESH):
    offset = 80 * file + 16 * mode
    seed = question_seed(actual, offset)
    install(image, mode, file, data + actual[offset+12:offset+16])
    return seed


def check_title(raw):
    # The bottom of the ocean is dark blue. Check the gold wordmark and
    # single-height white prompt independently of the campaign and saves.
    title = Image.frombytes("RGB", (240, 160), raw, "raw", "RGBX")
    red, green, blue = title.split()
    bright = red.point(lambda v: 255 if v >= 248 else 0)
    assert bright.crop((0, 136, 240, 160)).getbbox() == (83, 6, 157, 13)
    assert all(channel.crop((0, 142, 240, 149)).getextrema()[1] >= 248
               for channel in (green, blue))
    assert bright.crop((0, 110, 240, 136)).getbbox() == (95, 0, 224, 16)


def opening(tmp):
    blank = bytearray([255] * SIZE)
    # No button during any alert or the animation. Advance the six pages.
    holds = [(2800, "-"), (2200, "-")] + list("AAAAAA")
    manual, unchanged, writes = run(tmp, blank, ["T", "U", "A", *holds], "replay")
    check_title(manual[0])
    assert unchanged == blank and not writes and manual[2] == manual[-1]
    auto, pending, writes = run(tmp, blank, ["T", "A", *holds], "new")
    assert auto[2:-2] == manual[3:-2] and len(set(auto[2:-1])) == 8
    assert auto[-2][:120*240*4] == manual[-2][:120*240*4]
    assert auto[-1] != manual[-1] and writes == [(32, 0)]
    # One held Start opens only Files. A second held Start reaches the
    # radar. A third press skips the opening to the first-dive question.
    skip, image, _ = run(tmp, blank, [(38, "T"), (2, "-"), (20, "T"), (2, "-"),
                                     "T", "R", "A"], "skip")
    assert skip[1] == skip[2] == auto[1] != auto[0]
    assert skip[3] == skip[4] == auto[2] and skip[5] == auto[-1]
    pending[35:37] = bytes((0xA0, 0))
    new_file(pending, image, 0, 0)
    assert image == pending
    # A on the last alert must enter the ship animation even when held.
    fast, _, _ = run(tmp, blank, list("TAAAAAA") + [(78, "A"), (2, "-"), "A", "T"], "advance")
    assert fast[-3] != auto[4] and fast[-2] == auto[4] and fast[-1] == auto[-1]
    print("New game and menu replay matched through the automatic opening. Destinations, held buttons and tips passed.")


def all_files(tmp):
    image = bytearray([255] * SIZE)
    image[33:37] = bytes((3, 0, 0xA0, 0x45))
    seeds = {}
    for file in range(3):
        for mode in range(2):
            # Select the next empty file in each campaign. Fire once to
            # check that subsequent gameplay writes go to the same file.
            pick = "T" + ("R" if mode != int(image[32] == 1) else "") + ("D" if file else "")
            frames, actual, writes = run(tmp, image, pick + "AT-A")
            if file == mode == 0:
                first_radar = frames[-4]
            assert frames[-4] == first_radar, (mode, file)
            image[32] = mode
            if file:
                image[37 + mode] = [None, 0x5A, 0x96][file]
            seeds[mode, file] = new_file(image, actual, mode, file, record(0xA8000000, 0x140E))
            assert image == actual, (mode, file, writes)
            # Cold boot, browse a different file and cancel. Resume the
            # original via A, then check Start returns to the same screen.
            launch, intact, _ = run(tmp, image, "TDBTA")
            quick, same, _ = run(tmp, image, "TT")
            assert launch[0] == launch[3] == quick[0]
            assert launch[1] == launch[4] == quick[1]
            assert launch[-1] == quick[-1] != first_radar
            assert intact == same == image
    assert len(set(seeds.values())) > 1
    print("Created, saved, power-cycled and resumed all six files with independent selections and seeds.")

    for mode in range(2):
        image[32] = mode
        for file in range(3):
            offset = 80 * file + 16 * mode
            pick = "T" + ["DD", "U", ""][file]  # last-used file is 3
            frames, intact, writes = run(tmp, image, pick + "SASRBSRB")
            assert not writes and intact == image
            assert frames[-8] != frames[-5] and frames[-7] == frames[-4] == frames[-1]
            # All other files and all shared settings must remain byte-identical.
            frames, erased, writes = run(tmp, image, pick + "SRAS")
            expected = image.copy()
            install(expected, mode, file, bytes(16))
            if file == 2:
                expected[37 + mode] = 0xA5
            assert erased == expected
            assert writes[:2] == [(offset+51, 0), (offset+3, 0)]
            assert frames[-2] == frames[-1]  # Select is inert on an empty file.
            fresh, restored, _ = run(tmp, erased, ("T" + ("DD" if file == 2 else pick[1:])) + "AT")
            assert fresh[-2] == first_radar
            new_file(expected, restored, mode, file)
            expected[37 + mode] = (0xA5, 0x5A, 0x96)[file]
            assert restored == expected, (mode, file)
    print("Cancel, B, confirmed erase, backup removal and reuse passed on each file.")


def legacy(tmp):
    old = bytearray([255] * SIZE)
    old[32:37] = bytes((0, 3, 0, 0xA1, 0x7F))
    # RC1 Voyager Room 7 with a bad primary, plus an Expert station.
    install(old, 0, 0, record(0xA800A3BF, 0x140E))
    old[8] ^= 1
    install(old, 1, 0, record(0xA8006000 | 511, 0x150E))
    original, unchanged, writes = run(tmp, old, "TRLB", "legacy")
    assert not writes and old == unchanged and original[0] == original[-1]
    fixed = old.copy()
    fixed[:12] = fixed[48:60]
    for key in ("TA", "TRA"):
        recovered, actual, _ = run(tmp, old, key)
        clean, _, _ = run(tmp, fixed, key)
        assert recovered == clean and actual[32] == int(key == "TRA")
        actual[32] = 0
        assert actual == old

    # Keep the first file intact while starting another. Capture long labels,
    # a completed mission and the fallback after erasing the active file.
    install(old, 0, 2, record(0xA8067000 | 127, 0x2150E))
    install(old, 1, 2, record(0xA80FD800, 0x6150E))
    # Browsing, Settings, Intro and backtracking are all read-only.
    # Up from File 1 and Down from File 3 reach the same pair of buttons.
    # Each returns to the highlighted button. B abandons an unplayed campaign.
    menu, intact, writes = run(tmp, old, "TURABLATDRBTA", "navigation")
    assert intact == old and writes == [(32, 0)]
    assert menu[0] == menu[11] and menu[1] == menu[9] == menu[12] != menu[10]
    assert menu[2] == menu[6] == menu[8] and menu[3] == menu[5]
    assert len(set(menu[:5] + [menu[7], menu[10]])) == 7
    wrap, intact, writes = run(tmp, old, "TDDDSU")
    assert not writes and intact == old and wrap[4] == wrap[5] == menu[2]
    assert wrap[6] == wrap[3]
    held, intact, writes = run(tmp, old, [(40, "A"), (8, "-"), "S", "Q", "W", "B", "B"])
    assert intact == old and not writes
    assert held[1] == held[2] == held[6] == menu[1]
    assert held[3] == held[4] == held[5] != held[6] and held[7] == held[0]
    shots, image, _ = run(tmp, old, "TDAT", "launch")
    assert shots[-1] != shots[-2]
    before = old.copy()
    new_file(before, image, 0, 1)
    before[37] = 0x5A
    assert image == before
    # Change from a live dive to a saved station and back via Files. A
    # reboot must take the exact same path as the explicit file choice.
    station, switched, _ = run(tmp, image, "TDT")
    expected = image.copy()
    expected[37] = 0x96
    assert switched == expected
    quick, unchanged, _ = run(tmp, switched, "TA")
    assert unchanged == switched and quick[-1] == station[-1] != shots[-1]
    dive, back, _ = run(tmp, switched, "TUA")
    assert back == image and dive[-1] == shots[-1]
    frames, erased, _ = run(tmp, image, "TSRABTR", "erase")
    assert frames[5] == original[0] and frames[6] == shots[1]
    install(before, 0, 1, bytes(16))
    before[37] = 0xA5
    assert erased == before
    # No tip preference, only an unselected backup in Expert File 3.
    partial = bytearray([255] * SIZE)
    partial[224:236] = FRESH
    _, started, _ = run(tmp, partial, "TAT")
    assert started[35] == 0xA0 and started[:12] == FRESH and started[224:236] == FRESH
    # Erasing the only Expert file leaves the Voyager save and tip choice
    # alone. Return to the empty first file, even across a power cycle.
    started[32] = 1
    started[38] = 0x96
    frames, empty, _ = run(tmp, started, "TSRABT")
    install(started, 1, 2, bytes(16))
    started[38] = 0xA5
    assert empty == started
    reboot, _, _ = run(tmp, empty, "TA")
    assert reboot[1] == frames[-1] and reboot[-1] == shots[-2]
    print("RC1 checkpoints, mirror recovery, a separate new game, fallback and shared preferences passed.")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    digest = sha256(ROM.read_bytes()).hexdigest()
    print(digest)
    with tempfile.TemporaryDirectory(dir=OUT) as work:
        tmp = Path(work)
        build(tmp)
        opening(tmp)
        legacy(tmp)
        all_files(tmp)
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    (OUT / "rom.sha256").write_text(digest + "\n")
