"""
Per-Company Isolated Workspace & External Secrets Manager (`ai_office.workspace_manager`)
=========================================================================================
Separates the immutable VanPhongAI Engine from per-company workspaces (`AI_OFFICE_ROOT`)
registered under `~/.ai-office/workspaces.json` (`%USERPROFILE%\\.ai-office` on Windows; installs made
before VPS-07 keep `%LOCALAPPDATA%\\ai-office`), while keeping secrets strictly outside the workspace directory under `secrets/<slug>.env`.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import re
import shutil
import sqlite3
import sys
import threading
from pathlib import Path
from typing import Any

from .roster_catalog import CORE_ROLE_SLUGS, resolve_canonical_slug
from .text_vn import nfc
from .thay_tep import kien_tri, thay_tep
from .version import ENGINE_VERSION

# Format version of company.json and backup bundles. Not the engine version:
# the installed build number is ENGINE_VERSION (from the engine pyproject.toml).
SCHEMA_VERSION = "5.0.0"

_TEXT_TEMPLATE_SUFFIXES: frozenset[str] = frozenset({".md", ".txt", ".json", ".yaml", ".yml", ".sh", ".ps1", ".cmd"})

WORKSPACE_SUBDIRS: tuple[str, ...] = (
    "wiki",
    "ops",
    "tasks",
    "thanh-pham",
    "campaigns",
    "dau-vao",
    "ban-giao",
    "quyet-dinh",
    "de-xuat",
    "nhat-ky",
    "luu-tru/khuon-goc",
    ".claude/agents",
    ".claude/skills",
    ".claude/state",
)

_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def _validate_slug(slug: str) -> str:
    clean = nfc(slug).strip()
    if not _SLUG_RE.fullmatch(clean):
        raise ValueError(f"Invalid company slug {slug!r}; expected lowercase ASCII kebab/snake identifier.")
    return clean


def _user_environment_value(name: str) -> str:
    """The user-level Windows environment variable as stored now (HKCU\\Environment), not the process's copy."""
    if os.name != "nt":
        return ""
    try:
        import winreg

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as key:
            value, _kind = winreg.QueryValueEx(key, name)
        return str(value or "").strip()
    except OSError:
        return ""


def _is_stale_appdata_home(home: Path) -> bool:
    r"""VPS-07, Python side (same rule as `$laChoCu` in deploy/windows-vps/_common.ps1).

    Claude Desktop keeps the environment it started with. Installs before 5.1.2 set `AI_OFFICE_HOME` to
    `%USERPROFILE%\AppData\Local\ai-office`; after a reinstall moved the home to `~\.ai-office`, the app still hands
    the old value to hooks and MCP servers, and a folder created there (`secrets\`, 2026-12-07) lands in the app's
    private LocalCache where tasks and services never see it. The old value is dropped only when it is exactly that
    folder, no install lives there, and the user's stored variable says something else.
    """
    profile = os.environ.get("USERPROFILE", "").strip()
    if not profile:
        return False  # a bare environment (hooks, tests) cannot hold the old per-profile default
    old = Path(profile) / "AppData" / "Local" / "ai-office"
    if os.path.normcase(str(home)) != os.path.normcase(str(old)):
        return False
    if (home / "workspaces.json").is_file() or _venv_python(home).is_file():
        return False  # a real install from before VPS-07 still lives there
    stored = _user_environment_value("AI_OFFICE_HOME")
    return os.path.normcase(stored) != os.path.normcase(str(home))


def _env_ai_office_home() -> Path | None:
    raw = os.environ.get("AI_OFFICE_HOME", "").strip()
    if not raw:
        return None
    home = Path(raw).expanduser()
    if os.name == "nt" and _is_stale_appdata_home(home):
        return None
    return home


def resolve_registry_dir() -> Path:
    """Resolve the host-level AI Office registry directory outside any company workspace."""
    env_home = _env_ai_office_home()
    if env_home is not None:
        return env_home
    if os.name == "nt":
        # VPS-07: Claude Desktop (MSIX) virtualises AppData for its child processes, so a folder first created
        # under %LOCALAPPDATA% from a Claude chat lands in the app's private LocalCache, where scheduled tasks
        # and services never see it. The profile root is not virtualised: new installs live in ~/.ai-office.
        legacy = _legacy_windows_home()
        if legacy is not None:
            return legacy
        return _windows_profile() / ".ai-office"
    return Path.home() / ".ai-office"


def _windows_profile() -> Path:
    profile = os.environ.get("USERPROFILE", "").strip()
    return Path(profile) if profile else Path.home()


def _legacy_windows_home() -> Path | None:
    """Return the pre-VPS-07 home `%LOCALAPPDATA%\\ai-office` only when an install already lives there."""
    bases: list[Path] = [_windows_profile() / "AppData" / "Local"]
    local_app_data = os.environ.get("LOCALAPPDATA", "").strip()
    if local_app_data and not _MSIX_LOCALCACHE_RE.search(local_app_data):
        bases.append(Path(local_app_data))
    for base in bases:
        home = base / "ai-office"
        if (home / "workspaces.json").is_file() or _venv_python(home).is_file():
            return home
    return None


def get_company_secret_env_path(slug: str) -> Path:
    """Return `<registry_dir>/secrets/<slug>.env`, strictly outside the company workspace."""
    clean_slug = _validate_slug(slug)
    secrets_dir = resolve_registry_dir() / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    return secrets_dir / f"{clean_slug}.env"


def get_runtime_secret_env_path() -> Path:
    """Return `<registry_dir>/secrets/_runtime.env` for host-level OAuth/runtime tokens."""
    secrets_dir = resolve_registry_dir() / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    return secrets_dir / "_runtime.env"


def _unescape_env_quoted(val: str) -> str:
    out: list[str] = []
    i = 0
    n = len(val)
    while i < n:
        ch = val[i]
        if ch == "\\" and i + 1 < n and val[i + 1] in ('"', "\\", "n", "r"):
            nxt = val[i + 1]
            if nxt == "n":
                out.append("\n")
            elif nxt == "r":
                out.append("\r")
            else:
                out.append(nxt)
            i += 2
            continue
        out.append(ch)
        i += 1
    return "".join(out)


def _escape_env_quoted(val: str) -> str:
    return str(val).replace("\\", "\\\\").replace('"', '\\"').replace("\r", "").replace("\n", "\\n")


def load_company_secrets(slug: str) -> dict[str, str]:
    """Parse `KEY=VALUE` lines from `<registry_dir>/secrets/<slug>.env`, ignoring blanks and `#` comments."""
    secret_path = get_company_secret_env_path(slug)
    if not secret_path.exists():
        return {}
    secrets: dict[str, str] = {}
    for raw_line in secret_path.read_text(encoding="utf-8-sig").splitlines():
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
        if len(val) >= 2 and val[0] == '"' and val[-1] == '"':
            val = _unescape_env_quoted(val[1:-1])
        elif len(val) >= 2 and val[0] == "'" and val[-1] == "'":
            val = val[1:-1]
        secrets[key] = val
    return secrets


def write_company_secrets(slug: str, secrets: dict[str, str]) -> Path:
    """
    Atomically write `<registry_dir>/secrets/<slug>.env` with `0o600` permissions (no `0644` window on POSIX)
    and escaped double-quoted values.
    """
    secret_path = get_company_secret_env_path(slug)
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    if os.name != "nt":
        try:
            os.chmod(secret_path.parent, 0o700)
        except OSError:
            pass

    lines = [f"# External secrets for {slug} (stored strictly outside workspace)"]
    for key in sorted(secrets):
        clean_k = str(key).strip()
        if not clean_k:
            continue
        lines.append(f'{clean_k}="{_escape_env_quoted(str(secrets[key]))}"')
    payload = ("\n".join(lines) + "\n").encode("utf-8")

    tmp_path = secret_path.with_name(f"{secret_path.name}.{os.getpid()}.tmp")
    fd = os.open(str(tmp_path), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    try:
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
        if os.name != "nt":
            try:
                os.chmod(tmp_path, 0o600)
            except OSError:
                pass
        thay_tep(tmp_path, secret_path)
    finally:
        if tmp_path.exists():
            try:
                tmp_path.unlink()
            except OSError:
                pass
    return secret_path


def _registry_file_path() -> Path:
    return resolve_registry_dir() / "workspaces.json"


def _write_text_nfc(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = nfc(content).replace("\r\n", "\n").replace("\r", "\n")
    path.write_bytes(normalized.encode("utf-8"))


def _assert_contained(path: Path, root: Path, label: str) -> Path:
    resolved = path.resolve()
    resolved_root = root.resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{label} path escapes allowed root: {resolved} not inside {resolved_root}")
    return resolved


def _read_normalized_template_bytes(src: Path) -> bytes:
    raw = src.read_bytes()
    if src.suffix.lower() in _TEXT_TEMPLATE_SUFFIXES:
        if raw.startswith(b"\xef\xbb\xbf"):
            raw = raw[3:]
        text = nfc(raw.decode("utf-8")).replace("\r\n", "\n").replace("\r", "\n")
        return text.encode("utf-8")
    return raw


def _copy_template_file_if_missing(
    src: Path,
    dst: Path,
    *,
    templates_root: Path | None = None,
    ws_root: Path | None = None,
) -> bool:
    """Copy a template file into `dst` only if `dst` does not exist yet (preserving user edits)."""
    if templates_root is not None:
        _assert_contained(src, templates_root, "Template source")
    if ws_root is not None:
        _assert_contained(dst, ws_root, "Workspace destination")
    if dst.exists() or not src.is_file():
        return False
    dst.parent.mkdir(parents=True, exist_ok=True)
    if src.suffix.lower() in _TEXT_TEMPLATE_SUFFIXES:
        dst.write_bytes(_read_normalized_template_bytes(src))
    else:
        shutil.copy2(src, dst)
    return True


def _sync_template_with_baseline(
    src: Path,
    dst: Path,
    baseline: Path,
    *,
    templates_root: Path,
    ws_root: Path,
) -> tuple[bool, bool]:
    """Copy `src` to `dst` if missing; snapshot `baseline` only if copied or `dst` matches `src`."""
    _assert_contained(src, templates_root, "Template source")
    _assert_contained(dst, ws_root, "Workspace destination")
    _assert_contained(baseline, ws_root, "Workspace baseline")
    if not src.is_file():
        return False, False

    copied_dst = _copy_template_file_if_missing(
        src, dst, templates_root=templates_root, ws_root=ws_root
    )
    if not copied_dst:
        try:
            matches_src = dst.is_file() and dst.read_bytes() == _read_normalized_template_bytes(src)
        except OSError:
            matches_src = False
        if not matches_src:
            return False, False

    copied_baseline = _copy_template_file_if_missing(
        src, baseline, templates_root=templates_root, ws_root=ws_root
    )
    return copied_dst, copied_baseline


def _copy_skill_dir_if_missing(
    src_dir: Path,
    dst_dir: Path,
    baseline_dir: Path,
    *,
    templates_root: Path,
    ws_root: Path,
) -> tuple[bool, int]:
    """Copy all files in a skill folder to `dst_dir` (if missing) and snapshot matching baselines."""
    _assert_contained(src_dir, templates_root, "Skill template dir")
    _assert_contained(dst_dir, ws_root, "Workspace skill dir")
    _assert_contained(baseline_dir, ws_root, "Workspace skill baseline dir")
    copied_any = False
    baseline_written = 0
    for src_file in sorted(p for p in src_dir.rglob("*") if p.is_file()):
        rel = src_file.relative_to(src_dir)
        copied_dst, copied_baseline = _sync_template_with_baseline(
            src_file,
            dst_dir / rel,
            baseline_dir / rel,
            templates_root=templates_root,
            ws_root=ws_root,
        )
        if copied_dst:
            copied_any = True
        if copied_baseline:
            baseline_written += 1
    return copied_any, baseline_written


def sync_role_files_to_workspace(
    workspace_path: Path,
    engine_root: Path,
    active_slugs: list[str],
    *,
    copy_constitution: bool = True,
    copy_wiki_if_missing: bool = True,
    copy_forms_if_missing: bool = True,
    copy_external_registry_if_missing: bool = False,
    copy_ops_ledgers_if_missing: bool = True,
    copy_campaigns_if_missing: bool = True,
    copy_operator_guide_if_missing: bool = True,
) -> dict[str, Any]:
    """Selectively install constitution, wiki/forms, ops/campaigns ledgers, active role agents,
    core/module/lifecycle skills, and `khuon-goc` baselines.

    Never overwrites existing customized files in the workspace. When `(engine_root / "templates")`
    does not exist or `workspace_path` points to `engine_root`, returns a clean skipped result.
    """
    ws_root = Path(workspace_path).expanduser().resolve()
    eng_root = Path(engine_root).expanduser().resolve()

    seen: set[str] = set()
    normalized_slugs: list[str] = []
    for raw_slug in active_slugs:
        clean = resolve_canonical_slug(str(raw_slug))
        if not _SLUG_RE.fullmatch(clean):
            raise ValueError(
                f"Invalid role slug {raw_slug!r}; expected lowercase ASCII kebab/snake identifier."
            )
        if clean not in seen:
            seen.add(clean)
            normalized_slugs.append(clean)

    if ws_root == eng_root:
        return {
            "ok": True,
            "skipped": True,
            "reason": "workspace_is_engine_root",
            "copied_agents": [],
            "copied_skills": [],
            "baseline_files": 0,
        }

    templates_root = eng_root / "templates"
    if not templates_root.is_dir():
        return {
            "ok": True,
            "skipped": True,
            "reason": "no_templates_dir",
            "copied_agents": [],
            "copied_skills": [],
            "baseline_files": 0,
        }
    templates_resolved = templates_root.resolve()

    baseline_root = ws_root / "luu-tru" / "khuon-goc"
    copied_agents: list[str] = []
    copied_skills: list[str] = []
    copied_lifecycle_skills: list[str] = []
    copied_danh_muc: list[str] = []
    copied_wiki: list[str] = []
    copied_forms: list[str] = []
    copied_ops: list[str] = []
    copied_campaigns: list[str] = []
    constitution_copied = False
    kho_skill_copied = False
    operator_guide_copied = False
    baseline_files = 0

    # 1. Constitution: templates/LUAT-CHUNG.md -> <ws>/CLAUDE.md + baseline snapshot
    luat_chung = templates_resolved / "LUAT-CHUNG.md"
    if copy_constitution and luat_chung.is_file():
        copied, b_written = _sync_template_with_baseline(
            luat_chung,
            ws_root / "CLAUDE.md",
            baseline_root / "CLAUDE.md",
            templates_root=templates_resolved,
            ws_root=ws_root,
        )
        if copied:
            constitution_copied = True
        if b_written:
            baseline_files += 1

    # 2. Canonical Wiki pages (missing only)
    wiki_src_dir = templates_resolved / "wiki"
    if copy_wiki_if_missing and wiki_src_dir.is_dir():
        for wiki_src in sorted(wiki_src_dir.glob("*.md")):
            if _copy_template_file_if_missing(
                wiki_src,
                ws_root / "wiki" / wiki_src.name,
                templates_root=templates_resolved,
                ws_root=ws_root,
            ):
                copied_wiki.append(wiki_src.name)

    # 3. Operational forms (missing only) + baseline, so a later upgrade can replace the ones nobody edited
    forms_src_dir = templates_resolved / "forms"
    if copy_forms_if_missing and forms_src_dir.is_dir():
        for form_src in sorted(forms_src_dir.glob("*.md")):
            copied, b_written = _sync_template_with_baseline(
                form_src,
                ws_root / "forms" / form_src.name,
                baseline_root / "forms" / form_src.name,
                templates_root=templates_resolved,
                ws_root=ws_root,
            )
            if copied:
                copied_forms.append(form_src.name)
            if b_written:
                baseline_files += 1

    # 4. External vetted skill registry: templates/kho-skill-ngoai.md -> <ws>/ops/kho-skill-ngoai.md
    kho_src = templates_resolved / "kho-skill-ngoai.md"
    if copy_external_registry_if_missing and kho_src.is_file():
        copied, b_written = _sync_template_with_baseline(
            kho_src,
            ws_root / "ops" / "kho-skill-ngoai.md",
            baseline_root / "ops" / "kho-skill-ngoai.md",
            templates_root=templates_resolved,
            ws_root=ws_root,
        )
        if copied:
            kho_skill_copied = True
        if b_written:
            baseline_files += 1

    # 4b. Operational memory ledgers: templates/ops/** -> <ws>/ops/** (strictly if missing)
    ops_src_dir = templates_resolved / "ops"
    if copy_ops_ledgers_if_missing and ops_src_dir.is_dir():
        for ops_src in sorted(p for p in ops_src_dir.rglob("*") if p.is_file()):
            rel_ops = ops_src.relative_to(ops_src_dir)
            if _copy_template_file_if_missing(
                ops_src,
                ws_root / "ops" / rel_ops,
                templates_root=templates_resolved,
                ws_root=ws_root,
            ):
                copied_ops.append(rel_ops.as_posix())

    # 4c. Campaign & project memory ledgers: templates/campaigns/** -> <ws>/campaigns/** (strictly if missing)
    campaigns_src_dir = templates_resolved / "campaigns"
    if copy_campaigns_if_missing and campaigns_src_dir.is_dir():
        for camp_src in sorted(p for p in campaigns_src_dir.rglob("*") if p.is_file()):
            rel_camp = camp_src.relative_to(campaigns_src_dir)
            if _copy_template_file_if_missing(
                camp_src,
                ws_root / "campaigns" / rel_camp,
                templates_root=templates_resolved,
                ws_root=ws_root,
            ):
                copied_campaigns.append(rel_camp.as_posix())

    # 4d. Operator handbook: templates/HUONG-DAN-NGUOI-VAN-HANH.md -> <ws>/HUONG-DAN-NGUOI-VAN-HANH.md (missing only)
    guide_src = templates_resolved / "HUONG-DAN-NGUOI-VAN-HANH.md"
    if copy_operator_guide_if_missing and guide_src.is_file():
        if _copy_template_file_if_missing(
            guide_src,
            ws_root / "HUONG-DAN-NGUOI-VAN-HANH.md",
            templates_root=templates_resolved,
            ws_root=ws_root,
        ):
            operator_guide_copied = True

    # 5. Active role agent profiles (.claude/agents/<slug>.md)
    agents_src_dir = templates_resolved / "agents"
    for slug in normalized_slugs:
        agent_src = agents_src_dir / f"{slug}.md"
        _assert_contained(agent_src, templates_resolved, "Agent template")
        if not agent_src.is_file():
            continue
        copied, b_written = _sync_template_with_baseline(
            agent_src,
            ws_root / ".claude" / "agents" / f"{slug}.md",
            baseline_root / ".claude" / "agents" / f"{slug}.md",
            templates_root=templates_resolved,
            ws_root=ws_root,
        )
        if copied:
            copied_agents.append(slug)
        if b_written:
            baseline_files += 1

    # 6. Core skills (discover directly from templates/skills/* whenever any core role is active;
    #    `autovideo` is provisioned selectively ONLY when `san-xuat` is enabled)
    core_slug_set = set(CORE_ROLE_SLUGS)
    has_core_role = any(s in core_slug_set for s in normalized_slugs)
    core_skills_src = templates_resolved / "skills"
    reserved_skill_names: set[str] = set()
    autovideo_copied = False
    if core_skills_src.is_dir() and has_core_role:
        for skill_dir in sorted(p for p in core_skills_src.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()):
            if skill_dir.name == "autovideo" and "san-xuat" not in seen:
                continue
            reserved_skill_names.add(skill_dir.name)
            copied, b_count = _copy_skill_dir_if_missing(
                skill_dir,
                ws_root / ".claude" / "skills" / skill_dir.name,
                baseline_root / ".claude" / "skills" / skill_dir.name,
                templates_root=templates_resolved,
                ws_root=ws_root,
            )
            if copied:
                copied_skills.append(skill_dir.name)
                if skill_dir.name == "autovideo":
                    autovideo_copied = True
            baseline_files += b_count

    # 6b. Selective `autovideo` provisioning when `san-xuat` is enabled (even without core slugs in active_slugs)
    autovideo_src = core_skills_src / "autovideo"
    if (
        "san-xuat" in seen
        and not autovideo_copied
        and autovideo_src.is_dir()
        and (autovideo_src / "SKILL.md").is_file()
    ):
        reserved_skill_names.add("autovideo")
        copied, b_count = _copy_skill_dir_if_missing(
            autovideo_src,
            ws_root / ".claude" / "skills" / "autovideo",
            baseline_root / ".claude" / "skills" / "autovideo",
            templates_root=templates_resolved,
            ws_root=ws_root,
        )
        if copied:
            copied_skills.append("autovideo")
        baseline_files += b_count

    # 6c. Apache-2.0 legal notice propagation (`THIRD-PARTY-NOTICES.md` + `LICENSES/Apache-2.0.txt`)
    notices_src = templates_resolved / "THIRD-PARTY-NOTICES.md"
    if notices_src.is_file():
        _copy_template_file_if_missing(
            notices_src,
            ws_root / "THIRD-PARTY-NOTICES.md",
            templates_root=templates_resolved,
            ws_root=ws_root,
        )
    apache_license_src = templates_resolved / "LICENSES" / "Apache-2.0.txt"
    if apache_license_src.is_file():
        _copy_template_file_if_missing(
            apache_license_src,
            ws_root / "LICENSES" / "Apache-2.0.txt",
            templates_root=templates_resolved,
            ws_root=ws_root,
        )

    # 7. Selective module skills & module catalogs (ONLY for active module slugs)
    modules_src_dir = templates_resolved / "modules"
    if modules_src_dir.is_dir():
        for slug in normalized_slugs:
            mod_dir = modules_src_dir / slug
            _assert_contained(mod_dir, templates_resolved, "Module template dir")
            if not mod_dir.is_dir():
                continue
            mod_skills_dir = mod_dir / "skills"
            if mod_skills_dir.is_dir():
                for skill_dir in sorted(
                    p for p in mod_skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
                ):
                    reserved_skill_names.add(skill_dir.name)
                    copied, b_count = _copy_skill_dir_if_missing(
                        skill_dir,
                        ws_root / ".claude" / "skills" / skill_dir.name,
                        baseline_root / ".claude" / "skills" / skill_dir.name,
                        templates_root=templates_resolved,
                        ws_root=ws_root,
                    )
                    if copied:
                        copied_skills.append(skill_dir.name)
                    baseline_files += b_count
            danh_muc_src = mod_dir / "DANH-MUC-SKILL.md"
            if danh_muc_src.is_file():
                copied, b_written = _sync_template_with_baseline(
                    danh_muc_src,
                    ws_root / "ops" / "danh-muc" / f"{slug}.md",
                    baseline_root / "ops" / "danh-muc" / f"{slug}.md",
                    templates_root=templates_resolved,
                    ws_root=ws_root,
                )
                if copied:
                    copied_danh_muc.append(slug)
                if b_written:
                    baseline_files += 1

    # 8. Non-colliding lifecycle skills: templates/lifecycle-skills/<name>/* -> .claude/skills/<name>/*
    #    Deduplicates strictly against already-registered core/module skills (e.g. `xuat-tai-lieu`
    #    owned by `templates/skills/xuat-tai-lieu`), matching `workspace_upgrade.py` so a fresh
    #    workspace immediately reports 0 pending upgrade diffs.
    lifecycle_src_dir = templates_resolved / "lifecycle-skills"
    if lifecycle_src_dir.is_dir() and has_core_role:
        for lc_dir in sorted(
            p for p in lifecycle_src_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
        ):
            if lc_dir.name in reserved_skill_names:
                continue
            copied, b_count = _copy_skill_dir_if_missing(
                lc_dir,
                ws_root / ".claude" / "skills" / lc_dir.name,
                baseline_root / ".claude" / "skills" / lc_dir.name,
                templates_root=templates_resolved,
                ws_root=ws_root,
            )
            if copied:
                copied_skills.append(lc_dir.name)
                copied_lifecycle_skills.append(lc_dir.name)
            baseline_files += b_count

    return {
        "ok": True,
        "skipped": False,
        "constitution_copied": constitution_copied,
        "kho_skill_copied": kho_skill_copied,
        "operator_guide_copied": operator_guide_copied,
        "copied_wiki": copied_wiki,
        "copied_forms": copied_forms,
        "copied_ops": copied_ops,
        "copied_campaigns": copied_campaigns,
        "copied_agents": copied_agents,
        "copied_skills": copied_skills,
        "copied_lifecycle_skills": copied_lifecycle_skills,
        "copied_danh_muc": copied_danh_muc,
        "baseline_files": baseline_files,
    }


def _write_json_atomic(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    text = nfc(json.dumps(payload, ensure_ascii=False, indent=2) + "\n")
    tmp_path = path.with_name(f"{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    try:
        tmp_path.write_text(text, encoding="utf-8")
        thay_tep(tmp_path, path)
    finally:
        tmp_path.unlink(missing_ok=True)


def _load_registry() -> dict[str, Any]:
    reg_path = _registry_file_path()
    if not reg_path.exists():
        return {"engine_root": None, "active_company": None, "companies": {}}
    data = json.loads(kien_tri(lambda: reg_path.read_text(encoding="utf-8")))
    if not isinstance(data, dict):
        return {"engine_root": None, "active_company": None, "companies": {}}
    data.setdefault("engine_root", None)
    data.setdefault("active_company", None)
    if not isinstance(data.get("companies"), dict):
        data["companies"] = {}
    return data


def _engine_python_launcher(engine_root: Path) -> Path:
    name = "ai-office-python.cmd" if os.name == "nt" else "ai-office-python.sh"
    return engine_root / "bin" / name


_MSIX_LOCALCACHE_RE = re.compile(r"[\\/]Packages[\\/][^\\/]+[\\/]LocalCache[\\/]Local(?:[\\/]|$)", re.IGNORECASE)


def _venv_python(home: Path) -> Path:
    if os.name == "nt":
        return home / "venv" / "Scripts" / "python.exe"
    return home / "venv" / "bin" / "python"


def _real_ai_office_home_candidates() -> list[Path]:
    r"""Candidate AI Office homes, de-virtualising MSIX `%LOCALAPPDATA%` redirection (VPS-03).

    Claude Desktop installed from the Microsoft Store (MSIX) can hand child processes a
    `%LOCALAPPDATA%` under `...\Packages\Claude_<id>\LocalCache\Local`, where the real
    venv does not exist. `%USERPROFILE%` is not redirected, so it is tried first on Windows.
    """
    out: list[Path] = []
    env_home = _env_ai_office_home()
    if env_home is not None:
        out.append(env_home)
    if os.name == "nt":
        profile = os.environ.get("USERPROFILE", "").strip()
        if profile:
            out.append(Path(profile) / ".ai-office")
            out.append(Path(profile) / "AppData" / "Local" / "ai-office")
        lad = os.environ.get("LOCALAPPDATA", "").strip()
        if lad and not _MSIX_LOCALCACHE_RE.search(lad):
            out.append(Path(lad) / "ai-office")
        out.append(Path.home() / ".ai-office")
        out.append(Path.home() / "AppData" / "Local" / "ai-office")
    else:
        out.append(Path.home() / ".ai-office")
    seen: set[str] = set()
    uniq: list[Path] = []
    for c in out:
        key = os.path.normcase(str(c))
        if key not in seen:
            seen.add(key)
            uniq.append(c)
    return uniq


def _resolve_runtime_env(engine_root: Path) -> dict[str, str]:
    r"""Absolute interpreter/home/PYTHONPATH to pin into `.mcp.json` & `.claude/settings.json` (VPS-03).

    Only keys whose target actually exists are returned, so a missing venv never writes a dead path.
    """
    env: dict[str, str] = {}
    src_dir = Path(engine_root) / "src"
    if src_dir.is_dir():
        env["PYTHONPATH"] = str(src_dir.resolve())

    python_exe: Path | None = None
    home_found: Path | None = None
    engine_venv = Path(engine_root) / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if engine_venv.is_file():
        python_exe = engine_venv
    for home in _real_ai_office_home_candidates():
        if _venv_python(home).is_file():
            home_found = home
            if python_exe is None:
                python_exe = _venv_python(home)
            break
    if python_exe is None:
        exe = Path(sys.executable) if sys.executable else None
        if exe is not None and exe.is_file() and "windowsapps" not in str(exe).lower():
            python_exe = exe
    if home_found is not None:
        env["AI_OFFICE_HOME"] = str(home_found.resolve())
    if python_exe is not None:
        env["AI_OFFICE_PYTHON"] = str(python_exe.resolve())
    return env


# --- Lệnh hook không qua shell -----------------------------------------------------------------------------------------
#
# Trước 5.3.80 hook ghi dạng `"…ai-office-python.cmd" "…office_hook.py"`: Claude Code trên Windows đưa chuỗi đó cho Git Bash,
# máy không có Git thì đưa cho PowerShell, mà PowerShell không chạy lệnh mở đầu bằng chuỗi trong ngoặc kép. Mọi hook lỗi: CEO
# không vào ca, chốt không chạy. Nay dùng dạng `command` + `args` (Claude Code 2.1.139 trở lên): gọi thẳng python.exe, không
# qua shell nào, có Git hay không cũng như nhau và bớt ba tiến trình trung gian mỗi lần gọi.

_TEP_HOOK_RE = re.compile(r"[\\/]src[\\/]ai_office[\\/]hooks[\\/](office_hook|truc_ban_hook)\.py$", re.IGNORECASE)
_LENH_HOOK_CU_RE = re.compile(r'^\s*"?[^"]*ai-office-python\.(?:cmd|sh)"?\s+"?([^"]+?)"?\s*$', re.IGNORECASE)


def lenh_hook(engine_root: Path, ten_tep: str) -> dict[str, Any]:
    """Phần `command` (và `args`) của một hook chạy `src/ai_office/hooks/<ten_tep>` của bản cài này."""
    engine = Path(engine_root)
    script = engine / "src" / "ai_office" / "hooks" / ten_tep
    python_exe = _resolve_runtime_env(engine).get("AI_OFFICE_PYTHON") if os.name == "nt" else None
    if python_exe:
        return {"command": python_exe, "args": ["-X", "utf8", str(script)]}
    return {"command": f'"{_engine_python_launcher(engine)}" "{script}"'}


def chuoi_lenh_hook(hook: Any) -> str:
    """Cả dòng lệnh của một hook, dù ghi ở dạng nào, để dò tên tệp."""
    if not isinstance(hook, dict):
        return ""
    args = hook.get("args")
    return " ".join([str(hook.get("command") or ""), *(str(a) for a in args if a is not None)] if isinstance(args, list) else [str(hook.get("command") or "")])


def doi_lenh_hook(settings: Any, engine_root: Path) -> bool:
    """Đưa hook của văn phòng trong `settings.json` về đúng lệnh của bản cài này; giữ timeout, matcher và mọi hook khác."""
    hooks = settings.get("hooks") if isinstance(settings, dict) else None
    doi = False
    for nhom in (hooks.values() if isinstance(hooks, dict) else ()):
        for g in nhom if isinstance(nhom, list) else ():
            for h in (g.get("hooks") if isinstance(g, dict) and isinstance(g.get("hooks"), list) else ()):
                if not isinstance(h, dict) or h.get("type", "command") != "command":
                    continue
                args = h.get("args")
                cu = _LENH_HOOK_CU_RE.match(str(h.get("command") or "")) if args is None else None
                tep = cu.group(1) if cu else str(args[-1]) if isinstance(args, list) and args else ""
                khop = _TEP_HOOK_RE.search(tep)
                if khop is None:
                    continue
                moi = lenh_hook(engine_root, f"{khop.group(1).lower()}.py")
                if h.get("command") == moi["command"] and args == moi.get("args"):
                    continue
                h.pop("args", None)
                h.pop("shell", None)
                h.update(moi)
                doi = True
    return doi


def _build_mcp_config(engine_root: Path, workspace_root: Path) -> dict[str, Any]:
    launcher = _engine_python_launcher(engine_root)
    mcp_script = engine_root / "mcp" / "office_memory_mcp.py"
    return {
        "mcpServers": {
            "ai-office-memory": {
                "command": str(launcher),
                "args": [str(mcp_script)],
                "env": {
                    **_resolve_runtime_env(engine_root),
                    "AI_OFFICE_ROOT": nfc(str(workspace_root)),
                },
            }
        }
    }


def _nhom_ceo_ban_cu(nhom: Any) -> bool:
    """Nhóm hook của bản trước cho công cụ chỉ CEO dùng: cùng loại, thiếu công cụ mới, và chỉ chạy hook của văn phòng."""
    khop = re.fullmatch(r"mcp__ai-office-memory__\(([a-z_|]+)\)", str(nhom.get("matcher") or "")) if isinstance(nhom, dict) else None
    if khop is None or not set(khop.group(1).split("|")) < set(CHI_CEO_MCP_TOOLS):
        return False
    lenh = [h for h in (nhom.get("hooks") or []) if isinstance(h, dict)]
    return bool(lenh) and all("office_hook.py" in chuoi_lenh_hook(h) for h in lenh)


def ensure_truc_ban_settings(workspace_root: Path, engine_root: Path) -> bool:
    """Merge the Trực ban hooks + MCP permissions into an existing workspace settings.json (idempotent).

    Only adds what is missing; every other key and hook the owner customised is kept.
    """
    settings_path = Path(workspace_root) / ".claude" / "settings.json"
    if not settings_path.is_file():
        return False
    try:
        data = json.loads(settings_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    if not isinstance(data, dict):
        return False
    wanted = _build_claude_settings(Path(engine_root), Path(workspace_root))
    changed = doi_lenh_hook(data, Path(engine_root))

    hooks = data.setdefault("hooks", {})
    if not isinstance(hooks, dict):
        return False
    for event in ("UserPromptSubmit", "Stop", "SessionStart"):
        groups = hooks.setdefault(event, [])
        if not isinstance(groups, list):
            continue
        present = any(
            "truc_ban_hook.py" in chuoi_lenh_hook(h)
            for g in groups
            if isinstance(g, dict)
            for h in (g.get("hooks") or [])
            if isinstance(h, dict)
        )
        if present:
            continue
        for wanted_group in wanted["hooks"][event]:
            new_hooks = [h for h in wanted_group["hooks"] if "truc_ban_hook.py" in chuoi_lenh_hook(h)]
            if not new_hooks:
                continue
            group: dict[str, Any] = {"hooks": new_hooks}
            if wanted_group.get("matcher"):
                group = {"matcher": wanted_group["matcher"], **group}
            groups.append(group)
            changed = True

    # Tool hooks added in later engine versions (matched by their `matcher`): add the missing groups only.
    for event in ("PreToolUse", "PostToolUse", "PermissionRequest", "Elicitation", "Notification"):
        groups = hooks.setdefault(event, [])
        if not isinstance(groups, list):
            continue
        if con := [g for g in groups if not _nhom_ceo_ban_cu(g)]:
            # Bản mới thêm công cụ của CEO thì chuỗi khớp đổi: giữ nhóm cũ là hook chạy hai lượt cho mỗi lần gọi.
            changed = changed or len(con) != len(groups)
            groups[:] = con
        have = {str(g.get("matcher") or "") for g in groups if isinstance(g, dict)}
        for wanted_group in wanted["hooks"][event]:
            if wanted_group.get("matcher") and wanted_group["matcher"] not in have:
                groups.append(wanted_group)
                changed = True

    perms = data.setdefault("permissions", {})
    if isinstance(perms, dict):
        allow = perms.setdefault("allow", [])
        if isinstance(allow, list):
            for rule in wanted["permissions"]["allow"]:
                if rule not in allow:
                    allow.append(rule)
                    changed = True
        deny = perms.setdefault("deny", [])
        if isinstance(deny, list):
            for rule in wanted["permissions"]["deny"]:
                if rule not in deny:
                    deny.append(rule)
                    changed = True

    if changed:
        _write_json_atomic(settings_path, data)
    return changed


_DUOI_ENGINE_RE = re.compile(
    r"""([A-Za-z]:[\\/][^"'<>|*?]*?|/[^"'<>|*?]*?)[\\/](?:bin[\\/]ai-office-python\.(?:cmd|sh)|mcp[\\/]office_memory_mcp\.py|src[\\/]ai_office[\\/]hooks)"""
)


def tro_lai_engine(workspace_root: Path, engine_root: Path) -> dict[str, Any]:
    r"""Công ty trỏ về đúng thư mục cài đang dùng: `.mcp.json`, hook trong `.claude/settings.json`, `company.json`.

    Sự cố 15/12/2026 (máy `banhang`): giải nén bản mới sang thư mục mới rồi xoá bản cũ; công ty vẫn gọi thư mục cũ nên
    mọi hook lỗi và MCP `ai-office-memory` mất kết nối. Chỉ đổi phần đường dẫn của engine, giữ mọi mục khác.
    """
    ws, moi = Path(workspace_root), str(Path(engine_root).resolve())
    cu: set[str] = set()

    def _moi_chuoi(v: Any, doi: Any) -> Any:
        if isinstance(v, str):
            return doi(v)
        if isinstance(v, list):
            return [_moi_chuoi(x, doi) for x in v]
        if isinstance(v, dict):
            return {k: _moi_chuoi(x, doi) for k, x in v.items()}
        return v

    def _gom(s: str) -> str:
        cu.update(m.group(1) for m in _DUOI_ENGINE_RE.finditer(s))
        return s

    tep: dict[Path, Any] = {}
    for rel in (".mcp.json", ".claude/settings.json", "company.json"):
        p = ws / rel
        try:
            tep[p] = json.loads(p.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            continue
        _moi_chuoi(tep[p], _gom)
    goc = tep.get(ws / "company.json")
    if isinstance(goc, dict) and isinstance(goc.get("engine_root"), str) and goc["engine_root"].strip():
        cu.add(goc["engine_root"].strip().rstrip("\\/"))
    cu = {c for c in cu if os.path.normcase(c) != os.path.normcase(moi)}
    if not cu:
        refresh_workspace_runtime_env(ws, Path(moi))
        return {"ok": True, "doi": False, "engine_root": moi, "tu": [], "tep": []}
    mau = re.compile(
        "(?:" + "|".join(re.escape(c) for c in sorted(cu, key=len, reverse=True)) + r")(?=[\\/;\"]|$)",
        re.IGNORECASE if os.name == "nt" else 0,
    )
    da_doi: list[str] = []
    for p, data in tep.items():
        sau = _moi_chuoi(data, lambda s: mau.sub(lambda _m: moi, s))
        if sau != data:
            _write_json_atomic(p, sau)
            da_doi.append(p.relative_to(ws).as_posix())
    refresh_workspace_runtime_env(ws, Path(moi))
    return {"ok": True, "doi": bool(da_doi), "engine_root": moi, "tu": sorted(cu), "tep": da_doi}


def refresh_workspace_runtime_env(workspace_root: Path, engine_root: Path) -> bool:
    """Re-pin absolute runtime paths in an existing workspace's configs, keeping every other key (VPS-03)."""
    ws_root = Path(workspace_root)
    runtime = _resolve_runtime_env(Path(engine_root))
    if not runtime:
        return False
    changed = False
    mcp_path = ws_root / ".mcp.json"
    if mcp_path.is_file():
        try:
            data = json.loads(mcp_path.read_text(encoding="utf-8-sig"))
            srv = data.get("mcpServers", {}).get("ai-office-memory")
            if isinstance(srv, dict):
                env = srv.setdefault("env", {})
                if isinstance(env, dict) and any(env.get(k) != v for k, v in runtime.items()):
                    env.update(runtime)
                    _write_json_atomic(mcp_path, data)
                    changed = True
        except (OSError, ValueError, AttributeError):
            pass
    settings_path = ws_root / ".claude" / "settings.json"
    if settings_path.is_file():
        try:
            data = json.loads(settings_path.read_text(encoding="utf-8-sig"))
            env = data.setdefault("env", {}) if isinstance(data, dict) else None
            doi = doi_lenh_hook(data, Path(engine_root))  # mỗi lần bật văn phòng: công ty cũ tự chuyển sang lệnh không qua shell
            if isinstance(env, dict) and any(env.get(k) != v for k, v in runtime.items()):
                env.update(runtime)
                doi = True
            if doi:
                _write_json_atomic(settings_path, data)
                changed = True
        except (OSError, ValueError):
            pass
    return changed


TRUC_BAN_MCP_TOOLS = (
    "nhan_lenh_web",
    "tra_loi_web",
    "tuc_truc",
    "dang_ky_phien",
    "trang_thai_truc_ban",
    "mo_doi",
    "phong_van_trang_thai",
    "phong_van_tien_do",
    "phong_van_de_xuat",
)
TRUC_BAN_HOOK_TIMEOUT_S = 86400
# Sáu công cụ quảng cáo chỉ đọc: cho phép sẵn như 8 công cụ phiếu. `qc_de_nghi` không nằm đây: nó luôn qua hook
# (office_hook.handle_qc_de_nghi).
QC_CHI_DOC_MCP_TOOLS = ("qc_tai_khoan", "qc_doi_tuong", "qc_so_lieu", "qc_trang_thai", "qc_bao_cao", "qc_hoc")
# The app's session tools the company hook may pre-approve inside the team (office_hook.TEAM_SESSION_TOOLS).
TEAM_SESSION_TOOLS_MATCHER = (
    "mcp__ccd_session__start_session|mcp__ccd_session_mgmt__detach_session|"
    "mcp__ccd_session_mgmt__set_session_model|mcp__ccd_session_mgmt__send_message|"
    "mcp__ccd_session_mgmt__get_session|SendMessage"
)
TEAM_START_TOOL_MATCHER = "mcp__ccd_session__start_session"
WRAP_UP_TOOL_MATCHER = "mcp__ccd_turn__wrap_up"
PERMISSION_REQUEST_MATCHER = "*"
ELICITATION_MATCHER = "*"
SHELL_TOOLS_MATCHER = "Bash|PowerShell"
# Monitor cũng chạy lệnh shell: qua chốt mã chủ, Quảng cáo và chốt duyệt hộ (office_hook._LENH_SHELL_KHAC).
MONITOR_MATCHER = "Monitor"
# Claude in Chrome: every call passes the Fanpage gate (office_hook.handle_chrome_tool).
CHROME_TOOLS_MATCHER = "mcp__claude-in-chrome__.*"
# Sổ đăng bài: chỉ vai Đăng bài ghi được (office_hook.handle_dang_bai_ghi_so).
DANG_BAI_GHI_SO_MATCHER = "mcp__ai-office-memory__dang_bai_(ghi_so|canh_bao)"
# Vai Đăng bài bị chặn cứng các công cụ này trong hook (office_hook._cam_theo_vai); vai quảng cáo bị chặn WebFetch và
# mcp__terminal__* qua cùng nhóm này, còn Bash/PowerShell qua SHELL_TOOLS_MATCHER. Lệnh mcp__terminal__* của mọi vai
# còn qua chốt chuỗi mã chủ/quảng cáo như Bash/PowerShell.
DANG_BAI_CAM_MATCHER = "WebSearch|WebFetch|NotebookEdit|mcp__terminal__.*|mcp__tta-videoflow__.*"
# Đề nghị quảng cáo: chỉ phiên mang đúng vai được gửi cho chính mình (office_hook.handle_qc_de_nghi).
QC_DE_NGHI_MATCHER = "mcp__ai-office-memory__qc_(de_nghi|viec|doc)"
# ALL1 Chat (connector, tên máy chủ khác nhau mỗi nơi cài): chỉ vai Sale nhắn khách, chặn VietQR và đăng bài qua CRM
# (office_hook.handle_all1_chat).
ALL1_CHAT_MATCHER = "mcp__.*__crm_(inbox_reply|draft_order|social_post_create)"
# Các công cụ ALL1 Chat còn lại, kể cả chỉ đọc: máy nhiều công ty thì chỉ công ty giữ kết nối được dùng.
ALL1_CHAT_DOC_MATCHER = "mcp__.*__crm_(?!inbox_reply$|draft_order$|social_post_create$).*"
# Làm video qua ALL1 WorkFlow phải gọi skill tta-flow trước (11/12/2026): hook ghi lần gọi Skill và chặn mọi công cụ ghi
# của MCP tta-videoflow khi phiên chưa gọi (office_hook.handle_flow_can_skill).
TTA_FLOW_SKILL_MATCHER = "Skill|mcp__tta-videoflow__.*"
# Bài lẻ vào Tuần này: cho phép sẵn (không phải lời duyệt, chủ vẫn bấm Đồng ý trên thẻ Tuần này) nhưng hook chặn vai
# Đăng bài (office_hook._DANG_BAI_CAM).
# Trần chờ của các hook chặn trước khi dùng công cụ (PreToolUse). Quá trần thì Claude Code cho thao tác đi qua mà
# không kiểm, nên trần phải đủ rộng cho lúc máy bận (đo 10/12/2026: hook trả lời 0,5–1,4 giây lúc rảnh, quá 10 giây
# khi VPS chạy test song song).
HOOK_CHAN_TIMEOUT_S = 30
# Trần chờ máy chủ MCP văn phòng trả lời lần đầu (mili giây, biến MCP_TIMEOUT của Claude Code).
MCP_TIMEOUT_MS = "120000"

BAI_LE_MCP_TOOLS = ("them_bai_le",)
THEM_BAI_LE_MATCHER = "mcp__ai-office-memory__them_bai_le"
# Tám công cụ phiếu: hook chốt `ma_phien` đúng là mã phiên của đoạn chat gọi (office_hook.handle_cong_cu_phieu).
CONG_CU_PHIEU_MATCHER = (
    "mcp__ai-office-memory__(phieu_cua_toi|nhan_phieu|binh_luan|doi_trang_thai|nop_ket_qua|cham_cheo|tao_viec_con|"
    "dan_link_van_hanh)"
)
# CEO tự bật, tắt vai và làm theo lệnh của chủ (22/12/2026): cho phép sẵn, hook chốt đúng phiên CEO
# (office_hook.handle_chi_ceo); giới hạn nằm trong ai_office.doi_hinh và ai_office.lenh_chu.
CHI_CEO_MCP_TOOLS = ("bat_tat_vai", "ghi_lenh_chu", "lam_theo_lenh", "mo_lai_chrome", "viec_cho_chu", "ghi_loi_chu", "so_loi")
CHI_CEO_MATCHER = f"mcp__ai-office-memory__({'|'.join(CHI_CEO_MCP_TOOLS)})"
# Công cụ đưa chữ của AI thành prompt về sau (việc hẹn giờ): hook chặn dòng `Duyệt/Sửa/Bác bỏ <mã>` do AI soạn
# (office_hook.handle_chan_duyet_ho). start_session / send_message / SendMessage đi qua TEAM_SESSION_TOOLS_MATCHER,
# Bash/PowerShell qua SHELL_TOOLS_MATCHER, NotebookEdit và mcp__terminal__run_in_terminal qua DANG_BAI_CAM_MATCHER
# (`mcp__terminal__.*`); test_86 kiểm mỗi công cụ đều khớp một matcher.
CHAN_DUYET_HO_MATCHER = (
    "mcp__scheduled-tasks__create_scheduled_task|mcp__scheduled-tasks__update_scheduled_task|CronCreate|RemoteTrigger"
)
# Notification types meaning "something waits for the owner inside Claude Desktop" (hooks/cho_chu.py).
NOTIFICATION_MATCHER = "agent_needs_input|elicitation_dialog|elicitation_url_dialog|permission_prompt"


def chu_token_deny_rules() -> list[str]:
    """Deny rules keeping AI sessions off the owner's web token: the whole `~/.pixel-agents/` folder (the token lives in
    `standalone-token`, `server.json` and `servers/<pid>-<port>.json`).

    Both the home-relative `~/` form and the absolute `//c/Users/...` form (Claude Code's `//` = filesystem root)
    are listed, so a rule still bites if one syntax is not read on this platform. Best effort: a same-user process can
    still read the files outside Claude Code; the shell hook adds a second layer."""
    rel = ".pixel-agents/**"
    rules = [f"Read(~/{rel})", f"Edit(~/{rel})"]
    try:
        home = Path.home().as_posix()
    except RuntimeError:
        home = ""
    if home:
        m = re.match(r"^([A-Za-z]):(/.*)?$", home)
        absolute = f"//{m.group(1).lower()}{m.group(2) or ''}" if m else f"/{home}" if home.startswith("/") else ""
        if absolute:
            rules += [f"Read({absolute}/{rel})", f"Edit({absolute}/{rel})"]
    return rules


def ban_ghi_phien_deny_rules() -> list[str]:
    """Deny rules keeping AI sessions from editing Claude Code's session transcripts (`~/.claude/projects/**/*.jsonl`)
    and scheduled tasks (`~/.claude/scheduled-tasks/**`): the Stop hook reads the transcript to confirm the owner typed
    an approval (duyet_chat). Only `*.jsonl` under `projects`, so Claude Code's own `memory/*.md` stays writable.
    Both `~/` and absolute `//c/...` forms, like `chu_token_deny_rules`; Bash/PowerShell are checked by the hook."""
    rels = (".claude/projects/**/*.jsonl", ".claude/scheduled-tasks/**")
    rules = [f"Edit(~/{rel})" for rel in rels]
    try:
        home = Path.home().as_posix()
    except RuntimeError:
        home = ""
    if home:
        m = re.match(r"^([A-Za-z]):(/.*)?$", home)
        absolute = f"//{m.group(1).lower()}{m.group(2) or ''}" if m else f"/{home}" if home.startswith("/") else ""
        if absolute:
            rules += [f"Edit({absolute}/{rel})" for rel in rels]
    return rules


def _claude_rule_paths(p: Path) -> list[str]:
    """Forms of `p` a Claude Code permission rule understands: `~/rel` when under the home folder, and the absolute
    `//c/...` form (Claude Code's `//` = filesystem root). Same syntax as `chu_token_deny_rules`."""
    forms: list[str] = []
    try:
        home: Path | None = Path.home()
    except RuntimeError:
        home = None
    if home is not None:
        try:
            forms.append(f"~/{p.relative_to(home).as_posix()}")
        except ValueError:
            pass
    s = p.as_posix()
    m = re.match(r"^([A-Za-z]):(/.*)?$", s)
    absolute = f"//{m.group(1).lower()}{m.group(2) or ''}" if m else s if s.startswith("/") else ""
    if absolute:
        forms.append(absolute)
    return forms


def secrets_deny_rules() -> list[str]:
    """Deny rules keeping AI sessions off the whole `<AI_OFFICE_HOME>/secrets/` folder: the owner's signing key
    (`ky-chu.key`), the encrypted ad-platform keys (`quang-cao/`), the bot and company secrets. Reading the signing key
    would let an AI forge the owner's approvals; replacing it would too, so editing is denied as well. Best effort like
    `chu_token_deny_rules`: the shell hook adds a second layer (`office_hook.handle_chan_quang_cao`)."""
    rules: list[str] = []
    for base in _claude_rule_paths(resolve_registry_dir() / "secrets"):
        rules += [f"Read({base}/**)", f"Edit({base}/**)"]
    return rules


def _build_claude_settings(engine_root: Path, workspace_root: Path) -> dict[str, Any]:
    from .cong_cu_phieu import CONG_CU_PHIEU

    hook_cmd = lenh_hook(engine_root, "office_hook.py")
    truc_ban_cmd = lenh_hook(engine_root, "truc_ban_hook.py")
    return {
        "agent": "ceo",
        "idleCompaction": False,
        "subagentPromptCacheTtl": "1h",
        "env": {
            "CLAUDE_CODE_STOP_HOOK_BLOCK_CAP": "3",
            "CLAUDE_CODE_SUBAGENT_PROMPT_CACHE_TTL": "1h",
            "ENABLE_TOOL_SEARCH": "auto",
            # Máy chủ MCP văn phòng khởi động chậm khi VPS bận (đo 10/12/2026: 3,7 giây lúc CPU 63%, quá 30 giây lúc render
            # và nhiều đoạn chat mở cùng lúc): mặc định 30 giây của Claude Code làm đoạn chat mất hẳn công cụ tới khi mở lại.
            "MCP_TIMEOUT": MCP_TIMEOUT_MS,
            **_resolve_runtime_env(engine_root),
            "AI_OFFICE_ROOT": nfc(str(workspace_root)),
        },
        "permissions": {
            "ask": [
                "Edit(CLAUDE.md)",
                "Write(CLAUDE.md)",
                "Edit(.claude/agents/**)",
                "Write(.claude/agents/**)",
                "Edit(.claude/skills/**)",
                "Write(.claude/skills/**)",
                "Edit(.claude/hooks/**)",
                "Write(.claude/hooks/**)",
                "Edit(.claude/settings.json)",
                "Write(.claude/settings.json)",
            ],
            "allow": [
                f"mcp__ai-office-memory__{tool}"
                for tool in (
                    *TRUC_BAN_MCP_TOOLS,
                    *CONG_CU_PHIEU,
                    *QC_CHI_DOC_MCP_TOOLS,
                    *BAI_LE_MCP_TOOLS,
                    *CHI_CEO_MCP_TOOLS,
                )
            ],
            "deny": [
                "Bash(rm -rf *)",
                "Bash(git push --force*)",
                "Bash(git reset --hard*)",
                "Bash(git clean -fd*)",
                # .memory/ do Python giữ (lượt hẹn giờ, cảnh báo Facebook, khoá Chrome): AI không tự ghi.
                "Write(./.memory/**)",
                "Edit(./.memory/**)",
                # tasks/<mã>.md là bản sao chỉ đọc do máy chủ sinh từ bảng: AI đổi phiếu bằng công cụ phiếu.
                "Write(./tasks/**)",
                "Edit(./tasks/**)",
                # ops/DECISIONS.md do máy chủ ghi (đề xuất: tra_loi_web loai de_xuat; lời duyệt: nút hay chat qua hook):
                # cổng Làn Đỏ đọc tệp này nên AI không sửa thẳng.
                "Write(./ops/DECISIONS.md)",
                "Edit(./ops/DECISIONS.md)",
                # Mẫu luật có thể phân biệt hoa thường trong khi NTFS thì không: thêm dạng chữ thường.
                "Write(./ops/decisions.md)",
                "Edit(./ops/decisions.md)",
                *chu_token_deny_rules(),
                *ban_ghi_phien_deny_rules(),
                *secrets_deny_rules(),
            ],
        },
        "hooks": {
            "SessionStart": [
                {
                    "matcher": "startup|compact|resume",
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 15}],
                },
                # Trực ban: Claude Desktop restarted the chat's process (app/machine restart, chat reopened)
                # → go straight back to waiting for web instructions; only acts for the session on duty.
                {
                    "matcher": "startup|resume",
                    "hooks": [
                        {
                            "type": "command",
                            **truc_ban_cmd,
                            "timeout": TRUC_BAN_HOOK_TIMEOUT_S,
                            "asyncRewake": True,
                        }
                    ],
                },
            ],
            "UserPromptSubmit": [
                {
                    "hooks": [
                        {"type": "command", **hook_cmd, "timeout": 10},
                        {"type": "command", **truc_ban_cmd, "timeout": 10},
                    ],
                }
            ],
            "PreToolUse": [
                {
                    "matcher": "Agent|Task",
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": "AskUserQuestion",
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 600}],
                },
                # The team opens its chats and messages itself without asking the owner for every call
                # (only inside this company; anything else still asks).
                {
                    "matcher": TEAM_SESSION_TOOLS_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # AI không soạn lời duyệt thay chủ vào việc hẹn giờ (office_hook.handle_chan_duyet_ho).
                {
                    "matcher": CHAN_DUYET_HO_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": MONITOR_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # Read-only shell commands inside the company folder run without asking (hooks/cho_chu.py).
                {
                    "matcher": SHELL_TOOLS_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # Chrome tools: only the posting role writes, only with an approved round, one chat at a time.
                {
                    "matcher": CHROME_TOOLS_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 30}],
                },
                {
                    "matcher": DANG_BAI_GHI_SO_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": DANG_BAI_CAM_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": QC_DE_NGHI_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": ALL1_CHAT_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": ALL1_CHAT_DOC_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": TTA_FLOW_SKILL_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # Bài lẻ vào Tuần này: vai Đăng bài bị chặn (office_hook._cam_theo_vai), vai khác đi tiếp.
                {
                    "matcher": THEM_BAI_LE_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # Công cụ phiếu: `ma_phien` phải là mã phiên của chính đoạn chat gọi, và phiên đó có vai.
                {
                    "matcher": CONG_CU_PHIEU_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # Bật, tắt vai và làm theo lệnh của chủ: chỉ phiên CEO.
                {
                    "matcher": CHI_CEO_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
            ],
            "PostToolUse": [
                {
                    "matcher": "Edit|Write",
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                {
                    "matcher": TEAM_START_TOOL_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
                # The CEO's end-of-turn box (question + buttons) is copied to the web for the owner.
                {
                    "matcher": WRAP_UP_TOOL_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": HOOK_CHAN_TIMEOUT_S}],
                },
            ],
            # Claude Desktop is about to ask the owner ("Cho phép Claude chạy lệnh…?"): the request goes to the web
            # and the owner allows or refuses there; no answer in time → the app's own dialog, as before.
            "PermissionRequest": [
                {
                    "matcher": PERMISSION_REQUEST_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 600}],
                }
            ],
            # An MCP server asks the owner to fill a small form: the form goes to the web.
            "Elicitation": [
                {
                    "matcher": ELICITATION_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 600}],
                }
            ],
            # Something still waits inside the app (a dialog the web could not take): the web says so.
            "Notification": [
                {
                    "matcher": NOTIFICATION_MATCHER,
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 10}],
                }
            ],
            "SubagentStart": [
                {
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 10}],
                }
            ],
            "SubagentStop": [
                {
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 10}],
                }
            ],
            "PreCompact": [
                {
                    "matcher": "manual|auto",
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 25}],
                }
            ],
            "PostCompact": [
                {
                    "matcher": "manual|auto",
                    "hooks": [{"type": "command", **hook_cmd, "timeout": 10}],
                }
            ],
            "Stop": [
                {
                    "hooks": [
                        {"type": "command", **hook_cmd, "timeout": 10},
                        # Trực ban: waits for web instructions in the background and wakes the idle
                        # session (exit 2) — only acts for the session that ran /truc-ban.
                        {
                            "type": "command",
                            **truc_ban_cmd,
                            "timeout": TRUC_BAN_HOOK_TIMEOUT_S,
                            "asyncRewake": True,
                        },
                    ],
                }
            ],
        },
    }


def _render_so_phien_md(
    slug: str,
    display_name: str,
    workspace_root: Path,
    engine_root: Path | None = None,
) -> str:
    if engine_root is not None:
        tpl_path = Path(engine_root).expanduser().resolve() / "templates" / "ops" / "so-phien.md"
        if tpl_path.is_file():
            raw = _read_normalized_template_bytes(tpl_path).decode("utf-8")
            header_line = f"Thương hiệu: {display_name} · Thư mục: {workspace_root}"
            updated, count = re.subn(
                r"^Thương\s+hiệu:[^\n]*·[ \t]*Thư\s+mục:[^\n]*$",
                lambda _m: header_line,
                raw,
                count=1,
                flags=re.MULTILINE,
            )
            if count > 0:
                return updated
            return f"{header_line}\n\n{raw}" if "Thư mục:" not in raw else raw
    return (
        "# SỔ PHIÊN CLAUDE DESKTOP (`ops/so-phien.md`)\n\n"
        f"Thương hiệu: {display_name} · Thư mục: {workspace_root}\n\n"
        "> Quy tắc chống nhắn nhầm công ty: Luôn kiểm tra `cwd` khớp đúng `Thư mục` ở trên "
        "và chỉ gửi tin qua mã `Địa chỉ nhắn` (`local_...`), tuyệt đối không nhắn theo tên phòng.\n\n"
        "## Phiên đang hoạt động\n\n"
        "| Vai / Phòng | Tiêu đề phiên | Địa chỉ nhắn | Trạng thái | Ghi chú |\n"
        "|---|---|---|---|---|\n"
        f"| `ceo` | `CEO` | `local_{slug}_ceo` | `active` | Phiên điều hành chính của doanh nghiệp |\n\n"
        "## Phiên đã lưu trữ\n\n"
        "| Vai / Phòng | Tiêu đề phiên | Địa chỉ nhắn | Ngày lưu trữ | Ghi chú |\n"
        "|---|---|---|---|---|\n"
    )


def _render_current_rules_md(
    slug: str,
    display_name: str,
    industry_template: str,
    roster_preset: str,
) -> str:
    return (
        f"# QUY TẮC & THÔNG SỐ HIỆN HÀNH — {display_name} (`CURRENT_RULES.md`)\n\n"
        f"- **Mã doanh nghiệp:** `{slug}`\n"
        f"- **Mẫu ngành:** `{industry_template}`\n"
        f"- **Chế độ đội hình:** `{roster_preset}`\n\n"
        "## 1. Trọng Tâm Kinh Doanh Hiện Tại\n"
        "- **Mục tiêu số 1:** `[Cập nhật sau bước phỏng vấn wiki/ho-so-doanh-nghiep.md]`\n"
        "- **Khách hàng lý tưởng (ICP):** `[Cập nhật từ wiki/khach-hang.md]`\n\n"
        "## 2. Bảng Giá & Ưu Đãi Đang Hiệu Lực\n"
        "- **Sản phẩm / Dịch vụ chủ lực:** `[Chỉ sử dụng thông số đã ĐÃ DUYỆT trong wiki/san-pham.md]`\n"
        "- **Quy tắc Làn Đỏ:** Không tự ý giảm giá, cam kết ngoài bảng giá hoặc chi tiền khi chưa có chữ `DUYỆT`.\n\n"
        "## 3. Giọng Văn & Kỷ Luật Thực Thi\n"
        "- Không bịa số liệu, không giữ nhãn `[GIẢ ĐỊNH]` trong bản giao cuối, không lưu mật khẩu/OTP/SĐT thật vào wiki.\n"
    )


def _checkpoint_workspace_wal(workspace_path: Path, timeout: float = 15.0) -> bool:
    """Flush and truncate SQLite WAL for `<workspace>/.memory/office_brain.db` if present."""
    db_path = Path(workspace_path) / ".memory" / "office_brain.db"
    if not db_path.exists():
        return False
    conn = sqlite3.connect(str(db_path), timeout=timeout)
    try:
        row = conn.execute("PRAGMA wal_checkpoint(TRUNCATE);").fetchone()
        if row is None or int(row[0]) != 0:
            raise RuntimeError(
                f"SQLite WAL checkpoint busy for {db_path} (row={row}); close active writers before switching/pausing."
            )
        conn.commit()
        return True
    finally:
        conn.close()


def init_company_workspace(
    *,
    slug: str,
    display_name: str,
    workspace_path: Path,
    industry_template: str,
    engine_root: Path,
    roster_preset: str = "modular_v5",
    enabled_modules: list[str] | None = None,
) -> dict[str, Any]:
    """Initialize an isolated per-company workspace and register it in `<registry_dir>/workspaces.json`."""
    clean_slug = _validate_slug(slug)
    clean_name = nfc(display_name).strip() or clean_slug
    ws_root = Path(workspace_path).expanduser().resolve()
    eng_root = Path(engine_root).expanduser().resolve()
    secrets_root = (resolve_registry_dir() / "secrets").resolve()
    if (
        ws_root == secrets_root
        or ws_root.is_relative_to(secrets_root)
        or secrets_root.is_relative_to(ws_root)
    ):
        raise ValueError(
            f"Workspace path must not reside inside or overlap external secrets directory: {ws_root} vs {secrets_root}"
        )
    modules: list[str] = []
    seen_modules: set[str] = set()
    for raw_mod in enabled_modules or []:
        clean_mod = resolve_canonical_slug(str(raw_mod))
        if not _SLUG_RE.fullmatch(clean_mod):
            raise ValueError(
                f"Invalid module slug {raw_mod!r}; expected lowercase ASCII kebab/snake identifier."
            )
        if clean_mod not in seen_modules:
            seen_modules.add(clean_mod)
            modules.append(clean_mod)

    for rel in WORKSPACE_SUBDIRS:
        (ws_root / rel).mkdir(parents=True, exist_ok=True)

    now = _now_iso()
    company_payload: dict[str, Any] = {
        "slug": clean_slug,
        "display_name": clean_name,
        "industry_template": industry_template,
        "roster_preset": roster_preset,
        "engine_root": str(eng_root),
        "schema_version": SCHEMA_VERSION,
        "enabled_modules": modules,
    }
    _write_json_atomic(ws_root / "company.json", company_payload)
    _write_json_atomic(ws_root / ".mcp.json", _build_mcp_config(eng_root, ws_root))
    _write_json_atomic(ws_root / ".claude" / "settings.json", _build_claude_settings(eng_root, ws_root))

    so_phien_path = ws_root / "ops" / "so-phien.md"
    if not so_phien_path.exists():
        _write_text_nfc(
            so_phien_path,
            _render_so_phien_md(clean_slug, clean_name, ws_root, engine_root=eng_root),
        )

    current_rules_path = ws_root / "CURRENT_RULES.md"
    if not current_rules_path.exists():
        _write_text_nfc(
            current_rules_path,
            _render_current_rules_md(clean_slug, clean_name, industry_template, roster_preset),
        )

    secret_path = get_company_secret_env_path(clean_slug)
    if not secret_path.exists():
        _write_text_nfc(
            secret_path,
            f"# External secrets for {clean_slug} (stored strictly outside workspace)\n",
        )
        if os.name != "nt":
            try:
                os.chmod(secret_path, 0o600)
            except OSError:
                pass

    initial_active_slugs: list[str] = (
        [*CORE_ROLE_SLUGS, *modules] if roster_preset == "modular_v5" else list(modules)
    )
    sync_result = sync_role_files_to_workspace(
        ws_root,
        eng_root,
        initial_active_slugs,
        copy_constitution=(roster_preset == "modular_v5"),
        copy_wiki_if_missing=(roster_preset == "modular_v5"),
        copy_forms_if_missing=(roster_preset == "modular_v5"),
        copy_external_registry_if_missing=(roster_preset == "modular_v5"),
        copy_ops_ledgers_if_missing=(roster_preset == "modular_v5"),
        copy_campaigns_if_missing=(roster_preset == "modular_v5"),
        copy_operator_guide_if_missing=(roster_preset == "modular_v5"),
    )

    registry = _load_registry()
    registry["engine_root"] = str(eng_root)
    existing_active = registry.get("active_company")
    if existing_active is None:
        registry["active_company"] = clean_slug
        status = "active"
    elif existing_active == clean_slug:
        status = "active"
    else:
        status = "paused"

    prev_entry = registry["companies"].get(clean_slug, {})
    registry["companies"][clean_slug] = {
        "slug": clean_slug,
        "display_name": clean_name,
        "workspace_path": nfc(str(ws_root)),
        "industry_template": industry_template,
        "roster_preset": roster_preset,
        "enabled_modules": modules,
        "status": status,
        "engine_version": ENGINE_VERSION,
        "created_at": prev_entry.get("created_at", now),
        "last_switched_at": now if status == "active" else prev_entry.get("last_switched_at"),
    }
    _write_json_atomic(_registry_file_path(), registry)

    return {
        "ok": True,
        "slug": clean_slug,
        "display_name": clean_name,
        "workspace_path": nfc(str(ws_root)),
        "industry_template": industry_template,
        "roster_preset": roster_preset,
        "enabled_modules": modules,
        "engine_root": str(eng_root),
        "status": status,
        "active_company": registry["active_company"],
        "secret_env_path": str(secret_path),
        "template_sync": sync_result,
    }


def switch_active_company(slug: str) -> dict[str, Any]:
    """Đổi công ty chính (giữ `:8080`/`:3100`) sang `slug`, checkpoint WAL công ty chính cũ.

    Máy chạy một công ty: công ty cũ thành `paused`, như trước nay. Máy đang chạy nhiều công ty cùng lúc: chỉ đổi công ty
    chính, các công ty kia (kể cả công ty chính cũ) vẫn chạy, mỗi công ty cặp cổng riêng.
    """
    from .nhieu_cong_ty import bat, dang_chay

    clean_slug = _validate_slug(slug)
    registry = _load_registry()
    companies = registry["companies"]
    if clean_slug not in companies:
        raise KeyError(f"Company workspace not registered: {clean_slug}")

    prev_slug = registry.get("active_company")
    chay = [c.ma for c in dang_chay(registry)]
    giu_chay = chay if len(chay) > 1 else []
    wal_checkpointed = False
    if prev_slug and prev_slug != clean_slug and prev_slug in companies:
        prev_ws = Path(companies[prev_slug]["workspace_path"])
        wal_checkpointed = _checkpoint_workspace_wal(prev_ws)

    for other_slug, entry in companies.items():
        if other_slug != clean_slug and other_slug not in giu_chay and isinstance(entry, dict):
            entry["status"] = "paused"

    now = _now_iso()
    target = companies[clean_slug]
    target["status"] = "active"
    target["last_switched_at"] = now
    registry["active_company"] = clean_slug
    _write_json_atomic(_registry_file_path(), registry)
    if prev_slug and prev_slug != clean_slug and prev_slug in giu_chay:
        bat(prev_slug)  # công ty chính cũ rời `:8080`: nhận cặp cổng riêng

    runtime_env_refreshed = False
    truc_ban_settings_added = False
    eng_for_target = target.get("engine_root") or registry.get("engine_root")
    if eng_for_target:
        try:
            runtime_env_refreshed = refresh_workspace_runtime_env(
                Path(target["workspace_path"]), Path(eng_for_target)
            )
        except OSError:
            runtime_env_refreshed = False
        try:
            truc_ban_settings_added = ensure_truc_ban_settings(Path(target["workspace_path"]), Path(eng_for_target))
        except OSError:
            truc_ban_settings_added = False

    return {
        "ok": True,
        "runtime_env_refreshed": runtime_env_refreshed,
        "truc_ban_settings_added": truc_ban_settings_added,
        "active_company": clean_slug,
        "previous_company": prev_slug,
        "workspace_path": target["workspace_path"],
        "secret_env_path": str(get_company_secret_env_path(clean_slug)),
        "wal_checkpointed": wal_checkpointed,
    }


def pause_active_company() -> dict[str, Any]:
    """Tạm dừng mọi công ty đang chạy (checkpoint WAL từng công ty) và bỏ trống `active_company`."""
    registry = _load_registry()
    companies = registry["companies"]
    prev_slug = registry.get("active_company")
    wal_checkpointed = False

    if prev_slug and prev_slug in companies:
        prev_ws = Path(companies[prev_slug]["workspace_path"])
        wal_checkpointed = _checkpoint_workspace_wal(prev_ws)
        companies[prev_slug]["status"] = "paused"
    for slug, entry in companies.items():
        if slug != prev_slug and isinstance(entry, dict) and entry.get("status") == "active":
            _checkpoint_workspace_wal(Path(entry["workspace_path"]))
            entry["status"] = "paused"

    registry["active_company"] = None
    _write_json_atomic(_registry_file_path(), registry)

    return {
        "ok": True,
        "active_company": None,
        "previous_company": prev_slug,
        "wal_checkpointed": wal_checkpointed,
    }


def list_registered_companies() -> dict[str, Any]:
    """Return the parsed host registry (`engine_root`, `active_company`, `companies`)."""
    return _load_registry()
