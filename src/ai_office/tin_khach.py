"""Trực tin nhắn khách qua ALL1 Chat (10/12/2026, chủ dự án duyệt: AI tự trả lời câu thường).

Máy không gọi được ALL1 Chat (MCP là connector của claude.ai, chỉ đoạn chat Claude dùng được). Nên bước `tin-khach`
của vòng tuần chỉ xếp một lời đánh thức `kiem_tin_khach` cho vai Sale & CSKH, 3 phút một lần trong giờ trực:

* đoạn chat Sale đang mở và đang chờ thì hook của nó nhận ngay, đoạn chat gọi `crm_pending_replies` rồi trả lời theo
  skill `tra-loi-khach-all1`;
* đoạn chat không mở thì lời bị bỏ (không đẩy sang CEO), AI dự phòng của ALL1 Chat vẫn trả lời khách;
* đã có một lời đang chờ thì không xếp thêm (đoạn chat bận không bị dồn lời).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, time
from pathlib import Path
from typing import Any

VAI = "sale-cskh"
LY_DO = "kiem_tin_khach"
GIO_BAT_DAU = time(7, 0)
GIO_KET_THUC = time(22, 30)


def trong_gio_truc(luc: datetime) -> bool:
    t = luc.time()
    return GIO_BAT_DAU <= t <= GIO_KET_THUC


def _co_loi_dang_cho(conn: sqlite3.Connection) -> bool:
    try:
        r = conn.execute(
            "SELECT 1 FROM danh_thuc WHERE vai = ? AND ly_do = ? AND trang_thai IN ('moi', 'cho') LIMIT 1",
            (VAI, LY_DO),
        ).fetchone()
    except sqlite3.OperationalError:
        return False
    return r is not None


def xep(ops: Any, now: datetime) -> dict[str, Any]:
    """Xếp một lời `kiem_tin_khach` cho vai Sale nếu đang trong giờ trực, vai bật, chưa tạm dừng, chưa có lời chờ."""
    from . import hang_viec

    if not trong_gio_truc(now):
        return {"da_xep": False, "ly_do": "ngoai_gio"}
    row = ops._find_roster_row(VAI)
    if row is None or int(row["active"] or 0) == 0:
        return {"da_xep": False, "ly_do": "vai_tat"}
    conn = ops.conn
    hang_viec.ensure_hang_viec_schema(conn)
    if hang_viec.dang_tam_dung(conn, VAI):
        return {"da_xep": False, "ly_do": "tam_dung"}
    if _co_loi_dang_cho(conn):
        return {"da_xep": False, "ly_do": "dang_co_loi_cho"}
    kq = hang_viec.danh_thuc(ops, VAI, ly_do=LY_DO)
    return {"da_xep": kq.get("duong") != "bo", "ly_do": kq.get("duong") or "", "id": kq.get("id")}


def chay_buoc(root: Path, conn: sqlite3.Connection, now: datetime) -> dict[str, Any]:
    """Bước `tin-khach` của vòng tuần (máy, không AI)."""
    from .vong_tuan import _mo_ops

    with _mo_ops(root, conn) as ops:
        return {"buoc": "tin-khach", **xep(ops, now)}
