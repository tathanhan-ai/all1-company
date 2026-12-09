"""Dự án và mục tiêu của phiếu việc (kiểu Paperclip)."""
from __future__ import annotations

import re
import sqlite3
from pathlib import Path
from typing import Any

from ai_office.memory_store import now_iso
from ai_office.text_vn import fold_vn, nfc

MAU_DU_AN: tuple[str, ...] = ("#ec4899", "#3b82f6", "#22c55e", "#8b5cf6", "#f59e0b", "#06b6d4")
TRANG_THAI_DU_AN = ("backlog", "planned", "in_progress", "completed", "cancelled")
TRANG_THAI_MUC_TIEU = ("planned", "active", "achieved", "cancelled")

_GOAL_KHONG_GAN = {"viec le", "phieu viec claude cowork"}


def _dict(row: Any) -> dict[str, Any]:
    return {k: row[k] for k in row.keys()}


def _chuan_thu_muc(thu_muc: str, office_root: Path | None = None) -> str:
    s = nfc(str(thu_muc or "")).strip()
    if not s:
        return ""
    if s.startswith(("/", "\\")) or re.match(r"^[A-Za-z]:", s):
        raise ValueError("Thư mục phải là đường dẫn tương đối trong công ty")
    parts = re.split(r"[\\/]+", s)
    if any(p == ".." for p in parts):
        raise ValueError("Thư mục không được chứa '..'")
    if any(":" in p or "\x00" in p for p in parts):
        raise ValueError("Thư mục không được chứa dấu ':' hay ký tự rỗng")
    duong = "/".join(p for p in parts if p and p != ".")
    if office_root is not None and duong:
        goc = Path(office_root).resolve()
        if not (goc / duong).resolve().is_relative_to(goc):
            raise ValueError("Thư mục phải nằm trong thư mục công ty")
    return duong


def tao_du_an(
    conn: sqlite3.Connection,
    *,
    ten: str,
    mau: str = "",
    mo_ta: str = "",
    thu_muc: str = "",
    trang_thai: str = "in_progress",
    office_root: Path | None = None,
) -> dict[str, Any]:
    """`office_root` có thì thư mục còn được kiểm bằng resolve() (liên kết ra ngoài công ty bị chặn)."""
    ten = " ".join(nfc(str(ten or "")).split())
    if not 1 <= len(ten) <= 120:
        raise ValueError("Tên dự án phải dài 1 đến 120 ký tự")
    if trang_thai not in TRANG_THAI_DU_AN:
        raise ValueError(f"Trạng thái dự án không hợp lệ: {trang_thai}")
    duong = _chuan_thu_muc(thu_muc, office_root)
    mau = str(mau or "").strip()
    if mau and not re.fullmatch(r"#[0-9a-fA-F]{6}", mau):
        raise ValueError("Màu dự án phải có dạng #RRGGBB")
    if not mau:
        n = conn.execute("SELECT COUNT(*) FROM du_an").fetchone()[0]
        mau = MAU_DU_AN[int(n) % len(MAU_DU_AN)]
    cur = conn.execute(
        "INSERT INTO du_an (ten, mau, mo_ta, trang_thai, thu_muc, tao_luc) VALUES (?,?,?,?,?,?)",
        (ten, nfc(mau), nfc(mo_ta), trang_thai, duong, now_iso()),
    )
    conn.commit()
    return lay_du_an(conn, int(cur.lastrowid))  # type: ignore[return-value]


def lay_du_an(conn: sqlite3.Connection, du_an_id: int) -> dict[str, Any] | None:
    conn.row_factory = sqlite3.Row
    row = conn.execute("SELECT * FROM du_an WHERE id = ?", (du_an_id,)).fetchone()
    return _dict(row) if row else None


def _liet_ke(conn: sqlite3.Connection, bang: str, cot: str, order: str) -> list[dict[str, Any]]:
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        f"""SELECT b.*,
                   COUNT(t.id) AS so_phieu,
                   COALESCE(SUM(CASE WHEN t.status = 'done' THEN 1 ELSE 0 END), 0) AS so_xong
            FROM {bang} b LEFT JOIN office_tasks t ON t.{cot} = b.id
            GROUP BY b.id ORDER BY {order}"""
    ).fetchall()
    return [_dict(r) for r in rows]


def liet_ke_du_an(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return _liet_ke(conn, "du_an", "du_an_id", "(b.dac_biet = 'khoi_tao') DESC, b.id")


def tao_muc_tieu(
    conn: sqlite3.Connection,
    *,
    ten: str,
    mo_ta: str = "",
    nguon_goal_title: str | None = None,
) -> dict[str, Any]:
    ten = " ".join(nfc(str(ten or "")).split())
    if not 1 <= len(ten) <= 200:
        raise ValueError("Tên mục tiêu phải dài 1 đến 200 ký tự")
    nguon = nfc(nguon_goal_title) if nguon_goal_title else None
    cur = conn.execute(
        "INSERT INTO muc_tieu (ten, mo_ta, nguon_goal_title, tao_luc) VALUES (?,?,?,?)",
        (ten, nfc(mo_ta), nguon, now_iso()),
    )
    conn.commit()
    conn.row_factory = sqlite3.Row
    return _dict(conn.execute("SELECT * FROM muc_tieu WHERE id = ?", (cur.lastrowid,)).fetchone())


def muc_tieu_theo_goal_title(conn: sqlite3.Connection, goal_title: str) -> int | None:
    g = " ".join(nfc(str(goal_title or "")).split())
    if not g or fold_vn(g).lower().strip() in _GOAL_KHONG_GAN:
        return None
    row = conn.execute("SELECT id FROM muc_tieu WHERE nguon_goal_title = ?", (g,)).fetchone()
    if row:
        return int(row[0])
    return int(tao_muc_tieu(conn, ten=g[:200], nguon_goal_title=g)["id"])


def liet_ke_muc_tieu(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    return _liet_ke(conn, "muc_tieu", "muc_tieu_id", "b.id")
