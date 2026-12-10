"""Phiếu Kẹt cần chủ (`ai_office.can_chu`): thẻ "Cần anh/chị" trên web và hai tiền tố lý do Kẹt.

* `CHO_CHU:` (hoặc `KẸT CHO_CHU`): việc chỉ chủ quyết được (tiền, quyền, đăng nhập, Làn Đỏ, quyết định kinh doanh).
  Vai AI báo, hoặc CEO đánh dấu trên phiếu của vai khác.
* `TAM_THOI:`: lỗi tạm thời của mạng hay dịch vụ ngoài sau khi đã tự thử lại; người gác (`vong_tuan._gac_ket_tam_thoi`)
  tự mở lại sau 30 phút, tối đa 3 lần.

Phiếu cần chủ = phiếu đang Kẹt mà lý do bắt đầu bằng `CHO_CHU`, hoặc CEO không gỡ được (Kẹt do chủ đặt, Kẹt máy chủ đặt
không phải kẹt kỹ thuật tạm thời). Nút "Cho chạy lại" trên web đi đúng đường bình luận của chủ, nên chốt "Kẹt của chủ
chỉ chủ gỡ" giữ nguyên.

Không import office_ops (bên gọi truyền `ops`); `cong_cu_phieu` nhập trong hàm vì module đó nhập module này.
"""
from __future__ import annotations

import re
from typing import TYPE_CHECKING, Any

from .phieu_kho import trang_thai_hien_thi
from .text_vn import nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

# Đúng mã có gạch dưới (câu thường "chờ chủ gửi ảnh" không tính), không phân biệt hoa thường; "KẸT"/"Kẹt:" đứng
# trước cũng được.
_CHO_CHU_RE = re.compile(r"^(?:k[eẹ]t\s*:?\s*)?cho_chu\b", re.IGNORECASE)
_TAM_THOI_RE = re.compile(r"^(?:k[eẹ]t\s*:?\s*)?tam_thoi\b", re.IGNORECASE)
TAC_GIA_CHU = frozenset({"chu", "chuyen_du_lieu"})
LOAI_CAN_CHU = ("chu_dat", "cho_chu", "chi_chu_go")


def _goc(ly: Any) -> str:
    return nfc(str(ly or "")).strip()


def la_cho_chu(ly: Any) -> bool:
    """Lý do Kẹt bắt đầu bằng `CHO_CHU` (hay `KẸT CHO_CHU`, `Kẹt: CHO_CHU`), không phân biệt hoa thường."""
    return bool(_CHO_CHU_RE.match(_goc(ly)))


def la_tam_thoi(ly: Any) -> bool:
    """Lý do Kẹt bắt đầu bằng `TAM_THOI` (lỗi tạm thời của mạng hay dịch vụ ngoài)."""
    return bool(_TAM_THOI_RE.match(_goc(ly)))


def lan_ket_gan_nhat(conn: Any, ma: str) -> Any:
    """Dòng hoạt động của lần vào Kẹt gần nhất (`tu`, `tac_gia`, `tao_luc`), hoặc None."""
    return conn.execute(
        "SELECT tu, tac_gia, tao_luc FROM phieu_hoat_dong WHERE ma_phieu = ? AND den = 'blocked' ORDER BY id DESC LIMIT 1",
        (ma,),
    ).fetchone()


def nguoi_dat_ket(conn: Any, ma: str) -> str:
    hd = lan_ket_gan_nhat(conn, ma)
    return nfc(str(hd["tac_gia"] or "")).strip().lower() if hd is not None else ""


def _ten_vai(ops: "OfficeOperationsEngine") -> dict[str, str]:
    return {str(r["slug"]): nfc(str(r["display_name"])) for r in ops.get_roster(active_only=False)}


def phieu_can_chu(ops: "OfficeOperationsEngine") -> list[dict[str, Any]]:
    """Phiếu đang Kẹt cần chủ, lần Kẹt cũ trước. `loai`: `chu_dat` (chủ đặt), `cho_chu` (lý do CHO_CHU), `chi_chu_go`
    (máy chủ đặt, chỉ chủ gỡ được)."""
    from .cong_cu_phieu import ceo_go_duoc

    conn = ops.conn
    rows = conn.execute("SELECT * FROM office_tasks WHERE status = 'blocked' ORDER BY id").fetchall()
    ten = _ten_vai(ops) if rows else {}
    ket: list[dict[str, Any]] = []
    for r in rows:
        ma = str(r["task_code"])
        ly = nfc(str(r["blocked_reason"] or "")).strip()
        hd = lan_ket_gan_nhat(conn, ma)
        dat = nfc(str(hd["tac_gia"] or "")).strip().lower() if hd is not None else ""
        if dat == "chu":
            loai = "chu_dat"
        elif la_cho_chu(ly):
            loai = "cho_chu"
        elif not ceo_go_duoc(ops, r):
            loai = "chi_chu_go"
        else:
            continue
        nhan = str(r["assignee_slug"] or "")
        ket.append(
            {
                "ma": ma,
                "tieu_de": nfc(str(r["title"] or "")),
                "trang_thai": trang_thai_hien_thi(r)["ma"],
                "nguoi_nhan": nhan,
                "ten_nguoi_nhan": ten.get(nhan, nhan),
                "ly_do_ket": ly,
                "nguoi_dat_ket": dat or "he_thong",
                "ket_luc": str(hd["tao_luc"]) if hd is not None and hd["tao_luc"] else str(r["updated_at"] or ""),
                "loai": loai,
            }
        )
    ket.sort(key=lambda p: (p["ket_luc"], p["ma"]))
    return ket
