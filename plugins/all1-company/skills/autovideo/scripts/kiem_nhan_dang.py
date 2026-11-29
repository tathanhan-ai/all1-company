# -*- coding: utf-8 -*-
"""Xếp ảnh THAM CHIẾU của nhân vật cạnh các khung lấy từ clip/ảnh, cắt quanh vùng mặt, thành MỘT tờ để người hoặc agent đối chiếu bằng mắt.

Vì sao cần: nhân vật do AI tạo hay "trôi" giữa các clip (mặt, kiểu tóc, nốt ruồi, hình xăm, phụ kiện, dáng người, màu da). Soi từng clip rời rạc
rất khó thấy; đặt cạnh nhau trên một tờ thì lệch hiện ra ngay. Script CHỈ cắt và xếp ảnh. Nó KHÔNG nhận diện khuôn mặt bằng AI và KHÔNG
kết luận "giống/khác": việc so sánh do người hoặc agent nhìn tờ ảnh rồi tick bảng kiểm của riêng nhân vật đó.

Nguồn (NGUON) có thể là:
    clip.mp4@3.5      khung ở giây 3,5 của clip
    clip.mp4          không kèm giây: tự lấy --moi-clip khung (mặc định 3) ở 20 %, 50 %, 80 % độ dài
    anh.png / anh.jpg một ảnh
Cách cắt (--vung): mat (mặc định, mặt + tóc + cổ), nguoi (mặt + ngực, để soi áo/cổ/xăm), hoặc x0,y0,x1,y1 theo tỉ lệ khung (0-1) áp cho mọi ô nguồn.
Dò mặt bằng Haar (opencv); khung không dò thấy mặt thì dùng hộp --hop (mặc định 0.25,0,0.75,0.55) và ô đó có nhãn "KHONG THAY MAT".

Gợi ý khi nhìn tờ ảnh (tùy nhân vật): đường nét mặt/mắt/mũi/miệng, kiểu và màu tóc, nốt ruồi/sẹo/hình xăm đúng chỗ,
phụ kiện (kính, khuyên tai, băng đô), cổ áo/trang phục, tỉ lệ cơ thể, màu da và "nước ảnh" (ảnh thật hay bóng bẩy kiểu vẽ).
Ô nào lệch thì loại ảnh/clip đó và tạo lại.

Ví dụ:
    python kiem_nhan_dang.py -t nhan-vat/tham-chieu.png -o so-sanh.jpg clip1.mp4@2.5 clip2.mp4@3 clip3.mp4
    python kiem_nhan_dang.py -t mat.png ao-dai.png -o so-sanh.jpg clip1.mp4 --vung nguoi --cot 5

Cần: ffmpeg + numpy + opencv-python-headless.
"""
from __future__ import annotations

import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np
except Exception:
    np = None
try:
    import cv2
except Exception:
    cv2 = None

DUOI_ANH = (".png", ".jpg", ".jpeg", ".bmp", ".webp")


def cat_theo_tam(im, cx, cy, rong, cao):
    """Cắt cửa sổ rong x cao quanh tâm (cx, cy); phần ngoài ảnh tô đen."""
    h, w = im.shape[:2]
    x0, y0 = int(round(cx - rong / 2.0)), int(round(cy - cao / 2.0))
    x1, y1 = x0 + int(round(rong)), y0 + int(round(cao))
    pl, pt, pr, pb = max(0, -x0), max(0, -y0), max(0, x1 - w), max(0, y1 - h)
    if pl or pt or pr or pb:
        im = cv2.copyMakeBorder(im, pt, pb, pl, pr, cv2.BORDER_CONSTANT, value=(0, 0, 0))
        x0, x1, y0, y1 = x0 + pl, x1 + pl, y0 + pt, y1 + pt
    return im[y0:y1, x0:x1]


def mat_lon_nhat(im, cac_haar):
    xam = cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
    # dò trên bản thu nhỏ (rộng <= 800) cho nhanh, rồi quy lại
    h, w = xam.shape[:2]
    he_so = min(1.0, 800.0 / w)
    nho = cv2.resize(xam, (int(w * he_so), int(h * he_so)), interpolation=cv2.INTER_AREA) if he_so < 1 else xam
    bs = C.tim_mat(nho, cac_haar, nho_nhat=0.05)
    if not bs:
        return None
    x, y, bw, bh = max(bs, key=lambda b: b[2] * b[3])
    return (x / he_so, y / he_so, bw / he_so, bh / he_so)


def cat_o(im, vung, hop, cac_haar, tw, th):
    """Trả (ô ảnh tw x th, có_dò_được_mặt)."""
    h, w = im.shape[:2]
    if isinstance(vung, tuple):
        x0, y0, x1, y1 = vung
        c = im[int(h * y0):max(int(h * y1), int(h * y0) + 1), int(w * x0):max(int(w * x1), int(w * x0) + 1)]
        return khung_o(c, tw, th), True
    m = mat_lon_nhat(im, cac_haar)
    if m is None:
        x0, y0, x1, y1 = hop
        c = im[int(h * y0):int(h * y1), int(w * x0):int(w * x1)]
        return khung_o(c, tw, th), False
    x, y, bw, bh = m
    cx = x + bw / 2.0
    if vung == "nguoi":
        rong, cao = bw * 2.6, bw * 2.6 * th / tw
        cy = y + bh / 2.0 + bh * 0.95
    else:
        rong, cao = bw * 1.9, bw * 1.9 * th / tw
        cy = y + bh / 2.0 + bh * 0.1
    c = cat_theo_tam(im, cx, cy, rong, cao)
    return cv2.resize(c, (tw, th), interpolation=cv2.INTER_AREA), True


def khung_o(c, tw, th):
    """Đặt ảnh c vào ô tw x th giữ tỉ lệ, viền đen."""
    h, w = c.shape[:2]
    he_so = min(tw / float(w), th / float(h))
    nw, nh = max(1, int(w * he_so)), max(1, int(h * he_so))
    r = cv2.resize(c, (nw, nh), interpolation=cv2.INTER_AREA)
    o = np.zeros((th, tw, 3), np.uint8)
    o[(th - nh) // 2:(th - nh) // 2 + nh, (tw - nw) // 2:(tw - nw) // 2 + nw] = r
    return o


def nap_nguon(sp, moi_clip):
    """sp: ảnh, clip@giây hoặc clip. Trả danh sách (ảnh BGR, giây|None, nhãn)."""
    tep, giay = sp, None
    m = re.match(r"^(.*)@([0-9:.]+)$", sp)
    if m and not Path(sp).is_file():
        tep, giay = m.group(1), C.doc_giay(m.group(2))
    if Path(tep).suffix.lower() in DUOI_ANH:
        return [(C.doc_anh(tep), None, Path(tep).name[:28])]
    tt = C.thong_tin(tep)
    if not tt["video"]:
        C.loi("'%s' không có hình." % tep)
    if giay is not None:
        gio = [giay]
    else:
        n = max(1, moi_clip)
        gio = [tt["dai"] * (0.2 + 0.6 * i / max(1, n - 1)) if n > 1 else tt["dai"] * 0.5 for i in range(n)]
    kq = []
    for g in gio:
        f = C.lay_mot_khung(tep, g, thong=tt)
        if f is None:
            C.canh_bao("Không lấy được khung giây %.2f của %s" % (g, tep))
            continue
        kq.append((f, g, "%s@%.1f" % (Path(tep).stem[:24], g)))
    return kq


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("nguon", nargs="+", help="clip@giây, clip, hoặc ảnh cần soi")
    ap.add_argument("-t", "--tham-chieu", nargs="+", required=True, metavar="ANH", help="một hay nhiều ảnh tham chiếu của nhân vật (cũng nhận clip@giây)")
    ap.add_argument("-o", "--ra", required=True, metavar="TEP.jpg", help="tờ ảnh ra (.jpg hoặc .png)")
    ap.add_argument("--vung", default="mat", help="mat | nguoi | x0,y0,x1,y1 (mặc định mat)")
    ap.add_argument("--hop", default="0.25,0,0.75,0.55", help="hộp cắt tỉ lệ khi không dò được mặt (mặc định 0.25,0,0.75,0.55)")
    ap.add_argument("--moi-clip", type=int, default=3, help="số khung tự lấy khi đưa clip không kèm @giây (mặc định 3)")
    ap.add_argument("--cot", type=int, default=6, help="số ô mỗi hàng (mặc định 6)")
    ap.add_argument("--rong-o", type=int, default=300, help="bề rộng mỗi ô, px; cao = rộng x 4/3 (mặc định 300)")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.yeu_cau("numpy", np, "kiem_nhan_dang.py")
    C.yeu_cau("opencv", cv2, "kiem_nhan_dang.py")
    tw = a.rong_o
    th = int(round(tw * 4 / 3.0))
    if a.vung in ("mat", "nguoi"):
        vung = a.vung
    else:
        try:
            vung = tuple(float(x) for x in a.vung.split(","))
            assert len(vung) == 4 and 0 <= vung[0] < vung[2] <= 1 and 0 <= vung[1] < vung[3] <= 1
        except Exception:
            C.loi("--vung phải là mat, nguoi, hoặc bốn số x0,y0,x1,y1 trong khoảng 0-1.")
    try:
        hop = tuple(float(x) for x in a.hop.split(","))
        assert len(hop) == 4
    except Exception:
        C.loi("--hop phải là bốn số x0,y0,x1,y1.")
    cac_haar = C.tai_haar()

    tiles, nhan = [], []
    so_khong_mat = 0
    for ref in a.tham_chieu:
        for im, g, ten in nap_nguon(ref, 1):
            tiles.append(khung_o(im, tw, th))
            nhan.append("THAM CHIEU: " + ten)
            o, co = cat_o(im, vung, hop, cac_haar, tw, th)
            tiles.append(o)
            nhan.append("tham chieu (cat)" + ("" if co else " KHONG THAY MAT"))
    for sp in a.nguon:
        for f, g, ten in nap_nguon(sp, a.moi_clip):
            o, co = cat_o(f, vung, hop, cac_haar, tw, th)
            if not co:
                so_khong_mat += 1
            tiles.append(o)
            nhan.append(ten + ("" if co else " KHONG THAY MAT"))
    to = C.ghep_luoi(tiles, nhan, cot=min(a.cot, len(tiles)), rong_o=tw)
    C.ghi_anh(a.ra, to)
    C.in_("Đã ghi %s (%dx%d px, %d ô; %d ref x2 ô đầu, còn lại là khung từ nguồn)." % (a.ra, to.shape[1], to.shape[0], len(tiles), len(a.tham_chieu)))
    if so_khong_mat:
        C.in_("  %d ô không dò được mặt: đã cắt theo --hop, xem kỹ ô đó." % so_khong_mat)
    C.in_("Việc cần làm tiếp: MỞ tờ ảnh này, nhìn từng ô so với ô tham chiếu (script không kết luận giống/khác).")


if __name__ == "__main__":
    main()
