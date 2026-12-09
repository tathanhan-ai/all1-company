"""Task 15a: vai quảng cáo dùng công cụ thật, CEO chuyển lời duyệt, ba lượt làm việc, đếm chờ duyệt."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office import so_duyet
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import de_nghi, khoa, may, so
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record

REPO = Path(__file__).resolve().parents[1]
VAI = "facebook-ads"
D = datetime(2026, 12, 8, tzinfo=VN_TZ)


def _doc(rel: str) -> str:
    return (REPO / rel).read_text(encoding="utf-8")


# ---- mẫu vai ---------------------------------------------------------------

def test_facebook_ads_template_uses_tools():
    t = _doc("templates/agents/facebook-ads.md")
    for ten in ("qc_de_nghi", "qc_so_lieu", "qc_trang_thai", "da_lam"):
        assert ten in t
    assert "Không bao giờ tự tạo, bật, tắt" not in t
    assert "chỉ dùng các lệnh đọc" not in t
    dong = next(d for d in t.splitlines() if d.startswith("disallowedTools:"))
    for cam in ("Bash", "NotebookEdit", "WebSearch", "WebFetch"):
        assert cam in dong
    assert "dau-vao/" in t  # đường CSV còn khi chưa có kết nối


def test_skills_use_tools():
    for ten in ("doc-so-quang-cao-facebook", "de-xuat-ngan-sach-facebook"):
        s = _doc(f"templates/modules/facebook-ads/skills/{ten}/SKILL.md")
        assert "qc_so_lieu" in s
    assert "qc_de_nghi" in _doc("templates/modules/facebook-ads/skills/de-xuat-ngan-sach-facebook/SKILL.md")


def test_ceo_template_has_ads_section_after_giao_viec():
    t = _doc("templates/agents/ceo.md")
    assert "## Phòng Quảng cáo" in t
    assert t.index("## Giao việc") < t.index("## Phòng Quảng cáo") < t.index("## Skill của CEO")
    muc = t.split("## Phòng Quảng cáo")[1].split("\n## ")[0]
    for ten in ("qc_bao_cao", "qc_de_nghi", "he_thong", "facebook-ads", "Duyệt"):
        assert ten in muc


def test_ceo_chi_chu_nut_dung_va_lenh_telegram():
    muc = _doc("templates/agents/ceo.md").split("## Phòng Quảng cáo")[1].split("\n## ")[0]
    for cum in ("không tự làm được", "/dungqc", "/tathetqc", "/chaylaiqc", "Dừng AI quảng cáo", "Tắt hết quảng cáo"):
        assert cum in muc, cum


def test_luat_chung_daily_cap_clause():
    t = _doc("templates/LUAT-CHUNG.md")
    muc = t.split("## Chi tiền quảng cáo")[1].split("\n## ")[0]
    assert "trần" in muc and "tuyệt đối" in muc and "máy quảng cáo" in muc


# ---- ba lượt mỗi ngày --------------------------------------------------------

@pytest.fixture()
def nha(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    (home / "workspaces.json").write_text(
        json.dumps({"engine_root": None, "active_company": None, "companies": {}}), encoding="utf-8")
    return home


def _cong_ty(nha: Path, tmp_path: Path, slug: str, *, bat: int = 1, ket_noi: bool = True) -> Path:
    ws = tmp_path / "ws" / slug
    path = ws / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = store.conn
    if ket_noi:
        so.ensure_schema(c)
        ensure_so_duyet_schema(c)
        c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai, tep_khoa) VALUES (1,'meta','Shop','hoat_dong', ?)",
                  (khoa.luu_token(slug, 1, "EAAB-token-gia"),))
        c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) VALUES ('1',1,'meta','Shop','VND',?)",
                  (bat,))
        c.commit()
    store.close()
    f = nha / "workspaces.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["companies"][slug] = {"workspace_path": str(ws)}
    f.write_text(json.dumps(d), encoding="utf-8")
    return path


def _hang_doi(path: Path) -> list[tuple[str, str, dict]]:
    c = sqlite3.connect(path)
    try:
        rows = c.execute("SELECT event_kind, content_text, meta_json FROM channel_outbox ORDER BY id").fetchall()
    except sqlite3.Error:
        return []
    finally:
        c.close()
    return [(k, t, json.loads(m)) for k, t, m in rows]


def _luot(path: Path) -> list[str]:
    return [m["buoc"] for k, _, m in _hang_doi(path) if m.get("vai") == VAI]


def test_round_fires_once_per_slot(nha, tmp_path):
    p = _cong_ty(nha, tmp_path, "a")
    may.mot_vong(D.replace(hour=9, minute=5), thu_so=False)
    may.mot_vong(D.replace(hour=9, minute=40), thu_so=False)
    assert _luot(p) == ["quang-cao-09"]
    k, text, meta = _hang_doi(p)[0]
    assert k == "web_he_thong" and meta["buoc"] == "quang-cao-09"
    assert "qc_so_lieu" in text and "qc_de_nghi" in text and "facebook-ads" in text
    may.mot_vong(D.replace(hour=14, minute=1), thu_so=False)
    may.mot_vong(D.replace(hour=20, minute=30), thu_so=False)
    assert _luot(p) == ["quang-cao-09", "quang-cao-14", "quang-cao-20"]
    c = sqlite3.connect(p)
    khoa_luot = [r[0] for r in c.execute("SELECT khoa FROM qc_trang_thai WHERE khoa LIKE 'luot:%' ORDER BY khoa")]
    c.close()
    assert khoa_luot == ["luot:2026-12-08:09", "luot:2026-12-08:14", "luot:2026-12-08:20"]
    may.mot_vong(D.replace(hour=20, minute=50) + timedelta(days=1), thu_so=False)  # hôm sau: lượt mới
    assert len(_luot(p)) == 4


def test_round_skips_before_slot_and_stale_slot(nha, tmp_path):
    p = _cong_ty(nha, tmp_path, "a")
    may.mot_vong(D.replace(hour=8, minute=59), thu_so=False)
    assert _luot(p) == []
    may.mot_vong(D.replace(hour=11, minute=1), thu_so=False)  # lượt 9h đã quá 2 giờ: máy vừa bật, bỏ
    assert _luot(p) == []
    may.mot_vong(D.replace(hour=11, minute=0), thu_so=False)  # đúng 2 giờ: còn kịp
    assert _luot(p) == ["quang-cao-09"]


def test_round_skips_during_emergency_stop(nha, tmp_path):
    p = _cong_ty(nha, tmp_path, "a")
    c = sqlite3.connect(p)
    c.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', ?)", (json.dumps({"bat": True}),))
    c.commit()
    c.close()
    may.mot_vong(D.replace(hour=9, minute=5), thu_so=False)
    assert _luot(p) == []


def test_round_only_for_companies_with_enabled_account(nha, tmp_path):
    tat = _cong_ty(nha, tmp_path, "tat", bat=0)
    _cong_ty(nha, tmp_path, "khong", ket_noi=False)
    co = _cong_ty(nha, tmp_path, "co")
    may.mot_vong(D.replace(hour=14, minute=5), thu_so=False)
    assert _luot(tat) == []
    assert _luot(co) == ["quang-cao-14"]


# ---- /api/v5/chu/cho-duyet đếm quảng cáo --------------------------------------

@pytest.fixture()
def app_chu(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: D.replace(hour=9))
    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as tc:
        yield app, tc


def test_cho_duyet_counts_ads_without_tables(app_chu):
    _, tc = app_chu
    assert tc.get("/api/v5/chu/cho-duyet").json()["quang_cao"] == 0


def test_cho_duyet_counts_ads_proposals(app_chu):
    app, tc = app_chu
    c = app.state.store.conn
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1,'meta','Shop','hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) VALUES ('1',1,'meta','Shop','VND',1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N1','1','nhom','Nhóm 1','ACTIVE',300000,5000,1)")
    c.commit()
    a = de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=360000,
                    ly_do="Ra đơn tốt", dan_chung="số 3 ngày", now=D.replace(hour=8), trang_thai="cho_chu")
    b = de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=380000,
                    ly_do="Ra đơn tốt", dan_chung="số 3 ngày", now=D.replace(hour=8), trang_thai="cho_chu")
    assert tc.get("/api/v5/chu/cho-duyet").json()["quang_cao"] == 2
    record(c, ma_bai=a["ma"], ma_bam=a["ma_bam"], hanh_dong="dong_y", nguon="web", now=D.replace(hour=8, minute=30))
    assert tc.get("/api/v5/chu/cho-duyet").json()["quang_cao"] == 1
    assert b["ma"] != a["ma"]
