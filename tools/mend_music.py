#!/usr/bin/env python3
"""Takes the stops out of a music track (owner note 194): ACE-Step writes songs with breaks, and a break cut shorter is still a hole with other music after it.
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/mend_music.py <in> <out.wav> [--even] [--soft [--notes]] [--keep] [--cut=119.1-129.95] [--price=0.01]   mends; prints a JOIN line for each place
                                                       ... tools/mend_music.py --stops <files>              only counts: STOPS <file> n=.. at=[..]
A stop is REAL seconds or more in which the sound falls DEEP dB under the 6 s round it. Leave it by the pair of moments before and after it whose surroundings
sound most alike (notes, beat, loudness, over 2 s to each side), so that the tune goes on: some seconds of music go with the hole.
--cut: this stretch (seconds) goes first, exactly as told: a long hollow, where only an ear or a list of loudness says what belongs together.
--price: what a second of lost music weighs against a better match (more = a longer track, rougher joins). `unlike`: under 0.3 nobody should notice, over 0.6 is rough.
--soft: turns down single high notes while they stand out (over 800 Hz: a held violin, trumpet or soprano that hurts, note 196) and moments far louder than the rest; it touches nothing else. With --notes the high notes only.
--keep: leaves the stops.
--even: brings quiet and loud parts nearer to each other (slowly, over seconds, so no beat is flattened)."""
import subprocess
import sys

import numpy as np

SR, HOP = 44100, 2205  # 0.05 s
REAL, DEEP, REACH, SIDE = 0.4, 14.0, 20.0, 40  # seconds, dB, seconds searched on each side, frames compared on each side of a join
PRICE = next((float(a[8:]) for a in sys.argv if a.startswith("--price=")), 0.01)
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
    low = e < np.maximum(round_it(e), np.median(e) - 3) - DEEP  # against the whole track too: a hole of 3 s or more is its own surroundings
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
    a = np.arange(max(SIDE, start - reach), start)
    b = np.arange(end, min(len(f) - SIDE, end + reach))
    if len(a) == 0 or len(b) == 0:
        raise SystemExit("no room to join at %.1f s" % (start * 0.05))
    d = np.zeros((len(a), len(b)))
    for k in range(-SIDE, SIDE):
        p, q = f[a + k], f[b + k]
        d += (p ** 2).sum(1)[:, None] + (q ** 2).sum(1)[None, :] - 2 * p @ q.T
    d /= 2 * SIDE
    lost = (b[None, :] - a[:, None] - (end - start)) * 0.05
    i, j = np.unravel_index(np.argmin(d + PRICE * lost), d.shape)
    d, a, b = d[i, j], a[i], b[j]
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


def ear(f):
    """What the ear takes from each frequency, as power (A-weighting)."""
    f = np.maximum(f, 1.0) ** 2
    return (12194.0 ** 2 * f ** 2 / ((f + 20.6 ** 2) * np.sqrt((f + 107.7 ** 2) * (f + 737.9 ** 2)) * (f + 12194.0 ** 2))) ** 2 * 1.585


HIGH = [(800, 1.0), (1000, -6.0), (1800, -7.0), (3000, -11.0), (5000, -14.0), (16000, -19.0)]  # Hz, the loudest a note there may be, dB against the track's middle loudness
LOUD = 99.0 if "--notes" in sys.argv else 3.0  # dB over the middle loudness from which a moment is held back, 3 to 1


def soft(x):
    n, hop = 4096, 1024
    f, win = np.fft.rfftfreq(n, 1 / SR), np.hanning(n + 1)[:-1]
    x = np.pad(x, ((n, 2 * n), (0, 0)))
    count = (len(x) - n) // hop
    weight = ear(f)
    specs = np.array([np.fft.rfft(x[k * hop:k * hop + n] * win[:, None], axis=0) for k in range(count)], np.complex64)
    power = (np.abs(specs) ** 2).mean(2) * weight
    whole = 10 * np.log10(power.sum(1) + 1e-9)
    middle = np.median(whole[whole > whole.max() - 40])
    note = np.array([np.convolve(p, np.ones(5), "same") for p in power])  # a note is about five lines wide
    over = 10 * np.log10(note + 1e-9) - middle - np.interp(f, [h for h, _ in HIGH], [d for _, d in HIGH], left=99.0)
    cut = -0.85 * np.maximum(over, 0.0)
    cut = np.array([-np.convolve(-c, np.hanning(9) / np.hanning(9).sum(), "same") for c in cut])
    cut = np.minimum(cut, 0.5 * np.minimum.accumulate(cut, axis=1))  # its overtones go down with it, or it turns thin
    ease = np.hanning(9)[1:-1] / np.hanning(9)[1:-1].sum()  # 0.15 s, so nothing flutters
    cut = np.apply_along_axis(lambda c: np.convolve(np.pad(c, 3, mode="edge"), ease, "valid"), 0, cut)
    whole = 10 * np.log10((power * 10 ** (cut / 10)).sum(1) + 1e-9)
    slow = np.hanning(33)[1:-1] / np.hanning(33)[1:-1].sum()  # 0.7 s
    held = -np.maximum(np.convolve(np.pad(whole, 15, mode="edge"), slow, "valid") - middle - LOUD, 0.0) * 2 / 3
    print("SOFT notes: %.1f s of %.0f turned down over 3 dB, most %.0f dB; loud moments: %.1f s, most %.0f dB" % ((cut.min(1) < -3).sum() * hop / SR, count * hop / SR, -cut.min(), (held < -1).sum() * hop / SR, -held.min()))
    out = np.zeros_like(x, np.float64)
    for k in range(count):
        out[k * hop:k * hop + n] += np.fft.irfft(specs[k] * (10 ** ((cut[k] + held[k]) / 20))[:, None], n, axis=0) * 0.5  # hann at a quarter step adds up to 2
    return out[n:-2 * n].astype(np.float32)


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
    for _ in range(0 if "--keep" in sys.argv else 12):
        s = stops(x)
        if not s:
            break
        x = join(x, *s[0])
    if "--soft" in sys.argv:
        x = soft(x)
    if "--even" in sys.argv:
        x = even(x)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", sys.argv[2]], input=x.astype(np.float32).tobytes(), check=True)
