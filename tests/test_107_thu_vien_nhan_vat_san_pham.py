"""Thư viện nhân vật, sản phẩm cho video Flow (13/12/2026): chủ chọn trên web, lựa chọn theo phiếu tới lúc nạp vào Flow."""
from __future__ import annotations

import base64
import io
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient
from PIL import Image

from ai_office import cong_cu_phieu as ccp
from ai_office import luot_chay
from ai_office import thu_vien_video as tv
from ai_office.hooks import office_hook

SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
GOC = "/api/v6/thu-vien"
SET_PLAN = "mcp__tta-videoflow__flow_set_plan"
RUN_PLAN = "mcp__tta-videoflow__flow_run_plan"


def _anh(mau: str, dang: str = "PNG", co: tuple[int, int] = (600, 800)) -> bytes:
    ra = io.BytesIO()
    Image.new("RGB", co, mau).save(ra, dang)
    return ra.getvalue()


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
        for vai in ("content", "media", "san-xuat"):
            app.state.ops.enable_role(vai)
        yield app, tc, ws


def _tai(tc: TestClient, noi_dung: bytes) -> str:
    r = tc.post(f"{GOC}/anh", json={"du_lieu": base64.b64encode(noi_dung).decode()}, headers=HDR)
    assert r.status_code == 200, r.text
    assert tc.get(r.json()["url"]).headers["content-type"] == "image/jpeg"  # bản thu nhỏ
    return r.json()["tep"]


def _nhan_vat(tc: TestClient, ten: str = "Lan", mau: str = "red", **kw: Any) -> dict[str, Any]:
    r = tc.post(f"{GOC}/nhan-vat", json={"ten": ten, "loai": "ai", "anh": _tai(tc, _anh(mau)), **kw}, headers=HDR)
    assert r.status_code == 200, r.text
    return r.json()["the"]


def _san_pham(tc: TestClient, ten: str = "Trà sen", mau: tuple[str, ...] = ("green",)) -> dict[str, Any]:
    r = tc.post(f"{GOC}/san-pham", json={"ten": ten, "anh": [_tai(tc, _anh(m)) for m in mau]}, headers=HDR)
    assert r.status_code == 200, r.text
    return r.json()["the"]


def _giao(tc: TestClient, video: dict[str, Any], **kw: Any) -> dict[str, Any]:
    r = tc.post("/api/v6/phieu", json={"tieu_de": "Video trà sen", "video": video, **kw}, headers=HDR)
    assert r.status_code == 200, r.text
    return r.json()


def _cot(app: Any, ma: str) -> dict[str, Any] | None:
    return tv.doc_chon(
        app.state.ops.conn.execute("SELECT video_chon FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0]
    )


def _plan(chon: dict[str, Any]) -> dict[str, Any]:
    return {
        "characters": [{"name": n["ten"], "image": n["anh"], "voice": n["giong"]} for n in chon["nhan_vat"]],
        "productImages": [a["anh"] for s in chon["san_pham"] for a in s["anh"]],
        "scenes": [],
    }


def test_chi_chu_moi_ghi(env) -> None:
    _, tc, _ = env
    for method, duong in (
        ("POST", f"{GOC}/anh"), ("POST", f"{GOC}/nhan-vat"), ("PATCH", f"{GOC}/nhan-vat/1"), ("POST", f"{GOC}/san-pham"),
        ("PATCH", f"{GOC}/san-pham/1"), ("POST", f"{GOC}/nhan-vat/1/bo"), ("PUT", "/api/v6/phieu/1/video"),
    ):
        assert tc.request(method, duong, json={"du_lieu": ""}).status_code == 403, duong
    assert tc.get(GOC).status_code == 200


def test_anh_tai_len_kiem_theo_noi_dung(env) -> None:
    _, tc, ws = env
    for xau, cau in ((b"khong phai anh", "JPG"), (_anh("red", "GIF"), "JPG"), (_anh("red", co=(100, 900)), "quá nhỏ")):
        r = tc.post(f"{GOC}/anh", json={"du_lieu": base64.b64encode(xau).decode()}, headers=HDR)
        assert r.status_code == 400 and cau in r.json()["detail"]
    assert _tai(tc, _anh("red", "WEBP")).endswith(".png")  # app nhận JPG/PNG
    goc = _anh("blue", "JPEG")
    assert (ws / tv.THU_MUC_TAM / _tai(tc, goc)).read_bytes() == goc  # ảnh gốc giữ nguyên, không nén lại


def test_xem_anh_chi_trong_thu_vien(env) -> None:
    _, tc, ws = env
    (ws / "dau-vao").mkdir(exist_ok=True)
    (ws / "dau-vao" / "rieng.png").write_bytes(_anh("red"))
    for duong in ("dau-vao/rieng.png", "dau-vao/thu-vien/../rieng.png", "dau-vao/thu-vien/MUC-LUC.md", "", "C:/x.png"):
        assert tc.get(f"{GOC}/anh", params={"duong": duong}).status_code == 404, duong


def test_nhan_vat_giong_rieng_mac_dinh_va_muc_luc(env) -> None:
    _, tc, ws = env
    lan, mai = _nhan_vat(tc, "Lan"), _nhan_vat(tc, "Mai", "blue")
    assert lan["mac_dinh"] and not mai["mac_dinh"]  # người đầu tiên tự thành mặc định
    assert lan["giong"] != mai["giong"] and {lan["giong"], mai["giong"]} <= set(tv.GIONG["nu"])
    r = tc.patch(f"{GOC}/nhan-vat/{mai['id']}", json={"mac_dinh": True, "gioi": "nam"}, headers=HDR).json()["the"]
    assert r["giong"] in tv.GIONG["nam"]  # đổi giới tính thì giọng đổi theo
    assert [(n["ten"], n["mac_dinh"]) for n in tc.get(GOC).json()["nhan_vat"]] == [("Mai", True), ("Lan", False)]
    muc_luc = (ws / tv.TEP_MUC_LUC).read_text(encoding="utf-8")
    assert "| Mai | có |" in muc_luc and "dau-vao/thu-vien/nhan-vat/" in muc_luc
    trung = tc.post(f"{GOC}/nhan-vat", json={"ten": "lan", "loai": "ai", "anh": _tai(tc, _anh("red"))}, headers=HDR)
    assert trung.status_code == 400 and "Đã có tên" in trung.json()["detail"]


def test_nguoi_that_phai_xac_nhan(env) -> None:
    _, tc, _ = env
    than = {"ten": "Minh", "gioi": "nam", "loai": "nguoi_that", "anh": _tai(tc, _anh("red"))}
    r = tc.post(f"{GOC}/nhan-vat", json=than, headers=HDR)
    assert r.status_code == 400 and "đồng ý" in r.json()["detail"]
    r = tc.post(f"{GOC}/nhan-vat", json={**than, "loai": None}, headers=HDR)
    assert r.status_code == 400 and "người thật" in r.json()["detail"]  # không chọn thì không đoán hộ
    the = tc.post(f"{GOC}/nhan-vat", json={**than, "cho_phep": True}, headers=HDR).json()["the"]
    assert the["cho_phep_luc"]
    duong = f"{GOC}/nhan-vat/{the['id']}"
    assert tc.patch(duong, json={"toc": "ngắn"}, headers=HDR).json()["the"]["cho_phep_luc"] == the["cho_phep_luc"]
    # Đổi ảnh có thể là người khác: phải xác nhận lại.
    assert tc.patch(duong, json={"anh": _tai(tc, _anh("blue"))}, headers=HDR).status_code == 400


def test_san_pham_sua_anh_va_bo_the(env) -> None:
    _, tc, ws = env
    sp = _san_pham(tc, mau=("green", "yellow"))
    moi = _tai(tc, _anh("black"))
    r = tc.patch(f"{GOC}/san-pham/{sp['id']}", json={"anh": [moi, sp["anh"][0]["tep"]]}, headers=HDR).json()["the"]
    assert [a["tep"].rsplit("/", 1)[1] for a in r["anh"]] == [moi, sp["anh"][0]["tep"].rsplit("/", 1)[1]]
    la = tc.patch(f"{GOC}/san-pham/{sp['id']}", json={"anh": ["../../company.json"]}, headers=HDR)
    assert la.status_code == 400
    assert tc.post(f"{GOC}/san-pham/{sp['id']}/bo", headers=HDR).status_code == 200
    assert tc.get(GOC).json()["san_pham"] == []
    assert (ws / r["anh"][0]["tep"]).is_file()  # chỉ ẩn, không xoá ảnh


def test_giao_viec_mang_lua_chon_toi_phieu_con(env) -> None:
    app, tc, ws = env
    nv = _nhan_vat(tc, trang_phuc="áo len vàng")
    sp = _san_pham(tc, mau=("green", "yellow"))
    phieu = _giao(tc, {"nhan_vat": [nv["id"]], "san_pham": [sp["id"]]})["phieu"]
    ma = phieu["ma"]
    assert [n["ten"] for n in phieu["video"]["nhan_vat"]] == ["Lan"] and len(phieu["video"]["san_pham"][0]["anh"]) == 2
    assert tc.get(phieu["video"]["nhan_vat"][0]["anh"]).status_code == 200
    chon = _cot(app, ma)
    assert chon is not None and (ws / chon["nhan_vat"][0]["anh"]).read_bytes() == _anh("red")
    assert json.loads((ws / "dau-vao" / "video" / ma / "b1" / "thanh-phan.json").read_text(encoding="utf-8")) == chon
    dong = "\n".join(tv.dong_dau_vao(chon))
    assert "NV1 Lan" in dong and "áo len vàng" in dong and "SP2" in dong and nv["giong"] in dong

    ops = app.state.ops
    con = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Bảng cảnh", nguoi_nhan="media", phieu_cha=ma)
    assert con["ok"], con
    assert _cot(app, con["ma"]) == chon
    le = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Dựng", nguoi_nhan="san-xuat", phu_thuoc=con["ma"])
    assert _cot(app, le["ma"]) == chon
    roi = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Việc khác", nguoi_nhan="content")
    assert _cot(app, roi["ma"]) is None
    chi_dinh = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Làm lại", nguoi_nhan="san-xuat", video_tu_phieu=ma)
    assert _cot(app, chi_dinh["ma"]) == chon
    assert ccp.tao_viec_con(ops, vai="ceo", tieu_de="x", nguoi_nhan="content", video_tu_phieu=roi["ma"])["ok"] is False


def test_giao_sau_dong_gan_moi_phieu(env) -> None:
    app, tc, _ = env
    nv = _nhan_vat(tc)
    sau_dong = {
        "muc_tieu": "Ra 1 video giới thiệu trà sen", "han": "3 ngày", "ngan_sach_vnd": 0, "rang_buoc": "Đúng nhận diện",
        "xong_khi": "Đạt 8/10", "can_toi_duyet": "Video cuối",
    }
    kq = _giao(tc, {"nhan_vat": [nv["id"]], "khong_san_pham": True}, sau_dong=sau_dong)
    assert kq["ma_phieu"]
    for ma in kq["ma_phieu"]:
        chon = _cot(app, ma)
        assert chon is not None and chon["ma_goc"] == kq["ma_phieu"][0] and chon["khong_san_pham"] is True


def test_chon_sai_thi_khong_tao_phieu(env) -> None:
    app, tc, _ = env
    nhieu = [_san_pham(tc, f"Món {i}", ("green", "yellow", "black")) for i in range(3)]
    nv = _nhan_vat(tc)
    dem = "SELECT COUNT(*) FROM office_tasks"
    truoc = app.state.ops.conn.execute(dem).fetchone()[0]
    for video, ma_loi in (
        ({"san_pham": [s["id"] for s in nhieu]}, 400),  # 9 ảnh, Flow nhận 8
        ({"nhan_vat": [nv["id"]], "khong_nguoi": True}, 400),
        ({"nhan_vat": [999]}, 404),
    ):
        r = tc.post("/api/v6/phieu", json={"tieu_de": "Video", "video": video}, headers=HDR)
        assert r.status_code == ma_loi, r.text
    assert app.state.ops.conn.execute(dem).fetchone()[0] == truoc


def test_sua_thu_vien_khong_lam_lech_video_dang_lam(env) -> None:
    app, tc, ws = env
    nv = _nhan_vat(tc)
    ma = _giao(tc, {"nhan_vat": [nv["id"]]})["phieu"]["ma"]
    tc.patch(f"{GOC}/nhan-vat/{nv['id']}", json={"anh": _tai(tc, _anh("blue")), "ten": "Hoa"}, headers=HDR)
    chon = _cot(app, ma)
    assert chon["nhan_vat"][0]["ten"] == "Lan" and (ws / chon["nhan_vat"][0]["anh"]).read_bytes() == _anh("red")


def test_chu_doi_lua_chon_moi_phieu_chua_xong_nhan_ban_moi(env) -> None:
    app, tc, _ = env
    lan, mai = _nhan_vat(tc), _nhan_vat(tc, "Mai", "blue")
    ma = _giao(tc, {"nhan_vat": [lan["id"]]})["phieu"]["ma"]
    ops = app.state.ops
    con = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Bảng cảnh", nguoi_nhan="media", phieu_cha=ma)["ma"]
    xong = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Kịch bản", nguoi_nhan="content", phieu_cha=ma)["ma"]
    ops.conn.execute("UPDATE office_tasks SET status = 'done' WHERE task_code = ?", (xong,))
    ops.conn.commit()
    r = tc.put(f"/api/v6/phieu/{con}/video", json={"nhan_vat": [mai["id"]]}, headers=HDR)
    assert r.status_code == 200 and r.json()["phieu"]["video"]["ban"] == 2
    assert [_cot(app, m)["nhan_vat"][0]["ten"] for m in (ma, con, xong)] == ["Mai", "Mai", "Lan"]
    for m in (ma, con):
        assert "Chủ đổi lựa chọn" in tc.get(f"/api/v6/phieu/{m}/binh-luan").json()["binh_luan"][-1]["noi_dung"]
    assert tc.put(f"/api/v6/phieu/{xong}/video", json={"nhan_vat": [mai["id"]]}, headers=HDR).status_code == 409


def test_phieu_thuong_them_duoc_lua_chon_sau(env) -> None:
    app, tc, _ = env
    nv = _nhan_vat(tc)
    ma = tc.post("/api/v6/phieu", json={"tieu_de": "Video"}, headers=HDR).json()["phieu"]["ma"]
    assert tc.get(f"/api/v6/phieu/{ma}").json()["phieu"]["video"] is None
    con = ccp.tao_viec_con(app.state.ops, vai="ceo", tieu_de="Dựng", nguoi_nhan="media", phieu_cha=ma)["ma"]
    assert tc.put(f"/api/v6/phieu/{ma}/video", json={"nhan_vat": [nv["id"]]}, headers=HDR).status_code == 200
    assert _cot(app, con)["ma_goc"] == ma


# --- Chốt khi nạp, chạy Flow --------------------------------------------------------------------------------


def _hook(ws: Path, cong_cu: str, tham_so: dict[str, Any], sid: str = "S-DUNG") -> str:
    kq = office_hook.handle_flow_dung_lua_chon({"tool_name": cong_cu, "session_id": sid, "tool_input": tham_so}, ws)
    return "" if kq is None else str(kq["hookSpecificOutput"]["permissionDecisionReason"])


def _phieu_dung(env, video: dict[str, Any], sid: str = "S-DUNG") -> str:
    app, tc, _ = env
    ma = _giao(tc, video, nguoi_nhan="san-xuat")["phieu"]["ma"]
    luot_chay.bat_dau_luot(app.state.ops.conn, vai="san-xuat", session_id=sid, ly_do="giao_viec")
    luot_chay.gan_phieu(app.state.ops.conn, session_id=sid, ma_phieu=ma)
    return ma


def test_hook_chan_nap_sai_cho_nap_dung(env) -> None:
    app, tc, ws = env
    nv, sp = _nhan_vat(tc), _san_pham(tc, mau=("green", "yellow"))
    ma = _phieu_dung(env, {"nhan_vat": [nv["id"]], "san_pham": [sp["id"]]})
    chon = _cot(app, ma)
    dung = _plan(chon)
    assert "chưa nạp" in _hook(ws, RUN_PLAN, {"creditCap": 50})  # chưa nạp thì chưa được tiêu tín dụng

    for sai, cau in (
        ({**dung, "characters": []}, "Lan"),
        ({**dung, "characters": [{**dung["characters"][0], "image": dung["productImages"][0]}]}, "phải dùng ảnh"),
        ({**dung, "characters": [{**dung["characters"][0], "voice": "Kore"}]}, "voice"),
        ({**dung, "characters": [{**dung["characters"][0], "voice": None}]}, "voice"),
        ({**dung, "productImages": dung["productImages"][::-1]}, "productImages"),
        ({**dung, "productImages": []}, "productImages"),
    ):
        loi = _hook(ws, SET_PLAN, {"plan": sai})
        assert ma in loi and cau in loi, (sai, loi)
    assert "chưa nạp" in _hook(ws, RUN_PLAN, {})

    tuyet_doi = {
        **dung,
        "characters": [{**dung["characters"][0], "image": str(ws / chon["nhan_vat"][0]["anh"])}],
        "productImages": [*dung["productImages"], "C:/khong-co/boi-canh.png"],  # ảnh bối cảnh thêm ở sau thì được
    }
    assert _hook(ws, SET_PLAN, {"plan": tuyet_doi}) == ""
    assert _hook(ws, RUN_PLAN, {"creditCap": 50}) == ""


def test_hook_cho_dung_khung_flow_lam_anh_nhan_vat(env) -> None:
    """tta-flow: lượt sau lấy khung đầu C01 đã đạt làm ảnh nhân vật để giữ mặt."""
    app, tc, ws = env
    chon = _cot(app, _phieu_dung(env, {"nhan_vat": [_nhan_vat(tc)["id"]]}))
    khung = ws / "thanh-pham" / "x" / "flow-x" / "flow-frames" / "c01.jpg"
    khung.parent.mkdir(parents=True)
    plan = _plan(chon)
    plan["characters"][0]["image"] = str(khung)
    assert "phải dùng ảnh" in _hook(ws, SET_PLAN, {"plan": plan})  # tệp chưa có
    khung.write_bytes(_anh("gray", "JPEG"))
    assert _hook(ws, SET_PLAN, {"plan": plan}) == ""


def test_hook_chu_doi_thi_phai_nap_lai_moi_chay(env) -> None:
    app, tc, ws = env
    lan, mai = _nhan_vat(tc), _nhan_vat(tc, "Mai", "blue")
    ma = _phieu_dung(env, {"nhan_vat": [lan["id"]]})
    cu = _plan(_cot(app, ma))
    assert _hook(ws, SET_PLAN, {"plan": cu}) == "" and _hook(ws, RUN_PLAN, {}) == ""
    tc.put(f"/api/v6/phieu/{ma}/video", json={"nhan_vat": [mai["id"]]}, headers=HDR)
    assert "bản 2" in _hook(ws, RUN_PLAN, {}) and "Mai" in _hook(ws, SET_PLAN, {"plan": cu})
    assert _hook(ws, SET_PLAN, {"plan": _plan(_cot(app, ma))}) == "" and _hook(ws, RUN_PLAN, {}) == ""


def test_hook_khong_chan_phieu_khong_co_lua_chon(env) -> None:
    app, tc, ws = env
    assert _hook(ws, SET_PLAN, {"plan": {}}) == "" and _hook(ws, RUN_PLAN, {}) == ""
    ma = tc.post("/api/v6/phieu", json={"tieu_de": "Video", "nguoi_nhan": "san-xuat"}, headers=HDR).json()["phieu"]["ma"]
    luot_chay.bat_dau_luot(app.state.ops.conn, vai="san-xuat", session_id="S", ly_do="giao_viec")
    luot_chay.gan_phieu(app.state.ops.conn, session_id="S", ma_phieu=ma)
    assert _hook(ws, SET_PLAN, {"plan": {}}, "S") == ""
    assert _hook(ws, "mcp__tta-videoflow__timeline_read", {}, "S") == ""


def test_hook_khong_san_pham(env) -> None:
    app, tc, ws = env
    chon = _cot(app, _phieu_dung(env, {"khong_nguoi": True, "khong_san_pham": True}))
    assert "không có sản phẩm" in _hook(ws, SET_PLAN, {"plan": {"productImages": ["x.png"], "scenes": []}})
    assert _hook(ws, SET_PLAN, {"plan": _plan(chon)}) == ""
