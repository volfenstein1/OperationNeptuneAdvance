"""Make a local listening copy with selectable DOSBox and mGBA tracks."""

from hashlib import sha256
import subprocess
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw

from audio_cues import DEST
from audio_report import rows
from audio_sync import RATES, read_pcm, sample_times
from scenarios import ROM
from video import font, MINT, GOLD, LIGHT, DIM

FPS = 25
WIDTH, HEIGHT = 960, 480


def chapters():
    for run, title, frames, caption in [
        (
            "fish",
            "Ink shot and impact",
            80,
            "Listen for the shot at 1.5 s and the impact about 0.4 s later.",
        ),
        (
            "tide",
            "Limestone Ridge · Room change",
            150,
            "Percussion joins the existing beat. The key changes on the next phrase.",
        ),
        (
            "v00",
            "Dragon Reef · First lock",
            130,
            "Four clicks mark each full step. The final button press ends the pattern.",
        ),
        (
            "v15",
            "Voyager · Surfacing",
            259,
            "The surface cue leads into the repeating flyover effect.",
        ),
        (
            "e15",
            "Expert · Artifact recovery",
            469,
            "New instruments enter near 6.4 s and 12.8 s.",
        ),
    ]:
        folder = DEST / run
        calls = rows(folder, "dos.sound")
        events = rows(folder, "gba.cues")
        if run in ("fish", "tide"):
            start = [sample_times(folder, system)[0] for system in RATES]
        elif run == "v00":
            clunk = [int(r[1]) for r in calls if r[3:5] == ["fx", "39"]][2]
            start = [
                next(
                    int(r[1])
                    for r in calls
                    if r[3:5] == ["fx", "38"] and int(r[1]) > clunk
                )
                - 4410,
                next(int(r[1]) for r in events if r[5] == "fx_38") - 3277,
            ]
        else:
            start = [
                next(int(r[1]) for r in calls if r[3:5] == ["play", "49"]),
                next(int(r[1]) for r in events if r[5].startswith("ending_")),
            ]
        yield folder, title, frames, caption, start


def panel(index, title, caption, clips, frames, digest):
    im = Image.new("RGB", (WIDTH, HEIGHT), "#091625")
    draw = ImageDraw.Draw(im)
    mono = "IBM Plex Mono"
    draw.text(
        (40, 25),
        f"OPERATION NEPTUNE    /    AUDIO    {index:02}  OF  05",
        MINT,
        font(16, mono),
    )
    draw.text((920, 25), digest[:8], DIM, font(16, mono), anchor="ra")
    draw.text((39, 53), title, LIGHT, font(32))
    draw.text((40, 101), caption, DIM, font(20))
    for j in range(0, frames // FPS + 1, 2 if frames > 250 else 1):
        x = 40 + round(j * FPS * 880 / frames)
        draw.line((x, 171, x, 374), "#243c50")
        draw.text((x, 390), f"{j}s", DIM, font(14, mono), anchor="mm")
    for i, (data, color, label) in enumerate(
        zip(clips, (MINT, GOLD), ("01   DOSBox", "02   mGBA"))
    ):
        mid = 211 + i * 119
        draw.text((40, mid - 70), label, color, font(17, mono))
        peak = max(map(abs, data))
        for x in range(880):
            chunk = data[x * len(data) // 880 : (x + 1) * len(data) // 880]
            draw.line(
                (
                    40 + x,
                    mid - round(42 * max(chunk) / peak),
                    40 + x,
                    mid - round(42 * min(chunk) / peak),
                ),
                color,
            )
    draw.line((40, 415, 920, 415), "#39536a")
    draw.text(
        (40, 433),
        "Switch audio tracks in your player. Each waveform is scaled to its own peak.",
        DIM,
        font(17),
    )
    return im


def main():
    digest = sha256(ROM.read_bytes()).hexdigest()
    assert (DEST / "rom.sha256").read_text().strip() == digest
    with tempfile.TemporaryDirectory(dir=DEST) as temp:
        tmp = Path(temp)
        inputs = []
        for system, rate in RATES.items():
            inputs += ["-f", "s16le", "-ar", str(rate), "-ac", "1", "-i", tmp / system]
        metadata = tmp / "chapters.txt"
        panels = []
        total = 0
        with metadata.open("w") as out:
            out.write(";FFMETADATA1\ntitle=Operation Neptune / Audio comparison\n")
            for i, (folder, title, frames, caption, starts) in enumerate(chapters(), 1):
                clips = []
                for (system, rate), start in zip(RATES.items(), starts):
                    with (tmp / system).open("ab") as track:
                        count = round((total + frames) * rate / FPS) - track.tell() // 2
                        clip = read_pcm(folder, system)[start : start + count]
                        assert len(clip) == count
                        track.write(clip.tobytes())
                        clips.append(clip)
                panels.append((panel(i, title, caption, clips, frames, digest), frames))
                out.write(
                    f"[CHAPTER]\nTIMEBASE=1/{FPS}\nSTART={total}\nEND={total+frames}\ntitle={title}\n"
                )
                total += frames
        movie = tmp / "listen.mp4"
        cmd = [
            "ffmpeg",
            "-v",
            "error",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            f"{WIDTH}x{HEIGHT}",
            "-framerate",
            str(FPS),
            "-i",
            "pipe:0",
            *inputs,
            "-f",
            "ffmetadata",
            "-i",
            metadata,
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
            "2",
            "-crf",
            "15",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-metadata:s:a:0",
            "handler_name=DOSBox (DOS)",
            "-metadata:s:a:1",
            "handler_name=mGBA (GBA)",
            "-disposition:a:0",
            "default",
            "-disposition:a:1",
            "0",
            "-movflags",
            "+faststart",
            movie,
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
            with process.stdin:
                for im, frames in panels:
                    for i in range(frames):
                        view = im.copy()
                        x = 40 + round(880 * i / frames)
                        ImageDraw.Draw(view).line((x, 169, x, 374), LIGHT, 2)
                        process.stdin.write(view.tobytes())
            assert process.wait() == 0
        movie.replace(DEST / movie.name)
        print(digest, total / FPS, "seconds, five chapters, two audio tracks")


if __name__ == "__main__":
    main()
