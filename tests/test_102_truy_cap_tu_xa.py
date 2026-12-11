"""Truy cập từ xa (11/12/2026): công tắc tunnel trong trang Cài đặt, mật khẩu đăng nhập, tác vụ AI-Office-TuXa."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_office import tu_xa
from ai_office.webapp.chu_routes import TIEU_DE_CHU
from ai_office.webapp.tu_xa_routes import router as tu_xa_router

REPO = Path(__file__).resolve().parents[1]
MA_TUNNEL = "eyJhIjoiMTIzNDU2Nzg5MCIsInQiOiJhYmNkZWYiLCJzIjoiWFlaIn0" + "x" * 20
MA_CHU = "ma-chu-thu-0123456789"


def test_bam_mat_khau_cung_dinh_dang_voi_node(tmp_path: Path) -> None:
    # Cùng mẫu với pixel-office/server/__tests__/dangNhapTuXa.test.ts: hai phía phải khớp từng byte.
    muoi = bytes.fromhex("00112233445566778899aabbccddeeff")
    assert tu_xa._bam("Mật khẩu thử 123", muoi).hex() == "de0950b80f19e7a37242856309019b161884b11c21f56c18337742eb5479fc13"


def test_dat_mat_khau_xoa_khoa_phien_va_kiem_duoc(tmp_path: Path) -> None:
    (tmp_path / "secrets").mkdir()
    (tmp_path / "secrets" / "web-khoa-phien").write_text("ab" * 32, encoding="utf-8")
    with pytest.raises(ValueError):
        tu_xa.ghi_mat_khau(tmp_path, "ngan")
    assert not tu_xa.da_dat_mat_khau(tmp_path)
    tu_xa.ghi_mat_khau(tmp_path, "mat-khau-dai-1")
    assert tu_xa.da_dat_mat_khau(tmp_path)
    assert tu_xa.kiem_mat_khau(tmp_path, "mat-khau-dai-1") and not tu_xa.kiem_mat_khau(tmp_path, "sai-mat-khau")
    assert not (tmp_path / "secrets" / "web-khoa-phien").exists()  # mọi phiên cũ hết hiệu lực
    ban = json.loads((tmp_path / "secrets" / "web-dang-nhap.json").read_text(encoding="utf-8"))
    assert "mat-khau-dai-1" not in json.dumps(ban) and ban["thuat_toan"] == "scrypt"


def test_ten_mien_va_ma_tunnel(tmp_path: Path) -> None:
    assert tu_xa.chuan_ten_mien("https://Office.Vi-Du.vn/abc") == "office.vi-du.vn"
    for sai in ("", "localhost", "a b.vn", "http://"):
        with pytest.raises(ValueError):
            tu_xa.chuan_ten_mien(sai)
    with pytest.raises(ValueError):
        tu_xa.ghi_ma_tunnel(tmp_path, "ngan")
    assert not tu_xa.co_ma_tunnel(tmp_path)
    tu_xa.ghi_ma_tunnel(tmp_path, MA_TUNNEL)
    assert tu_xa.co_ma_tunnel(tmp_path)


def test_lenh_giam_sat_chi_kieu_ten_mien_moi_mang_ma(tmp_path: Path) -> None:
    tu_xa.ghi_ma_tunnel(tmp_path, MA_TUNNEL)
    lenh, env = tu_xa.lenh_giam_sat(tmp_path, {"che_do": "quick"})
    assert lenh[-4:-2] == ["--mode", "quick"] or "quick" in lenh
    assert "CLOUDFLARE_TUNNEL_TOKEN" not in env and env["CLOUDFLARE_TUNNEL_MODE"] == "quick"
    lenh, env = tu_xa.lenh_giam_sat(tmp_path, {"che_do": "named", "ten_mien": ["office.vi-du.vn"]})
    assert env["CLOUDFLARE_TUNNEL_TOKEN"] == MA_TUNNEL and env["CLOUDFLARE_TUNNEL_HOSTNAME"] == "office.vi-du.vn"
    assert MA_TUNNEL not in " ".join(lenh)  # mã đi qua biến môi trường, không lộ trên dòng lệnh


class _ConGia:
    dem = 0

    def __init__(self, lenh: list[str], **_k: Any) -> None:
        self.lenh = lenh
        self.pid = 1000 + _ConGia.dem
        _ConGia.dem += 1
        self.song = True

    def poll(self) -> int | None:
        return None if self.song else 0

    def wait(self, timeout: float | None = None) -> int:
        return 0

    def terminate(self) -> None:
        self.song = False

    def kill(self) -> None:
        self.song = False


def test_giu_tunnel_bat_tat_va_chay_lai_khi_doi_cau_hinh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tu_xa, "tim_cloudflared", lambda home=None: "C:/cf/cloudflared.exe")
    monkeypatch.setattr(tu_xa, "CHO_KHOI_LAI_GIAY", 0.0)
    da_giet: list[int] = []
    monkeypatch.setattr(tu_xa, "_giet_cay", lambda con: (da_giet.append(con.pid), con.terminate()))
    mo: list[_ConGia] = []

    def _mo(lenh: list[str], **k: Any) -> _ConGia:
        con = _ConGia(lenh, **k)
        mo.append(con)
        return con

    buoc = [
        lambda: None,  # tắt: không chạy gì
        lambda: tu_xa.ghi_cau_hinh(tmp_path, tunnel_bat=True, che_do="quick"),
        lambda: None,  # vẫn bật, cùng cấu hình: không chạy thêm
        lambda: tu_xa.ghi_cau_hinh(tmp_path, che_do="named", ten_mien=["office.vi-du.vn"]),  # đổi: chạy lại
        lambda: tu_xa.ghi_cau_hinh(tmp_path, tunnel_bat=False),  # tắt: dừng
    ]
    vong = {"i": 0}

    def _dung() -> bool:
        if vong["i"] >= len(buoc):
            return True
        buoc[vong["i"]]()
        vong["i"] += 1
        return False

    assert tu_xa.giu_tunnel(tmp_path, dung=_dung, mo=_mo, ngu=lambda _s: None) == 0
    assert len(mo) == 2
    assert "quick" in mo[0].lenh and "named" in mo[1].lenh
    assert da_giet == [mo[0].pid, mo[1].pid]


def test_giu_tunnel_khong_chay_khi_chua_co_cloudflared(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(tu_xa, "tim_cloudflared", lambda home=None: "")
    tu_xa.ghi_cau_hinh(tmp_path, tunnel_bat=True)
    mo: list[Any] = []
    lan = {"n": 0}

    def _dung() -> bool:
        lan["n"] += 1
        return lan["n"] > 3

    tu_xa.giu_tunnel(tmp_path, dung=_dung, mo=lambda *a, **k: mo.append(a), ngu=lambda _s: None)
    assert mo == []


def _client(tmp_path: Path) -> TestClient:
    app = FastAPI()
    app.include_router(tu_xa_router)
    app.state.ai_office_home = tmp_path
    app.state.chu_secret = MA_CHU
    return TestClient(app)


def test_route_trang_thai_khong_lo_ma(tmp_path: Path) -> None:
    tu_xa.ghi_ma_tunnel(tmp_path, MA_TUNNEL)
    st = _client(tmp_path).get("/api/v5/tu-xa").json()
    assert st["co_ma_tunnel"] is True and st["tunnel_bat"] is False
    assert MA_TUNNEL not in json.dumps(st)


def test_route_doi_can_ma_chu_va_dieu_kien_bat(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    c = _client(tmp_path)
    chu = {TIEU_DE_CHU: MA_CHU}
    assert c.post("/api/v5/tu-xa/bat", json={"bat": True}).status_code == 403
    r = c.post("/api/v5/tu-xa/bat", json={"bat": True}, headers=chu)
    assert r.status_code == 400 and "mật khẩu" in r.json()["detail"]
    tu_xa.ghi_mat_khau(tmp_path, "mat-khau-dai-1")
    monkeypatch.setattr(tu_xa, "tim_cloudflared", lambda home=None: "")
    r = c.post("/api/v5/tu-xa/bat", json={"bat": True}, headers=chu)
    assert r.status_code == 400 and "cloudflared" in r.json()["detail"]
    monkeypatch.setattr(tu_xa, "tim_cloudflared", lambda home=None: "C:/cf/cloudflared.exe")
    assert c.post("/api/v5/tu-xa/cau-hinh", json={"che_do": "named"}, headers=chu).status_code == 200
    r = c.post("/api/v5/tu-xa/bat", json={"bat": True}, headers=chu)
    assert r.status_code == 400 and "tên miền" in r.json()["detail"]
    r = c.post(
        "/api/v5/tu-xa/cau-hinh",
        json={"che_do": "named", "ten_mien": "https://office.vi-du.vn", "ma_tunnel": MA_TUNNEL},
        headers=chu,
    )
    assert r.status_code == 200 and r.json()["ten_mien"] == "office.vi-du.vn"
    r = c.post("/api/v5/tu-xa/bat", json={"bat": True}, headers=chu)
    assert r.status_code == 200 and r.json()["tunnel_bat"] is True
    assert tu_xa.doc_cau_hinh(tmp_path)["tunnel_bat"] is True
    assert c.post("/api/v5/tu-xa/bat", json={"bat": False}, headers=chu).json()["tunnel_bat"] is False
    assert c.post("/api/v5/tu-xa/cau-hinh", json={"che_do": "la"}, headers=chu).status_code == 400


def test_cli_web_tu_xa(tmp_path: Path) -> None:
    import os
    import sys

    env = {**os.environ, "PYTHONPATH": str(REPO / "src"), "PYTHONIOENCODING": "utf-8", "AI_OFFICE_HOME": str(tmp_path)}

    def chay(*ts: str) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-m", "ai_office.cli", "web-tu-xa", *ts], capture_output=True, text=True, encoding="utf-8", env=env, timeout=120
        )

    assert chay("ten-mien", "https://office.vi-du.vn").returncode == 0
    r = chay("bat", "quick")
    assert r.returncode == 0 and "chưa đặt mật khẩu" in r.stdout
    cfg = json.loads((tmp_path / "web-truy-cap.json").read_text(encoding="utf-8"))
    assert cfg == {"ten_mien": ["office.vi-du.vn"], "tunnel_bat": True, "che_do": "quick"}
    assert chay("tat").returncode == 0
    assert json.loads(chay("trang-thai").stdout)["tunnel_bat"] is False
    assert chay("ten-mien", "khong hop le").returncode == 1


def test_lich_va_tu_xa_ps1() -> None:
    reg = (REPO / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    assert "-m ai_office.cli tunnel giu" in reg and "$tuXaSpec" in reg
    assert "@($vongTuanSpecs) + @($tuXaSpec)" in reg  # cập nhật máy cũ cũng tự thêm tác vụ
    ps = (REPO / "deploy" / "windows-vps" / "tu-xa.ps1").read_text(encoding="utf-8-sig")
    assert "web-tu-xa" in ps and "Remove-TaskTunnelCu" in ps
