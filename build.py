"""Build Operation Neptune Advance from an English DOS installation on Linux."""

import argparse
import os
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
from zipfile import BadZipFile, ZipFile

from gba.tests.sync.scenarios import EXE_HASH, monitor_references
from gba.tools.inspect_dos import DOS

GBA = Path(__file__).resolve().parent / "gba"
DEPS = GBA / ".deps"
FILES = ("ON.EXE", "NEP000.DAT", "NEP001.DAT", "NEP002.DAT")
BUTANO = "d09cd3552e54145194d6af3f4f6ef7293be5d0ce"
DOSBOX = "https://deb.debian.org/debian/pool/main/d/dosbox/dosbox_0.74-3.orig.tar.gz"


def read_game(source):
    def read(names, get):
        files = {}
        for name in names:
            key = Path(name).name.upper()
            if key in FILES:
                if key in files:
                    raise ValueError(f"Multiple copies of {key} in {source}. Use one DOS installation.")
                files[key] = get(name)
        missing = sorted(set(FILES) - files.keys())
        if missing:
            raise ValueError(f"Missing {', '.join(missing)} in {source}")
        if sha256(files["ON.EXE"]).hexdigest() != EXE_HASH:
            raise ValueError(
                "The importer requires the English DOS edition. Check ON.EXE against docs/build.md."
            )
        return files

    if source.is_dir():
        return read((f for f in source.iterdir() if f.is_file()), Path.read_bytes)
    with ZipFile(source) as archive:
        return read((name for name in archive.namelist() if not name.endswith("/")), archive.read)


def prepare_game(source):
    if not source and not DOS.exists():
        raise ValueError(
            "Pass the folder containing ON.EXE or its ZIP, e.g. python3 build.py ~/Games/Neptune"
        )
    game = read_game(source or DOS)
    if DOS.exists():
        if source and source.resolve() != DOS and read_game(DOS) != game:
            raise ValueError(
                f"Already using a different game in {DOS}. Keep the two builds in separate folders."
            )
        return
    # Only copy the four resources. Exclude save files and unrelated ZIP entries.
    with ZipFile(DOS, "x") as archive:
        for name, data in game.items():
            archive.writestr("DOS/" + name, data)


def run(*args):
    subprocess.run(args, cwd=GBA, check=True)


def install_butano(destination):
    # Check out the engine and common graphics without the sample projects.
    with tempfile.TemporaryDirectory(dir=DEPS) as temp:
        checkout = Path(temp) / "butano"
        run(
            "git",
            "clone",
            "--quiet",
            "--depth=1",
            "--filter=blob:none",
            "--sparse",
            "--branch=21.11.0",
            "https://github.com/GValiente/butano.git",
            checkout,
        )
        revision = subprocess.check_output(["git", "-C", checkout, "rev-parse", "HEAD"], text=True)
        if revision.strip() != BUTANO:
            raise ValueError("Unexpected revision for Butano 21.11.0. See docs/build.md.")
        run(
            "git",
            "-C",
            checkout,
            "sparse-checkout",
            "set",
            "butano",
            "common/include",
            "common/graphics",
            "licenses",
        )
        checkout.rename(destination)


def python_ready():
    check = "import sys; sys.path.insert(0, '.deps/opl'); import PIL, pyopl"
    return (
        subprocess.run(
            ["python3", "-c", check], cwd=GBA, stderr=subprocess.DEVNULL, check=False
        ).returncode
        == 0
    )


def setup_tools():
    local = DEPS / "devkitpro"
    default = local if local.is_dir() else Path("/opt/devkitpro")
    dkp = Path(os.environ.setdefault("DEVKITPRO", str(default)))
    arm = Path(os.environ.setdefault("DEVKITARM", str(dkp / "devkitARM")))
    tools = [
        arm / "bin/arm-none-eabi-g++",
        *(dkp / "tools/bin" / name for name in ("grit", "mmutil", "gbafix")),
    ]
    if not all(tool.is_file() for tool in tools):
        raise ValueError("Install devkitPro's gba-dev group or set DEVKITPRO. See docs/build.md.")
    butano = Path(os.environ.get("BUTANO_ROOT", DEPS / "butano")).resolve()
    if " " in str(GBA) or " " in str(butano):
        raise ValueError("Use checkout and Butano paths without spaces for the GBA makefiles.")
    DEPS.mkdir(exist_ok=True)
    if not butano.exists() and "BUTANO_ROOT" not in os.environ:
        print("Installing Butano 21.11.0 …", flush=True)
        install_butano(butano)
    if not (butano / "butano/butano.mak").is_file():
        raise ValueError(f"Expected a Butano checkout at {butano}")
    os.environ["BUTANO_ROOT"] = str(butano)
    # Existing installations can use the same local PyOPL directory as the Makefile.
    env = DEPS / "venv"
    if not (env / "bin/python3").is_file():
        if python_ready():
            return
        run(sys.executable, "-m", "venv", env)
    os.environ["PATH"] = str(env / "bin") + os.pathsep + os.environ["PATH"]
    if not python_ready():
        run("python3", "-m", "pip", "install", "Pillow==13.0.0", "PyOPL==2.0")


def prepare_art(jobs):
    art = GBA / "presentation"
    scenes = (
        "intro.bin",
        "v15.bin",
        "e15.bin",
        "ship.png",
        "station.png",
        "logo.png",
        "brief.png",
        "instrument_109_1.png",
    )
    have_scenes = all((art / name).is_file() for name in scenes)
    panel_archive = art / "instruments.xz"
    have_panels = panel_archive.is_file() and all(
        (art / f"instrument_{bank}_{row}.png").is_file() for bank, row in monitor_references()
    )
    if have_scenes and have_panels:
        return
    need_probe = not have_scenes or not panel_archive.is_file()
    if need_probe and (not hasattr(tarfile, "data_filter") or not shutil.which("sdl-config")):
        raise ValueError(
            "First build needs Python with tarfile extraction filters and SDL 1.2 development files. See docs/build.md."
        )

    def script(name, *args):
        print(f"Running {name} …", flush=True)
        run("python3", "-B", f"tests/sync/{name}.py", *args)

    def probe(binary, *flags):
        if (GBA / "build/comparison" / binary).is_file():
            return
        archive = DEPS / "dosbox_0.74-3.orig.tar.gz"
        if not archive.exists():
            with urlopen(DOSBOX, timeout=60) as response:
                data = response.read()
            archive.write_bytes(data)
        # build_probe verifies the source SHA-256 before extraction.
        script("build_probe", archive, "-j", jobs, *flags)

    print("Preparing DOS graphics locally. This one-time step can take a while.", flush=True)
    if not have_scenes:
        probe("dosbox-probe")
        run("python3", "-B", "tools/education.py")
        script("stations", "v00")
        script("scenes")
        script("import_scenes", "--first-build")
    if not have_panels:
        if not panel_archive.is_file():
            probe("dosbox-panels", "--panels")
        script("import_panels", "--first-build", "-j", jobs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("game", type=Path, nargs="?", help="DOS folder or ZIP, needed once")
    parser.add_argument("-j", type=int, default=min(4, os.cpu_count() or 1), help="parallel jobs")
    parser.add_argument("--name", default="OperationNeptuneAdvance", help="output name without .gba")
    args = parser.parse_args()
    if args.j < 1 or not re.fullmatch("[a-zA-Z0-9_-]+", args.name):
        parser.error(
            "Use a positive job count and only letters, digits, hyphens or underscores in the name."
        )
    try:
        prepare_game(args.game)
        setup_tools()
        prepare_art(str(args.j))
        run("make", f"-j{args.j}", f"TARGET={args.name}")
    except (BadZipFile, OSError, ValueError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Build stopped. {exc}\nSee docs/build.md for setup and troubleshooting.\n")
    print(f"Built {GBA / (args.name + '.gba')}")


if __name__ == "__main__":
    main()
