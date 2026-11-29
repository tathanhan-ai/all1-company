# -*- coding: utf-8 -*-
"""Xử lý dấu hiệu/logo của công cụ tạo video ở GÓC hình theo cách hợp lệ: cắt + phóng nhẹ để dấu ra khỏi khung, và/hoặc phủ logo PNG của chính bạn lên góc đó.

Script KHÔNG xóa, KHÔNG vá (inpaint), KHÔNG làm mờ-giả để che dấu: những cách đó dễ để lại vệt, làm hỏng hình và không được khuyến khích.
Cách xử lý đúng theo thứ tự ưu tiên:
    1. Xuất bản KHÔNG dấu từ công cụ nếu gói trả phí của bạn có (chất lượng tốt nhất, không cần script này).
    2. Cắt + phóng nhẹ (--cat): bỏ một dải mép hình rồi phóng về kích thước cũ. Cái giá phải trả: mất phần rìa hình và hình mềm đi một chút
       (phóng 1/(1-cat) lần; cat 0,05 = phóng ~5 %). Lúc quay/tạo clip nên chừa lề an toàn ở góc đó để cắt không ăn vào chủ thể.
    3. Phủ logo của bạn (--logo): thương hiệu của bạn đè lên góc, vừa che dấu vừa đóng dấu bản quyền; có thể kết hợp với cắt nhẹ.

Cách chọn góc (--goc): tren-trai, tren-phai, duoi-trai, duoi-phai. --cat là tỉ lệ cắt ở CẢ hai mép kề góc đó (giữ nguyên tỉ lệ khung hình).
Đo khoảng cách từ dấu tới mép bằng cách xem một khung (to_khung.py), đặt --cat nhỉnh hơn khoảng đó (ví dụ dấu cách mép dưới/phải ~5 % thì --cat 0.06-0.07).

Ví dụ:
    python che_goc_logo.py clip.mp4 -o clip-sach.mp4 --goc duoi-phai --cat 0.065
    python che_goc_logo.py clip.mp4 -o clip-logo.mp4 --goc duoi-phai --logo logo.png --kich-thuoc 0.12 --le 0.03
    python che_goc_logo.py clip.mp4 -o ra.mp4 --goc duoi-phai --cat 0.04 --logo logo.png --khung-thu thu.png --giay-thu 2
    python che_goc_logo.py clip.mp4 -o ra.mp4 --logo logo.png --vi-tri-logo tren-trai --tu 0 --den 3   (chỉ phủ logo giây 0-3)

Hình được mã hóa lại (x264, mặc định crf 14); tiếng giữ nguyên. Cần: ffmpeg.
"""
from __future__ import annotations

import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

GOC = ("tren-trai", "tren-phai", "duoi-trai", "duoi-phai")


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("video", help="clip cần xử lý")
    ap.add_argument("-o", "--ra", required=True, metavar="TEP.mp4", help="tệp ra")
    ap.add_argument("--goc", choices=GOC, default="duoi-phai", help="góc có dấu của công cụ (mặc định duoi-phai)")
    ap.add_argument("--cat", type=float, default=0.0, help="tỉ lệ cắt ở hai mép kề góc, 0 đến 0,2 (mặc định 0 = không cắt)")
    ap.add_argument("--logo", metavar="LOGO.png", help="logo PNG của bạn (nên có nền trong suốt) để phủ lên góc")
    ap.add_argument("--kich-thuoc", type=float, default=0.12, help="bề rộng logo theo tỉ lệ bề rộng khung (mặc định 0,12)")
    ap.add_argument("--le", type=float, default=0.03, help="lề từ logo tới mép khung, theo bề rộng khung (mặc định 0,03)")
    ap.add_argument("--do-duc", type=float, default=1.0, help="độ đục logo 0-1 (mặc định 1)")
    ap.add_argument("--vi-tri-logo", choices=GOC, help="góc đặt logo (mặc định trùng --goc)")
    ap.add_argument("--tu", help="chỉ hiện logo từ giây này")
    ap.add_argument("--den", help="chỉ hiện logo tới giây này")
    ap.add_argument("--crf", type=int, default=14, help="chất lượng x264 (mặc định 14)")
    ap.add_argument("--khung-thu", metavar="THU.png", help="ghi thêm một khung ảnh của kết quả để xem trước")
    ap.add_argument("--giay-thu", type=float, default=1.0, help="giây lấy khung xem trước (mặc định 1)")
    a = ap.parse_args()

    C.can_ffmpeg()
    if not (0.0 <= a.cat <= 0.2):
        C.loi("--cat phải trong khoảng 0 đến 0,2 (cắt quá 20 %% sẽ mất nhiều hình): nhận được %s." % a.cat)
    if a.cat <= 0 and not a.logo:
        C.loi("Chưa chọn việc gì làm: đặt --cat (cắt + phóng nhẹ) và/hoặc --logo (phủ logo của bạn).")
    tt = C.thong_tin(a.video)
    v = tt["video"]
    if not v:
        C.loi("'%s' không có hình." % a.video)
    W, H = v["w"] - v["w"] % 2, v["h"] - v["h"] % 2
    fc = []
    cur = "[0:v]"
    if a.cat > 0:
        cw = int(round(W * (1 - a.cat) / 2.0)) * 2
        ch = int(round(H * (1 - a.cat) / 2.0)) * 2
        x = 0 if a.goc.endswith("phai") else W - cw
        y = 0 if a.goc.startswith("duoi") else H - ch
        fc.append("%scrop=%d:%d:%d:%d,scale=%d:%d:flags=lanczos[c]" % (cur, cw, ch, x, y, W, H))
        cur = "[c]"
        C.in_("Cắt: giữ vùng %dx%d từ (%d,%d), phóng về %dx%d (phóng %.1f%%, mất dải %.1f%% mép kề góc %s)." % (cw, ch, x, y, W, H, 100 * (W / float(cw) - 1), 100 * a.cat, a.goc))
    cmd = ["-i", a.video]
    if a.logo:
        C.phai_co_tep(a.logo, "logo")
        cmd += ["-i", a.logo]
        lw = max(2, int(round(W * a.kich_thuoc / 2.0)) * 2)
        le = int(round(W * a.le))
        vt = a.vi_tri_logo or a.goc
        px = "%d" % le if vt.endswith("trai") else "W-w-%d" % le
        py = "%d" % le if vt.startswith("tren") else "H-h-%d" % le
        fc.append("[1:v]scale=%d:-2,format=rgba,colorchannelmixer=aa=%.3f[lg]" % (lw, max(0.0, min(1.0, a.do_duc))))
        enable = ""
        if a.tu or a.den:
            t0 = C.doc_giay(a.tu) if a.tu else 0.0
            t1 = C.doc_giay(a.den) if a.den else tt["dai"] + 1
            enable = ":enable='between(t,%.3f,%.3f)'" % (t0, t1)
        fc.append("%s[lg]overlay=%s:%s%s:format=auto[o]" % (cur, px, py, enable))
        cur = "[o]"
        C.in_("Logo: rộng %d px, lề %d px, góc %s%s." % (lw, le, vt, (", giây %s-%s" % (a.tu or "0", a.den or "hết")) if (a.tu or a.den) else ""))
    fc.append("%sformat=yuv420p[v]" % cur)
    ra = Path(a.ra)
    ra.parent.mkdir(parents=True, exist_ok=True)
    tham_so = cmd + ["-filter_complex", ";".join(fc), "-map", "[v]"]
    if tt["am"]:
        tham_so += ["-map", "0:a:0", "-c:a", "copy"]
    tham_so += ["-c:v", "libx264", "-crf", a.crf, "-preset", "medium", "-pix_fmt", "yuv420p", "-movflags", "+faststart", ra]
    C.ffmpeg(tham_so)
    C.in_("Đã ghi %s" % ra)
    if a.khung_thu:
        t = min(a.giay_thu, max(0.0, tt["dai"] - 0.1))
        C.ffmpeg(["-ss", "%.3f" % t, "-i", ra, "-frames:v", 1, a.khung_thu])
        C.in_("Khung xem trước (giây %.1f): %s" % (t, a.khung_thu))
    C.in_("Lưu ý: kiểm lại bằng mắt xem dấu đã ra khỏi khung/được phủ hết ở mọi cảnh, và phần rìa bị cắt không ăn vào chủ thể.")


if __name__ == "__main__":
    main()
