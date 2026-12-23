"""Thẻ "Bot Telegram" trong trang Cài đặt (xem `ai_office.owner_telegram`). Mỗi công ty một bot: máy chủ của công ty nào
thì xem và đổi bot của công ty đó.

- `GET  /api/v5/telegram`          trạng thái (không có mã bot, không có số tài khoản Telegram của chủ).
- `GET  /api/v5/telegram/viec-cho` mọi việc web đang chờ chủ (`viec_cho_chu`), cho bot báo lên điện thoại.
- `POST /api/v5/telegram/cai`      `{"ma": "..."}`: mã bot hoặc nguyên tin của @BotFather; kiểm, lưu, bật, tạo mã ghép.
- `POST /api/v5/telegram/bat`      `{"bat": true|false}`: công tắc; tác vụ AI-Office-Telegram làm theo.
- `POST /api/v5/telegram/ma-ghep`  mã ghép 6 số và liên kết t.me, sống 10 phút.

Ai ghép được Telegram là duyệt được thay chủ, nên đường đổi (POST) đòi mã chủ (`chi_chu`) và cổng 3100 chặn chúng khi
yêu cầu đi qua tunnel, như thẻ Truy cập từ xa.
"""

from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from .. import owner_telegram as tg
from .. import so_duyet
from ..bridges.decision_writer import list_decisions
from ..viec_cho_chu import viec_cho_chu
from .chu_routes import chi_chu

router = APIRouter(prefix="/api/v5/telegram", tags=["telegram"])


def _home(request: Request) -> Path | tg.NhaBot:
    st = request.app.state
    try:
        return tg.nha_bot_cua(st.office_root, getattr(st, "ai_office_home", None))
    except ValueError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


class CaiRequest(BaseModel):
    ma: str


class BatRequest(BaseModel):
    bat: bool


@router.get("")
def telegram_trang_thai(request: Request) -> dict[str, Any]:
    return {"ok": True, **tg.public_status(_home(request))}


@router.get("/viec-cho")
def telegram_viec_cho(request: Request) -> dict[str, Any]:
    st = request.app.state
    return {
        "viec": viec_cho_chu(
            st.ops,
            st.office_root,
            so_duyet.bay_gio(),
            cau_hoi=st.cau_hoi_mo,
            so_tay=st.trang_so_tay,
            quyet_dinh=lambda: list_decisions(st.decisions_file),
        )
    }


@router.post("/cai", dependencies=[Depends(chi_chu)])
def telegram_cai(req: CaiRequest, request: Request) -> dict[str, Any]:
    try:
        kq = tg.cai_bot(req.ma[:4000], _home(request))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "ghep": kq["ghep"], **telegram_trang_thai(request)}


@router.post("/bat", dependencies=[Depends(chi_chu)])
def telegram_bat(req: BatRequest, request: Request) -> dict[str, Any]:
    try:
        tg.dat_cong_tac(req.bat, _home(request))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return telegram_trang_thai(request)


@router.post("/ma-ghep", dependencies=[Depends(chi_chu)])
def telegram_ma_ghep(request: Request) -> dict[str, Any]:
    try:
        return {"ok": True, **tg.new_pair_code(_home(request))}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
