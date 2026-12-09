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
