"""Đang chờ chủ ngay trong Claude Desktop (`ai_office.desktop_notices`).

Có những hộp chỉ app trả lời được (hộp hỏi quyền mà hook web không kịp, đăng nhập theo đường dẫn, câu hỏi của máy
chủ MCP quá phức tạp…). Hook `Notification` của Claude Code báo khi một hộp như thế đã chờ vài giây; ta ghi lại để web
hiện "Claude Desktop đang chờ bạn ở máy", kèm đoạn chat nào và chờ gì. Đoạn chat chạy tiếp (lượt mới, công cụ chạy,
hết lượt) thì dòng tự xoá. Mỗi đoạn chat giữ một dòng mới nhất.

Câu hỏi `AskUserQuestion` không dựa vào hook: all1 13/12/2026, câu hỏi của CEO không lên được web, hook không báo, CEO đứng
8 giờ mà web chỉ nói "máy gặp sự cố". `cau_hoi_dang_cho` đọc thẳng bản ghi phiên: câu hỏi đã gọi mà chưa có trả lời là
đang chờ, hook có chạy hay không cũng thấy.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import sqlite3
from pathlib import Path
from typing import Any

from .text_vn import nfc

NOTICE_TTL_S = 30 * 60
# Hook gửi câu hỏi lên web trong tối đa 60 giây; sớm hơn chừng này thì chưa nói "đang chờ ở máy".
CAU_HOI_SAU_S = 75
DOC_CUOI_BYTE = 512 * 1024
KIND_LABELS = {
    "permission_prompt": "Hộp xin quyền",
    "elicitation_dialog": "Biểu mẫu của máy chủ MCP",
    "elicitation_url_dialog": "Đăng nhập qua trình duyệt",
    "agent_needs_input": "Câu hỏi của đoạn chat",
    "ask_user_question": "Câu hỏi đang chờ trả lời",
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


# --- Câu hỏi AskUserQuestion còn mở, đọc từ bản ghi phiên ---------------------------------------------------------

_SID_RE = re.compile(r"[A-Za-z0-9-]{8,80}")
_nho_tep: dict[str, Path] = {}
_nho_doc: dict[str, tuple[int, int, dict[str, Any] | None]] = {}


def _luc_utc(v: Any) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(v or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.replace(tzinfo=dt.timezone.utc) if t.tzinfo is None else t


def _tep_ban_ghi(session_id: str) -> Path | None:
    from .duyet_chat import _goc_ban_ghi

    if not _SID_RE.fullmatch(session_id):
        return None
    cu = _nho_tep.get(session_id)
    if cu is not None and cu.is_file():
        return cu
    for goc in _goc_ban_ghi():
        for p in goc.glob(f"*/{session_id}.jsonl"):
            _nho_tep[session_id] = p
            return p
    return None


def _doc_cau_hoi_mo(duong: Path) -> dict[str, Any] | None:
    """Câu hỏi cuối bản ghi chưa có trả lời: `{"luc", "cau_hoi"}`. Đoạn chat đã làm việc khác sau đó thì coi là đã qua."""
    with open(duong, "rb") as f:
        co = f.seek(0, os.SEEK_END)
        f.seek(max(0, co - DOC_CUOI_BYTE))
        dong = f.read().decode("utf-8", errors="replace").split("\n")
    if co > DOC_CUOI_BYTE:
        dong = dong[1:]  # dòng đầu bị cắt giữa chừng
    mo: dict[str, dict[str, Any]] = {}
    tin_hoi = None
    for raw in dong:
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("isSidechain") or d.get("type") not in ("user", "assistant"):
            continue
        msg = d.get("message") if isinstance(d.get("message"), dict) else {}
        khoi = msg.get("content")
        khoi = [b for b in khoi if isinstance(b, dict)] if isinstance(khoi, list) else [{"type": "text"}]
        if d["type"] == "assistant":
            if msg.get("id") != tin_hoi:  # cùng một tin có thể gọi nhiều công cụ, ghi thành nhiều dòng
                mo.clear()
            for b in khoi:
                if b.get("type") == "tool_use" and b.get("name") == "AskUserQuestion":
                    hoi = b.get("input") if isinstance(b.get("input"), dict) else {}
                    mo[str(b.get("id"))] = {"luc": str(d.get("timestamp") or ""), "cau_hoi": hoi.get("questions") or []}
                    tin_hoi = msg.get("id")
            continue
        xong = [str(b.get("tool_use_id")) for b in khoi if b.get("type") == "tool_result"]
        if xong:
            for ma in xong:
                mo.pop(ma, None)
        else:
            mo.clear()  # chủ gõ tin mới: hộp hỏi đã đóng
    return next(iter(mo.values()), None)


def _cau_hoi_mo(session_id: str) -> dict[str, Any] | None:
    duong = _tep_ban_ghi(session_id)
    if duong is None:
        return None
    try:
        st = duong.stat()
        nho = _nho_doc.get(session_id)
        if nho is None or nho[:2] != (st.st_mtime_ns, st.st_size):
            nho = (st.st_mtime_ns, st.st_size, _doc_cau_hoi_mo(duong))
            _nho_doc[session_id] = nho
        return nho[2]
    except OSError:
        return None


def _chu_cau_hoi(cau_hoi: Any) -> str:
    ra = []
    for q in cau_hoi if isinstance(cau_hoi, list) else []:
        if not isinstance(q, dict) or not q.get("question"):
            continue
        chon = [str(o.get("label")) for o in q.get("options") or [] if isinstance(o, dict) and o.get("label")]
        ra.append(" ".join(str(q["question"]).split())[:400] + (f" (Chọn: {' / '.join(chon)})"[:300] if chon else ""))
    return nfc(ra[0] if len(ra) == 1 else " ".join(f"{i}) {c}" for i, c in enumerate(ra, 1)))


def _dang_hoi_tren_web(conn: sqlite3.Connection, session_id: str, tu: dt.datetime) -> bool:
    try:
        rows = conn.execute(
            "SELECT created_at FROM office_questions WHERE session_id = ? AND status IN ('pending', 'cho_web')",
            (session_id,),
        ).fetchall()
    except sqlite3.Error:
        return False
    return any((_luc_utc(r[0]) or tu) >= tu - dt.timedelta(seconds=5) for r in rows)


def cau_hoi_dang_cho(
    conn: sqlite3.Connection, project_root: Path, *, now: dt.datetime | None = None
) -> list[dict[str, Any]]:
    """Đoạn chat của đội đang đứng chờ một câu hỏi chỉ trả lời được trong Claude Desktop, cũ nhất trước."""
    from .desktop_bridge import parse_session_register, read_truc_ban_state

    current = now or dt.datetime.now(dt.timezone.utc)
    doan = {
        r["ma_phien"]: {"vai": r["vai"], "ten": r["ten"], "local_id": r["local_id"]}
        for r in parse_session_register(project_root)["rows"]
        if r["ma_phien"]
    }
    truc = str(read_truc_ban_state(project_root).get("session_id") or "")
    if truc:
        doan[truc] = {"ten": "CEO", "local_id": "", **doan.get(truc, {}), "vai": "ceo"}
    out: list[dict[str, Any]] = []
    for sid, chat in doan.items():
        mo = _cau_hoi_mo(sid)
        luc = _luc_utc(mo["luc"]) if mo else None
        if mo is None or luc is None or (current - luc).total_seconds() < CAU_HOI_SAU_S:
            continue
        if _dang_hoi_tren_web(conn, sid, luc):
            continue
        out.append(
            {
                "session_id": sid,
                "loai": "ask_user_question",
                "loai_ten": KIND_LABELS["ask_user_question"],
                "tieu_de": "",
                "noi_dung": _chu_cau_hoi(mo["cau_hoi"]),
                "luc": luc.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                **chat,
            }
        )
    return sorted(out, key=lambda x: x["luc"])


def o_may(conn: sqlite3.Connection, project_root: Path) -> list[dict[str, Any]]:
    """Mọi việc chủ phải làm ngay trong Claude Desktop: câu hỏi đang chờ, hộp của app, và đoạn chat CEO mở thừa. Web và
    Telegram cùng đọc danh sách này."""
    from . import ceo_phu

    ds = cau_hoi_dang_cho(conn, project_root)
    da_co = {d["session_id"] for d in ds}
    ds += [d for d in list_notices(conn, project_root) if d["session_id"] not in da_co]
    return ds + ceo_phu.dang_mo(conn, project_root)
