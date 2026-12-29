"""Extract DOS help, onboarding and story cues for the handheld reader."""

import json
import textwrap

from education import ROOT, program
from inspect_dos import DOS, blocks, load_dos, require
from transmissions import lines


def clean(text):
    return " ".join(text.split())


def paginate(text, height):
    result = lines(clean(text), 204)
    require(" ".join(result) == clean(text), "incomplete reader text")
    require(len(result) <= height, f"reader overflow {len(result)}: {text}")
    require(all(32 <= ord(c) <= 126 for c in clean(text)), "unmapped DOS key")
    return "\n".join(result)


def readers(puzzles):
    def records(bank, tag):
        result = []
        for r in blocks(puzzles[bank], 2):
            require(r[:2] == tag and r[-1] == 0, "unrecognized help record")
            result.append(clean(r[2:-1].decode("ascii")))
        return result

    # Keep the tutorial order of NEP002 record 2. Preserve the explanations
    # and replace only the instructions that refer to DOS input devices.
    tips = records(2, b"N\0")
    require(len(tips) == 7, "missing new player messages")
    tips[0] = (
        "Use the D-pad to move the sub. Press A to fire ink pellets. "
        "In messages, press A at the gold triangle to continue."
    )
    tips[3] = tips[3].replace(
        "type in your answer",
        "enter your answer. Left and Right select a digit. Up and Down change it",
    ).replace("\x17\x18", "Start")
    tips[4] = (
        "Move with the D-pad and press A to use a key. Choose = to calculate. "
        "Use Frac to start a fraction and / between its numbers. "
        "B goes back. When Copy is shown, Start copies the answer. "
        "Check it, then press Start again to submit."
    )
    tips[5] += " Press B to read the message early."
    tips[6] = tips[6].split("To enter")[0] + (
        "Use Left and Right to select a digit. Use Up and Down to change it. "
        "The numerator (top number) comes before the slash. The denominator (bottom number) follows it."
    )
    titles = (
        "Moving the sub",
        "Oxygen and Zoom",
        "Data canisters",
        "Entering answers",
        "Using the calculator",
        "Incoming messages",
        "Fractions",
    )
    for name, text in zip(titles, tips, strict=True):
        yield name, paginate(text, 9)

    # The DOS help menu also covers the mission, zones, stations and logs.
    # Keyboard and calculator pages describe the controls actually available.
    help_text = records(0, b"H\0")
    for i, title in (
        (0, "The mission"),
        (1, "Sea creatures"),
        (4, "Zones and sectors"),
        (5, "Supply stations"),
        (6, "Math problems"),
        (7, "Station locks"),
        (8, "Flight log"),
    ):
        text = help_text[i].replace("\x17\x18", "B").replace("\x11\x12", "A or Start" if i == 7 else "A")
        yield title, paginate(text, 10)
    for title, text in (
        (
            "Dive controls",
            (
                "Select opens the cargo map. Press B there for your flight log. "
                "Start pauses the dive. From Pause, press Down for Settings or R to read this guide."
            ),
        ),
        (
            "Reviewing problems",
            (
                "Press L to reread the message. After a mistake, press A to retry or R to review "
                "the hint. On a worked solution, press B for the diagram when View is shown. Each wrong answer costs oxygen."
            ),
        ),
        (
            "Answer controls",
            (
                "Change digits with Up and Down. Move between them with Left and Right. "
                "Press A to change the sign when Sign is shown, or to toggle a ballast weight. Press Start to submit."
            ),
        ),
        (
            "Calculator keys",
            (
                "Press Select during a problem or lock. Use + to add, - to subtract, x to multiply "
                "and / to divide. Choose = for the result. Multiplication and division come first. "
                "Neg changes the sign. Del removes the last digit. "
                "When Copy appears, press Start to copy. Press Start again on the problem to submit."
            ),
        ),
        (
            "Calculator fractions",
            (
                "Enter the whole number first if there is one. Choose Frac, enter the numerator, "
                "choose / and enter the denominator. For example, enter 2 Frac 1 / 3 for two and "
                "one third. Use the point key to enter decimals."
            ),
        ),
        (
            "Calculator memory",
            (
                "Store saves the displayed number, replacing the previous one. Recall uses it again. "
                "Clear once erases the current entry. Clear twice cancels all operations. "
                "You can return to the diagram without losing memory. A retry clears it."
            ),
        ),
        (
            "Units",
            (
                "MPH means miles per hour. PSI means pounds per square inch. PPM means parts per million. "
                "A kJ is a kilojoule, a kg is a kilogram and a km is a kilometer."
            ),
        ),
    ):
        yield title, paginate(text, 10)


def script(puzzles):
    exe = program()
    question = exe[0x279A8:].split(b"\0", 1)[0].decode("ascii")
    message = exe[0x28341:].split(b"\0", 1)[0].decode("latin1")
    heading, body = message.split("\n")
    require("New Player Messages" in question and "magnetometer" in body, "unknown DOS edition")
    # The automatic station dispatch uses the first six 31-character
    # lines of the same pages written by mission_data.story.
    dispatches = [r[2:-1].decode("ascii") for r in blocks(puzzles[211], 2) if r.startswith(b"S\0")]
    require(len(dispatches) == 30, "missing station report")
    for dispatch in dispatches:
        wrapped = textwrap.wrap(clean(dispatch), 31)
        require(
            len(wrapped) <= 6 and " ".join(wrapped) == clean(dispatch), "station report exceeds console"
        )
    # No sector has more than eleven objects. Index 0 is never a failed dock.
    missing = [
        paginate(body.replace("\x80", str(n)).replace("\x81", "" if n == 1 else "s"), 5)
        for n in range(1, 12)
    ]
    return paginate(question, 4), heading, missing


def build(puzzles, path):
    question, heading, missing = script(puzzles)
    errors = [paginate(r[2:-1].decode("ascii").replace("\x0e", "/"), 7)
              for r in blocks(puzzles[5], 2) if r.startswith(b"S\0")]
    require(len(errors) == 3, "missing DOS calculator message")
    errors.append(paginate(
        "This number does not fit the answer boxes exactly. Your answer has not changed. "
        "Press A to keep calculating or B to return to the problem.", 7
    ))
    output = [
        "// Generated from the supplied DOS program and help records.",
        "namespace reef::reading {",
        "inline constexpr const char* question = " + json.dumps(question) + ";",
        "inline constexpr const char* heading = " + json.dumps(heading) + ";",
        "inline constexpr const char* missing[] = {",
    ]
    output += ["    " + json.dumps(text) + "," for text in missing]
    output += ["};", "inline constexpr const char* calculator_errors[] = {"]
    output += ["    " + json.dumps(text) + "," for text in errors]
    output += [
        "};",
        "struct Page { const char* title; const char* body; };",
        "inline constexpr Page guide[] = {",
    ]
    output += [
        "    {" + json.dumps(title) + ", " + json.dumps(body) + "}," for title, body in readers(puzzles)
    ]
    output += ["};", "}", ""]
    path.write_text("\n".join(output))


if __name__ == "__main__":
    build(load_dos(DOS)[2], ROOT / "generated/readers.h")
