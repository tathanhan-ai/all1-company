"""API /api/v6: phiếu việc kiểu Paperclip, bình luận, hoạt động, dự án, mục tiêu, thống kê.

Đọc thì mở; mọi đường ghi chỉ cho chủ (`chi_chu`).
"""
from __future__ import annotations

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from ..can_chu import phieu_can_chu
from ..du_an_muc_tieu import (
    lay_du_an,
    liet_ke_du_an,
    liet_ke_muc_tieu,
    muc_tieu_theo_goal_title,
    tao_du_an,
    tao_muc_tieu,
)
from ..luot_chay import don_luot_bi_ngat, phieu_dang_chay
from ..memory_store import now_iso
from ..phieu_giao import (
    BuocKhongHopLe,
    doi_nguoi_nhan_cua_chu,
    doi_trang_thai_cua_chu,
    kiem_doi_trang_thai,
    liet_ke_binh_luan,
    liet_ke_hoat_dong,
    tao_phieu_cua_chu,
    them_binh_luan,
)
from ..phieu_kho import UU_TIEN, phieu_dto, tac_gia, thong_ke_14_ngay, trang_thai_hien_thi
from ..phieu_tep import dong_bo_tep_phieu
from ..text_vn import fold_vn, nfc
from ..thu_vien_video import doi_chon_cua_phieu
from .chu_routes import chi_chu
from .giao_muc_tieu import SixLineGoalRequest, giao_muc_tieu_6_dong

router = APIRouter(prefix="/api/v6", tags=["phieu"])
logger = logging.getLogger(__name__)

TOI_DA_PHIEU = 500


class VideoChonRequest(BaseModel):
    """Nhân vật, sản phẩm chủ chọn trong thư viện cho video Flow. Không chọn và không bấm ô Không có: đội đề xuất."""

    nhan_vat: list[int] = []
    khong_nguoi: bool = False
    san_pham: list[int] = []
    khong_san_pham: bool = False


class TaoPhieuRequest(BaseModel):
    tieu_de: str
    mo_ta: str = ""
    nguoi_nhan: str = "ceo"
    uu_tien: str = "medium"
    du_an_id: int | None = None
    muc_tieu_id: int | None = None
    phieu_cha: str | None = None
    trang_thai: str = "todo"
    sau_dong: SixLineGoalRequest | None = None
    han: str = ""
    # Ô "CEO hỏi lại cho rõ trước khi làm": máy chủ ghi lời dặn đầu mô tả và `hoi_lai_truoc: có` trong tệp phiếu.
    hoi_lai: bool = False
    video: VideoChonRequest | None = None


class SuaPhieuRequest(BaseModel):
    tieu_de: str | None = None
    mo_ta: str | None = None
    uu_tien: str | None = None
    nguoi_nhan: str | None = None
    du_an_id: int | None = None
    muc_tieu_id: int | None = None
    trang_thai: str | None = None


class BinhLuanRequest(BaseModel):
    noi_dung: str
    mo_lai: bool = False


class TaoDuAnRequest(BaseModel):
    ten: str
    mau: str = ""
    mo_ta: str = ""
    thu_muc: str = ""
    trang_thai: str = "in_progress"


class TaoMucTieuRequest(BaseModel):
    ten: str
    mo_ta: str = ""


CAU_LOI_TEP = "Máy chủ chưa ghi được tệp phiếu (tệp đang mở ở chương trình khác hoặc thiếu quyền). Thử lại sau ít phút."


@contextmanager
def _anh_xa_loi() -> Iterator[None]:
    try:
        yield
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc.args[0]) if exc.args else "Không tìm thấy") from exc
    except BuocKhongHopLe as exc:
        raise HTTPException(status_code=409, detail=str(exc)) from exc
    except OSError as exc:
        if isinstance(exc, PermissionError) and exc.errno is None:
            # Luật nghiệp vụ của chính máy chủ (ví dụ luật giao việc 2 tầng), câu tiếng Việt: giữ nguyên lời.
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        # Lỗi hệ điều hành (tệp bị khoá, thiếu quyền, đầy ổ): câu chung tiếng Việt, không lộ chữ tiếng Anh thô.
        raise HTTPException(status_code=500, detail=CAU_LOI_TEP) from exc


def _ten_vai(ops: Any) -> dict[str, str]:
    return {str(r["slug"]): nfc(str(r["display_name"])) for r in ops.get_roster(active_only=False)}


def _dem(conn: Any, sql: str) -> dict[str, int]:
    return {str(r[0]): int(r[1]) for r in conn.execute(sql).fetchall()}


def _dtos(ops: Any, rows: list[Any]) -> list[dict[str, Any]]:
    conn = ops.conn
    don_luot_bi_ngat(conn)
    dang_chay = phieu_dang_chay(conn)
    ten_vai = _ten_vai(ops)
    bl = _dem(conn, "SELECT ma_phieu, COUNT(*) FROM phieu_binh_luan GROUP BY ma_phieu")
    con = _dem(
        conn,
        "SELECT parent_task_code, COUNT(*) FROM office_tasks WHERE parent_task_code IS NOT NULL GROUP BY parent_task_code",
    )
    return [
        phieu_dto(
            r,
            ten_vai=ten_vai,
            so_binh_luan=bl.get(str(r["task_code"]), 0),
            so_viec_con=con.get(str(r["task_code"]), 0),
            dang_chay=str(r["task_code"]) in dang_chay,
            office_root=ops.office_root,
        )
        for r in rows
    ]


def _dto_mot(ops: Any, ma: str) -> dict[str, Any]:
    row = ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    if row is None:
        raise KeyError(f"Không có phiếu {ma}")
    return _dtos(ops, [row])[0]


def _ops(request: Request) -> Any:
    return request.app.state.ops


@router.get("/phieu")
def liet_ke_phieu(
    request: Request,
    trang_thai: str | None = None,
    nguoi_nhan: str | None = None,
    uu_tien: str | None = None,
    du_an_id: int | None = None,
    muc_tieu_id: int | None = None,
    q: str | None = None,
) -> dict[str, Any]:
    ops = _ops(request)
    ops.sync_markdown_task_tickets()
    dk: list[str] = []
    args: list[Any] = []
    for cot, val in (
        ("assignee_slug", nguoi_nhan),
        ("uu_tien", uu_tien),
        ("du_an_id", du_an_id),
        ("muc_tieu_id", muc_tieu_id),
    ):
        if val not in (None, ""):
            dk.append(f"{cot} = ?")
            args.append(val)
    sql = "SELECT * FROM office_tasks" + (" WHERE " + " AND ".join(dk) if dk else "") + " ORDER BY id DESC"
    rows = ops.conn.execute(sql, args).fetchall()
    if trang_thai:
        rows = [r for r in rows if trang_thai_hien_thi(r)["ma"] == trang_thai]
    if q and q.strip():
        k = fold_vn(nfc(q)).lower().strip()
        rows = [r for r in rows if k in fold_vn(f"{r['task_code']} {r['title']}").lower()]
    return {"phieu": _dtos(ops, rows[:TOI_DA_PHIEU])}


@router.get("/phieu/{ma}")
def lay_phieu(request: Request, ma: str) -> dict[str, Any]:
    ops = _ops(request)
    with _anh_xa_loi():
        dto = _dto_mot(ops, ma)
    con = ops.conn.execute("SELECT * FROM office_tasks WHERE parent_task_code = ? ORDER BY id", (ma,)).fetchall()
    return {"phieu": dto, "viec_con": _dtos(ops, con)}


@router.post("/phieu", dependencies=[Depends(chi_chu)])
def tao_phieu(request: Request, req: TaoPhieuRequest) -> dict[str, Any]:
    ops = _ops(request)
    conn = ops.conn
    video = None if req.video is None else req.video.model_dump()
    with _anh_xa_loi():
        if req.sau_dong is not None:
            if req.nguoi_nhan != "ceo":
                raise ValueError("Giao kèm 6 dòng chỉ dành cho CEO")
            if req.hoi_lai:
                raise ValueError("Mục tiêu 6 dòng đã đủ ý: bỏ ô CEO hỏi lại, hoặc giao việc thường")
            res = giao_muc_tieu_6_dong(ops, conn, req.sau_dong, video=video)
            muc_tieu_id = muc_tieu_theo_goal_title(conn, req.sau_dong.muc_tieu)
            ma_phieu = [str(t["task_code"]) for t in res.get("tasks_created") or [] if t.get("task_code")]
            if muc_tieu_id is not None:
                for ma in ma_phieu:
                    conn.execute("UPDATE office_tasks SET muc_tieu_id = ? WHERE task_code = ?", (muc_tieu_id, ma))
                conn.commit()
            return {"ok": True, "loai": "muc_tieu", "ma_phieu": ma_phieu, "muc_tieu_id": muc_tieu_id}
        kq = tao_phieu_cua_chu(
            ops,
            tieu_de=req.tieu_de,
            mo_ta=req.mo_ta,
            nguoi_nhan=req.nguoi_nhan,
            uu_tien=req.uu_tien,
            du_an_id=req.du_an_id,
            muc_tieu_id=req.muc_tieu_id,
            phieu_cha=req.phieu_cha,
            trang_thai=req.trang_thai,
            han=req.han,
            hoi_lai=req.hoi_lai,
            video=video,
        )
        return {"ok": True, "loai": "phieu", "phieu": _dto_mot(ops, kq["task_code"])}


@router.patch("/phieu/{ma}", dependencies=[Depends(chi_chu)])
def sua_phieu(request: Request, ma: str, req: SuaPhieuRequest) -> dict[str, Any]:
    ops = _ops(request)
    conn = ops.conn
    co = req.model_fields_set
    with _anh_xa_loi():
        if conn.execute("SELECT 1 FROM office_tasks WHERE task_code = ?", (ma,)).fetchone() is None:
            raise KeyError(f"Không có phiếu {ma}")
        sets: list[tuple[str, Any]] = []
        if "tieu_de" in co and req.tieu_de is not None:
            tieu_de = " ".join(nfc(req.tieu_de).split())
            if not 1 <= len(tieu_de) <= 200:
                raise ValueError("Tiêu đề phải dài 1 đến 200 ký tự")
            sets.append(("title", tieu_de))
        if "mo_ta" in co and req.mo_ta is not None:
            sets.append(("mo_ta", nfc(req.mo_ta)))
        if "uu_tien" in co and req.uu_tien is not None:
            if req.uu_tien not in UU_TIEN:
                raise ValueError(f"Mức ưu tiên không hợp lệ: {req.uu_tien}")
            sets.append(("uu_tien", req.uu_tien))
        if "du_an_id" in co:
            if req.du_an_id is not None and lay_du_an(conn, req.du_an_id) is None:
                raise ValueError(f"Không có dự án id {req.du_an_id}")
            sets.append(("du_an_id", req.du_an_id))
        if "muc_tieu_id" in co:
            goal = "việc lẻ"
            if req.muc_tieu_id is not None:
                m = conn.execute("SELECT ten FROM muc_tieu WHERE id = ?", (req.muc_tieu_id,)).fetchone()
                if m is None:
                    raise ValueError(f"Không có mục tiêu id {req.muc_tieu_id}")
                goal = nfc(str(m[0]))
            sets.append(("muc_tieu_id", req.muc_tieu_id))
            sets.append(("goal_title", goal))
        if "nguoi_nhan" in co and req.nguoi_nhan:
            vai = ops._find_roster_row(req.nguoi_nhan)
            if vai is None or int(vai["active"]) == 0:
                raise ValueError(f"Vai '{req.nguoi_nhan}' đang TẮT hoặc chưa có")
        if "trang_thai" in co and req.trang_thai:
            kiem_doi_trang_thai(conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone(), req.trang_thai)
        if sets:
            with tac_gia(conn, "chu"):
                cot = ", ".join(f"{c} = ?" for c, _ in sets)
                conn.execute(
                    f"UPDATE office_tasks SET {cot}, updated_at = ? WHERE task_code = ?",
                    [v for _, v in sets] + [now_iso(), ma],
                )
        if "nguoi_nhan" in co and req.nguoi_nhan:
            doi_nguoi_nhan_cua_chu(ops, ma, req.nguoi_nhan)
        if "trang_thai" in co and req.trang_thai:
            doi_trang_thai_cua_chu(ops, ma, req.trang_thai)
        try:  # tệp sao sinh lại từ bảng sau mọi ô vừa đổi; bảng đã commit nên lỗi ghi tệp không thành 500
            dong_bo_tep_phieu(ops, ma=ma)
        except Exception:  # noqa: BLE001
            logger.warning("Không sinh lại được tệp sao của phiếu %s", ma, exc_info=True)
        return {"ok": True, "phieu": _dto_mot(ops, ma)}


@router.put("/phieu/{ma}/video", dependencies=[Depends(chi_chu)])
def doi_video(request: Request, ma: str, req: VideoChonRequest) -> dict[str, Any]:
    """Chủ đổi nhân vật, sản phẩm của video đang làm; mọi phiếu chưa đóng của video đó nhận bản mới."""
    ops = _ops(request)
    with _anh_xa_loi():
        doi_chon_cua_phieu(ops, ma, req.model_dump())
        return {"ok": True, "phieu": _dto_mot(ops, ma)}


def _co_phieu(ops: Any, ma: str) -> None:
    if ops.conn.execute("SELECT 1 FROM office_tasks WHERE task_code = ?", (ma,)).fetchone() is None:
        raise KeyError(f"Không có phiếu {ma}")


@router.get("/phieu/{ma}/binh-luan")
def lay_binh_luan(request: Request, ma: str) -> dict[str, Any]:
    ops = _ops(request)
    with _anh_xa_loi():
        _co_phieu(ops, ma)
        return {"binh_luan": liet_ke_binh_luan(ops.conn, ma)}


@router.post("/phieu/{ma}/binh-luan", dependencies=[Depends(chi_chu)])
def them_binh_luan_api(request: Request, ma: str, req: BinhLuanRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return them_binh_luan(_ops(request), ma, noi_dung=req.noi_dung, mo_lai=req.mo_lai)


@router.get("/phieu/{ma}/hoat-dong")
def lay_hoat_dong(request: Request, ma: str) -> dict[str, Any]:
    ops = _ops(request)
    with _anh_xa_loi():
        _co_phieu(ops, ma)
        return {"hoat_dong": liet_ke_hoat_dong(ops.conn, ma)}


@router.get("/can-chu")
def liet_ke_can_chu(request: Request) -> dict[str, Any]:
    """Phiếu đang Kẹt cần chủ (thẻ "Cần anh/chị" ở Hộp thư và cửa sổ bật lên). Nút "Cho chạy lại" của web gọi
    `POST /phieu/{ma}/binh-luan` (chỉ chủ), nên chốt "Kẹt của chủ chỉ chủ gỡ" giữ nguyên."""
    return {"phieu": phieu_can_chu(_ops(request))}


@router.get("/du-an")
def liet_ke_du_an_api(request: Request) -> dict[str, Any]:
    return {"du_an": liet_ke_du_an(_ops(request).conn)}


@router.post("/du-an", dependencies=[Depends(chi_chu)])
def tao_du_an_api(request: Request, req: TaoDuAnRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return {
            "ok": True,
            "du_an": tao_du_an(
                _ops(request).conn,
                ten=req.ten,
                mau=req.mau,
                mo_ta=req.mo_ta,
                thu_muc=req.thu_muc,
                trang_thai=req.trang_thai,
                office_root=Path(_ops(request).office_root),
            ),
        }


@router.get("/du-an/{du_an_id}")
def lay_du_an_api(request: Request, du_an_id: int) -> dict[str, Any]:
    ops = _ops(request)
    da = lay_du_an(ops.conn, du_an_id)
    if da is None:
        raise HTTPException(status_code=404, detail=f"Không có dự án id {du_an_id}")
    rows = ops.conn.execute("SELECT * FROM office_tasks WHERE du_an_id = ? ORDER BY id DESC", (du_an_id,)).fetchall()
    return {"du_an": da, "phieu": _dtos(ops, rows)}


@router.get("/muc-tieu")
def liet_ke_muc_tieu_api(request: Request) -> dict[str, Any]:
    return {"muc_tieu": liet_ke_muc_tieu(_ops(request).conn)}


@router.post("/muc-tieu", dependencies=[Depends(chi_chu)])
def tao_muc_tieu_api(request: Request, req: TaoMucTieuRequest) -> dict[str, Any]:
    with _anh_xa_loi():
        return {"ok": True, "muc_tieu": tao_muc_tieu(_ops(request).conn, ten=req.ten, mo_ta=req.mo_ta)}


@router.get("/thong-ke")
def thong_ke(request: Request, vai: str | None = None) -> dict[str, Any]:
    return {"ngay": thong_ke_14_ngay(_ops(request).conn, vai=vai or None)}
