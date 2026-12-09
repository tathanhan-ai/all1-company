"""Ba đường /api/v4/tasks ghi từ web đòi mã chủ (X-VanPhong-Chu)."""
from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}


@pytest.fixture()
def tc(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(
        office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET
    )
    with TestClient(app) as client:
        yield client


def test_ba_duong_can_ma_chu(tc):
    cac_duong = [
        ("/api/v4/tasks/MA-KHONG-CO/complete-ops", {"evidence_url": "https://example.com/bang-chung"}),
        ("/api/v4/tasks/submit-draft", {"task_code": "MA-KHONG-CO", "draft_text": "Nháp thử."}),
        ("/api/v4/tasks/scan-3h", None),
    ]
    # Không có tiêu đề chủ thì cả ba đường đều 403.
    for url, body in cac_duong:
        res = tc.post(url, json=body) if body is not None else tc.post(url)
        assert res.status_code == 403, url

    # Có mã chủ: scan-3h đi qua và trả khoá ok.
    res = tc.post("/api/v4/tasks/scan-3h", headers=HDR)
    assert res.status_code == 200
    assert res.json()["ok"] is True

    # Có mã chủ: submit-draft với mã phiếu không tồn tại là 404 (không phải 403).
    res = tc.post(
        "/api/v4/tasks/submit-draft", headers=HDR, json={"task_code": "MA-KHONG-CO", "draft_text": "Nháp thử."}
    )
    assert res.status_code == 404


def test_cham_cheo_tren_web_can_ma_chu_va_dung_buoc(tc):
    ops = tc.app.state.ops
    ma = ops.create_delegated_task(title="Viết bài Tết", assignee_slug="content", delegated_by="ceo")["task_code"]
    body = {"task_code": ma, "yeu_cau": 2, "du_kien": 2, "thuong_hieu": 2, "dung_duoc_ngay": 2, "trong_quyen_han": 2}

    # Không có tiêu đề chủ: 403.
    assert tc.post("/api/v4/tasks/peer-review", json=body).status_code == 403

    # Có mã chủ nhưng phiếu chưa nộp (đang làm): 409, phiếu giữ nguyên.
    res = tc.post("/api/v4/tasks/peer-review", json=body, headers=HDR)
    assert res.status_code == 409
    row = ops.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    assert row[0] == "in_progress"
    assert ops.conn.execute("SELECT COUNT(*) FROM peer_reviews WHERE task_code = ?", (ma,)).fetchone()[0] == 0

    # Phiếu không có: 404. Phiếu đang chờ chấm: chấm được.
    assert tc.post("/api/v4/tasks/peer-review", json={**body, "task_code": "MA-KHONG-CO"}, headers=HDR).status_code == 404
    nhap = "3 giây đầu gọi đúng nỗi đau quên việc của chủ shop và hướng dẫn 3 bước xử lý ngay."
    assert tc.post(
        "/api/v4/tasks/submit-draft", headers=HDR, json={"task_code": ma, "draft_text": nhap}
    ).status_code == 200
    res = tc.post("/api/v4/tasks/peer-review", json=body, headers=HDR)
    assert res.status_code == 200 and res.json()["passed"] is True


def test_giao_muc_tieu_6_dong_can_ma_chu(tc):
    body = {"muc_tieu": "Ra 3 bài giới thiệu cà phê rang mộc"}
    assert tc.post("/api/v4/goals/submit", json=body).status_code == 403
    assert tc.app.state.ops.conn.execute("SELECT COUNT(*) FROM office_tasks").fetchone()[0] == 0
    res = tc.post("/api/v4/goals/submit", json=body, headers=HDR)
    assert res.status_code != 403
    assert res.status_code == 200, res.text
    assert res.json()["ok"] is True and res.json()["tasks_created"]
