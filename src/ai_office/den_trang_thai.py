"""Đèn trạng thái ba màu ở đầu trang điện thoại của chủ shop.

Thứ tự: tạm dừng -> Facebook yêu cầu kiểm tra -> CEO chờ chủ trả lời trong Claude Desktop -> máy văn phòng hỏng -> ALL1 WorkFlow đỏ -> có bài chờ (vàng) -> ALL1 WorkFlow vàng -> bài chưa chắc đã hẹn giờ (vàng) -> xanh.
Mọi lỗi đọc tệp đều không làm hỏng đèn; riêng tệp cảnh báo Facebook hỏng thì coi là còn hạn (đóng khi nghi ngờ).
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

from . import all1_workflow, so_duyet
from .bai_tuan import _gio_vn, content_hash, content_hash_hien_thi, gio_bang_chu
from .desktop_bridge import bridge_status
from .desktop_notices import cau_hoi_dang_cho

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
    return giay is not None and giay > MAY_HONG_SAU_GIAY


def _chua_tung_truc(conn: sqlite3.Connection) -> bool:
    """Công ty vừa tạo, CEO chưa vào ca lần nào: việc của chủ, không phải máy hỏng nên không báo người cài đặt."""
    try:
        st = bridge_status(conn)
    except Exception:  # noqa: BLE001
        return False
    return not st.get("online") and st.get("seconds_since_seen") is None


def _ceo_cho_tra_loi(conn: sqlite3.Connection, root: Path, now: datetime) -> str | None:
    """Giờ CEO bắt đầu đứng chờ chủ trả lời câu hỏi trong Claude Desktop ("15:06", "15:06 ngày 13/12"); không chờ: None."""
    try:
        cho = [c for c in cau_hoi_dang_cho(conn, root, now=now) if c["vai"] == "ceo"]
        if not cho:
            return None
        luc = _gio_vn(datetime.fromisoformat(cho[0]["luc"].replace("Z", "+00:00")))
    except Exception:  # noqa: BLE001
        return None
    return f"{luc:%H:%M}" + ("" if luc.date() == now.date() else f" ngày {luc:%d/%m}")


def _bai_tiep_theo(conn: sqlite3.Connection, root: Path, now: datetime, *, hien_thi: bool = False):
    bam = content_hash_hien_thi if hien_thi else content_hash
    ung_vien = [
        b
        for b in so_duyet.bai_dang_hien(root, now)
        if _gio_vn(b.gio_dang) > now and so_duyet.trang_thai_bai(conn, b.ma_bai, bam(root, b)) != "bo"
    ]
    return min(ung_vien, key=lambda b: _gio_vn(b.gio_dang)) if ung_vien else None


def _bai_ket_ke_tiep(conn: sqlite3.Connection, root: Path, now: datetime):
    """Bài (còn trước giờ đăng) mà sổ đăng cho thấy chưa chắc đã hẹn giờ; lấy bài có giờ đăng sớm nhất."""
    ket = {k["ma_bai"] for k in so_duyet.bai_ket(conn, now)}
    if not ket:
        return None
    ung_vien = [b for b in so_duyet.bai_hai_tuan(root, now) if b.ma_bai in ket and _gio_vn(b.gio_dang) > now]
    return min(ung_vien, key=lambda b: _gio_vn(b.gio_dang)) if ung_vien else None


def _den_workflow(root: Path, goi: dict[str, str] | None, xung_ho: str, now: datetime | None = None) -> dict[str, Any] | None:
    """Đèn ALL1 WorkFlow (máy làm video): None khi công ty không dùng hoặc đang ổn. Đỏ khi `video_flow.kieu_a` bật."""
    vf = all1_workflow.cau_hinh_cong_ty(root)
    if vf is None:
        return None
    tt = all1_workflow.trang_thai_cho_den(root)
    if tt is None:
        return None
    mau = "do" if vf.get("kieu_a") is True else "vang"
    if tt == "mat_ket_noi":
        if now is not None and all1_workflow.dang_mo_lai(root, now):
            return {"mau": mau, "cau": "Em đang mở lại ứng dụng làm video", "viec": None, "goi": None}
        return {
            "mau": mau,
            "cau": "Ứng dụng làm video đang không chạy",
            "viec": {"nhan": "Mở lại ứng dụng làm video", "the": "khoi-dong-lai-workflow"},
            "goi": None,
        }
    return {
        "mau": mau,
        "cau": f"Cần đăng nhập lại tài khoản Google để làm video, {_da_bao(goi, xung_ho)}",
        "viec": None,
        "goi": goi,
    }


def tinh_den(conn: sqlite3.Connection, root: Path, now: datetime, *, hien_thi: bool = False) -> dict[str, Any]:
    """Đèn trạng thái. `hien_thi=True` (API web) băm tệp qua bộ nhớ đệm: đèn chỉ để xem, không quyết gì."""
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

    cho_tu = _ceo_cho_tra_loi(conn, root, now)
    if cho_tu is not None:
        cau = f"CEO đang chờ anh/chị trả lời câu hỏi trong Claude Desktop từ {cho_tu}. Việc mới tạm dừng tới khi có trả lời"
        return {"mau": "do", "cau": cau, "viec": None, "goi": None}

    if _may_hong(conn):
        cau = f"Đang tạm dừng đăng bài · máy văn phòng đang gặp sự cố, {_da_bao(goi, xung_ho)}"
        return {"mau": "do", "cau": cau, "viec": None, "goi": goi}

    if _chua_tung_truc(conn):
        cau = "CEO chưa vào ca. Anh/chị mở Claude Desktop, vào đoạn chat của công ty này, gõ /truc-ban rồi nhấn Enter"
        return {"mau": "vang", "cau": cau, "viec": None, "goi": None}

    wf = _den_workflow(root, goi, xung_ho, now)
    if wf is not None and wf["mau"] == "do":
        return wf

    cho = so_duyet.bai_cho(conn, root, now, hien_thi=hien_thi)
    if cho:
        n = len(cho)
        cau = f"Cần anh/chị: {n} bài chờ đồng ý trước {gio_bang_chu(cho[0].gio_dang)}"
        return {"mau": "vang", "cau": cau, "viec": {"nhan": f"Xem {n} bài", "the": "tuan-nay"}, "goi": None}

    if wf is not None:
        return wf

    ket = _bai_ket_ke_tiep(conn, root, now)
    if ket is not None:
        cau = f"Bài {gio_bang_chu(ket.gio_dang)} chưa chắc đã hẹn giờ, em đã báo người cài đặt"
        return {"mau": "vang", "cau": cau, "viec": None, "goi": goi}

    tiep = _bai_tiep_theo(conn, root, now, hien_thi=hien_thi)
    cau = "Mọi thứ ổn." + (f" Bài tiếp theo: {gio_bang_chu(tiep.gio_dang)}" if tiep else "")
    return {"mau": "xanh", "cau": cau, "viec": None, "goi": None}
