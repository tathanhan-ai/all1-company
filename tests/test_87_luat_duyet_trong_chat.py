from __future__ import annotations

import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def _doc(rel: str) -> str:
    text = (ROOT / rel).read_text(encoding="utf-8")
    assert "\r" not in text
    assert unicodedata.is_normalized("NFC", text)
    return text


def test_luat_mau_noi_duyet_trong_chat():
    luat = _doc("templates/LUAT-CHUNG.md")
    skill = _doc("templates/lifecycle-skills/dang-da-kenh-tu-dong/SKILL.md")
    ceo = _doc("templates/agents/ceo.md")
    for text in (luat, skill):
        assert "Duyệt <mã>" in text
        assert "không tự coi" in text
    assert "Hệ thống duyệt qua chat" in luat
    assert "Hệ thống duyệt qua chat" in skill
    assert "Hệ thống duyệt qua chat" in ceo
    assert "Bác bỏ <mã>" in luat
    assert "đoạn chat khác" in luat
    # câu cũ dặn AI tự ghi lời duyệt
    assert "Khi chủ duyệt: ghi nguyên văn lời duyệt" not in skill
    assert "Lời duyệt chủ gõ hay bấm trong chat chưa mở cổng" not in luat
    assert '| "Duyệt" kèm mã phiếu | Ghi nguyên văn lời duyệt' not in ceo


def test_docs_nhan_duyet_va_tien_do():
    d28 = _doc("docs/28-cai-dat-tai-cho-va-thu-tay.md")
    assert "nhãn DUYỆT" in d28
    d22 = _doc("docs/22-tach-code-va-ban-cai.md")
    assert "Chủ duyệt bằng gõ chữ trong chat" in d22


def test_luat_hen_han_remote_fanpage_va_cach_bao():
    luat = _doc("templates/LUAT-CHUNG.md")
    for cum in ("15 phút", "Remote Control", "nút Đồng ý", "nhãn DUYỆT", "đã nhận, hệ thống sẽ ghi khi em trả lời xong",
                "Sửa <mã>: <lý do>", "Bác bỏ <mã>"):
        assert cum in luat, cum
    ceo = _doc("templates/agents/ceo.md")
    for cum in ('"Duyệt" / "Sửa" / "Bác bỏ" kèm mã phiếu', "đã nhận, hệ thống sẽ ghi khi em trả lời xong"):
        assert cum in ceo, cum
    assert "lựa chọn bấm trong biểu mẫu hỏi đáp không phải lời duyệt" in ceo
    assert "nhãn DUYỆT" in _doc("templates/skills/truc-ban/SKILL.md")
    skill = _doc("templates/lifecycle-skills/dang-da-kenh-tu-dong/SKILL.md")
    assert "Gõ duyệt để đăng" not in skill
    assert "Duyệt <mã phiếu>" in skill and "thẻ Tuần này" in skill


def test_khong_con_cum_dan_ceo_tu_ghi_loi_duyet():
    cu = (
        "CEO ghi nguyên văn lời duyệt vào phiếu",
        "ghi nguyên văn lời duyệt và thời điểm vào mục",
        "Ngay sau khi chủ nói duyệt",
        "ngay sau khi chủ nói duyệt, gọi MCP `approve_wiki_page`",
        "chính CEO đổi trạng thái trang thành `ĐÃ DUYỆT`",
        "chính bạn đổi trạng thái trang thành `ĐÃ DUYỆT`",
        "Chủ duyệt một trang wiki: bạn gọi `approve_wiki_page`",
        "với nguyên văn lời duyệt của chủ",
        "chép nguyên văn lời duyệt của chủ",
        "Gõ duyệt để đăng",
    )
    loi = []
    for p in sorted((ROOT / "templates").rglob("*.md")):
        text = p.read_text(encoding="utf-8")
        loi += [f"{p.relative_to(ROOT)}: {c}" for c in cu if c in text]
    assert not loi, loi


def test_ceo_khong_con_hang_sua_kem_ma_phieu():
    ceo = _doc("templates/agents/ceo.md")
    assert '| "Sửa" kèm mã phiếu |' not in ceo
    assert "nhắc chủ bấm Sửa ở Hộp thư" not in ceo
    assert "Sửa một phiếu đã xong: tạo phiếu mới" in ceo
    assert len((ROOT / "templates/agents/ceo.md").read_bytes()) < 24_000


def test_bieu_mau_khong_dat_lua_chon_duyet():
    import re

    lua_chon = re.compile(r"`(Duyệt[^`<]*)`")
    loi = []
    for p in sorted((ROOT / "templates").rglob("*.md")):
        for so, dong in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if "AskUserQuestion" not in dong and "biểu mẫu" not in dong:
                continue
            loi += [f"{p.relative_to(ROOT)}:{so}: {m}" for m in lua_chon.findall(dong) if m.strip() != "Duyệt"]
    assert not loi, loi



def test_nang_cap_xong_khi_co_loi_duyet_he_thong_ghi():
    skill = _doc("templates/lifecycle-skills/nang-cap/SKILL.md")
    assert "**Xong khi:** chủ nói duyệt." not in skill
    assert "lời duyệt do hệ thống ghi" in skill


def test_duyet_tin_dung_flow_khong_goi_dong_gop():
    """Duyệt tín dụng Google Flow: không có mẫu nào dặn chủ gõ gộp "Duyệt <mã>, tối đa N" trên một dòng (hệ thống
    chỉ nhận trọn dòng `Duyệt <mã>`); trần là số N trên phiếu, chủ gõ thêm dòng riêng `Tối đa M tín dụng` thì lấy số nhỏ hơn."""
    import re

    gop = re.compile(r"Duyệt\s+(?:\d{6}-\d{2}[a-z]?|<mã[^>]*>)\s*,\s*tối đa", re.IGNORECASE)
    loi = []
    for p in sorted((ROOT / "templates").rglob("*.md")):
        for so, dong in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if gop.search(dong) and "không phải lời duyệt" not in dong:
                loi.append(f"{p.relative_to(ROOT)}:{so}")
    assert not loi, loi
    skill = _doc("templates/modules/san-xuat/skills/dung-video-flow/SKILL.md")
    assert "`Tối đa M tín dụng`" in skill
    assert "không phải lời duyệt" in skill
    assert "kèm số tín dụng" not in skill
    assert "lời duyệt đúng mã phiếu kèm số tín dụng" not in _doc("templates/agents/san-xuat.md")
    assert "kèm số tín dụng" not in _doc("templates/modules/san-xuat/DANH-MUC-SKILL.md")
