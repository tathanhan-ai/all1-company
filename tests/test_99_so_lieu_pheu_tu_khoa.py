"""Social tự thu số liệu và bình luận Fanpage, Leader rút phễu và từ khoá (11/12/2026): bước so-lieu-kenh, pheu-tu-khoa."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import sqlite3

import pytest

from ai_office import vong_tuan
from ai_office.bai_tuan import VN_TZ
from ai_office.hang_viec import cau_danh_thuc
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import LY_DO_DANH_THUC, cau_ly_do

REPO_ROOT = Path(__file__).resolve().parents[1]
THU_TU = datetime(2026, 12, 9, 10, 0, tzinfo=VN_TZ)  # thứ Tư
THU_NAM = datetime(2026, 12, 10, 9, 0, tzinfo=VN_TZ)


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    for vai in ("social", "leader"):
        eng.enable_role(vai)
    store.close()
    return tmp_path


def _loi(root: Path, vai: str) -> list[tuple[str, str]]:
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        return [(str(r[0]), str(r[1])) for r in conn.execute("SELECT ly_do, noi_dung FROM danh_thuc WHERE vai = ?", (vai,))]
    finally:
        conn.close()


def test_ly_do_lich_tu_chay_mang_nguyen_loi() -> None:
    assert "lich_tu_chay" in LY_DO_DANH_THUC
    assert cau_ly_do("lich_tu_chay", None, "Vai Social, bước so-lieu-kenh") == "Vai Social, bước so-lieu-kenh"
    loi = cau_danh_thuc([{"id": 7, "ly_do": "lich_tu_chay", "noi_dung": "Vai Social, bước so-lieu-kenh"}], session_id="S1")
    assert "Lịch tự chạy" in loi and "không phải lời chủ" in loi and "phieu_cua_toi(" not in loi


def test_ngay_thuong_chi_xep_buoi_toi_va_khong_mo_chrome(root: Path) -> None:
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_TU)
    assert kq["da_gui"] is False and _loi(root, "social") == []
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=21, minute=30))
    assert kq["da_gui"] is True
    (ly_do, nd), = _loi(root, "social")
    assert ly_do == "lich_tu_chay"
    assert "thu-so-lieu-fanpage" in nd and "không mở Chrome" in nd and "dau-vao/2026-12-09-so-lieu-fanpage.md" in nd
    assert vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=22))["da_gui"] is False  # mỗi ngày một lần


def test_thu_nam_ban_day_du_co_binh_luan_va_bao_cao(root: Path) -> None:
    assert vong_tuan.chay(root, "so-lieu-kenh", THU_NAM)["da_gui"] is True
    (_, nd), = _loi(root, "social")
    for chu in ("Claude in Chrome", "binh-luan-fanpage.md", "bao-cao-kenh", "phan-loai-binh-luan", "15:00"):
        assert chu in nd


def test_leader_rut_pheu_chieu_thu_nam(root: Path) -> None:
    assert vong_tuan.chay(root, "pheu-tu-khoa", THU_NAM.replace(hour=15))["da_gui"] is True
    (ly_do, nd), = _loi(root, "leader")
    assert ly_do == "lich_tu_chay" and "pheu-va-tu-khoa" in nd and "campaigns/pheu-tu-khoa/2026-12-10.md" in nd


def test_vai_tat_thi_khong_xep(root: Path) -> None:
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    conn.execute("UPDATE office_roster SET active = 0 WHERE slug = 'social'")  # vai lõi không tắt bằng disable_role
    conn.commit()
    conn.close()
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_NAM)
    assert kq["da_gui"] is False and "social" in kq["ly_do"]


def test_ke_hoach_tuan_dua_tren_ban_pheu_tu_khoa() -> None:
    text = vong_tuan._text_lap_ke_hoach(date(2026, 12, 14))
    assert "campaigns/pheu-tu-khoa/" in text and "chưa có bản phễu và từ khoá" in text


def test_lich_cai_san_co_hai_tac_vu_moi() -> None:
    text = (REPO_ROOT / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8")
    assert "-Name 'SoLieuKenh' -Buoc 'so-lieu-kenh'" in text and "-At @('09:00', '21:30')" in text
    assert "-Name 'PheuTuKhoa' -Buoc 'pheu-tu-khoa'" in text and "-DaysOfWeek @('Thursday')" in text


def test_skill_co_trong_bo_cai_va_vai() -> None:
    for skill, vai in (("thu-so-lieu-fanpage", "social"), ("pheu-va-tu-khoa", "leader")):
        assert (REPO_ROOT / "templates" / "skills" / skill / "SKILL.md").is_file()
        assert f"  - {skill}\n" in (REPO_ROOT / "templates" / "agents" / f"{vai}.md").read_text(encoding="utf-8")


def test_cap_nhat_tu_them_tac_vu_vong_tuan_con_thieu() -> None:
    vps = REPO_ROOT / "deploy" / "windows-vps"
    reg = (vps / "register-tasks.ps1").read_text(encoding="utf-8")
    assert "[switch]$ChiThieu" in reg
    assert "$taskSpecs = @($vongTuanSpecs | Where-Object { $null -eq (Get-ScheduledTask -TaskName $_.Name" in reg
    cap = (vps / "cap-nhat.ps1").read_text(encoding="utf-8")
    assert "-File $regMoi -ChiThieu" in cap
    assert "if (-not $BoQuaDichVu -and -not $DryRun)" in cap


def test_huong_dan_cai_co_buoc_noi_all1_chat_va_lich_moi() -> None:
    doc = (REPO_ROOT / "docs" / "28-cai-dat-tai-cho-va-thu-tay.md").read_text(encoding="utf-8")
    assert "https://chat.all1.vn/api/v1/brain/mcp" in doc and "AI-Office-SoLieuKenh" in doc and "-ChiThieu" in doc
