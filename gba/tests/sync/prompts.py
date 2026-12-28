"""Index the actual ship and canister screens for a question-by-question review."""

import csv
import json
from hashlib import sha256

from PIL import Image
from scenarios import ROM, RUNS
from voyage import OUT
from voyage_video import snapshot


def main():
    report = json.loads((OUT / "results.json").read_text())
    assert report["rom"] == sha256(ROM.read_bytes()).hexdigest()
    gallery = OUT / "prompts"
    gallery.mkdir(exist_ok=True)
    count = 0
    with (OUT / "prompts.csv").open("w", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(
            [
                "run",
                "stage",
                "room",
                "tick",
                "kind",
                "signal",
                "DOS key sequence",
                "GBA submitted number",
                "paired screen",
            ]
        )
        for name, run in report["runs"].items():
            if name == "rescue":  # Same ship question as the main Dragon Reef 1 replay.
                continue
            folder = OUT / name
            assert (folder / "rom.sha256").read_text().strip() == report["rom"]
            dos = [line.split() for line in (folder / "dos.events").read_text().splitlines()]
            for j, e in enumerate(run["events"]):
                if e["tag"] not in ("ship", "canister"):
                    continue
                tick = e["tick"]
                next_event = run["events"][j + 1]
                assert next_event["tag"] == "answer" and next_event["tick"] == tick
                # Some DOS questions use arrows or a fraction key. Keep the literal
                # key sequence so a calculator operation never becomes a numeric answer.
                choices = [
                    (i, row[4])
                    for i, row in enumerate(dos)
                    if int(row[0]) == tick
                    and row[1] in ("ship", "search", "canister", "answer")
                    and row[4].strip("e")
                ]
                if not choices:
                    choices = [(i, row[4]) for i, row in enumerate(dos) if int(row[0]) == tick]
                assert run["events"][j-1]["tag"] == "transmission"
                shot = Image.new("RGB", (832, 200), "#091625")
                shot.paste(snapshot(folder, choices[0][0], True))
                shot.paste(snapshot(folder, j-1, False), (336, 20))
                shot.paste(snapshot(folder, j, False), (592, 20))
                path = gallery / f"{name}-{tick}.png"
                shot.resize((1664, 400), Image.Resampling.NEAREST).save(path)
                writer.writerow(
                    [
                        name,
                        RUNS[name][0],
                        e["room"] % 12 + 1,
                        tick,
                        e["tag"],
                        e["question"],
                        " ".join(keys for _, keys in choices),
                        next_event["submitted"],
                        str(path.relative_to(OUT)),
                    ]
                )
                count += 1
    print(f"Indexed {count} prompts in {OUT / 'prompts.csv'}")


if __name__ == "__main__":
    main()
