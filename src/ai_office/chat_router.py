"""Chat 2 làn: kho luồng chat và tin nhắn trong ``office_brain.db`` (phần lưu trữ).

Phần đọc ``stream-json`` của Claude CLI và mẫu xử lý lỗi phiên (``--resume`` hết hạn)
phỏng theo Paperclip (MIT, ``paperclipai/paperclip``), viết lại cho dự án này.

Mọi hàm ở phần này nhận ``sqlite3.Connection`` và không giữ trạng thái.
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timezone
from typing import Any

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
    meta_json = redact_secrets(nfc(json.dumps(meta or {}, ensure_ascii=False)))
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
