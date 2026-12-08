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
    router.send("agent:seo", "chào em")
    assert router.wait_idle("agent:seo")
    assert fake.calls == []
    assert _thread(tmp_path, "agent:seo")["run_status"] == "error"
    err = [m for m in _msgs(tmp_path, "agent:seo") if m["kind"] == "error"]
    assert err and "chưa tìm thấy lệnh claude" in err[0]["content"]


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
