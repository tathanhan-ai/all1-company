"""Tệp phiếu `tasks/<mã>.md`: ghi mới, đổi một dòng front-matter, thêm dòng nhật ký.

Không import office_ops (tránh vòng nhập).
"""
from __future__ import annotations

import hashlib
import json
import re
from collections.abc import Mapping, Sequence
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING, Any

import yaml

from .memory_store import now_iso
from .text_vn import nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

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


# ---------------------------------------------------------------------------
# Tệp sao: `tasks/<mã>.md` sinh lại từ bảng `office_tasks`, chỉ để đọc.
# ---------------------------------------------------------------------------

CAU_TEP_SAO = (
    "Bản sao do máy chủ sinh lại sau mỗi thay đổi. Đừng sửa tệp này: sửa sẽ bị khôi phục. "
    "Đổi phiếu bằng công cụ phiếu của ai-office-memory."
)
KHOA_TEP_SAO: tuple[str, ...] = (
    "ban_sao", "ma", "ten", "trang_thai", "hien_thi", "uu_tien", "loai_phieu", "phong", "phieu_phong",
    "nguoi_lam", "nguoi_cham", "nguoi_tao", "loai_viec", "nac_quyen", "duong_dung", "han", "muc_tieu",
    "du_an", "phu_thuoc", "can_chu_duyet", "decision_id", "diem_tu_cham", "diem_cham_cheo", "vong_cham",
    "tao_luc", "cap_nhat",
)
DAU_MUC_TEP_SAO: tuple[str, ...] = (
    "Mô tả", "Yêu cầu", "Đầu vào", "Phiếu con", "Kết quả", "Gửi vai kế tiếp", "Tự chấm", "Chấm chéo",
    "Chủ duyệt", "Nhật ký",
)
_TRUC_TU_CHAM: tuple[tuple[str, str], ...] = (
    ("Đúng đề", "yeu_cau"),
    ("Đúng dữ kiện", "du_kien"),
    ("Đúng thương hiệu", "thuong_hieu"),
    ("Dùng được ngay", "dung_duoc_ngay"),
    ("Đúng quyền hạn", "trong_quyen_han"),
)
_CAT_NHAT_KY = 500
_NHAN_LUOT_CHAY: dict[str, str] = {
    "dang_chay": "Đang chạy",
    "thanh_cong": "Thành công",
    "loi": "Lỗi",
    "bi_ngat": "Bị ngắt",
    "khong_co_viec": "Không có việc",
}


def _mot_dong(v: Any) -> str:
    return " ".join(nfc(str(v if v is not None else "")).split())


def _o_bang(v: Any) -> str:
    return _mot_dong(v).replace("|", "/")


def _thoi_diem(v: Any) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(v or "").strip().replace("Z", "+00:00"))
    except ValueError:
        return None
    return t.replace(tzinfo=timezone.utc) if t.tzinfo is None else t


def _gio_vn_tu(v: Any) -> str:
    from .bai_tuan import VN_TZ

    t = _thoi_diem(v)
    return _mot_dong(v) if t is None else t.astimezone(VN_TZ).strftime("%Y-%m-%d %H:%M")


def _json_dict(v: Any) -> dict[str, Any] | None:
    if isinstance(v, Mapping):
        return dict(v)
    try:
        d = json.loads(str(v or ""))
    except ValueError:
        return None
    return d if isinstance(d, dict) else None


def _tu_cham(row: Mapping[str, Any]) -> tuple[dict[str, int], str] | None:
    d = _json_dict(_val(row, "tu_cham_json"))
    if not d:
        return None
    diem: dict[str, int] = {}
    for _, khoa in _TRUC_TU_CHAM:
        try:
            diem[khoa] = int(d.get(khoa) or 0)
        except (TypeError, ValueError):
            diem[khoa] = 0
    return diem, _mot_dong(d.get("bang_chung") or "")


def _nhan_buoc(ma_goc: Any) -> str:
    from .phieu_kho import trang_thai_hien_thi

    s = nfc(str(ma_goc or ""))
    return trang_thai_hien_thi({"status": s})["nhan"] if s else ""


def _noi_dung_hoat_dong(h: Mapping[str, Any]) -> str:
    loai = _val(h, "loai")
    tu, den = _val(h, "tu"), _val(h, "den")
    ct_tho = _val(h, "chi_tiet")
    ct = _json_dict(ct_tho) or {}

    def lay(*khoa: str) -> str:
        for k in khoa:
            if ct.get(k) not in (None, ""):
                return _mot_dong(ct[k])
        return ""

    if loai == "tao":
        return "tạo phiếu"
    if loai == "doi_trang_thai":
        return f"đổi trạng thái {_nhan_buoc(tu)} → {_nhan_buoc(den)}"
    if loai == "giao_lai":
        return f"giao lại {tu} → {den}"
    if loai == "mo_lai":
        return "mở lại phiếu"
    if loai == "tu_cham":
        return f"tự chấm {lay('tong', 'tong_diem', 'total') or _mot_dong(ct_tho)}/10"
    if loai == "cham_cheo":
        dat = ct.get("dat", ct.get("passed"))
        kq = "" if dat is None else (", đạt" if dat in (True, 1, "1", "có") else ", trượt")
        return f"chấm chéo vòng {lay('vong', 'review_round')}: {lay('tong', 'tong_diem', 'total')}/10{kq}"
    if loai == "duyet":
        return f"chủ {lay('ket_luan', 'ket_qua') or _mot_dong(ct_tho)}".rstrip()
    if loai == "luot_chay":
        return f"lượt chạy: {_NHAN_LUOT_CHAY.get(den, den)}".rstrip(": ")
    if loai == "tep_bi_sua":
        return "tệp phiếu bị sửa ngoài, đã khôi phục"
    if loai == "chua_ai_nhan":
        return "chưa ai nhận"
    return loai


def _tac_gia_binh_luan(b: Mapping[str, Any]) -> str:
    if _val(b, "tac_gia_loai") == "chu":
        return "chủ"
    return _val(b, "tac_gia")


def _khoa_sap(v: Mapping[str, Any]) -> tuple[float, int]:
    t = _thoi_diem(_val(v, "tao_luc"))
    try:
        i = int(v["id"])
    except (KeyError, TypeError, ValueError):
        i = 0
    return (t.timestamp() if t else 0.0, i)


def _muc(ten: str, noi: str) -> str:
    return f"## {ten}\n\n{noi}\n"


def sinh_tep_sao(
    row: Mapping[str, Any],
    *,
    ten_vai: Mapping[str, str],
    binh_luan: Sequence[Mapping[str, Any]],
    hoat_dong: Sequence[Mapping[str, Any]],
    viec_con: Sequence[Mapping[str, Any]],
    cham_cheo: Sequence[Mapping[str, Any]],
    ten_du_an: str = "",
) -> str:
    """Nội dung tệp sao của một phiếu. Hàm thuần: cùng dữ liệu thì cùng chữ, không đọc giờ hiện tại."""
    from .phieu_kho import NHAN_UU_TIEN, trang_thai_hien_thi

    ma = _val(row, "task_code")
    ten = _val(row, "title")
    ht = trang_thai_hien_thi(row)
    hien_thi = ht["nhan"]
    if ht["buoc_con"]:
        hien_thi += f" · {ht['buoc_con']}"
    if ht["bi_tra_ve"]:
        hien_thi += " · Bị trả về"
    if ht["ma"] == "blocked":
        ly_do = _mot_dong(_val(row, "blocked_reason"))
        if ly_do:
            hien_thi += f": {ly_do}"
    phu_thuoc = _val(row, "depends_on_code")
    diem_tc = _tu_cham(row)
    fm: dict[str, Any] = {
        "ban_sao": "có",
        "ma": ma,
        "ten": ten,
        "trang_thai": TRANG_THAI_TEP.get(_val(row, "status"), "MỚI"),
        "hien_thi": hien_thi,
        "uu_tien": NHAN_UU_TIEN.get(_val(row, "uu_tien") or "medium", "Vừa"),
        "loai_phieu": _val(row, "ticket_type") or "le",
        "phong": _val(row, "phong"),
        "phieu_phong": _val(row, "parent_task_code"),
        "nguoi_lam": _val(row, "assignee_slug"),
        "nguoi_cham": _val(row, "reviewer_slug"),
        "nguoi_tao": _val(row, "delegated_by"),
        "loai_viec": _val(row, "loai_viec"),
        "nac_quyen": _val(row, "nac_quyen"),
        "duong_dung": _val(row, "duong_dung"),
        "han": _val(row, "deadline_str"),
        "muc_tieu": _val(row, "goal_title") or "việc lẻ",
        "du_an": nfc(ten_du_an),
        "phu_thuoc": [phu_thuoc] if phu_thuoc else [],
        "can_chu_duyet": "có" if int(row["requires_ceo_approval"] or 0) else "không",
        "decision_id": _val(row, "decision_id"),
        "diem_tu_cham": _val(row, "diem_tu_cham"),
        "diem_cham_cheo": _val(row, "review_score"),
        "vong_cham": int(row["review_round"] or 0),
        "tao_luc": _gio_vn_tu(_val(row, "created_at")),
        "cap_nhat": _gio_vn_tu(_val(row, "updated_at")),
    }
    assert tuple(fm) == KHOA_TEP_SAO
    dau = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=10000)

    # Mô tả
    mo_ta = _val(row, "mo_ta").strip()
    # Yêu cầu
    yeu_cau = (
        f"- **Ràng buộc:** {_mot_dong(_val(row, 'constraints_text'))}".rstrip()
        + f"\n- **Xong khi:** {_mot_dong(_val(row, 'done_criteria'))}".rstrip()
        + f"\n- **Skill dùng:** {_mot_dong(_val(row, 'skill_name')) or 'Không có'}"
    )
    # Đầu vào
    dong_vao = [_mot_dong(x) for x in _val(row, "dau_vao").split("\n") if x.strip()]
    dau_vao = "\n".join(f"- {x}" for x in dong_vao) if dong_vao else "- Không có"
    # Phiếu con
    if viec_con:
        hang = [
            "| Mã phiếu con | Người làm | Trạng thái | Điểm chấm chéo |",
            "|---|---|---|---|",
        ]
        for c in viec_con:
            nl = _val(c, "assignee_slug")
            hang.append(
                f"| {_o_bang(_val(c, 'task_code'))} | {_o_bang(ten_vai.get(nl, nl))} "
                f"| {trang_thai_hien_thi(c)['nhan']} | {_o_bang(_val(c, 'review_score'))} |"
            )
        phieu_con = "\n".join(hang)
    else:
        phieu_con = "Không có."
    # Kết quả
    kq: list[str] = []
    if _val(row, "draft_output").strip():
        kq.append(_val(row, "draft_output").strip())
    if _val(row, "ops_evidence_url").strip():
        kq.append(f"Link vận hành: {_mot_dong(_val(row, 'ops_evidence_url'))}")
    ket_qua = "\n\n".join(kq) if kq else "Chưa nộp."
    # Gửi vai kế tiếp
    gui = _val(row, "gui_vai_ke_tiep").strip() or "Không có."
    # Tự chấm
    if diem_tc is None:
        tu_cham = "Chưa tự chấm."
    else:
        diem, chung = diem_tc
        hang = ["| Trục | Điểm |", "|---|---|"]
        hang += [f"| {ten_truc} | {diem[k]} |" for ten_truc, k in _TRUC_TU_CHAM]
        hang.append(f"| **Tổng** | {sum(diem.values())} |")
        tu_cham = "\n".join(hang) + (f"\n\nBằng chứng: {chung}" if chung else "\n\nBằng chứng:")
    # Chấm chéo
    if cham_cheo:
        hang = ["| Vòng | Người chấm | Điểm | Điểm sửa |", "|---|---|---|---|"]
        for r in sorted(cham_cheo, key=lambda x: (int(x["review_round"] or 0), int(x["id"] or 0) if "id" in x.keys() else 0)):
            sua = _json_dict_hoac_ds(_val(r, "three_fixes_json"))
            hang.append(
                f"| {int(r['review_round'] or 0)} | {_o_bang(_val(r, 'reviewer_slug'))} "
                f"| {_o_bang(_val(r, 'total_score'))} | {_o_bang('; '.join(sua))} |"
            )
        cheo = "\n".join(hang)
    else:
        cheo = "Chưa chấm."
    # Chủ duyệt
    def dong_nk(gio: Any, tg: str, nd: str) -> str:
        return f"- {_gio_vn_tu(gio)} {tg}: {_mot_dong(nd)[:_CAT_NHAT_KY]}"

    duyet: list[str] = []
    if _val(row, "decision_id"):
        duyet.append(f"- Mã quyết định: {_val(row, 'decision_id')}")
    for h in sorted((x for x in hoat_dong if _val(x, "loai") == "duyet"), key=_khoa_sap):
        duyet.append(dong_nk(_val(h, "tao_luc"), _val(h, "tac_gia") or "hệ thống", _noi_dung_hoat_dong(h)))
    chu_duyet = "\n".join(duyet) if duyet else "Chưa có."
    # Nhật ký
    moi: list[tuple[tuple[float, int, int], str]] = []
    for b in binh_luan:
        k = _khoa_sap(b)
        moi.append(((k[0], k[1], 0), dong_nk(_val(b, "tao_luc"), _tac_gia_binh_luan(b), _val(b, "noi_dung"))))
    for h in hoat_dong:
        k = _khoa_sap(h)
        moi.append(((k[0], k[1], 1), dong_nk(_val(h, "tao_luc"), _val(h, "tac_gia") or "hệ thống", _noi_dung_hoat_dong(h))))
    moi.sort(key=lambda x: x[0])
    nhat_ky = "\n".join(d for _, d in moi) if moi else "Chưa có."

    cac_muc = {
        "Mô tả": mo_ta or "Không có.",
        "Yêu cầu": yeu_cau,
        "Đầu vào": dau_vao,
        "Phiếu con": phieu_con,
        "Kết quả": ket_qua,
        "Gửi vai kế tiếp": gui,
        "Tự chấm": tu_cham,
        "Chấm chéo": cheo,
        "Chủ duyệt": chu_duyet,
        "Nhật ký": nhat_ky,
    }
    than = "\n".join(_muc(t, cac_muc[t]) for t in DAU_MUC_TEP_SAO)
    van_ban = f"---\n{dau}---\n\n# {ma} {_mot_dong(ten)}\n\n> {CAU_TEP_SAO}\n\n{than}"
    return nfc(van_ban.replace("\r\n", "\n").replace("\r", "\n"))


def _json_dict_hoac_ds(v: str) -> list[str]:
    try:
        d = json.loads(v or "[]")
    except ValueError:
        return [_mot_dong(v)] if v else []
    if isinstance(d, list):
        return [_mot_dong(x if not isinstance(x, (dict, list)) else json.dumps(x, ensure_ascii=False)) for x in d]
    return [_mot_dong(d)]


def _tach_front_matter(van_ban: str) -> str | None:
    dong = van_ban.lstrip("\ufeff").split("\n")
    if not dong or dong[0].rstrip("\r") != "---":
        return None
    for i in range(1, len(dong)):
        if dong[i].rstrip("\r") == "---":
            return "\n".join(dong[1:i])
    return None


def la_tep_sao(van_ban: str) -> bool:
    """Front-matter có khoá `ban_sao`."""
    fm = _tach_front_matter(van_ban)
    if fm is None:
        return False
    try:
        d = yaml.safe_load(fm)
    except yaml.YAMLError:
        return False
    return isinstance(d, dict) and "ban_sao" in d


def co_tep_cu(office_root: Path) -> bool:
    """Còn tệp `tasks/*.md` (trừ README.md) không phải tệp sao."""
    thu_muc = _dir(office_root)
    if not thu_muc.is_dir():
        return False
    for tep in sorted(thu_muc.glob("*.md")):
        if tep.name.lower() == "readme.md" or not tep.is_file():
            continue
        if not la_tep_sao(tep.read_bytes().decode("utf-8", errors="replace")):
            return True
    return False


def _dong_bang(conn: Any, sql: str, args: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    cur = conn.execute(sql, args)
    cot = [c[0] for c in cur.description]
    return [dict(zip(cot, tuple(r))) for r in cur.fetchall()]


def dong_bo_tep_phieu(
    ops: "OfficeOperationsEngine", *, ma: str | None = None, chi_kiem: bool = False
) -> dict[str, Any]:
    """Sinh lại tệp sao từ bảng. Chưa có mốc chuyển dữ liệu (hoặc DB trong bộ nhớ) thì không ghi gì."""
    from . import phieu_giao, thong_bao
    from .phieu_kho import MOC_DA_CHUYEN, doc_moc, ghi_hoat_dong

    ket: dict[str, Any] = {"bo_qua": False, "da_ghi": [], "bi_sua": []}
    conn = ops.conn
    if ops.store.is_memory_db or doc_moc(conn, MOC_DA_CHUYEN) is None:
        ket["bo_qua"] = True
        return ket
    office_root = Path(ops.office_root)
    if ma is None:
        rows = _dong_bang(conn, "SELECT * FROM office_tasks ORDER BY id")
    else:
        ma = nfc(str(ma))
        rows = _dong_bang(conn, "SELECT * FROM office_tasks WHERE task_code = ?", (ma,))
        if rows and rows[0].get("parent_task_code"):
            rows += _dong_bang(
                conn, "SELECT * FROM office_tasks WHERE task_code = ?", (rows[0]["parent_task_code"],)
            )
    ten_vai = {str(v["slug"]): str(v["display_name"] or v["slug"]) for v in ops.get_roster(active_only=False)}
    for row in rows:
        ma_p = str(row["task_code"])
        try:
            tep = duong_tep_phieu(office_root, ma_p)
        except ValueError:
            continue
        cu = tep.read_bytes() if tep.is_file() else None
        r = conn.execute("SELECT bam FROM phieu_tep_bam WHERE ma_phieu = ?", (ma_p,)).fetchone()
        bam_cu = None if r is None else str(r[0])
        bi_sua = bam_cu is not None and (cu is None or hashlib.sha256(cu).hexdigest() != bam_cu)
        if bi_sua:
            ket["bi_sua"].append(ma_p)
            ghi_hoat_dong(conn, ma_p, "tep_bi_sua", tac_gia="hệ thống", chi_tiet="tệp phiếu bị sửa ngoài, đã khôi phục")
        if chi_kiem and not (bi_sua or cu is None or bam_cu is None):
            continue
        du_an = ""
        if row.get("du_an_id") is not None:
            d = conn.execute("SELECT ten FROM du_an WHERE id = ?", (row["du_an_id"],)).fetchone()
            du_an = "" if d is None else str(d[0])
        van_ban = sinh_tep_sao(
            row,
            ten_vai=ten_vai,
            binh_luan=phieu_giao.liet_ke_binh_luan(conn, ma_p),
            hoat_dong=phieu_giao.liet_ke_hoat_dong(conn, ma_p),
            viec_con=_dong_bang(
                conn, "SELECT * FROM office_tasks WHERE parent_task_code = ? ORDER BY id", (ma_p,)
            ),
            cham_cheo=_dong_bang(
                conn, "SELECT * FROM peer_reviews WHERE task_code = ? ORDER BY review_round, id", (ma_p,)
            ),
            ten_du_an=du_an,
        )
        moi = van_ban.encode("utf-8")
        if moi != cu:
            tep.parent.mkdir(parents=True, exist_ok=True)
            tep.write_bytes(moi)
            ket["da_ghi"].append(ma_p)
        bam_moi = hashlib.sha256(moi).hexdigest()
        if bam_cu != bam_moi:
            conn.execute(
                "INSERT OR REPLACE INTO phieu_tep_bam (ma_phieu, bam, ghi_luc) VALUES (?, ?, ?)",
                (ma_p, bam_moi, now_iso()),
            )
    conn.commit()
    if ket["bi_sua"]:
        try:
            thong_bao.gui_nguoi_cai_dat("Tệp phiếu bị sửa từ ngoài, đã khôi phục: " + ", ".join(ket["bi_sua"]))
        except Exception:
            pass
    return ket
