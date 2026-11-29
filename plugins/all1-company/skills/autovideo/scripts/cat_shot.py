# -*- coding: utf-8 -*-
"""Phát hiện ranh giới shot (chỗ cắt cảnh) trong clip, ghi ra JSON; tùy chọn đề xuất điểm cắt vào/ra không để "mảnh shot".

Vì sao cần: clip do AI tạo thường tự có nhiều shot (cắt cảnh ngay trong một clip 8-10 giây). Nếu bạn cắt clip ở giây bất kỳ,
đầu hoặc cuối đoạn dễ dính một mảnh shot 0,1-0,5 giây của cảnh khác, và khi dựng nó hiện ra như một cú chớp nhoáng khó chịu.
Cách tránh: cắt theo RANH GIỚI shot (hoặc cách ranh giới ít nhất ~0,9 giây) và canh theo lời thoại.

Cách làm: ffmpeg bộ lọc `scene` (so sánh khung kề nhau) -> danh sách giây có đổi cảnh -> chia thành các shot -> đánh dấu shot ngắn
hơn --manh (mặc định 0,9 s) là "mảnh". Nếu đưa thêm --loi (mốc từ do moc_tu.py ghi), script đề xuất ss/to cho dung_clip.py:
    vào  = (từ đầu tiên - 0,35 s); ra = (từ cuối cùng + 0,55 s)
    nếu phần còn lại của shot chứa điểm vào < --manh thì nhảy tới ranh giới kế (khi chưa cắt vào lời) hoặc lùi về đầu shot;
    nếu phần đã dùng của shot chứa điểm ra < --manh thì cắt về đầu shot đó (khi đã hết lời) hoặc kéo tới hết shot.

Ví dụ:
    python cat_shot.py clip.mp4
    python cat_shot.py clip1.mp4 clip2.mp4 -o shots.json --nguong 0.25
    python cat_shot.py clip.mp4 --loi clip-moc-tu.json -o shots.json --to-khung shots.jpg

Ghi chú: --nguong thấp (0,15) bắt được cả cú cắt êm nhưng dễ báo nhầm khi camera chuyển động mạnh; cao (0,35-0,4) chỉ bắt cú cắt gắt.
Chuyển cảnh mờ dần (dissolve) điểm số thấp nên có thể bị sót: xem lại bằng to_khung.py.
Cần: ffmpeg. Thêm numpy + opencv chỉ khi dùng --to-khung.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402


def tim_ranh_gioi(video, nguong):
    """Trả danh sách [(giây, điểm_cảnh)] mà ffmpeg thấy đổi cảnh."""
    loc = "select='gt(scene,%s)',metadata=mode=print:key=lavfi.scene_score:file=-" % nguong
    kq = C.ffmpeg(["-i", video, "-vf", loc, "-an", "-f", "null", "-"], log="error")
    # metadata=print:file=- ghi ra stdout của ffmpeg: "frame:N pts:.. pts_time:X" rồi "lavfi.scene_score=Y"
    ket = []
    t = None
    for dong in (kq.stdout or "").splitlines():
        m = re.search(r"pts_time:([0-9.]+)", dong)
        if m:
            t = float(m.group(1))
            continue
        m = re.search(r"lavfi\.scene_score=([0-9.]+)", dong)
        if m and t is not None:
            ket.append((round(t, 3), round(float(m.group(1)), 3)))
            t = None
    return ket


def chia_shot(ranh, dai, gan_dau=0.1):
    """Từ danh sách giây đổi cảnh -> danh sách (bắt đầu, kết thúc). Bỏ ranh giới sát đầu/cuối (< gan_dau giây)."""
    moc = [0.0] + [r for r in sorted(set(ranh)) if gan_dau < r < dai - gan_dau] + [round(dai, 3)]
    return [(moc[i], moc[i + 1]) for i in range(len(moc) - 1)]


def de_xuat_cat(shots, tu_dau, tu_cuoi, dai, truoc, sau, manh):
    """Điểm vào/ra chống mảnh shot, theo mốc lời. Trả (ss, to, ghi_chu)."""
    ghi_chu = []
    # điểm vào
    s0 = max(0.0, tu_dau - truoc)
    a, b = next(((x, y) for x, y in shots if x <= s0 < y), shots[-1])
    if b - s0 < manh and b < dai - 1e-6:
        if b <= tu_dau - 0.05:
            ss = b + 0.02
            ghi_chu.append("phần còn lại của shot chứa điểm vào chỉ %.2f s: nhảy qua ranh giới %.2f" % (b - s0, b))
        else:
            ss = a
            ghi_chu.append("lời bắt đầu sát ranh giới %.2f: lùi về đầu shot %.2f" % (b, a))
    else:
        ss = s0
    # điểm ra
    e0 = min(dai, tu_cuoi + sau)
    a, b = next(((x, y) for x, y in shots if x < e0 <= y), shots[-1])
    if e0 - a < manh and a > 0:
        if a >= tu_cuoi + 0.1:
            to = a
            ghi_chu.append("phần shot cuối chỉ %.2f s: cắt về đầu shot %.2f (đã hết lời)" % (e0 - a, a))
        else:
            to = b
            ghi_chu.append("lời còn trong shot cuối: kéo tới hết shot %.2f" % b)
    else:
        to = e0
    return round(ss, 2), round(to, 2), ghi_chu


def tim_tep_loi(arg, video):
    p = Path(arg)
    if p.is_file():
        return p
    if p.is_dir():
        st = Path(video).stem
        for ten in (st + ".json", st + ".words.json", "words-" + st + ".json", st + "-moc-tu.json"):
            if (p / ten).is_file():
                return p / ten
    return None


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("video", nargs="+", help="một hay nhiều clip")
    ap.add_argument("-o", "--ra", metavar="TEP.json", help="ghi kết quả ra JSON")
    ap.add_argument("--nguong", type=float, default=0.2, help="ngưỡng điểm đổi cảnh 0-1 (mặc định 0,2)")
    ap.add_argument("--manh", type=float, default=0.9, help="shot ngắn hơn số giây này bị coi là mảnh (mặc định 0,9)")
    ap.add_argument("--loi", metavar="TEP|THƯ_MỤC", help="mốc từ (moc_tu.py) để đề xuất điểm cắt; thư mục thì tìm <tên-clip>.json")
    ap.add_argument("--truoc", type=float, default=0.35, help="lấy trước từ đầu bao nhiêu giây (mặc định 0,35)")
    ap.add_argument("--sau", type=float, default=0.55, help="lấy sau từ cuối bao nhiêu giây (mặc định 0,55)")
    ap.add_argument("--het-loi", type=float, metavar="GIÂY", help="coi lời hết ở giây này (bỏ tiếng thừa cuối clip, ví dụ AI tự thêm 'Wow!')")
    ap.add_argument("--to-khung", metavar="TEP.jpg", help="ghi tờ ảnh: khung đầu mỗi shot, để nhìn xem mảnh là gì (cần numpy + opencv)")
    a = ap.parse_args()

    C.can_ffmpeg()
    if a.to_khung:
        try:
            import numpy  # noqa: F401
            import cv2  # noqa: F401
        except Exception:
            C.yeu_cau("numpy+opencv", None, "--to-khung")

    ket_qua = {"nguong": a.nguong, "manh_toi_thieu": a.manh, "clips": {}}
    for video in a.video:
        tt = C.thong_tin(video)
        dai = tt["dai"]
        fps = tt["video"]["fps"] if tt["video"] else 0
        diem = tim_ranh_gioi(video, a.nguong)
        shots = chia_shot([d[0] for d in diem], dai)
        ds = []
        for i, (b0, b1) in enumerate(shots):
            ds.append({"stt": i + 1, "bat_dau": round(b0, 2), "ket_thuc": round(b1, 2), "do_dai": round(b1 - b0, 2), "manh": (b1 - b0) < a.manh})
        muc = {"dai": round(dai, 3), "fps": round(fps, 3), "ranh_gioi": [round(d[0], 2) for d in diem if 0.1 < d[0] < dai - 0.1],
               "diem_ranh_gioi": [{"t": d[0], "diem": d[1]} for d in diem if 0.1 < d[0] < dai - 0.1], "shots": ds,
               "manh": [s["stt"] for s in ds if s["manh"]]}
        C.in_("=== %s  (%.2f s, %d shot)" % (video, dai, len(ds)))
        for s in ds:
            C.in_("  shot %d: %6.2f - %6.2f  (%.2f s)%s" % (s["stt"], s["bat_dau"], s["ket_thuc"], s["do_dai"], "   <- MẢNH (ngắn hơn %.1f s)" % a.manh if s["manh"] else ""))
        if a.loi:
            tep = tim_tep_loi(a.loi, video)
            if not tep:
                C.canh_bao("Không thấy mốc từ cho '%s' trong '%s' (bỏ qua đề xuất cắt)." % (video, a.loi))
            else:
                tu = C.doc_moc_tu(tep)
                if not tu:
                    C.canh_bao("Mốc từ rỗng cho '%s'." % video)
                else:
                    dau = tu[0]["s"]
                    cuoi = a.het_loi if a.het_loi else tu[-1]["e"]
                    ss, to, gc = de_xuat_cat(shots, dau, cuoi, dai, a.truoc, a.sau, a.manh)
                    muc["loi"] = {"dau": round(dau, 2), "cuoi": round(cuoi, 2)}
                    muc["diem_cat_de_xuat"] = {"ss": ss, "to": to, "do_dai": round(to - ss, 2), "ghi_chu": gc}
                    C.in_("  lời: %.2f - %.2f  ->  ĐỀ XUẤT CẮT ss=%.2f to=%.2f (%.2f s)" % (dau, cuoi, ss, to, to - ss))
                    for g in gc:
                        C.in_("    - " + g)
        if a.to_khung:
            dich = Path(a.to_khung)
            if len(a.video) > 1:
                dich = dich.with_name("%s-%s%s" % (dich.stem, Path(video).stem, dich.suffix))
            w, h = C.kich_thuoc_phan_tich(tt["video"]["w"], tt["video"]["h"], 320)
            anh, nhan = [], []
            for s in ds:
                t = s["bat_dau"] + min(0.1, s["do_dai"] / 2)
                for f in C.doc_khung(video, w, h, ss=t):
                    anh.append(f.copy())
                    nhan.append("shot%d %s-%s" % (s["stt"], C.giay_ra_chuoi(s["bat_dau"])[3:], C.giay_ra_chuoi(s["ket_thuc"])[3:]))
                    break
            if anh:
                C.ghi_anh(dich, C.ghep_luoi(anh, nhan, cot=min(5, len(anh)), rong_o=320))
                C.in_("  tờ khung đầu mỗi shot: %s" % dich)
        ket_qua["clips"][Path(video).name if len(a.video) == 1 or Path(video).name not in ket_qua["clips"] else str(video)] = muc
    if a.ra:
        C.ghi_json(a.ra, ket_qua)
        C.in_("Đã ghi " + a.ra)


if __name__ == "__main__":
    main()
