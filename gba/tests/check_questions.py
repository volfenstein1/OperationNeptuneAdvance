"""Play Dragon Reef on different new files and compare the actual mGBA frames."""

import tempfile
from pathlib import Path

from check_files import FRAME, MASK, install, run
from check_saves import ROOT, SIZE, build, question_seed, record, replay
from dos_controls import DATA, TESTS, answer_keys
from PIL import Image
from varied import mix, pick, seeded_route


def dive(tmp, image, seed, first_only=False, delay=0):
    # Match playthrough.c's 11 initialization frames, then open the same file.
    steps = [(31+delay, 0, False), (2, 8, False), (10, 0, False)]
    seen = 0
    for line in seeded_route(False, 0, seed).splitlines():
        frames, keys, *_ = line.split()
        steps.append((int(frames), sum(MASK[k] for k in keys), False))
        # Each question starts with six idle frames on the transmission
        # and two on A. Capture the first settled frame of the instrument.
        if steps[-3:] == [(6, 0, False), (2, 1, False), (4, 0, False)]:
            steps[-1] = (4, 0, True)
            seen += 1
            if first_only or seen == 3:
                break
    assert seen == (1 if first_only else 3)
    if first_only:
        # Calculator, reread, first mistake, retry. Travel times are positive.
        for key in "SBQATA":  # Q is the left shoulder button.
            steps.extend(((3, MASK[key], False), (12, 0, key in "BA")))
    pixels, result, _ = replay(tmp, image, steps)
    assert question_seed(result, 0) == seed
    return [pixels[i:i+FRAME] for i in range(0, len(pixels), FRAME)]


def assisted(tmp, image, seed):
    # Continue the same file with Assisted steering. Use the six actual
    # readings to compute the mean independently of the stored answer.
    image = image.copy()
    image[34] = 1
    row = (mix((seed << 16) + 2) >> 16) % 9
    readings = (DATA / "speeds.bin").read_bytes()[row*8:row*8+6]
    speed = sum(readings)//6
    steps = [(31, 0, False), (2, 8, False), (10, 0, False), (1, 8, False), (3, 0, False)]
    tape = (TESTS / "voyage.txt").read_text().split("# Sector 1.", 1)[1]
    for line in tape.splitlines()[1:]:
        if not line or line.startswith("#"):
            continue
        frames, keys, *tag = line.split()
        steps.append((int(frames), sum(MASK[k] for k in keys), False))
        if tag == ["message"]:
            break
    for key in answer_keys({"answer": str(speed), "panel": ""}):
        steps.extend(((3, MASK[key], False), (3, 0, False)))
    steps.extend(((4, 8, False), (8, 0, False)))
    _, saved, _ = replay(tmp, image, steps)
    assert saved[1] & 128 and question_seed(saved, 0) == seed
    print(f"Assisted steering accepted the mean of row {row} for seed {seed}.")


def check(tmp):
    blank = bytearray([255]*SIZE)
    blank[35] = 0xA0
    samples = {}
    for delay in range(1, 49):
        _, image, _ = run(tmp, blank, [(delay, "-"), "T", "A", "T"])
        seed = question_seed(image, 0)
        bank, _, _ = pick(seed, 0, 4)
        samples.setdefault(bank, (seed, image))
        if len(samples) == 2:
            break
    assert set(samples) == {76, 164}
    out = ROOT / "build/variety"
    out.mkdir(exist_ok=True)
    shots = []
    for bank, (seed, image) in samples.items():
        first, canister, ship = dive(tmp, image, seed)
        assert len({first, canister, ship}) == 3
        shots.append(ship)
        name = "coordinates" if bank == 76 else "search-area"
        Image.frombytes("RGB", (240, 160), ship, "raw", "RGBX").save(out / (name+".png"))
        # A damaged primary must resume with its mirror's question.
        damaged = image.copy()
        damaged[8] ^= 1
        initial, calc, message, retry = dive(tmp, damaged, seed, True, 73)
        assert first == initial == calc == message
        assert retry[19*240*4:98*240*4] == first[19*240*4:98*240*4]
        # Simulate a saved rescue with both copies of the same seed. Leave
        # the empty screen via Start and compare the next swim from the dock.
        empty = image.copy()
        install(empty, 0, 0, record(0xA8000000, 0x150A))
        _, rescued, _ = run(tmp, empty, "TAT")
        assert question_seed(rescued, 0) == seed and rescued[4] == 9
        assert first == dive(tmp, rescued, seed, True)[0]
        print(f"Seed {seed} reached {name}. Reload, calculator, reread, retry and rescue matched.")
        assisted(tmp, image, seed)
    assert shots[0] != shots[1]


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        temp = Path(folder)
        build(temp)
        check(temp)
