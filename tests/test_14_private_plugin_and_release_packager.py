"""Test Suite 14: Private Commercial Claude Plugin (`vanphong-ai`), 1-Click Installer & `.zip` Release Packager."""

from __future__ import annotations

import ast
import hashlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
RELEASE_VERSION = re.search(r'(?m)^version\s*=\s*"([^"]+)"', (REPO_ROOT / "pyproject.toml").read_text(encoding="utf-8")).group(1)

EXPECTED_GLOBAL_SKILLS: frozenset[str] = frozenset(
    {
        "autovideo",
        "cai-dat",
        "dang-da-kenh-tu-dong",
        "khoi-tao",
        "kiem-tra",
        "nang-cap",
        "them-nhan-su",
        "van-phong",
        "xuat-tai-lieu",
    }
)


def _find_working_bash() -> str | None:
    """Locate a working bash executable on Windows (avoiding broken WSL stub) or POSIX."""
    candidates: list[str] = []
    if os.name == "nt":
        # Prefer Git Bash / MSYS2 bash over System32 WSL stub
        for env_key in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_key)
            if not base:
                continue
            for rel in (
                r"Git\bin\bash.exe",
                r"Git\usr\bin\bash.exe",
                r"hermes\git\bin\bash.exe",
                r"hermes\git\usr\bin\bash.exe",
            ):
                p = Path(base) / rel
                if p.is_file():
                    candidates.append(str(p))
        for path_dir in os.environ.get("PATH", "").split(os.pathsep):
            if not path_dir:
                continue
            cand = Path(path_dir) / "bash.exe"
            if cand.is_file():
                s = str(cand)
                if "system32" not in s.lower() and "windowsapps" not in s.lower():
                    candidates.append(s)
    found = shutil.which("bash")
    if found:
        candidates.append(found)

    seen: set[str] = set()
    for exe in candidates:
        norm = os.path.normcase(os.path.abspath(exe))
        if norm in seen:
            continue
        seen.add(norm)
        try:
            probe = subprocess.run(
                [exe, "-c", "true"],
                capture_output=True,
                text=True,
                timeout=10,
                check=False,
            )
            if probe.returncode == 0:
                return exe
        except OSError:
            continue
    return None


def _resolve_exposed_plugin_skills(repo_root: Path, skill_entries: list[str]) -> set[str]:
    exposed: set[str] = set()
    for entry in skill_entries:
        target = (repo_root / entry).resolve()
        assert target.is_dir(), f"Plugin skills entry does not exist on disk: {entry} -> {target}"
        if (target / "SKILL.md").is_file():
            exposed.add(target.name)
        else:
            child_skills = sorted(p.parent.name for p in target.glob("*/SKILL.md"))
            assert child_skills, f"Plugin skills container directory has no child SKILL.md: {entry}"
            exposed.update(child_skills)
    return exposed


def test_claude_plugin_manifests_valid_and_expose_only_9_global_skills() -> None:
    plugin_dir = REPO_ROOT / ".claude-plugin"
    mkt_path = plugin_dir / "marketplace.json"
    plg_path = plugin_dir / "plugin.json"

    for mf in (mkt_path, plg_path):
        assert mf.is_file(), f"Missing plugin manifest: {mf}"
        raw = mf.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM not allowed in {mf.name}"
        text = raw.decode("utf-8")
        assert "\r" not in text, f"CRLF not allowed in {mf.name}"
        assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {mf.name}"

    mkt = json.loads(mkt_path.read_text(encoding="utf-8"))
    assert mkt["name"] == "vanphong-ai"
    assert mkt["owner"]["name"] == "VanPhongAI"
    assert isinstance(mkt.get("metadata"), dict)
    assert isinstance(mkt["metadata"].get("description"), str) and len(mkt["metadata"]["description"].strip()) >= 20
    assert isinstance(mkt["plugins"], list) and len(mkt["plugins"]) == 1
    entry = mkt["plugins"][0]
    assert entry["name"] == "vanphong-ai"
    assert entry["source"] == "./"
    assert entry["category"] == "productivity"
    assert isinstance(entry.get("description"), str) and len(entry["description"].strip()) >= 20
    assert isinstance(entry.get("tags"), list) and len(entry["tags"]) >= 3

    plg = json.loads(plg_path.read_text(encoding="utf-8"))
    assert plg["name"] == "vanphong-ai"
    assert plg["displayName"] == "VanPhongAI OS v5.0"
    assert plg["version"] == RELEASE_VERSION
    assert plg["license"] == "Apache-2.0"
    assert isinstance(plg.get("description"), str) and len(plg["description"].strip()) >= 20
    assert isinstance(plg.get("keywords"), list) and len(plg["keywords"]) >= 3
    assert plg["skills"] == ["./templates/lifecycle-skills", "./templates/skills/autovideo"]

    exposed = _resolve_exposed_plugin_skills(REPO_ROOT, plg["skills"])
    assert exposed == EXPECTED_GLOBAL_SKILLS, (
        f"Expected exact 9 global plugin skills, got {sorted(exposed)}"
    )

    # Company-scoped 41 core skills (non-autovideo, incl. truc-ban) and 45 module skills must NOT be exposed globally
    all_core_non_av = {
        p.parent.name
        for p in (REPO_ROOT / "templates" / "skills").glob("*/SKILL.md")
        if p.parent.name != "autovideo"
    }
    all_module_skills = {
        p.parent.name for p in (REPO_ROOT / "templates" / "modules").glob("*/skills/*/SKILL.md")
    }
    assert len(all_core_non_av) == 49  # +khung-ban-hang, +nhan-rong (docs/37), +lam-theo-lenh-chu (docs/34), +bang-canh-flow (docs/26), +xay-kenh-tu-so-0, +thu-so-lieu-fanpage, +pheu-va-tu-khoa
    assert len(all_module_skills) == 58  # +4 của sale-cskh (docs/37), +hen-gio-business-suite (vai dang-bai, Task 5), +lam-theo-video-mau, +tra-loi-khach-all1, +cham-khach-im-lang
    # Only `xuat-tai-lieu` intentionally exists in both core & lifecycle; all other 39 core + 45 module stay scoped
    assert (all_core_non_av - {"xuat-tai-lieu"}).isdisjoint(exposed)
    assert all_module_skills.isdisjoint(exposed)

    # Verify lifecycle skills support ${CLAUDE_PLUGIN_ROOT}, pure-Markdown fallback, and commercial .zip upgrades
    khoi_tao = (REPO_ROOT / "templates" / "lifecycle-skills" / "khoi-tao" / "SKILL.md").read_text(encoding="utf-8")
    assert "${CLAUDE_PLUGIN_ROOT}" in khoi_tao
    assert "AI_OFFICE_ENGINE_ROOT" in khoi_tao
    assert "Đầy đủ" in khoi_tao
    assert "Nhẹ tức thì" in khoi_tao
    assert "/vanphong-ai:cai-dat" in khoi_tao

    cai_dat_skill = (REPO_ROOT / "templates" / "lifecycle-skills" / "cai-dat" / "SKILL.md").read_text(encoding="utf-8")
    assert "CAI-DAT-NHANH.cmd" in cai_dat_skill
    assert "-DangKyPlugin" in cai_dat_skill

    nang_cap_skill = (REPO_ROOT / "templates" / "lifecycle-skills" / "nang-cap" / "SKILL.md").read_text(encoding="utf-8")
    assert ".zip" in nang_cap_skill
    assert "CAI-DAT-NHANH.cmd" in nang_cap_skill


def test_cai_dat_scripts_syntax_and_fast_installer_wrapper(tmp_path: Path) -> None:
    cmd_wrapper = REPO_ROOT / "CAI-DAT-NHANH.cmd"
    assert cmd_wrapper.is_file(), "CAI-DAT-NHANH.cmd must exist at repo root"
    cmd_raw = cmd_wrapper.read_bytes()
    assert not cmd_raw.startswith(b"\xef\xbb\xbf"), "CAI-DAT-NHANH.cmd must not have UTF-8 BOM"
    assert b"\r\n" in cmd_raw, "CAI-DAT-NHANH.cmd must use CRLF per .gitattributes (*.cmd)"
    cmd_text = cmd_raw.decode("utf-8")
    assert "-Muc 1 -DangKyPlugin" in cmd_text
    assert ":parse_args" in cmd_text
    assert "shift" in cmd_text
    assert "AI_OFFICE_NO_PAUSE" in cmd_text

    launcher_cmd = REPO_ROOT / "KHOI-DONG-VAN-PHONG.cmd"
    assert launcher_cmd.is_file(), "KHOI-DONG-VAN-PHONG.cmd must exist at repo root"
    launcher_raw = launcher_cmd.read_bytes()
    assert not launcher_raw.startswith(b"\xef\xbb\xbf"), "KHOI-DONG-VAN-PHONG.cmd must not have UTF-8 BOM"
    assert b"\r\n" in launcher_raw, "KHOI-DONG-VAN-PHONG.cmd must use CRLF per .gitattributes (*.cmd)"
    assert "khoi-dong-nhanh.ps1" in launcher_raw.decode("utf-8")

    vps_dir = REPO_ROOT / "deploy" / "windows-vps"
    ps1_scripts = sorted(vps_dir.glob("*.ps1"))
    assert len(ps1_scripts) == 15, f"Expected 15 .ps1 files in deploy/windows-vps/, found {len(ps1_scripts)}"

    for script in ps1_scripts:
        raw = script.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf"), f"{script.name} must keep UTF-8 BOM for PowerShell 5.1"
        assert b"\r" not in raw, f"{script.name} must keep LF line endings"
        text = raw[3:].decode("utf-8")
        assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {script.name}"

        if os.name == "nt":
            ps_cmd = (
                "$err = $null; "
                f"[System.Management.Automation.Language.Parser]::ParseFile('{str(script)}', [ref]$null, [ref]$err) | Out-Null; "
                "if ($err -and $err.Count -gt 0) { $err | ForEach-Object { $_.ToString() }; exit 1 }"
            )
            proc = subprocess.run(
                ["powershell", "-NoProfile", "-Command", ps_cmd],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=30,
                check=False,
            )
            assert proc.returncode == 0, f"PowerShell AST parse error in {script.name}:\n{proc.stdout}\n{proc.stderr}"

    cai_dat_ps1 = vps_dir / "cai-dat.ps1"
    ps1_text = cai_dat_ps1.read_text(encoding="utf-8-sig")
    for token in (
        "[switch]$DangKyPlugin",
        "Register-LocalClaudePlugin",
        "Test-VanPhongCoreDungThuMuc",
        "AI_OFFICE_ENGINE_ROOT",
        "@('install', '--omit=dev', '--ignore-scripts', '--workspaces=false', '--no-save')",
        "esbuild.js",
        "--extract-to",
        "plugin marketplace remove",
        "plugin marketplace add",
        "plugin update",
        "vanphong-ai@vanphong-ai",
    ):
        assert token in ps1_text, f"cai-dat.ps1 missing expected token: {token!r}"

    cai_dat_sh = vps_dir / "cai-dat.sh"
    sh_raw = cai_dat_sh.read_bytes()
    assert not sh_raw.startswith(b"\xef\xbb\xbf"), "cai-dat.sh must not have UTF-8 BOM"
    assert b"\r" not in sh_raw, "cai-dat.sh must keep LF line endings"
    sh_text = sh_raw.decode("utf-8")
    assert unicodedata.is_normalized("NFC", sh_text), "cai-dat.sh must be Unicode NFC"
    for token in (
        "dang-ky-plugin",
        "vanphong_core_dung_thu_muc",
        "AI_OFFICE_DANG_KY_PLUGIN",
        "AI_OFFICE_ENGINE_ROOT",
        "install --omit=dev --ignore-scripts --workspaces=false --no-save",
        "esbuild.js",
        "--extract-to",
        "claude plugin marketplace remove",
        "claude plugin update",
        "vanphong-ai@vanphong-ai",
    ):
        assert token in sh_text, f"cai-dat.sh missing expected token: {token!r}"

    bash_exe = _find_working_bash()
    assert bash_exe is not None, "Working bash executable is required to verify `bash -n deploy/windows-vps/cai-dat.sh`"
    sh_check = subprocess.run(
        [bash_exe, "-n", str(cai_dat_sh)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    assert sh_check.returncode == 0, f"bash -n cai-dat.sh failed:\n{sh_check.stdout}\n{sh_check.stderr}"

    # Verify cai-dat.ps1 -Muc kiem and CAI-DAT-NHANH.cmd -Muc kiem remain 100% read-only on Windows
    if os.name == "nt":
        clean_cwd = tmp_path / "clean_cwd"
        clean_cwd.mkdir()
        ro_home = tmp_path / "ro_home"
        env = dict(os.environ)
        env["AI_OFFICE_HOME"] = str(ro_home)
        env["AI_OFFICE_NO_PAUSE"] = "1"

        proc_ps1 = subprocess.run(
            [
                "powershell",
                "-NoProfile",
                "-ExecutionPolicy",
                "Bypass",
                "-File",
                str(cai_dat_ps1),
                "-Muc",
                "kiem",
            ],
            cwd=str(clean_cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        assert proc_ps1.returncode == 0, f"cai-dat.ps1 -Muc kiem failed:\n{proc_ps1.stdout}\n{proc_ps1.stderr}"
        assert list(clean_cwd.iterdir()) == []
        assert not ro_home.exists()

        proc_cmd = subprocess.run(
            ["cmd", "/c", str(cmd_wrapper), "-Muc", "kiem"],
            cwd=str(clean_cwd),
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60,
            check=False,
        )
        assert proc_cmd.returncode == 0, f"CAI-DAT-NHANH.cmd -Muc kiem failed:\n{proc_cmd.stdout}\n{proc_cmd.stderr}"
        assert list(clean_cwd.iterdir()) == []
        assert not ro_home.exists()


def test_package_release_builds_clean_commercial_zip_without_leaks(tmp_path: Path) -> None:
    script = REPO_ROOT / "scripts" / "package_release.py"
    assert script.is_file(), f"Missing packager script: {script}"

    raw = script.read_bytes()
    assert not raw.startswith(b"\xef\xbb\xbf"), "scripts/package_release.py must not have UTF-8 BOM"
    assert b"\r" not in raw, "scripts/package_release.py must keep LF line endings"
    source = raw.decode("utf-8")
    assert unicodedata.is_normalized("NFC", source), "scripts/package_release.py must be Unicode NFC"

    # Confirm package_release.py itself uses pure Python stdlib imports only
    tree = ast.parse(source)
    stdlib_names = getattr(sys, "stdlib_module_names", set())
    if stdlib_names:
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top_mod = alias.name.split(".")[0]
                    assert top_mod in stdlib_names, f"Non-stdlib import in package_release.py: {top_mod}"
            elif isinstance(node, ast.ImportFrom) and node.module:
                top_mod = node.module.split(".")[0]
                assert top_mod in stdlib_names, f"Non-stdlib import in package_release.py: {top_mod}"

    # 1. Dry-run succeeds without writing files
    dry_zip = tmp_path / "VanPhongAI-dry.zip"
    proc_dry = subprocess.run(
        [sys.executable, str(script), "--out", str(dry_zip), "--dry-run"],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    assert proc_dry.returncode == 0, f"package_release.py --dry-run failed:\n{proc_dry.stdout}\n{proc_dry.stderr}"
    dry_res = json.loads(proc_dry.stdout)
    assert dry_res["ok"] is True
    assert dry_res["dry_run"] is True
    assert dry_res["version"] == RELEASE_VERSION
    assert dry_res["files_count"] > 100
    assert not dry_zip.exists()
    assert not Path(f"{dry_zip}.sha256").exists()

    # 2. Real build creates deterministic .zip + matching .sha256
    out_zip = tmp_path / "VanPhongAI-test.zip"
    proc = subprocess.run(
        [sys.executable, str(script), "--out", str(out_zip)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    assert proc.returncode == 0, f"package_release.py failed:\n{proc.stdout}\n{proc.stderr}"
    res = json.loads(proc.stdout)
    assert res["ok"] is True
    assert res["dry_run"] is False
    assert res["version"] == RELEASE_VERSION
    assert Path(res["zip_path"]).resolve() == out_zip.resolve()
    assert res["files_count"] > 100
    assert res["size_bytes"] == out_zip.stat().st_size > 0
    assert len(res["sha256"]) == 64

    sha_file = Path(f"{out_zip}.sha256")
    assert sha_file.is_file(), f"Missing sibling .sha256 file: {sha_file}"
    actual_sha = hashlib.sha256(out_zip.read_bytes()).hexdigest()
    assert res["sha256"] == actual_sha
    sha_line = sha_file.read_text(encoding="utf-8").strip()
    assert sha_line == f"{actual_sha}  {out_zip.name}"

    # 3. Inspect every single archive entry for required assets, POSIX exec bits, and ZERO leaks
    top_prefix = f"VanPhongAI-v{res['version']}/"
    with zipfile.ZipFile(out_zip, "r") as zf:
        assert zf.testzip() is None
        infos = zf.infolist()
        names = [zi.filename for zi in infos]
        modes = {zi.filename[len(top_prefix) :]: (zi.external_attr >> 16) for zi in infos if zi.filename.startswith(top_prefix)}

    assert len(names) == res["files_count"]
    rel_entries: set[str] = set()
    forbidden_anywhere = {
        ".git",
        ".venv",
        ".memory",
        "node_modules",
        "tests",
        ".superpowers",
        ".claude",
        "secrets",
        "__pycache__",
        ".pytest_cache",
        "verification",
        "research",
        "tasks",
        "departments",
    }
    forbidden_top = {"agents", "campaigns", "ops", "wiki", "dist"}

    for name in names:
        assert name.startswith(top_prefix), f"Entry missing expected top-level prefix {top_prefix}: {name}"
        rel = name[len(top_prefix) :]
        parts = rel.split("/")
        assert ".." not in parts, f"Parent traversal leaked into zip: {rel}"
        assert parts[0] not in forbidden_top, f"Forbidden top-level directory leaked into zip: {rel}"
        if len(parts) == 1:
            assert parts[0].lower() not in {"claude.md", ".mcp.json"}, f"Legacy root file leaked into zip: {rel}"
        assert rel != "pixel-office/dist/extension.js", "VS Code extension.js must not be packaged into commercial zip"
        for idx, part in enumerate(parts):
            low = part.lower()
            assert part not in forbidden_anywhere and low not in forbidden_anywhere, (
                f"Forbidden path segment leaked into zip: {rel}"
            )
            assert not low.endswith(".egg-info"), f"Egg-info leaked into zip: {rel}"
            if part == "dist":
                assert idx == 1 and parts[0] == "pixel-office", f"Unexpected dist/ leaked into zip: {rel}"
        fname = parts[-1].lower()
        assert not fname.endswith((".map", ".pyc", ".pyo", ".env", ".bak", ".tmp", ".db", ".key", ".pem", ".lock")), (
            f"Forbidden file suffix leaked: {rel}"
        )
        assert fname not in {".ds_store", "thumbs.db"}, f"OS junk file leaked: {rel}"
        assert fname != ".env" and not fname.startswith(".env."), f"Env file leaked into zip: {rel}"
        rel_entries.add(rel)

    required_entries = (
        ".claude-plugin/marketplace.json",
        ".claude-plugin/plugin.json",
        "CAI-DAT-NHANH.cmd",
        "Makefile",
        "README.md",
        "THIRD-PARTY-NOTICES.md",
        "LICENSES/Apache-2.0.txt",
        "bin/ai-office",
        "bin/ai-office.cmd",
        "src/ai_office/cli.py",
        "mcp/office_memory_mcp.py",
        "deploy/vps/install-vps.sh",
        "deploy/vps/systemd/ai-office-tunnel.service",
        "deploy/vps/zero-trust/setup-cloudflare-tunnel.sh",
        "deploy/windows-vps/cai-dat.ps1",
        "deploy/windows-vps/cai-dat.sh",
        "templates/LUAT-CHUNG.md",
        "pixel-office/dist/cli.js",
        "pixel-office/dist/webview/index.html",
        "pixel-office/dist/hooks/claude-hook.js",
        "pixel-office/dist/hooks/claude-statusline.js",
        "pixel-office/dist/pty-host.js",
        "pixel-office/dist/assets/default-layout-1.json",
        "pixel-office/dist/assets/default-layout-2.json",
        "pixel-office/package.json",
    )
    for req in required_entries:
        assert req in rel_entries, f"Missing required commercial release file in zip: {req}"

    for exec_entry in (
        "deploy/vps/install-vps.sh",
        "deploy/vps/zero-trust/setup-cloudflare-tunnel.sh",
        "deploy/windows-vps/cai-dat.sh",
        "bin/ai-office",
        "bin/ai-office-python.sh",
        "mcp/office_memory_mcp.py",
        "pixel-office/dist/cli.js",
        "pixel-office/dist/hooks/claude-hook.js",
        "pixel-office/dist/hooks/claude-statusline.js",
    ):
        assert modes.get(exec_entry) == 0o100755, f"Expected POSIX 0o100755 on {exec_entry}, got {oct(modes.get(exec_entry, 0))}"


def _load_packager_module():
    script = REPO_ROOT / "scripts" / "package_release.py"
    spec = importlib.util.spec_from_file_location("test_package_release_mod", script)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _make_minimal_fake_repo(base: Path) -> Path:
    """Create a minimal valid repo tree for fast negative security tests of package_release.py."""
    repo = base / "fake_repo"
    files = {
        "CAI-DAT-NHANH.cmd": "@echo off\r\n",
        "Makefile": "install:\n\tbash deploy/vps/install-vps.sh\n",
        "README.md": "# Test\n",
        "THIRD-PARTY-NOTICES.md": "Apache-2.0\n",
        "pyproject.toml": '[project]\nname = "vanphongai"\nversion = "5.0.0"\n',
        ".gitattributes": "* text=auto eol=lf\n",
        ".claude-plugin/marketplace.json": json.dumps(
            {
                "name": "vanphong-ai",
                "owner": {"name": "VanPhongAI"},
                "metadata": {"description": "Test marketplace description"},
                "plugins": [{"name": "vanphong-ai", "source": "./"}],
            }
        ),
        ".claude-plugin/plugin.json": json.dumps(
            {"name": "vanphong-ai", "version": "5.0.0", "license": "Apache-2.0"}
        ),
        "LICENSES/Apache-2.0.txt": "Apache License 2.0\n",
        "bin/ai-office": "#!/usr/bin/env bash\n",
        "bin/ai-office.cmd": "@echo off\r\n",
        "src/ai_office/cli.py": "def main():\n    return 0\n",
        "mcp/office_memory_mcp.py": "#!/usr/bin/env python3\n",
        "templates/LUAT-CHUNG.md": "# Luat chung\n",
        "deploy/vps/install-vps.sh": "#!/usr/bin/env bash\n",
        "deploy/vps/systemd/ai-office-tunnel.service": "[Unit]\nDescription=Tunnel\n",
        "deploy/vps/zero-trust/setup-cloudflare-tunnel.sh": "#!/usr/bin/env bash\n",
        "deploy/windows-vps/cai-dat.ps1": "# ps1\n",
        "deploy/windows-vps/cai-dat.sh": "#!/usr/bin/env bash\n",
        "pixel-office/package.json": '{"name": "pixel-office"}\n',
        "pixel-office/dist/cli.js": "console.log('cli');\n",
        "pixel-office/dist/webview/index.html": "<html></html>\n",
        "pixel-office/dist/hooks/claude-hook.js": "console.log('hook');\n",
        "pixel-office/dist/hooks/claude-statusline.js": "console.log('status');\n",
        "pixel-office/dist/pty-host.js": "console.log('pty');\n",
        "pixel-office/dist/assets/default-layout-1.json": "{}\n",
        "pixel-office/dist/assets/default-layout-2.json": "{}\n",
        "scripts/validate_templates.py": "def validate_template_tree(_):\n    return {'ok': True}\n",
    }
    for rel, content in files.items():
        p = repo / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(content, encoding="utf-8", newline="\n")
    return repo


def test_package_release_determinism_and_extract_to_clean_staging(tmp_path: Path) -> None:
    script = REPO_ROOT / "scripts" / "package_release.py"

    # 1. Byte-for-byte determinism across 2 consecutive builds
    zip1 = tmp_path / "build1.zip"
    zip2 = tmp_path / "build2.zip"
    p1 = subprocess.run(
        [sys.executable, str(script), "--out", str(zip1)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    p2 = subprocess.run(
        [sys.executable, str(script), "--out", str(zip2)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    assert p1.returncode == 0, p1.stdout + p1.stderr
    assert p2.returncode == 0, p2.stdout + p2.stderr
    r1 = json.loads(p1.stdout)
    r2 = json.loads(p2.stdout)
    assert r1["sha256"] == r2["sha256"]
    assert zip1.read_bytes() == zip2.read_bytes()

    # 2. --extract-to stages clean commercial plugin tree and replaces stale files
    staged = tmp_path / "clean_plugin_stage"
    staged.mkdir()
    (staged / "stale_leftover.txt").write_text("old", encoding="utf-8")
    p_stage = subprocess.run(
        [sys.executable, str(script), "--extract-to", str(staged)],
        cwd=str(REPO_ROOT),
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    assert p_stage.returncode == 0, p_stage.stdout + p_stage.stderr
    stage_res = json.loads(p_stage.stdout)
    assert stage_res["ok"] is True
    assert stage_res["files_count"] == r1["files_count"]
    assert not (staged / "stale_leftover.txt").exists()
    assert not (staged / "agents").exists()
    assert not (staged / ".mcp.json").exists()
    assert not (staged / "CLAUDE.md").exists()
    assert not (staged / "pixel-office" / "dist" / "extension.js").exists()
    assert list(staged.rglob("*.map")) == []
    assert (staged / ".claude-plugin" / "marketplace.json").is_file()
    assert (staged / ".claude-plugin" / "plugin.json").is_file()
    assert (staged / "pixel-office" / "dist" / "hooks" / "claude-hook.js").is_file()
    assert len(list((staged / "bin").iterdir())) == 5
    plg = json.loads((staged / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert _resolve_exposed_plugin_skills(staged, plg["skills"]) == EXPECTED_GLOBAL_SKILLS


def test_package_release_negative_security_guards(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    mod = _load_packager_module()

    # 1. Untracked .bak / .env files in a Git-backed temp repo are excluded; extension.js & .bak in dist excluded
    git_repo = _make_minimal_fake_repo(tmp_path / "git_case")
    git_exe = shutil.which("git")
    assert git_exe is not None, "git executable required for Git-tracked collection test"
    subprocess.run([git_exe, "init"], cwd=str(git_repo), check=True, capture_output=True)
    subprocess.run([git_exe, "add", "-A"], cwd=str(git_repo), check=True, capture_output=True)
    # Place untracked secrets & junk in working tree after git add
    (git_repo / "src" / "ai_office" / "untracked.bak").write_text("backup", encoding="utf-8")
    (git_repo / "src" / "ai_office" / "leak.env").write_text("SECRET=1", encoding="utf-8")
    (git_repo / "src" / "ai_office" / "untracked_new.py").write_text("x = 1\n", encoding="utf-8")
    (git_repo / "pixel-office" / "dist" / "extension.js").write_text("vscode", encoding="utf-8")
    (git_repo / "pixel-office" / "dist" / "cli.js.map").write_text("{}", encoding="utf-8")
    (git_repo / "pixel-office" / "dist" / "junk.bak").write_text("bak", encoding="utf-8")

    collected = mod.collect_release_files(git_repo)
    assert "src/ai_office/untracked.bak" not in collected
    assert "src/ai_office/leak.env" not in collected
    assert "src/ai_office/untracked_new.py" not in collected
    assert "pixel-office/dist/extension.js" not in collected
    assert "pixel-office/dist/cli.js.map" not in collected
    assert "pixel-office/dist/junk.bak" not in collected

    # 2. Audit explicitly rejects parent traversal `..`, legacy root files, forbidden suffixes, and missing hooks
    bad_audit = mod.audit_archive_entries(
        [
            "VanPhongAI-v5.0.0/../escape.txt",
            "VanPhongAI-v5.0.0/agents/legacy/AGENTS.md",
            "VanPhongAI-v5.0.0/.mcp.json",
            "VanPhongAI-v5.0.0/CLAUDE.md",
            "VanPhongAI-v5.0.0/pixel-office/dist/extension.js",
            "VanPhongAI-v5.0.0/src/secret.pem",
            "VanPhongAI-v5.0.0/src/Thumbs.db",
        ],
        "VanPhongAI-v5.0.0",
    )
    assert any("parent_traversal" in e for e in bad_audit)
    assert any("agents/legacy/AGENTS.md" in e for e in bad_audit)
    assert any(".mcp.json" in e for e in bad_audit)
    assert any("CLAUDE.md" in e for e in bad_audit)
    assert any("extension.js" in e for e in bad_audit)
    assert any("secret.pem" in e for e in bad_audit)
    assert any("Thumbs.db" in e for e in bad_audit)

    # 3. Missing pixel-office/dist/hooks/claude-hook.js fails preflight cleanly
    missing_repo = _make_minimal_fake_repo(tmp_path / "missing_hook_case")
    (missing_repo / "pixel-office" / "dist" / "hooks" / "claude-hook.js").unlink()
    with pytest.raises(FileNotFoundError, match=r"pixel-office/dist/hooks/claude-hook\.js"):
        mod.collect_release_files(missing_repo)

    # 4. Symlink or Windows NTFS junction escaping repo_root is rejected
    esc_repo = _make_minimal_fake_repo(tmp_path / "escape_case")
    outside_dir = tmp_path / "outside_secret_dir"
    outside_dir.mkdir()
    outside_file = outside_dir / "secret.txt"
    outside_file.write_text("DO_NOT_LEAK", encoding="utf-8")

    symlink_target = esc_repo / "src" / "ai_office" / "escaped_link"
    created_link = False
    try:
        os.symlink(outside_file, symlink_target)
        created_link = True
    except OSError:
        if os.name == "nt":
            mk = subprocess.run(
                ["cmd", "/c", "mklink", "/J", str(symlink_target), str(outside_dir)],
                capture_output=True,
                text=True,
                check=False,
            )
            created_link = mk.returncode == 0

    if created_link:
        with pytest.raises(ValueError, match=r"Symlink|junction|escape"):
            mod.collect_release_files(esc_repo)

    # Also verify symlink check directly via monkeypatch even without OS symlink privilege
    sym_repo = _make_minimal_fake_repo(tmp_path / "mock_symlink_case")
    orig_is_symlink = Path.is_symlink
    target_readme = (sym_repo / "README.md").resolve()
    monkeypatch.setattr(
        Path,
        "is_symlink",
        lambda self: True if self.resolve() == target_readme else orig_is_symlink(self),
    )
    with pytest.raises(ValueError, match=r"Symlink"):
        mod.collect_release_files(sym_repo)


def test_cai_dat_nhanh_cmd_parser_and_vietnamese_path(tmp_path: Path) -> None:
    if os.name != "nt":
        pytest.skip("CAI-DAT-NHANH.cmd is Windows-only")

    cmd_src = REPO_ROOT / "CAI-DAT-NHANH.cmd"
    vn_root = tmp_path / "Gói Bản Quyền"
    (vn_root / "deploy" / "windows-vps").mkdir(parents=True)
    cmd_copy = vn_root / "CAI-DAT-NHANH.cmd"
    shutil.copy2(cmd_src, cmd_copy)

    # Stub cai-dat.ps1 to assert exact arguments forwarded without duplicates or glob breakage
    (vn_root / "deploy" / "windows-vps" / "cai-dat.ps1").write_text(
        'param([string]$Muc="", [string[]]$Phan=@(), [switch]$DangKyPlugin, [switch]$Go, [switch]$TaiMoi)\n'
        'Write-Output ("MUC=" + $Muc + "|PHAN=" + ($Phan -join ",") + "|PLG=" + $DangKyPlugin + "|GO=" + $Go + "|TAIMOI=" + $TaiMoi)\n',
        encoding="utf-8-sig",
        newline="\n",
    )
    env = dict(os.environ, AI_OFFICE_NO_PAUSE="1")

    cases = [
        ([], "MUC=1|PHAN=|PLG=True|GO=False|TAIMOI=False"),
        (["-DangKyPlugin"], "MUC=1|PHAN=|PLG=True|GO=False|TAIMOI=False"),
        (["-Muc", "kiem"], "MUC=kiem|PHAN=|PLG=False|GO=False|TAIMOI=False"),
        (["-Muc:kiem"], "MUC=kiem|PHAN=|PLG=False|GO=False|TAIMOI=False"),
        (["-Phan", "zerotts"], "MUC=|PHAN=zerotts|PLG=False|GO=False|TAIMOI=False"),
        (["-Go"], "MUC=|PHAN=|PLG=False|GO=True|TAIMOI=False"),
        (["-Muc", "3", "-DangKyPlugin"], "MUC=3|PHAN=|PLG=True|GO=False|TAIMOI=False"),
    ]
    for argv, expected in cases:
        proc = subprocess.run(
            ["cmd", "/c", str(cmd_copy), *argv],
            env=env,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=30,
            check=False,
        )
        assert proc.returncode == 0, f"CAI-DAT-NHANH.cmd {argv} failed:\n{proc.stdout}\n{proc.stderr}"
        assert proc.stdout.strip() == expected, f"Args {argv}: expected {expected!r}, got {proc.stdout.strip()!r}"

    # Verify real CAI-DAT-NHANH.cmd -Muc:kiem works read-only on real repo
    ro_home = tmp_path / "ro_colon_home"
    ro_env = dict(os.environ, AI_OFFICE_HOME=str(ro_home), AI_OFFICE_NO_PAUSE="1")
    proc_real = subprocess.run(
        ["cmd", "/c", str(cmd_src), "-Muc:kiem"],
        cwd=str(tmp_path),
        env=ro_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    assert proc_real.returncode == 0, f"CAI-DAT-NHANH.cmd -Muc:kiem failed:\n{proc_real.stdout}\n{proc_real.stderr}"
    assert not ro_home.exists()


def test_cai_dat_ps1_register_plugin_upgrade_and_error_propagation(tmp_path: Path) -> None:
    if os.name != "nt":
        pytest.skip("cai-dat.ps1 is Windows-only")

    cai_dat_ps1 = REPO_ROOT / "deploy" / "windows-vps" / "cai-dat.ps1"
    mock_bin = tmp_path / "mock_bin"
    mock_bin.mkdir()
    log_file = tmp_path / "claude_calls.log"

    # Mock claude.cmd controlled via MOCK_CLAUDE_MODE env var (label dispatch avoids cmd nested-if exit quirk)
    mock_claude = mock_bin / "claude.cmd"
    mock_claude.write_bytes(
        (
            "@echo off\r\n"
            'if "%~1"=="--version" goto :do_ver\r\n'
            'echo %*>>"%MOCK_CLAUDE_LOG%"\r\n'
            'if "%~1 %~2 %~3"=="plugin marketplace remove" goto :do_rm\r\n'
            'if "%~1 %~2 %~3"=="plugin marketplace add" goto :do_add\r\n'
            'if "%~1 %~2"=="plugin install" goto :do_inst\r\n'
            'if "%~1 %~2"=="plugin update" goto :do_upd\r\n'
            "exit /b 0\r\n"
            ":do_ver\r\n"
            "echo 2.1.332 Mock Claude\r\n"
            "exit /b 0\r\n"
            ":do_rm\r\n"
            'if "%MOCK_CLAUDE_MODE%"=="fresh" (\r\n'
            "  echo Marketplace not found\r\n"
            "  exit /b 1\r\n"
            ")\r\n"
            "echo Removed marketplace\r\n"
            "exit /b 0\r\n"
            ":do_add\r\n"
            'if "%MOCK_CLAUDE_MODE%"=="fail_add" (\r\n'
            "  echo Fatal marketplace add error\r\n"
            "  exit /b 1\r\n"
            ")\r\n"
            "echo Added marketplace\r\n"
            "exit /b 0\r\n"
            ":do_inst\r\n"
            'if "%MOCK_CLAUDE_MODE%"=="upgrade" (\r\n'
            "  echo Plugin already installed\r\n"
            "  exit /b 1\r\n"
            ")\r\n"
            "echo Installed plugin\r\n"
            "exit /b 0\r\n"
            ":do_upd\r\n"
            "echo Updated plugin\r\n"
            "exit /b 0\r\n"
        ).encode("utf-8")
    )

    def _make_fake_zip_engine(name: str) -> Path:
        eng = tmp_path / name
        (eng / ".claude-plugin").mkdir(parents=True)
        (eng / ".claude-plugin" / "marketplace.json").write_text('{"name":"vanphong-ai"}\n', encoding="utf-8")
        (eng / ".claude-plugin" / "plugin.json").write_text('{"name":"vanphong-ai"}\n', encoding="utf-8")
        return eng

    eng_v1 = _make_fake_zip_engine("VanPhongAI-v5.0.0")
    eng_v2 = _make_fake_zip_engine("VanPhongAI-v5.0.1")

    base_env = dict(os.environ)
    base_env["PATH"] = f"{mock_bin};{os.environ.get('PATH', '')}"
    base_env["MOCK_CLAUDE_LOG"] = str(log_file)
    base_env["AI_OFFICE_HOME"] = str(tmp_path / "ai_office_home")

    # (a) Clean install on extracted .zip v1
    env_fresh = dict(base_env, MOCK_CLAUDE_MODE="fresh")
    p_fresh = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(cai_dat_ps1),
            "-Muc",
            "kiem",
            "-DangKyPlugin",
            "-EngineRoot",
            str(eng_v1),
        ],
        env=env_fresh,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    assert p_fresh.returncode == 0, p_fresh.stdout + p_fresh.stderr
    lines_fresh = [ln.strip() for ln in log_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert any("plugin marketplace remove vanphong-ai" in ln for ln in lines_fresh)
    assert any("plugin marketplace add" in ln and str(eng_v1) in ln for ln in lines_fresh)
    assert any("plugin install vanphong-ai@vanphong-ai" in ln for ln in lines_fresh)

    # (b) Upgrade repointing to extracted .zip v2 (remove -> add v2 -> install already -> update)
    log_file.unlink()
    env_upg = dict(base_env, MOCK_CLAUDE_MODE="upgrade")
    p_upg = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(cai_dat_ps1),
            "-Muc",
            "kiem",
            "-DangKyPlugin",
            "-EngineRoot",
            str(eng_v2),
        ],
        env=env_upg,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    assert p_upg.returncode == 0, p_upg.stdout + p_upg.stderr
    lines_upg = [ln.strip() for ln in log_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert any("plugin marketplace remove vanphong-ai" in ln for ln in lines_upg)
    assert any("plugin marketplace add" in ln and str(eng_v2) in ln for ln in lines_upg)
    assert any("plugin install vanphong-ai@vanphong-ai" in ln for ln in lines_upg)
    assert any("plugin update vanphong-ai@vanphong-ai" in ln for ln in lines_upg)

    # (c) Real non-zero error from claude plugin marketplace add propagates exit 1
    log_file.unlink()
    env_fail = dict(base_env, MOCK_CLAUDE_MODE="fail_add")
    p_fail = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(cai_dat_ps1),
            "-Muc",
            "kiem",
            "-DangKyPlugin",
            "-EngineRoot",
            str(eng_v2),
        ],
        env=env_fail,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    assert p_fail.returncode == 1, f"Expected exit 1 on claude failure, got {p_fail.returncode}:\n{p_fail.stdout}"
    assert "LỖI:" in p_fail.stdout

    # (d) Git dev checkout auto-stages clean plugin dir into <AI_OFFICE_HOME>/plugin-src
    log_file.unlink()
    stage_home = tmp_path / "git_stage_home"
    env_git = dict(base_env, MOCK_CLAUDE_MODE="fresh", AI_OFFICE_HOME=str(stage_home))
    p_git = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(cai_dat_ps1),
            "-Muc",
            "kiem",
            "-DangKyPlugin",
            "-EngineRoot",
            str(REPO_ROOT),
        ],
        env=env_git,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=120,
        check=False,
    )
    assert p_git.returncode == 0, p_git.stdout + p_git.stderr
    expected_staged = stage_home / "plugin-src"
    assert expected_staged.is_dir()
    assert not (expected_staged / "agents").exists()
    assert not (expected_staged / ".mcp.json").exists()
    assert not (expected_staged / "CLAUDE.md").exists()
    lines_git = [ln.strip() for ln in log_file.read_text(encoding="utf-8").splitlines() if ln.strip()]
    assert any("plugin marketplace add" in ln and str(expected_staged) in ln for ln in lines_git)


def test_cai_dat_ps1_detects_stale_editable_venv_engine_root(tmp_path: Path) -> None:
    if os.name != "nt":
        pytest.skip("cai-dat.ps1 is Windows-only")

    cai_dat_ps1 = REPO_ROOT / "deploy" / "windows-vps" / "cai-dat.ps1"
    old_engine = tmp_path / "VanPhongAI-v5.0.0-old"
    (old_engine / "src" / "ai_office").mkdir(parents=True)
    (old_engine / "src" / "ai_office" / "__init__.py").write_text("__version__ = '5.0.0'\n", encoding="utf-8")

    new_engine = tmp_path / "VanPhongAI-v5.0.1-new"
    new_engine.mkdir()

    # Provide minimal stub modules for all core extras so only ai_office.__file__ containment differentiates old vs new
    stub_deps = tmp_path / "stub_deps"
    stub_deps.mkdir()
    for mod_name in ("yaml", "fastapi", "uvicorn", "sqlite_vec", "onnxruntime", "PIL", "playwright"):
        (stub_deps / f"{mod_name}.py").write_text("# stub\n", encoding="utf-8")

    json_stale = tmp_path / "status_stale.json"
    json_match = tmp_path / "status_match.json"

    env = dict(os.environ)
    env["AI_OFFICE_HOME"] = str(tmp_path / "ro_home_status")
    env["AI_OFFICE_PYTHON"] = sys.executable
    env["PYTHONPATH"] = os.pathsep.join([str(old_engine / "src"), str(stub_deps)])

    # 1. Point EngineRoot at NEW folder while ai_office.__file__ still resolves inside OLD folder
    p_stale = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(cai_dat_ps1),
            "-Muc",
            "kiem",
            "-EngineRoot",
            str(new_engine),
            "-Json",
            str(json_stale),
        ],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    assert p_stale.returncode == 0, p_stale.stdout + p_stale.stderr
    stale_data = json.loads(json_stale.read_text(encoding="utf-8-sig"))
    assert stale_data["vanphong-core"]["co"] is False, (
        "Get-TrangThai must report vanphong-core as NOT matching when ai_office.__file__ is outside EngineRoot"
    )
    assert "Engine cũ" in stale_data["vanphong-core"]["phienBan"]

    # 2. Point EngineRoot at OLD folder where ai_office.__file__ actually resolves -> co must be True
    p_match = subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(cai_dat_ps1),
            "-Muc",
            "kiem",
            "-EngineRoot",
            str(old_engine),
            "-Json",
            str(json_match),
        ],
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )
    assert p_match.returncode == 0, p_match.stdout + p_match.stderr
    match_data = json.loads(json_match.read_text(encoding="utf-8-sig"))
    assert match_data["vanphong-core"]["co"] is True


def test_package_release_refuses_stale_pixel_office_build(tmp_path: Path) -> None:
    """dist/ của pixel-office không nằm trong git: bản dựng cũ (thiếu tiêu đề chủ shop, thiếu thẻ Tuần này) thì không đóng gói."""
    mod = _load_packager_module()
    repo = _make_minimal_fake_repo(tmp_path / "stale_case")
    err, _plan = mod._prepare_release_plan(repo)
    assert err is not None and err["error"] == "pixel_office_build_stale"
    assert any("dist/cli.js" in m and "x-vanphong-chu" in m for m in err["missing_markers"])
    assert any("dist/cli.js" in m and "x-vanphong-ky" in m for m in err["missing_markers"])
    assert any("dist/webview" in m and "Tuần này" in m for m in err["missing_markers"])
    assert "npm run build" in err["hint"]

    (repo / "pixel-office" / "dist" / "cli.js").write_text("const OWNER_HEADER = 'x-vanphong-chu';\n", encoding="utf-8")
    err, _plan = mod._prepare_release_plan(repo)
    assert err is not None and 'pixel-office/dist/cli.js thiếu "x-vanphong-ky"' in err["missing_markers"]

    (repo / "pixel-office" / "dist" / "cli.js").write_text(
        "const OWNER_HEADER = 'x-vanphong-chu';\nconst KY_HEADER = 'x-vanphong-ky';\n", encoding="utf-8"
    )
    err, _plan = mod._prepare_release_plan(repo)
    assert err is not None and err["missing_markers"] == ['pixel-office/dist/webview thiếu "Tuần này"']

    assets = repo / "pixel-office" / "dist" / "webview" / "assets"
    assets.mkdir(parents=True)
    (assets / "index-abc.js").write_text('const t="Tuần này";\n', encoding="utf-8")
    assert mod.check_pixel_build_fresh(repo) == []
    err, _plan = mod._prepare_release_plan(repo)
    assert err is None or err.get("error") != "pixel_office_build_stale"


def test_real_pixel_office_build_is_fresh() -> None:
    """Bản dựng trong máy phát triển phải mới trước khi đóng gói (chạy `npm run build` ở gốc pixel-office)."""
    mod = _load_packager_module()
    if not (REPO_ROOT / "pixel-office" / "dist" / "cli.js").is_file():
        pytest.skip("Chưa dựng pixel-office trên máy này")
    assert mod.check_pixel_build_fresh(REPO_ROOT) == []
