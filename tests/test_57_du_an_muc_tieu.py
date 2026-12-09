"""Kiểm thử dự án và mục tiêu."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest

from ai_office.du_an_muc_tieu import (
    MAU_DU_AN,
    lay_du_an,
    liet_ke_du_an,
    liet_ke_muc_tieu,
    muc_tieu_theo_goal_title,
    tao_du_an,
    tao_muc_tieu,
)
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import tao_phieu_cua_chu


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    store.conn.row_factory = sqlite3.Row
    return eng


def test_tao_du_an_tu_chon_mau(ops):
    a = tao_du_an(ops.conn, ten="Dự án A")
    b = tao_du_an(ops.conn, ten="Dự án B", mau="#000000")
    assert a["mau"] in MAU_DU_AN
    assert b["mau"] == "#000000"
    assert lay_du_an(ops.conn, a["id"])["ten"] == "Dự án A"
    assert lay_du_an(ops.conn, 99999) is None


def test_thu_muc_khong_thoat_cong_ty(ops):
    for bad in ("../x", "C:\\x", "C:/x", "/etc", "\\\\srv\\x", "a/../b"):
        with pytest.raises(ValueError):
            tao_du_an(ops.conn, ten="X", thu_muc=bad)
    assert tao_du_an(ops.conn, ten="Y", thu_muc="a\\b")["thu_muc"] == "a/b"


def test_liet_ke_dem_phieu(ops):
    d = tao_du_an(ops.conn, ten="Dự án đếm")
    p1 = tao_phieu_cua_chu(ops, tieu_de="Một", nguoi_nhan="content", du_an_id=d["id"])
    tao_phieu_cua_chu(ops, tieu_de="Hai", nguoi_nhan="content", du_an_id=d["id"])
    ops.conn.execute("UPDATE office_tasks SET status='done' WHERE task_code=?", (p1["task_code"] if "task_code" in p1 else p1["ma"],))
    ops.conn.commit()
    ds = liet_ke_du_an(ops.conn)
    assert ds[0]["dac_biet"] == "khoi_tao"
    mine = next(x for x in ds if x["id"] == d["id"])
    assert (mine["so_phieu"], mine["so_xong"]) == (2, 1)


def test_muc_tieu_theo_goal_title(ops):
    a = muc_tieu_theo_goal_title(ops.conn, "Tăng doanh số")
    assert a == muc_tieu_theo_goal_title(ops.conn, "Tăng doanh số")
    assert muc_tieu_theo_goal_title(ops.conn, "việc lẻ") is None
    assert muc_tieu_theo_goal_title(ops.conn, "Phiếu việc Claude Cowork") is None
    assert muc_tieu_theo_goal_title(ops.conn, "") is None
    m = tao_muc_tieu(ops.conn, ten="Mục tiêu B")
    p = tao_phieu_cua_chu(ops, tieu_de="Gắn", nguoi_nhan="content", muc_tieu_id=m["id"])
    ma = p.get("task_code") or p.get("ma")
    row = ops.conn.execute("SELECT goal_title FROM office_tasks WHERE task_code=?", (ma,)).fetchone()
    assert row["goal_title"] == "Mục tiêu B"
    ml = {x["id"]: x for x in liet_ke_muc_tieu(ops.conn)}
    assert ml[m["id"]]["so_phieu"] == 1 and ml[m["id"]]["so_xong"] == 0


def test_mau_du_an_phai_la_ma_hex(ops):
    with pytest.raises(ValueError):
        tao_du_an(ops.conn, ten="A", mau="đỏ")
    assert tao_du_an(ops.conn, ten="B", mau="#AbC123")["mau"] == "#AbC123"


def test_thu_muc_chan_hai_cham_va_nul_moi_doan(ops, tmp_path):
    for bad in ("campaigns/a:b", "campaigns/x:stream", "a/\x00b", "campaigns/tet\x00"):
        with pytest.raises(ValueError):
            tao_du_an(ops.conn, ten="X", thu_muc=bad, office_root=tmp_path)
        with pytest.raises(ValueError):
            tao_du_an(ops.conn, ten="X", thu_muc=bad)
    assert tao_du_an(ops.conn, ten="Y", thu_muc="campaigns/tet", office_root=tmp_path)["thu_muc"] == "campaigns/tet"


def test_thu_muc_lien_ket_ra_ngoai_bi_chan(ops, tmp_path):
    import os

    ngoai = tmp_path.parent / f"{tmp_path.name}-ngoai"
    ngoai.mkdir()
    try:
        os.symlink(ngoai, tmp_path / "loi-tat", target_is_directory=True)
    except (OSError, NotImplementedError):
        pytest.skip("máy không cho tạo liên kết thư mục")
    with pytest.raises(ValueError):
        tao_du_an(ops.conn, ten="X", thu_muc="loi-tat/con", office_root=tmp_path)
