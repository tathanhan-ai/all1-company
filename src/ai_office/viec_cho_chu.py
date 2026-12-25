"""Mọi việc web đang chờ chủ duyệt hay trả lời, gom một danh sách cho bot Telegram (`ai_office.viec_cho_chu`).

Chủ dặn 14/12/2026: bot chỉ nhắn địa chỉ web mới và việc cần duyệt. Trước đó bot chỉ có thẻ Làn Đỏ và quảng cáo, nên câu
hỏi của nhân sự AI, bài Fanpage, trang Sổ tay, phiếu Kẹt cần chủ… nằm trên web mà điện thoại không hay.

Mỗi mục: `{"khoa", "loai", "tieu_de", "chi_tiet"}`; câu hỏi và xin quyền có thêm `cau_hoi` (nguyên câu hỏi) để bot hiện đủ lựa
chọn cho chủ bấm. `khoa` đổi khi nội dung chờ duyệt đổi (bài sửa lại, trang viết lại) nên
bot báo lại đúng bản mới. Thẻ Làn Đỏ (`/api/decisions`) và quảng cáo (`/api/v5/qc/cho-duyet`) bot đã có nút duyệt riêng,
không nằm trong danh sách này. Nguồn nào hỏng thì bỏ nguồn đó, các nguồn khác vẫn báo.
"""
from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Callable, Iterable
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .security import redact_secrets
from .text_vn import nfc
from .tin_khach import _cho_bao_lau, la_cau_khieu_nai

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

log = logging.getLogger(__name__)

# Thứ tự hiện trong tin: việc có người đang đợi đứng trước.
TEN_LOAI = {
    "xin_quyen": "🔐 Claude Desktop xin quyền",
    "cau_hoi": "❓ Nhân sự AI hỏi",
    "o_may": "🖥️ Claude Desktop đang chờ anh/chị ở máy",
    "ho_so": "📋 Hồ sơ doanh nghiệp chờ duyệt",
    "can_chu": "🙋 Việc đang kẹt, cần anh/chị",
    "ket_qua": "📄 Kết quả chờ anh/chị duyệt",
    "thay_bai": "📌 Bài đã đồng ý mà chưa vào lịch được",
    "bai": "📅 Bài Fanpage chờ đồng ý",
    "ky_nang": "🧩 Đề xuất chỉnh kỹ năng",
    "so_tay": "📘 Sổ tay chờ xác nhận",
    "len_cap": "⭐ Nhân sự đủ điều kiện lên cấp",
}
_DAU_XIN_QUYEN = "Xin quyền"  # trùng `office_hook.PERMISSION_HEADER`
_TIEN_TO_KET = re.compile(r"^(?:k[eẹ]t\s*:?\s*)?(?:cho_chu|tam_thoi)\s*[:.\-–]*\s*", re.IGNORECASE)


def _gon(chu: Any, dai: int = 220) -> str:
    s = " ".join(redact_secrets(nfc(str(chu or ""))).split())
    return s if len(s) <= dai else s[: dai - 1].rstrip() + "…"


def _muc(loai: str, khoa: Any, tieu_de: Any, chi_tiet: Any = "") -> dict[str, str]:
    return {"khoa": f"{loai}:{khoa}", "loai": loai, "tieu_de": _gon(tieu_de), "chi_tiet": _gon(chi_tiet)}


def _cau_hoi(ds: Iterable[dict[str, Any]]) -> list[dict[str, Any]]:
    ra = []
    for q in ds:
        cau = [c for c in q.get("questions") or [] if isinstance(c, dict)]
        if not cau:
            continue
        dau = nfc(str(cau[0].get("question") or ""))
        ten = q.get("role_title") or q.get("role_slug") or "Nhân sự AI"
        if cau[0].get("header") == _DAU_XIN_QUYEN:
            # Chỉ dòng đầu: phần dưới là nguyên văn lệnh, xem và bấm trên web.
            ra.append({**_muc("xin_quyen", q["question_id"], dau.split("\n", 1)[0]), "cau_hoi": _de_bam(q)})
            continue
        them = f" (và {len(cau) - 1} câu nữa)" if len(cau) > 1 else ""
        chon = " / ".join(str(o.get("label")) for o in cau[0].get("options") or [] if isinstance(o, dict) and o.get("label"))
        if la_cau_khieu_nai(cau):
            ten = f"Khiếu nại{_da_cho(q.get('created_at'))}, {ten}"
        muc = _muc("cau_hoi", q["question_id"], f"{ten}: {_gon(dau, 170)}{them}", f"Chọn: {chon}" if chon else "")
        ra.append({**muc, "cau_hoi": _de_bam(q)})
    return ra


def _da_cho(tao: Any) -> str:
    """" (chờ 3 giờ)" khi khiếu nại đã chờ từ một giờ."""
    try:
        cho = datetime.now(timezone.utc) - datetime.fromisoformat(str(tao or ""))
    except (TypeError, ValueError):
        return ""
    return f" (chờ {_cho_bao_lau(cho)})" if cho >= timedelta(hours=1) else ""


def _de_bam(q: dict[str, Any]) -> dict[str, Any]:
    return {k: q.get(k) for k in ("question_id", "role_title", "questions", "tep_kem")}


def _bai(conn: sqlite3.Connection, root: Path, now: datetime) -> list[dict[str, str]]:
    """Bài Fanpage chờ đồng ý, đúng các bài web đang bật lên (tuần này, và tuần sau ngay khi có lô)."""
    from . import so_duyet
    from .bai_tuan import content_hash_hien_thi, gio_bang_chu

    ra = []
    for b in so_duyet.bai_cho(conn, root, now, hien_thi=True):
        dong = next((d.strip() for d in str(b.chu_thich or "").splitlines() if d.strip()), "Bài chưa có chữ")
        khoa = f"{b.ma_bai}|{content_hash_hien_thi(root, b)}"
        ra.append(_muc("bai", khoa, f"{gio_bang_chu(b.gio_dang)}: {_gon(dong, 110)}"))
    return ra


def _thay_bai(conn: sqlite3.Connection, root: Path, now: datetime) -> list[dict[str, str]]:
    """Bài đã đồng ý bị bài cũ cùng giờ chặn (all1 24/12/2026: hai bài nằm im hai ngày không ai báo). Đang gỡ thì thôi."""
    from . import so_duyet
    from .bai_tuan import gio_bang_chu
    from .go_lich import ten_bai

    return [
        _muc(
            "thay_bai", f"{k.cu.ma_bai}|{k.moi.ma_bai}",
            f"{gio_bang_chu(k.moi.gio_dang)}: bài mới {ten_bai(k.moi)} ({k.moi.ma_bai}), bài cũ {k.cu.ma_bai} còn giữ giờ này trên Facebook",
            "Bấm Gỡ khỏi lịch ở bài cũ, bài mới tự vào lịch.",
        )
        for k in so_duyet.bai_ket_gio(conn, root, now, hien_thi=True)
        if not k.dang_go
    ]


def _ho_so(conn: sqlite3.Connection) -> list[dict[str, str]]:
    """Phần phỏng vấn khởi tạo chờ duyệt. Trước 5.3.70 chỉ nằm trong khung mở từ menu tên công ty, chủ khó tìm."""
    from .web_interview import pending_proposals

    return [_muc("ho_so", p["id"], p["tieu_de"] or p["nhan_chu_de"], p["nhan_chu_de"]) for p in pending_proposals(conn)]


def _phieu_cho_duyet(conn: sqlite3.Connection, quyet_dinh_cho: set[str]) -> list[dict[str, str]]:
    """Phiếu chờ chủ duyệt mà không có thẻ Làn Đỏ đang chờ (thẻ đó bot đã gửi kèm nút)."""
    ra = []
    for ma, ten, quyet_dinh in conn.execute(
        "SELECT task_code, title, decision_id FROM office_tasks WHERE status = 'awaiting_ceo' ORDER BY id"
    ).fetchall():
        if str(quyet_dinh or "").strip().upper() in quyet_dinh_cho:
            continue
        ra.append(_muc("ket_qua", f"{ma}:{quyet_dinh or ''}", f"{ten} ({ma})"))
    return ra


def _ky_nang(conn: sqlite3.Connection, quyet_dinh_cho: set[str]) -> list[dict[str, str]]:
    from .skill_evolution import list_skill_proposals

    return [
        _muc("ky_nang", p.get("proposal_code"), p.get("summary_title") or p.get("skill_slug"))
        for p in list_skill_proposals(conn, status="pending")
        if p.get("status") == "pending" and str(p.get("decision_id") or "").strip().upper() not in quyet_dinh_cho
    ]


def _o_may(conn: sqlite3.Connection, root: Path) -> list[dict[str, str]]:
    from .desktop_notices import cau_hoi_dang_cho, list_notices

    ds = cau_hoi_dang_cho(conn, root)
    co = {d["session_id"] for d in ds}
    ds += [d for d in list_notices(conn, root) if d["session_id"] not in co]
    return [_muc("o_may", f"{d['session_id']}|{d['luc']}", f"{d['ten']}: {d['loai_ten']}", d["noi_dung"]) for d in ds]


def _dong_moi(conn: sqlite3.Connection, trang: str) -> str:
    """Các dòng mới của trang để chủ biết mình đang duyệt gì; trang chưa duyệt lần nào thì nói vậy."""
    from .wiki_sync import cac_dong_cho

    dong = cac_dong_cho(conn, Path(trang).stem)
    if not dong:
        return "Trang này chưa được duyệt lần nào."
    con = f" và {len(dong) - 2} dòng nữa" if len(dong) > 2 else ""
    return f"{len(dong)} dòng mới: " + "; ".join(f"“{_gon(d, 80)}”" for d in dong[:2]) + con


def _len_cap(ops: "OfficeOperationsEngine") -> list[dict[str, str]]:
    ra = []
    for t in ops.get_trust_roster():
        g = t.get("len_cap") or {}
        if g.get("du_dieu_kien") and g.get("chu_duyet") and g.get("toi") is not None:
            slug = t["agent_slug"]
            ra.append(_muc("len_cap", f"{slug}:{g['toi']}", f"{t['display_name']} lên Lv.{g['toi']}"))
    return ra


def viec_cho_chu(
    ops: "OfficeOperationsEngine",
    root: Path,
    now: datetime,
    *,
    cau_hoi: Callable[[], list[dict[str, Any]]],
    so_tay: Callable[[], list[dict[str, Any]]],
    quyet_dinh: Callable[[], list[dict[str, Any]]],
) -> list[dict[str, str]]:
    from .can_chu import phieu_can_chu

    conn = ops.conn
    try:
        cho = {str(d.get("decision_id") or "").strip().upper() for d in quyet_dinh() if d.get("state") == "pending"}
    except Exception:  # noqa: BLE001
        log.warning("Không đọc được đề xuất Làn Đỏ", exc_info=True)
        cho = set()
    nguon: tuple[Callable[[], list[dict[str, str]]], ...] = (
        lambda: _cau_hoi(cau_hoi()),
        lambda: _o_may(conn, root),
        lambda: [
            _muc("can_chu", f"{p['ma']}:{p['ket_luc']}", f"{p['tieu_de']} ({p['ma']})", _TIEN_TO_KET.sub("", p["ly_do_ket"]))
            for p in phieu_can_chu(ops)
        ],
        lambda: _ho_so(conn),
        lambda: _phieu_cho_duyet(conn, cho),
        lambda: _thay_bai(conn, root, now),
        lambda: _bai(conn, root, now),
        lambda: _ky_nang(conn, cho),
        lambda: [
            _muc("so_tay", f"{w['page_name']}:{w.get('ma_ban') or ''}", w.get("title_vi") or w["page_name"], _dong_moi(conn, w["page_name"]))
            for w in so_tay()
            if w.get("content_state") == "pending_review"
        ],
        lambda: _len_cap(ops),
    )
    ra: list[dict[str, str]] = []
    for lay in nguon:
        try:
            ra += lay()
        except Exception:  # noqa: BLE001 - một nguồn hỏng không được làm câm các nguồn khác
            log.warning("Không đọc được một nguồn việc chờ chủ", exc_info=True)
    thu_tu = list(TEN_LOAI)
    return sorted(ra, key=lambda v: thu_tu.index(v["loai"]))
