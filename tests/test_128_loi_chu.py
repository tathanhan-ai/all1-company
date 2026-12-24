"""Lời chủ chốt thành trí nhớ, sổ tay duyệt theo dòng, quy tắc hiện hành không cắt câu (docs/36 mục 7)."""
from __future__ import annotations

import datetime as dt
from pathlib import Path
from typing import Any

import pytest
from test_120_lenh_chu import CEO, CONTENT, _ai, _ban_ghi, _go, _nha, ops  # noqa: F401

from ai_office import loi_chu as lc
from ai_office import mcp_server, wiki_sync
from ai_office.viec_cho_chu import _dong_moi

SAN_PHAM = """# Sản phẩm

- Chủ trang (`owner_role`): `san-pham-dao-tao`
- Trạng thái: CHƯA DUYỆT
- Cập nhật: 2026-12-20

## 1. Bảng sản phẩm

| Tên | Giá | Cập nhật | Nguồn |
|---|---|---|---|
| Gối cỏ | 159.000đ | 2026-12-20 | File giá |
| Nệm nhỏ | 890.000đ | 2026-12-20 | File giá |

## 2. Chính sách

| Chính sách | Nội dung | Nguồn |
|---|---|---|
| Phí giao gối | 30.000đ | Lời chủ |
| Bảo hành | chưa có dữ liệu | |

## 4. Điều không được nói

- Không nói chữa bệnh.

## Lịch sử duyệt

- chưa có dữ liệu
"""


def _chot(ops, goc: Path, chu: str, truoc: str = "", **kw: Any) -> dict[str, Any]:
    _ban_ghi(goc, *([_ai(truoc)] if truoc else []), _go(chu))
    return lc.chay_cong_cu(ops, {"ma_phien": CEO, "trich": chu, **kw})


def _nho(ops, hoi: str) -> list[str]:
    return [r["content"] for r in ops.store.recall(query=hoi, verified_only=True)["results"]]


def _trang(ops, chu: str = SAN_PHAM, ten: str = "san-pham.md") -> Path:
    p = Path(ops.office_root) / "wiki" / ten
    p.parent.mkdir(exist_ok=True)
    p.write_text(chu, encoding="utf-8")
    return p


def _sua(ops, tep: Path, cu: str, moi: str) -> dict[str, Any]:
    chu = tep.read_text(encoding="utf-8")
    assert chu.count(cu) == 1
    tep.write_text(chu.replace(cu, moi), encoding="utf-8")
    return wiki_sync.ingest_canonical_wiki_page(ops.store, tep, editor_role="san-pham-dao-tao")


# --- ghi lời chủ -----------------------------------------------------------------------------------------------------


def test_chu_chot_la_tra_ra_ngay(ops, _nha) -> None:
    kq = _chot(ops, _nha, "miễn ship gối luôn em", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao, kể cả mua một cái.",
               nhom="gia_chinh_sach")
    assert kq["ok"], kq
    assert any("miễn phí giao" in x and "miễn ship gối luôn em" in x for x in _nho(ops, "phí giao gối"))
    tep = (Path(ops.office_root) / kq["tep"]).read_text(encoding="utf-8")
    assert "“miễn ship gối luôn em”" in tep and kq["ma"] in tep and "Phạm vi:** chung" in tep
    quy_tac = (Path(ops.office_root) / "CURRENT_RULES.md").read_text(encoding="utf-8")
    assert "### Điều chủ đã chốt, đang hiệu lực" in quy_tac and "phí giao gối: Gối cỏ miễn phí giao" in quy_tac


def test_phan_ceo_ghi_them_khong_lan_voi_loi_chu(ops, _nha) -> None:
    kq = _chot(ops, _nha, "tắt câu đó đi", chu_de="câu tự động báo chuyển nhân viên", noi_dung="Tắt câu tự động báo chuyển nhân viên.",
               ghi_them="Ô ở Cài đặt, mục Ca trực. Tồn 999 là số quy ước, giá sàn 99.000đ chưa hỏi chủ.")
    assert kq["ok"], kq
    goc = Path(ops.office_root)
    assert "CEO ghi thêm (không phải lời chủ):** Ô ở Cài đặt" in (goc / kq["tep"]).read_text(encoding="utf-8")
    quy_tac = (goc / "CURRENT_RULES.md").read_text(encoding="utf-8")
    assert "99.000đ" not in quy_tac and f"đọc trước khi làm: `{kq['tep']}`" in quy_tac
    assert "CEO ghi thêm, không phải lời chủ: Ô ở Cài đặt" in _nho(ops, "câu tự động báo chuyển nhân viên")[0]
    assert "ghi_them" in _chot(ops, _nha, "tắt câu đó đi", chu_de="chuyện khác hẳn", noi_dung="x" * 400)["loi"]


def test_loi_moi_dong_loi_cu(ops, _nha) -> None:
    cu = _chot(ops, _nha, "gối thu 30k ship", chu_de="phí giao gối", noi_dung="Gối cỏ thu phí giao 30.000đ.")
    moi = _chot(ops, _nha, "thôi miễn ship gối đi", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")
    assert moi["thay_cho"] == cu["ma"]
    assert not any("30.000đ" in x for x in _nho(ops, "phí giao gối"))
    assert "Hết hiệu lực" in (Path(ops.office_root) / cu["tep"]).read_text(encoding="utf-8")
    assert [r["ma"] for r in lc.dang_hieu_luc(ops.conn)] == [moi["ma"]]


def test_khong_phai_loi_chu_thi_khong_ghi(ops, _nha) -> None:
    _ban_ghi(_nha, _go("hôm nay thế nào em"))
    kq = lc.chay_cong_cu(ops, {"ma_phien": CEO, "trich": "miễn ship hết", "chu_de": "phí giao", "noi_dung": "Miễn phí giao mọi đơn."})
    assert not kq["ok"] and "Không thấy câu này" in kq["loi"]
    assert not lc.chay_cong_cu(ops, {"ma_phien": CONTENT, "trich": "hôm nay thế nào em"})["ok"]


@pytest.mark.parametrize("chu", ["miễn ship gối được không em?", "gối giá 159k đúng không?"])
def test_chu_dang_hoi_thi_chua_phai_chot(ops, _nha, chu) -> None:
    _ban_ghi(_nha, _go(chu))
    kq = lc.chay_cong_cu(ops, {"ma_phien": CEO, "trich": chu.rstrip("?"), "chu_de": "phí giao gối", "noi_dung": "Gối cỏ miễn phí giao."})
    assert not kq["ok"] and "đang hỏi" in kq["loi"]


def test_so_tien_phai_co_trong_loi_chu_hoac_cau_vua_hoi(ops, _nha) -> None:
    dieu = dict(chu_de="giá nệm nhỏ", noi_dung="Nệm nhỏ giá 890.000đ.", nhom="gia_chinh_sach")
    kq = _chot(ops, _nha, "ừ đúng rồi", "Nệm nhỏ bán 980.000đ phải không ạ?", **dieu)
    assert not kq["ok"] and "890.000đ" in kq["loi"]
    assert _chot(ops, _nha, "ừ đúng rồi", "Nệm nhỏ bán 890.000đ phải không ạ?", **dieu)["ok"]
    assert _chot(ops, _nha, "gối 159 nhé", chu_de="giá gối cỏ", noi_dung="Gối cỏ giá 159.000đ.")["ok"]


def test_gan_giong_thi_hoi_lai(ops, _nha) -> None:
    cu = _chot(ops, _nha, "gối thu 30k ship", chu_de="phí giao gối", noi_dung="Gối cỏ thu phí giao 30.000đ.")
    dieu = dict(chu_de="phí giao gối cỏ", noi_dung="Gối cỏ miễn phí giao.")
    kq = _chot(ops, _nha, "miễn ship gối", **dieu)
    assert not kq["ok"] and cu["ma"] in kq["loi"]
    assert _chot(ops, _nha, "miễn ship gối", **dieu, thay_cho=cu["ma"])["thay_cho"] == cu["ma"]
    assert len(lc.dang_hieu_luc(ops.conn)) == 1


def test_dieu_rieng_khong_thanh_gia_chung(ops, _nha) -> None:
    dieu = dict(chu_de="giá gối mua mười cái", noi_dung="Mười gối cỏ tính 125.000đ một cái.")
    assert not _chot(ops, _nha, "125k một cái", **dieu, pham_vi="rieng")["ok"]
    assert _chot(ops, _nha, "125k một cái", **dieu, pham_vi="rieng", ap_dung_cho="khách mua lại ngày 22/12")["ok"]
    assert "125.000đ" not in (Path(ops.office_root) / "CURRENT_RULES.md").read_text(encoding="utf-8")
    assert _nho(ops, "giá gối mười cái")[0].startswith("CHỈ ÁP DỤNG CHO khách mua lại")


def test_chi_ra_cho_con_ghi_dieu_cu(ops, _nha) -> None:
    _trang(ops)
    goc = Path(ops.office_root)
    (goc / "ban-giao" / "chat").mkdir(parents=True)
    (goc / "ban-giao" / "chat" / "mau.md").write_text("Dạ gối cỏ phí giao 30.000đ ạ\n~~phí giao 30.000đ~~\n", encoding="utf-8")
    kq = _chot(ops, _nha, "miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.",
               tim_cu=["Phí giao gối | 30.000đ", "phí giao 30.000đ"])
    assert kq["con_ghi_cu"] == ["wiki/san-pham.md:18", "ban-giao/chat/mau.md:1"]


def test_chu_bo_mot_dieu(ops, _nha) -> None:
    ma = _chot(ops, _nha, "gối thu 30k ship", chu_de="phí giao gối", noi_dung="Gối cỏ thu phí giao 30.000đ.")["ma"]
    assert _chot(ops, _nha, "bỏ cái phí ship gối đi", bo=ma)["ok"]
    assert lc.dang_hieu_luc(ops.conn) == [] and _nho(ops, "phí giao gối") == []


def test_doc_lai_cho_chu_mot_lan(ops, _nha) -> None:
    _chot(ops, _nha, "gối thu 30k ship", chu_de="phí giao gối", noi_dung="Gối cỏ thu phí giao 30.000đ.")
    assert lc.moi_ghi(ops.conn) == ["- phí giao gối: Gối cỏ thu phí giao 30.000đ."] and lc.moi_ghi(ops.conn) == []


def test_het_han_thi_thoi_hieu_luc(ops, _nha) -> None:
    hom_qua = (dt.date.today() - dt.timedelta(days=1)).isoformat()
    _chot(ops, _nha, "giảm 20k tới hôm qua thôi", chu_de="giảm giá gối", noi_dung="Gối cỏ giảm 20.000đ.", het_han=hom_qua)
    assert lc.dang_hieu_luc(ops.conn) == []


def test_vai_ai_khong_tu_ghi_loi_chu(ops) -> None:
    def goi(**kw):
        return mcp_server.dispatch_tool(ops.store, "memory_remember", {"title": "x", "content": "Gối miễn ship", **kw})

    assert not goi(subject_key="chu:phi-giao-goi")["ok"] and not goi(subject_key="wiki:san-pham")["ok"]
    assert not goi(category="chu_chot")["ok"]
    assert goi()["confidence_tier"] == "HYPOTHESIS" and goi(source_ref="https://a.vn/b")["confidence_tier"] == "VERIFIED"


# --- sổ tay duyệt theo dòng ---------------------------------------------------------------------------------------------


@pytest.fixture
def trang(ops) -> Path:
    tep = _trang(ops)
    wiki_sync.ingest_canonical_wiki_page(ops.store, tep)
    wiki_sync.approve_canonical_wiki_page(ops.store, "san-pham.md", approver="Chủ")
    return tep


def test_sua_mot_dong_thi_phan_da_duyet_van_dung_duoc(ops, trang) -> None:
    kq = _sua(ops, trang, "| Nệm nhỏ | 890.000đ |", "| Nệm nhỏ | 790.000đ |")
    assert kq["approval_status"] == "CHƯA DUYỆT" and len(kq["cho_duyet"]) == 1 and "790.000đ" in kq["cho_duyet"][0]
    da_duyet = "\n".join(_nho(ops, "giá gối cỏ"))
    assert "159.000đ" in da_duyet and "790.000đ" not in da_duyet and "890.000đ" in da_duyet
    assert "1 dòng mới, phần còn lại đã được duyệt" in trang.read_text(encoding="utf-8")
    assert "1 dòng mới" in _dong_moi(ops.conn, "san-pham.md") and "790.000đ" in _dong_moi(ops.conn, "san-pham.md")
    wiki_sync.approve_canonical_wiki_page(ops.store, "san-pham.md", approver="Chủ")
    assert any("790.000đ" in x for x in _nho(ops, "giá nệm nhỏ")) and wiki_sync.cac_dong_cho(ops.conn, "san-pham") == []


def test_dong_co_loi_chu_khong_phai_cho(ops, _nha, trang) -> None:
    tep = _chot(ops, _nha, "miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")["tep"]
    kq = _sua(ops, trang, "| Phí giao gối | 30.000đ | Lời chủ |", f"| Phí giao gối | Miễn phí | `{tep}` |")
    assert kq["approval_status"] == "ĐÃ DUYỆT" and kq["cho_duyet"] == []
    chu = trang.read_text(encoding="utf-8")
    assert "Trạng thái: ĐÃ DUYỆT" in chu and "theo điều chủ đã chốt" in chu


def test_muon_nguon_loi_chu_de_doi_gia_khac_thi_van_cho(ops, _nha, trang) -> None:
    tep = _chot(ops, _nha, "miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")["tep"]
    kq = _sua(ops, trang, "| Nệm nhỏ | 890.000đ | 2026-12-20 | File giá |", f"| Nệm nhỏ | 590.000đ | 2026-12-20 | `{tep}` |")
    assert len(kq["cho_duyet"]) == 1


def test_tep_quyet_dinh_ai_tu_viet_khong_tinh(ops, trang) -> None:
    goc = Path(ops.office_root) / "quyet-dinh"
    goc.mkdir(exist_ok=True)
    (goc / "2026-12-24-tu-viet.md").write_text("Chủ bảo miễn ship", encoding="utf-8")
    kq = _sua(ops, trang, "| Phí giao gối | 30.000đ | Lời chủ |", "| Phí giao gối | Miễn phí | `quyet-dinh/2026-12-24-tu-viet.md` |")
    assert len(kq["cho_duyet"]) == 1


def test_doi_ngay_va_doi_cho_khong_phai_cho(ops, trang) -> None:
    kq = _sua(ops, trang, "| Gối cỏ | 159.000đ | 2026-12-20 |", "| Gối cỏ | 159.000đ | 2026-12-24 |")
    assert kq["approval_status"] == "ĐÃ DUYỆT"


def test_bo_dong_thi_phai_hoi(ops, trang) -> None:
    kq = _sua(ops, trang, "- Không nói chữa bệnh.\n", "")
    assert kq["cho_duyet"] == ["Bỏ: - Không nói chữa bệnh."]


def test_kho_ban_cu_lay_lai_ban_da_duyet(ops, trang) -> None:
    """Bản trước đóng bản đã duyệt ngay lần sửa đầu; nâng cấp xong thì bản đó phải hiệu lực lại."""
    ops.conn.execute("UPDATE memories SET status = 'superseded' WHERE subject_key = 'wiki:san-pham'")
    ops.conn.commit()
    chu = trang.read_text(encoding="utf-8").replace("ĐÃ DUYỆT", "CHƯA DUYỆT", 1).replace("890.000đ", "790.000đ")
    trang.write_text(chu, encoding="utf-8")
    wiki_sync.sync_all_wiki_pages(ops.store)
    assert any("890.000đ" in x for x in _nho(ops, "giá nệm nhỏ"))
    assert "790.000đ" in wiki_sync.cac_dong_cho(ops.conn, "san-pham")[0]


def test_trang_chua_duyet_lan_nao_thi_nhu_cu(ops) -> None:
    kq = wiki_sync.ingest_canonical_wiki_page(ops.store, _trang(ops))
    assert kq["confidence_tier"] == "HYPOTHESIS" and _nho(ops, "giá gối cỏ") == []


# --- quy tắc hiện hành, tóm đầu ca -----------------------------------------------------------------------------------------


def test_quy_tac_khong_cat_giua_cau(ops) -> None:
    dai = SAN_PHAM.replace("- Không nói chữa bệnh.", "\n".join(f"- Điều cấm số {i} không được nói với khách hàng." for i in range(400)))
    gon = wiki_sync._rut_gon_trang(dai, 3000)
    assert all(d.endswith((".", "|", ")")) or d.startswith("#") for d in gon.splitlines())
    assert "Còn " in gon.splitlines()[-1] and "Nguồn" not in gon and "Lịch sử" not in gon


def test_o_mau_duoc_dien(ops, _nha) -> None:
    goc = Path(ops.office_root)
    (goc / "CURRENT_RULES.md").write_text(
        "# Q\n\n- **Mục tiêu số 1:** `[Cập nhật sau bước phỏng vấn wiki/ho-so-doanh-nghiep.md]`\n"
        "- **Khách hàng lý tưởng (ICP):** `[Cập nhật từ wiki/khach-hang.md]`\n", encoding="utf-8")
    _trang(ops, "# Hồ sơ\n\n- Trạng thái: CHƯA DUYỆT\n\n## 3. Khách hàng mục tiêu\n\nHộ gia đình.\n\n## 7. Mục tiêu 90 ngày\n\nBán 3.000 đơn.\n",
           "ho-so-doanh-nghiep.md")
    wiki_sync.ingest_canonical_wiki_page(ops.store, goc / "wiki" / "ho-so-doanh-nghiep.md")
    wiki_sync.approve_canonical_wiki_page(ops.store, "ho-so-doanh-nghiep.md")
    chu = (goc / "CURRENT_RULES.md").read_text(encoding="utf-8")
    assert "**Mục tiêu số 1:** Bán 3.000 đơn." in chu and "**Khách hàng lý tưởng (ICP):** Hộ gia đình." in chu


def test_tom_dau_ca_de_loi_chu_len_dau(ops, _nha, trang) -> None:
    _chot(ops, _nha, "miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")
    tom = ops.store.build_startup_brief(max_chars=450)
    assert "phí giao gối: Gối cỏ miễn phí giao." in tom and "còn nữa" in tom
