"""Bảo vệ Nâng cao và chạy thử của phòng quảng cáo.

- Nghỉ ngẫu nhiên giữa hai lần ghi trên cùng tài khoản (`nghi_min`..`nghi_max` giây theo tiền tệ ở `qc_tran`): nhịp
  sửa không đều như máy, và hai lệnh không dồn vào nhau. Đang nghỉ thì đề nghị chờ vòng sau, không bỏ.
- Chạy thử: máy xét luật, xin duyệt như thật nhưng không gửi gì lên nền tảng; đề nghị kết thúc ở `chay_thu`.
Cả hai chỉ chủ đặt (hook chặn AI ghi bảng `qc_`).
"""

from __future__ import annotations

import json
import secrets
import sqlite3
from datetime import datetime, timedelta

KHOA_CHAY_THU = "chay_thu"
_NGHI_TOI_DA = 120  # giây, như Ads Agent


def chay_thu(conn: sqlite3.Connection) -> bool:
    h = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (KHOA_CHAY_THU,)).fetchone()
    if h is None:
        return False
    try:
        return bool(json.loads(h[0]))
    except (TypeError, ValueError):
        return False


def dat_chay_thu(conn: sqlite3.Connection, bat: bool) -> None:
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (KHOA_CHAY_THU, json.dumps(bool(bat))),
    )
    conn.commit()


def _khoa_nghi(tai_khoan: str) -> str:
    return f"nghi_den:{tai_khoan}"


def dang_nghi(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> bool:
    h = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (_khoa_nghi(tai_khoan),)).fetchone()
    if h is None:
        return False
    try:
        den = datetime.fromisoformat(str(h[0]))
    except ValueError:
        return False
    if den.tzinfo is None and now.tzinfo is not None:
        den = den.replace(tzinfo=now.tzinfo)
    return now < den


def khoang_nghi(conn: sqlite3.Connection, tai_khoan: str) -> tuple[int, int]:
    h = conn.execute(
        "SELECT r.nghi_min, r.nghi_max FROM qc_tai_khoan t JOIN qc_tran r ON r.tien_te = t.tien_te WHERE t.ma = ?",
        (tai_khoan,),
    ).fetchone()
    if h is None:
        return 0, 0
    lo = max(0, min(int(h[0] or 0), _NGHI_TOI_DA))
    hi = max(lo, min(int(h[1] or 0), _NGHI_TOI_DA))
    return lo, hi


def sau_khi_ghi(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> None:
    """Vừa gửi một lệnh ghi lên tài khoản: hẹn lần ghi kế tiếp sau một khoảng ngẫu nhiên. Không commit."""
    lo, hi = khoang_nghi(conn, tai_khoan)
    if hi <= 0:
        return
    giay = lo + secrets.randbelow(hi - lo + 1)
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (_khoa_nghi(tai_khoan), (now + timedelta(seconds=giay)).isoformat(timespec="seconds")),
    )


def tran_gia_thau(conn: sqlite3.Connection, tien_te: str) -> int | None:
    h = conn.execute("SELECT tran_gia_thau FROM qc_tran WHERE tien_te = ?", (tien_te.upper(),)).fetchone()
    return int(h[0]) if h and h[0] is not None else None
