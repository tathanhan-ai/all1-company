"""Vòng đời đề nghị của phòng quảng cáo: tạo, quyết, hỏi chủ, thực hiện lời duyệt của chủ.

Trạng thái đề nghị: moi → (tu_lam | cho_chu | tu_choi); cho_chu → (het_han | tu_choi | da_lam | huy | ...).
`thuc_hien` là nơi duy nhất đặt trạng thái cuối khi gửi lên nền tảng; lỗi tạm thời để nguyên trạng thái.

Lời duyệt của chủ chỉ có giá trị với đúng `ma_bam` của đề nghị, chỉ khi đã qua 10 giây hoàn tác, chưa quá hạn
24 giờ, và vẫn phải qua `luat.quyet(chu_da_duyet=True)` (trần tiền, quản lý, dừng khẩn cấp vẫn chặn).
"""

from __future__ import annotations

import hashlib
import logging
import sqlite3
from collections.abc import Callable
from datetime import datetime, timedelta

from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import enqueue_web_instruction
from ai_office.so_duyet import record, trang_thai_bai

from . import cap, luat, so, tien
from .nen_tang.chung import NenTang
from .thuc_hien import thuc_hien

_LOG = logging.getLogger(__name__)
HAN_GIO = 24
GIAY_HOAN_TAC = 10
_CAU_DUYET = "Anh/chị bấm Duyệt trên trang Cần duyệt hoặc Telegram"
_COT = (
    "ma, vai, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, tien_te, ly_do, dan_chung, ma_bam, "
    "trang_thai, ket_luan, cha, luc_tao, het_han"
)
_TRANG_THAI_TAO = ("moi", "tu_lam", "cho_chu")


def _gio(t: datetime) -> datetime:
    return t.replace(tzinfo=VN_TZ) if t.tzinfo is None else t


def _iso(t: datetime) -> str:
    return _gio(t).isoformat(timespec="seconds")


def _doc_gio(chuoi: object) -> datetime | None:
    if not chuoi:
        return None
    try:
        return _gio(datetime.fromisoformat(str(chuoi)))
    except ValueError:
        return None


def _la_so_duong(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


def _ma_bam(tai_khoan: str, doi_tuong: str, loai: str, cu: int | None, moi: int | None) -> str:
    return hashlib.sha256(f"{tai_khoan}|{doi_tuong}|{loai}|{cu}|{moi}".encode()).hexdigest()


def _gia_tri_cu(loai: str, trang_thai: str | None, ngan_sach: int | None, gia_thau: int | None) -> int | None:
    if loai in ("tat", "bat"):
        return 1 if trang_thai == "ACTIVE" else 0
    return ngan_sach if loai == "ngan_sach" else gia_thau


def _doi_tuong_cua(conn: sqlite3.Connection, tai_khoan: str, doi_tuong: str) -> tuple:
    """(trang_thai, ngan_sach_ngay, gia_thau, tien_te) của đối tượng thuộc `tai_khoan`; không có thì ValueError."""
    tk = conn.execute("SELECT tien_te FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
    if tk is None:
        raise ValueError(f"Em không tìm thấy tài khoản quảng cáo {tai_khoan} trong sổ.")
    dt = conn.execute(
        "SELECT tai_khoan, trang_thai, ngan_sach_ngay, gia_thau FROM qc_doi_tuong WHERE ma = ?", (doi_tuong,)
    ).fetchone()
    if dt is None:
        raise ValueError(f"Em không tìm thấy {doi_tuong} trong sổ quảng cáo.")
    if dt[0] != tai_khoan:
        raise ValueError(f"{doi_tuong} không thuộc tài khoản {tai_khoan}.")
    return dt[1], dt[2], dt[3], tk[0] or ""


def _kiem_so_moi(loai: str, gia_tri_moi: object) -> int | None:
    if loai not in luat.LOAI:
        raise ValueError(f"Em chưa làm được loại việc \"{loai}\".")
    if loai == "tat":
        return 0
    if loai == "bat":
        return 1
    if not _la_so_duong(gia_tri_moi):
        raise ValueError("Số mới phải là số nguyên lớn hơn 0.")
    return int(gia_tri_moi)  # type: ignore[arg-type]


def _hang_thanh_dict(hang: tuple) -> dict:
    return dict(zip(_COT.split(", "), hang))


def tao(
    conn: sqlite3.Connection,
    *,
    vai: str,
    tai_khoan: str,
    doi_tuong: str,
    loai: str,
    gia_tri_moi: int | None,
    ly_do: str,
    dan_chung: str,
    now: datetime,
    trang_thai: str = "moi",
    cha: str | None = None,
) -> dict:
    """Lưu một đề nghị mới. Số cũ và tiền tệ lấy từ sổ. Đầu vào sai thì ValueError với lời tiếng Việt."""
    if trang_thai not in _TRANG_THAI_TAO:
        raise ValueError(f"Trạng thái tạo không hợp lệ: {trang_thai}")
    now = _gio(now)
    moi = _kiem_so_moi(loai, gia_tri_moi)
    tt_dt, ngan_sach, gia_thau, tien_te = _doi_tuong_cua(conn, tai_khoan, doi_tuong)
    cu = _gia_tri_cu(loai, tt_dt, ngan_sach, gia_thau)
    moc = now - timedelta(hours=HAN_GIO)
    # Chỉ đề nghị của vai (trang_thai "moi") bị chặn khi y hệt; cầu chì, "Tắt hết" và "Sửa số" thì không.
    cu_da_tu_choi = conn.execute(
        "SELECT luc_tao FROM qc_de_nghi WHERE tai_khoan = ? AND doi_tuong = ? AND loai = ? AND gia_tri_moi IS ? "
        "AND trang_thai = 'tu_choi'",
        (tai_khoan, doi_tuong, loai, moi),
    ).fetchall() if trang_thai == "moi" else []
    for (luc,) in cu_da_tu_choi:
        t = _doc_gio(luc)
        if t is None or t >= moc:
            raise ValueError("Đề nghị y hệt vừa bị từ chối trong 24 giờ qua, em không gửi lại.")
    ngay = now.astimezone(VN_TZ).strftime("%Y%m%d")
    tien_to = f"QC-{ngay}-"
    so_cuoi = 0
    for (m,) in conn.execute("SELECT ma FROM qc_de_nghi WHERE ma LIKE ?", (tien_to + "%",)).fetchall():
        phan = m[len(tien_to):]
        if phan.isdigit():
            so_cuoi = max(so_cuoi, int(phan))
    ma = f"{tien_to}{so_cuoi + 1:03d}"
    hang = (
        ma, vai, tai_khoan, doi_tuong, loai, cu, moi, tien_te, ly_do, dan_chung,
        _ma_bam(tai_khoan, doi_tuong, loai, cu, moi), trang_thai, None, cha, _iso(now),
        _iso(now + timedelta(hours=HAN_GIO)),
    )
    conn.execute(f"INSERT INTO qc_de_nghi ({_COT}) VALUES ({','.join('?' * 16)})", hang)
    conn.commit()
    return _hang_thanh_dict(hang)


def doc(conn: sqlite3.Connection, ma: str) -> luat.DeNghi:
    h = conn.execute(
        "SELECT ma, vai, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, tien_te, ly_do, dan_chung "
        "FROM qc_de_nghi WHERE ma = ?",
        (ma,),
    ).fetchone()
    if h is None:
        raise KeyError(ma)
    return luat.DeNghi(h[0], h[1], h[2], h[3], h[4], h[5], h[6], h[7] or "", h[8] or "", h[9] or "")


def _dat(conn: sqlite3.Connection, ma: str, trang_thai: str, ket_luan: str | None) -> None:
    conn.execute("UPDATE qc_de_nghi SET trang_thai = ?, ket_luan = ? WHERE ma = ?", (trang_thai, ket_luan, ma))
    conn.commit()


def mo_ta(conn: sqlite3.Connection, ma: str) -> str:
    """Việc của đề nghị bằng lời thường, ví dụ: tắt "Nhóm 1" / đổi ngân sách ngày của "Nhóm 1": 300.000đ → 360.000đ."""
    dn = doc(conn, ma)
    ten = conn.execute("SELECT ten FROM qc_doi_tuong WHERE ma = ?", (dn.doi_tuong,)).fetchone()
    ten = (ten[0] if ten and ten[0] else dn.doi_tuong)
    if dn.loai == "tat":
        return f'tắt "{ten}"'
    if dn.loai == "bat":
        return f'bật lại "{ten}"'
    cu = tien.viet(dn.gia_tri_cu, dn.tien_te) if isinstance(dn.gia_tri_cu, int) else "chưa rõ"
    moi = tien.viet(dn.gia_tri_moi, dn.tien_te) if isinstance(dn.gia_tri_moi, int) else "chưa rõ"
    ten_viec = "ngân sách ngày" if dn.loai == "ngan_sach" else "giá thầu"
    return f'đổi {ten_viec} của "{ten}": {cu} → {moi}'


def _loi_cho_chu(conn: sqlite3.Connection, dn: luat.DeNghi) -> str:
    return f"Em xin anh/chị duyệt việc này: {mo_ta(conn, dn.ma)}. Lý do: {dn.ly_do}. {_CAU_DUYET}."


def xu_ly_moi(conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], now: datetime) -> list[str]:
    """Quyết mọi đề nghị `moi`. Trả mã các đề nghị đã xử lý.

    Đang dừng khẩn cấp thì phòng chỉ còn đề nghị (spec 5.3): đề nghị `moi` để nguyên, không quyết, không từ chối
    (nên không bị khoá trùng 24 giờ), chỉ hết hạn khi quá 24 giờ.
    """
    now = _gio(now)
    xong: list[str] = []
    dang_dung = luat.dang_dung_khan_cap(conn)
    ds = conn.execute("SELECT ma, het_han FROM qc_de_nghi WHERE trang_thai = 'moi' ORDER BY luc_tao, ma").fetchall()
    for ma, het_han in ds:
        han = _doc_gio(het_han)
        if han is not None and now > han:
            _dat(conn, ma, "het_han", "Đề nghị đã quá 24 giờ nên em không làm nữa.")
            xong.append(ma)
            continue
        if dang_dung:
            continue
        # Đã gửi hoặc chưa rõ kết quả thì `doi_soat` lo; không hỏi chủ về việc đã gửi đi.
        if conn.execute(
            "SELECT 1 FROM qc_so_thao_tac WHERE de_nghi = ? AND trang_thai IN ('da_gui', 'khong_ro') LIMIT 1", (ma,)
        ).fetchone():
            continue
        loi = conn.execute(
            "SELECT trang_thai, luc FROM qc_so_thao_tac WHERE de_nghi = ? ORDER BY id DESC LIMIT 1", (ma,)
        ).fetchone()
        if loi and loi[0] == "loi":
            t = _doc_gio(loi[1])
            if t is None or now - t < timedelta(seconds=60):
                continue  # lùi một nhịp sau lỗi tạm thời
        dn = doc(conn, ma)
        kl = luat.quyet(conn, dn, cap.cap_hien_tai(conn, dn.vai), now)
        if kl.ket_qua == "tu_lam":
            if not _ket_noi_hoat_dong(conn, dn.tai_khoan):
                continue  # kết nối hỏng: giữ nguyên, không chặn đề nghị khác
            try:
                thuc_hien(conn, nen_tang_cua(dn.tai_khoan), ma, nguon="tu_lam", now=now)
            except Exception as e:  # noqa: BLE001 - một đề nghị lỗi không chặn các đề nghị khác
                _LOG.warning("Đề nghị %s lỗi: %s", ma, type(e).__name__)
                continue
        elif kl.ket_qua == "hoi_chu":
            _dat(conn, ma, "cho_chu", kl.ly_do)
            enqueue_web_instruction(conn, _loi_cho_chu(conn, dn), kind="duyet", meta={"qc_de_nghi": ma})
        else:
            _dat(conn, ma, "tu_choi", kl.ly_do)
        xong.append(ma)
    return xong


def _ket_noi_hoat_dong(conn: sqlite3.Connection, tai_khoan: str) -> bool:
    """Kết nối của tài khoản có đang 'hoat_dong' không (không có dòng kết nối thì coi như có, như trước)."""
    h = conn.execute(
        "SELECT k.trang_thai FROM qc_tai_khoan t JOIN qc_ket_noi k ON k.id = t.ket_noi_id WHERE t.ma = ?",
        (tai_khoan,),
    ).fetchone()
    return h is None or h[0] == "hoat_dong"


def _lan_dong_y_cuoi(conn: sqlite3.Connection, ma: str, ma_bam: str) -> datetime | None:
    h = conn.execute(
        "SELECT luc FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? AND hanh_dong = 'dong_y' "
        "ORDER BY id DESC LIMIT 1",
        (ma, ma_bam),
    ).fetchone()
    return _doc_gio(h[0]) if h else None


def xu_ly_duyet(conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], now: datetime) -> list[str]:
    """Xử lý các đề nghị `cho_chu`: hết hạn, chủ bỏ, hoặc chủ đồng ý đã qua 10 giây thì làm."""
    now = _gio(now)
    xong: list[str] = []
    ds = conn.execute("SELECT ma, ma_bam, het_han FROM qc_de_nghi WHERE trang_thai = 'cho_chu' ORDER BY luc_tao, ma")
    for ma, ma_bam, het_han in ds.fetchall():
        han = _doc_gio(het_han)
        if han is not None and now > han:
            _dat(conn, ma, "het_han", "Đề nghị đã quá 24 giờ nên em không làm nữa.")
            xong.append(ma)
            continue
        tt = trang_thai_bai(conn, ma, ma_bam or "")
        if tt == "bo":
            _dat(conn, ma, "tu_choi", "Anh/chị đã bỏ đề nghị này")
            xong.append(ma)
            continue
        if tt != "dong_y":
            continue
        luc = _lan_dong_y_cuoi(conn, ma, ma_bam or "")
        if luc is None or now - luc <= timedelta(seconds=GIAY_HOAN_TAC):
            continue
        dn = doc(conn, ma)
        if not _ket_noi_hoat_dong(conn, dn.tai_khoan):
            continue  # kết nối hỏng: giữ nguyên, không chặn đề nghị khác
        try:
            kl = luat.quyet(conn, dn, cap.cap_hien_tai(conn, dn.vai), now, chu_da_duyet=True)
            if kl.ket_qua == "tu_choi":
                _dat(conn, ma, "tu_choi", kl.ly_do)
            else:
                # "Tắt hết" của chủ không phải việc văn phòng tự tắt: nguồn riêng để Lv.4 không tự bật lại.
                nguon = "chu_tat_het" if dn.vai == "chu" else "chu_duyet"
                thuc_hien(conn, nen_tang_cua(dn.tai_khoan), ma, nguon=nguon, now=now)
            if dn.vai in luat.VAI_NEN_TANG:  # việc của chủ ("chu") không có cấp để lên
                cap.tu_len_cap(conn, dn.vai, now)
        except Exception as e:  # noqa: BLE001 - một đề nghị lỗi không chặn các đề nghị khác
            _LOG.warning("Đề nghị %s lỗi: %s", ma, type(e).__name__)
            continue
        xong.append(ma)
    return xong


def sua_so(conn: sqlite3.Connection, ma: str, gia_tri_moi: int, *, nguon: str, now: datetime) -> str:
    """Chủ sửa số của đề nghị đang chờ: tạo đề nghị con đã được chủ đồng ý, huỷ đề nghị cha. Trả mã con."""
    h = conn.execute(
        "SELECT vai, tai_khoan, doi_tuong, loai, trang_thai, dan_chung, ma_bam FROM qc_de_nghi WHERE ma = ?", (ma,)
    ).fetchone()
    if h is None:
        raise ValueError("Em không tìm thấy đề nghị này.")
    vai, tai_khoan, doi_tuong, loai, trang_thai, dan_chung, ma_bam_cha = h
    if trang_thai != "cho_chu" or loai not in ("ngan_sach", "gia_thau"):
        raise ValueError("Chỉ sửa được số của đề nghị đổi ngân sách hoặc giá thầu đang chờ anh/chị duyệt.")
    if not _la_so_duong(gia_tri_moi):
        raise ValueError("Số mới phải là số nguyên lớn hơn 0.")
    tt_dt, ngan_sach, gia_thau, tien_te = _doi_tuong_cua(conn, tai_khoan, doi_tuong)
    thu = luat.DeNghi(
        "", vai, tai_khoan, doi_tuong, loai, _gia_tri_cu(loai, tt_dt, ngan_sach, gia_thau), gia_tri_moi,
        tien_te, "Chủ sửa số", dan_chung or "",
    )
    kl = luat.quyet(conn, thu, 5, now, chu_da_duyet=True)
    if kl.ket_qua == "tu_choi":
        raise ValueError(kl.ly_do)
    con = tao(
        conn, vai=vai, tai_khoan=tai_khoan, doi_tuong=doi_tuong, loai=loai, gia_tri_moi=gia_tri_moi,
        ly_do="Chủ sửa số", dan_chung=dan_chung or "", now=now, trang_thai="cho_chu", cha=ma,
    )
    record(conn, ma_bai=con["ma"], ma_bam=con["ma_bam"], hanh_dong="dong_y", ghi_chu="Chủ sửa số", nguon=nguon, now=now)
    # Đề nghị cha bị sửa: ghi "sua" để chuỗi duyệt không sửa của vai về 0.
    record(conn, ma_bai=ma, ma_bam=ma_bam_cha or "", hanh_dong="sua", nguon=nguon, now=now)
    _dat(conn, ma, "huy", f"Chủ sửa số thành {tien.viet(gia_tri_moi, tien_te)}")
    return con["ma"]
