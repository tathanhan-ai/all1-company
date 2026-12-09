"""Chỉ chủ duyệt trang wiki: AI không còn đường nào trong mã tự đổi trang sang `ĐÃ DUYỆT` hay nâng `VERIFIED`.

Đường duy nhất của chủ là nút Duyệt trên web (`/api/v4/wiki/approve`, `chi_chu`, xem test_53). Ở đây kiểm các đường
AI từng có: công cụ MCP `approve_wiki_page` (đã gỡ, hook và luật deny vẫn chặn tiến trình MCP cũ), lệnh
`ai-office approve-wiki` (chỉ người cài có mã chủ), lời gọi thẳng từ shell, và MCP `memory_remember` vào khoá `wiki:`.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.wiki_sync import ingest_canonical_wiki_page

MA_CHU = "ma-chu-thu-0123456789abcdef"
TRANG = "# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Gói Chốt Chủ: 7.700.000đ\n"
CONG_CU = "mcp__ai-office-memory__approve_wiki_page"


def _ho_so_may(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ma: str | None = MA_CHU) -> Path:
    """Thư mục người dùng giả, có (hoặc không) tệp mã chủ: test không bao giờ chạm tệp mã thật của máy."""
    profile = tmp_path / "ho-so-may"
    (profile / ".pixel-agents").mkdir(parents=True, exist_ok=True)
    if ma is not None:
        (profile / ".pixel-agents" / "standalone-token").write_text(ma + "\n", encoding="utf-8")
    monkeypatch.setattr(Path, "home", classmethod(lambda cls: profile))
    return profile


def _cong_ty(tmp_path: Path) -> Path:
    ws = tmp_path / "cong-ty"
    (ws / "wiki").mkdir(parents=True)
    (ws / "wiki" / "san-pham.md").write_text(TRANG, encoding="utf-8")
    return ws


def _store(ws: Path) -> OfficeMemoryStore:
    return OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)


# --- MCP ------------------------------------------------------------------------------------------------------------


def test_mcp_khong_con_cong_cu_duyet_wiki(tmp_path: Path) -> None:
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool

    assert "approve_wiki_page" not in {t["name"] for t in MCP_TOOLS_V3}
    ws = _cong_ty(tmp_path)
    store = _store(ws)
    try:
        ingest_canonical_wiki_page(store, ws / "wiki" / "san-pham.md", reset_unapproved=True)
        with pytest.raises(ValueError, match="Unknown MCP tool"):
            dispatch_tool(store, "approve_wiki_page", {"page_name": "san-pham.md"})
        assert "CHƯA DUYỆT" in (ws / "wiki" / "san-pham.md").read_text(encoding="utf-8")
        assert dispatch_tool(store, "memory_recall", {"query": "7.700.000", "verified_only": True})["count"] == 0
    finally:
        store.close()


@pytest.mark.parametrize("khoa", ["wiki:san-pham", "Wiki:San-Pham", "wiki:sản-phẩm", "WIKI:ho-so-doanh-nghiep"])
def test_memory_remember_khong_ghi_vao_khoa_trang_wiki(tmp_path: Path, khoa: str) -> None:
    """`memory_remember` ghi mặc định VERIFIED: ghi vào khoá `wiki:` là tự nâng trang lên VERIFIED, nên bị từ chối."""
    from ai_office.mcp_server import dispatch_tool

    ws = _cong_ty(tmp_path)
    store = _store(ws)
    try:
        ingest_canonical_wiki_page(store, ws / "wiki" / "san-pham.md", reset_unapproved=True)
        res = dispatch_tool(
            store,
            "memory_remember",
            {"title": "Wiki chuẩn: san-pham.md", "content": "Gói Chốt Chủ: 7.700.000đ (AI ghi)", "subject_key": khoa},
        )
        assert res["ok"] is False and "chỉ chủ bấm Duyệt trên web" in res["error"]
        assert dispatch_tool(store, "memory_recall", {"query": "7.700.000", "verified_only": True})["count"] == 0
        dang_hieu_luc = store.conn.execute(
            "SELECT confidence_tier FROM memories WHERE subject_key = 'wiki:san-pham' AND status = 'active'"
        ).fetchall()
        assert [r[0] for r in dang_hieu_luc] == ["HYPOTHESIS"]
    finally:
        store.close()


def test_memory_remember_khoa_khac_van_ghi_duoc(tmp_path: Path) -> None:
    from ai_office.mcp_server import dispatch_tool
    from ai_office.wiki_sync import la_khoa_trang_wiki

    assert not la_khoa_trang_wiki(None) and not la_khoa_trang_wiki("  ")
    assert not la_khoa_trang_wiki("company:profile") and not la_khoa_trang_wiki("pricing/wiki:x")
    store = _store(_cong_ty(tmp_path))
    try:
        res = dispatch_tool(
            store,
            "memory_remember",
            {"title": "Hồ sơ", "content": "Shop bán cà phê rang xay", "subject_key": "company:profile"},
        )
        assert res["ok"] is True
    finally:
        store.close()


# --- Lệnh CLI của người cài ------------------------------------------------------------------------------------------


def test_dung_ma_chu(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.tunnel import dung_ma_chu

    _ho_so_may(tmp_path, monkeypatch, ma=None)
    assert dung_ma_chu(MA_CHU) is False  # chưa có tệp mã: đóng
    _ho_so_may(tmp_path, monkeypatch)
    assert dung_ma_chu(MA_CHU) is True
    assert dung_ma_chu(f"  {MA_CHU}\n") is True
    for sai in (None, "", "   ", MA_CHU[:-1], MA_CHU + "x", MA_CHU.upper()):
        assert dung_ma_chu(sai) is False, sai
    (tmp_path / "ho-so-may" / ".pixel-agents" / "standalone-token").write_text("ngắn\n", encoding="utf-8")
    assert dung_ma_chu("ngắn") is False  # mã hỏng: đóng


def _approve_wiki(ws: Path, capsys: pytest.CaptureFixture[str], *them: str) -> tuple[int, dict[str, Any], str]:
    from ai_office import cli

    rc = cli.main(["--workspace", str(ws), "approve-wiki", "san-pham.md", "--note", "người cài chốt", *them])
    out = capsys.readouterr().out
    return rc, json.loads(out), out


def test_cli_approve_wiki_doi_ma_chu(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = _cong_ty(tmp_path)
    trang = ws / "wiki" / "san-pham.md"

    _ho_so_may(tmp_path, monkeypatch, ma=None)
    rc, res, _ = _approve_wiki(ws, capsys, "--ma-chu", MA_CHU)  # máy chưa có mã chủ: không ai duyệt được
    assert rc == 1 and res["ok"] is False

    _ho_so_may(tmp_path, monkeypatch)
    for them in ((), ("--ma-chu", ""), ("--ma-chu", "doan-bua-0123456789abcd")):
        rc, res, out = _approve_wiki(ws, capsys, *them)
        assert rc == 1 and res["ok"] is False, them
        assert "mã chủ" in res["error"] and "nút Duyệt" in res["error"]
        assert MA_CHU not in out
        assert "CHƯA DUYỆT" in trang.read_text(encoding="utf-8")

    rc, res, out = _approve_wiki(ws, capsys, "--ma-chu", MA_CHU)
    assert rc == 0 and res["ok"] is True
    assert res["approval_status"] == "ĐÃ DUYỆT" and res["confidence_tier"] == "VERIFIED"
    assert MA_CHU not in out
    assert "ĐÃ DUYỆT" in trang.read_text(encoding="utf-8")


def test_cli_approve_wiki_khong_hoi_ma_khi_khong_co_cua_so_lenh(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    """Shell của AI không có cửa sổ lệnh: thiếu `--ma-chu` thì từ chối ngay, không chờ ai gõ mã."""
    import getpass

    ws = _cong_ty(tmp_path)
    _ho_so_may(tmp_path, monkeypatch)

    def _khong_duoc_hoi(*_a: Any, **_k: Any) -> str:
        raise AssertionError("không được hỏi mã khi không có cửa sổ lệnh")

    monkeypatch.setattr(getpass, "getpass", _khong_duoc_hoi)
    rc, res, _ = _approve_wiki(ws, capsys)
    assert rc == 1 and res["ok"] is False


# --- Hook PreToolUse -------------------------------------------------------------------------------------------------


def _pre(tmp_path: Path, tool: str, tool_input: dict[str, Any]) -> dict[str, Any] | None:
    from ai_office.hooks.office_hook import process_hook_event

    data = {"hook_event_name": "PreToolUse", "session_id": "S1", "tool_name": tool, "tool_input": tool_input,
            "cwd": str(tmp_path)}
    return process_hook_event(data, tmp_path, pixel_url="")


def _ly_do_chan(out: dict[str, Any] | None) -> str | None:
    if not out or out.get("hookSpecificOutput", {}).get("permissionDecision") != "deny":
        return None
    return str(out["hookSpecificOutput"].get("permissionDecisionReason") or "")


@pytest.mark.parametrize(
    "tool", [CONG_CU, "mcp__plugin_vanphong-ai_ai-office-memory__approve_wiki_page", "mcp__khac__approve_wiki_page"]
)
def test_hook_chan_cong_cu_duyet_wiki(tmp_path: Path, tool: str) -> None:
    from ai_office.hooks.office_hook import CAU_DUYET_WIKI, handle_pre_tool_use

    assert _ly_do_chan(_pre(tmp_path, tool, {"page_name": "san-pham.md"})) == CAU_DUYET_WIKI
    state = tmp_path / ".claude" / "state"
    data = {"hook_event_name": "PreToolUse", "session_id": "S1", "tool_name": tool, "tool_input": {}}
    assert _ly_do_chan(handle_pre_tool_use(data, tmp_path, state, pixel_url="")) == CAU_DUYET_WIKI


def test_hook_chan_cong_cu_duyet_wiki_khi_tra_cuu_hong(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Chốt đứng trước mọi bước có thể lỗi (sổ thông báo, thư mục trạng thái)."""
    from ai_office import desktop_notices
    from ai_office.hooks.office_hook import CAU_DUYET_WIKI

    def _hong(*_a: Any, **_k: Any) -> None:
        raise RuntimeError("sổ hỏng")

    monkeypatch.setattr(desktop_notices, "clear_notice", _hong)
    assert _ly_do_chan(_pre(tmp_path, CONG_CU, {})) == CAU_DUYET_WIKI


def test_hook_khong_chan_nham_cong_cu_khac(tmp_path: Path) -> None:
    for tool in ("mcp__ai-office-memory__office_brief", "mcp__ai-office-memory__memory_recall", "Read"):
        assert _ly_do_chan(_pre(tmp_path, tool, {"query": "giá"})) is None, tool


@pytest.mark.parametrize(
    ("tool", "lenh"),
    [
        ("Bash", r'ai-office --workspace "C:\CongTyAI\shop" approve-wiki san-pham.md --approver CEO'),
        ("PowerShell", r"& C:\VanPhongAI\.venv\Scripts\ai-office.exe approve-wiki --page san-pham.md --ma-chu abc"),
        ("Bash", "python -m ai_office.cli approve-wiki ho-so-doanh-nghiep"),
        ("Bash", 'python -c "from ai_office.wiki_sync import approve_canonical_wiki_page as a; a(s, \'san-pham.md\')"'),
        ("PowerShell", "Invoke-RestMethod -Method Post http://127.0.0.1:8080/api/v4/wiki/approve -Body $b"),
        ("Bash", "curl -X POST http://127.0.0.1:8080/api//v4\\wiki\\approve -d '{}'"),
        ("Bash", "curl -X PUT http://127.0.0.1:8080/api/v4/wiki/page -d '{\"approve_immediately\": true}'"),
        ("mcp__terminal__run_in_terminal", "ai-office approve-wiki san-pham.md"),
        ("Monitor", "ai-office approve-wiki san-pham.md"),
    ],
)
def test_hook_chan_lenh_shell_duyet_wiki(tmp_path: Path, tool: str, lenh: str) -> None:
    from ai_office.hooks.office_hook import CAU_DUYET_THANG

    assert _ly_do_chan(_pre(tmp_path, tool, {"command": lenh})) == CAU_DUYET_THANG


def test_hook_van_cho_lenh_wiki_binh_thuong(tmp_path: Path) -> None:
    for lenh in ("ai-office --workspace . doctor --no-neural", "Get-Content wiki\\san-pham.md", "ls wiki"):
        assert _ly_do_chan(_pre(tmp_path, "Bash", {"command": lenh})) is None, lenh


# --- Cài đặt của thư mục công ty ------------------------------------------------------------------------------------


def test_cai_dat_cong_ty_chan_cong_cu_duyet_wiki(tmp_path: Path) -> None:
    from ai_office.workspace_manager import _build_claude_settings, ensure_truc_ban_settings

    st = _build_claude_settings(tmp_path / "engine", tmp_path / "ws")
    assert CONG_CU in st["permissions"]["deny"]
    assert CONG_CU not in st["permissions"]["allow"]
    matchers = [g.get("matcher") or "" for g in st["hooks"]["PreToolUse"]]
    for tool in (CONG_CU, "mcp__plugin_vanphong-ai_ai-office-memory__approve_wiki_page"):
        assert any(re.fullmatch(m, tool) for m in matchers), tool

    # Công ty cũ: bản nâng cấp thêm dòng deny và nhóm hook mới.
    ws = tmp_path / "cu"
    (ws / ".claude").mkdir(parents=True)
    cu = {"hooks": {}, "permissions": {"deny": []}}
    (ws / ".claude" / "settings.json").write_text(json.dumps(cu), encoding="utf-8")
    assert ensure_truc_ban_settings(ws, tmp_path / "engine") is True
    moi = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert CONG_CU in moi["permissions"]["deny"]
    assert any(re.fullmatch(g.get("matcher") or "", CONG_CU) for g in moi["hooks"]["PreToolUse"])


# --- Tài liệu cho AI -------------------------------------------------------------------------------------------------


def test_tai_lieu_cho_ai_khong_bao_tu_duyet_wiki() -> None:
    """Luật mẫu, vai và kỹ năng (templates/, departments/) không bảo AI chạy lệnh hay công cụ duyệt trang wiki."""
    root = Path(__file__).resolve().parents[1]
    loi = []
    for thu_muc in ("templates", "departments"):
        for p in sorted((root / thu_muc).rglob("*.md")):
            text = p.read_text(encoding="utf-8")
            if "approve-wiki" in text or "MCP `approve_wiki_page`" in text:
                loi.append(str(p.relative_to(root)))
    assert not loi, loi
    ky_nang = (root / "departments" / "executive" / "SKILL-phong-van-khoi-tao.md").read_text(encoding="utf-8")
    assert "nút Duyệt trên trang wiki" in ky_nang
