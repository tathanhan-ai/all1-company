"""Đèn trạng thái ba màu ở đầu trang điện thoại của chủ shop.

Thứ tự: tạm dừng -> Facebook yêu cầu kiểm tra -> máy văn phòng hỏng -> có bài chờ (vàng) -> bài chưa chắc đã hẹn giờ (vàng) -> xanh.
Mọi lỗi đọc tệp đều không làm hỏng đèn; riêng tệp cảnh báo Facebook hỏng thì coi là còn hạn (đóng khi nghi ngờ).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from . import so_duyet
from .bai_tuan import VN_TZ, _gio_vn, content_hash, gio_bang_chu, load_week, tuan_mac_dinh
from .desktop_bridge import bridge_status

MAY_HONG_SAU_GIAY = 1800
CANH_BAO_FACEBOOK_REL = ".memory/canh-bao-facebook.json"


def _nguoi_cai_dat(root: Path) -> tuple[dict[str, str] | None, str]:
    """(goi, xung_ho). goi là None khi company.json thiếu, hỏng hoặc chưa khai người cài đặt."""
    try:
        data = json.loads((Path(root) / "company.json").read_text(encoding="utf-8"))
        nguoi = data["nguoi_cai_dat"]
        ten = str(nguoi.get("ten", "")).strip()
        dien_thoai = str(nguoi.get("dien_thoai", "")).strip()
        xung_ho = str(nguoi.get("xung_ho", "")).strip() or "anh"
    except Exception:  # noqa: BLE001
        return None, "anh"
    if not ten:
        return None, xung_ho
    return {"ten": ten, "dien_thoai": dien_thoai}, xung_ho


def _da_bao(goi: dict[str, str] | None, xung_ho: str) -> str:
    return f"{xung_ho} {goi['ten']} đã được báo" if goi else "người cài đặt đã được báo"


def _canh_bao_facebook_con_han(root: Path, now: datetime) -> bool:
    path = Path(root) / CANH_BAO_FACEBOOK_REL
    if not path.exists():
        return False
    try:
        het_han = datetime.fromisoformat(str(json.loads(path.read_text(encoding="utf-8"))["het_han"]))
        return now < _gio_vn(het_han)
    except Exception:  # noqa: BLE001
        return True


def _may_hong(conn: sqlite3.Connection) -> bool:
    try:
        st = bridge_status(conn)
    except Exception:  # noqa: BLE001
        return False
    if st.get("online"):
        return False
    giay = st.get("seconds_since_seen")
    return giay is None or giay > MAY_HONG_SAU_GIAY


def _bai_tiep_theo(conn: sqlite3.Connection, root: Path, now: datetime):
    try:
        tuan = load_week(root, tuan_mac_dinh(root, now.astimezone(VN_TZ).date()))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return None
    ung_vien = [
        b
        for b in tuan
        if _gio_vn(b.gio_dang) > now and so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) != "bo"
    ]
    return min(ung_vien, key=lambda b: _gio_vn(b.gio_dang)) if ung_vien else None


def _bai_ket_ke_tiep(conn: sqlite3.Connection, root: Path, now: datetime):
    """Bài (còn trước giờ đăng) mà sổ đăng cho thấy chưa chắc đã hẹn giờ; lấy bài có giờ đăng sớm nhất."""
    ket = {k["ma_bai"] for k in so_duyet.bai_ket(conn, now)}
    if not ket:
        return None
    ung_vien = [b for b in so_duyet.bai_hai_tuan(root, now) if b.ma_bai in ket and _gio_vn(b.gio_dang) > now]
    return min(ung_vien, key=lambda b: _gio_vn(b.gio_dang)) if ung_vien else None


def tinh_den(conn: sqlite3.Connection, root: Path, now: datetime) -> dict[str, Any]:
    root = Path(root)
    now = _gio_vn(now)
    goi, xung_ho = _nguoi_cai_dat(root)

    dang_dung, ly_do = so_duyet.paused(conn)
    if dang_dung:
        cau = "Đang tạm dừng đăng bài" + (f" · {ly_do}" if ly_do else "")
        return {"mau": "do", "cau": cau, "viec": {"nhan": "Chạy lại đăng bài", "the": "chay-lai"}, "goi": goi}

    if _canh_bao_facebook_con_han(root, now):
        cau = f"Đang tạm dừng đăng bài · Facebook đang yêu cầu kiểm tra tài khoản, {_da_bao(goi, xung_ho)}"
        return {"mau": "do", "cau": cau, "viec": None, "goi": goi}

    if _may_hong(conn):
        cau = f"Đang tạm dừng đăng bài · máy văn phòng đang gặp sự cố, {_da_bao(goi, xung_ho)}"
        return {"mau": "do", "cau": cau, "viec": None, "goi": goi}

    cho = so_duyet.bai_cho(conn, root, now)
    if cho:
        n = len(cho)
        cau = f"Cần anh/chị: {n} bài chờ đồng ý trước {gio_bang_chu(cho[0].gio_dang)}"
        return {"mau": "vang", "cau": cau, "viec": {"nhan": f"Xem {n} bài", "the": "tuan-nay"}, "goi": None}

    ket = _bai_ket_ke_tiep(conn, root, now)
    if ket is not None:
        cau = f"Bài {gio_bang_chu(ket.gio_dang)} chưa chắc đã hẹn giờ, em đã báo người cài đặt"
        return {"mau": "vang", "cau": cau, "viec": None, "goi": goi}

    tiep = _bai_tiep_theo(conn, root, now)
    cau = "Mọi thứ ổn." + (f" Bài tiếp theo: {gio_bang_chu(tiep.gio_dang)}" if tiep else "")
    return {"mau": "xanh", "cau": cau, "viec": None, "goi": None}
