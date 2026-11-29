# -*- coding: utf-8 -*-
"""Hàm tổng hợp âm thanh chỉ bằng numpy (không scipy, không mẫu có sẵn) dùng chung cho soan_sfx.py và soan_nhac.py. KHÔNG chạy trực tiếp.

Bộ lọc làm bằng FFT (đáp ứng biên độ kiểu Butterworth, pha bằng 0) nên không cần scipy; đủ tốt để tạo âm thanh, chỉ có chút "vang trước" ở âm rất ngắn.
"""
from __future__ import annotations

import numpy as np

SR = 48000


def tt(d, sr=SR):
    """Trục thời gian d giây."""
    return np.arange(int(round(d * sr))) / float(sr)


def midi(n):
    return 440.0 * 2.0 ** ((n - 69) / 12.0)


def _fft_len(n):
    k = 1
    while k < n:
        k <<= 1
    return k


def loc(x, kieu, f1, f2=None, bac=2, sr=SR):
    """Lọc: kieu = 'thap' (dưới f1), 'cao' (trên f1), 'dai' (từ f1 tới f2). Đáp ứng biên độ Butterworth bậc `bac`, pha 0."""
    n = len(x)
    if n == 0:
        return x
    nf = _fft_len(n + int(0.05 * sr))
    X = np.fft.rfft(x, nf)
    f = np.fft.rfftfreq(nf, 1.0 / sr)
    f = np.maximum(f, 1e-6)
    if kieu == "thap":
        h = 1.0 / np.sqrt(1.0 + (f / f1) ** (2 * bac))
    elif kieu == "cao":
        h = 1.0 / np.sqrt(1.0 + (f1 / f) ** (2 * bac))
    else:
        h = (1.0 / np.sqrt(1.0 + (f / f2) ** (2 * bac))) * (1.0 / np.sqrt(1.0 + (f1 / f) ** (2 * bac)))
    return np.fft.irfft(X * h, nf)[:n]


def lp(x, f, o=2):
    return loc(x, "thap", f, bac=o)


def hp(x, f, o=2):
    return loc(x, "cao", f, bac=o)


def bp(x, f1, f2, o=2):
    return loc(x, "dai", f1, f2, bac=o)


def nhieu(n, rng):
    return rng.standard_normal(n)


def vang(x, rt=2.4, wet=0.35, dark=3500, rng=None, sr=SR):
    """Vang tối: đáp ứng xung = nhiễu tắt dần qua lọc thấp, hai kênh khác nhau. Trả mảng (2, n + đuôi)."""
    rng = rng or np.random.default_rng(1)
    n_ir = int(rt * sr)
    t = np.arange(n_ir) / float(sr)
    ra = []
    for _ in range(2):
        ir = lp(nhieu(n_ir, rng), dark) * np.exp(-t * 6.9 / rt)
        m = int(0.012 * sr)
        ir[:m] *= np.linspace(0, 1, m)
        ir /= np.sqrt(np.sum(ir ** 2)) + 1e-9
        nf = _fft_len(len(x) + n_ir)
        y = np.fft.irfft(np.fft.rfft(x, nf) * np.fft.rfft(ir, nf), nf)[: len(x) + n_ir // 2]
        ra.append(y * wet * 3.0)
    L = max(len(o) for o in ra)
    st = np.zeros((2, L))
    st[:, : len(x)] += x * (1 - wet)
    for c in range(2):
        st[c, : len(ra[c])] += ra[c]
    return st


def mo_dan(n, att, rel, sr=SR):
    """Đường bao tuyến tính: lên trong `att` giây, xuống trong `rel` giây cuối."""
    e = np.ones(n)
    a, r = int(att * sr), int(rel * sr)
    if a > 0:
        e[: min(a, n)] = np.linspace(0, 1, min(a, n))
    if r > 0:
        r = min(r, n)
        e[-r:] *= np.linspace(1, 0, r)
    return e


def dat_vao(mix, x, t, g=1.0, sr=SR):
    """Cộng x (n,) hoặc (2,n) vào mix (2,N) hoặc (N,) tại giây t (t âm: cắt phần đầu)."""
    i = int(round(t * sr))
    if x.ndim == 1 and mix.ndim == 2:
        x = np.stack([x, x])
    if i < 0:
        x = x[..., -i:]
        i = 0
    if x.shape[-1] == 0:
        return
    N = mix.shape[-1]
    if i >= N:
        return
    j = min(N, i + x.shape[-1])
    mix[..., i:j] += x[..., : j - i] * g


def sin_note(f, d, sr=SR):
    t = tt(d, sr)
    return np.sin(2 * np.pi * f * t)


def muc_giua(x, db_giam=-4.0, fc=1100.0, rong=0.9, sr=SR):
    """Hạ dải giữa (khoảng 400-3000 Hz, nơi giọng nói nằm) để nhạc nền ít át lời. x: (n,) hoặc (2,n)."""
    def mot(k):
        nf = _fft_len(len(k))
        X = np.fft.rfft(k, nf)
        f = np.maximum(np.fft.rfftfreq(nf, 1.0 / sr), 1.0)
        g = 10.0 ** ((db_giam * np.exp(-0.5 * (np.log(f / fc) / rong) ** 2)) / 20.0)
        return np.fft.irfft(X * g, nf)[: len(k)]
    return np.stack([mot(c) for c in x]) if x.ndim == 2 else mot(x)
