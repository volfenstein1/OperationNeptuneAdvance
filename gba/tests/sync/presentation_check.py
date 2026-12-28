"""Measure the title sequence and endings using real frames from mGBA and DOSBox."""

import struct
import subprocess
import sys
from hashlib import sha256

from import_scenes import DEST, frame
from PIL import Image
from scenarios import ROM, ROOT

sys.path.insert(0, str(ROOT / "tests"))
from dos_controls import route


def scenario(name, folder, film=True):
    args = [ROM]
    script = "20 0 -\n2 8 -\n10 0 -\n"
    if name == "intro":
        script += "2 64 -\n10 0 -\n2 1 -\n" + ("5030 -2 gba.rgbx\n" if film else "5030 0 -\n")
    else:
        expert = int(name == "e15")
        count = (ROOT / "generated/data/sectors.bin").read_bytes()[
            6 * (16 * expert + 14) + 1
        ]
        bits = 0xA80E7000 | ((1 << count) - 1)
        supplies = 0x6150E
        save = bytearray([255] * 32)
        struct.pack_into(
            "<III", save, 16 * expert, bits, supplies, ~(bits ^ supplies) & 0xFFFFFFFF
        )
        (folder / "test.sav").write_bytes(save)
        args.append("test.sav")
        if expert:
            script += "3 16 -\n10 0 -\n"
        script += "2 8 -\n26 0 -\n"
        masks = dict(zip("ABSTRLUD-", (1, 2, 4, 8, 16, 32, 64, 128, 0)))
        for line in route(expert, 15).splitlines()[:-5]:
            duration, buttons, *_ = line.split()
            script += f"{duration} {sum(masks[b] for b in buttons)} -\n"
        # Allow for the approach to the surface before the 3,440-frame
        # recovery sequence and capture the return to the results screen.
        hold = 3800 if expert else 1400
        if film:
            script = script.rsplit("\n", 2)[0] + "\n"
            script += f"{duration} {-2 - sum(masks[b] for b in buttons)} gba.rgbx\n{hold} -3 gba.rgbx\n"
        else:
            script += f"{hold} 0 -\n"
    return args, script


def play(name):
    folder = DEST / name
    args, script = scenario(name, folder)
    subprocess.run(
        [DEST / "play", *args], input=script, text=True, cwd=folder, check=True, stdout=subprocess.DEVNULL
    )


def key(im):
    return sha256(
        im.convert("RGB").tobytes().translate(bytes(i >> 3 for i in range(256)))
    ).digest()


def measure(name, start, end):
    folder = DEST / name
    reference = []
    for i in range(start, end):
        im = frame(folder / "scene.vga", i)
        if name == "intro":
            # The bottom ocean band replaces a keyboard instruction on GBA.
            im = im.resize((240, 144), Image.Resampling.NEAREST).crop((0, 0, 240, 117))
        else:
            im = im.crop((40, 16, 280, 160))
        reference.append(key(im))
    actual = []
    with (folder / "gba.rgbx").open("rb") as f:
        while raw := f.read(240 * 160 * 4):
            im = Image.frombytes("RGB", (240, 160), raw, "raw", "RGBX")
            actual.append(key(im.crop((0, 0, 240, 117 if name == "intro" else 144))))
    # Count every held frame. Use the first transition to locate playback
    # independently of the time required to load the cartridge.
    expected = []
    for j, k in enumerate(reference):
        expected.extend([k] * (((j + 1) * 597275) // 250000 - (j * 597275) // 250000))
    offsets = range(len(actual) - len(expected) + 1)
    best = min(
        offsets,
        key=lambda offset: sum(
            a != b for a, b in zip(actual[offset::10], expected[::10])
        ),
    )
    bad = [j for j, k in enumerate(expected) if actual[best + j] != k]
    # The first display transfer may take one blank VBlank before
    # tile RAM is visible. Account for it only if it really is black.
    blank = key(Image.new("RGB", (240, 117 if name == "intro" else 144)))
    transfer = int(
        bad[:1] == [0] and actual[best] == blank and actual[best + 1] == expected[0]
    )
    if transfer:
        bad.pop(0)
    print(
        name,
        "blank transfer",
        transfer,
        "offset",
        best,
        "frames",
        len(expected),
        "differences",
        len(bad),
        bad[:8],
        flush=True,
    )
    with (folder / "gba.rgbx").open("rb") as f:
        samples = [
            1,
            len(expected) // 3,
            len(expected) // 2,
            len(expected) * 4 // 5,
            len(expected) - 10,
        ]
        if name == "e15":
            # Keep the early ascent and crane in the comparison gallery
            # alongside the crew and the closing hold.
            samples.extend([561, 1112])
        for i in samples:
            f.seek((best + i) * 240 * 160 * 4)
            Image.frombytes(
                "RGB", (240, 160), f.read(240 * 160 * 4), "raw", "RGBX"
            ).save(folder / f"frame{i}.png")
    return len(bad)


if __name__ == "__main__":
    import sys

    print("ROM", sha256(ROM.read_bytes()).hexdigest(), flush=True)
    subprocess.run(
        [
            "cc",
            "-DENABLE_DIRECTORIES",
            ROOT / "tests/playthrough.c",
            "-lmgba",
            "-o",
            DEST / "play",
        ],
        check=True,
    )
    errors = 0
    for name, start, end in [
        ("v15", 23, 283),
        ("e15", 140, 1580),
        ("intro", 1107, 2050),
    ]:
        if "--report-only" not in sys.argv:
            play(name)
        errors += measure(name, start, end)
    assert not errors, errors
