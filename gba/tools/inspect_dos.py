"""Inspect the local Operation Neptune DOS release without exporting game assets."""

import argparse
from collections import Counter
from pathlib import Path
import struct
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[2]
DOS = ROOT / "Operation-Neptune_DOS_EN.zip"
SECTORS = (3, 24, 43, 62, 81)  # Each group has six layouts followed by six programs.


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blocks(data, width):
    """The first offset ends the directory. The final one points to EOF."""
    fmt = "<I" if width == 4 else "<H"
    end = struct.unpack_from(fmt, data)[0]
    require(2 * width <= end <= len(data) and end % width == 0, "invalid directory size")
    offsets = [n for n, in struct.iter_unpack(fmt, data[:end])]
    require(offsets[-1] == len(data), "directory does not end at EOF")
    require(all(a < b for a, b in zip(offsets, offsets[1:])), "unordered offsets")
    return [data[a:b] for a, b in zip(offsets, offsets[1:])]


def pairs(data):
    """MSB-first codes. A new entry joins two consecutive, non-overlapping tokens."""
    target = struct.unpack_from("<H", data)[0]
    table = [bytes([i]) for i in range(256)] + [None]
    result = bytearray()
    pending = None
    width = 9
    buffer = bits = 0
    for byte in data[2:]:
        buffer = (buffer << 8) | byte
        bits += 8
        if bits < width:
            continue
        bits -= width
        code = buffer >> bits
        buffer &= (1 << bits) - 1
        if code == 256:
            width += 1
            require(width <= 13, "unexpected code width")
            continue
        require(code < len(table), "undefined pair code")
        token = table[code]
        result.extend(token)
        require(len(result) <= target, "pair stream exceeds declared length")
        if pending is None:
            pending = token
        else:
            table.append(pending + token)
            pending = None
    require(len(result) == target and bits < 8 and not buffer, "bad pair length or padding")
    return bytes(result)


def runs(data):
    out = bytearray()
    pos = 0
    while pos < len(data):
        tag = data[pos]
        pos += 1
        require(tag != 0, "unexpected zero run")
        if tag < 128:
            require(pos + tag <= len(data), "truncated literal")
            out.extend(data[pos:pos + tag])
            pos += tag
        else:
            require(pos < len(data), "truncated repeat")
            out.extend(data[pos:pos + 1] * (257 - tag))
            pos += 1
    return bytes(out)


def payload(record):
    kind, flags = record[:2]
    require(flags <= 3, f"unexpected flags {flags} on type {kind:#x}")
    data = record[2:]
    if flags & 2:
        data = pairs(data)
    if flags & 1:
        data = runs(data)
    return data


def load_dos(path):
    banks = []
    flags = Counter()
    with ZipFile(path) as archive:
        for bank in range(3):
            name = f"NEP{bank:03}.DAT"
            member, = [p for p in archive.namelist() if Path(p).name.upper() == name]
            records = blocks(archive.read(member), 4)
            flags.update(record[1] for record in records)
            decoded = []
            for index, record in enumerate(records):
                try:
                    decoded.append(payload(record))
                except (ValueError, struct.error) as error:
                    raise ValueError(f"{name}[{index}] {error}") from error
            print(f"{name}  {len(records):3} records   {sum(map(len, decoded)):,} payload bytes")
            banks.append(decoded)
    print(f"Flags  {dict(sorted(flags.items()))}")
    return banks


def check_layouts(bank):
    for base in SECTORS:
        for slot in range(6):
            layout, program = bank[base + slot], bank[base + 6 + slot]
            require(len(layout) == 114 + 12 * 1280, "unexpected sector length")
            require(len(program) == 3000, "unexpected program length")
    print("30 sector layouts of 15,474 bytes and 30 movement programs of 3,000 bytes")
    old_grid = ROOT / "gba/data/room_grid.bin"
    if old_grid.exists():
        first = bank[3]
        grid = b"".join(first[p:p + 38 * 18] for p in (114, 1394, 2674))
        print("Previous Windows import, first three grids match:", grid == old_grid.read_bytes())


def check_frames(bank):
    # Windows bundle order suggests these identities. Bounds assume zero is transparent.
    for name, group, index in (("sub A", 26, 2), ("sub B", 26, 3),
                               ("puffer", 34, 9), ("clam", 34, 3), ("vent", 34, 6)):
        item = blocks(bank[group], 2)[index]
        require(item[:2] == b"G\x00", "expected nested graphic")
        stride, height = item[34:36]
        require(len(item) == 36 + stride * height, "graphic size mismatch")
        points = [(2 * (i % stride) + side, i // stride)
                  for i, value in enumerate(item[36:])
                  for side, nibble in enumerate((value >> 4, value & 15)) if nibble]
        xs, ys = zip(*points)
        print(f"NEP000[{group}][{index}]  {name:6}  {stride * 2}x{height}  "
              f"nonzero bounds {max(xs)-min(xs)+1}x{max(ys)-min(ys)+1}")


def windows_definitions(dll):
    """Walk the Windows NE resource directory in memory, keeping only type FF03."""
    header = struct.unpack_from("<I", dll, 0x3c)[0]
    require(dll[header:header+2] == b"NE", "expected Windows NE module")
    pos = header + struct.unpack_from("<H", dll, header + 0x24)[0]
    shift = struct.unpack_from("<H", dll, pos)[0]
    pos += 2
    while True:
        kind, count = struct.unpack_from("<HH", dll, pos)
        if not kind:
            raise ValueError("missing Windows definitions")
        pos += 8
        if kind == 0xff03:
            entries = struct.iter_unpack("<HH2xH4x", dll[pos:pos + 12 * count])
            return {rid & 0x7fff: dll[start << shift:(start + size) << shift]
                    for start, size, rid in entries}
        pos += 12 * count


def compare_windows(common, bank):
    from disc import ARCHIVE, Disc

    definitions = windows_definitions(Disc(ARCHIVE).read("ONWINCD/NEP.DLL"))
    def check(name, index, dos, win_id):
        win = definitions[win_id]
        require(win.startswith(dos) and not any(win[len(dos):]),
                f"mismatch at {name}[{index}] vs Windows {win_id}")

    # Two common groups and five zone-specific groups have width, height and hit tables.
    for start, first_id in ((28, 10015), (35, 10018)):
        for offset in range(3):
            check("NEP000", start + offset, common[start + offset], first_id + offset)
    for zone, base in enumerate(SECTORS):
        for offset in range(15):
            index = base + offset + (offset >= 12)  # Skip the nested graphics bank.
            check("NEP001", index, bank[index], 10021 + zone * 15 + offset)
    print("81/81 matches allowing only trailing zero padding "
          "(30 layouts, 30 programs, 21 dimension and hit tables)")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dos", type=Path, default=DOS, help="DOS ZIP file")
    parser.add_argument("--compare-windows", action="store_true", help="also read the local CD")
    args = parser.parse_args()
    common, gameplay, _ = load_dos(args.dos)
    check_layouts(gameplay)
    check_frames(common)
    if args.compare_windows:
        compare_windows(common, gameplay)


if __name__ == "__main__":
    main()
