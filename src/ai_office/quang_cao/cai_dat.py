"""Cài đặt phòng quảng cáo từ web của chủ (21/12/2026): thay cho các lệnh PowerShell của người cài đặt.

Chỉ route có chữ ký của chủ (`quang_cao_routes`, cổng 3100 ký) gọi các hàm ghi ở đây; AI không gọi được (hook chặn
mọi lệnh ghi bảng `qc_`). Mã truy cập chỉ đi một chiều: web gửi lên, kiểm với Meta, mã hoá DPAPI rồi lưu; không có
đường nào đọc ngược mã ra web hay ra nhật ký.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from . import bao_ve, cap, khoa, luat, quyen, tien
from .nen_tang.chung import LoiNenTang
from .nen_tang.meta import META_OFFSET, Meta, _sang_meta, _tu_meta

GOC_META = "https://graph.facebook.com"
VAI_META = "facebook-ads"
LOAI_KET_QUA = ("tin_nhan", "don_hang", "khach_tiem_nang")
KHOA_THU_NGAY = "thu_ngay"
LOI_NHO_CHUAN_BI = (
    "Chủ nhờ chuẩn bị Business cho quảng cáo Facebook. CEO giao nhân sự Quảng cáo Facebook làm theo skill "
    "chuan-bi-business-meta trong 2 giờ tới: tạo ứng dụng loại Business, tạo người dùng hệ thống, giao tài khoản quảng "
    "cáo và Trang, mở sẵn hộp Tạo mã rồi dừng. Trước mỗi lần bấm Tạo phải hỏi chủ trên web. Không bao giờ bấm Tạo mã, "
    "không đọc, không chép mã truy cập: chủ tự tạo và dán ở thẻ Quảng cáo Facebook."
)


def _meta_cua(conn: sqlite3.Connection, tai_khoan: str, goc: str | None = None) -> Meta:
    h = conn.execute(
        "SELECT k.tep_khoa, k.trang_thai FROM qc_tai_khoan t JOIN qc_ket_noi k ON k.id = t.ket_noi_id WHERE t.ma = ?",
        (tai_khoan,),
    ).fetchone()
    if h is None or not h[0]:
        raise ValueError("Tài khoản này chưa gắn với kết nối nào.")
    return Meta(khoa.doc_token(h[0]), goc=goc or GOC_META)


def _tk(conn: sqlite3.Connection, ma: str) -> tuple:
    h = conn.execute("SELECT ma, ten, tien_te, bat, trang_id FROM qc_tai_khoan WHERE ma = ?", (ma,)).fetchone()
    if h is None:
        raise ValueError(f"Không thấy tài khoản quảng cáo {ma}.")
    return h


def ket_noi(conn: sqlite3.Connection, *, slug: str, ten: str, token: str, now: datetime, goc: str | None = None) -> list[dict]:
    """Kiểm mã với Meta, lưu (mã hoá) và thu danh sách tài khoản quảng cáo, để TẮT. Trả danh sách tài khoản."""
    token = (token or "").strip()
    ten = (ten or "").strip()[:60] or "Meta"
    if len(token) < 20 or len(token) > 2048 or any(c.isspace() for c in token):
        raise ValueError("Mã truy cập không đúng dạng. Dán lại nguyên mã vừa tạo trong Business.")
    try:
        ds = Meta(token, goc=goc or GOC_META).tai_khoan()
    except LoiNenTang as e:
        raise ValueError(f"Meta không nhận mã này: {str(e).replace(token, '***')[:300]}") from None
    if not ds:
        raise ValueError("Mã hợp lệ nhưng chưa thấy tài khoản quảng cáo nào. Giao tài khoản cho người dùng hệ thống trước.")
    luc = now.isoformat(timespec="seconds")
    cu = conn.execute("SELECT id FROM qc_ket_noi WHERE nen_tang = 'meta' AND ten = ? ORDER BY id LIMIT 1", (ten,)).fetchone()
    if cu is None:
        kn_id = int(conn.execute(
            "INSERT INTO qc_ket_noi (nen_tang, ten, trang_thai, luc) VALUES ('meta', ?, 'hoat_dong', ?)", (ten, luc)
        ).lastrowid)
    else:
        kn_id = int(cu[0])
    try:
        tep = khoa.luu_token(slug, kn_id, token)  # tên tệp theo công ty: hai công ty không đè chìa khoá nhau
    except Exception as e:  # noqa: BLE001
        conn.rollback()
        raise ValueError(f"Không lưu được chìa khoá an toàn ({type(e).__name__}).") from None
    conn.execute("UPDATE qc_ket_noi SET trang_thai = 'hoat_dong', tep_khoa = ?, luc = ? WHERE id = ?", (tep, luc, kn_id))
    for t in ds:
        conn.execute(
            "INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat, lech_gio_utc) VALUES (?, ?, 'meta', ?, ?, 0, ?) "
            "ON CONFLICT(ma) DO UPDATE SET ket_noi_id = excluded.ket_noi_id, nen_tang = 'meta', ten = excluded.ten, "
            "tien_te = excluded.tien_te, lech_gio_utc = excluded.lech_gio_utc",
            (t.ma, kn_id, t.ten, t.tien_te, t.lech_gio_utc),
        )
    conn.commit()
    cap.khoi_tao(conn, VAI_META, now)
    thu_ngay(conn)
    return [{"ma": t.ma, "ten": t.ten, "tien_te": t.tien_te, "lech_gio_utc": t.lech_gio_utc} for t in ds]



# Mức an toàn đặt sẵn ngay khi nối mã lần đầu, để chủ không phải tự điền mới thử được. Chỉ đặt chỗ còn trống:
# chủ đã đặt gì thì giữ nguyên. Trần chỉ có sẵn cho tiền đã biết mức hợp lý; tiền khác chủ tự đặt.
TRAN_SAN: dict[str, tuple[int, int]] = {"VND": (100_000, 150_000)}
NGHI_SAN = (5, 30)
KHOA_DAT_SAN_TK = "dat_san_tai_khoan"  # bật sẵn tài khoản, chọn sẵn Trang: chỉ một lần, lần nối sau giữ ý chủ


def dat_san_an_toan(conn: sqlite3.Connection, ds: list[dict], goc: str | None = None) -> list[str]:
    """Sau ket_noi: bật Chạy thử nếu chủ chưa từng đặt, đặt trần còn trống, bật tài khoản và chọn Trang khi chỉ có một.

    Trả các câu báo chủ đã đặt sẵn những gì (rỗng nếu không đặt gì). Không bao giờ nâng trần chủ đã đặt.
    """
    da: list[str] = []
    if conn.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = ?", (bao_ve.KHOA_CHAY_THU,)).fetchone() is None:
        bao_ve.dat_chay_thu(conn, True)
        da.append("bật Chạy thử (chưa gửi gì lên Facebook)")
    for tt in sorted({str(t.get("tien_te") or "").upper() for t in ds}):
        if tt not in TRAN_SAN or conn.execute("SELECT 1 FROM qc_tran WHERE tien_te = ?", (tt,)).fetchone():
            continue
        ngay, cung = TRAN_SAN[tt]
        dat_tran(conn, tien_te=tt, tran_ngay=ngay, tran_cung=cung, nghi_min=NGHI_SAN[0], nghi_max=NGHI_SAN[1])
        da.append(f"trần ngày {tien.viet(ngay, tt)}, trần cứng {tien.viet(cung, tt)}, "
                  f"nghỉ {NGHI_SAN[0]}–{NGHI_SAN[1]} giây giữa hai lần sửa")
    da_lam = conn.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = ?", (KHOA_DAT_SAN_TK,)).fetchone()
    if da_lam is None:
        conn.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, 'true')", (KHOA_DAT_SAN_TK,))
        conn.commit()
    if da_lam is None and len(ds) == 1 and conn.execute("SELECT 1 FROM qc_tai_khoan WHERE bat = 1").fetchone() is None:
        ma = str(ds[0]["ma"])
        try:
            bat_tai_khoan(conn, ma, True)
            da.append(f"bật tài khoản {ma}")
        except ValueError:
            pass  # tiền chưa hỗ trợ: để chủ thấy lời báo ở bước 3
        h = conn.execute("SELECT bat, trang_id FROM qc_tai_khoan WHERE ma = ?", (ma,)).fetchone()
        if h and h[0] == 1 and not h[1]:
            try:
                trang = ds_trang(conn, ma, goc)
            except ValueError:
                trang = []  # chưa giao Trang: chủ chọn sau ở bước 3
            if len(trang) == 1:
                chon_trang(conn, ma, trang[0]["ma"], goc)
                da.append(f"chọn Trang {trang[0]['ten']}")
    return da


def bat_tai_khoan(conn: sqlite3.Connection, ma: str, bat: bool) -> None:
    tien_te = (_tk(conn, ma)[2] or "").upper()
    if bat and (tien_te not in tien.SO_MU or tien_te not in META_OFFSET):
        raise ValueError(f"Tài khoản dùng tiền {tien_te or '(chưa rõ)'}, văn phòng chưa hỗ trợ.")
    conn.execute("UPDATE qc_tai_khoan SET bat = ? WHERE ma = ?", (1 if bat else 0, ma))
    conn.commit()


def dat_tran(conn: sqlite3.Connection, *, tien_te: str, tran_ngay: int, tran_cung: int | None = None,
             tran_gia_thau: int | None = None, nghi_min: int = 0, nghi_max: int = 0) -> None:
    tien_te = (tien_te or "").strip().upper()
    if tien_te not in tien.SO_MU:
        raise ValueError(f"Tiền tệ {tien_te or '(trống)'} chưa được hỗ trợ.")
    for ten, so in (("Trần ngày", tran_ngay), ("Trần cứng", tran_cung), ("Trần giá thầu", tran_gia_thau)):
        if so is not None and (not isinstance(so, int) or isinstance(so, bool) or so <= 0):
            raise ValueError(f"{ten} phải là số nguyên lớn hơn 0.")
    cung = tran_cung if tran_cung is not None else tran_ngay
    if cung < tran_ngay:
        raise ValueError("Trần cứng không được nhỏ hơn trần ngày.")
    if not (0 <= int(nghi_min) <= int(nghi_max) <= 120):
        raise ValueError("Khoảng nghỉ giữa hai lần sửa phải từ 0 đến 120 giây, số đầu không lớn hơn số sau.")
    conn.execute(
        "INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung, tran_gia_thau, nghi_min, nghi_max) VALUES (?, ?, ?, ?, ?, ?) "
        "ON CONFLICT(tien_te) DO UPDATE SET tran_ngay = excluded.tran_ngay, tran_cung = excluded.tran_cung, "
        "tran_gia_thau = excluded.tran_gia_thau, nghi_min = excluded.nghi_min, nghi_max = excluded.nghi_max",
        (tien_te, tran_ngay, cung, tran_gia_thau, int(nghi_min), int(nghi_max)),
    )
    conn.commit()


def muc_tieu(conn: sqlite3.Connection, ma: str, loai: str, gia: int) -> None:
    _tk(conn, ma)
    if loai not in LOAI_KET_QUA:
        raise ValueError("Loại kết quả phải là tin_nhan, don_hang hoặc khach_tiem_nang.")
    if not isinstance(gia, int) or isinstance(gia, bool) or gia <= 0:
        raise ValueError("Giá mục tiêu phải là số nguyên lớn hơn 0.")
    conn.execute("UPDATE qc_tai_khoan SET loai_ket_qua = ?, gia_muc_tieu = ? WHERE ma = ?", (loai, gia, ma))
    conn.commit()


def ds_trang(conn: sqlite3.Connection, ma: str, goc: str | None = None) -> list[dict]:
    _tk(conn, ma)
    try:
        return [{"ma": m, "ten": t} for m, t in _meta_cua(conn, ma, goc).trang()]
    except LoiNenTang as e:
        raise ValueError(f"Chưa đọc được Trang ({e.loai}). Giao Trang cho người dùng hệ thống trong Business.") from None


def chon_trang(conn: sqlite3.Connection, ma: str, trang: str, goc: str | None = None) -> None:
    ten = {t["ma"]: t["ten"] for t in ds_trang(conn, ma, goc)}
    if trang not in ten:
        raise ValueError("Không thấy Trang này trong danh sách Trang được giao.")
    conn.execute("UPDATE qc_tai_khoan SET trang_id = ?, trang_ten = ? WHERE ma = ?", (trang, ten[trang], ma))
    conn.commit()


def giao(conn: sqlite3.Connection, ma: str, chien_dich: list[str], bo_giao: list[str] | None = None) -> int:
    _tk(conn, ma)
    for c in [*chien_dich, *(bo_giao or [])]:
        h = conn.execute("SELECT tai_khoan, cap FROM qc_doi_tuong WHERE ma = ?", (c,)).fetchone()
        if h is None or h[0] != ma or h[1] != "chien_dich":
            raise ValueError(f"Không thấy chiến dịch {c} trong tài khoản này.")
        if c in chien_dich and conn.execute(
            "SELECT 1 FROM qc_doi_tuong WHERE (ma = ? OR cha = ?) AND ngan_sach_tron_doi > 0 LIMIT 1", (c, c)
        ).fetchone():
            raise ValueError(f"Chiến dịch {c} dùng ngân sách trọn đời; đổi sang ngân sách ngày rồi giao.")
    for c in chien_dich:
        conn.execute("UPDATE qc_doi_tuong SET quan_ly = 1 WHERE ma = ?", (c,))
    for c in bo_giao or []:
        conn.execute("UPDATE qc_doi_tuong SET quan_ly = 0 WHERE ma = ?", (c,))
    conn.commit()
    return len(chien_dich)


def gioi_han_chi(conn: sqlite3.Connection, ma: str, goc: str | None = None) -> dict:
    """Giới hạn chi tiêu của tài khoản trên Meta (trần cuối cùng, kể cả khi văn phòng lỗi) và số đã chi."""
    tien_te = (_tk(conn, ma)[2] or "").upper()
    m = _meta_cua(conn, ma, goc)
    try:
        h = m._goi("GET", m._act(ma), {"fields": "spend_cap,amount_spent,currency"})
    except LoiNenTang as e:
        raise ValueError(f"Chưa đọc được giới hạn chi ({e.loai}).") from None
    cap_so = _tu_meta(h.get("spend_cap"), tien_te)
    return {"gioi_han": cap_so if cap_so else None, "da_chi": _tu_meta(h.get("amount_spent"), tien_te) or 0,
            "tien_te": tien_te}


def dat_gioi_han_chi(conn: sqlite3.Connection, ma: str, so: int, goc: str | None = None) -> dict:
    tien_te = (_tk(conn, ma)[2] or "").upper()
    if not isinstance(so, int) or isinstance(so, bool) or so <= 0:
        raise ValueError("Giới hạn chi phải là số nguyên lớn hơn 0.")
    m = _meta_cua(conn, ma, goc)
    try:
        m._goi("POST", m._act(ma), {"spend_cap": str(_sang_meta(so, tien_te))})
    except LoiNenTang as e:
        raise ValueError(f"Meta không nhận giới hạn chi: {str(e)[:200]}") from None
    return gioi_han_chi(conn, ma, goc)


KHOA_CHUAN_BI = "chuan_bi_business_den"
GIO_CHUAN_BI = 2


def cho_phep_chuan_bi(conn: sqlite3.Connection, now: datetime) -> str:
    """Chủ cho vai Quảng cáo Facebook bấm, gõ trên Chrome trong Business suốt 2 giờ (hook đọc khoá này)."""
    from datetime import timedelta

    den = (now + timedelta(hours=GIO_CHUAN_BI)).isoformat(timespec="seconds")
    conn.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?) "
                 "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri", (KHOA_CHUAN_BI, den))
    conn.commit()
    return den


def thu_ngay(conn: sqlite3.Connection) -> None:
    """Nhờ máy quảng cáo thu số và danh sách chiến dịch ở vòng kế tiếp (không chờ hết giờ)."""
    conn.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, 'true') "
                 "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri", (KHOA_THU_NGAY,))
    conn.commit()


def trang_thai(conn: sqlite3.Connection, now: datetime) -> dict[str, Any]:
    """Mọi thứ thẻ cài đặt cần để vẽ 5 bước. Không chứa mã truy cập."""
    ket_noi_ds = [
        {"id": i, "ten": t, "trang_thai": tt, "luc": luc}
        for i, t, tt, luc in conn.execute("SELECT id, ten, trang_thai, luc FROM qc_ket_noi WHERE nen_tang = 'meta' ORDER BY id")
    ]
    tk_ds = []
    for ma, ten, tien_te, bat, trang_id, trang_ten, loai, gia, lech in conn.execute(
        "SELECT ma, ten, tien_te, bat, trang_id, trang_ten, loai_ket_qua, gia_muc_tieu, lech_gio_utc FROM qc_tai_khoan "
        "WHERE nen_tang = 'meta' ORDER BY ma"
    ).fetchall():
        cd = [
            {"ma": m, "ten": t, "trang_thai": tt, "ngan_sach_ngay": ns, "quan_ly": bool(ql)}
            for m, t, tt, ns, ql in conn.execute(
                "SELECT ma, ten, trang_thai, ngan_sach_ngay, quan_ly FROM qc_doi_tuong WHERE tai_khoan = ? "
                "AND cap = 'chien_dich' AND trang_thai NOT IN ('KHONG_CON', 'DELETED', 'ARCHIVED') ORDER BY ten", (ma,)
            )
        ]
        tk_ds.append({
            "ma": ma, "ten": ten, "tien_te": tien_te, "bat": bool(bat), "trang": {"ma": trang_id, "ten": trang_ten},
            "muc_tieu": {"loai": loai, "gia": gia}, "lech_gio_utc": lech, "chien_dich": cd,
            "quyen": {v: sorted(quyen.quyen_cua(conn, v, ma)) for v in luat.VAI_NEN_TANG},
        })
    tran = [
        {"tien_te": t, "tran_ngay": n, "tran_cung": c, "tran_gia_thau": g, "nghi_min": a or 0, "nghi_max": b or 0}
        for t, n, c, g, a, b in conn.execute(
            "SELECT tien_te, tran_ngay, tran_cung, tran_gia_thau, nghi_min, nghi_max FROM qc_tran ORDER BY tien_te")
    ]
    vai = conn.execute("SELECT active FROM office_roster WHERE slug = ?", (VAI_META,)).fetchone() if conn.execute(
        "SELECT 1 FROM sqlite_master WHERE name = 'office_roster'").fetchone() else None
    return {
        "ket_noi": ket_noi_ds, "tai_khoan": tk_ds, "tran": tran, "chay_thu": bao_ve.chay_thu(conn),
        "cap": cap.cap_hien_tai(conn, VAI_META), "vai_bat": bool(vai and vai[0]),
        "quyen_co": list(quyen.QUYEN), "ten_quyen": quyen.TEN_QUYEN,
        "buoc": {
            "ket_noi": any(k["trang_thai"] == "hoat_dong" for k in ket_noi_ds),
            "tai_khoan": any(t["bat"] for t in tk_ds),
            "tran": any(r["tran_ngay"] for r in tran),
            "giao": any(c["quan_ly"] for t in tk_ds for c in t["chien_dich"]) or any(t["trang"]["ma"] for t in tk_ds),
            "vai": bool(vai and vai[0]),
        },
        "luc": now.isoformat(timespec="seconds"),
    }
