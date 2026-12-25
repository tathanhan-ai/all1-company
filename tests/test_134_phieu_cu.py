"""Gộp phiếu chờ chủ quá 48 giờ thành một dòng (docs/36 A8)."""
from __future__ import annotations

import datetime as dt

import pytest
from test_120_lenh_chu import CEO, _nha, _ra_lenh, ops  # noqa: F401
from test_126_so_cho_chu import MayChu, _dx, _viec

from ai_office import lenh_chu as lc
from ai_office import phan_lan, phieu_cu

DIEM = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=1)
MAI_KIA = dt.datetime.now(dt.timezone.utc) + dt.timedelta(days=3)


def _cho(ops, ten: str, **them) -> str:
    """Phiếu đã đạt chấm chéo, đang chờ chủ. Trả mã đề xuất."""
    ma = ops.create_delegated_task(title=ten, assignee_slug="content", delegated_by="ceo", requires_ceo_approval=True, **them)["task_code"]
    ops.conn.execute("UPDATE office_tasks SET status = 'review', draft_output = 'Kết quả' WHERE task_code = ?", (ma,))
    kq = ops.submit_peer_review(task_code=ma, three_fixes=[], **DIEM)
    assert kq["status"] == "awaiting_ceo", kq
    return str(kq["decision_id"])


def _ket(ops, ten: str, *, han: str = "24h", ly_do: str = "CHO_CHU: thiếu ảnh", **them) -> str:
    ma = ops.create_delegated_task(title=ten, assignee_slug="content", delegated_by="ceo", deadline_str=han, **them)["task_code"]
    ops.conn.execute("UPDATE office_tasks SET status = 'blocked', blocked_reason = ? WHERE task_code = ?", (ly_do, ma))
    ops.conn.commit()
    return ma


def _web(ops, *dx: tuple[str, str], ket: tuple[str, ...] = ()) -> MayChu:
    return MayChu(
        de_xuat=[_dx(ma, ten, "Làn Đỏ" if ma.startswith("RED") else "Làn Vàng") for ma, ten in dx],
        viec=[_viec(f"can_chu:{ma}:2026-12-20", f"Phiếu {ma}") for ma in ket],
    )


def _xem(ops, web, now=MAI_KIA):
    return lc.xem_viec_cho_chu(ops, {"ma_phien": CEO}, api=web, now=now)


@pytest.fixture
def ba(ops):
    return [(_cho(ops, t), t) for t in ("Bảng câu mở đầu tháng 12", "Kịch bản video giới thiệu", "Hồ sơ ba đối thủ")]


def test_ba_viec_noi_bo_cho_lau_thanh_mot_dong(ops, ba) -> None:
    do = _cho(ops, "Đăng bài khai trương lên Fanpage")
    assert do.startswith("RED-")
    web = _web(ops, *ba, (do, "Đăng bài khai trương"))
    kq = _xem(ops, web)
    assert kq["tong"] == 2
    dong = kq["danh_sach"].splitlines()
    assert dong[0].startswith("1. ⚠ Duyệt") and "Cho xong một lượt: 3 việc nội bộ" in dong[1] and "và 1 việc nữa" in dong[1]
    assert len(kq["trong_dong_gop"]["2"]) == 3 and "trong_dong_gop" in kq["cach_lam"]


def test_chu_dong_y_mot_cau_thi_duyet_tung_phieu(ops, _nha, ba) -> None:
    web = _web(ops, *ba)
    _xem(ops, web)
    ops.conn.execute("UPDATE so_cho_chu SET luc = ?", (dt.datetime.now(dt.timezone.utc).isoformat(),))
    ops.conn.execute("UPDATE peer_reviews SET created_at = '2026-12-01T00:00:00+00:00'")
    ma = _ra_lenh(ops, _nha, "cho xong 1 đi")
    ops.conn.execute("UPDATE office_tasks SET budget_vnd = 500000 WHERE decision_id = ?", (ba[2][0],))  # đổi sau khi đọc
    kq = lc.lam_theo_lenh(ops, {"ma_phien": CEO, "ma_lenh": ma, "loai": "duyet", "so": [1]}, api=web)
    assert kq["ok"], kq
    assert "Đã cho xong 2 việc nội bộ" in kq["ket_qua"] and ba[2][0] in kq["ket_qua"]
    assert [t["decision_id"] for d, t in web.gui if d == "/api/decisions/verdict"] == [ba[0][0], ba[1][0]]


def test_bo_dong_gop_thi_hoi_lai_viec_nao(ops, _nha, ba) -> None:
    web = _web(ops, *ba)
    _xem(ops, web)
    ops.conn.execute("UPDATE so_cho_chu SET luc = ?", (dt.datetime.now(dt.timezone.utc).isoformat(),))
    kq = lc.lam_theo_lenh(
        ops, {"ma_phien": CEO, "ma_lenh": _ra_lenh(ops, _nha, "bỏ 1"), "loai": "bac_bo", "so": [1]}, api=web
    )
    assert not kq["ok"] and "nêu tên việc" in kq["loi"] and not web.gui


def test_khong_gop_khi_moi_cho_hoac_chu_muon_duyet_tung_phieu(ops, ba) -> None:
    web = _web(ops, *ba)
    assert _xem(ops, web, now=dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=47))["tong"] == 3
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHU)
    assert _xem(ops, web)["tong"] == 3
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHAM_CHEO)
    assert _xem(ops, _web(ops, *ba[:2]))["tong"] == 2  # hai phiếu thì đọc từng phiếu
    assert _xem(ops, web)["tong"] == 1


def test_viec_ket_qua_han_thi_dong_mot_luot(ops, _nha) -> None:
    cu = _ket(ops, "Chụp lại ảnh nền tháng 12", han="2026-12-10 17:00")
    con_han = _ket(ops, "Chụp ảnh nền tháng 6", han="2099-06-10 17:00")
    khieu_nai = _ket(ops, "Trả lời khách", han="2026-12-10 17:00", ly_do="CHO_CHU: khiếu nại giao thiếu")
    thay = _ket(ops, "Bảng giá mẫu cho khách sỉ", han="khi nào tiện")
    moi = ops.create_delegated_task(title="Bảng giá mẫu cho khách sỉ (bản 2)", assignee_slug="content", delegated_by="ceo")["task_code"]
    ops.conn.execute("UPDATE office_tasks SET status = 'done' WHERE task_code = ?", (moi,))
    co_viec_sau = _ket(ops, "Soạn bảng hỏi khách", han="2026-12-10 17:00")
    ops.create_delegated_task(title="Tổng hợp bảng hỏi", assignee_slug="content", delegated_by="ceo", depends_on_code=co_viec_sau)
    ops.conn.execute("UPDATE office_tasks SET updated_at = '2026-12-05T00:00:00+00:00'")
    ops.conn.execute("UPDATE phieu_hoat_dong SET tao_luc = '2026-12-05T00:00:00+00:00'")
    ops.conn.commit()
    web = _web(ops, ket=(cu, con_han, khieu_nai, thay, co_viec_sau))
    nay = dt.datetime.now(dt.timezone.utc)
    kq = _xem(ops, web, now=nay)
    so, ten = next(iter(kq["trong_dong_gop"].items()))
    assert kq["tong"] == 4 and [t.rsplit("(", 1)[1][:-1] for t in ten] == [cu, thay]
    ma = _ra_lenh(ops, _nha, f"đóng {so}")
    kq = lc.lam_theo_lenh(ops, {"ma_phien": CEO, "ma_lenh": ma, "loai": "bac_bo", "so": [int(so)]}, api=web)
    assert kq["ok"] and "Đã đóng 2 việc cũ" in kq["ket_qua"]
    tt = dict(ops.conn.execute("SELECT task_code, status FROM office_tasks").fetchall())
    assert tt[cu] == tt[thay] == "cancelled" and tt[con_han] == tt[khieu_nai] == tt[co_viec_sau] == "blocked"


def test_ten_viec_bo_duoi_lan() -> None:
    assert phieu_cu._khoa_ten("Bảng giá mẫu (bản 2)") == phieu_cu._khoa_ten("Bảng giá mẫu - lần 3") == phieu_cu._khoa_ten("Bảng giá mẫu")
    assert phieu_cu._khoa_ten("Kịch bản tháng 1") != phieu_cu._khoa_ten("Kịch bản tháng 2")
