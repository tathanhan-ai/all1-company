"""Tệp phiếu `tasks/<mã>.md`: ghi mới, đổi một dòng front-matter, thêm dòng nhật ký.

Không import office_ops (tránh vòng nhập).
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

from .memory_store import now_iso
from .text_vn import nfc

TRANG_THAI_TEP: dict[str, str] = {
    "backlog": "CHỜ XẾP",
    "not_started": "MỚI",
    "in_progress": "ĐANG LÀM",
    "review": "CHỜ CHẤM",
    "needs_revision": "CẦN SỬA",
    "blocked": "KẸT",
    "awaiting_ceo": "CHỜ DUYỆT",
    "awaiting_ops": "CHỜ VẬN HÀNH",
    "done": "XONG",
    "cancelled": "HUỶ",
}


NHAT_KY_TAO_TREN_WEB = "tạo phiếu trên web."
# Dòng nhật ký do máy chủ tự sinh (tác giả "chủ"): bước chuyển dữ liệu không biến chúng thành bình luận.
DONG_NHAT_KY_MAY_CHU: frozenset[str] = frozenset({NHAT_KY_TAO_TREN_WEB})


def khoa_dong_nhat_ky(ma: str, tac_gia_tho: str, noi_dung: str, gio_vn: str) -> str:
    """Khoá nguồn của một dòng nhật ký `- <giờ VN> <tác giả>: <nội dung>`.

    Dùng chung cho bình luận ghi từ web (dòng nó sinh ra trong tệp) và bước chuyển dữ liệu (đọc lại dòng đó),
    nên chạy chuyển dữ liệu nhiều lần không nhân đôi bình luận.
    """
    return f"{ma}:{hashlib.sha1(nfc(f'{gio_vn}|{tac_gia_tho}|{noi_dung}').encode('utf-8')).hexdigest()[:16]}"


def _gio_vn() -> str:
    from datetime import datetime

    from .bai_tuan import VN_TZ

    return datetime.now(VN_TZ).strftime("%Y-%m-%d %H:%M")


def _dir(office_root: Path) -> Path:
    return Path(office_root) / "tasks"


_MA_HOP_LE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_TEN_THIET_BI = re.compile(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?")


def ma_phieu_hop_le(ma: Any) -> bool:
    """Mã phiếu dùng được làm tên tệp `tasks/<mã>.md`: chữ số Latinh, `.`, `_`, `-`; không `..`, không tên thiết bị."""
    s = str(ma or "")
    return bool(_MA_HOP_LE.fullmatch(s)) and ".." not in s and not _TEN_THIET_BI.fullmatch(s)


def duong_tep_phieu(office_root: Path, ma: str) -> Path:
    """Đường dẫn duy nhất tới tệp của một phiếu. Mã lạ hoặc đường dẫn ra ngoài `tasks/` thì ValueError."""
    s = nfc(str(ma or ""))
    if not ma_phieu_hop_le(s):
        raise ValueError(f"Mã phiếu không hợp lệ: {s!r}")
    thu_muc = _dir(office_root).resolve()
    tep = (thu_muc / f"{s}.md").resolve()
    if not tep.is_relative_to(thu_muc) or tep.parent != thu_muc:
        raise ValueError(f"Mã phiếu không hợp lệ: {s!r}")
    return tep


_O_MAU = re.compile(r"\[[^\]]*\]")


def la_o_mau(v: Any) -> bool:
    """Ô mẫu chưa điền: cả giá trị là `[...]` (giữ `[Gấp] Viết bài`, `Tăng 20% [FACT-012]`)."""
    return bool(_O_MAU.fullmatch(nfc(str(v if v is not None else "")).strip()))


_DONG_TRANG_THAI = re.compile(r"^trang_thai:(.*)$", re.M)
_KET = re.compile(r"(?i)k[eẹ]t(?!\w)")


def tach_trang_thai_ket(front_matter: str) -> tuple[str, bool, str | None]:
    """Nhận dòng `trang_thai: KẸT …` trước khi đọc YAML → (front-matter đã làm sạch, có kẹt, lý do).

    `KẸT THIEU_CONG_CU: x` viết không nháy làm YAML lỗi; viết có nháy thì không khớp bảng trạng thái.
    Nhận cả `KET` không dấu, có hoặc không có nháy. Dòng được thay bằng `trang_thai: KẸT`;
    lý do là phần sau chữ KẸT (bỏ dấu `:` hay `-` đứng đầu), rỗng thì None.
    """
    m = _DONG_TRANG_THAI.search(front_matter)
    if m is None:
        return front_matter, False, None
    v = nfc(m.group(1)).strip()
    if len(v) >= 2 and v[0] in "'\"" and v[-1] == v[0]:
        v = v[1:-1].replace("''", "'") if v[0] == "'" else v[1:-1]
    v = v.strip()
    if not _KET.match(v):
        return front_matter, False, None
    ly_do = v[3:].lstrip(" \t:：-–—").strip() or None
    sach = front_matter[: m.start()] + "trang_thai: KẸT" + front_matter[m.end():]
    return sach, True, ly_do


def _val(row: Mapping[str, Any], khoa: str) -> str:
    try:
        v = row[khoa]
    except (KeyError, IndexError):
        return ""
    return "" if v is None else nfc(str(v))


def ghi_tep_phieu(office_root: Path, row: Mapping[str, Any], *, ten_phong: str = "") -> Path:
    ma = _val(row, "task_code")
    tep = duong_tep_phieu(office_root, ma)
    if tep.exists():
        return tep
    tep.parent.mkdir(parents=True, exist_ok=True)
    ten = _val(row, "title")
    nac = _val(row, "nac_quyen")
    fm: dict[str, Any] = {
        "ma": ma,
        "ten": ten,
        "trang_thai": TRANG_THAI_TEP.get(_val(row, "status"), "MỚI"),
        "loai_phieu": _val(row, "ticket_type") or "le",
        "phong": nfc(ten_phong),
        "phieu_phong": _val(row, "parent_task_code"),
        "nguoi_lam": _val(row, "assignee_slug"),
        "nguoi_cham": _val(row, "reviewer_slug"),
        "loai_viec": _val(row, "loai_viec"),
        "nac_quyen": nac,
        "han": _val(row, "deadline_str"),
        "muc_tieu": _val(row, "goal_title") or "việc lẻ",
        "phu_thuoc": [],
        "can_chu_duyet": "có" if int(row["requires_ceo_approval"] or 0) else "không",
        "diem_tu_cham": _val(row, "diem_tu_cham"),
        "diem_cham_cheo": "",
        "vong_cham": 0,
        "tao_luc": _gio_vn(),
        "cap_nhat": _gio_vn(),
    }
    dau = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=10000)
    skill = _val(row, "skill_name") or "Không có"
    body = f"""---
{dau}---

# {ma} {ten}

## Yêu cầu

- **Kết quả cần có:** {' '.join(_val(row, 'mo_ta').split())}
- **Ràng buộc:**
- **Xong khi:**
- **Skill dùng:** {skill}

## Đầu vào

-

## Phiếu con

Không có.

| Mã phiếu con | Người làm | Trạng thái | Điểm trưởng phòng chấm |
|---|---|---|---|

## Kết quả

## Gửi vai kế tiếp

Không có.

## Tự chấm

| Trục | Điểm | Bằng chứng |
|---|---|---|
| Đúng đề | | |
| Đúng dữ kiện | | |
| Đúng thương hiệu | | |
| Dùng được ngay | | |
| Đúng quyền hạn | | |
| **Tổng** | | |

## Chấm chéo

| Vòng | Người chấm | Điểm | Điểm sửa, tối đa 3: ở đâu, sai gì, sửa thành gì |
|---|---|---|---|
| 1 | | | |
| 2 | | | |

## Chủ duyệt

## Đề xuất sửa bộ não

Không có.

## Nhật ký

- {_gio_vn()} chủ: {NHAT_KY_TAO_TREN_WEB}
"""
    tep.write_text(nfc(body), encoding="utf-8", newline="\n")
    return tep


_BOM = b"\xef\xbb\xbf"


def _doc(office_root: Path, ma: str) -> tuple[Path, str, bool] | None:
    try:
        tep = duong_tep_phieu(office_root, ma)
    except ValueError:
        return None  # mã lạ (ví dụ phiếu cũ đã vào bảng trước khi có kiểm mã): không đụng tệp nào
    if not tep.is_file():
        return None
    raw = tep.read_bytes()
    return tep, raw.decode("utf-8-sig"), raw.startswith(_BOM)


def _ghi(tep: Path, txt: str, bom: bool) -> None:
    tep.write_bytes((_BOM if bom else b"") + txt.encode("utf-8"))


def cap_nhat_than_tep(
    office_root: Path, ma: str, *, ket_qua_can_co: str | None = None, tieu_de: str | None = None
) -> bool:
    """Viết lại dòng "- **Kết quả cần có:**" và/hoặc dòng tiêu đề `# <mã> <tên>` trong thân tệp (một dòng, gọn khoảng trắng)."""
    d = _doc(office_root, ma)
    if d is None:
        return False
    tep, txt, bom = d
    dong = txt.split("\n")
    if not dong or dong[0].rstrip("\r") != "---":
        return False
    ket = next((i for i in range(1, len(dong)) if dong[i].rstrip("\r") == "---"), None)
    if ket is None:
        return False
    da = False
    for i in range(ket + 1, len(dong)):
        cr = "\r" if dong[i].endswith("\r") else ""
        if tieu_de is not None and dong[i].startswith("# "):
            dong[i] = f"# {nfc(ma)} {' '.join(nfc(tieu_de).split())}" + cr
            da = True
            tieu_de = None
        elif ket_qua_can_co is not None and dong[i].startswith("- **Kết quả cần có:**"):
            dong[i] = f"- **Kết quả cần có:** {' '.join(nfc(ket_qua_can_co).split())}".rstrip() + cr
            da = True
            ket_qua_can_co = None
    if da:
        _ghi(tep, "\n".join(dong), bom)
    return da


def cap_nhat_dong_tep(office_root: Path, ma: str, khoa: str, gia_tri: str | int) -> bool:
    d = _doc(office_root, ma)
    if d is None:
        return False
    tep, txt, bom = d
    dong = txt.split("\n")
    if not dong or dong[0].rstrip("\r") != "---":
        return False
    mau = re.compile(rf"^{re.escape(khoa)}:")
    for i in range(1, len(dong)):
        if dong[i].rstrip("\r") == "---":
            return False
        if mau.match(dong[i]):
            gon: str | int = gia_tri if isinstance(gia_tri, int) else " ".join(nfc(str(gia_tri)).split())
            moi = yaml.safe_dump({khoa: gon}, allow_unicode=True, sort_keys=False, width=10000).rstrip("\n")
            if "\n" in moi:
                raise ValueError("giá trị front-matter phải nằm trên một dòng")
            cr = "\r" if dong[i].endswith("\r") else ""
            dong[i] = moi + cr
            _ghi(tep, "\n".join(dong), bom)
            return True
    return False


def them_nhat_ky_tep(office_root: Path, ma: str, dong: str) -> bool:
    d = _doc(office_root, ma)
    if d is None:
        return False
    tep, txt, bom = d
    eol = "\r\n" if "\r\n" in txt else "\n"
    moi = nfc(dong).rstrip("\r\n")
    lines = txt.split("\n")
    bat_dau = next((i for i, l in enumerate(lines) if l.rstrip("\r") == "## Nhật ký"), None)
    if bat_dau is None:
        out = txt.rstrip("\r\n") + eol + eol + "## Nhật ký" + eol + eol + moi + eol
    else:
        ket = next((i for i in range(bat_dau + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
        # lùi qua các dòng trống cuối mục
        chen = ket
        while chen > bat_dau + 1 and lines[chen - 1].strip() == "":
            chen -= 1
        lines[chen:chen] = [moi + ("\r" if eol == "\r\n" else "")]
        out = "\n".join(lines)
    _ghi(tep, out, bom)
    return True
