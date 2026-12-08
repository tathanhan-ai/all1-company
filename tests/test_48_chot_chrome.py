"""Chốt hook cho công cụ Chrome: vai, lượt hẹn giờ đã duyệt, khoá một đoạn chat, lỗi thì chặn (fanpage 1a, Task 4)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import luot_hen_gio, so_duyet
from ai_office.bai_tuan import VN_TZ
from ai_office.hooks import office_hook
from ai_office.hooks.cho_chu import chrome_action
from ai_office.hooks.office_hook import handle_chrome_tool, handle_pre_tool_use
from ai_office.workspace_manager import CHROME_TOOLS_MATCHER, _build_claude_settings

PRE = "mcp__claude-in-chrome__"
T1000 = datetime(2026, 12, 14, 10, 0, tzinfo=VN_TZ)
T1005 = datetime(2026, 12, 14, 10, 5, tzinfo=VN_TZ)
T1016 = datetime(2026, 12, 14, 10, 16, tzinfo=VN_TZ)
SAU = T1000 + timedelta(hours=2)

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


def _duyet(root: Path, ma_bai: str = "B1", ma_bam: str = "h1", hanh_dong: str = "dong_y") -> None:
    c = _db(root)
    so_duyet.record(c, ma_bai=ma_bai, ma_bam=ma_bam, hanh_dong=hanh_dong)
    c.close()


def _luot(root: Path, loai: str = "hen-gio", bai=(("B1", "h1"),), het_han: datetime = SAU) -> None:
    luot_hen_gio.ghi_luot(root, loai=loai, bai=[{"ma_bai": a, "ma_bam": b} for a, b in bai], het_han=het_han)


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


# ---------- vai ----------


def test_social_reads_but_cannot_write(company):
    assert _quyet_dinh(_call(company, "s-social", "read_page")) == "allow"
    out = _call(company, "s-social", "computer", action="type", text="x")
    assert _quyet_dinh(out) == "deny" and "Chỉ vai Đăng bài" in _ly_do(out)
    assert _quyet_dinh(_call(company, "s-social", "computer", action="left_click")) == "deny"


def test_unknown_session_is_read_only(company):
    assert _quyet_dinh(_call(company, "khong-co", "read_page")) == "allow"
    assert _quyet_dinh(_call(company, "khong-co", "form_input")) == "deny"


def test_dang_bai_click_needs_no_round(company):
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="left_click")) == "allow"


# ---------- lượt hẹn giờ ----------


def test_write_without_round_is_denied(company):
    out = _call(company, "s-dang", "computer", action="type", text="x")
    assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)
    assert not (company / ".memory" / "khoa-chrome.json").exists()


def test_write_with_live_approved_round_is_allowed(company):
    _duyet(company)
    _luot(company)
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="type", text="x")) == "allow"


def test_expired_round_is_denied(company):
    _duyet(company)
    _luot(company, het_han=T1000 - timedelta(minutes=1))
    out = _call(company, "s-dang", "form_input")
    assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


def test_broken_or_unknown_round_is_denied(company):
    _duyet(company)
    p = company / ".memory" / "luot-hen-gio.json"
    p.write_text("{không phải json", encoding="utf-8")
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"
    p.write_text(json.dumps({"loai": "la", "het_han": SAU.isoformat(), "bai": []}), encoding="utf-8")
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_round_of_five_posts_is_denied(company):
    for i in range(5):
        _duyet(company, f"B{i}", "h")
    _luot(company, bai=[(f"B{i}", "h") for i in range(5)])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_round_of_four_posts_is_allowed(company):
    for i in range(4):
        _duyet(company, f"B{i}", "h")
    _luot(company, bai=[(f"B{i}", "h") for i in range(4)])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "allow"


def test_empty_round_is_denied(company):
    _luot(company, bai=())
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_round_with_undone_approval_is_denied(company):
    _duyet(company)
    c = _db(company)
    so_duyet.record(c, ma_bai="B1", ma_bam="h1", hanh_dong="hoan_tac")
    c.close()
    _luot(company)
    out = _call(company, "s-dang", "form_input")
    assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


def test_round_whose_content_changed_is_denied(company):
    _duyet(company, "B1", "h-cu")
    _luot(company, bai=[("B1", "h-moi")])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_round_with_one_approved_among_unapproved_is_allowed(company):
    _duyet(company, "B1", "h1")
    _luot(company, bai=[("B1", "h1"), ("B2", "h2")])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "allow"


def test_paused_with_hen_gio_round_is_denied(company):
    _duyet(company)
    _luot(company)
    c = _db(company)
    so_duyet.set_paused(c, True, "đi vắng")
    c.close()
    out = _call(company, "s-dang", "form_input")
    assert _quyet_dinh(out) == "deny" and "tạm dừng" in _ly_do(out)


def test_paused_with_go_khoi_lich_round_is_allowed(company):
    _luot(company, loai="go-khoi-lich", bai=())
    c = _db(company)
    so_duyet.set_paused(c, True, "đi vắng")
    c.close()
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "allow"


def test_go_khoi_lich_round_does_not_allow_writing_when_not_paused(company):
    _luot(company, loai="go-khoi-lich", bai=())
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


# ---------- navigate ----------


@pytest.mark.parametrize(
    "url,kq",
    [
        ("https://business.facebook.com/latest/posts", "allow"),
        ("https://business.facebook.com/settings", "allow"),
        ("https://www.facebook.com/tuan.page", "allow"),
        ("https://m.facebook.com/", "allow"),
        ("https://www.facebook.com/settings", "deny"),
        ("https://www.facebook.com/settings/?tab=x", "deny"),
        ("https://www.facebook.com/security/2fac", "deny"),
        ("https://m.facebook.com/privacy/x", "deny"),
        ("https://www.facebook.com/password/change", "deny"),
        ("https://www.facebook.com/payments/x", "deny"),
        ("https://www.facebook.com/billing/x", "deny"),
        ("https://www.facebook.com/adsmanager/x", "deny"),
        ("https://www.facebook.com/ads/x", "deny"),
        ("https://www.facebook.com//settings", "deny"),
        ("https://www.facebook.com/a/../Settings", "deny"),
        ("https://evil.example.com/", "deny"),
        ("https://facebook.com.evil.com/", "deny"),
        ("https://evil.com/?u=business.facebook.com", "deny"),
        ("javascript:alert(1)", "deny"),
        ("", "deny"),
        ("back", "allow"),
        ("forward", "allow"),
    ],
)
def test_navigate_rules_for_dang_bai(company, url, kq):
    assert _quyet_dinh(_call(company, "s-dang", "navigate", url=url)) == kq


def test_navigate_is_read_for_other_sessions(company):
    assert _quyet_dinh(_call(company, "s-social", "navigate", url="https://example.com")) == "allow"


# ---------- khoá ----------


def test_lock_blocks_other_session_then_expires(company):
    assert _quyet_dinh(_call(company, "s-social", "read_page", T1000)) == "allow"
    assert _lock(company) == {"session_id": "s-social", "vai": "social", "luc": T1000.isoformat()}
    out = _call(company, "s-dang", "read_page", T1005)
    assert _quyet_dinh(out) == "deny" and "Một đoạn chat khác đang dùng Chrome" in _ly_do(out)
    assert _lock(company)["session_id"] == "s-social"  # bị chặn thì không lấy khoá
    assert _quyet_dinh(_call(company, "s-dang", "read_page", T1016)) == "allow"
    assert _lock(company)["session_id"] == "s-dang" and _lock(company)["luc"] == T1016.isoformat()


def test_holder_refreshes_lock(company):
    _call(company, "s-social", "read_page", T1000)
    _call(company, "s-social", "read_page", T1005)
    assert _lock(company)["luc"] == T1005.isoformat()
    # 10:16 là 11 phút sau lần gọi cuối: phiên khác vẫn bị chặn
    assert _quyet_dinh(_call(company, "s-dang", "read_page", T1016)) == "deny"


def test_denied_call_does_not_refresh_lock(company):
    _call(company, "s-social", "read_page", T1000)
    out = _call(company, "s-social", "form_input", T1005)  # bị chặn vì vai
    assert _quyet_dinh(out) == "deny"
    assert _lock(company)["luc"] == T1000.isoformat()


def test_denied_call_does_not_take_free_lock(company):
    out = _call(company, "s-social", "form_input", T1000)
    assert _quyet_dinh(out) == "deny"
    assert not (company / ".memory" / "khoa-chrome.json").exists()


def test_broken_lock_counts_as_free(company):
    (company / ".memory" / "khoa-chrome.json").write_text("{hỏng", encoding="utf-8")
    assert _quyet_dinh(_call(company, "s-dang", "read_page", T1000)) == "allow"
    assert _lock(company)["session_id"] == "s-dang"


def test_lock_applies_to_reads_of_dang_bai_too(company):
    _call(company, "s-dang", "read_page", T1000)
    assert _quyet_dinh(_call(company, "s-dang2", "read_page", T1005)) == "deny"


# ---------- lỗi thì chặn ----------


def test_unexpected_error_denies(company, monkeypatch):
    def hong(*a, **k):
        raise RuntimeError("hỏng bất ngờ")

    monkeypatch.setattr(luot_hen_gio, "doc_luot", hong)
    out = _call(company, "s-dang", "form_input")
    assert out is not None and _quyet_dinh(out) == "deny" and _ly_do(out)


def test_error_in_session_lookup_denies(company, monkeypatch):
    import ai_office.work_flow as wf

    monkeypatch.setattr(wf, "chat_of_session", lambda *a, **k: 1 / 0)
    out = _call(company, "s-social", "read_page")
    assert _quyet_dinh(out) == "deny"


def test_missing_database_denies_writing(company):
    (company / ".memory" / "office_brain.db").unlink()
    _luot(company)
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_nothing_written_under_claude_dir(company):
    _call(company, "s-social", "read_page")
    assert not (company / ".claude").exists()


# ---------- nối vào hook và cài đặt ----------


def test_pre_tool_use_routes_chrome_tools(company, tmp_path):
    out = handle_pre_tool_use(
        {"session_id": "s-social", "tool_name": PRE + "computer", "tool_input": {"action": "type"}},
        company,
        tmp_path / "state",
        pixel_url="",
    )
    assert out is not None and _quyet_dinh(out) == "deny"


def test_settings_have_chrome_group(tmp_path):
    settings = _build_claude_settings(tmp_path / "engine", tmp_path / "ws")
    groups = settings["hooks"]["PreToolUse"]
    chrome = [g for g in groups if g["matcher"] == CHROME_TOOLS_MATCHER]
    assert CHROME_TOOLS_MATCHER == "mcp__claude-in-chrome__.*" and len(chrome) == 1
    assert chrome[0]["hooks"][0]["timeout"] == 10
    shell = [g for g in groups if g["matcher"] == "Bash|PowerShell"][0]
    assert chrome[0]["hooks"][0]["command"] == shell["hooks"][0]["command"]


def test_round_file_roundtrip(company):
    _luot(company, loai="hen-gio", bai=[("B1", "h1")])
    d = luot_hen_gio.doc_luot(company, T1000)
    assert d["loai"] == "hen-gio" and d["bai"] == [{"ma_bai": "B1", "ma_bam": "h1"}]
    assert luot_hen_gio.doc_luot(company, SAU) is None
    assert not list((company / ".memory").glob("*.tmp"))
    with pytest.raises(ValueError):
        luot_hen_gio.ghi_luot(company, loai="la", bai=[], het_han=SAU)
