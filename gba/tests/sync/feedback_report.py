"""Compare observed oxygen penalties and pair DOS/GBA hint and solution screens."""

import csv
from hashlib import sha256
from PIL import Image
from scenarios import ROOT, ROM
from voyage_video import snapshot
from feedback import CASES
from mistakes import BASE

# DOS clock offsets are relative to the interrupted swimming tick.
SCREENS = {
    "toxicity": ("help", [("hint",23201), ("second",34201)]),
    "distance": ("distance", [("hint",22111), ("second",33111)]),
    "sequence": ("sequence", [("hint",15321), ("second",26321)]),
    "ballast": ("ballast-help", [("hint",19721), ("second",33721)]),
    "lock": ("lock2", [("help",59941)]),
}


def compare():
    digest = sha256(ROM.read_bytes()).hexdigest()
    target = ROOT/"build/feedback"
    with (target/"penalties.csv").open("w", newline="") as output:
        writer = csv.writer(output)
        writer.writerow(["Case", "Run", "Tick", "Feedback", "Initial oxygen",
                         "DOS oxygen", "GBA oxygen", "Local screen", "ROM SHA-256"])
        for case, (test, frames) in SCREENS.items():
            name, tick, _ = CASES[case]
            dos = target / case
            gba = BASE / test / name
            assert (gba / "rom.sha256").read_text().strip() == digest
            logs = [line.split() for line in (dos / "feedback.log").read_text().splitlines()]
            samples = {int(row[1]): (i, int(row[3])) for i, row in enumerate(logs) if row[2] == "sample"}
            events = [line.split() for line in (gba / "gba.events").read_text().splitlines()]
            screens = {row[1]: (i, row) for i, row in enumerate(events) if int(row[0]) == tick}
            oxygen = int(screens["initial"][1][7])
            assert oxygen == samples[min(samples)][1]
            for step, (tag, delay) in enumerate(frames, 1):
                i, remaining = samples[delay]
                j, event = screens[tag]
                assert int(event[7]) == remaining == oxygen-step
                assert int(event[4]) == {"hint":16, "second":4, "help":10}[tag]
                image = Image.new("RGB", (576,200), "#091625")
                image.paste(snapshot(dos, i, True))
                image.paste(snapshot(gba, j, False), (336,20))
                path = target/f"{case}-{tag}.png"
                image.save(path)
                writer.writerow([case, name, tick, tag, oxygen, remaining, event[7], path.name, digest])
    print("Compared nine hint and assistance screens across five DOS recordings.")


if __name__ == "__main__":
    compare()
