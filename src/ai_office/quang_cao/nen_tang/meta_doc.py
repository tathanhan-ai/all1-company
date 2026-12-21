"""Đọc Meta: báo cáo, tra cứu tài sản, tải ảnh/video từ URL, đọc Trang (chỉ đọc). Chỉ urllib.

Tiền luôn là int theo đơn vị nhỏ nhất ISO 4217. Mã truy cập Trang chỉ nằm trong bộ nhớ (LRU nhỏ),
không ghi sổ, không trả ra ngoài. Bình luận / tin nhắn của khách đã ẩn danh và che sđt, email.
"""

from __future__ import annotations

import base64
import functools
import hashlib
import http.client
import ipaddress
import json
import re
import secrets
import socket
import ssl
import threading
import time
import unicodedata
import urllib.error
import urllib.parse
import urllib.request
from collections import OrderedDict
from datetime import date, datetime, timedelta, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from .chung import LoiNenTang
from .meta import KET_QUA_META, Meta, _chi_tu_meta

# =====================================================================================================
# Tiện ích chung
# =====================================================================================================

# Ký tự điều khiển, đảo chiều, vô hình, ký tự "tag": bỏ khỏi chữ lấy từ nền tảng (chống lệnh giấu).
_KY_TU_AN = re.compile(
    "[\x00-\x08\x0b-\x1f\x7f-\x9f\u061c\u200b\u200e\u200f\u202a-\u202e\u2066-\u2069\ufeff\u00ad"
    "\u2060-\u2064\ufe00-\ufe0f\ufff9-\ufffb\U000e0000-\U000e007f\U000e0100-\U000e01ef]"
)


def _s(v: object) -> str:
    if isinstance(v, bool) or v is None:
        return ""
    if isinstance(v, (str, int, float)):
        return str(v)
    return ""


def _so(v: object) -> float | None:
    if isinstance(v, bool) or v is None or v == "":
        return None
    try:
        so = float(str(v))
    except ValueError:
        return None
    return so if so == so and so not in (float("inf"), float("-inf")) else None


def _dem(v: object) -> int | None:
    """Số đếm (chuỗi "12" hay "12.0") -> int."""
    if isinstance(v, bool) or v is None or v == "":
        return None
    try:
        return int(Decimal(str(v)).to_integral_value(ROUND_HALF_UP))
    except (InvalidOperation, ValueError):
        return None


def _nhan(raw: object, toi_da: int = 64) -> str | None:
    """Nhãn một dòng lấy từ nền tảng: bỏ ký tự ẩn, gộp khoảng trắng, cắt kèm "…"."""
    if raw is None:
        return None
    s = re.sub(r"[\r\n\t]+", " ", str(raw))
    s = re.sub(r"\s+", " ", _KY_TU_AN.sub("", s)).strip()
    if not s:
        return None
    return s if len(s) <= toi_da else s[: toi_da - 1].rstrip() + "…"


def _sach(raw: object) -> str | None:
    """Chữ nhiều dòng (bài viết): chỉ bỏ ký tự ẩn."""
    return _KY_TU_AN.sub("", raw) if isinstance(raw, str) else None


def _cat(text: str | None, toi_da: int) -> tuple[str | None, bool]:
    if text is None:
        return None, False
    return (text[:toi_da] + "…", True) if len(text) > toi_da else (text, False)


def _gio_meta(s: str) -> datetime | None:
    """"2026-10-15T08:00:00+0000" -> datetime có múi giờ."""
    try:
        return datetime.fromisoformat(re.sub(r"([+-]\d{2})(\d{2})$", r"\1:\2", s))
    except (ValueError, TypeError):
        return None


def _lien_ket(m: Meta, duong: str, tham_so: dict[str, str] | None = None) -> str:
    url = f"{m._goc}/{m._v}/{duong}"
    return url + ("?" + urllib.parse.urlencode(tham_so) if tham_so else "")


def _post(m: Meta, duong: str, tham_so: dict[str, str], timeout: int) -> dict:
    """POST với thời gian chờ riêng (tải media lâu hơn lệnh thường)."""
    req = urllib.request.Request(
        _lien_ket(m, duong), data=urllib.parse.urlencode(tham_so).encode(), method="POST",
        headers={"Authorization": f"Bearer {m._token}", "Accept": "application/json",
                 "Content-Type": "application/x-www-form-urlencoded"})
    return m._gui(req, timeout)


def _ma_loi(e: LoiNenTang) -> int | None:
    k = re.match(r"Meta báo lỗi (\d+):", str(e))
    return int(k.group(1)) if k else None


# =====================================================================================================
# Báo cáo (get-report.ts + meta/report.ts)
# =====================================================================================================

_CAP_BAO_CAO = {"tai_khoan": "account", "chien_dich": "campaign", "nhom": "adset", "quang_cao": "ad"}
_TRUONG_MA = {
    "account": ["account_id", "account_name", "account_currency"],
    "campaign": ["account_currency", "campaign_id", "campaign_name"],
    "adset": ["account_currency", "campaign_id", "campaign_name", "adset_id", "adset_name"],
    "ad": ["account_currency", "campaign_id", "campaign_name", "adset_id", "adset_name", "ad_id", "ad_name"],
}
_TRUONG_CO_BAN = ["spend", "impressions", "reach", "frequency", "clicks", "inline_link_clicks", "ctr", "cpc", "cpm"]
_TRUONG_CHUYEN_DOI = ["actions", "action_values", "cost_per_action_type", "results", "cost_per_result"]
# Chỉ số riêng của Meta được phép xin thêm (không bao giờ xin cửa sổ 7d_view/28d_view).
_TRUONG_THEM = {
    "purchase_roas", "objective", "optimization_goal", "attribution_setting", "inline_link_click_ctr",
    "outbound_clicks", "website_purchase_roas", "conversions", "conversion_values",
    "video_play_actions", "video_thruplay_watched_actions", "cost_per_thruplay", "video_p25_watched_actions",
    "video_p50_watched_actions", "video_p75_watched_actions", "video_p95_watched_actions",
    "video_p100_watched_actions", "video_avg_time_watched_actions",
}
_TRUONG_XEP_HANG = {"quality_ranking", "engagement_rate_ranking", "conversion_rate_ranking"}  # chỉ cấp quảng cáo
# Danh sách {action_type: giá trị} tra theo tên hành động trần (vd add_to_cart).
_HOP_HANH_DONG = ("actions", "action_values", "cost_per_action_type", "conversions", "conversion_values")
# Giá trị là tiền (đơn vị chính của Meta) -> đổi sang đơn vị nhỏ nhất.
_HOP_TIEN = {"action_values", "cost_per_action_type", "conversion_values", "cost_per_thruplay"}
_KHOA_MA = {"account_id", "account_name", "account_currency", "campaign_id", "campaign_name", "adset_id",
            "adset_name", "ad_id", "ad_name", "date_start", "date_stop"}

_TRANG_THAI_CAP = {
    "campaign": ("ACTIVE", "PAUSED", "DELETED", "ARCHIVED", "IN_PROCESS", "WITH_ISSUES"),
    "adset": ("ACTIVE", "PAUSED", "DELETED", "CAMPAIGN_PAUSED", "ARCHIVED", "IN_PROCESS", "WITH_ISSUES"),
    "ad": ("ACTIVE", "PAUSED", "DELETED", "PENDING_REVIEW", "DISAPPROVED", "PREAPPROVED", "PENDING_BILLING_INFO",
           "CAMPAIGN_PAUSED", "ARCHIVED", "ADSET_PAUSED", "IN_PROCESS", "WITH_ISSUES"),
}
_TRANG_THAI_VI = {
    "dang_chay": ("ACTIVE",),
    "tam_dung": ("PAUSED", "CAMPAIGN_PAUSED", "ADSET_PAUSED"),
    "luu_tru": ("ARCHIVED",),
    "da_xoa": ("DELETED",),
    "cho_duyet": ("PENDING_REVIEW", "IN_PROCESS", "PREAPPROVED"),
    "bi_tu_choi": ("DISAPPROVED",),
    "co_van_de": ("WITH_ISSUES", "PENDING_BILLING_INFO"),
}
_KHOA_LOC = {"chien_dich", "nhom", "quang_cao", "trang_thai", "ten_chua", "chi_toi_thieu", "gom_da_xoa"}
_CHI_SO_XEP = {"chi", "hien_thi", "tiep_can", "tan_suat", "bam", "bam_lien_ket", "ctr", "cpc", "cpm",
               "ket_qua_toi_uu", "chi_phi_ket_qua_toi_uu", "gia_tri_don_hang"}

_TOI_DA_DONG = 2000  # chế độ sắp xếp / lọc chi tối thiểu: gom tối đa ngần này dòng rồi mới xếp
_CO_TRANG_GOM = 500
_TOI_DA_NGAY = 1100
# Báo cáo bất đồng bộ: chờ tối đa ngần này giây trong một lần gọi (sửa được khi thử).
_CHO_BAO_CAO_GIAY = 20.0
_NGHI_BAO_CAO_GIAY = 2.0


def _gia_tri_ket_qua(v: object) -> float | None:
    """`results` / `cost_per_result`: [{indicator, values:[{value}]}] -> giá trị đầu tiên."""
    if not isinstance(v, list) or not v or not isinstance(v[0], dict):
        return None
    dau = v[0]
    if isinstance(dau.get("values"), list):
        return _so(dau["values"][0].get("value")) if dau["values"] and isinstance(dau["values"][0], dict) else None
    return _so(dau.get("value"))


def _theo_loai(v: object) -> dict[str, object]:
    if not isinstance(v, list):
        return {}
    return {a["action_type"]: a.get("value") for a in v if isinstance(a, dict) and isinstance(a.get("action_type"), str)}


def _tien(v: object, tien_te: str) -> int | None:
    return None if _so(v) is None else _chi_tu_meta(v, tien_te)


def _gon_them(raw: dict, tien_te: str) -> dict[str, object]:
    """Mọi giá trị riêng của Meta (không phải mã, không phải chỉ số cơ bản); danh sách hành động -> {loại: giá trị}."""
    ra: dict[str, object] = {}
    for k, v in raw.items():
        if k in _KHOA_MA or k in _TRUONG_CO_BAN:
            continue
        if isinstance(v, list) and v and all(isinstance(a, dict) and isinstance(a.get("action_type"), str) for a in v):
            ra[k] = {a["action_type"]: (_tien(a.get("value"), tien_te) if k in _HOP_TIEN else _so(a.get("value")))
                     for a in v}
        elif k == "cost_per_thruplay":
            ra[k] = _tien(v, tien_te)
        else:
            ra[k] = v
    return ra


def _chon_them(them: dict[str, object], ten: list[str]) -> dict[str, object]:
    """Chỉ các chỉ số riêng đã xin: khoá trên cùng, đường chấm (actions.add_to_cart) hoặc tên hành động trần."""
    ra: dict[str, object] = {}
    for t in ten:
        if t in them:
            ra[t] = them[t]
            continue
        if "." in t:
            hop, _, con = t.partition(".")
            h = them.get(hop)
            ra[t] = h.get(con) if isinstance(h, dict) else None
            continue
        thay = False
        for hop in _HOP_HANH_DONG:
            h = them.get(hop)
            if isinstance(h, dict) and t in h:
                ra[f"{hop}.{t}"] = h[t]
                thay = True
        if not thay:
            ra[t] = None
    return ra


def _chuan_hoa_dong(raw: dict, cap: str, tien_te_tk: str, theo_ngay: bool, them_ten: list[str] | None) -> dict:
    tien_te = str(raw.get("account_currency") or tien_te_tk).upper()
    d: dict = {"cap": cap, "tien_te": tien_te}
    if theo_ngay:
        d["ngay"] = _s(raw.get("date_start")) or None
    if cap == "tai_khoan":
        d["tai_khoan"] = _s(raw.get("account_id")) or None
        d["ten_tai_khoan"] = _s(raw.get("account_name")) or None
    else:
        d["chien_dich"] = _s(raw.get("campaign_id")) or None
        d["ten_chien_dich"] = _s(raw.get("campaign_name")) or None
    if cap in ("nhom", "quang_cao"):
        d["nhom"] = _s(raw.get("adset_id")) or None
        d["ten_nhom"] = _s(raw.get("adset_name")) or None
    if cap == "quang_cao":
        d["quang_cao"] = _s(raw.get("ad_id")) or None
        d["ten_quang_cao"] = _s(raw.get("ad_name")) or None
    chi = _chi_tu_meta(raw.get("spend") or "0", tien_te)
    ctr = _so(raw.get("ctr"))
    d.update({
        "chi": chi, "hien_thi": _dem(raw.get("impressions")) or 0, "tiep_can": _dem(raw.get("reach")),
        "tan_suat": _so(raw.get("frequency")), "bam": _dem(raw.get("clicks")) or 0,
        "bam_lien_ket": _dem(raw.get("inline_link_clicks")) or 0,
        "ctr": round(ctr, 4) if ctr is not None else None,  # Meta đã trả phần trăm
        "cpc": _tien(raw.get("cpc"), tien_te), "cpm": _tien(raw.get("cpm"), tien_te),
    })
    hd = _theo_loai(raw.get("actions"))
    gt = _theo_loai(raw.get("action_values"))
    # Các loại chồng nhau: lấy loại đầu tiên có mặt, không cộng (như meta.so_lieu).
    kq = {loai: next((_dem(hd[t]) or 0 for t in ds if t in hd), 0) for loai, ds in KET_QUA_META.items()}
    d["ket_qua"] = kq
    d["chi_phi_moi_ket_qua"] = {loai: (round(chi / n) if n > 0 else None) for loai, n in kq.items()}
    toi_uu = _gia_tri_ket_qua(raw.get("results"))
    d["ket_qua_toi_uu"] = int(toi_uu) if toi_uu is not None else None
    cp = _gia_tri_ket_qua(raw.get("cost_per_result"))
    d["chi_phi_ket_qua_toi_uu"] = _chi_tu_meta(cp, tien_te) if cp is not None else None
    gia_tri = next((gt[t] for t in KET_QUA_META["don_hang"] if t in gt), None)
    d["gia_tri_don_hang"] = _tien(gia_tri, tien_te) or 0
    if them_ten:
        d["them"] = _chon_them(_gon_them(raw, tien_te), them_ten)
    return d


def _gia_tri_xep(dong: dict, khoa: str) -> float | None:
    if khoa in KET_QUA_META:
        return dong["ket_qua"].get(khoa)
    if khoa.startswith("chi_phi_") and khoa[8:] in KET_QUA_META:
        return dong["chi_phi_moi_ket_qua"].get(khoa[8:])
    v = dong.get(khoa)
    return v if isinstance(v, (int, float)) else None


def _tong_theo_tien_te(dong: list[dict]) -> dict[str, dict]:
    """Cộng riêng từng loại tiền (không bao giờ cộng chéo). Tỷ lệ tính lại từ tổng; tiếp cận không cộng được."""
    nhom: dict[str, dict] = {}
    for d in dong:
        g = nhom.setdefault(d["tien_te"], {"dong": 0, "chi": 0, "hien_thi": 0, "bam": 0, "bam_lien_ket": 0,
                                           "ket_qua": {k: 0 for k in KET_QUA_META}, "ket_qua_toi_uu": None,
                                           "gia_tri_don_hang": 0})
        g["dong"] += 1
        for k in ("chi", "hien_thi", "bam", "bam_lien_ket", "gia_tri_don_hang"):
            g[k] += d.get(k) or 0
        for k, v in d["ket_qua"].items():
            g["ket_qua"][k] += v
        if d.get("ket_qua_toi_uu") is not None:
            g["ket_qua_toi_uu"] = (g["ket_qua_toi_uu"] or 0) + d["ket_qua_toi_uu"]
    for g in nhom.values():
        chi, ht, bam = g["chi"], g["hien_thi"], g["bam"]
        g["ctr"] = round(bam / ht * 100, 4) if ht else None
        g["cpc"] = round(chi / bam) if bam else None
        g["cpm"] = round(chi * 1000 / ht) if ht else None
        g["chi_phi_moi_ket_qua"] = {k: (round(chi / n) if n else None) for k, n in g["ket_qua"].items()}
        toi_uu = g["ket_qua_toi_uu"]
        g["chi_phi_ket_qua_toi_uu"] = round(chi / toi_uu) if toi_uu else None
    return dict(sorted(nhom.items()))


def _ma_hoa(o: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(o, separators=(",", ":")).encode()).decode().rstrip("=")


def _giai_ma(s: str) -> dict | None:
    try:
        o = json.loads(base64.urlsafe_b64decode(s + "=" * (-len(s) % 4)).decode())
    except (ValueError, UnicodeDecodeError):
        return None
    return o if isinstance(o, dict) else None


def _loi_con_tro() -> LoiNenTang:
    return LoiNenTang("tu_choi", "Con trỏ không hợp lệ hoặc không khớp truy vấn. Gọi lại từ đầu, không kèm con trỏ.")


def _doc_con_tro(s: str, fp: str) -> dict:
    c = _giai_ma(s)
    if not c or c.get("v") != 1 or c.get("fp") != fp or c.get("m") not in ("q", "r", "s"):
        raise _loi_con_tro()
    run = c.get("r")
    if run is not None and not (isinstance(run, str) and re.fullmatch(r"\d{1,30}", run)):
        raise _loi_con_tro()
    if c["m"] == "r" and run is None:
        raise _loi_con_tro()
    if c["m"] == "s" and not (isinstance(c.get("o"), int) and c["o"] >= 0):
        raise _loi_con_tro()
    if c.get("a") is not None and not isinstance(c.get("a"), str):
        raise _loi_con_tro()
    return c


def _qua_nhieu_du_lieu(e: LoiNenTang) -> bool:
    msg = str(e)
    return _ma_loi(e) == 1 or "reduce the amount of data" in msg.lower()


def _bao_cao_nang(cap_meta: str, theo_ngay: bool, so_ngay: int) -> bool:
    """Truy vấn dễ quá giờ khi chạy đồng bộ: đi thẳng đường bất đồng bộ."""
    if not theo_ngay:
        return cap_meta == "ad" and so_ngay > 366
    if cap_meta == "ad":
        return so_ngay > 31
    if cap_meta == "adset":
        return so_ngay > 92
    return so_ngay > 366


def _doc_loc(loc: dict | None, cap_meta: str, canh_bao: list[str]) -> tuple[list[dict], int | None]:
    loc = loc or {}
    if not isinstance(loc, dict):
        raise LoiNenTang("tu_choi", "Bộ lọc phải là dict")
    la = set(loc) - _KHOA_LOC
    if la:
        raise LoiNenTang("tu_choi", f"Bộ lọc lạ: {', '.join(sorted(la))}")
    loc_meta: list[dict] = []
    for khoa, truong in (("chien_dich", "campaign.id"), ("nhom", "adset.id"), ("quang_cao", "ad.id")):
        ds = loc.get(khoa)
        if ds:
            if not isinstance(ds, list) or len(ds) > 100 or not all(re.fullmatch(r"\d{1,30}", str(x)) for x in ds):
                raise LoiNenTang("tu_choi", f"Bộ lọc {khoa} phải là danh sách mã số (tối đa 100)")
            loc_meta.append({"field": truong, "operator": "IN", "value": [str(x) for x in ds]})
    trang_thai = loc.get("trang_thai") or []
    ten_chua = loc.get("ten_chua")
    if ten_chua is not None and (not isinstance(ten_chua, str) or len(ten_chua) > 200):
        raise LoiNenTang("tu_choi", "ten_chua phải là chuỗi tối đa 200 ký tự")
    if cap_meta == "account":
        if trang_thai or ten_chua:
            canh_bao.append("Bộ lọc trạng thái/tên không áp dụng cho báo cáo cấp tài khoản.")
    else:
        hop_le = _TRANG_THAI_CAP[cap_meta]
        if trang_thai:
            if not isinstance(trang_thai, list):
                raise LoiNenTang("tu_choi", "trang_thai phải là danh sách")
            tho: list[str] = []
            for t in trang_thai:
                t = str(t)
                if t in _TRANG_THAI_VI:
                    tho.extend(_TRANG_THAI_VI[t])
                elif t.upper() in _TRANG_THAI_CAP["ad"]:
                    tho.append(t.upper())
                else:
                    raise LoiNenTang("tu_choi", f"Trạng thái lạ: {t}")
            tho = [t for t in dict.fromkeys(tho) if t in hop_le]
            if not tho:
                raise LoiNenTang("tu_choi", "Trạng thái đã chọn không áp dụng cho cấp này trên Meta")
            loc_meta.append({"field": f"{cap_meta}.effective_status", "operator": "IN", "value": tho})
        elif loc.get("gom_da_xoa"):
            loc_meta.append({"field": f"{cap_meta}.effective_status", "operator": "IN", "value": list(hop_le)})
        else:
            canh_bao.append("Mặc định Meta không trả đối tượng đã xoá/lưu trữ (DELETED/ARCHIVED) - tổng chi có thể "
                            "thấp hơn báo cáo cấp tài khoản (bật gom_da_xoa để lấy đủ).")
        if ten_chua:
            loc_meta.append({"field": f"{cap_meta}.name", "operator": "CONTAIN", "value": ten_chua})
    chi_min = loc.get("chi_toi_thieu")
    if chi_min is not None and (isinstance(chi_min, bool) or not isinstance(chi_min, int) or chi_min < 0):
        raise LoiNenTang("tu_choi", "chi_toi_thieu là số nguyên ≥ 0 (đơn vị nhỏ nhất của tiền tệ)")
    return loc_meta, chi_min


def _doc_sap_xep(sap_xep: str | None) -> tuple[str, bool] | None:
    """"chi" hoặc "-chi" = giảm dần, "+chi" = tăng dần."""
    if not sap_xep:
        return None
    tang = sap_xep.startswith("+")
    khoa = sap_xep.lstrip("+-")
    hop_le = _CHI_SO_XEP | set(KET_QUA_META) | {f"chi_phi_{k}" for k in KET_QUA_META}
    if khoa not in hop_le:
        raise LoiNenTang("tu_choi", f"Không sắp xếp được theo {khoa}")
    return khoa, tang


def bao_cao(
    m: Meta, tai_khoan: str, cap: str, tu: date, den: date, *, theo_ngay: bool = False,
    chi_so_them: list[str] | None = None, loc: dict | None = None, sap_xep: str | None = None,
    con_tro: str | None = None, gioi_han: int = 200,
) -> dict:
    """Báo cáo số liệu theo cấp. Trả {"dong", "tong_theo_tien_te", "con_tro_tiep", "pham_vi_tong", "canh_bao"}.

    loc: chien_dich / nhom / quang_cao (danh sách mã), trang_thai (dang_chay, tam_dung, luu_tru, da_xoa, cho_duyet,
    bi_tu_choi, co_van_de hoặc giá trị effective_status), ten_chua, chi_toi_thieu (đơn vị nhỏ nhất), gom_da_xoa.
    sap_xep: tên chỉ số ("chi", "-ctr" giảm dần, "+cpc" tăng dần; "tin_nhan", "chi_phi_tin_nhan"…), xếp trên tối đa
    2000 dòng. chi_so_them: chỉ số riêng của Meta (vd add_to_cart, video_p75_watched_actions, actions.lead).
    """
    if cap not in _CAP_BAO_CAO:
        raise LoiNenTang("tu_choi", f"Cấp báo cáo lạ: {cap}")
    if tu > den:
        raise LoiNenTang("tu_choi", "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")
    so_ngay = (den - tu).days + 1
    if so_ngay > _TOI_DA_NGAY:
        raise LoiNenTang("tu_choi", f"Khoảng ngày tối đa {_TOI_DA_NGAY} ngày")
    gioi_han = min(max(int(gioi_han or 1), 1), 500)
    cap_meta = _CAP_BAO_CAO[cap]
    act = m._act(tai_khoan)
    canh_bao: list[str] = []

    them_ten: list[str] | None = None
    truong = [*_TRUONG_MA[cap_meta], *_TRUONG_CO_BAN, *_TRUONG_CHUYEN_DOI]
    if chi_so_them:
        if len(chi_so_them) > 50 or not all(isinstance(t, str) and re.fullmatch(r"[a-z0-9_.]{1,80}", t)
                                            for t in chi_so_them):
            raise LoiNenTang("tu_choi", "chi_so_them: tối đa 50 tên, chỉ gồm a-z 0-9 _ .")
        them_ten = list(dict.fromkeys(chi_so_them))
        for t in them_ten:
            if t in _TRUONG_XEP_HANG:
                if cap_meta != "ad":
                    raise LoiNenTang("tu_choi", f"{t} chỉ có ở cấp quảng cáo")
                truong.append(t)
            elif t in _TRUONG_THEM:
                truong.append(t)
            elif "." in t and t.partition(".")[0] in _TRUONG_THEM:
                truong.append(t.partition(".")[0])
    truong = list(dict.fromkeys(truong))

    loc_meta, chi_min = _doc_loc(loc, cap_meta, canh_bao)
    sap = _doc_sap_xep(sap_xep)
    che_do_xep = sap is not None or chi_min is not None
    tien_te = m._loai_tien(tai_khoan)
    if den >= date.today() - timedelta(days=1):
        canh_bao.append("Số liệu hôm nay/hôm qua chưa chốt; chuyển đổi có thể còn thay đổi tới 28 ngày.")

    tham_so: dict[str, str] = {
        "level": cap_meta, "fields": ",".join(truong),
        "time_range": json.dumps({"since": tu.isoformat(), "until": den.isoformat()}),
        "time_increment": "1" if theo_ngay else "all_days",
    }
    if loc_meta:
        tham_so["filtering"] = json.dumps(loc_meta, ensure_ascii=False)

    fp = hashlib.sha256(json.dumps(
        [act, cap, tu.isoformat(), den.isoformat(), theo_ngay, them_ten, loc or None, sap_xep],
        sort_keys=True, ensure_ascii=False, default=str).encode()).hexdigest()[:16]
    ct = _doc_con_tro(con_tro, fp) if con_tro else None

    def ma_con_tro(**k: object) -> str:
        return _ma_hoa({"v": 1, "fp": fp, **k})

    def ket_qua(dong: list[dict], tong: list[dict], tiep: str | None, pham_vi: str) -> dict:
        tt = {d["tien_te"] for d in dong}
        if any(t != tien_te for t in tt):
            canh_bao.append(f"Meta trả tiền tệ {', '.join(sorted(tt))} khác tiền tệ tài khoản {tien_te}.")
        if pham_vi == "trang":
            canh_bao.append("tong_theo_tien_te chỉ tính trên các dòng của trang này.")
        return {"dong": dong, "tong_theo_tien_te": _tong_theo_tien_te(tong), "con_tro_tiep": tiep,
                "pham_vi_tong": pham_vi, "canh_bao": canh_bao}

    def cho_tao(run: str) -> dict:
        canh_bao.append("Meta đang tạo báo cáo lớn (bất đồng bộ). Gọi lại với con_tro_tiep sau ít phút.")
        return {"dong": [], "tong_theo_tien_te": {}, "con_tro_tiep": ma_con_tro(m="r", r=run, a=None),
                "pham_vi_tong": "trang", "canh_bao": canh_bao}

    def doc_trang(run: str | None, sau: str | None, so: int) -> tuple[list[dict], str | None]:
        duong = f"{run}/insights" if run else f"{act}/insights"
        ts = {"limit": str(so)} if run else {**tham_so, "limit": str(so)}
        if sau:
            ts["after"] = sau
        d = m._goi("GET", duong, ts)
        trang = d.get("paging") or {}
        tiep = (trang.get("cursors") or {}).get("after") if trang.get("next") else None
        return [h for h in d.get("data") or [] if isinstance(h, dict)], (str(tiep) if tiep else None)

    def tao_moi() -> tuple[str, bool]:
        kq = m._goi("POST", f"{act}/insights", tham_so)
        run = str(kq.get("report_run_id") or "")
        if not re.fullmatch(r"\d{1,30}", run):
            raise LoiNenTang("mang", "Meta không tạo được báo cáo bất đồng bộ")
        canh_bao.append("Báo cáo lớn nên được tạo bất đồng bộ trên Meta.")
        return run, _cho_bao_cao(m, run)

    run: str | None = ct.get("r") if ct else None
    if run:
        # Mã báo cáo lấy từ con trỏ phải thuộc đúng tài khoản này.
        chu = str(m._goi("GET", run, {"fields": "account_id"}).get("account_id") or "").removeprefix("act_")
        if not chu or chu != act[4:]:
            raise _loi_con_tro()
        if ct["m"] == "r" and not ct.get("a") and not _cho_bao_cao(m, run):
            return cho_tao(run)
    elif ct is None and _bao_cao_nang(cap_meta, theo_ngay, so_ngay):
        run, xong = tao_moi()
        if not xong:
            return cho_tao(run)

    if che_do_xep:
        def gom(run_: str | None) -> tuple[list[dict], bool]:
            ra: list[dict] = []
            sau: str | None = None
            while True:
                data, tiep = doc_trang(run_, sau, _CO_TRANG_GOM)
                ra.extend(data)
                if not tiep or tiep == sau or len(ra) >= _TOI_DA_DONG:
                    return ra[:_TOI_DA_DONG], bool(tiep) and tiep != sau or len(ra) > _TOI_DA_DONG
                sau = tiep

        try:
            tho, bi_cat = gom(run)
        except LoiNenTang as e:
            if run or ct is not None or not _qua_nhieu_du_lieu(e):
                raise
            run, xong = tao_moi()
            if not xong:
                return cho_tao(run)
            tho, bi_cat = gom(run)
        if bi_cat:
            canh_bao.append(f"Chỉ lọc/sắp xếp trong {_TOI_DA_DONG} dòng đầu tiên; thu hẹp phạm vi để đủ kết quả.")
        dong = [_chuan_hoa_dong(h, cap, tien_te, theo_ngay, them_ten) for h in tho]
        if chi_min is not None:
            dong = [d for d in dong if d["chi"] >= chi_min]
        if sap:
            khoa, tang = sap
            co = [d for d in dong if _gia_tri_xep(d, khoa) is not None]
            khong = [d for d in dong if _gia_tri_xep(d, khoa) is None]
            co.sort(key=lambda d: _gia_tri_xep(d, khoa), reverse=not tang)
            dong = co + khong  # thiếu số liệu thì xếp cuối
        bat_dau = ct.get("o", 0) if ct and ct["m"] == "s" else 0
        trang = dong[bat_dau: bat_dau + gioi_han]
        sau_cung = bat_dau + len(trang)
        tiep = ma_con_tro(m="s", o=sau_cung, r=run) if sau_cung < len(dong) else None
        return ket_qua(trang, dong, tiep, "gioi_han_2000" if bi_cat else "tat_ca")

    sau = ct.get("a") if ct else None
    try:
        data, tiep = doc_trang(run, sau, gioi_han)
    except LoiNenTang as e:
        if run or ct is not None or not _qua_nhieu_du_lieu(e):
            raise
        run, xong = tao_moi()  # lỗi "quá nhiều dữ liệu" không gửi lại đồng bộ
        if not xong:
            return cho_tao(run)
        data, tiep = doc_trang(run, None, gioi_han)
    dong = [_chuan_hoa_dong(h, cap, tien_te, theo_ngay, them_ten) for h in data]
    ma_tiep = (ma_con_tro(m="r", r=run, a=tiep) if run else ma_con_tro(m="q", a=tiep)) if tiep else None
    return ket_qua(dong, dong, ma_tiep, "tat_ca" if ct is None and ma_tiep is None else "trang")


def _cho_bao_cao(m: Meta, run: str) -> bool:
    """Chờ báo cáo bất đồng bộ xong (True) hoặc hết thời gian chờ của lần gọi này (False)."""
    het = time.monotonic() + _CHO_BAO_CAO_GIAY
    nghi = _NGHI_BAO_CAO_GIAY
    while True:
        st = m._goi("GET", run, {"fields": "async_status,async_percent_completion,error_code,error_message"})
        tt = str(st.get("async_status") or "")
        if tt == "Job Completed" and (_so(st.get("async_percent_completion")) or 100) >= 100:
            return True
        if tt in ("Job Failed", "Job Skipped"):
            raise LoiNenTang("tu_choi", "Meta không tạo được báo cáo. Hãy thu hẹp khoảng ngày hoặc cấp báo cáo rồi thử lại.")
        if time.monotonic() + nghi > het:
            return False
        time.sleep(nghi)
        nghi = min(nghi * 1.5, 10.0)


# =====================================================================================================
# Tra cứu tài sản phụ (meta/lookup.ts)
# =====================================================================================================

_LOAI_TRA_CUU = ("pages", "pixels", "instagram_accounts", "locations", "interests", "languages",
                 "conversion_events", "custom_audiences", "live_videos")
_TRUONG_LIVE = ("id,title,description,status,creation_time,broadcast_start_time,planned_start_time,permalink_url,"
                "live_views,video{id}")
_DOC_NUT_LIVE = 10


def _loc_ten(muc: list[dict], tu_khoa: str, gioi_han: int) -> list[dict]:
    k = tu_khoa.strip().lower()
    ra = [x for x in muc if k in x["ten"].lower() or x["ma"] == k] if k else muc
    return ra[:gioi_han]


def _trang_quang_cao(m: Meta, act: str) -> list[dict]:
    """Trang tài khoản này chạy quảng cáo được: promote_pages + Trang của me/accounts có quyền ADVERTISE."""
    ra: list[dict] = []
    thay: set[str] = set()

    def them(p: dict, nguon: str) -> None:
        ma = _s(p.get("id"))
        if ma and ma not in thay:
            thay.add(ma)
            ra.append({"ma": ma, "ten": _s(p.get("name")), "them": {
                "the_loai": p.get("category"), "da_xuat_ban": p.get("is_published"), "nguon": nguon}})

    for p in m._trang(f"{act}/promote_pages", {"fields": "id,name,category,is_published", "limit": "100"})[:500]:
        them(p, "promote_pages")
    try:
        cua_toi = m._trang("me/accounts", {"fields": "id,name,category,is_published,tasks", "limit": "100"})
    except LoiNenTang as e:
        if e.loai != "tu_choi":  # token hệ thống / thiếu pages_show_list: promote_pages là đủ
            raise
        cua_toi = []
    for p in cua_toi[:500]:
        if isinstance(p.get("tasks"), list) and "ADVERTISE" in p["tasks"]:
            them(p, "me_accounts")
    return ra


def tra_cuu(m: Meta, tai_khoan: str, loai: str, tu_khoa: str = "", gioi_han: int = 25, *, trang: str = "") -> list[dict]:
    """Tài sản phụ để tạo quảng cáo. Mỗi mục {"ma", "ten", "them"}. live_videos cần `trang` (mã Trang)."""
    if loai not in _LOAI_TRA_CUU:
        raise LoiNenTang("tu_choi", f"Loại tra cứu lạ: {loai}")
    gioi_han = min(max(int(gioi_han or 1), 1), 200)
    act = m._act(tai_khoan)
    q = (tu_khoa or "").strip()

    def can_q() -> str:
        if not q:
            raise LoiNenTang("tu_choi", "Cần từ khoá tìm kiếm")
        return q

    if loai == "pages":
        return _loc_ten(_trang_quang_cao(m, act), q, gioi_han)
    if loai == "pixels":
        hang = m._trang(f"{act}/adspixels", {"fields": "id,name,last_fired_time,is_unavailable", "limit": "100"})
        muc = [{"ma": _s(p.get("id")), "ten": _s(p.get("name")), "them": {
            "lan_cuoi_ban": p.get("last_fired_time"), "khong_dung_duoc": p.get("is_unavailable")}} for p in hang[:500]]
        return _loc_ten(muc, q, gioi_han)
    if loai == "instagram_accounts":
        hang = m._trang(f"{act}/instagram_accounts", {"fields": "id,username", "limit": "100"})
        muc = [{"ma": _s(p.get("id")), "ten": _s(p.get("username")) or _s(p.get("id")),
                "them": {"ten_dang_nhap": p.get("username")}} for p in hang[:500]]
        return _loc_ten(muc, q, gioi_han)
    if loai == "custom_audiences":
        hang = m._trang(f"{act}/customaudiences", {
            "fields": "id,name,subtype,approximate_count_lower_bound,approximate_count_upper_bound,"
                      "delivery_status,operation_status", "limit": "200"})
        muc = [{"ma": _s(a.get("id")), "ten": _s(a.get("name")), "them": {
            "loai_con": a.get("subtype"), "uoc_tinh_tu": a.get("approximate_count_lower_bound"),
            "uoc_tinh_den": a.get("approximate_count_upper_bound"), "tinh_trang": a.get("delivery_status")}}
            for a in hang[:2000]]
        return _loc_ten(muc, q, gioi_han)
    if loai == "conversion_events":
        hang = m._trang(f"{act}/customconversions",
                        {"fields": "id,name,custom_event_type,rule,is_archived", "limit": "100"})
        muc = [{"ma": _s(c.get("id")), "ten": _s(c.get("name")), "them": {"loai_su_kien": c.get("custom_event_type")}}
               for c in hang[:500] if c.get("is_archived") is not True]
        return _loc_ten(muc, q, gioi_han)
    if loai == "interests":
        d = m._goi("GET", "search", {"type": "adinterest", "q": can_q(), "limit": str(gioi_han), "locale": "vi_VN"})
        return [{"ma": _s(i.get("id")), "ten": _s(i.get("name")), "them": {
            "quy_mo_tu": i.get("audience_size_lower_bound"), "quy_mo_den": i.get("audience_size_upper_bound"),
            "duong_dan": i.get("path"), "chu_de": i.get("topic")}} for i in (d.get("data") or [])][:gioi_han]
    if loai == "locations":
        d = m._goi("GET", "search", {"type": "adgeolocation", "q": can_q(),
                                     "location_types": json.dumps(["country", "region", "city"]),
                                     "limit": str(gioi_han), "locale": "vi_VN"})
        ra = []
        for l in d.get("data") or []:
            # Quốc gia dùng country_code (vd VN); tỉnh/thành, thành phố dùng key trong targeting.
            ma = _s(l.get("country_code") or l.get("key")) if l.get("type") == "country" else _s(l.get("key"))
            ten = ", ".join(x for x in (_s(l.get("name")), _s(l.get("region")), _s(l.get("country_name"))) if x)
            ra.append({"ma": ma, "ten": ten, "them": {"loai": l.get("type"), "key": l.get("key"),
                                                      "ma_quoc_gia": l.get("country_code"),
                                                      "chon_vung": l.get("supports_region")}})
        return ra[:gioi_han]
    if loai == "languages":
        d = m._goi("GET", "search", {"type": "adlocale", "q": can_q(), "limit": str(gioi_han)})
        return [{"ma": _s(l.get("key")), "ten": _s(l.get("name")), "them": {}} for l in d.get("data") or []][:gioi_han]
    return _video_truc_tiep(m, act, trang, q, gioi_han)


def _video_truc_tiep(m: Meta, act: str, trang: str, q: str, gioi_han: int) -> list[dict]:
    trang = (trang or "").strip()
    if not re.fullmatch(r"\d{1,30}", trang):
        raise LoiNenTang("tu_choi", "live_videos cần mã Trang (chỉ gồm chữ số); tra pages để lấy")
    # Chỉ Trang tài khoản này được chạy quảng cáo (cùng luật với tạo quảng cáo).
    if not any(p["ma"] == trang for p in _trang_quang_cao(m, act)):
        raise LoiNenTang("tu_choi", f"Trang {trang} không dùng được để chạy quảng cáo với tài khoản này")
    d = m._goi("GET", f"{trang}/live_videos", {"fields": _TRUONG_LIVE, "limit": str(min(gioi_han, 100))})
    muc: list[dict] = []
    for v in d.get("data") or []:
        ma_video = _s((v.get("video") or {}).get("id")) if isinstance(v.get("video"), dict) else ""
        if not re.fullmatch(r"\d+", ma_video):
            continue
        tao = _nhan(v.get("creation_time"), 40)
        ten = (_nhan(v.get("title"), 200) or _nhan(v.get("description"), 120)
               or f"Video trực tiếp {tao or ''}".strip())
        lk = _nhan(v.get("permalink_url"), 500) or ""
        luot = v.get("live_views")
        muc.append({"ma": f"{trang}_{ma_video}", "ten": ten, "them": {
            "object_story_id": f"{trang}_{ma_video}", "ma_live": _nhan(v.get("id"), 40), "ma_video": ma_video,
            "trang_thai": _nhan(v.get("status"), 40), "bat_dau_phat": _nhan(v.get("broadcast_start_time"), 40),
            "hen_phat": _nhan(v.get("planned_start_time"), 40), "tao_luc": tao,
            "luot_xem": luot if isinstance(luot, (int, float)) and not isinstance(luot, bool) else None,
            "lien_ket": (_nhan(f"https://www.facebook.com{lk}", 500) if lk.startswith("/") else lk) or None}})
    # Nút đang gắn trên bài live (đọc bằng mã Trang, tối đa 10 bài đầu).
    for x in muc[:_DOC_NUT_LIVE]:
        try:
            p = _goi_trang(m, trang, x["ma"], {"fields": "id,call_to_action"}, "bai_viet")
        except LoiNenTang as e:
            if e.loai == "xac_thuc":
                raise
            continue
        cta = p.get("call_to_action") if isinstance(p.get("call_to_action"), dict) else {}
        loai_nut = _nhan(cta.get("type"), 40)
        gia_tri = cta.get("value") if isinstance(cta.get("value"), dict) else {}
        x["them"]["nut_tren_bai"] = {"loai": loai_nut, "lien_ket": _nhan(gia_tri.get("link"), 500)} if loai_nut else None
    return _loc_ten(muc, q, gioi_han)


# =====================================================================================================
# Tải ảnh / video từ URL (meta/media.ts + bộ lọc SSRF platforms/net/ssrf.ts)
# =====================================================================================================

_ANH_TOI_DA = 30 * 1024 * 1024
_VIDEO_TOI_DA = 500 * 1024 * 1024
_CONG_CHO_PHEP = (443, 8443)
_CHUYEN_HUONG_TOI_DA = 3
_TIMEOUT_TAI = 30
_TIMEOUT_GUI_MEDIA = 120
_TEN_NOI_BO = {"localhost", "metadata", "metadata.google.internal", "metadata.goog", "instance-data",
               "instance-data.ec2.internal"}
_DUOI_NOI_BO = (".localhost", ".local", ".internal", ".lan", ".home", ".corp", ".intranet", ".localdomain",
                ".home.arpa")
_NAT64 = bytes.fromhex("0064ff9b") + bytes(8)


def _tu_choi_url(ly_do: str) -> LoiNenTang:
    return LoiNenTang("tu_choi", f"URL không được phép: {ly_do}. Chỉ dùng liên kết https công khai.")


def _cong_khai(dia_chi: str) -> bool:
    """Chỉ địa chỉ công khai: chặn loopback, mạng riêng, link-local, CGNAT, metadata, ULA, multicast, IPv4 nhúng."""
    try:
        ip = ipaddress.ip_address(dia_chi.strip("[]").split("%")[0])
    except ValueError:
        return False
    if ip.version == 6:
        b = ip.packed
        nhung: list[ipaddress.IPv4Address] = []
        if ip.ipv4_mapped:
            nhung.append(ip.ipv4_mapped)
        if ip.sixtofour:
            nhung.append(ip.sixtofour)
        if ip.teredo:
            nhung.extend(ip.teredo)
        if b[:12] == _NAT64 or b[:8] == bytes(8) and b[8:12] == b"\xff\xff\x00\x00" or b[:12] == bytes(12):
            nhung.append(ipaddress.IPv4Address(b[12:]))
        if b[:6] == bytes.fromhex("0064ff9b0001"):  # NAT64 dùng riêng (RFC 8215)
            return False
        if any(not _cong_khai(str(v)) for v in nhung):
            return False
    return ip.is_global and not ip.is_multicast and not ip.is_reserved


def _phan_giai(ten: str, cong: int) -> list[str]:
    """Mọi địa chỉ DNS trả cho tên miền (thay được khi thử)."""
    return list(dict.fromkeys(str(a[4][0]) for a in socket.getaddrinfo(ten, cong, type=socket.SOCK_STREAM)))


def _kiem_url(url: str) -> str:
    """Kiểm URL người dùng đưa; trả địa chỉ IP đã duyệt để ghim khi kết nối (chống DNS rebinding)."""
    try:
        p = urllib.parse.urlsplit((url or "").strip())
        cong = p.port or 443
    except ValueError:
        raise _tu_choi_url("liên kết sai dạng") from None
    if p.scheme.lower() != "https":
        raise _tu_choi_url("chỉ nhận https")
    if p.username is not None or p.password is not None or "@" in p.netloc:
        raise _tu_choi_url("không nhận tài khoản trong liên kết")
    if cong not in _CONG_CHO_PHEP:
        raise _tu_choi_url("cổng không cho phép")
    ten = (p.hostname or "").strip().lower().rstrip(".")
    if not ten:
        raise _tu_choi_url("thiếu tên miền")
    try:
        ipaddress.ip_address(ten.split("%")[0])
        la_ip = True
    except ValueError:
        la_ip = False
    if la_ip:
        if not _cong_khai(ten):
            raise _tu_choi_url("địa chỉ nội bộ")
        return ten
    if (ten in _TEN_NOI_BO or ten.endswith(_DUOI_NOI_BO) or "." not in ten
            or re.fullmatch(r"(0x[0-9a-f]*|\d+)(\.(0x[0-9a-f]*|\d+))*", ten)):
        raise _tu_choi_url("tên miền nội bộ")
    try:
        ds = _phan_giai(ten, cong)
    except (OSError, UnicodeError):
        raise _tu_choi_url("không phân giải được tên miền") from None
    if not ds or any(not _cong_khai(x) for x in ds):
        raise _tu_choi_url("tên miền trỏ tới địa chỉ nội bộ")
    return ds[0]


class _KetNoiGhim(http.client.HTTPSConnection):
    """HTTPS tới đúng địa chỉ đã duyệt; chứng chỉ vẫn kiểm theo tên miền."""

    def __init__(self, host: str, *, ip: str, **kw: object) -> None:
        super().__init__(host, **kw)  # type: ignore[arg-type]
        self._ip = ip
        self._create_connection = self._noi_ghim

    def _noi_ghim(self, dia_chi: tuple, timeout: object = None, nguon: object = None) -> socket.socket:
        return socket.create_connection((self._ip, dia_chi[1]), timeout, nguon)  # type: ignore[arg-type]


class _HttpsGhim(urllib.request.HTTPSHandler):
    def __init__(self, ip: str) -> None:
        super().__init__(context=ssl.create_default_context())
        self._ip = ip

    def https_open(self, req: urllib.request.Request):  # type: ignore[override]
        return self.do_open(functools.partial(_KetNoiGhim, ip=self._ip), req, context=self._context)


class _KhongChuyenHuong(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a: object, **k: object) -> None:  # chuyển hướng tự xử lý và kiểm lại
        return None


def _mot_lan(url: str, ip: str, phuong_thuc: str, toi_da: int, doc_than: bool,
             them_dau: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes | None]:
    """Một yêu cầu, kết nối thẳng (không qua proxy) tới IP đã ghim. Chỉ đọc thân của câu trả lời 2xx."""
    mo = urllib.request.build_opener(urllib.request.ProxyHandler({}), _HttpsGhim(ip), _KhongChuyenHuong())
    req = urllib.request.Request(url, method=phuong_thuc,
                                 headers={"User-Agent": "VanPhongAI/1 (tai-media)", **(them_dau or {})})
    try:
        with mo.open(req, timeout=_TIMEOUT_TAI) as r:
            dau = {k.lower(): v for k, v in r.headers.items()}
            if not doc_than or phuong_thuc == "HEAD":
                return r.status, dau, None
            than = r.read(toi_da + 1)
            if len(than) > toi_da:
                raise LoiNenTang("tu_choi", f"Tệp vượt quá {toi_da // 1024 // 1024} MB cho phép")
            return r.status, dau, than
    except urllib.error.HTTPError as e:
        dau = {k.lower(): v for k, v in (e.headers or {}).items()}
        e.close()
        return e.code, dau, None
    except (urllib.error.URLError, http.client.HTTPException, OSError):
        raise LoiNenTang("mang", "Không tải được URL (kiểm tra liên kết có truy cập công khai được không)") from None


def _tai_an_toan(url: str, phuong_thuc: str, toi_da: int, *, doc_than: bool = True,
                 them_dau: dict[str, str] | None = None) -> tuple[int, dict[str, str], bytes | None, str]:
    """Tải qua bộ lọc SSRF: kiểm mọi bước chuyển hướng, ghim địa chỉ, giới hạn dung lượng."""
    hien = url
    for buoc in range(_CHUYEN_HUONG_TOI_DA + 1):
        ip = _kiem_url(hien)
        st, dau, than = _mot_lan(hien, ip, phuong_thuc, toi_da, doc_than, them_dau)
        if 300 <= st < 400 and dau.get("location"):
            if buoc >= _CHUYEN_HUONG_TOI_DA:
                raise LoiNenTang("tu_choi", "URL chuyển hướng quá nhiều lần")
            hien = urllib.parse.urljoin(hien, dau["location"])
            continue
        return st, dau, than, hien
    raise LoiNenTang("tu_choi", "URL chuyển hướng quá nhiều lần")


def _loai_anh(b: bytes) -> str | None:
    """Loại ảnh theo byte đầu (không tin Content-Type của máy chủ)."""
    if b[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if b[:8] == b"\x89PNG\r\n\x1a\n":
        return "image/png"
    if b[:6] in (b"GIF87a", b"GIF89a"):
        return "image/gif"
    if b[:4] == b"RIFF" and b[8:12] == b"WEBP":
        return "image/webp"
    if b[:2] == b"BM":
        return "image/bmp"
    if b[:4] in (b"II*\x00", b"MM\x00*"):
        return "image/tiff"
    return None


def tai_anh_url(m: Meta, tai_khoan: str, url: str) -> str:
    """Tải ảnh (≤30 MB) qua bộ lọc SSRF một lần rồi gửi byte lên adimages. Trả image_hash."""
    st, _, than, _ = _tai_an_toan(url, "GET", _ANH_TOI_DA)
    if not 200 <= st < 300 or than is None:
        raise LoiNenTang("tu_choi", f"URL trả về HTTP {st}")
    if not than:
        raise LoiNenTang("tu_choi", "URL không trả nội dung")
    if not _loai_anh(than):
        raise LoiNenTang("tu_choi", "Tệp tải về không phải ảnh hợp lệ (JPG/PNG/GIF/WEBP/BMP/TIFF)")
    kq = _post(m, f"{m._act(tai_khoan)}/adimages", {"bytes": base64.b64encode(than).decode()}, _TIMEOUT_GUI_MEDIA)
    anh = kq.get("images") if isinstance(kq.get("images"), dict) else {}
    ma = next((str(a["hash"]) for a in anh.values() if isinstance(a, dict) and a.get("hash")), "")
    if not ma:
        raise LoiNenTang("tu_choi", "Meta không trả mã ảnh")
    return ma


def _ten_video(goc: str) -> str:
    """Tên thư viện duy nhất "<tên> · <6 hex>" để tìm lại sau khi quá giờ."""
    sach = re.sub(r"\s+", " ", goc or "").strip() or "video"
    return f"{sach[:240]} · {secrets.token_hex(3)}"


def _tim_lai_video(m: Meta, act: str, ten: str, bat_dau: float) -> str | None:
    """Sau khi gửi mà không rõ kết quả: tìm một lần theo tên duy nhất. Đúng một video vừa tạo -> mã; còn lại None."""
    try:
        d = m._goi("GET", f"{act}/advideos", {"title": ten, "fields": "id,title,created_time", "limit": "10"})
    except LoiNenTang:
        return None
    trung = []
    for v in d.get("data") or []:
        luc = _gio_meta(_s(v.get("created_time")))
        if v.get("id") is not None and v.get("title") == ten and luc and luc.timestamp() >= bat_dau - 60:
            trung.append(str(v["id"]))
    return trung[0] if len(trung) == 1 else None


def tai_video_url(m: Meta, tai_khoan: str, url: str, *, ten: str = "") -> str:
    """Kiểm URL video (https công khai, ≤500 MB) rồi để Meta tự tải bằng file_url. Trả mã video.

    Video có thể còn đang xử lý: xem trang_thai_video.
    """
    st, dau, _, _ = _tai_an_toan(url, "HEAD", 0, doc_than=False)
    if st in (403, 405, 501):
        st, dau, _, _ = _tai_an_toan(url, "GET", 0, doc_than=False, them_dau={"Range": "bytes=0-0"})
    if st >= 400:
        raise LoiNenTang("tu_choi", f"URL trả về HTTP {st}")
    loai = (dau.get("content-type") or "").split(";")[0].strip().lower()
    if loai and not loai.startswith("video/") and loai not in ("application/octet-stream", "binary/octet-stream"):
        raise LoiNenTang("tu_choi", f"URL không phải video (Content-Type: {loai})")
    tong = re.search(r"/(\d+)$", dau.get("content-range") or "")
    co = tong.group(1) if tong else (None if st == 206 else dau.get("content-length"))
    if co and co.isdigit() and int(co) > _VIDEO_TOI_DA:
        raise LoiNenTang("tu_choi", f"Video {int(co) / 1024 / 1024:.1f} MB vượt giới hạn 500 MB")
    act = m._act(tai_khoan)
    ten_tv = _ten_video(ten or urllib.parse.unquote(urllib.parse.urlsplit(url).path.rsplit("/", 1)[-1]))
    bat_dau = time.time()
    try:
        # name + title: chưa rõ trường nào nuôi bộ lọc title của advideos, gửi cả hai.
        kq = _post(m, f"{act}/advideos", {"file_url": url, "name": ten_tv, "title": ten_tv}, _TIMEOUT_GUI_MEDIA)
    except LoiNenTang as e:
        if e.loai != "mang":
            raise
        thay = _tim_lai_video(m, act, ten_tv, bat_dau)  # không bao giờ gửi lại
        if thay:
            return thay
        raise LoiNenTang("mang", "Meta không phản hồi rõ: video có thể đã được tạo. Kiểm tra thư viện video "
                                 "trước khi tải lại.") from None
    if not kq.get("id"):
        raise LoiNenTang("tu_choi", "Meta không trả mã video")
    return str(kq["id"])


def _loi_giai_doan(st: dict) -> str | None:
    tin: list[str] = []
    for gd in ("uploading_phase", "processing_phase", "publishing_phase"):
        for loi in (st.get(gd) or {}).get("errors") or []:
            if isinstance(loi, dict) and isinstance(loi.get("message"), str) and loi["message"].strip():
                tin.append(loi["message"].strip())
    if not tin:
        return None
    return _nhan(re.sub(r"https?://\S+", "[url]", "; ".join(dict.fromkeys(tin)), flags=re.I), 300)


def trang_thai_video(m: Meta, ma: str) -> dict:
    """Trạng thái video: san_sang / dang_xu_ly / loi (kèm lý do). Không bao giờ trả địa chỉ ảnh bìa."""
    if not re.fullmatch(r"\d{1,30}", ma or ""):
        raise LoiNenTang("tu_choi", "Mã video chỉ gồm chữ số")
    try:
        d = m._goi("GET", ma, {"fields": "status,picture,thumbnails{uri,is_preferred}"})
    except LoiNenTang as e:
        if e.loai in ("xac_thuc", "gioi_han", "mang", "khong_tim_thay"):
            raise
        d = m._goi("GET", ma, {"fields": "status,picture"})  # trường thumbnails chưa có tài liệu: thử lại không có nó
    st = d.get("status") if isinstance(d.get("status"), dict) else {}
    tho = st.get("video_status") if isinstance(st.get("video_status"), str) else None
    p = _so(st.get("processing_progress"))
    tien_do = max(0, min(100, round(p))) if p is not None else None
    hong = any((st.get(gd) or {}).get("status") == "error"
               for gd in ("uploading_phase", "processing_phase", "publishing_phase"))
    ra = {"ma": ma, "trang_thai_meta": tho, "tien_do": tien_do, "loi": None, "co_anh_bia": None}
    if tho == "ready" and not hong:
        anh = [t for t in ((d.get("thumbnails") or {}).get("data") or [])
               if isinstance(t, dict) and re.match(r"https://", _s(t.get("uri")), re.I)]
        co = bool(anh) or bool(re.match(r"https://", _s(d.get("picture")), re.I))
        return {**ra, "trang_thai": "san_sang", "tien_do": 100, "co_anh_bia": co}
    if tho in ("error", "expired") or hong:
        ly_do = _loi_giai_doan(st) or ("phiên tải video đã hết hạn hoặc bị huỷ trên Meta" if tho == "expired"
                                       else "định dạng/kích thước không hợp lệ hoặc Meta không tải được tệp")
        return {**ra, "trang_thai": "loi", "loi": ly_do}
    return {**ra, "trang_thai": "dang_xu_ly"}


# =====================================================================================================
# Trang Facebook, chỉ đọc (meta/pages.ts + tools/meta-pages)
# =====================================================================================================

_MA_TRANG_TTL = 300.0
_MA_TRANG_TOI_DA = 200
_ma_trang_lru: OrderedDict[str, tuple[str, float]] = OrderedDict()
_khoa_lru = threading.Lock()

_QUYEN_TRANG = ("ANALYZE", "ADVERTISE", "CREATE_CONTENT", "MANAGE", "MODERATE", "MESSAGING", "MANAGE_LEADS")
_TRUONG_TRANG = "id,name,category,link,followers_count,fan_count,verification_status,is_published"
_TRUONG_DS_BAI = ("id,message,created_time,permalink_url,full_picture,status_type,is_published,is_hidden,"
                  "promotable_id,attachments{media_type}")
_TRUONG_DEM = "shares,reactions.summary(true).limit(0),comments.summary(true).limit(0)"
_TRUONG_BAI = ",".join([
    "id,message,story,created_time,updated_time,permalink_url,full_picture,status_type,is_published,is_hidden",
    "promotable_id,is_eligible_for_promotion,scheduled_publish_time,call_to_action",
    "attachments{media_type,type,title,description,unshimmed_url,media{image{src}},"
    "subattachments.limit(10){media_type,title,unshimmed_url,media{image{src}}}}",
    _TRUONG_DEM,
])
# Tên người bình luận không bao giờ xin; tên người được gắn thẻ chỉ để che.
_TRUONG_BINH_LUAN = ("id,message,created_time,from{id},like_count,comment_count,parent{id},attachment{type},"
                     "message_tags{name,type,offset,length}")
_CHI_SO_BAI = ("post_media_view", "post_total_media_view_unique", "post_clicks", "post_clicks_by_type",
               "post_reactions_by_type_total", "post_activity_by_action_type", "post_video_views",
               "post_video_views_organic", "post_video_views_paid", "post_video_view_time",
               "post_video_avg_time_watched", "post_video_length", "post_video_complete_views_organic",
               "post_video_complete_views_paid")
_CHI_SO_TRANG = ("page_media_view", "page_total_media_view_unique", "page_post_engagements", "page_total_actions",
                 "page_views_total", "page_follows", "page_daily_follows_unique", "page_daily_unfollows_unique",
                 "page_actions_post_reactions_total", "page_video_views", "page_video_views_paid",
                 "page_video_views_organic", "page_video_complete_views_30s", "page_video_view_time")
_CHI_SO_TRANG_CONG = set(_CHI_SO_TRANG) - {"page_total_media_view_unique", "page_follows"}
_KHUC_NGAY = 90
_LUU_NGAY = 730
_XEM_TRUOC = 500
_CHU_BINH_LUAN = 1000
_CHU_TIN = 2000
_CHU_TIN_CUOI = 300
_THO_TOI_DA = 8000
_TIN_TOI_DA = 20
_TRANG_THU_HOI_THOAI = 25

_TRANG = "Trang"
_KHONG_RO = "Không rõ"
_GAN_THE = "@Khách"
_SDT = "[số điện thoại]"
_EMAIL = "[email]"

_THIEU_QUYEN = {
    "bai_viet": "Thiếu quyền đọc bài viết của Trang (cần pages_read_engagement + pages_read_user_content và vai trò "
                "Tạo nội dung / Quản lý / Kiểm duyệt trên Trang).",
    "binh_luan": "Thiếu quyền đọc bình luận của Trang (cần pages_read_engagement + pages_read_user_content và quyền "
                 "Kiểm duyệt - MODERATE trên Trang).",
    "tin_nhan": "Thiếu quyền đọc tin nhắn Messenger của Trang (cần pages_messaging + pages_manage_metadata + "
                "pages_read_engagement và quyền Nhắn tin - MESSAGING; có thể cần Meta duyệt quyền nâng cao).",
    "chi_so": "Thiếu quyền xem chỉ số của Trang (cần read_insights + pages_read_engagement và quyền Phân tích - "
              "ANALYZE trên Trang).",
}


def _la_trang(v: str) -> bool:
    return bool(re.fullmatch(r"\d{1,30}", v or ""))


def _cua_trang(ma_bai: str, trang: str) -> bool:
    k = re.fullmatch(r"(\d{1,30})_(\d{1,30})", ma_bai or "")
    return bool(k) and k.group(1) == trang


def _khoa_ma_trang(m: Meta, trang: str) -> str:
    return hashlib.sha256(f"{m._token}\0{trang}".encode()).hexdigest()  # không giữ mã thô làm khoá


def _luu_ma_trang(m: Meta, trang: str, ma: str) -> None:
    with _khoa_lru:
        k = _khoa_ma_trang(m, trang)
        _ma_trang_lru[k] = (ma, time.monotonic() + _MA_TRANG_TTL)
        _ma_trang_lru.move_to_end(k)
        while len(_ma_trang_lru) > _MA_TRANG_TOI_DA:
            _ma_trang_lru.popitem(last=False)


def _bo_ma_trang(m: Meta, trang: str) -> None:
    with _khoa_lru:
        _ma_trang_lru.pop(_khoa_ma_trang(m, trang), None)


def _xem_ma_trang(m: Meta, trang: str) -> str | None:
    with _khoa_lru:
        k = _khoa_ma_trang(m, trang)
        hit = _ma_trang_lru.get(k)
        if hit and hit[1] > time.monotonic():
            _ma_trang_lru.move_to_end(k)
            return hit[0]
        _ma_trang_lru.pop(k, None)
        return None


def _nap_ma_trang(m: Meta) -> list[str]:
    """Lấy mã truy cập của mọi Trang từ me/accounts vào bộ nhớ. Trả danh sách mã Trang."""
    try:
        hang = m._trang("me/accounts", {"fields": "id,access_token", "limit": "100"})
    except LoiNenTang as e:
        if e.loai == "xac_thuc":
            raise
        return []
    ra = []
    for h in hang:
        ma, tok = _s(h.get("id")), h.get("access_token")
        if _la_trang(ma) and isinstance(tok, str) and tok:
            _luu_ma_trang(m, ma, tok)
            ra.append(ma)
    return ra


def _lay_ma_trang(m: Meta, trang: str, moi: bool = False) -> str:
    if not moi:
        hit = _xem_ma_trang(m, trang)
        if hit:
            return hit
    _nap_ma_trang(m)
    hit = _xem_ma_trang(m, trang)
    if hit:
        return hit
    # Trang của Business Manager có thể không nằm trong me/accounts: hỏi thẳng Trang.
    try:
        d = m._goi("GET", trang, {"fields": "access_token"})
    except LoiNenTang as e:
        if e.loai in ("xac_thuc", "mang", "gioi_han"):
            raise
        raise LoiNenTang("tu_choi", "Không lấy được quyền truy cập Trang này (cần pages_show_list + "
                                    "pages_read_engagement và vai trò trên Trang).") from None
    tok = d.get("access_token")
    if not isinstance(tok, str) or not tok:
        raise LoiNenTang("tu_choi", "Tài khoản kết nối không có vai trò trên Trang này nên không đọc được.")
    _luu_ma_trang(m, trang, tok)
    return tok


def _goi_trang(m: Meta, trang: str, duong: str, tham_so: dict[str, str], loai: str) -> dict:
    """GET bằng mã truy cập Trang. Mã Trang bị từ chối thì lấy lại một lần; vẫn bị thì là lỗi quyền trên Trang."""

    def mot(tok: str) -> dict:
        req = urllib.request.Request(_lien_ket(m, duong, tham_so), method="GET",
                                     headers={"Authorization": f"Bearer {tok}", "Accept": "application/json"})
        try:
            return m._gui(req, 30)
        except LoiNenTang as e:
            msg = str(e).replace(tok, "***")
            ma = _ma_loi(e)
            if e.loai == "tu_choi" and ma is not None and (ma in (10, 294) or 200 <= ma <= 299):
                msg = f"{_THIEU_QUYEN[loai]} {msg}"
            raise LoiNenTang(e.loai, msg) from None

    try:
        return mot(_lay_ma_trang(m, trang))
    except LoiNenTang as e:
        if e.loai != "xac_thuc":
            raise
        _bo_ma_trang(m, trang)
    moi = _lay_ma_trang(m, trang, moi=True)  # mã người dùng chết thì lỗi xác thực đi thẳng ra ngoài
    try:
        return mot(moi)
    except LoiNenTang as e:
        if e.loai != "xac_thuc":
            raise
        _bo_ma_trang(m, trang)
        raise LoiNenTang("tu_choi", "Meta từ chối quyền truy cập Trang này (tài khoản kết nối có thể đã mất vai trò "
                                    "trên Trang).") from None


def _quyen(raw: object) -> list[str]:
    if not isinstance(raw, list):
        return []
    co = {_s(t).upper().removeprefix("PROFILE_PLUS_") for t in raw}
    return [t for t in _QUYEN_TRANG if t in co]


def _kha_nang(quyen: list[str]) -> dict[str, bool]:
    return {"bai_viet": bool({"CREATE_CONTENT", "MANAGE", "MODERATE"} & set(quyen)),
            "binh_luan": bool({"MODERATE", "MANAGE"} & set(quyen)),
            "tin_nhan": bool({"MESSAGING", "MANAGE"} & set(quyen)),
            "chi_so": "ANALYZE" in quyen, "quang_cao": "ADVERTISE" in quyen}


def trang_danh_sach(m: Meta) -> list[dict]:
    """Trang của mã truy cập: me/accounts + Trang của các Business Manager (nếu đọc được)."""
    theo_ma: dict[str, dict] = {}

    def them(p: dict, nguon: str, bm: str | None, quyen_tho: object) -> None:
        ma = _s(p.get("id"))
        if not _la_trang(ma) or (ma not in theo_ma and len(theo_ma) >= 2000):
            return
        quyen = _quyen(quyen_tho)
        cu = theo_ma.get(ma)
        if cu:
            if nguon not in cu["nguon"]:
                cu["nguon"].append(nguon)
            if not cu["quyen"] and quyen:
                cu["quyen"], cu["kha_nang"] = quyen, _kha_nang(quyen)
            cu["bm"] = cu["bm"] or bm
            return
        theo_ma[ma] = {
            "ma": ma, "ten": _nhan(p.get("name"), 200) or ma, "the_loai": _nhan(p.get("category"), 100),
            "lien_ket": _s(p.get("link")) or None,
            "nguoi_theo_doi": _dem(p.get("followers_count")) if p.get("followers_count") is not None
            else _dem(p.get("fan_count")),
            "da_xuat_ban": p.get("is_published") if isinstance(p.get("is_published"), bool) else None,
            "quyen": quyen, "kha_nang": _kha_nang(quyen), "nguon": [nguon], "bm": bm,
        }

    for p in m._trang("me/accounts", {"fields": f"{_TRUONG_TRANG},tasks", "limit": "100"}):
        them(p, "me_accounts", None, p.get("tasks"))
    try:
        bms = m._trang("me/businesses", {"fields": "id,name", "limit": "100"})[:50]
    except LoiNenTang as e:
        if e.loai == "xac_thuc":
            raise
        bms = []  # không có business_management: chỉ Trang quản lý trực tiếp
    for b in bms:
        ma_bm = _s(b.get("id"))
        if not _la_trang(ma_bm) or len(theo_ma) >= 2000:
            continue
        for canh, truong in (("owned_pages", _TRUONG_TRANG), ("client_pages", f"{_TRUONG_TRANG},permitted_tasks")):
            try:
                for p in m._trang(f"{ma_bm}/{canh}", {"fields": truong, "limit": "100"}):
                    them(p, canh, _nhan(b.get("name"), 200), p.get("permitted_tasks"))
            except LoiNenTang as e:
                if e.loai == "xac_thuc":
                    raise
    return sorted(theo_ma.values(), key=lambda x: (x["ten"], x["ma"]))


def _dem_bai(p: dict) -> dict:
    def tong(canh: object) -> int | None:
        return _dem(((canh or {}).get("summary") or {}).get("total_count")) if isinstance(canh, dict) else None

    return {"cam_xuc": tong(p.get("reactions")), "binh_luan": tong(p.get("comments")),
            "chia_se": _dem((p.get("shares") or {}).get("count")) or 0 if isinstance(p.get("shares"), dict) else 0}


def _tom_tat_bai(p: dict) -> dict:
    nd, cat = _cat(_sach(p.get("message")), _XEM_TRUOC)
    dinh_kem = ((p.get("attachments") or {}).get("data") or [{}]) if isinstance(p.get("attachments"), dict) else [{}]
    return {
        "ma_bai": _s(p.get("id")), "tao_luc": _s(p.get("created_time")) or None, "noi_dung": nd, "bi_cat": cat,
        "lien_ket": _s(p.get("permalink_url")) or None, "anh": _s(p.get("full_picture")) or None,
        "loai_media": _s((dinh_kem[0] or {}).get("media_type")) or None if dinh_kem else None,
        "loai_bai": _s(p.get("status_type")) or None,
        "da_dang": p.get("is_published") if isinstance(p.get("is_published"), bool) else None,
        "bi_an": p.get("is_hidden") if isinstance(p.get("is_hidden"), bool) else None,
        "ma_quang_ba": _s(p.get("promotable_id")) or None, "dem": _dem_bai(p),
    }


def bai_cua_trang(m: Meta, trang: str, gioi_han: int = 25) -> list[dict]:
    """Bài đã đăng của Trang, mới nhất trước (nội dung xem trước 500 ký tự)."""
    if not _la_trang(trang):
        raise LoiNenTang("tu_choi", "Mã Trang không hợp lệ")
    d = _goi_trang(m, trang, f"{trang}/published_posts", {
        "fields": f"{_TRUONG_DS_BAI},{_TRUONG_DEM}", "limit": str(min(max(int(gioi_han or 1), 1), 100))}, "bai_viet")
    # Chỉ bài của chính Trang này (mã dạng TRANG_BAI) mới tới tay AI.
    return [_tom_tat_bai(p) for p in d.get("data") or [] if isinstance(p, dict) and _cua_trang(_s(p.get("id")), trang)]


def mot_bai(m: Meta, ma_bai: str) -> dict:
    """Chi tiết một bài của Trang: nội dung đầy đủ (≤8000 ký tự), nút, đính kèm."""
    trang = (ma_bai or "").split("_")[0]
    if not _cua_trang(ma_bai, trang):
        raise LoiNenTang("tu_choi", "Mã bài phải có dạng MATRANG_MABAI")
    p = _goi_trang(m, trang, ma_bai, {"fields": _TRUONG_BAI}, "bai_viet")
    if _s(p.get("id")) != ma_bai:
        raise LoiNenTang("khong_tim_thay", "Không tìm thấy bài viết này trên Trang")

    def anh(a: dict) -> str | None:
        return _s(((a.get("media") or {}).get("image") or {}).get("src")) or None if isinstance(a.get("media"), dict) else None

    dinh_kem = []
    for a in ((p.get("attachments") or {}).get("data") or [])[:10] if isinstance(p.get("attachments"), dict) else []:
        con = ((a.get("subattachments") or {}).get("data") or [])[:10] if isinstance(a.get("subattachments"), dict) else []
        dinh_kem.append({
            "loai_media": _s(a.get("media_type")) or None, "loai": _s(a.get("type")) or None,
            "tieu_de": _nhan(a.get("title"), 300), "mo_ta": _cat(_sach(a.get("description")), 1000)[0],
            "lien_ket": _s(a.get("unshimmed_url")) or None, "anh": anh(a),
            "con": [{"loai_media": _s(c.get("media_type")) or None, "tieu_de": _nhan(c.get("title"), 300),
                     "lien_ket": _s(c.get("unshimmed_url")) or None, "anh": anh(c)} for c in con if isinstance(c, dict)],
        })
    cta = p.get("call_to_action") if isinstance(p.get("call_to_action"), dict) else None
    ra = _tom_tat_bai(p)
    ra.pop("bi_cat")
    lich = _dem(p.get("scheduled_publish_time"))
    ra.update({
        "noi_dung": _cat(_sach(p.get("message")), _THO_TOI_DA)[0], "cap_nhat": _s(p.get("updated_time")) or None,
        "cau_chuyen": _nhan(p.get("story"), 300),
        "nut": {"loai": _nhan(cta.get("type"), 40), "lien_ket": _s((cta.get("value") or {}).get("link")) or None
                if isinstance(cta.get("value"), dict) else None} if cta else None,
        "quang_ba_duoc": p.get("is_eligible_for_promotion") if isinstance(p.get("is_eligible_for_promotion"), bool)
        else None,
        "hen_dang": datetime.fromtimestamp(lich, timezone.utc).isoformat() if lich else None,
        "dinh_kem": dinh_kem,
    })
    return ra


def _gia_tri_chi_so(v: object) -> object:
    so = _so(v)
    if so is not None:
        return int(so) if so.is_integer() else so
    if isinstance(v, dict):
        return {k: (int(x) if x.is_integer() else x) for k, x0 in v.items() if (x := _so(x0)) is not None}
    return None


def _sai_chi_so(e: LoiNenTang) -> bool:
    return e.loai == "tu_choi" and bool(re.search(r"valid insights metric", str(e), re.I))


def chi_so_bai(m: Meta, ma_bai: str) -> dict:
    """Chỉ số trọn đời của một bài. Chỉ số Meta đã bỏ thì thử từng cái và báo trong chi_so_khong_dung."""
    trang = (ma_bai or "").split("_")[0]
    if not _cua_trang(ma_bai, trang):
        raise LoiNenTang("tu_choi", "Mã bài phải có dạng MATRANG_MABAI")

    def doc(ds: tuple[str, ...]) -> dict:
        d = _goi_trang(m, trang, f"{ma_bai}/insights", {"metric": ",".join(ds), "period": "lifetime"}, "chi_so")
        ra: dict = {}
        tron_doi: dict[str, bool] = {}
        for ser in d.get("data") or []:
            ten = _s(ser.get("name"))
            if not ten:
                continue
            la_tron_doi = ser.get("period") == "lifetime"
            if ten in ra and tron_doi[ten] and not la_tron_doi:
                continue  # có cả chuỗi "day" lẫn "lifetime": lấy lifetime
            gt = ser.get("values") or [{}]
            ra[ten] = _gia_tri_chi_so((gt[0] or {}).get("value"))
            tron_doi[ten] = la_tron_doi
        return ra

    try:
        return {"ma_bai": ma_bai, "chi_so": doc(_CHI_SO_BAI), "chi_so_khong_dung": []}
    except LoiNenTang as e:
        if not _sai_chi_so(e):
            raise
    chi_so: dict = {}
    hong: list[str] = []
    for c in _CHI_SO_BAI:
        try:
            chi_so.update(doc((c,)))
        except LoiNenTang as e:
            if not _sai_chi_so(e):
                raise
            hong.append(c)
    return {"ma_bai": ma_bai, "chi_so": chi_so, "chi_so_khong_dung": hong}


def _lech_la(t: datetime) -> int:
    """Giờ Los Angeles so với UTC (-7 giờ mùa hè, -8 mùa đông; luật Mỹ từ 2007)."""
    nam = t.year
    thang3 = datetime(nam, 3, 1, tzinfo=timezone.utc)
    bat_dau = thang3 + timedelta(days=(6 - thang3.weekday()) % 7 + 7, hours=10)  # Chủ nhật thứ hai, 2:00 PST
    thang11 = datetime(nam, 11, 1, tzinfo=timezone.utc)
    ket_thuc = thang11 + timedelta(days=(6 - thang11.weekday()) % 7, hours=9)  # Chủ nhật đầu, 2:00 PDT
    return -7 if bat_dau <= t < ket_thuc else -8


def _ngay_la(t: datetime) -> date:
    t = t.astimezone(timezone.utc)
    return (t + timedelta(hours=_lech_la(t))).date()


def _ngay_tu_end_time(s: str) -> date | None:
    """Giá trị theo ngày kết thúc ở nửa đêm LA hôm sau: 2026-09-26T07:00:00+0000 -> 2026-09-25."""
    t = _gio_meta(s)
    return _ngay_la(t - timedelta(seconds=1)) if t and t.tzinfo else None


def _bay_gio() -> datetime:
    return datetime.now(timezone.utc)


def chi_so_trang(m: Meta, trang: str, tu: date, den: date) -> dict:
    """Chỉ số theo ngày của Trang (ngày theo giờ Los Angeles), mỗi lần hỏi ≤90 ngày, cộng các chỉ số cộng được."""
    if not _la_trang(trang):
        raise LoiNenTang("tu_choi", "Mã Trang không hợp lệ")
    if tu > den:
        raise LoiNenTang("tu_choi", "Ngày bắt đầu phải trước hoặc bằng ngày kết thúc")
    hom_nay = _ngay_la(_bay_gio())
    canh_bao: list[str] = []
    if den > hom_nay:
        canh_bao.append(f"Ngày kết thúc được giới hạn về hôm nay ({hom_nay}, giờ Los Angeles).")
        den = hom_nay
    som_nhat = hom_nay - timedelta(days=_LUU_NGAY)
    if tu < som_nhat:
        raise LoiNenTang("tu_choi", f"Meta chỉ lưu chỉ số Trang khoảng 2 năm - ngày bắt đầu phải từ {som_nhat}")
    if tu > den:
        raise LoiNenTang("tu_choi", "Ngày bắt đầu nằm sau ngày hiện tại theo giờ Los Angeles")

    theo_ngay: dict[str, dict] = {}
    hong: set[str] = set()

    def dat(d: dict) -> None:
        for ser in d.get("data") or []:
            ten = _s(ser.get("name"))
            for v in ser.get("values") or [] if ten else []:
                ngay = _ngay_tu_end_time(_s(v.get("end_time")))
                if ngay and tu <= ngay <= den:
                    theo_ngay.setdefault(ngay.isoformat(), {})[ten] = _gia_tri_chi_so(v.get("value"))

    dau = tu
    while dau <= den:
        cuoi = min(dau + timedelta(days=_KHUC_NGAY - 1), den)
        # `until` của Meta là ngày loại trừ: hỏi tới ngày sau ngày cuối.
        ts = {"period": "day", "since": dau.isoformat(), "until": (cuoi + timedelta(days=1)).isoformat()}
        con = [c for c in _CHI_SO_TRANG if c not in hong]
        if not con:
            break
        try:
            dat(_goi_trang(m, trang, f"{trang}/insights", {**ts, "metric": ",".join(con)}, "chi_so"))
        except LoiNenTang as e:
            if not _sai_chi_so(e):
                raise
            for c in con:
                try:
                    dat(_goi_trang(m, trang, f"{trang}/insights", {**ts, "metric": c}, "chi_so"))
                except LoiNenTang as e2:
                    if not _sai_chi_so(e2):
                        raise
                    hong.add(c)
        dau = cuoi + timedelta(days=1)

    dong = [{"ngay": n, **v} for n, v in sorted(theo_ngay.items())]
    tong: dict[str, float] = {}
    for c in _CHI_SO_TRANG:
        if c in _CHI_SO_TRANG_CONG and c not in hong:
            gt = [d[c] for d in dong if isinstance(d.get(c), (int, float))]
            if gt:
                tong[c] = sum(gt)
    if hong:
        canh_bao.append(f"Meta không còn hỗ trợ chỉ số: {', '.join(sorted(hong))}.")
    if not dong:
        canh_bao.append("Không có dữ liệu (Trang dưới 100 lượt thích, chưa xuất bản, hoặc ngoài khoảng Meta lưu).")
    return {"trang": trang, "mui_gio": "America/Los_Angeles", "dong": dong, "tong": tong,
            "chi_so_khong_dung": sorted(hong), "canh_bao": canh_bao}


# ---- che dữ liệu khách ----
_NGAN = r"[\s.\-()/,_*·•]{0,4}"
_EMAIL_RE = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*")
_EMAIL_LACH_RE = re.compile(r"(?<![A-Za-z0-9._%+-])[A-Za-z0-9._%+-]+\s*(?:@|\(at\)|\[at\])\s*[A-Za-z0-9-]+\s*"
                            r"(?:\.|\(dot\)|\[dot\])\s*[A-Za-z]{2,}", re.I)
_SDT_VN_RE = re.compile(rf"(?<!\d)(?:\(\s*\+?84\s*\)|\+84|0084|84|0)(?:{_NGAN}\d){{8,10}}(?!\d)")
_SDT_QT_RE = re.compile(rf"\+\s*\d(?:{_NGAN}\d){{7,14}}(?!\d)")
_SO_CUOI_RE = re.compile(rf"(?<!\d)\d(?:{_NGAN}\d){{3,}}\s*…?$")


def che_lien_he(text: str, *, xem_truoc_bi_cat: bool = False) -> str:
    """Che email rồi số điện thoại (VN, quốc tế) sau khi chuẩn hoá NFKC và bỏ ký tự ẩn."""
    ra = _KY_TU_AN.sub("", unicodedata.normalize("NFKC", text))
    ra = _EMAIL_LACH_RE.sub(_EMAIL, ra)
    ra = _EMAIL_RE.sub(_EMAIL, ra)
    ra = _SDT_VN_RE.sub(_SDT, ra)
    ra = _SDT_QT_RE.sub(_SDT, ra)
    if xem_truoc_bi_cat:  # đoạn xem trước nền tảng đã cắt: dãy số dở ở cuối cũng che
        ra = _SO_CUOI_RE.sub(_SDT, ra)
    return ra


def _che_roi_cat(text: str | None, toi_da: int, **k: bool) -> tuple[str | None, bool]:
    """Che TRƯỚC rồi mới cắt (cắt trước sẽ lộ nửa số điện thoại)."""
    return (None, False) if text is None else _cat(che_lien_he(text, **k), toi_da)


def nhan_khach(ma_nguoi: str | None, trang: str, pham_vi: str) -> str:
    """"Trang", "Không rõ" hoặc "Khách #<8 hex>" (ổn định trong một phạm vi, không lộ mã thật)."""
    if not ma_nguoi:
        return _KHONG_RO
    if ma_nguoi == trang:
        return _TRANG
    return "Khách #" + hashlib.sha256(f"vanphongai:khach:{pham_vi}:{ma_nguoi}".encode()).hexdigest()[:8]


def _khoang_the(text: str, dau: int, dai: int) -> list[tuple[int, int]]:
    """Khoảng của thẻ theo cả hai cách đếm: điểm mã (code point) và đơn vị UTF-16."""
    ra: list[tuple[int, int]] = []
    if dau + dai <= len(text):
        ra.append((dau, dau + dai))
    vi_tri = [0]
    for ch in text:
        vi_tri.append(vi_tri[-1] + (2 if ord(ch) > 0xFFFF else 1))
    try:
        a, b = vi_tri.index(dau), vi_tri.index(dau + dai)
    except ValueError:
        return ra
    if (a, b) not in ra:
        ra.append((a, b))
    return ra


def che_binh_luan(text: str | None, the: list[dict]) -> str | None:
    """Che người được gắn thẻ (không che Trang) theo khoảng và theo tên, rồi che sđt / email."""
    if text is None:
        return None
    nguoi = [t for t in the if t.get("type") != "page"]
    khoang: list[tuple[int, int]] = []
    for t in nguoi:
        if t.get("offset") is None or t.get("length") is None:
            continue
        ung = _khoang_the(text, int(t["offset"]), int(t["length"]))
        ten = (t.get("name") or "").strip()
        khop = [(a, b) for a, b in ung if text[a:b].strip() and text[a:b].strip() in ten]
        khoang.extend(khop or ung)  # không khớp tên thì che hết ứng viên: che thừa hơn lộ
    khoang.sort()
    gop: list[list[int]] = []
    for a, b in khoang:
        if gop and a <= gop[-1][1]:
            gop[-1][1] = max(gop[-1][1], b)
        else:
            gop.append([a, b])
    ra = text
    for a, b in reversed(gop):
        ra = ra[:a] + _GAN_THE + ra[b:]
    for ten in sorted({(t.get("name") or "").strip() for t in nguoi} - {""}, key=len, reverse=True):
        if len(ten) >= 2:
            ra = ra.replace(ten, _GAN_THE)
    return che_lien_he(ra)


def _the_cua(c: dict) -> list[dict]:
    tho = c.get("message_tags")
    ds = tho if isinstance(tho, list) else (tho.get("data") if isinstance(tho, dict) else None) or []
    ra = []
    for t in ds[:500]:
        if not isinstance(t, dict):
            continue
        dau, dai = _dem(t.get("offset")), _dem(t.get("length"))
        co_khoang = dau is not None and dai is not None and dau >= 0 and dai > 0
        ten = _s(t.get("name"))
        if co_khoang or ten:
            ra.append({"type": _s(t.get("type")), "offset": dau if co_khoang else None,
                       "length": dai if co_khoang else None, "name": ten})
    return ra


def binh_luan(m: Meta, ma_bai: str, gioi_han: int = 50) -> dict:
    """Bình luận gốc của một bài, mới nhất trước. Tác giả ẩn danh, thẻ / sđt / email đã che."""
    trang = (ma_bai or "").split("_")[0]
    if not _cua_trang(ma_bai, trang):
        raise LoiNenTang("tu_choi", "Mã bài phải có dạng MATRANG_MABAI")
    d = _goi_trang(m, trang, f"{ma_bai}/comments", {
        "fields": _TRUONG_BINH_LUAN, "filter": "toplevel", "order": "reverse_chronological", "summary": "true",
        "limit": str(min(max(int(gioi_han or 1), 1), 100))}, "binh_luan")
    data = [c for c in d.get("data") or [] if isinstance(c, dict)]
    giu = [c for c in data if re.fullmatch(r"\d{1,30}(_\d{1,30}){1,2}", _s(c.get("id")))]
    if data and not giu:
        # Thiếu quyền MODERATE thì Meta trả bình luận không có mã: không bao giờ báo "không có bình luận".
        raise LoiNenTang("tu_choi", _THIEU_QUYEN["binh_luan"])
    ra = []
    for c in giu:
        tho = c.get("message") if isinstance(c.get("message"), str) else None
        dai_tho = tho is not None and len(tho) > _THO_TOI_DA
        nd = che_binh_luan(tho[:_THO_TOI_DA] if tho else tho, _the_cua(c))
        nd, cat = _cat(nd, _CHU_BINH_LUAN)
        ra.append({
            "ma": _s(c.get("id")), "ma_cha": _s((c.get("parent") or {}).get("id")) or None
            if isinstance(c.get("parent"), dict) else None,
            "luc": _s(c.get("created_time")) or None,
            "tac_gia": nhan_khach(_s((c.get("from") or {}).get("id")) if isinstance(c.get("from"), dict) else None,
                                  trang, ma_bai),
            "noi_dung": nd, "bi_cat": cat or dai_tho, "luot_thich": _dem(c.get("like_count")),
            "so_tra_loi": _dem(c.get("comment_count")),
            "dinh_kem": _nhan((c.get("attachment") or {}).get("type"), 40) if isinstance(c.get("attachment"), dict)
            else None,
        })
    tom = d.get("summary") if isinstance(d.get("summary"), dict) else {}
    return {"ma_bai": ma_bai, "tong_so": _dem(tom.get("total_count")), "binh_luan": ra,
            "bo_qua": len(data) - len(giu)}


def hoi_thoai(m: Meta, trang: str, gioi_han: int = 25) -> list[dict]:
    """Hội thoại Messenger của Trang, mới hoạt động trước. Khách ẩn danh, tin cuối đã che."""
    if not _la_trang(trang):
        raise LoiNenTang("tu_choi", "Mã Trang không hợp lệ")
    d = _goi_trang(m, trang, f"{trang}/conversations", {
        "platform": "messenger", "fields": "id,updated_time,message_count,unread_count,snippet,participants",
        "limit": str(min(max(int(gioi_han or 1), 1), 50))}, "tin_nhan")
    ra = []
    for c in d.get("data") or []:
        if not isinstance(c, dict) or not re.fullmatch(r"t_[0-9A-Za-z_-]{1,100}", _s(c.get("id"))):
            continue
        nguoi = [_s(x.get("id")) for x in ((c.get("participants") or {}).get("data") or [])
                 if isinstance(x, dict) and _s(x.get("id"))] if isinstance(c.get("participants"), dict) else []
        khach = [nhan_khach(x, trang, trang) for x in nguoi if x != trang]
        tin = c.get("snippet")[:_THO_TOI_DA] if isinstance(c.get("snippet"), str) else None
        ra.append({
            "ma": _s(c.get("id")), "khach": ", ".join(khach) or "Khách", "cap_nhat": _s(c.get("updated_time")) or None,
            "so_tin": _dem(c.get("message_count")), "chua_doc": _dem(c.get("unread_count")),
            "tin_cuoi": _che_roi_cat(tin, _CHU_TIN_CUOI, xem_truoc_bi_cat=True)[0],
        })
    return ra


def tin_trong_hoi_thoai(m: Meta, ma: str, gioi_han: int = 50, *, trang: str = "") -> dict:
    """Tối đa 20 tin gần nhất (giới hạn của Meta) của một hội thoại; người gửi "Trang" hoặc "Khách #…".

    Không truyền `trang` thì thử lần lượt các Trang của mã truy cập (tối đa 25).
    """
    if not re.fullmatch(r"t_[0-9A-Za-z_-]{1,100}", ma or ""):
        raise LoiNenTang("tu_choi", "Mã hội thoại không hợp lệ")
    if trang and not _la_trang(trang):
        raise LoiNenTang("tu_choi", "Mã Trang không hợp lệ")
    n = min(max(int(gioi_han or 1), 1), _TIN_TOI_DA)
    ts = {"fields": f"id,participants,messages.limit({n}){{id,created_time,from,message,attachments{{mime_type}}}}"}

    def doc(tr: str) -> tuple[dict, list[str]] | None:
        d = _goi_trang(m, tr, ma, ts, "tin_nhan")
        nguoi = [_s(x.get("id")) for x in ((d.get("participants") or {}).get("data") or [])
                 if isinstance(x, dict) and _s(x.get("id"))] if isinstance(d.get("participants"), dict) else []
        # Hội thoại phải có chính Trang này trong người tham gia.
        return (d, nguoi) if _s(d.get("id")) == ma and tr in nguoi else None

    kq: tuple[dict, list[str]] | None = None
    if trang:
        kq = doc(trang)
    else:
        for tr in _nap_ma_trang(m)[:_TRANG_THU_HOI_THOAI]:
            try:
                kq = doc(tr)
            except LoiNenTang as e:
                if e.loai not in ("tu_choi", "khong_tim_thay"):
                    raise
                continue
            if kq:
                trang = tr
                break
    if not kq:
        raise LoiNenTang("khong_tim_thay", "Không tìm thấy hội thoại này trên Trang")
    d, nguoi = kq
    tin = []
    for t in ((d.get("messages") or {}).get("data") or []) if isinstance(d.get("messages"), dict) else []:
        if not isinstance(t, dict):
            continue
        tu = _s((t.get("from") or {}).get("id")) if isinstance(t.get("from"), dict) else ""
        tho = t.get("message") if isinstance(t.get("message"), str) else None
        nd, cat = _che_roi_cat(tho[:_THO_TOI_DA] if tho else tho, _CHU_TIN)
        dk = ((t.get("attachments") or {}).get("data") or []) if isinstance(t.get("attachments"), dict) else []
        tin.append({
            "ma": _s(t.get("id")), "luc": _s(t.get("created_time")) or None,
            "nguoi_gui": nhan_khach(tu or None, trang, trang), "tu_trang": tu == trang,
            "noi_dung": nd, "bi_cat": cat or (tho is not None and len(tho) > _THO_TOI_DA),
            "dinh_kem": [x for x in (_nhan(a.get("mime_type"), 60) for a in dk[:10] if isinstance(a, dict)) if x],
        })
    return {"ma": ma, "trang": trang, "khach": [nhan_khach(x, trang, trang) for x in nguoi if x != trang], "tin": tin}
