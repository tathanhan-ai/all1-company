"""Đọc Meta (meta_doc): báo cáo, tra cứu, tải media qua bộ lọc SSRF, đọc Trang. Không gọi mạng thật."""

from __future__ import annotations

import base64
import json
import urllib.parse
from datetime import date, datetime, timezone

import pytest

from ai_office.quang_cao.nen_tang import meta_doc as d
from ai_office.quang_cao.nen_tang.chung import LoiNenTang
from ai_office.quang_cao.nen_tang.meta import Meta

PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 32


class GraphGia:
    """Thay Meta._gui: định tuyến theo (phương thức, đường), ghi lại mọi lần gọi."""

    def __init__(self, m: Meta, tuyen: dict) -> None:
        self.m, self.tuyen, self.lan = m, tuyen, []
        m._gui = self.gui  # type: ignore[method-assign]

    def gui(self, req, timeout):
        u = urllib.parse.urlsplit(req.full_url)
        duong = u.path.split(f"/{self.m._v}/", 1)[1]
        ts = dict(urllib.parse.parse_qsl(u.query))
        if req.data:
            ts.update(urllib.parse.parse_qsl(req.data.decode()))
        tok = (req.get_header("Authorization") or "").removeprefix("Bearer ")
        lan = {"method": req.get_method(), "path": duong, "params": ts, "token": tok, "timeout": timeout}
        self.lan.append(lan)
        xl = self.tuyen.get((req.get_method(), duong))
        if xl is None:
            raise AssertionError(f"không có tuyến {req.get_method()} {duong}")
        return xl(lan) if callable(xl) else xl

    def goi(self, method=None, path=None):
        return [x for x in self.lan if (method is None or x["method"] == method) and (path is None or x["path"] == path)]


def loi(m: Meta, ma: int, msg: str = "lỗi", http: int = 400):
    def _(_lan):
        raise m._loi_http(http, json.dumps({"error": {"code": ma, "message": msg}}))
    return _


@pytest.fixture
def m():
    d._ma_trang_lru.clear()
    yield Meta("tok", goc="http://127.0.0.1:9")
    d._ma_trang_lru.clear()


TIEN_VND = {"currency": "VND"}


def _dong_cd(**k):
    base = {
        "account_currency": "VND", "campaign_id": "120", "campaign_name": "Tết", "date_start": "2026-09-28",
        "spend": "1523400", "impressions": "84512", "reach": "51230", "frequency": "1.649658", "clicks": "2310",
        "inline_link_clicks": "1874", "ctr": "2.733338", "cpc": "659.480519", "cpm": "18025.369179",
        "actions": [
            {"action_type": "onsite_conversion.messaging_conversation_started_7d", "value": "12"},
            {"action_type": "purchase", "value": "43"},
            {"action_type": "offsite_conversion.fb_pixel_purchase", "value": "40"},
            {"action_type": "add_to_cart", "value": "90"},
        ],
        "action_values": [{"action_type": "purchase", "value": "19230000"}],
        "cost_per_action_type": [{"action_type": "add_to_cart", "value": "16926.67"}],
        "results": [{"indicator": "actions:purchase", "values": [{"value": "41"}]}],
        "cost_per_result": [{"indicator": "actions:purchase", "values": [{"value": "37156.097561"}]}],
    }
    base.update(k)
    return base


# ============================================================ báo cáo


def test_bao_cao_chien_dich_theo_ngay_chuan_hoa_va_con_tro(m):
    g = GraphGia(m, {
        ("GET", "act_1001"): TIEN_VND,
        ("GET", "act_1001/insights"): lambda lan: {
            "data": [_dong_cd(), _dong_cd(campaign_id="121", spend="0", actions=[], results=[])],
            "paging": {"cursors": {"after": "MQZDZD"}, "next": "x"} if "after" not in lan["params"] else {}},
    })
    kq = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 28), date(2026, 9, 28), theo_ngay=True,
                   loc={"chien_dich": ["120"], "trang_thai": ["dang_chay"], "ten_chua": "Tết"})
    p = g.goi("GET", "act_1001/insights")[0]["params"]
    assert p["level"] == "campaign" and p["time_increment"] == "1"
    assert json.loads(p["time_range"]) == {"since": "2026-09-28", "until": "2026-09-28"}
    assert "action_attribution_windows" not in p and "7d_view" not in p["fields"]
    assert json.loads(p["filtering"]) == [
        {"field": "campaign.id", "operator": "IN", "value": ["120"]},
        {"field": "campaign.effective_status", "operator": "IN", "value": ["ACTIVE"]},
        {"field": "campaign.name", "operator": "CONTAIN", "value": "Tết"},
    ]
    r = kq["dong"][0]
    assert r["ngay"] == "2026-09-28" and r["chien_dich"] == "120" and r["ten_chien_dich"] == "Tết"
    assert r["chi"] == 1523400 and r["hien_thi"] == 84512 and r["bam"] == 2310 and r["bam_lien_ket"] == 1874
    assert r["ctr"] == pytest.approx(2.7333) and r["cpc"] == 659 and r["cpm"] == 18025
    # purchase và fb_pixel_purchase chồng nhau: lấy loại đầu có mặt, không cộng
    assert r["ket_qua"] == {"tin_nhan": 12, "don_hang": 43, "khach_tiem_nang": 0}
    assert r["chi_phi_moi_ket_qua"]["tin_nhan"] == round(1523400 / 12)
    assert r["chi_phi_moi_ket_qua"]["khach_tiem_nang"] is None
    assert r["ket_qua_toi_uu"] == 41 and r["chi_phi_ket_qua_toi_uu"] == 37156 and r["gia_tri_don_hang"] == 19230000
    assert all(isinstance(r[k], int) for k in ("chi", "cpc", "cpm", "gia_tri_don_hang"))
    assert kq["con_tro_tiep"] and "MQZDZD" not in kq["con_tro_tiep"]
    assert kq["tong_theo_tien_te"]["VND"]["chi"] == 1523400 and kq["pham_vi_tong"] == "trang"
    kq2 = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 28), date(2026, 9, 28), theo_ngay=True,
                    loc={"chien_dich": ["120"], "trang_thai": ["dang_chay"], "ten_chua": "Tết"},
                    con_tro=kq["con_tro_tiep"])
    assert g.goi("GET", "act_1001/insights")[1]["params"]["after"] == "MQZDZD"
    assert kq2["con_tro_tiep"] is None


def test_bao_cao_usd_doi_sang_xu_va_tong_cong(m):
    GraphGia(m, {("GET", "act_7"): {"currency": "USD"}, ("GET", "act_7/insights"): {"data": [
        {"account_currency": "USD", "account_id": "7", "spend": "12.50", "impressions": "1000", "clicks": "10",
         "cpc": "1.25", "cpm": "12.5", "ctr": "1.0"}]}})
    kq = d.bao_cao(m, "act_7", "tai_khoan", date(2026, 1, 1), date(2026, 1, 31))
    r = kq["dong"][0]
    assert r["chi"] == 1250 and r["cpc"] == 125 and r["cpm"] == 1250 and "ngay" not in r
    assert kq["pham_vi_tong"] == "tat_ca" and kq["con_tro_tiep"] is None
    t = kq["tong_theo_tien_te"]["USD"]
    assert t["chi"] == 1250 and t["cpc"] == 125 and t["ctr"] == 1.0


def test_tong_khong_bao_gio_cong_cheo_tien_te():
    dong = [d._chuan_hoa_dong({"account_currency": c, "spend": s, "impressions": "10", "clicks": "1"},
                              "tai_khoan", "VND", False, None) for c, s in (("VND", "100000"), ("USD", "2.5"),
                                                                            ("VND", "50000"))]
    t = d._tong_theo_tien_te(dong)
    assert set(t) == {"USD", "VND"} and t["VND"]["chi"] == 150000 and t["USD"]["chi"] == 250
    assert t["VND"]["dong"] == 2


def test_bao_cao_tong_ngay_va_con_tro_la(m):
    g = GraphGia(m, {("GET", "act_1001"): TIEN_VND, ("GET", "act_1001/insights"): {"data": [_dong_cd()]}})
    kq = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 28))
    assert g.goi("GET", "act_1001/insights")[0]["params"]["time_increment"] == "all_days"
    assert kq["con_tro_tiep"] is None
    with pytest.raises(LoiNenTang) as e:
        d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 28), con_tro="rac")
    assert e.value.loai == "tu_choi"
    lach = d._ma_hoa({"v": 1, "fp": "khac", "m": "q", "a": "x"})
    with pytest.raises(LoiNenTang):
        d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 28), con_tro=lach)


def test_bao_cao_kiem_dau_vao(m):
    GraphGia(m, {("GET", "act_1001"): TIEN_VND})
    for cap, tu, den in (("tu_khoa", date(2026, 1, 1), date(2026, 1, 2)),
                         ("chien_dich", date(2026, 1, 2), date(2026, 1, 1)),
                         ("chien_dich", date(2022, 1, 1), date(2026, 1, 1))):
        with pytest.raises(LoiNenTang):
            d.bao_cao(m, "1001", cap, tu, den)
    with pytest.raises(LoiNenTang, match="Bộ lọc lạ"):
        d.bao_cao(m, "1001", "chien_dich", date(2026, 1, 1), date(2026, 1, 2), loc={"xyz": 1})
    with pytest.raises(LoiNenTang, match="chỉ có ở cấp quảng cáo"):
        d.bao_cao(m, "1001", "chien_dich", date(2026, 1, 1), date(2026, 1, 2), chi_so_them=["quality_ranking"])
    with pytest.raises(LoiNenTang):
        d.bao_cao(m, "1001", "chien_dich", date(2026, 1, 1), date(2026, 1, 2), sap_xep="khong_co")


def test_loc_trang_thai_theo_cap_va_canh_bao_da_xoa(m):
    cb: list[str] = []
    loc_meta, _ = d._doc_loc({"trang_thai": ["tam_dung"]}, "campaign", cb)
    assert loc_meta[0]["value"] == ["PAUSED"] and cb == []
    with pytest.raises(LoiNenTang, match="không áp dụng"):
        d._doc_loc({"trang_thai": ["bi_tu_choi"]}, "campaign", [])
    loc_meta, _ = d._doc_loc({"gom_da_xoa": True}, "adset", [])
    assert loc_meta[0]["value"] == list(d._TRANG_THAI_CAP["adset"])
    cb = []
    assert d._doc_loc({}, "ad", cb)[0] == [] and "DELETED/ARCHIVED" in cb[0]
    cb = []
    d._doc_loc({"trang_thai": ["dang_chay"]}, "account", cb)
    assert "cấp tài khoản" in cb[0]


def test_chi_so_them_chi_lay_cai_da_xin(m):
    g = GraphGia(m, {("GET", "act_1001"): TIEN_VND, ("GET", "act_1001/insights"): {"data": [
        _dong_cd(video_p75_watched_actions=[{"action_type": "video_view", "value": "7"}])]}})
    kq = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 2),
                   chi_so_them=["add_to_cart", "video_p75_watched_actions", "actions.lead", "khong_co"])
    assert "video_p75_watched_actions" in g.goi("GET", "act_1001/insights")[0]["params"]["fields"]
    them = kq["dong"][0]["them"]
    assert them["actions.add_to_cart"] == 90
    assert them["cost_per_action_type.add_to_cart"] == 16927  # tiền -> đơn vị nhỏ nhất
    assert them["video_p75_watched_actions"] == {"video_view": 7}
    assert them["actions.lead"] is None and them["khong_co"] is None


def test_bao_cao_sap_xep_loc_chi_toi_thieu_va_phan_trang_theo_vi_tri(m):
    tat_ca = [_dong_cd(campaign_id=str(i), spend=str(i * 1000)) for i in range(1, 8)]

    def chen(lan):
        assert lan["params"]["limit"] == "500"
        if "after" not in lan["params"]:
            return {"data": tat_ca[:4], "paging": {"cursors": {"after": "P2"}, "next": "x"}}
        return {"data": tat_ca[4:]}

    g = GraphGia(m, {("GET", "act_1001"): TIEN_VND, ("GET", "act_1001/insights"): chen})
    hoi = dict(sap_xep="chi", loc={"chi_toi_thieu": 3000}, gioi_han=2)
    kq = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 2), **hoi)
    assert [r["chien_dich"] for r in kq["dong"]] == ["7", "6"]
    assert kq["tong_theo_tien_te"]["VND"]["chi"] == sum(range(3, 8)) * 1000 and kq["pham_vi_tong"] == "tat_ca"
    kq2 = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 2), con_tro=kq["con_tro_tiep"], **hoi)
    assert [r["chien_dich"] for r in kq2["dong"]] == ["5", "4"]
    kq3 = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 2), con_tro=kq2["con_tro_tiep"], **hoi)
    assert [r["chien_dich"] for r in kq3["dong"]] == ["3"] and kq3["con_tro_tiep"] is None
    tang = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 1), date(2026, 9, 2), sap_xep="+chi", gioi_han=1)
    assert tang["dong"][0]["chien_dich"] == "1"
    assert len(g.goi("GET", "act_1001/insights")) == 8


@pytest.fixture
def nhanh(monkeypatch):
    monkeypatch.setattr(d, "_NGHI_BAO_CAO_GIAY", 0.0)
    monkeypatch.setattr(d, "_CHO_BAO_CAO_GIAY", 0.5)


def test_bao_cao_qua_nhieu_du_lieu_chuyen_bat_dong_bo(m, nhanh):
    lan_hoi = {"n": 0}

    def trang_thai(lan):
        lan_hoi["n"] += 1
        return {"async_status": "Job Completed" if lan_hoi["n"] >= 2 else "Job Running",
                "async_percent_completion": 100 if lan_hoi["n"] >= 2 else 40}

    g = GraphGia(m, {
        ("GET", "act_1001"): TIEN_VND,
        ("GET", "act_1001/insights"): loi(m, 1, "Please reduce the amount of data you're asking for", 500),
        ("POST", "act_1001/insights"): {"report_run_id": "6000001"},
        ("GET", "6000001"): trang_thai,
        ("GET", "6000001/insights"): {"data": [_dong_cd(), _dong_cd()]},
    })
    kq = d.bao_cao(m, "1001", "chien_dich", date(2026, 9, 28), date(2026, 9, 28), theo_ngay=True)
    assert len(kq["dong"]) == 2 and lan_hoi["n"] == 2
    assert g.goi("POST")[0]["params"]["level"] == "campaign"
    assert len(g.goi("GET", "act_1001/insights")) == 1  # không gửi lại đồng bộ


def test_bao_cao_nang_di_thang_bat_dong_bo_con_tro_cho_va_chu_so_huu(m, nhanh):
    tt = {"xong": False, "chu": "1001"}

    def chay(lan):
        if lan["params"].get("fields") == "account_id":
            return {"account_id": tt["chu"]}
        return {"async_status": "Job Completed", "async_percent_completion": 100} if tt["xong"] else \
            {"async_status": "Job Running", "async_percent_completion": 10}

    g = GraphGia(m, {
        ("GET", "act_1001"): TIEN_VND, ("POST", "act_1001/insights"): {"report_run_id": "6000002"},
        ("GET", "6000002"): chay, ("GET", "6000002/insights"): {"data": [_dong_cd()]},
    })
    hoi = dict(theo_ngay=True)
    dau = d.bao_cao(m, "1001", "quang_cao", date(2026, 6, 1), date(2026, 9, 28), **hoi)
    assert not g.goi("GET", "act_1001/insights") and dau["dong"] == [] and dau["con_tro_tiep"]
    assert "bất đồng bộ" in " ".join(dau["canh_bao"])
    tt["xong"], tt["chu"] = True, "2002"
    with pytest.raises(LoiNenTang):
        d.bao_cao(m, "1001", "quang_cao", date(2026, 6, 1), date(2026, 9, 28), con_tro=dau["con_tro_tiep"], **hoi)
    assert not g.goi("GET", "6000002/insights")
    tt["chu"] = "1001"
    sau = d.bao_cao(m, "1001", "quang_cao", date(2026, 6, 1), date(2026, 9, 28), con_tro=dau["con_tro_tiep"], **hoi)
    assert len(sau["dong"]) == 1 and len(g.goi("POST")) == 1


def test_bao_cao_bat_dong_bo_that_bai(m, nhanh):
    GraphGia(m, {("GET", "act_1001"): TIEN_VND, ("POST", "act_1001/insights"): {"report_run_id": "6000003"},
                 ("GET", "6000003"): {"async_status": "Job Failed", "error_message": "boom"}})
    with pytest.raises(LoiNenTang) as e:
        d.bao_cao(m, "1001", "quang_cao", date(2026, 1, 1), date(2026, 9, 28), theo_ngay=True)
    assert e.value.loai == "tu_choi"


# ============================================================ tra cứu


def test_tra_cuu_so_thich_can_tu_khoa(m):
    g = GraphGia(m, {("GET", "search"): {"data": [{"id": "6003", "name": "Thời trang",
                                                   "audience_size_lower_bound": 1000000, "path": ["A", "B"]}]}})
    with pytest.raises(LoiNenTang):
        d.tra_cuu(m, "1001", "interests")
    kq = d.tra_cuu(m, "1001", "interests", "thời trang", 10)
    assert g.lan[0]["params"] == {"type": "adinterest", "q": "thời trang", "limit": "10", "locale": "vi_VN"}
    assert kq[0]["ma"] == "6003" and kq[0]["them"]["quy_mo_tu"] == 1000000
    with pytest.raises(LoiNenTang, match="lạ"):
        d.tra_cuu(m, "1001", "identities")


def test_tra_cuu_dia_diem_quoc_gia_dung_ma_nuoc(m):
    g = GraphGia(m, {("GET", "search"): {"data": [
        {"key": "VN", "name": "Vietnam", "type": "country", "country_code": "VN"},
        {"key": "3016", "name": "Ho Chi Minh City", "type": "region", "country_code": "VN", "country_name": "Vietnam"}]}})
    kq = d.tra_cuu(m, "1001", "locations", "Ho Chi Minh")
    assert g.lan[0]["params"]["type"] == "adgeolocation"
    assert json.loads(g.lan[0]["params"]["location_types"]) == ["country", "region", "city"]
    assert [x["ma"] for x in kq] == ["VN", "3016"] and kq[1]["ten"] == "Ho Chi Minh City, Vietnam"


def test_tra_cuu_trang_gop_promote_va_advertise(m):
    g = GraphGia(m, {
        ("GET", "act_1001/promote_pages"): {"data": [{"id": "888", "name": "Shop VN"}, {"id": "889", "name": "Blog"}]},
        ("GET", "me/accounts"): {"data": [
            {"id": "888", "name": "Shop VN", "tasks": ["ADVERTISE"]},
            {"id": "890", "name": "Shop HN", "tasks": ["ANALYZE", "ADVERTISE"]},
            {"id": "891", "name": "Shop DN", "tasks": ["MODERATE"]}, {"id": "892", "name": "Shop HP"}]},
    })
    kq = d.tra_cuu(m, "1001", "pages", "shop")
    assert [(x["ma"], x["them"]["nguon"]) for x in kq] == [("888", "promote_pages"), ("890", "me_accounts")]
    assert g.goi(path="me/accounts")[0]["params"]["fields"] == "id,name,category,is_published,tasks"


def test_tra_cuu_trang_me_accounts_loi_quyen_van_tra_promote(m):
    GraphGia(m, {("GET", "act_1001/promote_pages"): {"data": [{"id": "888", "name": "Shop"}]},
                 ("GET", "me/accounts"): loi(m, 200, "Permissions error")})
    assert [x["ma"] for x in d.tra_cuu(m, "1001", "pages")] == ["888"]


def test_tra_cuu_su_kien_bo_ban_luu_tru(m):
    GraphGia(m, {("GET", "act_1001/customconversions"): {"data": [
        {"id": "1", "name": "Mua", "custom_event_type": "PURCHASE"}, {"id": "2", "name": "Cũ", "is_archived": True}]}})
    assert [x["ma"] for x in d.tra_cuu(m, "1001", "conversion_events")] == ["1"]


def test_tra_cuu_video_truc_tiep(m):
    g = GraphGia(m, {
        ("GET", "act_1001/promote_pages"): {"data": [{"id": "888", "name": "Shop"}]},
        ("GET", "me/accounts"): lambda lan: {"data": [{"id": "888", "access_token": "PAGETOK888"}]}
        if "access_token" in lan["params"]["fields"] else {"data": []},
        ("GET", "888_2102"): {"id": "888_2102", "call_to_action": {"type": "MESSAGE_PAGE"}},
        ("GET", "888_2888"): {"id": "888_2888"},
        ("GET", "888/live_videos"): {"data": [
            {"id": "1135", "title": "Live\u202e sale", "status": "LIVE", "permalink_url": "/1096/videos/2102",
             "live_views": 2, "video": {"id": "2102"}},
            {"id": "1136", "description": "Phát lại", "status": "VOD", "video": {"id": "2888"}},
            {"id": "999", "status": "SCHEDULED_UNPUBLISHED"}]},
    })
    with pytest.raises(LoiNenTang):
        d.tra_cuu(m, "1001", "live_videos")
    with pytest.raises(LoiNenTang, match="không dùng được"):
        d.tra_cuu(m, "1001", "live_videos", trang="777")
    kq = d.tra_cuu(m, "1001", "live_videos", trang="888")
    assert [x["ma"] for x in kq] == ["888_2102", "888_2888"]
    assert kq[0]["ten"] == "Live sale" and kq[1]["ten"] == "Phát lại"
    assert kq[0]["them"]["lien_ket"] == "https://www.facebook.com/1096/videos/2102"
    assert kq[0]["them"]["nut_tren_bai"] == {"loai": "MESSAGE_PAGE", "lien_ket": None}
    assert kq[1]["them"]["nut_tren_bai"] is None
    assert g.goi(path="888_2102")[0]["token"] == "PAGETOK888"
    assert "PAGETOK888" not in json.dumps(kq)
    assert "ingest_streams" not in g.goi(path="888/live_videos")[0]["params"]["fields"]


# ============================================================ media + SSRF


@pytest.fixture
def dns(monkeypatch):
    bang = {"cdn.example.com": ["93.184.216.34"], "noi-bo.example.com": ["10.0.0.5"],
            "lan-lon.example.com": ["93.184.216.34", "127.0.0.1"], "meta-ip.example.com": ["::ffff:169.254.169.254"]}
    monkeypatch.setattr(d, "_phan_giai", lambda ten, cong: bang[ten])
    return bang


@pytest.mark.parametrize("url", [
    "http://cdn.example.com/a.png", "https://user:pw@cdn.example.com/a.png", "https://cdn.example.com:22/a.png",
    "https://localhost/a.png", "https://127.0.0.1/a.png", "https://[::1]/a.png", "https://169.254.169.254/x",
    "https://10.1.2.3/x", "https://100.64.0.1/x", "https://[::ffff:127.0.0.1]/x", "https://2130706433/x",
    "https://0x7f.1/x", "https://printer.local/x", "https://intranet/x", "https://noi-bo.example.com/a.png",
    "https://lan-lon.example.com/a.png", "https://meta-ip.example.com/a.png", "ftp://cdn.example.com/a.png",
])
def test_ssrf_tu_choi_dia_chi_noi_bo(dns, url):
    with pytest.raises(LoiNenTang) as e:
        d._kiem_url(url)
    assert e.value.loai == "tu_choi"


def test_ssrf_cho_phep_https_cong_khai_va_ghim_ip(dns):
    assert d._kiem_url("https://cdn.example.com/a.png") == "93.184.216.34"
    assert d._kiem_url("https://8.8.8.8/a.png") == "8.8.8.8"


def test_ssrf_ket_noi_ghim_dung_ip_da_duyet(monkeypatch):
    goi = []
    monkeypatch.setattr(d.socket, "create_connection", lambda dia_chi, *a: goi.append(dia_chi) or "sock")
    k = d._KetNoiGhim("cdn.example.com", ip="93.184.216.34", timeout=5)
    assert k._create_connection(("cdn.example.com", 443), 5, None) == "sock"
    assert goi == [("93.184.216.34", 443)] and k.host == "cdn.example.com"  # chứng chỉ vẫn kiểm theo tên miền


def test_ssrf_chuyen_huong_toi_noi_bo_bi_chan(m, dns, monkeypatch):
    goi = []

    def mot_lan(url, ip, pt, toi_da, doc_than, them_dau=None):
        goi.append((url, ip))
        return 302, {"location": "https://noi-bo.example.com/a.png"}, None

    monkeypatch.setattr(d, "_mot_lan", mot_lan)
    with pytest.raises(LoiNenTang, match="nội bộ"):
        d.tai_anh_url(m, "1001", "https://cdn.example.com/a.png")
    assert goi == [("https://cdn.example.com/a.png", "93.184.216.34")]


def test_ssrf_chuyen_huong_qua_nhieu(m, dns, monkeypatch):
    monkeypatch.setattr(d, "_mot_lan", lambda *a, **k: (302, {"location": "/lai"}, None))
    with pytest.raises(LoiNenTang, match="quá nhiều"):
        d.tai_anh_url(m, "1001", "https://cdn.example.com/a.png")


def test_tai_anh_url_gui_byte_len_adimages(m, dns, monkeypatch):
    goi = []

    def mot_lan(url, ip, pt, toi_da, doc_than, them_dau=None):
        goi.append((url, ip, pt, toi_da))
        if url.endswith("/a"):
            return 301, {"location": "https://cdn.example.com/b.png"}, None
        return 200, {"content-type": "image/png"}, PNG

    monkeypatch.setattr(d, "_mot_lan", mot_lan)
    g = GraphGia(m, {("POST", "act_1001/adimages"): {"images": {"b.png": {"hash": "abc123", "url": "https://x"}}}})
    assert d.tai_anh_url(m, "1001", "https://cdn.example.com/a") == "abc123"
    assert goi[1] == ("https://cdn.example.com/b.png", "93.184.216.34", "GET", 30 * 1024 * 1024)
    assert base64.b64decode(g.lan[0]["params"]["bytes"]) == PNG and g.lan[0]["timeout"] == 120


@pytest.mark.parametrize("tra_ve, khop", [
    ((404, {}, None), "HTTP 404"), ((200, {"content-type": "image/png"}, b"<html>"), "không phải ảnh"),
    ((200, {}, b""), "không trả nội dung"),
])
def test_tai_anh_url_tu_choi(m, dns, monkeypatch, tra_ve, khop):
    monkeypatch.setattr(d, "_mot_lan", lambda *a, **k: tra_ve)
    GraphGia(m, {})
    with pytest.raises(LoiNenTang, match=khop):
        d.tai_anh_url(m, "1001", "https://cdn.example.com/a.png")


def test_tai_video_url_kiem_dung_luong_roi_gui_file_url(m, dns, monkeypatch):
    dau = {"content-type": "video/mp4", "content-length": str(600 * 1024 * 1024)}
    monkeypatch.setattr(d, "_mot_lan", lambda url, ip, pt, *a, **k: (200, dict(dau), None))
    g = GraphGia(m, {("POST", "act_1001/advideos"): {"id": "555"}})
    with pytest.raises(LoiNenTang, match="500 MB"):
        d.tai_video_url(m, "1001", "https://cdn.example.com/v/clip%20tet.mp4")
    assert not g.lan
    dau["content-length"] = "1000"
    assert d.tai_video_url(m, "1001", "https://cdn.example.com/v/clip%20tet.mp4") == "555"
    p = g.lan[0]["params"]
    assert p["file_url"] == "https://cdn.example.com/v/clip%20tet.mp4"
    assert p["name"] == p["title"] and p["name"].startswith("clip tet.mp4 · ") and len(p["name"].split(" · ")[1]) == 6
    dau["content-type"] = "text/html"
    with pytest.raises(LoiNenTang, match="không phải video"):
        d.tai_video_url(m, "1001", "https://cdn.example.com/v.mp4")


def test_tai_video_url_head_bi_cam_thi_hoi_range(m, dns, monkeypatch):
    goi = []

    def mot_lan(url, ip, pt, toi_da, doc_than, them_dau=None):
        goi.append((pt, them_dau))
        return (405, {}, None) if pt == "HEAD" else (206, {"content-range": "bytes 0-0/700000000"}, None)

    monkeypatch.setattr(d, "_mot_lan", mot_lan)
    GraphGia(m, {})
    with pytest.raises(LoiNenTang, match="500 MB"):
        d.tai_video_url(m, "1001", "https://cdn.example.com/v.mp4")
    assert goi == [("HEAD", None), ("GET", {"Range": "bytes=0-0"})]


def test_tai_video_url_qua_gio_tim_lai_theo_ten(m, dns, monkeypatch):
    monkeypatch.setattr(d, "_mot_lan", lambda *a, **k: (200, {"content-type": "video/mp4"}, None))
    ten = {}

    def tao(lan):
        ten["v"] = lan["params"]["title"]
        raise LoiNenTang("mang", "Không kết nối được tới Meta (TimeoutError)")

    bay_gio = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%S+0000")
    ds = {"data": []}
    g = GraphGia(m, {("POST", "act_1001/advideos"): tao, ("GET", "act_1001/advideos"): lambda lan: ds})
    with pytest.raises(LoiNenTang, match="có thể đã được tạo") as e:
        d.tai_video_url(m, "1001", "https://cdn.example.com/v.mp4", ten="Tết")
    assert e.value.loai == "mang"
    ds["data"] = [{"id": "777", "title": "SẼ THAY", "created_time": bay_gio}]

    def tim(lan):
        return {"data": [{"id": "777", "title": ten["v"], "created_time": bay_gio},
                         {"id": "778", "title": "khác", "created_time": bay_gio}]}

    g.tuyen[("GET", "act_1001/advideos")] = tim
    assert d.tai_video_url(m, "1001", "https://cdn.example.com/v.mp4", ten="Tết") == "777"
    assert len(g.goi("POST")) == 2  # mỗi lần tải chỉ gửi một lần, không gửi lại


def test_trang_thai_video(m):
    tra = {}
    g = GraphGia(m, {("GET", "42"): lambda lan: tra["v"](lan)})
    tra["v"] = lambda lan: {"status": {"video_status": "ready"}, "thumbnails": {"data": [
        {"uri": "https://fbcdn/x?sig=1", "is_preferred": True}]}}
    kq = d.trang_thai_video(m, "42")
    assert kq["trang_thai"] == "san_sang" and kq["co_anh_bia"] is True and "fbcdn" not in json.dumps(kq)
    tra["v"] = lambda lan: {"status": {"video_status": "processing", "processing_progress": 37.4}}
    assert d.trang_thai_video(m, "42") | {} == {**d.trang_thai_video(m, "42"), "trang_thai": "dang_xu_ly",
                                                 "tien_do": 37}
    tra["v"] = lambda lan: {"status": {"video_status": "error", "processing_phase": {
        "status": "error", "errors": [{"message": "Bad codec see https://x.y/z"}]}}}
    kq = d.trang_thai_video(m, "42")
    assert kq["trang_thai"] == "loi" and kq["loi"] == "Bad codec see [url]"

    def thumb_bi_cam(lan):
        if "thumbnails" in lan["params"]["fields"]:
            raise m._loi_http(400, json.dumps({"error": {"code": 100, "message": "Tried accessing nonexisting field"}}))
        return {"status": {"video_status": "ready"}, "picture": "https://p"}

    tra["v"] = thumb_bi_cam
    assert d.trang_thai_video(m, "42")["co_anh_bia"] is True
    assert g.lan[-1]["params"]["fields"] == "status,picture"
    with pytest.raises(LoiNenTang):
        d.trang_thai_video(m, "abc")


# ============================================================ Trang


def _tuyen_ma_trang(tok="PAGETOK"):
    return {("GET", "me/accounts"): lambda lan: {"data": [{"id": "111", "access_token": tok}, {"id": "222",
                                                                                            "access_token": tok + "2"}]}}


def test_trang_danh_sach_gop_bm_khong_tra_ma_truy_cap(m):
    g = GraphGia(m, {
        ("GET", "me/accounts"): {"data": [{"id": "111", "name": "Shop", "tasks": ["MODERATE", "ANALYZE"],
                                           "followers_count": 10}]},
        ("GET", "me/businesses"): {"data": [{"id": "900", "name": "BM A"}]},
        ("GET", "900/owned_pages"): {"data": [{"id": "111", "name": "Shop"}]},
        ("GET", "900/client_pages"): {"data": [{"id": "333", "name": "Khách", "permitted_tasks":
                                                ["PROFILE_PLUS_MESSAGING", "LA"]}]},
    })
    kq = d.trang_danh_sach(m)
    assert [x["ma"] for x in kq] == ["333", "111"]
    shop = kq[1]
    assert shop["nguon"] == ["me_accounts", "owned_pages"] and shop["bm"] == "BM A" and shop["nguoi_theo_doi"] == 10
    assert shop["quyen"] == ["ANALYZE", "MODERATE"] and shop["kha_nang"]["binh_luan"] and not shop["kha_nang"]["tin_nhan"]
    assert kq[0]["quyen"] == ["MESSAGING"] and kq[0]["kha_nang"]["tin_nhan"]
    assert all("access_token" not in x["params"].get("fields", "") for x in g.lan)


def test_trang_danh_sach_khong_co_bm_van_chay(m):
    GraphGia(m, {("GET", "me/accounts"): {"data": [{"id": "111", "name": "Shop"}]},
                 ("GET", "me/businesses"): loi(m, 200, "missing business_management")})
    assert [x["ma"] for x in d.trang_danh_sach(m)] == ["111"]


def test_bai_cua_trang_dung_ma_trang_va_bo_bai_trang_khac(m):
    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111/published_posts"): {"data": [
        {"id": "111_1", "message": "x" * 600, "attachments": {"data": [{"media_type": "photo"}]},
         "reactions": {"summary": {"total_count": 5}}, "comments": {"summary": {"total_count": 2}},
         "shares": {"count": 1}},
        {"id": "999_2", "message": "lạ"}]}})
    kq = d.bai_cua_trang(m, "111", 500)
    assert [b["ma_bai"] for b in kq] == ["111_1"] and kq[0]["bi_cat"] and len(kq[0]["noi_dung"]) == 501
    assert kq[0]["dem"] == {"cam_xuc": 5, "binh_luan": 2, "chia_se": 1} and kq[0]["loai_media"] == "photo"
    lan = g.goi(path="111/published_posts")[0]
    assert lan["token"] == "PAGETOK" and lan["params"]["limit"] == "100"
    assert "PAGETOK" not in json.dumps(kq)
    d.bai_cua_trang(m, "111")
    assert len(g.goi(path="me/accounts")) == 1  # mã Trang giữ trong bộ nhớ
    with pytest.raises(LoiNenTang):
        d.bai_cua_trang(m, "abc")


def test_ma_trang_bi_tu_choi_lay_lai_mot_lan_roi_bao_loi_quyen(m):
    lan_nap = {"n": 0}

    def me(lan):
        lan_nap["n"] += 1
        return {"data": [{"id": "111", "access_token": f"TOK{lan_nap['n']}"}]}

    def bai(lan):
        if lan["token"] == "TOK1" or lan_nap["n"] >= 3:
            raise m._loi_http(400, json.dumps({"error": {"code": 190, "message": f"bad {lan['token']}"}}))
        return {"data": []}

    g = GraphGia(m, {("GET", "me/accounts"): me, ("GET", "111/published_posts"): bai})
    assert d.bai_cua_trang(m, "111") == [] and lan_nap["n"] == 2
    d._ma_trang_lru.clear()
    with pytest.raises(LoiNenTang) as e:
        d.bai_cua_trang(m, "111")
    assert e.value.loai == "tu_choi" and "TOK" not in str(e.value)  # không phải "kết nối chết", không lộ mã Trang
    g.tuyen[("GET", "me/accounts")] = loi(m, 190, "user token expired")
    d._ma_trang_lru.clear()
    with pytest.raises(LoiNenTang) as e:
        d.bai_cua_trang(m, "111")
    assert e.value.loai == "xac_thuc"  # mã người dùng chết thì đúng là kết nối hỏng


def test_khong_co_vai_tro_tren_trang(m):
    GraphGia(m, {("GET", "me/accounts"): {"data": []}, ("GET", "555"): {"id": "555"}})
    with pytest.raises(LoiNenTang, match="vai trò"):
        d.bai_cua_trang(m, "555")


def test_loi_quyen_trang_noi_dung_quyen_can(m):
    GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111/insights"): loi(m, 10, "(#10) Requires read_insights")})
    with pytest.raises(LoiNenTang, match="ANALYZE"):
        d.chi_so_trang(m, "111", date(2026, 12, 1), date(2026, 12, 2))


def test_mot_bai(m):
    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111_5"): {
        "id": "111_5", "message": "Nội dung", "call_to_action": {"type": "SHOP_NOW", "value": {"link": "https://s"}},
        "attachments": {"data": [{"media_type": "album", "title": "T", "subattachments": {"data": [
            {"media_type": "photo", "media": {"image": {"src": "https://img"}}}]}}]},
        "scheduled_publish_time": 1767225600}, ("GET", "111_6"): {"id": "111_7"}})
    with pytest.raises(LoiNenTang):
        d.mot_bai(m, "111")
    assert not g.lan
    kq = d.mot_bai(m, "111_5")
    assert kq["nut"] == {"loai": "SHOP_NOW", "lien_ket": "https://s"} and kq["noi_dung"] == "Nội dung"
    assert kq["dinh_kem"][0]["con"][0]["anh"] == "https://img" and kq["hen_dang"].startswith("2026-01-01")
    with pytest.raises(LoiNenTang) as e:
        d.mot_bai(m, "111_6")
    assert e.value.loai == "khong_tim_thay"


def test_chi_so_bai_chi_so_hong_thu_tung_cai(m):
    def ins(lan):
        ms = lan["params"]["metric"].split(",")
        assert lan["params"]["period"] == "lifetime"
        if "post_video_length" in ms:
            raise m._loi_http(400, json.dumps({"error": {"code": 100, "message":
                                                         "(#100) post_video_length is not a valid insights metric"}}))
        return {"data": [{"name": x, "period": "lifetime", "values": [{"value": 3}]} for x in ms] +
                [{"name": ms[0], "period": "day", "values": [{"value": 99}]}]}

    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111_5/insights"): ins})
    kq = d.chi_so_bai(m, "111_5")
    assert kq["chi_so_khong_dung"] == ["post_video_length"]
    assert kq["chi_so"]["post_clicks"] == 3 and kq["chi_so"]["post_media_view"] == 3  # lifetime thắng day
    assert len(g.goi(path="111_5/insights")) == 1 + len(d._CHI_SO_BAI)


def test_chi_so_trang_ngay_la_tong_cong_va_chia_khuc(m, monkeypatch):
    monkeypatch.setattr(d, "_bay_gio", lambda: datetime(2026, 12, 21, 12, tzinfo=timezone.utc))

    def ins(lan):
        return {"data": [
            {"name": "page_media_view", "values": [{"value": 10, "end_time": "2026-12-02T08:00:00+0000"},
                                                   {"value": 5, "end_time": "2026-12-03T08:00:00+0000"}]},
            {"name": "page_follows", "values": [{"value": 300, "end_time": "2026-12-03T08:00:00+0000"}]}]}

    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111/insights"): ins})
    kq = d.chi_so_trang(m, "111", date(2026, 12, 1), date(2026, 12, 2))
    p = g.goi(path="111/insights")[0]["params"]
    assert p["period"] == "day" and p["since"] == "2026-12-01" and p["until"] == "2026-12-03"
    assert kq["dong"] == [{"ngay": "2026-12-01", "page_media_view": 10},
                          {"ngay": "2026-12-02", "page_media_view": 5, "page_follows": 300}]
    assert kq["tong"] == {"page_media_view": 15}  # số người theo dõi không cộng
    d.chi_so_trang(m, "111", date(2026, 6, 1), date(2026, 12, 31))
    khuc = [(x["params"]["since"], x["params"]["until"]) for x in g.goi(path="111/insights")[1:]]
    assert khuc == [("2026-06-01", "2026-08-30"), ("2026-08-30", "2026-11-28"), ("2026-11-28", "2026-12-22")]
    with pytest.raises(LoiNenTang, match="2 năm"):
        d.chi_so_trang(m, "111", date(2024, 1, 1), date(2024, 2, 1))


def test_ngay_la_mua_he_mua_dong():
    assert d._ngay_tu_end_time("2026-09-26T07:00:00+0000") == date(2026, 9, 25)
    assert d._ngay_tu_end_time("2026-12-02T08:00:00+0000") == date(2026, 12, 1)
    assert d._lech_la(datetime(2026, 3, 8, 9, 59, tzinfo=timezone.utc)) == -8
    assert d._lech_la(datetime(2026, 3, 8, 10, 0, tzinfo=timezone.utc)) == -7
    assert d._lech_la(datetime(2026, 11, 1, 9, 0, tzinfo=timezone.utc)) == -8


# ---- bình luận, tin nhắn: ẩn danh + che


def test_nhan_khach_on_dinh_va_khong_lo_ma():
    a = d.nhan_khach("77001", "111", "111_5")
    assert a.startswith("Khách #") and len(a) == 15 and "77001" not in a
    assert d.nhan_khach("77001", "111", "111_5") == a
    assert d.nhan_khach("77002", "111", "111_5") != a and d.nhan_khach("77001", "111", "111_6") != a
    assert d.nhan_khach("111", "111", "111_5") == "Trang" and d.nhan_khach(None, "111", "111_5") == "Không rõ"


def test_che_the_theo_khoang_va_ten():
    text = "Lan ơi xem Shop Một nè, Minh Anh nữa"
    ra = d.che_binh_luan(text, [
        {"type": "user", "name": "Nguyễn Thị Lan", "offset": 0, "length": 3},
        {"type": "page", "name": "Shop Một", "offset": 11, "length": 8},
        {"type": "user", "name": "Minh Anh", "offset": None, "length": None}])
    assert ra == "@Khách ơi xem Shop Một nè, @Khách nữa"
    # Meta đếm theo UTF-16: "Hùng" bắt đầu ở 5 khi có 2 emoji phía trước
    assert "Hùng" not in d.che_binh_luan("😀😀 Hùng ơi", [{"type": "user", "name": "Hùng", "offset": 5, "length": 4}])
    assert d.che_binh_luan(None, []) is None


def test_che_sdt_email_nhieu_dang():
    text = " | ".join(["0912 345 678", "+84 912.345.679", "(+84) 912345670", "0912 - 345 - 671", "0084912345672",
                       "0912  345  673", "mail b.tran@gmail.com", "mã đơn 123456, giá 350000"])
    ra = d.che_lien_he(text)
    assert ra.count("[số điện thoại]") == 6 and "[email]" in ra and "gmail" not in ra
    assert "123456" in ra and "350000" in ra
    for c in ("0912\u200b345678", "０９１２３４５６７８", "0912/345/678", "0912_345_678", "0912 * 345 * 678",
              "+1 415 555 0101", "+65 8123 4567"):
        assert d.che_lien_he(c) == "[số điện thoại]", c
    assert d.che_lien_he("abc @ gmail . com") == "[email]" and d.che_lien_he("abc(at)gmail(dot)com") == "[email]"
    assert d.che_lien_he("abc@gmail") == "[email]"
    assert d.che_lien_he("chị @Lan ơi, size 38, giá 350000") == "chị @Lan ơi, size 38, giá 350000"
    assert d.che_lien_he("ok\U000e0041\U000e0042") == "ok"
    assert d.che_lien_he("gọi em 0912 34", xem_truoc_bi_cat=True) == "gọi em [số điện thoại]"


def test_binh_luan_an_danh_che_truoc_roi_cat(m):
    dem = "a" * (d._CHU_BINH_LUAN - 6)
    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111_5/comments"): {
        "data": [
            {"id": "111_5_1", "message": f"{dem} 0912 345 678 b.tran@gmail.com", "from": {"id": "77001",
                                                                                         "name": "Nguyễn Văn A"},
             "like_count": 2, "comment_count": 1},
            {"id": "5_2", "message": "Shop trả lời", "from": {"id": "111"}, "parent": {"id": "111_5_1"}},
            {"id": "khong-hop-le", "message": "x"}],
        "summary": {"total_count": 3, "order": "reverse_chronological"}}})
    kq = d.binh_luan(m, "111_5", 500)
    p = g.goi(path="111_5/comments")[0]["params"]
    assert p["limit"] == "100" and "from{id}" in p["fields"] and "name" not in p["fields"].split("from{id}")[0]
    assert "message_tags{name,type,offset,length}" in p["fields"] and g.goi(path="111_5/comments")[0]["token"] == "PAGETOK"
    a, b = kq["binh_luan"]
    assert a["tac_gia"].startswith("Khách #") and b["tac_gia"] == "Trang" and b["ma_cha"] == "111_5_1"
    assert a["bi_cat"] and len(a["noi_dung"]) == d._CHU_BINH_LUAN + 1
    assert "091" not in a["noi_dung"] and "gmai" not in a["noi_dung"]
    s = json.dumps(kq, ensure_ascii=False)
    assert "77001" not in s and "Nguyễn Văn A" not in s
    assert kq["tong_so"] == 3 and kq["bo_qua"] == 1
    with pytest.raises(LoiNenTang):
        d.binh_luan(m, "222_5x")


def test_binh_luan_khong_co_ma_la_thieu_quyen(m):
    GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111_5/comments"): {"data": [{"message": "x"}]},
                 ("GET", "111_6/comments"): {"data": []}})
    with pytest.raises(LoiNenTang, match="MODERATE"):
        d.binh_luan(m, "111_5")
    assert d.binh_luan(m, "111_6")["binh_luan"] == []


def test_hoi_thoai_an_danh_va_che_tin_cuoi(m):
    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "111/conversations"): {"data": [
        {"id": "t_abc", "snippet": "gọi em 0912 34", "message_count": 4, "unread_count": 1,
         "participants": {"data": [{"id": "111", "name": "Shop"},
                                   {"id": "9001", "name": "Trần B", "email": "9001@facebook.com"}]}},
        {"id": "sai", "snippet": "x"}]}})
    kq = d.hoi_thoai(m, "111", 999)
    assert g.goi(path="111/conversations")[0]["params"]["platform"] == "messenger"
    assert g.goi(path="111/conversations")[0]["params"]["limit"] == "50"
    assert len(kq) == 1 and kq[0]["khach"] == d.nhan_khach("9001", "111", "111")
    assert kq[0]["tin_cuoi"] == "gọi em [số điện thoại]"
    s = json.dumps(kq, ensure_ascii=False)
    assert "Trần B" not in s and "9001" not in s and "facebook.com" not in s


def test_tin_trong_hoi_thoai(m):
    tin = {"id": "t_abc", "participants": {"data": [{"id": "111"}, {"id": "9001", "name": "Trần B"}]},
           "messages": {"data": [
               {"id": "m1", "from": {"id": "9001", "name": "Trần B"}, "message": "số em 0912345678",
                "attachments": {"data": [{"mime_type": "image/jpeg", "image_data": {"url": "https://x"}}]}},
               {"id": "m2", "from": {"id": "111"}, "message": "Dạ"}]}}
    g = GraphGia(m, {**_tuyen_ma_trang(), ("GET", "t_abc"): lambda lan: tin if lan["token"] == "PAGETOK" else
                     {"id": "t_abc", "participants": {"data": [{"id": "222"}]}},
                     ("GET", "t_khac"): {"id": "t_khac", "participants": {"data": [{"id": "999"}]}}})
    kq = d.tin_trong_hoi_thoai(m, "t_abc", 50, trang="111")
    assert "messages.limit(20)" in g.goi(path="t_abc")[0]["params"]["fields"]
    a, b = kq["tin"]
    assert a["nguoi_gui"].startswith("Khách #") and a["noi_dung"] == "số em [số điện thoại]"
    assert a["dinh_kem"] == ["image/jpeg"] and b["nguoi_gui"] == "Trang" and b["tu_trang"]
    assert "Trần B" not in json.dumps(kq, ensure_ascii=False) and "https://x" not in json.dumps(kq)
    with pytest.raises(LoiNenTang) as e:
        d.tin_trong_hoi_thoai(m, "t_khac", trang="111")
    assert e.value.loai == "khong_tim_thay"
    n = len(g.lan)
    with pytest.raises(LoiNenTang):
        d.tin_trong_hoi_thoai(m, "khong-dung-dang")
    assert len(g.lan) == n
    # không truyền Trang: thử lần lượt các Trang của mã truy cập
    d._ma_trang_lru.clear()
    assert d.tin_trong_hoi_thoai(m, "t_abc")["trang"] == "111"
