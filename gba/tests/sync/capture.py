"""Read matched gameplay ticks and the original palette at GBA camera coordinates."""

import itertools
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from struct import unpack_from
from typing import NamedTuple
from zipfile import ZipFile

from PIL import Image
from scenarios import EXE_HASH, OUT, ROOT, request, stage

DOS_STRIDE = 1 + 29 * 34
GBA_STRIDE = 29 * 32


@lru_cache(maxsize=1)
def program():
    with ZipFile(ROOT.parent / "Operation-Neptune_DOS_EN.zip") as archive:
        (member,) = (m for m in archive.namelist() if Path(m).name.upper() == "ON.EXE")
        exe = archive.read(member)
    assert sha256(exe).hexdigest() == EXE_HASH
    return exe


class DOS(NamedTuple):
    ms: int
    tick: int
    sample: int
    sector: int
    room: int
    x: int
    y: int
    pose: int
    vx: int
    vy: int
    flow_x: int
    flow_y: int
    oxygen: int
    ink: int
    cargo: int
    contact: int
    grace: int
    shots: int
    x0: int
    y0: int
    dir0: int
    x1: int
    y1: int
    dir1: int
    phase: int
    mode0: int
    mode1: int
    flags: int

    @property
    def frame(self):
        return program()[0x27DC8 + 4 * self.pose + 2 * (1 - self.phase)]


class GBA(NamedTuple):
    video: int
    tick: int
    sample: int
    room: int
    x: int
    y: int
    pose: int
    vx: int
    vy: int
    oxygen: int
    ink: int
    cargo: int
    grace: int
    frame: int
    x0: int
    y0: int
    dir0: int
    mode0: int
    x1: int
    y1: int
    dir1: int
    mode1: int
    flags: int
    recorded: int

    @property
    def shots(self):
        return int(self.mode0 >= 0) + 2 * int(self.mode1 >= 0)


class Actor(NamedTuple):
    room: int
    x: int
    y: int
    frame: int
    flip: int
    hidden: int
    paused: int
    low: int
    high: int
    contact: int
    pc: int
    resume: int
    loops: tuple
    saved_pose: tuple
    interrupted: int


class Capture:
    def __init__(self, name, output=OUT, expected=None):
        self.path = output / name
        self.keys = (self.path / "keys.bin").read_bytes()
        if expected is None:
            expected = request(name)
        assert self.keys == expected == (self.path / "request.bin").read_bytes(), name
        self.origin = 12 * stage(name)[1]

        def rows(cls):
            lines = (self.path / (cls.__name__.lower() + ".log")).read_text().splitlines()
            records = [cls(*map(int, line.split())) for line in lines]
            assert [r.tick for r in records] == list(range(len(self.keys) + 1)), name
            assert all(a.sample < b.sample for a, b in itertools.pairwise(records)), name
            return records

        self.dos, self.gba = rows(DOS), rows(GBA)
        self.da = (self.path / "dos.actors").read_bytes()
        self.ga = (self.path / "gba.actors").read_bytes()
        assert len(self.da) == len(self.dos) * DOS_STRIDE
        assert len(self.ga) == len(self.gba) * GBA_STRIDE
        self.actor_count = self.da[0]
        assert 0 < self.actor_count <= 29
        assert all(count == self.actor_count for count in self.da[::DOS_STRIDE])

    def actor(self, t, i):
        # The two layouts store the same fields in different orders.
        # Calls and hit reactions each have their own return address.
        assert 0 <= i < self.actor_count
        d, g = t * DOS_STRIDE + 1 + i * 34, t * GBA_STRIDE + i * 32
        # A subroutine call at 0xd64d saves the absolute DS pointer.
        # The PC and reaction address already use offsets from DS:9c04.
        resume = unpack_from("<H", self.da, d + 20)[0]
        if resume:
            assert 0x9c04 <= resume < 0x9c04 + 3000, (i, t, resume)
            resume -= 0x9c04
        return (
            Actor(
                *unpack_from("<BhhBB", self.da, d + 2),
                self.da[d + 1],
                self.da[d],
                *self.da[d + 9 : d + 11],
                self.da[d + 15],
                unpack_from("<H", self.da, d + 16)[0],
                resume,
                unpack_from("<3H", self.da, d + 22),
                unpack_from("<hhBB", self.da, d + 28),
                unpack_from("<H", self.da, d + 18)[0],
            ),
            Actor(
                self.ga[g + 14],
                *unpack_from("<hh", self.ga, g),
                self.ga[g + 15],
                self.ga[g + 16],
                self.ga[g + 21],
                self.ga[g + 20],
                *self.ga[g + 17 : g + 20],
                *unpack_from("<HH", self.ga, g + 4),
                unpack_from("<3H", self.ga, g + 8),
                unpack_from("<hhBB", self.ga, g + 24),
                unpack_from("<H", self.ga, g + 22)[0],
            ),
        )

    def frames(self):
        palette = bytes((v << 2) | (v >> 4) for v in program()[0x26B6C : 0x26B6C + 768])
        with (self.path / "dos.vga").open("rb") as dos, (self.path / "gba.rgb").open("rb") as gba:
            for r in self.gba:
                left = 8 + min(64, max(0, r.x - 120))
                a = Image.frombytes("P", (320, 200), dos.read(64000))
                a.putpalette(palette)
                b = Image.frombytes("RGB", (240, 144), gba.read(240 * 144 * 4), "raw", "RGBX")
                yield a.crop((left, 16, left + 240, 160)).convert("RGB"), b
            assert not dos.read(1) and not gba.read(1)
