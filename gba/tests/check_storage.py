"""Check the cartridge's packed backgrounds and actual Maxmod PCM payloads."""

import struct
import subprocess
import sys
import wave
from hashlib import sha256
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests/sync"))
from audio_cues import ROM, mixer

# Before packing, read the 224-color palette and each 38x18 field from
# build 2e20bfa1 in ROM order. Hash each visible 8x8 tile after applying
# the two flip bits of its regular GBA screen entry. No padding is hashed.
REFERENCE = "16c6a670f71c2bfaca96e86a7650d67add71b8ce64e20a5ebeb8d135aa27a469"


def rooms(rom):
    symbols = {}
    for line in subprocess.check_output(["nm", ROM.with_suffix(".elf")], text=True).splitlines():
        if line.endswith((" room_art_bin", " room_art_bin_end")):
            address, _, name = line.split()
            symbols[name] = int(address, 16) - 0x08000000
    data = rom[symbols["room_art_bin"] : symbols["room_art_bin_end"]]
    assert data == (ROOT / "generated/data/room_art.bin").read_bytes()
    palette = data[376 * 16 : 376 * 16 + 448]
    digest = sha256()
    peak = 0
    for room in range(376):
        digest.update(palette)
        words, tiles, split, cells = struct.unpack_from("<4I", data, room * 16)
        assert words % 4 == tiles % 4 == cells % 4 == 0
        slots = [bytes(64)]
        for cell in struct.unpack_from("<684H", data, cells):
            if cell & 0x8000:
                assert not cell & 0x7000
                tile = slots[cell & 1023]
                if cell & 1024:
                    tile = b"".join(tile[j : j + 8][::-1] for j in range(0, 64, 8))
                if cell & 2048:
                    tile = b"".join(tile[j : j + 8] for j in range(56, -1, -8))
            else:
                if cell < split:
                    indices = struct.unpack_from("<16B", data, tiles + 16 * cell)
                else:
                    indices = struct.unpack_from("<16H", data, tiles + 32 * cell - 16 * split)
                tile = b"".join(data[words + 4 * w : words + 4 * w + 4] for w in indices)
                slots.append(tile)
            digest.update(tile)
        peak = max(peak, len(slots))
    assert peak <= 640 and digest.hexdigest() == REFERENCE, (peak, digest.hexdigest())
    print(f"376 rooms identical to 2e20bfa1, peak {peak} slots, {len(data):,} packed bytes.")


def soundbank(rom):
    takes = mixer()
    assert len(takes) == 152 + 186 + 48 + 3 + 7
    total = 0
    for address, name in takes.items():
        offset = address - 0x08000000
        with wave.open(str(ROOT / "generated/dos_audio" / (name + ".wav"))) as f:
            pcm = f.readframes(f.getnframes())
        assert struct.unpack_from("<I", rom, offset - 12)[0] == len(pcm), name
        assert rom[offset : offset + len(pcm)] == pcm, name
        total += len(pcm)
    print(f"{len(takes)} samples verified, {total:,} PCM bytes.")


if __name__ == "__main__":
    cart = ROM.read_bytes()
    assert len(cart) <= 32 * 1024 * 1024
    rooms(cart)
    soundbank(cart)
    print(f"{len(cart):,} ROM bytes, {2**25 - len(cart):,} free. SHA-256 {sha256(cart).hexdigest()}")
