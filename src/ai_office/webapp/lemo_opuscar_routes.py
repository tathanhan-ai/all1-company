"""Route web cho nút cài kỹ năng phim phong cách Lemo-Opuscar (docs/26).

Phiên gốc gắn vào máy chủ web trong `create_app`:

    from .lemo_opuscar_routes import router as lemo_opuscar_router
    app.include_router(lemo_opuscar_router)

- `GET  /api/v5/ky-nang-ngoai/lemo-opuscar`      trạng thái: đã cài chưa, điều khoản, việc cài đang chạy, nhật ký.
- `POST /api/v5/ky-nang-ngoai/lemo-opuscar/cai`  `{"dong_y": true, "nguoi": "<tên>"}`: cài trong luồng nền.
  Thiếu `dong_y: true` thì trả 400: chỉ chủ doanh nghiệp bấm Đồng ý trên thẻ mới cài.
"""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from .. import lemo_opuscar
from .chu_routes import chi_chu

router = APIRouter(prefix="/api/v5/ky-nang-ngoai/lemo-opuscar", tags=["ky-nang-ngoai"])


class CaiLemoOpuscarRequest(BaseModel):
    dong_y: bool = False
    nguoi: str = ""


@router.get("")
def lemo_opuscar_trang_thai(request: Request) -> dict[str, Any]:
    return lemo_opuscar.status(request.app.state.office_root)


@router.post("/cai", dependencies=[Depends(chi_chu)])
def lemo_opuscar_cai(req: CaiLemoOpuscarRequest, request: Request) -> dict[str, Any]:
    if req.dong_y is not True:
        raise HTTPException(status_code=400, detail="Cần chủ doanh nghiệp đồng ý điều khoản của LemoLab trước khi cài.")
    try:
        viec = lemo_opuscar.start_install(request.app.state.office_root, dong_y=True, nguoi=req.nguoi[:120])
    except (FileNotFoundError, PermissionError, RuntimeError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    return {"ok": True, "viec": viec}
