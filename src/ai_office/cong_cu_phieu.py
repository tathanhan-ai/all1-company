"""Tám công cụ phiếu cho đoạn chat của từng vai (`ai_office.cong_cu_phieu`).

Lộ ra MCP `ai-office-memory` qua `chay_cong_cu` và `MCP_CONG_CU_PHIEU` (`mcp_server`); hook PreToolUse của công ty
chốt `ma_phien` đúng là mã phiên của đoạn chat gọi (`office_hook.handle_cong_cu_phieu`).

* Mỗi hàm nhận `ops` và `vai` đã xác định (`chay_cong_cu` lấy vai từ mã phiên, không bao giờ từ tham số), trả dict.
  Lỗi nghiệp vụ trả `{"ok": False, "loi": "<câu tiếng Việt>"}`, không ném.
* Thay đổi bằng SQL cục bộ (không commit giữa chừng) chạy trong `tac_gia(conn, vai)`, nên dòng hoạt động do trigger
  ghi mang tên vai, và vai làm trên phiếu của chính mình không tự đánh thức mình. Hàm của office_ops tự commit (rồi
  sinh tệp sao, định tuyến vài giây) nên gọi NGOÀI `tac_gia`: dòng tác giả tạm không bao giờ được commit, tiến trình
  khác không thấy nó. Sau đó dòng trigger của đúng phiếu đó được gán lại tên vai (`_gan_tac_gia`).
* Lời đánh thức do đổi trạng thái (bị trả về, cần chấm, hết bị chặn, việc con xong) do trigger của `hang_viec` ghi;
  ở đây chỉ `tao_viec_con` gọi `danh_thuc(..., ly_do="giao_viec")`.
* Có `ma_phien` thì phiếu vừa chạm được gắn vào lượt chạy đang mở của phiên (`luot_chay.gan_phieu`).

Không import office_ops (bên gọi truyền `ops`).
"""
from __future__ import annotations

import functools
import json
import logging
from collections.abc import Callable, Iterator, Mapping
from contextlib import contextmanager
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import can_chu, hang_viec, lenh_chu, luot_chay, phan_lan, phieu_giao
from .ban_giao_ca import gio_vn_nay
from .memory_store import now_iso
from .phieu_kho import UU_TIEN, ghi_hoat_dong, tac_gia, trang_thai_hien_thi
from .phieu_tep import duong_tep_phieu
from .text_vn import nfc
from .thu_vien_video import ke_thua

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

log = logging.getLogger(__name__)

CONG_CU_PHIEU: tuple[str, ...] = (
    "phieu_cua_toi",
    "nhan_phieu",
    "binh_luan",
    "doi_trang_thai",
    "nop_ket_qua",
    "cham_cheo",
    "tao_viec_con",
    "dan_link_van_hanh",
)
CAU_CHUA_NHAN_VAI = (
    "Chưa nhận ra vai của đoạn chat này. Ghi dòng ĐANG DÙNG có mã phiên vào ops/so-phien.md (skill nhan-vai) "
    "rồi gọi lại."
)
CAU_KHONG_CO_VIEC = "Không có việc. Trả lời đúng một câu \"Không có việc.\" rồi dừng."
CAU_TU_CHAM_SAI = "Tự chấm dưới 8 hoặc có trục phủ quyết bằng 0: tự sửa rồi chấm lại (mục 6 của CLAUDE.md)."
CAU_CHI_KET_HOAC_HUY = (
    "Chỉ đổi được sang Kẹt (blocked, kèm lý do), Huỷ (cancelled), hoặc Đang làm (dang_lam, kèm lý do) để tự gỡ "
    "Kẹt do chính vai AI đã báo khi lý do kẹt đã hết (CEO gỡ được Kẹt do mọi vai AI báo)"
)
CAU_KET_CUA_CHU = (
    "Phiếu này không do vai AI báo Kẹt (chủ hoặc máy chủ đặt Kẹt): chỉ chủ gỡ được, bằng nút Cho chạy lại hoặc "
    "bình luận vào phiếu trên web. Báo CEO nếu cần chủ quyết."
)
CAU_CHI_GO_KET = "Chỉ người làm, người chấm của phiếu hoặc CEO được gỡ Kẹt"
CAU_CHO_CHU_CUA_NGUOI_KHAC = (
    "Kẹt này đã được đánh dấu cần chủ quyết (CHO_CHU) bởi vai khác: chỉ CEO, chính vai đó hoặc chủ gỡ được"
)
CAU_CEO_CHI_DANH_DAU_CHO_CHU = (
    "CEO chỉ đặt Kẹt trên phiếu của vai khác để đánh dấu cần chủ quyết: ly_do bắt đầu bằng "
    "CHO_CHU: <điều chủ cần quyết>. Vướng việc khác thì giao lại, mở phiếu bổ sung hoặc bình luận"
)
CAU_CHI_CEO_TRUONG_PHONG = "Chỉ CEO hoặc trưởng phòng được tạo phiếu"
TRUC_CHAM: tuple[str, ...] = ("yeu_cau", "du_kien", "thuong_hieu", "dung_duoc_ngay", "trong_quyen_han")
CAU_TRUC_SAI = (
    "Cần đủ 5 trục yeu_cau, du_kien, thuong_hieu, dung_duoc_ngay, trong_quyen_han, mỗi trục là 0, 1 hoặc 2."
)
_TRUC_PHU_QUYET = ("du_kien", "trong_quyen_han")
_DANG_NOI_DUNG = ("general", "short_video", "ads", "seo_geo")
_CON_LAM_DUOC = ("not_started", "in_progress", "needs_revision")
_GO_KET = ("dang_lam", "in_progress")  # `doi_trang_thai` sang Đang làm: tự gỡ Kẹt
_TRUOC_KET_GIU = ("review", "needs_revision")  # gỡ Kẹt thì về lại đúng bước này; bước khác về Đang làm


# --- Tiện ích ---------------------------------------------------------------------------------------------


def _loi(cau: str, **them: Any) -> dict[str, Any]:
    return {"ok": False, "loi": nfc(cau), **them}


def _cau_loi(exc: BaseException) -> str:
    # str(KeyError("x")) là "'x'": lấy câu gốc cho dễ đọc.
    if isinstance(exc, KeyError) and exc.args:
        return nfc(str(exc.args[0]))
    return nfc(str(exc))


_LOI_NGHIEP_VU = (ValueError, PermissionError, KeyError, TypeError)


def _bat_loi(ham: Callable[..., dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    """Lỗi nghiệp vụ ném ra từ tầng dưới (ValueError, PermissionError, KeyError) và tham số sai kiểu (TypeError)
    thành `{"ok": False, "loi"}`."""

    @functools.wraps(ham)
    def boc(ops: "OfficeOperationsEngine", **kw: Any) -> dict[str, Any]:
        try:
            return ham(ops, **kw)
        except _LOI_NGHIEP_VU as exc:
            return _loi(_cau_loi(exc))

    return boc


def _sach(v: Any) -> str:
    return nfc(str(v if v is not None else "")).strip()


def _slug(v: Any) -> str:
    return _sach(v).lower()


def _nfc_sau(v: Any) -> Any:
    if isinstance(v, str):
        return nfc(v)
    if isinstance(v, Mapping):
        return {(nfc(k) if isinstance(k, str) else k): _nfc_sau(x) for k, x in v.items()}
    if isinstance(v, (list, tuple)):
        return [_nfc_sau(x) for x in v]
    return v


def _so_nguyen(v: Any) -> int | None:
    if isinstance(v, bool):
        return None
    if isinstance(v, int):
        return v
    if isinstance(v, float) and v.is_integer():
        return int(v)
    if isinstance(v, str) and v.strip().isdigit():
        return int(v.strip())
    return None


def _diem_5_truc(nguon: Mapping[str, Any] | None) -> dict[str, int] | None:
    """Điểm 5 trục theo thứ tự `TRUC_CHAM`, hoặc None khi thiếu trục hay có trục ngoài 0–2."""
    if not isinstance(nguon, Mapping):
        return None
    diem: dict[str, int] = {}
    for k in TRUC_CHAM:
        d = _so_nguyen(nguon.get(k))
        if d is None or not 0 <= d <= 2:
            return None
        diem[k] = d
    return diem


def _doc(ops: "OfficeOperationsEngine", ma: str) -> Any:
    if not ma:
        return None
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()


def _khong_co(ma: str) -> dict[str, Any]:
    return _loi(f"Không có phiếu {ma}" if ma else "Thiếu mã phiếu (ma)")


def _nhan(row: Any) -> str:
    ht = trang_thai_hien_thi(row)
    nhan = str(ht["nhan"])
    if ht["buoc_con"]:
        nhan += f" · {ht['buoc_con']}"
    if ht["bi_tra_ve"]:
        nhan += " · Bị trả về"
    return nhan


def _chan_boi(ops: "OfficeOperationsEngine", row: Any) -> str | None:
    """Mã phiếu phụ thuộc chưa xong. Phiếu đó không còn trong bảng, hoặc đã đạt chấm chéo và chỉ chờ chủ xem (không phải
    Làn Đỏ), thì không chặn (docs/36 A6)."""
    dep = _sach(row["depends_on_code"])
    if not dep:
        return None
    d = ops.conn.execute(
        "SELECT status, action_type, budget_vnd FROM office_tasks WHERE task_code = ?", (dep,)
    ).fetchone()
    if d is None or str(d[0]) == "done" or (str(d[0]) == "awaiting_ceo" and not phan_lan.la_lan_do(d[1], d[2])):
        return None
    return dep


def _tep(ops: "OfficeOperationsEngine", ma: str) -> str:
    try:
        return f"tasks/{duong_tep_phieu(Path(ops.office_root), ma).name}"
    except ValueError:
        return f"tasks/{ma}.md"


def _phan_tu(ops: "OfficeOperationsEngine", row: Any) -> dict[str, Any]:
    ht = trang_thai_hien_thi(row)
    ma = str(row["task_code"])
    return {
        "ma": ma,
        "tieu_de": str(row["title"] or ""),
        "trang_thai": ht["ma"],
        "nhan_trang_thai": ht["nhan"],
        "buoc_con": ht["buoc_con"],
        "bi_tra_ve": ht["bi_tra_ve"],
        "uu_tien": str(row["uu_tien"] or "medium"),
        "han": str(row["deadline_str"] or ""),
        "tep": _tep(ops, ma),
    }


def _thu_tu(row: Any) -> tuple[int, str, str]:
    up = str(row["uu_tien"] or "medium")
    return (UU_TIEN.index(up) if up in UU_TIEN else len(UU_TIEN), str(row["created_at"] or ""), str(row["task_code"]))


def _ket_qua(ops: "OfficeOperationsEngine", ma: str, **them: Any) -> dict[str, Any]:
    row = _doc(ops, ma)
    ht = trang_thai_hien_thi(row)
    return {
        "ok": True,
        "gio_may_chu": gio_vn_nay(),
        "ma": ma,
        "trang_thai": ht["ma"],
        "nhan_trang_thai": ht["nhan"],
        "buoc_con": ht["buoc_con"],
        "bi_tra_ve": ht["bi_tra_ve"],
        **them,
    }


def _gan(ops: "OfficeOperationsEngine", ma_phien: str, ma: str) -> None:
    sid = _sach(ma_phien)
    if sid and ma:
        luot_chay.gan_phieu(ops.conn, session_id=sid, ma_phieu=ma)


def _moc_hoat_dong(ops: "OfficeOperationsEngine") -> int:
    return int(ops.conn.execute("SELECT COALESCE(MAX(id), 0) FROM phieu_hoat_dong").fetchone()[0])


@contextmanager
def _huy_khi_loi(conn: Any) -> Iterator[None]:
    """Hàm ops ném giữa chừng thì bỏ phần ghi dở chưa commit (như `tac_gia` vẫn làm)."""
    try:
        yield
    except BaseException:
        conn.rollback()
        raise


def _gan_tac_gia(ops: "OfficeOperationsEngine", ma: str, vai: str, moc: int, *, commit: bool = True) -> None:
    """Dòng hoạt động trigger ghi cho phiếu `ma` sau mốc `moc` khi không có dòng tác giả tạm (tác giả rỗng): gán vai."""
    ops.conn.execute(
        "UPDATE phieu_hoat_dong SET tac_gia = ? WHERE ma_phieu = ? AND id > ? AND tac_gia = '' "
        "AND loai IN ('doi_trang_thai', 'giao_lai')",
        (nfc(vai), ma, int(moc)),
    )
    if commit:
        ops.conn.commit()


def _sau_khi_ghi(ops: "OfficeOperationsEngine", ma: str) -> None:
    """Sau khối `tac_gia`: `_sync_tasks_markdown` ghi bảng công việc, sinh lại tệp sao của phiếu vừa đổi (và phiếu cha)
    rồi định tuyến lời đánh thức do trigger ghi. `cham_cheo` và `dan_link_van_hanh` đi qua hàm của office_ops tự gọi
    bước này cho mọi phiếu."""
    ops._sync_tasks_markdown(ma=ma)


# --- Tám công cụ ------------------------------------------------------------------------------------------


@_bat_loi
def phieu_cua_toi(ops: "OfficeOperationsEngine", *, vai: str, ma_phien: str = "") -> dict[str, Any]:
    vai = _slug(vai)
    rows = ops.conn.execute(
        "SELECT * FROM office_tasks WHERE assignee_slug = ? OR reviewer_slug = ?", (vai, vai)
    ).fetchall()
    dang_lam: list[Any] = []
    cho_cham: list[Any] = []
    can_lam: list[Any] = []
    dang_ket: list[Any] = []
    for r in rows:
        st = str(r["status"] or "")
        if str(r["assignee_slug"] or "") == vai:
            if trang_thai_hien_thi(r)["ma"] == "in_progress":
                dang_lam.append(r)
            elif st == "not_started" and _chan_boi(ops, r) is None:
                can_lam.append(r)
            elif st == "blocked":
                dang_ket.append(r)
        if str(r["reviewer_slug"] or "") == vai and st == "review":
            cho_cham.append(r)
    ket: dict[str, Any] = {"ok": True, "vai": vai, "gio_may_chu": gio_vn_nay()}
    for ten, nhom in (("dang_lam", dang_lam), ("cho_cham", cho_cham), ("can_lam", can_lam), ("dang_ket", dang_ket)):
        ket[ten] = [_phan_tu(ops, r) for r in sorted(nhom, key=_thu_tu)]
    if not (dang_lam or cho_cham or can_lam):
        sid = _sach(ma_phien)
        if sid:
            luot_chay.danh_dau_khong_co_viec(ops.conn, session_id=sid)
        ket["goi_y"] = CAU_KHONG_CO_VIEC
    return ket


@_bat_loi
def nhan_phieu(ops: "OfficeOperationsEngine", *, vai: str, ma: str, ma_phien: str = "") -> dict[str, Any]:
    vai, ma = _slug(vai), _sach(ma)
    conn = ops.conn
    if hang_viec.dang_tam_dung(conn, vai):
        return _loi("Nhân sự đang tạm dừng")
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    if str(row["assignee_slug"] or "") != vai:
        return _loi(f"Phiếu của vai {row['assignee_slug']}")
    chan = _chan_boi(ops, row)
    if chan:
        return _loi(f"Phiếu đang bị chặn bởi {chan}")
    st = str(row["status"] or "")
    if st not in _CON_LAM_DUOC:
        return _loi(f"Phiếu đang {_nhan(row)}, không nhận được")
    if st == "not_started":
        with tac_gia(conn, vai):
            conn.execute(
                "UPDATE office_tasks SET status = 'in_progress', updated_at = ? "
                "WHERE task_code = ? AND status = 'not_started'",
                (now_iso(), ma),
            )
        _sau_khi_ghi(ops, ma)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma, tep=_tep(ops, ma))


def _duoc_binh_luan(ops: "OfficeOperationsEngine", row: Any, vai: str) -> bool:
    if vai == "ceo":
        return True
    if vai in {str(row[k] or "") for k in ("assignee_slug", "reviewer_slug", "delegated_by")}:
        return True
    cha = _sach(row["parent_task_code"])
    if cha:
        p = ops.conn.execute("SELECT assignee_slug FROM office_tasks WHERE task_code = ?", (cha,)).fetchone()
        if p is not None and str(p[0] or "") == vai:
            return True
    return False


@_bat_loi
def binh_luan(
    ops: "OfficeOperationsEngine", *, vai: str, ma: str, noi_dung: str, ma_phien: str = ""
) -> dict[str, Any]:
    vai, ma = _slug(vai), _sach(ma)
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    if not _duoc_binh_luan(ops, row, vai):
        return _loi(
            "Chỉ người làm, người chấm, người tạo phiếu, người làm của phiếu cha hoặc ceo được bình luận phiếu này"
        )
    with tac_gia(ops.conn, vai):
        kq = phieu_giao.them_binh_luan(
            ops, ma, noi_dung=_sach(noi_dung), tac_gia_loai="vai", tac_gia=vai, nguon="cong_cu"
        )
    _sau_khi_ghi(ops, ma)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma, id=kq["id"])


def _lan_ket_cua_vai(ops: "OfficeOperationsEngine", ma: str) -> tuple[str | None, str]:
    """(vai AI đã báo lần Kẹt đang có, trạng thái ngay trước lần Kẹt đó).

    Vai là None khi lần Kẹt này không do vai AI báo: lần vào `blocked` gần nhất (dòng hoạt động) phải có bình luận
    "Kẹt: …" của chính tác giả đó, loại `vai`, ghi cùng lúc hoặc sau. Kẹt do chủ đặt (tác giả `chu`, bình luận loại
    `chu`), do máy chủ đặt (chấm chéo vòng 2 trượt: không có bình luận "Kẹt:" mới) hay do chuyển dữ liệu đều trả None.
    """
    conn = ops.conn
    hd = conn.execute(
        "SELECT tu, tac_gia, tao_luc FROM phieu_hoat_dong WHERE ma_phieu = ? AND den = 'blocked' ORDER BY id DESC LIMIT 1",
        (ma,),
    ).fetchone()
    if hd is None:
        return None, ""
    nguoi = _slug(hd["tac_gia"])
    bl = conn.execute(
        "SELECT tac_gia_loai, tac_gia, tao_luc FROM phieu_binh_luan WHERE ma_phieu = ? AND noi_dung LIKE ? "
        "ORDER BY id DESC LIMIT 1",
        (ma, nfc("Kẹt:") + "%"),
    ).fetchone()
    if not nguoi or nguoi in ("chu", "chuyen_du_lieu") or bl is None:
        return None, ""
    if str(bl["tac_gia_loai"]) != "vai" or _slug(bl["tac_gia"]) != nguoi:
        return None, ""
    if str(bl["tao_luc"] or "") < str(hd["tao_luc"] or ""):
        return None, ""  # bình luận thuộc một lần Kẹt cũ hơn
    if ops._find_roster_row(nguoi) is None:
        return None, ""
    return nguoi, str(hd["tu"] or "")


def _la_ket_leo_thang(row: Any) -> bool:
    """Kẹt vì chấm chéo 2 vòng vẫn trượt (mã quyết định `RED-ESC`): việc chủ quyết, không vai AI nào gỡ được."""
    return str(row["decision_id"] or "").strip().upper().startswith("RED-ESC")


def _ket_ky_thuat_tam_thoi(ops: "OfficeOperationsEngine", row: Any) -> bool:
    """Kẹt kỹ thuật tự động: lý do `TAM_THOI:` và lần Kẹt không do chủ (hay bước chuyển dữ liệu của chủ) đặt, không
    phải Kẹt leo thang chấm chéo."""
    if not can_chu.la_tam_thoi(row["blocked_reason"]) or _la_ket_leo_thang(row):
        return False
    return can_chu.nguoi_dat_ket(ops.conn, str(row["task_code"])) not in can_chu.TAC_GIA_CHU


def ceo_go_duoc(ops: "OfficeOperationsEngine", row: Any) -> bool:
    """CEO gỡ được lần Kẹt đang có: do một vai AI báo (kể cả vai khác), hoặc kẹt kỹ thuật tạm thời máy chủ đặt."""
    if str(row["status"] or "") != "blocked" or _la_ket_leo_thang(row):
        return False
    if _lan_ket_cua_vai(ops, str(row["task_code"]))[0] is not None:
        return True
    return _ket_ky_thuat_tam_thoi(ops, row)


def _go_ket(ops: "OfficeOperationsEngine", *, vai: str, ma: str, ly: str, ma_phien: str) -> dict[str, Any]:
    """Gỡ Kẹt khi lý do đã hết. Người làm, người chấm gỡ lần Kẹt do vai AI báo; CEO (điều phối viên) gỡ thêm được
    kẹt kỹ thuật tạm thời máy chủ đặt (`TAM_THOI:`). Kẹt của chủ vẫn chỉ chủ gỡ. Kẹt CEO đánh dấu cần chủ (`CHO_CHU`) trên
    phiếu của vai khác: người làm, người chấm không gỡ được.

    Phiếu về đúng bước trước lần Kẹt nếu đó là chờ chấm hoặc bị trả về; còn lại về Đang làm. Người gỡ không phải người
    làm thì người làm được đánh thức (`het_bi_chan`).
    """
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    nguoi_lam, nguoi_cham = str(row["assignee_slug"] or ""), str(row["reviewer_slug"] or "")
    la_nguoi_phieu = vai in (nguoi_lam, nguoi_cham)
    la_ceo = vai == hang_viec.TRUC_BAN_ROLE
    if not (la_nguoi_phieu or la_ceo):
        return _loi(CAU_CHI_GO_KET)
    if not ly:
        return _loi("Gỡ Kẹt phải kèm lý do (ly_do): việc gì đã xong nên hết kẹt")
    st = str(row["status"] or "")
    if st in ("awaiting_ceo", "awaiting_ops"):
        return _loi(f"Phiếu đang {_nhan(row)} ở Hộp thư của chủ, không gỡ được")
    if st in ("done", "cancelled"):
        return _loi(f"Phiếu đã {_nhan(row)}, không đổi được nữa")
    if st != "blocked":
        return _loi(f"Phiếu đang {_nhan(row)}, không Kẹt nên không có gì để gỡ")
    nguoi_bao, truoc = _lan_ket_cua_vai(ops, ma)
    if _la_ket_leo_thang(row):
        nguoi_bao = None
    if nguoi_bao is None:
        if not (la_ceo and _ket_ky_thuat_tam_thoi(ops, row)):
            return _loi(CAU_KET_CUA_CHU)
        hd = can_chu.lan_ket_gan_nhat(ops.conn, ma)
        truoc = str(hd["tu"] or "") if hd is not None else ""
    elif not la_ceo and nguoi_bao != vai and can_chu.la_cho_chu(row["blocked_reason"]):
        return _loi(CAU_CHO_CHU_CUA_NGUOI_KHAC)
    dich = truoc if truoc in _TRUOC_KET_GIU else "in_progress"
    nhan = "Hết Kẹt (CEO)" if la_ceo and not la_nguoi_phieu else "Hết Kẹt"
    conn = ops.conn
    with tac_gia(conn, vai):
        conn.execute(
            "UPDATE office_tasks SET status = ?, blocked_reason = NULL, updated_at = ? "
            "WHERE task_code = ? AND status = 'blocked'",
            (dich, now_iso(), ma),
        )
        phieu_giao.them_binh_luan(
            ops, ma, noi_dung=f"{nhan}: {ly}", tac_gia_loai="vai", tac_gia=vai, nguon="cong_cu"
        )
    _sau_khi_ghi(ops, ma)
    if dich == "in_progress" and nguoi_lam and vai != nguoi_lam:
        hang_viec.danh_thuc(ops, nguoi_lam, ly_do="het_bi_chan", ma_phieu=ma)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma)


@_bat_loi
def doi_trang_thai(
    ops: "OfficeOperationsEngine",
    *,
    vai: str,
    ma: str,
    trang_thai: str,
    ly_do: str = "",
    ma_phien: str = "",
) -> dict[str, Any]:
    vai, ma, dich, ly = _slug(vai), _sach(ma), _slug(trang_thai), _sach(ly_do)
    if dich in _GO_KET:
        return _go_ket(ops, vai=vai, ma=ma, ly=ly, ma_phien=ma_phien)
    if dich not in ("blocked", "cancelled"):
        return _loi(CAU_CHI_KET_HOAC_HUY)
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    ceo_danh_dau = False
    if dich == "blocked":
        if vai not in (str(row["assignee_slug"] or ""), str(row["reviewer_slug"] or "")):
            if vai != hang_viec.TRUC_BAN_ROLE:
                return _loi("Chỉ người làm hoặc người chấm của phiếu được báo Kẹt")
            ceo_danh_dau = True
        if not ly:
            return _loi("Báo Kẹt phải kèm lý do (ly_do); thiếu công cụ thì ghi THIEU_CONG_CU: <tên công cụ>")
        if ceo_danh_dau and not can_chu.la_cho_chu(ly):
            return _loi(CAU_CEO_CHI_DANH_DAU_CHO_CHU)
    else:
        nguoi_tao = str(row["delegated_by"] or "")
        if vai != nguoi_tao:
            return _loi(f"Chỉ người tạo phiếu ({nguoi_tao}) được Huỷ phiếu")
    if str(row["status"] or "") in ("done", "cancelled"):
        return _loi(f"Phiếu đã {_nhan(row)}, không đổi được nữa")
    if dich == "blocked" and str(row["status"] or "") in ("awaiting_ceo", "awaiting_ops"):
        return _loi(f"Phiếu đang {_nhan(row)} ở Hộp thư của chủ, không báo Kẹt được")
    conn = ops.conn
    # Phiếu đã Kẹt do vai AI báo, CEO đánh dấu cần chủ: ghi một dòng hoạt động để lần Kẹt mang tên CEO (người làm không
    # tự gỡ dấu này được). Kẹt của chủ hay máy chủ thì giữ nguyên người đặt: vẫn chỉ chủ gỡ.
    ghi_dau_ceo = (
        ceo_danh_dau and str(row["status"] or "") == "blocked" and _lan_ket_cua_vai(ops, ma)[0] is not None
    )
    with tac_gia(conn, vai):
        if dich == "blocked":
            conn.execute(
                "UPDATE office_tasks SET status = 'blocked', blocked_reason = ?, updated_at = ? WHERE task_code = ?",
                (ly, now_iso(), ma),
            )
            if ghi_dau_ceo:
                ghi_hoat_dong(conn, ma, "can_chu", tac_gia=vai, tu="blocked", den="blocked", chi_tiet=f"Cần chủ: {ly}")
            phieu_giao.them_binh_luan(
                ops, ma, noi_dung=f"Kẹt: {ly}", tac_gia_loai="vai", tac_gia=vai, nguon="cong_cu"
            )
        else:
            conn.execute(
                "UPDATE office_tasks SET status = 'cancelled', updated_at = ? WHERE task_code = ?", (now_iso(), ma)
            )
            if ly:
                phieu_giao.them_binh_luan(
                    ops, ma, noi_dung=f"Huỷ: {ly}", tac_gia_loai="vai", tac_gia=vai, nguon="cong_cu"
                )
    _sau_khi_ghi(ops, ma)
    if dich == "blocked" and vai != hang_viec.TRUC_BAN_ROLE and not can_chu.la_tam_thoi(ly):
        _bao_ceo_ket(ops, ma=ma, vai=vai, ly=ly)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma)


def _bao_ceo_ket(ops: "OfficeOperationsEngine", *, ma: str, vai: str, ly: str) -> None:
    """Đánh thức CEO (`co_viec_ket`) khi một vai báo Kẹt. Kẹt `TAM_THOI:` thì người gác tự thử lại trước, không báo ngay.
    Lỗi đánh thức không làm hỏng lần báo Kẹt đã ghi."""
    noi_dung = (
        f"Nhân viên báo Kẹt phiếu {ma} (vai {vai}): {' '.join(ly.split())[:300]}. Tự xử lý theo skill "
        "dieu-phoi-bang-viec mục \"Nhân viên báo Kẹt\"; chỉ hỏi chủ khi thật cần chủ quyết."
    )
    try:
        hang_viec.danh_thuc(ops, hang_viec.TRUC_BAN_ROLE, ly_do="co_viec_ket", ma_phieu=ma, noi_dung=noi_dung)
    except Exception:  # noqa: BLE001
        log.warning("Không đánh thức được CEO cho phiếu Kẹt %s", ma, exc_info=True)


def tu_mo_ket_tam_thoi(ops: "OfficeOperationsEngine", ma: str, *, lan: int, toi_da: int) -> bool:
    """Người gác: mở lại phiếu Kẹt `TAM_THOI:` (tác giả `he_thong`), về đúng bước trước lần Kẹt, đánh thức người làm.

    Trả False khi phiếu không còn Kẹt tạm thời (đã có người gỡ, đổi lý do) hay lần Kẹt do chủ đặt.
    """
    row = _doc(ops, ma)
    if row is None or str(row["status"] or "") != "blocked" or not _ket_ky_thuat_tam_thoi(ops, row):
        return False
    hd = can_chu.lan_ket_gan_nhat(ops.conn, ma)
    truoc = str(hd["tu"] or "") if hd is not None else ""
    dich = truoc if truoc in _TRUOC_KET_GIU else "in_progress"
    ly = _sach(row["blocked_reason"])
    conn = ops.conn
    with tac_gia(conn, "he_thong"):
        cur = conn.execute(
            "UPDATE office_tasks SET status = ?, blocked_reason = NULL, updated_at = ? "
            "WHERE task_code = ? AND status = 'blocked'",
            (dich, now_iso(), ma),
        )
        doi = cur.rowcount == 1
    if not doi:
        return False
    phieu_giao.them_binh_luan(
        ops,
        ma,
        noi_dung=f"Hệ thống tự mở lại sau lỗi tạm thời (lần {lan}/{toi_da}). Lý do Kẹt trước: {ly}",
        tac_gia_loai="he_thong",
        tac_gia="hệ thống",
        nguon="he_thong",
        hieu_ung=False,
    )
    _sau_khi_ghi(ops, ma)
    nguoi_lam = str(row["assignee_slug"] or "")
    if dich == "in_progress" and nguoi_lam:
        hang_viec.danh_thuc(
            ops,
            nguoi_lam,
            ly_do="het_bi_chan",
            ma_phieu=ma,
            noi_dung=(
                f"phiếu {ma} được hệ thống tự mở lại sau lỗi tạm thời (lần {lan}/{toi_da}): nhận phiếu và thử lại "
                "đúng bước đã lỗi; vẫn lỗi thì báo Kẹt với ly_do bắt đầu bằng TAM_THOI:"
            ),
        )
    return True


def bao_ceo_ket_tam_thoi(ops: "OfficeOperationsEngine", ma: str, *, so_lan: int) -> bool:
    """Người gác: phiếu Kẹt tạm thời đã tự mở lại `so_lan` lần vẫn Kẹt: chuyển CEO (`co_viec_ket`)."""
    row = _doc(ops, ma)
    if row is None or str(row["status"] or "") != "blocked":
        return False
    ly = " ".join(_sach(row["blocked_reason"]).split())[:300]
    hang_viec.danh_thuc(
        ops,
        hang_viec.TRUC_BAN_ROLE,
        ly_do="co_viec_ket",
        ma_phieu=ma,
        noi_dung=(
            f"Phiếu {ma} (vai {row['assignee_slug']}) Kẹt vì lỗi tạm thời, đã tự thử lại {so_lan} lần vẫn lỗi: {ly}. "
            "Tự xử lý theo skill dieu-phoi-bang-viec mục \"Nhân viên báo Kẹt\"; cần chủ thì đánh dấu CHO_CHU."
        ),
    )
    return True


@_bat_loi
def nop_ket_qua(
    ops: "OfficeOperationsEngine",
    *,
    vai: str,
    ma: str,
    ket_qua: str,
    tu_cham: Mapping[str, int],
    bang_chung: str = "",
    gui_vai_ke_tiep: str = "",
    dang_noi_dung: str = "general",
    ma_phien: str = "",
) -> dict[str, Any]:
    vai, ma = _slug(vai), _sach(ma)
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    nguoi_lam = str(row["assignee_slug"] or "")
    if vai != nguoi_lam:
        return _loi(f"Chỉ người làm ({nguoi_lam}) được nộp kết quả phiếu này")
    if hang_viec.dang_tam_dung(ops.conn, vai):
        return _loi("Nhân sự đang tạm dừng")
    chan = _chan_boi(ops, row)
    if chan:
        return _loi(f"Phiếu đang bị chặn bởi {chan}")
    if str(row["status"] or "") not in _CON_LAM_DUOC:
        return _loi(f"Phiếu đang {_nhan(row)}, không nộp kết quả được")
    diem = _diem_5_truc(tu_cham)
    if diem is None:
        return _loi(f"Tự chấm sai: {CAU_TRUC_SAI}")
    tong = sum(diem.values())
    if tong < 8 or any(diem[k] == 0 for k in _TRUC_PHU_QUYET):
        return _loi(CAU_TU_CHAM_SAI)
    van_ban = _sach(ket_qua)
    if not van_ban:
        return _loi("Kết quả (ket_qua) không được để trống")
    dang = _sach(dang_noi_dung) or "general"
    conn = ops.conn
    moc = _moc_hoat_dong(ops)
    with _huy_khi_loi(conn):  # tự commit: ngoài `tac_gia`
        kq = ops.submit_task_draft_and_self_check(task_code=ma, draft_text=van_ban, content_format=dang)
    if not kq.get("ok"):
        return _loi(
            str(kq.get("message") or "Kết quả chưa qua kiểm văn mẫu tiếng Việt"),
            issues=kq.get("issues") or [],
            qa_score=kq.get("qa_score"),
        )
    with tac_gia(conn, vai):
        _gan_tac_gia(ops, ma, vai, moc, commit=False)
        conn.execute(
            "UPDATE office_tasks SET diem_tu_cham = ?, tu_cham_json = ?, gui_vai_ke_tiep = ?, updated_at = ? "
            "WHERE task_code = ?",
            (
                tong,
                json.dumps({**diem, "bang_chung": _sach(bang_chung)}, ensure_ascii=False),
                _sach(gui_vai_ke_tiep),
                now_iso(),
                ma,
            ),
        )
        ghi_hoat_dong(conn, ma, "tu_cham", tac_gia=vai, chi_tiet={"tong": tong, "truc": diem})
    _sau_khi_ghi(ops, ma)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma, diem_tu_cham=tong, qa_score=kq.get("self_qa_score"))


@_bat_loi
def cham_cheo(
    ops: "OfficeOperationsEngine",
    *,
    vai: str,
    ma: str,
    yeu_cau: int,
    du_kien: int,
    thuong_hieu: int,
    dung_duoc_ngay: int,
    trong_quyen_han: int,
    diem_sua: list[str] | None = None,
    ma_phien: str = "",
) -> dict[str, Any]:
    vai, ma = _slug(vai), _sach(ma)
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    nguoi_lam, nguoi_cham = str(row["assignee_slug"] or ""), str(row["reviewer_slug"] or "")
    # Phiếu chủ giao thẳng CEO (người làm = người chấm = ceo): không ai trên CEO để chấm chéo, nên CEO tự chấm và
    # phiếu luôn cần chủ duyệt (đạt thì vào Hộp thư, không bao giờ thẳng Xong).
    ceo_tu_cham = vai == nguoi_lam == nguoi_cham == "ceo"
    if vai == nguoi_lam and not ceo_tu_cham:
        return _loi("Người làm không tự chấm chéo phiếu của mình")
    if vai != nguoi_cham:
        return _loi(f"Chỉ người chấm ({nguoi_cham}) được chấm chéo phiếu này")
    if str(row["status"] or "") != "review":
        return _loi(f"Phiếu đang {_nhan(row)}, chưa tới bước chấm chéo")
    diem = _diem_5_truc(
        dict(
            yeu_cau=yeu_cau,
            du_kien=du_kien,
            thuong_hieu=thuong_hieu,
            dung_duoc_ngay=dung_duoc_ngay,
            trong_quyen_han=trong_quyen_han,
        )
    )
    if diem is None:
        return _loi(f"Chấm chéo sai: {CAU_TRUC_SAI}")
    if isinstance(diem_sua, str):
        diem_sua = [diem_sua]
    sua = [_sach(x) for x in (diem_sua or []) if _sach(x)]
    if not sua and (sum(diem.values()) < 8 or any(diem[k] == 0 for k in _TRUC_PHU_QUYET)):
        return _loi("Điểm này là trượt: ghi diem_sua, tối đa 3 điểm, mỗi điểm nói ở đâu, sai gì, sửa thành gì. Người làm chỉ sửa theo đó")
    if ceo_tu_cham:
        ops.conn.execute(
            "UPDATE office_tasks SET requires_ceo_approval = 1, chu_yeu_cau = 1, updated_at = ? WHERE task_code = ?", (now_iso(), ma)
        )
        ops.conn.commit()
    moc = _moc_hoat_dong(ops)
    with _huy_khi_loi(ops.conn):  # tự commit: ngoài `tac_gia`
        kq = ops.submit_peer_review(task_code=ma, **diem, three_fixes=sua or None)
    _gan_tac_gia(ops, ma, vai, moc)
    if kq["passed"]:
        lenh_chu.duyet_phieu_theo_lenh(ops, ma)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma, dat=bool(kq["passed"]), tong=int(kq["total_score"]))


@_bat_loi
def tao_viec_con(
    ops: "OfficeOperationsEngine",
    *,
    vai: str,
    tieu_de: str,
    nguoi_nhan: str,
    mo_ta: str = "",
    phieu_cha: str | None = None,
    loai_phieu: str | None = None,
    skill: str | None = None,
    loai_viec: str | None = None,
    han: str = "",
    uu_tien: str = "medium",
    rang_buoc: str = "",
    xong_khi: str = "",
    dau_vao: list[str] | None = None,
    phu_thuoc: str | None = None,
    can_chu_duyet: bool = False,
    can_ban_giao: bool = False,
    ngan_sach_vnd: int = 0,
    hanh_dong: str = "standard_work",
    duong_dung: str | None = None,
    video_tu_phieu: str | None = None,
    ma_lenh: str | None = None,
    ma_phien: str = "",
) -> dict[str, Any]:
    vai = _slug(vai)
    conn = ops.conn
    if vai != "ceo":
        nguoi_tao = ops._find_roster_row(vai)
        if nguoi_tao is None or int(nguoi_tao["is_department_head"] or 0) != 1:
            return _loi(CAU_CHI_CEO_TRUONG_PHONG)
    ten = " ".join(_sach(tieu_de).split())
    if not 1 <= len(ten) <= 200:
        return _loi("Tiêu đề phải dài 1 đến 200 ký tự")
    up = _slug(uu_tien) or "medium"
    if up not in UU_TIEN:
        return _loi(f"Mức ưu tiên không hợp lệ: {up} (chỉ nhận {', '.join(UU_TIEN)})")
    ngan_sach = _so_nguyen(ngan_sach_vnd if ngan_sach_vnd is not None else 0)
    if ngan_sach is None or ngan_sach < 0:
        return _loi("Ngân sách (ngan_sach_vnd) phải là số nguyên không âm")
    lenh = None
    if _sach(ma_lenh):
        if vai != "ceo":
            return _loi("Chỉ CEO giao phiếu theo lệnh của chủ (ma_lenh)")
        try:
            lenh = lenh_chu.kiem_lenh(conn, ma_lenh, _sach(ma_phien))
        except lenh_chu.LoiLenh as exc:
            return _loi(str(exc))
        chu_phieu = f"{_sach(tieu_de)}\n{_sach(mo_ta)}"
        if chan := lenh_chu.chan_tien(conn, lenh, ngan_sach=ngan_sach, hanh_dong=_slug(hanh_dong), chu=chu_phieu):
            return _loi(chan)
    loai = _slug(loai_phieu) or ("le" if vai == "ceo" else "con")
    cha = _sach(phieu_cha) or None
    if loai == "con" and not cha:
        return _loi("Phiếu con cần phieu_cha (mã phiếu phòng bạn đang làm)")
    cha_row = _doc(ops, cha) if cha else None
    if cha and cha_row is None:
        return _loi(f"Không có phiếu cha {cha}")
    nguon_video = _sach(video_tu_phieu) or None
    if nguon_video and not ke_thua(conn, [nguon_video]):
        return _loi(f"Phiếu {nguon_video} không có nhân vật, sản phẩm chủ chọn")
    if isinstance(dau_vao, str):
        dau_vao = [dau_vao]
    vao = "\n".join(_sach(x) for x in (dau_vao or []) if _sach(x))
    tham_so: dict[str, Any] = dict(
        title=ten,
        assignee_slug=_slug(nguoi_nhan),
        delegated_by=vai,
        ticket_type=loai,
        task_code=phieu_giao._ma_phieu_con(ops, cha) if (loai == "con" and cha) else None,
        parent_task_code=cha,
        goal_title=(_sach(cha_row["goal_title"]) if cha_row is not None else "") or "việc lẻ",
        skill_name=_sach(skill) or None,
        deadline_str=_sach(han),
        constraints_text=_sach(rang_buoc),
        depends_on_code=_sach(phu_thuoc) or None,
        requires_ceo_approval=True if can_chu_duyet else None,
        requires_ops_handoff=bool(can_ban_giao),
        budget_vnd=ngan_sach,
        action_type=_slug(hanh_dong) or "standard_work",
        initial_status="not_started",
    )
    if _sach(xong_khi):
        tham_so["done_criteria"] = _sach(xong_khi)
    # Tự commit: ngoài `tac_gia`; dòng `tao` lấy tác giả từ `delegated_by` (chính vai này).
    with _huy_khi_loi(conn):
        kq = ops.create_delegated_task(**tham_so)
    ma = str(kq["task_code"])
    with tac_gia(conn, vai):
        conn.execute(
            "UPDATE office_tasks SET mo_ta = ?, uu_tien = ?, loai_viec = ?, duong_dung = ?, dau_vao = ?, "
            "du_an_id = ?, muc_tieu_id = ?, video_chon = ?, updated_at = ? WHERE task_code = ?",
            (
                _sach(mo_ta),
                up,
                _sach(loai_viec) or None,
                _sach(duong_dung) or None,
                vao,
                cha_row["du_an_id"] if cha_row is not None else None,
                cha_row["muc_tieu_id"] if cha_row is not None else None,
                ke_thua(conn, [nguon_video, cha, _sach(phu_thuoc)]),
                now_iso(),
                ma,
            ),
        )
    if lenh is not None:
        lenh_chu.gan_phieu(conn, ma, str(lenh["ma"]))
    _sau_khi_ghi(ops, ma)
    nguoi = str(kq["assignee_slug"])
    hang_viec.danh_thuc(ops, nguoi, ly_do="giao_viec", ma_phieu=ma)
    _gan(ops, ma_phien, ma)
    return {
        "ok": True,
        "ma": ma,
        "nguoi_nhan": nguoi,
        "nguoi_cham": str(kq["reviewer_slug"] or ""),
        "trang_thai": trang_thai_hien_thi(_doc(ops, ma))["ma"],
    }


@_bat_loi
def dan_link_van_hanh(
    ops: "OfficeOperationsEngine", *, vai: str, ma: str, link: str, ghi_chu: str = "", ma_phien: str = ""
) -> dict[str, Any]:
    vai, ma = _slug(vai), _sach(ma)
    row = _doc(ops, ma)
    if row is None:
        return _khong_co(ma)
    nguoi_lam = str(row["assignee_slug"] or "")
    if vai not in (nguoi_lam, "ceo"):
        return _loi(f"Chỉ người làm ({nguoi_lam}) hoặc ceo được dán link vận hành")
    if str(row["status"] or "") != "awaiting_ops":
        return _loi(f"Phiếu đang {_nhan(row)}, chưa tới bước dán link vận hành")
    url = _sach(link)
    if not url:
        return _loi("Link vận hành (link) không được để trống")
    moc = _moc_hoat_dong(ops)
    with _huy_khi_loi(ops.conn):  # tự commit: ngoài `tac_gia`
        ops.complete_ops_handoff(ma, evidence_url=url, operator_note=_sach(ghi_chu))
    _gan_tac_gia(ops, ma, vai, moc)
    _gan(ops, ma_phien, ma)
    return _ket_qua(ops, ma)


# --- Lược đồ MCP và cửa chạy ------------------------------------------------------------------------------

_MA_PHIEN: dict[str, Any] = {"type": "string", "description": "Dòng 'Mã phiên này' do hook in ra"}
_MA: dict[str, Any] = {"type": "string", "description": "Mã phiếu, ví dụ 261209-01"}
_DIEM: dict[str, Any] = {"type": "integer", "minimum": 0, "maximum": 2}


def _luoc_do(ten: str, mo_ta: str, thuoc_tinh: dict[str, Any], bat_buoc: tuple[str, ...]) -> dict[str, Any]:
    return {
        "name": ten,
        "description": mo_ta,
        "inputSchema": {
            "type": "object",
            "required": [*bat_buoc, "ma_phien"],
            "properties": {**thuoc_tinh, "ma_phien": _MA_PHIEN},
        },
    }


MCP_CONG_CU_PHIEU: list[dict[str, Any]] = [
    _luoc_do(
        "phieu_cua_toi",
        "Xem phiếu của vai bạn theo thứ tự làm: dang_lam (đang làm, gồm phiếu bị trả về), cho_cham (chờ bạn chấm "
        "chéo), can_lam (cần làm, không bị chặn), dang_ket (đang kẹt). Không có việc thì có goi_y.",
        {},
        (),
    ),
    _luoc_do(
        "nhan_phieu",
        "Nhận phiếu của bạn để làm: phiếu Cần làm chuyển sang Đang làm. Phiếu đang làm hoặc bị trả về thì giữ "
        "nguyên. Phiếu đang bị chặn hoặc của vai khác thì không nhận được.",
        {"ma": _MA},
        ("ma",),
    ),
    _luoc_do(
        "binh_luan",
        "Viết một bình luận vào phiếu. Người làm, người chấm, người tạo phiếu, người làm của phiếu cha và ceo "
        "được bình luận.",
        {"ma": _MA, "noi_dung": {"type": "string", "description": "Nội dung bình luận, tiếng Việt có dấu"}},
        ("ma", "noi_dung"),
    ),
    _luoc_do(
        "doi_trang_thai",
        "Báo phiếu Kẹt (blocked, người làm hoặc người chấm, bắt buộc kèm ly_do; thiếu công cụ thì ghi "
        "THIEU_CONG_CU: <tên>), Huỷ phiếu (cancelled, chỉ người tạo phiếu), hoặc tự gỡ Kẹt (dang_lam, người làm "
        "hoặc người chấm, bắt buộc kèm ly_do là việc đã xong) khi lý do kẹt đã hết. Chỉ gỡ được Kẹt do vai AI "
        "báo; Kẹt do chủ hay máy chủ đặt thì chỉ chủ gỡ. CEO gỡ được Kẹt do mọi vai AI báo và kẹt kỹ thuật "
        "TAM_THOI, và đánh dấu phiếu của vai khác cần chủ bằng blocked kèm ly_do CHO_CHU: <điều chủ cần quyết>. "
        "Lỗi mạng tạm thời đã tự thử lại vẫn lỗi: ly_do bắt đầu bằng TAM_THOI:. Các bước khác đi bằng nhan_phieu, nop_ket_qua, "
        "cham_cheo, dan_link_van_hanh.",
        {
            "ma": _MA,
            "trang_thai": {"type": "string", "enum": ["blocked", "cancelled", "dang_lam"]},
            "ly_do": {"type": "string", "description": "Lý do kẹt, huỷ, hoặc việc đã xong khi gỡ Kẹt"},
        },
        ("ma", "trang_thai"),
    ),
    _luoc_do(
        "nop_ket_qua",
        "Người làm nộp kết quả kèm tự chấm 5 trục (mỗi trục 0-2, tổng từ 8, du_kien và trong_quyen_han lớn "
        "hơn 0). Kết quả phải qua kiểm văn mẫu tiếng Việt; đạt thì phiếu sang chờ chấm chéo và người chấm "
        "được đánh thức.",
        {
            "ma": _MA,
            "ket_qua": {"type": "string", "description": "Toàn bộ kết quả nộp"},
            "tu_cham": {
                "type": "object",
                "description": "Điểm tự chấm 5 trục, mỗi trục 0, 1 hoặc 2",
                "required": list(TRUC_CHAM),
                "properties": {k: _DIEM for k in TRUC_CHAM},
            },
            "bang_chung": {"type": "string", "description": "Bằng chứng cho điểm tự chấm (nguồn, mã FACT)"},
            "gui_vai_ke_tiep": {"type": "string", "description": "Lời gửi vai làm bước kế tiếp"},
            "dang_noi_dung": {"type": "string", "enum": list(_DANG_NOI_DUNG), "default": "general"},
        },
        ("ma", "ket_qua", "tu_cham"),
    ),
    _luoc_do(
        "cham_cheo",
        "Người chấm chấm chéo phiếu đang chờ chấm (5 trục, mỗi trục 0-2). Đạt khi tổng từ 8 và du_kien, "
        "trong_quyen_han lớn hơn 0; trượt thì ghi diem_sua (tối đa 3 điểm có thật, không thêm cho đủ), phiếu trả về người làm. Phiếu chủ "
        "giao thẳng ceo thì ceo tự chấm; đạt thì phiếu chờ chủ duyệt ở Hộp thư.",
        {
            "ma": _MA,
            **{k: _DIEM for k in TRUC_CHAM},
            "diem_sua": {"type": "array", "items": {"type": "string"}, "description": "Khi trượt: 1 đến 3 điểm cần sửa, mỗi điểm nói ở đâu, sai gì, sửa thành gì"},
        },
        ("ma", *TRUC_CHAM),
    ),
    _luoc_do(
        "tao_viec_con",
        "Tạo phiếu mới theo sơ đồ giao việc: ceo giao phiếu lẻ (le) hoặc phiếu phòng (phong); trưởng phòng giao "
        "phiếu con (con) trong phiếu phòng của mình cho người cùng phòng. Người nhận được đánh thức ngay.",
        {
            "tieu_de": {"type": "string"},
            "nguoi_nhan": {"type": "string", "description": "Mã vai người làm, ví dụ content"},
            "mo_ta": {"type": "string"},
            "phieu_cha": {"type": "string", "description": "Mã phiếu phòng (bắt buộc với phiếu con)"},
            "loai_phieu": {"type": "string", "enum": ["phong", "con", "le"]},
            "skill": {"type": "string"},
            "loai_viec": {"type": "string", "description": "Loại việc đúng như ghi trong ops/bots.md"},
            "han": {"type": "string"},
            "uu_tien": {"type": "string", "enum": list(UU_TIEN), "default": "medium"},
            "rang_buoc": {"type": "string"},
            "xong_khi": {"type": "string"},
            "dau_vao": {"type": "array", "items": {"type": "string"}, "description": "Tệp hoặc nguồn đầu vào"},
            "phu_thuoc": {"type": "string", "description": "Mã phiếu phải xong trước"},
            "can_chu_duyet": {"type": "boolean", "default": False},
            "can_ban_giao": {"type": "boolean", "default": False},
            "ngan_sach_vnd": {"type": "integer", "minimum": 0, "default": 0},
            "hanh_dong": {"type": "string", "default": "standard_work"},
            "duong_dung": {"type": "string"},
            "video_tu_phieu": {
                "type": "string",
                "description": "Mã phiếu có nhân vật, sản phẩm chủ chọn cho video. Phiếu cha hoặc phiếu phải xong "
                "trước đã có lựa chọn thì phiếu mới tự nhận, không cần ghi",
            },
            "ma_lenh": {
                "type": "string",
                "description": "Chỉ CEO: mã LC-… do ghi_lenh_chu trả, khi chủ vừa ra lệnh làm việc này. Phiếu qua chấm "
                "chéo thì được duyệt theo lệnh đó, không chờ chủ bấm",
            },
        },
        ("tieu_de", "nguoi_nhan"),
    ),
    _luoc_do(
        "dan_link_van_hanh",
        "Dán link bằng chứng vận hành (bài đã đăng, việc đã chạy) cho phiếu đang Chờ dán link; phiếu thành Xong. "
        "Người làm hoặc ceo được dán.",
        {
            "ma": _MA,
            "link": {"type": "string", "description": "Link bằng chứng"},
            "ghi_chu": {"type": "string"},
        },
        ("ma", "link"),
    ),
]

_HAM: dict[str, Callable[..., dict[str, Any]]] = {
    "phieu_cua_toi": phieu_cua_toi,
    "nhan_phieu": nhan_phieu,
    "binh_luan": binh_luan,
    "doi_trang_thai": doi_trang_thai,
    "nop_ket_qua": nop_ket_qua,
    "cham_cheo": cham_cheo,
    "tao_viec_con": tao_viec_con,
    "dan_link_van_hanh": dan_link_van_hanh,
}
_LUOC_DO: dict[str, dict[str, Any]] = {s["name"]: s["inputSchema"] for s in MCP_CONG_CU_PHIEU}


def chay_cong_cu(ops: "OfficeOperationsEngine", ten: str, args: Mapping[str, Any]) -> dict[str, Any]:
    """Cửa chạy một công cụ phiếu: vai lấy từ `ma_phien` (sổ phiên), không bao giờ từ tham số."""
    ten_sach = _sach(ten)
    ham = _HAM.get(ten_sach)
    if ham is None:
        return _loi(f"Không có công cụ phiếu {ten_sach!r} (chỉ có {', '.join(CONG_CU_PHIEU)})")
    a = _nfc_sau(dict(args or {}))
    ma_phien = _sach(a.get("ma_phien"))
    vai = hang_viec.vai_cua_phien(Path(ops.office_root), ma_phien)
    if vai is None:
        return _loi(CAU_CHUA_NHAN_VAI)
    luoc_do = _LUOC_DO[ten_sach]
    thieu = [k for k in luoc_do["required"] if k != "ma_phien" and a.get(k) is None]
    if thieu:
        return _loi(f"Thiếu tham số: {', '.join(thieu)}")
    kw = {k: v for k, v in a.items() if k in luoc_do["properties"] and k != "ma_phien"}
    try:
        return ham(ops, vai=vai, ma_phien=ma_phien, **kw)
    except _LOI_NGHIEP_VU as exc:
        return _loi(_cau_loi(exc))
