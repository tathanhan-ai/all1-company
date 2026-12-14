"""Trang Video: chỉ video của bài sắp đăng, mở trang chỉ tải ảnh bìa (chủ chốt 14/12/2026)."""

from __future__ import annotations

import json
import sqlite3
import subprocess
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from ai_office import so_duyet, video_gallery as vg
from ai_office.bai_tuan import VN_TZ, content_hash, load_week

NOW = datetime(2026, 12, 14, 10, 0, tzinfo=VN_TZ)
TUAN = "2026-12-14"


def _lo(root: Path, *bai: tuple[str, str, str]) -> None:
    d = root / "campaigns" / f"tuan-{TUAN}"
    ds = []
    for ma, gio, ten in bai:
        rel = f"campaigns/tuan-{TUAN}/{ma}/{ten}"
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(f"{ma}".encode() * 100)
        ds.append({"ma_bai": ma, "gio_dang": f"{gio}:00+07:00", "loai": "video", "mau": "xanh", "vi_sao": "",
                   "chu_thich": f"Chữ {ma}\nDòng hai", "tep": [rel], "ma_phieu": "261212-07"})
    (d / "lo-bai.json").write_text(json.dumps({"bai": ds}, ensure_ascii=False), encoding="utf-8")


@pytest.fixture()
def cty(tmp_path: Path):
    root = tmp_path / "cty"
    (root / ".memory").mkdir(parents=True)
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    so_duyet.ensure_so_duyet_schema(conn)
    yield root, conn
    conn.close()


def _duyet(root: Path, conn: sqlite3.Connection, ma: str, hanh_dong: str) -> None:
    b = next(x for x in load_week(root, NOW.date()) if x.ma_bai == ma)
    so_duyet.record(conn, ma_bai=ma, ma_bam=content_hash(root, b), hanh_dong=hanh_dong, ghi_chu="", giay_xem=1,
                    da_xac_nhan_gia=False, nguon="web", now=NOW)


def test_chi_video_cua_bai_sap_dang(cty) -> None:
    root, conn = cty
    _lo(root, ("T1", "2026-12-18T20:00", "a.mp4"), ("T2", "2026-12-16T20:00", "b.mp4"), ("T3", "2026-12-17T20:00", "c.mp4"),
        ("T4", "2026-12-19T20:00", "d.mp4"), ("T5", "2026-12-13T20:00", "qua-gio.mp4"), ("T6", "2026-12-15T11:00", "anh.png"),
        ("T7", "2026-12-20T20:00", "e.mp4"), ("T8", "2026-12-20T21:00", "f.mp4"))
    (root / "thanh-pham" / "261212-07").mkdir(parents=True)
    (root / "thanh-pham" / "261212-07" / "nhap.mp4").write_bytes(b"nhap")
    for ma, hanh_dong in (("T2", "dong_y"), ("T3", "dong_y"), ("T4", "bo"), ("T7", "bo"), ("T8", "sua")):
        _duyet(root, conn, ma, hanh_dong)
    for ma in ("T2", "T7"):
        so_duyet.ghi_dang(conn, ma_bai=ma, ma_bam="x", trang_thai="da_hen")
    ds = vg.video_sap_dang(conn, root, NOW)
    assert [(v["ma_bai"], v["trang_thai"]) for v in ds] == [
        ("T2", "da_hen"), ("T3", "cho_hen"), ("T1", "cho_duyet"), ("T7", "dang_go"), ("T8", "dang_sua"),
    ]
    v = ds[0]
    assert v["gio_chu"] == "Thứ Tư, 8 giờ tối" and v["tieu_de"] == "Chữ T2" and v["phieu"] == "261212-07"
    assert v["url"].startswith("/api/v5/video/tep?duong=campaigns%2F") and v["bia"].startswith("/api/v5/video/bia?duong=campaigns%2F")


@pytest.mark.parametrize(
    "rel",
    ["dau-vao/khach-gui.mp4", "thanh-pham/../dau-vao/khach-gui.mp4", "thanh-pham/261207-14d/ghi-chu.md",
     "thanh-pham/261207-14d/khong-co.mp4", "C:/Windows/win.ini", ""],
)
def test_only_videos_inside_the_output_folders_are_served(tmp_path: Path, rel: str) -> None:
    (tmp_path / "dau-vao").mkdir()
    (tmp_path / "dau-vao" / "khach-gui.mp4").write_bytes(b"k")
    assert vg.resolve_video(tmp_path, rel) is None and vg.anh_bia(tmp_path, rel) is None


@pytest.fixture()
def ffmpeg_gia(monkeypatch: pytest.MonkeyPatch) -> list[list[str]]:
    goi: list[list[str]] = []

    def chay(lenh: list[str], **_k: Any) -> None:
        goi.append(lenh)
        if lenh[lenh.index("-ss") + 1] == "1":
            raise subprocess.CalledProcessError(1, lenh)  # video ngắn hơn một giây
        Path(lenh[-1]).write_bytes(b"\xff\xd8\xffanh")

    monkeypatch.setattr(vg, "_ffmpeg", lambda: "ffmpeg")
    monkeypatch.setattr(vg.subprocess, "run", chay)
    return goi


def test_anh_bia_tao_mot_lan_va_con_sau_khi_don_video(tmp_path: Path, ffmpeg_gia: list[list[str]]) -> None:
    f = tmp_path / "campaigns" / "a.mp4"
    f.parent.mkdir(parents=True)
    f.write_bytes(b"video")
    anh = vg.anh_bia(tmp_path, "campaigns/a.mp4")
    assert anh is not None and anh.parent == tmp_path.resolve() / ".memory" / "anh-bia" and len(ffmpeg_gia) == 2
    assert vg.anh_bia(tmp_path, "campaigns/a.mp4") == anh and len(ffmpeg_gia) == 2
    sha = anh.stem
    f.unlink()
    assert vg.anh_bia(tmp_path, "campaigns/a.mp4") is None
    (f.parent / "a.mp4.da-dang.md").write_text(f"(1 MB, sha256 {sha})", encoding="utf-8")
    assert vg.anh_bia(tmp_path, "campaigns/a.mp4") == anh
    assert [p.name for p in anh.parent.iterdir()] == [anh.name]  # không để lại tệp tạm


def test_khong_co_ffmpeg_thi_khong_co_anh(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    (tmp_path / "campaigns").mkdir()
    (tmp_path / "campaigns" / "a.mp4").write_bytes(b"video")
    monkeypatch.setattr(vg, "_ffmpeg", lambda: None)
    assert vg.anh_bia(tmp_path, "campaigns/a.mp4") is None


def test_don_anh_bia_cu(tmp_path: Path) -> None:
    import os

    d = tmp_path / ".memory" / "anh-bia"
    d.mkdir(parents=True)
    cu, moi = d / "a.jpg", d / "b.jpg"
    for p in (cu, moi):
        p.write_bytes(b"x")
    luc = (datetime.now() - timedelta(days=vg.GIU_BIA_NGAY + 1)).timestamp()
    os.utime(cu, (luc, luc))
    assert vg.don_anh_bia(tmp_path, thu=True) == 1 and cu.exists()
    assert vg.don_anh_bia(tmp_path) == 1 and not cu.exists() and moi.exists()


def test_api_anh_bia_va_phat_co_tua(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, ffmpeg_gia: list[list[str]]) -> None:
    from ai_office.webapp.server import _is_lock_free_api_path, create_app

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    ws = tmp_path / "vd"
    _lo(ws, ("T1", "2026-12-18T20:00", "a.mp4"))
    tep = ws / "campaigns" / f"tuan-{TUAN}" / "T1" / "a.mp4"
    tep.write_bytes(bytes(range(256)) * 40)
    assert _is_lock_free_api_path("GET", "/api/v5/video/bia")  # ffmpeg không được giữ cả web
    with TestClient(create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")) as client:
        (v,) = client.get("/api/v5/video").json()["video"]
        bia = client.get(v["bia"])
        assert bia.status_code == 200 and bia.headers["content-type"] == "image/jpeg"
        part = client.get(v["url"], headers={"Range": "bytes=256-511"})
        assert part.status_code == 206 and part.headers["content-range"] == "bytes 256-511/10240"
        assert part.content == bytes(range(256))
        assert client.get("/api/v5/video/tep", params={"duong": "../ops/bots.md"}).status_code == 404
        assert client.get("/api/v5/video/bia", params={"duong": "../ops/bots.md"}).status_code == 404
        (b,) = client.get("/api/v5/chu/tuan-nay").json()["bai"]
        assert b["bia_url"] == [v["bia"]] and b["tep_con"] == [True]


def test_video_da_duyet_chua_xep_hien_rieng_va_chu_bo_duoc(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    ws = tmp_path / "vd"
    _lo(ws, ("T1", "2026-12-18T20:00", "a.mp4"))
    d = ws / "thanh-pham" / "261211-12"
    d.mkdir(parents=True)
    (d / "final-bao-gia.mp4").write_bytes(b"bao gia")
    (d / "canh1-thu.mp4").write_bytes(b"thu")
    (d / "a.mp4").write_bytes(b"T1" * 100)  # đã xếp vào bài T1
    with TestClient(create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5", chu_secret="ma-chu")) as client:
        conn = client.app.state.store.conn
        conn.execute(
            "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, status, draft_output, created_at, "
            "updated_at) VALUES ('261211-12', 'm', 'Reel báo giá', 'media', 'leader', 'done', 'final-bao-gia.mp4 và a.mp4', 'x', 'x')"
        )
        conn.commit()
        lay = lambda: client.get("/api/v5/video").json()  # noqa: E731
        (v,) = lay()["chua_xep"]
        assert (v["phieu"], v["tieu_de"], v["trang_thai"]) == ("261211-12", "Reel báo giá", "chua_xep")
        assert [x["ma_bai"] for x in lay()["video"]] == ["T1"]
        than = {"duong": v["duong_dan"], "bo": True}
        assert client.post("/api/v5/chu/video-bo", json=than).status_code == 403  # chỉ chủ
        chu = {"X-VanPhong-Chu": "ma-chu"}
        assert client.post("/api/v5/chu/video-bo", json=than, headers=chu).status_code == 200
        assert lay()["chua_xep"][0]["trang_thai"] == "se_xoa"
        client.post("/api/v5/chu/video-bo", json={**than, "bo": False}, headers=chu)
        assert lay()["chua_xep"][0]["trang_thai"] == "chua_xep"
        rel_bai = lay()["video"][0]["duong_dan"]
        assert client.post("/api/v5/chu/video-bo", json={"duong": rel_bai, "bo": True}, headers=chu).status_code == 409
