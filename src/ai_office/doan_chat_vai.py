"""Đoạn chat Claude Desktop của một nhân sự, đọc cho trang nhân sự trên web (16/12/2026).

Trước đây thẻ Trò chuyện của mọi vai trừ CEO chỉ hiện tin gõ từ web theo hai làn, nên luôn trống dù vai đã làm hàng
trăm lượt. Bản ghi phiên (`~/.claude/projects/*/<mã phiên>.jsonl`) là nguồn thật: lấy mã phiên của vai từ sổ phiên,
giữ lại lời chủ, lời đồng nghiệp, lời đánh thức và câu trả lời cuối mỗi lượt; bỏ phần máy ghi và các bước công cụ.

Bản ghi dài tới gần 100 MB nên không đọc cả tệp: con trỏ trang là vị trí byte, đọc lùi từ cuối từng cửa sổ.
"""
from __future__ import annotations

import json
import re
import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .security import redact_secrets
from .text_vn import nfc

if TYPE_CHECKING:
    from .operations import OfficeOperationsEngine

TRANG_MAC_DINH = 30
TRANG_TOI_DA = 100
CUA_SO_DAU = 1 << 20
CUA_SO_TOI_DA = 32 << 20
DAI_TOI_DA = 8000

LOI_CHU_MO = "[LỜI CHỦ TỪ WEB]"
LOI_CHU_DONG = "[HẾT LỜI CHỦ]"

_LOI_CHU_RE = re.compile(re.escape(LOI_CHU_MO) + r"\s*(.*?)\s*" + re.escape(LOI_CHU_DONG), re.S)
_LENH_WEB_RE = re.compile(r"\[LỆNH TỪ WEB #(\d+)[^\]]*\]\s*(.*?)\s*\[HẾT LỆNH #\1\]", re.S)
_DANH_THUC_RE = re.compile(r"\[ĐÁNH THỨC #(\d+)(?: · ([^\]]*))?\]\s*(.*?)\s*(?:\[HẾT ĐÁNH THỨC #\1\]|$)", re.S)
_NHAC_MAY_RE = re.compile(r"<system-reminder>.*?(?:</system-reminder>|$)", re.S)
_LENH_GO_RE = re.compile(r"<command-name>(/[^<]{1,80})</command-name>(?:.*?<command-args>(.*?)</command-args>)?", re.S)
_THE_MAY_RE = re.compile(r"</?(?:pasted_content|command-message|command-args)[^>]*>")
_MA_DANG_NHAP_RE = re.compile(r"([?&]token=)[^\s&\"')\]]+", re.I)


def _sach(chu: str) -> str:
    ra = _MA_DANG_NHAP_RE.sub(r"\1***", redact_secrets(nfc(chu))).strip()
    return ra if len(ra) <= DAI_TOI_DA else ra[:DAI_TOI_DA].rstrip() + "…"


def _chu_cua(noi_dung: Any) -> str | None:
    """Phần chữ của một tin; None khi tin chỉ là kết quả công cụ."""
    if isinstance(noi_dung, str):
        return noi_dung
    if not isinstance(noi_dung, list):
        return None
    ra: list[str] = []
    for b in noi_dung:
        if not isinstance(b, dict):
            continue
        if b.get("type") == "tool_result":
            return None
        if b.get("type") == "text":
            ra.append(str(b.get("text") or ""))
        elif b.get("type") == "image":
            ra.append("[ảnh]")
    return "\n".join(ra)


def _loi_chu_trong(chu: str) -> list[str]:
    return [m.group(1) for m in _LOI_CHU_RE.finditer(chu)] + [m.group(2) for m in _LENH_WEB_RE.finditer(chu)]


def _tin_tu_dong(d: dict[str, Any]) -> list[tuple[str, str, str]]:
    """`(loại, người nói, chữ)` của một dòng bản ghi. Loại: chu, dong_nghiep, danh_thuc, vai, loi."""
    msg = d.get("message") if isinstance(d.get("message"), dict) else {}
    if d.get("type") == "assistant":
        chu = _chu_cua([b for b in msg.get("content") or [] if isinstance(b, dict) and b.get("type") == "text"])
        if not (chu or "").strip():
            return []
        if d.get("isApiErrorMessage"):
            return [("loi", "", str(chu))]
        # Câu nói giữa các bước công cụ không phải câu trả lời: chỉ giữ câu kết lượt.
        return [("vai", "", str(chu))] if msg.get("stop_reason") == "end_turn" else []

    chu = _chu_cua(msg.get("content"))
    if chu is None or d.get("isCompactSummary"):
        return []
    nguon = d.get("origin") if isinstance(d.get("origin"), dict) else {}
    loai = str(nguon.get("kind") or "")
    if loai == "peer":
        than = str(nguon.get("body") or "")
        loi_chu = _loi_chu_trong(than)
        if loi_chu:
            return [("chu", "", c) for c in loi_chu]
        return [("dong_nghiep", str(nguon.get("name") or ""), than)] if than.strip() else []
    if loai == "human":
        go = _LENH_GO_RE.search(chu)
        if go:
            return [("chu", "", " ".join(f"{go.group(1)} {go.group(2) or ''}".split()))]
        con = _THE_MAY_RE.sub("", _NHAC_MAY_RE.sub("", chu)).strip()
        return [("chu", "", con)] if con else []
    if loai == "task-notification":
        m = _DANH_THUC_RE.search(chu)
        if m is None:
            return []
        loi_chu = _loi_chu_trong(m.group(3))
        if loi_chu:
            return [("chu", "", c) for c in loi_chu]
        if "crm_pending_replies" in chu:
            return []  # nhịp kiểm tin khách mỗi 1 đến 5 phút: chỉ câu trả lời của vai đáng xem
        dong = [x.strip().removeprefix("- ") for x in m.group(3).splitlines() if x.strip()]
        return [("danh_thuc", str(m.group(2) or ""), "\n".join(dong))]
    return []


def _doc_doan(f: Any, dau: int, cuoi: int) -> tuple[list[dict[str, Any]], int, int]:
    """Tin trong đoạn byte [dau, cuoi): `(tin, đầu dòng trọn đầu tiên, sau dòng trọn cuối cùng)`."""
    f.seek(dau)
    khoi = f.read(cuoi - dau)
    tu = 0
    if dau > 0:
        f.seek(dau - 1)
        if f.read(1) != b"\n":
            tu = khoi.find(b"\n") + 1
            if tu == 0:
                return [], cuoi, dau
    den = khoi.rfind(b"\n") + 1
    tin: list[dict[str, Any]] = []
    vi_tri = tu
    for dong in khoi[tu:den].splitlines(keepends=True) if den > tu else []:
        o, vi_tri = dau + vi_tri, vi_tri + len(dong)
        if b'"user"' not in dong and b'"assistant"' not in dong:
            continue
        try:
            d = json.loads(dong)
        except ValueError:
            continue
        if not isinstance(d, dict) or d.get("type") not in ("user", "assistant") or d.get("isSidechain"):
            continue
        for i, (loai, tu_ai, chu) in enumerate(_tin_tu_dong(d)):
            tin.append(
                {"id": f"{o}.{i}", "o": o, "loai": loai, "tu": nfc(tu_ai), "noi_dung": _sach(chu), "luc": str(d.get("timestamp") or "")}
            )
    return tin, dau + tu, dau + max(den, tu)


def doc_trang(duong: Path, *, truoc: int | None = None, sau: int | None = None, gioi_han: int = TRANG_MAC_DINH) -> dict[str, Any]:
    """Một trang tin, cũ trước mới sau. `truoc`: cũ hơn vị trí đó. `sau`: mới hơn. Không có: trang mới nhất."""
    n = max(1, min(int(gioi_han), TRANG_TOI_DA))
    with open(duong, "rb") as f:
        co = f.seek(0, 2)
        if sau is not None and 0 <= sau <= co and co - sau <= CUA_SO_TOI_DA:
            tin, _, het = _doc_doan(f, sau, co)
            return {"tin": tin, "con_cu": None, "truoc": None, "sau": max(het, sau), "lam_lai": False}
        cuoi = co if truoc is None else max(0, min(int(truoc), co))
        cua_so, het_dong = CUA_SO_DAU, cuoi
        while True:
            dau = max(0, cuoi - cua_so)
            tin, dau_tron, het = _doc_doan(f, dau, cuoi)
            het_dong = het
            if len(tin) >= n or dau == 0 or cua_so >= CUA_SO_TOI_DA:
                break
            cua_so *= 2
    # Cửa sổ lớn nhất nằm gọn trong một dòng: vẫn phải lùi để lần bấm sau đi tiếp được.
    moc = dau if dau_tron >= cuoi else dau_tron
    if len(tin) > n:
        o = tin[-n]["o"]
        tin = [t for t in tin if t["o"] >= o]
        moc = o
    return {
        "tin": tin,
        "con_cu": moc > 0,
        "truoc": moc,
        "sau": het_dong if truoc is None else None,
        "lam_lai": sau is not None,
    }


def _dong_so_phien(project_root: Path, vai: str) -> dict[str, Any] | None:
    from .desktop_bridge import parse_session_register

    for r in parse_session_register(project_root)["rows"]:
        if r["vai"].strip().lower() == vai and r["ma_phien"] and "LƯU TRỮ" not in r["trang_thai_so"].upper():
            return r
    return None


def _loi_chua_nhan(conn: sqlite3.Connection, vai: str) -> list[dict[str, Any]]:
    """Lời chủ nhắn từ web mà đoạn chat của vai chưa nhận."""
    try:
        rows = conn.execute(
            "SELECT id, noi_dung, tao_luc FROM danh_thuc WHERE vai = ? AND ly_do = 'binh_luan_chu' AND ma_phieu IS NULL "
            "AND trang_thai IN ('moi', 'cho', 'qua_truc_ban', 'chua_ai_nhan') ORDER BY id DESC LIMIT 10",
            (vai,),
        ).fetchall()
    except sqlite3.OperationalError:
        return []
    ra = []
    for r in reversed(rows):
        for c in _loi_chu_trong(str(r[1] or "")):
            ra.append({"id": f"cho-{r[0]}", "noi_dung": _sach(c), "luc": str(r[2] or "")})
    return ra


def doan_chat_vai(
    ops: "OfficeOperationsEngine",
    project_root: Path,
    vai: str,
    *,
    phien: str | None = None,
    truoc: int | None = None,
    sau: int | None = None,
    gioi_han: int = TRANG_MAC_DINH,
) -> dict[str, Any]:
    """Trang tin của đoạn chat đang dùng của vai, kèm trạng thái sống và lời chủ đang chờ nhận.

    `phien` là mã phiên web đang giữ: vai đã đổi đoạn chat thì con trỏ cũ vô nghĩa, trả lại trang mới nhất.
    """
    from .desktop_notices import _tep_ban_ghi
    from .desktop_watchdog import session_link
    from .hang_viec import doan_chat_cua_vai

    trong = {"tin": [], "con_cu": False, "truoc": None, "sau": None, "lam_lai": False}
    song = doan_chat_cua_vai(ops.conn, project_root, vai)
    ra: dict[str, Any] = {
        "co_doan_chat": False,
        "phien": "",
        "trang_thai": song["trang_thai"] if song else "nghi",
        "link": None,
        "cho_nhan": _loi_chua_nhan(ops.conn, vai),
        **trong,
    }
    dong = _dong_so_phien(Path(project_root), vai)
    if dong is None:
        return ra
    ra["phien"] = dong["ma_phien"]
    ra["link"] = session_link(dong["local_id"]) if dong["local_id"] else None
    duong = _tep_ban_ghi(dong["ma_phien"])
    if duong is None:
        return ra
    if phien and phien != dong["ma_phien"]:
        truoc = sau = None
        ra["lam_lai"] = True
    try:
        trang = doc_trang(duong, truoc=truoc, sau=sau, gioi_han=gioi_han)
    except OSError:
        return ra
    lam_lai = ra["lam_lai"] or trang["lam_lai"]
    ra.update(trang, co_doan_chat=True, lam_lai=lam_lai)
    return ra


def nhan_vai(ops: "OfficeOperationsEngine", vai: str, noi_dung: str) -> dict[str, Any]:
    """Đưa lời chủ từ web vào hàng đánh thức của vai: vai đang mở thì nhận ngay, không thì Trực ban chuyển."""
    from .desktop_bridge import MAX_INSTRUCTION_CHARS
    from .hang_viec import danh_thuc

    chu = nfc(str(noi_dung or "")).strip()
    if not chu:
        raise ValueError("Tin nhắn trống")
    if len(chu) > MAX_INSTRUCTION_CHARS:
        raise ValueError(f"Tin dài quá {MAX_INSTRUCTION_CHARS} ký tự; anh/chị chia nhỏ rồi gửi lại.")
    chu = chu.replace(LOI_CHU_DONG, "").replace(LOI_CHU_MO, "")
    loi = (
        f"{LOI_CHU_MO} {chu} {LOI_CHU_DONG} Chủ nhắn riêng cho vai này từ trang quản trị. Trả lời câu này trước, ngay "
        "trong đoạn chat: chủ đọc câu kết lượt trên web, không cần tra_loi_web. Làn Đỏ vẫn cần chữ DUYỆT."
    )
    return danh_thuc(ops, vai, ly_do="binh_luan_chu", noi_dung=loi)
