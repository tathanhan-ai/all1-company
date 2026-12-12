"""Sổ duyệt, sổ đăng và API `/api/v5/chu/*` cho chủ shop (fanpage giai đoạn 1a)."""

from __future__ import annotations

import base64
import json
import sqlite3
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office import so_duyet
from ai_office.bai_tuan import VN_TZ
from ai_office.so_duyet import ghi_dang, paused, record, set_paused, trang_thai_bai, trang_thai_dang

TUAN = "2026-12-14"  # Thứ Hai thật
BAY_GIO = datetime(2026, 12, 15, 9, 0, tzinfo=VN_TZ)  # Thứ Ba


@pytest.fixture()
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    return c


# ---------- sổ duyệt (đơn vị) ----------


def test_approval_is_tied_to_the_exact_content(conn):
    record(conn, ma_bai="T1214-01", ma_bam="h1", hanh_dong="dong_y")
    assert trang_thai_bai(conn, "T1214-01", "h1") == "dong_y"
    assert trang_thai_bai(conn, "T1214-01", "h2") == "cho"  # chú thích hay tệp đã đổi


def test_bo_and_sua_states(conn):
    record(conn, ma_bai="A", ma_bam="h", hanh_dong="bo")
    record(conn, ma_bai="B", ma_bam="h", hanh_dong="sua", ghi_chu="đổi giờ")
    assert trang_thai_bai(conn, "A", "h") == "bo"
    assert trang_thai_bai(conn, "B", "h") == "sua"


def test_undo_only_within_ten_seconds(conn):
    t0 = datetime(2026, 12, 14, 20, 0, tzinfo=VN_TZ)
    record(conn, ma_bai="T1214-01", ma_bam="h1", hanh_dong="dong_y", now=t0)
    record(conn, ma_bai="T1214-01", ma_bam="h1", hanh_dong="hoan_tac", now=t0 + timedelta(seconds=9))
    assert trang_thai_bai(conn, "T1214-01", "h1") == "cho"
    record(conn, ma_bai="T1214-01", ma_bam="h1", hanh_dong="dong_y", now=t0 + timedelta(seconds=20))
    with pytest.raises(ValueError):
        record(conn, ma_bai="T1214-01", ma_bam="h1", hanh_dong="hoan_tac", now=t0 + timedelta(seconds=31))
    assert trang_thai_bai(conn, "T1214-01", "h1") == "dong_y"


def test_undo_without_prior_approval_fails(conn):
    with pytest.raises(ValueError):
        record(conn, ma_bai="X", ma_bam="h", hanh_dong="hoan_tac")


def test_post_log_is_append_only_and_latest_wins(conn):
    assert trang_thai_dang(conn, "T1214-01") is None
    ghi_dang(conn, ma_bai="T1214-01", ma_bam="h1", trang_thai="da_hen", gio_dang="2026-12-15T20:00:00+07:00")
    ghi_dang(conn, ma_bai="T1214-01", ma_bam="h1", trang_thai="go_khoi_lich")
    assert trang_thai_dang(conn, "T1214-01") == "go_khoi_lich"
    assert conn.execute("SELECT COUNT(*) FROM fanpage_post_log").fetchone()[0] == 2
    with pytest.raises(ValueError):
        ghi_dang(conn, ma_bai="T1214-01", ma_bam="h1", trang_thai="la_la")


def test_pause_setting(conn):
    assert paused(conn) == (False, "")
    set_paused(conn, True, "đi vắng")
    assert paused(conn) == (True, "đi vắng")
    set_paused(conn, False, "")
    assert paused(conn) == (False, "")


# ---------- API ----------

BAI_DO = {
    "ma_bai": "T1214-01",
    "gio_dang": "2026-12-17T20:00:00+07:00",
    "loai": "khuyen-mai",
    "mau": "do",
    "vi_sao": "Có giá",
    "chu_thich": "Giá chỉ 199k, giảm 20% đến ngày 20/12.",
    "tep": ["campaigns/tuan-2026-12-14/anh1.jpg"],
}
BAI_XANH = {
    "ma_bai": "T1214-02",
    "gio_dang": "2026-12-16T11:30:00+07:00",
    "loai": "doi-thuong",
    "mau": "xanh",
    "vi_sao": "Chuyện thường ngày",
    "chu_thich": "Chào buổi sáng cả nhà.",
    "tep": [],
}


def _ws(tmp_path: Path, posts: list[dict], tuan: str = TUAN) -> Path:
    ws = tmp_path / "ws"
    d = ws / "campaigns" / f"tuan-{tuan}"
    d.mkdir(parents=True)
    (d / "anh1.jpg").write_bytes(b"anh-1")
    (d / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")
    return ws


@pytest.fixture()
def client_factory(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: BAY_GIO)
    from ai_office.webapp.server import create_app

    opened = []

    def make(posts, tuan=TUAN):
        ws = _ws(tmp_path, posts, tuan)
        app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
        tc = TestClient(app)
        tc.__enter__()
        opened.append(tc)
        return app, tc, ws

    yield make
    for tc in opened:
        tc.__exit__(None, None, None)


def _count_events(app, event_kind: str) -> int:
    return app.state.store.conn.execute(
        "SELECT COUNT(*) FROM channel_outbox WHERE event_kind = ?", (event_kind,)
    ).fetchone()[0]


def _week(tc, tuan=None):
    return tc.get("/api/v5/chu/tuan-nay", params={"tuan": tuan} if tuan else {}).json()


def test_week_view_red_first_and_title(client_factory):
    app, tc, _ = client_factory([BAI_XANH, BAI_DO])
    data = _week(tc, TUAN)
    assert data["tuan"] == TUAN
    assert data["tieu_de"] == "Tuần 14–20/12 · 2 bài · 1 bài cần anh/chị xem kỹ"
    assert [b["ma_bai"] for b in data["bai"]] == ["T1214-01", "T1214-02"]
    do = data["bai"][0]
    assert do["trang_thai"] == "cho" and do["trang_thai_dang"] is None
    assert do["gio_chu"] == "Thứ Năm, 8 giờ tối"
    assert "giá" in do["tu_rui_ro"]
    assert do["tep_url"] == ["/api/v5/phieu/tep?duong=campaigns%2Ftuan-2026-12-14%2Fanh1.jpg"]
    assert do["can_xac_nhan_gia"] is True and data["bai"][1]["can_xac_nhan_gia"] is False
    assert do["luc_dang"] is None and do["link_dang"] is None
    assert len(do["ma_bam"]) == 64


def test_default_week_is_this_monday_and_sunday_rolls_over(client_factory, monkeypatch):
    app, tc, ws = client_factory([BAI_DO, BAI_XANH])
    assert _week(tc)["tuan"] == TUAN
    # Chủ nhật 20/12: chưa có lô tuần sau thì vẫn tuần này
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: datetime(2026, 12, 20, 21, 0, tzinfo=VN_TZ))
    assert _week(tc)["tuan"] == TUAN
    nxt = ws / "campaigns" / "tuan-2026-12-21"
    nxt.mkdir()
    (nxt / "lo-bai.json").write_text(json.dumps({"bai": [dict(BAI_XANH, ma_bai="T1221-01", tep=[])]}), encoding="utf-8")
    assert _week(tc)["tuan"] == "2026-12-21"


def test_sunday_flips_only_from_17h_and_keeps_this_weeks_evening_post_first(client_factory, monkeypatch):
    cn = dict(BAI_XANH, ma_bai="T1214-06", gio_dang="2026-12-20T20:00:00+07:00", chu_thich="Bài Chủ nhật tối.")
    da_qua = dict(BAI_XANH, ma_bai="T1214-05", gio_dang="2026-12-20T09:00:00+07:00", chu_thich="Bài sáng nay.")
    app, tc, ws = client_factory([cn, da_qua])
    nxt = ws / "campaigns" / "tuan-2026-12-21"
    nxt.mkdir()
    (nxt / "lo-bai.json").write_text(json.dumps({"bai": [dict(BAI_XANH, ma_bai="T1221-01", gio_dang="2026-12-21T11:30:00+07:00")]}), encoding="utf-8")
    gio = {"t": datetime(2026, 12, 20, 0, 30, tzinfo=VN_TZ)}
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: gio["t"])
    # 00:30 Chủ nhật: lô tuần sau đã có từ thứ Sáu; trang vẫn là tuần này nhưng bài tuần sau hiện luôn để chủ duyệt sớm.
    d = _week(tc)
    assert d["tuan"] == TUAN and [b["ma_bai"] for b in d["bai"]] == ["T1214-05", "T1214-06", "T1221-01"]
    assert tc.get("/api/v5/chu/cho-duyet").json()["bai"] == 3
    # 17:30: sang tuần sau, bài 20:00 tối nay vẫn hiện trước và vẫn được đếm; bài sáng nay đã qua thì không.
    gio["t"] = datetime(2026, 12, 20, 17, 30, tzinfo=VN_TZ)
    d = _week(tc)
    assert d["tuan"] == "2026-12-21"
    assert [(b["ma_bai"], b["tuan"]) for b in d["bai"]] == [("T1214-06", TUAN), ("T1221-01", "2026-12-21")]
    assert d["tieu_de"].startswith("Tuần 21–27/12 · 1 bài")
    assert tc.get("/api/v5/chu/cho-duyet").json()["bai"] == 2
    # Duyệt bài Chủ nhật bằng lô của chính nó (web gửi b["tuan"]).
    b = d["bai"][0]
    r = tc.post("/api/v5/chu/bai/T1214-06", json={"hanh_dong": "dong_y", "ma_bam": b["ma_bam"], "tuan": b["tuan"]})
    assert r.status_code == 200 and r.json()["trang_thai"] == "dong_y"
    assert tc.get("/api/v5/chu/cho-duyet").json()["bai"] == 1


def test_approve_red_needs_price_check(client_factory):
    app, tc, _ = client_factory([BAI_DO, BAI_XANH])
    h = _week(tc, TUAN)["bai"][0]["ma_bam"]
    r = tc.post("/api/v5/chu/bai/T1214-01", json={"hanh_dong": "dong_y", "ma_bam": h})
    assert r.status_code == 400
    assert r.json()["detail"] == "Anh/chị đánh dấu đúng giá và ngày trước khi đồng ý"
    r = tc.post("/api/v5/chu/bai/T1214-01", json={"hanh_dong": "dong_y", "ma_bam": h, "da_xac_nhan_gia": True, "giay_xem": 12})
    assert r.status_code == 200
    assert _week(tc, TUAN)["bai"][0]["trang_thai"] == "dong_y"


def test_red_without_price_or_date_needs_no_tick(client_factory):
    tre = dict(BAI_DO, ma_bai="T1214-03", chu_thich="Bé nhà mình đi học sớm nhất lớp.", vi_sao="Có trẻ em")
    app, tc, _ = client_factory([tre, BAI_XANH])
    b = _week(tc, TUAN)["bai"][0]
    assert b["mau"] == "do" and b["can_xac_nhan_gia"] is False
    assert tc.post("/api/v5/chu/bai/T1214-03", json={"hanh_dong": "dong_y", "ma_bam": b["ma_bam"]}).status_code == 200


def test_red_with_only_a_date_needs_tick(client_factory):
    ngay = dict(BAI_DO, chu_thich="Bé nhà mình hẹn ngày 24 tới nhé.")
    app, tc, _ = client_factory([ngay])
    b = _week(tc, TUAN)["bai"][0]
    assert b["mau"] == "do" and b["can_xac_nhan_gia"] is True


def test_wrong_hash_409_and_unknown_post_404(client_factory):
    app, tc, ws = client_factory([BAI_DO, BAI_XANH])
    r = tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": "sai"})
    assert r.status_code == 409
    r = tc.post("/api/v5/chu/bai/KHONG-CO", json={"hanh_dong": "dong_y", "ma_bam": "x"})
    assert r.status_code == 404
    # tệp đổi giữa chừng thì mã băm cũ không còn đúng
    h = _week(tc, TUAN)["bai"][0]["ma_bam"]
    (ws / "campaigns" / "tuan-2026-12-14" / "anh1.jpg").write_bytes(b"anh-doi")
    r = tc.post("/api/v5/chu/bai/T1214-01", json={"hanh_dong": "dong_y", "ma_bam": h, "da_xac_nhan_gia": True})
    assert r.status_code == 409


def test_hash_change_returns_post_to_waiting(client_factory):
    app, tc, ws = client_factory([BAI_DO, BAI_XANH])
    b = _week(tc, TUAN)["bai"][1]
    assert tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": b["ma_bam"]}).status_code == 200
    assert _week(tc, TUAN)["bai"][1]["trang_thai"] == "dong_y"
    lo = ws / "campaigns" / "tuan-2026-12-14" / "lo-bai.json"
    lo.write_text(json.dumps({"bai": [BAI_DO, dict(BAI_XANH, chu_thich="Chào buổi chiều cả nhà.")]}, ensure_ascii=False), encoding="utf-8")
    moi = _week(tc, TUAN)["bai"][1]
    assert moi["ma_bam"] != b["ma_bam"] and moi["trang_thai"] == "cho"


def test_undo_window_via_api(client_factory, monkeypatch):
    app, tc, _ = client_factory([BAI_DO, BAI_XANH])
    h = _week(tc, TUAN)["bai"][1]["ma_bam"]
    url = "/api/v5/chu/bai/T1214-02"
    t0 = BAY_GIO
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: t0)
    assert tc.post(url, json={"hanh_dong": "dong_y", "ma_bam": h}).status_code == 200
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: t0 + timedelta(seconds=9))
    assert tc.post(url, json={"hanh_dong": "hoan_tac", "ma_bam": h}).status_code == 200
    assert _week(tc, TUAN)["bai"][1]["trang_thai"] == "cho"
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: t0 + timedelta(seconds=20))
    assert tc.post(url, json={"hanh_dong": "dong_y", "ma_bam": h}).status_code == 200
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: t0 + timedelta(seconds=31))
    r = tc.post(url, json={"hanh_dong": "hoan_tac", "ma_bam": h})
    assert r.status_code == 400 and r.json()["detail"] == "Đã quá 10 giây, không hoàn tác được nữa"
    assert _week(tc, TUAN)["bai"][1]["trang_thai"] == "dong_y"


def test_sua_queues_instruction(client_factory):
    app, tc, _ = client_factory([BAI_DO, BAI_XANH])
    h = _week(tc, TUAN)["bai"][1]["ma_bam"]
    before = _count_events(app, "web_chi_dao")
    r = tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "sua", "ma_bam": h, "ghi_chu": "đổi lời chào"})
    assert r.status_code == 200
    assert _count_events(app, "web_chi_dao") == before + 1
    text = app.state.store.conn.execute(
        "SELECT content_text FROM channel_outbox WHERE event_kind = 'web_chi_dao' ORDER BY id DESC LIMIT 1"
    ).fetchone()[0]
    assert text == "Chủ muốn sửa bài T1214-02: đổi lời chào"
    assert _week(tc, TUAN)["bai"][1]["trang_thai"] == "sua"


def test_post_found_in_next_week_and_explicit_tuan(client_factory):
    app, tc, ws = client_factory([BAI_DO, BAI_XANH])
    nxt = ws / "campaigns" / "tuan-2026-12-21"
    nxt.mkdir()
    sau = dict(BAI_XANH, ma_bai="T1221-01", gio_dang="2026-12-22T20:00:00+07:00")
    (nxt / "lo-bai.json").write_text(json.dumps({"bai": [sau]}, ensure_ascii=False), encoding="utf-8")
    h = _week(tc, "2026-12-21")["bai"][0]["ma_bam"]
    assert tc.post("/api/v5/chu/bai/T1221-01", json={"hanh_dong": "dong_y", "ma_bam": h}).status_code == 200
    assert tc.post("/api/v5/chu/bai/T1221-01", json={"hanh_dong": "dong_y", "ma_bam": h, "tuan": "2026-12-21"}).status_code == 200
    # tuần chỉ định không chứa bài này
    assert tc.post("/api/v5/chu/bai/T1221-01", json={"hanh_dong": "dong_y", "ma_bam": h, "tuan": TUAN}).status_code == 404


def test_cho_duyet_counts(client_factory, monkeypatch):
    app, tc, ws = client_factory([BAI_DO, BAI_XANH])
    # BAI_XANH đăng 16/12 11:30 và BAI_DO 17/12 20:00: cả hai còn ở tương lai so với 15/12
    assert tc.get("/api/v5/chu/cho-duyet").json() == {
        "bai": 2, "quang_cao": 0, "de_xuat": 0, "cau_hoi": 0, "tam_dung": False, "ly_do_tam_dung": "",
    }
    h = _week(tc, TUAN)["bai"][1]["ma_bam"]
    tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": h})
    assert tc.get("/api/v5/chu/cho-duyet").json()["bai"] == 1
    # bài đã quá giờ đăng thì không tính
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: datetime(2026, 12, 18, 9, 0, tzinfo=VN_TZ))
    assert tc.get("/api/v5/chu/cho-duyet").json()["bai"] == 0


def test_cho_duyet_counts_proposals_and_questions(client_factory):
    app, tc, ws = client_factory([BAI_DO])
    assert tc.post(
        "/api/decisions/enqueue", json={"decision_id": "DEC-261208-01A", "department": "marketing", "proposal": "Thử đề xuất"}
    ).status_code == 200
    assert tc.get("/api/v5/chu/cho-duyet").json()["de_xuat"] == 1


def test_pause_is_idempotent(client_factory):
    app, tc, _ = client_factory([BAI_DO])
    before = _count_events(app, "web_he_thong")
    r = tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert r.status_code == 200 and r.json()["paused"] is True
    assert _count_events(app, "web_he_thong") == before + 1
    tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert _count_events(app, "web_he_thong") == before + 1
    assert so_duyet.paused(app.state.store.conn) == (True, "đi vắng")
    r = tc.post("/api/v5/chu/tam-dung", json={"bat": False})
    assert r.json()["paused"] is False
    assert _count_events(app, "web_he_thong") == before + 1
    assert so_duyet.paused(app.state.store.conn)[0] is False


def test_pause_order_meta(client_factory):
    app, tc, _ = client_factory([BAI_DO])
    tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "x"})
    meta = app.state.store.conn.execute(
        "SELECT meta_json FROM channel_outbox WHERE event_kind = 'web_he_thong'"
    ).fetchone()[0]
    assert json.loads(meta)["vai"] == "dang-bai" and json.loads(meta)["buoc"] == "go-khoi-lich"


def test_luc_dang_and_link_dang(client_factory):
    app, tc, _ = client_factory([BAI_DO, BAI_XANH])
    b = _week(tc, TUAN)["bai"][1]
    conn = app.state.store.conn
    ghi_dang(conn, ma_bai="T1214-02", ma_bam=b["ma_bam"], trang_thai="da_hen", gio_dang="2026-12-16T11:30:00+07:00")
    mid = _week(tc, TUAN)["bai"][1]
    assert mid["trang_thai_dang"] == "da_hen" and mid["luc_dang"] is None and mid["link_dang"] is None
    ghi_dang(
        conn, ma_bai="T1214-02", ma_bam=b["ma_bam"], trang_thai="da_len",
        gio_dang="2026-12-16T11:31:00+07:00", link="https://facebook.com/p/1",
    )
    sau = _week(tc, TUAN)["bai"][1]
    assert sau["trang_thai_dang"] == "da_len"
    assert sau["luc_dang"] == "2026-12-16T11:31:00+07:00"
    assert sau["link_dang"] == "https://facebook.com/p/1"


def test_old_verdict_endpoint_writes_owner_approval(client_factory):
    app, tc, _ = client_factory([BAI_DO])
    assert tc.post(
        "/api/decisions/enqueue", json={"decision_id": "DEC-261208-02B", "department": "marketing", "proposal": "Đề xuất hai"}
    ).status_code == 200
    r = tc.post("/api/decisions/verdict", json={"decision_id": "DEC-261208-02B", "action": "approve", "actor_name": "CEO"})
    assert r.status_code == 200
    rows = app.state.store.conn.execute(
        "SELECT ma_bai, ma_bam, hanh_dong, nguon FROM owner_approvals"
    ).fetchall()
    assert [tuple(x) for x in rows] == [("DEC-261208-02B", "", "dong_y", "web-de-xuat")]


def test_owner_messages_avoid_forbidden_words(client_factory):
    app, tc, _ = client_factory([BAI_DO, BAI_XANH])
    msgs = []
    h = _week(tc, TUAN)["bai"][0]["ma_bam"]
    msgs.append(tc.post("/api/v5/chu/bai/T1214-01", json={"hanh_dong": "dong_y", "ma_bam": h}).json()["detail"])
    msgs.append(tc.post("/api/v5/chu/bai/T1214-01", json={"hanh_dong": "dong_y", "ma_bam": "sai"}).json()["detail"])
    msgs.append(tc.post("/api/v5/chu/bai/NOPE", json={"hanh_dong": "bo", "ma_bam": "x"}).json()["detail"])
    for m in msgs:
        low = m.lower()
        for bad in ("vai", "phiếu", "làn đỏ", "token", "session"):
            assert bad not in low.split() and bad not in low
        assert "anh/chị" in low or "bài" in low


def test_cho_duyet_counts_pending_questions(client_factory):
    app, tc, _ = client_factory([BAI_DO])
    assert tc.get("/api/v5/chu/cho-duyet").json()["cau_hoi"] == 0
    conn = app.state.store.conn
    conn.execute(
        "INSERT INTO office_questions (question_id, session_id, role_slug, role_title, questions_json, status, created_at) "
        "VALUES ('Q1', 's', 'r', 'R', '[]', 'pending', '2026-12-08T00:00:00Z')"
    )
    conn.execute(
        "INSERT INTO office_questions (question_id, session_id, role_slug, role_title, questions_json, status, created_at) "
        "VALUES ('Q2', 's', 'r', 'R', '[]', 'answered', '2026-12-08T00:00:00Z')"
    )
    conn.commit()
    assert tc.get("/api/v5/chu/cho-duyet").json()["cau_hoi"] == 1


def test_pause_state_readable_from_get(client_factory):
    app, tc, _ = client_factory([BAI_DO])
    assert _week(tc, TUAN)["tam_dung"] is False
    tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng 3 ngày"})
    for data in (_week(tc, TUAN), tc.get("/api/v5/chu/cho-duyet").json()):
        assert data["tam_dung"] is True and data["ly_do_tam_dung"] == "đi vắng 3 ngày"
    tc.post("/api/v5/chu/tam-dung", json={"bat": False})
    d = tc.get("/api/v5/chu/cho-duyet").json()
    assert d["tam_dung"] is False and d["ly_do_tam_dung"] == ""


def test_pause_is_atomic_when_queueing_fails(client_factory, monkeypatch):
    from ai_office.webapp import chu_routes

    app, tc, _ = client_factory([BAI_DO])
    real = chu_routes.enqueue_web_instruction

    def boom(*a, **k):
        raise RuntimeError("hàng đợi hỏng")

    monkeypatch.setattr(chu_routes, "enqueue_web_instruction", boom)
    r = tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert r.status_code == 500
    assert so_duyet.paused(app.state.store.conn)[0] is False
    assert _count_events(app, "web_he_thong") == 0
    monkeypatch.setattr(chu_routes, "enqueue_web_instruction", real)
    r = tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert r.status_code == 200 and r.json()["paused"] is True
    assert _count_events(app, "web_he_thong") == 1


@pytest.mark.parametrize(
    ("action", "expected"),
    [("approve", "dong_y"), ("reject", "bo"), ("revise", "sua")],
)
def test_verdict_endpoint_maps_each_action(client_factory, action, expected):
    app, tc, _ = client_factory([BAI_DO])
    assert tc.post(
        "/api/decisions/enqueue", json={"decision_id": "DEC-261208-03C", "department": "marketing", "proposal": "Đề xuất ba"}
    ).status_code == 200
    r = tc.post("/api/decisions/verdict", json={"decision_id": "DEC-261208-03C", "action": action, "actor_name": "CEO"})
    assert r.status_code == 200
    rows = app.state.store.conn.execute("SELECT ma_bai, hanh_dong, nguon FROM owner_approvals").fetchall()
    assert [tuple(x) for x in rows] == [("DEC-261208-03C", expected, "web-de-xuat")]


def test_verdict_invalid_action_writes_no_row(client_factory):
    app, tc, _ = client_factory([BAI_DO])
    r = tc.post("/api/decisions/verdict", json={"decision_id": "DEC-X", "action": "la-la"})
    assert r.status_code == 400
    n = app.state.store.conn.execute("SELECT COUNT(*) FROM sqlite_master WHERE name='owner_approvals'").fetchone()[0]
    assert n == 0 or app.state.store.conn.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0


def test_pause_writes_go_khoi_lich_round(client_factory):
    from ai_office import luot_hen_gio

    app, tc, _ = client_factory([BAI_DO])
    root = app.state.office_root
    assert luot_hen_gio.doc_luot(root, so_duyet.bay_gio()) is None
    assert tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"}).status_code == 200
    now = so_duyet.bay_gio()
    luot = luot_hen_gio.doc_luot(root, now)
    assert luot is not None and luot["loai"] == "go-khoi-lich" and luot["bai"] == []
    assert timedelta(minutes=40) < luot["het_han"] - now <= timedelta(minutes=45)
    assert luot_hen_gio.doc_luot(root, now + timedelta(minutes=50)) is None
    # bấm lại khi lượt còn hạn thì không kéo dài thêm
    het_han = luot["het_han"]
    tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert luot_hen_gio.doc_luot(root, so_duyet.bay_gio())["het_han"] == het_han
    # lượt hết hạn mà vẫn đang tạm dừng: bấm lại ghi lượt mới
    luot_hen_gio.ghi_luot(root, loai="go-khoi-lich", bai=[], het_han=now - timedelta(minutes=1))
    tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert luot_hen_gio.doc_luot(root, so_duyet.bay_gio()) is not None


# ---------- ảnh chủ gửi (Task 11) ----------

JPEG = b"\xff\xd8\xff\xe0" + b"anh" * 10
PNG = b"\x89PNG\r\n\x1a\n" + b"anh" * 10


def _anh(*noi_dung: bytes, ten: str = "anh.jpg") -> dict:
    return {"anh": [{"ten": ten, "du_lieu": base64.b64encode(b).decode("ascii")} for b in noi_dung]}


def _tep_da_luu(ws: Path) -> list[str]:
    d = ws / "dau-vao" / "anh-chu"
    return sorted(p.name for p in d.iterdir()) if d.exists() else []


def test_owner_photos_are_saved_and_queued_once(client_factory):
    app, tc, ws = client_factory([BAI_XANH])
    before = _count_events(app, "web_chi_dao")
    r = tc.post("/api/v5/chu/anh", json=_anh(JPEG, PNG))
    assert r.status_code == 200, r.text
    assert _tep_da_luu(ws) == ["20261215-090000-1.jpg", "20261215-090000-2.png"]
    assert (ws / "dau-vao" / "anh-chu" / "20261215-090000-2.png").read_bytes() == PNG
    assert r.json()["tep"] == ["dau-vao/anh-chu/20261215-090000-1.jpg", "dau-vao/anh-chu/20261215-090000-2.png"]
    assert _count_events(app, "web_chi_dao") == before + 1
    text = app.state.store.conn.execute(
        "SELECT content_text FROM channel_outbox WHERE event_kind = 'web_chi_dao' ORDER BY id DESC LIMIT 1"
    ).fetchone()[0]
    assert text == (
        "Chủ gửi 2 ảnh mới: dau-vao/anh-chu/20261215-090000-1.jpg, dau-vao/anh-chu/20261215-090000-2.png"
    )
    # gửi thêm trong cùng một giây thì không đè ảnh cũ
    assert tc.post("/api/v5/chu/anh", json=_anh(JPEG)).status_code == 200
    assert len(_tep_da_luu(ws)) == 3


@pytest.mark.parametrize(
    "body",
    [
        _anh(b"MZ\x90\x00 chuong trinh", ten="la.exe"),
        _anh(b"MZ\x90\x00 chuong trinh", ten="gia-lam-anh.jpg"),
        _anh(JPEG, b"khong phai anh"),
        _anh(),
        _anh(*[JPEG] * 6),
        _anh(JPEG + b"0" * (10 * 1024 * 1024)),
        {"anh": [{"ten": "x.jpg", "du_lieu": "không phải base64"}]},
    ],
    ids=["exe", "exe-doi-duoi", "mot-tep-hong", "khong-co-anh", "qua-5-anh", "qua-10-mb", "base64-hong"],
)
def test_owner_photos_reject_bad_files(client_factory, body):
    app, tc, ws = client_factory([BAI_XANH])
    before = _count_events(app, "web_chi_dao")
    r = tc.post("/api/v5/chu/anh", json=body)
    assert r.status_code == 400, r.text
    assert "anh/chị" in r.json()["detail"].lower()
    assert _tep_da_luu(ws) == []  # một tệp sai thì không lưu tệp nào
    assert _count_events(app, "web_chi_dao") == before


# ---------- chủ đồng ý bài thì đóng phiếu việc; phiếu bài đăng chỉ duyệt ở Tuần này ----------

MA_PHIEU = "261208-CT07"


def _bai_phieu(ma_bai: str, **kw) -> dict:
    return dict(BAI_XANH, ma_bai=ma_bai, ma_phieu=MA_PHIEU, **kw)


def _tao_phieu(app, status: str = "awaiting_ceo", decision_id: str | None = None) -> str:
    app.state.ops.create_delegated_task(
        title="Viết bài fanpage tuần 14/12", assignee_slug="media", delegated_by="ceo", ticket_type="le",
        requires_ceo_approval=True, task_code=MA_PHIEU,
    )
    c = app.state.store.conn
    c.execute("UPDATE office_tasks SET status = ?, decision_id = ? WHERE task_code = ?", (status, decision_id, MA_PHIEU))
    c.commit()
    return MA_PHIEU


def _trang_thai_phieu(app) -> str:
    return app.state.store.conn.execute(
        "SELECT status FROM office_tasks WHERE task_code = ?", (MA_PHIEU,)
    ).fetchone()[0]


def _bam(tc, ma_bai: str) -> str:
    return next(b["ma_bam"] for b in _week(tc, TUAN)["bai"] if b["ma_bai"] == ma_bai)


def _bam_hanh_dong(tc, ma_bai: str, hanh_dong: str):
    return tc.post(
        f"/api/v5/chu/bai/{ma_bai}", json={"hanh_dong": hanh_dong, "ma_bam": _bam(tc, ma_bai), "ghi_chu": "ok"}
    )


def test_ticket_closes_only_when_every_post_of_it_is_decided(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1"), _bai_phieu("P-2")])
    _tao_phieu(app)
    assert _bam_hanh_dong(tc, "P-1", "dong_y").status_code == 200
    assert _trang_thai_phieu(app) == "awaiting_ceo"
    assert _bam_hanh_dong(tc, "P-2", "dong_y").status_code == 200
    assert _trang_thai_phieu(app) == "done"


def test_ticket_closes_with_one_approved_and_one_dropped(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1"), _bai_phieu("P-2")])
    _tao_phieu(app)
    assert _bam_hanh_dong(tc, "P-1", "dong_y").status_code == 200
    assert _bam_hanh_dong(tc, "P-2", "bo").status_code == 200
    assert _trang_thai_phieu(app) == "done"


def test_ticket_stays_when_a_post_is_sent_back_for_edit(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1"), _bai_phieu("P-2")])
    _tao_phieu(app)
    assert _bam_hanh_dong(tc, "P-1", "sua").status_code == 200
    assert _bam_hanh_dong(tc, "P-2", "dong_y").status_code == 200
    assert _trang_thai_phieu(app) == "awaiting_ceo"


def test_ticket_not_awaiting_ceo_is_left_alone(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1")])
    _tao_phieu(app, status="in_progress")
    assert _bam_hanh_dong(tc, "P-1", "dong_y").status_code == 200
    assert _trang_thai_phieu(app) == "in_progress"


def test_missing_ticket_does_not_fail_the_click(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1")])
    assert _bam_hanh_dong(tc, "P-1", "dong_y").status_code == 200


def _decisions_md(ws: Path) -> str:
    p = ws / "ops" / "DECISIONS.md"
    return p.read_text(encoding="utf-8") if p.exists() else ""


def _dong_de_xuat(ws: Path, did: str) -> str:
    return next((line for line in _decisions_md(ws).splitlines() if did in line), "")


def test_all_posts_dropped_closes_ticket_without_duyet(client_factory):
    app, tc, ws = client_factory([_bai_phieu("P-1"), _bai_phieu("P-2")])
    _tao_phieu(app)
    assert _bam_hanh_dong(tc, "P-1", "bo").status_code == 200
    assert _trang_thai_phieu(app) == "awaiting_ceo"
    assert _bam_hanh_dong(tc, "P-2", "bo").status_code == 200
    assert _trang_thai_phieu(app) == "done"
    assert "**DUYỆT**" not in _decisions_md(ws)
    ev = app.state.store.conn.execute(
        "SELECT bubble_text FROM choreography_events WHERE event_type = 'task_closed_by_owner_posts'"
    ).fetchall()
    assert [r[0] for r in ev] == [f"[{MA_PHIEU}] Chủ bỏ hết bài"]


def test_ticket_close_note_when_a_post_is_approved(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1"), _bai_phieu("P-2")])
    _tao_phieu(app)
    _bam_hanh_dong(tc, "P-1", "bo")
    _bam_hanh_dong(tc, "P-2", "dong_y")
    ev = app.state.store.conn.execute(
        "SELECT bubble_text FROM choreography_events WHERE event_type = 'task_closed_by_owner_posts'"
    ).fetchall()
    assert [r[0] for r in ev] == [f"[{MA_PHIEU}] Chủ đã quyết bài ở Tuần này"]


def test_closing_by_posts_never_writes_decisions_md(client_factory):
    app, tc, ws = client_factory([_bai_phieu("P-1"), _bai_phieu("P-2")])
    did = "DEC-261208-09P"
    assert tc.post(
        "/api/decisions/enqueue", json={"decision_id": did, "department": "marketing", "proposal": "Duyệt bài"}
    ).status_code == 200
    _tao_phieu(app, decision_id=did)
    truoc = _decisions_md(ws)
    assert truoc and did in truoc
    assert _bam_hanh_dong(tc, "P-1", "dong_y").status_code == 200
    assert _bam_hanh_dong(tc, "P-2", "bo").status_code == 200
    assert _trang_thai_phieu(app) == "done"
    assert _decisions_md(ws) == truoc  # không một byte nào đổi
    assert so_duyet.trang_thai_bai(app.state.store.conn, did, "") == "cho"  # đề xuất chưa có lời quyết nào


def test_unrelated_red_decision_linked_by_ma_phieu_stays_pending_and_owner_can_reject(client_factory):
    app, tc, ws = client_factory([_bai_phieu("P-1")])
    did = "DEC-261208-05R"
    assert tc.post(
        "/api/decisions/enqueue",
        json={"decision_id": did, "department": "marketing", "proposal": "Chạy quảng cáo 500.000đ/ngày (Làn Đỏ)"},
    ).status_code == 200
    _tao_phieu(app, decision_id=did)
    assert tc.get("/api/v4/state").json()["pending_decisions_count"] == 1
    # Chủ chỉ bấm "Bỏ" trên bài vô hại mang mã phiếu này.
    assert _bam_hanh_dong(tc, "P-1", "bo").status_code == 200
    assert _trang_thai_phieu(app) == "done"
    dong = _dong_de_xuat(ws, did)
    assert dong and "**DUYỆT**" not in dong and "Chờ CEO duyệt" in dong
    st = tc.get("/api/v4/state").json()
    assert st["pending_decisions_count"] == 1
    assert [d["state"] for d in st["decisions"] if d["decision_id"].upper() == did] == ["pending"]
    # Đề xuất vẫn quyết được ở chỗ cũ.
    r = tc.post("/api/decisions/verdict", json={"decision_id": did, "action": "reject", "actor_name": "Chủ"})
    assert r.status_code == 200, r.text
    assert "**BÁC BỎ**" in _dong_de_xuat(ws, did)
    assert tc.get("/api/v4/state").json()["pending_decisions_count"] == 0


def test_verdict_on_post_ticket_decision_works_normally(client_factory):
    app, tc, ws = client_factory([_bai_phieu("P-1")])
    assert tc.post(
        "/api/decisions/enqueue", json={"decision_id": "DEC-261208-09P", "department": "marketing", "proposal": "Duyệt bài"}
    ).status_code == 200
    _tao_phieu(app, decision_id="DEC-261208-09P")
    r = tc.post("/api/decisions/verdict", json={"decision_id": "DEC-261208-09P", "action": "approve", "actor_name": "CEO"})
    assert r.status_code == 200
    assert _trang_thai_phieu(app) == "done"
    assert "**DUYỆT**" in _dong_de_xuat(ws, "DEC-261208-09P")


def test_pending_decisions_count_includes_post_ticket_decisions(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1")])
    for did in ("DEC-261208-09P", "DEC-261208-09Q"):
        assert tc.post(
            "/api/decisions/enqueue", json={"decision_id": did, "department": "marketing", "proposal": "Đề xuất " + did}
        ).status_code == 200
    assert tc.get("/api/v4/state").json()["pending_decisions_count"] == 2
    _tao_phieu(app, decision_id="DEC-261208-09P")
    assert tc.get("/api/v4/state").json()["pending_decisions_count"] == 2


def test_closing_by_posts_unlocks_dependants_only(client_factory):
    app, tc, _ = client_factory([_bai_phieu("P-1")])
    _tao_phieu(app)
    app.state.ops.create_delegated_task(
        title="Bước sau", assignee_slug="media", delegated_by="ceo", ticket_type="le", task_code="261208-CT08",
        depends_on_code=MA_PHIEU,
    )
    c = app.state.store.conn
    c.execute("UPDATE office_tasks SET status = 'not_started' WHERE task_code = '261208-CT08'")
    c.commit()
    truoc = c.execute("SELECT total_done_tasks FROM trust_ladder WHERE agent_slug = 'media'").fetchone()
    assert _bam_hanh_dong(tc, "P-1", "dong_y").status_code == 200
    assert _trang_thai_phieu(app) == "done"
    assert c.execute("SELECT status FROM office_tasks WHERE task_code = '261208-CT08'").fetchone()[0] == "in_progress"
    sau = c.execute("SELECT total_done_tasks FROM trust_ladder WHERE agent_slug = 'media'").fetchone()
    assert (truoc[0] if truoc else None) == (sau[0] if sau else None)  # không cộng điểm như một lời duyệt


# ---------- Tạm dừng: báo người cài đặt gỡ bài đang hẹn trên Facebook ----------


@pytest.fixture()
def ky_thuat(monkeypatch):
    from ai_office import thong_bao

    tin: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (tin.append(text) or True))
    return tin


def test_pause_tells_installer_once_which_scheduled_posts_to_remove(client_factory, ky_thuat):
    app, tc, _ = client_factory([BAI_DO, BAI_XANH, dict(BAI_XANH, ma_bai="T1214-03", gio_dang="2026-12-18T11:30:00+07:00")])
    conn = app.state.store.conn
    bai = {b["ma_bai"]: b for b in _week(tc, TUAN)["bai"]}
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=bai["T1214-01"]["ma_bam"], trang_thai="da_hen")
    ghi_dang(conn, ma_bai="T1214-02", ma_bam=bai["T1214-02"]["ma_bam"], trang_thai="dang_hen")
    ghi_dang(conn, ma_bai="T1214-02", ma_bam=bai["T1214-02"]["ma_bam"], trang_thai="go_khoi_lich")  # đã gỡ
    assert tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"}).status_code == 200
    assert len(ky_thuat) == 1
    tin = ky_thuat[0]
    assert "T1214-01 (Thứ Năm, 8 giờ tối)" in tin
    assert "T1214-02" not in tin and "T1214-03" not in tin
    assert "ai-office dang-bai chot <mã bài> --go-khoi-lich" in tin
    # Bấm lại khi đang tạm dừng: không báo thêm.
    tc.post("/api/v5/chu/tam-dung", json={"bat": True, "ly_do": "đi vắng"})
    assert len(ky_thuat) == 1


def test_pause_without_scheduled_posts_sends_nothing(client_factory, ky_thuat):
    app, tc, _ = client_factory([BAI_DO])
    assert tc.post("/api/v5/chu/tam-dung", json={"bat": True}).status_code == 200
    assert ky_thuat == []


def test_pause_still_works_when_the_installer_notice_breaks(client_factory, monkeypatch):
    from ai_office import thong_bao

    app, tc, _ = client_factory([BAI_DO])
    conn = app.state.store.conn
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=_week(tc, TUAN)["bai"][0]["ma_bam"], trang_thai="da_hen")

    def hong(*a, **k):
        raise RuntimeError("telegram hỏng")

    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", hong)
    r = tc.post("/api/v5/chu/tam-dung", json={"bat": True})
    assert r.status_code == 200 and r.json()["paused"] is True
    assert so_duyet.paused(conn)[0] is True


def test_go_khoi_lich_mot_bai_bo_bai_va_giao_thang_dang_bai(client_factory):
    """10/12/2026: chủ gỡ một bài đang hẹn ngay trên web; lệnh vào thẳng hàng của Đăng bài, bài không bị hẹn lại."""
    from ai_office.dang_bai_cong_cu import dang_bai_ghi_so

    app, tc, _ = client_factory([BAI_DO, BAI_XANH])
    conn = app.state.store.conn
    b = _week(tc, TUAN)["bai"][1]
    assert b["ma_bai"] == "T1214-02"
    # Chưa hẹn thì không gỡ được.
    assert tc.post("/api/v5/chu/bai/T1214-02/go-khoi-lich").status_code == 409
    record(conn, ma_bai="T1214-02", ma_bam=b["ma_bam"], hanh_dong="dong_y", now=BAY_GIO)
    # Đăng bài không tự ghi gỡ khỏi lịch khi chủ chưa bấm gỡ.
    assert dang_bai_ghi_so(conn, "T1214-02", b["ma_bam"], "go_khoi_lich")["ok"] is False
    from ai_office.dang_bai_cong_cu import dang_bai_go_kiem as _kiem

    assert _kiem(app.state.office_root, conn, "T1214-02", now=BAY_GIO)["duoc_go"] is False  # chưa hẹn
    ghi_dang(conn, ma_bai="T1214-02", ma_bam=b["ma_bam"], trang_thai="da_hen", gio_dang="2026-12-16T11:30:00+07:00")

    assert _kiem(app.state.office_root, conn, "T1214-02", now=BAY_GIO)["duoc_go"] is False  # chủ chưa bấm gỡ
    r = tc.post("/api/v5/chu/bai/T1214-02/go-khoi-lich")
    assert r.status_code == 200, r.text
    inbox_id = r.json()["inbox_id"]
    assert trang_thai_bai(conn, "T1214-02", b["ma_bam"]) == "bo"
    hang = conn.execute("SELECT target_role, delivered_at FROM channel_outbox WHERE id = ?", (inbox_id,)).fetchone()
    assert hang[0] == "dang-bai" and hang[1]  # không vào hàng Trực ban (CEO)
    nd = conn.execute("SELECT vai, noi_dung FROM danh_thuc ORDER BY id DESC LIMIT 1").fetchone()
    assert nd[0] == "dang-bai" and "T1214-02" in nd[1] and 'trang_thai=\\"go_khoi_lich\\"' not in nd[1]
    assert 'trang_thai="go_khoi_lich"' in nd[1] and f"inbox_id={inbox_id}" in nd[1]
    assert "Move to Drafts" in nd[1] and "Không chọn Delete post" in nd[1]  # gỡ về bản nháp, lấy lại được
    sau = _week(tc, TUAN)["bai"][1]
    assert sau["trang_thai"] == "bo" and sau["trang_thai_dang"] == "da_hen"

    # Bấm lại khi bài vẫn còn trong lịch: gửi lại lệnh, không ghi thêm "bỏ".
    so_bo = conn.execute("SELECT COUNT(*) FROM owner_approvals WHERE ma_bai = 'T1214-02' AND hanh_dong = 'bo'").fetchone()[0]
    assert tc.post("/api/v5/chu/bai/T1214-02/go-khoi-lich").status_code == 200
    assert conn.execute(
        "SELECT COUNT(*) FROM owner_approvals WHERE ma_bai = 'T1214-02' AND hanh_dong = 'bo'"
    ).fetchone()[0] == so_bo

    # Đăng bài kiểm ý chủ từ sổ duyệt (không từ lời nhắn) trước khi gỡ.
    from ai_office.dang_bai_cong_cu import dang_bai_go_kiem

    kiem = dang_bai_go_kiem(app.state.office_root, conn, "T1214-02", now=BAY_GIO)
    assert kiem["duoc_go"] is True and kiem["gio"] == "11" and kiem["phut"] == "30" and kiem["ngay"] == "16/12/2026"
    assert kiem["nguon"] == "web" and kiem["dong_dau"]
    # Đăng bài gỡ xong thì ghi được; bài hết đang hẹn và không gỡ lại được nữa.
    assert dang_bai_ghi_so(conn, "T1214-02", b["ma_bam"], "go_khoi_lich")["ok"] is True
    assert trang_thai_dang(conn, "T1214-02") == "go_khoi_lich"
    assert tc.post("/api/v5/chu/bai/T1214-02/go-khoi-lich").status_code == 409
