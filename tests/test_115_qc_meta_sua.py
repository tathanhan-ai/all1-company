"""Sửa đối tượng Meta (meta_sua): bật/tắt nhiều, lưu trữ, xoá, sửa trường, sao chép. Không gọi mạng thật."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone

import pytest

from ai_office.quang_cao.nen_tang import meta_sua
from ai_office.quang_cao.nen_tang.chung import LoiNenTang
from ai_office.quang_cao.nen_tang.meta import Meta


class Gia:
    """Thay `_goi` của Meta: ghi lại lệnh, trả lời theo tuyến (phương thức, đường dẫn hoặc regex)."""

    def __init__(self, tuyen: list) -> None:
        self.tuyen = tuyen
        self.goi: list[tuple[str, str, dict]] = []

    def __call__(self, method, duong, tham_so=None, *, url=None):
        self.goi.append((method, duong, dict(tham_so or {})))
        for mth, mau, xu_ly in self.tuyen:
            if mth == method and (duong == mau if isinstance(mau, str) else re.fullmatch(mau, duong)):
                kq = xu_ly(duong, tham_so or {}) if callable(xu_ly) else xu_ly
                if isinstance(kq, Exception):
                    raise kq
                return kq
        raise LoiNenTang("khong_tim_thay", f"Meta báo lỗi 100: Object {duong} does not exist")

    def post(self, duong: str | None = None) -> list[tuple[str, str, dict]]:
        return [g for g in self.goi if g[0] == "POST" and (duong is None or g[1] == duong)]


def _meta(tuyen: list) -> tuple[Meta, Gia]:
    m = Meta("tok", goc="http://127.0.0.1:9")
    g = Gia(tuyen)
    m._goi = g  # type: ignore[method-assign]
    return m, g


def _mang() -> LoiNenTang:
    return LoiNenTang("mang", "Meta báo lỗi 2: Service temporarily unavailable")


def _bay_gio() -> str:
    return datetime.now(timezone.utc).isoformat()


# ---------------- bật / tắt nhiều ----------------
def _tt(ma, status, eff=None, name=None):
    return ("GET", ma, {"id": ma, "name": name or f"Đối tượng {ma}", "status": status, "effective_status": eff or status})


def test_status_many_skips_already_target_and_reports_each_id():
    m, g = _meta([_tt("1", "PAUSED"), _tt("2", "ACTIVE"), _tt("3", "PAUSED"), ("POST", re.compile(r"\d+"), {"success": True})])
    kq = meta_sua.dat_trang_thai_nhieu(m, ["1", "2", "3", "1"], True)
    assert kq == {"1": "xong", "2": "xong", "3": "xong"}
    assert [(p[1], p[2]) for p in g.post()] == [("1", {"status": "ACTIVE"}), ("3", {"status": "ACTIVE"})]


def test_status_many_one_failure_does_not_stop_others():
    m, g = _meta([
        _tt("1", "ACTIVE"), _tt("3", "ACTIVE"), _tt("4", "DELETED"), _tt("5", "ARCHIVED"), _tt("6", "ACTIVE"),
        ("POST", "1", LoiNenTang("tu_choi", "Meta báo lỗi 200: không đủ quyền")),
        ("POST", "3", _mang()),
        ("POST", "6", {"success": True}),
    ])
    kq = meta_sua.dat_trang_thai_nhieu(m, ["1", "2", "3", "4", "5", "6", "abc"], False)
    assert kq["1"].startswith("Không đổi được") and "200" in kq["1"]
    assert "Không tìm thấy" in kq["2"]
    assert kq["3"].startswith("Không rõ")
    assert "xoá" in kq["4"]
    assert "lưu trữ" in kq["5"]
    assert kq["6"] == "xong"
    assert "chữ số" in kq["abc"]
    assert {p[1] for p in g.post()} == {"1", "3", "6"}  # đã xoá / lưu trữ không gửi lệnh ghi


def test_status_many_throttled_read_writes_nothing():
    m, g = _meta([_tt("1", "PAUSED"), ("GET", "2", LoiNenTang("gioi_han", "Meta báo lỗi 17: quá nhiều lệnh")),
                  _tt("3", "PAUSED")])
    kq = meta_sua.dat_trang_thai_nhieu(m, ["1", "2", "3"], True)
    assert g.post() == []
    assert all(v.startswith("Chưa đổi") for v in kq.values())


def test_status_many_limits():
    m, g = _meta([])
    with pytest.raises(ValueError, match="50"):
        meta_sua.dat_trang_thai_nhieu(m, [str(i) for i in range(1, 52)], True)
    with pytest.raises(ValueError):
        meta_sua.dat_trang_thai_nhieu(m, ["  ", ""], True)
    assert g.goi == []


# ---------------- lưu trữ, xoá ----------------
def test_archive_and_delete():
    m, g = _meta([_tt("1", "ACTIVE"), _tt("2", "ARCHIVED"), _tt("3", "DELETED"), _tt("4", "PAUSED"),
                  ("POST", re.compile(r"\d+"), {"success": True})])
    meta_sua.luu_tru(m, "1")
    meta_sua.luu_tru(m, "2")  # đã lưu trữ: bỏ qua
    with pytest.raises(LoiNenTang):
        meta_sua.luu_tru(m, "3")
    meta_sua.xoa(m, "4")
    meta_sua.xoa(m, "3")  # đã xoá: bỏ qua
    assert [(p[1], p[2]) for p in g.post()] == [("1", {"status": "ARCHIVED"}), ("4", {"status": "DELETED"})]
    with pytest.raises(ValueError):
        meta_sua.xoa(m, "../me")


# ---------------- sửa trường ----------------
_TUONG_LAI = "2030-01-01T00:00:00+07:00"
_TUONG_LAI_2 = "2030-02-01T08:00:00+07:00"


def _nhom(**them):
    return {"id": "2001", "name": "Nhóm cũ", "status": "ACTIVE", "effective_status": "ACTIVE",
            "start_time": "2020-01-01T00:00:00+0700", "end_time": None, "daily_budget": "100000",
            "bid_amount": "500", "campaign": {"id": "3001"}, **them}


def test_update_adset_name_end_time_and_money_in_minor_units():
    m, g = _meta([("GET", "2001", _nhom()), ("POST", "2001", {"success": True})])
    meta_sua.sua_truong(m, "2001", "nhom", {"ten": "  Nhóm mới ", "end_time": _TUONG_LAI, "bid_amount": 1250,
                                             "daily_budget": 2000}, "USD")
    assert g.post()[0][2] == {"name": "Nhóm mới", "end_time": _TUONG_LAI, "bid_amount": "1250", "daily_budget": "2000"}
    fields = g.goi[0][2]["fields"]
    assert "start_time" in fields and "end_time" in fields and "stop_time" not in fields


def test_update_vnd_budget_not_multiplied():
    m, g = _meta([("GET", "2001", _nhom()), ("POST", "2001", {"success": True})])
    meta_sua.sua_truong(m, "2001", "nhom", {"daily_budget": 300000}, "VND")
    assert g.post()[0][2] == {"daily_budget": "300000"}


def test_update_ad_only_name_and_never_reads_schedule():
    m, g = _meta([("GET", "11", {"id": "11", "name": "QC", "status": "ACTIVE"}), ("POST", "11", {"success": True})])
    meta_sua.sua_truong(m, "11", "quang_cao", {"name": "QC mới"}, "VND")
    assert "start_time" not in g.goi[0][2]["fields"] and "end_time" not in g.goi[0][2]["fields"]
    assert g.post()[0][2] == {"name": "QC mới"}
    for truong in ("start_time", "end_time", "bid_amount", "daily_budget", "lifetime_budget"):
        with pytest.raises(ValueError):
            meta_sua.sua_truong(m, "11", "quang_cao", {truong: _TUONG_LAI if "time" in truong else 100}, "VND")
    assert len(g.goi) == 2  # các lần bị từ chối không gọi Meta


def test_update_campaign_rules():
    cd = {"id": "3001", "name": "CD", "status": "ACTIVE", "start_time": "2020-01-01T00:00:00+0700",
          "stop_time": None, "daily_budget": "500000"}
    m, g = _meta([("GET", "3001", cd), ("POST", "3001", {"success": True})])
    with pytest.raises(ValueError, match="chỉ đọc"):
        meta_sua.sua_truong(m, "3001", "chien_dich", {"start_time": _TUONG_LAI}, "VND")
    with pytest.raises(ValueError, match="nhóm"):
        meta_sua.sua_truong(m, "3001", "chien_dich", {"bid_amount": 100}, "VND")
    assert g.goi == []
    meta_sua.sua_truong(m, "3001", "chien_dich", {"end_time": _TUONG_LAI}, "VND")
    assert g.post()[0][2] == {"stop_time": _TUONG_LAI}  # giờ kết thúc chiến dịch là stop_time
    assert "stop_time" in g.goi[0][2]["fields"]


def test_update_validation_before_any_call():
    m, g = _meta([])
    with pytest.raises(ValueError, match="múi giờ"):
        meta_sua.sua_truong(m, "2001", "nhom", {"end_time": "2030-01-01T00:00:00"}, "VND")
    with pytest.raises(ValueError):
        meta_sua.sua_truong(m, "2001", "nhom", {"name": ""}, "VND")
    with pytest.raises(ValueError):
        meta_sua.sua_truong(m, "2001", "nhom", {"daily_budget": 0}, "VND")
    with pytest.raises(ValueError):
        meta_sua.sua_truong(m, "2001", "nhom", {"final_url": "https://x"}, "VND")
    with pytest.raises(ValueError):
        meta_sua.sua_truong(m, "2001", "nhom", {"daily_budget": 1, "lifetime_budget": 1}, "VND")
    assert g.goi == []


def test_update_start_time_rules():
    # nhóm đã bắt đầu: không đổi start_time; cùng thời điểm khác múi giờ thì không phải thay đổi
    m, g = _meta([("GET", "2001", _nhom()), ("POST", "2001", {"success": True})])
    with pytest.raises(ValueError, match="bắt đầu"):
        meta_sua.sua_truong(m, "2001", "nhom", {"start_time": _TUONG_LAI}, "VND")
    meta_sua.sua_truong(m, "2001", "nhom", {"start_time": "2019-12-31T17:00:00Z"}, "VND")
    assert g.post() == []
    # nhóm chưa bắt đầu: gửi start_time
    m, g = _meta([("GET", "2001", _nhom(start_time="2030-01-10T00:00:00+0700")), ("POST", "2001", {"success": True})])
    meta_sua.sua_truong(m, "2001", "nhom", {"start_time": _TUONG_LAI_2}, "VND")
    assert g.post()[0][2] == {"start_time": _TUONG_LAI_2}
    with pytest.raises(ValueError, match="sau thời gian bắt đầu"):
        meta_sua.sua_truong(m, "2001", "nhom", {"start_time": _TUONG_LAI_2, "end_time": _TUONG_LAI}, "VND")
    with pytest.raises(ValueError, match="tương lai"):
        meta_sua.sua_truong(m, "2001", "nhom", {"end_time": "2021-01-01T00:00:00+07:00"}, "VND")


def test_update_budget_cbo_abo_and_type_switch():
    m, _ = _meta([("GET", "2001", _nhom(campaign={"id": "3001", "daily_budget": "900000"}))])
    with pytest.raises(ValueError, match="chiến dịch"):
        meta_sua.sua_truong(m, "2001", "nhom", {"daily_budget": 1000}, "VND")
    m, _ = _meta([("GET", "3001", {"id": "3001", "name": "CD", "status": "ACTIVE"})])
    with pytest.raises(ValueError, match="từng nhóm"):
        meta_sua.sua_truong(m, "3001", "chien_dich", {"daily_budget": 1000}, "VND")
    m, g = _meta([("GET", "2001", _nhom())])
    with pytest.raises(ValueError, match="loại ngân sách"):
        meta_sua.sua_truong(m, "2001", "nhom", {"lifetime_budget": 1000}, "VND")
    assert g.post() == []


# ---------------- sao chép ----------------
CD = {"id": "3001", "name": "Camp", "account_id": "1001", "objective": "OUTCOME_SALES", "daily_budget": "2000000"}
NHOMS = [{"id": "2001", "name": "A (2 ads)", "status": "ACTIVE"},
         {"id": "2002", "name": "B (5 ads)", "status": "ACTIVE"},
         {"id": "2003", "name": "C (fails)", "status": "PAUSED"}]
QCS = ([{"id": i, "name": f"ad {i}", "adset_id": "2001"} for i in ("11", "12")]
       + [{"id": i, "name": f"ad {i}", "adset_id": "2002"} for i in ("21", "22", "23", "24", "25")]
       + [{"id": "31", "name": "ad 31", "adset_id": "2003"}])


def _sao_qc(duong, _p):
    return {"copied_ad_id": f"99{duong[:2]}"}


def _the_gioi(de: list | None = None) -> list:
    goc = [
        ("GET", "3001", CD),
        ("GET", "3001/adsets", {"data": NHOMS}),
        ("GET", "3001/ads", {"data": QCS}),
        ("POST", "3001/copies", {"copied_campaign_id": "9001", "ad_object_ids": []}),
        ("POST", "2001/copies", {"copied_adset_id": "9101", "ad_object_ids": [
            {"ad_object_type": "ad_set", "source_id": "2001", "copied_id": "9101"},
            {"ad_object_type": "ad", "source_id": "11", "copied_id": "9911"},
            {"ad_object_type": "ad", "source_id": "12", "copied_id": "9912"}]}),
        ("POST", "2002/copies", {"copied_adset_id": "9102"}),
        ("POST", "2003/copies", LoiNenTang("tu_choi", "Sở thích đã ngừng hỗ trợ")),
        ("POST", "23/copies", LoiNenTang("tu_choi", "Creative không hợp lệ")),
        ("POST", re.compile(r"2[1-5]/copies"), _sao_qc),
    ]
    de = de or []
    khoa = {(t[0], t[1].pattern if hasattr(t[1], "pattern") else t[1]) for t in de}
    return de + [t for t in goc if (t[0], t[1].pattern if hasattr(t[1], "pattern") else t[1]) not in khoa]


def test_copy_campaign_deep_strategy_paused_and_partial_failures():
    m, g = _meta(_the_gioi())
    kq = meta_sua.sao_chep(m, "act_1001", "3001", "chien_dich", sau={"deep": True, "hau_to": " - Bản sao"})
    posts = g.post()
    assert posts and all(p[2]["status_option"] == "PAUSED" for p in posts)
    cd = g.post("3001/copies")[0][2]
    assert cd["deep_copy"] == "false"
    assert json.loads(cd["rename_options"]) == {"rename_strategy": "ONLY_TOP_LEVEL_RENAME", "rename_suffix": " - Bản sao"}
    a = g.post("2001/copies")[0][2]
    assert a["campaign_id"] == "9001" and a["deep_copy"] == "true"  # 2 quảng cáo <= 3: sao sâu một lệnh
    assert json.loads(a["rename_options"]) == {"rename_strategy": "NO_RENAME"}
    b = g.post("2002/copies")[0][2]
    assert b["campaign_id"] == "9001" and b["deep_copy"] == "false"  # 5 quảng cáo: sao nhóm rồi từng quảng cáo
    qc_posts = [p for p in posts if re.fullmatch(r"2[1-5]/copies", p[1])]
    assert len(qc_posts) == 5 and all(p[2]["adset_id"] == "9102" for p in qc_posts)
    assert not g.post("31/copies")  # nhóm C lỗi: bỏ qua quảng cáo của nó
    assert kq["ma_moi"] == "9001"
    assert kq["doi_chieu"] == {"3001": "9001", "2001": "9101", "11": "9911", "12": "9912", "2002": "9102",
                               "21": "9921", "22": "9922", "24": "9924", "25": "9925"}
    assert kq["loi"]["23"] == "Creative không hợp lệ"
    assert kq["loi"]["2003"] == "Sở thích đã ngừng hỗ trợ"
    assert "31" in kq["loi"]
    assert "3 lỗi" in kq["canh_bao"][0] and any("TẠM DỪNG" in c for c in kq["canh_bao"])


def test_copy_campaign_shallow_only_campaign():
    m, g = _meta(_the_gioi())
    kq = meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={})
    assert [p[1] for p in g.post()] == ["3001/copies"]
    assert "rename_options" not in g.post()[0][2]
    assert kq["doi_chieu"] == {"3001": "9001"} and kq["ma_moi"] == "9001"


def test_copy_refuses_more_than_50_ads():
    nhieu = [{"id": str(500 + i), "adset_id": "2001"} for i in range(51)]
    m, g = _meta([("GET", "3001", CD), ("GET", "3001/adsets", {"data": [NHOMS[0]]}), ("GET", "3001/ads", {"data": nhieu})])
    with pytest.raises(ValueError, match="50"):
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"deep": True})
    assert g.post() == []


def test_copy_options_validated():
    m, g = _meta(_the_gioi())
    with pytest.raises(ValueError):
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"cha_moi": "3002"})
    with pytest.raises(ValueError):
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"la": 1})
    with pytest.raises(ValueError):
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"tien_to": "x" * 51})
    with pytest.raises(ValueError):
        meta_sua.sao_chep(m, "1001", "3001", "tu_khoa", sau={})
    assert g.goi == []


def test_copy_adset_native_deep_with_prefix():
    m, g = _meta([
        ("GET", "2001", {"id": "2001", "name": "A", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000"}),
        ("GET", "2001/ads", {"data": QCS[:2]}),
        ("GET", "3001/adsets", {"data": [{"id": "2001", "name": "A"}]}),
        _the_gioi()[4],
    ])
    kq = meta_sua.sao_chep(m, "1001", "2001", "nhom", sau={"deep": True, "tien_to": "[Copy] "})
    p = g.post()[0][2]
    assert p["campaign_id"] == "3001" and p["deep_copy"] == "true" and p["status_option"] == "PAUSED"
    assert json.loads(p["rename_options"]) == {"rename_strategy": "ONLY_TOP_LEVEL_RENAME", "rename_prefix": "[Copy] "}
    assert kq["ma_moi"] == "9101" and kq["doi_chieu"] == {"2001": "9101", "11": "9911", "12": "9912"}


def test_copy_hef_warning():
    def nhom(targeting, cats):
        return {"id": "2001", "name": "A", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000",
                "targeting": targeting, "campaign": {"id": "3001", "special_ad_categories": cats}}
    ca = [({"custom_audiences": [{"id": "1"}]}, ["HOUSING"], True),
          ({"flexible_spec": [{"interests": [{"id": "2"}]}]}, ["FINANCIAL_PRODUCTS_SERVICES"], True),
          ({"custom_audiences": [{"id": "1"}], "targeting_automation": {"advantage_audience": 0}}, ["HOUSING"], False),
          ({"geo_locations": {"countries": ["VN"]}}, ["HOUSING"], False),
          ({"custom_audiences": [{"id": "1"}]}, [], False)]
    for targeting, cats, co in ca:
        m, _ = _meta([("GET", "2001", nhom(targeting, cats)), ("GET", "3001/adsets", {"data": []}),
                      ("POST", "2001/copies", {"copied_adset_id": "9101"})])
        kq = meta_sua.sao_chep(m, "1001", "2001", "nhom", sau={})
        assert any("advantage_audience" in c for c in kq["canh_bao"]) is co


def test_copy_ad_into_other_adset_and_other_account_refused():
    qc = {"id": "11", "name": "ad", "account_id": "1001", "campaign_id": "3001", "adset_id": "2001"}
    m, g = _meta([("GET", "11", qc), ("GET", "2002", {"id": "2002", "name": "B", "account_id": "1001", "campaign_id": "3001"}),
                  ("GET", "2002/ads", {"data": []}), ("POST", "11/copies", {"copied_ad_id": "9911"})])
    kq = meta_sua.sao_chep(m, "1001", "11", "quang_cao", sau={"cha_moi": "2002"})
    assert g.post()[0][2] == {"status_option": "PAUSED", "adset_id": "2002"}
    assert kq["ma_moi"] == "9911" and kq["doi_chieu"] == {"11": "9911"}
    m, g = _meta([("GET", "11", qc), ("GET", "7777", {"id": "7777", "name": "X", "account_id": "4242", "campaign_id": "1"})])
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "11", "quang_cao", sau={"cha_moi": "7777"})
    assert e.value.loai == "khong_tim_thay" and g.post() == []
    m, g = _meta([("GET", "11", qc)])
    with pytest.raises(LoiNenTang):
        meta_sua.sao_chep(m, "9999", "11", "quang_cao", sau={})
    assert g.post() == []


# ---------------- sao chép: kết quả không rõ ----------------
def test_uncertain_adset_found_in_new_campaign_is_used_not_resent():
    m, g = _meta(_the_gioi([
        ("POST", "2002/copies", _mang()),
        ("GET", "9001/adsets", {"data": [{"id": "9101", "name": "A (2 ads)", "created_time": _bay_gio()},
                                         {"id": "9102", "name": "B (5 ads)", "created_time": _bay_gio()}]}),
    ]))
    kq = meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"deep": True})
    assert len(g.post("2002/copies")) == 1
    assert kq["doi_chieu"]["2002"] == "9102" and kq["doi_chieu"]["21"] == "9921"
    assert any("mã 9102" in c and "không sao chép lại" in c for c in kq["canh_bao"])
    qc_posts = [p for p in g.post() if re.fullmatch(r"2[1-5]/copies", p[1])]
    assert len(qc_posts) == 5 and all(p[2]["adset_id"] == "9102" for p in qc_posts)


def test_uncertain_adset_not_found_other_branches_run_then_error_with_result():
    m, g = _meta(_the_gioi([
        ("POST", "2002/copies", _mang()),
        ("GET", "9001/adsets", {"data": [{"id": "9101", "name": "A (2 ads)", "created_time": _bay_gio()}]}),
    ]))
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"deep": True})
    loi = e.value
    assert loi.loai == "mang" and "KHÔNG sao chép lại" in str(loi) and "9001" in str(loi) and "2002" in str(loi)
    kq = loi.ket_qua
    assert sorted(kq["doi_chieu"].values()) == ["9001", "9101", "9911", "9912"]
    assert "2002" in kq["khong_ro"]
    assert not any(re.fullmatch(r"2[1-5]/copies", p[1]) for p in g.post())  # quảng cáo của B không sao
    assert g.post("2003/copies") and len(g.post("2002/copies")) == 1


def test_ad_answered_without_id_is_found_by_name_in_new_adset():
    def sao_qc(duong, p):
        return {"success": True} if duong == "22/copies" else _sao_qc(duong, p)
    m, g = _meta(_the_gioi([
        ("POST", re.compile(r"2[1-5]/copies"), sao_qc),
        ("GET", "9102/ads", {"data": [{"id": "9921", "name": "ad 21", "created_time": _bay_gio()},
                                      {"id": "9922", "name": "ad 22", "created_time": _bay_gio()}]}),
    ]))
    kq = meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"deep": True})
    assert kq["doi_chieu"]["22"] == "9922" and kq["doi_chieu"]["24"] == "9924"
    assert len(g.post("22/copies")) == 1


def test_same_name_as_earlier_copy_is_not_mistaken():
    cap_doi = ([{"id": "21", "name": "same", "adset_id": "2002"}, {"id": "22", "name": "same", "adset_id": "2002"}]
               + [{"id": i, "name": f"ad {i}", "adset_id": "2002"} for i in ("23", "24", "25")])

    def sao_qc(duong, p):
        return _mang() if duong == "22/copies" else _sao_qc(duong, p)
    m, _ = _meta(_the_gioi([
        ("GET", "3001/adsets", {"data": [NHOMS[1]]}),
        ("GET", "3001/ads", {"data": cap_doi}),
        ("POST", re.compile(r"2[1-5]/copies"), sao_qc),
        ("GET", "9102/ads", {"data": [{"id": "9921", "name": "same", "created_time": _bay_gio()}]}),
    ]))
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"deep": True})
    assert e.value.loai == "mang" and "22" in e.value.ket_qua["khong_ro"]


def test_native_deep_missing_ad_id_reads_new_adset_by_name():
    m, _ = _meta([
        ("GET", "2001", {"id": "2001", "name": "A", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000"}),
        ("GET", "2001/ads", {"data": QCS[:2]}),
        ("GET", "3001/adsets", {"data": [{"id": "2001", "name": "A", "created_time": _bay_gio()}]}),
        ("POST", "2001/copies", {"copied_adset_id": "9101",
                                 "ad_object_ids": [{"ad_object_type": "ad", "source_id": "11", "copied_id": "9911"}]}),
        ("GET", "9101/ads", {"data": [{"id": "9911", "name": "ad 11", "created_time": _bay_gio()},
                                      {"id": "9912", "name": "ad 12", "created_time": _bay_gio()}]}),
    ])
    kq = meta_sua.sao_chep(m, "1001", "2001", "nhom", sau={"deep": True})
    assert kq["doi_chieu"] == {"2001": "9101", "11": "9911", "12": "9912"}


def test_root_adset_uncertain_older_same_name_copy_not_mistaken():
    m, g = _meta([
        ("GET", "2001", {"id": "2001", "name": "A", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000"}),
        ("GET", "3001/adsets", {"data": [{"id": "2001", "name": "A", "created_time": _bay_gio()},
                                         {"id": "8888", "name": "[Copy] A", "created_time": _bay_gio()}]}),
        ("POST", "2001/copies", _mang()),
    ])
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "2001", "nhom", sau={"tien_to": "[Copy] "})
    assert e.value.loai == "mang" and "chiến dịch 3001" in str(e.value) and "KHÔNG sao chép lại" in str(e.value)
    assert len(g.post()) == 1


def test_root_adset_uncertain_but_new_copy_appears():
    da_gui = []

    def ds_nhom(_d, _p):
        return {"data": [{"id": "2001", "name": "A", "created_time": _bay_gio()}]
                + ([{"id": "9101", "name": "[Copy] A", "created_time": _bay_gio()}] if da_gui else [])}

    def gui(_d, _p):
        da_gui.append(1)
        return _mang()
    m, g = _meta([
        ("GET", "2001", {"id": "2001", "name": "A", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000"}),
        ("GET", "3001/adsets", ds_nhom),
        ("POST", "2001/copies", gui),
    ])
    kq = meta_sua.sao_chep(m, "1001", "2001", "nhom", sau={"tien_to": "[Copy] "})
    assert kq["ma_moi"] == "9101" and any("không sao chép lại" in c for c in kq["canh_bao"])
    assert len(g.post()) == 1


def test_failed_snapshot_cannot_resolve_uncertain_copy():
    m, _ = _meta([
        ("GET", "2001", {"id": "2001", "name": "A", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000"}),
        ("GET", "3001/adsets", LoiNenTang("mang", "mất mạng")),  # không chụp được danh sách trước
        ("POST", "2001/copies", _mang()),
    ])
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "2001", "nhom", sau={})
    assert e.value.loai == "mang"


def test_root_adset_definite_refusal():
    m, _ = _meta([
        ("GET", "2003", {"id": "2003", "name": "C", "account_id": "1001", "campaign_id": "3001", "daily_budget": "100000"}),
        ("GET", "3001/adsets", {"data": []}),
        ("POST", "2003/copies", LoiNenTang("tu_choi", "Sở thích đã ngừng hỗ trợ")),
    ])
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "2003", "nhom", sau={})
    assert e.value.loai == "tu_choi" and "Sở thích đã ngừng hỗ trợ" in str(e.value)


def test_root_ad_definite_keeps_error_and_uncertain_is_not_retried():
    qc = {"id": "11", "name": "ad", "account_id": "1001", "campaign_id": "3001", "adset_id": "2001"}
    co_ban = [("GET", "11", qc), ("GET", "2001/ads", {"data": [{"id": "11", "name": "ad", "created_time": _bay_gio()}]})]
    m, _ = _meta(co_ban + [("POST", "11/copies", LoiNenTang("xac_thuc", "Meta báo lỗi 190"))])
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "11", "quang_cao", sau={})
    assert e.value.loai == "xac_thuc"
    m, g = _meta(co_ban + [("POST", "11/copies", _mang())])
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "11", "quang_cao", sau={})
    assert e.value.loai == "mang" and len(g.post()) == 1


def test_root_campaign_uncertain_copies_no_branch():
    m, g = _meta(_the_gioi([("POST", "3001/copies", _mang())]))
    with pytest.raises(LoiNenTang) as e:
        meta_sua.sao_chep(m, "1001", "3001", "chien_dich", sau={"deep": True})
    assert e.value.loai == "mang" and "KHÔNG sao chép lại" in str(e.value)
    assert [p[1] for p in g.post()] == ["3001/copies"]
