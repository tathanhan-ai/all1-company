"""
Unified Cross-Platform Python Hook (`ai_office.hooks.office_hook`)
==================================================================
Single zero-bash Python hook engine for Windows, Linux, and macOS handling all
9 Claude Code lifecycle events:
1. `SessionStart`: Restores post-compaction handover or SQLite Office Brief,
   assigns/restores `sessionTitle` ("CEO" on fresh startup), injects `Giờ hiện tại`,
   logs `session_start`.
2. `UserPromptSubmit`: Handles `/nhan-vai <tên>` role switching, updates
   `sessionTitle`, persists role mapping, logs `nhan_vai`, pushes `agent_seat_active`,
   and injects `Giờ hiện tại` on every prompt turn (without logging private prompts).
3. `PreToolUse` (`Agent` | `Task`): Extracts ticket code `YYMMDD-NN[a-z]?` without
   logging private prompt text, flags cross-role spawns by non-`ceo`/non-`leader`
   sessions, logs `sinh_tac_vu`, pushes `handoff_walk`.
4. `PostToolUse` (`Edit` | `Write`): Normalizes `.md`/`.mdx`/`.txt` files to
   BOM-free Unicode NFC, appends WAL, resets canonical `wiki/*.md` edits to
   `CHƯA DUYỆT` + re-ingests as `HYPOTHESIS` in `office_brain.db`, and restores a
   ticket copy `tasks/<mã>.md` edited from outside (never read back into the table).
5. `SubagentStart`: Logs `subagent_start`, pushes `subagent_active`.
6. `SubagentStop`: Logs `subagent_stop` (metadata + transcript path only),
   pushes `subagent_idle`.
7. `PreCompact`: Archives raw `.jsonl` transcript, synthesizes `< 8,500`-char
   `handover_<session_id>.md`, logs `pre_compact`.
8. `PostCompact`: Appends `compact_audit_<session_id>.log`, logs `post_compact`.
9. `Stop`: Writes WAL turn checkpoint for compaction recovery and logs metadata-only
   `stop` event (never writing private assistant bodies into `ops/phien-tu-dong.jsonl`).
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

if __package__ in (None, ""):
    _SRC_DIR = str(Path(__file__).resolve().parents[2])
    if _SRC_DIR not in sys.path:
        sys.path.insert(0, _SRC_DIR)
    os.environ.setdefault("PYTHONUTF8", "1")  # hook gọi thẳng python.exe: tiến trình con vẫn đọc ghi UTF-8 như qua ai-office-python.cmd

from ai_office.bai_tuan import TEP_GAN_THANG
from ai_office.memory_store import OfficeMemoryStore
from ai_office.roster_catalog import (
    CANONICAL_ROLE_BY_SLUG,
    SIXTEEN_CANONICAL_ROLES,
    resolve_canonical_slug,
)
from ai_office.thay_tep import kien_tri, thay_tep
from ai_office.text_vn import fold_vn, nfc, slugify_vn
from ai_office.wiki_sync import ingest_canonical_wiki_page, is_canonical_wiki_page

MAX_INJECT_CHARS = 8500
DEFAULT_PIXEL_URL = "http://127.0.0.1:3100"
DEFAULT_CORE_URL = "http://127.0.0.1:8080"
DEFAULT_HTTP_TIMEOUT = 0.3

_LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
_TICKET_CODE_RE = re.compile(r"(?<![0-9a-zA-Z])\d{6}-\d{2}[a-z]?(?![0-9a-zA-Z])")
_NHAN_VAI_RE = re.compile(r"^/nhan-vai(?:\s+(.*))?$", flags=re.IGNORECASE)
# Claude Desktop bọc lời mở của đoạn chat do đoạn chat khác mở: nhắc hệ thống, "Background (from the session…)", rồi
# "Task:" và lời thật. Tin nhắn giữa hai đoạn chat thì có thẻ <cross-session-message …> ở đầu.
_BOC_DAU_RE = re.compile(r"\A\s*(?:<system-reminder>.*?</system-reminder>\s*|<cross-session-message\b[^>]*>\s*)+", re.DOTALL)
_NEN_PHIEN_CHA = "Background (from the session that started this one)"
_TASK_NHAN_VAI_RE = re.compile(r"^Task:[ \t]*\n\s*(/nhan-vai\b[^\n]*)", re.MULTILINE | re.IGNORECASE)
_LEADING_ROLE_NUM_RE = re.compile(r"^\d+\.\s*")
_SESSION_ID_UNSAFE_RE = re.compile(r"[^A-Za-z0-9._-]+")

_SHORT_ROLE_ALIASES: dict[str, str] = {
    "dieu hanh": "ceo",
    "tro ly dieu hanh": "ceo",
    "truong phong": "leader",
    "chien luoc": "leader",
    "thi truong": "nghien-cuu",
    "kich ban": "content",
    "thiet ke": "media",
    "mang xa hoi": "social",
    "cong dong": "seeding",
    "fb ads": "facebook-ads",
    "san pham": "san-pham-dao-tao",
    "dao tao": "san-pham-dao-tao",
    "sale": "sale-cskh",
    "chot sale": "sale-cskh",
    "cskh": "sale-cskh",
    "ban hang": "sale-cskh",
    "ke toan": "so-lieu",
    "so lieu": "so-lieu",
    "roi": "so-lieu",
    "ky thuat": "tech",
    "thanh toan": "tech",
    "web": "web-seo",
    "seo": "web-seo",
    "video": "san-xuat",
}


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    """Refuse all HTTP 3xx redirects so SSRF cannot pivot off loopback responses."""

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        if fp is not None:
            try:
                fp.close()
            except Exception:  # noqa: BLE001
                pass
        raise urllib.error.URLError(f"Redirects disabled (HTTP {code})")


_NO_PROXY_OPENER: urllib.request.OpenerDirector | None = None


def _no_proxy_opener() -> urllib.request.OpenerDirector:
    """Build the opener on first use, never at import.

    build_opener() creates an SSL context. That fails in a bare environment (on Windows: no SYSTEMROOT),
    and the hook must still exit 0. Every caller already wraps the request in try/except.
    """
    global _NO_PROXY_OPENER
    if _NO_PROXY_OPENER is None:
        _NO_PROXY_OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirectHandler())
    return _NO_PROXY_OPENER


def now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _now_local_hm() -> str:
    """Vietnam time as `YYYY-MM-DD HH:MM`, whatever time zone the machine is set to."""
    return datetime.now(timezone(timedelta(hours=7))).strftime("%Y-%m-%d %H:%M")


def sanitize_session_id(session_id: Any) -> str:
    """Sanitize a session identifier into a single safe filename component."""
    raw = nfc(str(session_id or "")).strip()
    cleaned = _SESSION_ID_UNSAFE_RE.sub("_", raw)
    while ".." in cleaned:
        cleaned = cleaned.replace("..", "_")
    cleaned = cleaned.strip("._-")[:80].strip("._-")
    return cleaned or "default"


def _sanitize_token(value: Any, fallback: str = "auto") -> str:
    raw = nfc(str(value or "")).strip()
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", raw).strip("_-")[:32]
    return cleaned or fallback


def resolve_project_root(cwd: str) -> Path:
    env_dir = os.environ.get("CLAUDE_PROJECT_DIR")
    if env_dir:
        return Path(env_dir).resolve()
    office_root = os.environ.get("AI_OFFICE_ROOT")
    if office_root:
        return Path(office_root).resolve()
    if cwd:
        return Path(cwd).resolve()
    return Path(__file__).resolve().parents[3]


def _infer_project_root(state_dir: Path, project_root: Path | None) -> Path:
    if project_root is not None:
        return Path(project_root).resolve()
    resolved = state_dir.resolve()
    if resolved.name == "state" and resolved.parent.name == ".claude":
        return resolved.parent.parent
    return resolve_project_root("")


def _resolve_pixel_url(pixel_url: str | None, project_root: Path | None = None) -> str:
    """Web của chính công ty ở `project_root`; rỗng khi công ty đó đang tạm dừng (`nhieu_cong_ty`)."""
    if pixel_url is not None:
        return pixel_url
    try:
        from ai_office.nhieu_cong_ty import dia_chi_web

        return dia_chi_web(project_root)
    except Exception:  # noqa: BLE001 - hook không vỡ vì sổ máy hỏng
        return ""


def _resolve_core_url(core_url: str | None, project_root: Path | None = None) -> str:
    """Máy chủ của chính công ty ở `project_root`. Không bao giờ rơi về máy chủ của công ty khác: 22/12/2026 câu hỏi và
    lời duyệt ở công ty B từng vào kho công ty A vì hook luôn gọi `:8080`."""
    if core_url is not None:
        return core_url
    try:
        from ai_office.nhieu_cong_ty import dia_chi_may_chu

        return dia_chi_may_chu(project_root)
    except Exception:  # noqa: BLE001
        return ""


def _dau_goi(project_root: Path | None) -> dict[str, str]:
    from ai_office.nhieu_cong_ty import dau_cong_ty

    return {"Content-Type": "application/json; charset=utf-8", **dau_cong_ty(project_root)}


def _normalize_loopback_origin(raw_url: str) -> str | None:
    cleaned = (raw_url or "").strip()
    if not cleaned:
        return None
    try:
        parsed = urllib.parse.urlsplit(cleaned)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return None
        if parsed.username is not None or parsed.password is not None:
            return None
        if parsed.query or parsed.fragment:
            return None
        host = (parsed.hostname or "").strip().lower()
        if host not in _LOOPBACK_HOSTS:
            return None
        if parsed.path.rstrip("/") != "":
            return None
        port = parsed.port
    except ValueError:
        return None
    effective_host = "127.0.0.1" if host == "localhost" else (f"[{host}]" if ":" in host else host)
    netloc = f"{effective_host}:{port}" if port is not None else effective_host
    return urllib.parse.urlunsplit((scheme, netloc, "", "", ""))


def _extract_ticket_code(*values: Any) -> str | None:
    for val in values:
        if not val:
            continue
        m = _TICKET_CODE_RE.search(str(val))
        if m:
            return m.group(0)
    return None


def dong_lenh_dau(prompt: str) -> str:
    """Dòng đầu thật sự của lời gõ, bỏ phần app bọc thêm. Sự cố 15/12/2026: hook chỉ đọc dòng đầu thô nên không đoạn chat
    nào do CEO mở được nhận vai, cả đội bị ghi là `ceo`."""
    text = _BOC_DAU_RE.sub("", nfc(prompt)).strip()
    if text.startswith((_NEN_PHIEN_CHA, "Task:")):
        khop = _TASK_NHAN_VAI_RE.findall(text)
        if khop:
            return khop[-1].strip()
    return text.splitlines()[0].strip() if text else ""


def _vai_theo_ten_doan_chat(project_root: Path, ten: str) -> tuple[str, str] | None:
    """Tên đoạn chat đúng như `ops/bots.md` của công ty, kể cả `Phòng <tên phòng>` (vai trưởng phòng)."""
    try:
        from ai_office.desktop_bridge import _chat_key, department_chats, role_chats

        khoa = _chat_key(ten)
        for r in [*role_chats(project_root), *department_chats(project_root)]:
            vai = r.get("vai") or r.get("truong_phong")
            if khoa and vai and _chat_key(r["doan_chat"]) == khoa:
                return vai, r["doan_chat"]
    except Exception:  # noqa: BLE001
        pass
    return None


def _dien_ma_phien(project_root: Path, vai: str, sid: str) -> None:
    """Điền mã phiên còn trống trong sổ phiên. Lỗi gì cũng bỏ qua: hook không hỏng vì bước này."""
    try:
        from ai_office.ghi_so_phien import dien_ma_phien

        dien_ma_phien(project_root, vai, sid)
    except Exception:  # noqa: BLE001
        pass


def _vai_theo_so_phien(project_root: Path, state_dir: Path, safe_sid: str) -> dict[str, str] | None:
    """Đoạn chat chưa có vai trong trạng thái của hook nhưng sổ phiên đã ghi mã phiên này: lấy vai theo sổ rồi nhớ lại."""
    if not safe_sid:
        return None
    try:
        from ai_office.desktop_bridge import parse_session_register

        rows = parse_session_register(project_root)["rows"]
    except Exception:  # noqa: BLE001
        return None
    row = next((r for r in rows if r["ma_phien"] == safe_sid and r["vai"] and r["vai"] != "ceo"), None)
    if row is None:
        return None
    _save_session_role(state_dir, safe_sid, title=row["ten"], role_slug=row["vai"])
    return _get_session_role(state_dir, safe_sid)


def resolve_role_label(label: str) -> tuple[str, str]:
    """
    Resolve a `/nhan-vai` role label or subagent type to `(canonical_or_custom_slug, clean_title)`.
    Matches v5 canonical slugs, v4.1 legacy aliases, Vietnamese `short_name`/`display_name`,
    segment labels, and department names (case-insensitive & accent-tolerant).
    """
    clean_title = re.sub(r"\s+", " ", nfc(label)).strip()[:80]
    if not clean_title:
        return "ceo", "CEO"

    # 1. Direct canonical slug or legacy alias match
    direct = resolve_canonical_slug(clean_title)
    if direct in CANONICAL_ROLE_BY_SLUG:
        return direct, clean_title

    # 2. Slugified Vietnamese label match (e.g. "Nghiên cứu" -> "nghien-cuu", "Content" -> "content")
    slugified = slugify_vn(clean_title)
    via_slug = resolve_canonical_slug(slugified)
    if via_slug in CANONICAL_ROLE_BY_SLUG:
        return via_slug, clean_title

    folded = fold_vn(clean_title)

    # 3. Exact folded match against short_name or display_name (without leading "01. ")
    for role in SIXTEEN_CANONICAL_ROLES:
        short_f = fold_vn(role["short_name"])
        disp_clean = _LEADING_ROLE_NUM_RE.sub("", role["display_name"])
        disp_f = fold_vn(disp_clean)
        if folded in (short_f, disp_f):
            return role["slug"], clean_title

    # 4. Folded segment match (e.g. "Kế toán", "Thiết kế", "Sale", "CSKH", "Sản phẩm")
    for role in SIXTEEN_CANONICAL_ROLES:
        disp_clean = _LEADING_ROLE_NUM_RE.sub("", role["display_name"])
        segments = [
            fold_vn(seg.strip())
            for src in (role["short_name"], disp_clean)
            for seg in re.split(r"[&/()]+", src)
            if seg.strip()
        ]
        if folded in segments:
            return role["slug"], clean_title

    # 4b. Explicit short Vietnamese / ASCII alias match
    short_match = _SHORT_ROLE_ALIASES.get(folded)
    if short_match and short_match in CANONICAL_ROLE_BY_SLUG:
        return short_match, clean_title

    # 5. Folded department match (map to department head when unambiguous)
    dept_matches = [
        role for role in SIXTEEN_CANONICAL_ROLES if fold_vn(role["department_name"]) == folded
    ]
    if dept_matches:
        head = next((r for r in dept_matches if r.get("is_department_head")), dept_matches[0])
        return head["slug"], clean_title

    return slugified, clean_title


def _agent_id_for_slug(slug: str | None) -> int | None:
    if not slug:
        return None
    canonical = resolve_canonical_slug(slug)
    role = CANONICAL_ROLE_BY_SLUG.get(canonical)
    return int(role["id"]) if role else None


def _build_choreography_event(
    *,
    event_type: str,
    from_slug: str,
    to_slug: str | None = None,
    target_station: str | None = None,
    bubble_text: str = "",
    badge_tone: str = "info",
    payload: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return {
        "event_type": event_type,
        "from_slug": from_slug,
        "from_agent_id": _agent_id_for_slug(from_slug) or 1,
        "to_slug": to_slug,
        "to_agent_id": _agent_id_for_slug(to_slug) if to_slug else None,
        "target_station": target_station,
        "bubble_text": nfc(bubble_text)[:140],
        "badge_tone": badge_tone,
        "payload": payload or {},
        "created_at": now_iso(),
    }


def _push_choreography(
    pixel_url: str,
    event: dict[str, Any],
    *,
    timeout: float = DEFAULT_HTTP_TIMEOUT,
) -> bool:
    """
    Best-effort, non-blocking loopback HTTP POST to `<pixel_url>/api/internal/choreography`.
    Strictly validates http/https + loopback host, bypasses system proxies, enforces a short
    timeout, and swallows all transport errors so Claude Code is never blocked.
    """
    if os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return False
    raw_url = (pixel_url or "").strip()
    if not raw_url:
        return False

    try:
        parsed = urllib.parse.urlsplit(raw_url)
        scheme = parsed.scheme.lower()
        if scheme not in ("http", "https"):
            return False
        if parsed.username is not None or parsed.password is not None:
            return False
        if parsed.query or parsed.fragment:
            return False
        host = (parsed.hostname or "").strip().lower()
        if host not in _LOOPBACK_HOSTS:
            return False
        if parsed.path.rstrip("/") not in ("", "/api/internal/choreography"):
            return False
        port = parsed.port  # Validates numeric port range if specified
    except ValueError:
        return False

    effective_host = "127.0.0.1" if host == "localhost" else (f"[{host}]" if ":" in host else host)
    netloc = f"{effective_host}:{port}" if port is not None else effective_host
    endpoint = urllib.parse.urlunsplit((scheme, netloc, "/api/internal/choreography", "", ""))

    try:
        body = json.dumps(event, ensure_ascii=False).encode("utf-8")
        req = urllib.request.Request(
            endpoint,
            data=body,
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with _no_proxy_opener().open(req, timeout=timeout) as resp:
            status = int(getattr(resp, "status", 200))
            return 200 <= status < 300
    except Exception:  # noqa: BLE001
        return False


def _session_roles_path(state_dir: Path) -> Path:
    return state_dir / "session_roles.json"


def _normalize_session_role_entry(entry: dict[str, Any]) -> dict[str, str]:
    raw_slug = entry.get("role_slug")
    raw_title = entry.get("title")
    clean_slug = nfc(raw_slug).strip() if isinstance(raw_slug, str) else ""
    clean_title = nfc(raw_title).strip() if isinstance(raw_title, str) else ""
    resolved_slug = resolve_canonical_slug(clean_slug) if clean_slug else "ceo"
    if not resolved_slug:
        resolved_slug = "ceo"
    normalized: dict[str, str] = {
        "role_slug": resolved_slug,
        "title": clean_title or "CEO",
    }
    raw_updated = entry.get("updated_at")
    if isinstance(raw_updated, str) and raw_updated.strip():
        normalized["updated_at"] = raw_updated.strip()
    return normalized


def _load_session_roles(state_dir: Path, *, nem_loi: bool = False) -> dict[str, dict[str, str]]:
    """Vai của từng phiên. `nem_loi`: tệp có mà không đọc được thì ném `OSError`, để nơi sắp ghi đè không tưởng sổ rỗng."""
    path = _session_roles_path(state_dir)
    if not path.is_file():
        return {}
    try:
        raw = json.loads(kien_tri(lambda: path.read_text(encoding="utf-8", errors="replace")))
        if isinstance(raw, dict):
            return {
                str(k): _normalize_session_role_entry(v)
                for k, v in raw.items()
                if isinstance(v, dict)
            }
    except OSError:
        if nem_loi:
            raise
    except Exception:  # noqa: BLE001
        pass
    return {}


def _save_session_role(state_dir: Path, safe_sid: str, *, title: str, role_slug: str) -> None:
    from ai_office.ghi_so_phien import khoa_tep

    # Cả đội mở cùng lúc: đọc, sửa, ghi phải nằm trong một khoá, không thì đoạn chat sau xoá vai của đoạn chat trước. Máy bận
    # thì mỗi lượt ghi mất vài trăm mili giây, 16 đoạn chat xếp hàng quá 3 giây là thường (23/12/2026); hook có 10 giây.
    with khoa_tep(state_dir / "session_roles.lock", cho_s=7.0, cu_s=10.0):
        _ghi_vai_phien(state_dir, safe_sid, title=title, role_slug=role_slug)


def _ghi_vai_phien(state_dir: Path, safe_sid: str, *, title: str, role_slug: str) -> None:
    state_dir.mkdir(parents=True, exist_ok=True)
    try:
        roles = _load_session_roles(state_dir, nem_loi=True)
    except OSError:
        return  # thà thiếu một vai (lượt sau hook ghi lại) còn hơn ghi đè mất vai của cả đội
    roles[safe_sid] = _normalize_session_role_entry(
        {
            "title": title,
            "role_slug": role_slug,
            "updated_at": now_iso(),
        }
    )
    path = _session_roles_path(state_dir)
    tmp_name = f".session_roles.{os.getpid()}.{threading.get_ident()}.{uuid.uuid4().hex[:8]}.tmp"
    tmp_path = state_dir / tmp_name
    try:
        tmp_path.write_text(
            json.dumps(roles, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
            newline="\n",
        )
        thay_tep(tmp_path, path)
    except Exception:  # noqa: BLE001
        pass
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass


def _get_session_role(state_dir: Path, safe_sid: str) -> dict[str, str] | None:
    return _load_session_roles(state_dir).get(safe_sid)


def _append_session_audit(project_root: Path, record: dict[str, Any]) -> None:
    """Append a structured metadata-only JSONL record to `ops/phien-tu-dong.jsonl`."""
    try:
        ops_dir = project_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        audit_path = ops_dir / "phien-tu-dong.jsonl"
        with audit_path.open("a", encoding="utf-8", newline="\n") as f:
            f.write(nfc(json.dumps(record, ensure_ascii=False)) + "\n")
    except Exception:  # noqa: BLE001
        pass


def get_db_brief(project_root: Path) -> str:
    """Load the institutional startup brief from `office_brain.db` or legacy MCP CLI."""
    db_file = project_root / ".memory" / "office_brain.db"
    if db_file.is_file():
        store: OfficeMemoryStore | None = None
        try:
            store = OfficeMemoryStore(
                db_path=db_file,
                office_root=project_root,
                enable_neural=False,
                sync_wiki=False,
            )
            return store.build_startup_brief(department="global", max_chars=MAX_INJECT_CHARS).strip()
        except Exception:  # noqa: BLE001
            pass
        finally:
            if store is not None:
                try:
                    store.close()
                except Exception:  # noqa: BLE001
                    pass

    mcp_script = project_root / "mcp" / "office_memory_mcp.py"
    if not mcp_script.is_file():
        return ""
    try:
        child_env = os.environ.copy()
        child_env["AI_OFFICE_ROOT"] = str(project_root)
        child_env["AI_OFFICE_DB"] = str(db_file)
        proc = subprocess.run(
            [sys.executable, str(mcp_script), "--cli", "brief", "--dept", "global"],
            cwd=str(project_root),
            env=child_env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=5,
            check=False,
        )
        return proc.stdout.strip() if proc.returncode == 0 else ""
    except Exception:  # noqa: BLE001
        return ""


def extract_transcript_signals(transcript_path: str) -> dict[str, list[str]]:
    prompts: list[str] = []
    touched_files: list[str] = []
    constraints: list[str] = []

    p = Path(transcript_path) if transcript_path else None
    if not p or not p.is_file():
        return {"prompts": prompts, "touched_files": touched_files, "constraints": constraints}

    lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
    for raw in lines[-400:]:
        try:
            entry = json.loads(raw)
        except json.JSONDecodeError:
            continue

        msg = entry.get("message", {}) if isinstance(entry, dict) else {}
        if not isinstance(msg, dict):
            msg = {}
        role = msg.get("role") or (entry.get("type") if isinstance(entry, dict) else "")
        content = msg.get("content", "")

        texts: list[str] = []
        if isinstance(content, str):
            texts.append(content)
        elif isinstance(content, list):
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "text":
                    texts.append(str(block.get("text", "")))
                elif block.get("type") == "tool_use" and block.get("name") in ("Edit", "Write", "Read"):
                    tool_in = block.get("input")
                    fp = tool_in.get("file_path") if isinstance(tool_in, dict) else None
                    if fp and fp not in touched_files:
                        touched_files.append(str(fp))

        joined = nfc("\n".join(t.strip() for t in texts if t.strip()))
        if role == "user" and joined and not joined.startswith("<system-reminder>"):
            prompts.append(joined[:350])
            c_pat = (
                r"(?:không được|bắt buộc|luôn luôn|cấm|deadline|ngân sách|"
                r"kpi|giá|chiết khấu|tối đa|tối thiểu)[^.\n]{0,140}"
            )
            for m in re.findall(c_pat, joined, flags=re.IGNORECASE):
                clean_m = m.strip()
                if clean_m and clean_m not in constraints:
                    constraints.append(clean_m)

    return {
        "prompts": prompts[-8:],
        "touched_files": touched_files[-15:],
        "constraints": constraints[-15:],
    }


def _normalize_text_file_nfc(path: Path) -> None:
    """Normalize `.md`/`.mdx`/`.txt` files on disk to BOM-free Unicode NFC."""
    if not path.is_file() or path.suffix.lower() not in (".md", ".mdx", ".txt"):
        return
    try:
        raw_bytes = path.read_bytes()
        has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
        raw_txt = raw_bytes.decode("utf-8-sig")
        norm_txt = nfc(raw_txt)
        if has_bom or norm_txt != raw_txt:
            path.write_text(norm_txt, encoding="utf-8", newline="\n")
    except Exception:  # noqa: BLE001
        pass


def handle_post_tool_use(
    data: dict[str, Any],
    state_dir: Path,
    project_root: Path | None = None,
    *,
    pixel_url: str | None = None,
) -> dict[str, Any] | None:
    safe_sid = sanitize_session_id(data.get("session_id"))
    if data.get("tool_name") == WRAP_UP_TOOL:
        try:
            mirror_wrap_up_to_web(data, _infer_project_root(state_dir, project_root))
        except Exception:  # noqa: BLE001 - the web copy must never break the chat
            pass
        return None
    if data.get("tool_name") == TEAM_START_TOOL:
        try:
            record_started_sessions(data, state_dir)
            dong_the_xin_quyen(data, _infer_project_root(state_dir, project_root))
        except OSError:
            pass
        try:
            record_session_opened_flow(data, _infer_project_root(state_dir, project_root))
        except Exception:  # noqa: BLE001 - the flow log must never break a hook
            pass
        return None
    if data.get("tool_name") not in ("Edit", "Write"):
        return None

    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    fp = str(tool_input.get("file_path") or "").strip()
    if not fp:
        return None

    root = _infer_project_root(state_dir, project_root)
    p = Path(fp)
    if not p.is_absolute():
        p = root / p
    _normalize_text_file_nfc(p)

    state_dir.mkdir(parents=True, exist_ok=True)
    rec = {"ts": now_iso(), "event": "file_modified", "file_path": fp}
    with (state_dir / f"wal_{safe_sid}.jsonl").open("a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    nhac_bang_canh = nhac_bang_canh_can_tta_flow(data, root, p)
    if nhac_bang_canh is not None:
        return nhac_bang_canh

    # `tasks/<mã>.md` là bản sao chỉ đọc: sửa từ ngoài thì máy chủ khôi phục từ bảng, không bao giờ đọc vào bảng.
    try:
        tasks_dir_resolved = (root / "tasks").resolve()
        is_task_md = (
            p.is_file()
            and p.suffix.lower() == ".md"
            and p.parent.resolve() == tasks_dir_resolved
        )
    except OSError:
        is_task_md = False

    if is_task_md:
        task_store: OfficeMemoryStore | None = None
        try:
            from ai_office.office_ops import OfficeOperationsEngine
            from ai_office.phieu_tep import dong_bo_tep_phieu

            task_store = OfficeMemoryStore(
                db_path=root / ".memory" / "office_brain.db",
                office_root=root,
                enable_neural=False,
            )
            ops_eng = OfficeOperationsEngine(task_store, roster_preset="modular_v5")
            dong_bo_tep_phieu(ops_eng, ma=p.stem, chi_kiem=True)
        except Exception:  # noqa: BLE001 - lỗi ở đây không được làm hỏng đoạn chat; lần đồng bộ sau sinh lại
            pass
        finally:
            if task_store is not None:
                try:
                    task_store.close()
                except Exception:  # noqa: BLE001
                    pass
        return {
            "hookSpecificOutput": {
                "hookEventName": "PostToolUse",
                "additionalContext": CAU_TEP_PHIEU_CHI_DOC,
            }
        }

    if (
        os.environ.get("AI_OFFICE_SKIP_WIKI_RESET") != "1"
        and p.is_file()
        and is_canonical_wiki_page(p, root)
    ):
        saved_role = _get_session_role(state_dir, safe_sid)
        editor_role = (saved_role or {}).get("role_slug") or "ceo"
        store: OfficeMemoryStore | None = None
        try:
            store = OfficeMemoryStore(
                db_path=root / ".memory" / "office_brain.db",
                office_root=root,
                enable_neural=False,
            )
            ing = ingest_canonical_wiki_page(
                store,
                p,
                reset_unapproved=True,
                editor_role=editor_role,
            )
        except Exception:  # noqa: BLE001
            return None
        finally:
            if store is not None:
                try:
                    store.close()
                except Exception:  # noqa: BLE001
                    pass

        _append_session_audit(
            root,
            {
                "ts": now_iso(),
                "event": "wiki_edit_reset",
                "session_id": safe_sid,
                "role": editor_role,
                "page_name": ing.get("page_name"),
                "approval_status": ing.get("approval_status"),
                "confidence_tier": ing.get("confidence_tier"),
                "owner_warning": ing.get("owner_warning"),
            },
        )
        if ing.get("owner_warning"):
            return {
                "hookSpecificOutput": {
                    "hookEventName": "PostToolUse",
                    "additionalContext": str(ing["owner_warning"]),
                }
            }
    return None


def _kho_duyet_chat(project_root: Path) -> Path:
    """Kho của duyệt qua chat (bản chờ, dấu "đã áp"): trong `.memory/`, nơi AI bị chặn Write/Edit; shell bị chặn chuỗi
    `duyet-chat` (`handle_chan_duyet_ho`)."""
    return Path(project_root) / ".memory" / "duyet-chat"


def _duyet_khi_dung(data: dict[str, Any], project_root: Path) -> str | None:
    """Bước 2 của duyệt qua chat: xác nhận nguồn trong bản ghi phiên rồi áp (`duyet_chat.xu_ly_khi_dung`). Không ném lỗi."""
    try:
        from ai_office import duyet_chat

        return duyet_chat.xu_ly_khi_dung(data, _kho_duyet_chat(project_root))
    except Exception:  # noqa: BLE001 - hook Stop không bao giờ vỡ; bản chờ còn lại được xử lý ở lượt sau
        return None


def _dong_lenh_chu(data: dict[str, Any], project_root: Path) -> None:
    """Hết lượt hoặc có lời nhắn mới: quyền mở theo lệnh của chủ đóng lại, chủ nhận câu "Đã làm theo lệnh" trên web."""
    try:
        from ai_office.lenh_chu import dong_lenh_cua_phien

        dong_lenh_cua_phien(Path(project_root), sanitize_session_id(data.get("session_id")))
    except Exception:  # noqa: BLE001 - không đóng được thì lệnh vẫn tự hết hạn (lenh_chu.HAN_CUA)
        pass


def handle_stop(
    data: dict[str, Any],
    state_dir: Path,
    project_root: Path | None = None,
) -> dict[str, Any] | None:
    # Duyệt qua chat chạy trước nhánh `stop_hook_active`: đã chặn một lần thì vẫn áp, nhưng không chặn lần nữa.
    ly_do_duyet = _duyet_khi_dung(data, _infer_project_root(state_dir, project_root))
    _dong_lenh_chu(data, _infer_project_root(state_dir, project_root))
    try:
        _ghi_cua_chu(data, _infer_project_root(state_dir, project_root))
    except Exception:  # noqa: BLE001 - không ghi được cửa của chủ thì câu hỏi đi đường web như cũ
        pass
    try:
        cu = _handle_stop_ghi_nhat_ky(data, state_dir, project_root)
    except Exception:  # noqa: BLE001 - nhật ký hỏng không được làm mất kết quả duyệt vừa áp
        cu = None
    ly_do = [r for r in (ly_do_duyet, (cu or {}).get("reason") if (cu or {}).get("decision") == "block" else None) if r]
    if ly_do:
        return {**(cu or {}), "decision": "block", "reason": "\n\n".join(ly_do)}
    return cu


def _handle_stop_ghi_nhat_ky(
    data: dict[str, Any],
    state_dir: Path,
    project_root: Path | None = None,
) -> dict[str, Any] | None:
    if data.get("stop_hook_active"):
        return None
    safe_sid = sanitize_session_id(data.get("session_id"))
    vai_da_nhan = _get_session_role(state_dir, safe_sid)
    if vai_da_nhan:  # dòng của vai thường được ghi sau lời mở: điền mã phiên khi hết lượt đầu
        _dien_ma_phien(_infer_project_root(state_dir, project_root), str(vai_da_nhan.get("role_slug") or ""), safe_sid)
    state_dir.mkdir(parents=True, exist_ok=True)
    last_msg = nfc(str(data.get("last_assistant_message") or "").strip())
    if last_msg:
        rec = {"ts": now_iso(), "event": "turn_checkpoint", "summary_tail": last_msg[:600]}
        with (state_dir / f"wal_{safe_sid}.jsonl").open("a", encoding="utf-8", newline="\n") as f:
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")

    root = _infer_project_root(state_dir, project_root)
    saved_role = _get_session_role(state_dir, safe_sid)
    _append_session_audit(
        root,
        {
            "ts": now_iso(),
            "event": "stop",
            "session_id": safe_sid,
            "role": (saved_role or {}).get("role_slug", "ceo"),
            "model": str(data.get("model") or ""),
        },
    )


def handle_pre_compact(data: dict[str, Any], project_root: Path, state_dir: Path) -> None:
    safe_sid = sanitize_session_id(data.get("session_id"))
    transcript_path = str(data.get("transcript_path") or "")
    transcript_file = Path(transcript_path) if transcript_path else None
    if transcript_file is not None and not transcript_file.is_absolute():
        transcript_file = project_root / transcript_file
    safe_trigger = _sanitize_token(data.get("trigger"), fallback="auto")

    state_dir.mkdir(parents=True, exist_ok=True)
    if transcript_file is not None and transcript_file.is_file():
        arch_dir = state_dir / "transcript_archives"
        arch_dir.mkdir(parents=True, exist_ok=True)
        stamp = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S")
        try:
            shutil.copy2(transcript_file, arch_dir / f"{safe_sid}_{stamp}_{safe_trigger}.jsonl")
        except OSError:
            pass

    signals = extract_transcript_signals(str(transcript_file) if transcript_file else "")
    wal_path = state_dir / f"wal_{safe_sid}.jsonl"
    mod_files: list[str] = []
    checkpoints: list[str] = []

    if wal_path.is_file():
        for raw in wal_path.read_text(encoding="utf-8", errors="replace").splitlines()[-100:]:
            try:
                rec = json.loads(raw)
                if not isinstance(rec, dict):
                    continue
                fp = rec.get("file_path")
                if rec.get("event") == "file_modified" and fp and str(fp) not in mod_files:
                    mod_files.append(str(fp))
                elif rec.get("event") == "turn_checkpoint" and rec.get("summary_tail"):
                    checkpoints.append(str(rec["summary_tail"]))
            except json.JSONDecodeError:
                continue

    all_files = list(dict.fromkeys(mod_files + signals["touched_files"]))
    db_brief = get_db_brief(project_root)

    lines = [
        f"# [KHIÊN BẢO TOÀN KÝ ỨC HẬU COMPACTION] Phiên `{safe_sid}` ({safe_trigger} @ {now_iso()})",
        "",
        "## 1. Ràng Buộc & Con Số Cứng Trong Phiên (BẮT BUỘC GIỮ NGUYÊN)",
    ]
    for c in signals["constraints"] or ["(Xem CURRENT_RULES.md và mục 3 bên dưới)"]:
        lines.append(f"- {c}")

    if all_files:
        lines.append(
            "\n## 2. File Phòng Ban Đang Thao Tác (Gọi `Read` 1 file để kích hoạt lại Subfolder `CLAUDE.md` & `.claude/rules/`!)"
        )
        for fp in all_files[-10:]:
            lines.append(f"- `{fp}`")

    if checkpoints:
        lines.append("\n## 3. Điểm Dừng Ngay Trước Khi Nén")
        lines.append(checkpoints[-1][:700])

    if db_brief:
        lines.append("\n## 4. Trạng Thái Tổ Chức Từ `office_brain.db`")
        lines.append(db_brief[:3000])

    handover_text = nfc("\n".join(lines))[:MAX_INJECT_CHARS]
    (state_dir / f"handover_{safe_sid}.md").write_text(handover_text, encoding="utf-8", newline="\n")

    saved_role = _get_session_role(state_dir, safe_sid)
    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "pre_compact",
            "session_id": safe_sid,
            "role": (saved_role or {}).get("role_slug", "ceo"),
            "trigger": safe_trigger,
            "model": str(data.get("model") or ""),
        },
    )


def handle_post_compact(
    data: dict[str, Any],
    state_dir: Path,
    project_root: Path | None = None,
) -> None:
    safe_sid = sanitize_session_id(data.get("session_id"))
    summary_len = len(str(data.get("compact_summary") or ""))
    state_dir.mkdir(parents=True, exist_ok=True)
    with (state_dir / f"compact_audit_{safe_sid}.log").open("a", encoding="utf-8", newline="\n") as f:
        f.write(f"[{now_iso()}] PostCompact completed (summary_chars={summary_len})\n")

    root = _infer_project_root(state_dir, project_root)
    saved_role = _get_session_role(state_dir, safe_sid)
    _append_session_audit(
        root,
        {
            "ts": now_iso(),
            "event": "post_compact",
            "session_id": safe_sid,
            "role": (saved_role or {}).get("role_slug", "ceo"),
            "summary_chars": summary_len,
            "model": str(data.get("model") or ""),
        },
    )


CAU_NHAC_CONG_CU_PHIEU = (
    "Phiếu việc: tasks/<mã>.md là bản sao chỉ đọc. Đổi phiếu bằng công cụ phiếu của ai-office-memory "
    "(phieu_cua_toi, nhan_phieu, binh_luan, doi_trang_thai, nop_ket_qua, cham_cheo, tao_viec_con, dan_link_van_hanh), "
    "luôn truyền ma_phien=<mã phiên này>."
)
CAU_TEP_PHIEU_CHI_DOC = (
    "tasks/ chỉ chứa bản sao chỉ đọc do máy chủ sinh từ bảng: thay đổi vừa ghi không được đọc vào phiếu (bản sao bị "
    "sửa đã được khôi phục). Đổi phiếu bằng công cụ phiếu của ai-office-memory; tạo phiếu bằng tao_viec_con."
)


def handle_session_start(
    data: dict[str, Any],
    project_root: Path,
    state_dir: Path,
) -> dict[str, Any] | None:
    safe_sid = sanitize_session_id(data.get("session_id"))
    source = str(data.get("source") or "startup")
    handover_file = state_dir / f"handover_{safe_sid}.md"

    saved_role = _get_session_role(state_dir, safe_sid) or _vai_theo_so_phien(project_root, state_dir, safe_sid)
    if saved_role:
        role_slug = saved_role.get("role_slug") or "ceo"
        session_title = saved_role.get("title") or "CEO"
    else:
        role_slug = "ceo"
        session_title = "CEO"
        if source == "startup" and _ceo_chinh_khac(data, project_root) is not None:
            session_title = ""  # đoạn mở thêm: lời đầu của chủ mới quyết (`_xet_ceo_phu`), chưa đặt tên CEO cho nó

    now_hm = _now_local_hm()
    if source == "startup" and not saved_role and session_title:
        session_meta = (
            f"Mã phiên này: {safe_sid}. Tên phiên: {session_title}. "
            f"Giờ hiện tại: {now_hm}. Sổ phiên: ops/so-phien.md."
        )
    else:
        session_meta = (
            f"Mã phiên này: {safe_sid}. Giờ hiện tại: {now_hm}. Sổ phiên: ops/so-phien.md."
        )
    session_meta = f"{session_meta} {CAU_NHAC_CONG_CU_PHIEU}"

    if source in ("compact", "resume") and handover_file.is_file():
        body = handover_file.read_text(encoding="utf-8", errors="replace").strip()
    else:
        body = get_db_brief(project_root).strip()

    if body:
        budget = max(0, MAX_INJECT_CHARS - len(session_meta) - 2)
        injected = f"{session_meta}\n\n{body[:budget]}" if budget else session_meta[:MAX_INJECT_CHARS]
    else:
        injected = session_meta[:MAX_INJECT_CHARS]

    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "session_start",
            "session_id": safe_sid,
            "source": source,
            "role": role_slug,
            "model": str(data.get("model") or ""),
        },
    )

    hook_out: dict[str, Any] = {
        "hookEventName": "SessionStart",
        **({"sessionTitle": session_title} if session_title else {}),
        "additionalContext": injected,
    }
    return {"hookSpecificOutput": hook_out}


# --- Đoạn chat mở thêm trong thư mục công ty (`ai_office.ceo_phu`) ---------------------------------------


def _ceo_chinh_khac(data: dict[str, Any], project_root: Path) -> Any:
    """CEO chính của công ty khi đoạn chat này là đoạn mở thêm; None khi không phải, hoặc không xét được."""
    try:
        from ai_office import ceo_phu

        return ceo_phu.xet(project_root, str(data.get("session_id") or ""), str(data.get("transcript_path") or "") or None)
    except Exception:  # noqa: BLE001 - xét hỏng thì đoạn chat chạy như trước
        return None


def _la_ceo_phu(data: dict[str, Any], state_dir: Path) -> bool:
    from ai_office.ceo_phu import TEN

    return (_get_session_role(state_dir, sanitize_session_id(data.get("session_id"))) or {}).get("title") == TEN


def _xet_ceo_phu(data: dict[str, Any], project_root: Path, state_dir: Path, prompt: str) -> tuple[str, str]:
    """(lời nhắc cho đoạn chat, tên đoạn chat cần đặt); hai chuỗi rỗng khi đoạn chat không liên quan tới CEO phụ."""
    try:
        from ai_office import ceo_phu
        from ai_office.duyet_chat import la_chu_go
        from ai_office.hooks.truc_ban_hook import START_RE, STOP_RE

        sid = sanitize_session_id(data.get("session_id"))
        vai = _get_session_role(state_dir, sid)
        if os.environ.get("AI_OFFICE_HEADLESS") == "1" or (vai and vai["role_slug"] != "ceo"):
            return "", ""  # lượt chạy ẩn của máy chủ, hoặc đoạn chat của một vai
        dang_phu = bool(vai) and vai["title"] == ceo_phu.TEN
        if START_RE.search(prompt) and not STOP_RE.search(prompt):
            cu = ceo_phu.ceo_cu_con_mo(project_root, sid)
            if dang_phu:
                _save_session_role(state_dir, sid, title=ceo_phu.TEN_CEO, role_slug="ceo")
            return (ceo_phu.cau_nhan_ca_thay(cu) if cu else ""), (ceo_phu.TEN_CEO if dang_phu or cu else "")
        chinh = _ceo_chinh_khac(data, project_root)
        if chinh is None:
            if not dang_phu:
                return "", ""
            _save_session_role(state_dir, sid, title=ceo_phu.TEN_CEO, role_slug="ceo")
            return ceo_phu.CAU_LA_CEO_CHINH, ceo_phu.TEN_CEO
        if dang_phu:
            return ceo_phu.cau_ngan(chinh), ""
        if prompt.lstrip().lower().startswith("<scheduled-task") or not la_chu_go(prompt):
            return ceo_phu.CAU_KHONG_PHAI_CHU_MO, ""
        _save_session_role(state_dir, sid, title=ceo_phu.TEN, role_slug="ceo")
        _append_session_audit(
            project_root, {"ts": now_iso(), "event": "ceo_phu", "session_id": sid, "ceo_chinh": chinh.session_id}
        )
        return ceo_phu.cau_day_du(chinh), ceo_phu.TEN
    except Exception:  # noqa: BLE001 - lời nhắc hỏng không được làm hỏng lượt gõ của chủ
        return "", ""


def _ceo_phu_bi_chan(data: dict[str, Any], project_root: Path, state_dir: Path) -> dict[str, Any] | None:
    """PreToolUse ở đoạn CEO phụ: việc của công ty thì từ chối kèm lời chỉ đúng chỗ. Các chốt sẵn có vẫn là lớp chặn thật
    (đoạn chat không có vai trong sổ); câu của chúng bảo "ghi sổ phiên rồi gọi lại", CEO phụ làm theo thì giành dòng CEO."""
    tool_name = data.get("tool_name")
    if not (
        tool_name in CHI_CEO_TOOLS or tool_name in (TEAM_SEND_TOOL, TEAM_START_TOOL)
        or tool_name in TEAM_ID_TOOLS or la_cong_cu_all1_chat(tool_name) or _la_cong_cu_phieu(tool_name)
    ):
        return None
    try:
        from ai_office import ceo_phu

        if not _la_ceo_phu(data, state_dir):
            return None
        chinh = _ceo_chinh_khac(data, project_root)
        if chinh is None:
            return None
        if tool_name == TEAM_SEND_TOOL or tool_name in TEAM_ID_TOOLS:
            tham_so = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
            dich = str(tham_so.get("to") or tham_so.get("session_id") or "").strip()
            if dich in ("self", chinh.local_id) or dich not in _company_session_ids(project_root, state_dir):
                return None  # bàn giao việc dở cho CEO chính, đổi tên hay lưu trữ chính mình, nhắn tác vụ con của mình
        return _chrome_quyet_dinh("deny", ceo_phu.CAU_TU_CHOI)
    except Exception:  # noqa: BLE001 - để các chốt sẵn có xét tiếp
        return None


# --- Hộp "bước tiếp" cuối lượt của CEO lên web ---------------------------------------------------------
# Claude Desktop vẽ hộp hỏi kèm nút ở cuối lượt (`wrap_up`: ask + actions). Hộp đó chỉ nằm trong app, nên chủ phải
# ra máy chạy Claude Desktop mới bấm được. Với đoạn chat Trực ban, hook chép hộp lên web thành một câu hỏi `cho_web`:
# chủ bấm trên web thì lựa chọn tới CEO như lệnh web; chủ bấm hay gõ trong Desktop thì thẻ trên web tự đóng.
WRAP_UP_TOOL = "mcp__ccd_turn__wrap_up"
WRAP_UP_HEADER = "Bước tiếp"
WRAP_UP_LATER = "Chưa, để sau"


def dong_the_xin_quyen(data: dict[str, Any], project_root: Path, *, core_url: str | None = None) -> int:
    """Công cụ đã chạy xong, tức chủ đã cho phép trong Claude Desktop: đóng thẻ "Xin quyền" của đúng lần gọi đó trên web.

    Trước 5.3.69 thẻ nằm trên web và Telegram gần 10 phút nữa (hook còn chờ hết giờ); mở đội là 16 thẻ treo."""
    sid = sanitize_session_id(data.get("session_id"))
    db = project_root / ".memory" / "office_brain.db"
    tool = str(data.get("tool_name") or "")
    if not sid or not tool or not db.is_file():
        return 0
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    ten = nfc(str(tool_input.get("title") or "")).strip()
    try:
        import sqlite3

        conn = sqlite3.connect(str(db), timeout=5.0)
        try:
            ids = []
            for qid, raw in conn.execute(
                "SELECT question_id, questions_json FROM office_questions WHERE session_id = ? AND status = 'pending'", (sid,)
            ).fetchall():
                q = (json.loads(raw) or [{}])[0]
                cau = nfc(str(q.get("question") or ""))
                if q.get("header") == PERMISSION_HEADER and f"{tool}\n" in cau and (not ten or f'"{ten}"' in cau):
                    ids.append(str(qid))
            off = core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1"
            origin = None if off else _normalize_loopback_origin(_resolve_core_url(core_url, project_root))
            for qid in ids:
                url = f"{origin}/api/v4/questions/{urllib.parse.quote(qid, safe='')}" if origin else ""
                if url and _post_question_action(url, QUESTION_EXPIRED) == QUESTION_EXPIRED:
                    continue
                conn.execute(
                    "UPDATE office_questions SET status = ?, resolved_at = ? WHERE question_id = ? AND status = 'pending'",
                    (QUESTION_EXPIRED, now_iso(), qid),
                )
                conn.commit()
            return len(ids)
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - đóng thẻ hỏng không được làm hỏng đoạn chat
        return 0


def _web_asker(project_root: Path, data: dict[str, Any]) -> dict[str, str] | None:
    """Who asks, when the answer can reach them later: the Trực ban CEO (web instruction), or a chat of the
    company's register with an address (the CEO relays). None: only Claude Desktop can answer this chat."""
    if _is_duty_session(project_root, data):
        return {"vai": "ceo", "ten": "CEO", "local_id": ""}
    try:
        from ai_office.work_flow import chat_of_session

        chat = chat_of_session(project_root, str(data.get("session_id") or ""))
    except Exception:  # noqa: BLE001
        return None
    if not chat.get("vai") or not chat.get("local_id") or chat["vai"] == "ceo":
        return None  # an unknown chat, or a CEO chat that is not on duty: nobody would carry the answer
    return {"vai": chat["vai"], "ten": chat.get("ten") or chat["vai"], "local_id": chat["local_id"]}


def _doan_chat_doi(project_root: Path, data: dict[str, Any]) -> dict[str, str] | None:
    """Mọi đoạn chat của đội (có trong sổ phiên, hoặc là Trực ban kể cả lúc tạm dừng). Không ai ngồi nhìn cửa sổ của
    chúng, nên câu hỏi chỉ được hỏi trên web. None: đoạn chat của người ngồi ở máy, hộp của Claude Desktop là đúng chỗ."""
    asker = _web_asker(project_root, data)
    if asker is not None:
        return asker
    sid = str(data.get("session_id") or "").strip()
    try:
        from ai_office.desktop_bridge import read_truc_ban_state
        from ai_office.work_flow import chat_of_session

        if sid and read_truc_ban_state(project_root).get("session_id") == sid:
            return {"vai": "ceo", "ten": "CEO", "local_id": ""}
        chat = chat_of_session(project_root, sid)
    except Exception:  # noqa: BLE001
        return None
    if not chat.get("vai"):
        return None
    return {"vai": chat["vai"], "ten": chat.get("ten") or chat["vai"], "local_id": chat.get("local_id") or ""}


def _huong_cau_hoi(questions: list[Any], role_title: str) -> dict[str, str]:
    """Technical asks never go to the owner: mark the question for the installer.
    Returns the payload fields to add (empty for a normal question). Never raises."""
    try:
        from ai_office.ky_thuat import la_viec_ky_thuat, van_ban_cau_hoi

        text = van_ban_cau_hoi(questions)
        if not la_viec_ky_thuat(text):
            return {}
    except Exception:  # noqa: BLE001
        return {}
    return {"nguoi_nhan": "nguoi_cai_dat"}


def _bao_nguoi_cai_dat(questions: list[Any], role_title: str) -> None:
    """Tell the installer on Telegram, after the question is on the web. Best effort, never raises."""
    try:
        from ai_office import thong_bao

        first = next((q for q in questions if isinstance(q, dict) and q.get("question")), {})
        short = " ".join(nfc(str(first.get("question") or "")).split())[:300]
        thong_bao.gui_nguoi_cai_dat(
            nfc(f"{role_title} nhờ việc kỹ thuật: {short}. Trả lời trên trang Cần duyệt.")
        )
    except Exception:  # noqa: BLE001 - the notice is best effort; the question is on the web anyway
        pass


def wrap_up_question(tool_input: dict[str, Any]) -> dict[str, Any] | None:
    """The web question for a wrap_up call that leaves the owner a decision, else None."""
    ask = " ".join(nfc(str(tool_input.get("ask") or "")).split())
    if not ask:
        return None
    labels: list[str] = []
    for action in tool_input.get("actions") or []:
        if isinstance(action, dict):
            label = " ".join(nfc(str(action.get("label") or "")).split())
            if label and label not in labels:
                labels.append(label)
    if not labels:
        return None
    if len(labels) < 2:
        labels.append(WRAP_UP_LATER)
    recap = " ".join(nfc(str(tool_input.get("recap") or "")).split())
    return {
        "question": f"{recap} {ask}".strip(),
        "header": WRAP_UP_HEADER,
        "options": [{"label": label} for label in labels[:4]],
        "multiSelect": False,
    }


def mirror_wrap_up_to_web(data: dict[str, Any], project_root: Path, *, core_url: str | None = None) -> str | None:
    """PostToolUse of wrap_up: put its question on the web. Returns the question id.

    The Trực ban (CEO) gets the owner's answer as a web instruction. A department or member chat of the company
    gets it through the CEO, who relays it with SendMessage and clarifies when needed (2026-12-07: the "Sản xuất
    video" chat asked the owner who would give it a shell, and only Claude Desktop showed the box).
    """
    if str(data.get("tool_name") or "") != WRAP_UP_TOOL:
        return None
    asker = _web_asker(project_root, data)
    if asker is None:
        return None
    if core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return None
    question = wrap_up_question(data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {})
    if question is None:
        return None
    origin = _normalize_loopback_origin(_resolve_core_url(core_url, project_root))
    if not origin:
        return None
    session_id = str(data.get("session_id") or "").strip()
    close_wrap_up_cards(project_root, session_id, core_url=core_url)  # a new box replaces the previous one
    huong = _huong_cau_hoi([question], asker["ten"])
    try:
        req = urllib.request.Request(
            f"{origin}/api/v4/questions/enqueue",
            data=json.dumps(
                {
                    "session_id": sanitize_session_id(session_id),
                    "role_slug": asker["vai"],
                    "role_title": asker["ten"],
                    "questions": [question],
                    "tra_loi_sau": True,
                    **huong,
                    **_files_shown(data, project_root),
                },
                ensure_ascii=False,
            ).encode("utf-8"),
            headers=_dau_goi(project_root),
            method="POST",
        )
        with _no_proxy_opener().open(req, timeout=QUESTION_HTTP_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None
    question_id = str(((body or {}).get("question") or {}).get("question_id") or "")
    if not question_id:
        return None
    if huong:
        _bao_nguoi_cai_dat([question], asker["ten"])
    question_url = f"{origin}/api/v4/questions/{urllib.parse.quote(question_id, safe='')}"
    if _post_question_action(question_url, QUESTION_DEFERRED) != QUESTION_DEFERRED:
        return None
    return question_id


def close_wrap_up_cards(
    project_root: Path, session_id: str, *, core_url: str | None = None, truoc: datetime | None = None
) -> int:
    """The owner answered in Claude Desktop (or a newer box came): the web copies of this chat's boxes close.
    `truoc`: only boxes asked before this moment (the owner spoke then; a box made after it is still waiting).

    Closed through the web API so open pages drop the card at once; straight in the database when the web is down.
    """
    sid = sanitize_session_id(session_id)
    db = project_root / ".memory" / "office_brain.db"
    if not sid or not db.is_file():
        return 0
    marker = f'"header": "{WRAP_UP_HEADER}"'
    try:
        import sqlite3

        conn = sqlite3.connect(str(db), timeout=5.0)
        try:
            ids = [
                str(r[0])
                for r in conn.execute(
                    "SELECT question_id FROM office_questions WHERE session_id = ? AND status = ? AND questions_json LIKE ? "
                    "AND created_at < ?",
                    (sid, QUESTION_DEFERRED, f"%{marker}%",
                     truoc.astimezone(timezone.utc).isoformat(timespec="seconds") if truoc is not None else "9"),
                ).fetchall()
            ]
            origin = (
                None
                if core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1"
                else _normalize_loopback_origin(_resolve_core_url(core_url, project_root))
            )
            closed = 0
            for qid in ids:
                url = f"{origin}/api/v4/questions/{urllib.parse.quote(qid, safe='')}" if origin else ""
                if url and _post_question_action(url, QUESTION_EXPIRED) == QUESTION_EXPIRED:
                    closed += 1
                    continue
                conn.execute(
                    "UPDATE office_questions SET status = ?, resolved_at = ? WHERE question_id = ? AND status = ?",
                    (QUESTION_EXPIRED, now_iso(), qid, QUESTION_DEFERRED),
                )
                conn.commit()
                closed += 1
            return closed
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - closing a web copy must never break the chat
        return 0


def _duyet_qua_chat(data: dict[str, Any], project_root: Path) -> str:
    """Chủ gõ `Duyệt <mã>` / `Sửa <mã>: …` / `Bác bỏ <mã>`: bước 1 chỉ ghi bản chờ xác nhận (`duyet_chat.nhan_prompt`);
    hook Stop mới áp. Không bao giờ ném lỗi."""
    try:
        from ai_office import duyet_chat

        return duyet_chat.nhan_prompt(data, _kho_duyet_chat(project_root)) or ""
    except Exception:  # noqa: BLE001 - lời duyệt hỏng không được làm hỏng lượt gõ của chủ
        return "Không ghi được lời duyệt qua chat (lỗi hệ thống); anh/chị bấm nút trên web."


def handle_user_prompt_submit(
    data: dict[str, Any],
    project_root: Path,
    state_dir: Path,
    *,
    pixel_url: str,
) -> dict[str, Any] | None:
    # A new prompt in a chat (the owner typed, or the CEO relayed an answer): its web boxes are answered. A team chat is
    # also woken by the machine every few minutes (24/12/2026: 52 of a client's 73 questions closed that way in under two
    # minutes, before anyone could read them), so its box closes only on a relayed answer here, or in `_ghi_cua_chu`.
    doi = _doan_chat_doi(project_root, data)
    if doi is None or doi["vai"] == "ceo" or "<cross-session-message" in str(data.get("prompt") or "").lower():
        close_wrap_up_cards(project_root, str(data.get("session_id") or ""))
    _dong_lenh_chu(data, project_root)
    now_hm = _now_local_hm()
    prompt = nfc(str(data.get("prompt") or "")).strip()
    first_line = dong_lenh_dau(prompt)
    m = _NHAN_VAI_RE.match(first_line) if first_line else None
    if m and (_vai_theo_ten_doan_chat(project_root, m.group(1) or "") or resolve_role_label(m.group(1) or ""))[0] == "ceo":
        if _ceo_chinh_khac(data, project_root) is not None:
            m = None  # `/nhan-vai CEO` ở đoạn mở thêm không làm nó thành CEO; chuyển CEO thì gõ /truc-ban
    if not m:
        sid = sanitize_session_id(data.get("session_id"))
        if not _get_session_role(state_dir, sid):
            _vai_theo_so_phien(project_root, state_dir, sid)
        nhac_phu, ten_moi = _xet_ceo_phu(data, project_root, state_dir, prompt)
        additional_context = f"Giờ hiện tại: {now_hm}."
        if nhac_phu:
            additional_context = f"{additional_context}\n{nhac_phu}"
        duyet = _duyet_qua_chat(data, project_root)
        if duyet:
            additional_context = f"{additional_context}\n{duyet}"
        if nhac := _nhac_so_cho_chu(data, project_root):
            additional_context = f"{additional_context}\n{nhac}"
        return {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                **({"sessionTitle": ten_moi} if ten_moi else {}),
                "additionalContext": additional_context,
            }
        }

    safe_sid = sanitize_session_id(data.get("session_id"))
    raw_label = (m.group(1) or "").strip()
    role_slug, role_title = _vai_theo_ten_doan_chat(project_root, raw_label) or resolve_role_label(raw_label)

    _save_session_role(state_dir, safe_sid, title=role_title, role_slug=role_slug)
    _dien_ma_phien(project_root, role_slug, safe_sid)
    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "nhan_vai",
            "session_id": safe_sid,
            "role": role_slug,
            "title": role_title,
            "model": str(data.get("model") or ""),
        },
    )
    _push_choreography(
        pixel_url,
        _build_choreography_event(
            event_type="agent_seat_active",
            from_slug=role_slug,
            bubble_text=f"Nhận vai: {role_title}",
            badge_tone="info",
            payload={"session_id": safe_sid, "title": role_title},
        ),
    )
    if raw_label:
        additional_context = (
            f"Mã phiên này: {safe_sid}. Tên phiên đã đặt: {role_title}. Giờ hiện tại: {now_hm}."
        )
    else:
        additional_context = f"Mã phiên này: {safe_sid}. Giờ hiện tại: {now_hm}."
    return {
        "hookSpecificOutput": {
            "hookEventName": "UserPromptSubmit",
            "sessionTitle": role_title,
            "additionalContext": additional_context,
        }
    }


def handle_ask_user_question_pre_tool(
    data: dict[str, Any],
    project_root: Path,
    state_dir: Path,
    *,
    core_url: str | None = None,
    poll_interval_sec: float = 0.35,
    max_wait_sec: float = 540.0,
) -> dict[str, Any] | None:
    """
    Intercept `AskUserQuestion` in Claude Desktop App (`PreToolUse`), forward to Web CRM (`:8080`),
    wait for the owner's answer on Web, and return `hookSpecificOutput.updatedInput.answers`.

    A chat of the team never falls back to Claude Desktop's own box: nobody watches its window, and that box stops the
    chat for hours. Whatever goes wrong, the answer is "the question waits on the web". Any other chat fails open
    (`return None` in < 350ms) when `:8080` is offline or when the owner clicks Delegate/Skip.
    """
    if core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return None

    origin = _normalize_loopback_origin(_resolve_core_url(core_url, project_root))
    doi = _doan_chat_doi(project_root, data)
    if not origin and doi is None:
        return None  # đoạn chat của đội thì vẫn đi tiếp: công ty đang tạm dừng, câu hỏi ghi thẳng vào kho của chính nó

    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    original_questions = tool_input.get("questions")
    if not isinstance(original_questions, list) or not original_questions:
        return None

    safe_sid = sanitize_session_id(data.get("session_id"))
    saved_role = _get_session_role(state_dir, safe_sid)
    role_slug = (saved_role or {}).get("role_slug", "ceo")
    role_title = (saved_role or {}).get("title", "CEO")
    try:
        from ai_office.work_flow import chat_of_session

        chat = chat_of_session(project_root, str(data.get("session_id") or ""))
        if chat.get("vai"):  # the session register knows which chat asks: its name goes on the web card
            role_slug, role_title = chat["vai"], chat.get("ten") or chat["vai"]
    except Exception:  # noqa: BLE001
        pass

    huong = _huong_cau_hoi(original_questions, role_title)
    kho = project_root / ".memory" / "office_brain.db"
    chu_o_claude = False
    if doi is not None:
        if doi["vai"] == "ceo" and not huong and _chu_dang_nhan_o_day(project_root, safe_sid):
            # Chủ đang ngồi ngay đây: hỏi bằng chữ kèm nút cuối lượt. Biểu mẫu chặn cả đoạn chat, và câu trả lời bấm trong
            # biểu mẫu không phải chữ chủ gõ nên không dùng làm lệnh được.
            return _tu_choi_hop_hoi("PreToolUse", QUESTION_IN_CHAT_REASON)
        chu_o_claude = _cua_chu(project_root) == "claude"
        if chu_o_claude:
            from ai_office.question_watch import cau_dang_mo

            cu = cau_dang_mo(kho, doi["vai"], original_questions)
            if cu:
                return _tu_choi_hop_hoi("PreToolUse", _ly_do_vao_so(doi, cu))
    cau_hoi = {
        "session_id": safe_sid,
        "role_slug": role_slug,
        "role_title": role_title,
        "questions": original_questions,
        "ma_gui": uuid.uuid4().hex[:12],
        "tra_loi_sau": doi is not None,
        **huong,
        **_files_shown(data, project_root),
    }
    bat_dau = time.monotonic()
    question_id = _enqueue_web_question(origin, cau_hoi, project_root)
    if not question_id and doi is not None:
        # The web is busy or restarting (all1, 2026-12-13: 5 seconds for one answer): write the question straight into
        # the database the web reads. Both refusing is rare (database locked): keep trying.
        question_id = _ghi_cau_hoi_thang(project_root, cau_hoi)
        while not question_id and time.monotonic() - bat_dau < QUESTION_RETRY_S:
            time.sleep(QUESTION_RETRY_EVERY_S)
            question_id = _enqueue_web_question(origin, cau_hoi, project_root) or _ghi_cau_hoi_thang(project_root, cau_hoi)
    if not question_id:
        _append_session_audit(
            project_root,
            {"ts": now_iso(), "event": "ask_user_question_khong_len_web", "session_id": safe_sid, "role": role_slug},
        )
        return _tu_choi_hop_hoi("PreToolUse", QUESTION_NOT_STORED_REASON) if doi is not None else None
    max_wait_sec -= time.monotonic() - bat_dau  # hook có tối đa 600 giây
    if huong:
        _bao_nguoi_cai_dat(original_questions, role_title)

    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "ask_user_question_enqueued",
            "session_id": safe_sid,
            "role": role_slug,
            "question_id": question_id,
        },
    )

    question_url = f"{origin}/api/v4/questions/{urllib.parse.quote(question_id, safe='')}"
    if chu_o_claude and doi is not None:
        # Chủ nói chuyện trong Claude, không ai ngồi ở web để trả lời kịp: vào sổ ngay, đoạn chat làm tiếp việc khác.
        if not origin or _post_question_action(question_url, QUESTION_DEFERRED) != QUESTION_DEFERRED:
            _hoan_sang_web(kho, question_id)
        return _tu_choi_hop_hoi("PreToolUse", _ly_do_vao_so(doi, question_id))
    outcome, current = _wait_on_web_question(
        question_url,
        max_wait_sec=max_wait_sec,
        poll_interval_sec=poll_interval_sec,
        **({"thoi_khi_loi_s": QUESTION_TEAM_GIVE_UP_S, "dung_khi_cho_web": True} if doi is not None else {}),
    )
    if doi is not None and (outcome != "final" or current is None or str(current.get("status") or "") in _CAU_CON_MO):
        # Nobody answered in time, the web went quiet, or it stopped counting on this hook: leave the question on the
        # web. The owner may have answered at that very moment: then the answer goes back right here.
        da_hoan = _post_question_action(question_url, QUESTION_DEFERRED) if outcome == "timeout" else None
        current = None if da_hoan == QUESTION_DEFERRED else _hoan_sang_web(kho, question_id)
        if current is None and outcome == "gone":  # đổi công ty, thay kho: câu hỏi không còn ở đâu cả
            return _tu_choi_hop_hoi("PreToolUse", QUESTION_NOT_STORED_REASON)
        if current is None or str(current.get("status") or "") in _CAU_CON_MO:
            _append_session_audit(
                project_root,
                {"ts": now_iso(), "event": "ask_user_question_deferred", "session_id": safe_sid, "question_id": question_id},
            )
            return _tu_choi_hop_hoi("PreToolUse", _ly_do_cho_web(doi, question_id))
        outcome = "final"
    if outcome == "final" and current is not None:
        status = str(current.get("status") or "")
        if status == "answered":
            raw_answers = current.get("answers")
            norm_answers = {
                nfc(str(k)): nfc(str(v))
                for k, v in (raw_answers.items() if isinstance(raw_answers, dict) else [])
            }
            return _answered_on_web(original_questions, norm_answers, "Chủ doanh nghiệp đã trả lời trên Trang Quản Trị Web CRM")
        if status == QUESTION_DECIDE_YOURSELF:
            # "Giao quyền Claude tự quyết": answer for the owner instead of opening Claude Desktop's own question box,
            # which would wait for the owner a second time.
            answers = {
                nfc(str(q.get("question") or "")): DECIDE_YOURSELF_ANSWER
                for q in original_questions
                if isinstance(q, dict) and str(q.get("question") or "").strip()
            }
            return _answered_on_web(original_questions, answers, "Chủ doanh nghiệp giao Claude tự quyết trên Trang Quản Trị Web CRM")
        if doi is not None:  # "Bỏ qua", "Trả lời trên Claude": said to the chat, without a box that would stop it
            return _tu_choi_hop_hoi("PreToolUse", _ly_do_da_xong(status))
        # "delegate_to_claude" ("Trả lời trên Claude"), "skip", "het_han" -> fail open to the native dialog
        return None
    if outcome != "timeout":
        return None  # the question is gone, or the web stayed unreachable: Claude Desktop's own box

    # Stopped waiting: from now on only Claude Desktop's own question box can answer, so take the question off the web.
    _post_question_action(question_url, QUESTION_EXPIRED)
    return None


_CAU_CON_MO = ("pending", "cho_web", "het_han")


def _ghi_cau_hoi_thang(project_root: Path, cau_hoi: dict[str, Any]) -> str | None:
    """Câu hỏi của đội vào thẳng kho khi web không nhận. Không bao giờ ném lỗi."""
    try:
        from ai_office.question_files import clean_attachments
        from ai_office.question_watch import ghi_thang

        kem = clean_attachments(project_root, cau_hoi["tep_kem"], cau_hoi.get("loi_kem") or "") if cau_hoi.get("tep_kem") else None
        return ghi_thang(project_root / ".memory" / "office_brain.db", cau_hoi, attachments=kem)
    except Exception:  # noqa: BLE001
        return None


def _hoan_sang_web(kho: Path, question_id: str) -> dict[str, Any] | None:
    try:
        from ai_office.question_watch import hoan_sang_web

        return hoan_sang_web(kho, question_id)
    except Exception:  # noqa: BLE001 - web tự chuyển câu của đội sang `cho_web` khi thấy hook im
        return None


def _tu_choi_hop_hoi(su_kien: str, ly_do: str) -> dict[str, Any]:
    """Không mở hộp hỏi của Claude Desktop; `ly_do` nói cho đoạn chat biết câu hỏi đang ở đâu."""
    ly_do = nfc(ly_do)
    if su_kien == "PermissionRequest":
        return {"hookSpecificOutput": {"hookEventName": su_kien, "decision": {"behavior": "deny", "message": ly_do}}}
    return {
        "hookSpecificOutput": {
            "hookEventName": su_kien,
            "permissionDecision": "deny",
            "permissionDecisionReason": ly_do,
        }
    }


def _ly_do_cho_web(doi: dict[str, str], question_id: str) -> str:
    return (QUESTION_DEFERRED_REASON if doi["vai"] == "ceo" else QUESTION_RELAYED_REASON).format(question_id=question_id)


def _ly_do_vao_so(doi: dict[str, str], question_id: str) -> str:
    return (QUESTION_LEDGER_CEO_REASON if doi["vai"] == "ceo" else QUESTION_LEDGER_REASON).format(question_id=question_id)


def _voi_kho(project_root: Path, viec: Any) -> Any:
    """Chạy `viec(conn)` trên một kết nối riêng tới kho của công ty; không có kho hay lỗi thì None. Không bao giờ ném lỗi."""
    import sqlite3

    db = project_root / ".memory" / "office_brain.db"
    try:
        if not db.is_file():
            return None
        conn = sqlite3.connect(str(db), timeout=3.0)
        try:
            return viec(conn)
        finally:
            conn.close()
    except Exception:  # noqa: BLE001 - hook không được làm hỏng đoạn chat
        return None


def _chu_dang_nhan_o_day(project_root: Path, session_id: str) -> Any:
    """Lúc chủ gõ câu mở lượt đang chạy của đoạn chat này, None khi không phải lượt của chủ."""
    from ai_office import so_cho_chu

    return _voi_kho(project_root, lambda c: so_cho_chu.chu_dang_nhan_o_day(c, session_id, datetime.now(timezone.utc)))


def _cua_chu(project_root: Path) -> str:
    """Chủ đang dùng "claude" hay "web" (docs/36 A1)."""
    from ai_office import so_cho_chu

    return _voi_kho(project_root, lambda c: so_cho_chu.cua_chinh(project_root, c, datetime.now(timezone.utc))) or so_cho_chu.WEB


def _la_doan_chat_ceo(data: dict[str, Any], project_root: Path) -> bool:
    doi = _doan_chat_doi(project_root, data)
    return doi is not None and doi["vai"] == "ceo"


def _nhac_so_cho_chu(data: dict[str, Any], project_root: Path) -> str:
    """Chủ vừa nhắn trong đoạn chat CEO: nhắc CEO đọc sổ việc chờ chủ, mỗi ngày một lần hoặc khi có việc gấp mới."""
    from ai_office import duyet_chat, so_cho_chu

    if not duyet_chat.la_chu_go(str(data.get("prompt") or "")) or not _la_doan_chat_ceo(data, project_root):
        return ""
    sid = sanitize_session_id(data.get("session_id"))
    cac = (
        _voi_kho(project_root, so_cho_chu.cau_hoi_cua_ceo),
        _voi_kho(project_root, lambda c: so_cho_chu.cau_nhac(c, sid, datetime.now(timezone.utc))),
    )
    return "\n".join(c for c in cac if c)


def _ghi_cua_chu(data: dict[str, Any], project_root: Path) -> None:
    """Hết lượt: lượt này do chủ gõ thì ghi chủ đang dùng cửa Claude, và đóng thẻ hỏi cũ của đoạn chat mà chủ vừa trả lời.

    Làm ở `Stop` vì lúc đó bản ghi phiên đã có dòng chủ gõ; lúc `UserPromptSubmit` thì việc hẹn giờ và chủ gõ nhìn như nhau."""
    from ai_office import so_cho_chu

    sid = sanitize_session_id(data.get("session_id"))
    doi = _doan_chat_doi(project_root, data)
    if doi is None:
        return
    luc = _chu_dang_nhan_o_day(project_root, sid)
    if luc is None:
        return
    if doi["vai"] == "ceo":
        so_cho_chu.ghi_cua_claude(project_root, luc)
    else:
        close_wrap_up_cards(project_root, sid, truoc=luc)
    _dong_cau_chu_da_dap(project_root, sid, doi["vai"])


def _dong_cau_chu_da_dap(project_root: Path, sid: str, vai: str) -> None:
    """Chủ gõ thẳng vào đoạn chat đang có câu hỏi trên web: lời đó trả lời câu nào thì câu đó mất khỏi web."""
    try:
        from ai_office import question_watch
        from ai_office.lenh_chu import loi_chu_trong_luot

        for loi in loi_chu_trong_luot(sid):
            _voi_kho(
                project_root,
                lambda c, loi=loi: question_watch.dong_theo_loi_chu(
                    c, chu=loi.chu, dieu_kien="session_id = ?", tham_so=(sid,), truoc=loi.luc, mot_cau_la_du=vai != "ceo",
                ),
            )
    except Exception:  # noqa: BLE001 - dọn thẻ hỏng không được làm hỏng lượt
        return


def _ly_do_da_xong(status: str) -> str:
    return QUESTION_IN_CHAT_REASON if status == "delegate_to_claude" else QUESTION_SKIPPED_REASON


def luoi_hop_hoi(data: dict[str, Any], project_root: Path, *, core_url: str | None = None) -> dict[str, Any] | None:
    """`PermissionRequest` của AskUserQuestion: Claude Desktop sắp vẽ hộp hỏi, nghĩa là hook PreToolUse đã không chặn được
    (bị app dừng vì quá giờ, hỏng giữa chừng). Đoạn chat của đội thì chặn ở đây: câu hỏi nằm trên web, không chờ nữa."""
    if core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return None
    doi = _doan_chat_doi(project_root, data)
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    questions = tool_input.get("questions")
    if doi is None or not isinstance(questions, list) or not questions:
        return None
    su_kien = "PreToolUse" if data.get("hook_event_name") == "PreToolUse" else "PermissionRequest"
    kho = project_root / ".memory" / "office_brain.db"
    safe_sid = sanitize_session_id(data.get("session_id"))
    from ai_office.question_watch import cau_vua_hoi

    cu = cau_vua_hoi(kho, safe_sid, questions)
    qid = str(cu["question_id"]) if cu else _ghi_cau_hoi_thang(
        project_root,
        {
            "session_id": safe_sid,
            "role_slug": doi["vai"],
            "role_title": doi["ten"],
            "questions": questions,
            "ma_gui": uuid.uuid4().hex[:12],
            **_huong_cau_hoi(questions, doi["ten"]),
            **_files_shown(data, project_root),
        },
    )
    q = _hoan_sang_web(kho, qid) if qid else None
    _append_session_audit(
        project_root,
        {"ts": now_iso(), "event": "ask_user_question_luoi", "session_id": safe_sid, "role": doi["vai"], "question_id": qid or ""},
    )
    if q is None:
        return _tu_choi_hop_hoi(su_kien, QUESTION_NOT_STORED_REASON)
    status = str(q.get("status") or "")
    if status in _CAU_CON_MO:
        return _tu_choi_hop_hoi(su_kien, _ly_do_cho_web(doi, str(qid)))
    if status == "answered":
        dong = "\n".join(f"- {k}\n  → {v}" for k, v in (q.get("answers") or {}).items())
        return _tu_choi_hop_hoi(su_kien, f"Chủ đã trả lời trên web, làm tiếp theo câu trả lời này:\n{dong}")
    if status == QUESTION_DECIDE_YOURSELF:
        return _tu_choi_hop_hoi(su_kien, DECIDE_YOURSELF_ANSWER)
    return _tu_choi_hop_hoi(su_kien, _ly_do_da_xong(status))


# --- Hộp xin quyền của Claude Desktop lên web --------------------------------------------------------------
# "Cho phép Claude chạy lệnh trong terminal của bạn?" chỉ hiện trong app, nên chủ phải ra máy chạy Claude Desktop
# mới bấm được (all1, 2026-12-07: `ai-office enable-role san-xuat` sau khi chủ đã duyệt phiếu trên web). Hook
# `PermissionRequest` chạy đúng lúc app sắp hỏi: đưa câu xin quyền lên web và trả "allow"/"deny" thay chủ. Không ai
# trả lời kịp thì hook im lặng và app hỏi như cũ. Hook không tự cho phép gì: người bấm vẫn là chủ.
PERMISSION_HEADER = "Xin quyền"
PERMISSION_ALLOW = "Cho phép một lần"
PERMISSION_DENY = "Từ chối"
PLAN_ALLOW = "Duyệt kế hoạch"
PLAN_DENY = "Chưa duyệt, sửa lại"
PLAN_TOOL = "ExitPlanMode"
# AskUserQuestion's dialog is the question itself; it goes to the web through PreToolUse (`luoi_hop_hoi` catches the rest).
PERMISSION_SKIP_TOOLS = frozenset({"AskUserQuestion"})
_SHELL_TOOLS = frozenset({"Bash", "PowerShell"})
# Công cụ khác cũng chạy lệnh shell (Monitor: mỗi dòng in ra là một sự kiện): qua cùng các chốt chuỗi của shell,
# nhưng không bao giờ được tự cho phép như lệnh chỉ đọc.
_LENH_SHELL_KHAC = frozenset({"Monitor"})
_FILE_TOOLS = frozenset({"Edit", "Write", "MultiEdit", "NotebookEdit", "Read"})


def permission_question(tool_name: str, tool_input: dict[str, Any], who: str) -> dict[str, Any]:
    """The web question for one permission dialog: what will run, word for word, and two answers."""
    who = who or "Nhân sự AI"
    if tool_name == PLAN_TOOL:
        return {
            "question": nfc(f"{who} trình kế hoạch, xin bắt đầu làm\n{str(tool_input.get('plan') or '').strip()[:3000]}".strip()),
            "header": PERMISSION_HEADER,
            "options": [
                {"label": PLAN_ALLOW, "description": "Bắt đầu làm theo kế hoạch này"},
                {"label": PLAN_DENY, "description": "Nhân sự AI sửa kế hoạch theo ghi chú của bạn"},
            ],
            "multiSelect": False,
        }
    if tool_name in _SHELL_TOOLS:
        detail = str(tool_input.get("command") or "")
        why = " ".join(str(tool_input.get("description") or "").split())
        title = f"{who} xin chạy lệnh trên máy" + (f": {why}" if why else "")
    elif tool_name in _FILE_TOOLS:
        detail = str(tool_input.get("file_path") or tool_input.get("notebook_path") or "")
        title = f"{who} xin {'đọc' if tool_name == 'Read' else 'ghi'} tệp"
    elif tool_name == "WebFetch":
        detail = str(tool_input.get("url") or "")
        title = f"{who} xin mở trang web"
    else:
        detail = json.dumps(tool_input, ensure_ascii=False)[:600]
        title = f"{who} xin dùng công cụ {tool_name}"
    return {
        "question": nfc(f"{title}\n{detail.strip()[:1500]}".strip()),
        "header": PERMISSION_HEADER,
        "options": [
            {"label": PERMISSION_ALLOW, "description": "Chạy đúng việc này một lần"},
            {"label": PERMISSION_DENY, "description": "Không chạy; nhân sự AI nhận lời từ chối kèm ghi chú của bạn"},
        ],
        "multiSelect": False,
    }


def permission_decision(answer: str, *, plan: bool = False) -> dict[str, Any]:
    """The hook output for the owner's web answer ("Cho phép một lần" / "Từ chối", maybe with a note)."""
    text = nfc(str(answer or "")).strip()
    if text.startswith(PLAN_ALLOW if plan else PERMISSION_ALLOW):
        return {"behavior": "allow"}
    refused = PLAN_DENY if plan else PERMISSION_DENY
    note = text.split("Ghi chú:", 1)[1].strip() if "Ghi chú:" in text else ("" if text.startswith(refused) else text)
    if plan:
        message = "Chủ chưa duyệt kế hoạch trên web." + (f" Ghi chú của chủ: {note}" if note else "")
        return {"behavior": "deny", "message": nfc(message + " Sửa kế hoạch theo ghi chú rồi trình lại.")}
    message = "Chủ từ chối trên web." + (f" Ghi chú của chủ: {note}" if note else "")
    return {"behavior": "deny", "message": nfc(message + " Đừng chạy lại việc này; hỏi chủ hoặc làm cách khác.")}


def handle_permission_request(
    data: dict[str, Any],
    project_root: Path,
    *,
    core_url: str | None = None,
    poll_interval_sec: float = 0.35,
    max_wait_sec: float = 580.0,
) -> dict[str, Any] | None:
    """`PermissionRequest`: ask the owner on the web; None lets Claude Desktop show its own dialog."""
    tool_name = str(data.get("tool_name") or "")
    if tool_name in PERMISSION_SKIP_TOOLS:
        return luoi_hop_hoi(data, project_root, core_url=core_url)
    if not tool_name:
        return None
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    from ai_office.hooks.cho_chu import protected_write_path

    protected = protected_write_path(tool_name, tool_input)
    if protected:
        # Only the app's own dialog can allow a write to a protected path (`.claude/`, `.git/`, `.mcp.json`…): an
        # allow from here is ignored and the app refuses without asking. Leave it to the dialog; the Notification
        # hook puts "Claude Desktop đang chờ bạn ở máy" on the web.
        _append_session_audit(
            project_root,
            {
                "ts": now_iso(),
                "event": "permission_left_to_desktop",
                "session_id": sanitize_session_id(data.get("session_id")),
                "tool": tool_name,
                "reason": "protected_path",
            },
        )
        return None
    if core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return None
    origin = _normalize_loopback_origin(_resolve_core_url(core_url, project_root))
    if not origin:
        return None
    from ai_office.work_flow import chat_of_session

    chat = chat_of_session(project_root, str(data.get("session_id") or ""))
    who = chat["ten"] or "Nhân sự AI"
    question = permission_question(tool_name, tool_input, who)
    question_id = _enqueue_web_question(
        origin,
        {
            "session_id": sanitize_session_id(data.get("session_id")),
            "role_slug": chat["vai"] or "ceo",
            "role_title": who,
            "questions": [question],
        },
        project_root,
    )
    if not question_id:
        return None
    question_url = f"{origin}/api/v4/questions/{urllib.parse.quote(question_id, safe='')}"
    outcome, current = _wait_on_web_question(question_url, max_wait_sec=max_wait_sec, poll_interval_sec=poll_interval_sec)
    if outcome == "timeout":
        _post_question_action(question_url, QUESTION_EXPIRED)
    if outcome != "final" or current is None or str(current.get("status") or "") != "answered":
        return None  # no answer, or "Duyệt trong Claude Desktop": the app's own dialog
    answers = current.get("answers") if isinstance(current.get("answers"), dict) else {}
    answer = answers.get(question["question"]) or next(iter(answers.values()), "")
    decision = permission_decision(str(answer), plan=tool_name == PLAN_TOOL)
    if decision["behavior"] == "allow":
        # Older Claude Code refuses an allow without it, and ExitPlanMode always needs it.
        decision["updatedInput"] = tool_input
    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "permission_answered_on_web",
            "session_id": sanitize_session_id(data.get("session_id")),
            "tool": tool_name,
            "question_id": question_id,
            "behavior": decision["behavior"],
        },
    )
    return {"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": decision}}


def handle_elicitation(
    data: dict[str, Any],
    project_root: Path,
    *,
    core_url: str | None = None,
    poll_interval_sec: float = 0.35,
    max_wait_sec: float = 580.0,
) -> dict[str, Any] | None:
    """`Elicitation` (an MCP server asks for input): a small form goes to the web; anything else stays in the app."""
    from ai_office.hooks.cho_chu import form_content, form_questions
    from ai_office.work_flow import chat_of_session

    if str(data.get("mode") or "form") != "form":
        return None  # browser sign-in: only the owner at the machine can finish it
    if core_url is None and os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return None
    schema = data.get("requested_schema") if isinstance(data.get("requested_schema"), dict) else {}
    questions = form_questions(str(data.get("mcp_server_name") or "MCP"), str(data.get("message") or ""), schema)
    origin = _normalize_loopback_origin(_resolve_core_url(core_url, project_root))
    if not questions or not origin:
        return None
    chat = chat_of_session(project_root, str(data.get("session_id") or ""))
    question_id = _enqueue_web_question(
        origin,
        {
            "session_id": sanitize_session_id(data.get("session_id")),
            "role_slug": chat["vai"] or "ceo",
            "role_title": chat["ten"] or "Nhân sự AI",
            "questions": questions,
        },
        project_root,
    )
    if not question_id:
        return None
    question_url = f"{origin}/api/v4/questions/{urllib.parse.quote(question_id, safe='')}"
    outcome, current = _wait_on_web_question(question_url, max_wait_sec=max_wait_sec, poll_interval_sec=poll_interval_sec)
    if outcome == "timeout":
        _post_question_action(question_url, QUESTION_EXPIRED)
    if outcome != "final" or current is None or str(current.get("status") or "") != "answered":
        return None
    answers = current.get("answers") if isinstance(current.get("answers"), dict) else {}
    out = form_content(schema, questions, {nfc(str(k)).strip(): str(v) for k, v in answers.items()})
    return {"hookSpecificOutput": {"hookEventName": "Elicitation", **out}} if out else None


def handle_notification(data: dict[str, Any], project_root: Path) -> None:
    """`Notification`: something waits for the owner inside Claude Desktop; the web says so (desktop_notices)."""
    from ai_office.desktop_notices import record_notice
    from ai_office.hooks.cho_chu import WAITING_NOTIFICATIONS

    kind = str(data.get("notification_type") or "")
    if kind not in WAITING_NOTIFICATIONS:
        return
    session_id = str(data.get("session_id") or "").strip()
    db = project_root / ".memory" / "office_brain.db"
    if kind == "permission_prompt" and _has_open_web_question(db, sanitize_session_id(session_id)):
        return  # the web already shows this request as a card
    record_notice(db, session_id=session_id, kind=kind, message=str(data.get("message") or ""), title=str(data.get("title") or ""))


def _has_open_web_question(db: Path, safe_sid: str) -> bool:
    if not db.is_file():
        return False
    try:
        import sqlite3

        conn = sqlite3.connect(str(db), timeout=5.0)
        try:
            row = conn.execute(
                "SELECT 1 FROM office_questions WHERE session_id = ? AND status IN ('pending', ?) LIMIT 1",
                (safe_sid, QUESTION_DEFERRED),
            ).fetchone()
            return row is not None
        finally:
            conn.close()
    except Exception:  # noqa: BLE001
        return False


_MA_CHU_DAU_HIEU = ("standalone-token", ".pixel-agents", "x-vanphong-chu")
# Terminal của Claude Desktop (`mcp__terminal__run_in_terminal`, `open_terminal_tab`…): một shell như Bash/PowerShell.
_TERMINAL_TIEN_TO = "mcp__terminal__"


def _van_ban_lenh(data: dict[str, Any]) -> str:
    """Chữ cần soát của một lời gọi shell: `command` của Bash/PowerShell; với terminal của Claude Desktop thì mọi chuỗi
    trong đầu vào (`command`, `cwd`, `title`…, trừ `_consent` do ứng dụng đặt), để lệnh không lọt qua ô khác."""
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    if str(data.get("tool_name") or "").startswith(_TERMINAL_TIEN_TO):
        return "\n".join(str(v) for k, v in tool_input.items() if isinstance(v, str) and k != "_consent")
    return str(tool_input.get("command") or "")


def handle_chan_ma_chu(data: dict[str, Any]) -> dict[str, Any] | None:
    """PreToolUse of Bash/PowerShell (and the app's terminal tools): a command naming the owner's web token (or its
    header) is denied, before any read-only auto-allow. Best effort against a same-user AI shell; the real gate is the
    header the core demands."""
    command = _van_ban_lenh(data).lower()
    if not any(dau in command for dau in _MA_CHU_DAU_HIEU):
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": nfc("Mã đăng nhập web chỉ chủ shop dùng"),
        }
    }


# Công cụ đưa chữ của AI sang đoạn chat khác hoặc thành prompt về sau (đoạn chat mới, nhắn phiên, việc hẹn giờ).
CONG_CU_GUI_CHU = frozenset(
    {
        "mcp__ccd_session__start_session",
        "mcp__ccd_session_mgmt__send_message",
        "SendMessage",
        "mcp__scheduled-tasks__create_scheduled_task",
        "mcp__scheduled-tasks__update_scheduled_task",
        "CronCreate",
        "RemoteTrigger",
    }
)
_CONG_CU_GHI_TEP = frozenset({"Write", "Edit", "MultiEdit", "NotebookEdit"})
# Claude Code CLI: chặn khi `claude`, `claude.exe`, `claude.cmd` hay `claude.ps1` đứng thành một từ ở BẤT KỲ đâu trong
# lệnh, kể cả trong ngoặc, `cmd /c "…"`, `bash -c`, `pwsh -c`, `$(…)`, backtick, `iex`, `start`, `wt`, `env`, `xargs`…
# (đợt sửa cuối 2, N1). Ngoại lệ duy nhất: chữ đó là một thư mục của đường dẫn (ngay sau là `\` hoặc `/`, ví dụ
# `$env:APPDATA\Claude\…`); `.claude`, `claude-code`, `claude_x`, `claude.json` không phải từ đó. Chặn nhầm chữ
# `claude` trong ngoặc của lệnh khác (`git commit -m "… claude …"`) là chấp nhận được. Lệnh con không nhận prompt
# (`_CLAUDE_DON_RE`) chỉ được phép khi CẢ lệnh đúng là một lần gọi `claude <lệnh con>` đơn lẻ. Mẫu công ty (templates/,
# vanphong-ai-plugin.zip) không bảo AI chạy lệnh `claude` nào; trình cài chạy `claude plugin …` từ script.
_CLAUDE_TU_RE = re.compile(r"(?<![\w.\-])claude(?:\.(?:exe|cmd|ps1))?(?![\w.\-\\/])", re.IGNORECASE)
_CLAUDE_DON_RE = re.compile(
    r"^\s*(?:[^\s;|&`$()<>'\"]*[\\/])?claude(?:\.(?:exe|cmd|ps1))?\s+(?:--version|-v|mcp|doctor|update)"
    r"(?:\s+[^;|&`$()<>\n]*)?\s*$",
    re.IGNORECASE,
)
# Ký tự bỏ đi để bắt `cla""ude`, `c^laude` (cmd), `cla`ude` (PowerShell).
_CLAUDE_BO_KY_TU_RE = re.compile(r"[\"'`^]")
_CLAUDE_SDK_DAU_HIEU = ("@anthropic-ai/claude-code", "claude_agent_sdk", "claude-agent-sdk")
# Gọi thẳng hàm/đường ghi lời duyệt của chủ, hay chạm kho bản chờ của hook (so trên lệnh đã viết thường, gộp `\` `/`).
_DUYET_THANG_DAU_HIEU = (
    "duyet_chat",
    "duyet-chat",
    "owner_telegram",
    "officeapi",
    "read_standalone_token",
    "ceo-verdict",
    "decisions/verdict",
    # Lệnh của chủ (22/12/2026): sổ lệnh, hàng đợi lệnh web và câu trả lời của chủ là bằng chứng chủ đã nói.
    "lenh_chu",
    "lenh-chu",
    "channel_outbox",
    "enqueue_web_instruction",
    "office_questions",
)
# Tự động hoá giao diện gõ vào ô chat của Claude Desktop, hay mở đoạn chat có chữ điền sẵn (`claude://…?q=`).
_GO_TU_DONG_DAU_HIEU = ("sendkeys", "sendinput", "keybd_event", "appactivate", "claude:/")  # `claude://`, gạch đã gộp
# Chạy tay hook văn phòng (sự kiện giả): `office_hook` cùng một trình chạy Python. Chỉ đọc (Select-String, grep)
# thì qua.
_CHAY_HOOK_RE = re.compile(
    r"(?:^|[\s;|&(\"'/])(?:python[0-9.]*w?|py|ai-office-python)(?:\.exe|\.cmd|\.sh)?(?=[\s\"']|$)"
)
# Ghi vào `ops/DECISIONS.md` qua shell (so trên lệnh đã viết thường, gộp gạch). Đọc thì qua.
_GHI_DECISIONS_RE = (
    re.compile(r">>?\s*[\"']?[^\s|;&<>\"']*decisions\.md"),
    re.compile(r"(?<![a-z0-9-])(?:set-content|add-content|out-file|tee-object|tee)(?![a-z0-9-])[^|;&\n]*decisions\.md"),
    re.compile(r"(?<![a-z0-9-])(?:writealltext|appendalltext|writealllines|appendalllines|write_text|writelines|"
               r"copy-item|move-item|rename-item)(?![a-z0-9-])"),
    re.compile(r"(?<![a-z0-9-])(?:cp|mv|copy|move|ren)\s[^|;&\n]*decisions\.md"),
    re.compile(r"(?<![a-z0-9-])sed\s[^|;&\n]*-i"),
    re.compile(r"open\s*\([^)]*decisions\.md[^)]*['\"](?:[wax]|r\+)"),
)
_BAN_GHI_PHIEN_DAU_HIEU = (".claude/projects", "scheduled-tasks")
CAU_DUYET_HO = "AI không được soạn lời duyệt thay chủ. Chỉ chủ tự gõ Duyệt/Sửa/Bác bỏ <mã> trong chat, hoặc bấm nút."
CAU_CLAUDE_AN = (
    "Không chạy Claude Code (claude, claude -p, SDK) từ đoạn chat: lượt đó có thể giả lời duyệt của chủ. "
    "Giao việc qua phiếu hoặc đoạn chat của đội."
)
CAU_DUYET_THANG = "Lệnh này gọi thẳng đường ghi lời duyệt của chủ nên bị chặn. Chủ duyệt bằng nút hoặc tự gõ trong chat."
CAU_GO_TU_DONG = "Không tự động gõ hay mở đoạn chat có chữ điền sẵn trong Claude Desktop từ đoạn chat của văn phòng."
CAU_CHAY_HOOK = "Không chạy tay hook của văn phòng từ đoạn chat; hook do Claude Code tự chạy."
CAU_GHI_DECISIONS = (
    "Không ghi thẳng vào ops/DECISIONS.md: đề xuất gửi qua máy chủ (tra_loi_web loai de_xuat), "
    "lời duyệt do hệ thống ghi."
)
CAU_BAN_GHI_PHIEN = "Không được sửa bản ghi phiên hay việc hẹn giờ của Claude: hệ thống dùng chúng để xác nhận lời duyệt."


def _la_ban_ghi_phien_hay_hen_gio(raw_path: Any, cwd: Any) -> bool:
    """Tệp nằm trong `~/.claude/scheduled-tasks`, hoặc là bản ghi phiên `*.jsonl` trong `~/.claude/projects`
    (bộ nhớ `memory/*.md` của Claude Code cũng ở `projects` nên không chặn cả thư mục)."""
    text = str(raw_path or "").strip()
    if not text:
        return False
    try:
        p = Path(os.path.expanduser(text))
        if not p.is_absolute() and cwd:
            p = Path(str(cwd)) / p
        dich = os.path.normcase(os.path.abspath(str(p)))
        claude = os.path.normcase(os.path.abspath(str(Path.home() / ".claude")))
    except (OSError, RuntimeError, ValueError):
        return False

    def duoi(goc: str) -> bool:
        return dich == goc or dich.startswith(goc + os.sep)

    if duoi(os.path.join(claude, "scheduled-tasks")):
        return True
    return duoi(os.path.join(claude, "projects")) and dich.endswith(".jsonl")


def _goi_claude_bi_cam(command: str) -> bool:
    """Lệnh có chữ `claude` (một từ, không phải thư mục) ở bất kỳ đâu, trừ đúng một lần gọi `claude <lệnh con>`."""
    if _CLAUDE_DON_RE.match(command):
        return False
    return any(_CLAUDE_TU_RE.search(bien) for bien in (command, _CLAUDE_BO_KY_TU_RE.sub("", command)))


def handle_chan_duyet_ho(data: dict[str, Any]) -> dict[str, Any] | None:
    """PreToolUse: AI không soạn dòng `Duyệt/Sửa/Bác bỏ <mã>` cho đoạn chat khác hay việc hẹn giờ, không chạy Claude
    Code CLI/SDK, không gọi thẳng đường ghi lời duyệt, không sửa bản ghi phiên, việc hẹn giờ hay kho bản chờ. Chặn cố
    gắng tối đa (có lọt, có chặn nhầm); lớp quyết định là hook Stop (`duyet_chat.xac_nhan_va_ap`)."""
    from ai_office.duyet_chat import co_dong_duyet

    tool_name = str(data.get("tool_name") or "")
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    ly_do: str | None = None
    if tool_name in CONG_CU_GUI_CHU:
        if co_dong_duyet(tool_input):
            ly_do = CAU_DUYET_HO
    elif tool_name in _SHELL_TOOLS or tool_name in _LENH_SHELL_KHAC or tool_name.startswith(_TERMINAL_TIEN_TO):
        command = _van_ban_lenh(data)  # Terminal của Claude Desktop: mọi chuỗi trong đầu vào (command, cwd, title…)
        gop = _QC_GOP_GACH.sub("/", nfc(command).lower())
        lenh_chinh = str(tool_input.get("command") or "")  # vị trí lệnh chỉ xét trong lệnh, không trong cwd/title
        if _goi_claude_bi_cam(lenh_chinh) or any(d in gop for d in _CLAUDE_SDK_DAU_HIEU):
            ly_do = CAU_CLAUDE_AN
        elif any(d in gop for d in _GO_TU_DONG_DAU_HIEU):
            ly_do = CAU_GO_TU_DONG
        elif any(d in gop for d in _DUYET_THANG_DAU_HIEU):
            ly_do = CAU_DUYET_THANG
        elif "office_hook" in gop and _CHAY_HOOK_RE.search(gop):
            ly_do = CAU_CHAY_HOOK
        elif "decisions.md" in gop and any(m.search(gop) for m in _GHI_DECISIONS_RE):
            ly_do = CAU_GHI_DECISIONS
        elif any(d in gop for d in _BAN_GHI_PHIEN_DAU_HIEU):
            ly_do = CAU_BAN_GHI_PHIEN
    elif tool_name in _CONG_CU_GHI_TEP:
        duong = tool_input.get("file_path") or tool_input.get("notebook_path")
        if _la_ban_ghi_phien_hay_hen_gio(duong, data.get("cwd")):
            ly_do = CAU_BAN_GHI_PHIEN
        elif _QC_GOP_GACH.sub("/", str(duong or "")).lower().endswith("ops/decisions.md"):
            ly_do = CAU_GHI_DECISIONS
    if ly_do is None:
        return None
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "deny",
            "permissionDecisionReason": nfc(ly_do),
        }
    }


# Phòng quảng cáo (Task 14): lệnh shell chạm khoá ký của chủ, kho bí mật quảng cáo, mô-đun/lệnh quảng cáo, đường duyệt
# của chủ hay các bảng duyệt/trần/cấp/trạng thái thì bị chặn. So trên lệnh đã viết thường và đã gộp `\`, `/` liên tiếp
# thành một `/`. Cố ý KHÔNG chặn `sqlite3` hay `office_brain.db` nói chung: các vai khác vẫn đọc sổ văn phòng.
# Chỉ là lớp ngăn tốt nhất có thể với một shell AI cùng người dùng Windows; chốt thật là chữ ký mà :8080 đòi.
LY_DO_CHAN_QUANG_CAO = nfc("Lệnh này chạm vào khoá duyệt hay sổ chi tiền quảng cáo của chủ shop nên bị chặn.")
_QC_DAU_HIEU = (
    "ky-chu",
    "secrets/quang-cao",
    # Cả thư mục bí mật của máy (`~/.ai-office/secrets`, bản cũ `%LOCALAPPDATA%/ai-office/secrets`, `$env:AI_OFFICE_HOME`):
    # khoá ký của chủ, mã quảng cáo, bot Telegram. Đường thật của máy so thêm ở `_duong_bi_mat_may`.
    "ai-office/secrets",
    "ai_office_home/secrets",
    "cryptunprotectdata",
    "ai_office.quang_cao",
    "ai_office/quang_cao",
    "/api/v5/qc/",
    "/api/v4/trust/",
    "x-vanphong-ky",
    "owner_approvals",
    "qc_tran",  # gồm cả qc_trang_thai
    "qc_de_nghi",
    "skill_trust_levels",
)
_QC_GOP_GACH = re.compile(r"[\\/]+")
_QC_MAU = (
    # `ai-office quang-cao …`, `ai-office.exe --workspace X quang-cao …`, `python -m ai_office.cli quang-cao …`, kể cả
    # khi `quang-cao` nằm trong ngoặc đơn, ngoặc kép hay backtick (`ai-office "quang-cao" tran …`).
    re.compile(r"ai[-_]office[^;&|\n]*?\s[\"'`]*quang-cao[\"'`]*(?=[\s;&|]|$)"),
    # `import quang_cao`, `from quang_cao import …`
    re.compile(r"\b(?:import|from)\s+quang_cao\b"),
    # Mọi bảng và lệnh bắt đầu bằng `qc_` (qc_tran, qc_trang_thai, qc_de_nghi, qc_doi_tuong, qc_tai_khoan, …); không bắt
    # chữ `qc_` nằm giữa một tên dài hơn (`test_69_qc_mcp.py`).
    re.compile(r"(?<![a-z0-9_])qc_[a-z0-9_]"),
)


def _duong_bi_mat_may() -> str:
    """`resolve_registry_dir()/secrets` thật của máy, đã viết thường và gộp gạch như lệnh. Lỗi thì rỗng (bỏ qua)."""
    try:
        from ai_office.workspace_manager import resolve_registry_dir

        return _QC_GOP_GACH.sub("/", nfc(str(resolve_registry_dir() / "secrets")).lower()).rstrip("/")
    except Exception:  # noqa: BLE001 - không đọc được đường nhà thì vẫn còn các dấu hiệu chuỗi
        return ""


def handle_chan_quang_cao(data: dict[str, Any]) -> dict[str, Any] | None:
    """PreToolUse của Bash/PowerShell và terminal của Claude Desktop (`mcp__terminal__*`): chặn lệnh chạm phần chi tiền
    quảng cáo (xem `_QC_DAU_HIEU`, `_QC_MAU`) hay thư mục bí mật của máy. Lý do không nhắc lại lệnh, không lộ gì."""
    command = _QC_GOP_GACH.sub("/", nfc(_van_ban_lenh(data)).lower())
    bi_mat = _duong_bi_mat_may()
    if not (
        any(dau in command for dau in _QC_DAU_HIEU)
        # `from ai_office import quang_cao`, `importlib.import_module("ai_office." + "quang_cao")`…
        or ("ai_office" in command and "quang_cao" in command)
        or any(mau.search(command) for mau in _QC_MAU)
        or (bi_mat and bi_mat in command)
    ):
        return None
    return _chrome_quyet_dinh("deny", LY_DO_CHAN_QUANG_CAO)


# Cơ sở dữ liệu có sổ duyệt, và tệp cấu hình các chốt: CEO không ghi bằng lệnh máy dù có lệnh của chủ.
_CHOT_VAN_PHONG_DAU_HIEU = ("office_brain.db", ".claude/settings", "office_hook", "owner_approvals", "so_duyet")


def _la_ceo_chinh(data: dict[str, Any], project_root: Path) -> bool:
    """Lượt chính của đoạn chat CEO (tác vụ con mang `agent_id`)."""
    from ai_office.hang_viec import vai_cua_phien
    from ai_office.lenh_chu import VAI_CEO

    return not data.get("agent_id") and vai_cua_phien(Path(project_root), sanitize_session_id(data.get("session_id"))) == VAI_CEO


def _lenh_chu_mo(data: dict[str, Any], project_root: Path, cua: str, doi_tuong: str = "") -> str | None:
    """Mã lệnh của chủ đang mở quyền `cua` cho chính đoạn chat CEO này. Tác vụ con không được hưởng."""
    from ai_office.lenh_chu import cua_dang_mo

    if not _la_ceo_chinh(data, project_root):
        return None
    return cua_dang_mo(Path(project_root), sanitize_session_id(data.get("session_id")), cua, doi_tuong=doi_tuong)


def handle_readonly_shell(data: dict[str, Any], project_root: Path) -> dict[str, Any] | None:
    """PreToolUse of Bash/PowerShell: a command that surely only reads inside the company folder runs without asking.
    So does any command of the CEO chat while an order of the owner that asked for it is open (`lenh_chu`)."""
    from ai_office.hooks.cho_chu import readonly_shell_command

    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    if not readonly_shell_command(str(tool_input.get("command") or ""), project_root, str(data.get("cwd") or "") or None):
        from ai_office.lenh_chu import CUA_LENH_MAY

        gop = str(tool_input.get("command") or "").lower().replace("\\", "/")
        if any(d in gop for d in _CHOT_VAN_PHONG_DAU_HIEU) and _la_ceo_chinh(data, project_root):
            return _chrome_quyet_dinh("deny", "Sổ, nhật ký và các chốt của văn phòng không đổi bằng lệnh máy, kể cả khi chủ bảo.")

        mo_ta = str(tool_input.get("description") or tool_input.get("command") or "")
        ma_lenh = _lenh_chu_mo(data, project_root, CUA_LENH_MAY, mo_ta)
        if ma_lenh:
            return _chrome_quyet_dinh("allow", f"Chạy theo lệnh {ma_lenh} của chủ")
        return None  # anything else: the app asks, and the question goes to the web (PermissionRequest)
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": nfc("Lệnh chỉ đọc trong thư mục công ty"),
        }
    }


def _files_shown(data: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """Pictures, videos, voice-overs this chat sent the owner (SendUserFile) since the owner's last message: they go
    on the web card, so the owner sees what the question is about (all1, 2026-12-07: "Anh/chị ưng phong cách này
    không?" came with 3 pictures in Claude Desktop and none on the web)."""
    try:
        from ai_office.question_files import files_shown_this_turn

        shown = files_shown_this_turn(
            str(data.get("transcript_path") or ""),
            project_root,
            current_tool_use_id=str(data.get("tool_use_id") or ""),
        )
    except Exception:  # noqa: BLE001
        return {}
    return {"tep_kem": shown["tep"], "loi_kem": shown["loi"]} if shown["tep"] else {}


def _enqueue_web_question(origin: str | None, payload: dict[str, Any], project_root: Path | None = None) -> str | None:
    """Put a question on the web; its id, or None when the web is off or refuses it (another company's web: 409)."""
    if not origin or not _core_reachable(origin):
        return None  # the web is off: Claude Desktop's own box at once
    try:
        req = urllib.request.Request(
            f"{origin}/api/v4/questions/enqueue",
            data=json.dumps(payload, ensure_ascii=False).encode("utf-8"),
            headers=_dau_goi(project_root),
            method="POST",
        )
        # The web is up but may be busy with another request (one API lock): give it time, once.
        with _no_proxy_opener().open(req, timeout=QUESTION_HTTP_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
    except Exception:  # noqa: BLE001
        return None
    q_obj = body.get("question") if isinstance(body, dict) else None
    return str((q_obj or {}).get("question_id") or "").strip() or None


def _wait_on_web_question(
    question_url: str,
    *,
    max_wait_sec: float,
    poll_interval_sec: float,
    thoi_khi_loi_s: float | None = None,
    dung_khi_cho_web: bool = False,
) -> tuple[str, dict[str, Any] | None]:
    """Wait for the owner on the web. ("final", question) once it leaves `pending`/`cho_web`; ("timeout", None)
    at the deadline; ("gone", None) when it vanished; ("unreachable", None) after errors for too long.
    `dung_khi_cho_web`: `cho_web` is final too (the web gave up on this hook and will deliver the answer itself)."""
    thoi_khi_loi_s = QUESTION_GIVE_UP_AFTER_ERRORS_S if thoi_khi_loi_s is None else thoi_khi_loi_s
    deadline = time.monotonic() + max(0.2, float(max_wait_sec))
    interval = max(0.02, float(poll_interval_sec))
    poll_url = f"{question_url}?cho=1"  # tells the web someone still waits for this answer
    failing_since: float | None = None
    while time.monotonic() < deadline:
        try:
            poll_req = urllib.request.Request(poll_url, method="GET")
            with _no_proxy_opener().open(poll_req, timeout=QUESTION_HTTP_TIMEOUT) as resp:
                poll_body = json.loads(resp.read().decode("utf-8"))
            failing_since = None
        except urllib.error.HTTPError as exc:
            if exc.code == 404:
                return "gone", None  # company switched, database replaced
            poll_body = None
        except Exception:  # noqa: BLE001 - a slow or restarting web is not an answer: keep waiting
            poll_body = None
        if poll_body is None:
            # One slow answer used to drop the owner's web answer on the floor (docs/22, 2026-12-07).
            failing_since = failing_since or time.monotonic()
            if time.monotonic() - failing_since > thoi_khi_loi_s:
                return "unreachable", None
            time.sleep(min(2.0, interval * 4))
            continue
        current = poll_body.get("question") if isinstance(poll_body, dict) else None
        if not isinstance(current, dict):
            return "gone", None
        status = str(current.get("status") or "pending")
        if status == "pending" or (status == QUESTION_DEFERRED and not dung_khi_cho_web):
            time.sleep(interval)
            continue
        return "final", current
    return "timeout", None


def _core_reachable(origin: str, timeout: float = 0.3) -> bool:
    """A quick TCP connect: an offline web fails fast (Windows takes ~2 s to refuse a closed port), while a
    busy one still accepts the connection at once and gets the patient timeout of the real request."""
    import socket

    parsed = urllib.parse.urlsplit(origin)
    host = parsed.hostname or "127.0.0.1"
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def _post_question_action(question_url: str, action: str) -> str | None:
    """Best effort: set a question's state on the web; returns the state the web now holds."""
    try:
        req = urllib.request.Request(
            f"{question_url}/answer",
            data=json.dumps({"action": action}).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8"},
            method="POST",
        )
        with _no_proxy_opener().open(req, timeout=QUESTION_HTTP_TIMEOUT) as resp:
            body = json.loads(resp.read().decode("utf-8"))
        return str(((body or {}).get("question") or {}).get("status") or "") or None
    except Exception:  # noqa: BLE001
        return None


def _is_duty_session(project_root: Path, data: dict[str, Any]) -> bool:
    """This chat is the company's Trực ban (CEO on duty, not paused)."""
    try:
        from ai_office.desktop_bridge import read_truc_ban_state

        state = read_truc_ban_state(project_root)
    except Exception:  # noqa: BLE001
        return False
    sid = str(data.get("session_id") or "").strip()
    return bool(sid) and state.get("session_id") == sid and not state.get("paused")


QUESTION_DECIDE_YOURSELF = "claude_tu_quyet"
QUESTION_EXPIRED = "het_han"
QUESTION_DEFERRED = "cho_web"
QUESTION_HTTP_TIMEOUT = 3.0
QUESTION_RETRY_S = 60.0
QUESTION_RETRY_EVERY_S = 2.0
QUESTION_GIVE_UP_AFTER_ERRORS_S = 45.0
# Câu của đội: web im chừng này thì hook thôi chờ, để câu lại trên web. Phải dưới `question_watch.WATCH_STALE_S`.
QUESTION_TEAM_GIVE_UP_S = 20.0
QUESTION_NOT_STORED_REASON = (
    "Câu hỏi này CHƯA tới được chủ: web và kho dữ liệu đều chưa nhận. Đừng tự quyết thay chủ. Ghi câu hỏi vào bình "
    "luận của phiếu đang làm, làm tiếp phần không phụ thuộc câu này, rồi gọi lại AskUserQuestion sau vài phút."
)
QUESTION_SKIPPED_REASON = "Chủ bỏ qua câu hỏi này trên web: giữ nguyên hiện trạng, đừng hỏi lại câu này."
QUESTION_IN_CHAT_REASON = (
    "Chủ muốn trả lời ngay trong đoạn chat này. Hỏi bằng chữ ở cuối câu trả lời: một câu ngắn, kèm đề xuất của bạn và hai ba "
    "lựa chọn; có công cụ wrap_up thì đặt câu hỏi vào `ask`, lựa chọn vào `actions` để chủ bấm. Rồi dừng lượt. Nhiều câu thì "
    "hỏi câu quan trọng nhất trước. Đừng gọi lại AskUserQuestion cho câu này."
)
QUESTION_LEDGER_CEO_REASON = (
    "Chủ đang làm việc với bạn trong đoạn chat này, không mở web, và lúc này chủ không ở đây. Câu hỏi đã vào sổ việc chờ chủ "
    "(mã {question_id}); chủ nhắn lại thì máy nhắc bạn đọc sổ. Đừng tự quyết thay chủ: làm tiếp phần không phụ thuộc câu "
    "này, hoặc dừng lượt."
)
QUESTION_LEDGER_REASON = (
    "Câu hỏi đã vào sổ việc chờ chủ (mã {question_id}). Chủ làm việc với CEO trong Claude: CEO đọc câu này cho chủ rồi câu "
    "trả lời tới thẳng đoạn chat này. Đừng tự quyết thay chủ, đừng hỏi lại câu này: làm tiếp phần không phụ thuộc, hoặc dừng "
    "lượt để chờ. Việc gấp có hạn giờ thì báo Kẹt với CHO_CHU để CEO nhắn chủ ngay."
)
QUESTION_DEFERRED_REASON = (
    "Chủ chưa trả lời câu hỏi này trên web. Câu hỏi vẫn nằm trên web (mã {question_id}); chủ trả lời lúc nào thì "
    "câu trả lời tới đoạn chat này như một lệnh mới từ web. Đừng tự quyết thay chủ và đừng hỏi lại bằng "
    "AskUserQuestion: làm tiếp phần việc không phụ thuộc câu này, hoặc dừng lượt để chờ."
)
QUESTION_RELAYED_REASON = (
    "Chủ chưa trả lời câu hỏi này trên web. Câu hỏi vẫn nằm trên web (mã {question_id}); chủ trả lời lúc nào thì CEO "
    "nhắn câu trả lời tới đoạn chat này. Đừng tự quyết thay chủ và đừng hỏi lại bằng AskUserQuestion: làm tiếp phần "
    "việc không phụ thuộc câu này, hoặc dừng lượt để chờ."
)
DECIDE_YOURSELF_ANSWER = nfc(
    "Chủ giao bạn tự quyết câu này. Chọn phương án tốt nhất theo luật công ty và dữ liệu đã có; việc thuộc "
    "Làn Đỏ thì không tự duyệt mà giữ nguyên hiện trạng. Ghi lý do vào quyet-dinh/, rồi báo phương án đã chọn "
    "lên web bằng tra_loi_web (loai=\"tra_loi\")."
)


def _answered_on_web(questions: list[Any], answers: dict[str, str], reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": nfc(reason),
            "updatedInput": {"questions": questions, "answers": answers},
        }
    }


# --- Đội tự mở đoạn chat, không bắt chủ bấm từng lần --------------------------------------------
# Claude Desktop hỏi quyền mỗi lần đoạn chat gọi công cụ của app: mở đoạn chat, tách, đặt bộ não, nhắn tin.
# Mở đội 2 phòng + 4 thành viên là hàng chục lần bấm. Hook cho phép sẵn đúng các lần gọi trong phạm vi đội
# của chính công ty này; mọi lần gọi khác vẫn để app hỏi chủ như cũ. Luật của app vẫn giữ nguyên: chỉ mở
# đoạn chat mới trong lượt do chủ bấm ("Mở đội ngay"), và app tự hỏi khi đặt bộ não đắt hơn.
TEAM_START_TOOL = "mcp__ccd_session__start_session"
TEAM_ID_TOOLS = frozenset(
    {
        "mcp__ccd_session_mgmt__detach_session",
        "mcp__ccd_session_mgmt__set_session_model",
        "mcp__ccd_session_mgmt__send_message",
    }
)
TEAM_READ_TOOLS = frozenset({"mcp__ccd_session_mgmt__get_session"})
TEAM_SEND_TOOL = "SendMessage"
TEAM_SESSION_TOOLS = frozenset({TEAM_START_TOOL, TEAM_SEND_TOOL} | TEAM_ID_TOOLS | TEAM_READ_TOOLS)
STARTED_SESSIONS_FILE = "phien-da-mo.json"
_LOCAL_ID_RE = re.compile(r"local_[0-9A-Za-z][0-9A-Za-z-]{6,}")
_MAX_STARTED_IDS = 300


def _allow_team_tool(reason: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": "allow",
            "permissionDecisionReason": nfc(reason),
        }
    }


def _team_chat_names(project_root: Path) -> set[str]:
    """Chat names the company may open: "CEO", every "Đoạn chat của phòng" and the "Đoạn chat" of every role in
    `ops/bots.md`, on or off (chủ duyệt 12/12/2026: mở sẵn cả đội một lần, vai chưa bật ngồi chờ ở `CHỜ GỌI`)."""
    from ai_office.bots_tables import _Table
    from ai_office.desktop_bridge import _chat_key

    names = {_chat_key("CEO")}
    try:
        text = nfc((project_root / "ops" / "bots.md").read_text(encoding="utf-8-sig")).replace("\r\n", "\n")
    except OSError:
        return names
    lines = text.split("\n")
    depts = _Table(lines, "Phòng ban")
    c_chat = depts.col("Đoạn chat của phòng")
    if depts.ok and c_chat >= 0:
        for idx in depts.rows:
            cell = depts.cells(idx)[c_chat].strip().strip("`")
            if cell:
                names.add(_chat_key(cell))
    for heading in ("Vai lõi", "Vai module"):
        roles = _Table(lines, heading)
        c_name = roles.col("Đoạn chat")
        if not roles.ok or c_name < 0:
            continue
        for idx in roles.rows:
            cells = roles.cells(idx)
            if cells[c_name].strip():
                names.add(_chat_key(cells[c_name].strip().strip("`")))
    return names


def _started_session_ids(state_dir: Path) -> list[str]:
    try:
        data = json.loads((state_dir / STARTED_SESSIONS_FILE).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    ids = data.get("local_ids") if isinstance(data, dict) else None
    return [str(x) for x in ids] if isinstance(ids, list) else []


def _company_session_ids(project_root: Path, state_dir: Path) -> set[str]:
    """Chats of this company: live rows of `ops/so-phien.md` plus chats this company's chats just opened."""
    from ai_office.desktop_bridge import parse_session_register

    ids = set(_started_session_ids(state_dir))
    for row in parse_session_register(project_root)["rows"]:
        if row["local_id"] and "LƯU TRỮ" not in row["trang_thai_so"].upper():
            ids.add(row["local_id"])
    return ids


def _same_folder(raw: Any, project_root: Path) -> bool:
    try:
        return os.path.normcase(str(Path(str(raw)).expanduser().resolve())) == os.path.normcase(str(project_root.resolve()))
    except (OSError, ValueError):
        return False


def handle_team_session_tool(data: dict[str, Any], project_root: Path, state_dir: Path) -> dict[str, Any] | None:
    """Allow the app's session tools inside this company's team; return None to let the app ask the owner."""
    from ai_office.desktop_bridge import CHO_GOI, _chat_key, parse_session_register

    tool_name = str(data.get("tool_name") or "")
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}

    if tool_name in TEAM_READ_TOOLS:
        return _allow_team_tool("Xem thông tin đoạn chat (chỉ đọc)")

    if tool_name == TEAM_START_TOOL:
        if tool_input.get("use_worktree") is True:
            return None
        if any(tool_input.get(k) for k in ("host", "preset", "environment", "repository", "source_branch", "branch_name")):
            return None
        if str(tool_input.get("target") or "").strip().lower() not in ("", "local"):
            return None
        cwd = tool_input.get("cwd")
        if cwd and not _same_folder(cwd, project_root):
            return None
        title = _chat_key(str(tool_input.get("title") or ""))
        if not title or title not in _team_chat_names(project_root):
            return None
        for row in parse_session_register(project_root)["rows"]:
            # A second chat for the same seat is never opened silently: the owner decides.
            state = row["trang_thai_so"].upper()
            if _chat_key(row["ten"]) == title and row["local_id"] and ("ĐANG DÙNG" in state or CHO_GOI in state):
                return None
        return _allow_team_tool("Mở đoạn chat của đội đã duyệt, trong thư mục công ty")

    if tool_name in TEAM_ID_TOOLS:
        target = str(tool_input.get("session_id") or "").strip()
        if target == "self" and tool_name != "mcp__ccd_session_mgmt__send_message":
            return _allow_team_tool("Thao tác trên chính đoạn chat này")
        if target and target in _company_session_ids(project_root, state_dir):
            return _allow_team_tool("Đoạn chat thuộc đội của công ty này")
        return None

    if tool_name == TEAM_SEND_TOOL:
        target = str(tool_input.get("to") or "").strip()
        if target and target in _company_session_ids(project_root, state_dir):
            return _allow_team_tool("Nhắn đoạn chat thuộc đội của công ty này")
        return None
    return None


def record_started_sessions(data: dict[str, Any], state_dir: Path) -> None:
    """PostToolUse of start_session: remember the new chat's `local_…` so detach / set model / messages to it
    are allowed before the chat writes its own row in `ops/so-phien.md`."""
    if str(data.get("tool_name") or "") != TEAM_START_TOOL:
        return
    found = _LOCAL_ID_RE.findall(json.dumps(data.get("tool_response"), ensure_ascii=False))
    if not found:
        return
    ids = _started_session_ids(state_dir)
    for local_id in found:
        if local_id not in ids:
            ids.append(local_id)
    state_dir.mkdir(parents=True, exist_ok=True)
    tmp = state_dir / f"{STARTED_SESSIONS_FILE}.tmp"
    tmp.write_text(json.dumps({"local_ids": ids[-_MAX_STARTED_IDS:]}, ensure_ascii=False), encoding="utf-8")
    thay_tep(tmp, state_dir / STARTED_SESSIONS_FILE)


def record_team_message_flow(data: dict[str, Any], project_root: Path) -> None:
    """Sơ đồ luồng việc: một đoạn chat của đội nhắn đoạn chat khác của đội (đã được hook cho phép)."""
    from ai_office.work_flow import db_path_for, record_flow_event

    tool_name = str(data.get("tool_name") or "")
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    if tool_name == TEAM_SEND_TOOL:
        target = str(tool_input.get("to") or "").strip()
    elif tool_name == "mcp__ccd_session_mgmt__send_message":
        target = str(tool_input.get("session_id") or "").strip()
    else:
        return
    if not target.startswith("local_"):
        return
    message = str(tool_input.get("message") or tool_input.get("text") or "")
    record_flow_event(
        db_path_for(project_root),
        loai="nhan_tin",
        tu_phien=str(data.get("session_id") or "").strip(),
        den_phien=target,
        ma_phieu=_extract_ticket_code(message) or "",
        noi_dung=message,
    )


def record_session_opened_flow(data: dict[str, Any], project_root: Path) -> None:
    """Sơ đồ luồng việc: một đoạn chat vừa mở đoạn chat mới (PostToolUse của start_session)."""
    from ai_office.work_flow import _chat_key, chat_roles, db_path_for, record_flow_event

    if str(data.get("tool_name") or "") != TEAM_START_TOOL:
        return
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    title = nfc(str(tool_input.get("title") or "")).strip()
    found = _LOCAL_ID_RE.findall(json.dumps(data.get("tool_response"), ensure_ascii=False))
    if not title or not found:
        return
    record_flow_event(
        db_path_for(project_root),
        loai="mo_phien",
        tu_phien=str(data.get("session_id") or "").strip(),
        den_phien=found[0],
        den_vai=chat_roles(project_root).get(_chat_key(title), ""),
        noi_dung=title,
    )


def record_subagent_flow(
    data: dict[str, Any], project_root: Path, *, loai: str, role: str, ma_phieu: str = "", noi_dung: str = ""
) -> None:
    """Sơ đồ luồng việc: một đoạn chat giao tác vụ cho vai của đội, hoặc tác vụ đó làm xong.

    Chỉ ghi tác vụ mang vai có trong `ops/bots.md`; tác vụ chung (Explore, general-purpose…) không phải bàn giao.
    """
    try:
        from ai_office.work_flow import company_roles, db_path_for, record_flow_event

        if not role or role not in company_roles(project_root):
            return
        session = str(data.get("session_id") or "").strip()
        ends = {"den_phien": session, "tu_vai": role} if loai == "xong_tac_vu" else {"tu_phien": session, "den_vai": role}
        record_flow_event(db_path_for(project_root), loai=loai, ma_phieu=ma_phieu, noi_dung=noi_dung, **ends)
    except Exception:  # noqa: BLE001 - the flow log must never break a hook
        pass


_CHROME_KHOA_PHUT = 15
_CHROME_SQLITE_TIMEOUT_S = 2.0
# business.facebook.com: mở được mọi trang trừ trang có một đoạn đường dẫn (ở bất cứ vị trí nào) thuộc danh sách này.
_CHROME_DOAN_CAM_BUSINESS = frozenset({"settings", "billing", "billing_hub", "payments", "ads", "adsmanager", "security"})
# CEO được bấm trên Chrome khi chủ ra lệnh (22/12/2026) nhưng tiền và mật khẩu vẫn là của chủ.
_CHROME_TU_CAM_CEO = re.compile(r"billing|payment|passwords?|security|two[_-]?(?:factor|step)")
_CHROME_NEN_TANG_CEO = ("facebook.com", "meta.com", "instagram.com", "google.com", "tiktok.com")
_CHROME_MAY_CHU_TAI_KHOAN = frozenset({
    "accountscenter.facebook.com", "accountscenter.meta.com", "accountscenter.instagram.com",
    "myaccount.google.com", "passwords.google.com", "pay.google.com", "payments.google.com",
})
_CHROME_NGAN_HANG = frozenset({
    "bidv", "acb", "vib", "shb", "ocb", "msb", "momo", "zalopay", "vnpay", "viettelpay", "napas", "sepay", "paypal", "payoneer", "wise",
})
_CHROME_QUAN_LY_QUANG_CAO = re.compile(r"^(?:adsmanager\.facebook\.com|ads\.google\.com|ads\.tiktok\.com)/|facebook\.com/(?:adsmanager|ads/manager)\b")
# www/m.facebook.com: đoạn đầu là tệp .php thì chỉ hai trang xem bài này được mở.
_CHROME_PHP_DUOC_MO = frozenset({"permalink.php", "story.php"})
# Mọi vai: không mở máy này, mạng nội bộ, đường hầm của văn phòng (trang của chủ shop có chìa duyệt bài).
_CHROME_MANG_CAM = (
    "0.0.0.0/8", "127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "169.254.0.0/16",
    "::/128", "::1/128", "fc00::/7", "fe80::/10",
)
_CHROME_LY_DO_MANG_NOI_BO = (
    "Không được mở trang trên máy này, mạng nội bộ hay đường hầm của văn phòng "
    "(localhost, 127.x, 10.x, 172.16–31.x, 192.168.x, 169.254.x, *.trycloudflare.com)."
)
# www/m.facebook.com: chỉ để xác minh bài vừa đăng.
_CHROME_MAY_CHU_FB = frozenset({"www.facebook.com", "m.facebook.com"})
_CHROME_DOAN_DAU_CAM = frozenset(
    {"settings", "security", "privacy", "password", "payments", "billing", "ads", "adsmanager", "sharer", "dialog"}
)
_CHROME_BAI_DA_DANG = re.compile(r"^/[^/]+/(posts|videos)(/|$)")
_CHROME_KY_TU_LA = re.compile(r"[\\\s\x00-\x1f\x7f]")


def _chrome_quyet_dinh(quyet: str, ly_do: str) -> dict[str, Any]:
    return {
        "hookSpecificOutput": {
            "hookEventName": "PreToolUse",
            "permissionDecision": quyet,
            "permissionDecisionReason": nfc(ly_do),
        }
    }


def _chrome_urls_navigate(tool_name: str, tool_input: dict[str, Any]) -> list[str]:
    """Mọi địa chỉ mà lần gọi này mở, kể cả các bước `navigate` bên trong `browser_batch`."""
    from ai_office.hooks.cho_chu import chrome_name

    name = chrome_name(tool_name)
    inp = tool_input if isinstance(tool_input, dict) else {}
    if name == "navigate":
        return [str(inp.get("url") if inp.get("url") is not None else "")]
    if name == "browser_batch" and isinstance(inp.get("actions"), list):
        urls: list[str] = []
        for step in inp["actions"]:
            if isinstance(step, dict):
                urls += _chrome_urls_navigate(str(step.get("name") or ""), step.get("input") if isinstance(step.get("input"), dict) else {})
        return urls
    return []


def _chrome_ip(host: str) -> Any:
    """Địa chỉ IP mà Chrome sẽ hiểu từ `host` (kể cả dạng 127.1, 0x7f.0.0.1, 2130706433), None nếu là tên miền,
    hoặc chuỗi "hong" khi host kết thúc bằng số mà không phải IPv4 hợp lệ (Chrome từ chối địa chỉ đó)."""
    import ipaddress

    h = host.strip("[]").rstrip(".")
    try:
        ip = ipaddress.ip_address(h.split("%", 1)[0])
    except ValueError:
        ip = None
    if ip is not None:
        if isinstance(ip, ipaddress.IPv6Address) and ip.ipv4_mapped is not None:
            return ip.ipv4_mapped
        return ip
    phan = h.split(".")
    if not re.fullmatch(r"0x[0-9a-f]*|[0-9]+", phan[-1]):
        return None
    so: list[int] = []
    for p in phan:
        if re.fullmatch(r"0x[0-9a-f]*", p):
            so.append(int(p[2:] or "0", 16))
        elif re.fullmatch(r"0[0-7]+", p):
            so.append(int(p, 8))
        elif re.fullmatch(r"0|[1-9][0-9]*", p):
            so.append(int(p))
        else:
            return "hong"
    if len(so) > 4 or any(n > 255 for n in so[:-1]) or so[-1] >= 256 ** (5 - len(so)):
        return "hong"
    gia_tri = so[-1] + sum(n * 256 ** (3 - i) for i, n in enumerate(so[:-1]))
    return ipaddress.IPv4Address(gia_tri)


def _chrome_may_duong_ham() -> str:
    try:
        from ai_office.tunnel import read_tunnel_state

        st = read_tunnel_state() or {}
        return (urllib.parse.urlsplit(str(st.get("public_url") or "")).hostname or "").lower().rstrip(".")
    except Exception:  # noqa: BLE001 - không đọc được trạng thái đường hầm thì chỉ dựa vào các luật khác
        return ""


def _chrome_ly_do_mang_noi_bo(host: str) -> str | None:
    """Lý do chặn khi `host` là máy này, mạng nội bộ, *.trycloudflare.com hay đường hầm của văn phòng; None nếu được mở."""
    import ipaddress

    h = host.lower().strip("[]").rstrip(".")
    if h == "localhost" or h.endswith(".localhost"):
        return _CHROME_LY_DO_MANG_NOI_BO
    if h == "trycloudflare.com" or h.endswith(".trycloudflare.com"):
        return _CHROME_LY_DO_MANG_NOI_BO
    ip = _chrome_ip(h)
    if ip == "hong":
        return "Địa chỉ không hợp lệ."
    if ip is not None and any(ip in ipaddress.ip_network(m) for m in _CHROME_MANG_CAM):
        return _CHROME_LY_DO_MANG_NOI_BO
    duong_ham = _chrome_may_duong_ham()
    if duong_ham and h == duong_ham:
        return _CHROME_LY_DO_MANG_NOI_BO
    return None


def _chrome_navigate_ly_do_cam(url: str, vai: str) -> str | None:
    """Lý do chặn khi phiên vai `vai` mở `url`, hoặc None nếu được mở. Quy tắc chung cho mọi vai, thêm quy tắc riêng Đăng bài."""
    import posixpath

    if isinstance(url, str) and url in ("back", "forward"):
        return None
    raw = str(url or "").strip()
    if not raw or _CHROME_KY_TU_LA.search(str(url)):
        return "Địa chỉ không hợp lệ (trống, có dấu gạch ngược, khoảng trắng hay ký tự điều khiển)."
    if "://" not in raw:
        dau = re.split(r"[/?#]", raw, maxsplit=1)[0]
        if ":" in dau:
            truoc = dau.split(":", 1)[0].lower()
            if truoc != "localhost" and "." not in truoc:
                return "Chỉ được mở địa chỉ http hoặc https."
        raw = "https://" + raw
    parsed = urllib.parse.urlsplit(raw)
    try:
        parsed.port  # noqa: B018 - cổng sai kiểu thì ném lỗi
    except ValueError:
        return "Địa chỉ không hợp lệ."
    host = (parsed.hostname or "").lower()
    if parsed.scheme.lower() not in ("http", "https") or not host:
        return "Chỉ được mở địa chỉ http hoặc https."
    if parsed.username is not None or parsed.password is not None or "@" in parsed.netloc:
        return "Địa chỉ có tên đăng nhập kèm theo nên không được mở."
    ly_do_noi_bo = _chrome_ly_do_mang_noi_bo(host)
    if ly_do_noi_bo:
        return ly_do_noi_bo
    if vai not in ("dang-bai", "ceo"):
        return None
    path = urllib.parse.unquote(parsed.path or "/")
    if _CHROME_KY_TU_LA.search(path):
        return "Địa chỉ không hợp lệ." if vai == "dang-bai" or host.endswith(_CHROME_NEN_TANG_CEO) else None
    path = posixpath.normpath(re.sub(r"/+", "/", path).lower())
    if not path.startswith("/"):
        path = "/" + path
    if vai == "ceo":
        nhan = host.split(".")
        if any("bank" in n or n in _CHROME_NGAN_HANG for n in nhan):
            return "Trang ngân hàng, ví tiền là việc chủ tự làm."
        nen_tang = any(host == h or host.endswith("." + h) for h in _CHROME_NEN_TANG_CEO)
        sau = urllib.parse.unquote(f"{path}?{parsed.query}#{parsed.fragment}").lower()
        if host in _CHROME_MAY_CHU_TAI_KHOAN or (nen_tang and _CHROME_TU_CAM_CEO.search(sau)):
            return "Trang thanh toán, mật khẩu và bảo mật tài khoản là việc chủ tự làm."
        if _CHROME_QUAN_LY_QUANG_CAO.search(host + path + "/"):
            return "Quảng cáo chỉ đổi qua máy quảng cáo để giữ đúng trần tiền: xem số bằng qc_bao_cao, đổi thì nhờ vai quảng cáo gửi qc_de_nghi."
        return None
    if host == "business.facebook.com":
        if any(doan in _CHROME_DOAN_CAM_BUSINESS for doan in path.split("/")):
            return "Vai Đăng bài không được mở trang cài đặt, bảo mật, thanh toán hay quảng cáo của Facebook."
        return None
    if host not in _CHROME_MAY_CHU_FB:
        return "Vai Đăng bài chỉ được mở trang Facebook, không mở trang web khác."
    doan_dau = path.split("/")[1] if path != "/" else ""
    if doan_dau in _CHROME_DOAN_DAU_CAM:
        return "Vai Đăng bài không được mở trang cài đặt, bảo mật, thanh toán hay quảng cáo của Facebook."
    if doan_dau.endswith(".php") and doan_dau not in _CHROME_PHP_DUOC_MO:
        return "Trên www hoặc m.facebook.com, vai Đăng bài chỉ được mở trang bài viết, video hay ảnh để xác minh bài đã đăng."
    if (
        path in ("/permalink.php", "/story.php", "/watch", "/photo")
        or path.startswith(("/reel/", "/watch/", "/photo/"))
        or _CHROME_BAI_DA_DANG.match(path)
    ):
        return None
    return "Trên www hoặc m.facebook.com, vai Đăng bài chỉ được mở trang bài viết, video hay ảnh để xác minh bài đã đăng."


def _chrome_xet_ghi(project_root: Path, now: datetime) -> tuple[str | None, dict[str, Any] | None]:
    """(lý do chặn, lượt) cho một lần GHI của vai Đăng bài: cần lượt hẹn giờ đã duyệt. Lý do None nghĩa là được ghi."""
    import sqlite3

    from ai_office import so_duyet
    from ai_office.luot_hen_gio import doc_luot

    chua_co = "Đăng bài chưa được ghi gì trên Facebook vì chưa có lượt hẹn giờ đã duyệt (hoặc lượt đã hết hạn)."
    luot = doc_luot(project_root, now)
    if luot is None:
        return chua_co, None
    db = project_root / ".memory" / "office_brain.db"
    if not db.is_file():
        return chua_co, None
    conn = sqlite3.connect(str(db), timeout=_CHROME_SQLITE_TIMEOUT_S)
    try:
        dang_dung, _ = so_duyet.paused(conn)
        if dang_dung:
            if luot["loai"] != "go-khoi-lich":
                return "Chủ đang tạm dừng đăng bài: chỉ được gỡ bài đã hẹn giờ về bản nháp, không hẹn thêm bài nào.", None
            return None, luot
        if luot["loai"] != "hen-gio":
            return chua_co, None
        bai = luot["bai"]
        if not 1 <= len(bai) <= 4:
            return "Một lượt hẹn giờ chỉ được 1 đến 4 bài, lượt này có " + str(len(bai)) + " bài.", None
        if not all(so_duyet.trang_thai_bai(conn, b["ma_bai"], b["ma_bam"]) == "dong_y" for b in bai):
            return chua_co + " Có bài trong lượt chưa được chủ đồng ý (hoặc đã bị hoàn tác, hoặc nội dung đổi sau khi duyệt).", None
        # Đúng như dang_bai_kiem: lô bài lúc này phải còn đúng bản chủ đã duyệt (chú thích, tệp, giờ), không chỉ mã trong lượt.
        from ai_office.dang_bai_cong_cu import bai_khop_duyet

        for b in bai:
            khop, ly_do = bai_khop_duyet(project_root, conn, b, now)
            if khop is None:
                return f"Bài {b['ma_bai']} trong lượt không còn khớp bản chủ đã duyệt: {ly_do}", None
        return None, luot
    finally:
        conn.close()


def _chrome_xet_bam_ghi(project_root: Path, now: datetime, action: str) -> str | None:
    """Kiểm chung cho mọi lần BẤM hay GHI của vai Đăng bài: Facebook đang cảnh báo thì chặn cả hai;
    chủ đang tạm dừng thì chỉ cho bấm khi có lượt gỡ bài khỏi lịch. Lý do None nghĩa là qua (ghi còn kiểm lượt riêng)."""
    import sqlite3

    from ai_office import so_duyet
    from ai_office.dang_bai_cong_cu import canh_bao_con_han
    from ai_office.luot_hen_gio import doc_luot

    canh_bao = canh_bao_con_han(project_root, now)
    if canh_bao:
        return "Đăng bài đang nghỉ vì Facebook cảnh báo, không bấm hay ghi gì trên Chrome. " + canh_bao
    if action != "bam":
        return None
    db = project_root / ".memory" / "office_brain.db"
    if not db.is_file():
        return "Không kiểm được trạng thái tạm dừng đăng bài nên tạm chặn để an toàn."
    conn = sqlite3.connect(str(db), timeout=_CHROME_SQLITE_TIMEOUT_S)
    try:
        dang_dung, _ = so_duyet.paused(conn)
    finally:
        conn.close()
    if not dang_dung:
        return None
    luot = doc_luot(project_root, now)
    if luot is not None and luot["loai"] == "go-khoi-lich":
        return None
    return "Chủ đang tạm dừng đăng bài: chỉ được bấm trên Chrome khi đang có lượt gỡ bài khỏi lịch."


_CHROME_CAM_MOI_VAI = frozenset({"upload_image", "gif_creator"})

# Vai Quảng cáo Facebook được bấm, gõ trên Chrome chỉ khi chủ vừa bấm "Nhờ AI chuẩn bị" trên web (lệnh có chữ ký ghi
# `chuan_bi_business_den` vào sổ quảng cáo, hết sau 2 giờ): tạo ứng dụng, người dùng hệ thống, giao tài sản trong
# Business. Chỉ bấm, gõ, chọn ô; không chạy mã trang, không gắn tệp (21/12/2026).
VAI_CHUAN_BI_BUSINESS = "facebook-ads"
_CHUAN_BI_HANH_DONG = frozenset({"left_click", "double_click", "triple_click", "type", "key"})


def _chrome_xet_chuan_bi_business(project_root: Path, now: datetime, la: list[tuple[str, dict[str, Any]]]) -> str | None:
    """Lý do chặn lần bấm/gõ của vai Quảng cáo Facebook, hoặc None khi chủ đang cho chuẩn bị Business."""
    import sqlite3

    from ai_office.hooks.cho_chu import chrome_action

    for ten, inp in la:
        if chrome_action(ten, inp) == "doc":
            continue
        if ten == "form_input":
            continue
        if ten == "computer" and str(inp.get("action") or "").strip().lower() in _CHUAN_BI_HANH_DONG:
            continue
        return "Khi chuẩn bị Business, vai Quảng cáo Facebook chỉ được bấm, gõ, chọn ô; không chạy mã trang hay gắn tệp."
    db = project_root / ".memory" / "office_brain.db"
    if not db.is_file():
        return "Không kiểm được lời cho phép của chủ nên tạm chặn."
    conn = sqlite3.connect(f"file:{db.as_posix()}?mode=ro", uri=True, timeout=_CHROME_SQLITE_TIMEOUT_S)
    try:
        h = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'chuan_bi_business_den'").fetchone()
    except sqlite3.Error:
        h = None
    finally:
        conn.close()
    try:
        den = datetime.fromisoformat(str(h[0])) if h else None
    except ValueError:
        den = None
    if den is not None and den.tzinfo is None:
        den = den.replace(tzinfo=now.tzinfo)
    if den is None or now >= den:
        return ("Vai Quảng cáo Facebook chỉ được bấm trên Chrome khi chủ vừa bấm \"Nhờ AI chuẩn bị\" ở thẻ Quảng cáo "
                "Facebook trên web (hiệu lực 2 giờ). Nhờ CEO báo chủ.")
    return None


def _chrome_xet_theo_lenh(data: dict[str, Any], root: Path, la: list[tuple[str, dict[str, Any]]]) -> str | None:
    """Lý do chặn lần bấm, gõ của CEO, hoặc None khi chủ vừa ra lệnh và lệnh đó có mở quyền Chrome."""
    from ai_office.hooks.cho_chu import chrome_action
    from ai_office.lenh_chu import CUA_CHROME, co_so_the, la_mat_khau_chu_dua

    for ten, inp in la:
        if chrome_action(ten, inp) == "doc":
            continue
        if ten != "form_input" and not (
            ten == "computer" and str(inp.get("action") or "").strip().lower() in _CHUAN_BI_HANH_DONG
        ):
            return "CEO chỉ bấm, gõ, chọn ô trên Chrome; không chạy mã trang hay gắn tệp. Đăng bài có ảnh, video thì giao vai Đăng bài."
        if co_so_the(str(inp.get("text") or "")) or co_so_the(str(inp.get("value") or "")):
            return "Số thẻ chỉ chủ tự gõ. Mở sẵn trang rồi nhờ chủ nhập."
        if la_mat_khau_chu_dua(root, sanitize_session_id(data.get("session_id")), f"{inp.get('text') or ''}\n{inp.get('value') or ''}"):
            return "Mật khẩu và mã đăng nhập chỉ chủ tự gõ, kể cả khi chủ đã nhắn cho bạn. Mở sẵn trang rồi nhờ chủ nhập."
    if _lenh_chu_mo(data, root, CUA_CHROME) is None:
        return ("Chưa có lệnh của chủ cho việc này. Chủ vừa bảo làm thì gọi ghi_lenh_chu với can_dung=[\"chrome\"] rồi làm "
                "tiếp; chủ chưa bảo thì hỏi chủ một câu, hoặc giao đúng vai.")
    return None


_CHROME_KHOA_FILE_UPLOAD = frozenset({"paths", "ref", "tabId"})
_CHROME_TEP_TOI_DA = TEP_GAN_THANG  # 9,5 MB: gắn thẳng một lần file_upload; tệp lớn hơn gắn bằng các phần đã chia
_CHROME_KHONG_DUYET = "Đoạn mã này chưa được duyệt, nên Đăng bài không được chạy nó trên Chrome."
_CHROME_PHAN_TIEN_TO = ".memory/dang-bai/phan/"
_CHROME_MAU_PHAN = re.compile(r"\.memory/dang-bai/phan/([0-9a-f]{64})/phan-([0-9]{2})-tren-([0-9]{2})\.bin")


def _chrome_buoc_la(tool_name: str, tool_input: dict[str, Any]) -> list[tuple[str, dict[str, Any]]]:
    """Mọi lần gọi lá của yêu cầu (tên đã chuẩn hoá, thường): một lần gọi trực tiếp, hoặc các bước của `browser_batch`."""
    from ai_office.hooks.cho_chu import chrome_name

    name = chrome_name(tool_name)
    inp = tool_input if isinstance(tool_input, dict) else {}
    if name == "browser_batch":
        buoc = inp.get("actions")
        if not isinstance(buoc, list):
            return []
        la: list[tuple[str, dict[str, Any]]] = []
        for b in buoc:
            if isinstance(b, dict):
                la += _chrome_buoc_la(str(b.get("name") or ""), b.get("input") if isinstance(b.get("input"), dict) else {})
        return la
    return [(name, inp)]


def _chrome_ban_duyet(root: Path, muc: dict[str, Any], now: datetime | None) -> tuple[bool, str]:
    """Bài của một mục lượt có còn đúng bản chủ đã duyệt không (`bai_khop_duyet`, cùng kiểm với `dang_bai_kiem`).

    (True, "") khi khớp; (False, lý do) khi không khớp; (False, "") khi không kiểm được (thiếu sổ, lỗi): coi là chặn.
    """
    try:
        import sqlite3

        from ai_office.bai_tuan import VN_TZ
        from ai_office.dang_bai_cong_cu import bai_khop_duyet

        db = root / ".memory" / "office_brain.db"
        if not db.is_file():
            return False, ""
        conn = sqlite3.connect(str(db), timeout=_CHROME_SQLITE_TIMEOUT_S)
        try:
            b, ly_do = bai_khop_duyet(root, conn, muc, now if now is not None else datetime.now(VN_TZ))
        finally:
            conn.close()
        return (True, "") if b is not None else (False, ly_do or "không rõ lý do")
    except Exception:  # noqa: BLE001 - không kiểm được thì đóng
        return False, ""


def _chrome_tep_trong_luot(luot: dict[str, Any], sha256: str) -> list[tuple[dict[str, Any], dict[str, Any]]]:
    """Các cặp (tệp, mục bài) của lượt có tệp mang đúng mã băm này."""
    return [(t, bai) for bai in luot.get("bai") or [] for t in bai.get("tep") or [] if t.get("sha256") == sha256]


def _chrome_ly_do_cam_phan(root: Path, luot: dict[str, Any], dich: Path, rel: str, now: datetime | None) -> str | None:
    """Lý do chặn gắn một phần chia `.memory/dang-bai/phan/<sha>/phan-NN-tren-MM.bin`, hoặc None khi được gắn.

    Được khi: tên đúng mẫu; `<sha>` là mã băm một tệp của lượt, mà bài của tệp khớp bản chủ đã duyệt; tệp gốc còn đúng mã
    băm đó; MM bằng số phần của tệp gốc; nội dung phần đúng bằng lát cắt tương ứng của gốc; phần ≤ 9,5 MB.
    """
    from ai_office.dang_bai_phan import phan_khop_goc

    m = _CHROME_MAU_PHAN.fullmatch(rel)
    if m is None:
        return "Tên phần không đúng mẫu .memory/dang-bai/phan/<mã băm>/phan-NN-tren-MM.bin nên không được gắn."
    sha, nn, mm = m.group(1), int(m.group(2)), int(m.group(3))
    if not 1 <= nn <= mm:
        return f"Số thứ tự phần NN={nn:02d} phải từ 01 đến MM={mm:02d} nên không được gắn."
    ung_vien = _chrome_tep_trong_luot(luot, sha)
    if not ung_vien:
        return "Phần này không thuộc tệp nào trong lượt hẹn giờ đã duyệt nên không được gắn."
    try:
        if not dich.is_file():
            return "Phần này không còn trên đĩa nên không được gắn."
        if dich.stat().st_size > _CHROME_TEP_TOI_DA:
            return "Phần lớn hơn 9,5 MB nên không được gắn."
    except OSError:
        return "Không đọc được phần để kiểm nên không được gắn."
    ly_do = ""
    for t, muc in ung_vien:
        try:
            goc = (root / t["duong"]).resolve()
            goc.relative_to(root)
        except (OSError, ValueError):
            ly_do = "Tệp gốc của phần nằm ngoài thư mục công ty nên không được gắn."
            continue
        sai = phan_khop_goc(goc, dich, sha, nn, mm)
        if sai:
            ly_do = sai + " Không được gắn."
            continue
        khop, ly_do_duyet = _chrome_ban_duyet(root, muc, now)
        if not khop:
            ly_do = (
                "Phần này thuộc bài không khớp bản chủ đã duyệt (" + ly_do_duyet + ")"
                if ly_do_duyet
                else "Không kiểm được bản chủ đã duyệt của phần này nên không được gắn."
            )
            continue
        return None
    return ly_do or "Phần này không thuộc tệp nào trong lượt hẹn giờ đã duyệt nên không được gắn."


def _chrome_ly_do_cam_ghep(root: Path, luot: dict[str, Any], sha: str, duoi: str, now: datetime | None) -> str | None:
    """Lý do chặn chạy một đoạn ghép (đúng khuôn, mang mã băm `sha`, đuôi `duoi`), hoặc None khi được chạy.

    Được khi `sha` là mã băm một tệp của lượt hẹn giờ, đuôi tệp đó đúng `duoi`, và bài của tệp khớp bản chủ đã duyệt.
    """
    if luot.get("loai") != "hen-gio":
        return "Chủ đang tạm dừng đăng bài nên không được ghép hay gắn tệp nào."
    ung_vien = _chrome_tep_trong_luot(luot, sha)
    if not ung_vien:
        return "Đoạn ghép mang mã băm không thuộc tệp nào trong lượt hẹn giờ đã duyệt nên không được chạy."
    ly_do = ""
    for t, muc in ung_vien:
        if Path(t["duong"]).suffix.lower().lstrip(".") != duoi:
            ly_do = "Đuôi tệp trong đoạn ghép khác đuôi tệp gốc của lượt nên không được chạy."
            continue
        khop, ly_do_duyet = _chrome_ban_duyet(root, muc, now)
        if not khop:
            ly_do = (
                "Đoạn ghép thuộc bài không khớp bản chủ đã duyệt (" + ly_do_duyet + ")"
                if ly_do_duyet
                else "Không kiểm được bản chủ đã duyệt của tệp này nên không được chạy đoạn ghép."
            )
            continue
        return None
    return ly_do


def _chrome_ly_do_cam_tep(
    project_root: Path, luot: dict[str, Any], tool_input: dict[str, Any], now: datetime | None = None
) -> str | None:
    """Lý do chặn một `file_upload`, hoặc None khi đúng một tệp có trong lượt, trong thư mục công ty, đúng mã băm.

    Tệp lớn hơn 9,5 MB không gắn thẳng: gắn từng phần chia trong `.memory/dang-bai/phan/` (`_chrome_ly_do_cam_phan`).
    """
    import hashlib
    from pathlib import PureWindowsPath

    if luot.get("loai") != "hen-gio":
        return "Chủ đang tạm dừng đăng bài nên không được gắn tệp nào."
    if not set(tool_input) <= _CHROME_KHOA_FILE_UPLOAD:
        return "Chỉ được gửi đường dẫn tệp đã duyệt (không gửi nội dung tệp hay khoá lạ)."
    paths = tool_input.get("paths")
    if not isinstance(paths, list) or len(paths) != 1 or not isinstance(paths[0], str) or not paths[0].strip():
        return "file_upload chỉ được gắn đúng một đường dẫn mỗi lần."
    root = Path(project_root).resolve()
    tho = PureWindowsPath(paths[0])
    if not (tho.drive and tho.root):
        return "Đường dẫn tệp phải là đường dẫn đầy đủ có ổ đĩa (ví dụ C:/...)."
    try:
        dich = Path(paths[0]).resolve()
        rel = dich.relative_to(root).as_posix()
    except (OSError, ValueError):
        return "Tệp nằm ngoài thư mục công ty nên không được gắn."
    if rel.lower().startswith(_CHROME_PHAN_TIEN_TO):
        return _chrome_ly_do_cam_phan(root, luot, dich, rel, now)
    entry = None
    muc = None
    for bai in luot["bai"]:
        for t in bai.get("tep") or []:
            if t["duong"] == rel:
                entry, muc = t, bai
    if entry is None or muc is None:
        return "Tệp này không có trong lượt hẹn giờ đã duyệt."
    try:
        if not dich.is_file():
            return "Tệp này không có trong lượt hẹn giờ đã duyệt (tệp không còn trên đĩa)."
        if dich.stat().st_size > _CHROME_TEP_TOI_DA:
            return "Tệp lớn hơn 9,5 MB: gắn bằng các phần mà dang_bai_luot trả về (mục phan)."
        # Chốt an toàn: luôn băm thật tệp trên đĩa, không bao giờ qua bộ nhớ đệm của đường hiển thị web
        # (`bai_tuan.content_hash_hien_thi`).
        h = hashlib.sha256()
        with dich.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    except OSError:
        return "Không đọc được tệp để kiểm mã băm nên không được gắn."
    if h.hexdigest() != entry["sha256"]:
        return "Tệp đã khác bản đã duyệt (mã băm không khớp) nên không được gắn."
    khop, ly_do = _chrome_ban_duyet(root, muc, now)
    if not khop:
        if ly_do:
            return "Tệp này không khớp bản chủ đã duyệt của bài (" + ly_do + ")"
        return "Không kiểm được bản chủ đã duyệt của tệp này nên không được gắn."
    return None


def _chrome_doc_khoa(path: Path, now: datetime) -> dict[str, Any] | None:
    """Khoá còn hạn, hoặc None (không có, hỏng hay quá 15 phút kể từ lần gọi cuối)."""
    from ai_office.bai_tuan import VN_TZ

    try:
        khoa = json.loads(path.read_text(encoding="utf-8"))
        luc = datetime.fromisoformat(str(khoa["luc"]))
        if luc.tzinfo is None:
            luc = luc.replace(tzinfo=VN_TZ)
        if not str(khoa["session_id"]) or now - luc >= timedelta(minutes=_CHROME_KHOA_PHUT):
            return None
        return {"session_id": str(khoa["session_id"]), "vai": str(khoa.get("vai") or ""), "luc": luc}
    except (OSError, ValueError, KeyError, TypeError):
        return None


def handle_chrome_tool(data: dict[str, Any], project_root: Path, now: datetime | None = None) -> dict[str, Any]:
    """PreToolUse của công cụ Claude in Chrome: luôn trả quyết định `allow` hoặc `deny` (lỗi bất ngờ thì `deny`).

    Chỉ vai `dang-bai` được bấm/ghi; ghi cần lượt hẹn giờ đã duyệt; cùng lúc chỉ một đoạn chat dùng Chrome. CEO bấm, gõ
    được khi đang có lệnh của chủ mở quyền Chrome (`lenh_chu`).
    """
    try:
        from ai_office.bai_tuan import VN_TZ
        from ai_office.hooks.cho_chu import chrome_action
        from ai_office.work_flow import chat_of_session

        gio = now if now is not None else datetime.now(VN_TZ)
        if gio.tzinfo is None:
            gio = gio.replace(tzinfo=VN_TZ)
        tool_name = str(data.get("tool_name") or "")
        tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
        sid = str(data.get("session_id") or "").strip()
        root = Path(project_root)
        vai = chat_of_session(root, sid)["vai"]
        action = chrome_action(tool_name, tool_input)
        la = _chrome_buoc_la(tool_name, tool_input)

        if any(ten in _CHROME_CAM_MOI_VAI for ten, _ in la):
            return _chrome_quyet_dinh(
                "deny", "Công cụ này (tải ảnh chụp màn hình hay tạo ảnh GIF) bị chặn với mọi vai; ảnh/video gắn bằng file_upload theo lượt đã duyệt."
            )

        if vai == VAI_CHUAN_BI_BUSINESS and action != "doc":
            ly_do = _chrome_xet_chuan_bi_business(root, gio, la)
            if ly_do:
                return _chrome_quyet_dinh("deny", ly_do)
            return _chrome_quyet_dinh("allow", "Chủ đang cho vai Quảng cáo Facebook chuẩn bị Business")
        if vai == "ceo" and action != "doc":
            ly_do = _chrome_xet_theo_lenh(data, root, la)
            if ly_do:
                return _chrome_quyet_dinh("deny", ly_do)
        elif vai != "dang-bai":
            if action != "doc":
                return _chrome_quyet_dinh("deny", "Chỉ vai Đăng bài được bấm hay nhập trên Chrome; vai khác chỉ được đọc.")
        elif action in ("bam", "ghi") and (ly_do_chung := _chrome_xet_bam_ghi(root, gio, action)):
            return _chrome_quyet_dinh("deny", ly_do_chung)
        elif action == "ghi":
            ly_do, luot = _chrome_xet_ghi(root, gio)
            if ly_do or luot is None:
                return _chrome_quyet_dinh("deny", ly_do or "Không đọc được lượt hẹn giờ.")
            for ten, inp in la:
                if ten == "javascript_tool":
                    from ai_office.chrome_ma_duyet import MA_DA_DUYET, doc_doan_ghep, ma_bam_doan_ma

                    text = inp.get("text")
                    if not isinstance(text, str):
                        return _chrome_quyet_dinh("deny", _CHROME_KHONG_DUYET)
                    if ma_bam_doan_ma(text) not in MA_DA_DUYET:
                        # Ngoài bốn đoạn cố định chỉ còn đoạn ghép đúng khuôn, mang mã băm một tệp của lượt đã duyệt.
                        ghep = doc_doan_ghep(text)
                        if ghep is None:
                            return _chrome_quyet_dinh("deny", _CHROME_KHONG_DUYET)
                        ly_do = _chrome_ly_do_cam_ghep(root, luot, ghep[0], ghep[1], gio)
                        if ly_do:
                            return _chrome_quyet_dinh("deny", ly_do)
                elif ten == "file_upload":
                    ly_do = _chrome_ly_do_cam_tep(root, luot, inp, gio)
                    if ly_do:
                        return _chrome_quyet_dinh("deny", ly_do)

        for url in _chrome_urls_navigate(tool_name, tool_input):
            ly_do = _chrome_navigate_ly_do_cam(url, vai)
            if ly_do:
                return _chrome_quyet_dinh("deny", ly_do)

        khoa_path = root / ".memory" / "khoa-chrome.json"
        giu = _chrome_doc_khoa(khoa_path, gio)
        if giu is not None and giu["session_id"] != sid:
            return _chrome_quyet_dinh(
                "deny", "Một đoạn chat khác đang dùng Chrome; chờ họ xong (khoá tự mở sau 15 phút không dùng)."
            )
        from ai_office import nhieu_cong_ty

        ten_khac = nhieu_cong_ty.cong_ty_dang_dung_chrome(root, gio)
        if ten_khac:
            return _chrome_quyet_dinh(
                "deny", f"Công ty {ten_khac} đang dùng Chrome của máy này; chờ họ xong (khoá tự mở sau 15 phút không dùng)."
            )
        nhieu_cong_ty.ghi_dung_chrome(root, gio)
        khoa_path.parent.mkdir(parents=True, exist_ok=True)
        tmp = khoa_path.with_name(f"{khoa_path.name}.{uuid.uuid4().hex}.tmp")
        try:
            tmp.write_text(json.dumps({"session_id": sid, "vai": vai, "luc": gio.isoformat()}, ensure_ascii=False), encoding="utf-8")
            thay_tep(tmp, khoa_path)
        finally:
            tmp.unlink(missing_ok=True)
        return _chrome_quyet_dinh("allow", "Được dùng Chrome")
    except Exception:  # noqa: BLE001 - a broken gate must close, never open
        return _chrome_quyet_dinh("deny", "Chốt Chrome gặp lỗi nên tạm chặn để an toàn; báo người quản trị nếu lặp lại.")


_DANG_BAI_CONG_CU_GATE = frozenset(
    {"mcp__ai-office-memory__dang_bai_ghi_so", "mcp__ai-office-memory__dang_bai_canh_bao"}
)
# `them_bai_le` (đưa bài lẻ vào Tuần này) là việc của CEO và trưởng phòng; vai Đăng bài chỉ hẹn bài trong lượt.
_DANG_BAI_CAM = frozenset(
    {"Bash", "PowerShell", "WebSearch", "WebFetch", "NotebookEdit", "mcp__ai-office-memory__them_bai_le"}
)
_DANG_BAI_CAM_TIEN_TO = ("mcp__terminal__", "mcp__tta-videoflow__")


# Vai quảng cáo (Task 14): không shell (Bash, PowerShell, mọi công cụ terminal của Claude Desktop), không WebFetch;
# chỉ dùng công cụ `qc_*` của văn phòng.
_VAI_QUANG_CAO = frozenset({"facebook-ads", "tiktok-ads", "google-ads"})
_QUANG_CAO_CAM = frozenset({"Bash", "PowerShell", "WebFetch"})
_QUANG_CAO_CAM_TIEN_TO = (_TERMINAL_TIEN_TO,)


def _la_cong_cu_cam_voi_dang_bai(tool_name: str) -> bool:
    return tool_name in _DANG_BAI_CAM or tool_name.startswith(_DANG_BAI_CAM_TIEN_TO)


def _la_cong_cu_cam_voi_quang_cao(tool_name: str) -> bool:
    return tool_name in _QUANG_CAO_CAM or tool_name.startswith(_QUANG_CAO_CAM_TIEN_TO)


def _la_cong_cu_cam_theo_vai(tool_name: str) -> bool:
    return _la_cong_cu_cam_voi_dang_bai(tool_name) or _la_cong_cu_cam_voi_quang_cao(tool_name)


def _vai_quang_cao_cua_phien(data: dict[str, Any], project_root: Path) -> str | None:
    """Vai của phiên cho hai chốt quảng cáo: `hang_viec.vai_cua_phien` (NFC, viết thường; phiên đang trực là `ceo`),
    để sổ phiên ghi "Facebook-Ads" vẫn bị nhận ra. Không tra được thì None."""
    from ai_office.hang_viec import vai_cua_phien

    return vai_cua_phien(Path(project_root), nfc(str(data.get("session_id") or "")).strip())


def _cam_theo_vai(tool_name: str, data: dict[str, Any], project_root: Path) -> dict[str, Any] | None:
    """Phiên mang vai `dang-bai` hay vai quảng cáo không được dùng công cụ nguy hiểm (đoạn chat vai chạy dưới hồ sơ CEO
    nên `disallowedTools` chỉ là lời khuyên). Vai khác, hay không tra được vai: không ảnh hưởng (None)."""
    try:
        from ai_office.work_flow import chat_of_session

        vai = chat_of_session(Path(project_root), str(data.get("session_id") or "").strip())["vai"]
    except Exception:  # noqa: BLE001
        vai = ""
    if vai == "dang-bai" and _la_cong_cu_cam_voi_dang_bai(tool_name):
        return _chrome_quyet_dinh("deny", "Vai Đăng bài không dùng công cụ này.")
    if _la_cong_cu_cam_voi_quang_cao(tool_name):
        try:
            vai_qc = _vai_quang_cao_cua_phien(data, project_root)
        except Exception:  # noqa: BLE001
            vai_qc = None
        if vai_qc in _VAI_QUANG_CAO:
            return _chrome_quyet_dinh(
                "deny", "Nhân sự quảng cáo không dùng công cụ này; chỉ dùng các công cụ qc_* của văn phòng."
            )
    return None


def handle_dang_bai_ghi_so(data: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """PreToolUse của `dang_bai_ghi_so` và `dang_bai_canh_bao`: chỉ phiên mang vai `dang-bai` được gọi; lỗi thì chặn."""
    try:
        from ai_office.work_flow import chat_of_session

        vai = chat_of_session(Path(project_root), str(data.get("session_id") or "").strip())["vai"]
        if vai != "dang-bai":
            return _chrome_quyet_dinh("deny", "Chỉ vai Đăng bài được ghi sổ đăng bài và cảnh báo fanpage.")
        return _chrome_quyet_dinh("allow", "Vai Đăng bài ghi sổ")
    except Exception:  # noqa: BLE001 - a broken gate must close, never open
        return _chrome_quyet_dinh("deny", "Chốt sổ đăng bài gặp lỗi nên tạm chặn để an toàn.")


QC_DE_NGHI_TOOL = "mcp__ai-office-memory__qc_de_nghi"
# Cùng chốt vai: việc mở rộng và đọc thẳng nền tảng qua máy quảng cáo (21/12/2026).
QC_DE_NGHI_TOOLS = frozenset({QC_DE_NGHI_TOOL, "mcp__ai-office-memory__qc_viec", "mcp__ai-office-memory__qc_doc"})

# ALL1 Chat (connector của claude.ai, tên máy chủ là một mã riêng mỗi nơi cài): ba công cụ nói ra ngoài hay tạo việc tiền.
_ALL1_CHAT_RE = re.compile(r"^mcp__[A-Za-z0-9_.-]+__crm_(inbox_reply|draft_order|social_post_create)$")
_KET_NOI_ALL1_CHAT_RE = re.compile(r"^mcp__([A-Za-z0-9_.-]+)__crm_\w+$")
VAI_TRA_LOI_KHACH = "sale-cskh"


def la_cong_cu_all1_chat(tool_name: Any) -> str | None:
    """Tên việc (`inbox_reply`, `draft_order`, `social_post_create`) nếu đây là công cụ ALL1 Chat có chốt, không thì None."""
    m = _ALL1_CHAT_RE.match(str(tool_name or ""))
    return m.group(1) if m else None


def chan_all1_chat_cong_ty_khac(tool_name: Any, project_root: Path) -> dict[str, Any] | None:
    """Mọi công cụ ALL1 Chat, kể cả chỉ đọc: kết nối gắn với tài khoản Claude nên công ty nào trên máy cũng gọi được. Công ty
    không giữ kết nối thì chặn, không thì đọc khách và số liệu Fanpage của công ty khác. Được dùng thì None."""
    m = _KET_NOI_ALL1_CHAT_RE.match(str(tool_name or ""))
    if m is None:
        return None
    from ai_office.nhieu_cong_ty import chu_ket_noi_all1_chat

    ten = chu_ket_noi_all1_chat(project_root, m.group(1))
    if ten is None:
        return None
    return _chrome_quyet_dinh(
        "deny",
        f"Kết nối ALL1 Chat này là của công ty {ten}, công ty ở thư mục này không dùng được: khách và Fanpage trong đó không phải "
        "của mình. Không chuyển sang mở Trang của công ty kia trên Chrome. Báo chủ: công ty này có ALL1 Chat riêng thì nối thêm "
        f"kết nối đó, rồi người cài đặt ghi mã kết nối vào cau-hinh-may.json (mã đang gọi: {m.group(1)}).",
    )


def handle_all1_chat(data: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """PreToolUse của công cụ ALL1 Chat (10/12/2026, chủ dự án duyệt: AI tự trả lời câu thường).

    - `crm_inbox_reply`: chỉ đoạn chat mang vai Sale & CSKH được gửi tin cho khách.
    - `crm_draft_order` kèm `send_vietqr`: chặn với mọi vai (mã chuyển tiền gửi khách phải qua chủ).
    - `crm_social_post_create`: chặn với mọi vai (Fanpage đăng qua Chrome và sổ duyệt, không qua CRM).
    - Chủ vừa ra lệnh (`lenh_chu`, quyền `nhan_khach`): CEO nhắn khách, tạo đơn và gửi VietQR được.
    Không tra được vai hay lỗi: chặn.
    """
    viec = la_cong_cu_all1_chat(data.get("tool_name"))
    try:
        chan = chan_all1_chat_cong_ty_khac(data.get("tool_name"), Path(project_root))
        if chan is not None:
            return chan
        if viec == "social_post_create":
            return _chrome_quyet_dinh(
                "deny", "Không đăng bài qua ALL1 Chat: bài Fanpage đi qua Tuần này (chủ Đồng ý) và vai Đăng bài."
            )
        from ai_office.lenh_chu import CUA_NHAN_KHACH

        ma_lenh = _lenh_chu_mo(data, Path(project_root), CUA_NHAN_KHACH)
        if ma_lenh:
            return _chrome_quyet_dinh("allow", f"Nhắn khách theo lệnh {ma_lenh} của chủ")
        if viec == "draft_order":
            inp = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
            if inp.get("send_vietqr"):
                return _chrome_quyet_dinh(
                    "deny",
                    "Không tự gửi mã VietQR cho khách: đơn cần chuyển khoản phải đưa lên web cho chủ quyết.",
                )
        from ai_office.work_flow import chat_of_session

        vai = chat_of_session(Path(project_root), str(data.get("session_id") or "").strip())["vai"]
        if vai != VAI_TRA_LOI_KHACH:
            return _chrome_quyet_dinh(
                "deny",
                "Chỉ vai Sale & CSKH được nhắn khách hay tạo đơn qua ALL1 Chat. CEO làm được khi chủ vừa ra lệnh: gọi "
                "ghi_lenh_chu với can_dung=[\"nhan_khach\"].",
            )
        if viec == "inbox_reply":
            # Đang có khách: bước tin-khach đánh thức Sale 1 phút một lần trong 20 phút tới (tin_khach.nhip_phut).
            try:
                from ai_office.bai_tuan import VN_TZ
                from ai_office.tin_khach import ghi_vua_tra_loi

                ghi_vua_tra_loi(Path(project_root), datetime.now(VN_TZ))
            except Exception:  # noqa: BLE001 - ghi nhịp hỏng không được chặn câu trả lời cho khách
                pass
        return _chrome_quyet_dinh("allow", "Vai Sale & CSKH dùng ALL1 Chat")
    except Exception:  # noqa: BLE001 - a broken gate must close, never open
        return _chrome_quyet_dinh("deny", "Chốt ALL1 Chat gặp lỗi nên tạm chặn để an toàn.")


_SKILL_TTA_FLOW = frozenset({"tta-flow", "kallaway-reels-flow"})
# Mọi công cụ của MCP tta-videoflow cần gọi skill tta-flow trước, trừ các công cụ chỉ đọc dưới đây (11/12/2026: tác vụ con
# Sản xuất dựng, ghép, xuất trong app mà chưa từng gọi tta-flow, vì chốt cũ chỉ bắt bước nạp/chạy Flow).
_TTA_TIEN_TO = "mcp__tta-videoflow__"
_TTA_CHI_DOC = frozenset(
    {
        "mcp_rules", "videoflow_version", "flow_status", "flow_get_plan", "flow_downloads_list", "flow_list_templates",
        "project_list", "project_get", "timeline_read", "export_status", "effects_list", "shapes_list", "template_list",
        "media_probe",
    }
)
TEP_DA_GOI_TTA_FLOW = ".memory/da-goi-tta-flow.json"
GIO_NHO_TTA_FLOW = 24
CAU_CAN_TTA_FLOW = (
    "Trước khi dùng ALL1 WorkFlow (nạp, chạy Flow, dựng, ghép, xuất), gọi công cụ Skill với skill \"tta-flow\" để đọc luật của người làm ALL1 "
    "WorkFlow (prompt theo từng công cụ, giọng và miền, lời thoại, thứ tự nạp; reel thì theo mục 0b), rồi gọi lại công "
    "cụ này. Trong việc của văn phòng: bỏ phần chào hỏi và biểu mẫu của skill, câu hỏi ghi vào phiếu; luật công ty "
    "(chạy chỉ khi chủ đã duyệt đúng mã phiếu và trần tín dụng) vẫn thắng."
)


def la_cong_cu_flow_can_skill(tool_name: Any) -> bool:
    ten = str(tool_name or "")
    return ten.startswith(_TTA_TIEN_TO) and ten[len(_TTA_TIEN_TO):] not in _TTA_CHI_DOC


def _ten_skill_goi(tool_input: Any) -> str:
    inp = tool_input if isinstance(tool_input, dict) else {}
    ten = nfc(str(inp.get("skill") or inp.get("command") or "")).strip().lstrip("/")
    return ten.split(":")[-1].strip().lower()


def _may_co_skill_tta_flow(project_root: Path) -> bool:
    return (Path.home() / ".claude" / "skills" / "tta-flow" / "SKILL.md").is_file() or (
        Path(project_root) / ".claude" / "skills" / "tta-flow" / "SKILL.md"
    ).is_file()


def ghi_da_goi_tta_flow(data: dict[str, Any], project_root: Path, now: datetime | None = None) -> None:
    """PreToolUse của công cụ Skill: phiên gọi `tta-flow` (hay `kallaway-reels-flow`) thì ghi lại; không bao giờ chặn."""
    try:
        if _ten_skill_goi(data.get("tool_input")) not in _SKILL_TTA_FLOW:
            return
        sid = str(data.get("session_id") or "").strip()
        if not sid:
            return
        gio = now or datetime.now(timezone.utc)
        p = Path(project_root) / TEP_DA_GOI_TTA_FLOW
        try:
            cu = json.loads(p.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            cu = {}
        moc = gio - timedelta(hours=2 * GIO_NHO_TTA_FLOW)
        giu = {k: v for k, v in (cu.items() if isinstance(cu, dict) else []) if _luc_iso(v) is not None and _luc_iso(v) >= moc}
        giu[sid] = gio.isoformat()
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_name(f"{p.name}.{uuid.uuid4().hex}.tmp")
        try:
            tmp.write_text(json.dumps(giu, ensure_ascii=False), encoding="utf-8")
            thay_tep(tmp, p)
        finally:
            tmp.unlink(missing_ok=True)
    except Exception:  # noqa: BLE001 - ghi sổ hỏng không được chặn việc gọi skill
        pass


def _luc_iso(v: Any) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(v))
    except ValueError:
        return None
    return t if t.tzinfo is not None else t.replace(tzinfo=timezone.utc)


def _da_goi_tta_flow(project_root: Path, sid: str, now: datetime | None = None) -> bool:
    try:
        da = json.loads((Path(project_root) / TEP_DA_GOI_TTA_FLOW).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    luc = _luc_iso(da.get(sid)) if isinstance(da, dict) and sid else None
    gio = now or datetime.now(timezone.utc)
    return luc is not None and gio - luc <= timedelta(hours=GIO_NHO_TTA_FLOW)


_TEP_BANG_CANH_RE = re.compile(r"^bang-canh.*\.(json|md)$", re.IGNORECASE)
CAU_BANG_CANH_CAN_TTA_FLOW = (
    "Bảng cảnh vừa ghi chưa theo luật tta-flow: phiên này chưa gọi skill tta-flow. Gọi công cụ Skill với skill "
    "\"tta-flow\" (video Tạo reel: theo mục 0b và skill kallaway-reels-flow), soát lại tệp bảng cảnh theo luật đó (câu "
    "khoá giọng có miền giống hệt mọi cảnh, giọng gắn cho nhân vật, luật lời thoại; lời đã duyệt thì ghi đề xuất, không tự "
    "sửa) rồi mới nộp. Chỉ đọc luật: bỏ chào hỏi, biểu mẫu, kiểm kết nối của skill."
)


def nhac_bang_canh_can_tta_flow(
    data: dict[str, Any], project_root: Path, tep: Path, now: datetime | None = None
) -> dict[str, Any] | None:
    """PostToolUse của Write/Edit: ghi tệp `bang-canh*.json|md` trong `thanh-pham/` khi phiên chưa gọi tta-flow thì báo
    chặn (tệp đã ghi; AI nhận lời và phải soát lại). Máy chưa cài tta-flow hay lỗi: không báo."""
    try:
        if not _TEP_BANG_CANH_RE.match(tep.name) or "thanh-pham" not in tep.parts:
            return None
        if not _may_co_skill_tta_flow(Path(project_root)):
            return None
        if _da_goi_tta_flow(Path(project_root), str(data.get("session_id") or "").strip(), now):
            return None
        return {
            "decision": "block",
            "reason": CAU_BANG_CANH_CAN_TTA_FLOW,
            "hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": CAU_BANG_CANH_CAN_TTA_FLOW},
        }
    except Exception:  # noqa: BLE001 - chốt hướng dẫn: lỗi thì để đi tiếp
        return None


def handle_flow_can_skill(data: dict[str, Any], project_root: Path, now: datetime | None = None) -> dict[str, Any] | None:
    """PreToolUse của công cụ ghi của ALL1 WorkFlow: phiên chưa gọi skill tta-flow trong 24 giờ qua thì chặn, lời chặn chỉ cách gọi.

    Máy chưa cài skill tta-flow (gói TTA-Flow-Skills) thì không chặn. Đây là chốt hướng dẫn, không phải chốt an toàn:
    lỗi thì để đi tiếp (None), các chốt khác (vai Đăng bài cấm MCP tta-videoflow…) vẫn chạy sau.
    """
    try:
        if not _may_co_skill_tta_flow(Path(project_root)):
            return None
        if _da_goi_tta_flow(Path(project_root), str(data.get("session_id") or "").strip(), now):
            return None
        return _chrome_quyet_dinh("deny", CAU_CAN_TTA_FLOW)
    except Exception:  # noqa: BLE001
        return None


def handle_qc_de_nghi(data: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """PreToolUse của `qc_de_nghi`: chỉ phiên mang đúng vai `tool_input["vai"]` được đề nghị (CEO hay vai khác không đề
    nghị thay). Không tra được vai của phiên, hay lỗi: chặn.

    Giới hạn đã biết: vai của phiên đọc từ `ops/so-phien.md`, tệp mà các đoạn chat sửa được. Một đoạn chat ghi sai sổ
    phiên vẫn có thể mạo vai; chốt này chỉ chặn việc gọi nhầm/gọi thay. Đề nghị vẫn phải qua luật, cấp và chủ duyệt
    (có chữ ký) mới chi tiền."""
    try:
        tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
        vai_xin = str(tool_input.get("vai") or "").strip()
        vai = _vai_quang_cao_cua_phien(data, project_root)
        if not vai:
            return _chrome_quyet_dinh(
                "deny", "Chưa rõ đoạn chat này mang vai nào trong sổ phiên nên không được gửi đề nghị quảng cáo."
            )
        if vai_xin not in _VAI_QUANG_CAO:
            return _chrome_quyet_dinh("deny", "Chỉ nhân sự quảng cáo được gửi đề nghị quảng cáo.")
        if vai != vai_xin:
            return _chrome_quyet_dinh("deny", f"Chỉ vai {vai_xin} được đề nghị cho chính mình.")
        return _chrome_quyet_dinh("allow", "Đúng vai gửi đề nghị quảng cáo")
    except Exception:  # noqa: BLE001 - a broken gate must close, never open
        return _chrome_quyet_dinh("deny", "Chốt đề nghị quảng cáo gặp lỗi nên tạm chặn để an toàn.")


_CONG_CU_PHIEU_TIEN_TO = "mcp__ai-office-memory__"
CAU_SAI_MA_PHIEN = "ma_phien phải là mã phiên của chính đoạn chat này (dòng 'Mã phiên này' do hook in ra)."
_PHIEU_LOI_HOOK = "Chốt công cụ phiếu gặp lỗi nên tạm chặn để an toàn; thử lại, lặp lại thì báo người cài đặt."


def _la_cong_cu_phieu(tool_name: Any) -> bool:
    ten = str(tool_name or "")
    if not ten.startswith(_CONG_CU_PHIEU_TIEN_TO):
        return False
    from ai_office.cong_cu_phieu import CONG_CU_PHIEU

    return ten[len(_CONG_CU_PHIEU_TIEN_TO):] in CONG_CU_PHIEU


def handle_cong_cu_phieu(data: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """PreToolUse của 8 công cụ phiếu: `ma_phien` phải là mã phiên của chính đoạn chat gọi, và phiên đó có vai.

    Công cụ phiếu xác định vai qua `ma_phien` (sổ phiên): đây là chốt chống một đoạn chat mượn mã phiên vai khác.
    Lỗi bất kỳ thì chặn (chốt đóng).
    """
    try:
        from ai_office.cong_cu_phieu import CAU_CHUA_NHAN_VAI
        from ai_office.hang_viec import vai_cua_phien

        tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
        ma_phien = nfc(str(tool_input.get("ma_phien") or "")).strip()
        sid = nfc(str(data.get("session_id") or "")).strip()
        if not sid or ma_phien not in (sid, sanitize_session_id(sid)):
            return _chrome_quyet_dinh("deny", CAU_SAI_MA_PHIEN)
        vai = vai_cua_phien(Path(project_root), ma_phien)
        if vai is None:
            return _chrome_quyet_dinh("deny", CAU_CHUA_NHAN_VAI)
        if data.get("agent_id") and str(tool_input.get("ma_lenh") or "").strip():
            from ai_office.lenh_chu import CAU_CHI_CEO

            return _chrome_quyet_dinh("deny", CAU_CHI_CEO)  # lệnh của chủ chỉ dùng ở lượt chính của CEO
        return _chrome_quyet_dinh("allow", f"Công cụ phiếu của vai {vai}")
    except Exception:  # noqa: BLE001 - a broken gate must close, never open
        return _chrome_quyet_dinh("deny", _PHIEU_LOI_HOOK)


BAT_TAT_VAI_TOOL = "mcp__ai-office-memory__bat_tat_vai"
# `bat_tat_vai` và ba công cụ lệnh của chủ (`ai_office.lenh_chu`): chỉ đoạn chat CEO.
CHI_CEO_TOOLS = frozenset(
    {BAT_TAT_VAI_TOOL}
    | {f"{_CONG_CU_PHIEU_TIEN_TO}{t}" for t in ("ghi_lenh_chu", "lam_theo_lenh", "mo_lai_chrome", "viec_cho_chu", "ghi_loi_chu", "so_loi")}
)


def handle_chi_ceo(data: dict[str, Any], project_root: Path) -> dict[str, Any]:
    """PreToolUse của `CHI_CEO_TOOLS`: chỉ phiên CEO, `ma_phien` phải là của chính phiên đó, và công cụ lệnh của chủ không
    chạy từ tác vụ con. Lỗi bất kỳ thì chặn."""
    try:
        from ai_office import lenh_chu
        from ai_office.doi_hinh import CAU_CHI_CEO, VAI_CEO
        from ai_office.hang_viec import vai_cua_phien

        tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
        ma_phien = nfc(str(tool_input.get("ma_phien") or "")).strip()
        sid = nfc(str(data.get("session_id") or "")).strip()
        if not sid or ma_phien not in (sid, sanitize_session_id(sid)):
            return _chrome_quyet_dinh("deny", CAU_SAI_MA_PHIEN)
        la_doi_hinh = data.get("tool_name") == BAT_TAT_VAI_TOOL
        dung_lenh = not la_doi_hinh or bool(str(tool_input.get("ma_lenh") or "").strip())
        if vai_cua_phien(Path(project_root), ma_phien) != VAI_CEO or (data.get("agent_id") and dung_lenh):
            return _chrome_quyet_dinh("deny", CAU_CHI_CEO if la_doi_hinh else lenh_chu.CAU_CHI_CEO)
        return _chrome_quyet_dinh("allow", "Công cụ của CEO, giới hạn nằm trong công cụ")
    except Exception:  # noqa: BLE001 - a broken gate must close, never open
        return _chrome_quyet_dinh("deny", _PHIEU_LOI_HOOK)


def handle_flow_dung_lua_chon(data: dict[str, Any], project_root: Path) -> dict[str, Any] | None:
    """PreToolUse của `flow_set_plan`, `flow_run_plan`, `flow_redo_scene`: phiếu có nhân vật, sản phẩm chủ chọn trên web
    thì ảnh và giọng sắp nạp phải khớp, và chỉ chạy bản đã nạp theo lựa chọn mới nhất. Phiếu không có lựa chọn: không chặn.

    Chốt hướng dẫn như `handle_flow_can_skill`: lỗi thì để đi tiếp; lời duyệt tín dụng của chủ vẫn là chốt tiền."""
    try:
        from ai_office.thu_vien_video import chot_flow
        from ai_office.work_flow import db_path_for

        tham_so = data.get("tool_input")
        loi = chot_flow(
            Path(project_root),
            db_path_for(project_root),
            ten=str(data.get("tool_name") or "")[len(_TTA_TIEN_TO):],
            sid=str(data.get("session_id") or "").strip(),
            tham_so=tham_so if isinstance(tham_so, dict) else {},
        )
        return _chrome_quyet_dinh("deny", loi) if loi else None
    except Exception:  # noqa: BLE001
        return None


def handle_pre_tool_use(
    data: dict[str, Any],
    project_root: Path,
    state_dir: Path,
    *,
    pixel_url: str,
    core_url: str | None = None,
) -> dict[str, Any] | None:
    tool_name = data.get("tool_name")
    if (
        tool_name in _SHELL_TOOLS
        or tool_name in _LENH_SHELL_KHAC
        or str(tool_name or "").startswith(_TERMINAL_TIEN_TO)
    ):
        chan_ma = handle_chan_ma_chu(data)  # lệnh chạm mã chủ: giữ đúng câu từ chối của chốt mã chủ
        if chan_ma is not None:
            return chan_ma
    try:
        chan_duyet = handle_chan_duyet_ho(data)
    except Exception:  # noqa: BLE001 - lớp chặn cố gắng tối đa; hook Stop vẫn là lớp quyết định
        chan_duyet = None
    if chan_duyet is not None:
        return chan_duyet
    if tool_name == "AskUserQuestion":
        try:
            return handle_ask_user_question_pre_tool(
                data,
                project_root,
                state_dir,
                core_url=core_url,
            )
        except Exception:  # noqa: BLE001 - hook hỏng giữa chừng: đoạn chat của đội vẫn không được đứng ở hộp hỏi
            return luoi_hop_hoi({**data, "hook_event_name": "PreToolUse"}, project_root, core_url=core_url)
    chan_phu = _ceo_phu_bi_chan(data, project_root, state_dir)
    if chan_phu is not None:
        return chan_phu
    if tool_name in TEAM_SESSION_TOOLS:
        try:
            decision = handle_team_session_tool(data, project_root, state_dir)
        except Exception:  # noqa: BLE001 - a broken check must fall back to the app's own prompt
            return None
        if decision is not None:
            try:
                record_team_message_flow(data, project_root)
            except Exception:  # noqa: BLE001 - the flow log must never change the decision
                pass
        return decision
    if isinstance(tool_name, str) and tool_name.startswith("mcp__claude-in-chrome__"):
        return handle_chrome_tool(data, project_root)
    if tool_name in _DANG_BAI_CONG_CU_GATE:
        return handle_dang_bai_ghi_so(data, project_root)
    if la_cong_cu_all1_chat(tool_name):
        return handle_all1_chat(data, project_root)
    if isinstance(tool_name, str) and _KET_NOI_ALL1_CHAT_RE.match(tool_name):
        return chan_all1_chat_cong_ty_khac(tool_name, project_root)  # công cụ chỉ đọc: được dùng thì để app tự quyết
    if tool_name in QC_DE_NGHI_TOOLS:
        return handle_qc_de_nghi(data, project_root)
    if isinstance(tool_name, str) and _la_cong_cu_cam_theo_vai(tool_name):
        cam = _cam_theo_vai(tool_name, data, project_root)
        if cam is not None:
            return cam
    if tool_name == "Skill":
        ghi_da_goi_tta_flow(data, project_root)
    if la_cong_cu_flow_can_skill(tool_name):
        chan_flow = handle_flow_can_skill(data, project_root) or handle_flow_dung_lua_chon(data, project_root)
        if chan_flow is not None:
            return chan_flow
    if tool_name in ("Bash", "PowerShell"):
        chan = handle_chan_ma_chu(data) or handle_chan_quang_cao(data)
        if chan is not None:
            return chan
        try:
            return handle_readonly_shell(data, project_root)
        except Exception:  # noqa: BLE001 - a broken check must fall back to the app's own prompt
            return None
    if tool_name in _LENH_SHELL_KHAC:
        # Monitor: cùng hai chốt chuỗi như Bash/PowerShell; không chạm chuỗi nào thì để ứng dụng tự hỏi.
        return handle_chan_ma_chu(data) or handle_chan_quang_cao(data)
    if isinstance(tool_name, str) and tool_name.startswith(_TERMINAL_TIEN_TO):
        # Terminal của Claude Desktop cũng là shell: cùng hai chốt chuỗi như Bash/PowerShell, cho mọi vai. Không chạm
        # chuỗi nào thì như trước (không quyết, ứng dụng tự hỏi) — không bao giờ tự cho phép.
        return handle_chan_ma_chu(data) or handle_chan_quang_cao(data)
    if _la_cong_cu_phieu(tool_name):
        return handle_cong_cu_phieu(data, project_root)
    if tool_name in CHI_CEO_TOOLS:
        return handle_chi_ceo(data, project_root)
    if tool_name not in ("Agent", "Task"):
        return None

    safe_sid = sanitize_session_id(data.get("session_id"))
    tool_input = data.get("tool_input") if isinstance(data.get("tool_input"), dict) else {}
    raw_target = str(
        tool_input.get("subagent_type")
        or tool_input.get("role")
        or tool_input.get("agent")
        or ""
    ).strip()
    target_role = resolve_role_label(raw_target)[0] if raw_target else ""

    ma_phieu = _extract_ticket_code(
        tool_input.get("ma_phieu"),
        tool_input.get("prompt"),
        tool_input.get("description"),
    )

    saved_role = _get_session_role(state_dir, safe_sid)
    caller_role = (saved_role or {}).get("role_slug", "ceo")

    cross_role_warning: str | None = None
    if caller_role not in ("ceo", "leader") and target_role and target_role != caller_role:
        cross_role_warning = nfc(
            f"Cảnh báo gọi tác vụ sai vai: phiên '{caller_role}' không được tự gọi tác vụ sang vai "
            f"'{target_role}' (chỉ 'ceo' hoặc 'leader' mới điều phối liên vai)."
        )

    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "sinh_tac_vu",
            "session_id": safe_sid,
            "role": caller_role,
            "target_role": target_role,
            "subagent_type": raw_target,
            "ma_phieu": ma_phieu,
            "cross_role_warning": cross_role_warning,
            "model": str(data.get("model") or ""),
        },
    )
    record_subagent_flow(
        data,
        project_root,
        loai="giao_tac_vu",
        role=target_role,
        ma_phieu=ma_phieu or "",
        noi_dung=str(tool_input.get("description") or tool_input.get("prompt") or ""),
    )

    bubble = f"Giao phiếu {ma_phieu}" if ma_phieu else f"Bàn giao -> {target_role or 'agent'}"
    _push_choreography(
        pixel_url,
        _build_choreography_event(
            event_type="handoff_walk",
            from_slug=caller_role,
            to_slug=target_role or None,
            bubble_text=bubble,
            badge_tone="warning" if cross_role_warning else "info",
            payload={
                "ma_phieu": ma_phieu,
                "session_id": safe_sid,
                "subagent_type": raw_target,
            },
        ),
    )

    if cross_role_warning:
        return {
            "hookSpecificOutput": {
                "hookEventName": "PreToolUse",
                "additionalContext": cross_role_warning,
            }
        }
    return None


def handle_subagent_start(
    data: dict[str, Any],
    project_root: Path,
    state_dir: Path,
    *,
    pixel_url: str,
) -> None:
    safe_sid = sanitize_session_id(data.get("session_id"))
    agent_id = str(data.get("agent_id") or "")
    raw_role = str(
        data.get("agent_type") or data.get("subagent_type") or data.get("role") or ""
    ).strip()
    saved_role = _get_session_role(state_dir, safe_sid)
    role_slug = (
        resolve_role_label(raw_role)[0]
        if raw_role
        else (saved_role or {}).get("role_slug", "ceo")
    )
    ma_phieu = _extract_ticket_code(
        data.get("ma_phieu"),
        data.get("task_code"),
        data.get("description"),
    )

    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "subagent_start",
            "session_id": safe_sid,
            "agent_id": agent_id,
            "role": role_slug,
            "ma_phieu": ma_phieu,
            "model": str(data.get("model") or ""),
        },
    )
    _push_choreography(
        pixel_url,
        _build_choreography_event(
            event_type="subagent_active",
            from_slug=role_slug,
            bubble_text=f"Đang xử lý {ma_phieu}" if ma_phieu else f"Bắt đầu tác vụ ({role_slug})",
            badge_tone="info",
            payload={"agent_id": agent_id, "ma_phieu": ma_phieu, "session_id": safe_sid},
        ),
    )


def handle_subagent_stop(
    data: dict[str, Any],
    project_root: Path,
    state_dir: Path,
    *,
    pixel_url: str,
) -> None:
    safe_sid = sanitize_session_id(data.get("session_id"))
    agent_id = str(data.get("agent_id") or "")
    raw_role = str(
        data.get("agent_type") or data.get("subagent_type") or data.get("role") or ""
    ).strip()
    saved_role = _get_session_role(state_dir, safe_sid)
    role_slug = (
        resolve_role_label(raw_role)[0]
        if raw_role
        else (saved_role or {}).get("role_slug", "ceo")
    )
    transcript_path = str(data.get("agent_transcript_path") or data.get("transcript_path") or "")

    _append_session_audit(
        project_root,
        {
            "ts": now_iso(),
            "event": "subagent_stop",
            "session_id": safe_sid,
            "agent_id": agent_id,
            "role": role_slug,
            "transcript_path": transcript_path,
            "model": str(data.get("model") or ""),
        },
    )
    if raw_role:
        record_subagent_flow(data, project_root, loai="xong_tac_vu", role=role_slug)
    _push_choreography(
        pixel_url,
        _build_choreography_event(
            event_type="subagent_idle",
            from_slug=role_slug,
            bubble_text=f"Hoàn tất tác vụ ({role_slug})",
            badge_tone="success",
            payload={"agent_id": agent_id, "session_id": safe_sid},
        ),
    )


def _is_chrome_pre_tool(data: Any) -> bool:
    """PreToolUse của công cụ có chốt luôn-trả-quyết-định: Chrome, hai công cụ sổ/cảnh báo của vai Đăng bài và
    `qc_de_nghi` của vai quảng cáo."""
    if not (isinstance(data, dict) and str(data.get("hook_event_name") or "") == "PreToolUse"):
        return False
    ten = str(data.get("tool_name") or "").lower()
    return (
        ten.startswith("mcp__claude-in-chrome__")
        or ten in _DANG_BAI_CONG_CU_GATE
        or ten == QC_DE_NGHI_TOOL
        or la_cong_cu_all1_chat(data.get("tool_name")) is not None
    )


def _is_phieu_pre_tool(data: Any) -> bool:
    """PreToolUse của 8 công cụ phiếu và `CHI_CEO_TOOLS`: cũng luôn trả quyết định, lỗi thì chặn."""
    if not (isinstance(data, dict) and str(data.get("hook_event_name") or "") == "PreToolUse"):
        return False
    if data.get("tool_name") in CHI_CEO_TOOLS:
        return True
    try:
        return _la_cong_cu_phieu(data.get("tool_name"))
    except Exception:  # noqa: BLE001 - không nhận ra được thì coi như công cụ phiếu: chốt đóng
        return str(data.get("tool_name") or "").startswith(_CONG_CU_PHIEU_TIEN_TO)


_CHROME_LOI_HOOK = "Chốt Chrome gặp lỗi nên tạm chặn để an toàn; báo người quản trị nếu lặp lại."


def process_hook_event(
    data: dict[str, Any],
    project_root: Path,
    *,
    pixel_url: str | None = None,
    core_url: str | None = None,
) -> dict[str, Any] | None:
    """Dispatch any of the 9 Claude Code lifecycle hook events cleanly across platforms.

    A Chrome or ticket-tool PreToolUse always gets a decision: any error on the way (even before dispatch) is `deny`.
    """
    if _is_chrome_pre_tool(data) or _is_phieu_pre_tool(data):
        loi = _PHIEU_LOI_HOOK if _is_phieu_pre_tool(data) else _CHROME_LOI_HOOK
        try:
            return _process_hook_event(data, project_root, pixel_url=pixel_url, core_url=core_url) or _chrome_quyet_dinh(
                "deny", loi
            )
        except Exception:  # noqa: BLE001 - the gate fails closed
            return _chrome_quyet_dinh("deny", loi)
    return _process_hook_event(data, project_root, pixel_url=pixel_url, core_url=core_url)


def _process_hook_event(
    data: dict[str, Any],
    project_root: Path,
    *,
    pixel_url: str | None = None,
    core_url: str | None = None,
) -> dict[str, Any] | None:
    if not isinstance(data, dict):
        return None
    root = Path(project_root).resolve()
    state_dir = root / ".claude" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    resolved_pixel_url = _resolve_pixel_url(pixel_url, root)
    ev = str(data.get("hook_event_name") or "")
    if ev == "UserPromptSubmit":
        from ai_office import luot_theo_con
        from ai_office.bai_tuan import VN_TZ

        if thua := luot_theo_con.chan(data, root):  # lượt thừa sau khi đoạn chat con xong việc (`truc_ban_hook` cũng bỏ qua)
            luot_theo_con.dem(root, datetime.now(VN_TZ))
            return luot_theo_con.tra_loi_chan(thua)

    if ev not in ("Notification", "PermissionRequest", "Elicitation"):
        # The chat moved on, so whatever it waited for in Claude Desktop was answered: drop the web notice.
        from ai_office.desktop_notices import clear_notice

        clear_notice(root / ".memory" / "office_brain.db", str(data.get("session_id") or ""))
    if ev == "Notification":
        handle_notification(data, root)
        return None
    if ev == "Elicitation":
        return handle_elicitation(data, root, core_url=core_url)
    if ev == "SessionStart":
        return handle_session_start(data, root, state_dir)
    if ev == "UserPromptSubmit":
        return handle_user_prompt_submit(data, root, state_dir, pixel_url=resolved_pixel_url)
    if ev == "PreToolUse":
        return handle_pre_tool_use(
            data,
            root,
            state_dir,
            pixel_url=resolved_pixel_url,
            core_url=core_url,
        )
    if ev == "PermissionRequest":
        return handle_permission_request(data, root, core_url=core_url)
    if ev == "PostToolUse":
        return handle_post_tool_use(
            data,
            state_dir,
            project_root=root,
            pixel_url=resolved_pixel_url,
        )
    if ev == "SubagentStart":
        handle_subagent_start(data, root, state_dir, pixel_url=resolved_pixel_url)
        return None
    if ev == "SubagentStop":
        handle_subagent_stop(data, root, state_dir, pixel_url=resolved_pixel_url)
        return None
    if ev == "PreCompact":
        handle_pre_compact(data, root, state_dir)
        return None
    if ev == "PostCompact":
        handle_post_compact(data, state_dir, project_root=root)
        return None
    if ev == "Stop":
        return handle_stop(data, state_dir, project_root=root)
    return None


def main() -> None:
    data: Any = None
    try:
        if hasattr(sys.stdin, "reconfigure"):
            try:
                sys.stdin.reconfigure(encoding="utf-8", errors="replace")
            except Exception:  # noqa: BLE001
                pass
        raw = sys.stdin.read().strip()
        data = json.loads(raw) if raw else {}
        if not isinstance(data, dict):
            sys.exit(0)
        project_root = resolve_project_root(str(data.get("cwd") or ""))
        result = process_hook_event(data, project_root)
        if result:
            # Pure ASCII-escaped JSON (\uXXXX) is 100% lossless in json.loads() / JSON.parse()
            # while never raising UnicodeEncodeError/UnicodeDecodeError on Windows CP1252 pipes.
            sys.stdout.write(json.dumps(result, ensure_ascii=True) + "\n")
            sys.stdout.flush()
    except Exception:  # noqa: BLE001
        if _is_chrome_pre_tool(data) or _is_phieu_pre_tool(data):
            loi = _PHIEU_LOI_HOOK if _is_phieu_pre_tool(data) else _CHROME_LOI_HOOK
            sys.stdout.write(json.dumps(_chrome_quyet_dinh("deny", loi), ensure_ascii=True) + "\n")
            sys.stdout.flush()
    sys.exit(0)


if __name__ == "__main__":
    main()
