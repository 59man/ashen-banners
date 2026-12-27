#!/usr/bin/env python3
"""Sound effects in one go, the model loaded once (CPU, no graphics memory; docs/tools.md):
~/.local/share/warband-tools/stable-audio-3/.venv/bin/python tools/make_sfx.py <orders.json> [out folder] [key,key]
An order: { "key": "spider_voice", "n": 2, "secs": 1.5, "prompt": "...", "loop": false, "onset": true, "lufs": -18 }. For each it makes n x 3 + 2 takes, ranks
them with the listening model (is it nearer to the prompt than to music, speech, noise and silence, times the likeness itself), keeps the n best and writes
<key>_1.ogg ... (<key>.ogg for a loop): cut to the loudest event, or for a loop the steadiest stretch with its tail faded over its head. One SFX line each."""
import json
import os
import subprocess
import sys

import numpy as np
import torch
from transformers import ClapModel, ClapProcessor

RATE = 44100
NOT = ["music with a melody", "a person speaking", "white noise and hiss", "silence", "an electronic synthesizer", "a flute"]


def rms(x, win):
    k = max(1, len(x) // win)
    return np.array([np.sqrt(np.mean(x[i * win:(i + 1) * win] ** 2)) for i in range(k)]) + 1e-6


def event(x, secs):
    """From just before the first loud moment, at most `secs` long, ending where it has died away."""
    w = RATE // 100
    e = rms(x, w)
    a = max(int(np.argmax(e > 0.18 * e.max())) - 3, 0)
    cut = x[a * w:a * w + int(secs * RATE)].copy()
    e = rms(cut, w)
    last = len(e) - 1 - int(np.argmax(e[::-1] > 0.03 * e.max()))
    cut = cut[:min(len(cut), (last + 6) * w)]
    f = min(len(cut) // 3, int(0.12 * RATE))
    cut[-f:] *= np.linspace(1, 0, f) ** 1.5
    cut[:88] *= np.linspace(0, 1, 88)
    return cut


def looped(x, secs):
    """The steadiest `secs` + 1 s, the last second crossfaded over the first."""
    n, fade = int((secs + 1) * RATE), RATE
    best, at = 1e9, 0
    for s in range(0, max(1, len(x) - n), RATE // 4):
        e = 20 * np.log10(rms(x[s:s + n], RATE // 4))
        if e.std() - 0.05 * e.mean() < best:
            best, at = e.std() - 0.05 * e.mean(), s
    y = x[at:at + n].copy()
    t = np.linspace(0, np.pi / 2, fade)
    y[:fade] = y[:fade] * np.sin(t) + y[-fade:] * np.cos(t)
    return y[:-fade]


def write(x, path, lufs):
    """`lufs` is the loudness of the loudest 0.2 s, so short clips compare."""
    x = x * (10 ** (lufs / 20) / rms(x, RATE // 5).max())
    x = np.tanh(x / 0.9) * 0.9  # a soft limit
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "f32le", "-ar", str(RATE), "-ac", "1", "-i", "-", "-c:a", "libvorbis", "-q:a", "4", path], input=x.astype(np.float32).tobytes(), check=True)


def main():
    orders = json.load(open(sys.argv[1]))
    out = sys.argv[2] if len(sys.argv) > 2 else "build/sfx_new"
    only = sys.argv[3].split(",") if len(sys.argv) > 3 else []
    os.makedirs(out, exist_ok=True)
    from stable_audio_3 import StableAudioModel
    sa = StableAudioModel.from_pretrained("small-sfx", device="cpu")
    where = "/mnt/nvme_storage/llm/clap_music_speech"
    clap, proc = ClapModel.from_pretrained(where).eval(), ClapProcessor.from_pretrained(where)
    for o in orders:
        if only and o["key"] not in only:
            continue
        loop, n = o.get("loop", False), o.get("n", 1)
        secs = o["secs"]
        audio = sa.generate(prompt=o["prompt"], duration=secs + 5 if loop else max(3.0, secs + 1.0), batch_size=n * 3 + 2)
        takes = []
        for a in audio:
            x = a.float().cpu().mean(0).numpy()
            x = x / max(1e-6, np.abs(x).max())
            takes.append(looped(x, secs) if loop else event(x, secs))
        names = [o.get("ask", o["prompt"].split(", no music")[0])] + NOT
        wavs = [np.interp(np.arange(0, len(t), RATE / 48000), np.arange(len(t)), t).astype(np.float32) for t in takes]
        with torch.no_grad():
            r = clap(**proc(text=names, audio=wavs, sampling_rate=48000, return_tensors="pt", padding=True))
        logits = r.logits_per_audio.numpy()
        like = logits[:, 0] / clap.logit_scale_a.exp().item()
        sure = np.exp(logits - logits.max(1, keepdims=True))
        sure = sure[:, 0] / sure.sum(1)
        score = like * (0.3 + 0.7 * sure)
        for t, take in enumerate(takes):
            if len(take) < 0.12 * RATE:
                score[t] = -1
        for i, t in enumerate(np.argsort(score)[::-1][:n]):
            name = o["key"] if loop else "%s_%d" % (o["key"], i + 1)
            write(takes[t], f"{out}/{name}.ogg", o.get("lufs", -16))
            print("SFX %-18s take %d of %d like=%.2f sure=%.2f s=%.2f" % (name, t + 1, len(takes), like[t], sure[t], len(takes[t]) / RATE), flush=True)


main()
