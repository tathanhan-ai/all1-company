"""Task 10: công cụ MCP của phòng quảng cáo (chỉ đọc sổ, đề nghị chỉ ghi một dòng, không mạng)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import mcp_tools, so
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema

VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=VN_TZ)
TOKEN_MAU = "EAAB-token-mau-12345"


@pytest.fixture()
def db(tmp_path: Path):
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai, tep_khoa) "
              "VALUES (1, 'meta', 'Shop', 'hoat_dong', 'secrets/meta-1.bin')")
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai, tep_khoa) "
              "VALUES (2, 'tiktok', 'Shop TT', 'hoat_dong', 'secrets/tiktok-2.bin')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat, loai_ket_qua, gia_muc_tieu) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1, 'don', 50000)")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('9', 1, 'meta', 'Tắt', 'VND', 0)")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('T1', 2, 'tiktok', 'TT', 'USD', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly, luc_doc) "
              "VALUES ('N1', '1', 'nhom', NULL, 'Nhóm 1', 'ACTIVE', 300000, 5000, 1, '2026-12-08T08:59:00+07:00')")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, quan_ly) "
              "VALUES ('A1', '1', 'quang_cao', 'N1', 'Quảng cáo 1', 'ACTIVE', 0)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, quan_ly) "
              "VALUES ('TN1', 'T1', 'nhom', 'TT nhóm', 'ACTIVE', 1000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay) VALUES ('VND', 500000)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay) VALUES ('USD', 10000)")
    for ngay, chi, kq in (("2026-12-06", 100000, 2), ("2026-12-07", 150000, 3)):
        c.execute("INSERT INTO qc_so_lieu VALUES (?, 'A1', ?, 1000, 50, ?)", (ngay, chi, kq))
    c.commit()
    yield c
    c.close()
    store.close()


def _goi(db, ten, **args):
    return mcp_tools.dispatch_qc_tool(db, ten, args, NOW)


def test_tools_listed_and_schema_valid():
    assert mcp_tools.QC_TOOL_NAMES == frozenset(
        {"qc_tai_khoan", "qc_doi_tuong", "qc_so_lieu", "qc_de_nghi", "qc_trang_thai", "qc_bao_cao", "qc_hoc",
         "qc_viec", "qc_doc"})
    assert {t["name"] for t in mcp_tools.QC_TOOLS} == set(mcp_tools.QC_TOOL_NAMES)
    for t in mcp_tools.QC_TOOLS:
        assert t["description"]
        s = t["inputSchema"]
        assert s["type"] == "object" and isinstance(s["properties"], dict)
        assert set(s.get("required", [])) <= set(s["properties"])
    json.dumps(mcp_tools.QC_TOOLS)


def test_role_sees_only_its_platform(db):
    r = _goi(db, "qc_tai_khoan", vai=VAI)
    assert [a["ma"] for a in r["tai_khoan"]] == ["1"]
    a = r["tai_khoan"][0]
    assert (a["tien_te"], a["loai_ket_qua"], a["gia_muc_tieu"]) == ("VND", "don", 50000)
    assert a["tran_ngay"] == 500000 and a["tran_ngay_viet"] == "500.000đ"
    assert [a["ma"] for a in _goi(db, "qc_tai_khoan", vai="tiktok-ads")["tai_khoan"]] == ["T1"]
    with pytest.raises(ValueError):
        _goi(db, "qc_doi_tuong", vai=VAI, tai_khoan="T1")
    with pytest.raises(ValueError):
        _goi(db, "qc_doi_tuong", vai=VAI, tai_khoan="9")  # tắt
    with pytest.raises(ValueError):
        _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="T1", doi_tuong="TN1", loai="tat", ly_do="x", dan_chung="y")
    with pytest.raises(ValueError):
        _goi(db, "qc_tai_khoan", vai="vai-la")


def test_objects_and_figures(db):
    r = _goi(db, "qc_doi_tuong", vai=VAI, tai_khoan="1")
    d = {o["ma"]: o for o in r["doi_tuong"]}
    assert d["N1"]["quan_ly"] is True and d["A1"]["cha"] == "N1" and d["N1"]["ngan_sach_ngay"] == 300000
    r = _goi(db, "qc_so_lieu", vai=VAI, tai_khoan="1", tu="2026-12-06", den="2026-12-07")
    assert len(r["dong"]) == 2 and r["tong"]["chi"] == 250000 and r["tong"]["ket_qua"] == 5
    assert r["tong"]["gia_moi_ket_qua"] == 50000
    assert r["dong"][0]["doi_tuong"] == "A1" and r["dong"][0]["ten"] == "Quảng cáo 1"
    r = _goi(db, "qc_so_lieu", vai=VAI, tai_khoan="1", tu="2026-11-01", den="2026-11-02")
    assert r["tong"]["gia_moi_ket_qua"] is None
    for tu, den in (("2026-12-07", "2026-12-06"), ("2026-11-01", "2026-12-07"), ("abc", "2026-12-07")):
        with pytest.raises(ValueError):
            _goi(db, "qc_so_lieu", vai=VAI, tai_khoan="1", tu=tu, den=den)


def test_propose_creates_row_only(db, meta_gia):
    r = _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach",
             gia_tri_moi=330000, ly_do="Ra đơn tốt", dan_chung="3 ngày")
    assert r["trang_thai"] == "moi" and r["ma"].startswith("QC-20261208-")
    assert r["loi_nhac"] == "Máy quảng cáo sẽ xét trong vài giây; xem lại bằng qc_trang_thai"
    assert db.execute("SELECT COUNT(*), MIN(trang_thai) FROM qc_de_nghi").fetchone() == (1, "moi")
    assert db.execute("SELECT COUNT(*) FROM qc_so_thao_tac").fetchone()[0] == 0
    assert meta_gia.lan_goi == []
    r2 = _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="1", doi_tuong="N1", loai="tat", ly_do="Lỗ", dan_chung="x")
    assert r2["ma"] != r["ma"]
    with pytest.raises(ValueError):
        _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=-5,
             ly_do="x", dan_chung="y")
    with pytest.raises(ValueError):
        _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="1", doi_tuong="TN1", loai="tat", ly_do="x", dan_chung="y")


def test_status_and_report(db):
    ma = _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="1", doi_tuong="N1", loai="tat", ly_do="Lỗ", dan_chung="x")["ma"]
    r = _goi(db, "qc_trang_thai", vai=VAI, ma=ma)
    assert r["ma"] == ma and r["trang_thai"] == "moi" and r["het_han"] and r["luc_tao"]
    assert {"ket_luan", "gia_tri_cu", "gia_tri_moi"} <= set(r)
    with pytest.raises(ValueError):
        _goi(db, "qc_trang_thai", vai="tiktok-ads", ma=ma)
    with pytest.raises(ValueError):
        _goi(db, "qc_trang_thai", vai=VAI, ma="QC-khong-co")
    r = _goi(db, "qc_trang_thai", vai=VAI)
    assert [d["ma"] for d in r["de_nghi"]] == [ma] and r["cap"] == 1 and r["tien_do"]["cap"] == 1
    b = _goi(db, "qc_bao_cao", ngay="2026-12-07")
    assert b["ngay"] == "2026-12-07" and b["theo_tien_te"]
    assert _goi(db, "qc_bao_cao")["ngay"] == "2026-12-08"
    with pytest.raises(ValueError):
        _goi(db, "qc_bao_cao", ngay="08/12")
    with pytest.raises(ValueError):
        _goi(db, "qc_khong_co", vai=VAI)


def test_tools_work_on_company_db_without_ad_tables(tmp_path: Path):
    """I5: sổ công ty chỉ do OfficeOperationsEngine tạo (chưa có bảng quảng cáo) vẫn gọi công cụ được."""
    ws = tmp_path / "bare"
    path = ws / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = sqlite3.connect(path)
    try:
        assert _goi(c, "qc_tai_khoan", vai=VAI) == {"tai_khoan": []}
        assert _goi(c, "qc_bao_cao")["theo_tien_te"] == []
        r = _goi(c, "qc_trang_thai", vai=VAI)
        assert r["de_nghi"] == [] and r["cap"] == 1
    finally:
        c.close()
        store.close()


def test_no_secret_in_any_tool_output(db):
    db.execute("UPDATE qc_ket_noi SET ghi_chu = ? WHERE id = 1", (TOKEN_MAU,))
    db.commit()
    ma = _goi(db, "qc_de_nghi", vai=VAI, tai_khoan="1", doi_tuong="N1", loai="tat", ly_do="Lỗ", dan_chung="x")["ma"]
    ket = [
        _goi(db, "qc_tai_khoan", vai=VAI), _goi(db, "qc_tai_khoan", vai="tiktok-ads"),
        _goi(db, "qc_doi_tuong", vai=VAI, tai_khoan="1"),
        _goi(db, "qc_so_lieu", vai=VAI, tai_khoan="1", tu="2026-12-01", den="2026-12-08"),
        _goi(db, "qc_trang_thai", vai=VAI), _goi(db, "qc_trang_thai", vai=VAI, ma=ma),
        _goi(db, "qc_bao_cao"),
    ]
    chuoi = json.dumps(ket + [mcp_tools.QC_TOOLS], ensure_ascii=False).lower()
    for cam in ("secrets", ".bin", TOKEN_MAU.lower(), "tep_khoa", "token"):
        assert cam not in chuoi
