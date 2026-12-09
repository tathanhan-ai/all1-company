"""Task 13: thang tin cậy chung tôn trọng cấp chi tiền quảng cáo (`chi-tien-quang-cao`)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import cap
from ai_office.so_duyet import VN_TZ

VAI = "facebook-ads"
KN = cap.KY_NANG
NOW = datetime(2026, 12, 9, 9, 0, tzinfo=VN_TZ)
REPO = Path(__file__).resolve().parents[1]
SECRET = "chu-secret-0123456789abcdef"


@pytest.fixture()
def eng(tmp_path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "b.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    ops.enable_role(VAI)
    yield ops
    store.close()


def _dat(ops, ky_nang, cap_):
    ops._ensure_skill_trust_row(VAI, ky_nang, commit=True)
    ops.conn.execute(
        "UPDATE skill_trust_levels SET trust_level = ? WHERE agent_slug = ? AND skill_name = ?", (cap_, VAI, ky_nang)
    )
    ops.conn.commit()


def _lv(ops, ky_nang):
    return ops.conn.execute(
        "SELECT trust_level FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?", (VAI, ky_nang)
    ).fetchone()[0]


def _chung(ops):
    return ops.conn.execute("SELECT trust_level FROM trust_ladder WHERE agent_slug = ?", (VAI,)).fetchone()[0]


def _su_co(ops):
    if not ops.conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'qc_trang_thai'").fetchone():
        return []
    row = ops.conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (f"su_co:{VAI}",)).fetchone()
    return json.loads(row[0]) if row else []


def test_cap_chi_tien_khong_nang_cap_chung(eng):
    _dat(eng, "viet-bai", 2)
    _dat(eng, KN, 5)
    assert eng._recompute_role_trust_summary(VAI) == 2
    assert _chung(eng) == 2


def test_chi_co_ky_nang_chi_tien_thi_khong_doi_cap_chung(eng):
    truoc = _chung(eng)
    eng.conn.execute("DELETE FROM skill_trust_levels WHERE agent_slug = ?", (VAI,))
    _dat(eng, KN, 5)
    assert eng._recompute_role_trust_summary(VAI) is None
    assert _chung(eng) == truoc


@pytest.mark.parametrize("override", [False, True])
def test_promote_tu_choi_chi_tien(eng, override):
    _dat(eng, KN, 2)
    with pytest.raises(PermissionError, match="máy quảng cáo"):
        eng.promote_trust_level(VAI, target_level=4, skill_name=KN, ceo_override=override)
    assert _lv(eng, KN) == 2


def test_promote_ky_nang_khac_van_chay(eng):
    kq = eng.promote_trust_level(VAI, target_level=4, skill_name="viet-bai", ceo_override=True)
    assert kq["ok"] and _lv(eng, "viet-bai") == 4


def test_api_trust_promote_chi_tien_403(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    from ai_office.webapp.server import create_app

    app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False,
                     roster_preset="modular_v5", chu_secret=SECRET)
    with TestClient(app) as tc:
        h = {"X-VanPhong-Chu": SECRET}
        r = tc.post("/api/v4/trust/promote", headers=h,
                    json={"agent_slug": VAI, "target_level": 5, "ceo_override": True, "skill_name": KN})
        assert r.status_code == 403
        assert "máy quảng cáo" in r.json()["detail"]
        r2 = tc.post("/api/v4/trust/promote", headers=h,
                     json={"agent_slug": "ceo", "target_level": 4, "ceo_override": True, "skill_name": "viet-bai"})
        assert r2.status_code == 200 and r2.json()["ok"]


def test_luat_chung_co_muc_chi_tien_quang_cao():
    txt = (REPO / "templates" / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    assert "## Chi tiền quảng cáo" in txt
    muc = txt.split("## Chi tiền quảng cáo", 1)[1].split("\n## ", 1)[0]
    assert "máy quảng cáo" in muc and "Làn Đỏ" in muc and "không bao giờ tự nâng" in muc


# ---- cầu chì ghi sự cố đúng khuôn của máy quảng cáo ---------------------------------------

def test_cau_chi_theo_ky_nang_ghi_su_co(eng):
    _dat(eng, KN, 5)
    kq = eng.trigger_trust_incident(VAI, incident_summary="Tăng ngân sách sai", skill_name=KN)
    assert kq["new_level"] == 3 and _lv(eng, KN) == 3
    assert len(_su_co(eng)) == 1 and isinstance(_su_co(eng)[0], str)
    assert cap.tien_do(eng.conn, VAI, datetime.now(VN_TZ))["su_co_14_ngay"] == 1


def test_cau_chi_ca_vai_ghi_su_co_khi_ha_chi_tien(eng):
    _dat(eng, KN, 4)
    _dat(eng, "viet-bai", 4)
    eng.trigger_trust_incident(VAI, incident_summary="Sự cố cả vai")
    assert _lv(eng, KN) == 3 and _lv(eng, "viet-bai") == 3
    assert len(_su_co(eng)) == 1


def test_cau_chi_khong_ghi_su_co_khi_chi_tien_khong_bi_ha(eng):
    _dat(eng, KN, 2)
    _dat(eng, "viet-bai", 4)
    eng.trigger_trust_incident(VAI, incident_summary="Sự cố cả vai")
    assert _lv(eng, KN) == 2 and _su_co(eng) == []
    eng.trigger_trust_incident(VAI, incident_summary="Sự cố kỹ năng khác", skill_name="viet-bai")
    assert _su_co(eng) == []


def test_ghi_su_co_chi_ghi_moc_khong_ha_cap(eng):
    _dat(eng, KN, 5)
    cap.ghi_su_co(eng.conn, VAI, "thử", NOW)
    assert _lv(eng, KN) == 5 and _su_co(eng) == [NOW.isoformat(timespec="seconds")]


def test_ghi_su_co_tu_tao_bang():
    c = sqlite3.connect(":memory:")
    cap.ghi_su_co(c, VAI, "thử", NOW)
    kq = c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (f"su_co:{VAI}",)).fetchone()
    assert json.loads(kq[0]) == [NOW.isoformat(timespec="seconds")]


def test_cap_su_co_dung_chung_dinh_dang(eng):
    _dat(eng, KN, 5)
    assert cap.su_co(eng.conn, VAI, "lý do", NOW) == 3
    assert _su_co(eng) == [NOW.isoformat(timespec="seconds")]


# ---- đường canary không được đụng vào dòng chi tiền --------------------------------------

def test_canary_tick_khong_nang_chi_tien(eng):
    _dat(eng, KN, 3)
    eng.conn.execute(
        "UPDATE skill_trust_levels SET canary_target_level = 5, canary_remaining = 1 "
        "WHERE agent_slug = ? AND skill_name = ?", (VAI, KN))
    eng.conn.commit()
    eng._tick_skill_canary_pass(VAI, KN, "2026-12-09T09:00:00+07:00")
    assert _lv(eng, KN) == 3


def test_canary_cap_nhat_skill_khong_dung_dong_chi_tien(eng):
    from ai_office import skill_evolution

    _dat(eng, KN, 5)
    skill_evolution._activate_canary_for_skill_update(eng.conn, KN, "2026-12-09T09:00:00+07:00")
    assert _lv(eng, KN) == 5
    _dat(eng, "viet-bai", 5)
    skill_evolution._activate_canary_for_skill_update(eng.conn, "viet-bai", "2026-12-09T09:00:00+07:00")
    assert _lv(eng, "viet-bai") == 3
