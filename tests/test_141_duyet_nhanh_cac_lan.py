"""Đồng ý nhanh các làn ngay với CEO, không phải lên web (bản 5.3.88).

All1 24 và 25/12/2026: 22 lượt duyệt, cả 22 là Làn Vàng đã đạt chấm chéo, cả 22 phải bấm trên web."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from ai_office import lenh_chu as lc
from ai_office import phan_lan
from ai_office import so_cho_chu as so
from ai_office.bai_tuan import content_hash

from test_120_lenh_chu import CEO, _lo_bai, _nha, _ra_lenh, ops  # noqa: F401
from test_125_phan_lan import _cham, _tao
from test_126_so_cho_chu import MayChu, _dx, _so, _viec, _xem


def _muc(*loai: str, luc: dt.datetime | None = None) -> dict[int, dict]:
    t = (luc or dt.datetime.now(dt.timezone.utc)).isoformat()
    return {i: {"loai": x, "lan_do": int(x == "lan_do"), "da_doc": 1, "luc": t} for i, x in enumerate(loai, 1)}


# --- phiếu mang dấu "chờ chủ" của luật cũ ---------------------------------------------------------------------------------


@pytest.mark.parametrize("dau", [None, 0])
def test_dau_cho_chu_cua_luat_cu_xet_lai_khi_dat(ops, dau) -> None:  # noqa: F811
    ma = _tao(ops, "Dựng clip E6 cho tuần 3")
    ops.conn.execute("UPDATE office_tasks SET requires_ceo_approval = 1, chu_yeu_cau = ? WHERE task_code = ?", (dau, ma))
    kq = _cham(ops, ma)
    assert kq["status"] == "done" and not kq.get("decision_id")
    assert ops.conn.execute("SELECT requires_ceo_approval FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0] == 0


@pytest.mark.parametrize("sua", [
    "chu_yeu_cau = 1", "budget_vnd = 50000", "action_type = 'publish_live_production'", "requires_ops_handoff = 1",
    "title = 'Đăng bài khai trương lên Fanpage'",
])
def test_viec_that_su_can_chu_van_cho(ops, sua) -> None:  # noqa: F811
    ma = _tao(ops, "Dựng clip E6 cho tuần 3")
    ops.conn.execute(f"UPDATE office_tasks SET requires_ceo_approval = 1, {sua} WHERE task_code = ?", (ma,))
    assert _cham(ops, ma)["status"] == "awaiting_ceo"


def test_chu_muon_tu_duyet_tung_phieu_thi_giu(ops) -> None:  # noqa: F811
    ma = _tao(ops, "Dựng clip E6 cho tuần 3")
    ops.conn.execute("UPDATE office_tasks SET requires_ceo_approval = 1 WHERE task_code = ?", (ma,))
    phan_lan.dat_viec_noi_bo(ops.conn, phan_lan.CHU)
    assert _cham(ops, ma)["status"] == "awaiting_ceo"


# --- hiểu câu chủ nhắn -----------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("cau,mong", [
    ("duyệt 1, đừng duyệt 3", {1: "duyet", 3: "khoan"}),
    ("chưa duyệt 2", {2: "khoan"}),
    ("cái 2 không được", {2: "khoan"}),
    ("1 ok, 2 sửa", {1: "duyet", 2: "sua"}),
    ("1 ok 2 sửa 3 ok", {1: "duyet", 2: "sua", 3: "duyet"}),
    ("duyệt 1 bỏ 2", {1: "duyet", 2: "bac_bo"}),
    ("đăng 1, 2", {1: "duyet", 2: "duyet"}),
    ("đừng đăng 2", {2: "khoan"}),
    ("duyệt 2 bài đó", {}),  # đếm, không phải số thứ tự
])
def test_doc_so(cau, mong) -> None:
    assert so.doc_so(cau)[0] == mong


@pytest.mark.parametrize("cau,mong", [
    ("duyệt hết", {4}),
    ("duyệt hết, cả làn đỏ", {1, 4}),
    ("duyệt hết trừ làn đỏ", {4}),
    ("duyệt hết, không gồm làn đỏ", {4}),
    ("đồng ý hết các bài", {2, 3}),
    ("duyệt hết làn đỏ", {1}),
    ("duyệt hết, cả làn đỏ, cả bài đăng", {1, 2, 3, 4}),
    ("duyệt cả 4", {1, 2, 3, 4}),
    ("đồng ý cả hai bài", {2, 3}),
    ("duyệt cả 3", set()),  # đếm sai số dòng vừa đọc
    ("ok", set()),  # nhiều việc mà không nói việc nào
])
def test_duyet_nhieu_viec(cau, mong) -> None:
    assert so.so_duoc(cau, "duyet", _muc("lan_do", "bai", "bai", "de_xuat")) == mong


@pytest.mark.parametrize("cau,duoc", [
    ("ok", True), ("đồng ý nhé em", True), ("ừ", True), ("đăng đi em", True), ("duyệt", True),
    ("ok để anh xem đã", False), ("ok nhưng sửa lại chữ", False), ("được chưa?", False), ("chưa", False),
    ("không duyệt", False), ("thôi bỏ đi", False), ("không được", False),
])
def test_chi_mot_viec_thi_mot_cau_la_du(cau, duoc) -> None:
    assert (so.so_duoc(cau, "duyet", _muc("lan_do")) == {1}) is duoc


def test_ok_chi_tinh_khi_danh_sach_vua_doc() -> None:
    nay = dt.datetime.now(dt.timezone.utc)
    cu = _muc("lan_do", luc=nay - dt.timedelta(hours=5))
    assert so.so_duoc("ok", "duyet", cu, nay) == set() and so.so_duoc("duyệt 1", "duyet", cu, nay) == {1}


# --- duyệt thật qua công cụ của CEO ------------------------------------------------------------------------------------------


def test_bai_fanpage_duyet_bang_so_dung_ban_vua_doc(ops, _nha) -> None:  # noqa: F811
    from ai_office.bai_tuan import load_week

    root = Path(ops.office_root)
    ma = _lo_bai(root)
    tep = next((root / "campaigns").glob("tuan-*"))
    bam = content_hash(root, load_week(root, dt.date.fromisoformat(tep.name[5:]))[0])
    web = MayChu(viec=[_viec(f"bai:{ma}|{bam}", "Thứ Sáu, 8 giờ tối: Mẹo giặt áo len")])
    assert f"Bài Fanpage chờ đồng ý: Thứ Sáu, 8 giờ tối: Mẹo giặt áo len ({ma})" in _xem(ops, web)["danh_sach"]
    kq = _so(ops, _nha, web, "ok em", "duyet", [1])
    assert kq["ok"], kq
    (duong, than), = web.gui
    assert duong == f"/api/v5/chu/bai/{ma}" and than["hanh_dong"] == "dong_y" and than["ma_bam"] == bam

    cu = MayChu(viec=[_viec(f"bai:{ma}|ban-cu", "Thứ Sáu, 8 giờ tối: Mẹo giặt áo len")])
    _xem(ops, cu)
    kq = _so(ops, _nha, cu, "duyệt 1", "duyet", [1])
    assert not kq["ok"] and "đã đổi từ lúc đọc" in kq["loi"] and cu.gui == []


def _phieu_do(ops, ten: str, **sua) -> str:  # noqa: F811
    ma = _tao(ops, ten, action_type="spend_money")
    for cot, gia_tri in {"decision_id": f"RED-{ma}", "status": "awaiting_ceo", **sua}.items():
        ops.conn.execute(f"UPDATE office_tasks SET {cot} = ? WHERE task_code = ?", (gia_tri, ma))
    ops.conn.commit()
    return ma


def test_lan_do_co_tien_doc_du_so_thi_duyet_bang_so(ops, _nha) -> None:  # noqa: F811
    ma = _phieu_do(ops, "Chạy cảnh C02 đến C09, tối đa 222 tín dụng")
    tien = _phieu_do(ops, "Thuê người chụp ảnh sản phẩm", budget_vnd=500_000)
    web = MayChu(de_xuat=[_dx(f"RED-{ma}", "Chạy cảnh C02 đến C09, tối đa 222 tín dụng", "Làn Đỏ"), _dx(f"RED-{tien}", "Thuê người chụp ảnh sản phẩm", "Làn Đỏ")])
    ds = _xem(ops, web)["danh_sach"]
    assert "500.000" in ds.splitlines()[1]  # số tiền phải nằm trong dòng đọc cho chủ
    kq = _so(ops, _nha, web, "duyệt 1, 2", "duyet", [1, 2])
    assert kq["ok"] and "con_loi" not in kq, kq
    assert [t["decision_id"] for _d, t in web.gui] == [f"RED-{ma}", f"RED-{tien}"]


def test_phieu_chi_tien_khong_ghi_so_hay_doi_so_sau_khi_doc_thi_khong_duyet(ops, _nha) -> None:  # noqa: F811
    trong = _phieu_do(ops, "Mua gói giọng đọc")
    doi = _phieu_do(ops, "Thuê người chụp ảnh", budget_vnd=300_000)
    web = MayChu(de_xuat=[_dx(f"RED-{trong}", "Mua gói giọng đọc", "Làn Đỏ"), _dx(f"RED-{doi}", "Thuê người chụp ảnh", "Làn Đỏ")])
    _xem(ops, web)
    ops.conn.execute("UPDATE office_tasks SET budget_vnd = 900000 WHERE task_code = ?", (doi,))
    kq = _so(ops, _nha, web, "duyệt 1, 2", "duyet", [1, 2])
    assert not kq["ok"] and web.gui == []


def test_chuyen_tien_van_la_viec_cua_chu(ops, _nha) -> None:  # noqa: F811
    ma = _phieu_do(ops, "Chuyển khoản 500.000đ cho xưởng in", budget_vnd=500_000)
    web = MayChu(de_xuat=[_dx(f"RED-{ma}", "Chuyển khoản 500.000đ cho xưởng in", "Làn Đỏ")])
    _xem(ops, web)
    kq = _so(ops, _nha, web, "duyệt 1", "duyet", [1])
    assert not kq["ok"] and "chủ tự bấm" in kq["loi"] and web.gui == []


def test_viec_ket_va_de_xuat_ky_nang_xu_ly_trong_chat(ops, _nha) -> None:  # noqa: F811
    web = MayChu(viec=[_viec("can_chu:261225-07:2026-12-25", "Chọn mẫu bao bì (261225-07)", "Mẫu nào?"), _viec("ky_nang:SK-1", "Thêm bước soát giá")])
    ds = _xem(ops, web)["danh_sach"].splitlines()
    assert ds[1] == "2. Duyệt chỉnh kỹ năng: Thêm bước soát giá"
    assert _so(ops, _nha, web, "lấy mẫu số B, giấy kraft", "tra_loi", [1])["ok"]
    assert web.gui[0] == ("/api/v5/phieu/261225-07/binh-luan", {"noi_dung": "lấy mẫu số B, giấy kraft", "mo_lai": True})
    assert _so(ops, _nha, web, "duyệt 2", "duyet", [2])["ok"]
    assert web.gui[1][0] == "/api/v4/skills/proposals/SK-1/verdict" and web.gui[1][1]["action"] == "approve"


def test_ceo_trich_thieu_phan_chu_bao_khoan(ops, _nha) -> None:  # noqa: F811
    from test_120_lenh_chu import _ban_ghi, _ghi, _go

    web = MayChu(de_xuat=[_dx("DEC-261225-01", "Việc 1"), _dx("DEC-261225-02", "Việc 2")])
    _xem(ops, web)
    _ban_ghi(_nha, _go("duyệt hết, riêng 2 thì khoan"))
    ma = _ghi(ops, "duyệt hết")["ma_lenh"]
    lc.lam_theo_lenh(ops, {"ma_phien": CEO, "ma_lenh": ma, "loai": "duyet", "so": [1, 2]}, api=web)
    assert "DEC-261225-02" not in [t.get("decision_id") for _d, t in web.gui]


def test_phieu_moi_cho_duyet_thi_nhac_doc_lai_so(ops) -> None:  # noqa: F811
    nay = dt.datetime.now(dt.timezone.utc)
    so.trang(ops.conn, CEO, [so.Muc("de_xuat", "DEC-1", "Việc 1")], 1, nay - dt.timedelta(minutes=30))
    assert so.cau_nhac(ops.conn, CEO, nay) == ""
    _phieu_do(ops, "Mua gói giọng đọc", updated_at=nay.isoformat(timespec="seconds"))
    assert "1 phiếu chờ duyệt" in so.cau_nhac(ops.conn, CEO, nay)
