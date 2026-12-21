"""21/12/2026 (đợt 1, ngang Ads Agent): quyền theo nhân sự, Bảo vệ Nâng cao, chạy thử, việc mở rộng, đọc qua máy."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import bao_ve, cap, de_nghi, doc_qua_may, luat, mcp_tools, quyen, so, thuc_hien
from ai_office.quang_cao.nen_tang import meta_sua
from ai_office.quang_cao.nen_tang.chung import DoiTuong, LoiNenTang
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record

VAI = "facebook-ads"
NOW = datetime(2026, 12, 21, 9, 0, tzinfo=VN_TZ)


@pytest.fixture()
def db(tmp_path: Path):
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat, trang_id) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1, '777')")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('11', '1', 'nhom', 'Nhóm 1', 'ACTIVE', 300000, 5000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, NULL)")
    c.commit()
    yield c
    c.close()
    store.close()


def _datcap(conn, level):
    conn.execute("DELETE FROM skill_trust_levels WHERE agent_slug=? AND skill_name=?", (VAI, cap.KY_NANG))
    conn.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?,?,?,?)",
                 (VAI, cap.KY_NANG, level, NOW.isoformat(timespec="seconds")))
    conn.commit()


def _viec(conn, loai, cau_hinh, doi_tuong="11"):
    return de_nghi.tao_viec(conn, vai=VAI, tai_khoan="1", doi_tuong=doi_tuong, loai=loai, cau_hinh=cau_hinh,
                            ly_do="thử", dan_chung="số", now=NOW)


def _quyet(conn, ma, cap_=3, chu=False):
    return luat.quyet(conn, de_nghi.doc(conn, ma), cap_, NOW, chu_da_duyet=chu)


class _Meta:
    """Máy khách giả: chỉ cần đọc lại đối tượng; các hàm meta_sua/meta_tao được thay trong từng bài."""

    def __init__(self, loi: LoiNenTang | None = None) -> None:
        self.loi = loi

    def mot_doi_tuong(self, ma: str) -> DoiTuong:
        if self.loi is not None:
            raise self.loi
        return DoiTuong(ma, "1", "nhom", None, "Nhóm 1", "ACTIVE", 300000, 5000)


# ---------------------------------------------------------------- quyền


def test_quyen_mac_dinh_giu_cach_cu_dat_roi_thi_dung_danh_sach(db):
    assert quyen.quyen_cua(db, VAI, "1") == quyen.MAC_DINH  # công ty đang chạy không bị đổi sau nâng cấp
    assert quyen.dat_quyen(db, VAI, "1", ["bat_tat"], NOW) == ["xem", "bat_tat"]  # có quyền nào cũng kèm xem
    assert not quyen.co_quyen(db, VAI, "1", "sua")
    with pytest.raises(ValueError, match="Quyền không có"):
        quyen.dat_quyen(db, VAI, "1", ["bay"], NOW)


def test_khong_co_quyen_thi_luat_tu_choi(db):
    ma = _viec(db, "xoa", {})["ma"]
    # Mặc định không có quyền "xoa": luật từ chối, kể cả khi chủ đã duyệt thẻ.
    assert _quyet(db, ma, cap_=5).ket_qua == "tu_choi"
    kl = _quyet(db, ma, cap_=5, chu=True)
    assert kl.ket_qua == "tu_choi" and "chưa giao quyền" in kl.ly_do
    quyen.dat_quyen(db, VAI, "1", ["xem", "xoa"], NOW)
    assert _quyet(db, ma, cap_=5).ket_qua == "hoi_chu"  # có quyền vẫn luôn hỏi chủ
    assert _quyet(db, ma, cap_=5, chu=True).ket_qua == "tu_lam"


def test_cong_cu_doc_can_quyen_xem(db):
    quyen.dat_quyen(db, VAI, "1", [], NOW)
    with pytest.raises(ValueError, match="quyền xem"):
        mcp_tools.dispatch_qc_tool(db, "qc_doi_tuong", {"vai": VAI, "tai_khoan": "1"}, NOW)


# ---------------------------------------------------------------- bảo vệ Nâng cao


def test_tran_gia_thau_chan_ca_khi_chu_duyet(db):
    db.execute("UPDATE qc_tran SET tran_gia_thau = 8000 WHERE tien_te = 'VND'")
    db.commit()
    dn = de_nghi.tao(db, vai=VAI, tai_khoan="1", doi_tuong="11", loai="gia_thau", gia_tri_moi=9000,
                     ly_do="x", dan_chung="y", now=NOW)
    kl = _quyet(db, dn["ma"], cap_=5, chu=True)
    assert kl.ket_qua == "tu_choi" and "trần giá thầu" in kl.ly_do


def test_nghi_ngau_nhien_giua_hai_lan_ghi(db):
    db.execute("UPDATE qc_tran SET nghi_min = 20, nghi_max = 40 WHERE tien_te = 'VND'")
    bao_ve.sau_khi_ghi(db, "1", NOW)
    db.commit()
    assert bao_ve.dang_nghi(db, "1", NOW + timedelta(seconds=19))
    assert not bao_ve.dang_nghi(db, "1", NOW + timedelta(seconds=41))
    db.execute("UPDATE qc_tran SET nghi_min = 0, nghi_max = 999 WHERE tien_te = 'VND'")
    assert bao_ve.khoang_nghi(db, "1") == (0, 120)  # trần 120 giây như Ads Agent


def test_dang_nghi_thi_de_nghi_cho_vong_sau(db, monkeypatch):
    _datcap(db, 3)
    ma = _viec(db, "sua", {"thay": {"name": "Nhóm mới"}})["ma"]
    db.execute("UPDATE qc_tran SET nghi_min = 30, nghi_max = 30 WHERE tien_te = 'VND'")
    bao_ve.sau_khi_ghi(db, "1", NOW - timedelta(seconds=5))
    db.commit()
    goi: list = []
    monkeypatch.setattr(meta_sua, "sua_truong", lambda *a, **k: goi.append(a))
    de_nghi.xu_ly_moi(db, lambda tk: _Meta(), NOW)
    assert goi == [] and db.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0] == "moi"
    de_nghi.xu_ly_moi(db, lambda tk: _Meta(), NOW + timedelta(seconds=60))
    assert len(goi) == 1


def test_chay_thu_khong_gui_gi(db, monkeypatch):
    _datcap(db, 3)
    bao_ve.dat_chay_thu(db, True)
    ma = _viec(db, "sua", {"thay": {"name": "Nhóm mới"}})["ma"]
    goi: list = []
    monkeypatch.setattr(meta_sua, "sua_truong", lambda *a, **k: goi.append(a))
    de_nghi.xu_ly_moi(db, lambda tk: _Meta(), NOW)
    assert goi == []
    assert db.execute("SELECT trang_thai, ket_luan FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone() == (
        "chay_thu", thuc_hien.KL_CHAY_THU)


# ---------------------------------------------------------------- việc mở rộng


def test_kiem_viec(db):
    with pytest.raises(ValueError, match="ngan_sach, gia_thau"):
        _viec(db, "sua", {"thay": {"daily_budget": 900000}})  # tiền không được lách qua việc sửa
    with pytest.raises(ValueError, match="Tuỳ chọn nhân bản lạ"):
        _viec(db, "sao_chep", {"sau": {"so_ban": 3}})
    with pytest.raises(ValueError, match="cần mã đối tượng"):
        _viec(db, "xoa", {}, doi_tuong=None)
    db.execute("UPDATE qc_tai_khoan SET trang_id = NULL")
    with pytest.raises(ValueError, match="chưa chọn Trang"):
        _viec(db, "doi_noi_dung", {"noi_dung": {"welcome_message": {"text": "Chào"}}})


def test_cap_tu_lam_va_viec_luon_hoi_chu(db):
    sua = _viec(db, "sua", {"thay": {"name": "Nhóm A"}})["ma"]
    assert _quyet(db, sua, cap_=1).ket_qua == "hoi_chu"
    assert _quyet(db, sua, cap_=3).ket_qua == "tu_lam"
    nham = _viec(db, "doi_nham", {"nham": {"age_min": 25}})["ma"]
    assert _quyet(db, nham, cap_=5).ket_qua == "hoi_chu"
    assert "đổi đối tượng" in de_nghi.mo_ta(db, nham)
    assert "không hoàn tác" in de_nghi.mo_ta(db, _viec(db, "xoa", {})["ma"])


def test_viec_y_het_khong_gui_lai(db):
    _viec(db, "sua", {"thay": {"name": "Nhóm A"}})
    with pytest.raises(ValueError, match="y hệt"):
        _viec(db, "sua", {"thay": {"name": "Nhóm A"}})


def test_chu_duyet_xoa_thi_lam_va_ghi_so(db, monkeypatch):
    quyen.dat_quyen(db, VAI, "1", ["xem", "xoa"], NOW)
    ma = _viec(db, "xoa", {})["ma"]
    de_nghi.xu_ly_moi(db, lambda tk: _Meta(), NOW)
    assert db.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0] == "cho_chu"
    bam = db.execute("SELECT ma_bam FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]
    record(db, ma_bai=ma, ma_bam=bam, hanh_dong="dong_y", nguon="web", now=NOW)
    xoa: list = []
    monkeypatch.setattr(meta_sua, "xoa", lambda m, ma_dt: xoa.append(ma_dt))
    de_nghi.xu_ly_duyet(db, lambda tk: _Meta(), NOW + timedelta(seconds=30))
    assert xoa == ["11"]
    assert db.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0] == "da_lam"
    assert db.execute("SELECT trang_thai FROM qc_doi_tuong WHERE ma = '11'").fetchone()[0] == "KHONG_CON"
    assert db.execute("SELECT loai, trang_thai FROM qc_so_thao_tac WHERE de_nghi = ?", (ma,)).fetchone() == ("xoa", "xong")


def test_khong_ro_ket_qua_thi_khong_gui_lai(db, monkeypatch):
    _datcap(db, 3)
    quyen.dat_quyen(db, VAI, "1", ["xem", "sao_chep"], NOW)  # mặc định chưa có quyền nhân bản
    ma = _viec(db, "sao_chep", {"sau": {"deep": True}})["ma"]
    lan: list = []

    def sao(*a, **k):
        lan.append(1)
        raise LoiNenTang("mang", "mất mạng")

    monkeypatch.setattr(meta_sua, "sao_chep", sao)
    de_nghi.xu_ly_moi(db, lambda tk: _Meta(), NOW)
    de_nghi.xu_ly_moi(db, lambda tk: _Meta(), NOW + timedelta(minutes=10))
    thuc_hien.thuc_hien(db, _Meta(), ma, nguon="tu_lam", now=NOW + timedelta(minutes=11))
    assert lan == [1]
    assert db.execute("SELECT trang_thai FROM qc_so_thao_tac WHERE de_nghi = ?", (ma,)).fetchone()[0] == "khong_ro"
    thuc_hien.doi_soat(db, lambda tk: _Meta(), NOW + timedelta(hours=1))  # đối soát không tự kết luận việc mở rộng
    assert db.execute("SELECT trang_thai FROM qc_so_thao_tac WHERE de_nghi = ?", (ma,)).fetchone()[0] == "khong_ro"


# ---------------------------------------------------------------- đọc qua máy


def test_doc_qua_may(db, monkeypatch):
    from ai_office.quang_cao.nen_tang import meta_doc

    monkeypatch.setattr(meta_doc, "tra_cuu", lambda m, tk, loai, tu_khoa, gioi_han, trang="": [{"id": "6003", "name": tu_khoa}])
    ma = doc_qua_may.gui(db, vai=VAI, tai_khoan="1", loai="tra_cuu",
                         tham_so={"loai": "interests", "tu_khoa": "áo dài"}, now=NOW)
    assert doc_qua_may.cho(db, ma, giay=0, ngu=lambda s: None)["dang_xu_ly"] is True
    assert doc_qua_may.xu_ly(db, lambda tk: _Meta(), NOW) == 1
    assert doc_qua_may.cho(db, ma, giay=0)["ket_qua"] == [{"id": "6003", "name": "áo dài"}]
    with pytest.raises(ValueError, match="quyền tạo mới"):
        quyen.dat_quyen(db, VAI, "1", ["xem"], NOW)
        doc_qua_may.gui(db, vai=VAI, tai_khoan="1", loai="tai_anh_url", tham_so={"url": "https://x/a.jpg"}, now=NOW)


def test_doc_loi_thi_tra_loi_tieng_viet(db, monkeypatch):
    from ai_office.quang_cao.nen_tang import meta_doc

    def hong(*a, **k):
        raise LoiNenTang("tu_choi", "Meta báo lỗi 100")

    monkeypatch.setattr(meta_doc, "trang_danh_sach", hong)
    ma = doc_qua_may.gui(db, vai=VAI, tai_khoan="1", loai="trang", tham_so={}, now=NOW)
    doc_qua_may.xu_ly(db, lambda tk: _Meta(), NOW)
    with pytest.raises(ValueError, match="Meta báo lỗi 100"):
        doc_qua_may.cho(db, ma, giay=0)


def test_dung_tron_chien_dich_qua_duyet_va_khong_tao_trung(db, monkeypatch):
    from ai_office.quang_cao.nen_tang import meta_tao

    cau_hinh = {
        "chien_dich": {"name": "Tết", "objective": "OUTCOME_TRAFFIC", "daily_budget": 200000},
        "nhom": {"name": "Nhóm Tết", "optimization_goal": "LINK_CLICKS", "billing_event": "IMPRESSIONS",
                 "targeting": {"countries": ["VN"], "age_min": 22, "age_max": 45}},
        "quang_cao": {"name": "QC Tết", "creative": {"type": "link", "image_hash": "a" * 32, "link": "https://shop.vn",
                                                     "message": "Áo Tết giảm 20%", "call_to_action": {"type": "SHOP_NOW"}}},
    }
    ma = de_nghi.tao_viec(db, vai=VAI, tai_khoan="1", doi_tuong=None, loai="tao_day_du", cau_hinh=cau_hinh,
                          ly_do="Mùa Tết", dan_chung="năm ngoái", now=NOW)["ma"]
    assert "Áo Tết giảm 20%" in de_nghi.mo_ta(db, ma)  # chủ duyệt đúng chữ sẽ chạy
    assert _quyet(db, ma, cap_=5).ket_qua == "hoi_chu"
    db.execute("UPDATE qc_tran SET tran_ngay = 100000 WHERE tien_te = 'VND'")
    assert _quyet(db, ma, cap_=5, chu=True).ket_qua == "tu_choi"  # vượt trần tiền thì không dựng
    db.execute("UPDATE qc_tran SET tran_ngay = 500000 WHERE tien_te = 'VND'")
    db.commit()
    goi: list = []

    class _M(_Meta):
        def tim_theo_ten(self, tk, cap_, ten):
            return "C9" if cap_ == "chien_dich" else None

    def tao_cd(m, tk, c, tt):
        goi.append(("cd", c["name"]))
        raise LoiNenTang("mang", "đứt mạng")

    monkeypatch.setattr(meta_tao, "tao_chien_dich", tao_cd)
    monkeypatch.setattr(meta_tao, "tao_nhom", lambda m, tk, cd, c, mt, tt: goi.append(("nhom", cd)) or "N9")
    monkeypatch.setattr(meta_tao, "tao_quang_cao", lambda m, tk, n, c, tr: goi.append(("qc", n, tr)) or ("Q9", "M9"))
    assert thuc_hien.thuc_hien(db, _M(), ma, nguon="chu_duyet", now=NOW) == "moi"  # không rõ: giữ, không làm lại
    assert goi == [("cd", f"Tết [{ma}]")]
    assert thuc_hien.thuc_hien(db, _M(), ma, nguon="chu_duyet", now=NOW) == "moi"  # sổ chặn gửi lần hai
    assert len(goi) == 1
    # Người cài đặt xác nhận việc chưa rõ đã ăn: sổ về lỗi, vòng sau tìm lại theo tên rồi dựng tiếp, không tạo trùng.
    db.execute("UPDATE qc_so_thao_tac SET trang_thai = 'loi' WHERE de_nghi = ?", (ma,))
    db.commit()
    assert thuc_hien.thuc_hien(db, _M(), ma, nguon="chu_duyet", now=NOW) == "da_lam"
    assert goi[1:] == [("nhom", "C9"), ("qc", "N9", "777")]
    assert db.execute("SELECT quan_ly FROM qc_doi_tuong WHERE ma = 'C9'").fetchone() == (1,)
