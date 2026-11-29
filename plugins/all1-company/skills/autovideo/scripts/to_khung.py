# -*- coding: utf-8 -*-
"""Tờ khung hình (contact sheet) từ một video: lấy N khung cách đều (hoặc cách nhau X giây, hoặc đúng các giây chỉ định),
xếp thành lưới ảnh có nhãn thời gian để người/agent liếc nhanh cả clip mà không phải xem hết.

Dùng để: soi clip AI vừa tạo (có méo tay/mặt, đổi cảnh, chữ lạ, dấu công cụ ở góc không), soi video mẫu khi phân tích,
soi bản cuối trước khi giao. Nhìn tờ khung xong, muốn xem sát chỗ nào thì chạy lại với --tai giây1,giây2.

Ví dụ:
    python to_khung.py clip.mp4                         # 12 khung, ra clip-khung.jpg ở thư mục hiện tại
    python to_khung.py clip.mp4 --so-khung 24 --cot 6 -o tong.jpg
    python to_khung.py clip.mp4 --moi 0.5 --tu 2 --den 6    # cứ 0,5 giây một khung, trong đoạn 2-6 s
    python to_khung.py clip.mp4 --tai 1.5,3.2,7 --rong-o 540  # đúng các giây này, ô to hơn

Cần: ffmpeg + numpy + opencv-python-headless. Mỗi tờ tối đa 24 khung (--toi-da-moi-to); nhiều hơn sẽ tách thành tờ -1, -2...
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np  # noqa: F401
except Exception:
    np = None
try:
    import cv2  # noqa: F401
except Exception:
    cv2 = None


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("video", help="tệp video cần soi")
    ap.add_argument("-o", "--ra", help="ảnh đầu ra .jpg/.png (mặc định: <tên-video>-khung.jpg ở thư mục hiện tại)")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--so-khung", type=int, default=12, help="số khung, chia đều trong đoạn (mặc định 12)")
    g.add_argument("--moi", type=float, metavar="GIÂY", help="cứ mỗi X giây lấy một khung")
    g.add_argument("--tai", metavar="G1,G2,...", help="đúng các giây này (có thể viết 1:02.5)")
    ap.add_argument("--tu", default="0", help="bắt đầu đoạn soi (giây, mặc định 0)")
    ap.add_argument("--den", help="kết thúc đoạn soi (giây, mặc định hết video)")
    ap.add_argument("--cot", type=int, default=4, help="số cột của lưới (mặc định 4)")
    ap.add_argument("--rong-o", type=int, default=320, help="bề rộng mỗi ô, px (mặc định 320)")
    ap.add_argument("--khong-nhan", action="store_true", help="không vẽ nhãn thời gian lên ô")
    ap.add_argument("--toi-da-moi-to", type=int, default=24, help="số khung tối đa mỗi tờ (mặc định 24)")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.yeu_cau("numpy", np, "to_khung.py")
    C.yeu_cau("opencv", cv2, "to_khung.py")
    tt = C.thong_tin(a.video)
    v = tt["video"]
    if not v:
        C.loi("'%s' không có hình." % a.video)
    dai = tt["dai"]
    fps = v["fps"] or 25.0
    cuoi = max(0.0, dai - 1.0 / fps)

    if a.tai:
        gio = C.doc_danh_sach_giay(a.tai)
    else:
        t0 = C.doc_giay(a.tu)
        t1 = C.doc_giay(a.den) if a.den else dai
        if t1 <= t0:
            C.loi("--den (%.2f) phải lớn hơn --tu (%.2f)." % (t1, t0))
        if a.moi:
            if a.moi <= 0:
                C.loi("--moi phải > 0.")
            gio = []
            t = t0
            while t < t1 - 1e-6:
                gio.append(t)
                t += a.moi
        else:
            n = max(1, a.so_khung)
            gio = [t0 + (i + 0.5) * (t1 - t0) / n for i in range(n)]
    gio = [min(max(0.0, t), cuoi) for t in gio]
    if not gio:
        C.loi("Không có giây nào để lấy khung.")

    w, h = C.kich_thuoc_phan_tich(v["w"], v["h"], a.rong_o)
    anh, nhan = [], []
    for t in gio:
        kh = None
        for f in C.doc_khung(a.video, w, h, ss=t):
            kh = f.copy()
            break
        if kh is None:
            continue
        anh.append(kh)
        nhan.append("%s #%d" % (C.giay_ra_chuoi(t), int(round(t * fps))))
    if not anh:
        C.loi("Không lấy được khung nào (kiểm tra tệp video).")

    ra = Path(a.ra) if a.ra else Path(Path(a.video).stem + "-khung.jpg")
    moi = max(1, a.toi_da_moi_to)
    to_so = [(anh[i:i + moi], nhan[i:i + moi]) for i in range(0, len(anh), moi)]
    for k, (an, nh) in enumerate(to_so):
        to = C.ghep_luoi(an, None if a.khong_nhan else nh, cot=min(a.cot, len(an)), rong_o=a.rong_o)
        dich = ra if len(to_so) == 1 else ra.with_name("%s-%d%s" % (ra.stem, k + 1, ra.suffix))
        C.ghi_anh(dich, to)
        C.in_("Đã ghi %s  (%d khung, %dx%d px)" % (dich, len(an), to.shape[1], to.shape[0]))
    C.in_("Video: %dx%d, %.2f fps, %.2f s. Giây đã lấy: %s" % (v["w"], v["h"], fps, dai, ", ".join("%.2f" % t for t in gio)))


if __name__ == "__main__":
    main()
