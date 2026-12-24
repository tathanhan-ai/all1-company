"""Bot Telegram riêng của chủ doanh nghiệp (docs/21 giai đoạn 5).

Chủ vận hành từ điện thoại mà không cần mở web:

* nhận thẻ **Làn Đỏ** mới trong `ops/DECISIONS.md` với nút Duyệt / Yêu cầu sửa / Bác bỏ. Duyệt phải bấm
  xác nhận lần hai, sửa thì gõ nội dung cần sửa;
* nhận thẻ đề nghị **quảng cáo** chờ chủ (`/api/v5/qc/cho-duyet`) với nút Duyệt / Bỏ. Duyệt phải bấm xác nhận
  lần hai; lời duyệt gửi `/api/v5/qc/de-nghi/{ma}` có chữ ký của chủ (`khoa.ky`), kèm đúng `ma_bam` chủ đã thấy.
  Thẻ khoá theo thư mục công ty cộng mã đề nghị; thẻ của công ty không đang mở trên `:8080` thì không ghi gì;
* lệnh `/dungqc`, `/chaylaiqc`, `/tathetqc` (hai bước, có chữ ký) dừng, cho chạy lại, tắt hết quảng cáo;
* gõ tin nhắn thường = "Chỉ đạo nhanh" gửi Trực ban, câu trả lời cho đúng lệnh đó được chuyển về Telegram.

Bot chỉ tự nhắn hai loại tin (chủ dặn 14/12/2026): địa chỉ web mới khi tunnel đổi link (`_sync_link`: ghim tin mới, xoá tin
link cũ), và việc đang chờ chủ duyệt hay trả lời (thẻ Làn Đỏ, thẻ quảng cáo, và `_sync_viec_cho`: câu hỏi của nhân sự AI,
bài Fanpage, Sổ tay, phiếu cần chủ…, cùng danh sách với web; câu hỏi thì bấm trả lời ngay, xem `telegram_cau_hoi`). Trạng thái, tiến độ, kết quả chỉ nằm trên web.

**Mỗi công ty một bot riêng** (chủ chốt 23/12/2026, thay kiểu một bot chung của ngày 22/12: tin của công ty mới tạo về
bot của công ty đang có). Bot nào chỉ gọi API máy chủ của công ty mình (cùng đường ghi quyết định với web), có mã bot,
tài khoản ghép và sổ thẻ riêng (`NhaBot`); công ty chưa cài bot thì không nhắn đi đâu, việc chờ chỉ nằm trên web của nó.
Token nằm ngoài thư mục công ty (`<AI_OFFICE_HOME>/secrets/telegram.json`, công ty thêm sau: `telegram-<mã>.json`),
không bao giờ in ra log. Bot chỉ nghe đúng một tài khoản Telegram: tài khoản đã ghép bằng mã 6 số tạo trên web
hoặc bằng lệnh `ai-office telegram ma-ghep` (mã sống 10 phút, sai 5 lần là huỷ).

Cài trên web (13/12/2026): trang Cài đặt của công ty đó, thẻ Telegram. Chủ dán mã của @BotFather; `cai_bot` kiểm với
Telegram, lưu, bật công tắc và tạo mã ghép. Tác vụ `AI-Office-Telegram` chạy `giu_moi_bot` mãi, mỗi công ty một luồng
`giu_bot`: có mã và công tắc bật thì chạy bot, không thì nằm chờ, nên cài, đổi mã, bật, tắt đều không cần PowerShell.
Nhịp sống ghi ở `state/telegram-nhip.json` (công ty thêm sau: `telegram-nhip-<mã>.json`).
"""

from __future__ import annotations

import hashlib
import json
import os
import re
import secrets
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

from . import telegram_cau_hoi as tch
from .nhieu_cong_ty import DAU_CONG_TY
from .text_vn import nfc
from .thay_tep import thay_tep
from .tunnel import read_standalone_token, read_tunnel_state

CHU_HEADER = "X-VanPhong-Chu"
CONFIG_NAME = "telegram.json"
STATE_NAME = "telegram-bot.json"
NHIP_NAME = "telegram-nhip.json"
TOKEN_RE = re.compile(r"^\d{5,15}:[A-Za-z0-9_-]{30,64}$")
TOKEN_TRONG_TIN_RE = re.compile(r"(?<![A-Za-z0-9_-])\d{5,15}:[A-Za-z0-9_-]{30,64}(?![A-Za-z0-9_-])")
NHIP_CHO_S = 3.0  # bot đang tắt hay chưa có mã: xem lại công tắc mỗi 3 giây
NHIP_SONG_S = 120.0  # quá chừng này không có nhịp thì coi như tiến trình bot không chạy
PAIR_TTL_S = 600
PAIR_MAX_WRONG = 5
CONFIRM_TTL_S = 300
NOTE_TTL_S = 600
MAX_CARDS_PER_SYNC = 5
MAX_MESSAGE_CHARS = 3500
SYNC_EVERY_S = 10.0
DEFAULT_OFFICE_URL = "http://127.0.0.1:8080"
ACTOR = "CEO qua Telegram"
VIEC_CHO = "/api/v5/telegram/viec-cho"
# Việc không ai đang đợi (bài tuần, Sổ tay…) để yên chừng này mới nhắn, cho các việc tới liền nhau đi chung một tin. Việc có
# người đang đợi thì nhắn ngay: 14/12/2026 bot chờ 45 giây cho mọi việc nên câu hỏi chủ trả lời sau 78 giây không hề được báo.
CHO_GOM_TIN_S = 20.0
LOAI_BAO_NGAY = frozenset({"xin_quyen", "cau_hoi", "o_may", "can_chu"})
NGHE_S = 5  # mỗi lần nghe Telegram: ngắn để việc mới trên web tới điện thoại trong khoảng 15 giây
TOI_DA_DONG_VIEC = 8

HELP_TEXT = (
    "Bot Văn Phòng AI của anh/chị.\n"
    "Bot chỉ tự nhắn khi địa chỉ web đổi hoặc có việc chờ anh/chị duyệt.\n"
    "• Gõ tin nhắn bình thường = chỉ đạo gửi Trực ban (CEO). Trực ban trả lời sẽ hiện ở đây.\n"
    "• /duyet: xem mọi việc đang chờ anh/chị.\n"
    "• /web: địa chỉ web đang dùng.\n"
    "• /trangthai: Trực ban có đang trực không.\n"
    "• /huy: thôi gõ nội dung yêu cầu sửa.\n"
    "• /dungqc: dừng mọi việc văn phòng tự làm với quảng cáo (quảng cáo đang chạy vẫn chạy).\n"
    "• /chaylaiqc: cho văn phòng làm việc với quảng cáo trở lại.\n"
    "• /tathetqc: tắt hết quảng cáo văn phòng đang quản lý.\n"
    "Bấm Duyệt trên thẻ, hay gõ ba lệnh quảng cáo trên, sẽ được hỏi xác nhận lần hai."
)


class TelegramError(RuntimeError):
    pass


class OfficeError(RuntimeError):
    """Lỗi gọi máy chủ văn phòng; `status` là mã HTTP khi máy chủ có trả lời (None: không tới được máy chủ)."""

    def __init__(self, message: str = "", *, status: int | None = None) -> None:
        super().__init__(message)
        self.status = status


# --- cấu hình (token, chủ đã ghép) -------------------------------------------------------------


@dataclass(frozen=True)
class NhaBot:
    """Chỗ để tệp của bot một công ty thêm sau: cùng thư mục với bot đầu tiên của máy, tên tệp có mã công ty."""

    goc: Path
    ma: str


def _home(home: Path | NhaBot | None = None) -> Path:
    if isinstance(home, NhaBot):
        return home.goc
    if home is not None:
        return Path(home)
    from .workspace_manager import resolve_registry_dir

    return resolve_registry_dir()


def _tep(home: Path | NhaBot | None, thu_muc: str, ten: str) -> Path:
    if isinstance(home, NhaBot):
        ten = ten.replace(".json", f"-{home.ma}.json")
    return _home(home) / thu_muc / ten


def config_path(home: Path | NhaBot | None = None) -> Path:
    return _tep(home, "secrets", CONFIG_NAME)


def state_path(home: Path | NhaBot | None = None) -> Path:
    return _tep(home, "state", STATE_NAME)


def nhip_path(home: Path | NhaBot | None = None) -> Path:
    return _tep(home, "state", NHIP_NAME)


def _so_cong_ty() -> tuple[str, dict[str, Any]]:
    """(mã công ty chính, các công ty có trong sổ máy). Sổ đọc không được thì ném lỗi, để nơi gọi giữ nguyên bot đang chạy."""
    from .workspace_manager import _load_registry

    so = _load_registry()
    cac = {str(ma): e for ma, e in (so.get("companies") or {}).items() if isinstance(e, dict)}
    return str(so.get("active_company") or ""), cac


def _chu_tep_dau(goc: Path) -> str:
    """Mã công ty giữ `telegram.json`. Bản trước 23/12/2026 không ghi: đó là bot của công ty chính."""
    return str(_read_json(goc / "secrets" / CONFIG_NAME).get("cong_ty") or "") or _so_cong_ty()[0]


def nha_bot(ma: str, home: Path | None = None) -> Path | NhaBot:
    """Chỗ để tệp bot của công ty mã `ma` (rỗng: bản phát triển, chưa có công ty)."""
    goc = _home(home)
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", ma):
        return goc
    try:
        return goc if _chu_tep_dau(goc) in ("", ma) else NhaBot(goc, ma)
    except (OSError, ValueError):
        raise ValueError("Danh sách công ty trên máy đang được ghi lại. Thử lại sau vài giây.") from None


def nha_bot_cua(root: Path | str, home: Path | None = None) -> Path | NhaBot:
    from .nhieu_cong_ty import ma_cong_ty

    return nha_bot(ma_cong_ty(root), home)


def _dong_dau(goc: Path) -> None:
    """Ghi `telegram.json` là của công ty nào: sau này đổi công ty chính thì bot vẫn theo công ty của nó."""
    cfg = _read_json(goc / "secrets" / CONFIG_NAME)
    if cfg.get("token") and not cfg.get("cong_ty") and (chinh := _so_cong_ty()[0]):
        _write_json(goc / "secrets" / CONFIG_NAME, {**cfg, "cong_ty": chinh})


def _bot_cua_cong_ty_khac(token: str, home: Path | NhaBot | None) -> str:
    """Tên công ty khác trên máy đang dùng đúng bot này, rỗng nếu không có. Telegram chỉ giao mỗi tin cho một nơi nghe, và
    hai công ty chung một bot thì tin lại lẫn vào nhau."""
    goc, cua_minh = _home(home), config_path(home)
    for tep in [goc / "secrets" / CONFIG_NAME, *sorted((goc / "secrets").glob("telegram-*.json"))]:
        cfg = _read_json(tep) if tep != cua_minh else {}
        if cfg.get("token") and _bot_id(str(cfg["token"])) == _bot_id(token):
            try:
                chinh, cac = _so_cong_ty()
            except (OSError, ValueError):
                chinh, cac = "", {}
            ma = str(cfg.get("cong_ty") or "") or chinh
            if tep.name != CONFIG_NAME and ma not in cac:
                continue  # công ty đã gỡ khỏi máy
            return str((cac.get(ma) or {}).get("display_name") or ma or "khác")
    return ""


def _bot_id(token: str) -> str:
    return token.split(":", 1)[0] if ":" in token else ""


def _read_json(path: Path) -> dict[str, Any]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_json(path: Path, data: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    try:
        thay_tep(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def load_config(home: Path | NhaBot | None = None) -> dict[str, Any]:
    return _read_json(config_path(home))


def save_config(cfg: dict[str, Any], home: Path | NhaBot | None = None) -> None:
    _write_json(config_path(home), cfg)


def valid_token(token: str) -> bool:
    return bool(TOKEN_RE.match(str(token or "").strip()))


def set_token(token: str, bot_username: str, home: Path | NhaBot | None = None) -> dict[str, Any]:
    """Store a checked bot token. A different bot forgets the paired owner (they must pair again)."""
    clean = str(token or "").strip()
    if not valid_token(clean):
        raise ValueError("Token không đúng dạng <số>:<chuỗi> do @BotFather cấp.")
    cfg = load_config(home)
    if khac := _bot_cua_cong_ty_khac(clean, home):
        raise ValueError(f"Bot này đang dùng cho công ty {khac}. Mỗi công ty một bot: tạo bot mới trong @BotFather (/newbot) rồi dán mã bot đó.")
    if cfg.get("token") != clean:
        keep = {k: cfg[k] for k in ("installer_chat_ids", "cong_ty") if k in cfg}
        cfg = {"token": clean, **keep}
    cfg["bot_username"] = str(bot_username or "").lstrip("@")
    cfg["bat"] = True
    if isinstance(home, NhaBot):
        cfg["cong_ty"] = home.ma
    save_config(cfg, home)
    if not isinstance(home, NhaBot):
        try:
            _dong_dau(_home(home))
        except (OSError, ValueError):
            pass  # sổ máy đang bận: tác vụ giữ bot ghi sau
    return public_status(home)


def tim_token(text: str) -> str:
    """Lấy mã bot trong chữ chủ dán vào: đúng mã, hoặc nguyên tin của @BotFather có mã bên trong. Không thấy: ''."""
    thay = set(TOKEN_TRONG_TIN_RE.findall(str(text or "")))
    return thay.pop() if len(thay) == 1 else ""


def cai_bot(text: str, home: Path | NhaBot | None = None, *, tao_api: Callable[[str], Any] | None = None) -> dict[str, Any]:
    """Cài bot từ một lần dán: tìm mã, hỏi Telegram, lưu, bật, và tạo mã ghép nếu chưa ghép ai.

    Lỗi nào cũng là ValueError có câu cho chủ đọc, và chưa lưu gì.
    """
    token = tim_token(text)
    if not token:
        raise ValueError("Chưa thấy mã bot. Dán mã dạng 123456789:ABC... hoặc nguyên tin nhắn của @BotFather.")
    api = (tao_api or TelegramApi)(token)
    try:
        me = api.call("getMe")
        webhook = api.call("getWebhookInfo") or {}
    except TelegramError as exc:
        if "unauthorized" in str(exc).lower() or "not found" in str(exc).lower():
            raise ValueError("Telegram không nhận mã này. Chép lại mã mới nhất trong @BotFather rồi dán lại.") from None
        raise ValueError(f"Chưa hỏi được Telegram: {exc} Kiểm tra mạng rồi bấm lại.") from None
    if webhook.get("url"):
        raise ValueError("Bot này đang nối với một phần mềm khác. Tạo bot mới trong @BotFather (/newbot) rồi dán mã bot đó.")
    status = set_token(token, str((me or {}).get("username") or ""), home)
    if status["da_ghep"]:
        return {"trang_thai": status, "ghep": None}
    return {"trang_thai": status, "ghep": new_pair_code(home)}


def dat_cong_tac(bat: bool, home: Path | NhaBot | None = None) -> dict[str, Any]:
    cfg = load_config(home)
    if bat and not cfg.get("token"):
        raise ValueError("Chưa cài mã bot: dán mã của @BotFather trước khi bật.")
    cfg["bat"] = bool(bat)
    save_config(cfg, home)
    return public_status(home)


def dang_bat(cfg: dict[str, Any]) -> bool:
    """Có mã và công tắc không tắt. Cấu hình cũ chưa có khoá `bat` thì coi là bật."""
    return bool(cfg.get("token")) and cfg.get("bat", True) is True


def new_pair_code(home: Path | NhaBot | None = None, *, now: float | None = None) -> dict[str, Any]:
    cfg = load_config(home)
    if not cfg.get("token"):
        raise ValueError("Chưa cài mã bot: mở trang Cài đặt, thẻ Telegram, dán mã của @BotFather.")
    t = time.time() if now is None else now
    code = f"{secrets.randbelow(1_000_000):06d}"
    cfg["pair"] = {"code": code, "het_han": t + PAIR_TTL_S, "sai": 0}
    save_config(cfg, home)
    bot = str(cfg.get("bot_username") or "")
    return {
        "ma": code,
        "het_han": t + PAIR_TTL_S,
        "bot": bot,
        "giay": PAIR_TTL_S,
        # Mở bằng điện thoại rồi bấm Bắt đầu: Telegram tự gửi `/start <mã>`, chủ không phải gõ gì.
        "lien_ket": f"https://t.me/{bot}?start={code}" if bot else "",
    }


def public_status(home: Path | NhaBot | None = None, *, now: float | None = None) -> dict[str, Any]:
    """What the web may show: never the token, never the owner's Telegram ids."""
    cfg = load_config(home)
    t = time.time() if now is None else now
    pair = cfg.get("pair") or {}
    nhip = _read_json(nhip_path(home))
    song = t - float(nhip.get("luc") or 0) < NHIP_SONG_S
    bat = dang_bat(cfg)
    # Nhịp của bot cũ không nói gì về bot vừa dán mã.
    dung_bot = nhip.get("bot_id") == _bot_id(str(cfg.get("token") or ""))
    viec = str(nhip.get("viec") or "") if song and bat and dung_bot else ""
    return {
        "bat": bat,
        "giu_song": song,
        "dang_chay": viec == "chay",
        "loi": str(nhip.get("loi") or "") if viec == "loi" else "",
        "da_co_token": bool(cfg.get("token")),
        "bot": cfg.get("bot_username", ""),
        "da_ghep": bool(cfg.get("owner_id")),
        "ten_chu": cfg.get("owner_name", ""),
        "dang_cho_ghep": bool(pair.get("code")) and float(pair.get("het_han") or 0) > t,
    }


def telegram_targets(home: Path | NhaBot | None = None) -> tuple[str, list[str]]:
    """Bot token + owner chat for other senders (tunnel link). Empty when not paired."""
    cfg = load_config(home)
    token = str(cfg.get("token") or "")
    chat = cfg.get("owner_chat_id")
    return (token, [str(chat)]) if token and chat else ("", [])


# --- HTTP ------------------------------------------------------------------------------------------

Opener = Callable[[urllib.request.Request, float], Any]


def _default_open(req: urllib.request.Request, timeout: float) -> Any:
    return urllib.request.urlopen(req, timeout=timeout)  # noqa: S310 - fixed https/loopback URLs


class TelegramApi:
    def __init__(self, token: str, *, opener: Opener | None = None) -> None:
        self._token = token
        self._open = opener or _default_open

    def call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 15.0) -> Any:
        body = json.dumps(payload or {}, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            f"https://api.telegram.org/bot{self._token}/{method}",
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        try:
            with self._open(req, timeout) as resp:
                data = json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            try:
                data = json.loads(exc.read().decode("utf-8", errors="replace"))
            except ValueError:
                data = {"ok": False, "description": f"HTTP {exc.code}"}
        except (urllib.error.URLError, OSError, ValueError) as exc:
            # Never echo the request URL: it carries the token.
            raise TelegramError(f"Không gọi được Telegram ({type(exc).__name__}).") from None
        if not data.get("ok"):
            raise TelegramError(str(data.get("description") or "Telegram báo lỗi"))
        return data.get("result")


class OfficeApi:
    def __init__(
        self, base_url: str | Callable[[], str] = DEFAULT_OFFICE_URL, *, opener: Opener | None = None, timeout: float = 20.0,
        cong_ty: str = "",
    ) -> None:
        self._doc_base = base_url if callable(base_url) else lambda: base_url  # bot sống lâu: công ty có thể nghỉ rồi chạy lại
        self.cong_ty = cong_ty  # mã công ty mà lời gọi này nhắm tới; máy chủ của công ty khác từ chối
        self._open = opener or _default_open
        self.timeout = float(timeout)

    @classmethod
    def cua_thu_muc(cls, root: Path | str, *, timeout: float = 20.0) -> "OfficeApi":
        """Cửa gọi máy chủ của chính công ty ở `root`. Công ty đang tạm dừng thì mọi lời gọi báo lỗi, không gọi nhờ công
        ty khác."""
        from .nhieu_cong_ty import dia_chi_may_chu, ma_cong_ty

        return cls(dia_chi_may_chu(root), timeout=timeout, cong_ty=ma_cong_ty(root))

    def request(self, method: str, path: str, body: dict[str, Any] | None = None, *, ky: bool = False) -> dict[str, Any]:
        base = self._doc_base().rstrip("/")
        if not base:
            raise OfficeError("Công ty này đang tạm dừng nên máy chủ của nó không chạy. Bật công ty trên trang web rồi thử lại.")
        data = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        headers = {"Content-Type": "application/json; charset=utf-8", **({DAU_CONG_TY: self.cong_ty} if self.cong_ty else {})}
        # Bot của chủ là một trong hai nơi duy nhất được gửi lời duyệt: kèm mã web đứng riêng (đọc lúc gọi, không ghi log).
        # Chỉ ĐỌC, không bao giờ tạo tệp mã: thiếu/rỗng thì gửi không mã; máy chủ từ chối đường duyệt bằng 403.
        token = read_standalone_token()
        if token:
            headers[CHU_HEADER] = token
        if ky:
            # Đường ghi của phòng quảng cáo (`/api/v5/qc/*`) đòi chữ ký của chủ trên đúng các byte gửi đi; máy chủ kiểm
            # trên đường dẫn đã giải mã, không có phần `?…`. Lỗi khoá: chỉ báo tên loại lỗi, không lộ gì.
            try:
                from .quang_cao import khoa

                ky_path = urllib.parse.unquote(path.split("?", 1)[0])
                headers[khoa.TEN_HEADER_KY] = khoa.ky(method, ky_path, data or b"", int(time.time()))
            except Exception as exc:  # noqa: BLE001
                raise OfficeError(f"Chưa ký được lời duyệt ({type(exc).__name__}).") from None
        req = urllib.request.Request(
            base + path,
            data=data,
            headers=headers,
            method=method,
        )
        try:
            with self._open(req, self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8", errors="replace"))
        except urllib.error.HTTPError as exc:
            try:
                detail = json.loads(exc.read().decode("utf-8", errors="replace")).get("detail")
            except (ValueError, AttributeError):
                detail = None
            raise OfficeError(str(detail or f"Máy chủ văn phòng báo lỗi {exc.code}"), status=exc.code) from None
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise OfficeError("Máy chủ văn phòng chưa chạy hoặc chưa trả lời.") from exc

    def get(self, path: str) -> dict[str, Any]:
        return self.request("GET", path)

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        return self.request("POST", path, body)

    def post_ky(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        """POST có chữ ký của chủ (`X-VanPhong-Ky`), cho đường ghi của phòng quảng cáo."""
        return self.request("POST", path, body, ky=True)


# --- bot ---------------------------------------------------------------------------------------------


def _short(text: str, limit: int = MAX_MESSAGE_CHARS) -> str:
    clean = nfc(str(text or "")).strip()
    return clean if len(clean) <= limit else clean[: limit - 1].rstrip() + "…"


def _card_key(decision_id: str) -> str:
    return hashlib.sha1(decision_id.encode("utf-8")).hexdigest()[:10]


def decision_card(item: dict[str, Any], key: str = "") -> tuple[str, dict[str, Any]]:
    did = str(item.get("decision_id") or item.get("id"))
    key = key or _card_key(did)
    lan = str(item.get("lane") or "Làn Đỏ")
    text = _short(
        f"{'🟡' if 'vàng' in nfc(lan).lower() else '🔴'} {lan} chờ duyệt [{did}]\n"
        f"Phòng: {item.get('department', '')} · Ngày: {item.get('date', '')}\n\n"
        f"{item.get('proposal', '')}\n\n"
        f"Phương án: {item.get('options', '')}"
    )
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "✅ Duyệt", "callback_data": f"d:a:{key}"},
                {"text": "✏️ Yêu cầu sửa", "callback_data": f"d:s:{key}"},
                {"text": "🛑 Bác bỏ", "callback_data": f"d:r:{key}"},
            ]
        ]
    }
    return text, keyboard


# --- thẻ duyệt quảng cáo (`/api/v5/qc/*`) ----------------------------------------------------------------
# Lời trên thẻ đi tới chủ: không dùng từ kỹ thuật bị cấm của `thong_bao.loi_ky_thuat` ("vai", "token", "Lv"…).

QC_CHO_DUYET = "/api/v5/qc/cho-duyet"
QC_DE_NGHI = "/api/v5/qc/de-nghi/"
QC_DUNG = "/api/v5/qc/dung"
QC_TAT_HET = "/api/v5/qc/tat-het"
CAU_TAT_HET = "TẮT HẾT"
# Lệnh dừng/chạy lại/tắt hết quảng cáo: hai bước, thẻ xác nhận mang nonce một lần (`k:ok:<nonce>` / `k:no:<nonce>`).
LENH_QC: dict[str, dict[str, Any]] = {
    "/dungqc": {
        "hoi": "Em sẽ dừng mọi việc em tự làm với quảng cáo. Quảng cáo đang chạy vẫn chạy. Anh/chị chắc chứ?",
        "nut": "✅ Xác nhận dừng",
        "duong": QC_DUNG,
        "than": {"bat": True, "ly_do": "Anh/chị nhắn Dừng qua Telegram"},
        "xong": "Em đã dừng mọi việc tự làm với quảng cáo. Quảng cáo đang chạy vẫn chạy. Gõ /chaylaiqc khi anh/chị muốn em làm lại.",
        "thoi": "Em chưa dừng gì.",
    },
    "/chaylaiqc": {
        "hoi": "Em sẽ tự làm việc với quảng cáo trở lại, trong giới hạn anh/chị đã đặt. Anh/chị chắc chứ?",
        "nut": "✅ Xác nhận chạy lại",
        "duong": QC_DUNG,
        "than": {"bat": False, "ly_do": ""},
        "xong": "Em đã làm việc với quảng cáo trở lại.",
        "thoi": "Em vẫn giữ nguyên như cũ.",
    },
    "/tathetqc": {
        "hoi": "Em sẽ tắt hết quảng cáo văn phòng đang quản lý. Anh/chị chắc chứ?",
        "nut": "✅ Xác nhận tắt hết",
        "duong": QC_TAT_HET,
        "than": {"xac_nhan": CAU_TAT_HET},
        "xong": "",
        "thoi": "Em chưa tắt gì.",
    },
}
CALLBACK_MAX_BYTES = 64  # giới hạn của Telegram cho callback_data


def _qc_key(thu_muc: str, ma: str) -> str:
    """Khoá của thẻ trong `callback_data` và `the_qc`: băm ngắn của thư mục công ty cộng mã đề nghị. Mã đề nghị chỉ
    duy nhất trong một công ty (QC-<ngày>-<số>), nên hai công ty có thể cùng mã: khoá phải gồm cả thư mục."""
    return "h" + _card_key(f"{nfc(str(thu_muc or ''))}\n{ma}")


def _gio_het_han(iso: str) -> str:
    try:
        t = datetime.fromisoformat(str(iso))
    except ValueError:
        return ""
    return f"{t:%H:%M} ngày {t:%d/%m}"


def qc_card(item: dict[str, Any], thu_muc: str = "") -> tuple[str, dict[str, Any]]:
    key = _qc_key(thu_muc, str(item.get("ma") or ""))
    han = _gio_het_han(str(item.get("het_han") or ""))
    text = _short(
        "📣 Quảng cáo chờ anh/chị duyệt\n\n"
        f"{item.get('cau', '')}\n\n"
        + (f"Hết hạn lúc {han}. " if han else "")
        + "Bấm Duyệt sẽ được hỏi xác nhận lần hai."
    )
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "✅ Duyệt", "callback_data": f"q:a:{key}"},
                {"text": "🛑 Bỏ", "callback_data": f"q:b:{key}"},
            ]
        ]
    }
    return text, keyboard


def tin_viec_cho(viec: list[dict[str, Any]], *, moi: bool = True) -> str:
    """Một tin gom các việc đang chờ chủ, xếp theo loại."""
    from .viec_cho_chu import TEN_LOAI

    dong = [f"🔔 {len(viec)} việc {'mới ' if moi else 'đang '}chờ anh/chị" if len(viec) > 1 else "🔔 Có việc chờ anh/chị"]
    loai = ""
    for v in viec[:TOI_DA_DONG_VIEC]:
        if v.get("loai") != loai:
            loai = str(v.get("loai"))
            dong.append(f"\n{TEN_LOAI.get(loai, 'Việc khác')}")
        dong.append(f"• {v.get('tieu_de', '')}")
        if v.get("chi_tiet"):
            dong.append(f"   {v['chi_tiet']}")
    if len(viec) > TOI_DA_DONG_VIEC:
        dong.append(f"\nvà {len(viec) - TOI_DA_DONG_VIEC} việc khác.")
    return _short("\n".join(dong))


class OwnerBot:
    """Bot của một công ty; mọi việc của văn phòng đi qua API của máy chủ công ty đó.

    `ma` là mã công ty (rỗng: bản phát triển). `nhieu` hỏi máy có từ hai công ty không: khi đó link trong tin ghi rõ công
    ty, vì các công ty chung một địa chỉ web."""

    def __init__(
        self,
        *,
        tg: TelegramApi,
        office: OfficeApi,
        home: Path | NhaBot | None = None,
        clock: Callable[[], float] = time.time,
        log: Callable[[str], None] | None = None,
        doc_tunnel: Callable[[], dict[str, Any] | None] = lambda: None,
        ma: str = "",
        ten: str = "",
        nhieu: Callable[[], bool] = lambda: False,
    ) -> None:
        self.doc_tunnel = doc_tunnel
        self.ma, self.ten, self.nhieu = ma, ten, nhieu
        self.tg = tg
        self.office = office
        self.home = home
        self.clock = clock
        self.log = log or (lambda _m: None)
        self.state = _read_json(state_path(home))
        self._last_sync = 0.0

    # state ------------------------------------------------------------------------------------------
    def _save_state(self) -> None:
        _write_json(state_path(self.home), self.state)

    def _ws(self, key: str) -> dict[str, Any]:
        spaces = self.state.setdefault("cong_ty", {})
        return spaces.setdefault(key or "?", {})

    def _khoa_the(self, did: str) -> str:
        """Khoá thẻ có mã công ty: thẻ của công ty khác không bao giờ trùng khoá."""
        return _card_key(f"{self.ma}\n{did}" if self.ma else did)

    def _cua_cong_ty_khac(self, khoa: str) -> bool:
        """Nút, thẻ hay tin `khoa` do bot chung cũ (bản 5.3.79, 5.3.80) gửi cho công ty khác: bấm vào không được ghi sang
        công ty này."""
        if not self.ma:
            return False
        cu = self.state.get("thuoc", {}).get(khoa)
        did = self.state.get("the", {}).get(khoa)
        return cu not in (None, self.ma) or bool(did and khoa not in (_card_key(did), self._khoa_the(did)))

    # sending ----------------------------------------------------------------------------------------
    def _owner_chat(self) -> int | None:
        chat = load_config(self.home).get("owner_chat_id")
        return int(chat) if chat else None

    def send(self, text: str, keyboard: dict[str, Any] | None = None, *, chat_id: int | None = None) -> Any:
        target = chat_id if chat_id is not None else self._owner_chat()
        if target is None:
            return None
        payload: dict[str, Any] = {"chat_id": target, "text": _short(text), "disable_web_page_preview": True}
        if keyboard:
            payload["reply_markup"] = keyboard
        return self.tg.call("sendMessage", payload)

    def _dia_chi_web(self) -> str:
        """Địa chỉ https đang vào được từ ngoài; rỗng khi tunnel tắt hay chưa nối xong."""
        st = self.doc_tunnel() or {}
        url = str(st.get("public_url") or "").strip().rstrip("/")
        return url if url.startswith("https://") and st.get("connector_registered") and not st.get("stopped") else ""

    def _nut_web(self) -> list[dict[str, str]]:
        url = self._dia_chi_web()
        return [{"text": "🌐 Mở web", "url": f"{url}/?the=hop-thu" + (f"&cong_ty={self.ma}" if self.ma and self.nhieu() else "")}] if url else []

    def _link_web(self, url: str) -> str:
        """Địa chỉ mở thẳng công ty của bot này: cả máy chung một địa chỉ, không ghi thì web mở công ty xem lần trước."""
        return f"{url}/?cong_ty={self.ma}" if self.ma and self.nhieu() else url

    def _drop_buttons(self, chat_id: int, message_id: int | None) -> None:
        if not message_id:
            return
        try:
            self.tg.call(
                "editMessageReplyMarkup",
                {"chat_id": chat_id, "message_id": message_id, "reply_markup": {"inline_keyboard": []}},
            )
        except TelegramError:
            pass

    # inbound ----------------------------------------------------------------------------------------
    def handle_update(self, update: dict[str, Any]) -> None:
        if "callback_query" in update:
            self._handle_callback(update["callback_query"])
        elif "message" in update:
            self._handle_message(update["message"])

    def _is_owner(self, user: dict[str, Any] | None, chat: dict[str, Any] | None) -> bool:
        owner = load_config(self.home).get("owner_id")
        return bool(owner) and user is not None and int(user.get("id", 0)) == int(owner) and (
            chat is None or chat.get("type") == "private"
        )

    def _try_pair(self, msg: dict[str, Any], code: str) -> None:
        cfg = load_config(self.home)
        pair = cfg.get("pair") or {}
        chat = msg.get("chat") or {}
        if chat.get("type") != "private" or not pair.get("code") or float(pair.get("het_han") or 0) < self.clock():
            return
        if not secrets.compare_digest(str(pair["code"]), code):
            pair["sai"] = int(pair.get("sai") or 0) + 1
            if pair["sai"] >= PAIR_MAX_WRONG:
                cfg.pop("pair", None)
            else:
                cfg["pair"] = pair
            save_config(cfg, self.home)
            return
        user = msg.get("from") or {}
        cfg.pop("pair", None)
        cfg["owner_id"] = int(user["id"])
        cfg["owner_chat_id"] = int(chat["id"])
        cfg["owner_name"] = nfc(str(user.get("first_name") or ""))[:64]
        save_config(cfg, self.home)
        self.log("Đã ghép tài khoản Telegram của chủ.")
        cua = f"Đây là bot của công ty {self.ten}. " if self.ten else ""
        self.send(f"Đã ghép xong. {cua}Từ giờ bot chỉ nghe tài khoản này.\n\n" + HELP_TEXT, chat_id=int(chat["id"]))

    def _handle_message(self, msg: dict[str, Any]) -> None:
        text = nfc(str(msg.get("text") or "")).strip()
        parts = text.split(maxsplit=1)
        if parts and parts[0].split("@")[0] == "/start" and len(parts) == 2 and parts[1].strip().isdigit():
            self._try_pair(msg, parts[1].strip())
            return
        if not self._is_owner(msg.get("from"), msg.get("chat")):
            return  # stranger or group: say nothing
        if not text:
            self.send("Bot chỉ đọc chữ. Gõ nội dung chỉ đạo bằng chữ nhé.")
            return
        command = parts[0].split("@")[0].lower() if text.startswith("/") else ""
        ghi_chu = self._waiting_note() if not command else None
        cu = str((ghi_chu or {}).get("cty") or self.ma) != self.ma  # đang gõ dở ghi chú của công ty khác, từ bot chung cũ
        if cu or (not command and self._cua_cong_ty_khac(f"tin:{(msg.get('reply_to_message') or {}).get('message_id')}")):
            self.state.pop("cho_ghi_chu", None)
            self._save_state()
            self.send("Tin này của công ty khác nên em chưa gửi gì. Anh/chị trả lời trên trang web hoặc trong bot của công ty đó.")
            return
        self._xu_ly_tin(msg, text, command)

    def _xu_ly_tin(self, msg: dict[str, Any], text: str, command: str) -> None:
        if command in ("/start", "/giup", "/help"):
            self.send(HELP_TEXT)
        elif command == "/trangthai":
            self._send_status()
        elif command == "/duyet":
            self._send_pending(resend=True)
        elif command == "/web":
            url = self._dia_chi_web()
            self.send(f"🔗 Địa chỉ web đang dùng:\n{self._link_web(url)}" if url else "Web chưa mở ra ngoài: chỉ vào được ngay trên máy văn phòng.")
        elif command in LENH_QC:
            self._hoi_lenh_qc(command)
        elif command == "/huy":
            self.state.pop("cho_ghi_chu", None)
            self._save_state()
            self.send("Đã thôi.")
        elif command:
            self.send("Không có lệnh này.\n\n" + HELP_TEXT)
        elif self._waiting_note():
            self._apply_note(text)
        else:
            # Tin chủ chuyển tiếp là lời người khác (khách, đối tác): CEO đọc được nhưng không dùng làm lệnh của chủ.
            self._send_instruction(text, chuyen_tiep=any(msg.get(k) for k in ("forward_origin", "forward_date", "forward_from")))

    def _waiting_note(self) -> dict[str, Any] | None:
        note = self.state.get("cho_ghi_chu")
        if note and float(note.get("het_han") or 0) > self.clock():
            return note
        self.state.pop("cho_ghi_chu", None)
        return None

    def _handle_callback(self, cb: dict[str, Any]) -> None:
        message = cb.get("message") or {}
        chat = message.get("chat") or {}
        if not self._is_owner(cb.get("from"), chat):
            return
        try:
            self.tg.call("answerCallbackQuery", {"callback_query_id": cb.get("id")})
        except TelegramError:
            pass
        bits = str(cb.get("data") or "").split(":")
        if len(bits) != 3 or bits[0] not in ("d", "q", "k", "h"):
            return
        if self._cua_cong_ty_khac(bits[2]):
            self.send("Thẻ này của công ty khác nên em chưa ghi gì. Anh/chị mở công ty đó trên trang web, hoặc dùng bot riêng của nó.")
            return
        self._xu_ly_nut(bits, message)

    def _xu_ly_nut(self, bits: list[str], message: dict[str, Any]) -> None:
        chat = message.get("chat") or {}
        action, key = bits[1], bits[2]
        if bits[0] == "h":
            self._handle_cau_hoi(action, key)
            return
        chat_id = int(chat.get("id") or 0)
        card_msg = message.get("message_id")
        if bits[0] == "k":
            self._handle_lenh_qc_callback(action, key, chat_id=chat_id, card_msg=card_msg)
            return
        if bits[0] == "q":
            self._handle_qc_callback(action, key, chat_id=chat_id, card_msg=card_msg)
            return
        if action in ("a", "s", "r"):
            did = self.state.get("the", {}).get(key)
            if not did:
                self.send("Thẻ này đã cũ. Gõ /duyet để xem các đề xuất đang chờ.")
                return
            if action == "a":
                nonce = secrets.token_hex(4)
                self.state.setdefault("xac_nhan", {})[nonce] = {
                    "id": did,
                    "het_han": self.clock() + CONFIRM_TTL_S,
                    "the": card_msg,
                }
                self._save_state()
                self.send(
                    f"Chắc chắn DUYỆT [{did}]? Đây là việc Làn Đỏ, duyệt xong các phòng sẽ làm thật.",
                    {
                        "inline_keyboard": [
                            [
                                {"text": f"✅ Xác nhận duyệt {did}"[:60], "callback_data": f"d:ok:{nonce}"},
                                {"text": "Huỷ", "callback_data": f"d:no:{nonce}"},
                            ]
                        ]
                    },
                )
            elif action == "s":
                self.state["cho_ghi_chu"] = {"cty": self.ma, "id": did, "het_han": self.clock() + NOTE_TTL_S, "the": card_msg}
                self._save_state()
                self.send(f"Gõ nội dung cần sửa cho [{did}] (gõ /huy để thôi).")
            else:
                self._apply_verdict(did, "reject", "", card_msg=card_msg, chat_id=chat_id)
        elif action in ("ok", "no"):
            pending = self.state.get("xac_nhan", {}).pop(key, None)
            self._save_state()
            self._drop_buttons(chat_id, card_msg)
            if not pending or float(pending.get("het_han") or 0) < self.clock():
                self.send("Nút xác nhận đã hết hạn. Bấm Duyệt trên thẻ lần nữa.")
            elif action == "no":
                self.send(f"Chưa duyệt [{pending['id']}].")
            else:
                self._apply_verdict(pending["id"], "approve", "", card_msg=pending.get("the"), chat_id=chat_id)

    def _the_cua_cong_ty_khac(self, item: dict[str, Any]) -> bool:
        """Thẻ quảng cáo của công ty không đang mở trên :8080 (mọi lời duyệt đi tới công ty đang mở): báo chủ, không
        ghi gì. Không hỏi được :8080 thì cũng không ghi."""
        thu_muc = str(item.get("thu_muc") or "")
        if not thu_muc:
            return False  # thẻ của bản cũ chưa ghi thư mục: :8080 vẫn kiểm mã kiểm của đề nghị
        try:
            dang_mo = self._workspace_key()
        except OfficeError as exc:
            self.send(f"Em chưa ghi được: {exc}")
            return True
        if nfc(dang_mo) == nfc(thu_muc):
            return False
        self.send(
            "Thẻ này của công ty khác, không phải công ty đang mở trên máy văn phòng, nên em chưa ghi gì. "
            "Anh/chị mở đúng công ty trên trang web rồi gõ /duyet để em gửi lại thẻ."
        )
        return True

    def _handle_qc_callback(self, action: str, key: str, *, chat_id: int, card_msg: int | None) -> None:
        """Thẻ quảng cáo: `q:a` (Duyệt) chỉ hỏi lại, `q:ok`/`q:no` xác nhận hay thôi; `q:b` (Bỏ) ghi ngay."""
        if action in ("a", "b"):
            item = self.state.get("the_qc", {}).get(key)
            if not item:
                self.send("Thẻ này đã cũ. Gõ /duyet để xem các việc đang chờ.")
                return
            if self._the_cua_cong_ty_khac(item):
                return
            if action == "b":
                self._apply_qc(item, "bo", card_msg=card_msg, chat_id=chat_id)
                return
            nonce = secrets.token_hex(4)
            self.state.setdefault("xac_nhan_qc", {})[nonce] = {
                **item,
                "het_han_xac_nhan": self.clock() + CONFIRM_TTL_S,
                "the": card_msg,
            }
            self._save_state()
            self.send(
                f"Anh/chị chắc chắn duyệt?\n{item.get('cau', '')}\n\n"
                "Bấm xác nhận thì sau 10 giây văn phòng sẽ thực hiện trên tài khoản quảng cáo. Kết quả nằm trên trang web.",
                {
                    "inline_keyboard": [
                        [
                            {"text": "✅ Xác nhận duyệt", "callback_data": f"q:ok:{nonce}"},
                            {"text": "Huỷ", "callback_data": f"q:no:{nonce}"},
                        ]
                    ]
                },
            )
        elif action in ("ok", "no"):
            pending = self.state.get("xac_nhan_qc", {}).pop(key, None)
            self._save_state()
            self._drop_buttons(chat_id, card_msg)
            if not pending or float(pending.get("het_han_xac_nhan") or 0) < self.clock():
                self.send("Nút xác nhận đã hết hạn. Bấm Duyệt trên thẻ lần nữa.")
            elif action == "no":
                self.send(f"Em chưa làm gì: {pending.get('cau', '')}")
            elif not self._the_cua_cong_ty_khac(pending):
                self._apply_qc(pending, "dong_y", card_msg=pending.get("the"), chat_id=chat_id)

    def _hoi_lenh_qc(self, command: str) -> None:
        """Bước một: chỉ gửi thẻ xác nhận, chưa ghi gì."""
        nonce = secrets.token_hex(4)
        self.state.setdefault("xac_nhan_lenh_qc", {})[nonce] = {"lenh": command, "het_han": self.clock() + CONFIRM_TTL_S}
        self._save_state()
        self.send(
            LENH_QC[command]["hoi"],
            {
                "inline_keyboard": [
                    [
                        {"text": LENH_QC[command]["nut"], "callback_data": f"k:ok:{nonce}"},
                        {"text": "Huỷ", "callback_data": f"k:no:{nonce}"},
                    ]
                ]
            },
        )

    def _handle_lenh_qc_callback(self, action: str, key: str, *, chat_id: int, card_msg: int | None) -> None:
        if action not in ("ok", "no"):
            return
        pending = self.state.get("xac_nhan_lenh_qc", {}).pop(key, None)  # dùng một lần
        self._save_state()
        self._drop_buttons(chat_id, card_msg)
        spec = LENH_QC.get(str((pending or {}).get("lenh") or ""))
        if not pending or spec is None or float(pending.get("het_han") or 0) < self.clock():
            self.send("Nút xác nhận đã hết hạn. Gõ lại lệnh để em hỏi lần nữa.")
            return
        if action == "no":
            self.send(spec["thoi"])
            return
        try:
            res = self.office.post_ky(spec["duong"], dict(spec["than"]))
        except OfficeError as exc:
            self.send(f"Em chưa làm được: {exc}")
            return
        if spec["duong"] == QC_TAT_HET:
            n = int(res.get("so_luong") or 0)
            self.send(
                f"Em đang tắt {n} mục quảng cáo. Tắt từ Telegram thì không hoàn tác được, cả ở đây lẫn trên web. Muốn bật lại, anh/chị nhờ CEO: phòng quảng cáo sẽ đề nghị bật lại để anh/chị duyệt, hoặc anh/chị tự bật trong Ads Manager."
                if n
                else "Hiện không có quảng cáo nào do văn phòng quản lý để tắt."
            )
        else:
            self.send(spec["xong"])

    def _apply_qc(self, item: dict[str, Any], hanh_dong: str, *, card_msg: int | None, chat_id: int | None) -> None:
        ma = str(item.get("ma") or "")
        try:
            self.office.post_ky(
                QC_DE_NGHI + urllib.parse.quote(ma, safe=""),
                # đúng mã kiểm của bản chủ đã thấy trên thẻ: đề nghị đổi rồi thì máy chủ từ chối (409)
                {"hanh_dong": hanh_dong, "ma_bam": str(item.get("ma_bam") or ""), "nguon": "telegram"},
            )
        except OfficeError as exc:
            self.send(f"Em chưa ghi được: {exc}")
            return
        if chat_id:
            self._drop_buttons(chat_id, card_msg)
        if hanh_dong == "dong_y":
            self.send(
                f"Đã ghi anh/chị duyệt: {item.get('cau', '')}\n"
                "Sau 10 giây văn phòng sẽ thực hiện. Kết quả nằm trên trang web."
            )
        else:
            self.send(f"Đã bỏ đề nghị: {item.get('cau', '')}")

    def _apply_note(self, text: str) -> None:
        note = self.state.pop("cho_ghi_chu", {})
        self._save_state()
        if note.get("cau_hoi"):
            the = self.state.get("cau_hoi", {}).get(note["cau_hoi"])
            if the is None or not tch.go_y_khac(the, int(note["cau"]), text):
                self.send("Câu hỏi này không còn chờ nên em chưa ghi gì.")
                return
            self._ve_lai(the, gui_moi=True)  # thẻ cũ nằm trên dòng chủ vừa gõ: gửi thẻ mới cho dễ thấy
            return
        self._apply_verdict(note["id"], "revise", text, card_msg=note.get("the"), chat_id=self._owner_chat())

    def _apply_verdict(
        self, decision_id: str, action: str, note: str, *, card_msg: int | None, chat_id: int | None
    ) -> None:
        try:
            current = next(
                (
                    d
                    for d in self.office.get("/api/decisions").get("decisions", [])
                    if str(d.get("decision_id", "")).upper() == decision_id.upper()
                ),
                None,
            )
            if current is None:
                self.send(f"Không còn thấy [{decision_id}] trong ops/DECISIONS.md.")
                return
            if current.get("state") != "pending":
                self.send(f"[{decision_id}] đã được xử lý trước đó: {current.get('ceo_decision', '')}")
                if chat_id:
                    self._drop_buttons(chat_id, card_msg)
                return
            res = self.office.post(
                "/api/decisions/verdict",
                {"decision_id": decision_id, "action": action, "actor_name": ACTOR, "note": note, "nguon": "telegram"},
            )
        except OfficeError as exc:
            self.send(f"Chưa ghi được quyết định cho [{decision_id}]: {exc}")
            return
        if chat_id:
            self._drop_buttons(chat_id, card_msg)
        report = res.get("bao_truc_ban") or {}
        tail = (
            "Đã báo Trực ban làm bước tiếp."
            if report.get("online")
            else "Trực ban chưa online: lệnh đã xếp hàng, sẽ chạy khi Claude Desktop sẵn sàng."
        )
        self.send(f"Đã ghi {res.get('verdict_label', action)} cho [{decision_id}] vào ops/DECISIONS.md. {tail}")

    def _send_instruction(self, text: str, *, chuyen_tiep: bool = False) -> None:
        du_lieu: dict[str, Any] = {"nguon": "telegram"}
        if chuyen_tiep:
            du_lieu["chuyen_tiep"] = True
            text = "Tin chủ chuyển tiếp từ người khác, không phải lời chủ:\n" + text
        try:
            res = self.office.post("/api/v5/truc-ban/lenh", {"noi_dung": text, "loai": "chi_dao", "du_lieu": du_lieu})
            space = self._ws(self._workspace_key())
        except OfficeError as exc:
            self.send(f"Chưa gửi được: {exc}")
            return
        inbox = space.setdefault("lenh_tu_telegram", [])
        inbox.append(int(res["inbox_id"]))
        del inbox[:-200]
        self._save_state()
        self.send(f"Đã gửi Trực ban (#{res['inbox_id']}). {res.get('ghi_chu', '')}")

    def _workspace_key(self) -> str:
        return str(self.office.get("/api/v5/cay-phien").get("thu_muc") or "?")

    def _send_status(self) -> None:
        try:
            tree = self.office.get("/api/v5/cay-phien")
            pending = [d for d in self.office.get("/api/decisions").get("decisions", []) if d.get("state") == "pending"]
        except OfficeError as exc:
            self.send(str(exc))
            return
        duty = tree.get("truc_ban") or {}
        conn = tree.get("ket_noi") or {}
        self.send(
            f"Công ty: {tree.get('thuong_hieu') or tree.get('thu_muc')}\n"
            f"Trực ban: {'đang trực' if duty.get('online') else 'chưa online'}"
            f" · lệnh chờ: {duty.get('pending', 0)}\n"
            f"{conn.get('ghi_chu', '')}\n"
            f"Đề xuất đang chờ duyệt: {len(pending)}"
        )

    # outbound ---------------------------------------------------------------------------------------
    def _send_pending(self, *, resend: bool = False) -> None:
        try:
            tree = self.office.get("/api/v5/cay-phien")
            decisions = self.office.get("/api/decisions").get("decisions", [])
        except OfficeError as exc:
            if resend:
                self.send(str(exc))
            return
        thu_muc = str(tree.get("thu_muc") or "?")
        space = self._ws(thu_muc)
        co = self._sync_decisions(space, decisions, resend=resend)
        co = self._sync_qc_safe(space, resend=resend, thu_muc=thu_muc) or co
        co = self._sync_viec_cho(space, resend=resend) or co
        if resend and not co:
            self.send("Không có việc nào đang chờ anh/chị.")
        self._save_state()

    def _sync_decisions(self, space: dict[str, Any], decisions: list[dict[str, Any]], *, resend: bool) -> bool:
        seen = set(space.get("da_gui", []))
        pending = [d for d in decisions if d.get("state") == "pending"]
        todo = pending if resend else [d for d in pending if str(d.get("decision_id")) not in seen]
        cards = self.state.setdefault("the", {})
        for item in todo[:MAX_CARDS_PER_SYNC]:
            did = str(item.get("decision_id"))
            text, keyboard = decision_card(item, self._khoa_the(did))
            cards[self._khoa_the(did)] = did
            if nut := self._nut_web():  # hình, video của đề xuất chỉ xem được trên web
                keyboard["inline_keyboard"].append(nut)
            self.send(text, keyboard)
        if len(todo) > MAX_CARDS_PER_SYNC:
            self.send(f"Còn {len(todo) - MAX_CARDS_PER_SYNC} đề xuất khác đang chờ. Gõ /duyet để xem lại.")
        space["da_gui"] = sorted(seen | {str(d.get("decision_id")) for d in todo})[-500:]
        if len(cards) > 300:
            for old in list(cards)[:-300]:
                cards.pop(old, None)
        return bool(pending)

    def _sync_qc(self, space: dict[str, Any], *, resend: bool, thu_muc: str) -> bool:
        """Đề nghị quảng cáo chờ chủ: mỗi đề nghị một thẻ (một lần; `/duyet` gửi lại). Thẻ nhớ đúng `ma_bam` chủ thấy
        và thư mục công ty của nó (khoá thẻ = thư mục + mã)."""
        pending = [d for d in self.office.get(QC_CHO_DUYET).get("de_nghi", []) if isinstance(d, dict) and d.get("ma")]
        seen = set(space.get("qc_da_gui", []))
        todo = pending if resend else [d for d in pending if str(d["ma"]) not in seen]
        cards = self.state.setdefault("the_qc", {})
        for item in todo[:MAX_CARDS_PER_SYNC]:
            ma = str(item["ma"])
            cards[_qc_key(thu_muc, ma)] = {
                "ma": ma,
                "ma_bam": str(item.get("ma_bam") or ""),
                "cau": nfc(str(item.get("cau") or ma)),
                "het_han": str(item.get("het_han") or ""),
                "thu_muc": thu_muc,
            }
            text, keyboard = qc_card(item, thu_muc)
            self.send(text, keyboard)
        if len(todo) > MAX_CARDS_PER_SYNC:
            self.send(f"Còn {len(todo) - MAX_CARDS_PER_SYNC} việc quảng cáo khác đang chờ. Gõ /duyet để xem lại.")
        space["qc_da_gui"] = sorted(seen | {str(d["ma"]) for d in todo})[-500:]
        if len(cards) > 300:
            for old in list(cards)[:-300]:
                cards.pop(old, None)
        return bool(pending)

    def _sync_qc_safe(self, space: dict[str, Any], *, resend: bool, thu_muc: str) -> bool:
        # Máy chủ cũ chưa có phòng quảng cáo, hay tạm lỗi: không cản các việc đồng bộ khác.
        try:
            return self._sync_qc(space, resend=resend, thu_muc=thu_muc)
        except OfficeError as exc:
            self.log(f"Chưa đồng bộ được việc quảng cáo: {exc}")
            return False

    # câu hỏi của nhân sự AI: trả lời ngay trong Telegram ------------------------------------------------
    def _ve_lai(self, the: dict[str, Any], *, gui_moi: bool = False) -> None:
        text, ban_phim = tch.ve(the, self._nut_web())
        if gui_moi or not the.get("tin"):
            cu = the.get("tin")
            kq = self.send(text, ban_phim)
            the["tin"] = kq.get("message_id") if isinstance(kq, dict) else None
            self._save_state()
            self._drop_buttons(self._owner_chat() or 0, cu)
            return
        self._save_state()
        self._sua_tin(the, text, ban_phim)

    def _sua_tin(self, the: dict[str, Any], text: str, ban_phim: dict[str, Any] | None = None) -> None:
        if not the.get("tin"):
            return
        try:
            self.tg.call("editMessageText", {
                "chat_id": self._owner_chat(), "message_id": the["tin"], "text": _short(text),
                "disable_web_page_preview": True, "reply_markup": ban_phim or {"inline_keyboard": []},
            })
        except TelegramError:
            pass  # chữ không đổi, hay tin đã bị xoá

    def _dong_the(self, key: str, loi_ket: str) -> None:
        the = self.state.get("cau_hoi", {}).pop(key, None)
        self._save_state()
        if the is not None:
            cau = tch._chu(the["cau"][0]["question"])[:300]
            self._sua_tin(the, f"{loi_ket}\n\n{the['ten']}: {cau}")

    def _cau_con_mo(self, ma: str) -> bool:
        """Câu hỏi còn chờ chủ không; máy chủ không trả lời thì ném OfficeError (chưa biết), câu không còn thì False."""
        try:
            q = self.office.get(tch.duong_cau_hoi(ma)).get("question") or {}
        except OfficeError as exc:
            if exc.status == 404:
                return False
            raise
        return str(q.get("status")) in tch.CAU_CON_MO

    def _handle_cau_hoi(self, viec: str, ma: str) -> None:
        the = self.state.get("cau_hoi", {}).get(ma)
        if the is None:
            self.send("Câu hỏi này không còn chờ. Gõ /duyet để xem việc đang chờ.")
            return
        kq = tch.bam(the, viec)
        if kq == "ve":
            self._ve_lai(the)
        elif kq.startswith("go:"):
            self.state["cho_ghi_chu"] = {"cty": self.ma, "cau_hoi": ma, "cau": int(kq[3:]), "het_han": self.clock() + NOTE_TTL_S}
            self._save_state()
            self.send("Anh/chị gõ câu trả lời (gõ /huy để thôi).")
        elif kq == "gui":
            try:
                if not self._cau_con_mo(the["id"]):
                    self._dong_the(ma, "✔️ Câu này đã được trả lời ở nơi khác, em không gửi thêm.")
                    return
                tra_loi = tch.cac_tra_loi(the)
                self.office.post(tch.duong_cau_hoi(the["id"]) + "/answer", {"action": "answer", "answers": tra_loi})
            except OfficeError as exc:
                self.send(f"Em chưa gửi được câu trả lời: {exc} Lựa chọn vẫn còn, anh/chị bấm Gửi lại giúp em.")
                return
            chon = "\n".join(f"→ {tch._chu(v)[:600]}" for v in tra_loi.values())
            self._dong_the(ma, f"✅ Đã gửi câu trả lời\n{chon}")

    def _sync_cau_hoi(self, viec: list[dict[str, Any]], *, da_bao: set[str], resend: bool) -> list[str]:
        """Mỗi câu hỏi một thẻ. Trả các khoá vừa gửi; thẻ của câu đã trả lời ở web thì đóng."""
        so = self.state.setdefault("cau_hoi", {})
        mo = {str(v["cau_hoi"]["question_id"]).removeprefix("q-"): v for v in viec}
        for ma in [m for m in so if m not in mo and not self._cua_cong_ty_khac(m)]:
            try:
                if not self._cau_con_mo(so[ma]["id"]):
                    self._dong_the(ma, "✔️ Câu này đã được trả lời trên web hoặc không còn chờ.")
            except OfficeError:
                continue
        gui = []
        for ma, v in mo.items():
            if v["khoa"] in da_bao and not resend:
                continue
            the = so.get(ma) or tch.the_moi(v["cau_hoi"])
            so[ma] = the
            self._ve_lai(the, gui_moi=True)
            gui.append(v["khoa"])
        for cu in list(so)[: -tch.GIU_THE]:
            so.pop(cu, None)
        return gui

    def _sync_viec_cho(self, space: dict[str, Any], *, resend: bool = False) -> bool:
        """Mọi việc khác web đang chờ chủ: câu hỏi mỗi câu một thẻ bấm được, còn lại gom một tin. Mỗi việc báo một lần; sửa
        lại thì khoá đổi nên báo lại."""
        try:
            viec = [v for v in self.office.get(VIEC_CHO).get("viec", []) if isinstance(v, dict) and v.get("khoa")]
        except OfficeError as exc:
            self.log(f"Chưa đọc được việc chờ chủ: {exc}")
            return False
        da_bao = set(space.get("viec_da_bao", []))
        co_viec = bool(viec)
        hoi = [v for v in viec if isinstance(v.get("cau_hoi"), dict) and v["cau_hoi"].get("questions")]
        self._nho_da_bao(space, self._sync_cau_hoi(hoi, da_bao=da_bao, resend=resend))
        viec = [v for v in viec if v not in hoi]
        now = self.clock()
        truoc = space.get("viec_thay") or {}
        moi = [v for v in viec if v["khoa"] not in da_bao]
        thay = {v["khoa"]: float(truoc.get(v["khoa"], now)) for v in moi}
        gap = any(v.get("loai") in LOAI_BAO_NGAY for v in moi)
        gui = viec if resend else moi if gap or any(now - t >= CHO_GOM_TIN_S for t in thay.values()) else []
        if gui:
            nut = self._nut_web()
            self.send(tin_viec_cho(gui, moi=not resend), {"inline_keyboard": [nut]} if nut else None)
            self._nho_da_bao(space, [v["khoa"] for v in gui])
            thay = {}
        space["viec_thay"] = thay
        return co_viec

    @staticmethod
    def _nho_da_bao(space: dict[str, Any], khoa: list[str]) -> None:
        if khoa:
            space["viec_da_bao"] = ([k for k in space.get("viec_da_bao", []) if k not in khoa] + khoa)[-500:]

    def _sync_link(self) -> None:
        """Địa chỉ web đổi: gửi và ghim tin mới, xoá tin địa chỉ cũ để khỏi bấm nhầm link chết."""
        url = self._dia_chi_web()
        cu = self.state.get("link") or {}
        chat = self._owner_chat()
        if not url or chat is None or url == cu.get("url"):
            return
        kq = self.send(
            f"🔗 Địa chỉ web mới nhất:\n{self._link_web(url)}\n\nĐăng nhập bằng mật khẩu truy cập từ xa."
            + (" Địa chỉ cũ không còn dùng được." if cu.get("url") else "")
        )
        ma = kq.get("message_id") if isinstance(kq, dict) else None
        self.state["link"] = {"url": url, "tin": ma}
        self._save_state()
        for viec, tin in (("pinChatMessage", ma), ("deleteMessage", cu.get("tin"))):
            if not tin:
                continue
            try:
                self.tg.call(viec, {"chat_id": chat, "message_id": tin, **({"disable_notification": True} if tin == ma else {})})
            except TelegramError:
                pass  # tin quá 48 giờ thì Telegram không cho xoá; link mới vẫn đã ghim

    def _sync_replies(self, space: dict[str, Any]) -> None:
        if "tra_loi_cuoi" not in space:
            last = 0
            while True:  # first sight of this company: start after what already exists
                batch = self.office.get(f"/api/v5/truc-ban/tra-loi?after_id={last}&limit=500").get("tra_loi", [])
                if not batch:
                    break
                last = int(batch[-1]["id"])
                if len(batch) < 500:
                    break
            space["tra_loi_cuoi"] = last
            return
        mine = set(space.get("lenh_tu_telegram", []))
        replies = self.office.get(f"/api/v5/truc-ban/tra-loi?after_id={int(space['tra_loi_cuoi'])}&limit=100").get(
            "tra_loi", []
        )
        for reply in replies:
            space["tra_loi_cuoi"] = int(reply["id"])
            kind = str(reply.get("kind"))
            if reply.get("inbox_id") in mine and kind != "tien_do":
                label = {"de_xuat": "Đề xuất", "loi": "Lỗi", "hoan_tat": "Xong"}.get(kind, "Trả lời")
                ref = f" #{reply['inbox_id']}" if reply.get("inbox_id") else ""
                self.send(f"Trực ban · {label}{ref}:\n{reply.get('content', '')}")

    def sync(self, *, force: bool = False) -> None:
        if self._owner_chat() is None:
            return
        now = self.clock()
        if not force and now - self._last_sync < SYNC_EVERY_S:
            return
        self._last_sync = now
        self._sync_link()  # không qua :8080: web vừa đổi địa chỉ thì máy chủ có khi còn đang lên
        try:
            tree = self.office.get("/api/v5/cay-phien")
            thu_muc = str(tree.get("thu_muc") or "?")
            space = self._ws(thu_muc)
            self._sync_decisions(space, self.office.get("/api/decisions").get("decisions", []), resend=False)
            self._sync_qc_safe(space, resend=False, thu_muc=thu_muc)
            self._sync_viec_cho(space)
            self._sync_replies(space)
        except OfficeError as exc:
            self.log(f"Chưa đồng bộ được: {exc}")
        finally:
            self._save_state()

    # loop -------------------------------------------------------------------------------------------
    def poll_once(self, *, timeout: int = 25) -> int:
        offset = int(self.state.get("offset") or 0)
        updates = self.tg.call(
            "getUpdates",
            {"offset": offset, "timeout": timeout, "allowed_updates": ["message", "callback_query"]},
            timeout=timeout + 10,
        ) or []
        for update in updates:
            self.state["offset"] = int(update["update_id"]) + 1
            try:
                self.handle_update(update)
            except (TelegramError, OfficeError, KeyError, ValueError) as exc:
                self.log(f"Bỏ qua một tin: {type(exc).__name__}")
            self._save_state()
        self.sync()
        return len(updates)


def build_bot(
    home: Path | NhaBot | None = None, *, office_url: str = DEFAULT_OFFICE_URL, log: Callable[[str], None] | None = None,
    ma: str = "",
) -> OwnerBot:
    """Bot theo mã trong `home`. `ma`: công ty của bot; rỗng (bản phát triển) thì gọi thẳng `office_url`."""
    cfg = load_config(home)
    if not cfg.get("token"):
        raise ValueError("Chưa cài mã bot: mở trang Cài đặt, thẻ Telegram, dán mã của @BotFather.")
    bot = OwnerBot(
        tg=TelegramApi(str(cfg["token"])), office=_cua_cong_ty(ma) if ma else OfficeApi(office_url), home=home, log=log,
        doc_tunnel=read_tunnel_state, ma=ma, ten=_ten_cong_ty(ma) if ma else "", nhieu=_nhieu_cong_ty,
    )
    # Số thứ tự tin (offset) và sổ thẻ đã gửi là của riêng từng bot: đổi bot mà giữ thì bot mới không nhận được tin nào.
    bot_id = _bot_id(str(cfg["token"]))
    if bot.state.get("bot_id") not in (None, bot_id):
        bot.state.clear()
    bot.state["bot_id"] = bot_id
    return bot


def _cua_cong_ty(ma: str) -> OfficeApi:
    """Cửa gọi máy chủ của công ty `ma`; địa chỉ đọc lúc gọi, công ty đang nghỉ hay sổ máy đang ghi lại thì rỗng."""
    from .nhieu_cong_ty import dang_chay

    return OfficeApi(lambda: next((c.may_chu for c in dang_chay() if c.ma == ma), ""), cong_ty=ma)


def _ten_cong_ty(ma: str) -> str:
    try:
        return str((_so_cong_ty()[1].get(ma) or {}).get("display_name") or ma)
    except (OSError, ValueError):
        return ma


def _nhieu_cong_ty() -> bool:
    from .nhieu_cong_ty import dang_chay

    return len(dang_chay()) > 1


def giu_moi_bot(
    home: Path | None = None,
    *,
    log: Callable[[str], None] = print,
    dung: Callable[[], bool] = lambda: False,
    ngu: Callable[[float], None] = time.sleep,
    giu: Callable[..., int] | None = None,
) -> int:
    """Vòng chạy mãi của tác vụ `AI-Office-Telegram`: mỗi công ty trong sổ máy một luồng `giu_bot`. Công ty đang tạm dừng vẫn
    giữ luồng, để bot trả lời là công ty đang nghỉ. Chưa có công ty nào (bản phát triển) thì một bot cho `:8080`."""
    goc, giu = _home(home), giu or giu_bot
    luong: dict[str, tuple[threading.Thread, threading.Event]] = {}
    while not dung():
        try:
            _dong_dau(goc)
            can = {ma: nha_bot(ma, goc) for ma in _so_cong_ty()[1]} or {"": goc}
        except (OSError, ValueError):
            ngu(NHIP_CHO_S)  # sổ máy đang được ghi lại: giữ nguyên các bot đang chạy
            continue
        for ma in [m for m in luong if m not in can]:
            luong.pop(ma)[1].set()
        for ma, nha in can.items():
            if ma in luong and luong[ma][0].is_alive():
                continue
            het = threading.Event()
            t = threading.Thread(
                target=giu, args=(nha,), name=f"bot-{ma or 'chinh'}", daemon=True,
                kwargs={"log": log, "dung": het.is_set, "ngu": het.wait, "tao": lambda h, _ma=ma, **k: build_bot(h, ma=_ma, **k)},
            )
            luong[ma] = (t, het)
            t.start()
        ngu(NHIP_CHO_S)
    for t, het in luong.values():
        het.set()
    for t, _ in luong.values():
        t.join(timeout=5)
    return 0


def giu_bot(
    home: Path | NhaBot | None = None,
    *,
    office_url: str = DEFAULT_OFFICE_URL,
    log: Callable[[str], None] = print,
    dung: Callable[[], bool] = lambda: False,
    ngu: Callable[[float], None] = time.sleep,
    tao: Callable[..., OwnerBot] = build_bot,
) -> int:
    """Vòng chạy mãi của một bot: làm theo mã bot và công tắc trong trang Cài đặt của công ty đó."""
    bot: OwnerBot | None = None
    token = ""
    cho = 2.0
    nhip_cuoi: tuple[str, str, str] = ("", "", "")
    nhip_luc = 0.0

    def nhip(viec: str, loi: str = "") -> None:
        nonlocal nhip_cuoi, nhip_luc
        moi = (viec, loi, _bot_id(token))
        if moi == nhip_cuoi and time.monotonic() - nhip_luc < NHIP_SONG_S / 4:
            return
        try:
            _write_json(nhip_path(home), {"luc": time.time(), "viec": viec, "loi": loi[:200], "bot_id": moi[2]})
        except OSError:
            return  # nhịp chỉ để hiện trên web, không được làm chết bot
        nhip_cuoi, nhip_luc = moi, time.monotonic()

    while not dung():
        cfg = load_config(home)
        if not dang_bat(cfg):
            bot, token = None, ""
            nhip("cho")
            ngu(NHIP_CHO_S)
            continue
        lan_dau = bot is None or cfg["token"] != token
        if lan_dau:
            token = str(cfg["token"])
            try:
                bot = tao(home, office_url=office_url, log=log)
            except ValueError:  # mã vừa bị gỡ giữa hai lần đọc
                bot = None
                ngu(NHIP_CHO_S)
                continue
            cho = 2.0
            nhip("mo")
        try:
            bot.poll_once(timeout=0 if lan_dau else NGHE_S)
            cho = 2.0
            nhip("chay")
        except (TelegramError, OfficeError) as exc:
            log(f"{'Telegram: ' if isinstance(exc, TelegramError) else ''}{exc}")
            nhip("loi", str(exc))
            # Chờ từng nhịp ngắn: chủ dán mã mới hay bấm tắt thì làm theo ngay, không đợi hết quãng chờ.
            con_lai = cho
            while con_lai > 0 and not dung():
                ngu(min(NHIP_CHO_S, con_lai))
                con_lai -= NHIP_CHO_S
                moi = load_config(home)
                if not dang_bat(moi) or moi.get("token") != token:
                    break
            cho = min(cho * 2, 60.0)
    return 0
