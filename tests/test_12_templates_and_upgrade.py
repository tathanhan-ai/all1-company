"""Test Suite 12: Core Templates, 16 Role Profiles, 13 Wiki Templates, 6 Industry Models & Legal Notices."""

from __future__ import annotations

import importlib.util
import json
import logging
import re
import shutil
import unicodedata
from pathlib import Path

import pytest
import yaml

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.roster_catalog import SIXTEEN_CANONICAL_ROLES
from ai_office.wiki_sync import (
    CANONICAL_WIKI_PAGES,
    STATUS_APPROVED,
    STATUS_UNAPPROVED,
    _extract_approval_status,
    approve_canonical_wiki_page,
    ingest_canonical_wiki_page,
)
from ai_office.workspace_manager import init_company_workspace

REPO_ROOT = Path(__file__).resolve().parents[1]
TEMPLATES_ROOT = REPO_ROOT / "templates"

STALE_BRAIN_RE = re.compile(r"(?<![a-zA-Z0-9_-])brain/")
STALE_ALL1_CMD_RE = re.compile(r"/all1-company:[a-zA-Z0-9_-]+")
VALID_MODELS = {"haiku", "sonnet", "opus"}
BINARY_MEDIA_SUFFIXES = frozenset(
    {".mp3", ".wav", ".ogg", ".png", ".jpg", ".jpeg", ".webp", ".gif", ".mp4", ".mov", ".woff", ".woff2", ".ttf", ".otf", ".ico", ".pdf", ".glb"}
)

EXPECTED_INDUSTRY_MODELS = {
    "README.md",
    "an-uong.md",
    "b2b-dich-vu.md",
    "ban-hang-online.md",
    "dich-vu-dia-phuong.md",
    "giao-duc-chuyen-gia.md",
    "phan-mem-ung-dung.md",
}

EXPECTED_FORMS = {
    "ban-chung-muc-tieu.md",
    "bao-cao-ngay.md",
    "bao-cao-tuan.md",
    "de-xuat-skill.md",
    "goi-ban-giao.md",
    "ho-so-nhan-su.md",
    "khao-sat-thuong-hieu.md",
    "lich-6-thong-tin.md",
    "muc-tieu-6-dong.md",
    "phieu-viec.md",
    "quyet-dinh.md",
}


def _parse_frontmatter(path: Path) -> dict:
    raw = path.read_text(encoding="utf-8")
    assert raw.startswith("---\n"), f"{path} must start with YAML frontmatter '---\\n'"
    parts = raw.split("---\n", 2)
    assert len(parts) >= 3, f"{path} missing closing '---' YAML frontmatter delimiter"
    parsed = yaml.safe_load(parts[1])
    assert isinstance(parsed, dict), f"{path} frontmatter must parse to a mapping"
    return parsed


def test_core_templates_exist_and_match_canonical_catalog() -> None:
    # 1. Constitution naming rule: LUAT-CHUNG.md MUST exist, CLAUDE.md MUST NOT exist
    luat_chung = TEMPLATES_ROOT / "LUAT-CHUNG.md"
    assert luat_chung.is_file(), "templates/LUAT-CHUNG.md must exist"
    assert not (TEMPLATES_ROOT / "CLAUDE.md").exists(), "templates/CLAUDE.md must NEVER exist"

    luat_text = luat_chung.read_text(encoding="utf-8")
    for required_token in (
        "office_brief",
        "memory_recall",
        "memory_remember",
        "verify_vietnamese_copy",
        "approve_wiki_page",
        "office_brain.db",
        "ops/phien-tu-dong.jsonl",
        "RED_LANE_HARD_CAPPED_ACTIONS",
        "spend_money",
        "modify_rules_agents_skills",
        "use_real_person_likeness_or_quote",
        "skill_trust_levels",
        "secrets",
    ):
        assert required_token in luat_text, f"templates/LUAT-CHUNG.md must reference {required_token!r}"
    assert not STALE_ALL1_CMD_RE.search(luat_text), "templates/LUAT-CHUNG.md must rewrite /all1-company:<cmd> to /<cmd>"

    # 2. Legal notices & Apache-2.0 license
    notices_path = TEMPLATES_ROOT / "THIRD-PARTY-NOTICES.md"
    license_path = TEMPLATES_ROOT / "LICENSES" / "Apache-2.0.txt"
    assert notices_path.is_file() and notices_path.stat().st_size > 1000
    assert license_path.is_file() and "Apache License" in license_path.read_text(encoding="utf-8")

    # 3. All 16 canonical role profiles
    agents_dir = TEMPLATES_ROOT / "agents"
    assert agents_dir.is_dir(), "templates/agents/ directory must exist"
    expected_slugs = {role["slug"] for role in SIXTEEN_CANONICAL_ROLES}
    actual_agent_files = {p.stem for p in agents_dir.glob("*.md")}
    assert actual_agent_files == expected_slugs, (
        f"templates/agents mismatch: missing={expected_slugs - actual_agent_files}, "
        f"extra={actual_agent_files - expected_slugs}"
    )
    for role in SIXTEEN_CANONICAL_ROLES:
        slug = role["slug"]
        p = agents_dir / f"{slug}.md"
        assert p.is_file(), f"Missing agent profile {p}"
        assert p.stat().st_size <= 24_000, f"Agent profile {p.name} exceeds 24,000 bytes ({p.stat().st_size})"
        fm = _parse_frontmatter(p)
        assert fm.get("name") == slug, f"{p.name}: frontmatter name={fm.get('name')!r} != {slug!r}"
        assert isinstance(fm.get("description"), str) and fm["description"].strip(), f"{p.name}: missing description"
        assert fm.get("model") in VALID_MODELS, f"{p.name}: invalid model={fm.get('model')!r}"
        assert fm.get("model") == role["default_model"], (
            f"{p.name}: model={fm.get('model')!r} != canonical default_model={role['default_model']!r}"
        )
        assert "tools" not in fm, f"{p.name}: tools whitelist strips MCP/session tools (VPS-01); use disallowedTools"
        disallowed = {t.strip() for t in str(fm.get("disallowedTools", "")).split(",") if t.strip()}
        assert "NotebookEdit" in disallowed, f"{p.name}: disallowedTools must block NotebookEdit"
        allowed = set(role["allowed_tools"])
        assert ("Bash" in disallowed) == ("Bash" not in allowed), f"{p.name}: Bash policy drifts from roster"
        if slug != "ceo":
            web_allowed = bool(allowed & {"WebSearch", "WebFetch"})
            assert ({"WebSearch", "WebFetch"} <= disallowed) == (not web_allowed), (
                f"{p.name}: web policy drifts from roster"
            )

    # 4. All 13 canonical wiki templates
    wiki_dir = TEMPLATES_ROOT / "wiki"
    assert wiki_dir.is_dir(), "templates/wiki/ directory must exist"
    actual_wiki_files = {p.name for p in wiki_dir.glob("*.md")}
    assert actual_wiki_files == set(CANONICAL_WIKI_PAGES.keys()), (
        f"templates/wiki mismatch: missing={set(CANONICAL_WIKI_PAGES) - actual_wiki_files}, "
        f"extra={actual_wiki_files - set(CANONICAL_WIKI_PAGES)}"
    )
    for wiki_name, owner_role in CANONICAL_WIKI_PAGES.items():
        p = wiki_dir / wiki_name
        text = p.read_text(encoding="utf-8")
        assert "Trạng thái: CHƯA DUYỆT" in text, f"{wiki_name} must include 'Trạng thái: CHƯA DUYỆT'"
        assert _extract_approval_status(text) == STATUS_UNAPPROVED, (
            f"{wiki_name} status line must parse as CHƯA DUYỆT via wiki_sync._extract_approval_status"
        )
        assert f"`{owner_role}`" in text, f"{wiki_name} must declare its canonical owner_role `{owner_role}`"

    # 5. 6 Industry models + README.md (>= 7 files)
    industry_dir = TEMPLATES_ROOT / "mau-doanh-nghiep"
    assert industry_dir.is_dir(), "templates/mau-doanh-nghiep/ directory must exist"
    industry_files = {p.name for p in industry_dir.glob("*.md")}
    assert len(industry_files) >= 7
    assert EXPECTED_INDUSTRY_MODELS.issubset(industry_files), (
        f"Missing industry templates: {EXPECTED_INDUSTRY_MODELS - industry_files}"
    )

    # 6. All 11 operational forms
    forms_dir = TEMPLATES_ROOT / "forms"
    assert forms_dir.is_dir(), "templates/forms/ directory must exist"
    form_files = {p.name for p in forms_dir.glob("*.md")}
    assert len(form_files) >= 11
    assert EXPECTED_FORMS.issubset(form_files), f"Missing operational forms: {EXPECTED_FORMS - form_files}"

    # 7. External skill registry
    kho_skill = TEMPLATES_ROOT / "kho-skill-ngoai.md"
    assert kho_skill.is_file() and kho_skill.stat().st_size > 1000
    assert not STALE_ALL1_CMD_RE.search(kho_skill.read_text(encoding="utf-8"))

    # 8. Global hygiene across EVERY text file under templates/: UTF-8 no BOM, LF, NFC, zero stale brain/ refs
    all_files = sorted(p for p in TEMPLATES_ROOT.rglob("*") if p.is_file())
    assert len(all_files) >= 51, f"Expected at least 51 template files, got {len(all_files)}"
    for file_path in all_files:
        if file_path.suffix.lower() in BINARY_MEDIA_SUFFIXES:
            continue
        raw_bytes = file_path.read_bytes()
        assert not raw_bytes.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {file_path}"
        text = raw_bytes.decode("utf-8")
        assert "\r" not in text, f"CRLF line ending found in {file_path}"
        assert unicodedata.is_normalized("NFC", text), f"NFD (non-NFC) Unicode found in {file_path}"
        stale_match = STALE_BRAIN_RE.search(text)
        assert stale_match is None, f"Stale 'brain/' reference in {file_path}: {stale_match.group(0)!r}"
        if file_path.name != "THIRD-PARTY-NOTICES.md":
            cmd_match = STALE_ALL1_CMD_RE.search(text)
            assert cmd_match is None, f"Stale '/all1-company:' command in {file_path}: {cmd_match.group(0)!r}"


def test_ported_wiki_templates_roundtrip_with_wiki_sync(tmp_path: Path) -> None:
    wiki_dst = tmp_path / "wiki"
    wiki_dst.mkdir(parents=True, exist_ok=True)
    for wiki_name in CANONICAL_WIKI_PAGES:
        shutil.copy2(TEMPLATES_ROOT / "wiki" / wiki_name, wiki_dst / wiki_name)

    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        for wiki_name, owner_role in CANONICAL_WIKI_PAGES.items():
            page_path = wiki_dst / wiki_name
            ing = ingest_canonical_wiki_page(
                store,
                page_path,
                reset_unapproved=True,
                editor_role=owner_role,
            )
            assert ing["ok"] is True
            assert ing["owner_role"] == owner_role
            assert ing["owner_warning"] is None
            assert ing["approval_status"] == STATUS_UNAPPROVED
            assert ing["confidence_tier"] == "HYPOTHESIS"

            with pytest.raises(ValueError, match="trống"):
                approve_canonical_wiki_page(store, wiki_name, approver="CEO", note="Duyệt rỗng")
            raw_tpl = page_path.read_text(encoding="utf-8")
            if "## Lịch sử duyệt" in raw_tpl:
                seeded_text = raw_tpl.replace(
                    "## Lịch sử duyệt",
                    "## Ghi chú thực tế\n\n- Dữ liệu thực tế doanh nghiệp đã kiểm chứng để duyệt chuẩn.\n\n## Lịch sử duyệt",
                    1,
                )
            else:
                seeded_text = raw_tpl + "\n## Ghi chú thực tế\n\n- Dữ liệu thực tế doanh nghiệp đã kiểm chứng để duyệt chuẩn.\n"
            page_path.write_text(seeded_text, encoding="utf-8", newline="\n")
            ingest_canonical_wiki_page(
                store,
                page_path,
                reset_unapproved=True,
                editor_role=owner_role,
            )

            app = approve_canonical_wiki_page(store, wiki_name, approver="CEO", note="Duyệt mẫu khởi tạo")
            assert app["ok"] is True
            assert app["approval_status"] == STATUS_APPROVED
            assert app["confidence_tier"] == "VERIFIED"

            updated_text = page_path.read_text(encoding="utf-8")
            assert _extract_approval_status(updated_text) == STATUS_APPROVED
            assert updated_text.count("Trạng thái:") == 1, f"{wiki_name} should not duplicate status lines on approve"
            assert "CEO: ĐÃ DUYỆT (Duyệt mẫu khởi tạo)" in updated_text
    finally:
        store.close()


def _load_validate_template_tree():
    script_path = REPO_ROOT / "scripts" / "validate_templates.py"
    assert script_path.is_file(), f"Missing template validator script: {script_path}"
    spec = importlib.util.spec_from_file_location("validate_templates", script_path)
    assert spec is not None and spec.loader is not None
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod.validate_template_tree


def test_no_stale_brain_paths_or_nfd_in_templates() -> None:
    validate_template_tree = _load_validate_template_tree()
    report = validate_template_tree(TEMPLATES_ROOT)
    assert report["ok"] is True, f"validate_template_tree failed: {report}"
    assert report["core_skills_count"] >= 40
    assert report["module_skills_count"] >= 45
    assert report["agents_count"] == 17
    assert report["wiki_count"] == 13
    assert report["stale_brain_refs"] == []
    assert report["nfd_files"] == []
    assert report["invalid_skill_descriptions"] == []
    assert report["oversized_agents"] == []

    # Vietnamese copywriting & content skills must reference verify_vietnamese_copy & memory_recall(verified_only=True)
    for skill_slug in (
        "bai-dang-mang-xa-hoi",
        "bien-tap-giong-that",
        "kich-ban-video-ngan",
        "goi-dang-da-kenh",
        "tai-che-noi-dung",
    ):
        skill_text = (TEMPLATES_ROOT / "skills" / skill_slug / "SKILL.md").read_text(encoding="utf-8")
        assert "verify_vietnamese_copy" in skill_text, f"{skill_slug} must reference verify_vietnamese_copy"
        assert "memory_recall(verified_only=True)" in skill_text, (
            f"{skill_slug} must reference memory_recall(verified_only=True)"
        )


def test_modular_workspace_copies_only_active_role_skills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="demo-fb",
        display_name="Demo F&B",
        workspace_path=tmp_path / "demo-fb",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])
    skills_dir = wroot / ".claude" / "skills"
    agents_dir = wroot / ".claude" / "agents"
    baseline_dir = wroot / "luu-tru" / "khuon-goc"

    # Constitution, baseline, wiki, forms, external skill catalog
    assert (wroot / "CLAUDE.md").is_file()
    assert (baseline_dir / "CLAUDE.md").is_file()
    assert (wroot / "ops" / "kho-skill-ngoai.md").is_file()
    assert (wroot / "wiki" / "ho-so-doanh-nghiep.md").is_file()
    assert (wroot / "forms" / "phieu-viec.md").is_file()

    # Core role agents & core skills present; inactive module roles & skills strictly absent
    for core_slug in ("ceo", "leader", "nghien-cuu", "content", "media", "social"):
        assert (agents_dir / f"{core_slug}.md").is_file()
        assert (baseline_dir / ".claude" / "agents" / f"{core_slug}.md").is_file()
    assert not (agents_dir / "facebook-ads.md").exists()
    assert not (agents_dir / "web-seo.md").exists()

    assert (skills_dir / "quet-noi-dau" / "SKILL.md").is_file()
    assert (baseline_dir / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md").is_file()
    assert not (skills_dir / "ho-so-google-doanh-nghiep").exists()
    assert not (skills_dir / "ke-hoach-quang-cao-facebook").exists()

    # Enabling facebook-ads via OfficeOperationsEngine installs ONLY facebook-ads agent, skills, danh-muc & baseline
    store = OfficeMemoryStore(office_root=wroot, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store)
        ops.enable_role("facebook-ads")
    finally:
        store.close()

    assert (agents_dir / "facebook-ads.md").is_file()
    assert (baseline_dir / ".claude" / "agents" / "facebook-ads.md").is_file()
    assert (skills_dir / "ke-hoach-quang-cao-facebook" / "SKILL.md").is_file()
    assert (baseline_dir / ".claude" / "skills" / "ke-hoach-quang-cao-facebook" / "SKILL.md").is_file()
    assert (wroot / "ops" / "danh-muc" / "facebook-ads.md").is_file()

    # web-seo remains strictly absent
    assert not (skills_dir / "ho-so-google-doanh-nghiep").exists()
    assert not (agents_dir / "web-seo.md").exists()


def test_sync_role_files_preserves_existing_customizations(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_manager import sync_role_files_to_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="custom-co",
        display_name="Custom Co",
        workspace_path=tmp_path / "custom-co",
        industry_template="b2b-dich-vu",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])

    claude_md = wroot / "CLAUDE.md"
    skill_md = wroot / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md"
    agent_md = wroot / ".claude" / "agents" / "content.md"

    claude_md.write_text(claude_md.read_text(encoding="utf-8") + "\n<!-- custom-claude -->\n", encoding="utf-8")
    skill_md.write_text(skill_md.read_text(encoding="utf-8") + "\n<!-- custom-skill -->\n", encoding="utf-8")
    agent_md.write_text(agent_md.read_text(encoding="utf-8") + "\n<!-- custom-agent -->\n", encoding="utf-8")

    sync_role_files_to_workspace(
        wroot,
        REPO_ROOT,
        ["ceo", "leader", "nghien-cuu", "content", "media", "social"],
    )

    assert "<!-- custom-claude -->" in claude_md.read_text(encoding="utf-8")
    assert "<!-- custom-skill -->" in skill_md.read_text(encoding="utf-8")
    assert "<!-- custom-agent -->" in agent_md.read_text(encoding="utf-8")

    # Graceful no-op when engine_root has no templates/ directory
    skipped = sync_role_files_to_workspace(tmp_path / "no-tpl-ws", tmp_path / "missing-engine", ["ceo"])
    assert skipped["ok"] is True
    assert skipped["skipped"] is True
    assert skipped["reason"] == "no_templates_dir"


def test_sync_and_init_reject_path_traversal_slugs(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_manager import sync_role_files_to_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws_dir = tmp_path / "ws-sec"
    ws_dir.mkdir(parents=True, exist_ok=True)

    for bad_slug in ("..", "../LUAT-CHUNG", "a/b", "a\\b", ""):
        with pytest.raises(ValueError, match="Invalid role slug"):
            sync_role_files_to_workspace(ws_dir, REPO_ROOT, [bad_slug])
        with pytest.raises(ValueError, match="Invalid module slug"):
            init_company_workspace(
                slug="safe-co",
                display_name="Safe Co",
                workspace_path=tmp_path / "safe-co",
                industry_template="an-uong",
                engine_root=REPO_ROOT,
                enabled_modules=[bad_slug],
            )

    assert not (ws_dir / "CLAUDE.md").exists()
    assert not (ws_dir.parent / "LUAT-CHUNG.md").exists()


def test_engine_root_self_pollution_guard_and_legacy_no_v5_sync(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_manager import sync_role_files_to_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))

    # 1. sync_role_files_to_workspace skips cleanly when ws_root == eng_root
    fake_engine = tmp_path / "fake-engine"
    shutil.copytree(TEMPLATES_ROOT, fake_engine / "templates")
    skipped = sync_role_files_to_workspace(fake_engine, fake_engine, ["ceo", "facebook-ads"])
    assert skipped["ok"] is True
    assert skipped["skipped"] is True
    assert skipped["reason"] == "workspace_is_engine_root"
    assert not (fake_engine / "luu-tru").exists()
    assert not (fake_engine / "CLAUDE.md").exists()

    # 2. enable_role() with company.json pointing engine_root to itself does NOT pollute fake_engine
    (fake_engine / "company.json").write_text(
        json.dumps({"slug": "eng", "roster_preset": "modular_v5", "engine_root": str(fake_engine)}),
        encoding="utf-8",
    )
    store_eng = OfficeMemoryStore(office_root=fake_engine, enable_neural=False, sync_wiki=False)
    try:
        ops_eng = OfficeOperationsEngine(store_eng)
        ops_eng.enable_role("facebook-ads")
    finally:
        store_eng.close()
    assert not (fake_engine / "luu-tru").exists()
    assert not (fake_engine / "ops" / "danh-muc").exists()
    assert not (fake_engine / ".claude" / "agents" / "facebook-ads.md").exists()

    # 3. legacy_9_elite workspace with .claude/ dir and NO company.json does NOT trigger v5 template sync
    legacy_ws = tmp_path / "legacy-ws"
    (legacy_ws / ".claude" / "agents").mkdir(parents=True, exist_ok=True)
    store_leg = OfficeMemoryStore(office_root=legacy_ws, enable_neural=False, sync_wiki=False)
    try:
        ops_leg = OfficeOperationsEngine(store_leg)
        assert ops_leg.roster_preset == "legacy_9_elite"
        ops_leg.enable_role("web-seo")
    finally:
        store_leg.close()
    assert not (legacy_ws / ".claude" / "agents" / "web-seo.md").exists()
    assert not (legacy_ws / "luu-tru" / "khuon-goc").exists()
    assert not (legacy_ws / "ops" / "kho-skill-ngoai.md").exists()


def test_no_baseline_fabrication_when_khuon_goc_missing_for_modified_files(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_manager import sync_role_files_to_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="diff-co",
        display_name="Diff Co",
        workspace_path=tmp_path / "diff-co",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])
    baseline_root = wroot / "luu-tru" / "khuon-goc"

    # Customize CLAUDE.md and one skill, leave another skill unmodified, then delete khuon-goc
    claude_md = wroot / "CLAUDE.md"
    claude_md.write_text("# Custom Constitution\n", encoding="utf-8")
    mod_skill = wroot / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md"
    mod_skill.write_text("---\nname: quet-noi-dau\ndescription: Custom\n---\nEdited\n", encoding="utf-8")
    shutil.rmtree(baseline_root)

    # Re-sync and enable a brand new module role (facebook-ads)
    sync_role_files_to_workspace(wroot, REPO_ROOT, ["ceo", "facebook-ads"])

    # Modified existing files MUST NOT get a fabricated baseline
    assert not (baseline_root / "CLAUDE.md").exists()
    assert not (baseline_root / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md").exists()
    # Unmodified existing file matching normalized template byte-for-byte CAN restore baseline
    assert (baseline_root / ".claude" / "agents" / "ceo.md").is_file()
    # Newly installed role files MUST get baselines
    assert (baseline_root / ".claude" / "agents" / "facebook-ads.md").is_file()
    assert (baseline_root / ".claude" / "skills" / "ke-hoach-quang-cao-facebook" / "SKILL.md").is_file()
    assert (baseline_root / "ops" / "danh-muc" / "facebook-ads.md").is_file()


def test_enable_disable_syncs_company_json_model_override_and_logs_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="sync-co",
        display_name="Sync Co",
        workspace_path=tmp_path / "sync-co",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])

    store = OfficeMemoryStore(office_root=wroot, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store)
        enabled = ops.enable_role("facebook-ads", model="sonnet")
        assert enabled["model"] == "sonnet"

        cfg = json.loads((wroot / "company.json").read_text(encoding="utf-8"))
        assert cfg["slug"] == "sync-co"
        assert cfg["enabled_modules"] == ["facebook-ads"]

        agent_fm = _parse_frontmatter(wroot / ".claude" / "agents" / "facebook-ads.md")
        assert agent_fm["model"] == "sonnet"

        # Enabling core role must not add core slug into enabled_modules
        ops.enable_role("ceo")
        cfg_core = json.loads((wroot / "company.json").read_text(encoding="utf-8"))
        assert cfg_core["enabled_modules"] == ["facebook-ads"]

        # Disabling module role removes it from company.json["enabled_modules"]
        ops.disable_role("facebook-ads")
        cfg_after = json.loads((wroot / "company.json").read_text(encoding="utf-8"))
        assert cfg_after["enabled_modules"] == []

        # Warning is logged (not silently swallowed) if template sync raises
        def _boom(*args, **kwargs):
            raise RuntimeError("simulated sync failure")

        monkeypatch.setattr("ai_office.workspace_manager.sync_role_files_to_workspace", _boom)
        with caplog.at_level(logging.WARNING, logger="ai_office.office_ops"):
            ops.enable_role("web-seo")
        assert any("Failed to sync role files for web-seo" in rec.message for rec in caplog.records)
    finally:
        store.close()


def test_legacy_workspace_does_not_receive_kho_skill_ngoai(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="legacy-co",
        display_name="Legacy Co",
        workspace_path=tmp_path / "legacy-co",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
        roster_preset="legacy_9_elite",
    )
    wroot = Path(ws["workspace_path"])
    assert not (wroot / "ops" / "kho-skill-ngoai.md").exists()
    assert not (wroot / "luu-tru" / "khuon-goc" / "ops" / "kho-skill-ngoai.md").exists()


def test_validate_template_tree_yaml_ast_and_negative_cases(tmp_path: Path) -> None:
    validate_template_tree = _load_validate_template_tree()

    def _fresh_templates(name: str) -> Path:
        dst = tmp_path / name / "templates"
        shutil.copytree(TEMPLATES_ROOT, dst)
        return dst

    # 1. Valid single-line description followed by indented YAML comment MUST pass
    tpl_comment = _fresh_templates("valid-comment")
    skill_path = tpl_comment / "skills" / "quet-noi-dau" / "SKILL.md"
    skill_path.write_text(
        "---\nname: quet-noi-dau\ndescription: Single line valid\n  # indented comment\n---\n\n# Body\n",
        encoding="utf-8",
        newline="\n",
    )
    assert validate_template_tree(tpl_comment)["ok"] is True

    # 2. Column-0 multiline quoted string MUST fail
    tpl_col0 = _fresh_templates("col0-multiline")
    (tpl_col0 / "skills" / "quet-noi-dau" / "SKILL.md").write_text(
        '---\nname: quet-noi-dau\ndescription: "Hello\nworld"\n---\n\n# Body\n',
        encoding="utf-8",
        newline="\n",
    )
    rep_col0 = validate_template_tree(tpl_col0)
    assert rep_col0["ok"] is False
    assert any(item["path"] == "skills/quet-noi-dau/SKILL.md" for item in rep_col0["invalid_skill_descriptions"])

    # 3. Duplicate description keys MUST fail
    tpl_dup = _fresh_templates("dup-desc")
    (tpl_dup / "skills" / "quet-noi-dau" / "SKILL.md").write_text(
        "---\nname: quet-noi-dau\ndescription: First\ndescription: Second\n---\n\n# Body\n",
        encoding="utf-8",
        newline="\n",
    )
    rep_dup = validate_template_tree(tpl_dup)
    assert rep_dup["ok"] is False
    assert any(item["reason"] == "duplicate_description_key" for item in rep_dup["invalid_skill_descriptions"])

    # 4. Block scalar > and | MUST fail
    for idx, marker in enumerate((">", "|")):
        tpl_block = _fresh_templates(f"block-{idx}")
        (tpl_block / "skills" / "quet-noi-dau" / "SKILL.md").write_text(
            f"---\nname: quet-noi-dau\ndescription: {marker}\n  Line one\n---\n\n# Body\n",
            encoding="utf-8",
            newline="\n",
        )
        rep_block = validate_template_tree(tpl_block)
        assert rep_block["ok"] is False
        assert rep_block["invalid_skill_descriptions"]

    # 5. Description > 1024 chars MUST fail
    tpl_long = _fresh_templates("too-long")
    (tpl_long / "skills" / "quet-noi-dau" / "SKILL.md").write_text(
        f"---\nname: quet-noi-dau\ndescription: {'a' * 1025}\n---\n\n# Body\n",
        encoding="utf-8",
        newline="\n",
    )
    rep_long = validate_template_tree(tpl_long)
    assert rep_long["ok"] is False
    assert rep_long["invalid_skill_descriptions"]

    # 6. Stale brain/, forbidden CLAUDE.md, oversized agent, NFD & BOM MUST fail
    tpl_misc = _fresh_templates("misc-errors")
    (tpl_misc / "CLAUDE.md").write_text("# Forbidden\n", encoding="utf-8", newline="\n")
    (tpl_misc / "wiki" / "ho-so-doanh-nghiep.md").write_text(
        (tpl_misc / "wiki" / "ho-so-doanh-nghiep.md").read_text(encoding="utf-8") + "\nbrain/wiki/x.md\n",
        encoding="utf-8",
        newline="\n",
    )
    (tpl_misc / "agents" / "ceo.md").write_bytes(b"a" * 24_001)
    (tpl_misc / "forms" / "phieu-viec.md").write_bytes(
        b"\xef\xbb\xbf" + unicodedata.normalize("NFD", "# Phiếu\n").encode("utf-8")
    )
    rep_misc = validate_template_tree(tpl_misc)
    assert rep_misc["ok"] is False
    assert rep_misc["forbidden_claude_md_exists"] is True
    assert "wiki/ho-so-doanh-nghiep.md" in rep_misc["stale_brain_refs"]
    assert "agents/ceo.md" in rep_misc["oversized_agents"]
    assert "forms/phieu-viec.md" in rep_misc["nfd_files"]


# ── Task 3: 6 Lifecycle Commands & 3-Way Diff Safe Upgrade Engine ────────────


EXPECTED_LIFECYCLE_FILES = (
    "cai-dat/SKILL.md",
    "van-phong/SKILL.md",
    "khoi-tao/SKILL.md",
    "them-nhan-su/SKILL.md",
    "kiem-tra/SKILL.md",
    "nang-cap/SKILL.md",
    "dang-da-kenh-tu-dong/SKILL.md",
    "dang-da-kenh-tu-dong/references/caption.md",
    "dang-da-kenh-tu-dong/references/cau-hinh-mau.md",
    "dang-da-kenh-tu-dong/references/thao-tac-dang.md",
    "dang-da-kenh-tu-dong/scripts/nen-ban-dang.sh",
    "xuat-tai-lieu/SKILL.md",
)


def test_lifecycle_skills_exist_and_validate_cleanly() -> None:
    lifecycle_root = TEMPLATES_ROOT / "lifecycle-skills"
    assert lifecycle_root.is_dir(), "templates/lifecycle-skills/ directory must exist"

    for rel in EXPECTED_LIFECYCLE_FILES:
        file_path = lifecycle_root / rel
        assert file_path.is_file(), f"Missing lifecycle asset: templates/lifecycle-skills/{rel}"
        raw_bytes = file_path.read_bytes()
        assert not raw_bytes.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {file_path}"
        text = raw_bytes.decode("utf-8")
        assert "\r" not in text, f"CRLF line ending found in {file_path}"
        assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {file_path}"
        assert STALE_BRAIN_RE.search(text) is None, f"Stale brain/ reference in {file_path}"
        assert STALE_ALL1_CMD_RE.search(text) is None, f"Stale /all1-company: prefix in {file_path}"

    # Verify VanPhongAI v5 adaptations in each lifecycle SKILL.md
    assert "ai-office init-company" in (lifecycle_root / "khoi-tao" / "SKILL.md").read_text(encoding="utf-8")
    assert "ops/tien-do-trien-khai.md" in (lifecycle_root / "khoi-tao" / "SKILL.md").read_text(encoding="utf-8")
    assert "ai-office enable-role" in (lifecycle_root / "them-nhan-su" / "SKILL.md").read_text(encoding="utf-8")
    assert "/api/v4/roster/enable" in (lifecycle_root / "them-nhan-su" / "SKILL.md").read_text(encoding="utf-8")
    assert "ai-office doctor --audit-safety" in (lifecycle_root / "kiem-tra" / "SKILL.md").read_text(encoding="utf-8")
    assert "ai-office upgrade-company" in (lifecycle_root / "nang-cap" / "SKILL.md").read_text(encoding="utf-8")
    dang_text = (lifecycle_root / "dang-da-kenh-tu-dong" / "SKILL.md").read_text(encoding="utf-8")
    assert "Claude in Chrome" in dang_text
    assert "Windows VPS" in dang_text
    assert "Làn Đỏ" in dang_text
    xuat_text = (lifecycle_root / "xuat-tai-lieu" / "SKILL.md").read_text(encoding="utf-8")
    assert "wiki/bo-nhan-dien.md" in xuat_text
    assert "thanh-pham/" in xuat_text

    # Global validator must pass 100% cleanly with lifecycle-skills included
    validate_template_tree = _load_validate_template_tree()
    report = validate_template_tree(TEMPLATES_ROOT)
    assert report["ok"] is True, f"validate_template_tree failed: {report}"
    assert report["stale_brain_refs"] == []
    assert report["stale_all1_cmds"] == []
    assert report["nfd_files"] == []
    assert report["crlf_files"] == []
    assert report["invalid_skill_descriptions"] == []


def test_upgrade_preserves_custom_model_and_edited_skills(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))

    # Copy engine templates to a mutable temp engine_root so we can simulate newer engine templates
    tmp_engine = tmp_path / "engine"
    shutil.copytree(TEMPLATES_ROOT, tmp_engine / "templates")

    ws = init_company_workspace(
        slug="up-co",
        display_name="Up Co",
        workspace_path=tmp_path / "up-co",
        industry_template="b2b-dich-vu",
        engine_root=tmp_engine,
    )
    wroot = Path(ws["workspace_path"])

    # Seed protected data: SQLite memory, wiki, CURRENT_RULES.md, ops/so-phien.md, ops/DECISIONS.md, ops/phien-ban.md
    store = OfficeMemoryStore(office_root=wroot, enable_neural=False, sync_wiki=False)
    try:
        store.remember(
            title="Giá gói dịch vụ",
            content="Gói tiêu chuẩn giá 9.900.000 VNĐ/tháng.",
            department="sales",
            subject_key="pricing:standard",
            confidence_tier="VERIFIED",
        )
    finally:
        store.close()

    wiki_profile = wroot / "wiki" / "ho-so-doanh-nghiep.md"
    wiki_profile.write_text(
        wiki_profile.read_text(encoding="utf-8") + "\n<!-- brand-wiki-fact -->\n",
        encoding="utf-8",
        newline="\n",
    )
    current_rules = wroot / "CURRENT_RULES.md"
    current_rules.write_text(
        current_rules.read_text(encoding="utf-8") + "\n<!-- custom-current-rule -->\n",
        encoding="utf-8",
        newline="\n",
    )
    decisions_md = wroot / "ops" / "DECISIONS.md"
    decisions_md.write_text("# Decisions\n- DEC-001: Keep pricing.\n", encoding="utf-8", newline="\n")
    phien_ban_md = wroot / "ops" / "phien-ban.md"
    phien_ban_md.write_text(
        "# Phiên Bản & Tùy Biến Doanh Nghiệp (`ops/phien-ban.md`)\n\n"
        "## Thương hiệu đã tự sửa\n\n"
        "| Tệp / Hạng mục | Nội dung tùy biến | Mã duyệt | Ngày cập nhật |\n"
        "| :--- | :--- | :--- | :--- |\n"
        "| `.claude/agents/content.md` | Đổi model `content`: `sonnet` → `opus` | `DEC-MODEL-01` | 2026-12-01 |\n",
        encoding="utf-8",
        newline="\n",
    )
    so_phien_before = (wroot / "ops" / "so-phien.md").read_text(encoding="utf-8")
    company_json_before = (wroot / "company.json").read_text(encoding="utf-8")

    # Customize 1 skill in workspace & customize model: sonnet -> opus on content agent
    custom_skill = wroot / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md"
    custom_skill.write_text(
        custom_skill.read_text(encoding="utf-8") + "\n<!-- custom brand rule -->\n",
        encoding="utf-8",
        newline="\n",
    )
    agent_file = wroot / ".claude" / "agents" / "content.md"
    agent_file.write_text(
        agent_file.read_text(encoding="utf-8").replace("model: sonnet", "model: opus", 1),
        encoding="utf-8",
        newline="\n",
    )
    # Write CRLF endings on CLAUDE.md to verify CRLF normalization prevents false custom_modified
    claude_md = wroot / "CLAUDE.md"
    claude_md.write_bytes(claude_md.read_text(encoding="utf-8").replace("\n", "\r\n").encode("utf-8"))

    # Simulate an engine upgrade in tmp_engine/templates:
    # 1) Updated content.md template (still model: sonnet in template, new instruction line)
    tpl_content = tmp_engine / "templates" / "agents" / "content.md"
    tpl_content.write_text(
        tpl_content.read_text(encoding="utf-8") + "\n<!-- engine v5.1 content update -->\n",
        encoding="utf-8",
        newline="\n",
    )
    # 2) Updated unedited core skill quet-noi-dau
    tpl_qnd = tmp_engine / "templates" / "skills" / "quet-noi-dau" / "SKILL.md"
    tpl_qnd.write_text(
        tpl_qnd.read_text(encoding="utf-8") + "\n<!-- engine v5.1 skill update -->\n",
        encoding="utf-8",
        newline="\n",
    )
    # 3) Brand-new core skill added in engine
    new_skill_dir = tmp_engine / "templates" / "skills" / "skill-moi-v51"
    new_skill_dir.mkdir(parents=True, exist_ok=True)
    (new_skill_dir / "SKILL.md").write_text(
        "---\nname: skill-moi-v51\ndescription: \"Skill mới cho kiểm thử nâng cấp.\"\n---\n\n# Skill mới\n",
        encoding="utf-8",
        newline="\n",
    )

    # Guard: engine repo can NEVER upgrade itself
    with pytest.raises(ValueError, match="engine_root"):
        plan_company_upgrade(tmp_engine, tmp_engine)
    with pytest.raises(ValueError, match="engine_root"):
        apply_company_upgrade(tmp_engine, tmp_engine)

    # Dry-run plan
    plan = plan_company_upgrade(wroot, tmp_engine)
    assert plan["ok"] is True
    assert plan["baseline_present"] is True
    by_rel = {item["rel_path"]: item for item in plan["items"]}

    assert by_rel["CLAUDE.md"]["category"] == "identical"
    assert by_rel[".claude/skills/bai-dang-mang-xa-hoi/SKILL.md"]["category"] == "custom_modified"
    assert by_rel[".claude/agents/content.md"]["category"] == "replaceable"
    assert by_rel[".claude/agents/content.md"]["is_agent"] is True
    assert by_rel[".claude/agents/content.md"]["preserved_model"] == "opus"
    assert by_rel[".claude/skills/quet-noi-dau/SKILL.md"]["category"] == "replaceable"
    assert by_rel[".claude/skills/skill-moi-v51/SKILL.md"]["category"] == "new"
    # xuat-tai-lieu must deduplicate cleanly with templates/skills/xuat-tai-lieu owning the target
    xuat_items = [it for it in plan["items"] if it["rel_path"] == ".claude/skills/xuat-tai-lieu/SKILL.md"]
    assert len(xuat_items) == 1
    assert xuat_items[0]["template_rel_path"] == "skills/xuat-tai-lieu/SKILL.md"

    # Protected files must never appear as upgrade targets
    for rel in by_rel:
        assert not rel.startswith("wiki/")
        assert not rel.startswith(".memory/")
        assert rel not in {"CURRENT_RULES.md", "company.json", "ops/so-phien.md", "ops/DECISIONS.md"}

    # Apply upgrade
    res = apply_company_upgrade(wroot, tmp_engine)
    assert res["ok"] is True
    backup_dir = Path(res["backup_dir"])
    assert backup_dir.is_dir()
    assert (backup_dir / "CLAUDE.md").is_file()
    assert (backup_dir / ".claude" / "agents" / "content.md").is_file()
    assert (backup_dir / "ops" / "so-phien.md").is_file()
    assert not (backup_dir / ".memory").exists()
    assert not (backup_dir / "luu-tru").exists()

    # Edited skill preserved; replaceable agent updated while keeping model: opus; new & replaceable skills applied
    assert "<!-- custom brand rule -->" in custom_skill.read_text(encoding="utf-8")
    assert ".claude/skills/bai-dang-mang-xa-hoi/SKILL.md" in res["skipped"]

    upgraded_agent = agent_file.read_text(encoding="utf-8")
    assert "<!-- engine v5.1 content update -->" in upgraded_agent
    assert "model: opus" in upgraded_agent
    assert "model: sonnet" not in upgraded_agent.split("---\n", 2)[1]
    assert res["preserved_models"].get("content") == "opus"
    assert ".claude/agents/content.md" in res["applied"]

    assert "<!-- engine v5.1 skill update -->" in (wroot / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md").read_text(encoding="utf-8")
    assert (wroot / ".claude" / "skills" / "skill-moi-v51" / "SKILL.md").is_file()
    assert (wroot / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "skill-moi-v51" / "SKILL.md").is_file()
    assert (wroot / ".claude" / "skills" / "nang-cap" / "SKILL.md").is_file()
    assert (wroot / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "nang-cap" / "SKILL.md").is_file()

    # Protected files and SQLite memory completely untouched
    assert "<!-- brand-wiki-fact -->" in wiki_profile.read_text(encoding="utf-8")
    assert "<!-- custom-current-rule -->" in current_rules.read_text(encoding="utf-8")
    assert (wroot / "ops" / "so-phien.md").read_text(encoding="utf-8") == so_phien_before
    assert (wroot / "company.json").read_text(encoding="utf-8") == company_json_before
    assert decisions_md.read_text(encoding="utf-8") == "# Decisions\n- DEC-001: Keep pricing.\n"

    store_check = OfficeMemoryStore(office_root=wroot, enable_neural=False, sync_wiki=False)
    try:
        recalled = store_check.recall(query="Gói tiêu chuẩn", verified_only=True)
        assert any("9.900.000" in item["content"] for item in recalled["results"])
    finally:
        store_check.close()

    # ops/phien-ban.md updated while preserving existing "Thương hiệu đã tự sửa" row
    pb_after = phien_ban_md.read_text(encoding="utf-8")
    assert "DEC-MODEL-01" in pb_after
    assert "Thương hiệu đã tự sửa" in pb_after
    assert "Lịch sử nâng cấp" in pb_after
    from ai_office.version import ENGINE_VERSION

    assert f"`{ENGINE_VERSION}`" in pb_after

    # Second upgrade on the same day creates a non-clobbering backup and sees content.md as identical
    plan2 = plan_company_upgrade(wroot, tmp_engine)
    by_rel2 = {item["rel_path"]: item for item in plan2["items"]}
    assert by_rel2[".claude/agents/content.md"]["category"] == "identical"
    assert by_rel2[".claude/skills/quet-noi-dau/SKILL.md"]["category"] == "identical"
    assert by_rel2[".claude/skills/skill-moi-v51/SKILL.md"]["category"] == "identical"
    assert by_rel2[".claude/skills/bai-dang-mang-xa-hoi/SKILL.md"]["category"] == "custom_modified"

    res2 = apply_company_upgrade(wroot, tmp_engine)
    assert Path(res2["backup_dir"]).is_dir()
    assert Path(res2["backup_dir"]) != backup_dir


def test_upgrade_classifies_missing_baseline_as_unknown(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="nobase",
        display_name="No Base",
        workspace_path=tmp_path / "nobase",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])
    baseline_root = wroot / "luu-tru" / "khuon-goc"
    shutil.rmtree(baseline_root)

    claude_md = wroot / "CLAUDE.md"
    claude_md.write_text(
        claude_md.read_text(encoding="utf-8") + "\n<!-- unbaselined-claude-edit -->\n",
        encoding="utf-8",
        newline="\n",
    )
    qnd_skill = wroot / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md"
    qnd_skill.write_text(
        qnd_skill.read_text(encoding="utf-8") + "\n<!-- unbaselined-skill-edit -->\n",
        encoding="utf-8",
        newline="\n",
    )

    plan = plan_company_upgrade(wroot, REPO_ROOT)
    assert plan["ok"] is True
    assert plan["baseline_present"] is False
    by_rel = {item["rel_path"]: item for item in plan["items"]}
    assert by_rel["CLAUDE.md"]["category"] == "unknown"
    assert by_rel[".claude/skills/quet-noi-dau/SKILL.md"]["category"] == "unknown"
    assert by_rel[".claude/agents/ceo.md"]["category"] == "identical"

    # Without approval, unknown files are NOT overwritten and do NOT receive fabricated baselines
    res = apply_company_upgrade(wroot, REPO_ROOT)
    assert res["ok"] is True
    assert "CLAUDE.md" in res["skipped"]
    assert ".claude/skills/quet-noi-dau/SKILL.md" in res["skipped"]
    assert "<!-- unbaselined-claude-edit -->" in claude_md.read_text(encoding="utf-8")
    assert "<!-- unbaselined-skill-edit -->" in qnd_skill.read_text(encoding="utf-8")
    assert not (baseline_root / "CLAUDE.md").exists()
    assert not (baseline_root / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md").exists()

    # Path traversal in approved_paths must be rejected
    with pytest.raises(ValueError):
        apply_company_upgrade(wroot, REPO_ROOT, approved_paths=["../outside.md"])
    with pytest.raises(ValueError):
        apply_company_upgrade(wroot, REPO_ROOT, approved_paths=["wiki/ho-so-doanh-nghiep.md"])

    # Explicit approval overwrites ONLY the approved unknown file and snapshots its baseline
    res_approved = apply_company_upgrade(
        wroot,
        REPO_ROOT,
        approved_paths=[".claude/skills/quet-noi-dau/SKILL.md"],
    )
    assert ".claude/skills/quet-noi-dau/SKILL.md" in res_approved["applied"]
    assert "<!-- unbaselined-skill-edit -->" not in qnd_skill.read_text(encoding="utf-8")
    assert (baseline_root / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md").is_file()
    # Unapproved CLAUDE.md stays untouched and unbaselined
    assert "<!-- unbaselined-claude-edit -->" in claude_md.read_text(encoding="utf-8")
    assert not (baseline_root / "CLAUDE.md").exists()


def test_cli_upgrade_company_dry_run_and_apply(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from ai_office import cli

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    tmp_engine = tmp_path / "engine"
    shutil.copytree(TEMPLATES_ROOT, tmp_engine / "templates")

    ws = init_company_workspace(
        slug="cli-up",
        display_name="CLI Up",
        workspace_path=tmp_path / "cli-up",
        industry_template="an-uong",
        engine_root=tmp_engine,
    )
    wroot = Path(ws["workspace_path"])

    # Update one template in tmp_engine and edit one workspace skill
    tpl_qnd = tmp_engine / "templates" / "skills" / "quet-noi-dau" / "SKILL.md"
    tpl_qnd.write_text(
        tpl_qnd.read_text(encoding="utf-8") + "\n<!-- cli-engine-update -->\n",
        encoding="utf-8",
        newline="\n",
    )
    custom_skill = wroot / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md"
    custom_skill.write_text(
        custom_skill.read_text(encoding="utf-8") + "\n<!-- cli-custom-edit -->\n",
        encoding="utf-8",
        newline="\n",
    )

    # 1. Dry-run (default without --apply)
    rc_dry = cli.main(
        ["--workspace", str(wroot), "upgrade-company", "--engine-root", str(tmp_engine)]
    )
    assert rc_dry == 0
    dry_out = json.loads(capsys.readouterr().out)
    assert dry_out["ok"] is True
    assert dry_out["counts"]["replaceable"] >= 1
    assert dry_out["counts"]["custom_modified"] >= 1
    assert "<!-- cli-engine-update -->" not in (
        wroot / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert not list((wroot / "luu-tru").glob("truoc-nang-cap-*"))

    # 2. Apply without --approve
    rc_apply = cli.main(
        ["--workspace", str(wroot), "upgrade-company", "--apply", "--engine-root", str(tmp_engine)]
    )
    assert rc_apply == 0
    apply_out = json.loads(capsys.readouterr().out)
    assert apply_out["ok"] is True
    assert Path(apply_out["backup_dir"]).is_dir()
    assert ".claude/skills/quet-noi-dau/SKILL.md" in apply_out["applied"]
    assert ".claude/skills/bai-dang-mang-xa-hoi/SKILL.md" in apply_out["skipped"]
    assert "<!-- cli-engine-update -->" in (
        wroot / ".claude" / "skills" / "quet-noi-dau" / "SKILL.md"
    ).read_text(encoding="utf-8")
    assert "<!-- cli-custom-edit -->" in custom_skill.read_text(encoding="utf-8")

    # 3. Apply with --approve overwrites explicitly approved customized file
    rc_appr = cli.main(
        [
            "--workspace",
            str(wroot),
            "upgrade-company",
            "--apply",
            "--approve",
            ".claude/skills/bai-dang-mang-xa-hoi/SKILL.md",
            "--engine-root",
            str(tmp_engine),
        ]
    )
    assert rc_appr == 0
    appr_out = json.loads(capsys.readouterr().out)
    assert appr_out["ok"] is True
    assert ".claude/skills/bai-dang-mang-xa-hoi/SKILL.md" in appr_out["applied"]
    assert "<!-- cli-custom-edit -->" not in custom_skill.read_text(encoding="utf-8")

    # 4. CLI self-pollution guard returns exit code 1 with ok=False when workspace == engine_root
    rc_self = cli.main(
        ["--workspace", str(tmp_engine), "upgrade-company", "--engine-root", str(tmp_engine)]
    )
    assert rc_self == 1
    self_out = json.loads(capsys.readouterr().out)
    assert self_out["ok"] is False


def test_upgrade_active_module_skills_and_catalog_and_ignores_nfd(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    tmp_engine = tmp_path / "engine"
    shutil.copytree(TEMPLATES_ROOT, tmp_engine / "templates")

    ws = init_company_workspace(
        slug="mod-up",
        display_name="Mod Up",
        workspace_path=tmp_path / "mod-up",
        industry_template="ban-hang-online",
        engine_root=tmp_engine,
        enabled_modules=["facebook-ads"],
    )
    wroot = Path(ws["workspace_path"])

    # Rewrite a skill file in workspace using NFD + CRLF (same semantic text) -> must stay identical
    fb_skill_ws = wroot / ".claude" / "skills" / "ke-hoach-quang-cao-facebook" / "SKILL.md"
    fb_skill_ws.write_bytes(
        unicodedata.normalize("NFD", fb_skill_ws.read_text(encoding="utf-8"))
        .replace("\n", "\r\n")
        .encode("utf-8")
    )

    # Update facebook-ads DANH-MUC-SKILL.md in tmp_engine -> must be replaceable; web-seo must remain absent
    fb_cat_tpl = tmp_engine / "templates" / "modules" / "facebook-ads" / "DANH-MUC-SKILL.md"
    fb_cat_tpl.write_text(
        fb_cat_tpl.read_text(encoding="utf-8") + "\n<!-- module catalog v5.1 -->\n",
        encoding="utf-8",
        newline="\n",
    )

    plan = plan_company_upgrade(wroot, tmp_engine)
    by_rel = {item["rel_path"]: item for item in plan["items"]}
    assert by_rel[".claude/skills/ke-hoach-quang-cao-facebook/SKILL.md"]["category"] == "identical"
    assert by_rel["ops/danh-muc/facebook-ads.md"]["category"] == "replaceable"
    assert ".claude/agents/web-seo.md" not in by_rel
    assert "ops/danh-muc/web-seo.md" not in by_rel

    res = apply_company_upgrade(wroot, tmp_engine)
    assert res["ok"] is True
    assert "ops/danh-muc/facebook-ads.md" in res["applied"]
    assert "<!-- module catalog v5.1 -->" in (wroot / "ops" / "danh-muc" / "facebook-ads.md").read_text(
        encoding="utf-8"
    )
    assert not (wroot / ".claude" / "agents" / "web-seo.md").exists()


def test_upgrade_requires_company_json_and_never_pollutes_uninitialized_dir(
    tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    from ai_office import cli
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    # Uninitialized directory (and legacy-like .claude/agents/ without company.json)
    bare_dir = tmp_path / "uninitialized"
    (bare_dir / ".claude" / "agents").mkdir(parents=True, exist_ok=True)

    with pytest.raises(FileNotFoundError, match="company.json"):
        plan_company_upgrade(bare_dir, REPO_ROOT)
    with pytest.raises(FileNotFoundError, match="company.json"):
        apply_company_upgrade(bare_dir, REPO_ROOT)

    rc_dry = cli.main(["--workspace", str(bare_dir), "upgrade-company"])
    assert rc_dry == 1
    dry_err = json.loads(capsys.readouterr().out)
    assert dry_err["ok"] is False
    assert "company.json" in dry_err["error"]

    rc_apply = cli.main(["--workspace", str(bare_dir), "upgrade-company", "--apply"])
    assert rc_apply == 1
    apply_err = json.loads(capsys.readouterr().out)
    assert apply_err["ok"] is False
    assert "company.json" in apply_err["error"]

    assert not (bare_dir / "CLAUDE.md").exists()
    assert not (bare_dir / ".claude" / "skills").exists()
    assert not (bare_dir / "luu-tru").exists()
    assert not (bare_dir / "ops").exists()


# ── Task 4: All 19 Department SKILL-*.md Production SOPs ─────────────────────


def test_all_18_department_skills_are_complete_sops() -> None:
    files = sorted((REPO_ROOT / "departments").rglob("SKILL-*.md"))
    assert len(files) >= 18
    assert len(files) == 19, f"Expected 19 department SKILL-*.md files, found {len(files)}"

    required_headings = (
        "Mục tiêu & Phạm vi",
        "Đầu vào bắt buộc",
        "Quy trình thực thi từng bước",
        "Định dạng đầu ra chuẩn",
        "Danh sách kiểm",
        "Ví dụ đạt & chưa đạt",
        "Bảng ngụy biện & thực tế",
        "Luật cứng",
        "Bàn giao & phối hợp chéo",
        "Ghi nhớ & cập nhật sau ca",
    )

    for file_path in files:
        raw_bytes = file_path.read_bytes()
        assert not raw_bytes.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {file_path}"
        text = raw_bytes.decode("utf-8")
        assert "\r" not in text, f"CRLF line ending found in {file_path}"
        assert unicodedata.is_normalized("NFC", text), f"NFD Unicode found in {file_path}"
        assert STALE_BRAIN_RE.search(text) is None, f"Stale brain/ reference in {file_path}"
        assert STALE_ALL1_CMD_RE.search(text) is None, f"Stale /all1-company: prefix in {file_path}"

        lines = text.splitlines()
        assert len(lines) >= 40, f"{file_path} has only {len(lines)} lines (< 40)"
        for heading in required_headings:
            assert heading in text, f"{file_path} missing required SOP section {heading!r}"
        assert "Đầu vào bắt buộc" in text
        assert "Danh sách kiểm" in text
        assert "Luật cứng" in text
        assert "Ví dụ" in text


def test_identical_agent_with_custom_model_backfills_missing_baseline_for_future_upgrade(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    tmp_engine = tmp_path / "engine"
    shutil.copytree(TEMPLATES_ROOT, tmp_engine / "templates")

    ws = init_company_workspace(
        slug="backfill-co",
        display_name="Backfill Co",
        workspace_path=tmp_path / "backfill-co",
        industry_template="an-uong",
        engine_root=tmp_engine,
    )
    wroot = Path(ws["workspace_path"])

    ws_agent = wroot / ".claude" / "agents" / "content.md"
    ws_agent.write_text(
        ws_agent.read_text(encoding="utf-8").replace("model: sonnet", "model: opus", 1),
        encoding="utf-8",
        newline="\n",
    )
    base_agent = wroot / "luu-tru" / "khuon-goc" / ".claude" / "agents" / "content.md"
    assert base_agent.is_file()
    base_agent.unlink()

    plan1 = plan_company_upgrade(wroot, tmp_engine)
    item1 = next(it for it in plan1["items"] if it["rel_path"] == ".claude/agents/content.md")
    assert item1["category"] == "identical"
    assert item1["has_baseline"] is False
    assert item1["preserved_model"] == "opus"

    res1 = apply_company_upgrade(wroot, tmp_engine)
    assert res1["ok"] is True
    assert res1["preserved_models"].get("content") == "opus"
    assert base_agent.is_file()
    assert "model: opus" in ws_agent.read_text(encoding="utf-8").split("---\n", 2)[1]

    # Subsequent engine template update must classify as replaceable (not unknown) and preserve model: opus
    tpl_agent = tmp_engine / "templates" / "agents" / "content.md"
    tpl_agent.write_text(
        tpl_agent.read_text(encoding="utf-8") + "\n<!-- engine v5.2 backfill regression -->\n",
        encoding="utf-8",
        newline="\n",
    )

    plan2 = plan_company_upgrade(wroot, tmp_engine)
    item2 = next(it for it in plan2["items"] if it["rel_path"] == ".claude/agents/content.md")
    assert item2["category"] == "replaceable"
    assert item2["has_baseline"] is True
    assert item2["preserved_model"] == "opus"

    res2 = apply_company_upgrade(wroot, tmp_engine)
    assert res2["ok"] is True
    assert ".claude/agents/content.md" in res2["applied"]
    assert res2["preserved_models"].get("content") == "opus"
    upgraded_text = ws_agent.read_text(encoding="utf-8")
    assert "<!-- engine v5.2 backfill regression -->" in upgraded_text
    frontmatter = upgraded_text.split("---\n", 2)[1]
    assert "model: opus" in frontmatter
    assert "model: sonnet" not in frontmatter


def test_c1_catalog_default_skills_and_schedule_catalog_exist_on_disk() -> None:
    from ai_office.headless_runner import SCHEDULE_CATALOG
    from ai_office.roster_catalog import CANONICAL_ROLE_BY_SLUG

    core_skills = {
        p.name
        for p in (TEMPLATES_ROOT / "skills").iterdir()
        if p.is_dir() and (p / "SKILL.md").is_file()
    }
    module_skills_by_role: dict[str, set[str]] = {}
    for mod_dir in (TEMPLATES_ROOT / "modules").iterdir():
        sdir = mod_dir / "skills"
        if sdir.is_dir():
            module_skills_by_role[mod_dir.name] = {
                p.name for p in sdir.iterdir() if p.is_dir() and (p / "SKILL.md").is_file()
            }

    for role in SIXTEEN_CANONICAL_ROLES:
        slug = role["slug"]
        role_valid_skills = core_skills | module_skills_by_role.get(slug, set())
        # dang-bai (fanpage 1a) có đúng một skill: hen-gio-business-suite
        assert len(role["default_skills"]) >= (1 if slug == "dang-bai" else 3), f"{slug} must have >= {1 if slug == 'dang-bai' else 3} canonical default_skills"
        for skill_slug in role["default_skills"]:
            assert skill_slug in role_valid_skills, (
                f"Role {slug!r} default_skill {skill_slug!r} missing from templates/skills or templates/modules/{slug}/skills"
            )
        if slug != "ceo":
            fm = _parse_frontmatter(TEMPLATES_ROOT / "agents" / f"{slug}.md")
            assert list(role["default_skills"]) == list(fm.get("skills") or []), (
                f"Role {slug!r} default_skills mismatch against templates/agents/{slug}.md frontmatter"
            )

    for sched_key, (role_slug, skill_name, _desc) in SCHEDULE_CATALOG.items():
        assert role_slug in CANONICAL_ROLE_BY_SLUG, f"Schedule {sched_key!r} has unknown role {role_slug!r}"
        role_spec = CANONICAL_ROLE_BY_SLUG[role_slug]
        assert skill_name in role_spec["default_skills"], (
            f"Schedule {sched_key!r} skill {skill_name!r} not in canonical default_skills of {role_slug!r}"
        )
        skill_exists = (TEMPLATES_ROOT / "skills" / skill_name / "SKILL.md").is_file() or (
            TEMPLATES_ROOT / "modules" / role_slug / "skills" / skill_name / "SKILL.md"
        ).is_file()
        assert skill_exists, f"Schedule {sched_key!r} skill {skill_name!r} missing SKILL.md on disk"


def test_i3_selective_autovideo_i7_legal_notices_and_m8_upgrade_hardening(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_upgrade import _assert_not_protected, _write_text_nfc, plan_company_upgrade

    # I7: Repo root carries exact Apache-2.0 legal notices matching templates/
    assert (REPO_ROOT / "THIRD-PARTY-NOTICES.md").read_bytes() == (
        TEMPLATES_ROOT / "THIRD-PARTY-NOTICES.md"
    ).read_bytes()
    assert (REPO_ROOT / "LICENSES" / "Apache-2.0.txt").read_bytes() == (
        TEMPLATES_ROOT / "LICENSES" / "Apache-2.0.txt"
    ).read_bytes()

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="av-selective-co",
        display_name="AV Selective Co",
        workspace_path=tmp_path / "av-selective-co",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])

    # I7: Initialized workspace receives legal notices
    assert (wroot / "THIRD-PARTY-NOTICES.md").is_file()
    assert (wroot / "LICENSES" / "Apache-2.0.txt").is_file()

    # I3: Fresh 6-core workspace MUST NOT contain .claude/skills/autovideo/
    assert not (wroot / ".claude" / "skills" / "autovideo").exists()
    plan_before = plan_company_upgrade(wroot, REPO_ROOT)
    assert not any(
        it["rel_path"].startswith(".claude/skills/autovideo/") for it in plan_before["items"]
    )

    # Enabling `san-xuat` installs `.claude/skills/autovideo/` and upgrade manages it
    store = OfficeMemoryStore(office_root=wroot, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store)
        ops.enable_role("san-xuat")
    finally:
        store.close()

    assert (wroot / ".claude" / "skills" / "autovideo" / "SKILL.md").is_file()
    plan_after = plan_company_upgrade(wroot, REPO_ROOT)
    assert any(it["rel_path"] == ".claude/skills/autovideo/SKILL.md" for it in plan_after["items"])

    # M8: Case-insensitive protected path check + atomic _write_text_nfc
    for protected_variant in ("current_rules.md", "WIKI/san-pham.md", "OPS/DECISIONS.md", "Secrets/a.env"):
        with pytest.raises(ValueError, match="Protected workspace path"):
            _assert_not_protected(protected_variant)

    atomic_target = tmp_path / "atomic_test.md"
    _write_text_nfc(atomic_target, "Xin chào\r\nThế giới\r\n")
    assert atomic_target.read_bytes() == "Xin chào\nThế giới\n".encode("utf-8")
    assert not list(tmp_path.glob("atomic_test.md.*.tmp"))


# ── Final 100% all1-company Parity (93/93 Skills, Ledgers, Settings, Day-0 Wiki) ──


def test_all1_93_skills_and_lifecycle_parity_and_init_provisioning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    # 1. Exact 93/93 unique skill parity: 41 core + 45 module + 7 unique lifecycle (8 total, xuat-tai-lieu overlaps)
    core_skills = {
        p.parent.name for p in (TEMPLATES_ROOT / "skills").glob("*/SKILL.md")
    }
    module_skills = {
        p.parent.name for p in (TEMPLATES_ROOT / "modules").glob("*/skills/*/SKILL.md")
    }
    lifecycle_skills = {
        p.parent.name for p in (TEMPLATES_ROOT / "lifecycle-skills").glob("*/SKILL.md")
    }
    expected_lifecycle = {
        "cai-dat",
        "dang-da-kenh-tu-dong",
        "khoi-tao",
        "kiem-tra",
        "nang-cap",
        "them-nhan-su",
        "van-phong",
        "xuat-tai-lieu",
    }
    assert lifecycle_skills == expected_lifecycle
    assert len(core_skills) == 50  # +khung-ban-hang, +nhan-rong (docs/37), +lam-theo-lenh-chu (docs/34), +truc-ban, +phong-van-web (docs/21), +bang-canh-flow (docs/26), +xay-kenh-tu-so-0, +thu-so-lieu-fanpage, +pheu-va-tu-khoa
    assert len(module_skills) == 58  # +4 của sale-cskh (docs/37), +dung-video-flow (docs/26), +hen-gio-business-suite (fanpage 1a), +lam-theo-video-mau, +tra-loi-khach-all1, +cham-khach-im-lang
    assert len(lifecycle_skills - core_skills) == 7
    assert len(core_skills | module_skills | lifecycle_skills) == 115  # 50 core + 58 module + 8 lifecycle - 1 shared (xuat-tai-lieu)

    # Verify VanPhongAI v5 adaptations inside cai-dat and van-phong lifecycle skills
    cai_dat_text = (TEMPLATES_ROOT / "lifecycle-skills" / "cai-dat" / "SKILL.md").read_text(encoding="utf-8")
    for tok in (
        "deploy/windows-vps/cai-dat.ps1",
        "deploy/windows-vps/cai-dat.sh",
        "ai-office video check-env",
        "video_check_env",
        "SHA256",
        "-Phan zerotts",
    ):
        assert tok in cai_dat_text, f"cai-dat/SKILL.md missing {tok!r}"

    van_phong_text = (TEMPLATES_ROOT / "lifecycle-skills" / "van-phong" / "SKILL.md").read_text(encoding="utf-8")
    for tok in (
        "pixel-office/",
        "start-office.ps1",
        "stop-office.ps1",
        "switch-company.ps1",
        "http://127.0.0.1:3100",
        "http://127.0.0.1:8080/api/overview",
        "2D Flat",
        "3D Chibi",
        "3D Pixel Voxel",
        "VnOfficeDrawer",
        "10 bước triển khai",
        "Đội ngũ mô-đun",
        "Mô hình AI",
        "Chờ duyệt",
    ):
        assert tok in van_phong_text, f"van-phong/SKILL.md missing {tok!r}"

    # 2. Fresh init_company_workspace installs 40 core + 7 lifecycle = 47 skills (excluding autovideo)
    #    with matching baselines so plan_company_upgrade reports ZERO pending diffs!
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    tmp_engine = tmp_path / "engine"
    shutil.copytree(TEMPLATES_ROOT, tmp_engine / "templates")

    ws = init_company_workspace(
        slug="parity-co",
        display_name="Parity Co",
        workspace_path=tmp_path / "parity-co",
        industry_template="b2b-dich-vu",
        engine_root=tmp_engine,
    )
    wroot = Path(ws["workspace_path"])
    installed_skills = {
        p.parent.name for p in (wroot / ".claude" / "skills").glob("*/SKILL.md")
    }
    baseline_skills = {
        p.parent.name
        for p in (wroot / "luu-tru" / "khuon-goc" / ".claude" / "skills").glob("*/SKILL.md")
    }
    expected_initial_skills = (core_skills - {"autovideo"}) | (lifecycle_skills - core_skills)
    assert len(expected_initial_skills) == 56  # +khung-ban-hang, +nhan-rong (docs/37), +lam-theo-lenh-chu (docs/34), +bang-canh-flow (docs/26), +xay-kenh-tu-so-0, +thu-so-lieu-fanpage, +pheu-va-tu-khoa
    assert installed_skills == expected_initial_skills
    assert baseline_skills == expected_initial_skills
    assert "autovideo" not in installed_skills
    assert (wroot / ".claude" / "skills" / "dang-da-kenh-tu-dong" / "scripts" / "nen-ban-dang.sh").is_file()
    assert (
        wroot / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "dang-da-kenh-tu-dong" / "scripts" / "nen-ban-dang.sh"
    ).is_file()

    # Dry-run upgrade on a freshly initialized workspace MUST report 0 pending diffs
    fresh_plan = plan_company_upgrade(wroot, tmp_engine)
    assert fresh_plan["ok"] is True
    assert fresh_plan["counts"]["new"] == 0
    assert fresh_plan["counts"]["replaceable"] == 0
    assert fresh_plan["counts"]["custom_modified"] == 0
    assert fresh_plan["counts"]["unknown"] == 0
    assert fresh_plan["counts"]["identical"] == len(fresh_plan["items"])

    # Verify workspace_upgrade seamlessly upgrades updated cai-dat and van-phong templates
    for lc_slug in ("cai-dat", "van-phong"):
        tpl_file = tmp_engine / "templates" / "lifecycle-skills" / lc_slug / "SKILL.md"
        tpl_file.write_text(
            tpl_file.read_text(encoding="utf-8") + f"\n<!-- engine v5.1 {lc_slug} -->\n",
            encoding="utf-8",
            newline="\n",
        )

    up_plan = plan_company_upgrade(wroot, tmp_engine)
    by_rel = {it["rel_path"]: it for it in up_plan["items"]}
    assert by_rel[".claude/skills/cai-dat/SKILL.md"]["category"] == "replaceable"
    assert by_rel[".claude/skills/van-phong/SKILL.md"]["category"] == "replaceable"

    up_res = apply_company_upgrade(wroot, tmp_engine)
    assert up_res["ok"] is True
    assert ".claude/skills/cai-dat/SKILL.md" in up_res["applied"]
    assert ".claude/skills/van-phong/SKILL.md" in up_res["applied"]
    assert "<!-- engine v5.1 cai-dat -->" in (wroot / ".claude" / "skills" / "cai-dat" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert "<!-- engine v5.1 van-phong -->" in (wroot / ".claude" / "skills" / "van-phong" / "SKILL.md").read_text(
        encoding="utf-8"
    )


def test_all1_memory_ledgers_provisioned_protected_and_cli_wiki_synced(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from ai_office import cli
    from ai_office.workspace_manager import sync_role_files_to_workspace
    from ai_office.workspace_upgrade import _assert_not_protected, apply_company_upgrade

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = init_company_workspace(
        slug="ledger-co",
        display_name="Ledger Co",
        workspace_path=tmp_path / "ledger-co",
        industry_template="an-uong",
        engine_root=REPO_ROOT,
    )
    wroot = Path(ws["workspace_path"])

    # 1. All 14 operational, campaign, and operator guide files are provisioned on init
    expected_ledgers = (
        "ops/bots.md",
        "ops/lich-chay.md",
        "ops/so-ky-nang.md",
        "ops/tien-do-trien-khai.md",
        "ops/phien-ban.md",
        "ops/mo-hinh.md",
        "ops/so-phien.md",
        "ops/kho-skill-ngoai.md",
        "ops/mau/README.md",
        "campaigns/muc-tieu-okr.md",
        "campaigns/lich-noi-dung.md",
        "campaigns/y-tuong-inbox.md",
        "campaigns/chien-dich/README.md",
        "HUONG-DAN-NGUOI-VAN-HANH.md",
    )
    for rel in expected_ledgers:
        p = wroot / rel
        assert p.is_file(), f"Missing provisioned memory ledger: {rel}"
        txt = p.read_text(encoding="utf-8")
        assert unicodedata.is_normalized("NFC", txt), f"Non-NFC content in {rel}"
        assert STALE_BRAIN_RE.search(txt) is None, f"Stale brain/ ref in {rel}"
        assert STALE_ALL1_CMD_RE.search(txt) is None, f"Stale /all1-company: ref in {rel}"

    # 2. Mutate ops/bots.md & campaigns/muc-tieu-okr.md -> sync + upgrade MUST preserve user edits 100%
    bots_md = wroot / "ops" / "bots.md"
    okr_md = wroot / "campaigns" / "muc-tieu-okr.md"
    bots_md.write_text(bots_md.read_text(encoding="utf-8") + "\n<!-- custom-bots-ledger -->\n", encoding="utf-8")
    okr_md.write_text(okr_md.read_text(encoding="utf-8") + "\n<!-- custom-okr-ledger -->\n", encoding="utf-8")

    sync_role_files_to_workspace(
        wroot,
        REPO_ROOT,
        ["ceo", "leader", "nghien-cuu", "content", "media", "social"],
    )
    up_res = apply_company_upgrade(wroot, REPO_ROOT)
    assert up_res["ok"] is True
    assert "<!-- custom-bots-ledger -->" in bots_md.read_text(encoding="utf-8")
    assert "<!-- custom-okr-ledger -->" in okr_md.read_text(encoding="utf-8")

    # Protected ledger & campaign paths MUST reject accidental upgrade overwrite
    for protected_rel in (
        "campaigns/muc-tieu-okr.md",
        "campaigns/chien-dich/README.md",
        "ops/bots.md",
        "ops/lich-chay.md",
        "ops/so-ky-nang.md",
        "ops/mo-hinh.md",
        "ops/so-phien.md",
        "ops/tien-do-trien-khai.md",
        "ops/mau/README.md",
        "HUONG-DAN-NGUOI-VAN-HANH.md",
    ):
        with pytest.raises(ValueError, match="Protected workspace path"):
            _assert_not_protected(protected_rel)
    # ops/danh-muc/*.md remains upgrade-managed (not protected)
    _assert_not_protected("ops/danh-muc/facebook-ads.md")

    # 3. .claude/settings.json full parity checks
    settings = json.loads((wroot / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert settings["agent"] == "ceo"
    ask_rules = set(settings["permissions"]["ask"])
    for expected_rule in (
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
    ):
        assert expected_rule in ask_rules, f"Missing permissions.ask rule: {expected_rule}"
    pre_tool_matchers = [entry.get("matcher") for entry in settings["hooks"]["PreToolUse"]]
    assert "Agent|Task" in pre_tool_matchers

    # 4. CLI `init-company` creates .memory/office_brain.db & syncs all 13 canonical wiki pages on Day 0
    cli_ws = tmp_path / "cli-day0-co"
    rc_init = cli.main(
        [
            "init-company",
            "--slug",
            "cli-day0-co",
            "--name",
            "CLI Day0 Co",
            "--path",
            str(cli_ws),
            "--industry",
            "dich-vu-chuyen-mon",
            "--preset",
            "modular_v5",
        ]
    )
    assert rc_init == 0
    init_out = json.loads(capsys.readouterr().out)
    assert init_out["ok"] is True
    assert init_out["wiki_synced_count"] == 13

    db_path = cli_ws / ".memory" / "office_brain.db"
    assert db_path.is_file()
    store = OfficeMemoryStore(db_path=db_path, office_root=cli_ws, enable_neural=False, sync_wiki=False)
    try:
        rows = store.conn.execute(
            """
            SELECT subject_key, source_ref, confidence_tier
            FROM memories
            WHERE category = 'canonical_wiki' AND status = 'active'
            """
        ).fetchall()
        expected_subjects = {f"wiki:{Path(name).stem}" for name in CANONICAL_WIKI_PAGES}
        actual_subjects = {str(r["subject_key"]) for r in rows}
        assert len(rows) == 13
        assert actual_subjects == expected_subjects
        assert all(str(r["confidence_tier"]) == "HYPOTHESIS" for r in rows)
    finally:
        store.close()

    # Day-0 CLI workspace must also pass `doctor --audit-safety --no-neural` cleanly
    rc_doc = cli.main(["--workspace", str(cli_ws), "doctor", "--audit-safety", "--no-neural"])
    assert rc_doc == 0
    doc_out = json.loads(capsys.readouterr().out)
    assert doc_out["healthy"] is True
    assert doc_out["safety_audit"]["ok"] is True


def test_parity_fixes_bots_preservation_so_phien_wiki_sync_and_legacy_cli(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from ai_office import cli
    from ai_office.office_ops import BOTS_ROSTER_SYNC_END, BOTS_ROSTER_SYNC_START
    from ai_office.safety_audit import run_workspace_safety_audit
    from ai_office.wiki_sync import sync_all_wiki_pages

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))

    # 1. ops/bots.md preserves ## Phòng ban, ## Nấc quyền theo loại việc, and CEO notes across
    #    cli.main(["init-company"]), OfficeOperationsEngine, enable_role(), and doctor
    ws_path = tmp_path / "parity-fix-co"
    rc_init = cli.main(
        [
            "init-company",
            "--slug",
            "parity-fix-co",
            "--name",
            "Parity Fix Co",
            "--path",
            str(ws_path),
            "--industry",
            "b2b-dich-vu",
            "--preset",
            "modular_v5",
        ]
    )
    assert rc_init == 0
    _ = json.loads(capsys.readouterr().out)

    bots_path = ws_path / "ops" / "bots.md"
    bots_after_init = bots_path.read_text(encoding="utf-8")
    assert "## Phòng ban" in bots_after_init
    assert "## Vai lõi" in bots_after_init
    assert "## Vai module" in bots_after_init
    assert "## Nấc quyền theo loại việc" in bots_after_init
    assert BOTS_ROSTER_SYNC_START in bots_after_init
    assert BOTS_ROSTER_SYNC_END in bots_after_init

    # Add user/CEO notes outside the sync markers (before and after)
    bots_with_note = bots_after_init.replace(
        "## Phòng ban",
        "<!-- ceo-top-note: keep me -->\n\n## Phòng ban",
        1,
    ) + "\n<!-- ceo-bottom-note: keep me too -->\n"
    bots_path.write_text(bots_with_note, encoding="utf-8", newline="\n")

    store = OfficeMemoryStore(office_root=ws_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store)
        ops.enable_role("web-seo")
    finally:
        store.close()

    rc_doc = cli.main(["--workspace", str(ws_path), "doctor", "--audit-safety", "--no-neural"])
    assert rc_doc == 0
    doc_out = json.loads(capsys.readouterr().out)
    assert doc_out["healthy"] is True
    assert doc_out["safety_audit"]["ok"] is True

    bots_final = bots_path.read_text(encoding="utf-8")
    assert "## Phòng ban" in bots_final
    assert "## Nấc quyền theo loại việc" in bots_final
    assert "<!-- ceo-top-note: keep me -->" in bots_final
    assert "<!-- ceo-bottom-note: keep me too -->" in bots_final
    assert bots_final.count(BOTS_ROSTER_SYNC_START) == 1
    assert bots_final.count(BOTS_ROSTER_SYNC_END) == 1
    sync_section = bots_final.split(BOTS_ROSTER_SYNC_START, 1)[1].split(BOTS_ROSTER_SYNC_END, 1)[0]
    web_seo_sync_line = next(line for line in sync_section.splitlines() if "`web-seo`" in line)
    assert "BẬT" in web_seo_sync_line

    # 2. ops/so-phien.md uses rich template with ## Đoạn chat đang dùng & valid Thư mục:,
    #    and safety_audit detects duplicate local_... under ## Đoạn chat đang dùng
    so_phien_path = ws_path / "ops" / "so-phien.md"
    so_phien_txt = so_phien_path.read_text(encoding="utf-8")
    assert "## Đoạn chat đang dùng" in so_phien_txt
    assert f"Thương hiệu: Parity Fix Co · Thư mục: {ws_path.resolve()}" in so_phien_txt

    so_phien_dup = so_phien_txt.replace(
        "| CEO | thư mục thương hiệu | `ceo` | chưa có dữ liệu | chưa có dữ liệu | theo gói | chưa có dữ liệu | chưa có dữ liệu |",
        "| CEO | thư mục thương hiệu | `ceo` | `local_dup_01` | s1 | opus | 2026-12-01 | ĐANG DÙNG |\n"
        "| Content | Phòng Chiến lược và Nội dung | `content` | `local_dup_01` | s2 | sonnet | 2026-12-01 | ĐANG DÙNG |",
        1,
    )
    so_phien_path.write_text(so_phien_dup, encoding="utf-8", newline="\n")
    audit_dup = run_workspace_safety_audit(ws_path)
    assert audit_dup["ok"] is False
    assert any(
        f["category"] == "session_registry_conflict" and "local_dup_01" in f["detail"]
        for f in audit_dup["findings"]
    )

    # 3. sync_all_wiki_pages preserves an existing ĐÃ DUYỆT page as VERIFIED & validates office_root
    sp_file = ws_path / "wiki" / "san-pham.md"
    sp_file.write_text(
        sp_file.read_text(encoding="utf-8").replace(
            "## Lịch sử duyệt",
            "## Ghi chú bảng giá\n\n- Gói dịch vụ tiêu chuẩn: 499.000đ / tháng\n\n## Lịch sử duyệt",
            1,
        ),
        encoding="utf-8",
        newline="\n",
    )
    store2 = OfficeMemoryStore(office_root=ws_path, enable_neural=False, sync_wiki=False)
    try:
        app_res = approve_canonical_wiki_page(store2, "san-pham.md", approver="CEO", note="Duyệt giá")
        assert app_res["confidence_tier"] == "VERIFIED"

        sync_res = sync_all_wiki_pages(store2, ws_path)
        assert sync_res["synced_count"] == 13
        sp_entry = next(p for p in sync_res["pages"] if p["page_name"] == "san-pham.md")
        assert sp_entry["approval_status"] == STATUS_APPROVED
        assert sp_entry["confidence_tier"] == "VERIFIED"

        row = store2.conn.execute(
            """
            SELECT confidence_tier
            FROM memories
            WHERE category = 'canonical_wiki' AND subject_key = 'wiki:san-pham' AND status = 'active'
            """
        ).fetchone()
        assert row is not None and str(row["confidence_tier"]) == "VERIFIED"

        with pytest.raises(ValueError, match="office_root mismatch"):
            sync_all_wiki_pages(store2, tmp_path / "other-workspace")
    finally:
        store2.close()

    # 4. cli.main(["init-company", ..., "--preset", "legacy_9_elite"]) -> rc == 0 & wiki_synced_count == 0
    legacy_ws = tmp_path / "legacy-cli-co"
    rc_leg = cli.main(
        [
            "init-company",
            "--slug",
            "legacy-cli-co",
            "--name",
            "Legacy CLI Co",
            "--path",
            str(legacy_ws),
            "--industry",
            "an-uong",
            "--preset",
            "legacy_9_elite",
        ]
    )
    assert rc_leg == 0
    leg_out = json.loads(capsys.readouterr().out)
    assert leg_out["ok"] is True
    assert leg_out["wiki_synced_count"] == 0

    # 5. Template parity checks: mo-hinh.md drops unsupported fable; lich-chay.md documents SCHEDULE_CATALOG
    mo_hinh_txt = (TEMPLATES_ROOT / "ops" / "mo-hinh.md").read_text(encoding="utf-8")
    assert "fable" not in mo_hinh_txt
    lich_chay_txt = (TEMPLATES_ROOT / "ops" / "lich-chay.md").read_text(encoding="utf-8")
    assert "SCHEDULE_CATALOG" in lich_chay_txt
    van_phong_txt = (TEMPLATES_ROOT / "lifecycle-skills" / "van-phong" / "SKILL.md").read_text(encoding="utf-8")
    assert "--host 127.0.0.1 --port 3100" in van_phong_txt
    assert "--no-open" not in van_phong_txt
    cai_dat_txt = (TEMPLATES_ROOT / "lifecycle-skills" / "cai-dat" / "SKILL.md").read_text(encoding="utf-8")
    assert "-Command" in cai_dat_txt
    assert "-Phan <phần1>,<phần2>" in cai_dat_txt


def test_all1_v013_v014_child_ticket_clock_and_ask_user_form_parity() -> None:
    expected_tokens: dict[str, tuple[str, ...]] = {
        "LUAT-CHUNG.md": (
            "261130-09a",
            "261130-09b",
            "phieu_cua_toi",
            "bản sao",
            "Không có việc.",
            "[ĐÁNH THỨC #",
            "hỏi theo mục 12",
            "Giờ hiện tại",
            "**Chủ đang nhắn trong đoạn chat CEO thì hỏi bằng chữ:**",
            "**Các lúc khác hỏi bằng biểu mẫu**",
            "AskUserQuestion",
        ),
        "agents/ceo.md": (
            "**Chủ gõ ở đây thì trả lời và hỏi ở đây**",
            "`Duyệt <mã>`",
            "Hỏi chủ theo mục 12 của `CLAUDE.md`",
        ),
        "forms/phieu-viec.md": (
            "<mã phiếu phòng><a-z>",
            "261130-09a",
        ),
        "ops/phien-ban.md": (
            "all1-company 0.14.0",
        ),
        "lifecycle-skills/khoi-tao/SKILL.md": (
            "`Dùng thư mục này`",
            "`Chọn thư mục khác`",
            "AskUserQuestion",
        ),
        "lifecycle-skills/cai-dat/SKILL.md": (
            "AskUserQuestion",
            "`Có, cài mức [số]`",
        ),
        "lifecycle-skills/kiem-tra/SKILL.md": (
            "Trùng mã phiếu",
            "Mã phiếu con sai dạng",
            "duplicate_ticket_code",
            "invalid_child_ticket_code",
        ),
        "lifecycle-skills/nang-cap/SKILL.md": (
            "### Mã phiếu con (từ bản 0.13.0)",
            "AskUserQuestion",
            "`Cả bảng`",
            "`Duyệt <mã>`",
            "Trùng mã phiếu",
        ),
        "lifecycle-skills/them-nhan-su/SKILL.md": (
            "AskUserQuestion",
            "một câu biểu mẫu",
        ),
        "skills/truong-phong/SKILL.md": (
            "`261205-01a`",
            "`261205-01b`",
            "Mã phiếu con là mã phiếu phòng cộng một chữ",
        ),
        "skills/nhan-vai/SKILL.md": (
            'dòng "Giờ hiện tại" của hook',
            "261205-01a",
        ),
        "skills/phong-van-thuong-hieu/SKILL.md": (
            "AskUserQuestion",
            "`Sửa một mục`",
            "mỗi lượt một biểu mẫu không quá 3 câu",
        ),
        "skills/de-xuat-doi-hinh/SKILL.md": (
            "AskUserQuestion",
            "`Dùng đội hình này`",
        ),
        "skills/dua-doi-vao-viec/SKILL.md": (
            "AskUserQuestion",
            "`Duyệt <mã phiếu>`",
        ),
        "skills/lap-ke-hoach-muc-tieu/SKILL.md": (
            "AskUserQuestion",
            "`Làm theo kế hoạch`",
        ),
        "skills/mo-doan-chat/SKILL.md": (
            "AskUserQuestion",
            "`Mở ngay`",
            "`Để sau`",
        ),
    }

    assert len(expected_tokens) == 16
    for rel_path, tokens in expected_tokens.items():
        file_path = TEMPLATES_ROOT / rel_path
        assert file_path.is_file(), f"Missing updated template: {rel_path}"
        raw = file_path.read_bytes()
        assert not raw.startswith(b"\xef\xbb\xbf"), f"UTF-8 BOM found in {rel_path}"
        text = raw.decode("utf-8")
        assert "\r" not in text, f"CRLF found in {rel_path}"
        assert unicodedata.is_normalized("NFC", text), f"NFD found in {rel_path}"
        assert STALE_BRAIN_RE.search(text) is None, f"Stale brain/ ref in {rel_path}"
        assert STALE_ALL1_CMD_RE.search(text) is None, f"Stale /all1-company: ref in {rel_path}"
        for tok in tokens:
            assert tok in text, f"Missing expected v0.13/v0.14 token {tok!r} in {rel_path}"






