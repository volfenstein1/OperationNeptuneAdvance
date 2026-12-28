"""Convert the supplied DOS mission briefings and additional ship problems."""
import struct
import textwrap

from PIL import Image
from inspect_dos import blocks, require


# Directory order of the extra Assisted instruments and their transmissions.
ASSISTED_BANKS = ((56, 57), (66,), (88,), (120,), (129, 130), (134, 135), (145, 146), (149, 150))


def questions(root, puzzles):
    # Group rows by topic. Each group starts with an offset/count pair.
    groups = []

    def rows(size):
        indices = ASSISTED_BANKS[len(groups)]
        groups.append([])
        for index in indices:
            table = puzzles[index]
            require(len(table) == 1 + table[0]*size, "unexpected message dimensions")
            for start in range(1, len(table), size):
                yield table[start:start+size]

    def add(title, prompt, values, hint, result, expected):
        require(result == expected and 0 <= result <= 9999, "ship answer mismatch")
        fields = [s.encode("ascii") for s in (title, prompt, values, hint)]
        require(all(len(s) < 32 for s in fields), "ship text overflow")
        groups[-1].append(struct.pack("<32s32s32s32sH", *fields, result))

    for r in rows(8):
        depth, psi, low, high = struct.unpack("<4H", r)
        require(not high or low < psi < high, "pressure bounds")
        add("WATER PRESSURE", "Pressure in PSI?", f"{depth} ft at 1 PSI per 2 ft",
            "Divide depth by 2.", psi, depth/2)
    for r in rows(21):
        # Decimal tenths in this table, fractions in table 65.
        tenth = r[3]
        distance, answer = struct.unpack_from("<I3xI", r, 10)
        require(distance == tenth*500, "sounder round trip")
        add("DEPTH SOUNDER", "Feet to the ocean floor?", f"0.{tenth} sec echo at 5000 ft/sec",
            f"{distance} ft round trip / 2", answer, distance/2)
    for r in rows(3):
        delta, start, end = struct.unpack("<bbb", r)
        # One operand is the temperature change, the other the initial reading.
        change, temp = (delta, start) if delta < 0 else (end, start)
        result = end if delta < 0 else delta
        add("REFRIGERATOR", "Final temperature in ~F?", f"Lower {temp}~F by {-change}~F",
            "Subtract the change.", result, temp+change)
    for r in rows(20):
        before, after, diff, answer = struct.unpack("<HHH10xI", r)
        require(diff == abs(before-after), "toxicity change")
        add("TOXICITY", "Size of change in PPM?", f"From {before} to {after} PPM",
            "Higher minus lower.", answer, diff)
    for r in rows(7):
        turn, initial, right, final = struct.unpack("<HHBH", r)
        direction = "right" if right else "left"
        add("NAVIGATION", "New heading in degrees?", f"From {initial} turn {direction} {turn}",
            "Wrap at 360 degrees.", final, (initial + (turn if right else -turn)) % 360)
    for r in rows(18):
        percent, total, answer = struct.unpack("<BH11xI", r)
        add("BALLAST", "Starboard weight in lb?", f"{percent}% of {total} lb",
            f"{total} x {percent} / 100", answer, total*percent/100)
    for increase in (False, True):
        for r in rows(17 if increase else 10):
            speed, num, den = r[0], r[4], r[5]
            diff, answer = r[-2:]
            require(speed*num == diff*(den or 100), "speed change")
            amount = f"{num}/{den}" if den else f"{num}%"
            action = "Raise" if increase else "Cut"
            add("ENGINE SPEED", "New speed in MPH?", f"{action} {speed} MPH by {amount}",
                f"Change is {diff} MPH.", answer, speed + (diff if increase else -diff))

    directory = bytearray()
    body = bytearray()
    for group in groups:
        directory.extend(struct.pack("<HH", len(body), len(group)))
        body.extend(b"".join(group))
    require(len(groups) == 8, "unexpected topic count")
    (root / "data/questions.bin").write_bytes(directory+body)


def story(root, common, puzzles, palette, surface, stamp, export_images):
    pages = bytearray()

    def page(lines):
        require(len(lines) <= 9, "long transmission")
        for line in lines + [""]*(9-len(lines)):
            require(len(line) <= 31 and all(32 <= ord(c) < 127 for c in line), "invalid text")
            pages.extend(line.encode("ascii").ljust(32, b"\0"))

    def messages(bank):
        for record in blocks(bank, 2):
            if record.startswith(b"S\0"):
                yield record[2:-1].decode("ascii").replace("\x0c", "~")

    for msg in messages(common[14]):
        lines = textwrap.wrap(msg, 30)
        require(len(lines) <= 4, "long radar alert")
        page(lines)
    for msg in messages(common[15]):
        lines = textwrap.wrap(msg, 31)
        split = (len(lines)+1)//2
        page(lines[:split])
        page(lines[split:])
    for msg in messages(puzzles[211]):
        page(textwrap.wrap(" ".join(msg.split()), 31))
    for msg in messages(puzzles[220]):
        msg = msg.replace("Press ENTER to continue.", "").replace("Surface Ship Message:", "")
        page(textwrap.wrap(msg.strip(), 31))
    require(len(pages) == 45*288, "missing story pages")
    (root / "data/story.bin").write_bytes(pages)

    images = {}
    title = blocks(common[13], 2)
    ship = blocks(common[10], 2)
    rescue = blocks(puzzles[225], 2)
    flight = blocks(puzzles[220], 2)

    def place(target, record, x, y, w, h):
        source = surface((2*record[34], record[35]))
        stamp(source, record, 0, 0)
        image = source.resize((w, h), Image.Resampling.NEAREST)
        mask = Image.frombytes("L", (w, h), bytes(255 if p else 0 for p in image.getdata()))
        target.paste(image, (x, y), mask)

    def backdrop(name):
        bg = surface((256, 256))
        images[name] = bg, 0
        return bg

    radar = backdrop("radar")
    place(radar, b"G\0"+common[8], 17, 2, 206, 102)
    for name in ("launch", "surface", "recovery"):
        bg = backdrop(name)
        stamp(bg, b"G\0"+common[11], -32, 0)
        stamp(bg, title[1], -53, 53)
        stamp(bg, title[2], 116, 38)
        if name == "launch":
            place(bg, title[4], 60, 4, 120, 17)
            place(bg, title[5], 22, 23, 195, 42)
            place(bg, ship[0], 40, 64, 158, 51)
        elif name == "recovery":
            place(bg, rescue[9], 104, 22, 136, 100)
        stamp(bg, b"G\0"+common[12], -30, 110 if name == "launch" else 117)

    def strip(name, frames, w, h, scale=False):
        sheet = surface((w, h*len(frames)))
        for i, record in enumerate(frames):
            if scale:
                place(sheet, record, 0, i*h, 64, 23)
            else:
                size = 36 + record[34]*record[35]
                require(not any(record[size:]), "unexpected image padding")
                stamp(sheet, record[:size], (w-record[34]*2)//2, i*h+(h-record[35])//2)
        images[name] = sheet, h

    strip("signal", blocks(common[9], 2)[2:6], 32, 32)
    # The last two records are the rotor and wheels alone. The fuselage
    # remains on screen while these overlays alternate.
    strip("chopper", flight[:4]+[flight[3]]*2, 64, 32, True)
    for i in (4, 5):
        place(images["chopper"][0], flight[i], 0, i*32, 64, 23)
    strip("relic", rescue[10:], 16, 16)
    strip("hook_tip", rescue[2:3], 16, 16)
    strip("cable", rescue[1:2], 8, 8)
    strip("rescue_sub", flight[:1], 64, 32, True)
    export_images(root, images, palette)
