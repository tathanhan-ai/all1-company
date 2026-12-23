"""Giai đoạn 4 (docs/21): Trực ban tự vào ca lại sau khi Claude Desktop / máy khởi động lại.

* hook `SessionStart` (asyncRewake) đưa Trực ban về chờ lệnh ngay khi Desktop dựng lại tiến trình của nó;
* watchdog (`desktop_watchdog`) mở lại app / đoạn chat Trực ban, có giới hạn số lần, để lại nhịp cho web;
* web nhận `ket_noi` (việc watchdog đang làm, việc chủ cần làm);
* script Windows: task `AI-Office-Desktop`, `tu-dang-nhap.ps1` (không bao giờ tự bật khi chưa "đồng ý").
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from ai_office import desktop_watchdog as wd
from ai_office.desktop_bridge import (
    TRUC_BAN_ROLE,
    bridge_status,
    enqueue_web_instruction,
    set_paused,
    start_duty,
    touch_heartbeat,
)
from ai_office.hooks import truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore

REPO_ROOT = Path(__file__).resolve().parents[1]
DEPLOY = REPO_ROOT / "deploy" / "windows-vps"

REGISTER = """# Sổ phiên

## Đoạn chat đang dùng

Thương hiệu: Trà Việt · Thư mục: C:\\CongTyAI\\tra-viet

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | {local} | {uuid} | theo gói | 2026-12-05 | ĐANG DÙNG |
"""


@pytest.fixture()
def office(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        yield store
    finally:
        store.close()


def _register(root: Path, local: str = "chưa có dữ liệu", uuid: str = "chưa có dữ liệu") -> None:
    (root / "ops").mkdir(parents=True, exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(REGISTER.format(local=local, uuid=uuid), encoding="utf-8")


def _desktop_index(base: Path, entries: list[dict]) -> Path:
    folder = base / "Claude-Data" / "claude_x" / "claude-code-sessions"
    for i, entry in enumerate(entries):
        d = folder / "org" / f"acct{i}"
        d.mkdir(parents=True, exist_ok=True)
        (d / f"{entry['sessionId']}.json").write_text(json.dumps(entry), encoding="utf-8")
    return folder


# --- plan_action (pure) --------------------------------------------------------------

DUTY = {"session_id": "S1", "paused": False}
UP = {"gui": True, "desktop_chay": True}


def _plan(**kw):
    args = {"machine": UP, "online": False, "duty": DUTY, "local_id": "local_ceo", "watch": {}, "now": 10_000.0}
    args.update(kw)
    return wd.plan_action(**args)


def test_plan_covers_every_situation() -> None:
    assert _plan(online=True)["viec"] == "on"
    assert _plan(machine={"gui": False, "desktop_chay": False})["viec"] == "can_dang_nhap"
    assert _plan(duty={})["viec"] == "chua_nhan_ca"
    assert _plan(duty={"session_id": "S1", "paused": True})["viec"] == "chua_nhan_ca"
    assert _plan(local_id=None)["viec"] == "can_chu"
    down = _plan(machine={"gui": True, "desktop_chay": False})
    assert down["viec"] == "mo_desktop" and down["link"] == "claude://claude.ai/epitaxy/local_ceo"
    assert _plan()["viec"] == "goi_lai"
    # Unknown machine state (not Windows) still tries the chat link.
    assert _plan(machine={"gui": None, "desktop_chay": None})["viec"] == "goi_lai"
    assert _plan(watch={"tries": 1, "last_try": 10_000.0 - 60})["viec"] == "dang_cho"
    assert _plan(watch={"tries": 1, "last_try": 10_000.0 - wd.COOLDOWN_S - 1})["viec"] == "goi_lai"
    gave_up = _plan(watch={"tries": wd.MAX_TRIES, "last_try": 10_000.0 - wd.COOLDOWN_S - 1})
    assert gave_up["viec"] == "can_chu" and gave_up["link"].endswith("local_ceo")
    for viec, text in wd.ACTIONS.items():
        assert text.strip(), viec


# --- finding the Trực ban chat ---------------------------------------------------------


def test_duty_chat_found_from_register_then_app_index_then_ceo_row(tmp_path: Path) -> None:
    start_duty(tmp_path, "uuid-duty")
    index = _desktop_index(
        tmp_path,
        [
            {"sessionId": "local_old", "cliSessionId": "uuid-duty", "isArchived": True},
            {"sessionId": "local_app", "cliSessionId": "uuid-duty", "isArchived": False},
            {"sessionId": "local_other", "cliSessionId": "uuid-other", "isArchived": False},
        ],
    )
    # 1. Register row whose session id matches the duty chat.
    _register(tmp_path, local="local_reg", uuid="uuid-duty")
    assert wd.duty_local_id(tmp_path, desktop_dirs=[index]) == "local_reg"
    # 2. Register row without ids: Claude Desktop's own chat index (archived chats skipped).
    _register(tmp_path)
    assert wd.duty_local_id(tmp_path, desktop_dirs=[index]) == "local_app"
    # 3. Nothing in the index: the CEO row's address, if it has one.
    _register(tmp_path, local="local_ceo_row")
    assert wd.duty_local_id(tmp_path, desktop_dirs=[]) == "local_ceo_row"
    _register(tmp_path)
    assert wd.duty_local_id(tmp_path, desktop_dirs=[]) is None


def test_broken_app_index_files_are_ignored(tmp_path: Path) -> None:
    index = _desktop_index(tmp_path, [{"sessionId": "local_ok", "cliSessionId": "u1"}])
    (index / "org" / "acct0" / "local_bad.json").write_text("{not json", encoding="utf-8")
    assert wd.desktop_local_id_for("u1", [index]) == "local_ok"
    assert wd.desktop_local_id_for("", [index]) is None


# --- one watchdog round ------------------------------------------------------------------


def _beat(office: OfficeMemoryStore, sid: str) -> dict | None:
    row = office.conn.execute("SELECT state, detail FROM desktop_heartbeat WHERE session_id = ?", (sid,)).fetchone()
    return dict(row) if row else None


def test_watchdog_calls_the_truc_ban_back_with_limits(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start_duty(tmp_path, "uuid-duty")
    _register(tmp_path, local="local_ceo", uuid="uuid-duty")
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": True, "desktop_chay": True})
    opened: list[str] = []
    naps: list[float] = []

    plan = wd.run_once(tmp_path, opener=opened.append, sleep=naps.append, now=1000.0)
    assert plan["viec"] == "goi_lai" and plan["da_lam"] is True
    # Detour to the new-chat screen first, then the Trực ban chat itself.
    assert opened[0].startswith("claude://code/new?folder=") and opened[1] == "claude://claude.ai/epitaxy/local_ceo"
    assert naps == [wd.DETOUR_WAIT_S]
    assert _beat(office, wd.WATCHDOG_SESSION_ID)["state"] == "goi_lai"
    assert bridge_status(office.conn)["online"] is False  # the watchdog's own beat never counts as the Trực ban

    # Within the cooldown: wait, open nothing.
    assert wd.run_once(tmp_path, opener=opened.append, sleep=naps.append, now=1060.0)["viec"] == "dang_cho"
    assert len(opened) == 2

    # Desktop closed later: open the chat link directly (it starts the app).
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": True, "desktop_chay": False})
    plan = wd.run_once(tmp_path, opener=opened.append, sleep=naps.append, now=1000.0 + wd.COOLDOWN_S + 1)
    assert plan["viec"] == "mo_desktop" and opened[-1] == "claude://claude.ai/epitaxy/local_ceo" and len(opened) == 3

    # After MAX_TRIES the owner is asked; nothing else is opened.
    wd._write_watch_state(tmp_path, {"tries": wd.MAX_TRIES, "last_try": 99_000.0})
    assert wd.run_once(tmp_path, opener=opened.append, sleep=naps.append, now=99_999.0)["viec"] == "can_chu"
    # Half an hour later it tries once more: the app may have refused only because the machine was out of memory.
    assert wd.run_once(tmp_path, dry_run=True, opener=opened.append, now=99_000.0 + wd.THU_LAI_S)["viec"] in ("goi_lai", "mo_desktop")
    assert len(opened) == 3

    # Back on duty: counters reset.
    touch_heartbeat(office.db_path_str, session_id="uuid-duty", role=TRUC_BAN_ROLE, state="cho_lenh")
    assert wd.run_once(tmp_path, opener=opened.append, sleep=naps.append)["viec"] == "on"
    assert not (tmp_path / wd.WATCH_STATE_REL).exists() or wd._read_watch_state(tmp_path) == {}


def test_watchdog_dry_run_and_open_failure(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    start_duty(tmp_path, "uuid-duty")
    _register(tmp_path, local="local_ceo", uuid="uuid-duty")
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": True, "desktop_chay": False})
    opened: list[str] = []
    assert wd.run_once(tmp_path, dry_run=True, opener=opened.append)["viec"] == "mo_desktop"
    assert opened == [] and wd._read_watch_state(tmp_path) == {}

    def boom(url: str) -> None:
        raise OSError("không mở được")

    plan = wd.run_once(tmp_path, opener=boom, sleep=lambda s: None, now=5.0)
    assert plan["loi"] == "không mở được" and wd._read_watch_state(tmp_path)["tries"] == 1


def test_cli_desktop_watch_runs_against_a_workspace(office: OfficeMemoryStore, tmp_path: Path) -> None:
    env = dict(os.environ, PYTHONPATH=str(REPO_ROOT / "src"), PYTHONIOENCODING="utf-8")
    out = subprocess.run(
        [sys.executable, "-m", "ai_office.cli", "--workspace", str(tmp_path), "desktop-watch", "--dry-run"],
        capture_output=True, text=True, encoding="utf-8", env=env, check=True,
    ).stdout
    assert json.loads(out.strip().splitlines()[-1])["viec"] == "chua_nhan_ca"


# --- hook SessionStart -------------------------------------------------------------------


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path, **env: str) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return truc_ban_hook.process(data)


def test_session_start_puts_the_truc_ban_back_on_duty(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start_duty(tmp_path, "S1")
    inbox_id = enqueue_web_instruction(office.conn, "Báo cáo sáng")
    code, out, err = _hook({"hook_event_name": "SessionStart", "session_id": "S1", "source": "resume"}, monkeypatch, tmp_path)
    assert code == 2 and out == "" and f"#{inbox_id}" in err and "Báo cáo sáng" in err


def test_session_start_ignores_other_cases(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    enqueue_web_instruction(office.conn, "việc")
    start_duty(tmp_path, "S1")
    for data, env in (
        ({"hook_event_name": "SessionStart", "session_id": "S1", "source": "compact"}, {}),
        ({"hook_event_name": "SessionStart", "session_id": "S1", "source": "clear"}, {}),
        ({"hook_event_name": "SessionStart", "session_id": "S2", "source": "resume"}, {}),
        ({"hook_event_name": "SessionStart", "session_id": "S1", "source": "startup"}, {"AI_OFFICE_TRUC_BAN_MODE": "block"}),
    ):
        assert _hook(data, monkeypatch, tmp_path, **env) == (0, "", ""), data
        monkeypatch.delenv("AI_OFFICE_TRUC_BAN_MODE", raising=False)
    set_paused(tmp_path, True)
    assert _hook({"hook_event_name": "SessionStart", "session_id": "S1", "source": "resume"}, monkeypatch, tmp_path) == (0, "", "")
    from ai_office.desktop_bridge import pending_count

    assert pending_count(office.conn) == 1  # nothing was claimed


# --- generated settings --------------------------------------------------------------------


def test_settings_register_session_start_rearm(tmp_path: Path) -> None:
    from ai_office.workspace_manager import _build_claude_settings, ensure_truc_ban_settings

    wanted = _build_claude_settings(tmp_path / "engine", tmp_path / "ws")
    rearm = [g for g in wanted["hooks"]["SessionStart"] if any("truc_ban_hook.py" in " ".join([h["command"], *h.get("args", [])]) for h in g["hooks"])]
    assert len(rearm) == 1 and rearm[0]["matcher"] == "startup|resume"
    assert rearm[0]["hooks"][0]["asyncRewake"] is True

    # An older company (phase 1–3 settings) gets the new group added once, keeping its own hooks.
    old = json.loads(json.dumps(wanted))
    old["hooks"]["SessionStart"] = [g for g in old["hooks"]["SessionStart"] if g not in rearm]
    old["hooks"]["SessionStart"].append({"hooks": [{"type": "command", "command": "my-own-hook"}]})
    settings = tmp_path / "ws" / ".claude" / "settings.json"
    settings.parent.mkdir(parents=True)
    settings.write_text(json.dumps(old), encoding="utf-8")
    assert ensure_truc_ban_settings(tmp_path / "ws", tmp_path / "engine") is True
    merged = json.loads(settings.read_text(encoding="utf-8"))["hooks"]["SessionStart"]
    assert any(h["command"] == "my-own-hook" for g in merged for h in g["hooks"])
    added = [g for g in merged if any("truc_ban_hook.py" in " ".join([h["command"], *h.get("args", [])]) for h in g["hooks"])]
    assert len(added) == 1 and added[0]["matcher"] == "startup|resume"
    assert ensure_truc_ban_settings(tmp_path / "ws", tmp_path / "engine") is False  # idempotent


# --- web ---------------------------------------------------------------------------------


def test_web_tree_tells_the_owner_what_happens(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates" / "wiki").mkdir(parents=True)
    (eng / "templates" / "LUAT-CHUNG.md").write_text("# Luật chung\n", encoding="utf-8")
    ws = tmp_path / "ws" / "tra-viet"
    init_company_workspace(slug="tra-viet", display_name="Trà Việt", workspace_path=ws, industry_template="an-uong", engine_root=eng)
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": False, "desktop_chay": False})
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False)
    with TestClient(app) as client:
        conn = client.get("/api/v5/cay-phien").json()["ket_noi"]
        assert conn["viec"] == "can_dang_nhap" and "Remote Desktop" in conn["ghi_chu"]
        assert conn["mo_doan_chat_moi"].startswith("claude://code/new?folder=") and "%2Ftruc-ban" in conn["mo_doan_chat_moi"]
        status = client.get("/api/v5/truc-ban/status").json()
        assert status["ket_noi"]["viec"] == "can_dang_nhap"


# --- Windows scripts -----------------------------------------------------------------------

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="PowerShell scripts for Windows")


def _ps(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


@windows_only
def test_register_tasks_adds_the_desktop_watchdog() -> None:
    full = _ps(DEPLOY / "register-tasks.ps1", "-DryRun")
    assert full.returncode == 0, full.stdout + full.stderr
    assert "AI-Office-Desktop" in full.stdout and "desktop-watch" in full.stdout and "pythonw.exe" in full.stdout
    only = _ps(DEPLOY / "register-tasks.ps1", "-DryRun", "-ChiDesktop")
    assert only.returncode == 0 and "AI-Office-Desktop" in only.stdout and "AI-Office-Startup" not in only.stdout


@windows_only
def test_auto_logon_script_never_changes_anything_without_consent() -> None:
    script = DEPLOY / "tu-dang-nhap.ps1"
    assert script.read_bytes().startswith(b"\xef\xbb\xbf")  # Windows PowerShell 5.1 reads UTF-8 only with a BOM
    status = _ps(script, "-TrangThai")
    assert status.returncode == 0 and "Tự đăng nhập:" in status.stdout
    for args in (("-Bat", "-DryRun"), ("-Tat", "-DryRun")):
        res = _ps(script, *args)
        assert res.returncode == 0 and "[DRY-RUN]" in res.stdout, res.stdout + res.stderr
    text = script.read_text(encoding="utf-8-sig")
    assert '"đồng ý"' in text and "LsaStorePrivateData" in text and "LogonUser" in text
    # The password is never written in clear text to the registry.
    assert "Name 'DefaultPassword' -Value" not in text
