"""Hiểu câu của chủ (`ai_office.cau_lenh`): bảo làm thì làm ngay, bảo khoan thì thôi; chặn nhầm cũng là lỗi."""
from __future__ import annotations

import pytest

from ai_office import cau_lenh as c

# Hai danh sách này lấy từ hai lượt soát ngày 22/12/2026: mỗi câu từng bị máy hiểu sai ở một bản nháp nào đó.
BAO_DANG = [
    "ok đăng",
    "bài này ổn rồi, đăng thôi em",
    "cứ đăng đi, có gì chị chịu",
    "không phải chờ chị đâu, đăng luôn",
    "bài 1 đăng 11h, bài 2 đăng 20h nha em",
    "đăng luôn đi",
    "đăng bài 2 lúc 8h tối nay nhé em",
    "dang luon di em",
    "Đăng luôn   bài T1221-02 đi em",
    "sao chưa đăng? đăng đi em",
    "sao giờ này chưa đăng, đăng luôn đi",
    "đăng đi nào",
    "đăng luôn đi em à",
    "đừng hỏi nữa đăng luôn đi",
    "up bài đi em",
    "cho chạy đi em",
    "dang T1221-01 di em",
    "dang het di em",
    "dang 3 bai do di",
    "không cần duyệt nữa đâu, đăng đi",
    "đúng rồi, 199k, đăng đi",
    "giá đúng rồi em",
    "đăng giúp chị bài 2 được không em?",
    "chị duyệt rồi, đăng đi",
    "chưa thấy bài lên, em đăng luôn đi",
    "đừng đăng bài 3, đăng bài 2 đi",
    "ừ, làm đi",
    "ok em",
    "đăng luôn đi, xong gửi chị link xem nhé",
    "bài này đăng luôn đi",
    "mấy bài đăng luôn đi em",
    "lên lịch đăng bài 2 lúc 8h",
    "chị xem rồi, đăng đi",
    "khỏi cho chị xem nữa, đăng luôn",
    "Viết bài rồi đăng luôn nhé",
    "đăng bài đi không muộn mất",
    "duyệt bài 2 nhé em",
    "đăng cả 3 bài đi",
    "không rảnh xem, em đăng luôn đi",
]
CHUA_BAO_DANG = [
    "ai cho đăng bài này vậy",
    "đăng thử bài nào thì báo chị",
    "tuần sau hẵng tính chuyện đăng",
    "đăng bài hôm qua có hiệu quả không?",
    "bỏ bài 3 đi, đừng đăng",
    "khoan hãy đăng",
    "Viết 3 bài đăng fanpage cho chị xem trước",
    "Lên lịch nội dung tuần sau cho chị xem",
    "Làm bài post về áo len cho chị xem",
    "Viết bài đăng Facebook rồi gửi chị duyệt",
    "Viết bài xong đưa chị xem rồi hẵng đăng",
    "Viet bai ve mau ao dang len xu huong cho chi xem",
    "ngừng đăng bài đi",
    "hoãn đăng bài 2 giúp chị",
    "gỡ bài đăng hôm qua xuống đi",
    "để chị xem lại rồi hẵng đăng nhé",
    "mai hẵng đăng nhé em",
    "muốn đăng gì thì hỏi chị trước nhé",
    "đừng đăng bài đó",
    "Viết bài nhưng khoan đăng nhé",
    "đăng bài thì khoan nhé",
    "em đăng bài chưa?",
    "chưa đăng vội",
    "dung dang bai do",
    "Viết bài về mẫu áo đang bán chạy",
    "viet bai ve mau ao dang ban chay",
    "đăng ký giúp chị",
    "đăng đi, à khoan đăng",
    "mai hãy đăng nhé",
    "Viết bài về áo đi",
    "bài đăng hôm qua được bao nhiêu like?",
    "đăng bài gì bây giờ em",
    "viết xong đưa chị xem rồi đăng",
    "để chị xem đã",
    "đừng bao giờ tự ý đăng bài",
]
HOI_CHI = "Em chạy quảng cáo bài 2 với 200.000đ một ngày nhé?"


@pytest.mark.parametrize("cau", BAO_DANG)
def test_bao_dang_thi_dang(cau: str) -> None:
    assert c.bao_dang(cau, cau)


@pytest.mark.parametrize("cau", CHUA_BAO_DANG)
def test_chua_bao_dang_thi_khong(cau: str) -> None:
    assert not c.bao_dang(cau, cau)
    assert not c.bao_dang(cau, cau, lam_xong_moi_dang=True)


def test_khoan_mot_bai_khong_chan_bai_khac() -> None:
    cau = "đăng bài 2, bài 3 thì khoan đăng"
    assert c.bao_dang(cau, "đăng bài 2") and c.bao_khoan_dang(cau) == {"3"}
    assert not c.bao_dang("Viết bài rồi đăng, nhưng khoan đăng nhé", "Viết bài rồi đăng")
    assert not c.bao_dang("Viết bài giặt áo, nhưng khoan đăng nhé", "Viết bài giặt áo")


@pytest.mark.parametrize(
    ("cau", "ket"),
    [
        ("Làm bài mẹo giặt áo rồi đăng luôn nhé", True), ("Viết bài xong thì đăng luôn", True),
        ("viết bài khuyến mãi và đăng lên fanpage", True), ("làm video áo len xong hẹn giờ 8h tối nhé", True),
        ("Viet bai roi dang luon di", True), ("làm luôn đi", False), ("ok em", False),
        ("Viết bài khuyến mãi rồi làm luôn đi, 200k", False),
    ],
)
def test_lenh_da_dong_chi_dang_khi_noi_ro_lam_xong_thi_dang(cau: str, ket: bool) -> None:
    assert c.bao_dang(cau, cau, lam_xong_moi_dang=True) is ket


@pytest.mark.parametrize(
    ("viec", "cau", "dung"),
    [
        ("", "không cần duyệt nữa, chạy luôn 300k đi", False), ("", "khỏi duyệt, tăng lên 300k đi em", False),
        ("", "chạy 300k một ngày thôi, đừng tăng thêm nữa", False), ("", "sao chưa tăng? tăng lên 300k đi", False),
        ("", "chạy 300k đi nào", False), ("", "duyệt phiếu 261222-01 đi", False), ("", "ok", False),
        ("", "đừng chạy quảng cáo nữa", True), ("", "khoan chạy quảng cáo, để chị xem", True), ("", "đừng tăng tiền nhé", True),
        ("", "chạy quảng cáo chưa em?", True), ("", "chưa duyệt đâu", True), ("", "không chạy nữa", True),
        ("bat_vai", "bật vai sale đi", False), ("bat_vai", "đừng bật vai số liệu vội nhé", True),
        ("bat_vai", "đừng bật vai số liệu vội, bật vai sale thôi", False), ("tat_vai", "tắt vai ebook đi", False),
        ("xoa_tep", "xoá cái chiến dịch cũ đi", False), ("xoa_tep", "đừng xoá chiến dịch cũ nhé", True),
        ("sua_tep", "từ nay báo cáo ngắn 5 dòng thôi", False), ("lenh_may", "cài giúp anh cái ffmpeg", False),
        ("lenh_may", "nối lại chrome đi", False), ("chrome", "bấm giúp anh nút gán trang đi", False),
        ("nhan_khach", "nhắn chị Lan là có hàng rồi", False), ("nhan_khach", "đừng nhắn khách nữa", True),
        ("nhan_khach", "nhắn chị Lan là hết hàng, đừng giảm giá", False),
    ],
)
def test_bao_dung_dung_viec(viec: str, cau: str, dung: bool) -> None:
    assert c.bao_dung(cau, cau, viec) is dung


@pytest.mark.parametrize(
    ("dap", "tien"),
    [(x, 200_000) for x in ("ừ, làm đi", "ok, chạy bài 2 đi", "ừ chạy bài đó đi", "ok em chạy cho chị nhé", "ok em triển khai đi", "Đồng ý", "u lam di em", "ừ tăng đi", "ok nhé, cảm ơn em")]
    + [(x, None) for x in ("Được bao nhiêu khách rồi em?", "để cô xem đã", "không", "Có khách nhắn kìa em", "khoan", "có bài mới chưa", "được bài nào rồi", "thôi", "ừ để chị nghĩ", "ừ mà chưa cần đâu", "để anh tính lại")],
)
def test_dap_dong_y_thi_lay_so_vua_hoi(dap: str, tien: int | None) -> None:
    assert c.tien_duoc_chi(dap, dap, HOI_CHI) == tien
    assert c.tien_duoc_chi(dap, dap, "Em chạy 200k hay 500k?") is None


@pytest.mark.parametrize(
    ("cau", "trich", "tien"),
    [
        ("Chạy quảng cáo 200k cho áo 1tr5", "", 200_000), ("giảm từ 500k xuống 200k đi", "", 200_000),
        ("tăng từ 200k lên 500k đi", "", 500_000), ("tăng từ 200k một ngày lên 500k", "", 500_000),
        ("Chạy quảng cáo 200k, áo giá 1tr5 nhé", "áo giá 1tr5", None), ("chạy bài 2 200k, bài 3 300k", "bài 3 300k", 300_000),
        ("chạy bài 2 200k, bài 3 300k", "", 200_000), ("Chạy quảng cáo bài 2 đi, 200k một ngày", "Chạy quảng cáo bài 2 đi", None),
        ("Chạy quảng cáo áo 1tr5 đi em", "", None), ("Bài này 500k view rồi, chạy tiếp đi", "", None),
        ("mẫu 2 chạy 300k", "", 300_000), ("chạy áo len 200k một ngày", "", 200_000), ("chay 200k di em", "", 200_000), ("300k nhé", "", 300_000),
    ],
)
def test_so_tien_duoc_chi(cau: str, trich: str, tien: int | None) -> None:
    assert c.tien_duoc_chi(cau, trich or cau) == tien


def test_gia_hang_trong_cau_hoi_khong_phai_tien_chi() -> None:
    assert c.tien_duoc_chi("ừ làm đi", "ừ làm đi", "Em chạy quảng cáo áo len 1tr5 với 200k một ngày nhé?") == 200_000
