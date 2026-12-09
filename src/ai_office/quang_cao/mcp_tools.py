"""Công cụ MCP cho phòng quảng cáo: đọc sổ máy đã thu, gửi đề nghị, xem trạng thái.

Không công cụ nào gọi mạng hay đọc khoá kết nối: bảng `qc_ket_noi` không được đụng tới.
Đầu vào sai thì ValueError với lời tiếng Việt ngắn (cùng quy ước `mcp_server.dispatch_tool`).
"""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Any

from ai_office.so_duyet import ensure_so_duyet_schema

from . import cap, de_nghi, luat, so, so_lieu, tien

_TOI_DA_NGAY = 31
_SO_DE_NGHI = 20
_LOI_NHAC = "Máy quảng cáo sẽ xét trong vài giây; xem lại bằng qc_trang_thai"

_VAI = {"type": "string", "description": "Vai quảng cáo: facebook-ads, tiktok-ads hoặc google-ads."}
_TK = {"type": "string", "description": "Mã tài khoản quảng cáo (lấy từ qc_tai_khoan)."}

QC_TOOLS: list[dict[str, Any]] = [
    {
        "name": "qc_tai_khoan",
        "description": "Liệt kê tài khoản quảng cáo đang bật của nền tảng ứng với vai: tiền tệ, loại kết quả, giá mục tiêu, trần chi mỗi ngày.",
        "inputSchema": {"type": "object", "required": ["vai"], "properties": {"vai": _VAI}},
    },
    {
        "name": "qc_doi_tuong",
        "description": "Liệt kê chiến dịch, nhóm, quảng cáo của một tài khoản: ngân sách ngày, giá thầu, trạng thái và cờ do văn phòng quản lý.",
        "inputSchema": {"type": "object", "required": ["vai", "tai_khoan"], "properties": {"vai": _VAI, "tai_khoan": _TK}},
    },
    {
        "name": "qc_so_lieu",
        "description": "Số liệu từng quảng cáo theo ngày (chi, hiển thị, bấm, kết quả) kèm tổng và giá mỗi kết quả. Tối đa 31 ngày.",
        "inputSchema": {
            "type": "object",
            "required": ["vai", "tai_khoan", "tu", "den"],
            "properties": {
                "vai": _VAI,
                "tai_khoan": _TK,
                "tu": {"type": "string", "description": "Ngày bắt đầu, dạng YYYY-MM-DD."},
                "den": {"type": "string", "description": "Ngày kết thúc, dạng YYYY-MM-DD, không trước ngày bắt đầu."},
            },
        },
    },
    {
        "name": "qc_de_nghi",
        "description": (
            "Gửi một đề nghị đổi quảng cáo (tat, bat, ngan_sach, gia_thau). Chỉ ghi đề nghị vào sổ, "
            "máy quảng cáo sẽ xét luật và cấp rồi mới làm. Xem lại bằng qc_trang_thai."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["vai", "tai_khoan", "doi_tuong", "loai", "ly_do", "dan_chung"],
            "properties": {
                "vai": _VAI,
                "tai_khoan": _TK,
                "doi_tuong": {"type": "string", "description": "Mã chiến dịch, nhóm hoặc quảng cáo."},
                "loai": {"type": "string", "enum": list(luat.LOAI)},
                "gia_tri_moi": {
                    "type": "integer",
                    "description": "Số mới theo đơn vị nhỏ nhất của tiền tệ (VND: đồng). Bỏ trống với tat và bat.",
                },
                "ly_do": {"type": "string"},
                "dan_chung": {"type": "string", "description": "Số liệu làm căn cứ cho đề nghị."},
            },
        },
    },
    {
        "name": "qc_trang_thai",
        "description": "Xem một đề nghị theo mã, hoặc 20 đề nghị gần nhất của vai kèm cấp hiện tại và tiến độ lên cấp.",
        "inputSchema": {"type": "object", "required": ["vai"], "properties": {"vai": _VAI, "ma": {"type": "string"}}},
    },
    {
        "name": "qc_bao_cao",
        "description": "Báo cáo ngày cho CEO: chi và kết quả theo tiền tệ, việc văn phòng tự làm, việc đang chờ chủ duyệt.",
        "inputSchema": {
            "type": "object",
            "properties": {"ngay": {"type": "string", "description": "YYYY-MM-DD; bỏ trống là hôm nay (giờ Việt Nam)."}},
        },
    },
]

QC_TOOL_NAMES: frozenset[str] = frozenset(t["name"] for t in QC_TOOLS)


def _nen_tang(vai: object) -> str:
    nen = luat.VAI_NEN_TANG.get(vai) if isinstance(vai, str) else None
    if nen is None:
        raise ValueError(f"Vai \"{vai}\" không có phòng quảng cáo.")
    return nen


def _tai_khoan_cua_vai(conn: sqlite3.Connection, vai: object, tai_khoan: object) -> tuple:
    """(ma, tien_te) của tài khoản bật thuộc nền tảng của vai; không thì ValueError."""
    nen = _nen_tang(vai)
    hang = conn.execute(
        "SELECT ma, tien_te FROM qc_tai_khoan WHERE ma = ? AND nen_tang = ? AND bat = 1",
        (str(tai_khoan), nen),
    ).fetchone()
    if hang is None:
        raise ValueError(f"Tài khoản {tai_khoan} không có hoặc không được bật cho vai {vai}.")
    return hang


def _ngay(chuoi: object, ten: str) -> date:
    try:
        return date.fromisoformat(str(chuoi))
    except ValueError:
        raise ValueError(f"Ngày \"{ten}\" phải có dạng YYYY-MM-DD.") from None


def _tai_khoan(conn: sqlite3.Connection, a: dict, now: datetime) -> dict:
    nen = _nen_tang(a.get("vai"))
    ds = []
    for ma, ten, tien_te, loai_kq, gia in conn.execute(
        "SELECT ma, ten, tien_te, loai_ket_qua, gia_muc_tieu FROM qc_tai_khoan "
        "WHERE nen_tang = ? AND bat = 1 ORDER BY ma",
        (nen,),
    ).fetchall():
        tran = conn.execute("SELECT tran_ngay FROM qc_tran WHERE tien_te = ?", (tien_te,)).fetchone()
        tran_ngay = tran[0] if tran else None
        ds.append({
            "ma": ma, "ten": ten, "tien_te": tien_te, "loai_ket_qua": loai_kq, "gia_muc_tieu": gia,
            "gia_muc_tieu_viet": tien.viet(gia, tien_te) if gia is not None else None,
            "tran_ngay": tran_ngay,
            "tran_ngay_viet": tien.viet(tran_ngay, tien_te) if tran_ngay is not None else None,
        })
    return {"tai_khoan": ds}


def _doi_tuong(conn: sqlite3.Connection, a: dict, now: datetime) -> dict:
    ma_tk, _ = _tai_khoan_cua_vai(conn, a.get("vai"), a.get("tai_khoan"))
    ds = [
        {"ma": ma, "cap": c, "cha": cha, "ten": ten, "trang_thai": tt, "ngan_sach_ngay": ns, "gia_thau": gt,
         "quan_ly": so.la_quan_ly(conn, ma), "luc_doc": luc}
        for ma, c, cha, ten, tt, ns, gt, luc in conn.execute(
            "SELECT ma, cap, cha, ten, trang_thai, ngan_sach_ngay, gia_thau, luc_doc FROM qc_doi_tuong "
            "WHERE tai_khoan = ? ORDER BY ma",
            (ma_tk,),
        ).fetchall()
    ]
    return {"tai_khoan": ma_tk, "doi_tuong": ds}


def _so_lieu(conn: sqlite3.Connection, a: dict, now: datetime) -> dict:
    ma_tk, tien_te = _tai_khoan_cua_vai(conn, a.get("vai"), a.get("tai_khoan"))
    tu, den = _ngay(a.get("tu"), "tu"), _ngay(a.get("den"), "den")
    if den < tu:
        raise ValueError("Ngày kết thúc không được trước ngày bắt đầu.")
    if (den - tu).days + 1 > _TOI_DA_NGAY:
        raise ValueError(f"Chỉ xem được tối đa {_TOI_DA_NGAY} ngày mỗi lần.")
    dong = [
        {"ngay": ngay, "doi_tuong": ma, "ten": ten, "chi": chi, "hien_thi": ht, "bam": bam, "ket_qua": kq}
        for ngay, ma, ten, chi, ht, bam, kq in conn.execute(
            "SELECT s.ngay, s.doi_tuong, d.ten, s.chi, s.hien_thi, s.bam, s.ket_qua FROM qc_so_lieu s "
            "JOIN qc_doi_tuong d ON d.ma = s.doi_tuong "
            "WHERE d.tai_khoan = ? AND d.cap = 'quang_cao' AND s.ngay BETWEEN ? AND ? ORDER BY s.ngay, s.doi_tuong",
            (ma_tk, tu.isoformat(), den.isoformat()),
        ).fetchall()
    ]
    chi = sum(int(d["chi"] or 0) for d in dong)
    kq = sum(int(d["ket_qua"] or 0) for d in dong)
    return {
        "tai_khoan": ma_tk, "tien_te": tien_te, "tu": tu.isoformat(), "den": den.isoformat(), "dong": dong,
        "tong": {"chi": chi, "ket_qua": kq, "gia_moi_ket_qua": round(chi / kq) if kq > 0 else None},
    }


def _de_nghi(conn: sqlite3.Connection, a: dict, now: datetime) -> dict:
    ma_tk, _ = _tai_khoan_cua_vai(conn, a.get("vai"), a.get("tai_khoan"))
    dong = de_nghi.tao(
        conn, vai=a["vai"], tai_khoan=ma_tk, doi_tuong=str(a.get("doi_tuong") or ""),
        loai=str(a.get("loai") or ""), gia_tri_moi=a.get("gia_tri_moi"),
        ly_do=str(a.get("ly_do") or ""), dan_chung=str(a.get("dan_chung") or ""), now=now,
    )
    return {"ma": dong["ma"], "trang_thai": "moi", "loi_nhac": _LOI_NHAC}


_COT_DN = "ma, doi_tuong, loai, trang_thai, ket_luan, gia_tri_cu, gia_tri_moi, tien_te, ly_do, luc_tao, het_han"


def _trang_thai(conn: sqlite3.Connection, a: dict, now: datetime) -> dict:
    vai = a.get("vai")
    _nen_tang(vai)
    cot = _COT_DN.split(", ")
    ma = a.get("ma")
    if ma:
        hang = conn.execute(f"SELECT {_COT_DN} FROM qc_de_nghi WHERE ma = ? AND vai = ?", (str(ma), vai)).fetchone()
        if hang is None:
            raise ValueError(f"Em không thấy đề nghị {ma} của vai {vai}.")
        return dict(zip(cot, hang))
    ds = [
        dict(zip(cot, h)) for h in conn.execute(
            f"SELECT {_COT_DN} FROM qc_de_nghi WHERE vai = ? ORDER BY luc_tao DESC, ma DESC LIMIT ?",
            (vai, _SO_DE_NGHI),
        ).fetchall()
    ]
    return {"de_nghi": ds, "cap": cap.cap_hien_tai(conn, vai), "tien_do": cap.tien_do(conn, vai, now)}


def _bao_cao(conn: sqlite3.Connection, a: dict, now: datetime) -> dict:
    if a.get("ngay"):
        return so_lieu.bao_cao_ngay(conn, _ngay(a["ngay"], "ngay"))
    return so_lieu.bao_cao_ngay(conn, now=now)  # hôm nay theo múi giờ của từng tài khoản


_XU_LY = {
    "qc_tai_khoan": _tai_khoan, "qc_doi_tuong": _doi_tuong, "qc_so_lieu": _so_lieu,
    "qc_de_nghi": _de_nghi, "qc_trang_thai": _trang_thai, "qc_bao_cao": _bao_cao,
}


def dispatch_qc_tool(conn: sqlite3.Connection, name: str, args: dict, now: datetime) -> dict:
    """Chạy một công cụ quảng cáo. Tên lạ hoặc đầu vào sai thì ValueError."""
    ham = _XU_LY.get(name)
    if ham is None:
        raise ValueError(f"Không có công cụ quảng cáo tên {name}.")
    so.ensure_schema(conn)  # sổ công ty mới chỉ có bảng của văn phòng: tạo bảng quảng cáo, sổ duyệt
    ensure_so_duyet_schema(conn)
    conn.commit()
    return ham(conn, dict(args or {}), now)
