#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SFX bổ sung tự tổng hợp bằng numpy (royalty-free): impact, riser, shimmer, click, notif, swipe.
Chạy:  python scripts/gen_sfx_extra.py  ->  public/sfx/*.mp3   (cần ffmpeg trong PATH)
"""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
SR = 44100
OUT = Path(__file__).resolve().parent.parent / "public" / "sfx"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(7)


def to_mp3(name: str, sig: np.ndarray, peak: float = 0.8) -> None:
    sig = sig / (np.max(np.abs(sig)) + 1e-9) * peak
    f = int(0.004 * SR)
    sig[:f] *= np.linspace(0, 1, f)
    sig[-f:] *= np.linspace(1, 0, f)
    data = (np.stack([sig, sig], axis=1) * 32767).astype(np.int16)
    wav, mp3 = OUT / f"{name}.wav", OUT / f"{name}.mp3"
    with wave.open(str(wav), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    subprocess.run(["ffmpeg", "-y", "-i", str(wav), "-b:a", "160k", str(mp3), "-loglevel", "error"])
    wav.unlink(missing_ok=True)
    print(f"  {mp3.name}  ({len(sig) / SR:.2f}s)")


def lowpass(x: np.ndarray, k: int) -> np.ndarray:
    ker = np.ones(k) / k
    return np.convolve(x, ker, mode="same")


def impact() -> np.ndarray:
    t = np.arange(int(0.9 * SR)) / SR
    sub = np.sin(2 * np.pi * (110 * np.exp(-t * 5.5) + 38) * t) * np.exp(-t * 5.0)
    noise = lowpass(rng.standard_normal(len(t)), 6) * np.exp(-t * 28.0) * 0.9
    click = np.sin(2 * np.pi * 900 * t) * np.exp(-t * 90.0) * 0.4
    return sub + noise + click


def riser() -> np.ndarray:
    dur = 1.2
    t = np.arange(int(dur * SR)) / SR
    fq = 220 * (1 + 6 * (t / dur) ** 2)
    ph = 2 * np.pi * np.cumsum(fq) / SR
    tone = np.sin(ph) * 0.6 + np.sin(ph * 1.5) * 0.25
    noise = lowpass(rng.standard_normal(len(t)), 3) * 0.5
    env = (t / dur) ** 1.6
    return (tone + noise) * env


def shimmer() -> np.ndarray:
    dur = 0.9
    t = np.arange(int(dur * SR)) / SR
    w = np.zeros_like(t)
    for k, fq in enumerate([1568.0, 2093.0, 2637.0, 3136.0, 3951.0]):
        st = k * 0.07
        tt = np.maximum(t - st, 0.0)
        w += np.sin(2 * np.pi * fq * tt) * np.where(t >= st, np.exp(-tt * 6.0), 0.0) * (0.55 - k * 0.07)
    return w


def click() -> np.ndarray:
    t = np.arange(int(0.12 * SR)) / SR
    return (np.sin(2 * np.pi * 2200 * t) * np.exp(-t * 70.0) + 0.5 * np.sin(2 * np.pi * 1100 * t) * np.exp(-t * 55.0))


def notif() -> np.ndarray:
    t = np.arange(int(0.55 * SR)) / SR
    a = np.sin(2 * np.pi * 988.0 * t) * np.exp(-t * 9.0)
    t2 = np.maximum(t - 0.11, 0.0)
    b = np.sin(2 * np.pi * 1319.0 * t2) * np.where(t >= 0.11, np.exp(-t2 * 8.0), 0.0)
    return a + b


def swipe() -> np.ndarray:
    dur = 0.45
    t = np.arange(int(dur * SR)) / SR
    noise = lowpass(rng.standard_normal(len(t)), 5)
    sweep = np.sin(2 * np.pi * np.cumsum(300 + 2600 * (t / dur) ** 2) / SR)
    env = np.sin(np.pi * np.clip(t / dur, 0, 1)) ** 1.5
    return (noise * 0.7 + sweep * 0.5) * env


if __name__ == "__main__":
    for name, fn in [("impact", impact), ("riser", riser), ("shimmer", shimmer), ("click", click), ("notif", notif), ("swipe", swipe)]:
        to_mp3(name, fn())
