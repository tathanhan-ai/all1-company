"""Mỗi công ty chỉ có một CEO; đoạn chat mở thêm trong thư mục công ty là "CEO phụ" (`ai_office.ceo_phu`).

Sự cố 27/12/2026 ở một máy khách: `.claude/settings.json` đặt `"agent": "ceo"` nên đoạn chat mới nào mở trong thư mục công
ty cũng tự nhận là CEO và mang tên "CEO". Đoạn thứ hai chạy song song cả đêm, máy chỉ ghi `doi_ma_phien_bo_qua` vào nhật
ký, chủ không được báo và không biết đang nhắn đoạn nào.

CEO chính là đoạn chat đang trực (`truc_ban.json`), hoặc dòng CEO `ĐANG DÙNG` của `ops/so-phien.md`. Phân biệt bằng **địa
chỉ đoạn chat** (`local_…`): mã phiên Claude đổi khi app mở lại, địa chỉ thì không. Chưa tra được địa chỉ thì chỉ coi là
CEO phụ khi CEO chính đang sống và đầu bản ghi không có dấu của đoạn CEO cũ.

CEO phụ vẫn hỏi đáp được. Nó không có vai trong sổ nên các chốt sẵn có đã chặn phiếu, lệnh của chủ, nhắn khách; ở đây thêm
lời nhắc cho nó, câu từ chối đúng chuyện, thẻ báo chủ, và chốt không cho nó tự ghi đè dòng CEO. Chủ gõ `/truc-ban` ở đoạn
nào thì đoạn đó thành CEO chính.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .desktop_bridge import (
    CHAT_CLOSED_STATE,
    TRUC_BAN_ROLE,
    ensure_desktop_bridge_schema,
    parse_session_register,
    read_truc_ban_state,
)
from .text_vn import nfc

TEN = "CEO phụ"
TEN_CEO = "CEO"
LOAI = "ceo_phu"
LOAI_TEN = "Có hai đoạn chat CEO"
VAI_PHIEN_REL = Path(".claude") / "state" / "session_roles.json"
HIEN_S = 2 * 3600  # đoạn phụ không dùng lâu hơn chừng này thì thôi báo


@dataclass(frozen=True)
class CeoChinh:
    session_id: str
    local_id: str


def _bay_gio(now: dt.datetime | None) -> dt.datetime:
    n = now or dt.datetime.now(dt.timezone.utc)
    return n if n.tzinfo is not None else n.replace(tzinfo=dt.timezone.utc)


def _dong_ceo(root: Path) -> dict[str, Any] | None:
    from .doi_ma_phien import _dang_dung, _slug

    for r in parse_session_register(root)["rows"]:
        if _slug(r.get("vai")) == TRUC_BAN_ROLE and _dang_dung(r) and (r.get("ma_phien") or r.get("local_id")):
            return r
    return None


def ceo_chinh(root: Path | str) -> CeoChinh | None:
    """Đoạn chat CEO của công ty; None khi công ty chưa có CEO nào vào ca hay vào sổ."""
    root = Path(root)
    truc = str(read_truc_ban_state(root).get("session_id") or "")
    dong = _dong_ceo(root)
    if dong is None:
        return CeoChinh(truc, "") if truc else None
    ma, dia_chi = str(dong.get("ma_phien") or ""), str(dong.get("local_id") or "")
    if truc and truc != ma and (not ma or _con_song(root, truc)):  # vừa nhận ca ở đoạn khác, sổ chưa kịp ghi
        return CeoChinh(truc, "" if ma else dia_chi)
    return CeoChinh(ma, dia_chi)


def _dia_chi(session_id: str) -> str:
    from .desktop_watchdog import desktop_local_id_for

    try:
        return desktop_local_id_for(session_id) or ""
    except Exception:  # noqa: BLE001 - dữ liệu riêng của app, đọc không được thì coi như chưa biết
        return ""


def _con_song(root: Path, session_id: str, now: dt.datetime | None = None) -> bool:
    from .doi_ma_phien import _con_song as con_song

    return bool(session_id) and con_song(root, session_id, _bay_gio(now))


def xet(
    root: Path | str, session_id: str, transcript_path: str | None = None, *, now: dt.datetime | None = None
) -> CeoChinh | None:
    """CEO chính khi đoạn chat `session_id` là đoạn thừa; None khi nó là CEO, có vai trong sổ, hoặc chưa chắc."""
    from .doi_ma_phien import _ten, doc_dau_transcript
    from .hang_viec import vai_cua_phien

    root, sid = Path(root), str(session_id or "").strip()
    if not sid or vai_cua_phien(root, sid):
        return None
    chinh = ceo_chinh(root)
    if chinh is None or chinh.session_id == sid:
        return None
    dia_chi = _dia_chi(sid) if chinh.local_id else ""
    if dia_chi:
        return None if dia_chi == chinh.local_id else chinh
    dau = doc_dau_transcript(transcript_path)
    if dau and (chinh.session_id in dau["truoc"] or _ten(dau["ten"]) == _ten(TEN_CEO)):
        return None  # có thể là đoạn CEO mở lại với mã mới: `doi_ma_phien` xét, lượt sau tra lại địa chỉ
    return chinh if _con_song(root, chinh.session_id, now) else None


def ceo_cu_con_mo(root: Path | str, session_id: str, *, now: dt.datetime | None = None) -> CeoChinh | None:
    """Chủ vừa gõ `/truc-ban` ở `session_id`: đoạn CEO ghi trong sổ, khi đó là đoạn chat khác và còn sống."""
    root, sid = Path(root), str(session_id or "").strip()
    dong = _dong_ceo(root)
    if dong is None or not dong.get("ma_phien") or dong["ma_phien"] == sid:
        return None
    cu = CeoChinh(str(dong["ma_phien"]), str(dong.get("local_id") or ""))
    if (cu.local_id and _dia_chi(sid) == cu.local_id) or not _con_song(root, cu.session_id, now):
        return None
    return cu


# --- Lời cho đoạn chat -----------------------------------------------------------------------------------


def duong_mo(chinh: CeoChinh) -> str:
    """Chỗ chủ bấm để về CEO chính, viết được ngay trong câu trả lời ở Claude Desktop."""
    return f"[CEO](#{chinh.local_id})" if chinh.local_id else "đoạn chat tên CEO trong cùng thư mục"


def cau_day_du(chinh: CeoChinh) -> str:
    return (
        f"[{TEN.upper()}] Công ty này đã có một đoạn chat CEO giữ sổ. Đoạn chat này là đoạn mở thêm, không phải CEO đó.\n"
        f"1. Câu đầu tiên trả lời chủ: đoạn chat này là CEO phụ, CEO chính của công ty ở {duong_mo(chinh)}. Chép nguyên đường "
        "dẫn để chủ bấm được.\n"
        "2. Hỏi đáp, đọc tài liệu, xem số liệu thì làm bình thường. Không nhắn khách, không tạo đơn, không đăng bài, không giao "
        "việc, không nhắn các đoạn chat phòng, không gọi `dang_ky_phien`.\n"
        "3. Chủ giao một việc của công ty: không làm ở đây, mời chủ nhắn câu đó ở CEO chính. Đoạn này đang dở việc gì thì "
        "liệt kê ra cho chủ chuyển sang.\n"
        "4. Xong việc hỏi đáp thì nhắc chủ lưu trữ đoạn này. Chỉ khi chủ nói đoạn CEO cũ đã xoá, hoặc muốn chuyển hẳn sang đây: "
        "mời chủ tự gõ `/truc-ban` ở đoạn này."
    )


def cau_ngan(chinh: CeoChinh) -> str:
    return (
        f"Đoạn chat này vẫn là CEO phụ: không nhắn khách, không tạo đơn, không giao việc. Việc của công ty thì mời chủ sang CEO "
        f"chính ở {duong_mo(chinh)}."
    )


CAU_KHONG_PHAI_CHU_MO = (
    "Đoạn chat này do việc hẹn giờ hoặc đoạn chat khác mở, không phải đoạn CEO đang trực: làm đúng việc đã ghi, không nhắn "
    "khách, không tạo đơn, không giao việc, không gọi `dang_ky_phien`."
)
CAU_LA_CEO_CHINH = (
    "Đã xác nhận: đoạn chat này chính là CEO của công ty (app vừa mở lại với mã phiên mới). Bỏ qua lời nhắc CEO phụ trước đó."
)
CAU_TU_CHOI = (
    "Đoạn chat này là CEO phụ nên không làm được việc này. Mời chủ nhắn việc đó ở đoạn CEO chính của công ty. Không tự ghi sổ "
    "phiên, không tự gọi dang_ky_phien; chủ muốn chuyển hẳn CEO sang đây thì chủ tự gõ /truc-ban ở đoạn này."
)


def cau_nhan_ca_thay(cu: CeoChinh) -> str:
    return (
        f"Đoạn CEO cũ còn đang mở ({duong_mo(cu)}). Từ giờ đoạn chat này là CEO của công ty: làm đủ mục Nhận ca của skill "
        "truc-ban, rồi nói với chủ một câu là CEO đã chuyển sang đây và nhờ chủ lưu trữ đoạn cũ."
    )


# --- Chốt ghi sổ ------------------------------------------------------------------------------------------


def chan_dang_ky(
    root: Path | str, *, vai: str, local_id: str, ma_phien: str, now: dt.datetime | None = None
) -> str | None:
    """Lời từ chối khi `dang_ky_phien` sắp ghi đè dòng CEO của một đoạn chat còn sống mà chủ chưa gõ `/truc-ban` ở đoạn mới."""
    root = Path(root)
    if nfc(str(vai or "")).strip().strip("`").lower() != TRUC_BAN_ROLE:
        return None
    dong = _dong_ceo(root)
    if dong is None or not dong.get("local_id") or not dong.get("ma_phien"):
        return None
    if str(local_id or "").strip() == dong["local_id"]:
        return None
    truc = str(read_truc_ban_state(root).get("session_id") or "")
    if truc and truc != dong["ma_phien"] and str(ma_phien or "").strip() in ("", truc):
        return None  # chủ vừa gõ /truc-ban ở đoạn mới
    return CAU_TU_CHOI if _con_song(root, str(dong["ma_phien"]), now) else None


# --- Thẻ báo chủ ------------------------------------------------------------------------------------------


def dang_mo(conn: sqlite3.Connection, root: Path | str, *, now: dt.datetime | None = None) -> list[dict[str, Any]]:
    """Các CEO phụ chủ đang dùng, cùng khuôn với `desktop_notices.list_notices`; nút mở dẫn về CEO chính."""
    from .bai_tuan import VN_TZ
    from .desktop_bridge import _parse_ts
    from .hang_viec import _nhip_tim, vai_cua_phien

    root = Path(root)
    try:
        vai = json.loads((root / VAI_PHIEN_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    phu = {s: v for s, v in vai.items() if isinstance(v, dict) and v.get("title") == TEN} if isinstance(vai, dict) else {}
    chinh = ceo_chinh(root) if phu else None
    if chinh is None:
        return []
    ensure_desktop_bridge_schema(conn)
    nhip, gio = _nhip_tim(conn), _bay_gio(now)
    ra: list[dict[str, Any]] = []
    for sid, v in phu.items():
        state, seen = nhip.get(sid, ("", None))
        if seen is None or state == CHAT_CLOSED_STATE or (gio - seen).total_seconds() > HIEN_S or vai_cua_phien(root, sid):
            continue
        tu = _parse_ts(str(v.get("updated_at") or "")) or seen
        tu = tu if tu.tzinfo is not None else tu.replace(tzinfo=dt.timezone.utc)
        ra.append(
            {
                "session_id": sid,
                "loai": LOAI,
                "loai_ten": LOAI_TEN,
                "tieu_de": "",
                "noi_dung": (
                    f"đoạn chat dùng từ {tu.astimezone(VN_TZ):%H:%M} không phải CEO của công ty. Mở lại đoạn CEO chính để giao "
                    "việc, rồi lưu trữ đoạn này. Hai giờ không dùng đoạn này thì dòng tự mất."
                ),
                "luc": tu.astimezone(dt.timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z"),
                "vai": TRUC_BAN_ROLE,
                "ten": TEN,
                "local_id": chinh.local_id,
            }
        )
    return sorted(ra, key=lambda x: x["luc"], reverse=True)
