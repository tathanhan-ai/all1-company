"""
3-Way Diff Safe Company Workspace Upgrade Engine (`ai_office.workspace_upgrade`)
================================================================================
Safely upgrades managed template files inside an isolated per-company workspace
(`CLAUDE.md`, active/installed `.claude/agents/*.md`, core/active-module/lifecycle
`.claude/skills/**`, `forms/*.md`, and `ops/danh-muc/<active_module>.md`) by comparing 3 sources
with normalized UTF-8 NFC + LF SHA-256:
  1. Current workspace file (`<ws>/<rel_path>`)
  2. Baseline snapshot (`<ws>/luu-tru/khuon-goc/<rel_path>`)
  3. New Engine template (`<engine_root>/templates/...`)

Hard safety invariants:
- Rejects upgrading `engine_root` over itself (`ws_root == eng_root` or overlapping roots).
- Enforces role slug validation, `approved_paths` containment, and managed-scope checks.
- NEVER touches `wiki/*.md`, `.memory/office_brain.db`, `CURRENT_RULES.md`,
  `company.json`, `ops/so-phien.md`, `ops/DECISIONS.md`, or external secrets.
- Ignores ONLY the top-level YAML frontmatter `model:` line on `.claude/agents/*.md`
  during 3-way hashing, and preserves the company's existing `model:` value verbatim
  when applying an upgrade to an agent profile. Exception: roles in
  `roster_catalog.FIXED_MODEL_ROLES` (e.g. `san-xuat` -> opus) get the Engine's fixed model,
  even when the rest of the profile is identical or custom-modified (only the `model:` line changes).
- Always creates a non-clobbering backup in `luu-tru/truoc-nang-cap-<YYMMDD>/`.
- Never fabricates baselines for skipped `custom_modified` or `unknown` files.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import Any

from .roster_catalog import CANONICAL_ROLE_BY_SLUG, CORE_ROLE_SLUGS, FIXED_MODEL_ROLES, resolve_canonical_slug
from .text_vn import nfc
from .thay_tep import thay_tep
from .version import read_engine_version
from .workspace_manager import _SLUG_RE, _TEXT_TEMPLATE_SUFFIXES

_UPGRADE_TEXT_SUFFIXES: frozenset[str] = _TEXT_TEMPLATE_SUFFIXES | frozenset(
    {".py", ".js", ".ts", ".tsx", ".css", ".html", ".srt", ".csv", ".svg"}
)
# Biểu mẫu của các bản trước 5.3.85 chép vào công ty mà không kèm bản gốc trong `luu-tru/khuon-goc/`. Mã băm (16 ký tự đầu)
# của mọi bản từng phát hành: tệp còn khớp một mã ở đây là chưa ai sửa tay nên thay được; không khớp thì giữ nguyên.
_BIEU_MAU_TUNG_PHAT_HANH: frozenset[str] = frozenset({
    "cc4128e2f6155257",  # ban-chung-muc-tieu
    "b08776eb8adc8260", "d099dd1de0e393ad",  # bao-cao-ngay
    "9cb3f8773b161c38",  # bao-cao-tuan
    "c60c6ceb2468dc3c",  # de-xuat-skill
    "c58bdcd148e9250d",  # goi-ban-giao
    "43b3ea48cacfd2e6", "67e7e921a5b4370f", "798a577856a9ef8c", "a03bd061d8a34979",  # ho-so-nhan-su
    "062509e39ba800bd",  # khao-sat-thuong-hieu
    "45e255f464c3c27e",  # lich-6-thong-tin
    "f7d1a45eaf7d8584",  # muc-tieu-6-dong
    "bc18c0d35a671667", "be26eaa7564114a4", "d8e51c4728e328ec",  # phieu-viec
    "ae23274e474567c5", "febbd1dcf4bf919a",  # quyet-dinh
})
_TOP_LEVEL_MODEL_LINE_RE = re.compile(r"^model[ \t]*:[ \t]*(.*)$")

_PROTECTED_REL_PREFIXES: tuple[str, ...] = (
    "wiki/",
    ".memory/",
    "luu-tru/",
    "secrets/",
    "campaigns/",
    "ops/mau/",
)
_PROTECTED_REL_EXACT: frozenset[str] = frozenset(
    {
        "CURRENT_RULES.md",
        "HUONG-DAN-NGUOI-VAN-HANH.md",
        "company.json",
        "ops/bots.md",
        "ops/lich-chay.md",
        "ops/so-ky-nang.md",
        "ops/mo-hinh.md",
        "ops/so-phien.md",
        "ops/tien-do-trien-khai.md",
        "ops/DECISIONS.md",
        "ops/phien-ban.md",
        "ops/TRUST_LADDER.md",
        "ops/STATE.md",
        "ops/FACT_LEDGER.md",
        "ops/phien-tu-dong.jsonl",
        ".env",
        ".env.local",
        ".env.production",
    }
)
_PROTECTED_REL_PREFIXES_LOWER: tuple[str, ...] = tuple(p.lower() for p in _PROTECTED_REL_PREFIXES)
_PROTECTED_REL_EXACT_LOWER: frozenset[str] = frozenset(p.lower() for p in _PROTECTED_REL_EXACT)


def _now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def _assert_contained(path: Path, root: Path, label: str) -> Path:
    resolved = path.resolve()
    resolved_root = root.resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"{label} path escapes allowed root: {resolved} not inside {resolved_root}")
    return resolved


_PROTECTED_SKILL_OVERLAY_RE = re.compile(r"^\.claude/skills/[^/]+/rieng-cong-ty\.md$", flags=re.IGNORECASE)


def _assert_not_protected(rel_path: str) -> None:
    clean = nfc(rel_path).strip().replace("\\", "/")
    lowered = clean.lower()
    if (
        lowered in _PROTECTED_REL_EXACT_LOWER
        or any(lowered.startswith(pref) for pref in _PROTECTED_REL_PREFIXES_LOWER)
        or bool(_PROTECTED_SKILL_OVERLAY_RE.match(clean))
    ):
        raise ValueError(f"Protected workspace path cannot be modified by upgrade: {clean!r}")


def _validate_role_slug(raw_slug: str, label: str = "role slug") -> str:
    clean = resolve_canonical_slug(str(raw_slug))
    if not _SLUG_RE.fullmatch(clean):
        raise ValueError(
            f"Invalid {label} {raw_slug!r}; expected lowercase ASCII kebab/snake identifier."
        )
    return clean


def _validate_roots(workspace_path: Path, engine_root: Path) -> tuple[Path, Path, Path]:
    ws_root = Path(workspace_path).expanduser().resolve()
    eng_root = Path(engine_root).expanduser().resolve()
    templates_root = (eng_root / "templates").resolve()

    if (
        ws_root == eng_root
        or os.path.normcase(str(ws_root)) == os.path.normcase(str(eng_root))
        or eng_root.is_relative_to(ws_root)
        or ws_root.is_relative_to(templates_root)
        or ((ws_root / "src" / "ai_office").is_dir() and (ws_root / "templates").is_dir())
    ):
        raise ValueError(
            f"Cannot upgrade engine_root over itself (workspace_path={ws_root}, engine_root={eng_root})."
        )

    if not templates_root.is_dir():
        raise FileNotFoundError(f"Engine templates directory not found: {templates_root}")
    if not ws_root.is_dir():
        raise FileNotFoundError(f"Company workspace directory not found: {ws_root}")
    return ws_root, eng_root, templates_root


def _is_text_file(path: Path) -> bool:
    return path.suffix.lower() in _UPGRADE_TEXT_SUFFIXES


def _read_normalized_text(path: Path) -> str:
    raw = path.read_bytes()
    if raw.startswith(b"\xef\xbb\xbf"):
        raw = raw[3:]
    text = raw.decode("utf-8")
    return nfc(text.replace("\r\n", "\n").replace("\r", "\n"))


def _read_normalized_bytes(path: Path) -> bytes:
    if _is_text_file(path):
        try:
            return _read_normalized_text(path).encode("utf-8")
        except UnicodeDecodeError:
            return path.read_bytes()
    return path.read_bytes()


def _write_text_nfc(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = nfc(text.replace("\r\n", "\n").replace("\r", "\n"))
    tmp_path = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp_path.write_bytes(normalized.encode("utf-8"))
        thay_tep(tmp_path, path)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def _frontmatter_end_index(lines: list[str]) -> int | None:
    if len(lines) < 3 or lines[0] != "---":
        return None
    for idx in range(1, len(lines)):
        if lines[idx].rstrip(" \t") == "---":
            return idx
    return None


def _extract_frontmatter_model(text: str) -> tuple[str | None, str | None]:
    """Return `(raw_model_value, clean_model_value)` from top-level YAML frontmatter `model:`."""
    lines = text.split("\n")
    end_idx = _frontmatter_end_index(lines)
    if end_idx is None:
        return None, None
    for idx in range(1, end_idx):
        match = _TOP_LEVEL_MODEL_LINE_RE.match(lines[idx])
        if match:
            raw_val = match.group(1).strip()
            if not raw_val:
                return None, None
            clean_val = raw_val.strip("'\"")
            return raw_val, (clean_val or None)
    return None, None


def _strip_frontmatter_model_for_hash(text: str) -> str:
    """Remove ONLY top-level YAML frontmatter `model:` lines before hashing an agent profile."""
    lines = text.split("\n")
    end_idx = _frontmatter_end_index(lines)
    if end_idx is None:
        return text
    kept_frontmatter = [
        line for line in lines[1:end_idx] if not _TOP_LEVEL_MODEL_LINE_RE.match(line)
    ]
    return "\n".join([lines[0], *kept_frontmatter, *lines[end_idx:]])


def _splice_frontmatter_model(template_text: str, raw_model_value: str) -> str:
    """Preserve `raw_model_value` verbatim in the upgraded agent template's top-level frontmatter."""
    lines = template_text.split("\n")
    end_idx = _frontmatter_end_index(lines)
    if end_idx is None:
        return template_text

    replaced = False
    for idx in range(1, end_idx):
        if _TOP_LEVEL_MODEL_LINE_RE.match(lines[idx]):
            lines[idx] = f"model: {raw_model_value}"
            replaced = True
            break
    if not replaced:
        lines.insert(end_idx, f"model: {raw_model_value}")
    return "\n".join(lines)


def _apply_fixed_model(ws_file: Path, fixed_model: Any) -> bool:
    """Rewrite only the `model:` line of an existing agent profile to the Engine's fixed model. True if changed."""
    if not fixed_model or not ws_file.is_file():
        return False
    text = _read_normalized_text(ws_file)
    _, current = _extract_frontmatter_model(text)
    if current == str(fixed_model):
        return False
    out = _splice_frontmatter_model(text, str(fixed_model))
    if out == text:
        return False
    _write_text_nfc(ws_file, out)
    return True


def _hash_file(path: Path, *, is_agent: bool) -> str:
    if _is_text_file(path):
        try:
            text = _read_normalized_text(path)
        except UnicodeDecodeError:
            return hashlib.sha256(path.read_bytes()).hexdigest()
        if is_agent:
            text = _strip_frontmatter_model_for_hash(text)
        return hashlib.sha256(text.encode("utf-8")).hexdigest()
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _load_company_config(ws_root: Path) -> dict[str, Any]:
    cfg_path = ws_root / "company.json"
    if not cfg_path.is_file():
        raise FileNotFoundError(
            f"Missing company.json in workspace ({ws_root}); initialize with `ai-office init-company` first."
        )
    raw = _read_normalized_text(cfg_path)
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError(f"company.json must contain a JSON object: {cfg_path}")
    return data


def _collect_managed_files(
    ws_root: Path,
    templates_root: Path,
) -> list[tuple[str, Path, bool]]:
    """Return sorted `(rel_posix_path, template_src_path, is_agent)` tuples managed for `ws_root`."""
    cfg = _load_company_config(ws_root)
    roster_preset = str(cfg.get("roster_preset") or "modular_v5").strip()

    raw_modules = cfg.get("enabled_modules")
    if raw_modules is None:
        raw_modules = []
    if not isinstance(raw_modules, list):
        raise ValueError("company.json['enabled_modules'] must be a list of module slugs.")

    enabled_modules: list[str] = []
    seen_modules: set[str] = set()
    for raw_mod in raw_modules:
        clean_mod = _validate_role_slug(str(raw_mod), label="module slug")
        if clean_mod not in seen_modules:
            seen_modules.add(clean_mod)
            enabled_modules.append(clean_mod)

    active_agent_slugs: list[str] = []
    seen_agents: set[str] = set()

    def _add_agent_slug(slug: str) -> None:
        if slug not in seen_agents:
            seen_agents.add(slug)
            active_agent_slugs.append(slug)

    if roster_preset == "modular_v5":
        for core_slug in CORE_ROLE_SLUGS:
            _add_agent_slug(core_slug)
    for mod_slug in enabled_modules:
        _add_agent_slug(mod_slug)

    installed_module_slugs: list[str] = list(enabled_modules)
    ws_agents_dir = ws_root / ".claude" / "agents"
    if ws_agents_dir.is_dir():
        for agent_file in sorted(ws_agents_dir.glob("*.md")):
            stem = nfc(agent_file.stem).strip()
            if (
                stem in CANONICAL_ROLE_BY_SLUG
                and (templates_root / "agents" / f"{stem}.md").is_file()
            ):
                _add_agent_slug(stem)
                if stem not in CORE_ROLE_SLUGS and stem not in installed_module_slugs:
                    installed_module_slugs.append(stem)

    managed: dict[str, tuple[Path, bool]] = {}

    def _register(rel_path: str, src_path: Path, *, is_agent: bool = False) -> None:
        norm_rel = PurePosixPath(nfc(rel_path).replace("\\", "/")).as_posix()
        _assert_not_protected(norm_rel)
        resolved_src = _assert_contained(src_path, templates_root, "Template source")
        _assert_contained(ws_root / norm_rel, ws_root, "Workspace managed file")
        # Deduplicate strictly by target rel_path (first registrant wins)
        if resolved_src.is_file() and norm_rel not in managed:
            managed[norm_rel] = (resolved_src, is_agent)

    # 1. Constitution: templates/LUAT-CHUNG.md -> CLAUDE.md
    luat_chung = templates_root / "LUAT-CHUNG.md"
    if luat_chung.is_file() and (roster_preset == "modular_v5" or (ws_root / "CLAUDE.md").is_file()):
        _register("CLAUDE.md", luat_chung)

    # 1b. Operational forms: templates/forms/*.md -> forms/*.md
    forms_tpl_dir = templates_root / "forms"
    if forms_tpl_dir.is_dir() and (roster_preset == "modular_v5" or (ws_root / "forms").is_dir()):
        for form_src in sorted(forms_tpl_dir.glob("*.md")):
            _register(f"forms/{form_src.name}", form_src)

    # 2. Active & installed canonical role agent profiles: .claude/agents/<slug>.md
    agents_tpl_dir = templates_root / "agents"
    for slug in active_agent_slugs:
        agent_src = agents_tpl_dir / f"{slug}.md"
        if agent_src.is_file():
            _register(f".claude/agents/{slug}.md", agent_src, is_agent=True)

    # 3a. Core skills: templates/skills/<skill>/<rel> -> .claude/skills/<skill>/<rel>
    #     (`autovideo` is managed selectively ONLY when `san-xuat` is enabled/installed)
    core_slug_set = set(CORE_ROLE_SLUGS)
    has_core_role = roster_preset == "modular_v5" or any(
        s in core_slug_set for s in active_agent_slugs
    )
    san_xuat_active = "san-xuat" in active_agent_slugs
    core_skills_dir = templates_root / "skills"
    if core_skills_dir.is_dir() and has_core_role:
        for skill_dir in sorted(
            p for p in core_skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
        ):
            if skill_dir.name == "autovideo" and not san_xuat_active:
                continue
            for src_file in sorted(p for p in skill_dir.rglob("*") if p.is_file()):
                rel_sub = src_file.relative_to(skill_dir).as_posix()
                _register(f".claude/skills/{skill_dir.name}/{rel_sub}", src_file)

    if san_xuat_active and not has_core_role:
        av_dir = core_skills_dir / "autovideo"
        if av_dir.is_dir() and (av_dir / "SKILL.md").is_file():
            for src_file in sorted(p for p in av_dir.rglob("*") if p.is_file()):
                rel_sub = src_file.relative_to(av_dir).as_posix()
                _register(f".claude/skills/autovideo/{rel_sub}", src_file)

    # 3b & 4. Active module skills & active module catalogs
    modules_tpl_dir = templates_root / "modules"
    if modules_tpl_dir.is_dir():
        for mod_slug in installed_module_slugs:
            mod_dir = _assert_contained(modules_tpl_dir / mod_slug, templates_root, "Module template dir")
            if not mod_dir.is_dir():
                continue
            mod_skills_dir = mod_dir / "skills"
            if mod_skills_dir.is_dir():
                for skill_dir in sorted(
                    p for p in mod_skills_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
                ):
                    for src_file in sorted(p for p in skill_dir.rglob("*") if p.is_file()):
                        rel_sub = src_file.relative_to(skill_dir).as_posix()
                        _register(f".claude/skills/{skill_dir.name}/{rel_sub}", src_file)
            danh_muc_src = mod_dir / "DANH-MUC-SKILL.md"
            if danh_muc_src.is_file():
                _register(f"ops/danh-muc/{mod_slug}.md", danh_muc_src)

    # 3c. Non-colliding lifecycle skills: templates/lifecycle-skills/<lifecycle>/<rel>
    # (core skills registered first, so templates/skills/xuat-tai-lieu owns .claude/skills/xuat-tai-lieu)
    lifecycle_tpl_dir = templates_root / "lifecycle-skills"
    if lifecycle_tpl_dir.is_dir() and has_core_role:
        for lc_dir in sorted(
            p for p in lifecycle_tpl_dir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
        ):
            for src_file in sorted(p for p in lc_dir.rglob("*") if p.is_file()):
                rel_sub = src_file.relative_to(lc_dir).as_posix()
                _register(f".claude/skills/{lc_dir.name}/{rel_sub}", src_file)

    return [(rel, src, is_agent) for rel, (src, is_agent) in sorted(managed.items())]


def _normalize_approved_paths(
    ws_root: Path,
    approved_paths: list[str] | None,
    managed_rel_paths: set[str],
) -> set[str]:
    approved_set: set[str] = set()
    for raw in approved_paths or []:
        if not isinstance(raw, str):
            raise ValueError(f"Approved path must be a string, got {type(raw).__name__}")
        clean = nfc(raw).strip()
        if not clean or "\x00" in clean:
            raise ValueError(f"Invalid path in approved_paths: {raw!r}")
        norm = clean.replace("\\", "/")
        if Path(clean).is_absolute() or norm.startswith("/") or ":" in norm:
            raise ValueError(f"Absolute or drive-qualified path not allowed in approved_paths: {raw!r}")
        posix = PurePosixPath(norm)
        if not posix.parts or any(part in ("", ".", "..") for part in posix.parts):
            raise ValueError(f"Path traversal not allowed in approved_paths: {raw!r}")
        norm_rel = posix.as_posix()
        _assert_not_protected(norm_rel)
        _assert_contained(ws_root / norm_rel, ws_root, "Approved path")
        if norm_rel not in managed_rel_paths:
            raise ValueError(f"Approved path is not in managed upgrade scope: {raw!r}")
        approved_set.add(norm_rel)
    return approved_set


def _create_backup_dir(ws_root: Path, now: dt.datetime) -> Path:
    luu_tru = ws_root / "luu-tru"
    luu_tru.mkdir(parents=True, exist_ok=True)
    yymmdd = now.strftime("%y%m%d")
    hhmmss = now.strftime("%H%M%S")

    base_name = f"truoc-nang-cap-{yymmdd}"
    candidates = [base_name, f"{base_name}-{hhmmss}"]

    backup_dir: Path | None = None
    for name in candidates:
        target = luu_tru / name
        try:
            target.mkdir(parents=True, exist_ok=False)
            backup_dir = target
            break
        except FileExistsError:
            continue

    if backup_dir is None:
        counter = 2
        while True:
            target = luu_tru / f"{base_name}-{hhmmss}-{counter}"
            try:
                target.mkdir(parents=True, exist_ok=False)
                backup_dir = target
                break
            except FileExistsError:
                counter += 1

    _assert_contained(backup_dir, luu_tru, "Backup dir")

    claude_md = ws_root / "CLAUDE.md"
    if claude_md.is_file():
        shutil.copy2(claude_md, backup_dir / "CLAUDE.md")

    # transcript_archives: bản chép hội thoại vài trăm MB, không phải thứ nâng cấp đụng tới (mỗi lần nâng cấp chép lại
    # cả kho làm đầy ổ VPS, all1 11/12/2026).
    ignore_fn = shutil.ignore_patterns(".memory", "luu-tru", "__pycache__", "transcript_archives")
    for folder_name in (".claude", "ops", "forms"):
        src_dir = ws_root / folder_name
        if src_dir.is_dir():
            shutil.copytree(src_dir, backup_dir / folder_name, ignore=ignore_fn)

    return backup_dir


def _update_phien_ban_md(
    ws_root: Path,
    *,
    timestamp_iso: str,
    backup_dir: Path,
    applied: list[str],
    skipped: list[str],
    preserved_models: dict[str, str],
    engine_version: str,
) -> None:
    ops_dir = ws_root / "ops"
    ops_dir.mkdir(parents=True, exist_ok=True)
    pb_path = ops_dir / "phien-ban.md"
    backup_rel = backup_dir.resolve().relative_to(ws_root.resolve()).as_posix()

    skipped_cell = (
        f"{len(skipped)} ({', '.join(f'`{p}`' for p in skipped[:5])}"
        f"{'...' if len(skipped) > 5 else ''})"
        if skipped
        else "0"
    )
    model_note = (
        f" · giữ model: {', '.join(f'`{k}={v}`' for k, v in sorted(preserved_models.items()))}"
        if preserved_models
        else ""
    )
    history_header = [
        "| Ngày giờ (UTC) | Phiên bản Engine | Đã áp dụng | Đã giữ nguyên | Bản sao lưu |",
        "| :--- | :--- | ---: | :--- | :--- |",
    ]
    history_row = (
        f"| {timestamp_iso} | `{engine_version}` | {len(applied)}{model_note} "
        f"| {skipped_cell} | `{backup_rel}/` |"
    )

    info_lines = [
        "## Thông tin phiên bản",
        "",
        "| Mục | Giá trị |",
        "| :--- | :--- |",
        f"| Phiên bản hiện tại | `{engine_version}` |",
        f"| Lần nâng cấp gần nhất | {timestamp_iso} |",
        "| Bản gốc khuôn mẫu | `luu-tru/khuon-goc/` |",
        f"| Bản sao lưu gần nhất | `{backup_rel}/` |",
    ]

    if not pb_path.is_file():
        lines = [
            "# Phiên Bản & Tùy Biến Doanh Nghiệp (`ops/phien-ban.md`)",
            "",
            *info_lines,
            "",
            "## Thương hiệu đã tự sửa",
            "",
            "| Tệp / Hạng mục | Nội dung tùy biến | Mã duyệt | Ngày cập nhật |",
            "| :--- | :--- | :--- | :--- |",
            "",
            "## Lịch sử nâng cấp",
            "",
            *history_header,
            history_row,
            "",
        ]
        _write_text_nfc(pb_path, "\n".join(lines))
        return

    existing_lines = _read_normalized_text(pb_path).splitlines()

    # 1. Upsert `## Thông tin phiên bản` without disturbing `## Thương hiệu đã tự sửa`
    info_start: int | None = None
    for idx, line in enumerate(existing_lines):
        if line.strip().startswith("##") and "thông tin phiên bản" in line.strip().lower():
            info_start = idx
            break

    if info_start is not None:
        info_end = len(existing_lines)
        for j in range(info_start + 1, len(existing_lines)):
            if existing_lines[j].strip().startswith("## "):
                info_end = j
                break
        existing_lines[info_start:info_end] = [*info_lines, ""]
    else:
        insert_pos = 0
        for idx, line in enumerate(existing_lines):
            if line.strip().startswith("## "):
                insert_pos = idx
                break
        else:
            insert_pos = len(existing_lines)
        prefix_blank = [""] if insert_pos > 0 and existing_lines[insert_pos - 1].strip() else []
        existing_lines[insert_pos:insert_pos] = [*prefix_blank, *info_lines, ""]

    # 2. Append row to `## Lịch sử nâng cấp` (preserving all prior rows & `## Thương hiệu đã tự sửa`)
    hist_start: int | None = None
    for idx, line in enumerate(existing_lines):
        if line.strip().startswith("##") and "lịch sử nâng cấp" in line.strip().lower():
            hist_start = idx
            break

    if hist_start is None:
        if existing_lines and existing_lines[-1].strip():
            existing_lines.append("")
        existing_lines.extend(["## Lịch sử nâng cấp", "", *history_header, history_row])
    else:
        hist_end = len(existing_lines)
        for j in range(hist_start + 1, len(existing_lines)):
            if existing_lines[j].strip().startswith("## "):
                hist_end = j
                break

        cleaned_section: list[str] = []
        last_table_offset: int | None = None
        for line in existing_lines[hist_start + 1 : hist_end]:
            stripped = line.strip()
            if stripped.startswith("|") and "chưa có dữ liệu" in stripped.lower():
                continue
            if stripped.startswith("|"):
                last_table_offset = len(cleaned_section)
            cleaned_section.append(line)

        if last_table_offset is not None:
            cleaned_section.insert(last_table_offset + 1, history_row)
        else:
            cleaned_section = ["", *history_header, history_row, *cleaned_section]

        existing_lines[hist_start + 1 : hist_end] = cleaned_section

    _write_text_nfc(pb_path, "\n".join(existing_lines).rstrip("\n") + "\n")


def plan_company_upgrade(workspace_path: Path, engine_root: Path) -> dict[str, Any]:
    """Compute a dry-run 3-way diff upgrade plan for `workspace_path` against `engine_root`."""
    ws_root, eng_root, templates_root = _validate_roots(workspace_path, engine_root)
    baseline_root = ws_root / "luu-tru" / "khuon-goc"
    baseline_present = baseline_root.is_dir()

    managed = _collect_managed_files(ws_root, templates_root)
    counts: dict[str, int] = {
        "new": 0,
        "identical": 0,
        "replaceable": 0,
        "custom_modified": 0,
        "unknown": 0,
    }
    fixed_model_changes: dict[str, dict[str, str | None]] = {}
    items: list[dict[str, Any]] = []

    for rel_path, tpl_src, is_agent in managed:
        ws_file = _assert_contained(ws_root / rel_path, ws_root, "Workspace file")
        base_file = _assert_contained(baseline_root / rel_path, baseline_root, "Baseline file")

        h_tpl = _hash_file(tpl_src, is_agent=is_agent)
        preserved_model: str | None = None
        if is_agent and ws_file.is_file():
            _, preserved_model = _extract_frontmatter_model(_read_normalized_text(ws_file))

        if not ws_file.is_file():
            category = "new"
        else:
            h_ws = _hash_file(ws_file, is_agent=is_agent)
            if h_ws == h_tpl:
                category = "identical"
            elif not base_file.is_file():
                nguyen_goc = rel_path.startswith("forms/") and h_ws[:16] in _BIEU_MAU_TUNG_PHAT_HANH
                category = "replaceable" if nguyen_goc else "unknown"
            else:
                h_base = _hash_file(base_file, is_agent=is_agent)
                if h_ws == h_base and h_tpl != h_base:
                    category = "replaceable"
                else:
                    category = "custom_modified"

        fixed_model = FIXED_MODEL_ROLES.get(PurePosixPath(rel_path).stem) if is_agent else None
        if fixed_model and ws_file.is_file() and preserved_model != fixed_model:
            fixed_model_changes[PurePosixPath(rel_path).stem] = {"from": preserved_model, "to": fixed_model}

        counts[category] += 1
        items.append(
            {
                "rel_path": rel_path,
                "template_rel_path": tpl_src.resolve().relative_to(templates_root).as_posix(),
                "category": category,
                "is_agent": is_agent,
                "preserved_model": None if fixed_model else preserved_model,
                "fixed_model": fixed_model,
                "has_baseline": base_file.is_file(),
            }
        )

    return {
        "ok": True,
        "workspace_path": nfc(str(ws_root)),
        "engine_root": nfc(str(eng_root)),
        "baseline_present": baseline_present,
        "counts": counts,
        "items": items,
        "fixed_model_changes": fixed_model_changes,
    }


def _chuyen_phieu_khi_nang_cap(ws_root: Path) -> dict | None:
    """Chuyển phiếu cũ một lần; lỗi thì trả {"ok": False, "loi": ...}, phần nâng cấp vẫn ok."""
    store = None
    try:
        from .chuyen_phieu import chuyen_neu_can
        from .memory_store import OfficeMemoryStore
        from .office_ops import OfficeOperationsEngine

        store = OfficeMemoryStore(db_path=ws_root / ".memory" / "office_brain.db", office_root=ws_root, enable_neural=False)
        return chuyen_neu_can(OfficeOperationsEngine(store))
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "loi": f"Chuyển phiếu cũ lỗi ({type(exc).__name__}). Chạy tay: ai-office phieu chuyen-du-lieu."}
    finally:
        if store is not None:
            try:
                store.close()
            except Exception:  # noqa: BLE001
                pass


def apply_company_upgrade(
    workspace_path: Path,
    engine_root: Path,
    *,
    approved_paths: list[str] | None = None,
) -> dict[str, Any]:
    """Back up workspace rules/agents/skills/ops and safely apply 3-way diff upgrades."""
    ws_root, eng_root, templates_root = _validate_roots(workspace_path, engine_root)
    plan = plan_company_upgrade(ws_root, eng_root)
    managed_lookup = {rel: (src, is_agent) for rel, src, is_agent in _collect_managed_files(ws_root, templates_root)}
    approved_set = _normalize_approved_paths(ws_root, approved_paths, set(managed_lookup.keys()))

    baseline_root = ws_root / "luu-tru" / "khuon-goc"
    had_baseline_dir = baseline_root.is_dir()

    now = _now_utc()
    backup_dir = _create_backup_dir(ws_root, now)

    applied: list[str] = []
    skipped: list[str] = []
    preserved_models: dict[str, str] = {}
    fixed_models: dict[str, str] = {}

    for item in plan["items"]:
        rel_path = str(item["rel_path"])
        category = str(item["category"])
        tpl_src, is_agent = managed_lookup[rel_path]

        _assert_not_protected(rel_path)
        ws_file = _assert_contained(ws_root / rel_path, ws_root, "Workspace destination")
        base_file = _assert_contained(baseline_root / rel_path, baseline_root, "Baseline destination")
        _assert_contained(tpl_src, templates_root, "Template source")

        should_apply = category in ("new", "replaceable") or (
            category in ("custom_modified", "unknown") and rel_path in approved_set
        )

        if should_apply:
            if _is_text_file(tpl_src):
                tpl_text = _read_normalized_text(tpl_src)
                out_text = tpl_text
                fixed_model = FIXED_MODEL_ROLES.get(ws_file.stem) if is_agent else None
                if fixed_model:
                    out_text = _splice_frontmatter_model(tpl_text, fixed_model)
                    fixed_models[ws_file.stem] = fixed_model
                elif is_agent and ws_file.is_file():
                    raw_model, clean_model = _extract_frontmatter_model(_read_normalized_text(ws_file))
                    if raw_model and clean_model:
                        out_text = _splice_frontmatter_model(tpl_text, raw_model)
                        preserved_models[ws_file.stem] = clean_model
                _write_text_nfc(ws_file, out_text)
                _write_text_nfc(base_file, tpl_text)
            else:
                ws_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(tpl_src, ws_file)
                base_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(tpl_src, base_file)
            applied.append(rel_path)
        elif category == "identical":
            if is_agent and item.get("preserved_model") and ws_file.is_file():
                preserved_models[ws_file.stem] = str(item["preserved_model"])
            if _apply_fixed_model(ws_file, item.get("fixed_model")):
                fixed_models[ws_file.stem] = str(item["fixed_model"])
                applied.append(rel_path)
            # Backfill baseline only when baseline dir already exists AND normalized content is verified identical
            if had_baseline_dir and not base_file.is_file() and ws_file.is_file():
                if _hash_file(ws_file, is_agent=is_agent) == _hash_file(tpl_src, is_agent=is_agent):
                    base_file.parent.mkdir(parents=True, exist_ok=True)
                    base_file.write_bytes(_read_normalized_bytes(tpl_src))
        else:
            if is_agent and item.get("preserved_model") and ws_file.is_file():
                preserved_models[ws_file.stem] = str(item["preserved_model"])
            # custom_modified / unknown not explicitly approved -> never overwrite, never fabricate baseline.
            # A role with a fixed Engine model still gets its `model:` line (and nothing else) rewritten.
            if _apply_fixed_model(ws_file, item.get("fixed_model")):
                fixed_models[ws_file.stem] = str(item["fixed_model"])
            skipped.append(rel_path)

    # settings.json is never overwritten by templates (protected), but hooks of a newer engine are merged in.
    from .workspace_manager import ensure_truc_ban_settings, tro_lai_engine

    try:
        tro_lai_engine(ws_root, eng_root)
        settings_merged = ensure_truc_ban_settings(ws_root, eng_root)
    except OSError:
        settings_merged = False

    chuyen_phieu = _chuyen_phieu_khi_nang_cap(ws_root)

    _update_phien_ban_md(
        ws_root,
        timestamp_iso=now.isoformat(),
        backup_dir=backup_dir,
        applied=applied,
        skipped=skipped,
        preserved_models=preserved_models,
        engine_version=read_engine_version(eng_root),
    )

    return {
        "ok": True,
        "workspace_path": nfc(str(ws_root)),
        "engine_root": nfc(str(eng_root)),
        "backup_dir": nfc(str(backup_dir)),
        "applied": applied,
        "skipped": skipped,
        "settings_merged": settings_merged,
        "chuyen_phieu": chuyen_phieu,
        "preserved_models": preserved_models,
        "fixed_models": fixed_models,
        "counts": plan["counts"],
    }
