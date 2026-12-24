"""Việc nội bộ đạt chấm chéo là xong, Làn Đỏ vẫn chờ chủ (docs/36 mục 3: A3, A6)."""
from __future__ import annotations

import sqlite3

import pytest

from ai_office import cong_cu_phieu, phan_lan
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import RED_LANE_HARD_CAPPED_ACTIONS, OfficeOperationsEngine


@pytest.fixture
def ops(tmp_path):
    store = OfficeMemoryStore(db_path=tmp_path / "kho.db", office_root=tmp_path, enable_neural=False)
    may = OfficeOperationsEngine(store, roster_preset="modular_v5")
    for vai in ("sale-cskh", "san-pham-dao-tao"):
        may.conn.execute("UPDATE office_roster SET active = 1 WHERE slug = ?", (vai,))
    may.conn.commit()
    yield may
    store.close()


def _tao(ops, ten, vai="nghien-cuu", **them):
    return ops.create_delegated_task(title=ten, assignee_slug=vai, delegated_by="ceo", **them)["task_code"]


def _cham(ops, ma, diem=(2, 2, 2, 2, 1)):
    ops.conn.execute("UPDATE office_tasks SET status = 'review', draft_output = 'Kết quả' WHERE task_code = ?", (ma,))
    ten = ("yeu_cau", "du_kien", "thuong_hieu", "dung_duoc_ngay", "trong_quyen_han")
    return ops.submit_peer_review(task_code=ma, three_fixes=[], **dict(zip(ten, diem)))


def _tt(ops, ma):
    return ops.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0]


# --- xếp làn theo tên phiếu -----------------------------------------------------------------------------------------

NOI_BO = [
    "Nạp trang Thương hiệu", "Đề xuất danh sách nơi quét công khai để chủ duyệt", "Hồ sơ đối thủ của sàn A",
    "Quét nỗi đau của người mua đồ dùng tại nhà", "Bộ ảnh 16 mã hàng và gắn ảnh vào mẫu tin nhanh",
    "Cập nhật 3 điều chủ vừa chốt vào trang Bộ nhận diện", "Chép hồ sơ hiện tại của 5 trang Facebook",
    "Gom ứng viên cho trang Bằng chứng từ tin nhắn", "Chạy thử: soạn câu trả lời cho khách, chưa gửi",
    "Đổi phí ship thành miễn ship ở mọi chỗ trong sổ tay", "Gom câu nhân viên đang trả lời", "Viết bài đăng tuần 52",
    "Soát bài đăng trước khi hẹn giờ", "Hướng dẫn đăng nhập kênh", "Bảng báo giá mẫu cho khách sỉ",
    "Kế hoạch chạy quảng cáo tháng 1", "Kiểm tra chuỗi tin đang bật", "Lịch đăng tuần sau",
]
LAN_DO = {
    "Đăng bài khai trương lên Fanpage": "publish_live_production",
    "Sửa ảnh bìa rồi đăng": "publish_live_production",
    "Gói bàn giao: sửa địa chỉ 5 trang, gỡ bài sai giá": "publish_live_production",
    "Bật chuỗi tin nhắc khách trên 5 trang": "publish_live_production",
    "Gửi khách bảng giá mới": "publish_live_production",
    "Tăng ngân sách chiến dịch Tết": "change_ads_budget",
    "Giảm giá 10% cho đơn cuối tuần": "refund_or_discount",
    "Báo giá 10 cái 125.000đ cho khách mua lại": "refund_or_discount",
    "Xoá dữ liệu khách năm cũ": "delete_data_or_change_bank",
}


@pytest.mark.parametrize("ten", NOI_BO)
def test_ten_noi_bo(ten):
    assert phan_lan.lan_do_theo_ten(ten) is None


@pytest.mark.parametrize("ten,loai", LAN_DO.items())
def test_ten_lan_do(ten, loai):
    assert phan_lan.lan_do_theo_ten(ten) == loai


def test_viec_da_co_cua_rieng_khong_xep_lai():
    assert phan_lan.lan_do_theo_ten("Hẹn giờ đăng 3 bài", vai="dang-bai") is None
    assert phan_lan.lan_do_theo_ten("Nhắn khách đang chờ", skill="tra-loi-khach-all1") is None


def test_mot_bo_lan_do():
    assert RED_LANE_HARD_CAPPED_ACTIONS is phan_lan.LAN_DO and len(phan_lan.LAN_DO) == 8


# --- cổng duyệt -----------------------------------------------------------------------------------------------------


def test_viec_noi_bo_dat_cham_cheo_la_xong(ops):
    ma = _tao(ops, "Hồ sơ đối thủ")
    kq = _cham(ops, ma)
    assert kq["status"] == "done" and _tt(ops, ma) == "done"


@pytest.mark.parametrize("them", [
    {"action_type": "publish_live_production"}, {"budget_vnd": 50_000}, {"requires_ceo_approval": True},
    {"requires_ops_handoff": True},
])
def test_viec_can_chu_van_cho(ops, them):
    ma = _tao(ops, "Hồ sơ đối thủ", **them)
    assert _cham(ops, ma)["status"] == "awaiting_ceo"


def test_goi_ban_giao_khong_hoi_chu_lan_hai(ops):
    ma = _tao(ops, "Gói cho người vận hành", requires_ops_handoff=True, skill_name="ban-giao-all1")
    assert _cham(ops, ma)["status"] == "awaiting_ops"


def test_ghi_nhan_viec_thuong_ma_dua_ra_ngoai(ops):
    ma = _tao(ops, "Đăng bài khai trương lên Fanpage", vai="social")
    r = ops.conn.execute("SELECT action_type, requires_ceo_approval FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    assert tuple(r) == ("publish_live_production", 1)
    kq = _cham(ops, ma)
    assert kq["status"] == "awaiting_ceo" and kq["decision_id"].startswith("RED-")


def test_chu_chon_duyet_tung_phieu(ops):
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHU)
    assert _cham(ops, _tao(ops, "Hồ sơ đối thủ"))["status"] == "awaiting_ceo"
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHAM_CHEO)
    assert _cham(ops, _tao(ops, "Hồ sơ đối thủ khác"))["status"] == "done"
    with pytest.raises(ValueError):
        phan_lan.dat_viec_noi_bo(ops.conn, "tuỳ")


def test_vua_co_su_co_thi_chu_duyet_toi_khi_dat_lai_ba_phieu(ops):
    def can():
        return ops.evaluate_review_gate("content", skill_name="bai-dang-mang-xa-hoi")["requires_ceo_approval"]

    assert can() is False
    ops.trigger_trust_incident("content", incident_summary="Sai giá tới khách", skill_name="bai-dang-mang-xa-hoi")
    assert can() is True and ops.evaluate_review_gate("content", skill_name="kich-ban-video-ngan")["requires_ceo_approval"] is False
    ops.conn.execute("UPDATE skill_trust_levels SET consecutive_pass_streak = 3 WHERE skill_name = 'bai-dang-mang-xa-hoi'")
    assert can() is False


def test_vai_co_trong_doi_ma_chua_co_dong_tin_cay_thi_khong_phai_vai_la(ops):
    ops.conn.execute("DELETE FROM trust_ladder WHERE agent_slug = 'sale-cskh'")
    assert ops.evaluate_review_gate("sale-cskh")["requires_ceo_approval"] is False


def test_vai_khong_co_trong_doi_thi_luon_cho_chu(ops):
    assert ops.evaluate_review_gate("vai-la", skill_name="gi-do")["requires_ceo_approval"] is True


def test_kho_cu_khong_co_bang_cai_dat():
    assert phan_lan.viec_noi_bo_cho_ai(sqlite3.connect(":memory:")) == phan_lan.CHAM_CHEO


# --- phiếu sau ------------------------------------------------------------------------------------------------------


def test_phieu_sau_mo_khi_phieu_truoc_dat_cham_cheo(ops):
    truoc = _tao(ops, "Danh sách nơi quét", requires_ceo_approval=True)
    sau = _tao(ops, "Quét nỗi đau", depends_on_code=truoc)
    assert _tt(ops, sau) == "not_started"
    _cham(ops, truoc)
    assert _tt(ops, truoc) == "awaiting_ceo" and _tt(ops, sau) == "in_progress"
    row = ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (sau,)).fetchone()
    assert cong_cu_phieu._chan_boi(ops, row) is None


def test_phieu_truoc_la_lan_do_thi_phieu_sau_doi_chu(ops):
    truoc = _tao(ops, "Bảng giá mới", action_type="refund_or_discount")
    sau = _tao(ops, "Cập nhật mẫu tin", depends_on_code=truoc)
    _cham(ops, truoc)
    assert _tt(ops, sau) == "not_started"
    row = ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (sau,)).fetchone()
    assert cong_cu_phieu._chan_boi(ops, row) == truoc
    ops.apply_ceo_approval_to_task(truoc, verdict="DUYỆT")
    assert _tt(ops, sau) == "in_progress"
