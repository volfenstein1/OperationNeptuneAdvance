"""Pack native scrolling rooms into regional tile and four-pixel dictionaries."""

from collections import Counter
from struct import pack, pack_into, unpack

from inspect_dos import require

ROOMS = 376
COLORS = 224


def compile_rooms(images, palette):
    # Each entry points to the region's words, tiles, and this room's map.
    # Group the same three adjacent sectors from both campaigns. Their
    # scenery is related and both dictionaries fit in 16-bit indices.
    result = bytearray(ROOMS * 16)
    result.extend(pack("<224H", *(r >> 3 | (g >> 3) << 5 | (b >> 3) << 10
                                   for r, g, b in zip(*[iter(palette[:COLORS*3])] * 3))))
    require(len(images) == ROOMS, "missing room art")
    for zone in range(6):
        tiles = {}
        maps = {}
        for number, raw in enumerate(images):
            local = number if number < 185 else number - 185
            if local // 36 != zone:
                continue
            require(len(raw) == 304 * 144, "incorrect room size")
            slots = {}
            cells = []
            slot = 0
            for y in range(0, 144, 8):
                for x in range(0, 304, 8):
                    tile = b"".join(raw[i:i+8] for i in range(y*304+x, (y+8)*304+x, 304))
                    if tile in slots:
                        cells.append(0x8000 | slots[tile])
                    else:
                        slot += 1  # slot zero fills offscreen cells
                        flip = b"".join(tile[i:i+8][::-1] for i in range(0, 64, 8))
                        for bits, pattern in enumerate((tile, flip, flip[::-1], tile[::-1])):
                            slots.setdefault(pattern, slot | (bits << 10))
                        cells.append(tiles.setdefault(unpack("<16I", tile), len(tiles)))
            require(slot <= 639, f"room {number+1} exceeds tile budget")
            maps[number] = cells

        words = Counter(w for tile in tiles for w in tile)
        require(len(tiles) < 32768 and len(words) <= 65536, "room dictionary overflow")
        indices = {w: i for i, (w, _) in enumerate(words.most_common())}
        colors = len(result)
        result.extend(pack(f"<{len(indices)}I", *indices))
        # Store tiles using only the most common words with byte indices.
        # All other tiles use halfwords. Both groups support direct lookup.
        small, large, remap = bytearray(), bytearray(), []
        for tile in tiles:
            row = [indices[w] for w in tile]
            if max(row) <= 255:
                remap.append(len(small) // 16)
                small.extend(row)
            else:
                remap.append(0x8000 + len(large) // 32)
                large.extend(pack("<16H", *row))
        start = len(result)
        split = len(small) // 16
        result.extend(small)
        result.extend(large)
        for number, cells in maps.items():
            pack_into("<4I", result, number * 16, colors, start, split, len(result))
            entries = [cell if cell & 0x8000 else (remap[cell] if remap[cell] < 0x8000
                       else remap[cell] - 0x8000 + split) for cell in cells]
            result.extend(pack("<684H", *entries))
    print(f"{ROOMS} room backgrounds in {len(result):,} bytes")
    return result
