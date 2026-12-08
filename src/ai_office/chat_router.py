"""Chat 2 làn: kho luồng chat và tin nhắn trong ``office_brain.db`` và bộ điều phối ``ChatRouter``.

Phần đọc ``stream-json`` của Claude CLI và mẫu xử lý lỗi phiên (``--resume`` hết hạn)
phỏng theo Paperclip (MIT, ``paperclipai/paperclip``), viết lại cho dự án này.

Các hàm lưu trữ nhận ``sqlite3.Connection`` và không giữ trạng thái. ``ChatRouter`` (Làn 1
``cli_stream``) chạy ``claude -p`` bằng ``subprocess.Popen`` trong một luồng nền cho mỗi lượt,
mỗi luồng nền mở kết nối SQLite riêng (lý do không dùng ``asyncio``: docs/30 mục A3).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import signal
import sqlite3
import subprocess
import sys
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable, Iterable, Protocol

from ai_office.security import redact_secrets
from ai_office.text_vn import nfc

LANES = ("cli_stream", "desktop_chrome")
RUN_STATUSES = ("idle", "running", "awaiting_desktop_chrome", "error")
SENDER_TYPES = ("owner", "agent", "tool", "system")
KINDS = ("text", "tool_use", "tool_result", "status", "chrome_handoff", "error")
PAGE_DEFAULT = 40
PAGE_MAX = 200
CONTEXT_MESSAGES = 8
MAX_CONTENT_CHARS = 20000
CONTEXT_LINE_CHARS = 600

KEEP: object = object()

_AGENT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_ISSUE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")

_ISSUE_COLUMNS = (
    "task_code", "title", "goal_title", "status", "assignee_slug", "reviewer_slug",
    "delegated_by", "skill_name", "budget_vnd", "deadline_str", "review_score",
    "review_round", "requires_ceo_approval", "ticket_type", "parent_task_code",
    "ops_evidence_url", "decision_id", "self_check_passed", "draft_output",
    "created_at", "updated_at",
)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%f")[:-3] + "Z"


def _row_factory(conn: sqlite3.Connection) -> None:
    if conn.row_factory is None:
        conn.row_factory = sqlite3.Row


def _table_columns(conn: sqlite3.Connection, table: str) -> set[str]:
    return {str(r[1]) for r in conn.execute(f"PRAGMA table_info({table})")}


def ensure_chat_schema(conn: sqlite3.Connection) -> None:
    _row_factory(conn)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS chat_threads (
            thread_key TEXT PRIMARY KEY,
            thread_type TEXT NOT NULL,
            role_slug TEXT NOT NULL,
            task_code TEXT,
            title TEXT NOT NULL DEFAULT '',
            claude_session_id TEXT,
            active_lane TEXT NOT NULL DEFAULT 'cli_stream',
            run_status TEXT NOT NULL DEFAULT 'idle',
            unread_count INTEGER NOT NULL DEFAULT 0,
            last_message_at TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS chat_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            thread_key TEXT NOT NULL,
            sender_type TEXT NOT NULL,
            sender_slug TEXT NOT NULL DEFAULT '',
            lane TEXT NOT NULL DEFAULT 'cli_stream',
            kind TEXT NOT NULL DEFAULT 'text',
            content TEXT NOT NULL,
            meta_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_chat_messages_thread
            ON chat_messages(thread_key, id);
        CREATE TABLE IF NOT EXISTS chat_inbox_links (
            inbox_id INTEGER PRIMARY KEY,
            thread_key TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """
    )
    conn.commit()


def parse_thread_key(thread_key: str) -> tuple[str, str]:
    key = str(thread_key or "")
    kind, sep, value = key.partition(":")
    if sep:
        if kind == "agent" and _AGENT_RE.fullmatch(value):
            return ("agent", value)
        if kind == "issue" and _ISSUE_RE.fullmatch(value):
            return ("issue", value)
    raise ValueError(
        "Khóa luồng chat không hợp lệ: cần dạng agent:<mã-vai> (chữ thường, số, gạch) "
        "hoặc issue:<mã-phiếu>."
    )


def _thread_dict(row: sqlite3.Row | None) -> dict[str, Any] | None:
    return dict(row) if row is not None else None


def get_thread(conn: sqlite3.Connection, thread_key: str) -> dict[str, Any] | None:
    _row_factory(conn)
    row = conn.execute("SELECT * FROM chat_threads WHERE thread_key = ?", (thread_key,)).fetchone()
    return _thread_dict(row)


def ensure_thread(conn: sqlite3.Connection, thread_key: str) -> dict[str, Any]:
    kind, value = parse_thread_key(thread_key)
    existing = get_thread(conn, thread_key)
    if existing is not None:
        return existing
    task_code: str | None = None
    role_slug = value
    title = value
    if kind == "issue":
        task_code = value
        role_slug = "ceo"
        try:
            row = conn.execute(
                "SELECT assignee_slug, title FROM office_tasks WHERE task_code = ?", (value,)
            ).fetchone()
        except sqlite3.OperationalError:
            row = None
        if row is not None:
            role_slug = str(row[0] or "ceo")
            title = str(row[1] or value)
    now = _now()
    conn.execute(
        "INSERT OR IGNORE INTO chat_threads (thread_key, thread_type, role_slug, task_code, "
        "title, last_message_at, created_at) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (thread_key, kind, role_slug, task_code, title, now, now),
    )
    conn.commit()
    return get_thread(conn, thread_key) or {}


def list_threads(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    _row_factory(conn)
    rows = conn.execute("SELECT * FROM chat_threads ORDER BY last_message_at DESC, thread_key").fetchall()
    return [dict(r) for r in rows]


def public_thread(thread: dict[str, Any]) -> dict[str, Any]:
    out = {k: v for k, v in thread.items() if k != "claude_session_id"}
    out["has_session"] = bool(thread.get("claude_session_id"))
    return out


def virtual_thread(thread_key: str) -> dict[str, Any]:
    kind, value = parse_thread_key(thread_key)
    now = _now()
    return public_thread(
        {
            "thread_key": thread_key,
            "thread_type": kind,
            "role_slug": value if kind == "agent" else "ceo",
            "task_code": value if kind == "issue" else None,
            "title": value,
            "claude_session_id": None,
            "active_lane": "cli_stream",
            "run_status": "idle",
            "unread_count": 0,
            "last_message_at": now,
            "created_at": now,
        }
    )


def _clean_meta(value: Any) -> Any:
    """``nfc`` + ``redact_secrets`` trên từng lá chuỗi (khóa dict giữ nguyên) để JSON luôn hợp lệ.

    Che khóa trên chuỗi JSON đã ghép có thể ăn mất dấu ngoặc kép đóng, làm hỏng ``meta_json``.
    """
    if isinstance(value, str):
        return redact_secrets(nfc(value))
    if isinstance(value, dict):
        return {k: _clean_meta(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_clean_meta(v) for v in value]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return redact_secrets(nfc(str(value)))


def add_message(
    conn: sqlite3.Connection,
    thread_key: str,
    *,
    sender_type: str,
    content: str,
    kind: str = "text",
    lane: str = "cli_stream",
    sender_slug: str = "",
    meta: dict[str, Any] | None = None,
) -> int:
    if sender_type not in SENDER_TYPES:
        raise ValueError("Loại người gửi không hợp lệ.")
    if kind not in KINDS:
        raise ValueError("Loại tin nhắn không hợp lệ.")
    if lane not in LANES:
        raise ValueError("Làn chat không hợp lệ.")
    text = redact_secrets(nfc(content)).strip()
    if not text:
        raise ValueError("Nội dung tin nhắn không được để trống.")
    text = text[:MAX_CONTENT_CHARS]
    meta_json = json.dumps(_clean_meta(meta or {}), ensure_ascii=False)
    ensure_thread(conn, thread_key)
    now = _now()
    cur = conn.execute(
        "INSERT INTO chat_messages (thread_key, sender_type, sender_slug, lane, kind, content, "
        "meta_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (thread_key, sender_type, nfc(sender_slug), lane, kind, text, meta_json, now),
    )
    bump = 0 if sender_type == "owner" else 1
    conn.execute(
        "UPDATE chat_threads SET last_message_at = ?, unread_count = unread_count + ? "
        "WHERE thread_key = ?",
        (now, bump, thread_key),
    )
    conn.commit()
    return int(cur.lastrowid)


def _message_dict(row: sqlite3.Row) -> dict[str, Any]:
    try:
        meta = json.loads(row["meta_json"] or "{}")
    except (TypeError, ValueError):
        meta = {}
    if not isinstance(meta, dict):
        meta = {"value": meta}
    return {
        "id": int(row["id"]),
        "thread_key": row["thread_key"],
        "sender_type": row["sender_type"],
        "sender_slug": row["sender_slug"],
        "lane": row["lane"],
        "kind": row["kind"],
        "content": row["content"],
        "meta": meta,
        "created_at": row["created_at"],
    }


def list_messages(
    conn: sqlite3.Connection,
    thread_key: str,
    *,
    before_id: int | None = None,
    after_id: int | None = None,
    limit: int = PAGE_DEFAULT,
) -> dict[str, Any]:
    _row_factory(conn)
    lim = max(1, min(int(limit), PAGE_MAX))
    if after_id is not None:
        rows = conn.execute(
            "SELECT * FROM chat_messages WHERE thread_key = ? AND id > ? ORDER BY id ASC LIMIT ?",
            (thread_key, int(after_id), lim + 1),
        ).fetchall()
        has_more = len(rows) > lim
        rows = rows[:lim]
    else:
        if before_id is not None:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE thread_key = ? AND id < ? "
                "ORDER BY id DESC LIMIT ?",
                (thread_key, int(before_id), lim + 1),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT * FROM chat_messages WHERE thread_key = ? ORDER BY id DESC LIMIT ?",
                (thread_key, lim + 1),
            ).fetchall()
        has_more = len(rows) > lim
        rows = list(reversed(rows[:lim]))
    return {"messages": [_message_dict(r) for r in rows], "has_more": has_more}


def mark_read(conn: sqlite3.Connection, thread_key: str) -> None:
    conn.execute("UPDATE chat_threads SET unread_count = 0 WHERE thread_key = ?", (thread_key,))
    conn.commit()


def update_thread(
    conn: sqlite3.Connection,
    thread_key: str,
    *,
    run_status: str | None = None,
    active_lane: str | None = None,
    claude_session_id: str | None | object = KEEP,
) -> None:
    if run_status is not None and run_status not in RUN_STATUSES:
        raise ValueError("Trạng thái chạy không hợp lệ.")
    if active_lane is not None and active_lane not in LANES:
        raise ValueError("Làn chat không hợp lệ.")
    ensure_thread(conn, thread_key)
    sets: list[str] = []
    params: list[Any] = []
    if run_status is not None:
        sets.append("run_status = ?")
        params.append(run_status)
    if active_lane is not None:
        sets.append("active_lane = ?")
        params.append(active_lane)
    if claude_session_id is not KEEP:
        sets.append("claude_session_id = ?")
        params.append(claude_session_id)
    if not sets:
        return
    params.append(thread_key)
    conn.execute(f"UPDATE chat_threads SET {', '.join(sets)} WHERE thread_key = ?", params)
    conn.commit()


def recent_context(conn: sqlite3.Connection, thread_key: str, n: int = CONTEXT_MESSAGES) -> str:
    _row_factory(conn)
    n = max(1, int(n))
    rows = conn.execute(
        "SELECT * FROM chat_messages WHERE thread_key = ? "
        "AND kind IN ('text', 'chrome_handoff', 'error') ORDER BY id DESC LIMIT ?",
        (thread_key, n),
    ).fetchall()
    lines = [f"Ngữ cảnh {n} tin gần nhất của luồng này:"]
    for row in reversed(rows):
        if row["sender_type"] == "owner":
            who = "Chủ"
        elif row["sender_type"] == "system":
            who = "Hệ thống"
        else:
            who = row["sender_slug"] or "agent"
        body = str(row["content"])[:CONTEXT_LINE_CHARS]
        lines.append(f"{who}: {body}")
    return "\n".join(lines)


def issue_meta(conn: sqlite3.Connection, task_code: str) -> dict[str, Any] | None:
    _row_factory(conn)
    try:
        have = _table_columns(conn, "office_tasks")
    except sqlite3.Error:
        return None
    cols = [c for c in _ISSUE_COLUMNS if c in have]
    if "task_code" not in cols:
        return None
    row = conn.execute(
        f"SELECT {', '.join(cols)} FROM office_tasks WHERE task_code = ?", (task_code,)
    ).fetchone()
    if row is None:
        return None
    out: dict[str, Any] = {c: row[c] for c in cols}
    reviews: list[dict[str, Any]] = []
    try:
        for r in conn.execute(
            "SELECT reviewer_slug, review_round, total_score, passed, created_at "
            "FROM peer_reviews WHERE task_code = ? ORDER BY id ASC",
            (task_code,),
        ):
            reviews.append(
                {
                    "reviewer_slug": r["reviewer_slug"],
                    "review_round": r["review_round"],
                    "total_score": r["total_score"],
                    "passed": r["passed"],
                    "created_at": r["created_at"],
                }
            )
    except sqlite3.OperationalError:
        pass
    out["peer_reviews"] = reviews
    return out


def link_inbox(conn: sqlite3.Connection, inbox_id: int, thread_key: str) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO chat_inbox_links (inbox_id, thread_key, created_at) VALUES (?, ?, ?)",
        (int(inbox_id), thread_key, _now()),
    )
    conn.commit()


def thread_for_inbox(conn: sqlite3.Connection, inbox_id: int) -> str | None:
    row = conn.execute(
        "SELECT thread_key FROM chat_inbox_links WHERE inbox_id = ?", (int(inbox_id),)
    ).fetchone()
    return str(row[0]) if row is not None else None


# ---------------------------------------------------------------------------
# Làn 1 `cli_stream`: chạy `claude -p --no-chrome --agent <vai>` theo luồng.
# ---------------------------------------------------------------------------

UNKNOWN_SESSION_RE = re.compile(
    r"no conversation found with session id|unknown session|session .* not found|"
    r"not a valid UUID|--resume requires a valid session|is not a UUID|"
    r"does not match any session title",
    re.IGNORECASE,
)

SESSION_ID_RE = re.compile(r"^[A-Za-z0-9_-]{8,128}$")

TOOL_INPUT_PREVIEW_CHARS = 400
TOOL_RESULT_CHARS = 2000
ERROR_TAIL_LINES = 20
TOOL_EMIT_INTERVAL_SEC = 5.0
WORKER_DB_TIMEOUT_SEC = 10
CLI_TURN_TIMEOUT_S = 1800
KILL_WAIT_SEC = 5.0
VN_TZ = timezone(timedelta(hours=7), "ICT")

MSG_NO_CLAUDE = "Máy chủ chưa tìm thấy lệnh claude; nhờ người cài đặt kiểm tra Claude Code."
MSG_STOPPED = "Đã dừng theo lệnh của chủ."
MSG_TIMEOUT = "Lượt chạy quá 30 phút nên em đã dừng."
MSG_RESTARTED = "Máy chủ vừa khởi động lại khi luồng đang chạy; gửi lại nếu cần."
MSG_SESSION_RENEWED = "Phiên cũ của {role} không còn; em mở phiên mới kèm 8 tin gần nhất."
MSG_BUSY = "Luồng này đang chạy; bấm Dừng rồi gửi lại."


def is_unknown_session_error(text: str) -> bool:
    return bool(UNKNOWN_SESSION_RE.search(str(text or "")))


def valid_session_id(value: Any) -> str | None:
    """Trả mã phiên nếu khớp ``SESSION_ID_RE`` (toàn chuỗi), còn lại coi như chưa có phiên."""
    if isinstance(value, str) and SESSION_ID_RE.fullmatch(value):
        return value
    return None


def build_cli_command(claude_bin: str, role_slug: str, session_id: str | None) -> list[str]:
    """Lệnh Làn 1. Lời nhắc KHÔNG nằm trong argv: nó đi qua stdin (phán quyết R3)."""
    cmd = [
        claude_bin, "-p", "--no-chrome", "--agent", role_slug,
        "--output-format", "stream-json", "--verbose",
    ]
    sid = valid_session_id(session_id)
    if sid:
        cmd += ["--resume", sid]
    return cmd


@dataclass(frozen=True)
class StreamEvent:
    type: str
    text: str = ""
    session_id: str = ""
    tool_name: str = ""
    tool_input: Any = None
    tool_use_id: str = ""
    is_error: bool = False


def _json_object(line: str) -> dict[str, Any] | None:
    s = str(line or "").strip()
    if not s.startswith("{"):
        return None
    try:
        obj = json.loads(s)
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def _content_blocks(obj: dict[str, Any]) -> list[dict[str, Any]]:
    msg = obj.get("message")
    content = msg.get("content") if isinstance(msg, dict) else None
    if isinstance(content, str):
        return [{"type": "text", "text": content}]
    if isinstance(content, list):
        return [b for b in content if isinstance(b, dict)]
    return []


def _tool_result_text(content: Any) -> str:
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        parts: list[str] = []
        for part in content:
            if isinstance(part, str):
                parts.append(part)
            elif isinstance(part, dict) and part.get("type") == "text":
                parts.append(str(part.get("text") or ""))
        return "\n".join(p for p in parts if p)
    return _json_dump(content)


def _json_dump(value: Any) -> str:
    return json.dumps(value, ensure_ascii=False, default=str)


def _events_from_object(obj: dict[str, Any]) -> list[StreamEvent]:
    kind = obj.get("type")
    if kind == "system":
        sid = str(obj.get("session_id") or "")
        if obj.get("subtype") == "init" and sid:
            return [StreamEvent("session", session_id=sid)]
        return []
    if kind == "assistant":
        out: list[StreamEvent] = []
        for block in _content_blocks(obj):
            btype = block.get("type")
            if btype == "text":
                text = str(block.get("text") or "")
                if text.strip():
                    out.append(StreamEvent("text", text=text))
            elif btype == "tool_use":
                out.append(
                    StreamEvent(
                        "tool_use",
                        tool_name=str(block.get("name") or ""),
                        tool_input=block.get("input"),
                        tool_use_id=str(block.get("id") or ""),
                    )
                )
        return out
    if kind == "user":
        return [
            StreamEvent(
                "tool_result",
                text=_tool_result_text(block.get("content")),
                tool_use_id=str(block.get("tool_use_id") or ""),
                is_error=bool(block.get("is_error")),
            )
            for block in _content_blocks(obj)
            if block.get("type") == "tool_result"
        ]
    if kind == "result":
        return [
            StreamEvent(
                "result",
                text=str(obj.get("result") or ""),
                session_id=str(obj.get("session_id") or ""),
                is_error=bool(obj.get("is_error")),
            )
        ]
    return []


def parse_stream_line(line: str) -> list[StreamEvent]:
    obj = _json_object(line)
    return _events_from_object(obj) if obj is not None else []


class ChatBusyError(RuntimeError):
    """Luồng đang có lượt chạy; chủ cần bấm Dừng rồi gửi lại."""


class ProcLike(Protocol):
    stdout: Iterable[str]

    def wait(self, timeout: float | None = None) -> int: ...

    def terminate(self) -> None: ...

    def poll(self) -> int | None: ...


# (cmd, env, cwd, prompt) — lời nhắc được ghi vào stdin của tiến trình con (phán quyết R3).
SpawnFn = Callable[[list[str], dict[str, str], Path, str], ProcLike]


def _env_get_ci(env: dict[str, str], key: str) -> str | None:
    target = key.upper()
    for k, v in env.items():
        if k.upper() == target:
            return v
    return None


def _no_window_flags() -> int:
    return getattr(subprocess, "CREATE_NO_WINDOW", 0) if sys.platform == "win32" else 0


def _taskkill_path() -> str:
    # Đường tuyệt đối trong System32: không để một `taskkill.exe` lạ trong thư mục làm việc chen vào.
    root = os.environ.get("SystemRoot") or os.environ.get("WINDIR") or r"C:\Windows"
    return os.path.join(root, "System32", "taskkill.exe")


class _PopenProc:
    """Bọc ``subprocess.Popen``: ``terminate()`` giết cả cây tiến trình (công cụ, MCP con)."""

    def __init__(self, popen: subprocess.Popen[str]) -> None:
        self._popen = popen
        self.pid = popen.pid
        self.stdout: Iterable[str] = popen.stdout if popen.stdout is not None else iter(())

    def wait(self, timeout: float | None = None) -> int:
        return int(self._popen.wait(timeout=timeout))

    def poll(self) -> int | None:
        return self._popen.poll()

    def terminate(self) -> None:
        self.kill_tree()

    def kill_tree(self) -> None:
        if sys.platform == "win32":
            try:
                subprocess.run(  # noqa: S603 — đường tuyệt đối, đối số cố định
                    [_taskkill_path(), "/T", "/F", "/PID", str(self.pid)],
                    stdin=subprocess.DEVNULL,
                    stdout=subprocess.DEVNULL,
                    stderr=subprocess.DEVNULL,
                    creationflags=_no_window_flags(),
                    timeout=15,
                    check=False,
                )
            except (OSError, subprocess.SubprocessError):
                pass
        else:
            try:
                os.killpg(self.pid, signal.SIGTERM)  # start_new_session=True → pgid == pid
            except OSError:
                pass
        try:
            self._popen.terminate()
        except OSError:
            pass


def _default_spawn(cmd: list[str], env: dict[str, str], cwd: Path, prompt: str) -> ProcLike:
    extra: dict[str, Any] = {}
    if sys.platform == "win32":
        extra["creationflags"] = _no_window_flags()
    else:
        extra["start_new_session"] = True
    popen = subprocess.Popen(  # noqa: S603 — danh sách đối số, không qua shell
        cmd,
        env=env,
        cwd=str(cwd),
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        **extra,
    )
    stdin = popen.stdin
    if stdin is not None:
        # Ghi ở luồng phụ: `_default_spawn` trả về ngay nên tiến trình được đăng ký (Dừng được)
        # và bộ hẹn giờ được bật kể cả khi tiến trình con không bao giờ đọc stdin.
        threading.Thread(
            target=_write_prompt, args=(stdin, prompt), name="chat-stdin", daemon=True
        ).start()
    return _PopenProc(popen)


def _write_prompt(stdin: Any, prompt: str) -> None:
    try:
        # Ghi byte UTF-8 thẳng vào bộ đệm để giữ nguyên "\n" (không đổi thành CRLF trên Windows).
        stdin.buffer.write(prompt.encode("utf-8"))
        stdin.buffer.flush()
    except (OSError, ValueError):
        pass  # tiến trình con thoát sớm hoặc bị giết; lỗi của nó sẽ nằm trong stdout
    finally:
        try:
            stdin.close()
        except (OSError, ValueError):
            pass


def _default_claude_bin(env: dict[str, str]) -> str | None:
    return shutil.which("claude", path=_env_get_ci(env, "PATH"))


def _vn_now() -> datetime:
    return datetime.now(VN_TZ)


def _terminate(proc: ProcLike) -> None:
    try:
        proc.terminate()
    except Exception:  # noqa: BLE001 — tiến trình có thể đã thoát
        pass


def _wait_briefly(proc: ProcLike, timeout: float = KILL_WAIT_SEC) -> None:
    try:
        proc.wait(timeout=timeout)
    except Exception:  # noqa: BLE001 — TimeoutExpired hoặc tiến trình lạ; không chặn luồng nền
        pass


def _close_stdout(proc: ProcLike) -> None:
    close = getattr(proc.stdout, "close", None)
    if callable(close):
        try:
            close()
        except Exception:  # noqa: BLE001
            pass


@dataclass
class _Turn:
    exit_code: int = 0
    stopped: bool = False
    timed_out: bool = False
    result: StreamEvent | None = None
    tail: list[str] = field(default_factory=list)

    def failed(self) -> bool:
        return self.exit_code != 0 or (self.result is not None and self.result.is_error)

    def unknown_session(self) -> bool:
        result_text = self.result.text if self.result is not None else ""
        return is_unknown_session_error(result_text) or is_unknown_session_error("\n".join(self.tail))

    def error_text(self) -> str:
        detail = "\n".join(self.tail).strip()
        if not detail and self.result is not None:
            detail = self.result.text.strip()
        head = f"Lượt chạy Claude CLI không thành công (mã thoát {self.exit_code})."
        return f"{head}\n{detail}" if detail else head


class ChatRouter:
    """Điều phối chat theo luồng. Làn 1: mỗi lượt một luồng nền chạy ``claude -p``.

    "Đang bận" dựa vào luồng nền còn sống, không dựa vào cột ``run_status`` trong DB.
    """

    def __init__(
        self,
        *,
        db_path: str | Path,
        office_root: Path,
        decisions_file: Path,
        spawn: SpawnFn | None = None,
        env_builder: Callable[[], dict[str, str]] | None = None,
        claude_bin: Callable[[dict[str, str]], str | None] | None = None,
        emit: Callable[..., Any] | None = None,
        now: Callable[[], datetime] | None = None,
        turn_timeout_s: float = CLI_TURN_TIMEOUT_S,
    ) -> None:
        self.db_path = str(db_path)
        self.office_root = Path(office_root)
        self.decisions_file = Path(decisions_file)
        self._spawn: SpawnFn = spawn or _default_spawn
        self._env_builder: Callable[[], dict[str, str]] = env_builder or self._default_env
        self._claude_bin: Callable[[dict[str, str]], str | None] = claude_bin or _default_claude_bin
        self._emit_fn = emit
        self.now: Callable[[], datetime] = now or _vn_now
        self.turn_timeout_s = float(turn_timeout_s)
        # RLock: `send` giữ khóa khi gọi `_fail_safely` → `_finish` (cũng lấy khóa).
        # Thứ tự khóa luôn là: khóa router → SQLite; không chỗ nào giữ giao dịch SQLite rồi mới lấy khóa.
        self._lock = threading.RLock()
        self._workers: dict[str, threading.Thread] = {}  # luồng nền đang giữ "bận"
        self._last_worker: dict[str, threading.Thread] = {}  # để `wait_idle` join kể cả khi đã nhả "bận"
        self._procs: dict[str, ProcLike] = {}
        self._stop_requested: set[str] = set()
        self._last_tool_emit: dict[str, float] = {}
        conn = self._connect()
        try:
            ensure_chat_schema(conn)
            self._reset_stale_running(conn)
        finally:
            conn.close()

    # ----- hạ tầng -----

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=WORKER_DB_TIMEOUT_SEC)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=10000")
        return conn

    def _default_env(self) -> dict[str, str]:
        from ai_office.headless_runner import _read_company_slug, build_headless_claude_env

        return build_headless_claude_env(_read_company_slug(self.office_root), self.office_root)

    def _reset_stale_running(self, conn: sqlite3.Connection) -> None:
        rows = conn.execute(
            "SELECT thread_key, active_lane FROM chat_threads WHERE run_status = 'running'"
        ).fetchall()
        for row in rows:
            key = str(row["thread_key"])
            lane = row["active_lane"] if row["active_lane"] in LANES else "cli_stream"
            try:
                add_message(conn, key, sender_type="system", kind="status", lane=lane,
                            content=MSG_RESTARTED)
            except ValueError:
                pass
            conn.execute("UPDATE chat_threads SET run_status = 'idle' WHERE thread_key = ?", (key,))
            conn.commit()

    def _alive(self, thread_key: str) -> bool:
        worker = self._workers.get(thread_key)
        return worker is not None and worker.is_alive()

    def _emit(self, event_type: str, role: str, bubble_text: str, thread_key: str) -> None:
        if self._emit_fn is None:
            return
        try:
            self._emit_fn(
                event_type=event_type,
                from_slug=role,
                bubble_text=bubble_text,
                payload={"thread_key": thread_key},
            )
        except Exception:  # noqa: BLE001 — nhịp 2D/3D không được làm hỏng lượt chat
            pass

    def _emit_tool(self, thread_key: str, role: str, tool_name: str) -> None:
        now = time.monotonic()
        with self._lock:
            last = self._last_tool_emit.get(thread_key)
            if last is not None and now - last < TOOL_EMIT_INTERVAL_SEC:
                return
            self._last_tool_emit[thread_key] = now
        self._emit("chat_tool", role, f"Đang dùng công cụ {tool_name}".strip(), thread_key)

    # ----- giao diện công khai -----

    @staticmethod
    def _choose_lane(lane: str) -> str:
        if lane in ("auto", "cli_stream"):
            return "cli_stream"
        raise ValueError("Làn chat không hợp lệ: cần auto hoặc cli_stream.")

    def send(
        self,
        thread_key: str,
        content: str,
        *,
        lane: str = "auto",
        decision_id: str | None = None,
    ) -> dict[str, Any]:
        parse_thread_key(thread_key)
        text = nfc(str(content or "")).strip()
        if not text:
            raise ValueError("Nội dung tin nhắn không được để trống.")
        chosen = self._choose_lane(lane)
        with self._lock:
            if self._alive(thread_key):
                raise ChatBusyError(MSG_BUSY)
            conn = self._connect()
            try:
                message_id = add_message(conn, thread_key, sender_type="owner", content=text,
                                         lane=chosen)
                update_thread(conn, thread_key, run_status="running", active_lane=chosen)
            finally:
                conn.close()
            self._stop_requested.discard(thread_key)
            worker = threading.Thread(
                target=self._cli_worker,
                args=(thread_key, text),
                name=f"chat-{thread_key}",
                daemon=True,
            )
            self._workers[thread_key] = worker
            self._last_worker[thread_key] = worker
            try:
                worker.start()
            except RuntimeError:
                self._workers.pop(thread_key, None)
                self._fail_safely(None, thread_key, "", RuntimeError("không mở được luồng nền"))
                raise
        return {"message_id": message_id, "lane": chosen, "run_status": "running"}

    def stop(self, thread_key: str) -> bool:
        with self._lock:
            if not self._alive(thread_key):
                return False
            self._stop_requested.add(thread_key)
            proc = self._procs.get(thread_key)
        if proc is not None:
            _terminate(proc)
        return True

    def wait_idle(self, thread_key: str, timeout: float = 5.0) -> bool:
        with self._lock:
            worker = self._last_worker.get(thread_key)
        if worker is None:
            return True
        worker.join(timeout)
        return not worker.is_alive()

    def is_busy(self, thread_key: str) -> bool:
        with self._lock:
            return self._alive(thread_key)

    # ----- luồng nền Làn 1 -----

    def _first_turn_prompt(
        self, conn: sqlite3.Connection, thread: dict[str, Any], content: str
    ) -> str:
        if thread.get("thread_type") != "issue":
            return content
        code = str(thread.get("task_code") or "")
        meta = issue_meta(conn, code) if code else None
        title = str((meta or {}).get("title") or thread.get("title") or code)
        status = str((meta or {}).get("status") or "chưa rõ")
        return f"[Phiếu {code}] {title}\nTrạng thái: {status}\nChỉ đạo của chủ:\n{content}"

    def _cli_worker(self, thread_key: str, content: str) -> None:
        conn: sqlite3.Connection | None = None
        role = ""
        try:
            conn = self._connect()
            thread = ensure_thread(conn, thread_key)
            role = str(thread.get("role_slug") or "ceo")
            self._emit("chat_started", role, "Nhận chỉ đạo mới của chủ qua chat.", thread_key)
            env = dict(self._env_builder())
            claude = self._claude_bin(env)
            if not claude:
                self._finish(conn, thread_key, role, "error", MSG_NO_CLAUDE)
                return
            session_id = valid_session_id(thread.get("claude_session_id"))
            prompt = content if session_id else self._first_turn_prompt(conn, thread, content)
            turn = self._run_turn(conn, thread_key, role, claude, env, prompt, session_id)
            if (
                session_id
                and not turn.stopped
                and not turn.timed_out
                and turn.exit_code != 0
                and turn.unknown_session()
            ):
                update_thread(conn, thread_key, claude_session_id=None)
                add_message(conn, thread_key, sender_type="system", kind="status",
                            content=MSG_SESSION_RENEWED.format(role=role))
                retry_prompt = (
                    recent_context(conn, thread_key)
                    + "\n\n"
                    + self._first_turn_prompt(conn, thread, content)
                )
                turn = self._run_turn(conn, thread_key, role, claude, env, retry_prompt, None)
            if turn.stopped:
                self._finish(conn, thread_key, role, "stopped")
            elif turn.timed_out:
                self._finish(conn, thread_key, role, "error", MSG_TIMEOUT)
            elif turn.failed():
                self._finish(conn, thread_key, role, "error", turn.error_text())
            else:
                self._finish(conn, thread_key, role, "done")
        except Exception as exc:  # noqa: BLE001 — không bao giờ để luồng kẹt `running`
            self._fail_safely(conn, thread_key, role, exc)
        finally:
            if conn is not None:
                conn.close()
            with self._lock:
                # Chỉ dọn khi `_finish` chưa nhả "bận" (một lượt mới có thể đã đăng ký khóa này).
                if self._workers.get(thread_key) is threading.current_thread():
                    del self._workers[thread_key]
                    self._procs.pop(thread_key, None)
                    self._stop_requested.discard(thread_key)

    def _run_turn(
        self,
        conn: sqlite3.Connection,
        thread_key: str,
        role: str,
        claude: str,
        env: dict[str, str],
        prompt: str,
        session_id: str | None,
    ) -> _Turn:
        turn = _Turn()
        with self._lock:
            if thread_key in self._stop_requested:
                turn.stopped = True
                return turn
        proc = self._spawn(build_cli_command(claude, role, session_id), env, self.office_root,
                           prompt)
        with self._lock:
            self._procs[thread_key] = proc
            stop_now = thread_key in self._stop_requested
        if stop_now:
            _terminate(proc)

        def _on_timeout() -> None:
            turn.timed_out = True
            _terminate(proc)

        watchdog = threading.Timer(self.turn_timeout_s, _on_timeout)
        watchdog.daemon = True
        watchdog.start()
        tail: deque[str] = deque(maxlen=ERROR_TAIL_LINES)
        try:
            for raw in proc.stdout:
                line = str(raw).rstrip("\r\n")
                obj = _json_object(line)
                if obj is None:
                    if line.strip():
                        tail.append(line)
                    continue
                for event in _events_from_object(obj):
                    if event.type == "result":
                        turn.result = event
                    else:
                        self._store_event(conn, thread_key, role, event)
            turn.exit_code = int(proc.wait())
        except BaseException:
            _terminate(proc)
            _wait_briefly(proc)
            raise
        finally:
            watchdog.cancel()
            with self._lock:
                self._procs.pop(thread_key, None)
                turn.stopped = thread_key in self._stop_requested
            _close_stdout(proc)
        turn.tail = list(tail)
        return turn

    def _store_event(
        self, conn: sqlite3.Connection, thread_key: str, role: str, event: StreamEvent
    ) -> None:
        if event.type == "session":
            update_thread(conn, thread_key, claude_session_id=event.session_id)
        elif event.type == "text":
            add_message(conn, thread_key, sender_type="agent", sender_slug=role,
                        content=event.text)
        elif event.type == "tool_use":
            raw_input = redact_secrets(nfc(_json_dump(event.tool_input)))
            name = event.tool_name or "công cụ"
            meta_input: Any = (
                event.tool_input if len(raw_input) <= MAX_CONTENT_CHARS
                else raw_input[:MAX_CONTENT_CHARS]
            )
            add_message(
                conn, thread_key, sender_type="tool", sender_slug=role, kind="tool_use",
                content=f"{name} {raw_input[:TOOL_INPUT_PREVIEW_CHARS]}",
                meta={"tool_use_id": event.tool_use_id, "input": meta_input},
            )
            self._emit_tool(thread_key, role, name)
        elif event.type == "tool_result":
            body = redact_secrets(nfc(event.text)).strip()[:TOOL_RESULT_CHARS]
            add_message(
                conn, thread_key, sender_type="tool", sender_slug=role, kind="tool_result",
                content=body or "(công cụ không trả nội dung)",
                meta={"tool_use_id": event.tool_use_id, "is_error": event.is_error},
            )

    def _finish(
        self,
        conn: sqlite3.Connection,
        thread_key: str,
        role: str,
        outcome: str,
        detail: str = "",
    ) -> None:
        # Nhả "bận" TRƯỚC khi ghi trạng thái cuối, trong cùng vùng khóa mà `send` dùng để kiểm
        # "bận": ai thấy luồng đã `idle` rồi bấm Gửi ngay sẽ không nhận ChatBusyError, và `send`
        # mới không thể chen giữa lúc nhả "bận" và lúc ghi `idle` (nên không ghi đè `running`).
        with self._lock:
            if self._workers.get(thread_key) is threading.current_thread():
                del self._workers[thread_key]
            self._stop_requested.discard(thread_key)
            if outcome == "stopped":
                add_message(conn, thread_key, sender_type="system", kind="status",
                            content=MSG_STOPPED)
                update_thread(conn, thread_key, run_status="idle")
            elif outcome == "done":
                update_thread(conn, thread_key, run_status="idle")
            else:
                add_message(conn, thread_key, sender_type="system", kind="error", content=detail)
                update_thread(conn, thread_key, run_status="error")
        if outcome == "stopped":
            self._emit("chat_done", role, MSG_STOPPED, thread_key)
        elif outcome == "done":
            self._emit("chat_done", role, "Xong lượt trả lời trong chat.", thread_key)
        else:
            self._emit("chat_error", role, "Lượt chat gặp lỗi; chủ xem chi tiết trong luồng.",
                       thread_key)

    def _fail_safely(
        self,
        conn: sqlite3.Connection | None,
        thread_key: str,
        role: str,
        exc: BaseException,
    ) -> None:
        detail = f"Lỗi khi chạy lượt chat của {role or 'agent'}: {type(exc).__name__}: {exc}"
        if conn is not None:
            try:
                conn.rollback()
                self._finish(conn, thread_key, role, "error", detail)
                return
            except Exception:  # noqa: BLE001 — thử lại bằng kết nối mới
                pass
        fresh: sqlite3.Connection | None = None
        try:
            fresh = self._connect()
            self._finish(fresh, thread_key, role, "error", detail)
        except Exception:  # noqa: BLE001 — bước cuối; khởi động lại sẽ gỡ `running`
            pass
        finally:
            if fresh is not None:
                fresh.close()
