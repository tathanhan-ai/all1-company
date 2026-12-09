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


def _bl_tru_he_thong(ops, ma):
    """Bỏ bình luận hệ thống của hàng đánh thức (lời "Chưa ai nhận" khi giao phiếu mà chưa ai trực)."""
    return [b for b in _bl(ops, ma) if b["nguon"] != "he_thong"]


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


def test_tep_khong_phai_utf8_va_ngay_sai(ops, tmp_path):
    t = tmp_path / "tasks"
    (t / "loi-ma.md").write_bytes(b"---\nma: \"x\"\nten: \xff\xfe\n---\n")
    (t / "261208-01.md").write_text(
        _tep(ma="261208-01", nk="- 2026-02-30 09:00 ceo: Ngày không có thật.\n- 2026-12-08 09:00 ceo: Ngày thật."),
        encoding="utf-8", newline="\n")
    kq = chuyen_du_lieu_phieu(ops)
    assert "loi-ma.md" in kq["khong_doc_duoc"] and "hong.md" in kq["khong_doc_duoc"]
    assert _dong(ops, "loi-ma")["status"] == "blocked"
    assert [b["noi_dung"] for b in _bl(ops, "261208-01")] == ["Ngày thật."]
    assert _dong(ops, "261207-03a")["du_an_id"] is not None  # các bước sau vẫn chạy
    assert chuyen_du_lieu_phieu(ops, thu=True)["binh_luan_moi"] == 0


def test_khong_nhan_doi_muc_tieu_tao_tren_web(ops):
    from ai_office.du_an_muc_tieu import tao_muc_tieu

    mt = tao_muc_tieu(ops.conn, ten="Tăng doanh số")
    chuyen_du_lieu_phieu(ops)  # lần đầu: phiếu chưa có mục tiêu thì được gắn theo tên
    ops.conn.execute("UPDATE office_tasks SET muc_tieu_id = ? WHERE task_code = '261206-05'", (mt["id"],))
    ops.conn.commit()
    n = ops.conn.execute("SELECT COUNT(*) FROM muc_tieu").fetchone()[0]
    kq = chuyen_du_lieu_phieu(ops)
    assert kq["muc_tieu_moi"] == 0
    assert ops.conn.execute("SELECT COUNT(*) FROM muc_tieu").fetchone()[0] == n
    assert _dong(ops, "261206-05")["muc_tieu_id"] == mt["id"]


def test_du_an_tu_bang(ops):
    now = "2026-12-07T00:00:00+00:00"
    for ma, loai, cha in (("261209-01", "phong", None), ("261209-01a", "con", "261209-01")):
        ops.conn.execute(
            "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by, "
            "delegation_depth, status, requires_ceo_approval, action_type, ticket_type, parent_task_code, "
            "campaign_shared_brief_path, created_at, updated_at) VALUES (?, 'g', ?, 'ceo', 'ceo', 'ceo', 1, 'not_started', "
            "0, 'standard_work', ?, ?, ?, ?, ?)",
            (ma, ma, loai, cha, "campaigns/2612-tet/ban-chung.md" if cha is None else None, now, now),
        )
    ops.conn.commit()
    chuyen_du_lieu_phieu(ops)
    a, b = _dong(ops, "261209-01"), _dong(ops, "261209-01a")
    assert a["du_an_id"] is not None and a["du_an_id"] == b["du_an_id"]
    assert ops.conn.execute("SELECT thu_muc FROM du_an WHERE id=?", (a["du_an_id"],)).fetchone()[0] == "campaigns/2612-tet"


def test_mau_con_nguyen_dang_cho(ops, tmp_path):
    t = tmp_path / "tasks"
    (t / "261208-02.md").write_text(
        _tep(ma="261208-02", nq="[1-5, lấy từ ops/bots.md]", dtc="[0-10]", mt="Tăng 20% [FACT-012]"),
        encoding="utf-8", newline="\n")
    r = doc_phieu_tep(t / "261208-02.md")
    assert r["nac_quyen"] is None and r["diem_tu_cham"] is None
    from ai_office.chuyen_phieu import _sach

    assert _sach("Tăng 20% [FACT-012]") == "Tăng 20% [FACT-012]" and _sach("[điền]") == ""


def test_khong_ghi_de_bang_rong(ops):
    chuyen_du_lieu_phieu(ops)
    ops.conn.execute("UPDATE office_tasks SET loai_viec = 'sua-tay' WHERE task_code = '261207-03a'")
    ops.conn.commit()
    chuyen_du_lieu_phieu(ops)
    assert _dong(ops, "261207-03a")["loai_viec"] == "sua-tay"


def test_bao_nguoi_cai_dat_mot_lan(ops, monkeypatch):
    from ai_office import thong_bao

    goi: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **kw: goi.append(text) or True)
    chuyen_du_lieu_phieu(ops)
    assert len(goi) == 1
    chuyen_du_lieu_phieu(ops)
    assert len(goi) == 1


def test_cli_loi_khong_traceback(tmp_path, capsys, monkeypatch):
    ws = tmp_path / "cty"
    (ws / ".memory").mkdir(parents=True)
    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.conn.commit()
    store.conn.close()
    from ai_office import chuyen_phieu

    def hong(*a, **k):
        raise RuntimeError("giả lập")

    monkeypatch.setattr(chuyen_phieu, "chuyen_du_lieu_phieu", hong)
    assert cli.main(["phieu", "chuyen-du-lieu", "--root", str(ws)]) == 1
    kq = json.loads(capsys.readouterr().out)
    assert kq["ok"] is False and "loi" in kq


# ---- Đợt sửa sau lượt kiểm cả nhánh ----
@pytest.mark.parametrize("dong", [
    "trang_thai: KẸT THIEU_CONG_CU: lemo-opuscar",
    "trang_thai: 'KẸT THIEU_CONG_CU: lemo-opuscar'",
    'trang_thai: "KET THIEU_CONG_CU: lemo-opuscar"',
])
def test_ket_thieu_cong_cu(ops, tmp_path, dong):
    p = tmp_path / "tasks" / "261208-03.md"
    p.write_text(_tep(ma="261208-03", nk="- 2026-12-08 09:00 san-xuat: Máy thiếu công cụ.").replace("trang_thai: MỚI", dong),
                 encoding="utf-8", newline="\n")
    base = OfficeOperationsEngine._parse_markdown_task_ticket(p)
    assert base is not None and base["status"] == "blocked"
    assert base["blocked_reason"] == "THIEU_CONG_CU: lemo-opuscar"
    d = doc_phieu_tep(p)
    assert d is not None and d["status"] == "blocked" and len(d["nhat_ky"]) == 1
    ops.sync_markdown_task_tickets()
    r = _dong(ops, "261208-03")
    assert r["status"] == "blocked" and r["blocked_reason"] == "THIEU_CONG_CU: lemo-opuscar"
    kq = chuyen_du_lieu_phieu(ops)
    assert "261208-03.md" not in kq["khong_doc_duoc"]
    assert _dong(ops, "261208-03")["blocked_reason"] == "THIEU_CONG_CU: lemo-opuscar"


@pytest.mark.parametrize("dong,ly_do", [
    ("trang_thai: KẸT", None),
    ("trang_thai: KẸT: thiếu bảng giá", "thiếu bảng giá"),
    ("trang_thai: KẸT CHO_CHU", "CHO_CHU"),
])
def test_ket_cac_dang_khac(ops, tmp_path, dong, ly_do):
    p = tmp_path / "tasks" / "261208-04.md"
    p.write_text(_tep(ma="261208-04").replace("trang_thai: MỚI", dong), encoding="utf-8", newline="\n")
    base = OfficeOperationsEngine._parse_markdown_task_ticket(p)
    assert base["status"] == "blocked" and base["blocked_reason"] == ly_do


@pytest.mark.parametrize("ma_tho", ["ma: ..\\CLAUDE",'ma: "a/b"', "ma: ..", 'ma: "x..y"', 'ma: "-x"'])
def test_ma_phieu_la_bi_tu_choi(ops, tmp_path, ma_tho):
    from ai_office.phieu_tep import cap_nhat_dong_tep, them_nhat_ky_tep

    claude = tmp_path / "CLAUDE.md"
    claude.write_text("---\ntrang_thai: giữ\n---\n# Hiến pháp\n\n## Nhật ký\n", encoding="utf-8", newline="\n")
    goc = claude.read_bytes()
    p = tmp_path / "tasks" / "la.md"
    p.write_text(_tep(ma="X").replace('ma: "X"', ma_tho), encoding="utf-8", newline="\n")
    assert OfficeOperationsEngine._parse_markdown_task_ticket(p) is None
    assert doc_phieu_tep(p) is None
    ops.sync_markdown_task_tickets()
    assert ops.conn.execute("SELECT COUNT(*) FROM office_tasks WHERE task_code NOT IN "
                            "('261206-05','261207-03','261207-03a')").fetchone()[0] == 0
    kq = chuyen_du_lieu_phieu(ops)
    assert "la.md" in kq["khong_doc_duoc"] and _dong(ops, "la")["status"] == "blocked"
    ma_la = ("..\\CLAUDE","../CLAUDE", "a/b", "..", "x..y", "-x", "", "a" * 65)
    for ma in ma_la:
        assert cap_nhat_dong_tep(tmp_path, ma, "trang_thai", "XONG") is False
        assert them_nhat_ky_tep(tmp_path, ma, "- chèn") is False
    assert claude.read_bytes() == goc
    from ai_office.phieu_tep import duong_tep_phieu

    for ma in ma_la:
        with pytest.raises(ValueError):
            duong_tep_phieu(tmp_path, ma)
    assert duong_tep_phieu(tmp_path, "261209-01a") == (tmp_path / "tasks" / "261209-01a.md").resolve()


@pytest.mark.parametrize("noi_dung", [
    "Nhớ ghi rõ giá",
    "Giá: 50k, hạn: thứ Sáu",
    "Dòng một\nDòng hai   có  khoảng trắng",
    "Viết dài " * 40,
])
def test_binh_luan_web_khong_nhan_doi_khi_chuyen_lai(ops, noi_dung):
    from ai_office.phieu_giao import tao_phieu_cua_chu, them_binh_luan

    ma = tao_phieu_cua_chu(ops, tieu_de="Viết bài", nguoi_nhan="content")["task_code"]
    them_binh_luan(ops, ma, noi_dung=noi_dung)
    chuyen_du_lieu_phieu(ops)
    kq = chuyen_du_lieu_phieu(ops)
    bl = _bl_tru_he_thong(ops, ma)
    assert len(bl) == 1 and bl[0]["nguon"] == "web"
    assert kq["binh_luan_moi"] == 0
    assert chuyen_du_lieu_phieu(ops, thu=True)["binh_luan_moi"] == 0


def test_hai_binh_luan_giong_nhau_cung_phut_van_hai(ops):
    from ai_office.phieu_giao import tao_phieu_cua_chu, them_binh_luan

    ma = tao_phieu_cua_chu(ops, tieu_de="Viết bài", nguoi_nhan="content")["task_code"]
    a = them_binh_luan(ops, ma, noi_dung="OK")
    b = them_binh_luan(ops, ma, noi_dung="OK")
    assert a["id"] != b["id"]
    chuyen_du_lieu_phieu(ops)
    assert len(_bl_tru_he_thong(ops, ma)) == 2


def test_dong_tao_phieu_tren_web_khong_thanh_binh_luan(ops):
    from ai_office.phieu_giao import tao_phieu_cua_chu

    ma = tao_phieu_cua_chu(ops, tieu_de="Viết bài", nguoi_nhan="content")["task_code"]
    assert chuyen_du_lieu_phieu(ops, thu=True)["binh_luan_moi"] == 3  # chỉ 3 dòng của 261206-05
    chuyen_du_lieu_phieu(ops)
    assert _bl_tru_he_thong(ops, ma) == []


def test_khong_commit_trong_khoi_tac_gia(ops):
    class _Dem:
        def __init__(self, conn):
            self._c = conn
            self.trong_khoi = 0

        def __getattr__(self, k):
            return getattr(self._c, k)

        def commit(self):
            if self._c.execute("SELECT COUNT(*) FROM phieu_tac_gia_tam").fetchone()[0]:
                self.trong_khoi += 1
            return self._c.commit()

    dem = _Dem(ops.conn)
    ops.conn = dem
    chuyen_du_lieu_phieu(ops)
    ops.conn = dem._c
    assert ops.conn.execute("SELECT COUNT(*) FROM muc_tieu").fetchone()[0] >= 1  # có tạo mục tiêu
    assert _dong(ops, "261206-05")["muc_tieu_id"] is not None
    assert dem.trong_khoi == 0


def test_created_at_lay_tu_tao_luc(ops, tmp_path):
    from ai_office.phieu_giao import tao_phieu_cua_chu

    t = tmp_path / "tasks"
    (t / "261201-02.md").write_text(_tep(ma="261201-02").replace('tao_luc: ""', 'tao_luc: "2026-12-01 09:30"'),
                                    encoding="utf-8", newline="\n")
    (t / "261201-03.md").write_text(_tep(ma="261201-03").replace('tao_luc: ""', "tao_luc: 2026-12-02"),
                                    encoding="utf-8", newline="\n")
    (t / "261201-04.md").write_text(_tep(ma="261201-04").replace('tao_luc: ""', 'tao_luc: "[YYYY-MM-DD HH:mm]"'),
                                    encoding="utf-8", newline="\n")
    ops.sync_markdown_task_tickets()  # sync thường chạy trước: created_at đang là giờ sync
    truoc_04 = _dong(ops, "261201-04")["created_at"]
    ma_web = tao_phieu_cua_chu(ops, tieu_de="Viết bài", nguoi_nhan="content")["task_code"]
    truoc_web = _dong(ops, ma_web)["created_at"]
    chuyen_du_lieu_phieu(ops)
    assert _dong(ops, "261201-02")["created_at"] == "2026-12-01T02:30:00+00:00"
    tao = ops.conn.execute(
        "SELECT tao_luc FROM phieu_hoat_dong WHERE ma_phieu = '261201-02' AND loai = 'tao'").fetchone()[0]
    assert tao == "2026-12-01T02:30:00+00:00"
    assert _dong(ops, "261201-03")["created_at"] == "2026-12-01T17:00:00+00:00"
    assert _dong(ops, "261201-04")["created_at"] == truoc_04
    assert _dong(ops, ma_web)["created_at"] == truoc_web  # phiếu web: giữ giờ chính xác tới giây
