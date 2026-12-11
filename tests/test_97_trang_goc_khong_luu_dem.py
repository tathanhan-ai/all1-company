"""Trang gốc không được giữ đệm: sau khi cập nhật, index.html cũ trỏ tới JS đã xoá và ra trang trắng."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi.testclient import TestClient

from ai_office.webapp.server import create_app


def test_trang_goc_bat_trinh_duyet_hoi_lai_moi_lan(tmp_path: Path) -> None:
    os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
    try:
        app = create_app(office_root=tmp_path, db_path=tmp_path / "v4.db", seed_if_empty=False)
        res = TestClient(app).get("/")
        assert res.status_code == 200
        assert res.headers.get("cache-control") == "no-cache"
    finally:
        os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)
