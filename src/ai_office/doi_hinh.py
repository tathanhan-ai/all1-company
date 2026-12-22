"""CEO tự bật, tắt vai module (`ai_office.doi_hinh`), chủ chốt ngày 22/12/2026.

Trước bản này CEO chỉ đề xuất, chủ phải tự sang trang Nhân sự bấm. Nay CEO gọi công cụ MCP `bat_tat_vai`; mọi giới hạn
nằm trong mã ở đây, không dựa vào lời dặn trong skill:

* Chỉ phiên CEO gọi được (vai lấy từ `ma_phien`; hook `office_hook.handle_chi_ceo` chốt mã phiên là của chính nó).
* Chỉ vai module có sẵn trong sổ nhân sự. Không tắt vai lõi, không tạo vai mới.
* `VAI_CHU_QUYET` (quảng cáo, tiêu tiền thật): chỉ chủ bật, tắt.
* `VAI_CHU_MO_TRUOC`: chủ bật lần đầu, sau đó CEO tự bật, tắt. `sale-cskh` hễ bật là máy đánh thức nó để trả lời khách
  thật (`tin_khach`); `san-xuat` là vai duy nhất chạy được lệnh trên máy.
* Lựa chọn của chủ thắng: vai chủ đã tắt thì CEO không bật lại; vai chủ vừa bật thì CEO không tắt trong
  `GIU_VAI_CHU_BAT`.
* Tối đa `TRAN_VAI_BAT` vai bật cùng lúc và `TRAN_DOI_MOI_NGAY` lần CEO đổi mỗi ngày (giờ Việt Nam).
* Không tắt vai còn phiếu chưa xong (đang làm hoặc đang là người chấm).

Chủ vừa ra lệnh (`ma_lenh` do `lenh_chu` cấp) thì các giới hạn trên không áp dụng, trừ vai lõi: lời chủ nói trong chat
hay trên web cũng là chủ chọn, nên ghi sổ là `BOI_CHU`.

Mỗi lần đổi ghi một dòng `doi_hinh_nhat_ky` và nhắn chủ một câu trên web. Đường của chủ (web, lệnh `ai-office`) cũng ghi
sổ này bằng `ghi_doi_hinh` để biết chủ đã chọn gì.
"""
from __future__ import annotations

import datetime as dt
import logging
import sqlite3
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import lenh_chu
from .hang_viec import vai_cua_phien
from .roster_catalog import resolve_canonical_slug
from .text_vn import nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

log = logging.getLogger(__name__)

CONG_CU_BAT_TAT_VAI = "bat_tat_vai"
VAI_CEO = "ceo"
BOI_CEO, BOI_CHU, BOI_LENH = "ceo", "chu", "lenh"  # lenh: `ai-office enable-role`, người cài đặt hoặc chủ đã cho chạy

VAI_CHU_QUYET = frozenset({"facebook-ads", "tiktok-ads", "google-ads"})
VAI_CHU_MO_TRUOC: dict[str, str] = {
    "sale-cskh": "vai này tự trả lời khách thật ngay khi bật",
    "san-xuat": "vai này chạy được lệnh trên máy",
}
TRAN_VAI_BAT = 12
TRAN_DOI_MOI_NGAY = 3
GIU_VAI_CHU_BAT = dt.timedelta(days=7)
LY_DO_TOI_THIEU = 10
_GIO_VN = dt.timezone(dt.timedelta(hours=7))

CAU_CHI_CEO = "Chỉ CEO được bật, tắt vai. Cần thêm người thì nhắn CEO."
CAU_CHU_BAM = "Mời chủ bật hoặc tắt ở trang Nhân sự, mục Bật / Tắt Chuyên Viên Mở Rộng."

_SCHEMA = """
CREATE TABLE IF NOT EXISTS doi_hinh_nhat_ky (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vai TEXT NOT NULL,
    bat INTEGER NOT NULL,
    boi TEXT NOT NULL,
    ly_do TEXT NOT NULL DEFAULT '',
    luc TEXT NOT NULL
)
"""

MCP_DOI_HINH: list[dict[str, Any]] = [
    {
        "name": CONG_CU_BAT_TAT_VAI,
        "description": (
            "Chỉ CEO: bật hoặc tắt một vai module của đội, mỗi lần một vai, không cần chờ chủ. Máy tự chép hồ sơ, skill, "
            "cập nhật ops/bots.md, sơ đồ web và báo chủ. Bật xong làm đúng việc ghi ở `buoc_tiep`. Bị từ chối thì làm theo "
            "câu `loi`, không tìm đường khác (không chạy lệnh ai-office, không gọi web, không sửa ops/bots.md). Chủ vừa bảo "
            "bật hay tắt thì gọi ghi_lenh_chu trước rồi đưa ma_lenh: vai nào cũng được. Không có lệnh của chủ thì vai quảng "
            "cáo không đổi được, vai sale-cskh và san-xuat cần chủ bật lần đầu."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["ma_phien", "vai", "bat", "ly_do"],
            "properties": {
                "ma_phien": {"type": "string", "description": "Dòng 'Mã phiên này' do hook in ra"},
                "vai": {"type": "string", "description": "Tên agent của vai module, ví dụ so-lieu"},
                "bat": {"type": "boolean", "description": "true là bật, false là tắt"},
                "ly_do": {
                    "type": "string",
                    "description": "Một câu cho chủ đọc: việc gì đang cần vai này, hoặc vì sao thôi dùng",
                },
                "ma_lenh": {"type": "string", "description": "Mã LC-… do ghi_lenh_chu trả, khi chủ vừa ra lệnh"},
            },
        },
    }
]


def _loi(cau: str) -> dict[str, Any]:
    return {"ok": False, "loi": nfc(cau)}


def _gio(now: dt.datetime | None) -> dt.datetime:
    return now if now is not None else dt.datetime.now(dt.timezone.utc)


def ghi_doi_hinh(
    conn: sqlite3.Connection, vai: str, bat: bool, *, boi: str, ly_do: str = "", now: dt.datetime | None = None
) -> None:
    """Ghi một lần bật hay tắt vai vào sổ đội hình (đã commit)."""
    conn.execute(_SCHEMA)
    conn.execute(
        "INSERT INTO doi_hinh_nhat_ky (vai, bat, boi, ly_do, luc) VALUES (?, ?, ?, ?, ?)",
        (
            nfc(str(vai)).strip().lower(),
            int(bool(bat)),
            boi,
            " ".join(nfc(str(ly_do)).split())[:500],
            _gio(now).astimezone(dt.timezone.utc).isoformat(timespec="seconds"),
        ),
    )
    conn.commit()


def _nhat_ky(conn: sqlite3.Connection, vai: str) -> list[tuple[bool, str, dt.datetime]]:
    """Các lần đổi của một vai, mới nhất trước: (bật, bởi ai, lúc nào)."""
    conn.execute(_SCHEMA)
    return [
        (bool(r[0]), str(r[1]), dt.datetime.fromisoformat(str(r[2])))
        for r in conn.execute("SELECT bat, boi, luc FROM doi_hinh_nhat_ky WHERE vai = ? ORDER BY id DESC", (vai,))
    ]


def _so_lan_ceo_doi_hom_nay(conn: sqlite3.Connection, now: dt.datetime) -> int:
    conn.execute(_SCHEMA)
    hom_nay = now.astimezone(_GIO_VN).date()
    return sum(
        dt.datetime.fromisoformat(str(r[0])).astimezone(_GIO_VN).date() == hom_nay
        for r in conn.execute("SELECT luc FROM doi_hinh_nhat_ky WHERE boi = ?", (BOI_CEO,))
    )


def _phieu_con_mo(conn: sqlite3.Connection, vai: str) -> list[str]:
    return [
        str(r[0])
        for r in conn.execute(
            "SELECT task_code FROM office_tasks WHERE (assignee_slug = ? OR reviewer_slug = ?) "
            "AND status NOT IN ('done', 'cancelled') ORDER BY task_code",
            (vai, vai),
        )
    ]


def _ly_do_tu_choi(ops: "OfficeOperationsEngine", vai: str, ten: str, bat: bool, now: dt.datetime) -> str | None:
    """Câu từ chối nếu CEO chưa được đổi vai này lúc này; được thì None."""
    if vai in VAI_CHU_QUYET:
        return f"{ten} là vai quảng cáo, tiêu tiền thật nên chỉ chủ bật, tắt. {CAU_CHU_BAM}"
    lich_su = _nhat_ky(ops.conn, vai)
    cua_chu = next((d for d in lich_su if d[1] != BOI_CEO), None)
    if bat:
        if cua_chu is not None and not cua_chu[0]:
            return f"Chủ đã tắt {ten} nên CEO không bật lại. {CAU_CHU_BAM}"
        # Sổ chỉ có dòng của vai này khi nó từng được bật: CEO không tự bật lần đầu được.
        if vai in VAI_CHU_MO_TRUOC and not lich_su:
            return f"{ten} cần chủ bật lần đầu vì {VAI_CHU_MO_TRUOC[vai]}. {CAU_CHU_BAM}"
        so_bat = len(ops.get_roster(active_only=True))
        if so_bat >= TRAN_VAI_BAT:
            return f"Đội đang bật {so_bat} vai, đã chạm trần {TRAN_VAI_BAT}. Tắt bớt vai ít việc rồi bật lại, hoặc mời chủ bật."
    else:
        if lich_su and lich_su[0][0] and lich_su[0][1] != BOI_CEO and now - lich_su[0][2] < GIU_VAI_CHU_BAT:
            return f"Chủ vừa bật {ten} trong {GIU_VAI_CHU_BAT.days} ngày qua nên CEO chưa được tắt. {CAU_CHU_BAM}"
        con_mo = _phieu_con_mo(ops.conn, vai)
        if con_mo:
            return (
                f"{ten} còn {len(con_mo)} phiếu chưa xong ({', '.join(con_mo[:5])}). Làm xong, giao lại hoặc huỷ các "
                "phiếu đó rồi mới tắt."
            )
    if _so_lan_ceo_doi_hom_nay(ops.conn, now) >= TRAN_DOI_MOI_NGAY:
        return f"Hôm nay CEO đã đổi đội hình {TRAN_DOI_MOI_NGAY} lần, hết lượt. Để sang ngày mai, hoặc mời chủ bấm."
    return None


def _buoc_tiep(root: Path, vai: str) -> str:
    """Việc CEO làm ngay sau khi bật: gọi đoạn chat chờ sẵn, hoặc mở bù."""
    from .desktop_bridge import doan_chat_cho_goi, parse_session_register

    cho = doan_chat_cho_goi(root, vai)
    if cho is not None:
        return (
            f"Nhắn đúng một dòng `/nhan-vai {cho['ten']}` tới {cho['local_id']}, rồi giao phiếu bằng tao_viec_con. "
            "Không mở đoạn chat mới."
        )
    if any(
        r["vai"] == vai and "ĐANG DÙNG" in nfc(r["trang_thai_so"]).upper() for r in parse_session_register(root)["rows"]
    ):
        return "Đoạn chat của vai đang dùng được. Giao phiếu bằng tao_viec_con."
    return "Vai chưa có đoạn chat: làm phần B của skill mo-doan-chat, rồi giao phiếu bằng tao_viec_con."


def _bao_chu(ops: "OfficeOperationsEngine", cau: str, *, ma_phien: str, vai: str, bat: bool) -> bool:
    """Nhắn chủ một câu trên web. Vai đã đổi xong rồi nên lỗi ở đây không được làm hỏng kết quả."""
    from .desktop_bridge import post_reply

    try:
        post_reply(ops.conn, content=cau, session_id=ma_phien, meta={"doi_hinh": vai, "bat": bat})
        return True
    except (sqlite3.Error, ValueError) as exc:
        log.warning("Đã đổi vai %s nhưng chưa nhắn được chủ trên web: %s", vai, type(exc).__name__)
        return False


def bat_tat_vai(
    ops: "OfficeOperationsEngine", args: Mapping[str, Any], *, now: dt.datetime | None = None
) -> dict[str, Any]:
    """Cửa chạy công cụ `bat_tat_vai`. Lỗi nghiệp vụ trả `{"ok": False, "loi": "<câu tiếng Việt>"}`."""
    ma_phien = nfc(str(args.get("ma_phien") or "")).strip()
    if vai_cua_phien(Path(ops.office_root), ma_phien) != VAI_CEO:
        return _loi(CAU_CHI_CEO)
    bat = args.get("bat")
    if not isinstance(bat, bool):
        return _loi("bat phải là true (bật) hoặc false (tắt).")
    ly_do = " ".join(nfc(str(args.get("ly_do") or "")).split())
    if len(ly_do) < LY_DO_TOI_THIEU:
        return _loi("Thiếu ly_do: viết một câu cho chủ hiểu vì sao cần bật hoặc tắt vai này.")

    ten_goi = nfc(str(args.get("vai") or "")).strip()
    slug = resolve_canonical_slug(ten_goi) if ten_goi else ""
    dong = next((r for r in ops.get_roster(active_only=False) if r["slug"] == slug), None)
    if dong is None:
        return _loi(f"Không có vai '{ten_goi}' trong đội. Vai mới ngoài danh sách do chủ quyết (skill them-nhan-su).")
    vai, ten = str(dong["slug"]), nfc(str(dong["display_name"]))
    if dong["tier"] == "core":
        return _loi(f"{ten} là vai lõi, luôn bật.")
    if bool(dong["active"]) == bat:
        kq = {"ok": True, "vai": vai, "dang_bat": bat, "da_doi": False}
        return {**kq, "buoc_tiep": _buoc_tiep(Path(ops.office_root), vai)} if bat else kq

    luc = _gio(now)
    ma_lenh = ""
    if args.get("ma_lenh"):
        try:
            lenh = lenh_chu.kiem_lenh(ops.conn, args["ma_lenh"], ma_phien, luc)
        except lenh_chu.LoiLenh as exc:
            return _loi(str(exc))
        if lenh_chu.bao_dung(lenh, "bat_vai" if bat else "tat_vai"):
            return _loi(lenh_chu.CAU_BI_CHAN)
        ma_lenh = str(lenh["ma"])
    else:
        tu_choi = _ly_do_tu_choi(ops, vai, ten, bat, luc)
        if tu_choi is not None:
            return _loi(f"{tu_choi} Chủ vừa bảo thì gọi ghi_lenh_chu rồi gọi lại kèm ma_lenh.")
    con_mo = [] if bat else _phieu_con_mo(ops.conn, vai)

    if bat:
        ops.enable_role(vai)
        ops.danh_dau_da_goi(vai)
    else:
        ops.disable_role(vai)
    ghi_doi_hinh(ops.conn, vai, bat, boi=BOI_CHU if ma_lenh else BOI_CEO, ly_do=ly_do, now=luc)

    from .pixel_sync import push_roster_sync

    push_roster_sync(
        ops.roster_preset, ops.get_roster(active_only=True), action="enable" if bat else "disable", slug=vai,
        root=ops.office_root,
    )
    if ma_lenh:
        lenh_chu.ghi_viec(ops.conn, ma_lenh, "doi_hinh", f"{'bật' if bat else 'tắt'} vai {ten}", now=luc)
        kq = {"ok": True, "vai": vai, "dang_bat": bat, "da_doi": True}
        if con_mo:
            kq["phieu_con_mo"] = con_mo[:20]
        return {
            **kq,
            "buoc_tiep": _buoc_tiep(Path(ops.office_root), vai)
            if bat
            else "Giao lại hoặc huỷ các phiếu ở phieu_con_mo, rồi báo chủ." if con_mo else "Báo chủ một câu.",
        }
    da_bao = _bao_chu(
        ops,
        f"Em vừa {'bật' if bat else 'tắt'} vai {ten}. Lý do: {ly_do.rstrip('.')}. "
        f"Anh/chị muốn đổi lại thì bấm ở trang Nhân sự, em sẽ giữ theo lựa chọn đó.",
        ma_phien=ma_phien,
        vai=vai,
        bat=bat,
    )
    kq = {
        "ok": True,
        "vai": vai,
        "dang_bat": bat,
        "da_doi": True,
        "da_bao_chu": da_bao,
        "con_lai_hom_nay": max(0, TRAN_DOI_MOI_NGAY - _so_lan_ceo_doi_hom_nay(ops.conn, luc)),
    }
    return {**kq, "buoc_tiep": _buoc_tiep(Path(ops.office_root), vai)} if bat else kq
