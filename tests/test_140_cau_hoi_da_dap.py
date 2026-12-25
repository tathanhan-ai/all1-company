"""Chủ trả lời ở đâu thì câu hỏi trên web cũng mất (bản 5.3.88).

All1 25/12/2026: chủ nhắn CEO gỡ hai bài cũ, việc xong lúc 10:13 mà 10:26 câu hỏi của CEO vẫn bật lên trên web."""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from ai_office import lenh_chu as lc
from ai_office import loi_chu, question_watch, so_cho_chu, so_duyet
from ai_office.hooks import office_hook
from ai_office.webapp.server import create_app

from test_120_lenh_chu import CEO, CONTENT, _ban_ghi, _go, _may, _nha, ops  # noqa: F401 - fixture dùng chung

CAU = 'Hủy hẳn hai bài cũ trong sổ (T1221-05 và T1228-04) để đăng hai bản mới nhé?'
CHON = ("Gỡ hai bài cũ (Đề xuất)", "Đổi giờ bài mới")


def _hoi(ops, cau: str = CAU, chon=CHON, *, phien: str = CEO, vai: str = "ceo", truoc_phut: int = 10, dau: str = "Bài cũ") -> str:  # noqa: F811
    q = ops.enqueue_question(
        session_id=phien, role_slug=vai, role_title=vai, tra_loi_sau=True,
        questions=[{"question": cau, "header": dau, "options": [{"label": c} for c in chon]}],
    )
    ops.resolve_question(q["question_id"], action="cho_web")
    luc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=truoc_phut)).isoformat(timespec="seconds")
    ops.conn.execute("UPDATE office_questions SET created_at = ? WHERE question_id = ?", (luc, q["question_id"]))
    ops.conn.commit()
    return q["question_id"]


def _tt(ops, qid: str) -> str:  # noqa: F811
    return ops.get_question(qid)["status"]


def _ghi(ops, goc: Path, chu: str, viec: str = "Làm đúng việc chủ vừa bảo trong câu này", **them: Any) -> dict[str, Any]:  # noqa: F811
    _ban_ghi(goc, _go(chu))
    return lc.ghi_lenh_chu(ops, {"ma_phien": CEO, "trich": chu, "viec": viec, **them})


# --- việc trong câu hỏi đã được quyết ở nơi khác ---------------------------------------------------------------------


def _quyet(ops, ma: str, hanh_dong: str = "bo", *, truoc_phut: int = 0) -> None:  # noqa: F811
    so_duyet.record(ops.conn, ma_bai=ma, ma_bam="h", hanh_dong=hanh_dong, now=dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=truoc_phut))


def test_da_quyet_het_cac_ma_thi_cau_hoi_mat_khoi_web(ops) -> None:  # noqa: F811
    qid = _hoi(ops)
    tc = TestClient(create_app(office_root=Path(ops.office_root)))

    def tren_web() -> list[str]:
        return [q["question_id"] for q in tc.get("/api/v4/questions/pending").json()["questions"]]

    _quyet(ops, "T1221-05")
    assert tren_web() == [qid]  # mới quyết một trong hai bài
    _quyet(ops, "T1228-04")
    assert tren_web() == [] and _tt(ops, qid) == "het_han"
    trang = tc.get("/api/v4/state").json()
    assert trang["pending_questions"] == [] and qid in trang["closed_question_ids"]


def test_quyet_tu_truoc_khi_hoi_thi_khong_tinh(ops) -> None:  # noqa: F811
    qid = _hoi(ops, truoc_phut=5)
    _quyet(ops, "T1221-05", truoc_phut=30), _quyet(ops, "T1228-04", truoc_phut=30)
    q = ops.get_question(qid)
    assert question_watch.cau_da_quyet(ops.conn, [q]) == []


def test_ma_phieu_tinh_ca_de_xuat_cua_phieu(ops) -> None:  # noqa: F811
    q = ops.get_question(_hoi(ops, "Clip E4 (261224-05d) đạt 8/10, anh/chị duyệt nhé?", ("Duyệt", "Sửa")))
    assert question_watch.cau_da_quyet(ops.conn, [q]) == []
    _quyet(ops, "DEC-261224-05D", "dong_y")
    assert question_watch.cau_da_quyet(ops.conn, [q]) == [q["question_id"]]


def test_ma_chi_nhac_o_phan_mo_dau_thi_khong_tinh(ops) -> None:  # noqa: F811
    """Câu thật của All1 23/12/2026: mở đầu báo T1221-08 chờ đồng ý, còn hỏi là về phim 29/12."""
    dau = "Clip 24/12 bài mới là T1221-08, chờ bạn bấm Đồng ý. Phim clip 29/12 đã xong. "
    q = ops.get_question(_hoi(ops, dau + "Phim clip 29/12 nghe có ổn không?", ("Ổn, không cần sửa", "Sửa giọng đọc")))
    _quyet(ops, "T1221-08", "dong_y")
    assert question_watch.cau_da_quyet(ops.conn, [q]) == []


def test_cau_khong_co_ma_thi_khong_tu_dong(ops) -> None:  # noqa: F811
    q = ops.get_question(_hoi(ops, "Tuần sau làm chủ đề gì?", ("Mẹo chọn áo", "Hậu trường xưởng")))
    _quyet(ops, "T1221-05")
    assert question_watch.cau_da_quyet(ops.conn, [q]) == []


# --- chủ trả lời trong chat --------------------------------------------------------------------------------------------


@pytest.mark.parametrize("chu", [
    "Gỡ hai bài cũ T1221-05 và T1228-04 khỏi lịch",  # đủ mã
    "ừ gỡ hai bài cũ đi em",  # đúng một lựa chọn
    "go hai bai cu di",
])
def test_nhan_ceo_thi_cau_hoi_cua_ceo_dong(ops, _nha, chu) -> None:  # noqa: F811
    qid = _hoi(ops)
    kq = _ghi(ops, _nha, chu)
    assert kq["ok"] and kq["cau_hoi_da_dong"] == [qid]
    q = ops.get_question(qid)
    assert q["status"] == "answered" and list(q["answers"].values()) == [chu]


def test_ma_nam_trong_viec_ceo_ghi_cung_tinh(ops, _nha) -> None:  # noqa: F811
    qid = _hoi(ops)
    assert _ghi(ops, _nha, "ừ làm vậy đi", "Bác bỏ hai bài cũ T1221-05 và T1228-04")["cau_hoi_da_dong"] == [qid]


@pytest.mark.parametrize("chu", ["Đăng luôn bài T1221-09 đi", "gỡ hai bài cũ là sao?", "Viết cho anh bài về áo len"])
def test_cau_khong_lien_quan_hay_hoi_lai_thi_giu(ops, _nha, chu) -> None:  # noqa: F811
    qid = _hoi(ops)
    assert "cau_hoi_da_dong" not in _ghi(ops, _nha, chu)
    assert _tt(ops, qid) == "cho_web"


def test_ceo_noi_ro_cau_nao_thi_dong_cau_do(ops, _nha) -> None:  # noqa: F811
    hai = _hoi(ops, "Tuần sau làm chủ đề gì?", ("Mẹo chọn áo", "Hậu trường xưởng"))
    khac = _hoi(ops, "Có thuê thêm người chụp ảnh không?", ("Có", "Không"))
    kq = _ghi(ops, _nha, "cái đầu tiên đi em", cau_hoi=[hai, "q-000000000000"])
    assert kq["cau_hoi_da_dong"] == [hai] and "đã đóng" in kq["cau_hoi_chua_dong"]["q-000000000000"]
    assert _tt(ops, khac) == "cho_web"


def test_ghi_loi_chu_cung_dong_cau_hoi(ops, _nha) -> None:  # noqa: F811
    qid = _hoi(ops, "Phí giao hàng nội thành tính bao nhiêu?", ("20.000đ", "30.000đ"))
    _ban_ghi(_nha, _go("nội thành tính 20.000đ một đơn"))
    kq = loi_chu.chay_cong_cu(ops, {
        "ma_phien": CEO, "trich": "nội thành tính 20.000đ một đơn", "chu_de": "phí giao nội thành",
        "noi_dung": "Phí giao hàng nội thành là 20.000đ một đơn.", "nhom": "gia_chinh_sach", "cau_hoi": [qid],
    })
    assert kq["ok"] and kq["cau_hoi_da_dong"] == [qid], kq


def test_hook_nhac_ceo_ma_cau_hoi_con_tren_web(ops, _nha) -> None:  # noqa: F811
    assert so_cho_chu.cau_hoi_cua_ceo(ops.conn) == ""
    qid = _hoi(ops)
    _hoi(ops, "Giá bó hoa?", ("Có", "Không"), phien=CONTENT, vai="content")  # câu của vai khác đã có đường viec_cho_chu
    nhac = so_cho_chu.cau_hoi_cua_ceo(ops.conn)
    assert qid in nhac and "cau_hoi" in nhac and "bó hoa" not in nhac
    chu = office_hook._nhac_so_cho_chu({"prompt": "ừ gỡ đi", "session_id": CEO}, Path(ops.office_root))
    assert qid in chu


def test_chu_go_thang_vao_doan_chat_phong(ops, _nha) -> None:  # noqa: F811
    root = Path(ops.office_root)
    qid = _hoi(ops, "Kết bằng câu nào?", ("Hỏi thăm", "Mời ghé tiệm"), phien=CONTENT, vai="content")
    _ban_ghi(_nha, _may("Chủ bảo mời ghé tiệm"), phien=CONTENT)
    office_hook._dong_cau_chu_da_dap(root, CONTENT, "content")
    assert _tt(ops, qid) == "cho_web"  # tin của máy không phải lời chủ
    _ban_ghi(_nha, _go("làm câu thứ hai cho anh"), phien=CONTENT)
    office_hook._dong_cau_chu_da_dap(root, CONTENT, "content")
    assert _tt(ops, qid) == "answered"


def test_chu_hoi_sau_khi_cau_hoi_ra_doi_moi_tinh(ops, _nha) -> None:  # noqa: F811
    qid = _hoi(ops, truoc_phut=-5)  # câu hỏi có sau lời chủ gõ
    _ghi(ops, _nha, "Gỡ hai bài cũ T1221-05 và T1228-04 khỏi lịch")
    assert _tt(ops, qid) == "cho_web"


# --- hỏi lại cùng một việc -----------------------------------------------------------------------------------------------


def test_hoi_lai_cung_viec_thi_the_cu_mat(ops) -> None:  # noqa: F811
    cu = _hoi(ops, "Clip 26/12 và 30/12 chưa hẹn được: sổ còn giữ chỗ cho hai bài cũ cùng giờ (T1221-05 và T1228-04). Hủy hẳn hai bài cũ nhé?")
    moi = _hoi(ops, "Clip 26/12 và 30/12 chưa hẹn được vì sổ còn giữ chỗ cho hai bài cũ cùng giờ. Gỡ hai bài cũ nhé?", ("Gỡ hai bài cũ", "Đổi giờ bài mới"), dau="Bước tiếp")
    assert _tt(ops, cu) == "het_han" and _tt(ops, moi) == "cho_web"


def test_hoi_viec_khac_thi_giu_ca_hai(ops) -> None:  # noqa: F811
    chon = ("Đăng đúng lịch này", "Sửa rồi đăng lại")
    a = _hoi(ops, "Bài T1228-01 đã xong, anh/chị cho đăng nhé?", chon)
    b = _hoi(ops, "Bài T1228-02 đã xong, anh/chị cho đăng nhé?", chon)
    c = _hoi(ops, "Bài T1228-02 đã xong, anh/chị cho đăng nhé?", chon, phien=CONTENT, vai="content")
    assert {_tt(ops, x) for x in (a, b, c)} == {"cho_web"}
