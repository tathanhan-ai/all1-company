"""Câu sửa máy tự chêm, giờ trong lời máy, bước khởi tạo tự đánh dấu (docs/36 D4, D5, D6)."""
from __future__ import annotations

import datetime as dt
import json
import re

import pytest
from test_125_phan_lan import _tao, ops  # noqa: F401

from ai_office import buoc_khoi_tao, cong_cu_phieu, so_loi
from ai_office.ban_giao_ca import GIO_VN, gio_vn_nay
from ai_office.hang_viec import cau_danh_thuc
from ai_office.hooks import office_hook, truc_ban_hook

GIO_RE = re.compile(r"Giờ hiện tại: \d{4}-\d{2}-\d{2} \d{2}:\d{2}\.")


def _nop(ops, ma: str) -> None:
    ops.conn.execute("UPDATE office_tasks SET status = 'review', draft_output = 'Kết quả' WHERE task_code = ?", (ma,))
    ops.conn.commit()


# --- D4 ---


def test_may_khong_chem_diem_sua(ops) -> None:
    ma = _tao(ops, "Hồ sơ đối thủ")
    _nop(ops, ma)
    kq = ops.submit_peer_review(
        task_code=ma, yeu_cau=1, du_kien=1, thuong_hieu=2, dung_duoc_ngay=1, trong_quyen_han=2, three_fixes=["Dòng 4 thiếu nguồn giá"]
    )
    assert kq["three_fixes"] == ["Dòng 4 thiếu nguồn giá"]
    luu = ops.conn.execute("SELECT review_fixes_json FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0]
    assert json.loads(luu) == ["Dòng 4 thiếu nguồn giá"]


def test_nguoi_cham_khong_noi_thi_chi_neu_truc_bi_tru(ops) -> None:
    ma = _tao(ops, "Hồ sơ đối thủ")
    _nop(ops, ma)
    kq = ops.submit_peer_review(task_code=ma, yeu_cau=2, du_kien=2, thuong_hieu=1, dung_duoc_ngay=2, trong_quyen_han=0)
    assert [x.split(",")[0] for x in kq["three_fixes"]] == ["Trục bị trừ điểm: quyền hạn", "Trục bị trừ điểm: thương hiệu"]
    so_loi.ensure_schema(ops.conn)
    assert ops.conn.execute("SELECT count(*) FROM so_loi").fetchone()[0] == 0  # sổ lỗi lặp không nhận câu máy viết


def test_cham_truot_phai_noi_sua_gi(ops) -> None:
    ma = _tao(ops, "Hồ sơ đối thủ")
    _nop(ops, ma)
    nguoi_cham = ops.conn.execute("SELECT reviewer_slug FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0]
    diem = dict(yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=2, trong_quyen_han=2)
    kq = cong_cu_phieu.cham_cheo(ops, vai=nguoi_cham, ma=ma, **diem)
    assert not kq["ok"] and "diem_sua" in kq["loi"]
    kq = cong_cu_phieu.cham_cheo(ops, vai=nguoi_cham, ma=ma, **diem, diem_sua=["Dòng 2: sai giá, sửa thành giá trong sổ tay"])
    assert kq["ok"] and kq["dat"] is False


# --- D5 ---


@pytest.mark.parametrize("ly_do", ["giao_viec", "kiem_tin_khach", "lich_tu_chay"])
def test_moi_loi_danh_thuc_co_gio(ly_do: str) -> None:
    loi = {"id": 7, "vai": "content", "ma_phieu": "", "ly_do": ly_do, "noi_dung": "Làm việc này"}
    assert GIO_RE.search(cau_danh_thuc([loi], session_id="S"))


def test_lenh_web_va_cong_cu_phieu_co_gio_viet_nam(ops) -> None:
    assert GIO_RE.search(truc_ban_hook._kem_ma_phien("Lệnh", "S"))
    assert gio_vn_nay(dt.datetime(2026, 12, 24, 20, 30, tzinfo=dt.timezone.utc)) == "2026-12-25 03:30"
    nay = dt.datetime.now(GIO_VN)
    ma = _tao(ops, "Hồ sơ đối thủ")
    for gio in (
        office_hook._now_local_hm(),
        cong_cu_phieu.phieu_cua_toi(ops, vai="nghien-cuu")["gio_may_chu"],
        cong_cu_phieu.nhan_phieu(ops, vai="nghien-cuu", ma=ma)["gio_may_chu"],
    ):
        assert abs((dt.datetime.strptime(gio, "%Y-%m-%d %H:%M").replace(tzinfo=GIO_VN) - nay).total_seconds()) < 180


# --- D6 ---


def _buoc(ops) -> dict[int, str]:
    return {b["step_number"]: b["status"] for b in ops.get_onboarding_progress()}


def test_cong_ty_moi_khong_tu_xong_buoc_nao(ops, tmp_path) -> None:
    assert buoc_khoi_tao.tu_danh_dau(ops, tmp_path) == []
    _tao(ops, "Quét nỗi đau của khách")  # đội tự có việc chưa phải là chủ duyệt đội
    assert buoc_khoi_tao.tu_danh_dau(ops, tmp_path) == [] and set(_buoc(ops).values()) == {"pending"}


def test_chu_duyet_trong_chat_thi_buoc_tu_xong(ops, tmp_path) -> None:
    (tmp_path / "company.json").write_text("{}", encoding="utf-8")
    ma = _tao(ops, "Quét nỗi đau của khách", requires_ceo_approval=True)
    ops.conn.execute("UPDATE office_tasks SET status = 'awaiting_ceo' WHERE task_code = ?", (ma,))
    ops.apply_ceo_approval_to_task(ma, actor_name="Chủ", verdict="duyet")
    assert buoc_khoi_tao.tu_danh_dau(ops, tmp_path) == [1, 2, 3]
    b1 = ops.get_onboarding_progress()[0]
    assert b1["status"] == "done" and b1["evidence"].startswith("Máy ghi: chủ đã duyệt 1 phiếu")
    assert buoc_khoi_tao.tu_danh_dau(ops, tmp_path) == []


def test_chu_keo_ve_cho_thi_may_khong_keo_lai(ops, tmp_path) -> None:
    for i in range(6):
        ops.store.conn.execute(
            "INSERT INTO memories (external_id, department, category, subject_key, title, content, tags, norm_blob, valid_from, status, "
            "pinned, created_by, created_at, confidence_tier) VALUES (?, 'global', 'canonical_wiki', ?, 't', 'c', '', '', '2026-12-01', "
            "'active', 0, 'x', '2026-12-01', 'VERIFIED')",
            (f"M-{i}", f"wiki:trang-{i}"),
        )
    ops.conn.commit()
    assert buoc_khoi_tao.tu_danh_dau(ops, tmp_path) == [1, 2, 4]
    ops.update_onboarding_step(4, "pending", evidence="Chủ muốn soát lại")
    assert buoc_khoi_tao.tu_danh_dau(ops, tmp_path) == [] and _buoc(ops)[4] == "pending"
