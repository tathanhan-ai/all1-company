"""Engine version: the number of the VanPhongAI build that is installed.

The single source is ``pyproject.toml`` at the engine root. ``cap-nhat.ps1`` swaps that
file with each release and does not re-run pip, so the editable-install package metadata
keeps the number of the first install. That metadata is only a fallback, for a
non-editable install where no engine-root ``pyproject.toml`` sits next to the package.

``SCHEMA_VERSION`` in ``workspace_manager`` is a different number: the format version of
``company.json``. It must not be reported as the engine version.
"""

from __future__ import annotations

import tomllib
from pathlib import Path

PACKAGE_NAME = "vn-ai-office"
UNKNOWN_VERSION = "0.0.0"

# src/ai_office/version.py -> engine root (contains pyproject.toml, src/, templates/)
ENGINE_ROOT = Path(__file__).resolve().parents[2]


def _version_from_pyproject(engine_root: Path) -> str | None:
    try:
        data = tomllib.loads((engine_root / "pyproject.toml").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    project = data.get("project")
    if not isinstance(project, dict) or project.get("name") != PACKAGE_NAME:
        return None
    version = str(project.get("version") or "").strip()
    return version or None


def _version_from_metadata() -> str | None:
    try:
        from importlib.metadata import PackageNotFoundError, version
    except ImportError:  # pragma: no cover - stdlib on Python 3.11+
        return None
    try:
        return version(PACKAGE_NAME).strip() or None
    except PackageNotFoundError:
        return None


def read_engine_version(engine_root: Path | None = None) -> str:
    """Version of the engine at `engine_root`, or of the engine running this code.

    For an `engine_root` without its own VanPhongAI `pyproject.toml`, the running engine's
    version is returned.
    """
    if engine_root is not None:
        found = _version_from_pyproject(Path(engine_root))
        if found:
            return found
    return _version_from_pyproject(ENGINE_ROOT) or _version_from_metadata() or UNKNOWN_VERSION


# Read once at import: a running process reports the version of the code it loaded,
# even if an update has already replaced the files on disk.
ENGINE_VERSION = read_engine_version()
