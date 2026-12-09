"""Test 60: Làn Đỏ — mã quyết định phải khớp đúng cả ô, không khớp chuỗi con."""

from __future__ import annotations

from pathlib import Path

from ai_office.security import verify_red_lane_approval

HEADER = (
    "| Mã | Phòng | Làn | Đề xuất | Phương án | Quyết định CEO |\n"
    "| :--- | :--- | :-: | :--- | :--- | :--- |\n"
)


def _write(tmp_path: Path, body: str) -> Path:
    f = tmp_path / "DECISIONS.md"
    f.write_text(HEADER + body, encoding="utf-8")
    return f


def test_khong_khop_chuoi_con(tmp_path: Path) -> None:
    f = _write(tmp_path, "| D-90 | marketing | 🔴 | Chạy Ads | A/B | DUYỆT |\n")
    assert verify_red_lane_approval("D-9", f) is False
    assert verify_red_lane_approval("D-90", f) is True


def test_o_co_dau_backtick(tmp_path: Path) -> None:
    f = _write(tmp_path, "| `RED-261209-01` | content | 🔴 | Đăng bài | A/B | DUYỆT |\n")
    assert verify_red_lane_approval("RED-261209-01", f) is True


def test_cho_duyet_van_false(tmp_path: Path) -> None:
    f = _write(tmp_path, "| RED-261209-02 | content | 🔴 | Đăng bài | A/B | CHỜ DUYỆT |\n")
    assert verify_red_lane_approval("RED-261209-02", f) is False


def test_ma_trong_o_dai_khop_theo_token(tmp_path: Path) -> None:
    f = _write(tmp_path, "| `[DEC-001]` *(Mẫu)* Xác nhận bảng giá | A/B | **DUYỆT** (CEO) |\n")
    assert verify_red_lane_approval("DEC-001", f) is True
    assert verify_red_lane_approval("DEC-00", f) is False
