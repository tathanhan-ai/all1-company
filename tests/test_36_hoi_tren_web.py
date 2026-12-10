"""Câu hỏi của nhân sự AI trả lời được trọn trên web (docs/22, 2026-12-07).

* Hook hỏi trạng thái mà gặp một lần chậm hay lỗi thì chờ tiếp, không bỏ cuộc (trước đây câu trả lời trên web rơi mất).
* Máy chủ biết hook còn nghe không; câu không còn ai nghe thì gỡ khỏi web.
* Câu của CEO trực ban chờ lâu thì nằm lại trên web (`cho_web`); trả lời lúc nào thì tới CEO như lệnh web.
* Hộp "bước tiếp" cuối lượt của CEO (câu hỏi + nút) được chép lên web.
"""

from __future__ import annotations

import datetime as dt
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from ai_office.desktop_bridge import write_truc_ban_state
from ai_office.hooks.office_hook import (
    QUESTION_DEFERRED_REASON,
    WRAP_UP_HEADER,
    close_wrap_up_cards,
    handle_ask_user_question_pre_tool,
    mirror_wrap_up_to_web,
    wrap_up_question,
)
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.question_watch import (
    QUESTION_GET_PATH_RE,
    WATCH_STALE_S,
    QuestionWatch,
    deferred_answer_instruction,
)

_LOCK = threading.Lock()
QUESTIONS = [
    {
        "question": "Duyệt kế hoạch MT-261207-1?",
        "header": "MT-261207-1",
        "options": [{"label": "Duyệt (Đề xuất)"}, {"label": "Sửa"}],
        "multiSelect": False,
    },
    {
        "question": "Kênh đăng nào?",
        "header": "Kênh",
        "options": [{"label": "Fanpage"}, {"label": "TikTok"}, {"label": "Zalo OA"}],
        "multiSelect": True,
    },
]


def _server(ops: OfficeOperationsEngine, *, fail_first_polls: int = 0) -> tuple[ThreadingHTTPServer, str, dict[str, int]]:
    """A loopback stand-in for :8080. `fail_first_polls`: the first GETs answer 500, like a web busy or restarting."""
    seen = {"polls": 0, "cho": 0}

    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, *args: Any) -> None:
            return

        def _json(self, code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            with _LOCK:
                if self.path == "/api/v4/questions/enqueue":
                    q = ops.enqueue_question(
                        session_id=body["session_id"],
                        role_slug=body.get("role_slug") or "ceo",
                        role_title=body.get("role_title") or "CEO",
                        questions=body["questions"],
                    )
                    return self._json(200, {"ok": True, "question": q})
                qid = self.path.removeprefix("/api/v4/questions/").removesuffix("/answer")
                q = ops.resolve_question(qid, action=body.get("action", ""), answers=body.get("answers") or {})
                return self._json(200, {"ok": True, "question": q})

        def do_GET(self) -> None:  # noqa: N802
            path, _, query = self.path.partition("?")
            seen["polls"] += 1
            seen["cho"] += query == "cho=1"
            if seen["polls"] <= fail_first_polls:
                return self._json(500, {"ok": False})
            with _LOCK:
                q = ops.get_question(path.removeprefix("/api/v4/questions/"))
            return self._json(200, {"ok": True, "question": q}) if q else self._json(404, {"ok": False})

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv, f"http://127.0.0.1:{srv.server_address[1]}", seen


@pytest.fixture()
def ops(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    engine = OfficeOperationsEngine(store, roster_preset="modular_v5")
    yield engine
    store.close()


def _payload(session_id: str = "sid-ceo") -> dict[str, Any]:
    return {"hook_event_name": "PreToolUse", "session_id": session_id, "tool_name": "AskUserQuestion", "tool_input": {"questions": QUESTIONS}}


def _answer_when_pending(ops: OfficeOperationsEngine, answers: dict[str, str]) -> None:
    def run() -> None:
        for _ in range(200):
            with _LOCK:
                pending = ops.list_questions(status="pending")
                if pending:
                    ops.resolve_question(pending[0]["question_id"], action="answer", answers=answers)
                    return
            time.sleep(0.02)

    threading.Thread(target=run, daemon=True).start()


def test_hook_keeps_waiting_through_a_slow_or_failing_web(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    srv, url, seen = _server(ops, fail_first_polls=3)
    try:
        answers = {"Duyệt kế hoạch MT-261207-1?": "Duyệt (Đề xuất)", "Kênh đăng nào?": "Fanpage, Zalo OA"}
        _answer_when_pending(ops, answers)
        out = handle_ask_user_question_pre_tool(
            _payload(), tmp_path, tmp_path / ".claude" / "state", core_url=url, poll_interval_sec=0.05, max_wait_sec=10
        )
        assert out is not None, "three failed polls must not drop the owner's web answer"
        assert out["hookSpecificOutput"]["updatedInput"]["answers"] == answers  # multi-select answers pass through
        assert seen["cho"] >= 4  # every poll tells the web someone still waits
    finally:
        srv.shutdown()


def test_ceo_on_duty_leaves_an_unanswered_question_on_the_web(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    write_truc_ban_state(tmp_path, {"session_id": "sid-ceo"})
    srv, url, _ = _server(ops)
    try:
        out = handle_ask_user_question_pre_tool(
            _payload("sid-ceo"), tmp_path, tmp_path / ".claude" / "state", core_url=url, poll_interval_sec=0.05, max_wait_sec=0.3
        )
        hook_out = out["hookSpecificOutput"]
        assert hook_out["permissionDecision"] == "deny"  # no Claude Desktop box on the VPS
        q = ops.list_open_questions()[0]
        assert q["status"] == "cho_web"
        assert hook_out["permissionDecisionReason"] == QUESTION_DEFERRED_REASON.format(question_id=q["question_id"])

        # Another chat (not on duty) still falls back to Claude Desktop's own box.
        assert handle_ask_user_question_pre_tool(
            _payload("sid-phong"), tmp_path, tmp_path / ".claude" / "state", core_url=url, poll_interval_sec=0.05, max_wait_sec=0.3
        ) is None
        assert [x["status"] for x in ops.list_questions(status="het_han")] == ["het_han"]
    finally:
        srv.shutdown()


def test_watch_tells_who_still_listens() -> None:
    watch = QuestionWatch(started_at=0.0)
    q = {"question_id": "q-aaaaaaaaaaaa", "status": "pending", "created_at": "2026-12-07T01:40:00+00:00"}
    created = dt.datetime(2026, 12, 7, 1, 40, tzinfo=dt.timezone.utc).timestamp()
    assert watch.listening(q, now=created + 5)
    assert not watch.listening(q, now=created + WATCH_STALE_S + 1)
    watch.touch("q-aaaaaaaaaaaa", now=created + 100)
    assert watch.listening(q, now=created + 101)
    assert watch.listening({**q, "status": "cho_web"}, now=created + 9999)
    assert not watch.listening({**q, "status": "answered"}, now=created + 1)
    # A restart of the web gives every hook a fresh grace period before its question counts as abandoned.
    assert QuestionWatch(started_at=created + 500).listening(q, now=created + 510)
    assert QUESTION_GET_PATH_RE.match("/api/v4/questions/q-8e43c972f8c5")
    assert not QUESTION_GET_PATH_RE.match("/api/v4/questions/pending")


def test_deferred_answer_reads_as_an_instruction() -> None:
    q = {"question_id": "q-abc", "created_at": "2026-12-07T01:40:00+00:00", "questions": QUESTIONS}
    text = deferred_answer_instruction(q, "answer", {"Duyệt kế hoạch MT-261207-1?": "Sửa — Ghi chú: hạn 15/12", "Kênh đăng nào?": "Fanpage, TikTok"})
    assert text.startswith("Chủ trả lời trên web câu hỏi q-abc")
    assert "- Duyệt kế hoạch MT-261207-1?\n  → Sửa — Ghi chú: hạn 15/12" in text
    assert "→ Fanpage, TikTok" in text
    assert "Làn Đỏ" in deferred_answer_instruction(q, "claude_tu_quyet")
    assert "bỏ qua" in deferred_answer_instruction(q, "skip")


def test_wrap_up_box_becomes_a_web_question() -> None:
    q = wrap_up_question(
        {
            "recap": "Phiếu 261207-02 đang ở Nghiên cứu.",
            "ask": "Giao mục tiêu nội dung Fanpage cho đội ngay?",
            "actions": [{"label": "Giao mục tiêu ngay"}],
        }
    )
    assert q == {
        "question": "Phiếu 261207-02 đang ở Nghiên cứu. Giao mục tiêu nội dung Fanpage cho đội ngay?",
        "header": WRAP_UP_HEADER,
        "options": [{"label": "Giao mục tiêu ngay"}, {"label": "Chưa, để sau"}],
        "multiSelect": False,
    }
    assert wrap_up_question({"recap": "Xong.", "actions": [{"label": "Ok"}]}) is None  # nothing to decide
    assert wrap_up_question({"ask": "Đẩy lên?", "actions": []}) is None


def test_wrap_up_is_mirrored_only_for_the_duty_chat_and_closes_when_answered_in_desktop(
    tmp_path: Path, ops: OfficeOperationsEngine
) -> None:
    write_truc_ban_state(tmp_path, {"session_id": "sid-ceo"})
    srv, url, _ = _server(ops)
    box = {
        "hook_event_name": "PostToolUse",
        "tool_name": "mcp__ccd_turn__wrap_up",
        "tool_input": {"recap": "Đã duyệt 2 trang.", "ask": "Giao mục tiêu ngay?", "actions": [{"label": "Giao ngay"}, {"label": "Để sau"}]},
    }
    try:
        assert mirror_wrap_up_to_web({**box, "session_id": "sid-phong"}, tmp_path, core_url=url) is None
        first = mirror_wrap_up_to_web({**box, "session_id": "sid-ceo"}, tmp_path, core_url=url)
        second = mirror_wrap_up_to_web({**box, "session_id": "sid-ceo"}, tmp_path, core_url=url)
        assert first and second and first != second
        assert ops.get_question(first)["status"] == "het_han"  # a newer box replaces the older one
        assert ops.get_question(second)["status"] == "cho_web"
        assert ops.get_question(second)["questions"][0]["options"][0]["label"] == "Giao ngay"
        # The owner clicked the button in Claude Desktop: the web copy closes, nothing is delivered.
        assert close_wrap_up_cards(tmp_path, "sid-ceo", core_url=url) == 1
        assert ops.get_question(second)["status"] == "het_han"
    finally:
        srv.shutdown()


def _app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = init_company_workspace(
        slug="hw", display_name="HW", workspace_path=tmp_path / "hw", industry_template="b2b-dich-vu", engine_root=eng
    )
    return create_app(office_root=Path(ws["workspace_path"]), enable_neural=False, roster_preset="modular_v5")


def test_api_delivers_a_late_answer_to_the_ceo_and_drops_abandoned_questions(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    app = _app(tmp_path, monkeypatch)
    with TestClient(app) as client:
        enq = lambda sid: client.post(  # noqa: E731
            "/api/v4/questions/enqueue", json={"session_id": sid, "role_slug": "ceo", "role_title": "CEO", "questions": QUESTIONS}
        ).json()["question"]["question_id"]
        waiting, late, gone = enq("s1"), enq("s2"), enq("s3")

        assert client.get(f"/api/v4/questions/{waiting}?cho=1").json()["question"]["status"] == "pending"
        assert client.post(f"/api/v4/questions/{late}/answer", json={"action": "cho_web"}).json()["question"]["status"] == "cho_web"

        # Time passes: only the hook of `waiting` keeps polling; nobody listens for `gone` any more.
        watch = app.state.question_watch
        watch.started_at -= 3600
        now = time.time()
        monkeypatch.setattr("ai_office.question_watch.time.time", lambda: now + 3600)
        watch.touch(waiting, now=now + 3600)
        open_qs = {q["question_id"]: q for q in client.get("/api/v4/questions/pending").json()["questions"]}
        assert set(open_qs) == {waiting, late}
        assert open_qs[waiting]["nghe"] is True and open_qs[waiting]["cach_nhan"] == "hook"
        assert open_qs[late]["nghe"] is True and open_qs[late]["cach_nhan"] == "truc_ban"
        assert client.get(f"/api/v4/questions/{gone}").json()["question"]["status"] == "het_han"
        assert {q["question_id"] for q in client.get("/api/v4/state").json()["pending_questions"]} == {waiting, late}

        res = client.post(
            f"/api/v4/questions/{late}/answer",
            json={"action": "answer", "answers": {"Duyệt kế hoạch MT-261207-1?": "Duyệt (Đề xuất)", "Kênh đăng nào?": "Fanpage"}},
        ).json()
        assert res["question"]["status"] == "answered" and res["inbox_id"]
        chat = client.get("/api/v5/truc-ban/hoi-thoai").json()["tin"]
        assert chat[-1]["nguon"] == "chu" and "→ Duyệt (Đề xuất)" in chat[-1]["noi_dung"]

        # The hook's own answer path delivers nothing extra.
        res2 = client.post(f"/api/v4/questions/{waiting}/answer", json={"action": "answer", "answers": {}}).json()
        assert res2["inbox_id"] is None


# --- Hộp xin quyền của Claude Desktop lên web (PermissionRequest) ---------------------------------------

ENABLE_ROLE = {"command": 'ai-office --workspace "C:\\CongTyAI\\all1" enable-role san-xuat --model sonnet', "description": "bat vai san-xuat"}


def _permission(session_id: str = "sid-ceo", tool: str = "PowerShell", tool_input: dict | None = None) -> dict[str, Any]:
    return {"hook_event_name": "PermissionRequest", "session_id": session_id, "tool_name": tool, "tool_input": tool_input or ENABLE_ROLE}


def _decide_when_pending(ops: OfficeOperationsEngine, action: str, answer: str = "") -> None:
    def run() -> None:
        for _ in range(200):
            with _LOCK:
                pending = ops.list_questions(status="pending")
                if pending:
                    q = pending[0]
                    ops.resolve_question(q["question_id"], action=action, answers={q["questions"][0]["question"]: answer})
                    return
            time.sleep(0.02)

    threading.Thread(target=run, daemon=True).start()


def test_permission_question_shows_the_exact_command() -> None:
    from ai_office.hooks.office_hook import PERMISSION_HEADER, permission_question

    q = permission_question("PowerShell", ENABLE_ROLE, "CEO")
    title, detail = q["question"].split("\n", 1)
    assert title == "CEO xin chạy lệnh trên máy: bat vai san-xuat"
    assert detail == ENABLE_ROLE["command"]
    assert q["header"] == PERMISSION_HEADER and [o["label"] for o in q["options"]] == ["Cho phép một lần", "Từ chối"]
    assert permission_question("Write", {"file_path": "C:/x/a.md"}, "")["question"] == "Nhân sự AI xin ghi tệp\nC:/x/a.md"


def test_permission_answer_becomes_allow_or_deny() -> None:
    from ai_office.hooks.office_hook import permission_decision

    assert permission_decision("Cho phép một lần") == {"behavior": "allow"}
    assert permission_decision("Từ chối")["behavior"] == "deny"
    noted = permission_decision("Từ chối — Ghi chú: chờ tôi cài FFmpeg trước")
    assert noted["behavior"] == "deny" and "chờ tôi cài FFmpeg trước" in noted["message"]
    assert permission_decision("để mai")["behavior"] == "deny"  # a note alone is never an allow


def test_owner_allows_a_command_on_the_web(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    from ai_office.hooks.office_hook import handle_permission_request

    srv, url, seen = _server(ops)
    try:
        _decide_when_pending(ops, "answer", "Cho phép một lần")
        out = handle_permission_request(_permission(), tmp_path, core_url=url, poll_interval_sec=0.05, max_wait_sec=10)
        assert out == {
            "hookSpecificOutput": {
                "hookEventName": "PermissionRequest",
                "decision": {"behavior": "allow", "updatedInput": ENABLE_ROLE},
            }
        }
        assert seen["cho"] >= 1
        q = ops.list_questions(status="answered")[0]
        assert q["questions"][0]["header"] == "Xin quyền"
        assert q["questions"][0]["question"].startswith("Nhân sự AI xin chạy lệnh trên máy")  # chat not in the register
    finally:
        srv.shutdown()


def test_owner_refuses_or_leaves_it_to_desktop(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    from ai_office.hooks.office_hook import handle_permission_request

    srv, url, _ = _server(ops)
    try:
        _decide_when_pending(ops, "answer", "Từ chối — Ghi chú: để tôi tự làm")
        out = handle_permission_request(_permission(), tmp_path, core_url=url, poll_interval_sec=0.05, max_wait_sec=10)
        decision = out["hookSpecificOutput"]["decision"]
        assert decision["behavior"] == "deny" and "để tôi tự làm" in decision["message"]

        _decide_when_pending(ops, "delegate_to_claude")  # "Duyệt trong Claude Desktop"
        assert handle_permission_request(_permission(), tmp_path, core_url=url, poll_interval_sec=0.05, max_wait_sec=10) is None

        # Nobody answers in time: the app's own dialog, and the web stops offering the question.
        assert handle_permission_request(_permission(), tmp_path, core_url=url, poll_interval_sec=0.05, max_wait_sec=0.3) is None
        assert [q["status"] for q in ops.list_questions(status="het_han")] == ["het_han"]

        before = len(ops.list_questions(status=None))
        assert handle_permission_request(_permission(tool="AskUserQuestion"), tmp_path, core_url=url) is None
        assert len(ops.list_questions(status=None)) == before  # questions go to the web through PreToolUse
    finally:
        srv.shutdown()


@pytest.mark.parametrize(
    "path",
    [
        r"C:\CongTyAI\all1\.claude\agents\san-xuat.md",  # all1, 2026-12-08: 4 web allows, the app still refused
        "C:/CongTyAI/all1/.claude/settings.json",
        "C:/CongTyAI/all1/.mcp.json",
        "C:/CongTyAI/all1/.git/config",
        "C:/Users/x/.config/git/ignore",
    ],
)
def test_protected_paths_are_left_to_the_desktop_dialog(tmp_path: Path, ops: OfficeOperationsEngine, path: str) -> None:
    """Only Claude Desktop's own dialog can allow a write to a protected path: an allow from the hook is ignored
    and the app refuses without asking. The hook must not take the dialog's place."""
    from ai_office.hooks.office_hook import handle_permission_request

    srv, url, _ = _server(ops)
    try:
        out = handle_permission_request(
            _permission(tool="Edit", tool_input={"file_path": path, "old_string": "a", "new_string": "b"}),
            tmp_path, core_url=url, poll_interval_sec=0.05, max_wait_sec=2,
        )
        assert out is None
        assert ops.list_questions(status=None) == []  # nothing on the web: the red "waiting in Desktop" banner says it
        audit = (tmp_path / "ops" / "phien-tu-dong.jsonl").read_text(encoding="utf-8")
        assert '"permission_left_to_desktop"' in audit
    finally:
        srv.shutdown()


def test_ordinary_files_and_memory_notes_still_go_to_the_web() -> None:
    from ai_office.hooks.cho_chu import protected_write_path

    assert protected_write_path("Write", {"file_path": "C:/CongTyAI/all1/de-xuat/a.md"}) is None
    assert protected_write_path("Edit", {"file_path": "C:/CongTyAI/all1/.claude/agent-memory/san-xuat/ghi-nho.md"}) is None
    assert protected_write_path("Write", {"file_path": "C:/Users/x/.claude/projects/p/memory/a.md"}) is None
    assert protected_write_path("Bash", {"command": "echo x > .claude/a"}) is None  # only file tools here
    assert protected_write_path("Write", {"file_path": "C:/CongTyAI/all1/.claude/skills/x/SKILL.md"})


def test_owner_approves_a_plan_on_the_web(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    from ai_office.hooks.office_hook import handle_permission_request

    plan = {"plan": "1. Đọc phiếu 261207-03\n2. Dựng 3 video"}
    srv, url, _ = _server(ops)
    try:
        _decide_when_pending(ops, "answer", "Duyệt kế hoạch")
        out = handle_permission_request(_permission(tool="ExitPlanMode", tool_input=plan), tmp_path, core_url=url,
                                        poll_interval_sec=0.05, max_wait_sec=10)
        assert out["hookSpecificOutput"]["decision"] == {"behavior": "allow", "updatedInput": plan}
        q = ops.list_questions(status="answered")[0]["questions"][0]
        assert q["question"].endswith("Dựng 3 video") and q["options"][0]["label"] == "Duyệt kế hoạch"

        _decide_when_pending(ops, "answer", "Chưa duyệt, sửa lại — Ghi chú: thêm bước xem thử")
        out = handle_permission_request(_permission(tool="ExitPlanMode", tool_input=plan), tmp_path, core_url=url,
                                        poll_interval_sec=0.05, max_wait_sec=10)
        decision = out["hookSpecificOutput"]["decision"]
        assert decision["behavior"] == "deny" and "thêm bước xem thử" in decision["message"]
    finally:
        srv.shutdown()


def test_owner_fills_an_mcp_form_on_the_web(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    from ai_office.hooks.office_hook import handle_elicitation

    form = {
        "hook_event_name": "Elicitation",
        "session_id": "sid-ceo",
        "mcp_server_name": "all1-crm",
        "message": "Chọn kênh",
        "mode": "form",
        "requested_schema": {"type": "object", "properties": {"kenh": {"type": "string", "enum": ["fb", "tt"]}}, "required": ["kenh"]},
    }
    srv, url, _ = _server(ops)

    def answer_form() -> None:
        for _ in range(200):
            with _LOCK:
                pending = ops.list_questions(status="pending")
                if pending:
                    qs = pending[0]["questions"]
                    ops.resolve_question(pending[0]["question_id"], action="answer",
                                         answers={qs[0]["question"]: "Gửi thông tin", qs[1]["question"]: "tt"})
                    return
            time.sleep(0.02)

    try:
        threading.Thread(target=answer_form, daemon=True).start()
        out = handle_elicitation(form, tmp_path, core_url=url, poll_interval_sec=0.05, max_wait_sec=10)
        assert out == {"hookSpecificOutput": {"hookEventName": "Elicitation", "action": "accept", "content": {"kenh": "tt"}}}
        assert handle_elicitation({**form, "mode": "url", "url": "https://x"}, tmp_path, core_url=url) is None
    finally:
        srv.shutdown()


def test_permission_requests_are_routed_and_wired(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.hooks.office_hook import process_hook_event
    from ai_office.workspace_manager import PERMISSION_REQUEST_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    assert process_hook_event(_permission(), tmp_path) is None  # web off in tests: the app asks as before

    repo = Path(__file__).resolve().parents[1]
    built = _build_claude_settings(repo, tmp_path / "ws")
    group = built["hooks"]["PermissionRequest"][0]
    assert group["matcher"] == PERMISSION_REQUEST_MATCHER and group["hooks"][0]["timeout"] == 600

    ws = tmp_path / "cu"
    (ws / ".claude").mkdir(parents=True)
    old = {**built, "hooks": {k: v for k, v in built["hooks"].items() if k != "PermissionRequest"}}
    (ws / ".claude" / "settings.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    assert ensure_truc_ban_settings(ws, repo) is True
    after = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert [g["matcher"] for g in after["hooks"]["PermissionRequest"]] == [PERMISSION_REQUEST_MATCHER]
    assert ensure_truc_ban_settings(ws, repo) is False


# --- Đoạn chat thành viên hỏi chủ: câu lên web, câu trả lời đi qua CEO ---------------------------------------

SO_PHIEN = """# Sổ phiên

## Đoạn chat đang dùng

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | local_ceo-0001 | sid-ceo | theo gói | 2026-12-06 | ĐANG DÙNG |
| Sản xuất video | Phòng Hình ảnh và Video | `san-xuat` | local_sx-000002 | sid-sx | sonnet | 2026-12-07 | ĐANG DÙNG |
"""

MEMBER_BOX = {
    "hook_event_name": "PostToolUse",
    "tool_name": "mcp__ccd_turn__wrap_up",
    "tool_input": {
        "recap": "Chưa có công cụ chạy lệnh nên chưa dựng được file nào.",
        "ask": "Ai mở lại đoạn chat này với công cụ chạy lệnh?",
        "actions": [{"label": "CEO xử lý"}, {"label": "Tôi tự xử lý"}],
    },
}


def _register(root: Path) -> None:
    (root / "ops").mkdir(parents=True, exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(SO_PHIEN, encoding="utf-8")


def test_member_chat_box_goes_to_the_web_for_the_ceo_to_relay(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    _register(tmp_path)
    write_truc_ban_state(tmp_path, {"session_id": "sid-ceo"})
    srv, url, _ = _server(ops)
    try:
        qid = mirror_wrap_up_to_web({**MEMBER_BOX, "session_id": "sid-sx"}, tmp_path, core_url=url)
        q = ops.get_question(qid)
        assert q["status"] == "cho_web" and q["role_slug"] == "san-xuat"
        assert q["questions"][0]["question"].endswith("Ai mở lại đoạn chat này với công cụ chạy lệnh?")
        assert mirror_wrap_up_to_web({**MEMBER_BOX, "session_id": "sid-la"}, tmp_path, core_url=url) is None  # not in the register
        write_truc_ban_state(tmp_path, {"session_id": "sid-khac"})
        assert mirror_wrap_up_to_web({**MEMBER_BOX, "session_id": "sid-ceo"}, tmp_path, core_url=url) is None  # CEO off duty
    finally:
        srv.shutdown()


def test_member_chat_question_waits_on_the_web_instead_of_the_desktop_box(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    from ai_office.hooks.office_hook import QUESTION_RELAYED_REASON

    _register(tmp_path)
    srv, url, _ = _server(ops)
    try:
        out = handle_ask_user_question_pre_tool(
            _payload("sid-sx"), tmp_path, tmp_path / ".claude" / "state", core_url=url, poll_interval_sec=0.05, max_wait_sec=0.3
        )
        q = ops.list_open_questions()[0]
        assert q["status"] == "cho_web" and q["role_slug"] == "san-xuat" and q["role_title"] == "Sản xuất video"
        assert out["hookSpecificOutput"]["permissionDecisionReason"] == QUESTION_RELAYED_REASON.format(question_id=q["question_id"])
    finally:
        srv.shutdown()


def test_relay_instruction_names_the_chat_and_its_address() -> None:
    q = {"question_id": "q-abc", "created_at": "2026-12-07T03:10:00+00:00",
         "questions": [{"question": "Ai mở lại đoạn chat này với công cụ chạy lệnh?", "header": "Bước tiếp"}]}
    relay = {"ten": "Sản xuất video", "local_id": "local_sx-000002"}
    text = deferred_answer_instruction(q, "answer", {"Ai mở lại đoạn chat này với công cụ chạy lệnh?": "CEO xử lý"}, relay=relay)
    assert text.startswith("Đoạn chat Sản xuất video hỏi chủ")
    assert "→ CEO xử lý" in text and "SendMessage (to: local_sx-000002)" in text and "làm rõ" in text
    decided = deferred_answer_instruction(q, "claude_tu_quyet", relay=relay)
    assert "Chủ giao CEO xử lý" in decided and "Làn Đỏ" in decided and "local_sx-000002" in decided


def test_api_sends_a_member_answer_straight_to_that_role(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """10/12/2026: câu trả lời cho câu hỏi của một vai đi thẳng vào hàng đánh thức của vai đó, không vào đoạn chat CEO."""
    app = _app(tmp_path, monkeypatch)
    root = Path(app.state.office_root)
    _register(root)
    with TestClient(app) as client:
        qid = client.post(
            "/api/v4/questions/enqueue",
            json={"session_id": "sid-sx", "role_slug": "san-xuat", "role_title": "Sản xuất video",
                  "questions": [{"question": "Ai mở lại đoạn chat này?", "header": "Bước tiếp",
                                 "options": [{"label": "CEO xử lý"}, {"label": "Tôi tự xử lý"}]}]},
        ).json()["question"]["question_id"]
        client.post(f"/api/v4/questions/{qid}/answer", json={"action": "cho_web"})
        assert client.get("/api/v4/questions/pending").json()["questions"][0]["cach_nhan"] == "truc_ban"
        res = client.post(f"/api/v4/questions/{qid}/answer", json={"action": "answer", "answers": {"Ai mở lại đoạn chat này?": "CEO xử lý"}}).json()
        assert res["inbox_id"]
        conn = app.state.store.conn
        row = conn.execute("SELECT vai, ly_do, noi_dung FROM danh_thuc ORDER BY id DESC LIMIT 1").fetchone()
        assert row["vai"] == "san-xuat" and row["ly_do"] == "binh_luan_chu"
        assert "CEO xử lý" in row["noi_dung"] and f"inbox_id={res['inbox_id']}" in row["noi_dung"]
        assert "SendMessage" not in row["noi_dung"]
        hang = conn.execute(
            "SELECT target_role, delivered_at FROM channel_outbox WHERE id = ?", (res["inbox_id"],)
        ).fetchone()
        assert hang["target_role"] == "san-xuat" and hang["delivered_at"]  # Trực ban không nhận lệnh này


def test_settings_copy_the_end_of_turn_box_and_upgrade_adds_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.workspace_manager import WRAP_UP_TOOL_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    repo = Path(__file__).resolve().parents[1]
    built = _build_claude_settings(repo, tmp_path / "ws")
    assert WRAP_UP_TOOL_MATCHER in [g.get("matcher") for g in built["hooks"]["PostToolUse"]]

    ws = tmp_path / "cu"
    (ws / ".claude").mkdir(parents=True)
    old = dict(built)
    old["hooks"] = {**built["hooks"], "PostToolUse": [g for g in built["hooks"]["PostToolUse"] if g.get("matcher") != WRAP_UP_TOOL_MATCHER]}
    (ws / ".claude" / "settings.json").write_text(json.dumps(old, ensure_ascii=False), encoding="utf-8")
    assert ensure_truc_ban_settings(ws, repo) is True
    after = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert WRAP_UP_TOOL_MATCHER in [g.get("matcher") for g in after["hooks"]["PostToolUse"]]
