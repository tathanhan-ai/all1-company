"""Sổ dữ liệu của phòng quảng cáo (SQLite). Mọi mốc giờ là TEXT ISO có múi giờ; tiền là int."""

from __future__ import annotations

import sqlite3

_SCHEMA = (
    """
    CREATE TABLE IF NOT EXISTS qc_ket_noi (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        nen_tang TEXT,
        ten TEXT,
        trang_thai TEXT CHECK (trang_thai IN ('hoat_dong','loi_xac_thuc','loi','tat')),
        tep_khoa TEXT,
        han_token TEXT,
        ghi_chu TEXT,
        luc TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS qc_tai_khoan (
        ma TEXT PRIMARY KEY,
        ket_noi_id INTEGER,
        nen_tang TEXT,
        ten TEXT,
        tien_te TEXT,
        bat INTEGER,
        loai_ket_qua TEXT,
        gia_muc_tieu INTEGER,
        lech_gio_utc REAL
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS qc_tran (
        tien_te TEXT PRIMARY KEY,
        tran_ngay INTEGER,
        tran_cung INTEGER,
        tang_lan INTEGER DEFAULT 20,
        tang_24h INTEGER DEFAULT 50,
        giam_lan INTEGER DEFAULT 50,
        ghi_10p INTEGER DEFAULT 6
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS qc_doi_tuong (
        ma TEXT PRIMARY KEY,
        tai_khoan TEXT,
        cap TEXT CHECK (cap IN ('chien_dich','nhom','quang_cao')),
        cha TEXT,
        ten TEXT,
        trang_thai TEXT,
        ngan_sach_ngay INTEGER,
        gia_thau INTEGER,
        quan_ly INTEGER,
        luc_doc TEXT,
        ngan_sach_tron_doi INTEGER
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS qc_so_lieu (
        ngay TEXT,
        doi_tuong TEXT,
        chi INTEGER,
        hien_thi INTEGER,
        bam INTEGER,
        ket_qua INTEGER,
        PRIMARY KEY (ngay, doi_tuong)
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS qc_de_nghi (
        ma TEXT PRIMARY KEY,
        vai TEXT,
        tai_khoan TEXT,
        doi_tuong TEXT,
        loai TEXT,
        gia_tri_cu INTEGER,
        gia_tri_moi INTEGER,
        tien_te TEXT,
        ly_do TEXT,
        dan_chung TEXT,
        ma_bam TEXT,
        trang_thai TEXT,
        ket_luan TEXT,
        cha TEXT,
        luc_tao TEXT,
        het_han TEXT
    )
    """,
    """
    CREATE TABLE IF NOT EXISTS qc_so_thao_tac (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        de_nghi TEXT,
        tai_khoan TEXT,
        doi_tuong TEXT,
        loai TEXT,
        gia_tri_cu INTEGER,
        gia_tri_moi INTEGER,
        trang_thai TEXT CHECK (trang_thai IN ('cho_gui','da_gui','xong','loi','khong_ro')),
        nguon TEXT,
        loi TEXT,
        luc TEXT,
        da_gui_luc TEXT
    )
    """,
    "CREATE TABLE IF NOT EXISTS qc_trang_thai (khoa TEXT PRIMARY KEY, gia_tri TEXT)",
    # Quyền của từng nhân sự quảng cáo trên từng tài khoản (xem `quyen`). Chỉ chủ đặt (web có chữ ký, hoặc lệnh).
    "CREATE TABLE IF NOT EXISTS qc_quyen (vai TEXT, tai_khoan TEXT, quyen TEXT, PRIMARY KEY (vai, tai_khoan, quyen))",
    "CREATE TABLE IF NOT EXISTS qc_quyen_dat (vai TEXT, tai_khoan TEXT, luc TEXT, PRIMARY KEY (vai, tai_khoan))",
    # Yêu cầu đọc thẳng từ nền tảng của AI: máy quảng cáo (nơi duy nhất mở được mã truy cập) đọc rồi ghi kết quả.
    """
    CREATE TABLE IF NOT EXISTS qc_yeu_cau_doc (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        vai TEXT,
        tai_khoan TEXT,
        loai TEXT,
        tham_so TEXT,
        trang_thai TEXT,
        ket_qua TEXT,
        luc TEXT,
        xong_luc TEXT
    )
    """,
    "CREATE TABLE IF NOT EXISTS qc_chu_ky_da_dung (ky TEXT PRIMARY KEY, luc TEXT)",
)


# Cột thêm sau khi bảng đã có trong sổ của khách: (bảng, cột, kiểu). Sổ cũ được ALTER TABLE thêm cột.
_COT_THEM = (
    ("qc_tai_khoan", "lech_gio_utc", "REAL"),
    ("qc_doi_tuong", "ngan_sach_tron_doi", "INTEGER"),
    # Lúc dòng sổ chuyển sang da_gui (lệnh đã rời máy); NULL là chưa từng gửi. Dòng loi chưa gửi không là "lần ghi".
    ("qc_so_thao_tac", "da_gui_luc", "TEXT"),
    # Trang Facebook đứng tên quảng cáo mới: người cài đặt đặt bằng lệnh, AI không chọn được.
    ("qc_tai_khoan", "trang_id", "TEXT"),
    ("qc_tai_khoan", "trang_ten", "TEXT"),
    # Đề nghị `tao`: nội dung quảng cáo (JSON) và các phần đã dựng (JSON), xem `tao_moi`.
    ("qc_de_nghi", "cau_hinh", "TEXT"),
    ("qc_de_nghi", "tien_trinh", "TEXT"),
    # Bảo vệ Nâng cao theo tiền tệ (xem `bao_ve`): trần giá thầu, trần trọn đời, nghỉ ngẫu nhiên giữa hai lần ghi (giây).
    ("qc_tran", "tran_gia_thau", "INTEGER"),
    ("qc_tran", "tran_tron_doi", "INTEGER"),
    ("qc_tran", "nghi_min", "INTEGER"),
    ("qc_tran", "nghi_max", "INTEGER"),
)

# Dòng sổ thao tác mà kết quả chưa chốt: lệnh có thể đã (hoặc sắp) ăn trên nền tảng.
DANG_BAY = ("cho_gui", "da_gui", "khong_ro")


def ensure_schema(conn: sqlite3.Connection) -> None:
    """Tạo các bảng của phòng quảng cáo nếu chưa có, thêm cột mới vào sổ cũ; gọi nhiều lần không lỗi."""
    for cau in _SCHEMA:
        conn.execute(cau)
    for bang, cot, kieu in _COT_THEM:
        if cot not in {h[1] for h in conn.execute(f"PRAGMA table_info({bang})")}:
            conn.execute(f"ALTER TABLE {bang} ADD COLUMN {cot} {kieu}")


def _cha(conn: sqlite3.Connection, ma: str | None) -> tuple | None:
    if not ma:
        return None
    return conn.execute("SELECT cha, quan_ly FROM qc_doi_tuong WHERE ma = ?", (ma,)).fetchone()


def la_quan_ly(conn: sqlite3.Connection, doi_tuong: str) -> bool:
    """Chính nó, cha hoặc ông có quan_ly=1."""
    ma: str | None = doi_tuong
    for _ in range(3):
        hang = _cha(conn, ma)
        if hang is None:
            return False
        if hang[1] == 1:
            return True
        ma = hang[0]
    return False


class _DangBay:
    """Việc đang bay (dòng sổ `DANG_BAY`) coi như đã ăn: bật thì tính là đang chạy, đổi ngân sách thì lấy số lớn hơn."""

    def __init__(self, conn: sqlite3.Connection, gia_su_chay: str | None) -> None:
        self.gia_su_chay = gia_su_chay
        self.bat: set[str] = set()
        self.ngan_sach: dict[str, int] = {}
        for ma, loai, cu, moi in conn.execute(
            f"SELECT doi_tuong, loai, gia_tri_cu, gia_tri_moi FROM qc_so_thao_tac "
            f"WHERE trang_thai IN ({','.join('?' * len(DANG_BAY))})",
            DANG_BAY,
        ).fetchall():
            if loai == "bat":
                self.bat.add(ma)
            elif loai == "ngan_sach":
                for so in (cu, moi):
                    if isinstance(so, int) and not isinstance(so, bool):
                        self.ngan_sach[ma] = max(self.ngan_sach.get(ma, so), so)

    def dang_chay(self, ma: str, trang_thai: str | None) -> bool:
        return trang_thai == "ACTIVE" or ma == self.gia_su_chay or ma in self.bat

    def ngan_sach_ngay(self, ma: str, luu: int | None) -> int | None:
        bay = self.ngan_sach.get(ma)
        if bay is None:
            return luu
        return bay if luu is None else max(int(luu), bay)


def _cha_da_tinh(conn: sqlite3.Connection, cha: str | None, tien_te: str, bo_qua: str | None, bay: _DangBay) -> bool:
    """Tổ tiên gần nhất có ngân sách (cha, rồi ông) có đang được cộng vào tổng không.

    "Có ngân sách" quyết theo số đã lưu, không theo việc đang bay: chiến dịch lưu NULL (ngân sách nằm ở các nhóm con)
    mà có lệnh đổi ngân sách chưa rõ kết quả thì các nhóm con vẫn được tính, còn số đang bay của chiến dịch được
    cộng riêng ở vòng ngoài (cộng cả hai: tính dư, phía an toàn của trần)."""
    ma = cha
    for _ in range(2):
        h = (
            conn.execute(
                "SELECT d.cha, d.ngan_sach_ngay, d.trang_thai, t.tien_te FROM qc_doi_tuong d "
                "LEFT JOIN qc_tai_khoan t ON t.ma = d.tai_khoan WHERE d.ma = ?",
                (ma,),
            ).fetchone()
            if ma
            else None
        )
        if h is None:
            return False
        if h[1] is not None:
            return ma != bo_qua and bay.dang_chay(ma, h[2]) and h[3] == tien_te and la_quan_ly(conn, ma)
        ma = h[0]
    return False


def tong_ngan_sach_dang_chay(
    conn: sqlite3.Connection, tien_te: str, bo_qua: str | None = None, gia_su_chay: str | None = None
) -> int:
    """Tổng ngân sách ngày của đối tượng được quản lý, đang ACTIVE, tài khoản cùng tiền tệ.

    Con chỉ bị bỏ qua khi tổ tiên gần nhất có đặt ngân sách đang được tính (ACTIVE, được quản lý, cùng tiền tệ,
    không phải `bo_qua`). Nếu không thì con ACTIVE vẫn tính (tính dư là phía an toàn của trần tiền).
    `gia_su_chay`: coi đối tượng này như đang ACTIVE, chỉ trong lần tính này (không ghi sổ); dùng để hỏi
    "bật nó lên thì tổng thành bao nhiêu".
    Việc đang bay (sổ thao tác `cho_gui`, `da_gui`, `khong_ro`) tính như đã ăn trên nền tảng: lệnh bật thì đối
    tượng tính là đang chạy; lệnh đổi ngân sách thì lấy số lớn hơn giữa số cũ và số mới. Nhờ vậy một lệnh chưa rõ
    kết quả không làm tổng thấp đi để lệnh sau lọt trần.
    """
    bay = _DangBay(conn, gia_su_chay)
    hang = conn.execute(
        "SELECT d.ma, d.cha, d.ngan_sach_ngay, d.trang_thai FROM qc_doi_tuong d "
        "JOIN qc_tai_khoan t ON t.ma = d.tai_khoan WHERE t.tien_te = ?",
        (tien_te,),
    ).fetchall()
    tong = 0
    for ma, cha, luu, trang_thai in hang:
        if not bay.dang_chay(ma, trang_thai):
            continue
        ngan_sach = bay.ngan_sach_ngay(ma, luu)
        if ma == bo_qua or ngan_sach is None or not la_quan_ly(conn, ma):
            continue
        if not _cha_da_tinh(conn, cha, tien_te, bo_qua, bay):
            tong += int(ngan_sach)
    return tong
