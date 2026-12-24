"""Bàn giao ca đọc là làm tiếp được (`ai_office.ban_giao_ca`, docs/36: E8)."""
from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

import pytest

from ai_office import ban_giao_ca as bg
from ai_office import mcp_server
from ai_office.memory_store import OfficeMemoryStore

GIO = dt.datetime(2026, 12, 24, 3, 0, tzinfo=dt.timezone.utc)
DU = {"viec": "Lên đơn 2 hộp, khách đã cho địa chỉ", "khach_hay_viec": "khách hỏi máy B, trang Facebook 2",
      "ma": "7f3a9c1e-1111-2222-3333-444455556666", "han": "2026-12-24 17:30"}


@pytest.fixture()
def kho(tmp_path: Path):
    s = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    yield s
    s.close()


def _luu(kho, *viec, **kw):
    return mcp_server.dispatch_tool(kho, "save_handoff", {
        "department": "sales", "working_on": "Trực tin khách", "next_steps": "Làm các việc còn dở", "viec_mo": list(viec), **kw})


def test_du_bon_o_thi_nguoi_sau_doc_duoc(kho, tmp_path) -> None:
    kq = _luu(kho, {**DU, "han": "không hạn", "viec": "Hỏi lại cỡ"}, DU)
    assert kq["ok"] and "can_sua" not in kq, kq
    tom = kho.build_startup_brief(department="sales")
    assert DU["ma"] in tom and "hạn: 2026-12-24 17:30" in tom
    assert tom.index("Lên đơn 2 hộp") < tom.index("Hỏi lại cỡ")  # có hạn thì đứng trước
    state = (tmp_path / "ops" / "STATE.md").read_text(encoding="utf-8")
    assert "Việc còn dở của `sales`" in state and "giờ Việt Nam" in state and DU["ma"] in state


@pytest.mark.parametrize(("doi", "noi"), [
    ({"ma": "7f3a…"}, "rút gọn"), ({"ma": "conv 7f3a..."}, "rút gọn"), ({"han": "chiều nay"}, "hạn"), ({"han": ""}, "hạn"),
    ({"khach_hay_viec": ""}, "khách hay phiếu nào"), ({"viec": "Gọi lại sáng mai"}, "ngày cụ thể"), ({"khach_hay_viec": "chủ"}, "không phải ai đang giữ"),
])
def test_thieu_thi_van_luu_va_noi_ro_dong_nao(kho, doi, noi) -> None:
    kq = _luu(kho, DU, {**DU, **doi})
    assert kq["ok"] and len(kq["can_sua"]) == 1 and kq["can_sua"][0].startswith("Dòng 2") and noi in kq["can_sua"][0], kq
    assert kho.conn.execute("SELECT viec_mo FROM handoffs").fetchone()[0].count('"viec"') == 2


def test_viet_thanh_mot_cau_thi_khong_mat(kho) -> None:
    kq = _luu(kho, "Khiếu nại, chờ chủ | nt-1004 | 16:00")
    assert "Khiếu nại, chờ chủ" in kho.conn.execute("SELECT viec_mo FROM handoffs").fetchone()[0] and "Dòng 1" in kq["can_sua"][0]


def test_o_viet_tu_do_mo_ho_thi_nhac(kho) -> None:
    kq = _luu(kho, DU, next_steps="Chiều nay gửi lại cho khách ở conv 81ab9f…")
    assert any("Chiều nay" in x for x in kq["can_sua"]) and any("rút gọn" in x for x in kq["can_sua"])


def test_khong_luu_ten_that_so_dien_thoai(kho) -> None:
    _luu(kho, {**DU, "khach_hay_viec": "chị Nguyễn Thị Lan, trang 2"})
    assert "Nguyễn Thị Lan" not in kho.conn.execute("SELECT viec_mo FROM handoffs").fetchone()[0]


@pytest.mark.parametrize(("chu", "ra"), [
    ("17:30 24/12", "2026-12-24 17:30"), ("24/12 17:30", "2026-12-24 17:30"), ("2026-12-24", "2026-12-24"), ("Không hạn", "không hạn"), ("2026-13-40 10:00", None), ("sớm", None),
])
def test_doc_han(chu, ra) -> None:
    assert bg.doc_han(chu, GIO) == ra


def test_gio_viet_nam() -> None:
    assert bg.gio_vn("2026-12-24T18:30:00+00:00") == "2026-12-25 01:30"


def test_kho_ban_cu_them_cot(tmp_path) -> None:
    db = tmp_path / ".memory" / "office_brain.db"
    db.parent.mkdir()
    c = sqlite3.connect(db)
    c.execute("CREATE TABLE handoffs (department TEXT PRIMARY KEY, working_on TEXT NOT NULL, completed TEXT, blocked_by TEXT, "
              "next_steps TEXT NOT NULL, updated_at TEXT NOT NULL)")
    c.execute("INSERT INTO handoffs VALUES ('sales', 'Việc cũ', '', '', 'Làm tiếp', '2026-12-20T01:00:00+00:00')")
    c.commit(); c.close()
    s = OfficeMemoryStore(db_path=db, office_root=tmp_path, enable_neural=False)
    try:
        assert "Việc cũ" in s.build_startup_brief(department="sales")
        assert _luu(s, DU)["ok"]
    finally:
        s.close()
