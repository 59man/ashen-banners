#!/usr/bin/env python3
"""What the listening model does not hear (owner notes 144 to 155): shrill tones, a quiet start, uneven loudness.
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/measure_music.py <files>
SHRILL  share of the seconds in which one narrow tone between 1.8 and 9 kHz stands out and is loud (`at`: the worst seconds)
START   dB of the first 20 s against the whole; EVEN: dB between the loud and the quiet tenth of its 3 s pieces; CLIP: samples at full scale"""
import subprocess
import sys

import numpy as np

SR = 32000


def measure(path):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    n = 4096
    win = np.hanning(n)
    f = np.fft.rfftfreq(n, 1 / SR)
    weight = 1.0 + 1.5 * np.exp(-((f - 3500) / 1500) ** 2)  # the ear is keenest round 3.5 kHz
    band = (f > 1800) & (f < 9000)
    secs = len(x) // SR
    tone = np.zeros(secs)
    for s in range(secs):
        p = np.zeros(len(f))
        for k in range(s * SR, min((s + 1) * SR, len(x)) - n, n // 2):
            p += np.abs(np.fft.rfft(x[k:k + n] * win)) ** 2
        p *= weight
        hi = p[band]
        i = int(np.argmax(hi))
        peak = hi[max(0, i - 2):i + 3].sum()
        near = np.median(hi[max(0, i - 60):i + 60]) * 5 + 1e-12
        if peak > 30 * near:  # a tone, not a cymbal's noise
            tone[s] = peak / (p.sum() + 1e-9)
    piece = np.array([np.sqrt(np.mean(x[k:k + 3 * SR] ** 2)) + 1e-9 for k in range(0, len(x) - 3 * SR, 3 * SR)])
    db = 20 * np.log10(piece)
    whole = 20 * np.log10(np.sqrt(np.mean(x ** 2)) + 1e-9)
    start = 20 * np.log10(np.sqrt(np.mean(x[:20 * SR] ** 2)) + 1e-9) - whole
    loud = np.where(tone > 0.02)[0]
    worst = sorted(np.argsort(tone)[::-1][:5].tolist()) if len(loud) else []
    return dict(shrill=len(loud) / max(secs, 1), top=float(tone.max()), at=worst, start=start, even=float(np.percentile(db, 90) - np.percentile(db, 10)), clip=int((np.abs(x) > 0.999).sum()), secs=secs)


if sys.argv[1] == "--start":  # the second at which the track is no longer over 7 dB under its whole (tools/make_music.sh cuts what is before)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", sys.argv[2], "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    x = np.frombuffer(raw, np.float32)
    whole = np.sqrt(np.mean(x ** 2))
    s = 0
    while s < 45 and np.sqrt(np.mean(x[s * SR:(s + 2) * SR] ** 2)) < whole * 10 ** (-7 / 20):
        s += 1
    print(s)
    sys.exit()
for path in sys.argv[1:]:
    m = measure(path)
    print("MEASURE %-32s shrill=%.2f top=%.2f at=%s start=%+.1f even=%.1f clip=%d s=%d" % (path.split("/")[-1], m["shrill"], m["top"], m["at"], m["start"], m["even"], m["clip"], m["secs"]))
