"""Học từ kết quả: so giá mỗi kết quả trước và sau mỗi lần đổi tiền, và tìm quảng cáo đang mỏi.

Tính thẳng từ `qc_so_lieu` mỗi lần hỏi, không AI, không bảng riêng. Ít số thì trả `chua_du`, không đoán.
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime, timedelta

from . import so_lieu
from .luat import _quang_cao_ben_duoi

_CUA_SO = 3  # số ngày trọn vẹn trước và sau ngày đổi
_KQ_TOI_THIEU = 5  # mỗi bên
_LECH = 10  # phần trăm: lệch ít hơn thì coi như không đổi
_NHIN_LAI = 30
_MOI_HIEN_THI = 1000
_MOI_GIAM = 30


def _tong(conn: sqlite3.Connection, qc: list[str], tu: date, den: date) -> tuple[int, int, int, int, int]:
    """(chi, hiển thị, bấm, kết quả, số ngày có số)."""
    if not qc:
        return 0, 0, 0, 0, 0
    h = conn.execute(
        "SELECT SUM(chi), SUM(hien_thi), SUM(bam), SUM(ket_qua), COUNT(DISTINCT ngay) FROM qc_so_lieu "
        f"WHERE doi_tuong IN ({','.join('?' * len(qc))}) AND ngay BETWEEN ? AND ?",
        (*qc, tu.isoformat(), den.isoformat()),
    ).fetchone()
    return int(h[0] or 0), int(h[1] or 0), int(h[2] or 0), int(h[3] or 0), int(h[4] or 0)


def _so_sanh(conn: sqlite3.Connection, doi_tuong: str, cap: str, ngay: date) -> dict:
    qc = _quang_cao_ben_duoi(conn, doi_tuong, cap)
    chi_t, _, _, kq_t, ngay_t = _tong(conn, qc, ngay - timedelta(days=_CUA_SO), ngay - timedelta(days=1))
    chi_s, _, _, kq_s, ngay_s = _tong(conn, qc, ngay + timedelta(days=1), ngay + timedelta(days=_CUA_SO))
    ra = {"gia_truoc": round(chi_t / kq_t) if kq_t else None, "gia_sau": round(chi_s / kq_s) if kq_s else None,
          "ket_qua_truoc": kq_t, "ket_qua_sau": kq_s}
    if min(kq_t, kq_s) < _KQ_TOI_THIEU or min(ngay_t, ngay_s) < _CUA_SO or not chi_t:
        return {**ra, "ket_luan": "chua_du"}
    # So bằng số nguyên: giá sau / giá trước = (chi_s × kq_t) / (kq_s × chi_t)
    a, b = chi_s * kq_t * 100, kq_s * chi_t
    return {**ra, "ket_luan": "tot_hon" if a <= b * (100 - _LECH) else "xau_hon" if a >= b * (100 + _LECH) else "nhu_cu"}


def _gan_nhau(a: dict, b: dict) -> bool:
    return a["doi_tuong"] == b["doi_tuong"] and abs(
        (date.fromisoformat(a["ngay"]) - date.fromisoformat(b["ngay"])).days) <= _CUA_SO


def bai_hoc(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> dict:
    """Kết quả từng lần đổi ngân sách, giá thầu trong 30 ngày; tổng theo kiểu đổi; quảng cáo đang mỏi."""
    hom_nay = so_lieu.ngay_tai_khoan(conn, tai_khoan, now)
    dong: list[dict] = []
    for dt, ten, cap, loai, cu, moi, luc in conn.execute(
        "SELECT s.doi_tuong, d.ten, d.cap, s.loai, s.gia_tri_cu, s.gia_tri_moi, s.luc FROM qc_so_thao_tac s "
        "JOIN qc_doi_tuong d ON d.ma = s.doi_tuong WHERE s.tai_khoan = ? AND s.trang_thai = 'xong' "
        "AND s.loai IN ('ngan_sach', 'gia_thau') ORDER BY s.id",
        (tai_khoan,),
    ).fetchall():
        t = so_lieu._doc_gio(luc)
        if t is None or not cu or moi is None:
            continue
        ngay = so_lieu.ngay_tai_khoan(conn, tai_khoan, t)
        qua = (hom_nay - ngay).days
        if qua > _NHIN_LAI:
            continue
        ss = _so_sanh(conn, dt, cap, ngay) if qua > _CUA_SO else {"ket_luan": "dang_doi"}
        dong.append({"ngay": ngay.isoformat(), "doi_tuong": dt, "ten": ten, "loai": loai, "cu": cu, "moi": moi,
                     "phan_tram": round((moi - cu) * 100 / cu), **ss})
    tong: dict[str, dict[str, int]] = {}
    for d in dong:
        # Hai lần đổi cùng đối tượng sát nhau thì không biết kết quả là của lần nào.
        d["do_tin"] = "thap" if any(k is not d and _gan_nhau(k, d) for k in dong) else "thuong"
        if d["ket_luan"] in ("tot_hon", "xau_hon", "nhu_cu") and d["do_tin"] == "thuong":
            o = tong.setdefault(f"{'tang' if d['moi'] > d['cu'] else 'giam'}_{d['loai']}",
                                {"tot_hon": 0, "nhu_cu": 0, "xau_hon": 0})
            o[d["ket_luan"]] += 1

    moi_met = []
    for ma, ten in conn.execute(
        "SELECT ma, ten FROM qc_doi_tuong WHERE tai_khoan = ? AND cap = 'quang_cao' AND trang_thai = 'ACTIVE' ORDER BY ma",
        (tai_khoan,),
    ).fetchall():
        _, ht1, bam1, _, _ = _tong(conn, [ma], hom_nay - timedelta(days=10), hom_nay - timedelta(days=4))
        _, ht2, bam2, _, _ = _tong(conn, [ma], hom_nay - timedelta(days=3), hom_nay - timedelta(days=1))
        if min(ht1, ht2) >= _MOI_HIEN_THI and bam1 and bam2 * ht1 * 100 <= bam1 * ht2 * (100 - _MOI_GIAM):
            moi_met.append({"doi_tuong": ma, "ten": ten, "ti_le_bam_truoc": round(bam1 * 100 / ht1, 2),
                            "ti_le_bam_3_ngay": round(bam2 * 100 / ht2, 2)})
    return {
        "tai_khoan": tai_khoan, "thay_doi": dong, "tong_theo_kieu": tong, "dang_moi": moi_met,
        "ghi_chu": f"So {_CUA_SO} ngày trước với {_CUA_SO} ngày sau. chua_du: mỗi bên chưa đủ {_KQ_TOI_THIEU} kết quả "
                   "hoặc thiếu ngày. do_tin thấp: có lần đổi khác sát đó, không dùng để kết luận.",
    }
