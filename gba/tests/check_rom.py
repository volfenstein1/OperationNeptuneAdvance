"""Run deterministic controller input on a fresh in-memory mGBA cartridge."""
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from pathlib import Path

from check_files import FRESH
from check_files import run as file_menu
from check_saves import SIZE, question_seed
from check_saves import build as build_replay
from PIL import Image, ImageChops
from varied import seeded_route

ROOT = Path(__file__).resolve().parents[1]
TESTS = ROOT / "tests"
# on_015.png, cropped to DOS [8,248) x [16,160), RGB channels truncated to 5 bits.
OPENING = "336efca26a62eb91217c28039fbb1a87a0dc6c23289a953a933593e0bcdd776c"


def dos_sprites(frames):
    # Compare opaque pixels directly with the DOS records, independently of
    # sprite sheet padding, hardware splitting, and the generated palette.
    sys.path.insert(0, str(ROOT / "tools"))
    from check_dos_vga import check_palette, samples
    from inspect_dos import DOS, blocks, load_dos

    common, game, puzzles = load_dos(DOS)
    colors = bytes(c >> 3 for c in check_palette(DOS))
    cases = (
        (26, "turn1", 1, False, 38, 51, 618), (26, "turn2", 0, False, 36, 51, 431),
        (26, "turn3", 1, True, 36, 51, 618), (26, "turn4", 2, True, 36, 51, 756),
        (36, "item6_8", 2, False, 42, 66, 494), (36, "room67", 1, True, 144, 92, 466),
        (36, "lantern", 6, False, 148, 56, 860), (36, "room63", 8, True, 52, 45, 810),
        (55, "room75", 1, True, 12, 124, 341), (55, "room77", 3, False, 86, 43, 740),
        (74, "room123", 4, True, 126, 114, 460), (74, "item10_2", 5, False, 114, 108, 447),
        (93, "room167", 0, True, 146, 29, 632), (93, "room180", 5, False, 126, 42, 640),
        (216, "final4", 13, True, 26, 56, 697), (216, "source", 4, False, 84, 102, 441),
        (221, "expert_shark191", 5, True, 162, 65, 688),
        (221, "expert_shark191", 5, True, 60, 30, 688),
        (221, "expert_shark191", 7, False, 48, 100, 671),
        (221, "expert_beam", 1, False, 92, 100, 550),
        (221, "expert_beam", 2, False, 70, 59, 103),
    )
    for bank, name, index, flip, left, top, expected in cases:
        archive = common if bank == 26 else puzzles if bank in (216, 221) else game
        records = blocks(archive[bank], 2)
        pixels = frames[name].load()
        count = 0
        for x, y, color in samples(records[index], flip):
            actual = bytes(c >> 3 for c in pixels[left+x, top+y])
            assert actual == colors[3*color:3*color+3], (name, x, y)
            count += 1
        assert count == expected


def check_control_hints(frames):
    # A routine reader gets just the five-column triangle, even after a
    # full keypad or a different page has occupied the same sprite canvas.
    gold = (31, 26, 6)
    for name, x, y in (
        ("briefing", 211, 131), ("epilogue1", 211, 131),
        ("messageTransmission", 120, 131), ("recorded", 214, 132),
        ("log", 214, 132), ("log2", 214, 132), ("expert_dispatch", 214, 132),
    ):
        screen = frames[name].load()
        actual = {(i, j) for i in range(15, 224) for j in range(124, 141)
                  if tuple(c >> 3 for c in screen[i, j]) == gold}
        triangle = {(x-2+i, y+j) for i in range(5) for j in range(i-4, 5-i)}
        assert actual == triangle, name
    # Starting the timer needs an explicit A button instead. The navigation
    # labels under the settings and numeric editor should be gone.
    assert tuple(c >> 3 for c in frames["lock1Transmission"].getpixel((21, 125))) == gold
    assert frames["settings"].crop((16, 140, 174, 156)).getbbox() is None
    assert frames["message"].crop((80, 127, 110, 138)).getbbox() is None


def check_hud_locations(frames):
    sys.path.insert(0, str(TESTS / "sync"))
    from guidance_check import pixels

    def check(tag, label, number, left, digits):
        # Check the entire field, including the margins where an old glyph
        # or the edge of a message button might otherwise be left behind.
        expected = dict.fromkeys(pixels(label, left, 149, len(label) < 6), (10, 30, 31))
        expected.update(dict.fromkeys(pixels(str(number), digits, 149, True), (31, 31, 31)))
        screen = frames[tag].load()
        for y in range(146, 159):
            for x in range(50):
                actual = tuple(c >> 3 for c in screen[x, y])
                assert actual == expected.get((x, y), (0, 2, 9)), (tag, label, number, x, y)

    zones = (("REEF", 7, 37), ("TRENCH", 3, 41), ("RIDGE", 4, 39),
             ("FOREST", 3, 41), ("HAMMER", 3, 41))
    for sector in range(15):
        label, left, digits = zones[sector // 3]
        room = f"room{12 * sector + 3}"
        for tag in (room if sector else "opening", "expert_" + room):
            check(tag, label, sector % 3 + 1, left, digits)
    assert tuple(c >> 3 for c in frames["five"].getpixel((5, 147))) == (31, 26, 6)
    for tag in ("fiveb", "paused", "restart"):
        check(tag, "REEF", 1, 7, 37)
    check("source", "ROOM", 5, 7, 37)
    check("final7", "ROOM", 4, 7, 37)
    check("expert_beam", "ROOM", 11, 3, 33)


def main():
    build = ROOT / "build"
    pictures = build / "playthrough"
    pictures.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=build) as tmp:
        def run(*cmd, **kwargs):
            subprocess.run(cmd, cwd=tmp, check=True, **kwargs)

        run("c++", "-std=c++17", "-I", ROOT / "src", TESTS / "motion.cpp", "-o", "motion")
        run("./motion")
        run("c++", "-std=c++17", "-I", ROOT / "src", TESTS / "calculator.cpp",
            ROOT / "src/calculator.cpp", "-o", "calculator")
        run("./calculator")
        with open(Path(tmp) / "maps.cpp", "w") as out:
            for name in ("links", "room_grid", "salvage", "sectors", "programs", "shapes"):
                data = (ROOT / "generated" / "data" / (name + ".bin")).read_bytes()
                out.write(f"extern const unsigned char {name}_bin[] = {{")
                out.write(",".join(map(str, data)) + "};\n")
        run("c++", "-O2", "-std=c++17", "-I", ROOT / "src", "-I", build,
            TESTS / "sector.cpp", "maps.cpp", "-o", "sector")
        run("./sector")
        run("c++", "-O2", "-std=c++17", "-I", TESTS / "sram", "-I", ROOT / "src", "-I", build,
            TESTS / "saves.cpp", ROOT / "src/save_slots.cpp", "maps.cpp", "-o", "saves")
        run("./saves")
        run(sys.executable, "-B", TESTS / "check_saves.py")
        run(sys.executable, "-B", TESTS / "check_files.py")
        # The installed Linux libmgba exports directory support even though its
        # generated flags.h omits the define. mCore must use the same layout.
        run("cc", "-DENABLE_DIRECTORIES", TESTS / "playthrough.c", "-lmgba", "-o", "play")
        keys = dict(zip("ABSTRLUD-", (1, 2, 4, 8, 16, 32, 64, 128, 0)))

        keys.update(Q=512, W=256)  # L and R shoulder buttons.

        def play(script, expert=False, folder=None, initial=None):
            work = Path(tmp)
            if folder:
                work = work / folder
                work.mkdir()
            commands = []
            for line in script.splitlines():
                if not line.strip() or line.startswith("#"):
                    continue
                duration, buttons, *name = line.split()
                # After reset, open Files and confirm the last file, then
                # let the station or rescue panel settle before capturing.
                if buttons == "X":
                    assert int(duration) >= 44
                    commands.extend(("30 -1 -\n", "2 8 -\n", "10 0 -\n", "2 8 -\n"))
                    duration, buttons = int(duration)-44, "-"
                mask = -1 if buttons == "Z" else sum(keys[b] for b in buttons)
                filename = (("expert_" if expert else "")+name[0]+".rgb") if name else "-"
                commands.append(f"{duration} {mask} {filename}\n")
            args = [Path(tmp) / "play", ROOT / "OperationNeptuneAdvance.gba"]
            if initial is not None:
                assert len(initial) == 32
                (work / "start.sav").write_bytes(initial)
                args.append("start.sav")
            subprocess.run(args, cwd=work, check=True,
                           input="".join(commands), text=True, stdout=subprocess.DEVNULL)
            saves = {}
            for line in (work / "saves.txt").read_text().splitlines():
                name, *values = line.split()
                key = Path(name).stem.removeprefix("expert_")
                words = tuple(int(v, 16) for v in values)
                saves[key] = words[3:] if expert else words[:3]
                if expert and key in ("docked1", "victoryReload"):
                    assert words[0] == 0xA800E3FF  # Voyager is still docked.
            return saves

        # Isolate music, then effects, then mute both and power-cycle.
        def taps(buttons):
            return "".join(f"4 {btn}\n6 -\n" for btn in buttons)

        play("20 - menuAudio\n" + taps("TURAUURBDTT") + "440 - score\n" +
             taps("TDDRBT") + "60 - quiet\n" + taps("TDUULBT") +
             "20 -\n30 A shotOnly\n30 -\n" + taps("TDUURBT") +
             "30 A muted\n30 Z mutedTitle\n2 T\n10 -\n2 T\n100 - mutedReload\n" +
             taps("TDDLBT") + "100 - restoredMusic\n")
        levels = {}
        for line in (Path(tmp) / "levels.txt").read_text().splitlines():
            name, lo, hi = line.split()
            levels[Path(name).stem] = int(hi) - int(lo)
        for name in ("quiet", "muted", "mutedReload"):
            assert levels[name] == 0, (name, levels[name])
        for name in ("score", "shotOnly", "restoredMusic"):
            assert levels[name] > 1000, (name, levels[name])

        # Let the sub rise clear of the foreground plants before turning.
        # Pause, change both types of sound and steering, then check SRAM.
        play("""20 - dosTitle
2 T
10 - freshFiles
2 T
12 -
1 T
2 -
25 U
65 -
5 L turn1
5 L turn2
5 L turn3
5 L turn4
4 T paused
20 - frozen
4 D
6 - settings
4 R
6 - assisted
4 D
6 -
4 L
6 - noMusic
4 D
6 -
4 R
6 - noSound
4 D
6 - tips
4 D
6 - wrapDown
4 U
6 - wrapTips
4 U
6 - wrapUp
4 B
6 - backToPause
4 B
20 - returnTitle
30 Z savedTitle
4 QWS
6 - noShortcuts
2 T
10 - savedFiles
4 U
6 -
4 R
6 -
4 A
6 - persisted
4 U
6 - persistedTips
4 U
6 - persistedFX
4 B
6 -
4 D
6 -
2 T
6 -
4 T
6 - savedPause
4 D
6 - savedSettings
4 L
6 - switched
4 B
6 - dosPause
4 T
6 - resumed
""")
        # Start both games on erased SRAM, then use the actual seeds from
        # their first checkpoints to plan the answers after a power cycle.
        build_replay(Path(tmp))
        created = {}
        for mode in (False, True):
            blank = bytearray([255]*SIZE)
            blank[35] = 0xA0
            _, image, _ = file_menu(Path(tmp), blank, "TRAT" if mode else "TAT")
            seed = question_seed(image, 16*mode)
            assert image[16*mode:16*mode+12] == FRESH
            created[mode] = (image[:32], seed)
        print("Fresh Voyager and Expert question seeds", created[False][1], created[True][1])

        def native_run(mode):
            cart, seed = created[mode]
            start = "20 -\n2 T\n10 -\n" + ("3 R\n10 -\n" if mode else "")
            script = "".join(seeded_route(mode, n, seed) for n in range(16))
            return play(start + script, mode, f"dos-{mode}", cart)

        # The fixed Assisted tapes also exercise compatibility with the
        # unseeded Room 1 saves produced by RC4.
        legacy = FRESH + bytes(4)
        voyager = legacy + bytes([255])*16
        voyage = (TESTS / "voyage.txt").read_text()
        before_detour = voyage.split("# Recover the second item")[0]
        # Return from room 7, switch to the unused campaign and back, then reset.
        partial = play(before_detour + (TESTS / "missing.txt").read_text() + """
6 -
4 T
8 -
4 B
24 - resumeTitle
2 T
10 - resumeFiles
4 R
8 - freshExpert
4 L
8 - reselected
30 Z reloadTitle
2 T
10 - reloadFiles
""", initial=voyager)
        assert partial["missing"] == partial["midresume"] == partial["backtrack"]
        assert partial["missing"][0] == 0xA800A3BF  # No docking bit, slot 6 still missing.
        assert (partial["fire"][1] >> 8) & 255 == 20
        assert partial["fire"] == partial["resumeFiles"] == partial["reselected"] == partial["reloadFiles"]

        # Same journey without sector 2's ink shots. Oxygen runs out in room 9.
        first, second = voyage.split("# Sector 2.", 1)
        second = second.split("# Sector 3.")[0].split("\n", 1)[1]
        second = second.replace("RUA", "RU").replace("LDA", "LD").replace("RDA", "RD")
        rescue = play(first + second + "\n6 - empty\n60 X emptyReload\n5 T\n20 - rescued\n4 S reserve\n",
                      initial=voyager)
        assert rescue["empty"] == rescue["emptyReload"]
        assert rescue["empty"][0] == rescue["rescued"][0] == 0xA8012FF9
        assert rescue["empty"][1] & 255 == 10  # 2 reserves and zero active units.
        assert rescue["rescued"][1] & 255 == 9  # 1 reserve and four active units.

        intro = "20 - menu\n2 T\n10 - menuFiles\n4 U\n8 - introButton\n6 A radar\n4 -\n" + "4 A\n4 -\n"*5
        intro += "4 A\n12 - ship\n4 A\n8 - briefing\n4 T\n8 - replayDone\n4 D\n8 - backToFiles\n4 B\n8 - backToTitle\n"
        play(intro)
        # Carry a real Voyager save across the campaign switch.
        track = (TESTS / "expert.txt").read_text()
        # At the third Assisted Voyager lock, stop on 16 instead of 15
        # twice. L and R must preserve the dial and each oxygen penalty.
        lock = play(voyage.split("6 - lock3\n", 1)[0] + """36 - lockStart
2 A
6 - lockHint
2 Q
12 - lockAlert
2 A
5 - lockHintBack
2 A
5 - lockRetry
2 W
60 - lockHintAgain
2 W
5 - lockResumed
2 A
6 - lockSolution
2 W
6 - lockReview
2 A
5 - lockSteps
2 A
6 - lockAccepted
""", False, "lock-help", voyager)
        for name, remaining in (("lockStart", 3), ("lockHint", 2), ("lockRetry", 2),
                                ("lockSolution", 1), ("lockSteps", 1), ("lockAccepted", 1)):
            assert (lock[name][1] & 255) % 5 == remaining, (name, lock[name])
        # Each campaign owns its temporary save log, audio levels and screenshots.
        with ThreadPoolExecutor(max_workers=4) as pool:
            runs = [pool.submit(native_run, mode) for mode in (False, True)]
            assisted = pool.submit(play, voyage, False, "voyager", voyager)
            expert = play(first + "30 Z\n" + track, True, "expert", legacy*2)
            saves = assisted.result()
            native = [run.result() for run in runs]
        frames = {}
        # Full voyages supersede any opening snapshots from shorter detours.
        for file in sorted(Path(tmp).rglob("*.rgb"), key=lambda path: len(path.parts)):
            frame = Image.frombytes("RGB", (240, 160), file.read_bytes())
            frame.save(pictures / (file.stem + ".png"))
            frames[file.stem] = frame
        check_control_hints(frames)
        check_hud_locations(frames)
        assert frames["lockHint"] == frames["lockHintBack"] == frames["lockHintAgain"]
        assert frames["lockResumed"] == frames["lockRetry"]
        assert frames["lockSteps"] == frames["lockSolution"] != frames["lockReview"]
        assert frames["lockAccepted"] != frames["lockSolution"]
        assert frames["paused"] == frames["frozen"] != frames["assisted"]
        assert frames["assisted"] != frames["noMusic"] != frames["noSound"]
        assert frames["returnTitle"] == frames["savedTitle"] == frames["noShortcuts"]
        # The title is independent of progress. Only Files shows a checkpoint.
        assert frames["savedTitle"] == frames["dosTitle"] == frames["resumeTitle"] == frames["reloadTitle"]
        assert frames["resumeFiles"] == frames["reselected"] == frames["reloadFiles"]
        assert frames["introButton"] == frames["replayDone"] != frames["menuFiles"]
        assert frames["menuFiles"] == frames["backToFiles"] == frames["freshFiles"]
        first_file = (12, 32, 228, 58)
        fresh, initial, checkpoint = [frames[n].crop(first_file) for n in ("freshFiles", "savedFiles", "resumeFiles")]
        assert len({image.tobytes() for image in (fresh, initial, checkpoint)}) == 3
        assert frames["freshExpert"].crop(first_file) == fresh
        assert frames["freshExpert"] != frames["freshFiles"]
        assert frames["backToPause"] == frames["savedPause"] != frames["dosPause"]
        assert frames["wrapDown"] == frames["persisted"] == frames["savedSettings"]
        assert frames["tips"] == frames["wrapTips"] == frames["persistedTips"]
        assert frames["wrapUp"] == frames["noSound"] == frames["persistedFX"]
        assert frames["settings"] != frames["assisted"] != frames["switched"]
        assert frames["resumed"] != frames["switched"]
        assert frames["menu"] == frames["backToTitle"]
        assert len({frames[n].tobytes() for n in ("menu", "radar", "ship", "briefing")}) == 4
        counts = (9, 7, 10, 10, 11, 10, 9, 8, 9, 7, 7, 8, 9, 10, 9)
        for n, count in enumerate(counts):
            name = f"docked{n+1}"
            reload = f"reload{n+1}"
            data, supplies, check = expert[name]
            expected = 0xA8006000 | (n << 16) | ((n&3) << 11) | ((1 << count)-1)
            if n < 8:
                expected |= 0x8000
                assert not expert[f"alert{n+1}"][0] & 0x8000
                assert expert[f"recorded{n+1}"][0] & 0x8000
            assert data == expected, (name, hex(data))
            assert supplies >> 17 == n >> 2 and (supplies >> 8)&255 == 21
            assert data ^ supplies ^ check == 0xFFFFFFFF
            assert expert[name] == expert[reload]
            assert frames["expert_"+name] == frames["expert_"+reload]
        assert expert["victory"][0] == 0xA80FD800
        assert expert["boarding"] == expert["deck"] == expert["victory"]
        assert expert["victory"] == expert["victoryReload"]
        assert frames["expert_victory"] == frames["expert_victoryReload"]
        recovery = [frames["expert_" + tag] for tag in ("beam", "crane", "boarding", "deck", "victory")]
        assert len({image.crop((0, 0, 240, 144)).tobytes() for image in recovery}) == len(recovery)
        assert recovery[2].crop((0, 144, 240, 160)) != recovery[3].crop((0, 144, 240, 160))
        assert frames["expert_dispatch"] != frames["expert_docked1"]
        assert frames["expert_finalLog"] == frames["expert_latest"] == frames["expert_log15"]
        assert frames["expert_nextLog"] != frames["expert_latest"]
        assert expert["restart"][:2] == (0xA8100000, 0x150E)
        assert len({frames[n].tobytes() for n in
                    ("helicopter", "takeoff", "epilogue1", "epilogue2", "epilogue3", "victory")}) == 6
        assert frames["radar"].getpixel((0, 0)) == (0, 0, 0)
        dos_sprites(frames)
        crop = frames["opening"].crop((0, 0, 240, 144)).tobytes()
        assert sha256(bytes(c >> 3 for c in crop)).hexdigest() == OPENING
        deliveries = (0xA800E3FF, 0xA8016FFF, 0xA80270FF, 0xA803FFFF, 0xA804E3FF, 0xA805EBFF,
                      0xA806707F, 0xA8077BFF, 0xA80861FF, 0xA80969FF, 0xA80A77FF, 0xA80B79FF,
                      0xA80C63FF, 0xA80D68FF, 0xA80E71FF)
        for mode, results in enumerate(native):
            prefix = "expert_" if mode else ""
            for n in range(16):
                dock, reload = f"dosDock{n}", f"dosReload{n}"
                data, supplies, check = results[dock]
                if n == 15:
                    expected = 0xA80FD800
                elif mode:
                    expected = 0xA800E000 | (n << 16) | ((n&3) << 11) | ((1 << counts[n])-1)
                else:
                    expected = deliveries[n] | 0x8000
                assert data == expected, (prefix, dock, hex(data), hex(expected))
                assert data ^ supplies ^ check == 0xFFFFFFFF
                assert results[dock] == results[reload]
                assert frames[prefix+dock] == frames[prefix+reload], (prefix, dock)
        # Native steering routes include a pre-checkpoint rescue, three
        # checkpoint restores and a second life lost in Expert Hammerhead.
        for mode, sector, retry, data, supply in (
            (0, 4, 0, 0xA80403F0, 0x2110A),
            (0, 14, 0, 0xA80E31FC, 0x6110A),
            (1, 8, 0, 0xA80821FC, 0x4120A),
            (1, 14, 0, 0xA80E31FC, 0x60F0A),
            (1, 14, 1, 0xA80E31FE, 0x60E05),
        ):
            saved = native[mode][f"dosRescue{sector}_{retry}"]
            data |= 0x8000  # Ship messages already answered before the rescue.
            assert saved == (data, supply, 0xFFFFFFFF ^ data ^ supply), saved
        for n, expected in enumerate(deliveries, 1):
            name = "docked" if n == 1 else f"docked{n}"
            reload = f"reload{n}"
            assert frames[reload] == frames[name] and saves[reload] == saves[name]
            data, supply, check = saves[name]
            assert data == expected, (name, hex(data))
            assert supply >> 17 == (n-1) >> 2
            assert data ^ supply ^ check == 0xFFFFFFFF
            assert supply & 255 >= 14 and (supply >> 8) & 255 == 21
        assert frames["logs"] == frames["log3"] and frames["oldest"] == frames["log2"]
        # Revisiting the first log adds only the two header arrows.
        changes = ImageChops.difference(frames["log"], frames["prior"])
        assert changes.crop((0, 0, 120, 160)).getbbox() == (43, 12, 47, 19)
        assert changes.crop((120, 0, 240, 160)).getbbox() == (74, 12, 78, 19)
        assert frames["empty"] == frames["emptyReload"]
        assert frames["restart"].crop((0, 144, 240, 160)) == frames["opening"].crop((0, 144, 240, 160))
        assert saves["restart"][:2] == (0xA8100000, 0x150E)
        # The Assisted scripts open every canister and station, and a
        # selection of optional alerts. Revisit one after copying a result.
        assert frames["reread"] == frames["messageTransmission"]
        assert frames["copied"] == frames["copiedAgain"]
        header = (15, 7, 226, 25)
        expected = frames["reread"].crop(header)
        for name, picture in frames.items():
            if name.endswith("Transmission"):
                assert picture.crop(header) == expected, name
        assert frames["calculator"] != frames["sum"] and frames["message"] != frames["copied"]
        assert saves["calculator"] == saves["sum"] == saves["copied"] == saves["message"]
        assert saves["depleted15"] == saves["depletedReload15"]
        assert saves["depleted15"][:2] == (0xA80E31FE, 0x60D0A)
        assert frames["lostX"] == frames["lostReload"]
        assert saves["lostX"] == saves["lostReload"]
        assert saves["lostX"][:2] == (0xA80F1800, 0x6150A)
        assert saves["final1"][:2] == (0xA80F1800, 0x6150E)
        assert saves["source"][0] == 0xA80F9800
        assert saves["victory"] == saves["victoryReload"] and frames["victory"] == frames["victoryReload"]
        assert saves["victory"][:2] == (0xA80FD800, 0x6150E)
        assert frames["finalLog"] == frames["log15"]
        for n, page in enumerate((4, 3, 7, 1, 11, 2, 5, 12, 6, 9, 10, 8, 15, 14, 13), 1):
            title = "prior" if n == 1 else f"log{n}"
            assert frames[f"page{page}"] == frames[title]
        assert frames["logs6"] == frames["log6"]
        assert frames["firstPage"] == frames["log4"] and frames["lastPage"] == frames["log5"]
        assert saves["empty5"] == saves["emptyReload5"]
        assert frames["empty5"] == frames["emptyReload5"]
        assert saves["empty5"][0] == saves["room56r"][0] == 0xA804A3F2
        assert saves["empty5"][1] == 0x2110A and saves["room56r"][1] == 0x21109
        for n in range(4, 7):
            assert not saves[f"message{n}"][0] & 0x8000
            assert saves[f"recorded{n}"][0] & 0x8000
            assert frames[f"message{n}"] != frames[f"recorded{n}"]
        assert frames["message6"] != frames["sonarHint"]
        assert saves["sonarHint"][1] == saves["message6"][1]-1
        assert saves["dolphin"][1] == 0x150C and saves["nine"][1] == 0x1150E
        assert frames["message"] != frames["recorded"]
        assert frames["question"] != frames["hint"] != frames["log"]
        assert frames["dial1"] != frames["accepted"] != frames["dial2"]
        assert frames["missing"] != frames["dial1"]
        print("Both campaigns passed with DOS and assisted steering. 376 rooms, 718 exits, 640 actors, 275 pickups, "
              "30 deliveries, 60 locks, 12 ship topics, both endings, music, effects, saves and replay.")


if __name__ == "__main__":
    main()
