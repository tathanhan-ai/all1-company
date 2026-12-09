"""Chủ giao phiếu thẳng cho một vai; báo Trực ban.

Không import office_ops lúc nạp (office_ops là bên gọi); `ops` truyền vào.
"""
from __future__ import annotations

import string
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .memory_store import now_iso
from .phieu_kho import UU_TIEN, tac_gia
from .phieu_tep import ghi_tep_phieu
from .text_vn import nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

LY_DO_DANH_THUC: tuple[str, ...] = ("giao_viec", "binh_luan_chu", "giao_lai", "mo_lai")


def _ma_phieu_con(ops: "OfficeOperationsEngine", cha: str) -> str:
    co = {
        str(r[0])
        for r in ops.conn.execute("SELECT task_code FROM office_tasks WHERE task_code LIKE ?", (f"{cha}_",))
    }
    if not ops.store.is_memory_db:
        tasks_dir = Path(ops.office_root) / "tasks"
        if tasks_dir.is_dir():
            co.update(nfc(f.stem) for f in tasks_dir.glob(f"{cha}?.md"))
    for ch in string.ascii_lowercase:
        if f"{cha}{ch}" not in co:
            return f"{cha}{ch}"
    raise ValueError(f"Phiếu {cha} đã hết chữ cái cho phiếu con (a-z)")


def tao_phieu_cua_chu(
    ops: "OfficeOperationsEngine",
    *,
    tieu_de: str,
    mo_ta: str = "",
    nguoi_nhan: str = "ceo",
    uu_tien: str = "medium",
    du_an_id: int | None = None,
    muc_tieu_id: int | None = None,
    phieu_cha: str | None = None,
    trang_thai: str = "todo",
    han: str = "",
    ngan_sach_vnd: int = 0,
    can_chu_duyet: bool = False,
) -> dict[str, Any]:
    conn = ops.conn
    vai = ops._find_roster_row(nguoi_nhan)
    if vai is None or int(vai["active"]) == 0:
        raise ValueError(
            f"Vai '{nguoi_nhan}' đang TẮT hoặc chưa có — hãy bật bằng lệnh "
            f"/them-nhan-su {nguoi_nhan} hoặc ai-office enable-role {nguoi_nhan}"
        )
    ten = nfc(str(tieu_de or "")).strip()
    if not 1 <= len(ten) <= 200:
        raise ValueError("Tiêu đề phải dài 1 đến 200 ký tự")
    if uu_tien not in UU_TIEN:
        raise ValueError(f"Mức ưu tiên không hợp lệ: {uu_tien}")
    if trang_thai not in ("todo", "backlog"):
        raise ValueError(f"Trạng thái khi tạo phải là todo hoặc backlog, không phải {trang_thai}")
    cha = nfc(phieu_cha).strip() if phieu_cha and str(phieu_cha).strip() else None
    if cha and conn.execute("SELECT 1 FROM office_tasks WHERE task_code = ?", (cha,)).fetchone() is None:
        raise ValueError(f"Không có phiếu cha {cha}")
    goal_title = "việc lẻ"
    if muc_tieu_id is not None:
        m = conn.execute("SELECT ten FROM muc_tieu WHERE id = ?", (muc_tieu_id,)).fetchone()
        if m is None:
            raise ValueError(f"Không có mục tiêu id {muc_tieu_id}")
        goal_title = nfc(str(m["ten"] if hasattr(m, "keys") else m[0]))

    ticket_type = "con" if cha else "le"
    ma = _ma_phieu_con(ops, cha) if cha else ops._generate_task_code()
    nguoi_cham = ops._resolve_v5_reviewer(vai, ticket_type="le", delegator_row=None)
    can_duyet = 1 if (can_chu_duyet or int(ngan_sach_vnd) > 0) else 0
    status = "not_started" if trang_thai == "todo" else "backlog"
    now = now_iso()
    slug = str(vai["slug"])
    with tac_gia(conn, "chu"):
        conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                deadline_str, budget_vnd, ticket_type, parent_task_code,
                mo_ta, uu_tien, du_an_id, muc_tieu_id, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, 'chu', 1, NULL, ?, ?, 'standard_work', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ma, goal_title, ten, slug, nguoi_cham, status, can_duyet,
                nfc(han), int(ngan_sach_vnd), ticket_type, cha,
                nfc(mo_ta), uu_tien, du_an_id, muc_tieu_id, now, now,
            ),
        )
    row = conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    ghi_tep_phieu(Path(ops.office_root), row, ten_phong=nfc(str(vai["department_name"] or "")))
    ops._sync_tasks_markdown()
    if trang_thai == "todo":
        bao_truc_ban(ops, ma, ly_do="giao_viec")
    return {
        "ok": True,
        "task_code": ma,
        "assignee_slug": slug,
        "reviewer_slug": nguoi_cham,
        "status": status,
    }


def bao_truc_ban(ops: "OfficeOperationsEngine", ma: str, *, ly_do: str, noi_dung: str = "") -> int | None:
    from .desktop_bridge import enqueue_web_instruction

    if ly_do not in LY_DO_DANH_THUC:
        raise ValueError(f"Lý do không hợp lệ: {ly_do}")
    conn = ops.conn
    t = conn.execute("SELECT assignee_slug FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    if t is None:
        return None
    vai = ops._find_roster_row(str(t["assignee_slug"]))
    if vai is None or int(vai["active"]) == 0:
        return None
    ten = nfc(str(vai["display_name"]))
    if ly_do == "giao_viec":
        text = f"＠[{ten}] nhận phiếu {ma}, đọc tasks/{ma}.md"
    elif ly_do == "giao_lai":
        text = f"＠[{ten}] nhận phiếu {ma} (được giao lại), đọc tasks/{ma}.md"
    elif ly_do == "mo_lai":
        text = f"＠[{ten}] phiếu {ma} được chủ mở lại, đọc tasks/{ma}.md"
    else:
        text = f"＠[{ten}] chủ vừa bình luận phiếu {ma}: {nfc(noi_dung)[:300]}"
    return enqueue_web_instruction(conn, text, kind="chi_dao", meta={"ma_phieu": ma, "ly_do": ly_do})
