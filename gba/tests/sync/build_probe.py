"""Build a private, headless DOSBox 0.74-3 with observation hooks for ON.EXE."""

import argparse
import shutil
import subprocess
import tarfile
import tempfile
from hashlib import sha256
from pathlib import Path

from scenarios import HERE, OUT

SOURCE = "c0d13dd7ed2ed363b68de615475781e891cd582e8162b5c3669137502222260a"


def build(archive, jobs, *, panels=False):
    if sha256(archive.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Expected the DOSBox 0.74-3 upstream source tarball")
    OUT.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        with tarfile.open(archive) as tar:
            tar.extractall(tmp, filter="data")
        tree = Path(tmp) / "dosbox-0.74-3"
        src = tree / "src"

        def edit(file, before, after):
            p = src / file
            s = p.read_text("latin1")
            assert s.count(before) == 1, (file, before)
            p.write_text(s.replace(before, after), "latin1")

        if panels:
            # Asset extraction chooses specific rows. Never use this executable
            # for the independent DOS gameplay comparisons.
            shutil.copy(HERE / "dos_probe.cpp", src / "observer.inc")
            shutil.copy(HERE / "panel_probe.cpp", src / "probe.cpp")
        else:
            shutil.copy(HERE / "dos_probe.cpp", src / "probe.cpp")
        edit("Makefile.in", "am_dosbox_OBJECTS = dosbox.", "am_dosbox_OBJECTS = probe.o dosbox.")
        edit(
            "cpu/core_normal.cpp",
            "Bits CPU_Core_Normal_Run(void) {",
            "extern void compare_cpu(unsigned, unsigned);\nBits CPU_Core_Normal_Run(void) {",
        )
        edit(
            "cpu/core_normal.cpp",
            "\t\tLOADIP;\n\t\tcore.opcode_index=",
            """
        if ((reg_ip & 15) == 12 || (reg_ip & 15) == 11 || (reg_ip & 15) == 2 ||
            (reg_ip & 15) == 10)
            compare_cpu(SegPhys(cs)+reg_ip, SegPhys(ds));
        LOADIP;
        core.opcode_index=""",
        )
        edit(
            "dosbox.cpp",
            "TIMER_AddTick();",
            """TIMER_AddTick();
                extern void compare_timer();
                compare_timer();""",
        )
        # Run the existing fast-forward path. Guest cycles per ms stay fixed.
        edit("dosbox.cpp", "if (GCC_UNLIKELY(ticksLocked)) {", "if (true) {")
        edit("hardware/mixer.cpp", "if (CaptureState & (CAPTURE_WAVE|CAPTURE_VIDEO)) {", "{")
        edit(
            "hardware/mixer.cpp",
            "CAPTURE_AddWave( mixer.freq, added, (Bit16s*)convert );",
            "extern void compare_audio(const void*, unsigned); compare_audio(convert,added);",
        )

        with (OUT / "build.log").open("w") as log:
            for cmd in (
                [
                    "./configure",
                    "--disable-dynamic-x86",
                    "--disable-dynrec",
                    "--disable-opengl",
                    "--disable-sdltest",
                    "CXXFLAGS=-O2 -std=gnu++11 -include cstdint -include limits",
                ],
                ["make", f"-j{jobs}"],
            ):
                subprocess.run(cmd, cwd=tree, stdout=log, stderr=subprocess.STDOUT, check=True)
        shutil.copy2(src / "dosbox", OUT / ("dosbox-panels" if panels else "dosbox-probe"))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("-j", type=int, default=4)
    parser.add_argument("--panels", action="store_true", help="build the separate instrument importer")
    args = parser.parse_args()
    build(args.archive, args.j, panels=args.panels)
