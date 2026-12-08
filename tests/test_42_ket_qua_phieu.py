"""Kết quả của phiếu trên web (2026-12-07: "khi bấm vào các box này có thể hiển thị ra các tài liệu trực quan, gắn với
cái task này"). Thẻ phiếu báo "chưa nộp bản nháp" dù phiếu đã chấm 8/10, vì kết quả nằm trong tệp."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.task_files import list_task_files, resolve_output_file

TICKET = """---
ma: "261207-14j"
trang_thai: CHỜ CHẤM
---

# 261207-14j Sửa nhỏ ND-01

## Đầu vào

- thanh-pham/261207-04/video-nd01/prompt-hinh-v4.md

## Kết quả

- Hình 2 mới: `thanh-pham/261207-14j/hinh/hinh-2.svg`, `hinh-2.png`.
- Video: `thanh-pham/261207-14d/final-v3.mp4` (nháp `nhap-v3.mp4`), 1080 × 1920.
- Nghiệm thu: `thanh-pham/261207-14d/nghiem-thu-v3.md`, khung `thanh-pham/261207-14d/khung-v3/`.
- Không có: `thanh-pham/261207-14d/khong-co.mp4`, ngoài: `thanh-pham/../ops/bots.md`.
"""


def _company(root: Path) -> Path:
    for rel, data in {
        "tasks/261207-14j.md": TICKET.encode("utf-8"),
        "thanh-pham/261207-14j/hinh/hinh-2.svg": b"<svg/>",
        "thanh-pham/261207-14j/hinh/hinh-2.png": b"\x89PNG",
        "thanh-pham/261207-14j/lenh-da-chay.md": "lệnh".encode("utf-8"),
        "thanh-pham/261207-14j/du-an/assets/goc.png": b"\x89PNG",
        "thanh-pham/261207-14d/final-v3.mp4": b"\x00" * 64,
        "thanh-pham/261207-14d/nghiem-thu-v3.md": "đạt".encode("utf-8"),
        "thanh-pham/261207-14d/khung-v3/k-1.png": b"\x89PNG",
        "thanh-pham/261207-04/video-nd01/prompt-hinh-v4.md": b"x",
        "ops/bots.md": b"secret",
    }.items():
        path = root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)
    return root


def test_results_named_by_the_ticket_and_its_folder(tmp_path: Path) -> None:
    root = _company(tmp_path / "all1")
    got = list_task_files(root, "261207-14j")
    rels = [f["duong_dan"] for f in got["ket_qua"]]
    # "## Kết quả" first (the video lives in 14d's folder), inputs are not results
    assert rels[:4] == [
        "thanh-pham/261207-14j/hinh/hinh-2.svg",
        "thanh-pham/261207-14d/final-v3.mp4",
        "thanh-pham/261207-14d/nghiem-thu-v3.md",
        "thanh-pham/261207-14d/khung-v3/k-1.png",
    ]
    assert set(rels[4:]) == {"thanh-pham/261207-14j/hinh/hinh-2.png", "thanh-pham/261207-14j/lenh-da-chay.md"}
    assert "thanh-pham/261207-04/video-nd01/prompt-hinh-v4.md" not in rels
    assert [f["duong_dan"] for f in got["lam_viec"]] == ["thanh-pham/261207-14j/du-an/assets/goc.png"]
    svg = got["ket_qua"][0]
    assert svg["loai"] == "khac" and "url" not in svg  # never served: an SVG could run script on this origin
    video = got["ket_qua"][1]
    assert video["loai"] == "video" and video["url"] == "/api/v5/phieu/tep?duong=thanh-pham%2F261207-14d%2Ffinal-v3.mp4"
    assert got["noi_dung"].startswith("# 261207-14j") and "trang_thai" not in got["noi_dung"]
    assert got["thu_muc"] == "thanh-pham/261207-14j/"


@pytest.mark.parametrize("code", ["", "../ops", "261207-14j/../../x", "a b"])
def test_bad_codes_give_nothing(tmp_path: Path, code: str) -> None:
    assert list_task_files(_company(tmp_path / "all1"), code)["ket_qua"] == []


@pytest.mark.parametrize(
    "rel",
    ["ops/bots.md", "thanh-pham/../ops/bots.md", "thanh-pham/261207-14j/hinh/hinh-2.svg", "thanh-pham/khong-co.png", ""],
)
def test_only_viewable_output_files_are_served(tmp_path: Path, rel: str) -> None:
    assert resolve_output_file(_company(tmp_path / "all1"), rel) is None


def test_api_lists_and_serves(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = Path(init_company_workspace(
        slug="kq", display_name="KQ", workspace_path=tmp_path / "kq", industry_template="b2b-dich-vu", engine_root=eng
    )["workspace_path"])
    _company(ws)
    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        body = client.get("/api/v5/phieu/261207-14j/tep").json()
        assert body["ok"] and body["ket_qua"][1]["ten"] == "final-v3.mp4"
        text = client.get("/api/v5/phieu/tep", params={"duong": "thanh-pham/261207-14d/nghiem-thu-v3.md"})
        assert text.status_code == 200 and text.headers["content-type"] == "text/plain; charset=utf-8"
        assert text.headers["x-content-type-options"] == "nosniff" and text.text == "đạt"
        part = client.get(body["ket_qua"][1]["url"], headers={"Range": "bytes=0-15"})
        assert part.status_code == 206 and len(part.content) == 16
        assert client.get("/api/v5/phieu/tep", params={"duong": "ops/bots.md"}).status_code == 404
        assert client.get("/api/v5/phieu/khong-co/tep").json()["ket_qua"] == []
