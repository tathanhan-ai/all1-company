"""Thẻ "Truy cập từ xa" trong trang Cài đặt: bật tắt Cloudflare Tunnel (xem `ai_office.tu_xa`).

- `GET  /api/v5/tu-xa`                 trạng thái (không có mã tunnel, không có link kèm mã máy chủ).
- `POST /api/v5/tu-xa/bat`             `{"bat": true|false}`: công tắc; tác vụ AI-Office-TuXa làm theo trong vài giây.
- `POST /api/v5/tu-xa/cau-hinh`        `{"che_do": "quick"|"named", "ten_mien": "...", "ma_tunnel": "..."}`.
- `POST /api/v5/tu-xa/cai-cloudflared` tải cloudflared chính thức (kiểm chữ ký Cloudflare) trong luồng nền.

Đường đổi (POST) đòi mã chủ (`chi_chu`) và cổng 3100 chặn chúng khi yêu cầu đi qua tunnel: chỉ đổi được ngay trên máy
chủ, để không ai tắt hay đổi tunnel từ ngoài vào.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from .. import tu_xa
from .chu_routes import chi_chu

router = APIRouter(prefix="/api/v5/tu-xa", tags=["tu-xa"])

_viec_cai: dict[str, Any] = {"dang_cai": False, "loi": ""}
_khoa_cai = threading.Lock()


def _home(request: Request) -> Path | None:
    return getattr(request.app.state, "ai_office_home", None)


class BatRequest(BaseModel):
    bat: bool


class CauHinhRequest(BaseModel):
    che_do: str = "quick"
    ten_mien: str = ""
    ma_tunnel: str = ""


@router.get("")
def tu_xa_trang_thai(request: Request) -> dict[str, Any]:
    kq = tu_xa.trang_thai(_home(request))
    kq["dang_cai_cloudflared"] = bool(_viec_cai["dang_cai"])
    kq["loi_cai_cloudflared"] = str(_viec_cai["loi"])
    return kq


@router.post("/bat", dependencies=[Depends(chi_chu)])
def tu_xa_bat(req: BatRequest, request: Request) -> dict[str, Any]:
    home = _home(request)
    if req.bat:
        st = tu_xa.trang_thai(home)
        if not st["da_dat_mat_khau"]:
            raise HTTPException(status_code=400, detail="Đặt mật khẩu truy cập từ xa trước khi bật.")
        if not st["cloudflared"]:
            raise HTTPException(status_code=400, detail="Máy chưa có cloudflared: bấm Cài cloudflared trước.")
        if st["che_do"] == "named" and not (st["co_ma_tunnel"] and st["ten_mien"]):
            raise HTTPException(status_code=400, detail="Kiểu tên miền riêng cần cả tên miền và mã tunnel.")
    tu_xa.ghi_cau_hinh(home, tunnel_bat=bool(req.bat))
    return tu_xa_trang_thai(request)


@router.post("/cau-hinh", dependencies=[Depends(chi_chu)])
def tu_xa_cau_hinh(req: CauHinhRequest, request: Request) -> dict[str, Any]:
    home = _home(request)
    if req.che_do not in tu_xa.CHE_DO:
        raise HTTPException(status_code=400, detail="Chọn kiểu tunnel: nhanh (quick) hoặc tên miền riêng (named).")
    doi: dict[str, Any] = {"che_do": req.che_do}
    try:
        if req.ten_mien.strip():
            doi["ten_mien"] = [tu_xa.chuan_ten_mien(req.ten_mien)]
        if req.ma_tunnel.strip():
            tu_xa.ghi_ma_tunnel(home, req.ma_tunnel)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    tu_xa.ghi_cau_hinh(home, **doi)
    return tu_xa_trang_thai(request)


@router.post("/cai-cloudflared", dependencies=[Depends(chi_chu)])
def tu_xa_cai_cloudflared(request: Request) -> dict[str, Any]:
    home = _home(request)
    with _khoa_cai:
        if _viec_cai["dang_cai"]:
            return tu_xa_trang_thai(request)
        _viec_cai.update(dang_cai=True, loi="")

    def _chay() -> None:
        try:
            tu_xa.cai_cloudflared(home)
        except Exception as exc:  # noqa: BLE001 - lỗi nào cũng phải hiện lên thẻ, không làm sập máy chủ
            _viec_cai["loi"] = str(exc)[:300]
        finally:
            _viec_cai["dang_cai"] = False

    threading.Thread(target=_chay, name="cai-cloudflared", daemon=True).start()
    return tu_xa_trang_thai(request)
