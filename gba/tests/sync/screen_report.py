"""Verify recorded instrument placement and publish paired presentation stills."""

import csv
import sys
from hashlib import sha256

from import_scenes import DEST, ROOT, frame
from PIL import Image, ImageDraw
from scenarios import ROM
from voyage import OUT
from voyage_video import snapshot

sys.path.insert(0, str(ROOT / "tools"))
from presentation import instrument_image

ARCHIVE = DEST
PLAY = ROOT / "build/playthrough"


def rgb5(im):
    return im.convert("RGB").tobytes().translate(bytes(v >> 3 for v in range(256)))


def verify():
    digest = sha256(ROM.read_bytes()).hexdigest()
    with (OUT / "selections.csv").open() as source:
        cards = list(csv.DictReader(source))
    assert len(cards) == 111
    rows = []
    gallery = Image.new("RGB", (960, 640))
    topics = [31, 20, 5, 28, 21, 12, 9, 25, 2, 17, 4, 19, 32, 23, 33, 24]
    shown = set()
    for card in cards:
        assert card["ROM SHA-256"] == digest
        name = card["Run"]
        folder = OUT / name
        tick = int(card["Tick"])
        lines = [s.split() for s in (folder / "gba.events").read_text().splitlines()]
        (index,) = [
            i
            for i, e in enumerate(lines)
            if int(e[0]) == tick and e[1] in ("ship", "canister")
        ]
        screen = snapshot(folder, index, False)
        bank, row = int(card["DOS bank"]), int(card["DOS row"])
        topic = (bank - 40) // 4
        if topic in topics and topic not in shown:
            pos = topics.index(topic)
            gallery.paste(screen, (240 * (pos % 4), 160 * (pos // 4)))
            shown.add(topic)
        if topic in (28, 29):
            art = "ballast"
            # The center contains the moving cursor, selected weights and running total.
            strips = [(30, 29 + 12 * j, 36, 34 + 12 * j) for j in range(5)]
            expected = Image.open(ROOT / "generated/graphics/ballast.bmp").crop((8, 48, 248, 208))
        else:
            art = f"instrument_{bank}_{row}"
            area = (0, 0, 160, 144)
            strips = [area]
            expected = instrument_image(Image.open(ROOT / "presentation" / (art + ".png")))
        for strip in strips:
            assert rgb5(expected.crop(strip)) == rgb5(screen.crop(strip)), (
                name,
                tick,
                art,
            )
        rows.append([name, tick, bank, row, art, digest])
    stops = 0
    for name in sorted({row[0] for row in rows}):
        family = (ROOT / "build/stations" / name / "station.bin").read_bytes()[0]
        folder = OUT / name
        for index, line in enumerate((folder / "gba.events").read_text().splitlines()):
            if line.split()[1] not in ("lock1", "lock2"):
                continue
            actual = snapshot(folder, index, False)
            stops += 1
            ring = Image.open(ROOT / f"generated/graphics/wheel_{family}.bmp").crop(
                (8, 48, 248, 208)
            )
            for strip in [
                (0, 0, 160, 15),
                (72, 55, 89, 64),
                (69, 38, 91, 46),
                (69, 92, 91, 100),
            ]:
                assert rgb5(actual.crop(strip)) == rgb5(ring.crop(strip)), (name, index)
    assert stops == 60 and len(shown) == len(topics)
    gallery.save(ARCHIVE / "examples.png")
    with (ARCHIVE / "instruments.csv").open("w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Run", "Tick", "Bank", "Row", "Instrument", "ROM SHA-256"])
        writer.writerows(rows)
    print(
        len(rows),
        "prompts,",
        sum(r[4] == "ballast" for r in rows),
        "interactive ballast panels",
    )
    print(
        "Verified station title, pointer and inner dial placement for both stops on 30 dives."
    )


def gallery():
    def dos(name, i):
        return frame(DEST / name / "scene.vga", i)

    def still(name):
        return Image.open(PLAY / (name + ".png"))

    def recovery(label, name, i):
        # Select the DOS frame which covers this display interval.
        start = 23 if name == "v15" else 140
        source = dos(name, start + ((i + 1) * 250000 - 1) // 597275)
        screen = Image.open(DEST / name / f"frame{i}.png")
        assert rgb5(source.crop((40, 16, 280, 160))) == rgb5(screen.crop((0, 0, 240, 144))), label
        return label, source, screen

    events = (OUT / "v00/gba.events").read_text().splitlines()
    lock_index = next(i for i, line in enumerate(events) if line.split()[1] == "lock1")
    shots = [
        ("Campaign title", dos("intro", 2050), still("title")),
        ("Radar alert", dos("intro", 219), still("radar")),
        ("Mission briefing", dos("intro", 2400), still("briefing")),
        ("Instruments", frame(OUT / "v00/dos.vga", 0), still("opening")),
        ("Calculator", snapshot(OUT / "v00", 4, True), still("calculator")),
        (
            "Combination lock",
            frame(ROOT / "build/stations/v00/lock1.vga", 0),
            snapshot(OUT / "v00", lock_index, False),
        ),
        recovery("Voyager recovery", "v15", 310),
        ("Surface ship", dos("v15", 396), still("epilogue1")),
        recovery("Expert recovery", "e15", 561),
        recovery("Expert crane", "e15", 1112),
        recovery("Crew boarding", "e15", 1720),
        recovery("Recovery complete", "e15", 3430),
    ]
    out = Image.new("RGB", (1200, ((len(shots) + 1) // 2) * 242 + 12), "#081625")
    draw = ImageDraw.Draw(out)
    for i, (label, source, screen) in enumerate(shots):
        x, y = 12 + 600 * (i % 2), 10 + 242 * (i // 2)
        draw.text((x, y), f"{label}    /    DOS", fill="#78e6d4")
        draw.text((x + 336, y), "GBA", fill="#ffcc68")
        out.paste(source, (x, y + 20))
        out.paste(screen, (x + 336, y + 40))
    out.save(ARCHIVE / "screens.png")


if __name__ == "__main__":
    verify()
    gallery()
