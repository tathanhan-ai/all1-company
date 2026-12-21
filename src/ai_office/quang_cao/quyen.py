"""Quyền của từng nhân sự quảng cáo trên từng tài khoản: xem, bật-tắt, sửa, sao chép, tạo, xoá.

Chủ giao quyền (web có chữ ký hoặc lệnh `quyen`), AI không tự đổi được: hook chặn mọi lệnh ghi vào bảng `qc_`.
Cặp (vai, tài khoản) chưa từng được đặt thì dùng `MAC_DINH`, đúng những việc phòng đã làm được trước khi có bảng
quyền, để công ty đang chạy không bị đổi cách làm sau khi nâng cấp. Đã đặt rồi thì chỉ đúng các quyền được ghi.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime

QUYEN = ("xem", "bat_tat", "sua", "sao_chep", "tao", "xoa")
MAC_DINH = frozenset({"xem", "bat_tat", "sua", "tao"})
TEN_QUYEN = {
    "xem": "xem số liệu",
    "bat_tat": "bật, tắt",
    "sua": "sửa ngân sách, giá thầu, tên, giờ chạy, đối tượng, nội dung",
    "sao_chep": "nhân bản",
    "tao": "tạo mới",
    "xoa": "xoá, lưu trữ",
}
QUYEN_CUA_LOAI = {
    "tat": "bat_tat", "bat": "bat_tat",
    "ngan_sach": "sua", "gia_thau": "sua", "sua": "sua", "doi_nham": "sua", "doi_noi_dung": "sua",
    "tao": "tao", "tao_day_du": "tao",
    "sao_chep": "sao_chep",
    "xoa": "xoa", "luu_tru": "xoa",
}


def quyen_cua(conn: sqlite3.Connection, vai: str, tai_khoan: str) -> frozenset[str]:
    if conn.execute("SELECT 1 FROM qc_quyen_dat WHERE vai = ? AND tai_khoan = ?", (vai, tai_khoan)).fetchone() is None:
        return MAC_DINH
    return frozenset(
        q for (q,) in conn.execute("SELECT quyen FROM qc_quyen WHERE vai = ? AND tai_khoan = ?", (vai, tai_khoan))
        if q in QUYEN
    )


def co_quyen(conn: sqlite3.Connection, vai: str, tai_khoan: str, quyen: str) -> bool:
    return quyen in quyen_cua(conn, vai, tai_khoan)


def dat_quyen(conn: sqlite3.Connection, vai: str, tai_khoan: str, ds: list[str] | set[str], now: datetime) -> list[str]:
    """Đặt lại đúng danh sách quyền. Quyền lạ thì ValueError. Có quyền nào cũng kèm "xem"."""
    la = sorted(set(ds) - set(QUYEN))
    if la:
        raise ValueError(f"Quyền không có: {', '.join(la)}. Chỉ có: {', '.join(QUYEN)}.")
    moi = set(ds) | ({"xem"} if ds else set())
    conn.execute("DELETE FROM qc_quyen WHERE vai = ? AND tai_khoan = ?", (vai, tai_khoan))
    conn.executemany(
        "INSERT INTO qc_quyen (vai, tai_khoan, quyen) VALUES (?, ?, ?)", [(vai, tai_khoan, q) for q in sorted(moi)]
    )
    conn.execute(
        "INSERT INTO qc_quyen_dat (vai, tai_khoan, luc) VALUES (?, ?, ?) "
        "ON CONFLICT(vai, tai_khoan) DO UPDATE SET luc = excluded.luc",
        (vai, tai_khoan, now.isoformat(timespec="seconds")),
    )
    conn.commit()
    return [q for q in QUYEN if q in moi]
