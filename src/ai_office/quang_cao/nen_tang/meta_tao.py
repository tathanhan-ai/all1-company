"""Tạo chiến dịch / nhóm / quảng cáo Meta, đổi nhắm mục tiêu và nội dung quảng cáo đang có.

Hàm `kiem_*` chỉ kiểm tra và chuẩn hoá (không gọi mạng); sai thì ValueError kèm câu tiếng Việt.
Hàm `tao_*` / `doi_*` gọi Meta qua các hàm riêng của `Meta` (`_goi`, `_tao`).
Tiền luôn là int theo đơn vị nhỏ nhất ISO 4217; chỉ đổi sang đơn vị Meta (`_sang_meta`) lúc gửi.
Chiến dịch, nhóm, quảng cáo luôn tạo ở trạng thái TẠM DỪNG: bật chạy là việc riêng, qua lớp duyệt.
"""

from __future__ import annotations

import copy
import json
import re
import secrets
import urllib.parse
from datetime import datetime, timezone

from .chung import LoiNenTang
from .meta import Meta, _sang_meta

# ---- bảng giá trị Meta nhận ------------------------------------------------------------------------

MUC_TIEU = (
    "OUTCOME_AWARENESS", "OUTCOME_TRAFFIC", "OUTCOME_ENGAGEMENT",
    "OUTCOME_LEADS", "OUTCOME_APP_PROMOTION", "OUTCOME_SALES",
)
DANH_MUC_DAC_BIET = (
    "HOUSING", "EMPLOYMENT", "FINANCIAL_PRODUCTS_SERVICES", "ISSUES_ELECTIONS_POLITICS", "ONLINE_GAMBLING_AND_GAMING",
)
_THAP_NHAT = "LOWEST_COST_WITHOUT_CAP"
_ROAS = "LOWEST_COST_WITH_MIN_ROAS"
CHIEN_LUOC_GIA = (_THAP_NHAT, "LOWEST_COST_WITH_BID_CAP", "COST_CAP", _ROAS)
_CAN_GIA_THAU = ("LOWEST_COST_WITH_BID_CAP", "COST_CAP")

# Mục tiêu chiến dịch -> mục tiêu tối ưu của nhóm được phép.
MUC_TOI_UU: dict[str, tuple[str, ...]] = {
    "OUTCOME_AWARENESS": ("REACH", "IMPRESSIONS", "AD_RECALL_LIFT", "THRUPLAY"),
    "OUTCOME_TRAFFIC": ("LINK_CLICKS", "LANDING_PAGE_VIEWS"),
    "OUTCOME_ENGAGEMENT": ("POST_ENGAGEMENT", "THRUPLAY", "CONVERSATIONS", "PAGE_LIKES", "OFFSITE_CONVERSIONS"),
    "OUTCOME_LEADS": ("LEAD_GENERATION", "QUALITY_LEAD", "OFFSITE_CONVERSIONS", "CONVERSATIONS"),
    "OUTCOME_SALES": ("OFFSITE_CONVERSIONS", "VALUE", "CONVERSATIONS", "MESSAGING_PURCHASE_CONVERSION"),
    "OUTCOME_APP_PROMOTION": ("APP_INSTALLS",),
}
_MOI_MUC_TOI_UU = tuple(dict.fromkeys(g for ds in MUC_TOI_UU.values() for g in ds))
_TIM_KHACH = ("LEAD_GENERATION", "QUALITY_LEAD")
_MUA_QUA_TIN = "MESSAGING_PURCHASE_CONVERSION"
DICH_DEN = (
    "WEBSITE", "MESSENGER", "WHATSAPP", "INSTAGRAM_DIRECT", "PHONE_CALL", "ON_AD", "APP",
    "ON_POST", "ON_VIDEO", "ON_PAGE",
)
# Chiến dịch Tương tác: các mục tiêu này Meta chỉ nhận kèm đúng đích "trên quảng cáo".
_DICH_TUONG_TAC = {"POST_ENGAGEMENT": "ON_POST", "THRUPLAY": "ON_VIDEO", "PAGE_LIKES": "ON_PAGE",
                   "OFFSITE_CONVERSIONS": "WEBSITE"}
SU_KIEN = (
    "PURCHASE", "LEAD", "COMPLETE_REGISTRATION", "ADD_TO_CART", "INITIATED_CHECKOUT", "ADD_PAYMENT_INFO",
    "CONTENT_VIEW", "SEARCH", "CONTACT", "SUBSCRIBE", "START_TRIAL", "SUBMIT_APPLICATION", "SCHEDULE", "OTHER",
)
NUT = (
    "LEARN_MORE", "SHOP_NOW", "BUY_NOW", "ORDER_NOW", "SIGN_UP", "SUBSCRIBE", "CONTACT_US", "APPLY_NOW", "BOOK_NOW",
    "DOWNLOAD", "GET_OFFER", "GET_QUOTE", "WATCH_MORE", "SEE_MORE", "MESSAGE_PAGE", "WHATSAPP_MESSAGE",
    "INSTAGRAM_MESSAGE", "CALL_NOW", "INSTALL_MOBILE_APP", "NO_BUTTON", "SEE_DETAILS", "WATCH_LIVE_VIDEO",
)
# Đích nhắn tin -> (nút, app_destination, link mặc định của mẫu dạng link).
_NHAN_TIN: dict[str, tuple[str, str, str | None]] = {
    "MESSENGER": ("MESSAGE_PAGE", "MESSENGER", "https://fb.com/messenger_doc/"),
    "WHATSAPP": ("WHATSAPP_MESSAGE", "WHATSAPP", "https://api.whatsapp.com/send"),
    "INSTAGRAM_DIRECT": ("INSTAGRAM_MESSAGE", "INSTAGRAM_DIRECT", None),
}
_NUT_MO_APP = {"MESSAGE_PAGE": "MESSENGER", "WHATSAPP_MESSAGE": "WHATSAPP", "INSTAGRAM_MESSAGE": "INSTAGRAM_DIRECT"}
_NUT_KHONG_LINK = {"NO_BUTTON", "WATCH_LIVE_VIDEO", "MESSAGE_PAGE", "WHATSAPP_MESSAGE", "INSTAGRAM_MESSAGE", "CALL_NOW"}

TINH_NANG_AI = (
    "adapt_to_placement", "add_text_overlay", "creative_stickers", "description_automation", "enhance_cta",
    "image_animation", "image_background_gen", "image_brightness_and_contrast", "image_templates",
    "image_text_translation", "image_touchups", "image_uncrop", "inline_comment", "media_type_automation",
    "pac_relaxation", "product_extensions", "reveal_details_over_time", "text_optimizations", "text_translation",
    "translate_voiceover", "video_auto_crop", "video_filtering", "video_uncrop",
)
# Tính năng Advantage+ creative gửi OPT_OUT theo dạng mẫu, trừ khi chủ chọn bật.
_TAT_CHUNG = ("text_optimizations", "enhance_cta", "inline_comment", "add_text_overlay")
_TAT_THEO_DANG = {
    "link": (*_TAT_CHUNG, "description_automation", "adapt_to_placement", "image_touchups", "image_templates",
             "image_brightness_and_contrast", "image_uncrop", "image_animation", "image_background_gen"),
    "video": (*_TAT_CHUNG, "adapt_to_placement", "video_auto_crop", "video_filtering", "video_uncrop"),
    "existing_post": _TAT_CHUNG,
}

_EU = {"AT", "BE", "BG", "HR", "CY", "CZ", "DK", "EE", "FI", "FR", "DE", "GR", "HU", "IE", "IT", "LV", "LT", "LU",
       "MT", "NL", "PL", "PT", "RO", "SK", "SI", "ES", "SE"}

# ---- nhắm mục tiêu ---------------------------------------------------------------------------------

NEN_TANG = ("facebook", "instagram", "messenger", "audience_network")
VI_TRI: dict[str, tuple[str, ...]] = {
    "facebook_positions": ("feed", "right_hand_column", "marketplace", "story", "search", "instream_video",
                           "facebook_reels", "facebook_reels_overlay", "profile_feed", "notification"),
    "instagram_positions": ("stream", "story", "reels", "profile_feed", "ig_search", "profile_reels"),
    "messenger_positions": ("messenger_home", "sponsored_messages"),
}
# Vị trí Meta đã bỏ, vẫn còn trong targeting của nhóm cũ.
_DA_BO = {
    "facebook_positions": {"video_feeds"},
    "instagram_positions": {"explore", "explore_home"},
    "messenger_positions": {"story"},
}
_NEN_CUA = {"facebook_positions": "facebook", "instagram_positions": "instagram",
            "messenger_positions": "messenger", "audience_network_positions": "audience_network"}
_CAN_FEED = ("marketplace", "search", "profile_feed", "notification")
_KHOA_DIA_LY = ("countries", "regions", "cities", "custom_locations")
_KHOA_NHAM = {
    *_KHOA_DIA_LY, "geo_locations", "age_min", "age_max", "genders", "interests", "flexible_spec",
    "custom_audiences", "excluded_custom_audiences", "locales", "publisher_platforms", *VI_TRI,
    "device_platforms", "advantage_audience", "targeting_automation",
}

_SO = re.compile(r"^\d{1,30}$")
_BAI = re.compile(r"^\d{1,30}_\d{1,30}$")
_MA_ANH = re.compile(r"^[a-fA-F0-9]{32}$")


# ---- tiện ích kiểm tra -----------------------------------------------------------------------------

def _dict(v: object, ten: str) -> dict:
    if not isinstance(v, dict):
        raise ValueError(f"{ten} phải là đối tượng (dict)")
    return v


def _khong_la(c: dict, cho_phep: set[str] | frozenset[str], ten: str) -> None:
    la = sorted(k for k in c if k not in cho_phep)
    if la:
        raise ValueError(f"{ten} có trường không hỗ trợ: {', '.join(la)}")


def _co(c: dict, k: str) -> bool:
    return c.get(k) is not None


def _chuoi(v: object, ten: str, toi_da: int, *, toi_thieu: int = 0) -> str:
    if not isinstance(v, str):
        raise ValueError(f"{ten} phải là chuỗi")
    s = v.strip()
    if len(s) < toi_thieu:
        raise ValueError(f"{ten} không được trống")
    if len(s) > toi_da:
        raise ValueError(f"{ten} tối đa {toi_da} ký tự")
    return s


def _ten(v: object) -> str:
    return _chuoi(v, "name", 400, toi_thieu=1)


def _so_id(v: object, ten: str) -> str:
    if isinstance(v, int) and not isinstance(v, bool):
        v = str(v)
    if not isinstance(v, str) or not _SO.match(v):
        raise ValueError(f"{ten} phải là mã chỉ gồm chữ số")
    return v


def _chon(v: object, cho_phep: tuple[str, ...], ten: str) -> str:
    if not isinstance(v, str) or v not in cho_phep:
        raise ValueError(f"{ten} phải là một trong: {', '.join(cho_phep)}")
    return v


def _ds(v: object, ten: str, toi_da: int) -> list:
    if not isinstance(v, list):
        raise ValueError(f"{ten} phải là danh sách")
    if len(v) > toi_da:
        raise ValueError(f"{ten} tối đa {toi_da} mục")
    return v


def _so_nguyen(v: object, ten: str, tu: int, den: int) -> int:
    if not isinstance(v, int) or isinstance(v, bool) or not tu <= v <= den:
        raise ValueError(f"{ten} phải là số nguyên từ {tu} đến {den}")
    return v


def _tien(v: object, ten: str) -> int:
    """Tiền đầu vào: int dương theo đơn vị nhỏ nhất ISO 4217."""
    if not isinstance(v, int) or isinstance(v, bool) or v <= 0:
        raise ValueError(f"{ten} phải là số nguyên dương (đơn vị nhỏ nhất của tiền tệ)")
    return v


def _url(v: object, ten: str) -> str:
    s = _chuoi(v, ten, 2000, toi_thieu=1)
    p = urllib.parse.urlsplit(s)
    if p.scheme not in ("http", "https") or not p.netloc:
        raise ValueError(f"{ten} phải là đường dẫn http(s) đầy đủ")
    return s


def _thoi_diem(v: object, ten: str) -> datetime:
    if not isinstance(v, str):
        raise ValueError(f"{ten} phải là chuỗi ISO-8601")
    try:
        t = datetime.fromisoformat(v.strip())
    except ValueError:
        raise ValueError(f"{ten} phải là thời điểm ISO-8601, vd 2026-10-05T08:00:00+07:00") from None
    if t.tzinfo is None:
        raise ValueError(f"{ten} phải có múi giờ, vd 2026-10-05T08:00:00+07:00")
    return t


def _chi_tam_dung(c: dict) -> None:
    if _co(c, "status") and c["status"] != "PAUSED":
        raise ValueError("Chỉ tạo ở trạng thái PAUSED; bật chạy là bước riêng")


def _co_tien_meta(v: object) -> bool:
    try:
        return float(str(v)) > 0 if v not in (None, "") else False
    except ValueError:
        return False


def _id(v: object) -> str | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return str(v)
    return v if isinstance(v, str) and v else None


# ---- nhắm mục tiêu ---------------------------------------------------------------------------------

def _doc_dia_ly(g: dict) -> dict:
    _khong_la(g, {*_KHOA_DIA_LY, "location_types"}, "geo_locations")
    ra: dict = {}
    if g.get("countries"):
        ds = _ds(g["countries"], "countries", 250)
        if any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z]{2}", x) for x in ds):
            raise ValueError("countries: mã quốc gia 2 chữ cái (ISO 3166-1), vd VN")
        ra["countries"] = list(dict.fromkeys(x.upper() for x in ds))
    if g.get("regions"):
        ra["regions"] = [{"key": _so_id(r.get("key") if isinstance(r, dict) else r, "regions.key")}
                         for r in _ds(g["regions"], "regions", 200)]
    if g.get("cities"):
        tp = []
        for x in _ds(g["cities"], "cities", 250):
            x = x if isinstance(x, dict) else {"key": x}
            _khong_la(x, {"key", "radius", "distance_unit"}, "cities")
            mot: dict = {"key": _so_id(x.get("key"), "cities.key")}
            if _co(x, "radius"):
                mot["radius"] = _so_nguyen(x["radius"], "cities.radius", 10, 80)
                mot["distance_unit"] = _chon(x.get("distance_unit", "kilometer"), ("kilometer", "mile"),
                                             "cities.distance_unit")
            tp.append(mot)
        ra["cities"] = tp
    if g.get("custom_locations"):
        diem = []
        for x in _ds(g["custom_locations"], "custom_locations", 200):
            x = _dict(x, "custom_locations")
            _khong_la(x, {"latitude", "longitude", "radius", "distance_unit"}, "custom_locations")
            don_vi = _chon(x.get("distance_unit", "kilometer"), ("kilometer", "mile"), "custom_locations.distance_unit")
            ban_kinh, vi, kinh = x.get("radius"), x.get("latitude"), x.get("longitude")
            tran = 80 if don_vi == "kilometer" else 50
            gioi_han = ((vi, "latitude", -90, 90), (kinh, "longitude", -180, 180), (ban_kinh, "radius", 1, tran))
            for gt, ten, tu, den in gioi_han:
                if not isinstance(gt, (int, float)) or isinstance(gt, bool) or not tu <= gt <= den:
                    raise ValueError(f"custom_locations.{ten} phải là số từ {tu} đến {den}")
            diem.append({"latitude": vi, "longitude": kinh, "radius": ban_kinh, "distance_unit": don_vi})
        ra["custom_locations"] = diem
    if ra and g.get("location_types"):
        loai = _ds(g["location_types"], "location_types", 3)
        if any(x not in ("home", "recent", "travel_in") for x in loai):
            raise ValueError("location_types chỉ nhận home, recent, travel_in")
        ra["location_types"] = loai
    return ra


def _ds_ma(v: object, ten: str, toi_da: int) -> list[dict]:
    return [{"id": _so_id(x.get("id") if isinstance(x, dict) else x, ten)} for x in _ds(v, ten, toi_da)]


def _doc_nham(nham: object) -> dict:
    """Đầu vào -> các trường targeting của Meta (chỉ trường được truyền). None = xoá trường đó khi gộp."""
    nham = _dict(nham, "targeting")
    _khong_la(nham, _KHOA_NHAM, "targeting")
    ra: dict = {}
    geo = dict(_dict(nham["geo_locations"], "geo_locations")) if _co(nham, "geo_locations") else {}
    for k in _KHOA_DIA_LY:
        if _co(nham, k):
            if k in geo:
                raise ValueError(f"{k} truyền hai lần (ngoài và trong geo_locations)")
            geo[k] = nham[k]
    if geo:
        dia_ly = _doc_dia_ly(geo)
        if any(k in dia_ly for k in _KHOA_DIA_LY):
            ra["geo_locations"] = dia_ly
    for k in ("age_min", "age_max"):
        if _co(nham, k):
            ra[k] = _so_nguyen(nham[k], k, 13, 65)
    if _co(nham, "genders"):
        gt = set()
        for x in _ds(nham["genders"], "genders", 2):
            if x not in ("male", "female", 1, 2) or isinstance(x, bool):
                raise ValueError("genders chỉ nhận male / female")
            gt.add(1 if x in ("male", 1) else 2)
        ra["genders"] = sorted(gt) if len(gt) == 1 else None
    if _co(nham, "interests") and _co(nham, "flexible_spec"):
        raise ValueError("Chỉ truyền một trong interests hoặc flexible_spec")
    if _co(nham, "interests"):
        st = []
        for x in _ds(nham["interests"], "interests", 200):
            x = x if isinstance(x, dict) else {"id": x}
            _khong_la(x, {"id", "name"}, "interests")
            mot = {"id": _so_id(x.get("id"), "interests.id")}
            if _co(x, "name"):
                mot["name"] = _chuoi(x["name"], "interests.name", 200)
            st.append(mot)
        ra["flexible_spec"] = [{"interests": st}] if st else None
    if _co(nham, "flexible_spec"):
        ds = _ds(nham["flexible_spec"], "flexible_spec", 25)
        for nhom in ds:
            for k, muc in _dict(nhom, "flexible_spec").items():
                for x in _ds(muc, f"flexible_spec.{k}", 500):
                    _so_id(_dict(x, f"flexible_spec.{k}").get("id"), f"flexible_spec.{k}.id")
        ra["flexible_spec"] = copy.deepcopy(ds) or None
    for k in ("custom_audiences", "excluded_custom_audiences"):
        if _co(nham, k):
            ra[k] = _ds_ma(nham[k], k, 100)
    if _co(nham, "locales"):
        ra["locales"] = [_so_nguyen(x, "locales", 1, 10**9) for x in _ds(nham["locales"], "locales", 50)]
    if _co(nham, "publisher_platforms"):
        ds = _ds(nham["publisher_platforms"], "publisher_platforms", 4)
        ra["publisher_platforms"] = list(dict.fromkeys(_chon(x, NEN_TANG, "publisher_platforms") for x in ds))
    for k, cho_phep in VI_TRI.items():
        if _co(nham, k):
            ds = _ds(nham[k], k, 20)
            bo = [x for x in ds if x in _DA_BO[k]]
            if bo:
                raise ValueError(f"{k}: Meta đã bỏ vị trí {', '.join(bo)}")
            ra[k] = list(dict.fromkeys(_chon(x, cho_phep, k) for x in ds)) or None
    if _co(nham, "device_platforms"):
        ds = _ds(nham["device_platforms"], "device_platforms", 2)
        tb = dict.fromkeys(_chon(x, ("mobile", "desktop"), "device_platforms") for x in ds)
        ra["device_platforms"] = list(tb) or None
    tu_dong = None
    if _co(nham, "targeting_automation"):
        tu_dong = _dict(nham["targeting_automation"], "targeting_automation").get("advantage_audience")
    if _co(nham, "advantage_audience"):
        tu_dong = nham["advantage_audience"]
    if tu_dong is not None:
        if tu_dong not in (True, False, 0, 1):
            raise ValueError("advantage_audience phải là true/false")
        ra["advantage_audience"] = 1 if tu_dong else 0
    return ra


def _ghep_nham(vao: dict, goc: dict | None) -> dict:
    """Ghép các trường mới vào targeting hiện tại (goc None = tạo mới). Luôn ghi rõ advantage_audience."""
    ra = copy.deepcopy(goc) if goc is not None else {}
    if "publisher_platforms" in vao:
        nen = vao["publisher_platforms"]
        if nen:
            ra["publisher_platforms"] = nen
            for k, n in _NEN_CUA.items():  # bỏ nền tảng nào thì bỏ luôn vị trí của nó
                if n not in nen and k not in vao:
                    ra.pop(k, None)
        else:  # trống = Advantage+ placements: Meta tự chọn vị trí
            for k in ("publisher_platforms", *_NEN_CUA):
                ra.pop(k, None)
    for k, v in vao.items():
        if k in ("publisher_platforms", "advantage_audience"):
            continue
        if v is None:
            ra.pop(k, None)
        else:
            ra[k] = v
    tu_dong = dict(ra.get("targeting_automation") or {})
    if "advantage_audience" in vao:
        tu_dong["advantage_audience"] = vao["advantage_audience"]
    else:
        tu_dong["advantage_audience"] = 1 if str(tu_dong.get("advantage_audience")) in ("1", "True") else 0
    ra["targeting_automation"] = tu_dong
    if goc is None and "age_min" not in ra:
        ra["age_min"] = 18
    return ra


def _kiem_vi_tri(t: dict) -> None:
    """Luật vị trí hiển thị của Meta, kiểm trên targeting sẽ gửi. Bỏ các vị trí Meta đã bỏ còn sót."""
    for k, bo in _DA_BO.items():
        ds = t.get(k)
        if not isinstance(ds, list) or not any(x in bo for x in ds):
            continue
        con = [x for x in ds if x not in bo]
        if con:
            t[k] = con
        elif k == "messenger_positions":
            t.pop(k)
        else:
            raise ValueError(f"Nhóm chỉ còn vị trí Meta đã bỏ trong {k} - hãy truyền {k} mới "
                             "(hoặc publisher_platforms rỗng để Meta tự chọn)")
    nen = list(t.get("publisher_platforms") or [])
    fb = list(t.get("facebook_positions") or [])
    ig = list(t.get("instagram_positions") or [])
    thiet_bi = t.get("device_platforms")
    loi = []
    for k, n in _NEN_CUA.items():
        if t.get(k) and n not in nen:
            loi.append(f'{k} chỉ dùng được khi publisher_platforms có "{n}"')
    if nen == ["audience_network"]:
        loi.append("Meta không cho chạy riêng Audience Network - thêm facebook hoặc instagram")
    if "story" in fb:
        if "feed" not in fb and not ("story" in ig and "instagram" in nen):
            loi.append("Tin Facebook (story) không chọn riêng được - thêm feed (hoặc story Instagram)")
        if thiet_bi != ["mobile"]:
            loi.append('Tin Facebook (story) chỉ chạy trên mobile - cần device_platforms: ["mobile"]')
    can_feed = [x for x in fb if x in _CAN_FEED]
    if can_feed and "feed" not in fb:
        loi.append(f"Vị trí Facebook {', '.join(can_feed)} phải chọn kèm feed")
    if "ig_search" in ig and "stream" not in ig:
        loi.append("ig_search phải chọn kèm stream")
    a, b = t.get("age_min"), t.get("age_max")
    if isinstance(a, int) and isinstance(b, int) and a > b:
        loi.append("age_min phải ≤ age_max")
    if loi:
        raise ValueError("; ".join(loi))


def kiem_nham(nham: dict) -> dict:
    """Kiểm tra và đổi đầu vào nhắm mục tiêu thành `targeting` đầy đủ của Meta (dùng khi tạo / thay toàn bộ)."""
    t = _ghep_nham(_doc_nham(nham), None)
    if not t.get("geo_locations"):
        raise ValueError("targeting cần ít nhất một vị trí: countries, regions, cities hoặc custom_locations")
    _kiem_vi_tri(t)
    return t


def _nuoc_eu(t: dict) -> list[str]:
    return [c for c in (t.get("geo_locations") or {}).get("countries") or [] if str(c).upper() in _EU]


def doi_nham(m: Meta, nhom: str, nham: dict, *, gop: bool = True) -> None:
    """Đổi nhắm mục tiêu của nhóm. gop=True: chỉ thay trường được truyền, giữ phần còn lại."""
    nhom = _so_id(nhom, "nhóm")
    vao = _doc_nham(nham)
    if gop:
        goc = m._goi("GET", nhom, {"fields": "id,targeting"}).get("targeting") or {}
        t = _ghep_nham(vao, dict(goc))
        if not t.get("geo_locations"):
            raise ValueError("Nhóm chưa có vị trí địa lý - truyền countries / regions / cities")
    else:
        if "geo_locations" not in vao:
            raise ValueError("Thay toàn bộ targeting cần ít nhất một vị trí (countries, regions, cities)")
        t = _ghep_nham(vao, None)
    _kiem_vi_tri(t)
    m._goi("POST", nhom, {"targeting": json.dumps(t, ensure_ascii=False)})


# ---- chung cho phần tạo ----------------------------------------------------------------------------

def _kiem_tien_te(m: Meta, tai_khoan: str, tien_te: str) -> None:
    that = m._loai_tien(tai_khoan)
    if that and that != (tien_te or "").upper():
        raise ValueError(f"Tài khoản quảng cáo dùng {that}, không phải {tien_te}")


def _doi_tien(d: dict, khoa: tuple[str, ...], tien_te: str) -> dict:
    gui = dict(d)
    for k in khoa:
        if k in gui:
            so = _sang_meta(gui[k], tien_te)
            if so < 1:
                raise ValueError(f"{k} quá nhỏ so với đơn vị tiền {tien_te}")
            gui[k] = str(so)
    return gui


def _cung_tai_khoan(m: Meta, nut: dict, tai_khoan: str, cai_gi: str, ma: str) -> None:
    if str(nut.get("account_id") or "") != m._act(tai_khoan)[4:]:
        raise LoiNenTang("khong_tim_thay", f"Không thấy {cai_gi} {ma} trong tài khoản quảng cáo đã chọn")


# ---- chiến dịch ------------------------------------------------------------------------------------

_KHOA_CD = {
    "name", "objective", "special_ad_categories", "special_ad_category_country", "daily_budget", "lifetime_budget",
    "bid_strategy", "is_adset_budget_sharing_enabled", "spend_cap", "live_video_destination", "promoted_object",
    "status", "buying_type",
}


def kiem_chien_dich(c: dict) -> dict:
    """Kiểm tra chiến dịch (khoá theo tên trường của Meta). Tiền vẫn ở đơn vị nhỏ nhất ISO 4217."""
    c = _dict(c, "chiến dịch")
    _khong_la(c, _KHOA_CD, "chiến dịch")
    _chi_tam_dung(c)
    if _co(c, "buying_type") and c["buying_type"] != "AUCTION":
        raise ValueError("buying_type chỉ hỗ trợ AUCTION")
    dm = []
    for x in _ds(c.get("special_ad_categories") or [], "special_ad_categories", 5):
        if x != "NONE":
            dm.append(_chon(x, DANH_MUC_DAC_BIET, "special_ad_categories"))
    dm = list(dict.fromkeys(dm))
    ra: dict = {"name": _ten(c.get("name")), "objective": _chon(c.get("objective"), MUC_TIEU, "objective"),
                "status": "PAUSED", "buying_type": "AUCTION", "special_ad_categories": dm or ["NONE"]}
    if dm:
        nuoc = _ds(c.get("special_ad_category_country") or [], "special_ad_category_country", 250)
        if not nuoc:
            raise ValueError('Có danh mục quảng cáo đặc biệt thì phải có special_ad_category_country (vd ["VN"])')
        if any(not isinstance(x, str) or not re.fullmatch(r"[A-Za-z]{2}", x) for x in nuoc):
            raise ValueError("special_ad_category_country: mã quốc gia 2 chữ cái")
        ra["special_ad_category_country"] = [x.upper() for x in nuoc]
    if _co(c, "daily_budget") and _co(c, "lifetime_budget"):
        raise ValueError("Chỉ đặt một trong daily_budget hoặc lifetime_budget")
    khoa_ns = "daily_budget" if _co(c, "daily_budget") else "lifetime_budget" if _co(c, "lifetime_budget") else None
    if khoa_ns:  # CBO: ngân sách ở chiến dịch
        ra[khoa_ns] = _tien(c[khoa_ns], khoa_ns)
        ra["bid_strategy"] = _chon(c.get("bid_strategy") or _THAP_NHAT, CHIEN_LUOC_GIA, "bid_strategy")
        if c.get("is_adset_budget_sharing_enabled"):
            raise ValueError("is_adset_budget_sharing_enabled chỉ dùng khi ngân sách ở nhóm (ABO)")
    else:  # ABO: ngân sách ở từng nhóm
        if _co(c, "bid_strategy"):
            raise ValueError("bid_strategy ở cấp chiến dịch chỉ dùng khi có ngân sách chiến dịch (CBO); "
                             "với ABO hãy đặt ở nhóm quảng cáo")
        chia = c.get("is_adset_budget_sharing_enabled", False)
        if not isinstance(chia, bool):
            raise ValueError("is_adset_budget_sharing_enabled phải là true/false")
        ra["is_adset_budget_sharing_enabled"] = chia
    if _co(c, "spend_cap"):
        ra["spend_cap"] = _tien(c["spend_cap"], "spend_cap")
    truc_tiep = c.get("live_video_destination")
    if _co(c, "promoted_object"):
        po = _dict(c["promoted_object"], "promoted_object")
        _khong_la(po, {"live_video_destination"}, "promoted_object của chiến dịch")
        if truc_tiep is not None and po.get("live_video_destination") not in (None, truc_tiep):
            raise ValueError("live_video_destination truyền hai giá trị khác nhau")
        truc_tiep = truc_tiep or po.get("live_video_destination")
    if truc_tiep is not None:
        ra["promoted_object"] = {"live_video_destination": _chon(truc_tiep, ("FACEBOOK", "INSTAGRAM"),
                                                                 "live_video_destination")}
    return ra


def tao_chien_dich(m: Meta, tai_khoan: str, c: dict, tien_te: str) -> str:
    """Tạo chiến dịch TẠM DỪNG. Trả mã chiến dịch."""
    d = kiem_chien_dich(c)
    _kiem_tien_te(m, tai_khoan, tien_te)
    gui = _doi_tien(d, ("daily_budget", "lifetime_budget", "spend_cap"), tien_te)
    return m._tao(f"{m._act(tai_khoan)}/campaigns", gui)


# ---- nhóm quảng cáo --------------------------------------------------------------------------------

_KHOA_NHOM = {
    "name", "campaign_id", "optimization_goal", "billing_event", "daily_budget", "lifetime_budget", "bid_strategy",
    "bid_amount", "start_time", "end_time", "destination_type", "promoted_object", "targeting", "dsa_beneficiary",
    "dsa_payor", "status",
}
_KHOA_PO = {"page_id", "pixel_id", "custom_event_type", "application_id", "object_store_url"}


def _doc_po(v: object) -> dict:
    if v is None:
        return {}
    po = _dict(v, "promoted_object")
    _khong_la(po, _KHOA_PO, "promoted_object")
    ra: dict = {}
    for k in ("page_id", "pixel_id", "application_id"):
        if _co(po, k):
            ra[k] = _so_id(po[k], f"promoted_object.{k}")
    if _co(po, "custom_event_type"):
        ra["custom_event_type"] = _chon(po["custom_event_type"], SU_KIEN, "promoted_object.custom_event_type")
    if _co(po, "object_store_url"):
        ra["object_store_url"] = _url(po["object_store_url"], "promoted_object.object_store_url")
    return ra


def _cap_pixel(po: dict) -> None:
    if bool(po.get("pixel_id")) != bool(po.get("custom_event_type")):
        raise ValueError("promoted_object.pixel_id và custom_event_type phải đi cùng nhau, hoặc bỏ cả hai")


def _kiem_muc_toi_uu(muc_tieu: str, goal: str, dich: str | None, po: dict, billing: str) -> None:
    """Mục tiêu chiến dịch <-> mục tiêu tối ưu <-> đích / promoted_object."""
    cho_phep = MUC_TOI_UU.get(muc_tieu)
    if not cho_phep:
        raise ValueError(f"Chiến dịch mục tiêu {muc_tieu} chưa hỗ trợ tạo nhóm")
    if goal == _MUA_QUA_TIN and muc_tieu != "OUTCOME_SALES":
        raise ValueError("MESSAGING_PURCHASE_CONVERSION chỉ dùng với chiến dịch Doanh số (OUTCOME_SALES)")
    if goal not in cho_phep:
        raise ValueError(f"Mục tiêu {muc_tieu} chỉ cho phép optimization_goal: {', '.join(cho_phep)}")
    dich_tt = _DICH_TUONG_TAC.get(goal) if muc_tieu == "OUTCOME_ENGAGEMENT" else None
    if dich_tt and dich and dich != dich_tt:
        raise ValueError(f"Chiến dịch Tương tác + {goal} cần destination_type {dich_tt}")
    if muc_tieu == "OUTCOME_AWARENESS" and not po.get("page_id"):
        raise ValueError("Chiến dịch nhận biết cần promoted_object.page_id")
    if goal == "PAGE_LIKES" and not po.get("page_id"):
        raise ValueError("PAGE_LIKES cần promoted_object.page_id")
    if goal == "CONVERSATIONS":
        if dich not in _NHAN_TIN:
            raise ValueError("CONVERSATIONS cần destination_type MESSENGER, WHATSAPP hoặc INSTAGRAM_DIRECT")
        if not po.get("page_id"):
            raise ValueError("CONVERSATIONS cần promoted_object.page_id")
        if muc_tieu == "OUTCOME_LEADS" and dich == "MESSENGER":
            raise ValueError("Chiến dịch OUTCOME_LEADS không chạy được CONVERSATIONS tới Messenger - Meta từ chối; "
                             "dùng OUTCOME_SALES hoặc OUTCOME_ENGAGEMENT")
        if muc_tieu == "OUTCOME_SALES":
            _cap_pixel(po)
    if goal == _MUA_QUA_TIN:
        if dich and dich != "MESSENGER":
            raise ValueError("MESSAGING_PURCHASE_CONVERSION chỉ hỗ trợ Messenger (destination_type MESSENGER)")
        if not po.get("page_id"):
            raise ValueError("MESSAGING_PURCHASE_CONVERSION cần promoted_object.page_id")
        _cap_pixel(po)
        if po.get("custom_event_type") not in (None, "PURCHASE"):
            raise ValueError("MESSAGING_PURCHASE_CONVERSION chỉ nhận custom_event_type PURCHASE")
        if billing != "IMPRESSIONS":
            raise ValueError("MESSAGING_PURCHASE_CONVERSION cần billing_event IMPRESSIONS")
    if goal in _TIM_KHACH:
        if dich == "MESSENGER":
            raise ValueError("Meta API không còn cho tạo quảng cáo tìm khách hàng tiềm năng trong Messenger (từ v24)")
        if not po.get("page_id"):
            raise ValueError("Quảng cáo tìm khách hàng tiềm năng cần promoted_object.page_id")
    if goal in ("OFFSITE_CONVERSIONS", "VALUE") and not (po.get("pixel_id") and po.get("custom_event_type")):
        raise ValueError("Tối ưu chuyển đổi cần promoted_object.pixel_id và custom_event_type (vd PURCHASE)")
    if muc_tieu == "OUTCOME_APP_PROMOTION" and not (po.get("application_id") and po.get("object_store_url")):
        raise ValueError("Quảng cáo ứng dụng cần promoted_object.application_id và object_store_url")


def _dich_nhom(dich: str | None, goal: str, muc_tieu: str) -> str | None:
    if dich:
        return dich
    if goal in _TIM_KHACH:
        return "ON_AD"
    if goal == _MUA_QUA_TIN:
        return "MESSENGER"
    if muc_tieu == "OUTCOME_ENGAGEMENT":
        return _DICH_TUONG_TAC.get(goal)
    return None


def kiem_nhom(c: dict, muc_tieu: str, *, chien_dich: dict | None = None, bay_gio: datetime | None = None) -> dict:
    """Kiểm tra nhóm quảng cáo theo mục tiêu chiến dịch. Tiền vẫn ở đơn vị nhỏ nhất ISO 4217.

    `chien_dich`: nút chiến dịch đọc từ Meta (daily_budget, lifetime_budget, bid_strategy) để biết CBO hay ABO;
    không có thì coi nhóm không có ngân sách là thuộc chiến dịch CBO.
    """
    c = _dict(c, "nhóm quảng cáo")
    _khong_la(c, _KHOA_NHOM, "nhóm quảng cáo")
    _chi_tam_dung(c)
    goal = _chon(c.get("optimization_goal"), _MOI_MUC_TOI_UU, "optimization_goal")
    billing = _chon(c.get("billing_event", "IMPRESSIONS"), ("IMPRESSIONS", "LINK_CLICKS", "THRUPLAY"), "billing_event")
    dich = _chon(c["destination_type"], DICH_DEN, "destination_type") if _co(c, "destination_type") else None
    po = _doc_po(c.get("promoted_object"))
    _kiem_muc_toi_uu(muc_tieu, goal, dich, po, billing)
    if not _co(c, "targeting"):
        raise ValueError("Nhóm quảng cáo cần targeting")
    nham = kiem_nham(c["targeting"])

    if _co(c, "daily_budget") and _co(c, "lifetime_budget"):
        raise ValueError("Chỉ đặt một trong daily_budget hoặc lifetime_budget")
    khoa_ns = "daily_budget" if _co(c, "daily_budget") else "lifetime_budget" if _co(c, "lifetime_budget") else None
    if chien_dich is not None:
        cbo = _co_tien_meta(chien_dich.get("daily_budget")) or _co_tien_meta(chien_dich.get("lifetime_budget"))
        cd_tron_doi = _co_tien_meta(chien_dich.get("lifetime_budget"))
    else:
        cbo, cd_tron_doi = khoa_ns is None, False
    if cbo and khoa_ns:
        raise ValueError("Chiến dịch dùng ngân sách chiến dịch (CBO) - nhóm không được có ngân sách riêng")
    if not cbo and not khoa_ns:
        raise ValueError("Chiến dịch dùng ngân sách nhóm (ABO) - cần daily_budget hoặc lifetime_budget cho nhóm")
    if cbo and _co(c, "bid_strategy"):
        raise ValueError("Chiến dịch CBO đã có bid_strategy ở cấp chiến dịch - không đặt lại ở nhóm")

    bd = _thoi_diem(c["start_time"], "start_time") if _co(c, "start_time") else None
    kt = _thoi_diem(c["end_time"], "end_time") if _co(c, "end_time") else None
    if (khoa_ns == "lifetime_budget" or cd_tron_doi) and kt is None:
        raise ValueError("Ngân sách trọn đời cần end_time")
    if kt is not None and kt <= (bay_gio or datetime.now(timezone.utc)):
        raise ValueError("end_time phải ở tương lai")
    if bd is not None and kt is not None and kt <= bd:
        raise ValueError("end_time phải sau start_time")

    if cbo:
        chien_luoc = str((chien_dich or {}).get("bid_strategy") or _THAP_NHAT)
    else:
        chien_luoc = _chon(c.get("bid_strategy") or _THAP_NHAT, CHIEN_LUOC_GIA, "bid_strategy")
    if chien_luoc == _ROAS:
        raise ValueError("Chiến lược ROAS tối thiểu chưa hỗ trợ khi tạo nhóm")
    if goal == _MUA_QUA_TIN and chien_luoc not in (_THAP_NHAT, "COST_CAP"):
        raise ValueError("MESSAGING_PURCHASE_CONVERSION chỉ dùng LOWEST_COST_WITHOUT_CAP hoặc COST_CAP "
                         f"(đang là {chien_luoc})")
    can_gia = chien_luoc in _CAN_GIA_THAU
    if can_gia and not _co(c, "bid_amount"):
        raise ValueError(f"Chiến lược {chien_luoc} cần bid_amount")
    if not can_gia and _co(c, "bid_amount"):
        raise ValueError("bid_amount chỉ dùng với LOWEST_COST_WITH_BID_CAP hoặc COST_CAP")

    eu = _nuoc_eu(nham)
    dsa = {k: _chuoi(c[k], k, 200, toi_thieu=1) for k in ("dsa_beneficiary", "dsa_payor") if _co(c, k)}
    if eu and len(dsa) < 2:
        raise ValueError(f"Nhắm tới nước EU ({', '.join(eu)}) phải khai báo dsa_beneficiary và dsa_payor")

    ra: dict = {"name": _ten(c.get("name")), "status": "PAUSED", "optimization_goal": goal,
                "billing_event": billing, "targeting": nham}
    if _co(c, "campaign_id"):
        ra["campaign_id"] = _so_id(c["campaign_id"], "campaign_id")
    if khoa_ns:
        ra[khoa_ns] = _tien(c[khoa_ns], khoa_ns)
    if not cbo:
        ra["bid_strategy"] = chien_luoc
    if _co(c, "bid_amount"):
        ra["bid_amount"] = _tien(c["bid_amount"], "bid_amount")
    if bd is not None:
        ra["start_time"] = c["start_time"].strip()
    if kt is not None:
        ra["end_time"] = c["end_time"].strip()
    dich_gui = _dich_nhom(dich, goal, muc_tieu)
    if dich_gui:
        ra["destination_type"] = dich_gui
    if po:
        ra["promoted_object"] = po
    ra.update(dsa)
    return ra


def tao_nhom(m: Meta, tai_khoan: str, chien_dich: str, c: dict, muc_tieu: str, tien_te: str) -> str:
    """Tạo nhóm quảng cáo TẠM DỪNG trong chiến dịch có sẵn. Trả mã nhóm."""
    chien_dich = _so_id(chien_dich, "chiến dịch")
    if _co(c, "campaign_id") and str(c["campaign_id"]) != chien_dich:
        raise ValueError("campaign_id khác chiến dịch được chọn")
    cd = m._goi("GET", chien_dich, {"fields": "id,account_id,objective,daily_budget,lifetime_budget,bid_strategy"})
    _cung_tai_khoan(m, cd, tai_khoan, "chiến dịch", chien_dich)
    if cd.get("objective") and cd["objective"] != muc_tieu:
        raise ValueError(f"Chiến dịch {chien_dich} có mục tiêu {cd['objective']}, không phải {muc_tieu}")
    d = kiem_nhom(c, muc_tieu, chien_dich=cd)
    d["campaign_id"] = chien_dich
    _kiem_tien_te(m, tai_khoan, tien_te)
    gui = _doi_tien(d, ("daily_budget", "lifetime_budget", "bid_amount"), tien_te)
    return m._tao(f"{m._act(tai_khoan)}/adsets", gui)


# ---- lời chào Messenger ----------------------------------------------------------------------------

# Ký tự điều khiển (trừ xuống dòng), gạch mềm, ký tự đổi chiều, độ rộng 0, BOM: bỏ khỏi chữ khách thấy.
_KY_TU_AN = re.compile(
    "[\u0000-\u0009\u000b-\u001f\u007f-\u009f\u00ad\u061c\u180e\u200b\u200e\u200f\u202a-\u202e"
    "\u2060-\u2064\u2066-\u2069\ufeff\ufff9-\ufffb]"
)


def _sach(raw: object, ten: str, toi_da: int, mot_dong: bool) -> str:
    if not isinstance(raw, str):
        raise ValueError(f"{ten} phải là chuỗi")
    s = re.sub("\r\n?|[\u2028\u2029]", "\n", raw).replace("\t", " ")
    if mot_dong:
        s = re.sub("\n+", " ", s)
    s = _KY_TU_AN.sub("", s)
    s = re.sub(" {2,}", " ", s)
    s = re.sub("\n{3,}", "\n\n", s).strip()
    if not s:
        raise ValueError(f"{ten} trống")
    if len(s) > toi_da:
        raise ValueError(f"{ten} tối đa {toi_da} ký tự")
    return s


def _doc_chao(w: object) -> dict:
    """welcome_message: chuỗi, hoặc {text, ice_breakers ≤4 [{title ≤80, response ≤300}]}."""
    if isinstance(w, str):
        w = {"text": w}
    w = _dict(w, "welcome_message")
    if "from_ad_id" in w:
        raise ValueError("Chưa hỗ trợ dùng lại lời chào của quảng cáo khác (from_ad_id)")
    _khong_la(w, {"text", "ice_breakers"}, "welcome_message")
    ra: dict = {"text": _sach(w.get("text"), "welcome_message.text", 300, False)}
    cau = []
    for i, b in enumerate(_ds(w.get("ice_breakers") or [], "welcome_message.ice_breakers", 4)):
        b = _dict(b, "ice_breakers")
        _khong_la(b, {"title", "response"}, "ice_breakers")
        cau.append({"title": _sach(b.get("title"), f"ice_breakers[{i}].title", 80, True),
                    "response": _sach(b.get("response"), f"ice_breakers[{i}].response", 300, False)})
    if len({b["title"].lower() for b in cau}) != len(cau):
        raise ValueError("welcome_message.ice_breakers có câu hỏi trùng")
    if cau:
        ra["ice_breakers"] = cau
    return ra


def _gia_tri_chao(w: dict) -> str:
    """page_welcome_message: chữ thường, hoặc JSON VISUAL_EDITOR (dạng chuỗi) khi có câu hỏi gợi ý."""
    if not w.get("ice_breakers"):
        return w["text"]
    return json.dumps({
        "type": "VISUAL_EDITOR", "version": 2, "landing_screen_type": "welcome_message", "media_type": "text",
        "text_format": {"customer_action_type": "ice_breakers",
                        "message": {"ice_breakers": w["ice_breakers"], "quick_replies": [], "text": w["text"]}},
        "user_edit": False, "surface": "visual_editor_new",
    }, ensure_ascii=False, separators=(",", ":"))


def _chao_cho(w: dict, dich: str | None) -> str:
    if dich != "MESSENGER":
        raise ValueError(
            f"Lời chào (welcome_message) chỉ dùng cho nhóm đích Messenger (nhóm này là {dich})" if dich else
            "welcome_message chỉ dùng cho nhóm quảng cáo nhắn tin có destination_type MESSENGER")
    return _gia_tri_chao(w)


def _chao_trong(cr: dict | None) -> str | None:
    """Lời chào đang lưu trong một creative (cấp creative hoặc link_data / video_data)."""
    if not cr:
        return None
    g = cr.get("page_welcome_message")
    if isinstance(g, str) and g.strip():
        return g
    spec = cr.get("object_story_spec") if isinstance(cr.get("object_story_spec"), dict) else {}
    for k in ("link_data", "video_data"):
        g = (spec.get(k) or {}).get("page_welcome_message") if isinstance(spec.get(k), dict) else None
        if isinstance(g, str) and g.strip():
            return g
    return None


def _khoa_chao(raw: str | None) -> object:
    """Phần phải giữ nguyên của lời chào (Meta có thể sắp lại JSON)."""
    if not raw or not raw.strip():
        return None
    s = raw.strip()
    if s.startswith("{"):
        try:
            j = json.loads(s)
        except ValueError:
            j = None
        msg = ((j or {}).get("text_format") or {}).get("message") if isinstance(j, dict) else None
        if isinstance(msg, dict):
            cau = [(str(b.get("title", "")).strip(), str(b.get("response", "")).strip())
                   for b in msg.get("ice_breakers") or [] if isinstance(b, dict)]
            return (str(msg.get("text", "")).strip(), tuple(cau))
    return s


# ---- quảng cáo ------------------------------------------------------------------------------------

_KHOA_QC = {"name", "creative", "url_tags", "instagram_user_id", "advantage_creative_opt_in", "status"}
_KHOA_MAU = {
    "link": {"type", "link", "message", "headline", "name", "description", "image_hash", "image_url",
             "call_to_action", "welcome_message"},
    "video": {"type", "video_id", "image_hash", "image_url", "message", "title", "link", "call_to_action",
              "welcome_message"},
    "existing_post": {"type", "object_story_id", "call_to_action", "welcome_message"},
}


def _doc_nut(v: object) -> dict:
    if isinstance(v, str):
        v = {"type": v}
    v = _dict(v, "call_to_action")
    _khong_la(v, {"type", "link", "lead_gen_form_id"}, "call_to_action")
    ra = {"type": _chon(v.get("type"), NUT, "call_to_action.type")}
    if _co(v, "link"):
        ra["link"] = _url(v["link"], "call_to_action.link")
    if _co(v, "lead_gen_form_id"):
        ra["lead_gen_form_id"] = _so_id(v["lead_gen_form_id"], "call_to_action.lead_gen_form_id")
    return ra


def _doc_mau(v: object) -> dict:
    v = _dict(v, "creative")
    loai = _chon(v.get("type"), tuple(_KHOA_MAU), "creative.type")
    _khong_la(v, _KHOA_MAU[loai], f"creative {loai}")
    ra: dict = {"type": loai}
    if loai == "existing_post":
        bai = v.get("object_story_id")
        if not isinstance(bai, str) or not _BAI.match(bai):
            raise ValueError("object_story_id phải có dạng <PAGE_ID>_<POST_ID>")
        ra["object_story_id"] = bai
    else:
        if loai == "video":
            ra["video_id"] = _so_id(v.get("video_id"), "video_id")
        if _co(v, "image_hash") and _co(v, "image_url"):
            raise ValueError("Chỉ truyền một trong image_hash hoặc image_url")
        if _co(v, "image_hash"):
            if not isinstance(v["image_hash"], str) or not _MA_ANH.match(v["image_hash"]):
                raise ValueError("image_hash phải là mã 32 ký tự hex (từ bước tải ảnh lên)")
            ra["image_hash"] = v["image_hash"]
        if _co(v, "image_url"):
            ra["image_url"] = _url(v["image_url"], "image_url")
        if _co(v, "link"):
            ra["link"] = _url(v["link"], "link")
        if _co(v, "message"):
            ra["message"] = _chuoi(v["message"], "message", 5000)
        if loai == "link":
            if _co(v, "headline") and _co(v, "name"):
                raise ValueError("Chỉ truyền một trong headline hoặc name")
            tieu_de = v.get("headline") if _co(v, "headline") else v.get("name")
            if tieu_de is not None:
                ra["headline"] = _chuoi(tieu_de, "headline", 255)
            if _co(v, "description"):
                ra["description"] = _chuoi(v["description"], "description", 255)
        elif _co(v, "title"):
            ra["title"] = _chuoi(v["title"], "title", 255)
    if _co(v, "call_to_action"):
        ra["call_to_action"] = _doc_nut(v["call_to_action"])
    if _co(v, "welcome_message"):
        ra["welcome_message"] = _doc_chao(v["welcome_message"])
    return ra


def _doc_tuy_chon(c: dict, ra: dict) -> None:
    if _co(c, "url_tags"):
        ra["url_tags"] = _chuoi(c["url_tags"], "url_tags", 1024, toi_thieu=1)
    if _co(c, "instagram_user_id"):
        ra["instagram_user_id"] = _so_id(c["instagram_user_id"], "instagram_user_id")
    bat = _ds(c.get("advantage_creative_opt_in") or [], "advantage_creative_opt_in", len(TINH_NANG_AI))
    ra["advantage_creative_opt_in"] = list(dict.fromkeys(_chon(x, TINH_NANG_AI, "advantage_creative_opt_in")
                                                         for x in bat))


def kiem_quang_cao(c: dict) -> dict:
    """Kiểm tra quảng cáo + creative (link / video / existing_post). Không gọi mạng."""
    c = _dict(c, "quảng cáo")
    _khong_la(c, _KHOA_QC, "quảng cáo")
    _chi_tam_dung(c)
    if not _co(c, "creative"):
        raise ValueError("Quảng cáo cần creative")
    ra: dict = {"name": _ten(c.get("name")), "status": "PAUSED", "creative": _doc_mau(c["creative"])}
    _doc_tuy_chon(c, ra)
    return ra


def _tinh_nang(loai: str, bat: list[str]) -> dict:
    spec = {f: {"enroll_status": "OPT_OUT"} for f in _TAT_THEO_DANG[loai]}
    spec.update({f: {"enroll_status": "OPT_IN"} for f in bat})
    return spec


def _nut(cta: dict | None, link_du_phong: str | None, app: str | None = None) -> dict | None:
    """Nút của creative. Nhóm nhắn tin: luôn value.app_destination của nhóm, không bao giờ value.link."""
    if not cta:
        return None
    gt: dict = {}
    if app:
        gt["app_destination"] = app
    elif cta["type"] in _NUT_MO_APP:
        gt["app_destination"] = _NUT_MO_APP[cta["type"]]
    elif cta.get("link") or link_du_phong:
        gt["link"] = cta.get("link") or link_du_phong
    if cta.get("lead_gen_form_id"):
        gt["lead_gen_form_id"] = cta["lead_gen_form_id"]
    return {"type": cta["type"], "value": gt} if gt else {"type": cta["type"]}


def _trang_po(po: object) -> str | None:
    return _id(po.get("page_id")) if isinstance(po, dict) else None


def _dung_mau(q: dict, nhom: dict, trang: str, ten: str) -> dict:
    """Creative gửi Meta, dựng theo nhóm quảng cáo (đích nhắn tin, Trang của nhóm, mục tiêu tối ưu)."""
    mau = q["creative"]
    loai = mau["type"]
    goal = str(nhom.get("optimization_goal") or "")
    dich = nhom.get("destination_type") if nhom.get("destination_type") in _NHAN_TIN else None
    tin = _NHAN_TIN.get(dich) if dich else None
    trang_nhom = _trang_po(nhom.get("promoted_object")) if dich else None
    if goal in _TIM_KHACH and dich == "MESSENGER":
        raise ValueError("Nhóm tìm khách hàng tiềm năng trong Messenger: Meta API không còn cho tạo quảng cáo loại này")
    chao = _chao_cho(mau["welcome_message"], dich) if mau.get("welcome_message") else None
    cr: dict = {"name": ten}
    if loai == "existing_post":
        trang_bai = mau["object_story_id"].split("_")[0]
        if trang_bai != trang:
            raise ValueError(f"Bài viết thuộc Trang {trang_bai}, khác Trang chạy quảng cáo {trang}")
        if trang_nhom and trang_bai != trang_nhom:
            raise ValueError(f"Bài viết thuộc Trang {trang_bai}, khác Trang nhận tin nhắn của nhóm ({trang_nhom})")
        cr["object_story_id"] = mau["object_story_id"]
        if q.get("instagram_user_id"):
            cr["instagram_user_id"] = q["instagram_user_id"]
        if tin and dich == "MESSENGER":
            cr["call_to_action"] = {"type": tin[0], "value": {"app_destination": tin[1]}}
        if mau.get("call_to_action"):
            if tin:
                raise ValueError(f"Nhóm nhắn tin ({dich}) tự gắn nút nhắn tin cho bài có sẵn - bỏ call_to_action")
            cta = mau["call_to_action"]
            if not cta.get("link") and not cta.get("lead_gen_form_id") and cta["type"] not in _NUT_KHONG_LINK:
                raise ValueError(f"Nút {cta['type']} của bài có sẵn cần call_to_action.link")
            cr["call_to_action"] = _nut(cta, None)
        if chao:
            cr["page_welcome_message"] = chao
    else:
        cta_vao = mau.get("call_to_action")
        if tin:
            if not cta_vao:
                cta_vao = {"type": tin[0]}
            else:
                app_khac = _NUT_MO_APP.get(cta_vao["type"])
                if app_khac and app_khac != tin[1]:
                    raise ValueError(f"Nút {cta_vao['type']} mở {app_khac}, không khớp nhóm đích {dich}")
                if cta_vao.get("lead_gen_form_id"):
                    raise ValueError("Nhóm nhắn tin không dùng biểu mẫu: bỏ call_to_action.lead_gen_form_id")
            if dich == "INSTAGRAM_DIRECT" and not q.get("instagram_user_id"):
                raise ValueError("Quảng cáo nhắn tin Instagram Direct cần instagram_user_id")
            if trang_nhom and trang != trang_nhom:
                raise ValueError(f"Trang {trang} khác Trang nhận tin nhắn của nhóm ({trang_nhom})")
        spec: dict = {"page_id": trang}
        if q.get("instagram_user_id"):
            spec["instagram_user_id"] = q["instagram_user_id"]
        app = tin[1] if tin else None
        if loai == "link":
            link = mau.get("link") or (tin[2] if tin else None)
            if not link and not tin:
                raise ValueError("Creative dạng link cần `link` (trang đích)")
            du_lieu: dict = {"link": link} if link else {}
            for vao, ra in (("message", "message"), ("headline", "name"), ("description", "description"),
                            ("image_hash", "image_hash"), ("image_url", "picture")):
                if mau.get(vao):
                    du_lieu[ra] = mau[vao]
            nut = _nut(cta_vao, link, app)
            khoa = "link_data"
        else:
            du_lieu = {"video_id": mau["video_id"]}
            for k in ("image_hash", "image_url", "message", "title"):
                if mau.get(k):
                    du_lieu[k] = mau[k]
            nut = _nut(cta_vao, mau.get("link"), app)
            khoa = "video_data"
        if nut:
            du_lieu["call_to_action"] = nut
        if chao:
            du_lieu["page_welcome_message"] = chao
        spec[khoa] = du_lieu
        cr["object_story_spec"] = spec
        if goal in _TIM_KHACH and not (mau.get("call_to_action") or {}).get("lead_gen_form_id"):
            raise ValueError("Nhóm tối ưu khách hàng tiềm năng cần call_to_action.lead_gen_form_id (biểu mẫu)")
    cr["degrees_of_freedom_spec"] = {"creative_features_spec": _tinh_nang(loai, q["advantage_creative_opt_in"])}
    if q.get("url_tags"):
        cr["url_tags"] = q["url_tags"]
    return cr


def _anh_bia(m: Meta, mau: dict, cr: dict) -> None:
    """Video không có ảnh bìa: dùng ảnh Meta tự cắt, chỉ khi video đã xử lý xong."""
    if mau["type"] != "video" or mau.get("image_hash") or mau.get("image_url"):
        return
    xong, anh = m.video_xong(mau["video_id"])
    if not xong:
        raise LoiNenTang("mang", f"Video {mau['video_id']} chưa xử lý xong trên Meta - thử lại sau ít phút "
                                 "hoặc đưa ảnh bìa (image_hash / image_url)")
    cr["object_story_spec"]["video_data"]["image_url"] = anh


_TRUONG_NHOM_QC = ("id,account_id,optimization_goal,destination_type,promoted_object,"
                   "campaign{id,objective,promoted_object}")


def tao_quang_cao(m: Meta, tai_khoan: str, nhom: str, c: dict, trang: str) -> tuple[str, str]:
    """Tạo creative rồi quảng cáo TẠM DỪNG trong nhóm có sẵn. Trả (mã quảng cáo, mã creative)."""
    q = kiem_quang_cao(c)
    nhom = _so_id(nhom, "nhóm")
    trang = _so_id(trang, "trang")
    nut_nhom = m._goi("GET", nhom, {"fields": _TRUONG_NHOM_QC})
    _cung_tai_khoan(m, nut_nhom, tai_khoan, "nhóm quảng cáo", nhom)
    cr = _dung_mau(q, nut_nhom, trang, f"{q['name']} - creative")
    _anh_bia(m, q["creative"], cr)
    act = m._act(tai_khoan)
    ma_mau = m._tao(f"{act}/adcreatives", cr)
    ma_qc = m._tao(f"{act}/ads", {"name": q["name"], "adset_id": nhom, "creative": {"creative_id": ma_mau},
                                  "status": "PAUSED"})
    return ma_qc, ma_mau


# ---- đổi nội dung quảng cáo đang có ------------------------------------------------------------------

_TRUONG_MAU = ("id,name,status,object_story_id,effective_object_story_id,object_story_spec,asset_feed_spec,"
               "product_set_id,call_to_action,page_welcome_message,url_tags,instagram_user_id,"
               "authorization_category,platform_customizations")
_TRUONG_QC_DOI = (
    "id,name,status,effective_status,account_id,"
    "adset{id,status,effective_status,destination_type,promoted_object,optimization_goal,is_dynamic_creative},"
    "campaign{id,status,effective_status,objective,smart_promotion_type,promoted_object},"
    f"creative{{{_TRUONG_MAU}}}"
)
_KHOA_LINK = ("link", "message", "name", "description", "caption", "image_hash", "picture", "call_to_action")
_KHOA_VIDEO = ("video_id", "image_hash", "image_url", "message", "title", "link_description", "call_to_action")
_SMART_CU = {"AUTOMATED_SHOPPING_ADS", "SMART_APP_PROMOTION"}
_KHOA_DOI = {"welcome_message", "creative", "creative_id", "instagram_user_id", "url_tags", "advantage_creative_opt_in"}


def _co_noi_dung(v: object) -> bool:
    if v in (None, ""):
        return False
    if isinstance(v, (list, dict)):
        return len(v) > 0
    return True


def _da_xoa(n: dict) -> str | None:
    for v in (n.get("status"), n.get("effective_status")):
        if v in ("ARCHIVED", "DELETED"):
            return str(v)
    return None


def _kiem_doi_duoc(ad: dict, nhom: dict, cd: dict, cu: dict | None) -> None:
    for cai_gi, nut in (("Quảng cáo", ad), ("Nhóm chứa quảng cáo", nhom), ("Chiến dịch chứa quảng cáo", cd)):
        tt = _da_xoa(nut)
        if tt:
            raise ValueError(f"{cai_gi} {nut.get('id', '?')} đang {tt} - Meta không cho đổi creative")
    if cd.get("smart_promotion_type") in _SMART_CU:
        raise ValueError("Chiến dịch Advantage+ mua sắm / ứng dụng kiểu cũ: Meta không còn cho sửa qua API")
    if nhom.get("is_dynamic_creative") is True:
        raise ValueError("Nhóm dùng Dynamic Creative: không đổi creative qua công cụ này")
    if cu and _co_noi_dung(cu.get("asset_feed_spec")):
        raise ValueError("Creative hiện tại có nhiều phương án nội dung (asset_feed_spec): "
                         "không thay được bằng creative thường")
    if (cu and _id(cu.get("product_set_id"))) or _id((nhom.get("promoted_object") or {}).get("product_set_id")):
        raise ValueError("Quảng cáo danh mục sản phẩm (catalog): không đổi creative qua công cụ này")


def _trang_mau(cr: dict | None) -> str | None:
    if not cr:
        return None
    spec = cr.get("object_story_spec")
    if isinstance(spec, dict) and _id(spec.get("page_id")):
        return _id(spec.get("page_id"))
    for k in ("object_story_id", "effective_object_story_id"):
        v = cr.get(k)
        if isinstance(v, str) and _BAI.match(v):
            return v.split("_")[0]
    return None


def _nut_messenger(cu: object) -> dict:
    """Giữ nút đang mở Messenger, còn lại dùng MESSAGE_PAGE."""
    o = cu if isinstance(cu, dict) else {}
    loai = o.get("type") if o.get("type") in NUT else None
    app = _NUT_MO_APP.get(loai) if loai else None
    gia_tri = o.get("value") if isinstance(o.get("value"), dict) else {}
    giu = loai is not None and (app == "MESSENGER" or (not app and gia_tri.get("app_destination") == "MESSENGER"))
    return {"type": loai if giu else "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}}


def _mau_chi_doi_chao(cu: dict | None, chao: str, tuy_chon: dict, ten: str) -> tuple[dict, str | None]:
    """Giữ nội dung creative hiện tại, chỉ thay lời chào. Trả (creative mới, Trang)."""
    if not cu:
        raise ValueError("Không đọc được creative hiện tại của quảng cáo")
    if _co_noi_dung(cu.get("platform_customizations")):
        raise ValueError("Creative hiện tại có tuỳ chỉnh theo vị trí (platform_customizations) - "
                         "dùng creative mới thay vì chỉ thêm lời chào")
    bai = cu.get("object_story_id")
    bai = bai if isinstance(bai, str) and _BAI.match(bai) else None
    spec = cu.get("object_story_spec") if isinstance(cu.get("object_story_spec"), dict) else {}
    khoa = "video_data" if isinstance(spec.get("video_data"), dict) else (
        "link_data" if isinstance(spec.get("link_data"), dict) else None)
    cr: dict = {"name": ten}
    if khoa:
        nguon = spec[khoa]
        if khoa == "link_data" and _co_noi_dung(nguon.get("child_attachments")):
            raise ValueError("Quảng cáo băng chuyền (carousel): không thể chỉ thêm lời chào")
        loai = "video" if khoa == "video_data" else "link"
        du_lieu = {k: copy.deepcopy(nguon[k]) for k in (_KHOA_VIDEO if loai == "video" else _KHOA_LINK)
                   if nguon.get(k) is not None}
        if du_lieu.get("image_hash"):
            du_lieu.pop("picture", None)
            du_lieu.pop("image_url", None)
        du_lieu["call_to_action"] = _nut_messenger(nguon.get("call_to_action"))
        du_lieu["page_welcome_message"] = chao
        ra_spec: dict = {}
        trang = _id(spec.get("page_id"))
        if trang:
            ra_spec["page_id"] = trang
        if _id(spec.get("instagram_user_id")):
            ra_spec["instagram_user_id"] = _id(spec.get("instagram_user_id"))
        ra_spec[khoa] = du_lieu
        cr["object_story_spec"] = ra_spec
    elif bai:
        loai = "existing_post"
        trang = bai.split("_")[0]
        cr["object_story_id"] = bai
        cr["call_to_action"] = _nut_messenger(cu.get("call_to_action"))
        cr["page_welcome_message"] = chao
        if _id(cu.get("instagram_user_id")):
            cr["instagram_user_id"] = _id(cu.get("instagram_user_id"))
    else:
        raise ValueError("Creative hiện tại không phải bài có sẵn hay ảnh / video + link - "
                         "không thể chỉ thêm lời chào; dùng creative mới")
    phan_loai = cu.get("authorization_category")
    if isinstance(phan_loai, str) and phan_loai not in ("", "NONE"):
        cr["authorization_category"] = phan_loai
    cr["degrees_of_freedom_spec"] = {"creative_features_spec": _tinh_nang(loai, tuy_chon["advantage_creative_opt_in"])}
    the = tuy_chon.get("url_tags") or (cu.get("url_tags") if isinstance(cu.get("url_tags"), str) else None)
    if the:
        cr["url_tags"] = the
    return cr, trang


def _kiem_chao_da_luu(m: Meta, ma: str, da_gui: str) -> None:
    """Đọc lại creative vừa tạo: Meta có thể trả creative cũ của cùng bài viết (không có lời chào)."""
    try:
        h = m._goi("GET", ma, {"fields": "id,page_welcome_message,object_story_spec"})
    except LoiNenTang as e:
        raise LoiNenTang(e.loai, f"Không đọc lại được creative {ma} để kiểm tra lời chào - CHƯA gắn vào quảng cáo; "
                                 f"thử lại với creative_id={ma}") from None
    co = _chao_trong(h)
    if _khoa_chao(co) != _khoa_chao(da_gui):
        raise LoiNenTang("tu_choi", f"Meta trả creative {ma} {'không có' if not co else 'có lời chào khác'} "
                                    "lời chào vừa gửi (có thể đã dùng lại creative cũ của bài viết) - "
                                    "CHƯA đổi quảng cáo; "
                                    "dùng creative mới dạng link / video kèm welcome_message")


def _gan_mau(m: Meta, quang_cao: str, ma_mau: str, *, moi_tao: bool) -> None:
    """POST /{ad} creative. Lỗi không rõ kết quả: đọc lại quảng cáo, đã nhận creative mới thì coi như xong."""
    try:
        m._goi("POST", quang_cao, {"creative": json.dumps({"creative_id": ma_mau})})
    except LoiNenTang as e:
        if e.loai == "mang":
            try:
                h = m._goi("GET", quang_cao, {"fields": "id,creative{id}"})
            except LoiNenTang:
                h = {}
            if _id((h.get("creative") or {}).get("id")) == ma_mau:
                return
        goi_y = f" Creative {ma_mau} đã tạo nhưng CHƯA gắn - thử lại với creative_id={ma_mau}." if moi_tao else ""
        raise LoiNenTang(e.loai, f"{e}{goi_y}") from None


def doi_noi_dung(m: Meta, tai_khoan: str, quang_cao: str, c: dict, trang: str) -> str:
    """Đổi nội dung quảng cáo đang có (giữ mã, trạng thái, số liệu). Trả mã creative quảng cáo dùng sau khi đổi.

    Đúng MỘT trong: welcome_message (giữ nội dung, chỉ thay lời chào - nhóm Messenger), creative (nội dung mới
    như tao_quang_cao) hoặc creative_id (creative có sẵn của cùng tài khoản). Không bật / tắt quảng cáo.
    """
    c = _dict(c, "thay đổi")
    _khong_la(c, _KHOA_DOI, "thay đổi")
    so_cach = sum(_co(c, k) for k in ("welcome_message", "creative", "creative_id"))
    if so_cach != 1:
        raise ValueError("Truyền đúng MỘT trong: welcome_message, creative hoặc creative_id")
    if not _co(c, "creative") and _co(c, "instagram_user_id"):
        raise ValueError("instagram_user_id chỉ dùng khi truyền creative mới")
    if _co(c, "creative_id") and (_co(c, "url_tags") or c.get("advantage_creative_opt_in")):
        raise ValueError("creative_id dùng nguyên creative có sẵn: không truyền url_tags / advantage_creative_opt_in")
    quang_cao = _so_id(quang_cao, "quảng cáo")
    trang = _so_id(trang, "trang")
    tuy_chon: dict = {}
    _doc_tuy_chon(c, tuy_chon)

    ad = m._goi("GET", quang_cao, {"fields": _TRUONG_QC_DOI})
    _cung_tai_khoan(m, ad, tai_khoan, "quảng cáo", quang_cao)
    nhom = ad.get("adset") if isinstance(ad.get("adset"), dict) else {}
    cd = ad.get("campaign") if isinstance(ad.get("campaign"), dict) else {}
    cu = ad.get("creative") if isinstance(ad.get("creative"), dict) else None
    _kiem_doi_duoc(ad, nhom, cd, cu)
    dich = nhom.get("destination_type") if nhom.get("destination_type") in _NHAN_TIN else None
    trang_nhom = _trang_po(nhom.get("promoted_object")) if dich else None
    ma_cu = _id((cu or {}).get("id"))

    def _kiem_trang(tr: str | None) -> None:
        if tr and trang_nhom and tr != trang_nhom:
            raise ValueError(f"Trang {tr} khác Trang nhận tin nhắn của nhóm ({trang_nhom})")
        if tr and tr != trang:
            raise ValueError(f"Creative thuộc Trang {tr}, khác Trang được chọn ({trang})")

    if _co(c, "creative_id"):
        ma = _so_id(c["creative_id"], "creative_id")
        if ma == ma_cu:  # quảng cáo đang dùng đúng creative này
            return ma
        dich_den = m._goi("GET", ma, {"fields": "id,account_id,status,asset_feed_spec,product_set_id,"
                                                "object_story_id,effective_object_story_id,object_story_spec"})
        _cung_tai_khoan(m, dich_den, tai_khoan, "creative", ma)
        if dich_den.get("status") == "DELETED":
            raise ValueError(f"Creative {ma} đã bị xoá")
        if _co_noi_dung(dich_den.get("asset_feed_spec")) or _id(dich_den.get("product_set_id")):
            raise ValueError("Creative này có nhiều phương án nội dung hoặc thuộc danh mục sản phẩm: không gắn được")
        _kiem_trang(_trang_mau(dich_den))
        _gan_mau(m, quang_cao, ma, moi_tao=False)
        return ma

    ten_qc = str(ad.get("name") or quang_cao)
    ten = f"{ten_qc[:300]} - creative {datetime.now():%Y-%m-%d %H:%M} · {secrets.token_hex(2)}"
    if _co(c, "welcome_message"):
        chao = _chao_cho(_doc_chao(c["welcome_message"]), dich)
        cr, tr = _mau_chi_doi_chao(cu, chao, tuy_chon, ten)
        _kiem_trang(tr)
    else:
        vao: dict = {"name": ten, "creative": c["creative"], **{k: c[k] for k in
                     ("url_tags", "instagram_user_id", "advantage_creative_opt_in") if _co(c, k)}}
        if "instagram_user_id" not in vao and _trang_mau(cu) == trang:  # cùng Trang: giữ tài khoản Instagram cũ
            cu_ = cu or {}
            ig = _id((cu_.get("object_story_spec") or {}).get("instagram_user_id")) or _id(cu_.get("instagram_user_id"))
            if ig:
                vao["instagram_user_id"] = ig
        q = kiem_quang_cao(vao)
        mau = q["creative"]
        cr = _dung_mau(q, {**nhom, "campaign": cd}, trang, ten)
        _anh_bia(m, mau, cr)
    da_gui = _chao_trong(cr)
    ma = m._tao(f"{m._act(tai_khoan)}/adcreatives", cr)
    if da_gui:
        _kiem_chao_da_luu(m, ma, da_gui)
    if ma != ma_cu:
        _gan_mau(m, quang_cao, ma, moi_tao=True)
    return ma
