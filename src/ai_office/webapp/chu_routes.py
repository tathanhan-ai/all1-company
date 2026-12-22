"""API cho trang điện thoại của chủ shop (`/api/v5/chu/*`): duyệt bài fanpage trong tuần, tạm dừng, đếm việc chờ.

Gắn vào máy chủ web trong `create_app`: `app.include_router(chu_router)`. Mọi lời nhắn cho chủ là tiếng Việt, xưng "anh/chị".
Khoá `/api/*` đã do middleware giữ, nên ở đây không tự khoá thêm.
"""

from __future__ import annotations

import base64
import hmac
import logging
import re
from datetime import date, timedelta
from pathlib import Path
from typing import Any
from urllib.parse import quote

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from .. import luot_hen_gio, rui_ro, so_duyet, thong_bao
from ..bai_tuan import (
    BaiDang,
    _gio_vn,
    _resolve_inside,
    _sha_tep,
    cac_tuan_hien,
    content_hash,
    content_hash_hien_thi,
    gio_bang_chu,
    load_week,
    monday_of,
    quen_bam_hien_thi,
    tuan_mac_dinh,
)
from ..den_trang_thai import tinh_den
from ..bridges.decision_writer import list_decisions
from ..desktop_bridge import enqueue_web_instruction, gui_rieng_vai
from ..video_da_duyet import ghi_bo
from ..video_gallery import la_video, url_bia, video_chua_xep

TIEU_DE_CHU = "X-VanPhong-Chu"
LOI_CHI_CHU = "Chỉ chủ shop bấm trên web mới duyệt được"


def _doc_ma_tu_tep(request: Request, tep: Any) -> str | None:
    """Mã chủ hiện hành trong tệp, nhớ theo mtime+kích thước (xoay mã bằng --rotate-token có hiệu lực ngay).
    Thiếu tệp hay mã hỏng thì trả None (từ chối, không tự tạo mã mới)."""
    from ..tunnel import USABLE_TOKEN_RE

    try:
        st = tep.stat()
        khoa = (st.st_mtime_ns, st.st_size)
        nho = getattr(request.app.state, "chu_secret_cache", None)
        if nho and nho[0] == khoa:
            return nho[1]
        ma = tep.read_text(encoding="utf-8").strip()
    except OSError:
        request.app.state.chu_secret_cache = None
        return None
    ma = ma if USABLE_TOKEN_RE.match(ma) else None
    request.app.state.chu_secret_cache = (khoa, ma)
    return ma


def kiem_chu(request: Request) -> None:
    """Đòi tiêu đề `X-VanPhong-Chu` đúng bằng mã chủ. Không đặt mã thì không đòi (test cũ, chạy thử).
    Nếu máy chủ biết tệp mã (`chu_secret_file`) thì mã đọc lại từ tệp theo mtime; tệp mất thì từ chối."""
    state = request.app.state
    tep = getattr(state, "chu_secret_file", None)
    if tep is not None:
        secret = _doc_ma_tu_tep(request, tep)
        if not secret:
            raise HTTPException(status_code=403, detail=LOI_CHI_CHU)
    else:
        secret = getattr(state, "chu_secret", None)
        if not secret:
            return
    gui = request.headers.get(TIEU_DE_CHU, "")
    if not hmac.compare_digest(gui.encode("utf-8"), str(secret).encode("utf-8")):
        raise HTTPException(status_code=403, detail=LOI_CHI_CHU)


def chi_chu(request: Request) -> None:
    """Phụ thuộc FastAPI cho mọi đường ghi lời duyệt của chủ: `dependencies=[Depends(chi_chu)]`."""
    kiem_chu(request)


router = APIRouter(prefix="/api/v5/chu", tags=["chu"])

_TU_GIA = {"giá", "%", "giảm", "miễn phí", "voucher", "khuyến mãi", "khuyến mại"}
_NGAY = re.compile(r"(?<!\d)\d{1,2}\s*/\s*\d{1,2}(?!\d)|\bngày\s*\d+", re.IGNORECASE)

_HANH_DONG = {"dong_y", "bo", "sua", "hoan_tac"}


class DuyetBaiRequest(BaseModel):
    hanh_dong: str
    ma_bam: str
    ghi_chu: str = ""
    giay_xem: int = 0
    da_xac_nhan_gia: bool = False
    tuan: str = ""
    nguon: str = "web"  # "theo_lenh": CEO bấm hộ theo lệnh đã xác minh của chủ (`lenh_chu`)


class BoVideoRequest(BaseModel):
    duong: str
    bo: bool


class TamDungRequest(BaseModel):
    bat: bool
    ly_do: str = ""


SO_ANH_TOI_DA = 5
ANH_TOI_DA_BYTE = 10 * 1024 * 1024
_DAU_ANH = ((b"\xff\xd8\xff", "jpg"), (b"\x89PNG\r\n\x1a\n", "png"))  # nhận theo nội dung, không tin tên tệp
_LOI_LOAI_ANH = "Anh/chị chỉ gửi ảnh JPG hoặc PNG giúp em"
_LOI_ANH_NANG = "Có ảnh nặng quá 10 MB, anh/chị chọn ảnh nhỏ hơn giúp em"


class TepAnh(BaseModel):
    ten: str = ""
    du_lieu: str  # base64


class GuiAnhRequest(BaseModel):
    anh: list[TepAnh]


def _giai_anh(tep: TepAnh) -> tuple[bytes, str]:
    if len(tep.du_lieu) > ANH_TOI_DA_BYTE * 4 // 3 + 4:
        raise HTTPException(status_code=400, detail=_LOI_ANH_NANG)
    try:
        noi_dung = base64.b64decode(tep.du_lieu, validate=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=_LOI_LOAI_ANH) from exc
    if len(noi_dung) > ANH_TOI_DA_BYTE:
        raise HTTPException(status_code=400, detail=_LOI_ANH_NANG)
    for dau, duoi in _DAU_ANH:
        if noi_dung.startswith(dau):
            return noi_dung, duoi
    raise HTTPException(status_code=400, detail=_LOI_LOAI_ANH)


def can_xac_nhan_gia(bai: BaiDang) -> bool:
    """Bài đỏ có từ giá/khuyến mãi hoặc có ngày thì chủ phải đánh dấu đã kiểm đúng."""
    if bai.mau != "do":
        return False
    if _TU_GIA & set(rui_ro.tu_rui_ro(bai.chu_thich)):
        return True
    return bool(_NGAY.search(bai.chu_thich))


def _hom_nay() -> date:
    return so_duyet.bay_gio().date()


def _doc_tuan(tuan: str) -> date:
    try:
        return monday_of(date.fromisoformat(tuan))
    except ValueError as exc:
        raise HTTPException(status_code=400, detail="Tuần không đúng dạng năm-tháng-ngày") from exc


def _tieu_de(thu_hai: date, bai: list[BaiDang]) -> str:
    cn = thu_hai + timedelta(days=6)
    if thu_hai.month == cn.month:
        khoang = f"{thu_hai.day}–{cn.day}/{cn.month}"
    else:
        khoang = f"{thu_hai.day}/{thu_hai.month}–{cn.day}/{cn.month}"
    do = sum(1 for b in bai if b.mau == "do")
    cuoi = f"{do} bài cần anh/chị xem kỹ" if do else "không có bài nào cần xem kỹ"
    return f"Tuần {khoang} · {len(bai)} bài · {cuoi}"


def _tep_url(rel: str) -> str:
    return "/api/v5/phieu/tep?duong=" + quote(rel, safe="")


def _bai_json(root, conn, b: BaiDang, tuan: date) -> dict[str, Any]:
    # Chỉ để vẽ: băm qua bộ nhớ đệm (web hỏi mỗi 15–60 giây). Lời Đồng ý được so với mã băm thật ở `duyet_bai`.
    ma_bam = content_hash_hien_thi(root, b)
    lan = so_duyet.lan_len_gan_nhat(conn, b.ma_bai)
    return {
        "ma_bai": b.ma_bai,
        "tuan": tuan.isoformat(),  # thứ Hai của lô chứa bài: web gửi lại khi duyệt (trang có thể hiện hai lô)
        "gio_dang": b.gio_dang.isoformat(),
        "loai": b.loai,
        "mau": b.mau,
        "vi_sao": b.vi_sao,
        "chu_thich": b.chu_thich,
        "tep": list(b.tep),
        "co_ai": b.co_ai,
        "co_nguoi_ai": b.co_nguoi_ai,
        "ma_phieu": b.ma_phieu,
        "ma_bam": ma_bam,
        "trang_thai": so_duyet.trang_thai_bai(conn, b.ma_bai, ma_bam),
        "trang_thai_dang": so_duyet.trang_thai_dang(conn, b.ma_bai),
        "tu_rui_ro": rui_ro.tu_rui_ro(b.chu_thich),
        "gio_chu": gio_bang_chu(b.gio_dang),
        "tep_url": [_tep_url(p) for p in b.tep],
        "tep_con": [(full := _resolve_inside(root, p)) is not None and full.is_file() for p in b.tep],
        "bia_url": [url_bia(p) if la_video(p) else None for p in b.tep],
        "luc_dang": lan[0] if lan else None,
        "link_dang": lan[1] if lan else None,
        "can_xac_nhan_gia": can_xac_nhan_gia(b),
    }


def _tam_dung_json(conn) -> dict[str, Any]:
    dang, ly_do = so_duyet.paused(conn)
    return {"tam_dung": dang, "ly_do_tam_dung": ly_do}


@router.get("/tuan-nay")
def tuan_nay(request: Request, tuan: str = "") -> dict[str, Any]:
    root = request.app.state.office_root
    conn = request.app.state.store.conn
    if tuan:
        thu_hai = _doc_tuan(tuan)
        bai = load_week(root, thu_hai)
        hien = [(b, thu_hai) for b in bai]
    else:
        # Chủ nhật từ 17:00 đã có lô tuần sau: trang sang tuần sau, nhưng bài còn chưa tới giờ của tuần này hiện trước.
        gio = so_duyet.bay_gio()
        cac_tuan = cac_tuan_hien(root, gio)
        thu_hai = tuan_mac_dinh(root, gio)
        bai = load_week(root, thu_hai)
        # Tuần mặc định hiện đủ; tuần trước nó chỉ hiện bài chưa tới giờ; tuần sau (lô đã có) hiện đủ để chủ duyệt sớm.
        hien = [
            (b, t)
            for t in cac_tuan
            for b in (bai if t == thu_hai else load_week(root, t))
            if t >= thu_hai or _gio_vn(b.gio_dang) > gio
        ]
    return {
        "tuan": thu_hai.isoformat(),
        "tieu_de": _tieu_de(thu_hai, bai),
        "bai": [_bai_json(root, conn, b, t) for b, t in hien],
        **_tam_dung_json(conn),
    }


def _tim_bai(root, ma_bai: str, tuan: str) -> BaiDang | None:
    if tuan:
        tuans = [_doc_tuan(tuan)]
    else:
        thu_hai = monday_of(_hom_nay())
        tuans = [thu_hai, thu_hai + timedelta(days=7)]
    for t in tuans:
        for b in load_week(root, t):
            if b.ma_bai == ma_bai:
                return b
    return None


GHI_CHU_PHIEU_DA_QUYET = "Chủ đã quyết bài ở Tuần này"
GHI_CHU_PHIEU_BO_HET = "Chủ bỏ hết bài"


def _dong_phieu_neu_du_bai(request: Request, ma_phieu: str) -> None:
    """Mọi bài của phiếu (tuần này và tuần sau) đã `dong_y`/`bo` thì chỉ chuyển trạng thái phiếu `awaiting_ceo` sang `done`.

    Không phải lời duyệt phiếu: `ma_phieu` do AI ghi nên không ghi DUYỆT, không đụng đề xuất gắn với phiếu
    (đề xuất vẫn chờ chủ quyết ở trang Cần duyệt). Lỗi chỉ ghi nhật ký.
    """
    ma = (ma_phieu or "").strip()
    if not ma:
        return
    try:
        root = request.app.state.office_root
        conn = request.app.state.store.conn
        cac_bai = so_duyet.bai_cua_phieu(root, ma)
        if not cac_bai:
            return
        trang_thai = [so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) for b in cac_bai]
        if any(t not in ("dong_y", "bo") for t in trang_thai):
            return
        row = conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
        if row is None or str(row[0]) != "awaiting_ceo":
            return
        ghi_chu = GHI_CHU_PHIEU_DA_QUYET if "dong_y" in trang_thai else GHI_CHU_PHIEU_BO_HET
        request.app.state.ops.close_awaiting_ceo_status_only(ma, note=ghi_chu)
    except Exception:  # noqa: BLE001 - lời duyệt bài đã ghi, không để việc đóng phiếu làm hỏng cú bấm của chủ
        logging.getLogger(__name__).exception("Không đóng được phiếu %s sau khi chủ duyệt bài", ma)


@router.post("/bai/{ma_bai}", dependencies=[Depends(chi_chu)])
def duyet_bai(ma_bai: str, req: DuyetBaiRequest, request: Request) -> dict[str, Any]:
    root = request.app.state.office_root
    conn = request.app.state.store.conn
    if req.hanh_dong not in _HANH_DONG:
        raise HTTPException(status_code=400, detail="Anh/chị chọn đồng ý, bỏ, sửa hoặc hoàn tác")
    bai = _tim_bai(root, ma_bai, req.tuan)
    if bai is None:
        raise HTTPException(status_code=404, detail="Không tìm thấy bài này trong lô bài")
    # Chốt an toàn: băm thật lúc ghi, không qua bộ nhớ đệm của đường hiển thị.
    if req.ma_bam != content_hash(root, bai):
        quen_bam_hien_thi(root, bai)  # trang tải lại thấy bản mới
        raise HTTPException(status_code=409, detail="Bài vừa được sửa, anh/chị tải lại trang để xem bản mới")
    if req.hanh_dong == "dong_y" and can_xac_nhan_gia(bai) and not req.da_xac_nhan_gia:
        raise HTTPException(status_code=400, detail="Anh/chị đánh dấu đúng giá và ngày trước khi đồng ý")
    try:
        dong = so_duyet.record(
            conn,
            ma_bai=ma_bai,
            ma_bam=req.ma_bam,
            hanh_dong=req.hanh_dong,
            ghi_chu=req.ghi_chu,
            giay_xem=req.giay_xem,
            da_xac_nhan_gia=req.da_xac_nhan_gia,
            nguon="theo-lenh" if req.nguon == "theo_lenh" else "web",
            now=so_duyet.bay_gio(),
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if req.hanh_dong == "sua":
        enqueue_web_instruction(
            conn,
            f"Chủ muốn sửa bài {ma_bai}: {req.ghi_chu.strip()}",
            kind="chi_dao",
            meta={"ma_bai": ma_bai, "nguon": "chu-duyet-bai"},
        )
    if req.hanh_dong in {"dong_y", "bo", "hoan_tac"}:
        _dong_phieu_neu_du_bai(request, bai.ma_phieu)
    return {"ok": True, "id": dong, "ma_bai": ma_bai, "trang_thai": so_duyet.trang_thai_bai(conn, ma_bai, req.ma_bam)}


def loi_go_mot_bai(bai: Any, ma_bam: str) -> str:
    """Lệnh cho vai Đăng bài gỡ đúng một bài đã hẹn trên Facebook (chủ bấm Gỡ khỏi lịch trên web).

    Gỡ là chuyển về bản nháp, không phải xoá (12/12/2026): xoá là vĩnh viễn nên Claude luôn dừng lại đòi chủ gõ xác nhận
    trong đoạn chat, còn bản nháp thì lấy lại được mà bài vẫn rời lịch."""
    dong_dau = next((d.strip() for d in str(bai.chu_thich or "").splitlines() if d.strip()), "")[:80]
    return (
        f"Chủ bấm Gỡ khỏi lịch bài {bai.ma_bai} (hẹn {gio_bang_chu(bai.gio_dang)}) trên trang quản trị: "
        "chủ không muốn bài này lên Facebook nữa và đã bỏ bài trong sổ duyệt.\n"
        "1. Mở Meta Business Suite của Fanpage, mục Nội dung (Content), thẻ Đã lên lịch (Scheduled).\n"
        f"2. Tìm đúng bài hẹn {gio_bang_chu(bai.gio_dang)}"
        + (f", chữ đầu: \"{dong_dau}\"" if dong_dau else "")
        + ". Chỉ gỡ bài này, không đụng bài hẹn nào khác.\n"
        f"3. Gọi dang_bai_go_kiem(ma_bai=\"{bai.ma_bai}\"): sổ duyệt cho biết chính chủ đã bấm Gỡ khỏi lịch bài này "
        "(duoc_go). Chỉ khi duoc_go là true: mở menu ... của bài, Manage post (Quản lý bài viết), chọn Move to Drafts "
        "(Chuyển thành bản nháp). Không chọn Delete post: bản nháp lấy lại được nên không cần chủ xác nhận thêm, còn xoá "
        "thì không. Không thấy mục Move to Drafts, thấy hai bài giống nhau hoặc không chắc đúng bài thì dừng, báo lại bằng "
        "tra_loi_web và không bấm gì.\n"
        "4. Kiểm ở Planner (Lịch nội dung), đúng tuần của bài: ô ngày đó không còn bài này và bài có trong Drafts là đã gỡ "
        "xong, kể cả khi thẻ Scheduled còn một dòng đỏ \"Failed to publish\" (danh sách hiển thị sót, không bấm gì vào dòng "
        "đó). Planner còn bài thì dừng và báo lại. Gỡ xong: "
        f"gọi dang_bai_ghi_so(ma_bai=\"{bai.ma_bai}\", ma_bam=\"{ma_bam}\", trang_thai=\"go_khoi_lich\"), "
        "rồi báo chủ bằng tra_loi_web."
    )


@router.post("/bai/{ma_bai}/go-khoi-lich", dependencies=[Depends(chi_chu)])
def go_khoi_lich(ma_bai: str, request: Request) -> dict[str, Any]:
    """Chủ gỡ một bài đã hẹn trên Facebook (10/12/2026: trước đây phải nhắn tay và lệnh không tới Đăng bài).

    Ghi "bỏ" vào sổ duyệt trước (gỡ xong thì vòng hẹn giờ không hẹn lại bài này), rồi giao thẳng vai Đăng bài chuyển
    bài trong Đã lên lịch về bản nháp. Đang tạm dừng thì mở thêm lượt gỡ bài 45 phút để hook cho bấm trên Chrome.
    """
    root = request.app.state.office_root
    conn = request.app.state.store.conn
    gio = so_duyet.bay_gio()
    bai = next((b for b in so_duyet.bai_dang_hen(conn, root, gio) if b.ma_bai == ma_bai), None)
    if bai is None:
        raise HTTPException(status_code=409, detail="Bài này không còn đang hẹn trên Facebook (đã lên, đã gỡ hoặc đã quá giờ)")
    ma_bam = so_duyet.ban_duyet_moi_nhat(conn, ma_bai)
    if ma_bam is None:
        raise HTTPException(status_code=409, detail="Bài này chưa từng được đồng ý nên không có gì để gỡ")
    if so_duyet.trang_thai_bai(conn, ma_bai, ma_bam) != "bo":
        so_duyet.record(
            conn, ma_bai=ma_bai, ma_bam=ma_bam, hanh_dong="bo", ghi_chu="Chủ bấm Gỡ khỏi lịch",
            giay_xem=0, da_xac_nhan_gia=False, nguon="web", now=gio,
        )
    dang_dung, _ = so_duyet.paused(conn)
    if dang_dung:
        try:
            dang_mo = luot_hen_gio.doc_luot(root, gio)
            if dang_mo is None or dang_mo["loai"] != "go-khoi-lich":
                luot_hen_gio.ghi_luot(root, loai="go-khoi-lich", bai=[], het_han=gio + timedelta(minutes=45))
        except OSError as exc:
            raise HTTPException(status_code=500, detail="Chưa mở được lượt gỡ bài, anh/chị bấm lại giúp em") from exc
    text = loi_go_mot_bai(bai, ma_bam)
    inbox_id = enqueue_web_instruction(
        conn, text, kind="chi_dao", meta={"ma_bai": ma_bai, "nguon": "chu-go-khoi-lich"}, target_role="dang-bai"
    )
    gui_rieng_vai(conn, "dang-bai", inbox_id, text)
    return {"ok": True, "ma_bai": ma_bai, "inbox_id": inbox_id}


@router.post("/video-bo", dependencies=[Depends(chi_chu)])
def bo_video(req: BoVideoRequest, request: Request) -> dict[str, Any]:
    """Chủ bỏ một video đã duyệt mà chưa xếp vào bài nào (đợt dọn đêm xoá), hay đổi ý giữ lại."""
    root = request.app.state.office_root
    conn = request.app.state.store.conn
    gio = so_duyet.bay_gio()
    if req.duong not in {v["duong_dan"] for v in video_chua_xep(conn, root, gio)}:
        raise HTTPException(status_code=409, detail="Video này không còn chờ xếp lịch, anh/chị tải lại trang giúp em")
    sha = _sha_tep((Path(root) / req.duong).resolve())
    if sha is None:
        raise HTTPException(status_code=404, detail="Không đọc được video này")
    ghi_bo(conn, sha, req.duong, req.bo, gio)
    return {"ok": True}


def _bao_go_bai_dang_hen(request: Request) -> None:
    """Chủ vừa bật tạm dừng: báo người cài đặt MỘT tin liệt kê bài đang hẹn trên Facebook để gỡ tay.

    Tạm dừng không tự kéo được bài khỏi lịch Facebook (bài đã hẹn vẫn lên đúng giờ). Lỗi chỉ ghi nhật ký, không làm hỏng việc tạm dừng.
    """
    try:
        root = request.app.state.office_root
        conn = request.app.state.store.conn
        cac_bai = so_duyet.bai_dang_hen(conn, root, so_duyet.bay_gio())
        if not cac_bai:
            return
        ds = "; ".join(f"{b.ma_bai} ({gio_bang_chu(b.gio_dang)})" for b in cac_bai)
        thong_bao.gui_nguoi_cai_dat(
            f"Chủ vừa bấm Tạm dừng đăng bài. {len(cac_bai)} bài đang hẹn trên Facebook vẫn sẽ lên đúng giờ nếu không gỡ: {ds}. "
            "Cần mở Business Suite, Content, Đã lên lịch, gỡ từng bài, rồi ghi lại mỗi bài bằng lệnh "
            "\"ai-office dang-bai chot <mã bài> --go-khoi-lich\"."
        )
    except Exception:  # noqa: BLE001 - tạm dừng đã có hiệu lực, tin báo hỏng thì chỉ ghi nhật ký
        logging.getLogger(__name__).exception("Không báo được người cài đặt gỡ bài đang hẹn khi tạm dừng")


@router.post("/tam-dung", dependencies=[Depends(chi_chu)])
def tam_dung(req: TamDungRequest, request: Request) -> dict[str, Any]:
    conn = request.app.state.store.conn
    dang_dung, _ = so_duyet.paused(conn)
    if req.bat:
        if not dang_dung:
            # Xếp lệnh trước, bật cờ sau: lệnh lỗi thì cờ không bật, bấm lại sẽ xếp lệnh lại (không bao giờ có cờ mà thiếu lệnh).
            try:
                enqueue_web_instruction(
                    conn,
                    "Chủ vừa bấm tạm dừng đăng bài: không hẹn thêm bài nào. Bài đã hẹn trên Facebook do người cài đặt "
                    "gỡ tay (đã được báo kèm danh sách bài).",
                    kind="he_thong",
                    meta={"vai": "dang-bai", "buoc": "go-khoi-lich"},
                )
            except Exception as exc:  # noqa: BLE001
                raise HTTPException(status_code=500, detail="Chưa tạm dừng được, anh/chị bấm lại giúp em") from exc
            so_duyet.set_paused(conn, True, req.ly_do)
            _bao_go_bai_dang_hen(request)
        # Đang tạm dừng vẫn cần quyền ghi trên Chrome để gỡ bài đã hẹn về nháp: mở lượt "go-khoi-lich" 45 phút.
        # Bấm lại chỉ ghi lượt mới khi chưa có lượt "go-khoi-lich" còn hạn (chữa lần trước ghi lỗi, không kéo dài mãi).
        try:
            root = request.app.state.office_root
            gio = so_duyet.bay_gio()
            dang_mo = luot_hen_gio.doc_luot(root, gio)
            if dang_mo is None or dang_mo["loai"] != "go-khoi-lich":
                luot_hen_gio.ghi_luot(root, loai="go-khoi-lich", bai=[], het_han=gio + timedelta(minutes=45))
        except OSError as exc:
            raise HTTPException(status_code=500, detail="Chưa mở được lượt gỡ bài khỏi lịch, anh/chị bấm lại giúp em") from exc
    else:
        so_duyet.set_paused(conn, False, "")
    tam_dung_nay, ly_do = so_duyet.paused(conn)
    return {"ok": True, "paused": tam_dung_nay, "tam_dung": tam_dung_nay, "ly_do": ly_do}


@router.post("/anh", dependencies=[Depends(chi_chu)])
def gui_anh(req: GuiAnhRequest, request: Request) -> dict[str, Any]:
    """Ảnh sản phẩm chủ gửi từ điện thoại: lưu vào `dau-vao/anh-chu/` rồi xếp một lệnh cho đội."""
    if not 1 <= len(req.anh) <= SO_ANH_TOI_DA:
        raise HTTPException(status_code=400, detail=f"Anh/chị gửi từ 1 đến {SO_ANH_TOI_DA} ảnh mỗi lần")
    anh = [_giai_anh(t) for t in req.anh]  # kiểm đủ mọi tệp rồi mới lưu
    root = request.app.state.office_root
    thu_muc = root / "dau-vao" / "anh-chu"
    moc = so_duyet.bay_gio().strftime("%Y%m%d-%H%M%S")
    da_luu: list[str] = []
    n = 1
    try:
        thu_muc.mkdir(parents=True, exist_ok=True)
        for noi_dung, duoi in anh:
            while any(thu_muc.glob(f"{moc}-{n}.*")):
                n += 1
            dich = thu_muc / f"{moc}-{n}.{duoi}"
            with dich.open("xb") as f:
                da_luu.append(f"dau-vao/anh-chu/{dich.name}")
                f.write(noi_dung)
        enqueue_web_instruction(
            request.app.state.store.conn,
            f"Chủ gửi {len(da_luu)} ảnh mới: {', '.join(da_luu)}",
            kind="chi_dao",
            meta={"nguon": "chu-gui-anh", "tep": da_luu},
        )
    except Exception as exc:  # noqa: BLE001 - lưu hay báo lỗi thì gỡ ảnh vừa lưu để chủ gửi lại từ đầu
        for duong in da_luu:
            (root / duong).unlink(missing_ok=True)
        raise HTTPException(status_code=500, detail="Chưa nhận được ảnh, anh/chị gửi lại giúp em") from exc
    return {"ok": True, "tep": da_luu}


def _so_quang_cao_cho(conn: Any) -> int:
    """Số đề nghị quảng cáo đang chờ chủ (chưa bấm Duyệt). Lệnh tắt của chính chủ (vai `chu`) không tính: nó không bao
    giờ thành thẻ hỏi chủ. Chưa có bảng quảng cáo thì 0."""
    try:
        hang = conn.execute(
            "SELECT ma, ma_bam FROM qc_de_nghi WHERE trang_thai = 'cho_chu' AND COALESCE(vai, '') != 'chu'"
        ).fetchall()
    except Exception:  # noqa: BLE001 - chưa có bảng qc_*: văn phòng không dùng quảng cáo
        return 0
    return sum(1 for ma, ma_bam in hang if so_duyet.trang_thai_bai(conn, ma, ma_bam or "") != "dong_y")


@router.get("/cho-duyet")
def cho_duyet(request: Request) -> dict[str, Any]:
    root = request.app.state.office_root
    conn = request.app.state.store.conn
    bai = len(so_duyet.bai_cho(conn, root, so_duyet.bay_gio(), hien_thi=True))
    de_xuat = sum(1 for d in list_decisions(request.app.state.decisions_file) if d.get("state") == "pending")
    return {
        "bai": bai,
        "quang_cao": _so_quang_cao_cho(conn),
        "de_xuat": de_xuat,
        "cau_hoi": sum(
            1 for q in request.app.state.ops.list_questions(status="pending") if q.get("nguoi_nhan", "chu") == "chu"
        ),
        **_tam_dung_json(conn),
    }


@router.get("/den")
def den(request: Request) -> dict[str, Any]:
    return tinh_den(request.app.state.store.conn, request.app.state.office_root, so_duyet.bay_gio(), hien_thi=True)


@router.post("/khoi-dong-lai-workflow", dependencies=[Depends(chi_chu)])
def khoi_dong_lai_workflow(request: Request) -> dict[str, Any]:
    """Nút "Mở lại ứng dụng làm video": ghi cờ để bộ canh (watchdog) mở lại ứng dụng."""
    from .. import all1_workflow

    root = request.app.state.office_root
    if all1_workflow.cau_hinh_cong_ty(root) is None:
        raise HTTPException(status_code=404, detail="Văn phòng này chưa dùng ứng dụng làm video.")
    duoc, ly_do = all1_workflow.dat_co_khoi_dong_lai(root, so_duyet.bay_gio(), "chu")
    if not duoc:
        raise HTTPException(status_code=429, detail=ly_do)
    return {"ok": True, "cau": "Em đang mở lại ứng dụng, khoảng 2–3 phút là xong."}
