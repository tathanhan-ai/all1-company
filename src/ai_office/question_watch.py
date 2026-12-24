"""Câu hỏi của nhân sự AI trên web: ai còn nghe câu trả lời (`ai_office.question_watch`).

Hook `PreToolUse(AskUserQuestion)` đẩy câu hỏi lên web rồi hỏi lại trạng thái liên tục. Nếu hook thôi chờ
(mạng chậm, bị app dừng) mà web vẫn cho bấm, câu trả lời trên web rơi mất, còn Claude Desktop mở hộp hỏi của
riêng nó và bắt chủ ra máy trả lời lần nữa. Lần cài tay 2026-12-07: câu 261207-03 trả lời trên web lúc 01:42 mà
đoạn chat CEO chỉ nhận lúc 01:45, khi chủ trả lời lại trong Desktop.

* Máy chủ ghi lần cuối hook hỏi trạng thái (`?cho=1`). Câu đang chờ mà hook im quá `WATCH_STALE_S` giây thì đánh
  dấu `het_han`: web thôi cho bấm và nói rõ câu đã sang Claude Desktop.
* Câu của đoạn chat Trực ban (CEO) chờ quá lâu thì hook không mở hộp hỏi của Desktop mà để câu ở trạng thái
  `cho_web`: câu vẫn nằm trên web, chủ trả lời lúc nào thì câu trả lời đi tới CEO như một lệnh web
  (`deferred_answer_instruction`), qua hàng đợi Trực ban.
* Câu của đoạn chat trong đội (`tra_loi_sau`) không bao giờ rơi về hộp hỏi của Claude Desktop. Web bận hay tắt (all1
  13/12/2026: máy bận, web trả lời mất 5 giây, hook chỉ chờ 3 giây, CEO đứng từ 15:06 tới sáng hôm sau) thì hook ghi
  thẳng câu hỏi vào kho bằng `ghi_thang`, `hoan_sang_web`; web đọc cùng kho nên hiện thẻ hỏi ngay khi rảnh.
"""

from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
import threading
import time
from typing import Any

from .text_vn import nfc

QUESTION_PENDING = "pending"
QUESTION_DEFERRED = "cho_web"
OPEN_STATUSES = (QUESTION_PENDING, QUESTION_DEFERRED)
WATCH_STALE_S = 30.0
QUESTION_GET_PATH_RE = re.compile(r"^/api/v4/questions/q-[0-9a-f]{6,32}$")
DECIDE_YOURSELF = (
    "Chủ giao bạn tự quyết. Chọn phương án tốt nhất theo luật công ty và dữ liệu đã có; việc thuộc Làn Đỏ thì "
    "không tự duyệt mà giữ nguyên hiện trạng. Ghi lý do vào quyet-dinh/, rồi báo phương án đã chọn lên web "
    "bằng tra_loi_web."
)


class QuestionWatch:
    """When the hook last asked about each question (process memory: a restart starts the clock again)."""

    def __init__(self, *, started_at: float | None = None) -> None:
        self._seen: dict[str, float] = {}
        self._lock = threading.Lock()
        self.started_at = time.time() if started_at is None else started_at

    def touch(self, question_id: str, *, now: float | None = None) -> None:
        with self._lock:
            self._seen[question_id] = time.time() if now is None else now

    def last_seen(self, question: dict[str, Any]) -> float:
        with self._lock:
            seen = self._seen.get(str(question.get("question_id") or ""))
        created = _epoch(question.get("created_at")) or 0.0
        return max(seen or 0.0, created, self.started_at)

    def listening(self, question: dict[str, Any], *, now: float | None = None) -> bool:
        status = str(question.get("status") or "")
        if status == QUESTION_DEFERRED:
            return True
        if status != QUESTION_PENDING:
            return False
        current = time.time() if now is None else now
        return current - self.last_seen(question) <= WATCH_STALE_S


def _epoch(value: Any) -> float | None:
    if not value:
        return None
    try:
        return dt.datetime.fromisoformat(str(value).replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def read_question(db_path: str, question_id: str) -> dict[str, Any] | None:
    """One question on a private connection, so the hook's polling never waits behind the API lock."""
    from .office_ops import OfficeOperationsEngine

    conn = sqlite3.connect(db_path, timeout=5.0)
    conn.row_factory = sqlite3.Row
    try:
        row = conn.execute(
            "SELECT * FROM office_questions WHERE question_id = ?", (nfc(str(question_id or "")).strip(),)
        ).fetchone()
        return OfficeOperationsEngine._row_to_question_dict(row) if row is not None else None
    finally:
        conn.close()


GHI_THANG_CHO_S = 10.0


def _mo_kho(db_path: Any) -> sqlite3.Connection | None:
    from pathlib import Path

    if not Path(str(db_path)).is_file():
        return None  # chưa có công ty ở đây: không tự tạo kho rỗng
    conn = sqlite3.connect(str(db_path), timeout=GHI_THANG_CHO_S)
    conn.row_factory = sqlite3.Row
    return conn


def ghi_thang(db_path: Any, payload: dict[str, Any], *, attachments: dict[str, Any] | None = None) -> str | None:
    """Ghi thẳng một câu hỏi của đội vào kho, không qua web; trả mã câu hỏi, None khi kho không nhận.

    Cùng `ma_gui` với lần gửi qua web nên lần gửi đó có tới muộn cũng không thành thẻ thứ hai."""
    from .office_ops import OfficeOperationsEngine
    from .memory_store import now_iso

    qid = f"q-{payload['ma_gui']}"
    cau = OfficeOperationsEngine._normalize_question_items(payload.get("questions") or [])
    try:
        conn = _mo_kho(db_path)
        if conn is None:
            return None
        try:
            gia_tri = {
                "question_id": qid,
                "session_id": str(payload.get("session_id") or "default"),
                "role_slug": str(payload.get("role_slug") or "ceo"),
                "role_title": nfc(str(payload.get("role_title") or "CEO")),
                "questions_json": json.dumps(cau, ensure_ascii=False),
                "status": QUESTION_PENDING,
                "created_at": now_iso(),
                "attachments_json": json.dumps(attachments, ensure_ascii=False) if (attachments or {}).get("tep") else None,
                "nguoi_nhan": str(payload.get("nguoi_nhan") or "chu"),
                "tra_loi_sau": 1,
            }
            co = {str(r[1]) for r in conn.execute("PRAGMA table_info(office_questions)").fetchall()}
            cot = [c for c in gia_tri if c in co]  # kho của bản cũ hơn có thể thiếu cột mới
            conn.execute(
                f"INSERT OR IGNORE INTO office_questions ({', '.join(cot)}) VALUES ({', '.join('?' * len(cot))})",
                [gia_tri[c] for c in cot],
            )
            conn.commit()
            return qid
        finally:
            conn.close()
    except sqlite3.Error:
        return None


def hoan_sang_web(db_path: Any, question_id: str) -> dict[str, Any] | None:
    """Người hỏi thôi chờ: câu còn mở chuyển sang `cho_web`. Trả câu hỏi như kho đang giữ (có khi chủ vừa trả lời
    xong), None khi kho không đọc được hay không có câu này."""
    from .office_ops import OfficeOperationsEngine

    try:
        conn = _mo_kho(db_path)
        if conn is None:
            return None
        try:
            conn.execute(
                "UPDATE office_questions SET status = ? WHERE question_id = ? AND status IN (?, 'het_han')",
                (QUESTION_DEFERRED, question_id, QUESTION_PENDING),
            )
            conn.commit()
            row = conn.execute("SELECT * FROM office_questions WHERE question_id = ?", (question_id,)).fetchone()
            return OfficeOperationsEngine._row_to_question_dict(row) if row is not None else None
        finally:
            conn.close()
    except sqlite3.Error:
        return None


def cau_vua_hoi(db_path: Any, session_id: str, questions: list[Any], *, trong_s: float = 1800.0) -> dict[str, Any] | None:
    """Thẻ mới nhất của đúng bộ câu hỏi này, đoạn chat này, trong nửa giờ qua."""
    from .office_ops import OfficeOperationsEngine

    chu = [nfc(str(q.get("question") or "")).strip() for q in questions if isinstance(q, dict)]
    try:
        conn = _mo_kho(db_path)
        if conn is None:
            return None
        try:
            for row in conn.execute(
                "SELECT * FROM office_questions WHERE session_id = ? ORDER BY created_at DESC LIMIT 5", (session_id,)
            ).fetchall():
                q = OfficeOperationsEngine._row_to_question_dict(row)
                if [str(x.get("question") or "") for x in q["questions"]] != chu:
                    continue
                return q if time.time() - (_epoch(q["created_at"]) or 0.0) <= trong_s else None
        finally:
            conn.close()
    except sqlite3.Error:
        pass
    return None


def cau_dang_mo(db_path: Any, role_slug: str, questions: list[Any]) -> str | None:
    """Mã câu hỏi còn mở mà đúng vai này đã hỏi đúng các câu này: hỏi lần nữa chỉ làm sổ của chủ dài thêm."""
    chu = [nfc(str(q.get("question") or "")).strip() for q in questions if isinstance(q, dict)]
    try:
        conn = _mo_kho(db_path)
        if conn is None:
            return None
        try:
            for r in conn.execute(
                "SELECT question_id, questions_json FROM office_questions WHERE role_slug = ? AND status = ? ORDER BY created_at DESC",
                (role_slug, QUESTION_DEFERRED),
            ).fetchall():
                cu = json.loads(r["questions_json"] or "[]")
                if [str(x.get("question") or "") for x in cu if isinstance(x, dict)] == chu:
                    return str(r["question_id"])
        finally:
            conn.close()
    except (sqlite3.Error, ValueError):
        pass
    return None


def with_listening(questions: list[dict[str, Any]], watch: QuestionWatch, *, now: float | None = None) -> list[dict[str, Any]]:
    """Adds `nghe` (someone still waits for this answer) and `cach_nhan` (how the answer travels)."""
    out = []
    for q in questions:
        deferred = str(q.get("status") or "") == QUESTION_DEFERRED
        out.append({**q, "nghe": watch.listening(q, now=now), "cach_nhan": "truc_ban" if deferred else "hook"})
    return out


def stale_question_ids(questions: list[dict[str, Any]], watch: QuestionWatch, *, now: float | None = None) -> list[str]:
    return [
        str(q["question_id"])
        for q in questions
        if str(q.get("status") or "") == QUESTION_PENDING and not watch.listening(q, now=now)
    ]


def _when(created_at: Any) -> str:
    ts = _epoch(created_at)
    return dt.datetime.fromtimestamp(ts).strftime("%H:%M %d/%m") if ts else ""


def deferred_answer_instruction(
    question: dict[str, Any],
    action: str,
    answers: dict[str, str] | None = None,
    *,
    relay: dict[str, str] | None = None,
) -> str:
    """The web instruction that carries an answer to a question the asker stopped waiting for (`cho_web`).

    `relay` ({"ten", "local_id"}): the question came from another chat of the team; the CEO carries the answer
    there with SendMessage and clarifies first when the chat will need more than the bare answer.
    """
    qid = str(question.get("question_id") or "")
    asked = _when(question.get("created_at"))
    when = f" lúc {asked}" if asked else ""
    if relay:
        head = f"Đoạn chat {relay.get('ten') or 'thành viên'} hỏi chủ{when}; chủ trả lời trên web câu hỏi {qid}."
        tail = (
            f"Nhắn câu trả lời này tới đoạn chat {relay.get('ten') or ''} bằng SendMessage (to: {relay.get('local_id')}). "
            "Nếu đoạn chat đó cần thêm thông tin hay việc vượt quyền của nó, CEO làm rõ hoặc xử lý trước rồi mới nhắn."
        )
    else:
        head = f"Chủ trả lời trên web câu hỏi {qid}" + (f" (bạn hỏi{when})" if asked else "") + "."
        tail = "Làm tiếp theo câu trả lời này."
    items = [q for q in question.get("questions") or [] if isinstance(q, dict)]
    if action == "answer":
        given = {nfc(str(k)).strip(): nfc(str(v)).strip() for k, v in (answers or {}).items()}
        lines = []
        for q in items:
            text = nfc(str(q.get("question") or "")).strip()
            reply = given.get(text) or given.get(nfc(str(q.get("header") or "")).strip()) or "(chủ bỏ trống)"
            lines.append(f"- {text}\n  → {reply}")
        return nfc(head + "\n" + "\n".join(lines) + "\n" + tail)
    titles = "; ".join(nfc(str(q.get("question") or "")).strip() for q in items)
    if action == "claude_tu_quyet":
        if relay:
            return nfc(
                f"{head}\nCâu hỏi: {titles}\nChủ giao CEO xử lý: tự quyết theo luật công ty (Làn Đỏ thì không tự duyệt), "
                f"ghi lý do vào quyet-dinh/, báo chủ bằng tra_loi_web, rồi nhắn đoạn chat đó bằng SendMessage "
                f"(to: {relay.get('local_id')})."
            )
        return nfc(f"{head}\nCâu hỏi: {titles}\n{DECIDE_YOURSELF}")
    if relay:
        return nfc(f"{head}\nCâu hỏi: {titles}\nChủ bỏ qua câu này. Nhắn đoạn chat đó giữ nguyên hiện trạng (to: {relay.get('local_id')}).")
    return nfc(f"{head}\nCâu hỏi: {titles}\nChủ bỏ qua câu này: giữ nguyên hiện trạng, đừng hỏi lại.")
