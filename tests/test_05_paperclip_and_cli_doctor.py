"""Test Suite 05: Paperclip `agentcompanies/v1` Validator, OpenMausBot Patch & `ai-office doctor` CLI."""

from __future__ import annotations

import json
import os
import subprocess
from pathlib import Path

from ai_office.paperclip_validator import validate_paperclip_package

REPO_ROOT = Path(__file__).resolve().parents[1]


def test_repo_paperclip_manifest_passes_strict_validation() -> None:
    res = validate_paperclip_package(REPO_ROOT)
    assert res["ok"] is True, f"Paperclip validation errors: {res['errors']}"
    assert res["company_slug"] == "vn-ai-office"
    assert res["agent_count"] == 9


def test_paperclip_validator_catches_custom_yaml_parser_traps(tmp_path: Path) -> None:
    # Trap 1: Block scalar `>`, single quotes `'...'`, and file-path `reportsTo`
    (tmp_path / "COMPANY.md").write_text(
        "---\n"
        "name: 'Single Quoted Bad'\n"
        "description: >\n"
        "  continuation line silently dropped by Paperclip\n"
        "slug: bad-pkg\n"
        "schema: agentcompanies/v1\n"
        "---\n",
        encoding="utf-8",
    )
    ag_dir = tmp_path / "agents" / "worker"
    ag_dir.mkdir(parents=True)
    (ag_dir / "AGENTS.md").write_text(
        "---\nname: \"Worker\"\nreportsTo: ../ceo/AGENTS.md\n---\n",
        encoding="utf-8",
    )
    (tmp_path / ".paperclip.yaml").write_text(
        "schema: paperclip/v1\n"
        "schemaVersion: 7\n"
        "agents:\n"
        "  worker:\n"
        "    role: engineer\n"
        "    adapter:\n"
        "      type: claude_local\n"
        "      runner: auto\n"
        "      config:\n"
        "        model: claude-sonnet-4-6 # inline comment trap\n"
        "        maxTurnsPerRun: 20\n",
        encoding="utf-8",
    )

    res = validate_paperclip_package(tmp_path)
    assert res["ok"] is False
    joined = "\n".join(res["errors"])
    assert "Single-quoted" in joined
    assert "Block scalar" in joined
    assert "reportsTo" in joined
    assert "Inline `#` comment" in joined
    assert "maxTurnsPerRun" in joined


def test_openmausbot_vietnamese_patch_and_cli_doctor() -> None:
    patch_file = REPO_ROOT / "configs" / "openmausbot_vietnamese_fix.patch"
    assert patch_file.exists()
    patch_txt = patch_file.read_text(encoding="utf-8")
    assert "NFC" in patch_txt and "server/message-db.ts" in patch_txt and "server/memory-organize.ts" in patch_txt

    # Verify against cloned OpenMausBot if available in scratch workspace
    cloned_mausbot = Path(
        "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/"
        "13804d33-b9bc-43a4-8c0d-0847a4088100/scratch/repos/track1/OpenMausBot"
    )
    if cloned_mausbot.exists():
        chk = subprocess.run(
            ["git", "apply", "--check", str(patch_file)],
            cwd=str(cloned_mausbot),
            capture_output=True,
            text=True,
            check=False,
        )
        assert chk.returncode == 0, f"git apply --check failed: {chk.stderr}"

    # Verify `./bin/ai-office doctor` (or `bin/ai-office.cmd` on Windows) CLI
    cli_bin = REPO_ROOT / "bin" / ("ai-office.cmd" if os.name == "nt" else "ai-office")
    # doctor treats the code folder as the sample company and rewrites ops/*.md (e.g. TRUST_LADDER.md
    # with CRLF on Windows). Put the tracked files back so a test run leaves the repo clean.
    ops_before = {p: p.read_bytes() for p in (REPO_ROOT / "ops").glob("*.md")}
    try:
        doc_proc = subprocess.run(
            [str(cli_bin), "doctor"],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
            encoding="utf-8",  # the launcher sets PYTHONUTF8=1
            check=False,
        )
    finally:
        for p, data in ops_before.items():
            if p.read_bytes() != data:
                p.write_bytes(data)
    assert doc_proc.returncode == 0, doc_proc.stderr or doc_proc.stdout
    doc_json = json.loads(doc_proc.stdout)
    assert doc_json["healthy"] is True
    assert doc_json["neural_vec_enabled"] is True
    assert doc_json["claude_subagents_count"] == 9
    assert doc_json["team_acceptance_tests_ok"] is True
    assert doc_json["handbooks_count"] >= 13
