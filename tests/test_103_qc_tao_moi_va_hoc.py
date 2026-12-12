"""Tạo quảng cáo tin nhắn mới (chủ duyệt đúng nội dung, dựng xong vẫn tắt, đứt mạng không tạo trùng) và học từ kết quả."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.quang_cao import cap, de_nghi, hoc, lenh, luat, mcp_tools, may, so
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.quang_cao.thuc_hien import doi_soat
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record

NOW = datetime(2026, 12, 12, 9, 0, tzinfo=VN_TZ)
VAI = "facebook-ads"
HCM = {"ten": "Quận 1", "vi_do": 10.77, "kinh_do": 106.7, "ban_kinh_km": 5}


@pytest.fixture()
def db(tmp_path):
    (tmp_path / ".memory").mkdir()
    tp = tmp_path / "thanh-pham" / "261212-07"
    tp.mkdir(parents=True)
    (tp / "reel.mp4").write_bytes(b"video that")
    (tp / "anh.jpg").write_bytes(b"anh that")
    (tmp_path / "mat.mp4").write_bytes(b"ngoai thanh-pham")
    c = sqlite3.connect(tmp_path / ".memory" / "office_brain.db")
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("CREATE TABLE IF NOT EXISTS skill_trust_levels (agent_slug TEXT, skill_name TEXT, trust_level INTEGER, "
              "total_demotions INTEGER DEFAULT 0, last_demotion_reason TEXT, updated_at TEXT, created_at TEXT)")
    c.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?, ?, 5, ?)",
              (VAI, cap.KY_NANG, NOW.isoformat()))
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat, trang_id, trang_ten) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1, '777', 'All1')")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 200000, 300000)")
    c.commit()
    yield c
    c.close()


@pytest.fixture()
def meta(meta_gia):  # noqa: F811
    meta_gia.them_tai_khoan("1", "Shop", "VND")
    return meta_gia


def _cau_hinh(**them):
    return {"ten": "Reel nỗi đau", "tep": "thanh-pham/261212-07/reel.mp4", "loi_chinh": "Khách nhắn mà không ai trả lời?",
            "tieu_de": "Nhắn cho All1", "ngan_sach_ngay": 100000, "tuoi_tu": 25, "tuoi_den": 45, **them}


def _gui(db, **them):
    return mcp_tools.dispatch_qc_tool(
        db, "qc_de_nghi",
        {"vai": VAI, "tai_khoan": "1", "loai": "tao", "ly_do": "Thử mẫu", "dan_chung": "ND-1", "cau_hinh": _cau_hinh(**them)},
        NOW)["ma"]


def _nt(m):
    nt = Meta("tok", goc=m.goc)
    return lambda _tk: nt


def _dong_y(db, ma, luc=NOW):
    bam = db.execute("SELECT ma_bam FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]
    record(db, ma_bai=ma, ma_bam=bam, hanh_dong="dong_y", nguon="web", now=luc)


def _tt(db, ma):
    return db.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def _ghi(m, duoi=""):
    return [(p.split("/", 2)[2], f) for k, p, f in m.lan_goi if k == "POST" and p.endswith(duoi)]


def _chay(db, m, giay):
    de_nghi.xu_ly_duyet(db, _nt(m), NOW + timedelta(seconds=giay))


def _da_duyet(db, m, **them):
    ma = _gui(db, **them)
    de_nghi.xu_ly_moi(db, _nt(m), NOW)
    _dong_y(db, ma)
    return ma


def test_moi_cap_deu_phai_hoi_chu_va_chua_duyet_thi_khong_goi_meta(db, meta):
    ma = _gui(db)
    de_nghi.xu_ly_moi(db, _nt(meta), NOW)  # vai đang ở cấp 5
    _chay(db, meta, 60)
    assert _tt(db, ma) == "cho_chu" and _ghi(meta) == []
    cau = de_nghi.mo_ta(db, ma)
    for chu in ("Reel nỗi đau", "All1", "100.000đ", "25–45 tuổi, toàn quốc", "Khách nhắn mà không ai trả lời?", "vẫn tắt"):
        assert chu in cau


def test_dung_video_xong_van_tat_roi_hoi_bat(db, meta):
    meta.video_status = "processing"
    ma = _da_duyet(db, meta, khu_vuc=[HCM], gioi_tinh="nu")
    _chay(db, meta, 5)
    assert _ghi(meta) == []  # còn trong 10 giây hoàn tác
    _chay(db, meta, 11)
    assert [d for d, _ in _ghi(meta)] == ["act_1/advideos"] and _tt(db, ma) == "cho_chu"
    meta.video_status = "ready"
    _chay(db, meta, 12)  # chưa tới lượt hỏi lại video
    assert len(_ghi(meta)) == 1
    doi_soat(db, _nt(meta), NOW + timedelta(minutes=9))  # đối soát không được đụng vào việc đang dựng
    _chay(db, meta, 30)
    assert [d for d, _ in _ghi(meta)] == ["act_1/advideos", "act_1/campaigns", "act_1/adsets", "act_1/adcreatives", "act_1/ads"]
    assert _tt(db, ma) == "da_lam"
    cd, nhom, mau, qc = (f for _, f in _ghi(meta)[1:])
    assert cd["status"] == "PAUSED" and cd["daily_budget"] == "100000" and cd["special_ad_categories"] == '["NONE"]'
    nguoi = json.loads(nhom["targeting"])
    assert nguoi["geo_locations"] == {"custom_locations": [
        {"latitude": 10.77, "longitude": 106.7, "radius": 5, "distance_unit": "kilometer"}]}
    assert (nguoi["age_min"], nguoi["age_max"], nguoi["genders"]) == (25, 45, [2])
    assert nguoi["targeting_automation"] == {"advantage_audience": 0}
    assert nhom["destination_type"] == "MESSENGER" and json.loads(nhom["promoted_object"]) == {"page_id": "777"}
    vd = json.loads(mau["object_story_spec"])
    assert vd["page_id"] == "777" and vd["video_data"]["message"] == "Khách nhắn mà không ai trả lời?"
    assert vd["video_data"]["call_to_action"]["value"] == {"app_destination": "MESSENGER"}
    assert qc["adset_id"].startswith("adsets-")

    # Văn phòng quản lý chiến dịch mới, chưa tính vào tiền đang chạy; việc bật là đề nghị riêng.
    ma_cd = db.execute("SELECT ma FROM qc_doi_tuong WHERE cap = 'chien_dich'").fetchone()[0]
    ma_qc = db.execute("SELECT ma FROM qc_doi_tuong WHERE cap = 'quang_cao'").fetchone()[0]
    assert so.la_quan_ly(db, ma_qc) and so.tong_ngan_sach_dang_chay(db, "VND") == 0
    assert so.tong_ngan_sach_dang_chay(db, "VND", gia_su_chay=ma_cd) == 100000
    bat = db.execute("SELECT ma FROM qc_de_nghi WHERE loai = 'bat' AND doi_tuong = ?", (ma_cd,)).fetchone()[0]
    assert de_nghi.mo_ta(db, bat).startswith('bật chạy quảng cáo mới "Reel nỗi đau')
    _chay(db, meta, 300)
    assert len(_ghi(meta)) == 5  # xong rồi thì không gửi gì thêm
    bao = de_nghi.bao_ket_cuc(db, NOW + timedelta(seconds=40))
    assert ma in bao


def test_dung_anh(db, meta):
    ma = _da_duyet(db, meta, tep="thanh-pham/261212-07/anh.jpg")
    _chay(db, meta, 11)
    assert _tt(db, ma) == "da_lam"
    ld = json.loads(_ghi(meta, "adcreatives")[0][1]["object_story_spec"])["link_data"]
    assert ld["image_hash"].startswith("adimages-") and ld["name"] == "Nhắn cho All1"


@pytest.mark.parametrize("dut_o", ["campaigns", "adsets", "ads"])
def test_dut_mang_sau_khi_meta_nhan_thi_tim_lai_khong_tao_trung(db, meta, dut_o):
    ma = _da_duyet(db, meta)

    def dut(method, path, _form):
        if method == "POST" and path.endswith("/" + dut_o):
            meta.ngat_tiep = True
            meta.khi_goi = None

    meta.khi_goi = dut
    _chay(db, meta, 11)
    assert _tt(db, ma) == "cho_chu"
    _chay(db, meta, 20)  # lùi 60 giây
    assert len(_ghi(meta, "/" + dut_o)) == 1
    _chay(db, meta, 80)
    assert _tt(db, ma) == "da_lam"
    assert sorted(o["cap"] for o in meta.doi_tuong.values()) == ["ad", "adset", "campaign"]


def test_chet_giua_chung_truoc_khi_gui_thi_gui_lai(db, meta):
    ma = _da_duyet(db, meta)

    def loi(method, path, _form):
        if method == "POST" and path.endswith("/adsets"):
            meta.loi_tiep = "2"  # Meta báo lỗi tạm, thật ra chưa tạo
            meta.khi_goi = None

    meta.khi_goi = loi
    _chay(db, meta, 11)
    _chay(db, meta, 80)
    assert _tt(db, ma) == "da_lam" and len(_ghi(meta, "/adsets")) == 2
    assert len(_ghi(meta, "/campaigns")) == 1


def test_meta_tu_choi_thi_dung_va_noi_o_buoc_nao(db, meta):
    ma = _da_duyet(db, meta)

    def loi(method, path, _form):
        if method == "POST" and path.endswith("/adsets"):
            meta.loi_tiep, meta.thong_bao_loi, meta.khi_goi = "100", "Invalid parameter", None

    meta.khi_goi = loi
    _chay(db, meta, 11)
    tt, kl = db.execute("SELECT trang_thai, ket_luan FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()
    assert tt == "loi" and "bước tạo nhóm" in kl and "Invalid parameter" in kl and "vẫn đang tắt" in kl
    _chay(db, meta, 200)
    assert len(_ghi(meta, "/adsets")) == 1
    h = {"ma": ma, "loai": "tao", "trang_thai": tt, "ket_luan": kl, "tai_khoan": "1"}
    assert "Invalid" not in de_nghi._cau_cho_chu(db, h) and "Invalid" in de_nghi._cau_cho_ceo(db, h)


def test_thay_tep_sau_khi_duyet_thi_khong_dung(db, meta, tmp_path):
    ma = _da_duyet(db, meta)
    (tmp_path / "thanh-pham/261212-07/reel.mp4").write_bytes(b"video khac")
    _chay(db, meta, 11)
    assert _tt(db, ma) == "huy" and _ghi(meta) == []


def test_dung_khan_cap_chan_ca_viec_da_duyet(db, meta):
    ma = _da_duyet(db, meta)
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', '{\"bat\": true}')")
    _chay(db, meta, 11)
    assert _tt(db, ma) == "tu_choi" and _ghi(meta) == []


def test_vuot_tran_hoac_chua_co_tran_thi_tu_choi(db, meta):
    ma = _gui(db, ngan_sach_ngay=200001)
    de_nghi.xu_ly_moi(db, _nt(meta), NOW)
    assert _tt(db, ma) == "tu_choi"
    db.execute("DELETE FROM qc_tran")
    ma = _gui(db)
    assert luat.quyet(db, de_nghi.doc(db, ma), 5, NOW, chu_da_duyet=True).ket_qua == "tu_choi"


@pytest.mark.parametrize("sai, loi", [
    ({"tep": "mat.mp4"}, "thanh-pham"), ({"tep": "thanh-pham/../mat.mp4"}, "thanh-pham"), ({"tep": ""}, "Thiếu tệp"),
    ({"tuoi_tu": 16}, "18"), ({"tuoi_tu": 50}, "tuoi_tu"), ({"gioi_tinh": "x"}, "gioi_tinh"),
    ({"loi_chinh": " "}, "Lời quảng cáo"), ({"ngan_sach_ngay": 0}, "ngan_sach_ngay"), ({"ngan_sach_ngay": True}, "ngan_sach_ngay"),
    ({"khu_vuc": [{**HCM, "vi_do": 48}]}, "Việt Nam"), ({"khu_vuc": [{**HCM, "ban_kinh_km": 200}]}, "80"),
    ({"trang_id": "999"}, "trường lạ"),
])
def test_cau_hinh_sai_thi_bao_bang_tieng_viet(db, sai, loi):
    with pytest.raises(ValueError, match=loi):
        _gui(db, **sai)
    assert db.execute("SELECT COUNT(*) FROM qc_de_nghi").fetchone()[0] == 0


def test_chua_gan_trang_va_gui_trung(db):
    _gui(db)
    with pytest.raises(ValueError, match="y hệt"):
        _gui(db)
    _gui(db, tieu_de="Khác")
    db.execute("UPDATE qc_tai_khoan SET trang_id = NULL")
    with pytest.raises(ValueError, match="chưa gắn Trang"):
        _gui(db, tieu_de="Khác nữa")


def test_tao_khong_lam_len_cap_chi_tien(db, meta):
    _da_duyet(db, meta)
    assert cap.tien_do(db, VAI, NOW)["duyet_khong_sua"] == 0


def test_lenh_trang_liet_ke_va_gan(db, meta, monkeypatch, capsys):
    meta.trang_gia = [{"id": "777", "name": "All1"}, {"id": "888", "name": "Shop B"}]
    monkeypatch.setattr(may, "nen_tang_cua", lambda _c: _nt(meta))
    a = lenh._dung_parser().parse_args(["trang", "--cong-ty", "x", "--tai-khoan", "1"])
    assert lenh._trang(db, "x", a, NOW) == 0 and "888  Shop B" in capsys.readouterr().out
    a.trang = "888"
    lenh._trang(db, "x", a, NOW)
    assert db.execute("SELECT trang_id, trang_ten FROM qc_tai_khoan").fetchone() == ("888", "Shop B")
    a.trang = "1"
    with pytest.raises(lenh._Loi):
        lenh._trang(db, "x", a, NOW)


# ---- học từ kết quả -----------------------------------------------------------


def _doi_tuong(db):
    for ma, cap_dt, cha in (("C1", "chien_dich", None), ("N1", "nhom", "C1"), ("A1", "quang_cao", "N1")):
        db.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai) VALUES (?, '1', ?, ?, ?, 'ACTIVE')",
                   (ma, cap_dt, cha, ma))


def _so_ngay(db, cach, chi, kq, ht=1000, bam=50):
    db.execute("INSERT OR REPLACE INTO qc_so_lieu VALUES (?, 'A1', ?, ?, ?, ?)",
               ((NOW - timedelta(days=cach)).date().isoformat(), chi, ht, bam, kq))


def _doi(db, cach, cu, moi):
    db.execute("INSERT INTO qc_so_thao_tac (tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, nguon, luc) "
               "VALUES ('1', 'C1', 'ngan_sach', ?, ?, 'xong', 'chu_duyet', ?)",
               (cu, moi, (NOW - timedelta(days=cach)).isoformat()))


@pytest.mark.parametrize("chi_sau, kl", [(150000, "xau_hon"), (100000, "nhu_cu"), (80000, "tot_hon")])
def test_hoc_so_gia_truoc_va_sau(db, chi_sau, kl):
    _doi_tuong(db)
    _doi(db, 5, 100000, 120000)
    for d in (8, 7, 6):
        _so_ngay(db, d, 100000, 5)
    for d in (4, 3, 2):
        _so_ngay(db, d, chi_sau, 5)
    _so_ngay(db, 5, 999999, 1)  # ngày đổi không tính vào bên nào
    r = mcp_tools.dispatch_qc_tool(db, "qc_hoc", {"vai": VAI, "tai_khoan": "1"}, NOW)
    d = r["thay_doi"][0]
    assert (d["ket_luan"], d["gia_truoc"], d["phan_tram"], d["do_tin"]) == (kl, 20000, 20, "thuong")
    assert r["tong_theo_kieu"]["tang_ngan_sach"][kl] == 1


def test_hoc_it_so_thi_khong_ket_luan_va_doi_sat_nhau_thi_tin_thap(db):
    _doi_tuong(db)
    _doi(db, 5, 100000, 120000)
    for d in (8, 7, 6, 4, 3, 2):
        _so_ngay(db, d, 100000, 1)
    assert hoc.bai_hoc(db, "1", NOW)["thay_doi"][0]["ket_luan"] == "chua_du"
    _doi(db, 2, 120000, 140000)
    r = hoc.bai_hoc(db, "1", NOW)
    assert [d["do_tin"] for d in r["thay_doi"]] == ["thap", "thap"] and r["thay_doi"][1]["ket_luan"] == "dang_doi"
    assert r["tong_theo_kieu"] == {}


def test_hoc_quang_cao_dang_moi(db):
    _doi_tuong(db)
    for d in range(4, 11):
        _so_ngay(db, d, 1, 1, ht=1000, bam=50)
    for d in (1, 2, 3):
        _so_ngay(db, d, 1, 1, ht=1000, bam=20)
    assert [m["doi_tuong"] for m in hoc.bai_hoc(db, "1", NOW)["dang_moi"]] == ["A1"]
    for d in (1, 2, 3):
        _so_ngay(db, d, 1, 1, ht=1000, bam=45)
    assert hoc.bai_hoc(db, "1", NOW)["dang_moi"] == []
