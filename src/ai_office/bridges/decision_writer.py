"""
Atomic Red-Lane Decision Blackboard Manager (`ai_office.bridges.decision_writer`)
=================================================================================
Reads, enqueues, and atomically updates CEO approvals in `ops/DECISIONS.md`
using OS file locking (`fcntl.flock`), Unicode `NFC` normalization, and atomic
`os.replace()` so mobile bridges (Telegram, Lark, Zalo) and the Web Command
Center never corrupt the Markdown blackboard under concurrent writes.
"""

from __future__ import annotations

from contextlib import contextmanager
import datetime as dt
import os
import re
from pathlib import Path
from typing import Any, Iterator

try:
    import fcntl
except ImportError:  # Windows
    fcntl = None  # type: ignore[assignment]
    import msvcrt

from ..security import o_co_ma_quyet_dinh
from ..text_vn import nfc

DECISION_ID_RE = re.compile(r"\b((?:DEC|RED|YEL)-[A-Za-z0-9_-]+)\b", flags=re.IGNORECASE)


@contextmanager
def _exclusive_file_lock(lock_path: Path) -> Iterator[None]:
    with lock_path.open("a+b") as lf:
        if fcntl is not None:
            fcntl.flock(lf.fileno(), fcntl.LOCK_EX)
            try:
                yield
            finally:
                fcntl.flock(lf.fileno(), fcntl.LOCK_UN)
        else:
            lf.seek(0)
            msvcrt.locking(lf.fileno(), msvcrt.LK_LOCK, 1)
            try:
                yield
            finally:
                lf.seek(0)
                msvcrt.locking(lf.fileno(), msvcrt.LK_UNLCK, 1)


def _extract_row_id(line: str, row_idx: int) -> str:
    m = DECISION_ID_RE.search(line)
    if m:
        return m.group(1).upper()
    return f"DEC-{row_idx:03d}"


_NHAN_DAM_RE = re.compile(r"^\*\*(.+?)\*\*")
_HET_NHAN_RE = re.compile(r"\s*(?:[(:,;—–]|\s-\s)")
_NHAN_DUYET = ("DUYỆT", "ĐÃ DUYỆT", "APPROVED", "APPROVE")
_NHAN_BAC_BO = ("BÁC BỎ", "KHÔNG DUYỆT", "TỪ CHỐI", "REJECTED", "REJECT")
_NHAN_SUA = ("YÊU CẦU SỬA", "CHỈNH SỬA", "CẦN SỬA", "NÊN SỬA", "SỬA")


def trang_thai_o_quyet_dinh(cell: str) -> str:
    """Trạng thái của ô quyết định, chỉ từ NHÃN ở đầu ô: `**DUYỆT** (…): ghi chú` (cách `apply_ceo_decision_to_blackboard`
    viết), hoặc chữ đầu ô viết tay kiểu cũ (`DUYỆT`, `KHÔNG DUYỆT: …`). Ghi chú tự do phía sau không bao giờ được đọc:
    `**YÊU CẦU SỬA** (…): … rồi duyệt lại` là yêu cầu sửa, không phải đã duyệt."""
    text = re.sub(r"^[^\w*]+", "", nfc(str(cell or "")).strip())
    m = _NHAN_DAM_RE.match(text)
    nhan = m.group(1) if m else _HET_NHAN_RE.split(text, maxsplit=1)[0]
    nhan = re.sub(r"\s+", " ", re.sub(r"^[^\w]+", "", nhan)).strip().upper()
    if not nhan:
        return "pending"
    for tien_to, trang_thai in (
        (_NHAN_BAC_BO, "rejected"),
        (_NHAN_SUA, "changes_requested"),
        (_NHAN_DUYET, "approved"),
    ):
        if any(nhan == t or nhan.startswith(t + " ") for t in tien_to):
            return trang_thai
    return "pending"


def list_decisions(decisions_file: Path) -> list[dict[str, Any]]:
    if not decisions_file.exists():
        return []
    items: list[dict[str, Any]] = []
    data_row_idx = 0
    for line_no, raw_line in enumerate(decisions_file.read_text(encoding="utf-8").splitlines(), start=1):
        line = nfc(raw_line).strip()
        if not line.startswith("|"):
            continue
        cols = [c.strip() for c in line.strip("|").split("|")]
        if len(cols) < 6:
            continue
        if cols[0].lower() in ("ngày", "date") or set(cols[0]) <= {":", "-", " "}:
            continue
        data_row_idx += 1
        did = _extract_row_id(line, data_row_idx)
        ceo_col = cols[5]
        state = trang_thai_o_quyet_dinh(ceo_col)

        clean_lane = re.sub(r"^[\U0001F300-\U0001FAFF\u2600-\u27BF\s]+", "", cols[2]).strip() or "Làn Đỏ"
        clean_proposal = re.sub(
            r"^`?\[(?:DEC|RED|YEL)-[A-Za-z0-9_-]+\]`?\s*",
            "",
            cols[3],
            flags=re.IGNORECASE,
        ).strip()

        items.append(
            {
                "id": did,
                "decision_id": did,
                "line_no": line_no,
                "date": cols[0].strip(" `"),
                "department": cols[1].strip(" `"),
                "lane": clean_lane,
                "proposal": clean_proposal or cols[3],
                "raw_proposal": cols[3],
                "options": cols[4],
                "ceo_decision": ceo_col,
                "state": state,
            }
        )
    return items


def enqueue_decision_request(
    decisions_file: Path,
    *,
    decision_id: str,
    department: str,
    proposal: str,
    options: str = "A: DUYỆT / B: YÊU CẦU SỬA / C: BÁC BỎ",
    lane: str = "Làn Đỏ",
) -> dict[str, Any]:
    decisions_file.parent.mkdir(parents=True, exist_ok=True)
    lock_path = decisions_file.with_suffix(".md.lock")
    did = nfc(decision_id).strip().upper()
    today = dt.date.today().isoformat()

    with _exclusive_file_lock(lock_path):
        if not decisions_file.exists():
            base_txt = (
                "# Hàng Đợi Phê Duyệt Làn Vàng & Làn Đỏ Của CEO (`ops/DECISIONS.md`)\n\n"
                "| Ngày | Phòng hỏi | Phân làn | Câu hỏi / Đề xuất cần duyệt | Các phương án | Quyết định của CEO |\n"
                "| :--- | :--- | :-: | :--- | :--- | :--- |\n"
            )
        else:
            base_txt = nfc(decisions_file.read_text(encoding="utf-8"))
            if not base_txt.endswith("\n"):
                base_txt += "\n"

        prop_clean = nfc(proposal).replace("|", "/").strip()
        if not o_co_ma_quyet_dinh(did, [prop_clean]):
            prop_clean = f"`[{did}]` {prop_clean}"
        row = (
            f"| `{today}` | `{nfc(department).strip().lower()}` | {nfc(lane).strip()} "
            f"| {prop_clean} | {nfc(options).replace('|', '/').strip()} | *(Chờ CEO duyệt)* |\n"
        )
        tmp = decisions_file.with_suffix(".md.tmp")
        tmp.write_text(base_txt + row, encoding="utf-8")
        os.replace(tmp, decisions_file)

    return {"ok": True, "decision_id": did, "decisions_file": str(decisions_file)}


def apply_ceo_decision_to_blackboard(
    decisions_file: Path,
    *,
    decision_id: str,
    action: str,
    actor_name: str = "CEO",
    note: str = "",
) -> dict[str, Any]:
    """
    Atomically record CEO's decision (`approve` | `revise` | `reject`) on `decision_id`
    inside `ops/DECISIONS.md`.
    """
    if not decisions_file.exists():
        return {"ok": False, "error": f"Không tìm thấy tệp `{decisions_file}`"}

    act = nfc(action).strip().lower()
    if act in ("approve", "approved", "duyet", "duyệt"):
        label = "DUYỆT"
    elif act in ("revise", "sua", "sửa", "yeu_cau_sua"):
        label = "YÊU CẦU SỬA"
    elif act in ("reject", "rejected", "bac_bo", "bác bỏ", "huy"):
        label = "BÁC BỎ"
    else:
        return {"ok": False, "error": f"Hành động không hợp lệ: {action!r}"}

    target_id = nfc(decision_id).strip().upper()
    stamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    actor_clean = nfc(actor_name).replace("|", "/").strip() or "CEO"
    note_clean = nfc(note).replace("|", "/").strip()
    verdict_cell = f"**{label}** ({actor_clean} — {stamp})"
    if note_clean:
        verdict_cell += f": {note_clean}"

    lock_path = decisions_file.with_suffix(".md.lock")
    updated = False
    with _exclusive_file_lock(lock_path):
        lines = nfc(decisions_file.read_text(encoding="utf-8")).splitlines()
        out_lines: list[str] = []
        data_row_idx = 0
        for line in lines:
            s = line.strip()
            if s.startswith("|"):
                cols = [c.strip() for c in s.strip("|").split("|")]
                if len(cols) >= 6 and cols[0].lower() not in ("ngày", "date") and not (set(cols[0]) <= {":", "-", " "}):
                    data_row_idx += 1
                    # Khớp đúng mã (ranh giới như verify_red_lane_approval) ở các ô mã, bỏ qua ô phán quyết;
                    # mã tự đánh số DEC-00n chỉ dùng cho dòng không có mã nào.
                    tu_danh_so = DECISION_ID_RE.search(s) is None and _extract_row_id(s, data_row_idx) == target_id
                    if o_co_ma_quyet_dinh(target_id, cols[:5]) or tu_danh_so:
                        cols[5] = verdict_cell
                        if not o_co_ma_quyet_dinh(target_id, [cols[3]]):
                            cols[3] = f"`[{target_id}]` {cols[3]}"
                        line = "| " + " | ".join(cols[:6]) + " |"
                        updated = True
            out_lines.append(line)

        if not updated:
            return {"ok": False, "error": f"Không tìm thấy mã đề xuất `{target_id}` trong `{decisions_file}`"}

        tmp = decisions_file.with_suffix(".md.tmp")
        tmp.write_text("\n".join(out_lines) + "\n", encoding="utf-8")
        os.replace(tmp, decisions_file)

    return {
        "ok": True,
        "decision_id": target_id,
        "verdict_label": label,
        "verdict_cell": verdict_cell,
        "decisions_file": str(decisions_file),
    }
