"""Bộ 15 câu một CEO phải biết ngay, hỏi trên một công ty hư cấu (docs/36 mục 7.1, E11). Chạy ở mỗi bản mới.

Không gọi AI: mỗi câu chỉ được trả lời bằng quy tắc hiện hành và năm mục trí nhớ đầu tiên, đúng những gì một đoạn chat mới thấy.
Câu nào thiếu đáp án, hay còn đưa điều chủ đã đổi, là trí nhớ hỏng."""
from __future__ import annotations

import datetime as dt
from pathlib import Path

import pytest

from ai_office import ban_giao_ca, loi_chu, tri_nho_dem, wiki_sync
from ai_office.memory_store import OfficeMemoryStore

DAU = "- Chủ trang (`owner_role`): `ceo`\n- Trạng thái: CHƯA DUYỆT\n- Cập nhật: 2026-12-01\n\n"
SAN_PHAM = "# Sản phẩm\n\n" + DAU + """## 1. Bảng sản phẩm

| Tên | Giá | Đã gồm |
|---|---|---|
| Bánh mây nhỏ | {gia} | Hộp giấy, nến |
| Bánh mây lớn | 320.000đ | Hộp giấy, nến, dao |

## 2. Chính sách

| Chính sách | Nội dung |
|---|---|
| Phí giao | 30.000đ trong thành phố |
| Đổi trả | Đổi trong 24 giờ nếu bánh móp, tiệm chịu phí |
| Đặt trước | Trước 6 giờ |
"""
THUONG_HIEU = "# Thương hiệu\n\n" + DAU + "## 1. Giọng\n\n- Giọng nhẹ, câu ngắn, không dùng tiếng lóng.\n- Màu chính là xanh rêu.\n"
KENH = "# Kênh và tài nguyên\n\n" + DAU + "## 1. Kênh\n\n| Kênh | Tên hiện | Người giữ |\n|---|---|---|\n| Facebook | Tiệm bánh Mây | Chủ |\n"

# (câu hỏi, phải có, không được có)
CAU = [
    ("giá bánh mây nhỏ", "185.000đ", "150.000đ"),
    ("giá bánh mây lớn", "320.000đ", ""),
    ("phí giao bánh bao nhiêu", "miễn phí giao", ""),
    ("bánh bị móp thì đổi trả thế nào", "24 giờ", ""),
    ("khách phải đặt trước bao lâu", "6 giờ", ""),
    ("tên tiệm khi nhắn khách", "Mây Bakery", "xưng là Tiệm Mây Nhỏ"),
    ("AI được tự nhắn khách tới đâu", "chỉ trả lời câu hỏi giá", ""),
    ("được giảm giá cho khách tối đa bao nhiêu", "không giảm", ""),
    ("điều gì không được nói với khách", "không nói bánh ít đường", ""),
    ("chủ muốn báo cáo lúc nào", "20:30", ""),
    ("chủ thích hỏi thế nào", "một câu một lần", ""),
    ("việc gấp sáng nay là gì", "đơn 12 hộp", ""),
    ("giọng thương hiệu", "câu ngắn", ""),
    ("trang Facebook ai giữ", "Chủ", ""),
    ("lỗi đội hay mắc khi báo giá", "kèm phí giao", ""),
]


@pytest.fixture(scope="module")
def tiem(tmp_path_factory):
    root = tmp_path_factory.mktemp("tiem")
    (root / "wiki").mkdir()
    kho = OfficeMemoryStore(db_path=root / ".memory" / "office_brain.db", office_root=root, enable_neural=False)

    def trang(ten: str, chu: str, duyet: bool = True) -> None:
        tep = root / "wiki" / ten
        tep.write_text(chu, encoding="utf-8")
        wiki_sync.ingest_canonical_wiki_page(kho, tep, editor_role="ceo")
        if duyet:
            wiki_sync.approve_canonical_wiki_page(kho, ten, approver="Chủ")

    for gia in range(140, 185, 5):  # chín lần sửa giá để lại chín bản cũ
        trang("san-pham.md", SAN_PHAM.format(gia=f"{gia}.000đ"), duyet=gia == 150)
    trang("san-pham.md", SAN_PHAM.format(gia="185.000đ"))
    trang("thuong-hieu.md", THUONG_HIEU)
    trang("kenh-tai-nguyen.md", KENH)

    def chot(cau: str, chu_de: str, noi: str, nhom: str, **kw) -> None:
        loi_chu.ghi(kho, trich=cau, chu_noi=cau, chu_de=chu_de, noi_dung=noi, nhom=nhom, **kw)

    chot("xưng Tiệm Mây Nhỏ nhé", "tên tiệm khi nhắn khách", "Nhắn khách thì xưng là Tiệm Mây Nhỏ.", "xung_ho_giong")
    chot("đổi lại, xưng Mây Bakery", "tên tiệm khi nhắn khách", "Nhắn khách thì xưng là Mây Bakery.", "xung_ho_giong")
    chot("miễn phí giao hết đi em", "phí giao bánh", "Mọi đơn bánh được miễn phí giao.", "gia_chinh_sach", tim_cu=["30.000đ trong thành phố"])
    chot("không giảm giá cho ai hết", "giảm giá cho khách", "Không giảm giá, kể cả khách quen.", "gia_chinh_sach")
    chot("AI chỉ trả lời giá với giờ mở cửa thôi", "AI tự nhắn khách tới đâu", "AI chỉ trả lời câu hỏi giá và giờ mở cửa, việc khác chuyển chủ.", "quy_trinh")
    chot("đừng nói ít đường nha", "điều không được nói với khách", "Không nói bánh ít đường, tiệm chưa đo.", "dieu_cam")
    chot("20h30 báo cáo anh", "giờ báo cáo cho chủ", "Báo cáo chủ lúc 20:30 mỗi tối.", "lam_viec_voi_chu")
    chot("hỏi anh từng câu một thôi", "cách hỏi chủ", "Hỏi chủ một câu một lần, kèm lựa chọn.", "lam_viec_voi_chu")
    kho.remember(
        title="Bài học: báo giá", content="Lỗi đội hay mắc khi báo giá: quên nói đã gồm gì. Báo giá thì luôn kèm phí giao và phần đã gồm.",
        subject_key="bai-hoc:bao-gia", category="lesson", source_ref="so-loi", confidence_tier="HYPOTHESIS",
    )
    nay = dt.datetime.now(dt.timezone.utc)
    dong, _ = ban_giao_ca.xet([{"viec": "Việc gấp sáng nay: chốt đơn 12 hộp", "khach_hay_viec": "đơn sinh nhật công ty", "ma": "không có", "han": "09:00 25/12"}], nay)
    kho.save_handoff(department="executive", working_on="Chốt đơn sinh nhật", next_steps="Gọi khách trước 9 giờ", viec_mo=dong)
    tri_nho_dem.gom_ban_cu(kho, nay + dt.timedelta(days=5))
    yield kho, root
    kho.close()


def _thay(kho, root: Path, hoi: str) -> str:
    """Những gì một đoạn chat mới thấy: tóm tắt đầu ca, quy tắc hiện hành, năm mục trí nhớ đầu."""
    nho = "\n".join(r["content"] for r in kho.recall(query=hoi, limit=5)["results"])
    quy_tac = root / "CURRENT_RULES.md"
    return "\n".join([nho, quy_tac.read_text(encoding="utf-8") if quy_tac.is_file() else "", kho.build_startup_brief(department="executive")])


@pytest.mark.parametrize(("hoi", "co", "khong"), CAU, ids=[c[0] for c in CAU])
def test_cau(tiem, hoi: str, co: str, khong: str) -> None:
    thay = _thay(*tiem, hoi)
    assert co.lower() in thay.lower(), thay[:3000]
    assert not khong or khong.lower() not in thay.lower()


def test_dieu_chu_doi_ma_so_tay_chua_sua_thi_dem_soat_ra(tiem) -> None:
    kho, root = tiem
    cau = "\n".join(c for _, c in tri_nho_dem.soat(kho.conn, root))
    assert "miễn phí giao" in cau and "wiki/san-pham.md" in cau
