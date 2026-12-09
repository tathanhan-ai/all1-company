"""Kiểm thử chủ giao thẳng phiếu cho một vai, tệp phiếu và báo Trực ban."""
from __future__ import annotations

import datetime as dt
import sqlite3
import unicodedata
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import tao_phieu_cua_chu
from ai_office.phieu_tep import cap_nhat_dong_tep, them_nhat_ky_tep
from ai_office.text_vn import nfc

MAU = """---
ma: "{ma}"
ten: Việc viết tay
trang_thai: MỚI
loai_phieu: le
phong: ""
phieu_phong: ""
nguoi_lam: content
nguoi_cham: leader
loai_viec: ""
nac_quyen: ""
han: ""
muc_tieu: việc lẻ
phu_thuoc: []
can_chu_duyet: không
diem_tu_cham: ""
diem_cham_cheo: ""
vong_cham: 0
tao_luc: ""
cap_nhat: ""
---

# {ma} Việc viết tay

## Nhật ký

- x
"""


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    store.conn.row_factory = sqlite3.Row
    return eng


def _dong(ops, ma):
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code=?", (ma,)).fetchone()


def _hang_doi(ops):
    from ai_office.channel_outbox import ensure_channel_outbox_schema

    ensure_channel_outbox_schema(ops.conn)
    return ops.conn.execute("SELECT * FROM channel_outbox").fetchall()


def test_chu_giao_thang_cho_vai_bat_ky(ops, tmp_path):
    r = tao_phieu_cua_chu(ops, tieu_de="Viết 3 bài Facebook", nguoi_nhan="content")
    ma = r["task_code"]
    assert r["status"] == "not_started"
    d = _dong(ops, ma)
    assert d["delegated_by"] == "chu" and d["uu_tien"] == "medium" and d["ticket_type"] == "le"
    tep = tmp_path / "tasks" / f"{ma}.md"
    assert tep.is_file()
    p = ops._parse_markdown_task_ticket(tep)
    assert p["status"] == "not_started"
    assert p["assignee_slug"] == "content"
    assert p["reviewer_slug"] == r["reviewer_slug"]
    hd = _hang_doi(ops)
    assert len(hd) == 1 and f"nhận phiếu {ma}" in hd[0]["content_text"]


def test_backlog_khong_danh_thuc(ops, tmp_path):
    r = tao_phieu_cua_chu(ops, tieu_de="Việc để sau", nguoi_nhan="content", trang_thai="backlog")
    ma = r["task_code"]
    assert _dong(ops, ma)["status"] == "backlog"
    assert _hang_doi(ops) == []
    ops.sync_markdown_task_tickets()
    assert _dong(ops, ma)["status"] == "backlog"
    assert "trang_thai: CHỜ XẾP" in (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")


def test_vai_tat_bi_tu_choi(ops):
    with pytest.raises(ValueError, match="đang TẮT"):
        tao_phieu_cua_chu(ops, tieu_de="Việc", nguoi_nhan="seo")


def test_ngan_sach_bat_lan_do(ops):
    r = tao_phieu_cua_chu(ops, tieu_de="Chạy quảng cáo", nguoi_nhan="content", ngan_sach_vnd=500000)
    assert _dong(ops, r["task_code"])["requires_ceo_approval"] == 1


def test_ma_moi_tranh_tep_chua_doc(ops, tmp_path):
    hom_nay = dt.date.today().strftime("%y%m%d")
    ma0 = f"{hom_nay}-01"
    (tmp_path / "tasks" / f"{ma0}.md").write_text(MAU.format(ma=ma0), encoding="utf-8")
    r = tao_phieu_cua_chu(ops, tieu_de="Việc mới", nguoi_nhan="content")
    assert r["task_code"] == f"{hom_nay}-02"
    ma = r["task_code"]
    c1 = tao_phieu_cua_chu(ops, tieu_de="Con 1", nguoi_nhan="content", phieu_cha=ma)
    assert c1["task_code"] == f"{ma}a"
    assert _dong(ops, c1["task_code"])["ticket_type"] == "con"
    c2 = tao_phieu_cua_chu(ops, tieu_de="Con 2", nguoi_nhan="content", phieu_cha=ma)
    assert c2["task_code"] == f"{ma}b"


def test_tieu_de_ky_tu_la_doc_lai_dung(ops, tmp_path):
    tieu_de = unicodedata.normalize("NFD", 'Giá "sốc" | 50%: chốt đơn')
    r = tao_phieu_cua_chu(ops, tieu_de=tieu_de, nguoi_nhan="content")
    p = ops._parse_markdown_task_ticket(tmp_path / "tasks" / f"{r['task_code']}.md")
    assert p["title"] == nfc(tieu_de)
    ops._sync_tasks_markdown()


def test_cap_nhat_dong_tep_chi_doi_mot_dong(ops, tmp_path):
    r = tao_phieu_cua_chu(ops, tieu_de="Việc A", nguoi_nhan="content")
    ma = r["task_code"]
    tep = tmp_path / "tasks" / f"{ma}.md"
    truoc = tep.read_bytes().split(b"\n")
    assert cap_nhat_dong_tep(tmp_path, ma, "trang_thai", "HUỶ") is True
    sau = tep.read_bytes().split(b"\n")
    assert len(truoc) == len(sau)
    khac = [i for i, (a, b) in enumerate(zip(truoc, sau)) if a != b]
    assert len(khac) == 1
    assert ops._parse_markdown_task_ticket(tep)["status"] == "cancelled"
    assert cap_nhat_dong_tep(tmp_path, "999999-99", "trang_thai", "XONG") is False


def test_them_nhat_ky_tep(ops, tmp_path):
    r = tao_phieu_cua_chu(ops, tieu_de="Việc B", nguoi_nhan="content")
    ma = r["task_code"]
    tep = tmp_path / "tasks" / f"{ma}.md"
    assert them_nhat_ky_tep(tmp_path, ma, "- 2026-12-09 10:00 ceo: xong.") is True
    txt = tep.read_text(encoding="utf-8")
    assert txt.rstrip("\n").endswith("ceo: xong.")
    # có mục sau Nhật ký: giữ nguyên
    tep.write_text(txt.rstrip("\n") + "\n\n## Phụ lục\n\nNội dung phụ\n", encoding="utf-8")
    assert them_nhat_ky_tep(tmp_path, ma, "- dòng hai") is True
    t2 = tep.read_text(encoding="utf-8")
    assert t2.index("- dòng hai") < t2.index("## Phụ lục")
    assert t2.endswith("## Phụ lục\n\nNội dung phụ\n")
    assert them_nhat_ky_tep(tmp_path, "999999-99", "x") is False
