"""Danh sách công ty trên máy cho cửa vào chung: công ty nào đang chạy, còn bao nhiêu việc chờ chủ, bật và tạm dừng.

`GET /api/v5/cong-ty` chạy ngoài khoá API và hỏi từng máy chủ qua HTTP: hai máy chủ hỏi nhau trong lúc cùng giữ khoá thì cả
hai cùng đứng. Việc chọn công ty đang xem không nằm ở đây mà ở web (`cuaChung.ts`): nó chỉ là một cookie của trình duyệt.
"""
from __future__ import annotations

import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request

from .. import gac_web, nhieu_cong_ty as nct, so_duyet
from ..bridges.decision_writer import list_decisions
from ..viec_cho_chu import viec_cho_chu
from ..workspace_manager import list_registered_companies
from .chu_routes import chi_chu

router = APIRouter(prefix="/api/v5/cong-ty", tags=["cong-ty"])

NHO_GIAY = 8.0
BIEN_CHAY_RIENG = "AI_OFFICE_CHAY_RIENG"


def chay_rieng() -> bool:
    """Máy chủ này do `start-office.ps1` bật: mỗi công ty một tiến trình, nên không đổi kho của tiến trình đang chạy."""
    return os.environ.get(BIEN_CHAY_RIENG, "").strip() == "1"


@router.get("/viec-cho-so")
def so_viec_cho(request: Request) -> dict[str, Any]:
    """Số việc công ty này đang chờ chủ, để web của công ty khác hiện cạnh tên."""
    st = request.app.state
    de_xuat = [d for d in list_decisions(st.decisions_file) if d.get("state") == "pending"]
    viec = viec_cho_chu(
        st.ops, st.office_root, so_duyet.bay_gio(), cau_hoi=st.cau_hoi_mo, so_tay=st.trang_so_tay, quyet_dinh=lambda: de_xuat
    )
    return {"so": len(viec) + len(de_xuat)}


def _hoi(ct: nct.CongTy) -> tuple[str, bool, int | None]:
    kq = nct.goi(ct, "/api/v5/cong-ty/viec-cho-so", timeout=3.0)
    if kq is not None and isinstance(kq.get("so"), int):
        return ct.ma, True, kq["so"]
    return ct.ma, nct.dang_nghe(ct.cong_core), None  # máy chủ bận thì vẫn là đang chạy, chỉ chưa biết số việc


def danh_sach(request: Request) -> list[dict[str, Any]]:
    st = request.app.state
    nho = getattr(st, "cong_ty_nho", None)
    if nho is not None and time.monotonic() - nho[0] < NHO_GIAY:
        return nho[1]
    so = list_registered_companies()
    chay = nct.dang_chay(so)
    with ThreadPoolExecutor(max_workers=max(1, min(8, len(chay)))) as nhom:
        tra_loi = {ma: (song, viec) for ma, song, viec in nhom.map(_hoi, chay)}
    ds = []
    for ma, e in sorted((so.get("companies") or {}).items()):
        if not isinstance(e, dict):
            continue
        song, viec = tra_loi.get(ma, (False, None))
        ds.append({
            "slug": ma,
            "display_name": str(e.get("display_name") or ma),
            "industry_template": str(e.get("industry_template") or "tong-hop"),
            "chinh": ma == so.get("active_company"),
            "bat": ma in tra_loi,
            "dang_chay": song,
            "viec_cho": viec,
        })
    st.cong_ty_nho = (time.monotonic(), ds)
    return ds


@router.get("")
def cong_ty(request: Request) -> dict[str, Any]:
    return {"ok": True, "chay_rieng": chay_rieng(), "dang_xem": nct.ma_cong_ty(request.app.state.office_root), "cong_ty": danh_sach(request)}


def _loi(exc: Exception) -> HTTPException:
    return HTTPException(status_code=404 if isinstance(exc, KeyError) else 400, detail=str(exc.args[0] if exc.args else exc))


def bat_rieng(ma: str) -> dict[str, Any]:
    """Bật công ty `ma` chạy song song. Tiến trình lên sau vài giây tới một phút; trang web tự hỏi lại."""
    try:
        ct = nct.bat(ma)
    except (KeyError, ValueError) as exc:
        raise _loi(exc) from exc
    if nct.dang_nghe(ct.cong_core) and nct.dang_nghe(ct.cong_web):
        return {"ok": True, "dang_chay": True}
    ket = nct.nho_bat(ma)
    if ket not in ("da_bat", "dang_chay"):
        raise HTTPException(status_code=502, detail=f"Chưa bật được máy chủ của {ct.ten} ({ket}). Bộ gác sẽ thử lại trong vài phút.")
    return {"ok": True, "dang_chay": False}


@router.post("/{ma}/bat", dependencies=[Depends(chi_chu)])
def bat(ma: str, request: Request) -> dict[str, Any]:
    request.app.state.cong_ty_nho = None
    return bat_rieng(ma)


@router.post("/{ma}/tam-dung", dependencies=[Depends(chi_chu)])
def tam_dung(ma: str, request: Request) -> dict[str, Any]:
    """Tạm dừng một công ty song song: ghi sổ rồi tắt đúng máy chủ và web của nó. Dữ liệu và đoạn chat còn nguyên."""
    try:
        nct.tam_dung(ma)
    except (KeyError, ValueError) as exc:
        raise _loi(exc) from exc
    request.app.state.cong_ty_nho = None
    kich_ban = Path(str(list_registered_companies().get("engine_root") or "")) / "deploy" / "windows-vps" / "stop-office.ps1"
    if sys.platform == "win32" and chay_rieng() and kich_ban.is_file():
        subprocess.Popen(
            [gac_web._powershell(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(kich_ban), "-Company", ma],
            stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, creationflags=subprocess.CREATE_NO_WINDOW,
        )
    return {"ok": True}
