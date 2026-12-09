"""Bộ luật của phòng quảng cáo: mỗi đề nghị được tự làm, phải hỏi chủ hay bị từ chối."""

import json
import re
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest

from ai_office.quang_cao.luat import VAI_NEN_TANG, DeNghi, KetLuan, khop_luat_tat, quyet
from ai_office.quang_cao.so import ensure_schema

VN = timezone(timedelta(hours=7))
NOW = datetime(2026, 12, 8, 16, 0, tzinfo=VN)


def _dt(conn, ma, cap, cha, trang_thai, ngan_sach, quan_ly, tai_khoan="act_1"):
    conn.execute(
        "INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, quan_ly)"
        " VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        (ma, tai_khoan, cap, cha, f"Tên {ma}", trang_thai, ngan_sach, quan_ly),
    )


@pytest.fixture
def conn():
    """Tài khoản Meta tiền VND, trần 1.000.000đ, nhóm N1 300.000đ ACTIVE do văn phòng quản lý."""
    c = sqlite3.connect(":memory:")
    ensure_schema(c)
    c.execute(
        "INSERT INTO qc_tai_khoan (ma, nen_tang, ten, tien_te, bat, loai_ket_qua, gia_muc_tieu)"
        " VALUES ('act_1', 'meta', 'Shop Hoa', 'VND', 1, 'tin_nhan', 50000)"
    )
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 1000000, 2000000)")
    _dt(c, "C1", "chien_dich", None, "ACTIVE", None, 1)
    _dt(c, "N1", "nhom", "C1", "ACTIVE", 300000, 1)
    _dt(c, "Q1", "quang_cao", "N1", "ACTIVE", None, 0)
    _dt(c, "C2", "chien_dich", None, "ACTIVE", 300000, 0)  # chủ tự chạy, văn phòng không quản lý
    c.commit()
    yield c
    c.close()


def _dn(loai="ngan_sach", cu=300000, moi=360000, doi_tuong="N1", vai="facebook-ads", ma="QC-20261208-001",
        tai_khoan="act_1", tien_te="VND"):
    return DeNghi(ma, vai, tai_khoan, doi_tuong, loai, cu, moi, tien_te, "AI đề nghị", "{}")


def _tat(doi_tuong="N1", **kw):
    return _dn(loai="tat", cu=1, moi=0, doi_tuong=doi_tuong, **kw)


def _bat(doi_tuong="N1", **kw):
    return _dn(loai="bat", cu=0, moi=1, doi_tuong=doi_tuong, **kw)


def _so(conn, loai, cu, moi, luc, *, doi_tuong="N1", trang_thai="xong", nguon="tu_lam", tai_khoan="act_1",
        da_gui=False):
    conn.execute(
        "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai,"
        " nguon, luc) VALUES ('QC-cu', ?, ?, ?, ?, ?, ?, ?, ?)",
        (tai_khoan, doi_tuong, loai, cu, moi, trang_thai, nguon, luc.isoformat(timespec="seconds")),
    )
    if da_gui:  # lệnh đã rời máy (dòng từng ở da_gui)
        conn.execute("UPDATE qc_so_thao_tac SET da_gui_luc = luc WHERE id = last_insert_rowid()")


def _so_lieu(conn, ngay, doi_tuong, chi, ket_qua):
    conn.execute(
        "INSERT INTO qc_so_lieu (ngay, doi_tuong, chi, hien_thi, bam, ket_qua) VALUES (?, ?, ?, 0, 0, ?)",
        (ngay, doi_tuong, chi, ket_qua),
    )


def _dung(conn, bat):
    gia_tri = json.dumps({"bat": bat, "ly_do": "chủ bấm dừng", "luc": NOW.isoformat(timespec="seconds")})
    conn.execute("INSERT OR REPLACE INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', ?)", (gia_tri,))


def _kq(conn, de_nghi, cap, **kw):
    kl = quyet(conn, de_nghi, cap, NOW, **kw)
    assert isinstance(kl, KetLuan) and kl.ly_do.strip()
    return kl.ket_qua


# --- Các ca trong bản giao việc ---------------------------------------------------------------


def test_over_cap_refused_at_every_level(conn):
    for cap in (1, 2, 3, 4, 5):
        kl = quyet(conn, _dn(moi=1200000), cap, NOW)
        assert kl.ket_qua == "tu_choi"
        assert "trần" in kl.ly_do and "1.000.000đ" in kl.ly_do
    # chạm đúng trần thì không vượt
    assert _kq(conn, _dn(moi=1000000), 5) == "tu_lam"


def test_unmanaged_refused(conn):
    for moi in (1200000, 330000):
        kl = quyet(conn, _dn(moi=moi, doi_tuong="C2"), 5, NOW)
        assert kl.ket_qua == "tu_choi"
        assert "quản lý" in kl.ly_do
    assert _kq(conn, _tat("C2"), 5, chu_da_duyet=True) == "tu_choi"


def test_lv3_increase_asks(conn):
    assert _kq(conn, _dn(moi=330000), 3) == "hoi_chu"


def test_lv4_increase_20_ok_25_asks(conn):
    assert _kq(conn, _dn(moi=360000), 4) == "tu_lam"
    kl = quyet(conn, _dn(moi=375000), 4, NOW)
    assert kl.ket_qua == "hoi_chu" and "20%" in kl.ly_do


def test_lv4_cumulative_24h(conn):
    conn.execute("UPDATE qc_doi_tuong SET ngan_sach_ngay = 432000 WHERE ma = 'N1'")
    lan_ba = _dn(cu=432000, moi=518400)  # đúng +20% so với số đang chạy
    assert _kq(conn, lan_ba, 4) == "tu_lam"  # sổ chưa có lần tăng nào thì được
    _so(conn, "ngan_sach", 300000, 360000, NOW.replace(hour=9))
    _so(conn, "ngan_sach", 360000, 432000, NOW.replace(hour=15))
    kl = quyet(conn, lan_ba, 4, NOW)
    assert kl.ket_qua == "hoi_chu" and "24 giờ" in kl.ly_do


def test_lv3_pause_needs_rule(conn):
    assert _kq(conn, _tat(), 3) == "hoi_chu"
    for ngay in ("2026-12-06", "2026-12-07", "2026-12-08"):
        _so_lieu(conn, ngay, "Q1", 40000, 0)  # 3 ngày chi 120.000đ, 0 kết quả, mục tiêu 50.000đ
    assert _kq(conn, _tat(), 3) == "tu_lam"


def test_lv2_everything_asks(conn):
    for ngay in ("2026-12-06", "2026-12-07", "2026-12-08"):
        _so_lieu(conn, ngay, "Q1", 40000, 0)
    for cap in (1, 2):
        assert _kq(conn, _dn(moi=200000), cap) == "hoi_chu"
        assert _kq(conn, _tat(), cap) == "hoi_chu"
    assert _kq(conn, _dn(moi=200000), 3) == "tu_lam"


def test_lv4_reenable_only_own_pause(conn):
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    assert _kq(conn, _bat(), 4) == "hoi_chu"
    _so(conn, "tat", 1, 0, NOW - timedelta(days=8))  # quá 7 ngày
    _so(conn, "tat", 1, 0, NOW - timedelta(days=1), trang_thai="loi")  # tắt hỏng
    _so(conn, "tat", 1, 0, NOW - timedelta(days=1), doi_tuong="C1")  # tắt đối tượng khác
    assert _kq(conn, _bat(), 4) == "hoi_chu"
    _so(conn, "tat", 1, 0, NOW - timedelta(days=3))
    assert _kq(conn, _bat(), 4) == "tu_lam"
    assert _kq(conn, _bat(), 3) == "hoi_chu"


def test_lv4_reenable_needs_latest_change_to_be_office_pause(conn):
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    _so(conn, "tat", 1, 0, NOW - timedelta(days=5))
    _so(conn, "bat", 0, 1, NOW - timedelta(days=4))  # văn phòng đã bật lại; sau đó chủ tự tắt trên Ads Manager
    assert _kq(conn, _bat(), 4) == "hoi_chu"
    _so(conn, "tat", 1, 0, NOW - timedelta(days=2))  # văn phòng tắt lại: thay đổi mới nhất là của văn phòng
    _so(conn, "bat", 0, 1, NOW - timedelta(days=1), trang_thai="loi")  # bật hỏng, không đổi gì trên Meta
    assert _kq(conn, _bat(), 4) == "tu_lam"
    _so(conn, "bat", 0, 1, NOW - timedelta(hours=5), trang_thai="khong_ro")  # có thể đã bật
    assert _kq(conn, _bat(), 4) == "hoi_chu"


def test_lv4_reenable_ignores_future_pause_row(conn):
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    _so(conn, "tat", 1, 0, NOW + timedelta(hours=1))
    assert _kq(conn, _bat(), 4) == "hoi_chu"


def test_lv4_reenable_unreadable_time_blocks(conn):
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    _so(conn, "tat", 1, 0, NOW - timedelta(days=2))
    assert _kq(conn, _bat(), 4) == "tu_lam"
    conn.execute(
        "INSERT INTO qc_so_thao_tac (tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, nguon, luc)"
        " VALUES ('act_1', 'N1', 'bat', 0, 1, 'xong', 'tu_lam', 'không rõ giờ')"
    )
    assert _kq(conn, _bat(), 4) == "hoi_chu"


def test_lv4_cannot_undo_fuse_pause(conn):
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    _so(conn, "tat", 1, 0, NOW - timedelta(days=1), nguon="cau_chi")
    assert _kq(conn, _bat(), 4) == "hoi_chu"
    _so(conn, "tat", 1, 0, NOW - timedelta(hours=2), nguon="chu_duyet")  # tắt mới nhất do chủ duyệt
    assert _kq(conn, _bat(), 4) == "tu_lam"


def test_wrong_role_refused(conn):
    assert VAI_NEN_TANG == {"facebook-ads": "meta", "tiktok-ads": "tiktok", "google-ads": "google"}
    assert _kq(conn, _dn(moi=200000), 5) == "tu_lam"
    for vai in ("tiktok-ads", "google-ads", "so-lieu"):
        assert _kq(conn, _dn(moi=200000, vai=vai), 5) == "tu_choi"
    assert _kq(conn, _tat(vai="tiktok-ads"), 5, chu_da_duyet=True) == "tu_choi"


def test_owner_own_pause_skips_role_platform_check_even_in_emergency_stop(conn):
    """Lệnh "Tắt hết" của chủ (vai "chu") đã được duyệt thì không bị kiểm vai↔nền tảng; trần và quản lý vẫn kiểm."""
    _dung(conn, True)
    assert _kq(conn, _tat(vai="chu"), 1, chu_da_duyet=True) == "tu_lam"
    assert _kq(conn, _tat("C2", vai="chu"), 1, chu_da_duyet=True) == "tu_choi"  # không do văn phòng quản lý
    assert _kq(conn, _tat(vai="chu", tai_khoan="act_khac"), 1, chu_da_duyet=True) == "tu_choi"
    assert _kq(conn, _tat(vai="chu"), 1) == "tu_choi"  # chưa duyệt thì vẫn bị chặn
    _dung(conn, False)
    assert _kq(conn, _tat(vai="chu"), 1) == "tu_choi"  # vai lạ không có chủ duyệt vẫn bị từ chối


def test_emergency_stop_refuses(conn):
    _dung(conn, True)
    for de_nghi in (_dn(moi=200000), _tat(), _bat(), _dn(loai="gia_thau", cu=10000, moi=9000)):
        kl = quyet(conn, de_nghi, 5, NOW)
        assert kl.ket_qua == "tu_choi" and "dừng khẩn cấp" in kl.ly_do
    assert _kq(conn, _dn(moi=200000), 5, chu_da_duyet=True) == "tu_choi"
    _dung(conn, False)
    assert _kq(conn, _dn(moi=200000), 5) == "tu_lam"


def test_owner_pause_passes_emergency_stop(conn):
    _dung(conn, True)
    assert _kq(conn, _tat(), 1, chu_da_duyet=True) == "tu_lam"
    assert _kq(conn, _tat(), 5) == "tu_choi"


def test_owner_approved_skips_level_but_not_cap(conn):
    assert _kq(conn, _dn(moi=600000), 1) == "hoi_chu"
    assert _kq(conn, _dn(moi=600000), 1, chu_da_duyet=True) == "tu_lam"
    kl = quyet(conn, _dn(moi=1200000), 1, NOW, chu_da_duyet=True)
    assert kl.ket_qua == "tu_choi" and "trần" in kl.ly_do


def test_rate_limit_asks(conn):
    for phut in (1, 2, 3, 4, 5):  # dòng loi đã gửi (rồi mới lỗi) vẫn là một lần ghi
        _so(conn, "ngan_sach", 1, 1, NOW - timedelta(minutes=phut), doi_tuong="Q1",
            trang_thai="loi" if phut == 1 else "xong", da_gui=phut == 1)
    _so(conn, "ngan_sach", 1, 1, NOW - timedelta(minutes=11), doi_tuong="Q1")  # ngoài 10 phút
    _so(conn, "ngan_sach", 1, 1, NOW - timedelta(minutes=2), tai_khoan="act_2")  # tài khoản khác
    assert _kq(conn, _dn(moi=200000), 5) == "tu_lam"
    _so(conn, "tat", 1, 0, NOW - timedelta(minutes=9), doi_tuong="Q1")  # dòng thứ 6 trong 10 phút
    kl = quyet(conn, _dn(moi=200000), 5, NOW)
    assert kl.ket_qua == "hoi_chu" and "10 phút" in kl.ly_do
    assert _kq(conn, _dn(moi=200000), 5, chu_da_duyet=True) == "tu_lam"


def test_rate_limit_ignores_rows_never_sent(conn):
    """12a-1c: dòng chưa từng gửi (loi trước khi gửi, cho_gui) không tính vào 6 lần ghi / 10 phút."""
    for phut in range(1, 9):
        _so(conn, "tat", 1, 0, NOW - timedelta(minutes=phut), doi_tuong="Q1", trang_thai="loi", nguon="cau_chi")
    _so(conn, "tat", 1, 0, NOW - timedelta(minutes=1), doi_tuong="Q1", trang_thai="cho_gui")
    assert _kq(conn, _dn(moi=200000), 5) == "tu_lam"
    for phut in range(1, 7):
        _so(conn, "tat", 1, 0, NOW - timedelta(minutes=phut), doi_tuong="Q1", trang_thai="loi", da_gui=True)
    kl = quyet(conn, _dn(moi=200000), 5, NOW)
    assert kl.ket_qua == "hoi_chu" and "6 lần" in kl.ly_do


# --- Các ca theo phán quyết của người điều phối -----------------------------------------------


def test_pending_owner_question_blocks_auto_change(conn):
    conn.execute(
        "INSERT INTO qc_de_nghi (ma, tai_khoan, doi_tuong, loai, trang_thai)"
        " VALUES ('QC-20261208-009', 'act_1', 'N1', 'ngan_sach', 'cho_chu')"
    )
    assert _kq(conn, _dn(moi=200000), 5) == "hoi_chu"
    assert _kq(conn, _tat(), 5) == "tu_lam"  # tắt chỉ làm giảm tiền nên không bị chặn
    assert _kq(conn, _dn(moi=200000, ma="QC-20261208-009"), 5) == "tu_lam"  # chính nó
    assert _kq(conn, _dn(moi=200000), 5, chu_da_duyet=True) == "tu_lam"


def test_lv4_cumulative_ignores_old_and_failed(conn):
    conn.execute("UPDATE qc_doi_tuong SET ngan_sach_ngay = 432000 WHERE ma = 'N1'")
    lan_ba = _dn(cu=432000, moi=518400)
    _so(conn, "ngan_sach", 300000, 360000, NOW - timedelta(hours=25))  # quá 24 giờ
    _so(conn, "ngan_sach", 300000, 432000, NOW - timedelta(hours=2), trang_thai="loi")  # không thành
    assert _kq(conn, lan_ba, 4) == "tu_lam"
    _so(conn, "ngan_sach", 300000, 360000, NOW - timedelta(hours=10), trang_thai="da_gui")
    assert _kq(conn, lan_ba, 4) == "hoi_chu"


def test_lv4_cumulative_counts_unknown_outcome(conn):
    # lần tăng không rõ kết quả có thể đã ăn trên Meta, nên vẫn tính vào gốc 24 giờ
    conn.execute("UPDATE qc_doi_tuong SET ngan_sach_ngay = 432000 WHERE ma = 'N1'")
    lan_ba = _dn(cu=432000, moi=518400)
    _so(conn, "ngan_sach", 300000, 360000, NOW - timedelta(hours=10), trang_thai="khong_ro")
    kl = quyet(conn, lan_ba, 4, NOW)
    assert kl.ket_qua == "hoi_chu" and "24 giờ" in kl.ly_do


def test_lv3_decrease_limit(conn):
    assert _kq(conn, _dn(moi=150000), 3) == "tu_lam"  # đúng 50%
    kl = quyet(conn, _dn(moi=149999), 3, NOW)
    assert kl.ket_qua == "hoi_chu" and "50%" in kl.ly_do
    assert _kq(conn, _dn(moi=149999), 4) == "hoi_chu"
    assert _kq(conn, _dn(moi=149999), 5) == "tu_lam"


def test_bid_change_needs_lv5(conn):
    gia_thau = _dn(loai="gia_thau", cu=10000, moi=12000)
    for cap in (1, 2, 3, 4):
        assert _kq(conn, gia_thau, cap) == "hoi_chu"
    assert _kq(conn, gia_thau, 5) == "tu_lam"


def test_cap_counts_other_managed_budgets(conn):
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", 600000, 1)
    assert _kq(conn, _dn(moi=400000), 5) == "tu_lam"  # 600.000 + 400.000 = trần
    assert _kq(conn, _dn(moi=400001), 5) == "tu_choi"
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    assert _kq(conn, _dn(moi=500000), 5) == "tu_choi"  # đang tạm dừng vẫn kiểm trần


def test_cut_allowed_when_total_already_over_cap(conn):
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", 900000, 1)  # tổng đang chạy 1.200.000đ > trần 1.000.000đ
    assert _kq(conn, _dn(moi=200000), 1, chu_da_duyet=True) == "tu_lam"  # giảm làm tổng nhỏ đi
    assert _kq(conn, _dn(moi=200000), 3) == "tu_lam"
    kl = quyet(conn, _dn(moi=330000), 5, NOW, chu_da_duyet=True)
    assert kl.ket_qua == "tu_choi" and "trần" in kl.ly_do


def test_reenable_counts_against_cap(conn):
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", 500000, 1)
    _dt(conn, "C4", "chien_dich", None, "PAUSED", 150000, 1)
    _dt(conn, "N4", "nhom", "C4", "ACTIVE", None, 0)
    # đang chạy: N1 300.000 + C3 500.000 = 800.000; bật C4 thêm 150.000
    assert _kq(conn, _bat("C4"), 5) == "tu_lam"
    conn.execute("UPDATE qc_doi_tuong SET ngan_sach_ngay = 250000 WHERE ma = 'C4'")
    kl = quyet(conn, _bat("C4"), 5, NOW, chu_da_duyet=True)
    assert kl.ket_qua == "tu_choi" and "trần" in kl.ly_do and "1.050.000đ" in kl.ly_do
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    conn.execute("UPDATE qc_doi_tuong SET ngan_sach_ngay = 800000 WHERE ma = 'C3'")
    assert _kq(conn, _bat("N1"), 5) == "tu_choi"  # 800.000 + 300.000


def test_reenable_campaign_whose_ad_sets_are_already_counted(conn):
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", 300000, 1)
    _dt(conn, "C4", "chien_dich", None, "PAUSED", None, 1)  # chiến dịch không đặt ngân sách
    _dt(conn, "N4", "nhom", "C4", "ACTIVE", 200000, 0)
    _dt(conn, "N5", "nhom", "C4", "ACTIVE", 150000, 0)
    # đang tính: N1 300.000 + C3 300.000 + N4 200.000 + N5 150.000 = 950.000 ≤ trần.
    # Bật C4 không thêm đồng nào, nên không được cộng hai lần ngân sách của N4, N5.
    assert _kq(conn, _bat("C4"), 5) == "tu_lam"
    assert _kq(conn, _bat("C4"), 1, chu_da_duyet=True) == "tu_lam"


def test_missing_cap_row_refuses_money_changes(conn):
    conn.execute("DELETE FROM qc_tran")
    for de_nghi in (_dn(moi=200000), _bat()):
        kl = quyet(conn, de_nghi, 5, NOW, chu_da_duyet=True)
        assert kl.ket_qua == "tu_choi" and "trần" in kl.ly_do
    assert _kq(conn, _tat(), 5) == "tu_lam"


def test_unknown_things_refused(conn):
    for cap in (3, 5):
        assert _kq(conn, _dn(loai="xoa"), cap) == "tu_choi"
        assert _kq(conn, _dn(loai="xoa"), cap, chu_da_duyet=True) == "tu_choi"
    for moi in (None, 0, -5):
        assert _kq(conn, _dn(moi=moi), 5, chu_da_duyet=True) == "tu_choi"
    assert _kq(conn, _dn(moi=200000, doi_tuong="X9"), 5) == "tu_choi"
    assert _kq(conn, _dn(moi=200000, tai_khoan="act_x"), 5) == "tu_choi"


def test_account_off_or_mismatched_refused(conn):
    conn.execute(
        "INSERT INTO qc_tai_khoan (ma, nen_tang, ten, tien_te, bat) VALUES ('act_2', 'meta', 'Shop Khác', 'VND', 1)"
    )
    _dt(conn, "N9", "nhom", None, "ACTIVE", 100000, 1, tai_khoan="act_2")
    assert _kq(conn, _dn(cu=100000, moi=90000, doi_tuong="N9"), 5) == "tu_choi"  # đối tượng của tài khoản khác
    assert _kq(conn, _dn(moi=200000, tien_te="USD"), 5) == "tu_choi"  # nhầm tiền tệ
    conn.execute("UPDATE qc_tai_khoan SET bat = 0 WHERE ma = 'act_1'")
    assert _kq(conn, _dn(moi=200000), 5) == "tu_choi"
    assert _kq(conn, _tat(), 5, chu_da_duyet=True) == "tu_choi"


def test_in_flight_increase_counts_toward_cap(conn):
    """C1 (ca tái hiện): N1 300.000 → 600.000 chưa rõ kết quả thì N2 300.000 → 600.000 không được qua trần."""
    _dt(conn, "N2", "nhom", "C1", "ACTIVE", 300000, 1)
    for tt in ("cho_gui", "da_gui", "khong_ro"):
        conn.execute("DELETE FROM qc_so_thao_tac")
        _so(conn, "ngan_sach", 300000, 600000, NOW - timedelta(minutes=30), trang_thai=tt)
        kl = quyet(conn, _dn(doi_tuong="N2", moi=600000), 5, NOW)
        assert kl.ket_qua == "tu_choi" and "1.200.000đ" in kl.ly_do, tt
    # việc đã hỏng thì không tính nữa
    conn.execute("UPDATE qc_so_thao_tac SET trang_thai = 'loi'")
    assert _kq(conn, _dn(doi_tuong="N2", moi=600000), 5) == "tu_lam"


def test_in_flight_counts_but_cuts_still_pass(conn):
    _dt(conn, "N2", "nhom", "C1", "ACTIVE", 300000, 1)
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", 300000, 1)
    _so(conn, "ngan_sach", 300000, 900000, NOW - timedelta(minutes=30), trang_thai="khong_ro")
    # tổng tính cả việc đang bay: N1 900.000 + N2 300.000 + C3 300.000 = 1.500.000 > trần
    assert _kq(conn, _dn(doi_tuong="N2", moi=200000), 5) == "tu_lam"  # giảm vẫn làm được
    assert _kq(conn, _dn(doi_tuong="N2", moi=200000), 1, chu_da_duyet=True) == "tu_lam"
    assert _kq(conn, _dn(doi_tuong="N2", moi=310000), 5, chu_da_duyet=True) == "tu_choi"


def test_in_flight_enable_counts_toward_cap(conn):
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'N1'")
    _dt(conn, "N2", "nhom", "C1", "ACTIVE", 600000, 1)
    _so(conn, "bat", 0, 1, NOW - timedelta(minutes=30), trang_thai="da_gui")  # N1 đang được bật
    kl = quyet(conn, _dn(doi_tuong="N2", cu=600000, moi=720000), 5, NOW)
    assert kl.ket_qua == "tu_choi" and "1.020.000đ" in kl.ly_do


_TRON_DOI = "ngân sách trọn đời, em không tính được trần ngày"


def test_lifetime_budget_in_tree_refuses_money_changes(conn):
    """C2: đối tượng, tổ tiên hoặc con cháu có ngân sách trọn đời thì không bật, không đổi ngân sách hay giá thầu."""
    viec = (_dn(moi=330000), _dn(moi=200000), _bat(), _dn(loai="gia_thau", cu=10000, moi=9000))
    for co_tron_doi, doi_tuong in (("C1", "N1"), ("N1", "N1"), ("N1", "C1")):  # tổ tiên, chính nó, con cháu
        conn.execute("UPDATE qc_doi_tuong SET ngan_sach_tron_doi = NULL")
        conn.execute("UPDATE qc_doi_tuong SET ngan_sach_tron_doi = 5000000 WHERE ma = ?", (co_tron_doi,))
        for de_nghi in viec:
            de_nghi.doi_tuong = doi_tuong
            for duyet in (False, True):
                kl = quyet(conn, de_nghi, 5, NOW, chu_da_duyet=duyet)
                assert kl.ket_qua == "tu_choi" and _TRON_DOI in kl.ly_do, (co_tron_doi, doi_tuong, de_nghi.loai)
        assert _kq(conn, _tat(doi_tuong), 5) == "tu_lam"  # tắt luôn được
        assert _kq(conn, _tat(doi_tuong), 1, chu_da_duyet=True) == "tu_lam"


def test_running_lifetime_budget_blocks_increases_in_currency(conn):
    """C2: một mục quản lý đang chạy bằng ngân sách trọn đời thì tổng không tin được: cấm tăng và bật."""
    _dt(conn, "C3", "chien_dich", None, "ACTIVE", None, 1)
    _dt(conn, "N3", "nhom", "C3", "PAUSED", 100000, 0)
    conn.execute("UPDATE qc_doi_tuong SET ngan_sach_tron_doi = 9000000 WHERE ma = 'C3'")
    for de_nghi in (_dn(moi=330000), _bat("N1")):
        for duyet in (False, True):
            kl = quyet(conn, de_nghi, 5, NOW, chu_da_duyet=duyet)
            assert kl.ket_qua == "tu_choi" and _TRON_DOI in kl.ly_do
    assert _kq(conn, _dn(moi=200000), 5) == "tu_lam"  # giảm vẫn được
    assert _kq(conn, _tat(), 5) == "tu_lam"
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'PAUSED' WHERE ma = 'C3'")  # không chạy thì không cấm
    assert _kq(conn, _dn(moi=330000), 5) == "tu_lam"
    conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'ACTIVE', quan_ly = 0 WHERE ma = 'C3'")  # không quản lý
    assert _kq(conn, _dn(moi=330000), 5) == "tu_lam"


def test_stale_old_value_asks(conn):
    # sổ đang ghi 300.000đ nhưng đề nghị lấy số cũ 250.000đ: phần trăm tính sai nên phải hỏi
    assert _kq(conn, _dn(cu=250000, moi=300000), 4) == "hoi_chu"
    assert _kq(conn, _dn(cu=400000, moi=200000), 3) == "hoi_chu"


# --- Luật tắt ---------------------------------------------------------------------------------


def test_pause_rule_thresholds(conn):
    _so_lieu(conn, "2026-12-08", "Q1", 99999, 0)
    assert not khop_luat_tat(conn, "Q1", NOW)
    conn.execute("UPDATE qc_so_lieu SET chi = 100000")  # đúng 2 lần mục tiêu, 0 kết quả
    assert khop_luat_tat(conn, "Q1", NOW)
    assert khop_luat_tat(conn, "N1", NOW) and khop_luat_tat(conn, "C1", NOW)  # cộng quảng cáo con
    conn.execute("UPDATE qc_so_lieu SET chi = 150000, ket_qua = 2")  # 75.000đ mỗi kết quả = 1,5 lần
    assert not khop_luat_tat(conn, "N1", NOW)
    conn.execute("UPDATE qc_so_lieu SET chi = 150002")  # 75.001đ > 1,5 lần
    assert khop_luat_tat(conn, "N1", NOW)


def test_pause_rule_window_and_target(conn):
    _so_lieu(conn, "2026-12-05", "Q1", 500000, 0)  # ngoài 3 ngày gần nhất
    assert not khop_luat_tat(conn, "N1", NOW)
    _so_lieu(conn, "2026-12-06", "Q1", 500000, 0)
    assert khop_luat_tat(conn, "N1", NOW)
    # 18:30 giờ UTC ngày 08/12 đã là 01:30 ngày 09/12 ở Việt Nam: ngày 06/12 rơi khỏi cửa sổ
    assert not khop_luat_tat(conn, "N1", datetime(2026, 12, 8, 18, 30, tzinfo=timezone.utc))
    conn.execute("UPDATE qc_tai_khoan SET gia_muc_tieu = NULL")
    assert not khop_luat_tat(conn, "N1", NOW)
    assert _kq(conn, _tat(), 3) == "hoi_chu"
    conn.execute("UPDATE qc_tai_khoan SET gia_muc_tieu = 0")
    assert not khop_luat_tat(conn, "N1", NOW)
    assert not khop_luat_tat(conn, "X9", NOW)


# --- Hàm thuần và lời cho chủ -----------------------------------------------------------------


def test_quyet_never_writes_and_speaks_plainly(conn):
    for ngay in ("2026-12-06", "2026-12-07", "2026-12-08"):
        _so_lieu(conn, ngay, "Q1", 40000, 0)
    _so(conn, "tat", 1, 0, NOW - timedelta(days=2))
    conn.commit()

    def chan_ghi(hanh_dong, *_):
        if hanh_dong in (sqlite3.SQLITE_INSERT, sqlite3.SQLITE_UPDATE, sqlite3.SQLITE_DELETE,
                         sqlite3.SQLITE_CREATE_TABLE, sqlite3.SQLITE_DROP_TABLE, sqlite3.SQLITE_ALTER_TABLE):
            return sqlite3.SQLITE_DENY
        return sqlite3.SQLITE_OK

    cac_de_nghi = (
        _dn(moi=1200000), _dn(moi=330000), _dn(moi=150000), _dn(moi=149999), _dn(moi=375000), _tat(), _bat(),
        _dn(loai="gia_thau", cu=10000, moi=12000), _dn(doi_tuong="C2"), _dn(vai="tiktok-ads"), _dn(loai="xoa"),
        _dn(doi_tuong="X9"), _dn(moi=None),
    )
    loi = []
    for dang_dung in (False, True):
        _dung(conn, dang_dung)
        conn.commit()
        truoc = conn.total_changes
        conn.set_authorizer(chan_ghi)
        for cap in (1, 2, 3, 4, 5):
            for de_nghi in cac_de_nghi:
                for duyet in (False, True):
                    loi.append(quyet(conn, de_nghi, cap, NOW, chu_da_duyet=duyet).ly_do)
        assert khop_luat_tat(conn, "N1", NOW)
        conn.set_authorizer(None)
        assert conn.total_changes == truoc
    cam = re.compile(r"\b(lv|token|phiếu|vai|api)\b", re.IGNORECASE)
    for cau in loi:
        assert cau.strip() and not cam.search(cau), cau
