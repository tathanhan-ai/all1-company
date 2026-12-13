"""API /api/v6/thu-vien: nhân vật và sản phẩm chủ lưu sẵn cho video Flow.

Đọc thì mở; mọi đường ghi chỉ cho chủ (`chi_chu`). Ảnh tải lên từng tệp một qua `POST /anh` (cổng 3100 nới giới hạn dung
lượng riêng cho đúng đường này), rồi thẻ chỉ gửi tên ảnh.
"""
from __future__ import annotations

import asyncio
import base64
from pathlib import Path
from typing import Any, Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from pydantic import BaseModel

from .. import thu_vien_video as tv
from .chu_routes import chi_chu
from .phieu_routes import _anh_xa_loi

router = APIRouter(prefix="/api/v6/thu-vien", tags=["thu-vien"])


class AnhRequest(BaseModel):
    du_lieu: str  # base64


class NhanVatRequest(BaseModel):
    ten: str | None = None
    gioi: str | None = None
    mien: str | None = None
    giong: str | None = None
    toc: str | None = None
    trang_phuc: str | None = None
    ghi_chu: str | None = None
    loai: str | None = None
    cho_phep: bool | None = None
    mac_dinh: bool | None = None
    anh: str | None = None


class SanPhamRequest(BaseModel):
    ten: str | None = None
    ghi_chu: str | None = None
    anh: list[str] | None = None


def _kho(request: Request) -> tuple[Any, Path]:
    ops = request.app.state.ops
    return ops.conn, Path(ops.office_root)


@router.get("")
def thu_vien(request: Request) -> dict[str, Any]:
    return {"ok": True, **tv.liet_ke(*_kho(request))}


@router.get("/anh")
def xem_anh(request: Request, duong: str) -> FileResponse:
    tim = tv.tim_anh(Path(request.app.state.ops.office_root), duong)
    if tim is None:
        raise HTTPException(status_code=404, detail="Không có ảnh này")
    return FileResponse(
        tim[0],
        media_type=tim[1],
        headers={"X-Content-Type-Options": "nosniff", "Cache-Control": "private, max-age=86400"},
    )


@router.post("/anh", dependencies=[Depends(chi_chu)])
async def tai_anh(request: Request, req: AnhRequest) -> dict[str, Any]:
    """Không đụng SQLite nên chạy ngoài khoá API: ảnh lớn không làm cả web đứng theo."""
    if len(req.du_lieu) > tv.ANH_TOI_DA_BYTE * 4 // 3 + 4:
        raise HTTPException(status_code=400, detail=tv.LOI_ANH_NANG)
    try:
        noi_dung = base64.b64decode(req.du_lieu, validate=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=tv.LOI_LOAI_ANH) from exc
    with _anh_xa_loi():
        return {"ok": True, **await asyncio.to_thread(tv.luu_anh_tam, Path(request.app.state.ops.office_root), noi_dung)}


@router.post("/nhan-vat", dependencies=[Depends(chi_chu)])
def them_nhan_vat(request: Request, req: NhanVatRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return {"ok": True, "the": tv.luu_nhan_vat(*_kho(request), req.model_dump())}


@router.patch("/nhan-vat/{ma}", dependencies=[Depends(chi_chu)])
def sua_nhan_vat(request: Request, ma: int, req: NhanVatRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return {"ok": True, "the": tv.luu_nhan_vat(*_kho(request), req.model_dump(), ma)}


@router.post("/san-pham", dependencies=[Depends(chi_chu)])
def them_san_pham(request: Request, req: SanPhamRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return {"ok": True, "the": tv.luu_san_pham(*_kho(request), req.model_dump())}


@router.patch("/san-pham/{ma}", dependencies=[Depends(chi_chu)])
def sua_san_pham(request: Request, ma: int, req: SanPhamRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return {"ok": True, "the": tv.luu_san_pham(*_kho(request), req.model_dump(), ma)}


@router.post("/{loai}/{ma}/bo", dependencies=[Depends(chi_chu)])
def bo_the(request: Request, loai: Literal["nhan-vat", "san-pham"], ma: int) -> dict[str, Any]:
    with _anh_xa_loi():
        tv.an_the(*_kho(request), loai, ma)
        return {"ok": True}
