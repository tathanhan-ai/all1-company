"""Đợt sửa sau lượt soát cả nhánh: F1 đèn tự cập nhật, F2 chỉ mở dự án khi là cửa sổ, F3 bảng rỗng,
F4 BOM, F5 trang_thai không ném, F6 ghi xu_ly trước khi mở."""

from __future__ import annotations

import json
import sqlite3
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import all1_workflow, den_trang_thai, thong_bao
from ai_office.bai_tuan import VN_TZ
from ai_office.den_trang_thai import tinh_den

MAY_CHU_GIA = Path(__file__).parent / "fixtures" / "mcp_gia_videoflow.py"
TEN = "tta videoflow.exe"
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
KHAC = {4: (0, "explorer.exe")}
CO_APP = {1: (0, TEN)}


@pytest.fixture
def lenh_gia(monkeypatch):
    def tao(kich_ban, nhat_ky=None):
        monkeypatch.setenv("MCP_GIA_KICH_BAN", kich_ban)
        monkeypatch.delenv("MCP_GIA_PID", raising=False)
        if nhat_ky is not None:
            monkeypatch.setenv("MCP_GIA_NHAT_KY", str(nhat_ky))
        else:
            monkeypatch.delenv("MCP_GIA_NHAT_KY", raising=False)
        return [sys.executable, str(MAY_CHU_GIA)]
    return tao


@pytest.fixture
def cong_ty(tmp_path):
    root = tmp_path / "cty"
    (root / ".memory").mkdir(parents=True)
    thu_muc = tmp_path / "video"
    (thu_muc / "du-an" / "nen").mkdir(parents=True)
    (root / "company.json").write_text(
        json.dumps({"video_flow": {"kieu_a": False, "thu_muc": str(thu_muc)}}), encoding="utf-8")
    return root


@pytest.fixture
def cau_hinh_may(tmp_path, monkeypatch):
    home = tmp_path / "home"
    (home / "tools").mkdir(parents=True)
    (home / "config").mkdir()
    (home / "config" / "videoflow.json").write_text(
        json.dumps({"app": str(tmp_path / "TTA VideoFlow.exe"), "ten_tien_trinh": TEN}), encoding="utf-8")
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    return home


class Gia:
    def __init__(self):
        self.goi = []

    def mo_app(self, app):
        self.goi.append("mo")

    def dong_app(self, ten):
        self.goi.append("dong")


def vong(root, bang, now=NOW, gia=None, lenh=None):
    gia = gia or Gia()
    return all1_workflow.vong_watchdog(root, now, bang_tien_trinh=bang, mo_app=gia.mo_app,
                                       dong_app=gia.dong_app, lenh_mcp=lenh)


def _so_lan_goi(nhat_ky, ten="videoflow_version"):
    if not nhat_ky.exists():
        return 0
    return sum(1 for x in nhat_ky.read_text(encoding="utf-8").splitlines() if json.loads(x)["ten"] == ten)


def _ghi(root, tt, lan=1, now=NOW):
    for _ in range(lan):
        all1_workflow.ghi_lan_kiem(root, {"trang_thai": tt, "chi_tiet": "x"}, now)


# ------------------------------------------------------------------ F1

def test_f1_watchdog_thay_phuc_vu_thi_den_tu_xanh(cong_ty, cau_hinh_may, lenh_gia):
    _ghi(cong_ty, "mat_ket_noi", 2, NOW - timedelta(minutes=20))
    assert all1_workflow.trang_thai_cho_den(cong_ty) == "mat_ket_noi"
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    vong(cong_ty, CO_APP, lenh=lenh_gia("ok"))
    assert all1_workflow.trang_thai_cho_den(cong_ty) is None
    assert all1_workflow.doc_lan_kiem(cong_ty)["luc_mo_app"]


def test_f1_watchdog_thay_can_dang_nhap_thi_luu(cong_ty, cau_hinh_may, lenh_gia):
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    vong(cong_ty, CO_APP, lenh=lenh_gia("chua_dang_nhap"))
    assert all1_workflow.trang_thai_cho_den(cong_ty) == "can_dang_nhap"


def test_f1_watchdog_khong_luu_mat_ket_noi(cong_ty, cau_hinh_may, lenh_gia):
    _ghi(cong_ty, "mat_ket_noi", 1, NOW - timedelta(minutes=20))
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    vong(cong_ty, CO_APP, lenh=lenh_gia("headless"))
    d = all1_workflow.doc_lan_kiem(cong_ty)
    assert d["lan_mat_lien_tiep"] == 1 and d["trang_thai"] == "mat_ket_noi"


def test_f1_den_loi_kiem_toi_da_mot_lan_moi_6_phut(cong_ty, cau_hinh_may, lenh_gia, tmp_path):
    nhat_ky = tmp_path / "nk.jsonl"
    _ghi(cong_ty, "mat_ket_noi", 2, NOW - timedelta(hours=1))
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(hours=1))
    lenh = lenh_gia("headless", nhat_ky)
    vong(cong_ty, CO_APP, now=NOW, lenh=lenh)
    assert _so_lan_goi(nhat_ky) == 1
    d = all1_workflow.doc_lan_kiem(cong_ty)
    assert d["luc_watchdog_kiem"] and d["lan_mat_lien_tiep"] == 2 and d["luc_mo_app"]
    vong(cong_ty, CO_APP, now=NOW + timedelta(minutes=3), lenh=lenh)
    assert _so_lan_goi(nhat_ky) == 1
    vong(cong_ty, CO_APP, now=NOW + timedelta(minutes=7), lenh=lenh)
    assert _so_lan_goi(nhat_ky) == 2


def test_f1_den_loi_roi_ung_dung_len_thi_tu_xanh(cong_ty, cau_hinh_may, lenh_gia):
    _ghi(cong_ty, "can_dang_nhap", 1, NOW - timedelta(hours=1))
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(hours=1))
    vong(cong_ty, CO_APP, lenh=lenh_gia("ok"))
    assert all1_workflow.trang_thai_cho_den(cong_ty) is None


def test_f1_den_xanh_va_qua_10_phut_thi_khong_goi_mcp(cong_ty, cau_hinh_may, lenh_gia, tmp_path):
    nhat_ky = tmp_path / "nk.jsonl"
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(hours=1))
    assert vong(cong_ty, CO_APP, lenh=lenh_gia("ok", nhat_ky))["viec"] == "on"
    assert _so_lan_goi(nhat_ky) == 0


def test_f1_luu_ket_qua_vong_gan_nhat(cong_ty, cau_hinh_may):
    _ghi(cong_ty, "phuc_vu", 1)
    vong(cong_ty, KHAC)
    d = all1_workflow.doc_lan_kiem(cong_ty)
    assert d["watchdog_cuoi"]["viec"] == "mo_app" and d["watchdog_cuoi"]["ghi_chu"]
    assert d["watchdog_cuoi"]["luc"].startswith("2026-12-14T09:00")
    assert d["trang_thai"] == "phuc_vu" and d["luc_mo_app"]
    all1_workflow.ghi_lan_kiem(cong_ty, {"trang_thai": "phuc_vu", "chi_tiet": "y"}, NOW)
    assert all1_workflow.doc_lan_kiem(cong_ty)["watchdog_cuoi"]["viec"] == "mo_app"


# ---- đèn: câu "đang mở lại"

@pytest.fixture()
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    return c


@pytest.fixture()
def ws_den(tmp_path, monkeypatch):
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": True, "seconds_since_seen": 5})
    ws = tmp_path / "ws"
    (ws / ".memory").mkdir(parents=True)
    (ws / "company.json").write_text(json.dumps({
        "nguoi_cai_dat": {"ten": "Hoàng", "dien_thoai": "0901 234 567", "xung_ho": "anh"},
        "video_flow": {"kieu_a": False, "thu_muc": str(tmp_path / "du-an")}}, ensure_ascii=False), encoding="utf-8")
    return ws


def _co_xu_ly(ws, luc):
    (ws / all1_workflow.CO_REL).write_text(json.dumps(
        {"luc_bam": (luc - timedelta(seconds=30)).isoformat(), "nguoi": "chu", "xu_ly": luc.isoformat()}),
        encoding="utf-8")


def test_f1_dang_mo_lai_khong_nut_trong_10_phut(conn, ws_den):
    now = datetime(2026, 12, 15, 10, 0, tzinfo=VN_TZ)
    _ghi(ws_den, "mat_ket_noi", 2, now)
    truoc = tinh_den(conn, ws_den, now)
    assert truoc["viec"] is not None
    _co_xu_ly(ws_den, now - timedelta(seconds=100))
    den = tinh_den(conn, ws_den, now)
    assert set(den) == {"mau", "cau", "viec", "goi"}
    assert den["cau"] == "Em đang mở lại ứng dụng làm video"
    assert den["viec"] is None and den["mau"] == truoc["mau"]
    assert thong_bao.loi_ky_thuat(den["cau"]) == []
    # quá 10 phút: lại báo lỗi và có nút
    muon = tinh_den(conn, ws_den, now + timedelta(seconds=600))
    assert muon["viec"] is not None and muon["cau"] != den["cau"]


def test_f1_dang_mo_lai_chi_khi_den_mat_ket_noi(conn, ws_den):
    now = datetime(2026, 12, 15, 10, 0, tzinfo=VN_TZ)
    _co_xu_ly(ws_den, now - timedelta(seconds=100))
    _ghi(ws_den, "phuc_vu", 1, now)
    assert tinh_den(conn, ws_den, now)["mau"] == "xanh"
    _ghi(ws_den, "can_dang_nhap", 1, now)
    assert "mở lại" not in tinh_den(conn, ws_den, now)["cau"]


# ------------------------------------------------------------------ F2

@pytest.mark.parametrize("kich_ban", ["headless", "loi"])
def test_f2_khong_phai_cua_so_thi_khong_project_open(cong_ty, cau_hinh_may, lenh_gia, tmp_path, kich_ban):
    nhat_ky = tmp_path / "nk.jsonl"
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    kq = vong(cong_ty, CO_APP, lenh=lenh_gia(kich_ban, nhat_ky))
    assert kq["viec"] == "on"
    assert _so_lan_goi(nhat_ky, "project_open") == 0


def test_f2_trang_thai_tra_che_do(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("ok"))["che_do"] == "window"
    assert all1_workflow.trang_thai(lenh=lenh_gia("headless"))["che_do"] == "headless"
    assert all1_workflow.trang_thai(lenh=lenh_gia("loi"))["che_do"] is None


def test_f2_cua_so_khong_du_an_van_mo(cong_ty, cau_hinh_may, lenh_gia, tmp_path):
    nhat_ky = tmp_path / "nk.jsonl"
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    assert vong(cong_ty, CO_APP, lenh=lenh_gia("khong_du_an", nhat_ky))["viec"] == "mo_du_an"
    assert _so_lan_goi(nhat_ky, "project_open") == 1


# ------------------------------------------------------------------ F3

def test_f3_bang_tien_trinh_rong_khong_mo_gi(cong_ty, cau_hinh_may):
    gia = Gia()
    kq = vong(cong_ty, {}, gia=gia)
    assert kq["viec"] == "on" and kq["ghi_chu"] == "không đọc được danh sách tiến trình"
    assert gia.goi == []


# ------------------------------------------------------------------ F4 / F5

def test_f4_company_json_co_bom(tmp_path):
    (tmp_path / "company.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"video_flow": {"a": 1}}).encode("utf-8"))
    assert all1_workflow.cau_hinh_cong_ty(tmp_path) == {"a": 1}


def test_f4_ghi_video_flow_chiu_bom(tmp_path):
    from ai_office import all1_workflow_cai as cai

    (tmp_path / "company.json").write_bytes(b"\xef\xbb\xbf" + json.dumps({"slug": "x"}).encode("utf-8"))
    kq = cai.ghi_video_flow_cong_ty(tmp_path, tmp_path / "vf")
    assert kq is not None and kq["thu_muc"] == str(tmp_path / "vf")
    assert json.loads((tmp_path / "company.json").read_text(encoding="utf-8"))["slug"] == "x"


def test_f5_capabilities_la_so_thi_mat_ket_noi_khong_nem(lenh_gia):
    kq = all1_workflow.trang_thai(lenh=lenh_gia("capabilities_so"))
    assert kq["trang_thai"] == "mat_ket_noi" and "TypeError" in kq["chi_tiet"]


# ------------------------------------------------------------------ F6

def test_f6_xu_ly_duoc_ghi_truoc_khi_mo_app(cong_ty, cau_hinh_may):
    assert all1_workflow.dat_co_khoi_dong_lai(cong_ty, NOW)[0] is True
    dem = []

    def mo_hong(app):
        dem.append("mo")
        raise OSError("không mở được")

    def dong(ten):
        dem.append("dong")

    with pytest.raises(OSError):
        all1_workflow.vong_watchdog(cong_ty, NOW, bang_tien_trinh=CO_APP, mo_app=mo_hong, dong_app=dong)
    assert all1_workflow.doc_co(cong_ty)["xu_ly"]
    vong(cong_ty, CO_APP)  # vòng sau không đóng nữa
    assert dem == ["dong", "mo"]
