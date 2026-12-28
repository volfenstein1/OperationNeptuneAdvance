"""Read the local Windows CD's single MODE1/2352 ISO track."""
from pathlib import Path
import struct
import zipfile


class Disc:
    def __init__(self, archive):
        with zipfile.ZipFile(archive) as source:
            self.raw = source.read("OpNep3x/CD/OpNept.img")
        volume = self.sectors(16, 2048)
        if volume[:7] != b"\x01CD001\x01":
            raise ValueError("Expected the Operation Neptune MODE1 CD image")
        self.files = {}
        self.directory(volume[156:190], "")

    def sectors(self, first, size):
        return b"".join(self.raw[i*2352+16:i*2352+2064]
                        for i in range(first, first + (size+2047)//2048))[:size]

    def directory(self, record, prefix):
        data = self.sectors(*self.extent(record))
        pos = 0
        while pos < len(data):
            size = data[pos]
            if not size:
                pos = (pos//2048 + 1)*2048
                continue
            entry = data[pos:pos+size]
            pos += size
            name = entry[33:33+entry[32]]
            if name in (b"\x00", b"\x01"):
                continue
            path = prefix + name.decode("ascii").split(";")[0]
            if entry[25] & 2:
                self.directory(entry, path + "/")
            else:
                self.files[path] = self.extent(entry)

    @staticmethod
    def extent(record):
        return struct.unpack_from("<I", record, 2)[0], struct.unpack_from("<I", record, 10)[0]

    def read(self, name):
        return self.sectors(*self.files[name])


ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "Operation-Neptune_Win-3x_EN_Win3xO-release.zip"
