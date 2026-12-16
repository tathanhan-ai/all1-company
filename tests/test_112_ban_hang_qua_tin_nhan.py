"""16/12/2026: kinh nghiệm bán hàng qua tin nhắn (docs/32) vào bộ khung Sale & CSKH, không kèm dữ liệu khách."""

from __future__ import annotations

import re
from pathlib import Path

from ai_office.roster_catalog import get_canonical_role

REPO = Path(__file__).resolve().parents[1]
SALE = REPO / "templates" / "modules" / "sale-cskh"


def _doc(duong: str) -> str:
    return (REPO / "templates" / duong).read_text(encoding="utf-8")


def test_tra_loi_khach_giu_cac_chot_rut_tu_loi_that() -> None:
    s = _doc("modules/sale-cskh/skills/tra-loi-khach-all1/SKILL.md")
    for chu in ("Đọc **hết các tin khách gửi sau câu trả lời cuối**", "Ngay trước khi gửi, đọc lại tin cuối",
                "không phải là đã trả lời", "Câu hỏi then chốt", "Không mở đường dẫn khách gửi", "cham-khach-im-lang"):
        assert chu in s, chu


def test_nhac_khach_im_lang_phai_co_chu_duyet() -> None:
    s = _doc("modules/sale-cskh/skills/cham-khach-im-lang/SKILL.md")
    assert "Chưa có lời duyệt của chủ thì không nhắc khách nào." in s
    for chu in ("Quá 24 giờ", "đủ 3 lần nhắc", "đồng hồ đếm lại", "Khách nói không mua"):
        assert chu in s, chu
    assert "cham-khach-im-lang" in get_canonical_role("sale-cskh")["default_skills"]
    assert "chủ công ty đã duyệt theo skill `cham-khach-im-lang`" in _doc("LUAT-CHUNG.md")


def test_trang_san_pham_hoi_du_dieu_khach_hay_hoi() -> None:
    s = _doc("wiki/san-pham.md")
    for chu in ("## 1b. Dữ kiện để trả lời khách", "Câu hỏi then chốt", "Đổi ý, huỷ, không nhận", "Xem, thử trước khi trả tiền"):
        assert chu in s, chu


def test_phan_chung_khong_mang_rieng_nganh_quan_ao() -> None:
    """Chủ dự án 16/12: dữ liệu từ một shop quần áo, phần chung phải dùng được cho doanh nghiệp khác."""
    for ten in ("tra-loi-khach-all1", "cham-khach-im-lang", "chung-cat-hoi-thoai"):
        s = _doc(f"modules/sale-cskh/skills/{ten}/SKILL.md").lower()
        for chu in ("cao nặng", "chiều cao", "bảng cỡ", "mặc đẹp", "chất liệu", "váy", "đầm"):
            assert chu not in s, (ten, chu)


def test_moi_mau_nganh_co_mot_tep_tra_loi_khach() -> None:
    mau = {p.stem for p in (REPO / "templates" / "mau-doanh-nghiep").glob("*.md")} - {"README"}
    thu_muc = SALE / "skills" / "tra-loi-khach-all1" / "theo-nganh"
    assert {p.stem for p in thu_muc.glob("*.md")} == mau
    for p in thu_muc.glob("*.md"):
        s = p.read_text(encoding="utf-8")
        for muc in ("Độ tin cậy", "Đích của cuộc trò chuyện", "## Câu hỏi then chốt", "## Nỗi lo hay gặp", "## Nhịp nhắc khách im lặng", "## Không được nói"):
            assert muc in s, (p.name, muc)


def test_cong_ty_tu_chung_cat_tu_tin_nhan_cua_minh() -> None:
    s = _doc("modules/sale-cskh/skills/chung-cat-hoi-thoai/SKILL.md")
    for chu in ("Dưới 30 khách mới", "Phản chứng", "Chủ chưa duyệt thì chưa điều nào được áp dụng", "rieng-cong-ty.md"):
        assert chu in s, chu
    assert "chung-cat-hoi-thoai" in get_canonical_role("sale-cskh")["default_skills"]


def test_khong_co_so_dien_thoai_trong_bo_khung_sale() -> None:
    tep = [*SALE.rglob("*.md"), REPO / "docs" / "32-chung-cat-ban-hang-qua-tin-nhan.md"]
    for p in tep:
        assert not re.search(r"\b0\d{9}\b", p.read_text(encoding="utf-8")), p.name
