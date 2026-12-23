"""Báo tin Telegram: tin thường cho chủ shop, tin kỹ thuật cho kênh người cài đặt.

* `gui_chu`: tiếng Việt đời thường, có link tới trang điện thoại của chủ (không bao giờ kèm token). Chủ dặn 14/12/2026:
  điện thoại chỉ nhận địa chỉ web mới (bot tự gửi) và việc cần duyệt, nên chỉ tin có `can_duyet=True` mới đi. Tin báo
  trạng thái khác chỉ nằm trên web.
  Tin của công ty nào đi bằng bot của công ty đó; công ty chưa cài bot thì không gửi đi đâu.
* `gui_nguoi_cai_dat`: mọi lỗi kỹ thuật, chỉ gửi tới `installer_chat_ids`, không bao giờ tới chat của chủ.
Chưa cấu hình hoặc Telegram lỗi thì trả `False`, không ném lỗi (trừ lỗi lời lẽ của `gui_chu`).
"""
from __future__ import annotations

import logging
import re
from pathlib import Path
from typing import Any

from .owner_telegram import (
    DEFAULT_OFFICE_URL,
    TelegramApi,
    TelegramError,
    _short,
    load_config,
    nha_bot_cua,
)
from .text_vn import nfc
from .tunnel import read_tunnel_state

log = logging.getLogger(__name__)

WORDING_ERROR = "tin kỹ thuật đi kênh người cài đặt"

# Từ nguyên vẹn (không nằm trong từ dài hơn).
_WORDS = (
    "vai", "phiếu", "Làn Đỏ", "Lv", "OPUS", "token", "session", "viral", "bùng nổ",
    "PowerShell", "terminal", "cmd", "chạy lệnh", "chép tệp", "sửa tệp", "cài lại",
    "khởi động lại máy", "Claude Code",
)
# Chuỗi tìm theo kiểu chứa.
_SUBSTRINGS = (".ps1", ".py", "C:\\")

_LETTER = r"[^\W\d_]"
_WORD_RES = [
    (w, re.compile(rf"(?<!{_LETTER}){re.escape(w.lower())}(?!{_LETTER})")) for w in _WORDS
]
# "đôi vai" (bộ phận cơ thể) không phải vai trò.
_BODY_VAI = re.compile(rf"(?<!{_LETTER})đôi vai(?!{_LETTER})")


def loi_ky_thuat(text: str) -> list[str]:
    """Các từ không được xuất hiện trong tin gửi chủ shop (rỗng = sạch)."""
    low = nfc(text).lower()
    low_vai = _BODY_VAI.sub("đôi _", low)
    found: list[str] = []
    for word, rx in _WORD_RES:
        if rx.search(low_vai):
            found.append(word)
    for sub in _SUBSTRINGS:
        if sub.lower() in low:
            found.append(sub)
    return found


def _base_url(cfg: dict[str, Any]) -> str:
    state = read_tunnel_state() or {}
    base = ("" if state.get("stopped") else str(state.get("public_url") or "").strip()) or str(cfg.get("office_url") or "").strip() or DEFAULT_OFFICE_URL
    return base.rstrip("/")


def _api(cfg: dict[str, Any], api: Any) -> Any:
    return api if api is not None else TelegramApi(str(cfg.get("token") or ""))


def _ma_trong_link(root: Path) -> str:
    """Mã công ty ở `root` khi máy có từ hai công ty đang chạy (các công ty chung một địa chỉ web); một công ty thì rỗng."""
    from .nhieu_cong_ty import dang_chay, ma_cong_ty

    ds = dang_chay()
    ma = ma_cong_ty(root) if len(ds) > 1 else ""
    return ma if any(c.ma == ma for c in ds) else ""


def gui_chu(
    text: str, the: str | None = None, *, can_duyet: bool = False, api: Any = None, home: Path | None = None,
    root: Path | None = None,
) -> bool:
    """Gửi tin cho chủ shop. `the` thêm link `<địa chỉ>/?the=<the>` (không kèm token). `root` là thư mục công ty của tin:
    tin đi bằng bot riêng của công ty đó, link mở đúng công ty đó.

    Không có `can_duyet` thì không gửi gì và trả True: tin coi như đã xử lý xong, bên gọi không thử lại."""
    bad = loi_ky_thuat(text)
    if bad:
        raise ValueError(WORDING_ERROR)
    if not can_duyet:
        return True
    try:
        cfg = load_config(home if root is None else nha_bot_cua(root, home))
    except ValueError as exc:
        log.warning("Chưa gửi được tin cho chủ: %s", exc)
        return False
    chat = cfg.get("owner_chat_id")
    if not cfg.get("token") or not chat:
        return False
    ma = _ma_trong_link(root) if root is not None else ""
    body = nfc(text).strip()
    if the:
        link = f"\n{_base_url(cfg)}/?the={the}" + (f"&cong_ty={ma}" if ma else "")
        body = _short(body, 3500 - len(link)) + link
    else:
        body = _short(body)
    try:
        _api(cfg, api).call("sendMessage", {"chat_id": chat, "text": body})
    except TelegramError as exc:
        log.warning("Không gửi được tin cho chủ: %s", exc)
        return False
    return True


def gui_nguoi_cai_dat(text: str, *, api: Any = None, home: Path | None = None) -> bool:
    """Gửi tin kỹ thuật tới mọi `installer_chat_ids` (trừ chat của chủ). True nếu ít nhất một nơi nhận được."""
    cfg = load_config(home)
    if not cfg.get("token"):
        return False
    owner = cfg.get("owner_chat_id")
    ids = [i for i in (cfg.get("installer_chat_ids") or []) if i != owner]
    if not ids:
        return False
    client = _api(cfg, api)
    body = _short(text)
    ok = False
    for chat in ids:
        try:
            client.call("sendMessage", {"chat_id": chat, "text": body})
            ok = True
        except TelegramError as exc:
            log.warning("Không gửi được tin cho người cài đặt %s: %s", chat, exc)
    return ok
