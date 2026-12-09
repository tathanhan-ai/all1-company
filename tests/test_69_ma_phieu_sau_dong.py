"""Mã phiếu của đường mục tiêu 6 dòng: YYMMDD-NN, phiếu con = mã cha + chữ cái; mã T cũ vẫn dùng được."""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

MUC_TIEU = dict(
    muc_tieu="Ra 3 bài giới thiệu cà phê rang mộc",
    han="3 ngày",
    ngan_sach_vnd=0,
    rang_buoc="Đúng bộ nhận diện",
    xong_khi="Đạt >= 8/10 điểm chấm chéo",
    can_toi_duyet="Bài đăng cuối",
)


def _ops(tmp_path: Path) -> tuple[OfficeMemoryStore, OfficeOperationsEngine]:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    return store, OfficeOperationsEngine(store, roster_preset="modular_v5")


def test_sau_dong_sinh_ma_ngay(tmp_path: Path) -> None:
    store, ops = _ops(tmp_path)
    try:
        res = ops.submit_six_line_goal(**MUC_TIEU, preset_type="hierarchical_3tier")
        assert res["ok"]
        phieu = res["tasks_created"]
        assert phieu
        ma_phong_le = {p["task_code"] for p in phieu if p["ticket_type"] in ("phong", "le")}
        for p in phieu:
            ma = p["task_code"]
            assert not ma.startswith("T")
            if p["ticket_type"] in ("phong", "le"):
                assert re.fullmatch(r"\d{6}-\d{2}", ma), ma
            else:
                assert p["ticket_type"] == "con"
                assert re.fullmatch(r"(\d{6}-\d{2})[a-z]", ma), ma
                assert ma[:-1] in ma_phong_le
        assert any(p["ticket_type"] == "con" for p in phieu)
        assert len({p["task_code"] for p in phieu}) == len(phieu)
    finally:
        store.close()


def test_sau_dong_chuoi_cu_cung_ma_ngay(tmp_path: Path) -> None:
    store, ops = _ops(tmp_path)
    try:
        res = ops.submit_six_line_goal(**MUC_TIEU, preset_type="core_6_video_chain")
        ma = [p["task_code"] for p in res["tasks_created"]]
        assert len(ma) == 4 and all(re.fullmatch(r"\d{6}-\d{2}", m) for m in ma)
        # phiếu sau phụ thuộc đúng mã của phiếu trước, không còn mã T
        dep = {p["task_code"]: p.get("depends_on_code") for p in res["tasks_created"]}
        assert dep[ma[1]] == ma[0] and dep[ma[2]] == ma[1] and dep[ma[3]] == ma[2]
    finally:
        store.close()


def test_sau_dong_khong_trung_tep(tmp_path: Path) -> None:
    store, ops = _ops(tmp_path)
    try:
        hom_nay = dt.date.today().strftime("%y%m%d")
        (tmp_path / "tasks").mkdir(exist_ok=True)
        (tmp_path / "tasks" / f"{hom_nay}-01.md").write_text("# phiếu chưa sync\n", encoding="utf-8")
        res = ops.submit_six_line_goal(**MUC_TIEU, preset_type="hierarchical_3tier")
        ma_dau = res["tasks_created"][0]["task_code"]
        assert ma_dau == f"{hom_nay}-02"
        assert f"{hom_nay}-01" not in {p["task_code"] for p in res["tasks_created"]}
    finally:
        store.close()


def test_ma_T_cu_giu_nguyen(tmp_path: Path) -> None:
    store, ops = _ops(tmp_path)
    try:
        cu = ops.create_delegated_task(
            title="Việc cũ", assignee_slug="content", delegated_by="ceo", ticket_type="le", task_code="T12345-P1"
        )
        assert cu["task_code"] == "T12345-P1"
        def trang_thai() -> str:
            return str(store.conn.execute("SELECT status FROM office_tasks WHERE task_code = 'T12345-P1'").fetchone()[0])

        assert trang_thai() == "in_progress"
        ops.move_task_kanban_status("T12345-P1", target_column="pending")
        assert trang_thai() == "not_started"
        ops.move_task_kanban_status("T12345-P1", target_column="in_progress")
        assert trang_thai() == "in_progress"
    finally:
        store.close()
