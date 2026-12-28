"""Decode the opening Voyager sector in the Windows CD's NEP resources."""
import struct
from PIL import Image, ImageOps

WIDTH, HEIGHT = 608, 288
GRID = 38 * 18


def draw_rooms(resource, picture, bank, sprites, data_dir):
    definitions = bank("NEP")
    sector = resource(definitions, 0xff03, 10021)
    backdrops = bank("NEPBG1")

    def bundle(number):
        raw = resource(definitions, 0xff01, number)
        count = struct.unpack_from("<I", raw, 4)[0]
        return struct.unpack_from(f"<{count}I", raw, 8)

    props = bundle(19) + bundle(24)
    terrain = bundle(23)
    rooms, grids = [], bytearray()
    alternate = None
    for number in range(3):
        start = 114 + 1280 * number
        grid = sector[start:start+GRID]
        grids.extend(grid)
        room = picture(backdrops, 3000 + number).convert("RGB")
        if room.size != (WIDTH, HEIGHT):
            raise ValueError("Unexpected reef background size")
        pos = start + GRID

        def stamp(rid, x, y, flip=False):
            art = picture(sprites, rid, True)
            if flip:
                art = ImageOps.mirror(art)
            room.paste(art, (x, y), art)

        def props_layer():
            nonlocal pos
            count = sector[pos]
            pos += 1
            for _ in range(count):
                x, y, item = sector[pos:pos+3]
                stamp(props[item & 127], x*4-16, y*2-32, bool(item & 128))
                pos += 3

        props_layer()
        for cell, tile in enumerate(grid):
            if tile & 64 and tile & 63:
                stamp(terrain[tile & 63], (cell % 38)*16, (cell // 38)*16)
        if number == 0:
            stamp(1084, 0, 112, True)
        props_layer()
        props_layer()
        # The middle room has two coincident copies of the same swaying
        # plant. Animated slots are one-based; static prop indices are zero-based.
        animations = {sector[pos+1+i*22:pos+23+i*22] for i in range(sector[pos])}
        if animations:
            if number != 1 or len(animations) != 1:
                raise ValueError("Unexpected reef scenery animation")
            entry, = animations
            sequence = entry[5:].split(b'\0', 1)[0]
            first, second = sorted(set(sequence))
            split = sequence.index(second)
            if sequence != bytes([first])*split + bytes([second])*(len(sequence)-split):
                raise ValueError("Unexpected reef scenery frame sequence")
            x, y = entry[0]*4-16, entry[1]*2-32
            frames = [picture(sprites, props[slot-1], True) for slot in (first, second)]
            w, h = frames[0].size
            if frames[1].size != (w, h) or any(v % 8 for v in (x,y,w,h)):
                raise ValueError("Scenery animation must fill whole tiles")
            alternate = room.crop((x,y,x+w,y+h))
            alternate.paste(frames[1], (0,0), frames[1])
            room.paste(frames[0], (x,y), frames[0])
            anim_info = bytes((number, x//8, y//8, w//8, h//8, entry[4], split, len(sequence)))
        rooms.append(room)

    # All rooms derive from the same game palette. Retain every distinct RGB
    # value and reserve index zero, which is transparent in GBA tile mode.
    colors = sorted(set.union(*(set(im.getdata()) for im in [*rooms, alternate])))
    if len(colors) > 239:
        raise ValueError("Reef colors exceed the BG palette budget")
    lookup = {rgb: i+1 for i, rgb in enumerate(colors)}
    def tile_bytes(room):
        tiled = bytearray()
        indexed = Image.frombytes("L", room.size, bytes(lookup[c] for c in room.getdata()))
        for y in range(0, room.height, 8):
            for x in range(0, room.width, 8):
                tiled.extend(indexed.crop((x,y,x+8,y+8)).tobytes())
        return tiled

    packed = [0] + [(r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10) for r,g,b in colors]
    packed += [0] * (-len(packed) % 16)
    data_dir.mkdir(exist_ok=True)
    (data_dir / "room_palette.bin").write_bytes(struct.pack(f"<{len(packed)}H", *packed))
    (data_dir / "room_tiles.bin").write_bytes(b"".join(tile_bytes(room) for room in rooms))
    (data_dir / "room_sway.bin").write_bytes(anim_info + tile_bytes(alternate))
    (data_dir / "room_grid.bin").write_bytes(grids)
    write_foes(resource, definitions, data_dir)


def foe_track(program, record):
    """Expand the subset of Voyager movement commands used in the first Voyager sector."""
    x, y = struct.unpack_from("<hh", record, 3)
    frame, flip, low, high = record[7:11]
    pc = struct.unpack_from("<H", record, 16)[0]
    visible = not record[1]
    counter = 0
    seen, poses = {}, []
    while len(poses) < 1024:
        state = (pc, counter, x, y, frame, flip, low, high, visible)
        if state in seen:
            return poses, seen[state]
        seen[state] = len(poses)
        poses.append((x, y, frame, flip, visible))
        for _ in range(80):
            op = program[pc]
            pc += 1
            if op == 0:  # wait one game tick
                break
            if op == 1:
                pc += 2 + struct.unpack_from("<h", program, pc)[0]
            elif op == 4:
                jump, repeats = struct.unpack_from("<hh", program, pc)
                pc += 4
                counter -= 1
                if counter < 0:
                    counter = repeats
                if counter:
                    pc += jump
            elif op == 7:  # local sound cue
                pc += 1
            elif op == 10:
                low, high = program[pc:pc+2]
                pc += 2
            elif op == 11:
                frame, flip = program[pc] & 127, program[pc] >> 7
                pc += 1
            elif op == 12:
                dx, dy, flags = struct.unpack_from("<bbB", program, pc)
                pc += 3
                x += dx
                y += dy
                flip = flags >> 7
                if flags & 127:
                    frame += flags & 127
                    if frame > high:
                        frame = low
                break
            elif op == 15:
                visible = False
                break
            elif op == 16:
                visible = True
            elif op == 17:
                # Zoom and tank share this wait loop. Bake the released path.
                threshold, skip = struct.unpack_from("<hh", program, pc)
                if (threshold, skip) != (281, 3):
                    raise ValueError("Unknown entry trigger")
                pc += 4 + skip
            else:
                raise ValueError(f"Unknown reef movement command {op} at {pc-1}")
        else:
            raise ValueError("Reef actor did not yield")
    raise ValueError("Reef movement cycle exceeds import limit")


def write_foes(resource, definitions, data_dir):
    program = resource(definitions, 0xff03, 10027)
    common_hits = resource(definitions, 0xff03, 10020)
    reef_hits = resource(definitions, 0xff03, 10035)
    frames, tracks = bytearray(), bytearray()
    for i in range(program[0]):
        record = program[1+i*34:1+(i+1)*34]
        if record[2] >= 3:
            continue
        poses, loop = foe_track(program, record)
        tracks.extend(struct.pack("<HHHBB", len(frames)//12, len(poses), loop, record[2], record[9]))
        for x, y, frame, flipped, visible in poses:
            hits = reef_hits if frame >= 35 else common_hits
            index = frame - 35 if frame >= 35 else frame
            start = (index*2 + flipped)*4
            box = [v*2 for v in hits[start:start+4]]
            frames.extend(struct.pack("<hhBBBB4B", x*2-16, y*2-32, frame, flipped,
                                      visible, 0, *box))
    (data_dir / "foe_tracks.bin").write_bytes(tracks)
    (data_dir / "foe_frames.bin").write_bytes(frames)
