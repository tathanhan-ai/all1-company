"""Luồng việc của đội trên Claude Desktop (`ai_office.work_flow`).

Sơ đồ tổ chức trên web vẽ việc chạy giữa các vai. Bảng việc chỉ biết phiếu, còn việc thật của đội trên Claude
Desktop đi qua những bước bảng việc không thấy:

* chủ giao việc cho CEO trên web, CEO trả lời chủ (cầu nối Trực ban),
* đoạn chat này nhắn đoạn chat kia (SendMessage / send_message),
* một đoạn chat mở đoạn chat mới, sinh tác vụ (Agent / Task) cho một vai, tác vụ đó làm xong.

Hook và cầu nối ghi từng bước vào bảng `desktop_flow`: chỉ ai, tới ai, mã phiếu và 160 ký tự đầu. Web đọc theo
con trỏ `id`. Vai của một phiên được tra **lúc đọc** bằng sổ phiên (mã phiên hoặc địa chỉ `local_`), nên bước
ghi trước khi đoạn chat kịp điền sổ vẫn hiện đúng chỗ khi sổ đã có dòng.

Trạng thái "đang làm / rảnh" của từng vai lấy từ nhịp tim (`desktop_heartbeat`) mà hook Trực ban đã ghi.
"""

from __future__ import annotations

import datetime as dt
import re
import sqlite3
from pathlib import Path
from typing import Any

from .text_vn import nfc

OWNER = "chu"
OWNER_NAME = "Chủ doanh nghiệp"
CEO = "ceo"
FLOW_KINDS = frozenset({"chu_giao", "bao_chu", "nhan_tin", "mo_phien", "giao_tac_vu", "xong_tac_vu"})
PREVIEW_CHARS = 160
KEEP_ROWS = 5000
FEED_DEFAULT = 40
FEED_MAX = 200
BUSY_STATES = frozenset({"dang_lam"})


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def preview(text: Any) -> str:
    clean = " ".join(nfc(str(text or "")).split())
    return clean if len(clean) <= PREVIEW_CHARS else clean[: PREVIEW_CHARS - 1].rstrip() + "…"


def ensure_flow_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS desktop_flow (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            loai TEXT NOT NULL,
            tu_phien TEXT NOT NULL DEFAULT '',
            tu_vai TEXT NOT NULL DEFAULT '',
            den_phien TEXT NOT NULL DEFAULT '',
            den_vai TEXT NOT NULL DEFAULT '',
            ma_phieu TEXT NOT NULL DEFAULT '',
            noi_dung TEXT NOT NULL DEFAULT '',
            luc TEXT NOT NULL
        )
        """
    )


def insert_flow_event(
    conn: sqlite3.Connection,
    *,
    loai: str,
    tu_phien: str = "",
    tu_vai: str = "",
    den_phien: str = "",
    den_vai: str = "",
    ma_phieu: str = "",
    noi_dung: str = "",
) -> int:
    if loai not in FLOW_KINDS:
        raise ValueError(f"Loại bước không hợp lệ: {loai}")
    ensure_flow_schema(conn)
    cur = conn.execute(
        """
        INSERT INTO desktop_flow (loai, tu_phien, tu_vai, den_phien, den_vai, ma_phieu, noi_dung, luc)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            loai,
            str(tu_phien or "")[:120],
            str(tu_vai or "")[:60],
            str(den_phien or "")[:120],
            str(den_vai or "")[:60],
            str(ma_phieu or "")[:40],
            preview(noi_dung),
            _now(),
        ),
    )
    new_id = int(cur.lastrowid or 0)
    if new_id and new_id % 100 == 0:
        conn.execute("DELETE FROM desktop_flow WHERE id <= ?", (new_id - KEEP_ROWS,))
    conn.commit()
    return new_id


def record_flow_event(db_path: Path | str, **fields: Any) -> None:
    """For hooks: best effort. Never raises, and writes nothing when the company has no database yet."""
    if not Path(db_path).is_file():
        return
    try:
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        try:
            conn.execute("PRAGMA busy_timeout=5000")
            insert_flow_event(conn, **fields)
        finally:
            conn.close()
    except (sqlite3.Error, ValueError, OSError):
        pass


def db_path_for(project_root: Path) -> Path:
    return Path(project_root) / ".memory" / "office_brain.db"


# --- Vai của từng đoạn chat ---------------------------------------------------------------------------


def _chat_key(name: str) -> str:
    return " ".join(nfc(str(name)).casefold().split())


def chat_roles(project_root: Path) -> dict[str, str]:
    """Tên đoạn chat → vai, theo `ops/bots.md`: đoạn chat phòng là trưởng phòng, đoạn chat vai là vai đó."""
    from .bots_tables import _slugs_in, _Table

    out = {_chat_key("CEO"): CEO}
    try:
        text = nfc((Path(project_root) / "ops" / "bots.md").read_text(encoding="utf-8-sig")).replace("\r\n", "\n")
    except OSError:
        return out
    lines = text.split("\n")
    depts = _Table(lines, "Phòng ban")
    c_chat, c_head = depts.col("Đoạn chat của phòng"), depts.col("Trưởng phòng")
    if depts.ok and c_chat >= 0 and c_head >= 0:
        for idx in depts.rows:
            cells = depts.cells(idx)
            heads = _slugs_in(cells[c_head])
            chat = cells[c_chat].strip().strip("`")
            if heads and chat:
                out.setdefault(_chat_key(chat), heads[0])
    for heading in ("Vai lõi", "Vai module"):
        roles = _Table(lines, heading)
        c_name, c_slug = roles.col("Đoạn chat"), roles.col("Tên agent")
        if not roles.ok or c_name < 0 or c_slug < 0:
            continue
        for idx in roles.rows:
            cells = roles.cells(idx)
            slugs = _slugs_in(cells[c_slug])
            chat = cells[c_name].strip().strip("`")
            if slugs and chat:
                out.setdefault(_chat_key(chat), slugs[0])
    return out


def company_roles(project_root: Path) -> set[str]:
    """Every role slug the company's `ops/bots.md` knows (on or off)."""
    return set(chat_roles(project_root).values())


def _register_maps(project_root: Path) -> tuple[dict[str, dict[str, str]], dict[str, dict[str, str]]]:
    """Mã phiên → vai và địa chỉ local_ → vai, từ sổ phiên. Dòng đang dùng thắng dòng đã lưu trữ."""
    from .desktop_bridge import parse_session_register

    rows = parse_session_register(project_root)["rows"]
    rows = sorted(rows, key=lambda r: "LƯU TRỮ" in r["trang_thai_so"].upper())
    by_session: dict[str, dict[str, str]] = {}
    by_local: dict[str, dict[str, str]] = {}
    for row in rows:
        info = {"vai": row["vai"], "ten": row["ten"], "local_id": row["local_id"]}
        if row["ma_phien"]:
            by_session.setdefault(row["ma_phien"], info)
        if row["local_id"]:
            by_local.setdefault(row["local_id"], info)
    return by_session, by_local


def chat_of_session(project_root: Path, session_id: str) -> dict[str, str]:
    """Vai và tên đoạn chat của phiên Claude Code đang chạy hook (theo sổ phiên); rỗng khi chưa có dòng."""
    sid = str(session_id or "").strip()
    empty = {"vai": "", "ten": "", "local_id": ""}
    if not sid:
        return empty
    by_session, by_local = _register_maps(project_root)
    return dict(by_session.get(sid) or by_local.get(sid) or empty)


def role_of_session(project_root: Path, session_id: str) -> str:
    """Vai của phiên Claude Code đang chạy hook (theo cột "Mã phiên" của sổ phiên), rỗng khi chưa có dòng."""
    return chat_of_session(project_root, session_id)["vai"]


_TICKET_RE = re.compile(r"(?<![0-9a-zA-Z])\d{6}-\d{2}[a-z]?(?![0-9a-zA-Z])")


def ticket_in(*values: Any) -> str:
    for value in values:
        found = _TICKET_RE.search(str(value or ""))
        if found:
            return found.group(0)
    return ""


# --- Đọc cho web ----------------------------------------------------------------------------------------


def _endpoint(vai: str, phien: str, by_session: dict[str, Any], by_local: dict[str, Any]) -> dict[str, str]:
    info = (by_session.get(phien) or by_local.get(phien)) if phien else None
    slug = vai or (info["vai"] if info else "")
    if slug == OWNER:
        return {"vai": OWNER, "ten": OWNER_NAME}
    name = info["ten"] if info and info["vai"] == slug else ""
    return {"vai": slug, "ten": name}


def live_states(conn: sqlite3.Connection, project_root: Path, *, now: dt.datetime | None = None) -> dict[str, Any]:
    """Vai → trạng thái sống của đoạn chat của vai đó (đang làm, rảnh, chờ lệnh, chưa rõ)."""
    from .desktop_bridge import (
        _heartbeats,
        _live_state,
        ensure_desktop_bridge_schema,
        parse_session_register,
        read_truc_ban_state,
    )

    ensure_desktop_bridge_schema(conn)
    current = now or dt.datetime.now(dt.timezone.utc)
    beats = _heartbeats(conn)
    duty = str(read_truc_ban_state(project_root).get("session_id") or "")
    out: dict[str, Any] = {}
    for row in parse_session_register(project_root)["rows"]:
        if not row["vai"] or "LƯU TRỮ" in row["trang_thai_so"].upper():
            continue
        beat = (beats.get(row["ma_phien"]) if row["ma_phien"] else None) or (
            beats.get(row["local_id"]) if row["local_id"] else None
        )
        if beat is None and row["vai"] == CEO and duty:
            beat = beats.get(duty)
        state = {**_live_state(beat, current), "ten": row["ten"], "local_id": row["local_id"]}
        have = out.get(row["vai"])
        if have is None or (state["trang_thai"] in BUSY_STATES and have["trang_thai"] not in BUSY_STATES):
            out[row["vai"]] = state
    return out


def flow_feed(
    conn: sqlite3.Connection,
    project_root: Path,
    *,
    sau: int = 0,
    limit: int = FEED_DEFAULT,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Các bước mới hơn con trỏ `sau` (cũ trước mới sau); `sau=0` là các bước gần nhất. Kèm trạng thái sống."""
    ensure_flow_schema(conn)
    limit = max(1, min(int(limit or FEED_DEFAULT), FEED_MAX))
    cols = "id, loai, tu_phien, tu_vai, den_phien, den_vai, ma_phieu, noi_dung, luc"
    if sau > 0:
        rows = conn.execute(
            f"SELECT {cols} FROM desktop_flow WHERE id > ? ORDER BY id ASC LIMIT ?", (int(sau), limit)
        ).fetchall()
    else:
        rows = conn.execute(f"SELECT {cols} FROM desktop_flow ORDER BY id DESC LIMIT ?", (limit,)).fetchall()[::-1]
    newest = conn.execute("SELECT COALESCE(MAX(id), 0) FROM desktop_flow").fetchone()[0]
    by_session, by_local = _register_maps(project_root)
    events = []
    for r in rows:
        r = tuple(r)
        events.append(
            {
                "id": int(r[0]),
                "loai": str(r[1]),
                "tu": _endpoint(str(r[3]), str(r[2]), by_session, by_local),
                "den": _endpoint(str(r[5]), str(r[4]), by_session, by_local),
                "ma_phieu": str(r[6]),
                "noi_dung": str(r[7]),
                "luc": str(r[8]),
            }
        )
    cursor = events[-1]["id"] if events else (int(sau) if 0 < sau <= newest else int(newest))
    return {
        "su_kien": events,
        "con_tro": cursor,
        "moi_nhat": int(newest),
        "trang_thai": live_states(conn, project_root, now=now),
    }
