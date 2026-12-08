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
"""

from __future__ import annotations

import datetime as dt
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
