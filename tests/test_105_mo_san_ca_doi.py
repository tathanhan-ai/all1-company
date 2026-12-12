"""12/12/2026: lúc dựng văn phòng mở sẵn đoạn chat cho mọi vai; vai chưa bật ngồi `CHỜ GỌI`, bật thì gọi, không mở mới."""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_office.desktop_bridge import full_session_tree, goi_doan_chat_cho_san, role_chats, team_open_status
from ai_office.hooks import office_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

REPO = Path(__file__).resolve().parents[1]
START = "mcp__ccd_session__start_session"
DAU = "| CEO | thư mục thương hiệu | `ceo` | chưa có dữ liệu |"


@pytest.fixture()
def cty(tmp_path: Path):
    (tmp_path / "ops").mkdir()
    for ten in ("bots.md", "so-phien.md"):
        (tmp_path / "ops" / ten).write_text((REPO / "templates" / "ops" / ten).read_text(encoding="utf-8"), encoding="utf-8")
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    yield tmp_path, OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.close()


def _ghi(root: Path, *dong: str) -> None:
    p = root / "ops" / "so-phien.md"
    s = p.read_text(encoding="utf-8")
    assert DAU in s
    p.write_text(s.replace(DAU, "\n".join(dong) + "\n" + DAU), encoding="utf-8")


def _dong(ten: str, vai: str, ma: str, tt: str) -> str:
    return f"| {ten} | thư mục thương hiệu | `{vai}` | {ma} | s-{vai} | sonnet | 2026-12-12 | {tt} |"


def _mo(root: Path, ten: str):
    out = office_hook.handle_team_session_tool({"tool_name": START, "tool_input": {"title": ten}}, root, root / ".st")
    return out and out["hookSpecificOutput"]["permissionDecision"]


def test_moi_vai_deu_co_ten_doan_chat_va_hook_cho_mo(cty) -> None:
    root, ops = cty
    ds = {r["vai"]: r for r in role_chats(root)}
    assert set(ds) == {r["slug"] for r in ops.get_roster(active_only=False)} - {"ceo"}
    assert ds["leader"]["doan_chat"].startswith("Phòng ") and ds["leader"]["bat"] and not ds["web-seo"]["bat"]
    for r in ds.values():
        assert _mo(root, r["doan_chat"]) == "allow", r
    assert _mo(root, "Tên lạ") is None


def test_khong_mo_trung_doan_chat_dang_cho(cty) -> None:
    root, _ = cty
    _ghi(root, _dong("Web", "web-seo", "local_web12345", "CHỜ GỌI"))
    assert _mo(root, "Web") is None and _mo(root, "Tech") == "allow"


def test_cho_goi_khong_hien_tren_cay_va_khong_lam_nhac_mo_doi(cty) -> None:
    root, ops = cty
    tt = team_open_status(root, team_approved=True)
    assert tt["cho_mo_doi"] and "Content" in tt["thanh_vien_thieu"] and "Web" in tt["cho_goi_thieu"]
    _ghi(root, _dong("Web", "web-seo", "local_web12345", "CHỜ GỌI"),
         _dong("Phòng Chiến lược và Nội dung", "leader", "local_lead1234", "ĐANG DÙNG"),
         _dong("Phòng Hình ảnh và Video", "media", "local_media123", "ĐANG DÙNG"))
    tt = team_open_status(root, team_approved=True)
    assert not tt["cho_mo_doi"] and "Web" not in tt["cho_goi_thieu"]
    ten = [n["ten"] for n in full_session_tree(ops.conn, root)["cay"]]
    assert "Web" not in ten and "Phòng Hình ảnh và Video" in ten


def test_bat_vai_thi_goi_dung_doan_chat_cho_san(cty) -> None:
    root, ops = cty
    assert goi_doan_chat_cho_san(ops.conn, root, "web-seo") is False  # chưa mở sẵn thì không hứa gì
    _ghi(root, _dong("Web", "web-seo", "local_web12345", "CHỜ GỌI"))
    assert goi_doan_chat_cho_san(ops.conn, root, "web-seo") is True
    loi = " ".join(str(tuple(r)) for r in ops.conn.execute("SELECT * FROM channel_outbox").fetchall())
    assert "local_web12345" in loi and "/nhan-vai Web" in loi and "Không mở đoạn chat mới" in loi
