"""Build the handheld assets from the player's copy of the Windows CD."""
import argparse
import json
import os
from pathlib import Path
import runpy
import shutil
import subprocess
import tempfile

from PIL import Image, ImageDraw

from disc import ARCHIVE, ROOT, Disc
from reef_rooms import draw_rooms

PROJECT = ROOT / "gba"
EXTRACTOR = ROOT / "operationneptune/tools/extract_assets.py"
codec = runpy.run_path(str(EXTRACTOR))
GFX = PROJECT / "graphics"
AUDIO = PROJECT / "audio"


def write_image(name, image, kind, **settings):
    image.save(GFX / (name + ".bmp"))
    config = {"type": kind, "compression": "auto", **settings}
    (GFX / (name + ".json")).write_text(json.dumps(config))


def prepare(disc, temp, font):
    def bank(name):
        path = temp / name
        path.write_bytes(disc.read("ONWINCD/" + name + ".DLL"))
        return codec["NEResourceExtractor"](path)

    def resource(bank, kind, number):
        data = bank.extract_by_type_id(kind, number | 0x8000)
        if data is None:
            raise ValueError(f"Missing resource {number} in {bank.path}")
        return data

    sprites = bank("NEP256")
    palette = resource(bank("NEP"), 0xff04, 900)[:768]

    def picture(source, number, transparent=False):
        w, h, pixels = codec["decompress_rund"](resource(source, 0xff01, number))
        indexed = Image.frombytes("P", (w, h), pixels)
        indexed.putpalette(palette)
        if transparent:
            indexed.info["transparency"] = 200
        return indexed.convert("RGBA")

    def sprite(name, ids, cell, pieces=1, rows=1):
        width, height = cell
        canvas = Image.new("RGB", (width * pieces, height * rows * len(ids)), "magenta")
        frames = [picture(sprites, rid, True) for rid in ids]
        # One shared crop keeps the animation anchored across all frames.
        bounds = [frame.getbbox() for frame in frames]
        crop = (min(b[0] for b in bounds), min(b[1] for b in bounds),
                max(b[2] for b in bounds), max(b[3] for b in bounds))
        for i, frame in enumerate(frames):
            frame = frame.crop(crop)
            if frame.width > canvas.width or frame.height > height * rows:
                raise ValueError(f"{name} exceeds its hardware sprite layout")
            xy = ((canvas.width-frame.width)//2, i*height*rows + (height*rows-frame.height)//2)
            canvas.paste(frame, xy, frame)
        colors = canvas.quantize(colors=16, dither=Image.Dither.NONE)
        bg = colors.getpixel(next((x, y) for y in range(canvas.height) for x in range(canvas.width)
                                  if canvas.getpixel((x, y)) == (255, 0, 255)))
        order = [bg] + [j for j in range(16) if j != bg]
        indexed = colors.remap_palette(order, bytes(colors.getpalette()))
        for part in range(pieces):
            piece = indexed.crop((part*width, 0, (part+1)*width, canvas.height))
            suffix = ("_left", "_right")[part] if pieces == 2 else ""
            write_image(name + suffix, piece, "sprite", height=height,
                        bpp_mode="bpp_4", compression="none")

    sprite("neptune", [1061, 1062], (64, 64), 2)
    sprite("puffer", [1170, 1171, 1172, 1173, 1174], (64, 64), 2)
    sprite("canister", [1980], (64, 64))
    sprite("pellet", [1559], (32, 32))

    draw_rooms(resource, picture, bank, sprites, PROJECT / "data")
    sprite("clam", [1164, 1165, 1166], (64, 64), 2)
    sprite("vent", [1167, 1168, 1169], (32, 64), 1, rows=2)
    sprite("jelly", [1318, 1319, 1320, 1321, 1322], (32, 64), 2, rows=2)
    sprite("sting", [1323], (8, 32))
    hud = Image.new("P", (32, 16), 1)
    hud.putpalette(bytes([255, 0, 255, 7, 27, 43] + [0]*42))
    write_image("hud_strip", hud, "sprite", bpp_mode="bpp_4")

    panel = Image.new("RGB", (256, 256), "#071b2b")
    draw = ImageDraw.Draw(panel)
    draw.rounded_rectangle((13, 54, 242, 201), radius=7, fill="#10354c", outline="#55cbbd", width=2)
    draw.line((24, 86, 230, 86), fill="#298695")
    draw.rectangle((30, 119, 225, 146), fill="#092536")
    # Keep color zero unused so the console is identical after a cold boot.
    indexed = panel.quantize(colors=15)
    panel_palette = indexed.getpalette()
    indexed = indexed.point([min(i + 1, 255) for i in range(256)])
    indexed.putpalette(bytes([0, 0, 0] + panel_palette[:765]))
    write_image("console", indexed, "regular_bg", bpp_mode="bpp_4")

    for suffix in ("bmp", "json"):
        shutil.copyfile(font / ("common_variable_8x8_font." + suffix),
                        GFX / ("common_variable_8x8_font." + suffix))

    # Graphics-only edits can reuse audio rendered from the same disc.
    if all(p.exists() and p.stat().st_mtime >= ARCHIVE.stat().st_mtime
           for p in (AUDIO / "ping.wav", AUDIO / "sector.wav")):
        return
    fx = resource(bank("NE0SOUND"), 0xff01, 8000)
    (AUDIO / "ping.wav").write_bytes(codec["raw_pcm_to_wav"](fx))
    midi = temp / "sector.mid"
    midi.write_bytes(disc.read("ONWINCD/SOUNDS/BSECT1.MID"))
    default_fonts = ["/usr/share/soundfonts/default.sf2", "/usr/share/sounds/sf2/FluidR3_GM.sf2",
                     "/usr/share/uzdoom/soundfonts/gzdoom.sf2"]
    soundfont = os.environ.get("SOUNDFONT") or next((p for p in default_fonts if Path(p).exists()), "")
    if not soundfont:
        raise SystemExit("Set SOUNDFONT to a General MIDI .sf2 file to render the sector cue")
    wav = temp / "sector.wav"
    subprocess.run(["fluidsynth", "-ni", "-F", str(wav), "-r", "22050", soundfont, str(midi)], check=True)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-t", "5",
                    "-af", "afade=t=out:st=4:d=1", "-ac", "1", "-ar", "11025",
                    "-c:a", "pcm_u8", str(AUDIO / "sector.wav")], check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("butano", type=Path, help="Butano repository root")
    args = parser.parse_args()
    font = args.butano / "common/graphics"
    GFX.mkdir(exist_ok=True)
    AUDIO.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory() as directory:
        prepare(Disc(ARCHIVE), Path(directory), font)
