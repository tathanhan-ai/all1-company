import json
import os
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import all1_workflow, desktop_watchdog, thong_bao
from ai_office.bai_tuan import VN_TZ

MAY_CHU_GIA = Path(__file__).parent / "fixtures" / "mcp_gia_videoflow.py"
TEN = "tta videoflow.exe"
NOW = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
KHAC = {4: (0, "explorer.exe")}  # có bảng tiến trình nhưng không có ứng dụng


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
    kq = all1_workflow.vong_watchdog(root, now, bang_tien_trinh=bang, mo_app=gia.mo_app,
                                     dong_app=gia.dong_app, lenh_mcp=lenh)
    return kq


def test_khong_video_flow_bo_qua(tmp_path):
    assert vong(tmp_path, {})["viec"] == "bo_qua"


def test_thieu_cau_hinh_may_bo_qua(cong_ty, tmp_path, monkeypatch):
    home = tmp_path / "trong"
    (home / "tools").mkdir(parents=True)
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    assert vong(cong_ty, {})["viec"] == "bo_qua"


def test_ung_dung_tat_thi_mo(cong_ty, cau_hinh_may):
    gia = Gia()
    assert vong(cong_ty, KHAC, gia=gia)["viec"] == "mo_app"
    assert gia.goi == ["mo"]
    assert all1_workflow.doc_lan_kiem(cong_ty)["luc_mo_app"]


def test_khong_mo_lai_lien_tuc(cong_ty, cau_hinh_may):
    gia = Gia()
    assert vong(cong_ty, KHAC, gia=gia)["viec"] == "mo_app"
    assert vong(cong_ty, KHAC, now=NOW + timedelta(seconds=60), gia=gia)["viec"] == "on"
    assert gia.goi == ["mo"]
    assert vong(cong_ty, KHAC, now=NOW + timedelta(seconds=400), gia=gia)["viec"] == "mo_app"
    assert gia.goi == ["mo", "mo"]


def test_co_khoi_dong_lai_dong_roi_mo_va_ghi_xu_ly(cong_ty, cau_hinh_may):
    gia = Gia()
    assert all1_workflow.dat_co_khoi_dong_lai(cong_ty, NOW)[0] is True
    assert vong(cong_ty, {1: (0, TEN)}, gia=gia)["viec"] == "khoi_dong_lai"
    assert gia.goi == ["dong", "mo"]
    assert all1_workflow.doc_co(cong_ty)["xu_ly"]
    assert all1_workflow.doc_lan_kiem(cong_ty)["luc_mo_app"]
    # cờ đã xử lý: vòng sau không đóng mở nữa
    assert vong(cong_ty, {1: (0, TEN)}, gia=gia)["viec"] != "khoi_dong_lai"
    assert gia.goi == ["dong", "mo"]


def test_co_hong_bi_bo_qua(cong_ty, cau_hinh_may):
    (cong_ty / ".memory" / "khoi-dong-lai-workflow.json").write_text("{hỏng", encoding="utf-8")
    assert all1_workflow.doc_co(cong_ty) is None
    assert vong(cong_ty, {1: (0, TEN)})["viec"] in {"on", "mo_du_an"}


def test_bam_lai_trong_5_phut_bi_tu_choi(cong_ty):
    now = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
    assert all1_workflow.dat_co_khoi_dong_lai(cong_ty, now)[0] is True
    ok, ly_do = all1_workflow.dat_co_khoi_dong_lai(cong_ty, now + timedelta(seconds=120))
    assert ok is False and thong_bao.loi_ky_thuat(ly_do) == []
    assert ly_do == "Em vừa mở lại lúc 09:00, anh/chị chờ vài phút rồi bấm lại giúp em."
    assert all1_workflow.dat_co_khoi_dong_lai(cong_ty, now + timedelta(seconds=301))[0] is True


def test_vua_mo_khong_co_du_an_thi_mo_du_an(cong_ty, cau_hinh_may, lenh_gia, tmp_path):
    nhat_ky = tmp_path / "nhat-ky.jsonl"
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    kq = vong(cong_ty, {1: (0, TEN)}, lenh=lenh_gia("khong_du_an", nhat_ky))
    assert kq["viec"] == "mo_du_an"
    dong = [json.loads(x) for x in nhat_ky.read_text(encoding="utf-8").splitlines()]
    mo = [d for d in dong if d["ten"] == "project_open"]
    assert len(mo) == 1 and mo[0]["doi_so"]["path"].endswith("nen")


def test_co_du_an_roi_thi_chi_la_on(cong_ty, cau_hinh_may, lenh_gia, tmp_path):
    nhat_ky = tmp_path / "nhat-ky.jsonl"
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    assert vong(cong_ty, {1: (0, TEN)}, lenh=lenh_gia("ok", nhat_ky))["viec"] == "on"
    assert "project_open" not in nhat_ky.read_text(encoding="utf-8")


def test_loi_mcp_khong_nem_ra(cong_ty, cau_hinh_may, lenh_gia):
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW - timedelta(seconds=90))
    kq = vong(cong_ty, {1: (0, TEN)}, lenh=lenh_gia("loi"))
    assert kq["viec"] == "on" and kq["ghi_chu"]


def test_du_an_gan_nhat(tmp_path):
    assert all1_workflow.du_an_gan_nhat(tmp_path) is None
    goc = tmp_path / "du-an"
    (goc / "nen").mkdir(parents=True)
    (goc / "a").mkdir()
    (goc / "b").mkdir()
    os.utime(goc / "a", (1000, 1000))
    os.utime(goc / "nen", (500, 500))
    os.utime(goc / "b", (2000, 2000))
    assert all1_workflow.du_an_gan_nhat(tmp_path).name == "b"
    (goc / "tep.txt").write_text("x", encoding="utf-8")
    assert all1_workflow.du_an_gan_nhat(tmp_path).name == "b"


def test_ghi_luc_mo_app_giu_cac_khoa_khac(cong_ty):
    all1_workflow.ghi_lan_kiem(cong_ty, {"trang_thai": "phuc_vu", "chi_tiet": "x"}, NOW)
    all1_workflow.ghi_luc_mo_app(cong_ty, NOW)
    d = all1_workflow.doc_lan_kiem(cong_ty)
    assert d["trang_thai"] == "phuc_vu" and d["luc_mo_app"].startswith("2026-12-14T09:00")


def test_watchdog_desktop_khong_hong_khi_workflow_loi(monkeypatch, tmp_path):
    (tmp_path / ".memory").mkdir(exist_ok=True)

    def no(*a, **k):
        raise RuntimeError("hỏng")

    monkeypatch.setattr(all1_workflow, "vong_watchdog", no)
    monkeypatch.setattr(desktop_watchdog, "machine_status", lambda: {"gui": True, "desktop_chay": True})
    plan = desktop_watchdog.run_once(tmp_path, opener=lambda u: None, sleep=lambda s: None)
    assert plan["viec"] == "chua_nhan_ca"
    assert plan["workflow"] == {"viec": "loi", "ghi_chu": "RuntimeError"}


def test_dry_run_khong_goi_workflow(monkeypatch, tmp_path):
    (tmp_path / ".memory").mkdir(exist_ok=True)
    monkeypatch.setattr(all1_workflow, "vong_watchdog", lambda *a, **k: pytest.fail("không được gọi"))
    monkeypatch.setattr(desktop_watchdog, "machine_status", lambda: {"gui": True, "desktop_chay": True})
    plan = desktop_watchdog.run_once(tmp_path, dry_run=True)
    assert "workflow" not in plan
