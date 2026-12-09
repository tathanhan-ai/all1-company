"""Nhân sự cho web: danh sách theo sơ đồ, trạng thái từng vai, số liệu tổng quan (`ai_office.nhan_su`)."""
from __future__ import annotations

import datetime as dt
from collections.abc import Callable
from typing import Any

from .bai_tuan import VN_TZ
from .desktop_bridge import ensure_desktop_bridge_schema, parse_session_register
from .hang_viec import (
    TRUC_BAN_ROLE,
    _doan_chat,
    _gio,
    _nhip_tim,
    dang_tam_dung,
    dinh_tuyen_danh_thuc,
    doan_chat_cua_vai,
)
from .luot_chay import don_luot_bi_ngat, liet_ke_luot, vai_dang_chay
from .phieu_kho import trang_thai_hien_thi
from .text_vn import nfc

NHAN_TRANG_THAI_NHAN_SU: dict[str, str] = {
    "dang_chay": "Đang chạy",
    "ranh": "Rảnh",
    "tam_dung": "Đang tạm dừng",
    "chua_co_doan_chat": "Chưa có đoạn chat",
}


def _ten_vai(ops: Any) -> dict[str, str]:
    return {str(r["slug"]): nfc(str(r["display_name"])) for r in ops.get_roster(active_only=False)}


def _thu_tu(roster: list[dict[str, Any]]) -> list[dict[str, Any]]:
    def khoa(r: dict[str, Any]) -> tuple[str, str]:
        return (nfc(str(r["department_name"] or "")), str(r["slug"]))

    ceo = [r for r in roster if r["slug"] == "ceo"]
    truong = sorted((r for r in roster if r["slug"] != "ceo" and r["is_department_head"]), key=khoa)
    con_lai = sorted((r for r in roster if r["slug"] != "ceo" and not r["is_department_head"]), key=khoa)
    return ceo + truong + con_lai


def _dung_nhan_su(
    ops: Any, *, now: dt.datetime | None, chi_dang_bat: bool, slug: str | None = None
) -> list[dict[str, Any]]:
    conn = ops.conn
    don_luot_bi_ngat(conn, now=now)
    dinh_tuyen_danh_thuc(ops, now=now)
    ensure_desktop_bridge_schema(conn)
    hien_tai = _gio(now)
    ten_vai = _ten_vai(ops)
    tat_ca = ops.get_roster(active_only=False)
    bat = [r for r in tat_ca if r["active"]]
    truong_phong: dict[str, str] = {}
    for r in sorted(bat, key=lambda x: str(x["slug"])):
        if r["is_department_head"] and r["slug"] != "ceo":
            truong_phong.setdefault(nfc(str(r["department_name"] or "")), str(r["slug"]))
    so = parse_session_register(ops.office_root)["rows"]
    nhip = _nhip_tim(conn)
    chay = vai_dang_chay(conn)
    phieu = conn.execute("SELECT * FROM office_tasks").fetchall()
    dang_lam: dict[str, int] = {}
    cho_cham: dict[str, int] = {}
    for p in phieu:
        nhan, cham = str(p["assignee_slug"] or ""), str(p["reviewer_slug"] or "")
        if nhan and trang_thai_hien_thi(p)["ma"] == "in_progress":
            dang_lam[nhan] = dang_lam.get(nhan, 0) + 1
        if cham and str(p["status"] or "") == "review":
            cho_cham[cham] = cho_cham.get(cham, 0) + 1

    nguon = bat if chi_dang_bat else tat_ca
    ra: list[dict[str, Any]] = []
    for r in _thu_tu(nguon):
        s = str(r["slug"])
        if slug is not None and s != slug:
            continue
        phong = nfc(str(r["department_name"] or ""))
        la_truong = bool(r["is_department_head"]) and s != "ceo"
        if s == "ceo":
            chuc_danh, bao_cao = "Điều hành", None
        elif la_truong:
            chuc_danh, bao_cao = f"Trưởng phòng {phong}", "ceo"
        else:
            chuc_danh, bao_cao = f"Chuyên viên {phong}", truong_phong.get(phong, "ceo")
        if dang_tam_dung(conn, s):
            tt = "tam_dung"
        elif s in chay:
            tt = "dang_chay"
        else:
            doan = doan_chat_cua_vai(conn, ops.office_root, s, now=now) if s == TRUC_BAN_ROLE else _doan_chat(so, nhip, s, hien_tai)
            tt = "chua_co_doan_chat" if doan is None else "ranh"
        local_id = next(
            (
                str(x["local_id"])
                for x in so
                if str(x["vai"]).strip().lower() == s and "ĐANG DÙNG" in str(x["trang_thai_so"]).upper() and x["local_id"]
            ),
            None,
        )
        luot = liet_ke_luot(conn, ten_vai=ten_vai, vai=s, gioi_han=1)
        ra.append(
            {
                "slug": s,
                "ten": ten_vai.get(s, s),
                "chuc_danh": chuc_danh,
                "phong": phong,
                "la_truong_phong": la_truong,
                "bao_cao_cho": bao_cao,
                "trang_thai": tt,
                "nhan_trang_thai": NHAN_TRANG_THAI_NHAN_SU[tt],
                "luot_chay_cuoi": luot[0] if luot else None,
                "so_phieu_dang_lam": dang_lam.get(s, 0),
                "so_phieu_cho_cham": cho_cham.get(s, 0),
                "local_id": local_id,
            }
        )
    return ra


def liet_ke_nhan_su(ops: Any, *, now: dt.datetime | None = None) -> list[dict[str, Any]]:
    """Các vai đang bật, theo thứ tự sơ đồ: CEO, trưởng phòng, chuyên viên."""
    return _dung_nhan_su(ops, now=now, chi_dang_bat=True)


def lay_nhan_su(ops: Any, slug: str, *, now: dt.datetime | None = None) -> dict[str, Any] | None:
    """Một vai bất kỳ trong danh sách (bật hay tắt), hoặc None."""
    ma = nfc(str(slug or "")).strip().lower()
    kq = _dung_nhan_su(ops, now=now, chi_dang_bat=False, slug=ma)
    return kq[0] if kq else None


def tong_quan(
    ops: Any, *, dem_hop_thu: Callable[[], int], hom_nay: dt.date | None = None
) -> dict[str, int]:
    conn = ops.conn
    don_luot_bi_ngat(conn)
    hom = hom_nay or dt.datetime.now(VN_TZ).date()
    thang = f"{hom.year:04d}-{hom.month:02d}"
    viec = sum(1 for p in conn.execute("SELECT * FROM office_tasks").fetchall() if trang_thai_hien_thi(p)["ma"] == "in_progress")
    chi = conn.execute("SELECT COALESCE(SUM(amount_vnd), 0) FROM cost_entries WHERE cost_date LIKE ?", (thang + "%",)).fetchone()[0]
    return {
        "nhan_su_dang_bat": len(ops.get_roster(active_only=True)),
        "viec_dang_lam": viec,
        "chi_tieu_thang_vnd": int(chi or 0),
        "cho_duyet": int(dem_hop_thu()),
        "dang_chay": len(vai_dang_chay(conn)),
    }
