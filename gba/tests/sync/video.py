"""Render a chaptered local comparison with two selectable emulator soundtracks."""

import json
import subprocess
import tempfile
from fractions import Fraction
from functools import cache
from hashlib import sha256
from pathlib import Path

from audio_sync import RATES, read_pcm
from capture import Capture
from PIL import Image, ImageDraw, ImageFont
from scenarios import KEYS, OUT, ROM, RUNS

RATE = Fraction(1193182, 98304)
SIZE = (1080, 540)
LIGHT, DIM, MINT, GOLD = "#edf6ff", "#a4bcd1", "#62edca", "#ffcd73"
DIRECTIONS = {
    "i": "Coast",
    "l": "Left",
    "r": "Right",
    "u": "Up",
    "d": "Down",
    "w": "Up-left",
    "e": "Up-right",
    "s": "Down-left",
    "c": "Down-right",
}
NOTES = {
    "motion": "Seven ticks up and eight right produce the same coast on both systems.",
    "brake": "Reversing thrust gives the same speed, position and turning pose.",
    "reef": "The left wall stops both subs at x = 28 on tick 30.",
    "edge": "Both cross on tick 56 and return on tick 81. Watch the first oxygen loss.",
    "tide": "Both enter the next room at y = -1 on tick 43 and turn with the current.",
    "hit": "Both lose oxygen on ticks 40 and 70. The same damage timer controls the flash.",
    "fish": "The puffer stops on tick 24. Both patrols resume 65 ticks later.",
    "burst": "Watch the second shot on tick 10 and the bow-on splash during the turn.",
    "dive": "Both pellets drop 3 pixels for every 12 across and burst against the reef.",
    "port": "Watch the launch point and direction change as the sub turns left.",
    "salvo": "The second pellet passes the puffer while its ink reaction is running.",
    "clean": "Switch audio tracks to compare the music. Watch the clam in the lower right.",
    "v00": "The sub picks up debris on ticks 9 and 67. Watch the counter above each view.",
    "v01": "The first shot lands on tick 18. The sub leaves the puffer behind on tick 56.",
    "v02": "An early pickup on tick 6, then a shot hits the vent on tick 19.",
    "v03": "Watch the ray at the dock and the ink clouds in rooms 2 and 3.",
    "v04": "After the eel, the Snapper swims into view in room 2.",
    "v05": "Watch the Snapper turn and open its jaws to their full width on tick 87.",
    "v06": "Two hits cost oxygen. The second comes just after a pickup in room 2.",
    "v07": "The vents in room 2 keep moving as the sub takes a piece on tick 81.",
    "v08": "The sub doubles back on tick 87 and collects the piece on tick 100.",
    "v09": "Watch how the plants overlap the sub as it leaves the first room.",
    "v10": "The route passes through three rooms without firing a shot.",
    "v11": "The first shot hits a stalk. Look for the eel in room 2.",
    "v12": "From the eel to the puffer, then a pickup on tick 83.",
    "v13": "The ray stops on tick 18. Its patrol resumes on tick 83.",
    "v14": "Watch the two pickups on ticks 29 and 99, one in each of the first two rooms.",
    "v15": "The sub climbs to the surface, then dives between the two mutants in room 4.",
    "e00": "Watch the projectile in room 2 and the pickup that follows the ink hit.",
    "e01": "The first hit costs oxygen. The second lands during protection.",
    "e02": "The eel hits on tick 33. Watch the hull flash fade as the sub turns.",
    "e03": "The Snapper hits on tick 96. Watch its jaws open over the flashing hull.",
    "e04": "A short pass by the vent.",
    "e05": "The Lanternfish stays in its ink reaction from tick 31 through tick 95.",
    "e06": "The shot lands in room 1. The sub crosses the next room in 18 ticks.",
    "e07": "Currents carry the sub through rooms 1, 2, 4 and 6.",
    "e08": "Two contacts in room 2 cost just one oxygen bar.",
    "e09": "Watch the tips of the swaying fronds as the hull passes behind them.",
    "e10": "A hit in the shallows on tick 31.",
    "e11": "The sub fires on both sides of the crossing and picks up a piece on tick 60.",
    "e12": "The first piece comes aboard on tick 38. The ink hits on tick 61.",
    "e13": "The puffer takes two hits, one on each side of the pickup.",
    "e14": "Watch the vents at the dock and the rightward current in room 3.",
    "e15": "The blinking marker at the dock stays behind. The target is in room 11.",
}
assert DIRECTIONS.keys() == KEYS.keys() and NOTES.keys() == RUNS.keys()


def caption(name, tick):
    if name == "v15" and tick >= 76:
        return "The sub touches Substance X on tick 108. The container vanishes one tick later."
    if name == "e15":
        if tick >= 375:
            return "The controls go neutral. The beam catches the sub on tick 401 and pulls it in."
        if tick >= 310:
            return "Out of ink. The sub threads between the last two groups of sharks."
        if tick >= 220:
            return "Seven hits on one shark in room 7. A new hit can land as soon as it recovers."
        if tick >= 35:
            return "Each shark freezes for three ticks, then four ink frames play before it swims again."
    return NOTES[name]


def status(name, row):
    if name in ("v15", "e15"):
        target = "Substance X" if name == "v15" else "Artifact"
        return target + (" secured" if row.flags & 0x8000 else " pending")
    return f"Cargo {row.cargo.bit_count():02}    Active shots {row.shots.bit_count()}"


@cache
def font(size, family="IBM Plex Sans:style=SemiBold"):
    filename = subprocess.check_output(["fc-match", "-f", "%{file}", family], text=True)
    return ImageFont.truetype(filename, size)


def render(index, name, c):
    title, script = RUNS[name]
    base = Image.new("RGB", SIZE, "#091625")
    draw = ImageDraw.Draw(base)
    mono = "IBM Plex Mono"
    draw.text((40, 20), f"{index:02} / {len(RUNS)}", MINT, font(19, mono))
    draw.text((150, 13), title, LIGHT, font(30))
    for x, color, heading in ((40, MINT, "DOS   /   DOSBox"), (560, GOLD, "GBA   /   mGBA")):
        draw.rectangle((x, 70, x + 4, 87), color)
        draw.text((x + 14, 66), heading, color, font(18))
        draw.rectangle((x - 1, 99, x + 480, 388), outline="#416078")
    draw.rectangle((40, 464, 1039, 465), fill="#243c50")
    for t, (a, b) in enumerate(c.frames()):
        img = base.copy()
        draw = ImageDraw.Draw(img)
        draw.text((40, 482), caption(name, t), LIGHT, font(21))
        ch = script[t - 1] if t else "i"
        label = DIRECTIONS[ch.lower()]
        if ch.isupper():
            label = "Fire" if ch == "I" else label + " + Fire"
        draw.text(
            (1040, 32),
            f"Tick {t:03}   /   {label if t else 'Ready'}",
            LIGHT,
            font(20, mono),
            anchor="rm",
        )
        draw.rectangle((40, 54, 1039, 55), "#243c50")
        draw.rectangle((40, 54, 40 + round(999 * t / len(script)), 55), MINT)
        for x, view, r, origin in ((40, a, c.dos[t], 0), (560, b, c.gba[t], c.origin)):
            draw.text((x + 480, 78), status(name, r), DIM, font(16, mono), anchor="rm")
            img.paste(view.resize((480, 288), Image.Resampling.NEAREST), (x, 100))
            draw.text(
                (x, 398),
                f"Room {r.room - origin + 1:02}    X {r.x:3}   Y {r.y:3}    O2 {r.oxygen}   Ink {r.ink:2}",
                LIGHT,
                font(18, mono),
            )
            draw.text(
                (x, 428),
                f"Velocity {r.vx:+3} {r.vy:+3}   Frame {r.frame}   Grace {r.grace:2}",
                DIM,
                font(17, mono),
            )
        yield img


def streams(work):
    # Keep the native audio clock within each clip. Trim or zero-pad the
    # tail to the rounded chapter boundary without stretching any sound.
    files = []
    for system, hz in RATES.items():
        path = work / (system + ".raw")
        files.extend(["-f", "s16le", "-ar", str(hz), "-ac", "1", "-i", path])
        with path.open("wb") as output:
            total = 0
            for name in RUNS:
                c = Capture(name)
                start = getattr(c, system)[0].sample
                total += len(c.dos)
                length = round(total * hz / RATE) - output.tell() // 2
                pcm = read_pcm(c.path, system)[start : start + length]
                assert 0 <= length - len(pcm) < hz // 5
                output.write(pcm.tobytes().ljust(length * 2, b"\0"))
    chapters = work / "chapters.txt"
    total = 0
    with chapters.open("w") as file:
        file.write(";FFMETADATA1\ntitle=Operation Neptune   /   DOS and GBA\n")
        for title, script in RUNS.values():
            start = total
            total += len(script) + 1
            file.write(
                f"[CHAPTER]\nTIMEBASE={1 / RATE}\nSTART={start}\nEND={total}\ntitle={title}\n"
            )
    return files + ["-f", "ffmetadata", "-i", chapters]


def main():
    report = json.loads((OUT / "results.json").read_text())
    assert (
        report["rom"]
        == (OUT / "rom.sha256").read_text().strip()
        == sha256(ROM.read_bytes()).hexdigest()
    )
    assert list(report["runs"]) == list(RUNS), "Run compare.py before rendering"
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        work = Path(tmp)
        movie = work / "comparison.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{SIZE[0]}x{SIZE[1]}",
            "-framerate",
            str(RATE),
            "-i",
            "pipe:0",
            *streams(work),
            "-map",
            "0:v",
            "-map",
            "1:a",
            "-map",
            "2:a",
            "-map_chapters",
            "3",
            "-map_metadata",
            "3",
            "-c:v",
            "libx264",
            "-threads",
            "4",
            "-crf",
            "14",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "96k",
            "-disposition:a:0",
            "default",
            "-disposition:a:1",
            "0",
            "-metadata:s:a:0",
            "handler_name=DOSBox (DOS)",
            "-metadata:s:a:1",
            "handler_name=mGBA (GBA)",
            "-movflags",
            "+faststart",
            movie,
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ffmpeg:
            with ffmpeg.stdin:
                for index, name in enumerate(RUNS, 1):
                    for image in render(index, name, Capture(name)):
                        ffmpeg.stdin.write(image.tobytes())
            if ffmpeg.wait():
                raise RuntimeError("Video encoding failed")
        movie.replace(OUT / movie.name)


if __name__ == "__main__":
    main()
