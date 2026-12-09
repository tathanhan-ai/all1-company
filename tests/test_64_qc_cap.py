"""Cấp chi tiền của phòng quảng cáo (Task 5): Lv.1 khởi đầu, tự lên 2-3, chủ cho phép lên 4-5, sự cố hạ về 3."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import cap
from ai_office.quang_cao.so import ensure_schema
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record

VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=VN_TZ)


@pytest.fixture()
def conn(tmp_path: Path):
    db = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=db, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = sqlite3.connect(db)
    ensure_schema(c)
    ensure_so_duyet_schema(c)
    yield c
    c.close()
    store.close()


_dem = {"n": 0}


def _de_nghi(conn, *, duyet="dong_y", cha=None, vai=VAI):
    _dem["n"] += 1
    ma = f"DN-{_dem['n']:04d}"
    luc = (NOW - timedelta(days=60) + timedelta(minutes=_dem["n"])).isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO qc_de_nghi (ma, vai, ma_bam, trang_thai, cha, luc_tao) VALUES (?,?,?,?,?,?)",
        (ma, vai, "h-" + ma, "da_lam", cha, luc),
    )
    if duyet:
        record(conn, ma_bai=ma, ma_bam="h-" + ma, hanh_dong=duyet, now=NOW - timedelta(days=30))
    conn.commit()
    return ma


def _datcap(conn, level, ngay_truoc=0):
    conn.execute("DELETE FROM skill_trust_levels WHERE agent_slug=? AND skill_name=?", (VAI, cap.KY_NANG))
    conn.execute(
        "INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?,?,?,?)",
        (VAI, cap.KY_NANG, level, (NOW - timedelta(days=ngay_truoc)).isoformat(timespec="seconds")),
    )
    conn.commit()


def test_starts_at_1_even_if_role_is_5(conn) -> None:
    conn.execute(
        "INSERT INTO trust_ladder (agent_slug, display_name, department, block_name, trust_level, updated_at) "
        "VALUES (?, 'FB', 'ads', 'ads', 5, ?) "
        "ON CONFLICT(agent_slug) DO UPDATE SET trust_level=5",
        (VAI, NOW.isoformat()),
    )
    conn.commit()
    assert cap.cap_hien_tai(conn, VAI) == 1
    cap.khoi_tao(conn, VAI, NOW)
    assert cap.cap_hien_tai(conn, VAI) == 1
    _datcap(conn, 3)
    cap.khoi_tao(conn, VAI, NOW)  # không ghi đè
    assert cap.cap_hien_tai(conn, VAI) == 3


def test_auto_promote_to_2_and_3(conn) -> None:
    for _ in range(4):
        _de_nghi(conn)
    assert cap.tu_len_cap(conn, VAI, NOW) is None
    _de_nghi(conn)
    assert cap.tu_len_cap(conn, VAI, NOW) == 2
    assert cap.cap_hien_tai(conn, VAI) == 2
    assert cap.tu_len_cap(conn, VAI, NOW) is None  # chưa đủ 10
    for _ in range(5):
        _de_nghi(conn)
    assert cap.tu_len_cap(conn, VAI, NOW) == 3
    for _ in range(30):
        _de_nghi(conn)
    assert cap.tu_len_cap(conn, VAI, NOW) is None
    assert cap.cap_hien_tai(conn, VAI) == 3


def test_lv3_needs_last_three_in_a_row(conn) -> None:
    _datcap(conn, 2)
    for _ in range(10):
        _de_nghi(conn)
    _de_nghi(conn, duyet="bo")
    assert cap.tien_do(conn, VAI, NOW)["chuoi"] == 0
    assert cap.tu_len_cap(conn, VAI, NOW) is None
    for _ in range(3):
        _de_nghi(conn)
    assert cap.tien_do(conn, VAI, NOW)["chuoi"] == 3
    assert cap.tu_len_cap(conn, VAI, NOW) == 3


def test_edited_does_not_count(conn) -> None:
    for _ in range(4):
        _de_nghi(conn)
    goc = _de_nghi(conn)
    _de_nghi(conn, cha=goc)  # bản "sửa số" của đề nghị gốc
    td = cap.tien_do(conn, VAI, NOW)
    assert td["duyet_khong_sua"] == 4  # gốc có con nên không đếm; con có cha nên không đếm
    assert cap.tu_len_cap(conn, VAI, NOW) is None


def test_other_role_not_counted(conn) -> None:
    for _ in range(6):
        _de_nghi(conn, vai="tiktok-ads")
    assert cap.tien_do(conn, VAI, NOW)["duyet_khong_sua"] == 0


def test_lv4_needs_owner_row(conn) -> None:
    _datcap(conn, 3, ngay_truoc=20)
    for _ in range(20):
        _de_nghi(conn)
    td = cap.tien_do(conn, VAI, NOW)
    assert td["du_dieu_kien_len"] == 4 and td["can_chu_cho_phep"] is True
    r = cap.len_cap_co_chu(conn, VAI, 4, NOW)
    assert r["ok"] is False and r["ly_do"]
    assert cap.cap_hien_tai(conn, VAI) == 3
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW)
    assert cap.len_cap_co_chu(conn, VAI, 4, NOW) == {"ok": True, "cap": 4}
    assert cap.cap_hien_tai(conn, VAI) == 4


def test_lv4_owner_row_not_enough_without_progress(conn) -> None:
    _datcap(conn, 3)
    for _ in range(5):
        _de_nghi(conn)
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW)
    assert cap.len_cap_co_chu(conn, VAI, 4, NOW)["ok"] is False


def test_lv5_needs_28_days_at_lv4(conn) -> None:
    _datcap(conn, 4, ngay_truoc=27)
    assert cap.tien_do(conn, VAI, NOW)["du_dieu_kien_len"] is None
    _datcap(conn, 4, ngay_truoc=28)
    td = cap.tien_do(conn, VAI, NOW)
    assert td["ngay_o_cap"] == 28 and td["du_dieu_kien_len"] == 5
    record(conn, ma_bai=f"QC-CAP-{VAI}-5", ma_bam="cap", hanh_dong="dong_y", now=NOW)
    assert cap.len_cap_co_chu(conn, VAI, 5, NOW) == {"ok": True, "cap": 5}


def test_incident_drops_to_3(conn) -> None:
    _datcap(conn, 5, ngay_truoc=40)
    for _ in range(25):
        _de_nghi(conn)
    assert cap.su_co(conn, VAI, "tăng nhầm gấp đôi ngân sách", NOW) == 3
    assert cap.cap_hien_tai(conn, VAI) == 3
    row = conn.execute(
        "SELECT total_demotions, last_demotion_reason FROM skill_trust_levels WHERE agent_slug=? AND skill_name=?",
        (VAI, cap.KY_NANG),
    ).fetchone()
    assert row == (1, "tăng nhầm gấp đôi ngân sách")
    td = cap.tien_do(conn, VAI, NOW)
    assert td["su_co_14_ngay"] == 1 and td["du_dieu_kien_len"] is None
    assert cap.tien_do(conn, VAI, NOW + timedelta(days=15))["su_co_14_ngay"] == 0
    # sự cố ở Lv.2 không hạ thêm
    _datcap(conn, 2)
    assert cap.su_co(conn, VAI, "lỗi nhỏ", NOW) == 2


def _vai_du_dieu_kien_lv4(conn):
    _datcap(conn, 3, ngay_truoc=20)
    for _ in range(20):
        _de_nghi(conn)


def test_stale_owner_approval_after_incident_is_refused(conn) -> None:
    _vai_du_dieu_kien_lv4(conn)
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW - timedelta(days=30))
    cap.su_co(conn, VAI, "nhầm", NOW - timedelta(days=20))
    _datcap(conn, 3, ngay_truoc=20)
    r = cap.len_cap_co_chu(conn, VAI, 4, NOW)
    assert r["ok"] is False and "lại" in r["ly_do"]
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW - timedelta(days=1))
    assert cap.len_cap_co_chu(conn, VAI, 4, NOW) == {"ok": True, "cap": 4}


def test_owner_consent_older_than_7_days_is_ignored(conn) -> None:
    """I4: lời cho phép lên cấp quá 7 ngày thì không dùng nữa."""
    _vai_du_dieu_kien_lv4(conn)
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW - timedelta(days=8))
    r = cap.len_cap_co_chu(conn, VAI, 4, NOW)
    assert r["ok"] is False and "7 ngày" in r["ly_do"]
    assert cap.cap_hien_tai(conn, VAI) == 3
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW - timedelta(days=6))
    assert cap.len_cap_co_chu(conn, VAI, 4, NOW) == {"ok": True, "cap": 4}


def test_approval_for_5_does_not_allow_4(conn) -> None:
    _vai_du_dieu_kien_lv4(conn)
    record(conn, ma_bai=f"QC-CAP-{VAI}-5", ma_bam="cap", hanh_dong="dong_y", now=NOW)
    assert cap.len_cap_co_chu(conn, VAI, 4, NOW)["ok"] is False


@pytest.mark.parametrize("gia_tri", ["{hỏng", '{"a": 1}', '["không-phải-giờ"]', ""])
def test_corrupt_incident_fails_closed(conn, gia_tri) -> None:
    _vai_du_dieu_kien_lv4(conn)
    conn.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?)", (f"su_co:{VAI}", gia_tri))
    conn.commit()
    td = cap.tien_do(conn, VAI, NOW)
    assert td["su_co_14_ngay"] >= 1 and td["du_dieu_kien_len"] is None
    record(conn, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", now=NOW - timedelta(days=1))
    assert cap.len_cap_co_chu(conn, VAI, 4, NOW)["ok"] is False
