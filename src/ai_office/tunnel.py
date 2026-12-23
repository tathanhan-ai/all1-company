"""
Cloudflare Tunnel (`cloudflared`) Supervisor & CEO Link Notifier (`ai_office.tunnel`)
=====================================================================================
Supports both zero-inbound-port VPS access modes on top of `pixel-office` (`127.0.0.1:3100`):
1. **Quick Tunnel (`*.trycloudflare.com`)**: Zero domain/account setup; captures the dynamic
   HTTPS URL from `cloudflared` logs, persists runtime state (`0600`), and prints/pushes the
   ready-to-open `?token=<SERVER_TOKEN>` link.
2. **Named Tunnel (Custom Domain 24/7)**: Runs `cloudflared tunnel run` with `TUNNEL_TOKEN`
   passed via environment variable (never exposed in `ps aux` argv) or `--config <yml>`.
3. **CEO Instant Notification**: Automatically pushes the new HTTPS `?token=` link to
   Telegram (`disable_web_page_preview=True` so crawlers never prefetch the secret URL)
   and/or Lark Suite Custom Bot Webhook (with optional HMAC-SHA256 signature).
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any

from .text_vn import nfc
from .thay_tep import thay_tep
from .version import ENGINE_VERSION

PIXEL_AGENTS_DIR_NAME = ".pixel-agents"
STANDALONE_TOKEN_FILE = "standalone-token"
TUNNEL_STATE_FILE = "cloudflare-tunnel.json"
DEFAULT_TUNNEL_ENV_FILE = Path("/etc/ai-office/cloudflare-tunnel.env")
DEFAULT_OAUTH_ENV_FILE = Path("/etc/ai-office/claude-oauth.env")
DEFAULT_UPSTREAM_URL = "http://127.0.0.1:3100"

USABLE_TOKEN_RE = re.compile(r"^[A-Za-z0-9-]{16,128}$")
TRYCLOUDFLARE_URL_RE = re.compile(r"https://([a-z0-9-]+)\.trycloudflare\.com\b", re.IGNORECASE)
RESERVED_TRYCLOUDFLARE_SUBDOMAINS = frozenset({"api", "www", "update"})


def _vn_now_iso() -> str:
    tz = dt.timezone(dt.timedelta(hours=7))
    return dt.datetime.now(tz).isoformat(timespec="seconds")


def _vn_now_display() -> str:
    tz = dt.timezone(dt.timedelta(hours=7))
    return dt.datetime.now(tz).strftime("%H:%M:%S %d/%m/%Y (GMT+7)")


def load_env_file_map(env_file: Path | None) -> dict[str, str]:
    """Read simple `KEY=VALUE` entries if readable (gracefully returns `{}` on PermissionError)."""
    if env_file is None:
        return {}
    try:
        raw = env_file.read_text(encoding="utf-8")
    except OSError:
        return {}
    parsed: dict[str, str] = {}
    for raw_line in raw.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        if line.startswith("export "):
            line = line[len("export ") :].strip()
        key, val = line.split("=", 1)
        key = key.strip()
        val = val.strip()
        if len(val) >= 2 and ((val[0] == val[-1] == '"') or (val[0] == val[-1] == "'")):
            val = val[1:-1]
        if key:
            parsed[key] = val
    return parsed


def merged_tunnel_env(
    env: Mapping[str, str] | None = None,
    env_file: Path | None = DEFAULT_TUNNEL_ENV_FILE,
) -> dict[str, str]:
    """Merge `/etc/ai-office/*.env` defaults (when readable) underneath active environment vars."""
    merged: dict[str, str] = {}
    if env_file == DEFAULT_TUNNEL_ENV_FILE:
        merged.update(load_env_file_map(DEFAULT_OAUTH_ENV_FILE))
    merged.update(load_env_file_map(env_file))
    active = dict(env if env is not None else os.environ)
    for k, v in active.items():
        merged[k] = v
    return merged


def standalone_token_path(home_dir: Path | None = None) -> Path:
    """Where `ensure_standalone_token` keeps the owner's web token."""
    return (home_dir or Path.home()).expanduser() / PIXEL_AGENTS_DIR_NAME / STANDALONE_TOKEN_FILE


def read_standalone_token(home_dir: Path | None = None) -> str:
    """The owner's web token if the file holds a usable one, else "". Never creates the file."""
    try:
        existing = standalone_token_path(home_dir).read_text(encoding="utf-8").strip()
    except OSError:
        return ""
    return existing if USABLE_TOKEN_RE.match(existing) else ""


def ensure_standalone_token(home_dir: Path | None = None) -> str:
    """
    Read `~/.pixel-agents/standalone-token` or atomically mint a UUIDv4 (`0600`)
    identical in format to `pixel-office/server/src/serverToken.ts`.
    """
    base_home = (home_dir or Path.home()).expanduser()
    pa_dir = base_home / PIXEL_AGENTS_DIR_NAME
    token_file = pa_dir / STANDALONE_TOKEN_FILE
    try:
        existing = token_file.read_text(encoding="utf-8").strip()
        if USABLE_TOKEN_RE.match(existing):
            return existing
    except OSError:
        pass

    token = str(uuid.uuid4())
    if os.name == "nt":
        # Python >= 3.12.4 turns mode 0o700 into an owner-only ACL. Started "as administrator" the owner is the
        # Administrators group, so the same user's ordinary tasks (tunnel) lose the folder (máy khách 15/12/2026).
        # The profile's inherited ACL already keeps other users out.
        pa_dir.mkdir(parents=True, exist_ok=True)
    else:
        pa_dir.mkdir(parents=True, exist_ok=True, mode=0o700)
    tmp_file = pa_dir / f"{STANDALONE_TOKEN_FILE}.tmp.{os.getpid()}"
    fd = os.open(str(tmp_file), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(f"{token}\n")
        thay_tep(tmp_file, token_file)
    finally:
        if tmp_file.exists():
            tmp_file.unlink(missing_ok=True)
    return token


def normalize_public_hostname(raw: str) -> str:
    cleaned = raw.strip()
    cleaned = re.sub(r"^https?://", "", cleaned, flags=re.IGNORECASE)
    cleaned = cleaned.split("/", 1)[0].split("?", 1)[0].split("#", 1)[0].strip().lower()
    return cleaned.rstrip(".")


def extract_trycloudflare_url(text: str) -> str | None:
    """Extract generated `https://<words>.trycloudflare.com` URL while ignoring `api.trycloudflare.com`."""
    for match in TRYCLOUDFLARE_URL_RE.finditer(text):
        sub = match.group(1).lower()
        if sub in RESERVED_TRYCLOUDFLARE_SUBDOMAINS:
            continue
        return f"https://{sub}.trycloudflare.com"
    return None


def build_privileged_url(public_url: str, token: str) -> str:
    base = public_url.strip().rstrip("/")
    return f"{base}/?token={urllib.parse.quote(token.strip(), safe='')}"


def build_sepay_webhook_url(public_url: str, webhook_hostname: str = "") -> str:
    wh = normalize_public_hostname(webhook_hostname)
    if wh:
        return f"https://{wh}/api/v4/sepay/webhook"
    return f"{public_url.strip().rstrip('/')}/api/v4/sepay/webhook"


def resolve_tunnel_mode(mode_arg: str = "auto", env: Mapping[str, str] | None = None) -> str:
    if mode_arg in ("quick", "named"):
        return mode_arg
    e = env if env is not None else os.environ
    cfg_mode = e.get("CLOUDFLARE_TUNNEL_MODE", "").strip().lower()
    if cfg_mode in ("quick", "named"):
        return cfg_mode
    if (
        e.get("CLOUDFLARE_TUNNEL_TOKEN", "").strip()
        or e.get("TUNNEL_TOKEN", "").strip()
        or e.get("CLOUDFLARE_TUNNEL_CONFIG", "").strip()
    ):
        return "named"
    return "quick"


def build_cloudflared_command(
    *,
    mode: str,
    upstream_url: str = DEFAULT_UPSTREAM_URL,
    cloudflared_bin: str = "cloudflared",
    env: Mapping[str, str] | None = None,
) -> tuple[list[str], dict[str, str]]:
    """
    Build `cloudflared` argv and child environment.
    In `named` token mode, injects `TUNNEL_TOKEN` via environment rather than CLI argv
    so `ps aux` never leaks the Cloudflare connector token on multi-process hosts.
    """
    child_env = dict(env if env is not None else os.environ)
    protocol = child_env.get("CLOUDFLARE_TUNNEL_PROTOCOL", "http2").strip() or "http2"
    base_cmd = [cloudflared_bin, "tunnel", "--no-autoupdate", "--protocol", protocol]

    if mode == "quick":
        return ([*base_cmd, "--url", upstream_url], child_env)

    if mode == "named":
        token = (
            child_env.get("CLOUDFLARE_TUNNEL_TOKEN", "").strip()
            or child_env.get("TUNNEL_TOKEN", "").strip()
        )
        config_path = child_env.get("CLOUDFLARE_TUNNEL_CONFIG", "").strip()
        tunnel_name = child_env.get("CLOUDFLARE_TUNNEL_NAME", "").strip()
        if token:
            child_env["TUNNEL_TOKEN"] = token
            return ([*base_cmd, "run"], child_env)
        if config_path:
            cmd = [*base_cmd, "--config", config_path, "run"]
            if tunnel_name:
                cmd.append(tunnel_name)
            return (cmd, child_env)
        raise ValueError(
            "Chế độ Named Tunnel yêu cầu biến CLOUDFLARE_TUNNEL_TOKEN hoặc CLOUDFLARE_TUNNEL_CONFIG."
        )

    raise ValueError(f"Unsupported tunnel mode: {mode}")


def is_pid_alive(pid: int | None) -> bool:
    if not pid or pid <= 0:
        return False
    if os.name == "nt":
        import ctypes

        process_query_limited_information = 0x1000
        still_active = 259
        kernel32 = ctypes.windll.kernel32  # type: ignore[attr-defined]
        handle = kernel32.OpenProcess(process_query_limited_information, False, int(pid))
        if not handle:
            return False
        try:
            exit_code = ctypes.c_ulong(0)
            if not kernel32.GetExitCodeProcess(handle, ctypes.byref(exit_code)):
                return False
            return int(exit_code.value) == still_active
        finally:
            kernel32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except ProcessLookupError:
        return False
    except PermissionError:
        return True
    except OSError:
        return False


def _tunnel_state_path(home_dir: Path | None = None) -> Path:
    base_home = (home_dir or Path.home()).expanduser()
    return base_home / PIXEL_AGENTS_DIR_NAME / TUNNEL_STATE_FILE


def write_tunnel_state(state: dict[str, Any], home_dir: Path | None = None) -> Path:
    path = _tunnel_state_path(home_dir)
    path.parent.mkdir(parents=True, exist_ok=True, **({} if os.name == "nt" else {"mode": 0o700}))  # xem ensure_standalone_token
    tmp_path = path.parent / f"{TUNNEL_STATE_FILE}.tmp.{os.getpid()}"
    payload = json.dumps(state, ensure_ascii=False, indent=2) + "\n"
    fd = os.open(str(tmp_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(payload)
        thay_tep(tmp_path, path)
    finally:
        if tmp_path.exists():
            tmp_path.unlink(missing_ok=True)
    return path


def read_tunnel_state(home_dir: Path | None = None) -> dict[str, Any] | None:
    path = _tunnel_state_path(home_dir)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def resolve_telegram_targets(env: Mapping[str, str]) -> tuple[str, list[str]]:
    bot_token = env.get("TELEGRAM_BOT_TOKEN", "").strip()
    raw_ids = env.get("TELEGRAM_CEO_CHAT_ID", "").strip()
    if not raw_ids:
        raw_ids = env.get("TELEGRAM_ALLOWED_USER_IDS", "").strip()
    chat_ids: list[str] = []
    for item in re.split(r"[,;\s]+", raw_ids):
        cleaned = item.strip()
        if cleaned and cleaned not in chat_ids:
            chat_ids.append(cleaned)
    return bot_token, chat_ids


def build_lark_webhook_sign(timestamp: str, secret: str) -> str:
    string_to_sign = f"{timestamp}\n{secret}".encode("utf-8")
    digest = hmac.new(string_to_sign, b"", digestmod=hashlib.sha256).digest()
    return base64.b64encode(digest).decode("utf-8")


def _default_json_post(url: str, payload: dict[str, Any]) -> dict[str, Any]:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        headers={"Content-Type": "application/json; charset=utf-8"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=12) as resp:
        raw = resp.read().decode("utf-8", errors="replace")
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"ok": resp.status < 400, "raw": raw}


def notify_ceo_tunnel_url(
    *,
    privileged_url: str,
    public_url: str,
    mode: str,
    hostname: str,
    sepay_webhook_url: str = "",
    env: Mapping[str, str] | None = None,
    http_post: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    owner_fallback: bool | None = None,
) -> dict[str, Any]:
    """
    Push the active Cloudflare Tunnel address to CEO's Telegram & Lark.

    Từ 11/12/2026 chỉ gửi địa chỉ, không kèm `?token=`: đi qua tunnel thì cổng 3100 đòi đăng nhập bằng mật khẩu và từ
    chối mọi link có mã (`dangNhapTuXa.ts`). `privileged_url` giữ trong chữ ký cho bên gọi cũ, không còn đưa vào tin.
    """
    del privileged_url  # không bao giờ gửi mã máy chủ ra ngoài
    e = env if env is not None else os.environ
    poster = http_post or _default_json_post
    mode_label = (
        "Quick Tunnel (*.trycloudflare.com)"
        if mode == "quick"
        else f"Named Tunnel ({hostname})"
    )
    now_str = _vn_now_display()
    webhook_url = sepay_webhook_url or build_sepay_webhook_url(
        public_url, e.get("CLOUDFLARE_WEBHOOK_HOSTNAME", "")
    )

    msg_text = nfc(
        f"🌐 VN AI OFFICE v{ENGINE_VERSION} — CỔNG CLOUDFLARE TUNNEL ĐÃ SẴN SÀNG\n"
        f"• Chế độ: {mode_label}\n"
        f"• Thời điểm: {now_str}\n\n"
        "👉 Địa chỉ vào Văn Phòng AI (đăng nhập bằng mật khẩu truy cập từ xa):\n"
        f"{public_url}\n\n"
        f"💳 Endpoint SePay Webhook:\n{webhook_url}"
    )

    sent_telegram = 0
    sent_lark = False
    errors: list[str] = []

    bot_token, chat_ids = resolve_telegram_targets(e)
    use_owner_bot = (env is None) if owner_fallback is None else bool(owner_fallback)
    if use_owner_bot and not (bot_token and chat_ids):
        # Giai đoạn 5: the owner's paired bot (`ai-office telegram`) when no TELEGRAM_* variables are set.
        try:
            from .owner_telegram import telegram_targets

            bot_token, chat_ids = telegram_targets()
        except Exception:  # noqa: BLE001 - the link must still print without Telegram
            bot_token, chat_ids = "", []
    if bot_token and chat_ids:
        tg_url = f"https://api.telegram.org/bot{bot_token}/sendMessage"
        for chat_id in chat_ids:
            try:
                poster(
                    tg_url,
                    {
                        "chat_id": chat_id,
                        "text": msg_text,
                        "disable_web_page_preview": True,
                    },
                )
                sent_telegram += 1
            except Exception as exc:  # noqa: BLE001
                errors.append(f"telegram({chat_id}): {exc}")

    lark_webhook = e.get("LARK_WEBHOOK_URL", "").strip()
    lark_secret = e.get("LARK_WEBHOOK_SECRET", "").strip()
    if lark_webhook:
        card_payload: dict[str, Any] = {
            "msg_type": "interactive",
            "card": {
                "schema": "2.0",
                "header": {
                    "title": {
                        "tag": "plain_text",
                        "content": nfc("🌐 VN AI Office — Link Cloudflare Tunnel Trên VPS"),
                    },
                    "template": "blue",
                },
                "body": {
                    "elements": [
                        {
                            "tag": "markdown",
                            "content": nfc(
                                f"**Chế độ:** `{mode_label}`\n"
                                f"**Hostname:** `{hostname}`\n"
                                f"**Thời điểm:** {now_str}\n"
                                f"**SePay Webhook:** `{webhook_url}`\n"
                                "*Vào bằng mật khẩu truy cập từ xa.*"
                            ),
                        },
                        {
                            "tag": "button",
                            "text": {"tag": "plain_text", "content": nfc("🚀 Mở Văn Phòng AI 2D/3D")},
                            "type": "primary",
                            "url": public_url,
                        },
                    ]
                },
            },
        }
        if lark_secret:
            ts = str(int(time.time()))
            card_payload["timestamp"] = ts
            card_payload["sign"] = build_lark_webhook_sign(ts, lark_secret)
        try:
            poster(lark_webhook, card_payload)
            sent_lark = True
        except Exception as exc:  # noqa: BLE001
            errors.append(f"lark: {exc}")

    return {
        "ok": len(errors) == 0,
        "sent_telegram": sent_telegram,
        "sent_lark": sent_lark,
        "errors": errors,
    }


def get_tunnel_status(
    *,
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    env_file: Path | None = DEFAULT_TUNNEL_ENV_FILE,
    cloudflared_bin: str = "cloudflared",
) -> dict[str, Any]:
    e = merged_tunnel_env(env, env_file)
    token = ensure_standalone_token(home_dir)
    state = read_tunnel_state(home_dir)
    cf_path = shutil.which(cloudflared_bin)
    configured_mode = resolve_tunnel_mode("auto", e)
    configured_host = normalize_public_hostname(e.get("CLOUDFLARE_TUNNEL_HOSTNAME", ""))
    webhook_host = normalize_public_hostname(e.get("CLOUDFLARE_WEBHOOK_HOSTNAME", ""))
    bot_token, tg_chats = resolve_telegram_targets(e)
    lark_configured = bool(e.get("LARK_WEBHOOK_URL", "").strip())

    running = False
    active_mode = configured_mode
    public_url: str | None = None
    hostname: str | None = None
    stale_last_url: str | None = None

    if state:
        sup_alive = is_pid_alive(state.get("pid"))
        cf_alive = is_pid_alive(state.get("cloudflared_pid"))
        state_marked_stopped = bool(state.get("stopped"))
        running = (sup_alive or cf_alive) and not state_marked_stopped
        if running and state.get("public_url"):
            public_url = str(state["public_url"]).rstrip("/")
            hostname = normalize_public_hostname(str(state.get("hostname") or public_url))
            active_mode = str(state.get("mode") or configured_mode)
        elif state.get("public_url"):
            stale_last_url = str(state["public_url"]).rstrip("/")

    if not public_url and configured_host:
        hostname = configured_host
        public_url = f"https://{configured_host}"
        active_mode = "named"

    privileged_url = build_privileged_url(public_url, token) if public_url else None
    sepay_webhook_url = (
        build_sepay_webhook_url(public_url, webhook_host) if public_url else None
    )

    return {
        "ok": bool(privileged_url and (running or active_mode == "named")),
        "running": running,
        "mode": active_mode,
        "cloudflared_installed": cf_path is not None,
        "cloudflared_bin": cf_path,
        "hostname": hostname,
        "public_url": public_url,
        "privileged_url": privileged_url,
        "sepay_webhook_url": sepay_webhook_url,
        "stale_last_url": stale_last_url,
        "upstream_url": e.get("CLOUDFLARE_TUNNEL_UPSTREAM", DEFAULT_UPSTREAM_URL),
        "telegram_configured": bool(bot_token and tg_chats),
        "lark_configured": lark_configured,
        "state_file": str(_tunnel_state_path(home_dir)),
        "updated_at": state.get("updated_at") if state else None,
    }


def run_tunnel_supervisor(
    *,
    mode_arg: str = "auto",
    upstream_url: str | None = None,
    cloudflared_bin: str = "cloudflared",
    home_dir: Path | None = None,
    env: Mapping[str, str] | None = None,
    env_file: Path | None = DEFAULT_TUNNEL_ENV_FILE,
    notify: bool = True,
    http_post: Callable[[str, dict[str, Any]], dict[str, Any]] | None = None,
    print_token_url: bool | None = None,
) -> int:
    """
    Launch and supervise `cloudflared`, persist `~/.pixel-agents/cloudflare-tunnel.json`,
    and notify Telegram/Lark once the tunnel edge connection is registered.
    """
    e = merged_tunnel_env(env, env_file)
    mode = resolve_tunnel_mode(mode_arg, e)
    target_upstream = (
        upstream_url
        or e.get("CLOUDFLARE_TUNNEL_UPSTREAM", "").strip()
        or DEFAULT_UPSTREAM_URL
    )
    webhook_host = e.get("CLOUDFLARE_WEBHOOK_HOSTNAME", "").strip()
    notify_enabled = notify and e.get("CLOUDFLARE_NOTIFY_ON_START", "1").strip() != "0"
    show_secret_in_stdout = (
        sys.stdout.isatty() if print_token_url is None else bool(print_token_url)
    )

    resolved_bin = shutil.which(cloudflared_bin) or (
        cloudflared_bin if Path(cloudflared_bin).exists() else None
    )
    if not resolved_bin:
        sys.stderr.write(
            "[AI Office Tunnel] Chưa tìm thấy binary `cloudflared`. "
            "Hãy chạy `bash deploy/vps/install-vps.sh` hoặc `sudo bash deploy/vps/zero-trust/setup-cloudflare-tunnel.sh`.\n"
        )
        return 127

    token = ensure_standalone_token(home_dir)
    try:
        cmd, child_env = build_cloudflared_command(
            mode=mode,
            upstream_url=target_upstream,
            cloudflared_bin=resolved_bin,
            env=e,
        )
    except ValueError as err:
        sys.stderr.write(f"[AI Office Tunnel] Lỗi cấu hình: {err}\n")
        return 2

    proc = subprocess.Popen(
        cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
        bufsize=1,
        env=child_env,
        creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
    )

    state_lock = threading.Lock()
    fallback_timer: threading.Timer | None = None
    discovered_url: str | None = None
    discovered_host: str | None = None
    connector_registered = False
    notified_urls: set[str] = set()
    stopping = False

    if mode == "named":
        cfg_host = normalize_public_hostname(e.get("CLOUDFLARE_TUNNEL_HOSTNAME", ""))
        if cfg_host:
            discovered_host = cfg_host
            discovered_url = f"https://{cfg_host}"
            write_tunnel_state(
                {
                    "mode": "named",
                    "hostname": discovered_host,
                    "public_url": discovered_url,
                    "sepay_webhook_url": build_sepay_webhook_url(discovered_url, webhook_host),
                    "upstream_url": target_upstream,
                    "pid": os.getpid(),
                    "cloudflared_pid": proc.pid,
                    "connector_registered": False,
                    "stopped": False,
                    "updated_at": _vn_now_iso(),
                },
                home_dir=home_dir,
            )

    def _emit_ready_banner_and_notify() -> None:
        with state_lock:
            if stopping or not discovered_url or not discovered_host:
                return
            url_now = discovered_url
            host_now = discovered_host
            reg_now = connector_registered
            cur_tok = ensure_standalone_token(home_dir)
            priv_url = build_privileged_url(url_now, cur_tok)
            wh_url = build_sepay_webhook_url(url_now, webhook_host)
            write_tunnel_state(
                {
                    "mode": mode,
                    "hostname": host_now,
                    "public_url": url_now,
                    "sepay_webhook_url": wh_url,
                    "upstream_url": target_upstream,
                    "pid": os.getpid(),
                    "cloudflared_pid": proc.pid,
                    "connector_registered": reg_now,
                    "stopped": False,
                    "updated_at": _vn_now_iso(),
                },
                home_dir=home_dir,
            )
            if url_now in notified_urls:
                return
            notified_urls.add(url_now)

        if show_secret_in_stdout:
            sys.stdout.write(
                f"\n[AI Office Tunnel] Link mở Văn Phòng 2D/3D ({mode}):\n"
                f"  {priv_url}\n"
                f"  SePay Webhook: {wh_url}\n\n"
            )
        else:
            sys.stdout.write(
                f"[AI Office Tunnel] Ready at {url_now} (mode={mode}). "
                "Run `make tunnel-url` or `./bin/ai-office tunnel-url` to print tokenized URL.\n"
            )
        sys.stdout.flush()

        if notify_enabled:
            notify_res = notify_ceo_tunnel_url(
                privileged_url=priv_url,
                public_url=url_now,
                mode=mode,
                hostname=host_now,
                sepay_webhook_url=wh_url,
                env=e,
                http_post=http_post,
                owner_fallback=False,  # bot đã ghép tự gửi địa chỉ mới (`owner_telegram._sync_link`), gửi ở đây là hai tin
            )
            if notify_res["errors"]:
                sys.stderr.write(
                    f"[AI Office Tunnel] Cảnh báo gửi thông báo Telegram/Lark: {notify_res['errors']}\n"
                )
                sys.stderr.flush()

    def _schedule_fallback_ready() -> None:
        nonlocal fallback_timer
        if fallback_timer is not None:
            fallback_timer.cancel()
        fallback_timer = threading.Timer(4.0, _emit_ready_banner_and_notify)
        fallback_timer.daemon = True
        fallback_timer.start()

    def _handle_stop(signum: int, _frame: Any) -> None:
        nonlocal stopping
        stopping = True
        if fallback_timer is not None:
            fallback_timer.cancel()
        if proc.poll() is None:
            proc.terminate()
        sys.stderr.write(f"[AI Office Tunnel] Received signal {signum}, shutting down cloudflared...\n")
        sys.stderr.flush()

    prev_sigint = signal.signal(signal.SIGINT, _handle_stop)
    prev_sigterm = signal.signal(signal.SIGTERM, _handle_stop)

    try:
        if mode == "named" and discovered_url:
            _schedule_fallback_ready()

        assert proc.stdout is not None
        for line in proc.stdout:
            sys.stderr.write(line)
            sys.stderr.flush()

            if mode == "quick":
                maybe_url = extract_trycloudflare_url(line)
                if maybe_url and maybe_url != discovered_url:
                    with state_lock:
                        discovered_url = maybe_url
                        discovered_host = normalize_public_hostname(maybe_url)
                        write_tunnel_state(
                            {
                                "mode": "quick",
                                "hostname": discovered_host,
                                "public_url": discovered_url,
                                "sepay_webhook_url": build_sepay_webhook_url(discovered_url, webhook_host),
                                "upstream_url": target_upstream,
                                "pid": os.getpid(),
                                "cloudflared_pid": proc.pid,
                                "connector_registered": connector_registered,
                                "stopped": False,
                                "updated_at": _vn_now_iso(),
                            },
                            home_dir=home_dir,
                        )
                    if connector_registered:
                        _emit_ready_banner_and_notify()
                    else:
                        _schedule_fallback_ready()

            if (
                "Registered tunnel connection" in line
                or "registered connIndex=" in line
                or "Updated to new configuration" in line
            ):
                with state_lock:
                    connector_registered = True
                if discovered_url:
                    _emit_ready_banner_and_notify()

        if fallback_timer is not None:
            fallback_timer.cancel()

        if discovered_url and discovered_url not in notified_urls and not stopping:
            _emit_ready_banner_and_notify()

        rc = proc.wait()
    finally:
        if fallback_timer is not None:
            fallback_timer.cancel()
        signal.signal(signal.SIGINT, prev_sigint)
        signal.signal(signal.SIGTERM, prev_sigterm)
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=5)
            except subprocess.TimeoutExpired:
                proc.kill()
        if discovered_url:
            write_tunnel_state(
                {
                    "mode": mode,
                    "hostname": discovered_host,
                    "public_url": discovered_url,
                    "sepay_webhook_url": build_sepay_webhook_url(discovered_url, webhook_host),
                    "upstream_url": target_upstream,
                    "pid": os.getpid(),
                    "cloudflared_pid": proc.pid,
                    "connector_registered": connector_registered,
                    "stopped": True,
                    "updated_at": _vn_now_iso(),
                },
                home_dir=home_dir,
            )

    return 0 if stopping else rc
