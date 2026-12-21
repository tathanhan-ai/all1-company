"""Vòng đời đề nghị của phòng quảng cáo: tạo, quyết, hỏi chủ, thực hiện lời duyệt của chủ.

Trạng thái đề nghị: moi → (tu_lam | cho_chu | tu_choi); cho_chu → (het_han | tu_choi | da_lam | huy | ...).
`thuc_hien` là nơi duy nhất đặt trạng thái cuối khi gửi lên nền tảng; lỗi tạm thời để nguyên trạng thái.

Lời duyệt của chủ chỉ có giá trị với đúng `ma_bam` của đề nghị, chỉ khi đã qua 10 giây hoàn tác, chưa quá hạn
24 giờ, và vẫn phải qua `luat.quyet(chu_da_duyet=True)` (trần tiền, quản lý, dừng khẩn cấp vẫn chặn).
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
from collections.abc import Callable
from datetime import datetime, timedelta

from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import MAX_INSTRUCTION_CHARS, enqueue_web_instruction
from ai_office.so_duyet import record, trang_thai_bai
from ai_office.thong_bao import loi_ky_thuat

from . import bao_ve, cap, luat, so, tao_moi, tien, viec_mo_rong
from .nen_tang.chung import NenTang
from .thuc_hien import KL_SO_DA_DOI, bao_chu, thuc_hien

_LOG = logging.getLogger(__name__)
HAN_GIO = 24
GIAY_HOAN_TAC = 10
# Lời xin duyệt gửi CEO mở đầu đúng cụm này (CEO và skill `truc-ban` nhận ra lời xin duyệt qua chữ nhìn thấy được).
CAU_XIN_DUYET = "Phòng Quảng cáo xin anh/chị duyệt"
# Tin báo kết cục gửi CEO mở đầu đúng cụm này.
CAU_BAO_KET_QUA = "Phòng Quảng cáo báo kết quả"
KL_HET_HAN = "Đề nghị đã quá 24 giờ nên em không làm nữa."  # đề nghị đang chờ chủ (`cho_chu`) hết hạn
KL_HET_HAN_MOI = "Đề nghị đã quá 24 giờ mà chưa làm được nên em không làm nữa."  # đề nghị `moi` hết hạn
KL_CHU_HOAN_TAC = "Anh/chị đã hoàn tác lệnh tắt này nên em không tắt."
KHOA_BAO_KET_CUC = "bao_ket_cuc:"
_KET_CUC = ("da_lam", "tu_choi", "huy", "het_han", "loi", "chay_thu")
_NHIN_LAI_BAO = timedelta(hours=48)  # chỉ báo kết cục của đề nghị tạo trong 48 giờ (không dội tin cũ khi nâng cấp)
_GIU_KHOA_BAO = timedelta(days=3)
_TOI_DA_DONG = 15
_CHU_MO_COI_GIAY = 60  # lệnh tắt của chủ chưa kịp ghi lời đồng ý: chờ chừng này rồi mới coi là mồ côi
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
    if loai == "tao":
        raise ValueError("Tạo quảng cáo mới phải kèm cau_hinh.")
    if loai == "tat":
        return 0
    if loai == "bat":
        return 1
    if not _la_so_duong(gia_tri_moi):
        raise ValueError("Số mới phải là số nguyên lớn hơn 0.")
    return int(gia_tri_moi)  # type: ignore[arg-type]


def _ma_moi(conn: sqlite3.Connection, now: datetime) -> str:
    tien_to = f"QC-{now.astimezone(VN_TZ).strftime('%Y%m%d')}-"
    so_cuoi = 0
    for (m,) in conn.execute("SELECT ma FROM qc_de_nghi WHERE ma LIKE ?", (tien_to + "%",)).fetchall():
        phan = m[len(tien_to):]
        if phan.isdigit():
            so_cuoi = max(so_cuoi, int(phan))
    return f"{tien_to}{so_cuoi + 1:03d}"


def tao_quang_cao_moi(
    conn: sqlite3.Connection, *, vai: str, tai_khoan: str, cau_hinh: object, ly_do: str, dan_chung: str, now: datetime
) -> dict:
    """Lưu đề nghị tạo quảng cáo mới. Chưa có đối tượng trên nền tảng nên `doi_tuong` mang chính mã đề nghị."""
    now = _gio(now)
    c = tao_moi.kiem(conn, tai_khoan, cau_hinh)
    noi_dung = json.dumps(c, ensure_ascii=False, sort_keys=True)
    ma_bam = hashlib.sha256(f"{tai_khoan}|tao|{noi_dung}".encode()).hexdigest()
    moc = now - timedelta(hours=HAN_GIO)
    for tt, luc in conn.execute("SELECT trang_thai, luc_tao FROM qc_de_nghi WHERE ma_bam = ?", (ma_bam,)).fetchall():
        if tt in ("moi", "cho_chu", "tu_choi") and (_doc_gio(luc) or now) >= moc:
            raise ValueError("Quảng cáo y hệt đang chờ hoặc vừa bị từ chối trong 24 giờ qua, em không gửi lại.")
    tien_te = conn.execute("SELECT tien_te FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()[0] or ""
    ma = _ma_moi(conn, now)
    hang = (ma, vai, tai_khoan, ma, "tao", None, c["ngan_sach_ngay"], tien_te, ly_do, dan_chung, ma_bam, "moi", None,
            None, _iso(now), _iso(now + timedelta(hours=HAN_GIO)))
    conn.execute(f"INSERT INTO qc_de_nghi ({_COT}, cau_hinh) VALUES ({','.join('?' * 17)})", (*hang, noi_dung))
    conn.commit()
    return _hang_thanh_dict(hang)


def tao_viec(
    conn: sqlite3.Connection, *, vai: str, tai_khoan: str, doi_tuong: str | None, loai: str, cau_hinh: object,
    ly_do: str, dan_chung: str, now: datetime,
) -> dict:
    """Lưu đề nghị việc mở rộng (`viec_mo_rong.LOAI_MO_RONG`). Nội dung việc nằm ở `cau_hinh`."""
    now = _gio(now)
    if loai == "tao_day_du":
        tk = conn.execute("SELECT tien_te FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
        if tk is None:
            raise ValueError(f"Em không tìm thấy tài khoản quảng cáo {tai_khoan} trong sổ.")
        tien_te = tk[0] or ""
        doi_tuong = None
    else:
        if not doi_tuong:
            raise ValueError("Việc này cần mã đối tượng (doi_tuong).")
        tien_te = _doi_tuong_cua(conn, tai_khoan, doi_tuong)[3]
    c = viec_mo_rong.kiem(conn, tai_khoan, doi_tuong, loai, cau_hinh)
    noi_dung = json.dumps(c, ensure_ascii=False, sort_keys=True)
    ma_bam = hashlib.sha256(f"{tai_khoan}|{doi_tuong}|{loai}|{noi_dung}".encode()).hexdigest()
    moc = now - timedelta(hours=HAN_GIO)
    for tt, luc in conn.execute("SELECT trang_thai, luc_tao FROM qc_de_nghi WHERE ma_bam = ?", (ma_bam,)).fetchall():
        if tt in ("moi", "cho_chu", "tu_choi") and (_doc_gio(luc) or now) >= moc:
            raise ValueError("Việc y hệt đang chờ hoặc vừa bị từ chối trong 24 giờ qua, em không gửi lại.")
    ma = _ma_moi(conn, now)
    moi = c.get("ngan_sach_ngay") if loai == "tao_day_du" else None
    hang = (ma, vai, tai_khoan, doi_tuong or ma, loai, None, moi, tien_te, ly_do, dan_chung, ma_bam, "moi", None,
            None, _iso(now), _iso(now + timedelta(hours=HAN_GIO)))
    conn.execute(f"INSERT INTO qc_de_nghi ({_COT}, cau_hinh) VALUES ({','.join('?' * 17)})", (*hang, noi_dung))
    conn.commit()
    return _hang_thanh_dict(hang)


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
    ma = _ma_moi(conn, now)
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
    if dn.loai == "tao":
        return tao_moi.mo_ta(tao_moi.doc_cau_hinh(conn, ma), dn.tien_te)
    if dn.loai in viec_mo_rong.LOAI_MO_RONG:
        return viec_mo_rong.mo_ta(conn, dn.loai, dn.doi_tuong, tao_moi.doc_cau_hinh(conn, ma), dn.tien_te)
    ten = conn.execute("SELECT ten FROM qc_doi_tuong WHERE ma = ?", (dn.doi_tuong,)).fetchone()
    ten = (ten[0] if ten and ten[0] else dn.doi_tuong)
    if dn.loai == "tat":
        return f'tắt "{ten}"'
    if dn.loai == "bat":
        moi_dung = conn.execute(
            "SELECT gia_tri_moi FROM qc_so_thao_tac WHERE doi_tuong = ? AND loai = 'tao' AND trang_thai = 'xong' "
            "AND NOT EXISTS (SELECT 1 FROM qc_so_thao_tac b WHERE b.doi_tuong = ? AND b.loai = 'bat' "
            "AND b.trang_thai = 'xong' AND b.de_nghi IS NOT ?)",
            (dn.doi_tuong, dn.doi_tuong, ma),
        ).fetchone()
        if moi_dung:
            return f'bật chạy quảng cáo mới "{ten}", {tien.viet(moi_dung[0], dn.tien_te)} mỗi ngày'
        return f'bật lại "{ten}"'
    cu = tien.viet(dn.gia_tri_cu, dn.tien_te) if isinstance(dn.gia_tri_cu, int) else "chưa rõ"
    moi = tien.viet(dn.gia_tri_moi, dn.tien_te) if isinstance(dn.gia_tri_moi, int) else "chưa rõ"
    ten_viec = "ngân sách ngày" if dn.loai == "ngan_sach" else "giá thầu"
    return f'đổi {ten_viec} của "{ten}": {cu} → {moi}'


def _loi_xin_duyet(conn: sqlite3.Connection, dn: luat.DeNghi) -> str:
    """Lời xin duyệt gửi CEO (tin `he_thong`). Phải tự đủ nghĩa: khung lệnh của Trực ban không in meta, nên chính lời
    này nói đây là lời xin, CHƯA phải lời duyệt của chủ."""
    return (
        f"{CAU_XIN_DUYET} ({dn.ma}): {mo_ta(conn, dn.ma)}. Lý do: {dn.ly_do}. "
        "Đây là lời xin duyệt, CHƯA phải lời duyệt của chủ: CEO nói lại việc này với chủ bằng lời thường và nhắc "
        "chủ bấm Duyệt trên trang chủ hoặc Telegram. Không ai duyệt thay chủ; chủ chưa bấm thì việc này chưa được làm."
    )


def het_han_qua_gio(conn: sqlite3.Connection, now: datetime) -> list[str]:
    """Cho hết hạn mọi đề nghị `moi` và `cho_chu` đã quá 24 giờ. Không gọi nền tảng, nên chạy được cả khi mọi kết nối
    của công ty đang hỏng. Trả mã các đề nghị vừa hết hạn."""
    now = _gio(now)
    xong: list[str] = []
    for ma, trang_thai, het_han in conn.execute(
        "SELECT ma, trang_thai, het_han FROM qc_de_nghi WHERE trang_thai IN ('moi', 'cho_chu') ORDER BY luc_tao, ma"
    ).fetchall():
        han = _doc_gio(het_han)
        if han is not None and now > han:
            _dat(conn, ma, "het_han", KL_HET_HAN if trang_thai == "cho_chu" else KL_HET_HAN_MOI)
            xong.append(ma)
    return xong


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
            _dat(conn, ma, "het_han", KL_HET_HAN_MOI)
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
            if not _ket_noi_hoat_dong(conn, dn.tai_khoan) or bao_ve.dang_nghi(conn, dn.tai_khoan, now):
                continue  # kết nối hỏng, hoặc đang nghỉ giữa hai lần ghi: giữ nguyên, vòng sau làm
            try:
                thuc_hien(conn, nen_tang_cua(dn.tai_khoan), ma, nguon="tu_lam", now=now)
            except Exception as e:  # noqa: BLE001 - một đề nghị lỗi không chặn các đề nghị khác
                _LOG.warning("Đề nghị %s lỗi: %s", ma, type(e).__name__)
                continue
        elif kl.ket_qua == "hoi_chu":
            _dat(conn, ma, "cho_chu", kl.ly_do)
            # `he_thong`, không phải `duyet`: đây là lời xin duyệt, không phải lời chủ đã duyệt (và không vào sơ đồ
            # luồng việc như việc chủ giao).
            enqueue_web_instruction(conn, _loi_xin_duyet(conn, dn), kind="he_thong", meta={"qc_de_nghi": ma})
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


def _lenh_tat_cua_chu_bo_do(conn: sqlite3.Connection, ma: str, luc_tao: object, now: datetime) -> bool:
    """Lệnh tắt của chủ (vai `chu`) đang thiếu lời đồng ý: đã từng có lời của chủ (rồi hoàn tác hay bỏ), hoặc mồ côi
    đã quá 60 giây (route hỏng giữa lúc tạo và lúc ghi lời đồng ý). Vừa tạo thì chưa: route đang ghi lời đồng ý."""
    if conn.execute("SELECT 1 FROM owner_approvals WHERE ma_bai = ? LIMIT 1", (ma,)).fetchone():
        return True
    t = _doc_gio(luc_tao)
    return t is None or now - t > timedelta(seconds=_CHU_MO_COI_GIAY)


def xu_ly_duyet(conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], now: datetime) -> list[str]:
    """Xử lý các đề nghị `cho_chu`: hết hạn, chủ bỏ, hoặc chủ đồng ý đã qua 10 giây thì làm.

    Lệnh tắt của chủ ("Tắt hết", vai `chu`) không bao giờ thành thẻ hỏi chủ: thiếu lời đồng ý (đã hoàn tác, hay mồ
    côi) thì huỷ."""
    now = _gio(now)
    xong: list[str] = []
    ds = conn.execute(
        "SELECT ma, vai, ma_bam, het_han, luc_tao FROM qc_de_nghi WHERE trang_thai = 'cho_chu' ORDER BY luc_tao, ma"
    )
    for ma, vai, ma_bam, het_han, luc_tao in ds.fetchall():
        han = _doc_gio(het_han)
        if han is not None and now > han:
            _dat(conn, ma, "het_han", KL_HET_HAN)
            xong.append(ma)
            continue
        tt = trang_thai_bai(conn, ma, ma_bam or "")
        if vai == "chu" and tt != "dong_y":
            if _lenh_tat_cua_chu_bo_do(conn, ma, luc_tao, now):
                _dat(conn, ma, "huy", KL_CHU_HOAN_TAC)
                xong.append(ma)
            continue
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
        if not _ket_noi_hoat_dong(conn, dn.tai_khoan) or bao_ve.dang_nghi(conn, dn.tai_khoan, now):
            continue  # kết nối hỏng, hoặc đang nghỉ giữa hai lần ghi: giữ nguyên, vòng sau làm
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


# ---- báo kết cục (spec 5.4) ----------------------------------------------------------------------------------

KET_CUC_VIET = {
    "da_lam": "đã làm",
    "tu_choi": "không làm",
    "huy": "đã huỷ",
    "het_han": "hết hạn, không làm",
    "loi": "lỗi, không làm",
    "chay_thu": "chạy thử, chưa gửi lên nền tảng",
    "cho_chu": "đang chờ làm",
    "moi": "đang chờ làm",
}


def _so_da_doi(trang_thai: str, ket_luan: object) -> bool:
    return trang_thai == "huy" and ket_luan == KL_SO_DA_DOI


def _da_o_trang_thai_can(h: dict) -> bool:
    """Đề nghị bật/tắt bị huỷ vì số đã đổi: mục đã ở đúng trạng thái được yêu cầu từ trước, không có gì để làm
    hay đề nghị lại. (Ngân sách, giá thầu bị huỷ vì số đã đổi thì khác: vẫn phải đọc số mới.)"""
    return h["loai"] in ("tat", "bat") and _so_da_doi(h["trang_thai"], h["ket_luan"])


def _viec_ngan(conn: sqlite3.Connection, h: dict) -> str:
    """Như `mo_ta`, nhưng quảng cáo mới chỉ nêu tên (mô tả đủ có nguyên văn lời quảng cáo, quá dài cho tin báo)."""
    if h["loai"] != "tao":
        return mo_ta(conn, h["ma"])
    return f'dựng quảng cáo mới "{tao_moi.doc_cau_hinh(conn, h["ma"]).get("ten", h["ma"])}"'


def _cau_cho_chu(conn: sqlite3.Connection, h: dict) -> str:
    """Một dòng cho chủ về kết cục việc chủ đã duyệt: đã làm hay chưa, và vì sao. Không dùng từ kỹ thuật bị cấm."""
    viec = _viec_ngan(conn, h)
    tt, kl = h["trang_thai"], str(h["ket_luan"] or "").strip()
    if h["loai"] == "tao" and tt == "da_lam":
        return f"{viec}: em đã dựng xong và đang để tắt, em sẽ hỏi anh/chị trước khi bật."
    if h["loai"] == "tao" and tt == "loi":
        return f"{viec}: em chưa dựng được, em đã báo CEO lý do."
    if tt == "da_lam":
        return f"{viec}: em đã làm xong."
    if _da_o_trang_thai_can(h):
        if h["loai"] == "tat":
            return f"{viec}: mục này đã tắt sẵn từ trước, em không cần làm gì."
        return f"{viec}: mục này đã chạy sẵn từ trước, em không cần làm gì."
    if _so_da_doi(tt, kl):
        return (f"{viec}: em chưa làm vì số trên tài khoản quảng cáo đã khác lúc đề nghị. Phòng Quảng cáo sẽ xem số "
                "mới và đề nghị lại nếu vẫn cần.")
    if tt == "het_han":
        vi = ("kết nối tới tài khoản quảng cáo đang không dùng được (việc này người cài đặt lo)"
              if not _ket_noi_hoat_dong(conn, h["tai_khoan"]) else "em chưa làm được trong 24 giờ")
        cau = (f"{viec}: em chưa làm được và đã bỏ việc này, vì {vi}. Anh/chị vẫn muốn làm thì nhắn CEO để Phòng "
               "Quảng cáo đề nghị lại.")
    else:
        cau = f"{viec}: em chưa làm được. {kl}".strip()
    if loi_ky_thuat(cau):  # lý do có từ kỹ thuật: không đưa nguyên văn cho chủ, CEO có bản đủ
        cau = f"{viec}: em chưa làm được, em đã báo CEO lý do."
    return cau


def _cau_cho_ceo(conn: sqlite3.Connection, h: dict) -> str:
    viec = _viec_ngan(conn, h)
    tt, kl = h["trang_thai"], str(h["ket_luan"] or "").strip()
    if tt == "da_lam":
        kq = "đã làm xong"
    elif _da_o_trang_thai_can(h):
        kq = ("mục đã tắt sẵn từ trước, không cần làm gì" if h["loai"] == "tat"
              else "mục đã chạy sẵn từ trước, không cần làm gì")
    elif _so_da_doi(tt, kl):
        kq = "chưa làm, số trên nền tảng đã khác lúc đề nghị nên máy huỷ"
    else:
        kq = f"chưa làm được ({KET_CUC_VIET.get(tt, tt)}). Lý do: {kl.rstrip('.') or 'không rõ'}"
        if tt == "het_han" and not _ket_noi_hoat_dong(conn, h["tai_khoan"]):
            kq += "; kết nối tài khoản quảng cáo đang không hoạt động (việc của người cài đặt)"
    return f"- ({h['ma']}) {viec}: {kq}."


def _gom(dong: list[str]) -> str:
    thua = len(dong) - _TOI_DA_DONG
    return "\n".join(dong[:_TOI_DA_DONG] + ([f"- … và {thua} việc khác."] if thua > 0 else []))


def _don_khoa_bao(conn: sqlite3.Connection, now: datetime) -> None:
    moc = now - _GIU_KHOA_BAO
    cu = [k for k, v in conn.execute(
        "SELECT khoa, gia_tri FROM qc_trang_thai WHERE khoa LIKE ?", (KHOA_BAO_KET_CUC + "%",)
    ).fetchall() if (_doc_gio(v) or moc) <= moc]
    for k in cu:
        conn.execute("DELETE FROM qc_trang_thai WHERE khoa = ?", (k,))
    if cu:
        conn.commit()


def bao_ket_cuc(conn: sqlite3.Connection, now: datetime) -> list[str]:
    """Báo kết cục đề nghị đúng một lần (khoá `qc_trang_thai` `bao_ket_cuc:<mã>`). Trả mã các đề nghị vừa báo.

    - Đề nghị chủ đã duyệt (`dong_y`) đi tới kết cục (`da_lam`, `tu_choi`, `huy`, `het_han`, `loi`): một lời `he_thong`
      cho CEO và một tin `bao_chu` cho chủ (đã làm hay chưa, vì sao).
    - Đề nghị của nhân sự quảng cáo bị huỷ vì số đã đổi: CEO bảo nhân sự đọc số mới và đề nghị lại.
    - Đề nghị chờ chủ hết 24 giờ mà chủ chưa bấm: CEO nhắc chủ một lần.
    Mọi việc của vòng gom vào một lời cho CEO và một tin cho chủ. Chỉ xét đề nghị tạo trong 48 giờ.
    """
    now = _gio(now)
    _don_khoa_bao(conn, now)
    moc = now - _NHIN_LAI_BAO
    da_bao = {k for (k,) in conn.execute(
        "SELECT khoa FROM qc_trang_thai WHERE khoa LIKE ?", (KHOA_BAO_KET_CUC + "%",)
    ).fetchall()}
    cot = ("ma", "vai", "tai_khoan", "loai", "ma_bam", "trang_thai", "ket_luan", "luc_tao")
    hang = conn.execute(
        f"SELECT {', '.join(cot)} FROM qc_de_nghi WHERE trang_thai IN ({','.join('?' * len(_KET_CUC))}) "
        "AND luc_tao >= ? ORDER BY luc_tao, ma",
        (*_KET_CUC, _iso(now - _NHIN_LAI_BAO - timedelta(hours=24))),  # lọc thô theo chuỗi, lọc đúng ở dưới
    ).fetchall()
    chu_duyet: list[dict] = []
    so_doi: list[dict] = []
    nhac: list[dict] = []
    for r in hang:
        h = dict(zip(cot, r))
        t = _doc_gio(h["luc_tao"])
        if t is None or t < moc or KHOA_BAO_KET_CUC + h["ma"] in da_bao:
            continue
        nen_tang = h["vai"] in luat.VAI_NEN_TANG
        if trang_thai_bai(conn, h["ma"], h["ma_bam"] or "") == "dong_y":
            chu_duyet.append(h)
        elif nen_tang and _so_da_doi(h["trang_thai"], h["ket_luan"]):
            so_doi.append(h)
        elif nen_tang and h["trang_thai"] == "het_han" and h["ket_luan"] == KL_HET_HAN:
            nhac.append(h)
    bao = chu_duyet + so_doi + nhac
    if not bao:
        return []

    phan = [f"{CAU_BAO_KET_QUA} (tin hệ thống của máy quảng cáo, không phải lời chủ gửi)."]
    if chu_duyet:
        phan.append(
            "Việc chủ đã duyệt:\n" + _gom([_cau_cho_ceo(conn, h) for h in chu_duyet])
            + "\nĐiện thoại của chủ không nhận tin kết quả. Nói lại với chủ đúng kết quả này bằng lời thường; "
            "việc chưa làm được thì không nói là đã làm."
        )
    if so_doi:
        phan.append("Việc nhân sự quảng cáo tự làm:\n" + _gom([_cau_cho_ceo(conn, h) for h in so_doi]))
    vai_de_nghi_lai = sorted({h["vai"] for h in chu_duyet + so_doi
                              if h["vai"] in luat.VAI_NEN_TANG and _so_da_doi(h["trang_thai"], h["ket_luan"])
                              and not _da_o_trang_thai_can(h)})
    if vai_de_nghi_lai:
        phan.append(
            f"Số trên nền tảng đã đổi nên việc bị huỷ: giao lại cho {', '.join(vai_de_nghi_lai)} đọc số mới "
            "(qc_doi_tuong, qc_so_lieu) rồi đề nghị lại bằng qc_de_nghi nếu vẫn cần."
        )
    if nhac:
        phan.append(
            "Đề nghị hết 24 giờ mà chủ chưa bấm Duyệt nên em không làm:\n"
            + _gom([f"- ({h['ma']}) {mo_ta(conn, h['ma'])}." for h in nhac])
            + "\nNhắc chủ một lần, bằng lời thường: nếu chủ vẫn muốn, Phòng Quảng cáo sẽ đề nghị lại. Không nhắc thêm."
        )
    loi_ceo = "\n\n".join(phan)
    if len(loi_ceo) > MAX_INSTRUCTION_CHARS - 100:
        loi_ceo = loi_ceo[: MAX_INSTRUCTION_CHARS - 101].rstrip() + "…"
    luc = _iso(now)
    for h in bao:
        conn.execute("INSERT OR IGNORE INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?)",
                     (KHOA_BAO_KET_CUC + h["ma"], luc))
    enqueue_web_instruction(conn, loi_ceo, kind="he_thong", meta={"qc_ket_cuc": [h["ma"] for h in bao]})  # commit
    if chu_duyet:
        dong = [_cau_cho_chu(conn, h) for h in chu_duyet]
        try:
            bao_chu(conn, "Em báo anh/chị kết quả việc quảng cáo anh/chị đã duyệt:\n" + _gom([f"- {d}" for d in dong]),
                    now)
        except Exception as e:  # noqa: BLE001 - tin cho chủ hỏng không chặn: CEO đã có bản đủ
            _LOG.warning("Không xếp được tin kết cục cho chủ: %s", type(e).__name__)
    return [h["ma"] for h in bao]


def chu_duyet_trong_ngay(conn: sqlite3.Connection, ngay: object) -> list[dict]:
    """Việc chủ đã duyệt (lời `dong_y` còn hiệu lực) có lời duyệt cuối rơi vào `ngay` (giờ Việt Nam), kèm kết cục."""
    ra: list[dict] = []
    for ma, ma_bam, trang_thai, ket_luan in conn.execute(
        "SELECT ma, ma_bam, trang_thai, ket_luan FROM qc_de_nghi "
        "WHERE ma IN (SELECT ma_bai FROM owner_approvals WHERE hanh_dong = 'dong_y') ORDER BY luc_tao, ma"
    ).fetchall():
        if trang_thai_bai(conn, ma, ma_bam or "") != "dong_y":
            continue
        luc = _lan_dong_y_cuoi(conn, ma, ma_bam or "")
        if luc is None or luc.astimezone(VN_TZ).date() != ngay:
            continue
        ra.append({
            "ma": ma,
            "cau": mo_ta(conn, ma),
            "trang_thai": trang_thai,
            "ket_cuc": KET_CUC_VIET.get(trang_thai, trang_thai),
            "ly_do": ket_luan or "",
        })
    return ra
