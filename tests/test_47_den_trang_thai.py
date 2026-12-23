"""Đèn trạng thái ba màu cho chủ shop (fanpage giai đoạn 1a, Task 3)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office import den_trang_thai, so_duyet
from ai_office.bai_tuan import VN_TZ, content_hash, load_week
from ai_office.den_trang_thai import tinh_den
from ai_office.so_duyet import record, set_paused

TUAN = "2026-12-14"  # Thứ Hai thật
NOW = datetime(2026, 12, 15, 9, 0, tzinfo=VN_TZ)  # Thứ Ba

NGUOI_CAI = {"ten": "Hoàng", "dien_thoai": "0901 234 567", "xung_ho": "anh"}


def _bai(ma, gio, chu_thich="Chào buổi sáng cả nhà."):
    return {
        "ma_bai": ma,
        "gio_dang": gio,
        "loai": "doi-thuong",
        "mau": "xanh",
        "vi_sao": "Chuyện thường ngày",
        "chu_thich": chu_thich,
        "tep": [],
    }


B19 = _bai("T1214-01", "2026-12-17T19:00:00+07:00", "Bài mười chín giờ.")
B20 = _bai("T1214-02", "2026-12-17T20:00:00+07:00", "Bài hai mươi giờ.")


def _ws(tmp_path: Path, posts, nguoi_cai=NGUOI_CAI) -> Path:
    ws = tmp_path / "ws"
    d = ws / "campaigns" / f"tuan-{TUAN}"
    d.mkdir(parents=True)
    (d / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")
    if nguoi_cai is not None:
        (ws / "company.json").write_text(json.dumps({"nguoi_cai_dat": nguoi_cai}, ensure_ascii=False), encoding="utf-8")
    return ws


def _canh_bao(ws: Path, het_han: str):
    (ws / ".memory").mkdir(exist_ok=True)
    (ws / ".memory" / "canh-bao-facebook.json").write_text(
        json.dumps({"luc": "2026-12-15T08:00:00+07:00", "het_han": het_han, "ly_do": "checkpoint"}), encoding="utf-8"
    )


@pytest.fixture()
def conn():
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    return c


@pytest.fixture()
def may(monkeypatch):
    """Điều khiển trạng thái máy: may(online=True) hoặc may(online=False, giay=...)."""
    trang = {"online": True, "seconds_since_seen": 5}
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: dict(trang))

    def dat(online=True, giay=5):
        trang["online"] = online
        trang["seconds_since_seen"] = giay

    return dat


def _dong_y(conn, ws, ma):
    for b in load_week(ws, datetime(2026, 12, 14).date()):
        if b.ma_bai == ma:
            record(conn, ma_bai=ma, ma_bam=content_hash(ws, b), hanh_dong="dong_y", now=NOW)


# ---------- bốn trường hợp của brief ----------


def test_do_khi_tam_dung(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    set_paused(conn, True, "anh/chị tạm dừng")
    d = tinh_den(conn, ws, NOW)
    assert (d["mau"], d["cau"]) == ("do", "Đang tạm dừng đăng bài · anh/chị tạm dừng")
    assert d["viec"] == {"nhan": "Chạy lại đăng bài", "the": "chay-lai"}
    assert d["goi"] == {"ten": "Hoàng", "dien_thoai": "0901 234 567"}


def test_do_khi_may_van_phong_mat_nhip_tim_qua_30_phut(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    may(online=False, giay=1801)
    d = tinh_den(conn, ws, NOW)
    assert d["mau"] == "do"
    assert d["cau"] == "Đang tạm dừng đăng bài · máy văn phòng đang gặp sự cố, anh Hoàng đã được báo"
    assert d["viec"] is None
    assert d["goi"] == {"ten": "Hoàng", "dien_thoai": "0901 234 567"}


def test_may_offline_chua_den_30_phut_chua_do(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    may(online=False, giay=1200)
    assert tinh_den(conn, ws, NOW)["mau"] == "vang"


def test_vang_hai_bai_cho(conn, tmp_path, may):
    ws = _ws(tmp_path, [B20, B19])
    d = tinh_den(conn, ws, NOW)
    assert d["mau"] == "vang"
    assert d["cau"] == "Cần anh/chị: 2 bài chờ đồng ý trước Thứ Năm, 7 giờ tối"
    assert d["viec"] == {"nhan": "Xem 2 bài", "the": "tuan-nay"}
    assert d["goi"] is None


def test_xanh_bai_tiep_theo(conn, tmp_path, may):
    ws = _ws(tmp_path, [B20])
    _dong_y(conn, ws, "T1214-02")
    d = tinh_den(conn, ws, NOW)
    assert (d["mau"], d["cau"]) == ("xanh", "Mọi thứ ổn. Bài tiếp theo: Thứ Năm, 8 giờ tối")
    assert d["viec"] is None and d["goi"] is None


def test_xanh_khong_co_bai(conn, tmp_path, may):
    ws = _ws(tmp_path, [])
    d = tinh_den(conn, ws, NOW)
    assert (d["mau"], d["cau"]) == ("xanh", "Mọi thứ ổn.")


def test_xanh_bo_qua_bai_da_bo_va_bai_da_qua_gio(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19, B20, _bai("T1214-00", "2026-12-14T08:00:00+07:00", "Bài cũ.")])
    _dong_y(conn, ws, "T1214-00")
    _dong_y(conn, ws, "T1214-02")
    for b in load_week(ws, datetime(2026, 12, 14).date()):
        if b.ma_bai == "T1214-01":
            record(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="bo", now=NOW)
    d = tinh_den(conn, ws, NOW)
    assert d["cau"] == "Mọi thứ ổn. Bài tiếp theo: Thứ Năm, 8 giờ tối"


# ---------- cảnh báo Facebook ----------


def test_do_khi_facebook_canh_bao_con_han(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    _canh_bao(ws, "2026-12-16T09:00:00+07:00")
    d = tinh_den(conn, ws, NOW)
    assert d["mau"] == "do"
    assert d["cau"] == "Đang tạm dừng đăng bài · Facebook đang yêu cầu kiểm tra tài khoản, anh Hoàng đã được báo"
    assert d["viec"] is None and d["goi"]["ten"] == "Hoàng"


def test_canh_bao_facebook_het_han_roi_xuong_buoc_sau(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    _canh_bao(ws, "2026-12-15T08:59:00+07:00")
    assert tinh_den(conn, ws, NOW)["mau"] == "vang"


def test_canh_bao_facebook_hong_file_coi_la_con_han(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    (ws / ".memory").mkdir()
    (ws / ".memory" / "canh-bao-facebook.json").write_text("{không phải json", encoding="utf-8")
    assert tinh_den(conn, ws, NOW)["mau"] == "do"


def test_canh_bao_facebook_ngay_sai_coi_la_con_han(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    _canh_bao(ws, "mai")
    assert tinh_den(conn, ws, NOW)["mau"] == "do"


# ---------- người cài đặt ----------


def test_khong_co_nguoi_cai_dat(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19], nguoi_cai=None)
    may(online=False, giay=4000)
    d = tinh_den(conn, ws, NOW)
    assert d["cau"] == "Đang tạm dừng đăng bài · máy văn phòng đang gặp sự cố, người cài đặt đã được báo"
    assert d["goi"] is None
    _canh_bao(ws, "2026-12-16T09:00:00+07:00")
    may()
    d = tinh_den(conn, ws, NOW)
    assert d["cau"].endswith("Facebook đang yêu cầu kiểm tra tài khoản, người cài đặt đã được báo")


def test_company_json_hong_khong_gay_loi(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19], nguoi_cai=None)
    (ws / "company.json").write_text("{hỏng", encoding="utf-8")
    may(online=False, giay=4000)
    d = tinh_den(conn, ws, NOW)
    assert d["mau"] == "do" and d["goi"] is None


def test_xung_ho_chi(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19], nguoi_cai={"ten": "Lan", "dien_thoai": "0912", "xung_ho": "chị"})
    may(online=False, giay=4000)
    assert "chị Lan đã được báo" in tinh_den(conn, ws, NOW)["cau"]


# ---------- thứ tự ----------


def test_tam_dung_thang_moi_thu(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    _canh_bao(ws, "2026-12-16T09:00:00+07:00")
    may(online=False, giay=None)
    set_paused(conn, True, "đi vắng")
    d = tinh_den(conn, ws, NOW)
    assert d["cau"] == "Đang tạm dừng đăng bài · đi vắng"
    assert d["viec"]["the"] == "chay-lai"


def test_facebook_thang_may_hong(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    _canh_bao(ws, "2026-12-16T09:00:00+07:00")
    may(online=False, giay=4000)
    assert "Facebook" in tinh_den(conn, ws, NOW)["cau"]


def test_may_hong_thang_bai_cho(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    may(online=False, giay=4000)
    assert "máy văn phòng" in tinh_den(conn, ws, NOW)["cau"]


def test_cong_ty_vua_tao_thi_moi_vao_ca_chu_khong_bao_su_co(conn, tmp_path, may):
    ws = _ws(tmp_path, [B19])
    may(online=False, giay=None)
    den = tinh_den(conn, ws, NOW)
    assert den["mau"] == "vang" and "/truc-ban" in den["cau"] and den["goi"] is None and "sự cố" not in den["cau"]


# ---------- API ----------


def test_api_den(tmp_path, monkeypatch, may):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    from ai_office.webapp.server import create_app

    ws = _ws(tmp_path, [B20, B19])
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as tc:
        data = tc.get("/api/v5/chu/den").json()
    assert data["mau"] == "vang"
    assert data["cau"] == "Cần anh/chị: 2 bài chờ đồng ý trước Thứ Năm, 7 giờ tối"
    assert data["viec"] == {"nhan": "Xem 2 bài", "the": "tuan-nay"}


# ---------- Chủ nhật: trang chỉ sang tuần sau từ 17:00, bài Chủ nhật tối vẫn được đếm ----------

B_CN = _bai("T1214-06", "2026-12-20T20:00:00+07:00", "Bài hậu trường Chủ nhật.")
B_T2 = _bai("T1221-01", "2026-12-21T11:30:00+07:00", "Bài thứ Hai tuần sau.")


def _ws_hai_lo(tmp_path: Path) -> Path:
    ws = _ws(tmp_path, [B_CN])
    d = ws / "campaigns" / "tuan-2026-12-21"
    d.mkdir(parents=True)
    (d / "lo-bai.json").write_text(json.dumps({"bai": [B_T2]}, ensure_ascii=False), encoding="utf-8")
    return ws


def test_chu_nhat_0h30_chua_sang_tuan_sau(conn, tmp_path, may):
    from ai_office.bai_tuan import tuan_mac_dinh

    ws = _ws_hai_lo(tmp_path)
    luc = datetime(2026, 12, 20, 0, 30, tzinfo=VN_TZ)
    assert tuan_mac_dinh(ws, luc).isoformat() == "2026-12-14"
    # Lô tuần sau đã có: bài tuần sau cũng chờ duyệt ngay (10/12/2026), tiêu đề trang vẫn là tuần này.
    assert [b.ma_bai for b in so_duyet.bai_cho(conn, ws, luc)] == ["T1214-06", "T1221-01"]
    den = tinh_den(conn, ws, luc)
    assert den["mau"] == "vang" and den["cau"] == "Cần anh/chị: 2 bài chờ đồng ý trước Chủ nhật, 8 giờ tối"


def test_chu_nhat_17h30_sang_tuan_sau_ma_van_dem_bai_20h(conn, tmp_path, may):
    from ai_office.bai_tuan import tuan_mac_dinh

    ws = _ws_hai_lo(tmp_path)
    luc = datetime(2026, 12, 20, 17, 30, tzinfo=VN_TZ)
    assert tuan_mac_dinh(ws, luc).isoformat() == "2026-12-21"
    assert [b.ma_bai for b in so_duyet.bai_cho(conn, ws, luc)] == ["T1214-06", "T1221-01"]
    den = tinh_den(conn, ws, luc)
    assert den["cau"] == "Cần anh/chị: 2 bài chờ đồng ý trước Chủ nhật, 8 giờ tối"
    # Chủ đồng ý bài 20:00: bài tiếp theo vẫn là bài Chủ nhật tối.
    for b in load_week(ws, datetime(2026, 12, 14).date()):
        record(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="dong_y", now=luc)
    for b in load_week(ws, datetime(2026, 12, 21).date()):
        record(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="dong_y", now=luc)
    assert tinh_den(conn, ws, luc)["cau"] == "Mọi thứ ổn. Bài tiếp theo: Chủ nhật, 8 giờ tối"


def test_chu_nhat_17h30_chua_co_lo_tuan_sau_thi_van_tuan_nay(conn, tmp_path, may):
    from ai_office.bai_tuan import tuan_mac_dinh

    ws = _ws(tmp_path, [B_CN])
    luc = datetime(2026, 12, 20, 17, 30, tzinfo=VN_TZ)
    assert tuan_mac_dinh(ws, luc).isoformat() == "2026-12-14"
    assert tuan_mac_dinh(ws, luc.date()).isoformat() == "2026-12-14"  # chỉ có ngày: coi là đầu ngày
    assert [b.ma_bai for b in so_duyet.bai_cho(conn, ws, luc)] == ["T1214-06"]


def test_giua_tuan_co_lo_tuan_sau_thi_bai_tuan_sau_cung_cho_duyet(conn, tmp_path, may):
    """10/12/2026: bài CEO lên lịch sớm cho tuần sau phải bật lên chờ duyệt ngay, không đợi Chủ nhật 17:00."""
    from ai_office.bai_tuan import cac_tuan_hien, tuan_mac_dinh

    ws = _ws_hai_lo(tmp_path)
    luc = datetime(2026, 12, 17, 18, 0, tzinfo=VN_TZ)  # thứ Năm
    assert tuan_mac_dinh(ws, luc).isoformat() == "2026-12-14"
    assert [t.isoformat() for t in cac_tuan_hien(ws, luc)] == ["2026-12-14", "2026-12-21"]
    assert [b.ma_bai for b in so_duyet.bai_cho(conn, ws, luc)] == ["T1214-06", "T1221-01"]
