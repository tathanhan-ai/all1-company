"""Bộ thực hiện và sổ thao tác: nơi DUY NHẤT được gửi lệnh ghi lên nền tảng quảng cáo.

Quy tắc: ghi sổ trước khi gọi; đọc lại đối tượng trước khi ghi và huỷ nếu đã đổi; kết quả chưa rõ thì để
`doi_soat` xử lý sau. Một đề nghị không bao giờ gây ra hai lệnh ghi.
Mô-đun này không đọc mã truy cập: `nen_tang` là máy khách đã dựng sẵn.
"""

from __future__ import annotations

import json
import logging
import sqlite3
from collections.abc import Callable
from datetime import datetime, timedelta

from ai_office.quang_cao.nen_tang.chung import DoiTuong, LoiNenTang, NenTang

_LOG = logging.getLogger(__name__)
_DA_XONG = ("da_lam", "huy", "tu_choi", "het_han", "chay_thu")
# Chạy thử: máy xét luật và xin duyệt như thật, chỉ không gửi lên nền tảng (xem `bao_ve`).
KL_CHAY_THU = "Chạy thử: em đã xét xong nhưng không gửi lên nền tảng."
_CHAN_GUI_LAI = ("da_gui", "khong_ro", "xong")
_QUA_CU = timedelta(minutes=5)
_LOAI_HOP_LE = ("tat", "bat", "ngan_sach", "gia_thau")
# Kết luận khi đọc lại thấy số đã khác lúc đề nghị (`de_nghi.bao_ket_cuc` nhận ra để CEO bảo nhân sự đề nghị lại).
KL_SO_DA_DOI = "Số trên nền tảng đã khác lúc đề nghị nên em huỷ, không ghi đè."


def _luc(now: datetime) -> str:
    return now.isoformat(timespec="seconds")


def bao_chu(conn: sqlite3.Connection, noi_dung: str, now: datetime) -> None:
    """Xếp một tin ngắn cho chủ (máy quảng cáo gửi qua kênh Telegram của chủ). Lời phải tránh từ kỹ thuật bị cấm."""
    hang = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'bao_chu'").fetchone()
    try:
        ds = json.loads(hang[0]) if hang and hang[0] else []
    except ValueError:
        ds = []
    if not isinstance(ds, list):
        ds = []
    ds.append({"luc": _luc(now), "noi_dung": noi_dung})
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('bao_chu', ?) "
        "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (json.dumps(ds, ensure_ascii=False),),
    )
    conn.commit()


def bao_nguoi_cai_dat(conn: sqlite3.Connection, ket_noi_id: int, noi_dung: str, now: datetime) -> None:
    """Thêm một tin cho người cài đặt (không gửi cho chủ). Không bao giờ chứa mã truy cập."""
    hang = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'bao_nguoi_cai_dat'").fetchone()
    ds = json.loads(hang[0]) if hang and hang[0] else []
    ds.append({"luc": _luc(now), "ket_noi_id": ket_noi_id, "noi_dung": noi_dung})
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('bao_nguoi_cai_dat', ?) "
        "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (json.dumps(ds, ensure_ascii=False),),
    )
    conn.commit()


def _gia_tri(loai: str, d: DoiTuong) -> int | None:
    if loai in ("tat", "bat"):
        return 1 if d.trang_thai == "ACTIVE" else 0
    if loai == "ngan_sach":
        return d.ngan_sach_ngay
    return d.gia_thau


def _ghi_so(conn: sqlite3.Connection, dn: sqlite3.Row | tuple, nguon: str, now: datetime) -> int:
    cur = conn.execute(
        "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
        "nguon, luc) VALUES (?, ?, ?, ?, ?, ?, 'cho_gui', ?, ?)",
        (dn[0], dn[1], dn[2], dn[3], dn[4], dn[5], nguon, _luc(now)),
    )
    conn.commit()
    return int(cur.lastrowid)


def _dat_so(conn: sqlite3.Connection, so_id: int, trang_thai: str, loi: str | None, now: datetime) -> None:
    """Đổi trạng thái dòng sổ. Chuyển sang da_gui thì nhớ `da_gui_luc`: dòng đó là một lần ghi lên nền tảng kể cả
    khi sau đó thành loi (luật 6 lần ghi / 10 phút chỉ đếm dòng đã gửi)."""
    conn.execute(
        "UPDATE qc_so_thao_tac SET trang_thai = ?, loi = ?, luc = ?, "
        "da_gui_luc = CASE WHEN ? = 'da_gui' THEN COALESCE(da_gui_luc, ?) ELSE da_gui_luc END WHERE id = ?",
        (trang_thai, loi, _luc(now), trang_thai, _luc(now), so_id),
    )
    conn.commit()


def _dat_de_nghi(conn: sqlite3.Connection, ma: str, trang_thai: str, ket_luan: str | None = None) -> None:
    conn.execute("UPDATE qc_de_nghi SET trang_thai = ?, ket_luan = COALESCE(?, ket_luan) WHERE ma = ?",
                 (trang_thai, ket_luan, ma))
    conn.commit()


def _cap_nhat_doi_tuong(conn: sqlite3.Connection, d: DoiTuong, now: datetime) -> None:
    conn.execute(
        "UPDATE qc_doi_tuong SET trang_thai = ?, ngan_sach_ngay = ?, gia_thau = ?, ngan_sach_tron_doi = ?, "
        "luc_doc = ? WHERE ma = ?",
        (d.trang_thai, d.ngan_sach_ngay, d.gia_thau, d.ngan_sach_tron_doi, _luc(now), d.ma),
    )


def _da_giai_thich(conn: sqlite3.Connection, ma: str, dang_chay: bool) -> bool:
    """Dòng sổ gần nhất của văn phòng về bật/tắt đối tượng này có cho ra đúng trạng thái mới không."""
    h = conn.execute(
        "SELECT gia_tri_moi FROM qc_so_thao_tac WHERE doi_tuong = ? AND loai IN ('tat', 'bat') "
        "AND trang_thai IN ('xong', 'da_gui', 'khong_ro') ORDER BY id DESC LIMIT 1",
        (ma,),
    ).fetchone()
    return h is not None and (h[0] == 1) == dang_chay


def ghi_doi_ben_ngoai(conn: sqlite3.Connection, tai_khoan: str, ma: str, trang_thai_moi: str | None, now: datetime) -> None:
    """Đọc từ nền tảng thấy bật/tắt khác sổ mà văn phòng không làm việc đó: ghi một dòng sổ `ben_ngoai` (xong,
    không đề nghị) để luật Lv.4 thấy chủ/đại lý đã bật tắt trên Ads Manager. Gọi TRƯỚC khi ghi trạng thái mới
    vào `qc_doi_tuong`. Không commit (người gọi commit)."""
    cu = conn.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma = ?", (ma,)).fetchone()
    dang_chay = trang_thai_moi == "ACTIVE"
    if not cu or cu[0] == "KHONG_CON" or (cu[0] == "ACTIVE") == dang_chay or _da_giai_thich(conn, ma, dang_chay):
        return
    conn.execute(
        "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
        "nguon, luc) VALUES (NULL, ?, ?, ?, ?, ?, 'xong', 'ben_ngoai', ?)",
        (tai_khoan, ma, "bat" if dang_chay else "tat", 0 if dang_chay else 1, 1 if dang_chay else 0, _luc(now)),
    )


def _doi_tuong_da_khac(conn: sqlite3.Connection, tai_khoan: str, d: DoiTuong, now: datetime) -> None:
    """Lần đọc trước khi ghi cho thấy số đã khác: sổ đối tượng nhận đúng lần đọc đó, để vòng sau (cầu chì mỗi 5
    giây) không đề nghị lại trên số cũ. Không commit."""
    ghi_doi_ben_ngoai(conn, tai_khoan, d.ma, d.trang_thai, now)
    _cap_nhat_doi_tuong(conn, d, now)


def _khong_con(conn: sqlite3.Connection, ma: str) -> None:
    """Nền tảng báo không tìm thấy đối tượng: sổ ghi KHONG_CON như khi `thu` không còn thấy nó. Không commit."""
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'KHONG_CON' WHERE ma = ?", (ma,))


def _xac_thuc(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> None:
    hang = conn.execute("SELECT ket_noi_id FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
    if not hang or hang[0] is None:
        return
    conn.execute("UPDATE qc_ket_noi SET trang_thai = 'loi_xac_thuc', luc = ? WHERE id = ?", (_luc(now), hang[0]))
    conn.commit()
    bao_nguoi_cai_dat(
        conn, int(hang[0]),
        "Kết nối quảng cáo bị từ chối quyền truy cập, cần cấp lại quyền. Em tạm dừng các thao tác ghi cho kết nối này.",
        now,
    )


def _gui(nen_tang: NenTang, loai: str, ma: str, moi: int, tien_te: str) -> None:
    if loai == "tat":
        nen_tang.dat_trang_thai(ma, False)
    elif loai == "bat":
        nen_tang.dat_trang_thai(ma, True)
    elif loai == "ngan_sach":
        nen_tang.dat_ngan_sach(ma, moi, tien_te)
    else:
        nen_tang.dat_gia_thau(ma, moi, tien_te)


def _tam(conn: sqlite3.Connection, so_id: int, ma: str, loi: LoiNenTang, tai_khoan: str, now: datetime) -> str:
    """Lỗi tạm thời trước khi gửi: ghi sổ loi, đề nghị giữ nguyên để làm lại vòng sau."""
    _dat_so(conn, so_id, "loi", f"lỗi tạm thời ({loi.loai})", now)
    if loi.loai == "xac_thuc":
        _xac_thuc(conn, tai_khoan, now)
    return _trang_thai(conn, ma)


def _trang_thai(conn: sqlite3.Connection, ma: str) -> str:
    return conn.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def thuc_hien(conn: sqlite3.Connection, nen_tang: NenTang, de_nghi_ma: str, *, nguon: str, now: datetime) -> str:
    """Thực hiện một đề nghị lên nền tảng. Trả trạng thái của đề nghị sau lần gọi."""
    dn = conn.execute(
        "SELECT ma, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, tien_te, trang_thai "
        "FROM qc_de_nghi WHERE ma = ?", (de_nghi_ma,)).fetchone()
    if dn is None:
        raise KeyError(de_nghi_ma)
    ma, tai_khoan, doi_tuong, loai, cu, moi, tien_te, trang_thai = dn
    # tat/bat chỉ có một giá trị đúng: không phụ thuộc số lưu trong đề nghị.
    if loai == "tat":
        cu, moi = 1, 0
    elif loai == "bat":
        cu, moi = 0, 1
    # Chặn gửi lại: một đề nghị không bao giờ gây hai lệnh ghi.
    if trang_thai in _DA_XONG:
        return trang_thai
    from . import bao_ve

    if bao_ve.chay_thu(conn):
        _dat_de_nghi(conn, ma, "chay_thu", KL_CHAY_THU)
        return "chay_thu"
    from .viec_mo_rong import LOAI_MO_RONG, thuc_hien_viec

    if loai in LOAI_MO_RONG:
        return thuc_hien_viec(conn, nen_tang, ma, nguon=nguon, now=now)
    if loai == "tao":  # nhiều lệnh ghi, có tiến trình riêng để dựng tiếp
        from .tao_moi import thuc_hien_tao

        return thuc_hien_tao(conn, nen_tang, ma, nguon=nguon, now=now)
    da = conn.execute(
        f"SELECT 1 FROM qc_so_thao_tac WHERE de_nghi = ? AND trang_thai IN ({','.join('?' * len(_CHAN_GUI_LAI))}) "
        "LIMIT 1", (ma, *_CHAN_GUI_LAI)).fetchone()
    if da:
        return trang_thai

    so_id = _ghi_so(conn, (ma, tai_khoan, doi_tuong, loai, cu, moi), nguon, now)
    if loai not in _LOAI_HOP_LE:
        _dat_so(conn, so_id, "loi", f"loại thao tác không hỗ trợ: {loai}", now)
        _dat_de_nghi(conn, ma, "loi", "Loại thao tác này em chưa làm được.")
        return "loi"

    # Đọc lại trước khi ghi.
    try:
        hien = nen_tang.mot_doi_tuong(doi_tuong)
    except LoiNenTang as e:
        if e.loai == "khong_tim_thay":
            _khong_con(conn, doi_tuong)
            _dat_so(conn, so_id, "loi", "không tìm thấy đối tượng", now)
            _dat_de_nghi(conn, ma, "huy", "Không còn thấy đối tượng này trên nền tảng.")
            return "huy"
        if e.loai == "tu_choi":
            _dat_so(conn, so_id, "loi", "nền tảng từ chối đọc", now)
            _dat_de_nghi(conn, ma, "loi", "Nền tảng không cho em đọc đối tượng này.")
            return "loi"
        return _tam(conn, so_id, ma, e, tai_khoan, now)
    if _gia_tri(loai, hien) != cu:
        _doi_tuong_da_khac(conn, tai_khoan, hien, now)
        _dat_so(conn, so_id, "loi", "số đã đổi", now)
        _dat_de_nghi(conn, ma, "huy", KL_SO_DA_DOI)
        return "huy"

    # Gửi. Từ đây, kết quả mạng không rõ nghĩa là lệnh có thể đã tới.
    _dat_so(conn, so_id, "da_gui", None, now)
    bao_ve.sau_khi_ghi(conn, tai_khoan, now)
    conn.commit()
    try:
        _gui(nen_tang, loai, doi_tuong, moi, tien_te)
    except LoiNenTang as e:
        if e.loai == "mang":
            _dat_so(conn, so_id, "khong_ro", "mất kết nối khi đang gửi", now)
            return _trang_thai(conn, ma)
        if e.loai == "khong_tim_thay":
            _khong_con(conn, doi_tuong)
            _dat_so(conn, so_id, "loi", "không tìm thấy đối tượng", now)
            _dat_de_nghi(conn, ma, "huy", "Không còn thấy đối tượng này trên nền tảng.")
            return "huy"
        if e.loai == "tu_choi":
            _dat_so(conn, so_id, "loi", "nền tảng từ chối lệnh", now)
            _dat_de_nghi(conn, ma, "loi", "Nền tảng từ chối thay đổi này.")
            return "loi"
        return _tam(conn, so_id, ma, e, tai_khoan, now)  # xac_thuc / gioi_han: lệnh chưa được nhận

    # Đọc lại để kiểm kết quả.
    try:
        sau = nen_tang.mot_doi_tuong(doi_tuong)
    except LoiNenTang as e:
        # Lệnh đã gửi, chưa kiểm được: để khong_ro (không bao giờ trả về loi vì sẽ cho gửi lại).
        _dat_so(conn, so_id, "khong_ro", f"chưa kiểm lại được ({e.loai})", now)
        if e.loai == "xac_thuc":
            _xac_thuc(conn, tai_khoan, now)
        return _trang_thai(conn, ma)
    if _gia_tri(loai, sau) == moi:
        _hoan_tat(conn, so_id, ma, sau, now)
        return "da_lam"
    # Lệnh đã được nhận (200) mà đọc lại chưa thấy số mới: có thể nền tảng chậm; để doi_soat kết luận sau.
    _dat_so(conn, so_id, "khong_ro", "đã gửi, đọc lại chưa thấy số mới", now)
    return _trang_thai(conn, ma)


def _hoan_tat(conn: sqlite3.Connection, so_id: int, ma: str, sau: DoiTuong, now: datetime) -> None:
    _cap_nhat_doi_tuong(conn, sau, now)
    _dat_so(conn, so_id, "xong", None, now)
    _dat_de_nghi(conn, ma, "da_lam")


def doi_soat(conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], now: datetime) -> int:
    """Xử lý các dòng sổ `khong_ro` và `da_gui` quá 5 phút: đọc lại, thấy số mới thì xong ngay; chưa thấy thì chỉ kết luận loi khi dòng quá 5 phút. Trả số dòng đã xử lý.

    Dòng `cho_gui` quá 5 phút (máy dừng giữa chừng trước khi gửi) chưa từng gửi lệnh: đổi thành loi ("chưa gửi"),
    không cần đọc nền tảng; từ đó dòng thôi được tính là việc đang bay của trần tiền.
    `nen_tang_cua(tai_khoan)` cho máy khách của đúng kết nối của tài khoản đó; không dựng được (kết nối tắt, thiếu
    chìa khoá) thì giữ nguyên dòng, vòng sau thử lại. Một dòng lỗi giữa chừng thì phần ghi dở của nó bị huỷ
    (rollback) trước khi sang dòng sau."""
    xong = 0
    for so_id, luc in conn.execute("SELECT id, luc FROM qc_so_thao_tac WHERE trang_thai = 'cho_gui' ORDER BY id").fetchall():
        try:
            xong += _quet_cho_gui(conn, so_id, luc, now)
        except Exception as e:  # noqa: BLE001
            _bo_ghi_do(conn)
            _LOG.warning("Đối soát dòng sổ %s lỗi: %s", so_id, type(e).__name__)
    hang = conn.execute(
        "SELECT id, de_nghi, doi_tuong, loai, gia_tri_moi, tai_khoan, trang_thai, luc FROM qc_so_thao_tac "
        "WHERE trang_thai IN ('khong_ro', 'da_gui') AND loai IN ('tat', 'bat', 'ngan_sach', 'gia_thau') ORDER BY id"
    ).fetchall()
    for dong in hang:
        try:
            xong += _doi_soat_mot(conn, nen_tang_cua, dong, now)
        except Exception as e:  # noqa: BLE001 - một dòng hỏng không chặn các dòng khác; dòng đó giữ nguyên
            _bo_ghi_do(conn)
            _LOG.warning("Đối soát dòng sổ %s lỗi: %s", dong[0], type(e).__name__)
    return xong


def _bo_ghi_do(conn: sqlite3.Connection) -> None:
    """Huỷ phần ghi chưa commit của dòng vừa lỗi, để dòng sau không commit kèm nó."""
    try:
        conn.rollback()
    except sqlite3.Error:
        pass


def _quet_cho_gui(conn: sqlite3.Connection, so_id: int, luc: object, now: datetime) -> int:
    """Dòng cho_gui quá 5 phút thành loi "chưa gửi". Giờ không đọc được cũng coi là cũ: `thuc_hien` luôn ghi giờ
    đúng, và dòng cho_gui chắc chắn chưa gửi (da_gui được ghi trước khi gọi nền tảng)."""
    try:
        t = datetime.fromisoformat(str(luc))
        cu_roi = now - (t.replace(tzinfo=now.tzinfo) if t.tzinfo is None else t) > _QUA_CU
    except (TypeError, ValueError):
        cu_roi = True
    if not cu_roi:
        return 0
    _dat_so(conn, so_id, "loi", "chưa gửi", now)
    return 1


def _doi_soat_mot(
    conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], dong: tuple, now: datetime
) -> int:
    """Đối soát một dòng sổ. Trả 1 nếu đã chốt dòng (xong hoặc loi), 0 nếu để vòng sau."""
    so_id, de_nghi, doi_tuong, loai, moi, tai_khoan, tt, luc = dong
    try:
        cu_roi = now - datetime.fromisoformat(luc) > _QUA_CU
    except (TypeError, ValueError):
        cu_roi = False
    if tt == "da_gui" and not cu_roi:
        return 0  # có thể đang gửi: chưa đụng tới
    try:
        nen_tang = nen_tang_cua(tai_khoan)
    except Exception:  # noqa: BLE001 - không dựng được máy khách: vòng sau thử lại
        return 0
    try:
        sau = nen_tang.mot_doi_tuong(doi_tuong)
    except LoiNenTang as e:
        if e.loai in ("khong_tim_thay", "tu_choi"):
            _dat_so(conn, so_id, "loi", f"không đọc lại được ({e.loai})", now)
            return 1
        if e.loai == "xac_thuc":
            _xac_thuc(conn, tai_khoan, now)
        return 0  # mang / gioi_han / xac_thuc: giữ nguyên, vòng sau đọc lại
    if loai in _LOAI_HOP_LE and _gia_tri(loai, sau) == moi:
        _hoan_tat(conn, so_id, de_nghi, sau, now)
        return 1
    if cu_roi:
        _dat_so(conn, so_id, "loi", "nền tảng chưa nhận", now)
        return 1
    return 0  # có thể nền tảng chưa kịp cập nhật: đợi đủ 5 phút mới kết luận
