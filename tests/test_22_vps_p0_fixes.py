"""Regression tests for the P0 Windows VPS / Claude Desktop issues (VPS-01..VPS-03).

See docs/20-so-loi-thuc-chien-vps-claude-desktop-2026-12-05.md.
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

import pytest

from ai_office import workspace_manager as wm

REPO_ROOT = Path(__file__).resolve().parents[1]


# --- VPS-01 -----------------------------------------------------------------


def test_ceo_profile_keeps_session_and_mcp_tools() -> None:
    raw = (REPO_ROOT / "templates" / "agents" / "ceo.md").read_text(encoding="utf-8")
    front = raw.split("---\n", 2)[1]
    assert not re.search(r"(?m)^tools:", front), "ceo.md must not whitelist tools (drops ToolSearch/Agent/MCP)"
    assert re.search(r"(?m)^disallowedTools: Bash, NotebookEdit$", front)


def test_no_role_profile_uses_tools_whitelist() -> None:
    for p in sorted((REPO_ROOT / "templates" / "agents").glob("*.md")):
        front = p.read_text(encoding="utf-8").split("---\n", 2)[1]
        assert not re.search(r"(?m)^tools:", front), f"{p.name}: tools whitelist strips mcp__ai-office-memory__*"
    form = (REPO_ROOT / "templates" / "forms" / "ho-so-nhan-su.md").read_text(encoding="utf-8")
    assert "disallowedTools:" in form and "\ntools:" not in form


def test_department_opens_nested_member_chats_and_nhan_vai_keeps_local_id() -> None:
    mo = (REPO_ROOT / "templates" / "skills" / "mo-doan-chat" / "SKILL.md").read_text(encoding="utf-8")
    # Member chats stay nested under the department chat (sidebar tree), CEO only as fallback.
    assert "## Phần B: mở đoạn chat con cho thành viên (ở đoạn chat phòng)" in mo
    assert "**Không tách.**" in mo
    assert "**Dự phòng: đoạn chat phòng không có công cụ mở phiên.**" in mo
    assert "set_session_model" in mo
    nv = (REPO_ROOT / "templates" / "skills" / "nhan-vai" / "SKILL.md").read_text(encoding="utf-8")
    assert "giữ nguyên mã đó" in nv
    assert "không ghi đè thành `chưa có dữ liệu`" in nv


# --- VPS-02 -----------------------------------------------------------------


def _ps_function(text: str, name: str) -> str:
    start = text.index(f"function {name}")
    nxt = text.find("\nfunction ", start + 1)
    return text[start : nxt if nxt != -1 else len(text)]


def test_pixel_office_install_never_uses_npm_prefix() -> None:
    ps1 = (REPO_ROOT / "deploy" / "windows-vps" / "cai-dat.ps1").read_text(encoding="utf-8-sig")
    body = _ps_function(ps1, "Install-PixelOffice")
    assert "--prefix" not in body
    assert "Get-Npm" in body and "Invoke-NpmTai" in body
    npm_fn = _ps_function(ps1, "Get-Npm")
    assert "'npm.cmd'" in npm_fn
    tai_fn = _ps_function(ps1, "Invoke-NpmTai")
    assert "Push-Location" in tai_fn and "Pop-Location" in tai_fn

    sh = (REPO_ROOT / "deploy" / "windows-vps" / "cai-dat.sh").read_text(encoding="utf-8")
    assert 'npm --prefix "$pixel_dir"' not in sh


def test_start_office_self_heals_missing_fastify() -> None:
    ps1 = (REPO_ROOT / "deploy" / "windows-vps" / "start-office.ps1").read_text(encoding="utf-8-sig")
    assert "node_modules') 'fastify'" in ps1
    assert "'npm.cmd'" in ps1
    assert "Push-Location -LiteralPath $pixelDir" in ps1


# --- VPS-03 -----------------------------------------------------------------


def _fake_home(base: Path) -> Path:
    home = base / "AppData" / "Local" / "ai-office"
    py = wm._venv_python(home)
    py.parent.mkdir(parents=True, exist_ok=True)
    py.write_text("", encoding="utf-8")
    return home


@pytest.mark.skipif(os.name != "nt", reason="MSIX virtualisation is Windows-only")
def test_msix_localappdata_is_not_trusted(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    profile = tmp_path / "profile"
    home = _fake_home(profile)
    msix = profile / "AppData" / "Local" / "Packages" / "Claude_pzs8sxrjxfjjc" / "LocalCache" / "Local"
    msix.mkdir(parents=True)
    monkeypatch.delenv("AI_OFFICE_HOME", raising=False)
    monkeypatch.setenv("USERPROFILE", str(profile))
    monkeypatch.setenv("LOCALAPPDATA", str(msix))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: profile))

    assert wm.resolve_registry_dir() == profile / "AppData" / "Local" / "ai-office"
    engine = tmp_path / "engine"
    (engine / "src").mkdir(parents=True)
    env = wm._resolve_runtime_env(engine)
    assert env["AI_OFFICE_HOME"] == str(home.resolve())
    assert env["AI_OFFICE_PYTHON"] == str(wm._venv_python(home).resolve())
    assert env["PYTHONPATH"] == str((engine / "src").resolve())


def test_configs_pin_runtime_env_and_refresh_keeps_other_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    home = _fake_home(tmp_path / "profile")
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    engine = tmp_path / "engine"
    (engine / "src").mkdir(parents=True)
    ws = tmp_path / "ws"

    mcp = wm._build_mcp_config(engine, ws)["mcpServers"]["ai-office-memory"]["env"]
    settings = wm._build_claude_settings(engine, ws)["env"]
    for env in (mcp, settings):
        assert env["AI_OFFICE_HOME"] == str(home.resolve())
        assert env["AI_OFFICE_PYTHON"] == str(wm._venv_python(home).resolve())
        assert env["AI_OFFICE_ROOT"] == str(ws)

    # Existing workspace with stale paths and a user-added key: refresh fixes paths, keeps the rest.
    (ws / ".claude").mkdir(parents=True)
    (ws / ".mcp.json").write_text(
        json.dumps({"mcpServers": {"ai-office-memory": {"command": "x", "env": {"AI_OFFICE_PYTHON": "C:/old.exe", "KEEP": "1"}}}}),
        encoding="utf-8",
    )
    (ws / ".claude" / "settings.json").write_text(json.dumps({"agent": "ceo", "env": {"KEEP": "2"}}), encoding="utf-8")
    assert wm.refresh_workspace_runtime_env(ws, engine) is True
    mcp_after = json.loads((ws / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["ai-office-memory"]
    assert mcp_after["command"] == "x" and mcp_after["env"]["KEEP"] == "1"
    assert mcp_after["env"]["AI_OFFICE_PYTHON"] == str(wm._venv_python(home).resolve())
    settings_after = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert settings_after["agent"] == "ceo" and settings_after["env"]["KEEP"] == "2"
    assert settings_after["env"]["AI_OFFICE_HOME"] == str(home.resolve())
    assert wm.refresh_workspace_runtime_env(ws, engine) is False


def test_python_launcher_checks_userprofile_before_localappdata() -> None:
    cmd = (REPO_ROOT / "bin" / "ai-office-python.cmd").read_text(encoding="utf-8")
    up = cmd.index(r'"%USERPROFILE%\AppData\Local\ai-office\venv\Scripts\python.exe"')
    lad = cmd.index(r'"%LOCALAPPDATA%\ai-office\venv\Scripts\python.exe"')
    assert up < lad
