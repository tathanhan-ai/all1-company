"""Mọi chỗ Claude Desktop chờ chủ đều làm được trên web (docs/25-ban-do-cho-chu.md, 2026-12-07)."""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.desktop_notices import clear_notice, list_notices, record_notice
from ai_office.hooks.cho_chu import form_content, form_questions, readonly_shell_command
from ai_office.hooks.office_hook import process_hook_event

SO_PHIEN = """# Sổ phiên

## Đoạn chat đang dùng

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | local_ceo-0001 | sid-ceo | theo gói | 2026-12-06 | ĐANG DÙNG |
"""


@pytest.fixture(autouse=True)
def _no_live_push(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")


@pytest.fixture()
def company(tmp_path: Path) -> Path:
    root = tmp_path / "all1"
    (root / "ops").mkdir(parents=True)
    (root / "dau-vao").mkdir()
    (root / ".memory").mkdir()
    (root / "ops" / "so-phien.md").write_text(SO_PHIEN, encoding="utf-8")
    sqlite3.connect(str(root / ".memory" / "office_brain.db")).close()
    return root


@pytest.mark.parametrize(
    "command",
    [
        'Get-ChildItem -Force "{root}\\dau-vao"',
        "Get-ChildItem -Recurse -Filter *.md",
        "ls -la dau-vao",
        "cat ops/so-phien.md",
        'Get-Content "{root}\\ops\\so-phien.md" | Select-Object -First 20',
        'find . -name "*.md"',
        "Test-Path .\\dau-vao",
    ],
)
def test_read_only_commands_inside_the_company_run_without_asking(company: Path, command: str) -> None:
    assert readonly_shell_command(command.format(root=company), company)


@pytest.mark.parametrize(
    "command",
    [
        'Remove-Item "{root}\\dau-vao" -Recurse',
        "Get-ChildItem; Remove-Item x",
        "ls && rm -rf dau-vao",
        "Get-Content a.md > b.md",
        "Get-ChildItem env:",
        "Get-Content $env:USERPROFILE\\.ai-office\\secrets.json",
        "Get-ChildItem C:\\Users\\Administrator",
        "cat ../../khac/bi-mat.txt",
        "find . -name x -delete",
        "find . -exec cat {{}} ;",
        "Get-ChildItem | ForEach-Object {{ Remove-Item $_ }}",
        "Invoke-Expression 'ls'",
        "winget install ffmpeg",
        "",
    ],
)
def test_anything_else_still_asks(company: Path, command: str) -> None:
    assert not readonly_shell_command(command.format(root=company), company)


def test_a_chat_outside_the_company_folder_is_never_read_only(company: Path, tmp_path: Path) -> None:
    assert not readonly_shell_command("ls", company, cwd=str(tmp_path))


def test_pre_tool_use_allows_the_read_only_listing_from_the_screenshot(company: Path) -> None:
    allowed = process_hook_event(
        {"hook_event_name": "PreToolUse", "session_id": "sid-ceo", "tool_name": "PowerShell", "cwd": str(company),
         "tool_input": {"command": f'Get-ChildItem -Force "{company}\\dau-vao"'}},
        company,
    )
    assert allowed["hookSpecificOutput"]["permissionDecision"] == "allow"
    assert process_hook_event(
        {"hook_event_name": "PreToolUse", "session_id": "sid-ceo", "tool_name": "PowerShell", "cwd": str(company),
         "tool_input": {"command": 'ai-office --workspace "C:\\CongTyAI\\all1" enable-role san-xuat'}},
        company,
    ) is None  # changes the team: the owner decides (on the web, PermissionRequest)


FORM = {
    "type": "object",
    "properties": {
        "kenh": {"type": "string", "title": "Kênh", "enum": ["facebook", "tiktok"], "enumNames": ["Fanpage", "TikTok"]},
        "gio": {"type": "integer", "title": "Giờ đăng", "description": "0 đến 23"},
        "ghim": {"type": "boolean", "title": "Ghim bài"},
    },
    "required": ["kenh", "gio"],
}


def test_a_small_mcp_form_becomes_web_questions_and_back() -> None:
    qs = form_questions("all1-crm", "Chọn lịch đăng", FORM)
    assert [q["header"] for q in qs] == ["Biểu mẫu", "kenh", "gio", "ghim"]
    assert [o["label"] for o in qs[1]["options"]] == ["Fanpage", "TikTok"]
    assert qs[2]["question"] == "Giờ đăng (bắt buộc): 0 đến 23"
    answers = {
        qs[0]["question"]: "Gửi thông tin",
        qs[1]["question"]: "TikTok",
        qs[2]["question"]: "Điền ở ô ghi chú — Ghi chú: 20",
        qs[3]["question"]: "Có",
    }
    assert form_content(FORM, qs, answers) == {"action": "accept", "content": {"kenh": "tiktok", "gio": 20, "ghim": True}}
    assert form_content(FORM, qs, {**answers, qs[0]["question"]: "Từ chối"}) == {"action": "decline"}
    assert form_content(FORM, qs, {**answers, qs[2]["question"]: "Bỏ trống"}) is None  # required: the dialog asks
    assert form_content(FORM, qs, {**answers, qs[2]["question"]: "Điền ở ô ghi chú — Ghi chú: tám giờ"}) is None
    nested = {"type": "object", "properties": {"dia_chi": {"type": "object", "properties": {}}}}
    assert form_questions("x", "y", nested) is None
    big = {"type": "object", "properties": {f"o{i}": {"type": "string"} for i in range(4)}}
    assert form_questions("x", "y", big) is None


def test_waiting_in_desktop_is_noted_and_cleared(company: Path) -> None:
    db = company / ".memory" / "office_brain.db"
    process_hook_event(
        {"hook_event_name": "Notification", "session_id": "sid-ceo", "notification_type": "permission_prompt",
         "message": "Claude needs your permission to use Bash", "title": "Cần quyền"},
        company,
    )
    process_hook_event(
        {"hook_event_name": "Notification", "session_id": "sid-la", "notification_type": "idle_prompt", "message": "x"},
        company,
    )  # idle is not waiting for the owner
    conn = sqlite3.connect(str(db))
    notes = list_notices(conn, company)
    assert [(n["ten"], n["loai"], n["local_id"]) for n in notes] == [("CEO", "permission_prompt", "local_ceo-0001")]
    assert notes[0]["loai_ten"] == "Hộp xin quyền"
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=1)
    assert list_notices(conn, company, now=later) == []

    process_hook_event({"hook_event_name": "Stop", "session_id": "sid-ceo"}, company)  # the chat moved on
    assert list_notices(conn, company) == []
    clear_notice(db, "khong-co")  # nothing to clear: no error, no write
    conn.close()


def test_no_notice_when_the_web_already_shows_the_request(company: Path) -> None:
    from ai_office.memory_store import OfficeMemoryStore
    from ai_office.office_ops import OfficeOperationsEngine

    store = OfficeMemoryStore(db_path=company / ".memory" / "office_brain.db", office_root=company, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    ops.enqueue_question(session_id="sid-ceo", role_slug="ceo", role_title="CEO", questions=[
        {"question": "CEO xin chạy lệnh trên máy\nls", "header": "Xin quyền", "options": [{"label": "Cho phép một lần"}, {"label": "Từ chối"}]}
    ])
    store.close()
    process_hook_event(
        {"hook_event_name": "Notification", "session_id": "sid-ceo", "notification_type": "permission_prompt", "message": "m"},
        company,
    )
    conn = sqlite3.connect(str(company / ".memory" / "office_brain.db"))
    assert list_notices(conn, company) == []
    conn.close()


def test_settings_wire_every_waiting_point_and_upgrade_adds_them(tmp_path: Path) -> None:
    from ai_office.workspace_manager import (
        ELICITATION_MATCHER,
        NOTIFICATION_MATCHER,
        SHELL_TOOLS_MATCHER,
        _build_claude_settings,
        ensure_truc_ban_settings,
    )
    from ai_office.hooks.cho_chu import NOTIFICATION_MATCHER as HOOK_SIDE

    assert NOTIFICATION_MATCHER == HOOK_SIDE
    repo = Path(__file__).resolve().parents[1]
    built = _build_claude_settings(repo, tmp_path / "ws")
    assert SHELL_TOOLS_MATCHER in [g["matcher"] for g in built["hooks"]["PreToolUse"]]
    assert built["hooks"]["Elicitation"][0]["matcher"] == ELICITATION_MATCHER
    assert built["hooks"]["Notification"][0]["matcher"] == NOTIFICATION_MATCHER

    ws = tmp_path / "cu"
    (ws / ".claude").mkdir(parents=True)
    hooks = {k: v for k, v in built["hooks"].items() if k not in ("Elicitation", "Notification")}
    hooks["PreToolUse"] = [g for g in hooks["PreToolUse"] if g.get("matcher") != SHELL_TOOLS_MATCHER]
    (ws / ".claude" / "settings.json").write_text(json.dumps({**built, "hooks": hooks}, ensure_ascii=False), encoding="utf-8")
    assert ensure_truc_ban_settings(ws, repo) is True
    after = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))["hooks"]
    assert SHELL_TOOLS_MATCHER in [g["matcher"] for g in after["PreToolUse"]]
    assert after["Elicitation"] and after["Notification"]


def test_api_lists_what_waits_in_desktop(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = Path(init_company_workspace(
        slug="cc", display_name="CC", workspace_path=tmp_path / "cc", industry_template="b2b-dich-vu", engine_root=eng
    )["workspace_path"])
    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        assert client.get("/api/v5/cho-chu").json() == {"ok": True, "cho": []}
        record_notice(ws / ".memory" / "office_brain.db", session_id="s1", kind="elicitation_url_dialog", message="Đăng nhập")
        body = client.get("/api/v5/cho-chu").json()
        assert [(c["loai_ten"], c["noi_dung"], c["link"]) for c in body["cho"]] == [("Đăng nhập qua trình duyệt", "Đăng nhập", "")]


@pytest.mark.parametrize(
    "command",
    [
        "Get-Content nhat-ky\\runtime\\pixel-3100.out.log",
        "cat nhat-ky/runtime/pixel-3100.out.log",
        "Get-Content NHAT-KY\\Runtime\\PIXEL-3100.OUT.LOG -Tail 5",
        "cat nhat-ky\\runtime/pixel-3100.err.log",
        'Get-Content "{root}\\nhat-ky\\runtime\\pixel-3100.out.log"',
        "Get-Content nhat-ky/runtime/pixel-*.log",
    ],
)
def test_pixel_runtime_logs_are_not_auto_allowed(company: Path, command: str) -> None:
    (company / "nhat-ky" / "runtime").mkdir(parents=True, exist_ok=True)
    assert not readonly_shell_command(command.format(root=company), company)


def test_other_reads_stay_auto_allowed_next_to_pixel_logs(company: Path) -> None:
    (company / "ops").mkdir(exist_ok=True)
    assert readonly_shell_command("cat ops/STATE.md", company)
    # Round 1: nothing under nhat-ky/ is read as content without asking (cat on a listing of it is a prompt too).
    assert not readonly_shell_command("cat nhat-ky/runtime/core-8080.out.log", company)


@pytest.mark.parametrize(
    "command",
    [
        "Get-ChildItem nhat-ky/runtime | Get-Content",
        "grep -r token nhat-ky",
        "grep -rn token .",
        "rg token",
        "Select-String token -Path nhat-ky\\runtime\\*",
        "Get-ChildItem . -Recurse | Select-String token",
        "cat nhat-ky/ghi-chu.md",
        "Get-Content -Recurse ops",
        "grep -n token ops",
        "Get-ChildItem ops | Get-Content",
        "findstr /s token *.md",
        "ls | head -5",
    ],
)
def test_content_readers_cannot_sweep_folders_or_pipes(company: Path, command: str) -> None:
    (company / "nhat-ky" / "runtime").mkdir(parents=True, exist_ok=True)
    (company / "ops").mkdir(exist_ok=True)
    assert not readonly_shell_command(command, company)


@pytest.mark.parametrize(
    "command",
    [
        "cat ops/STATE.md",
        "grep -n DUYỆT ops/DECISIONS.md",
        "ls nhat-ky",
        "Get-ChildItem ops",
        "Get-ChildItem nhat-ky\\runtime",
        "rg -n DUYỆT ops/DECISIONS.md",
        "Get-Content ops\\STATE.md | Select-Object -First 5",
    ],
)
def test_listings_and_named_file_reads_stay_auto_allowed(company: Path, command: str) -> None:
    (company / "nhat-ky" / "runtime").mkdir(parents=True, exist_ok=True)
    (company / "ops").mkdir(exist_ok=True)
    assert readonly_shell_command(command, company)


@pytest.mark.parametrize(
    "command",
    [
        "Get-Content -Path:nhat-ky\\runtime\\x",
        "Get-Content -Path:'nhat-ky'\\runtime\\x",
        "cat n*/runtime/p*",
        "cat nhat-k[y]/runtime/p*",
        "sls token nhat-ky.\\runtime\\p*",
        "cat nhat-ky./runtime/p*",
        "cat NHAT-K~1/runtime/p*",
        "cat *",
        "grep token *",
        "cat .memory/office_brain.db",
        "Get-Content -Path:.memory\\office_brain.db",
        "cat ../ngoai.txt",
    ],
)
def test_content_readers_reject_hidden_spellings_and_wildcards(company: Path, command: str) -> None:
    (company / "nhat-ky" / "runtime").mkdir(parents=True, exist_ok=True)
    (company / "nhat-ky" / "runtime" / "pixel-3100.out.log").write_text("x", encoding="utf-8")
    (company / ".memory").mkdir(exist_ok=True)
    (company / ".memory" / "office_brain.db").write_text("x", encoding="utf-8")
    assert not readonly_shell_command(command, company)


def test_content_readers_still_read_plain_named_files(company: Path) -> None:
    (company / "ops").mkdir(exist_ok=True)
    for name in ("STATE.md", "DECISIONS.md"):
        (company / "ops" / name).write_text("x", encoding="utf-8")
    for command in ("cat ops/STATE.md", "grep -n DUYỆT ops/DECISIONS.md", "Get-Content ops\\STATE.md | Select-Object -First 5",
                    "Get-Content -Path:ops\\STATE.md -TotalCount 5", "head -n 5 ops/STATE.md"):
        assert readonly_shell_command(command, company), command


@pytest.mark.parametrize(
    "command",
    [
        "Get-Content -Path ops\\STATE.md,nhat-ky\\runtime\\other.txt",
        "cat ops/STATE.md,nhat-ky/runtime/other.txt",
        "cat ops/STATE.md,lnk/runtime/other.txt",
        "grep --file=nhat-ky/runtime/other.txt ops/STATE.md",
    ],
)
def test_content_readers_reject_comma_lists_and_flag_equals_values(company: Path, command: str) -> None:
    (company / "ops").mkdir(exist_ok=True)
    (company / "ops" / "STATE.md").write_text("x", encoding="utf-8")
    (company / "nhat-ky" / "runtime").mkdir(parents=True, exist_ok=True)
    (company / "nhat-ky" / "runtime" / "other.txt").write_text("x", encoding="utf-8")
    assert not readonly_shell_command(command, company)


@pytest.mark.parametrize(
    "command",
    [
        "grep -fnhat-ky/runtime/other.txt ops/STATE.md",
        "grep -flnk/runtime/other.txt ops/STATE.md",
        "grep -f./lnk/runtime/other.txt ops/STATE.md",
        "grep -flnk\\runtime\\other.txt ops/STATE.md",
    ],
)
def test_content_readers_reject_short_flag_with_attached_path(company: Path, command: str) -> None:
    (company / "ops").mkdir(exist_ok=True)
    (company / "ops" / "STATE.md").write_text("x", encoding="utf-8")
    (company / "nhat-ky" / "runtime").mkdir(parents=True, exist_ok=True)
    (company / "nhat-ky" / "runtime" / "other.txt").write_text("x", encoding="utf-8")
    assert not readonly_shell_command(command, company)
