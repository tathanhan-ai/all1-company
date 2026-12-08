"""Bốn công cụ MCP của vai Đăng bài (`dang-bai`): đọc lượt hẹn giờ, kiểm từng bài, ghi sổ, ghi cảnh báo Facebook.

AI không tự quyết bài nào được đăng: mọi thứ đọc từ lượt `.memory/luot-hen-gio.json`, lô bài tuần và sổ duyệt của chủ.
Hàm nhận `now` và `notify` để test thay được; công cụ MCP gọi với giá trị mặc định.
"""

from __future__ import annotations

import json
import os
import sqlite3
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from . import so_duyet, thong_bao
from .bai_tuan import VN_TZ, BaiDang, _gio_vn, content_hash, gio_bang_chu, load_week, tuan_mac_dinh
from .luot_hen_gio import doc_luot

CANH_BAO_REL = ".memory/canh-bao-facebook.json"
TEP_TOI_DA = 9_961_472  # 9,5 MB, trần của file_upload qua hook
CACH_GIO_HEN_PHUT = 20
DONG_AI = "Video có sử dụng AI"
DUOI_VIDEO = frozenset({".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".wmv", ".mpg", ".mpeg"})
TRANG_THAI_GHI = ("da_hen", "da_len", "loi", "gui_chu_tu_dang")
GIO_NGHI = (6, 24, 72)
LICH_SU_NGAY = 30


def _gio(t: datetime | None) -> datetime:
    return _gio_vn(t) if t is not None else so_duyet.bay_gio()


def _bai_cua_lo(root: Path, ma_bai: str, now: datetime) -> BaiDang | None:
    thu_hai = tuan_mac_dinh(root, now.astimezone(VN_TZ).date())
    for monday in (thu_hai, thu_hai + timedelta(days=7)):
        try:
            for b in load_week(root, monday):
                if b.ma_bai == ma_bai:
                    return b
        except (OSError, ValueError, KeyError):
            continue
    return None


def _tuyet_doi(root: Path, rel: str) -> Path:
    return (Path(root).resolve() / rel).resolve()


def _loai_tep(tep: list[str]) -> str:
    return "thuoc_phim" if tep and Path(tep[0]).suffix.lower() in DUOI_VIDEO else "anh"


def canh_bao_con_han(root: Path, now: datetime) -> str | None:
    """Lý do (tiếng Việt) nếu còn cảnh báo Facebook chưa hết hạn, hoặc None. Tệp hỏng coi là còn cảnh báo."""
    path = Path(root) / CANH_BAO_REL
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        het_han = _gio_vn(datetime.fromisoformat(str(data["het_han"])))
        ly_do = str(data.get("ly_do") or "").strip()
    except Exception:  # noqa: BLE001
        return "Tệp cảnh báo Facebook đọc không được nên tạm coi là đang có cảnh báo."
    if now < het_han:
        return f"Facebook đang có cảnh báo (nghỉ đến {het_han.strftime('%H:%M %d/%m/%Y')}): {ly_do or 'không ghi lý do'}."
    return None


def dang_bai_luot(root: Path, conn: sqlite3.Connection | None = None, *, now: datetime | None = None) -> dict[str, Any]:
    now = _gio(now)
    luot = doc_luot(root, now)
    if luot is None:
        return {"bai": [], "ly_do": "Chưa có lượt hẹn giờ đã duyệt (hoặc lượt đã hết hạn)."}
    if luot["loai"] != "hen-gio":
        return {"bai": [], "ly_do": "Lượt đang mở không phải lượt hẹn giờ."}
    out: list[dict[str, Any]] = []
    for muc in luot["bai"]:
        b = _bai_cua_lo(root, muc["ma_bai"], now)
        if b is None:
            continue
        gio = _gio_vn(b.gio_dang)
        tep = [str(_tuyet_doi(root, t["duong"])) for t in muc.get("tep", [])]
        out.append(
            {
                "ma_bai": b.ma_bai,
                "ma_bam": muc["ma_bam"],
                "gio_dang": gio.isoformat(),
                "gio_chu": gio_bang_chu(gio),
                "ngay": gio.strftime("%d/%m/%Y"),
                "gio": gio.strftime("%H"),
                "phut": gio.strftime("%M"),
                "loai": _loai_tep(tep),
                "chu_thich": b.chu_thich,
                "tep": tep,
                "co_ai": b.co_ai,
            }
        )
    if not out:
        return {"bai": [], "ly_do": "Lượt không có bài nào đọc được từ lô bài tuần."}
    return {"bai": out}


def dang_bai_kiem(
    root: Path, conn: sqlite3.Connection, ma_bai: str, ma_bam: str, *, now: datetime | None = None
) -> dict[str, Any]:
    def khong(ly_do: str) -> dict[str, Any]:
        return {"duoc_dang": False, "ly_do": ly_do}

    now = _gio(now)
    dang_dung, ly_do_dung = so_duyet.paused(conn)
    if dang_dung:
        return khong("Chủ đang tạm dừng đăng bài" + (f": {ly_do_dung}" if ly_do_dung else "."))
    canh_bao = canh_bao_con_han(root, now)
    if canh_bao:
        return khong(canh_bao)
    luot = doc_luot(root, now)
    if luot is None or luot["loai"] != "hen-gio":
        return khong("Không có lượt hẹn giờ đang mở.")
    if not any(b["ma_bai"] == ma_bai and b["ma_bam"] == ma_bam for b in luot["bai"]):
        return khong("Bài này không nằm trong lượt hẹn giờ đang mở.")
    if so_duyet.trang_thai_bai(conn, ma_bai, ma_bam) != "dong_y":
        return khong("Chủ chưa đồng ý bản nội dung này (hoặc đã hoàn tác, hoặc nội dung đổi sau khi duyệt).")
    b = _bai_cua_lo(root, ma_bai, now)
    if b is None:
        return khong("Không tìm thấy bài trong lô bài tuần.")
    if content_hash(root, b) != ma_bam:
        return khong("Nội dung bài đã đổi so với bản chủ duyệt (mã băm không khớp).")
    if b.co_ai and DONG_AI not in b.chu_thich:
        return khong(f"Bài có dùng AI nhưng chú thích thiếu dòng \"{DONG_AI}\".")
    for rel in b.tep:
        full = _tuyet_doi(root, rel)
        try:
            kich_thuoc = full.stat().st_size
        except OSError:
            return khong(f"Không đọc được tệp {rel}.")
        if kich_thuoc > TEP_TOI_DA:
            return khong(f"Tệp {rel} quá lớn: Business Suite chỉ nhận tối đa 9,5 MB.")
    if _gio_vn(b.gio_dang) < now + timedelta(minutes=CACH_GIO_HEN_PHUT):
        return khong(f"Giờ đăng còn chưa đầy {CACH_GIO_HEN_PHUT} phút nữa (hoặc đã qua), không hẹn giờ được.")
    row = conn.execute(
        "SELECT 1 FROM fanpage_post_log WHERE ma_bai = ? AND ma_bam = ? AND trang_thai IN ('da_hen', 'da_len') LIMIT 1",
        (ma_bai, ma_bam),
    ).fetchone()
    if row is not None:
        return khong("Bài này đã được hẹn giờ hoặc đã lên rồi, không hẹn lại.")
    return {"duoc_dang": True, "ly_do": "Đủ điều kiện hẹn giờ."}


def dang_bai_ghi_so(
    conn: sqlite3.Connection,
    ma_bai: str,
    ma_bam: str,
    trang_thai: str,
    gio_dang: str = "",
    link: str = "",
    ghi_chu: str = "",
    *,
    notify: Callable[[str], Any] | None = None,
) -> dict[str, Any]:
    if trang_thai not in TRANG_THAI_GHI:
        return {"ok": False, "ly_do": f"trang_thai phải là một trong {', '.join(TRANG_THAI_GHI)}."}
    id_ = so_duyet.ghi_dang(
        conn, ma_bai=ma_bai, ma_bam=ma_bam, trang_thai=trang_thai, gio_dang=gio_dang, link=link, ghi_chu=ghi_chu
    )
    if trang_thai in ("loi", "gui_chu_tu_dang"):
        nhan = "Lỗi khi hẹn giờ" if trang_thai == "loi" else "Cần người đăng tay"
        text = f"{nhan}: bài {ma_bai}." + (f" {ghi_chu}" if ghi_chu else "")
        try:
            (notify or thong_bao.gui_nguoi_cai_dat)(text)
        except Exception:  # noqa: BLE001 - Telegram hỏng không được làm hỏng việc ghi sổ
            pass
    return {"ok": True, "id": id_, "trang_thai": trang_thai}


def _doc_lich_su(path: Path) -> list[datetime]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    if not isinstance(data, dict):
        return []
    luc: list[Any] = list(data.get("lich_su") or [])
    if data.get("luc"):
        luc.append(data["luc"])
    out: list[datetime] = []
    for v in luc:
        try:
            out.append(_gio_vn(datetime.fromisoformat(str(v))))
        except ValueError:
            continue
    return out


def dang_bai_canh_bao(
    root: Path, ly_do: str, *, now: datetime | None = None, notify: Callable[[str], Any] | None = None
) -> dict[str, Any]:
    now = _gio(now)
    path = Path(root) / CANH_BAO_REL
    giu = [t for t in _doc_lich_su(path) if now - t <= timedelta(days=LICH_SU_NGAY)]
    gan = sum(1 for t in giu if now - t <= timedelta(days=7))
    gio_nghi = GIO_NGHI[min(gan, 2)]
    het_han = now + timedelta(hours=gio_nghi)
    lich_su = sorted(set(giu))
    body = {
        "luc": now.isoformat(),
        "het_han": het_han.isoformat(),
        "ly_do": str(ly_do or "").strip(),
        "lich_su": [t.isoformat() for t in lich_su],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    try:
        (notify or thong_bao.gui_nguoi_cai_dat)(
            f"Facebook có cảnh báo: {body['ly_do']}. Đăng bài nghỉ {gio_nghi} giờ, đến {het_han.strftime('%H:%M %d/%m/%Y')}."
        )
    except Exception:  # noqa: BLE001
        pass
    return {"het_han": body["het_han"], "gio_nghi": gio_nghi}


__all__ = ["dang_bai_luot", "dang_bai_kiem", "dang_bai_ghi_so", "dang_bai_canh_bao", "canh_bao_con_han"]
