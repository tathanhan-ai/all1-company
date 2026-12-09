"""Task 3: lớp nền tảng Meta, chạy với Meta giả lập cục bộ (không gọi mạng thật)."""

from __future__ import annotations

from datetime import date

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.quang_cao.nen_tang.chung import LoiNenTang
from ai_office.quang_cao.nen_tang.meta import KET_QUA_META, META_OFFSET, PHIEN_BAN_META, Meta


def _seed(m):
    m.them_tai_khoan("1", "Shop A", "VND")
    m.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm 1", "status": "ACTIVE",
                         "daily_budget": "300000", "bid_amount": "5000", "campaign_id": "C1"}


def test_vnd_budget_is_not_multiplied(meta_gia):
    _seed(meta_gia)
    Meta("tok", goc=meta_gia.goc).dat_ngan_sach("N1", 300000, "VND")
    assert meta_gia.lan_goi[-1][2]["daily_budget"] == "300000"
    assert meta_gia.doi_tuong["N1"]["daily_budget"] == "300000"


def test_usd_budget_uses_cents(meta_gia):
    _seed(meta_gia)
    Meta("tok", goc=meta_gia.goc).dat_ngan_sach("N1", 1250, "USD")
    assert meta_gia.lan_goi[-1][2]["daily_budget"] == "1250"


def test_status_and_bid_writes(meta_gia):
    _seed(meta_gia)
    m = Meta("tok", goc=meta_gia.goc)
    m.dat_trang_thai("N1", False)
    assert meta_gia.doi_tuong["N1"]["status"] == "PAUSED"
    m.dat_trang_thai("N1", True)
    assert meta_gia.doi_tuong["N1"]["status"] == "ACTIVE"
    m.dat_gia_thau("N1", 7000, "VND")
    assert meta_gia.lan_goi[-1][2]["bid_amount"] == "7000"


def test_constants():
    assert META_OFFSET["VND"] == 1 and META_OFFSET["USD"] == 100
    assert "purchase" in KET_QUA_META["don_hang"]
    assert PHIEN_BAN_META.startswith("v")


def test_reads_objects_with_paging_and_results(meta_gia):
    _seed(meta_gia)
    meta_gia.kich_thuoc_trang = 2
    for i in (1, 2, 3):
        meta_gia.doi_tuong[f"C{i}"] = {"id": f"C{i}", "cap": "campaign", "account_id": "1", "name": f"CD {i}",
                                       "status": "ACTIVE", "daily_budget": "100000"}
    meta_gia.doi_tuong["A1"] = {"id": "A1", "cap": "ad", "account_id": "1", "name": "QC 1", "status": "PAUSED",
                                "adset_id": "N1", "campaign_id": "C1"}
    meta_gia.insights["1"] = [
        {"ad_id": "A1", "date_start": "2026-12-01", "spend": "120000", "impressions": "1000", "clicks": "40",
         "actions": [{"action_type": "onsite_conversion.messaging_conversation_started_7d", "value": "3"},
                     {"action_type": "link_click", "value": "40"},
                     {"action_type": "purchase", "value": "1"}]},
        {"ad_id": "A1", "date_start": "2026-12-02", "spend": "0", "impressions": "5", "clicks": "0"},
    ]
    m = Meta("tok", goc=meta_gia.goc)
    tk = m.tai_khoan()
    assert [(t.ma, t.tien_te) for t in tk] == [("1", "VND")]
    ds = m.doi_tuong("1")
    camp = [d for d in ds if d.cap == "chien_dich"]
    assert len(camp) == 3  # 2 trang
    assert sum(1 for p in meta_gia.lan_goi if p[1].endswith("/campaigns")) == 2
    nhom = next(d for d in ds if d.ma == "N1")
    assert (nhom.cap, nhom.cha, nhom.ngan_sach_ngay, nhom.gia_thau) == ("nhom", "C1", 300000, 5000)
    assert next(d for d in ds if d.ma == "A1").cha == "N1"
    assert camp[0].gia_thau is None
    one = m.mot_doi_tuong("A1")
    assert one.cap == "quang_cao" and one.trang_thai == "PAUSED"
    sl = m.so_lieu("1", date(2026, 12, 1), date(2026, 12, 2), "tin_nhan")
    assert [(s.ngay, s.doi_tuong, s.chi, s.hien_thi, s.bam, s.ket_qua) for s in sl] == [
        (date(2026, 12, 1), "A1", 120000, 1000, 40, 3), (date(2026, 12, 2), "A1", 0, 5, 0, 0)]
    assert m.so_lieu("1", date(2026, 12, 1), date(2026, 12, 1), "don_hang")[0].ket_qua == 1


def test_usd_spend_in_minor_units(meta_gia):
    meta_gia.them_tai_khoan("2", "US", "USD")
    meta_gia.insights["2"] = [{"ad_id": "A9", "date_start": "2026-12-01", "spend": "12.50",
                               "impressions": "1", "clicks": "1"}]
    sl = Meta("tok", goc=meta_gia.goc).so_lieu("2", date(2026, 12, 1), date(2026, 12, 1), "tin_nhan")
    assert sl[0].chi == 1250


def test_token_never_in_url_or_error(meta_gia):
    meta_gia.loi_tiep = "190"
    with pytest.raises(LoiNenTang) as e:
        Meta("EAAG-bi-mat", goc=meta_gia.goc).tai_khoan()
    assert e.value.loai == "xac_thuc" and "EAAG-bi-mat" not in str(e.value)
    assert all("EAAG-bi-mat" not in p for _, p, _ in meta_gia.lan_goi)
    assert all("EAAG-bi-mat" not in p for p in meta_gia.lan_goi_tho)
    assert all("EAAG-bi-mat" not in v for _, _, f in meta_gia.lan_goi for v in f.values())
    assert meta_gia.tieu_de_xac_thuc[-1] == "Bearer EAAG-bi-mat"


def test_token_in_meta_message_is_scrubbed(meta_gia):
    meta_gia.thong_bao_loi = "Invalid token EAAG-bi-mat"
    meta_gia.loi_tiep = "999"
    with pytest.raises(LoiNenTang) as e:
        Meta("EAAG-bi-mat", goc=meta_gia.goc).tai_khoan()
    assert e.value.loai == "tu_choi" and "EAAG-bi-mat" not in str(e.value)


@pytest.mark.parametrize("ma,loai", [("102", "xac_thuc"), ("4", "gioi_han"), ("17", "gioi_han"),
                                      ("613", "gioi_han"), ("80004", "gioi_han"), ("100", "khong_tim_thay"),
                                      ("200", "tu_choi")])
def test_error_mapping(meta_gia, ma, loai):
    meta_gia.loi_tiep = ma
    with pytest.raises(LoiNenTang) as e:
        Meta("tok", goc=meta_gia.goc).tai_khoan()
    assert e.value.loai == loai


def test_missing_object_is_khong_tim_thay(meta_gia):
    with pytest.raises(LoiNenTang) as e:
        Meta("tok", goc=meta_gia.goc).dat_trang_thai("NOPE", False)
    assert e.value.loai == "khong_tim_thay"


def test_connection_drop_after_apply_is_mang(meta_gia):
    _seed(meta_gia)
    meta_gia.ngat_tiep = True
    with pytest.raises(LoiNenTang) as e:
        Meta("tok", goc=meta_gia.goc).dat_trang_thai("N1", False)
    assert e.value.loai == "mang"
    assert meta_gia.doi_tuong["N1"]["status"] == "PAUSED"  # nền tảng đã nhận lệnh
    assert meta_gia.ngat_tiep is False


def test_unreachable_is_mang():
    with pytest.raises(LoiNenTang) as e:
        Meta("tok", goc="http://127.0.0.1:1").tai_khoan()
    assert e.value.loai == "mang"


def test_khi_goi_runs_before_apply(meta_gia):
    _seed(meta_gia)
    thay = []
    meta_gia.khi_goi = lambda method, path, form: thay.append((method, meta_gia.doi_tuong["N1"]["status"]))
    Meta("tok", goc=meta_gia.goc).dat_trang_thai("N1", False)
    assert thay == [("POST", "ACTIVE")]


def test_version_from_env(meta_gia, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_META_GRAPH_VERSION", "v99.0")
    Meta("tok", goc=meta_gia.goc).tai_khoan()
    assert meta_gia.lan_goi[-1][1].startswith("/v99.0/")


def _camp(m, n):
    for i in range(n):
        m.doi_tuong[f"C{i}"] = {"id": f"C{i}", "cap": "campaign", "account_id": "1", "name": "x", "status": "ACTIVE"}


def test_fields_are_valid_per_object_type(meta_gia):
    _seed(meta_gia)
    meta_gia.doi_tuong["C1"] = {"id": "C1", "cap": "campaign", "account_id": "1", "name": "CD", "status": "ACTIVE",
                                "daily_budget": "1"}
    meta_gia.doi_tuong["A1"] = {"id": "A1", "cap": "ad", "account_id": "1", "name": "QC", "status": "ACTIVE",
                                "adset_id": "N1", "campaign_id": "C1"}
    m = Meta("tok", goc=meta_gia.goc)
    m.doi_tuong("1")  # trường không hợp lệ cho loại nào thì Meta giả báo lỗi 100
    for ma, cap in (("C1", "chien_dich"), ("N1", "nhom"), ("A1", "quang_cao")):
        assert m.mot_doi_tuong(ma).cap == cap
    camp = [f for _, p, f in meta_gia.lan_goi if p.endswith("/campaigns")]
    assert "bid_amount" not in camp[0]["fields"] and "adset_id" not in camp[0]["fields"]
    ads = [f for _, p, f in meta_gia.lan_goi if p.endswith("/ads")]
    assert "daily_budget" not in ads[0]["fields"]
    assert any(f.get("metadata") == "1" for _, _, f in meta_gia.lan_goi)


def test_overlapping_action_types_not_double_counted(meta_gia):
    meta_gia.them_tai_khoan("1", "S", "VND")
    meta_gia.insights["1"] = [{"ad_id": "A1", "date_start": "2026-12-01", "spend": "1", "impressions": "1",
                               "clicks": "1", "actions": [{"action_type": "purchase", "value": "1"},
                                                          {"action_type": "offsite_conversion.fb_pixel_purchase",
                                                           "value": "1"}]}]
    sl = Meta("tok", goc=meta_gia.goc).so_lieu("1", date(2026, 12, 1), date(2026, 12, 1), "don_hang")
    assert sl[0].ket_qua == 1


def test_paging_next_token_stripped_and_not_in_any_request(meta_gia):
    meta_gia.them_tai_khoan("1", "S", "VND")
    meta_gia.token_vao_next = "EAAG-bi-mat"
    meta_gia.kich_thuoc_trang = 1
    _camp(meta_gia, 3)
    assert len(Meta("EAAG-bi-mat", goc=meta_gia.goc).doi_tuong("1")) == 3
    assert len(meta_gia.lan_goi_tho) >= 5
    assert all("EAAG-bi-mat" not in p and "access_token" not in p for p in meta_gia.lan_goi_tho)
    assert all("EAAG-bi-mat" not in v for _, _, f in meta_gia.lan_goi for v in f.values())


def test_paging_stops_after_50_pages(meta_gia):
    meta_gia.them_tai_khoan("1", "S", "VND")
    meta_gia.kich_thuoc_trang = 1
    _camp(meta_gia, 60)
    with pytest.raises(LoiNenTang):
        Meta("tok", goc=meta_gia.goc).doi_tuong("1")
    assert sum(1 for _, p, _ in meta_gia.lan_goi if p.endswith("/campaigns")) == 50


def test_http_500_without_json_is_mang(meta_gia):
    meta_gia.http_tho = 500
    with pytest.raises(LoiNenTang) as e:
        Meta("tok", goc=meta_gia.goc).tai_khoan()
    assert e.value.loai == "mang"


def test_reads_lifetime_budget_and_account_timezone(meta_gia):
    """C2 + I1: đọc ngân sách trọn đời (chiến dịch, nhóm) và giờ lệch UTC của tài khoản."""
    meta_gia.them_tai_khoan("1", "Shop A", "VND", lech_gio=-8)
    meta_gia.them_tai_khoan("2", "Shop B", "USD", lech_gio=5.5)
    meta_gia.them_tai_khoan("3", "Shop C", "VND")
    meta_gia.doi_tuong["C1"] = {"id": "C1", "cap": "campaign", "account_id": "1", "name": "CD", "status": "ACTIVE",
                                "lifetime_budget": "9000000"}
    meta_gia.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm", "status": "ACTIVE",
                                "lifetime_budget": "2000000", "campaign_id": "C1"}
    meta_gia.doi_tuong["N2"] = {"id": "N2", "cap": "adset", "account_id": "1", "name": "Nhóm 2", "status": "ACTIVE",
                                "daily_budget": "300000", "campaign_id": "C1"}
    m = Meta("tok", goc=meta_gia.goc)
    assert {t.ma: t.lech_gio_utc for t in m.tai_khoan()} == {"1": -8.0, "2": 5.5, "3": None}
    ds = {d.ma: d for d in m.doi_tuong("1")}
    assert (ds["C1"].ngan_sach_tron_doi, ds["C1"].ngan_sach_ngay) == (9000000, None)
    assert ds["N1"].ngan_sach_tron_doi == 2000000 and ds["N2"].ngan_sach_tron_doi is None
    assert m.mot_doi_tuong("N1").ngan_sach_tron_doi == 2000000
    camp = [f for _, p, f in meta_gia.lan_goi if p.endswith("/campaigns")]
    assert "lifetime_budget" in camp[0]["fields"]


@pytest.mark.parametrize("ma", ["1", "2"])
def test_meta_codes_1_and_2_are_mang(meta_gia, ma):
    meta_gia.loi_tiep = ma
    with pytest.raises(LoiNenTang) as e:
        Meta("tok", goc=meta_gia.goc).tai_khoan()
    assert e.value.loai == "mang"
