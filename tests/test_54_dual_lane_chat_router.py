"""Kiểm thử kho luồng chat (chat_router phần lưu trữ)."""
from __future__ import annotations

import sqlite3
import unicodedata
from pathlib import Path

import pytest

from ai_office import chat_router as cr
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine


@pytest.fixture()
def conn(tmp_path: Path):
    c = sqlite3.connect(tmp_path / "b.db")
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    cr.ensure_chat_schema(c)
    yield c
    c.close()


@pytest.fixture()
def real_task(tmp_path: Path):
    """Tạo phiếu thật trong một DB riêng, trả (conn, task)."""
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    ops.submit_six_line_goal(
        muc_tieu="Ra 3 video ngắn thử nghiệm",
        han="3 ngày",
        ngan_sach_vnd=500_000,
        rang_buoc="Không hứa thu nhập",
        xong_khi="Đạt 8/10",
        can_toi_duyet="Kịch bản cuối",
        preset_type="core_6_video_chain",
    )
    store.conn.row_factory = sqlite3.Row
    cr.ensure_chat_schema(store.conn)
    row = store.conn.execute("SELECT task_code, title, assignee_slug FROM office_tasks").fetchone()
    assert row is not None
    yield store.conn, dict(row)
    store.conn.close()


def test_schema_idempotent(conn):
    cr.ensure_chat_schema(conn)
    cr.ensure_chat_schema(conn)
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    assert {"chat_threads", "chat_messages", "chat_inbox_links"} <= names
    assert "idx_chat_messages_thread" in names


def test_parse_thread_key():
    assert cr.parse_thread_key("agent:noi-dung") == ("agent", "noi-dung")
    assert cr.parse_thread_key("issue:T-01.2") == ("issue", "T-01.2")
    for bad in ["agent:", "agent:../x", "agent:CEO", "issue:A B", "foo:bar", "",
                "agent:ceo\n", "issue:T1\n"]:
        with pytest.raises(ValueError):
            cr.parse_thread_key(bad)


def test_issue_thread_takes_assignee_and_title(real_task):
    conn, task = real_task
    th = cr.ensure_thread(conn, f"issue:{task['task_code']}")
    assert th["role_slug"] == task["assignee_slug"]
    assert th["title"] == task["title"]
    assert th["task_code"] == task["task_code"]
    ghost = cr.ensure_thread(conn, "issue:KHONG-CO")
    assert ghost["role_slug"] == "ceo"
    assert ghost["title"] == "KHONG-CO"
    ag = cr.ensure_thread(conn, "agent:noi-dung")
    assert ag["role_slug"] == "noi-dung" and ag["title"] == "noi-dung"


def test_add_message_nfc_and_redacts_secret(conn):
    content = unicodedata.normalize("NFD", "Tiếng Việt") + " sk-ant-oat01-" + "a" * 30
    mid = cr.add_message(
        conn, "agent:ceo", sender_type="agent", sender_slug="ceo",
        content=content, meta={"input": "sk-ant-api03-" + "b" * 30},
    )
    msg = cr.list_messages(conn, "agent:ceo")["messages"][0]
    assert msg["id"] == mid
    assert unicodedata.is_normalized("NFC", msg["content"])
    assert "Tiếng Việt" in msg["content"]
    assert "«REDACTED_ANTHROPIC_TOKEN»" in msg["content"]
    assert "a" * 30 not in msg["content"]
    assert "b" * 30 not in str(msg["meta"])
    assert "REDACTED" in str(msg["meta"])


def test_add_message_rejects_bad_values_and_truncates(conn):
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="robot", content="x")
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content="x", kind="x")
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content="x", lane="y")
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content="   ")
    cr.add_message(conn, "agent:ceo", sender_type="owner", content="a" * 25000)
    msg = cr.list_messages(conn, "agent:ceo")["messages"][0]
    assert len(msg["content"]) == 20000


def test_unread_counts_non_owner_and_mark_read(conn):
    cr.add_message(conn, "agent:ceo", sender_type="owner", content="chào")
    cr.add_message(conn, "agent:ceo", sender_type="agent", sender_slug="ceo", content="một")
    cr.add_message(conn, "agent:ceo", sender_type="agent", sender_slug="ceo", content="hai")
    assert cr.get_thread(conn, "agent:ceo")["unread_count"] == 2
    cr.mark_read(conn, "agent:ceo")
    assert cr.get_thread(conn, "agent:ceo")["unread_count"] == 0


def test_keyset_paging(conn):
    ids = [
        cr.add_message(conn, "agent:ceo", sender_type="owner", content=f"tin {i}")
        for i in range(1, 51)
    ]
    page = cr.list_messages(conn, "agent:ceo")
    assert len(page["messages"]) == 40
    assert page["messages"][0]["id"] == ids[10]
    assert page["messages"][-1]["id"] == ids[49]
    assert page["has_more"] is True

    older = cr.list_messages(conn, "agent:ceo", before_id=ids[10])
    assert len(older["messages"]) == 10
    assert older["messages"][0]["id"] == ids[0]
    assert older["has_more"] is False

    newer = cr.list_messages(conn, "agent:ceo", after_id=ids[44])
    assert len(newer["messages"]) == 5
    assert newer["messages"][0]["id"] == ids[45]
    assert newer["has_more"] is False

    big = cr.list_messages(conn, "agent:ceo", limit=1000)
    assert len(big["messages"]) <= 200


def test_recent_context_last_8(conn):
    for i in range(1, 13):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content=f"tin số {i}.")
    ctx = cr.recent_context(conn, "agent:ceo")
    assert ctx.startswith("Ngữ cảnh 8 tin gần nhất")
    assert "tin số 5." in ctx and "tin số 12." in ctx
    assert "tin số 4." not in ctx
    assert "Chủ: tin số 12." in ctx


def test_inbox_link_roundtrip(conn):
    cr.link_inbox(conn, 7, "issue:T1")
    assert cr.thread_for_inbox(conn, 7) == "issue:T1"
    assert cr.thread_for_inbox(conn, 8) is None


def test_public_thread_hides_session(conn):
    cr.ensure_thread(conn, "agent:ceo")
    cr.update_thread(conn, "agent:ceo", claude_session_id="abc")
    th = cr.get_thread(conn, "agent:ceo")
    assert th["claude_session_id"] == "abc"
    pub = cr.public_thread(th)
    assert "claude_session_id" not in pub
    assert pub["has_session"] is True
    cr.update_thread(conn, "agent:ceo", claude_session_id=None)
    assert cr.public_thread(cr.get_thread(conn, "agent:ceo"))["has_session"] is False
    with pytest.raises(ValueError):
        cr.update_thread(conn, "agent:ceo", run_status="bogus")


def test_issue_meta_and_virtual_thread(real_task):
    conn, task = real_task
    meta = cr.issue_meta(conn, task["task_code"])
    assert meta["task_code"] == task["task_code"]
    assert meta["peer_reviews"] == []
    assert cr.issue_meta(conn, "KHONG-CO") is None
    v = cr.virtual_thread("agent:ceo")
    assert v["run_status"] == "idle" and v["unread_count"] == 0 and v["has_session"] is False


def test_meta_is_nfc(conn):
    cr.add_message(
        conn, "agent:ceo", sender_type="owner", content="x",
        meta={"ghi_chu": unicodedata.normalize("NFD", "Tiếng Việt")},
    )
    row = conn.execute("SELECT meta_json FROM chat_messages").fetchone()
    assert unicodedata.is_normalized("NFC", row[0])
    assert "Tiếng Việt" in row[0]


def test_bad_key_creates_nothing(conn):
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:../x", sender_type="owner", content="x")
    assert conn.execute("SELECT COUNT(*) FROM chat_threads").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0] == 0


# ---------------------------------------------------------------------------
# Làn 1 `cli_stream` (ChatRouter) — không bao giờ gọi `claude` thật.
# ---------------------------------------------------------------------------
import json
import threading


def _j(obj) -> str:
    return json.dumps(obj, ensure_ascii=False)


def l_init(sid: str) -> str:
    return _j({"type": "system", "subtype": "init", "session_id": sid})


def l_text(text: str) -> str:
    return _j({"type": "assistant", "message": {"content": [{"type": "text", "text": text}]}})


def l_tool_use(name: str, tid: str, inp) -> str:
    return _j({"type": "assistant", "message": {"content": [
        {"type": "tool_use", "id": tid, "name": name, "input": inp}]}})


def l_tool_result(tid: str, content, is_error: bool = False) -> str:
    return _j({"type": "user", "message": {"content": [
        {"type": "tool_result", "tool_use_id": tid, "content": content, "is_error": is_error}]}})


def l_result(text: str = "xong", is_error: bool = False, sid: str = "") -> str:
    return _j({"type": "result", "subtype": "error" if is_error else "success",
               "is_error": is_error, "result": text, "session_id": sid})


class FakeProc:
    """Tiến trình giả: stdout là iterator qua các dòng kịch bản.

    ``hang=True`` thì chờ ``release`` trước dòng cuối (hoặc trước khi kết thúc nếu không có dòng).
    ``terminate()`` đặt cờ và nhả event.
    """

    def __init__(self, lines, code: int = 0, hang: bool = False):
        self._lines = list(lines)
        self.code = code
        self.release = threading.Event()
        if not hang:
            self.release.set()
        self.started = threading.Event()
        self.terminated = False
        self._done = False
        self.stdout = self._iter()

    def _iter(self):
        self.started.set()
        last = len(self._lines) - 1
        for i, line in enumerate(self._lines):
            if i == last:
                self.release.wait(5)
            if self.terminated:
                return
            yield line + "\n"
        if not self._lines:
            self.release.wait(5)

    def wait(self, timeout=None) -> int:
        self._done = True
        return 1 if self.terminated else self.code

    def terminate(self) -> None:
        self.terminated = True
        self.release.set()

    def poll(self):
        if self._done:
            return 1 if self.terminated else self.code
        return None


class FakeSpawner:
    """Ghi lại (cmd, env, cwd, prompt-stdin); chọn kịch bản theo ``--agent`` và số lần gọi."""

    def __init__(self, scripts):
        self.scripts = scripts  # vai -> danh sách dict(lines=…, code=…, hang=…)
        self.calls: list[tuple[list[str], dict, Path, str]] = []
        self.procs: list[FakeProc] = []
        self._lock = threading.Lock()

    def __call__(self, cmd, env, cwd, prompt):
        role = cmd[cmd.index("--agent") + 1]
        with self._lock:
            n = sum(1 for c, *_rest in self.calls if c[c.index("--agent") + 1] == role)
            self.calls.append((list(cmd), dict(env), cwd, prompt))
            plan = self.scripts.get(role) or self.scripts["*"]
            spec = plan[min(n, len(plan) - 1)]
            proc = FakeProc(spec.get("lines", []), spec.get("code", 0), spec.get("hang", False))
            self.procs.append(proc)
        return proc

    def cmds_for(self, role: str) -> list[list[str]]:
        return [c for c, *_rest in self.calls if c[c.index("--agent") + 1] == role]

    def prompts_for(self, role: str) -> list[str]:
        return [pr for c, _e, _w, pr in self.calls if c[c.index("--agent") + 1] == role]


def _ok(sid: str, text: str = "Dạ em làm xong.") -> dict:
    return {"lines": [l_init(sid), l_text(text), l_result(text, sid=sid)], "code": 0}


def _router(tmp_path: Path, spawner, *, claude_bin=None, emit=None, **extra) -> "cr.ChatRouter":
    return cr.ChatRouter(
        db_path=tmp_path / "b.db",
        office_root=tmp_path,
        decisions_file=tmp_path / "ops" / "DECISIONS.md",
        spawn=spawner,
        env_builder=lambda: {"PATH": ""},
        claude_bin=claude_bin or (lambda env: "claude"),
        emit=emit or (lambda **kw: None),
        **extra,
    )


def _db(tmp_path: Path) -> sqlite3.Connection:
    c = sqlite3.connect(tmp_path / "b.db")
    c.row_factory = sqlite3.Row
    return c


def _msgs(tmp_path: Path, key: str) -> list[dict]:
    c = _db(tmp_path)
    try:
        return cr.list_messages(c, key, limit=200)["messages"]
    finally:
        c.close()


def _wait_started(fake: "FakeSpawner", n: int, timeout: float = 5.0) -> None:
    """Chờ tới khi đã có ``n`` tiến trình giả bắt đầu đọc stdout."""
    tick = threading.Event()
    for _ in range(int(timeout / 0.01)):
        procs = list(fake.procs)
        if len(procs) >= n and all(p.started.is_set() for p in procs[:n]):
            return
        tick.wait(0.01)
    raise AssertionError(f"chưa đủ {n} tiến trình giả khởi chạy")


def _thread(tmp_path: Path, key: str) -> dict:
    c = _db(tmp_path)
    try:
        return cr.get_thread(c, key)
    finally:
        c.close()


def test_build_cli_command_lane1_flags():
    cmd = cr.build_cli_command("claude", "seo", None)
    assert cmd == ["claude", "-p", "--no-chrome", "--agent", "seo",
                   "--output-format", "stream-json", "--verbose"]
    sid = "0f8e2c1a-1111-4abc-9def-123456789abc"
    cmd2 = cr.build_cli_command("claude", "seo", sid)
    assert cmd2 == cmd + ["--resume", sid]
    assert "--chrome" not in cmd and "--chrome" not in cmd2
    for bad in ["s-1", "a b c d e f g h", "x" * 129, "sess-0001\n", "phiên-0001", ""]:
        assert cr.build_cli_command("claude", "seo", bad) == cmd


def test_unknown_session_regex():
    assert cr.is_unknown_session_error("No conversation found with session ID: phien-cu-01")
    assert cr.is_unknown_session_error("Error: --resume requires a valid session ID")
    assert cr.is_unknown_session_error("abc is not a UUID")
    assert not cr.is_unknown_session_error("Rate limit reached")


def test_parse_stream_line_events():
    assert cr.parse_stream_line(_j({"type": "system", "subtype": "init", "session_id": "s-9"})) == [
        cr.StreamEvent("session", session_id="s-9")
    ]
    line = _j({"type": "assistant", "message": {"content": [
        {"type": "text", "text": "Đang đọc tệp"},
        {"type": "text", "text": ""},
        {"type": "tool_use", "id": "tu1", "name": "Read", "input": {"file_path": "a.md"}},
    ]}})
    evs = cr.parse_stream_line(line)
    assert [e.type for e in evs] == ["text", "tool_use"]
    assert evs[0].text == "Đang đọc tệp"
    assert evs[1].tool_name == "Read" and evs[1].tool_use_id == "tu1"
    assert evs[1].tool_input == {"file_path": "a.md"}
    res = cr.parse_stream_line(l_tool_result("tu1", [{"type": "text", "text": "dòng 1"},
                                                    {"type": "text", "text": "dòng 2"}]))
    assert len(res) == 1 and res[0].type == "tool_result" and res[0].tool_use_id == "tu1"
    assert "dòng 1" in res[0].text and "dòng 2" in res[0].text
    err = cr.parse_stream_line(l_result("hỏng", is_error=True, sid="s-9"))
    assert len(err) == 1 and err[0].type == "result" and err[0].is_error is True
    assert err[0].text == "hỏng" and err[0].session_id == "s-9"
    assert cr.parse_stream_line("xin chào") == []
    assert cr.parse_stream_line(_j({"type": "rate_limit_event"})) == []


def test_session_ids_separate_per_agent(tmp_path):
    fake = FakeSpawner({"seo": [_ok("sess-seo-01")], "noi-dung": [_ok("sess-nd-01")]})
    router = _router(tmp_path, fake)
    router.send("agent:seo", "viết tiêu đề")
    router.send("agent:noi-dung", "viết thân bài")
    assert router.wait_idle("agent:seo") and router.wait_idle("agent:noi-dung")
    assert _thread(tmp_path, "agent:seo")["claude_session_id"] == "sess-seo-01"
    assert _thread(tmp_path, "agent:noi-dung")["claude_session_id"] == "sess-nd-01"
    first = fake.cmds_for("seo")[0]
    assert "--resume" not in first
    router.send("agent:seo", "sửa lại tiêu đề")
    assert router.wait_idle("agent:seo")
    second = fake.cmds_for("seo")[1]
    assert second[-2:] == ["--resume", "sess-seo-01"]
    assert "--no-chrome" in second and "--chrome" not in second
    assert _thread(tmp_path, "agent:seo")["run_status"] == "idle"
    agent_msgs = [m for m in _msgs(tmp_path, "agent:seo") if m["sender_type"] == "agent"]
    assert agent_msgs and agent_msgs[0]["sender_slug"] == "seo"


def test_parallel_agents_but_same_thread_busy(tmp_path):
    hang = {"lines": [l_init("sess-x-0001"), l_result("xong", sid="sess-x-0001")], "code": 0, "hang": True}
    fake = FakeSpawner({"seo": [hang], "noi-dung": [hang]})
    router = _router(tmp_path, fake)
    out = router.send("agent:seo", "một")
    assert out["run_status"] == "running" and out["lane"] == "cli_stream"
    assert isinstance(out["message_id"], int)
    router.send("agent:noi-dung", "hai")
    assert router.is_busy("agent:seo") and router.is_busy("agent:noi-dung")
    with pytest.raises(cr.ChatBusyError):
        router.send("agent:seo", "ba")
    _wait_started(fake, 2)
    for p in list(fake.procs):
        p.release.set()
    assert router.wait_idle("agent:seo") and router.wait_idle("agent:noi-dung")
    assert len(fake.calls) == 2
    owner = [m for m in _msgs(tmp_path, "agent:seo") if m["sender_type"] == "owner"]
    assert len(owner) == 1


def test_send_validates_key_content_and_lane(tmp_path):
    fake = FakeSpawner({"*": [_ok("sess-0000")]})
    router = _router(tmp_path, fake)
    with pytest.raises(ValueError):
        router.send("agent:../x", "x")
    with pytest.raises(ValueError):
        router.send("agent:seo", "   ")
    with pytest.raises(ValueError):
        router.send("agent:seo", "x", lane="chrome")
    assert fake.calls == []
    c = _db(tmp_path)
    try:
        assert c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0] == 0
    finally:
        c.close()


def test_unknown_session_recovers_with_context(tmp_path):
    c = _db(tmp_path)
    cr.ensure_chat_schema(c)
    cr.add_message(c, "agent:seo", sender_type="owner", content="tin cũ số một")
    cr.add_message(c, "agent:seo", sender_type="agent", sender_slug="seo", content="tin cũ số hai")
    cr.add_message(c, "agent:seo", sender_type="owner", content="tin cũ số ba")
    cr.update_thread(c, "agent:seo", claude_session_id="phien-cu-01")
    c.close()
    fake = FakeSpawner({"seo": [
        {"lines": [l_result("No conversation found with session ID: phien-cu-01", is_error=True)],
         "code": 1},
        _ok("phien-moi-01", "Dạ em đã mở phiên mới."),
    ]})
    router = _router(tmp_path, fake)
    router.send("agent:seo", "viết tiếp nhé")
    assert router.wait_idle("agent:seo")
    cmds = fake.cmds_for("seo")
    assert len(cmds) == 2
    assert cmds[0][-2:] == ["--resume", "phien-cu-01"]
    assert "--resume" not in cmds[1]
    assert fake.prompts_for("seo")[0] == "viết tiếp nhé"
    prompt = fake.prompts_for("seo")[1]
    assert "Ngữ cảnh" in prompt and "tin cũ số hai" in prompt
    assert prompt.endswith("viết tiếp nhé")
    th = _thread(tmp_path, "agent:seo")
    assert th["run_status"] == "idle" and th["claude_session_id"] == "phien-moi-01"
    msgs = _msgs(tmp_path, "agent:seo")
    assert any(m["kind"] == "status" and "mở phiên mới" in m["content"] for m in msgs)
    assert not any(m["kind"] == "error" for m in msgs)


def test_stop_terminates_and_sets_idle(tmp_path):
    fake = FakeSpawner({"seo": [{"lines": [l_init("sess-0001"), l_result("xong", sid="sess-0001")],
                                 "code": 0, "hang": True}]})
    router = _router(tmp_path, fake)
    assert router.stop("agent:seo") is False
    router.send("agent:seo", "làm việc dài")
    _wait_started(fake, 1)
    assert router.stop("agent:seo") is True
    assert router.wait_idle("agent:seo")
    assert fake.procs[0].terminated is True
    assert _thread(tmp_path, "agent:seo")["run_status"] == "idle"
    assert any(m["content"] == "Đã dừng theo lệnh của chủ." for m in _msgs(tmp_path, "agent:seo"))


def test_cli_output_secrets_redacted(tmp_path):
    secret = "sk-ant-oat01-" + "z" * 30
    fake = FakeSpawner({"seo": [{"lines": [
        l_init("sess-0001"),
        l_text(f"Khóa là {secret}"),
        l_tool_use("Bash", "tu1", {"command": f"echo {secret}"}),
        l_tool_result("tu1", f"in ra {secret}"),
        l_result("xong", sid="sess-0001"),
    ], "code": 0}]})
    router = _router(tmp_path, fake)
    router.send("agent:seo", "kiểm tra")
    assert router.wait_idle("agent:seo")
    c = _db(tmp_path)
    try:
        rows = c.execute("SELECT content, meta_json FROM chat_messages").fetchall()
    finally:
        c.close()
    assert len(rows) >= 4
    for row in rows:
        assert "z" * 30 not in row["content"]
        assert "z" * 30 not in row["meta_json"]


def test_tool_messages_kinds_and_truncation(tmp_path):
    big_input = {"content": "x" * 1000}
    fake = FakeSpawner({"seo": [{"lines": [
        l_init("sess-0001"),
        l_tool_use("Write", "tu7", big_input),
        l_tool_result("tu7", "y" * 5000, is_error=True),
        l_result("xong", sid="sess-0001"),
    ], "code": 0}]})
    router = _router(tmp_path, fake)
    router.send("agent:seo", "ghi tệp")
    assert router.wait_idle("agent:seo")
    msgs = _msgs(tmp_path, "agent:seo")
    use = next(m for m in msgs if m["kind"] == "tool_use")
    assert use["sender_type"] == "tool"
    assert use["content"].startswith("Write ")
    assert len(use["content"]) <= len("Write ") + 400
    assert use["meta"]["tool_use_id"] == "tu7" and use["meta"]["input"] == big_input
    res = next(m for m in msgs if m["kind"] == "tool_result")
    assert res["sender_type"] == "tool" and len(res["content"]) == 2000
    assert res["meta"] == {"tool_use_id": "tu7", "is_error": True}


def test_cli_failure_records_error_tail(tmp_path):
    fake = FakeSpawner({"seo": [{"lines": ["Lỗi: hết hạn mức", "chi tiết dòng hai"], "code": 2}]})
    events: list[dict] = []
    router = _router(tmp_path, fake, emit=lambda **kw: events.append(kw))
    router.send("agent:seo", "làm đi")
    assert router.wait_idle("agent:seo")
    assert len(fake.calls) == 1
    assert _thread(tmp_path, "agent:seo")["run_status"] == "error"
    err = [m for m in _msgs(tmp_path, "agent:seo") if m["kind"] == "error"]
    assert len(err) == 1 and "hết hạn mức" in err[0]["content"]
    assert "chi tiết dòng hai" in err[0]["content"]
    assert [e["event_type"] for e in events][-1] == "chat_error"


def test_issue_first_turn_prompt(tmp_path):
    fake = FakeSpawner({"ceo": [_ok("sess-issue-1")]})
    router = _router(tmp_path, fake)
    router.send("issue:T-9", "làm gấp giúp anh")
    assert router.wait_idle("issue:T-9")
    prompt = fake.prompts_for("ceo")[0]
    assert prompt.startswith("[Phiếu T-9] T-9\nTrạng thái: ")
    assert prompt.endswith("\nChỉ đạo của chủ:\nlàm gấp giúp anh")
    router.send("issue:T-9", "thêm ý này")
    assert router.wait_idle("issue:T-9")
    second = fake.cmds_for("ceo")[1]
    assert fake.prompts_for("ceo")[1] == "thêm ý này"
    assert second[-2:] == ["--resume", "sess-issue-1"]


def test_missing_claude_binary_sets_error(tmp_path):
    fake = FakeSpawner({"*": [_ok("sess-0000")]})
    router = _router(tmp_path, fake, claude_bin=lambda env: None)
    router.send("agent:seo", "chào em", lane="cli_stream")
    assert router.wait_idle("agent:seo")
    assert fake.calls == []
    assert _thread(tmp_path, "agent:seo")["run_status"] == "error"
    err = [m for m in _msgs(tmp_path, "agent:seo") if m["kind"] == "error"]
    assert err and "chưa tìm thấy lệnh claude" in err[0]["content"]


def test_auto_lane_falls_back_to_desktop_when_claude_missing(tmp_path):
    fake = FakeSpawner({"*": [_ok("sess-0000")]})
    router = _router(tmp_path, fake, claude_bin=lambda env: None)
    kq = router.send("agent:seo", "chào em")
    assert kq["lane"] == "desktop_chrome"
    assert router.wait_idle("agent:seo")
    assert fake.calls == []
    assert not any("chưa tìm thấy lệnh claude" in m["content"] for m in _msgs(tmp_path, "agent:seo"))


def test_worker_exception_never_leaves_running(tmp_path):
    def boom():
        raise RuntimeError("hỏng môi trường")

    fake = FakeSpawner({"*": [_ok("sess-0000")]})
    router = cr.ChatRouter(
        db_path=tmp_path / "b.db", office_root=tmp_path,
        decisions_file=tmp_path / "ops" / "DECISIONS.md",
        spawn=fake, env_builder=boom, claude_bin=lambda env: "claude",
    )
    router.send("agent:seo", "chào")
    assert router.wait_idle("agent:seo")
    assert _thread(tmp_path, "agent:seo")["run_status"] == "error"
    assert any(m["kind"] == "error" for m in _msgs(tmp_path, "agent:seo"))


def test_restart_resets_stale_running(tmp_path):
    c = _db(tmp_path)
    cr.ensure_chat_schema(c)
    cr.ensure_thread(c, "agent:seo")
    cr.update_thread(c, "agent:seo", run_status="running")
    c.close()
    fake = FakeSpawner({"seo": [_ok("sess-0001")]})
    router = _router(tmp_path, fake)
    assert _thread(tmp_path, "agent:seo")["run_status"] == "idle"
    assert any("khởi động lại" in m["content"] for m in _msgs(tmp_path, "agent:seo"))
    assert router.is_busy("agent:seo") is False
    router.send("agent:seo", "gửi lại")
    assert router.wait_idle("agent:seo")
    assert _thread(tmp_path, "agent:seo")["run_status"] == "idle"


def test_choreography_started_and_done(tmp_path):
    events: list[dict] = []
    fake = FakeSpawner({"seo": [{"lines": [
        l_init("sess-0001"),
        l_tool_use("Read", "tu1", {"file_path": "a.md"}),
        l_tool_use("Read", "tu2", {"file_path": "b.md"}),
        l_text("xong"),
        l_result("xong", sid="sess-0001"),
    ], "code": 0}]})
    router = _router(tmp_path, fake, emit=lambda **kw: events.append(kw))
    router.send("agent:seo", "đọc tệp")
    assert router.wait_idle("agent:seo")
    types = [e["event_type"] for e in events]
    assert types[0] == "chat_started" and types[-1] == "chat_done"
    assert types.count("chat_tool") == 1
    for e in events:
        assert e["from_slug"] == "seo"
        assert e["payload"] == {"thread_key": "agent:seo"}
        assert e["bubble_text"]


def test_emit_errors_are_swallowed(tmp_path):
    def bad_emit(**kw):
        raise RuntimeError("websocket chết")

    fake = FakeSpawner({"seo": [_ok("sess-0001")]})
    router = _router(tmp_path, fake, emit=bad_emit)
    router.send("agent:seo", "chào")
    assert router.wait_idle("agent:seo")
    assert _thread(tmp_path, "agent:seo")["run_status"] == "idle"


def test_prompt_goes_on_stdin_even_with_leading_dash(tmp_path):
    fake = FakeSpawner({"seo": [_ok("sess-0001")]})
    router = _router(tmp_path, fake)
    router.send("agent:seo", "- gạch đầu dòng\n- ý hai")
    assert router.wait_idle("agent:seo")
    cmd = fake.cmds_for("seo")[0]
    assert fake.prompts_for("seo")[0] == "- gạch đầu dòng\n- ý hai"
    assert not any("gạch đầu dòng" in part for part in cmd)
    assert cmd[1] == "-p" and cmd[2] == "--no-chrome"


def test_invalid_stored_session_is_treated_as_none(tmp_path):
    c = _db(tmp_path)
    cr.ensure_chat_schema(c)
    cr.update_thread(c, "issue:T-5", claude_session_id="bad id!!")
    c.close()
    fake = FakeSpawner({"ceo": [_ok("sess-0001")]})
    router = _router(tmp_path, fake)
    router.send("issue:T-5", "làm tiếp")
    assert router.wait_idle("issue:T-5")
    assert "--resume" not in fake.cmds_for("ceo")[0]
    assert fake.prompts_for("ceo")[0].startswith("[Phiếu T-5]")


def test_meta_redaction_keeps_valid_json(conn):
    meta = {"tool_use_id": "tu1", "input": {"url": "https://x/?access_token=abcdefghijklmnop"},
            "list": ["sk-ant-oat01-" + "q" * 30, 3, None]}
    cr.add_message(conn, "agent:ceo", sender_type="tool", kind="tool_use", content="WebFetch",
                   meta=meta)
    raw = conn.execute("SELECT meta_json FROM chat_messages").fetchone()[0]
    parsed = json.loads(raw)
    assert parsed["tool_use_id"] == "tu1"
    assert "abcdefghijklmnop" not in raw and "q" * 30 not in raw
    assert parsed["list"][1:] == [3, None]
    msg = cr.list_messages(conn, "agent:ceo")["messages"][0]
    assert msg["meta"]["tool_use_id"] == "tu1"


def test_turn_timeout_kills_and_sets_error(tmp_path):
    fake = FakeSpawner({"seo": [{"lines": [l_init("sess-0001"), l_result("xong", sid="sess-0001")],
                                 "code": 0, "hang": True}]})
    router = _router(tmp_path, fake, turn_timeout_s=0.2)
    router.send("agent:seo", "việc rất dài")
    assert router.wait_idle("agent:seo")
    assert fake.procs[0].terminated is True
    assert _thread(tmp_path, "agent:seo")["run_status"] == "error"
    err = [m for m in _msgs(tmp_path, "agent:seo") if m["kind"] == "error"]
    assert len(err) == 1 and err[0]["content"] == "Lượt chạy quá 30 phút nên em đã dừng."


def test_send_right_after_done_is_not_busy(tmp_path):
    seen: dict = {}

    def emit(**kw):
        if kw["event_type"] == "chat_done" and "busy" not in seen:
            seen["busy"] = router.is_busy("agent:seo")
            seen["status"] = _thread(tmp_path, "agent:seo")["run_status"]
            try:
                router.send("agent:seo", "gửi ngay khi vừa xong")
                seen["error"] = None
            except cr.ChatBusyError as exc:  # pragma: no cover — chỉ xảy ra khi có lỗi
                seen["error"] = exc

    fake = FakeSpawner({"seo": [_ok("sess-0001")]})
    router = _router(tmp_path, fake, emit=emit)
    router.send("agent:seo", "lượt một")
    for _ in range(3):
        assert router.wait_idle("agent:seo")
    assert seen == {"busy": False, "status": "idle", "error": None}
    assert len(fake.cmds_for("seo")) == 2
    owner = [m for m in _msgs(tmp_path, "agent:seo") if m["sender_type"] == "owner"]
    assert len(owner) == 2


# ---------------------------------------------------------------------------
# Làn 2 `desktop_chrome` và đồng bộ ngược (Task 3) — không bao giờ gửi Telegram thật.
# ---------------------------------------------------------------------------
from datetime import datetime, timedelta

from ai_office import desktop_bridge, security, so_duyet, thong_bao
from ai_office.bai_tuan import VN_TZ, content_hash

L2_TUAN = "2026-12-14"  # Thứ Hai
L2_NOW = datetime(2026, 12, 15, 10, 0, tzinfo=VN_TZ)  # Thứ Ba
L2_PHIEU = "261212-03"
# Đúng dạng 6 cột mà decision_writer sinh ra: cổng Làn Đỏ chỉ xét dòng ≥ 6 cột, như list_decisions.
L2_DECISIONS = (
    "| Ngày | Phòng | Làn | Đề xuất | Phương án | Quyết định CEO |\n|---|---|---|---|---|---|\n"
    "| 2026-12-09 | social | Làn Đỏ | `[D-9]` Đăng video kênh khác | A | **DUYỆT** (Chủ — 2026-12-09 09:00) |\n"
)
L2_D7_DUYET = "| 2026-12-09 | social | Làn Đỏ | `[D-7]` Đăng TikTok | A | **DUYỆT** (Chủ — 2026-12-09 09:00) |\n"
L2_D7_CHO = "| 2026-12-09 | social | Làn Đỏ | `[D-7]` Đăng TikTok | A | *(Chờ CEO duyệt)* |\n"
L2_READ = "mở trang thống kê fanpage đọc số người theo dõi"
L2_OTHER = "/dang-da-kenh-tu-dong video.mp4 tt"


def _l2_bai(ma: str, gio: str) -> dict:
    return {
        "ma_bai": ma,
        "gio_dang": gio,
        "loai": "anh-san-pham",
        "mau": "xanh",
        "vi_sao": "Chuyện thường ngày",
        "chu_thich": f"Nội dung bài {ma}.",
        "tep": [],
        "co_ai": False,
        "co_nguoi_ai": False,
        "ma_phieu": L2_PHIEU,
    }


@pytest.fixture()
def l2(tmp_path, monkeypatch):
    """Thư mục công ty có lô tuần 2 bài của phiếu L2_PHIEU, DECISIONS.md có D-9 DUYỆT; Telegram bị thay."""
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: L2_NOW)
    monkeypatch.setattr(thong_bao, "gui_chu", lambda *a, **k: False)
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda *a, **k: False)
    ws = tmp_path / "ws"
    d = ws / "campaigns" / f"tuan-{L2_TUAN}"
    d.mkdir(parents=True)
    posts = [_l2_bai("T1214-01", "2026-12-17T19:00:00+07:00"), _l2_bai("T1214-02", "2026-12-17T20:00:00+07:00")]
    (d / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")
    (ws / ".memory").mkdir()
    (ws / "ops").mkdir()
    (ws / "ops" / "DECISIONS.md").write_text(L2_DECISIONS, encoding="utf-8")
    c = sqlite3.connect(ws / ".memory" / "office_brain.db")
    c.row_factory = sqlite3.Row
    cr.ensure_chat_schema(c)
    desktop_bridge.ensure_desktop_bridge_schema(c)
    yield ws, c
    c.close()


def _l2_plan(ws: Path, c: sqlite3.Connection, key: str, content: str, decision_id=None, now=L2_NOW) -> dict:
    thread = cr.ensure_thread(c, key)
    return cr.plan_desktop_lane(
        c, office_root=ws, thread=thread, content=content, decision_id=decision_id,
        decisions_file=ws / "ops" / "DECISIONS.md", now=now,
    )


def _outbox(c: sqlite3.Connection) -> list[sqlite3.Row]:
    return c.execute("SELECT id, event_kind, content_text, meta_json FROM channel_outbox ORDER BY id").fetchall()


def _luot(ws: Path) -> Path:
    return ws / ".memory" / "luot-hen-gio.json"


def test_resolve_lane():
    assert cr.resolve_lane("/dang-da-kenh-tu-dong T1", "auto") == "desktop_chrome"
    assert cr.resolve_lane("  /dang-da-kenh-tu-dong T1", "auto") == "desktop_chrome"
    assert cr.resolve_lane("viết lại tiêu đề", "auto") == "cli_stream"
    assert cr.resolve_lane("x", "desktop_chrome") == "desktop_chrome"
    assert cr.resolve_lane("/dang-da-kenh-tu-dong T1", "cli_stream") == "cli_stream"
    with pytest.raises(ValueError):
        cr.resolve_lane("x", "chrome")


def test_publish_and_facebook_classifiers():
    assert cr.DANG_DA_KENH == "/dang-da-kenh-tu-dong"
    assert cr.is_publish_request("/dang-da-kenh-tu-dong video.mp4")
    assert cr.is_publish_request(unicodedata.normalize("NFD", "ĐĂNG bài này lên trang"))
    for text in ("lên lịch 3 bài tuần sau", "Hẹn giờ bài T1", "please POST it", "publish now",
                 "xuất bản bài viết"):
        assert cr.is_publish_request(text), text
    for text in (L2_READ, "repost tham khảo", "postcard đẹp", "đăngnhập"):
        assert not cr.is_publish_request(text), text
    assert cr.is_facebook_request("xem fanpage", False)
    assert cr.is_facebook_request("Đăng lên Facebook", False)
    assert cr.is_facebook_request("đăng FB", False)
    assert cr.is_facebook_request("video tt", True)
    assert not cr.is_facebook_request("video tt", False)
    assert not cr.is_facebook_request("fbx tiktok", False)


def test_facebook_post_blocked_without_owner_approval_even_with_decisions_duyet(l2):
    ws, c = l2
    # D-9 thật sự đạt luật Làn Đỏ: chứng tỏ việc chặn dưới đây không dựa vào DECISIONS.md.
    assert security.verify_red_lane_approval("D-9", ws / "ops" / "DECISIONS.md")
    p = _l2_plan(ws, c, f"issue:{L2_PHIEU}", "/dang-da-kenh-tu-dong đăng 2 bài tuần này", decision_id="D-9")
    assert p["action"] == "blocked" and p["path"] == "facebook_1a" and p["inbox_id"] is None
    assert p["message"] == (
        f"Chưa có bài nào của phiếu {L2_PHIEU} được anh/chị bấm Đồng ý ở thẻ Tuần này. Mở trang chính → "
        "Tuần này để xem và đồng ý; bài đã đồng ý sẽ được vai Đăng bài hẹn giờ."
    )
    assert _outbox(c) == []
    assert not _luot(ws).exists()


def test_facebook_post_approved_goes_through_hen_gio_round(l2):
    ws, c = l2
    bai = {b.ma_bai: b for b in so_duyet.bai_cua_phieu(ws, L2_PHIEU, L2_NOW)}
    assert set(bai) == {"T1214-01", "T1214-02"}
    so_duyet.record(c, ma_bai="T1214-01", ma_bam=content_hash(ws, bai["T1214-01"]), hanh_dong="dong_y",
                    now=L2_NOW - timedelta(minutes=30))
    p = _l2_plan(ws, c, f"issue:{L2_PHIEU}", "/dang-da-kenh-tu-dong đăng bài lên fanpage")
    assert p["action"] == "queued" and p["path"] == "facebook_1a"
    assert isinstance(p["inbox_id"], int)
    assert p["message"] == (
        f"Đã xếp lượt hẹn giờ 1 bài cho vai Đăng bài (lệnh #{p['inbox_id']}). "
        "Claude Desktop làm trong Chrome đúng các bài anh/chị đã đồng ý."
    )
    rows = _outbox(c)
    assert len(rows) == 1 and rows[0]["id"] == p["inbox_id"]
    assert rows[0]["event_kind"] == "web_he_thong"
    assert '"vai": "dang-bai"' in rows[0]["meta_json"] and '"buoc": "hen-gio"' in rows[0]["meta_json"]
    luot = json.loads(_luot(ws).read_text(encoding="utf-8"))
    assert luot["loai"] == "hen-gio" and [b["ma_bai"] for b in luot["bai"]] == ["T1214-01"]
    again = _l2_plan(ws, c, f"issue:{L2_PHIEU}", "/dang-da-kenh-tu-dong đăng bài lên fanpage",
                     now=L2_NOW + timedelta(minutes=5))
    assert again["action"] == "noop" and again["path"] == "facebook_1a" and again["inbox_id"] is None
    assert "đã xếp rồi" in again["message"]
    assert len(_outbox(c)) == 1


def test_facebook_noop_messages_follow_hen_gio_reason(l2):
    ws, c = l2
    bai = so_duyet.bai_cua_phieu(ws, L2_PHIEU, L2_NOW)
    for b in bai:  # vừa đồng ý 5 phút trước: chưa đủ 15 phút
        so_duyet.record(c, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="dong_y",
                        now=L2_NOW - timedelta(minutes=5))
    p = _l2_plan(ws, c, f"issue:{L2_PHIEU}", "hẹn giờ các bài đã duyệt")
    assert p["action"] == "noop" and p["path"] == "facebook_1a"
    assert p["message"] == (
        "Chưa có bài nào đủ điều kiện hẹn giờ: bài cần được đồng ý trước ít nhất 15 phút "
        "và còn hơn 30 phút mới tới giờ đăng."
    )
    so_duyet.set_paused(c, True, "chủ bấm")
    p = _l2_plan(ws, c, "agent:dang-bai", "đăng lên facebook", now=L2_NOW + timedelta(hours=1))
    assert p["action"] == "noop" and p["message"] == "Đăng bài đang tạm dừng; bật lại ở trang chính."
    assert _outbox(c) == [] and not _luot(ws).exists()


def test_other_channel_post_needs_red_lane_decision(l2):
    ws, c = l2
    for did in (None, "D-404"):
        p = _l2_plan(ws, c, "agent:social", L2_OTHER, decision_id=did)
        assert p == {
            "action": "blocked",
            "path": "red_lane",
            "message": "Lệnh đăng công khai cần mã quyết định có chữ DUYỆT của chủ trong ops/DECISIONS.md. "
                       "Chưa duyệt nên em chưa giao Claude Desktop.",
            "inbox_id": None,
        }
    assert _outbox(c) == []
    ok = _l2_plan(ws, c, "agent:social", L2_OTHER, decision_id="D-9")
    assert ok["action"] == "queued" and ok["path"] == "red_lane"
    assert ok["message"] == (
        f"Đã giao Claude Desktop (lệnh #{ok['inbox_id']}). Claude Desktop chưa online: lệnh nằm trong hàng đợi."
    )
    rows = _outbox(c)
    assert len(rows) == 1 and rows[0]["id"] == ok["inbox_id"]
    assert rows[0]["event_kind"] == "web_chi_dao"
    meta = json.loads(rows[0]["meta_json"])
    assert meta["thread_key"] == "agent:social" and meta["lane"] == "desktop_chrome"
    assert meta["decision_id"] == "D-9" and meta["task_code"] == ""
    assert rows[0]["content_text"] == (
        f"[Làn 2 · Chrome] Từ luồng agent:social:\n{L2_OTHER}\n"
        "Chủ đã DUYỆT quyết định [D-9]. Đăng Facebook chỉ qua lượt hẹn giờ của vai Đăng bài; "
        "kênh chưa có lượt tự động thì soạn BAN-GIAO-TAY.md."
    )
    assert not _luot(ws).exists()


def test_read_only_task_enqueued_with_thread_meta(l2):
    ws, c = l2
    p = _l2_plan(ws, c, f"issue:{L2_PHIEU}", L2_READ)
    assert p["action"] == "queued" and p["path"] == "read_only"
    row = _outbox(c)[-1]
    assert row["id"] == p["inbox_id"] and row["event_kind"] == "web_chi_dao"
    assert "chỉ cần ĐỌC" in row["content_text"]
    assert row["content_text"].startswith(f"[Làn 2 · Chrome] Từ luồng issue:{L2_PHIEU}:\n{L2_READ}\n")
    meta = json.loads(row["meta_json"])
    assert meta["thread_key"] == f"issue:{L2_PHIEU}" and meta["task_code"] == L2_PHIEU
    assert meta["lane"] == "desktop_chrome" and meta["decision_id"] == ""
    assert p["message"] == (
        f"Đã giao Claude Desktop (lệnh #{p['inbox_id']}, chỉ đọc trên Chrome). "
        "Claude Desktop chưa online: lệnh nằm trong hàng đợi."
    )
    desktop_bridge.touch_heartbeat(ws / ".memory" / "office_brain.db", session_id="s-1", role="ceo",
                                   state="cho_lenh")
    online = _l2_plan(ws, c, "agent:social", "x" * 9000)
    assert online["message"] == f"Đã giao Claude Desktop (lệnh #{online['inbox_id']}, chỉ đọc trên Chrome)."
    text = _outbox(c)[-1]["content_text"]
    assert "x" * 7000 in text and "x" * 7001 not in text
    assert not _luot(ws).exists()


def test_router_desktop_lane_sets_awaiting_and_reply_syncs_back(tmp_path):
    fake = FakeSpawner({"*": [_ok("sess-0000")]})
    events: list[dict] = []
    router = _router(tmp_path, fake, emit=lambda **kw: events.append(kw), now=lambda: L2_NOW)
    out = router.send("agent:social", L2_READ, lane="desktop_chrome")
    assert out["lane"] == "desktop_chrome" and out["run_status"] == "running"
    assert router.wait_idle("agent:social")
    assert fake.calls == []
    assert router.is_busy("agent:social") is False
    th = _thread(tmp_path, "agent:social")
    assert th["run_status"] == "awaiting_desktop_chrome" and th["active_lane"] == "desktop_chrome"
    msgs = _msgs(tmp_path, "agent:social")
    assert msgs[0]["sender_type"] == "owner" and msgs[0]["lane"] == "desktop_chrome"
    handoff = [m for m in msgs if m["kind"] == "chrome_handoff"]
    assert len(handoff) == 1
    assert handoff[0]["sender_type"] == "system" and handoff[0]["lane"] == "desktop_chrome"
    inbox_id = handoff[0]["meta"]["inbox_id"]
    assert handoff[0]["meta"] == {"inbox_id": inbox_id, "path": "read_only"}
    assert [e["event_type"] for e in events][-1] == "chat_done"
    c = _db(tmp_path)
    try:
        assert cr.thread_for_inbox(c, inbox_id) == "agent:social"
        rid = desktop_bridge.post_reply(c, content="Tiến độ 50%", inbox_id=inbox_id, kind="tien_do")
        assert rid > 0
        assert cr.get_thread(c, "agent:social")["run_status"] == "awaiting_desktop_chrome"
        desktop_bridge.post_reply(c, content="Xong rồi", inbox_id=inbox_id, kind="hoan_tat")
        assert cr.get_thread(c, "agent:social")["run_status"] == "idle"
        desktop_bridge.post_reply(c, content="Trang báo lỗi", inbox_id=inbox_id, kind="loi")
    finally:
        c.close()
    agent = [m for m in _msgs(tmp_path, "agent:social") if m["sender_type"] == "agent"]
    assert [m["content"] for m in agent] == ["Tiến độ 50%", "Xong rồi", "Trang báo lỗi"]
    assert [m["kind"] for m in agent] == ["text", "text", "error"]
    for m in agent:
        assert m["lane"] == "desktop_chrome" and m["sender_slug"] == "social"  # trả lời mang tên vai nhận lệnh
        assert m["meta"]["inbox_id"] == inbox_id
    assert [m["meta"]["reply_kind"] for m in agent] == ["tien_do", "hoan_tat", "loi"]
    # 10/12/2026: lệnh từ luồng của vai vào hàng đánh thức của chính vai đó, Trực ban (CEO) không nhận.
    c = _db(tmp_path)
    try:
        dt_row = c.execute("SELECT vai, noi_dung FROM danh_thuc").fetchone()
        assert dt_row["vai"] == "social" and f"inbox_id={inbox_id}" in dt_row["noi_dung"]
        assert desktop_bridge.pending_count(c) == 0
        assert desktop_bridge.claim_next_instruction(tmp_path / "b.db", session_id="s") is None
    finally:
        c.close()
    assert _thread(tmp_path, "agent:social")["run_status"] == "idle"


def test_router_auto_lane_publish_without_decision_is_blocked_and_idle(tmp_path):
    fake = FakeSpawner({"*": [_ok("sess-0000")]})
    router = _router(tmp_path, fake, now=lambda: L2_NOW)
    out = router.send("agent:social", L2_OTHER)
    assert out["lane"] == "desktop_chrome"
    assert router.wait_idle("agent:social")
    assert fake.calls == []
    assert _thread(tmp_path, "agent:social")["run_status"] == "idle"
    status = [m for m in _msgs(tmp_path, "agent:social") if m["sender_type"] == "system"]
    assert len(status) == 1 and status[0]["kind"] == "status" and status[0]["lane"] == "desktop_chrome"
    assert status[0]["meta"] == {"path": "red_lane", "blocked": True}
    assert "DUYỆT" in status[0]["content"]
    c = _db(tmp_path)
    try:
        desktop_bridge.ensure_desktop_bridge_schema(c)
        assert c.execute("SELECT COUNT(*) FROM channel_outbox").fetchone()[0] == 0
    finally:
        c.close()


def test_post_reply_unlinked_inbox_creates_nothing(tmp_path):
    c = _db(tmp_path)
    try:
        cr.ensure_chat_schema(c)
        cr.link_inbox(c, 5, "agent:seo")
        r1 = desktop_bridge.post_reply(c, content="Không ai giao", inbox_id=99, kind="hoan_tat")
        r2 = desktop_bridge.post_reply(c, content="Không có mã lệnh", inbox_id=None, kind="tra_loi")
        assert r1 > 0 and r2 > r1
        assert c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0] == 0
        assert c.execute("SELECT COUNT(*) FROM chat_threads").fetchone()[0] == 0
        assert cr.on_desktop_reply(c, inbox_id=None, content="x", kind="tra_loi") is None
        assert cr.on_desktop_reply(c, inbox_id=99, content="x", kind="tra_loi") is None
        assert c.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0] == 0
    finally:
        c.close()
    bare = sqlite3.connect(tmp_path / "khong-co-bang-chat.db")
    try:  # DB chưa từng có bảng chat: trả lời vẫn được lưu, không ném lỗi
        assert desktop_bridge.post_reply(bare, content="Xong", inbox_id=3, kind="hoan_tat") > 0
    finally:
        bare.close()


def test_complete_ops_handoff_appends_link_to_issue_thread(tmp_path):
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        ops.submit_six_line_goal(
            muc_tieu="Ra 3 video ngắn thử nghiệm",
            han="3 ngày",
            ngan_sach_vnd=500_000,
            rang_buoc="Không hứa thu nhập",
            xong_khi="Đạt 8/10",
            can_toi_duyet="Kịch bản cuối",
            preset_type="core_6_video_chain",
        )
        code = str(store.conn.execute("SELECT task_code FROM office_tasks ORDER BY rowid LIMIT 1").fetchone()[0])
        store.conn.execute("UPDATE office_tasks SET status = 'awaiting_ops' WHERE task_code = ?", (code,))
        store.conn.commit()
        ops.complete_ops_handoff(code, evidence_url="https://fb.com/p/1", operator_note="Lên lúc 20:00")
        status = store.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (code,)).fetchone()[0]
        assert status == "done"
        msgs = cr.list_messages(store.conn, f"issue:{code}")["messages"]
        assert len(msgs) == 1
        m = msgs[0]
        assert m["sender_type"] == "system" and m["lane"] == "desktop_chrome"
        assert m["content"] == f"Đã nghiệm thu phiếu {code}: https://fb.com/p/1\nGhi chú: Lên lúc 20:00"
        assert m["meta"] == {"evidence_url": "https://fb.com/p/1"}
        assert cr.get_thread(store.conn, f"issue:{code}")["run_status"] == "idle"
    finally:
        store.conn.close()


# ---------------------------------------------------------------------------
# Đường API /api/v5/chats và /api/v5/lich-tu-chay (server.py) — router dùng FakeSpawner.
# ---------------------------------------------------------------------------
import asyncio

from fastapi.testclient import TestClient

from ai_office.webapp import server as web

API_SECRET = "chu-secret-chat-0123456789abcdef"
API_HDR = {"X-VanPhong-Chu": API_SECRET}


def _api_app(tmp_path: Path):
    return web.create_app(office_root=tmp_path / "ws", enable_neural=False, seed_if_empty=False,
                          roster_preset="modular_v5", chu_secret=API_SECRET)


def _api_router(app, scripts) -> tuple[FakeSpawner, "cr.ChatRouter"]:
    """Thay router của app bằng router chạy FakeSpawner (không bao giờ gọi `claude` thật)."""
    fake = FakeSpawner(scripts)
    router = cr.ChatRouter(
        db_path=app.state.store.db_path_str,
        office_root=app.state.office_root,
        decisions_file=app.state.decisions_file,
        spawn=fake,
        env_builder=lambda: {"PATH": ""},
        claude_bin=lambda env: "claude",
        emit=lambda **kw: None,
    )
    app.state.chat_routers[web._chat_router_key(app.state.store.db_path_str)] = router
    app.state.chat_router = router
    return fake, router


def _api_db(app) -> sqlite3.Connection:
    c = sqlite3.connect(app.state.store.db_path_str)
    c.row_factory = sqlite3.Row
    return c


def _api_count(app, table: str) -> int:
    c = _api_db(app)
    try:
        return int(c.execute(f"SELECT COUNT(*) FROM {table}").fetchone()[0])
    finally:
        c.close()


def test_chat_routes_require_owner_header(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        fake, router = _api_router(app, {"*": [_ok("sess-api-0001")]})
        assert client.post("/api/v5/chats/agent:seo/send", json={"content": "Chào em"}).status_code == 403
        assert client.post("/api/v5/chats/agent:seo/stop").status_code == 403
        assert fake.calls == []
        assert _api_count(app, "chat_threads") == 0
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "Chào em"}, headers=API_HDR)
        assert r.status_code == 200, r.text
        assert router.wait_idle("agent:seo")
        r2 = client.post("/api/v5/chats/agent:seo/stop", headers=API_HDR)
        assert r2.status_code == 200, r2.text
        assert r2.json() == {"ok": True, "stopped": False}


def test_send_then_list_and_messages(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        fake, router = _api_router(app, {"*": [_ok("sess-api-0001", "Dạ đây là dàn ý.")]})
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "Viết giúp em dàn ý"},
                        headers=API_HDR)
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ok"] is True and isinstance(body["message_id"], int)
        assert body["lane"] == "cli_stream" and body["run_status"] == "running"
        assert router.wait_idle("agent:seo")
        assert fake.cmds_for("seo") and "--no-chrome" in fake.cmds_for("seo")[0]

        lst = client.get("/api/v5/chats").json()
        assert lst["ok"] is True and lst["desktop_online"] is False
        th = {t["thread_key"]: t for t in lst["threads"]}["agent:seo"]
        assert th["has_session"] is True and "claude_session_id" not in th
        assert th["run_status"] == "idle" and th["unread_count"] == 1

        page = client.get("/api/v5/chats/agent:seo/messages").json()
        assert page["ok"] is True and page["has_more"] is False and page["issue"] is None
        assert page["desktop_online"] is False
        assert page["thread"]["thread_key"] == "agent:seo" and "claude_session_id" not in page["thread"]
        assert page["thread"]["unread_count"] == 0
        msgs = page["messages"]
        assert [m["sender_type"] for m in msgs] == ["owner", "agent"]
        assert msgs[0]["content"] == "Viết giúp em dàn ý" and msgs[0]["id"] == body["message_id"]
        assert msgs[1]["content"] == "Dạ đây là dàn ý." and msgs[1]["sender_slug"] == "seo"

        after = client.get(f"/api/v5/chats/agent:seo/messages?after_id={msgs[0]['id']}").json()
        assert [m["id"] for m in after["messages"]] == [msgs[1]["id"]]
        lst2 = client.get("/api/v5/chats").json()
        assert {t["thread_key"]: t for t in lst2["threads"]}["agent:seo"]["unread_count"] == 0


def test_send_busy_returns_409(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        hang = {"lines": [l_init("sess-api-0002"), l_text("Đang làm")], "hang": True}
        fake, router = _api_router(app, {"*": [hang]})
        r1 = client.post("/api/v5/chats/agent:seo/send", json={"content": "Lần một"}, headers=API_HDR)
        assert r1.status_code == 200, r1.text
        r2 = client.post("/api/v5/chats/agent:seo/send", json={"content": "Lần hai"}, headers=API_HDR)
        assert r2.status_code == 409
        assert r2.json()["detail"] == "Luồng này đang chạy; bấm Dừng rồi gửi lại."
        _wait_started(fake, 1)
        assert len(fake.calls) == 1
        r3 = client.post("/api/v5/chats/agent:seo/stop", headers=API_HDR)
        assert r3.status_code == 200 and r3.json() == {"ok": True, "stopped": True}
        assert router.wait_idle("agent:seo")
        assert len(fake.calls) == 1
        owner = [m for m in client.get("/api/v5/chats/agent:seo/messages").json()["messages"]
                 if m["sender_type"] == "owner"]
        assert [m["content"] for m in owner] == ["Lần một"]


def test_bad_thread_key_400(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        fake, _router = _api_router(app, {"*": [_ok("sess-api-0003")]})
        for path in ("agent:..%2Fx", "agent:", "agent:CEO", "issue:A%20B", "foo:bar"):
            r = client.get(f"/api/v5/chats/{path}/messages")
            assert r.status_code == 400, (path, r.status_code)
        assert client.post("/api/v5/chats/foo:bar/send", json={"content": "x"},
                           headers=API_HDR).status_code == 400
        assert client.post("/api/v5/chats/agent:..%2Fx/send", json={"content": "x"},
                           headers=API_HDR).status_code == 400
        assert client.post("/api/v5/chats/foo:bar/stop", headers=API_HDR).status_code == 400
        assert client.get("/api/v5/chats/foo:bar/stream").status_code == 400
        assert fake.calls == []
        assert _api_count(app, "chat_threads") == 0
        assert _api_count(app, "chat_messages") == 0


def test_send_rejects_bad_lane_and_too_long_content(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        fake, router = _api_router(app, {"*": [_ok("sess-api-0004")]})
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "x" * 8001}, headers=API_HDR)
        assert r.status_code == 400 and "8 000" in r.json()["detail"]
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "Chào", "lane": "bay"},
                        headers=API_HDR)
        assert r.status_code == 400
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "   "}, headers=API_HDR)
        assert r.status_code == 400
        assert fake.calls == [] and _api_count(app, "chat_messages") == 0
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "x" * 8000}, headers=API_HDR)
        assert r.status_code == 200, r.text
        assert router.wait_idle("agent:seo")


def test_issue_messages_include_issue_meta(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        _api_router(app, {"*": [_ok("sess-api-0005")]})
        app.state.ops.submit_six_line_goal(
            muc_tieu="Ra 3 video ngắn thử nghiệm",
            han="3 ngày",
            ngan_sach_vnd=500_000,
            rang_buoc="Không hứa thu nhập",
            xong_khi="Đạt 8/10",
            can_toi_duyet="Kịch bản cuối",
            preset_type="core_6_video_chain",
        )
        c = _api_db(app)
        try:
            code = str(c.execute("SELECT task_code FROM office_tasks ORDER BY rowid LIMIT 1").fetchone()[0])
        finally:
            c.close()
        r = client.get(f"/api/v5/chats/issue:{code}/messages")
        assert r.status_code == 200, r.text
        page = r.json()
        assert page["issue"]["task_code"] == code and "peer_reviews" in page["issue"]
        assert page["thread"]["thread_key"] == f"issue:{code}" and page["thread"]["task_code"] == code
        assert page["thread"]["has_session"] is False and page["messages"] == []
        assert _api_count(app, "chat_threads") == 0
        ghost = client.get("/api/v5/chats/issue:KHONG-CO/messages").json()
        assert ghost["issue"] is None and ghost["thread"]["thread_key"] == "issue:KHONG-CO"


def test_chat_stream_is_lock_free():
    assert web._is_lock_free_api_path("GET", "/api/v5/chats/agent:seo/stream") is True
    assert web._is_lock_free_api_path("GET", "/api/v5/chats/issue:T-01.2/stream") is True
    assert web._is_lock_free_api_path("POST", "/api/v5/chats/agent:seo/send") is False
    assert web._is_lock_free_api_path("POST", "/api/v5/chats/agent:seo/stream") is False
    assert web._is_lock_free_api_path("GET", "/api/v5/chats/agent:seo/messages") is False
    assert web._is_lock_free_api_path("GET", "/api/v5/chats") is False
    assert web._is_lock_free_api_path("GET", "/api/v5/chats/agent:../x/stream") is False
    assert web._is_lock_free_api_path("GET", "/api/v5/truc-ban/su-kien") is True
    assert "/api/v5/truc-ban/su-kien" in web._LOCK_FREE_API_PATHS
    assert web._is_lock_free_api_path("GET", "/api/v4/questions/q-0a1b2c3d") is True
    assert web._is_lock_free_api_path("GET", "/api/v4/questions/q-0a1b2c3d/tep/1") is True
    assert web._is_lock_free_api_path("POST", "/api/v4/questions/q-0a1b2c3d") is False


def test_chat_sse_reads_while_other_connection_writes(tmp_path, conn):
    db = str(tmp_path / "b.db")
    mid = cr.add_message(conn, "agent:seo", sender_type="agent", sender_slug="seo", content="Tin đã lưu")
    writer = sqlite3.connect(db, timeout=0.1, isolation_level=None)
    writer.execute("BEGIN IMMEDIATE")
    writer.execute(
        "INSERT INTO chat_messages (thread_key, sender_type, content, created_at) "
        "VALUES ('agent:seo', 'agent', 'Chưa commit', 'x')"
    )
    calls = {"n": 0}

    async def is_disconnected() -> bool:
        calls["n"] += 1
        return calls["n"] > 2

    async def collect() -> list[str]:
        out: list[str] = []
        async for chunk in web._chat_sse_events(db, "agent:seo", 0, is_disconnected, tick=0.01):
            out.append(chunk.decode("utf-8"))
        return out

    try:
        chunks = asyncio.run(asyncio.wait_for(collect(), 3))
    finally:
        writer.execute("ROLLBACK")
        writer.close()
    assert chunks[0] == "retry: 3000\n\n"
    tin = [c for c in chunks if "event: tin\n" in c]
    assert len(tin) == 1
    assert tin[0].startswith(f"id: {mid}\nevent: tin\ndata: ") and tin[0].endswith("\n\n")
    data = json.loads(tin[0].split("data: ", 1)[1])
    assert data["id"] == mid and data["content"] == "Tin đã lưu"
    assert "Chưa commit" not in "".join(chunks)
    status = [c for c in chunks if c.startswith("event: trang_thai\n")]
    assert len(status) == 1
    assert json.loads(status[0].split("data: ", 1)[1]) == {
        "run_status": "idle", "active_lane": "cli_stream", "unread_count": 1,
    }


def test_chat_sse_resumes_after_start_id_and_reports_status_change(tmp_path, conn):
    db = str(tmp_path / "b.db")
    first = cr.add_message(conn, "agent:seo", sender_type="owner", content="Một")
    second = cr.add_message(conn, "agent:seo", sender_type="agent", sender_slug="seo", content="Hai")
    ticks = {"n": 0}

    async def is_disconnected() -> bool:
        ticks["n"] += 1
        if ticks["n"] == 2:
            cr.update_thread(conn, "agent:seo", run_status="running")
        return ticks["n"] > 2

    async def collect() -> list[str]:
        return [c.decode("utf-8") async for c in
                web._chat_sse_events(db, "agent:seo", first, is_disconnected, tick=0.01)]

    chunks = asyncio.run(asyncio.wait_for(collect(), 3))
    tin = [c for c in chunks if "event: tin\n" in c]
    assert [json.loads(c.split("data: ", 1)[1])["id"] for c in tin] == [second]
    status = [json.loads(c.split("data: ", 1)[1])["run_status"] for c in chunks
              if c.startswith("event: trang_thai\n")]
    assert status == ["idle", "running"]


def test_schedule_route_lists_catalog(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        r = client.get("/api/v5/lich-tu-chay")
        assert r.status_code == 200, r.text
        body = r.json()
        assert body["ok"] is True
        lich = {row["ma"]: row for row in body["lich"]}
        assert lich["doi-soat-22h"] == {
            "ma": "doi-soat-22h", "vai": "so-lieu", "ky_nang": "doi-soat-doanh-thu",
            "mo_ta": "Đối soát doanh thu tiền thật VietQR/SePay 22:00",
        }
        assert "hen-gio" in body["vong_tuan"]


def test_emit_chat_choreo_runs_on_app_loop_and_swallows_errors(tmp_path):
    app = _api_app(tmp_path)
    emit = app.state.emit_chat_choreo

    def _count() -> int:
        c = _api_db(app)
        try:
            return int(c.execute(
                "SELECT COUNT(*) FROM choreography_events WHERE event_type LIKE 'chat_%'"
            ).fetchone()[0])
        finally:
            c.close()

    def _wait_count(n: int) -> int:
        tick = threading.Event()
        for _ in range(300):
            if _count() >= n:
                break
            tick.wait(0.01)
        return _count()

    emit(event_type="chat_started", from_slug="seo", bubble_text="Trước khi mở", payload={"thread_key": "agent:seo"})
    assert _count() == 1  # chưa có vòng lặp: ghi thẳng dưới db_lock
    with TestClient(app) as client:
        assert app.state.loop is not None
        worker = threading.Thread(
            target=emit,
            kwargs={"event_type": "chat_done", "from_slug": "seo", "bubble_text": "Xong",
                    "payload": {"thread_key": "agent:seo"}},
        )
        worker.start()
        worker.join(5)
        assert not worker.is_alive()
        assert _wait_count(2) == 2  # chạy trên vòng lặp của máy chủ, dưới khóa API
        emit(khong_co_tham_so_nay=1)  # lỗi bên trong không được lan ra luồng gọi
        # Khóa API xếp hàng theo thứ tự: tin sau lỗi ghi được nghĩa là lượt lỗi đã chạy xong và bị nuốt.
        emit(event_type="chat_error", from_slug="seo", bubble_text="Sau lỗi", payload={"thread_key": "agent:seo"})
        assert _wait_count(3) == 3
        assert client.get("/api/v5/chats").status_code == 200
    assert app.state.loop is None


# ---------------------------------------------------------------------------
# Đổi công ty đang chạy: chat theo công ty mới, mỗi DB đúng một router.
# ---------------------------------------------------------------------------
from ai_office.workspace_manager import init_company_workspace


def _two_companies(tmp_path: Path, monkeypatch) -> tuple[Path, Path]:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates" / "wiki").mkdir(parents=True, exist_ok=True)
    (eng / "templates" / "LUAT-CHUNG.md").write_text("# Luật chung\n", encoding="utf-8")
    ws_a = tmp_path / "workspaces" / "tra-viet"
    ws_b = tmp_path / "workspaces" / "my-pham-xanh"
    init_company_workspace(slug="tra-viet", display_name="Công Ty Trà Việt", workspace_path=ws_a,
                           industry_template="an-uong", engine_root=eng, enabled_modules=["sale-cskh"])
    init_company_workspace(slug="my-pham-xanh", display_name="Mỹ Phẩm Xanh Lab", workspace_path=ws_b,
                           industry_template="my-pham", engine_root=eng, enabled_modules=["facebook-ads"])
    return ws_a, ws_b


def _threads_in(db: Path) -> list[str]:
    c = sqlite3.connect(db)
    try:
        return [str(r[0]) for r in c.execute("SELECT thread_key FROM chat_threads")]
    finally:
        c.close()


def test_company_switch_moves_chat_router_and_schema(tmp_path, monkeypatch):
    ws_a, ws_b = _two_companies(tmp_path, monkeypatch)
    app = web.create_app(office_root=ws_a, enable_neural=False, seed_if_empty=False,
                         roster_preset="modular_v5", chu_secret=API_SECRET)
    first = app.state.chat_router
    fake = FakeSpawner({"*": [_ok("sess-ctyb-0001", "Dạ, Mỹ Phẩm Xanh đây.")]})
    made: list[cr.ChatRouter] = []

    def factory(**kw):
        router = cr.ChatRouter(**kw, spawn=fake, env_builder=lambda: {"PATH": ""},
                               claude_bin=lambda env: "claude")
        made.append(router)
        return router

    app.state.chat_router_factory = factory
    db_a = (ws_a / ".memory" / "office_brain.db").resolve()
    db_b = (ws_b / ".memory" / "office_brain.db").resolve()
    with TestClient(app) as client:
        assert client.post("/api/v4/workspaces/switch", json={"slug": "my-pham-xanh"}).status_code == 200
        assert len(made) == 1 and app.state.chat_router is made[0]
        second = made[0]
        assert Path(second.db_path).resolve() == db_b
        assert second.office_root.resolve() == ws_b.resolve()
        assert second.decisions_file.resolve() == (ws_b / "ops" / "DECISIONS.md").resolve()
        lst = client.get("/api/v5/chats")
        assert lst.status_code == 200 and lst.json()["threads"] == []  # bảng chat đã có ở DB mới

        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "Chào Mỹ Phẩm Xanh"},
                        headers=API_HDR)
        assert r.status_code == 200, r.text
        assert second.wait_idle("agent:seo")
        assert len(fake.calls) == 1 and Path(fake.calls[0][2]).resolve() == ws_b.resolve()
        assert [t["thread_key"] for t in client.get("/api/v5/chats").json()["threads"]] == ["agent:seo"]
        assert _threads_in(db_b) == ["agent:seo"]
        assert _threads_in(db_a) == []

        assert client.post("/api/v4/workspaces/switch", json={"slug": "tra-viet"}).status_code == 200
        assert app.state.chat_router is first
        assert client.get("/api/v5/chats").json()["threads"] == []
        assert client.post("/api/v4/workspaces/switch", json={"slug": "my-pham-xanh"}).status_code == 200
        assert app.state.chat_router is second and len(made) == 1  # không dựng lại router cho DB đã có
        assert [t["thread_key"] for t in client.get("/api/v5/chats").json()["threads"]] == ["agent:seo"]


def test_sse_start_id_falls_back_to_after_id():
    assert web._chat_sse_start_id("12", 5) == 12
    assert web._chat_sse_start_id(" 12 ", 5) == 12
    assert web._chat_sse_start_id("abc", 5) == 5
    assert web._chat_sse_start_id(None, 5) == 5
    assert web._chat_sse_start_id("", 7) == 7
    assert web._chat_sse_start_id(None, 0) == 0


def test_send_body_caps_rejected_by_pydantic(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        fake, _router = _api_router(app, {"*": [_ok("sess-api-0006")]})
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "x" * 64001}, headers=API_HDR)
        assert r.status_code == 422
        r = client.post("/api/v5/chats/agent:seo/send",
                        json={"content": "Chào", "decision_id": "D" * 201}, headers=API_HDR)
        assert r.status_code == 422
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "x" * 64000}, headers=API_HDR)
        assert r.status_code == 400 and "8 000" in r.json()["detail"]
        assert fake.calls == [] and _api_count(app, "chat_messages") == 0


# ---------------------------------------------------------------------------
# Rà soát cuối nhánh: che khóa theo giá trị, phân loại lệnh đọc/đăng, mã quyết định của phiếu,
# đếm chưa đọc, giữ `running`, vai hợp lệ, lỗi đủ chi tiết, tắt máy chủ.
# ---------------------------------------------------------------------------

SECRET_LINES = (
    "SEPAY_TOKEN=abc123def456ghi789",
    "CLOUDFLARE_TUNNEL_TOKEN=eyJabcdefghijklmnop",
    "Authorization: Bearer abcdefghijklmnop",
    '{"access_token": "EAAGabcdefghijk"}',
)
SECRET_VALUES = ("abc123def456ghi789", "eyJabcdefghijklmnop", "abcdefghijklmnop", "EAAGabcdefghijk")


@pytest.mark.parametrize("line", SECRET_LINES)
def test_add_message_redacts_chat_secret_patterns(conn, line):
    cr.add_message(conn, "agent:ceo", sender_type="agent", sender_slug="ceo", content=f"Cấu hình: {line}",
                   meta={"note": line, "nested": [{"value": line}]})
    row = conn.execute("SELECT content, meta_json FROM chat_messages").fetchone()
    for value in SECRET_VALUES:
        assert value not in row["content"], (line, row["content"])
        assert value not in row["meta_json"], (line, row["meta_json"])
    json.loads(row["meta_json"])
    assert "REDACTED" in row["content"]


def test_add_message_keeps_secret_names():
    out = cr.scrub_chat_text("SEPAY_TOKEN=abc123def456ghi789 và DB_PASSWORD: hunter2")
    assert "SEPAY_TOKEN=" in out and "DB_PASSWORD: " in out
    assert "abc123def456ghi789" not in out and "hunter2" not in out
    assert cr.scrub_chat_text("Authorization: Bearer abcdefghijklmnop") == "Authorization: Bearer «REDACTED_SECRET»"
    assert cr.scrub_chat_text('{"access_token": "EAAGabcdefghijk", "id": 1}') == (
        '{"access_token": "«REDACTED_SECRET»", "id": 1}'
    )
    assert cr.scrub_chat_text("viết 3 bài về token hóa dữ liệu") == "viết 3 bài về token hóa dữ liệu"


def test_meta_keys_named_like_secrets_are_redacted(conn):
    cr.add_message(conn, "agent:ceo", sender_type="tool", kind="tool_use", content="Gọi API",
                   meta={"input": {"token": "khong-co-mau-1234", "api_key": "khong-co-mau-5678", "so": 3}})
    meta = cr.list_messages(conn, "agent:ceo")["messages"][0]["meta"]
    assert meta["input"]["token"] == "«REDACTED_SECRET»"
    assert meta["input"]["api_key"] == "«REDACTED_SECRET»"
    assert meta["input"]["so"] == 3


def test_cli_output_redacts_env_secret_values_without_pattern(tmp_path):
    value = "chuoi-bi-mat-khong-mau-9f8e7d"  # không khớp mẫu nào: chỉ che được nhờ danh sách giá trị
    assert cr.scrub_chat_text(f"in ra {value}") == f"in ra {value}"
    fake = FakeSpawner({"seo": [{"lines": [
        l_init("sess-0001"),
        l_text(f"Giá trị là {value}"),
        l_tool_use("Bash", "tu1", {"command": f"echo {value}", "ghi_chu": value}),
        l_tool_result("tu1", f"{value}\n" + "y" * 3000),
        "dòng stderr lộ " + value,
        l_result(f"Hỏng vì {value}", is_error=True, sid="sess-0001"),
    ], "code": 1}]})
    router = cr.ChatRouter(
        db_path=tmp_path / "b.db", office_root=tmp_path, decisions_file=tmp_path / "ops" / "DECISIONS.md",
        spawn=fake, env_builder=lambda: ({"PATH": "", "MY_SECRET_ENV": value}, [value]),
        claude_bin=lambda env: "claude", emit=lambda **kw: None,
    )
    router.send("agent:seo", "kiểm tra")
    assert router.wait_idle("agent:seo")
    assert fake.calls[0][1]["MY_SECRET_ENV"] == value  # tiến trình con vẫn nhận đủ môi trường
    c = _db(tmp_path)
    try:
        rows = c.execute("SELECT kind, content, meta_json FROM chat_messages").fetchall()
    finally:
        c.close()
    kinds = {r["kind"] for r in rows}
    assert {"text", "tool_use", "tool_result", "error"} <= kinds
    for row in rows:
        assert value not in row["content"], row["content"]
        assert value not in row["meta_json"], row["meta_json"]
    err = next(r for r in rows if r["kind"] == "error")
    assert "dòng stderr lộ" in err["content"] and "Hỏng vì" in err["content"]


def test_default_env_keeps_secret_values(tmp_path, monkeypatch):
    from ai_office import headless_runner

    monkeypatch.setattr(headless_runner, "_read_company_slug", lambda root: "cty-thu")
    monkeypatch.setattr(headless_runner, "_build_env_and_secrets",
                        lambda slug, ws: ({"PATH": "", "X_ENV": "gia-tri-1234"}, ["gia-tri-1234"]))
    router = cr.ChatRouter(db_path=tmp_path / "b.db", office_root=tmp_path,
                           decisions_file=tmp_path / "ops" / "DECISIONS.md")
    env, secrets = router._build_env()
    assert env["X_ENV"] == "gia-tri-1234" and secrets == ("gia-tri-1234",)


READ_ONLY_PHRASES = (
    "đăng nhập facebook rồi đọc tin nhắn mới",
    "mở fanpage xem bài đăng hôm qua bao nhiêu like",
    "kiểm tra lịch đăng tuần này trên fb",
    "đăng ký tài khoản",
    "đăng xuất",
    "Đăng nhập Meta Business Suite xem lượt đăng tuần trước",
    "bài này đã đăng chưa",
)
PUBLISH_PHRASES = (
    "/dang-da-kenh-tu-dong T1",
    "/dang-da-kenh-tu-dong đăng nhập rồi xem",
    "đăng bài lên fanpage",
    "đăng video này lên tiktok",
    "hẹn giờ đăng bài thứ năm",
    "lên lịch đăng bài thứ năm",
    "post this to facebook",
    "publish bài viết",
    "xuất bản bài",
    # Phán quyết R9: "đăng" cả từ, kể cả không có tân ngữ theo sau.
    "đăng.",
    "Bài T1 duyệt rồi, đăng.",
    "nhớ đăng",
    "đăng: bài A",
    "Đăng, giúp anh",
    'đăng "bài A"',
    "đăng nhập xong thì đăng",
)


@pytest.mark.parametrize("text", READ_ONLY_PHRASES)
def test_read_requests_are_not_publish(text):
    assert not cr.is_publish_request(text)
    assert not cr.is_publish_request(unicodedata.normalize("NFD", text))


@pytest.mark.parametrize("text", PUBLISH_PHRASES)
def test_publish_requests_stay_publish(text):
    assert cr.is_publish_request(text)
    assert cr.is_publish_request(unicodedata.normalize("NFD", text.upper()))


@pytest.mark.parametrize("text", ("mở Meta Business Suite", "vào business suite xem", "đăng reels mới"))
def test_facebook_detection_knows_business_suite_and_reels(text):
    assert cr.is_facebook_request(text, False)


def _l2_ticket(c: sqlite3.Connection, code: str, decision_id: str | None, assignee: str = "social") -> None:
    c.execute("CREATE TABLE IF NOT EXISTS office_tasks (task_code TEXT PRIMARY KEY, title TEXT, status TEXT, "
              "assignee_slug TEXT, decision_id TEXT)")
    c.execute("INSERT OR REPLACE INTO office_tasks VALUES (?, ?, 'awaiting_ceo', ?, ?)",
              (code, f"Phiếu {code}", assignee, decision_id))
    c.commit()


def test_ticket_decision_id_unlocks_red_lane_without_request_id(l2):
    ws, c = l2
    (ws / "ops" / "DECISIONS.md").write_text(L2_DECISIONS + L2_D7_DUYET, encoding="utf-8")
    _l2_ticket(c, "T1", "D-7")
    p = _l2_plan(ws, c, "issue:T1", "/dang-da-kenh-tu-dong T1 tiktok")
    assert p["action"] == "queued" and p["path"] == "red_lane", p
    row = _outbox(c)[-1]
    assert json.loads(row["meta_json"])["decision_id"] == "D-7"
    assert "Chủ đã DUYỆT quyết định [D-7]" in row["content_text"]
    assert not _luot(ws).exists()


def test_ticket_decision_id_without_duyet_row_is_blocked(l2):
    ws, c = l2
    (ws / "ops" / "DECISIONS.md").write_text(L2_DECISIONS + L2_D7_CHO, encoding="utf-8")
    _l2_ticket(c, "T1", "D-7")
    p = _l2_plan(ws, c, "issue:T1", "/dang-da-kenh-tu-dong T1 tiktok")
    assert p["action"] == "blocked" and p["path"] == "red_lane"
    _l2_ticket(c, "T2", None)
    assert _l2_plan(ws, c, "issue:T2", "/dang-da-kenh-tu-dong T2 tiktok")["action"] == "blocked"
    assert _outbox(c) == []


def test_request_decision_id_wins_over_ticket(l2):
    ws, c = l2
    _l2_ticket(c, "T1", "D-404")
    p = _l2_plan(ws, c, "issue:T1", "/dang-da-kenh-tu-dong T1 tiktok", decision_id="D-9")
    assert p["action"] == "queued" and json.loads(_outbox(c)[-1]["meta_json"])["decision_id"] == "D-9"


def test_ticket_decision_id_never_used_for_facebook(l2):
    ws, c = l2
    _l2_ticket(c, L2_PHIEU, "D-9")  # D-9 có DUYỆT, nhưng phiếu có bài tuần: chỉ sổ của chủ quyết định
    p = _l2_plan(ws, c, f"issue:{L2_PHIEU}", "/dang-da-kenh-tu-dong đăng 2 bài tuần này")
    assert p["action"] == "blocked" and p["path"] == "facebook_1a"
    assert _outbox(c) == []


def test_unread_counts_only_agent_text_and_error(conn):
    key = "agent:ceo"
    cr.add_message(conn, key, sender_type="owner", content="chào")
    cr.add_message(conn, key, sender_type="tool", kind="tool_use", content="Read a.md")
    cr.add_message(conn, key, sender_type="tool", kind="tool_result", content="nội dung")
    cr.add_message(conn, key, sender_type="system", kind="status", content="Đã dừng")
    cr.add_message(conn, key, sender_type="system", kind="chrome_handoff", content="Đã giao")
    cr.add_message(conn, key, sender_type="system", kind="error", content="Lỗi hệ thống")
    cr.add_message(conn, key, sender_type="agent", kind="status", content="trạng thái")
    assert cr.get_thread(conn, key)["unread_count"] == 0
    cr.add_message(conn, key, sender_type="agent", sender_slug="ceo", content="Dạ em xong")
    cr.add_message(conn, key, sender_type="agent", sender_slug="ceo", kind="error", content="Trang lỗi")
    assert cr.get_thread(conn, key)["unread_count"] == 2


def test_desktop_reply_does_not_idle_a_running_thread(tmp_path):
    c = _db(tmp_path)
    try:
        cr.ensure_chat_schema(c)
        cr.link_inbox(c, 41, "agent:social")
        cr.update_thread(c, "agent:social", run_status="running")
        assert cr.on_desktop_reply(c, inbox_id=41, content="Xong việc Chrome", kind="hoan_tat") == "agent:social"
        assert cr.get_thread(c, "agent:social")["run_status"] == "running"
        assert [m["content"] for m in cr.list_messages(c, "agent:social")["messages"]] == ["Xong việc Chrome"]
        cr.update_thread(c, "agent:social", run_status="error")
        cr.on_desktop_reply(c, inbox_id=41, content="Báo thêm", kind="hoan_tat")
        assert cr.get_thread(c, "agent:social")["run_status"] == "error"
        cr.update_thread(c, "agent:social", run_status="awaiting_desktop_chrome")
        cr.on_desktop_reply(c, inbox_id=41, content="Xong hẳn", kind="hoan_tat")
        assert cr.get_thread(c, "agent:social")["run_status"] == "idle"
    finally:
        c.close()


def test_router_desktop_reply_during_lane1_turn_keeps_running(tmp_path):
    hang = {"lines": [l_init("sess-0001"), l_result("xong", sid="sess-0001")], "code": 0, "hang": True}
    fake = FakeSpawner({"social": [hang]})
    router = _router(tmp_path, fake)
    c = _db(tmp_path)
    try:
        cr.link_inbox(c, 77, "agent:social")
        router.send("agent:social", "viết caption")
        _wait_started(fake, 1)
        assert cr.on_desktop_reply(c, inbox_id=77, content="Claude Desktop báo xong", kind="hoan_tat")
        assert cr.get_thread(c, "agent:social")["run_status"] == "running"
        assert router.is_busy("agent:social")
    finally:
        c.close()
    fake.procs[0].release.set()
    assert router.wait_idle("agent:social")
    assert _thread(tmp_path, "agent:social")["run_status"] == "idle"


def test_ops_completed_never_overwrites_running(tmp_path):
    c = _db(tmp_path)
    try:
        cr.ensure_chat_schema(c)
        cr.update_thread(c, "issue:T-3", run_status="running")
        cr.on_ops_completed(c, task_code="T-3", evidence_url="https://fb.com/p/3")
        assert cr.get_thread(c, "issue:T-3")["run_status"] == "running"
        assert len(cr.list_messages(c, "issue:T-3")["messages"]) == 1
        cr.update_thread(c, "issue:T-3", run_status="awaiting_desktop_chrome")
        cr.on_ops_completed(c, task_code="T-3", evidence_url="https://fb.com/p/3")
        assert cr.get_thread(c, "issue:T-3")["run_status"] == "idle"
    finally:
        c.close()


@pytest.mark.parametrize("bad", ["--dangerously-skip-permissions", "SEO", "seo x", "", "a" * 80, "seo\n"])
def test_issue_thread_role_is_validated_before_argv(tmp_path, bad):
    c = _db(tmp_path)
    try:
        cr.ensure_chat_schema(c)
        _l2_ticket(c, "T-8", None, assignee=bad)
        assert cr.ensure_thread(c, "issue:T-8")["role_slug"] == "ceo"
        cr.ensure_thread(c, "issue:T-9")
        c.execute("UPDATE chat_threads SET role_slug = ? WHERE thread_key = 'issue:T-9'", (bad,))
        c.commit()
    finally:
        c.close()
    fake = FakeSpawner({"*": [_ok("sess-0001")]})
    router = _router(tmp_path, fake)
    for key in ("issue:T-8", "issue:T-9"):
        router.send(key, "làm tiếp")
        assert router.wait_idle(key)
    for cmd, *_rest in fake.calls:
        assert cmd[cmd.index("--agent") + 1] == "ceo"
        assert bad not in cmd[1:] or bad == ""
    assert cr.safe_role("seo") == "seo" and cr.safe_role(bad) == "ceo"
    assert cr.build_cli_command("claude", bad, None)[4] == "ceo"


def test_error_text_shows_result_and_tail():
    turn = cr._Turn(exit_code=1, result=cr.StreamEvent("result", text="Hết hạn mức hôm nay", is_error=True),
                    tail=["stderr: kết nối bị đóng"])
    text = turn.error_text()
    assert "Hết hạn mức hôm nay" in text and "stderr: kết nối bị đóng" in text
    only_tail = cr._Turn(exit_code=2, tail=["chỉ có đuôi"]).error_text()
    assert only_tail.endswith("\nchỉ có đuôi")
    same = cr._Turn(exit_code=1, result=cr.StreamEvent("result", text="lỗi y hệt", is_error=True),
                    tail=["lỗi y hệt"]).error_text()
    assert same.count("lỗi y hệt") == 1


def test_shutdown_stops_every_running_turn(tmp_path):
    hang = {"lines": [l_init("sess-0001"), l_result("xong", sid="sess-0001")], "code": 0, "hang": True}
    fake = FakeSpawner({"seo": [hang], "noi-dung": [hang]})
    router = _router(tmp_path, fake)
    assert router.shutdown() == 0
    router.send("agent:seo", "việc dài một")
    router.send("agent:noi-dung", "việc dài hai")
    _wait_started(fake, 2)
    assert router.shutdown() == 2
    assert all(p.terminated for p in fake.procs)
    for key in ("agent:seo", "agent:noi-dung"):
        assert router.is_busy(key) is False
        assert _thread(tmp_path, key)["run_status"] == "idle"
        assert any(m["content"] == cr.MSG_SHUTDOWN for m in _msgs(tmp_path, key))


def test_app_lifespan_shutdown_stops_chat_turns(tmp_path):
    app = _api_app(tmp_path)
    with TestClient(app) as client:
        hang = {"lines": [l_init("sess-api-0009"), l_text("Đang làm")], "hang": True}
        fake, router = _api_router(app, {"*": [hang]})
        r = client.post("/api/v5/chats/agent:seo/send", json={"content": "Việc dài"}, headers=API_HDR)
        assert r.status_code == 200, r.text
        _wait_started(fake, 1)
    assert fake.procs[0].terminated is True
    assert router.wait_idle("agent:seo")
    assert router.is_busy("agent:seo") is False


def test_desktop_reply_chat_sync_failure_is_logged(tmp_path, monkeypatch, caplog):
    import logging

    def boom(*a, **k):
        raise sqlite3.OperationalError("database is locked")

    monkeypatch.setattr(cr, "on_desktop_reply", boom)
    c = _db(tmp_path)
    try:
        with caplog.at_level(logging.WARNING, logger="ai_office.desktop_bridge"):
            rid = desktop_bridge.post_reply(c, content="Xong", inbox_id=12, kind="hoan_tat")
    finally:
        c.close()
    assert rid > 0
    recs = [r for r in caplog.records if r.name == "ai_office.desktop_bridge"]
    assert len(recs) == 1 and recs[0].levelno == logging.WARNING
    assert "#12" in recs[0].getMessage() and "OperationalError" in recs[0].getMessage()


def test_ops_completed_chat_sync_failure_is_logged(tmp_path, monkeypatch, caplog):
    import logging

    def boom(*a, **k):
        raise ValueError("khóa luồng lạ")

    monkeypatch.setattr(cr, "on_ops_completed", boom)
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        ops.submit_six_line_goal(
            muc_tieu="Ra 3 video ngắn thử nghiệm", han="3 ngày", ngan_sach_vnd=500_000,
            rang_buoc="Không hứa thu nhập", xong_khi="Đạt 8/10", can_toi_duyet="Kịch bản cuối",
            preset_type="core_6_video_chain",
        )
        code = str(store.conn.execute("SELECT task_code FROM office_tasks ORDER BY rowid LIMIT 1").fetchone()[0])
        store.conn.execute("UPDATE office_tasks SET status = 'awaiting_ops' WHERE task_code = ?", (code,))
        store.conn.commit()
        with caplog.at_level(logging.WARNING, logger="ai_office.office_ops"):
            ops.complete_ops_handoff(code, evidence_url="https://fb.com/p/9", operator_note="Lên rồi")
        status = store.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (code,)).fetchone()[0]
        assert status == "done"
    finally:
        store.conn.close()
    recs = [r for r in caplog.records if r.name == "ai_office.office_ops" and "luồng chat" in r.getMessage()]
    assert len(recs) == 1 and code in recs[0].getMessage() and "ValueError" in recs[0].getMessage()
