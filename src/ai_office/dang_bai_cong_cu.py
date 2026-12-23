"""Bốn công cụ MCP của vai Đăng bài (`dang-bai`): đọc lượt hẹn giờ, kiểm từng bài, ghi sổ, ghi cảnh báo Facebook.

AI không tự quyết bài nào được đăng: mọi thứ đọc từ lượt `.memory/luot-hen-gio.json`, lô bài tuần và sổ duyệt của chủ.
Hàm nhận `now` và `notify` để test thay được; công cụ MCP gọi với giá trị mặc định.
"""

from __future__ import annotations

import hashlib
import json
import sqlite3
import urllib.parse
import uuid
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from . import dang_bai_phan, nhieu_cong_ty, so_duyet, thong_bao
from .bai_tuan import (
    DONG_AI,
    TEP_GAN_THANG,
    TEP_TOI_DA,
    VN_TZ,
    BaiDang,
    _gio_vn,
    content_hash,
    gio_bang_chu,
    kiem_tinh,
    load_week,
    monday_of,
)
from .chrome_ma_duyet import khuon_doan_ghep
from .luot_hen_gio import doc_luot
from .thay_tep import thay_tep

CANH_BAO_REL = ".memory/canh-bao-facebook.json"
CACH_GIO_HEN_PHUT = 20
DUOI_VIDEO = frozenset({".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm", ".wmv", ".mpg", ".mpeg"})
TRANG_THAI_GHI = ("dang_hen", "da_hen", "da_len", "loi", "gui_chu_tu_dang", "go_khoi_lich")
# Một dòng nào trong số này cho (ma_bai, ma_bam) là chặn hẹn lại; "loi" một mình không chặn (lỗi trước khi giữ chỗ).
TRANG_THAI_CHAN = so_duyet.TRANG_THAI_CHAN
MAY_CHU_LINK = frozenset({"facebook.com", "www.facebook.com", "m.facebook.com", "business.facebook.com", "fb.com", "www.fb.com", "fb.watch"})
GIO_NGHI = (6, 24, 72)
LICH_SU_NGAY = 30


def _gio(t: datetime | None) -> datetime:
    return _gio_vn(t) if t is not None else so_duyet.bay_gio()


def _bai_cua_lo(root: Path, ma_bai: str, now: datetime) -> BaiDang | None:
    thu_hai = monday_of(now.astimezone(VN_TZ).date())
    for monday in (thu_hai, thu_hai + timedelta(days=7)):
        try:
            for b in load_week(root, monday):
                if b.ma_bai == ma_bai:
                    return b
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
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


def _sha_tep(full: Path) -> str | None:
    h = hashlib.sha256()
    try:
        with full.open("rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
    except OSError:
        return None
    return h.hexdigest()


def bai_khop_duyet(
    root: Path, conn: sqlite3.Connection, muc: dict[str, Any], now: datetime
) -> tuple[BaiDang | None, str]:
    """Kiểm chung của luot và kiem: một mục của lượt có đúng là bản chủ đã duyệt không.

    Cần đủ: chủ đồng ý đúng (ma_bai, ma_bam); tệp của lượt trùng tệp trong lô bài (cùng thứ tự); sha256 từng tệp
    trong lượt bằng sha256 tệp trên đĩa lúc này; mã băm tính lại từ lô bài bằng ma_bam. Trả (bài, "") hoặc (None, lý do).

    Chốt an toàn: `_sha_tep` và `content_hash` đều băm thật, không dùng bộ nhớ đệm của đường hiển thị web.
    """
    ma_bai, ma_bam = str(muc["ma_bai"]), str(muc["ma_bam"])
    if so_duyet.trang_thai_bai(conn, ma_bai, ma_bam) != "dong_y":
        return None, "Chủ chưa đồng ý bản nội dung này (hoặc đã hoàn tác, hoặc nội dung đổi sau khi duyệt)."
    b = _bai_cua_lo(root, ma_bai, now)
    if b is None:
        return None, "Không tìm thấy bài trong lô bài tuần."
    tep_luot = muc.get("tep") or []
    if [t["duong"] for t in tep_luot] != list(b.tep):
        return None, "Tệp trong lượt không trùng tệp của bài trong lô bài tuần."
    for t in tep_luot:
        if _sha_tep(_tuyet_doi(root, t["duong"])) != t["sha256"]:
            return None, f"Tệp {t['duong']} đã khác mã băm ghi trong lượt (tệp bị đổi hoặc không đọc được)."
    if content_hash(root, b) != ma_bam:
        return None, "Nội dung bài đã đổi so với bản chủ duyệt (mã băm không khớp)."
    return b, ""


def _tep_chi_tiet(root: Path, muc: dict[str, Any]) -> list[dict[str, Any]]:
    """Mỗi tệp của mục lượt: đường dẫn tuyệt đối, sha256, cỡ, các phần chia sẵn và đoạn ghép (tệp lớn hơn 9,5 MB).

    Tệp nhỏ: `phan` rỗng, `doan_ghep` None (gắn thẳng như cũ). Lỗi chia (OSError, ValueError) để người gọi bỏ qua bài.
    """
    out: list[dict[str, Any]] = []
    for t in muc.get("tep") or []:
        full = _tuyet_doi(root, t["duong"])
        co = full.stat().st_size
        phan: list[str] = []
        doan: str | None = None
        if co > TEP_GAN_THANG:
            doan = khuon_doan_ghep(t["sha256"], full.suffix.lower().lstrip("."))
            phan = [str(p) for p in dang_bai_phan.chia_phan(root, full, t["sha256"])]
        out.append({"duong": str(full), "sha256": t["sha256"], "co": co, "phan": phan, "doan_ghep": doan})
    return out


def _don_phan_cu(root: Path, luot: dict[str, Any] | None) -> None:
    """Xoá thư mục phần chia không thuộc lượt đang mở và cũ hơn 2 ngày; lỗi dọn không làm hỏng việc lấy lượt."""
    giu = {t["sha256"] for b in (luot or {}).get("bai") or [] for t in b.get("tep") or []}
    try:
        dang_bai_phan.don_phan(root, giu)
    except Exception:  # noqa: BLE001
        pass


def dang_bai_luot(root: Path, conn: sqlite3.Connection | None = None, *, now: datetime | None = None) -> dict[str, Any]:
    """Các bài của lượt hẹn giờ khớp bản chủ đã duyệt, sẵn để vai Đăng bài hẹn giờ trên Business Suite.

    Mỗi bài có `tep` (đường dẫn tuyệt đối, như cũ) và `tep_chi_tiet` (`duong`, `sha256`, `co`, `phan`, `doan_ghep`):
    tệp lớn hơn 9,5 MB được chia sẵn thành các phần trong `.memory/dang-bai/phan/<sha256>/` để gắn từng phần rồi ghép
    trong trang bằng `doan_ghep`. Bài không chia được (đĩa đầy, tệp đổi giữa chừng) nằm trong `bo_qua` kèm lý do.
    Máy có từ hai công ty thì kèm `kiem_trang`: Trang của công ty này, để so với Trang trình soạn đang mở.
    """
    now = _gio(now)
    if conn is not None:
        dang_dung, ly_do_dung = so_duyet.paused(conn)
        if dang_dung:
            return {"bai": [], "ly_do": "Chủ đang tạm dừng đăng bài" + (f": {ly_do_dung}" if ly_do_dung else ".")}
    canh_bao = canh_bao_con_han(root, now)
    if canh_bao:
        return {"bai": [], "ly_do": canh_bao}
    luot = doc_luot(root, now)
    _don_phan_cu(root, luot)
    if luot is None:
        return {"bai": [], "ly_do": "Chưa có lượt hẹn giờ đã duyệt (hoặc lượt đã hết hạn)."}
    if luot["loai"] != "hen-gio":
        return {"bai": [], "ly_do": "Lượt đang mở không phải lượt hẹn giờ."}
    out: list[dict[str, Any]] = []
    bo_qua: list[dict[str, str]] = []
    for muc in luot["bai"]:
        if conn is None:
            continue
        b, _ly_do = bai_khop_duyet(root, conn, muc, now)
        if b is None:
            continue
        try:
            chi_tiet = _tep_chi_tiet(root, muc)
        except (OSError, ValueError) as exc:
            bo_qua.append({"ma_bai": b.ma_bai, "ly_do": f"Không chuẩn bị được các phần của tệp lớn: {exc}"})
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
                "tep_chi_tiet": chi_tiet,
                "co_ai": b.co_ai,
            }
        )
    them = {"bo_qua": bo_qua} if bo_qua else {}
    if not out:
        return {"bai": [], "ly_do": "Lượt không có bài nào khớp bản chủ đã duyệt.", **them}
    if thieu := nhieu_cong_ty.thieu_trang_rieng(root):
        return {"bai": [], "ly_do": thieu, **them}
    if len(nhieu_cong_ty.dang_chay()) > 1:
        them["kiem_trang"] = nhieu_cong_ty.trang_facebook(root)
    return {"bai": out, **them}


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
    if thieu := nhieu_cong_ty.thieu_trang_rieng(root):
        return khong(thieu)
    muc = next(b for b in luot["bai"] if b["ma_bai"] == ma_bai and b["ma_bam"] == ma_bam)
    b, ly_do_khop = bai_khop_duyet(root, conn, muc, now)
    if b is None:
        return khong(ly_do_khop)
    tinh = kiem_tinh(root, b)
    if tinh:
        return khong(tinh[0])
    if _gio_vn(b.gio_dang) < now + timedelta(minutes=CACH_GIO_HEN_PHUT):
        return khong(f"Giờ đăng còn chưa đầy {CACH_GIO_HEN_PHUT} phút nữa (hoặc đã qua), không hẹn giờ được.")
    chan = so_duyet.bai_bi_chan(conn, ma_bai)
    if chan is not None:
        return khong(
            f"Bài này đã có dòng \"{chan}\" trong sổ đăng bài (đã giữ chỗ, hẹn, lên, hoặc giao người đăng tay; "
            "tính cả bản cũ chưa gỡ khỏi lịch), không hẹn lại; người cài đặt xử lý."
        )
    return {"duoc_dang": True, "ly_do": "Đủ điều kiện hẹn giờ."}


def _link_facebook(link: str) -> bool:
    try:
        u = urllib.parse.urlsplit(str(link or "").strip())
        return u.scheme == "https" and (u.hostname or "").lower() in MAY_CHU_LINK and u.username is None and u.port in (None, 443)
    except ValueError:
        return False


def dang_bai_go_kiem(root: Path, conn: sqlite3.Connection, ma_bai: str, *, now: datetime | None = None) -> dict[str, Any]:
    """Vai Đăng bài: chủ có thật sự muốn gỡ bài này khỏi lịch Facebook không, đọc từ sổ duyệt (không tin lời nhắn).

    `duoc_go` khi bài còn đang hẹn, chưa tới giờ, không có cảnh báo Facebook, và lần quyết mới nhất của chủ với bài là
    "bỏ" (chủ bấm Gỡ khỏi lịch trên trang quản trị, chỉ chủ có khoá mới bấm được) hoặc chủ đang tạm dừng đăng bài.
    Kèm giờ đăng và dòng chữ đầu để tìm đúng bài trong "Đã lên lịch".
    """
    now = _gio(now)
    ma_bai = str(ma_bai or "").strip()
    kq: dict[str, Any] = {"duoc_go": False, "ma_bai": ma_bai}
    canh_bao = canh_bao_con_han(root, now)
    if canh_bao:
        return {**kq, "ly_do": "Facebook đang cảnh báo, không bấm gì trên Chrome. " + canh_bao}
    bai = next((b for b in so_duyet.bai_dang_hen(conn, root, now) if b.ma_bai == ma_bai), None)
    if bai is None:
        return {**kq, "ly_do": "Bài này không còn đang hẹn trên Facebook (đã lên, đã gỡ, đã quá giờ hoặc sai mã)."}
    gio = _gio_vn(bai.gio_dang)
    kq.update(
        ma_bam=so_duyet.ban_duyet_moi_nhat(conn, ma_bai) or "",
        gio_dang=gio.isoformat(),
        ngay=gio.strftime("%d/%m/%Y"),
        gio=gio.strftime("%H"),
        phut=gio.strftime("%M"),
        dong_dau=next((d.strip() for d in str(bai.chu_thich or "").splitlines() if d.strip()), "")[:120],
    )
    dang_dung = so_duyet.paused(conn)[0]
    row = conn.execute(
        "SELECT hanh_dong, luc, nguon FROM owner_approvals WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (ma_bai,)
    ).fetchone()
    if row is not None and str(row[0]) == "bo":
        return {**kq, "duoc_go": True, "ly_do": "", "chu_bam_luc": str(row[1]), "nguon": str(row[2] or "")}
    if dang_dung:
        return {**kq, "duoc_go": True, "ly_do": "", "chu_bam_luc": "", "nguon": "tam_dung"}
    return {**kq, "ly_do": "Chủ chưa bấm Gỡ khỏi lịch cho bài này trên trang quản trị, và không đang tạm dừng."}


def _chu_cho_go(conn: sqlite3.Connection, ma_bai: str) -> bool:
    """Vai Đăng bài chỉ tự ghi đã gỡ khỏi lịch khi chủ muốn: lần chủ quyết mới nhất của bài là bỏ, hoặc đang tạm dừng."""
    if so_duyet.paused(conn)[0]:
        return True
    row = conn.execute(
        "SELECT hanh_dong FROM owner_approvals WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (ma_bai,)
    ).fetchone()
    return row is not None and str(row[0]) == "bo"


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
    root: Path | None = None,
    now: datetime | None = None,
) -> dict[str, Any]:
    if trang_thai not in TRANG_THAI_GHI:
        return {"ok": False, "ly_do": f"trang_thai phải là một trong {', '.join(TRANG_THAI_GHI)}."}
    chua_duyet = {"ok": False, "ly_do": "Cặp (ma_bai, ma_bam) này chưa được chủ đồng ý trong sổ duyệt nên không ghi sổ đăng bài."}
    if trang_thai == "dang_hen":
        # Giữ chỗ chỉ khi kiem còn cho hẹn (đang trong lượt, đúng bản duyệt, chưa giữ chỗ trước đó).
        if root is None:
            return {"ok": False, "ly_do": "Không có thư mục công ty để kiểm trước khi giữ chỗ."}
        kq = dang_bai_kiem(root, conn, ma_bai, ma_bam, now=now)
        if not kq["duoc_dang"]:
            return {"ok": False, "ly_do": "Chưa giữ chỗ được: " + kq["ly_do"]}
    elif conn.execute(
        "SELECT 1 FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? AND hanh_dong = 'dong_y' LIMIT 1", (ma_bai, ma_bam)
    ).fetchone() is None:
        # Chủ có thể bỏ/sửa sau khi đã bấm; kết quả vẫn phải ghi được và báo được, nên chỉ cần từng được đồng ý.
        return chua_duyet
    if trang_thai == "go_khoi_lich" and not _chu_cho_go(conn, ma_bai):
        return {
            "ok": False,
            "ly_do": "Chỉ ghi go_khoi_lich khi chủ đã bấm Gỡ khỏi lịch (bỏ bài) hoặc đang tạm dừng đăng bài.",
        }
    if trang_thai == "da_len" and not _link_facebook(link):
        return {"ok": False, "ly_do": "da_len cần link https trên facebook.com (www, m, business) hoặc fb.com, fb.watch."}
    id_ = so_duyet.ghi_dang(
        conn, ma_bai=ma_bai, ma_bam=ma_bam, trang_thai=trang_thai, gio_dang=gio_dang, link=link, ghi_chu=ghi_chu
    )
    if trang_thai in ("loi", "gui_chu_tu_dang"):
        nhan = "Lỗi khi hẹn giờ" if trang_thai == "loi" else "Cần người đăng tay"
        text = f"{nhan}: bài {ma_bai}." + (f" {ghi_chu}" if ghi_chu else "")
        giu_cho = conn.execute(
            "SELECT 1 FROM fanpage_post_log WHERE ma_bai = ? AND ma_bam = ? AND trang_thai = 'dang_hen' LIMIT 1",
            (ma_bai, ma_bam),
        ).fetchone()
        if giu_cho is not None:
            text += " Bài đã được giữ chỗ (dang_hen) trước khi bấm Schedule, có thể đã lên lịch: người cài đặt mở Đã lên lịch kiểm rồi chốt tay."
        try:
            (notify or thong_bao.gui_nguoi_cai_dat)(text)
        except Exception:  # noqa: BLE001 - Telegram hỏng không được làm hỏng việc ghi sổ
            pass
    return {"ok": True, "id": id_, "trang_thai": trang_thai}


TRANG_THAI_CHOT = ("go_khoi_lich", "da_hen", "loi")


def _gio_dang_trong_lo(root: Path, ma_bai: str, now: datetime) -> str:
    thu_hai = monday_of(now.astimezone(VN_TZ).date())
    for monday in (thu_hai, thu_hai - timedelta(days=7), thu_hai + timedelta(days=7)):
        try:
            for b in load_week(root, monday):
                if b.ma_bai == ma_bai:
                    return _gio_vn(b.gio_dang).isoformat()
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return ""


def chot_tay(
    root: Path, conn: sqlite3.Connection, ma_bai: str, trang_thai: str, link: str = "", *, now: datetime | None = None
) -> dict[str, Any]:
    """Người cài đặt chốt tay trạng thái một bài sau khi xem Business Suite (lệnh `ai-office dang-bai chot`).

    Ghi một dòng sổ đăng bài cho bản chủ đồng ý mới nhất của bài: `go_khoi_lich` (đã gỡ khỏi lịch Facebook, bài hẹn lại
    được), `da_hen` (bài có trong Đã lên lịch) hoặc `loi`. Không có lần đồng ý nào thì không ghi.
    """
    now = _gio(now)
    ma_bai = str(ma_bai or "").strip()
    if trang_thai not in TRANG_THAI_CHOT:
        return {"ok": False, "ly_do": f"Trạng thái phải là một trong {', '.join(TRANG_THAI_CHOT)}."}
    if not ma_bai:
        return {"ok": False, "ly_do": "Thiếu mã bài."}
    link = str(link or "").strip()
    if link and not _link_facebook(link):
        return {"ok": False, "ly_do": "Link phải là https trên facebook.com (www, m, business) hoặc fb.com, fb.watch."}
    ma_bam = so_duyet.ban_duyet_moi_nhat(conn, ma_bai)
    if ma_bam is None:
        return {"ok": False, "ly_do": f"Bài {ma_bai} chưa có lần chủ đồng ý nào trong sổ duyệt nên không ghi gì."}
    id_ = so_duyet.ghi_dang(
        conn,
        ma_bai=ma_bai,
        ma_bam=ma_bam,
        trang_thai=trang_thai,
        gio_dang=_gio_dang_trong_lo(root, ma_bai, now),
        link=link,
        ghi_chu="Người cài đặt chốt tay (ai-office dang-bai chot)",
    )
    return {
        "ok": True,
        "id": id_,
        "ma_bai": ma_bai,
        "ma_bam": ma_bam,
        "trang_thai": trang_thai,
        "con_chan": so_duyet.bai_bi_chan(conn, ma_bai),
    }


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


def _canh_bao_dang_co(path: Path, now: datetime) -> dict[str, Any] | None:
    """Cảnh báo còn hạn: trả het_han và gio_nghi cũ, không tính thêm lần nào."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        het_han = _gio_vn(datetime.fromisoformat(str(data["het_han"])))
        if now >= het_han:
            return None
        gio = data.get("gio_nghi")
        if not isinstance(gio, int):
            luc = _gio_vn(datetime.fromisoformat(str(data["luc"])))
            gio = round((het_han - luc).total_seconds() / 3600)
        return {"het_han": het_han.isoformat(), "gio_nghi": gio, "da_co": True}
    except Exception:  # noqa: BLE001
        return None


def dang_bai_canh_bao(
    root: Path, ly_do: str, *, now: datetime | None = None, notify: Callable[[str], Any] | None = None
) -> dict[str, Any]:
    now = _gio(now)
    path = Path(root) / CANH_BAO_REL
    dang_co = _canh_bao_dang_co(path, now)
    if dang_co is not None:
        return dang_co
    giu = [t for t in _doc_lich_su(path) if now - t <= timedelta(days=LICH_SU_NGAY)]
    gan = sum(1 for t in giu if now - t <= timedelta(days=7))
    gio_nghi = GIO_NGHI[min(gan, 2)]
    het_han = now + timedelta(hours=gio_nghi)
    lich_su = sorted(set(giu))
    body = {
        "luc": now.isoformat(),
        "het_han": het_han.isoformat(),
        "ly_do": str(ly_do or "").strip(),
        "gio_nghi": gio_nghi,
        "lich_su": [t.isoformat() for t in lich_su],
    }
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        thay_tep(tmp, path)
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


__all__ = ["dang_bai_luot", "dang_bai_kiem", "dang_bai_ghi_so", "dang_bai_canh_bao", "canh_bao_con_han", "dang_bai_go_kiem"]
