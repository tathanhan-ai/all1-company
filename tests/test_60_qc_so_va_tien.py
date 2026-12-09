import sqlite3

import pytest

from ai_office.quang_cao.so import ensure_schema, la_quan_ly, tong_ngan_sach_dang_chay
from ai_office.quang_cao.tien import viet


@pytest.fixture
def conn():
    c = sqlite3.connect(":memory:")
    ensure_schema(c)
    c.executemany(
        "INSERT INTO qc_tai_khoan (ma, tien_te, bat) VALUES (?, ?, 1)",
        [("TK1", "VND"), ("TK2", "USD")],
    )
    c.commit()
    yield c
    c.close()


def _dt(conn, ma, cap, cha, trang_thai, ngan_sach, quan_ly, tai_khoan="TK1"):
    conn.execute(
        "INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, quan_ly)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (ma, tai_khoan, cap, cha, ma, trang_thai, ngan_sach, quan_ly),
    )


def test_schema_and_money(conn):
    ensure_schema(conn)
    ensure_schema(conn)
    assert viet(300000, "VND") == "300.000đ"
    assert viet(1250, "USD") == "12,50 USD"
    assert viet(1250, "XYZ") == "12,50 XYZ"


def test_total_budget_counts_campaign_budget_once(conn):
    _dt(conn, "C1", "chien_dich", None, "ACTIVE", 500000, 1)
    _dt(conn, "N1", "nhom", "C1", "ACTIVE", 300000, 0)
    _dt(conn, "C2", "chien_dich", None, "ACTIVE", 900000, 0)
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", None, 1)
    _dt(conn, "N3", "nhom", "C3", "ACTIVE", 200000, 0)
    _dt(conn, "C4", "chien_dich", None, "PAUSED", 400000, 1)
    _dt(conn, "C5", "chien_dich", None, "ACTIVE", 7000, 1, tai_khoan="TK2")
    conn.commit()
    assert tong_ngan_sach_dang_chay(conn, "VND") == 700000
    assert tong_ngan_sach_dang_chay(conn, "VND", bo_qua="N3") == 500000
    assert tong_ngan_sach_dang_chay(conn, "USD") == 7000
    assert la_quan_ly(conn, "N1") and not la_quan_ly(conn, "C2")
    assert la_quan_ly(conn, "N3")


def test_paused_budgeted_parent_does_not_hide_active_child(conn):
    _dt(conn, "C4", "chien_dich", None, "PAUSED", 400000, 1)
    _dt(conn, "N4", "nhom", "C4", "ACTIVE", 300000, 0)
    conn.commit()
    assert tong_ngan_sach_dang_chay(conn, "VND") == 300000


def test_unmanaged_budgeted_parent_under_managed_grandparent(conn):
    _dt(conn, "C6", "chien_dich", None, "ACTIVE", None, 1)
    _dt(conn, "N6", "nhom", "C6", "ACTIVE", 250000, 0)
    _dt(conn, "Q6", "quang_cao", "N6", "ACTIVE", 100000, 0)
    conn.commit()
    # N6 được quản lý qua ông C6, nên tính; Q6 bị bỏ qua vì cha N6 đã tính.
    assert tong_ngan_sach_dang_chay(conn, "VND") == 250000


def test_assume_running_counts_campaign_budget_instead_of_ad_set(conn):
    _dt(conn, "C4", "chien_dich", None, "PAUSED", 400000, 1)
    _dt(conn, "N4", "nhom", "C4", "ACTIVE", 300000, 0)
    _dt(conn, "C5", "chien_dich", None, "PAUSED", None, 1)  # không đặt ngân sách: nhóm con đang được tính
    _dt(conn, "N5", "nhom", "C5", "ACTIVE", 200000, 0)
    _dt(conn, "N6", "nhom", None, "PAUSED", 150000, 1)
    _dt(conn, "C7", "chien_dich", None, "PAUSED", 900000, 0)  # không quản lý
    conn.commit()
    truoc = conn.total_changes
    assert tong_ngan_sach_dang_chay(conn, "VND") == 500000
    # giả sử C4 chạy: tính 400.000 của chiến dịch thay cho 300.000 của nhóm con
    assert tong_ngan_sach_dang_chay(conn, "VND", gia_su_chay="C4") == 600000
    assert tong_ngan_sach_dang_chay(conn, "VND", gia_su_chay="C5") == 500000
    assert tong_ngan_sach_dang_chay(conn, "VND", gia_su_chay="N6") == 650000
    assert tong_ngan_sach_dang_chay(conn, "VND", gia_su_chay="C7") == 500000
    # chỉ là giả sử: sổ không đổi
    assert conn.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma = 'C4'").fetchone()[0] == "PAUSED"
    assert conn.total_changes == truoc
    assert tong_ngan_sach_dang_chay(conn, "VND") == 500000


def test_unmanaged_budgeted_parent_is_not_counted_so_child_counts(conn):
    _dt(conn, "C7", "chien_dich", None, "ACTIVE", 900000, 0)
    _dt(conn, "N7", "nhom", "C7", "ACTIVE", 150000, 1)
    conn.commit()
    assert tong_ngan_sach_dang_chay(conn, "VND") == 150000


# ---- rà soát cuối ----------------------------------------------------------------


def _so(conn, ma, loai, cu, moi, trang_thai):
    conn.execute(
        "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, nguon,"
        " luc) VALUES ('QC-x', 'TK1', ?, ?, ?, ?, ?, 'tu_lam', '2026-12-08T09:00:00+07:00')",
        (ma, loai, cu, moi, trang_thai),
    )


def test_in_flight_changes_count_as_if_landed(conn):
    """C1: việc đang bay (cho_gui, da_gui, khong_ro) tính như đã ăn trên nền tảng."""
    _dt(conn, "N1", "nhom", None, "ACTIVE", 300000, 1)
    _dt(conn, "N2", "nhom", None, "PAUSED", 200000, 1)
    _dt(conn, "N3", "nhom", None, "ACTIVE", 500000, 1)
    _dt(conn, "N4", "nhom", None, "PAUSED", 400000, 1)
    _dt(conn, "C5", "chien_dich", None, "PAUSED", 400000, 1)
    _dt(conn, "N5", "nhom", "C5", "ACTIVE", 300000, 0)
    _so(conn, "N1", "ngan_sach", 300000, 600000, "khong_ro")  # tăng chưa rõ: tính 600.000
    _so(conn, "N1", "ngan_sach", 300000, 900000, "loi")  # hỏng: không tính
    _so(conn, "N2", "bat", 0, 1, "da_gui")  # bật đang gửi: tính như đang chạy
    _so(conn, "N3", "ngan_sach", 500000, 250000, "cho_gui")  # giảm chưa gửi: vẫn tính 500.000
    _so(conn, "N4", "bat", 0, 1, "loi")  # bật hỏng: không tính
    _so(conn, "C5", "bat", 0, 1, "khong_ro")  # chiến dịch có thể đã bật: tính 400.000 thay cho nhóm con
    conn.commit()
    assert tong_ngan_sach_dang_chay(conn, "VND") == 600000 + 200000 + 500000 + 400000
    assert tong_ngan_sach_dang_chay(conn, "VND", bo_qua="N1") == 200000 + 500000 + 400000
    assert tong_ngan_sach_dang_chay(conn, "VND", bo_qua="C5") == 600000 + 200000 + 500000 + 300000


def test_in_flight_budget_on_parent_without_stored_budget_keeps_children_counted(conn):
    """12a-4: chiến dịch lưu ngân sách NULL (ngân sách nằm ở các nhóm con) có lệnh đổi ngân sách chưa rõ kết quả:
    "có ngân sách" quyết theo số đã lưu, nên các nhóm con vẫn được tính (cộng cả hai, phía an toàn của trần)."""
    _dt(conn, "C1", "chien_dich", None, "ACTIVE", None, 1)
    _dt(conn, "N1", "nhom", "C1", "ACTIVE", 300000, 0)
    _dt(conn, "N2", "nhom", "C1", "ACTIVE", 300000, 0)
    _so(conn, "C1", "ngan_sach", None, 100000, "khong_ro")
    conn.commit()
    assert tong_ngan_sach_dang_chay(conn, "VND") == 100000 + 300000 + 300000


def test_schema_adds_new_columns_to_old_tables():
    """C2 + I1: sổ cũ chưa có cột mới thì ensure_schema thêm vào, dữ liệu cũ giữ nguyên."""
    c = sqlite3.connect(":memory:")
    c.execute("CREATE TABLE qc_tai_khoan (ma TEXT PRIMARY KEY, ket_noi_id INTEGER, nen_tang TEXT, ten TEXT,"
              " tien_te TEXT, bat INTEGER, loai_ket_qua TEXT, gia_muc_tieu INTEGER)")
    c.execute("CREATE TABLE qc_doi_tuong (ma TEXT PRIMARY KEY, tai_khoan TEXT, cap TEXT, cha TEXT, ten TEXT,"
              " trang_thai TEXT, ngan_sach_ngay INTEGER, gia_thau INTEGER, quan_ly INTEGER, luc_doc TEXT)")
    c.execute("CREATE TABLE qc_so_thao_tac (id INTEGER PRIMARY KEY AUTOINCREMENT, de_nghi TEXT, tai_khoan TEXT,"
              " doi_tuong TEXT, loai TEXT, gia_tri_cu INTEGER, gia_tri_moi INTEGER, trang_thai TEXT, nguon TEXT,"
              " loi TEXT, luc TEXT)")
    c.execute("INSERT INTO qc_tai_khoan (ma, tien_te, bat) VALUES ('TK1', 'VND', 1)")
    c.execute("INSERT INTO qc_so_thao_tac (de_nghi, trang_thai) VALUES ('QC-cu', 'xong')")
    c.commit()
    ensure_schema(c)
    ensure_schema(c)
    cot_dt = [r[1] for r in c.execute("PRAGMA table_info(qc_doi_tuong)")]
    cot_tk = [r[1] for r in c.execute("PRAGMA table_info(qc_tai_khoan)")]
    cot_so = [r[1] for r in c.execute("PRAGMA table_info(qc_so_thao_tac)")]
    assert "ngan_sach_tron_doi" in cot_dt and "lech_gio_utc" in cot_tk and "da_gui_luc" in cot_so
    assert c.execute("SELECT ma, lech_gio_utc FROM qc_tai_khoan").fetchall() == [("TK1", None)]
    assert c.execute("SELECT de_nghi, da_gui_luc FROM qc_so_thao_tac").fetchall() == [("QC-cu", None)]
    c.close()
