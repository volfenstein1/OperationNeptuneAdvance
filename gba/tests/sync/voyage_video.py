"""Show the Dragon Reef 1 recordings side by side, with pauses for menu outcomes."""

import subprocess
from hashlib import sha256

from capture import Capture, program
from PIL import Image, ImageDraw
from scenarios import ROM
from video import DIM, GOLD, LIGHT, MINT, RATE, font
from voyage import OUT, check_events, controls

SIZE = (1360, 624)
MONO = "IBM Plex Mono"


def snapshot(folder, index, dos):
    if dos:
        raw = folder / ("dos.menus" if index is not None else "departure.vga")
        with raw.open("rb") as f:
            f.seek((index or 0) * 64000)
            image = Image.frombytes("P", (320, 200), f.read(64000))
        image.putpalette(bytes((v << 2) | (v >> 4) for v in program()[0x26B6C : 0x26B6C + 768]))
        return image.convert("RGB")
    with (folder / "gba.menus").open("rb") as f:
        f.seek(index * 240 * 160 * 4)
        return Image.frombytes("RGB", (240, 160), f.read(240 * 160 * 4), "raw", "RGBX")


def panel(a, b, tick, title, caption, rescue=False):
    canvas = Image.new("RGB", SIZE, "#091625")
    draw = ImageDraw.Draw(canvas)
    draw.text((28, 20), "DRAGON REEF   /   01", MINT, font(20, MONO))
    draw.text((345, 10), title, LIGHT, font(32))
    draw.text((1330, 30), f"Tick {tick:03}", LIGHT, font(23, MONO), anchor="rm")
    draw.rectangle((30, 61, 1329, 63), "#243c50")
    draw.rectangle((30, 61, 30 + round(1299 * tick / (490 if rescue else 694)), 63), MINT)
    for x, color, heading, image in (
        (350, MINT, "DOS   /   DOSBox", a),
        (1010, GOLD, "GBA   /   mGBA", b),
    ):
        draw.text((x, 92), heading, color, font(21), anchor="mm")
        w, h = image.width * 2, image.height * 2
        left, top = x - w // 2, 322 - h // 2
        draw.rectangle((left - 1, top - 1, left + w, top + h), outline="#416078")
        canvas.paste(image.resize((w, h), Image.Resampling.NEAREST), (left, top))
    draw.text((680, 565), caption, LIGHT, font(24), anchor="mm")
    note = (
        "Matched swimming ticks   /   240 × 144 playfields"
        if a.width == b.width == 240 and a.height == b.height
        else ("Full screens   /   Paused for comparison")
    )
    draw.text((680, 601), note, DIM, font(17, MONO), anchor="mm")
    return canvas.tobytes()


def frames(name):
    keys, script = controls(name)
    c = Capture(name, OUT, expected=keys)
    assert (c.path / "rom.sha256").read_text().strip() == sha256(ROM.read_bytes()).hexdigest()
    events = check_events(name, c.path, c.dos, script)
    indices = {(event["tick"], event["tag"]): i for i, event in enumerate(events)}
    rescue = name == "rescue"
    # The two probes observe their own UI at key events, independently of each other.
    menus = {
        418: [
            (4, "transmission", "Surface ship", "Read the alert before opening the instruments."),
            (4, "ship", "Sonar", "15 miles at 3 mph takes 5 hours."),
        ],
        506: [
            (7, "canister", "Data canister", "The missing number is 9."),
            (10, "log", "Flight log", "Both games open entry 1.04."),
        ],
        618: [(12, "ship", "Search grid", "24 of 100 squares have been searched. 76 remain.")],
        694: [
            (15, "lock1", "Supply station", "First lock     75 + 50 + 25 = 150"),
            (16, "accepted", "Supply station", "First number accepted."),
            (17, "lock2", "Supply station", "Second lock     50 + 75 + 75 = 200"),
            (18, "delivered", "Delivery", "All ten pieces delivered. Oxygen and ink replenished."),
            (
                None,
                "departure",
                "Dragon Reef 2",
                "Both launch at (64, 98) with four oxygen bars and 21 pellets.",
            ),
        ],
    }
    for t, ((a, b), d) in enumerate(zip(c.frames(), c.dos, strict=True)):
        if rescue and t < 403:
            continue
        caption = f"Room {d.room + 1}     /     Cargo {d.cargo.bit_count()} of 10     /     Oxygen {d.oxygen}     /     Ink {d.ink}"
        if rescue and t >= 474:
            caption = "Room 7 after rescue     /     Six pieces retained     /     Four oxygen bars     /     19 pellets"
        title = "Checkpoint replay" if rescue else "Voyager"
        view = panel(a, b, t, title, caption, rescue)
        yield view
        if rescue:
            if t in (403, 474, 490):
                yield from [view] * 18
            if t == 473:
                for tag, text in [("empty", "GBA oxygen depleted"), ("reloaded", "GBA save reloaded")]:
                    shot = panel(
                        a,
                        snapshot(c.path, indices[474, tag], False),
                        474,
                        text,
                        "DOS is held on the last swimming frame while the GBA restarts.",
                        True,
                    )
                    yield from [shot] * 24
        else:
            for i, tag, label, text in menus.get(t, []):
                shot = panel(
                    snapshot(c.path, i, True),
                    snapshot(c.path, indices[t, tag], False),
                    t + int(i is None),
                    label,
                    text,
                )
                yield from [shot] * 36


def main():
    target = OUT / "dragon-reef-1.mp4"
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1360x624",
        "-r",
        str(RATE),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-threads",
        "3",
        "-crf",
        "14",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        target,
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder, encoder.stdin:
        for name in ("v00", "rescue"):
            for frame in frames(name):
                encoder.stdin.write(frame)
    if encoder.returncode:
        raise SystemExit(encoder.returncode)
    print(target)


if __name__ == "__main__":
    main()
