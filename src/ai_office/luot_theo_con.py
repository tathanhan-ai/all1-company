"""Lượt thừa của đoạn chat phòng mỗi khi đoạn chat con xong việc (`ai_office.luot_theo_con`, docs/36 mục D2).

Đoạn chat A mở đoạn chat B thì mỗi lần B hết lượt, Claude Desktop tự gửi vào A một lời "phiên … vừa xong một lượt" và A chạy
một lượt. Văn phòng đã có đường riêng để gọi đúng người (`hang_viec`: tới lượt chấm, việc con xong, có người báo kẹt), nên
phần lớn các lượt đó chỉ để đáp "đã nhận". Đo trên All1 tới 24/12/2026: 211 lượt, 184 lượt không làm gì. Ở một khách, Sale xem
tin 3 phút một lần thì đoạn chat phòng cũng chạy theo 3 phút một lần, bằng bộ não đắt hơn: 207 lượt trong một ngày rưỡi.

Hook `UserPromptSubmit` hỏi `chan(...)`: có câu trả về thì chặn, lời đó không tới model (thử bản Claude Code 2.1.355: 0 lượt gọi,
hook `Stop` không chạy). Chỉ chặn khi chắc là thừa. Không chặn khi:

* đoạn chat là CEO, hoặc không phải đoạn chat của đội;
* chủ vừa gõ vào chính đoạn chat phòng đó (`CHU_VUA_GO`): chủ có thể đang đợi việc của đoạn chat con;
* con nhắc tên phòng, hỏi, nhờ, đề nghị hay báo sai lệch (việc máy gọi con làm theo lịch thì chỉ tính khi nhắc tên phòng);
* có điều gì khác lạ: con dừng giữa chừng, con không có trong sổ phiên, lời dạng khác, lỗi khi đọc.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import Any

from .text_vn import nfc

CHU_VUA_GO = dt.timedelta(hours=3)
VIEC_MAY = frozenset({"kiem_tin_khach", "lich_tu_chay"})  # máy gọi con theo lịch, không ai trong phòng đang đợi
TEP_DEM = Path(".memory") / "luot-theo-con.json"
GIU_NGAY = 14
_DUOI_BAN_GHI = 2_000_000

_DAU = "<side-sessions-event>"
_KHOI_RE = re.compile(r"<system-reminder>(.*?)</system-reminder>", re.S)
_SU_KIEN_RE = re.compile(r"<side-sessions-event>.*?</side-sessions-event>", re.S)
_CON_RE = re.compile(r'^\s*The session "(?P<ten>.*?)" you started \((?P<dia_chi>local_[0-9a-fA-F-]+)\)(?P<con>.*)$', re.S)
_PHIEN_RE = re.compile(r"Its Claude Code session is ([0-9a-fA-F-]{36})")
_BAO_CAO_RE = re.compile(r'It reported \([^)]*\): "(.*)" Read it with ', re.S)
_CAN_TOI_RE = re.compile(
    r"\?|(?<!\w)(?:hỏi|xin ý|cho ý|nhờ|đề nghị|đề xuất|chưa rõ|không rõ|ghi nhầm|sai|lệch|khác với|kẹt|chưa nhận|"
    r"cần (?:anh|phòng|quyết|chốt|xem|duyệt|sửa|thêm))(?!\w)",
    re.IGNORECASE,
)


def _luc(raw: Any) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(raw or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _chu_vua_go(transcript: Any, now: dt.datetime) -> bool:
    """Chủ có tự gõ vào đoạn chat này trong `CHU_VUA_GO` không. Không đọc được bản ghi thì coi như có."""
    from .lenh_chu import _duoi_tep, _nguoi_go

    path = Path(str(transcript or ""))
    if not str(transcript or "").strip() or not path.is_file():
        return True
    for raw in reversed(_duoi_tep(path, _DUOI_BAN_GHI)[0]):
        if b'"human"' not in raw:
            continue
        try:
            d = json.loads(raw)
        except ValueError:
            continue
        if isinstance(d, dict) and _nguoi_go(d):
            luc = _luc(d.get("timestamp"))
            return luc is None or now - luc < CHU_VUA_GO
    return False


def _con_chay_viec_may(conn: sqlite3.Connection, phien: str) -> bool:
    """Lượt vừa xong của đoạn chat con là việc máy gọi theo lịch, hoặc lượt con tự khai không có việc."""
    loi = conn.execute(
        "SELECT ly_do, nhan_luc FROM danh_thuc WHERE nhan_boi = ? AND trang_thai = 'da_nhan' AND nhan_luc IS NOT NULL "
        "ORDER BY nhan_luc DESC, id DESC LIMIT 5",
        (phien,),
    ).fetchall()
    luot = conn.execute(
        "SELECT ly_do, bat_dau_luc, ket_qua, khong_co_viec FROM luot_chay WHERE session_id = ? ORDER BY id DESC LIMIT 1", (phien,)
    ).fetchone()
    moc = _luc(loi[0][1]) if loi else None
    mo = _luc(luot[1]) if luot is not None else None
    # Lời xem tin khách không mở lượt trong sổ (`truc_ban_hook._mo_luot_tu_loi`), nên so mốc: sau lời của máy mà còn một
    # lượt khác thì lượt vừa xong là lượt đó.
    if moc is not None and (mo is None or mo <= moc + dt.timedelta(seconds=30)):
        if {str(r[0]) for r in loi if r[1] == loi[0][1]} <= VIEC_MAY:
            return True
    return luot is not None and (int(luot[3] or 0) == 1 or str(luot[2]) == "khong_co_viec")


def _nhac_ten(bao_cao: str, ten_phong: str) -> bool:
    """Con gọi đúng tên phòng. "Nộp để ＠[Phòng] chấm" thì không tính: phiếu tới lượt chấm đã có lời đánh thức riêng."""
    ten = re.escape(ten_phong)
    bo = re.sub(rf"(?:chờ|để|cho|đợi)\s+[＠@]\[{ten}\]\s*(?:\*\*)?\s*chấm", "", bao_cao)
    return re.search(rf"[＠@]\[{ten}\]", bo) is not None


def _tach(prompt: str) -> list[re.Match[str]] | None:
    """Các lời "phiên … vừa xong một lượt" khi cả lời gửi là do app tự soạn; còn chữ khác thì None."""
    khoi = [m.group(1) for m in _KHOI_RE.finditer(prompt)]
    if _SU_KIEN_RE.sub("", _KHOI_RE.sub("", prompt)).strip():
        return None
    con = []
    for k in khoi:
        if '" you started (local_' not in k.split("\n", 2)[1 if k.startswith("\n") else 0]:
            continue
        m = _CON_RE.match(k)
        if m is None or not m.group("con").lstrip().startswith("finished a turn"):
            return None  # dừng, hỏng, bị đóng: để phòng xem
        con.append(m)
    return con or None


def _chan(data: Mapping[str, Any], root: Path, now: dt.datetime) -> str | None:
    from .desktop_bridge import parse_session_register, read_truc_ban_state

    prompt = nfc(str(data.get("prompt") or ""))
    if _DAU not in prompt or (con := _tach(prompt)) is None:
        return None
    phien = str(data.get("session_id") or "").strip()
    so = parse_session_register(root).get("rows", [])
    phong = next((r for r in so if phien and r["ma_phien"] == phien), None)
    if phong is None or phong["vai"] == "ceo" or str(read_truc_ban_state(root).get("session_id") or "") == phien:
        return None
    db = root / ".memory" / "office_brain.db"
    if not db.is_file():
        return None
    theo_dia_chi = {r["local_id"]: r for r in so if r["local_id"]}
    ten: list[str] = []
    conn = sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True, timeout=3.0)
    try:
        for m in con:
            dong = theo_dia_chi.get(m.group("dia_chi"))
            if dong is None:
                return None
            tim = _PHIEN_RE.search(m.group("con"))
            bc = _BAO_CAO_RE.search(m.group("con"))
            bao_cao = bc.group(1) if bc else ""
            if bao_cao and _nhac_ten(bao_cao, phong["ten"]):
                return None
            if not _con_chay_viec_may(conn, tim.group(1) if tim else dong["ma_phien"]):
                if not bao_cao or _CAN_TOI_RE.search(bao_cao):
                    return None
            ten.append(dong["ten"])
    finally:
        conn.close()
    if _chu_vua_go(data.get("transcript_path"), now):
        return None
    return nfc(f"{', '.join(dict.fromkeys(ten))} vừa xong một lượt, không nhờ phòng việc gì. Tới lượt phòng thì văn phòng gọi.")


def chan(data: Mapping[str, Any], root: Path | str, *, now: dt.datetime | None = None) -> str | None:
    """Câu cho người xem khi lời này là lượt thừa, None thì để lượt chạy. Không ném lỗi: hỏng thì để lượt chạy."""
    try:
        return _chan(data, Path(root), now or dt.datetime.now(dt.timezone.utc))
    except Exception:  # noqa: BLE001 - thà thừa một lượt còn hơn mất lời của đội
        return None


def tra_loi_chan(cau: str) -> dict[str, Any]:
    return {
        "decision": "block",
        "reason": cau,
        "hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "suppressOriginalPrompt": True},
    }


def dem(root: Path | str, now: dt.datetime) -> None:
    """Đếm lượt đã bớt theo ngày, giữ `GIU_NGAY` ngày. Lỗi thì thôi: đây chỉ là số để đo."""
    path = Path(root) / TEP_DEM
    try:
        try:
            so = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            so = {}
        so = so if isinstance(so, dict) else {}
        ngay = now.date().isoformat()
        so[ngay] = int(so.get(ngay) or 0) + 1
        path.write_text(json.dumps(dict(sorted(so.items())[-GIU_NGAY:]), ensure_ascii=False), encoding="utf-8", newline="\n")
    except (OSError, TypeError, ValueError):
        pass
