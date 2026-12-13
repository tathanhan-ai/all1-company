"""Giao mục tiêu 6 dòng: dùng chung cho /api/v4/goals/submit và /api/v6/phieu."""
from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from .. import thu_vien_video
from ..channel_outbox import build_ceo_copy_command, enqueue_channel_notification
from ..phieu_tep import dong_bo_tep_phieu
from ..text_vn import nfc

logger = logging.getLogger(__name__)


class SixLineGoalRequest(BaseModel):
    muc_tieu: str
    han: str = "3 ngày"
    ngan_sach_vnd: int = 0
    rang_buoc: str = "Video faceless đúng bộ nhận diện, không hứa thu nhập"
    xong_khi: str = "Đạt >= 8/10 điểm chấm chéo, lên Content Calendar"
    can_toi_duyet: str = "Kịch bản và video cuối trước khi đăng"
    preset_type: str | None = None


def _danh_thuc_phieu_dang_lam(ops: Any, conn: Any, tasks: list[dict[str, Any]]) -> None:
    """Phiếu vừa tạo đang làm: đánh thức người làm (trigger chỉ chạy khi đổi trạng thái). Phiếu đang chờ phụ thuộc
    nhận `het_bi_chan` khi phiếu trước xong. Đánh thức lỗi không làm hỏng việc giao đã ghi."""
    from .. import hang_viec

    for t in tasks:
        ma = str(t.get("task_code") or "")
        if not ma:
            continue
        try:
            row = conn.execute("SELECT status, assignee_slug FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
            if row is not None and str(row[0]) == "in_progress":
                hang_viec.danh_thuc(ops, str(row[1]), ly_do="giao_viec", ma_phieu=ma)
        except Exception:  # noqa: BLE001
            logger.warning("Không đánh thức được người làm phiếu %s", ma, exc_info=True)


def _gan_video(ops: Any, conn: Any, tasks: list[dict[str, Any]], da_kiem: dict[str, Any]) -> None:
    """Mọi phiếu của mục tiêu dùng chung một lựa chọn; mã gốc là phiếu đầu tiên."""
    cac_ma = [str(t["task_code"]) for t in tasks if t.get("task_code")]
    if not cac_ma:
        return
    chon = thu_vien_video.ma_hoa(thu_vien_video.chup_cho_phieu(Path(ops.office_root), cac_ma[0], da_kiem))
    conn.executemany("UPDATE office_tasks SET video_chon = ? WHERE task_code = ?", [(chon, ma) for ma in cac_ma])
    conn.commit()
    for ma in cac_ma:
        try:
            dong_bo_tep_phieu(ops, ma=ma)
        except Exception:  # noqa: BLE001
            logger.warning("Không sinh lại được tệp sao của phiếu %s", ma, exc_info=True)


def giao_muc_tieu_6_dong(
    ops: Any, conn: Any, req: SixLineGoalRequest, video: dict[str, Any] | None = None
) -> dict[str, Any]:
    da_kiem = None if video is None else thu_vien_video.kiem_chon(conn, Path(ops.office_root), video)
    effective_preset = nfc(req.preset_type or "").strip()
    if not effective_preset:
        if ops.roster_preset == "modular_v5":
            effective_preset = "hierarchical_3tier"
        else:
            fb_row = ops._find_roster_row("facebook-ads")
            fb_active = fb_row is not None and int(fb_row["active"]) == 1
            effective_preset = "growth_video_chain" if fb_active else "core_6_video_chain"
    try:
        res = ops.submit_six_line_goal(
            muc_tieu=req.muc_tieu,
            han=req.han,
            ngan_sach_vnd=req.ngan_sach_vnd,
            rang_buoc=req.rang_buoc,
            xong_khi=req.xong_khi,
            can_toi_duyet=req.can_toi_duyet,
            preset_type=effective_preset,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error", "Invalid 6-line goal"))
    if da_kiem is not None:
        _gan_video(ops, conn, res.get("tasks_created") or [], da_kiem)
    _danh_thuc_phieu_dang_lam(ops, conn, res.get("tasks_created") or [])
    first_task = (res.get("tasks_created") or [{}])[0]
    first_code = str(first_task.get("task_code") or "")
    enqueue_channel_notification(
        conn,
        event_kind="goal_submitted",
        content_text=f"[WEB-CRM] Mục tiêu 6 dòng mới vừa được chủ giao: {nfc(req.muc_tieu)[:140]}",
        meta={"ticket_code": first_code, "preset_type": effective_preset},
    )
    return {
        **res,
        "ceo_copy_command": build_ceo_copy_command(
            f"Mục tiêu 6 dòng mới ({first_code or effective_preset}): {nfc(req.muc_tieu)[:80]}"
        ),
    }
