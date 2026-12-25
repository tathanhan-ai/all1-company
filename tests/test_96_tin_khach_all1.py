"""Trực tin nhắn khách qua ALL1 Chat (10/12/2026): hook chốt, lời đánh thức "kiểm tin khách", bước tin-khach."""
from __future__ import annotations

import re
from datetime import datetime
from pathlib import Path

import pytest

from ai_office import tin_khach
from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import touch_heartbeat
from ai_office.hang_viec import cau_danh_thuc
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

REPO_ROOT = Path(__file__).resolve().parents[1]
DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_SALE = "| Sale | Phòng Kinh doanh | `sale-cskh` | local_sale | S-SALE | sonnet | 2026-12-07 | ĐANG DÙNG |"
DONG_CONTENT = "| Content | Phòng Chiến lược | `content` | local_c | S-CONTENT | sonnet | 2026-12-07 | ĐANG DÙNG |"
REPLY = "mcp__e7e7b798-a2b5-4138-94a1-333c661b7b9c__crm_inbox_reply"
TRONG_GIO = datetime(2026, 12, 10, 9, 0, tzinfo=VN_TZ)


def _so_phien(root: Path, *dong: str) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU_SO + "\n|---|---|---|---|---|---|---|---|\n"
        + "".join(d + "\n" for d in dong) + "\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("sale-cskh")
    eng.enable_role("content")
    try:
        yield eng
    finally:
        store.close()


def _hook(tool: str, sid: str, root: Path, **inp) -> str:
    from ai_office.hooks.office_hook import process_hook_event

    d = {"hook_event_name": "PreToolUse", "tool_name": tool, "session_id": sid, "tool_input": inp}
    out = process_hook_event(d, root, pixel_url="http://127.0.0.1:1") or {}
    return out.get("hookSpecificOutput", {}).get("permissionDecision", "")


def test_hook_chi_vai_sale_nhan_khach_va_chan_vietqr_dang_bai(tmp_path: Path) -> None:
    from ai_office.hooks.office_hook import la_cong_cu_all1_chat

    _so_phien(tmp_path, DONG_SALE, DONG_CONTENT)
    assert la_cong_cu_all1_chat(REPLY) == "inbox_reply"
    assert la_cong_cu_all1_chat("mcp__e7e7b798-a2b5-4138-94a1-333c661b7b9c__crm_inbox_read") is None
    assert _hook(REPLY, "S-SALE", tmp_path, conversation_id="c", message="Dạ") == "allow"
    assert _hook(REPLY, "S-CONTENT", tmp_path, conversation_id="c", message="Dạ") == "deny"
    assert _hook(REPLY, "la", tmp_path, conversation_id="c", message="Dạ") == "deny"
    don = REPLY.replace("crm_inbox_reply", "crm_draft_order")
    assert _hook(don, "S-SALE", tmp_path, conversation_id="c", product_id="p") == "allow"
    assert _hook(don, "S-SALE", tmp_path, conversation_id="c", product_id="p", send_vietqr=True) == "deny"
    dang = REPLY.replace("crm_inbox_reply", "crm_social_post_create")
    assert _hook(dang, "S-SALE", tmp_path, channel_ids=["x"], caption="c") == "deny"


def test_settings_co_nhom_hook_all1_chat(tmp_path: Path) -> None:
    from ai_office.workspace_manager import ALL1_CHAT_MATCHER, _build_claude_settings

    st = _build_claude_settings(REPO_ROOT, tmp_path)
    nhom = [g for g in st["hooks"]["PreToolUse"] if g["matcher"] == ALL1_CHAT_MATCHER]
    assert len(nhom) == 1 and nhom[0]["hooks"][0]["timeout"] == 30
    assert re.fullmatch(ALL1_CHAT_MATCHER, REPLY)
    assert not re.fullmatch(ALL1_CHAT_MATCHER, REPLY.replace("crm_inbox_reply", "crm_inbox_read"))


def test_xep_kiem_tin_khach_nhip_thich_ung_va_bo_khi_khong_co_doan_chat(ops) -> None:
    from datetime import timedelta

    root = Path(ops.office_root)
    # Đoạn chat Sale không mở: lời bị bỏ, không đẩy qua Trực ban.
    kq = tin_khach.xep(ops, TRONG_GIO)
    assert kq["da_xep"] is False and kq["ly_do"] == "bo"
    assert ops.conn.execute("SELECT COUNT(*) FROM channel_outbox").fetchone()[0] == 0
    # Đoạn chat Sale đang mở: lời nằm ở hàng riêng; lời trước còn chờ thì không xếp thêm.
    _so_phien(root, DONG_SALE)
    touch_heartbeat(ops.store.db_path_str, session_id="S-SALE", role="phien", state="cho_lenh")
    kq = tin_khach.xep(ops, TRONG_GIO)
    assert kq["da_xep"] is True and kq["ly_do"] == "vai" and kq["nhip_phut"] == 5
    # Ban ngày không có khách: chưa đủ 5 phút thì chưa tới lượt.
    assert tin_khach.xep(ops, TRONG_GIO + timedelta(minutes=2))["ly_do"] == "chua_toi_luot"
    ops.conn.execute("UPDATE danh_thuc SET trang_thai = 'da_nhan' WHERE ly_do = 'kiem_tin_khach'")
    ops.conn.commit()
    assert tin_khach.xep(ops, TRONG_GIO + timedelta(minutes=5))["da_xep"] is True
    ops.conn.execute("UPDATE danh_thuc SET trang_thai = 'da_nhan' WHERE ly_do = 'kiem_tin_khach'")
    ops.conn.commit()
    # Sale vừa trả lời khách: 1 phút một lần trong 20 phút.
    tin_khach.ghi_vua_tra_loi(root, TRONG_GIO + timedelta(minutes=5))
    assert tin_khach.nhip_phut(root, TRONG_GIO + timedelta(minutes=6)) == 1
    assert tin_khach.xep(ops, TRONG_GIO + timedelta(minutes=6))["da_xep"] is True
    assert tin_khach.nhip_phut(root, TRONG_GIO + timedelta(minutes=30)) == 5
    # Ban đêm: 15 phút.
    dem = datetime(2026, 12, 10, 23, 30, tzinfo=VN_TZ)
    assert tin_khach.nhip_phut(root, dem) == 15


def test_hook_ghi_moc_vua_tra_loi_khi_sale_nhan_khach(tmp_path: Path) -> None:
    _so_phien(tmp_path, DONG_SALE)
    assert _hook(REPLY, "S-SALE", tmp_path, conversation_id="c", message="Dạ") == "allow"
    assert tin_khach._doc(tmp_path).get("lan_tra_loi_cuoi")


def test_loi_danh_thuc_kiem_tin_khach_chi_dan_skill_tra_loi(ops) -> None:
    cau = cau_danh_thuc([{"id": 7, "ly_do": "kiem_tin_khach", "ma_phieu": None, "noi_dung": ""}], session_id="S-SALE")
    assert "Kiểm tin khách" in cau and "tra-loi-khach-all1" in cau and "crm_pending_replies" in cau
    assert "phieu_cua_toi" not in cau


def test_skill_va_luat_vai_sale(tmp_path: Path) -> None:
    skill = (REPO_ROOT / "templates" / "modules" / "sale-cskh" / "skills" / "tra-loi-khach-all1" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert skill.startswith("---\nname: tra-loi-khach-all1\n")
    for chu in ("crm_pending_replies", "crm_inbox_reply", "check_guardrails", "AskUserQuestion", "dừng ngay"):
        assert chu in skill
    vai = (REPO_ROOT / "templates" / "agents" / "sale-cskh.md").read_text(encoding="utf-8")
    assert "tra-loi-khach-all1" in vai


def test_task_tin_khach_moi_phut_24_24() -> None:
    text = (REPO_ROOT / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    assert "-Name 'TinKhach' -Buoc 'tin-khach' -Schedule 'Every 1 min' -TriggerKind 'daily-repeat1'" in text
    assert "'daily-repeat1'" in text and "-Minutes 1)" in text


def test_lenh_web_cho_ceo_kem_ma_phien() -> None:
    """10/12/2026: sau khi mở lại Claude Desktop, CEO dùng mã phiên cũ; lệnh web nay kèm mã phiên hiện tại."""
    from ai_office.hooks.truc_ban_hook import _kem_ma_phien

    assert "\nMã phiên này: ea58589c. Giờ hiện tại: " in _kem_ma_phien("[LỆNH TỪ WEB #1]", "ea58589c")
    assert _kem_ma_phien("x", "") == "x"
