"""Tạo chiến dịch / nhóm / quảng cáo Meta, đổi nhắm mục tiêu và nội dung (meta_tao). Không gọi mạng thật."""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone

import pytest

from ai_office.quang_cao.nen_tang.chung import LoiNenTang
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.quang_cao.nen_tang.meta_tao import (
    doi_nham,
    doi_noi_dung,
    kiem_chien_dich,
    kiem_nham,
    kiem_nhom,
    kiem_quang_cao,
    tao_chien_dich,
    tao_nhom,
    tao_quang_cao,
)

HASH = "a" * 32
TUONG_LAI = (datetime.now(timezone.utc) + timedelta(days=30)).isoformat(timespec="seconds")


class Gia:
    """Thay `_goi`: ghi mọi lần gọi, trả lời theo (method, đường) đã cài sẵn."""

    def __init__(self, m: Meta) -> None:
        self.goi: list[tuple[str, str, dict]] = []
        self.tra: dict[tuple[str, str], object] = {("GET", "act_1"): {"currency": "VND"}}
        self._dem = 0
        m._goi = self  # type: ignore[method-assign]

    def __call__(self, method, duong, tham_so=None, *, url=None):
        self.goi.append((method, duong, dict(tham_so or {})))
        kq = self.tra.get((method, duong))
        if kq is None and method == "POST" and duong.startswith("act_"):
            self._dem += 1
            return {"id": f"{duong.split('/')[-1]}_{self._dem}"}
        if callable(kq):
            return kq(tham_so)
        if isinstance(kq, Exception):
            raise kq
        return kq if kq is not None else {"success": True}

    def post(self, duong: str | None = None) -> list[dict]:
        return [t for meth, d, t in self.goi if meth == "POST" and (duong is None or d == duong)]

    def so_post(self) -> int:
        return len(self.post())


@pytest.fixture
def m():
    return Meta("tok", goc="http://127.0.0.1:9")


@pytest.fixture
def g(m):
    return Gia(m)


def _gui(d: dict, k: str) -> object:
    return json.loads(d[k])


# ---- nhắm mục tiêu -----------------------------------------------------------------------------------

def test_nham_tao_moi_luon_ghi_ro_advantage_va_tuoi_18():
    t = kiem_nham({"countries": ["vn"]})
    assert t == {"geo_locations": {"countries": ["VN"]}, "targeting_automation": {"advantage_audience": 0},
                 "age_min": 18}
    t = kiem_nham({"countries": ["VN"], "advantage_audience": True, "genders": ["female"],
                   "interests": [{"id": "6003", "name": "Làm đẹp"}], "custom_audiences": ["11"],
                   "excluded_custom_audiences": [{"id": "12"}], "locales": [6],
                   "cities": [{"key": "1234", "radius": 20}]})
    assert t["targeting_automation"] == {"advantage_audience": 1}
    assert t["genders"] == [2]
    assert t["flexible_spec"] == [{"interests": [{"id": "6003", "name": "Làm đẹp"}]}]
    assert t["custom_audiences"] == [{"id": "11"}] and t["excluded_custom_audiences"] == [{"id": "12"}]
    assert t["geo_locations"]["cities"] == [{"key": "1234", "radius": 20, "distance_unit": "kilometer"}]
    # cả hai giới tính = không gửi genders
    assert "genders" not in kiem_nham({"countries": ["VN"], "genders": ["male", "female"]})
    # dạng của Meta cũng nhận
    t = kiem_nham({"geo_locations": {"custom_locations": [{"latitude": 10.7, "longitude": 106.6, "radius": 5}]},
                   "targeting_automation": {"advantage_audience": 0}, "genders": [1]})
    assert t["geo_locations"]["custom_locations"][0]["distance_unit"] == "kilometer" and t["genders"] == [1]


@pytest.mark.parametrize("nham, loi", [
    ({"age_min": 20}, "vị trí"),
    ({"countries": ["VNM"]}, "2 chữ cái"),
    ({"countries": ["VN"], "age_min": 12}, "13 đến 65"),
    ({"countries": ["VN"], "age_min": 40, "age_max": 30}, "age_min"),
    ({"countries": ["VN"], "cities": [{"key": "1", "radius": 5}]}, "10 đến 80"),
    ({"countries": ["VN"], "cities": [{"key": "1", "radius": 20, "distance_unit": "foot"}]}, "distance_unit"),
    ({"countries": ["VN"], "custom_audiences": [str(i) for i in range(101)]}, "tối đa 100"),
    ({"countries": ["VN"], "khac": 1}, "không hỗ trợ"),
    ({"countries": ["VN"], "publisher_platforms": ["facebook"], "facebook_positions": ["story"],
      "device_platforms": ["mobile"]}, "không chọn riêng"),
    ({"countries": ["VN"], "publisher_platforms": ["facebook"], "facebook_positions": ["feed", "story"],
      "device_platforms": ["desktop"]}, "mobile"),
    ({"countries": ["VN"], "publisher_platforms": ["facebook"], "facebook_positions": ["marketplace", "search"]},
     "marketplace, search phải chọn kèm feed"),
    ({"countries": ["VN"], "publisher_platforms": ["instagram"], "instagram_positions": ["ig_search"]}, "stream"),
    ({"countries": ["VN"], "publisher_platforms": ["instagram"], "facebook_positions": ["feed"]},
     'publisher_platforms có "facebook"'),
    ({"countries": ["VN"], "publisher_platforms": ["audience_network"]}, "Audience Network"),
    ({"countries": ["VN"], "publisher_platforms": ["instagram"], "instagram_positions": ["explore"]}, "đã bỏ"),
    ({"countries": ["VN"], "publisher_platforms": ["facebook"], "facebook_positions": ["video_feeds"]}, "đã bỏ"),
])
def test_nham_tu_choi(nham, loi):
    with pytest.raises(ValueError, match=loi):
        kiem_nham(nham)


def test_nham_story_hop_le():
    kiem_nham({"countries": ["VN"], "publisher_platforms": ["facebook"], "facebook_positions": ["feed", "story"],
               "device_platforms": ["mobile"]})
    kiem_nham({"countries": ["VN"], "publisher_platforms": ["facebook", "instagram"], "facebook_positions": ["story"],
               "instagram_positions": ["story"], "device_platforms": ["mobile"]})


HIEN_TAI = {"id": "2001", "targeting": {
    "geo_locations": {"countries": ["VN"]}, "age_min": 18, "age_max": 65,
    "targeting_automation": {"advantage_audience": 1}, "publisher_platforms": ["facebook", "instagram"]}}


def test_doi_nham_gop_giu_phan_con_lai(m, g):
    g.tra[("GET", "2001")] = HIEN_TAI
    doi_nham(m, "2001", {"age_min": 25, "age_max": 40})
    t = _gui(g.post("2001")[0], "targeting")
    assert t["age_min"] == 25 and t["age_max"] == 40 and t["geo_locations"] == {"countries": ["VN"]}
    assert t["publisher_platforms"] == ["facebook", "instagram"]
    assert t["targeting_automation"] == {"advantage_audience": 1}


def test_doi_nham_thay_toan_bo(m, g):
    with pytest.raises(ValueError, match="vị trí"):
        doi_nham(m, "2001", {"age_min": 30}, gop=False)
    doi_nham(m, "2001", {"countries": ["VN"]}, gop=False)
    assert _gui(g.post("2001")[0], "targeting") == {
        "geo_locations": {"countries": ["VN"]}, "targeting_automation": {"advantage_audience": 0}, "age_min": 18}
    assert not any(meth == "GET" for meth, _, _ in g.goi)


def test_doi_nham_vi_tri_hien_tai_cung_bi_kiem(m, g):
    def voi(t):
        return {"id": "2001", "targeting": {**HIEN_TAI["targeting"], **t}}

    g.tra[("GET", "2001")] = voi({"facebook_positions": ["feed", "story"], "device_platforms": ["mobile"]})
    with pytest.raises(ValueError, match="story"):
        doi_nham(m, "2001", {"facebook_positions": ["story"]})
    g.tra[("GET", "2001")] = voi({"facebook_positions": ["story"]})
    with pytest.raises(ValueError, match="story"):
        doi_nham(m, "2001", {"age_min": 30})
    assert g.so_post() == 0
    # vị trí Meta đã bỏ còn sót: tự gỡ, giữ phần còn lại
    g.tra[("GET", "2001")] = voi({"facebook_positions": ["feed", "video_feeds"],
                                  "instagram_positions": ["stream", "explore", "explore_home"],
                                  "messenger_positions": ["story"],
                                  "publisher_platforms": ["facebook", "instagram", "messenger"]})
    doi_nham(m, "2001", {"age_min": 30})
    t = _gui(g.post("2001")[-1], "targeting")
    assert t["facebook_positions"] == ["feed"] and t["instagram_positions"] == ["stream"]
    assert "messenger_positions" not in t
    # chỉ còn vị trí đã bỏ: từ chối
    g.tra[("GET", "2001")] = voi({"facebook_positions": ["video_feeds"], "publisher_platforms": ["facebook"]})
    with pytest.raises(ValueError, match="facebook_positions mới"):
        doi_nham(m, "2001", {"age_min": 30})
    # bỏ nền tảng thì bỏ luôn vị trí của nó
    g.tra[("GET", "2001")] = voi({"facebook_positions": ["feed"], "instagram_positions": ["stream"]})
    doi_nham(m, "2001", {"publisher_platforms": ["instagram"]})
    t = _gui(g.post("2001")[-1], "targeting")
    assert t["publisher_platforms"] == ["instagram"] and "facebook_positions" not in t
    assert t["instagram_positions"] == ["stream"]
    # rỗng = Meta tự chọn vị trí: gỡ mọi vị trí thủ công
    doi_nham(m, "2001", {"publisher_platforms": []})
    t = _gui(g.post("2001")[-1], "targeting")
    assert "publisher_platforms" not in t and "instagram_positions" not in t


# ---- chiến dịch ------------------------------------------------------------------------------------

def test_chien_dich_abo_tam_dung_va_chia_se_ngan_sach(m, g):
    ma = tao_chien_dich(m, "1", {"name": "CD", "objective": "OUTCOME_SALES"}, "VND")
    assert ma.startswith("campaigns_")
    gui = g.post("act_1/campaigns")[0]
    assert gui["status"] == "PAUSED" and gui["buying_type"] == "AUCTION"
    assert _gui(gui, "special_ad_categories") == ["NONE"]
    assert gui["is_adset_budget_sharing_enabled"] == "false"
    assert "bid_strategy" not in gui and "daily_budget" not in gui


def test_chien_dich_cbo_vnd_va_usd(m, g):
    tao_chien_dich(m, "1", {"name": "CD", "objective": "OUTCOME_TRAFFIC", "daily_budget": 200000,
                            "spend_cap": 5000000}, "VND")
    gui = g.post("act_1/campaigns")[0]
    assert gui["daily_budget"] == "200000" and gui["spend_cap"] == "5000000"
    assert gui["bid_strategy"] == "LOWEST_COST_WITHOUT_CAP" and "is_adset_budget_sharing_enabled" not in gui
    g.tra[("GET", "act_2")] = {"currency": "USD"}
    tao_chien_dich(m, "act_2", {"name": "CD", "objective": "OUTCOME_SALES", "lifetime_budget": 1250,
                                "bid_strategy": "LOWEST_COST_WITH_MIN_ROAS"}, "USD")
    gui = g.post("act_2/campaigns")[0]
    assert gui["lifetime_budget"] == "1250" and gui["bid_strategy"] == "LOWEST_COST_WITH_MIN_ROAS"


def test_chien_dich_sai_tien_te_khong_gui(m, g):
    with pytest.raises(ValueError, match="VND"):
        tao_chien_dich(m, "1", {"name": "CD", "objective": "OUTCOME_SALES", "daily_budget": 100}, "USD")
    assert g.so_post() == 0


def test_chien_dich_dac_biet_va_truc_tiep():
    d = kiem_chien_dich({"name": "CD", "objective": "OUTCOME_LEADS", "special_ad_categories": ["HOUSING"],
                         "special_ad_category_country": ["vn"], "live_video_destination": "FACEBOOK"})
    assert d["special_ad_categories"] == ["HOUSING"] and d["special_ad_category_country"] == ["VN"]
    assert d["promoted_object"] == {"live_video_destination": "FACEBOOK"}


@pytest.mark.parametrize("c, loi", [
    ({"objective": "OUTCOME_SALES"}, "name"),
    ({"name": "CD", "objective": "CONVERSIONS"}, "objective"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "special_ad_categories": ["HOUSING"]}, "special_ad_category_country"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "special_ad_categories": ["CREDIT"]}, "special_ad_categories"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "bid_strategy": "COST_CAP"}, "CBO"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "daily_budget": 1, "lifetime_budget": 2}, "một trong"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "daily_budget": 0}, "nguyên dương"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "daily_budget": 10.5}, "nguyên dương"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "daily_budget": 100, "is_adset_budget_sharing_enabled": True}, "ABO"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "status": "ACTIVE"}, "PAUSED"),
    ({"name": "CD", "objective": "OUTCOME_SALES", "live_video_destination": "FACEBOOK_LIVE"}, "live_video_destination"),
])
def test_chien_dich_tu_choi(c, loi):
    with pytest.raises(ValueError, match=loi):
        kiem_chien_dich(c)


# ---- nhóm quảng cáo --------------------------------------------------------------------------------

CD_ABO = {"id": "3001", "account_id": "1", "objective": "OUTCOME_SALES"}
CD_CBO = {"id": "3001", "account_id": "1", "objective": "OUTCOME_SALES", "daily_budget": "500000",
          "bid_strategy": "LOWEST_COST_WITHOUT_CAP"}
NHAM = {"countries": ["VN"], "age_min": 22}
_MPC = "MESSAGING_PURCHASE_CONVERSION"


def _nhom(**them):
    c = {"name": "Nhóm", "optimization_goal": "OFFSITE_CONVERSIONS", "daily_budget": 150000,
         "promoted_object": {"pixel_id": "77", "custom_event_type": "PURCHASE"}, "targeting": NHAM}
    c.update(them)
    return c


def test_nhom_abo_tam_dung_tien_va_nham(m, g):
    g.tra[("GET", "3001")] = CD_ABO
    ma = tao_nhom(m, "1", "3001", _nhom(), "OUTCOME_SALES", "VND")
    assert ma.startswith("adsets_")
    gui = g.post("act_1/adsets")[0]
    assert gui["status"] == "PAUSED" and gui["campaign_id"] == "3001" and gui["daily_budget"] == "150000"
    assert gui["bid_strategy"] == "LOWEST_COST_WITHOUT_CAP" and gui["billing_event"] == "IMPRESSIONS"
    t = _gui(gui, "targeting")
    assert t["targeting_automation"] == {"advantage_audience": 0} and t["age_min"] == 22
    assert _gui(gui, "promoted_object") == {"pixel_id": "77", "custom_event_type": "PURCHASE"}


def test_nhom_cbo_va_abo_ngan_sach(m, g):
    g.tra[("GET", "3001")] = CD_CBO
    with pytest.raises(ValueError, match="CBO"):
        tao_nhom(m, "1", "3001", _nhom(), "OUTCOME_SALES", "VND")
    c = _nhom()
    del c["daily_budget"]
    tao_nhom(m, "1", "3001", c, "OUTCOME_SALES", "VND")
    gui = g.post("act_1/adsets")[0]
    assert "bid_strategy" not in gui and "daily_budget" not in gui
    with pytest.raises(ValueError, match="CBO"):
        tao_nhom(m, "1", "3001", {**c, "bid_strategy": "COST_CAP", "bid_amount": 1000}, "OUTCOME_SALES", "VND")
    g.tra[("GET", "3001")] = CD_ABO
    with pytest.raises(ValueError, match="ABO"):
        tao_nhom(m, "1", "3001", c, "OUTCOME_SALES", "VND")
    assert len(g.post()) == 1


def test_nhom_chien_dich_khac_tai_khoan_hoac_khac_muc_tieu(m, g):
    g.tra[("GET", "3001")] = {**CD_ABO, "account_id": "999"}
    with pytest.raises(LoiNenTang) as e:
        tao_nhom(m, "1", "3001", _nhom(), "OUTCOME_SALES", "VND")
    assert e.value.loai == "khong_tim_thay"
    g.tra[("GET", "3001")] = {**CD_ABO, "objective": "OUTCOME_TRAFFIC"}
    with pytest.raises(ValueError, match="OUTCOME_TRAFFIC"):
        tao_nhom(m, "1", "3001", _nhom(), "OUTCOME_SALES", "VND")
    assert g.so_post() == 0


def test_nhom_gia_thau_va_thoi_gian():
    d = kiem_nhom(_nhom(bid_strategy="COST_CAP", bid_amount=20000), "OUTCOME_SALES", chien_dich=CD_ABO)
    assert d["bid_strategy"] == "COST_CAP" and d["bid_amount"] == 20000
    with pytest.raises(ValueError, match="cần bid_amount"):
        kiem_nhom(_nhom(bid_strategy="LOWEST_COST_WITH_BID_CAP"), "OUTCOME_SALES", chien_dich=CD_ABO)
    with pytest.raises(ValueError, match="bid_amount chỉ dùng"):
        kiem_nhom(_nhom(bid_amount=1000), "OUTCOME_SALES", chien_dich=CD_ABO)
    with pytest.raises(ValueError, match="ROAS"):
        kiem_nhom(_nhom(bid_strategy="LOWEST_COST_WITH_MIN_ROAS"), "OUTCOME_SALES", chien_dich=CD_ABO)
    c = _nhom(lifetime_budget=3000000)
    del c["daily_budget"]
    with pytest.raises(ValueError, match="end_time"):
        kiem_nhom(c, "OUTCOME_SALES", chien_dich=CD_ABO)
    assert kiem_nhom({**c, "end_time": TUONG_LAI}, "OUTCOME_SALES", chien_dich=CD_ABO)["end_time"] == TUONG_LAI
    with pytest.raises(ValueError, match="tương lai"):
        kiem_nhom(_nhom(end_time="2020-01-01T00:00:00+07:00"), "OUTCOME_SALES", chien_dich=CD_ABO)
    with pytest.raises(ValueError, match="múi giờ"):
        kiem_nhom(_nhom(start_time="2030-01-01T00:00:00"), "OUTCOME_SALES", chien_dich=CD_ABO)
    with pytest.raises(ValueError, match="sau start_time"):
        kiem_nhom(_nhom(start_time="2031-01-02T00:00:00+07:00", end_time="2031-01-01T00:00:00+07:00"),
                  "OUTCOME_SALES", chien_dich=CD_ABO)
    # chiến dịch CBO trọn đời: nhóm cũng cần end_time
    c2 = _nhom()
    del c2["daily_budget"]
    with pytest.raises(ValueError, match="end_time"):
        kiem_nhom(c2, "OUTCOME_SALES", chien_dich={"lifetime_budget": "9000000"})


def test_nhom_eu_can_dsa():
    with pytest.raises(ValueError, match="dsa_beneficiary"):
        kiem_nhom(_nhom(targeting={"countries": ["VN", "FR"]}), "OUTCOME_SALES", chien_dich=CD_ABO)
    d = kiem_nhom(_nhom(targeting={"countries": ["FR"]}, dsa_beneficiary="Shop A", dsa_payor="Shop A"),
                  "OUTCOME_SALES", chien_dich=CD_ABO)
    assert d["dsa_beneficiary"] == "Shop A" and d["dsa_payor"] == "Shop A"


def _tin(**them):
    c = {"name": "Nhắn tin", "optimization_goal": "CONVERSATIONS", "destination_type": "MESSENGER",
         "daily_budget": 100000, "promoted_object": {"page_id": "55"}, "targeting": NHAM}
    c.update(them)
    return c


@pytest.mark.parametrize("muc_tieu, c, loi", [
    ("OUTCOME_TRAFFIC", _tin(), "chỉ cho phép"),
    ("OUTCOME_AWARENESS", _tin(optimization_goal="REACH", destination_type=None, promoted_object=None), "page_id"),
    ("OUTCOME_LEADS", _tin(), "OUTCOME_LEADS không chạy được"),
    ("OUTCOME_SALES", _tin(destination_type=None), "CONVERSATIONS cần destination_type"),
    ("OUTCOME_SALES", _tin(promoted_object=None), "CONVERSATIONS cần promoted_object.page_id"),
    ("OUTCOME_SALES", _tin(promoted_object={"page_id": "55", "pixel_id": "7"}), "đi cùng nhau"),
    ("OUTCOME_ENGAGEMENT", _tin(optimization_goal=_MPC), "OUTCOME_SALES"),
    ("OUTCOME_SALES", _tin(optimization_goal=_MPC, destination_type="WHATSAPP"), "Messenger"),
    ("OUTCOME_SALES", _tin(optimization_goal=_MPC, billing_event="LINK_CLICKS"), "IMPRESSIONS"),
    ("OUTCOME_SALES", _tin(optimization_goal=_MPC, promoted_object={"page_id": "55", "pixel_id": "7",
                                                                    "custom_event_type": "LEAD"}), "PURCHASE"),
    ("OUTCOME_SALES", _tin(optimization_goal=_MPC, bid_strategy="LOWEST_COST_WITH_BID_CAP", bid_amount=5000),
     "COST_CAP"),
    ("OUTCOME_LEADS", _tin(optimization_goal="LEAD_GENERATION"), "v24"),
    ("OUTCOME_LEADS", _tin(optimization_goal="LEAD_GENERATION", destination_type=None, promoted_object=None),
     "page_id"),
    ("OUTCOME_SALES", _tin(optimization_goal="VALUE", destination_type=None), "pixel_id"),
    ("OUTCOME_APP_PROMOTION", _tin(optimization_goal="APP_INSTALLS", destination_type=None,
                                   promoted_object={"application_id": "9"}), "object_store_url"),
    ("OUTCOME_ENGAGEMENT", _tin(optimization_goal="POST_ENGAGEMENT", destination_type="WEBSITE"), "ON_POST"),
    ("OUTCOME_SALES", _tin(status="ACTIVE"), "PAUSED"),
    ("OUTCOME_SALES", _tin(la=1), "không hỗ trợ"),
])
def test_nhom_tu_choi_to_hop_meta_khong_nhan(muc_tieu, c, loi):
    c = {k: v for k, v in c.items() if v is not None}
    with pytest.raises(ValueError, match=loi):
        kiem_nhom(c, muc_tieu, chien_dich=CD_ABO)


def test_nhom_dich_tu_suy_ra():
    d = kiem_nhom(_tin(optimization_goal="MESSAGING_PURCHASE_CONVERSION", destination_type=None), "OUTCOME_SALES",
                  chien_dich=CD_ABO)
    assert d["destination_type"] == "MESSENGER" and d["billing_event"] == "IMPRESSIONS"
    d = kiem_nhom(_tin(optimization_goal="LEAD_GENERATION", destination_type=None), "OUTCOME_LEADS", chien_dich=CD_ABO)
    assert d["destination_type"] == "ON_AD"
    d = kiem_nhom(_tin(optimization_goal="THRUPLAY", destination_type=None), "OUTCOME_ENGAGEMENT", chien_dich=CD_ABO)
    assert d["destination_type"] == "ON_VIDEO"
    d = kiem_nhom(_tin(), "OUTCOME_ENGAGEMENT", chien_dich=CD_ABO)
    assert d["destination_type"] == "MESSENGER" and d["promoted_object"] == {"page_id": "55"}
    d = kiem_nhom(_tin(optimization_goal="APP_INSTALLS", destination_type=None,
                       promoted_object={"application_id": "9", "object_store_url": "https://play.google.com/x"}),
                  "OUTCOME_APP_PROMOTION", chien_dich=CD_ABO)
    assert "destination_type" not in d


# ---- quảng cáo -------------------------------------------------------------------------------------

NHOM_WEB = {"id": "4001", "account_id": "1", "optimization_goal": "OFFSITE_CONVERSIONS", "destination_type": "WEBSITE",
            "campaign": {"id": "3001", "objective": "OUTCOME_SALES"}}
NHOM_MS = {"id": "4001", "account_id": "1", "optimization_goal": "CONVERSATIONS", "destination_type": "MESSENGER",
           "promoted_object": {"page_id": "55"}, "campaign": {"id": "3001", "objective": "OUTCOME_ENGAGEMENT"}}


def _qc(mau: dict, **them) -> dict:
    return {"name": "QC 1", "creative": mau, **them}


def _mau_gui(g: Gia) -> dict:
    gui = g.post("act_1/adcreatives")[-1]
    return {k: (json.loads(v) if k != "name" and isinstance(v, str) and v[:1] in "{[" else v) for k, v in gui.items()}


def test_quang_cao_link_tam_dung_va_tat_advantage_creative(m, g):
    g.tra[("GET", "4001")] = NHOM_WEB
    ma_qc, ma_mau = tao_quang_cao(m, "1", "4001", _qc(
        {"type": "link", "link": "https://shop.vn/sp", "message": "Chào", "headline": "Giảm 20%",
         "description": "Mô tả", "image_hash": HASH, "call_to_action": {"type": "SHOP_NOW"}},
        url_tags="utm_source=facebook", advantage_creative_opt_in=["image_uncrop"]), "55")
    assert ma_mau.startswith("adcreatives_") and ma_qc.startswith("ads_")
    cr = _mau_gui(g)
    ld = cr["object_story_spec"]["link_data"]
    assert cr["object_story_spec"]["page_id"] == "55"
    assert ld == {"link": "https://shop.vn/sp", "message": "Chào", "name": "Giảm 20%", "description": "Mô tả",
                  "image_hash": HASH, "call_to_action": {"type": "SHOP_NOW", "value": {"link": "https://shop.vn/sp"}}}
    tn = cr["degrees_of_freedom_spec"]["creative_features_spec"]
    assert tn["text_optimizations"] == {"enroll_status": "OPT_OUT"}
    assert tn["image_uncrop"] == {"enroll_status": "OPT_IN"}
    assert cr["url_tags"] == "utm_source=facebook"
    ad = g.post("act_1/ads")[0]
    assert ad["status"] == "PAUSED" and ad["adset_id"] == "4001"
    assert _gui(ad, "creative") == {"creative_id": ma_mau}


def test_quang_cao_link_thieu_link_ngoai_nhom_nhan_tin(m, g):
    g.tra[("GET", "4001")] = NHOM_WEB
    with pytest.raises(ValueError, match="cần `link`"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH}), "55")
    assert g.so_post() == 0


def test_quang_cao_messenger_mac_dinh_nut_link_va_loi_chao(m, g):
    g.tra[("GET", "4001")] = NHOM_MS
    tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH, "message": "Nhắn ngay",
                                       "welcome_message": "Chào {{user_first_name}}!"}), "55")
    ld = _mau_gui(g)["object_story_spec"]["link_data"]
    assert ld["link"] == "https://fb.com/messenger_doc/"
    assert ld["call_to_action"] == {"type": "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}}
    assert ld["page_welcome_message"] == "Chào {{user_first_name}}!"
    # nút khác (LEARN_MORE) vẫn nhận, nhưng mang app_destination, không bao giờ link
    tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH, "link": "https://shop.vn",
                                       "call_to_action": {"type": "LEARN_MORE"}}), "55")
    ld = _mau_gui(g)["object_story_spec"]["link_data"]
    assert ld["call_to_action"] == {"type": "LEARN_MORE", "value": {"app_destination": "MESSENGER"}}


def test_quang_cao_cau_hoi_goi_y_thanh_json_visual_editor(m, g):
    g.tra[("GET", "4001")] = NHOM_MS
    tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH, "welcome_message": {
        "text": "Xin chào\u200b", "ice_breakers": [{"title": "Giá\nbao nhiêu?", "response": "Dạ 200k"}]}}), "55")
    raw = _mau_gui(g)["object_story_spec"]["link_data"]["page_welcome_message"]
    assert json.loads(raw) == {
        "type": "VISUAL_EDITOR", "version": 2, "landing_screen_type": "welcome_message", "media_type": "text",
        "text_format": {"customer_action_type": "ice_breakers", "message": {
            "ice_breakers": [{"title": "Giá bao nhiêu?", "response": "Dạ 200k"}], "quick_replies": [],
            "text": "Xin chào"}},
        "user_edit": False, "surface": "visual_editor_new"}


@pytest.mark.parametrize("chao, loi", [
    ({"text": "x" * 301}, "300"),
    ({"text": "\u200b\u200e"}, "trống"),
    ({"text": "hi", "ice_breakers": [{"title": "a", "response": "b"}] * 5}, "tối đa 4"),
    ({"text": "hi", "ice_breakers": [{"title": "A", "response": "b"}, {"title": "a", "response": "c"}]}, "trùng"),
    ({"text": "hi", "ice_breakers": [{"title": "t" * 81, "response": "b"}]}, "80"),
    ({"from_ad_id": "123"}, "from_ad_id"),
])
def test_loi_chao_tu_choi(chao, loi):
    with pytest.raises(ValueError, match=loi):
        kiem_quang_cao(_qc({"type": "link", "link": "https://a.vn", "welcome_message": chao}))


def test_quang_cao_nhom_nhan_tin_tu_choi(m, g):
    g.tra[("GET", "4001")] = NHOM_MS
    for mau, trang, loi in [
        ({"type": "link", "image_hash": HASH, "call_to_action": {"type": "WHATSAPP_MESSAGE"}}, "55", "không khớp"),
        ({"type": "link", "image_hash": HASH, "call_to_action": {"type": "LEARN_MORE", "lead_gen_form_id": "9"}},
         "55", "biểu mẫu"),
        ({"type": "link", "image_hash": HASH}, "66", "Trang nhận tin nhắn"),
        ({"type": "existing_post", "object_story_id": "55_1",
          "call_to_action": {"type": "SHOP_NOW", "link": "https://a.vn"}}, "55", "bỏ call_to_action"),
        ({"type": "existing_post", "object_story_id": "66_1"}, "66", "Trang nhận tin nhắn"),
    ]:
        with pytest.raises(ValueError, match=loi):
            tao_quang_cao(m, "1", "4001", _qc(mau), trang)
    g.tra[("GET", "4001")] = NHOM_WEB
    with pytest.raises(ValueError, match="MESSENGER"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "link", "link": "https://a.vn", "welcome_message": "hi"}), "55")
    g.tra[("GET", "4001")] = {**NHOM_MS, "destination_type": "INSTAGRAM_DIRECT"}
    with pytest.raises(ValueError, match="instagram_user_id"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH}), "55")
    g.tra[("GET", "4001")] = {**NHOM_MS, "optimization_goal": "LEAD_GENERATION"}
    with pytest.raises(ValueError, match="Messenger"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH}), "55")
    assert g.so_post() == 0


def test_quang_cao_whatsapp_va_instagram(m, g):
    g.tra[("GET", "4001")] = {**NHOM_MS, "destination_type": "WHATSAPP"}
    tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH}), "55")
    ld = _mau_gui(g)["object_story_spec"]["link_data"]
    assert ld["link"] == "https://api.whatsapp.com/send"
    assert ld["call_to_action"] == {"type": "WHATSAPP_MESSAGE", "value": {"app_destination": "WHATSAPP"}}
    g.tra[("GET", "4001")] = {**NHOM_MS, "destination_type": "INSTAGRAM_DIRECT"}
    tao_quang_cao(m, "1", "4001", _qc({"type": "link", "image_hash": HASH}, instagram_user_id="888"), "55")
    spec = _mau_gui(g)["object_story_spec"]
    assert spec["instagram_user_id"] == "888" and "link" not in spec["link_data"]
    assert spec["link_data"]["call_to_action"]["value"] == {"app_destination": "INSTAGRAM_DIRECT"}


def test_quang_cao_bieu_mau_can_lead_form(m, g):
    g.tra[("GET", "4001")] = {**NHOM_WEB, "optimization_goal": "LEAD_GENERATION", "destination_type": "ON_AD"}
    with pytest.raises(ValueError, match="lead_gen_form_id"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "link", "link": "https://a.vn", "image_hash": HASH}), "55")
    tao_quang_cao(m, "1", "4001", _qc({"type": "link", "link": "https://a.vn", "image_hash": HASH,
                                       "call_to_action": {"type": "SIGN_UP", "lead_gen_form_id": "321"}}), "55")
    nut = _mau_gui(g)["object_story_spec"]["link_data"]["call_to_action"]
    assert nut == {"type": "SIGN_UP", "value": {"link": "https://a.vn", "lead_gen_form_id": "321"}}


def test_quang_cao_video_anh_bia(m, g):
    g.tra[("GET", "4001")] = NHOM_MS
    g.tra[("GET", "999")] = {"status": {"video_status": "processing"}}
    with pytest.raises(LoiNenTang, match="chưa xử lý xong") as e:
        tao_quang_cao(m, "1", "4001", _qc({"type": "video", "video_id": "999", "message": "Xem"}), "55")
    assert e.value.loai == "mang" and g.so_post() == 0
    g.tra[("GET", "999")] = {"status": {"video_status": "ready"}, "picture": "https://scontent.x/anh.jpg"}
    tao_quang_cao(m, "1", "4001", _qc({"type": "video", "video_id": "999", "title": "T",
                                       "welcome_message": "Chào"}), "55")
    vd = _mau_gui(g)["object_story_spec"]["video_data"]
    assert vd["image_url"] == "https://scontent.x/anh.jpg" and vd["title"] == "T"
    assert vd["call_to_action"] == {"type": "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}}
    assert vd["page_welcome_message"] == "Chào"
    tn = _mau_gui(g)["degrees_of_freedom_spec"]["creative_features_spec"]
    assert "video_auto_crop" in tn and "image_uncrop" not in tn
    # có ảnh bìa: không đọc trạng thái video
    so_doc = sum(1 for meth, d, _ in g.goi if d == "999")
    tao_quang_cao(m, "1", "4001", _qc({"type": "video", "video_id": "999", "image_hash": HASH}), "55")
    assert sum(1 for meth, d, _ in g.goi if d == "999") == so_doc


def test_quang_cao_bai_co_san(m, g):
    g.tra[("GET", "4001")] = NHOM_MS
    tao_quang_cao(m, "1", "4001", _qc({"type": "existing_post", "object_story_id": "55_777",
                                       "welcome_message": "Chào bạn"}), "55")
    cr = _mau_gui(g)
    assert cr["object_story_id"] == "55_777" and "object_story_spec" not in cr
    assert cr["call_to_action"] == {"type": "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}}
    assert cr["page_welcome_message"] == "Chào bạn"
    g.tra[("GET", "4001")] = NHOM_WEB
    with pytest.raises(ValueError, match="call_to_action.link"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "existing_post", "object_story_id": "55_777",
                                           "call_to_action": {"type": "SHOP_NOW"}}), "55")
    with pytest.raises(ValueError, match="Trang 66"):
        tao_quang_cao(m, "1", "4001", _qc({"type": "existing_post", "object_story_id": "66_777"}), "55")
    tao_quang_cao(m, "1", "4001", _qc({"type": "existing_post", "object_story_id": "55_777",
                                       "call_to_action": {"type": "SHOP_NOW", "link": "https://a.vn"}}), "55")
    assert _mau_gui(g)["call_to_action"] == {"type": "SHOP_NOW", "value": {"link": "https://a.vn"}}


@pytest.mark.parametrize("c, loi", [
    (_qc({"type": "carousel"}), "creative.type"),
    (_qc({"type": "link", "link": "https://a.vn", "image_hash": HASH, "image_url": "https://a.vn/x.jpg"}), "một trong"),
    (_qc({"type": "link", "link": "https://a.vn", "image_hash": "xyz"}), "image_hash"),
    (_qc({"type": "link", "link": "ftp://a.vn"}), "http"),
    (_qc({"type": "link", "link": "https://a.vn", "call_to_action": {"type": "CLICK_HERE"}}), "call_to_action.type"),
    (_qc({"type": "existing_post", "object_story_id": "777"}), "PAGE_ID"),
    (_qc({"type": "video"}), "video_id"),
    (_qc({"type": "link", "link": "https://a.vn"}, advantage_creative_opt_in=["magic"]), "advantage_creative_opt_in"),
    (_qc({"type": "link", "link": "https://a.vn"}, status="ACTIVE"), "PAUSED"),
    ({"name": "QC"}, "creative"),
])
def test_quang_cao_tu_choi_dau_vao(c, loi):
    with pytest.raises(ValueError, match=loi):
        kiem_quang_cao(c)


def test_quang_cao_nhom_khac_tai_khoan(m, g):
    g.tra[("GET", "4001")] = {**NHOM_WEB, "account_id": "2"}
    with pytest.raises(LoiNenTang) as e:
        tao_quang_cao(m, "1", "4001", _qc({"type": "link", "link": "https://a.vn"}), "55")
    assert e.value.loai == "khong_tim_thay" and g.so_post() == 0


# ---- đổi nội dung quảng cáo ------------------------------------------------------------------------

def _ad(creative: dict, **them) -> dict:
    ad = {"id": "5001", "name": "QC cũ", "status": "PAUSED", "effective_status": "PAUSED", "account_id": "1",
          "adset": {"id": "4001", "destination_type": "MESSENGER", "promoted_object": {"page_id": "55"},
                    "optimization_goal": "CONVERSATIONS"},
          "campaign": {"id": "3001", "objective": "OUTCOME_ENGAGEMENT"}, "creative": creative}
    ad.update(them)
    return ad


CR_BAI = {"id": "6001", "object_story_id": "55_777", "call_to_action": {"type": "LEARN_MORE"},
          "instagram_user_id": "888", "url_tags": "utm_source=fb"}


def _doc_lai_dung(g: Gia, ma: str = "adcreatives_1") -> None:
    def tra(_):
        gui = g.post("act_1/adcreatives")[-1]
        return {"id": ma, "page_welcome_message": gui.get("page_welcome_message"),
                "object_story_spec": json.loads(gui["object_story_spec"]) if "object_story_spec" in gui else None}
    g.tra[("GET", ma)] = tra


def test_doi_chao_bai_co_san(m, g):
    g.tra[("GET", "5001")] = _ad(CR_BAI)
    _doc_lai_dung(g)
    ma = doi_noi_dung(m, "1", "5001", {"welcome_message": {"text": "Chào", "ice_breakers": [
        {"title": "Giá?", "response": "200k"}]}}, "55")
    assert ma == "adcreatives_1"
    cr = _mau_gui(g)
    assert cr["object_story_id"] == "55_777" and cr["instagram_user_id"] == "888"
    assert cr["call_to_action"] == {"type": "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}}
    assert cr["page_welcome_message"]["text_format"]["message"]["text"] == "Chào"
    assert cr["url_tags"] == "utm_source=fb"
    assert _gui(g.post("5001")[0], "creative") == {"creative_id": "adcreatives_1"}


def test_doi_chao_link_data_giu_noi_dung(m, g):
    g.tra[("GET", "5001")] = _ad({"id": "6001", "object_story_id": "55_1", "object_story_spec": {
        "page_id": "55", "link_data": {"link": "https://fb.com/messenger_doc/", "message": "Cũ", "image_hash": HASH,
                                       "picture": "https://scontent.fbcdn.net/x.jpg", "extra": 1,
                                       "call_to_action": {"type": "MESSAGE_PAGE",
                                                          "value": {"app_destination": "MESSENGER"}}}}})
    _doc_lai_dung(g)
    doi_noi_dung(m, "1", "5001", {"welcome_message": "Xin chào"}, "55")
    ld = _mau_gui(g)["object_story_spec"]["link_data"]
    assert ld == {"link": "https://fb.com/messenger_doc/", "message": "Cũ", "image_hash": HASH,
                  "call_to_action": {"type": "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}},
                  "page_welcome_message": "Xin chào"}


def test_doi_chao_meta_tra_creative_cu_thi_dung(m, g):
    g.tra[("GET", "5001")] = _ad(CR_BAI)
    g.tra[("GET", "adcreatives_1")] = {"id": "adcreatives_1"}
    with pytest.raises(LoiNenTang, match="CHƯA đổi"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
    assert g.post("5001") == []
    g.tra[("GET", "adcreatives_2")] = {"id": "adcreatives_2", "page_welcome_message": "Khác"}
    with pytest.raises(LoiNenTang, match="lời chào khác"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
    g.tra[("GET", "adcreatives_3")] = LoiNenTang("mang", "hết giờ")
    with pytest.raises(LoiNenTang, match="creative_id=adcreatives_3"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
    assert g.post("5001") == []


def test_doi_chao_ngoai_messenger_va_carousel(m, g):
    g.tra[("GET", "5001")] = _ad(CR_BAI, adset={"id": "4001", "destination_type": "WEBSITE"})
    with pytest.raises(ValueError, match="MESSENGER"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
    g.tra[("GET", "5001")] = _ad({"id": "6001", "object_story_spec": {"page_id": "55", "link_data": {
        "child_attachments": [{"link": "https://a.vn"}]}}})
    with pytest.raises(ValueError, match="carousel"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
    g.tra[("GET", "5001")] = _ad({**CR_BAI, "platform_customizations": {"instagram": {}}})
    with pytest.raises(ValueError, match="platform_customizations"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
    assert g.so_post() == 0


def test_doi_noi_dung_moi(m, g):
    g.tra[("GET", "5001")] = _ad(CR_BAI)
    _doc_lai_dung(g)
    doi_noi_dung(m, "1", "5001", {"creative": {"type": "link", "image_hash": HASH, "message": "Mới",
                                               "welcome_message": "Chào"}}, "55")
    cr = _mau_gui(g)
    assert cr["name"].startswith("QC cũ - creative ")
    spec = cr["object_story_spec"]
    assert spec["page_id"] == "55" and spec["instagram_user_id"] == "888"
    assert spec["link_data"]["call_to_action"]["type"] == "MESSAGE_PAGE"
    assert _gui(g.post("5001")[0], "creative") == {"creative_id": "adcreatives_1"}
    with pytest.raises(ValueError, match="Trang nhận tin nhắn"):
        doi_noi_dung(m, "1", "5001", {"creative": {"type": "link", "image_hash": HASH}}, "66")


def test_doi_sang_creative_co_san(m, g):
    g.tra[("GET", "5001")] = _ad(CR_BAI)
    g.tra[("GET", "6002")] = {"id": "6002", "account_id": "1", "object_story_id": "55_9"}
    assert doi_noi_dung(m, "1", "5001", {"creative_id": "6002"}, "55") == "6002"
    assert _gui(g.post("5001")[0], "creative") == {"creative_id": "6002"}
    assert g.post("act_1/adcreatives") == []
    # creative đang dùng: không gửi gì
    assert doi_noi_dung(m, "1", "5001", {"creative_id": "6001"}, "55") == "6001"
    assert not any(d == "6001" for _, d, _ in g.goi)
    assert len(g.post("5001")) == 1
    g.tra[("GET", "6003")] = {"id": "6003", "account_id": "2"}
    with pytest.raises(LoiNenTang) as e:
        doi_noi_dung(m, "1", "5001", {"creative_id": "6003"}, "55")
    assert e.value.loai == "khong_tim_thay"
    g.tra[("GET", "6004")] = {"id": "6004", "account_id": "1", "object_story_id": "66_1"}
    with pytest.raises(ValueError, match="Trang"):
        doi_noi_dung(m, "1", "5001", {"creative_id": "6004"}, "55")
    g.tra[("GET", "6005")] = {"id": "6005", "account_id": "1", "asset_feed_spec": {"bodies": [{}]}}
    with pytest.raises(ValueError, match="nhiều phương án"):
        doi_noi_dung(m, "1", "5001", {"creative_id": "6005"}, "55")
    assert len(g.post("5001")) == 1


@pytest.mark.parametrize("ad, loi", [
    (_ad(CR_BAI, status="ARCHIVED"), "ARCHIVED"),
    (_ad(CR_BAI, campaign={"id": "3001", "effective_status": "DELETED"}), "DELETED"),
    (_ad(CR_BAI, campaign={"id": "3001", "smart_promotion_type": "AUTOMATED_SHOPPING_ADS"}), "kiểu cũ"),
    (_ad(CR_BAI, adset={"id": "4001", "is_dynamic_creative": True}), "Dynamic Creative"),
    (_ad({**CR_BAI, "asset_feed_spec": {"bodies": [{"text": "a"}]}}), "asset_feed_spec"),
    (_ad({**CR_BAI, "product_set_id": "42"}), "catalog"),
])
def test_doi_noi_dung_tu_choi_truoc_khi_gui(m, g, ad, loi):
    g.tra[("GET", "5001")] = ad
    with pytest.raises(ValueError, match=loi):
        doi_noi_dung(m, "1", "5001", {"creative_id": "6002"}, "55")
    assert g.so_post() == 0


def test_doi_noi_dung_dau_vao(m, g):
    for c, loi in [({}, "MỘT"), ({"welcome_message": "a", "creative_id": "1"}, "MỘT"),
                   ({"welcome_message": "a", "instagram_user_id": "1"}, "instagram_user_id"),
                   ({"creative_id": "1", "url_tags": "a=b"}, "creative_id")]:
        with pytest.raises(ValueError, match=loi):
            doi_noi_dung(m, "1", "5001", c, "55")
    g.tra[("GET", "5001")] = _ad(CR_BAI, account_id="2")
    with pytest.raises(LoiNenTang):
        doi_noi_dung(m, "1", "5001", {"creative_id": "6002"}, "55")
    assert g.so_post() == 0


def test_gan_creative_loi_mang_doc_lai(m, g):
    g.tra[("GET", "5001")] = _ad(CR_BAI)
    g.tra[("GET", "6002")] = {"id": "6002", "account_id": "1", "object_story_id": "55_9"}
    g.tra[("POST", "5001")] = LoiNenTang("mang", "hết giờ")

    def doc(tham_so):
        if tham_so["fields"] == "id,creative{id}":
            return {"id": "5001", "creative": {"id": "6002"}}
        return _ad(CR_BAI)
    g.tra[("GET", "5001")] = doc
    assert doi_noi_dung(m, "1", "5001", {"creative_id": "6002"}, "55") == "6002"
    assert len(g.post("5001")) == 1  # không gửi lại
    # đọc lại vẫn là creative cũ -> báo lỗi, gợi ý mã creative vừa tạo
    g.tra[("GET", "5001")] = lambda t: _ad(CR_BAI) if t["fields"] != "id,creative{id}" else {"creative": {"id": "6001"}}
    _doc_lai_dung(g)
    with pytest.raises(LoiNenTang, match="creative_id=adcreatives_1"):
        doi_noi_dung(m, "1", "5001", {"welcome_message": "Chào"}, "55")
