"""Check alternate questions after a second-voyage dock reload."""

from hashlib import sha256

from explanation_check import check_page, render
from monitor_check import verify_panel
from record import build_player, run_gba
from scenarios import ROOT, ROM
from transmission_check import check_text
from voyage import controls
from voyage_video import snapshot
from dos_controls import answer_keys
from explanations import explain, layout as guide_layout
from inspect_dos import DOS, load_dos
from instruments import indexed_panels
from question_banks import decode, rows
from transmissions import catalog, layout, resolve

# Independently evaluated DOS rows. Each example replaces a first-voyage
# question at the same signal with an alternative from its difficulty.
CASES = {
    "v02": (82, 27, 88, 5, "5"),     # -15 F plus 20
    "v06": (237, 32, 137, 1, "1315"), # 1900 minus 5 3/4 hours
    "e01": (60, 47, 66, 6, "2000"),   # 0.8 sec echo at 5000 ft per second
    "e14": (146, 58, 95, 8, "14"),   # -10 C in Fahrenheit
}


def replay(out, name):
    tick, signal, bank, row, answer = CASES[name]
    folder = out / name
    folder.mkdir(exist_ok=True)
    keys = controls(name, include_station=False)[0][:tick]
    for filename in ("request.bin", "keys.bin"):
        (folder / filename).write_bytes(keys)
    commands = [f"{tick} 6 0 -\n", f"{tick} 2 1 -\n", f"{tick} 6 0 question\n"]
    for button in answer_keys({"answer": answer, "panel": ""}):
        mask = {"L":32, "U":64, "D":128}[button]
        commands.extend([f"{tick} 3 {mask} -\n", f"{tick} 3 0 -\n"])
    commands.extend([f"{tick} 4 1 -\n", f"{tick} 4 0 recorded\n"])
    run_gba(name, out, keys, "".join(commands), voyage=1)
    initial, recorded = [line.split() for line in (folder/"gba.events").read_text().splitlines()]
    assert int(initial[6]) == 16+int(name[1:])
    assert [int(initial[i]) for i in (17,21,22)] == [signal,bank,row], initial
    assert (int(recorded[4]), int(recorded[15])) == (5,0), recorded
    assert recorded[7] == initial[7]
    print(f"{name} voyage 2 signal {signal} accepted {answer} from {bank}/{row}", flush=True)


def review(out, name, puzzles, messages, panels):
    tick, signal, bank, row, _ = CASES[name]
    folder = out / name
    folder.mkdir(exist_ok=True)
    keys = controls(name, include_station=False)[0][:tick]
    for filename in ("request.bin", "keys.bin"):
        (folder / filename).write_bytes(keys)
    # Submit zero, retry and reopen the same hint with R. The v06 route
    # reaches the question with two oxygen bars, so stop before a rescue.
    # Each row gives the button, captured screen, expected state and total
    # oxygen spent. Opening either reader must leave the retry untouched.
    presses = [(1, "question", 3, 0), (1, "hint", 16, 1), (1, "retry", 3, 1),
               (512, "prompt", 15, 1), (1, "return", 3, 1), (256, "reread", 16, 1),
               (1, "back", 3, 1)]
    if name != "v06":
        presses.extend([(1, "solution", 4, 2), (2, "diagram", 17, 2)])
    script = f"{tick} 6 0 message\n" + "".join(
        f"{tick} 2 {mask} -\n{tick} 6 0 {tag}\n" for mask, tag, _, _ in presses
    )
    run_gba(name, out, keys, script, voyage=1)
    events = [line.split() for line in (folder / "gba.events").read_text().splitlines()]
    assert int(events[0][4]) == 15
    for event, (_, tag, state, spent) in zip(events[1:], presses, strict=True):
        assert (event[1], int(event[4]), int(event[7])) == (tag, state, int(events[0][7]) - spent)
    assert all(tuple(map(int, (e[17], e[21], e[22]))) == (signal, bank, row) for e in events)
    pictures = {e[1]: snapshot(folder, i, False) for i, e in enumerate(events)}
    raw = list(rows(puzzles[bank]))[row]
    title, body, _ = layout(resolve(messages, bank, raw))
    for tag in ("message", "prompt"):
        check_text(pictures[tag], title, 35, (31, 26, 6), bold=True)
        check_text(pictures[tag], body, 56, (31, 31, 31))
    card, key = decode(bank, raw), (bank, row)
    for tag in ("question", "diagram"):
        if tag in pictures:
            verify_panel(pictures[tag], key, card, panels[key], tag == "diagram")
    # The retry replaces the gold caption with the oxygen penalty and
    # the R shortcut. The original numerical data stays on L.
    area = (0, 0, 160, 144)
    assert pictures["question"].crop(area).tobytes() == pictures["retry"].crop(area).tobytes()
    hint, solution = explain(messages, bank, raw)
    check_page(pictures["hint"], render(*guide_layout(hint, len(hint.splitlines())), True), name, "hint")
    assert pictures["reread"].tobytes() == pictures["hint"].tobytes()
    assert pictures["back"].tobytes() == pictures["return"].tobytes() == pictures["retry"].tobytes()
    if "solution" in pictures:
        check_page(pictures["solution"], render(*guide_layout(solution, 1), False), name, "solution")
    print(name, "verified repeat-voyage text and diagrams through", events[-1][1], flush=True)


if __name__ == "__main__":
    digest = sha256(ROM.read_bytes()).hexdigest()
    out = ROOT / "build/education/repeat"
    out.mkdir(exist_ok=True, parents=True)
    build_player(out)
    for name in CASES:
        replay(out, name)
    review_out = out / "review"
    review_out.mkdir(exist_ok=True)
    build_player(review_out)
    puzzles = load_dos(DOS)[2]
    messages = catalog(puzzles)
    selected = {(b, r) for _, _, b, r, _ in CASES.values()}
    panels = {k: (p, c) for _, k, p, c in indexed_panels(puzzles) if k in selected}
    for name in CASES:
        review(review_out, name, puzzles, messages, panels)
    assert sha256(ROM.read_bytes()).hexdigest() == digest
    (out / "rom.sha256").write_text(digest + "\n")
