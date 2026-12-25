"""Quyết định cũ của chủ thành trí nhớ, chủ xác nhận bằng số (`ai_office.quyet_dinh_cu`, docs/36 mục 8).

Trước bản 5.3.84 điều chủ chốt nằm trong tệp `quyet-dinh/*.md` do CEO viết, trí nhớ không tra tới: một khách có 17 tệp, All1 có 6. Máy
không tự đọc hiểu được các tệp đó, và chép thẳng thành "chủ đã duyệt" thì không đúng: trong đó có cả điều AI tự quyết. Nên:

1. Lượt soát đêm báo CEO còn mấy tệp (`tri_nho_dem`).
2. CEO đọc tệp, gọi `ghi_loi_chu(tu_tep=…)` với từng điều còn dùng, hoặc `khong_can=true` cho tệp hết hiệu lực hay do AI tự quyết.
3. Điều đó hiện trong `viec_cho_chu` là "Xác nhận điều đã chốt"; chủ nhắn "duyệt 2" thì mới thành trí nhớ đã duyệt, mang ngày cũ.
"""
from __future__ import annotations

import datetime as dt
import re
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import loi_chu
from .loi_chu import LoiGhi, _gon
from .text_vn import nfc, slugify_vn

if TYPE_CHECKING:
    from .memory_store import OfficeMemoryStore

_SCHEMA = """
CREATE TABLE IF NOT EXISTS quyet_dinh_cu (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    tep TEXT NOT NULL,
    chu_de TEXT NOT NULL DEFAULT '',
    noi_dung TEXT NOT NULL DEFAULT '',
    nhom TEXT NOT NULL DEFAULT 'khac',
    pham_vi TEXT NOT NULL DEFAULT 'chung',
    ap_dung_cho TEXT NOT NULL DEFAULT '',
    trang_thai TEXT NOT NULL DEFAULT 'cho_chu',
    ma_qd TEXT NOT NULL DEFAULT '',
    luc TEXT NOT NULL
);
"""
_NGAY_RE = re.compile(r"(?<!\d)(20\d{2})-(\d{2})-(\d{2})(?!\d)|(?<!\d)(\d{2})(\d{2})(\d{2})(?=-)")


def ensure_schema(conn: sqlite3.Connection) -> None:
    loi_chu.ensure_schema(conn)
    conn.executescript(_SCHEMA)


def con_lai(conn: sqlite3.Connection, root: Path) -> list[str]:
    """Các tệp trong `quyet-dinh/` không do `ghi_loi_chu` sinh ra và chưa ai xử lý."""
    ensure_schema(conn)
    roi = {str(r[0]) for r in conn.execute("SELECT tep FROM loi_chu UNION SELECT tep FROM quyet_dinh_cu")}
    ds = sorted((Path(root) / "quyet-dinh").glob("*.md"))
    return [r for p in ds if (r := f"quyet-dinh/{nfc(p.name)}") not in roi and not p.name.startswith(("_", "README"))]


def _ngay(tep: str) -> dt.datetime:
    """Ngày của quyết định theo tên tệp; không có thì là hôm nay."""
    m = _NGAY_RE.search(Path(tep).name)
    try:
        if m and m[1]:
            return dt.datetime(int(m[1]), int(m[2]), int(m[3]), 12, tzinfo=loi_chu._GIO_VN)
        if m:
            return dt.datetime(2000 + int(m[4]), int(m[5]), int(m[6]), 12, tzinfo=loi_chu._GIO_VN)
    except ValueError:
        pass
    return dt.datetime.now(loi_chu._GIO_VN)


def _doc_tep(root: Path, tep: str) -> tuple[str, str]:
    rel = nfc(str(tep or "")).strip().replace("\\", "/")
    if not re.fullmatch(r"quyet-dinh/[^/]+\.md", rel) or not (Path(root) / rel).is_file():
        raise LoiGhi("tu_tep phải là một tệp trong quyet-dinh/, ví dụ quyet-dinh/2026-12-10-ten-shop.md.")
    return rel, nfc((Path(root) / rel).read_text(encoding="utf-8-sig"))


def _cung_chuyen(conn: sqlite3.Connection, khoa: str) -> sqlite3.Row | None:
    return next(iter(loi_chu._dong(conn, "khoa = ? AND hieu_luc = 1", (khoa,))), None)


def de_nghi(store: "OfficeMemoryStore", args: Mapping[str, Any], *, now: dt.datetime | None = None) -> dict[str, Any]:
    """`ghi_loi_chu(tu_tep=…)`: đưa một điều trong tệp cũ vào danh sách chờ chủ xác nhận, hoặc đánh dấu tệp không cần."""
    conn, root = store.conn, Path(store.office_root)
    ensure_schema(conn)
    tep, chu = _doc_tep(root, str(args.get("tu_tep") or ""))
    luc = (now or dt.datetime.now(dt.timezone.utc)).isoformat(timespec="seconds")
    if args.get("khong_can"):
        conn.execute("INSERT INTO quyet_dinh_cu (tep, trang_thai, luc) VALUES (?, 'khong_can', ?)", (tep, luc))
        conn.commit()
        return {"ok": True, "con_lai": con_lai(conn, root)[:5], "nhac": "Đã đánh dấu tệp này không cần đưa vào trí nhớ."}
    chu_de, noi_dung, ap_dung_cho = _gon(args.get("chu_de")), _gon(args.get("noi_dung")), _gon(args.get("ap_dung_cho"))
    nhom, pham_vi = str(args.get("nhom") or "khac"), str(args.get("pham_vi") or loi_chu.CHUNG)
    if not 3 <= len(chu_de) <= 80 or not 10 <= len(noi_dung) <= loi_chu.DAI_NOI_DUNG:
        raise LoiGhi(f"Cần chu_de (3 đến 80 ký tự) và noi_dung (10 đến {loi_chu.DAI_NOI_DUNG} ký tự): đúng một điều chủ đã chốt trong tệp.")
    if nhom not in loi_chu.NHOM or pham_vi not in (loi_chu.CHUNG, loi_chu.RIENG) or (pham_vi == loi_chu.RIENG and len(ap_dung_cho) < 3):
        raise LoiGhi(f"nhom chỉ nhận {', '.join(loi_chu.NHOM)}; pham_vi rieng thì phải có ap_dung_cho.")
    if la := loi_chu._so_la(noi_dung, chu):
        raise LoiGhi(f"Số {', '.join(la)} không có trong {tep}. Chép đúng số trong tệp.")
    moi = _cung_chuyen(conn, slugify_vn(chu_de)) if pham_vi == loi_chu.CHUNG else None
    if moi is not None and str(moi["luc"])[:10] >= _ngay(tep).date().isoformat():
        raise LoiGhi(f"Chủ đã chốt điều mới hơn về chuyện này: {moi['ma']} “{moi['noi_dung']}”. Bỏ điều cũ; tệp không còn gì dùng thì gọi lại với khong_can=true.")
    conn.execute(
        "INSERT INTO quyet_dinh_cu (tep, chu_de, noi_dung, nhom, pham_vi, ap_dung_cho, luc) VALUES (?, ?, ?, ?, ?, ?, ?)",
        (tep, chu_de, noi_dung, nhom, pham_vi, ap_dung_cho, luc),
    )
    conn.commit()
    return {
        "ok": True, "con_lai": con_lai(conn, root)[:5],
        "nhac": "Đã đưa vào danh sách chờ chủ xác nhận (viec_cho_chu). Tệp còn điều khác thì gọi tiếp với cùng tu_tep. Chưa phải trí nhớ đã duyệt.",
    }


def cho_chu(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    """[(mã, câu cho chủ)] các điều chờ chủ xác nhận."""
    ensure_schema(conn)
    return [
        (str(r[0]), f"{r[1]}: {r[2]}" + (f" (chỉ cho {r[4]})" if r[4] else "") + f" (ngày {_ngay(r[3]):%d/%m})")
        for r in conn.execute("SELECT id, chu_de, noi_dung, tep, ap_dung_cho FROM quyet_dinh_cu WHERE trang_thai = 'cho_chu' ORDER BY tep, id")
    ]


def quyet(store: "OfficeMemoryStore", ma: str, dong_y: bool, *, now: dt.datetime | None = None) -> str:
    """Chủ vừa trả lời bằng số. Đồng ý thì thành trí nhớ đã duyệt, mang ngày của tệp cũ."""
    conn = store.conn
    ensure_schema(conn)
    r = conn.execute(
        "SELECT tep, chu_de, noi_dung, nhom, pham_vi, ap_dung_cho FROM quyet_dinh_cu WHERE id = ? AND trang_thai = 'cho_chu'", (int(ma),)
    ).fetchone()
    if r is None:
        raise LoiGhi("điều này đã được quyết rồi")
    tep, chu_de, noi_dung, nhom, pham_vi, ap_dung_cho = map(str, tuple(r))
    if not dong_y:
        conn.execute("UPDATE quyet_dinh_cu SET trang_thai = 'bo' WHERE id = ?", (int(ma),))
        conn.commit()
        return f"Đã bỏ điều “{chu_de}”, không đưa vào trí nhớ."
    nay = (now or dt.datetime.now(dt.timezone.utc)).astimezone(loi_chu._GIO_VN)
    cu = _cung_chuyen(conn, slugify_vn(chu_de)) if pham_vi == loi_chu.CHUNG else None
    if cu is not None and str(cu["luc"])[:10] >= _ngay(tep).date().isoformat():
        conn.execute("UPDATE quyet_dinh_cu SET trang_thai = 'bo' WHERE id = ?", (int(ma),))
        conn.commit()
        return f"Không ghi điều “{chu_de}”: chủ đã chốt điều mới hơn ({cu['ma']})."
    kq = loi_chu.ghi(
        store, trich=f"đồng ý khi CEO đọc lại ngày {nay:%d/%m/%Y}", chu_noi=noi_dung, nguon=f"xac_nhan:{tep}"[:120], chu_de=chu_de,
        noi_dung=noi_dung, ghi_them=f"Chép từ {tep}.", nhom=nhom, pham_vi=pham_vi, ap_dung_cho=ap_dung_cho, chuyen_khac=True, now=_ngay(tep),
    )
    conn.execute("UPDATE loi_chu SET da_doc_lai = 1 WHERE ma = ?", (kq["ma"],))  # chủ vừa đọc và đồng ý
    conn.execute("UPDATE quyet_dinh_cu SET trang_thai = 'da_ghi', ma_qd = ? WHERE id = ?", (kq["ma"], int(ma)))
    conn.commit()
    return f"Đã nhớ “{chu_de}” ({kq['ma']})."
