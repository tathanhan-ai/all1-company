#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Nhạc nền tự soạn bằng numpy -> royalty-free, không dính bản quyền khi chạy quảng cáo.

Chạy:
  python scripts/gen_music.py                          # uplifting C-G-Am-F 96BPM, có trống, 100s -> public/bgm.mp3
  python scripts/gen_music.py --calm --bpm 72          # trầm/buồn Am-F-C-G, KHÔNG trống (video đạo lý, kể chuyện)
  python scripts/gen_music.py --length 180 --out public/foo/bgm.mp3
Độ dài nên > video ~15s. Người dùng có track riêng thì thay thẳng file bgm.mp3.
Mix trong Remotion: volume 0.14-0.2, loop hoặc fade 2 đầu.
"""
import argparse
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")
SR = 44100

UPLIFT = [  # I - V - vi - IV
    {"bass": 36, "notes": [60, 64, 67]},  # C
    {"bass": 43, "notes": [59, 62, 67]},  # G
    {"bass": 45, "notes": [57, 60, 64]},  # Am
    {"bass": 41, "notes": [57, 60, 65]},  # F
]
CALM = [  # vi - IV - I - V (Am F C G)
    {"bass": 45, "notes": [57, 60, 64]},
    {"bass": 41, "notes": [57, 60, 65]},
    {"bass": 36, "notes": [55, 60, 64]},
    {"bass": 43, "notes": [55, 59, 62]},
]


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


def adsr(n, a, d, sl, r):
    env = np.full(n, sl)
    ai, di, ri = int(a * SR), int(d * SR), int(r * SR)
    if ai > 0:
        env[:ai] = np.linspace(0, 1, ai)
    if di > 0 and ai + di <= n:
        env[ai:ai + di] = np.linspace(1, sl, di)
    if 0 < ri < n:
        env[-ri:] = np.linspace(env[-ri], 0, ri)
    return env


def pad(freq, n):
    t = np.arange(n) / SR
    w = (np.sin(2 * np.pi * freq * 1.004 * t) + np.sin(2 * np.pi * freq * 0.996 * t)
         + 0.5 * np.sin(2 * np.pi * 2 * freq * t) + 0.25 * np.sin(2 * np.pi * 3 * freq * t))
    return w * adsr(n, 0.15, 0.4, 0.8, 0.5)


def subbass(freq, n):
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.3 * np.sin(2 * np.pi * 2 * freq * t)) * adsr(n, 0.01, 0.2, 0.85, 0.15)


def pluck(freq, n):
    t = np.arange(n) / SR
    return (np.sin(2 * np.pi * freq * t) + 0.5 * np.sin(2 * np.pi * 2 * freq * t)
            + 0.25 * np.sin(2 * np.pi * 3 * freq * t)) * np.exp(-t * 7.0)


def kick(n):
    t = np.arange(n) / SR
    return np.sin(2 * np.pi * (120 * np.exp(-t * 28) + 45) * t) * np.exp(-t * 8.5)


def hat(n, level=1.0):
    t = np.arange(n) / SR
    noise = np.random.default_rng(7).standard_normal(n)
    noise = noise - np.concatenate([[0], noise[:-1]])
    return noise * np.exp(-t * 60) * level


def place(buf, sig, start):
    s = int(start * SR)
    e = min(s + len(sig), len(buf))
    if s < len(buf):
        buf[s:e] += sig[: e - s]


def render_loop(chords, beat, drums):
    bar = 4 * beat
    n_bar = int(bar * SR)
    L = np.zeros(n_bar * len(chords))
    for bi, ch in enumerate(chords):
        t0 = bi * bar
        for m in ch["notes"]:
            place(L, 0.10 * pad(midi(m), n_bar), t0)
        for h in range(2):
            place(L, 0.30 * subbass(midi(ch["bass"]), int(2 * beat * SR)), t0 + h * 2 * beat)
        n = ch["notes"]
        arp = [n[0] + 12, n[1] + 12, n[2] + 12, n[1] + 12, n[2] + 12, n[1] + 12, n[0] + 12, n[2] + 12]
        en = int(0.5 * beat * SR)
        for j, m in enumerate(arp):
            place(L, (0.085 if drums else 0.06) * pluck(midi(m), en), t0 + j * 0.5 * beat)
        if drums:
            for b in range(4):
                place(L, 0.55 * kick(int(0.35 * SR)), t0 + b * beat)
            for j in range(8):
                place(L, 0.20 * hat(int(0.12 * SR), 0.5 if j % 2 else 0.22), t0 + j * 0.5 * beat)
    return L


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bpm", type=float, default=None)
    ap.add_argument("--length", type=float, default=100.0)
    ap.add_argument("--out", default="public/bgm.mp3")
    ap.add_argument("--calm", action="store_true", help="Am-F-C-G, không trống")
    a = ap.parse_args()
    bpm = a.bpm or (72 if a.calm else 96)
    out_mp3 = Path(__file__).resolve().parent.parent / a.out
    out_wav = out_mp3.with_suffix(".wav")
    out_mp3.parent.mkdir(parents=True, exist_ok=True)

    loop = render_loop(CALM if a.calm else UPLIFT, 60 / bpm, drums=not a.calm)
    mix = np.tile(loop, int(np.ceil(a.length * SR / len(loop))))[: int(a.length * SR)]
    mix = np.convolve(mix, np.ones(3) / 3, mode="same")
    mix = mix / np.max(np.abs(mix)) * 0.85
    fi, fo = int(0.8 * SR), int(2.0 * SR)
    mix[:fi] *= np.linspace(0, 1, fi)
    mix[-fo:] *= np.linspace(1, 0, fo)
    data = (np.stack([mix, mix], axis=1) * 32767).astype(np.int16)
    with wave.open(str(out_wav), "w") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(data.tobytes())
    subprocess.run(["ffmpeg", "-y", "-i", str(out_wav), "-b:a", "192k", str(out_mp3), "-loglevel", "error"])
    out_wav.unlink(missing_ok=True)
    print(f"Nhac nen {'calm' if a.calm else 'uplifting'} {bpm:.0f}BPM {a.length:.0f}s -> {out_mp3}")


if __name__ == "__main__":
    main()
