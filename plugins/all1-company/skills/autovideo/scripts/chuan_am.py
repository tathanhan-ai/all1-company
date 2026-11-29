# -*- coding: utf-8 -*-
"""Chuẩn hóa độ lớn tiếng (loudnorm EBU R128, đo 2 lượt) cho một tệp âm thanh hoặc video, hoặc một đoạn của nó.

Vì sao 2 lượt: lượt 1 đo độ lớn thật của tiếng, lượt 2 áp mức khuếch đại cố định (tuyến tính) nên không "bơm" tiếng lên xuống
như loudnorm một lượt; giọng giữ nguyên động học tự nhiên. Mỗi clip AI to nhỏ khác nhau, cân từng clip về cùng một mức TRƯỚC khi nối
sẽ tránh cảnh giọng chỗ nhỏ chỗ to. Bản giao cuối thường chuẩn lại một lần nữa ở mức tổng (xem ghep_cuoi.py).

Mức gợi ý (đổi bằng --muc): -16 LUFS cho bản cuối xem trên điện thoại/mạng xã hội; -17 đến -18 LUFS cho từng clip trước khi trộn
thêm nhạc/hiệu ứng (chừa chỗ cho phần cộng thêm). Đỉnh thật (true peak) không vượt --dinh (mặc định -1,5 dBTP).

Ví dụ:
    python chuan_am.py giong.wav -o giong-chuan.wav --muc -17
    python chuan_am.py clip.mp4 -o clip-chuan.mp4            # hình giữ nguyên (copy), tiếng chuẩn -16 LUFS
    python chuan_am.py clip.mp4 --tu 2.0 --den 8.5 -o doan.mp4   # chỉ lấy đoạn 2,0-8,5 s (hình sẽ mã hóa lại)
    python chuan_am.py clip.mp4 --chi-do                     # chỉ đo, không ghi tệp

Cần: ffmpeg. Không cần thư viện Python nào khác.
"""
from __future__ import annotations

import math
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402


def in_do(nhan, d):
    if d is None:
        C.in_("%s: không có tiếng" % nhan)
        return
    C.in_("%s: %.1f LUFS | đỉnh thật %.1f dBTP | dải động LRA %.1f LU" % (nhan, d["i"], d["tp"], d["lra"]))


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("vao", help="tệp âm thanh hoặc video vào")
    ap.add_argument("-o", "--ra", help="tệp ra (mặc định: <tên>-chuan-am<đuôi> ở thư mục hiện tại)")
    ap.add_argument("--muc", type=float, default=-16.0, help="độ lớn đích, LUFS (mặc định -16)")
    ap.add_argument("--dinh", type=float, default=-1.5, help="đỉnh thật tối đa, dBTP (mặc định -1,5)")
    ap.add_argument("--lra", type=float, default=11.0, help="dải động đích, LU (mặc định 11)")
    ap.add_argument("--tu", help="chỉ lấy từ giây này")
    ap.add_argument("--den", help="chỉ lấy tới giây này")
    ap.add_argument("--chi-do", action="store_true", help="chỉ đo và in số, không ghi tệp")
    a = ap.parse_args()

    C.can_ffmpeg()
    tt = C.thong_tin(a.vao)
    if tt["am"] is None:
        C.loi("'%s' không có tiếng để chuẩn hóa." % a.vao)
    ss = C.doc_giay(a.tu) if a.tu else None
    den = C.doc_giay(a.den) if a.den else None
    do_dai = (den - (ss or 0.0)) if den else (tt["dai"] - (ss or 0.0) if ss else None)
    if do_dai is not None and do_dai <= 0:
        C.loi("--den phải lớn hơn --tu.")

    d1 = C.do_do_lon(a.vao, ss=ss, t=do_dai, I=a.muc, TP=a.dinh, LRA=a.lra)
    in_do("Trước", d1)
    if a.chi_do:
        return
    loc = C.bo_loc_chuan_am(d1, a.muc, a.dinh, a.lra)
    if loc is None:
        C.canh_bao("Tiếng gần như im lặng (%s LUFS): không khuếch đại để khỏi nâng nhiễu. Chỉ sao chép/cắt đoạn." % ("-inf" if d1 is None or not math.isfinite(d1["i"]) else "%.1f" % d1["i"]))
        loc = "anull"
    vao = Path(a.vao)
    ra = Path(a.ra) if a.ra else Path(vao.stem + "-chuan-am" + vao.suffix)
    ra.parent.mkdir(parents=True, exist_ok=True)
    la_video = tt["video"] is not None and ra.suffix.lower() not in (".wav", ".mp3", ".m4a", ".aac", ".flac", ".ogg")
    tham_so = []
    if ss:
        tham_so += ["-ss", "%.4f" % ss]
    tham_so += ["-i", a.vao]
    if do_dai:
        tham_so += ["-t", "%.4f" % do_dai]
    af = loc + ",aresample=48000"
    if la_video:
        copy_hinh = not (ss or den)
        tham_so += ["-map", "0:v:0", "-map", "0:a:0", "-c:v", "copy" if copy_hinh else "libx264"]
        if not copy_hinh:
            tham_so += ["-crf", "16", "-preset", "medium", "-pix_fmt", "yuv420p"]
        tham_so += ["-af", af, "-c:a", "aac", "-b:a", "192k", "-ar", "48000"]
        if ra.suffix.lower() in (".mp4", ".mov", ".m4v"):
            tham_so += ["-movflags", "+faststart"]
    else:
        tham_so += ["-vn", "-af", af, "-ar", "48000"]
        if ra.suffix.lower() == ".wav":
            tham_so += ["-c:a", "pcm_s16le"]
        elif ra.suffix.lower() in (".m4a", ".aac"):
            tham_so += ["-c:a", "aac", "-b:a", "192k"]
        elif ra.suffix.lower() == ".mp3":
            tham_so += ["-c:a", "libmp3lame", "-b:a", "192k"]
    C.ffmpeg(tham_so + [ra])
    d2 = C.do_do_lon(str(ra), I=a.muc, TP=a.dinh, LRA=a.lra)
    in_do("Sau  ", d2)
    if d2 and math.isfinite(d2["i"]) and abs(d2["i"] - a.muc) > 1.0 and loc != "anull":
        C.canh_bao("Độ lớn sau chuẩn hóa (%.1f) lệch đích (%.1f) hơn 1 LU: thường do tiếng quá nhiều chỗ nhỏ/đỉnh cao nên bị giới hạn đỉnh thật. Thử hạ --muc 1-2 LU." % (d2["i"], a.muc))
    C.in_("Đã ghi %s" % ra)


if __name__ == "__main__":
    main()
