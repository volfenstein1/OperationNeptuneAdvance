"""Compile NEP002 question monitors into shared 4-bpp tiles and per-row changes."""

import lzma
import struct
from collections import Counter, defaultdict
from hashlib import sha256

from education import ROOT, program
from inspect_dos import DOS, load_dos, require
from PIL import Image
from question_banks import rows

from presentation import ART, instrument_image

ARCHIVE = ART / "instruments.xz"
SIZE = (160, 144)
CELLS = 20 * 18


def panel_keys(puzzles):
    for bank in range(44, 176):
        if not 152 <= bank < 160:  # Interactive ballast uses live switches.
            for row, _ in enumerate(rows(puzzles[bank])):
                yield bank, row


def fingerprint(puzzles):
    # Bind the native source to its renderer, resources and ordered records.
    h = sha256(program())
    for block in puzzles:
        h.update(struct.pack("<I", len(block)))
        h.update(block)
    return h.digest()


def decode_panels(puzzles, raw):
    require(
        raw[:32] == fingerprint(puzzles),
        "DOS artwork and question data differ, rerun import_panels.py",
    )
    palette = bytes((v << 2) | (v >> 4) for v in program()[0x26B6C:0x26E6C])
    results, pos = {}, 32
    # DOS shuffles food names separately from the fractional portions. The
    # port asks for canned, then canned + frozen. Match the first voyage's
    # label order on the half-pie records. The other pies already match.
    legend = (61, 98, 119, 127)
    original = Image.open(ART / "instrument_109_1.png").convert("RGB").crop(legend)
    colors = list(zip(*[iter(palette)] * 3))
    labels = Image.frombytes(
        "P",
        original.size,
        bytes(colors.index(rgb) for rgb in zip(*[iter(original.tobytes())] * 3)),
    )
    for bank, row in panel_keys(puzzles):
        end = pos + SIZE[0] * SIZE[1]
        im = Image.frombytes("P", SIZE, bytes(raw[pos:end]))
        pos = end
        im.putpalette(palette)
        if 109 <= bank <= 111 and list(rows(puzzles[bank]))[row][0] == 1:
            im.paste(labels, legend)
        results[bank, row] = im
    require(pos == len(raw), "unexpected monitor archive length")
    return results


def native_panels(puzzles, raw):
    results = decode_panels(puzzles, raw)
    checked = 0
    for (bank, row), im in results.items():
        reference = ART / f"instrument_{bank}_{row}.png"
        if reference.exists():
            require(
                im.convert("RGB").tobytes()
                == Image.open(reference).convert("RGB").tobytes(),
                f"DOS replay differs from extracted monitor {bank}/{row}",
            )
            checked += 1
    require(checked >= 88, "incomplete monitor collection")
    return results


def monitor_pixels(im):
    # The two-pixel bezel in presentation.split covers the last column.
    raw = bytearray(im.tobytes())
    raw[159::160] = bytes(144)
    return bytes(raw)


def mapping(im):
    # Same 15 colors available as for the original recorded GBA panels.
    q = instrument_image(im)
    indices, pixels = monitor_pixels(im), q.tobytes()
    table = bytearray(256)
    for i in sorted(set(indices)):
        table[i] = pixels[indices.index(i)]
    require(indices.translate(table) == pixels, "dithered monitor")
    colors = q.getpalette()
    return table, tuple(
        sum((colors[3 * i + j] >> 3) << (5 * j) for j in range(3)) for i in range(16)
    )


def indexed_panels(puzzles):
    source = native_panels(puzzles, lzma.decompress(ARCHIVE.read_bytes()))
    groups = defaultdict(dict)
    for key, im in source.items():
        groups[(key[0] - 40) // 4][key] = im

    for topic, images in groups.items():
        # Choose one palette per instrument. Reuse its VGA-to-GBA mapping
        # even when changing the area of a bar or the number of tick marks.
        # Keep each measured first-voyage image exactly as it was on GBA.
        reference = max(images.values(), key=lambda im: len(im.getcolors()))
        default = mapping(reference)
        for key, im in images.items():
            b, r = key
            if (ART / f"instrument_{b}_{r}.png").exists():
                table, palette = mapping(im)
            else:
                table, palette = default
            raw = monitor_pixels(im).translate(table)
            require(0 not in raw, f"unknown VGA monitor color in {key}")
            # A legacy palette may order identical colors differently. Give
            # each color its usual slot to share unchanged tiles.
            if table != default[0]:
                hits = Counter(zip(raw, monitor_pixels(im).translate(default[0])))
                order = {}
                for (i, j), _ in hits.most_common():
                    if i not in order and j and j not in order.values():
                        order[i] = j
                for i in sorted(set(raw) - order.keys()):
                    order[i] = next(j for j in range(1, 16) if j not in order.values())
                colors = [0] * 16
                for i, j in order.items():
                    colors[j] = palette[i]
                raw = raw.translate(bytes(order.get(i, 0) for i in range(256)))
                palette = tuple(colors)
            yield topic, key, raw, palette


def words(values):
    return struct.pack(f"<{len(values)}H", *values)


def compile_topic(records, lines, pairs, palettes):
    """Store one dictionary and one tile map per topic.

    The 360 base cells are followed by a halfword offset for each lesson.
    Offsets are relative to the base map, in halfwords. Each patch contains
    a palette index and sparse tile changes. Each change uses ten bits for
    a tile and six for the distance from the last edit. A distance of 63
    is an absolute jump to the cell in the low bits.
    """
    tiles, maps = {}, []
    for raw, _ in records:
        # Two horizontal pixels per byte, low nibble first.
        image = Image.frombytes("L", SIZE, raw)
        cells = []
        for y in range(0, 144, 8):
            for x in range(0, 160, 8):
                pixels = image.crop((x, y, x + 8, y + 8)).tobytes()
                cells.append(tiles.setdefault(pixels, len(tiles)))
        maps.append(cells)
    # Index each eight-pixel row once across all topics. A diagram
    # needs only its own tiles, even on the first visit to a new topic.
    graphics = []
    for tile in tiles:
        raw = bytes(a | b << 4 for a, b in zip(tile[::2], tile[1::2]))
        for pair in struct.iter_unpack("<2I", raw):
            key = tuple(lines.setdefault(line, len(lines)) for line in pair)
            graphics.append(pairs.setdefault(key, len(pairs)))
    require(max(len(lines), len(pairs)) <= 65536, "monitor scanline dictionary overflow")
    require(len(tiles) <= 1024, "monitor tile index overflow")
    base = [Counter(column).most_common(1)[0][0] for column in zip(*maps)]
    offsets, unique, commands = [], {}, []
    for cells, (_, palette) in zip(maps, records, strict=True):
        edits = []
        last = 0
        for i, tile in enumerate(cells):
            if tile != base[i]:
                if i - last >= 63:
                    edits.append(0xFC00 | i)
                    last = i
                edits.append(((i - last) << 10) | tile)
                last = i
        patch = (palettes.setdefault(palette, len(palettes)), len(edits), *edits)
        if patch not in unique:
            unique[patch] = CELLS + len(records) + len(commands)
            commands.extend(patch)
        offsets.append(unique[patch])
    data = words(graphics + base + offsets + commands)
    data += bytes(-len(data) % 4)
    return len(tiles), data


def build():
    puzzles = load_dos(DOS)[2]
    by_topic = defaultdict(list)
    for topic, _, pixels, palette in indexed_panels(puzzles):
        by_topic[topic].append((pixels, palette))

    payload = bytearray()
    directory = []
    lines, pairs, palettes = {}, {}, {}
    first = max_tiles = 0
    for topic in range(1, 34):
        count = sum(puzzles[b][0] for b in range(40 + 4 * topic, 44 + 4 * topic))
        if topic in (28, 29):
            directory.append((0, 0, 0))
        else:
            require(len(by_topic[topic]) == count, f"missing records for topic {topic}")
            tiles, packed = compile_topic(by_topic[topic], lines, pairs, palettes)
            directory.append((len(payload), first, tiles))
            max_tiles = max(max_tiles, tiles)
            payload.extend(packed)
            print(
                f"Topic {topic:2}: {count:3} rows, {tiles:4} tiles, {len(packed):5} bytes"
            )
        first += count
    directory_size = 8 * len(directory)
    palette_offset = directory_size + len(payload)
    payload.extend(words([c for palette in palettes for c in palette]))
    pair_offset = directory_size + len(payload)
    payload.extend(words([line for pair in pairs for line in pair]))
    line_offset = directory_size + len(payload)
    payload.extend(struct.pack(f"<{len(lines)}I", *lines))
    dest = ROOT / "generated"
    (dest / "data").mkdir(exist_ok=True, parents=True)
    with (dest / "data/monitors.bin").open("wb") as file:
        for offset, start, tiles in directory:
            file.write(struct.pack("<IHH", offset + directory_size, start, tiles))
        file.write(payload)
    (dest / "monitors.h").write_text(
        "// Generated by tools/instruments.py\nnamespace reef::monitors {\n"
        f"inline constexpr int palette_offset = {palette_offset};\n"
        f"inline constexpr int pair_offset = {pair_offset};\n"
        f"inline constexpr int line_offset = {line_offset};\n"
        f"inline constexpr int tile_count = {max_tiles};\n"
        f"inline constexpr int lessons = {first};\n"
        "}\n"
    )
    print(
        f"Compiled {sum(map(len, by_topic.values()))} diagrams in {directory_size + len(payload):,} bytes"
    )


if __name__ == "__main__":
    build()
