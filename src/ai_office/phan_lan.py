"""Phiếu nào phải chờ chủ, phiếu nào đạt chấm chéo là xong (`ai_office.phan_lan`, docs/36 mục 3).

Trước 24/12/2026 mọi phiếu ở Lv.1 đến Lv.3 đều chờ chủ. Một công ty mới có 97 cặp vai và kỹ năng, cặp nào cũng cần 10
phiếu đạt liền mới được xét nới, nên thật ra là phiếu nào cũng chờ: 30 trên 30 phiếu của một khách, 20 phiếu nằm trên web
mà chủ không mở. Chủ dự án chốt ngày 24/12/2026: việc nội bộ đạt chấm chéo là xong; tám Làn Đỏ vẫn chờ chủ.

Chốt thật nằm ở hành động (đăng bài, nhắn khách, chi tiền, sửa luật đều có cửa riêng ở hook và máy chủ), không ở tờ phiếu.
Phần này chỉ thêm một lưới nữa: phiếu ghi là việc thường mà tên phiếu bảo đưa ra ngoài, giảm giá hay xoá thì máy tự xếp vào
Làn Đỏ, không dựa vào nhãn do AI ghi.
"""
from __future__ import annotations

import re
import sqlite3
from typing import Any

from .text_vn import nfc

KHOA_VIEC_NOI_BO = "duyet_viec_noi_bo"
CHAM_CHEO, CHU = "cham_cheo", "chu"  # đạt chấm chéo là xong | chủ duyệt từng phiếu như trước

# Tám Làn Đỏ: chỉ chủ quyết. `office_ops.RED_LANE_HARD_CAPPED_ACTIONS` là chính bộ này.
LAN_DO: frozenset[str] = frozenset(
    {
        "spend_money",
        "change_ads_budget",
        "refund_or_discount",
        "delete_data_or_change_bank",
        "unapproved_customer_promise",
        "publish_live_production",
        "modify_rules_agents_skills",
        "use_real_person_likeness_or_quote",
    }
)

PHIEU_DAT_SAU_SU_CO = 3  # sau một lỗi tới khách hay một phiếu trượt cả hai vòng, chừng này phiếu đạt liền thì thôi xét kỹ
LY_DO_SU_CO = "Kỹ năng này vừa có sự cố: chủ duyệt tới khi đạt {n} phiếu liền."
LY_DO_NOI_BO = "Việc nội bộ: đạt chấm chéo là xong, chủ đọc trong báo cáo và sửa lúc nào cũng được."


def vua_co_su_co(row: Any) -> bool:
    """Cầu chì: dòng tin cậy (của kỹ năng hay của vai) ghi một sự cố mà từ đó chưa đủ số phiếu đạt liền."""
    if row is None or "last_demotion_reason" not in row.keys() or not str(row["last_demotion_reason"] or "").strip():
        return False
    return int(row["consecutive_pass_streak"] or 0) < PHIEU_DAT_SAU_SU_CO


def la_lan_do(hanh_dong: Any, tien_vnd: Any = 0) -> bool:
    return str(hanh_dong or "") in LAN_DO or int(tien_vnd or 0) > 0


def viec_noi_bo_cho_ai(conn: sqlite3.Connection) -> str:
    """Cài đặt của chủ. Chưa đặt, đặt chữ lạ hay kho cũ chưa có bảng thì theo mặc định: đạt chấm chéo là xong."""
    try:
        r = conn.execute("SELECT gia_tri FROM owner_settings WHERE khoa = ?", (KHOA_VIEC_NOI_BO,)).fetchone()
    except sqlite3.Error:
        return CHAM_CHEO
    return CHU if r is not None and str(r[0]) == CHU else CHAM_CHEO


def dat_viec_noi_bo(conn: sqlite3.Connection, gia_tri: str) -> str:
    if gia_tri not in (CHAM_CHEO, CHU):
        raise ValueError(f"Chỉ nhận {CHAM_CHEO} hoặc {CHU}.")
    return dat_cai_dat(conn, KHOA_VIEC_NOI_BO, gia_tri)


def dat_cai_dat(conn: sqlite3.Connection, khoa: str, gia_tri: str) -> str:
    conn.execute("CREATE TABLE IF NOT EXISTS owner_settings (khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL DEFAULT '')")
    conn.execute(
        "INSERT INTO owner_settings (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (khoa, gia_tri),
    )
    conn.commit()
    return gia_tri


# Những việc này đã có cửa riêng: bài chỉ hẹn giờ khi chủ đồng ý đúng bản đó, tin khách chỉ gửi theo skill chủ đã duyệt.
_VAI_CO_CUA = frozenset({"dang-bai"})
_SKILL_CO_CUA = frozenset({"tra-loi-khach-all1", "cham-khach-im-lang", "hen-gio-business-suite"})

_CON_LA_NHAP = re.compile(
    r"\b(soạn|viết|nháp|bản thảo|đề xuất|phương án|kế hoạch|lên lịch|nghiên cứu|phân tích|tổng hợp|gom|chạy thử|kiểm tra|soát"
    r"|chưa (?:gửi|đăng|bật|chạy|xoá|xóa)|không (?:gửi|đăng|bật|chạy|xoá|xóa))\b"
)
# Động từ phải mở đầu tên phiếu hoặc mở đầu một vế: "Đăng bài 2", "Sửa ảnh rồi đăng", không phải "Soát bài đăng".
_DAU_VE = r"(?:^|[:,;.\-–(]\s*|\b(?:và|rồi|xong|sau đó)\s+)"
_RA_NGOAI: tuple[tuple[str, re.Pattern[str]], ...] = (
    ("publish_live_production", re.compile(
        _DAU_VE + r"(?:đăng(?! nhập| ký| kí)|xuất bản|phát hành|gỡ bài|bỏ ghim|hẹn giờ đăng"
        r"|(?:bật|tắt|chạy) (?:\d+ )?(?:chuỗi|luồng|tin tự động|chatbot|bot)"
        r"|(?:gửi|nhắn)(?: tin)?(?: lại| hàng loạt)?(?: cho)? khách)\b"
    )),
    ("change_ads_budget", re.compile(
        _DAU_VE + r"(?:(?:bật|tắt|chạy|tăng|giảm|dừng) (?:quảng cáo|chiến dịch|ngân sách|ads))\b"
    )),
    ("refund_or_discount", re.compile(
        _DAU_VE + r"(?:giảm giá|hoàn tiền|chiết khấu|tặng (?:quà|voucher|mã)|báo giá (?!.*\b(?:mẫu|bảng)\b).*\bkhách)\b"
    )),
    ("delete_data_or_change_bank", re.compile(
        _DAU_VE + r"(?:xo[áa]|xóa) (?:hẳn |hết |toàn bộ )?(?:dữ liệu|bài|khách|đơn|tài khoản|thư mục|trang)\b"
    )),
)


def lan_do_theo_ten(ten: Any, *, vai: Any = "", skill: Any = "") -> str | None:
    """Loại Làn Đỏ mà tên phiếu nói rõ là sẽ làm, hoặc None khi là việc nội bộ hay việc đã có cửa riêng."""
    chu = " ".join(nfc(str(ten or "")).lower().split())
    if not chu or str(vai or "") in _VAI_CO_CUA or str(skill or "") in _SKILL_CO_CUA or _CON_LA_NHAP.search(chu):
        return None
    return next((loai for loai, mau in _RA_NGOAI if mau.search(chu)), None)
