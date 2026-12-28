"""Exercise every bank, all signal/difficulty combinations and recorded inputs."""

import csv
import subprocess
import tempfile
from pathlib import Path

from dos_controls import DATA, SLOTS, TESTS, packed_answer, questions

ROOT = TESTS.parent


def check():
    with (ROOT / "tools/first_voyage.csv").open() as stream:
        observed = {(row["run"], int(row["signal"])): (int(row["bank"]), int(row["row"]))
                    for row in csv.DictReader(stream)}
    assert set(SLOTS) == {f"{mode}{sector:02}" for mode in "ve" for sector in range(15)}
    examples = []
    for name, slots in SLOTS.items():
        expert, sector = name.startswith("e"), int(name[1:])
        delivery = 15*expert+sector
        examples.append(f"{delivery} 0 {slots[0]} {slots[1]} 0")
        for answer in questions(expert, sector):
            signal = int(answer["signal"])
            bank, row = observed[name, signal]
            examples.append(f"{delivery} {signal} {bank} {row} {packed_answer(answer['answer'])}")
    assert len(examples) == 111 + 30
    with tempfile.TemporaryDirectory(dir=ROOT / "build") as work:
        data = (DATA / "station_dials.bin").read_bytes()
        source = Path(work) / "dials.cpp"
        source.write_text("extern const unsigned char station_dials_bin[] = {" +
                          ",".join(map(str, data)) + "};\n")
        exe = Path(work) / "education"
        subprocess.run(["c++", "-std=c++17", "-I", ROOT / "build", "-I", ROOT / "src",
                        TESTS / "education.cpp", ROOT / "src/calculator.cpp", source, "-o", exe], check=True)
        subprocess.run([exe], input="\n".join(examples), text=True, check=True)
        print(f"Checked {len(examples)-len(SLOTS)} answers and {len(SLOTS)} paired stations.")


if __name__ == "__main__":
    check()
