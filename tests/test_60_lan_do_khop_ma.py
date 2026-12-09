"""Test 60: Làn Đỏ — mã quyết định khớp theo token (ranh giới Unicode) ở các ô không phải ô phán quyết."""

from __future__ import annotations

from pathlib import Path

from ai_office.bridges.decision_writer import (
    apply_ceo_decision_to_blackboard,
    enqueue_decision_request,
    list_decisions,
)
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
    # Đủ 6 cột như bộ ghi sinh ra: cổng Làn Đỏ chỉ xét dòng ≥ 6 cột (cùng quy tắc với list_decisions).
    f = _write(tmp_path, "| 2026-12-09 | marketing | 🔴 | `[DEC-001]` *(Mẫu)* Xác nhận bảng giá | A/B | **DUYỆT** (CEO) |\n")
    assert verify_red_lane_approval("DEC-001", f) is True
    assert verify_red_lane_approval("DEC-00", f) is False


def test_ma_rong_khong_duyet(tmp_path: Path) -> None:
    f = _write(tmp_path, "| DEC-001 | marketing | 🔴 | Chạy Ads | A/B | DUYỆT |\n")
    assert verify_red_lane_approval("", f) is False
    assert verify_red_lane_approval("   ", f) is False


def test_ranh_gioi_unicode_khong_khop(tmp_path: Path) -> None:
    f = _write(tmp_path, "| DEC-001đ | marketing | 🔴 | Chạy Ads | A/B | DUYỆT |\n")
    assert verify_red_lane_approval("DEC-001", f) is False


def test_id_chi_o_o_phan_quyet_false(tmp_path: Path) -> None:
    f = _write(tmp_path, "| DEC-002 | marketing | 🔴 | Chạy Ads | A/B | DUYỆT, thay thế DEC-001 |\n")
    assert verify_red_lane_approval("DEC-001", f) is False
    assert verify_red_lane_approval("DEC-002", f) is True


def test_gach_noi_khong_khop(tmp_path: Path) -> None:
    f = _write(tmp_path, "| DEC-001-b | marketing | 🔴 | Chạy Ads | A/B | DUYỆT |\n")
    assert verify_red_lane_approval("DEC-001", f) is False


def test_khong_phan_biet_hoa_thuong(tmp_path: Path) -> None:
    # Hàm ghi viết hoa mã (RED-…-01A) còn bảng lưu mã phiếu con chữ thường (RED-…-01a): phải khớp nhau.
    f = _write(tmp_path, "| DEC-001 | marketing | 🔴 | Chạy Ads | A/B | DUYỆT |\n")
    assert verify_red_lane_approval("dec-001", f) is True
    assert verify_red_lane_approval("dec-00", f) is False


def _hang_doi(tmp_path: Path) -> Path:
    f = tmp_path / "ops" / "DECISIONS.md"
    for did, de_xuat in (
        ("RED-261209-01", "[261209-01] Cha"),
        ("RED-261209-01a", "[261209-01a] Con"),
        ("D-90", "Khác"),
        ("D-9", "Một"),
    ):
        enqueue_decision_request(f, decision_id=did, department="content", proposal=de_xuat)
    return f


def _trang_thai(f: Path) -> dict[str, str]:
    return {x["raw_proposal"]: x["state"] for x in list_decisions(f)}


def test_ghi_duyet_d9_khong_dong_d90(tmp_path: Path) -> None:
    f = _hang_doi(tmp_path)
    assert apply_ceo_decision_to_blackboard(f, decision_id="D-9", action="approve")["ok"]
    tt = _trang_thai(f)
    assert tt["`[D-9]` Một"] == "approved"
    assert tt["`[D-90]` Khác"] == "pending"
    assert verify_red_lane_approval("D-9", f) is True
    assert verify_red_lane_approval("D-90", f) is False


def test_ghi_duyet_cha_khong_dong_con(tmp_path: Path) -> None:
    f = _hang_doi(tmp_path)
    assert apply_ceo_decision_to_blackboard(f, decision_id="RED-261209-01", action="approve")["ok"]
    tt = _trang_thai(f)
    assert tt["`[RED-261209-01]` [261209-01] Cha"] == "approved"
    assert tt["`[RED-261209-01A]` [261209-01a] Con"] == "pending"
    assert verify_red_lane_approval("RED-261209-01", f) is True
    assert verify_red_lane_approval("RED-261209-01a", f) is False
    assert verify_red_lane_approval("RED-261209-01A", f) is False


def test_phieu_con_da_duyet_thi_verify_true(tmp_path: Path) -> None:
    f = _hang_doi(tmp_path)
    # Mã trong bảng office_tasks là chữ thường (RED-261209-01a); hàm ghi viết hoa.
    assert apply_ceo_decision_to_blackboard(f, decision_id="RED-261209-01a", action="approve")["ok"]
    assert verify_red_lane_approval("RED-261209-01a", f) is True
    assert verify_red_lane_approval("RED-261209-01", f) is False


def test_ghi_khong_khop_ma_chi_o_o_phan_quyet(tmp_path: Path) -> None:
    f = _write(tmp_path, "| `2026-12-09` | `content` | Làn Đỏ | Bài A | A/B | *(Chờ CEO duyệt)* xem DEC-777 |\n")
    assert apply_ceo_decision_to_blackboard(f, decision_id="DEC-777", action="approve")["ok"] is False
    assert verify_red_lane_approval("DEC-777", f) is False


def test_yeu_cau_moi_khong_bi_coi_la_trung_ma_chuoi_con(tmp_path: Path) -> None:
    # Đề xuất đã nhắc `D-10` thì yêu cầu mới cho `D-1` vẫn phải được gắn mã `[D-1]` (không khớp chuỗi con).
    f = tmp_path / "ops" / "DECISIONS.md"
    enqueue_decision_request(f, decision_id="D-1", department="content", proposal="Xin duyệt theo D-10 cũ")
    assert "`[D-1]` Xin duyệt theo D-10 cũ" in f.read_text(encoding="utf-8")
    # Đề xuất đã có mã trọn vẹn thì không gắn thêm lần nữa.
    enqueue_decision_request(f, decision_id="D-2", department="content", proposal="Chạy D-2 nhé")
    assert "`[D-2]`" not in f.read_text(encoding="utf-8")
