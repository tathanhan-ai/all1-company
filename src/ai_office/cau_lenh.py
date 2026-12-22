"""Hiểu câu chủ gõ: số tiền được chi, lời đồng ý trống, và chủ bảo làm hay bảo đừng, khoan.

Chỉ xử lý chữ, không đọc sổ. `lenh_chu` dùng làm lớp chặn thứ hai: CEO đọc và hiểu câu trước, máy chặn chỗ hiểu sai rõ
ràng. Chặn nhầm cũng là lỗi (chủ phải nói hai lần), nên ba quy tắc:

* Chữ phủ định chỉ chặn động từ nó đi kèm: "đừng hỏi nữa đăng luôn đi" là bảo đăng.
* Cùng một việc thì lời nói sau cùng thắng: "sao chưa đăng? đăng đi em" là bảo đăng, "đăng đi, à khoan đăng" thì không.
* Lời bảo khoan việc khác không chặn việc này: "đăng bài 2, bài 3 thì khoan đăng".

Câu có dấu thì so có dấu ("đang bán" không phải "đăng bán"); câu gõ không dấu thì so mẫu không dấu riêng."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .text_vn import fold_vn, nfc

# --- Số tiền ----------------------------------------------------------------------------------------------------------

_DON_VI = {
    "k": 1_000, "nghìn": 1_000, "ngàn": 1_000, "nghin": 1_000, "ngan": 1_000,
    "tr": 1_000_000, "triệu": 1_000_000, "trieu": 1_000_000, "củ": 1_000_000,
    "tỷ": 1_000_000_000, "tỉ": 1_000_000_000, "ty": 1_000_000_000,
}
_TIEN_RE = re.compile(
    r"(?<![\w.,])(?P<so>\d{1,3}(?:[.,]\d{3})+|\d+(?:[.,]\d{1,2})?)"
    r"(?:\s*(?P<dv>nghìn|ngàn|nghin|ngan|triệu|trieu|tr|k|củ|tỷ|tỉ|ty)(?P<le>\d{1,3})?(?![^\W\d_])|\s*(?P<dong>đồng|vnđ|vnd|đ)(?!\w))?",
    re.IGNORECASE,
)
_DEM_RE = re.compile(r"\s*(người|lượt|view|follow|like|khách|bài|tin|từ|chữ|đơn|cái|chiếc|sản phẩm|%)")
_DEM_CO_DON_VI_RE = re.compile(r"\s*(view|lượt|luot|follow|like|tim|share|sub|người|nguoi|tương tác|tuong tac|theo dõi|theo doi)(?!\w)")


@dataclass(frozen=True)
class Tien:
    dau: int
    cuoi: int
    gia: int


def cac_tien(text: str) -> list[Tien]:
    """Các số tiền (đồng) trong câu, theo thứ tự: "200k", "1tr5", "1,5 triệu", "300.000đ", "500.000". Số trơn không đơn vị
    thì chỉ nhận khi có dấu ngăn hàng nghìn; số điện thoại, ngày giờ, phần trăm, "500k view" không tính."""
    ra: list[Tien] = []
    thuong = nfc(text or "").lower()
    for m in _TIEN_RE.finditer(thuong):
        so, dv, le = m["so"], m["dv"], m["le"]
        nghin = re.fullmatch(r"\d{1,3}(?:[.,]\d{3})+", so) is not None
        if dv:
            if _DEM_CO_DON_VI_RE.match(thuong, m.end()):
                continue
            gia = float(re.sub(r"[.,]", "", so) if nghin else so.replace(",", ".")) * _DON_VI[dv]
            if le:  # "1tr5" là 1.500.000, "1tr250" là 1.250.000
                gia += int(le) * _DON_VI[dv] / 10 ** len(le)
        elif m["dong"] or (nghin and not _DEM_RE.match(thuong, m.end())):
            gia = float(re.sub(r"[.,]", "", so))
        else:
            continue
        if gia >= 1:
            ra.append(Tien(m.start(), m.end(), round(gia)))
    return ra


def so_tien(text: str) -> list[int]:
    return [t.gia for t in cac_tien(text)]


# "áo len 1tr5", "giá 199k" là giá hàng, không phải tiền được chi; trừ khi theo sau là "một ngày".
_GIA_HANG_RE = re.compile(
    r"(?<!\w)(?:áo|quần|váy|đầm|giày|dép|túi|mũ|nón|khăn|đồ|sản phẩm|mẫu|combo|set|bộ|món|khoá|khóa|giá|bán|sale|còn|"
    r"ao|quan|vay|dam|giay|dep|tui|mu|khan|san pham|mau|gia|ban)\s+"
    r"(?:(?!(?:chạy|chi|tăng|lên|giảm|xuống|quảng|ngân|thêm|với|tối|chay|tang|xuong|quang|ngan|them|voi|toi)\s)\S+\s+){0,2}$"
)
_MOI_NGAY_RE = re.compile(r"\s*(?:/|(?:một|mỗi|1|mot|moi)\s)\s*(?:ngày|ngay|hôm|hom)")
_TU_TOI_RE = re.compile(r"(?<!\w)(?:từ|tu)\s+\S.{0,30}?\s(?:lên|xuống|thành|còn|sang|len|xuong|thanh|con)\s+(?P<moi>.+)")


def _tien_chi(ve: str) -> list[int]:
    return [t.gia for t in cac_tien(ve) if _MOI_NGAY_RE.match(ve, t.cuoi) or not _GIA_HANG_RE.search(ve[: t.dau])]


def tien_duoc_chi(chu: str, trich: str, boi_canh: str = "") -> int | None:
    """Số tiền chủ cho phép chi ở phần `trich` của câu `chu`. Một vế có vài số thì lấy số nhỏ, trừ "từ 200k lên 500k" là
    500k. Chủ chỉ đáp "ừ, làm đi" thì lấy số trong câu CEO vừa hỏi (`boi_canh`), khi câu đó nêu đúng một số."""
    if not cac_tien(chu):
        hoi = {g for ve in _cac_ve(boi_canh) for g in _tien_chi(ve)} if la_dong_y(chu) else set()
        return hoi.pop() if len(hoi) == 1 else None
    if not cac_tien(trich):
        return None
    gon_trich = gon(trich).lower()
    ve_co_tien = [v for v in map(gon, _cac_ve(chu)) if cac_tien(v)]
    so: list[int] = []
    for v in [v for v in ve_co_tien if v in gon_trich or gon_trich in v] or [gon_trich]:
        m = _TU_TOI_RE.search(v)
        so += (_tien_chi(m["moi"]) if m else []) or _tien_chi(v)
    return min(so) if so else None


# --- Tách câu, tách vế -------------------------------------------------------------------------------------------------


def gon(text: object) -> str:
    return " ".join(nfc(str(text or "")).split())


def _cac_ve(text: str) -> list[str]:
    return [v for v in re.split(r"[;!?\n]|[.,](?!\d)", nfc(text or "").lower()) if v.strip()]


def khong_dau(text: str) -> bool:
    return nfc(text).lower() == fold_vn(text).lower()


def _co_chu(mau: str, text: str) -> re.Match[str] | None:
    return re.search(rf"(?<!\w)(?:{mau})(?!\w)", text)


# --- Lời đồng ý trống ---------------------------------------------------------------------------------------------------

# "ừ, làm đi em", "ok em chạy bài 2 đi": cả câu chỉ gồm các chữ này và số thứ tự, và có ít nhất một cụm đồng ý. So cả câu
# nên "Được bao nhiêu khách rồi em?" hay "để cô xem đã" không lọt.
_CHU_DONG_Y = frozenset(
    "ừ ừa ừm uh um uhm ok oke okay okie okê yes có được đồng ý duyệt chốt nhất trí đúng phải chuẩn làm chạy đăng tiến hành "
    "triển khai cứ thế vậy rồi luôn đi nhé nha nhá ạ dạ vâng em anh chị cô chú bác đó đấy này kia theo như đề xuất thử giúp "
    "ngay cho bài số mẫu chiến dịch quảng cáo tiếp nào tăng giảm lên xuống bật gửi mình bạn sếp cảm cám ơn".split()
)
_CUM_DONG_Y = (
    r"ừ|ừa|ừm|uh|um|uhm|ok|oke|okay|okie|okê|yes|có(?!\s+(?:bài|số|mẫu|quảng|chiến))|được(?!\s+(?:bài|mẫu)\s+nào)|vâng|"
    r"đồng ý|duyệt|chốt|nhất trí|đúng rồi|phải rồi|chuẩn rồi|làm đi|làm luôn|chạy đi|chạy luôn|đăng đi|đăng luôn|tiến hành|"
    r"triển khai|cứ thế"
)


def la_dong_y(text: str) -> bool:
    chu = [c for c in re.split(r"[\s,.!;:()…]+", nfc(text or "").lower()) if c]
    if not chu or len(chu) > 14 or "?" in text:
        return False
    tran = khong_dau(text)
    cho_phep = {fold_vn(c) for c in _CHU_DONG_Y} if tran else _CHU_DONG_Y
    if any(c not in cho_phep and not (re.fullmatch(r"\d{1,2}", c) and i) for i, c in enumerate(chu)):
        return False
    return _co_chu(fold_vn(_CUM_DONG_Y) if tran else _CUM_DONG_Y, " ".join(chu)) is not None


# --- Bảo làm hay bảo đừng -----------------------------------------------------------------------------------------------

_MANH, _MANH_TRAN = r"đừng|chớ|khoan", r"dung|khoan"  # đứng trước động từ trong cùng vế là không làm
_YEU, _YEU_TRAN = r"không|khong|ko|hông|chưa|khỏi|huỷ|hủy", r"khong|ko|chua|khoi|huy"  # chỉ khi cách động từ tối đa 4 chữ
# Giữa chữ phủ định và động từ đang xét có động từ khác thì chữ phủ định thuộc về động từ kia ("đừng hỏi nữa đăng đi").
_VIEC_KHAC = r"hỏi|chờ|đợi|lo|ngại|duyệt|xin|trình|báo|nhắc|xem|sợ|thấy|viết|sửa|nghĩ|rảnh|hiểu|biết|kịp"
_VIEC_KHAC_TRAN = r"hoi|doi|lo|ngai|duyet|xin|trinh|nhac|xem|thay|viet|sua|nghi|ranh|hieu|biet|kip"
_NGAT_VE = re.compile(r"[.!?;,:\n]|(?<!\w)(?:nhưng|còn|rồi|xong|nhung|roi)(?!\w)")
_CAU_RE = re.compile(r"(?:[^.!?;\n]|[.](?=\w))+[.!?;]*")
_XIN_RE = re.compile(r"[,\s]*(?<!\w)(?:được|đc|duoc|dc)\s+(?:không|ko|hông|khong)(?:\s+(?:em|anh|chị|chi|ạ))*\s*[?!.]*$")
_XUNG = r"(?:\s+(?:em|anh|chị|chi|ạ|a|vậy|thế|nhỉ|ta|vay|the))*\s*[!.]*$"
_HOI_CHUA_RE = re.compile(rf"(?<!\w)(?:chưa|không|ko|hông|chua|khong){_XUNG}")
_HOI_TU_RE = re.compile(rf"(?<!\w)(?:hả|à|hử|sao|gì|nào|mấy|ha|gi|nao){_XUNG}")
_LAM_GI_RE = re.compile(r"\s+(?:(?:bài|cái|mẫu|bai|cai|mau)\s+)?(?:gì|sao|thế nào|gi|the nao)(?!\w)|[^.!?;,]*\s(?:nào|gì)\s+thì\s")  # "đăng bài gì bây giờ em"
_GIUC_RE = re.compile(r"(?<!\w)(?:đi|nhé|nha|luôn|ngay|thôi|di|nhe|luon|thoi)(?!\w)")
_KHOAN_SAU_RE = re.compile(
    r"(?<!\w)(?:khoan|chưa|chua)(?:\s+(?:đã|da|nhé|nhe|nha|em|ạ|vội|voi))*\s*$|(?<!\w)(?:thì|thi)\s+(?:khoan|chưa|chua|đừng|thôi|dung|thoi)(?!\w)"
)
# "ngừng đăng bài", "hoãn đăng", "rồi hẵng đăng", "mai hãy đăng": có động từ nhưng là bảo dừng, hoặc để sau.
_THOI_LAM_RE = re.compile(r"(?<!\w)(?:ngừng|dừng|hoãn|gỡ|rút|lùi|ngung|hoan|go|rut|lui)(?:\s+(?:việc|viec))?\s*$")
_DE_SAU_RE = re.compile(
    r"(?<!\w)(?:hẵng|hẳng)(?!\w)[^.!?;,]*$|(?<!\w)ai\s+(?:cho|bảo|lại)(?!\w)[^.!?;,]*$|(?<!\w)(?:rồi|xong|mai|mốt|sau|lát|tối|chiều|roi|mot|lat|toi|chieu)\s+(?:nữa\s+)?(?:hãy|hay)\s*$"
)
_DOI_TUONG_RE = re.compile(
    r"(?<!\w)(?:bài|phiếu|chiến dịch|nhóm|mẫu|vai|quảng cáo|camp|bai|phieu|chien dich|nhom|quang cao)\s+(?:số\s+|so\s+)?([\w-]+)"
    r"|(?<!\w)((?:t|dec|red|qc)-?\d[\w-]*|\d{6}-\d+\w?)"
)


def doi_tuong(text: str) -> frozenset[str]:
    """Tên các thứ được gọi đích danh: "bài 2" → 2, "vai sale" → sale, "T1221-02"."""
    return frozenset(a or b for a, b in _DOI_TUONG_RE.findall(nfc(text or "").lower()))


@dataclass(frozen=True)
class Cho:
    """Một chỗ trong câu nhắc tới việc đang xét."""

    dau: int
    viec: str
    bao_lam: bool
    doi_tuong: frozenset[str]


def _phu_dinh(ve_truoc: str, tran: bool) -> bool:
    """Chữ phủ định trong vế đứng trước động từ có đang nhắm vào chính động từ đó không."""
    manh, yeu = (_MANH_TRAN, _YEU_TRAN) if tran else (_MANH, _YEU)
    cho = list(re.finditer(rf"(?<!\w)(?:(?P<m>{manh})|{yeu})(?!\w)", ve_truoc))
    if not cho:
        return False
    giua = ve_truoc[cho[-1].end() :]
    return (cho[-1]["m"] is not None or len(giua.split()) < 4) and _co_chu(_VIEC_KHAC_TRAN if tran else _VIEC_KHAC, giua) is None


def _la_cau_hoi(cau: str) -> bool:
    c = _XIN_RE.sub("", cau.strip())  # "đăng giúp chị được không em?" là nhờ, không phải hỏi
    return c.endswith("?") or _HOI_CHUA_RE.search(c) is not None or (_HOI_TU_RE.search(c) is not None and _GIUC_RE.search(c) is None)


def cac_cho(text: str, mau: str, mau_tran: str) -> list[Cho]:
    thuong = nfc(text or "").lower()
    tran = khong_dau(thuong)
    tim = re.compile(rf"(?<!\w)(?:{mau_tran if tran else mau})(?!\w)")
    ra: list[Cho] = []
    for c in _CAU_RE.finditer(thuong):
        cau, hoi = c.group(0), _la_cau_hoi(c.group(0))
        for m in tim.finditer(cau):
            truoc, sau = cau[: m.start()], cau[m.end() :]
            ve, het = _NGAT_VE.split(truoc)[-1], _NGAT_VE.split(sau)[0]
            khong = (
                hoi or _LAM_GI_RE.match(sau) or _phu_dinh(ve, tran) or _KHOAN_SAU_RE.search(het) or _THOI_LAM_RE.search(ve) or _DE_SAU_RE.search(truoc)
            )
            ra.append(Cho(c.start() + m.start(), m.group(0), not khong, doi_tuong(ve + m.group(0) + het)))
    return ra


def vi_tri(trich: str, cau: str) -> tuple[int, int] | None:
    m = re.search(rf"(?<!\w){re.escape(trich)}(?!\w)", cau, re.IGNORECASE)
    return m.span() if m else None


def chu_bao(chu: str, trich: str, mau: str, mau_tran: str, *, mot_viec: bool = True) -> bool | None:
    """Trong câu `chu`, phần `trich` có bảo làm việc khớp `mau` không: True có; False là bảo đừng, khoan, để sau, hoặc chỉ
    hỏi; None là không nhắc tới. `mot_viec`: mọi chữ khớp `mau` là một việc; không thì mỗi động từ xét riêng và chỉ cần một
    động từ được bảo làm."""
    cau, t = gon(chu), gon(trich)
    dau, cuoi = vi_tri(t, cau) or (0, len(cau))
    tat_ca = cac_cho(cau, mau, mau_tran)
    trong = [c for c in tat_ca if dau <= c.dau < cuoi]
    if not trong:
        return False if tat_ca and not tat_ca[-1].bao_lam else None
    noi_toi = doi_tuong(t)
    sau = [c for c in tat_ca if c.dau >= cuoi and (c.bao_lam or not c.doi_tuong or not noi_toi or c.doi_tuong & noi_toi)]
    cuoi_cung: dict[str, bool] = {}
    for c in trong:
        cuoi_cung["" if mot_viec else c.viec] = c.bao_lam
    for c in sau:
        khoa = "" if mot_viec else c.viec
        if khoa in cuoi_cung and not c.bao_lam:
            cuoi_cung[khoa] = False
    return any(cuoi_cung.values())


def truoc_trich(chu: str, trich: str) -> str | None:
    """Câu từ chối khi đoạn trích là lời người khác trong ngoặc kép, hoặc bỏ mất chữ "đừng", "khoan" ngay trước nó."""
    cau = gon(chu)
    cho = vi_tri(gon(trich), cau)
    if cho is None:
        return None
    truoc, sau = cau[: cho[0]], cau[cho[1] :]
    if (truoc.count("“") > truoc.count("”") and "”" in sau) or (truoc.count('"') % 2 == 1 and '"' in sau):
        return "Đoạn này nằm trong ngoặc kép: chủ đang chép lời người khác, không phải ra lệnh. Hỏi chủ một câu."
    ve = _NGAT_VE.split(truoc.lower())[-1]
    if _phu_dinh(ve, khong_dau(cau)):
        return f"Ngay trước đoạn trích chủ viết “{ve.strip()}”: trích cả cụm đó. Chủ bảo đừng hay chưa làm thì không làm."
    return None


# --- Đăng bài ----------------------------------------------------------------------------------------------------------

_KHONG_DANH_TU = "".join(rf"(?<!{t} )" for t in ("bài", "lịch", "giờ", "ngày", "khung", "mẫu", "việc"))  # "bài đăng" là tên gọi
_KHONG_DANH_TU_TRAN = "".join(rf"(?<!{t} )" for t in ("bai", "lich", "gio", "ngay", "khung", "mau", "viec"))
DANG = (
    rf"{_KHONG_DANH_TU}(?:đăng(?!\s+(?:ký|kí|nhập))|post)|(?<=bài )(?:đăng|post)(?=\s+(?:luôn|đi|ngay|liền))"
    r"|(?:lên lịch|hẹn giờ|hẹn lịch)\s+(?:đăng|post|bài)|hẹn giờ|lên bài|lên sóng|up(?=\s+(?:bài|lên|đi|luôn|ngay))|xuất bản"
)
DANG_TRAN = (
    rf"{_KHONG_DANH_TU_TRAN}dang(?=\s+(?:bai|luon|di|ngay|lien|fb|fanpage|facebook|giup|het|lai|nhe|nha|hom nay|toi nay|luc|\d|t\d))"
    rf"|(?<=roi )dang|{_KHONG_DANH_TU_TRAN}post|len bai|len lich dang|hen gio|up(?=\s+(?:bai|len|di|luon|ngay))|xuat ban"
)
CHO_LEN = r"duyệt|đồng ý|chốt|làm luôn|làm đi|lên luôn|lên đi|cho lên|cho chạy|chạy đi|chạy luôn|đúng rồi|chuẩn rồi|ok|oke|okay"
_NGUOI = r"(?:chị|anh|cô|chú|bác|em|sếp|mình|tôi|tui|chi|co|bac|sep|minh|toi)"
_CHO_XEM_RE = re.compile(
    rf"(?<!\w)(?:(?:cho|để|gửi|đưa|trình|đợi|chờ|de|gui|dua|doi)\s+(?:lại\s+)?{_NGUOI}\s+(?:\S+\s+)?(?:xem|duyệt|coi|ngó|check|kiểm|đọc|duyet)"
    rf"|(?:xem|duyệt|coi|hỏi|check|duyet|hoi)\s+(?:{_NGUOI}\s+)?(?:trước|truoc))(?!\s+(?:rồi|roi)\s*(?:[,.]|$))(?!\w)"
)
_ROI_DANG_RE = re.compile(
    r"(?<!\w)(?:rồi|xong|và|sau đó|là|roi|va|sau do|la)\s+(?:\S+\s+){0,3}?(?:đăng|post|lên bài|hẹn giờ|lên lịch|dang|len bai|hen gio)"
    r"|(?<!\w)(?:đăng|post|lên bài|dang|len bai)\s+(?:luôn|ngay|đi|liền|luon|di|lien)(?!\w)"
)


def bao_dang(chu: str, trich: str, *, lam_xong_moi_dang: bool = False) -> bool:
    """Chủ có bảo đăng bài không. `lam_xong_moi_dang`: lệnh đã đóng, chỉ nhận khi câu nói rõ làm xong thì đăng."""
    cau, t = gon(chu), gon(trich)
    y = chu_bao(cau, t, DANG, DANG_TRAN)
    if y is False:
        return False
    if y is None and (lam_xong_moi_dang or not (chu_bao(cau, t, CHO_LEN, fold_vn(CHO_LEN)) or la_dong_y(t))):
        return False
    dang = [c.dau for c in cac_cho(cau, DANG, DANG_TRAN) if c.bao_lam]
    for m in _CHO_XEM_RE.finditer(cau.lower()):
        ve = _NGAT_VE.split(cau[: m.start()].lower())[-1]
        rieng = doi_tuong(ve + _NGAT_VE.split(cau[m.end() :].lower())[0])
        if _co_chu(r"không cần|khỏi|đừng|không phải|khong can|khoi|dung", ve) or (rieng and doi_tuong(t) and not rieng & doi_tuong(t)):
            continue
        if not dang or m.start() < max(dang) or re.search(r"trước|truoc", m.group(0)):
            return False
    return not lam_xong_moi_dang or _ROI_DANG_RE.search(cau.lower()) is not None


def bao_khoan_dang(chu: str) -> frozenset[str]:
    """Các bài chủ gọi tên và bảo khoan đăng: "đăng bài 2, bài 3 thì khoan đăng" → {"3"}."""
    cho = cac_cho(gon(chu), DANG, DANG_TRAN)
    return frozenset().union(*(c.doi_tuong for c in cho if not c.bao_lam)) - frozenset().union(*(c.doi_tuong for c in cho if c.bao_lam))


# --- Việc khác -----------------------------------------------------------------------------------------------------------

VIEC = (
    r"đăng(?!\s+(?:ký|kí|nhập))|lên bài|post|hẹn giờ|lên lịch|duyệt|làm|chạy|gửi|nhắn|chi|bật|mở|tắt|tăng|giảm|hạ|nâng|tạo|mua|"
    r"xoá|xóa|chốt|triển khai"
)
VIEC_TRAN = (
    r"dang\s+(?:bai|luon|di|ngay|fb|fanpage|facebook|giup)|len bai|post|hen gio|len lich|duyet|lam|chay|gui|nhan|chi|bat|mo|tat|"
    r"tang|giam|ha|nang|tao|mua|xoa|chot|trien khai"
)
# Động từ của từng việc làm thẳng theo lệnh: chủ nói "đừng bật", "đừng xoá", "đừng nhắn" thì việc đó không được làm.
CUA_VIEC: dict[str, tuple[str, str]] = {
    "bat_vai": (r"bật|mở|kích hoạt|gọi", r"bat|mo|kich hoat|goi"),
    "tat_vai": (r"tắt|dừng|ngừng|cho nghỉ", r"tat|ngung|cho nghi"),
    "xoa_tep": (r"xoá|xóa|dọn|bỏ", r"xoa|don|bo"),
    "sua_tep": (r"sửa|đổi|thay|chỉnh|ghi|nhớ", r"sua|doi|thay|chinh|ghi|nho"),
    "nhan_khach": (r"nhắn|gửi|trả lời|báo|chốt|tạo đơn", r"nhan|gui|tra loi|bao|chot|tao don"),
    "lenh_may": (r"cài|chạy|mở|gỡ|sửa|xoá|xóa|cập nhật", r"cai|chay|mo|go|sua|xoa|cap nhat"),
    "chrome": (r"bấm|đăng|mở|điền|gõ|nhập|chọn|gán|vào", r"bam|mo|dien|go|nhap|chon|gan|vao"),
}


def bao_dung(chu: str, trich: str, viec: str = "") -> bool:
    """Chủ bảo đừng, khoan hay chỉ hỏi về việc này (`viec` là một khoá của `CUA_VIEC`; bỏ trống thì xét mọi động từ)."""
    mau, tran = CUA_VIEC[viec] if viec else (VIEC, VIEC_TRAN)
    return chu_bao(chu, trich, mau, tran, mot_viec=False) is False
