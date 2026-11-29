# -*- coding: utf-8 -*-
"""Tìm hiệu ứng âm (SFX) trong thư viện `thu-vien-sfx/` (đọc MUC-LUC.csv) để đặt vào dòng thời gian của soan_sfx.py.

Lọc theo nhóm (việc dùng), từ khóa trong tên/thể loại/thẻ, độ dài, "cao độ" (CAO = chói, hợp làm hook; vua; tram) hoặc mã Mixkit.
Mỗi kết quả in mã (id), nhóm, tên, độ dài, cao độ, đỉnh dB và đường dẫn trong thư viện; dùng trong sfx.json như:
    {"t": 0.3, "id": 1489, "g": 0.5}      hoặc      {"t": 0.3, "file": "01-chuyen-canh/<tên>.mp3", "g": 0.5}

Ví dụ:
    python tim_sfx.py --liet-ke-nhom
    python tim_sfx.py --nhom hook --cao-do CAO --toi-da 1.5
    python tim_sfx.py --tu whoosh --so 5
    python tim_sfx.py --nhom giao-dien --tu click
    python tim_sfx.py --id 1489
    python tim_sfx.py --nhom chuyen-canh --json        # in JSON để chương trình khác đọc

Thư viện tìm theo thứ tự: --thu-vien, biến AUTOVIDEO_SFX_DIR, ~/.autovideo/thu-vien-sfx (thư viện riêng của bạn), rồi thu-vien-sfx cạnh scripts/.
Cần: Python (không cần ffmpeg hay numpy).
Mã thoát: 0 = xong; 1 = lỗi; 2 = sai tham số.
"""
from __future__ import annotations

import json
import os
import sys

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

C.dung_utf8()


def so(v, mac_dinh=0.0):
    try:
        return float(str(v).replace(",", "."))
    except ValueError:
        return mac_dinh


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("--nhom", help="một phần tên nhóm, ví dụ hook, chuyen-canh, giao-dien")
    ap.add_argument("--tu", help="từ khóa tìm trong tên, thể loại và thẻ (không phân biệt hoa thường)")
    ap.add_argument("--cao-do", choices=["CAO", "vua", "tram"], help="CAO = chói (hook), vua, tram")
    ap.add_argument("--toi-da", type=float, help="độ dài tối đa, giây")
    ap.add_argument("--toi-thieu", type=float, help="độ dài tối thiểu, giây")
    ap.add_argument("--id", help="mã Mixkit")
    ap.add_argument("--so", type=int, default=15, help="số kết quả tối đa (mặc định 15; 0 = tất cả)")
    ap.add_argument("--json", action="store_true", help="in kết quả dạng JSON")
    ap.add_argument("--liet-ke-nhom", action="store_true", help="in danh sách nhóm và số file rồi thoát")
    ap.add_argument("--thu-vien", metavar="THƯ_MỤC", help="thư mục thư viện SFX (mặc định: tự tìm)")
    a = ap.parse_args()

    goc = C.thu_muc_thu_vien_sfx(a.thu_vien)
    ds = C.doc_muc_luc_sfx(goc)
    if a.liet_ke_nhom:
        dem = {}
        for r in ds:
            dem[r["nhom"]] = dem.get(r["nhom"], 0) + 1
        for k in sorted(dem):
            C.in_("  %-24s %3d file" % (k, dem[k]))
        C.in_("Thư viện: %s (%d file)" % (goc, len(ds)))
        return

    kq = []
    for r in ds:
        if a.nhom and a.nhom.lower() not in r["nhom"].lower():
            continue
        if a.id and str(a.id).strip() != str(r.get("id_mixkit", "")).strip():
            continue
        if a.cao_do and r.get("cao_do", "") != a.cao_do:
            continue
        d = so(r.get("dai_s"))
        if a.toi_da is not None and d > a.toi_da:
            continue
        if a.toi_thieu is not None and d < a.toi_thieu:
            continue
        if a.tu:
            kho = " ".join([r.get("ten", ""), r.get("the_loai", ""), r.get("the", "")]).lower()
            if a.tu.lower() not in kho:
                continue
        kq.append(r)
    tong = len(kq)
    if a.so and a.so > 0:
        kq = kq[: a.so]

    if a.json:
        C.in_(json.dumps([{"id": r.get("id_mixkit"), "nhom": r["nhom"], "ten": r["ten"], "dai_s": so(r.get("dai_s")),
                           "cao_do": r.get("cao_do"), "peak_dB": r.get("peak_dB"), "file": r["file"]} for r in kq],
                         ensure_ascii=False, indent=2))
        return
    if not kq:
        C.in_("Không có file nào khớp. Thử bỏ bớt điều kiện hoặc xem --liet-ke-nhom.")
        return
    for r in kq:
        C.in_("%-5s %-22s %-34s %5.2fs %-4s peak %5s dB  %s" % (
            r.get("id_mixkit", ""), r["nhom"][:22], r["ten"][:34], so(r.get("dai_s")), r.get("cao_do", ""), r.get("peak_dB", ""), r["file"]))
    C.in_("(%d/%d kết quả; đặt vào sfx.json bằng {\"t\": <giây>, \"id\": <mã>, \"g\": 0.5})" % (len(kq), tong))


if __name__ == "__main__":
    main()
