"""
Hybrid 24/7 Headless Claude Worker (`ai_office.headless_runner`)
================================================================
Executes scheduled `Lv.5` (or explicitly approved) headless `claude -p` tasks
strictly bound to the host's `active_company` in `workspaces.json`:

- Loads `<registry_dir>/secrets/_runtime.env` then `<registry_dir>/secrets/<slug>.env`
- Unconditionally strips `ANTHROPIC_API_KEY` and `AI_OFFICE_DB` (case-insensitively)
- Requires `CLAUDE_CODE_OAUTH_TOKEN` before spawning `claude` (except `--dry-run`)
- Enforces atomic per-workspace lockfile `<workspace>/.claude/state/worker.lock`
- Enforces `Lv.5` trust gate on `skill_trust_levels` / `trust_ladder` for scheduled runs
- Redacts all loaded secret values + regex credential patterns before writing logs or returning output
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import subprocess
from collections.abc import Callable, Sequence
from pathlib import Path
from typing import Any

from .memory_store import OfficeMemoryStore, now_iso
from .office_ops import OfficeOperationsEngine
from .security import redact_secrets
from .text_vn import nfc
from .workspace_manager import (
    _validate_slug,
    list_registered_companies,
    resolve_registry_dir,
)

HeadlessRunnerFn = Callable[[list[str], dict[str, str], Path, int], dict[str, Any]]

_SCHEDULE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_SCHEDULE_ROLE_SKILL_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}:[a-z0-9][a-z0-9_.-]{0,63}$")
_SAFE_FILENAME_RE = re.compile(r"[^A-Za-z0-9_-]+")

_FORBIDDEN_ENV_KEYS_UPPER: frozenset[str] = frozenset({"ANTHROPIC_API_KEY", "AI_OFFICE_DB"})
_TRIVIAL_NON_SECRET_VALUES: frozenset[str] = frozenset({"0", "1", "true", "false", "yes", "no"})

SCHEDULE_CATALOG: dict[str, tuple[str, str, str]] = {
    "quet-noi-dau-08h": (
        "nghien-cuu",
        "quet-noi-dau",
        "Quét 3 nỗi đau nguyên văn có link nguồn 08:00",
    ),
    "kham-thanh-toan-07h30": (
        "tech",
        "soat-cau-hinh",
        "Soát cấu hình hệ thống, trang bán, VietQR và webhook SePay 07:30",
    ),
    "tong-ket-21h": (
        "ceo",
        "bao-cao-dieu-hanh",
        "Tổng kết điều hành ngày 21:00 cho CEO",
    ),
    "doi-soat-22h": (
        "so-lieu",
        "doi-soat-doanh-thu",
        "Đối soát doanh thu tiền thật VietQR/SePay 22:00",
    ),
    "phan-tich-doi-thu-t2": (
        "nghien-cuu",
        "ho-so-doi-thu",
        "Soi và cập nhật hồ sơ đối thủ đầu tuần Thứ Hai",
    ),
    "do-luong-ads-24h": (
        "facebook-ads",
        "doc-so-quang-cao-facebook",
        "Đọc số quảng cáo Facebook và tỷ lệ xem hết 24h",
    ),
    "dang-bai-da-kenh": (
        "social",
        "goi-dang-da-kenh",
        "Chuẩn bị gói đăng bài đa kênh theo lịch",
    ),
    "bao-cao-roi-cn": (
        "so-lieu",
        "bang-chi-phi-va-hieu-qua",
        "Bảng chi phí và hiệu quả (ROI) nhân sự AI Chủ nhật",
    ),
}


def _validate_timeout_sec(timeout_sec: int) -> int:
    if isinstance(timeout_sec, bool) or not isinstance(timeout_sec, int) or timeout_sec <= 0:
        raise ValueError(f"timeout_sec must be a positive integer, got {timeout_sec!r}")
    return timeout_sec


def _validate_schedule_name(schedule_name: str) -> str:
    if not isinstance(schedule_name, str):
        raise ValueError(f"Invalid schedule_name {schedule_name!r}; expected non-empty string.")
    clean = nfc(schedule_name).strip().lower()
    if (
        not clean
        or "/" in clean
        or "\\" in clean
        or ".." in clean
        or not (_SCHEDULE_SLUG_RE.fullmatch(clean) or _SCHEDULE_ROLE_SKILL_RE.fullmatch(clean))
    ):
        raise ValueError(
            f"Invalid schedule_name {schedule_name!r}; expected lowercase schedule slug or 'role:skill' identifier."
        )
    return clean


def _sanitize_code_for_filename(raw_code: str) -> str:
    cleaned = _SAFE_FILENAME_RE.sub("_", nfc(str(raw_code)).strip()).strip("_.")
    if not cleaned:
        return "task"
    return cleaned[:80]


def _coerce_text(data: str | bytes | None) -> str:
    if data is None:
        return ""
    if isinstance(data, bytes):
        return nfc(data.decode("utf-8", errors="replace"))
    return nfc(data)


def _parse_env_file(path: Path) -> dict[str, str]:
    """Parse `KEY=VALUE` lines from a UTF-8 (optional BOM) `.env` file."""
    if not path.is_file():
        return {}
    secrets: dict[str, str] = {}
    for raw_line in path.read_text(encoding="utf-8-sig").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[7:].strip()
        if "=" not in line:
            continue
        key, val = line.split("=", 1)
        key = key.strip()
        if not key:
            continue
        val = val.strip()
        if len(val) >= 2 and ((val[0] == '"' and val[-1] == '"') or (val[0] == "'" and val[-1] == "'")):
            val = val[1:-1]
        secrets[key] = val
    return secrets


def _get_env_ci(env: dict[str, str], target_key: str) -> str | None:
    target_upper = target_key.upper()
    for key, value in env.items():
        if key.upper() == target_upper:
            return value
    return None


def _pop_env_ci(env: dict[str, str], target_upper: frozenset[str] | set[str]) -> None:
    for key in [k for k in env if k.upper() in target_upper]:
        env.pop(key, None)


def _set_env_ci(env: dict[str, str], key: str, value: str) -> None:
    _pop_env_ci(env, {key.upper()})
    env[key] = value


def _load_secret_env_layers(company_slug: str) -> tuple[dict[str, str], dict[str, str]]:
    clean_slug = _validate_slug(company_slug)
    secrets_dir = (resolve_registry_dir() / "secrets").resolve()
    runtime_path = (secrets_dir / "_runtime.env").resolve()
    company_path = (secrets_dir / f"{clean_slug}.env").resolve()
    if not runtime_path.is_relative_to(secrets_dir) or not company_path.is_relative_to(secrets_dir):
        raise ValueError(f"Secret env path escapes secrets directory for slug {company_slug!r}")
    return _parse_env_file(runtime_path), _parse_env_file(company_path)


def _collect_secret_values(
    runtime_secrets: dict[str, str],
    company_secrets: dict[str, str],
    env: dict[str, str],
) -> list[str]:
    values: set[str] = set()
    oauth_token = nfc(str(env.get("CLAUDE_CODE_OAUTH_TOKEN", ""))).strip()
    if oauth_token:
        values.add(oauth_token)
    for layer in (runtime_secrets, company_secrets):
        for key, raw_val in layer.items():
            val = nfc(raw_val).strip()
            if not val:
                continue
            if key.upper() == "CLAUDE_CODE_OAUTH_TOKEN":
                values.add(val)
                continue
            if len(val) >= 3 and val.lower() not in _TRIVIAL_NON_SECRET_VALUES:
                values.add(val)
    return sorted(values, key=len, reverse=True)


def _redact_text(text: str, secret_values: Sequence[str]) -> str:
    out = nfc(text)
    for secret in secret_values:
        if secret:
            out = out.replace(secret, "[REDACTED]")
    return redact_secrets(out)


def _build_env_and_secrets(company_slug: str, workspace_path: Path | str) -> tuple[dict[str, str], list[str]]:
    clean_slug = _validate_slug(company_slug)
    ws_root = Path(workspace_path).expanduser().resolve()
    runtime_secrets, company_secrets = _load_secret_env_layers(clean_slug)

    env: dict[str, str] = dict(os.environ)
    for key, val in runtime_secrets.items():
        _set_env_ci(env, key, val)
    for key, val in company_secrets.items():
        _set_env_ci(env, key, val)

    # Unconditionally purge ANTHROPIC_API_KEY and AI_OFFICE_DB (case-insensitive on Windows)
    _pop_env_ci(env, _FORBIDDEN_ENV_KEYS_UPPER)

    # Normalize CLAUDE_CODE_OAUTH_TOKEN casing
    oauth_val: str | None = None
    for key in [k for k in env if k.upper() == "CLAUDE_CODE_OAUTH_TOKEN"]:
        oauth_val = env.pop(key)
    if oauth_val is not None:
        env["CLAUDE_CODE_OAUTH_TOKEN"] = oauth_val

    _set_env_ci(env, "AI_OFFICE_ROOT", nfc(str(ws_root)))
    _set_env_ci(env, "PYTHONUTF8", "1")
    _set_env_ci(env, "PYTHONIOENCODING", "utf-8")
    # Dấu hiệu lượt chạy ẩn: hook UserPromptSubmit không bao giờ coi prompt của lượt này là lời duyệt của chủ
    # (prompt có thể chứa chữ do AI viết). Xem `duyet_chat.la_chu_go`.
    _set_env_ci(env, "AI_OFFICE_HEADLESS", "1")

    secret_values = _collect_secret_values(runtime_secrets, company_secrets, env)
    return env, secret_values


def build_headless_claude_env(company_slug: str, workspace_path: Path | str) -> dict[str, str]:
    """
    Build a sanitized child environment for headless `claude -p`:
    - Loads `<registry_dir>/secrets/_runtime.env` then `<registry_dir>/secrets/<company_slug>.env`
    - Unconditionally removes `ANTHROPIC_API_KEY` and `AI_OFFICE_DB` (case-insensitively)
    - Normalizes `CLAUDE_CODE_OAUTH_TOKEN`
    - Sets `AI_OFFICE_ROOT`, `PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`
    - Sets `AI_OFFICE_HEADLESS=1` so the office hook never takes this run's prompt as the owner's approval
    """
    env, _ = _build_env_and_secrets(company_slug, workspace_path)
    return env


def _read_company_slug(ws_root: Path) -> str:
    cfg_path = ws_root / "company.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(f"Missing company.json in workspace: {ws_root}")
    data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    if not isinstance(data, dict):
        raise ValueError(f"Invalid company.json payload in workspace: {ws_root}")
    raw_slug = data.get("slug")
    if not isinstance(raw_slug, str) or not raw_slug.strip():
        raise ValueError(f"Missing company slug in {cfg_path}")
    return _validate_slug(raw_slug)


def _is_company_active(company_slug: str, ws_root: Path | None = None) -> tuple[str, dict[str, Any] | None]:
    registry = list_registered_companies()
    companies = registry.get("companies") or {}
    active_company = registry.get("active_company")
    entry = companies.get(company_slug)
    if not isinstance(entry, dict):
        return "paused", None
    if active_company != company_slug or entry.get("status") != "active":
        return "paused", entry
    raw_ws = entry.get("workspace_path")
    if not isinstance(raw_ws, str) or not raw_ws.strip():
        return "missing_workspace_path", entry
    if ws_root is not None and Path(raw_ws).expanduser().resolve() != ws_root.resolve():
        return "mismatch", entry
    return "active", entry


def _build_task_prompt(company_slug: str, task: dict[str, Any]) -> str:
    lines = [
        f"Thực hiện phiếu công việc [{task['task_code']}] cho doanh nghiệp `{company_slug}`.",
        f"- Tiêu đề: {task['title']}",
    ]
    if task.get("goal_title"):
        lines.append(f"- Mục tiêu: {task['goal_title']}")
    if task.get("skill_name"):
        lines.append(f"- Kỹ năng áp dụng: {task['skill_name']}")
    if task.get("done_criteria"):
        lines.append(f"- Tiêu chí hoàn thành: {task['done_criteria']}")
    if task.get("constraints_text"):
        lines.append(f"- Ràng buộc: {task['constraints_text']}")
    lines.append("Chỉ sử dụng dữ kiện ĐÃ DUYỆT trong workspace, tuân thủ đúng Làn Đỏ và lưu sản phẩm đúng thư mục.")
    return nfc("\n".join(lines))


def _allocate_worker_log_path(ws_root: Path, task_code: str) -> Path:
    log_dir = (ws_root / "nhat-ky" / "worker").resolve()
    log_dir.mkdir(parents=True, exist_ok=True)
    safe_code = _sanitize_code_for_filename(task_code)
    ts = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%S_%fZ")
    candidate = (log_dir / f"{ts}_{safe_code}.log").resolve()
    if not candidate.is_relative_to(log_dir):
        raise ValueError(f"Worker log path escapes nhat-ky/worker/: {candidate}")
    suffix = 1
    while candidate.exists():
        candidate = (log_dir / f"{ts}_{safe_code}_{suffix}.log").resolve()
        suffix += 1
    return candidate


def _write_sanitized_log(log_path: Path, body: str, secret_values: Sequence[str]) -> None:
    sanitized = _redact_text(body, secret_values).replace("\r\n", "\n").replace("\r", "\n")
    log_path.write_bytes(sanitized.encode("utf-8"))


def _parse_runner_result(raw: Any) -> tuple[int, str, str]:
    if isinstance(raw, dict):
        if "exit_code" in raw and raw["exit_code"] is not None:
            exit_code = int(raw["exit_code"])
        elif "returncode" in raw and raw["returncode"] is not None:
            exit_code = int(raw["returncode"])
        else:
            exit_code = 0 if raw.get("ok", True) else 1
        stdout = _coerce_text(raw.get("stdout", ""))
        stderr = _coerce_text(raw.get("stderr", ""))
        return exit_code, stdout, stderr
    if hasattr(raw, "returncode"):
        return (
            int(getattr(raw, "returncode")),
            _coerce_text(getattr(raw, "stdout", "")),
            _coerce_text(getattr(raw, "stderr", "")),
        )
    raise TypeError(f"Unsupported runner return value: {type(raw).__name__}")


def run_headless_task(
    workspace_path: Path | str,
    task_code: str,
    *,
    timeout_sec: int = 600,
    dry_run: bool = False,
    runner: HeadlessRunnerFn | None = None,
) -> dict[str, Any]:
    """
    Execute an `office_tasks` ticket via headless `claude -p --agent <assignee_slug>`.

    Enforces:
    1. Active-company registration check in `workspaces.json`
    2. Task lookup in `<workspace>/.memory/office_brain.db`
    3. Sanitized env with `ANTHROPIC_API_KEY` + `AI_OFFICE_DB` purged & `CLAUDE_CODE_OAUTH_TOKEN` required
    4. Atomic lockfile `<workspace>/.claude/state/worker.lock` released in `finally:`
    5. Secret-redacted UTF-8 NFC logging under `<workspace>/nhat-ky/worker/`
    """
    _validate_timeout_sec(timeout_sec)
    clean_task_code = nfc(str(task_code)).strip()
    if not clean_task_code:
        return {
            "ok": False,
            "skipped": False,
            "error": "task_code must not be empty",
            "task_code": "",
        }

    ws_root = Path(workspace_path).expanduser().resolve()
    try:
        company_slug = _read_company_slug(ws_root)
    except (FileNotFoundError, ValueError, OSError) as exc:
        return {
            "ok": False,
            "skipped": False,
            "error": str(exc),
            "task_code": clean_task_code,
        }

    company_state, _ = _is_company_active(company_slug, ws_root=ws_root)
    if company_state == "paused":
        return {
            "ok": True,
            "skipped": True,
            "reason": "skipped: company paused",
            "company_slug": company_slug,
            "task_code": clean_task_code,
        }
    if company_state == "missing_workspace_path":
        return {
            "ok": False,
            "skipped": False,
            "error": "registered company missing workspace_path",
            "company_slug": company_slug,
            "task_code": clean_task_code,
        }
    if company_state == "mismatch":
        return {
            "ok": False,
            "skipped": False,
            "error": "workspace_path mismatch with registered active company",
            "company_slug": company_slug,
            "task_code": clean_task_code,
        }

    store = OfficeMemoryStore(
        db_path=ws_root / ".memory" / "office_brain.db",
        office_root=ws_root,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        row = store.conn.execute(
            """
            SELECT task_code, goal_title, title, assignee_slug, skill_name,
                   constraints_text, done_criteria, status
            FROM office_tasks
            WHERE task_code = ?
            """,
            (clean_task_code,),
        ).fetchone()
        if row is None:
            return {
                "ok": False,
                "skipped": False,
                "error": f"Task not found: {clean_task_code}",
                "company_slug": company_slug,
                "task_code": clean_task_code,
            }
        raw_assignee = str(row["assignee_slug"] or "").strip()
        role_row = ops._find_roster_row(raw_assignee) if raw_assignee else None
        if role_row is None or int(role_row["active"]) == 0:
            return {
                "ok": False,
                "skipped": False,
                "blocked": True,
                "reason": "role_not_active",
                "company_slug": company_slug,
                "task_code": clean_task_code,
                "agent": raw_assignee,
            }
        assignee_slug = _validate_slug(str(role_row["slug"]))
        task_info: dict[str, Any] = {
            "task_code": str(row["task_code"]),
            "goal_title": str(row["goal_title"] or ""),
            "title": str(row["title"] or ""),
            "assignee_slug": assignee_slug,
            "skill_name": str(row["skill_name"] or "") or None,
            "constraints_text": str(row["constraints_text"] or ""),
            "done_criteria": str(row["done_criteria"] or ""),
            "status": str(row["status"] or ""),
        }
    finally:
        store.close()

    assignee_slug = task_info["assignee_slug"]
    env, secret_values = _build_env_and_secrets(company_slug, ws_root)

    if not dry_run and not str(env.get("CLAUDE_CODE_OAUTH_TOKEN", "")).strip():
        return {
            "ok": False,
            "skipped": False,
            "error": "missing CLAUDE_CODE_OAUTH_TOKEN",
            "company_slug": company_slug,
            "task_code": clean_task_code,
            "agent": assignee_slug,
        }

    lock_path = ws_root / ".claude" / "state" / "worker.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    if lock_path.is_symlink():
        return {
            "ok": False,
            "skipped": False,
            "locked": True,
            "error": "worker lock path is a symlink",
            "lock_path": nfc(str(lock_path)),
            "company_slug": company_slug,
            "task_code": clean_task_code,
            "agent": assignee_slug,
        }

    lock_payload = {
        "pid": os.getpid(),
        "company_slug": company_slug,
        "task_code": clean_task_code,
        "agent": assignee_slug,
        "started_at": now_iso(),
    }
    lock_acquired = False
    try:
        fd = os.open(str(lock_path), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        lock_acquired = True
    except FileExistsError:
        return {
            "ok": False,
            "skipped": False,
            "locked": True,
            "error": "worker lock already held",
            "lock_path": nfc(str(lock_path)),
            "company_slug": company_slug,
            "task_code": clean_task_code,
            "agent": assignee_slug,
        }

    try:
        try:
            lock_fh = os.fdopen(fd, "w", encoding="utf-8")
        except Exception:
            try:
                os.close(fd)
            except OSError:
                pass
            raise
        with lock_fh:
            json.dump(lock_payload, lock_fh, ensure_ascii=False, indent=2)
            lock_fh.write("\n")

        prompt_text = _build_task_prompt(company_slug, task_info)
        cmd = ["claude", "-p", prompt_text, "--agent", assignee_slug]
        log_path = _allocate_worker_log_path(ws_root, clean_task_code)

        if dry_run:
            safe_cmd = [_redact_text(part, secret_values) for part in cmd]
            log_body = (
                f"timestamp: {now_iso()}\n"
                f"mode: dry_run\n"
                f"company_slug: {company_slug}\n"
                f"task_code: {clean_task_code}\n"
                f"agent: {assignee_slug}\n"
                f"cmd: {json.dumps(safe_cmd, ensure_ascii=False)}\n"
            )
            _write_sanitized_log(log_path, log_body, secret_values)
            return {
                "ok": True,
                "skipped": False,
                "dry_run": True,
                "company_slug": company_slug,
                "task_code": clean_task_code,
                "agent": assignee_slug,
                "cmd": safe_cmd,
                "exit_code": 0,
                "log_path": nfc(str(log_path)),
                "stdout_tail": "",
            }

        error_msg: str | None = None
        try:
            if runner is not None:
                raw_res = runner(cmd, env, ws_root, timeout_sec)
                exit_code, stdout, stderr = _parse_runner_result(raw_res)
            else:
                claude_bin = shutil.which("claude", path=_get_env_ci(env, "PATH"))
                if claude_bin is None:
                    exit_code = 127
                    stdout = ""
                    stderr = "claude executable not found on PATH"
                    error_msg = stderr
                else:
                    try:
                        proc = subprocess.run(
                            [claude_bin, *cmd[1:]],
                            env=env,
                            cwd=str(ws_root),
                            timeout=timeout_sec,
                            capture_output=True,
                            text=True,
                            encoding="utf-8",
                            errors="replace",
                            check=False,
                        )
                        exit_code = int(proc.returncode)
                        stdout = _coerce_text(proc.stdout)
                        stderr = _coerce_text(proc.stderr)
                    except FileNotFoundError:
                        exit_code = 127
                        stdout = ""
                        stderr = "claude executable not found on PATH"
                        error_msg = stderr
        except subprocess.TimeoutExpired as exc:
            exit_code = 124
            stdout = _coerce_text(exc.stdout)
            raw_err = _coerce_text(exc.stderr).strip()
            timeout_msg = f"Headless task {clean_task_code!r} timed out after {timeout_sec}s."
            stderr = f"{raw_err}\n{timeout_msg}".strip() if raw_err else timeout_msg
            error_msg = timeout_msg

        redacted_stdout = _redact_text(stdout, secret_values)
        redacted_stderr = _redact_text(stderr, secret_values)
        log_body = (
            f"timestamp: {now_iso()}\n"
            f"mode: execute\n"
            f"company_slug: {company_slug}\n"
            f"task_code: {clean_task_code}\n"
            f"agent: {assignee_slug}\n"
            f"exit_code: {exit_code}\n"
            f"--- STDOUT ---\n{redacted_stdout}\n"
            f"--- STDERR ---\n{redacted_stderr}\n"
        )
        _write_sanitized_log(log_path, log_body, secret_values)

        result: dict[str, Any] = {
            "ok": exit_code == 0,
            "skipped": False,
            "dry_run": False,
            "company_slug": company_slug,
            "task_code": clean_task_code,
            "agent": assignee_slug,
            "exit_code": exit_code,
            "log_path": nfc(str(log_path)),
            "stdout_tail": redacted_stdout[-2000:],
        }
        if error_msg:
            result["error"] = _redact_text(error_msg, secret_values)
        return result
    finally:
        if lock_acquired:
            try:
                lock_path.unlink(missing_ok=True)
            except OSError:
                pass


def _resolve_schedule_target(
    ops: OfficeOperationsEngine,
    clean_schedule: str,
) -> tuple[str, str | None, str]:
    if clean_schedule in SCHEDULE_CATALOG:
        return SCHEDULE_CATALOG[clean_schedule]

    if ":" in clean_schedule:
        raw_role, raw_skill = clean_schedule.split(":", 1)
        role_slug = _validate_slug(raw_role)
        skill_name = raw_skill.strip()
        return role_slug, skill_name, f"Lịch tự chạy [{clean_schedule}] ({role_slug}:{skill_name})"

    if ops._find_roster_row(clean_schedule) is not None:
        return clean_schedule, None, f"Lịch tự chạy [{clean_schedule}]"

    raise ValueError(
        f"Unknown schedule_name {clean_schedule!r}; use a catalog schedule "
        f"({', '.join(sorted(SCHEDULE_CATALOG))}) or 'role:skill' format."
    )


def _read_effective_trust_level(
    ops: OfficeOperationsEngine,
    resolved_role: str,
    skill_name: str | None,
) -> int:
    if skill_name:
        s_row = ops.conn.execute(
            "SELECT trust_level FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?",
            (resolved_role, nfc(skill_name).strip()),
        ).fetchone()
        if s_row is not None:
            return int(s_row["trust_level"])
        if ops.roster_preset != "legacy_9_elite":
            return 1
        has_any_skill_row = ops.conn.execute(
            "SELECT 1 FROM skill_trust_levels WHERE agent_slug = ? LIMIT 1",
            (resolved_role,),
        ).fetchone()
        if has_any_skill_row is not None:
            return 1

    r_row = ops.conn.execute(
        "SELECT trust_level FROM trust_ladder WHERE agent_slug = ?",
        (resolved_role,),
    ).fetchone()
    return int(r_row["trust_level"]) if r_row is not None else 1


def _ensure_scheduled_task(
    ops: OfficeOperationsEngine,
    *,
    schedule_name: str,
    resolved_role: str,
    skill_name: str | None,
    task_title: str,
) -> str:
    date_tag = dt.date.today().strftime("%y%m%d")
    safe_sched = _sanitize_code_for_filename(schedule_name)[:32]
    base_code = f"SCH-{date_tag}-{safe_sched}"
    expected_goal_title = nfc(f"Lịch tự chạy 24/7: {schedule_name}")

    existing = ops.conn.execute(
        """
        SELECT task_code
        FROM office_tasks
        WHERE goal_title = ?
          AND assignee_slug = ?
          AND status IN ('not_started', 'in_progress')
        ORDER BY id DESC
        LIMIT 1
        """,
        (expected_goal_title, resolved_role),
    ).fetchone()
    if existing is not None:
        return str(existing["task_code"])

    candidate_code = base_code
    seq = 2
    while ops.conn.execute(
        "SELECT 1 FROM office_tasks WHERE task_code = ?",
        (candidate_code,),
    ).fetchone():
        candidate_code = f"{base_code}-{seq}"
        seq += 1

    delegator = "chief-of-staff" if ops.roster_preset == "legacy_9_elite" else "ceo"
    if resolved_role == delegator:
        now = now_iso()
        ops.conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                deadline_str, budget_vnd, constraints_text, done_criteria,
                ticket_type, parent_task_code, skill_name, requires_ops_handoff,
                handoff_note, campaign_shared_brief_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 'in_progress', 0, 'standard_work',
                      'today', 0, '', 'Hoàn tất đúng định dạng lịch tự chạy',
                      'le', NULL, ?, 0, '', NULL, ?, ?)
            """,
            (
                candidate_code,
                nfc(f"Lịch tự chạy 24/7: {schedule_name}"),
                nfc(task_title),
                resolved_role,
                "ceo",
                "scheduler",
                0,
                nfc(skill_name).strip() if skill_name else None,
                now,
                now,
            ),
        )
        ops.conn.commit()
        ops._sync_tasks_markdown()
        return candidate_code

    created = ops.create_delegated_task(
        task_code=candidate_code,
        goal_title=f"Lịch tự chạy 24/7: {schedule_name}",
        title=task_title,
        assignee_slug=resolved_role,
        delegated_by=delegator,
        action_type="standard_work",
        deadline_str="today",
        done_criteria="Hoàn tất đúng định dạng lịch tự chạy",
        ticket_type="le",
        skill_name=skill_name,
    )
    return str(created["task_code"])


def run_scheduled_agent(
    company_slug: str,
    schedule_name: str,
    *,
    allow_below_lv5: bool = False,
    dry_run: bool = False,
    timeout_sec: int = 600,
    runner: HeadlessRunnerFn | None = None,
) -> dict[str, Any]:
    """
    Run a scheduled headless agent for `company_slug`:
    1. Immediately skips (`ok: True, skipped: True`) if company is paused or not `active_company`
    2. Verifies target role is active and at `Lv.5` (`skill_trust_levels` / `trust_ladder`),
       blocking cleanly unless `allow_below_lv5=True`
    3. Selects/creates today's scheduled ticket in `office_tasks` and delegates to `run_headless_task`
    """
    _validate_timeout_sec(timeout_sec)
    clean_slug = _validate_slug(company_slug)
    clean_schedule = _validate_schedule_name(schedule_name)

    company_state, entry = _is_company_active(clean_slug)
    if company_state == "paused" or entry is None:
        return {
            "ok": True,
            "skipped": True,
            "reason": "skipped: company paused",
            "company_slug": clean_slug,
            "schedule_name": clean_schedule,
        }
    if company_state == "missing_workspace_path":
        return {
            "ok": False,
            "skipped": False,
            "error": "registered company missing workspace_path",
            "company_slug": clean_slug,
            "schedule_name": clean_schedule,
        }
    if company_state != "active":
        return {
            "ok": False,
            "skipped": False,
            "error": "workspace_path mismatch with registered active company",
            "company_slug": clean_slug,
            "schedule_name": clean_schedule,
        }

    raw_ws = entry.get("workspace_path")
    ws_root = Path(str(raw_ws)).expanduser().resolve()
    if not ws_root.is_dir():
        return {
            "ok": False,
            "skipped": False,
            "error": f"Workspace directory missing for {clean_slug!r}: {ws_root}",
            "company_slug": clean_slug,
            "schedule_name": clean_schedule,
        }

    store = OfficeMemoryStore(
        db_path=ws_root / ".memory" / "office_brain.db",
        office_root=ws_root,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        mapped_role, mapped_skill, task_title = _resolve_schedule_target(ops, clean_schedule)
        role_row = ops._find_roster_row(mapped_role)
        if role_row is None or int(role_row["active"]) == 0:
            return {
                "ok": False,
                "skipped": False,
                "blocked": True,
                "reason": "role_not_active",
                "error": f"Role '{mapped_role}' is not active in workspace roster",
                "company_slug": clean_slug,
                "agent_slug": mapped_role,
                "schedule_name": clean_schedule,
            }

        resolved_role = str(role_row["slug"])
        current_level = _read_effective_trust_level(ops, resolved_role, mapped_skill)
        if current_level < 5 and not allow_below_lv5:
            return {
                "ok": False,
                "skipped": False,
                "blocked": True,
                "reason": "trust_level_below_lv5",
                "current_level": current_level,
                "required_level": 5,
                "company_slug": clean_slug,
                "agent_slug": resolved_role,
                "skill_name": mapped_skill,
                "schedule_name": clean_schedule,
            }

        task_code = _ensure_scheduled_task(
            ops,
            schedule_name=clean_schedule,
            resolved_role=resolved_role,
            skill_name=mapped_skill,
            task_title=task_title,
        )
    finally:
        store.close()

    res = run_headless_task(
        ws_root,
        task_code,
        timeout_sec=timeout_sec,
        dry_run=dry_run,
        runner=runner,
    )
    return {
        **res,
        "schedule_name": clean_schedule,
        "skill_name": mapped_skill,
        "trust_level": current_level,
        "allow_below_lv5": bool(allow_below_lv5),
    }
