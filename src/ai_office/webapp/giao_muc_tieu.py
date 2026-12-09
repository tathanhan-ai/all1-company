"""Giao mục tiêu 6 dòng: dùng chung cho /api/v4/goals/submit và /api/v6/phieu."""
from __future__ import annotations

from typing import Any

from fastapi import HTTPException
from pydantic import BaseModel

from ..channel_outbox import build_ceo_copy_command, enqueue_channel_notification
from ..text_vn import nfc


class SixLineGoalRequest(BaseModel):
    muc_tieu: str
    han: str = "3 ngày"
    ngan_sach_vnd: int = 0
    rang_buoc: str = "Video faceless đúng bộ nhận diện, không hứa thu nhập"
    xong_khi: str = "Đạt >= 8/10 điểm chấm chéo, lên Content Calendar"
    can_toi_duyet: str = "Kịch bản và video cuối trước khi đăng"
    preset_type: str | None = None


def giao_muc_tieu_6_dong(ops: Any, conn: Any, req: SixLineGoalRequest) -> dict[str, Any]:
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
