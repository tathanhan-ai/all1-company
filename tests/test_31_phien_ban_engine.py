"""Engine version reported by the API equals the installed build (pyproject.toml).

On the VPS the editable-install metadata said 5.1.2 while the install was 5.1.4, and the
API said 5.0.0. These tests pin the version to the engine-root pyproject.toml.
"""

from __future__ import annotations

import importlib.util
import io
import json
import shutil
import sys
import tomllib
from pathlib import Path

import pytest

import ai_office
from ai_office import version as version_mod
from ai_office.version import ENGINE_VERSION, read_engine_version

REPO_ROOT = Path(__file__).resolve().parents[1]
REPO_VERSION = tomllib.loads((REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]


def _write_pyproject(root: Path, version: str, name: str = "vn-ai-office") -> Path:
    root.mkdir(parents=True, exist_ok=True)
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "{name}"\nversion = "{version}"\n', encoding="utf-8"
    )
    return root


def test_engine_version_matches_repo_pyproject() -> None:
    assert ENGINE_VERSION == REPO_VERSION
    assert ai_office.__version__ == REPO_VERSION
    assert ENGINE_VERSION != "5.0.0"


def test_read_engine_version_prefers_engine_root_pyproject(tmp_path: Path) -> None:
    assert read_engine_version(_write_pyproject(tmp_path / "eng", "9.8.7")) == "9.8.7"


def test_read_engine_version_ignores_other_projects_and_missing_files(tmp_path: Path) -> None:
    other = _write_pyproject(tmp_path / "other", "1.2.3", name="something-else")
    assert read_engine_version(other) == ENGINE_VERSION
    assert read_engine_version(tmp_path / "empty") == ENGINE_VERSION
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / "pyproject.toml").write_text("[project\nname = ", encoding="utf-8")
    assert read_engine_version(broken) == ENGINE_VERSION


def test_pyproject_wins_over_stale_package_metadata(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    # cap-nhat.ps1 replaces pyproject.toml but never re-runs pip: metadata stays at the first install.
    monkeypatch.setattr(version_mod, "_version_from_metadata", lambda: "5.1.2")
    monkeypatch.setattr(version_mod, "ENGINE_ROOT", _write_pyproject(tmp_path / "cai", "5.1.4"))
    assert read_engine_version() == "5.1.4"

    monkeypatch.setattr(version_mod, "ENGINE_ROOT", tmp_path / "site-packages-layout")
    assert read_engine_version() == "5.1.2"

    monkeypatch.setattr(version_mod, "_version_from_metadata", lambda: None)
    assert read_engine_version() == version_mod.UNKNOWN_VERSION


def test_installed_layout_reads_its_own_pyproject(tmp_path: Path) -> None:
    """A copy of the module inside an install folder reads that install's pyproject.toml."""
    install = _write_pyproject(tmp_path / "VanPhongAI", "7.7.7")
    pkg = install / "src" / "ai_office"
    pkg.mkdir(parents=True)
    shutil.copy2(REPO_ROOT / "src" / "ai_office" / "version.py", pkg / "version.py")

    spec = importlib.util.spec_from_file_location("_vp_version_copy", pkg / "version.py")
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    assert mod.ENGINE_VERSION == "7.7.7"


def test_overview_and_openapi_report_engine_version(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    app = create_app(office_root=tmp_path / "ws", enable_neural=False)
    with TestClient(app) as client:
        assert client.get("/api/overview").json()["version"] == ENGINE_VERSION
        assert client.get("/openapi.json").json()["info"]["version"] == ENGINE_VERSION


def test_mcp_initialize_reports_engine_version(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.mcp_server import run_stdio_server
    from ai_office.memory_store import OfficeMemoryStore

    ws = tmp_path / "ws"
    ws.mkdir()
    req = json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {}}) + "\n"
    fake_out = io.StringIO()
    monkeypatch.setattr(sys, "stdin", io.StringIO(req))
    monkeypatch.setattr(sys, "stdout", fake_out)
    store = OfficeMemoryStore(office_root=ws, enable_neural=False, sync_wiki=False)
    try:
        run_stdio_server(store=store, enable_background_poller=False)
    finally:
        store.close()

    lines = [json.loads(ln) for ln in fake_out.getvalue().splitlines() if ln.strip()]
    info = lines[0]["result"]["serverInfo"]
    assert info["name"] == "ai-office-memory"
    assert info["version"] == ENGINE_VERSION


def test_registry_engine_version_is_engine_not_schema(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.workspace_manager import SCHEMA_VERSION, init_company_workspace, resolve_registry_dir

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = init_company_workspace(
        slug="pb-co",
        display_name="PB Co",
        workspace_path=tmp_path / "pb-co",
        industry_template="b2b-dich-vu",
        engine_root=eng,
    )
    company = json.loads((Path(ws["workspace_path"]) / "company.json").read_text(encoding="utf-8"))
    assert company["schema_version"] == SCHEMA_VERSION

    registry = json.loads((resolve_registry_dir() / "workspaces.json").read_text(encoding="utf-8"))
    assert registry["companies"]["pb-co"]["engine_version"] == ENGINE_VERSION


def test_upgrade_log_uses_target_engine_version(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.workspace_manager import init_company_workspace
    from ai_office.workspace_upgrade import apply_company_upgrade

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    eng = tmp_path / "engine"
    shutil.copytree(REPO_ROOT / "templates", eng / "templates")
    ws = init_company_workspace(
        slug="nang-co",
        display_name="Nang Co",
        workspace_path=tmp_path / "nang-co",
        industry_template="b2b-dich-vu",
        engine_root=eng,
    )
    _write_pyproject(eng, "9.9.9")
    apply_company_upgrade(Path(ws["workspace_path"]), eng)

    pb = (Path(ws["workspace_path"]) / "ops" / "phien-ban.md").read_text(encoding="utf-8")
    assert "| Phiên bản hiện tại | `9.9.9` |" in pb
    assert "| `9.9.9` |" in pb.split("Lịch sử nâng cấp", 1)[1]
