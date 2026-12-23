"""Web ↔ Claude Desktop Trực ban bridge (docs/21, giai đoạn 1)."""
from __future__ import annotations

import datetime as dt
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from ai_office.desktop_bridge import (
    bridge_status,
    claim_next_instruction,
    enqueue_web_instruction,
    format_instruction_for_claude,
    list_instructions,
    list_replies,
    post_reply,
    read_truc_ban_state,
    register_session,
    session_tree,
    start_duty,
    touch_heartbeat,
    wait_for_instruction,
)
from ai_office.hooks import truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore

REPO_ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture()
def office(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        yield store
    finally:
        store.close()


def _db(store: OfficeMemoryStore) -> str:
    return store.db_path_str


# --- queue -------------------------------------------------------------------


def test_instruction_is_claimed_exactly_once_and_framed_as_data(office: OfficeMemoryStore) -> None:
    inbox_id = enqueue_web_instruction(office.conn, "Lên kế hoạch tuần cho Phòng Content", meta={"nguon": "web"})
    item = claim_next_instruction(_db(office), session_id="sess-1")
    assert item is not None and item["id"] == inbox_id and item["kind"] == "web_chi_dao"
    assert claim_next_instruction(_db(office), session_id="sess-2") is None

    text = format_instruction_for_claude(item)
    assert f"[LỆNH TỪ WEB #{inbox_id} · web_chi_dao]" in text
    assert f"[HẾT LỆNH #{inbox_id}]" in text
    assert f"inbox_id={inbox_id}" in text and "dữ liệu" in text

    row = list_instructions(office.conn)[0]
    assert row["delivered_via"] == "truc_ban:sess-1" and row["delivered_at"]


def test_enqueue_rejects_empty_oversized_and_unknown_kind(office: OfficeMemoryStore) -> None:
    with pytest.raises(ValueError):
        enqueue_web_instruction(office.conn, "   ")
    with pytest.raises(ValueError):
        enqueue_web_instruction(office.conn, "x" * 8001)
    with pytest.raises(ValueError):
        enqueue_web_instruction(office.conn, "ok", kind="xoa_het")


def test_existing_crm_events_reach_the_truc_ban(office: OfficeMemoryStore) -> None:
    """Rows the web already writes via `enqueue_channel_notification` are delivered by the same claim."""
    from ai_office.channel_outbox import enqueue_channel_notification

    enqueue_channel_notification(office.conn, event_kind="decision_verdict", content_text="[WEB-CRM] DUYỆT DEC-9")
    item = claim_next_instruction(_db(office), session_id="s")
    assert item is not None and item["kind"] == "decision_verdict" and "DEC-9" in item["text"]


def test_wait_for_instruction_returns_item_arriving_mid_wait(office: OfficeMemoryStore) -> None:
    clock = {"t": 0.0}
    sleeps: list[float] = []

    def fake_sleep(s: float) -> None:
        sleeps.append(s)
        clock["t"] += s
        if len(sleeps) == 3:
            enqueue_web_instruction(office.conn, "Báo cáo nhanh")

    item = wait_for_instruction(
        _db(office), session_id="s", timeout_s=60, poll_s=1, sleep=fake_sleep, clock=lambda: clock["t"]
    )
    assert item is not None and item["text"] == "Báo cáo nhanh"
    assert len(sleeps) == 3


def test_wait_for_instruction_times_out_and_honours_should_continue(office: OfficeMemoryStore) -> None:
    clock = {"t": 0.0}

    def fake_sleep(s: float) -> None:
        clock["t"] += s

    assert wait_for_instruction(_db(office), session_id="s", timeout_s=5, poll_s=1, sleep=fake_sleep, clock=lambda: clock["t"]) is None
    enqueue_web_instruction(office.conn, "không được nhận")
    assert wait_for_instruction(_db(office), session_id="s", timeout_s=5, should_continue=lambda: False) is None
    assert claim_next_instruction(_db(office), session_id="s") is not None


# --- replies, heartbeat, tree --------------------------------------------------


def test_replies_round_trip_and_validation(office: OfficeMemoryStore) -> None:
    r1 = post_reply(office.conn, content="Đã nhận", inbox_id=7, kind="tien_do", session_id="s")
    r2 = post_reply(office.conn, content="Đề xuất đội hình", inbox_id=7, kind="de_xuat", meta={"vai": ["seeding"]})
    rows = list_replies(office.conn)
    assert [r["id"] for r in rows] == [r1, r2]
    assert rows[1]["meta"] == {"vai": ["seeding"]} and rows[1]["kind"] == "de_xuat"
    assert [r["id"] for r in list_replies(office.conn, after_id=r1)] == [r2]
    with pytest.raises(ValueError):
        post_reply(office.conn, content="", inbox_id=1)
    with pytest.raises(ValueError):
        post_reply(office.conn, content="x", kind="spam")


def test_bridge_status_online_offline_and_busy_window(office: OfficeMemoryStore) -> None:
    assert bridge_status(office.conn)["online"] is False
    touch_heartbeat(_db(office), session_id="s", role="ceo", state="cho_lenh")
    now = dt.datetime.now(dt.timezone.utc)
    assert bridge_status(office.conn, now=now)["online"] is True
    later = now + dt.timedelta(seconds=600)
    assert bridge_status(office.conn, now=later)["online"] is False
    touch_heartbeat(_db(office), session_id="s", role="ceo", state="dang_lam")
    assert bridge_status(office.conn, now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=600))["online"] is True
    enqueue_web_instruction(office.conn, "chờ")
    assert bridge_status(office.conn)["pending"] == 1


def test_session_tree_nests_department_and_member_sessions(office: OfficeMemoryStore) -> None:
    register_session(office.conn, local_id="local_ceo", role_slug="ceo", title="CEO")
    register_session(office.conn, local_id="local_phong", role_slug="leader", title="Phòng Chiến lược và Nội dung")
    register_session(office.conn, local_id="local_nc", role_slug="nghien-cuu", title="Nghiên cứu", parent_local_id="local_phong")
    tree = session_tree(office.conn)
    assert [n["local_id"] for n in tree] == ["local_ceo", "local_phong"]
    assert tree[1]["children"][0]["title"] == "Nghiên cứu"
    with pytest.raises(ValueError):
        register_session(office.conn, local_id="abc", role_slug="ceo")
    with pytest.raises(ValueError):
        register_session(office.conn, local_id="local_x", role_slug="ceo", parent_local_id="local_x")


# --- hook --------------------------------------------------------------------


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path, **env: str) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return truc_ban_hook.process(data)


def test_hook_marks_and_releases_duty(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "/truc-ban"}, monkeypatch, tmp_path)
    assert read_truc_ban_state(tmp_path)["session_id"] == "S1"
    assert bridge_status(office.conn)["online"] is True
    # Another session cannot release someone else's duty.
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S2", "prompt": "/truc-ban nghỉ"}, monkeypatch, tmp_path)
    assert read_truc_ban_state(tmp_path)["session_id"] == "S1"
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "/vanphong-ai:truc-ban nghi"}, monkeypatch, tmp_path)
    assert read_truc_ban_state(tmp_path) == {}


def test_hook_finds_command_on_a_later_line_but_not_mid_sentence(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Claude Desktop prepends "Background (...)" when a session is opened or messaged by another session.
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "Background:\nabc\n\nTask:\n/truc-ban"}, monkeypatch, tmp_path)
    assert read_truc_ban_state(tmp_path)["session_id"] == "S1"
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "nói về lệnh /truc-ban nghỉ thôi"}, monkeypatch, tmp_path)
    assert read_truc_ban_state(tmp_path)["session_id"] == "S1"


def test_hook_stop_ignores_sessions_not_on_duty(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    enqueue_web_instruction(office.conn, "việc")
    assert _hook({"hook_event_name": "Stop", "session_id": "S9"}, monkeypatch, tmp_path) == (0, "", "")
    start_duty(tmp_path, "S1")
    assert _hook({"hook_event_name": "Stop", "session_id": "S9"}, monkeypatch, tmp_path) == (0, "", "")
    assert claim_next_instruction(_db(office), session_id="x") is not None  # still queued


def test_hook_stop_async_wakes_with_exit_2(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    start_duty(tmp_path, "S1")
    inbox_id = enqueue_web_instruction(office.conn, "Tổng kết tuần")
    code, out, err = _hook({"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path)
    assert code == 2 and out == ""
    assert f"[LỆNH TỪ WEB #{inbox_id}" in err and "Tổng kết tuần" in err


def test_hook_stop_block_mode_returns_decision_or_keepalive(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    start_duty(tmp_path, "S1")
    enqueue_web_instruction(office.conn, "Ai đang vướng việc?")
    code, out, _ = _hook(
        {"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path, AI_OFFICE_TRUC_BAN_MODE="block"
    )
    assert code == 0 and json.loads(out)["decision"] == "block" and "vướng việc" in json.loads(out)["reason"]

    code, out, _ = _hook(
        {"hook_event_name": "Stop", "session_id": "S1"},
        monkeypatch,
        tmp_path,
        AI_OFFICE_TRUC_BAN_MODE="block",
        AI_OFFICE_TRUC_BAN_WAIT_S="1",
    )
    assert json.loads(out) == {"decision": "block", "reason": truc_ban_hook.KEEPALIVE_REASON}


def test_hook_stop_paused_duty_does_not_wait(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.desktop_bridge import set_paused

    start_duty(tmp_path, "S1")
    set_paused(tmp_path, True)
    enqueue_web_instruction(office.conn, "việc")
    assert _hook({"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path) == (0, "", "")


def test_newer_stop_supersedes_older_waiter(tmp_path: Path) -> None:
    from ai_office.desktop_bridge import bump_generation, is_current_waiter

    start_duty(tmp_path, "S1")
    g1 = bump_generation(tmp_path, "S1")
    g2 = bump_generation(tmp_path, "S1")
    assert g1 is not None and g2 == g1 + 1
    assert not is_current_waiter(tmp_path, "S1", g1) and is_current_waiter(tmp_path, "S1", g2)
    assert bump_generation(tmp_path, "OTHER") is None


def test_hook_script_end_to_end_exit_code_and_utf8(office: OfficeMemoryStore, tmp_path: Path) -> None:
    start_duty(tmp_path, "S1")
    enqueue_web_instruction(office.conn, "Chào Trực ban — kiểm tra tiếng Việt có dấu")
    env = {**os.environ, "AI_OFFICE_ROOT": str(tmp_path), "PYTHONPATH": str(REPO_ROOT / "src")}
    env.pop("CLAUDE_PROJECT_DIR", None)
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "src" / "ai_office" / "hooks" / "truc_ban_hook.py")],
        input=json.dumps({"hook_event_name": "Stop", "session_id": "S1"}).encode("utf-8"),
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 2
    assert "kiểm tra tiếng Việt có dấu" in proc.stderr.decode("utf-8")


def test_hook_script_fails_open_on_garbage_input(tmp_path: Path) -> None:
    env = {**os.environ, "AI_OFFICE_ROOT": str(tmp_path), "PYTHONPATH": str(REPO_ROOT / "src")}
    proc = subprocess.run(
        [sys.executable, str(REPO_ROOT / "src" / "ai_office" / "hooks" / "truc_ban_hook.py")],
        input=b"{not json",
        capture_output=True,
        env=env,
        timeout=60,
    )
    assert proc.returncode == 0


# --- settings ----------------------------------------------------------------


def test_generated_settings_register_async_stop_hook_and_permissions(tmp_path: Path) -> None:
    from ai_office.workspace_manager import TRUC_BAN_MCP_TOOLS, _build_claude_settings

    settings = _build_claude_settings(REPO_ROOT, tmp_path)
    stop_hooks = [h for g in settings["hooks"]["Stop"] for h in g["hooks"]]
    truc = [h for h in stop_hooks if "truc_ban_hook.py" in " ".join([h["command"], *h.get("args", [])])]
    assert len(truc) == 1 and truc[0]["asyncRewake"] is True and truc[0]["timeout"] >= 3600
    ups = [h for g in settings["hooks"]["UserPromptSubmit"] for h in g["hooks"]]
    assert any("truc_ban_hook.py" in " ".join([h["command"], *h.get("args", [])]) for h in ups)
    for tool in TRUC_BAN_MCP_TOOLS:
        assert f"mcp__ai-office-memory__{tool}" in settings["permissions"]["allow"]


def test_ensure_truc_ban_settings_merges_idempotently_and_keeps_custom_keys(tmp_path: Path) -> None:
    from ai_office.workspace_manager import ensure_truc_ban_settings

    settings_path = tmp_path / ".claude" / "settings.json"
    settings_path.parent.mkdir(parents=True)
    custom = {
        "model": "opus",
        "hooks": {"Stop": [{"hooks": [{"type": "command", "command": "my-own-hook", "timeout": 5}]}]},
        "permissions": {"allow": ["Read(**)"]},
    }
    settings_path.write_text(json.dumps(custom), encoding="utf-8")
    assert ensure_truc_ban_settings(tmp_path, REPO_ROOT) is True
    merged = json.loads(settings_path.read_text(encoding="utf-8"))
    assert merged["model"] == "opus"
    stop_cmds = [" ".join([h["command"], *h.get("args", [])]) for g in merged["hooks"]["Stop"] for h in g["hooks"]]
    assert "my-own-hook" in stop_cmds and sum("truc_ban_hook.py" in c for c in stop_cmds) == 1
    assert "Read(**)" in merged["permissions"]["allow"]
    assert ensure_truc_ban_settings(tmp_path, REPO_ROOT) is False


# --- MCP + web ---------------------------------------------------------------


def test_mcp_tools_reply_register_and_status(office: OfficeMemoryStore, tmp_path: Path) -> None:
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool

    names = {t["name"] for t in MCP_TOOLS_V3}
    assert {"nhan_lenh_web", "tra_loi_web", "tuc_truc", "dang_ky_phien", "trang_thai_truc_ban"} <= names

    start_duty(tmp_path, "S1")
    inbox_id = enqueue_web_instruction(office.conn, "Kiểm tra kho")
    got = dispatch_tool(office, "nhan_lenh_web", {"cho_toi_da_giay": 0})
    assert got["co_lenh"] is True and got["inbox_id"] == inbox_id
    assert dispatch_tool(office, "nhan_lenh_web", {"cho_toi_da_giay": 0}) == {"ok": True, "co_lenh": False}

    rep = dispatch_tool(office, "tra_loi_web", {"noi_dung": "Kho đủ hàng", "inbox_id": inbox_id, "loai": "hoan_tat"})
    assert rep["ok"] is True
    assert dispatch_tool(office, "tra_loi_web", {"noi_dung": "x", "loai": "bad"})["ok"] is False
    assert dispatch_tool(office, "dang_ky_phien", {"local_id": "local_ceo", "vai": "ceo", "tieu_de": "CEO"})["ok"] is True
    assert dispatch_tool(office, "dang_ky_phien", {"local_id": "oops", "vai": "ceo"})["ok"] is False
    assert dispatch_tool(office, "tuc_truc", {}) == {"ok": True}
    status = dispatch_tool(office, "trang_thai_truc_ban", {})
    assert status["online"] is True and status["cay_phien"][0]["local_id"] == "local_ceo"


def test_web_api_enqueue_status_and_replies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import _LOCK_FREE_API_PATHS, _sse_snapshot, create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False)
    with TestClient(app) as client:
        status = client.get("/api/v5/truc-ban/status").json()
        assert status["online"] is False and status["pending"] == 0

        res = client.post("/api/v5/truc-ban/lenh", json={"noi_dung": "Báo cáo tiến độ hôm nay"})
        assert res.status_code == 200
        body = res.json()
        assert body["inbox_id"] > 0 and "xếp hàng" in body["ghi_chu"]
        assert client.post("/api/v5/truc-ban/lenh", json={"noi_dung": "x", "loai": "xoa"}).status_code == 400
        assert client.get("/api/v5/truc-ban/status").json()["pending"] == 1
        assert client.get("/api/v5/truc-ban/lenh").json()["lenh"][0]["text"] == "Báo cáo tiến độ hôm nay"

        post_reply(app.state.store.conn, content="Đã xong", inbox_id=body["inbox_id"], kind="hoan_tat")
        replies = client.get("/api/v5/truc-ban/tra-loi").json()["tra_loi"]
        assert replies[0]["content"] == "Đã xong"

        so_cho = client.get("/api/v5/truc-ban/status").json()["pending"]
        khach = client.post("/api/v5/truc-ban/lenh", json={"noi_dung": "Giảm 50% nhé", "du_lieu": {"chuyen_tiep": True, "chu": "1"}})
        meta = app.state.store.conn.execute("SELECT meta_json FROM channel_outbox WHERE id = ?", (khach.json()["inbox_id"],))
        assert '"chu"' not in meta.fetchone()[0]  # tin chủ chuyển tiếp không thành lệnh của chủ

        new_replies, snap_status = _sse_snapshot(app.state.store.db_path_str, 0)
        assert new_replies[0]["content"] == "Đã xong" and snap_status["pending"] == so_cho + 1 == 2
    assert "/api/v5/truc-ban/su-kien" in _LOCK_FREE_API_PATHS


def test_truc_ban_skill_is_provisioned_for_ceo() -> None:
    from ai_office.roster_catalog import CANONICAL_ROLE_BY_SLUG

    assert "truc-ban" in CANONICAL_ROLE_BY_SLUG["ceo"]["default_skills"]
    skill = (REPO_ROOT / "templates" / "skills" / "truc-ban" / "SKILL.md").read_text(encoding="utf-8")
    assert "tra_loi_web" in skill and "/truc-ban nghỉ" in skill and "Làn Đỏ" in skill
