"""Bộ luật của phòng quảng cáo: mỗi đề nghị được tự làm, phải hỏi chủ, hay bị từ chối.

`quyet` là hàm thuần: chỉ đọc `conn`, không ghi. Thứ tự kiểm, dừng ở điều đầu tiên khớp:

1. dừng khẩn cấp → từ chối, trừ lệnh tắt chủ đã duyệt (tắt chỉ làm giảm tiền);
2. tài khoản không có hoặc đang tắt, người đề nghị không phụ trách nền tảng của tài khoản (trừ việc của chủ,
   vai "chu", đã được chủ duyệt),
   đối tượng không có hoặc thuộc tài khoản khác, tiền tệ không khớp → từ chối;
3. đối tượng không do văn phòng quản lý → từ chối; loại việc lạ hoặc số mới không hợp lệ → từ chối;
4. đối tượng, tổ tiên hoặc con cháu có ngân sách trọn đời (với `bat`, `ngan_sach`, `gia_thau`), hoặc tăng/bật
   khi một mục quản lý cùng tiền tệ đang chạy bằng ngân sách trọn đời → từ chối (tắt luôn được);
   tổng ngân sách sau thay đổi vượt trần, hoặc tiền tệ chưa có trần (với `ngan_sach`, `bat`) → từ chối.
   Tổng tính cả việc đang bay (xem `so.tong_ngan_sach_dang_chay`).
   Chủ đã duyệt thì chỉ kiểm tới đây, qua hết là làm;
5. đã đủ số lần ghi trong 10 phút trên tài khoản → hỏi chủ; đối tượng đang có đề nghị khác chờ chủ
   (trừ việc tắt) → hỏi chủ;
6. bảng cấp ở spec 5.2.

Mọi phép so phần trăm làm bằng số nguyên (không dùng số thực) để không lệch ở ngưỡng.
"""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Literal

from ..bai_tuan import VN_TZ
from . import bao_ve, quyen, so, tien

VAI_NEN_TANG = {"facebook-ads": "meta", "tiktok-ads": "tiktok", "google-ads": "google"}

LOAI = ("tat", "bat", "ngan_sach", "gia_thau", "tao")
# Việc mở rộng (21/12/2026, ngang Ads Agent): nội dung việc nằm trong `cau_hinh` của đề nghị, không có số cũ/mới.
LOAI_MO_RONG = ("sua", "sao_chep", "luu_tru", "xoa", "doi_nham", "doi_noi_dung", "tao_day_du")
LOAI_TAT_CA = LOAI + LOAI_MO_RONG
# Luôn cần chủ ở mọi cấp: không hoàn tác được, hoặc đưa chữ/đối tượng mới ra công khai mang tên Trang.
_LUON_HOI_CHU = ("luu_tru", "xoa", "doi_nham", "doi_noi_dung", "tao_day_du")

_TEN_NEN_TANG = {"meta": "Meta", "tiktok": "TikTok", "google": "Google"}
_TEN_CAP = {"chien_dich": "chiến dịch", "nhom": "nhóm quảng cáo", "quang_cao": "quảng cáo"}
_NGUONG_MAC_DINH = {"tang_lan": 20, "tang_24h": 50, "giam_lan": 50, "ghi_10p": 6}
# Lần tắt được dùng làm bằng chứng cho Lv.4 tự bật lại. Không có `cau_chi`: thứ cầu chì tiền đã tắt
# thì chỉ chủ mới được bật lại.
_NGUON_TAT_DUOC_BAT_LAI = ("tu_lam", "chu_duyet")


@dataclass
class DeNghi:
    ma: str
    vai: str
    tai_khoan: str
    doi_tuong: str
    loai: str
    gia_tri_cu: int | None
    gia_tri_moi: int | None
    tien_te: str
    ly_do: str
    dan_chung: str


@dataclass
class KetLuan:
    ket_qua: Literal["tu_lam", "hoi_chu", "tu_choi"]
    ly_do: str


def _tu_lam(ly_do: str) -> KetLuan:
    return KetLuan("tu_lam", ly_do)


def _hoi_chu(ly_do: str) -> KetLuan:
    return KetLuan("hoi_chu", ly_do)


def _tu_choi(ly_do: str) -> KetLuan:
    return KetLuan("tu_choi", ly_do)


def _hoa(cau: str) -> str:
    return cau[:1].upper() + cau[1:]


def _gio(t: datetime) -> datetime:
    """Giờ không kèm múi thì hiểu là giờ Việt Nam (như `so_duyet`)."""
    return t.replace(tzinfo=VN_TZ) if t.tzinfo is None else t


def _doc_gio(chuoi: object) -> datetime | None:
    if not chuoi:
        return None
    try:
        return _gio(datetime.fromisoformat(str(chuoi)))
    except ValueError:
        return None


def _so_duong(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool) and x > 0


def _dang_dung_khan_cap(conn: sqlite3.Connection) -> bool:
    """Có dòng `dung_khan_cap` mà `bat` đúng thì đang dừng. Dòng ghi hỏng thì coi như đang dừng."""
    hang = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'dung_khan_cap'").fetchone()
    if hang is None:
        return False
    try:
        gia_tri = json.loads(hang[0])
    except (TypeError, ValueError):
        return True
    if isinstance(gia_tri, dict):
        return bool(gia_tri.get("bat"))
    if isinstance(gia_tri, bool):
        return gia_tri
    return True


def dang_dung_khan_cap(conn: sqlite3.Connection) -> bool:
    """Chủ đang bật dừng khẩn cấp (dòng hỏng cũng tính là đang dừng)."""
    return _dang_dung_khan_cap(conn)


def _doc_nguong(conn: sqlite3.Connection, tien_te: str) -> tuple[int | None, dict[str, int]]:
    """(trần hiệu lực hoặc None nếu chưa có trần, các ngưỡng). Trần hiệu lực = min(tran_ngay, tran_cung)."""
    hang = conn.execute(
        "SELECT tran_ngay, tran_cung, tang_lan, tang_24h, giam_lan, ghi_10p FROM qc_tran WHERE tien_te = ?",
        (tien_te,),
    ).fetchone()
    if hang is None:
        return None, dict(_NGUONG_MAC_DINH)
    tran_ngay, tran_cung = hang[0], hang[1]
    tran = None
    if tran_ngay is not None:
        tran = int(tran_ngay) if tran_cung is None else min(int(tran_ngay), int(tran_cung))
    nguong = {
        ten: (int(gia_tri) if gia_tri is not None else _NGUONG_MAC_DINH[ten])
        for ten, gia_tri in zip(("tang_lan", "tang_24h", "giam_lan", "ghi_10p"), hang[2:])
    }
    return tran, nguong


def _so_lan_ghi_10p(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> int:
    """Số lần ghi lên nền tảng của tài khoản trong 10 phút qua: dòng sổ `da_gui`, `xong`, `khong_ro`, và dòng `loi`
    đã từng gửi (`da_gui_luc` có giá trị). Dòng chưa từng gửi (`cho_gui`, `loi` trước khi gửi: đọc lại thấy số đã
    khác, lỗi tạm thời khi đọc...) không phải một lần ghi, nên không làm đầy giới hạn.

    Dòng không đọc được giờ coi như vừa ghi (phía an toàn).
    """
    moc = now - timedelta(minutes=10)
    dem = 0
    for (luc,) in conn.execute(
        "SELECT luc FROM qc_so_thao_tac WHERE tai_khoan = ? "
        "AND (trang_thai IN ('da_gui', 'xong', 'khong_ro') OR (trang_thai = 'loi' AND da_gui_luc IS NOT NULL))",
        (tai_khoan,),
    ).fetchall():
        t = _doc_gio(luc)
        if t is None or t >= moc:
            dem += 1
    return dem


def _co_de_nghi_cho_chu(conn: sqlite3.Connection, de_nghi: DeNghi) -> bool:
    return (
        conn.execute(
            "SELECT 1 FROM qc_de_nghi WHERE doi_tuong = ? AND trang_thai = 'cho_chu' AND ma IS NOT ? LIMIT 1",
            (de_nghi.doi_tuong, de_nghi.ma),
        ).fetchone()
        is not None
    )


def _goc_24h(conn: sqlite3.Connection, doi_tuong: str, now: datetime, mac_dinh: int) -> int | None:
    """Ngân sách trước lần đổi sớm nhất trong 24 giờ qua; chưa có lần nào thì là `mac_dinh`.

    Tính các lần đã xong, đã gửi, và cả lần không rõ kết quả (có thể đã ăn trên nền tảng).
    """
    moc = now - timedelta(hours=24)
    som_nhat: tuple[datetime, int] | None = None
    goc: int | None = mac_dinh
    for id_, cu, luc in conn.execute(
        "SELECT id, gia_tri_cu, luc FROM qc_so_thao_tac"
        " WHERE doi_tuong = ? AND loai = 'ngan_sach' AND trang_thai IN ('xong', 'da_gui', 'khong_ro')",
        (doi_tuong,),
    ).fetchall():
        t = _doc_gio(luc) or now  # không đọc được giờ thì coi như vừa ghi
        if t < moc:
            continue
        if som_nhat is None or (t, id_) < som_nhat:
            som_nhat = (t, id_)
            goc = cu
    return goc


def _van_phong_da_tat(conn: sqlite3.Connection, doi_tuong: str, now: datetime) -> bool:
    """Thay đổi bật/tắt mới nhất của đối tượng là lần văn phòng tự tắt (hoặc chủ duyệt tắt) xong, trong 7 ngày qua.

    Xét các dòng `tat`/`bat` có thể đã ăn trên nền tảng (`xong`, `da_gui`, `khong_ro`). Dòng mới nhất phải là
    `tat` `xong` của `tu_lam`/`chu_duyet`, giờ đọc được, không sau `now`. Dòng không đọc được giờ coi như mới nhất
    (nên chặn). Nhờ vậy văn phòng đã bật lại rồi chủ tự tắt thì không bị bật đè lên ý chủ.
    """
    moi_nhat: tuple[datetime, int] | None = None
    hang_moi_nhat: tuple[str, str, str, datetime | None] | None = None
    for id_, loai, trang_thai, nguon, luc in conn.execute(
        "SELECT id, loai, trang_thai, nguon, luc FROM qc_so_thao_tac"
        " WHERE doi_tuong = ? AND loai IN ('tat', 'bat') AND trang_thai IN ('xong', 'da_gui', 'khong_ro')",
        (doi_tuong,),
    ).fetchall():
        t = _doc_gio(luc)
        khoa = (t or datetime.max.replace(tzinfo=VN_TZ), id_)
        if moi_nhat is None or khoa > moi_nhat:
            moi_nhat = khoa
            hang_moi_nhat = (loai, trang_thai, nguon, t)
    if hang_moi_nhat is None:
        return False
    loai, trang_thai, nguon, t = hang_moi_nhat
    return (
        loai == "tat"
        and trang_thai == "xong"
        and nguon in _NGUON_TAT_DUOC_BAT_LAI
        and t is not None
        and now - timedelta(days=7) <= t <= now
    )


_TRON_DOI = "ngân sách trọn đời, em không tính được trần ngày"


def _co_tron_doi(conn: sqlite3.Connection, ma: str | None) -> bool:
    if not ma:
        return False
    h = conn.execute("SELECT ngan_sach_tron_doi FROM qc_doi_tuong WHERE ma = ?", (ma,)).fetchone()
    return h is not None and isinstance(h[0], int) and h[0] > 0


def _cay_co_tron_doi(conn: sqlite3.Connection, doi_tuong: str) -> bool:
    """Chính nó, cha, ông, con hoặc cháu có ngân sách trọn đời."""
    ma: str | None = doi_tuong
    for _ in range(3):
        if _co_tron_doi(conn, ma):
            return True
        h = conn.execute("SELECT cha FROM qc_doi_tuong WHERE ma = ?", (ma,)).fetchone() if ma else None
        ma = h[0] if h else None
    tang = [doi_tuong]
    for _ in range(2):
        dau_hoi = ",".join("?" * len(tang))
        tang = [m for (m,) in conn.execute(f"SELECT ma FROM qc_doi_tuong WHERE cha IN ({dau_hoi})", tang).fetchall()]
        if not tang:
            break
        if any(_co_tron_doi(conn, m) for m in tang):
            return True
    return False


def _tron_doi_dang_chay(conn: sqlite3.Connection, tien_te: str) -> bool:
    """Có mục do văn phòng quản lý, đang ACTIVE, thuộc tiền tệ này, chạy bằng ngân sách trọn đời."""
    return any(
        so.la_quan_ly(conn, ma)
        for (ma,) in conn.execute(
            "SELECT d.ma FROM qc_doi_tuong d JOIN qc_tai_khoan t ON t.ma = d.tai_khoan "
            "WHERE d.trang_thai = 'ACTIVE' AND t.tien_te = ? AND d.ngan_sach_tron_doi > 0",
            (tien_te,),
        ).fetchall()
    )


def _quang_cao_ben_duoi(conn: sqlite3.Connection, doi_tuong: str, cap_dt: str | None) -> list[str]:
    """Số liệu ghi theo từng quảng cáo: nhóm và chiến dịch thì gom các quảng cáo con, cháu."""
    if cap_dt == "quang_cao":
        return [doi_tuong]
    ket: list[str] = []
    tang = [doi_tuong]
    for _ in range(2):
        dau_hoi = ",".join("?" * len(tang))
        con = conn.execute(f"SELECT ma, cap FROM qc_doi_tuong WHERE cha IN ({dau_hoi})", tang).fetchall()
        ket += [ma for ma, cap in con if cap == "quang_cao"]
        tang = [ma for ma, cap in con if cap != "quang_cao"]
        if not tang:
            break
    return ket


def khop_luat_tat(conn: sqlite3.Connection, doi_tuong: str, now: datetime) -> bool:
    """Luật tắt trên số 3 ngày gần nhất (hôm nay theo giờ Việt Nam và hai ngày trước).

    Luật 1: chi ≥ 2 lần giá mục tiêu mà 0 kết quả. Luật 2: giá mỗi kết quả > 1,5 lần mục tiêu.
    Tài khoản chưa đặt giá mục tiêu thì không bao giờ khớp.
    """
    hang = conn.execute(
        "SELECT d.cap, t.gia_muc_tieu FROM qc_doi_tuong d LEFT JOIN qc_tai_khoan t ON t.ma = d.tai_khoan"
        " WHERE d.ma = ?",
        (doi_tuong,),
    ).fetchone()
    if hang is None or not hang[1] or hang[1] <= 0:
        return False
    cap_dt, muc_tieu = hang[0], int(hang[1])
    quang_cao = _quang_cao_ben_duoi(conn, doi_tuong, cap_dt)
    if not quang_cao:
        return False
    hom_nay = _gio(now).astimezone(VN_TZ).date()
    ngay = [(hom_nay - timedelta(days=i)).isoformat() for i in range(3)]
    chi = ket_qua = 0
    for ma in quang_cao:
        c, k = conn.execute(
            "SELECT COALESCE(SUM(chi), 0), COALESCE(SUM(ket_qua), 0) FROM qc_so_lieu"
            " WHERE doi_tuong = ? AND ngay IN (?, ?, ?)",
            (ma, *ngay),
        ).fetchone()
        chi += int(c)
        ket_qua += int(k)
    if ket_qua == 0:
        return chi >= 2 * muc_tieu
    return 2 * chi > 3 * muc_tieu * ket_qua  # chi / ket_qua > 1,5 × mục tiêu


def _ngan_sach_theo_cap(
    de_nghi: DeNghi, cap: int, ten: str, dang_chay: int | None, tien_te: str, nguong: dict[str, int],
    conn: sqlite3.Connection, now: datetime,
) -> KetLuan:
    """Đổi ngân sách ở cấp 3–4. Phần trăm tính trên số cũ, và số cũ phải khớp ngân sách đang chạy trong sổ."""
    if not _so_duong(de_nghi.gia_tri_cu) or de_nghi.gia_tri_cu != dang_chay:
        if dang_chay is None:
            return _hoi_chu(f"Em chưa rõ ngân sách đang chạy của {ten}, em xin anh/chị duyệt.")
        return _hoi_chu(
            f"Ngân sách đang chạy của {ten} là {tien.viet(dang_chay, tien_te)}, khác số cũ trong đề nghị,"
            " em xin anh/chị duyệt."
        )
    cu, moi = int(de_nghi.gia_tri_cu or 0), int(de_nghi.gia_tri_moi or 0)  # cả hai đã kiểm là số nguyên dương
    tu, den = tien.viet(cu, tien_te), tien.viet(moi, tien_te)
    if moi <= cu:
        giam = nguong["giam_lan"]
        if (cu - moi) * 100 <= giam * cu:
            return _tu_lam(f"Giảm ngân sách {ten} từ {tu} xuống {den}, trong mức được tự làm, em tự giảm.")
        return _hoi_chu(f"Giảm ngân sách {ten} từ {tu} xuống {den} là giảm quá {giam}% một lần, em xin anh/chị duyệt.")
    if cap < 4:
        return _hoi_chu(f"Tăng ngân sách {ten} từ {tu} lên {den} cần anh/chị duyệt.")
    tang = nguong["tang_lan"]
    if (moi - cu) * 100 > tang * cu:
        return _hoi_chu(f"Tăng ngân sách {ten} từ {tu} lên {den} là tăng quá {tang}% một lần, em xin anh/chị duyệt.")
    goc = _goc_24h(conn, de_nghi.doi_tuong, now, cu)
    tang_24h = nguong["tang_24h"]
    if not _so_duong(goc) or (moi - goc) * 100 > tang_24h * goc:
        tu_goc = tien.viet(goc, tien_te) if isinstance(goc, int) else "số chưa rõ"
        return _hoi_chu(
            f"Tính cả các lần tăng trong 24 giờ qua thì ngân sách {ten} đi từ {tu_goc} lên {den},"
            f" quá {tang_24h}%, em xin anh/chị duyệt."
        )
    return _tu_lam(f"Tăng ngân sách {ten} từ {tu} lên {den}, trong mức được tự làm, em tự tăng.")


def _quyet_tao(conn: sqlite3.Connection, de_nghi: DeNghi, ten_tk: str, tien_te: str, chu_da_duyet: bool) -> KetLuan:
    """Tạo quảng cáo mới: nội dung công khai mang tên Trang, nên cấp nào cũng phải hỏi chủ."""
    so_moi = de_nghi.gia_tri_moi
    if de_nghi.tien_te.upper() != tien_te.upper() or not _so_duong(so_moi):
        return _tu_choi(f"Ngân sách của quảng cáo mới trên {ten_tk} không hợp lệ nên em không dựng.")
    tran, _ = _doc_nguong(conn, tien_te)
    if tran is None:
        return _tu_choi(f"Chưa có trần tiền cho tiền {tien_te} nên em không dựng quảng cáo mới.")
    if int(so_moi or 0) > tran:
        return _tu_choi(
            f"Ngân sách quảng cáo mới {tien.viet(int(so_moi or 0), tien_te)} mỗi ngày vượt trần "
            f"{tien.viet(tran, tien_te)} nên em không dựng."
        )
    if chu_da_duyet:
        return _tu_lam("Anh/chị đã duyệt quảng cáo mới này, em dựng và để tắt.")
    return _hoi_chu("Quảng cáo mới cần anh/chị xem nội dung và duyệt.")


def quyet(conn: sqlite3.Connection, de_nghi: DeNghi, cap: int, now: datetime, *, chu_da_duyet: bool = False) -> KetLuan:
    """Quyết đề nghị `de_nghi` của phòng đang ở cấp `cap` (dòng `chi-tien-quang-cao`). Không ghi gì vào `conn`."""
    now = _gio(now)
    loai = de_nghi.loai

    # 1. Dừng khẩn cấp.
    if _dang_dung_khan_cap(conn) and not (loai == "tat" and chu_da_duyet):
        return _tu_choi(
            "Văn phòng đang dừng khẩn cấp nên em không thay đổi quảng cáo nào, trừ lệnh tắt anh/chị đã duyệt."
        )

    # 2. Tài khoản, người đề nghị, đối tượng, tiền tệ.
    tk = conn.execute(
        "SELECT ten, nen_tang, tien_te, bat FROM qc_tai_khoan WHERE ma = ?", (de_nghi.tai_khoan,)
    ).fetchone()
    if tk is None:
        return _tu_choi(f"Em không tìm thấy tài khoản quảng cáo {de_nghi.tai_khoan} trong sổ nên không làm.")
    ten_tk = tk[0] or de_nghi.tai_khoan
    nen_tang = (tk[1] or "").lower()
    tien_te = tk[2] or ""
    if tk[3] != 1:
        return _tu_choi(f"Tài khoản quảng cáo {ten_tk} đang tắt trong văn phòng nên em không làm.")
    viec_cua_chu = de_nghi.vai == "chu" and chu_da_duyet and loai == "tat"  # chủ tự làm: không kiểm vai↔nền tảng
    if not viec_cua_chu and VAI_NEN_TANG.get(de_nghi.vai) != nen_tang:
        ten_nen_tang = _TEN_NEN_TANG.get(nen_tang, nen_tang or "này")
        return _tu_choi(
            f"Đề nghị này không đến từ người phụ trách quảng cáo {ten_nen_tang} nên em không sửa tài khoản {ten_tk}."
        )
    q = quyen.QUYEN_CUA_LOAI.get(loai)
    if de_nghi.vai != "chu" and q is not None and not quyen.co_quyen(conn, de_nghi.vai, de_nghi.tai_khoan, q):
        return _tu_choi(
            f"Anh/chị chưa giao quyền {quyen.TEN_QUYEN[q]} trên tài khoản {ten_tk} cho người phụ trách này nên em không làm."
        )
    if loai in ("tao", "tao_day_du"):
        return _quyet_tao(conn, de_nghi, ten_tk, tien_te, chu_da_duyet)
    dt = conn.execute(
        "SELECT tai_khoan, ten, cap, ngan_sach_ngay FROM qc_doi_tuong WHERE ma = ?", (de_nghi.doi_tuong,)
    ).fetchone()
    if dt is None:
        return _tu_choi(f"Em không tìm thấy {de_nghi.doi_tuong} trong sổ quảng cáo nên không làm.")
    ten = f'{_TEN_CAP.get(dt[2], "đối tượng")} "{dt[1] or de_nghi.doi_tuong}"'
    ngan_sach_dang_chay = dt[3]
    if dt[0] != de_nghi.tai_khoan:
        return _tu_choi(f"{_hoa(ten)} không thuộc tài khoản {ten_tk} nên em không làm.")
    if de_nghi.tien_te and de_nghi.tien_te.upper() != tien_te.upper():
        return _tu_choi(
            f"Đề nghị ghi tiền {de_nghi.tien_te} nhưng tài khoản {ten_tk} dùng {tien_te},"
            " em không làm để tránh nhầm tiền."
        )

    # 3. Chỉ đụng vào thứ văn phòng quản lý; chỉ làm loại việc đã biết, với số hợp lệ.
    if not so.la_quan_ly(conn, de_nghi.doi_tuong):
        return _tu_choi(f"{_hoa(ten)} không do văn phòng quản lý; em chỉ được đọc số, không được sửa.")
    if loai not in LOAI_TAT_CA:
        return _tu_choi(f"Em chưa được phép làm loại việc \"{loai}\" nên không làm.")
    if loai in ("ngan_sach", "gia_thau") and not _so_duong(de_nghi.gia_tri_moi):
        return _tu_choi(f"Số mới trong đề nghị cho {ten} không hợp lệ nên em không làm.")

    # 4. Ngân sách trọn đời (giai đoạn này không quy được ra ngày): không đụng tiền quanh nó; tắt thì luôn được.
    if loai not in ("tat", "xoa", "luu_tru") and _cay_co_tron_doi(conn, de_nghi.doi_tuong):
        return _tu_choi(f"{_hoa(ten)} hoặc mục trên, dưới nó dùng {_TRON_DOI} nên em không làm.")
    if loai == "bat" or (loai == "ngan_sach" and (
            ngan_sach_dang_chay is None or int(de_nghi.gia_tri_moi or 0) > int(ngan_sach_dang_chay))):
        if _tron_doi_dang_chay(conn, tien_te):
            return _tu_choi(
                f"Đang có quảng cáo tiền {tien_te} chạy bằng {_TRON_DOI} nên em không tăng ngân sách hay bật thêm."
            )

    # Trần giá thầu của Bảo vệ Nâng cao: chặn cả khi chủ đã duyệt.
    tran_thau = bao_ve.tran_gia_thau(conn, tien_te)
    if loai == "gia_thau" and tran_thau is not None and int(de_nghi.gia_tri_moi or 0) > tran_thau:
        return _tu_choi(
            f"Giá thầu mới {tien.viet(int(de_nghi.gia_tri_moi or 0), tien_te)} vượt trần giá thầu "
            f"{tien.viet(tran_thau, tien_te)} nên em không làm."
        )

    # Trần tiền (tắt và đổi giá thầu không làm tăng ngân sách ngày).
    tran, nguong = _doc_nguong(conn, tien_te)
    if loai in ("ngan_sach", "bat"):
        if tran is None:
            return _tu_choi(f"Chưa có trần tiền cho tiền {tien_te} nên em không đổi ngân sách hay bật quảng cáo.")
        if loai == "ngan_sach":
            moi = int(de_nghi.gia_tri_moi or 0)  # đã kiểm là số nguyên dương ở bước 3
            tong_sau = so.tong_ngan_sach_dang_chay(conn, tien_te, bo_qua=de_nghi.doi_tuong) + moi
            # Việc làm tổng nhỏ đi không bao giờ bị chặn vì trần (đang vượt trần thì vẫn phải giảm được).
            vuot = tong_sau > tran and tong_sau > so.tong_ngan_sach_dang_chay(conn, tien_te)
        else:  # bật: tính lại tổng như thể đối tượng đã chạy, không cộng hai lần thứ đang được tính
            tong_sau = so.tong_ngan_sach_dang_chay(conn, tien_te, gia_su_chay=de_nghi.doi_tuong)
            vuot = tong_sau > tran
        if vuot:
            return _tu_choi(
                f"Nếu làm thì tổng ngân sách mỗi ngày thành {tien.viet(tong_sau, tien_te)},"
                f" vượt trần {tien.viet(tran, tien_te)} nên em không làm."
            )

    if chu_da_duyet:
        if loai == "tat":
            return _tu_lam(f"Anh/chị đã duyệt tắt {ten}, em tắt.")
        return _tu_lam(f"Anh/chị đã duyệt việc này cho {ten} và nó không vượt trần tiền, em làm.")

    # 5. Nhịp ghi trên tài khoản; không chồng việc tự làm lên đối tượng đang chờ chủ trả lời.
    so_lan = _so_lan_ghi_10p(conn, de_nghi.tai_khoan, now)
    if so_lan >= nguong["ghi_10p"]:
        return _hoi_chu(
            f"Tài khoản {ten_tk} đã có {so_lan} lần thay đổi trong 10 phút qua,"
            " em xin anh/chị duyệt trước khi làm tiếp."
        )
    if loai != "tat" and _co_de_nghi_cho_chu(conn, de_nghi):
        return _hoi_chu(f"{_hoa(ten)} đang có một đề nghị khác chờ anh/chị duyệt, em xin anh/chị xem luôn đề nghị này.")

    # Việc mở rộng: xoá, lưu trữ, đổi đối tượng, đổi nội dung luôn hỏi chủ; sửa tên/giờ và nhân bản (bản sao để tắt,
    # không tốn tiền) tự làm từ cấp 3.
    if loai in _LUON_HOI_CHU:
        return _hoi_chu(f"Việc này với {ten} cần anh/chị xem và duyệt.")
    if loai in ("sua", "sao_chep"):
        if cap >= 3:
            return _tu_lam(f"Việc này với {ten} không làm tăng tiền chi, nằm trong quyền tự làm, em tự làm.")
        return _hoi_chu(f"Việc này với {ten} cần anh/chị duyệt.")

    # 6. Bảng cấp (spec 5.2).
    if cap not in (3, 4, 5):
        return _hoi_chu("Phòng quảng cáo chưa đủ cấp để tự thay đổi quảng cáo, em xin anh/chị duyệt.")
    if cap == 5:
        return _tu_lam(f"Việc này cho {ten} nằm trong trần tiền và trong quyền tự làm của phòng, em tự làm.")
    if loai == "tat":
        if khop_luat_tat(conn, de_nghi.doi_tuong, now):
            return _tu_lam(
                f"Số 3 ngày gần nhất của {ten} khớp luật tắt (tốn tiền mà ít hoặc không ra kết quả), em tự tắt."
            )
        return _hoi_chu(f"Số 3 ngày gần nhất của {ten} chưa khớp luật tắt, em xin anh/chị duyệt việc tắt.")
    if loai == "ngan_sach":
        return _ngan_sach_theo_cap(de_nghi, cap, ten, ngan_sach_dang_chay, tien_te, nguong, conn, now)
    if loai == "bat":
        if cap == 4 and _van_phong_da_tat(conn, de_nghi.doi_tuong, now):
            return _tu_lam(f"Văn phòng đã tắt {ten} trong 7 ngày qua, em tự bật lại.")
        return _hoi_chu(f"Bật {ten} cần anh/chị duyệt.")
    return _hoi_chu(f"Đổi giá thầu {ten} cần anh/chị duyệt.")
