# python 3.12 / tests/test_15_crm_questions_and_channel.py / pytest
from __future__ import annotations

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import threading
import time
import unicodedata
from typing import Any

import pytest

from ai_office.hooks.office_hook import (
    handle_ask_user_question_pre_tool,
    process_hook_event,
)
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.workspace_manager import _build_claude_settings

# The loopback server and the tests' "web" threads share one SQLite connection; the real server serializes
# /api/ requests with its own lock, so do the same here (an unlocked race made these tests flaky).
_DB_LOCK = threading.Lock()


def _start_loopback_question_server(ops: OfficeOperationsEngine) -> tuple[ThreadingHTTPServer, str]:
    class _Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: Any) -> None:  # noqa: A002
            return

        def _send_json(self, code: int, payload: dict[str, Any]) -> None:
            raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)

        def do_POST(self) -> None:  # noqa: N802
            with _DB_LOCK:
                self._post()

        def do_GET(self) -> None:  # noqa: N802
            with _DB_LOCK:
                self._get()

        def _post(self) -> None:
            length = int(self.headers.get("Content-Length", "0"))
            body = json.loads(self.rfile.read(length).decode("utf-8")) if length else {}
            if self.path == "/api/v4/questions/enqueue":
                q = ops.enqueue_question(
                    session_id=str(body.get("session_id") or "default"),
                    role_slug=str(body.get("role_slug") or "ceo"),
                    role_title=str(body.get("role_title") or "CEO"),
                    questions=list(body.get("questions") or []),
                )
                self._send_json(200, {"ok": True, "question": q})
                return
            prefix, suffix = "/api/v4/questions/", "/answer"
            if self.path.startswith(prefix) and self.path.endswith(suffix):
                qid = self.path[len(prefix) : -len(suffix)]
                q = ops.resolve_question(qid, action=str(body.get("action") or ""), answers=body.get("answers") or {})
                self._send_json(200, {"ok": True, "question": q})
                return
            self._send_json(404, {"ok": False})

        def _get(self) -> None:
            prefix = "/api/v4/questions/"
            if self.path.startswith(prefix):
                qid = self.path[len(prefix) :].split("?", 1)[0]  # the hook adds `?cho=1` while it waits
                q = ops.get_question(qid)
                if q is None:
                    self._send_json(404, {"ok": False})
                else:
                    self._send_json(200, {"ok": True, "question": q})
                return
            self._send_json(404, {"ok": False})

    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Handler)
    port = srv.server_address[1]
    t = threading.Thread(target=srv.serve_forever, daemon=True)
    t.start()
    return srv, f"http://127.0.0.1:{port}"


def test_office_questions_store_lifecycle_and_nfc(tmp_path: Path) -> None:
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        nfd_q = unicodedata.normalize("NFD", "Chốt ngành hàng chính nào?")
        enq = ops.enqueue_question(
            session_id="sess-alpha",
            role_slug="leader",
            role_title="Trưởng phòng Chiến lược",
            questions=[
                {
                    "question": nfd_q,
                    "header": "Ngành",
                    "options": [
                        {"label": "Ăn uống (Đề xuất)", "description": "F&B quán & chuỗi"},
                        {"label": "Bán hàng online", "description": "TMĐT đa kênh"},
                    ],
                    "multiSelect": False,
                }
            ],
        )
        qid = enq["question_id"]
        assert enq["status"] == "pending"
        assert unicodedata.is_normalized("NFC", enq["questions"][0]["question"])

        pending = ops.list_questions(status="pending")
        assert len(pending) == 1
        assert pending[0]["question_id"] == qid

        nfd_ans = unicodedata.normalize("NFD", "Chuỗi cà phê đặc sản")
        resolved = ops.resolve_question(
            qid,
            action="answer",
            answers={nfd_q: nfd_ans},
        )
        assert resolved["status"] == "answered"
        expected_key = unicodedata.normalize("NFC", nfd_q)
        expected_val = unicodedata.normalize("NFC", nfd_ans)
        assert resolved["answers"] == {expected_key: expected_val}
        assert ops.list_questions(status="pending") == []
    finally:
        store.close()


def test_claude_settings_registers_ask_user_question_pre_tool_hook(tmp_path: Path) -> None:
    settings = _build_claude_settings(tmp_path / "engine", tmp_path / "ws")
    pre_entries = settings["hooks"]["PreToolUse"]
    matchers = {entry.get("matcher"): entry for entry in pre_entries}
    assert "Agent|Task" in matchers
    assert "AskUserQuestion" in matchers
    assert matchers["AskUserQuestion"]["hooks"][0]["timeout"] == 600


def test_ask_user_question_hook_returns_updated_input_answers(tmp_path: Path) -> None:
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    srv, core_url = _start_loopback_question_server(ops)
    try:
        q_payload: dict[str, Any] = {
            "hook_event_name": "PreToolUse",
            "session_id": "sess-01",
            "tool_name": "AskUserQuestion",
            "tool_input": {
                "questions": [
                    {
                        "question": "Duyệt kế hoạch tuần này chứ?",
                        "header": "Duyệt KH",
                        "options": [
                            {"label": "Duyệt kế hoạch (Đề xuất)", "description": "Chia phiếu ngay"},
                            {"label": "Sửa", "description": "Chỉnh lại"},
                        ],
                        "multiSelect": False,
                    }
                ]
            },
        }

        def _answer_from_web() -> None:
            for _ in range(40):
                with _DB_LOCK:
                    pending = ops.list_questions(status="pending")
                if pending:
                    with _DB_LOCK:
                        ops.resolve_question(
                            pending[0]["question_id"],
                            action="answer",
                            answers={"Duyệt kế hoạch tuần này chứ?": "Duyệt kế hoạch (Đề xuất)"},
                        )
                    return
                time.sleep(0.03)

        worker = threading.Thread(target=_answer_from_web, daemon=True)
        worker.start()

        out = process_hook_event(q_payload, tmp_path, core_url=core_url)
        worker.join(timeout=2.0)
        assert out is not None
        hook_out = out["hookSpecificOutput"]
        assert hook_out["hookEventName"] == "PreToolUse"
        assert hook_out["permissionDecision"] == "allow"
        assert hook_out["updatedInput"]["questions"] == q_payload["tool_input"]["questions"]
        assert hook_out["updatedInput"]["answers"] == {
            "Duyệt kế hoạch tuần này chứ?": "Duyệt kế hoạch (Đề xuất)"
        }
    finally:
        srv.shutdown()
        store.close()


def test_ask_user_question_hook_delegates_to_claude_when_skipped(tmp_path: Path) -> None:
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    srv, core_url = _start_loopback_question_server(ops)
    try:
        q_payload: dict[str, Any] = {
            "hook_event_name": "PreToolUse",
            "session_id": "sess-02",
            "tool_name": "AskUserQuestion",
            "tool_input": {
                "questions": [
                    {
                        "question": "Chọn giọng đọc video?",
                        "header": "Giọng",
                        "options": [{"label": "Miền Nam (Đề xuất)"}, {"label": "Miền Bắc"}],
                        "multiSelect": False,
                    }
                ]
            },
        }

        def _delegate_from_web() -> None:
            for _ in range(40):
                with _DB_LOCK:
                    pending = ops.list_questions(status="pending")
                    if pending:
                        ops.resolve_question(pending[0]["question_id"], action="delegate_to_claude")
                        return
                time.sleep(0.03)

        threading.Thread(target=_delegate_from_web, daemon=True).start()
        out = handle_ask_user_question_pre_tool(
            q_payload,
            tmp_path,
            tmp_path / ".claude" / "state",
            core_url=core_url,
            poll_interval_sec=0.05,
            max_wait_sec=3.0,
        )
        assert out is None
        # "Trả lời trên Claude" really reached the hook (not a timeout): the question stays delegated, not expired.
        assert len(ops.list_questions(status="delegate_to_claude")) == 1
    finally:
        srv.shutdown()
        store.close()


def _two_questions() -> dict[str, Any]:
    return {
        "hook_event_name": "PreToolUse",
        "session_id": "sess-03",
        "tool_name": "AskUserQuestion",
        "tool_input": {
            "questions": [
                {
                    "question": "Mở Phòng Kinh doanh không?",
                    "header": "Phòng KD",
                    "options": [{"label": "Giữ, mở (Đề xuất)"}, {"label": "Không"}],
                    "multiSelect": False,
                },
                {
                    "question": "Nguồn quét nào?",
                    "header": "Nguồn",
                    "options": [{"label": "Từ khoá"}, {"label": "Nhóm Facebook"}],
                    "multiSelect": False,
                },
            ]
        },
    }


def test_decide_yourself_on_web_answers_for_the_owner(tmp_path: Path) -> None:
    """2026-12-06: "Giao quyền Claude tự quyết" opened Claude Desktop's own question box, which waited for the
    owner again. Now the hook answers each question with the hand-over, and Claude reports back on the web."""
    from ai_office.hooks.office_hook import DECIDE_YOURSELF_ANSWER

    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    srv, core_url = _start_loopback_question_server(ops)
    try:
        def _decide_from_web() -> None:
            for _ in range(60):
                with _DB_LOCK:
                    pending = ops.list_questions(status="pending")
                    if pending:
                        ops.resolve_question(pending[0]["question_id"], action="claude_tu_quyet")
                        return
                time.sleep(0.03)

        threading.Thread(target=_decide_from_web, daemon=True).start()
        payload = _two_questions()
        out = handle_ask_user_question_pre_tool(
            payload, tmp_path, tmp_path / ".claude" / "state", core_url=core_url, poll_interval_sec=0.05, max_wait_sec=3.0
        )
        assert out is not None
        hook_out = out["hookSpecificOutput"]
        assert hook_out["permissionDecision"] == "allow"
        assert hook_out["updatedInput"]["questions"] == payload["tool_input"]["questions"]
        assert hook_out["updatedInput"]["answers"] == {
            "Mở Phòng Kinh doanh không?": DECIDE_YOURSELF_ANSWER,
            "Nguồn quét nào?": DECIDE_YOURSELF_ANSWER,
        }
        assert "tra_loi_web" in DECIDE_YOURSELF_ANSWER and "Làn Đỏ" in DECIDE_YOURSELF_ANSWER
        assert unicodedata.is_normalized("NFC", DECIDE_YOURSELF_ANSWER)
    finally:
        srv.shutdown()
        store.close()


def test_hook_timeout_takes_the_question_off_the_web(tmp_path: Path) -> None:
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    srv, core_url = _start_loopback_question_server(ops)
    try:
        out = handle_ask_user_question_pre_tool(
            _two_questions(), tmp_path, tmp_path / ".claude" / "state", core_url=core_url,
            poll_interval_sec=0.05, max_wait_sec=0.3,
        )
        assert out is None
        assert ops.list_questions(status="pending") == []
        assert [q["status"] for q in ops.list_questions(status="het_han")] == ["het_han"]
    finally:
        srv.shutdown()
        store.close()


def test_expiry_never_overrides_an_answer(tmp_path: Path) -> None:
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        q = ops.enqueue_question(session_id="s", role_slug="ceo", role_title="CEO", questions=_two_questions()["tool_input"]["questions"])
        ops.resolve_question(q["question_id"], action="answer", answers={"Nguồn quét nào?": "Từ khoá"})
        after = ops.resolve_question(q["question_id"], action="het_han")
        assert after["status"] == "answered"
        assert after["answers"] == {"Nguồn quét nào?": "Từ khoá"}
        with pytest.raises(ValueError):
            ops.resolve_question(q["question_id"], action="lam-bua")
    finally:
        store.close()


def test_question_status_names_match_between_hook_and_store() -> None:
    from ai_office.hooks import office_hook
    from ai_office import office_ops

    assert office_hook.QUESTION_DECIDE_YOURSELF == office_ops.QUESTION_DECIDE_YOURSELF
    assert office_hook.QUESTION_EXPIRED == office_ops.QUESTION_EXPIRED
    assert {office_hook.QUESTION_DECIDE_YOURSELF, office_hook.QUESTION_EXPIRED} <= office_ops.QUESTION_ACTIONS


def test_ask_user_question_hook_fails_open_fast_when_core_offline(tmp_path: Path) -> None:
    # Bind and immediately close an ephemeral socket to guarantee a closed loopback port
    import socket

    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.bind(("127.0.0.1", 0))
        closed_port = sock.getsockname()[1]

    t0 = time.monotonic()
    out = handle_ask_user_question_pre_tool(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "s1",
            "tool_name": "AskUserQuestion",
            "tool_input": {
                "questions": [
                    {
                        "question": "Q?",
                        "header": "H",
                        "options": [{"label": "A"}, {"label": "B"}],
                        "multiSelect": False,
                    }
                ]
            },
        },
        tmp_path,
        tmp_path / ".claude" / "state",
        core_url=f"http://127.0.0.1:{closed_port}",
    )
    elapsed = time.monotonic() - t0
    assert out is None
    assert elapsed < 3.0  # nhanh là không ngồi chờ câu trả lời; máy bận thì nửa giây vẫn có thể lố


# ── Task 2 Tests: FastAPI Question/Onboarding/Wiki APIs & MCP claude/channel Outbox ──


def test_mcp_channel_outbox_waits_for_init_and_sanitizes_meta_keys(tmp_path: Path) -> None:
    import io
    import re
    from ai_office.channel_outbox import ChannelOutboxPoller, enqueue_channel_notification

    store = OfficeMemoryStore(
        db_path=tmp_path / ".memory" / "office_brain.db",
        office_root=tmp_path,
        enable_neural=False,
    )
    try:
        outbox_id = enqueue_channel_notification(
            store.conn,
            event_kind="goal_submitted",
            content_text="[WEB-CRM] Mục tiêu mới #261202-01",
            meta={"ticket-code": "261202-01", "sender.role!": "owner_web_crm"},
        )
        assert outbox_id >= 1

        buf = io.StringIO()
        poller = ChannelOutboxPoller(db_path=tmp_path / ".memory" / "office_brain.db", stdout_stream=buf)
        assert poller.drain_once() == 0

        poller.mark_initialized()
        assert poller.drain_once() == 0

        poller.bind_department("content")
        assert poller.drain_once() == 0

        poller.bind_department("executive")
        assert poller.drain_once() == 1
        assert poller.drain_once() == 0

        msg = json.loads(buf.getvalue().strip())
        assert msg["jsonrpc"] == "2.0"
        assert msg["method"] == "notifications/claude/channel"
        assert msg["params"]["content"] == "[WEB-CRM] Mục tiêu mới #261202-01"
        meta = msg["params"]["meta"]
        for key in meta:
            assert re.fullmatch(r"^[A-Za-z0-9_]+$", key), f"Invalid meta key: {key}"
        assert meta["ticket_code"] == "261202-01"
        assert meta["sender_role"] == "owner_web_crm"
        assert meta["event_kind"] == "goal_submitted"
    finally:
        store.close()


def test_mcp_stdio_server_advertises_claude_channel_and_emits_notification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import io
    from ai_office.channel_outbox import enqueue_channel_notification
    from ai_office import mcp_server

    store = OfficeMemoryStore(
        db_path=tmp_path / ".memory" / "office_brain.db",
        office_root=tmp_path,
        enable_neural=False,
    )
    try:
        enqueue_channel_notification(
            store.conn,
            event_kind="decision_verdict",
            content_text="[WEB-CRM] Chủ đã DUYỆT DEC-001",
            meta={"decision_id": "DEC-001"},
        )
        stdin_lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "office_brief", "arguments": {"department": "executive"}},
                }
            ),
        ]
        fake_in = io.StringIO("\n".join(stdin_lines) + "\n")
        fake_out = io.StringIO()
        monkeypatch.setattr("sys.stdin", fake_in)
        monkeypatch.setattr("sys.stdout", fake_out)
        monkeypatch.setenv("AI_OFFICE_CHANNEL_PUSH", "1")

        mcp_server.run_stdio_server(store=store, enable_background_poller=False)

        out_msgs = [json.loads(line) for line in fake_out.getvalue().splitlines() if line.strip()]
        init_resp = next(m for m in out_msgs if m.get("id") == 1)
        assert "claude/channel" in init_resp["result"]["capabilities"]["experimental"]
        channel_msgs = [m for m in out_msgs if m.get("method") == "notifications/claude/channel"]
        assert len(channel_msgs) == 1
        assert channel_msgs[0]["params"]["meta"]["decision_id"] == "DEC-001"
    finally:
        store.close()


def test_mcp_stdio_server_keeps_queue_when_channel_push_disabled(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Claude Desktop sessions have no `--channels`: pushing would mark rows delivered and lose them."""
    import io
    from ai_office.channel_outbox import enqueue_channel_notification
    from ai_office import mcp_server

    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        enqueue_channel_notification(store.conn, event_kind="decision_verdict", content_text="[WEB-CRM] DUYỆT DEC-002")
        stdin_lines = [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}),
            json.dumps({"jsonrpc": "2.0", "method": "notifications/initialized"}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {"name": "office_brief", "arguments": {"department": "executive"}},
                }
            ),
        ]
        fake_out = io.StringIO()
        monkeypatch.setattr("sys.stdin", io.StringIO("\n".join(stdin_lines) + "\n"))
        monkeypatch.setattr("sys.stdout", fake_out)
        monkeypatch.delenv("AI_OFFICE_CHANNEL_PUSH", raising=False)

        mcp_server.run_stdio_server(store=store, enable_background_poller=False)

        assert "notifications/claude/channel\"" not in fake_out.getvalue()
        pending = store.conn.execute("SELECT COUNT(*) FROM channel_outbox WHERE delivered_at IS NULL").fetchone()[0]
        assert pending == 1
    finally:
        store.close()


def test_wiki_page_endpoint_blocks_path_traversal_and_reads_canonical_page(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    (tmp_path / "wiki").mkdir(parents=True, exist_ok=True)
    (tmp_path / "CLAUDE.md").write_text("# Secret Root Rule\n", encoding="utf-8")
    (tmp_path / "wiki" / "ho-so-doanh-nghiep.md").write_text(
        "# Hồ sơ doanh nghiệp\n\n- Chủ trang (`owner_role`): `ceo`\n- Trạng thái: CHƯA DUYỆT\n\nNội dung thử nghiệm.\n",
        encoding="utf-8",
    )

    app = create_app(office_root=tmp_path, seed_if_empty=False, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        for bad_name in ("../CLAUDE.md", "..\\CLAUDE.md", "wiki/../CLAUDE.md", "khong-ton-tai.md"):
            resp_bad = client.get("/api/v4/wiki/page", params={"name": bad_name})
            assert resp_bad.status_code == 400

        resp_ok = client.get("/api/v4/wiki/page", params={"name": "ho-so-doanh-nghiep.md"})
        assert resp_ok.status_code == 200
        body = resp_ok.json()
        assert body["ok"] is True
        assert body["page_name"] == "ho-so-doanh-nghiep.md"
        assert "Nội dung thử nghiệm." in body["content"]


def test_fastapi_questions_onboarding_and_channel_outbox_e2e(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    (tmp_path / "wiki").mkdir(parents=True, exist_ok=True)
    (tmp_path / "ops").mkdir(parents=True, exist_ok=True)
    (tmp_path / "ops" / "so-phien.md").write_text(
        f"# SỔ PHIÊN\n\nThương hiệu: TestCo · Thư mục: {tmp_path.resolve()}\n\n## Phiên đang hoạt động\n\n| Vai | Tên | Địa chỉ | Trạng thái |\n|---|---|---|---|\n| `ceo` | `CEO` | `local_test_ceo` | `active` |\n",
        encoding="utf-8",
    )

    app = create_app(office_root=tmp_path, seed_if_empty=False, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        enq = client.post(
            "/api/v4/questions/enqueue",
            json={
                "session_id": "s-cowork-1",
                "role_slug": "ceo",
                "role_title": "CEO",
                "questions": [
                    {
                        "question": "Bật thêm vai nào?",
                        "header": "Đội hình",
                        "options": [
                            {"label": "Sale & CSKH (Đề xuất)", "description": "Chốt inbox"},
                            {"label": "Chỉ dùng 6 vai lõi", "description": "Tinh gọn"},
                        ],
                        "multiSelect": False,
                    }
                ],
            },
        )
        assert enq.status_code == 200
        qid = enq.json()["question"]["question_id"]

        st = client.get("/api/v4/state").json()
        assert st["pending_questions_count"] == 1
        assert st["pending_questions"][0]["question_id"] == qid

        ans = client.post(
            f"/api/v4/questions/{qid}/answer",
            json={"action": "answer", "answers": {"Bật thêm vai nào?": "Sale & CSKH (Đề xuất)"}},
        )
        assert ans.status_code == 200
        assert ans.json()["question"]["status"] == "answered"
        assert client.get("/api/v4/questions/pending").json()["questions"] == []

        survey = client.post(
            "/api/v4/onboarding/brand-survey",
            json={
                "industry_template": "an-uong",
                "brand_name": "Cà Phê Mộc",
                "one_line_pitch": "Cà phê nguyên chất rang mộc giao tận văn phòng",
                "target_customer": "Nhân viên văn phòng 24-38 tuổi tại TP.HCM, hotline 0901234567",
                "main_products": "Gói 500g 165.000đ; Gói 1kg 310.000đ",
                "why_choose_us": "Rang mới mỗi sáng, đổi trả trong 7 ngày",
                "competitors": "Chuỗi cà phê pha sẵn quanh quận 1",
                "channels_and_budget": "Facebook, TikTok Shop · ngân sách 5.000.000đ/tháng",
                "goal_90_days": "Đạt 300 đơn lặp lại mỗi tháng",
                "taboo_and_rules": "Không cam kết chữa mất ngủ",
                "working_preferences": "Báo cáo 21:00, gói Claude Max",
                "enabled_modules": ["sale-cskh", "social"],
                "approve_wiki": True,
            },
        )
        assert survey.status_code == 200
        s_body = survey.json()
        assert s_body["ok"] is True
        assert s_body["wiki_approved"] is True
        ho_so_text = (tmp_path / "wiki" / "ho-so-doanh-nghiep.md").read_text(encoding="utf-8")
        assert "Cà Phê Mộc" in ho_so_text
        assert "0901234567" not in ho_so_text  # Raw phone number masked automatically

        goal_res = client.post(
            "/api/v4/goals/submit",
            json={
                "muc_tieu": "Ra 3 bài giới thiệu cà phê rang mộc",
                "han": "3 ngày",
                "ngan_sach_vnd": 0,
                "rang_buoc": "Đúng bộ nhận diện",
                "xong_khi": "Đạt >= 8/10 điểm chấm chéo",
                "can_toi_duyet": "Bài đăng cuối",
            },
        )
        assert goal_res.status_code == 200
        g_json = goal_res.json()
        assert "ceo_copy_command" in g_json and g_json["ceo_copy_command"]

        rows = app.state.store.conn.execute(
            "SELECT event_kind, content_text FROM channel_outbox ORDER BY id ASC"
        ).fetchall()
        kinds = [r["event_kind"] for r in rows]
        assert "wiki_approved" in kinds
        assert "goal_submitted" in kinds
