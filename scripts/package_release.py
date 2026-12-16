#!/usr/bin/env python3
"""Commercial `.zip` release packager and clean plugin stager for VanPhongAI OS (`scripts/package_release.py`).

Builds a deterministic, leak-free commercial delivery archive under
`VanPhongAI-v<version>/` with a sibling `.sha256` checksum file, or stages
a clean commercial plugin directory via `--extract-to <dir>`.

Uses only the Python standard library and delegates template validation to
`scripts/validate_templates.py`.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path
from typing import Any

try:
    import tomllib  # Python 3.11+ stdlib
except ModuleNotFoundError:  # pragma: no cover
    tomllib = None  # type: ignore[assignment]

REPO_ROOT = Path(__file__).resolve().parents[1]

ROOT_FILES: tuple[str, ...] = (
    "CAI-DAT-NHANH.cmd",
    "Makefile",
    "README.md",
    "THIRD-PARTY-NOTICES.md",
    "pyproject.toml",
    ".gitattributes",
)
OPTIONAL_ROOT_FILES: tuple[str, ...] = (
    "CAP-NHAT.cmd",
    "KHOI-DONG-VAN-PHONG.cmd",
    "KHOI-PHUC-BO-NHO.cmd",
)

INCLUDE_DIRS: tuple[str, ...] = (
    ".claude-plugin",
    "LICENSES",
    "bin",
    "src",
    "mcp",
    "templates",
    "deploy/vps",
    "deploy/windows-vps",
)

PIXEL_OFFICE_FILES: tuple[str, ...] = ("pixel-office/package.json",)
PIXEL_OFFICE_OPTIONAL_FILES: tuple[str, ...] = ("pixel-office/package-lock.json",)
PIXEL_OFFICE_DIST_DIR = "pixel-office/dist"
# Bản dựng pixel-office cũ (dist/ không nằm trong git) thì không đóng gói: máy chủ phải chuyển tiêu đề chủ shop,
# trang web phải có thẻ Tuần này, máy chủ phải ký lời duyệt quảng cáo của chủ (X-VanPhong-Ky).
# Chạy `npm run build` ở gốc pixel-office trước khi đóng gói.
PIXEL_BUILD_MARKERS: tuple[tuple[str, str], ...] = (
    ("pixel-office/dist/cli.js", "x-vanphong-chu"),
    ("pixel-office/dist/cli.js", "x-vanphong-ky"),
    ("pixel-office/dist/webview", "Tuần này"),
)

REQUIRED_PREFLIGHT_FILES: tuple[str, ...] = (
    ".claude-plugin/marketplace.json",
    ".claude-plugin/plugin.json",
    "CAI-DAT-NHANH.cmd",
    "Makefile",
    "README.md",
    "THIRD-PARTY-NOTICES.md",
    "pyproject.toml",
    ".gitattributes",
    "pixel-office/package.json",
    "pixel-office/dist/cli.js",
    "pixel-office/dist/webview/index.html",
    "pixel-office/dist/hooks/claude-hook.js",
    "pixel-office/dist/hooks/claude-statusline.js",
    "pixel-office/dist/pty-host.js",
    "pixel-office/dist/assets/default-layout-1.json",
    "pixel-office/dist/assets/default-layout-2.json",
)

REQUIRED_AUDIT_ENTRIES: tuple[str, ...] = (
    ".claude-plugin/marketplace.json",
    ".claude-plugin/plugin.json",
    "CAI-DAT-NHANH.cmd",
    "Makefile",
    "README.md",
    "THIRD-PARTY-NOTICES.md",
    "LICENSES/Apache-2.0.txt",
    "pyproject.toml",
    ".gitattributes",
    "bin/ai-office.cmd",
    "src/ai_office/cli.py",
    "mcp/office_memory_mcp.py",
    "deploy/vps/install-vps.sh",
    "deploy/vps/systemd/ai-office-tunnel.service",
    "deploy/vps/zero-trust/setup-cloudflare-tunnel.sh",
    "deploy/windows-vps/cai-dat.ps1",
    "deploy/windows-vps/cai-dat.sh",
    "templates/LUAT-CHUNG.md",
    "pixel-office/package.json",
    "pixel-office/dist/cli.js",
    "pixel-office/dist/webview/index.html",
    "pixel-office/dist/hooks/claude-hook.js",
    "pixel-office/dist/hooks/claude-statusline.js",
    "pixel-office/dist/pty-host.js",
    "pixel-office/dist/assets/default-layout-1.json",
    "pixel-office/dist/assets/default-layout-2.json",
    "vanphong-ai-plugin.zip",
)

# VPS-04: generated flat-root plugin archive for the Claude Desktop "Upload plugin" dialog.
PLUGIN_ZIP_REL = "vanphong-ai-plugin.zip"

FORBIDDEN_DIR_SEGMENTS_ANYWHERE: frozenset[str] = frozenset(
    {
        ".git",
        ".venv",
        ".memory",
        ".superpowers",
        "node_modules",
        "tests",
        "verification",
        "research",
        "tasks",
        "departments",
        ".claude",
        "__pycache__",
        "secrets",
        ".pytest_cache",
    }
)

FORBIDDEN_TOP_LEVEL_DIRS: frozenset[str] = frozenset(
    {
        "agents",
        "campaigns",
        "ops",
        "wiki",
        "dist",
    }
)

FORBIDDEN_TOP_LEVEL_FILES: frozenset[str] = frozenset(
    {
        "claude.md",
        ".mcp.json",
    }
)

FORBIDDEN_EXACT_REL_PATHS: frozenset[str] = frozenset(
    {
        "pixel-office/dist/extension.js",
    }
)

FORBIDDEN_SUFFIXES: frozenset[str] = frozenset(
    {
        ".pyc",
        ".pyo",
        ".map",
        ".env",
        ".bak",
        ".tmp",
        ".db",
        ".key",
        ".pem",
        ".lock",
    }
)

FORBIDDEN_FILENAMES: frozenset[str] = frozenset(
    {
        ".ds_store",
        "thumbs.db",
    }
)

DETERMINISTIC_ZIP_TIME: tuple[int, int, int, int, int, int] = (2026, 1, 1, 0, 0, 0)
PYPROJECT_VERSION_RE = re.compile(r'^\s*version\s*=\s*["\']([^"\']+)["\']', re.MULTILINE)


def read_release_version(repo_root: Path) -> str:
    """Read release version from `pyproject.toml`, falling back to `.claude-plugin/plugin.json`."""
    pyproject_path = repo_root / "pyproject.toml"
    if pyproject_path.is_file():
        raw_text = pyproject_path.read_text(encoding="utf-8")
        if tomllib is not None:
            try:
                data = tomllib.loads(raw_text)
                ver = str(data.get("project", {}).get("version", "")).strip()
                if ver:
                    return ver
            except Exception:
                pass
        match = PYPROJECT_VERSION_RE.search(raw_text)
        if match and match.group(1).strip():
            return match.group(1).strip()

    plugin_path = repo_root / ".claude-plugin" / "plugin.json"
    if plugin_path.is_file():
        data = json.loads(plugin_path.read_text(encoding="utf-8"))
        ver = str(data.get("version", "")).strip()
        if ver:
            return ver

    raise ValueError("Unable to determine release version from pyproject.toml or .claude-plugin/plugin.json")


def _load_validate_template_tree(repo_root: Path):
    script_path = repo_root / "scripts" / "validate_templates.py"
    if not script_path.is_file():
        raise FileNotFoundError(f"Missing template validator: {script_path}")
    spec = importlib.util.spec_from_file_location("vanphongai_validate_templates", script_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load validator module from {script_path}")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_template_tree


def _is_link_or_junction(target: Path) -> bool:
    """Return True if `target` is a symlink or Windows NTFS junction."""
    if target.is_symlink():
        return True
    is_junc = getattr(target, "is_junction", None)
    if callable(is_junc):
        try:
            return bool(is_junc())
        except OSError:
            return False
    return False


def _assert_safe_repo_path(root_resolved: Path, target: Path, rel_label: str) -> Path:
    """Reject symlinks, NTFS junctions, and any path resolving outside `root_resolved`."""
    if _is_link_or_junction(target):
        raise ValueError(f"Symlink or junction rejected in release source: {rel_label}")
    cur = target
    while cur != root_resolved:
        if _is_link_or_junction(cur):
            raise ValueError(f"Symlink or junction ancestor rejected in release source: {rel_label}")
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    resolved = target.resolve()
    if not resolved.is_relative_to(root_resolved):
        raise ValueError(f"Path escape outside repository root rejected: {rel_label} -> {resolved}")
    return resolved


def is_forbidden_rel_path(rel_posix: str) -> str | None:
    """Return a non-empty reason string if `rel_posix` (repo-relative POSIX path) is forbidden."""
    if not rel_posix or rel_posix.startswith("/") or "\\" in rel_posix:
        return "invalid_path"

    raw_parts = rel_posix.split("/")
    for part in raw_parts:
        if not part or part == ".":
            return f"invalid_segment:{part!r}"
        if part == "..":
            return "forbidden_parent_traversal"

    parts = raw_parts
    lower_rel = rel_posix.lower()
    if lower_rel in FORBIDDEN_EXACT_REL_PATHS:
        return f"forbidden_exact_path:{rel_posix}"

    if len(parts) == 1 and parts[0].lower() in FORBIDDEN_TOP_LEVEL_FILES:
        return f"forbidden_top_level_file:{parts[0]}"

    if parts[0].lower() in FORBIDDEN_TOP_LEVEL_DIRS:
        return f"forbidden_top_level:{parts[0]}"

    for idx, part in enumerate(parts):
        lower = part.lower()
        if part in FORBIDDEN_DIR_SEGMENTS_ANYWHERE or lower in FORBIDDEN_DIR_SEGMENTS_ANYWHERE:
            return f"forbidden_segment:{part}"
        if lower.endswith(".egg-info"):
            return f"forbidden_egg_info:{part}"
        if part == "dist" and not (idx == 1 and parts[0] == "pixel-office"):
            return f"forbidden_dist:{rel_posix}"

    filename = parts[-1]
    lower_name = filename.lower()
    if lower_name in FORBIDDEN_FILENAMES:
        return f"forbidden_filename:{filename}"
    if lower_name == ".env" or lower_name.startswith(".env.") or lower_name.endswith(".env"):
        return f"forbidden_env_file:{filename}"
    for suffix in FORBIDDEN_SUFFIXES:
        if lower_name.endswith(suffix):
            return f"forbidden_suffix:{suffix}"

    return None


def _collect_dir_files(root_resolved: Path, rel_dir: str) -> list[str]:
    base = root_resolved / rel_dir
    if _is_link_or_junction(base):
        raise ValueError(f"Symlink or junction directory rejected in release source: {rel_dir}")
    if not base.is_dir():
        raise FileNotFoundError(f"Required commercial directory missing: {rel_dir}")
    _assert_safe_repo_path(root_resolved, base, rel_dir)

    collected: list[str] = []
    for root, dirs, files in os.walk(base, topdown=True, followlinks=False):
        root_path = Path(root)
        pruned_dirs: list[str] = []
        for d in sorted(dirs):
            dpath = root_path / d
            rel_sub = dpath.relative_to(root_resolved).as_posix()
            if is_forbidden_rel_path(rel_sub) is not None:
                continue
            _assert_safe_repo_path(root_resolved, dpath, rel_sub)
            pruned_dirs.append(d)
        dirs[:] = pruned_dirs

        for fname in sorted(files):
            fpath = root_path / fname
            rel_posix = fpath.relative_to(root_resolved).as_posix()
            if _is_link_or_junction(fpath):
                raise ValueError(f"Symlink or junction file rejected in release source: {rel_posix}")
            if is_forbidden_rel_path(rel_posix) is not None:
                continue
            _assert_safe_repo_path(root_resolved, fpath, rel_posix)
            collected.append(rel_posix)
    return collected


def _collect_git_tracked_files(root_resolved: Path, pathspecs: tuple[str, ...]) -> list[str] | None:
    """Return tracked POSIX paths via `git ls-files -z`, or `None` if repo is not Git-backed."""
    if not (root_resolved / ".git").exists():
        return None
    git_exe = shutil.which("git")
    if not git_exe:
        return None

    proc = subprocess.run(
        [git_exe, "-C", str(root_resolved), "ls-files", "-z", "--", *pathspecs],
        capture_output=True,
        check=False,
    )
    if proc.returncode != 0:
        return None

    raw_items = [item.decode("utf-8", errors="surrogateescape") for item in proc.stdout.split(b"\x00") if item]
    collected: list[str] = []
    for rel in raw_items:
        rel_posix = rel.replace("\\", "/")
        fpath = root_resolved / rel_posix
        if not fpath.exists() and not fpath.is_symlink():
            continue
        _assert_safe_repo_path(root_resolved, fpath, rel_posix)
        if not fpath.is_file():
            continue
        if is_forbidden_rel_path(rel_posix) is None:
            collected.append(rel_posix)
    return collected


def collect_release_files(repo_root: Path) -> list[str]:
    """Collect and deterministically sort all repo-relative POSIX paths for the commercial release."""
    root_resolved = Path(repo_root).resolve()

    # Validate explicit root files and directories for symlinks / junctions / escapes before collecting
    for rel in (*ROOT_FILES, *PIXEL_OFFICE_FILES):
        fpath = root_resolved / rel
        if _is_link_or_junction(fpath):
            raise ValueError(f"Symlink or junction rejected in release source: {rel}")
        if not fpath.is_file():
            raise FileNotFoundError(f"Missing required release file: {rel}")
        _assert_safe_repo_path(root_resolved, fpath, rel)

    for rel in (*OPTIONAL_ROOT_FILES, *PIXEL_OFFICE_OPTIONAL_FILES):
        fpath = root_resolved / rel
        if _is_link_or_junction(fpath):
            raise ValueError(f"Symlink or junction rejected in release source: {rel}")
        if fpath.is_file():
            _assert_safe_repo_path(root_resolved, fpath, rel)

    for rel_dir in (*INCLUDE_DIRS, PIXEL_OFFICE_DIST_DIR):
        dpath = root_resolved / rel_dir
        if _is_link_or_junction(dpath):
            raise ValueError(f"Symlink or junction directory rejected in release source: {rel_dir}")
        if not dpath.is_dir():
            raise FileNotFoundError(f"Required commercial directory missing: {rel_dir}")
        _assert_safe_repo_path(root_resolved, dpath, rel_dir)

    missing = []
    for rel in REQUIRED_PREFLIGHT_FILES:
        fpath = root_resolved / rel
        if _is_link_or_junction(fpath):
            raise ValueError(f"Symlink or junction rejected in required release file: {rel}")
        if not fpath.is_file():
            missing.append(rel)
        else:
            _assert_safe_repo_path(root_resolved, fpath, rel)
    if missing:
        raise FileNotFoundError(f"Missing required release files: {', '.join(missing)}")

    entries: set[str] = set()
    tracked_specs = (*ROOT_FILES, *OPTIONAL_ROOT_FILES, *PIXEL_OFFICE_FILES, *PIXEL_OFFICE_OPTIONAL_FILES, *INCLUDE_DIRS)
    git_tracked = _collect_git_tracked_files(root_resolved, tracked_specs)

    if git_tracked is not None:
        entries.update(git_tracked)
        # Ensure required root/pixel-office files are still checked even if freshly added before staging
        for rel in (*ROOT_FILES, *PIXEL_OFFICE_FILES):
            if rel not in entries:
                raise FileNotFoundError(f"Required release file is not tracked in Git: {rel}")
    else:
        for rel in (*ROOT_FILES, *PIXEL_OFFICE_FILES):
            entries.add(rel)
        for rel in (*OPTIONAL_ROOT_FILES, *PIXEL_OFFICE_OPTIONAL_FILES):
            if (root_resolved / rel).is_file():
                entries.add(rel)
        for rel_dir in INCLUDE_DIRS:
            entries.update(_collect_dir_files(root_resolved, rel_dir))

    # pixel-office/dist is gitignored build output -> always collect via hardened filesystem walk
    entries.update(_collect_dir_files(root_resolved, PIXEL_OFFICE_DIST_DIR))

    return sorted(entries)


def _plugin_zip_bytes(repo_root: Path) -> bytes:
    """Build `vanphong-ai-plugin.zip` bytes via `src/ai_office/plugin_bundle.py` (no package import)."""
    module_path = Path(repo_root) / "src" / "ai_office" / "plugin_bundle.py"
    spec = importlib.util.spec_from_file_location("_vanphong_plugin_bundle", module_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"Cannot load plugin bundler: {module_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.build_plugin_zip_bytes(Path(repo_root))


def audit_archive_entries(arcnames: list[str], top_dir: str) -> list[str]:
    """Self-audit archive entry names for traversal, forbidden leaks, and missing required files."""
    errors: list[str] = []
    prefix = f"{top_dir}/"
    stripped: set[str] = set()

    for name in arcnames:
        if "\\" in name:
            errors.append(f"non_posix_separator:{name}")
            continue
        if ".." in name.split("/"):
            errors.append(f"parent_traversal:{name}")
            continue
        if not name.startswith(prefix):
            errors.append(f"unexpected_prefix:{name}")
            continue
        rel = name[len(prefix) :]
        if not rel or rel.endswith("/"):
            continue
        reason = is_forbidden_rel_path(rel)
        if reason is not None:
            errors.append(f"forbidden_entry:{rel} ({reason})")
        stripped.add(rel)

    for req in REQUIRED_AUDIT_ENTRIES:
        if req not in stripped:
            errors.append(f"missing_required_entry:{req}")

    return errors


def _posix_mode_for_entry(rel_posix: str) -> int:
    if (
        rel_posix.endswith(".sh")
        or rel_posix == "bin/ai-office"
        or rel_posix == "mcp/office_memory_mcp.py"
        or rel_posix == "pixel-office/dist/cli.js"
        or (rel_posix.startswith("pixel-office/dist/hooks/") and rel_posix.endswith(".js"))
    ):
        return 0o100755
    return 0o100644


def check_pixel_build_fresh(repo_root: Path) -> list[str]:
    """Missing build markers (empty = fresh). A file must contain its marker; a directory needs it in some .js/.html file."""
    root = Path(repo_root).resolve()
    missing: list[str] = []
    for rel, marker in PIXEL_BUILD_MARKERS:
        target = root / rel
        needle = marker.encode("utf-8")
        if target.is_dir():
            candidates = sorted(p for p in target.rglob("*") if p.is_file() and p.suffix.lower() in (".js", ".html"))
        else:
            candidates = [target]
        found = False
        for path in candidates:
            try:
                if needle in path.read_bytes():
                    found = True
                    break
            except OSError:
                continue
        if not found:
            missing.append(f"{rel} thiếu \"{marker}\"")
    return missing


def _prepare_release_plan(repo_root: Path) -> tuple[dict[str, Any] | None, dict[str, Any]]:
    """Run template validation, the pixel-office build freshness guard, file collection, and archive self-audit."""
    root = Path(repo_root).resolve()

    stale = check_pixel_build_fresh(root)
    if stale:
        return (
            {
                "ok": False,
                "error": "pixel_office_build_stale",
                "hint": "Chạy `npm run build` ở gốc pixel-office (dựng lại dist/cli.js, dist/hooks, dist/webview) rồi đóng gói lại.",
                "missing_markers": stale,
            },
            {},
        )

    validate_template_tree = _load_validate_template_tree(root)
    tpl_report = validate_template_tree(root / "templates")
    if not tpl_report.get("ok"):
        return (
            {
                "ok": False,
                "error": "validate_template_tree failed",
                "template_report": tpl_report,
            },
            {},
        )

    version = read_release_version(root)
    top_dir = f"VanPhongAI-v{version}"
    rel_files = collect_release_files(root)
    planned_arcnames = [f"{top_dir}/{rel}" for rel in rel_files]
    # The plugin zip is generated at write time (not a repo file) but is a required release entry.
    if PLUGIN_ZIP_REL not in rel_files:
        planned_arcnames.append(f"{top_dir}/{PLUGIN_ZIP_REL}")

    preflight_errors = audit_archive_entries(planned_arcnames, top_dir)
    if preflight_errors:
        return (
            {
                "ok": False,
                "error": "archive_self_audit_failed",
                "audit_errors": preflight_errors,
                "version": version,
            },
            {},
        )

    return None, {
        "root": root,
        "version": version,
        "top_dir": top_dir,
        "rel_files": rel_files,
    }


def _replace_directory_contents(dest: Path, staging_dir: Path) -> None:
    """Safely replace `dest` with `staging_dir`, cleaning stale contents."""
    dest.parent.mkdir(parents=True, exist_ok=True)
    if not dest.exists():
        staging_dir.replace(dest)
        return

    backup_dir = dest.parent / f".{dest.name}.old.{os.getpid()}"
    if backup_dir.exists():
        shutil.rmtree(backup_dir)

    try:
        dest.replace(backup_dir)
        try:
            staging_dir.replace(dest)
        except Exception:
            if backup_dir.exists() and not dest.exists():
                backup_dir.replace(dest)
            raise
        finally:
            if backup_dir.exists():
                shutil.rmtree(backup_dir, ignore_errors=True)
        return
    except OSError:
        # Fallback if `dest` itself is held open on Windows: clean children and move staged items in
        if backup_dir.exists() and not dest.exists():
            backup_dir.replace(dest)
        for child in list(dest.iterdir()):
            if child.is_dir() and not child.is_symlink():
                shutil.rmtree(child)
            else:
                child.unlink()
        for child in list(staging_dir.iterdir()):
            shutil.move(str(child), str(dest / child.name))
        shutil.rmtree(staging_dir, ignore_errors=True)


def stage_release_tree(
    repo_root: Path,
    extract_to: Path,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Stage the clean commercial plugin tree directly into `extract_to` (replacing stale contents)."""
    root = Path(repo_root).resolve()
    raw_dest = Path(extract_to)
    if _is_link_or_junction(raw_dest):
        raise ValueError(f"Refusing to extract into symlink or junction destination: {raw_dest}")
    dest = raw_dest.resolve()
    if dest == root or dest == Path(dest.anchor) or root.is_relative_to(dest):
        raise ValueError(f"Refusing unsafe --extract-to target: {dest}")

    err_report, plan = _prepare_release_plan(root)
    if err_report is not None:
        err_report["extract_dir"] = str(dest)
        err_report["dry_run"] = dry_run
        return err_report

    rel_files: list[str] = plan["rel_files"]
    version: str = plan["version"]
    top_dir: str = plan["top_dir"]
    total_raw_bytes = sum((root / rel).stat().st_size for rel in rel_files)

    if dry_run:
        return {
            "ok": True,
            "version": version,
            "top_dir": top_dir,
            "extract_dir": str(dest),
            "files_count": len(rel_files) + 1,  # + generated vanphong-ai-plugin.zip
            "size_bytes": total_raw_bytes,
            "dry_run": True,
        }

    dest.parent.mkdir(parents=True, exist_ok=True)
    staging_dir = dest.parent / f".{dest.name}.staging.{os.getpid()}"
    if staging_dir.exists():
        shutil.rmtree(staging_dir)
    staging_dir.mkdir(parents=True, exist_ok=True)

    try:
        for rel in rel_files:
            src_file = root / rel
            dst_file = staging_dir / rel
            dst_file.parent.mkdir(parents=True, exist_ok=True)
            dst_file.write_bytes(src_file.read_bytes())
            if os.name != "nt":
                mode = _posix_mode_for_entry(rel) & 0o777
                os.chmod(dst_file, mode)
        (staging_dir / PLUGIN_ZIP_REL).write_bytes(_plugin_zip_bytes(root))

        _replace_directory_contents(dest, staging_dir)
    finally:
        if staging_dir.exists():
            shutil.rmtree(staging_dir, ignore_errors=True)

    return {
        "ok": True,
        "version": version,
        "top_dir": top_dir,
        "extract_dir": str(dest),
        "files_count": len(rel_files) + 1,  # + generated vanphong-ai-plugin.zip
        "size_bytes": total_raw_bytes,
        "dry_run": False,
    }


def build_release_package(
    repo_root: Path,
    out_path: Path | None = None,
    *,
    dry_run: bool = False,
) -> dict[str, Any]:
    """Validate templates, package commercial `.zip` + `.sha256`, and self-audit."""
    root = Path(repo_root).resolve()

    err_report, plan = _prepare_release_plan(root)
    if err_report is not None:
        if out_path is not None:
            err_report["zip_path"] = str(Path(out_path).resolve())
        err_report["dry_run"] = dry_run
        return err_report

    version: str = plan["version"]
    top_dir: str = plan["top_dir"]
    rel_files: list[str] = plan["rel_files"]
    zip_path = Path(out_path).resolve() if out_path is not None else (root / "dist" / f"{top_dir}.zip").resolve()
    sha256_path = Path(f"{zip_path}.sha256")

    if dry_run:
        total_raw_bytes = sum((root / rel).stat().st_size for rel in rel_files)
        _plugin_zip_bytes(root)
        return {
            "ok": True,
            "version": version,
            "top_dir": top_dir,
            "zip_path": str(zip_path),
            "sha256_path": str(sha256_path),
            "sha256": "",
            "files_count": len(rel_files) + 1,  # + generated vanphong-ai-plugin.zip
            "size_bytes": total_raw_bytes,
            "dry_run": True,
        }

    zip_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_zip = zip_path.with_name(f"{zip_path.name}.tmp")
    try:
        with zipfile.ZipFile(tmp_zip, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
            for rel in rel_files:
                src_file = root / rel
                arcname = f"{top_dir}/{rel}"
                zinfo = zipfile.ZipInfo(filename=arcname, date_time=DETERMINISTIC_ZIP_TIME)
                zinfo.compress_type = zipfile.ZIP_DEFLATED
                zinfo.create_system = 3  # Unix permissions portability
                zinfo.external_attr = _posix_mode_for_entry(rel) << 16
                zf.writestr(zinfo, src_file.read_bytes())
            plugin_info = zipfile.ZipInfo(filename=f"{top_dir}/{PLUGIN_ZIP_REL}", date_time=DETERMINISTIC_ZIP_TIME)
            plugin_info.compress_type = zipfile.ZIP_STORED
            plugin_info.create_system = 3
            plugin_info.external_attr = 0o644 << 16
            zf.writestr(plugin_info, _plugin_zip_bytes(root))

        # Self-audit the actual written ZIP archive before promoting it into place
        with zipfile.ZipFile(tmp_zip, mode="r") as zf_check:
            bad_member = zf_check.testzip()
            if bad_member is not None:
                raise RuntimeError(f"Corrupt ZIP member detected: {bad_member}")
            actual_entries = zf_check.namelist()

        audit_errors = audit_archive_entries(actual_entries, top_dir)
        if audit_errors:
            raise RuntimeError(f"Archive self-audit failed: {'; '.join(audit_errors)}")

        tmp_zip.replace(zip_path)
    finally:
        if tmp_zip.exists():
            tmp_zip.unlink(missing_ok=True)

    hasher = hashlib.sha256()
    with zip_path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(65536), b""):
            hasher.update(chunk)
    digest = hasher.hexdigest()

    sha256_path.write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8", newline="\n")

    return {
        "ok": True,
        "version": version,
        "top_dir": top_dir,
        "zip_path": str(zip_path),
        "sha256_path": str(sha256_path),
        "sha256": digest,
        "files_count": len(rel_files) + 1,  # + generated vanphong-ai-plugin.zip
        "size_bytes": zip_path.stat().st_size,
        "dry_run": False,
    }


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")

    parser = argparse.ArgumentParser(
        description="Package VanPhongAI OS into a deterministic commercial .zip release archive or clean plugin directory."
    )
    parser.add_argument(
        "--out",
        default=None,
        help="Destination .zip path (default: dist/VanPhongAI-v<version>.zip unless --extract-to is set alone)",
    )
    parser.add_argument(
        "--extract-to",
        default=None,
        help="Stage the clean commercial plugin tree directly into this directory (replacing stale contents)",
    )
    parser.add_argument(
        "--repo-root",
        default=str(REPO_ROOT),
        help="Path to VanPhongAI Engine repository root",
    )
    parser.add_argument(
        "--plugin-zip",
        default=None,
        help="Only build the flat-root vanphong-ai-plugin.zip for Claude Desktop plugin upload at this path",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate and audit release file list without writing files",
    )
    args = parser.parse_args(argv)

    try:
        repo_path = Path(args.repo_root)
        if args.plugin_zip:
            plugin_out = Path(args.plugin_zip).resolve()
            data = _plugin_zip_bytes(repo_path.resolve())
            if not args.dry_run:
                plugin_out.parent.mkdir(parents=True, exist_ok=True)
                plugin_out.write_bytes(data)
            result = {"ok": True, "plugin_zip": str(plugin_out), "size_bytes": len(data), "dry_run": bool(args.dry_run)}
        elif args.extract_to and not args.out:
            result = stage_release_tree(repo_path, Path(args.extract_to), dry_run=args.dry_run)
        elif args.extract_to and args.out:
            zip_res = build_release_package(repo_path, Path(args.out), dry_run=args.dry_run)
            if not zip_res.get("ok"):
                result = zip_res
            else:
                stage_res = stage_release_tree(repo_path, Path(args.extract_to), dry_run=args.dry_run)
                result = {**zip_res, "extract_dir": stage_res.get("extract_dir"), "ok": bool(stage_res.get("ok"))}
                if not stage_res.get("ok"):
                    result["error"] = stage_res.get("error", "stage_release_tree failed")
        else:
            result = build_release_package(
                repo_path,
                Path(args.out) if args.out else None,
                dry_run=args.dry_run,
            )
    except Exception as exc:
        result = {
            "ok": False,
            "error": str(exc),
            "dry_run": bool(args.dry_run),
        }

    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
