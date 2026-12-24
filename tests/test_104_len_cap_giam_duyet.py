"""12/12/2026: web báo 10/10 đủ điều kiện mà vai không lên được Lv.4, và lên cấp cũng không bớt duyệt.

Ba chỗ hỏng: nút đếm chuỗi khác thanh tiến độ; cổng duyệt xét cấp từng kỹ năng mà kỹ năng đứng yên ở Lv.1; "ngày sạch"
không bao giờ được đếm nên Lv.5 không với tới. Kèm: văn phòng mới chỉ hiện CEO, vai khác hiện khi được gọi việc.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ai_office import phan_lan
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

VAI, KY = "nghien-cuu", "quet-noi-dau"


@pytest.fixture()
def ops(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    engine = OfficeOperationsEngine(store, roster_preset="modular_v5")
    yield engine
    store.close()


def _phieu_cu(ops, so: int, diem: int = 9) -> None:
    """Phiếu đã chấm theo đường tệp phiếu: có điểm, nhưng `trust_ladder` không đếm."""
    for i in range(so):
        ma = f"2612{i:02d}-01"
        ops.create_delegated_task(title=ma, assignee_slug=VAI, delegated_by="ceo", task_code=ma, ticket_type="le",
                                  reviewer_slug="leader")
        ops.conn.execute("UPDATE office_tasks SET status = 'done', review_score = ? WHERE task_code = ?", (diem, ma))
    ops.conn.commit()


def _ky_nang(ops, ten: str, **cot) -> None:
    ops._ensure_skill_trust_row(VAI, ten)
    for k, v in cot.items():
        ops.conn.execute(f"UPDATE skill_trust_levels SET {k} = ? WHERE agent_slug = ? AND skill_name = ?", (v, VAI, ten))
    ops.conn.commit()


@pytest.fixture(autouse=True)
def _chu_duyet_tung_phieu(request):
    """Lên cấp chỉ bớt duyệt khi công ty chọn duyệt từng phiếu (mặc định từ 24/12/2026: việc nội bộ không chờ chủ)."""
    if "ops" in request.fixturenames:
        phan_lan.dat_viec_noi_bo(request.getfixturevalue("ops").conn, phan_lan.CHU)


def test_mac_dinh_khong_moi_chu_len_cap(ops) -> None:
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHAM_CHEO)
    _phieu_cu(ops, 10)
    assert not _vai(ops)["len_cap"]["chu_duyet"] and not _can_duyet(ops)


def _cap(ops, ten: str) -> int:
    return ops.conn.execute(
        "SELECT trust_level FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?", (VAI, ten)).fetchone()[0]


def _vai(ops) -> dict:
    return {r["agent_slug"]: r for r in ops.get_trust_roster()}[VAI]


def _can_duyet(ops, ten: str = KY, **kw) -> bool:
    return ops.evaluate_review_gate(VAI, skill_name=ten, **kw)["requires_ceo_approval"]


def test_web_bao_du_dieu_kien_thi_nut_len_duoc_va_bot_duyet(ops) -> None:
    _phieu_cu(ops, 10)
    _ky_nang(ops, KY, consecutive_pass_streak=5, total_done_tasks=5)
    _ky_nang(ops, "ho-so-doi-thu", consecutive_pass_streak=2, total_done_tasks=2)
    ops.sync_markdown_task_tickets()
    v = _vai(ops)
    assert v["trust_level"] == 3 and v["len_cap"]["du_dieu_kien"] and v["consecutive_pass_streak"] < 10
    assert v["ky_nang_vung"] == [KY]
    assert all(_can_duyet(ops) for _ in range(5))  # Lv.3: vẫn duyệt hết

    kq = ops.promote_trust_level(VAI, target_level=4)
    assert kq["ok"] and kq["ky_nang_len_theo"] == [KY]
    assert [_can_duyet(ops) for _ in range(10)].count(True) == 2  # duyệt mẫu 1/5
    assert _can_duyet(ops, "ho-so-doi-thu")  # kỹ năng chưa vững vẫn duyệt hết
    assert all(_can_duyet(ops, action_type="spend_money") for _ in range(6))  # Làn Đỏ không đổi

    _ky_nang(ops, "ho-so-doi-thu", consecutive_pass_streak=3)  # vững rồi thì tự theo cấp của vai
    ops.sync_markdown_task_tickets()
    assert _cap(ops, "ho-so-doi-thu") == 4


def test_chua_du_thi_khong_len_va_khong_nhay_coc(ops) -> None:
    _phieu_cu(ops, 6)
    ops.sync_markdown_task_tickets()
    kq = ops.promote_trust_level(VAI, target_level=4)
    assert not kq["ok"] and "6/10" in kq["error"]
    assert not ops.promote_trust_level(VAI, target_level=5)["ok"]


def test_ngay_sach_duoc_dem_va_len_lv5(ops) -> None:
    _phieu_cu(ops, 10)
    _ky_nang(ops, KY, consecutive_pass_streak=9, total_done_tasks=9)
    ops.sync_markdown_task_tickets()
    ops.promote_trust_level(VAI, target_level=4)
    assert not ops.promote_trust_level(VAI, target_level=5)["ok"]
    cu = (datetime.now(timezone.utc) - timedelta(days=14, hours=1)).isoformat()
    ops.conn.execute("UPDATE trust_ladder SET len_cap_luc = ? WHERE agent_slug = ?", (cu, VAI))
    ops.sync_markdown_task_tickets()
    v = _vai(ops)
    assert v["clean_days_streak"] == 14 and v["len_cap"]["du_dieu_kien"] and v["eligible_promotion_to"] == 5
    assert ops.promote_trust_level(VAI, target_level=5)["ok"] and _cap(ops, KY) == 5
    assert not any(_can_duyet(ops) for _ in range(6)) and _can_duyet(ops, action_type="publish_live_production")


def test_su_co_ha_cap_va_ky_nang_khong_tu_len_lai(ops) -> None:
    _phieu_cu(ops, 10)
    _ky_nang(ops, KY, consecutive_pass_streak=9, total_done_tasks=9)
    ops.sync_markdown_task_tickets()
    ops.promote_trust_level(VAI, target_level=4)
    ops.trigger_trust_incident(VAI, incident_summary="Sai giá", skill_name=KY)
    assert _cap(ops, KY) == 3 and _vai(ops)["trust_level"] >= 3
    _ky_nang(ops, KY, consecutive_pass_streak=5)
    ops.conn.execute("UPDATE trust_ladder SET trust_level = 4 WHERE agent_slug = ?", (VAI,))
    ops.sync_markdown_task_tickets()
    assert _cap(ops, KY) == 3  # chủ phải bấm cho lên lại
    ops.trigger_trust_incident(VAI, incident_summary="Sai giá lần nữa")
    assert ops.conn.execute("SELECT trust_level, len_cap_luc FROM trust_ladder WHERE agent_slug = ?", (VAI,)).fetchone()[:] == (3, None)


def test_tong_cap_vai_khong_tut_vi_ky_nang_con_thap(ops) -> None:
    ops.conn.execute("UPDATE trust_ladder SET trust_level = 3 WHERE agent_slug = ?", (VAI,))
    _ky_nang(ops, KY, trust_level=1)
    assert ops._recompute_role_trust_summary(VAI) == 3


# ---- văn phòng mới chỉ hiện CEO ---------------------------------------------------


def _da_goi(ops) -> set[str]:
    return {r["slug"] for r in ops.get_roster(active_only=True) if r["da_goi"]}


def test_van_phong_moi_chi_hien_ceo_roi_hien_vai_duoc_goi(ops) -> None:
    assert _da_goi(ops) == {"ceo"} and len(ops.get_roster(active_only=True)) == 6
    ops.enable_role("san-xuat")
    assert "san-xuat" not in _da_goi(ops)  # bật lúc dựng đội chưa phải là gọi việc
    ops.create_delegated_task(title="Quét", assignee_slug=VAI, delegated_by="ceo", ticket_type="le", reviewer_slug="leader")
    assert _da_goi(ops) == {"ceo", "leader", VAI}
    ops.danh_dau_da_goi("san-xuat")
    assert "san-xuat" in _da_goi(ops)


def test_cong_ty_cu_van_hien_du_doi(tmp_path: Path) -> None:
    db = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=db, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.close()
    c = sqlite3.connect(db)
    for t in ("trg_roster_da_goi_them", "trg_roster_da_goi_doi"):
        c.execute(f"DROP TRIGGER {t}")
    c.execute("ALTER TABLE office_roster DROP COLUMN da_goi")
    c.execute("ALTER TABLE trust_ladder DROP COLUMN len_cap_luc")
    c.commit()
    c.close()
    store = OfficeMemoryStore(db_path=db, office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    assert len(_da_goi(ops)) == 6
    store.close()
