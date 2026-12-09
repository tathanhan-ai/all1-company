"""Task 6: sổ thao tác và bộ thực hiện (Meta giả lập cục bộ, không gọi mạng thật)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.quang_cao import so
from ai_office.quang_cao import thuc_hien as mod_thuc_hien
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.quang_cao.thuc_hien import doi_soat, thuc_hien

NOW = datetime(2026, 12, 8, 9, 0, tzinfo=timezone(timedelta(hours=7)))


@pytest.fixture
def db(tmp_path):
    conn = sqlite3.connect(tmp_path / "qc.db")
    so.ensure_schema(conn)
    conn.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    conn.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, tien_te) VALUES ('1', 1, 'meta', 'VND')")
    conn.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, trang_thai, ngan_sach_ngay) "
                 "VALUES ('N1', '1', 'nhom', 'ACTIVE', 300000)")
    conn.commit()
    yield conn
    conn.close()


def _seed(m, ngan_sach="300000", status="ACTIVE"):
    m.them_tai_khoan("1", "Shop", "VND")
    m.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm 1", "status": status,
                         "daily_budget": ngan_sach, "bid_amount": "5000", "campaign_id": "C1"}


def _de_nghi(conn, ma="D1", loai="ngan_sach", cu=300000, moi=360000, trang_thai="da_duyet"):
    conn.execute(
        "INSERT INTO qc_de_nghi (ma, vai, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, tien_te, trang_thai) "
        "VALUES (?, 'toi_uu', '1', 'N1', ?, ?, ?, 'VND', ?)", (ma, loai, cu, moi, trang_thai))
    conn.commit()


def _tt(conn, ma="D1"):
    return conn.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def _so(conn):
    return conn.execute("SELECT trang_thai, loi, nguon FROM qc_so_thao_tac ORDER BY id").fetchall()


def _meta(m):
    return Meta("tok", goc=m.goc)


def _posts(m):
    return [c for c in m.lan_goi if c[0] == "POST"]


def test_happy_path_writes_ledger_before_call(db, meta_gia, tmp_path):
    _seed(meta_gia)
    _de_nghi(db)
    thay = []

    def khi_goi(method, path, form):
        if method == "POST" or not thay:
            c2 = sqlite3.connect(tmp_path / "qc.db")
            try:
                thay.append(c2.execute("SELECT trang_thai FROM qc_so_thao_tac WHERE de_nghi='D1'").fetchall())
            finally:
                c2.close()

    meta_gia.khi_goi = khi_goi
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="chu_duyet", now=NOW) == "da_lam"
    # dòng sổ cho_gui đã commit trước lần đọc đầu; da_gui đã commit trước khi POST tới máy chủ
    assert thay == [[("cho_gui",)], [("da_gui",)]]
    ds = [m for m, _, _ in meta_gia.lan_goi]
    assert ds.count("POST") == 1 and ds[0] == "GET" and ds[-1] == "GET" and ds.index("POST") > 0
    assert meta_gia.doi_tuong["N1"]["daily_budget"] == "360000"
    assert _so(db) == [("xong", None, "chu_duyet")]
    assert _tt(db) == "da_lam"
    assert db.execute("SELECT ngan_sach_ngay FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == 360000


def test_changed_by_human_cancels(db, meta_gia):
    _seed(meta_gia, ngan_sach="400000")
    _de_nghi(db)
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "huy"
    assert _posts(meta_gia) == []
    assert _so(db) == [("loi", "số đã đổi", "tu_lam")]
    assert _tt(db) == "huy"


def test_status_changed_by_human_cancels(db, meta_gia):
    _seed(meta_gia, status="PAUSED")
    _de_nghi(db, loai="tat", cu=1, moi=0)
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "huy"
    assert _posts(meta_gia) == []


def test_turn_off_and_on(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db, loai="tat", cu=1, moi=0)
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="cau_chi", now=NOW) == "da_lam"
    assert meta_gia.doi_tuong["N1"]["status"] == "PAUSED"
    assert db.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == "PAUSED"
    _de_nghi(db, ma="D2", loai="bat", cu=0, moi=1)
    assert thuc_hien(db, _meta(meta_gia), "D2", nguon="cau_chi", now=NOW) == "da_lam"
    assert meta_gia.doi_tuong["N1"]["status"] == "ACTIVE"


def test_auth_error_keeps_proposal_pending_and_marks_connection(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    meta_gia.loi_tiep = "190"
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="chu_duyet", now=NOW) == "da_duyet"
    assert _tt(db) == "da_duyet"
    assert [s[0] for s in _so(db)] == ["loi"]
    assert db.execute("SELECT trang_thai FROM qc_ket_noi WHERE id=1").fetchone()[0] == "loi_xac_thuc"
    tin = json.loads(db.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa='bao_nguoi_cai_dat'").fetchone()[0])
    assert len(tin) == 1 and tin[0]["ket_noi_id"] == 1 and "tok" not in tin[0]["noi_dung"].lower()
    assert _posts(meta_gia) == []


def test_network_after_send_is_unknown_then_reconciled(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    meta_gia.ngat_tiep = True
    nt = _meta(meta_gia)
    assert thuc_hien(db, nt, "D1", nguon="chu_duyet", now=NOW) == "da_duyet"
    assert [s[0] for s in _so(db)] == ["khong_ro"]
    # chạy lại không bao giờ gửi lần hai
    assert thuc_hien(db, nt, "D1", nguon="chu_duyet", now=NOW) == "da_duyet"
    assert len(_posts(meta_gia)) == 1
    assert doi_soat(db, lambda _t: nt, NOW) == 1
    assert [s[0] for s in _so(db)] == ["xong"]
    assert _tt(db) == "da_lam"
    assert db.execute("SELECT ngan_sach_ngay FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == 360000


def test_reconcile_not_applied_marks_error_and_allows_retry(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    meta_gia.ngat_tiep = True
    nt = _meta(meta_gia)
    thuc_hien(db, nt, "D1", nguon="chu_duyet", now=NOW)
    meta_gia.doi_tuong["N1"]["daily_budget"] = "300000"  # nền tảng thực ra chưa nhận
    assert doi_soat(db, lambda _t: nt, NOW + timedelta(minutes=1)) == 0  # còn trong thời gian chờ
    assert _so(db)[0][0] == "khong_ro"
    assert doi_soat(db, lambda _t: nt, NOW + timedelta(minutes=6)) == 1
    assert _so(db)[0][0] == "loi"
    assert _tt(db) == "da_duyet"
    assert thuc_hien(db, nt, "D1", nguon="chu_duyet", now=NOW) == "da_lam"
    assert len(_posts(meta_gia)) == 2


def test_network_before_send_is_transient(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    nt = Meta("tok", goc="http://127.0.0.1:1")  # cổng đóng: đọc lại thất bại, chưa gửi gì
    assert thuc_hien(db, nt, "D1", nguon="tu_lam", now=NOW) == "da_duyet"
    assert [s[0] for s in _so(db)] == ["loi"]


def test_finished_proposal_is_never_resent(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    nt = _meta(meta_gia)
    assert thuc_hien(db, nt, "D1", nguon="tu_lam", now=NOW) == "da_lam"
    assert thuc_hien(db, nt, "D1", nguon="tu_lam", now=NOW) == "da_lam"
    assert len(_posts(meta_gia)) == 1
    _de_nghi(db, ma="D3", trang_thai="het_han")
    assert thuc_hien(db, nt, "D3", nguon="tu_lam", now=NOW) == "het_han"
    assert len(_posts(meta_gia)) == 1


def test_unknown_kind_is_error(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db, loai="la")
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "loi"
    assert _posts(meta_gia) == []


def _them_so(conn, trang_thai, luc, ma="D1"):
    conn.execute(
        "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
        "nguon, luc) VALUES (?, '1', 'N1', 'ngan_sach', 300000, 360000, ?, 'tu_lam', ?)",
        (ma, trang_thai, luc.isoformat(timespec="seconds")))
    conn.commit()


def test_stale_da_gui_is_reconciled(db, meta_gia):
    _seed(meta_gia, ngan_sach="360000")
    _de_nghi(db)
    _them_so(db, "da_gui", NOW - timedelta(minutes=10))
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 1
    assert [s[0] for s in _so(db)] == ["xong"]
    assert _tt(db) == "da_lam"


def test_young_da_gui_is_left_alone(db, meta_gia):
    _seed(meta_gia, ngan_sach="360000")
    _de_nghi(db)
    _them_so(db, "da_gui", NOW - timedelta(minutes=2))
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 0
    assert [s[0] for s in _so(db)] == ["da_gui"]
    assert _tt(db) == "da_duyet"


def test_rate_limit_on_write_is_retried_next_round(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    meta_gia.khi_goi = lambda m, p, f: setattr(meta_gia, "loi_tiep", "17") if m == "POST" else None
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "da_duyet"
    assert [s[0] for s in _so(db)] == ["loi"]
    assert meta_gia.doi_tuong["N1"]["daily_budget"] == "300000"
    meta_gia.khi_goi = None
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "da_lam"


def test_refusal_on_write_marks_proposal_error(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    meta_gia.khi_goi = lambda m, p, f: setattr(meta_gia, "loi_tiep", "200") if m == "POST" else None
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "loi"
    assert [s[0] for s in _so(db)] == ["loi"]
    assert _tt(db) == "loi"
    assert len(_posts(meta_gia)) == 1


def test_auth_error_on_reread_after_write_is_unknown(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    visto = []

    def khi_goi(m, p, f):
        if m == "POST":
            visto.append(1)
        elif visto:
            meta_gia.loi_tiep = "190"

    meta_gia.khi_goi = khi_goi
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "da_duyet"
    assert [s[0] for s in _so(db)] == ["khong_ro"]
    assert db.execute("SELECT trang_thai FROM qc_ket_noi WHERE id=1").fetchone()[0] == "loi_xac_thuc"
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "da_duyet"
    assert len(_posts(meta_gia)) == 1


@pytest.mark.parametrize("loai,cu_db,kq", [("tat", "ACTIVE", "PAUSED"), ("bat", "PAUSED", "ACTIVE")])
def test_on_off_with_null_values(db, meta_gia, loai, cu_db, kq):
    _seed(meta_gia, status=cu_db)
    db.execute("UPDATE qc_doi_tuong SET trang_thai = ? WHERE ma = 'N1'", (cu_db,))
    _de_nghi(db, loai=loai, cu=None, moi=None)
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "da_lam"
    assert meta_gia.doi_tuong["N1"]["status"] == kq
    assert db.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == kq
    assert db.execute("SELECT gia_tri_moi FROM qc_so_thao_tac").fetchone()[0] == (0 if loai == "tat" else 1)


def test_reconcile_unreadable_object_is_resolved(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    _them_so(db, "khong_ro", NOW - timedelta(minutes=1))
    del meta_gia.doi_tuong["N1"]  # khong_tim_thay
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 1
    assert _so(db)[0][0] == "loi"
    assert _tt(db) == "da_duyet"
    calls = len(meta_gia.lan_goi)
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 0  # không đọc lại mãi
    assert len(meta_gia.lan_goi) == calls


def test_reconcile_isolates_each_row(db, meta_gia, caplog):
    """M2: một dòng sổ gây lỗi lạ không chặn các dòng khác; dòng đó giữ nguyên, log chỉ có tên loại lỗi."""
    _seed(meta_gia)
    meta_gia.doi_tuong["N1"]["daily_budget"] = "360000"
    db.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, trang_thai, ngan_sach_ngay) "
               "VALUES ('N9', '1', 'nhom', 'ACTIVE', 300000)")
    db.execute("INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
               "nguon, luc) VALUES ('D9', '1', 'N9', 'ngan_sach', 300000, 360000, 'khong_ro', 'tu_lam', ?)",
               ((NOW - timedelta(minutes=1)).isoformat(timespec="seconds"),))
    db.commit()
    _de_nghi(db)
    _them_so(db, "khong_ro", NOW - timedelta(minutes=1))
    that = _meta(meta_gia)

    class Hong:
        def mot_doi_tuong(self, ma):
            if ma == "N9":
                raise ValueError("dữ liệu lạ bi-mat-456")
            return that.mot_doi_tuong(ma)

    with caplog.at_level("WARNING"):
        assert doi_soat(db, lambda _t: Hong(), NOW) == 1
    hang = dict(db.execute("SELECT de_nghi, trang_thai FROM qc_so_thao_tac").fetchall())
    assert hang == {"D9": "khong_ro", "D1": "xong"}
    assert _tt(db) == "da_lam"
    assert "ValueError" in caplog.text and "bi-mat-456" not in caplog.text


def test_reconcile_transient_read_error_keeps_row(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    _them_so(db, "khong_ro", NOW - timedelta(minutes=10))
    meta_gia.loi_tiep = "17"
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 0
    assert _so(db)[0][0] == "khong_ro"


def test_reconcile_young_row_with_old_value_unchanged_and_new_value_resolves(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    _them_so(db, "khong_ro", NOW - timedelta(minutes=2))
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 0
    assert _so(db)[0][0] == "khong_ro"
    meta_gia.doi_tuong["N1"]["daily_budget"] = "360000"
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 1
    assert _so(db)[0][0] == "xong" and _tt(db) == "da_lam"


def test_mismatch_right_after_200_is_unknown_not_resent(db, meta_gia):
    _seed(meta_gia)
    _de_nghi(db)
    nt = _meta(meta_gia)
    goc = meta_gia.doi_tuong["N1"]
    ban = []

    def khi_goi(m, p, f):
        if m == "GET" and ban:  # đọc lại sau POST: nền tảng chưa kịp cập nhật
            goc["daily_budget"] = "300000"
        if m == "POST":
            ban.append(1)

    meta_gia.khi_goi = khi_goi
    assert thuc_hien(db, nt, "D1", nguon="tu_lam", now=NOW) == "da_duyet"
    assert [s[0] for s in _so(db)] == ["khong_ro"]
    assert thuc_hien(db, nt, "D1", nguon="tu_lam", now=NOW) == "da_duyet"
    assert len(_posts(meta_gia)) == 1


# ---- Task 12a ------------------------------------------------------------------

def _doi_tuong(conn):
    return conn.execute("SELECT trang_thai, ngan_sach_ngay, gia_thau FROM qc_doi_tuong WHERE ma='N1'").fetchone()


def test_cancel_refreshes_object_from_pre_write_read(db, meta_gia):
    """12a-1a: huỷ vì số trên nền tảng đã khác thì sổ đối tượng nhận đúng lần đọc đó (trạng thái, ngân sách,
    giá thầu); đổi bật/tắt do người ngoài thì ghi sổ như lúc thu số liệu."""
    _seed(meta_gia, ngan_sach="400000", status="PAUSED")
    meta_gia.doi_tuong["N1"]["bid_amount"] = "7000"
    _de_nghi(db)
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "huy"
    assert _doi_tuong(db) == ("PAUSED", 400000, 7000)
    assert db.execute("SELECT de_nghi, loai, gia_tri_cu, gia_tri_moi, trang_thai FROM qc_so_thao_tac "
                      "WHERE nguon = 'ben_ngoai'").fetchall() == [(None, "tat", 1, 0, "xong")]
    assert _posts(meta_gia) == []


@pytest.mark.parametrize("luc_mat", ["truoc_khi_ghi", "khi_ghi"])
def test_object_not_found_marks_object_gone(db, meta_gia, luc_mat):
    """12a-1a: nền tảng báo không tìm thấy đối tượng thì sổ ghi KHONG_CON (cầu chì thôi nhắm vào nó)."""
    _seed(meta_gia)
    _de_nghi(db)
    if luc_mat == "truoc_khi_ghi":
        del meta_gia.doi_tuong["N1"]
    else:
        meta_gia.khi_goi = lambda m, p, f: meta_gia.doi_tuong.pop("N1", None) if m == "POST" else None
    assert thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW) == "huy"
    assert _doi_tuong(db)[0] == "KHONG_CON"


def test_ledger_flags_rows_that_were_sent(db, meta_gia):
    """12a-1c: dòng sổ nhớ lúc đã gửi; dòng lỗi trước khi gửi thì không có."""
    _seed(meta_gia, ngan_sach="400000")
    _de_nghi(db)
    thuc_hien(db, _meta(meta_gia), "D1", nguon="tu_lam", now=NOW)  # huỷ trước khi gửi
    meta_gia.doi_tuong["N1"]["daily_budget"] = "300000"
    _de_nghi(db, ma="D2")
    meta_gia.khi_goi = lambda m, p, f: setattr(meta_gia, "loi_tiep", "200") if m == "POST" else None
    assert thuc_hien(db, _meta(meta_gia), "D2", nguon="tu_lam", now=NOW) == "loi"  # gửi rồi bị từ chối
    hang = db.execute("SELECT de_nghi, trang_thai, da_gui_luc FROM qc_so_thao_tac WHERE nguon = 'tu_lam' "
                      "ORDER BY id").fetchall()
    assert hang == [("D1", "loi", None), ("D2", "loi", NOW.isoformat(timespec="seconds"))]


def test_reconcile_sweeps_stale_unsent_rows(db, meta_gia):
    """12a-2: dòng cho_gui quá 5 phút chưa từng gửi lệnh: đổi thành loi ("chưa gửi") và thôi tính vào trần;
    dòng cho_gui mới thì để yên."""
    _seed(meta_gia)
    db.execute("UPDATE qc_doi_tuong SET quan_ly = 1")
    _de_nghi(db)
    _them_so(db, "cho_gui", NOW - timedelta(minutes=6))
    assert so.tong_ngan_sach_dang_chay(db, "VND") == 360000
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 1
    assert _so(db) == [("loi", "chưa gửi", "tu_lam")]
    assert so.tong_ngan_sach_dang_chay(db, "VND") == 300000
    assert meta_gia.lan_goi == []
    assert _tt(db) == "da_duyet"
    _them_so(db, "cho_gui", NOW - timedelta(minutes=2), ma="D2")
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 0
    assert _so(db)[-1][0] == "cho_gui"


def test_reconcile_rolls_back_failed_row_before_next(db, meta_gia, monkeypatch, tmp_path):
    """12a-7: dòng sổ hỏng giữa chừng: phần ghi dở của nó bị huỷ, không bị dòng sau commit theo."""
    _seed(meta_gia, ngan_sach="360000")
    meta_gia.doi_tuong["N9"] = dict(meta_gia.doi_tuong["N1"], id="N9")
    db.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, trang_thai, ngan_sach_ngay) "
               "VALUES ('N9', '1', 'nhom', 'ACTIVE', 300000)")
    db.execute("INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
               "nguon, luc) VALUES ('D9', '1', 'N9', 'ngan_sach', 300000, 360000, 'khong_ro', 'tu_lam', ?)",
               ((NOW - timedelta(minutes=1)).isoformat(timespec="seconds"),))
    db.commit()
    _de_nghi(db)
    _them_so(db, "khong_ro", NOW - timedelta(minutes=1))
    goc = mod_thuc_hien._dat_so

    def hong(conn, so_id, trang_thai, loi, now):
        if trang_thai == "xong" and conn.execute("SELECT de_nghi FROM qc_so_thao_tac WHERE id = ?",
                                                 (so_id,)).fetchone()[0] == "D9":
            raise sqlite3.OperationalError("database is locked")
        return goc(conn, so_id, trang_thai, loi, now)

    monkeypatch.setattr(mod_thuc_hien, "_dat_so", hong)
    assert doi_soat(db, lambda _t: _meta(meta_gia), NOW) == 1
    c2 = sqlite3.connect(tmp_path / "qc.db")
    try:
        assert c2.execute("SELECT ngan_sach_ngay FROM qc_doi_tuong WHERE ma='N9'").fetchone()[0] == 300000
        assert dict(c2.execute("SELECT de_nghi, trang_thai FROM qc_so_thao_tac").fetchall()) == {
            "D9": "khong_ro", "D1": "xong"}
    finally:
        c2.close()
