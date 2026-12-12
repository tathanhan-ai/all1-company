"""Máy khách Meta Marketing API (chỉ urllib). Đổi tiền sang đơn vị của Meta chỉ làm ở đây."""

from __future__ import annotations

import base64
import http.client
import json
import os
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from pathlib import Path

from ..tien import SO_MU
from .chung import DoiTuong, LoiNenTang, SoLieu, TaiKhoan

# Bản mới nhất ghi trên trang "Graph API changelog" của Meta ngày 08/12/2026 (v27.0, ra ngày 04/11/2026).
PHIEN_BAN_META = "v27.0"

META_OFFSET: dict[str, int] = {"VND": 1, "JPY": 1, "KRW": 1, "IDR": 1, "USD": 100, "EUR": 100, "THB": 100}

KET_QUA_META: dict[str, tuple[str, ...]] = {
    "tin_nhan": ("onsite_conversion.messaging_conversation_started_7d",),
    "don_hang": ("purchase", "offsite_conversion.fb_pixel_purchase"),
    "khach_tiem_nang": ("lead", "onsite_conversion.lead_grouped"),
}

_TIMEOUT = 30
_TIMEOUT_TAI_LEN = 300
# Graph API kiểm tra trường theo từng loại đối tượng, nên mỗi loại một danh sách riêng.
_TRUONG_THEO_CAP = {
    "chien_dich": "id,name,status,daily_budget,lifetime_budget,account_id",
    "nhom": "id,name,status,daily_budget,lifetime_budget,bid_amount,campaign_id,account_id",
    "quang_cao": "id,name,status,adset_id,campaign_id,account_id",
}
_CAP = {"campaigns": "chien_dich", "adsets": "nhom", "ads": "quang_cao"}
_CAP_TU_LOAI = {"campaign": "chien_dich", "adset": "nhom", "ad": "quang_cao"}
_TOI_DA_TRANG = 50


def _he_so(tien_te: str) -> Decimal:
    """Hệ số đổi từ đơn vị nhỏ nhất ISO 4217 sang đơn vị Meta (VND, USD: 1)."""
    ma = (tien_te or "").upper()
    if ma not in META_OFFSET or ma not in SO_MU:
        raise LoiNenTang("tu_choi", f"Chưa hỗ trợ tiền tệ {tien_te}")
    return Decimal(META_OFFSET[ma]) / Decimal(10 ** SO_MU[ma])


def _sang_meta(so: int, tien_te: str) -> int:
    return int((Decimal(int(so)) * _he_so(tien_te)).to_integral_value(ROUND_HALF_UP))


def _tu_meta(gia_tri: object, tien_te: str) -> int | None:
    if gia_tri in (None, ""):
        return None
    return int((Decimal(str(gia_tri)) / _he_so(tien_te)).to_integral_value(ROUND_HALF_UP))


def _chi_tu_meta(spend: object, tien_te: str) -> int:
    """`spend` là số thập phân theo đơn vị chính ("12.50" USD) -> đơn vị nhỏ nhất (1250)."""
    ma = (tien_te or "").upper()
    if ma not in SO_MU:
        raise LoiNenTang("tu_choi", f"Chưa hỗ trợ tiền tệ {tien_te}")
    return int((Decimal(str(spend or "0")) * 10 ** SO_MU[ma]).to_integral_value(ROUND_HALF_UP))


class Meta:
    def __init__(self, token: str, *, goc: str = "https://graph.facebook.com", phien_ban: str | None = None) -> None:
        self._token = token
        self._goc = goc.rstrip("/")
        self._v = phien_ban or os.environ.get("AI_OFFICE_META_GRAPH_VERSION") or PHIEN_BAN_META
        self._tien_te: dict[str, str] = {}

    # ---- HTTP ----
    def _che(self, text: str) -> str:
        return text.replace(self._token, "***") if self._token else text

    def _goi(self, method: str, duong: str, tham_so: dict[str, str] | None = None, *, url: str | None = None) -> dict:
        if url is None:
            url = f"{self._goc}/{self._v}/{duong}"
            if method == "GET" and tham_so:
                url += "?" + urllib.parse.urlencode(tham_so)
        body = urllib.parse.urlencode(tham_so).encode() if method == "POST" and tham_so is not None else None
        headers = {"Authorization": f"Bearer {self._token}", "Accept": "application/json"}
        if body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        return self._gui(urllib.request.Request(url, data=body, headers=headers, method=method), _TIMEOUT)

    def _gui(self, req: urllib.request.Request, timeout: int) -> dict:
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                raw = resp.read()
        except urllib.error.HTTPError as exc:
            try:
                raw_err = exc.read().decode("utf-8", "replace")
            except Exception:
                raw_err = ""
            raise self._loi_http(exc.code, raw_err) from None
        except (urllib.error.URLError, http.client.HTTPException, OSError) as exc:
            raise LoiNenTang("mang", f"Không kết nối được tới Meta ({type(exc).__name__})") from None
        try:
            return json.loads(raw.decode("utf-8")) if raw else {}
        except ValueError:
            raise LoiNenTang("tu_choi", "Meta trả dữ liệu không đọc được") from None

    def _loi_http(self, http_ma: int, raw: str) -> LoiNenTang:
        ma, msg = 0, ""
        try:
            e = json.loads(raw).get("error", {})
            ma, msg = int(e.get("code", 0)), str(e.get("message", ""))
            if e.get("error_user_msg"):  # "Invalid parameter" không nói sai ở đâu; câu này thì có
                msg = f"{msg} ({e['error_user_msg']})"
        except (ValueError, AttributeError, TypeError):
            pass
        msg = self._che(msg)
        if ma in (1, 2) or (ma == 0 and http_ma >= 500):
            loai = "mang"  # kết quả không rõ
        elif ma in (190, 102):
            loai = "xac_thuc"
        elif ma in (4, 17, 613, 80004):
            loai = "gioi_han"
        elif ma == 100 and "does not exist" in msg.lower():
            loai = "khong_tim_thay"
        else:
            loai = "tu_choi"
        return LoiNenTang(loai, f"Meta báo lỗi {ma or http_ma}: {msg}".strip())

    def _trang(self, duong: str, tham_so: dict[str, str]) -> list[dict]:
        ra: list[dict] = []
        du_lieu = self._goi("GET", duong, tham_so)
        for so_trang in range(1, _TOI_DA_TRANG + 1):
            ra.extend(du_lieu.get("data", []))
            tiep = (du_lieu.get("paging") or {}).get("next")
            if not tiep:
                return ra
            if so_trang >= _TOI_DA_TRANG:
                break
            a, b = urllib.parse.urlsplit(tiep), urllib.parse.urlsplit(self._goc)
            if (a.scheme, a.netloc) != (b.scheme, b.netloc):
                raise LoiNenTang("tu_choi", "Meta trả đường dẫn trang tiếp theo lạ")
            q = [(k, v) for k, v in urllib.parse.parse_qsl(a.query, keep_blank_values=True) if k != "access_token"]
            tiep = urllib.parse.urlunsplit((a.scheme, a.netloc, a.path, urllib.parse.urlencode(q), ""))
            du_lieu = self._goi("GET", "", url=tiep)
        raise LoiNenTang("tu_choi", "Meta trả quá nhiều trang")

    @staticmethod
    def _act(tai_khoan: str) -> str:
        return tai_khoan if tai_khoan.startswith("act_") else f"act_{tai_khoan}"

    def _loai_tien(self, tai_khoan: str) -> str:
        ma = self._act(tai_khoan)[4:]
        if ma not in self._tien_te:
            d = self._goi("GET", self._act(tai_khoan), {"fields": "currency"})
            self._tien_te[ma] = str(d.get("currency", "")).upper()
        return self._tien_te[ma]

    # ---- đọc ----
    @staticmethod
    def _lech_gio(gia_tri: object) -> float | None:
        if gia_tri in (None, "") or isinstance(gia_tri, bool):
            return None
        try:
            so = float(str(gia_tri))
        except ValueError:
            return None
        return so if -14 <= so <= 14 else None

    def tai_khoan(self) -> list[TaiKhoan]:
        hang = self._trang("me/adaccounts", {
            "fields": "account_id,name,currency,account_status,timezone_offset_hours_utc", "limit": "100"})
        ra = []
        for h in hang:
            tk = TaiKhoan(str(h.get("account_id", "")), str(h.get("name", "")),
                          str(h.get("currency", "")).upper(), str(h.get("account_status", "")),
                          self._lech_gio(h.get("timezone_offset_hours_utc")))
            self._tien_te[tk.ma] = tk.tien_te
            ra.append(tk)
        return ra

    def _dt(self, h: dict, cap: str, tien_te: str, tk: str) -> DoiTuong:
        cha = h.get("adset_id") if cap == "quang_cao" else h.get("campaign_id") if cap == "nhom" else None
        return DoiTuong(
            ma=str(h["id"]), tai_khoan=str(h.get("account_id") or tk), cap=cap,
            cha=str(cha) if cha else None, ten=str(h.get("name", "")), trang_thai=str(h.get("status", "")),
            ngan_sach_ngay=_tu_meta(h.get("daily_budget"), tien_te), gia_thau=_tu_meta(h.get("bid_amount"), tien_te),
            ngan_sach_tron_doi=_tu_meta(h.get("lifetime_budget"), tien_te),
        )

    def doi_tuong(self, tai_khoan: str) -> list[DoiTuong]:
        tk = self._act(tai_khoan)[4:]
        tien_te = self._loai_tien(tk)
        ra: list[DoiTuong] = []
        for ten_cap, cap in _CAP.items():
            for h in self._trang(f"act_{tk}/{ten_cap}", {"fields": _TRUONG_THEO_CAP[cap], "limit": "100"}):
                ra.append(self._dt(h, cap, tien_te, tk))
        return ra

    def mot_doi_tuong(self, ma: str) -> DoiTuong:
        loai = str((self._goi("GET", ma, {"fields": "id", "metadata": "1"}).get("metadata") or {}).get("type", ""))
        cap = _CAP_TU_LOAI.get(loai.lower())
        if cap is None:
            raise LoiNenTang("tu_choi", f"Meta báo loại đối tượng lạ: {loai or '(trống)'}")
        h = self._goi("GET", ma, {"fields": _TRUONG_THEO_CAP[cap]})
        tk = str(h.get("account_id", ""))
        return self._dt(h, cap, self._loai_tien(tk), tk)

    def so_lieu(self, tai_khoan: str, tu: date, den: date, loai_ket_qua: str) -> list[SoLieu]:
        if loai_ket_qua not in KET_QUA_META:
            raise LoiNenTang("tu_choi", f"Loại kết quả lạ: {loai_ket_qua}")
        loai_act = KET_QUA_META[loai_ket_qua]
        tien_te = self._loai_tien(tai_khoan)
        hang = self._trang(f"{self._act(tai_khoan)}/insights", {
            "level": "ad", "time_increment": "1", "limit": "500",
            "fields": "ad_id,spend,impressions,clicks,actions",
            "time_range": json.dumps({"since": tu.isoformat(), "until": den.isoformat()}),
        })
        ra = []
        for h in hang:
            theo_loai = {a.get("action_type"): a.get("value", 0) for a in h.get("actions") or []}
            # Các loại chồng nhau (vd. purchase và fb_pixel_purchase): lấy loại đầu tiên có mặt, không cộng.
            kq = next((int(Decimal(str(theo_loai[t]))) for t in loai_act if t in theo_loai), 0)
            ra.append(SoLieu(
                ngay=date.fromisoformat(str(h["date_start"])), doi_tuong=str(h["ad_id"]),
                chi=_chi_tu_meta(h.get("spend"), tien_te),
                hien_thi=int(h.get("impressions") or 0), bam=int(h.get("clicks") or 0), ket_qua=kq,
            ))
        return ra

    # ---- ghi ----
    def dat_trang_thai(self, ma: str, bat: bool) -> None:
        self._goi("POST", ma, {"status": "ACTIVE" if bat else "PAUSED"})

    def dat_ngan_sach(self, ma: str, so: int, tien_te: str) -> None:
        self._goi("POST", ma, {"daily_budget": str(_sang_meta(so, tien_te))})

    def dat_gia_thau(self, ma: str, so: int, tien_te: str) -> None:
        self._goi("POST", ma, {"bid_amount": str(_sang_meta(so, tien_te))})

    # ---- tạo quảng cáo tin nhắn ----
    def trang(self) -> list[tuple[str, str]]:
        """(mã, tên) các Trang mà mã truy cập này quản lý được."""
        hang = self._trang("me/accounts", {"fields": "id,name", "limit": "100"})
        return [(str(h["id"]), str(h.get("name", ""))) for h in hang]

    def _tao(self, duong: str, tham_so: dict[str, object]) -> str:
        """POST tạo một đối tượng; giá trị không phải chuỗi thì gửi dạng JSON. Trả mã."""
        than = {k: v if isinstance(v, str) else json.dumps(v, ensure_ascii=False) for k, v in tham_so.items()}
        kq = self._goi("POST", duong, than)
        if not kq.get("id"):
            raise LoiNenTang("mang", "Meta nhận lệnh nhưng không trả mã")  # không rõ đã tạo chưa: vòng sau tìm lại
        return str(kq["id"])

    def tim_theo_ten(self, tai_khoan: str, cap: str, dau: str) -> str | None:
        ten_cap = next(k for k, v in _CAP.items() if v == cap)
        for h in self._trang(f"{self._act(tai_khoan)}/{ten_cap}", {
            "fields": "id,name", "limit": "100",
            "filtering": json.dumps([{"field": "name", "operator": "CONTAIN", "value": dau}]),
        }):
            if dau in str(h.get("name", "")):
                return str(h["id"])
        return None

    def tai_anh(self, tai_khoan: str, tep: Path) -> str:
        kq = self._goi("POST", f"{self._act(tai_khoan)}/adimages", {"bytes": base64.b64encode(tep.read_bytes()).decode()})
        ma = next((str(a["hash"]) for a in (kq.get("images") or {}).values() if a.get("hash")), "")
        if not ma:
            raise LoiNenTang("tu_choi", "Meta không trả mã ảnh")
        return ma

    def tai_video(self, tai_khoan: str, tep: Path) -> str:
        ranh = uuid.uuid4().hex
        than = (
            f'--{ranh}\r\nContent-Disposition: form-data; name="source"; filename="video.mp4"\r\n'
            "Content-Type: video/mp4\r\n\r\n"
        ).encode() + tep.read_bytes() + f"\r\n--{ranh}--\r\n".encode()
        kq = self._gui(urllib.request.Request(
            f"{self._goc}/{self._v}/{self._act(tai_khoan)}/advideos", data=than, method="POST",
            headers={"Authorization": f"Bearer {self._token}", "Accept": "application/json",
                     "Content-Type": f"multipart/form-data; boundary={ranh}"}), _TIMEOUT_TAI_LEN)
        if not kq.get("id"):
            raise LoiNenTang("tu_choi", "Meta không trả mã video")
        return str(kq["id"])

    def video_xong(self, ma: str) -> tuple[bool, str]:
        """(đã xử lý xong, địa chỉ ảnh bìa Meta tự cắt)."""
        h = self._goi("GET", ma, {"fields": "status,picture"})
        tt = str((h.get("status") or {}).get("video_status", ""))
        if tt == "error":
            raise LoiNenTang("tu_choi", "Meta không xử lý được video này")
        return tt == "ready" and bool(h.get("picture")), str(h.get("picture") or "")

    def tao_chien_dich(self, tai_khoan: str, ten: str, ngan_sach: int, tien_te: str) -> str:
        # Ngân sách đặt ở chiến dịch: một con số cho trần tiền, và đổi ngân sách về sau cũng ở đúng chỗ đó.
        return self._tao(f"{self._act(tai_khoan)}/campaigns", {
            "name": ten, "objective": "OUTCOME_ENGAGEMENT", "buying_type": "AUCTION", "status": "PAUSED",
            "special_ad_categories": ["NONE"], "daily_budget": str(_sang_meta(ngan_sach, tien_te)),
            "bid_strategy": "LOWEST_COST_WITHOUT_CAP",
        })

    def tao_nhom_tin_nhan(self, tai_khoan: str, chien_dich: str, ten: str, trang: str, nguoi_xem: dict) -> str:
        return self._tao(f"{self._act(tai_khoan)}/adsets", {
            "name": ten, "campaign_id": chien_dich, "status": "ACTIVE", "billing_event": "IMPRESSIONS",
            "optimization_goal": "CONVERSATIONS", "destination_type": "MESSENGER",
            "promoted_object": {"page_id": trang}, "targeting": nguoi_xem,
        })

    def tao_mau_tin_nhan(
        self, tai_khoan: str, ten: str, trang: str, *, loi_chinh: str, tieu_de: str,
        anh: str | None, video: str | None, anh_bia: str,
    ) -> str:
        nut = {"type": "MESSAGE_PAGE", "value": {"app_destination": "MESSENGER"}}
        if video:
            noi: dict = {"video_data": {"video_id": video, "image_url": anh_bia, "message": loi_chinh, "title": tieu_de,
                                        "call_to_action": nut}}
        else:
            noi = {"link_data": {"image_hash": anh, "link": f"https://www.facebook.com/{trang}", "message": loi_chinh,
                                 "name": tieu_de, "call_to_action": nut}}
        return self._tao(f"{self._act(tai_khoan)}/adcreatives",
                         {"name": ten, "object_story_spec": {"page_id": trang, **noi}})

    def tao_quang_cao(self, tai_khoan: str, ten: str, nhom: str, mau: str) -> str:
        return self._tao(f"{self._act(tai_khoan)}/ads", {
            "name": ten, "adset_id": nhom, "creative": {"creative_id": mau}, "status": "ACTIVE"})
