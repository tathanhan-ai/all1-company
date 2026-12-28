"""Bộ kỹ năng tư vấn, bán hàng, bán thêm, nhân rộng (docs/37): khung chung cho cả văn phòng, 4 kỹ năng mới của Sale & CSKH,
1 của Leader. Kiểm nối đúng chỗ, phép tính trong tài liệu đúng, luật an toàn không mất khi sửa chữ."""
from __future__ import annotations

import json
import math
import re
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.roster_catalog import KY_NANG_THEM_SAU, get_canonical_role, them_ky_nang_moi

MAU = Path(__file__).resolve().parents[1] / "templates"
SALE = MAU / "modules" / "sale-cskh" / "skills"
MOI_SALE = ("chon-giup-khach", "ban-them-dung-luc", "cham-khach-sau-mua", "luyen-tu-van")


def _doc(p: Path) -> str:
    return p.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def ct() -> str:
    return _doc(MAU / "skills" / "khung-ban-hang" / "cong-thuc-va-bang-tra.md")


# --- Nối vào vai và công ty đang chạy ---------------------------------------------------------------------


def test_vai_co_ky_nang_moi_va_ho_so_khai_dung() -> None:
    assert set(MOI_SALE) <= set(get_canonical_role("sale-cskh")["default_skills"])
    assert "nhan-rong" in get_canonical_role("leader")["default_skills"]
    ho_so = _doc(MAU / "agents" / "sale-cskh.md").split("---")[1]
    assert all(f"  - {k}\n" in ho_so for k in MOI_SALE)
    assert "  - nhan-rong\n" in _doc(MAU / "agents" / "leader.md").split("---")[1]
    danh_muc = _doc(MAU / "modules" / "sale-cskh" / "DANH-MUC-SKILL.md")
    assert all(f"## {k}\n" in danh_muc for k in MOI_SALE)


@pytest.mark.parametrize("vai", ["sale-cskh", "leader"])
def test_cong_ty_dang_chay_nhan_them_ky_nang(tmp_path: Path, vai: str) -> None:
    chuan = list(get_canonical_role(vai)["default_skills"])
    cu = [k for k in chuan if k not in KY_NANG_THEM_SAU[vai]]
    assert len(cu) < len(chuan) and them_ky_nang_moi(vai, cu) == chuan
    assert them_ky_nang_moi(vai, cu[1:]) is None, "chủ đã bớt kỹ năng gốc thì không đụng"
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        OfficeOperationsEngine(store, roster_preset="modular_v5")
        store.conn.execute("UPDATE office_roster SET default_skills_json = ? WHERE slug = ?", (json.dumps(cu), vai))
        store.conn.commit()
        OfficeOperationsEngine(store, roster_preset="modular_v5")
        ra = store.conn.execute("SELECT default_skills_json FROM office_roster WHERE slug = ?", (vai,)).fetchone()[0]
        assert json.loads(ra) == chuan
    finally:
        store.close()


def test_moi_duong_dan_skill_nhac_toi_deu_co_that() -> None:
    co = {p.parent.name for p in MAU.glob("**/skills/*/SKILL.md")}
    for tep in [MAU / "skills" / "khung-ban-hang" / "SKILL.md", MAU / "skills" / "nhan-rong" / "SKILL.md", *(SALE / k / "SKILL.md" for k in MOI_SALE)]:
        chu = _doc(tep)
        for ten in re.findall(r"skill `([a-z0-9-]+)`", chu):
            assert ten in co, (tep.parent.name, ten)
        for duong in re.findall(r"`\.claude/skills/([a-z0-9-]+)/([a-z0-9-]+\.md)`", chu):
            assert (MAU / "skills" / duong[0] / duong[1]).is_file() or (SALE / duong[0] / duong[1]).is_file(), duong


def test_trang_san_pham_co_cho_ghi_bang_moi_them() -> None:
    sp = _doc(MAU / "wiki" / "san-pham.md")
    assert "## 3b. Mời thêm đã duyệt" in sp and "Món chỉ người thật được trả lời" in sp
    assert "3b" in _doc(SALE / "tra-loi-khach-all1" / "SKILL.md") and "3b" in _doc(SALE / "ban-them-dung-luc" / "SKILL.md")


# --- Luật an toàn -------------------------------------------------------------------------------------------


def test_khung_du_10_luat_va_bon_luat_khong_noi() -> None:
    khung = _doc(MAU / "skills" / "khung-ban-hang" / "SKILL.md")
    assert len(re.findall(r"^\d+\. \*\*", khung.split("## 10 luật")[1].split("\n## ")[0], re.MULTILINE)) == 10
    assert "Luật 2, 6, 7, 10 không lớp nào nới được" in khung


def test_tra_loi_khach_giu_cac_chot_da_hoc() -> None:
    tl = _doc(SALE / "tra-loi-khach-all1" / "SKILL.md")
    for chu in (
        "khuyên tới cơ sở y tế đang mở ngay trong tin đầu",
        "không xác nhận có đơn hay không",
        "Mỗi khách chỉ có một câu hỏi còn mở",
        "**Chưa lên đơn** khi khách đã nói thôi",
        "nói thật là trợ lý AI của shop",
        "một món, một lần",
        "hỏi lại một câu kèm cả hai tên và giá",
    ):
        assert chu in tl, chu
    assert "crm_draft_order" in tl and "không nói đã thêm khi chưa xong" in tl


def test_ky_nang_soan_tin_gui_khach_deu_phai_qua_chu() -> None:
    for k in ("chon-giup-khach", "ban-them-dung-luc", "cham-khach-sau-mua"):
        s = _doc(SALE / k / "SKILL.md")
        assert "`can_chu_duyet: có`" in s and "`CHỜ DUYỆT`" in s, k
    assert "Skill này không tự gửi tin nào" in _doc(SALE / "cham-khach-sau-mua" / "SKILL.md")


def test_de_thi_khop_dap_an_va_nguoi_lam_khong_duoc_xem_dap_an() -> None:
    goc = SALE / "luyen-tu-van"
    de = set(re.findall(r"\bCa (\d+)\b", _doc(goc / "de-thi.md")))
    dap = set(re.findall(r"^\| (\d+)(?: ★)? \|", _doc(goc / "dap-an.md"), re.MULTILINE))
    assert "17" in de and de <= dap, (sorted(de), sorted(dap))
    assert "không mở đáp án" in _doc(MAU / "modules" / "sale-cskh" / "DANH-MUC-SKILL.md")


# --- Phép tính trong tài liệu -------------------------------------------------------------------------------


def _vn(so: float) -> str:
    return f"{round(so):,}".replace(",", ".")


def test_lai_gop_va_muc_hoan_chiu_duoc(ct: str) -> None:
    lai = 0.85 * 175_000 - 0.15 * 45_000
    assert _vn(lai) == "142.000" and "= **142.000đ**" in ct
    assert round((0.77 * 175_000 - 0.23 * 45_000) / 1000) == 124 and "khoảng 124.000đ" in ct
    assert round((215_000 - lai) / (215_000 + 45_000) * 100) == 28 and "= **28%**" in ct
    lai_tuoi = 0.85 * 175_000 - 0.15 * (45_000 + 140_000)
    assert _vn(lai_tuoi) == "121.000" and round((215_000 - 121_000) / (215_000 + 235_000) * 100) == 21 and "= **21%**" in ct


def test_gia_don_them_va_so_don_can_co(ct: str) -> None:
    assert (13_500_000 - 9_000_000) / 30 == 150_000 and "= **150.000đ**" in ct
    assert round(2 * math.sqrt(230)) == 30
    for tang, can in ((0.2, 212), (0.3, 99), (0.5, 39), (1.0, 12)):
        # phần thêm n·tang phải lớn hơn 1,96 lần căn(n + n·(1+tang))
        assert abs(1.96**2 * (2 + tang) / tang**2 - can) <= 1.0, (tang, can)
        assert f"| {can} |" in ct


def test_khoang_uoc_luong_o_muc_4_la_khoang_wilson(ct: str) -> None:
    dong = re.findall(r"^\| (20|30|50|100|200|300) \|(.+)\|$", ct, re.MULTILINE)
    assert len(dong) == 6
    for n_chu, o in dong:
        n = int(n_chu)
        for p, chu in zip((0, 0.1, 0.15, 0.2, 0.3, 0.5), (x.strip() for x in o.split("|")), strict=True):
            z = 1.96
            giua = (p + z * z / (2 * n)) / (1 + z * z / n)
            nua = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
            thap, cao = (int(v) for v in chu.split("–"))
            assert abs(thap - max(0.0, giua - nua) * 100) <= 1.0 and abs(cao - (giua + nua) * 100) <= 1.0, (n, p, chu)


def test_von_ket_tang_gia_goi_va_ngay_nhac(ct: str) -> None:
    assert round(15 * (148_000 * 17 + 110_000 * 7) / 1e6) == 49 and "≈ 49 triệu" in ct
    assert round((1 - 142 / 159) * 1000) / 10 == 10.7 and "**10,7%**" in ct
    assert round((3 + 50 * 0.2) / 60 * 100) == 22 and "= **22%**" in ct
    for k, tran in ((0.1, 5), (0.2, 9), (0.5, 20), (1.0, 33)):
        assert round(k * 15_000 / (k * 15_000 + 30_000) * 100) == tran and f"| {tran}% |" in ct
    assert round(25_000 / 0.45 / 1000) == 56 and "**56.000đ**" in ct
    assert 500 / 20 - 3 - 2 == 20 and "**thứ 20**" in ct


# --- Ba lớp kiến thức, không mang dữ liệu khách ----------------------------------------------------------------


def test_phan_chung_khong_mang_dau_vet_khach_that() -> None:
    """Khung chỉ nhận cách làm: không số điện thoại, mã đoạn chat, mã lệnh, mã phiếu của công ty nào."""
    dau_vet = re.compile(r"(?<!\d)0\d{9}(?!\d)|local_[0-9a-f]{8}|\bLC-\d{6}|\bT\d{4}-\d{2}\b|\b\d{6}-\d{2}[a-z]?\b")
    for p in [*(MAU / "skills" / "khung-ban-hang").glob("*.md"), *(MAU / "skills" / "nhan-rong").glob("*.md"), *(q for k in MOI_SALE for q in (SALE / k).glob("*.md"))]:
        assert not dau_vet.findall(_doc(p)), p
