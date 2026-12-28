r"""Watchdog that brings the Trực ban back after Claude Desktop or the machine restarts (docs/21, giai đoạn 4).

Runs every 2 minutes in the owner's Windows session (task `AI-Office-Desktop`, see `register-tasks.ps1`):

* Trực ban online → nothing to do.
* Claude Desktop not running → open the Trực ban chat's link. That starts the app and makes it start the chat's
  process; the `SessionStart` hook (`truc_ban_hook.handle_session_start`) then puts it straight back to waiting.
* Desktop running but the Trực ban silent → open the link again (after a short detour to the new-chat screen, since
  re-opening the chat already on screen does not start its process). At most `MAX_TRIES` times, `COOLDOWN_S` apart;
  after that the web asks the owner to open the chat.

Each round also keeps the office web up (`gac_web`): `:8080` and `:3100` silent on two checks in a row → the
`AI-Office-Startup` task is started again (never `start-office.ps1` directly), with a growing gap between restarts and
one Telegram note to the installer.

Tested on Claude Desktop (2026-12-05): a chat whose process was ended comes back when its `claude://…/epitaxy/<local>`
link is opened, and a `SessionStart` hook with `asyncRewake` wakes it without anyone typing.

`plan_action` is pure: the web server uses it too, to tell the owner what is happening and what (if anything) to do.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import sqlite3
import sys
import time
import urllib.parse
from pathlib import Path
from typing import Any, Callable

from ai_office.desktop_bridge import (
    TRUC_BAN_ROLE,
    bridge_status,
    parse_session_register,
    read_truc_ban_state,
    touch_heartbeat,
)

from .thay_tep import thay_tep

WATCHDOG_ROLE = "watchdog"
WATCHDOG_SESSION_ID = "watchdog"
WATCH_STATE_REL = Path(".claude") / "state" / "watchdog.json"
COOLDOWN_S = 300
MAX_TRIES = 3
THU_LAI_S = 1800  # hết ba lần thì vẫn thử lại mỗi 30 phút: app từ chối vì máy cạn RAM, lát sau có chỗ (23/12/2026)
DETOUR_WAIT_S = 3.0
SESSION_LINK_PREFIX = "claude://claude.ai/epitaxy/"

# What the watchdog (or the owner) should do next. Labels are shown on the web as they are.
ACTIONS: dict[str, str] = {
    "on": "Trực ban đang trực.",
    "can_dang_nhap": (
        "Máy chủ chưa có ai đăng nhập Windows nên Claude Desktop không chạy được. Đăng nhập Remote Desktop một lần "
        "(hoặc bật tự đăng nhập bằng tu-dang-nhap.ps1)."
    ),
    "chua_nhan_ca": "Chưa có đoạn chat nào nhận ca Trực ban: mở đoạn chat CEO trên Claude Desktop và gõ /truc-ban.",
    "mo_desktop": "Claude Desktop chưa chạy: đang mở lại và gọi Trực ban vào ca.",
    "goi_lai": "Trực ban mất tín hiệu: đang mở lại đoạn chat CEO để nó vào ca.",
    "dang_cho": "Đã gọi Trực ban vào ca, đang chờ tín hiệu.",
    "can_chu": (
        "Đã thử gọi Trực ban vào ca mà chưa được: mở Claude Desktop, vào đoạn chat CEO và gõ /truc-ban."
    ),
}


def session_link(local_id: str) -> str:
    return SESSION_LINK_PREFIX + urllib.parse.quote(local_id, safe="_-")


def new_chat_link(workspace: Path, prompt: str | None = None) -> str:
    params = {"folder": str(workspace)}
    if prompt:
        params["q"] = prompt
    return "claude://code/new?" + urllib.parse.urlencode(params, quote_via=urllib.parse.quote)


# --- machine ---------------------------------------------------------------------


def machine_status() -> dict[str, Any]:
    """Whether someone is signed in to Windows (Explorer runs) and Claude Desktop is running. None = unknown."""
    if sys.platform != "win32":
        return {"gui": None, "desktop_chay": None}
    try:
        from ai_office.hooks.proc_watch import _process_table

        table = _process_table()
    except Exception:  # noqa: BLE001 - unknown, never fatal
        return {"gui": None, "desktop_chay": None}
    if not table:
        return {"gui": None, "desktop_chay": None}
    names = {pid: name.lower() for pid, (_, name) in table.items()}
    gui = "explorer.exe" in names.values()
    # The app's main process: a Claude.exe whose parent is not another Claude.exe (renderers, chat processes are).
    desktop = any(
        names[pid] == "claude.exe" and names.get(parent) != "claude.exe" for pid, (parent, _) in table.items()
    )
    return {"gui": gui, "desktop_chay": desktop}


# --- state -------------------------------------------------------------------------


def _read_watch_state(root: Path) -> dict[str, Any]:
    try:
        data = json.loads((Path(root) / WATCH_STATE_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _write_watch_state(root: Path, state: dict[str, Any]) -> None:
    path = Path(root) / WATCH_STATE_REL
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    thay_tep(tmp, path)


def _desktop_session_dirs() -> list[Path]:
    """Folders where Claude Desktop keeps one `local_….json` per Code chat (app data, read only)."""
    bases: list[Path] = []
    for env in ("LOCALAPPDATA",):
        if os.environ.get(env):
            bases.append(Path(os.environ[env]) / "Claude-Data")
    bases.append(Path.home() / "AppData" / "Local" / "Claude-Data")
    found: list[Path] = []
    for base in dict.fromkeys(bases):
        if base.is_dir():
            found.extend(p for p in base.glob("*/claude-code-sessions") if p.is_dir())
    return found


def desktop_local_id_for(cli_session_id: str, dirs: list[Path] | None = None) -> str | None:
    """`local_…` id of the Desktop chat running Claude Code session `cli_session_id` (not archived), if any.

    Fallback for a Trực ban that took duty before writing its row in the session register. Reads the app's own
    per-chat metadata (`cliSessionId`), which is not a documented interface: any surprise returns None.
    """
    if not cli_session_id:
        return None
    dau_hieu = cli_session_id.encode("utf-8")
    for folder in dirs if dirs is not None else _desktop_session_dirs():
        for path in folder.glob("*/*/local_*.json"):
            try:
                raw = path.read_bytes()
                if dau_hieu not in raw:  # each file is about 1 MB: parse only the one that names this session
                    continue
                data = json.loads(raw.decode("utf-8"))
            except (OSError, ValueError):
                continue
            if (
                isinstance(data, dict)
                and data.get("cliSessionId") == cli_session_id
                and not data.get("isArchived")
                and str(data.get("sessionId") or path.stem).startswith("local_")
            ):
                return str(data.get("sessionId") or path.stem)
    return None


def duty_local_id(root: Path, *, desktop_dirs: list[Path] | None = None) -> str | None:
    """`local_…` address of the Trực ban chat: session register first, then Claude Desktop's chat index."""
    duty_sid = str(read_truc_ban_state(root).get("session_id") or "")
    rows = parse_session_register(root)["rows"]
    for row in rows:
        if duty_sid and row.get("ma_phien") == duty_sid and row.get("local_id"):
            return str(row["local_id"])
    from_app = desktop_local_id_for(duty_sid, desktop_dirs)
    if from_app:
        return from_app
    for row in rows:
        if row.get("vai") == TRUC_BAN_ROLE and row.get("local_id", "").startswith("local_"):
            return str(row["local_id"])
    return None


# --- decision (pure) ---------------------------------------------------------------


def plan_action(
    *,
    machine: dict[str, Any],
    online: bool,
    duty: dict[str, Any],
    local_id: str | None,
    watch: dict[str, Any],
    now: float,
) -> dict[str, Any]:
    """Next step for the watchdog / the web: {"viec", "ghi_chu", "link"?}."""

    def out(viec: str, link: str | None = None) -> dict[str, Any]:
        result: dict[str, Any] = {"viec": viec, "ghi_chu": ACTIONS[viec]}
        if link:
            result["link"] = link
        return result

    if online:
        return out("on")
    if machine.get("gui") is False:
        return out("can_dang_nhap")
    if not duty.get("session_id") or duty.get("paused"):
        return out("chua_nhan_ca")
    link = session_link(local_id) if local_id else None
    if not link:
        return out("can_chu")
    tries = int(watch.get("tries") or 0)
    last = float(watch.get("last_try") or 0.0)
    if tries >= MAX_TRIES and now - last < THU_LAI_S:
        return out("can_chu", link)
    if last and now - last < COOLDOWN_S:
        return out("dang_cho", link)
    if machine.get("desktop_chay") is False:
        return out("mo_desktop", link)
    return out("goi_lai", link)


def current_plan(conn: sqlite3.Connection, root: Path, *, now: float | None = None) -> dict[str, Any]:
    """The plan for the web (no action taken)."""
    machine = machine_status()
    plan = plan_action(
        machine=machine,
        online=bool(bridge_status(conn)["online"]),
        duty=read_truc_ban_state(root),
        local_id=duty_local_id(root),
        watch=_read_watch_state(root),
        now=time.time() if now is None else now,
    )
    # Owner's own way in when nothing automatic applies: a new chat in the company folder, /truc-ban typed in.
    return {
        **plan,
        "mo_doan_chat_moi": new_chat_link(Path(root), "/truc-ban"),
        "may": machine,
        "watchdog": _watchdog_beat(conn),
    }


def _watchdog_beat(conn: sqlite3.Connection) -> dict[str, Any] | None:
    try:
        row = conn.execute(
            "SELECT state, detail, last_seen FROM desktop_heartbeat WHERE session_id = ?", (WATCHDOG_SESSION_ID,)
        ).fetchone()
    except sqlite3.Error:
        return None
    if not row:
        return None
    return {"viec": str(row[0]), "ghi_chu": str(row[1]), "lan_cuoi": str(row[2])}


# --- one watchdog round ---------------------------------------------------------------


def _open_link(url: str) -> None:
    if sys.platform == "win32":
        # Claude Desktop keeps the working directory it was started from: started from this task's folder it held
        # `.ai-office` open for days and the uninstaller could not move it (all1, 15/12/2026).
        os.startfile(url, cwd=str(Path.home()))  # type: ignore[attr-defined]  # noqa: S606 - claude:// links only
    else:  # pragma: no cover - the watchdog only runs on Windows
        raise OSError("watchdog chỉ chạy trên Windows")


def run_once(
    root: Path,
    *,
    dry_run: bool = False,
    opener: Callable[[str], None] = _open_link,
    sleep: Callable[[float], None] = time.sleep,
    now: float | None = None,
) -> dict[str, Any]:
    """One round: decide, act (unless dry_run), remember the attempt, leave a heartbeat for the web."""
    root = Path(root)
    db_path = root / ".memory" / "office_brain.db"
    current = time.time() if now is None else now
    # Web :8080/:3100 first, so a failure below (database, Desktop) never skips it. Restarts go through the
    # AI-Office-Startup task only (gac_web, VPS-07).
    try:
        from ai_office import gac_web

        web = gac_web.vong(root, current, dry_run=dry_run)
    except Exception as exc:  # noqa: BLE001 - the web guard never breaks the Claude Desktop round
        web = {"viec": "loi", "ghi_chu": type(exc).__name__}
    conn = sqlite3.connect(str(db_path), timeout=15.0)
    conn.row_factory = sqlite3.Row
    try:
        online = bool(bridge_status(conn)["online"])
    finally:
        conn.close()
    watch = _read_watch_state(root)
    plan = plan_action(
        machine=machine_status(),
        online=online,
        duty=read_truc_ban_state(root),
        local_id=duty_local_id(root),
        watch=watch,
        now=current,
    )
    viec = plan["viec"]
    plan["web"] = web
    if dry_run:
        return plan
    if viec == "on":
        if watch:
            _write_watch_state(root, {})
    elif viec in {"mo_desktop", "goi_lai"}:
        try:
            if viec == "goi_lai":
                # Re-opening the chat already on screen does not restart its process: step away first.
                opener(new_chat_link(root))
                sleep(DETOUR_WAIT_S)
            opener(plan["link"])
            plan["da_lam"] = True
        except OSError as exc:
            plan["loi"] = str(exc)
        _write_watch_state(
            root,
            {
                "tries": int(watch.get("tries") or 0) + 1,
                "last_try": current,
                "last_action": viec,
                "at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
            },
        )
    touch_heartbeat(db_path, session_id=WATCHDOG_SESSION_ID, role=WATCHDOG_ROLE, state=viec, detail=plan["ghi_chu"])
    # Việc chủ giao nằm ở "chưa ai nhận" quá 5 phút mà vai không có đoạn chat sống: báo chủ một lần mỗi lời, kèm link
    # mở đoạn chat (sự cố 10/12/2026: không ai biết suốt hơn một giờ).
    try:
        from ai_office.hang_viec import bao_viec_khong_ai_nhan

        conn = sqlite3.connect(str(db_path), timeout=15.0)
        try:
            plan["chua_ai_nhan"] = bao_viec_khong_ai_nhan(conn, root)
        finally:
            conn.close()
    except Exception as exc:  # noqa: BLE001 - never breaks the Claude Desktop round
        plan["chua_ai_nhan"] = {"loi": type(exc).__name__}
    try:
        from ai_office import all1_workflow
        from ai_office.bai_tuan import VN_TZ

        plan["workflow"] = all1_workflow.vong_watchdog(root, dt.datetime.now(VN_TZ))
    except Exception as exc:  # noqa: BLE001 - ALL1 WorkFlow never breaks the Claude Desktop round
        plan["workflow"] = {"viec": "loi", "ghi_chu": type(exc).__name__}
    return plan


def active_workspace() -> Path | None:
    """Folder of the active company from the host registry (`workspaces.json`)."""
    from ai_office.workspace_manager import _load_registry

    try:
        registry = _load_registry()
    except (OSError, ValueError):
        return None
    slug = registry.get("active_company")
    entry = (registry.get("companies") or {}).get(slug) if slug else None
    path = entry.get("workspace_path") if isinstance(entry, dict) else None
    return Path(path) if path else None
