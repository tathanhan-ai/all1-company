"""API /api/v6: nhân sự, lượt chạy, tổng quan; `dang_chay` thật; ghi chỉ cho chủ."""
from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.bai_tuan import VN_TZ
from ai_office.bridges.decision_writer import enqueue_decision_request
from ai_office.desktop_bridge import touch_heartbeat
from ai_office.hang_viec import CAU_CHAY_NGAY
from ai_office.luot_chay import bat_dau_luot, ket_thuc_luot

SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_CONTENT = "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-09 | ĐANG DÙNG |"
KHOA_NHAN_SU = {
    "slug", "ten", "chuc_danh", "phong", "la_truong_phong", "bao_cao_cho", "trang_thai",
    "nhan_trang_thai", "luot_chay_cuoi", "so_phieu_dang_lam", "so_phieu_cho_cham", "local_id", "link_doan_chat",
}  # fmt: skip
KHOA_LUOT = {
    "id", "vai", "ten_vai", "ma_phieu", "ly_do", "nhan_ly_do", "bat_dau_luc", "ket_thuc_luc",
    "ket_qua", "nhan_ket_qua", "so_cong_cu", "tom_tat", "local_id",
}  # fmt: skip


@pytest.fixture()
def env(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(
        office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET
    )
    with TestClient(app) as tc:
        for vai in ("leader", "content"):
            app.state.ops.enable_role(vai)
        yield app, tc, ws


def _conn(app):
    return app.state.ops.conn


def _db(app) -> str:
    return app.state.store.db_path_str


def _so_phien(root: Path, *dong: str) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU_SO + "\n|---|---|---|---|---|---|---|---|\n"
        + "".join(d + "\n" for d in dong) + "\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )  # fmt: skip


def _content_song(app, ws: Path) -> None:
    _so_phien(ws, DONG_CONTENT)
    touch_heartbeat(_db(app), session_id="S2", role="phien", state="cho_lenh")


def _tao(tc, **kw) -> str:
    r = tc.post("/api/v6/phieu", json={"tieu_de": "Viết bài Tết", "nguoi_nhan": "content", **kw}, headers=HDR)
    assert r.status_code == 200, r.text
    return r.json()["phieu"]["ma"]


def _ns(tc, slug: str) -> dict:
    return next(x for x in tc.get("/api/v6/nhan-su").json()["nhan_su"] if x["slug"] == slug)


def test_ghi_can_ma_chu(env):
    _, tc, _ = env
    assert tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": True}).status_code == 403
    assert tc.post("/api/v6/nhan-su/content/chay-ngay").status_code == 403
    assert tc.get("/api/v6/nhan-su").status_code == 200


def test_nhan_su_thu_tu_va_bao_cao_cho(env):
    _, tc, _ = env
    ds = tc.get("/api/v6/nhan-su").json()["nhan_su"]
    slugs = [x["slug"] for x in ds]
    # CEO, rồi các trưởng phòng (theo tên phòng, slug), rồi chuyên viên cùng cách sắp.
    assert slugs[:3] == ["ceo", "leader", "media"]
    assert slugs.index("leader") < slugs.index("content") and slugs.index("media") < slugs.index("content")
    for x in ds:
        assert set(x) == KHOA_NHAN_SU
    by = {x["slug"]: x for x in ds}
    assert by["ceo"]["bao_cao_cho"] is None
    assert by["ceo"]["chuc_danh"] == "Điều hành"
    assert by["leader"]["bao_cao_cho"] == "ceo"
    assert by["leader"]["la_truong_phong"] is True
    assert by["leader"]["chuc_danh"].startswith("Trưởng phòng ")
    assert by["content"]["bao_cao_cho"] == "leader"
    assert by["content"]["chuc_danh"].startswith("Chuyên viên ")


def test_nhan_su_trang_thai(env):
    app, tc, ws = env
    assert _ns(tc, "content")["trang_thai"] == "chua_co_doan_chat"
    _content_song(app, ws)
    c = _ns(tc, "content")
    assert (c["trang_thai"], c["local_id"]) == ("ranh", "local_c")
    bat_dau_luot(_conn(app), vai="content", session_id="S2", ly_do="giao_viec")
    assert _ns(tc, "content")["trang_thai"] == "dang_chay"
    r = tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": True}, headers=HDR)
    assert r.json()["nhan_su"]["trang_thai"] == "tam_dung"
    assert r.json()["nhan_su"]["nhan_trang_thai"] == "Đang tạm dừng"


def test_nhan_su_chi_tiet(env):
    app, tc, ws = env
    assert tc.get("/api/v6/nhan-su/khong-co").status_code == 404
    for i in range(12):
        _tao(tc, tieu_de=f"Việc {i}")
    bat_dau_luot(_conn(app), vai="content", session_id="S2", ly_do="giao_viec")
    d = tc.get("/api/v6/nhan-su/content").json()
    assert set(d) == {"nhan_su", "phieu_gan_day", "luot_chay"}
    assert set(d["nhan_su"]) == KHOA_NHAN_SU
    assert len(d["phieu_gan_day"]) == 10
    assert len(d["luot_chay"]) == 1 and set(d["luot_chay"][0]) == KHOA_LUOT


def test_chay_ngay(env):
    app, tc, ws = env
    tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": True}, headers=HDR)
    r = tc.post("/api/v6/nhan-su/content/chay-ngay", headers=HDR)
    assert r.status_code == 409 and r.json()["detail"] == "Nhân sự đang tạm dừng"
    tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": False}, headers=HDR)
    r = tc.post("/api/v6/nhan-su/content/chay-ngay", headers=HDR)
    assert r.status_code == 200
    j = r.json()
    assert set(j) == {"ok", "da_gui", "ly_do_khong_gui", "link_mo_doan_chat"}
    assert j["da_gui"] is False and "Chưa ai nhận" in j["ly_do_khong_gui"]
    assert tc.post("/api/v6/nhan-su/khong-co/chay-ngay", headers=HDR).status_code == 404
    _content_song(app, ws)
    r = tc.post("/api/v6/nhan-su/content/chay-ngay", headers=HDR)
    assert r.json()["da_gui"] is True and r.json()["ly_do_khong_gui"] is None
    rows = _conn(app).execute("SELECT noi_dung FROM danh_thuc WHERE vai = 'content' AND ly_do = 'chay_ngay'").fetchall()
    assert rows and any(CAU_CHAY_NGAY in str(x[0]) for x in rows)


def test_chay_ngay_vai_tat(env):
    _, tc, _ = env
    r = tc.post("/api/v6/nhan-su/seeding/chay-ngay", headers=HDR)
    assert r.status_code == 400
    assert "tắt" in r.json()["detail"]


def test_tam_dung_tra_nhan_su(env):
    _, tc, _ = env
    r = tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": True}, headers=HDR)
    assert r.json()["ok"] is True and r.json()["nhan_su"]["trang_thai"] == "tam_dung"
    r = tc.post("/api/v6/nhan-su/content/tam-dung", json={"tam_dung": False}, headers=HDR)
    assert r.json()["nhan_su"]["trang_thai"] != "tam_dung"
    assert tc.post("/api/v6/nhan-su/khong-co/tam-dung", json={"tam_dung": True}, headers=HDR).status_code == 404


def test_luot_chay_api(env):
    app, tc, _ = env
    c = _conn(app)
    for i, (vai, ma) in enumerate([("content", "A"), ("leader", "B"), ("content", "B")]):
        bat_dau_luot(c, vai=vai, session_id=f"X{i}", ly_do="giao_viec", ma_phieu=ma)
        ket_thuc_luot(c, session_id=f"X{i}", tom_tat="xong")
    ds = tc.get("/api/v6/luot-chay").json()["luot_chay"]
    assert [x["id"] for x in ds] == sorted((x["id"] for x in ds), reverse=True)
    assert all(set(x) == KHOA_LUOT for x in ds)
    assert {x["vai"] for x in tc.get("/api/v6/luot-chay?vai=content").json()["luot_chay"]} == {"content"}
    assert len(tc.get("/api/v6/luot-chay?ma_phieu=B").json()["luot_chay"]) == 2
    assert len(tc.get("/api/v6/luot-chay?vai=content&ma_phieu=B").json()["luot_chay"]) == 1
    for i in range(210):
        c.execute("INSERT INTO luot_chay (vai, session_id, ly_do, bat_dau_luc, ket_qua) VALUES ('content', ?, 'khac', '2026-12-09T00:00:00+00:00', 'thanh_cong')", (f"Z{i}",))
    c.commit()
    assert len(tc.get("/api/v6/luot-chay?gioi_han=500").json()["luot_chay"]) == 200
    assert len(tc.get("/api/v6/luot-chay").json()["luot_chay"]) == 20


def test_dto_dang_chay(env):
    app, tc, _ = env
    m, k = _tao(tc, tieu_de="M"), _tao(tc, tieu_de="K")
    touch_heartbeat(_db(app), session_id="S2", role="phien", state="dang_lam")
    bat_dau_luot(_conn(app), vai="content", session_id="S2", ly_do="giao_viec", ma_phieu=m)
    assert tc.get(f"/api/v6/phieu/{m}").json()["phieu"]["dang_chay"] is True
    assert tc.get(f"/api/v6/phieu/{k}").json()["phieu"]["dang_chay"] is False
    ds = {p["ma"]: p["dang_chay"] for p in tc.get("/api/v6/phieu").json()["phieu"]}
    assert ds[m] is True and ds[k] is False


def test_thong_ke_co_luot_chay(env):
    app, tc, _ = env
    c = _conn(app)
    bat_dau_luot(c, vai="content", session_id="T1", ly_do="giao_viec")
    ket_thuc_luot(c, session_id="T1")
    bat_dau_luot(c, vai="content", session_id="T2", ly_do="giao_viec")
    ket_thuc_luot(c, session_id="T2", loi=True)
    bat_dau_luot(c, vai="leader", session_id="T3", ly_do="giao_viec")
    ngay = tc.get("/api/v6/thong-ke").json()["ngay"]
    assert len(ngay) == 14
    assert all(set(n["luot_chay"]) == {"thanh_cong", "loi"} for n in ngay)
    assert ngay[-1]["luot_chay"] == {"thanh_cong": 1, "loi": 1}
    assert ngay[0]["luot_chay"] == {"thanh_cong": 0, "loi": 0}
    assert tc.get("/api/v6/thong-ke?vai=leader").json()["ngay"][-1]["luot_chay"] == {"thanh_cong": 0, "loi": 0}


def test_tong_quan(env):
    app, tc, ws = env
    c = _conn(app)
    t = tc.get("/api/v6/tong-quan").json()
    assert set(t) == {"nhan_su_dang_bat", "viec_dang_lam", "chi_tieu_thang_vnd", "cho_duyet", "dang_chay"}
    assert t["nhan_su_dang_bat"] == len([r for r in app.state.ops.get_roster(active_only=True)])
    hom = datetime.now(VN_TZ)
    thang_truoc = (hom.replace(day=1) - timedelta(days=1)).date().isoformat()
    for ngay, tien in ((hom.date().isoformat(), 200000), (thang_truoc, 999)):
        c.execute(
            "INSERT INTO cost_entries (cost_date, title, cost_group, amount_vnd, created_at) VALUES (?, 'x', 'ads', ?, ?)",
            (ngay, tien, ngay),
        )
    c.commit()
    assert tc.get("/api/v6/tong-quan").json()["chi_tieu_thang_vnd"] == 200000

    a, b = _tao(tc, tieu_de="A"), _tao(tc, tieu_de="B")
    c.execute("UPDATE office_tasks SET status = 'awaiting_ceo', decision_id = NULL WHERE task_code = ?", (a,))
    c.commit()
    enqueue_decision_request(ws / "ops" / "DECISIONS.md", decision_id="D-1", department="content", proposal="Chạy ads")
    assert tc.get("/api/v6/tong-quan").json()["cho_duyet"] == 2
    c.execute("UPDATE office_tasks SET status = 'awaiting_ceo', decision_id = 'd-1 ' WHERE task_code = ?", (b,))
    c.commit()
    assert tc.get("/api/v6/tong-quan").json()["cho_duyet"] == 2

    touch_heartbeat(_db(app), session_id="S2", role="phien", state="dang_lam")
    bat_dau_luot(c, vai="content", session_id="S2", ly_do="giao_viec")
    t = tc.get("/api/v6/tong-quan").json()
    assert t["dang_chay"] == 1
