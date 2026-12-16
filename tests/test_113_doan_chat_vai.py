"""16/12/2026: thẻ Trò chuyện của từng vai hiện đoạn chat thật, trang mới nhất trước, lướt lên mới đọc tiếp."""
from __future__ import annotations

import json
from pathlib import Path

import pytest
from test_64_api_nhan_su import HDR, _conn, _content_song, env  # noqa: F401

from ai_office import desktop_notices, doan_chat_vai
from ai_office.doan_chat_vai import doc_trang


def _dong(loai: str, chu, *, luc: str = "2026-12-16T03:00:00Z", dung: str | None = None, **kw) -> str:
    msg: dict = {"role": loai, "content": chu}
    if dung:
        msg["stop_reason"] = dung
    return json.dumps({"type": loai, "timestamp": luc, "message": msg, **kw}, ensure_ascii=False)


def _vai(chu: str, dung: str = "end_turn", **kw) -> str:
    return _dong("assistant", [{"type": "text", "text": chu}], dung=dung, **kw)


def _chu(chu: str, **kw) -> str:
    return _dong("user", chu, origin={"kind": "human"}, **kw)


def _ghi(tep: Path, *dong: str) -> Path:
    tep.write_text("".join(d + "\n" for d in dong), encoding="utf-8", newline="\n")
    return tep


def test_chi_giu_loi_nguoi_va_cau_ket_luot(tmp_path: Path) -> None:
    bao = "<task-notification>\n<summary>Stop hook feedback</summary>\n</task-notification>\n<system-reminder>\nStop hook blocking error: "
    tep = _ghi(
        tmp_path / "a.jsonl",
        json.dumps({"type": "api-request-blob", "x": '"user"'}),
        _chu("Viết lại câu đầu\n\n<system-reminder>\nghi chú máy\n</system-reminder>"),
        _vai("Để em xem tệp.", dung="tool_use"),
        _dong("assistant", [{"type": "tool_use", "name": "Read", "id": "t"}], dung="tool_use"),
        _dong("user", [{"type": "tool_result", "tool_use_id": "t", "content": "bí mật"}]),
        _vai("Em sửa xong. Mở http://127.0.0.1:3100/?token=abc123XYZ để xem."),
        _dong("user", "Another Claude session…", isMeta=True, origin={"kind": "peer", "name": "Media", "body": "Ảnh đã có"}),
        _dong("user", bao + "[ĐÁNH THỨC #7 · Được giao việc]\n- nhận phiếu 261215-02\n[HẾT ĐÁNH THỨC #7]\nMã phiên này: S2.", origin={"kind": "task-notification"}),
        _dong("user", bao + "[ĐÁNH THỨC #8 · Có bình luận mới của chủ]\n- [LỜI CHỦ TỪ WEB] Đổi ảnh bìa nhé [HẾT LỜI CHỦ] Chủ nhắn riêng…\n[HẾT ĐÁNH THỨC #8]", origin={"kind": "task-notification"}),
        _dong("user", "This session is being continued", isCompactSummary=True),
        _dong("user", "<system-reminder>\nnhắc\n</system-reminder>", promptSource="sdk"),
        _vai("việc của trợ lý con", isSidechain=True),
        _vai("API lỗi", dung="stop_sequence", isApiErrorMessage=True),
    )  # fmt: skip
    tin = [(t["loai"], t["tu"], t["noi_dung"]) for t in doc_trang(tep)["tin"]]
    assert tin == [
        ("chu", "", "Viết lại câu đầu"),
        ("vai", "", "Em sửa xong. Mở http://127.0.0.1:3100/?token=*** để xem."),
        ("dong_nghiep", "Media", "Ảnh đã có"),
        ("danh_thuc", "Được giao việc", "nhận phiếu 261215-02"),
        ("chu", "", "Đổi ảnh bìa nhé"),
        ("loi", "", "API lỗi"),
    ]


def test_trang_moi_nhat_truoc_luot_len_moi_doc_tiep(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(doan_chat_vai, "CUA_SO_DAU", 300)  # cửa sổ nhỏ hơn một dòng máy: phải tự nới
    dong = []
    for i in range(95):
        dong += [json.dumps({"type": "data-flow-records", "x": "đ" * 400}, ensure_ascii=False), _vai(f"câu {i}")]
    tep = _ghi(tmp_path / "b.jsonl", *dong)

    t = doc_trang(tep, gioi_han=30)
    assert [x["noi_dung"] for x in t["tin"]] == [f"câu {i}" for i in range(65, 95)]
    assert t["con_cu"] is True and t["sau"] == tep.stat().st_size
    gom, cu, so_trang = list(t["tin"]), t, 1
    while cu["con_cu"]:
        cu = doc_trang(tep, truoc=cu["truoc"], gioi_han=30)
        gom, so_trang = cu["tin"] + gom, so_trang + 1
    assert [x["noi_dung"] for x in gom] == [f"câu {i}" for i in range(95)] and so_trang == 4

    # Tin mới: chỉ đọc phần thêm vào; dòng đang ghi dở thì đợi.
    with open(tep, "a", encoding="utf-8", newline="\n") as f:
        f.write(_vai("câu mới") + "\n" + _vai("đang ghi dở")[:40])
    moi = doc_trang(tep, sau=t["sau"])
    assert [x["noi_dung"] for x in moi["tin"]] == ["câu mới"] and moi["lam_lai"] is False
    assert doc_trang(tep, sau=moi["sau"])["tin"] == []


def test_api_doan_chat_va_nhan_thang_cho_vai(env, tmp_path, monkeypatch):  # noqa: F811
    app, tc, ws = env
    r = tc.get("/api/v6/nhan-su/content/doan-chat").json()
    assert r["ok"] and r["co_doan_chat"] is False and r["tin"] == []

    _content_song(app, ws)
    tep = _ghi(tmp_path / "S2.jsonl", _vai("Em đang rảnh."))
    monkeypatch.setattr(desktop_notices, "_tep_ban_ghi", lambda sid: tep if sid == "S2" else None)
    r = tc.get("/api/v6/nhan-su/content/doan-chat").json()
    assert (r["co_doan_chat"], r["phien"], r["trang_thai"]) == (True, "S2", "cho_lenh")
    assert [t["noi_dung"] for t in r["tin"]] == ["Em đang rảnh."]
    # Vai đổi đoạn chat: con trỏ của đoạn cũ bỏ, trả lại trang mới nhất.
    assert tc.get("/api/v6/nhan-su/content/doan-chat", params={"phien": "S1", "sau": 999}).json()["lam_lai"] is True

    assert tc.post("/api/v6/nhan-su/content/nhan", json={"noi_dung": "x"}).status_code == 403
    assert tc.post("/api/v6/nhan-su/content/nhan", json={"noi_dung": "  "}, headers=HDR).status_code == 400
    r = tc.post("/api/v6/nhan-su/content/nhan", json={"noi_dung": "Làm bài\nTết nhé"}, headers=HDR).json()
    assert (r["da_gui"], r["duong"]) == (True, "vai")
    vai, loi = _conn(app).execute("SELECT vai, noi_dung FROM danh_thuc ORDER BY id DESC LIMIT 1").fetchone()
    assert vai == "content" and "Làn Đỏ vẫn cần chữ DUYỆT" in loi
    cho = tc.get("/api/v6/nhan-su/content/doan-chat").json()["cho_nhan"]
    assert [c["noi_dung"] for c in cho] == ["Làm bài\nTết nhé"]

    tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": True}, headers=HDR)
    assert tc.post("/api/v6/nhan-su/content/nhan", json={"noi_dung": "x"}, headers=HDR).status_code == 409


def test_tin_gui_tu_web_toi_vai_roi_hien_lai_dung_loi_chu(env, tmp_path):  # noqa: F811
    """Cả vòng: chủ gửi trên web, hook của vai nhận, dòng ghi vào bản ghi đọc lại đúng lời chủ."""
    from ai_office.hang_viec import cau_danh_thuc, cho_danh_thuc

    app, tc, ws = env
    _content_song(app, ws)
    tc.post("/api/v6/nhan-su/content/nhan", json={"noi_dung": "Đổi ảnh bìa giúp anh"}, headers=HDR)
    cac = cho_danh_thuc(app.state.store.db_path_str, vai="content", session_id="S2", timeout_s=2, should_continue=lambda: True)
    loi = cau_danh_thuc(cac, session_id="S2")
    tep = _ghi(
        tmp_path / "c.jsonl",
        _dong("user", f"<task-notification>\n<summary>Stop hook feedback</summary>\n</task-notification>\n<system-reminder>\n{loi}\n</system-reminder>", origin={"kind": "task-notification"}),
    )  # fmt: skip
    assert [(t["loai"], t["noi_dung"]) for t in doc_trang(tep)["tin"]] == [("chu", "Đổi ảnh bìa giúp anh")]
    assert tc.get("/api/v6/nhan-su/content/doan-chat").json()["cho_nhan"] == []
