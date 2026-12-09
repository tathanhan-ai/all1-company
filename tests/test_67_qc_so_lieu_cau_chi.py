"""Task 8: thu số liệu, cầu chì tiền và báo cáo ngày (Meta giả lập cục bộ, không gọi mạng thật)."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import cap, de_nghi, luat, so, so_lieu
from ai_office.quang_cao.nen_tang.chung import LoiNenTang
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema

VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 15, 0, tzinfo=VN_TZ)
HOM_NAY = "2026-12-08"
HOM_QUA = "2026-12-07"


@pytest.fixture()
def db(tmp_path: Path):
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat, loai_ket_qua) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1, 'tin_nhan')")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, NULL)")
    c.commit()
    yield c
    c.close()
    store.close()


def _nt(m):
    client = Meta("tok", goc=m.goc)
    return lambda tai_khoan: client


def _adset(m, ma, ten):
    m.doi_tuong[ma] = {"id": ma, "cap": "adset", "account_id": "1", "name": ten, "status": "ACTIVE",
                       "daily_budget": "300000", "bid_amount": "5000", "campaign_id": "C1"}


def _ad(m, ma, cha):
    m.doi_tuong[ma] = {"id": ma, "cap": "ad", "account_id": "1", "name": ma, "status": "ACTIVE",
                       "adset_id": cha, "campaign_id": "C1"}


def _dt(conn, ma, cap_, cha, ql, ten=None, trang_thai="ACTIVE", ngan_sach=None):
    conn.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, quan_ly) "
                 "VALUES (?, '1', ?, ?, ?, ?, ?, ?)", (ma, cap_, cha, ten or ma, trang_thai, ngan_sach, ql))
    conn.commit()


def _chi(conn, doi_tuong, chi, ngay=HOM_NAY, ket_qua=0):
    conn.execute("INSERT OR REPLACE INTO qc_so_lieu (ngay, doi_tuong, chi, hien_thi, bam, ket_qua) "
                 "VALUES (?, ?, ?, 100, 5, ?)", (ngay, doi_tuong, chi, ket_qua))
    conn.commit()


def _de_nghi_xong(conn, ma, vai, doi_tuong, loai, cu, moi, nguon, luc, trang_thai="da_lam"):
    conn.execute(
        "INSERT INTO qc_de_nghi (ma, vai, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, tien_te, ly_do, "
        "dan_chung, ma_bam, trang_thai, luc_tao, het_han) VALUES (?, ?, '1', ?, ?, ?, ?, 'VND', 'x', 'y', 'h', ?, ?, ?)",
        (ma, vai, doi_tuong, loai, cu, moi, trang_thai, luc.isoformat(timespec="seconds"),
         (luc + timedelta(hours=24)).isoformat(timespec="seconds")))
    conn.execute(
        "INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
        "nguon, luc) VALUES (?, '1', ?, ?, ?, ?, 'xong', ?, ?)",
        (ma, doi_tuong, loai, cu, moi, nguon, luc.isoformat(timespec="seconds")))
    conn.commit()


def _hai_nhom(conn, m):
    """N1, N2 là nhóm quản lý (mỗi nhóm một quảng cáo); N1 vừa được vai tăng ngân sách."""
    for n, a in (("N1", "A1"), ("N2", "A2")):
        _dt(conn, n, "nhom", None, 1, ten=f"Nhóm {n[1]}", ngan_sach=300000)
        _dt(conn, a, "quang_cao", n, 0)
        _adset(m, n, f"Nhóm {n[1]}")
        _ad(m, a, n)
    _de_nghi_xong(conn, "QC-20261208-900", VAI, "N1", "ngan_sach", 300000, 360000, "tu_lam", NOW - timedelta(hours=2))


def _status(m, ma):
    return m.doi_tuong[ma]["status"]


def _loi_ceo(conn):
    if not conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'channel_outbox'").fetchone():
        return []
    return [t for (t,) in conn.execute("SELECT content_text FROM channel_outbox ORDER BY id").fetchall()]


# ---- thu ---------------------------------------------------------------------

def test_collect_keeps_managed_flag(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _adset(meta_gia, "N1", "Nhóm 1")
    _adset(meta_gia, "N2", "Nhóm 2")
    _dt(db, "N1", "nhom", None, 1, ten="cũ")
    _dt(db, "GONE", "nhom", None, 1)
    meta_gia.insights["1"] = [
        {"ad_id": "A1", "date_start": HOM_QUA, "spend": "1000", "impressions": "10", "clicks": "2",
         "actions": [{"action_type": "onsite_conversion.messaging_conversation_started_7d", "value": "3"}]},
        {"ad_id": "A1", "date_start": HOM_NAY, "spend": "2000", "impressions": "20", "clicks": "4"},
    ]
    _chi(db, "A1", 999, HOM_NAY)  # bị ghi đè
    n = so_lieu.thu(db, _nt(meta_gia)("1"), "1", NOW)
    assert n == 2
    assert db.execute("SELECT quan_ly, ten FROM qc_doi_tuong WHERE ma='N1'").fetchone() == (1, "Nhóm 1")
    assert db.execute("SELECT quan_ly, luc_doc FROM qc_doi_tuong WHERE ma='N2'").fetchone()[0] == 0
    assert db.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma='GONE'").fetchone()[0] == "KHONG_CON"
    assert db.execute("SELECT chi, ket_qua FROM qc_so_lieu WHERE ngay=? AND doi_tuong='A1'", (HOM_NAY,)).fetchone() == (2000, 0)
    assert db.execute("SELECT chi, ket_qua FROM qc_so_lieu WHERE ngay=? AND doi_tuong='A1'", (HOM_QUA,)).fetchone() == (1000, 3)


def test_collect_records_external_status_change_in_ledger(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _adset(meta_gia, "N1", "Nhóm 1")
    _dt(db, "N1", "nhom", None, 1, ngan_sach=300000)
    meta_gia.doi_tuong["N1"]["status"] = "PAUSED"
    so_lieu.thu(db, _nt(meta_gia)("1"), "1", NOW)
    hang = db.execute("SELECT de_nghi, loai, gia_tri_cu, gia_tri_moi, trang_thai, nguon FROM qc_so_thao_tac").fetchall()
    assert hang == [(None, "tat", 1, 0, "xong", "ben_ngoai")]
    so_lieu.thu(db, _nt(meta_gia)("1"), "1", NOW)  # không đổi nữa thì không ghi thêm
    assert db.execute("SELECT COUNT(*) FROM qc_so_thao_tac").fetchone()[0] == 1


def test_collect_auth_error_flags_connection_and_reraises(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    meta_gia.loi_tiep = "190"
    with pytest.raises(LoiNenTang) as e:
        so_lieu.thu(db, _nt(meta_gia)("1"), "1", NOW)
    assert e.value.loai == "xac_thuc"
    assert db.execute("SELECT trang_thai FROM qc_ket_noi WHERE id=1").fetchone()[0] == "loi_xac_thuc"
    assert "bao_nguoi_cai_dat" in [k for (k,) in db.execute("SELECT khoa FROM qc_trang_thai")]


# ---- cầu chì -----------------------------------------------------------------

def test_fuse_pauses_recently_raised_only_then_all(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 300000)
    _chi(db, "A2", 250000)  # 550.000 >= trần 500.000
    xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    assert len(xong) == 1
    assert (_status(meta_gia, "N1"), _status(meta_gia, "N2")) == ("PAUSED", "ACTIVE")
    dn = db.execute("SELECT vai, loai, trang_thai FROM qc_de_nghi WHERE ma=?", (xong[0],)).fetchone()
    assert dn[:2] == ("he-thong", "tat")
    assert db.execute("SELECT nguon FROM qc_so_thao_tac WHERE de_nghi=?", (xong[0],)).fetchone()[0] == "cau_chi"
    loi = _loi_ceo(db)
    assert len(loi) == 1 and "cầu chì" in loi[0] and "550.000đ" in loi[0] and "500.000đ" in loi[0]
    assert db.execute("SELECT event_kind FROM channel_outbox").fetchone()[0] == "web_he_thong"
    # Chạy lại cùng mức: không làm gì thêm.
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=5)) == []
    assert _status(meta_gia, "N2") == "ACTIVE" and len(_loi_ceo(db)) == 1
    # Chi vượt 1,2 × trần: tắt hết nhóm quản lý còn chạy.
    _chi(db, "A2", 320000)  # 620.000 >= 600.000
    xong2 = so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=10))
    assert len(xong2) == 1 and _status(meta_gia, "N2") == "PAUSED"
    assert len(_loi_ceo(db)) == 2
    # Không quá hai bậc mỗi ngày.
    _chi(db, "A2", 900000)
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=15)) == []
    assert len(_loi_ceo(db)) == 2


def test_fuse_below_cap_does_nothing(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 100000)
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW) == []
    assert _status(meta_gia, "N1") == "ACTIVE" and _loi_ceo(db) == []


def test_fuse_ignores_unmanaged_but_reports(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _dt(db, "U1", "nhom", None, 0)
    _dt(db, "UA", "quang_cao", "U1", 0)
    _adset(meta_gia, "U1", "Ngoài")
    _chi(db, "A1", 100000)
    _chi(db, "UA", 450000)  # tổng 550.000 nhưng quản lý chỉ 100.000
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW) == []
    assert _status(meta_gia, "U1") == "ACTIVE" and _status(meta_gia, "N1") == "ACTIVE"
    loi = _loi_ceo(db)
    assert len(loi) == 1 and "không quản lý" in loi[0] and "550.000đ" in loi[0]
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=5)) == []
    assert len(_loi_ceo(db)) == 1  # mỗi tiền tệ một tin mỗi ngày


def test_fuse_incident_demotes_role_that_raised(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    db.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?,?,5,?)",
               (VAI, cap.KY_NANG, NOW.isoformat(timespec="seconds")))
    db.commit()
    _chi(db, "A1", 600000)
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    assert cap.cap_hien_tai(db, VAI) == 3
    assert json.loads(db.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa=?", (f"su_co:{VAI}",)).fetchone()[0])


def test_fuse_ignores_changes_older_than_24h(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    db.execute("UPDATE qc_so_thao_tac SET luc=?", ((NOW - timedelta(hours=30)).isoformat(timespec="seconds"),))
    db.commit()
    _chi(db, "A1", 600000)
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW) == []
    assert _status(meta_gia, "N1") == "ACTIVE"
    assert len(_loi_ceo(db)) == 1  # vẫn báo chủ


# ---- báo cáo ------------------------------------------------------------------

def test_daily_report_numbers(db, meta_gia):
    _dt(db, "N1", "nhom", None, 1, ten="Nhóm 1", ngan_sach=300000)
    _dt(db, "A1", "quang_cao", "N1", 0)
    _dt(db, "U1", "quang_cao", None, 0)
    _chi(db, "A1", 200000, HOM_NAY, ket_qua=4)
    _chi(db, "A1", 150000, HOM_QUA, ket_qua=0)
    _chi(db, "U1", 999999, HOM_NAY, ket_qua=9)  # không quản lý: không tính
    _de_nghi_xong(db, "QC-20261208-001", VAI, "N1", "tat", 1, 0, "tu_lam", NOW)
    _de_nghi_xong(db, "QC-20261208-002", "he-thong", "N1", "tat", 1, 0, "cau_chi", NOW)
    _de_nghi_xong(db, "QC-20261208-003", VAI, "N1", "bat", 0, 1, "chu_duyet", NOW)  # chủ duyệt: không vào "tự làm"
    _de_nghi_xong(db, "QC-20261207-001", VAI, "N1", "tat", 1, 0, "tu_lam", NOW - timedelta(days=1))
    db.execute("INSERT INTO qc_de_nghi (ma, vai, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, tien_te, "
               "ly_do, dan_chung, ma_bam, trang_thai, luc_tao, het_han) VALUES "
               "('QC-20261208-004', ?, '1', 'N1', 'ngan_sach', 300000, 360000, 'VND', 'x', 'y', 'h', 'cho_chu', ?, ?)",
               (VAI, NOW.isoformat(timespec="seconds"), (NOW + timedelta(hours=24)).isoformat(timespec="seconds")))
    db.commit()
    r = so_lieu.bao_cao_ngay(db, date(2026, 12, 8))
    assert r["ngay"] == HOM_NAY
    # I6: kèm chi của cả tài khoản (kể cả quảng cáo không quản lý) và cờ chạm trần
    assert r["theo_tien_te"] == [{"tien_te": "VND", "chi": 200000, "chi_hom_truoc": 150000, "ket_qua": 4,
                                  "gia_moi_ket_qua": 50000, "tran": 500000,
                                  "chi_ca_tai_khoan": 1199999, "vuot_tran": True}]
    assert [(x["ma"], x["nguon"]) for x in r["tu_lam"]] == [("QC-20261208-001", "tu_lam"), ("QC-20261208-002", "cau_chi")]
    assert 'tắt "Nhóm 1"' in r["tu_lam"][0]["cau"]
    assert [x["ma"] for x in r["cho_chu"]] == ["QC-20261208-004"]
    assert "300.000đ → 360.000đ" in r["cho_chu"][0]["cau"]
    r2 = so_lieu.bao_cao_ngay(db, date(2026, 12, 7))
    assert r2["theo_tien_te"][0]["gia_moi_ket_qua"] is None
    assert (r2["theo_tien_te"][0]["chi_ca_tai_khoan"], r2["theo_tien_te"][0]["vuot_tran"]) == (150000, False)


# ---- cầu chì: lỗi và tự chữa -------------------------------------------------

def _de_nghi_tat(conn, ma_dt):
    return conn.execute("SELECT ma, trang_thai FROM qc_de_nghi WHERE vai='he-thong' AND doi_tuong=? AND loai='tat'",
                        (ma_dt,)).fetchall()


def test_fuse_transient_error_is_not_claimed_and_is_retried(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 300000)
    _chi(db, "A2", 250000)
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)  # bậc 1: tắt N1
    _chi(db, "A2", 320000)  # 620.000 >= 1,2 × trần
    meta_gia.loi_tiep = "17"  # lỗi tạm thời (giới hạn) ngay lần gọi đầu của bậc 2
    xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=10))
    assert xong == [] and _status(meta_gia, "N2") == "ACTIVE"
    msg = _loi_ceo(db)[-1]
    assert "bậc hai" in msg and "chưa tắt được" in msg and "Nhóm 2" in msg and "Em đã tắt" not in msg
    assert len(_loi_ceo(db)) == 2
    assert [t for _, t in _de_nghi_tat(db, "N2")] == ["tu_lam"]
    # Lần sau (không có chi mới): tự thử lại đúng đề nghị cũ, không tạo thêm, không nhắc lại bậc.
    xong2 = so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=15))
    assert len(xong2) == 1 and _status(meta_gia, "N2") == "PAUSED"
    assert _de_nghi_tat(db, "N2") == [(xong2[0], "da_lam")]
    # I3: lần này tắt được thì báo chủ, có tên mục vừa tắt (không im lặng)
    loi = _loi_ceo(db)
    assert len(loi) == 3 and "Nhóm 2" in loi[-1] and "bậc hai" not in loi[-1]
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=20)) == []
    assert len(_loi_ceo(db)) == 3


def test_fuse_broken_account_does_not_block_others_and_ceo_is_told(db, meta_gia):
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    db.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) VALUES ('2', 1, 'meta', 'B', 'VND', 1)")
    db.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, quan_ly) "
               "VALUES ('N3', '2', 'nhom', 'Nhóm Hỏng', 'ACTIVE', 300000, 1)")
    db.commit()
    _de_nghi_xong(db, "QC-20261208-901", VAI, "N3", "ngan_sach", 300000, 360000, "tu_lam", NOW - timedelta(hours=1))
    _chi(db, "A1", 600000)
    client = Meta("tok", goc=meta_gia.goc)

    def cua(tai_khoan):
        if tai_khoan == "2":
            raise RuntimeError("không đọc được khoá")
        return client

    xong = so_lieu.cau_chi(db, cua, NOW)
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"
    msg = _loi_ceo(db)[-1]
    assert "cầu chì" in msg and "Nhóm Hỏng" in msg and "chưa tắt được" in msg
    st = json.loads(db.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa=?", (f"cau_chi:VND:{HOM_NAY}",)).fetchone()[0])
    assert st["lan"] == 1 and st["loi"] == ["N3"]


# ---- rà soát cuối ---------------------------------------------------------------

def _trang_thai_cau_chi(conn, ngay=HOM_NAY):
    h = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa=?", (f"cau_chi:VND:{ngay}",)).fetchone()
    return json.loads(h[0]) if h else None


def test_collect_stores_lifetime_budget(db, meta_gia):
    """C2: thu lưu ngân sách trọn đời của chiến dịch và nhóm."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    meta_gia.doi_tuong["C1"] = {"id": "C1", "cap": "campaign", "account_id": "1", "name": "CD", "status": "ACTIVE",
                                "lifetime_budget": "9000000"}
    _adset(meta_gia, "N1", "Nhóm 1")
    so_lieu.thu(db, _nt(meta_gia)("1"), "1", NOW)
    assert db.execute("SELECT ngan_sach_tron_doi FROM qc_doi_tuong WHERE ma='C1'").fetchone()[0] == 9000000
    assert db.execute("SELECT ngan_sach_tron_doi FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] is None


# 01:00 ngày 09/12 ở Việt Nam là 10:00 ngày 08/12 ở tài khoản UTC-8.
DEM = NOW + timedelta(hours=10)


def test_collect_uses_account_timezone(db, meta_gia):
    """I1: "hôm nay", "hôm qua" theo múi giờ của tài khoản; chưa biết thì mặc định +7."""
    meta_gia.them_tai_khoan("1", "Shop", "VND", lech_gio=-8)
    db.execute("UPDATE qc_tai_khoan SET lech_gio_utc = -8")
    db.commit()

    def khoang():
        f = [f for _, p, f in meta_gia.lan_goi if p.endswith("/insights")][-1]
        return json.loads(f["time_range"])

    so_lieu.thu(db, _nt(meta_gia)("1"), "1", DEM)
    assert khoang() == {"since": "2026-12-07", "until": "2026-12-08"}
    db.execute("UPDATE qc_tai_khoan SET lech_gio_utc = NULL")
    db.commit()
    so_lieu.thu(db, _nt(meta_gia)("1"), "1", DEM)
    assert khoang() == {"since": "2026-12-08", "until": "2026-12-09"}


def test_fuse_uses_account_day(db, meta_gia):
    """I1: cầu chì cộng chi theo ngày của tài khoản, không theo ngày Việt Nam."""
    meta_gia.them_tai_khoan("1", "Shop", "VND", lech_gio=-8)
    db.execute("UPDATE qc_tai_khoan SET lech_gio_utc = -8")
    db.commit()
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 300000)
    _chi(db, "A2", 250000)  # 08/12 của tài khoản: 550.000 >= trần
    xong = so_lieu.cau_chi(db, _nt(meta_gia), DEM)
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"
    assert _trang_thai_cau_chi(db, HOM_NAY)["lan"] == 1
    assert "550.000đ" in _loi_ceo(db)[0]


def test_daily_report_today_per_account_timezone(db):
    """I1: báo cáo "hôm nay" lấy ngày của từng tài khoản."""
    db.execute("UPDATE qc_tai_khoan SET lech_gio_utc = -8")
    db.commit()
    _dt(db, "N1", "nhom", None, 1, ten="Nhóm 1", ngan_sach=300000)
    _dt(db, "A1", "quang_cao", "N1", 0)
    _chi(db, "A1", 200000, HOM_NAY)
    _chi(db, "A1", 150000, HOM_QUA)
    vnd = so_lieu.bao_cao_ngay(db, now=DEM)["theo_tien_te"][0]
    assert (vnd["chi"], vnd["chi_hom_truoc"], vnd["chi_ca_tai_khoan"]) == (200000, 150000, 200000)


@pytest.mark.parametrize("hong", ["{hỏng", '"chuoi"', "", '{"lan": "x"}', "[1]"])
def test_fuse_corrupt_state_still_trips_stage_one(db, meta_gia, hong):
    """I2: trạng thái cầu chì hỏng hoặc rỗng không được làm cầu chì mù."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?)", (f"cau_chi:VND:{HOM_NAY}", hong))
    db.commit()
    _chi(db, "A1", 600000)
    xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"
    assert _trang_thai_cau_chi(db)["lan"] == 1
    assert len(_loi_ceo(db)) == 1


def test_fuse_state_written_before_messages_and_message_failure_is_contained(db, meta_gia, monkeypatch, caplog):
    """I2: ghi trạng thái trước khi nhắn; tin nhắn hỏng (quá dài...) không chặn cầu chì."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _dt(db, "UA", "quang_cao", None, 0)
    _chi(db, "A1", 550000)  # chạm trần, chưa tới 1,2 lần
    _chi(db, "UA", 1000)  # có chi ngoài quản lý: thêm tin cảnh báo cả tài khoản
    da_ghi = []

    def hong(conn, text, **kw):
        da_ghi.append({k for (k,) in conn.execute("SELECT khoa FROM qc_trang_thai")})
        raise ValueError("Lệnh quá dài bi-mat-123")

    monkeypatch.setattr(so_lieu, "enqueue_web_instruction", hong)
    with caplog.at_level("WARNING"):
        xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"
    assert len(da_ghi) == 2
    assert f"cau_chi:VND:{HOM_NAY}" in da_ghi[0]
    assert f"canh_bao_tran:VND:{HOM_NAY}" in da_ghi[1]
    assert _trang_thai_cau_chi(db)["lan"] == 1
    assert "ValueError" in caplog.text and "bi-mat-123" not in caplog.text
    # lần sau không lặp lại bậc 1 hay cảnh báo
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=5)) == [] and len(da_ghi) == 2


def test_fuse_message_names_capped_at_20(db, meta_gia):
    """I2: tin cho CEO nêu tối đa 20 tên, còn lại ghi "… và N mục khác"."""
    for i in range(25):
        _dt(db, f"N{i:02d}", "nhom", None, 1, ten=f"Nhóm số {i:02d}", ngan_sach=10000)
    _dt(db, "A0", "quang_cao", "N00", 0)
    _chi(db, "A0", 700000)  # >= 1,2 × trần
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?)",
               (f"cau_chi:VND:{HOM_NAY}", json.dumps({"lan": 1, "luc": NOW.isoformat(), "loi": []})))
    db.commit()

    def hong(_tk):
        raise RuntimeError("không đọc được khoá")

    assert so_lieu.cau_chi(db, hong, NOW) == []
    msg = _loi_ceo(db)[-1]
    assert "bậc hai" in msg and "… và 5 mục khác" in msg
    assert sum(1 for i in range(25) if f"Nhóm số {i:02d}" in msg) == 20


def test_fuse_retry_backs_off_60s_after_transient_error(db, meta_gia):
    """I3 (đi kèm): cầu chì chạy mọi vòng 5 giây nhưng sau lỗi tạm thời thì lùi 60 giây, không dồn lệnh lên nền tảng."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 550000)
    meta_gia.loi_tiep = "17"  # giới hạn tạm thời ngay lần gọi đầu
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW) == []
    goi, dong = len(meta_gia.lan_goi), db.execute("SELECT COUNT(*) FROM qc_so_thao_tac").fetchone()[0]
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=5)) == []
    assert len(meta_gia.lan_goi) == goi
    assert db.execute("SELECT COUNT(*) FROM qc_so_thao_tac").fetchone()[0] == dong
    xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=61))
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"


def test_fuse_repause_is_reported_with_names(db, meta_gia):
    """I3: lần chạy nào tắt được thêm mục thì báo chủ, có tên (không tắt lại trong im lặng)."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 550000)  # chạm trần, chưa tới 1,2 lần
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)
    loi = _loi_ceo(db)
    assert _status(meta_gia, "N1") == "PAUSED" and len(loi) == 1 and "Nhóm 1" in loi[0]
    # Có người bật lại N1 trên Ads Manager; lần thu sau thấy ACTIVE.
    meta_gia.doi_tuong["N1"]["status"] = "ACTIVE"
    db.execute("UPDATE qc_doi_tuong SET trang_thai = 'ACTIVE' WHERE ma = 'N1'")
    db.commit()
    xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(minutes=5))
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"
    loi = _loi_ceo(db)
    assert len(loi) == 2 and "Nhóm 1" in loi[-1] and "cầu chì" in loi[-1]


# ---- Task 12a: cầu chì không tạo đề nghị hàng loạt ------------------------------

def _lan_doc(m, ma):
    """Số lần đọc một đối tượng (mỗi lần `mot_doi_tuong` mở đầu bằng một GET hỏi loại, metadata=1)."""
    return sum(1 for method, p, f in m.lan_goi if method == "GET" and p.endswith(f"/{ma}") and f.get("metadata") == "1")


def test_fuse_object_already_paused_on_platform_makes_one_proposal(db, meta_gia):
    """12a-1: sổ còn ghi ACTIVE nhưng trên Meta đã PAUSED. 13 vòng cách 5 giây: chỉ 1 đề nghị, 1 lần đọc Meta,
    sổ đối tượng thành PAUSED, giới hạn 6 lần ghi / 10 phút không bị khoá."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    meta_gia.doi_tuong["N1"]["status"] = "PAUSED"  # người khác đã tắt trên Ads Manager, sổ chưa thu lại
    _chi(db, "A1", 550000)
    for i in range(13):
        so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=5 * i))
    assert len(_de_nghi_tat(db, "N1")) == 1
    assert _lan_doc(meta_gia, "N1") == 1 and [c for c in meta_gia.lan_goi if c[0] == "POST"] == []
    assert db.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == "PAUSED"
    loi = _loi_ceo(db)
    assert len(loi) == 1 and "chưa tắt được" not in loi[0]  # thứ đã tắt sẵn không bị báo là tắt hỏng
    kl = luat.quyet(db, luat.DeNghi("QC-thu", VAI, "1", "N2", "ngan_sach", 300000, 250000, "VND", "x", "y"), 5,
                    NOW + timedelta(seconds=60))
    assert kl.ket_qua == "tu_lam", kl.ly_do


def test_fuse_cancelled_object_turned_back_on_waits_60s_without_false_alarm(db, meta_gia):
    """12a-1b: lần trước bị huỷ vì đối tượng đã tắt; nó được bật lại trong 60 giây thì cầu chì chờ hết 60 giây
    (không báo "chưa tắt được" trong lúc chờ), rồi tắt và báo tên."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    meta_gia.doi_tuong["N1"]["status"] = "PAUSED"
    _chi(db, "A1", 550000)
    so_lieu.cau_chi(db, _nt(meta_gia), NOW)  # huỷ, sổ thành PAUSED
    meta_gia.doi_tuong["N1"]["status"] = "ACTIVE"  # có người bật lại, lần thu sau thấy ACTIVE
    db.execute("UPDATE qc_doi_tuong SET trang_thai = 'ACTIVE' WHERE ma = 'N1'")
    db.commit()
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=10)) == []
    assert _lan_doc(meta_gia, "N1") == 1 and len(_loi_ceo(db)) == 1
    xong = so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=61))
    assert len(xong) == 1 and _status(meta_gia, "N1") == "PAUSED"
    loi = _loi_ceo(db)
    assert len(loi) == 2 and "Nhóm 1" in loi[-1] and all("chưa tắt được" not in t for t in loi)


def test_fuse_backs_off_per_object_whatever_the_last_proposal_ended(db, meta_gia):
    """12a-1b: lần tắt gần nhất của cầu chì cho một đối tượng chưa quá 60 giây thì bỏ qua đối tượng đó,
    kể cả khi đề nghị trước đã kết thúc (ở đây: Meta từ chối đọc nên đề nghị thành `loi`)."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 550000)
    meta_gia.khi_goi = lambda m, p, f: setattr(meta_gia, "loi_tiep", "200") if m == "GET" else None
    for i in range(12):  # 0 → 55 giây
        so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=5 * i))
    assert [t for _, t in _de_nghi_tat(db, "N1")] == ["loi"]
    assert _lan_doc(meta_gia, "N1") == 1
    so_lieu.cau_chi(db, _nt(meta_gia), NOW + timedelta(seconds=61))  # hết 60 giây: thử lại
    assert len(_de_nghi_tat(db, "N1")) == 2 and _lan_doc(meta_gia, "N1") == 2


def test_fuse_retries_when_last_error_time_unreadable(db, meta_gia):
    """12a-3: không đọc được giờ của dòng lỗi gần nhất thì cầu chì vẫn thử lại, không coi là lỗi mãi."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    _hai_nhom(db, meta_gia)
    _chi(db, "A1", 550000)
    ma = de_nghi.tao(db, vai="he-thong", tai_khoan="1", doi_tuong="N1", loai="tat", gia_tri_moi=0,
                     ly_do=so_lieu.LY_DO_CAU_CHI, dan_chung="x", now=NOW - timedelta(minutes=10),
                     trang_thai="tu_lam")["ma"]
    db.execute("INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
               "nguon, luc) VALUES (?, '1', 'N1', 'tat', 1, 0, 'loi', 'cau_chi', 'giờ hỏng')", (ma,))
    db.commit()
    assert so_lieu.cau_chi(db, _nt(meta_gia), NOW) == [ma]
    assert _status(meta_gia, "N1") == "PAUSED"


@pytest.mark.parametrize("lan_truoc", [1, 2])
def test_fuse_message_caps_names_per_message_not_per_list(db, meta_gia, lan_truoc):
    """12a-5: một tin cho CEO nêu tổng cộng tối đa 20 tên (mọi danh sách cộng lại), còn lại "… và N mục khác"."""
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    db.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
               "VALUES ('2', 1, 'meta', 'B', 'VND', 1)")
    for i in range(15):  # tài khoản 1: tắt được
        _dt(db, f"N{i:02d}", "nhom", None, 1, ten=f"Nhóm số {i:02d}", ngan_sach=10000)
        _adset(meta_gia, f"N{i:02d}", f"Nhóm số {i:02d}")
    for i in range(15, 30):  # tài khoản 2: không lấy được kết nối
        db.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, quan_ly) "
                   "VALUES (?, '2', 'nhom', ?, 'ACTIVE', 10000, 1)", (f"M{i:02d}", f"Nhóm số {i:02d}"))
    _dt(db, "A0", "quang_cao", "N00", 0)
    _chi(db, "A0", 700000)  # >= 1,2 × trần
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?)",
               (f"cau_chi:VND:{HOM_NAY}", json.dumps({"lan": lan_truoc, "luc": NOW.isoformat(), "loi": []})))
    db.commit()
    client = Meta("tok", goc=meta_gia.goc)

    def cua(tai_khoan):
        if tai_khoan == "2":
            raise RuntimeError("không đọc được khoá")
        return client

    assert len(so_lieu.cau_chi(db, cua, NOW)) == 15
    msg = _loi_ceo(db)[-1]
    assert "15 mục" in msg and "chưa tắt được" in msg and "… và 10 mục khác" in msg
    assert sum(1 for i in range(30) if f"Nhóm số {i:02d}" in msg) == 20
