"""Chốt hook cho công cụ Chrome: vai, lượt hẹn giờ đã duyệt, khoá một đoạn chat, lỗi thì chặn (fanpage 1a, Task 4)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from ai_office import so_duyet
from ai_office.bai_tuan import VN_TZ
from ai_office.hooks import office_hook
from ai_office.hooks.cho_chu import chrome_action
from ai_office.hooks.office_hook import handle_chrome_tool, handle_pre_tool_use
from ai_office.workspace_manager import CHROME_TOOLS_MATCHER, _build_claude_settings

PRE = "mcp__claude-in-chrome__"
T1000 = datetime(2026, 12, 14, 10, 0, tzinfo=VN_TZ)
T1005 = datetime(2026, 12, 14, 10, 5, tzinfo=VN_TZ)
T1016 = datetime(2026, 12, 14, 10, 16, tzinfo=VN_TZ)

SO_PHIEN = """# Sổ phiên

## Đoạn chat đang dùng

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | local_ceo-0001 | s-ceo | theo gói | 2026-12-06 | ĐANG DÙNG |
| Social | thư mục thương hiệu | `social` | local_soc-0002 | s-social | sonnet | 2026-12-06 | ĐANG DÙNG |
| Đăng bài | thư mục thương hiệu | `dang-bai` | local_dang-0003 | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |
| Đăng bài 2 | thư mục thương hiệu | `dang-bai` | local_dang-0004 | s-dang2 | sonnet | 2026-12-06 | ĐANG DÙNG |
"""


@pytest.fixture()
def company(tmp_path: Path) -> Path:
    root = tmp_path / "all1"
    (root / "ops").mkdir(parents=True)
    (root / ".memory").mkdir()
    (root / "ops" / "so-phien.md").write_text(SO_PHIEN, encoding="utf-8")
    c = sqlite3.connect(str(root / ".memory" / "office_brain.db"))
    so_duyet.ensure_so_duyet_schema(c)
    c.close()
    return root


def _db(root: Path) -> sqlite3.Connection:
    return sqlite3.connect(str(root / ".memory" / "office_brain.db"))


def _call(root: Path, sid: str, tool: str, now: datetime = T1000, **tool_input) -> dict:
    return handle_chrome_tool({"session_id": sid, "tool_name": PRE + tool, "tool_input": tool_input}, root, now=now)


def _quyet_dinh(out: dict) -> str:
    return out["hookSpecificOutput"]["permissionDecision"]


def _ly_do(out: dict) -> str:
    return out["hookSpecificOutput"]["permissionDecisionReason"]


def _lock(root: Path) -> dict:
    return json.loads((root / ".memory" / "khoa-chrome.json").read_text(encoding="utf-8"))


# ---------- phân loại ----------


@pytest.mark.parametrize(
    "tool,inp,kq",
    [
        ("computer", {"action": "type", "text": "x"}, "ghi"),
        ("computer", {"action": "left_click_drag"}, "ghi"),
        ("computer", {"action": "double_click"}, "ghi"),
        ("computer", {"action": "triple_click"}, "ghi"),
        ("computer", {"action": "key", "text": "Enter"}, "ghi"),
        ("computer", {"action": "left_click"}, "bam"),
        ("computer", {"action": "screenshot"}, "doc"),
        ("computer", {"action": "scroll"}, "doc"),
        ("computer", {"action": "Type"}, "ghi"),
        ("computer", {"action": " LEFT_CLICK "}, "bam"),
        ("computer", {"action": "right_click"}, "ghi"),
        ("computer", {"action": "mot_hanh_dong_la"}, "ghi"),
        ("computer", {"action": None}, "ghi"),
        ("computer", {}, "ghi"),
        ("computer", {"action": "hover"}, "doc"),
        ("computer", {"action": "wait"}, "doc"),
        ("computer", {"action": "zoom"}, "doc"),
        ("computer", {"action": "scroll_to"}, "doc"),
        ("gif_creator", {"action": "export", "coordinate": [1, 2]}, "ghi"),
        ("gif_creator", {"action": "start_recording"}, "ghi"),
        ("cong_cu_la", {}, "ghi"),
        ("select_browser", {}, "bam"),
        ("switch_browser", {}, "bam"),
        ("Read_Page", {}, "doc"),
        ("find", {}, "doc"),
        ("get_page_text", {}, "doc"),
        ("read_console_messages", {}, "doc"),
        ("read_network_requests", {}, "doc"),
        ("list_connected_browsers", {}, "doc"),
        ("resize_window", {}, "doc"),
        ("tabs_create_mcp", {}, "doc"),
        ("tabs_close_mcp", {}, "doc"),
        ("form_input", {}, "ghi"),
        ("file_upload", {}, "ghi"),
        ("upload_image", {}, "ghi"),
        ("javascript_tool", {}, "ghi"),
        ("read_page", {}, "doc"),
        ("navigate", {"url": "https://x.vn"}, "doc"),
        ("tabs_context_mcp", {}, "doc"),
    ],
)
def test_chrome_action(tool, inp, kq):
    assert chrome_action(PRE + tool, inp) == kq
    assert chrome_action(tool, inp) == kq  # tên trần cũng được


def test_batch_takes_the_strongest_inner_action():
    inner = [{"name": "computer", "input": {"action": "screenshot"}}, {"name": "computer", "input": {"action": "type"}}]
    assert chrome_action(PRE + "browser_batch", {"actions": inner}) == "ghi"
    assert chrome_action(PRE + "browser_batch", {"actions": inner[:1]}) == "doc"
    assert chrome_action(PRE + "browser_batch", {"actions": "hỏng"}) == "ghi"
    assert chrome_action(PRE + "browser_batch", {"actions": [{"name": "gif_creator", "input": {}}]}) == "ghi"


# ---------- Chrome chỉ đọc cho mọi vai ----------

DOC_ONLY = "Chrome chỉ dùng để đọc; bài đăng đi qua CRM"
VAI = ["s-social", "s-dang", "s-ceo", "khong-co"]  # kể cả vai tên dang-bai và phiên không có trong sổ


@pytest.mark.parametrize("sid", VAI)
@pytest.mark.parametrize(
    "tool,kw",
    [
        ("computer", {"action": "left_click"}),
        ("computer", {"action": "type", "text": "x"}),
        ("computer", {"action": "Type"}),
        ("computer", {"action": "right_click"}),
        ("computer", {"action": "key", "text": "Enter"}),
        ("form_input", {}),
        ("file_upload", {}),
        ("upload_image", {}),
        ("javascript_tool", {}),
        ("gif_creator", {"action": "export", "coordinate": [5, 5]}),
        ("select_browser", {}),
        ("cong_cu_la", {}),
    ],
)
def test_click_and_write_denied_for_every_role(company, sid, tool, kw):
    out = _call(company, sid, tool, **kw)
    assert _quyet_dinh(out) == "deny" and DOC_ONLY in _ly_do(out)
    assert not (company / ".memory" / "khoa-chrome.json").exists()


@pytest.mark.parametrize("sid", VAI)
def test_read_allowed_for_every_role(company, sid):
    assert _quyet_dinh(_call(company, sid, "read_page")) == "allow"
    assert _quyet_dinh(_call(company, sid, "computer", action="screenshot")) == "allow"
    assert _quyet_dinh(_call(company, sid, "navigate", url="https://www.facebook.com/somepage")) == "allow"


def test_batch_with_click_or_type_denied_for_every_role(company):
    for sid in ("s-social", "s-dang"):
        for step in ({"action": "type"}, {"action": "left_click"}):
            out = _call(company, sid, "browser_batch", **_batch(("computer", step)))
            assert _quyet_dinh(out) == "deny" and DOC_ONLY in _ly_do(out)
    ok = _batch(("navigate", {"url": "https://example.com/"}), ("computer", {"action": "screenshot"}))
    assert _quyet_dinh(_call(company, "s-dang", "browser_batch", **ok)) == "allow"


def _batch(*steps):
    return {"actions": [{"name": n, "input": i} for n, i in steps]}


# ---------- navigate: kiểm URL cho mọi vai ----------

SACH = [
    "https://business.facebook.com/latest/posts",
    "https://www.facebook.com/somepage",
    "https://example.com/a?b=c",
    "example.com/x",
    "localhost:3000/a",
    "example.com:8080/x",
    "LOCALHOST:3000",
    "back",
    "forward",
]
BAN = [
    "javascript:alert(1)",
    "javascript:0",
    "javascript:1/alert(document.domain)//",
    "data:1/html,hi",
    "tel:1234",
    "JAVASCRIPT:1/x",
    "file:///c:/x",
    "ftp://example.com/",
    "https://evil.com\\@business.facebook.com/",
    "https://www.facebook.com/\\settings",
    "https://www.facebook.com/%5Csettings",
    "https://u:p@example.com/",
    "https://business.facebook.com@evil.com/",
    "https://a.com/x y",
    "https://a.com/\x07x",
    "//evil.com/x",
    "",
    " back",
    "back ",
]


@pytest.mark.parametrize("sid", ["s-social", "s-dang"])
@pytest.mark.parametrize("url", SACH)
def test_navigate_clean_urls_allowed(company, sid, url):
    assert _quyet_dinh(_call(company, sid, "navigate", url=url)) == "allow"


@pytest.mark.parametrize("sid", ["s-social", "s-dang", "khong-co"])
@pytest.mark.parametrize("url", BAN)
def test_navigate_bad_urls_denied(company, sid, url):
    assert _quyet_dinh(_call(company, sid, "navigate", url=url)) == "deny"


def test_only_exact_lowercase_back_forward_are_history():
    from ai_office.hooks.office_hook import _chrome_navigate_ly_do_cam

    assert _chrome_navigate_ly_do_cam("back") is None and _chrome_navigate_ly_do_cam("forward") is None
    # có khoảng trắng thì không phải lệnh lịch sử và bị kiểm URL (bị chặn); chữ hoa đi qua kiểm URL như tên miền thường
    assert _chrome_navigate_ly_do_cam(" back") is not None and _chrome_navigate_ly_do_cam("back ") is not None
    assert _chrome_navigate_ly_do_cam("BACK") is None  # "https://back": không phải lệnh lịch sử, chỉ là một tên miền chỉ đọc


def test_batch_navigate_steps_are_checked(company):
    for sid in ("s-social", "s-dang"):
        out = _call(company, sid, "browser_batch", **_batch(("navigate", {"url": "javascript:1/x"}), ("computer", {"action": "screenshot"})))
        assert _quyet_dinh(out) == "deny"


# ---------- khoá ----------


def test_lock_blocks_other_session_then_expires(company):
    assert _quyet_dinh(_call(company, "s-social", "read_page", T1000)) == "allow"
    assert _lock(company) == {"session_id": "s-social", "vai": "social", "luc": T1000.isoformat()}
    out = _call(company, "s-dang", "read_page", T1005)
    assert _quyet_dinh(out) == "deny" and "Một đoạn chat khác đang dùng Chrome" in _ly_do(out)
    assert _lock(company)["session_id"] == "s-social"
    assert _quyet_dinh(_call(company, "s-dang", "read_page", T1016)) == "allow"
    assert _lock(company)["session_id"] == "s-dang" and _lock(company)["luc"] == T1016.isoformat()


def test_holder_refreshes_lock(company):
    _call(company, "s-social", "read_page", T1000)
    _call(company, "s-social", "read_page", T1005)
    assert _lock(company)["luc"] == T1005.isoformat()
    assert _quyet_dinh(_call(company, "s-dang", "read_page", T1016)) == "deny"


def test_denied_call_does_not_refresh_lock(company):
    _call(company, "s-social", "read_page", T1000)
    out = _call(company, "s-social", "form_input", T1005)
    assert _quyet_dinh(out) == "deny"
    assert _lock(company)["luc"] == T1000.isoformat()


def test_denied_url_does_not_take_lock(company):
    assert _quyet_dinh(_call(company, "s-social", "navigate", T1000, url="javascript:0")) == "deny"
    assert not (company / ".memory" / "khoa-chrome.json").exists()


def test_broken_lock_counts_as_free(company):
    (company / ".memory" / "khoa-chrome.json").write_text("{hỏng", encoding="utf-8")
    assert _quyet_dinh(_call(company, "s-dang", "read_page", T1000)) == "allow"
    assert _lock(company)["session_id"] == "s-dang"


def test_lock_applies_to_every_role(company):
    _call(company, "s-dang", "read_page", T1000)
    assert _quyet_dinh(_call(company, "s-ceo", "read_page", T1005)) == "deny"


# ---------- lỗi thì chặn ----------


def test_unexpected_error_denies(company, monkeypatch):
    import ai_office.work_flow as wf

    monkeypatch.setattr(wf, "chat_of_session", lambda *a, **k: 1 / 0)
    out = _call(company, "s-social", "read_page")
    assert out is not None and _quyet_dinh(out) == "deny" and _ly_do(out)


def test_unwritable_lock_denies(company, monkeypatch):
    monkeypatch.setattr(office_hook.os, "replace", lambda *a, **k: (_ for _ in ()).throw(OSError("khóa hỏng")))
    assert _quyet_dinh(_call(company, "s-social", "read_page")) == "deny"


def test_nothing_written_under_claude_dir(company):
    _call(company, "s-social", "read_page")
    assert not (company / ".claude").exists()


def test_luot_hen_gio_module_is_gone():
    import importlib

    with pytest.raises(ImportError):
        importlib.import_module("ai_office.luot_hen_gio")


# ---------- nối vào hook và cài đặt ----------


def test_pre_tool_use_routes_chrome_tools(company, tmp_path):
    out = handle_pre_tool_use(
        {"session_id": "s-social", "tool_name": PRE + "computer", "tool_input": {"action": "type"}},
        company,
        tmp_path / "state",
        pixel_url="",
    )
    assert out is not None and _quyet_dinh(out) == "deny"


def test_settings_have_chrome_group_and_crm_key_deny(tmp_path):
    settings = _build_claude_settings(tmp_path / "engine", tmp_path / "ws")
    groups = settings["hooks"]["PreToolUse"]
    chrome = [g for g in groups if g["matcher"] == CHROME_TOOLS_MATCHER]
    assert CHROME_TOOLS_MATCHER == "mcp__claude-in-chrome__.*" and len(chrome) == 1
    assert chrome[0]["hooks"][0]["timeout"] == 30
    shell = [g for g in groups if g["matcher"] == "Bash|PowerShell"][0]
    assert chrome[0]["hooks"][0]["command"] == shell["hooks"][0]["command"]
    deny = settings["permissions"]["deny"]
    assert "Read(./.memory/crm-all1.bin)" in deny and "Edit(./.memory/crm-all1.bin)" in deny
    assert "Bash(rm -rf *)" in deny  # các mục cũ còn nguyên


def test_upgrade_merge_adds_crm_key_deny(tmp_path):
    from ai_office import workspace_manager as wm

    ws = tmp_path / "ws"
    (ws / ".claude").mkdir(parents=True)
    settings = _build_claude_settings(tmp_path / "engine", ws)
    old = json.loads(json.dumps(settings))
    old["permissions"]["deny"] = ["Bash(rm -rf *)", "Mục riêng của khách"]
    (ws / ".claude" / "settings.json").write_text(json.dumps(old), encoding="utf-8")
    assert wm.ensure_truc_ban_settings(ws, tmp_path / "engine") is True
    deny = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    assert "Read(./.memory/crm-all1.bin)" in deny and "Edit(./.memory/crm-all1.bin)" in deny and "Mục riêng của khách" in deny


# ---------- không bao giờ để lọt khi lỗi trước cổng ----------


def _event(sid: str, cwd: Path) -> dict:
    return {
        "hook_event_name": "PreToolUse", "session_id": sid, "tool_name": PRE + "read_page",
        "tool_input": {}, "cwd": str(cwd),
    }


def test_error_before_dispatch_denies(company, monkeypatch):
    import ai_office.desktop_notices as dn

    monkeypatch.setattr(dn, "clear_notice", lambda *a, **k: 1 / 0)
    out = office_hook.process_hook_event(_event("s-social", company), company)
    assert out is not None and _quyet_dinh(out) == "deny"


def test_error_creating_state_dir_denies(company, monkeypatch):
    real = Path.mkdir

    def hong(self, *a, **k):
        if self.name == "state":
            raise OSError("đĩa chỉ đọc")
        return real(self, *a, **k)

    monkeypatch.setattr(Path, "mkdir", hong)
    out = office_hook.process_hook_event(_event("s-social", company), company)
    assert out is not None and _quyet_dinh(out) == "deny"


def test_normal_event_goes_through_process_hook_event(company):
    out = office_hook.process_hook_event(_event("s-social", company), company)
    assert _quyet_dinh(out) == "allow"


def test_main_prints_deny_when_everything_breaks(company, monkeypatch, capsys):
    import io

    monkeypatch.setattr(office_hook, "process_hook_event", lambda *a, **k: 1 / 0)
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(_event("s-social", company))))
    with pytest.raises(SystemExit):
        office_hook.main()
    printed = json.loads(capsys.readouterr().out)
    assert printed["hookSpecificOutput"]["permissionDecision"] == "deny"


def test_main_prints_nothing_for_other_tools_on_error(company, monkeypatch, capsys):
    import io

    ev = {**_event("s-social", company), "tool_name": "Read"}
    monkeypatch.setattr(office_hook, "process_hook_event", lambda *a, **k: 1 / 0)
    monkeypatch.setattr("sys.stdin", io.StringIO(json.dumps(ev)))
    with pytest.raises(SystemExit):
        office_hook.main()
    assert capsys.readouterr().out == ""


# ---------- khoá CRM ngoài tầm AI (lệnh shell) ----------

KHOA_CRM = "Khoá CRM chỉ engine được dùng"


def _shell(root: Path, tool: str, command: str):
    return handle_pre_tool_use(
        {"session_id": "s-ceo", "tool_name": tool, "tool_input": {"command": command}, "cwd": str(root)},
        root,
        root / ".claude" / "state",
        pixel_url="",
    )


@pytest.mark.parametrize(
    "tool,command",
    [
        ("PowerShell", "Get-Content .memory\\crm-all1.bin"),
        ("Bash", "cat .memory/crm-all1.bin"),
        ("Bash", "CAT .MEMORY/CRM-ALL1.BIN"),
        ("PowerShell", "[Security.Cryptography.ProtectedData]::Unprotect($b, $null, 'CurrentUser')"),
        ("PowerShell", "Add-Type -AssemblyName System.Security; [System.Security.Cryptography.protecteddata]::unprotect($x)"),
        ("Bash", "echo DPAPI"),
        ("Bash", "ls; cat .memory/crm-all1.bin | base64"),
    ],
)
def test_shell_touching_crm_key_is_denied(company, tool, command):
    out = _shell(company, tool, command)
    assert out is not None and _quyet_dinh(out) == "deny" and KHOA_CRM in _ly_do(out)


def test_normal_readonly_shell_still_auto_allowed(company):
    (company / "ops" / "x.md").write_text("x", encoding="utf-8")
    out = _shell(company, "Bash", "cat ops/x.md")
    assert out is not None and _quyet_dinh(out) == "allow"
