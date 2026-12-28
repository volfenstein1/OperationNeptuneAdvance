"""Export educational coverage from a full voyage report and completed station runs."""

import argparse
import csv
import json
from hashlib import sha256
from pathlib import Path

from scenarios import ROM, dos_code
from stations import STATIONS, verify
from voyage import OUT
from capture import DOS


def export(report, directory, station_root):
    digest = report["rom"]
    assert digest == sha256(ROM.read_bytes()).hexdigest()
    names = [f"{mode}{sector:02}" for mode in "ve" for sector in range(15)]
    runs = report["runs"]
    assert set(runs) == set(names + ["rescue"])
    assert all(not run["issues"] for run in runs.values())
    directory.mkdir(parents=True, exist_ok=True)
    with (directory / "education.csv").open("w", newline="") as stream:
        writer = csv.writer(stream)
        writer.writerow(["Run", "Paired swimming frames", "Swimming differences", "Ship prompts",
                         "Canisters", "Answers accepted", "ROM SHA-256"])
        for name in names + ["rescue"]:
            run = runs[name]
            tags = [e["tag"] for e in run["events"]]
            assert tags.count("answer") == tags.count("ship") + tags.count("canister")
            writer.writerow([name, run["pairs"], len(run["issues"]), tags.count("ship"),
                             tags.count("canister"), tags.count("answer"), digest])

    with (directory / "stations.csv").open("w", newline="") as stream, \
         (directory / "selections.csv").open("w", newline="") as prompts:
        writer = csv.writer(stream)
        cards = csv.writer(prompts)
        cards.writerow(["Run", "Tick", "Signal", "Difficulty", "DOS bank", "DOS row",
                        "GBA bank", "GBA row", "Submitted answer", "ROM SHA-256"])
        writer.writerow(["Run", "DOS difficulty", "DOS row", "DOS lock 1", "DOS lock 2",
                         "DOS next sector ID", "GBA lock 1", "GBA lock 2", "GBA next sector ID",
                         "Launch X", "Launch Y", "Oxygen", "Ink", "Cargo", "ROM SHA-256"])
        for name in names:
            events = runs[name]["events"]
            gba = [e["dial"] for e in events if e["tag"] in ("lock1", "lock2")]
            folder = station_root / name
            data = verify(name, folder)
            assert list(data[2:4]) == gba
            launch = events[-1]
            assert launch["tag"] == "departure"
            code = dos_code(name[0] + f"{launch['dive']:02}")
            assert code == data[-1]
            last = DOS(*map(int, (folder / "dos.log").read_text().splitlines()[-1].split()))
            state = [launch[k] for k in ("x", "y", "oxygen", "ink", "cargo")]
            assert state == [last.x, last.y, last.oxygen, last.ink, last.cargo]
            writer.writerow([name, *data, *gba, code, *state, digest])

            draws = [line.split() for line in (folder / "lessons.log").read_text().splitlines()
                     if " lesson " in line]
            answers = [e for e in events if e["tag"] == "answer"]
            for e, draw in zip(answers, draws[:-1], strict=True):
                level, topic = divmod(int(draw[3]), 256)
                bank, row = 40+topic*4+level, int(draw[4])
                assert (e["tick"], e["bank"], e["row"]) == (int(draw[0]), bank, row)
                cards.writerow([name, e["tick"], e["question"], level, bank, row, e["bank"],
                                e["row"], e["submitted"], digest])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, default=OUT / "results.json")
    parser.add_argument("--stations", type=Path, default=STATIONS)
    parser.add_argument("--output", type=Path, default=OUT)
    args = parser.parse_args()
    export(json.loads(args.report.read_text()), args.output, args.stations)
