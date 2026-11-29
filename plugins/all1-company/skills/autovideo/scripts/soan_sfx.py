# -*- coding: utf-8 -*-
"""Soạn dòng thời gian hiệu ứng âm (SFX) từ một JSON: TỰ TỔNG HỢP bằng numpy (không dùng mẫu âm thanh có sẵn nên không dính bản quyền)
hoặc xếp FILE từ thư viện `thu-vien-sfx/` (cue có khóa "id" hoặc "file").

Mỗi hiệu ứng là một "cue" {"t": giây đặt, "f": loại, "g": hệ số to nhỏ, ...tham số riêng}. Ra một file WAV 48 kHz stereo dài đúng --tong giây,
để ghep_cuoi.py trộn vào bản cuối. g = 1,0 ứng với đỉnh khoảng -9 dBFS (giọng sau khi cân ở -17 LUFS thì mức này kín đáo; hạ g xuống 0,5-0,7 cho SFX dịu).

Các loại (xem thêm: python soan_sfx.py --liet-ke):
    whoosh   vụt: nhiễu quét từ trầm lên cao (hoặc xuống), dùng khi chuyển cảnh, thẻ/chữ bay vào     d (0,6), huong "len"|"xuong"
    boom     cú đập trầm, đuôi vang dài (nhấn khoảnh khắc kịch tính)                                  d (3,0)
    braam    cú "braam" kiểu phim hồi hộp: dày, thô, trầm-trung                                        d (2,5)
    tick     đồng hồ tích-tắc, vào/ra mờ (đếm ngược, căng thẳng)                                       d (3,0), bpm (60)
    inhale   tiếng hít vào/nhiễu dâng lên trước cú đập                                                 d (1,0)
    drone    nền ngân trầm kéo dài, đang dâng, hơi bất ổn                                              d (4,0), tan_so (55 Hz)
    ding     tiếng chuông/"ting" sáng cho một ý hiện ra hoặc câu chốt                                  tan_so (1318,5 Hz), d (1,6)
    heart    nhịp tim hai nhịp "thịch-thịch"                                                           n (2 nhịp), chu_ky (0,95 s)
    bloom    nở ấm nhẹ (hợp âm trưởng trầm) cho khoảnh khắc tích cực, rất kín đáo                      d (2,4)
    pop      blip ngắn cho một lần đếm/tick                                                            (không tham số)
    riser    nhiễu dâng dần, dẫn vào một cú nhấn                                                       d (2,0)
Tham số chung: "pan" từ -1 (trái) đến 1 (phải), mặc định giữa (whoosh tự lướt trái sang phải).

Cue lấy từ THƯ VIỆN SFX (tìm bằng tim_sfx.py): thay khóa "f" bằng một trong hai khóa sau
    "id": mã Mixkit trong MUC-LUC.csv (ví dụ 1489)     hoặc     "file": đường dẫn trong thư viện (ví dụ "04-hook-choi-tai/04_900_sci-fi-click.mp3") hay tuyệt đối
    tùy chọn: "ss" (bắt đầu từ giây thứ mấy của file), "d" (chỉ lấy d giây), "g" như trên. Mọi file được chuẩn hóa đỉnh trước khi nhân g nên file đỉnh vượt 0 dBFS không còn vấn đề.
Thư viện tìm theo thứ tự: --thu-vien, biến AUTOVIDEO_SFX_DIR, ~/.autovideo/thu-vien-sfx, rồi thu-vien-sfx cạnh scripts/.

Ví dụ timeline (sfx.json):
    [{"t": 0.0, "f": "drone", "g": 0.5, "d": 6},
     {"t": 5.4, "f": "inhale", "g": 0.6, "d": 0.9},
     {"t": 6.3, "f": "boom", "g": 1.0},
     {"t": 9.8, "f": "whoosh", "g": 0.6},
     {"t": 12.0, "f": "ding", "g": 0.5},
     {"t": 0.3, "id": 1489, "g": 0.5}]            # file thư viện, mã Mixkit 1489
Dùng:
    python soan_sfx.py sfx.json -o sfx.wav --tong 15
    python soan_sfx.py --mau boom -o thu-boom.wav       # làm thử MỘT hiệu ứng để nghe
    python soan_sfx.py --liet-ke

Cần: numpy (không cần ffmpeg).
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np
    import _tong_hop as T
except Exception:
    np = None
    T = None

PEAK = 0.35
THU_VIEN_CHI_DINH = None    # --thu-vien
_MUC_LUC = {}


def _chuan(y, rng=None):
    return y / (np.max(np.abs(y)) + 1e-9)


def braam_lop(n):
    """Lớp trầm-trung 55-165 Hz + hài, nghe được cả trên loa điện thoại."""
    t = np.arange(n) / float(T.SR)

    def saw(f):
        return 2 * ((f * t) % 1.0) - 1
    y = sum(a * (saw(f * 1.004) + saw(f * 0.996)) for f, a in ((55.0, 1.0), (82.41, 0.8), (110.0, 0.9), (164.82, 0.5)))
    y = T.lp(y, 1300) * np.exp(-t / 0.6) * np.minimum(1, t / 0.012)
    return _chuan(y)


def sfx_boom(it, rng):
    d = float(it.get("d", 3.0))
    t = T.tt(d)
    f = 33 + 30 * np.exp(-t / 0.10)
    sub = np.sin(2 * np.pi * np.cumsum(f) / T.SR) * np.exp(-t / 0.95)
    thump = T.lp(T.nhieu(len(t), rng), 170) * np.exp(-t / 0.11)
    body = np.sin(2 * np.pi * 78 * t) * np.exp(-t / 0.28) * 0.5
    crack = T.bp(T.nhieu(len(t), rng), 900, 4200) * np.exp(-t / 0.018) * 0.22
    y = np.tanh(1.6 * (sub * 0.9 + thump * 0.8 + body + crack + 0.5 * braam_lop(len(t))))
    y *= np.minimum(1, t / 0.003)
    return T.vang(y, rt=2.8, wet=0.38, dark=2600, rng=rng)


def sfx_braam(it, rng):
    d = float(it.get("d", 2.5))
    n = int(d * T.SR)
    y = braam_lop(n)
    t = T.tt(d)
    y = y * (0.6 + 0.4 * np.exp(-t / 1.2))
    return T.vang(y, rt=2.2, wet=0.35, dark=2400, rng=rng)


def sfx_whoosh(it, rng):
    d = float(it.get("d", 0.6))
    len_ = str(it.get("huong", "len")) != "xuong"
    t = T.tt(d)
    n = T.nhieu(len(t), rng)
    cs = np.geomspace(250, 7000, 10)
    y = np.zeros(len(t))
    for k, fk in enumerate(cs):
        frac = k / float(len(cs) - 1)
        tk = d * (0.1 + 0.8 * (frac if len_ else 1 - frac))
        g = np.exp(-(((t - tk) / (0.10 * d + 0.02)) ** 2))
        y += T.bp(n, fk / 1.35, fk * 1.35) * g / np.sqrt(fk / 1000.0)      # chia căn tần số: các dải trầm và cao to ngang nhau
    y *= np.sin(np.pi * t / d) ** 1.4
    st = T.vang(_chuan(y), rt=0.6, wet=0.15, rng=rng)
    p = np.linspace(-0.6, 0.6, st.shape[1])
    st[0] *= np.sqrt((1 - p) / 2 + 0.25)
    st[1] *= np.sqrt((1 + p) / 2 + 0.25)
    return st


def sfx_tick(it, rng):
    d = float(it.get("d", 3.0))
    bpm = float(it.get("bpm", 60))
    n = int(d * T.SR)
    y = np.zeros(n)
    per = 60.0 / bpm
    k = 0
    while k * per < d - 0.05:
        c = T.tt(0.09)
        f0 = 2300 if k % 2 == 0 else 1750
        c_ = (T.bp(T.nhieu(len(c), rng), 1400, 5200) * np.exp(-c / 0.006) + np.sin(2 * np.pi * f0 * c) * np.exp(-c / 0.012) * 0.7) * (1.0 if k % 2 == 0 else 0.8)
        i = int(k * per * T.SR)
        y[i:i + len(c_)] += c_[: n - i]
        k += 1
    t = T.tt(d)
    y *= np.minimum(1, t / 0.5) * np.minimum(1, (d - t) / 0.6)
    return T.vang(y * 0.7, rt=0.9, wet=0.2, dark=5000, rng=rng)


def sfx_inhale(it, rng):
    d = float(it.get("d", 1.0))
    t = T.tt(d)
    n = T.nhieu(len(t), rng)
    r = t / d
    y = T.lp(n, 600) * r ** 1.6 * 0.9 + T.bp(n, 600, 2400) * r ** 2.4 * 0.6 + T.hp(n, 2400) * r ** 3.2 * 0.25
    y *= np.minimum(1, (d - t) / 0.02)
    return T.vang(y, rt=1.2, wet=0.25, dark=4000, rng=rng)


def sfx_drone(it, rng):
    d = float(it.get("d", 4.0))
    f0 = float(it.get("tan_so", 55.0))
    t = T.tt(d)
    y = np.zeros_like(t)
    for r, a in ((1.0, 1.0), (1.498, 0.7), (2.0, 0.55), (2.378, 0.32), (2.828, 0.14)):    # gốc + quãng 5, 8, 3 thứ, 4 tăng: căng
        y += a * (np.sin(2 * np.pi * f0 * r * 0.998 * t) + np.sin(2 * np.pi * f0 * r * 1.002 * t + 1.3))
    trem = 1 + 0.12 * np.sin(2 * np.pi * 0.27 * t)
    env = np.minimum(1, t / (0.45 * d)) ** 1.5 * np.minimum(1, (d - t) / (0.35 * d))
    y = T.lp(y, 700) * env * trem
    y /= np.max(np.abs(y)) + 1e-9
    return T.vang(y * 0.8, rt=2.0, wet=0.30, dark=2200, rng=rng)


def sfx_ding(it, rng):
    f = float(it.get("tan_so", 1318.5))
    d = float(it.get("d", 1.6))
    t = T.tt(d)
    y = np.sin(2 * np.pi * f * t + 1.4 * np.sin(2 * np.pi * f * 3.5 * t) * np.exp(-t / 0.1)) * np.exp(-t / 0.55) * np.minimum(1, t / 0.002)
    y += 0.35 * np.sin(2 * np.pi * f * 2.0 * t) * np.exp(-t / 0.35)
    return T.vang(y, rt=2.0, wet=0.35, dark=6000, rng=rng)


def sfx_heart(it, rng):
    beats = int(it.get("n", 2))
    period = float(it.get("chu_ky", 0.95))
    n = int((beats * period + 1.2) * T.SR)
    y = np.zeros(n)
    for b in range(beats):
        for off, a in ((0.0, 1.0), (0.27, 0.65)):
            c = T.tt(0.22)
            th = (np.sin(2 * np.pi * (52 + 10 * np.exp(-c / 0.03)) * c) * np.exp(-c / 0.07) + T.lp(T.nhieu(len(c), rng), 140) * np.exp(-c / 0.03) * 0.5) * a * (1 - 0.18 * b)
            i = int((b * period + off) * T.SR)
            y[i:i + len(th)] += th[: n - i]
    return T.vang(np.tanh(1.4 * y), rt=1.4, wet=0.22, dark=1800, rng=rng)


def sfx_bloom(it, rng):
    d = float(it.get("d", 2.4))
    t = T.tt(d)
    y = np.zeros_like(t)
    for f, a in ((130.81, 1.0), (196.0, 0.7), (261.63, 0.55), (329.63, 0.45), (392.0, 0.25)):
        y += a * (np.sin(2 * np.pi * f * 0.999 * t) + np.sin(2 * np.pi * f * 1.001 * t + 0.7))
    env = np.minimum(1, t / 0.55) ** 1.4 * np.exp(-np.maximum(0, t - 0.55) / 0.9)
    y = T.lp(y, 1800) * env
    y /= np.max(np.abs(y)) + 1e-9
    return T.vang(y * 0.8, rt=2.6, wet=0.4, dark=3000, rng=rng)


def sfx_pop(it, rng):
    t = T.tt(0.09)
    y = np.sin(2 * np.pi * (520 * np.exp(-t * 16) + 360) * t) * np.exp(-t * 34)
    return np.stack([y, y])


def sfx_riser(it, rng):
    d = float(it.get("d", 2.0))
    t = T.tt(d)
    n = T.nhieu(len(t), rng)
    y = T.bp(n, 700, 6500) * (t / d) ** 2.2
    y *= np.minimum(1, (d - t) / 0.03 + 0.0)
    return np.stack([y, y])


LOAI = {
    "whoosh": (sfx_whoosh, "vụt khi chuyển cảnh"), "boom": (sfx_boom, "cú đập trầm"), "braam": (sfx_braam, "braam hồi hộp"),
    "tick": (sfx_tick, "đồng hồ tích-tắc"), "inhale": (sfx_inhale, "hít vào dâng lên"), "drone": (sfx_drone, "nền ngân trầm"),
    "ding": (sfx_ding, "chuông ting"), "heart": (sfx_heart, "nhịp tim"), "bloom": (sfx_bloom, "nở ấm"), "pop": (sfx_pop, "blip ngắn"),
    "riser": (sfx_riser, "nhiễu dâng"),
}


def tao_tu_thu_vien(it):
    """Đọc một file từ thư viện SFX theo "id" (mã Mixkit) hoặc "file". Trả mảng (2, n) 48 kHz."""
    goc = C.thu_muc_thu_vien_sfx(THU_VIEN_CHI_DINH)
    if "file" in it:
        p = Path(str(it["file"]))
        if not p.is_absolute():
            p = goc / p
    else:
        if not _MUC_LUC:
            for r in C.doc_muc_luc_sfx(goc):
                _MUC_LUC[str(r.get("id_mixkit", "")).strip()] = r["file"]
        k = str(it["id"]).strip()
        if k not in _MUC_LUC:
            C.loi("Không có mã Mixkit '%s' trong MUC-LUC.csv (tìm bằng: python tim_sfx.py --tu <từ khóa>)." % k)
        p = goc / _MUC_LUC[k]
    if not p.is_file():
        C.loi("Không thấy file SFX: %s" % p)
    y = C.doc_am(str(p), sr=T.SR, kenh=2, ss=it.get("ss"), t=it.get("d"))
    if y.size == 0:
        C.loi("Không đọc được âm thanh từ %s" % p)
    return y.astype("float64")


def tao_cue(it, rng):
    if "f" not in it and "loai" not in it and ("id" in it or "file" in it):
        ten = "thuvien"
        y = tao_tu_thu_vien(it)
    else:
        ten = str(it.get("f", it.get("loai", ""))).lower()
        if ten not in LOAI:
            C.loi("Loại hiệu ứng '%s' không có. Các loại: %s (hoặc dùng khóa \"id\"/\"file\" để lấy từ thư viện)" % (ten, ", ".join(sorted(LOAI))))
        y = LOAI[ten][0](it, rng)
    y = y / (np.max(np.abs(y)) + 1e-9) * PEAK * float(it.get("g", 1.0))
    # lướt kênh theo "pan" (trừ whoosh đã tự lướt)
    if "pan" in it and ten != "whoosh":
        p = max(-1.0, min(1.0, float(it["pan"])))
        y[0] *= np.sqrt((1 - p) / 2.0) * np.sqrt(2)
        y[1] *= np.sqrt((1 + p) / 2.0) * np.sqrt(2)
    f = int(0.004 * T.SR)
    y[:, :f] *= np.linspace(0, 1, f)
    y[:, -f:] *= np.linspace(1, 0, f)
    return y


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("timeline", nargs="?", help="tệp JSON danh sách cue (bỏ trống khi dùng --mau hoặc --liet-ke)")
    ap.add_argument("-o", "--ra", metavar="TEP.wav", help="tệp WAV ra")
    ap.add_argument("--tong", type=float, help="độ dài tệp ra, giây (mặc định vừa đủ tới cue cuối + đuôi vang)")
    ap.add_argument("--mau", metavar="LOẠI", help="làm thử một hiệu ứng ở giây 0 (ra --ra)")
    ap.add_argument("--liet-ke", action="store_true", help="in danh sách loại hiệu ứng rồi thoát")
    ap.add_argument("--thu-vien", metavar="THƯ_MỤC", help="thư mục thư viện SFX (mặc định: tự tìm, xem đầu tệp)")
    ap.add_argument("--hat", type=int, default=11, help="hạt ngẫu nhiên: đổi số này ra biến thể khác (mặc định 11)")
    a = ap.parse_args()

    if a.liet_ke:
        for k in sorted(LOAI):
            C.in_("  %-8s %s" % (k, LOAI[k][1]))
        C.in_("Chi tiết tham số: xem đầu tệp (python soan_sfx.py --help).")
        return
    C.yeu_cau("numpy", np, "soan_sfx.py")
    global THU_VIEN_CHI_DINH
    THU_VIEN_CHI_DINH = a.thu_vien
    if not a.ra:
        C.loi("Thiếu -o TEP.wav.")
    rng = np.random.default_rng(a.hat)
    if a.mau:
        cues = [{"t": 0.0, "f": a.mau, "g": 1.0}]
    else:
        if not a.timeline:
            C.loi("Thiếu tệp timeline JSON (hoặc dùng --mau LOẠI). Xem: python soan_sfx.py --help")
        C.phai_co_tep(a.timeline, "timeline JSON")
        try:
            j = json.loads(Path(a.timeline).read_text(encoding="utf-8"))
        except ValueError as e:
            C.loi("JSON lỗi: %s" % e)
        if isinstance(j, dict):
            if a.tong is None and j.get("tong"):
                a.tong = float(j["tong"])
            j = j.get("cue") or j.get("cues") or j.get("sfx") or []
        cues = j
    if not cues:
        C.loi("Không có cue nào.")
    mang = []
    for it in cues:
        if "t" not in it:
            C.loi("Cue thiếu khóa 't' (giây): %s" % it)
        mang.append((max(0.0, float(it["t"])), tao_cue(it, rng)))
    het = max(t + y.shape[1] / float(T.SR) for t, y in mang)
    tong = a.tong if a.tong else het + 0.1
    N = int(tong * T.SR) + T.SR
    mix = np.zeros((2, N))
    for t, y in mang:
        T.dat_vao(mix, y, t)
    mix = np.tanh(mix * 1.2) / 1.2
    mix = mix[:, : int(tong * T.SR)]
    C.ghi_wav(a.ra, mix, T.SR)
    C.in_("Đã ghi %s: %.1f s, %d cue, đỉnh %.1f dBFS" % (a.ra, tong, len(mang), 20 * np.log10(max(1e-9, float(np.max(np.abs(mix)))))))


if __name__ == "__main__":
    main()
