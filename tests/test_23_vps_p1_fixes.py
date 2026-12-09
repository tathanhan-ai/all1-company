"""Regression tests for the P1 Windows VPS / Claude Desktop issues (VPS-04..VPS-06).

See docs/20-so-loi-thuc-chien-vps-claude-desktop-2026-12-05.md.
"""
from __future__ import annotations

import io
import json
import shutil
import zipfile
from pathlib import Path

from ai_office.bots_tables import sync_bots_tables
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.plugin_bundle import (
    PLUGIN_ZIP_NAME,
    audit_plugin_zip_bytes,
    build_plugin_zip_bytes,
    write_plugin_zip,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
VPS_DIR = REPO_ROOT / "deploy" / "windows-vps"


# --- VPS-04 -----------------------------------------------------------------


def test_plugin_zip_is_flat_root_and_deterministic(tmp_path: Path) -> None:
    data = build_plugin_zip_bytes(REPO_ROOT)
    assert data == build_plugin_zip_bytes(REPO_ROOT)
    assert audit_plugin_zip_bytes(data) == []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        names = zf.namelist()
        manifest = json.loads(zf.read(".claude-plugin/plugin.json").decode("utf-8"))
    assert ".claude-plugin/plugin.json" in names
    assert "templates/LUAT-CHUNG.md" in names
    assert any(n.startswith("templates/lifecycle-skills/") for n in names)
    assert any(n.startswith("templates/skills/autovideo/") for n in names)
    assert not any("\\" in n or n.startswith("VanPhongAI-") for n in names)
    for skill_dir in manifest["skills"]:
        prefix = skill_dir.removeprefix("./").rstrip("/") + "/"
        assert any(n.startswith(prefix) for n in names), f"manifest skills path {skill_dir} missing from zip"

    out = write_plugin_zip(REPO_ROOT, tmp_path / PLUGIN_ZIP_NAME)
    assert out["ok"] and (tmp_path / PLUGIN_ZIP_NAME).read_bytes() == data


def test_plugin_zip_audit_rejects_wrapped_or_backslash_archives() -> None:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("VanPhongAI-v5.0.0/.claude-plugin/plugin.json", "{}")
        # Windows PowerShell 5.1 Compress-Archive writes "\" separators; ZipInfo() would normalise them.
        info = zipfile.ZipInfo("placeholder")
        info.filename = "templates\\LUAT-CHUNG.md"
        zf.writestr(info, "x")
    errors = audit_plugin_zip_bytes(buf.getvalue())
    assert any(e.startswith("missing_root_entry") for e in errors)
    assert any(e.startswith("non_posix_separator") for e in errors)


def test_release_and_installer_ship_plugin_zip() -> None:
    pkg = (REPO_ROOT / "scripts" / "package_release.py").read_text(encoding="utf-8")
    assert '"vanphong-ai-plugin.zip",' in pkg and "--plugin-zip" in pkg
    ps1 = (VPS_DIR / "cai-dat.ps1").read_text(encoding="utf-8-sig")
    assert "function New-VanPhongPluginZip" in ps1
    assert "'ai_office.plugin_bundle'" in ps1
    assert "Tải lên Plugin" in ps1


# --- VPS-05 -----------------------------------------------------------------


def _row(text: str, needle: str, heading: str) -> str:
    section = text.split(f"## {heading}", 1)[1].split("\n## ", 1)[0]
    return next(ln for ln in section.splitlines() if ln.startswith("|") and needle in ln)


def test_enabling_module_roles_syncs_every_bots_table(tmp_path: Path) -> None:
    (tmp_path / "ops").mkdir()
    shutil.copyfile(REPO_ROOT / "templates" / "ops" / "bots.md", tmp_path / "ops" / "bots.md")
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        bots = tmp_path / "ops" / "bots.md"

        # Head of "Quảng cáo và Số liệu" still off: facebook-ads parks in leader's department.
        ops.enable_role("facebook-ads")
        text = bots.read_text(encoding="utf-8")
        assert "| BẬT |" in _row(text, "`facebook-ads`", "Vai module")
        assert "`facebook-ads`" in _row(text, "`leader`", "Phòng ban")
        assert "`ke-hoach-quang-cao-facebook`" in _row(text, "`ke-hoach-quang-cao-facebook`", "Nấc quyền theo loại việc")

        # Head switched on: new department row, facebook-ads moves there, leader's row no longer lists it.
        ops.enable_role("so-lieu")
        text = bots.read_text(encoding="utf-8")
        dept = _row(text, "Phòng Quảng cáo và Số liệu", "Phòng ban")
        assert "`so-lieu`" in dept and "`facebook-ads`" in dept
        assert "`facebook-ads`" not in _row(text, "`leader`", "Phòng ban")
        assert "| BẬT |" in _row(text, "`so-lieu`", "Vai module")

        # Generated block at the end agrees with the human tables.
        sync_block = text.split("<!--", 1)[1]
        assert "`facebook-ads`" in sync_block and "**BẬT**" in sync_block

        ops.disable_role("facebook-ads")
        text = bots.read_text(encoding="utf-8")
        assert "| TẮT |" in _row(text, "`facebook-ads`", "Vai module")
        assert "`facebook-ads`" not in _row(text, "`so-lieu`", "Phòng ban")
    finally:
        store.close()


def test_sync_bots_tables_is_idempotent_and_keeps_du_kien() -> None:
    tpl = (REPO_ROOT / "templates" / "ops" / "bots.md").read_text(encoding="utf-8")
    tpl = tpl.replace("| `seeding` | Seeding | TẮT |", "| `seeding` | Seeding | DỰ KIẾN |")
    roster = [
        {"slug": "ceo", "active": True, "department_name": "Ban Điều Hành", "is_department_head": True, "default_skills": []},
        {"slug": "leader", "active": True, "department_name": "Chiến lược & Nội dung", "is_department_head": True, "default_skills": []},
        {"slug": "seeding", "active": False, "department_name": "Chiến lược & Nội dung", "is_department_head": False, "default_skills": []},
    ]
    once = sync_bots_tables(tpl, roster)
    assert sync_bots_tables(once, roster) == once
    assert "| `seeding` | Seeding | DỰ KIẾN |" in once
    assert once == tpl


# --- VPS-06 -----------------------------------------------------------------


def test_local_browser_url_carries_token_and_autostart_is_offered() -> None:
    common = (VPS_DIR / "_common.ps1").read_text(encoding="utf-8-sig")
    assert "function Get-PixelOfficeLocalUrl" in common
    assert "'.pixel-agents') 'standalone-token'" in common
    assert "?token={1}" in common

    kdn = (VPS_DIR / "khoi-dong-nhanh.ps1").read_text(encoding="utf-8-sig")
    assert "Start-Process $pixelLocalUrl" in kdn
    assert "Start-Process 'http://127.0.0.1:3100'" not in kdn
    assert "Get-ScheduledTask -TaskName 'AI-Office-Startup'" in kdn
    assert "-RunWithoutLogon" in kdn and "[switch]$KhongHoiTuKhoiDong" in kdn
    assert "\x0b" not in kdn and "\r" not in kdn.replace("\r\n", "")

    start = (VPS_DIR / "start-office.ps1").read_text(encoding="utf-8-sig")
    # 5.2.0 (Task 7c): start-office shows the tokened URL only on a real console, via Get-PixelOfficeShownUrl,
    # which wraps Get-PixelOfficeLocalUrl; redirected output (cap-nhat.log) gets the bare URL.
    assert "Get-PixelOfficeShownUrl -Port $PixelPort" in start
    assert "Get-PixelOfficeLocalUrl -Port $Port" in common
