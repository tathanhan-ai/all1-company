"""Build `vanphong-ai-plugin.zip` for the Claude Desktop "Upload plugin" dialog (VPS-04).

Claude Desktop on Windows only accepts a `.zip`/`.plugin` file whose `.claude-plugin/plugin.json`
sits at the archive root (no wrapping folder, POSIX `/` separators). This module builds exactly that,
deterministically, from an Engine root. It ships inside `src/` so it also works from a release `.zip`
install, where `scripts/` is absent.

    python -m ai_office.plugin_bundle --engine-root C:\\VanPhongAI --out C:\\VanPhongAI\\vanphong-ai-plugin.zip
"""
from __future__ import annotations

import argparse
import io
import json
import os
import sys
import zipfile
from pathlib import Path
from typing import Any

PLUGIN_ZIP_NAME = "vanphong-ai-plugin.zip"

PLUGIN_FILES: tuple[str, ...] = (
    ".claude-plugin/plugin.json",
    ".claude-plugin/marketplace.json",
    "templates/LUAT-CHUNG.md",
)
PLUGIN_DIRS: tuple[str, ...] = (
    "templates/lifecycle-skills",
    "templates/skills/autovideo",
)
REQUIRED_ROOT_ENTRY = ".claude-plugin/plugin.json"

_SKIP_SEGMENTS = frozenset({"__pycache__", "node_modules", ".git", ".pytest_cache"})
_SKIP_SUFFIXES = (".pyc", ".pyo", ".tmp", ".bak", ".env", ".db", ".key", ".pem")
_SKIP_NAMES = frozenset({".ds_store", "thumbs.db"})
_ZIP_TIME = (2026, 1, 1, 0, 0, 0)


def _skip(rel_posix: str) -> bool:
    parts = rel_posix.split("/")
    if any(p in _SKIP_SEGMENTS for p in parts):
        return True
    name = parts[-1].lower()
    return name in _SKIP_NAMES or name.endswith(_SKIP_SUFFIXES)


def collect_plugin_files(engine_root: Path) -> list[str]:
    """Return sorted POSIX paths (relative to `engine_root`) that go into the plugin zip."""
    root = Path(engine_root).resolve()
    rels: set[str] = set()
    for rel in PLUGIN_FILES:
        if not (root / rel).is_file():
            raise FileNotFoundError(f"Plugin bundle needs {rel} under {root}")
        rels.add(rel)
    for rel_dir in PLUGIN_DIRS:
        base = root / rel_dir
        if not base.is_dir():
            raise FileNotFoundError(f"Plugin bundle needs directory {rel_dir} under {root}")
        for path in base.rglob("*"):
            if path.is_symlink() or not path.is_file():
                continue
            rel = path.relative_to(root).as_posix()
            if not _skip(rel):
                rels.add(rel)
    return sorted(rels)


def build_plugin_zip_bytes(engine_root: Path) -> bytes:
    """Deterministic zip bytes with `.claude-plugin/plugin.json` at the archive root."""
    root = Path(engine_root).resolve()
    manifest = json.loads((root / REQUIRED_ROOT_ENTRY).read_text(encoding="utf-8-sig"))
    if not isinstance(manifest, dict) or not manifest.get("name"):
        raise ValueError(f"{REQUIRED_ROOT_ENTRY} must be a JSON object with a name")
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, mode="w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zf:
        for rel in collect_plugin_files(root):
            info = zipfile.ZipInfo(filename=rel, date_time=_ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.create_system = 3
            info.external_attr = 0o644 << 16
            zf.writestr(info, (root / rel).read_bytes())
    data = buf.getvalue()
    audit = audit_plugin_zip_bytes(data)
    if audit:
        raise RuntimeError(f"Plugin zip self-audit failed: {'; '.join(audit)}")
    return data


def audit_plugin_zip_bytes(data: bytes) -> list[str]:
    """Return problems that would make Claude Desktop reject the upload (empty list = OK)."""
    errors: list[str] = []
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        # orig_filename: on Windows ZipInfo() rewrites "\" to "/", hiding the defect Claude Desktop rejects.
        names = [info.orig_filename for info in zf.infolist()]
        bad = zf.testzip()
        if bad is not None:
            errors.append(f"corrupt_member:{bad}")
    for name in names:
        if "\\" in name:
            errors.append(f"non_posix_separator:{name}")
        if name.startswith("/") or ".." in name.split("/"):
            errors.append(f"unsafe_path:{name}")
    if REQUIRED_ROOT_ENTRY not in names:
        errors.append(f"missing_root_entry:{REQUIRED_ROOT_ENTRY}")
    return errors


def write_plugin_zip(engine_root: Path, out_path: Path | None = None) -> dict[str, Any]:
    root = Path(engine_root).resolve()
    out = Path(out_path).resolve() if out_path is not None else root / PLUGIN_ZIP_NAME
    data = build_plugin_zip_bytes(root)
    out.parent.mkdir(parents=True, exist_ok=True)
    tmp = out.with_name(f"{out.name}.tmp")
    tmp.write_bytes(data)
    os.replace(tmp, out)
    with zipfile.ZipFile(io.BytesIO(data)) as zf:
        count = len(zf.namelist())
    return {"ok": True, "plugin_zip": str(out), "files_count": count, "size_bytes": len(data)}


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description="Build vanphong-ai-plugin.zip for Claude Desktop plugin upload.")
    parser.add_argument("--engine-root", required=True, help="VanPhongAI Engine root (has .claude-plugin/)")
    parser.add_argument("--out", default=None, help=f"Output path (default: <engine-root>/{PLUGIN_ZIP_NAME})")
    args = parser.parse_args(argv)
    try:
        result = write_plugin_zip(Path(args.engine_root), Path(args.out) if args.out else None)
    except Exception as exc:  # noqa: BLE001 - CLI reports any failure as JSON
        result = {"ok": False, "error": str(exc)}
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
