"""Xem video đội đã dựng ngay trên web (2026-12-07: "khi video xong thì có thể xem ở đâu")."""

from __future__ import annotations

import os
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.video_gallery import list_videos, resolve_video


@pytest.fixture()
def company(tmp_path: Path) -> Path:
    root = tmp_path / "all1"
    (root / "thanh-pham" / "261207-14d").mkdir(parents=True)
    (root / "ban-giao" / "all1-browser" / "2026-12-09").mkdir(parents=True)
    (root / "dau-vao").mkdir()
    (root / "thanh-pham" / "261207-14d" / "nhap.mp4").write_bytes(b"n" * 2048)
    time.sleep(0.02)
    (root / "thanh-pham" / "261207-14d" / "final.mp4").write_bytes(bytes(range(256)) * 40)
    (root / "thanh-pham" / "261207-14d" / "ghi-chu.md").write_text("x", encoding="utf-8")
    (root / "dau-vao" / "khach-gui.mp4").write_bytes(b"k")  # inputs are not shown
    os.utime(root / "thanh-pham" / "261207-14d" / "nhap.mp4", (time.time() - 60, time.time() - 60))
    return root


def test_lists_the_team_videos_newest_first(company: Path) -> None:
    videos = list_videos(company)
    assert [v["duong_dan"] for v in videos] == ["thanh-pham/261207-14d/final.mp4", "thanh-pham/261207-14d/nhap.mp4"]
    final = videos[0]
    assert final["phieu"] == "261207-14d" and final["kich_thuoc"] == 10240
    assert final["url"] == "/api/v5/video/tep?duong=thanh-pham%2F261207-14d%2Ffinal.mp4"


@pytest.mark.parametrize(
    "rel",
    ["dau-vao/khach-gui.mp4", "thanh-pham/../dau-vao/khach-gui.mp4", "thanh-pham/261207-14d/ghi-chu.md",
     "thanh-pham/261207-14d/khong-co.mp4", "C:/Windows/win.ini", ""],
)
def test_only_videos_inside_the_output_folders_are_served(company: Path, rel: str) -> None:
    assert resolve_video(company, rel) is None


def test_api_lists_and_streams_with_seeking(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, company: Path) -> None:
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = Path(init_company_workspace(
        slug="vd", display_name="VD", workspace_path=tmp_path / "vd", industry_template="b2b-dich-vu", engine_root=eng
    )["workspace_path"])
    (ws / "thanh-pham" / "261207-14d").mkdir(parents=True)
    (ws / "thanh-pham" / "261207-14d" / "final.mp4").write_bytes(bytes(range(256)) * 40)
    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        listed = client.get("/api/v5/video").json()["video"]
        assert [v["ten"] for v in listed] == ["final.mp4"]
        whole = client.get(listed[0]["url"])
        assert whole.status_code == 200 and whole.headers["content-type"] == "video/mp4" and len(whole.content) == 10240
        part = client.get(listed[0]["url"], headers={"Range": "bytes=256-511"})
        assert part.status_code == 206 and part.headers["content-range"] == "bytes 256-511/10240"
        assert part.content == bytes(range(256))
        assert client.get("/api/v5/video/tep", params={"duong": "../ops/bots.md"}).status_code == 404
