"""Sổ phiên tự theo đoạn chat vai mở lại với mã phiên Claude mới (`ai_office.doi_ma_phien`).

Sự cố 10/12 trên all1: chủ thoát Claude Desktop, mở lại; đoạn chat CEO (cùng địa chỉ `local_…`) chạy với mã phiên Claude
mới, còn dòng CEO trong `ops/so-phien.md` vẫn mã cũ. Công cụ phiếu từ chối CEO, lời đánh thức của `ceo` không ai nhận,
waiter của phiên mới ghi `phien`/`ranh` thay vì chờ việc. Hook gọi `cap_nhat_khi_mo_lai` ở `SessionStart`
(`startup|resume`) và ở `Stop` (lúc đó transcript chắc chắn đã có dòng đầu) khi mã phiên chưa có trong sổ.

Nhận ra đoạn chat cũ (đọc tối đa `DOC_TOI_DA_DONG` dòng đầu của `transcript_path`, không đọc tệp nào khác):

* Dòng `derived-from` có phiên trước nối tiếp (`via` khác `launch`, ví dụ `compact`, `fork`): dòng sổ có đúng mã đó.
* Không có `derived-from`: `agentSetting` phải đúng slug vai của dòng VÀ tên đoạn chat (`customTitle`/`agentName` cuối
  cùng) phải đúng ô "Đoạn chat". Chỉ `agentSetting` thì không đủ: mọi đoạn chat của công ty chạy dưới agent `ceo`
  (`.claude/settings.json` đặt `"agent": "ceo"`), nên transcript nào cũng ghi `agentSetting: "ceo"`.
* `derived-from` chỉ có `launch` (đoạn chat vừa được một đoạn chat khác mở ra): không phải đoạn chat cũ mở lại, bỏ qua.

Chỉ đổi khi: đúng một dòng `ĐANG DÙNG` khớp, vai đó chỉ có đúng một dòng `ĐANG DÙNG`, và mã cũ không còn sống (nhịp
tim `da_dong`, không có nhịp, hoặc nhịp cũ hơn `SONG_NEU_NHIP_TRONG_S` mà không còn chờ hay đang làm theo
`hang_viec._trang_thai_song`). Mã cũ còn sống thì giữ nguyên và ghi cảnh báo: hai đoạn chat cùng vai không bao giờ
giành một dòng. App cho biết địa chỉ của phiên mới mà khác địa chỉ trong sổ thì đó là đoạn chat khác trùng tên (đoạn CEO mở
thêm, `ceo_phu`), không đổi. Ghi tệp tạm rồi `os.replace`, chỉ đổi đúng ô "Mã phiên" của dòng đó; ghi nhật ký `doi_ma_phien` vào
`ops/phien-tu-dong.jsonl`. Dòng CEO: phiên trực (`.claude/state/truc_ban.json`) đang trỏ mã cũ thì trỏ sang mã mới, để
waiter của phiên mới chờ đúng hàng Trực ban (hàng của `ceo`).

Mọi lỗi trả `{"doi": False, ...}`, không ném: hook không bao giờ hỏng vì bước này.
"""
from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
from pathlib import Path
from typing import Any

from .desktop_bridge import (
    CHAT_CLOSED_STATE,
    SESSION_REGISTER_REL,
    TRUC_BAN_ROLE,
    _clean_cell,
    _connect,
    ensure_desktop_bridge_schema,
    parse_session_register,
    read_truc_ban_state,
    write_truc_ban_state,
)
from .text_vn import nfc
from .thay_tep import thay_tep

DOC_TOI_DA_DONG = 60
DOC_TOI_DA_BYTE = 512 * 1024
SONG_NEU_NHIP_TRONG_S = 600
NHAT_KY_REL = Path("ops") / "phien-tu-dong.jsonl"
_MUC_SO = nfc("## Đoạn chat đang dùng")
_DANG_DUNG = nfc("ĐANG DÙNG")
_LUU_TRU = nfc("LƯU TRỮ")
_O_MA_PHIEN = 4  # thứ tự ô "Mã phiên" trong bảng (Đoạn chat, Nằm dưới, Vai, Địa chỉ nhắn, Mã phiên, ...)


def _slug(v: Any) -> str:
    return nfc(str(v or "")).strip().strip("`").strip().lower()


def _ten(v: Any) -> str:
    return " ".join(nfc(str(v or "")).split()).casefold()


def _dang_dung(row: dict[str, Any]) -> bool:
    tt = nfc(str(row.get("trang_thai_so") or "")).upper()
    return _DANG_DUNG in tt and _LUU_TRU not in tt


def doc_dau_transcript(transcript_path: str | os.PathLike[str] | None) -> dict[str, Any] | None:
    """Dấu hiệu ở đầu transcript: `{"agent": set, "ten": str, "truoc": set, "co_derived": bool}`; None khi không đọc được."""
    if not transcript_path:
        return None
    p = Path(transcript_path)
    if p.suffix.lower() != ".jsonl":
        return None
    try:
        if not p.is_file():  # tệp thường thôi (không thư mục, không tên thiết bị như CON của Windows)
            return None
        with p.open("rb") as f:
            raw = f.read(DOC_TOI_DA_BYTE)
    except OSError:
        return None
    agent: set[str] = set()
    truoc: set[str] = set()
    ten = ""
    co_derived = False
    for dong in raw.split(b"\n")[:DOC_TOI_DA_DONG]:
        try:
            d = json.loads(dong.decode("utf-8"))
        except (UnicodeDecodeError, ValueError):
            continue
        if not isinstance(d, dict):
            continue
        loai = d.get("type")
        if loai == "agent-setting" and isinstance(d.get("agentSetting"), str):
            agent.add(_slug(d["agentSetting"]))
        elif loai == "custom-title" and isinstance(d.get("customTitle"), str):
            ten = nfc(d["customTitle"]).strip()
        elif loai == "agent-name" and isinstance(d.get("agentName"), str):
            ten = nfc(d["agentName"]).strip()
        elif loai == "derived-from" and isinstance(d.get("sessions"), list):
            co_derived = True
            for s in d["sessions"]:
                if isinstance(s, dict) and s.get("via") != "launch" and isinstance(s.get("id"), str) and s["id"].strip():
                    truoc.add(s["id"].strip())
    agent.discard("")
    if not (agent or ten or co_derived):
        return None
    return {"agent": agent, "ten": ten, "truoc": truoc, "co_derived": co_derived}


def _con_song(root: Path, sid: str, now: dt.datetime) -> bool:
    """Mã phiên còn sống theo nhịp tim. Không đọc được sổ nhịp tim thì coi là còn sống (không đổi gì)."""
    from .hang_viec import _nhip_tim, _trang_thai_song

    db = root / ".memory" / "office_brain.db"
    if not db.is_file():
        return False
    try:
        conn = _connect(db)
        try:
            ensure_desktop_bridge_schema(conn)
            nhip = _nhip_tim(conn)
        finally:
            conn.close()
    except sqlite3.Error:
        return True
    beat = nhip.get(sid)
    if beat is None:
        return False
    if _trang_thai_song(nhip, sid, now):
        return True
    state, seen = beat
    if state == CHAT_CLOSED_STATE or seen is None:
        return False
    return (now - seen).total_seconds() <= SONG_NEU_NHIP_TRONG_S


def _ghi_nhat_ky(root: Path, ban_ghi: dict[str, Any]) -> None:
    try:
        p = root / NHAT_KY_REL
        p.parent.mkdir(parents=True, exist_ok=True)
        ban_ghi = {"ts": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(), **ban_ghi}
        with p.open("a", encoding="utf-8", newline="\n") as f:
            f.write(nfc(json.dumps(ban_ghi, ensure_ascii=False)) + "\n")
    except OSError:
        pass


def _vi_tri_o(line: str, k: int) -> tuple[int, int] | None:
    """(đầu, cuối) của ô thứ k trong một dòng bảng `| a | b | … |`."""
    ong = [i for i, ch in enumerate(line) if ch == "|"]
    if not ong or line[: ong[0]].strip():
        return None
    if len(ong) < k + 2:
        return None
    return ong[k] + 1, ong[k + 1]


def _doi_o_ma_phien(path: Path, vai: str, cu: str, moi: str) -> bool:
    """Thay mã `cu` bằng `moi` ở ô "Mã phiên" của đúng một dòng (vai, mã cũ) trong bảng "Đoạn chat đang dùng"."""
    try:
        raw = path.read_bytes()
    except OSError:
        return False
    bom = raw.startswith(b"\xef\xbb\xbf")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:
        return False
    lines = text.splitlines(keepends=True)
    trong_muc = False
    khop: list[tuple[int, tuple[int, int]]] = []
    for i, line in enumerate(lines):
        s = nfc(line).strip()
        if s.startswith("## "):
            trong_muc = s.startswith(_MUC_SO)
            continue
        if not trong_muc or not s.startswith("|"):
            continue
        cells = [c.strip() for c in s.strip("|").split("|")]
        if len(cells) < 8:
            continue
        if _slug(cells[2]) != vai or _clean_cell(cells[_O_MA_PHIEN]) != cu:
            continue
        o = _vi_tri_o(line, _O_MA_PHIEN)
        if o is None:
            return False
        khop.append((i, o))
    if len(khop) != 1:
        return False
    i, (dau, cuoi) = khop[0]
    line = lines[i]
    o_cu = line[dau:cuoi]
    if o_cu.count(cu) != 1:
        return False
    lines[i] = line[:dau] + o_cu.replace(cu, moi) + line[cuoi:]
    du_lieu = "".join(lines).encode("utf-8")
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes((b"\xef\xbb\xbf" if bom else b"") + du_lieu)
        thay_tep(tmp, path)
    except OSError:
        try:
            tmp.unlink()
        except OSError:
            pass
        return False
    return True


def _kq(doi: bool, ly_do: str, **them: Any) -> dict[str, Any]:
    return {"doi": doi, "ly_do": ly_do, **them}


def cap_nhat_khi_mo_lai(
    project_root: Path | str,
    session_id: str,
    transcript_path: str | os.PathLike[str] | None,
    *,
    now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Đổi mã phiên cũ của đúng dòng sổ phiên sang `session_id` khi đây là đoạn chat vai cũ mở lại (xem đầu module)."""
    try:
        return _cap_nhat(Path(project_root), str(session_id or "").strip(), transcript_path, now=now)
    except Exception as exc:  # noqa: BLE001 - hook không bao giờ hỏng vì bước này
        return _kq(False, f"lỗi {type(exc).__name__}")


def _cap_nhat(
    root: Path, sid: str, transcript_path: str | os.PathLike[str] | None, *, now: dt.datetime | None
) -> dict[str, Any]:
    if not sid:
        return _kq(False, "thiếu mã phiên")
    so = parse_session_register(root)
    rows = so["rows"]
    if not rows:
        return _kq(False, "sổ phiên trống")
    if any(sid in (r.get("ma_phien"), r.get("local_id")) for r in rows):
        return _kq(False, "mã phiên đã có trong sổ")
    if str(read_truc_ban_state(root).get("session_id") or "") == sid:
        return _kq(False, "phiên đang trực")
    dau = doc_dau_transcript(transcript_path)
    if dau is None:
        return _kq(False, "transcript không có dấu hiệu vai")
    dang_dung = [r for r in rows if _dang_dung(r) and _slug(r.get("vai")) and r.get("ma_phien")]
    if dau["truoc"]:
        ung = [r for r in dang_dung if r["ma_phien"] in dau["truoc"]]
        cach = "derived-from"
    elif dau["co_derived"]:
        return _kq(False, "đoạn chat mới được mở từ đoạn chat khác")
    else:
        ung = [
            r for r in dang_dung if _slug(r["vai"]) in dau["agent"] and dau["ten"] and _ten(r["ten"]) == _ten(dau["ten"])
        ]
        cach = "agent-setting"
    if not ung:
        return _kq(False, "không khớp dòng nào")
    row = ung[0]
    vai, cu = _slug(row["vai"]), str(row["ma_phien"])
    if row.get("local_id"):
        from .desktop_watchdog import desktop_local_id_for

        dia_chi = desktop_local_id_for(sid)
        if dia_chi and dia_chi != row["local_id"]:
            return _kq(False, "đoạn chat khác, trùng tên", vai=vai)  # nhận dòng thì địa chỉ nhắn vẫn trỏ đoạn cũ
    canh_bao = {"event": "doi_ma_phien_bo_qua", "session_id": sid, "vai": vai, "tu": cu}
    if len(ung) > 1 or sum(1 for r in dang_dung if _slug(r["vai"]) == vai) != 1:
        _ghi_nhat_ky(root, {**canh_bao, "ly_do": "nhiều dòng ĐANG DÙNG cùng vai"})
        return _kq(False, "nhiều dòng ĐANG DÙNG cùng vai", vai=vai)
    hien_tai = now if now is not None else dt.datetime.now(dt.timezone.utc)
    if hien_tai.tzinfo is None:
        hien_tai = hien_tai.replace(tzinfo=dt.timezone.utc)
    if _con_song(root, cu, hien_tai):
        _ghi_nhat_ky(root, {**canh_bao, "ly_do": "mã cũ còn sống"})
        return _kq(False, "mã cũ còn sống", vai=vai)
    if not _doi_o_ma_phien(root / SESSION_REGISTER_REL, vai, cu, sid):
        _ghi_nhat_ky(root, {**canh_bao, "ly_do": "không ghi được sổ phiên"})
        return _kq(False, "không ghi được sổ phiên", vai=vai)
    if vai == TRUC_BAN_ROLE:
        st = read_truc_ban_state(root)
        if st and str(st.get("session_id") or "") == cu:
            write_truc_ban_state(root, {**st, "session_id": sid})
    _ghi_nhat_ky(
        root,
        {
            "event": "doi_ma_phien",
            "session_id": sid,
            "vai": vai,
            "tu": cu,
            "sang": sid,
            "local_id": str(row.get("local_id") or ""),
            "cach": cach,
        },
    )
    return _kq(True, "đã đổi mã phiên", vai=vai, tu=cu, sang=sid)
