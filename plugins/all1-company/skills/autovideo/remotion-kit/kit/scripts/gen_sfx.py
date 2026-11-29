#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""SFX tự tổng hợp bằng numpy -> royalty-free, an toàn kiểm duyệt quảng cáo.
  ting    = chuông nhẹ khi 1 ý/chip hiện ra
  sparkle = lấp lánh đi lên cho câu CHỐT (wow dịu)
  whoosh  = tiếng "vụt" khi chuyển cảnh / thẻ bay vào
  pop     = blip ngắn cho tick/đếm
(coin / ding / lock có sẵn dạng mp3 trong public/sfx, không cần sinh.)
Chạy:  python scripts/gen_sfx.py  ->  public/sfx/*.mp3   (cần ffmpeg trong PATH)
"""
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

sys.stdout.reconfigure(encoding="utf-8")

SR = 44100
OUT = Path(__file__).resolve().parent.parent / "public" / "sfx"


def to_mp3(name: str, sig: np.ndarray, peak: float = 0.7) -> None:
    sig = sig / (np.max(np.abs(sig)) + 1e-9) * peak     # chuẩn hoá thấp cho dịu
    f = int(0.004 * SR)                                   # fade 4ms chống click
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


def ting() -> np.ndarray:
    t = np.arange(int(0.42 * SR)) / SR
    w = (np.sin(2 * np.pi * 1318.5 * t) + 0.5 * np.sin(2 * np.pi * 1976.0 * t) + 0.22 * np.sin(2 * np.pi * 2637.0 * t))
    return w * np.exp(-t * 9.0)


def sparkle() -> np.ndarray:
    dur = 0.7
    t = np.arange(int(dur * SR)) / SR
    notes = [659.25, 880.0, 1174.7, 1568.0]   # đi lên
    seg = dur / len(notes)
    w = np.zeros_like(t)
    for i, fq in enumerate(notes):
        start = i * seg * 0.62
        tt = np.maximum(t - start, 0.0)
        w += 0.55 * np.sin(2 * np.pi * fq * tt) * np.where(t >= start, np.exp(-tt * 5.5), 0.0)
    w += 0.16 * np.sin(2 * np.pi * 2093.0 * t) * np.exp(-t * 3.2) * (0.6 + 0.4 * np.sin(2 * np.pi * 7 * t))
    return w


def whoosh() -> np.ndarray:
    dur = 0.32
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = np.random.default_rng(3).standard_normal(n)
    alpha = np.linspace(0.02, 0.35, n)        # lowpass mở dần = cảm giác quét lên
    y = np.zeros(n)
    prev = 0.0
    for i in range(n):
        prev = prev + alpha[i] * (noise[i] - prev)
        y[i] = prev
    y = y - np.concatenate([[0], y[:-1]])
    return y * np.sin(np.pi * t / dur) ** 1.6


def pop() -> np.ndarray:
    t = np.arange(int(0.09 * SR)) / SR
    return np.sin(2 * np.pi * (520 * np.exp(-t * 16) + 360) * t) * np.exp(-t * 34)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    to_mp3("ting", ting())
    to_mp3("sparkle", sparkle())
    to_mp3("whoosh", whoosh(), peak=0.9)
    to_mp3("pop", pop(), peak=0.9)
    print("Xong -> public/sfx/")
