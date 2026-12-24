"""EXP và lên cấp từ phiếu đã chấm (docs/22, 2026-12-07).

all1: Nghiên cứu xong 5 phiếu được chấm 9/10 mà thang tin cậy vẫn Lv.1, chuỗi 0: điểm chấm nằm trong phiếu
(`diem_cham_cheo`) và không bao giờ cộng vào `trust_ladder`.
"""

from __future__ import annotations

from pathlib import Path

import pytest

from ai_office import phan_lan
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.trust_exp import automatic_level, experience_by_role, level_progress


def _ticket(ops: OfficeOperationsEngine, code: str, who: str, score: int | None, status: str = "done") -> None:
    """Phiếu đã chấm, tạo bằng bảng (bảng là nguồn duy nhất; sync không đọc `tasks/*.md` vào bảng nữa)."""
    ops.create_delegated_task(
        title=f"Phiếu {code}", assignee_slug=who, delegated_by="ceo", task_code=code, ticket_type="le",
        reviewer_slug="leader",
    )
    ops.conn.execute(
        "UPDATE office_tasks SET status = ?, review_score = ? WHERE task_code = ?", (status, score, code)
    )
    ops.conn.commit()


@pytest.fixture()
def ops(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    engine = OfficeOperationsEngine(store, roster_preset="modular_v5")
    yield engine
    store.close()


def test_progress_toward_each_level() -> None:
    p = level_progress(1, exp=2, chuoi=2, ngay=0)
    assert (p["toi"], p["nhan"], p["du_dieu_kien"], p["chu_duyet"]) == (2, "2/3 EXP", False, False)
    assert p["ty_le"] == pytest.approx(0.667, abs=0.001)
    p = level_progress(2, exp=7, chuoi=1, ngay=0)
    assert p["nhan"] == "6/6 EXP · liền 1/3" and not p["du_dieu_kien"]  # the run of passes holds it back
    assert p["ty_le"] == pytest.approx(0.333, abs=0.001)
    p = level_progress(3, exp=20, chuoi=10, ngay=0)
    assert p["du_dieu_kien"] and p["chu_duyet"] and p["toi"] == 4
    assert level_progress(4, exp=0, chuoi=0, ngay=3)["nhan"] == "3/14 ngày sạch"
    top = level_progress(5, exp=9, chuoi=9, ngay=30)
    assert top["toi"] is None and top["ty_le"] == 1.0


def test_only_lv2_and_lv3_come_on_their_own() -> None:
    assert automatic_level(1, exp=2, chuoi=2, ngay=0) == 1
    assert automatic_level(1, exp=3, chuoi=0, ngay=0) == 2
    assert automatic_level(1, exp=6, chuoi=3, ngay=0) == 3
    assert automatic_level(1, exp=40, chuoi=40, ngay=40) == 3  # Lv.4 and Lv.5 wait for the owner
    assert automatic_level(4, exp=0, chuoi=0, ngay=0) == 4  # never down


def test_experience_counts_passes_and_the_latest_run(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    for code, score in [("261206-01", 9), ("261206-02", 7), ("261207-01", 9), ("261207-02", 10)]:
        _ticket(ops, code, "nghien-cuu", score)
    _ticket(ops, "261207-03", "nghien-cuu", None, status="in_progress")  # not graded yet
    _ticket(ops, "261207-04", "content", 8)
    ops.sync_markdown_task_tickets()
    exp = experience_by_role(ops.conn)
    assert exp["nghien-cuu"] == {"exp": 3, "chuoi": 2, "da_cham": 4}
    assert exp["content"] == {"exp": 1, "chuoi": 1, "da_cham": 1}


def test_ticket_sync_levels_roles_up_and_the_roster_shows_progress(tmp_path: Path, ops: OfficeOperationsEngine) -> None:
    for i, score in enumerate([9, 9, 10], start=1):
        _ticket(ops, f"261207-0{i}", "nghien-cuu", score)
    _ticket(ops, "261207-09", "content", 9)
    ops.sync_markdown_task_tickets()

    roster = {r["agent_slug"]: r for r in ops.get_trust_roster()}
    assert roster["nghien-cuu"]["trust_level"] == 2  # 3 EXP: Lv.2 on its own
    assert roster["nghien-cuu"]["len_cap"]["toi"] == 3
    assert roster["nghien-cuu"]["len_cap"]["nhan"] == "3/6 EXP · liền 3/3"
    assert roster["content"]["trust_level"] == 1
    assert roster["content"]["len_cap"]["nhan"] == "1/3 EXP"

    for i in range(4, 7):
        _ticket(ops, f"261208-0{i}", "nghien-cuu", 9)
    ops.sync_markdown_task_tickets()
    assert {r["agent_slug"]: r for r in ops.get_trust_roster()}["nghien-cuu"]["trust_level"] == 3
    assert ops.apply_experience_level_ups() == []  # idempotent

    for i in range(10, 14):
        _ticket(ops, f"261209-{i}", "nghien-cuu", 9)
    ops.sync_markdown_task_tickets()
    # Việc nội bộ không chờ chủ (mặc định): lên cấp không bớt được gì nên web không mời chủ bấm.
    assert not {r["agent_slug"]: r for r in ops.get_trust_roster()}["nghien-cuu"]["len_cap"]["chu_duyet"]
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHU)
    row = {r["agent_slug"]: r for r in ops.get_trust_roster()}["nghien-cuu"]
    assert row["trust_level"] == 3  # 10 in a row: eligible, the owner decides
    assert row["eligible_promotion_to"] == 4
    assert row["len_cap"]["du_dieu_kien"] and row["len_cap"]["chu_duyet"]
