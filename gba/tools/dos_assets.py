"""Prepare both DOS campaigns from the local DOS data at native scale."""
import json
import math
import textwrap
import struct

from PIL import Image

from check_dos_vga import samples, check_palette, LEFT, TOP, WIDTH, HEIGHT
from inspect_dos import DOS, blocks, load_dos, require
from zipfile import ZipFile


def surface(size):
    # Zero is transparent. Keep VGA black as ordinary, opaque color 1.
    return Image.new("I", size)


def stamp(image, record, x, y, mirror=False):
    pixels = image.load()
    for dx, dy, value in samples(record, mirror):
        if 0 <= x+dx < image.width and 0 <= y+dy < image.height:
            pixels[x+dx, y+dy] = value+1


def room_links(layout, sector, count):
    """Filter DOS destination slots against the shared 37 by 16 pixel hull."""
    table = layout[66:114]

    def clear(room, x, y):
        return not layout[114 + room*1280 + y*38 + x] & 64

    def open_seam(a, b, direction):
        # Order the rooms left to right or top to bottom. When centered
        # on a seam the sub touches three columns or one row on each side.
        if not direction & 1:
            a, b = b, a
        if direction < 2:
            return any(all(clear(a, 37-dx, y+dy) and clear(b, dx, y+dy)
                           for dx in range(3) for dy in range(2)) for y in range(17))
        return any(all(clear(a, x+dx, 17) and clear(b, x+dx, 0)
                       for dx in range(5)) for x in range(34))

    for slot, dest in enumerate(table):
        direction, room = divmod(slot, 12)
        if dest:
            require(room < count and dest <= count, "exit outside the sector")
            reverse = table[(direction ^ 1)*12 + dest-1]
            if reverse != room+1 or not open_seam(room, dest-1, direction):
                dest = 0
        yield dest+sector*12 if dest else 0


def prepare(root):
    palette = check_palette(DOS)
    common, game, puzzles = load_dos(DOS)
    data = root / "data"
    images = {}
    grid = bytearray()
    plants = bytearray()
    dock = blocks(common[32], 2)

    def sheet(name, records, width, height, mirror=False):
        image = surface((width, height*len(records)))
        for i, record in enumerate(records):
            w, h = record[34]*2, record[35]
            require(w <= width and h <= height, f"{name} exceeds sprite bounds")
            stamp(image, record, (width-w)//2, i*height + height//2-h//2, mirror)
        images[name] = image, height

    plant_frames = {32: [], 64: []}
    cached = {}

    def plant(room, x, y, frames, flip, phase=0):
        w, h = frames[0][34]*2, frames[0][35]
        narrow = [f for f in frames if 2*f[34] < w]
        # The Sea Forest frond switches from 24 to 20 pixels wide. DOS
        # leaves the outer four columns of the previous frame in the buffer.
        # A room starting on the narrow frame has no such rim until wrap.
        first_narrow = 0
        if narrow:
            require(len(set(narrow)) == 1 and frames[-len(narrow):] == narrow,
                    "unexpected variable-width foreground animation")
            require((w, h, 2*narrow[0][34]) == (24, 32, 20), "unexpected frond size")
            first_narrow = len(frames)-len(narrow)
        require(w <= 64 and h <= 64, "plant sprite exceeds bounds")
        # Pack short foreground objects separately. Padding all of Sea Forest's
        # plants to 64 pixels high exhausts the 32 KiB object tile bank.
        height = 32 if h <= 32 else 64
        sheet_frames = plant_frames[height]
        for part in range(0, w, 32):
            key = tuple(frames), flip, part
            if key not in cached:
                cached[key] = len(sheet_frames)
                for record in frames:
                    image = surface((32, height))
                    stamp(image, record, -part, height//2-h//2, flip)
                    if record in narrow:
                        cut = 2*record[34]
                        image.paste(sheet_frames[cached[key]].crop((cut, 0, w, height)), (cut, 0))
                    sheet_frames.append(image)
                if narrow:
                    # The 48 by 29 hull restoration can clip any of the
                    # five occupied scanlines in the two-column rim.
                    frond = sheet_frames[-1]
                    rows = [y for y in range(32) if any(frond.getpixel((x, y)) for x in range(20, 24))]
                    require(rows == [12, 19, 20, 21, 22], "unexpected frond rim")
                    for erased in range(1, 1 << len(rows)):
                        image = frond.copy()
                        for bit, row in enumerate(rows):
                            if erased & (1 << bit):
                                image.paste(0, (20, row, 24, row + 1))
                        sheet_frames.append(image)
            first = cached[key]
            plants.extend(struct.pack("<hhHHBBBB", x+part+16, y+h//2, first, room, len(frames), phase, height, first_narrow))

    # The executable's sector loader at file 0xbda2 uses three parallel
    # resource tables. The high nibble identifies the DAT bank.
    with ZipFile(DOS) as archive:
        exe = archive.read(next(n for n in archive.namelist() if n.split("/")[-1].upper() == "ON.EXE"))
    # ON.EXE 0xf620 tests two axes independently for each heading and
    # trigger type. The next two rows locate the lamp on each hull pose.
    ds = 0x26a30
    signals = bytearray(exe[ds+0x19ca:ds+0x19ca+9*16])
    require(max(signals) <= 3, "unexpected signal direction mask")
    signals.extend(struct.unpack_from("<18H", exe, ds+0x1428))
    items, links, sectors, programs = (bytearray() for _ in range(4))
    for campaign in range(32):
        expert, sector = divmod(campaign, 16)
        if sector == 0:
            item_base = len(items)//4
        finale = sector == 15
        zone, index = divmod(sector, 3)
        bank = (0, 19, 40, 59, 78, 78)[zone]
        props = blocks(common[33], 2) + blocks(game[bank+1], 2)
        tiles = blocks(game[bank], 2)
        # The two finale entries follow the fifteen Voyager and fifteen Expert entries.
        entry = 30+expert if finale else sector+expert*15
        ids = [struct.unpack_from("<H", exe, base+entry*2)[0] for base in (0x27d26, 0x27d66)]
        bg = struct.unpack_from("<H", exe, 0x27da6+sector*2)[0]
        first = (3, 24, 43, 62, 81, 212)[zone]+index+expert*(1 if finale else 3)
        source, tag = (puzzles, 0x2000) if finale else (game, 0x1000)
        require(ids == [tag+first, tag+first+(2 if finale else 6)] and
                bg == 0x1000+bank+2+(index if zone == 1 else 0), "unexpected DOS sector order")
        layout, program = (source[r & 4095] for r in ids)
        backdrop = game[bg & 4095]
        header = layout[:114]
        require(len(layout) == 15474 and len(program) == 3000 and header[61] in (0, 11),
                "unexpected sector dimensions")
        programs.extend(program)
        start_x, start_y, count = struct.unpack_from("<HHH", header)
        # The Expert finale retains a dummy slot at the launch dock. The
        # mission target is the artifact actor in the last room.
        if finale:
            require(count == expert, "unexpected finale inventory")
            if expert:
                require(header[6] == 0 and struct.unpack_from("<H", header, 17)[0] == 8 and
                        struct.unpack_from("<H", header, 39)[0] == 144, "unexpected dock marker")
            count = 0
        sectors.extend(struct.pack("<BBHH", len(items)//4-item_base, count, start_x-LEFT+24, start_y-TOP+13))
        for i in range(count):
            x, y = (struct.unpack_from("<H", header, base+2*i)[0] for base in (17, 39))
            items.extend(struct.pack("<HBB", x-LEFT+6, y-TOP+5, sector*12+header[6+i]))
        num_rooms = (11 if expert else 5) if finale else 12
        passage = layout
        if expert and finale:
            # Keep all seven invisible stops for the DOS leading-edge
            # probes. The wider assisted hull needs a continuous seam.
            edge = 114 + 10*1280
            require(layout[edge:edge+38].count(64) == 7, "unexpected artifact triggers")
            passage = layout[:edge]+layout[edge:edge+38].replace(b"@", b"\0")+layout[edge+38:]
        links.extend(room_links(passage, sector, num_rooms))
        if expert and sector == 14:
            # This seam connects two isolated pockets outside the playable waterways.
            links[-48+2*12+11] = links[-48+3*12+7] = 0
        for local_room in range(num_rooms):
            number = expert*185 + sector*12 + local_room
            start = 114 + local_room*1280
            room = layout[start:start+1280]
            grid.extend(room[:684])
            image = surface((WIDTH, HEIGHT))
            for y in range(0, HEIGHT, 72):
                for x in range(0, WIDTH, 76):
                    stamp(image, b"G\0" + backdrop, x, y)
            if finale and local_room in ((0, 1) if expert else (1, 2)):
                horizon = blocks(puzzles[225], 2)[0] if expert else blocks(puzzles[220], 2)[6]
                for x in range(0, WIDTH, 76):
                    stamp(image, horizon, x, 0)
            # The unused Expert canister blinks at the dock. DOS restores
            # the local scenery beneath its 12 x 10 rectangle on each draw.
            marker = expert and finale and local_room == 0
            if marker:
                underlay = surface((12, 10))
            pos = 684
            for layer in range(3):
                count = room[pos]
                pos += 1
                for _ in range(count):
                    x, y, code = room[pos:pos+3]
                    pos += 3
                    record = props[code & 127]
                    if layer == 2:
                        plant(number, 2*x-LEFT, y-TOP, [record], code & 128)
                    else:
                        stamp(image, record, 2*x-LEFT, y-TOP, code & 128)
                        if marker and layer == 1:
                            stamp(underlay, record, 2*x-LEFT, y-TOP-128, code & 128)
                if layer == 0:
                    for cell, tile in enumerate(room[:684]):
                        if tile & 64 and tile & 63:
                            stamp(image, tiles[tile & 63], cell%38*8, cell//38*8)
                    if local_room == 11:
                        # The right end is mirrored. Scenery on the next
                        # layer can overlap the bottom rail of the station.
                        stamp(image, dock[0], 216, 56)
                        stamp(image, dock[1], 256, 56)
                        stamp(image, dock[1], 280, 56, True)
                        stamp(image, dock[2], 216, 85)
                if layer == 1:
                    if marker:
                        cargo = blocks(common[31], 2)
                        frames = plant_frames[32]
                        first_frame = len(frames)
                        for slot in (3, 4, 4, 3):
                            blink = surface((32, 32))
                            blink.paste(underlay, (0, 11))
                            stamp(blink, cargo[slot], 0, 11)
                            frames.append(blink)
                        plants.extend(struct.pack("<hhHHBBBB", 16, 133, first_frame, number, 4, 0, 32, 0))
                    if local_room == 0:
                        stamp(image, dock[0], 0, 56, True)
                        stamp(image, dock[2], 34, 85, True)
            # The two identical swaying plants in room two occupy the same position.
            gates = pos + 1 + 22*room[pos]
            require(room[gates] <= 2, "unexpected ship message count")
            signals.extend(room[gates:gates+1+4*room[gates]].ljust(9, b"\0"))
            entries = (room[pos+1+22*i:pos+23+22*i] for i in range(room[pos]))
            for entry in dict.fromkeys(entries):
                seq = entry[5:].split(b"\0")[0]
                require(seq and max(seq) <= len(props), "unexpected scenery sequence")
                # ON.EXE 0xEDBA increments byte 4 as a room-local cursor.
                # At the terminator, 0xEE15 draws the first index without
                # the usual decrement before resetting the cursor.
                require(entry[4] <= len(seq) and seq[0] < len(props), "bad plant cursor")
                frames = [props[i-1] for i in seq] + [props[seq[0]]]
                plant(number, entry[0]*2-LEFT, entry[1]-TOP, frames, False, entry[4])
            images[f"reef_room_{number+1}"] = image, 0

    for name, blob in (("salvage", items), ("links", links), ("sectors", sectors),
                       ("programs", programs), ("signals", signals)):
        (data / (name + ".bin")).write_bytes(blob)

    for height, frames in plant_frames.items():
        foliage = surface((32, height*len(frames)))
        for i, frame in enumerate(frames):
            foliage.paste(frame, (0, i*height))
        images["foliage" if height == 64 else "foliage_short"] = foliage, height
    (data / "room_grid.bin").write_bytes(grid)
    (data / "plants.bin").write_bytes(plants)

    hazards, local = blocks(common[34], 2), blocks(game[15], 2)
    # The dart record has 12 extra bytes past its declared 4 x 1 image.
    require(hazards[22][34:36] == bytes((2, 1)), "unexpected dart dimensions")
    hazards[22] = hazards[22][:38]
    sub = blocks(common[26], 2)
    sheet("dive_sub", sub[:8], 64, 32)
    sheet("signal_lamp", [sub[8]], 8, 8)
    sheet("hull_hit", sub[9:13], 64, 32)
    sheet("canister", blocks(common[31], 2), 16, 16)
    ink = blocks(common[27], 2)
    trench = blocks(game[36], 2)
    ridge, forest, hammer = (blocks(game[i], 2) for i in (55, 74, 93))
    final = blocks(puzzles[216], 2)
    artifact = blocks(puzzles[221], 2)
    groups = [
        ("clam", 3, hazards[3:6], 64, 32),
        ("vent", 6, hazards[6:9], 32, 64),
        ("puffer", 9, hazards[9:14], 64, 32),
        ("jelly", 39, local[4:9], 32, 64),
        ("sting", 44, local[9:10], 8, 16),
        ("reef_fish", 35, local[:4], 32, 16),
        ("ray", 17, hazards[17:22], 64, 32),
        ("zoom", 0, hazards[:3], 64, 32),
        ("tank", 23, hazards[23:26], 32, 32),
        ("eel", 14, hazards[14:17], 64, 32),
        ("dart", 22, hazards[22:23], 8, 8),
        ("snapper", 45, trench[:5], 128, 32),
        ("lantern", 50, trench[5:], 64, 32),
        ("barb", 26, hazards[26:], 16, 16),
        ("ridge_fish", 54, ridge[:2], 32, 16),
        ("ridge_hunter", 56, ridge[2:6], 64, 32),
        ("ridge_shot", 60, ridge[6:], 8, 8),
        ("forest_stalk", 61, forest[:3], 32, 64),
        ("forest_fish", 64, forest[3:8], 64, 32),
        ("forest_shot", 69, forest[8:], 8, 8),
        ("hammer_fish", 70, hammer[:10], 64, 32),
        ("hammer_bolt", 80, hammer[10:12], 64, 32),
        ("hammer_orb", 82, hammer[12:14], 16, 16),
        ("hammer_spike", 84, hammer[14:], 16, 32),
        ("substance", 88, final[:5], 32, 64),
        ("discharge", 93, final[5:9], 16, 16),
        ("mutant", 97, final[9:], 64, 32),
        ("artifact", 103, artifact[:2], 64, 64),
        ("artifact_beam", 105, artifact[2:5], 128, 64),
        ("shark", 108, artifact[5:], 64, 32),
        ("reef_shot", 113, local[10:], 8, 8),
        # Shared actor indices 28..34 are the same ink records used by
        # the two projectile slots. Enemy scripts can draw the larger clouds.
        ("pellet", 28, ink[:1], 8, 8),
        ("ink_splash", 29, ink[1:4], 64, 32),
        ("ink_cloud", 32, ink[4:], 64, 64),
    ]
    (root / "actor_items.h").write_text(
        "".join(f'#include "bn_sprite_items_{name}.h"\n' for name, *_ in groups) +
        "namespace reef { inline constexpr const bn::sprite_item* art[] = {\n" +
        "".join(f"    &bn::sprite_items::{name},\n" for name, *_ in groups) + "}; }\n")
    for name, _, records, w, h in groups:
        sheet(name, records, w, h)

    # Object hardware is limited to 64 pixels across. Split the centered
    # sheet so both halves still pivot at the same point when mirrored.
    for name in ("snapper", "artifact_beam"):
        image, h = images[name]
        images[name] = image.crop((0, 0, 64, image.height)), h
        images[name+"_tail"] = image.crop((64, 0, 128, image.height)), h

    # Group, tile, center and two orientations of the DOS collision box.
    shapes = bytearray(114*12)
    for group, (_, first, records, _, _) in enumerate(groups):
        for tile, record in enumerate(records):
            frame = first+tile
            offset, hit = next((start, table) for start, table in (
                (113, game[18][80:]), (103, puzzles[224]), (88, puzzles[219]), (70, game[96]), (61, game[77]), (54, game[58]),
                (45, game[39]), (35, game[18]), (28, common[30]), (0, common[37])) if frame >= start)
            base = (frame-offset)*8
            shapes[frame*12:frame*12+12] = bytes((group, tile, record[34], record[35]//2)) + hit[base:base+8]
    (data / "shapes.bin").write_bytes(shapes)

    # ON.EXE 0x1e41d copies the Voyager order, then sorts only recovered pages.
    log = bytearray()
    for mode in range(2):
        start = 0x2960d+15*mode
        order = exe[start:start+15]
        require(sorted(order) == list(range(1, 16)), "unexpected log order")
        log.extend(order)
        entries = blocks(puzzles[208+mode], 2)
        for number in order:
            entry = entries[number-1]
            require(entry[2:].startswith(f"ENTRY {mode+1}.{number:02}: ".encode()), "wrong log page")
            body = entry[2:-1].decode("ascii").split(": ", 1)[1].replace("\x0c", "~")
            lines = textwrap.wrap(body, 31, break_on_hyphens=False)
            require(" ".join(lines).split() == body.split(), "flight log lost text")
            require(len(lines) <= 9, "flight log exceeds page")
            for line in lines + [""]*(9-len(lines)):
                log.extend(line.encode("ascii").ljust(32, b"\0"))
    (data / "flight_log.bin").write_bytes(log)

    # The two lock stages index operands and an eight-position dial.
    # Store the equations as text so a three-digit intermediate or a fourth
    # term costs no extra formatting work when the dial turns.
    locks = bytearray()
    for table in (puzzles[40], puzzles[41]):
        require(table[0] == 15 and len(table) == 706, "unexpected station bank")
        for i in range(table[0]):
            row = table[1+47*i:48+47*i]
            family = row[0]
            base, stride = ((11, 1), (20, 10), (50, 25), (2, 1), (10, 10), (100, 25))[family]
            operands = (range(2, 10), range(20, 100, 10), (25, 50, 75)*3,
                        range(1, 9), range(10, 90, 10), (25, 50, 75)*3)[family]
            for start in (1, 24):
                stage = row[start:start+23]
                last = next(k for k in (1, 3, 5, 7) if not stage[k])
                value = operands[stage[0]]
                equation = str(value)
                for k in range(1, last, 2):
                    op, index = stage[k:k+2]
                    require(op in (1, 2), "unknown lock operator")
                    term = (" + " if op == 1 else " - ") + str(operands[index])
                    hint = str(value) + term
                    equation += term
                    value += (3-2*op)*operands[index]
                    if k+2 < last:
                        require(value == stage[12+7*(k//2)], "lock intermediate mismatch")
                slot = stage[last+1]
                require(slot < 8 and value == base + stride*slot, "lock mismatch")
                locks.extend(struct.pack("<32s32sBBB", equation.encode(), hint.encode(), base, stride, slot))
    (data / "locks.bin").write_bytes(locks)

    codes = bytearray()
    for table in (puzzles[44], puzzles[45]):
        for i in range(table[0]):
            row = table[1+43*i:44+43*i]
            op = row[28]
            values = struct.unpack_from("<H5xH5xH5xH6xH5xH", row, 3)
            fraction = row[29] == 1
            if fraction:
                # The DOS table mixes reduced fractions and whole numbers.
                # Normalize to a common denominator for the digit editor.
                denom = math.lcm(*(row[j+4] or 1 for j in (0, 7, 14, 21, 29, 36)))
                values = tuple(row[j+3]*denom//(row[j+4] or 1) for j in (0, 7, 14, 21, 29, 36))
                require(all(not row[j+4] or denom % row[j+4] == 0 for j in (0, 7, 14, 21, 29, 36)),
                        "incompatible sequence denominator")
            a, b, c, d, step, answer = values
            for x, y in zip((a, b, c, d), (b, c, d, answer)):
                require((x+step, x-step, x*step, x//step)[op] == y, "code mismatch")
            codes.extend(struct.pack("<7H", *values, op + (denom*256 if fraction else 0)))
    (data / "codes.bin").write_bytes(codes)

    speeds = bytearray()
    for i in range(puzzles[49][0]):
        row = puzzles[49][1+14*i:15+14*i]
        total, average = struct.unpack_from("<II", row, 6)
        require(sum(row[:6]) == total == 6*average, "average speed mismatch")
        speeds.extend(row[:6])
        speeds.extend((total, average))
    (data / "speeds.bin").write_bytes(speeds)

    # Travel time in hours, travel time in minutes, and echo ranging.
    alerts = bytearray()
    for bank, count in ((52, 15), (53, 14), (65, 10)):
        table = puzzles[bank]
        size = 21 if bank == 65 else 16
        require(table[0] == count and len(table) == 1+size*count, "unexpected message table")
        for i in range(count):
            row = table[1+i*size:1+(i+1)*size]
            if bank == 65:
                a, b = row[3:5]
                mid, answer = struct.unpack_from("<I3xI", row, 10)
                require(b and 5000*a == mid*b and mid == 2*answer, "sonar distance mismatch")
            else:
                a = row[0]
                b, mid = struct.unpack_from("<II", row, 1)
                answer = mid if bank == 52 else struct.unpack_from("<I", row, 12)[0]
                require(b and a == b*mid and (bank == 52 or answer == 60*mid), "travel time mismatch")
            require(0 < answer < 10000, "answer exceeds input field")
            alerts.extend(struct.pack("<4H", a, b, mid, answer))
    (data / "alerts.bin").write_bytes(alerts)

    export_images(root, images, palette)
    from dos_audio import prepare_audio
    prepare_audio(root, exe, common, game, puzzles)
    from mission_data import questions, story
    questions(root, puzzles)
    story(root, common, puzzles, palette, surface, stamp, export_images)


def export_images(root, images, palette):
    # One shared 8-bit palette per hardware bank, at native GBA color depth.
    for sprite in (False, True):
        batch = [(k, im, h) for k, (im, h) in images.items() if bool(h) == sprite]
        used = sorted(set().union(*(set(im.getdata()) for _, im, _ in batch)) - {0})
        # Several VGA indices become identical in BGR555. Map only exact matches.
        colors_by_value = {}
        remap = {0: 0}
        for i in used:
            color = palette[3*i-3:3*i]
            key = bytes(v >> 3 for v in color)
            if key not in colors_by_value:
                colors_by_value[key] = (len(colors_by_value)+1, color)
            remap[i] = colors_by_value[key][0]
        colors = (len(colors_by_value)+16)//16*16
        require(colors <= (224 if sprite else 240), f"insufficient palette space ({colors}, sprite={sprite})")
        rgb = b"\xff\x00\xff" + b"".join(c for _, c in colors_by_value.values())
        if batch and batch[0][0].startswith("reef_room_"):
            from room_art import compile_rooms, COLORS
            require(colors == COLORS, "room palette size changed")
            rooms = []
            for index, (name, image, _) in enumerate(batch, 1):
                require(name == f"reef_room_{index}", "invalid room order")
                rooms.append(bytes(map(remap.__getitem__, image.getdata())))
            (root / "data/room_art.bin").write_bytes(compile_rooms(rooms, rgb.ljust(768, b"\0")))
            continue
        for name, image, height in batch:
            dest = root / "graphics" / name
            indexed = Image.frombytes("P", image.size, bytes(map(remap.__getitem__, image.getdata())))
            indexed.putpalette(rgb + bytes(768-len(rgb)))
            indexed.save(dest.with_suffix(".bmp"))
            info = dict(type="sprite" if sprite else "regular_bg", bpp_mode="bpp_8",
                        colors_count=colors, compression="none")
            if sprite:
                info["height"] = height
            dest.with_suffix(".json").write_text(json.dumps(info) + "\n")
