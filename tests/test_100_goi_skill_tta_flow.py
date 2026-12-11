"""Làm video qua ALL1 WorkFlow phải gọi skill tta-flow trước (11/12/2026): hook ghi lần gọi Skill, chặn nạp/chạy Flow."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from pathlib import Path
import re

import pytest

from ai_office.hooks import office_hook
from ai_office.hooks.office_hook import (
    CAU_CAN_TTA_FLOW,
    ghi_da_goi_tta_flow,
    handle_flow_can_skill,
    la_cong_cu_flow_can_skill,
)

REPO_ROOT = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 11, 3, 0, tzinfo=timezone.utc)
SET_PLAN = "mcp__tta-videoflow__flow_set_plan"


@pytest.fixture()
def nha(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    home = tmp_path / "home"
    (home / ".claude" / "skills" / "tta-flow").mkdir(parents=True)
    (home / ".claude" / "skills" / "tta-flow" / "SKILL.md").write_text("---\nname: tta-flow\n---\n", encoding="utf-8")
    monkeypatch.setattr(office_hook.Path, "home", classmethod(lambda cls: home))
    return tmp_path / "cong-ty"


def _quyet(kq: dict | None) -> str | None:
    return None if kq is None else kq["hookSpecificOutput"]["permissionDecision"]


def test_nhan_dung_cong_cu_flow_can_skill() -> None:
    for ten in (
        "flow_set_plan", "flow_run_plan", "flow_redo_scene", "flow_decompose_video",
        "project_open", "media_import", "clip_add", "edit_apply", "export_start",
    ):
        assert la_cong_cu_flow_can_skill(f"mcp__tta-videoflow__{ten}")
    for ten in ("flow_status", "mcp_rules", "videoflow_version", "timeline_read", "flow_get_plan", "project_list"):
        assert not la_cong_cu_flow_can_skill(f"mcp__tta-videoflow__{ten}")
    for ten in ("Skill", "Bash", "mcp__terminal__run"):
        assert not la_cong_cu_flow_can_skill(ten)


def test_chua_goi_tta_flow_thi_chan_va_chi_cach_goi(nha: Path) -> None:
    kq = handle_flow_can_skill({"tool_name": SET_PLAN, "session_id": "S1"}, nha, NOW)
    assert _quyet(kq) == "deny"
    assert CAU_CAN_TTA_FLOW in kq["hookSpecificOutput"]["permissionDecisionReason"]
    assert 'skill \\"tta-flow\\"' not in CAU_CAN_TTA_FLOW and 'skill "tta-flow"' in CAU_CAN_TTA_FLOW


@pytest.mark.parametrize("ten", ["tta-flow", "/tta-flow", "kallaway-reels-flow"])
def test_goi_skill_roi_thi_cho_qua(nha: Path, ten: str) -> None:
    ghi_da_goi_tta_flow({"tool_name": "Skill", "session_id": "S1", "tool_input": {"skill": ten}}, nha, NOW)
    assert handle_flow_can_skill({"tool_name": SET_PLAN, "session_id": "S1"}, nha, NOW + timedelta(hours=1)) is None
    # Phiên khác chưa gọi vẫn bị chặn; quá 24 giờ thì phải gọi lại.
    assert _quyet(handle_flow_can_skill({"tool_name": SET_PLAN, "session_id": "S2"}, nha, NOW)) == "deny"
    assert _quyet(handle_flow_can_skill({"tool_name": SET_PLAN, "session_id": "S1"}, nha, NOW + timedelta(hours=25))) == "deny"


def test_goi_skill_khac_khong_tinh(nha: Path) -> None:
    ghi_da_goi_tta_flow({"tool_name": "Skill", "session_id": "S1", "tool_input": {"skill": "humanizer"}}, nha, NOW)
    assert _quyet(handle_flow_can_skill({"tool_name": SET_PLAN, "session_id": "S1"}, nha, NOW)) == "deny"


def test_may_chua_cai_tta_flow_thi_khong_chan(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(office_hook.Path, "home", classmethod(lambda cls: tmp_path / "trong"))
    assert handle_flow_can_skill({"tool_name": SET_PLAN, "session_id": "S1"}, tmp_path, NOW) is None


def test_settings_co_nhom_hook_tta_flow(tmp_path: Path) -> None:
    from ai_office.workspace_manager import TTA_FLOW_SKILL_MATCHER, _build_claude_settings

    st = _build_claude_settings(REPO_ROOT, tmp_path)
    nhom = [g for g in st["hooks"]["PreToolUse"] if g["matcher"] == TTA_FLOW_SKILL_MATCHER]
    assert len(nhom) == 1
    for ten in ("Skill", SET_PLAN, "mcp__tta-videoflow__flow_run_plan", "mcp__tta-videoflow__clip_add"):
        assert re.fullmatch(TTA_FLOW_SKILL_MATCHER, ten)
    assert not re.fullmatch(TTA_FLOW_SKILL_MATCHER, "Bash")


def test_skill_va_ho_so_vai_dan_goi_tta_flow() -> None:
    t = REPO_ROOT / "templates"
    for rel in (
        "modules/san-xuat/skills/dung-video-flow/SKILL.md",
        "modules/san-xuat/skills/lam-theo-video-mau/SKILL.md",
        "skills/bang-canh-flow/SKILL.md",
        "agents/san-xuat.md",
    ):
        assert 'skill tta-flow' in (t / rel).read_text(encoding="utf-8").replace('`skill: "tta-flow"`', "skill tta-flow"), rel


def test_ghi_bang_canh_khi_chua_goi_tta_flow_thi_bao_chan(nha: Path) -> None:
    from ai_office.hooks.office_hook import CAU_BANG_CANH_CAN_TTA_FLOW, nhac_bang_canh_can_tta_flow

    tep = nha / "thanh-pham" / "261211-08" / "bang-canh-c01.json"
    kq = nhac_bang_canh_can_tta_flow({"session_id": "M1"}, nha, tep, NOW)
    assert kq is not None and kq["decision"] == "block" and kq["reason"] == CAU_BANG_CANH_CAN_TTA_FLOW
    # Tệp khác, hay ngoài thanh-pham/, thì không báo.
    assert nhac_bang_canh_can_tta_flow({"session_id": "M1"}, nha, nha / "thanh-pham" / "x" / "kich-ban.md", NOW) is None
    assert nhac_bang_canh_can_tta_flow({"session_id": "M1"}, nha, nha / "wiki" / "bang-canh.md", NOW) is None
    # Gọi tta-flow rồi thì không báo.
    ghi_da_goi_tta_flow({"tool_name": "Skill", "session_id": "M1", "tool_input": {"skill": "tta-flow"}}, nha, NOW)
    assert nhac_bang_canh_can_tta_flow({"session_id": "M1"}, nha, tep, NOW + timedelta(minutes=5)) is None


def test_hook_sau_khi_ghi_bang_canh_tra_loi_chan(nha: Path, tmp_path: Path) -> None:
    from ai_office.hooks.office_hook import handle_post_tool_use

    tep = nha / "thanh-pham" / "261211-08" / "bang-canh.md"
    tep.parent.mkdir(parents=True)
    tep.write_text("# Bảng cảnh\n", encoding="utf-8")
    d = {"hook_event_name": "PostToolUse", "tool_name": "Write", "session_id": "M2", "tool_input": {"file_path": str(tep)}}
    kq = handle_post_tool_use(d, tmp_path / "state", project_root=nha)
    assert kq is not None and kq["decision"] == "block"


def test_buoc_0_goi_tta_flow_dung_dau_ba_skill() -> None:
    t = REPO_ROOT / "templates"
    for rel in (
        "modules/san-xuat/skills/dung-video-flow/SKILL.md",
        "modules/san-xuat/skills/lam-theo-video-mau/SKILL.md",
        "skills/bang-canh-flow/SKILL.md",
    ):
        text = (t / rel).read_text(encoding="utf-8")
        cac_buoc = text[text.index("## Các bước"):]
        dong_so = [d for d in cac_buoc.splitlines() if d[:2] in ("0.", "1.")]
        assert dong_so[0].startswith('0. **Gọi công cụ `Skill` với `skill: "tta-flow"`**'), rel
