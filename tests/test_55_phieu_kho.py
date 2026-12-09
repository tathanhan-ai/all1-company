"""Kiểm thử kho phiếu: bảng, trạng thái hiển thị, trigger hoạt động."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_kho import (
    NHAN_TRANG_THAI,
    NHAN_UU_TIEN,
    ensure_phieu_schema,
    tac_gia,
    trang_thai_hien_thi,
)

COT_MOI = {
    "uu_tien", "mo_ta", "du_an_id", "muc_tieu_id", "loai_viec", "nac_quyen",
    "duong_dung", "phong", "diem_tu_cham", "bat_dau_luc", "xong_luc",
}
BANG_MOI = {"phieu_binh_luan", "phieu_hoat_dong", "phieu_tac_gia_tam", "du_an", "muc_tieu"}


@pytest.fixture()
def ops(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    store.conn.row_factory = sqlite3.Row
    return eng


def _tao(ops):
    r = ops.create_delegated_task(
        title="Viết bài", assignee_slug="content", delegated_by="ceo", ticket_type="le"
    )
    code = r["task_code"] if isinstance(r, dict) else r
    return code


def _hd(conn, code):
    return conn.execute(
        "SELECT * FROM phieu_hoat_dong WHERE ma_phieu=? ORDER BY id", (code,)
    ).fetchall()


def test_schema_idempotent(ops):
    c = ops.conn
    for _ in range(3):
        ensure_phieu_schema(c)
    bang = {r[0] for r in c.execute("SELECT name FROM sqlite_master WHERE type='table'")}
    assert BANG_MOI <= bang
    cot = {r[1] for r in c.execute("PRAGMA table_info(office_tasks)")}
    assert COT_MOI <= cot
    assert c.execute("SELECT COUNT(*) FROM du_an WHERE dac_biet='khoi_tao'").fetchone()[0] == 1
    assert c.execute("SELECT ten FROM du_an WHERE dac_biet='khoi_tao'").fetchone()[0] == "Khởi tạo công ty"


@pytest.mark.parametrize(
    "status,rr,ma,buoc,tra",
    [
        ("not_started", 0, "todo", None, False),
        ("backlog", 0, "backlog", None, False),
        ("needs_revision", 0, "in_progress", None, True),
        ("review", 0, "in_review", "Đang chấm chéo vòng 1", False),
        ("review", 1, "in_review", "Đang chấm chéo vòng 2", False),
        ("awaiting_ceo", 0, "in_review", "Chờ anh/chị duyệt", False),
        ("awaiting_ops", 0, "in_review", "Chờ dán link", False),
        ("la-lung", 0, "in_progress", None, False),
    ],
)
def test_anh_xa_trang_thai(status, rr, ma, buoc, tra):
    kq = trang_thai_hien_thi({"status": status, "review_round": rr})
    assert kq["ma"] == ma
    assert kq["buoc_con"] == buoc
    assert bool(kq["bi_tra_ve"]) is tra
    if ma == "todo":
        assert kq["nhan"] == "Cần làm"


def test_trigger_ghi_hoat_dong(ops):
    c = ops.conn
    code = _tao(ops)
    hd = _hd(c, code)
    assert [r["loai"] for r in hd] == ["tao"]
    bd = c.execute("SELECT bat_dau_luc FROM office_tasks WHERE task_code=?", (code,)).fetchone()[0]
    assert bd
    c.execute("UPDATE office_tasks SET status='done' WHERE task_code=?", (code,))
    c.commit()
    hd = _hd(c, code)
    assert hd[-1]["loai"] == "doi_trang_thai"
    assert (hd[-1]["tu"], hd[-1]["den"]) == ("in_progress", "done")
    row = c.execute("SELECT xong_luc, bat_dau_luc FROM office_tasks WHERE task_code=?", (code,)).fetchone()
    assert row["xong_luc"] is not None
    n = len(hd)
    c.execute("UPDATE office_tasks SET status='done' WHERE task_code=?", (code,))
    c.commit()
    assert len(_hd(c, code)) == n
    c.execute("UPDATE office_tasks SET status='in_progress' WHERE task_code=?", (code,))
    c.commit()
    assert c.execute("SELECT bat_dau_luc FROM office_tasks WHERE task_code=?", (code,)).fetchone()[0] == row["bat_dau_luc"]


def test_bat_dau_luc_lan_dau_in_progress(ops):
    c = ops.conn
    code = _tao(ops)
    c.execute("UPDATE office_tasks SET status='todo', bat_dau_luc=NULL WHERE task_code=?", (code,))
    c.commit()
    assert c.execute("SELECT bat_dau_luc FROM office_tasks WHERE task_code=?", (code,)).fetchone()[0] is None
    c.execute("UPDATE office_tasks SET status='in_progress' WHERE task_code=?", (code,))
    c.commit()
    assert c.execute("SELECT bat_dau_luc FROM office_tasks WHERE task_code=?", (code,)).fetchone()[0]


def test_tac_gia_tren_dong_hoat_dong(ops):
    c = ops.conn
    code = _tao(ops)
    with tac_gia(c, "chu"):
        c.execute("UPDATE office_tasks SET status='blocked' WHERE task_code=?", (code,))
    assert _hd(c, code)[-1]["tac_gia"] == "chu"
    assert c.execute("SELECT COUNT(*) FROM phieu_tac_gia_tam").fetchone()[0] == 0
    c.execute("UPDATE office_tasks SET status='in_progress' WHERE task_code=?", (code,))
    c.commit()
    assert _hd(c, code)[-1]["tac_gia"] == ""


def test_doi_nguoi_nhan_ghi_hoat_dong(ops):
    c = ops.conn
    code = _tao(ops)
    c.execute("UPDATE office_tasks SET assignee_slug='qa' WHERE task_code=?", (code,))
    c.commit()
    d = _hd(c, code)[-1]
    assert (d["loai"], d["tu"], d["den"]) == ("giao_lai", "content", "qa")


def test_nhan_dung_bo_da_chot():
    assert NHAN_TRANG_THAI == {
        "backlog": "Chờ xếp", "todo": "Cần làm", "in_progress": "Đang làm",
        "in_review": "Chờ xem lại", "blocked": "Kẹt", "done": "Xong", "cancelled": "Huỷ",
    }
    assert NHAN_UU_TIEN == {"critical": "Khẩn", "high": "Cao", "medium": "Vừa", "low": "Thấp"}


def test_tac_gia_loi_thi_huy_phan_ghi_do(ops):
    c = ops.conn
    code = _tao(ops)
    c.commit()
    with pytest.raises(RuntimeError):
        with tac_gia(c, "chu"):
            c.execute("UPDATE office_tasks SET mo_ta='do' WHERE task_code=?", (code,))
            raise RuntimeError("hỏng")
    assert c.execute("SELECT mo_ta FROM office_tasks WHERE task_code=?", (code,)).fetchone()[0] == ""
    assert c.execute("SELECT COUNT(*) FROM phieu_tac_gia_tam").fetchone()[0] == 0


def test_khoi_dong_xoa_tac_gia_tam_sot_lai(ops):
    c = ops.conn
    # Tiến trình chết giữa khối tac_gia sau một commit: dòng tạm còn lại, mọi hoạt động sau sẽ mang tên sai.
    c.execute("INSERT OR REPLACE INTO phieu_tac_gia_tam (id, tac_gia) VALUES (1, 'chuyen_du_lieu')")
    c.commit()
    ensure_phieu_schema(c)
    assert c.execute("SELECT COUNT(*) FROM phieu_tac_gia_tam").fetchone()[0] == 0
    code = _tao(ops)
    assert _hd(c, code)[0]["tac_gia"] != "chuyen_du_lieu"
