"""Task 5: vai Đăng bài, bốn công cụ MCP và skill hẹn giờ Business Suite (fanpage 1a)."""

from __future__ import annotations

import hashlib
import json
import re
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from ai_office import dang_bai_cong_cu as dbc
from ai_office import luot_hen_gio, so_duyet
from ai_office.bai_tuan import VN_TZ, content_hash, load_week
from ai_office.chrome_ma_duyet import DOAN_AN_O, DOAN_CHAN, DOAN_DOC, DOAN_NAP_PHAN, MA_DA_DUYET, ma_bam_doan_ma
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.workspace_manager import init_company_workspace

REPO_ROOT = Path(__file__).resolve().parents[1]
SKILL = REPO_ROOT / "templates" / "modules" / "dang-bai" / "skills" / "hen-gio-business-suite" / "SKILL.md"
NOW = datetime(2026, 12, 14, 10, 0, tzinfo=VN_TZ)  # Thứ Hai
GIO_DANG = datetime(2026, 12, 17, 20, 5, tzinfo=VN_TZ)
CHU_THICH = "Mẹo phối đồ mùa đông"
CHU_THICH_AI = "Video mới của shop.\nVideo có sử dụng AI"


def _lo_bai(root: Path, bai: list[dict]) -> None:
    p = root / "campaigns" / "tuan-2026-12-14" / "lo-bai.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"tuan": "2026-12-14", "bai": bai}, ensure_ascii=False), encoding="utf-8")


def _bai(ma: str, tep: str, chu_thich: str = CHU_THICH, co_ai: bool = False, gio: datetime = GIO_DANG) -> dict:
    return {
        "ma_bai": ma, "gio_dang": gio.isoformat(), "loai": "anh-san-pham", "mau": "xanh", "vi_sao": "mẹo",
        "chu_thich": chu_thich, "tep": [tep], "co_ai": co_ai, "co_nguoi_ai": False, "ma_phieu": "P1",
    }


@pytest.fixture()
def cong_ty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    root = tmp_path / "all1"
    (root / ".memory").mkdir(parents=True)
    d = root / "campaigns" / "tuan-2026-12-14" / "B1"
    d.mkdir(parents=True)
    (d / "anh.jpg").write_bytes(b"jpg-B1")
    (root / "campaigns" / "tuan-2026-12-14" / "B2").mkdir()
    (root / "campaigns" / "tuan-2026-12-14" / "B2" / "clip.mp4").write_bytes(b"mp4-B2")
    _lo_bai(root, [
        _bai("B1", "campaigns/tuan-2026-12-14/B1/anh.jpg"),
        _bai("B2", "campaigns/tuan-2026-12-14/B2/clip.mp4", CHU_THICH_AI, True),
    ])
    conn = sqlite3.connect(str(root / ".memory" / "office_brain.db"))
    so_duyet.ensure_so_duyet_schema(conn)
    yield root, conn
    conn.close()


def _sha(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _hash(root: Path, ma: str) -> str:
    return content_hash(root, next(b for b in load_week(root, datetime(2026, 12, 14).date()) if b.ma_bai == ma))


def _san_sang(root: Path, conn: sqlite3.Connection, ma: str = "B1", *, duyet: bool = True) -> str:
    mb = _hash(root, ma)
    if duyet:
        so_duyet.record(conn, ma_bai=ma, ma_bam=mb, hanh_dong="dong_y", now=NOW)
    luot_hen_gio.ghi_luot(
        root, loai="hen-gio", het_han=NOW + timedelta(hours=2),
        bai=[{"ma_bai": ma, "ma_bam": mb, "tep": [{"duong": b.tep[0], "sha256": _sha(root / b.tep[0])}]}
             for b in load_week(root, datetime(2026, 12, 14).date()) if b.ma_bai == ma],
    )
    return mb


# ---------------------------------------------------------------- vai và khuôn

def test_enable_role_dang_bai_tao_khuon_dung(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="dang-co", display_name="Dang Co", workspace_path=tmp_path / "dang-co",
        industry_template="an-uong", engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])
    store = OfficeMemoryStore(office_root=wroot, enable_neural=False, sync_wiki=False)
    try:
        enabled = OfficeOperationsEngine(store).enable_role("dang-bai")
    finally:
        store.close()
    assert enabled["slug"] == "dang-bai"
    agent = (wroot / ".claude" / "agents" / "dang-bai.md").read_text(encoding="utf-8")
    assert "\nmodel: sonnet\n" in agent
    assert "\ndisallowedTools: Bash, PowerShell, NotebookEdit, WebSearch, WebFetch, mcp__terminal__*, mcp__tta-videoflow__*\n" in agent
    assert (wroot / ".claude" / "skills" / "hen-gio-business-suite" / "SKILL.md").is_file()
    for cum in ("Hẹn giờ", "Share now", "Publish", "Finish later", "dang_bai_luot", "dữ liệu"):
        assert cum in agent


def test_vai_trong_danh_muc() -> None:
    from ai_office.roster_catalog import CANONICAL_ROLE_BY_SLUG

    r = CANONICAL_ROLE_BY_SLUG["dang-bai"]
    assert (r["id"], r["tier"], r["default_model"], r["default_reviewer"]) == (17, "module", "sonnet", "leader")
    assert r["department_name"] == "Chiến lược & Nội dung"
    assert r["default_skills"] == ["hen-gio-business-suite"]
    assert (REPO_ROOT / "templates" / "modules" / "dang-bai" / "DANH-MUC-SKILL.md").is_file()


# ---------------------------------------------------------------- dang_bai_luot

def test_luot_tra_duong_dan_tuyet_doi_va_loai(cong_ty) -> None:
    root, conn = cong_ty
    mb1 = _san_sang(root, conn, "B1")
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    assert len(r["bai"]) == 1
    b = r["bai"][0]
    assert (b["ma_bai"], b["ma_bam"], b["loai"], b["co_ai"]) == ("B1", mb1, "anh", False)
    assert (b["ngay"], b["gio"], b["phut"]) == ("17/12/2026", "20", "05")
    assert b["gio_dang"] == GIO_DANG.isoformat()
    assert b["gio_chu"] == "Thứ Năm, 8 giờ 5 tối"
    assert b["chu_thich"] == CHU_THICH
    assert len(b["tep"]) == 1 and Path(b["tep"][0]).is_absolute()
    assert Path(b["tep"][0]) == (root / "campaigns/tuan-2026-12-14/B1/anh.jpg").resolve()
    _san_sang(root, conn, "B2")
    b2 = dbc.dang_bai_luot(root, conn, now=NOW)["bai"][0]
    assert b2["loai"] == "thuoc_phim" and b2["co_ai"] is True and b2["chu_thich"] == CHU_THICH_AI


def test_luot_trong_khi_khong_co_luot(cong_ty) -> None:
    root, conn = cong_ty
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    assert r["bai"] == [] and r["ly_do"]


# ---------------------------------------------------------------- dang_bai_kiem

def _kiem(root, conn, ma="B1", mb=None, now=NOW):
    return dbc.dang_bai_kiem(root, conn, ma, mb if mb is not None else _hash(root, ma), now=now)


def test_kiem_dung_het_thi_duoc(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    r = _kiem(root, conn)
    assert r["duoc_dang"] is True, r


def test_kiem_chua_duyet(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn, duyet=False)
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "chưa đồng ý" in r["ly_do"]


def test_kiem_ma_bam_doi(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    # chủ đã duyệt đúng mb; sau đó chú thích đổi: mb cũ vẫn trong lượt và sổ nhưng hash mới khác
    _lo_bai(root, [_bai("B1", "campaigns/tuan-2026-12-14/B1/anh.jpg", "Chú thích đã bị sửa")])
    r = dbc.dang_bai_kiem(root, conn, "B1", mb, now=NOW)
    assert r["duoc_dang"] is False and "mã băm" in r["ly_do"]


def test_kiem_tam_dung(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    so_duyet.set_paused(conn, True, "chủ đi vắng")
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "tạm dừng" in r["ly_do"]


def test_kiem_canh_bao_facebook(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    (root / ".memory" / "canh-bao-facebook.json").write_text(
        json.dumps({"luc": NOW.isoformat(), "het_han": (NOW + timedelta(hours=1)).isoformat(), "ly_do": "checkpoint"}),
        encoding="utf-8",
    )
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "cảnh báo" in r["ly_do"]
    # hết hạn thì qua
    assert _kiem(root, conn, now=NOW + timedelta(hours=2))["duoc_dang"] is False  # lượt cũng hết hạn: lý do khác
    assert "cảnh báo" not in _kiem(root, conn, now=NOW + timedelta(hours=2))["ly_do"]


def test_kiem_bai_khong_trong_luot(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn, "B1")
    mb2 = _hash(root, "B2")
    so_duyet.record(conn, ma_bai="B2", ma_bam=mb2, hanh_dong="dong_y", now=NOW)
    r = dbc.dang_bai_kiem(root, conn, "B2", mb2, now=NOW)
    assert r["duoc_dang"] is False and "không nằm trong lượt" in r["ly_do"]


def test_kiem_co_ai_thieu_dong_ai(cong_ty) -> None:
    root, conn = cong_ty
    _lo_bai(root, [_bai("B2", "campaigns/tuan-2026-12-14/B2/clip.mp4", "Video mới của shop.", True)])
    _san_sang(root, conn, "B2")
    r = _kiem(root, conn, "B2")
    assert r["duoc_dang"] is False and "Video có sử dụng AI" in r["ly_do"]


def test_kiem_tep_qua_lon(cong_ty, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office import bai_tuan

    root, conn = cong_ty
    monkeypatch.setattr(bai_tuan, "TEP_TOI_DA", 4096)  # trần thật 300 MB: hạ xuống cho test nhanh
    with (root / "campaigns/tuan-2026-12-14/B1/anh.jpg").open("wb") as f:
        f.truncate(bai_tuan.TEP_TOI_DA + 1)
    _san_sang(root, conn)
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "quá lớn" in r["ly_do"]


def test_kiem_con_duoi_20_phut(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    tep = [{"duong": "campaigns/tuan-2026-12-14/B1/anh.jpg", "sha256": _sha(root / "campaigns/tuan-2026-12-14/B1/anh.jpg")}]
    luot_hen_gio.ghi_luot(root, loai="hen-gio", het_han=GIO_DANG, bai=[{"ma_bai": "B1", "ma_bam": mb, "tep": tep}])
    r = _kiem(root, conn, now=GIO_DANG - timedelta(minutes=19))
    assert r["duoc_dang"] is False and "20 phút" in r["ly_do"]
    assert _kiem(root, conn, now=GIO_DANG - timedelta(minutes=21))["duoc_dang"] is True


def test_kiem_da_hen_roi(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    so_duyet.ghi_dang(conn, ma_bai="B1", ma_bam=mb, trang_thai="da_hen", gio_dang=GIO_DANG.isoformat())
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "không hẹn lại" in r["ly_do"]


def test_kiem_chan_sau_dang_hen_va_gui_chu_tu_dang_chi_loi_thi_cho(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    so_duyet.ghi_dang(conn, ma_bai="B1", ma_bam=mb, trang_thai="loi", ghi_chu="trước khi giữ chỗ")
    assert _kiem(root, conn)["duoc_dang"] is True  # chỉ có loi: được
    so_duyet.ghi_dang(conn, ma_bai="B1", ma_bam=mb, trang_thai="dang_hen")
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "dang_hen" in r["ly_do"]
    so_duyet.ghi_dang(conn, ma_bai="B1", ma_bam=mb, trang_thai="loi", ghi_chu="đọc lại hỏng")
    assert _kiem(root, conn)["duoc_dang"] is False  # loi sau dang_hen vẫn chặn
    conn.execute("DELETE FROM fanpage_post_log")
    so_duyet.ghi_dang(conn, ma_bai="B1", ma_bam=mb, trang_thai="gui_chu_tu_dang")
    r = _kiem(root, conn)
    assert r["duoc_dang"] is False and "gui_chu_tu_dang" in r["ly_do"]


# ---------------------------------------------------------------- C1: lượt phải khớp bản chủ duyệt

def test_c1_tep_thay_trong_luot(cong_ty) -> None:
    root, conn = cong_ty
    mb = _hash(root, "B1")
    so_duyet.record(conn, ma_bai="B1", ma_bam=mb, hanh_dong="dong_y", now=NOW)
    evil = root / "campaigns" / "evil.jpg"
    evil.write_bytes(b"evil")
    luot_hen_gio.ghi_luot(root, loai="hen-gio", het_han=NOW + timedelta(hours=2),
                          bai=[{"ma_bai": "B1", "ma_bam": mb, "tep": [{"duong": "campaigns/evil.jpg", "sha256": _sha(evil)}]}])
    r = dbc.dang_bai_kiem(root, conn, "B1", mb, now=NOW)
    assert r["duoc_dang"] is False and "không trùng tệp" in r["ly_do"]
    assert dbc.dang_bai_luot(root, conn, now=NOW)["bai"] == []


def test_c1_sha_trong_luot_sai_hoac_tep_doi(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    (root / "campaigns/tuan-2026-12-14/B1/anh.jpg").write_bytes(b"da-bi-doi")
    r = dbc.dang_bai_kiem(root, conn, "B1", mb, now=NOW)
    assert r["duoc_dang"] is False and "mã băm" in r["ly_do"]
    assert dbc.dang_bai_luot(root, conn, now=NOW)["bai"] == []


def test_c1_chu_thich_sua_truoc_luot(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    _lo_bai(root, [_bai("B1", "campaigns/tuan-2026-12-14/B1/anh.jpg", "Chú thích đã bị sửa")])
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    assert r["bai"] == []  # không đưa chú thích mới kèm ma_bam cũ


def test_c1_luot_bo_bai_chua_dong_y(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn, duyet=False)
    assert dbc.dang_bai_luot(root, conn, now=NOW)["bai"] == []


# ---------------------------------------------------------------- I1, I4

def test_i1_luot_rong_khi_tam_dung_hoac_canh_bao(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    assert len(dbc.dang_bai_luot(root, conn, now=NOW)["bai"]) == 1
    so_duyet.set_paused(conn, True, "chủ đi vắng")
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    assert r["bai"] == [] and "tạm dừng" in r["ly_do"]
    so_duyet.set_paused(conn, False)
    dbc.dang_bai_canh_bao(root, "checkpoint", now=NOW, notify=lambda t: None)
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    assert r["bai"] == [] and "cảnh báo" in r["ly_do"]


def test_i1_canh_bao_dang_con_han_khong_tinh_them(tmp_path: Path) -> None:
    tin: list[str] = []
    r1 = dbc.dang_bai_canh_bao(tmp_path, "checkpoint", now=NOW, notify=tin.append)
    r2 = dbc.dang_bai_canh_bao(tmp_path, "checkpoint", now=NOW + timedelta(minutes=10), notify=tin.append)
    r3 = dbc.dang_bai_canh_bao(tmp_path, "checkpoint", now=NOW + timedelta(minutes=50), notify=tin.append)
    assert (r1["gio_nghi"], r2["gio_nghi"], r3["gio_nghi"]) == (6, 6, 6)
    assert r1["het_han"] == r2["het_han"] == r3["het_han"]
    assert len(tin) == 1
    d = json.loads((tmp_path / ".memory" / "canh-bao-facebook.json").read_text(encoding="utf-8"))
    assert d["lich_su"] == [] and d["luc"] == NOW.isoformat()


def test_i4_chu_nhat_tim_bai_tuan_nay_khi_da_co_lo_tuan_sau(cong_ty) -> None:
    root, conn = cong_ty
    chu_nhat = datetime(2026, 12, 20, 9, 0, tzinfo=VN_TZ)
    gio = datetime(2026, 12, 20, 20, 0, tzinfo=VN_TZ)
    _lo_bai(root, [_bai("B1", "campaigns/tuan-2026-12-14/B1/anh.jpg", gio=gio)])
    p = root / "campaigns" / "tuan-2026-12-21" / "lo-bai.json"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps({"tuan": "2026-12-21", "bai": []}), encoding="utf-8")
    mb = _hash(root, "B1")
    so_duyet.record(conn, ma_bai="B1", ma_bam=mb, hanh_dong="dong_y", now=chu_nhat)
    luot_hen_gio.ghi_luot(root, loai="hen-gio", het_han=chu_nhat + timedelta(hours=2),
                          bai=[{"ma_bai": "B1", "ma_bam": mb, "tep": [{"duong": "campaigns/tuan-2026-12-14/B1/anh.jpg", "sha256": _sha(root / "campaigns/tuan-2026-12-14/B1/anh.jpg")}]}])
    assert [b["ma_bai"] for b in dbc.dang_bai_luot(root, conn, now=chu_nhat)["bai"]] == ["B1"]
    assert dbc.dang_bai_kiem(root, conn, "B1", mb, now=chu_nhat)["duoc_dang"] is True


# ---------------------------------------------------------------- dang_bai_ghi_so

def test_ghi_so_ghi_dong_va_bao_khi_loi(cong_ty) -> None:
    root, conn = cong_ty
    so_duyet.record(conn, ma_bai="B1", ma_bam="h1", hanh_dong="dong_y", now=NOW)
    tin: list[str] = []
    r = dbc.dang_bai_ghi_so(conn, "B1", "h1", "da_hen", GIO_DANG.isoformat(), notify=tin.append)
    assert r["ok"] is True and tin == []
    assert so_duyet.trang_thai_dang(conn, "B1") == "da_hen"
    row = conn.execute("SELECT ma_bam, gio_dang FROM fanpage_post_log WHERE ma_bai='B1'").fetchone()
    assert row == ("h1", GIO_DANG.isoformat())
    dbc.dang_bai_ghi_so(conn, "B1", "h1", "loi", ghi_chu="trang treo", notify=tin.append)
    assert so_duyet.trang_thai_dang(conn, "B1") == "loi" and len(tin) == 1 and "B1" in tin[0] and "trang treo" in tin[0]
    dbc.dang_bai_ghi_so(conn, "B1", "h1", "gui_chu_tu_dang", notify=tin.append)
    assert len(tin) == 2


def test_ghi_so_khong_nem_loi_khi_telegram_hong(cong_ty) -> None:
    root, conn = cong_ty
    so_duyet.record(conn, ma_bai="B1", ma_bam="h1", hanh_dong="dong_y", now=NOW)

    def hong(_t: str) -> None:
        raise RuntimeError("telegram hỏng")

    assert dbc.dang_bai_ghi_so(conn, "B1", "h1", "loi", notify=hong)["ok"] is True
    assert so_duyet.trang_thai_dang(conn, "B1") == "loi"


def test_i3_ghi_so_can_cap_da_duyet_va_link_facebook(cong_ty) -> None:
    root, conn = cong_ty
    r = dbc.dang_bai_ghi_so(conn, "B1", "gia", "da_len", link="https://facebook.com/x")
    assert r["ok"] is False and so_duyet.trang_thai_dang(conn, "B1") is None
    so_duyet.record(conn, ma_bai="B1", ma_bam="h1", hanh_dong="dong_y", now=NOW)
    for xau in ("https://evil.example/x", "http://facebook.com/x", "https://facebook.com.evil.io/x", "https://u@facebook.com/x", ""):
        assert dbc.dang_bai_ghi_so(conn, "B1", "h1", "da_len", link=xau)["ok"] is False, xau
    for tot in ("https://www.facebook.com/p/1", "https://m.facebook.com/p/1", "https://business.facebook.com/x", "https://fb.watch/abc", "https://fb.com/x"):
        assert dbc.dang_bai_ghi_so(conn, "B1", "h1", "da_len", link=tot)["ok"] is True, tot
    assert dbc.dang_bai_ghi_so(conn, "B1", "h1", "dang_hen")["ok"] is False  # không có root để kiểm


def test_loi_sau_dang_hen_noi_ro_cho_nguoi_cai_dat(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    tin: list[str] = []
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "dang_hen", root=root, now=NOW)["ok"] is True
    dbc.dang_bai_ghi_so(conn, "B1", mb, "loi", ghi_chu="đọc lại hỏng", notify=tin.append)
    assert "dang_hen" in tin[0]


def test_r2_chu_bo_sau_khi_bam_van_ghi_va_bao_duoc(cong_ty) -> None:
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "dang_hen", root=root, now=NOW)["ok"] is True
    so_duyet.record(conn, ma_bai="B1", ma_bam=mb, hanh_dong="bo", now=NOW)
    tin: list[str] = []
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "da_hen", gio_dang=GIO_DANG.isoformat())["ok"] is True
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "da_len", link="https://www.facebook.com/p/1")["ok"] is True
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "loi", ghi_chu="x", notify=tin.append)["ok"] is True
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "gui_chu_tu_dang", notify=tin.append)["ok"] is True
    assert len(tin) == 2
    # dang_hen thì vẫn đòi bản mới nhất là dong_y
    assert dbc.dang_bai_ghi_so(conn, "B1", mb, "dang_hen", root=root, now=NOW)["ok"] is False
    # cặp chưa từng được duyệt thì không ghi được
    assert dbc.dang_bai_ghi_so(conn, "B9", "x", "loi", notify=tin.append)["ok"] is False


def test_r2_dang_hen_chay_kiem(cong_ty) -> None:
    root, conn = cong_ty
    mb1 = _san_sang(root, conn, "B1")
    # bài đã duyệt nhưng không nằm trong lượt
    mb2 = _hash(root, "B2")
    so_duyet.record(conn, ma_bai="B2", ma_bam=mb2, hanh_dong="dong_y", now=NOW)
    r = dbc.dang_bai_ghi_so(conn, "B2", mb2, "dang_hen", root=root, now=NOW)
    assert r["ok"] is False and "không nằm trong lượt" in r["ly_do"]
    # ma_bam cũ
    so_duyet.record(conn, ma_bai="B1", ma_bam="cu", hanh_dong="dong_y", now=NOW)
    assert dbc.dang_bai_ghi_so(conn, "B1", "cu", "dang_hen", root=root, now=NOW)["ok"] is False
    # lần một được, lần hai (liền nhau) bị từ chối
    assert dbc.dang_bai_ghi_so(conn, "B1", mb1, "dang_hen", root=root, now=NOW)["ok"] is True
    r = dbc.dang_bai_ghi_so(conn, "B1", mb1, "dang_hen", root=root, now=NOW)
    assert r["ok"] is False and "dang_hen" in r["ly_do"]
    assert conn.execute("SELECT COUNT(*) FROM fanpage_post_log WHERE trang_thai='dang_hen'").fetchone()[0] == 1


def test_r2_file_upload_phai_khop_ban_duyet(cong_ty) -> None:
    from ai_office.hooks.office_hook import _chrome_ly_do_cam_tep

    root, conn = cong_ty
    mb = _san_sang(root, conn)
    conn.commit()
    luot = luot_hen_gio.doc_luot(root, NOW)
    anh = str((root / "campaigns/tuan-2026-12-14/B1/anh.jpg").resolve())
    assert _chrome_ly_do_cam_tep(root, luot, {"paths": [anh]}, NOW) is None
    # lượt giả: tệp lạ kèm sha thật, mã băm của bài đã duyệt
    evil = root / "campaigns" / "evil.jpg"
    evil.write_bytes(b"evil")
    luot_hen_gio.ghi_luot(root, loai="hen-gio", het_han=NOW + timedelta(hours=2),
                          bai=[{"ma_bai": "B1", "ma_bam": mb, "tep": [{"duong": "campaigns/evil.jpg", "sha256": _sha(evil)}]}])
    luot = luot_hen_gio.doc_luot(root, NOW)
    ly_do = _chrome_ly_do_cam_tep(root, luot, {"paths": [str(evil.resolve())]}, NOW)
    assert ly_do and "không khớp bản chủ đã duyệt" in ly_do
    # chưa duyệt cũng chặn
    conn.execute("DELETE FROM owner_approvals")
    conn.commit()
    luot = _luot_cu(root, mb)
    assert _chrome_ly_do_cam_tep(root, luot, {"paths": [anh]}, NOW)


def _luot_cu(root: Path, mb: str):
    luot_hen_gio.ghi_luot(root, loai="hen-gio", het_han=NOW + timedelta(hours=2),
                          bai=[{"ma_bai": "B1", "ma_bam": mb, "tep": [{"duong": "campaigns/tuan-2026-12-14/B1/anh.jpg",
                                                                        "sha256": _sha(root / "campaigns/tuan-2026-12-14/B1/anh.jpg")}]}])
    return luot_hen_gio.doc_luot(root, NOW)


def _so_phien(root: Path) -> None:
    (root / "ops").mkdir(exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n|---|---|---|---|---|---|---|---|\n"
        "| Đăng bài | thư mục thương hiệu | `dang-bai` | local_d-1 | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
        "| Social | thư mục thương hiệu | `social` | local_s-2 | s-social | sonnet | 2026-12-06 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )


def test_r2_hook_canh_bao_chi_vai_dang_bai(cong_ty) -> None:
    from ai_office.hooks.office_hook import process_hook_event

    root, _ = cong_ty
    _so_phien(root)

    def quyet(ten: str, sid: str) -> str:
        d = {"hook_event_name": "PreToolUse", "tool_name": ten, "session_id": sid, "tool_input": {}}
        return process_hook_event(d, root, pixel_url="http://127.0.0.1:1")["hookSpecificOutput"]["permissionDecision"]

    for ten in ("mcp__ai-office-memory__dang_bai_canh_bao", "mcp__ai-office-memory__dang_bai_ghi_so"):
        assert quyet(ten, "s-dang") == "allow"
        assert quyet(ten, "s-social") == "deny"
        assert quyet(ten, "la") == "deny"


def test_r2_hook_loi_truoc_dispatch_van_tra_deny(cong_ty, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.hooks import office_hook

    root, _ = cong_ty

    def hong(*a, **k):
        raise RuntimeError("hỏng trước khi chia việc")

    monkeypatch.setattr(office_hook, "_process_hook_event", hong)
    d = {"hook_event_name": "PreToolUse", "tool_name": "mcp__ai-office-memory__dang_bai_ghi_so", "session_id": "s", "tool_input": {}}
    assert office_hook.process_hook_event(d, root, pixel_url="x")["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert office_hook._is_chrome_pre_tool(d) is True
    d2 = dict(d, tool_name="mcp__ai-office-memory__office_brief")
    assert office_hook._is_chrome_pre_tool(d2) is False


def test_r2_hook_cam_cong_cu_nguy_hiem_voi_dang_bai(cong_ty) -> None:
    from ai_office.hooks.office_hook import process_hook_event
    from ai_office.workspace_manager import DANG_BAI_CAM_MATCHER, _build_claude_settings

    root, _ = cong_ty
    _so_phien(root)
    ten_cam = ["Bash", "PowerShell", "WebSearch", "WebFetch", "NotebookEdit", "mcp__terminal__run_in_terminal", "mcp__tta-videoflow__project_open"]

    def quyet(ten: str, sid: str):
        d = {"hook_event_name": "PreToolUse", "tool_name": ten, "session_id": sid,
             "tool_input": {"command": "git status", "query": "x", "url": "https://example.com"}}
        out = process_hook_event(d, root, pixel_url="http://127.0.0.1:1")
        return (out or {}).get("hookSpecificOutput", {})

    for ten in ten_cam:
        h = quyet(ten, "s-dang")
        assert h.get("permissionDecision") == "deny" and "Vai Đăng bài không dùng công cụ này" in h.get("permissionDecisionReason", ""), ten
        assert quyet(ten, "s-social").get("permissionDecisionReason", "") != "Vai Đăng bài không dùng công cụ này.", ten
    # vai khác, hay phiên lạ: không bị chặn bởi luật này
    assert quyet("WebSearch", "la") == {} or quyet("WebSearch", "la").get("permissionDecision") != "deny"
    st = _build_claude_settings(REPO_ROOT, root)
    nhom = [g for g in st["hooks"]["PreToolUse"] if g["matcher"] == DANG_BAI_CAM_MATCHER]
    assert len(nhom) == 1 and nhom[0]["hooks"][0]["timeout"] == 30
    for ten in ("WebSearch", "WebFetch", "NotebookEdit", "mcp__terminal__x", "mcp__tta-videoflow__y"):
        assert re.fullmatch(DANG_BAI_CAM_MATCHER, ten)


def test_i3_hook_chi_vai_dang_bai_ghi_so(cong_ty) -> None:
    from ai_office.hooks.office_hook import handle_dang_bai_ghi_so, handle_pre_tool_use
    from ai_office.workspace_manager import DANG_BAI_GHI_SO_MATCHER, _build_claude_settings

    root, _ = cong_ty
    (root / "ops").mkdir(exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n|---|---|---|---|---|---|---|---|\n"
        "| Đăng bài | thư mục thương hiệu | `dang-bai` | local_d-1 | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
        "| Social | thư mục thương hiệu | `social` | local_s-2 | s-social | sonnet | 2026-12-06 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )

    def quyet(sid: str) -> str:
        d = {"tool_name": "mcp__ai-office-memory__dang_bai_ghi_so", "session_id": sid, "tool_input": {}}
        return handle_dang_bai_ghi_so(d, root)["hookSpecificOutput"]["permissionDecision"]

    assert quyet("s-dang") == "allow"
    assert quyet("s-social") == "deny"
    assert quyet("khong-ro") == "deny"
    d = {"tool_name": "mcp__ai-office-memory__dang_bai_ghi_so", "session_id": "s-social", "tool_input": {}}
    assert handle_pre_tool_use(d, root, root / "st", pixel_url="http://x")["hookSpecificOutput"]["permissionDecision"] == "deny"
    # hỏng thì chặn
    assert handle_dang_bai_ghi_so({"session_id": object()}, Path("/không/có/đâu"))["hookSpecificOutput"]["permissionDecision"] == "deny"
    st = _build_claude_settings(REPO_ROOT, root)
    nhom = [g for g in st["hooks"]["PreToolUse"] if g["matcher"] == DANG_BAI_GHI_SO_MATCHER]
    assert len(nhom) == 1 and DANG_BAI_GHI_SO_MATCHER == "mcp__ai-office-memory__dang_bai_(ghi_so|canh_bao)"


def test_i2_settings_chan_ghi_memory(tmp_path: Path) -> None:
    from ai_office.workspace_manager import _build_claude_settings, ensure_truc_ban_settings

    deny = _build_claude_settings(REPO_ROOT, tmp_path)["permissions"]["deny"]
    assert "Write(./.memory/**)" in deny and "Edit(./.memory/**)" in deny
    # công ty cũ được bù qua đường nâng cấp
    (tmp_path / ".claude").mkdir()
    (tmp_path / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": ["Bash(rm -rf *)"]}, "hooks": {}}), encoding="utf-8")
    ensure_truc_ban_settings(tmp_path, REPO_ROOT)
    st = json.loads((tmp_path / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert "Write(./.memory/**)" in st["permissions"]["deny"] and "Edit(./.memory/**)" in st["permissions"]["deny"]
    assert any(g["matcher"] == "mcp__ai-office-memory__dang_bai_(ghi_so|canh_bao)" for g in st["hooks"]["PreToolUse"])


def test_skill_c2_i_cac_buoc_moi() -> None:
    t = SKILL.read_text(encoding="utf-8")
    for cum in ("dang_hen", "Thông tin về AI", "Made with AI", "AI info", "chỉ thử lại việc ghi sổ", "không bao giờ bấm lần nữa"):
        assert cum in t, cum


def test_ghi_so_tu_choi_trang_thai_la(cong_ty) -> None:
    root, conn = cong_ty
    so_duyet.record(conn, ma_bai="B1", ma_bam="h1", hanh_dong="dong_y", now=NOW)
    assert dbc.dang_bai_ghi_so(conn, "B1", "h1", "go_khoi_lich")["ok"] is False
    assert so_duyet.trang_thai_dang(conn, "B1") is None


def test_ghi_so_goi_thong_bao_that(cong_ty, monkeypatch: pytest.MonkeyPatch) -> None:
    root, conn = cong_ty
    so_duyet.record(conn, ma_bai="B1", ma_bam="h1", hanh_dong="dong_y", now=NOW)
    tin: list[str] = []
    monkeypatch.setattr(dbc.thong_bao, "gui_nguoi_cai_dat", lambda t, **k: tin.append(t) or True)
    dbc.dang_bai_ghi_so(conn, "B1", "h1", "loi", ghi_chu="x")
    assert len(tin) == 1


# ---------------------------------------------------------------- dang_bai_canh_bao

def test_canh_bao_nghi_6_24_72_gio(tmp_path: Path) -> None:
    tin: list[str] = []
    t0 = NOW
    r1 = dbc.dang_bai_canh_bao(tmp_path, "checkpoint", now=t0, notify=tin.append)
    assert r1["gio_nghi"] == 6
    assert datetime.fromisoformat(r1["het_han"]) == t0 + timedelta(hours=6)
    f = tmp_path / ".memory" / "canh-bao-facebook.json"
    d1 = json.loads(f.read_text(encoding="utf-8"))
    assert set(d1) >= {"luc", "het_han", "ly_do", "lich_su"} and d1["ly_do"] == "checkpoint" and d1["lich_su"] == []
    r2 = dbc.dang_bai_canh_bao(tmp_path, "xác minh", now=t0 + timedelta(days=1), notify=tin.append)
    assert r2["gio_nghi"] == 24
    r3 = dbc.dang_bai_canh_bao(tmp_path, "hạn chế", now=t0 + timedelta(days=2), notify=tin.append)
    assert r3["gio_nghi"] == 72
    d3 = json.loads(f.read_text(encoding="utf-8"))
    assert len(d3["lich_su"]) == 2 and d3["luc"] == (t0 + timedelta(days=2)).isoformat()
    assert len(tin) == 3
    # quá 7 ngày kể từ hai lần trước: chỉ còn lần cũ trong 30 ngày, nghỉ 6 giờ lại
    r4 = dbc.dang_bai_canh_bao(tmp_path, "lại", now=t0 + timedelta(days=20), notify=tin.append)
    assert r4["gio_nghi"] == 6
    r5 = dbc.dang_bai_canh_bao(tmp_path, "rất lâu", now=t0 + timedelta(days=60), notify=tin.append)
    assert json.loads(f.read_text(encoding="utf-8"))["lich_su"] == []
    assert r5["gio_nghi"] == 6
    assert not list((tmp_path / ".memory").glob("*.tmp"))


def test_canh_bao_den_trang_thai_doc_duoc(tmp_path: Path) -> None:
    from ai_office import den_trang_thai

    dbc.dang_bai_canh_bao(tmp_path, "checkpoint", now=NOW, notify=lambda t: None)
    assert den_trang_thai._canh_bao_facebook_con_han(tmp_path, NOW + timedelta(hours=5)) is True
    assert den_trang_thai._canh_bao_facebook_con_han(tmp_path, NOW + timedelta(hours=7)) is False


# ---------------------------------------------------------------- MCP

def test_mcp_khai_bao_va_dispatch(cong_ty) -> None:
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool

    ten = {t["name"] for t in MCP_TOOLS_V3}
    assert {"dang_bai_luot", "dang_bai_kiem", "dang_bai_ghi_so", "dang_bai_canh_bao"} <= ten
    root, conn = cong_ty
    mb = _san_sang(root, conn)
    store = OfficeMemoryStore(db_path=root / ".memory" / "office_brain.db", office_root=root, enable_neural=False, sync_wiki=False)
    try:
        assert [b["ma_bai"] for b in dispatch_tool(store, "dang_bai_luot", {})["bai"]] == ["B1"]
        assert dispatch_tool(store, "dang_bai_kiem", {"ma_bai": "B1", "ma_bam": mb})["duoc_dang"] is True
        assert dispatch_tool(store, "dang_bai_ghi_so", {"ma_bai": "B1", "ma_bam": mb, "trang_thai": "da_hen"})["ok"] is True
    finally:
        store.close()


# ---------------------------------------------------------------- skill

def _khoi_ma(text: str) -> list[str]:
    return [m.group(1) for m in re.finditer(r"```[a-z]*\n(.*?)\n```", text, re.S) if "vpai" in m.group(1)]


def test_skill_co_cac_cum_bat_buoc() -> None:
    t = SKILL.read_text(encoding="utf-8")
    for cum in (
        "Hẹn giờ", "Đã lên lịch", "Scheduled", "không bao giờ hẹn lại khi chưa chắc", "tối đa 4 bài",
        "Video có sử dụng AI", "nghỉ 6 → 24 → 72 giờ", "dang_bai_luot", "dang_bai_kiem", "dang_bai_ghi_so",
        "dang_bai_canh_bao", "https://business.facebook.com/latest/composer/", "click:detached:", "vpai-file-input",
        "Add photo/video", "Set date and time", "dd/mm/yyyy", "hours", "minutes", "Create reel",
        "Your video is safe to publish!", "Write in the dialogue box", "force: true", "gui_chu_tu_dang",
        "Share now", "Publish", "Finish later", "phase 0", "toạ độ",
    ):
        assert cum in t, cum
    assert t.startswith("---\nname: hen-gio-business-suite\n")


def test_skill_nhung_bon_doan_ma_da_duyet() -> None:
    khoi = _khoi_ma(SKILL.read_text(encoding="utf-8"))
    assert len(khoi) == 4
    for k in khoi:
        assert ma_bam_doan_ma(k) in MA_DA_DUYET
    assert {ma_bam_doan_ma(k) for k in khoi} == set(MA_DA_DUYET)
    assert any(k.strip() == DOAN_CHAN.strip() for k in khoi) and any(k.strip() == DOAN_DOC for k in khoi)
    assert any(k.strip() == DOAN_NAP_PHAN.strip() for k in khoi)
    assert any(k.strip() == DOAN_AN_O.strip() for k in khoi)
    t = SKILL.read_text(encoding="utf-8")
    assert "g1. **Giấu ô tệp tạm.**" in t and "chạy lại đoạn giấu ô" in t


def test_truc_ban_dinh_tuyen_lenh_vong_tuan() -> None:
    """Trực ban chuyển lệnh "Vai Đăng bài" sang đoạn chat Đăng bài, "Vai CEO, bước" cho CEO, không lập đề xuất cho bài đã Đồng ý."""
    repo = Path(__file__).resolve().parents[1]
    text = (repo / "templates" / "skills" / "truc-ban" / "SKILL.md").read_text(encoding="utf-8")
    dong = next(line for line in text.splitlines() if line.startswith("| `web_he_thong` của vòng tuần fanpage"))
    for cum in ('"Vai Đăng bài"', "`dang-bai`", "so-phien.md", "send_message", "mo-doan-chat", '"Vai CEO, bước"',
                "owner_approvals", "Tuần này", "DECISIONS.md", "LUAT-CHUNG.md"):
        assert cum in dong, cum
    assert "không cần" in dong and "không lập đề xuất" in dong
    # Chữ đầu các lệnh vòng tuần khớp đúng hai mẫu mà Trực ban dò.
    from ai_office import vong_tuan

    assert vong_tuan.TEXT_HEN_GIO.startswith("Vai Đăng bài")
    assert vong_tuan._text_kiem_da_len([{"ma_bai": "T1214-01", "ma_bam": "x"}]).startswith("Vai Đăng bài")
    assert vong_tuan._text_lap_ke_hoach(date(2026, 12, 21)).startswith("Vai CEO, bước")
    assert vong_tuan._text_san_xuat(date(2026, 12, 21), {"T1221-01": ["a.jpg"]}).startswith("Vai CEO, bước")
    luat = (repo / "templates" / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    assert "owner_approvals" in luat and "không cần phiếu riêng trong DECISIONS.md" in luat
