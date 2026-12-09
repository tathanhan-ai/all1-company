"""Task 5: nút "Mở lại ứng dụng làm video" trên trang chủ shop."""

from __future__ import annotations

import json
from datetime import datetime

import pytest
from fastapi.testclient import TestClient

from ai_office import all1_workflow, so_duyet, thong_bao
from ai_office.bai_tuan import VN_TZ

URL = "/api/v5/chu/khoi-dong-lai-workflow"
SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
BAY_GIO = datetime(2026, 12, 15, 9, 0, tzinfo=VN_TZ)


def _mo(tmp_path, monkeypatch, co_flow: bool):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: BAY_GIO)
    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    if co_flow:
        (ws / "company.json").write_text(json.dumps({"video_flow": {"kieu_a": False}}), encoding="utf-8")
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False,
                     roster_preset="modular_v5", chu_secret=SECRET)
    return ws, TestClient(app)


@pytest.fixture()
def client_flow(tmp_path, monkeypatch):
    ws, tc = _mo(tmp_path, monkeypatch, True)
    with tc:
        tc.ws = ws
        yield tc


@pytest.fixture()
def client_khong_flow(tmp_path, monkeypatch):
    _, tc = _mo(tmp_path, monkeypatch, False)
    with tc:
        yield tc


def test_khong_tieu_de_chu_bi_tu_choi(client_flow):
    assert client_flow.post(URL).status_code in (401, 403)


def test_bam_duoc_ghi_co(client_flow):
    r = client_flow.post(URL, headers=HDR)
    assert r.status_code == 200 and r.json()["ok"] is True
    assert r.json()["cau"] == "Em đang mở lại ứng dụng, khoảng 2–3 phút là xong."
    assert thong_bao.loi_ky_thuat(r.json()["cau"]) == []
    assert all1_workflow.doc_co(client_flow.ws)["xu_ly"] is None


def test_bam_lai_ngay_429_loi_thuong(client_flow):
    client_flow.post(URL, headers=HDR)
    r = client_flow.post(URL, headers=HDR)
    assert r.status_code == 429
    assert "chờ vài phút" in r.json()["detail"]
    assert thong_bao.loi_ky_thuat(r.json()["detail"]) == []


def test_cong_ty_chua_dung_404(client_khong_flow):
    r = client_khong_flow.post(URL, headers=HDR)
    assert r.status_code == 404
    assert r.json()["detail"] == "Văn phòng này chưa dùng ứng dụng làm video."
    assert thong_bao.loi_ky_thuat(r.json()["detail"]) == []
