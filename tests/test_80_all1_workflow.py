import json
import os
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import all1_workflow
from ai_office.bai_tuan import VN_TZ

MAY_CHU_GIA = Path(__file__).parent / "fixtures" / "mcp_gia_videoflow.py"


@pytest.fixture
def lenh_gia(monkeypatch):
    def tao(kich_ban, nhat_ky=None, pid=None):
        monkeypatch.setenv("MCP_GIA_KICH_BAN", kich_ban)
        if pid is not None:
            monkeypatch.setenv("MCP_GIA_PID", str(pid))
        else:
            monkeypatch.delenv("MCP_GIA_PID", raising=False)
        if nhat_ky is not None:
            monkeypatch.setenv("MCP_GIA_NHAT_KY", str(nhat_ky))
        else:
            monkeypatch.delenv("MCP_GIA_NHAT_KY", raising=False)
        return [sys.executable, str(MAY_CHU_GIA)]
    return tao


def test_ok_la_phuc_vu(lenh_gia):
    kq = all1_workflow.trang_thai(lenh=lenh_gia("ok"))
    assert kq["trang_thai"] == "phuc_vu" and kq["logged_in"] is True and kq["open_project"]


def test_chua_dang_nhap(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("chua_dang_nhap"))["trang_thai"] == "can_dang_nhap"


def test_headless_va_khong_du_an_la_mat_ket_noi(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("headless"))["trang_thai"] == "mat_ket_noi"
    kq = all1_workflow.trang_thai(lenh=lenh_gia("khong_du_an"))
    assert kq["trang_thai"] == "mat_ket_noi" and kq["open_project"] is None


def _dang_chay(pid: int) -> bool:
    if sys.platform == "win32":
        out = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True,
                             text=True, creationflags=subprocess.CREATE_NO_WINDOW).stdout
        return str(pid) in out.split()
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def test_treo_tra_ve_trong_han_va_tien_trinh_con_bi_kill(lenh_gia, tmp_path):
    tep_pid = tmp_path / "pid.txt"
    t0 = time.monotonic()
    kq = all1_workflow.trang_thai(lenh=lenh_gia("treo", pid=tep_pid), timeout_s=2)
    assert kq["trang_thai"] == "mat_ket_noi"
    assert time.monotonic() - t0 < 6
    pid = int(tep_pid.read_text(encoding="utf-8"))
    for _ in range(20):
        if not _dang_chay(pid):
            break
        time.sleep(0.25)
    try:
        assert not _dang_chay(pid), "tiến trình con vẫn còn sống sau khi hết hạn"
    finally:
        if _dang_chay(pid):  # dọn nếu test hỏng, tránh rò rỉ
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)                 if sys.platform == "win32" else os.kill(pid, 9)


def test_loi_cong_cu_la_mat_ket_noi(lenh_gia):
    assert all1_workflow.trang_thai(lenh=lenh_gia("loi"))["trang_thai"] == "mat_ket_noi"


def test_khong_co_exe_la_chua_cai(monkeypatch):
    monkeypatch.setattr(all1_workflow, "lenh_mac_dinh", lambda: None)
    assert all1_workflow.trang_thai()["trang_thai"] == "chua_cai"


def test_goi_tu_choi_cong_cu_ghi():
    for ten in ("flow_run_plan", "flow_set_plan", "flow_run_tool", "project_create", "project_open"):
        with pytest.raises(ValueError):
            all1_workflow.goi(ten)


def test_trang_thai_chi_goi_cong_cu_chi_doc(lenh_gia, tmp_path):
    all1_workflow.trang_thai(lenh=lenh_gia("ok", nhat_ky=tmp_path / "nk.jsonl"))
    goi = [json.loads(x)["ten"] for x in (tmp_path / "nk.jsonl").read_text(encoding="utf-8").splitlines()]
    assert goi and set(goi) <= set(all1_workflow.CONG_CU_CHI_DOC)


def test_mo_du_an_duong_dan_co_dau_cach(lenh_gia, tmp_path):
    p = tmp_path / "All1 VideoFlow" / "Dự án nền"
    all1_workflow.mo_du_an(p, lenh=lenh_gia("ok", nhat_ky=tmp_path / "nk.jsonl"))
    dong = json.loads((tmp_path / "nk.jsonl").read_text(encoding="utf-8").splitlines()[-1])
    assert dong == {"ten": "project_open", "doi_so": {"path": str(p)}, "cr": False}


def test_tin_gui_di_ket_thuc_bang_lf_khong_co_cr(lenh_gia, tmp_path):
    all1_workflow.trang_thai(lenh=lenh_gia("ok", nhat_ky=tmp_path / "nk.jsonl"))
    dong = [json.loads(x) for x in (tmp_path / "nk.jsonl").read_text(encoding="utf-8").splitlines()]
    assert dong and all(d["cr"] is False for d in dong)


def test_lan_mat_lien_tiep_va_den(tmp_path):
    now = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
    mat = {"trang_thai": "mat_ket_noi", "chi_tiet": "x", "open_project": None, "logged_in": None}
    all1_workflow.ghi_lan_kiem(tmp_path, mat, now)
    assert all1_workflow.trang_thai_cho_den(tmp_path) is None
    all1_workflow.ghi_lan_kiem(tmp_path, mat, now + timedelta(minutes=30))
    assert all1_workflow.trang_thai_cho_den(tmp_path) == "mat_ket_noi"
    all1_workflow.ghi_lan_kiem(tmp_path, {**mat, "trang_thai": "phuc_vu"}, now + timedelta(minutes=60))
    assert all1_workflow.doc_lan_kiem(tmp_path)["lan_mat_lien_tiep"] == 0


def test_cau_hinh_cong_ty_thieu_hoac_hong(tmp_path):
    assert all1_workflow.cau_hinh_cong_ty(tmp_path) is None
    (tmp_path / "company.json").write_text("{hỏng", encoding="utf-8")
    assert all1_workflow.cau_hinh_cong_ty(tmp_path) is None
    (tmp_path / "company.json").write_text('{"video_flow": {"a": 1}}', encoding="utf-8")
    assert all1_workflow.cau_hinh_cong_ty(tmp_path) == {"a": 1}


def test_cau_hinh_may_khu_hoi(tmp_path):
    assert all1_workflow.doc_cau_hinh_may(tmp_path) == {}
    p = all1_workflow.ghi_cau_hinh_may(Path("C:/X/App/All1.EXE"), tmp_path)
    assert p == tmp_path / "config" / "videoflow.json"
    cfg = all1_workflow.doc_cau_hinh_may(tmp_path)
    assert cfg["ten_tien_trinh"] == "all1.exe" and cfg["app"].endswith("All1.EXE")


def test_luc_mo_app_duoc_giu(tmp_path):
    now = datetime(2026, 12, 14, 9, 0, tzinfo=VN_TZ)
    mat = {"trang_thai": "mat_ket_noi", "chi_tiet": "x", "open_project": None, "logged_in": None}
    all1_workflow.ghi_lan_kiem(tmp_path, mat, now)
    f = tmp_path / all1_workflow.TRANG_THAI_REL
    d = json.loads(f.read_text(encoding="utf-8"))
    d["luc_mo_app"] = "2026-12-14T08:59:00+07:00"
    f.write_text(json.dumps(d), encoding="utf-8")
    all1_workflow.ghi_lan_kiem(tmp_path, mat, now + timedelta(minutes=30))
    assert all1_workflow.doc_lan_kiem(tmp_path)["luc_mo_app"] == "2026-12-14T08:59:00+07:00"
    all1_workflow.ghi_lan_kiem(tmp_path, {**mat, "trang_thai": "can_dang_nhap"}, now + timedelta(minutes=60))
    assert all1_workflow.trang_thai_cho_den(tmp_path) == "can_dang_nhap"
