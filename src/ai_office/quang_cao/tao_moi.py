"""Tạo quảng cáo tin nhắn (Messenger) mới: kiểm nội dung đề nghị, rồi dựng chiến dịch, nhóm, mẫu, quảng cáo.

Chiến dịch luôn tạo ở trạng thái TẮT nên dựng xong chưa tốn tiền; bật là một đề nghị riêng. Lời duyệt của chủ gắn với
mã bám tính trên toàn bộ nội dung, kể cả mã băm của tệp ảnh, video: đổi một chữ hay thay tệp thì lời duyệt cũ hết giá trị.

Dựng gồm nhiều lệnh ghi nên có thể đứt giữa chừng. Tiến trình nằm ở `qc_de_nghi.tien_trinh`; tên bước được ghi TRƯỚC khi
gửi lệnh. Vòng sau thấy bước dở thì tìm trên nền tảng theo mã đề nghị (nằm trong tên) trước khi gửi lại, nên không tạo trùng.
"""

from __future__ import annotations

import hashlib
import json
import logging
import sqlite3
import unicodedata
from collections.abc import Callable
from datetime import datetime, timedelta
from pathlib import Path

from . import tien
from .nen_tang.chung import LoiNenTang, NenTang

_LOG = logging.getLogger(__name__)
_ANH = (".jpg", ".jpeg", ".png")
_VIDEO = (".mp4",)
_TOI_DA_ANH = 30 * 1024 * 1024
_TOI_DA_VIDEO = 200 * 1024 * 1024  # đọc cả tệp vào bộ nhớ; reel của văn phòng khoảng 25 MB
_LUI = {"mang": 60, "xac_thuc": 60, "gioi_han": 300}
_LUI_VIDEO = 10  # nền tảng đang xử lý video
_TRUONG = {"ten", "tep", "loi_chinh", "tieu_de", "ngan_sach_ngay", "tuoi_tu", "tuoi_den", "gioi_tinh", "khu_vuc"}
GIOI_TINH = ("tat_ca", "nam", "nu")
LY_DO_BAT = "Quảng cáo mới đã dựng xong và đang tắt; bật lên thì bắt đầu chi tiền"


def goc_cong_ty(conn: sqlite3.Connection) -> Path:
    """Thư mục công ty, suy từ chỗ đặt sổ (`<công ty>/.memory/office_brain.db`)."""
    for _, ten, tep in conn.execute("PRAGMA database_list").fetchall():
        if ten == "main" and tep:
            return Path(tep).resolve().parent.parent
    raise ValueError("Sổ này không nằm trong thư mục công ty nào.")


def _tep_hop_le(goc: Path, duong: object) -> Path:
    if not isinstance(duong, str) or not duong.strip():
        raise ValueError("Thiếu tệp ảnh hoặc video (đường dẫn trong thanh-pham/).")
    kho = (goc / "thanh-pham").resolve()
    tep = (goc / duong.strip()).resolve()
    if not tep.is_relative_to(kho) or not tep.is_file():
        raise ValueError(f"Không thấy tệp {duong} trong thanh-pham/.")
    duoi = tep.suffix.lower()
    if duoi not in _ANH + _VIDEO:
        raise ValueError("Tệp quảng cáo phải là ảnh .jpg, .png hoặc video .mp4.")
    if tep.stat().st_size > (_TOI_DA_VIDEO if duoi in _VIDEO else _TOI_DA_ANH):
        raise ValueError(f"Tệp {duong} quá nặng để làm quảng cáo.")
    return tep


def _bam_tep(tep: Path) -> str:
    with tep.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def _chu(c: dict, khoa: str, ten: str, toi_da: int) -> str:
    v = c.get(khoa)
    v = unicodedata.normalize("NFC", v).strip() if isinstance(v, str) else ""
    if not v or len(v) > toi_da:
        raise ValueError(f"{ten} phải có chữ và không quá {toi_da} ký tự.")
    return v


def _la_so(x: object, kieu: tuple = (int,)) -> bool:
    return isinstance(x, kieu) and not isinstance(x, bool)


def _khu_vuc(ds: object) -> list[dict]:
    if ds in (None, []):
        return []
    if not isinstance(ds, list) or len(ds) > 10:
        raise ValueError("khu_vuc là danh sách tối đa 10 điểm; bỏ trống là toàn quốc.")
    ra = []
    for d in ds:
        if not isinstance(d, dict) or set(d) - {"ten", "vi_do", "kinh_do", "ban_kinh_km"}:
            raise ValueError("Mỗi điểm của khu_vuc gồm ten, vi_do, kinh_do, ban_kinh_km.")
        vi, kinh, km = d.get("vi_do"), d.get("kinh_do"), d.get("ban_kinh_km")
        if not (_la_so(vi, (int, float)) and _la_so(kinh, (int, float)) and 8 <= vi <= 24 and 102 <= kinh <= 115):
            raise ValueError("Toạ độ khu_vuc phải nằm ở Việt Nam.")
        if not (_la_so(km) and 1 <= km <= 80):
            raise ValueError("ban_kinh_km phải từ 1 đến 80.")
        ra.append({"ten": _chu(d, "ten", "Tên khu vực", 60), "vi_do": vi, "kinh_do": kinh, "ban_kinh_km": km})
    return ra


def kiem(conn: sqlite3.Connection, tai_khoan: str, c: object) -> dict:
    """Nội dung quảng cáo đã chuẩn hoá (kèm Trang của tài khoản và mã băm tệp). Sai thì ValueError tiếng Việt."""
    if not isinstance(c, dict):
        raise ValueError("Tạo quảng cáo cần cau_hinh: ten, tep, loi_chinh, tieu_de, ngan_sach_ngay, tuoi_tu, tuoi_den.")
    la = set(c) - _TRUONG
    if la:
        raise ValueError(f"cau_hinh có trường lạ: {', '.join(sorted(map(str, la)))}.")
    trang = conn.execute("SELECT trang_id, trang_ten FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
    if not trang or not trang[0]:
        raise ValueError("Tài khoản này chưa gắn Trang Facebook; người cài đặt chạy lệnh quang-cao trang trước.")
    if not (_la_so(c.get("ngan_sach_ngay")) and c["ngan_sach_ngay"] > 0):
        raise ValueError("ngan_sach_ngay phải là số nguyên lớn hơn 0.")
    tu, den = c.get("tuoi_tu"), c.get("tuoi_den")
    if not (_la_so(tu) and _la_so(den) and 18 <= tu <= den <= 65):
        raise ValueError("Tuổi người xem phải từ 18 đến 65, tuoi_tu không lớn hơn tuoi_den.")
    if c.get("gioi_tinh", "tat_ca") not in GIOI_TINH:
        raise ValueError(f"gioi_tinh là một trong: {', '.join(GIOI_TINH)}.")
    goc = goc_cong_ty(conn)
    tep = _tep_hop_le(goc, c.get("tep"))
    return {
        "ten": _chu(c, "ten", "Tên quảng cáo", 80),
        "tep": tep.relative_to(goc).as_posix(),
        "tep_bam": _bam_tep(tep),
        "loi_chinh": _chu(c, "loi_chinh", "Lời quảng cáo", 2000),
        "tieu_de": _chu(c, "tieu_de", "Tiêu đề", 100),
        "ngan_sach_ngay": c["ngan_sach_ngay"],
        "tuoi_tu": tu,
        "tuoi_den": den,
        "gioi_tinh": c.get("gioi_tinh", "tat_ca"),
        "khu_vuc": _khu_vuc(c.get("khu_vuc")),
        "trang_id": trang[0],
        "trang_ten": trang[1] or "",
    }


def doc_cau_hinh(conn: sqlite3.Connection, ma: str) -> dict:
    h = conn.execute("SELECT cau_hinh FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()
    try:
        v = json.loads(h[0]) if h and h[0] else {}
    except ValueError:
        v = {}
    return v if isinstance(v, dict) else {}


def la_video(c: dict) -> bool:
    return Path(str(c.get("tep", ""))).suffix.lower() in _VIDEO


def ai_xem(c: dict) -> str:
    gioi = {"nam": "nam ", "nu": "nữ "}.get(str(c.get("gioi_tinh")), "")
    noi = ", ".join(f"{d['ten']} ({d['ban_kinh_km']} km)" for d in c.get("khu_vuc") or []) or "toàn quốc"
    return f"{gioi}{c.get('tuoi_tu')}–{c.get('tuoi_den')} tuổi, {noi}"


def mo_ta(c: dict, tien_te: str) -> str:
    """Việc của đề nghị bằng lời thường, đủ cho thẻ Telegram: tên, tiền, ai xem, tệp, nguyên văn lời quảng cáo."""
    if not c:
        return "tạo một quảng cáo mới"
    return (
        f'tạo quảng cáo mời nhắn tin "{c["ten"]}" trên Trang {c["trang_ten"] or c["trang_id"]}, '
        f'{tien.viet(c["ngan_sach_ngay"], tien_te)} mỗi ngày, cho {ai_xem(c)} xem. '
        f'Dựng xong vẫn tắt, em hỏi anh/chị lần nữa trước khi bật. {"Video" if la_video(c) else "Ảnh"}: {c["tep"]}. '
        f'Tiêu đề: {c["tieu_de"]}. Lời quảng cáo: {c["loi_chinh"]}'
    )


# ---- dựng trên nền tảng --------------------------------------------------------

class _Hong(Exception):
    """Dừng hẳn việc dựng: (trạng thái đề nghị, kết luận)."""


def _iso(t: datetime) -> str:
    return t.isoformat(timespec="seconds")


def _luu(conn: sqlite3.Connection, ma: str, tt: dict) -> None:
    conn.execute("UPDATE qc_de_nghi SET tien_trinh = ? WHERE ma = ?", (json.dumps(tt, ensure_ascii=False), ma))
    conn.commit()


def _nhom_xem(c: dict) -> dict:
    """`targeting` của nhóm. Không để Meta tự mở rộng đối tượng: chủ đã duyệt đúng nhóm người này."""
    diem = [{"latitude": d["vi_do"], "longitude": d["kinh_do"], "radius": d["ban_kinh_km"], "distance_unit": "kilometer"}
            for d in c["khu_vuc"]]
    xem: dict = {
        "geo_locations": {"custom_locations": diem} if diem else {"countries": ["VN"]},
        "age_min": c["tuoi_tu"], "age_max": c["tuoi_den"],
        "publisher_platforms": ["facebook"],
        "targeting_automation": {"advantage_audience": 0},
    }
    if c["gioi_tinh"] != "tat_ca":
        xem["genders"] = [1 if c["gioi_tinh"] == "nam" else 2]
    return xem


def _dung(conn: sqlite3.Connection, nt: NenTang, ma: str, tai_khoan: str, tien_te: str, c: dict, tt: dict) -> bool:
    """Chạy các bước còn thiếu. True: đủ bốn phần; False: phải chờ nền tảng xử lý video."""

    def buoc(khoa: str, lam: Callable[[], str], *, tim: bool = False) -> str:
        if tt.get(khoa):
            return tt[khoa]
        # Lần trước đã gửi mà chưa rõ kết quả: tìm lại trước, không có mới gửi.
        ket = nt.tim_theo_ten(tai_khoan, khoa, ma) if tim and tt.get("dang") == khoa else None
        if not ket:
            tt["dang"] = khoa
            _luu(conn, ma, tt)
            ket = lam()
        tt[khoa] = ket
        tt.pop("dang", None)
        _luu(conn, ma, tt)
        return ket

    tep = goc_cong_ty(conn) / c["tep"]
    if not (tt.get("video") or tt.get("anh")):
        if not tep.is_file() or _bam_tep(tep) != c["tep_bam"]:
            raise _Hong("huy", "Tệp ảnh, video đã khác bản anh/chị duyệt nên em không dựng.")
    anh_bia = ""
    if la_video(c):
        xong, anh_bia = nt.video_xong(buoc("video", lambda: nt.tai_video(tai_khoan, tep)))
        if not xong:
            return False
    else:
        buoc("anh", lambda: nt.tai_anh(tai_khoan, tep))
    ten = f"{c['ten']} [{ma}]"
    cd = buoc("chien_dich", lambda: nt.tao_chien_dich(tai_khoan, ten, c["ngan_sach_ngay"], tien_te), tim=True)
    nhom = buoc("nhom", lambda: nt.tao_nhom_tin_nhan(tai_khoan, cd, ten, c["trang_id"], _nhom_xem(c)), tim=True)
    mau = buoc("mau", lambda: nt.tao_mau_tin_nhan(
        tai_khoan, ten, c["trang_id"], loi_chinh=c["loi_chinh"], tieu_de=c["tieu_de"],
        anh=tt.get("anh"), video=tt.get("video"), anh_bia=anh_bia))
    buoc("quang_cao", lambda: nt.tao_quang_cao(tai_khoan, ten, nhom, mau), tim=True)
    return True


_TEN_BUOC = {"video": "tải video", "anh": "tải ảnh", "chien_dich": "tạo chiến dịch", "nhom": "tạo nhóm",
             "mau": "tạo mẫu", "quang_cao": "tạo quảng cáo"}


def _ket(conn: sqlite3.Connection, ma: str, tt: dict, trang_thai: str, ket_luan: str, now: datetime) -> str:
    xong = trang_thai == "da_lam"
    conn.execute("UPDATE qc_so_thao_tac SET trang_thai = ?, loi = ?, luc = ? WHERE id = ?",
                 ("xong" if xong else "loi", None if xong else ket_luan[:300], _iso(now), tt["so_id"]))
    conn.execute("UPDATE qc_de_nghi SET trang_thai = ?, ket_luan = ? WHERE ma = ?", (trang_thai, ket_luan, ma))
    conn.commit()
    return trang_thai


def thuc_hien_tao(conn: sqlite3.Connection, nt: NenTang, ma: str, *, nguon: str, now: datetime) -> str:
    """Dựng (hoặc dựng tiếp) quảng cáo của đề nghị chủ đã duyệt. Trả trạng thái đề nghị; chưa xong thì giữ nguyên."""
    from .thuc_hien import _xac_thuc

    tai_khoan, tien_te, trang_thai, vai, tien_trinh, dan_chung = conn.execute(
        "SELECT tai_khoan, tien_te, trang_thai, vai, tien_trinh, dan_chung FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()
    tt = json.loads(tien_trinh) if tien_trinh else {}
    if tt.get("lui_den") and now < datetime.fromisoformat(tt["lui_den"]):
        return trang_thai
    c = doc_cau_hinh(conn, ma)
    if "so_id" not in tt:
        # `da_gui` ngay từ đầu: từ đây có lệnh ghi. `doi_soat` bỏ qua loại `tao`, hàm này tự dựng tiếp.
        tt["so_id"] = conn.execute(
            "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_moi, trang_thai, nguon, luc, "
            "da_gui_luc) VALUES (?, ?, ?, 'tao', ?, 'da_gui', ?, ?, ?)",
            (ma, tai_khoan, ma, c["ngan_sach_ngay"], nguon, _iso(now), _iso(now))).lastrowid
        _luu(conn, ma, tt)
    tt.pop("lui_den", None)
    try:
        du = _dung(conn, nt, ma, tai_khoan, tien_te, c, tt)
    except _Hong as e:
        return _ket(conn, ma, tt, e.args[0], e.args[1], now)
    except LoiNenTang as e:
        if e.loai in _LUI:
            if e.loai != "mang":
                tt.pop("dang", None)  # nền tảng nói rõ là chưa nhận
            tt["lui_den"] = _iso(now + timedelta(seconds=_LUI[e.loai]))
            _luu(conn, ma, tt)
            if e.loai == "xac_thuc":
                _xac_thuc(conn, tai_khoan, now)
            return trang_thai
        con = " Phần đã dựng vẫn đang tắt, không tốn tiền." if tt.get("chien_dich") else ""
        buoc = _TEN_BUOC.get(str(tt.get("dang")), "dựng")
        return _ket(conn, ma, tt, "loi", f"Nền tảng không nhận ở bước {buoc}: {e}.{con}", now)
    if not du:
        tt["lui_den"] = _iso(now + timedelta(seconds=_LUI_VIDEO))
        _luu(conn, ma, tt)
        return trang_thai

    ten = f"{c['ten']} [{ma}]"
    for dt, cap, cha, chay, ngan_sach, quan_ly in (
        (tt["chien_dich"], "chien_dich", None, "PAUSED", c["ngan_sach_ngay"], 1),
        (tt["nhom"], "nhom", tt["chien_dich"], "ACTIVE", None, 0),
        (tt["quang_cao"], "quang_cao", tt["nhom"], "ACTIVE", None, 0),
    ):
        conn.execute(
            "INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, quan_ly, luc_doc) "
            "VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT(ma) DO UPDATE SET quan_ly = excluded.quan_ly",
            (dt, tai_khoan, cap, cha, ten, chay, ngan_sach, quan_ly, _iso(now)))
    conn.execute("UPDATE qc_so_thao_tac SET doi_tuong = ? WHERE id = ?", (tt["chien_dich"], tt["so_id"]))
    _ket(conn, ma, tt, "da_lam", f"Đã dựng xong, đang tắt (chiến dịch {tt['chien_dich']}).", now)
    try:
        from . import de_nghi

        de_nghi.tao(conn, vai=vai, tai_khoan=tai_khoan, doi_tuong=tt["chien_dich"], loai="bat", gia_tri_moi=None,
                    ly_do=LY_DO_BAT, dan_chung=dan_chung or "", now=now)
    except Exception as e:  # noqa: BLE001 - dựng đã xong; vai vẫn đề nghị bật được bằng qc_de_nghi
        _LOG.warning("Không tạo được đề nghị bật cho %s: %s", ma, type(e).__name__)
    return "da_lam"
