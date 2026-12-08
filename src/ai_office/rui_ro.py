"""Bộ lọc từ khoá rủi ro: ép bài vào nhóm đỏ bất kể AI nghĩ gì (docs/27, bảng đỏ/vàng/xanh)."""

from __future__ import annotations

import re
import unicodedata

MAU_HOP_LE = ("do", "vang", "xanh")

# Từ khoá chữ cái khớp theo ranh giới chữ cái (chữ số không chặn); "%" khớp ở bất kỳ đâu.
TU_KHOA = (
    "giá", "%", "giảm", "miễn phí", "nhất", "số 1", "chữa", "trị", "cam kết",
    "bảo hành", "voucher", "khuyến mãi", "khuyến mại", "trẻ em", "bé", "con nít",
    "bệnh", "sức khoẻ", "sức khỏe", "thuốc",
)


def _mau_khop(tu: str) -> re.Pattern[str]:
    body = r"\s+".join(re.escape(p) for p in tu.split())
    # Chỉ chữ cái liền kề mới chặn khớp; chữ số thì không ("Giá199k" vẫn khớp).
    if tu[0].isalpha():
        body = r"(?<![^\W\d_])" + body
    if tu[-1].isalpha():
        body = body + r"(?![^\W\d_])"
    return re.compile(body)


_MAU = tuple((tu, _mau_khop(tu)) for tu in TU_KHOA)


def _nfc_thuong(s: str) -> str:
    return unicodedata.normalize("NFC", s or "").lower()


def tu_rui_ro(chu_thich: str) -> list[str]:
    """Các từ khoá rủi ro khớp (chữ thường), theo thứ tự xuất hiện đầu tiên, không trùng."""
    text = _nfc_thuong(chu_thich)
    found: list[tuple[int, str]] = []
    for tu, pat in _MAU:
        m = pat.search(text)
        if m:
            found.append((m.start(), tu))
    found.sort()
    return [tu for _, tu in found]


def ep_mau(chu_thich: str, mau_ai: str, co_nguoi_ai: bool) -> str:
    """Trả "do" | "vang" | "xanh". Khớp từ khoá hoặc có người do AI tạo thì đỏ; màu lạ thì đỏ."""
    if co_nguoi_ai or tu_rui_ro(chu_thich):
        return "do"
    return mau_ai if mau_ai in MAU_HOP_LE else "do"
