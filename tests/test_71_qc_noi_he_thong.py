"""Task 12: nối phòng quảng cáo vào máy chủ, MCP, CLI, lịch Windows và kênh Telegram của máy quảng cáo."""

from __future__ import annotations

import io
import json
import sqlite3
import subprocess
import sys
from datetime import timedelta
from pathlib import Path

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)
from test_67_qc_so_lieu_cau_chi import NOW, _adset, _ad, _chi, _dt, _hai_nhom, _nt, db  # noqa: F401  (fixture db)
from test_68_qc_may_va_lenh import _noi_ket_noi, _tao_cong_ty, nha  # noqa: F401  (fixture nha)

from ai_office import thong_bao
from ai_office.quang_cao import may, so_lieu, thuc_hien

REPO = Path(__file__).resolve().parents[1]
SCRIPT = REPO / "deploy" / "windows-vps" / "register-tasks.ps1"


# ---- MCP, CLI, máy chủ -------------------------------------------------------

def test_mcp_tools_list_has_qc_de_nghi(tmp_path, monkeypatch):
    from ai_office import mcp_server
    from ai_office.memory_store import OfficeMemoryStore

    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "b.db", office_root=tmp_path, enable_neural=False)
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "tools/list"}) + "\n"
    out = io.StringIO()
    monkeypatch.setattr(sys, "stdin", io.StringIO(req))
    monkeypatch.setattr(sys, "stdout", out)
    mcp_server.run_stdio_server(store, enable_background_poller=False)
    ten = {t["name"] for t in json.loads(out.getvalue().splitlines()[0])["result"]["tools"]}
    assert "qc_de_nghi" in ten and "office_brief" in ten


def test_mcp_dispatch_routes_qc_tool(tmp_path):
    from ai_office import mcp_server
    from ai_office.memory_store import OfficeMemoryStore

    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "b.db", office_root=tmp_path, enable_neural=False)
    kq = mcp_server.dispatch_tool(store, "qc_tai_khoan", {"vai": "facebook-ads"})
    assert isinstance(kq, (dict, list))


def test_cli_quang_cao_trang_thai_chay_duoc(nha, tmp_path, capsys):
    from ai_office.cli import main

    path = _tao_cong_ty(nha, tmp_path, "x")
    _noi_ket_noi(path, "x")
    assert main(["quang-cao", "trang-thai", "--cong-ty", "x"]) == 0
    assert capsys.readouterr().out.strip()
    assert main(["quang-cao", "trang-thai", "--cong-ty", "khong-co"]) == 2


def test_create_app_has_qc_routes(tmp_path):
    from ai_office.webapp.server import create_app

    app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    # FastAPI mới gói router con trong _IncludedRouter: đọc đường từ lược đồ OpenAPI.
    duong = set(app.openapi()["paths"])
    assert "/api/v5/qc/cho-duyet" in duong and "/api/v5/qc/de-nghi/{ma}" in duong


# ---- lịch Windows ------------------------------------------------------------

def _chay_ps1(*args):
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(SCRIPT), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell")
def test_register_tasks_dry_run_has_ads_without_five_minute_limit():
    p = _chay_ps1("-DryRun")
    assert p.returncode == 0, p.stdout + p.stderr
    dong = next((d for d in p.stdout.splitlines() if "AI-Office-Ads" in d), None)
    assert dong is not None, p.stdout
    assert "ai_office.quang_cao chay" in dong and "pythonw" in dong.lower()
    assert "ExecutionTimeLimit = 0" in p.stdout and "IgnoreNew" in p.stdout
    ma = SCRIPT.read_text(encoding="utf-8-sig")
    # Settings riêng, không dùng giới hạn 5 phút của watchSettings.
    assert "$adsSettings" in ma and "[TimeSpan]::Zero" in ma
    assert "SettingsKind" in ma


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell")
def test_register_tasks_chi_desktop_khong_doi():
    p = _chay_ps1("-ChiDesktop", "-DryRun")
    assert p.returncode == 0, p.stdout + p.stderr
    assert "AI-Office-Desktop" in p.stdout and "AI-Office-Ads" not in p.stdout


# ---- chuyển tin của máy ------------------------------------------------------

def _xep_tin(path: Path, *noi_dung: str) -> None:
    c = sqlite3.connect(path)
    for n in noi_dung:
        thuc_hien.bao_nguoi_cai_dat(c, 1, n, NOW)
    c.close()


def _con_khoa(path: Path, khoa: str):
    c = sqlite3.connect(path)
    try:
        return c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (khoa,)).fetchone()
    finally:
        c.close()


def test_relay_sends_once_dedupes_and_clears(nha, tmp_path):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    _xep_tin(path, "Kết nối 1 hết hạn", "Kết nối 1 hết hạn", "Lỗi khác")
    da_gui: list[str] = []
    may.mot_vong(NOW, thu_so=False, gui_nguoi_cai_dat=lambda t: da_gui.append(t) or True, gui_chu=lambda t: True)
    assert da_gui == ["[a] Kết nối 1 hết hạn", "[a] Lỗi khác"]
    assert _con_khoa(path, "bao_nguoi_cai_dat") is None
    may.mot_vong(NOW + timedelta(seconds=5), thu_so=False, gui_nguoi_cai_dat=lambda t: da_gui.append(t) or True)
    assert len(da_gui) == 2


def test_relay_prefixes_company_name_and_dedupes_per_company(nha, tmp_path):
    pa = _tao_cong_ty(nha, tmp_path, "a")
    pb = _tao_cong_ty(nha, tmp_path, "b")
    f = nha / "workspaces.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["companies"]["a"]["display_name"] = "Công ty ABC"  # b không có tên: dùng slug
    f.write_text(json.dumps(d), encoding="utf-8")
    for p in (pa, pb):
        _noi_ket_noi(p, "x")
        _xep_tin(p, "Kết nối hết hạn", "Kết nối hết hạn")
    da_gui: list[str] = []
    may.mot_vong(NOW, thu_so=False, gui_nguoi_cai_dat=lambda t: da_gui.append(t) or True)
    assert sorted(da_gui) == ["[Công ty ABC] Kết nối hết hạn", "[b] Kết nối hết hạn"]


def test_relay_sender_false_or_error_keeps_nothing(nha, tmp_path):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    _xep_tin(path, "Tin một")
    n: list[str] = []
    may.mot_vong(NOW, thu_so=False, gui_nguoi_cai_dat=lambda t: n.append(t) or False)
    assert len(n) == 1 and _con_khoa(path, "bao_nguoi_cai_dat") is None
    _xep_tin(path, "Tin hai")

    def hong(t):
        raise RuntimeError("tele hỏng: bí mật")

    kq = may.mot_vong(NOW + timedelta(seconds=5), thu_so=False, gui_nguoi_cai_dat=hong)
    assert _con_khoa(path, "bao_nguoi_cai_dat") is None
    assert kq["cong_ty"]["a"]["loi"] == []  # kênh hỏng không thành lỗi của vòng


def test_fuse_owner_message_has_no_banned_word_and_is_relayed(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 300000)
    _chi(db, "A2", 250000)
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    hang = db.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'bao_chu'").fetchone()
    ds = json.loads(hang[0])
    assert len(ds) == 1
    text = ds[0]["noi_dung"]
    assert thong_bao.loi_ky_thuat(text) == []
    assert "500.000đ" in text and "550.000đ" in text
    gui: list[str] = []
    may._chuyen_tin(db, lambda t: True, lambda t: gui.append(t) or True, set())
    assert gui == [text]
    assert db.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = 'bao_chu'").fetchone() is None


def _tin_chu(db) -> list[str]:
    hang = db.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'bao_chu'").fetchone()
    return [d["noi_dung"] for d in json.loads(hang[0])] if hang else []


def _lam_sach(db) -> None:
    db.execute("DELETE FROM qc_trang_thai WHERE khoa = 'bao_chu'")
    db.commit()


def test_owner_text_stage1_nothing_to_pause_claims_no_pause(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _dt(db, "N1", "nhom", None, 1, ten="Nhóm 1", ngan_sach=300000)  # không ai vừa tăng hay bật
    _dt(db, "A1", "quang_cao", "N1", 0)
    _adset(meta_gia, "N1", "Nhóm 1")
    _ad(meta_gia, "A1", "N1")
    _chi(db, "A1", 600000)
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    (text,) = _tin_chu(db)
    assert thong_bao.loi_ky_thuat(text) == []
    assert "chạm trần" in text and "đang theo dõi" in text
    assert "đã tắt" not in text and "thận trọng" not in text


def test_owner_text_stage1_failed_pause_says_not_paused(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 300000)
    _chi(db, "A2", 250000)
    meta_gia.loi_tiep = "17"  # lỗi tạm thời: lần tắt đầu hỏng
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    (text,) = _tin_chu(db)
    assert thong_bao.loi_ky_thuat(text) == []
    assert "chưa tắt được" in text and "báo người cài đặt" in text
    assert "đã tắt" not in text and "đang theo dõi" not in text
    # Lời đó đúng thật: người cài đặt có tin.
    assert db.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = 'bao_nguoi_cai_dat'").fetchone() is not None


def test_owner_text_stage2_counts_confirmed_pauses_only(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 300000)
    _chi(db, "A2", 250000)
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)  # bậc 1: tắt N1
    _lam_sach(db)
    _chi(db, "A2", 320000)  # 620.000 >= 1,2 × trần
    so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=10))
    (text,) = _tin_chu(db)
    assert thong_bao.loi_ky_thuat(text) == []
    assert "vượt quá mức trần" in text and "tắt mọi quảng cáo em quản lý" in text
    assert "Em đã tắt 1 mục." in text
    assert "thận trọng" not in text  # bậc 2 không hạ cấp ai


def test_owner_relay_banned_word_is_caught(nha, tmp_path, monkeypatch, caplog):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    thuc_hien.bao_chu(c, "Em báo anh/chị: token hỏng", NOW)
    c.close()
    monkeypatch.setattr(thong_bao, "load_config", lambda home=None: {"token": "x", "owner_chat_id": 1})
    kq = may.mot_vong(NOW, thu_so=False, gui_nguoi_cai_dat=lambda t: True)  # gui_chu mặc định ném ValueError
    assert kq["cong_ty"]["a"]["loi"] == []
    assert _con_khoa(path, "bao_chu") is None
    assert "token hỏng" not in caplog.text
