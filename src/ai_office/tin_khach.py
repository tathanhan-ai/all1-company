"""Trực tin nhắn khách qua ALL1 Chat, 24/24, tiết kiệm lượt Claude (10/12/2026).

Máy không gọi được ALL1 Chat (MCP là connector của claude.ai, nối bằng bấm Cho phép, không có khoá cho máy chủ). Nên
bước `tin-khach` của vòng tuần (tác vụ chạy mỗi phút) chỉ xếp một lời đánh thức `kiem_tin_khach` cho vai Sale & CSKH,
theo nhịp thích ứng để mỗi lượt Claude đều đáng:

* đang có khách (Sale vừa trả lời khách trong 20 phút qua): 1 phút một lần, khách nhắn tiếp được trả lời ngay;
* ban ngày (07:00–22:30) không có khách: 5 phút một lần;
* ban đêm: 15 phút một lần (AI dự phòng của ALL1 Chat vẫn trả lời khi Claude chưa tới lượt).

Đoạn chat Sale không mở thì lời bị bỏ (không đẩy sang CEO). Đã có một lời đang chờ thì không xếp thêm.
Mốc "vừa trả lời khách" do hook ghi khi Sale gọi `crm_inbox_reply` (`ghi_vua_tra_loi`).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any

VAI = "sale-cskh"
LY_DO = "kiem_tin_khach"
GIO_BAT_DAU = time(7, 0)
GIO_KET_THUC = time(22, 30)
PHUT_DANG_CO_KHACH = 1
PHUT_BAN_NGAY = 5
PHUT_BAN_DEM = 15
CON_KHACH_TRONG = timedelta(minutes=20)
TEP_TRANG_THAI = Path(".memory") / "tin-khach.json"


def trong_gio_truc(luc: datetime) -> bool:
    """Ban ngày (nhịp 5 phút); ngoài khoảng này là ban đêm (nhịp 15 phút)."""
    t = luc.time()
    return GIO_BAT_DAU <= t <= GIO_KET_THUC


def _doc(root: Path) -> dict[str, Any]:
    try:
        data = json.loads((Path(root) / TEP_TRANG_THAI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _ghi(root: Path, data: dict[str, Any]) -> None:
    p = Path(root) / TEP_TRANG_THAI
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_suffix(".tmp")
    tam.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tam.replace(p)


def _luc(s: Any) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(s or ""))
    except ValueError:
        return None
    return t if t.tzinfo is not None else None


def ghi_vua_tra_loi(root: Path, now: datetime) -> None:
    """Hook gọi khi vai Sale gửi tin cho khách: mở nhịp 1 phút trong 20 phút tới."""
    data = _doc(root)
    data["lan_tra_loi_cuoi"] = now.isoformat()
    _ghi(root, data)


def nhip_phut(root: Path, now: datetime) -> int:
    """Số phút giữa hai lần đánh thức Sale lúc này."""
    tra_loi = _luc(_doc(root).get("lan_tra_loi_cuoi"))
    if tra_loi is not None and now - tra_loi < CON_KHACH_TRONG:
        return PHUT_DANG_CO_KHACH
    return PHUT_BAN_NGAY if trong_gio_truc(now) else PHUT_BAN_DEM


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
    """Xếp một lời `kiem_tin_khach` cho vai Sale khi tới lượt theo nhịp, vai bật, chưa tạm dừng, chưa có lời chờ."""
    from . import hang_viec

    root = Path(ops.office_root)
    nhip = nhip_phut(root, now)
    lan_truoc = _luc(_doc(root).get("lan_xep_cuoi"))
    # Trừ 20 giây: tác vụ mỗi phút không chạy đúng từng giây, đừng để trễ thêm một nhịp.
    if lan_truoc is not None and now - lan_truoc < timedelta(minutes=nhip) - timedelta(seconds=20):
        return {"da_xep": False, "ly_do": "chua_toi_luot", "nhip_phut": nhip}
    row = ops._find_roster_row(VAI)
    if row is None or int(row["active"] or 0) == 0:
        return {"da_xep": False, "ly_do": "vai_tat", "nhip_phut": nhip}
    conn = ops.conn
    hang_viec.ensure_hang_viec_schema(conn)
    if hang_viec.dang_tam_dung(conn, VAI):
        return {"da_xep": False, "ly_do": "tam_dung", "nhip_phut": nhip}
    if _co_loi_dang_cho(conn):
        return {"da_xep": False, "ly_do": "dang_co_loi_cho", "nhip_phut": nhip}
    kq = hang_viec.danh_thuc(ops, VAI, ly_do=LY_DO)
    da_xep = kq.get("duong") != "bo"
    if da_xep:
        data = _doc(root)
        data["lan_xep_cuoi"] = now.isoformat()
        _ghi(root, data)
    return {"da_xep": da_xep, "ly_do": kq.get("duong") or "", "id": kq.get("id"), "nhip_phut": nhip}


def chay_buoc(root: Path, conn: sqlite3.Connection, now: datetime) -> dict[str, Any]:
    """Bước `tin-khach` của vòng tuần (máy, không AI)."""
    from .vong_tuan import _mo_ops

    with _mo_ops(root, conn) as ops:
        return {"buoc": "tin-khach", **xep(ops, now)}
