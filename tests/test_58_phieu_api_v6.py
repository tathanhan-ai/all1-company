"""API /api/v6: phiếu, bình luận, hoạt động, dự án, mục tiêu, thống kê; ghi chỉ cho chủ."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.bai_tuan import VN_TZ
from ai_office.phieu_giao import CAU_KHONG_KEO_TAY

SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
SAU_DONG = {
    "muc_tieu": "Ra 3 bài giới thiệu cà phê rang mộc",
    "han": "3 ngày",
    "ngan_sach_vnd": 0,
    "rang_buoc": "Đúng bộ nhận diện",
    "xong_khi": "Đạt >= 8/10 điểm chấm chéo",
    "can_toi_duyet": "Bài đăng cuối",
}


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
        app.state.ops.enable_role("content")
        yield app, tc, ws


def _tao(tc, **kw) -> str:
    body = {"tieu_de": "Viết bài Tết", "nguoi_nhan": "content", **kw}
    r = tc.post("/api/v6/phieu", json=body, headers=HDR)
    assert r.status_code == 200, r.text
    return r.json()["phieu"]["ma"]


def test_ghi_can_ma_chu(env):
    _, tc, _ = env
    ma = _tao(tc)
    cac_duong = [
        ("POST", "/api/v6/phieu", {"tieu_de": "x"}),
        ("PATCH", f"/api/v6/phieu/{ma}", {"tieu_de": "y"}),
        ("POST", f"/api/v6/phieu/{ma}/binh-luan", {"noi_dung": "z"}),
        ("POST", "/api/v6/du-an", {"ten": "A"}),
        ("POST", "/api/v6/muc-tieu", {"ten": "B"}),
    ]
    for method, path, body in cac_duong:
        assert tc.request(method, path, json=body).status_code == 403, (method, path)
    assert tc.get("/api/v6/phieu").status_code == 200


def test_tao_va_doc_phieu(env):
    app, tc, _ = env
    ma = _tao(tc)
    p = tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]
    assert p["trang_thai"] == "todo"
    assert p["nhan_trang_thai"] == "Cần làm"
    assert p["nguoi_tao"] == "chu"
    ten = next(r["display_name"] for r in app.state.ops.get_roster(active_only=False) if r["slug"] == "content")
    assert p["ten_nguoi_nhan"] == ten
    assert p["dang_chay"] is False
    assert tc.get("/api/v6/phieu/KHONG-CO").status_code == 404


def test_loc_theo_trang_thai_hien_thi(env):
    app, tc, ws = env
    a, b, c = _tao(tc, tieu_de="A"), _tao(tc, tieu_de="B"), _tao(tc, tieu_de="C")
    conn = app.state.store.conn
    for ma, st in ((a, "review"), (b, "awaiting_ceo")):  # bảng là nguồn duy nhất: tệp phiếu chỉ là bản sao
        conn.execute("UPDATE office_tasks SET status=? WHERE task_code=?", (st, ma))
    conn.commit()
    ma = {p["ma"] for p in tc.get("/api/v6/phieu", params={"trang_thai": "in_review"}).json()["phieu"]}
    assert ma == {a, b}
    assert c not in ma


def test_tim_khong_dau(env):
    _, tc, _ = env
    ma = _tao(tc)
    _tao(tc, tieu_de="Chuyện khác")
    ds = tc.get("/api/v6/phieu", params={"q": "viet bai tet"}).json()["phieu"]
    assert [p["ma"] for p in ds] == [ma]


def test_huy_tren_web_khong_bi_tep_ghi_de(env):
    _, tc, ws = env
    ma = _tao(tc)
    r = tc.patch(f"/api/v6/phieu/{ma}", json={"trang_thai": "cancelled"}, headers=HDR)
    assert r.status_code == 200 and r.json()["phieu"]["trang_thai"] == "cancelled"
    assert tc.get("/api/v4/state").status_code == 200
    assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["trang_thai"] == "cancelled"
    tep = (ws / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    assert "trang_thai: HUỶ" in tep


def test_patch_doi_tieu_de_sua_tep(env):
    _, tc, ws = env
    ma = _tao(tc)
    r = tc.patch(f"/api/v6/phieu/{ma}", json={"tieu_de": "Tiêu đề mới", "uu_tien": "high"}, headers=HDR)
    assert r.status_code == 200
    assert r.json()["phieu"]["tieu_de"] == "Tiêu đề mới" and r.json()["phieu"]["uu_tien"] == "high"
    assert "ten: Tiêu đề mới" in (ws / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    assert tc.patch("/api/v6/phieu/KHONG-CO", json={"mo_ta": "x"}, headers=HDR).status_code == 404
    assert tc.patch(f"/api/v6/phieu/{ma}", json={"uu_tien": "sai"}, headers=HDR).status_code == 400


def test_patch_buoc_khong_hop_le_409(env):
    app, tc, _ = env
    ma = _tao(tc)
    app.state.store.conn.execute("UPDATE office_tasks SET status='in_progress' WHERE task_code=?", (ma,))
    app.state.store.conn.commit()
    r = tc.patch(f"/api/v6/phieu/{ma}", json={"trang_thai": "done"}, headers=HDR)
    assert r.status_code == 409
    assert r.json()["detail"] == CAU_KHONG_KEO_TAY


def test_giao_ceo_kem_6_dong(env):
    _, tc, _ = env
    r = tc.post(
        "/api/v6/phieu", json={"tieu_de": "Mục tiêu", "nguoi_nhan": "ceo", "sau_dong": SAU_DONG}, headers=HDR
    )
    assert r.status_code == 200, r.text
    j = r.json()
    assert j["loai"] == "muc_tieu" and j["ma_phieu"] and isinstance(j["muc_tieu_id"], int)
    for ma in j["ma_phieu"]:
        assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["muc_tieu_id"] == j["muc_tieu_id"]
    v4 = tc.post("/api/v4/goals/submit", json={**SAU_DONG, "muc_tieu": "Mục tiêu khác hẳn"}, headers=HDR)
    assert v4.status_code == 200
    assert {"ok", "tasks_created", "ceo_copy_command"} <= set(v4.json())


def test_6_dong_chi_cho_ceo(env):
    _, tc, _ = env
    r = tc.post(
        "/api/v6/phieu", json={"tieu_de": "x", "nguoi_nhan": "content", "sau_dong": SAU_DONG}, headers=HDR
    )
    assert r.status_code == 400


def test_binh_luan_va_hoat_dong_qua_api(env):
    _, tc, _ = env
    ma = _tao(tc)
    r = tc.post(f"/api/v6/phieu/{ma}/binh-luan", json={"noi_dung": "Nhớ ghi rõ giá"}, headers=HDR)
    assert r.status_code == 200 and {"ok", "id", "mo_lai", "trang_thai"} <= set(r.json())
    binh_luan = tc.get(f"/api/v6/phieu/{ma}/binh-luan").json()["binh_luan"]
    # Không đoạn chat nào đang mở nên phiếu còn có bình luận hệ thống "Chưa ai nhận"; chỉ đếm bình luận của chủ.
    assert len([b for b in binh_luan if b["tac_gia_loai"] == "chu"]) == 1
    assert any(h["loai"] == "tao" for h in tc.get(f"/api/v6/phieu/{ma}/hoat-dong").json()["hoat_dong"])
    assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["so_binh_luan"] == len(binh_luan)


def test_du_an_va_muc_tieu(env):
    _, tc, _ = env
    r = tc.post("/api/v6/du-an", json={"ten": "Dự án Tết", "mau": "#112233"}, headers=HDR)
    assert r.status_code == 200
    da = r.json()["du_an"]
    assert tc.post("/api/v6/du-an", json={"ten": "X", "mau": "đỏ"}, headers=HDR).status_code == 400
    ma = _tao(tc, du_an_id=da["id"])
    d = tc.get(f"/api/v6/du-an/{da['id']}").json()
    assert [p["ma"] for p in d["phieu"]] == [ma]
    assert tc.get("/api/v6/du-an/9999").status_code == 404
    assert any(x["id"] == da["id"] for x in tc.get("/api/v6/du-an").json()["du_an"])
    m = tc.post("/api/v6/muc-tieu", json={"ten": "Mục tiêu Tết"}, headers=HDR)
    assert m.status_code == 200
    assert any(x["ten"] == "Mục tiêu Tết" for x in tc.get("/api/v6/muc-tieu").json()["muc_tieu"])


def test_thong_ke_14_ngay(env):
    _, tc, _ = env
    _tao(tc, uu_tien="high")
    ngay = tc.get("/api/v6/thong-ke").json()["ngay"]
    assert len(ngay) == 14
    assert ngay[-1]["ngay"] == datetime.now(VN_TZ).strftime("%Y-%m-%d")
    assert ngay[-1]["theo_trang_thai"].get("todo") == 1
    assert ngay[-1]["theo_uu_tien"].get("high") == 1
    assert ngay[0]["theo_trang_thai"] == {}
    assert len(tc.get("/api/v6/thong-ke", params={"vai": "content"}).json()["ngay"]) == 14


def test_chu_routes_khong_doi(env):
    _, tc, _ = env
    r = tc.get("/api/v5/chu/den")
    assert r.status_code == 200
    assert set(r.json()) == {"mau", "cau", "viec", "goi"}


def test_lan_do_theo_can_chu_duyet(env):
    app, tc, ws = env
    thuong, do = _tao(tc, tieu_de="Thường"), _tao(tc, tieu_de="Cần duyệt")
    app.state.store.conn.execute("UPDATE office_tasks SET requires_ceo_approval=1 WHERE task_code=?", (do,))
    app.state.store.conn.commit()
    assert tc.get(f"/api/v6/phieu/{do}").json()["phieu"]["lan_do"] is True
    assert tc.get(f"/api/v6/phieu/{thuong}").json()["phieu"]["lan_do"] is False


def test_patch_muc_tieu_ben_qua_dong_bo(env):
    app, tc, ws = env
    ma = _tao(tc)
    m = tc.post("/api/v6/muc-tieu", json={"ten": "Mục tiêu Xuân"}, headers=HDR).json()["muc_tieu"]
    assert tc.patch(f"/api/v6/phieu/{ma}", json={"muc_tieu_id": m["id"]}, headers=HDR).status_code == 200
    ds = tc.get("/api/v6/phieu").json()["phieu"]  # đồng bộ tệp
    p = next(x for x in ds if x["ma"] == ma)
    assert p["muc_tieu_id"] == m["id"]
    row = app.state.store.conn.execute("SELECT goal_title FROM office_tasks WHERE task_code=?", (ma,)).fetchone()
    assert row[0] == "Mục tiêu Xuân"
    assert "muc_tieu: Mục tiêu Xuân" in (ws / "tasks" / f"{ma}.md").read_text(encoding="utf-8")


def test_patch_nguyen_khoi(env):
    app, tc, ws = env
    ma = _tao(tc)
    app.state.store.conn.execute("UPDATE office_tasks SET status='in_progress' WHERE task_code=?", (ma,))
    app.state.store.conn.commit()
    tep = ws / "tasks" / f"{ma}.md"
    truoc = tep.read_text(encoding="utf-8")
    r = tc.patch(f"/api/v6/phieu/{ma}", json={"tieu_de": "Doi ten", "trang_thai": "done"}, headers=HDR)
    assert r.status_code == 409
    assert app.state.store.conn.execute("SELECT title FROM office_tasks WHERE task_code=?", (ma,)).fetchone()[0] == "Viết bài Tết"
    assert tep.read_text(encoding="utf-8") == truoc
    r = tc.patch(f"/api/v6/phieu/{ma}", json={"mo_ta": "x", "nguoi_nhan": "khong-co-vai"}, headers=HDR)
    assert r.status_code == 400
    assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["mo_ta"] == ""


def test_patch_ghi_than_tep(env):
    _, tc, ws = env
    ma = _tao(tc)
    r = tc.patch(
        f"/api/v6/phieu/{ma}", json={"tieu_de": "Tên  mới", "mo_ta": "Dòng một\ndòng hai"}, headers=HDR
    )
    assert r.status_code == 200
    txt = (ws / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    assert f"# {ma} Tên mới\n" in txt
    assert "## Mô tả\n\nDòng một\ndòng hai\n" in txt  # tệp sao: mô tả nằm nguyên ở mục "Mô tả"


def test_patch_trang_thai_la_400(env):
    _, tc, _ = env
    ma = _tao(tc)
    for tt in ("xong", "DONE", "awaiting_ceo", ""):
        r = tc.patch(f"/api/v6/phieu/{ma}", json={"trang_thai": tt}, headers=HDR)
        assert r.status_code in (200, 400), (tt, r.status_code)
        if tt:
            assert r.status_code == 400, tt
    assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["trang_thai"] == "todo"


def test_loi_khoa_tep_tra_500_tieng_viet(env, monkeypatch):
    from fastapi import HTTPException

    from ai_office.webapp import phieu_routes

    app, tc, _ = env
    ma = _tao(tc)

    def khoa(*a, **k):
        raise PermissionError(13, "Permission denied", "tasks/x.md")

    # Bảng đã commit: tệp sao bị khoá không làm hỏng việc vừa ghi (lần đồng bộ sau sinh lại tệp).
    monkeypatch.setattr(phieu_routes, "dong_bo_tep_phieu", khoa)
    r = tc.patch(f"/api/v6/phieu/{ma}", json={"tieu_de": "Tên mới"}, headers=HDR)
    assert r.status_code == 200, r.text
    assert r.json()["phieu"]["tieu_de"] == "Tên mới"

    # Lỗi hệ điều hành còn lọt tới đường API vẫn là 500 với câu tiếng Việt, không lộ chữ tiếng Anh thô.
    with pytest.raises(HTTPException) as loi:
        with phieu_routes._anh_xa_loi():
            khoa()
    assert loi.value.status_code == 500
    chi_tiet = str(loi.value.detail)
    assert "Permission" not in chi_tiet and "Errno" not in chi_tiet
    assert "tệp" in chi_tiet


def test_buoc_khong_keo_tay_la_loi_rieng(env):
    from ai_office.phieu_giao import BuocKhongHopLe

    app, tc, _ = env
    ma = _tao(tc)
    app.state.store.conn.execute("UPDATE office_tasks SET status='in_progress' WHERE task_code=?", (ma,))
    app.state.store.conn.commit()
    from ai_office.phieu_giao import kiem_doi_trang_thai

    row = app.state.store.conn.execute("SELECT * FROM office_tasks WHERE task_code=?", (ma,)).fetchone()
    with pytest.raises(BuocKhongHopLe):
        kiem_doi_trang_thai(row, "done")
    assert issubclass(BuocKhongHopLe, PermissionError)


def test_du_an_thu_muc_hai_cham_400(env):
    _, tc, _ = env
    r = tc.post("/api/v6/du-an", json={"ten": "A", "thu_muc": "campaigns/a:b"}, headers=HDR)
    assert r.status_code == 400


# --- Hộp Giao việc gọn: "CEO hỏi lại cho rõ trước khi làm" và chip Hạn ---


def _front_matter(ws: Path, ma: str) -> dict:
    import yaml

    txt = (ws / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    return yaml.safe_load(txt.split("---\n")[1])


def test_hoi_lai_ghi_loi_dan_dau_mo_ta_va_front_matter(env):
    from ai_office.phieu_tep import KHOA_TEP_SAO, LOI_DAN_HOI_LAI

    _, tc, ws = env
    assert LOI_DAN_HOI_LAI == (
        "Chủ muốn CEO hỏi lại cho rõ trước khi làm: dùng biểu mẫu (AskUserQuestion) hỏi 1–3 câu có phương án "
        "(mục đích, khách hàng, kênh, số lượng, hạn), nhận trả lời rồi mới chia việc."
    )
    r = tc.post(
        "/api/v6/phieu",
        json={"tieu_de": "Làm clip", "mo_ta": "Làm clip\nquay ở quán", "nguoi_nhan": "ceo", "hoi_lai": True},
        headers=HDR,
    )
    assert r.status_code == 200, r.text
    p = r.json()["phieu"]
    assert p["mo_ta"] == f"{LOI_DAN_HOI_LAI}\n\nLàm clip\nquay ở quán"
    fm = _front_matter(ws, p["ma"])
    assert fm["hoi_lai_truoc"] == "có"
    assert [k for k in fm if k != "hoi_lai_truoc"] == list(KHOA_TEP_SAO)
    txt = (ws / "tasks" / f"{p['ma']}.md").read_text(encoding="utf-8")
    assert f"## Mô tả\n\n{LOI_DAN_HOI_LAI}\n\nLàm clip\nquay ở quán\n" in txt

    chi_mot_dong = tc.post(
        "/api/v6/phieu", json={"tieu_de": "Làm clip", "nguoi_nhan": "ceo", "hoi_lai": True}, headers=HDR
    ).json()["phieu"]
    assert chi_mot_dong["mo_ta"] == LOI_DAN_HOI_LAI


def test_khong_hoi_lai_thi_nhu_cu(env):
    from ai_office.phieu_tep import KHOA_TEP_SAO, LOI_DAN_HOI_LAI

    _, tc, ws = env
    r = tc.post("/api/v6/phieu", json={"tieu_de": "Làm clip", "mo_ta": "x", "nguoi_nhan": "ceo"}, headers=HDR)
    assert r.status_code == 200, r.text
    p = r.json()["phieu"]
    assert p["mo_ta"] == "x"
    fm = _front_matter(ws, p["ma"])
    assert "hoi_lai_truoc" not in fm
    assert list(fm) == list(KHOA_TEP_SAO)
    assert LOI_DAN_HOI_LAI not in (ws / "tasks" / f"{p['ma']}.md").read_text(encoding="utf-8")


def test_hoi_lai_chi_cho_viec_giao_ceo(env):
    _, tc, _ = env
    r = tc.post("/api/v6/phieu", json={"tieu_de": "x", "nguoi_nhan": "content", "hoi_lai": True}, headers=HDR)
    assert r.status_code == 400
    r = tc.post(
        "/api/v6/phieu",
        json={"tieu_de": "x", "nguoi_nhan": "ceo", "hoi_lai": True, "sau_dong": SAU_DONG},
        headers=HDR,
    )
    assert r.status_code == 400


def test_han_cua_viec_thuong_vao_o_han(env):
    _, tc, ws = env
    ma = _tao(tc, han="Hôm nay (10/12/2026)")
    assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["han"] == "Hôm nay (10/12/2026)"
    assert _front_matter(ws, ma)["han"] == "Hôm nay (10/12/2026)"
    assert tc.get(f"/api/v6/phieu/{_tao(tc)}").json()["phieu"]["han"] == ""


def test_luat_ceo_hoi_lai_truoc_khi_chia():
    ceo = (Path(__file__).resolve().parents[1] / "templates/agents/ceo.md").read_text(encoding="utf-8")
    i = ceo.index("`hoi_lai_truoc: có`")
    cau = ceo[i : ceo.index("\n", i)]
    # Cách hỏi (bằng chữ khi chủ đang ở đoạn chat, bằng biểu mẫu lúc khác) nằm một chỗ ở mục 12, ceo.md chỉ trỏ tới.
    for tok in ("mục 12 của `CLAUDE.md`", "không hỏi điều phiếu đã ghi", "`binh_luan`", "rồi mới chia"):
        assert tok in cau, tok
    assert len(ceo.encode("utf-8")) < 24_000
