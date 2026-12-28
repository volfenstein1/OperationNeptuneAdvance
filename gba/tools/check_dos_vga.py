"""Verify first-room VGA measurements against the local English DOS archive."""

import argparse
import csv
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from zipfile import ZipFile

from inspect_dos import DOS, blocks, load_dos, require

SAMPLES = Path(__file__).with_name("dos_vga_samples.csv")
PALETTE_SHA256 = "8fdc417497a56526c1f1263826d0d2a2481793c08c385da157fd24e40097ae3d"
LEFT, TOP, WIDTH, HEIGHT = 8, 16, 304, 144


def check_palette(path):
    with ZipFile(path) as archive:
        name, = [p for p in archive.namelist() if Path(p).name.upper() == "ON.EXE"]
        exe = archive.read(name)
    offset = 0x26B6C  # File offset for this release, including the MZ header.
    dac = exe[offset:offset + 768]
    require(len(dac) == 768 and max(dac) < 64, "unexpected VGA table")
    rgb = bytes((v << 2) | (v >> 4) for v in dac)
    require(sha256(rgb).hexdigest() == PALETTE_SHA256, "VGA palette differs from DOSBox")
    print("256 VGA palette entries match DOSBox")
    return rgb


def samples(record, mirror=False):
    """Yield only covered points. Local index 1 can represent opaque VGA black."""
    require(record[:2] == b"G\0", "expected a nested graphic")
    lookup = record[18:34]
    stride, height = record[34:36]
    require(len(record) == 36 + stride * height, "unexpected graphic size")
    for pos, packed in enumerate(record[36:]):
        y, col = divmod(pos, stride)
        for side, value in enumerate((packed >> 4, packed & 15)):
            if value:
                x = col * 2 + side
                yield (2 * stride - 1 - x if mirror else x), y, lookup[value]


def check_room(common, game):
    """Compare indexed playfield digests at observed positions, independent of timing."""
    dock, sub, item, enemies = (blocks(common[i], 2) for i in (32, 26, 31, 34))
    props = blocks(common[33], 2) + blocks(game[1], 2)
    tiles = blocks(game[0], 2)
    room = game[3][114:114 + 1280]
    field = bytearray(WIDTH * HEIGHT)

    def stamp(record, x, y, mirror=False):
        for dx, dy, index in samples(record, mirror):
            u, v = x + dx - LEFT, y + dy - TOP
            if 0 <= u < WIDTH and 0 <= v < HEIGHT:
                field[v * WIDTH + u] = index

    def scenery(offset):
        count = room[offset]
        offset += 1
        for _ in range(count):
            x, y, code = room[offset:offset + 3]
            stamp(props[code & 127], 2 * x, y, code & 128)
            offset += 3
        return offset

    # The standalone background has already lost the two-byte resource prefix.
    for y in range(TOP, TOP + HEIGHT, 72):
        for x in range(LEFT, LEFT + WIDTH, 76):
            stamp(b"G\0" + game[2], x, y)
    pos = scenery(38 * 18)
    for cell, tile in enumerate(room[:38 * 18]):
        if tile & 64 and tile & 63:
            stamp(tiles[tile & 63], LEFT + cell % 38 * 8, TOP + cell // 38 * 8)
    stamp(dock[0], 8, 72, True)
    stamp(dock[2], 42, 101, True)
    foreground = scenery(pos)
    base = field.copy()
    with SAMPLES.open(newline="") as source:
        observations = list(csv.DictReader(source))
    require(len(observations) == 14, "incomplete capture table")
    for row in observations:
        field[:] = base
        if int(row["item_frame"]) >= 0:
            stamp(item[int(row["item_frame"])], 112, 136)
        stamp(sub[int(row["sub_frame"])], int(row["sub_x"]), int(row["sub_y"]),
              int(row["mirror"]))
        stamp(enemies[int(row["fish_frame"])], 146, int(row["fish_y"]))
        stamp(enemies[int(row["clam_frame"])], 180, 111)
        scenery(foreground)
        require(sha256(field).hexdigest() == row["indices_sha256"],
                f"playfield mismatch in {row['capture']}")
    print(f"{len(observations)} complete {WIDTH}x{HEIGHT} indexed playfields match DOSBox")


def measure_idle(path, common, game):
    """Measure a continuous, unstunned first-room puffer patrol in a DOSBox AVI."""
    from reef_rooms import foe_track

    program = game[9]
    records = [program[1 + 34*i:35 + 34*i] for i in range(program[0])]
    fish, = [r for r in records if r[2] == 0 and r[9] == 9]
    poses, start = foe_track(program, fish)
    loop = poses[start:]
    low, = [p for p in loop if p[1] == max(q[1] for q in loop)]
    x, y, frame, flip, _ = low
    marks = [((y+dy)*320 + x+dx, c)
             for dx, dy, c in samples(blocks(common[34], 2)[frame], flip)]

    probe = subprocess.check_output([
        "ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
        "stream=width,height,pix_fmt,r_frame_rate", "-of", "json", str(path)])
    stream, = json.loads(probe)["streams"]
    require((stream["width"], stream["height"], stream["pix_fmt"]) == (320, 200, "pal8"),
            "expected a native, indexed DOSBox capture")
    fps = Fraction(stream["r_frame_rate"])
    cmd = ["ffmpeg", "-v", "error", "-i", str(path), "-an", "-fps_mode", "passthrough",
           "-pix_fmt", "pal8", "-f", "rawvideo", "-"]
    arrivals = []
    previous = False
    frame_size = 320 * 200 + 1024  # FFmpeg appends a palette to each pal8 frame.
    with subprocess.Popen(cmd, stdout=subprocess.PIPE) as video:
        number = 0
        while data := video.stdout.read(frame_size):
            require(len(data) == frame_size, "short video frame")
            match = all(data[k] == c for k, c in marks)
            if match and not previous:
                arrivals.append(number)
            previous = match
            number += 1
    require(video.returncode == 0, "video decode failed")
    require(len(arrivals) >= 3, "need three or more unobscured patrols")
    periods = [b-a for a, b in zip(arrivals, arrivals[1:])]
    require(max(periods) - min(periods) <= 2, "interrupted patrol or incomplete frame")
    rate = fps * len(loop) * len(periods) / sum(periods)
    print(f"{path.name}  bottom pose starts at frames {arrivals}")
    print(f"{len(loop)} poses per cycle, {float(rate):.3f} updates/s over {len(periods)} cycles")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dos", type=Path, default=DOS)
    parser.add_argument("--idle", type=Path, nargs="+", help="raw first-room DOSBox AVIs")
    args = parser.parse_args()
    check_palette(args.dos)
    common, game, _ = load_dos(args.dos)
    check_room(common, game)
    for path in args.idle or ():
        measure_idle(path, common, game)


if __name__ == "__main__":
    main()
