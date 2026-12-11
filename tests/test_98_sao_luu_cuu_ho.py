"""Sao lưu GitHub để cứu hộ: đủ tệp để dựng lại công ty, và người cài đặt được báo khi sao lưu hỏng."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import json
from pathlib import Path
import sqlite3

import pytest

from ai_office import thong_bao, vong_tuan
from ai_office.github_backup import _collect_safe_tree_workspace_files, ensure_github_sync_schema
from ai_office.workspace_manager import write_company_secrets

VN = timezone(timedelta(hours=7))
NOW = datetime(2026, 12, 11, 9, 0, tzinfo=VN)


def _cong_ty(tmp_path: Path) -> Path:
    root = tmp_path / "ct"
    root.mkdir()
    (root / "company.json").write_text(
        json.dumps({"slug": "thu-sao-luu", "display_name": "Thử Sao Lưu"}), encoding="utf-8"
    )
    return root


def _gan_kho(slug: str = "thu-sao-luu") -> None:
    write_company_secrets(
        slug, {"AI_OFFICE_GITHUB_REPO": "khach/bo-nho-ai", "AI_OFFICE_GITHUB_TOKEN": "github_pat_thu"}
    )


def _ghi_trang_thai(conn: sqlite3.Connection, status: str, synced_at: str | None, error: str | None = None) -> None:
    ensure_github_sync_schema(conn)
    conn.execute(
        "INSERT OR REPLACE INTO github_sync_state (company_slug, repo_slug, branch, last_status, last_synced_at, last_error)"
        " VALUES ('thu-sao-luu', 'khach/bo-nho-ai', 'main', ?, ?, ?)",
        (status, synced_at, error),
    )
    conn.commit()


def test_ban_day_co_du_thu_muc_de_dung_lai_cong_ty(tmp_path: Path) -> None:
    root = _cong_ty(tmp_path)
    for rel, text in {
        "tasks/261211-03.md": "# Phiếu 261211-03",
        "quyet-dinh/2026-12-10.md": "Chủ duyệt",
        "de-xuat/de-xuat-1.md": "Đề xuất",
        "ban-giao/ca-sang.md": "Bàn giao",
        "dang-bai/lich.json": "{}",
        "forms/mau.md": "Mẫu",
        "cau-hinh/kenh.json": "{}",
        "dau-vao/ghi-chu.txt": "Đầu vào",
        "campaigns/2026-12-tet/BRIEF.md": "Brief",
        "thanh-pham/261211-03/ban-gop.md": "Bản gộp",
        "HUONG-DAN-NGUOI-VAN-HANH.md": "Hướng dẫn",
    }.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(text, encoding="utf-8")
    (root / "thanh-pham" / "261211-03" / "nd03-v1.mp4").write_bytes(b"\x00" * 64)

    files = _collect_safe_tree_workspace_files(root)

    for rel in (
        "tasks/261211-03.md",
        "quyet-dinh/2026-12-10.md",
        "de-xuat/de-xuat-1.md",
        "ban-giao/ca-sang.md",
        "dang-bai/lich.json",
        "forms/mau.md",
        "cau-hinh/kenh.json",
        "dau-vao/ghi-chu.txt",
        "campaigns/2026-12-tet/BRIEF.md",
        "thanh-pham/261211-03/ban-gop.md",
        "HUONG-DAN-NGUOI-VAN-HANH.md",
    ):
        assert rel in files, rel
    assert "thanh-pham/261211-03/nd03-v1.mp4" not in files  # video không lên git


def test_khong_bao_khi_chua_gan_kho(tmp_path: Path) -> None:
    root = _cong_ty(tmp_path)
    conn = sqlite3.connect(":memory:")
    _ghi_trang_thai(conn, "failed", None, "Bad credentials")
    assert vong_tuan.tin_sao_luu_hong(root, conn, NOW) is None


def test_khong_bao_khi_chua_day_lan_nao(tmp_path: Path) -> None:
    root = _cong_ty(tmp_path)
    _gan_kho()
    assert vong_tuan.tin_sao_luu_hong(root, sqlite3.connect(":memory:"), NOW) is None


@pytest.mark.parametrize("status", ["failed", "partial_warning"])
def test_bao_khi_day_loi(tmp_path: Path, status: str) -> None:
    root = _cong_ty(tmp_path)
    _gan_kho()
    conn = sqlite3.connect(":memory:")
    _ghi_trang_thai(conn, status, "2026-12-10T20:00:04+00:00", "Bad credentials")
    text = vong_tuan.tin_sao_luu_hong(root, conn, NOW)
    assert text is not None
    assert "Thử Sao Lưu" in text and "Bad credentials" in text and "2026-12-10 20:00" in text


def test_bao_khi_qua_36_gio_khong_co_ban_moi(tmp_path: Path) -> None:
    root = _cong_ty(tmp_path)
    _gan_kho()
    conn = sqlite3.connect(":memory:")
    cu = (NOW - timedelta(hours=37)).astimezone(timezone.utc).isoformat()
    _ghi_trang_thai(conn, "synced", cu)
    assert "36 giờ" in (vong_tuan.tin_sao_luu_hong(root, conn, NOW) or "")
    moi = (NOW - timedelta(hours=6)).astimezone(timezone.utc).isoformat()
    _ghi_trang_thai(conn, "synced", moi)
    assert vong_tuan.tin_sao_luu_hong(root, conn, NOW) is None


def test_nguoi_gac_bao_mot_lan_moi_ngay(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _cong_ty(tmp_path)
    _gan_kho()
    conn = sqlite3.connect(":memory:")
    _ghi_trang_thai(conn, "failed", None, "Bad credentials")
    gui: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (gui.append(text) or True))
    st = vong_tuan._doc(root)
    viec: list[str] = []
    vong_tuan._gac_sao_luu(root, conn, NOW, st, viec)
    vong_tuan._gac_sao_luu(root, conn, NOW + timedelta(minutes=30), st, viec)
    assert len(gui) == 1 and viec == ["báo người cài đặt sao lưu GitHub hỏng"]
    vong_tuan._gac_sao_luu(root, conn, NOW + timedelta(days=1), st, viec)
    assert len(gui) == 2


def test_nguoi_gac_thu_lai_khi_tin_chua_di(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    root = _cong_ty(tmp_path)
    _gan_kho()
    conn = sqlite3.connect(":memory:")
    _ghi_trang_thai(conn, "failed", None, "Bad credentials")
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: False)
    st = vong_tuan._doc(root)
    viec: list[str] = []
    vong_tuan._gac_sao_luu(root, conn, NOW, st, viec)
    assert viec == [] and not st.get("bao_sao_luu")
