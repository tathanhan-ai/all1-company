"""Nhận ra câu AI hỏi chủ shop mà thật ra là nhờ việc kỹ thuật (chạy lệnh, chép tệp, cài, khởi động lại).

Khác `thong_bao.loi_ky_thuat` (kiểm lời lẽ tin gửi chủ): ở đây là kiểm *việc bị nhờ* trong câu hỏi của AI.
Câu hỏi như vậy không đi tới chủ; hook đưa nó cho người cài đặt.
"""
from __future__ import annotations

import re

from .text_vn import nfc

_VERB = r"(?:chạy|chép|sao chép|copy|di chuyển|dời|xoá|xóa|sửa|mở|dán|lưu|đổi tên)"
_THING = r"(?:file|tệp|thư mục|folder|dòng|lệnh)"

_PATTERNS = [
    # chạy (lại) lệnh, nút Run, dán lệnh
    r"\bchạy (?:lại )?(?:lệnh|script|kịch bản|file|tệp)\b",
    r"\b(?:dán|gõ|nhập) lệnh\b",
    r"\bnút run\b",
    r"\bclick run\b",
    # thao tác với tệp trên máy
    rf"\b{_VERB} (?:lại )?(?:cái |các |giúp )?{_THING}\b",
    r"\b(?:file|tệp|thư mục) (?:trên|ở|trong) (?:máy|ổ|vps)\b",
    r"\b(?:trên|ở|trong) (?:máy|vps|ổ đĩa)\b.{0,30}\b(?:file|tệp|thư mục)\b",
    # thoát, khởi động lại
    r"\b(?:thoát|tắt|đóng)(?: hẳn)? (?:app )?claude(?: desktop| code)?\b",
    r"\bkhởi động lại\b",
    r"\brestart\b",
    r"\bmở lại (?:app|claude|máy)\b",
    # cài kỹ năng, công cụ, phần mềm
    r"\bcài(?: đặt)? (?:thêm |lại |mới )?(?:skill|mcp|plugin|phần mềm|công cụ|thư viện|node|python|app)\b",
    r"\bai cài\b",
    r"\bmcp\b",
    r"\bskill (?:và|hoặc|,) ?mcp\b",
    # đuôi tệp và đường dẫn
    r"\.(?:ttf|otf|ps1|py|json|exe|bat|cmd|sh|zip|db|env|yml|yaml|toml)\b",
    r"\b[a-z]:\\",
    # nơi cấu hình
    r"\bpowershell\b",
    r"\bterminal\b",
    r"\bsettings\b",
    r"\bdòng lệnh\b",
    r"\bcmd\.exe\b",
    r"\bapi key\b",
]
_RX = [re.compile(p) for p in _PATTERNS]


def la_viec_ky_thuat(text: str) -> bool:
    """True nếu `text` nhờ người đọc làm việc kỹ thuật trên máy. Không phân biệt hoa thường, chuẩn NFC."""
    low = nfc(str(text or "")).lower()
    return any(rx.search(low) for rx in _RX)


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
    return " ".join(p for p in parts if p)
