# -*- coding: utf-8 -*-
"""Tự SOẠN nhạc nền ngắn bằng numpy (không lời, không mẫu có sẵn, không bản quyền) theo BPM, khóa nhạc, độ dài, tâm trạng,
và (tùy chọn) MỐC CHỐT: hợp âm kết rơi đúng giây bạn chỉ định rồi ngân tắt dần tới hết.

Vì sao có mốc chốt: nhạc nền hay "lệch" với hình, còn khi hợp âm chốt rơi đúng lúc nhân vật nói xong câu kết / chữ kêu gọi hiện ra, bản cuối nghe có chủ ý.
Vì sao tự soạn: nhạc có sẵn thường không khớp độ dài, hay vấp bản quyền khi chạy quảng cáo; bản tự soạn ngắn, nhẹ, đúng mốc, chỉnh được.
Nhạc soạn ra là "nhạc đệm tối giản": dải giữa (nơi giọng nói nằm) được hạ nhẹ để không át lời (tắt bằng --khong-de-giong).
Mức to nhỏ so với giọng KHÔNG chỉnh ở đây mà ở ghep_cuoi.py (--nhac-db): file ra chỉ chuẩn đỉnh về -3 dBFS.

Tâm trạng (--tam-trang; xem --liet-ke):
    sang-nhe    sáng nhẹ, thoáng: pad mỏng, đàn gảy rải, shaker nhẹ, chuông thưa         (~96 BPM, trưởng)
    am-ap       ấm, thân mật: đàn gảy ấm, bass mềm, shaker                                (~84 BPM)
    vui         tươi vui, nhảy: marimba, vỗ tay, hi-hat, bass lệch nhịp, chuông giai điệu  (~104 BPM)
    hoi-hop     hồi hộp, nghi vấn: drone trầm, tích tắc, bass nền, dâng dần vào mốc chốt   (~72 BPM, thứ)
    tram-lang   trầm, lắng, tự sự: piano thưa, pad dày, chậm                               (~66 BPM, thứ)
    cam-hung    dâng cao, truyền cảm hứng: pad, kick nhẹ, vỗ tay, đàn gảy, chuông, tăng dần (~100 BPM)
Khóa nhạc (--khoa): C, G, D, A, F, Bb, F#...; thêm "m" cho thứ (Am, Em, F#m...). Không chỉ khóa thì dùng C trưởng, riêng hoi-hop và tram-lang dùng C thứ.

Ví dụ:
    python soan_nhac.py -o nhac.wav --do-dai 30 --tam-trang sang-nhe --chot 27.2
    python soan_nhac.py -o nhac.wav --do-dai 20 --tam-trang hoi-hop --khoa Am --bpm 70 --chot 17.5
    python soan_nhac.py -o nhac.wav --do-dai 45 --tam-trang vui --bpm 108       # không chốt: tắt dần ở cuối
    python soan_nhac.py --liet-ke

Nghe thử trước khi ghép: soạn ngắn (10-15 giây) vài tâm trạng rồi chọn. Đổi --hat để ra biến thể khác.
Cần: numpy (không cần ffmpeg).
"""
from __future__ import annotations

import math
import os
import re
import sys

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np
    import _tong_hop as T
except Exception:
    np = None
    T = None

# Mỗi hợp âm: (độ lệch nửa cung so với chủ âm, 'M' trưởng / 'm' thứ)
TIEN_TRUONG = {"I-V-vi-IV": [(0, "M"), (7, "M"), (9, "m"), (5, "M")], "vi-IV-I-V": [(9, "m"), (5, "M"), (0, "M"), (7, "M")]}
TIEN_THU = {"i-VI-III-VII": [(0, "m"), (8, "M"), (3, "M"), (10, "M")], "i-i-VI-V": [(0, "m"), (0, "m"), (8, "M"), (7, "M")]}

TAM_TRANG = {
    "sang-nhe": dict(bpm=96, mac_dinh="trưởng", tt="I-V-vi-IV", cuong_do=(0.80, 1.00), mo_ta="sáng nhẹ, thoáng"),
    "am-ap": dict(bpm=84, mac_dinh="trưởng", tt="vi-IV-I-V", cuong_do=(0.85, 1.00), mo_ta="ấm, thân mật"),
    "vui": dict(bpm=104, mac_dinh="trưởng", tt="I-V-vi-IV", cuong_do=(0.85, 1.10), mo_ta="tươi vui, nhảy"),
    "hoi-hop": dict(bpm=72, mac_dinh="thứ", tt="i-i-VI-V", cuong_do=(0.60, 1.10), mo_ta="hồi hộp, nghi vấn"),
    "tram-lang": dict(bpm=66, mac_dinh="thứ", tt="i-VI-III-VII", cuong_do=(0.90, 0.90), mo_ta="trầm, lắng"),
    "cam-hung": dict(bpm=100, mac_dinh="trưởng", tt="I-V-vi-IV", cuong_do=(0.70, 1.15), mo_ta="dâng cao, truyền cảm hứng"),
}

NOTE = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}


def doc_khoa(s):
    """'C' -> (0, trưởng); 'Am' -> (9, thứ); 'F#m'; 'Bb'."""
    m = re.match(r"^([A-Ga-g])([#b]?)(m|min|M|maj)?$", s.strip())
    if not m:
        C.loi("--khoa '%s' không hiểu. Ví dụ: C, G, Bb, F#, Am, Em, F#m." % s)
    pc = NOTE[m.group(1).upper()] + (1 if m.group(2) == "#" else -1 if m.group(2) == "b" else 0)
    thu = m.group(3) in ("m", "min")
    return pc % 12, ("thứ" if thu else "trưởng")


# ---------------------------------------------------------------- nhạc cụ
def piano(f, d=2.2):
    t = T.tt(d)
    y = np.zeros_like(t)
    for h, a in ((1, 1.0), (2, 0.45), (3, 0.22), (4, 0.1), (5, 0.05)):
        y += a * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (1.3 + 0.9 * h))
    return y * np.minimum(1, t / 0.003) * 0.9


def pluck(f, d=0.6):
    t = T.tt(d)
    y = sum((1.0 / h) * np.sin(2 * np.pi * f * h * t) * np.exp(-t * (7 + 2.3 * h)) for h in range(1, 7))
    return y * np.minimum(1, t / 0.002)


def marimba(f, d=0.5):
    t = T.tt(d)
    return (np.sin(2 * np.pi * f * t) * np.exp(-t / 0.13) + 0.35 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t / 0.04)) * np.minimum(1, t / 0.002)


def bell(f, d=1.4):
    t = T.tt(d)
    m = np.sin(2 * np.pi * f * 3.5 * t) * 1.6 * np.exp(-t / 0.12)
    return np.sin(2 * np.pi * f * t + m) * np.exp(-t / 0.5) * np.minimum(1, t / 0.002)


def pad(f, d, att=1.2, rel=1.5):
    t = T.tt(d + rel)
    y = sum((1.0 / h) * (np.sin(2 * np.pi * f * 0.997 * h * t) + np.sin(2 * np.pi * f * 1.003 * h * t)) for h in range(1, 8) if f * h < 8000)
    env = np.minimum(1, t / att) * np.where(t > d, np.exp(-(t - d) / (rel / 4)), 1.0)
    return T.lp(y, 1700) * env * 0.4


def bass(f, d):
    t = T.tt(d + 0.1)
    y = np.sin(2 * np.pi * f * t) + 0.4 * np.sin(4 * np.pi * f * t)
    env = np.minimum(1, t / 0.02) * np.where(t > d, np.exp(-(t - d) / 0.06), 1.0)
    return y * env


def kick():
    t = T.tt(0.35)
    return np.sin(2 * np.pi * (120 * np.exp(-t * 28) + 45) * t) * np.exp(-t * 8.5)


def hat(rng):
    t = T.tt(0.07)
    return T.hp(rng.standard_normal(len(t)), 7000) * np.exp(-t / 0.018) * 0.8


def shaker(rng):
    t = T.tt(0.12)
    return T.hp(rng.standard_normal(len(t)), 5500) * np.minimum(1, t / 0.02) * np.exp(-t / 0.05) * 0.7


def clap(rng):
    t = T.tt(0.3)
    n = rng.standard_normal(len(t))
    env = np.zeros_like(t)
    for o in (0.0, 0.011, 0.023):
        i = int(o * T.SR)
        env[i:] += np.exp(-t[: len(t) - i] / 0.009)
    return T.bp(n, 900, 3800) * (env + np.exp(-t / 0.09) * 0.4)


def tick(rng):
    t = T.tt(0.05)
    return T.bp(rng.standard_normal(len(t)), 2500, 5500) * np.exp(-t / 0.008) * 0.6


def riser(d, rng):
    t = T.tt(d)
    return T.bp(rng.standard_normal(len(t)), 700, 6500) * (t / d) ** 2.2 * np.minimum(1, (d - t) / 0.03)


class Lop:
    def __init__(self, N):
        self.a = np.zeros(N)

    def them(self, t, y, g=1.0):
        T.dat_vao(self.a, y, t, g)


def hop_am(pc_goc, off, loai):
    """Trả (nốt bass midi, [3 nốt tam cung midi ở quãng giữa])."""
    r = 48 + (pc_goc + off) % 12            # 48..59
    tri = [r, r + (4 if loai == "M" else 3), r + 7]
    return r - 12, [n + 12 for n in tri]


def soan(a):
    rng = np.random.default_rng(a.hat)
    tm = TAM_TRANG[a.tam_trang]
    pc, mode = doc_khoa(a.khoa) if a.khoa else (0, tm["mac_dinh"])
    bpm = a.bpm or tm["bpm"]
    beat = 60.0 / bpm
    bar = 4 * beat
    D = a.do_dai
    N = int(D * T.SR)
    tiens = (TIEN_TRUONG if mode == "trưởng" else TIEN_THU)
    ten_tien = tm["tt"] if tm["tt"] in tiens else list(tiens)[0]
    if mode == "thứ" and tm["tt"] in TIEN_TRUONG:
        ten_tien = "i-VI-III-VII"
    if mode == "trưởng" and tm["tt"] in TIEN_THU:
        ten_tien = "vi-IV-I-V"
    tien = tiens[ten_tien]
    chot = a.chot
    grid0 = 0.0 if chot is None else chot - math.ceil(chot / bar) * bar
    mood = a.tam_trang
    L = {k: Lop(N) for k in ("pad", "bass", "pluck", "piano", "mar", "bell", "kick", "clap", "hat", "shk", "tick", "rise", "hit")}
    k = 0
    while True:
        t0 = grid0 + k * bar
        if t0 >= D or (chot is not None and t0 >= chot):
            break
        off, loai = tien[k % 4]
        bs, tri = hop_am(pc, off, loai)
        if mood == "sang-nhe":
            for n in tri:
                L["pad"].them(t0, pad(T.midi(n), bar, att=1.0, rel=1.2), 0.20)
            L["bass"].them(t0, bass(T.midi(bs), beat * 1.6), 0.30)
            L["bass"].them(t0 + 2.5 * beat, bass(T.midi(bs), beat * 0.9), 0.24)
            arp = [tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[0] + 24, tri[1] + 12]
            for i, n in enumerate(arp):
                L["pluck"].them(t0 + i * beat / 2, pluck(T.midi(n), beat * 0.9), 0.16)
            if k % 2 == 1:
                L["bell"].them(t0 + 1.5 * beat, bell(T.midi(tri[2] + 24), 1.4), 0.10)
            for i in range(8):
                L["shk"].them(t0 + i * beat / 2 + beat / 4, shaker(rng), 0.06)
        elif mood == "am-ap":
            for n in tri:
                L["pad"].them(t0, pad(T.midi(n), bar, att=0.8, rel=1.0), 0.20)
            L["bass"].them(t0, bass(T.midi(bs), beat * 1.6), 0.32)
            L["bass"].them(t0 + 2.5 * beat, bass(T.midi(bs), beat * 0.9), 0.26)
            arp = [tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[0] + 12, tri[1] + 12]
            for i, n in enumerate(arp):
                L["pluck"].them(t0 + i * beat / 2, pluck(T.midi(n), beat * 0.9), 0.24)
            for i in range(8):
                L["shk"].them(t0 + i * beat / 2 + beat / 4, shaker(rng), 0.07)
        elif mood == "vui":
            for n in tri + [tri[0] + 12]:
                L["pad"].them(t0, pad(T.midi(n), bar, att=0.4, rel=0.8), 0.18)
            L["bass"].them(t0, bass(T.midi(bs), beat * 1.4), 0.34)
            L["bass"].them(t0 + 2.5 * beat, bass(T.midi(bs), beat * 0.9), 0.30)
            L["bass"].them(t0 + 3.5 * beat, bass(T.midi(bs + 7), beat * 0.4), 0.20)
            for bi, idx in ((0.5, 1), (1.0, 2), (1.5, 1), (2.5, 1), (3.0, 0), (3.5, 2)):
                L["mar"].them(t0 + bi * beat, marimba(T.midi(tri[idx] + 12)), 0.30)
            for i in range(8):
                L["pluck"].them(t0 + i * beat / 2, pluck(T.midi(tri[i % 3] + 12), beat * 0.8), 0.14)
                L["hat"].them(t0 + i * beat / 2, hat(rng), 0.10)
                L["shk"].them(t0 + i * beat / 2 + beat / 4, shaker(rng), 0.07)
            for bt in (1, 3):
                L["clap"].them(t0 + bt * beat, clap(rng), 0.12)
            if k % 2 == 1:
                for bi, n in ((0, tri[2] + 24), (1.5, tri[1] + 24), (2.5, tri[2] + 24)):
                    L["bell"].them(t0 + bi * beat, bell(T.midi(n)), 0.12)
        elif mood == "hoi-hop":
            for n in tri:
                L["pad"].them(t0, pad(T.midi(n - 12), bar, att=1.0, rel=1.2), 0.30)
            L["bass"].them(t0, bass(T.midi(bs), bar * 0.96), 0.34)
            for i in range(8):
                L["tick"].them(t0 + i * bar / 8, tick(rng), 0.06 + 0.012 * min(max(k, 0), 6))
            L["piano"].them(t0 + 0.05, piano(T.midi(tri[2] + 12), 2.0), 0.20)
        elif mood == "tram-lang":
            for n in tri:
                L["pad"].them(t0, pad(T.midi(n - 12), bar, att=1.5, rel=1.5), 0.26)
            L["bass"].them(t0, bass(T.midi(bs), bar * 0.95), 0.24)
            for i, n in enumerate([tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12]):
                L["piano"].them(t0 + i * beat + 0.05, piano(T.midi(n), 2.0), 0.30 if i == 0 else 0.20)
        elif mood == "cam-hung":
            for n in tri + [tri[0] + 12]:
                L["pad"].them(t0, pad(T.midi(n), bar, att=0.6, rel=1.0), 0.22)
            L["bass"].them(t0, bass(T.midi(bs), beat * 1.5), 0.34)
            L["bass"].them(t0 + 2.5 * beat, bass(T.midi(bs), beat * 0.9), 0.27)
            arp = [tri[0] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[2] + 12, tri[1] + 12, tri[2] + 24, tri[1] + 12]
            for i, n in enumerate(arp):
                L["pluck"].them(t0 + i * beat / 2, pluck(T.midi(n), beat * 0.8), 0.18)
            if k >= 2:
                for bt in (0, 2):
                    L["kick"].them(t0 + bt * beat, kick(), 0.30)
                for bt in (1, 3):
                    L["clap"].them(t0 + bt * beat, clap(rng), 0.10)
                for i in range(8):
                    L["hat"].them(t0 + i * beat / 2, hat(rng), 0.08)
            if k >= 1:
                for bi, n in ((0, tri[0] + 24), (2.0, tri[2] + 24), (3.0, tri[1] + 24)):
                    L["bell"].them(t0 + bi * beat, bell(T.midi(n)), 0.12)
        k += 1
    if chot is not None and mood in ("hoi-hop", "cam-hung"):
        L["rise"].them(chot - min(2.2, chot * 0.8), riser(min(2.2, chot * 0.8), rng), 0.22 if mood == "cam-hung" else 0.26)

    # ---- hợp âm chốt
    cuoi = D - chot if chot is not None else 0
    if chot is not None:
        loai = "M" if mode == "trưởng" else "m"
        bs, tri = hop_am(pc, 0, loai)
        tau = max(0.9, cuoi / 3.0)
        d_ngan = cuoi + 0.1
        t = T.tt(d_ngan)
        env = np.exp(-t / tau) * np.minimum(1, t / 0.01)
        thanh = np.zeros_like(t)
        for n in tri + [tri[0] + 12, tri[1] + 12, bs + 12]:
            f = T.midi(n)
            thanh += (np.sin(2 * np.pi * f * 0.997 * t) + np.sin(2 * np.pi * f * 1.003 * t) + 0.3 * np.sin(2 * np.pi * 2 * f * t)) / 2.0
        thanh = T.lp(thanh, 2600) * env
        thanh /= (np.max(np.abs(thanh)) + 1e-9)
        L["hit"].them(chot, thanh, 0.45)
        for n in tri + [tri[0] + 12]:
            L["hit"].them(chot, piano(T.midi(n), min(4.0, cuoi + 0.5)), 0.22)
        L["hit"].them(chot, bass(T.midi(bs), min(2.5, cuoi)), 0.36)
        tsub = T.tt(0.9)
        sub = np.sin(2 * np.pi * (46 + 30 * np.exp(-tsub / 0.08)) * tsub) * np.exp(-tsub / 0.3)
        L["hit"].them(chot, sub, 0.28)
        L["hit"].them(chot, bell(T.midi((tri[2] if mode == "thứ" else tri[1]) + 24), min(3.0, cuoi + 0.3)), 0.16)

    nen = sum(L[k_].a for k_ in L if k_ != "hit")
    nen = T.lp(nen, 9000)
    tx = np.arange(N) / float(T.SR)
    c0, c1 = tm["cuong_do"]
    nen = nen * np.interp(tx, [0, D], [c0, c1])
    if chot is not None:
        mat_na = np.ones(N)
        i_ch = int(chot * T.SR)
        mat_na[i_ch:] = 0.0
        n_dip = int(0.12 * T.SR)
        n_xuong = int(0.015 * T.SR)
        mat_na[max(0, i_ch - n_dip):i_ch] = np.linspace(1.0, 0.35, min(n_dip, i_ch))[: i_ch - max(0, i_ch - n_dip)]
        mat_na[max(0, i_ch - n_xuong):i_ch] *= np.linspace(1, 0, min(n_xuong, i_ch))[: i_ch - max(0, i_ch - n_xuong)]
        nen = nen * mat_na
    mono = nen + L["hit"].a
    if not a.khong_de_giong:
        mono = T.muc_giua(mono, -4.0)
    fv, fr = int(a.fade_vao * T.SR), int(a.fade_ra * T.SR)
    if fv > 0:
        mono[:fv] *= np.linspace(0, 1, fv)
    if fr > 0:
        fr = min(fr, N)
        mono[-fr:] *= np.linspace(1, 0, fr)
    mono = mono / (np.max(np.abs(mono)) + 1e-9) * 0.7
    st = np.stack([mono, np.roll(mono, int(0.0006 * T.SR))])
    return st, dict(bpm=bpm, khoa=a.khoa or "C", che_do=mode, tien=ten_tien, bar=bar, grid0=grid0)


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("-o", "--ra", metavar="TEP.wav", help="tệp WAV ra (48 kHz stereo)")
    ap.add_argument("--do-dai", type=float, default=20.0, help="độ dài nhạc, giây (mặc định 20)")
    ap.add_argument("--tam-trang", choices=sorted(TAM_TRANG), default="sang-nhe", help="tâm trạng (mặc định sang-nhe)")
    ap.add_argument("--bpm", type=float, help="nhịp/phút (mặc định theo tâm trạng)")
    ap.add_argument("--khoa", help="khóa nhạc: C, G, Bb, Am, F#m... (mặc định C trưởng; hoi-hop và tram-lang mặc định C thứ)")
    ap.add_argument("--chot", type=float, metavar="GIÂY", help="giây mà hợp âm chốt rơi vào; sau đó nhạc chỉ còn hợp âm ngân tắt dần")
    ap.add_argument("--hat", type=int, default=7, help="hạt ngẫu nhiên cho tiếng nhiễu (mặc định 7)")
    ap.add_argument("--fade-vao", type=float, default=0.6, help="mờ vào, giây (mặc định 0,6)")
    ap.add_argument("--fade-ra", type=float, default=2.0, help="mờ ra cuối tệp, giây (mặc định 2)")
    ap.add_argument("--khong-de-giong", action="store_true", help="không hạ dải giữa (mặc định có hạ để chừa chỗ cho giọng)")
    ap.add_argument("--liet-ke", action="store_true", help="liệt kê tâm trạng rồi thoát")
    a = ap.parse_args()
    if a.liet_ke:
        for k, v in TAM_TRANG.items():
            C.in_("  %-10s %-28s %d BPM, mặc định %s" % (k, v["mo_ta"], v["bpm"], v["mac_dinh"]))
        return
    C.yeu_cau("numpy", np, "soan_nhac.py")
    if not a.ra:
        C.loi("Thiếu -o TEP.wav.")
    if a.do_dai < 3:
        C.loi("--do-dai tối thiểu 3 giây.")
    if a.chot is not None and not (1.0 <= a.chot <= a.do_dai - 0.3):
        C.loi("--chot phải nằm trong khoảng 1,0 đến %.1f giây (độ dài nhạc trừ 0,3)." % (a.do_dai - 0.3))
    st, thongtin = soan(a)
    C.ghi_wav(a.ra, st, T.SR)
    C.in_("Đã ghi %s: %.1f s, %s, %.0f BPM, khóa %s %s, tiến trình %s%s" % (
        a.ra, a.do_dai, a.tam_trang, thongtin["bpm"], thongtin["khoa"], thongtin["che_do"], thongtin["tien"],
        (", hợp âm chốt tại %.2f s" % a.chot) if a.chot is not None else ", tắt dần ở cuối"))
    if a.chot is not None:
        C.in_("  (lưới nhịp: ô nhịp %.3f s, hợp âm chốt rơi đúng đầu một ô nhịp)" % thongtin["bar"])


if __name__ == "__main__":
    main()
