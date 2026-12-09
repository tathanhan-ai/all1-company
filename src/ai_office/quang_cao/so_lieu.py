"""Thu số liệu quảng cáo, cầu chì tiền và báo cáo ngày của phòng quảng cáo. Không có AI trong đường này.

Cầu chì: mỗi tiền tệ có tối đa hai bậc mỗi ngày. Bậc 1 (chi hôm nay chạm trần) tắt những gì văn phòng vừa tăng
hoặc bật trong 24 giờ; bậc 2 (chi ≥ 1,2 × trần) tắt mọi đối tượng quản lý đang chạy. Đối tượng không quản lý
không bao giờ bị tắt, chỉ báo chủ.

"Hôm nay" của số liệu là ngày theo múi giờ của tài khoản quảng cáo (Meta ghi số liệu theo múi đó), lấy từ
`qc_tai_khoan.lech_gio_utc`; chưa rõ thì +7 (giờ Việt Nam).
"""

from __future__ import annotations

import json
import logging
import sqlite3
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone

from ai_office import so_duyet
from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import enqueue_web_instruction

from . import cap, de_nghi, so, tien
from .nen_tang.chung import LoiNenTang, NenTang
from .thuc_hien import bao_chu, bao_nguoi_cai_dat, ghi_doi_ben_ngoai, thuc_hien

_LOG = logging.getLogger(__name__)
VAI_HE_THONG = "he-thong"
LY_DO_CAU_CHI = "Cầu chì tiền: chi hôm nay đã chạm trần"
_NGUON_VAN_PHONG = ("tu_lam", "chu_duyet")
_GIO_NHIN_LAI = 24
_HE_SO_BAC_2 = 1.2
_LECH_GIO_MAC_DINH = 7.0
_TOI_DA_TEN = 20
_LUI_SAU_LOI = timedelta(seconds=60)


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


def _ngay_vn(now: datetime) -> date:
    return _gio(now).astimezone(VN_TZ).date()


def _ngay_theo_lech(now: datetime, lech: object) -> date:
    hop_le = isinstance(lech, (int, float)) and not isinstance(lech, bool) and -14 <= lech <= 14
    gio = float(lech) if hop_le else _LECH_GIO_MAC_DINH  # type: ignore[arg-type]
    return (_gio(now).astimezone(timezone.utc) + timedelta(hours=gio)).date()


def ngay_tai_khoan(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> date:
    """Hôm nay theo múi giờ của tài khoản quảng cáo (chưa rõ múi thì giờ Việt Nam)."""
    h = conn.execute("SELECT lech_gio_utc FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
    return _ngay_theo_lech(now, h[0] if h else None)


def _hom_nay_theo_tai_khoan(conn: sqlite3.Connection, tien_te: str, now: datetime) -> dict[str, date]:
    """{tài khoản: hôm nay của nó} cho mọi tài khoản cùng tiền tệ."""
    return {
        ma: _ngay_theo_lech(now, lech)
        for ma, lech in conn.execute(
            "SELECT ma, lech_gio_utc FROM qc_tai_khoan WHERE tien_te = ? ORDER BY ma", (tien_te,)
        ).fetchall()
    }


def _tong_ngay(
    conn: sqlite3.Connection, tien_te: str, ngay_tk: dict[str, date], *, chi_quan_ly: bool
) -> tuple[int, int]:
    """(chi, kết quả) của quảng cáo cùng tiền tệ; mỗi tài khoản chỉ lấy đúng ngày của nó trong `ngay_tk`."""
    ngay = sorted({d.isoformat() for d in ngay_tk.values()})
    if not ngay:
        return 0, 0
    hang = conn.execute(
        "SELECT s.doi_tuong, s.ngay, d.tai_khoan, s.chi, s.ket_qua FROM qc_so_lieu s "
        "JOIN qc_doi_tuong d ON d.ma = s.doi_tuong JOIN qc_tai_khoan t ON t.ma = d.tai_khoan "
        f"WHERE t.tien_te = ? AND d.cap = 'quang_cao' AND s.ngay IN ({','.join('?' * len(ngay))})",
        (tien_te, *ngay),
    ).fetchall()
    chi = ket_qua = 0
    for ma, n, tai_khoan, c, k in hang:
        d = ngay_tk.get(tai_khoan)
        if d is None or d.isoformat() != n or (chi_quan_ly and not so.la_quan_ly(conn, ma)):
            continue
        chi += int(c or 0)
        ket_qua += int(k or 0)
    return chi, ket_qua


# ---- thu ---------------------------------------------------------------------

def thu(conn: sqlite3.Connection, nen_tang: NenTang, tai_khoan: str, now: datetime) -> int:
    """Làm mới đối tượng và số liệu hôm qua, hôm nay của một tài khoản. Trả số dòng số liệu đã ghi."""
    now = _gio(now)
    try:
        ds = nen_tang.doi_tuong(tai_khoan)
        loai_kq = conn.execute("SELECT loai_ket_qua FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
        loai_kq = (loai_kq[0] if loai_kq and loai_kq[0] else "tin_nhan")
        hom_nay = ngay_tai_khoan(conn, tai_khoan, now)
        so_lieu_ds = nen_tang.so_lieu(tai_khoan, hom_nay - timedelta(days=1), hom_nay, loai_kq)
    except LoiNenTang as e:
        if e.loai == "xac_thuc":
            _loi_xac_thuc(conn, tai_khoan, now)
        raise

    thay = {d.ma for d in ds}
    for d in ds:
        ghi_doi_ben_ngoai(conn, tai_khoan, d.ma, d.trang_thai, now)
        conn.execute(
            "INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, gia_thau, "
            "ngan_sach_tron_doi, quan_ly, luc_doc) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?) "
            "ON CONFLICT(ma) DO UPDATE SET tai_khoan = excluded.tai_khoan, "
            "cap = excluded.cap, cha = excluded.cha, ten = excluded.ten, trang_thai = excluded.trang_thai, "
            "ngan_sach_ngay = excluded.ngan_sach_ngay, gia_thau = excluded.gia_thau, "
            "ngan_sach_tron_doi = excluded.ngan_sach_tron_doi, luc_doc = excluded.luc_doc",
            (d.ma, tai_khoan, d.cap, d.cha, d.ten, d.trang_thai, d.ngan_sach_ngay, d.gia_thau,
             d.ngan_sach_tron_doi, _iso(now)),
        )
    for (ma,) in conn.execute("SELECT ma FROM qc_doi_tuong WHERE tai_khoan = ?", (tai_khoan,)).fetchall():
        if ma not in thay:
            conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'KHONG_CON' WHERE ma = ?", (ma,))
    for s in so_lieu_ds:
        conn.execute(
            "INSERT OR REPLACE INTO qc_so_lieu (ngay, doi_tuong, chi, hien_thi, bam, ket_qua) VALUES (?, ?, ?, ?, ?, ?)",
            (s.ngay.isoformat(), s.doi_tuong, s.chi, s.hien_thi, s.bam, s.ket_qua),
        )
    conn.commit()
    return len(so_lieu_ds)


def _loi_xac_thuc(conn: sqlite3.Connection, tai_khoan: str, now: datetime) -> None:
    h = conn.execute("SELECT ket_noi_id FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
    if not h or h[0] is None:
        return
    conn.execute("UPDATE qc_ket_noi SET trang_thai = 'loi_xac_thuc', luc = ? WHERE id = ?", (_iso(now), h[0]))
    conn.commit()
    bao_nguoi_cai_dat(
        conn, int(h[0]),
        "Kết nối quảng cáo bị từ chối quyền truy cập khi em thu số liệu, cần cấp lại quyền.",
        now,
    )


# ---- cầu chì -----------------------------------------------------------------

def _trang_thai_doc(conn: sqlite3.Connection, khoa: str) -> dict | None:
    h = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (khoa,)).fetchone()
    if h is None:
        return None
    try:
        v = json.loads(h[0]) if h[0] else {}
    except (ValueError, TypeError):
        return {}
    return v if isinstance(v, dict) else {}


def _trang_thai_ghi(conn: sqlite3.Connection, khoa: str, gia_tri: dict) -> None:
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (khoa, json.dumps(gia_tri)),
    )
    conn.commit()


def _lan(trang_thai: dict | None) -> int:
    """Bậc cầu chì đã chạy hôm nay; trạng thái rỗng, hỏng hay lạ đều là 0 (cầu chì không bao giờ bị làm mù)."""
    lan = (trang_thai or {}).get("lan")
    return lan if isinstance(lan, int) and not isinstance(lan, bool) and lan in (1, 2) else 0


def _bao_ceo(conn: sqlite3.Connection, noi_dung: str) -> None:
    """Nhắn CEO. Không bao giờ ném lỗi: tin hỏng (quá dài...) không được chặn cầu chì; log chỉ ghi tên loại lỗi."""
    try:
        enqueue_web_instruction(conn, noi_dung, kind="he_thong")
    except Exception as e:  # noqa: BLE001
        _LOG.warning("Không gửi được tin cầu chì cho CEO: %s", type(e).__name__)


def _doi_tuong_dang_chay(conn: sqlite3.Connection, tien_te: str) -> list[tuple[str, str]]:
    """(ma, tai_khoan) của đối tượng đang ACTIVE thuộc tài khoản cùng tiền tệ."""
    return conn.execute(
        "SELECT d.ma, d.tai_khoan FROM qc_doi_tuong d JOIN qc_tai_khoan t ON t.ma = d.tai_khoan "
        "WHERE d.trang_thai = 'ACTIVE' AND t.tien_te = ? ORDER BY d.ma",
        (tien_te,),
    ).fetchall()


def _vua_tang_hoac_bat(conn: sqlite3.Connection, ma: str, moc: datetime) -> list[str | None]:
    """Vai đứng sau các lần tăng ngân sách hoặc bật đối tượng này đã xong trong 24 giờ; [] nếu không có lần nào.

    Phần tử None là lần có thật nhưng không rõ vai (đề nghị đã mất); vẫn tính là "có tăng".
    """
    hang = conn.execute(
        "SELECT o.loai, o.gia_tri_cu, o.gia_tri_moi, o.luc, d.vai FROM qc_so_thao_tac o "
        "LEFT JOIN qc_de_nghi d ON d.ma = o.de_nghi "
        "WHERE o.doi_tuong = ? AND o.trang_thai = 'xong' AND o.nguon IN ('tu_lam', 'chu_duyet') "
        "AND o.loai IN ('ngan_sach', 'bat') ORDER BY o.id",
        (ma,),
    ).fetchall()
    ra: list[str | None] = []
    for loai, cu, moi, luc, vai in hang:
        t = _doc_gio(luc)
        if t is None or t < moc:
            continue
        if loai == "ngan_sach" and not (isinstance(cu, int) and isinstance(moi, int) and moi > cu):
            continue
        ra.append(vai)
    return ra


def _vua_tat_thu(conn: sqlite3.Connection, ma: str, now: datetime) -> tuple[str, str | None] | None:
    """Lần tắt gần nhất của cầu chì cho đối tượng này (dòng sổ `tat`, nguồn `cau_chi`) chưa quá 60 giây thì trả
    (kết quả để báo, mã đề nghị) và vòng này bỏ qua đối tượng, bất kể đề nghị trước kết thúc thế nào. Không có
    dòng nào, đã quá 60 giây, hay không đọc được giờ (hoặc giờ ở tương lai) thì trả None: thử lại; dòng mới sẽ có
    giờ đúng nên không thành thử liên tục. Kết quả báo theo lần trước như `_tat_mot`: đề nghị bị huỷ (nó đã không
    chạy) hay đã tắt xong là `bo_qua`."""
    h = conn.execute(
        "SELECT o.trang_thai, o.luc, o.de_nghi, d.trang_thai FROM qc_so_thao_tac o "
        "LEFT JOIN qc_de_nghi d ON d.ma = o.de_nghi "
        "WHERE o.doi_tuong = ? AND o.loai = 'tat' AND o.nguon = 'cau_chi' ORDER BY o.id DESC LIMIT 1",
        (ma,),
    ).fetchone()
    if h is None:
        return None
    t = _doc_gio(h[1])
    if t is None or not timedelta(0) <= now - t < _LUI_SAU_LOI:
        return None
    if h[0] == "loi" and h[3] != "huy":
        return "loi", h[2]
    if h[0] in so.DANG_BAY:
        return "cho", h[2]
    return "bo_qua", h[2]


def _tat_mot(
    conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], tai_khoan: str, ma: str, dan_chung: str,
    now: datetime,
) -> tuple[str, str | None]:
    """Tắt một đối tượng bằng đề nghị hệ thống. Trả (kết quả, mã đề nghị); kết quả: xong | cho | loi | bo_qua.

    Cầu chì chạy mỗi vòng 5 giây: lần tắt gần nhất của nó cho đối tượng này chưa quá 60 giây thì bỏ qua đối tượng
    ở vòng này (không dồn lệnh lên nền tảng, không làm đầy nhịp ghi của tài khoản). Còn đề nghị `tu_lam` của hệ
    thống cho đối tượng này (lần trước lỗi tạm thời) thì thực hiện lại chính nó, không tạo đề nghị mới.
    `bo_qua`: không có gì để tắt (đề nghị bị huỷ vì trên nền tảng nó đã không chạy hoặc không còn; `thuc_hien` đã
    ghi trạng thái mới vào sổ đối tượng). Mọi lỗi (kể cả không lấy được nền tảng) được ghi nhận là `loi`, không ném
    ra ngoài.
    """
    code: str | None = None
    try:
        lui = _vua_tat_thu(conn, ma, now)
        if lui is not None:
            return lui
        h = conn.execute(
            "SELECT ma FROM qc_de_nghi WHERE vai = ? AND doi_tuong = ? AND loai = 'tat' AND trang_thai = 'tu_lam' "
            "ORDER BY ma LIMIT 1",
            (VAI_HE_THONG, ma),
        ).fetchone()
        code = h[0] if h else de_nghi.tao(
            conn, vai=VAI_HE_THONG, tai_khoan=tai_khoan, doi_tuong=ma, loai="tat", gia_tri_moi=0,
            ly_do=LY_DO_CAU_CHI, dan_chung=dan_chung, now=now, trang_thai="tu_lam",
        )["ma"]
        kq = thuc_hien(conn, nen_tang_cua(tai_khoan), code, nguon="cau_chi", now=now)
        if kq == "da_lam":
            return "xong", code
        if kq == "huy":
            return "bo_qua", code
        dong = conn.execute(
            "SELECT trang_thai FROM qc_so_thao_tac WHERE de_nghi = ? ORDER BY id DESC LIMIT 1", (code,)
        ).fetchone()
        return ("cho" if dong and dong[0] in ("da_gui", "khong_ro") else "loi"), code
    except Exception:  # noqa: BLE001 - một tài khoản hỏng không được chặn cầu chì của các tài khoản khác
        return "loi", code


def _muc_tieu(conn: sqlite3.Connection, tien_te: str, lan: int, moc: datetime) -> list[tuple[str, str, list]]:
    """(ma, tai_khoan, vai đã tăng/bật) các đối tượng còn ACTIVE mà bậc `lan` phải tắt."""
    ra: list[tuple[str, str, list]] = []
    thay: set[str] = set()
    for ma, tai_khoan in _doi_tuong_dang_chay(conn, tien_te):
        if not so.la_quan_ly(conn, ma):
            continue
        vai = _vua_tang_hoac_bat(conn, ma, moc)
        if vai:
            ra.append((ma, tai_khoan, vai))
            thay.add(ma)
    if lan >= 2:
        for ma, tai_khoan in conn.execute(
            "SELECT d.ma, d.tai_khoan FROM qc_doi_tuong d JOIN qc_tai_khoan t ON t.ma = d.tai_khoan "
            "WHERE d.quan_ly = 1 AND d.trang_thai = 'ACTIVE' AND t.tien_te = ? ORDER BY d.ma",
            (tien_te,),
        ).fetchall():
            if ma not in thay:
                ra.append((ma, tai_khoan, []))
    return ra


def _ten(conn: sqlite3.Connection, ma: str) -> str:
    h = conn.execute("SELECT ten FROM qc_doi_tuong WHERE ma = ?", (ma,)).fetchone()
    return f'"{h[0] if h and h[0] else ma}"'


class _TenTrongTin:
    """Nêu tên các mục trong MỘT tin cho CEO: cả tin (mọi danh sách cộng lại) tối đa 20 tên; phần còn lại của mỗi
    danh sách ghi "… và N mục khác" để tin luôn ngắn."""

    def __init__(self, conn: sqlite3.Connection) -> None:
        self._conn = conn
        self._con_lai = _TOI_DA_TEN

    def ds(self, ds: list[str]) -> str:
        neu = ds[:self._con_lai]
        self._con_lai -= len(neu)
        chuoi = ", ".join(_ten(self._conn, m) for m in neu)
        thua = len(ds) - len(neu)
        if thua:
            chuoi = f"{chuoi} … và {thua} mục khác" if chuoi else f"{thua} mục khác"
        return chuoi


def _noi_ket_qua(conn: sqlite3.Connection, ket_qua: dict[str, str]) -> str:
    xong = [m for m, k in ket_qua.items() if k == "xong"]
    cho = [m for m, k in ket_qua.items() if k == "cho"]
    loi = [m for m, k in ket_qua.items() if k == "loi"]
    ten = _TenTrongTin(conn)
    phan = []
    if xong:
        phan.append(f"Em đã tắt {len(xong)} mục: {ten.ds(xong)}.")
    if cho:
        phan.append("Đang chờ nền tảng xác nhận: " + ten.ds(cho) + ".")
    if loi:
        phan.append("Em chưa tắt được: " + ten.ds(loi) + ". Em sẽ thử lại ở lần kiểm tra sau.")
    if not phan:
        phan.append("Em không thấy mục nào cần tắt.")
    return " ".join(phan)


def _tin_chu_cau_chi(chi: int, tran: int, tien_te: str, lan: int, ket_qua: dict[str, str], ha_cap: bool) -> str:
    """Tin ngắn cho chủ, chỉ nói điều đã xảy ra theo `ket_qua`. Không dùng từ kỹ thuật bị `gui_chu` chặn."""
    xong = sum(1 for k in ket_qua.values() if k == "xong")
    cho = sum(1 for k in ket_qua.values() if k == "cho")
    loi = sum(1 for k in ket_qua.values() if k == "loi")
    if lan == 1:
        phan = [f"Em báo anh/chị: hôm nay quảng cáo đã chi {tien.viet(chi, tien_te)}, chạm trần "
                f"{tien.viet(tran, tien_te)} mỗi ngày."]
        if xong:
            phan.append(f"Em đã tắt {xong} mục vừa tăng hoặc bật trong 24 giờ qua.")
    else:
        phan = [f"Em báo anh/chị: chi hôm nay đã lên {tien.viet(chi, tien_te)}, vượt quá mức trần "
                f"{tien.viet(tran, tien_te)}. Em đang tắt mọi quảng cáo em quản lý."]
        if xong:
            phan.append(f"Em đã tắt {xong} mục.")
    if cho:
        phan.append(f"Có {cho} mục em đang xử lý, chờ nền tảng xác nhận.")
    if loi:
        phan.append(f"Có {loi} mục em chưa tắt được, em đã báo người cài đặt.")
    if lan == 1 and not (xong or cho or loi):
        phan.append("Em chưa thấy mục nào cần tắt, em đang theo dõi tiếp.")
    if ha_cap:
        phan.append("Em sẽ thận trọng hơn khi tự quyết.")
    return " ".join(phan)


def cau_chi(conn: sqlite3.Connection, nen_tang_cua: Callable[[str], NenTang], now: datetime) -> list[str]:
    """Chạy cầu chì tiền cho mọi tiền tệ có trần. Trả mã các đề nghị tắt đã làm xong (nền tảng xác nhận).

    Chi "hôm nay" cộng theo ngày của từng tài khoản. Khoá trạng thái theo ngày sớm nhất trong các tài khoản cùng
    tiền tệ (một múi giờ thì đúng ngày của tài khoản), để bậc đã chạy không bị xoá sớm. Trạng thái luôn được ghi
    trước khi nhắn CEO; tin nhắn hỏng không chặn cầu chì.
    """
    now = _gio(now)
    moc = now - timedelta(hours=_GIO_NHIN_LAI)
    xong: list[str] = []
    for tien_te, tran in conn.execute("SELECT tien_te, tran_ngay FROM qc_tran").fetchall():
        if not isinstance(tran, int) or tran <= 0:
            continue
        hom_nay = _hom_nay_theo_tai_khoan(conn, tien_te, now)
        ngay = (min(hom_nay.values()) if hom_nay else _ngay_vn(now)).isoformat()
        chi, _ = _tong_ngay(conn, tien_te, hom_nay, chi_quan_ly=True)
        tong, _ = _tong_ngay(conn, tien_te, hom_nay, chi_quan_ly=False)
        khoa = f"cau_chi:{tien_te}:{ngay}"
        trang_thai = _trang_thai_doc(conn, khoa)
        dan_chung = f"Chi hôm nay {tien.viet(chi, tien_te)}, trần ngày {tien.viet(tran, tien_te)}"

        lan_cu = _lan(trang_thai)
        if lan_cu == 0 and chi >= tran:
            lan = 1
        elif lan_cu == 1 and chi >= _HE_SO_BAC_2 * tran:
            lan = 2
        else:
            lan = lan_cu
        chuyen_bac = lan > lan_cu
        if lan >= 1:
            muc_tieu = _muc_tieu(conn, tien_te, lan, moc)
            if lan == 2:  # bậc 2 vẫn phải thử lại những gì bậc 1 chưa tắt được
                da = {m for m, _, _ in muc_tieu}
                muc_tieu += [t for t in _muc_tieu(conn, tien_te, 1, moc) if t[0] not in da]
            ket_qua: dict[str, str] = {}
            for ma, tai_khoan, _vai in muc_tieu:
                k, code = _tat_mot(conn, nen_tang_cua, tai_khoan, ma, dan_chung, now)
                if k == "bo_qua":
                    continue  # không có gì để tắt: không báo là đã tắt, cũng không báo là tắt hỏng
                ket_qua[ma] = k
                if k == "xong" and code:
                    xong.append(code)
            loi_moi = sorted(m for m, k in ket_qua.items() if k == "loi")
            loi_ghi = (trang_thai or {}).get("loi")
            loi_cu = sorted(m for m in loi_ghi if isinstance(m, str)) if isinstance(loi_ghi, list) else []
            vua_tat = [m for m, k in ket_qua.items() if k == "xong"]
            tin: list[str] = []
            ha_cap = False
            if chuyen_bac and lan == 1:
                vai_su_co: list[str] = []
                for _ma, _tk, vai in muc_tieu:
                    for v in vai:
                        if v and v != VAI_HE_THONG and v not in vai_su_co:
                            vai_su_co.append(v)
                for v in vai_su_co:
                    if cap.cap_hien_tai(conn, v) > 3:
                        ha_cap = True  # su_co sẽ hạ vai này về Lv.3
                    cap.su_co(conn, v, LY_DO_CAU_CHI, now)
                tin.append(
                    f"Em báo anh/chị: cầu chì tiền đã chạy, hôm nay em đã chi {tien.viet(chi, tien_te)}, chạm trần "
                    f"{tien.viet(tran, tien_te)} mỗi ngày. Với những mục vừa được tăng hoặc bật trong 24 giờ qua: "
                    + _noi_ket_qua(conn, ket_qua)
                )
            elif chuyen_bac:
                tin.append(
                    f"Em báo anh/chị: cầu chì tiền chạy bậc hai, chi hôm nay đã lên {tien.viet(chi, tien_te)}, vượt "
                    f"1,2 lần trần {tien.viet(tran, tien_te)}. Với mọi quảng cáo em đang quản lý: "
                    + _noi_ket_qua(conn, ket_qua)
                )
            else:
                phan: list[str] = []
                ten = _TenTrongTin(conn)
                if vua_tat:  # tắt lại trong im lặng là không được: mục nào vừa tắt cũng phải báo
                    phan.append(
                        f"Em báo anh/chị: cầu chì tiền vẫn đang giữ (chi hôm nay {tien.viet(chi, tien_te)}, trần "
                        f"{tien.viet(tran, tien_te)}), em vừa tắt thêm {len(vua_tat)} mục: {ten.ds(vua_tat)}."
                    )
                if loi_moi and loi_moi != loi_cu:
                    phan.append(
                        ("Em" if phan else "Em báo anh/chị: cầu chì tiền") + " vẫn chưa tắt được "
                        + ten.ds(loi_moi) + ". Em sẽ thử lại ở lần kiểm tra sau."
                    )
                if phan:
                    tin.append(" ".join(phan))
            if chuyen_bac or loi_moi != loi_cu:
                _trang_thai_ghi(conn, khoa, {"lan": lan, "luc": _iso(now), "loi": loi_moi})
            for noi_dung in tin:
                _bao_ceo(conn, noi_dung)
            if chuyen_bac:  # tin ngắn cho chủ qua Telegram, dựng từ kết quả thật của lần chạy này
                tk_cua = {m: tk for m, tk, _ in muc_tieu}
                try:
                    bao_chu(conn, _tin_chu_cau_chi(chi, tran, tien_te, lan, ket_qua, ha_cap), now)
                except Exception as e:  # noqa: BLE001 - tin cho chủ hỏng không chặn cầu chì
                    _LOG.warning("Không xếp được tin cầu chì cho chủ: %s", type(e).__name__)
                chua_xong = sorted(m for m, k in ket_qua.items() if k in ("loi", "cho"))
                if chua_xong:  # tin nói "đã báo người cài đặt" thì phải báo thật
                    try:
                        h = conn.execute("SELECT ket_noi_id FROM qc_tai_khoan WHERE ma = ?",
                                         (tk_cua[chua_xong[0]],)).fetchone()
                        if h and h[0] is not None:
                            bao_nguoi_cai_dat(
                                conn, int(h[0]),
                                f"Cầu chì tiền bậc {lan}: {len(chua_xong)} mục chưa tắt được hoặc đang chờ nền tảng "
                                f"xác nhận ({', '.join(chua_xong[:10])}). Máy sẽ thử lại ở lần kiểm tra sau.", now)
                    except Exception as e:  # noqa: BLE001
                        _LOG.warning("Không báo được người cài đặt về cầu chì: %s", type(e).__name__)

        khoa_bao = f"canh_bao_tran:{tien_te}:{ngay}"
        if tong >= tran and tong > chi and _trang_thai_doc(conn, khoa_bao) is None:
            _trang_thai_ghi(conn, khoa_bao, {"luc": _iso(now)})
            _bao_ceo(
                conn,
                f"Em báo anh/chị: tổng chi hôm nay của tài khoản, kể cả quảng cáo em không quản lý, là "
                f"{tien.viet(tong, tien_te)}, đã chạm trần {tien.viet(tran, tien_te)}. "
                "Em không tự tắt quảng cáo nào em không quản lý.",
            )
    return xong


# ---- báo cáo ngày ------------------------------------------------------------

def bao_cao_ngay(conn: sqlite3.Connection, ngay: date | None = None, *, now: datetime | None = None) -> dict:
    """Số liệu một ngày cho CEO: chi, kết quả theo tiền tệ; việc văn phòng tự làm; việc đang chờ chủ.

    `ngay` cho trước: ngày đó của mọi tài khoản. Bỏ trống: "hôm nay" của từng tài khoản theo múi giờ của nó
    (tính từ `now`, mặc định giờ hiện tại), nhãn ngày và việc tự làm theo ngày Việt Nam.
    Mỗi tiền tệ kèm `chi_ca_tai_khoan` (chi của mọi quảng cáo, kể cả không quản lý) và `vuot_tran`.
    """
    if ngay is None:
        now = _gio(now or so_duyet.bay_gio())
        nhan = _ngay_vn(now)

        def ngay_cua(tien_te: str, lui: int) -> dict[str, date]:
            return {tk: d - timedelta(days=lui) for tk, d in _hom_nay_theo_tai_khoan(conn, tien_te, now).items()}
    else:
        nhan = ngay

        def ngay_cua(tien_te: str, lui: int) -> dict[str, date]:
            return {
                tk: nhan - timedelta(days=lui)
                for (tk,) in conn.execute("SELECT ma FROM qc_tai_khoan WHERE tien_te = ?", (tien_te,)).fetchall()
            }

    theo_tien_te = []
    for (tien_te,) in conn.execute("SELECT DISTINCT tien_te FROM qc_tai_khoan WHERE tien_te IS NOT NULL ORDER BY tien_te"):
        hom = ngay_cua(tien_te, 0)
        chi, kq = _tong_ngay(conn, tien_te, hom, chi_quan_ly=True)
        chi_ca, _ = _tong_ngay(conn, tien_te, hom, chi_quan_ly=False)
        chi_truoc, _ = _tong_ngay(conn, tien_te, ngay_cua(tien_te, 1), chi_quan_ly=True)
        tran = conn.execute("SELECT tran_ngay FROM qc_tran WHERE tien_te = ?", (tien_te,)).fetchone()
        tran = tran[0] if tran else None
        theo_tien_te.append({
            "tien_te": tien_te,
            "chi": chi,
            "chi_hom_truoc": chi_truoc,
            "ket_qua": kq,
            "gia_moi_ket_qua": round(chi / kq) if kq > 0 else None,
            "tran": tran,
            "chi_ca_tai_khoan": chi_ca,
            "vuot_tran": isinstance(tran, int) and chi_ca >= tran,
        })
    tu_lam = []
    for ma, nguon, luc in conn.execute(
        "SELECT de_nghi, nguon, luc FROM qc_so_thao_tac WHERE trang_thai = 'xong' AND de_nghi IS NOT NULL "
        "AND nguon IN ('tu_lam', 'cau_chi') ORDER BY id"
    ).fetchall():
        t = _doc_gio(luc)
        if t is None or t.astimezone(VN_TZ).date() != nhan:
            continue
        tu_lam.append({"ma": ma, "cau": _cau(conn, ma), "nguon": nguon})
    cho_chu = [
        {"ma": ma, "cau": _cau(conn, ma)}
        for (ma,) in conn.execute("SELECT ma FROM qc_de_nghi WHERE trang_thai = 'cho_chu' ORDER BY luc_tao, ma").fetchall()
    ]
    # Việc chủ đã duyệt trong ngày (theo lúc duyệt, giờ Việt Nam) và kết cục của từng việc.
    chu_duyet = de_nghi.chu_duyet_trong_ngay(conn, nhan)
    return {"ngay": nhan.isoformat(), "theo_tien_te": theo_tien_te, "tu_lam": tu_lam, "cho_chu": cho_chu,
            "chu_duyet": chu_duyet}


def _cau(conn: sqlite3.Connection, ma: str) -> str:
    try:
        return de_nghi.mo_ta(conn, ma)
    except KeyError:
        return ma
