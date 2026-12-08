"""Lô bài tuần của fanpage: đọc lo-bai.json, ép màu rủi ro, băm nội dung, kiểm tra tệp."""

from __future__ import annotations

import hashlib
import json
import unicodedata
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ai_office import rui_ro

# Việt Nam không có giờ mùa hè nên độ lệch cố định là đúng (máy không có tzdata).
VN_TZ = timezone(timedelta(hours=7), "ICT")

_THU = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")


@dataclass
class BaiDang:
    ma_bai: str
    gio_dang: datetime
    loai: str
    mau: str
    vi_sao: str
    chu_thich: str
    tep: list[str] = field(default_factory=list)
    co_ai: bool = False
    co_nguoi_ai: bool = False
    ma_phieu: str = ""


def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


def tuan_mac_dinh(root: Path, hom_nay: date) -> date:
    """Thứ Hai của tuần mặc định: tuần này; Chủ nhật thì sang tuần sau nếu lô bài tuần sau đã có."""
    thu_hai = monday_of(hom_nay)
    if hom_nay.weekday() == 6:
        sau = thu_hai + timedelta(days=7)
        if (Path(root) / _tuan_dir(sau)).is_file():
            return sau
    return thu_hai


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def _gio_vn(t: datetime) -> datetime:
    if t.tzinfo is None:
        return t.replace(tzinfo=VN_TZ)
    return t.astimezone(VN_TZ)


def gio_bang_chu(t: datetime) -> str:
    """"Thứ Năm, 8 giờ tối"; giờ không tròn: "Thứ Hai, 11 giờ 30 trưa". Naive coi là giờ VN."""
    t = _gio_vn(t)
    h = t.hour
    if 5 <= h <= 10:
        buoi = "sáng"
    elif h in (11, 12):
        buoi = "trưa"
    elif 13 <= h <= 17:
        buoi = "chiều"
    elif 18 <= h <= 22:
        buoi = "tối"
    else:
        buoi = "đêm"
    h12 = h % 12 or 12
    gio = f"{h12} giờ" if t.minute == 0 else f"{h12} giờ {t.minute}"
    return f"{_THU[t.weekday()]}, {gio} {buoi}"


_TRUE = {"true", "1", "co", "có"}
_FALSE = {"false", "0", "khong", "không", ""}


def _norm_flag(v: object) -> str:
    return _nfc(str(v)).strip().lower()


def _co_ai(v: object) -> bool:
    """Chặt: chỉ True/1/"true"/"1"/"co"/"có" mới là True."""
    if v is True or (type(v) is int and v == 1):
        return True
    return isinstance(v, str) and _norm_flag(v) in _TRUE


def _co_nguoi_ai(v: object) -> bool:
    """Đóng khi nghi ngờ: mọi giá trị không phải rõ ràng "sai" đều là True."""
    if v is None or v is False or (type(v) is int and v == 0):
        return False
    if isinstance(v, str):
        return _norm_flag(v) not in _FALSE
    return True


def _tuan_dir(monday: date) -> str:
    return f"campaigns/tuan-{monday.isoformat()}/lo-bai.json"


def load_week(root: Path, monday: date) -> list[BaiDang]:
    """Đọc lô bài tuần; ép màu qua rui_ro.ep_mau; xếp đỏ trước rồi theo giờ đăng."""
    path = Path(root) / _tuan_dir(monday)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    out: list[BaiDang] = []
    for raw in data.get("bai", []):
        chu_thich = _nfc(str(raw.get("chu_thich", "")))
        co_nguoi_ai = _co_nguoi_ai(raw.get("co_nguoi_ai"))
        out.append(
            BaiDang(
                ma_bai=str(raw["ma_bai"]),
                gio_dang=datetime.fromisoformat(str(raw["gio_dang"])),
                loai=str(raw.get("loai", "")),
                mau=rui_ro.ep_mau(chu_thich, str(raw.get("mau", "")), co_nguoi_ai),
                vi_sao=str(raw.get("vi_sao", "")),
                chu_thich=chu_thich,
                tep=[str(p) for p in raw.get("tep", [])],
                co_ai=_co_ai(raw.get("co_ai")),
                co_nguoi_ai=co_nguoi_ai,
                ma_phieu=str(raw.get("ma_phieu", "")),
            )
        )
    out.sort(key=lambda b: (b.mau != "do", _gio_vn(b.gio_dang)))
    return out


def _resolve_inside(root: Path, rel: str) -> Path | None:
    """Đường dẫn tuyệt đối trong thư mục công ty, hoặc None nếu nằm ngoài."""
    p = Path(rel)
    if p.is_absolute() or p.anchor:
        return None
    base = Path(root).resolve()
    full = (base / p).resolve()
    try:
        full.relative_to(base)
    except ValueError:
        return None
    return full


def content_hash(root: Path, bai: BaiDang) -> str:
    """sha256 của (sha256 chú thích NFC + sha256 từng tệp theo thứ tự). Tệp thiếu -> "THIEU:<path>"."""
    h = hashlib.sha256()
    h.update(_sha(_nfc(bai.chu_thich).encode("utf-8")).encode("ascii"))
    for rel in bai.tep:
        full = _resolve_inside(root, rel)
        if full is not None and full.is_file():
            part = _sha(full.read_bytes())
        else:
            part = f"THIEU:{rel}"
        h.update(b"\n" + part.encode("utf-8"))
    return h.hexdigest()


def validate(root: Path, bai: BaiDang) -> list[str]:
    """Danh sách lỗi tiếng Việt; rỗng nghĩa là hợp lệ."""
    errs: list[str] = []
    if bai.mau not in rui_ro.MAU_HOP_LE:
        errs.append(f"Màu rủi ro không hợp lệ: {bai.mau!r}")
    if not _nfc(bai.chu_thich).strip():
        errs.append("Chú thích đang trống")
    if bai.gio_dang.tzinfo is None or bai.gio_dang.utcoffset() is None:
        errs.append("Giờ đăng thiếu múi giờ")
    for rel in bai.tep:
        full = _resolve_inside(root, rel)
        if full is None:
            errs.append(f"Tệp nằm ngoài thư mục công ty: {rel}")
        elif not full.is_file():
            errs.append(f"Thiếu tệp {rel}")
    return errs
