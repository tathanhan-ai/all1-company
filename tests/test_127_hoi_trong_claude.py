"""Chủ nhắn trong Claude thì hỏi ngay ở đó, không để câu hỏi nằm trên web chủ không mở (docs/36 A1, A2)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from test_120_lenh_chu import CEO, CONTENT, _ban_ghi, _go, _luc, _may, _nha, ops  # noqa: F401

from ai_office import so_cho_chu as so
from ai_office.desktop_bridge import enqueue_web_instruction
from ai_office.hooks import office_hook as oh

CAU = [{"question": "Đăng tối nay hay để mai?", "header": "Giờ đăng", "options": [{"label": "Tối nay"}, {"label": "Để mai"}]}]
GIO = dt.datetime.now(dt.timezone.utc)


@pytest.fixture(autouse=True)
def _khong_web(monkeypatch: pytest.MonkeyPatch, _nha):  # noqa: F811 - sau `_nha`, fixture đó đặt chế độ chạy thử
    """Không có máy chủ web: hook phải tự ghi vào kho."""
    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)
    monkeypatch.setattr(oh, "_resolve_core_url", lambda *a, **k: "http://127.0.0.1:9")
    monkeypatch.setattr(oh, "_enqueue_web_question", lambda *a, **k: None)
    monkeypatch.setattr(oh, "_post_question_action", lambda *a, **k: None)
    cho: list[int] = []
    monkeypatch.setattr(oh, "_wait_on_web_question", lambda *a, **k: cho.append(1) or ("timeout", None))
    return cho


def _hoi(ops, phien: str, cau: list[dict[str, Any]] = CAU) -> str:
    root = Path(ops.office_root)
    kq = oh.handle_ask_user_question_pre_tool({"session_id": phien, "tool_input": {"questions": cau}}, root, root / ".claude" / "state")
    ra = kq["hookSpecificOutput"]
    assert ra["permissionDecision"] == "deny"
    return ra["permissionDecisionReason"]


def _so_cau(ops) -> list[tuple[str, str]]:
    return [tuple(r) for r in ops.conn.execute("SELECT role_slug, status FROM office_questions ORDER BY created_at").fetchall()]


def test_chu_dang_nhan_thi_ceo_hoi_bang_chu(ops, _nha, _khong_web) -> None:
    _ban_ghi(_nha, _go("viết giúp anh bài mới"))
    ly_do = _hoi(ops, CEO)
    assert "wrap_up" in ly_do and "Đừng gọi lại AskUserQuestion" in ly_do
    assert _so_cau(ops) == [] and not _khong_web  # không có thẻ web, không chờ


def test_luot_may_mo_ma_chu_dung_claude_thi_vao_so_ngay(ops, _nha, _khong_web) -> None:
    so.ghi_cua_claude(Path(ops.office_root), GIO)
    _ban_ghi(_nha, _may("kiểm tin khách"))
    assert "sổ việc chờ chủ" in _hoi(ops, CEO)
    assert _so_cau(ops) == [("ceo", "cho_web")] and not _khong_web


def test_vai_khac_hoi_qua_so_cua_ceo_va_khong_lap(ops, _nha, _khong_web) -> None:
    so.ghi_cua_claude(Path(ops.office_root), GIO)
    assert "CEO đọc câu này cho chủ" in _hoi(ops, CONTENT)
    _hoi(ops, CONTENT)
    assert _so_cau(ops) == [("content", "cho_web")] and not _khong_web
    _hoi(ops, CONTENT, [{**CAU[0], "question": "Câu khác?"}])
    assert len(_so_cau(ops)) == 2


def test_chu_dung_web_thi_van_cho_tren_web(ops, _nha, _khong_web) -> None:
    _ban_ghi(_nha, _may("kiểm tin khách"))
    _hoi(ops, CEO)
    assert _khong_web == [1]


def test_lenh_web_toi_sau_cau_chu_go_thi_chu_dang_o_web(ops, _nha) -> None:
    nay = dt.datetime.now(dt.timezone.utc)  # không dùng GIO: bộ kiểm thử chạy quá 10 phút thì câu chủ gõ rơi vào tương lai
    _ban_ghi(_nha, _go("chào em", giay=-600))
    assert so.chu_dang_nhan_o_day(ops.conn, CEO, nay) is not None
    so_lenh = enqueue_web_instruction(ops.conn, "duyệt bài 2", kind="chi_dao", cua_chu=True)
    ops.conn.execute(
        "UPDATE channel_outbox SET delivered_at = ?, delivered_via = ? WHERE id = ?", (_luc(-60), f"truc_ban:{CEO}", so_lenh)
    )
    ops.conn.commit()
    assert so.chu_dang_nhan_o_day(ops.conn, CEO, nay) is None


def test_viec_ky_thuat_van_toi_nguoi_cai_dat(ops, _nha, _khong_web, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(oh, "_huong_cau_hoi", lambda *a: {"nguoi_nhan": "nguoi_cai_dat"})
    monkeypatch.setattr(oh, "_bao_nguoi_cai_dat", lambda *a: None)
    _ban_ghi(_nha, _go("cài giúp anh"))
    _hoi(ops, CEO)
    assert ops.conn.execute("SELECT nguoi_nhan FROM office_questions").fetchone()[0] == "nguoi_cai_dat"


# --- thẻ "Bước tiếp" của vai khác không bị lượt máy xoá --------------------------------------------------------------------


def _the(ops, phien: str, vai: str, luc: dt.datetime) -> str:
    q = ops.enqueue_question(session_id=phien, role_slug=vai, role_title=vai, questions=[
        {"question": "Khách chê hàng: xử lý thế nào?", "header": oh.WRAP_UP_HEADER, "options": [{"label": "Đổi"}, {"label": "Hoàn"}]}])
    ops.resolve_question(q["question_id"], action="cho_web")
    ops.conn.execute("UPDATE office_questions SET created_at = ? WHERE question_id = ?", (luc.isoformat(timespec="seconds"), q["question_id"]))
    ops.conn.commit()
    return q["question_id"]


def _nhan(ops, phien: str, chu: str) -> str:
    root = Path(ops.office_root)
    kq = oh.handle_user_prompt_submit(
        {"session_id": phien, "prompt": chu}, root, root / ".claude" / "state", pixel_url="http://127.0.0.1:9")
    return kq["hookSpecificOutput"]["additionalContext"]


def test_luot_hen_gio_khong_xoa_the_cua_vai(ops, _nha) -> None:
    ma = _the(ops, CONTENT, "content", GIO - dt.timedelta(minutes=3))
    _nhan(ops, CONTENT, "Kiểm tin khách mỗi 2 phút")
    assert ops.get_question(ma)["status"] == "cho_web"
    _nhan(ops, CONTENT, '<cross-session-message from="ceo">Đổi hàng cho khách</cross-session-message>')
    assert ops.get_question(ma)["status"] == "het_han"


def test_chu_go_thang_trong_doan_chat_vai_thi_the_cu_dong(ops, _nha) -> None:
    bay_gio = dt.datetime.now(dt.timezone.utc)  # không dùng GIO: nạp tệp lâu trước lúc chạy thì thẻ mới hoá cũ
    cu = _the(ops, CONTENT, "content", bay_gio - dt.timedelta(minutes=30))
    moi = _the(ops, CONTENT, "content", bay_gio)
    _ban_ghi(_nha, _go("đổi hàng cho khách đi", giay=-60), phien=CONTENT)
    root = Path(ops.office_root)
    oh.handle_stop({"session_id": CONTENT}, root / ".claude" / "state", root)
    assert ops.get_question(cu)["status"] == "het_han" and ops.get_question(moi)["status"] == "cho_web"
    assert so.cua_chinh(root, ops.conn, GIO) == so.WEB  # chỉ đoạn chat CEO mới tính là cửa của chủ


def test_het_luot_ghi_cua_claude(ops, _nha) -> None:
    root = Path(ops.office_root)
    _ban_ghi(_nha, _may("lịch chạy"))
    oh.handle_stop({"session_id": CEO}, root / ".claude" / "state", root)
    assert so.cua_chinh(root, ops.conn, GIO) == so.WEB
    _ban_ghi(_nha, _go("chào em"))
    oh.handle_stop({"session_id": CEO}, root / ".claude" / "state", root)
    assert so.cua_chinh(root, ops.conn, GIO + dt.timedelta(seconds=1)) == so.CLAUDE
    assert "claude" in json.loads((root / ".memory" / "cua-chu.json").read_text(encoding="utf-8"))


def test_chu_nhan_thi_ceo_duoc_nhac_doc_so(ops, _nha) -> None:
    ops.create_delegated_task(title="Trang A", assignee_slug="nghien-cuu", delegated_by="ceo", requires_ceo_approval=True)
    ops.conn.execute("UPDATE office_tasks SET status = 'awaiting_ceo'")
    ops.conn.commit()
    assert "viec_cho_chu" in _nhan(ops, CEO, "hôm nay thế nào em")
    assert "viec_cho_chu" not in _nhan(ops, CONTENT, "hôm nay thế nào em")
    assert "viec_cho_chu" not in _nhan(ops, CEO, "<system-reminder>x</system-reminder>")
