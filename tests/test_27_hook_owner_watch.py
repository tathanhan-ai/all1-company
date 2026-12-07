"""Hook Trực ban thôi chờ khi đoạn chat của nó đã đóng (lưu trữ / thoát app) — docs/21, giai đoạn 3."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
from pathlib import Path

import pytest

from ai_office.desktop_bridge import (
    CHAT_CLOSED_STATE,
    TRUC_BAN_ROLE,
    bridge_status,
    enqueue_web_instruction,
    full_session_tree,
    pending_count,
    start_duty,
    touch_heartbeat,
)
from ai_office.hooks import proc_watch, truc_ban_hook
from ai_office.hooks.proc_watch import ProcRef
from ai_office.memory_store import OfficeMemoryStore

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = str(REPO_ROOT / "src")


@pytest.fixture()
def office(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        yield store
    finally:
        store.close()


def _child_env() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = SRC + os.pathsep + env.get("PYTHONPATH", "")
    return env


# --- proc_watch ---------------------------------------------------------------


def test_child_process_sees_this_process_among_its_ancestors() -> None:
    code = "import json; from ai_office.hooks.proc_watch import ancestor_chain; print(json.dumps([[r.pid, r.name, r.started] for r in ancestor_chain()]))"
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=_child_env(), check=True).stdout
    chain = {pid: (name, started) for pid, name, started in json.loads(out)}
    assert os.getpid() in chain
    name, started = chain[os.getpid()]
    assert name and started is not None
    # The parent side recognises the same process (same pid and start time).
    assert proc_watch.is_running(ProcRef(os.getpid(), name, started)) is True


def test_owner_lookup_matches_the_named_ancestor() -> None:
    me = Path(sys.executable).name.lower()
    code = (
        "from ai_office.hooks.proc_watch import find_session_owner; "
        f"r = find_session_owner(frozenset({{{me!r}}})); print(r.pid if r else '')"
    )
    out = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=_child_env(), check=True).stdout
    # The nearest ancestor with our executable name: this process, or a venv launcher in between.
    assert out.strip() and int(out.strip()) > 0


def test_exited_process_and_recycled_pid_count_as_not_running() -> None:
    child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(30)"])
    try:
        started = proc_watch._start_time(child.pid)
        assert started is not None
        ref = ProcRef(child.pid, Path(sys.executable).name, started)
        assert proc_watch.is_running(ref) is True
    finally:
        child.kill()
        child.wait()
    deadline = time.monotonic() + 10
    while proc_watch.is_running(ref) and time.monotonic() < deadline:
        time.sleep(0.1)
    assert proc_watch.is_running(ref) is False
    # Same pid, different start time: a recycled pid is not the old process.
    own = proc_watch._start_time(os.getpid())
    if own:
        assert proc_watch.is_running(ProcRef(os.getpid(), "x", own + 1)) is False


# --- hook ------------------------------------------------------------------------


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path, **env: str) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return truc_ban_hook.process(data)


def _beat_state(office: OfficeMemoryStore, session_id: str) -> str | None:
    row = office.conn.execute("SELECT state FROM desktop_heartbeat WHERE session_id = ?", (session_id,)).fetchone()
    return str(row["state"]) if row else None


def test_waiter_stops_when_its_chat_closes(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    start_duty(tmp_path, "S1")
    owner = ProcRef(4242, "claude.exe", 7)
    calls = {"n": 0}

    def fake_running(ref: ProcRef) -> bool:
        assert ref == owner
        calls["n"] += 1
        return calls["n"] < 3  # the chat is archived during the wait

    monkeypatch.setattr(truc_ban_hook, "find_session_owner", lambda: owner)
    monkeypatch.setattr(truc_ban_hook, "is_running", fake_running)
    began = time.monotonic()
    result = _hook({"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path, AI_OFFICE_TRUC_BAN_WAIT_S="60")
    assert result == (0, "", "")
    assert time.monotonic() - began < 20
    assert _beat_state(office, "S1") == CHAT_CLOSED_STATE
    assert bridge_status(office.conn)["online"] is False


def test_closed_chat_never_claims_a_web_instruction(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start_duty(tmp_path, "S1")
    enqueue_web_instruction(office.conn, "Tổng kết tuần")
    monkeypatch.setattr(truc_ban_hook, "find_session_owner", lambda: ProcRef(4242, "claude.exe", 7))
    monkeypatch.setattr(truc_ban_hook, "is_running", lambda ref: False)
    assert _hook({"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path) == (0, "", "")
    assert pending_count(office.conn) == 1  # still waiting for a chat that is really on duty


def test_live_owner_and_disabled_watch_keep_the_old_behaviour(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start_duty(tmp_path, "S1")
    monkeypatch.setattr(truc_ban_hook, "find_session_owner", lambda: ProcRef(4242, "claude.exe", 7))
    monkeypatch.setattr(truc_ban_hook, "is_running", lambda ref: True)
    inbox_id = enqueue_web_instruction(office.conn, "Việc một")
    code, _, err = _hook({"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path)
    assert code == 2 and f"#{inbox_id}" in err

    # Watch turned off: a dead owner is ignored and the instruction is delivered as before.
    monkeypatch.setattr(truc_ban_hook, "is_running", lambda ref: False)
    inbox_id = enqueue_web_instruction(office.conn, "Việc hai")
    code, _, err = _hook(
        {"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path, AI_OFFICE_TRUC_BAN_WATCH_OWNER="0"
    )
    assert code == 2 and f"#{inbox_id}" in err


def test_tree_shows_a_closed_duty_chat_as_closed(office: OfficeMemoryStore, tmp_path: Path) -> None:
    template = (REPO_ROOT / "templates" / "ops" / "so-phien.md").read_text(encoding="utf-8")
    (tmp_path / "ops").mkdir(parents=True, exist_ok=True)
    (tmp_path / "ops" / "so-phien.md").write_text(template, encoding="utf-8")
    start_duty(tmp_path, "uuid-duty")
    touch_heartbeat(office.db_path_str, session_id="uuid-duty", role=TRUC_BAN_ROLE, state=CHAT_CLOSED_STATE)
    ceo = full_session_tree(office.conn, tmp_path)["cay"][0]
    assert ceo["trang_thai"] == CHAT_CLOSED_STATE
    assert bridge_status(office.conn)["online"] is False
