#!/usr/bin/env python3
"""Takes the stops out of a music track (owner note 194): ACE-Step writes songs with breaks, and a break cut shorter is still a hole with other music after it.
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/mend_music.py <in> <out.wav> [--even] [--cut=119.1-129.95]   mends; prints a JOIN line for each place
                                                       ... tools/mend_music.py --stops <files>              only counts: STOPS <file> n=.. at=[..]
A stop is REAL seconds or more in which the sound falls DEEP dB under the 6 s round it. Leave it by the pair of moments before and after it whose surroundings
sound most alike (notes, beat, loudness, over 2 s to each side), so that the tune goes on: some seconds of music go with the hole.
--cut: this stretch (seconds) goes first, exactly as told: a long hollow, where only an ear or a list of loudness says what belongs together.
--even: brings quiet and loud parts nearer to each other (slowly, over seconds, so no beat is flattened)."""
import subprocess
import sys

import numpy as np

SR, HOP = 44100, 2205  # 0.05 s
REAL, DEEP, REACH, SIDE = 0.4, 14.0, 20.0, 40  # seconds, dB, seconds searched on each side, frames compared on each side of a join
PRICE = 0.01  # what a second of lost music weighs against a better match
N = 8192


def load(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, 2).copy()


def level(x):
    n = len(x) // HOP
    return 10 * np.log10((x[:n * HOP].reshape(n, -1) ** 2).mean(1) + 1e-9)


def round_it(e, half=60):
    return np.array([np.median(e[max(0, i - half):i + half]) for i in range(len(e))])


def stops(x):
    """[first frame, frame after] of every stop; two with less than 6 s between them are one place."""
    e = level(x)
    low = e < round_it(e) - DEEP
    out, i = [], 20
    while i < len(e) - 80:
        j = i
        while j < len(e) and low[j]:
            j += 1
        if (j - i) * 0.05 >= REAL:
            if out and i - out[-1][1] < 120:
                out[-1][1] = j
            else:
                out.append([i, j])
        i = max(j, i + 1)
    return out


def features(x):
    """A row for each frame: the 12 notes, the strokes (what is new in the spectrum) and the loudness."""
    m, f = x.mean(1), np.fft.rfftfreq(N, 1 / SR)
    ok = (f > 60) & (f < 2500)
    pitch = np.round(12 * np.log2(f[ok] / 440)).astype(int) % 12
    m = np.pad(m, N // 2)
    win, notes, new, was = np.hanning(N), [], [], None
    for k in range(len(x) // HOP):
        p = np.abs(np.fft.rfft(m[k * HOP:k * HOP + N] * win))
        c = np.bincount(pitch, p[ok] ** 2, 12) ** 0.5
        notes.append(c / (np.linalg.norm(c) + 1e-9))
        q = np.log1p(p[f < 6000])
        new.append(0.0 if was is None else np.maximum(q - was, 0).mean())
        was = q
    new = np.array(new)
    return np.hstack([np.array(notes), 1.5 * (new / (np.percentile(new, 98) + 1e-9)).clip(0, 1)[:, None], level(x)[:, None] / 14.0])


def join(x, start, end):
    """x without what lies between the best moment before `start` and the best one after `end` (frames)."""
    f = features(x)
    reach = int(REACH / 0.05)
    best = None
    for a in range(max(SIDE, start - reach), start):
        for b in range(end, min(len(f) - SIDE, end + reach)):
            if a < start - 8 and b > end + reach // 2 and (b - a) > reach * 1.5:
                continue
            d = np.square(f[a - SIDE:a + SIDE] - f[b - SIDE:b + SIDE]).sum(1).mean() + PRICE * (b - a - (end - start)) * 0.05
            if best is None or d < best[0]:
                best = (d, a, b)
    d, a, b = best
    fade = int(0.35 * SR)
    a, b = a * HOP, b * HOP
    here = x[a:a + fade].mean(1)
    near = range(-1100, 1101, 4)  # the wave itself in step, 25 ms either way
    b += max(near, key=lambda s: float(here @ x[b + s:b + s + fade].mean(1)) if b + s >= 0 and b + s + fade <= len(x) else -1e9)
    t = np.linspace(0, np.pi / 2, fade)[:, None]
    seam = x[a:a + fade] * np.cos(t) + x[b:b + fade] * np.sin(t)
    print("JOIN at=%.1f from=%.1f lost=%.1f s unlike=%.2f" % (a / SR, b / SR, (b - a) / SR, d))
    return np.concatenate([x[:a], seam, x[b + fade:]])


def even(x):
    e = level(x)
    smooth = np.array([10 * np.log10(np.mean(10 ** (e[max(0, i - 50):i + 50] / 10))) for i in range(len(e))])  # 5 s
    gain = np.clip((np.median(smooth) - smooth) * 0.6, -6, 8)
    gain = np.convolve(np.pad(gain, 30, mode="edge"), np.hanning(61) / np.hanning(61).sum(), "valid")
    x = x * 10 ** (np.interp(np.arange(len(x)), np.arange(len(gain)) * HOP + HOP // 2, gain) / 20)[:, None].astype(np.float32)
    return x / max(1.0, np.abs(x).max())


if __name__ == "__main__":
    if sys.argv[1] == "--stops":
        for p in sys.argv[2:]:
            s = stops(load(p))
            print("STOPS %s n=%d at=%s" % (p.split("/")[-1], len(s), [round(a * 0.05, 1) for a, _ in s]))
        sys.exit()
    x = load(sys.argv[1])
    for cut in [a[6:].split("-") for a in sys.argv if a.startswith("--cut=")]:
        a, b, fade = int(float(cut[0]) * SR), int(float(cut[1]) * SR), int(0.1 * SR)
        t = np.linspace(0, np.pi / 2, fade)[:, None]
        x = np.concatenate([x[:a], x[a:a + fade] * np.cos(t) + x[b - fade:b] * np.sin(t), x[b:]]).astype(np.float32)
    for _ in range(12):
        s = stops(x)
        if not s:
            break
        x = join(x, *s[0])
    if "--even" in sys.argv:
        x = even(x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", sys.argv[2]], input=x.astype(np.float32).tobytes(), check=True)
