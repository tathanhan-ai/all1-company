"""Chủ giao phiếu thẳng cho một vai; đánh thức vai qua hàng đánh thức (`hang_viec`).

Bảng là nguồn duy nhất: mỗi thay đổi ghi bảng trước, rồi sinh lại tệp sao `tasks/<mã>.md` (`dong_bo_tep_phieu`).
Không import office_ops lúc nạp (office_ops là bên gọi); `ops` truyền vào.
`hang_viec` nhập trong hàm vì nó cũng gọi module này.
"""
from __future__ import annotations

import json
import logging
import string
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .memory_store import now_iso
from .phieu_kho import TRANG_THAI, UU_TIEN, tac_gia, trang_thai_hien_thi
from .phieu_kho import tac_gia as _tac_gia
from .phieu_tep import LOI_DAN_HOI_LAI, dong_bo_tep_phieu, khoa_dong_nhat_ky
from .text_vn import nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

LY_DO_DANH_THUC: tuple[str, ...] = (
    "giao_viec", "giao_lai", "mo_lai", "binh_luan_chu", "chay_ngay",
    "bi_tra_ve", "can_cham", "het_bi_chan", "viec_con_xong", "co_viec_ket", "kiem_tin_khach", "lich_tu_chay",
    "phieu_dung_yen",
)
_LY_DO_CHI_DAO = frozenset({"giao_viec", "giao_lai", "mo_lai", "binh_luan_chu", "chay_ngay"})
CAU_KHONG_KEO_TAY = "Bước này do nhân sự và người chấm làm, không kéo tay được."
logger = logging.getLogger(__name__)


class BuocKhongHopLe(PermissionError):
    """Chủ kéo phiếu sang bước chỉ nhân sự và người chấm được làm (API trả 409).

    Lớp riêng để API phân biệt với PermissionError của hệ điều hành (tệp bị khoá).
    """


def _dong_bo_sau_commit(ops: "OfficeOperationsEngine", ma: str) -> None:
    """Sinh lại tệp sao sau khi bảng đã commit: lỗi ghi tệp không làm hỏng việc vừa ghi (không 500, vẫn đánh thức);
    lần đồng bộ sau sinh lại tệp."""
    try:
        dong_bo_tep_phieu(ops, ma=ma)
    except Exception:  # noqa: BLE001
        logger.warning("Không sinh lại được tệp sao của phiếu %s", ma, exc_info=True)


def _ma_phieu_con(ops: "OfficeOperationsEngine", cha: str) -> str:
    co = {
        str(r[0])
        for r in ops.conn.execute("SELECT task_code FROM office_tasks WHERE task_code LIKE ?", (f"{cha}_",))
    }
    if not ops.store.is_memory_db:
        tasks_dir = Path(ops.office_root) / "tasks"
        if tasks_dir.is_dir():
            co.update(nfc(f.stem) for f in tasks_dir.glob(f"{cha}?.md"))
    for ch in string.ascii_lowercase:
        if f"{cha}{ch}" not in co:
            return f"{cha}{ch}"
    raise ValueError(f"Phiếu {cha} đã hết chữ cái cho phiếu con (a-z)")


def tao_phieu_cua_chu(
    ops: "OfficeOperationsEngine",
    *,
    tieu_de: str,
    mo_ta: str = "",
    nguoi_nhan: str = "ceo",
    uu_tien: str = "medium",
    du_an_id: int | None = None,
    muc_tieu_id: int | None = None,
    phieu_cha: str | None = None,
    trang_thai: str = "todo",
    han: str = "",
    ngan_sach_vnd: int = 0,
    can_chu_duyet: bool = False,
    hoi_lai: bool = False,
    video: dict[str, Any] | None = None,
) -> dict[str, Any]:
    conn = ops.conn
    vai = ops._find_roster_row(nguoi_nhan)
    if vai is None or int(vai["active"]) == 0:
        raise ValueError(
            f"Vai '{nguoi_nhan}' đang TẮT hoặc chưa có — hãy bật bằng lệnh "
            f"/them-nhan-su {nguoi_nhan} hoặc ai-office enable-role {nguoi_nhan}"
        )
    if hoi_lai:
        if str(vai["slug"]) != "ceo":
            raise ValueError("Chỉ việc giao CEO mới kèm yêu cầu hỏi lại cho rõ")
        than_mo_ta = nfc(str(mo_ta or "")).strip()
        mo_ta = f"{LOI_DAN_HOI_LAI}\n\n{than_mo_ta}" if than_mo_ta else LOI_DAN_HOI_LAI
    ten = " ".join(nfc(str(tieu_de or "")).split())
    if not 1 <= len(ten) <= 200:
        raise ValueError("Tiêu đề phải dài 1 đến 200 ký tự")
    if int(ngan_sach_vnd) < 0:
        raise ValueError("Ngân sách không được âm")
    if uu_tien not in UU_TIEN:
        raise ValueError(f"Mức ưu tiên không hợp lệ: {uu_tien}")
    if trang_thai not in ("todo", "backlog"):
        raise ValueError(f"Trạng thái khi tạo phải là todo hoặc backlog, không phải {trang_thai}")
    cha = nfc(phieu_cha).strip() if phieu_cha and str(phieu_cha).strip() else None
    if cha and conn.execute("SELECT 1 FROM office_tasks WHERE task_code = ?", (cha,)).fetchone() is None:
        raise ValueError(f"Không có phiếu cha {cha}")
    goal_title = "việc lẻ"
    if muc_tieu_id is not None:
        m = conn.execute("SELECT ten FROM muc_tieu WHERE id = ?", (muc_tieu_id,)).fetchone()
        if m is None:
            raise ValueError(f"Không có mục tiêu id {muc_tieu_id}")
        goal_title = nfc(str(m["ten"] if hasattr(m, "keys") else m[0]))

    from . import thu_vien_video

    da_kiem = None if video is None else thu_vien_video.kiem_chon(conn, Path(ops.office_root), video)
    ticket_type = "con" if cha else "le"
    ma = _ma_phieu_con(ops, cha) if cha else ops._generate_task_code()
    nguoi_cham = ops._resolve_v5_reviewer(vai, ticket_type="le", delegator_row=None)
    can_duyet = 1 if (can_chu_duyet or int(ngan_sach_vnd) > 0) else 0
    status = "not_started" if trang_thai == "todo" else "backlog"
    now = now_iso()
    slug = str(vai["slug"])
    if da_kiem is not None:  # chép ảnh xong mới ghi phiếu: người nhận đọc tệp phiếu là có đủ ảnh
        video_chon = thu_vien_video.ma_hoa(thu_vien_video.chup_cho_phieu(Path(ops.office_root), ma, da_kiem))
    else:
        video_chon = thu_vien_video.ke_thua(conn, [cha])
    with tac_gia(conn, "chu"):
        conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                deadline_str, budget_vnd, ticket_type, parent_task_code,
                mo_ta, uu_tien, du_an_id, muc_tieu_id, video_chon, duong_dung, created_at, updated_at, chu_yeu_cau
            ) VALUES (?, ?, ?, ?, ?, 'chu', 1, NULL, ?, ?, 'standard_work', ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                ma, goal_title, ten, slug, nguoi_cham, status, can_duyet,
                nfc(han), int(ngan_sach_vnd), ticket_type, cha,
                nfc(mo_ta), uu_tien, du_an_id, muc_tieu_id, video_chon, None if da_kiem is None else "flow",
                now, now, int(bool(can_chu_duyet)),
            ),
        )
    ops._sync_tasks_markdown(ma=ma)  # bảng công việc và tệp sao của phiếu mới (và phiếu cha)
    if trang_thai == "todo":
        from .hang_viec import danh_thuc

        danh_thuc(ops, slug, ly_do="giao_viec", ma_phieu=ma)
    return {
        "ok": True,
        "task_code": ma,
        "assignee_slug": slug,
        "reviewer_slug": nguoi_cham,
        "status": status,
    }


def cau_ly_do(ly_do: str, ma: str | None, noi_dung: str = "") -> str:
    """Câu báo theo lý do đánh thức, không có phần ＠[…] (`bao_truc_ban` và hàng đánh thức dùng chung)."""
    if ly_do == "giao_viec":
        return f"nhận phiếu {ma}, đọc tasks/{ma}.md"
    if ly_do == "giao_lai":
        return f"nhận phiếu {ma} (được giao lại), đọc tasks/{ma}.md"
    if ly_do == "mo_lai":
        return f"phiếu {ma} được chủ mở lại, đọc tasks/{ma}.md"
    if ly_do == "binh_luan_chu":
        dau = f"chủ vừa bình luận phiếu {ma}"
        nd = nfc(str(noi_dung or ""))
        return dau if nd.strip() in ("", dau) else f"{dau}: {nd[:300]}"
    if ly_do == "bi_tra_ve":
        return f"phiếu {ma} bị trả về, đọc bình luận của người chấm trong tasks/{ma}.md"
    if ly_do == "can_cham":
        return f"chấm chéo phiếu {ma}, đọc tasks/{ma}.md"
    if ly_do == "het_bi_chan":
        return f"phiếu {ma} hết bị chặn, nhận phiếu và làm"
    if ly_do == "viec_con_xong":
        return f"mọi việc con của phiếu {ma} đã xong, gộp và nộp kết quả"
    if ly_do == "chay_ngay":
        return "chủ bấm Chạy ngay: gọi phieu_cua_toi và làm việc theo thứ tự"
    if ly_do == "kiem_tin_khach":
        return "kiểm tin khách đang chờ trên ALL1 Chat (crm_pending_replies) và trả lời theo skill tra-loi-khach-all1"
    if ly_do == "lich_tu_chay":
        nd = " ".join(nfc(str(noi_dung or "")).split())
        return nd[:1500] if nd else "làm việc theo lịch tự chạy của văn phòng"
    if ly_do == "phieu_dung_yen":
        nd = " ".join(nfc(str(noi_dung or "")).split())
        return nd[:900] if nd else f"phiếu {ma} đứng yên đã lâu: xong thì nộp, đang chờ thì ghi rõ chờ gì, tới khi nào"
    if ly_do == "co_viec_ket":
        nd = " ".join(nfc(str(noi_dung or "")).split())
        return nd[:600] if nd else f"nhân viên báo Kẹt phiếu {ma}: đọc tasks/{ma}.md rồi tự xử lý"
    raise ValueError(f"Lý do không hợp lệ: {ly_do}")


def bao_truc_ban(
    ops: "OfficeOperationsEngine",
    ma: str | None,
    *,
    ly_do: str,
    noi_dung: str = "",
    vai: str | None = None,
    danh_thuc_id: int | None = None,
) -> int | None:
    """Xếp một lời vào hàng Trực ban. `vai` là người nhận (None: người làm của phiếu). Trả id dòng hàng hoặc None."""
    from .desktop_bridge import enqueue_web_instruction

    if ly_do not in LY_DO_DANH_THUC:
        raise ValueError(f"Lý do không hợp lệ: {ly_do}")
    conn = ops.conn
    nguoi = vai
    if ma:
        t = conn.execute("SELECT assignee_slug FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
        if t is None:
            return None
        if nguoi is None:
            nguoi = str(t["assignee_slug"])
    if not nguoi:
        return None
    vai_row = ops._find_roster_row(str(nguoi))
    if vai_row is None or int(vai_row["active"]) == 0:
        return None
    ten = nfc(str(vai_row["display_name"]))
    dau = f"＠[{ten}] " + (f"[ĐÁNH THỨC #{int(danh_thuc_id)}] " if danh_thuc_id is not None else "")
    text = dau + cau_ly_do(ly_do, ma, noi_dung)
    return enqueue_web_instruction(
        conn,
        text,
        kind="chi_dao" if ly_do in _LY_DO_CHI_DAO else "he_thong",
        meta={"ma_phieu": ma, "ly_do": ly_do, "vai": str(vai_row["slug"]), "danh_thuc_id": danh_thuc_id},
    )


def _phieu(conn: Any, ma: str) -> Any:
    row = conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    if row is None:
        raise KeyError(f"Không có phiếu {ma}")
    return row


def _gio_vn() -> str:
    from .bai_tuan import VN_TZ

    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M")


def mo_lai_phieu(ops: "OfficeOperationsEngine", ma: str, *, tac_gia_ten: str = "chu") -> None:
    """Đưa phiếu về MỚI (chỉ ghi bảng). Người gọi bọc `tac_gia(...)`, lo commit, rồi sinh lại tệp sao."""
    conn = ops.conn
    cu = _phieu(conn, ma)
    conn.execute(
        """
        UPDATE office_tasks SET status = 'not_started', decision_id = NULL, review_score = NULL,
               review_round = 0, self_check_passed = 0, blocked_reason = NULL, updated_at = ?
         WHERE task_code = ?
        """,
        (now_iso(), ma),
    )
    chi_tiet = json.dumps(
        {"decision_id": cu["decision_id"], "review_score": cu["review_score"]}, ensure_ascii=False
    )
    conn.execute(
        "INSERT INTO phieu_hoat_dong (ma_phieu, loai, tu, den, tac_gia, chi_tiet, tao_luc) "
        "VALUES (?, 'mo_lai', ?, 'not_started', ?, ?, ?)",
        (ma, cu["status"], nfc(tac_gia_ten), chi_tiet, now_iso()),
    )


def them_binh_luan(
    ops: "OfficeOperationsEngine",
    ma: str,
    *,
    noi_dung: str,
    tac_gia_loai: str = "chu",
    tac_gia: str = "chu",  # noqa: F811 - tên theo hợp đồng
    mo_lai: bool = False,
    nguon: str = "web",
    khoa_nguon: str | None = None,
    tao_luc: str | None = None,
    hieu_ung: bool = True,
) -> dict[str, Any]:
    conn = ops.conn
    row = _phieu(conn, ma)
    nd = nfc(str(noi_dung or "")).strip()
    if not 1 <= len(nd) <= 10000:
        raise ValueError("Bình luận phải dài 1 đến 10.000 ký tự")
    if khoa_nguon:
        cu = conn.execute("SELECT id FROM phieu_binh_luan WHERE khoa_nguon = ?", (khoa_nguon,)).fetchone()
        if cu is not None:
            return {
                "ok": True,
                "id": int(cu[0]),
                "mo_lai": False,
                "trang_thai": trang_thai_hien_thi(row)["ma"],
            }
    ten_tg = nfc(tac_gia)
    cua_chu = hieu_ung and tac_gia_loai == "chu"
    if cua_chu:
        gio = _gio_vn()
        nd_dong = " ".join(nd.split())[:200].strip()
        if not khoa_nguon:
            # Cùng công thức khoá với bước chuyển dữ liệu (dòng nhật ký `- <giờ> chủ: <nội dung>`): chạy chuyển lại
            # không nhân đôi. Hai bình luận giống hệt trong cùng một phút: cái sau thêm hậu tố.
            goc_khoa = khoa_dong_nhat_ky(ma, "chủ", nd_dong, gio)
            khoa_nguon, i = goc_khoa, 1
            while conn.execute("SELECT 1 FROM phieu_binh_luan WHERE khoa_nguon = ?", (khoa_nguon,)).fetchone():
                i += 1
                khoa_nguon = f"{goc_khoa}#{i}"
    with _tac_gia(conn, ten_tg):
        cur = conn.execute(
            "INSERT INTO phieu_binh_luan (ma_phieu, tac_gia_loai, tac_gia, noi_dung, nguon, khoa_nguon, tao_luc) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (ma, tac_gia_loai, ten_tg, nd, nguon, khoa_nguon, tao_luc or now_iso()),
        )
        bl_id = int(cur.lastrowid)
        da_mo = False
        if cua_chu:
            if row["status"] == "blocked" or (row["status"] in ("done", "cancelled") and mo_lai):
                mo_lai_phieu(ops, ma, tac_gia_ten=ten_tg)
                da_mo = True
    if cua_chu or nguon == "he_thong":
        # Sau commit: lỗi ghi tệp không làm mất bình luận, lần mở lại hay lời đánh thức. Bình luận hệ thống của hàng
        # đánh thức ("Chưa ai nhận") cũng cần tệp sao; bình luận của vai đi qua công cụ phiếu, công cụ tự sinh lại tệp.
        _dong_bo_sau_commit(ops, ma)
    moi = _phieu(conn, ma)
    hien_thi = trang_thai_hien_thi(moi)["ma"]
    if cua_chu and hien_thi != "backlog":
        from .hang_viec import danh_thuc

        # Mở lại: câu mặc định (đọc tệp phiếu); bình luận: lời mang chính bình luận của chủ.
        danh_thuc(
            ops,
            str(moi["assignee_slug"]),
            ly_do="mo_lai" if da_mo else "binh_luan_chu",
            ma_phieu=ma,
            noi_dung="" if da_mo else nd,
        )
    return {"ok": True, "id": bl_id, "mo_lai": da_mo, "trang_thai": hien_thi}


def _liet_ke(conn: Any, bang: str, ma: str) -> list[dict[str, Any]]:
    rows = conn.execute(f"SELECT * FROM {bang} WHERE ma_phieu = ? ORDER BY tao_luc, id", (ma,)).fetchall()
    return [dict(zip(r.keys(), tuple(r))) for r in rows]


def liet_ke_binh_luan(conn: Any, ma: str) -> list[dict[str, Any]]:
    return _liet_ke(conn, "phieu_binh_luan", ma)


def liet_ke_hoat_dong(conn: Any, ma: str) -> list[dict[str, Any]]:
    return _liet_ke(conn, "phieu_hoat_dong", ma)


def kiem_doi_trang_thai(row: Any, moi: str) -> tuple[str, str | None]:
    """(trạng thái hiển thị cũ, trạng thái nội bộ đích hoặc None nếu không đổi).

    Mã không thuộc 7 trạng thái thì ValueError; bước chủ không kéo tay được thì BuocKhongHopLe.
    """
    if moi not in TRANG_THAI:
        raise ValueError(f"Trạng thái không hợp lệ: {moi!r} (chỉ nhận {', '.join(TRANG_THAI)})")
    cu = trang_thai_hien_thi(row)["ma"]
    if cu == moi:
        return cu, None
    dat: str | None = None
    if cu == "backlog" and moi == "todo":
        dat = "not_started"
    elif cu == "todo" and moi == "backlog":
        dat = "backlog"
    elif moi == "cancelled" and cu not in ("done", "cancelled"):
        dat = "cancelled"
    elif cu in ("done", "cancelled") and moi == "todo":
        dat = "mo_lai"
    if dat is None:
        raise BuocKhongHopLe(CAU_KHONG_KEO_TAY)
    return cu, dat


def doi_trang_thai_cua_chu(ops: "OfficeOperationsEngine", ma: str, moi: str) -> dict[str, Any]:
    conn = ops.conn
    row = _phieu(conn, ma)
    cu, dat = kiem_doi_trang_thai(row, moi)
    if dat is None:
        return {"ok": True, "trang_thai": cu}
    with _tac_gia(conn, "chu"):
        if dat == "mo_lai":
            mo_lai_phieu(ops, ma)
        else:
            conn.execute(
                "UPDATE office_tasks SET status = ?, updated_at = ? WHERE task_code = ?", (dat, now_iso(), ma)
            )
    _dong_bo_sau_commit(ops, ma)
    if (cu == "backlog" and moi == "todo") or dat == "mo_lai":
        from .hang_viec import danh_thuc

        danh_thuc(
            ops, str(row["assignee_slug"]), ly_do="mo_lai" if dat == "mo_lai" else "giao_viec", ma_phieu=ma
        )
    return {"ok": True, "trang_thai": trang_thai_hien_thi(_phieu(conn, ma))["ma"]}


def doi_nguoi_nhan_cua_chu(ops: "OfficeOperationsEngine", ma: str, nguoi_nhan: str) -> dict[str, Any]:
    conn = ops.conn
    row = _phieu(conn, ma)
    vai = ops._find_roster_row(nguoi_nhan)
    if vai is None or int(vai["active"]) == 0:
        raise ValueError(
            f"Vai '{nguoi_nhan}' đang TẮT hoặc chưa có — hãy bật bằng lệnh "
            f"/them-nhan-su {nguoi_nhan} hoặc ai-office enable-role {nguoi_nhan}"
        )
    slug = str(vai["slug"])
    hien_thi = trang_thai_hien_thi(row)["ma"]
    if slug == str(row["assignee_slug"]):
        return {"ok": True, "trang_thai": hien_thi, "assignee_slug": slug}
    # Người chấm tính lại theo người nhận mới (như lúc tạo phiếu); người làm không bao giờ tự chấm mình.
    loai = "phong" if str(row["ticket_type"] or "") == "phong" else "le"
    nguoi_cham = ops._resolve_v5_reviewer(vai, ticket_type=loai, delegator_row=None)
    if nguoi_cham == slug and slug != "ceo":
        nguoi_cham = "ceo"
    with _tac_gia(conn, "chu"):
        conn.execute(
            "UPDATE office_tasks SET assignee_slug = ?, reviewer_slug = ?, updated_at = ? WHERE task_code = ?",
            (slug, nguoi_cham, now_iso(), ma),
        )
    _dong_bo_sau_commit(ops, ma)
    if hien_thi in ("todo", "in_progress"):
        from .hang_viec import danh_thuc

        danh_thuc(ops, slug, ly_do="giao_lai", ma_phieu=ma)
    return {"ok": True, "trang_thai": hien_thi, "assignee_slug": slug, "reviewer_slug": nguoi_cham}
