"""Sửa đối tượng Meta có sẵn: bật/tắt nhiều cái, lưu trữ, xoá, sửa trường, sao chép.

Tiền luôn là int theo đơn vị nhỏ nhất ISO 4217; đổi sang đơn vị Meta bằng `_sang_meta` lúc gửi.
Lỗi nền tảng là `LoiNenTang`; yêu cầu sai (trường không hợp lệ, quá giới hạn) là `ValueError`.
"""

from __future__ import annotations

import json
import re
import time
from datetime import datetime, timezone

from .chung import LoiNenTang
from .meta import Meta, _sang_meta

TOI_DA_TRANG_THAI = 50  # số đối tượng mỗi lần bật/tắt
TOI_DA_QC_SAO_CHEP = 50  # số quảng cáo mỗi lần sao chép sâu
SAO_SAU_MOT_LENH = 3  # Meta chỉ sao chép sâu đồng bộ khi nhóm có tối đa 3 quảng cáo
CUA_SO_TIM_LAI = 30.0  # giây: lệch đồng hồ chấp nhận khi tìm lại bản sao theo thời điểm tạo
TOI_DA_TEN = 400
TOI_DA_DAU_DUOI = 50

_CAP_VI = {"chien_dich": "chiến dịch", "nhom": "nhóm quảng cáo", "quang_cao": "quảng cáo"}
_MA_SO = re.compile(r"^\d{1,30}$")
_GIO_ISO = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}(:\d{2}(\.\d+)?)?(Z|[+-]\d{2}:\d{2})$")
# Danh mục đặc biệt nhà ở / việc làm / tài chính (CREDIT là tên cũ).
_DANH_MUC_HEF = {"HOUSING", "EMPLOYMENT", "FINANCIAL_PRODUCTS_SERVICES", "CREDIT"}
_KHONG_DOI_TEN = {"rename_strategy": "NO_RENAME"}

# Trường sửa được theo cấp. Quảng cáo chỉ đổi tên; start_time của chiến dịch Meta chỉ đọc; giá thầu nằm ở nhóm.
_TRUONG_DUOC_SUA = {
    "chien_dich": {"name", "end_time", "daily_budget", "lifetime_budget"},
    "nhom": {"name", "start_time", "end_time", "daily_budget", "lifetime_budget", "bid_amount"},
    "quang_cao": {"name"},
}
_LY_DO_CAM = {
    ("quang_cao", "start_time"): "Quảng cáo Meta chỉ sửa được tên; lịch chạy nằm ở nhóm quảng cáo.",
    ("quang_cao", "end_time"): "Quảng cáo Meta chỉ sửa được tên; lịch chạy nằm ở nhóm quảng cáo.",
    ("quang_cao", "bid_amount"): "Quảng cáo Meta chỉ sửa được tên; giá thầu nằm ở nhóm quảng cáo.",
    ("quang_cao", "daily_budget"): "Ngân sách chỉ có ở chiến dịch hoặc nhóm quảng cáo.",
    ("quang_cao", "lifetime_budget"): "Ngân sách chỉ có ở chiến dịch hoặc nhóm quảng cáo.",
    ("chien_dich", "start_time"): "Thời gian bắt đầu của chiến dịch Meta chỉ đọc; hãy đặt ở nhóm quảng cáo.",
    ("chien_dich", "bid_amount"): "Giá thầu nằm ở nhóm quảng cáo, không phải chiến dịch.",
}


# ---- chung ----
def _kiem_ma(ma: object, nhan: str = "Mã") -> str:
    s = str(ma or "").strip()
    if not _MA_SO.match(s):
        raise ValueError(f"{nhan} Meta chỉ gồm chữ số: {s or '(trống)'}")
    return s


def _so_tk(tai_khoan: str) -> str:
    return Meta._act(str(tai_khoan).strip())[4:]


def _cung_tai_khoan(node: dict, tai_khoan: str, cap: str) -> None:
    if str(node.get("account_id") or "") != _so_tk(tai_khoan):
        raise LoiNenTang("khong_tim_thay", f"Không tìm thấy {_CAP_VI[cap]} {node.get('id', '')} trong tài khoản đã chọn")


def _ten(node: dict) -> str:
    return str(node.get("name") or node.get("id") or "")


def _bay_gio() -> float:
    return time.time()


def _thoi_diem(gia_tri: object) -> float | None:
    """Giây UTC từ chuỗi ISO (Meta trả cả dạng "+0700"); None nếu không đọc được."""
    if not isinstance(gia_tri, str) or not gia_tri:
        return None
    try:
        d = datetime.fromisoformat(gia_tri.replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone.utc)
    return d.timestamp()


def _doc(m: Meta, ma: str, truong: list[str]) -> dict:
    return m._goi("GET", ma, {"fields": ",".join(dict.fromkeys(truong))})


def _co_ngan_sach(node: object) -> bool:
    if not isinstance(node, dict):
        return False
    return any(_so_duong(node.get(k)) for k in ("daily_budget", "lifetime_budget"))


def _so_duong(v: object) -> bool:
    try:
        return float(str(v)) > 0
    except (TypeError, ValueError):
        return False


# ---- bật / tắt nhiều đối tượng ----
def dat_trang_thai_nhieu(m: Meta, ma: list[str], bat: bool) -> dict[str, str]:
    """Bật/tạm dừng 1–50 đối tượng. Trả mã -> "xong" hoặc câu lỗi; một mã lỗi không chặn mã khác.

    Đọc hết trước rồi mới ghi: lỗi xác thực hay bị giới hạn lúc đọc thì không ghi gì cả.
    """
    ds = list(dict.fromkeys(str(x).strip() for x in ma if str(x or "").strip()))
    if not ds:
        raise ValueError("Cần ít nhất 1 mã.")
    if len(ds) > TOI_DA_TRANG_THAI:
        raise ValueError(f"Tối đa {TOI_DA_TRANG_THAI} đối tượng mỗi lần bật/tắt.")
    dich = "ACTIVE" if bat else "PAUSED"
    ra: dict[str, str] = {}
    can_ghi: list[str] = []
    for x in ds:
        if not _MA_SO.match(x):
            ra[x] = "Mã Meta chỉ gồm chữ số."
            continue
        try:
            node = _doc(m, x, ["id", "name", "status", "effective_status"])
        except LoiNenTang as e:
            if e.loai in ("xac_thuc", "gioi_han"):  # cả tài khoản bị chặn: không ghi gì
                return {y: ra.get(y) or f"Chưa đổi: {e}" for y in ds}
            ra[x] = f"Không tìm thấy đối tượng {x}." if e.loai == "khong_tim_thay" else f"Không đọc được: {e}"
            continue
        hien = str(node.get("status") or "")
        if "DELETED" in (hien, str(node.get("effective_status") or "")):
            ra[x] = f"{_ten(node)} đã bị xoá."
        elif hien == "ARCHIVED":
            ra[x] = f"{_ten(node)} đang lưu trữ: Meta không cho bật lại hay tạm dừng, chỉ đổi tên hoặc xoá."
        elif hien == dich:
            ra[x] = "xong"  # đã đúng trạng thái
        else:
            can_ghi.append(x)
    dung: LoiNenTang | None = None
    for x in can_ghi:
        if dung is not None:
            ra[x] = f"Chưa đổi: {dung}"
            continue
        try:
            m._goi("POST", x, {"status": dich})
            ra[x] = "xong"
        except LoiNenTang as e:
            if e.loai == "mang":
                ra[x] = f"Không rõ đã đổi chưa ({e}); kiểm tra lại trước khi thử lại."
            else:
                ra[x] = f"Không đổi được: {e}"
                if e.loai in ("xac_thuc", "gioi_han"):
                    dung = e
    return {x: ra[x] for x in ds}


# ---- lưu trữ, xoá ----
def luu_tru(m: Meta, ma: str) -> None:
    """Đặt ARCHIVED. Gần như không hoàn tác: sau đó Meta chỉ cho đổi tên hoặc xoá. Cấp con cũng ngừng chạy."""
    ma = _kiem_ma(ma)
    node = _doc(m, ma, ["id", "name", "status", "effective_status"])
    if "DELETED" in (str(node.get("status") or ""), str(node.get("effective_status") or "")):
        raise LoiNenTang("tu_choi", f"{_ten(node)} đã bị xoá, không lưu trữ được")
    if node.get("status") == "ARCHIVED":
        return
    m._goi("POST", ma, {"status": "ARCHIVED"})


def xoa(m: Meta, ma: str) -> None:
    """Đặt DELETED. Không hoàn tác; xoá chiến dịch/nhóm là xoá cả cấp con."""
    ma = _kiem_ma(ma)
    node = _doc(m, ma, ["id", "name", "status"])
    if node.get("status") == "DELETED":
        return
    m._goi("POST", ma, {"status": "DELETED"})


# ---- sửa trường ----
def sua_truong(m: Meta, ma: str, cap: str, thay: dict, tien_te: str) -> None:
    """Sửa tên, start_time, end_time, daily_budget, lifetime_budget, bid_amount (tiền: đơn vị nhỏ nhất ISO).

    Khoá "ten" dùng thay "name" cũng được. Trường không hợp lệ với cấp đó -> ValueError, không gọi Meta.
    """
    if cap not in _TRUONG_DUOC_SUA:
        raise ValueError(f"Cấp lạ: {cap}")
    ma = _kiem_ma(ma)
    thay = dict(thay or {})
    if "ten" in thay:
        if "name" in thay:
            raise ValueError("Chỉ truyền một trong hai khoá: ten hoặc name.")
        thay["name"] = thay.pop("ten")
    if not thay:
        raise ValueError("Không có gì để sửa.")
    for k in thay:
        if k not in _TRUONG_DUOC_SUA["nhom"]:
            raise ValueError(f"Không sửa được trường {k} (chỉ: tên, start_time, end_time, ngân sách, giá thầu).")
        if k not in _TRUONG_DUOC_SUA[cap]:
            raise ValueError(_LY_DO_CAM.get((cap, k), f"{_CAP_VI[cap]} không sửa được {k}."))
    if "daily_budget" in thay and "lifetime_budget" in thay:
        raise ValueError("Chỉ đặt một loại ngân sách: hằng ngày hoặc trọn đời.")

    # kiểm tra tĩnh trước mọi lệnh gọi
    if "name" in thay:
        ten = str(thay["name"] or "").strip()
        if not ten or len(ten) > TOI_DA_TEN:
            raise ValueError(f"Tên phải có 1–{TOI_DA_TEN} ký tự.")
        thay["name"] = ten
    for k in ("start_time", "end_time"):
        if k in thay:
            v = thay[k]
            if not isinstance(v, str) or not _GIO_ISO.match(v) or _thoi_diem(v) is None:
                raise ValueError(f"{k} phải là thời điểm ISO-8601 có múi giờ, vd 2026-10-05T08:00:00+07:00.")
    tien: dict[str, int] = {}
    for k in ("daily_budget", "lifetime_budget", "bid_amount"):
        if k in thay:
            v = thay[k]
            if isinstance(v, bool) or not isinstance(v, int) or v <= 0:
                raise ValueError(f"{k} phải là số nguyên dương (đơn vị nhỏ nhất của tiền tệ).")
            so = _sang_meta(v, tien_te)
            if so < 1:
                raise ValueError(f"{k} quá nhỏ so với đơn vị tiền {tien_te}.")
            tien[k] = so

    truong_ket_thuc = "stop_time" if cap == "chien_dich" else "end_time"  # Meta gọi giờ kết thúc chiến dịch là stop_time
    truong = ["id", "name", "status", "effective_status"]
    if cap != "quang_cao":
        truong += ["start_time", truong_ket_thuc, "daily_budget", "lifetime_budget"]
    if cap == "nhom":
        truong += ["bid_amount", "campaign{daily_budget,lifetime_budget}"]
    node = _doc(m, ma, truong)

    gui: dict[str, str] = {}
    if "name" in thay and thay["name"] != node.get("name"):
        gui["name"] = thay["name"]

    bay_gio = _bay_gio()
    bat_dau_cu = _thoi_diem(node.get("start_time"))
    if "start_time" in thay:
        moi = _thoi_diem(thay["start_time"])
        if bat_dau_cu is None or moi != bat_dau_cu:  # cùng thời điểm (khác múi) thì không đổi
            if bat_dau_cu is not None and bat_dau_cu <= bay_gio:
                raise ValueError(
                    f"{_CAP_VI[cap]} đã tới giờ bắt đầu ({node.get('start_time')}), không đổi start_time được nữa; "
                    "chỉ đổi end_time, hoặc sao chép nhóm rồi đặt giờ cho bản sao.")
            gui["start_time"] = thay["start_time"]
    if "end_time" in thay:
        ket_thuc = _thoi_diem(thay["end_time"])
        if ket_thuc is not None and ket_thuc <= bay_gio:
            raise ValueError("Thời gian kết thúc phải ở tương lai.")
        bat_dau = _thoi_diem(thay["start_time"]) if "start_time" in thay else bat_dau_cu
        if bat_dau is not None and ket_thuc is not None and ket_thuc <= bat_dau:
            raise ValueError("Thời gian kết thúc phải sau thời gian bắt đầu.")
        gui[truong_ket_thuc] = thay["end_time"]
    elif "start_time" in gui:
        ket_thuc = _thoi_diem(node.get(truong_ket_thuc))
        if ket_thuc is not None and ket_thuc <= (_thoi_diem(gui["start_time"]) or 0):
            raise ValueError("Thời gian kết thúc phải sau thời gian bắt đầu.")

    loai_ns = next((k for k in ("daily_budget", "lifetime_budget") if k in tien), None)
    if loai_ns:
        if cap == "chien_dich" and not _co_ngan_sach(node):
            raise ValueError("Chiến dịch này để ngân sách ở từng nhóm quảng cáo; hãy sửa ngân sách của nhóm.")
        if cap == "nhom" and _co_ngan_sach(node.get("campaign")):
            raise ValueError("Nhóm này thuộc chiến dịch có ngân sách chung; hãy sửa ngân sách ở chiến dịch.")
        hien = "daily_budget" if _so_duong(node.get("daily_budget")) else (
            "lifetime_budget" if _so_duong(node.get("lifetime_budget")) else None)
        if hien is None and cap == "nhom":
            raise ValueError("Nhóm này chưa có ngân sách riêng, không đặt ngân sách ở cấp này được.")
        if hien and hien != loai_ns:
            raise ValueError("Meta không cho đổi loại ngân sách (hằng ngày <-> trọn đời).")
        gui[loai_ns] = str(tien[loai_ns])
    if "bid_amount" in tien:
        gui["bid_amount"] = str(tien["bid_amount"])

    if gui:
        m._goi("POST", ma, gui)


# ---- sao chép ----
class _Cha:
    """Nơi bản sao được đặt vào. `biet`: mã con có từ trước (None = không rõ -> không tìm lại được)."""

    def __init__(self, ma: str, canh: str, biet: set[str] | None) -> None:
        self.ma, self.canh, self.biet = ma, canh, biet


class _Lan:
    def __init__(self, m: Meta) -> None:
        self.m = m
        self.doi_chieu: dict[str, str] = {}
        self.loi: dict[str, str] = {}
        self.loai_loi: dict[str, str] = {}
        self.canh_bao: list[str] = []
        self.khong_ro: list[str] = []
        self.tong = 0


def _doi_ten_dau(sau: dict) -> dict | None:
    tien_to, hau_to = str(sau.get("tien_to") or ""), str(sau.get("hau_to") or "")
    if not tien_to and not hau_to:
        return None  # mặc định của Meta: thêm " - Copy" (theo ngôn ngữ) vào tên cấp trên cùng
    ra: dict = {"rename_strategy": "ONLY_TOP_LEVEL_RENAME"}
    if tien_to:
        ra["rename_prefix"] = tien_to
    if hau_to:
        ra["rename_suffix"] = hau_to
    return ra


def _khop_ten(goc: object, doi_ten: dict | None):
    """Hàm nhận ra tên bản sao của `goc` theo cách đổi tên đã gửi."""
    src = goc if isinstance(goc, str) else ""
    if doi_ten is None:
        return lambda n: bool(n) and n != src and n.startswith(src)
    if doi_ten.get("rename_strategy") == "NO_RENAME":
        return lambda n: n == src
    dau, duoi = doi_ten.get("rename_prefix", ""), doi_ten.get("rename_suffix", "")
    return lambda n: bool(n) and len(n) > len(src) and n.startswith(dau) and n.endswith(duoi) and src in n


def _goi_sao(m: Meta, ma: str, tham_so: dict) -> dict:
    """POST /{ma}/copies, luôn tạm dừng. Không bao giờ tự gửi lại."""
    than = {"status_option": "PAUSED"}
    for k, v in tham_so.items():
        than[k] = ("true" if v else "false") if isinstance(v, bool) else v if isinstance(v, str) else json.dumps(v)
    return m._goi("POST", f"{ma}/copies", than)


def _con(m: Meta, cha: _Cha) -> list[tuple[str, str | None, float | None]]:
    hang = m._trang(f"{cha.ma}/{cha.canh}", {"fields": "id,name,created_time", "limit": "200"})
    return [(str(h["id"]), h.get("name") if isinstance(h.get("name"), str) else None, _thoi_diem(h.get("created_time")))
            for h in hang if h.get("id")]


def _cha_co_san(m: Meta, ma: str, canh: str) -> _Cha:
    cha = _Cha(ma, canh, None)
    try:
        cha.biet = {r[0] for r in _con(m, cha)}
    except LoiNenTang:
        pass  # không chụp được danh sách trước: bản sao không rõ sẽ không nhận được
    return cha


def _tim_ban_moi(hang, khop, biet: set[str] | None, gui_luc: float) -> tuple[str, list[str]]:
    """("thay", [mã]) | ("khong", []) | ("nhieu", mã) | ("khong_chac", mã). Không bao giờ đoán."""
    tu = gui_luc - CUA_SO_TIM_LAI
    ung: list[str] = []
    for ma, ten, luc in hang:
        if ma in ung or not khop(ten) or (biet is not None and ma in biet):
            continue
        if luc is not None and luc < tu:
            continue
        ung.append(ma)
    if not ung:
        return "khong", []
    if biet is None:
        return "khong_chac", ung
    return ("thay", ung) if len(ung) == 1 else ("nhieu", ung)


def _ly_do(kq: tuple[str, list[str]] | None) -> str:
    if kq is None:
        return "không đọc lại được danh sách"
    loai, ds = kq
    if loai == "khong":
        return "chưa thấy bản sao, Meta có thể hiện trễ"
    if loai == "nhieu":
        return f"thấy {len(ds)} bản mới cùng tên: {', '.join(ds[:5])}"
    return f"thấy bản cùng tên ({', '.join(ds[:5])}) nhưng không chắc là bản vừa sao"


def _tim_lai(m: Meta, cha: _Cha, khop, gui_luc: float) -> tuple[str, list[str]] | None:
    try:
        return _tim_ban_moi(_con(m, cha), khop, cha.biet, gui_luc)
    except LoiNenTang:
        return None


def _sao_mot(lan: _Lan, cap: str, nguon: dict, tham_so: dict, khoa: str, cha: _Cha, khop) -> tuple[str | None, dict]:
    """Một lệnh sao chép. Kết quả không rõ thì đọc lại cha và khớp theo tên, không gửi lại."""
    src, nhan = str(nguon["id"]), f"{_CAP_VI[cap]} {_ten(nguon)}"
    lan.tong += 1
    gui_luc = _bay_gio()
    loi: LoiNenTang | None = None
    try:
        tl = _goi_sao(lan.m, src, tham_so)
        if tl.get(khoa):
            moi = str(tl[khoa])
            if cha.biet is not None:
                cha.biet.add(moi)
            lan.doi_chieu[src] = moi
            return moi, tl
    except LoiNenTang as e:
        if e.loai != "mang":
            lan.loi[src], lan.loai_loi[src] = str(e), e.loai
            lan.canh_bao.append(f"Không sao chép được {nhan}: {e}")
            return None, {}
        loi = e
    # Meta trả lỗi mạng/5xx, hoặc trả lời mà không có mã: có thể đã sao chép
    kq = _tim_lai(lan.m, cha, khop, gui_luc)
    if kq is not None and kq[0] == "thay":
        moi = kq[1][0]
        if cha.biet is not None:
            cha.biet.add(moi)
        lan.doi_chieu[src] = moi
        lan.canh_bao.append(f"Meta báo lỗi/không trả mã nhưng {nhan} đã được sao chép (mã {moi}); dùng mã này, không sao chép lại.")
        return moi, {}
    cha.biet = None  # từ giờ không phân biệt được con của cha này nữa
    lan.khong_ro.append(src)
    lan.loi[src] = (f"Không rõ kết quả ({_ly_do(kq)}){f' [{loi}]' if loi else ''}: có thể đã được sao chép vào "
                    f"{cha.ma}; KHÔNG sao chép lại, kiểm tra trước.")
    lan.loai_loi[src] = "mang"
    lan.canh_bao.append(f"Không rõ kết quả sao chép {nhan} ({_ly_do(kq)}); KHÔNG sao chép lại.")
    return None, {}


def _sao_nhanh_nhom(lan: _Lan, nhom: dict, qcs: list[dict], cha: _Cha, doi_ten: dict | None, sau_: bool) -> str | None:
    """Sao một nhóm vào `cha` rồi tới quảng cáo của nó (sâu một lệnh khi có 1–3 quảng cáo)."""
    mot_lenh = sau_ and 0 < len(qcs) <= SAO_SAU_MOT_LENH
    tham_so: dict = {"campaign_id": cha.ma, "deep_copy": mot_lenh}
    if doi_ten:
        tham_so["rename_options"] = doi_ten
    so_khong_ro = len(lan.khong_ro)
    moi, tl = _sao_mot(lan, "nhom", nhom, tham_so, "copied_adset_id", cha, _khop_ten(nhom.get("name"), doi_ten))
    if not moi:
        if sau_:
            ly_do = ("Bỏ qua vì không rõ kết quả sao chép nhóm (KHÔNG sao chép lại)." if len(lan.khong_ro) > so_khong_ro
                     else "Bỏ qua vì sao chép nhóm quảng cáo thất bại.")
            for qc in qcs:
                lan.tong += 1
                lan.loi[str(qc["id"])] = ly_do
        return None
    if not sau_ or not qcs:
        return moi
    cha_qc = _Cha(moi, "ads", set())  # nhóm vừa tạo: biết hết con của nó
    if mot_lenh:
        da_sao = {str(o["source_id"]): str(o["copied_id"]) for o in tl.get("ad_object_ids") or []
                  if str(o.get("ad_object_type") or "").lower() == "ad" and o.get("source_id") and o.get("copied_id")}
        cha_qc.biet.update(da_sao.values())
        hang = None
        if any(str(q["id"]) not in da_sao for q in qcs):
            try:
                hang = _con(lan.m, cha_qc)
            except LoiNenTang:
                hang = None
        for qc in qcs:
            src = str(qc["id"])
            lan.tong += 1
            if src in da_sao:
                lan.doi_chieu[src] = da_sao[src]
                continue
            ten = str(qc.get("name") or "")  # sao sâu giữ nguyên tên con
            kq = None if hang is None else _tim_ban_moi(hang, lambda n, t=ten: n == t, cha_qc.biet, 0.0)
            if kq is not None and kq[0] == "thay" and sum(1 for q in qcs if q.get("name") == qc.get("name")) == 1:
                cha_qc.biet.add(kq[1][0])
                lan.doi_chieu[src] = kq[1][0]
                continue
            lan.khong_ro.append(src)
            lan.loai_loi[src] = "mang"
            lan.loi[src] = (f"Không rõ kết quả ({_ly_do(('nhieu', kq[1]) if kq and kq[0] == 'thay' else kq)}): có thể "
                            f"đã được sao chép vào {moi}; KHÔNG sao chép lại, kiểm tra trước.")
        return moi
    for qc in qcs:
        _sao_mot(lan, "quang_cao", qc, {"adset_id": moi, "rename_options": _KHONG_DOI_TEN}, "copied_ad_id", cha_qc,
                 _khop_ten(qc.get("name"), _KHONG_DOI_TEN))
    return moi


def _canh_bao_hef(nhom: dict, danh_muc: object) -> str | None:
    """Nhóm thuộc chiến dịch nhà ở/việc làm/tài chính có nhắm chi tiết mà chưa đặt rõ advantage_audience: Meta từ chối sao."""
    ds = [str(x) for x in danh_muc] if isinstance(danh_muc, list) else []
    if not any(x in _DANH_MUC_HEF for x in ds):
        return None
    nham = nhom.get("targeting") if isinstance(nhom.get("targeting"), dict) else {}
    tu_dong = nham.get("targeting_automation") if isinstance(nham.get("targeting_automation"), dict) else {}
    if tu_dong.get("advantage_audience") is not None:
        return None
    if not any(isinstance(nham.get(k), list) and nham[k] for k in ("custom_audiences", "flexible_spec", "interests", "behaviors")):
        return None
    return (f"Nhóm {_ten(nhom)} ({nhom.get('id')}) thuộc chiến dịch danh mục đặc biệt, có nhắm chi tiết nhưng chưa đặt rõ "
            "advantage_audience; Meta sẽ từ chối sao chép. Đặt rõ advantage_audience cho nhóm nguồn trước.")


def _ket_qua(lan: _Lan, goc: str | None) -> dict:
    so_loi = len(lan.loi)
    dau = (f"Đã sao chép {lan.tong - so_loi}/{lan.tong} đối tượng; {so_loi} lỗi." if so_loi
           else f"Đã sao chép {lan.tong} đối tượng.")
    return {"ma_moi": goc, "doi_chieu": dict(lan.doi_chieu), "loi": dict(lan.loi), "khong_ro": list(lan.khong_ro),
            "canh_bao": [dau, *lan.canh_bao, "Mọi bản sao đang TẠM DỪNG; quảng cáo mới cần Meta duyệt trước khi chạy."]}


def _loi_khong_ro(lan: _Lan, goc: str | None) -> LoiNenTang:
    """Kết thúc khi còn đối tượng không rõ kết quả: báo lỗi "mang", kèm `ket_qua` để ghi sổ phần đã sao."""
    e = LoiNenTang("mang", (
        f"Sao chép chưa rõ kết quả: đã sao {len(lan.doi_chieu)} đối tượng"
        f"{f' (bản sao gốc {goc}, đang TẠM DỪNG)' if goc else ''}; {len(lan.khong_ro)} đối tượng không rõ đã sao hay chưa "
        f"(nguồn: {', '.join(lan.khong_ro[:5])}{' ...' if len(lan.khong_ro) > 5 else ''}). KHÔNG sao chép lại."))
    e.ket_qua = _ket_qua(lan, goc)  # type: ignore[attr-defined]
    return e


def sao_chep(m: Meta, tai_khoan: str, ma: str, cap: str, *, sau: dict) -> dict:
    """Sao chép chiến dịch / nhóm / quảng cáo; mọi bản sao TẠM DỪNG.

    `sau`: deep (bool), tien_to, hau_to, cha_moi (chiến dịch đích khi sao nhóm, nhóm đích khi sao quảng cáo),
    cho_phep_thieu_nham (nhận cho đủ giao diện; Meta sao nguyên nhắm mục tiêu nên không dùng tới).
    Trả {"ma_moi", "doi_chieu": {mã cũ: mã mới}, "loi", "khong_ro", "canh_bao"}. Còn đối tượng không rõ kết quả
    thì ném LoiNenTang("mang") có thuộc tính `ket_qua` (cùng dạng) - KHÔNG được sao chép lại.
    """
    if cap not in _CAP_VI:
        raise ValueError(f"Cấp lạ: {cap}")
    sau = dict(sau or {})
    la = set(sau) - {"deep", "tien_to", "hau_to", "cha_moi", "cho_phep_thieu_nham"}
    if la:
        raise ValueError(f"Tuỳ chọn sao chép lạ: {', '.join(sorted(la))}")
    ma = _kiem_ma(ma)
    sau_ = bool(sau.get("deep"))
    if any(len(str(sau.get(k) or "")) > TOI_DA_DAU_DUOI for k in ("tien_to", "hau_to")):
        raise ValueError(f"Tiền tố/hậu tố tên tối đa {TOI_DA_DAU_DUOI} ký tự.")
    cha_moi = _kiem_ma(sau["cha_moi"], "Mã cha đích") if sau.get("cha_moi") else None
    doi_ten = _doi_ten_dau(sau)
    lan = _Lan(m)

    if cap == "chien_dich":
        if cha_moi:
            raise ValueError("Chiến dịch không có cấp cha; bỏ cha_moi.")
        cd = _doc(m, ma, ["id", "name", "account_id", "objective", "daily_budget", "lifetime_budget",
                          "smart_promotion_type", "special_ad_categories"])
        _cung_tai_khoan(cd, tai_khoan, "chien_dich")
        if cd.get("smart_promotion_type") in ("AUTOMATED_SHOPPING_ADS", "SMART_APP_PROMOTION"):
            raise ValueError("Meta không còn cho sao chép chiến dịch Advantage+ Shopping/App kiểu cũ.")
        ke_hoach: list[tuple[dict, list[dict]]] = []
        if sau_:
            nhoms = m._trang(f"{ma}/adsets", {"fields": "id,name,end_time,status,targeting", "limit": "200"})
            qcs = m._trang(f"{ma}/ads", {"fields": "id,name,adset_id,status", "limit": "200"})
            if len(qcs) > TOI_DA_QC_SAO_CHEP:
                raise ValueError(f"Chiến dịch có {len(qcs)} quảng cáo, vượt giới hạn {TOI_DA_QC_SAO_CHEP} mỗi lần sao chép; "
                                 "hãy sao chép từng nhóm.")
            ke_hoach = [(n, [q for q in qcs if str(q.get("adset_id")) == str(n["id"])]) for n in nhoms]
            for n, _ in ke_hoach:
                het = _thoi_diem(n.get("end_time"))
                if het is not None and het < _bay_gio():
                    lan.canh_bao.append(f"Nhóm {_ten(n)} đã hết lịch chạy; bản sao giữ lịch cũ, sửa end_time trước khi bật.")
                hef = _canh_bao_hef(n, cd.get("special_ad_categories"))
                if hef:
                    lan.canh_bao.append(hef)
        # 1. chiến dịch (nông) - lỗi ở đây thì dừng hết
        tham_so: dict = {"deep_copy": False}
        if doi_ten:
            tham_so["rename_options"] = doi_ten
        try:
            moi = _goi_sao(m, ma, tham_so).get("copied_campaign_id")
        except LoiNenTang as e:
            if e.loai != "mang":
                raise
            moi = None
        if not moi:
            raise LoiNenTang("mang", f"Không rõ kết quả: chiến dịch {_ten(cd)} có thể đã được sao chép (đang TẠM DỪNG). "
                                     "KHÔNG sao chép lại; kiểm tra danh sách chiến dịch trước.")
        moi = str(moi)
        lan.tong += 1
        lan.doi_chieu[ma] = moi
        # 2. từng nhóm (giữ tên) vào chiến dịch mới, rồi quảng cáo
        cha = _Cha(moi, "adsets", set())
        for n, ds in ke_hoach:
            _sao_nhanh_nhom(lan, n, ds, cha, _KHONG_DOI_TEN, True)
        if lan.khong_ro:
            raise _loi_khong_ro(lan, moi)
        return _ket_qua(lan, moi)

    if cap == "nhom":
        nhom = _doc(m, ma, ["id", "name", "account_id", "campaign_id", "daily_budget", "lifetime_budget", "end_time",
                            "targeting", "campaign{special_ad_categories}"])
        _cung_tai_khoan(nhom, tai_khoan, "nhom")
        if not nhom.get("campaign_id"):
            raise LoiNenTang("khong_tim_thay", f"Mã {ma} không phải nhóm quảng cáo")
        cd_dich = cha_moi or str(nhom["campaign_id"])
        danh_muc = (nhom.get("campaign") or {}).get("special_ad_categories") if isinstance(nhom.get("campaign"), dict) else None
        if cha_moi and cha_moi != str(nhom["campaign_id"]):
            dich = _doc(m, cha_moi, ["id", "name", "account_id", "daily_budget", "lifetime_budget", "objective",
                                     "special_ad_categories"])
            _cung_tai_khoan(dich, tai_khoan, "chien_dich")
            danh_muc = dich.get("special_ad_categories")
            if _co_ngan_sach(dich) and _co_ngan_sach(nhom):
                lan.canh_bao.append("Chiến dịch đích dùng ngân sách chung nhưng nhóm nguồn có ngân sách riêng; Meta có thể từ chối.")
            if not _co_ngan_sach(dich) and not _co_ngan_sach(nhom):
                lan.canh_bao.append("Chiến dịch đích để ngân sách ở nhóm nhưng nhóm nguồn không có ngân sách; Meta có thể từ chối.")
        hef = _canh_bao_hef(nhom, danh_muc)
        if hef:
            lan.canh_bao.append(hef)
        qcs = m._trang(f"{ma}/ads", {"fields": "id,name,adset_id,status", "limit": "200"}) if sau_ else []
        if len(qcs) > TOI_DA_QC_SAO_CHEP:
            raise ValueError(f"Nhóm có {len(qcs)} quảng cáo, vượt giới hạn {TOI_DA_QC_SAO_CHEP} mỗi lần sao chép.")
        cha = _cha_co_san(m, cd_dich, "adsets")  # chụp danh sách nhóm TRƯỚC khi sao
        moi = _sao_nhanh_nhom(lan, nhom, qcs, cha, doi_ten, sau_)
        if not moi:
            if ma in lan.khong_ro:
                e = LoiNenTang("mang", f"Không rõ kết quả: nhóm {_ten(nhom)} có thể đã được sao chép vào chiến dịch "
                                       f"{cd_dich} (đang TẠM DỪNG). KHÔNG sao chép lại; kiểm tra trước.")
            else:
                e = LoiNenTang(lan.loai_loi.get(ma, "tu_choi"), f"Không sao chép được nhóm quảng cáo: {lan.loi.get(ma, '')}")
            e.ket_qua = _ket_qua(lan, None)  # type: ignore[attr-defined]
            raise e
        if lan.khong_ro:
            raise _loi_khong_ro(lan, moi)
        return _ket_qua(lan, moi)

    # quảng cáo
    qc = _doc(m, ma, ["id", "name", "account_id", "campaign_id", "adset_id"])
    _cung_tai_khoan(qc, tai_khoan, "quang_cao")
    if not qc.get("adset_id"):
        raise LoiNenTang("khong_tim_thay", f"Mã {ma} không phải quảng cáo")
    nhom_dich = cha_moi or str(qc["adset_id"])
    if cha_moi and cha_moi != str(qc["adset_id"]):
        dich = _doc(m, cha_moi, ["id", "name", "account_id", "campaign_id"])
        _cung_tai_khoan(dich, tai_khoan, "nhom")
        if not dich.get("campaign_id"):
            raise LoiNenTang("khong_tim_thay", f"Mã {cha_moi} không phải nhóm quảng cáo")
    cha = _cha_co_san(m, nhom_dich, "ads")  # chụp danh sách quảng cáo TRƯỚC khi sao
    tham_so = {"adset_id": nhom_dich}
    if doi_ten:
        tham_so["rename_options"] = doi_ten
    lan.tong += 1
    gui_luc = _bay_gio()
    try:
        moi = _goi_sao(m, ma, tham_so).get("copied_ad_id")
    except LoiNenTang as e:
        if e.loai != "mang":
            raise  # từ chối rõ ràng: giữ nguyên lỗi nền tảng
        moi = None
    if not moi:
        kq = _tim_lai(m, cha, _khop_ten(qc.get("name"), doi_ten), gui_luc)
        if kq is None or kq[0] != "thay":
            raise LoiNenTang("mang", f"Không rõ kết quả: quảng cáo {_ten(qc)} có thể đã được sao chép vào nhóm {nhom_dich} "
                                     f"({_ly_do(kq)}), đang TẠM DỪNG. KHÔNG sao chép lại; kiểm tra trước.")
        moi = kq[1][0]
        lan.canh_bao.append(f"Meta báo lỗi/không trả mã nhưng quảng cáo đã được sao chép (mã {moi}); dùng mã này, không sao chép lại.")
    lan.doi_chieu[ma] = str(moi)
    return _ket_qua(lan, str(moi))
