"""Bàn giao ca đọc là làm tiếp được (`ai_office.ban_giao_ca`, docs/36 mục 7: E8).

Ở văn phòng khách bản 5.3.62, bàn giao ghi "3 khách chờ, xem conv a81f…, chiều nay xong": người sau không biết khách nào, việc
gì, chiều hôm nào. `save_handoff` nay nhận `viec_mo`: mỗi việc còn dở một dòng, đủ bốn ô. Máy lưu cả khi còn thiếu (thà có bản
bàn giao dở còn hơn mất), và trả `can_sua` nói rõ dòng nào thiếu gì để ghi lại.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from collections.abc import Iterable, Mapping
from typing import Any

from .security import che_ten_nguoi, redact_secrets
from .text_vn import nfc

GIO_VN = dt.timezone(dt.timedelta(hours=7))
TOI_DA = 20
KHONG_HAN = "không hạn"
MO_TA_VIEC_MO: dict[str, Any] = {
    "type": "array",
    "description": (
        "Việc còn dở, mỗi khách hay mỗi phiếu một dòng. Người nhận chưa đọc đoạn chat này mà vẫn làm tiếp được."
    ),
    "items": {
        "type": "object",
        "required": ["viec", "khach_hay_viec", "ma", "han"],
        "properties": {
            "viec": {"type": "string", "description": "Phải làm gì tiếp, một câu có động từ: “lên đơn 2 hộp, khách đã cho địa chỉ”"},
            "khach_hay_viec": {"type": "string", "description": "Khách nào hay việc nào, không phải ai đang giữ việc. Không ghi tên thật, số điện thoại: “khách hỏi máy B, trang Facebook 2”"},
            "ma": {"type": "string", "description": "Mã phiếu hay mã hội thoại, chép ĐỦ, không rút gọn. Không có mã thì ghi “không có”"},
            "han": {"type": "string", "description": "Giờ Việt Nam, đủ ngày: “2026-12-24 17:30”. Không có hạn thì ghi “không hạn”"},
        },
    },
}

_CUT = re.compile(r"…|\.\.\.")
_NGAY_GIO = re.compile(r"^(\d{4})-(\d{2})-(\d{2})(?:[ T](\d{1,2}):(\d{2}))?$|^(\d{1,2}):(\d{2})\s+(\d{1,2})/(\d{1,2})(?:/(\d{4}))?$")
_GIO_MO_HO = re.compile(
    r"(?<!\w)(?:hôm nay|hôm qua|ngày mai|sáng mai|chiều mai|tối mai|sáng nay|trưa nay|chiều nay|tối nay|đêm nay|lát nữa|tí nữa|lúc nãy|ban nãy|vừa rồi|tuần sau)(?!\w)",
    re.IGNORECASE,
)


def gio_vn(luc: Any) -> str:
    """Giờ trong kho (UTC) thành giờ Việt Nam cho người và AI đọc."""
    try:
        t = dt.datetime.fromisoformat(str(luc))
    except ValueError:
        return str(luc or "")[:16].replace("T", " ")
    return (t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)).astimezone(GIO_VN).strftime("%Y-%m-%d %H:%M")


def gio_vn_nay(now: dt.datetime | None = None) -> str:
    """Giờ Việt Nam lúc này. Mọi lời máy gửi đoạn chat đều kèm giờ này: AI không có đồng hồ, tự viết giờ là đoán (docs/36 D5)."""
    return (now or dt.datetime.now(dt.timezone.utc)).astimezone(GIO_VN).strftime("%Y-%m-%d %H:%M")


def doc_han(chu: str, now: dt.datetime) -> str | None:
    """Hạn về dạng `YYYY-MM-DD HH:MM` (hoặc chỉ ngày); None khi không đọc được."""
    s = re.sub(r"^(\d{1,2}/\d{1,2}(?:/\d{4})?)\s+(\d{1,2}:\d{2})$", r"\2 \1", " ".join(nfc(chu).split()))  # "24/12 17:00"
    if s.lower() == KHONG_HAN:
        return KHONG_HAN
    m = _NGAY_GIO.match(s)
    if not m:
        return None
    try:
        if m[1]:
            t = dt.datetime(int(m[1]), int(m[2]), int(m[3]), int(m[4] or 0), int(m[5] or 0))
            return t.strftime("%Y-%m-%d %H:%M" if m[4] else "%Y-%m-%d")
        nam = int(m[10] or now.astimezone(GIO_VN).year)
        return dt.datetime(nam, int(m[9]), int(m[8]), int(m[6]), int(m[7])).strftime("%Y-%m-%d %H:%M")
    except ValueError:
        return None


def _o(x: Any) -> str:
    return " ".join(che_ten_nguoi(redact_secrets(nfc(str(x or "")))).split())[:300]


def _la_nguoi_giu(chu: str) -> bool:
    return chu.lower() in ("chủ", "ceo", "khách", "nhân viên", "sales", "sale", "sale-cskh")


def xet(viec_mo: Any, now: dt.datetime) -> tuple[list[dict[str, str]], list[str]]:
    """(các dòng để lưu, các chỗ phải sửa)."""
    if isinstance(viec_mo, str):
        try:
            viec_mo = json.loads(viec_mo or "[]")
        except ValueError:
            viec_mo = []
    dong: list[dict[str, str]] = []
    sua: list[str] = []
    # Dòng viết thành một câu thay vì bốn ô: giữ làm phần việc, và nhắc điền các ô còn lại.
    ds = [x if isinstance(x, Mapping) else {"viec": x} for x in viec_mo if x] if isinstance(viec_mo, Iterable) else []
    for i, x in enumerate(ds[:TOI_DA], 1):
        d = {k: _o(x.get(k)) for k in ("viec", "khach_hay_viec", "ma", "han")}
        thieu = [ten for k, ten in (("viec", "việc gì"), ("khach_hay_viec", "của khách hay phiếu nào"), ("ma", "mã đầy đủ (không có thì ghi “không có”)")) if len(d[k]) < 2]
        if _la_nguoi_giu(d["khach_hay_viec"]):
            thieu.append("khách nào, việc nào, không phải ai đang giữ việc")
        if _CUT.search(d["ma"]):
            thieu.append("mã chép đủ, đang bị rút gọn")
        han = doc_han(d["han"], now)
        if han is None:
            thieu.append("hạn đủ ngày giờ, ví dụ 2026-12-24 17:30, hoặc “không hạn”")
        else:
            d["han"] = han
        if _GIO_MO_HO.search(f"{d['viec']} {d['khach_hay_viec']}"):
            thieu.append("ngày cụ thể thay cho “hôm nay”, “chiều nay”")
        if thieu:
            sua.append(f"Dòng {i}: cần {'; '.join(thieu)}.")
        dong.append(d)
    if len(ds) > TOI_DA:
        sua.append(f"Chỉ lưu {TOI_DA} dòng đầu trong {len(ds)}. Gom việc cùng loại, hoặc lập phiếu.")
    return dong, sua


def xet_chu(**cac_o: str) -> list[str]:
    """Chỗ mơ hồ trong các ô viết tự do."""
    sua = []
    for ten, chu in cac_o.items():
        if m := _GIO_MO_HO.search(chu or ""):
            sua.append(f"{ten}: “{m[0]}” là ngày nào? Người đọc sau không biết. Ghi ngày cụ thể.")
        if re.search(r"\b[0-9a-zA-Z_-]{3,}(?:…|\.\.\.)", chu or "") and re.search(r"\d\w*(?:…|\.\.\.)", chu or ""):
            sua.append(f"{ten}: có mã bị rút gọn. Chép đủ mã, hoặc đưa vào viec_mo.")
    return sua


def dong_doc(viec_mo_json: Any, *, toi_da: int = 10) -> list[str]:
    """Các dòng cho bản tóm đầu ca: hạn gần nhất đứng trước."""
    try:
        ds = [x for x in json.loads(str(viec_mo_json or "[]")) if isinstance(x, dict)]
    except ValueError:
        return []
    ds.sort(key=lambda d: (not re.match(r"\d{4}-", str(d.get("han") or "")), str(d.get("han") or "")))
    ra = [
        f"  • {d.get('viec')} | khách hay việc: {d.get('khach_hay_viec')} | mã: {d.get('ma')} | hạn: {d.get('han') or 'chưa ghi'}" for d in ds[:toi_da]
    ]
    return ra + ([f"  • và {len(ds) - toi_da} việc nữa, xem ops/STATE.md"] if len(ds) > toi_da else [])
