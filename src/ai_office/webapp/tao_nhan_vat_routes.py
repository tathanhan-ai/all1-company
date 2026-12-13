"""API /api/v6/tao-nhan-vat: tạo ảnh chân dung nhân vật AI (xem `ai_office.tao_nhan_vat`).

- `GET  ""`        đã có mã Google chưa, giá mỗi lượt, còn bao nhiêu ảnh hôm nay (không bao giờ trả mã).
- `POST /ma`       `{"ma": "..."}`: kiểm với Google rồi lưu; `{"ma": ""}`: bỏ mã. Cổng 3100 chỉ cho làm ngay trên máy chủ.
- `POST /mo-ta`    mô tả viết sẵn để chủ dán vào ứng dụng Gemini (không cần mã, không tốn tiền).
- `POST /anh`      tạo 4 ảnh để chọn; tiền tính vào tài khoản Google của chủ.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from .. import tao_nhan_vat as tnv
from .chu_routes import chi_chu

router = APIRouter(prefix="/api/v6/tao-nhan-vat", tags=["tao-nhan-vat"])


class MaRequest(BaseModel):
    ma: str


class MoTaRequest(BaseModel):
    gioi: str
    tuoi: str
    mo_ta: str = ""
    toc: str = ""
    trang_phuc: str = ""


def _home(request: Request) -> Path | None:
    return getattr(request.app.state, "ai_office_home", None)


# Các đường dưới là hàm thường nên FastAPI chạy ở luồng riêng: chờ Google không làm đứng máy chủ.


@router.get("")
def xem(request: Request) -> dict[str, Any]:
    return {"ok": True, **tnv.trang_thai(_home(request))}


@router.post("/ma", dependencies=[Depends(chi_chu)])
def dat_ma(request: Request, req: MaRequest) -> dict[str, Any]:
    try:
        kq = tnv.cai_ma(req.ma, _home(request)) if req.ma.strip() else tnv.bo_ma(_home(request))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, **kq}


@router.post("/mo-ta", dependencies=[Depends(chi_chu)])
def mo_ta(req: MoTaRequest) -> dict[str, Any]:
    try:
        return {"ok": True, "mo_ta": tnv.viet_mo_ta(req.model_dump())}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/anh", dependencies=[Depends(chi_chu)])
def tao_anh(request: Request, req: MoTaRequest) -> dict[str, Any]:
    try:
        return {"ok": True, **tnv.tao(Path(request.app.state.ops.office_root), req.model_dump(), _home(request))}
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
