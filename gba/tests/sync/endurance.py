"""Run both campaigns in one mGBA process, then repeatedly return via the title."""

import subprocess

from performance import DIGEST, WORK, build, env
from scenarios import ROM

MASK = dict(zip("ABSTRLUD-QWZ", (1, 2, 4, 8, 16, 32, 64, 128, 0, 512, 256, -1), strict=True))


def addresses():
    stamp, values = (WORK / "probe.txt").read_text().splitlines()
    assert stamp == DIGEST
    return [int(v, 16) for v in values.split()]


def play(folder, script, seed=None, pcm=False):
    folder.mkdir(exist_ok=True, parents=True)
    (folder / "rom.sha256").write_text("incomplete")
    commands = []
    tags = {}
    video = 11
    for line in script.splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        length, buttons, *name = line.split()
        n = int(length)
        if buttons == "X":
            commands.extend(["30 -1 -", "2 8 -", "10 0 -", "2 8 -"])
            buttons = "-"
            n -= 44
        video += int(length)
        path = "-"
        if name:
            path = name[0] + ".rgb"
            tags[name[0]] = video
        commands.append(f"{n} {sum(MASK[b] for b in buttons)} {path}")
    (folder / "script").write_text("\n".join(commands) + "\n")
    args = [WORK / "session", ROM]
    if seed is not None:
        (folder / "seed").write_bytes(seed)
        args.append(folder / "seed")
    environment = env(addresses())
    if not pcm:
        environment.pop("NEPTUNE_MIXER", None)
    if pcm:
        environment["NEPTUNE_PCM"] = "1"
    with (folder / "script").open() as source:
        subprocess.run(
            args,
            env=environment,
            cwd=folder,
            stdin=source,
            stdout=subprocess.DEVNULL,
            check=True,
            timeout=900,
        )
    (folder / "tags").write_text("".join(f"{tag} {f}\n" for tag, f in tags.items()))
    (folder / "rom.sha256").write_text(DIGEST)
    return tags


def long_session():
    from dos_controls import route

    script = "20 -\n"
    for mode in (0, 1):
        script += "2 T\n10 -\n"
        if mode:
            script += "3 R\n"
        for sector in range(16):
            part = route(mode, sector).split("60 X")[0].replace("dos", f"p{mode}")
            script += part
            if sector in (4, 9, 14, 15):
                script += f"3 S\n28 -\n2 T\n10 -\n2 T\n30 - p{mode}Reload{sector}\n"
        script += f"2 T\n22 - new{mode}\n2 A\n24 - shot{mode}\n4 T\n10 -\n4 B\n32 - title{mode}\n"
    for i in range(100):
        script += f"2 T\n10 -\n3 R\n8 -\n2 T\n22 - dive{i}\n4 T\n10 - pause{i}\n4 B\n32 - back{i}\n"
    script += "35 Z\n2 T\n10 -\n2 T\n22 - cold\n"
    return script


if __name__ == "__main__":
    from check_saves import record

    build()
    # The reference inputs use the recorded questions on both campaigns.
    room_one = record(0xA8000000, 0x150E) + bytes(4)
    play(WORK / "endurance", long_session(), room_one * 2)
