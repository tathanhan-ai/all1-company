"""Kiểm thử chủ giao thẳng phiếu cho một vai, tệp phiếu và báo Trực ban."""
from __future__ import annotations

import datetime as dt
import sqlite3
import unicodedata
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import (
    CAU_KHONG_KEO_TAY,
    doi_nguoi_nhan_cua_chu,
    doi_trang_thai_cua_chu,
    liet_ke_binh_luan,
    liet_ke_hoat_dong,
    them_binh_luan,
    tao_phieu_cua_chu,
)
from ai_office.phieu_tep import cap_nhat_dong_tep, them_nhat_ky_tep
from ai_office.security import verify_red_lane_approval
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
    ops.sync_markdown_task_tickets()
    assert _dong(ops, r["task_code"])["title"] == nfc(tieu_de)
    ops._sync_tasks_markdown()
    bang = (tmp_path / "ops" / "TASKS_BOARD.md").read_text(encoding="utf-8")
    assert nfc(tieu_de).replace("|", "/") in bang


def test_gia_tri_co_ngoac_vuong_khong_bi_sync_ghi_de(ops, tmp_path):
    from ai_office.du_an_muc_tieu import tao_muc_tieu

    m = tao_muc_tieu(ops.conn, ten="[Q1] Tăng đơn")
    ma = _tao(ops, tieu_de="[Gấp] Viết bài Tết", muc_tieu_id=m["id"])
    ops.sync_markdown_task_tickets()
    d = _dong(ops, ma)
    assert d["title"] == "[Gấp] Viết bài Tết"
    assert d["goal_title"] == "[Q1] Tăng đơn"


def test_o_mau_ngoac_vuong_van_la_o_mau(ops, tmp_path):
    tep = tmp_path / "tasks" / "261201-07.md"
    txt = MAU.format(ma="261201-07")
    for cu, moi in (
        ("ten: Việc viết tay", 'ten: "[Tên việc]"'),
        ("nguoi_lam: content", 'nguoi_lam: "[tên vai, ví dụ content]"'),
        ("muc_tieu: việc lẻ", 'muc_tieu: "[mã mục tiêu]"'),
        ('han: ""', 'han: "[YYYY-MM-DD HH:mm]"'),
        ('phieu_phong: ""', 'phieu_phong: "[mã phiếu phòng cha]"'),
    ):
        txt = txt.replace(cu, moi)
    tep.write_text(txt + "\n- **Skill dùng:** [tên skill]\n", encoding="utf-8")
    p = ops._parse_markdown_task_ticket(tep)
    assert p["title"] == "261201-07" and p["assignee_slug"] == "content"
    assert p["goal_title"] == "Phiếu việc Claude Cowork" and p["deadline_str"] is None
    assert p["parent_task_code"] is None and p["skill_name"] is None
    tep.write_text(txt.replace('han: "[YYYY-MM-DD HH:mm]"', 'han: "2026-12-20 [gấp]"')
                   + "\n- **Skill dùng:** viet-bai [v2]\n", encoding="utf-8")
    p = ops._parse_markdown_task_ticket(tep)
    assert p["deadline_str"] == "2026-12-20 [gấp]" and p["skill_name"] == "viet-bai [v2]"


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


# ---- Task 3 ----
def _tao(ops, **kw):
    kw.setdefault("tieu_de", "Việc thử")
    kw.setdefault("nguoi_nhan", "content")
    return tao_phieu_cua_chu(ops, **kw)["task_code"]


def _dat(ops, ma, **cot):
    for k, v in cot.items():
        ops.conn.execute(f"UPDATE office_tasks SET {k} = ? WHERE task_code = ?", (v, ma))
    ops.conn.commit()


def _cau(ops):
    return [r["content_text"] for r in _hang_doi(ops)]


def _binh_luan_chu(ops, ma):
    """Bình luận của chủ (bỏ bình luận hệ thống như lời "Chưa ai nhận")."""
    return [b for b in liet_ke_binh_luan(ops.conn, ma) if b["tac_gia_loai"] == "chu"]


def test_binh_luan_danh_thuc_nguoi_nhan(ops, tmp_path):
    ma = _tao(ops)
    ops.conn.execute("DELETE FROM channel_outbox")
    r = them_binh_luan(ops, ma, noi_dung="Nhớ thêm giá nhé")
    assert r["ok"] and r["mo_lai"] is False and r["trang_thai"] == "todo"
    assert len(_binh_luan_chu(ops, ma)) == 1
    assert any("chủ vừa bình luận phiếu" in c for c in _cau(ops))
    assert "chủ: Nhớ thêm giá nhé" in (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")


def test_binh_luan_phieu_ket_mo_lai(ops):
    ma = _tao(ops)
    _dat(ops, ma, status="blocked", blocked_reason="thiếu dữ liệu")
    r = them_binh_luan(ops, ma, noi_dung="Đã có dữ liệu")
    assert r["mo_lai"] is True
    d = _dong(ops, ma)
    assert d["status"] == "not_started" and d["blocked_reason"] is None


def _phieu_xong(ops):
    ma = _tao(ops)
    _dat(ops, ma, status="done", requires_ceo_approval=1, decision_id="RED-261209-01", review_score=90, review_round=2)
    ops.conn.execute("DELETE FROM channel_outbox")
    ops.conn.commit()
    return ma


def test_binh_luan_phieu_xong_khong_tu_mo_lai(ops):
    ma = _phieu_xong(ops)
    r = them_binh_luan(ops, ma, noi_dung="Cảm ơn")
    assert r["mo_lai"] is False
    d = _dong(ops, ma)
    assert d["status"] == "done" and d["decision_id"] == "RED-261209-01"
    assert any("chủ vừa bình luận phiếu" in c for c in _cau(ops))


def test_mo_lai_tach_decision_id(ops, tmp_path):
    ma = _phieu_xong(ops)
    r = them_binh_luan(ops, ma, noi_dung="Làm lại giúp", mo_lai=True)
    assert r["mo_lai"] is True and r["trang_thai"] == "todo"
    d = _dong(ops, ma)
    assert d["status"] == "not_started" and d["decision_id"] is None and d["review_round"] == 0
    hd = [h for h in liet_ke_hoat_dong(ops.conn, ma) if h["loai"] == "mo_lai"]
    assert len(hd) == 1 and "RED-261209-01" in hd[0]["chi_tiet"]
    assert any("được chủ mở lại" in c for c in _cau(ops))
    assert "trang_thai: MỚI" in (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")


def test_khoa_nguon_khong_nhan_doi(ops):
    ma = _tao(ops)
    a = them_binh_luan(ops, ma, noi_dung="a", khoa_nguon="x:1")
    b = them_binh_luan(ops, ma, noi_dung="a", khoa_nguon="x:1")
    assert a["id"] == b["id"] and b["mo_lai"] is False
    assert len(_binh_luan_chu(ops, ma)) == 1


def test_binh_luan_loi_dau_vao(ops):
    with pytest.raises(KeyError):
        them_binh_luan(ops, "999999-99", noi_dung="x")
    ma = _tao(ops)
    with pytest.raises(ValueError):
        them_binh_luan(ops, ma, noi_dung="   ")


def test_doi_trang_thai_cua_chu(ops):
    ma = _tao(ops, trang_thai="backlog")
    ops.conn.execute("DELETE FROM channel_outbox") if _hang_doi(ops) else None
    assert doi_trang_thai_cua_chu(ops, ma, "todo")["trang_thai"] == "todo"
    assert any(f"nhận phiếu {ma}" in c for c in _cau(ops))
    assert doi_trang_thai_cua_chu(ops, ma, "backlog")["trang_thai"] == "backlog"
    assert _dong(ops, ma)["status"] == "backlog"
    _dat(ops, ma, status="in_progress")
    with pytest.raises(PermissionError) as e:
        doi_trang_thai_cua_chu(ops, ma, "done")
    assert str(e.value) == CAU_KHONG_KEO_TAY
    assert doi_trang_thai_cua_chu(ops, ma, "cancelled")["ok"]
    assert _dong(ops, ma)["status"] == "cancelled"
    assert doi_trang_thai_cua_chu(ops, ma, "cancelled")["ok"]
    hd = [h for h in liet_ke_hoat_dong(ops.conn, ma) if h["loai"] == "doi_trang_thai"]
    chu = [h for h in hd if h["den"] in ("not_started", "backlog", "cancelled")]
    assert chu and all(h["tac_gia"] == "chu" for h in chu)
    assert doi_trang_thai_cua_chu(ops, ma, "todo")["trang_thai"] == "todo"
    assert _dong(ops, ma)["status"] == "not_started"


def test_doi_nguoi_nhan(ops, tmp_path):
    ops.enable_role("social")
    ma = _tao(ops)
    ops.conn.execute("DELETE FROM channel_outbox")
    ops.conn.commit()
    doi_nguoi_nhan_cua_chu(ops, ma, "social")
    hd = [h for h in liet_ke_hoat_dong(ops.conn, ma) if h["loai"] == "giao_lai"]
    assert len(hd) == 1 and hd[0]["tac_gia"] == "chu"
    assert any("được giao lại" in c for c in _cau(ops))
    assert "nguoi_lam: social" in (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    with pytest.raises(ValueError, match="đang TẮT"):
        doi_nguoi_nhan_cua_chu(ops, ma, "seo")


# ---- Ruling 5 ----
def test_tieu_de_gom_mot_dong(ops, tmp_path):
    r = tao_phieu_cua_chu(ops, tieu_de="  Viết \n\n bài\t\t  hay  ", nguoi_nhan="content")
    ma = r["task_code"]
    assert _dong(ops, ma)["title"] == "Viết bài hay"
    assert "ten: Viết bài hay\n" in (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")


def test_cap_nhat_dong_gom_xuong_dong(ops, tmp_path):
    ma = _tao(ops)
    assert cap_nhat_dong_tep(tmp_path, ma, "ten", "a\nb \r\n  c")
    assert "ten: a b c\n" in (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")


def test_bom_va_crlf_duoc_giu(ops, tmp_path):
    ma = _tao(ops)
    tep = tmp_path / "tasks" / f"{ma}.md"
    goc = tep.read_bytes().decode("utf-8").replace("\n", "\r\n")
    tep.write_bytes(b"\xef\xbb\xbf" + goc.encode("utf-8"))
    assert cap_nhat_dong_tep(tmp_path, ma, "trang_thai", "XONG")
    assert tep.read_bytes().startswith(b"\xef\xbb\xbf")
    assert them_nhat_ky_tep(tmp_path, ma, "- dòng mới")
    b = tep.read_bytes()
    assert b.startswith(b"\xef\xbb\xbf") and b.count(b"\xef\xbb\xbf") == 1
    assert "- dòng mới\r\n".encode() in b
    assert b.replace(b"\r\n", b"").count(b"\n") == 0


def test_ngan_sach_am_bi_tu_choi(ops):
    with pytest.raises(ValueError):
        tao_phieu_cua_chu(ops, tieu_de="Việc", nguoi_nhan="content", ngan_sach_vnd=-1)


# ---- Đợt sửa sau lượt kiểm cả nhánh ----
_DAT = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=2)
_TRUOT = dict(yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=1, trong_quyen_han=1)


def _ai_ghi_tep(tmp_path, ma, **dong):
    """Giả lập AI ghi tiến độ vào tệp phiếu như hướng dẫn trong LUAT-CHUNG."""
    for k, v in dong.items():
        assert cap_nhat_dong_tep(tmp_path, ma, k, v)


def _mo_lai(ops, ma, cach):
    if cach == "binh_luan":
        assert them_binh_luan(ops, ma, noi_dung="Sửa lại nội dung quảng cáo", mo_lai=True)["mo_lai"] is True
    else:
        assert doi_trang_thai_cua_chu(ops, ma, "todo")["trang_thai"] == "todo"


@pytest.mark.parametrize("ghi_vong", [False, True])
@pytest.mark.parametrize("cach", ["binh_luan", "doi_trang_thai"])
def test_mo_lai_lan_do_khong_dung_lai_loi_duyet_cu(ops, tmp_path, cach, ghi_vong):
    quyet = tmp_path / "ops" / "DECISIONS.md"
    ma = _tao(ops, tieu_de="Chạy quảng cáo Tết", ngan_sach_vnd=500000)
    r1 = ops.submit_peer_review(task_code=ma, **_DAT)
    did1 = r1["decision_id"]
    assert r1["status"] == "awaiting_ceo" and did1
    _ai_ghi_tep(tmp_path, ma, trang_thai="CHỜ DUYỆT", **({"vong_cham": "1", "diem_cham_cheo": "10"} if ghi_vong else {}))
    ops.sync_markdown_task_tickets()
    assert verify_red_lane_approval(did1, quyet) is False
    ops.apply_ceo_approval_to_task(ma, verdict="DUYỆT")
    _ai_ghi_tep(tmp_path, ma, trang_thai="XONG")
    ops.sync_markdown_task_tickets()
    assert _dong(ops, ma)["status"] == "done"
    assert verify_red_lane_approval(did1, quyet) is True

    _mo_lai(ops, ma, cach)
    ops.sync_markdown_task_tickets()
    d = _dong(ops, ma)
    assert d["status"] == "not_started" and d["decision_id"] is None and d["review_round"] == 0

    r2 = ops.submit_peer_review(task_code=ma, **_DAT)
    did2 = r2["decision_id"]
    assert r2["status"] == "awaiting_ceo" and did2
    assert did2.upper() != did1.upper()
    _ai_ghi_tep(tmp_path, ma, trang_thai="CHỜ DUYỆT", vong_cham="1", diem_cham_cheo="10")
    ops.sync_markdown_task_tickets()
    assert _dong(ops, ma)["decision_id"] == did2
    assert verify_red_lane_approval(did2, quyet) is False  # chủ chưa duyệt nội dung mới
    ops.apply_ceo_approval_to_task(ma, verdict="DUYỆT")
    assert verify_red_lane_approval(did2, quyet) is True


def test_mo_lai_lan_do_ma_trinh_chu_khi_truot_cung_moi(ops, tmp_path):
    quyet = tmp_path / "ops" / "DECISIONS.md"
    ma = _tao(ops, tieu_de="Chạy quảng cáo", ngan_sach_vnd=500000)
    ops.submit_peer_review(task_code=ma, **_TRUOT)
    r = ops.submit_peer_review(task_code=ma, **_TRUOT)
    e1 = _dong(ops, ma)["decision_id"]
    assert r["status"] == "blocked" and e1
    ops.apply_ceo_approval_to_task(ma, verdict="DUYỆT")
    assert verify_red_lane_approval(e1, quyet) is True
    assert doi_trang_thai_cua_chu(ops, ma, "todo")["trang_thai"] == "todo"
    ops.submit_peer_review(task_code=ma, **_TRUOT)
    ops.submit_peer_review(task_code=ma, **_TRUOT)
    e2 = _dong(ops, ma)["decision_id"]
    assert e2 and e2.upper() != e1.upper()
    assert verify_red_lane_approval(e2, quyet) is False


def test_mo_lai_roi_dong_bo_khong_khoi_phuc_vong_cham(ops, tmp_path):
    ma = _tao(ops)
    _ai_ghi_tep(tmp_path, ma, vong_cham="1", diem_cham_cheo="9", trang_thai="XONG")
    ops.sync_markdown_task_tickets()
    d = _dong(ops, ma)
    assert (d["status"], d["review_round"], d["review_score"]) == ("done", 1, 9)
    them_binh_luan(ops, ma, noi_dung="Mở lại", mo_lai=True)
    ops.sync_markdown_task_tickets()
    d = _dong(ops, ma)
    assert d["status"] == "not_started"
    assert d["review_round"] == 0 and d["review_score"] is None
    txt = (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    assert "vong_cham: 0\n" in txt and "diem_cham_cheo: ''\n" in txt and "trang_thai: MỚI\n" in txt


def test_giao_lai_tinh_lai_nguoi_cham(ops, tmp_path):
    ops.enable_role("leader")
    ma = _tao(ops)
    assert _dong(ops, ma)["reviewer_slug"] == "leader"
    doi_nguoi_nhan_cua_chu(ops, ma, "leader")
    ops.sync_markdown_task_tickets()
    d = _dong(ops, ma)
    assert d["assignee_slug"] == "leader"
    assert d["reviewer_slug"] != "leader"
    vai = ops._find_roster_row("leader")
    assert d["reviewer_slug"] == ops._resolve_v5_reviewer(vai, ticket_type="le", delegator_row=None)
    txt = (tmp_path / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    assert f"nguoi_cham: {d['reviewer_slug']}\n" in txt


def test_cap_nhat_dong_qua_dai_bao_value_error(ops, tmp_path):
    ma = _tao(ops)
    tep = tmp_path / "tasks" / f"{ma}.md"
    truoc = tep.read_bytes()
    with pytest.raises(ValueError):  # trước đây là assert (mất khi chạy python -O)
        cap_nhat_dong_tep(tmp_path, ma, "ten", "chữ " * 6000)
    assert tep.read_bytes() == truoc


def test_mo_lai_ghi_tep_sau_commit(ops, tmp_path, monkeypatch):
    """Ghi tệp lỗi (ví dụ tệp bị khoá) không được làm mất lần mở lại đã ghi vào bảng."""
    import ai_office.phieu_giao as pg

    ma = _tao(ops)
    _dat(ops, ma, status="done")

    def _loi(*a, **k):
        raise PermissionError("khoá tệp")

    monkeypatch.setattr(pg, "cap_nhat_dong_tep", _loi)
    with pytest.raises(PermissionError):
        them_binh_luan(ops, ma, noi_dung="Làm lại", mo_lai=True)
    assert _dong(ops, ma)["status"] == "not_started"
    assert len(_binh_luan_chu(ops, ma)) == 1
