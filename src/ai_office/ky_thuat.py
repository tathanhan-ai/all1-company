"""Nhận ra câu AI hỏi chủ shop mà thật ra là nhờ việc kỹ thuật (chạy lệnh, chép tệp, cài, khởi động lại).

Khác `thong_bao.loi_ky_thuat` (kiểm lời lẽ tin gửi chủ): ở đây là kiểm *việc bị nhờ* trong câu hỏi của AI.
Câu hỏi như vậy không đi tới chủ; hook đưa nó cho người cài đặt.
"""
from __future__ import annotations

import re

from .text_vn import nfc

_VERB = r"(?:chạy|chép|sao chép|copy|di chuyển|dời|xoá|xóa|sửa|dán)"  # "mở file" một mình chưa đủ (xem _WEAK)
_THING = r"(?:file|tệp|thư mục|folder)"
# Việc nhờ người đọc làm: động từ hành động trong cùng một câu.
_ACTION = (
    r"\b(?:chạy|cài|cài đặt|mở|sửa|chép|sao chép|copy|xoá|xóa|di chuyển|dời|dán|gõ|nhập|"
    r"khởi động|bật|tắt|thoát|restart)\b"
)

# Dấu hiệu đủ rõ tự thân.
_STRONG = [
    r"\bchạy (?:lại )?(?:lệnh|script|kịch bản|file|tệp)\b",
    r"\b(?:dán|gõ|nhập) lệnh\b",
    r"\bnút run\b",
    r"\bclick run\b",
    rf"\b{_VERB} (?:lại )?(?:cái |các |giúp )?{_THING}\b",
    # sửa/xoá dòng của một tệp: dòng có số, hoặc dòng đi cùng tên tệp
    rf"\b(?:sửa|xoá|xóa|chép|dán|thêm) dòng \d+",
    r"\bdòng \d+(?:\s*[-–]\s*\d+)?\b.{0,40}\b(?:file|tệp)\b",
    r"\b(?:file|tệp)\b.{0,40}\bdòng \d+",
    r"\b(?:file|tệp|thư mục) (?:trên|ở|trong) (?:máy|ổ|vps)\b",
    r"\b(?:trên|ở|trong) (?:máy|vps|ổ đĩa)\b.{0,30}\b(?:file|tệp|thư mục)\b",
    r"\b(?:thoát|tắt|đóng)(?: hẳn)? (?:app )?claude(?: desktop| code)?\b",
    r"\bkhởi động lại\b",
    r"\brestart\b",
    r"\bmở lại (?:app|claude|máy)\b",
    r"\bcài(?: đặt)? (?:thêm |lại |mới )?(?:skill|mcp|plugin|phần mềm|công cụ|thư viện|node|python)\b",
    r"\bai cài\b",
    r"\bcài(?: lại| giúp| đặt)?(?: giúp| cho)?(?: em| tôi)? (?:thêm |lại |mới )?(?:extension|tiện ích|phần mềm|ứng dụng|app|plugin|skill|mcp)\b",
    # "máy" trơn chỉ tính khi câu dừng hoặc có lời nhờ ngay sau (máy làm bánh, máy quảng cáo là việc kinh doanh)
    r"\b(?:bật|tắt|khởi động)(?: lại)? (?:máy tính\b|vps\b|máy(?=\s*(?:[.,?!…]|$|rồi\b|giúp\b|lại\b|nhé\b|đi\b|hộ\b)))",
    r"\bcài vào\b",
    r"\b[a-z]:\\",
]
# Từ kỹ thuật chỉ tính khi cùng câu có động từ nhờ làm (nhắc tới để giải thích thì không tính).
_WEAK = [
    r"\bmcp\b",
    r"\bsettings\b",
    r"\bterminal\b",
    r"\bpowershell\b",
    r"\bdòng lệnh\b",
    r"\bcmd\.exe\b",
    r"\bapi key\b",
    r"\.(?:ttf|otf|ps1|py|json|exe|bat|cmd|sh|zip|db|env|yml|yaml|toml)\b",
]
_STRONG_RX = [re.compile(p) for p in _STRONG]
_WEAK_RX = [re.compile(p) for p in _WEAK]
_ACTION_RX = re.compile(_ACTION)
_SPLIT = re.compile(r"[?!;…\n]+|\.(?=\s|$)")


def la_viec_ky_thuat(text: str) -> bool:
    """True nếu `text` nhờ người đọc làm việc kỹ thuật trên máy. Không phân biệt hoa thường, chuẩn NFC."""
    low = nfc(str(text or "")).lower()
    if any(rx.search(low) for rx in _STRONG_RX):
        return True
    for sentence in _SPLIT.split(low):
        if _ACTION_RX.search(sentence) and any(rx.search(sentence) for rx in _WEAK_RX):
            return True
    return False


def van_ban_cau_hoi(questions: list) -> str:
    """Gộp chữ câu hỏi và các lựa chọn của một lô câu hỏi để xét."""
    parts: list[str] = []
    for q in questions or []:
        if not isinstance(q, dict):
            continue
        parts.append(str(q.get("question") or ""))
        parts.append(str(q.get("header") or ""))
        for opt in q.get("options") or []:
            if isinstance(opt, dict):
                parts.append(str(opt.get("label") or ""))
                parts.append(str(opt.get("description") or ""))
            else:
                parts.append(str(opt))
    return "\n".join(p for p in parts if p)  # mỗi mảnh là một câu riêng
