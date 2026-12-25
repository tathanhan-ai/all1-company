#!/usr/bin/env python3
r"""Claude Code hook for the web-driven **Trực ban** session (`ai_office.hooks.truc_ban_hook`).

Registered next to `office_hook.py` in the workspace `.claude/settings.json`:

* `UserPromptSubmit` — `/truc-ban` (or `/vanphong-ai:truc-ban`) marks the current session as the
  Trực ban; `/truc-ban nghỉ` ends duty. Fast, never blocks the prompt.
* `Stop` (registered with `"asyncRewake": true`) — only for the Trực ban session: long-polls the web
  queue (`desktop_bridge.wait_for_instruction`). When an instruction arrives it prints it to stderr and
  exits with code 2, which Claude Code documents as "wakes Claude immediately even when the session is
  idle". A newer Stop event supersedes an older waiter (generation counter), so at most one waits.
* `AI_OFFICE_TRUC_BAN_MODE=block` — fallback for clients that ignore `asyncRewake`: the hook waits
  synchronously (< hook timeout) and returns `{"decision": "block", "reason": ...}`; on timeout it asks
  Claude to call MCP `tuc_truc` (a tool call resets Claude Code's consecutive-block cap) and stop.
* `SessionStart` (`startup|resume`, also `asyncRewake`) — when Claude Desktop (re)starts the Trực ban's process
  (after the app or the machine restarted, or the chat was reopened from its link), the hook goes straight back
  to waiting, so the Trực ban returns to duty without anyone typing. Tested on Desktop: a SessionStart hook that
  exits 2 wakes the idle chat just like Stop does.
* Every other chat that has a role in the session register (`ops/so-phien.md`) waits on its role's own wake-up
  queue instead (`hang_viec.cho_danh_thuc`, same generation / owner-watch pattern), on `Stop` and on `SessionStart`
  (`startup|resume`). A prompt carrying `[ĐÁNH THỨC #<id>]` (relayed by the Trực ban) marks that wake-up as received.
* A role's chat reopened by Claude Desktop under a new Claude session id (incident 10/12/2026) is matched to its old
  register row from the head of its transcript, and the row (and the Trực ban marker, for CEO) moves to the new id
  when the old id is dead (`doi_ma_phien`), on `SessionStart` and again on `Stop`.
* The waiter watches the Claude Code process that started it (`proc_watch`). When the chat is archived or
  closed it stops waiting and leaves a `da_dong` heartbeat, so the web shows offline and no instruction is
  claimed for a chat that no longer exists. `AI_OFFICE_TRUC_BAN_WATCH_OWNER=0` turns the watch off.

All exits are fail-open (code 0) on unexpected errors so a broken bridge never traps a session.
"""

from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    _SRC_DIR = str(Path(__file__).resolve().parents[2])
    if _SRC_DIR not in sys.path:
        sys.path.insert(0, _SRC_DIR)
    os.environ.setdefault("PYTHONUTF8", "1")  # như office_hook.py

from ai_office import luot_chay, luot_theo_con  # noqa: E402
from ai_office.desktop_bridge import (  # noqa: E402
    CHAT_CLOSED_STATE,
    _connect,
    parse_session_register,
    SESSION_HEARTBEAT_ROLE,
    TRUC_BAN_ROLE,
    bump_generation,
    format_instruction_for_claude,
    is_current_waiter,
    read_truc_ban_state,
    start_duty,
    stop_duty,
    touch_heartbeat,
    wait_for_instruction,
)
from ai_office.hang_viec import (  # noqa: E402
    cau_danh_thuc,
    cho_danh_thuc,
    LY_DO_SANG_LUOT,
    danh_thuc_trong_loi,
    la_the_he_moi,
    nhan_danh_thuc_theo_ma,
    tang_the_he,
    vai_cua_phien,
)
from ai_office.hooks.proc_watch import find_session_owner, is_running  # noqa: E402

# Lệnh phải đứng đầu một dòng (không bắt buộc dòng đầu): Claude Desktop có thể chèn phần
# "Background"/tiêu đề trước lời chủ khi phiên được mở hoặc nhắn từ phiên khác.
START_RE = re.compile(r"^[ \t]*/(?:vanphong-ai:)?truc-ban\b", re.IGNORECASE | re.MULTILINE)
STOP_RE = re.compile(
    r"^[ \t]*/(?:vanphong-ai:)?truc-ban[ \t]+(?:nghỉ|nghi|tắt|tat|off|stop)\b",
    re.IGNORECASE | re.MULTILINE,
)
DEFAULT_ASYNC_WAIT_S = 23 * 3600
RESTART_SOURCES = frozenset({"startup", "resume"})
DEFAULT_BLOCK_WAIT_S = 540
KEEPALIVE_REASON = (
    "Không có lệnh mới từ web. Gọi công cụ `tuc_truc` của ai-office-memory đúng một lần, "
    "không viết thêm nội dung, rồi kết thúc lượt."
)


def _project_root(data: dict[str, Any]) -> Path:
    for key in ("CLAUDE_PROJECT_DIR", "AI_OFFICE_ROOT"):
        val = os.environ.get(key, "").strip()
        if val:
            return Path(val).resolve()
    cwd = str(data.get("cwd") or "").strip()
    return Path(cwd).resolve() if cwd else Path.cwd().resolve()


def _db_path(root: Path) -> Path:
    return root / ".memory" / "office_brain.db"


def _float_env(name: str, default: float) -> float:
    try:
        return max(1.0, float(os.environ.get(name, "") or default))
    except ValueError:
        return default


def _vai_an_toan(root: Path, session_id: str) -> str | None:
    try:
        return vai_cua_phien(root, session_id)
    except Exception:  # noqa: BLE001
        return None


def _local_id(root: Path, session_id: str) -> str | None:
    for row in parse_session_register(root).get("rows", []):
        if str(row.get("ma_phien") or "") == session_id and row.get("local_id"):
            return str(row["local_id"])
    return None


def _mo_luot(root: Path, session_id: str, vai: str, ly_do: str, ma_phieu: str | None = None) -> None:
    """Mở lượt chạy của phiên; mọi lỗi nuốt, hook không bao giờ hỏng vì lượt chạy."""
    try:
        db = _db_path(root)
        if not db.is_file():
            return
        conn = _connect(db)
        try:
            luot_chay.bat_dau_luot(
                conn,
                vai=vai,
                session_id=session_id,
                ly_do=ly_do,
                ma_phieu=ma_phieu,
                local_id=_local_id(root, session_id),
            )
        finally:
            conn.close()
    except Exception:  # noqa: BLE001
        pass


def _dong_luot(root: Path, data: dict[str, Any], session_id: str) -> None:
    """Đóng lượt đang chạy của phiên khi `Stop`; mọi lỗi nuốt."""
    try:
        db = _db_path(root)
        if not db.is_file():
            return
        conn = _connect(db)
        try:
            cu = luot_chay.luot_dang_chay(conn, session_id)
            if cu is None:
                return
            cuoi = str(data.get("last_assistant_message") or "")
            so, co_loi = luot_chay.dem_cong_cu(str(data.get("transcript_path") or ""), str(cu["bat_dau_luc"]))
            luot_chay.ket_thuc_luot(
                conn,
                session_id=session_id,
                tom_tat=cuoi,
                so_cong_cu=so,
                loi=co_loi or cuoi.startswith("API Error"),
            )
        finally:
            conn.close()
    except Exception:  # noqa: BLE001
        pass


def _mo_luot_tu_loi(root: Path, session_id: str, vai: str, items: list[dict[str, Any]]) -> None:
    """Lượt mở từ lời đánh thức: lý do và phiếu theo lời đầu (cũ nhất).

    Lời chỉ có "kiểm tin khách" (3 phút một lần) không mở lượt: phần lớn không có tin, mở lượt thì biểu đồ lượt chạy
    và danh sách lượt của vai ngập dòng rỗng."""
    if items and all(str(i.get("ly_do") or "") == "kiem_tin_khach" for i in items):
        return
    dau = items[0] if items else {}
    _mo_luot(
        root,
        session_id,
        vai,
        LY_DO_SANG_LUOT.get(str(dau.get("ly_do") or ""), "khac"),
        str(dau.get("ma_phieu") or "") or None,
    )


def handle_user_prompt_submit(data: dict[str, Any], root: Path) -> None:
    prompt = str(data.get("prompt") or "")
    session_id = str(data.get("session_id") or "").strip()
    if not session_id:
        return
    if STOP_RE.search(prompt):
        state = read_truc_ban_state(root)
        if state.get("session_id") == session_id:
            stop_duty(root)
            touch_heartbeat(_db_path(root), session_id=session_id, role=TRUC_BAN_ROLE, state="nghi_truc")
    elif START_RE.search(prompt):
        start_duty(root, session_id)
        touch_heartbeat(_db_path(root), session_id=session_id, role=TRUC_BAN_ROLE, state="dang_lam", detail="nhan truc")
    elif read_truc_ban_state(root).get("session_id") == session_id:
        # Chủ gõ thẳng vào đoạn chat Trực ban trong Desktop: vẫn là Trực ban, đang làm.
        touch_heartbeat(_db_path(root), session_id=session_id, role=TRUC_BAN_ROLE, state="dang_lam", detail="chu go")
    else:
        # Đoạn chat phòng / thành viên: web vẽ trạng thái từng nhánh của cây.
        touch_heartbeat(_db_path(root), session_id=session_id, role=SESSION_HEARTBEAT_ROLE, state="dang_lam")
    danh_thuc_id = danh_thuc_trong_loi(prompt)
    loi = None
    if danh_thuc_id is not None:
        # Trực ban chuyển lời đánh thức sang đoạn chat này: lời đó đã có người nhận.
        loi = nhan_danh_thuc_theo_ma(_db_path(root), danh_thuc_id, session_id=session_id)
    if STOP_RE.search(prompt) or START_RE.search(prompt):
        return  # lệnh nhận/nghỉ trực không phải một lượt làm việc
    try:
        vai = vai_cua_phien(root, session_id)
    except Exception:  # noqa: BLE001
        vai = None
    if vai:
        if loi is not None:
            _mo_luot_tu_loi(root, session_id, vai, [loi])
        else:
            # Lời của app khi đoạn chat con xong việc, tin của đoạn chat khác: không phải chủ gõ.
            from ai_office.duyet_chat import la_chu_go

            _mo_luot(root, session_id, vai, "chu_go" if la_chu_go(prompt) else "khac")


def mark_session_idle(data: dict[str, Any], root: Path) -> None:
    session_id = str(data.get("session_id") or "").strip()
    if session_id:
        touch_heartbeat(_db_path(root), session_id=session_id, role=SESSION_HEARTBEAT_ROLE, state="ranh")


def _duty_session(data: dict[str, Any], root: Path) -> str | None:
    """The session id when this hook runs in the Trực ban chat and duty is not paused, else None."""
    session_id = str(data.get("session_id") or "").strip()
    state = read_truc_ban_state(root)
    if not session_id or not state or state.get("session_id") != session_id or state.get("paused"):
        return None
    return session_id


def _ngat_luot_cu(root: Path, session_id: str) -> None:
    """Lượt đang chạy của phiên chết theo tiến trình cũ: đóng thành bị ngắt trước khi chờ; mọi lỗi nuốt."""
    try:
        db = _db_path(root)
        if not session_id or not db.is_file():
            return
        conn = _connect(db)
        try:
            luot_chay.ngat_luot_cua_phien(conn, session_id=session_id)
        finally:
            conn.close()
    except Exception:  # noqa: BLE001
        pass


def _tu_doi_ma_phien(data: dict[str, Any], root: Path) -> None:
    """Đoạn chat vai mở lại với mã phiên Claude mới: sổ phiên (và phiên trực của CEO) theo mã mới
    (`doi_ma_phien.cap_nhat_khi_mo_lai`). Mã đã có trong sổ thì không làm gì; mọi lỗi nuốt."""
    sid = str(data.get("session_id") or "").strip()
    if not sid:
        return
    try:
        if vai_cua_phien(root, sid):
            return
        from ai_office.doi_ma_phien import cap_nhat_khi_mo_lai

        cap_nhat_khi_mo_lai(root, sid, str(data.get("transcript_path") or "") or None)
    except Exception:  # noqa: BLE001
        pass


def handle_session_start(data: dict[str, Any], root: Path) -> tuple[int, str, str]:
    """Claude Desktop started (or restarted) a chat's process: the Trực ban (or a role's chat) goes back to waiting."""
    if str(data.get("source") or "").strip().lower() not in RESTART_SOURCES:
        return 0, "", ""
    # The old process is gone: its run cannot finish (otherwise the waiter's fresh heartbeats keep it "running").
    _ngat_luot_cu(root, str(data.get("session_id") or "").strip())
    # Reopened with a new Claude session id: fix the register first, so the waiter below waits on the role's queue.
    _tu_doi_ma_phien(data, root)
    if os.environ.get("AI_OFFICE_TRUC_BAN_MODE", "async").strip().lower() == "block":
        return 0, "", ""  # SessionStart cannot block; the next Stop takes over
    session_id = _duty_session(data, root)
    if session_id is None:
        sid = str(data.get("session_id") or "").strip()
        vai = vai_cua_phien(root, sid) if sid else None
        if vai and vai != TRUC_BAN_ROLE:
            return _wait_for_role(root, sid, vai)
        return 0, "", ""
    touch_heartbeat(_db_path(root), session_id=session_id, role=TRUC_BAN_ROLE, state="cho_lenh", detail="vao lai ca")
    return _wait_for_web(root, session_id, mode="async")


def handle_stop(data: dict[str, Any], root: Path) -> tuple[int, str, str]:
    """Return (exit_code, stdout_text, stderr_text)."""
    session_id = str(data.get("session_id") or "").strip()
    # SessionStart có thể chạy trước khi transcript có dòng đầu: hết lượt thì thử lại việc theo mã phiên mới.
    _tu_doi_ma_phien(data, root)
    state = read_truc_ban_state(root)
    mode = os.environ.get("AI_OFFICE_TRUC_BAN_MODE", "async").strip().lower()
    if session_id and (_vai_an_toan(root, session_id) is not None):
        _dong_luot(root, data, session_id)
    if not session_id or not state or state.get("session_id") != session_id:
        # Đoạn chat của một vai (không phải phiên trực): chờ hàng đánh thức riêng của vai.
        vai = vai_cua_phien(root, session_id) if session_id else None
        if vai and vai != TRUC_BAN_ROLE and mode != "block":
            return _wait_for_role(root, session_id, vai)
        mark_session_idle(data, root)
        return 0, "", ""
    if state.get("paused"):
        return 0, "", ""
    return _wait_for_web(root, session_id, mode=mode)


def _wait_for_role(root: Path, session_id: str, vai: str) -> tuple[int, str, str]:
    """Đoạn chat của một vai chờ hàng đánh thức riêng của vai, cùng khuôn `_wait_for_web` (chế độ async)."""
    db = _db_path(root)
    if not db.is_file():
        return 0, "", ""
    generation = tang_the_he(db, session_id)
    owner = find_session_owner() if os.environ.get("AI_OFFICE_TRUC_BAN_WATCH_OWNER", "1") != "0" else None
    closed = False

    def still_current() -> bool:
        nonlocal closed
        if owner is not None and not is_running(owner):
            closed = True
            return False
        return la_the_he_moi(db, session_id, generation)

    items = cho_danh_thuc(
        db,
        vai=vai,
        session_id=session_id,
        timeout_s=_float_env("AI_OFFICE_TRUC_BAN_WAIT_S", DEFAULT_ASYNC_WAIT_S),
        should_continue=still_current,
    )
    if not items:
        if closed and la_the_he_moi(db, session_id, generation):
            touch_heartbeat(
                db, session_id=session_id, role=SESSION_HEARTBEAT_ROLE, state=CHAT_CLOSED_STATE, detail="phien da dong"
            )
        return 0, "", ""
    _mo_luot_tu_loi(root, session_id, vai, items)
    return 2, "", cau_danh_thuc(items, session_id=session_id)


def _mo_luot_tu_lenh(root: Path, session_id: str, item: dict[str, Any]) -> None:
    """Lượt của Trực ban mở từ lệnh web: lời đánh thức của `ceo` (meta) hoặc lệnh của chủ."""
    meta = item.get("meta") if isinstance(item.get("meta"), dict) else {}
    kind = str(item.get("kind") or "")
    if str(meta.get("vai") or "") == TRUC_BAN_ROLE and meta.get("ly_do"):
        ly_do = LY_DO_SANG_LUOT.get(str(meta.get("ly_do")), "khac")
        ma = str(meta.get("ma_phieu") or "") or None
    elif kind in ("web_chi_dao", "web_phong_van"):
        ly_do, ma = "chu_go", None
    else:
        ly_do, ma = "khac", None
    _mo_luot(root, session_id, TRUC_BAN_ROLE, ly_do, ma)


def _kem_ma_phien(text: str, session_id: str) -> str:
    """Lệnh web gửi CEO kèm mã phiên hiện tại (10/12/2026: sau khi Claude Desktop mở lại, CEO dùng mã cũ trong trí nhớ
    nên công cụ phiếu từ chối; các lời đánh thức vai đã kèm dòng này)."""
    from ai_office.ban_giao_ca import gio_vn_nay

    sid = str(session_id or "").strip()
    return f"{text}\nMã phiên này: {sid}. Giờ hiện tại: {gio_vn_nay()}." if sid else text


def _wait_for_web(root: Path, session_id: str, *, mode: str) -> tuple[int, str, str]:
    """Wait for the next web instruction as the newest waiter of this chat (Stop and SessionStart share it)."""
    generation = bump_generation(root, session_id)
    if generation is None:
        return 0, "", ""
    db = _db_path(root)
    owner = find_session_owner() if os.environ.get("AI_OFFICE_TRUC_BAN_WATCH_OWNER", "1") != "0" else None
    closed = False

    def still_current() -> bool:
        nonlocal closed
        if owner is not None and not is_running(owner):
            closed = True
            return False
        return is_current_waiter(root, session_id, generation)

    def chat_closed() -> bool:
        if closed and is_current_waiter(root, session_id, generation):
            touch_heartbeat(db, session_id=session_id, role=TRUC_BAN_ROLE, state=CHAT_CLOSED_STATE, detail="phien da dong")
            return True
        return False

    if mode == "block":
        item = wait_for_instruction(
            db,
            session_id=session_id,
            timeout_s=_float_env("AI_OFFICE_TRUC_BAN_WAIT_S", DEFAULT_BLOCK_WAIT_S),
            should_continue=still_current,
        )
        if item is not None:
            _mo_luot_tu_lenh(root, session_id, item)
            return 0, json.dumps({"decision": "block", "reason": _kem_ma_phien(format_instruction_for_claude(item), session_id)}), ""
        if chat_closed():
            return 0, "", ""
        if still_current() and os.environ.get("AI_OFFICE_TRUC_BAN_KEEPALIVE", "1") != "0":
            return 0, json.dumps({"decision": "block", "reason": KEEPALIVE_REASON}), ""
        return 0, "", ""

    item = wait_for_instruction(
        db,
        session_id=session_id,
        timeout_s=_float_env("AI_OFFICE_TRUC_BAN_WAIT_S", DEFAULT_ASYNC_WAIT_S),
        should_continue=still_current,
    )
    if item is None:
        chat_closed()
        return 0, "", ""
    _mo_luot_tu_lenh(root, session_id, item)
    return 2, "", _kem_ma_phien(format_instruction_for_claude(item), session_id)


def process(data: dict[str, Any]) -> tuple[int, str, str]:
    root = _project_root(data)
    event = str(data.get("hook_event_name") or "")
    if event == "UserPromptSubmit":
        if luot_theo_con.chan(data, root):
            return 0, "", ""  # `office_hook` chặn lời này: không có lượt nào chạy, nên không mở lượt, không đổi nhịp tim
        handle_user_prompt_submit(data, root)
        return 0, "", ""
    if event == "Stop":
        return handle_stop(data, root)
    if event == "SessionStart":
        return handle_session_start(data, root)
    return 0, "", ""


def _write(stream: Any, text: str) -> None:
    if not text:
        return
    buf = getattr(stream, "buffer", None)
    if buf is not None:
        buf.write((text + "\n").encode("utf-8"))
        buf.flush()
    else:
        stream.write(text + "\n")
        stream.flush()


def main() -> None:
    code, out, err = 0, "", ""
    try:
        raw = sys.stdin.buffer.read().decode("utf-8", errors="replace").strip()
        data = json.loads(raw) if raw else {}
        if isinstance(data, dict):
            code, out, err = process(data)
    except Exception:  # noqa: BLE001 - fail open: never trap the session
        code, out, err = 0, "", ""
    _write(sys.stdout, out)
    _write(sys.stderr, err)
    sys.exit(code)


if __name__ == "__main__":
    main()
