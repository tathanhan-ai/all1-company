"""Yêu cầu đọc thẳng từ nền tảng của nhân sự quảng cáo, đi qua máy quảng cáo.

AI không bao giờ cầm mã truy cập: công cụ MCP chỉ ghi một yêu cầu vào `qc_yeu_cau_doc` rồi chờ. Máy quảng cáo (nơi
duy nhất mở được kho chìa khoá) đọc nền tảng trong vòng 5 giây kế tiếp và ghi kết quả vào cùng dòng. Tải ảnh, video
lên thư viện quảng cáo cũng đi đường này (tạo tài sản, không tốn tiền) và cần quyền "tạo".
"""

from __future__ import annotations

import json
import sqlite3
import time
from collections.abc import Callable
from datetime import date, datetime, timedelta
from typing import Any

from . import quyen

# loại -> quyền cần có
LOAI_DOC = {
    "bao_cao": "xem", "tra_cuu": "xem", "trang": "xem", "bai_cua_trang": "xem", "mot_bai": "xem",
    "chi_so_bai": "xem", "chi_so_trang": "xem", "binh_luan": "xem", "hoi_thoai": "xem",
    "tin_trong_hoi_thoai": "xem", "trang_thai_video": "xem",
    "tai_anh_url": "tao", "tai_video_url": "tao",
}
CHO_TOI_DA_GIAY = 25
_TOI_DA_10P = 40
_TOI_DA_MOI_VONG = 5
_KET_QUA_TOI_DA = 200_000
_GIU_NGAY = 2


def gui(conn: sqlite3.Connection, *, vai: str, tai_khoan: str, loai: str, tham_so: dict, now: datetime) -> int:
    if loai not in LOAI_DOC:
        raise ValueError(f"Không có loại đọc \"{loai}\". Có: {', '.join(LOAI_DOC)}.")
    if not quyen.co_quyen(conn, vai, tai_khoan, LOAI_DOC[loai]):
        raise ValueError(f"Chủ chưa giao quyền {quyen.TEN_QUYEN[LOAI_DOC[loai]]} trên tài khoản {tai_khoan}.")
    moc = (now - timedelta(minutes=10)).isoformat(timespec="seconds")
    if conn.execute("SELECT COUNT(*) FROM qc_yeu_cau_doc WHERE vai = ? AND luc >= ?", (vai, moc)).fetchone()[0] >= _TOI_DA_10P:
        raise ValueError("Đã đọc nhiều lần trong 10 phút qua, chờ một lúc rồi đọc tiếp.")
    cur = conn.execute(
        "INSERT INTO qc_yeu_cau_doc (vai, tai_khoan, loai, tham_so, trang_thai, luc) VALUES (?, ?, ?, ?, 'cho', ?)",
        (vai, tai_khoan, loai, json.dumps(tham_so or {}, ensure_ascii=False), now.isoformat(timespec="seconds")),
    )
    conn.commit()
    return int(cur.lastrowid)


def cho(conn: sqlite3.Connection, ma: int, *, giay: float = CHO_TOI_DA_GIAY, ngu: Callable[[float], None] = time.sleep) -> dict:
    """Chờ máy trả kết quả. Quá giờ thì báo đang xử lý, kèm mã để hỏi lại."""
    het = time.monotonic() + giay
    while True:
        h = conn.execute("SELECT trang_thai, ket_qua FROM qc_yeu_cau_doc WHERE id = ?", (ma,)).fetchone()
        if h and h[0] in ("xong", "loi"):
            kq = json.loads(h[1] or "{}")
            if h[0] == "loi":
                raise ValueError(str(kq.get("loi") or "Máy quảng cáo không đọc được."))
            return {"ma_yeu_cau": ma, **kq}
        if time.monotonic() >= het:
            return {"ma_yeu_cau": ma, "dang_xu_ly": True,
                    "loi_nhac": "Máy quảng cáo chưa đọc xong; gọi lại qc_doc với ma_yeu_cau này sau ít giây."}
        ngu(0.5)


def _ngay(x: object) -> date:
    return date.fromisoformat(str(x))


def _lam(m: Any, tai_khoan: str, loai: str, t: dict) -> Any:
    from .nen_tang import meta_doc

    if loai == "bao_cao":
        return meta_doc.bao_cao(
            m, tai_khoan, str(t.get("cap") or "quang_cao"), _ngay(t["tu"]), _ngay(t["den"]),
            theo_ngay=bool(t.get("theo_ngay")), chi_so_them=t.get("chi_so_them"), loc=t.get("loc"),
            sap_xep=t.get("sap_xep"), con_tro=t.get("con_tro"), gioi_han=int(t.get("gioi_han") or 200),
        )
    if loai == "tra_cuu":
        return meta_doc.tra_cuu(m, tai_khoan, str(t.get("loai") or ""), str(t.get("tu_khoa") or ""),
                                int(t.get("gioi_han") or 25), trang=str(t.get("trang") or ""))
    if loai == "trang":
        return meta_doc.trang_danh_sach(m)
    if loai == "bai_cua_trang":
        return meta_doc.bai_cua_trang(m, str(t["trang"]), int(t.get("gioi_han") or 25))
    if loai == "mot_bai":
        return meta_doc.mot_bai(m, str(t["ma_bai"]))
    if loai == "chi_so_bai":
        return meta_doc.chi_so_bai(m, str(t["ma_bai"]))
    if loai == "chi_so_trang":
        return meta_doc.chi_so_trang(m, str(t["trang"]), _ngay(t["tu"]), _ngay(t["den"]))
    if loai == "binh_luan":
        return meta_doc.binh_luan(m, str(t["ma_bai"]), int(t.get("gioi_han") or 50))
    if loai == "hoi_thoai":
        return meta_doc.hoi_thoai(m, str(t["trang"]), int(t.get("gioi_han") or 25))
    if loai == "tin_trong_hoi_thoai":
        return meta_doc.tin_trong_hoi_thoai(m, str(t["ma"]), int(t.get("gioi_han") or 50), trang=str(t.get("trang") or ""))
    if loai == "trang_thai_video":
        return meta_doc.trang_thai_video(m, str(t["ma"]))
    if loai == "tai_anh_url":
        return {"ma_anh": meta_doc.tai_anh_url(m, tai_khoan, str(t["url"]))}
    return {"ma_video": meta_doc.tai_video_url(m, tai_khoan, str(t["url"]), ten=str(t.get("ten") or ""))}


def xu_ly(conn: sqlite3.Connection, nen_tang_cua: Callable[[str], Any], now: datetime) -> int:
    """Một vòng của máy: đọc tối đa vài yêu cầu đang chờ, ghi kết quả. Trả số yêu cầu đã xử lý."""
    from .nen_tang.chung import LoiNenTang

    conn.execute("DELETE FROM qc_yeu_cau_doc WHERE luc < ?",
                 ((now - timedelta(days=_GIU_NGAY)).isoformat(timespec="seconds"),))
    conn.commit()
    xong = 0
    for ma, tai_khoan, loai, tham_so in conn.execute(
        "SELECT id, tai_khoan, loai, tham_so FROM qc_yeu_cau_doc WHERE trang_thai = 'cho' ORDER BY id LIMIT ?",
        (_TOI_DA_MOI_VONG,),
    ).fetchall():
        try:
            kq: Any = _lam(nen_tang_cua(tai_khoan), tai_khoan, loai, json.loads(tham_so or "{}"))
            ra, tt = {"ket_qua": kq}, "xong"
        except (LoiNenTang, ValueError, KeyError, TypeError) as e:
            ra, tt = {"loi": f"{type(e).__name__}: {str(e)[:400]}"}, "loi"
        except RuntimeError as e:  # kết nối tắt, thiếu chìa khoá
            ra, tt = {"loi": str(e)[:400]}, "loi"
        chu = json.dumps(ra, ensure_ascii=False, default=str)
        if len(chu) > _KET_QUA_TOI_DA:
            chu = json.dumps({"loi": "Kết quả quá lớn, thu hẹp khoảng ngày hoặc thêm bộ lọc."}, ensure_ascii=False)
            tt = "loi"
        conn.execute("UPDATE qc_yeu_cau_doc SET trang_thai = ?, ket_qua = ?, xong_luc = ? WHERE id = ?",
                     (tt, chu, now.isoformat(timespec="seconds"), ma))
        conn.commit()
        xong += 1
    return xong
