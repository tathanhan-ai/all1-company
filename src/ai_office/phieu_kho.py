"""Kho phiếu kiểu Paperclip: bảng, trạng thái hiển thị, trigger ghi hoạt động.

Không import office_ops (office_ops import module này).
"""
from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta, timezone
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
    ("tu_cham_json", "TEXT NOT NULL DEFAULT ''"),
    ("gui_vai_ke_tiep", "TEXT NOT NULL DEFAULT ''"),
    ("dau_vao", "TEXT NOT NULL DEFAULT ''"),
    # Nhân vật, sản phẩm chủ chọn cho video Flow (JSON, xem thu_vien_video); rỗng là phiếu không có lựa chọn.
    ("video_chon", "TEXT NOT NULL DEFAULT ''"),
)

MOC_DA_CHUYEN = "chuyen_du_lieu_luc"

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
CREATE TABLE IF NOT EXISTS phieu_tep_bam (
    ma_phieu TEXT PRIMARY KEY,
    bam TEXT NOT NULL,
    ghi_luc TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS phieu_moc (
    khoa TEXT PRIMARY KEY,
    gia_tri TEXT NOT NULL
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
    # Dòng tác giả tạm chỉ sống trong một khối `tac_gia`; còn sót (tiến trình chết giữa khối) thì xoá khi khởi động.
    conn.execute("DELETE FROM phieu_tac_gia_tam")
    if not conn.execute("SELECT 1 FROM du_an WHERE dac_biet='khoi_tao'").fetchone():
        conn.execute(
            "INSERT INTO du_an (ten, dac_biet, tao_luc) VALUES (?, 'khoi_tao', ?)",
            (nfc("Khởi tạo công ty"), now_iso()),
        )
    conn.commit()
    from .thu_vien_video import ensure_schema as ensure_thu_vien_schema

    ensure_thu_vien_schema(conn)
    from .hang_viec import ensure_hang_viec_schema  # hang_viec nhập module này

    ensure_hang_viec_schema(conn)
    from .luot_chay import ensure_luot_chay_schema  # luot_chay nhập module này

    ensure_luot_chay_schema(conn)


def doc_moc(conn: sqlite3.Connection, khoa: str) -> str | None:
    r = conn.execute("SELECT gia_tri FROM phieu_moc WHERE khoa = ?", (khoa,)).fetchone()
    return None if r is None else str(r[0])


def dat_moc(conn: sqlite3.Connection, khoa: str, gia_tri: str) -> None:
    conn.execute("INSERT OR REPLACE INTO phieu_moc (khoa, gia_tri) VALUES (?, ?)", (khoa, nfc(str(gia_tri))))
    conn.commit()


def ghi_hoat_dong(
    conn: sqlite3.Connection,
    ma: str,
    loai: str,
    *,
    tac_gia: str = "",
    tu: str | None = None,
    den: str | None = None,
    chi_tiet: Mapping[str, Any] | str = "",
) -> None:
    """Thêm một dòng vào `phieu_hoat_dong`. Không commit."""
    if isinstance(chi_tiet, Mapping):
        ct = json.dumps(chi_tiet, ensure_ascii=False)
    else:
        ct = str(chi_tiet or "")
    conn.execute(
        "INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, chi_tiet, tao_luc) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            nfc(ma),
            nfc(loai),
            None if tu is None else nfc(str(tu)),
            None if den is None else nfc(str(den)),
            nfc(tac_gia),
            nfc(ct),
            now_iso(),
        ),
    )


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


def phieu_dto(
    row: Mapping[str, Any],
    *,
    ten_vai: Mapping[str, str],
    so_binh_luan: int = 0,
    so_viec_con: int = 0,
    dang_chay: bool = False,
    office_root: Any = None,
) -> dict[str, Any]:
    """Một dòng office_tasks thành JSON cho web (khoá tiếng Việt, không lộ cột nội bộ)."""
    from .thu_vien_video import doc_chon, dto_chon

    ht = trang_thai_hien_thi(row)
    nhan = str(_get(row, "assignee_slug", "") or "")
    cham = str(_get(row, "reviewer_slug", "") or "")
    return {
        "ma": _get(row, "task_code", ""),
        "tieu_de": _get(row, "title", ""),
        "mo_ta": _get(row, "mo_ta", ""),
        "trang_thai": ht["ma"],
        "nhan_trang_thai": ht["nhan"],
        "buoc_con": ht["buoc_con"],
        "bi_tra_ve": ht["bi_tra_ve"],
        "trang_thai_goc": ht["goc"],
        "uu_tien": _get(row, "uu_tien", "medium"),
        "nhan_uu_tien": NHAN_UU_TIEN.get(str(_get(row, "uu_tien", "medium")), "Vừa"),
        "nguoi_nhan": nhan,
        "ten_nguoi_nhan": ten_vai.get(nhan, nhan),
        "nguoi_cham": cham,
        "ten_nguoi_cham": ten_vai.get(cham, cham),
        "nguoi_tao": _get(row, "delegated_by", ""),
        "du_an_id": _get(row, "du_an_id"),
        "muc_tieu_id": _get(row, "muc_tieu_id"),
        "phieu_cha": _get(row, "parent_task_code"),
        "chan_boi": _get(row, "depends_on_code"),
        "loai_phieu": _get(row, "ticket_type", "le"),
        "loai_viec": _get(row, "loai_viec"),
        "lan_do": bool(int(_get(row, "requires_ceo_approval", 0) or 0)),
        "decision_id": _get(row, "decision_id"),
        "han": _get(row, "deadline_str", ""),
        "ngan_sach": int(_get(row, "budget_vnd", 0) or 0),
        "diem_tu_cham": _get(row, "diem_tu_cham"),
        "diem_cham_cheo": _get(row, "review_score"),
        "vong_cham": int(_get(row, "review_round", 0) or 0),
        "link_van_hanh": _get(row, "ops_evidence_url"),
        "tao_luc": _get(row, "created_at"),
        "bat_dau_luc": _get(row, "bat_dau_luc"),
        "xong_luc": _get(row, "xong_luc"),
        "cap_nhat_luc": _get(row, "updated_at"),
        "so_binh_luan": int(so_binh_luan),
        "so_viec_con": int(so_viec_con),
        "dang_chay": bool(dang_chay),
        "video": dto_chon(office_root, doc_chon(_get(row, "video_chon", ""))),
    }


def thong_ke_14_ngay(
    conn: sqlite3.Connection, *, vai: str | None = None, hom_nay: date | None = None
) -> list[dict[str, Any]]:
    """14 ngày gần nhất (giờ Việt Nam, ngày cũ trước): số phiếu tạo mỗi ngày theo trạng thái và ưu tiên."""
    from .bai_tuan import VN_TZ
    from .luot_chay import luot_theo_ngay

    hom = hom_nay or datetime.now(VN_TZ).date()
    ngay = [hom - timedelta(days=13 - i) for i in range(14)]
    ra: dict[str, dict[str, Any]] = {
        d.isoformat(): {"ngay": d.isoformat(), "theo_trang_thai": {}, "theo_uu_tien": {}, "luot_chay": {"thanh_cong": 0, "loi": 0}}
        for d in ngay
    }
    for d, so in luot_theo_ngay(conn, vai=vai, hom_nay=hom).items():
        if d in ra:
            ra[d]["luot_chay"] = dict(so)
    sql = "SELECT * FROM office_tasks"
    args: tuple[Any, ...] = ()
    if vai:
        sql += " WHERE assignee_slug = ?"
        args = (vai,)
    for r in conn.execute(sql, args).fetchall():
        keys = r.keys()
        row = {k: r[k] for k in keys}
        try:
            t = datetime.fromisoformat(str(row.get("created_at") or "").replace("Z", "+00:00"))
        except ValueError:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=timezone.utc)
        o = ra.get(t.astimezone(VN_TZ).date().isoformat())
        if o is None:
            continue
        tt = trang_thai_hien_thi(row)["ma"]
        up = str(row.get("uu_tien") or "medium")
        o["theo_trang_thai"][tt] = o["theo_trang_thai"].get(tt, 0) + 1
        o["theo_uu_tien"][up] = o["theo_uu_tien"].get(up, 0) + 1
    return [ra[d.isoformat()] for d in ngay]
