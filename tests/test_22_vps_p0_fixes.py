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
    # docs/26: every profile but san-xuat also blocks the ALL1 WorkFlow MCP (Google Flow spends the owner's credits).
    assert re.search(r"(?m)^disallowedTools: Bash, NotebookEdit, mcp__tta-videoflow__\*$", front)


def test_no_role_profile_uses_tools_whitelist() -> None:
    for p in sorted((REPO_ROOT / "templates" / "agents").glob("*.md")):
        front = p.read_text(encoding="utf-8").split("---\n", 2)[1]
        assert not re.search(r"(?m)^tools:", front), f"{p.name}: tools whitelist strips mcp__ai-office-memory__*"
    form = (REPO_ROOT / "templates" / "forms" / "ho-so-nhan-su.md").read_text(encoding="utf-8")
    assert "disallowedTools:" in form and "\ntools:" not in form


def test_ceo_opens_the_whole_team_once_and_nhan_vai_keeps_local_id() -> None:
    mo = (REPO_ROOT / "templates" / "skills" / "mo-doan-chat" / "SKILL.md").read_text(encoding="utf-8")
    # Chủ duyệt 12/12/2026: app bắt chủ bấm cho mỗi đoạn chat mới, nên mở sẵn cả đội (kể cả vai tắt) trong một lượt.
    assert "## Phần A: mở sẵn cả đội (ở đoạn chat CEO hoặc phiên dựng)" in mo
    assert "**Mở các agent phòng trong cùng lượt này, lần lượt từng đợt**" in mo and "vai chưa bật: CHỜ GỌI, không nhận việc" in mo
    assert "**Vai phải đang `BẬT`.**" in mo  # mở sẵn không phải là được giao việc
    # Chủ chốt 15/12/2026: agent nhỏ nằm trong phòng, nên phòng mở thành viên, nhưng chỉ những tên CEO liệt kê.
    assert "Đoạn chat phòng chỉ mở thành viên khi ＠[CEO] liệt kê tên." in mo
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
    new_home = cmd.index(r'"%USERPROFILE%\.ai-office\venv\Scripts\python.exe"')
    up = cmd.index(r'"%USERPROFILE%\AppData\Local\ai-office\venv\Scripts\python.exe"')
    lad = cmd.index(r'"%LOCALAPPDATA%\ai-office\venv\Scripts\python.exe"')
    assert new_home < up < lad


# --- VPS-07: AI_OFFICE_HOME leaves AppData -------------------------------------


@pytest.mark.skipif(os.name != "nt", reason="MSIX virtualisation is Windows-only")
def test_new_install_home_is_profile_root_not_appdata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # Claude Desktop (MSIX) virtualises AppData: a folder created there from a chat is invisible to scheduled
    # tasks. A fresh machine therefore gets %USERPROFILE%\.ai-office.
    profile = tmp_path / "profile"
    (profile / "AppData" / "Local").mkdir(parents=True)
    monkeypatch.delenv("AI_OFFICE_HOME", raising=False)
    monkeypatch.setenv("USERPROFILE", str(profile))
    monkeypatch.setenv("LOCALAPPDATA", str(profile / "AppData" / "Local"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: profile))
    assert wm.resolve_registry_dir() == profile / ".ai-office"

    # A venv in the new home wins over a leftover one in AppData when pinning runtime env.
    new_py = wm._venv_python(profile / ".ai-office")
    new_py.parent.mkdir(parents=True)
    new_py.write_text("", encoding="utf-8")
    engine = tmp_path / "engine"
    (engine / "src").mkdir(parents=True)
    assert wm._resolve_runtime_env(engine)["AI_OFFICE_HOME"] == str((profile / ".ai-office").resolve())


@pytest.mark.skipif(os.name != "nt", reason="MSIX virtualisation is Windows-only")
def test_existing_appdata_install_keeps_its_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    profile = tmp_path / "profile"
    legacy = profile / "AppData" / "Local" / "ai-office"
    legacy.mkdir(parents=True)
    (legacy / "workspaces.json").write_text("{}", encoding="utf-8")
    monkeypatch.delenv("AI_OFFICE_HOME", raising=False)
    monkeypatch.setenv("USERPROFILE", str(profile))
    monkeypatch.setenv("LOCALAPPDATA", str(profile / "AppData" / "Local"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: profile))
    assert wm.resolve_registry_dir() == legacy


@pytest.mark.skipif(os.name != "nt", reason="MSIX virtualisation is Windows-only")
@pytest.mark.parametrize("case", ["stale", "stored_same", "real_install", "elsewhere"])
def test_python_drops_the_stale_appdata_home_claude_desktop_still_holds(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, case: str
) -> None:
    """2026-12-07: hooks and MCP servers started by Claude Desktop still had AI_OFFICE_HOME=...\\AppData\\Local\\ai-office
    from before 5.1.2, and `secrets\\` was created there, inside the app's private LocalCache."""
    profile = tmp_path / "profile"
    old = profile / "AppData" / "Local" / "ai-office"
    (old / "secrets").mkdir(parents=True)  # what the app's virtual view already holds
    monkeypatch.setenv("USERPROFILE", str(profile))
    monkeypatch.setenv("LOCALAPPDATA", str(profile / "AppData" / "Local"))
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: profile))
    monkeypatch.setenv("AI_OFFICE_HOME", str(old))
    stored = str(profile / ".ai-office")
    if case == "stored_same":
        stored = str(old)  # the owner really chose that folder
    if case == "real_install":
        (old / "workspaces.json").write_text("{}", encoding="utf-8")
    if case == "elsewhere":
        monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "chosen"))
    monkeypatch.setattr(wm, "_user_environment_value", lambda name: stored)
    expected = {
        "stale": profile / ".ai-office",
        "stored_same": old,
        "real_install": old,
        "elsewhere": tmp_path / "chosen",
    }[case]
    assert wm.resolve_registry_dir() == expected
    assert wm.get_company_secret_env_path("all1").parent == expected / "secrets"


@pytest.mark.skipif(os.name != "nt", reason="PowerShell scripts are Windows-only")
@pytest.mark.parametrize("legacy", [False, True])
def test_powershell_home_matches_python(tmp_path: Path, legacy: bool) -> None:
    import subprocess

    profile = tmp_path / "profile"
    (profile / "AppData" / "Local").mkdir(parents=True)
    if legacy:
        (profile / "AppData" / "Local" / "ai-office").mkdir()
        (profile / "AppData" / "Local" / "ai-office" / "workspaces.json").write_text("{}", encoding="utf-8")
    common = REPO_ROOT / "deploy" / "windows-vps" / "_common.ps1"
    env = {k: v for k, v in os.environ.items() if k.upper() != "AI_OFFICE_HOME"}
    env["USERPROFILE"] = str(profile)
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f". '{common}'; Get-AiOfficeHome"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    want = profile / "AppData" / "Local" / "ai-office" if legacy else profile / ".ai-office"
    assert proc.stdout.strip() == str(want)


def _user_env_home() -> str:
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            return str(winreg.QueryValueEx(key, "AI_OFFICE_HOME")[0] or "").strip()
    except OSError:
        return ""


@pytest.mark.skipif(os.name != "nt", reason="PowerShell scripts are Windows-only")
@pytest.mark.parametrize("case", ["explicit_new_dir", "stale_appdata"])
def test_powershell_home_explicit_vs_stale_process_var(tmp_path: Path, case: str) -> None:
    """An explicit AI_OFFICE_HOME for a folder not created yet is kept; only the stale AppData value is dropped.

    The stale value comes from Claude Desktop started while an old AppData install existed: the uninstaller
    removed the folder and the user variable, but the app still hands the old value to its child processes.
    """
    import subprocess

    profile = tmp_path / "profile"
    (profile / "AppData" / "Local").mkdir(parents=True)
    if case == "explicit_new_dir":
        value = tmp_path / "chua-tao" / "ai-office-home"
        want = value
    else:
        if _user_env_home():
            pytest.skip("AI_OFFICE_HOME is set for the user on this machine: the stale case cannot happen")
        value = profile / "AppData" / "Local" / "ai-office"
        want = profile / ".ai-office"
    common = REPO_ROOT / "deploy" / "windows-vps" / "_common.ps1"
    env = dict(os.environ)
    env["USERPROFILE"] = str(profile)
    env["AI_OFFICE_HOME"] = str(value)
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f". '{common}'; Get-AiOfficeHome"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    assert proc.stdout.strip() == str(want)
