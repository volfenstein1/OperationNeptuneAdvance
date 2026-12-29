"""Reboot mGBA after each observed SRAM store on the release ROM."""

import struct
import subprocess
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
ROM = ROOT / "OperationNeptuneAdvance.gba"
TESTS = ROOT / "tests"
SIZE = 240


def record(data, supplies):
    return struct.pack("<III", data, supplies, 0xFFFFFFFF ^ data ^ supplies)


def question_seed(image, slot):
    seed, check = struct.unpack_from("<HH", image, slot + 12)
    assert seed and seed ^ check == 0xFFFF
    assert image[slot+12:slot+16] == image[slot+60:slot+64]
    return seed


def cartridge(mode, primary, backup=None):
    image = bytearray([255] * SIZE)
    image[32:37] = bytes([mode, 3, mode, 0xA1, 0x7F])
    slot = mode * 16
    for offset in (16 - slot, 64 - slot):
        image[offset : offset + 12] = record(0xA8000001, 0x100B)
    image[slot : slot + 12] = primary
    if backup is not None:
        image[slot + 48 : slot + 60] = backup
    return image


def replay(tmp, image, steps):
    assert len(image) == SIZE
    tape = "".join(f"{frames} {key} {int(capture)}\n" for frames, key, capture in steps)
    subprocess.run(
        [tmp / "replay", ROM],
        cwd=tmp, input=image + tape.encode(), check=True, stdout=subprocess.DEVNULL,
    )
    output = (tmp / "screens").read_bytes()
    trace = list(struct.iter_unpack("BB", (tmp / "trace").read_bytes()))
    result = bytearray(image)
    for index, value in trace:
        result[index] = value
    assert result == output[-SIZE:]
    return output[:-SIZE], result, trace


def check(tmp):
    def boot(image, key=0, switch=False, skip_intro=False):
        steps = [(32, 0, False), (2, 8, False), (10, 0, not switch)]
        if switch:
            steps += [(2, 16, False), (10, 0, True)]
        steps += [(2, 8, False), (16, 0, not skip_intro)]
        if skip_intro:
            steps += [(2, 8, False), (16, 0, True)]
        if key:
            steps += [(2, key, False), (16, 0, False)]
        return replay(tmp, image, steps)

    def screen(image):
        return boot(image)[0]

    blank = bytes([255] * 12)
    states = []
    total = 0
    for mode in (0, 1):
        slot = 16 * mode
        mask = 0x1F if mode else 0x32E
        empty = record(0xA8002000 | mask, 0x1130F)
        rescued = record(0xA8002000 | mask, 0x1130E)
        dock = record(0xA8006000 | (511 if mode else 1023), 0x150E)
        complete = record(0xA80FD800, 0x6150E)
        fresh = record(0xA8000000, 0x150E)
        cases = [
            ("first dive", blank, blank, fresh, 8),
            ("first shot", fresh, fresh, record(0xA8000000, 0x140E), 1),
            ("rescue", empty, empty, rescued, 8),
            ("station", dock, blank, record(0xA8010800, 0x150E), 8),
            ("results", complete, complete, record(0xA8100000, 0x150E), 8),
        ]
        if not mode:
            legacy = struct.pack("<I", 0x4F4E6001) + bytes([255] * 8)
            cases.append(("legacy", legacy, blank, record(0xA8010800, 0x150E), 8))
        for name, old, backup, new, key in cases:
            initial = cartridge(mode, old, backup)
            before, final, stores = boot(initial, key)
            expected = cartridge(mode, new, new)
            seeded = name in ("first dive", "results")
            if seeded:
                question_seed(final, slot)
                for base in (slot, slot + 48):
                    expected[base+12:base+16] = final[slot+12:slot+16]
            assert final == expected, (mode, name, final.hex(), expected.hex())
            after = screen(expected)
            assert before != after
            assert stores.pop(0) == (32, mode)
            commit = 18 if seeded else 14
            assert len(stores) == 2*commit + (14 if old != backup else 0)
            partial = initial.copy()
            for cut in range(len(stores) + 1):
                if cut:
                    index, value = stores[cut - 1]
                    assert slot <= index < slot + 16 or slot + 48 <= index < slot + 64
                    partial[index] = value
                reference = after if cut >= len(stores) - commit else before
                if seeded and reference is after:
                    assert partial[slot:slot+16] == expected[slot:slot+16]
                assert screen(partial) == reference, (mode, name, cut)
                total += 1
            print(
                ("Expert" if mode else "Voyager"), name, len(stores) + 1, "boots passed"
            )

        for old in (empty, rescued, dock, complete):
            original = cartridge(mode, old, old)
            intact = screen(original)
            for damage in (1, 2, 3):
                broken = original.copy()
                if damage & 1:
                    broken[slot + 8] ^= 1
                if damage & 2:
                    broken[slot + 56] ^= 1
                reference = screen(cartridge(mode, blank)) if damage == 3 else intact
                assert screen(broken) == reference, (mode, old, damage)

        # A recovered save in either campaign suppresses the first-dive prompt.
        prompt = bytearray([255] * SIZE)
        prompt[32] = mode
        existing = prompt.copy()
        existing[64 - slot : 76 - slot] = record(0xA8000001, 0x100B)
        declined = prompt.copy()
        declined[35] = 0xA0
        skipped = boot(declined, skip_intro=True)[0]
        assert boot(prompt, skip_intro=True)[0] != skipped
        assert boot(existing, skip_intro=True)[0] == skipped
        states.append((empty, rescued))

    # Alternate real controller saves across resets, including a rescue
    # from a backup alone. Compare each reload with a clean primary.
    image = cartridge(0, blank, states[0][0])
    image[16:28] = image[64:76] = states[1][0]
    for turn in range(6):
        mode = turn % 2
        slot = mode * 16
        expected = image.copy()
        expected[32] = mode
        new = (
            states[mode][1]
            if turn < 2
            else record(
                0xA8002000 | (0x1F if mode else 0x32E), 0x1130E - (turn // 2) * 256
            )
        )
        expected[slot : slot + 12] = expected[slot + 48 : slot + 60] = new
        _, image, _ = boot(image, 8 if turn < 2 else 1, switch=turn > 0)
        assert image == expected, (turn, image.hex(), expected.hex())
        reference = image.copy()
        reference[slot + 48 : slot + 60] = blank
        assert screen(image) == screen(reference)
    print(
        total,
        "byte boundaries, 24 damaged images, both tip checks and 6 alternating saves passed.",
    )


def build(tmp):
    subprocess.run(
        ["cc", "-DENABLE_DIRECTORIES", TESTS / "sram/replay.c", "-lmgba", "-o", tmp / "replay"],
        check=True,
    )


def main():
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as folder:
        tmp = Path(folder)
        build(tmp)
        check(tmp)


if __name__ == "__main__":
    main()
