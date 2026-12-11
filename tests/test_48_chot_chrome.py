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
    _viet_lo_that(root)
    return root


def _viet_lo_that(root: Path) -> None:
    """Lô bài thật B0..B4 (không tệp): hook đối chiếu mỗi bài của lượt với lô bài lúc ghi."""
    lo = root / "campaigns" / "tuan-2026-12-14" / "lo-bai.json"
    lo.parent.mkdir(parents=True, exist_ok=True)
    bai = [
        {"ma_bai": f"B{i}", "gio_dang": f"2026-12-17T{18 + i}:00:00+07:00", "loai": "cau-hoi-meo", "mau": "xanh",
         "vi_sao": "mẹo", "chu_thich": f"Mẹo số {i}", "tep": [], "co_ai": False, "co_nguoi_ai": False, "ma_phieu": ""}
        for i in range(5)
    ]
    lo.write_text(json.dumps({"bai": bai}, ensure_ascii=False), encoding="utf-8")


def _that(root: Path, ma_bai: str) -> str:
    """Mã băm thật của bài trong lô tuần 14/12."""
    from ai_office.bai_tuan import content_hash, load_week

    return next(content_hash(root, b) for b in load_week(root, datetime(2026, 12, 14).date()) if b.ma_bai == ma_bai)


def _db(root: Path) -> sqlite3.Connection:
    return sqlite3.connect(str(root / ".memory" / "office_brain.db"))


def _duyet(root: Path, ma_bai: str = "B1", ma_bam: str | None = None, hanh_dong: str = "dong_y") -> None:
    """ma_bam None: mã băm thật của bài trong lô."""
    c = _db(root)
    so_duyet.record(c, ma_bai=ma_bai, ma_bam=ma_bam if ma_bam is not None else _that(root, ma_bai), hanh_dong=hanh_dong)
    c.close()


def _luot(root: Path, loai: str = "hen-gio", bai=(("B1", None),), het_han: datetime = SAU) -> None:
    """Mã băm None trong `bai`: mã băm thật của bài trong lô."""
    luot_hen_gio.ghi_luot(
        root, loai=loai, bai=[{"ma_bai": a, "ma_bam": b if b is not None else _that(root, a)} for a, b in bai],
        het_han=het_han,
    )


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


def test_gif_export_and_unknowns_denied_for_social_and_need_round_for_dang_bai(company):
    for tool, kw in [("cong_cu_la", {}), ("computer", {"action": "Type"}), ("computer", {"action": "right_click"})]:
        out = _call(company, "s-social", tool, **kw)
        assert _quyet_dinh(out) == "deny" and "Chỉ vai Đăng bài" in _ly_do(out)
        out = _call(company, "s-dang", tool, **kw)
        assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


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
        _duyet(company, f"B{i}")
    _luot(company, bai=[(f"B{i}", None) for i in range(4)])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "allow"


def test_empty_round_is_denied(company):
    _luot(company, bai=())
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_round_with_undone_approval_is_denied(company):
    _duyet(company)
    c = _db(company)
    so_duyet.record(c, ma_bai="B1", ma_bam=_that(company, "B1"), hanh_dong="hoan_tac")
    c.close()
    _luot(company)
    out = _call(company, "s-dang", "form_input")
    assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


def test_round_whose_content_changed_is_denied(company):
    _duyet(company, "B1", "h-cu")
    _luot(company, bai=[("B1", "h-moi")])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


def test_round_needs_every_post_approved(company):
    _duyet(company, "B1")
    _luot(company, bai=[("B1", None), ("B2", None)])
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"
    _duyet(company, "B2")
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "allow"
    c = _db(company)
    so_duyet.record(c, ma_bai="B2", ma_bam=_that(company, "B2"), hanh_dong="bo")
    c.close()
    assert _quyet_dinh(_call(company, "s-dang", "form_input")) == "deny"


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
        ("https://business.facebook.com/", "allow"),
        ("https://business.facebook.com/settings", "deny"),
        ("https://business.facebook.com/latest/settings/x", "deny"),
        ("https://business.facebook.com/security", "deny"),
        ("https://business.facebook.com/billing_hub", "deny"),
        ("https://business.facebook.com/payments/x", "deny"),
        ("https://business.facebook.com/ads/manager", "deny"),
        ("https://business.facebook.com/adsmanager", "deny"),
        ("https://www.facebook.com/permalink.php?story_fbid=1", "allow"),
        ("https://www.facebook.com/story.php?id=1", "allow"),
        ("https://www.facebook.com/reel/123", "allow"),
        ("https://m.facebook.com/watch/?v=1", "allow"),
        ("https://www.facebook.com/photo?fbid=1", "allow"),
        ("https://www.facebook.com/tuan.page/posts/123", "allow"),
        ("https://m.facebook.com/tuan.page/videos/123", "allow"),
        ("https://www.facebook.com/tuan.page", "deny"),
        ("https://m.facebook.com/", "deny"),
        ("https://www.facebook.com/sharer/sharer.php?u=x", "deny"),
        ("https://www.facebook.com/dialog/share", "deny"),
        ("https://www.facebook.com/settings", "deny"),
        ("https://www.facebook.com/settings/posts/1", "deny"),
        ("https://www.facebook.com/security/2fac", "deny"),
        ("https://m.facebook.com/privacy/x", "deny"),
        ("https://www.facebook.com/password/change", "deny"),
        ("https://www.facebook.com/payments/x", "deny"),
        ("https://www.facebook.com/adsmanager/x", "deny"),
        ("https://www.facebook.com/ads/x", "deny"),
        ("https://www.facebook.com//settings", "deny"),
        ("https://www.facebook.com/a/../Settings", "deny"),
        ("https://www.facebook.com/\\settings", "deny"),
        ("https://www.facebook.com/%5Csettings", "deny"),
        ("https://evil.com\\@business.facebook.com/", "deny"),
        ("https://business.facebook.com@evil.com/", "deny"),
        ("https://user:pw@business.facebook.com/", "deny"),
        ("https://business.facebook.com/lat est", "deny"),
        ("https://business.facebook.com/\x07x", "deny"),
        ("https://evil.example.com/", "deny"),
        ("https://facebook.com.evil.com/", "deny"),
        ("https://evil.com/?u=business.facebook.com", "deny"),
        ("ftp://business.facebook.com/", "deny"),
        ("file:///c:/x", "deny"),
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
    assert _quyet_dinh(_call(company, "s-social", "navigate", url="example.com/x")) == "allow"
    assert _quyet_dinh(_call(company, "s-social", "navigate", url="localhost:3000/a")) == "deny"  # máy này: vòng sửa cuối
    assert _quyet_dinh(_call(company, "s-social", "navigate", url="back")) == "allow"


@pytest.mark.parametrize(
    "url",
    ["javascript:alert(1)", "file:///c:/x", "https://evil.com\\@business.facebook.com/", "https://u:p@example.com/", "https://a.com/x y", ""],
)
def test_navigate_universal_checks_apply_to_every_role(company, url):
    assert _quyet_dinh(_call(company, "s-social", "navigate", url=url)) == "deny"
    assert _quyet_dinh(_call(company, "khong-co", "navigate", url=url)) == "deny"


def _batch(*steps):
    return {"actions": [{"name": n, "input": i} for n, i in steps]}


def test_batch_navigate_steps_are_checked(company):
    bad = _batch(("navigate", {"url": "https://evil.com/"}), ("computer", {"action": "left_click"}))
    out = _call(company, "s-dang", "browser_batch", **bad)
    assert _quyet_dinh(out) == "deny" and "Facebook" in _ly_do(out)
    out = _call(company, "s-social", "browser_batch", **_batch(("navigate", {"url": "javascript:alert(1)"})))
    assert _quyet_dinh(out) == "deny"
    out = _call(company, "s-dang", "browser_batch", **_batch(("navigate", {"url": "https://www.facebook.com/settings"})))
    assert _quyet_dinh(out) == "deny"
    ok = _batch(("navigate", {"url": "https://business.facebook.com/latest/posts"}), ("computer", {"action": "left_click"}))
    assert _quyet_dinh(_call(company, "s-dang", "browser_batch", **ok)) == "allow"
    assert not (company / ".memory" / "khoa-chrome.json").exists() or _lock(company)["session_id"] == "s-dang"


def test_batch_with_type_needs_round(company):
    out = _call(company, "s-dang", "browser_batch", **_batch(("computer", {"action": "type"})))
    assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)
    out = _call(company, "s-social", "browser_batch", **_batch(("computer", {"action": "type"})))
    assert _quyet_dinh(out) == "deny" and "Chỉ vai Đăng bài" in _ly_do(out)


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
    assert chrome[0]["hooks"][0]["timeout"] == 30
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


# ---------- vòng sửa 2: địa chỉ không có "://" ----------


@pytest.mark.parametrize(
    "url", ["javascript:0", "javascript:1/alert(document.domain)//", "data:1/html,hi", "tel:1234", "JAVASCRIPT:1/x"]
)
def test_schemeless_non_http_schemes_denied_for_every_role(company, url):
    assert _quyet_dinh(_call(company, "s-social", "navigate", url=url)) == "deny"
    assert _quyet_dinh(_call(company, "s-dang", "navigate", url=url)) == "deny"
    assert _quyet_dinh(_call(company, "s-social", "browser_batch", **_batch(("navigate", {"url": url})))) == "deny"


@pytest.mark.parametrize("url", ["example.com:8080/x", "shop.vn:443"])
def test_schemeless_host_port_still_allowed_for_social(company, url):
    assert _quyet_dinh(_call(company, "s-social", "navigate", url=url)) == "allow"


@pytest.mark.parametrize("url", ["localhost:3000/a", "LOCALHOST:3000"])
def test_schemeless_localhost_denied_for_social(company, url):
    assert _quyet_dinh(_call(company, "s-social", "navigate", url=url)) == "deny"


@pytest.mark.parametrize("url", ["BACK", "Forward", " back", "back ", "FORWARD"])
def test_only_exact_lowercase_back_forward_are_history(company, url):
    assert _quyet_dinh(_call(company, "s-dang", "navigate", url=url)) == "deny"


# ---------- Task 4c: gắn tệp vào trình soạn Business Suite (đoạn mã đã duyệt + tệp theo mã băm) ----------

import hashlib  # noqa: E402

from ai_office.chrome_ma_duyet import DOAN_AN_O, DOAN_CHAN, DOAN_DOC, DOAN_NAP_PHAN, MA_DA_DUYET, ma_bam_doan_ma  # noqa: E402


def _tep(root: Path, rel: str = "media/a.png", data: bytes = b"anh-that-da-duyet") -> dict:
    p = root / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return {"duong": rel, "sha256": hashlib.sha256(data).hexdigest()}


def _luot_tep(root: Path, teps, het_han: datetime = SAU) -> None:
    """Lượt có tệp, kèm lô bài tuần và lời đồng ý thật (hook kiểm tệp cũng đối chiếu bản chủ đã duyệt)."""
    from ai_office.bai_tuan import content_hash, load_week

    lo = root / "campaigns" / "tuan-2026-12-14" / "lo-bai.json"
    lo.parent.mkdir(parents=True, exist_ok=True)
    lo.write_text(
        json.dumps(
            {"tuan": "2026-12-14", "bai": [{
                "ma_bai": "B1", "gio_dang": "2026-12-17T20:00:00+07:00", "loai": "anh-san-pham", "mau": "xanh",
                "vi_sao": "mẹo", "chu_thich": "Mẹo phối đồ", "tep": [t["duong"] for t in teps], "co_ai": False,
                "co_nguoi_ai": False, "ma_phieu": "P1"}]},
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )
    bai = load_week(root, datetime(2026, 12, 14).date())[0]
    ma_bam = content_hash(root, bai)
    _duyet(root, "B1", ma_bam)
    luot_hen_gio.ghi_luot(
        root, loai="hen-gio", bai=[{"ma_bai": "B1", "ma_bam": ma_bam, "tep": list(teps)}], het_han=het_han
    )


def _js(root: Path, sid: str, text) -> dict:
    return _call(root, sid, "javascript_tool", action="javascript_exec", text=text)


def _up(root: Path, sid: str, paths) -> dict:
    return _call(root, sid, "file_upload", paths=paths, ref="ref_1")


def test_hash_normalises_line_endings_and_trailing_space():
    a = "x = 1;\n  y = 2;  \n"
    assert ma_bam_doan_ma(a) == ma_bam_doan_ma("x = 1;\r\n  y = 2;\t\r\n\n") == ma_bam_doan_ma("\n" + a.replace("\n", "\r"))
    assert ma_bam_doan_ma(a) != ma_bam_doan_ma("x = 1;\n y = 2;\n")
    assert len(ma_bam_doan_ma(a)) == 64
    assert MA_DA_DUYET == frozenset({ma_bam_doan_ma(x) for x in (DOAN_CHAN, DOAN_DOC, DOAN_NAP_PHAN, DOAN_AN_O)})
    assert DOAN_DOC == "({events: window.__vpai.events, n: window.__vpai.captured.length})"
    assert "removeAttribute('aria-label')" in DOAN_CHAN and "removeAttribute('data-vpai')" in DOAN_CHAN


def test_approved_snippet_allowed_inside_round(company):
    _duyet(company)
    _luot(company)
    assert _quyet_dinh(_js(company, "s-dang", DOAN_CHAN)) == "allow"
    assert _quyet_dinh(_js(company, "s-dang", DOAN_DOC)) == "allow"
    assert _quyet_dinh(_js(company, "s-dang", DOAN_AN_O)) == "allow"


def test_doan_an_o_chi_giau_hai_o_tam():
    assert "input[data-vpai], input[data-vpai-phan]" in DOAN_AN_O
    assert "display = 'none'" in DOAN_AN_O and "pointerEvents = 'none'" in DOAN_AN_O
    for cam in ("click", "fetch", "value", "files", "remove"):
        assert cam not in DOAN_AN_O, cam


def test_approved_snippet_with_crlf_and_trailing_spaces_allowed(company):
    _duyet(company)
    _luot(company)
    doi = "\r\n".join(line + "   " for line in DOAN_CHAN.split("\n")) + "\r\n"
    assert _quyet_dinh(_js(company, "s-dang", doi)) == "allow"


def test_snippet_with_one_char_changed_denied(company):
    _duyet(company)
    _luot(company)
    out = _js(company, "s-dang", DOAN_CHAN.replace("vpai-file-input", "vpai-file-inpuT", 1))
    assert _quyet_dinh(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)
    out = _js(company, "s-dang", DOAN_DOC + "; fetch('x')")
    assert _quyet_dinh(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)


@pytest.mark.parametrize("text", [None, 123, ["x"], {}])
def test_snippet_missing_or_not_string_denied(company, text):
    _duyet(company)
    _luot(company)
    out = _js(company, "s-dang", text)
    assert _quyet_dinh(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)
    out = _call(company, "s-dang", "javascript_tool", action="javascript_exec")
    assert _quyet_dinh(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)


def test_approved_snippet_outside_round_denied(company):
    out = _js(company, "s-dang", DOAN_CHAN)
    assert _quyet_dinh(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


def test_approved_snippet_from_social_denied(company):
    _duyet(company)
    _luot(company)
    out = _js(company, "s-social", DOAN_CHAN)
    assert _quyet_dinh(out) == "deny" and "Chỉ vai Đăng bài" in _ly_do(out)


def test_file_upload_right_file_allowed(company):
    _duyet(company)
    _luot_tep(company, [_tep(company)])
    assert _quyet_dinh(_up(company, "s-dang", [str(company / "media" / "a.png")])) == "allow"
    for rel in ("media/a.png", "./media/a.png", "media\\a.png"):
        assert _quyet_dinh(_up(company, "s-dang", [rel])) == "deny", rel


def test_file_upload_changed_byte_denied(company):
    _duyet(company)
    _luot_tep(company, [_tep(company)])
    (company / "media" / "a.png").write_bytes(b"anh-that-da-duyeT")
    out = _up(company, "s-dang", [str(company / "media" / "a.png")])
    # Từ vòng sửa cuối, mọi lần ghi đối chiếu cả lượt với lô bài nên bị chặn sớm hơn, vẫn vì mã băm tệp.
    assert _quyet_dinh(out) == "deny" and "khác mã băm" in _ly_do(out)


def test_file_upload_two_paths_denied(company):
    _duyet(company)
    t1, t2 = _tep(company, "media/a.png"), _tep(company, "media/b.png", b"b")
    _luot_tep(company, [t1, t2])
    out = _up(company, "s-dang", [str(company / "media" / "a.png"), str(company / "media" / "b.png")])
    assert _quyet_dinh(out) == "deny" and "đúng một đường dẫn" in _ly_do(out)
    for bad in ([], "media/a.png", [1], None):
        assert _quyet_dinh(_up(company, "s-dang", bad)) == "deny"


def test_file_upload_file_not_in_round_denied(company):
    _duyet(company)
    _luot_tep(company, [_tep(company)])
    _tep(company, "media/khac.png", b"khac")
    out = _up(company, "s-dang", [str(company / "media" / "khac.png")])
    assert _quyet_dinh(out) == "deny" and "không có trong lượt" in _ly_do(out)


def test_file_upload_round_without_tep_denied(company):
    _duyet(company)
    _luot(company)
    _tep(company)
    out = _up(company, "s-dang", [str(company / "media" / "a.png")])
    assert _quyet_dinh(out) == "deny" and "không có trong lượt" in _ly_do(out)


def test_file_upload_outside_root_denied(company, tmp_path):
    _duyet(company)
    ngoai = tmp_path / "ngoai.png"
    ngoai.write_bytes(b"x")
    sha = hashlib.sha256(b"x").hexdigest()
    _luot_tep(company, [{"duong": "../ngoai.png", "sha256": sha}, {"duong": str(ngoai), "sha256": sha}])
    for p in (str(ngoai), str(company / ".." / "ngoai.png"), "../ngoai.png", str(company / "media" / ".." / ".." / "ngoai.png")):
        out = _up(company, "s-dang", [p])
        assert _quyet_dinh(out) == "deny", p
    assert "ngoài thư mục công ty" in _ly_do(_up(company, "s-dang", [str(ngoai)]))


def test_file_upload_over_9_5_mb_denied(company):
    _duyet(company)
    p = company / "media" / "lon.mp4"
    p.parent.mkdir(parents=True, exist_ok=True)
    with p.open("wb") as f:
        f.write(b"\0" * 9_961_473)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    _luot_tep(company, [{"duong": "media/lon.mp4", "sha256": sha}])
    out = _up(company, "s-dang", [str(p)])
    # Bỏ trần 9,5 MB (10/12/2026): tệp lớn hơn vẫn không gắn thẳng được, phải gắn bằng các phần đã chia.
    assert _quyet_dinh(out) == "deny" and "gắn bằng các phần mà dang_bai_luot trả về (mục phan)" in _ly_do(out)
    with p.open("wb") as f:
        f.write(b"\0" * 9_961_472)
    sha = hashlib.sha256(p.read_bytes()).hexdigest()
    _luot_tep(company, [{"duong": "media/lon.mp4", "sha256": sha}])
    assert _quyet_dinh(_up(company, "s-dang", [str(p)])) == "allow"


def test_file_upload_needs_round_and_dang_bai(company):
    t = _tep(company)
    p = str(company / "media" / "a.png")
    assert "chưa có lượt hẹn giờ đã duyệt" in _ly_do(_up(company, "s-dang", [p]))
    _duyet(company)
    _luot_tep(company, [t])
    out = _up(company, "s-social", [p])
    assert _quyet_dinh(out) == "deny" and "Chỉ vai Đăng bài" in _ly_do(out)


@pytest.mark.parametrize("tool", ["upload_image", "gif_creator"])
def test_upload_image_and_gif_denied_for_every_role(company, tool):
    _duyet(company)
    _luot_tep(company, [_tep(company)])
    for sid in ("s-dang", "s-social", "khong-co"):
        assert _quyet_dinh(_call(company, sid, tool, action="export", imageId="x")) == "deny"
        out = _call(company, sid, "browser_batch", **_batch((tool, {"action": "export"})))
        assert _quyet_dinh(out) == "deny"


def test_batch_with_bad_javascript_step_denied(company):
    _duyet(company)
    _luot(company)
    ok = _batch(("javascript_tool", {"action": "javascript_exec", "text": DOAN_CHAN}), ("computer", {"action": "left_click"}))
    assert _quyet_dinh(_call(company, "s-dang", "browser_batch", **ok)) == "allow"
    bad = _batch(
        ("javascript_tool", {"action": "javascript_exec", "text": DOAN_CHAN}),
        ("javascript_tool", {"action": "javascript_exec", "text": "document.title"}),
    )
    out = _call(company, "s-dang", "browser_batch", **bad)
    assert _quyet_dinh(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)


def test_batch_file_upload_step_is_checked(company):
    _duyet(company)
    _luot_tep(company, [_tep(company)])
    p = str(company / "media" / "a.png")
    ok = _batch(("file_upload", {"paths": [p], "ref": "r"}))
    assert _quyet_dinh(_call(company, "s-dang", "browser_batch", **ok)) == "allow"
    bad = _batch(("file_upload", {"paths": [p], "ref": "r"}), ("file_upload", {"paths": [p, p], "ref": "r"}))
    assert _quyet_dinh(_call(company, "s-dang", "browser_batch", **bad)) == "deny"


def test_doc_luot_with_tep_and_malformed_tep(company):
    t = _tep(company)
    _luot_tep(company, [t])
    d = luot_hen_gio.doc_luot(company, T1000)
    assert d["bai"] == [{"ma_bai": "B1", "ma_bam": d["bai"][0]["ma_bam"], "tep": [t]}]
    p = company / ".memory" / "luot-hen-gio.json"
    for tep in ("a.png", [{"duong": "a", "sha256": "abc"}], [{"duong": 1, "sha256": "0" * 64}], [{"sha256": "0" * 64}],
                [{"duong": "a", "sha256": "z" * 64}], ["x"], None):
        p.write_text(
            json.dumps({"loai": "hen-gio", "het_han": SAU.isoformat(), "bai": [{"ma_bai": "B1", "ma_bam": "h1", "tep": tep}]}),
            encoding="utf-8",
        )
        assert luot_hen_gio.doc_luot(company, T1000) is None, tep


def test_file_upload_files_key_denied_directly_and_in_batch(company):
    import base64

    _duyet(company)
    _luot_tep(company, [_tep(company)])
    p = str(company / "media" / "a.png")
    files = [{"data": base64.b64encode(b"NOT APPROVED CONTENT").decode(), "name": "a.png", "mimeType": "image/png"}]
    out = _call(company, "s-dang", "file_upload", paths=[p], files=files, ref="r")
    assert _quyet_dinh(out) == "deny" and "Chỉ được gửi đường dẫn tệp đã duyệt" in _ly_do(out)
    out = _call(company, "s-dang", "browser_batch", **_batch(("file_upload", {"paths": [p], "files": files, "ref": "r"})))
    assert _quyet_dinh(out) == "deny" and "Chỉ được gửi đường dẫn tệp đã duyệt" in _ly_do(out)
    out = _call(company, "s-dang", "file_upload", paths=[p], ref="r", them="x")
    assert _quyet_dinh(out) == "deny" and "Chỉ được gửi đường dẫn tệp đã duyệt" in _ly_do(out)
    assert _quyet_dinh(_call(company, "s-dang", "file_upload", paths=[p], ref="r", tabId=1)) == "allow"


def test_file_upload_drive_relative_and_rooted_paths_denied(company):
    _duyet(company)
    _luot_tep(company, [_tep(company)])
    a = company / "media" / "a.png"
    drive = a.drive
    sin_o = str(a)[len(drive):]  # có gốc, thiếu ổ đĩa
    for p in (drive + "media\a.png", sin_o, sin_o.replace("\\", "/")):
        assert _quyet_dinh(_up(company, "s-dang", [p])) == "deny", p
    assert _quyet_dinh(_up(company, "s-dang", [str(a)])) == "allow"


def test_file_upload_denied_in_go_khoi_lich_round_and_ghi_luot_refuses_it(company):
    t = _tep(company)
    p = str(company / "media" / "a.png")
    luot_hen_gio.ghi_luot(company, loai="go-khoi-lich", bai=[{"ma_bai": "B1", "ma_bam": "h1"}], het_han=SAU)
    path = company / ".memory" / "luot-hen-gio.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    d["bai"][0]["tep"] = [t]
    path.write_text(json.dumps(d), encoding="utf-8")
    c = _db(company)
    so_duyet.set_paused(c, True, "đi vắng")
    c.close()
    out = _up(company, "s-dang", [p])
    assert _quyet_dinh(out) == "deny" and "tạm dừng" in _ly_do(out)
    with pytest.raises(ValueError):
        luot_hen_gio.ghi_luot(
            company, loai="go-khoi-lich", bai=[{"ma_bai": "B1", "ma_bam": "h1", "tep": [t]}], het_han=SAU
        )
    luot_hen_gio.ghi_luot(company, loai="go-khoi-lich", bai=[{"ma_bai": "B1", "ma_bam": "h1", "tep": []}], het_han=SAU)


# ---------- vòng sửa cuối: chốt Chrome chặt bằng đường hợp tác (I2) ----------


def test_i2a_write_denied_when_batch_changed_after_approval(company):
    """Lượt mang mã băm cũ đã duyệt, nhưng AI sửa chú thích trong lô sau đó: không gõ được chữ mới."""
    _duyet(company)
    _luot(company)
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="type", text="Mẹo số 1")) == "allow"
    lo = company / "campaigns" / "tuan-2026-12-14" / "lo-bai.json"
    data = json.loads(lo.read_text(encoding="utf-8"))
    data["bai"][1]["chu_thich"] = "Giá sốc chỉ hôm nay, cam kết rẻ nhất"
    lo.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out = _call(company, "s-dang", "computer", T1005, action="type", text="Giá sốc chỉ hôm nay, cam kết rẻ nhất")
    assert _quyet_dinh(out) == "deny" and "B1" in _ly_do(out) and "không còn khớp" in _ly_do(out)
    out = _call(company, "s-dang", "form_input", T1005)
    assert _quyet_dinh(out) == "deny"


def test_i2a_write_denied_when_post_vanished_from_batch(company):
    _duyet(company, "B2")
    _luot(company, bai=[("B2", None)])
    lo = company / "campaigns" / "tuan-2026-12-14" / "lo-bai.json"
    data = json.loads(lo.read_text(encoding="utf-8"))
    data["bai"] = [b for b in data["bai"] if b["ma_bai"] != "B2"]
    lo.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    out = _call(company, "s-dang", "form_input")
    assert _quyet_dinh(out) == "deny" and "Không tìm thấy bài" in _ly_do(out)


def _canh_bao(root: Path, het_han: datetime) -> None:
    (root / ".memory" / "canh-bao-facebook.json").write_text(
        json.dumps({"luc": T1000.isoformat(), "het_han": het_han.isoformat(), "ly_do": "checkpoint"}), encoding="utf-8"
    )


@pytest.mark.parametrize("tool,inp", [("computer", {"action": "left_click"}), ("computer", {"action": "type", "text": "x"}),
                                      ("form_input", {}), ("select_browser", {})])
def test_i2b_click_and_write_denied_while_facebook_warning(company, tool, inp):
    _duyet(company)
    _luot(company)
    _canh_bao(company, T1000 + timedelta(hours=6))
    out = _call(company, "s-dang", tool, **inp)
    assert _quyet_dinh(out) == "deny" and "Facebook cảnh báo" in _ly_do(out)
    # đọc vẫn được
    assert _quyet_dinh(_call(company, "s-dang", "read_page")) == "allow"
    # hết hạn thì bấm, ghi lại được
    _canh_bao(company, T1000 - timedelta(minutes=1))
    assert _quyet_dinh(_call(company, "s-dang", tool, **inp)) == "allow"


def test_i2b_broken_warning_file_counts_as_warning(company):
    (company / ".memory" / "canh-bao-facebook.json").write_text("{hỏng", encoding="utf-8")
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="left_click")) == "deny"


def test_i2c_click_while_paused_needs_go_khoi_lich_round(company):
    c = _db(company)
    so_duyet.set_paused(c, True, "đi vắng")
    c.close()
    out = _call(company, "s-dang", "computer", action="left_click", ref="ref_9")
    assert _quyet_dinh(out) == "deny" and "tạm dừng" in _ly_do(out)
    _duyet(company)
    _luot(company)  # lượt hẹn giờ không đủ khi đang tạm dừng
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="left_click")) == "deny"
    _luot(company, loai="go-khoi-lich", bai=())
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="left_click")) == "allow"
    batch = _batch(("navigate", {"url": "https://business.facebook.com/latest/posts"}), ("computer", {"action": "left_click"}))
    assert _quyet_dinh(_call(company, "s-dang", "browser_batch", **batch)) == "allow"


def test_i2c_click_without_database_denied(company):
    (company / ".memory" / "office_brain.db").unlink()
    assert _quyet_dinh(_call(company, "s-dang", "computer", action="left_click")) == "deny"


@pytest.mark.parametrize(
    "url",
    [
        "http://127.0.0.1:3100/?the=tuan-nay",
        "http://localhost:3100/",
        "https://app.localhost/",
        "http://127.1:3100/",
        "http://2130706433/",
        "http://0x7f.0.0.1/",
        "http://0177.0.0.1/",
        "http://0.0.0.0:8080/",
        "http://[::1]:3100/",
        "http://[::ffff:127.0.0.1]/",
        "http://10.0.0.5/",
        "http://172.16.0.1/",
        "http://172.31.255.255/",
        "http://192.168.1.10/",
        "http://169.254.169.254/latest/meta-data",
        "https://ten-ngau-nhien.trycloudflare.com/?token=x",
        "https://TRYCLOUDFLARE.COM/",
        "http://1.2.3.08/",
        "localhost:3100",
        "127.0.0.1:3100/x",
    ],
)
def test_i2d_no_role_may_open_this_machine_lan_or_tunnel(company, url):
    for sid in ("s-ceo", "s-social", "s-dang", "khong-co"):
        out = _call(company, sid, "navigate", url=url)
        assert _quyet_dinh(out) == "deny", (sid, url)
    out = _call(company, "s-social", "browser_batch", **_batch(("navigate", {"url": url})))
    assert _quyet_dinh(out) == "deny"


@pytest.mark.parametrize("url", ["https://172.32.0.1/", "https://8.8.8.8/", "https://example.com/", "https://1.2.3.4/"])
def test_i2d_public_addresses_still_open_for_other_roles(company, url):
    assert _quyet_dinh(_call(company, "s-social", "navigate", url=url)) == "allow"


def test_i2d_configured_tunnel_host_denied(company, monkeypatch):
    import ai_office.tunnel as tunnel

    monkeypatch.setattr(tunnel, "read_tunnel_state", lambda *a, **k: {"public_url": "https://vanphong.shopcuatoi.vn"})
    for sid in ("s-ceo", "s-dang"):
        out = _call(company, sid, "navigate", url="https://VanPhong.ShopCuaToi.vn/?the=tuan-nay")
        assert _quyet_dinh(out) == "deny"
    assert _quyet_dinh(_call(company, "s-ceo", "navigate", url="https://shopcuatoi.vn/")) == "allow"
    monkeypatch.setattr(tunnel, "read_tunnel_state", lambda *a, **k: 1 / 0)
    assert _quyet_dinh(_call(company, "s-ceo", "navigate", url="https://shopcuatoi.vn/")) == "allow"


@pytest.mark.parametrize(
    "url,kq",
    [
        ("https://business.facebook.com/latest/settings", "deny"),
        ("https://business.facebook.com/latest/inbox/settings", "deny"),
        ("https://business.facebook.com/latest/billing_hub/accounts", "deny"),
        ("https://business.facebook.com/x/payments", "deny"),
        ("https://business.facebook.com/latest/ads", "deny"),
        ("https://business.facebook.com/a/b/adsmanager/c", "deny"),
        ("https://business.facebook.com/latest/security/x", "deny"),
        ("https://business.facebook.com/latest/Billing", "deny"),
        ("https://business.facebook.com/latest/composer/", "allow"),
        ("https://business.facebook.com/latest/content_calendar", "allow"),
        ("https://business.facebook.com/latest/posts/published_posts", "allow"),
        ("https://www.facebook.com/profile.php?id=1", "deny"),
        ("https://www.facebook.com/photo.php?fbid=1", "deny"),
        ("https://www.facebook.com/x.php/posts/1", "deny"),
        ("https://m.facebook.com/login.php", "deny"),
        ("https://www.facebook.com/permalink.php?story_fbid=1", "allow"),
        ("https://m.facebook.com/story.php?id=1", "allow"),
        ("https://www.facebook.com/tuan.page/posts/123", "allow"),
    ],
)
def test_i2e_facebook_path_rules(company, url, kq):
    assert _quyet_dinh(_call(company, "s-dang", "navigate", url=url)) == kq
