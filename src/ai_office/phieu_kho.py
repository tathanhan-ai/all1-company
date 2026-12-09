"""Kho phiếu kiểu Paperclip: bảng, trạng thái hiển thị, trigger ghi hoạt động.

Không import office_ops (office_ops import module này).
"""
from __future__ import annotations

import sqlite3
from collections.abc import Iterator, Mapping
from contextlib import contextmanager
from typing import Any

from .memory_store import now_iso
from .text_vn import nfc

TRANG_THAI: tuple[str, ...] = (
    "backlog", "todo", "in_progress", "in_review", "blocked", "done", "cancelled",
)
NHAN_TRANG_THAI: dict[str, str] = {
    "backlog": "Chờ xếp",
    "todo": "Cần làm",
    "in_progress": "Đang làm",
    "in_review": "Chờ xem lại",
    "blocked": "Kẹt",
    "done": "Xong",
    "cancelled": "Huỷ",
}
UU_TIEN: tuple[str, ...] = ("critical", "high", "medium", "low")
NHAN_UU_TIEN: dict[str, str] = {
    "critical": "Khẩn",
    "high": "Cao",
    "medium": "Vừa",
    "low": "Thấp",
}

PHIEU_COT_MOI: tuple[tuple[str, str], ...] = (
    ("uu_tien", "TEXT NOT NULL DEFAULT 'medium'"),
    ("mo_ta", "TEXT NOT NULL DEFAULT ''"),
    ("du_an_id", "INTEGER"),
    ("muc_tieu_id", "INTEGER"),
    ("loai_viec", "TEXT"),
    ("nac_quyen", "INTEGER"),
    ("duong_dung", "TEXT"),
    ("phong", "TEXT"),
    ("diem_tu_cham", "INTEGER"),
    ("bat_dau_luc", "TEXT"),
    ("xong_luc", "TEXT"),
)

_NOW = "strftime('%Y-%m-%dT%H:%M:%S+00:00','now')"

_SCHEMA = f"""
CREATE TABLE IF NOT EXISTS phieu_binh_luan (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_phieu TEXT NOT NULL,
    tac_gia_loai TEXT NOT NULL,
    tac_gia TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    nguon TEXT NOT NULL,
    khoa_nguon TEXT UNIQUE,
    tao_luc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS phieu_hoat_dong (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ma_phieu TEXT NOT NULL,
    loai TEXT NOT NULL,
    tu TEXT,
    den TEXT,
    tac_gia TEXT NOT NULL DEFAULT '',
    chi_tiet TEXT NOT NULL DEFAULT '',
    tao_luc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS phieu_tac_gia_tam (
    id INTEGER PRIMARY KEY CHECK (id = 1),
    tac_gia TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS du_an (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten TEXT NOT NULL,
    mau TEXT NOT NULL DEFAULT '',
    mo_ta TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'in_progress',
    thu_muc TEXT NOT NULL DEFAULT '',
    dac_biet TEXT NOT NULL DEFAULT '',
    tao_luc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS muc_tieu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten TEXT NOT NULL,
    mo_ta TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'active',
    nguon_goal_title TEXT UNIQUE,
    tao_luc TEXT NOT NULL
);
CREATE TRIGGER IF NOT EXISTS trg_phieu_tao AFTER INSERT ON office_tasks BEGIN
  INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, tao_luc)
  VALUES (NEW.task_code, 'tao', NULL, NEW.status,
          COALESCE((SELECT tac_gia FROM phieu_tac_gia_tam WHERE id = 1), NEW.delegated_by),
          COALESCE(NULLIF(NEW.created_at, ''), {_NOW}));
  UPDATE office_tasks SET bat_dau_luc = COALESCE(bat_dau_luc, {_NOW})
   WHERE task_code = NEW.task_code AND NEW.status = 'in_progress';
END;
CREATE TRIGGER IF NOT EXISTS trg_phieu_doi_trang_thai AFTER UPDATE OF status ON office_tasks
WHEN OLD.status IS NOT NEW.status BEGIN
  INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, tao_luc)
  VALUES (NEW.task_code, 'doi_trang_thai', OLD.status, NEW.status,
          COALESCE((SELECT tac_gia FROM phieu_tac_gia_tam WHERE id = 1), ''),
          {_NOW});
  UPDATE office_tasks SET bat_dau_luc = {_NOW}
   WHERE task_code = NEW.task_code AND NEW.status = 'in_progress' AND bat_dau_luc IS NULL;
  UPDATE office_tasks SET xong_luc = {_NOW}
   WHERE task_code = NEW.task_code AND NEW.status = 'done';
END;
CREATE TRIGGER IF NOT EXISTS trg_phieu_giao_lai AFTER UPDATE OF assignee_slug ON office_tasks
WHEN OLD.assignee_slug IS NOT NEW.assignee_slug BEGIN
  INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, tao_luc)
  VALUES (NEW.task_code, 'giao_lai', OLD.assignee_slug, NEW.assignee_slug,
          COALESCE((SELECT tac_gia FROM phieu_tac_gia_tam WHERE id = 1), ''),
          {_NOW});
END;
"""


def ensure_phieu_schema(conn: sqlite3.Connection) -> None:
    """Tạo cột, bảng, trigger cho phiếu; chạy lại nhiều lần vẫn an toàn."""
    cot_co = {str(r[1]) for r in conn.execute("PRAGMA table_info(office_tasks)").fetchall()}
    for ten, ddl in PHIEU_COT_MOI:
        if ten not in cot_co:
            conn.execute(f"ALTER TABLE office_tasks ADD COLUMN {ten} {ddl}")
    conn.executescript(_SCHEMA)
    if not conn.execute("SELECT 1 FROM du_an WHERE dac_biet='khoi_tao'").fetchone():
        conn.execute(
            "INSERT INTO du_an (ten, dac_biet, tao_luc) VALUES (?, 'khoi_tao', ?)",
            (nfc("Khởi tạo công ty"), now_iso()),
        )
    conn.commit()


def _get(row: Mapping[str, Any], key: str, default: Any = None) -> Any:
    try:
        v = row[key]
    except (KeyError, IndexError):
        return default
    return default if v is None else v


def trang_thai_hien_thi(row: Mapping[str, Any]) -> dict[str, Any]:
    """Ánh xạ trạng thái nội bộ sang bảy trạng thái hiển thị kiểu Paperclip."""
    goc = str(_get(row, "status", "") or "")
    ma = "in_progress"
    buoc: str | None = None
    tra_ve = False
    if goc == "backlog":
        ma = "backlog"
    elif goc in ("not_started", "pending"):
        ma = "todo"
    elif goc in ("in_progress", "working"):
        ma = "in_progress"
    elif goc == "needs_revision":
        tra_ve = True
    elif goc in ("review", "peer_reviewed"):
        ma = "in_review"
        try:
            vong = int(_get(row, "review_round", 0) or 0)
        except (TypeError, ValueError):
            vong = 0
        buoc = f"Đang chấm chéo vòng {min(vong + 1, 2)}"
    elif goc == "awaiting_ceo":
        ma, buoc = "in_review", "Chờ anh/chị duyệt"
    elif goc == "awaiting_ops":
        ma, buoc = "in_review", "Chờ dán link"
    elif goc in ("blocked", "done", "cancelled"):
        ma = goc
    return {
        "ma": ma,
        "nhan": NHAN_TRANG_THAI[ma],
        "buoc_con": buoc,
        "bi_tra_ve": tra_ve,
        "goc": goc,
    }


@contextmanager
def tac_gia(conn: sqlite3.Connection, ten: str) -> Iterator[None]:
    """Trong khối này, dòng hoạt động do trigger ghi mang tác giả `ten`."""
    conn.execute("INSERT OR REPLACE INTO phieu_tac_gia_tam (id, tac_gia) VALUES (1, ?)", (nfc(ten),))
    try:
        yield
    except BaseException:
        conn.rollback()  # huỷ phần ghi dở của khối lỗi
        conn.execute("DELETE FROM phieu_tac_gia_tam WHERE id = 1")
        conn.commit()
        raise
    else:
        conn.execute("DELETE FROM phieu_tac_gia_tam WHERE id = 1")
        conn.commit()
