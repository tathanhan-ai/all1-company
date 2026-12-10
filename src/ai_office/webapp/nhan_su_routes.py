"""API /api/v6: nhân sự, lượt chạy, tổng quan. Đọc thì mở; mọi đường ghi chỉ cho chủ (`chi_chu`)."""
from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from ..hang_viec import CAU_CHAY_NGAY, dang_tam_dung, dat_tam_dung, danh_thuc
from ..luot_chay import don_luot_bi_ngat, liet_ke_luot
from ..nhan_su import lay_nhan_su, liet_ke_nhan_su, tong_quan
from ..text_vn import nfc
from .chu_routes import chi_chu
from .phieu_routes import _anh_xa_loi, _dtos, _ops, _ten_vai

router = APIRouter(prefix="/api/v6", tags=["nhan-su"])


class TamDungRequest(BaseModel):
    tam_dung: bool


def _nhan_su_hoac_404(ops: Any, slug: str) -> dict[str, Any]:
    ns = lay_nhan_su(ops, slug)
    if ns is None:
        raise HTTPException(status_code=404, detail=f"Không có nhân sự {slug}")
    return ns


@router.get("/nhan-su")
def liet_ke(request: Request) -> dict[str, Any]:
    return {"nhan_su": liet_ke_nhan_su(_ops(request))}


@router.get("/nhan-su/{slug}")
def chi_tiet(request: Request, slug: str) -> dict[str, Any]:
    ops = _ops(request)
    ns = _nhan_su_hoac_404(ops, slug)
    ma = ns["slug"]
    rows = ops.conn.execute(
        "SELECT * FROM office_tasks WHERE assignee_slug = ? OR reviewer_slug = ? ORDER BY id DESC LIMIT 10", (ma, ma)
    ).fetchall()
    return {
        "nhan_su": ns,
        "phieu_gan_day": _dtos(ops, rows),
        "luot_chay": liet_ke_luot(ops.conn, ten_vai=_ten_vai(ops), vai=ma, gioi_han=20),
    }


@router.post("/nhan-su/{slug}/tam-dung", dependencies=[Depends(chi_chu)])
def tam_dung(request: Request, slug: str, req: TamDungRequest) -> dict[str, Any]:
    ops = _ops(request)
    ns = _nhan_su_hoac_404(ops, slug)
    with _anh_xa_loi():
        dat_tam_dung(ops, ns["slug"], req.tam_dung)
    return {"ok": True, "nhan_su": _nhan_su_hoac_404(ops, ns["slug"])}


@router.post("/nhan-su/{slug}/chay-ngay", dependencies=[Depends(chi_chu)])
def chay_ngay(request: Request, slug: str) -> dict[str, Any]:
    ops = _ops(request)
    ns = _nhan_su_hoac_404(ops, slug)
    row = ops._find_roster_row(ns["slug"])
    if row is None or int(row["active"]) == 0:
        raise HTTPException(status_code=400, detail="Nhân sự đang tắt")
    if dang_tam_dung(ops.conn, ns["slug"]):
        raise HTTPException(status_code=409, detail="Nhân sự đang tạm dừng")
    with _anh_xa_loi():
        kq = danh_thuc(ops, ns["slug"], ly_do="chay_ngay", noi_dung=CAU_CHAY_NGAY)
    duong = kq["duong"]
    return {
        "ok": True,
        "da_gui": duong in ("vai", "truc_ban"),
        "ly_do_khong_gui": (
            f"Chưa ai nhận: {nfc(str(ns['ten']))} chưa có đoạn chat đang mở." if duong == "chua_ai_nhan" else None
        ),
        # Nút "Mở đoạn chat" trên web: đường mở app trên máy (claude://…/epitaxy/<local_…>), không phải bí mật.
        "link_mo_doan_chat": ns.get("link_doan_chat") if duong == "chua_ai_nhan" else None,
    }


@router.get("/luot-chay")
def luot_chay(
    request: Request, vai: str | None = None, ma_phieu: str | None = None, gioi_han: int = 20
) -> dict[str, Any]:
    ops = _ops(request)
    don_luot_bi_ngat(ops.conn)
    return {
        "luot_chay": liet_ke_luot(
            ops.conn,
            ten_vai=_ten_vai(ops),
            vai=vai or None,
            ma_phieu=ma_phieu or None,
            gioi_han=max(1, min(200, gioi_han)),
        )
    }


@router.get("/tong-quan")
def tong_quan_api(request: Request) -> dict[str, Any]:
    return tong_quan(_ops(request), dem_hop_thu=request.app.state.dem_hop_thu)
