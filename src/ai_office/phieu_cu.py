"""Gộp phiếu chờ chủ quá lâu thành một dòng để chủ trả lời một câu (`ai_office.phieu_cu`, docs/36 mục A8).

Một khách để 20 phiếu chờ duyệt trên web, phần lớn là việc nội bộ đã đạt chấm chéo từ bản cũ. Đọc từng phiếu thì chủ không đọc.
Danh sách `viec_cho_chu` gộp chúng thành hai loại dòng:

* `gom_xong`: việc nội bộ đã đạt chấm chéo mà chờ quá 48 giờ. Theo luật đang dùng thì các phiếu này không còn phải chờ chủ.
* `gom_cu`: việc kẹt chờ chủ đã quá hạn hoặc đã có phiếu khác làm xong thay. Chủ đồng ý thì đóng, mở lại được trên web.

Làn Đỏ, việc có tiền, khiếu nại của khách, việc giao người vận hành đưa ra ngoài không bao giờ vào dòng gộp. Lúc làm, máy xét lại
từng phiếu (`con_duoc`): từ lúc đọc cho chủ tới lúc chủ trả lời, phiếu có thể đã đổi.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
from collections.abc import Iterable
from typing import TYPE_CHECKING, Any

from . import phan_lan
from .so_cho_chu import GOM_CU, GOM_XONG, Muc
from .text_vn import fold_vn, nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

CHO_QUA = dt.timedelta(hours=48)
TU_SO_PHIEU = 3  # ít hơn thì đọc từng phiếu cho rõ
_KEU_CA = re.compile(r"khiếu nại|hoàn tiền|đền bù", re.IGNORECASE)
_DUOI_LAN = re.compile(r"\s*(?:\((?:[^()]*(?:lan|ban|sua|lam lai|v)\s*\d*[^()]*)\)|[-–:]?\s*(?:lan|ban|v)\s*\d+)\s*$")


def _luc(raw: Any) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(raw or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)


def _phieu(conn: sqlite3.Connection, ma: str) -> sqlite3.Row | None:
    cur = conn.cursor()
    cur.row_factory = sqlite3.Row
    return cur.execute(
        "SELECT * FROM office_tasks WHERE UPPER(task_code) = UPPER(?) OR UPPER(COALESCE(decision_id, '')) = UPPER(?) "
        "ORDER BY UPPER(task_code) = UPPER(?) DESC LIMIT 1",
        (ma, ma, ma),
    ).fetchone()


def _ra_ngoai(r: sqlite3.Row) -> bool:
    chu = " ".join(str(r[c] or "") for c in ("title", "blocked_reason"))
    return bool(
        phan_lan.la_lan_do(r["action_type"], r["budget_vnd"])
        or str(r["decision_id"] or "").upper().startswith("RED-")
        or r["requires_ops_handoff"]
        or phan_lan.lan_do_theo_ten(r["title"], vai=r["assignee_slug"], skill=r["skill_name"])
        or _KEU_CA.search(nfc(chu))
    )


def _xong_duoc(ops: "OfficeOperationsEngine", r: sqlite3.Row, now: dt.datetime) -> bool:
    conn = ops.conn
    if str(r["status"]) != "awaiting_ceo" or _ra_ngoai(r) or phan_lan.viec_noi_bo_cho_ai(conn) != phan_lan.CHAM_CHEO:
        return False
    cham = conn.execute(
        "SELECT passed, created_at FROM peer_reviews WHERE task_code = ? ORDER BY id DESC LIMIT 1", (r["task_code"],)
    ).fetchone()
    if cham is None or not cham[0]:
        return False
    tu = _luc(cham[1])
    if tu is None or now - tu < CHO_QUA:
        return False
    return not ops.evaluate_review_gate(
        str(r["assignee_slug"]), action_type=str(r["action_type"] or "standard_work"), skill_name=r["skill_name"]
    )["requires_ceo_approval"]


def _khoa_ten(ten: Any) -> str:
    return " ".join(_DUOI_LAN.sub("", fold_vn(nfc(str(ten or "")))).split())


def _co_phieu_thay(conn: sqlite3.Connection, r: sqlite3.Row) -> bool:
    """Cùng người làm, cùng tên việc, lập sau và đã xong."""
    khoa = _khoa_ten(r["title"])
    return len(khoa) >= 8 and any(
        _khoa_ten(t[0]) == khoa
        for t in conn.execute(
            "SELECT title FROM office_tasks WHERE assignee_slug = ? AND id > ? AND status = 'done'", (r["assignee_slug"], r["id"])
        )
    )


def _dong_duoc(ops: "OfficeOperationsEngine", r: sqlite3.Row, now: dt.datetime) -> bool:
    from .ban_giao_ca import GIO_VN, doc_han

    conn = ops.conn
    if str(r["status"]) != "blocked" or _ra_ngoai(r) or str(r["decision_id"] or "").strip():
        return False
    ket = conn.execute(
        "SELECT tao_luc FROM phieu_hoat_dong WHERE ma_phieu = ? AND den = 'blocked' ORDER BY id DESC LIMIT 1", (r["task_code"],)
    ).fetchone()
    tu = _luc(ket[0] if ket is not None else r["updated_at"])
    if tu is None or now - tu < CHO_QUA:
        return False
    if conn.execute(
        "SELECT 1 FROM office_tasks WHERE (depends_on_code = ? OR parent_task_code = ?) AND status NOT IN ('done', 'cancelled') LIMIT 1",
        (r["task_code"], r["task_code"]),
    ).fetchone():
        return False  # còn việc đang đợi phiếu này: đóng thì việc đó kẹt theo
    if _co_phieu_thay(conn, r):
        return True
    han = doc_han(str(r["deadline_str"] or ""), now) or ""
    if not re.match(r"\d{4}-", han):
        return False
    t = dt.datetime.fromisoformat(han if len(han) > 10 else f"{han} 23:59").replace(tzinfo=GIO_VN)
    return now - t >= CHO_QUA


def con_duoc(ops: "OfficeOperationsEngine", loai: str, ma: str, now: dt.datetime) -> str | None:
    """Mã phiếu khi phiếu này vẫn thuộc dòng gộp `loai`, None khi đã đổi."""
    r = _phieu(ops.conn, ma)
    if r is None:
        return None
    return str(r["task_code"]) if (_xong_duoc if loai == GOM_XONG else _dong_duoc)(ops, r, now) else None


def _dong(loai: str, ds: list[tuple[Muc, sqlite3.Row]]) -> Muc:
    ten = [" ".join(nfc(str(r["title"])).split())[:70] for _, r in ds]
    vi_du = "; ".join(ten[:2]) + (f" và {len(ten) - 2} việc nữa" if len(ten) > 2 else "")
    ly_do = "việc nội bộ đã đạt chấm chéo, chờ quá 2 ngày" if loai == GOM_XONG else "việc kẹt đã quá hạn hoặc đã có phiếu khác làm thay"
    ma = [m.ma for m, _ in ds]
    return Muc(loai, f"gom-{len(ds)}", f"{len(ds)} {ly_do} ({vi_du})", "\n".join(f"{t} ({r['task_code']})" for t, (_, r) in zip(ten, ds)), json.dumps(ma))


def gom(ops: "OfficeOperationsEngine", ds: Iterable[Muc], now: dt.datetime) -> list[Muc]:
    """Thay các phiếu chờ lâu trong danh sách bằng dòng gộp; lỗi khi xét một phiếu thì để phiếu đó đọc riêng."""
    ds = list(ds)
    nhom: dict[str, list[tuple[Muc, sqlite3.Row]]] = {GOM_XONG: [], GOM_CU: []}
    thay: dict[int, str] = {}
    for i, m in enumerate(ds):
        loai = GOM_XONG if m.loai in ("de_xuat", "ket_qua") else GOM_CU if m.loai == "can_chu" else ""
        if not loai:
            continue
        try:
            r = _phieu(ops.conn, m.ma)
            if r is not None and (_xong_duoc if loai == GOM_XONG else _dong_duoc)(ops, r, now):
                nhom[loai].append((m, r))
                thay[i] = loai
        except (sqlite3.Error, ValueError, KeyError, IndexError):
            continue
    if len(nhom[GOM_XONG]) < TU_SO_PHIEU:
        nhom[GOM_XONG] = []
        thay = {i: x for i, x in thay.items() if x != GOM_XONG}
    con = [m for i, m in enumerate(ds) if i not in thay]
    # Đứng ngay sau việc gấp (kẹt, câu hỏi, Làn Đỏ, bài chờ đăng): một câu của chủ là bớt được nhiều việc nhất.
    vi_tri = next((i for i, m in enumerate(con) if m.loai not in ("can_chu", "cau_hoi", "lan_do", "bai")), len(con))
    return con[:vi_tri] + [_dong(loai, x) for loai, x in nhom.items() if x] + con[vi_tri:]
