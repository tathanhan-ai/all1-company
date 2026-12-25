"""Bước khởi tạo tự đánh dấu xong khi đã có bằng chứng (`ai_office.buoc_khoi_tao`, docs/36 mục D6).

Mười bước khởi tạo chỉ được đánh dấu khi chủ làm phỏng vấn trên web. Khách làm mọi việc trong đoạn chat thì 17 vai đã chạy mà
web vẫn ghi 0 trên 10 bước, mở lên là bắt thiết lập lại từ đầu; ngay All1 chạy chín ngày cũng còn 7 bước "chờ".

Máy chỉ đánh dấu bước mà kho đã chứng minh, và chỉ bước chưa ai đụng tới (ô bằng chứng còn trống): chủ kéo về "chờ" thì máy không
kéo lại. Bước 6 (bốn bài kiểm hành vi) không có dấu nào trong kho, nên để người đánh dấu. Bước 2 mở lịch giao việc của máy
(`vong_tuan.chua_khoi_tao`), nên bước 1 và 2 chỉ dựa vào lời duyệt của chủ, không dựa vào việc đội tự làm.
"""
from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import TYPE_CHECKING

from .roster_catalog import CORE_ROLE_SLUGS

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

DAU = "Máy ghi: "
TRANG_NEN = 5
NGAY_CHAY_THU, PHIEU_CHAY_THU = 3, 5


def _mot(conn: sqlite3.Connection, cau: str, tham: tuple = ()) -> int:
    try:
        r = conn.execute(cau, tham).fetchone()
    except sqlite3.Error:
        return 0  # kho cũ chưa có bảng
    return int(r[0] or 0) if r is not None else 0


def bang_chung(ops: "OfficeOperationsEngine", root: Path) -> dict[int, str]:
    """{số bước: câu bằng chứng} cho các bước kho đã chứng minh là xong."""
    conn = ops.conn
    ra: dict[int, str] = {}
    trang = _mot(
        conn,
        "SELECT COUNT(DISTINCT subject_key) FROM memories WHERE category = 'canonical_wiki' AND status = 'active' "
        "AND confidence_tier = 'VERIFIED'",
    )
    duyet = _mot(conn, "SELECT COUNT(*) FROM phieu_hoat_dong WHERE loai = 'duyet' AND tac_gia = 'chu' AND den = 'done'")
    duyet += _mot(conn, "SELECT COUNT(*) FROM owner_approvals WHERE hanh_dong = 'dong_y'")
    if trang or duyet:
        cau = " và ".join(x for x in (f"chủ đã duyệt {trang} trang sổ tay" if trang else "", f"{duyet} phiếu, bài" if duyet else "") if x)
        ra[1] = cau if trang else f"chủ đã duyệt {cau}"
        bat = _mot(conn, "SELECT COUNT(*) FROM office_roster WHERE active = 1")
        ra[2] = f"{bat} vai đang bật"
        if (Path(root) / "company.json").is_file():
            ra[3] = "đã có thư mục công ty riêng"
    if trang >= TRANG_NEN:
        ra[4] = f"{trang} trang đã duyệt"
    dau = ", ".join("?" * len(CORE_ROLE_SLUGS))
    if _mot(conn, f"SELECT COUNT(*) FROM trust_ladder WHERE trust_level >= 3 AND agent_slug IN ({dau})", CORE_ROLE_SLUGS) == len(CORE_ROLE_SLUGS):
        ra[5] = "mọi vai lõi đã ở Lv.3"
    xong = _mot(conn, "SELECT COUNT(*) FROM office_tasks WHERE status = 'done'")
    ngay = _mot(conn, "SELECT julianday(MAX(updated_at)) - julianday(MIN(created_at)) FROM office_tasks WHERE status = 'done'")
    if xong >= PHIEU_CHAY_THU and ngay >= NGAY_CHAY_THU:
        ra[7] = f"{xong} phiếu xong trong {ngay} ngày"
    module = _mot(
        conn,
        f"SELECT COUNT(DISTINCT t.assignee_slug) FROM office_tasks t JOIN office_roster r ON r.slug = t.assignee_slug "
        f"WHERE r.active = 1 AND t.status = 'done' AND r.slug NOT IN ({dau})",
        CORE_ROLE_SLUGS,
    )
    if module:
        ra[8] = f"{module} vai module đã có phiếu xong"
    if lich := _mot(conn, "SELECT COUNT(*) FROM danh_thuc WHERE ly_do IN ('lich_tu_chay', 'kiem_tin_khach') AND trang_thai = 'da_nhan'"):
        ra[9] = f"lịch đã gọi đội {lich} lần"
    return ra


def tu_danh_dau(ops: "OfficeOperationsEngine", root: Path) -> list[int]:
    """Đánh dấu các bước còn chờ mà đã có bằng chứng. Trả các bước vừa đánh dấu."""
    cho = {int(b["step_number"]) for b in ops.get_onboarding_progress() if b["status"] == "pending" and not b["evidence"]}
    if not cho:
        return []
    xong = [(so, cau) for so, cau in sorted(bang_chung(ops, root).items()) if so in cho]
    for so, cau in xong:
        ops.update_onboarding_step(so, "done", evidence=f"{DAU}{cau}")
    return [so for so, _ in xong]
