"""Kiểm thử chuyển phiếu cũ tự chạy một lần: nâng cấp công ty, khởi động máy chủ, công ty mới."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from ai_office.chuyen_phieu import chuyen_neu_can
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_kho import MOC_DA_CHUYEN, doc_moc
from ai_office.webapp.server import create_app
from ai_office.workspace_manager import init_company_workspace
from ai_office.workspace_upgrade import apply_company_upgrade

REPO_ROOT = Path(__file__).resolve().parents[1]

KHUNG = """---
ma: "{ma}"
ten: Việc {ma}
trang_thai: MỚI
loai_phieu: le
phong: ""
phieu_phong: ""
nguoi_lam: content
nguoi_cham: leader
loai_viec: ""
nac_quyen: ""
han: ""
muc_tieu: Tăng doanh số
phu_thuoc: []
can_chu_duyet: không
diem_tu_cham: ""
diem_cham_cheo: ""
vong_cham: 0
tao_luc: ""
cap_nhat: ""
---

# {ma}

## Yêu cầu

- **Kết quả cần có:** Một bài
- **Skill dùng:** Không có

## Nhật ký

- 2026-12-06 09:00 ceo: Nhận việc, bắt đầu.
- [2026-12-06 21:00] chủ: Làm nhanh giúp.
"""


def _viet(ws: Path, ma: str, noi_dung: str | None = None, ten_tep: str | None = None) -> None:
    t = ws / "tasks"
    t.mkdir(exist_ok=True)
    (t / f"{ten_tep or ma}.md").write_text(noi_dung or KHUNG.format(ma=ma), encoding="utf-8", newline="\n")


def _sql(ws: Path, cau: str, *a):
    c = sqlite3.connect(ws / ".memory" / "office_brain.db")
    try:
        r = c.execute(cau, a).fetchall()
        c.commit()
        return r
    finally:
        c.close()


def _luu_tru(ws: Path) -> list[Path]:
    return sorted((ws / "luu-tru").glob("truoc-nang-cap-*-phieu-*"))


@pytest.fixture()
def cty_cu(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ws = Path(
        init_company_workspace(
            slug="cty", display_name="Cty", workspace_path=tmp_path / "cty",
            industry_template="an-uong", engine_root=REPO_ROOT,
        )["workspace_path"]
    )
    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store)  # dựng bảng như bản mới
    store.close()
    _viet(ws, "261206-05")
    _viet(ws, "261207-03")
    _sql(ws, "DELETE FROM phieu_moc")  # giống công ty tạo từ bản cũ chưa có mốc
    assert not _luu_tru(ws)
    return ws


def _so_bl(ws: Path) -> int:
    return _sql(ws, "SELECT COUNT(*) FROM phieu_binh_luan")[0][0]


def test_nang_cap_tu_chuyen_phieu(cty_cu: Path) -> None:
    kq = apply_company_upgrade(cty_cu, REPO_ROOT)
    assert kq["ok"] and kq["chuyen_phieu"]["da_chuyen"] == 2
    assert _sql(cty_cu, "SELECT COUNT(*) FROM office_tasks")[0][0] == 2
    assert _sql(cty_cu, "SELECT gia_tri FROM phieu_moc WHERE khoa=?", MOC_DA_CHUYEN)
    n = _so_bl(cty_cu)
    assert n > 0
    kq2 = apply_company_upgrade(cty_cu, REPO_ROOT)
    assert kq2["chuyen_phieu"] is None and _so_bl(cty_cu) == n


def test_nang_cap_loi_chuyen_van_ok(cty_cu: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import ai_office.chuyen_phieu as cp

    monkeypatch.setattr(cp, "chuyen_neu_can", lambda ops: (_ for _ in ()).throw(RuntimeError("x")))
    kq = apply_company_upgrade(cty_cu, REPO_ROOT)
    assert kq["ok"] is True and kq["chuyen_phieu"]["ok"] is False and "phieu chuyen-du-lieu" in kq["chuyen_phieu"]["loi"]


def test_khoi_dong_lan_dau_chuyen_mot_lan(cty_cu: Path) -> None:
    create_app(office_root=cty_cu, seed_if_empty=False, enable_neural=False)
    assert _sql(cty_cu, "SELECT COUNT(*) FROM office_tasks")[0][0] == 2
    assert len(_luu_tru(cty_cu)) == 1


def test_khoi_dong_lai_khong_chuyen_lan_hai(cty_cu: Path) -> None:
    create_app(office_root=cty_cu, seed_if_empty=False, enable_neural=False)
    n, thu_muc = _so_bl(cty_cu), _luu_tru(cty_cu)
    create_app(office_root=cty_cu, seed_if_empty=False, enable_neural=False)
    assert _luu_tru(cty_cu) == thu_muc and _so_bl(cty_cu) == n


def _engine(goc: Path) -> OfficeOperationsEngine:
    store = OfficeMemoryStore(db_path=goc / "t.db", office_root=goc, enable_neural=False)
    return OfficeOperationsEngine(store, roster_preset="modular_v5")


def test_cong_ty_moi_dat_moc_ngay(tmp_path: Path) -> None:
    eng = _engine(tmp_path)
    assert doc_moc(eng.conn, MOC_DA_CHUYEN)
    assert not (tmp_path / "luu-tru").exists()


def test_cong_ty_cu_chua_dat_moc(tmp_path: Path) -> None:
    _viet(tmp_path, "261206-05")
    assert doc_moc(_engine(tmp_path).conn, MOC_DA_CHUYEN) is None


def test_khong_tep_thi_khong_sao_luu(tmp_path: Path) -> None:
    eng = _engine(tmp_path)
    eng.conn.execute("DELETE FROM phieu_moc")
    eng.conn.execute(
        "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, created_at, updated_at) "
        "VALUES ('a-1', 'g', 't', 'ceo', 'ceo', '2026-12-01', '2026-12-01')"
    )
    eng.conn.commit()
    assert chuyen_neu_can(eng)["ok"]
    assert not (tmp_path / "luu-tru").exists()
    assert doc_moc(eng.conn, MOC_DA_CHUYEN)


def test_ma_cu_co_dau_khong_them_dong_ket(tmp_path: Path) -> None:
    eng = _engine(tmp_path)
    eng.conn.execute("DELETE FROM phieu_moc")
    eng.conn.execute(
        "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, created_at, updated_at) "
        "VALUES ('bài tết 1', 'g', 't', 'ceo', 'ceo', '2026-12-01', '2026-12-01')"
    )
    eng.conn.commit()
    _viet(tmp_path, "bài tết 1", ten_tep="bai-tet-1")
    kq = chuyen_neu_can(eng)
    assert kq["khong_doc_duoc"] == ["bai-tet-1.md"]
    assert eng.conn.execute("SELECT COUNT(*) FROM office_tasks").fetchone()[0] == 1


def test_tep_hong_trung_ten_voi_tep_doc_duoc_van_ket(tmp_path: Path) -> None:
    eng = _engine(tmp_path)
    eng.conn.execute("DELETE FROM phieu_moc")
    eng.conn.commit()
    _viet(tmp_path, "bai-1")
    _viet(tmp_path, "Bai 1", ten_tep="Bai 1")
    kq = chuyen_neu_can(eng)
    assert kq["khong_doc_duoc"] == ["Bai 1.md"]
    r = eng.conn.execute("SELECT status FROM office_tasks WHERE task_code = 'Bai 1'").fetchone()
    assert r is not None and r[0] == "blocked"
