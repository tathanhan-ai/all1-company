"""Task 4: người gác kiểm ALL1 WorkFlow mỗi 30 phút, báo người cài đặt, đèn cho chủ shop."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest

from ai_office import all1_workflow, den_trang_thai, so_duyet, thong_bao, vong_tuan
from ai_office.bai_tuan import VN_TZ
from ai_office.den_trang_thai import tinh_den

NOW = datetime(2026, 12, 15, 10, 0, tzinfo=VN_TZ)
NGUOI_CAI = {"ten": "Hoàng", "dien_thoai": "0901 234 567", "xung_ho": "anh"}


class Gui:
    def __init__(self):
        self.chu: list[str] = []
        self.ky_thuat: list[str] = []


@pytest.fixture()
def gui(monkeypatch):
    g = Gui()
    monkeypatch.setattr(thong_bao, "gui_chu", lambda text, the=None, **k: (g.chu.append(text) or True))
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (g.ky_thuat.append(text) or True))
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": True, "seconds_since_seen": 5})
    return g


@pytest.fixture()
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    return c


def _cong_ty(tmp_path: Path, video_flow=None) -> Path:
    ws = tmp_path / "ws"
    ws.mkdir(parents=True, exist_ok=True)
    data = {"nguoi_cai_dat": NGUOI_CAI}
    if video_flow is not None:
        data["video_flow"] = video_flow
    (ws / "company.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return ws


@pytest.fixture()
def cong_ty_flow(tmp_path):
    return _cong_ty(tmp_path, {"kieu_a": False, "thu_muc": str(tmp_path / "du-an")})


@pytest.fixture()
def cong_ty_flow_kieu_a(tmp_path):
    return _cong_ty(tmp_path, {"kieu_a": True, "thu_muc": str(tmp_path / "du-an")})


class May:
    """Giả `all1_workflow.trang_thai`: đặt may.tt rồi gác."""

    def __init__(self, monkeypatch):
        self.tt = "phuc_vu"
        self.loi = False
        self.so_lan = 0
        monkeypatch.setattr(all1_workflow, "trang_thai", self)

    def __call__(self, **k):
        self.so_lan += 1
        if self.loi:
            raise RuntimeError("không chạy được")
        return {"trang_thai": self.tt, "open_project": None, "logged_in": None, "chi_tiet": f"giả {self.tt}"}


@pytest.fixture()
def may(monkeypatch):
    return May(monkeypatch)


def _gac(ws, now=NOW):
    return vong_tuan.chay(ws, "gac", now)


def _ghi(ws, tt, lan=1):
    for _ in range(lan):
        all1_workflow.ghi_lan_kiem(ws, {"trang_thai": tt, "chi_tiet": "x"}, NOW)


def _bai_cho_gia(monkeypatch):
    cho = type("B", (), {"gio_dang": datetime(2026, 12, 17, 19, 0, tzinfo=VN_TZ)})()
    monkeypatch.setattr(so_duyet, "bai_cho", lambda conn, root, now, **_: [cho])


def test_cong_ty_khong_video_flow_khong_den_khong_tin(conn, tmp_path, gui, may):
    ws = _cong_ty(tmp_path)
    assert tinh_den(conn, ws, NOW)["mau"] == "xanh"
    _gac(ws)
    assert may.so_lan == 0 and gui.ky_thuat == []
    assert not (ws / all1_workflow.TRANG_THAI_REL).exists()


def test_mat_ket_noi_mot_lan_chua_len_den(conn, cong_ty_flow, gui):
    _ghi(cong_ty_flow, "mat_ket_noi", 1)
    assert tinh_den(conn, cong_ty_flow, NOW)["mau"] == "xanh"


def test_mat_ket_noi_hai_lan_den_vang_co_nut(conn, cong_ty_flow, gui):
    _ghi(cong_ty_flow, "mat_ket_noi", 2)
    d = tinh_den(conn, cong_ty_flow, NOW)
    assert set(d) == {"mau", "cau", "viec", "goi"}
    assert d["mau"] == "vang" and d["viec"] == {"nhan": "Mở lại ứng dụng làm video", "the": "khoi-dong-lai-workflow"}
    assert d["goi"] is None


def test_kieu_a_bat_thi_do(conn, cong_ty_flow_kieu_a, gui):
    _ghi(cong_ty_flow_kieu_a, "mat_ket_noi", 2)
    assert tinh_den(conn, cong_ty_flow_kieu_a, NOW)["mau"] == "do"


def test_bai_cho_duyet_dung_truoc_den_vang_workflow(conn, cong_ty_flow, gui, monkeypatch):
    _ghi(cong_ty_flow, "mat_ket_noi", 2)
    _bai_cho_gia(monkeypatch)
    assert "bài chờ" in tinh_den(conn, cong_ty_flow, NOW)["cau"]


def test_do_workflow_dung_truoc_bai_cho(conn, cong_ty_flow_kieu_a, gui, monkeypatch):
    _ghi(cong_ty_flow_kieu_a, "mat_ket_noi", 2)
    _bai_cho_gia(monkeypatch)
    d = tinh_den(conn, cong_ty_flow_kieu_a, NOW)
    assert d["mau"] == "do" and "video" in d["cau"]


def test_tam_dung_dung_truoc_den_workflow(conn, cong_ty_flow_kieu_a, gui):
    _ghi(cong_ty_flow_kieu_a, "mat_ket_noi", 2)
    so_duyet.set_paused(conn, True, "nghỉ")
    assert "tạm dừng" in tinh_den(conn, cong_ty_flow_kieu_a, NOW)["cau"]


def test_can_dang_nhap_co_goi_nguoi_cai_dat(conn, cong_ty_flow, gui):
    _ghi(cong_ty_flow, "can_dang_nhap")
    d = tinh_den(conn, cong_ty_flow, NOW)
    assert d["mau"] == "vang" and "đã được báo" in d["cau"] and "Hoàng" in d["cau"]
    assert d["goi"] == {"ten": "Hoàng", "dien_thoai": "0901 234 567"} and d["viec"] is None


def test_cau_cho_chu_khong_co_tu_ky_thuat(conn, cong_ty_flow, gui):
    for tt, lan in (("mat_ket_noi", 2), ("can_dang_nhap", 1)):
        _ghi(cong_ty_flow, tt, lan)
        d = tinh_den(conn, cong_ty_flow, NOW)
        assert thong_bao.loi_ky_thuat(d["cau"] + " " + str(d.get("viec"))) == []


def test_gac_bao_nguoi_cai_dat_mot_lan_moi_dot(cong_ty_flow, gui, may):
    may.tt = "mat_ket_noi"
    for _ in range(3):
        _gac(cong_ty_flow)
    assert len(gui.ky_thuat) == 1 and "hai lần kiểm liền" in gui.ky_thuat[0]
    may.tt = "phuc_vu"
    _gac(cong_ty_flow)
    assert len(gui.ky_thuat) == 1
    may.tt = "mat_ket_noi"
    _gac(cong_ty_flow)
    assert len(gui.ky_thuat) == 1  # mới một lần mất
    _gac(cong_ty_flow)
    assert len(gui.ky_thuat) == 2


def test_gac_can_dang_nhap_bao_mot_lan(cong_ty_flow, gui, may):
    may.tt = "can_dang_nhap"
    _gac(cong_ty_flow)
    _gac(cong_ty_flow)
    assert len(gui.ky_thuat) == 1 and "chưa đăng nhập" in gui.ky_thuat[0]


def test_gac_workflow_loi_khong_lam_hong_gac(cong_ty_flow, gui, may):
    may.loi = True
    kq = _gac(cong_ty_flow)
    assert any("workflow" in x for x in kq["loi"])
    assert not any(x.startswith(("den", "su-co", "buoc-tuan", "hen-gio-sang", "bai-ket")) for x in kq["loi"])


def test_chua_cai_chi_bao_nguoi_cai_khong_len_den(conn, cong_ty_flow, gui, may):
    may.tt = "chua_cai"
    _gac(cong_ty_flow)
    _gac(cong_ty_flow)
    assert len(gui.ky_thuat) == 1 and "tta-videoflow" in gui.ky_thuat[0]
    assert tinh_den(conn, cong_ty_flow, NOW)["mau"] == "xanh"
    assert gui.chu == []


def test_gac_den_tinh_tu_lan_kiem_vua_xong_cung_vong(cong_ty_flow, gui, may):
    _ghi(cong_ty_flow, "mat_ket_noi", 1)  # đã đếm một lần mất
    may.tt = "mat_ket_noi"  # vòng này là lần mất thứ hai -> đèn vàng ngay vòng này
    _gac(cong_ty_flow)
    assert any("Ứng dụng làm video đang không chạy" in t for t in gui.chu)
