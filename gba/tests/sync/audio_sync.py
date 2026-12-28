"""Time the two recordings from their own emulator sample counters."""

import sys
from array import array
from cmath import exp
from math import cos, pi, sqrt

from scenarios import OUT

RATES = {"dos": 44100, "gba": 32768}


def read_pcm(folder, system):
    samples = array("h", (folder / (system + ".pcm")).read_bytes())
    if sys.byteorder != "little":
        samples.byteswap()
    return samples[::2]


def sample_times(folder, system):
    return [int(line.split()[2]) for line in (folder / (system + ".log")).read_text().splitlines()]


def first_sound(system):
    folder = OUT / "clean"
    start = sample_times(folder, system)[0]
    offset = next(i for i, v in enumerate(read_pcm(folder, system)[start:]) if abs(v) > 512)
    return round(1000 * offset / RATES[system], 1)


def current_beats(system):
    # Room two in Limestone Ridge adds percussion. The nine attacks here
    # lie in a rest in the other voice. A restarted score would miss them.
    folder = OUT / "tide"
    hz = RATES[system]
    clock = sample_times(folder, system)
    pcm = read_pcm(folder, system)[clock[0] :]
    beats = []
    for i in range(9):
        start = (3625 + 168 * i) * hz // 1000
        end = start + 130 * hz // 1000
        onset = next(n for n in range(start, end) if abs(pcm[n]) > 1500)
        assert onset > clock[43] - clock[0]
        beats.append(round(1000 * onset / hz, 1))
    return beats


def effects(system):
    # Both replays have identical inputs until one fires at the puffer.
    # Subtraction isolates the shot and the impact from the playing score.
    shot = read_pcm(OUT / "fish", system)
    idle = read_pcm(OUT / "clean", system)
    clock = sample_times(OUT / "fish", system)
    hz = RATES[system]
    assert shot[: clock[18]] == idle[: clock[18]]

    def onset(lo, hi):
        return next(i for i in range(clock[lo], clock[hi]) if abs(shot[i] - idle[i]) > 1024)

    fire = onset(18, 20)
    hit = onset(22, 26)
    return {
        "fire_ms": round(1000 * (fire - clock[0]) / hz, 1),
        "impact_ms": round(1000 * (hit - clock[0]) / hz, 1),
        "travel_ms": round(1000 * (hit - fire) / hz, 1),
    }


# Compare spectral shape rather than exact samples. Each window is 32 ms,
# stepped by 10 ms. Use only the common, low-frequency part of the mix.
WINDOW = [0.5 - 0.5 * cos(2 * pi * i / 255) for i in range(256)]
ORDER = [int(f"{i:08b}"[::-1], 2) for i in range(256)]
ROOTS = [[exp(-1j * pi * k / n) for k in range(n)] for n in (1, 2, 4, 8, 16, 32, 64, 128)]


def spectrum(chunk):
    a = [chunk[k] * WINDOW[k] for k in ORDER]
    for roots in ROOTS:
        n = len(roots)
        for i in range(0, 256, 2 * n):
            for k, root in enumerate(roots, i):
                x, y = a[k], a[k + n] * root
                a[k], a[k + n] = x + y, x - y
    mag = [abs(z) for z in a[2:82]]
    norm = sqrt(sum(v * v for v in mag)) or 1
    return [v / norm for v in mag]


def music(system):
    folder = OUT / "clean"
    pcm = read_pcm(folder, system)
    start = sample_times(folder, system)[0]
    rate = RATES[system]
    # Average before reducing both streams to 8 kHz.
    samples = []
    for i in range((len(pcm) - start) * 8000 // rate):
        lo, hi = start + i * rate // 8000, start + (i + 1) * rate // 8000
        samples.append(sum(pcm[lo:hi]) / (hi - lo))
    return [spectrum(samples[i : i + 256]) for i in range(0, len(samples) - 256, 80)]


def score_lag():
    dos, gba = music("dos"), music("gba")

    def compare(start, end, delay):
        return sum(
            sum(x * y for x, y in zip(dos[i + delay], gba[i])) for i in range(start, end, 2)
        ) / len(range(start, end, 2))

    result = []
    for start, end in ((100, 360), (500, 720)):
        assert min(len(dos), len(gba)) >= end + 100
        peak, lag = max((compare(start, end, i), i) for i in range(-100, 101))
        result.append(
            {
                "window_s": [start / 100, end / 100],
                "dos_later_ms": lag * 10,
                "aligned_similarity": round(peak, 3),
                "zero_lag_similarity": round(compare(start, end, 0), 3),
            }
        )
    return result


if __name__ == "__main__":
    for system in RATES:
        print(system, effects(system), "first sound", first_sound(system), "ms")
        print(system, "room two percussion (ms)", current_beats(system))
    print(score_lag())
