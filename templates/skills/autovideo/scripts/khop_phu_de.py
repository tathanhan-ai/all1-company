# -*- coding: utf-8 -*-
"""Khớp MỐC GIỜ phụ đề theo giọng đọc thật, giữ nguyên CHỮ của phụ đề đã duyệt.

Lấy chữ của từng dòng phụ đề trong phu-de.srt (không sửa một ký tự) và mốc của từng đoạn giọng trong giong.json
(do `tao_giong.py --noi-lien` ghi). Mốc từng dòng phụ đề chia theo số chữ cái trong đoạn giọng chứa nó, nên khớp
với tiếng thật mà không cần chép lời lại (không cần faster-whisper).

Dừng (mã 2) khi tổng chữ cái của phụ đề lệch lời đọc quá ngưỡng: khi đó phụ đề và lời đọc không cùng một bản,
phải trả về người soạn chứ không tự sửa chữ.

Ví dụ:
    python khop_phu_de.py --phu-de phu-de.srt --giong giong/giong.json -o phu-de-khop.srt
    python khop_phu_de.py --phu-de phu-de.srt --giong giong/giong.json -o phu-de-khop.srt --lech-toi-da 0.05

Cần: chỉ Python. Mã thoát: 0 = xong; 1 = lỗi đọc tệp; 2 = chữ phụ đề lệch lời đọc.
"""
from __future__ import annotations

import json
import os
import re
import sys
import unicodedata
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

_MOC_RE = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})\s*-->\s*(\d+):(\d{2}):(\d{2})[,.](\d{1,3})")


def so_chu_cai(chu: str) -> int:
    """Đếm chữ cái và chữ số (bỏ dấu câu, khoảng trắng); chữ đã chuẩn NFC."""
    return sum(1 for k in unicodedata.normalize("NFC", chu) if k.isalnum())


def doc_srt(duong_dan: str) -> list[dict]:
    """Trả [{bat_dau, ket_thuc, chu}] theo thứ tự trong tệp; chữ giữ nguyên (gộp nhiều dòng bằng xuống dòng)."""
    van_ban = Path(duong_dan).read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    ds = []
    for khoi in re.split(r"\n\s*\n", van_ban.strip()):
        dong = [x for x in khoi.split("\n") if x.strip() != ""]
        if not dong:
            continue
        vi_tri = next((i for i, x in enumerate(dong) if _MOC_RE.search(x)), None)
        if vi_tri is None:
            continue
        m = _MOC_RE.search(dong[vi_tri])
        g = [int(x) for x in m.groups()[:3]] + [int(m.group(4).ljust(3, "0"))]
        h = [int(x) for x in m.groups()[4:7]] + [int(m.group(8).ljust(3, "0"))]
        ds.append({
            "bat_dau": g[0] * 3600 + g[1] * 60 + g[2] + g[3] / 1000.0,
            "ket_thuc": h[0] * 3600 + h[1] * 60 + h[2] + h[3] / 1000.0,
            "chu": unicodedata.normalize("NFC", "\n".join(dong[vi_tri + 1:])),
        })
    return ds


def moc_srt(giay: float) -> str:
    ms = int(round(max(0.0, giay) * 1000))
    return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)


def ghi_srt(duong_dan: str, ds: list[dict]) -> None:
    dong = []
    for i, x in enumerate(ds, 1):
        dong += [str(i), "%s --> %s" % (moc_srt(x["bat_dau"]), moc_srt(x["ket_thuc"])), x["chu"], ""]
    Path(duong_dan).parent.mkdir(parents=True, exist_ok=True)
    Path(duong_dan).write_text("\n".join(dong), encoding="utf-8")


def doc_doan_giong(duong_dan: str) -> list[dict]:
    j = json.loads(Path(duong_dan).read_text(encoding="utf-8"))
    doan = j.get("doan") if isinstance(j, dict) else j
    ds = []
    for d in doan or []:
        if "bat_dau" not in d or "ket_thuc" not in d:
            C.loi("giong.json thiếu mốc bat_dau/ket_thuc: chạy tao_giong.py với --noi-lien.")
        ds.append({"chu": str(d.get("text", "")), "bat_dau": float(d["bat_dau"]), "ket_thuc": float(d["ket_thuc"])})
    if not ds:
        C.loi("giong.json không có đoạn giọng nào.")
    return ds


def khop(phu_de: list[dict], doan: list[dict], lech_toi_da: float = 0.03) -> tuple[list[dict], float]:
    """Trả (phụ đề có mốc mới, độ lệch tỉ lệ chữ). Ném ValueError khi lệch quá ngưỡng."""
    tong_giong = 0
    moc = []  # (vị trí chữ đầu, vị trí chữ cuối, bắt đầu, kết thúc)
    for d in doan:
        n = so_chu_cai(d["chu"])
        if n == 0:
            continue
        moc.append((tong_giong, tong_giong + n, d["bat_dau"], d["ket_thuc"]))
        tong_giong += n
    tong_pd = sum(so_chu_cai(x["chu"]) for x in phu_de)
    if tong_giong == 0 or tong_pd == 0:
        raise ValueError("phụ đề hoặc lời đọc không có chữ nào")
    lech = abs(tong_pd - tong_giong) / float(tong_giong)
    if lech > lech_toi_da:
        raise ValueError("chữ phụ đề lệch lời đọc %.1f%% (phụ đề %d chữ cái, lời đọc %d chữ cái)" % (lech * 100, tong_pd, tong_giong))
    he_so = tong_giong / float(tong_pd)   # chỉnh lệch nhỏ (dấu câu, số viết khác) về cùng thang

    def ra_giay(vi_tri: float, la_dau: bool) -> float:
        for a, b, t0, t1 in moc:
            if (la_dau and a <= vi_tri < b) or (not la_dau and a < vi_tri <= b):
                return t0 + (vi_tri - a) / float(b - a) * (t1 - t0)
        return moc[0][2] if vi_tri <= 0 else moc[-1][3]

    ra, vi_tri = [], 0.0
    for x in phu_de:
        n = so_chu_cai(x["chu"]) * he_so
        bd = ra_giay(vi_tri, True)
        kt = ra_giay(vi_tri + n, False) if n > 0 else bd
        ra.append({"bat_dau": round(bd, 3), "ket_thuc": round(max(kt, bd + 0.2), 3), "chu": x["chu"]})
        vi_tri += n
    return ra, lech


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("--phu-de", required=True, metavar="phu-de.srt", help="phụ đề đã duyệt (lấy chữ)")
    ap.add_argument("--giong", required=True, metavar="giong.json", help="mốc giọng từ tao_giong.py --noi-lien")
    ap.add_argument("-o", "--ra", required=True, metavar="phu-de-khop.srt", help="tệp phụ đề ra")
    ap.add_argument("--lech-toi-da", type=float, default=0.03, help="tỉ lệ chữ cái được lệch tối đa (mặc định 0,03)")
    a = ap.parse_args()
    C.phai_co_tep(a.phu_de, "tệp phụ đề")
    C.phai_co_tep(a.giong, "tệp giong.json")
    phu_de = doc_srt(a.phu_de)
    if not phu_de:
        C.loi("Không đọc được dòng phụ đề nào trong %s." % a.phu_de)
    try:
        ra, lech = khop(phu_de, doc_doan_giong(a.giong), a.lech_toi_da)
    except ValueError as e:
        C.loi("Không khớp được: %s. Phụ đề và lời đọc phải cùng một bản; trả về người soạn, không tự sửa chữ." % e, ma=2)
    ghi_srt(a.ra, ra)
    C.in_("Xong: %d dòng phụ đề, chữ lệch %.1f%%, kết thúc ở %.2f giây -> %s" % (len(ra), lech * 100, ra[-1]["ket_thuc"], a.ra))


if __name__ == "__main__":
    main()
