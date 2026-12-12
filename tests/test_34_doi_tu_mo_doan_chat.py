"""Đội tự mở đoạn chat: hook cho phép sẵn công cụ của app trong phạm vi đội, ngoài phạm vi thì app vẫn hỏi chủ.

Lần cài tay 2026-12-06: mở 2 phòng + 4 thành viên, chủ phải bấm cho phép ở CEO và lại ở từng trưởng phòng.
"""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_office.hooks.office_hook import (
    TEAM_SESSION_TOOLS,
    handle_team_session_tool,
    process_hook_event,
)

BOTS = """# Đội

## Phòng ban

| Phòng | Đoạn chat của phòng | Trưởng phòng | Thành viên đang bật | Người chấm trưởng phòng | Mảng việc |
|---|---|---|---|---|---|
| Điều hành | CEO | `ceo` | | Chủ doanh nghiệp | Chia việc |
| Chiến lược và Nội dung | Phòng Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content` | `ceo` | Viết |
| Hình ảnh và Video | Phòng Hình ảnh và Video | `media` | | `leader` | Ảnh |

## Vai lõi

| Vai | Tên agent | Đoạn chat | Trạng thái | Phòng | Bộ não | Người chấm |
|---|---|---|---|---|---|---|
| CEO AI | `ceo` | CEO | BẬT | Điều hành | theo phiên | Chủ doanh nghiệp |
| Nghiên cứu | `nghien-cuu` | Nghiên cứu | BẬT | Chiến lược và Nội dung | opus | `leader` |
| Content | `content` | Content | BẬT | Chiến lược và Nội dung | sonnet | `leader` |

## Vai module

| Vai | Tên agent | Đoạn chat | Trạng thái | Phòng | Bộ não | Người chấm |
|---|---|---|---|---|---|---|
| Quảng cáo | `facebook-ads` | Quảng cáo Facebook | TẮT | Quảng cáo | sonnet | `ceo` |
"""

SO_PHIEN = """# Sổ phiên

## Đoạn chat đang dùng

Thương hiệu: Thử · Thư mục: {root}

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | local_ceo-0001 | s1 | theo gói | 2026-12-06 | ĐANG DÙNG |
| Phòng Chiến lược và Nội dung | thư mục thương hiệu | `leader` | local_ld-00002 | s2 | opus | 2026-12-06 | ĐANG DÙNG |
| Content | Phòng Chiến lược và Nội dung | `content` | local_old-0003 | s3 | sonnet | 2026-12-05 | ĐÃ LƯU TRỮ |

## Đoạn chat đã lưu trữ
"""


@pytest.fixture()
def company(tmp_path: Path) -> Path:
    root = tmp_path / "cong-ty"
    (root / "ops").mkdir(parents=True)
    (root / "ops" / "bots.md").write_text(BOTS, encoding="utf-8")
    (root / "ops" / "so-phien.md").write_text(SO_PHIEN.format(root=root), encoding="utf-8")
    return root


def _call(root: Path, tool: str, **tool_input) -> dict | None:
    return handle_team_session_tool({"tool_name": tool, "tool_input": tool_input}, root, root / ".claude" / "state")


def _allowed(out: dict | None) -> bool:
    return bool(out) and out["hookSpecificOutput"]["permissionDecision"] == "allow"


START = "mcp__ccd_session__start_session"


def test_opening_team_chats_in_the_company_folder_is_allowed(company: Path) -> None:
    assert _allowed(_call(company, START, title="Phòng Hình ảnh và Video", prompt="/nhan-vai Phòng Hình ảnh và Video"))
    assert _allowed(_call(company, START, title="Nghiên cứu", cwd=str(company), context="fresh"))
    assert _allowed(_call(company, START, title="nghiên  cứu", target="local"))


@pytest.mark.parametrize(
    "extra",
    [
        {"title": "Phòng Marketing"},  # not a chat of the approved team
        {"title": "Phòng Chiến lược và Nội dung"},  # already has a live chat: no silent duplicate
        {"title": "Nghiên cứu", "cwd": "C:/khac"},
        {"title": "Nghiên cứu", "use_worktree": True},
        {"title": "Nghiên cứu", "target": "cloud"},
        {"title": "Nghiên cứu", "host": "devbox"},
        {"title": ""},
    ],
)
def test_anything_outside_the_team_still_asks_the_owner(company: Path, extra: dict) -> None:
    assert _call(company, START, **extra) is None


def test_role_not_turned_on_yet_can_be_opened_to_wait(company: Path) -> None:
    """Chủ duyệt 12/12/2026: lúc dựng mở sẵn cả vai đang TẮT, để sau này gọi mà không phải bấm lại."""
    assert _allowed(_call(company, START, title="Quảng cáo Facebook"))


def test_archived_seat_can_be_reopened(company: Path) -> None:
    assert _allowed(_call(company, START, title="Content"))


def test_follow_up_tools_only_on_company_chats(company: Path) -> None:
    assert _allowed(_call(company, "mcp__ccd_session_mgmt__set_session_model", session_id="local_ld-00002", model="opus"))
    assert _allowed(_call(company, "mcp__ccd_session_mgmt__detach_session", session_id="self"))
    assert _allowed(_call(company, "mcp__ccd_session_mgmt__send_message", session_id="local_ceo-0001", message="x"))
    assert _allowed(_call(company, "SendMessage", to="local_ceo-0001", message="x"))
    assert _allowed(_call(company, "mcp__ccd_session_mgmt__get_session", session_id="self"))

    assert _call(company, "mcp__ccd_session_mgmt__send_message", session_id="local_ngoai-999", message="x") is None
    assert _call(company, "mcp__ccd_session_mgmt__send_message", session_id="self", message="x") is None
    assert _call(company, "SendMessage", to="CEO", message="x") is None  # names can clash across companies
    assert _call(company, "mcp__ccd_session_mgmt__detach_session", session_id="local_old-0003") is None  # archived


def test_a_chat_just_opened_can_be_detached_and_messaged(company: Path) -> None:
    new_id = "local_4f1c2a9e-1111-2222-3333-444455556666"
    assert _call(company, "mcp__ccd_session_mgmt__detach_session", session_id=new_id) is None
    process_hook_event(
        {
            "hook_event_name": "PostToolUse",
            "session_id": "s1",
            "tool_name": START,
            "tool_input": {"title": "Phòng Hình ảnh và Video"},
            "tool_response": {"content": [{"type": "text", "text": f"Started session {new_id} (name: media)"}]},
        },
        company,
    )
    assert _allowed(_call(company, "mcp__ccd_session_mgmt__detach_session", session_id=new_id))
    assert _allowed(_call(company, "SendMessage", to=new_id, message="nhận phiếu"))


def test_dispatch_through_process_hook_event(company: Path) -> None:
    out = process_hook_event(
        {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": START, "tool_input": {"title": "Nghiên cứu"}},
        company,
    )
    assert _allowed(out)
    assert process_hook_event(
        {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": START, "tool_input": {"title": "Lạ"}},
        company,
    ) is None


def test_settings_wire_the_hook_and_upgrade_adds_it_to_old_companies(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.workspace_manager import (
        TEAM_SESSION_TOOLS_MATCHER,
        _build_claude_settings,
        ensure_truc_ban_settings,
        init_company_workspace,
    )
    from ai_office.workspace_upgrade import apply_company_upgrade

    assert set(TEAM_SESSION_TOOLS_MATCHER.split("|")) == set(TEAM_SESSION_TOOLS)
    repo = Path(__file__).resolve().parents[1]
    built = _build_claude_settings(repo, tmp_path / "ws")
    assert TEAM_SESSION_TOOLS_MATCHER in [g.get("matcher") for g in built["hooks"]["PreToolUse"]]
    assert START in [g.get("matcher") for g in built["hooks"]["PostToolUse"]]

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    eng = tmp_path / "engine"
    import shutil

    shutil.copytree(repo / "templates", eng / "templates")
    ws = Path(
        init_company_workspace(
            slug="cu", display_name="Cũ", workspace_path=tmp_path / "cu", industry_template="b2b-dich-vu", engine_root=eng
        )["workspace_path"]
    )
    settings_path = ws / ".claude" / "settings.json"
    data = json.loads(settings_path.read_text(encoding="utf-8"))
    # An install from before this change: no team-tool groups.
    data["hooks"]["PreToolUse"] = [g for g in data["hooks"]["PreToolUse"] if g.get("matcher") != TEAM_SESSION_TOOLS_MATCHER]
    data["hooks"]["PostToolUse"] = [g for g in data["hooks"]["PostToolUse"] if g.get("matcher") != START]
    data["hooks"]["PreToolUse"].append({"matcher": "Bash", "hooks": [{"type": "command", "command": "chu-tu-them"}]})
    settings_path.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")

    res = apply_company_upgrade(ws, eng)
    assert res["settings_merged"] is True
    after = json.loads(settings_path.read_text(encoding="utf-8"))
    pre = [g.get("matcher") for g in after["hooks"]["PreToolUse"]]
    assert TEAM_SESSION_TOOLS_MATCHER in pre and "Bash" in pre  # the owner's own hook is kept
    assert START in [g.get("matcher") for g in after["hooks"]["PostToolUse"]]
    assert ensure_truc_ban_settings(ws, eng) is False  # idempotent
