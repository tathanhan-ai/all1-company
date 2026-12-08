"""Đang chờ chủ ngay trong Claude Desktop (`ai_office.desktop_notices`).

Có những hộp chỉ app trả lời được (hộp hỏi quyền mà hook web không kịp, đăng nhập theo đường dẫn, câu hỏi của máy
chủ MCP quá phức tạp…). Hook `Notification` của Claude Code báo khi một hộp như thế đã chờ vài giây; ta ghi lại để web
hiện "Claude Desktop đang chờ bạn ở máy", kèm đoạn chat nào và chờ gì. Đoạn chat chạy tiếp (lượt mới, công cụ chạy,
hết lượt) thì dòng tự xoá. Mỗi đoạn chat giữ một dòng mới nhất.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path
from typing import Any

from .text_vn import nfc

NOTICE_TTL_S = 30 * 60
KIND_LABELS = {
    "permission_prompt": "Hộp xin quyền",
    "elicitation_dialog": "Biểu mẫu của máy chủ MCP",
    "elicitation_url_dialog": "Đăng nhập qua trình duyệt",
    "agent_needs_input": "Câu hỏi của đoạn chat",
}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def ensure_notice_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS desktop_notices (
            session_id TEXT PRIMARY KEY,
            kind TEXT NOT NULL,
            title TEXT NOT NULL DEFAULT '',
            message TEXT NOT NULL DEFAULT '',
            luc TEXT NOT NULL
        )
        """
    )


def _open(db_path: Path | str) -> sqlite3.Connection | None:
    if not Path(db_path).is_file():
        return None
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def record_notice(db_path: Path | str, *, session_id: str, kind: str, message: str = "", title: str = "") -> None:
    """For hooks: best effort, never raises."""
    sid = str(session_id or "").strip()
    if not sid:
        return
    try:
        conn = _open(db_path)
        if conn is None:
            return
        try:
            ensure_notice_schema(conn)
            conn.execute(
                """
                INSERT INTO desktop_notices (session_id, kind, title, message, luc) VALUES (?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET kind = excluded.kind, title = excluded.title,
                    message = excluded.message, luc = excluded.luc
                """,
                (sid[:120], str(kind)[:40], nfc(" ".join(str(title or "").split()))[:120],
                 nfc(" ".join(str(message or "").split()))[:400], _now()),
            )
            conn.commit()
        finally:
            conn.close()
    except (sqlite3.Error, OSError):
        pass


def clear_notice(db_path: Path | str, session_id: str) -> None:
    """The chat moved on (a new turn, a tool ran, the turn ended): whatever it waited for was answered."""
    sid = str(session_id or "").strip()
    if not sid:
        return
    try:
        conn = _open(db_path)
        if conn is None:
            return
        try:
            # Every hook event of every chat lands here: read first, write only when there is a notice to drop.
            if conn.execute("SELECT 1 FROM desktop_notices WHERE session_id = ?", (sid,)).fetchone() is None:
                return
            conn.execute("DELETE FROM desktop_notices WHERE session_id = ?", (sid,))
            conn.commit()
        finally:
            conn.close()
    except (sqlite3.Error, OSError):
        pass  # no table yet: nothing waits


def list_notices(
    conn: sqlite3.Connection, project_root: Path, *, now: dt.datetime | None = None
) -> list[dict[str, Any]]:
    """Fresh notices, newest first, with the chat's name and address from the session register."""
    from .work_flow import _register_maps

    ensure_notice_schema(conn)
    current = now or dt.datetime.now(dt.timezone.utc)
    by_session, by_local = _register_maps(project_root)
    from .desktop_bridge import parse_session_register

    local_of = {r["ma_phien"]: r["local_id"] for r in parse_session_register(project_root)["rows"] if r["ma_phien"]}
    out: list[dict[str, Any]] = []
    for row in conn.execute("SELECT session_id, kind, title, message, luc FROM desktop_notices ORDER BY luc DESC").fetchall():
        sid, kind, title, message, luc = (str(x) for x in tuple(row))
        try:
            age = (current - dt.datetime.fromisoformat(luc.replace("Z", "+00:00"))).total_seconds()
        except ValueError:
            continue
        if age > NOTICE_TTL_S:
            continue
        chat = by_session.get(sid) or by_local.get(sid) or {"vai": "", "ten": ""}
        out.append(
            {
                "session_id": sid,
                "loai": kind,
                "loai_ten": KIND_LABELS.get(kind, "Đang chờ chủ"),
                "tieu_de": title,
                "noi_dung": message,
                "luc": luc,
                "vai": chat["vai"],
                "ten": chat["ten"] or "Đoạn chat chưa có trong sổ phiên",
                "local_id": local_of.get(sid, ""),
            }
        )
    return out
