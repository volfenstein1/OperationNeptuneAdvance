"""Observe DOS oxygen and hint screens following deliberately wrong input."""

import argparse
import os
import subprocess
import time
from concurrent.futures import ThreadPoolExecutor
from scenarios import ROOT, HERE, OUT
from stations import prepare
from voyage import controls

# Times in emulated milliseconds after the last completed swimming tick.
CASES = {
    "toxicity": ("v01", 172, {13201:"100e", 18201:"e", 25201:"200e", 29201:"e", 38201:"e"}),
    "distance": ("v02", 82, {12111:"10e", 17111:"e", 24111:"20e", 28111:"e", 37111:"e"}),
    "sequence": ("v00", 506, {5321:"1e", 10321:"e", 17321:"2e", 21321:"e", 30321:"e"}),
    "ballast": ("v02", 233, {10721:"ddddde", 15721:"e", 22721:"ddddde", 26721:"e", 35721:"e"}),
    "lock": ("v00", 694, {23941:"s", 30941:"e", 40941:"s", 48941:"e", 60941:"e"}),
}


def observe(case):
    name, tick, presses = CASES[case]
    folder = ROOT / "build/feedback" / case
    keys = controls(name, include_station=False)[0][:tick]
    prepare(name, folder, keys)
    (folder / "feedback.flag").touch()
    first = min(presses)
    lines = []
    for line in (HERE / "dialogs" / f"{name}.txt").read_text().splitlines():
        t, ms, *_ = line.split()
        if (int(t), int(ms)) < (tick, first):
            lines.append(line)
    for delay in range(first, max(presses)+6001, 1000):
        key = presses.get(delay, ".")
        lines.append(f"{tick} {delay} {key} sample")
    (folder / "dos.inputs").write_text("\n".join(lines)+"\n")
    feedback = folder / "feedback.log"
    feedback.write_text("")
    with (folder / "emulator.log").open("w") as log:
        process = subprocess.Popen([OUT/"dosbox-probe", "-conf", "dos.conf", "-noconsole"],
            cwd=folder, stdout=log, stderr=log,
            env=dict(os.environ, SDL_AUDIODRIVER="dummy", SDL_VIDEODRIVER="dummy"))
        deadline = time.monotonic()+1000
        try:
            while process.poll() is None:
                if time.monotonic() > deadline:
                    raise TimeoutError(case)
                if len(feedback.read_text().splitlines()) == len(lines):
                    break
                time.sleep(.25)
        finally:
            if process.poll() is None:
                process.terminate()
            process.wait()
    events = [line.split() for line in feedback.read_text().splitlines()]
    samples = [int(e[3]) for e in events if e[2] == "sample"]
    assert samples and (folder/"dos.menus").stat().st_size == len(events)*64000
    changes = [n for i,n in enumerate(samples) if not i or samples[i-1]!=n]
    expected = {"lock": [3,2], "toxicity": [3,2,1]}.get(case, [4,3,2])
    assert changes == expected, (case, changes)
    print(case, "oxygen", changes, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", nargs="*")
    parser.add_argument("-j", type=int, default=2)
    args = parser.parse_args()
    with ThreadPoolExecutor(args.j) as pool:
        jobs = [pool.submit(observe, case) for case in args.cases or CASES]
        for job in jobs:
            job.result()
