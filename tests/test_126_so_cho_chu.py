"""Sổ việc chờ chủ đọc trong đoạn chat CEO, duyệt theo số (docs/36 A5)."""
from __future__ import annotations

import datetime as dt
import sqlite3

import pytest
from test_120_lenh_chu import CEO, _ban_ghi, _go, _nha, _ra_lenh, ops  # noqa: F401

from ai_office import lenh_chu as lc
from ai_office import so_cho_chu as so

GIO = dt.datetime.now(dt.timezone.utc)


class MayChu:
    """Máy chủ giả: nhớ các lời gọi, đề xuất nào đã quyết thì thôi hiện."""

    def __init__(self, viec=(), de_xuat=()):
        self.viec, self.de_xuat, self.gui = list(viec), list(de_xuat), []

    def get(self, duong):
        if duong == "/api/v5/telegram/viec-cho":
            return {"viec": self.viec}
        if duong == "/api/decisions":
            return {"decisions": self.de_xuat}
        raise AssertionError(duong)

    def post(self, duong, than):
        self.gui.append((duong, than))
        if duong == "/api/decisions/verdict":
            for d in self.de_xuat:
                if d["decision_id"] == than["decision_id"]:
                    d["state"] = "approved"
            return {"verdict_label": "DUYỆT"}
        return {"ok": True}


def _dx(ma, ten, lane="Làn Vàng"):
    return {"decision_id": ma, "state": "pending", "lane": lane, "proposal": f"[{ma[4:]}] {ten} (Đã qua chấm chéo 9/10 điểm)"}


def _viec(khoa, tieu_de, chi_tiet=""):
    return {"khoa": khoa, "loai": khoa.split(":")[0], "tieu_de": tieu_de, "chi_tiet": chi_tiet}


@pytest.fixture
def web():
    return MayChu(
        viec=[
            _viec("so_tay:san-pham.md:ab12", "Danh mục Sản phẩm & Bảng giá"),
            _viec("cau_hoi:q-0123456789ab", "Sale: Giữ hay tắt AI của trang?", "Chọn: Tắt / Giữ"),
            _viec("xin_quyen:q-1", "Xin quyền"), _viec("o_may:x|1", "Hộp trong máy"),
        ],
        de_xuat=[_dx("DEC-261222-03", "Trang Bộ nhận diện"), _dx("RED-261222-21", "Báo giá riêng", "Làn Đỏ"),
                 _dx("DEC-261222-05", "Cập nhật nhận diện"), {**_dx("DEC-1", "Xong rồi"), "state": "approved"}],
    )


def _xem(ops, web, **kw):
    return lc.xem_viec_cho_chu(ops, {"ma_phien": CEO, **kw}, api=web)


def _so(ops, goc, web, cau, loai, ds):
    ma = _ra_lenh(ops, goc, cau)
    return lc.lam_theo_lenh(ops, {"ma_phien": CEO, "ma_lenh": ma, "loai": loai, "so": ds}, api=web)


# --- đọc câu chủ nhắn ------------------------------------------------------------------------------------------------


@pytest.mark.parametrize("cau,mong,het", [
    ("duyệt 1, 3, bỏ 2", {1: "duyet", 3: "duyet", 2: "bac_bo"}, None),
    ("duyệt 1 và 3 nhé em", {1: "duyet", 3: "duyet"}, None),
    ("1, 3 ok, 2 thì sửa lại", {1: "duyet", 3: "duyet", 2: "sua"}, None),
    ("1, 3", {1: "duyet", 3: "duyet"}, None),
    ("duyet 1 3 bo 2", {1: "duyet", 3: "duyet", 2: "bac_bo"}, None),
    ("duyệt hết", {}, "duyet"),
    ("duyệt hết trừ 2", {2: "khoan"}, "duyet"),
    ("duyệt hết, bỏ 4", {4: "bac_bo"}, "duyet"),
    ("duyệt 1-3", {1: "duyet", 2: "duyet", 3: "duyet"}, None),
    ("duyệt 1, còn 2 thì khoan", {1: "duyet", 2: "khoan"}, None),
    ("giá 125.000đ, giao 10:30", {}, None),
])
def test_doc_so(cau, mong, het):
    assert so.doc_so(cau) == (mong, het)


# --- danh sách ---------------------------------------------------------------------------------------------------------


def test_danh_sach_danh_so_viec_gap_truoc(ops, web):
    kq = _xem(ops, web)
    dong = kq["danh_sach"].splitlines()
    assert kq["tong"] == 5 and kq["con_lai"] == 0
    assert dong[0] == "1. Hỏi: Sale: Giữ hay tắt AI của trang? Chọn: Tắt / Giữ"
    assert dong[1].startswith("2. ⚠ Duyệt") and "RED-261222-21" in dong[1]
    assert dong[2] == "3. Duyệt: Trang Bộ nhận diện (DEC-261222-03)"
    assert "Sản phẩm" in dong[4] and "chép nguyên" in kq["cach_lam"].lower()


def test_trang_sau_giu_dung_so(ops):
    web = MayChu(de_xuat=[_dx(f"DEC-261222-{i:02d}", f"Việc {i}") for i in range(1, 8)])
    dau, sau = _xem(ops, web), _xem(ops, web, tu=6)
    assert dau["con_lai"] == 2 and "tu=6" in dau["cach_lam"]
    assert sau["danh_sach"].splitlines() == ["6. Duyệt: Việc 6 (DEC-261222-06)", "7. Duyệt: Việc 7 (DEC-261222-07)"]


def test_khong_co_viec(ops):
    assert _xem(ops, MayChu())["danh_sach"] == ""


def test_chi_ceo_xem_duoc(ops, web):
    assert not lc.xem_viec_cho_chu(ops, {"ma_phien": "phien-content-0002"}, api=web)["ok"]


# --- duyệt theo số -----------------------------------------------------------------------------------------------------


def test_duyet_theo_so(ops, _nha, web):
    _xem(ops, web)
    kq = _so(ops, _nha, web, "duyệt 3 và 4 nhé", "duyet", [3, 4])
    assert kq["ok"], kq
    assert [t["decision_id"] for d, t in web.gui if d == "/api/decisions/verdict"] == ["DEC-261222-03", "DEC-261222-05"]
    assert all(t["nguon"] == "theo_lenh" and "Chủ (theo lệnh LC-" in t["actor_name"] for d, t in web.gui)


def test_so_chu_khong_nhac_thi_khong_duyet(ops, _nha, web):
    _xem(ops, web)
    kq = _so(ops, _nha, web, "duyệt 3, bỏ 4", "duyet", [3, 4])
    assert "3. Đã ghi" in kq["ket_qua"] and "4. Chưa làm" in kq["ket_qua"] and kq["con_loi"] == 1
    assert len(web.gui) == 1


def test_duyet_het_khong_gom_lan_do(ops, _nha, web):
    _xem(ops, web)
    kq = _so(ops, _nha, web, "duyệt hết đi em", "duyet", [2, 3, 4, 5])
    assert "2. Chưa làm" in kq["ket_qua"] and "chủ phải nêu đúng số" in kq["ket_qua"]
    assert not any("RED-" in str(t) for _d, t in web.gui)
    assert ("/api/v4/wiki/approve", "ab12") in [(d, t.get("ma_ban")) for d, t in web.gui]


def test_lan_do_neu_dung_so_thi_duoc(ops, _nha, web):
    _xem(ops, web)
    assert _so(ops, _nha, web, "duyệt 2", "duyet", [2])["ok"]
    assert web.gui[0][1]["decision_id"] == "RED-261222-21"


def test_chua_doc_danh_sach_thi_khong_co_so(ops, _nha, web):
    kq = _so(ops, _nha, web, "duyệt 1", "duyet", [1])
    assert not kq["ok"] and "viec_cho_chu" in kq["loi"] and not web.gui


def test_danh_sach_cu_qua_thi_thoi(ops, _nha, web):
    _xem(ops, web)
    ops.conn.execute("UPDATE so_cho_chu SET luc = ?", ((GIO - dt.timedelta(hours=40)).isoformat(),))
    assert not _so(ops, _nha, web, "duyệt 3", "duyet", [3])["ok"]


def test_trang_chua_doc_thi_khong_duyet_duoc(ops, _nha):
    web = MayChu(de_xuat=[_dx(f"DEC-261222-{i:02d}", f"Việc {i}") for i in range(1, 8)])
    _xem(ops, web)
    kq = _so(ops, _nha, web, "duyệt 7", "duyet", [7])
    assert not kq["ok"] and not web.gui


def _cau_hoi(ops, vai, ten):
    q = ops.enqueue_question(session_id=f"p-{vai}", role_slug=vai, role_title=ten, questions=[
        {"question": "Giữ hay tắt AI của trang?", "header": "AI", "options": [{"label": "Tắt"}, {"label": "Giữ"}]}])
    ops.resolve_question(q["question_id"], action="cho_web")
    return q["question_id"]


def test_tra_loi_cau_hoi_cua_doi(ops, _nha):
    qid = _cau_hoi(ops, "sale-cskh", "Sale")
    web = MayChu(viec=[_viec(f"cau_hoi:{qid}", "Sale: Giữ hay tắt?")])
    _xem(ops, web)
    kq = _so(ops, _nha, web, "tắt đi, để AI của mình trả lời thôi", "tra_loi", [1])
    assert kq["ok"] and "Sale" in kq["ket_qua"]
    duong, than = web.gui[0]
    assert duong == f"/api/v4/questions/{qid}/answer"
    assert than["answers"] == {"Giữ hay tắt AI của trang?": "tắt đi, để AI của mình trả lời thôi"}


def test_tra_loi_cau_cua_chinh_ceo_chi_dong_the(ops, _nha):
    qid = _cau_hoi(ops, "ceo", "CEO")
    web = MayChu(viec=[_viec(f"cau_hoi:{qid}", "CEO: Giữ hay tắt?")])
    _xem(ops, web)
    assert _so(ops, _nha, web, "tắt đi", "tra_loi", [1])["ok"] and not web.gui
    assert ops.get_question(qid)["status"] == "answered"


# --- nhắc CEO, cửa của chủ -----------------------------------------------------------------------------------------------


def test_nhac_mot_lan_moi_ngay_va_khi_co_viec_moi(ops, web):
    assert so.cau_nhac(ops.conn, CEO, GIO) == ""
    ops.create_delegated_task(title="Trang A", assignee_slug="nghien-cuu", delegated_by="ceo", requires_ceo_approval=True)
    ops.conn.execute("UPDATE office_tasks SET status = 'awaiting_ceo'")
    assert "1 phiếu chờ duyệt" in so.cau_nhac(ops.conn, CEO, GIO)
    _xem(ops, web)
    assert so.cau_nhac(ops.conn, CEO, GIO + dt.timedelta(hours=1)) == ""
    assert so.cau_nhac(ops.conn, CEO, GIO + dt.timedelta(hours=21)) != ""
    ops.conn.execute("UPDATE so_cho_chu SET luc = ?", ((GIO - dt.timedelta(hours=1)).isoformat(),))
    _cau_hoi(ops, "sale-cskh", "Sale")
    assert "1 câu hỏi của đội" in so.cau_nhac(ops.conn, CEO, GIO)


def test_chu_doi_cach_duyet(ops, _nha):
    from ai_office import phan_lan

    def doi(cau, kieu):
        ma = _ra_lenh(ops, _nha, cau)
        return lc.lam_theo_lenh(ops, {"ma_phien": CEO, "ma_lenh": ma, "loai": "cach_duyet", "ghi_chu": kieu}, api=MayChu())

    assert doi("để anh duyệt từng phiếu", "chu")["ok"] and phan_lan.viec_noi_bo_cho_ai(ops.conn) == phan_lan.CHU
    assert doi("thôi việc trong nhà em tự lo", "cham_cheo")["ok"] and phan_lan.viec_noi_bo_cho_ai(ops.conn) == phan_lan.CHAM_CHEO
    assert not doi("thôi việc trong nhà em tự lo", "gì đó")["ok"]
    assert doi("để anh duyệt từng phiếu", "chu")["ok"]
    assert not doi("đổi tên page đi", "cham_cheo")["ok"] and phan_lan.viec_noi_bo_cho_ai(ops.conn) == phan_lan.CHU


def test_doc_lai_dieu_vua_ghi(ops):
    from ai_office import loi_chu

    loi_chu.ghi(ops.store, trich="miễn ship gối", chu_noi="miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")
    assert "1 điều vừa ghi" in so.cau_nhac(ops.conn, CEO, GIO)
    kq = _xem(ops, MayChu())
    assert kq["vua_ghi"] == "- phí giao gối: Gối cỏ miễn phí giao." and "Vừa ghi theo lời anh/chị" in kq["cach_lam"]
    assert "vua_ghi" not in _xem(ops, MayChu())


def test_cua_chinh(tmp_path):
    kho = sqlite3.connect(":memory:")
    assert so.cua_chinh(tmp_path, kho, GIO) == so.WEB
    so.ghi_cua_claude(tmp_path, GIO)
    assert so.cua_chinh(tmp_path, kho, GIO) == so.CLAUDE
    assert so.cua_chinh(tmp_path, kho, GIO + dt.timedelta(days=8)) == so.WEB
    kho.execute("CREATE TABLE channel_outbox (id INTEGER PRIMARY KEY, meta_json TEXT, created_at TEXT)")
    kho.execute("INSERT INTO channel_outbox (meta_json, created_at) VALUES ('{\"chu\": \"1\"}', ?)", ((GIO + dt.timedelta(minutes=5)).isoformat(),))
    assert so.cua_chinh(tmp_path, kho, GIO + dt.timedelta(minutes=6)) == so.WEB
    so.ghi_cua_claude(tmp_path, GIO + dt.timedelta(minutes=9))
    assert so.cua_chinh(tmp_path, kho, GIO + dt.timedelta(minutes=10)) == so.CLAUDE
