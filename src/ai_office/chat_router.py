"""Chat 2 làn: kho luồng chat và tin nhắn trong ``office_brain.db`` và bộ điều phối ``ChatRouter``.

Phần đọc ``stream-json`` của Claude CLI và mẫu xử lý lỗi phiên (``--resume`` hết hạn)
phỏng theo Paperclip (MIT, ``paperclipai/paperclip``), viết lại cho dự án này.

Các hàm lưu trữ nhận ``sqlite3.Connection`` và không giữ trạng thái. ``ChatRouter`` (Làn 1
``cli_stream``) chạy ``claude -p`` bằng ``subprocess.Popen`` trong một luồng nền cho mỗi lượt,
mỗi luồng nền mở kết nối SQLite riêng (lý do không dùng ``asyncio``: docs/30 mục A3).

Làn 2 ``desktop_chrome`` (``plan_desktop_lane``) giao việc cho Claude Desktop (Trực ban) qua hàng đợi
``channel_outbox``. Lệnh đăng Facebook chỉ đi sổ duyệt của chủ (``owner_approvals``) và đúng bước
``vong_tuan.chay(root, "hen-gio", now)`` của bản 1a, không bao giờ dựa vào ``ops/DECISIONS.md``; lệnh đăng
kênh khác giữ luật Làn Đỏ (``require_red_lane_approval``). Trả lời của Claude Desktop (``on_desktop_reply``)
và link nghiệm thu (``on_ops_completed``) được nối ngược về luồng (docs/30 mục A4).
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

from ai_office import desktop_bridge, so_duyet, vong_tuan
from ai_office.bai_tuan import content_hash
from ai_office.security import RedLaneApprovalRequiredError, redact_secrets, require_red_lane_approval
from ai_office.text_vn import nfc

LANES = ("cli_stream", "desktop_chrome")
RUN_STATUSES = ("idle", "running", "awaiting_desktop_chrome", "error")
SENDER_TYPES = ("owner", "agent", "tool", "system")
KINDS = ("text", "tool_use", "tool_result", "status", "chrome_handoff", "error")
# Loại tin của nhân sự (``sender_type == "agent"``) được tính là chưa đọc.
UNREAD_KINDS = ("text", "error")
PAGE_DEFAULT = 40
PAGE_MAX = 200
CONTEXT_MESSAGES = 8
MAX_CONTENT_CHARS = 20000
CONTEXT_LINE_CHARS = 600

KEEP: object = object()

_AGENT_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_ISSUE_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$")
DEFAULT_ROLE = "ceo"


def safe_role(value: Any) -> str:
    """Mã vai đưa vào argv (``--agent``): đúng mẫu mã vai thì giữ.

    Còn lại (rỗng, chữ hoa, dấu cách, ``--…``, xuống dòng) là ``ceo``.
    """
    role = value if isinstance(value, str) else ""
    return role if _AGENT_RE.fullmatch(role) else DEFAULT_ROLE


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
            role_slug = safe_role(row[0])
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


REDACTED = "«REDACTED_SECRET»"

# Mẫu riêng của chat, chạy sau ``redact_secrets`` (không sửa ``security.py``): giữ tên biến, che giá trị.
_CHAT_SECRET_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r'(?i)"([A-Za-z0-9_]*(?:access_token|refresh_token|token|secret|password|api_?key))"'
                   r'\s*:\s*"[^"]+"'),
        r'"\1": "' + REDACTED + '"',
    ),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{8,}"), "Bearer " + REDACTED),
    (
        re.compile(r"(?i)\b([A-Z0-9_]*(?:TOKEN|SECRET|PASSWORD|API_?KEY))\b(\s*[:=]\s*)\S+"),
        r"\1\2" + REDACTED,
    ),
)
# Khóa meta mang tên kiểu khóa bí mật (``token``, ``api_key``, ``client_secret``…): che cả giá trị chuỗi.
_SECRET_META_KEY_RE = re.compile(r"(?i)^[a-z0-9_-]*(?:token|secret|password|api_?key)$")
MIN_SECRET_VALUE_CHARS = 3


def secret_value_list(values: Iterable[str] | None) -> tuple[str, ...]:
    """Giá trị bí mật của môi trường tiến trình con: NFC, bỏ chuỗi quá ngắn, dài trước (che chuỗi dài trước)."""
    out = {nfc(str(v)).strip() for v in (values or ()) if v}
    return tuple(sorted((v for v in out if len(v) >= MIN_SECRET_VALUE_CHARS), key=len, reverse=True))


def scrub_chat_text(text: str, secret_values: Iterable[str] = ()) -> str:
    """NFC → che theo giá trị thật của môi trường → ``redact_secrets`` → mẫu riêng của chat."""
    out = nfc(str(text))
    for secret in secret_values:
        if secret:
            out = out.replace(secret, REDACTED)
    out = redact_secrets(out)
    for rx, replacement in _CHAT_SECRET_PATTERNS:
        out = rx.sub(replacement, out)
    return out


def _clean_meta(value: Any, secret_values: Iterable[str] = ()) -> Any:
    """``scrub_chat_text`` trên từng lá chuỗi (khóa dict giữ nguyên) để JSON luôn hợp lệ.

    Che khóa trên chuỗi JSON đã ghép có thể ăn mất dấu ngoặc kép đóng, làm hỏng ``meta_json``.
    """
    secrets = tuple(secret_values)
    if isinstance(value, str):
        return scrub_chat_text(value, secrets)
    if isinstance(value, dict):
        return {
            k: REDACTED if isinstance(v, str) and v and _SECRET_META_KEY_RE.match(str(k))
            else _clean_meta(v, secrets)
            for k, v in value.items()
        }
    if isinstance(value, (list, tuple)):
        return [_clean_meta(v, secrets) for v in value]
    if value is None or isinstance(value, (bool, int, float)):
        return value
    return scrub_chat_text(str(value), secrets)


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
    secret_values: Iterable[str] = (),
) -> int:
    """Lưu một tin. ``secret_values``: giá trị bí mật của môi trường lượt chạy, che thêm theo giá trị."""
    if sender_type not in SENDER_TYPES:
        raise ValueError("Loại người gửi không hợp lệ.")
    if kind not in KINDS:
        raise ValueError("Loại tin nhắn không hợp lệ.")
    if lane not in LANES:
        raise ValueError("Làn chat không hợp lệ.")
    secrets = tuple(secret_values)
    text = scrub_chat_text(content, secrets).strip()
    if not text:
        raise ValueError("Nội dung tin nhắn không được để trống.")
    text = text[:MAX_CONTENT_CHARS]
    meta_json = json.dumps(_clean_meta(meta or {}, secrets), ensure_ascii=False)
    ensure_thread(conn, thread_key)
    now = _now()
    cur = conn.execute(
        "INSERT INTO chat_messages (thread_key, sender_type, sender_slug, lane, kind, content, "
        "meta_json, created_at) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (thread_key, sender_type, nfc(sender_slug), lane, kind, text, meta_json, now),
    )
    # Chỉ lời của nhân sự (chữ hoặc lỗi) mới là "chưa đọc"; tin công cụ/trạng thái/hệ thống thì không.
    bump = 1 if sender_type == "agent" and kind in UNREAD_KINDS else 0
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

MSG_NO_CLAUDE = (
    "Máy chủ chưa tìm thấy lệnh claude nên Làn 1 không chạy được; chọn Làn 2 hoặc Tự chọn làn, "
    "hoặc nhờ người cài đặt cài Claude Code."
)
MSG_STOPPED = "Đã dừng theo lệnh của chủ."
MSG_SHUTDOWN = "Máy chủ đang tắt nên em dừng lượt này; gửi lại khi máy chủ chạy lại."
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
    """Lệnh Làn 1. Lời nhắc KHÔNG nằm trong argv: nó đi qua stdin (phán quyết R3). Vai lạ → ``ceo``."""
    cmd = [
        claude_bin, "-p", "--no-chrome", "--agent", safe_role(role_slug),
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
# Trả môi trường, hoặc (môi trường, giá trị bí mật cần che khi CLI in ra).
EnvBuilder = Callable[[], "dict[str, str] | tuple[dict[str, str], Iterable[str]]"]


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
        """Lời lỗi kèm cả kết quả CLI lẫn đuôi stdout/stderr khi có cả hai (bỏ phần trùng)."""
        result_text = self.result.text.strip() if self.result is not None else ""
        tail = "\n".join(self.tail).strip()
        parts = [p for p in (result_text, tail) if p]
        if len(parts) == 2 and parts[0] == parts[1]:
            parts = parts[:1]
        head = f"Lượt chạy Claude CLI không thành công (mã thoát {self.exit_code})."
        return "\n".join([head, *parts])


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
        env_builder: EnvBuilder | None = None,
        claude_bin: Callable[[dict[str, str]], str | None] | None = None,
        emit: Callable[..., Any] | None = None,
        now: Callable[[], datetime] | None = None,
        turn_timeout_s: float = CLI_TURN_TIMEOUT_S,
    ) -> None:
        self.db_path = str(db_path)
        self.office_root = Path(office_root)
        self.decisions_file = Path(decisions_file)
        self._spawn: SpawnFn = spawn or _default_spawn
        self._env_builder: EnvBuilder = env_builder or self._default_env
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
        self._shutdown_requested: set[str] = set()
        self._last_tool_emit: dict[str, float] = {}
        # Giá trị bí mật của môi trường lượt đang chạy, riêng cho từng luồng nền (mỗi lượt một luồng nền).
        self._local = threading.local()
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

    def _default_env(self) -> tuple[dict[str, str], list[str]]:
        """Môi trường của ``build_headless_claude_env`` kèm danh sách giá trị bí mật để che theo giá trị."""
        from ai_office.headless_runner import _build_env_and_secrets, _read_company_slug

        return _build_env_and_secrets(_read_company_slug(self.office_root), self.office_root)

    def _build_env(self) -> tuple[dict[str, str], tuple[str, ...]]:
        built = self._env_builder()
        if isinstance(built, tuple):
            env, secrets = built
        else:
            env, secrets = built, ()
        env = dict(env)
        # Lượt chạy ẩn: hook không coi prompt của làn 1 là lời duyệt của chủ, kể cả khi bộ dựng môi trường được thay.
        env["AI_OFFICE_HEADLESS"] = "1"
        return env, secret_value_list(secrets)

    def _secrets(self) -> tuple[str, ...]:
        return getattr(self._local, "secrets", ())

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
        chosen = resolve_lane(text, lane)
        if lane == "auto" and chosen == "cli_stream" and not self._co_claude():
            # Máy chưa có Claude Code (lệnh `claude`): Làn 1 chắc chắn hỏng, nên "Tự chọn" giao qua Làn 2
            # (Claude Desktop, đoạn chat trực) thay vì trả lỗi. Chủ chọn hẳn Làn 1 thì vẫn báo lỗi như cũ.
            chosen = "desktop_chrome"
        did = nfc(str(decision_id or "")).strip() or None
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
                target=self._worker,
                args=(thread_key, text, chosen, did),
                name=f"chat-{thread_key}",
                daemon=True,
            )
            self._workers[thread_key] = worker
            self._last_worker[thread_key] = worker
            try:
                worker.start()
            except RuntimeError:
                self._workers.pop(thread_key, None)
                self._fail_safely(None, thread_key, "", RuntimeError("không mở được luồng nền"),
                                  lane=chosen)
                raise
        return {"message_id": message_id, "lane": chosen, "run_status": "running"}

    def _co_claude(self) -> bool:
        """Máy chủ tìm được lệnh `claude` cho Làn 1 không; lỗi khi dựng môi trường thì coi như có (lượt sẽ tự báo lỗi)."""
        try:
            env, _secrets = self._build_env()
            return bool(self._claude_bin(env))
        except Exception:  # noqa: BLE001
            return True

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

    def shutdown(self, timeout: float = KILL_WAIT_SEC) -> int:
        """Máy chủ tắt: dừng mọi lượt đang chạy (giết cả cây tiến trình) rồi chờ luồng nền xong trong ``timeout``.

        Trả số lượt đã dừng. Luồng nền không kịp xong thì lần khởi động sau ``_reset_stale_running`` gỡ ``running``.
        """
        with self._lock:
            keys = [key for key in list(self._workers) if self._alive(key)]
            for key in keys:
                self._stop_requested.add(key)
                self._shutdown_requested.add(key)
            procs = [self._procs[key] for key in keys if key in self._procs]
        for proc in procs:
            _terminate(proc)
        deadline = time.monotonic() + max(0.0, float(timeout))
        for key in keys:
            self.wait_idle(key, max(0.0, deadline - time.monotonic()))
        return len(keys)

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

    def _worker(self, thread_key: str, content: str, lane: str, decision_id: str | None) -> None:
        """Luồng nền của một lượt, chung cho hai làn: kết nối riêng, dọn "bận", không bao giờ kẹt."""
        conn: sqlite3.Connection | None = None
        role = ""
        try:
            conn = self._connect()
            thread = ensure_thread(conn, thread_key)
            role = safe_role(thread.get("role_slug"))
            self._emit("chat_started", role, "Nhận chỉ đạo mới của chủ qua chat.", thread_key)
            if lane == "desktop_chrome":
                plan = plan_desktop_lane(
                    conn,
                    office_root=self.office_root,
                    thread=thread,
                    content=content,
                    decision_id=decision_id,
                    decisions_file=self.decisions_file,
                    now=self.now(),
                )
                self._finish(conn, thread_key, role, "desktop", lane=lane, plan=plan)
            else:
                self._cli_turn(conn, thread_key, thread, role, content)
        except Exception as exc:  # noqa: BLE001 — không bao giờ để luồng kẹt `running`
            self._fail_safely(conn, thread_key, role, exc, lane=lane)
        finally:
            self._local.secrets = ()
            if conn is not None:
                conn.close()
            with self._lock:
                # Chỉ dọn khi `_finish` chưa nhả "bận" (một lượt mới có thể đã đăng ký khóa này).
                if self._workers.get(thread_key) is threading.current_thread():
                    del self._workers[thread_key]
                    self._procs.pop(thread_key, None)
                    self._stop_requested.discard(thread_key)

    def _cli_turn(
        self,
        conn: sqlite3.Connection,
        thread_key: str,
        thread: dict[str, Any],
        role: str,
        content: str,
    ) -> None:
        env, secrets = self._build_env()
        self._local.secrets = secrets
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
                        content=MSG_SESSION_RENEWED.format(role=role), secret_values=self._secrets())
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
        secrets = self._secrets()
        if event.type == "session":
            update_thread(conn, thread_key, claude_session_id=event.session_id)
        elif event.type == "text":
            add_message(conn, thread_key, sender_type="agent", sender_slug=role,
                        content=event.text, secret_values=secrets)
        elif event.type == "tool_use":
            # Che trước khi cắt: cắt trước có thể để lại nửa khóa không còn khớp giá trị/mẫu.
            raw_input = scrub_chat_text(_json_dump(event.tool_input), secrets)
            name = event.tool_name or "công cụ"
            meta_input: Any = (
                event.tool_input if len(raw_input) <= MAX_CONTENT_CHARS
                else raw_input[:MAX_CONTENT_CHARS]
            )
            add_message(
                conn, thread_key, sender_type="tool", sender_slug=role, kind="tool_use",
                content=f"{name} {raw_input[:TOOL_INPUT_PREVIEW_CHARS]}",
                meta={"tool_use_id": event.tool_use_id, "input": meta_input},
                secret_values=secrets,
            )
            self._emit_tool(thread_key, role, name)
        elif event.type == "tool_result":
            body = scrub_chat_text(event.text, secrets).strip()[:TOOL_RESULT_CHARS]
            add_message(
                conn, thread_key, sender_type="tool", sender_slug=role, kind="tool_result",
                content=body or "(công cụ không trả nội dung)",
                meta={"tool_use_id": event.tool_use_id, "is_error": event.is_error},
                secret_values=secrets,
            )

    def _finish(
        self,
        conn: sqlite3.Connection,
        thread_key: str,
        role: str,
        outcome: str,
        detail: str = "",
        *,
        lane: str = "cli_stream",
        plan: dict[str, Any] | None = None,
    ) -> None:
        # Nhả "bận" TRƯỚC khi ghi trạng thái cuối, trong cùng vùng khóa mà `send` dùng để kiểm
        # "bận": ai thấy luồng đã `idle` rồi bấm Gửi ngay sẽ không nhận ChatBusyError, và `send`
        # mới không thể chen giữa lúc nhả "bận" và lúc ghi `idle` (nên không ghi đè `running`).
        secrets = self._secrets()
        stopped_text = MSG_STOPPED
        with self._lock:
            if self._workers.get(thread_key) is threading.current_thread():
                del self._workers[thread_key]
            self._stop_requested.discard(thread_key)
            if thread_key in self._shutdown_requested:
                self._shutdown_requested.discard(thread_key)
                stopped_text = MSG_SHUTDOWN
            if outcome == "stopped":
                add_message(conn, thread_key, sender_type="system", kind="status", lane=lane,
                            content=stopped_text)
                update_thread(conn, thread_key, run_status="idle")
            elif outcome == "done":
                update_thread(conn, thread_key, run_status="idle")
            elif outcome == "desktop":
                _record_desktop_plan(conn, thread_key, plan or {})
            else:
                add_message(conn, thread_key, sender_type="system", kind="error", lane=lane,
                            content=detail, secret_values=secrets)
                update_thread(conn, thread_key, run_status="error")
        if outcome == "stopped":
            self._emit("chat_done", role, stopped_text, thread_key)
        elif outcome == "done":
            self._emit("chat_done", role, "Xong lượt trả lời trong chat.", thread_key)
        elif outcome == "desktop":
            queued = (plan or {}).get("action") == "queued"
            self._emit("chat_done", role, MSG_L2_BUBBLE_QUEUED if queued else MSG_L2_BUBBLE_HELD,
                       thread_key)
        else:
            self._emit("chat_error", role, "Lượt chat gặp lỗi; chủ xem chi tiết trong luồng.",
                       thread_key)

    def _fail_safely(
        self,
        conn: sqlite3.Connection | None,
        thread_key: str,
        role: str,
        exc: BaseException,
        *,
        lane: str = "cli_stream",
    ) -> None:
        detail = f"Lỗi khi chạy lượt chat của {role or 'agent'}: {type(exc).__name__}: {exc}"
        if conn is not None:
            try:
                conn.rollback()
                self._finish(conn, thread_key, role, "error", detail, lane=lane)
                return
            except Exception:  # noqa: BLE001 — thử lại bằng kết nối mới
                pass
        fresh: sqlite3.Connection | None = None
        try:
            fresh = self._connect()
            self._finish(fresh, thread_key, role, "error", detail, lane=lane)
        except Exception:  # noqa: BLE001 — bước cuối; khởi động lại sẽ gỡ `running`
            pass
        finally:
            if fresh is not None:
                fresh.close()


# ---------------------------------------------------------------------------
# Làn 2 `desktop_chrome`: giao Claude Desktop (Trực ban) làm trong Chrome, và đồng bộ ngược.
# ---------------------------------------------------------------------------

DANG_DA_KENH = "/dang-da-kenh-tu-dong"
DESKTOP_CONTENT_CHARS = 7000

MSG_L2_NOT_APPROVED = (
    "Chưa có bài nào của phiếu {code} được anh/chị bấm Đồng ý ở thẻ Tuần này. Mở trang chính → Tuần này "
    "để xem và đồng ý; bài đã đồng ý sẽ được vai Đăng bài hẹn giờ."
)
MSG_L2_HEN_GIO = (
    "Đã xếp lượt hẹn giờ {so_bai} bài cho vai Đăng bài (lệnh #{inbox_id}). Claude Desktop làm trong Chrome "
    "đúng các bài anh/chị đã đồng ý."
)
# Theo `ly_do` của `vong_tuan._hen_gio`.
MSG_L2_HEN_GIO_NOOP = {
    "chưa có bài đủ điều kiện": (
        "Chưa có bài nào đủ điều kiện hẹn giờ: bài cần được đồng ý trước ít nhất 15 phút và còn hơn "
        "30 phút mới tới giờ đăng."
    ),
    "đã xếp": "Lượt hẹn giờ này đã xếp rồi; chờ vai Đăng bài báo kết quả.",
    "đang tạm dừng": "Đăng bài đang tạm dừng; bật lại ở trang chính.",
    "Facebook đang cảnh báo": "Facebook đang cảnh báo nên em chưa hẹn giờ; người cài đặt đã được báo.",
}
MSG_L2_HEN_GIO_OTHER = "Chưa hẹn giờ được: {ly_do}."
MSG_L2_RED_LANE = (
    "Lệnh đăng công khai cần mã quyết định có chữ DUYỆT của chủ trong ops/DECISIONS.md. "
    "Chưa duyệt nên em chưa giao Claude Desktop."
)
MSG_L2_QUEUED = "Đã giao Claude Desktop (lệnh #{inbox_id})."
MSG_L2_QUEUED_READ_ONLY = "Đã giao Claude Desktop (lệnh #{inbox_id}, chỉ đọc trên Chrome)."
MSG_L2_OFFLINE = " Claude Desktop chưa online: lệnh nằm trong hàng đợi."
MSG_L2_BUBBLE_QUEUED = "Đã giao Claude Desktop làm trong Chrome."
MSG_L2_BUBBLE_HELD = "Lệnh Làn 2 chưa giao; chủ xem lý do trong luồng."
NOTE_L2_READ_ONLY = (
    "Việc này chỉ cần ĐỌC trên Chrome; vai khác Đăng bài không được bấm hay nhập (hook sẽ chặn). "
    "Trả kết quả bằng tra_loi_web."
)
NOTE_L2_RED_LANE = (
    "Chủ đã DUYỆT quyết định [{decision_id}]. Đăng Facebook chỉ qua lượt hẹn giờ của vai Đăng bài; "
    "kênh chưa có lượt tự động thì soạn BAN-GIAO-TAY.md."
)


def _fold(text: str) -> str:
    return nfc(nfc(str(text or "")).casefold())


def _word_re(words: Iterable[str]) -> re.Pattern[str]:
    """Khớp từ nguyên (không nằm trong từ dài hơn); cụm nhiều chữ cho phép nhiều khoảng trắng."""
    parts = [r"\s+".join(re.escape(w) for w in _fold(word).split()) for word in words]
    return re.compile(r"(?<!\w)(?:" + "|".join(parts) + r")(?!\w)")


# Hẹn lịch đăng: kiểm trên văn bản gốc (trước khi bỏ từ dừng) để "lên lịch đăng" không mất vì "lịch đăng".
_SCHEDULE_RE = _word_re(("hẹn giờ", "lên lịch"))
# Danh từ và động từ khác chứa "đăng": bỏ đi trước khi tìm động từ đăng.
_PUBLISH_STOP_RE = _word_re((
    "đăng nhập", "đăng ký", "đăng kí", "đăng xuất",
    "bài đăng", "đã đăng", "lịch đăng", "lượt đăng",
))
# Động từ đăng (cả từ, phán quyết R9): còn "đăng" nào sau khi bỏ cụm chỉ đọc thì là lệnh đăng — nghi thì nghiêng về đăng.
_PUBLISH_VERB_RE = _word_re(("đăng", "post", "publish", "xuất bản"))
_FACEBOOK_RE = _word_re(("facebook", "fanpage", "fb", "meta business suite", "business suite", "reels"))


def resolve_lane(content: str, lane: str) -> str:
    """``cli_stream``/``desktop_chrome`` giữ nguyên; ``auto`` chọn Làn 2 khi tin bắt đầu bằng ``DANG_DA_KENH``."""
    if lane in LANES:
        return lane
    if lane == "auto":
        text = nfc(str(content or "")).strip()
        return "desktop_chrome" if text.startswith(DANG_DA_KENH) else "cli_stream"
    raise ValueError("Làn chat không hợp lệ: cần auto, cli_stream hoặc desktop_chrome.")


def is_publish_request(content: str) -> bool:
    """Lệnh đăng: bắt đầu bằng ``DANG_DA_KENH``, có "hẹn giờ"/"lên lịch", hoặc còn từ đăng/post/publish/xuất bản
    (cả từ) sau khi bỏ các cụm chỉ đọc (đăng nhập, đăng ký, đăng xuất, bài đăng, đã đăng, lịch đăng, lượt đăng).

    Phân loại sai không mở được đường ghi: hook Chrome của 1a vẫn chặn mọi thao tác ghi của vai khác ``dang-bai``.
    """
    text = _fold(content).strip()
    if text.startswith(DANG_DA_KENH) or _SCHEDULE_RE.search(text):
        return True
    return bool(_PUBLISH_VERB_RE.search(_PUBLISH_STOP_RE.sub(" ", text)))


def is_facebook_request(content: str, has_posts: bool) -> bool:
    return bool(has_posts) or bool(_FACEBOOK_RE.search(_fold(content)))


def _ticket_decision_id(conn: sqlite3.Connection, task_code: str) -> str | None:
    """``office_tasks.decision_id`` của phiếu (mã quyết định Làn Đỏ/Vàng mà phiếu đang chờ), không có thì ``None``."""
    if not task_code:
        return None
    try:
        row = conn.execute(
            "SELECT decision_id FROM office_tasks WHERE task_code = ?", (task_code,)
        ).fetchone()
    except sqlite3.Error:
        return None
    if row is None or row[0] is None:
        return None
    return nfc(str(row[0])).strip() or None


def _desktop_plan(action: str, path: str, message: str, inbox_id: int | None = None) -> dict[str, Any]:
    return {"action": action, "path": path, "message": message, "inbox_id": inbox_id}


def _facebook_1a(
    conn: sqlite3.Connection,
    office_root: Path,
    task_code: str,
    posts: list[Any],
    now: datetime,
) -> dict[str, Any]:
    """Đăng Facebook chỉ qua sổ duyệt của chủ và bước ``hen-gio`` của 1a; không đọc ``ops/DECISIONS.md``."""
    if posts and not any(
        so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(office_root, b)) == "dong_y" for b in posts
    ):
        return _desktop_plan("blocked", "facebook_1a", MSG_L2_NOT_APPROVED.format(code=task_code))
    # Bước này tự giữ mọi điều kiện của 1a: tạm dừng, cảnh báo Facebook, 15 phút sau khi đồng ý,
    # 30 phút trước giờ đăng, kiểm tệp; rồi ghi lượt hẹn giờ và xếp lệnh cho vai `dang-bai`.
    kq = vong_tuan.chay(office_root, "hen-gio", now, conn=conn)
    if kq.get("da_gui") and kq.get("inbox_id"):
        inbox_id = int(kq["inbox_id"])
        message = MSG_L2_HEN_GIO.format(so_bai=int(kq.get("so_bai") or 0), inbox_id=inbox_id)
        return _desktop_plan("queued", "facebook_1a", message, inbox_id)
    ly_do = str(kq.get("ly_do") or "")
    message = MSG_L2_HEN_GIO_NOOP.get(ly_do) or MSG_L2_HEN_GIO_OTHER.format(ly_do=ly_do)
    return _desktop_plan("noop", "facebook_1a", message)


def _enqueue_desktop(
    conn: sqlite3.Connection,
    *,
    thread_key: str,
    task_code: str,
    content: str,
    decision_id: str | None,
    path: str,
    note: str,
) -> dict[str, Any]:
    body = nfc(str(content or "")).strip()[:DESKTOP_CONTENT_CHARS]
    text = f"[Làn 2 · Chrome] Từ luồng {thread_key}:\n{body}\n{note}"
    vai = _vai_cua_luong(thread_key)
    inbox_id = desktop_bridge.enqueue_web_instruction(
        conn,
        text,
        kind="chi_dao",
        meta={
            "thread_key": thread_key,
            "task_code": task_code or "",
            "lane": "desktop_chrome",
            "decision_id": decision_id or "",
        },
        target_role=vai,
        cua_chu=body if vai == desktop_bridge.TRUC_BAN_ROLE else False,  # đường gửi (`…/send`) đòi mã của chủ
    )
    if vai != desktop_bridge.TRUC_BAN_ROLE:
        desktop_bridge.gui_rieng_vai(conn, vai, inbox_id, text)
    template = MSG_L2_QUEUED_READ_ONLY if path == "read_only" else MSG_L2_QUEUED
    message = template.format(inbox_id=inbox_id)
    if not desktop_bridge.bridge_status(conn).get("online"):
        message += MSG_L2_OFFLINE
    return _desktop_plan("queued", path, message, inbox_id)


def _vai_cua_luong(thread_key: str) -> str:
    """Luồng `agent:<vai>` của một nhân sự (không phải CEO): lệnh tới đúng đoạn chat vai đó. Còn lại: Trực ban."""
    try:
        kind, value = parse_thread_key(thread_key)
    except ValueError:
        return desktop_bridge.TRUC_BAN_ROLE
    return value if kind == "agent" and value else desktop_bridge.TRUC_BAN_ROLE


def plan_desktop_lane(
    conn: sqlite3.Connection,
    *,
    office_root: Path,
    thread: dict[str, Any],
    content: str,
    decision_id: str | None,
    decisions_file: Path,
    now: datetime,
) -> dict[str, Any]:
    """Quyết định và thực hiện một lệnh Làn 2.

    Trả ``{"action": "blocked" | "queued" | "noop", "path": "facebook_1a" | "red_lane" | "read_only",
    "message": str, "inbox_id": int | None}``.
    """
    office_root = Path(office_root)
    thread_key = str(thread.get("thread_key") or "")
    parse_thread_key(thread_key)
    task_code = str(thread.get("task_code") or "") if thread.get("thread_type") == "issue" else ""
    posts = so_duyet.bai_cua_phieu(office_root, task_code, now) if task_code else []
    did = nfc(str(decision_id or "")).strip() or None
    if is_publish_request(content):
        if is_facebook_request(content, bool(posts)):
            return _facebook_1a(conn, office_root, task_code, posts, now)
        if did is None:
            # Luồng phiếu: chủ không gửi mã thì dùng mã quyết định của chính phiếu (vẫn phải có DUYỆT).
            did = _ticket_decision_id(conn, task_code)
        try:
            require_red_lane_approval("dang_da_kenh_qua_chrome", did, Path(decisions_file))
        except RedLaneApprovalRequiredError:
            return _desktop_plan("blocked", "red_lane", MSG_L2_RED_LANE)
        return _enqueue_desktop(
            conn, thread_key=thread_key, task_code=task_code, content=content, decision_id=did,
            path="red_lane", note=NOTE_L2_RED_LANE.format(decision_id=did),
        )
    return _enqueue_desktop(
        conn, thread_key=thread_key, task_code=task_code, content=content, decision_id=did,
        path="read_only", note=NOTE_L2_READ_ONLY,
    )


def _record_desktop_plan(conn: sqlite3.Connection, thread_key: str, plan: dict[str, Any]) -> None:
    """Ghi kết quả ``plan_desktop_lane`` vào luồng (gọi trong ``ChatRouter._finish``)."""
    message = str(plan.get("message") or "")
    path = str(plan.get("path") or "")
    inbox_id = plan.get("inbox_id")
    if plan.get("action") == "queued" and inbox_id:
        # Gắn lệnh vào luồng trước tiên: Claude Desktop trả lời sớm cũng tìm được luồng.
        link_inbox(conn, int(inbox_id), thread_key)
        update_thread(conn, thread_key, run_status="awaiting_desktop_chrome")
        add_message(conn, thread_key, sender_type="system", kind="chrome_handoff",
                    lane="desktop_chrome", content=message,
                    meta={"inbox_id": int(inbox_id), "path": path})
        return
    add_message(conn, thread_key, sender_type="system", kind="status", lane="desktop_chrome",
                content=message, meta={"path": path, "blocked": plan.get("action") == "blocked"})
    update_thread(conn, thread_key, run_status="idle")


def on_desktop_reply(
    conn: sqlite3.Connection, *, inbox_id: int | None, content: str, kind: str
) -> str | None:
    """Nối trả lời ``tra_loi_web`` của Claude Desktop vào luồng đã giao lệnh ``inbox_id``.

    Không có ``inbox_id`` hoặc lệnh không gắn luồng nào: không ghi gì, trả ``None`` (không tạo luồng ma).
    ``tien_do`` giữ trạng thái chờ; loại khác đưa luồng đang ``awaiting_desktop_chrome`` về ``idle`` (luồng đang
    ``running`` hay ``error`` giữ nguyên). Trả khóa luồng đã ghi.
    """
    if not inbox_id:
        return None
    inbox = int(inbox_id)
    thread_key = thread_for_inbox(conn, inbox)
    if thread_key is None:
        return None
    try:
        nguoi = conn.execute("SELECT target_role FROM channel_outbox WHERE id = ?", (inbox,)).fetchone()
    except sqlite3.Error:
        nguoi = None
    add_message(
        conn, thread_key, sender_type="agent",
        sender_slug=str(nguoi[0]) if nguoi and nguoi[0] else desktop_bridge.TRUC_BAN_ROLE,
        lane="desktop_chrome", kind="error" if kind == "loi" else "text", content=content,
        meta={"inbox_id": inbox, "reply_kind": kind},
    )
    if kind != "tien_do":
        # Chỉ gỡ trạng thái chờ Claude Desktop; không bao giờ ghi đè lượt Làn 1 đang chạy hay lỗi.
        conn.execute(
            "UPDATE chat_threads SET run_status = 'idle' "
            "WHERE thread_key = ? AND run_status = 'awaiting_desktop_chrome'",
            (thread_key,),
        )
        conn.commit()
    return thread_key


def on_ops_completed(
    conn: sqlite3.Connection, *, task_code: str, evidence_url: str, note: str = ""
) -> None:
    """Phiếu vừa nghiệm thu (``complete_ops_handoff``): báo link bằng chứng vào luồng ``issue:<mã>``."""
    code = nfc(str(task_code or "")).strip()
    thread_key = f"issue:{code}"
    parse_thread_key(thread_key)
    ensure_chat_schema(conn)
    url = nfc(str(evidence_url or "")).strip()
    body = f"Đã nghiệm thu phiếu {code}: {url}"
    clean_note = nfc(str(note or "")).strip()
    if clean_note:
        body += f"\nGhi chú: {clean_note}"
    add_message(conn, thread_key, sender_type="system", lane="desktop_chrome", content=body,
                meta={"evidence_url": url})
    # Lượt Làn 1 đang chạy giữ `running` (luồng nền của nó tự đưa về trạng thái cuối).
    conn.execute(
        "UPDATE chat_threads SET run_status = 'idle' WHERE thread_key = ? AND run_status != 'running'",
        (thread_key,),
    )
    conn.commit()
