"""Kiểm thử chuyển phiếu cũ (tasks/*.md) sang khuôn phiếu mới."""
from __future__ import annotations

import json
import sqlite3
from pathlib import Path

import pytest

from ai_office import cli
from ai_office.chuyen_phieu import chuyen_du_lieu_phieu, doc_phieu_tep
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

KHUNG = """---
ma: "{ma}"
ten: {ten}
trang_thai: {tt}
loai_phieu: {loai}
phong: "{phong}"
phieu_phong: "{cha}"
nguoi_lam: content
nguoi_cham: leader
loai_viec: "{lv}"
nac_quyen: "{nq}"
han: ""
muc_tieu: {mt}
phu_thuoc: []
can_chu_duyet: không
diem_tu_cham: "{dtc}"
diem_cham_cheo: ""
vong_cham: 0
tao_luc: ""
cap_nhat: ""
{them}---

# {ma} {ten}

## Yêu cầu

- **Kết quả cần có:** {mo_ta}
- **Skill dùng:** Không có

## Nhật ký

{nk}
"""


def _tep(**kw) -> str:
    d = dict(ten="Việc", tt="MỚI", loai="le", phong="", cha="", lv="", nq="", mt="Tăng doanh số",
             dtc="", them="", mo_ta="[điền]", nk="- x")
    d.update(kw)
    return KHUNG.format(**d)


NHAT_KY = (
    "- 2026-12-06 09:00 ceo: Nhận việc, bắt đầu.\n"
    "- [2026-12-06 10:30] ＠[Phòng Chiến lược và Nội dung]: Đã xem dàn ý.\n"
    "- [2026-12-06 21:00] chủ: Làm nhanh giúp."
)


@pytest.fixture()
def ops(tmp_path: Path):
    t = tmp_path / "tasks"
    t.mkdir()
    (t / "261206-05.md").write_text(
        _tep(ma="261206-05", ten="Viết bài Tết", lv="bai-viet", nq="3", dtc="8/10", mo_ta="Một bài 800 chữ", nk=NHAT_KY),
        encoding="utf-8", newline="\n")
    (t / "261207-03.md").write_text(
        _tep(ma="261207-03", ten="Chiến dịch Tết", loai="phong", phong="Marketing", them="ban_chung: campaigns/2612-tet/ban-chung.md\n"),
        encoding="utf-8", newline="\n")
    (t / "261207-03a.md").write_text(
        _tep(ma="261207-03a", ten="Bài con", loai="con", cha="261207-03"), encoding="utf-8", newline="\n")
    (t / "hong.md").write_text("---\nma: [oops\n  : :\n---\nxin chào\n", encoding="utf-8", newline="\n")
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    for s in ("ceo", "leader", "content"):
        eng.enable_role(s)
    store.conn.row_factory = sqlite3.Row
    return eng


def _dong(ops, ma):
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code=?", (ma,)).fetchone()


def _bl(ops, ma):
    return ops.conn.execute("SELECT * FROM phieu_binh_luan WHERE ma_phieu=? ORDER BY tao_luc, id", (ma,)).fetchall()


def test_thu_khong_ghi_gi(ops, tmp_path):
    kq = chuyen_du_lieu_phieu(ops, thu=True)
    assert kq["ok"] and kq["thu"] and kq["sao_luu"] is None
    assert kq["da_chuyen"] == 3
    assert not list((tmp_path / "luu-tru").glob("truoc-nang-cap-*"))
    assert ops.conn.execute("SELECT COUNT(*) FROM office_tasks").fetchone()[0] == 0
    assert ops.conn.execute("SELECT COUNT(*) FROM phieu_binh_luan").fetchone()[0] == 0


def test_chuyen_doc_du_truong_va_nhat_ky(ops):
    chuyen_du_lieu_phieu(ops)
    bl = _bl(ops, "261206-05")
    assert [(b["tac_gia_loai"], b["tac_gia"]) for b in bl] == [("vai", "ceo"), ("vai", "leader"), ("chu", "chu")]
    assert bl[0]["tao_luc"] == "2026-12-06T02:00:00+00:00"
    assert all(b["nguon"] == "chuyen_du_lieu" for b in bl)
    d = _dong(ops, "261206-05")
    assert d["loai_viec"] == "bai-viet" and d["nac_quyen"] == 3 and d["diem_tu_cham"] == 8
    assert d["mo_ta"] == "Một bài 800 chữ"
    assert d["muc_tieu_id"] is not None


def test_phieu_phong_thanh_du_an(ops):
    chuyen_du_lieu_phieu(ops)
    a, b = _dong(ops, "261207-03"), _dong(ops, "261207-03a")
    assert a["du_an_id"] is not None and a["du_an_id"] == b["du_an_id"]
    da = ops.conn.execute("SELECT * FROM du_an WHERE id=?", (a["du_an_id"],)).fetchone()
    assert da["thu_muc"] == "campaigns/2612-tet"


def test_chuyen_hai_lan_khong_nhan_doi(ops):
    chuyen_du_lieu_phieu(ops)
    n = ops.conn.execute("SELECT COUNT(*) FROM phieu_binh_luan").fetchone()[0]
    kq = chuyen_du_lieu_phieu(ops)
    assert kq["binh_luan_moi"] == kq["du_an_moi"] == kq["muc_tieu_moi"] == 0
    assert ops.conn.execute("SELECT COUNT(*) FROM phieu_binh_luan").fetchone()[0] == n


def test_tep_hong_thanh_phieu_ket(ops):
    kq = chuyen_du_lieu_phieu(ops)
    d = _dong(ops, "hong")
    assert d["status"] == "blocked" and "không đọc được" in d["blocked_reason"]
    assert kq["khong_doc_duoc"] == ["hong.md"]
    assert kq["da_chuyen"] == 3
    assert _dong(ops, "261206-05") is not None


def test_co_ban_sao_luu(ops, tmp_path):
    kq = chuyen_du_lieu_phieu(ops)
    sl = Path(kq["sao_luu"])
    assert sl.parent == tmp_path / "luu-tru" and sl.name.startswith("truoc-nang-cap-")
    goc = sorted(p.name for p in (tmp_path / "tasks").glob("*.md"))
    assert sorted(p.name for p in sl.glob("*.md")) == goc and len(goc) == 4
    for n in goc:
        assert (sl / n).read_bytes() == (tmp_path / "tasks" / n).read_bytes()


def test_doc_phieu_tep_mau_rong(ops, tmp_path):
    p = tmp_path / "tasks" / "261206-05.md"
    r = doc_phieu_tep(p)
    assert r["loai_viec"] == "bai-viet" and r["nac_quyen"] == 3 and len(r["nhat_ky"]) == 3
    assert doc_phieu_tep(tmp_path / "tasks" / "261207-03a.md")["mo_ta"] == ""
    assert doc_phieu_tep(tmp_path / "tasks" / "hong.md") is None


def test_cli_chuyen_du_lieu(tmp_path, capsys):
    ws = tmp_path / "cty"
    (ws / "tasks").mkdir(parents=True)
    (ws / "tasks" / "261206-05.md").write_text(_tep(ma="261206-05", nk=NHAT_KY), encoding="utf-8", newline="\n")
    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.conn.commit()
    store.conn.close()
    rc = cli.main(["phieu", "chuyen-du-lieu", "--thu", "--root", str(ws)])
    assert rc == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["thu"] is True and kq["da_chuyen"] == 1
