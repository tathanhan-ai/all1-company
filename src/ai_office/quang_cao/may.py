"""Máy quảng cáo: một vòng lặp duy nhất trên máy, lo mọi công ty có kết nối quảng cáo.

Mỗi vòng, với từng công ty: quyết đề nghị mới, thực hiện đề nghị chủ đã duyệt, áp lời chủ cho lên cấp,
đối soát thao tác chưa rõ, (theo nhịp) thu số liệu, rồi chạy cầu chì tiền (mọi vòng: cầu chì chỉ đọc SQLite trừ
khi có thứ phải tắt). Lỗi của một bước hay một công ty không làm dừng các bước/công ty khác. Mã truy cập chỉ đọc
từ kho chìa khoá, không bao giờ vào log hay kết quả; log chỉ ghi tên loại lỗi, không ghi nội dung ngoại lệ.
"""

from __future__ import annotations

import json
import logging
import logging.handlers
import os
import sqlite3
import sys
import time
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from ai_office import thong_bao
from ai_office.desktop_bridge import enqueue_web_instruction
from ai_office.so_duyet import HOAN_TAC_GIAY as GIAY_HOAN_TAC
from ai_office.so_duyet import VN_TZ, bay_gio, ensure_so_duyet_schema, trang_thai_bai
from ai_office.workspace_manager import list_registered_companies, resolve_registry_dir

from . import cap, de_nghi, doc_qua_may, khoa, luat, so, so_lieu, thuc_hien
from .nen_tang.chung import NenTang
from .nen_tang.meta import Meta

GOC_META = "https://graph.facebook.com"
_LOG = logging.getLogger("ai_office.quang_cao.may")
_LOG_GOC = "ai_office.quang_cao"  # log của mọi mô-đun phòng quảng cáo
_TOI_DA_CHU = 300
_LOG_TOI_DA_BYTE = 1024 * 1024
_LOG_SO_BAN = 3


def _duong_dan_db(workspace_path: object) -> Path:
    return Path(str(workspace_path)) / ".memory" / "office_brain.db"


def _mo(duong: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(duong, timeout=30)
    conn.execute("PRAGMA busy_timeout = 30000")
    return conn


def _co_ket_noi(duong: Path) -> bool:
    if not duong.is_file():
        return False
    try:
        conn = _mo(duong)
    except sqlite3.Error:
        return False
    try:
        return conn.execute("SELECT 1 FROM qc_ket_noi WHERE trang_thai = 'hoat_dong' LIMIT 1").fetchone() is not None
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def _co_de_nghi_mo(duong: Path) -> bool:
    """Sổ còn đề nghị `moi` hay `cho_chu` (việc có thể hết hạn và phải báo)."""
    if not duong.is_file():
        return False
    try:
        conn = _mo(duong)
    except sqlite3.Error:
        return False
    try:
        return conn.execute(
            "SELECT 1 FROM qc_de_nghi WHERE trang_thai IN ('moi', 'cho_chu') LIMIT 1"
        ).fetchone() is not None
    except sqlite3.Error:
        return False
    finally:
        conn.close()


def _cac_cong_ty() -> list[tuple[str, Path]]:
    ra: list[tuple[str, Path]] = []
    for slug, thong_tin in sorted((list_registered_companies().get("companies") or {}).items()):
        wp = thong_tin.get("workspace_path") if isinstance(thong_tin, dict) else None
        if wp:
            ra.append((slug, _duong_dan_db(wp)))
    return ra


def _chia_cong_ty() -> tuple[list[tuple[str, Path]], list[tuple[str, Path]]]:
    """(có kết nối hoạt động, chỉ còn đề nghị chờ hết hạn): một lượt đọc sổ cho mỗi công ty."""
    co: list[tuple[str, Path]] = []
    het_han: list[tuple[str, Path]] = []
    for slug, duong in _cac_cong_ty():
        if _co_ket_noi(duong):
            co.append((slug, duong))
        elif _co_de_nghi_mo(duong):
            het_han.append((slug, duong))
    return co, het_han


def cong_ty_co_ket_noi() -> list[tuple[str, Path]]:
    """Các công ty trên máy có ít nhất một kết nối quảng cáo đang hoạt động."""
    return _chia_cong_ty()[0]


def cong_ty_chi_het_han() -> list[tuple[str, Path]]:
    """Công ty không còn kết nối nào hoạt động (mã bị thu hồi...) mà còn đề nghị mở: vẫn phải cho hết hạn và báo kết
    cục (chủ đã duyệt mà việc không làm được thì chủ phải biết), dù không gửi được gì lên nền tảng."""
    return _chia_cong_ty()[1]


def nen_tang_cua(conn: sqlite3.Connection) -> Callable[[str], NenTang]:
    """Tài khoản -> máy khách của đúng kết nối của nó. Nhớ máy khách trong phạm vi một vòng (một lần gọi hàm này)."""
    nho: dict[int, NenTang] = {}

    def lay(tai_khoan: str) -> NenTang:
        h = conn.execute(
            "SELECT k.id, k.trang_thai, k.tep_khoa, k.nen_tang FROM qc_tai_khoan t "
            "JOIN qc_ket_noi k ON k.id = t.ket_noi_id WHERE t.ma = ?",
            (tai_khoan,),
        ).fetchone()
        if h is None:
            raise RuntimeError(f"Tài khoản quảng cáo {tai_khoan} chưa gắn với kết nối nào")
        kn_id, trang_thai, tep_khoa, nen = h
        if trang_thai != "hoat_dong":
            raise RuntimeError(f"Kết nối {kn_id} không hoạt động")
        if kn_id in nho:
            return nho[kn_id]
        if nen != "meta":
            raise RuntimeError(f"Kết nối {kn_id}: nền tảng {nen} chưa hỗ trợ")
        if not tep_khoa:
            raise RuntimeError(f"Kết nối {kn_id} chưa có chìa khoá")
        nho[kn_id] = Meta(khoa.doc_token(tep_khoa), goc=GOC_META)
        return nho[kn_id]

    return lay


def _chu_loi(buoc: str, e: BaseException) -> str:
    """Dòng lỗi cho kết quả trả về (người cài đặt xem khi chạy --mot-vong). Không dùng cho log."""
    noi = " ".join(str(e).split())[:_TOI_DA_CHU]
    return f"{buoc}: {type(e).__name__}: {noi}".rstrip(": ")


def _ghi_loi(ket_qua: dict, buoc: str, e: BaseException) -> None:
    """Ghi lỗi vào kết quả; log chỉ nhận bước và tên loại lỗi (lời của nền tảng không vào log)."""
    ket_qua["loi"].append(_chu_loi(buoc, e))
    ket_qua.setdefault("loai_loi", []).append(f"{buoc}: {type(e).__name__}")


def _cho_phep_len_cap(conn: sqlite3.Connection, now: datetime) -> list[str]:
    """Lời chủ cho lên Lv.4/Lv.5 (`QC-CAP-<vai>-<cấp>` đã đồng ý): áp khi vai chưa ở cấp đó. Trả các lần lên được."""
    da_len: list[str] = []
    for vai in luat.VAI_NEN_TANG:
        for n in (4, 5):
            ma_bai = f"QC-CAP-{vai}-{n}"
            if cap.cap_hien_tai(conn, vai) >= n or trang_thai_bai(conn, ma_bai, "cap") != "dong_y":
                continue
            luc = conn.execute(
                "SELECT luc FROM owner_approvals WHERE ma_bai = ? AND ma_bam = 'cap' AND hanh_dong = 'dong_y' "
                "ORDER BY id DESC LIMIT 1",
                (ma_bai,),
            ).fetchone()
            try:
                t = datetime.fromisoformat(luc[0]) if luc else None
            except ValueError:
                t = None
            if t is not None and t.tzinfo is None:
                t = t.replace(tzinfo=now.tzinfo)
            if t is not None and now - t > timedelta(seconds=GIAY_HOAN_TAC):  # qua 10 giây hoàn tác mới áp
                kq = cap.len_cap_co_chu(conn, vai, n, now)
                if kq.get("ok"):
                    da_len.append(f"{vai}:{n}")
    return da_len


def _thu_so_lieu(conn: sqlite3.Connection, nt_cua: Callable[[str], NenTang], now: datetime, ket_qua: dict) -> int:
    tong = 0
    tai_khoan = conn.execute(
        "SELECT t.ma FROM qc_tai_khoan t JOIN qc_ket_noi k ON k.id = t.ket_noi_id "
        "WHERE t.bat = 1 AND k.trang_thai = 'hoat_dong' ORDER BY t.ma"
    ).fetchall()
    for (ma,) in tai_khoan:
        try:
            tong += so_lieu.thu(conn, nt_cua(ma), ma, now)
        except Exception as e:  # noqa: BLE001 - mỗi tài khoản tự cô lập
            _ghi_loi(ket_qua, f"thu số liệu {ma}", e)
    return tong


GIO_LUOT = (9, 14, 20)  # ba lượt làm việc mỗi ngày của phòng quảng cáo (giờ Việt Nam)
_LUOT_TOI_DA_TRE = timedelta(hours=2)  # lượt trễ quá mức này (máy tắt) thì bỏ, không bù
TEXT_LUOT = (
    "Lượt làm việc quảng cáo {gio} giờ. Tạo phiếu cho vai facebook-ads bằng tao_viec_con (nguoi_nhan=\"facebook-ads\", "
    "loai_phieu=\"le\", loai_viec=\"doc-so-quang-cao-facebook\", tieu_de \"Đọc số quảng cáo Facebook lượt {gio} giờ\"): "
    "vai đọc số bằng qc_so_lieu và qc_doi_tuong, xem kết quả các đề nghị trước bằng qc_trang_thai và qc_hoc. Bản đọc số đã chấm "
    "mà cần tắt, bật, đổi ngân sách hay giá thầu thì tạo phiếu thứ hai bằng tao_viec_con cho facebook-ads với "
    "loai_viec=\"de-xuat-ngan-sach-facebook\" (dau_vao là bản đọc số): sau khi phiếu đó qua chấm chéo, vai đề nghị bằng "
    "qc_de_nghi, mỗi đề nghị một thay đổi, kèm lý do và số đã dùng. Phiếu đề xuất đã chấm đạt mà vai chưa gửi đề nghị "
    "thì nhắn vai gửi. Xong thì báo lại ngắn gọn cho chủ những gì cần biết. "
    "Không tự tắt, bật hay đổi tiền ngoài các công cụ qc_*."
)


def _co_tai_khoan_bat(conn: sqlite3.Connection) -> bool:
    return conn.execute(
        "SELECT 1 FROM qc_tai_khoan t JOIN qc_ket_noi k ON k.id = t.ket_noi_id "
        "WHERE t.bat = 1 AND k.trang_thai = 'hoat_dong' LIMIT 1"
    ).fetchone() is not None


def _xep_luot(conn: sqlite3.Connection, now: datetime) -> list[str]:
    """Xếp lệnh `he_thong` cho CEO ở các lượt 9h, 14h, 20h (giờ VN) chưa xếp hôm nay. Trả các lượt vừa xếp."""
    if not _co_tai_khoan_bat(conn) or luat.dang_dung_khan_cap(conn):
        return []
    gio_vn = now.astimezone(VN_TZ) if now.tzinfo else now.replace(tzinfo=VN_TZ)
    xep: list[str] = []
    for h in GIO_LUOT:
        moc = gio_vn.replace(hour=h, minute=0, second=0, microsecond=0)
        if not (moc <= gio_vn <= moc + _LUOT_TOI_DA_TRE):
            continue
        khoa_tt = f"luot:{moc.date().isoformat()}:{h:02d}"
        if conn.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = ?", (khoa_tt,)).fetchone():
            continue
        enqueue_web_instruction(
            conn, TEXT_LUOT.format(gio=h), kind="he_thong", meta={"vai": "facebook-ads", "buoc": f"quang-cao-{h:02d}"}
        )
        conn.execute("INSERT OR IGNORE INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?)", (khoa_tt, gio_vn.isoformat()))
        conn.commit()
        xep.append(f"{h:02d}")
    return xep


Gui = Callable[[str], object]


def _lay_va_xoa(conn: sqlite3.Connection, khoa_tt: str) -> list[dict]:
    """Đọc rồi xoá một khoá danh sách tin của `qc_trang_thai`. Gửi sau khi xoá: gửi hỏng thì bỏ, không thử dồn."""
    hang = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (khoa_tt,)).fetchone()
    if hang is None:
        return []
    conn.execute("DELETE FROM qc_trang_thai WHERE khoa = ?", (khoa_tt,))
    conn.commit()
    try:
        ds = json.loads(hang[0]) if hang[0] else []
    except ValueError:
        return []
    return [d for d in ds if isinstance(d, dict)] if isinstance(ds, list) else []


def _ten_hien_thi(slug: str) -> str:
    """Tên hiển thị của công ty trong sổ đăng ký máy; không có thì dùng slug."""
    try:
        tt = (list_registered_companies().get("companies") or {}).get(slug)
        ten = str(tt.get("display_name") or "").strip() if isinstance(tt, dict) else ""
    except Exception:  # noqa: BLE001
        ten = ""
    return ten or slug


def _chuyen_tin(
    conn: sqlite3.Connection,
    gui_nguoi_cai_dat: Gui | None,
    gui_chu: Gui | None,
    da_gui: set[tuple[str, str]],
    ten_cong_ty: str = "",
) -> None:
    """Chuyển tin xếp hàng sang kênh Telegram: tin kỹ thuật cho người cài đặt, tin ngắn cho chủ.

    Mỗi tin gửi một lần; tin giống hệt của cùng một công ty trong một vòng chỉ gửi một lần. Tin cho người cài đặt
    đứng sau nhãn `[tên công ty]` để biết tin của công ty nào. Kênh chưa cấu hình
    (hàm gửi trả False) hay gửi lỗi thì bỏ, không thử lại. Log chỉ ghi tên loại lỗi.
    """
    for khoa_tt, kenh, gui in (
        ("bao_nguoi_cai_dat", "nguoi_cai_dat", gui_nguoi_cai_dat or thong_bao.gui_nguoi_cai_dat),
        ("bao_chu", "chu", gui_chu or thong_bao.gui_chu),
    ):
        try:
            ds = _lay_va_xoa(conn, khoa_tt)
        except Exception as e:  # noqa: BLE001
            _LOG.warning("đọc tin %s: %s", kenh, type(e).__name__)
            continue
        for d in ds:
            noi_dung = str(d.get("noi_dung") or "").strip()
            if not noi_dung or (kenh, noi_dung) in da_gui:
                continue
            da_gui.add((kenh, noi_dung))
            if kenh == "nguoi_cai_dat" and ten_cong_ty:
                noi_dung = f"[{ten_cong_ty}] {noi_dung}"
            try:
                gui(noi_dung)
            except Exception as e:  # noqa: BLE001 - kênh hỏng (hay từ cấm với tin cho chủ) không chặn máy
                _LOG.warning("gửi tin %s: %s", kenh, type(e).__name__)


def _lay_co_thu_ngay(conn: sqlite3.Connection) -> bool:
    """Chủ vừa nối hay đổi cài đặt trên web: thu số ngay vòng này (cờ `thu_ngay`, dùng một lần)."""
    if conn.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = 'thu_ngay'").fetchone() is None:
        return False
    conn.execute("DELETE FROM qc_trang_thai WHERE khoa = 'thu_ngay'")
    conn.commit()
    return True


def _mot_cong_ty(
    duong: Path,
    now: datetime,
    thu_so: bool,
    gui_nguoi_cai_dat: Gui | None = None,
    gui_chu: Gui | None = None,
    ten_cong_ty: str = "",
    *,
    chi_het_han: bool = False,
) -> dict:
    """Một vòng cho một công ty. `chi_het_han`: công ty không còn kết nối hoạt động, chỉ cho đề nghị hết hạn, báo
    kết cục và chuyển tin (không gọi nền tảng)."""
    ket_qua: dict = {"loi": []}
    try:
        conn = _mo(duong)
    except Exception as e:  # noqa: BLE001
        _ghi_loi(ket_qua, "mở sổ", e)
        return ket_qua
    try:
        so.ensure_schema(conn)
        ensure_so_duyet_schema(conn)
        conn.commit()
        nt_cua = nen_tang_cua(conn)

        def buoc(ten: str, ham: Callable[[], object]) -> object:
            try:
                return ham()
            except Exception as e:  # noqa: BLE001 - mỗi bước tự cô lập
                _ghi_loi(ket_qua, ten, e)
                try:
                    conn.rollback()
                except sqlite3.Error:
                    pass
                return None

        if chi_het_han:
            ket_qua["het_han"] = buoc("hết hạn đề nghị", lambda: de_nghi.het_han_qua_gio(conn, now))
        else:
            ket_qua["luot"] = buoc("xếp lượt làm việc", lambda: _xep_luot(conn, now))
            ket_qua["moi"] = buoc("xử lý đề nghị mới", lambda: de_nghi.xu_ly_moi(conn, nt_cua, now))
            ket_qua["duyet"] = buoc("thực hiện đề nghị đã duyệt", lambda: de_nghi.xu_ly_duyet(conn, nt_cua, now))
            ket_qua["len_cap"] = buoc("lên cấp theo lời chủ", lambda: _cho_phep_len_cap(conn, now))
            ket_qua["doi_soat"] = buoc("đối soát", lambda: thuc_hien.doi_soat(conn, nt_cua, now))
            ket_qua["doc"] = buoc("đọc cho nhân sự", lambda: doc_qua_may.xu_ly(conn, nt_cua, now))
            if thu_so or _lay_co_thu_ngay(conn):
                ket_qua["thu"] = buoc("thu số liệu", lambda: _thu_so_lieu(conn, nt_cua, now, ket_qua))
            # Cầu chì chạy mọi vòng: bỏ vòng nào là chậm tắt (và đối tượng vừa bị bật lại chạy thêm cả giờ).
            ket_qua["cau_chi"] = buoc("cầu chì tiền", lambda: so_lieu.cau_chi(conn, nt_cua, now))
        # Sau mọi bước có thể đổi trạng thái đề nghị, trước khi chuyển tin: tin cho chủ đi ngay trong vòng này.
        ket_qua["ket_cuc"] = buoc("báo kết cục", lambda: de_nghi.bao_ket_cuc(conn, now))
        buoc("chuyển tin", lambda: _chuyen_tin(conn, gui_nguoi_cai_dat, gui_chu, set(), ten_cong_ty))
    finally:
        conn.close()
    return ket_qua


def mot_vong(
    now: datetime, *, thu_so: bool, gui_nguoi_cai_dat: Gui | None = None, gui_chu: Gui | None = None
) -> dict:
    """Một vòng cho mọi công ty có kết nối. Trả {"cong_ty": {slug: {"loi": [...], ...}}, "loi": [...]}.

    Công ty mất hết kết nối hoạt động mà còn đề nghị mở chỉ được cho hết hạn và báo kết cục; kết quả của chúng nằm ở
    `"chi_het_han"`, không tính vào số công ty của lệnh `chay --mot-vong`."""
    ra: dict = {"cong_ty": {}, "chi_het_han": {}, "loi": []}
    try:
        ds, ds_het_han = _chia_cong_ty()
    except Exception as e:  # noqa: BLE001
        ra["loi"].append(_chu_loi("đọc danh sách công ty", e))
        _LOG.warning("đọc danh sách công ty: %s", type(e).__name__)
        return ra
    for nhom, danh_sach, chi_het_han in (("cong_ty", ds, False), ("chi_het_han", ds_het_han, True)):
        for slug, duong in danh_sach:
            try:
                ra[nhom][slug] = _mot_cong_ty(duong, now, thu_so, gui_nguoi_cai_dat, gui_chu, _ten_hien_thi(slug),
                                              chi_het_han=chi_het_han)
            except Exception as e:  # noqa: BLE001
                ra[nhom][slug] = {"loi": []}
                _ghi_loi(ra[nhom][slug], "công ty", e)
            for dong in ra[nhom][slug].get("loai_loi", []):
                _LOG.warning("%s: %s", slug, dong)
    return ra


def _lay_khoa_mot_ban():
    """Giữ khoá một bản của máy quảng cáo. Trả tệp đang giữ khoá, hoặc None nếu bản khác đang giữ."""
    thu_muc = resolve_registry_dir() / "state"
    thu_muc.mkdir(parents=True, exist_ok=True)
    f = open(thu_muc / "quang-cao.lock", "a+b")  # noqa: SIM115 - giữ mở suốt đời tiến trình
    try:
        f.seek(0)
        if sys.platform == "win32":
            import msvcrt

            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f


def _cau_hinh_log() -> None:
    """Log của máy (mọi mô-đun phòng quảng cáo) vào `logs/quang-cao.log`, xoay vòng 1 MB × 3, UTF-8."""
    goc = logging.getLogger(_LOG_GOC)
    thu_muc = resolve_registry_dir() / "logs"
    thu_muc.mkdir(parents=True, exist_ok=True)
    tep = os.path.abspath(thu_muc / "quang-cao.log")
    for h in goc.handlers:
        if isinstance(h, logging.handlers.RotatingFileHandler) and h.baseFilename == tep:
            return
    h = logging.handlers.RotatingFileHandler(tep, maxBytes=_LOG_TOI_DA_BYTE, backupCount=_LOG_SO_BAN, encoding="utf-8")
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    goc.addHandler(h)
    if goc.level == logging.NOTSET or goc.level > logging.INFO:
        goc.setLevel(logging.INFO)


def chay(*, vong_giay: int = 5, thu_so_phut: int = 60) -> None:
    """Chạy mãi. Có bản khác đang chạy thì thoát ngay (mã 0)."""
    giu = _lay_khoa_mot_ban()
    if giu is None:
        return
    try:
        _cau_hinh_log()
    except Exception as e:  # noqa: BLE001 - không có log tệp vẫn phải chạy: cầu chì tiền không được dừng vì log
        _LOG.warning("không mở được log tệp, chạy tiếp không có log tệp: %s", type(e).__name__)
    lan_thu_cuoi: float | None = None
    while True:
        thu = lan_thu_cuoi is None or time.monotonic() - lan_thu_cuoi >= thu_so_phut * 60
        try:
            mot_vong(bay_gio(), thu_so=thu)
        except Exception as e:  # noqa: BLE001 - vòng lặp không bao giờ chết vì một lỗi
            _LOG.warning("vòng lỗi: %s", type(e).__name__)
        if thu:
            lan_thu_cuoi = time.monotonic()
        time.sleep(max(1, vong_giay))
