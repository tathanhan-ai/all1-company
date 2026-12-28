"""Test Suite 13: Real Video Pipeline (`autovideo` + `san-xuat` + Remotion) & Windows VPS 24/7 Runtime."""

from __future__ import annotations

import importlib.util
import re
import unicodedata
from pathlib import Path

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES_ROOT = REPO_ROOT / "templates"

STALE_BRAIN_RE = re.compile(r"(?<![a-zA-Z0-9_-])brain/")
STALE_ALL1_CMD_RE = re.compile(r"/all1-company:[a-zA-Z0-9_-]+")
STALE_CAI_DAT_CMD_RE = re.compile(r"(?<![a-zA-Z0-9_./-])/cai-dat(?![a-zA-Z0-9_.-])")
BINARY_SUFFIXES: frozenset[str] = frozenset(
    {".mp3", ".wav", ".ogg", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".woff", ".woff2", ".ttf", ".otf", ".ico", ".pdf", ".glb"}
)


def _load_validate_template_tree():
    script_path = REPO_ROOT / "scripts" / "validate_templates.py"
    assert script_path.is_file(), f"Missing template validator script: {script_path}"
    spec = importlib.util.spec_from_file_location("validate_templates", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_template_tree


def test_autovideo_and_san_xuat_assets_vendored_cleanly() -> None:
    av = TEMPLATES_ROOT / "skills" / "autovideo"
    assert av.is_dir(), "templates/skills/autovideo/ must exist"

    # 1. Core top-level markdown docs & valid single-line YAML frontmatter description (<= 1,024 chars)
    for top_doc in (
        "SKILL.md",
        "CAI-DAT.md",
        "GIOI-THIEU.md",
        "HUONG-DAN-CHI-TIET.md",
        "HUONG-DAN-SU-DUNG.md",
    ):
        assert (av / top_doc).is_file(), f"Missing autovideo top-level doc: {top_doc}"

    skill_text = (av / "SKILL.md").read_text(encoding="utf-8")
    assert skill_text.startswith("---\n"), "autovideo/SKILL.md must start with YAML frontmatter"
    fm_raw = skill_text.split("---\n", 2)[1]
    fm = yaml.safe_load(fm_raw)
    assert fm["name"] == "autovideo"
    desc = fm["description"]
    assert isinstance(desc, str) and "\n" not in desc and "\r" not in desc and 0 < len(desc) <= 1_024
    assert "ai-office video" in skill_text
    assert "campaigns/" in skill_text
    assert "thanh-pham/" in skill_text
    assert "deploy/windows-vps/cai-dat.ps1" in skill_text
    assert "${CLAUDE_PLUGIN_ROOT}" not in skill_text

    # 2. Required directories and script inventory (23 Python scripts + README.md; mo_chrome.py strictly ABSENT;
    #    docs/26 added dung_khung_doc.py and khop_phu_de.py)
    for sub in ("formats", "phong-cach", "references", "tools", "scripts", "remotion-kit", "thu-vien-sfx"):
        assert (av / sub).is_dir(), f"Missing autovideo subdirectory: {sub}/"

    for script_name in (
        "kiem_ban_giao.py",
        "tao_giong.py",
        "kiem_moi_truong.py",
        "kiem_prompt_anh.py",
        "README.md",
    ):
        assert (av / "scripts" / script_name).is_file(), f"Missing autovideo script: scripts/{script_name}"

    py_scripts = sorted((av / "scripts").glob("*.py"))
    assert len(py_scripts) == 23, f"Expected 23 Python scripts under autovideo/scripts/, found {len(py_scripts)}"
    assert not (av / "scripts" / "mo_chrome.py").exists(), "scripts/mo_chrome.py must remain strictly excluded"
    assert not any(p.name in ("__pycache__", "node_modules") for p in av.rglob("*")), (
        "Vendored autovideo tree must not contain __pycache__ or node_modules"
    )

    # 3. Format recipes, tool profiles, Remotion kit template, and exact 86 SFX .mp3 files
    format_recipes = [p for p in (av / "formats").glob("*.md") if p.name not in ("MUC-LUC.md", "_mau-cong-thuc-dang-video.md")]
    assert len(format_recipes) == 15, f"Expected 15 format recipes, found {len(format_recipes)}"
    tool_profiles = [p for p in (av / "tools").glob("*.md") if p.name != "_mau-ho-so-cong-cu.md"]
    assert len(tool_profiles) == 5, f"Expected 5 tool profiles, found {len(tool_profiles)}"

    assert (av / "remotion-kit" / "kit" / "package.json").is_file()
    sfx_mp3s = sorted((av / "thu-vien-sfx").rglob("*.mp3"))
    assert len(sfx_mp3s) == 86, f"Expected exactly 86 SFX .mp3 files under thu-vien-sfx/, found {len(sfx_mp3s)}"
    assert (av / "thu-vien-sfx" / "MUC-LUC.csv").is_file()

    # 4. Voiceover architecture: edge-tts default in tao_giong.py; ZeroTTS optional offline fallback in san-xuat
    tao_giong_text = (av / "scripts" / "tao_giong.py").read_text(encoding="utf-8")
    assert "edge-tts" in tao_giong_text and "edge_tts" in tao_giong_text
    assert 'GIONG_MAC_DINH = "vi-VN-HoaiMyNeural"' in tao_giong_text

    san_xuat_root = TEMPLATES_ROOT / "modules" / "san-xuat"
    danh_muc_text = (san_xuat_root / "DANH-MUC-SKILL.md").read_text(encoding="utf-8")
    assert not STALE_CAI_DAT_CMD_RE.search(danh_muc_text), "san-xuat/DANH-MUC-SKILL.md must replace /cai-dat"
    assert "deploy/windows-vps/cai-dat.ps1" in danh_muc_text
    assert "ai-office video check-env" in danh_muc_text

    for sk in ("doc-loi-tieng-viet", "chuan-bi-hinh", "dung-video-khung-doc"):
        sk_path = san_xuat_root / "skills" / sk / "SKILL.md"
        assert sk_path.is_file(), f"Missing san-xuat module skill: {sk_path}"

    doc_loi_text = (san_xuat_root / "skills" / "doc-loi-tieng-viet" / "SKILL.md").read_text(encoding="utf-8")
    assert "edge-tts" in doc_loi_text, "doc-loi-tieng-viet must reference edge-tts default via autovideo"
    assert "ZeroTTS" in doc_loi_text, "doc-loi-tieng-viet must retain ZeroTTS as optional offline fallback"
    assert "autovideo" in doc_loi_text

    chuan_bi_text = (san_xuat_root / "skills" / "chuan-bi-hinh" / "SKILL.md").read_text(encoding="utf-8")
    assert "ai-office video" in chuan_bi_text and "autovideo" in chuan_bi_text

    dung_video_text = (san_xuat_root / "skills" / "dung-video-khung-doc" / "SKILL.md").read_text(encoding="utf-8")
    assert "ai-office video qa-delivery" in dung_video_text and "remotion-kit" in dung_video_text

    # 5. Legal notices retain Mixkit and Remotion
    notices_text = (TEMPLATES_ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
    assert "Mixkit" in notices_text
    assert "Remotion" in notices_text

    # 6. Full hygiene across vendored autovideo and san-xuat text assets
    for scope_dir in (av, san_xuat_root):
        for file_path in sorted(p for p in scope_dir.rglob("*") if p.is_file()):
            if file_path.suffix.lower() in BINARY_SUFFIXES:
                continue
            raw_bytes = file_path.read_bytes()
            assert not raw_bytes.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {file_path}"
            text = raw_bytes.decode("utf-8")
            assert "\r" not in text, f"CRLF found in {file_path}"
            assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {file_path}"
            assert STALE_BRAIN_RE.search(text) is None, f"Stale brain/ ref in {file_path}"
            assert STALE_ALL1_CMD_RE.search(text) is None, f"Stale /all1-company: prefix in {file_path}"
            assert STALE_CAI_DAT_CMD_RE.search(text) is None, f"Stale /cai-dat ref in {file_path}"

    # 7. Global template validator passes cleanly with autovideo + truc-ban (42 core + 45 module skills)
    validate_template_tree = _load_validate_template_tree()
    report = validate_template_tree(TEMPLATES_ROOT)
    assert report["ok"] is True, f"validate_template_tree failed: {report}"
    assert report["core_skills_count"] == 50  # +khung-ban-hang, +nhan-rong (docs/37), +lam-theo-lenh-chu (docs/34), +bang-canh-flow (docs/26), +xay-kenh-tu-so-0, +thu-so-lieu-fanpage, +pheu-va-tu-khoa
    assert report["module_skills_count"] == 58  # +4 của sale-cskh (docs/37), +dung-video-flow (docs/26), +hen-gio-business-suite (fanpage 1a), +lam-theo-video-mau, +tra-loi-khach-all1, +cham-khach-im-lang
    assert report["stale_brain_refs"] == []
    assert report["stale_all1_cmds"] == []
    assert report["nfd_files"] == []
    assert report["crlf_files"] == []
    assert report["invalid_skill_descriptions"] == []


# ---------------------------------------------------------------------------
# Task 2: Video Pipeline Python Wrapper, CLI (`ai-office video`) & MCP Tools
# ---------------------------------------------------------------------------


def test_resolve_video_python_priority_order(tmp_path: Path, monkeypatch) -> None:
    import os
    import sys

    from ai_office.video_pipeline import resolve_video_python

    fake_eng = tmp_path / "engine"
    venv_py = fake_eng / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    venv_py.parent.mkdir(parents=True, exist_ok=True)
    venv_py.write_text("", encoding="utf-8")

    env_video_py = tmp_path / "custom_video_py.exe"
    env_video_py.write_text("", encoding="utf-8")
    env_all1_py = tmp_path / "custom_all1_py.exe"
    env_all1_py.write_text("", encoding="utf-8")

    # 1. AI_OFFICE_VIDEO_PYTHON wins over ALL1_PYTHON and .venv
    monkeypatch.setenv("AI_OFFICE_VIDEO_PYTHON", str(env_video_py))
    monkeypatch.setenv("ALL1_PYTHON", str(env_all1_py))
    assert Path(resolve_video_python(fake_eng)).resolve() == env_video_py.resolve()

    # 2. Missing AI_OFFICE_VIDEO_PYTHON falls through to ALL1_PYTHON
    monkeypatch.setenv("AI_OFFICE_VIDEO_PYTHON", str(tmp_path / "does_not_exist.exe"))
    assert Path(resolve_video_python(fake_eng)).resolve() == env_all1_py.resolve()

    # 3. Unset both env vars -> engine_root/.venv
    monkeypatch.delenv("AI_OFFICE_VIDEO_PYTHON", raising=False)
    monkeypatch.delenv("ALL1_PYTHON", raising=False)
    assert Path(resolve_video_python(fake_eng)).resolve() == venv_py.resolve()

    # 4. No .venv -> sys.executable fallback
    empty_eng = tmp_path / "empty_engine"
    empty_eng.mkdir()
    assert resolve_video_python(empty_eng) == sys.executable


def test_video_lint_prompt_handles_vietnamese_path_and_returns_json(tmp_path: Path) -> None:
    import pytest

    from ai_office.video_pipeline import video_lint_prompt

    p = tmp_path / "Dự Án Thử" / "C01.txt"
    p.parent.mkdir(parents=True)
    p.write_text(
        "Cinematic glossy commercial shot with studio lighting, 9:16 vertical.",
        encoding="utf-8",
    )

    res = video_lint_prompt(p, engine_root=REPO_ROOT)
    assert res["ok"] is True
    assert isinstance(res["exit_code"], int) and res["exit_code"] == 0
    assert bool(res["output"])
    assert "C01.txt" in res["prompt_file"]
    assert isinstance(res.get("report"), dict)
    assert res["report"].get("canh_bao") or res["report"].get("loi")

    # Strict mode passes --nghiem -> exit code 3 on warnings/errors
    res_strict = video_lint_prompt(p, max_chars=3700, strict=True, engine_root=REPO_ROOT)
    assert res_strict["ok"] is False
    assert res_strict["exit_code"] == 3

    with pytest.raises(FileNotFoundError):
        video_lint_prompt(tmp_path / "Dự Án Thử" / "khong_ton_tai.txt", engine_root=REPO_ROOT)

    # Running vendored scripts must never pollute templates/ with __pycache__
    assert not (REPO_ROOT / "templates" / "skills" / "autovideo" / "scripts" / "__pycache__").exists()


def test_init_remotion_copies_kit_without_mutating_template(tmp_path: Path) -> None:
    import pytest

    from ai_office.video_pipeline import init_remotion_project

    src_kit = (REPO_ROOT / "templates" / "skills" / "autovideo" / "remotion-kit" / "kit").resolve()
    orig_pkg = (src_kit / "package.json").read_bytes()

    ws = tmp_path / "Công Ty Thử"
    res = init_remotion_project(ws, "chien-dich-01", engine_root=REPO_ROOT)
    assert res["ok"] is True
    assert res["campaign_slug"] == "chien-dich-01"
    assert res["files_copied"] > 0

    dest = Path(res["remotion_dir"]).resolve()
    assert (dest / "package.json").is_file()
    assert dest != src_kit
    assert dest == (ws / "campaigns" / "chien-dich-01" / "remotion").resolve()

    # Mutating copied file MUST NEVER mutate the template kit
    (dest / "package.json").write_text('{"name": "mutated-copy"}\n', encoding="utf-8")
    assert (src_kit / "package.json").read_bytes() == orig_pkg

    # Refuses overwrite by default; succeeds when overwrite=True
    with pytest.raises(FileExistsError):
        init_remotion_project(ws, "chien-dich-01", engine_root=REPO_ROOT)

    res_ow = init_remotion_project(ws, "chien-dich-01", engine_root=REPO_ROOT, overwrite=True)
    assert res_ow["ok"] is True
    assert (dest / "package.json").read_bytes() == orig_pkg

    # Rejects traversal and invalid slugs
    for bad_slug in ("../escape", "..\\escape", "a/b", "_leading", "UPPER", "", "a" * 65):
        with pytest.raises(ValueError):
            init_remotion_project(ws, bad_slug, engine_root=REPO_ROOT)


def test_run_autovideo_script_blocks_path_traversal_and_private_helpers() -> None:
    import pytest

    from ai_office.video_pipeline import run_autovideo_script, video_check_env

    for bad_script in (
        "../cli.py",
        "..\\x.py",
        "_chung.py",
        "_tong_hop.py",
        "mo_chrome.py",
        "sub/kiem_moi_truong.py",
        "README.md",
        "",
    ):
        with pytest.raises(ValueError):
            run_autovideo_script(bad_script, engine_root=REPO_ROOT)

    with pytest.raises(FileNotFoundError):
        run_autovideo_script("khong_ton_tai.py", engine_root=REPO_ROOT)

    env_res = video_check_env(engine_root=REPO_ROOT)
    assert env_res["ok"] is True
    assert env_res["exit_code"] == 0
    assert "KIỂM TRA MÔI TRƯỜNG AUTOVIDEO" in env_res["output"]


def test_video_cli_and_mcp_tools_dispatch(tmp_path: Path, monkeypatch, capsys) -> None:
    import json

    from ai_office import cli
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool
    from ai_office.memory_store import OfficeMemoryStore

    tool_names = [t["name"] for t in MCP_TOOLS_V3]
    for expected in ("video_check_env", "video_lint_prompt", "video_qa_delivery", "approve_wiki_page"):
        assert expected in tool_names

    ws = tmp_path / "Văn Phòng Video"
    prompt_file = ws / "prompts" / "C01.txt"
    prompt_file.parent.mkdir(parents=True, exist_ok=True)
    prompt_file.write_text(
        "Cinematic glossy commercial shot with studio lighting, 9:16 vertical.",
        encoding="utf-8",
    )

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        mcp_env = dispatch_tool(store, "video_check_env", {})
        assert mcp_env["ok"] is True
        assert "KIỂM TRA MÔI TRƯỜNG AUTOVIDEO" in mcp_env["output"]

        mcp_lint = dispatch_tool(
            store,
            "video_lint_prompt",
            {"prompt_file": str(prompt_file), "max_chars": 3700, "strict": False},
        )
        assert mcp_lint["ok"] is True
        assert mcp_lint["exit_code"] == 0
        assert bool(mcp_lint["output"])

        # Relative prompt_file resolves against store.office_root
        mcp_lint_rel = dispatch_tool(store, "video_lint_prompt", {"prompt_file": "prompts/C01.txt"})
        assert mcp_lint_rel["ok"] is True

        # Missing files return structured dicts cleanly without crashing MCP dispatch
        mcp_lint_missing = dispatch_tool(
            store,
            "video_lint_prompt",
            {"prompt_file": str(ws / "prompts" / "missing.txt")},
        )
        assert mcp_lint_missing["ok"] is False
        assert mcp_lint_missing.get("error")

        mcp_qa_missing = dispatch_tool(
            store,
            "video_qa_delivery",
            {"mp4_path": str(ws / "giao" / "missing.mp4")},
        )
        assert mcp_qa_missing["ok"] is False
        assert mcp_qa_missing.get("error")
    finally:
        store.close()

    # CLI: global --workspace + --slug flag
    rc_init = cli.main(["--workspace", str(ws), "video", "init-remotion", "--slug", "chien-dich-cli"])
    assert rc_init == 0
    out_init = json.loads(capsys.readouterr().out)
    assert out_init["ok"] is True
    assert (Path(out_init["remotion_dir"]) / "package.json").is_file()

    # CLI: positional slug + subcommand --workspace
    rc_init_pos = cli.main(["video", "init-remotion", "chien-dich-pos", "--workspace", str(ws)])
    assert rc_init_pos == 0
    out_init_pos = json.loads(capsys.readouterr().out)
    assert out_init_pos["ok"] is True
    assert out_init_pos["campaign_slug"] == "chien-dich-pos"

    # CLI: lint-prompt
    rc_lint = cli.main(["video", "lint-prompt", str(prompt_file), "--max-chars", "3700"])
    assert rc_lint == 0
    out_lint = json.loads(capsys.readouterr().out)
    assert out_lint["ok"] is True
    assert out_lint["exit_code"] == 0

    # CLI: check-env
    rc_env = cli.main(["video", "check-env"])
    assert rc_env == 0
    out_env = json.loads(capsys.readouterr().out)
    assert out_env["ok"] is True

    # CLI: run with -- separator and traversal blocking
    rc_run = cli.main(["video", "run", "kiem_prompt_anh.py", "--", str(prompt_file), "--toi-da", "3700"])
    assert rc_run == 0
    out_run = json.loads(capsys.readouterr().out)
    assert out_run["ok"] is True

    rc_bad = cli.main(["video", "run", "../cli.py"])
    assert rc_bad == 1
    out_bad = json.loads(capsys.readouterr().out)
    assert out_bad["ok"] is False

    # CLI: qa-delivery on missing mp4 returns exit 1 with structured JSON
    rc_qa = cli.main(["video", "qa-delivery", str(ws / "giao" / "missing.mp4")])
    assert rc_qa == 1
    out_qa = json.loads(capsys.readouterr().out)
    assert out_qa["ok"] is False


def test_video_qa_delivery_flags_validation_and_corrupt_mp4_handling(tmp_path: Path, monkeypatch) -> None:
    import pytest

    from ai_office import video_pipeline
    from ai_office.video_pipeline import video_qa_delivery

    dummy_mp4 = tmp_path / "Dự Án Video" / "ban-cuoi.mp4"
    dummy_mp4.parent.mkdir(parents=True, exist_ok=True)
    dummy_mp4.write_bytes(b"not-a-real-mp4-header")

    # Rejects missing file and malformed resolution
    with pytest.raises(FileNotFoundError):
        video_qa_delivery(tmp_path / "missing.mp4", engine_root=REPO_ROOT)
    with pytest.raises(ValueError):
        video_qa_delivery(dummy_mp4, resolution="--bad-flag", engine_root=REPO_ROOT)

    # Verify exact kiem_ban_giao.py CLI flags passed through run_autovideo_script
    captured: dict[str, object] = {}

    def _fake_run(script_name: str, extra_args=None, *, cwd=None, engine_root=None, timeout_sec=120):
        captured["script_name"] = script_name
        captured["extra_args"] = list(extra_args or [])
        return {
            "ok": True,
            "exit_code": 0,
            "script": script_name,
            "python": "python",
            "stdout": "OK",
            "stderr": "",
            "output": "OK",
        }

    monkeypatch.setattr(video_pipeline, "run_autovideo_script", _fake_run)
    res_mock = video_qa_delivery(
        dummy_mp4,
        resolution="1080x1920",
        fps=30,
        check_correlation=True,
        strict=True,
        engine_root=REPO_ROOT,
    )
    assert res_mock["ok"] is True
    assert captured["script_name"] == "kiem_ban_giao.py"
    args = captured["extra_args"]
    assert str(dummy_mp4.resolve()) == args[0]
    assert "--kich-thuoc" in args and "1080x1920" in args
    assert "--fps" in args and "30" in args
    assert "--tuong-quan" in args
    assert "--nghiem" in args
    assert "-o" in args

    # Restore real runner and confirm real kiem_ban_giao.py fails cleanly on corrupt MP4 without encoding crash
    monkeypatch.undo()
    res_real = video_qa_delivery(dummy_mp4, resolution="1080x1920", fps=24, engine_root=REPO_ROOT)
    assert res_real["ok"] is False
    assert isinstance(res_real["exit_code"], int) and res_real["exit_code"] != 0
    assert bool(res_real["output"])


def test_resolve_video_python_preserves_pep405_venv_symlink(tmp_path: Path, monkeypatch) -> None:
    import os

    from ai_office import video_pipeline

    monkeypatch.delenv("AI_OFFICE_VIDEO_PYTHON", raising=False)
    monkeypatch.delenv("ALL1_PYTHON", raising=False)

    base_py = tmp_path / "base_python" / ("python.exe" if os.name == "nt" else "python")
    base_py.parent.mkdir(parents=True, exist_ok=True)
    base_py.write_text("", encoding="utf-8")

    fake_eng = tmp_path / "engine"
    venv_py = fake_eng / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    venv_py.parent.mkdir(parents=True, exist_ok=True)

    symlink_created = False
    try:
        os.symlink(base_py, venv_py)
        symlink_created = True
    except (OSError, NotImplementedError):
        venv_py.write_text("", encoding="utf-8")

    orig_resolve = Path.resolve

    def _guard_resolve(self: Path, strict: bool = False) -> Path:
        if self.name == venv_py.name and ".venv" in self.parts:
            raise AssertionError(f"resolve() must not dereference venv executable symlink: {self}")
        return orig_resolve(self, strict=strict)

    monkeypatch.setattr(Path, "resolve", _guard_resolve)

    resolved_venv = video_pipeline.resolve_video_python(fake_eng)
    assert resolved_venv == os.path.abspath(str(venv_py))
    if symlink_created:
        assert resolved_venv != os.path.abspath(str(base_py))

    # Env override executable also preserves symlink path without .resolve()
    env_link = tmp_path / "env_venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    env_link.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(base_py, env_link)
    except (OSError, NotImplementedError):
        env_link.write_text("", encoding="utf-8")

    monkeypatch.setenv("AI_OFFICE_VIDEO_PYTHON", str(env_link))
    resolved_env = video_pipeline.resolve_video_python(fake_eng)
    assert resolved_env == os.path.abspath(str(env_link))


def test_init_remotion_rejects_regular_file_and_symlinks(tmp_path: Path, monkeypatch) -> None:
    import os

    import pytest

    from ai_office import video_pipeline
    from ai_office.video_pipeline import init_remotion_project

    ws = tmp_path / "ws"
    dest = ws / "campaigns" / "file-target" / "remotion"
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text("not-a-directory", encoding="utf-8")

    # Regular file at dest -> FileExistsError when overwrite=False, ValueError when overwrite=True
    with pytest.raises(FileExistsError):
        init_remotion_project(ws, "file-target", engine_root=REPO_ROOT, overwrite=False)
    with pytest.raises(ValueError, match="not a directory"):
        init_remotion_project(ws, "file-target", engine_root=REPO_ROOT, overwrite=True)
    assert dest.is_file() and dest.read_text(encoding="utf-8") == "not-a-directory"

    # Reject symlink/junction on any of campaigns/, campaigns/<slug>/, campaigns/<slug>/remotion/
    for blocked_name in ("campaigns", "sym-slug", "remotion"):
        monkeypatch.setattr(
            video_pipeline,
            "_is_symlink_or_junction",
            lambda p, target=blocked_name: p.name == target,
        )
        with pytest.raises(ValueError, match="Symlink or junction"):
            init_remotion_project(ws, "sym-slug", engine_root=REPO_ROOT, overwrite=True)
    monkeypatch.undo()

    # Real symlink check when OS permits symlink creation
    real_target = tmp_path / "outside_dir"
    real_target.mkdir()
    sym_dest = ws / "campaigns" / "real-sym" / "remotion"
    sym_dest.parent.mkdir(parents=True, exist_ok=True)
    try:
        os.symlink(real_target, sym_dest, target_is_directory=True)
    except (OSError, NotImplementedError):
        return
    with pytest.raises(ValueError, match="Symlink or junction"):
        init_remotion_project(ws, "real-sym", engine_root=REPO_ROOT, overwrite=True)


def test_mcp_workspace_containment_and_numeric_validation(tmp_path: Path, monkeypatch) -> None:
    import pytest

    from ai_office import video_pipeline
    from ai_office.mcp_server import _resolve_mcp_path, dispatch_tool
    from ai_office.memory_store import OfficeMemoryStore

    ws = tmp_path / "workspace"
    ws.mkdir()
    outside_dir = tmp_path / "outside"
    outside_dir.mkdir()
    outside_prompt = outside_dir / "secret.txt"
    outside_prompt.write_text("secret", encoding="utf-8")
    outside_mp4 = outside_dir / "secret.mp4"
    outside_mp4.write_bytes(b"fake")

    inside_mp4 = ws / "giao" / "ok.mp4"
    inside_mp4.parent.mkdir(parents=True, exist_ok=True)
    inside_mp4.write_bytes(b"fake")

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        with pytest.raises(ValueError, match="escapes active workspace root"):
            _resolve_mcp_path(store, "../../escape.txt")
        with pytest.raises(ValueError, match="escapes active workspace root"):
            _resolve_mcp_path(store, str(outside_prompt))

        for bad_prompt in ("../../escape.txt", str(outside_prompt)):
            res_lint = dispatch_tool(store, "video_lint_prompt", {"prompt_file": bad_prompt})
            assert res_lint["ok"] is False
            assert "escapes active workspace root" in res_lint["error"]

        for bad_mp4 in ("../../escape.mp4", str(outside_mp4)):
            res_qa = dispatch_tool(store, "video_qa_delivery", {"mp4_path": bad_mp4})
            assert res_qa["ok"] is False
            assert "escapes active workspace root" in res_qa["error"]

        # Invalid max_chars & fps rejected cleanly (including bools, <= 0, NaN/Inf)
        inside_prompt = ws / "prompts" / "ok.txt"
        inside_prompt.parent.mkdir(parents=True, exist_ok=True)
        inside_prompt.write_text("9:16 vertical shot", encoding="utf-8")

        for bad_max in (0, -10, True, False):
            with pytest.raises(ValueError):
                video_pipeline.video_lint_prompt(inside_prompt, max_chars=bad_max, engine_root=REPO_ROOT)
            bad_mcp_lint = dispatch_tool(
                store, "video_lint_prompt", {"prompt_file": "prompts/ok.txt", "max_chars": bad_max}
            )
            assert bad_mcp_lint["ok"] is False

        for bad_fps in (0, -24, float("nan"), float("inf"), True, False):
            with pytest.raises(ValueError):
                video_pipeline.video_qa_delivery(inside_mp4, fps=bad_fps, engine_root=REPO_ROOT)
            bad_mcp_qa = dispatch_tool(
                store, "video_qa_delivery", {"mp4_path": "giao/ok.mp4", "fps": bad_fps}
            )
            assert bad_mcp_qa["ok"] is False

        # String float fps like "29.97" works in MCP dispatch_tool
        monkeypatch.setattr(
            video_pipeline,
            "run_autovideo_script",
            lambda *a, **kw: {
                "ok": True,
                "exit_code": 0,
                "script": "kiem_ban_giao.py",
                "python": "python",
                "stdout": "OK",
                "stderr": "",
                "output": "OK",
            },
        )
        ok_fps_qa = dispatch_tool(store, "video_qa_delivery", {"mp4_path": "giao/ok.mp4", "fps": "29.97"})
        assert ok_fps_qa["ok"] is True
        assert ok_fps_qa["fps"] == 29.97
    finally:
        store.close()


def test_run_autovideo_script_timeout_whitespace_and_symlink_guard(tmp_path: Path, monkeypatch) -> None:
    import subprocess

    import pytest

    from ai_office import video_pipeline
    from ai_office.video_pipeline import run_autovideo_script

    def _raise_timeout(*args, **kwargs):
        raise subprocess.TimeoutExpired(
            cmd=["python", "kiem_moi_truong.py"],
            timeout=5,
            output=b"   \n  ",
            stderr=b"stderr trace",
        )

    monkeypatch.setattr(subprocess, "run", _raise_timeout)
    res_to = run_autovideo_script("kiem_moi_truong.py", engine_root=REPO_ROOT, timeout_sec=5)
    assert res_to["ok"] is False
    assert res_to["exit_code"] == 124
    assert "timed out after 5s" in res_to["stderr"]
    assert "stderr trace" in res_to["output"]
    assert "timed out after 5s" in res_to["output"]

    # Whitespace-only stdout with non-zero stderr surfaces stderr; both non-empty combines on failure
    class _FakeProc:
        def __init__(self, rc: int, out: str, err: str):
            self.returncode = rc
            self.stdout = out
            self.stderr = err

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeProc(1, "  \n ", "fatal error"))
    res_ws = run_autovideo_script("kiem_moi_truong.py", engine_root=REPO_ROOT)
    assert res_ws["ok"] is False
    assert res_ws["output"] == "fatal error"

    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: _FakeProc(2, "partial stdout", "fatal stderr"))
    res_both = run_autovideo_script("kiem_moi_truong.py", engine_root=REPO_ROOT)
    assert res_both["ok"] is False
    assert res_both["output"] == "partial stdout\nfatal stderr"

    # Symlink guard in _validate_script_path
    monkeypatch.setattr(video_pipeline, "_is_symlink_or_junction", lambda p: True)
    with pytest.raises(ValueError, match="symlink or junction"):
        run_autovideo_script("kiem_moi_truong.py", engine_root=REPO_ROOT)


def test_video_cli_uses_video_pipeline_resolve_engine_root_and_explicit_cwd(tmp_path: Path, monkeypatch, capsys) -> None:
    import json

    from ai_office import cli, video_pipeline

    ws = tmp_path / "ws"
    ws.mkdir()

    seen_engine_calls: list[Path] = []
    seen_cwds: list[Path | str | None] = []

    def _spy_resolve_engine_root(ws_root=None, explicit_engine_root=None):
        seen_engine_calls.append(ws_root)
        return REPO_ROOT

    def _stub_run(script_name, extra_args=None, *, cwd=None, engine_root=None, timeout_sec=120):
        seen_cwds.append(cwd)
        return {
            "ok": True,
            "exit_code": 0,
            "script": script_name,
            "python": "python",
            "stdout": "OK",
            "stderr": "",
            "output": "OK",
        }

    monkeypatch.setattr(video_pipeline, "resolve_engine_root", _spy_resolve_engine_root)
    monkeypatch.setattr(cli, "run_autovideo_script", _stub_run)

    # Without --workspace: cwd is None
    rc_no_ws = cli.main(["video", "run", "kiem_moi_truong.py"])
    assert rc_no_ws == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    assert seen_cwds[-1] is None
    assert len(seen_engine_calls) == 1

    # With --workspace: cwd is explicit ws Path and resolve_engine_root received ws.resolve()
    rc_with_ws = cli.main(["--workspace", str(ws), "video", "run", "kiem_moi_truong.py"])
    assert rc_with_ws == 0
    assert json.loads(capsys.readouterr().out)["ok"] is True
    assert Path(seen_cwds[-1]).resolve() == ws.resolve()
    assert seen_engine_calls[-1] == ws.resolve()


# ---------------------------------------------------------------------------
# Task 3: Hybrid 24/7 Headless Worker (`headless_runner.py` & CLI)
# ---------------------------------------------------------------------------


def test_headless_runner_strips_anthropic_api_key_and_enforces_lock(tmp_path: Path, monkeypatch) -> None:
    import subprocess

    import pytest

    from ai_office.headless_runner import build_headless_claude_env, run_headless_task
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-should-never-leak-os")
    monkeypatch.setenv("AI_OFFICE_DB", str(tmp_path / "wrong.db"))

    ws = tmp_path / "run-co"
    init_company_workspace(
        slug="run-co",
        display_name="Run Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )

    secrets_dir = home_dir / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    (secrets_dir / "_runtime.env").write_text(
        "\ufeff# Runtime secrets\n"
        "anthropic_api_key=sk-ant-api03-never-from-runtime\n"
        "claude_code_oauth_token=sk-ant-oat01-test-oauth-secret\n"
        "ai_office_db=should_be_removed.db\n",
        encoding="utf-8",
    )
    (secrets_dir / "run-co.env").write_text(
        "ANTHROPIC_API_KEY=sk-ant-api03-never-from-company\n"
        "SEPAY_WEBHOOK_API_KEY=sepay-secret-xyz987\n",
        encoding="utf-8",
    )

    env = build_headless_claude_env("run-co", ws)
    assert all(k.upper() != "ANTHROPIC_API_KEY" for k in env)
    assert all(k.upper() != "AI_OFFICE_DB" for k in env)
    assert env["CLAUDE_CODE_OAUTH_TOKEN"] == "sk-ant-oat01-test-oauth-secret"
    assert env["SEPAY_WEBHOOK_API_KEY"] == "sepay-secret-xyz987"
    assert env["AI_OFFICE_ROOT"] == str(ws.resolve())
    assert env["PYTHONUTF8"] == "1"
    assert env["PYTHONIOENCODING"] == "utf-8"

    # Reject path traversal in company_slug
    for bad_slug in ("../escape", "..\\escape", "a/b", ""):
        with pytest.raises(ValueError):
            build_headless_claude_env(bad_slug, ws)

    # Seed a task in run-co's workspace DB
    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        ops.create_delegated_task(
            task_code="RUN-01",
            title="Quét 3 nỗi đau buổi sáng",
            assignee_slug="nghien-cuu",
            delegated_by="ceo",
            goal_title="Tăng trưởng hữu cơ",
            skill_name="quet-noi-dau",
        )
    finally:
        store.close()

    # Invalid timeout_sec rejected
    for bad_timeout in (0, -10, True, False):
        with pytest.raises(ValueError):
            run_headless_task(ws, "RUN-01", timeout_sec=bad_timeout, dry_run=True)

    # Atomic lock contention: pre-existing worker.lock blocks run and is NOT deleted by contender
    lock_path = ws / ".claude" / "state" / "worker.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text('{"pid": 999999, "task_code": "OTHER"}\n', encoding="utf-8")
    locked_res = run_headless_task(ws, "RUN-01", runner=lambda *a: {"exit_code": 0, "stdout": "nope", "stderr": ""})
    assert locked_res["ok"] is False
    assert locked_res["locked"] is True
    assert lock_path.is_file()
    lock_path.unlink()

    # Exception inside runner still releases worker.lock cleanly in finally:
    def _exploding_runner(cmd, child_env, cwd, timeout_sec):
        assert lock_path.is_file()
        raise RuntimeError("simulated worker crash")

    with pytest.raises(RuntimeError, match="simulated worker crash"):
        run_headless_task(ws, "RUN-01", runner=_exploding_runner)
    assert not lock_path.exists()

    # Timeout inside runner returns exit_code=124 cleanly and releases lockfile
    def _timeout_runner(cmd, child_env, cwd, timeout_sec):
        raise subprocess.TimeoutExpired(cmd=cmd, timeout=timeout_sec, output="partial", stderr="hung")

    to_res = run_headless_task(ws, "RUN-01", timeout_sec=15, runner=_timeout_runner)
    assert to_res["ok"] is False
    assert to_res["exit_code"] == 124
    assert not lock_path.exists()
    assert Path(to_res["log_path"]).is_file()

    # Missing claude binary on host (FileNotFoundError from subprocess.run) handled cleanly
    monkeypatch.setattr(subprocess, "run", lambda *a, **kw: (_ for _ in ()).throw(FileNotFoundError("claude")))
    missing_bin = run_headless_task(ws, "RUN-01")
    assert missing_bin["ok"] is False
    assert missing_bin["exit_code"] == 127
    assert not lock_path.exists()
    monkeypatch.undo()

    # Re-apply AI_OFFICE_HOME after monkeypatch.undo() and test missing OAuth token
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    monkeypatch.delenv("CLAUDE_CODE_OAUTH_TOKEN", raising=False)
    (secrets_dir / "_runtime.env").write_text("# empty runtime\n", encoding="utf-8")
    no_tok = run_headless_task(ws, "RUN-01", runner=lambda *a: {"exit_code": 0, "stdout": "ok", "stderr": ""})
    assert no_tok["ok"] is False
    assert "CLAUDE_CODE_OAUTH_TOKEN" in no_tok["error"]
    assert not lock_path.exists()


def test_scheduled_runner_skips_paused_company(tmp_path: Path, monkeypatch) -> None:
    from ai_office.headless_runner import run_headless_task, run_scheduled_agent
    from ai_office.workspace_manager import (
        init_company_workspace,
        pause_active_company,
        switch_active_company,
    )

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    init_company_workspace(
        slug="co-a",
        display_name="Co A",
        workspace_path=tmp_path / "co-a",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    init_company_workspace(
        slug="co-b",
        display_name="Co B",
        workspace_path=tmp_path / "co-b",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    switch_active_company("co-b")

    called: list[bool] = []

    def _never_called(*args):
        called.append(True)
        return {"exit_code": 0, "stdout": "should not run", "stderr": ""}

    res = run_scheduled_agent("co-a", "quet-noi-dau-08h", runner=_never_called)
    assert res["ok"] is True
    assert res["skipped"] is True
    assert "paused" in res["reason"]
    assert called == []
    assert not (tmp_path / "co-a" / ".claude" / "state" / "worker.lock").exists()

    # Direct run_headless_task on paused company also skips cleanly
    res_task = run_headless_task(tmp_path / "co-a", "ANY-01", runner=_never_called)
    assert res_task["ok"] is True
    assert res_task["skipped"] is True
    assert "paused" in res_task["reason"]
    assert called == []

    # Pausing co-b causes co-b scheduled run to skip cleanly as well
    pause_active_company()
    res_b = run_scheduled_agent("co-b", "quet-noi-dau-08h", runner=_never_called)
    assert res_b["ok"] is True
    assert res_b["skipped"] is True
    assert "paused" in res_b["reason"]
    assert called == []


def test_scheduled_runner_blocks_below_lv5_and_executes_at_lv5(tmp_path: Path, monkeypatch) -> None:
    from ai_office.headless_runner import run_scheduled_agent
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-api03-host-leaked-key-999")

    ws = tmp_path / "lv5-co"
    init_company_workspace(
        slug="lv5-co",
        display_name="Lv5 Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    oauth_secret = "sk-ant-oat01-super-secret-token-42"
    sepay_secret = "sepay-live-secret-999888"
    secrets_dir = home_dir / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    (secrets_dir / "_runtime.env").write_text(f"CLAUDE_CODE_OAUTH_TOKEN={oauth_secret}\n", encoding="utf-8")
    (secrets_dir / "lv5-co.env").write_text(f"SEPAY_WEBHOOK_API_KEY={sepay_secret}\n", encoding="utf-8")

    invocations: list[dict[str, object]] = []

    def _mock_runner(cmd, child_env, cwd, timeout_sec):
        invocations.append({"cmd": list(cmd), "env": dict(child_env), "cwd": cwd, "timeout_sec": timeout_sec})
        return {
            "exit_code": 0,
            "stdout": (
                f"Đã quét 3 nỗi đau thật. debug_oauth={oauth_secret} "
                f"debug_sepay={sepay_secret} leaked=sk-ant-api03-echoedsecret12345"
            ),
            "stderr": "",
        }

    # 1. Default Lv.1 -> blocked cleanly without calling runner
    blocked = run_scheduled_agent("lv5-co", "quet-noi-dau-08h", runner=_mock_runner)
    assert blocked["ok"] is False
    assert blocked["skipped"] is False
    assert blocked["blocked"] is True
    assert blocked["reason"] == "trust_level_below_lv5"
    assert blocked["current_level"] == 1
    assert blocked["required_level"] == 5
    assert invocations == []

    # 2. Promoting a sibling skill to Lv.5 must NOT unlock quet-noi-dau
    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        ops.promote_trust_level("nghien-cuu", target_level=5, ceo_override=True, skill_name="ho-so-doi-thu")
    finally:
        store.close()

    still_blocked = run_scheduled_agent("lv5-co", "quet-noi-dau-08h", runner=_mock_runner)
    assert still_blocked["ok"] is False
    assert still_blocked["blocked"] is True
    assert still_blocked["reason"] == "trust_level_below_lv5"
    assert invocations == []

    # 3. Promote exact skill (nghien-cuu, quet-noi-dau) to Lv.5 -> executes cleanly
    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        ops.promote_trust_level("nghien-cuu", target_level=5, ceo_override=True, skill_name="quet-noi-dau")
        ops.promote_trust_level("ceo", target_level=5, ceo_override=True, skill_name="bao-cao-dieu-hanh")
    finally:
        store.close()

    ok_res = run_scheduled_agent("lv5-co", "quet-noi-dau-08h", runner=_mock_runner)
    assert ok_res["ok"] is True
    assert ok_res["skipped"] is False
    assert ok_res["exit_code"] == 0
    assert ok_res["agent"] == "nghien-cuu"
    assert len(invocations) == 1
    assert invocations[0]["cmd"][0:2] == ["claude", "-p"]
    assert invocations[0]["cmd"][-2:] == ["--agent", "nghien-cuu"]
    assert all(k.upper() != "ANTHROPIC_API_KEY" for k in invocations[0]["env"])
    assert invocations[0]["env"]["CLAUDE_CODE_OAUTH_TOKEN"] == oauth_secret

    # Verify log written under nhat-ky/worker/ and ALL secrets redacted from log AND stdout_tail
    log_path = Path(ok_res["log_path"])
    assert log_path.is_file()
    assert log_path.parent.resolve() == (ws / "nhat-ky" / "worker").resolve()
    log_text = log_path.read_text(encoding="utf-8")
    for secret_str in (oauth_secret, sepay_secret, "sk-ant-api03-echoedsecret12345"):
        assert secret_str not in log_text
        assert secret_str not in ok_res["stdout_tail"]
    assert "[REDACTED]" in log_text
    assert "[REDACTED]" in ok_res["stdout_tail"]
    assert not (ws / ".claude" / "state" / "worker.lock").exists()

    # 4. CEO self-scheduled summary (tong-ket-21h) works without delegation-loop errors
    ceo_res = run_scheduled_agent("lv5-co", "tong-ket-21h", runner=_mock_runner)
    assert ceo_res["ok"] is True
    assert ceo_res["agent"] == "ceo"

    # 5. Disabled module role (tech) is blocked cleanly; explicit role:skill and bad schedule validated
    import pytest

    disabled_res = run_scheduled_agent("lv5-co", "kham-thanh-toan-07h30", allow_below_lv5=True, runner=_mock_runner)
    assert disabled_res["ok"] is False
    assert disabled_res["blocked"] is True
    assert disabled_res["reason"] == "role_not_active"

    role_skill_res = run_scheduled_agent(
        "lv5-co",
        "content:bai-dang-mang-xa-hoi",
        allow_below_lv5=True,
        runner=_mock_runner,
    )
    assert role_skill_res["ok"] is True
    assert role_skill_res["agent"] == "content"
    assert role_skill_res["skill_name"] == "bai-dang-mang-xa-hoi"

    for bad_sched in ("../evil", "a/b", "", "bad schedule"):
        with pytest.raises(ValueError):
            run_scheduled_agent("lv5-co", bad_sched, runner=_mock_runner)


def test_cli_run_task_and_run_scheduled_agent(tmp_path: Path, monkeypatch, capsys) -> None:
    import json

    from ai_office import cli
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace, pause_active_company

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.delenv("AI_OFFICE_ROOT", raising=False)

    ws_a = tmp_path / "cli-a"
    ws_b = tmp_path / "cli-b"
    init_company_workspace(
        slug="cli-a",
        display_name="CLI A",
        workspace_path=ws_a,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    init_company_workspace(
        slug="cli-b",
        display_name="CLI B",
        workspace_path=ws_b,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )

    store = OfficeMemoryStore(
        db_path=ws_a / ".memory" / "office_brain.db",
        office_root=ws_a,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        ops.create_delegated_task(
            task_code="CLI-01",
            title="Kiểm tra nội dung sáng",
            assignee_slug="nghien-cuu",
            delegated_by="ceo",
            goal_title="Vận hành 24/7",
            skill_name="quet-noi-dau",
        )
    finally:
        store.close()

    # 1. ai-office run-task with explicit --workspace & --dry-run
    rc_task = cli.main(["--workspace", str(ws_a), "run-task", "CLI-01", "--dry-run"])
    assert rc_task == 0
    out_task = json.loads(capsys.readouterr().out)
    assert out_task["ok"] is True
    assert out_task["dry_run"] is True
    assert out_task["agent"] == "nghien-cuu"
    assert Path(out_task["log_path"]).is_file()

    # 2. ai-office run-task resolving active_company workspace automatically
    rc_auto = cli.main(["run-task", "CLI-01", "--dry-run"])
    assert rc_auto == 0
    out_auto = json.loads(capsys.readouterr().out)
    assert out_auto["ok"] is True
    assert out_auto["company_slug"] == "cli-a"

    # 3. Invalid --timeout rejected cleanly
    rc_bad_to = cli.main(["--workspace", str(ws_a), "run-task", "CLI-01", "--timeout", "0", "--dry-run"])
    assert rc_bad_to == 1
    out_bad_to = json.loads(capsys.readouterr().out)
    assert out_bad_to["ok"] is False

    # 4. ai-office run-scheduled-agent blocks below Lv.5 by default
    rc_blk = cli.main(["run-scheduled-agent", "--schedule", "quet-noi-dau-08h", "--dry-run"])
    assert rc_blk == 1
    out_blk = json.loads(capsys.readouterr().out)
    assert out_blk["ok"] is False
    assert out_blk["blocked"] is True
    assert out_blk["reason"] == "trust_level_below_lv5"

    # 5. --allow-below-lv5 + --dry-run succeeds
    rc_allow = cli.main(["run-scheduled-agent", "--schedule", "quet-noi-dau-08h", "--allow-below-lv5", "--dry-run"])
    assert rc_allow == 0
    out_allow = json.loads(capsys.readouterr().out)
    assert out_allow["ok"] is True
    assert out_allow["dry_run"] is True

    # 6. Paused company cli-b skips cleanly with exit 0
    rc_paused = cli.main(["run-scheduled-agent", "--schedule", "quet-noi-dau-08h", "--company", "cli-b", "--dry-run"])
    assert rc_paused == 0
    out_paused = json.loads(capsys.readouterr().out)
    assert out_paused["ok"] is True
    assert out_paused["skipped"] is True
    assert "paused" in out_paused["reason"]

    # 7. When active_company is None and --company omitted -> skip with exit 0
    pause_active_company()
    rc_none = cli.main(["run-scheduled-agent", "--schedule", "quet-noi-dau-08h"])
    assert rc_none == 0
    out_none = json.loads(capsys.readouterr().out)
    assert out_none["ok"] is True
    assert out_none["skipped"] is True
    assert out_none["reason"] == "skipped: no active company"


def test_headless_runner_workspace_mismatch_and_missing_workspace_path_fail_closed(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    import json

    from ai_office import cli
    from ai_office.headless_runner import run_headless_task, run_scheduled_agent
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    monkeypatch.delenv("AI_OFFICE_ROOT", raising=False)

    real_ws = tmp_path / "real-ws"
    spoof_ws = tmp_path / "spoof-ws"
    init_company_workspace(
        slug="sec-co",
        display_name="Sec Co",
        workspace_path=real_ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    # Create a spoofed workspace claiming the same slug in company.json without registering it
    spoof_ws.mkdir(parents=True)
    (spoof_ws / "company.json").write_text(
        json.dumps({"slug": "sec-co", "display_name": "Spoof Co"}),
        encoding="utf-8",
    )

    # 1. Spoofed / mismatched workspace_path -> hard error (ok=False, skipped=False) and CLI exit 1
    mismatch_res = run_headless_task(spoof_ws, "ANY-01", dry_run=True)
    assert mismatch_res["ok"] is False
    assert mismatch_res["skipped"] is False
    assert "mismatch" in mismatch_res["error"]

    rc_mismatch = cli.main(["--workspace", str(spoof_ws), "run-task", "ANY-01", "--dry-run"])
    assert rc_mismatch == 1
    out_mismatch = json.loads(capsys.readouterr().out)
    assert out_mismatch["ok"] is False
    assert out_mismatch["skipped"] is False

    # 2. Registered active company missing workspace_path -> fails closed (ok=False)
    reg_path = home_dir / "workspaces.json"
    reg = json.loads(reg_path.read_text(encoding="utf-8"))
    reg["companies"]["sec-co"].pop("workspace_path", None)
    reg_path.write_text(json.dumps(reg), encoding="utf-8")

    missing_ws_task = run_headless_task(real_ws, "ANY-01", dry_run=True)
    assert missing_ws_task["ok"] is False
    assert missing_ws_task["skipped"] is False
    assert "workspace_path" in missing_ws_task["error"]

    missing_ws_sched = run_scheduled_agent("sec-co", "quet-noi-dau-08h", dry_run=True)
    assert missing_ws_sched["ok"] is False
    assert missing_ws_sched["skipped"] is False
    assert "workspace_path" in missing_ws_sched["error"]

    rc_missing_cli = cli.main(["run-task", "ANY-01", "--dry-run"])
    assert rc_missing_cli == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_run_headless_task_blocks_disabled_role_before_lock_and_claude(tmp_path: Path, monkeypatch) -> None:
    from ai_office.headless_runner import run_headless_task
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    ws = tmp_path / "role-co"
    init_company_workspace(
        slug="role-co",
        display_name="Role Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        # Seed ticket directly assigned to disabled module role 'tech'
        store.conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                deadline_str, budget_vnd, constraints_text, done_criteria,
                ticket_type, parent_task_code, skill_name, requires_ops_handoff,
                handoff_note, campaign_shared_brief_path, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, NULL, 'in_progress', 0, 'standard_work',
                      'today', 0, '', 'Done', 'le', NULL, NULL, 0, '', NULL, ?, ?)
            """,
            (
                "DIS-01",
                "Disabled role check",
                "Check tech disabled",
                "tech",
                "ceo",
                "ceo",
                1,
                "2026-01-01T00:00:00Z",
                "2026-01-01T00:00:00Z",
            ),
        )
        store.conn.commit()
    finally:
        store.close()

    called: list[bool] = []
    res = run_headless_task(
        ws,
        "DIS-01",
        runner=lambda *a: (called.append(True), {"exit_code": 0, "stdout": "nope", "stderr": ""})[1],
    )
    assert res["ok"] is False
    assert res["skipped"] is False
    assert res["blocked"] is True
    assert res["reason"] == "role_not_active"
    assert res["agent"] == "tech"
    assert called == []
    assert not (ws / ".claude" / "state" / "worker.lock").exists()


def test_legacy_9_elite_per_skill_lv5_isolation(tmp_path: Path, monkeypatch) -> None:
    from ai_office.headless_runner import run_scheduled_agent
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    ws = tmp_path / "legacy-co"
    init_company_workspace(
        slug="legacy-co",
        display_name="Legacy Co",
        workspace_path=ws,
        industry_template="an-uong",
        roster_preset="legacy_9_elite",
        engine_root=REPO_ROOT,
    )

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        assert ops.roster_preset == "legacy_9_elite"
        # Promote sibling skill to Lv.5 (which also updates trust_ladder summary to 5)
        ops.promote_trust_level("nghien-cuu", target_level=5, ceo_override=True, skill_name="ho-so-doi-thu")
    finally:
        store.close()

    # Different unpromoted skill for the same role MUST remain blocked at Lv.1
    blocked = run_scheduled_agent("legacy-co", "quet-noi-dau-08h", dry_run=True)
    assert blocked["ok"] is False
    assert blocked["blocked"] is True
    assert blocked["reason"] == "trust_level_below_lv5"
    assert blocked["current_level"] == 1


def test_run_headless_task_resolves_claude_cmd_via_shutil_which_and_minor_hardening(
    tmp_path: Path, monkeypatch, capsys
) -> None:
    import json
    import shutil
    import subprocess

    from ai_office import cli
    from ai_office.headless_runner import _ensure_scheduled_task, run_headless_task
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))

    ws = tmp_path / "win-co"
    init_company_workspace(
        slug="win-co",
        display_name="Win Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )

    # NFD non-ASCII secret value should still be redacted from NFC stdout/logs
    nfd_secret = unicodedata.normalize("NFD", "bí-mật-tiếng-việt-999")
    secrets_dir = home_dir / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    (secrets_dir / "_runtime.env").write_text(
        f"CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-win-test\n"
        f"VN_SECRET={nfd_secret}\n",
        encoding="utf-8",
    )

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        ops.create_delegated_task(
            task_code="WIN-01",
            title="Test Windows claude.cmd",
            assignee_slug="nghien-cuu",
            delegated_by="ceo",
            goal_title="Windows VPS",
        )
        # Exact schedule matching does not collide on '_' wildcard
        t1 = _ensure_scheduled_task(
            ops,
            schedule_name="nghien-cuu:a_b",
            resolved_role="nghien-cuu",
            skill_name="a_b",
            task_title="Skill A_B",
        )
        t2 = _ensure_scheduled_task(
            ops,
            schedule_name="nghien-cuu:axb",
            resolved_role="nghien-cuu",
            skill_name="axb",
            task_title="Skill AXB",
        )
        assert t1 != t2
    finally:
        store.close()

    mock_claude_cmd = r"C:\Users\Administrator\AppData\Roaming\npm\claude.cmd"
    which_calls: list[tuple[str, str | None]] = []
    subproc_cmds: list[list[str]] = []

    def _fake_which(name: str, mode: int = 0, path: str | None = None) -> str | None:
        which_calls.append((name, path))
        return mock_claude_cmd

    class _FakeProc:
        returncode = 0
        stdout = "Done " + unicodedata.normalize("NFC", "bí-mật-tiếng-việt-999")
        stderr = ""

    def _fake_subproc_run(cmd, **kwargs):
        subproc_cmds.append(list(cmd))
        return _FakeProc()

    monkeypatch.setattr(shutil, "which", _fake_which)
    monkeypatch.setattr(subprocess, "run", _fake_subproc_run)

    res = run_headless_task(ws, "WIN-01")
    assert res["ok"] is True
    assert res["exit_code"] == 0
    assert len(which_calls) == 1
    assert which_calls[0][0] == "claude"
    assert len(subproc_cmds) == 1
    assert subproc_cmds[0][0] == mock_claude_cmd
    assert "[REDACTED]" in res["stdout_tail"]
    assert unicodedata.normalize("NFC", "bí-mật-tiếng-việt-999") not in res["stdout_tail"]

    # CLI: explicit empty --company "" returns exit 1; corrupted workspaces.json emits JSON + exit 1
    rc_empty_co = cli.main(["run-scheduled-agent", "--schedule", "quet-noi-dau-08h", "--company", ""])
    assert rc_empty_co == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False

    (home_dir / "workspaces.json").write_text("{corrupt json", encoding="utf-8")
    rc_corrupt_task = cli.main(["run-task", "WIN-01"])
    assert rc_corrupt_task == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False

    rc_corrupt_sched = cli.main(["run-scheduled-agent", "--schedule", "quet-noi-dau-08h"])
    assert rc_corrupt_sched == 1
    assert json.loads(capsys.readouterr().out)["ok"] is False


def test_run_headless_task_passes_mixed_case_windows_path_to_shutil_which(
    tmp_path: Path, monkeypatch
) -> None:
    import shutil
    import subprocess

    from ai_office.headless_runner import run_headless_task
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    monkeypatch.setenv("PATH", r"C:\system-default-bin")

    ws = tmp_path / "win-path-co"
    init_company_workspace(
        slug="win-path-co",
        display_name="Win Path Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )

    secrets_dir = home_dir / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    (secrets_dir / "_runtime.env").write_text(
        "CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-win-path-test\n"
        "Path=C:\\custom-claude-bin\n",
        encoding="utf-8",
    )

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        ops.create_delegated_task(
            task_code="WIN-PATH-01",
            title="Test Windows Path casing",
            assignee_slug="nghien-cuu",
            delegated_by="ceo",
            goal_title="Windows VPS",
        )
    finally:
        store.close()

    mock_claude_cmd = r"C:\custom-claude-bin\claude.cmd"
    which_calls: list[tuple[str, str | None]] = []

    def _fake_which(name: str, mode: int = 0, path: str | None = None) -> str | None:
        which_calls.append((name, path))
        return mock_claude_cmd

    class _FakeProc:
        returncode = 0
        stdout = "ok"
        stderr = ""

    monkeypatch.setattr(shutil, "which", _fake_which)
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: _FakeProc())

    res = run_headless_task(ws, "WIN-PATH-01")
    assert res["ok"] is True
    assert which_calls == [("claude", r"C:\custom-claude-bin")]


# ---------------------------------------------------------------------------
# Task 4: Windows VPS 24/7 Deployment Kit (`deploy/windows-vps/`)
# ---------------------------------------------------------------------------


def _run_ps1(script: Path, args: list[str], *, cwd: Path | None = None, env: dict[str, str] | None = None):
    import os
    import subprocess

    child_env = dict(os.environ)
    if env:
        child_env.update(env)
    cmd = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-File",
        str(script),
        *args,
    ]
    return subprocess.run(
        cmd,
        cwd=str(cwd) if cwd is not None else None,
        env=child_env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=60,
        check=False,
    )


def test_windows_vps_powershell_scripts_parse_cleanly() -> None:
    import subprocess

    vps_dir = REPO_ROOT / "deploy" / "windows-vps"
    assert vps_dir.is_dir(), "deploy/windows-vps/ directory must exist"

    scripts = sorted(vps_dir.glob("*.ps1"))
    assert len(scripts) >= 7, f"Expected >= 7 .ps1 scripts in deploy/windows-vps/, found {len(scripts)}"

    expected_names = {
        "cai-dat.ps1",
        "start-office.ps1",
        "stop-office.ps1",
        "switch-company.ps1",
        "run-scheduled-ops.ps1",
        "register-tasks.ps1",
    }
    actual_names = {p.name for p in scripts}
    missing = expected_names - actual_names
    assert not missing, f"Missing expected .ps1 scripts: {sorted(missing)}"

    # Every .ps1 must be UTF-8 (with BOM for Windows PowerShell 5.1 Vietnamese safety), NFC, and 0 AST errors
    for script in scripts:
        raw = script.read_bytes()
        assert raw.startswith(b"\xef\xbb\xbf"), f"{script.name} must have UTF-8 BOM for PowerShell 5.1 compatibility"
        text = raw.decode("utf-8-sig")
        assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {script.name}"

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
        assert proc.returncode == 0, f"PowerShell AST parse error in {script.name}: {proc.stdout}\n{proc.stderr}"

    # POSIX mirror cai-dat.sh and README.md must exist, be UTF-8 without BOM, LF, and NFC
    for posix_doc in (vps_dir / "cai-dat.sh", vps_dir / "README.md"):
        assert posix_doc.is_file(), f"Missing required file: {posix_doc}"
        raw = posix_doc.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"{posix_doc.name} must not have UTF-8 BOM"
        text = raw.decode("utf-8")
        assert "\r" not in text, f"CRLF found in {posix_doc.name}"
        assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {posix_doc.name}"


def test_cai_dat_ps1_kiem_mode_is_read_only_and_exits_zero(tmp_path: Path) -> None:
    script = REPO_ROOT / "deploy" / "windows-vps" / "cai-dat.ps1"
    assert script.is_file(), f"Missing installer script: {script}"

    clean_cwd = tmp_path / "clean_cwd"
    clean_cwd.mkdir()
    ro_home = tmp_path / "ai_office_ro_home"

    proc = _run_ps1(
        script,
        ["-Muc", "kiem"],
        cwd=clean_cwd,
        env={"AI_OFFICE_HOME": str(ro_home)},
    )
    assert proc.returncode == 0, f"cai-dat.ps1 -Muc kiem failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert list(clean_cwd.iterdir()) == [], f"Read-only -Muc kiem modified cwd: {list(clean_cwd.iterdir())}"
    assert not ro_home.exists(), f"Read-only -Muc kiem must not create AI_OFFICE_HOME dir: {ro_home}"
    assert "Node.js" in proc.stdout
    assert "FFmpeg" in proc.stdout
    assert "Máy:" in proc.stdout, f"Expected clean UTF-8 Vietnamese output, got:\n{proc.stdout}"


def test_run_scheduled_ops_ps1_exits_zero_when_company_paused(tmp_path: Path) -> None:
    import json

    script = REPO_ROOT / "deploy" / "windows-vps" / "run-scheduled-ops.ps1"
    assert script.is_file(), f"Missing scheduler script: {script}"

    home_dir = tmp_path / "paused_home"
    home_dir.mkdir()
    (home_dir / "workspaces.json").write_text(
        json.dumps(
            {
                "engine_root": str(REPO_ROOT),
                "active_company": None,
                "companies": {
                    "cong-ty-a": {
                        "slug": "cong-ty-a",
                        "display_name": "Công Ty A",
                        "workspace_path": str(tmp_path / "cong-ty-a"),
                        "status": "paused",
                    }
                },
            },
            ensure_ascii=False,
            indent=2,
        ),
        encoding="utf-8",
    )

    proc = _run_ps1(
        script,
        ["-Job", "3h"],
        env={
            "AI_OFFICE_HOME": str(home_dir),
            "ANTHROPIC_API_KEY": "sk-ant-api03-must-be-ignored",
        },
    )
    assert proc.returncode == 0, f"run-scheduled-ops.ps1 failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    combined = (proc.stdout + "\n" + proc.stderr).lower()
    assert "skipped" in combined and "paused" in combined, f"Expected 'skipped' + 'paused' in output, got:\n{combined}"


def test_register_tasks_ps1_dry_run_exits_zero() -> None:
    script = REPO_ROOT / "deploy" / "windows-vps" / "register-tasks.ps1"
    assert script.is_file(), f"Missing task registration script: {script}"

    proc = _run_ps1(script, ["-DryRun"])
    assert proc.returncode == 0, f"register-tasks.ps1 -DryRun failed ({proc.returncode}):\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"

    for expected_task in (
        "AI-Office-Startup",
        "AI-Office-Ops-3h",
        "AI-Office-Daily-07h",
        "AI-Office-Daily-08h",
        "AI-Office-Daily-21h",
        "AI-Office-Daily-22h",
        "AI-Office-Backup-03h",
        "AI-Office-Ads",
    ):
        assert expected_task in proc.stdout, f"Missing scheduled task {expected_task!r} in -DryRun output:\n{proc.stdout}"

    proc_unreg = _run_ps1(script, ["-Unregister", "-DryRun"])
    assert proc_unreg.returncode == 0, f"register-tasks.ps1 -Unregister -DryRun failed:\n{proc_unreg.stdout}\n{proc_unreg.stderr}"


def test_windows_vps_secret_key_validation_and_ops_error_propagation(tmp_path: Path, monkeypatch) -> None:
    import json
    import subprocess
    from datetime import date

    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    secrets_dir = home_dir / "secrets"
    secrets_dir.mkdir(parents=True, exist_ok=True)
    (secrets_dir / "key-co.env").write_text(
        "VALID_KEY_1=ok_val\n"
        "BAD-KEY=nope\n"
        "1BAD=nope\n"
        "A B=nope\n"
        "ANTHROPIC_API_KEY=sk-ant-forbidden\n"
        "AI_OFFICE_DB=forbidden.db\n",
        encoding="utf-8",
    )

    common_ps1 = REPO_ROOT / "deploy" / "windows-vps" / "_common.ps1"
    ps_check = (
        f". '{str(common_ps1)}'; "
        f"$m = Import-AiOfficeSecretEnv -CompanySlug 'key-co' -AiOfficeHome '{str(home_dir)}'; "
        "$m.Keys | Sort-Object | ConvertTo-Json -Compress"
    )
    proc_keys = subprocess.run(
        ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", ps_check],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    assert proc_keys.returncode == 0, f"Import-AiOfficeSecretEnv failed: {proc_keys.stderr}"
    assert json.loads(proc_keys.stdout.strip()) == "VALID_KEY_1"

    ws = tmp_path / "ws-leak"
    init_company_workspace(
        slug="leak-co",
        display_name="Leak Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    raw_secret = "super-secret-value-998877"
    (ws / ".env").write_text(f"LEAKED_TOKEN={raw_secret}\n", encoding="utf-8")

    ops_ps1 = REPO_ROOT / "deploy" / "windows-vps" / "run-scheduled-ops.ps1"
    proc_ops = _run_ps1(
        ops_ps1,
        ["-Job", "07h", "-DryRun"],
        env={"AI_OFFICE_HOME": str(home_dir)},
    )
    assert proc_ops.returncode == 1, (
        f"Expected run-scheduled-ops.ps1 -Job 07h to fail on audit-safety violation, got {proc_ops.returncode}:\n"
        f"STDOUT:\n{proc_ops.stdout}\nSTDERR:\n{proc_ops.stderr}"
    )

    today_str = date.today().isoformat()
    alert_file = ws / "ops" / "reports" / f"alerts-{today_str}.log"
    assert alert_file.is_file(), f"Expected alerts file on doctor --audit-safety failure: {alert_file}"
    alert_text = alert_file.read_text(encoding="utf-8")
    assert "doctor --audit-safety" in alert_text
    assert raw_secret not in alert_text
    assert raw_secret not in proc_ops.stdout
    assert raw_secret not in proc_ops.stderr


def test_i4_bin_launcher_run_task_discovers_active_company_without_ai_office_root(
    tmp_path: Path,
) -> None:
    import json
    import os
    import subprocess

    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    ws = tmp_path / "launcher-co"
    prev_home = os.environ.get("AI_OFFICE_HOME")
    os.environ["AI_OFFICE_HOME"] = str(home_dir)
    try:
        init_company_workspace(
            slug="launcher-co",
            display_name="Launcher Co",
            workspace_path=ws,
            industry_template="an-uong",
            engine_root=REPO_ROOT,
        )
        store = OfficeMemoryStore(
            db_path=ws / ".memory" / "office_brain.db",
            office_root=ws,
            enable_neural=False,
        )
        try:
            ops = OfficeOperationsEngine(store)
            created = ops.create_delegated_task(
                task_code="LNCH-001",
                goal_title="Kiểm thử tự nhận công ty từ launcher",
                title="Quét nỗi đau khách hàng",
                assignee_slug="nghien-cuu",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="quet-noi-dau",
            )
            assert created["task_code"] == "LNCH-001"
        finally:
            store.close()
    finally:
        if prev_home is None:
            os.environ.pop("AI_OFFICE_HOME", None)
        else:
            os.environ["AI_OFFICE_HOME"] = prev_home

    cli_bin = REPO_ROOT / "bin" / ("ai-office.cmd" if os.name == "nt" else "ai-office")
    env = os.environ.copy()
    env["AI_OFFICE_HOME"] = str(home_dir)
    env.pop("AI_OFFICE_ROOT", None)
    env.pop("AI_OFFICE_ENGINE_ROOT", None)

    proc = subprocess.run(
        [str(cli_bin), "run-task", "LNCH-001", "--dry-run"],
        cwd=str(REPO_ROOT),
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=30,
        check=False,
    )
    assert proc.returncode == 0, f"Launcher run-task failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    payload = json.loads(proc.stdout)
    assert payload["ok"] is True
    assert payload["dry_run"] is True
    assert payload["company_slug"] == "launcher-co"
    assert payload["task_code"] == "LNCH-001"
    assert payload["agent"] == "nghien-cuu"


def test_i6_stop_office_waits_for_worker_lock_and_checkpoints_wal(tmp_path: Path) -> None:
    import os
    import sqlite3
    import unicodedata

    import pytest

    from ai_office.workspace_manager import init_company_workspace

    stop_ps1 = REPO_ROOT / "deploy" / "windows-vps" / "stop-office.ps1"
    raw = stop_ps1.read_bytes()
    assert raw.startswith(b"\xef\xbb\xbf"), "stop-office.ps1 must keep UTF-8 BOM"
    assert b"\r" not in raw, "stop-office.ps1 must keep LF line endings"
    text = raw[3:].decode("utf-8")
    assert unicodedata.is_normalized("NFC", text), "stop-office.ps1 must be Unicode NFC"
    assert "$LockWaitSec = 15" in text
    assert "worker.lock" in text
    assert "PRAGMA wal_checkpoint(TRUNCATE);" in text

    if os.name != "nt":
        pytest.skip("PowerShell execution test runs on Windows")

    home_dir = tmp_path / "home"
    ws = tmp_path / "stop-co"
    prev_home = os.environ.get("AI_OFFICE_HOME")
    os.environ["AI_OFFICE_HOME"] = str(home_dir)
    try:
        init_company_workspace(
            slug="stop-co",
            display_name="Stop Co",
            workspace_path=ws,
            industry_template="an-uong",
            engine_root=REPO_ROOT,
        )
    finally:
        if prev_home is None:
            os.environ.pop("AI_OFFICE_HOME", None)
        else:
            os.environ["AI_OFFICE_HOME"] = prev_home

    # Create WAL-mode SQLite DB with active WAL data and a worker.lock that clears/times out cleanly
    db_path = ws / ".memory" / "office_brain.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    try:
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("CREATE TABLE IF NOT EXISTS probe (id INTEGER PRIMARY KEY, val TEXT);")
        conn.execute("INSERT INTO probe (val) VALUES ('wal-checkpoint-test');")
        conn.commit()
    finally:
        conn.close()

    lock_path = ws / ".claude" / "state" / "worker.lock"
    lock_path.parent.mkdir(parents=True, exist_ok=True)
    lock_path.write_text('{"pid": 1}\n', encoding="utf-8")

    # docs/22: stop-office.ps1 sweeps processes by port as a fallback. Use ports nothing real listens
    # on, so running the suite on a machine with a live office never stops its :8080/:3100.
    proc = _run_ps1(
        stop_ps1,
        ["-LockWaitSec", "1", "-CorePort", "18979", "-PixelPort", "13979"],
        env={"AI_OFFICE_HOME": str(home_dir)},
    )
    assert proc.returncode == 0, f"stop-office.ps1 failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"
    assert "worker.lock" in proc.stdout
    assert "PRAGMA" in text and "checkpoint SQLite WAL (TRUNCATE)" in proc.stdout

    # Verify WAL file is truncated (0 bytes or removed)
    wal_file = db_path.with_name("office_brain.db-wal")
    assert (not wal_file.exists()) or wal_file.stat().st_size == 0


def test_m13_mcp_video_lint_prompt_guards_non_finite_max_chars(tmp_path: Path) -> None:
    from ai_office.mcp_server import dispatch_tool
    from ai_office.memory_store import OfficeMemoryStore

    prompt_file = tmp_path / "prompt.txt"
    prompt_file.write_text("Cảnh 1: Chủ tiệm cà phê đang pha máy sáng sớm.\n", encoding="utf-8")
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        for bad_max in (float("inf"), float("-inf"), float("nan"), -10, 0, 12.5, True):
            res = dispatch_tool(
                store,
                "video_lint_prompt",
                {"prompt_file": "prompt.txt", "max_chars": bad_max},
            )
            assert res["ok"] is False
            assert "max_chars" in res["error"]
    finally:
        store.close()


def test_khoi_dong_nhanh_ps1_provisions_first_company_without_cli_copy_paste(tmp_path: Path) -> None:
    import json
    import os

    if os.name != "nt":
        pytest.skip("Windows PowerShell launcher test")

    launcher_cmd = REPO_ROOT / "KHOI-DONG-VAN-PHONG.cmd"
    wizard_ps1 = REPO_ROOT / "deploy" / "windows-vps" / "khoi-dong-nhanh.ps1"
    assert launcher_cmd.is_file(), f"Missing 1-click launcher: {launcher_cmd}"
    assert wizard_ps1.is_file(), f"Missing quick-start wizard script: {wizard_ps1}"

    home_dir = tmp_path / "ai-home"
    companies_root = tmp_path / "CongTyAI"
    proc = _run_ps1(
        wizard_ps1,
        [
            "-TenThuongHieu",
            "Đông Y Đắk Lắk",
            "-Nganh",
            "dich-vu-dia-phuong",
            "-ThuMucGocCongTy",
            str(companies_root),
            "-ChiTaoCongTy",
        ],
        env={"AI_OFFICE_HOME": str(home_dir)},
    )
    assert proc.returncode == 0, f"khoi-dong-nhanh.ps1 failed:\nSTDOUT:\n{proc.stdout}\nSTDERR:\n{proc.stderr}"

    expected_ws = companies_root / "dong-y-dak-lak"
    assert (expected_ws / "company.json").is_file()
    assert (expected_ws / "CLAUDE.md").is_file()
    assert (expected_ws / ".mcp.json").is_file()
    reg = json.loads((home_dir / "workspaces.json").read_text(encoding="utf-8"))
    assert reg["active_company"] == "dong-y-dak-lak"
    assert reg["companies"]["dong-y-dak-lak"]["display_name"] == "Đông Y Đắk Lắk"




