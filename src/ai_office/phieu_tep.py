"""Tệp phiếu `tasks/<mã>.md`: bản sao chỉ đọc do máy chủ sinh lại từ bảng `office_tasks` (`dong_bo_tep_phieu`).

Bảng là nguồn duy nhất. Tệp sửa từ ngoài thì bị khôi phục, không bao giờ được đọc vào bảng; chỉ lần chuyển dữ liệu
(`chuyen_phieu`) còn đọc tệp phiếu cũ. Không import office_ops (tránh vòng nhập).
"""
from __future__ import annotations

import hashlib
import json
import logging
import os
import re
import time
from collections.abc import Iterator, Mapping, Sequence
from contextlib import contextmanager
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


logger = logging.getLogger(__name__)

NHAT_KY_TAO_TREN_WEB = "tạo phiếu trên web."
# Dòng nhật ký máy chủ tự sinh trong tệp phiếu kiểu cũ (tác giả "chủ"): lần chuyển dữ liệu không coi là bình luận.
DONG_NHAT_KY_MAY_CHU: frozenset[str] = frozenset({NHAT_KY_TAO_TREN_WEB})


def khoa_dong_nhat_ky(ma: str, tac_gia_tho: str, noi_dung: str, gio_vn: str) -> str:
    """Khoá nguồn của một dòng nhật ký `- <giờ VN> <tác giả>: <nội dung>`.

    Dùng chung cho bình luận ghi từ web (dòng nó sinh ra trong tệp) và bước chuyển dữ liệu (đọc lại dòng đó),
    nên chạy chuyển dữ liệu nhiều lần không nhân đôi bình luận.
    """
    return f"{ma}:{hashlib.sha1(nfc(f'{gio_vn}|{tac_gia_tho}|{noi_dung}').encode('utf-8')).hexdigest()[:16]}"


def _dir(office_root: Path) -> Path:
    return Path(office_root) / "tasks"


_MA_HOP_LE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")
_TEN_THIET_BI = re.compile(r"(?i)(con|prn|aux|nul|com\d|lpt\d)(\..*)?")


def ma_phieu_hop_le(ma: Any) -> bool:
    """Mã phiếu dùng được làm tên tệp `tasks/<mã>.md`: chữ số Latinh, `.`, `_`, `-`; không `..`, không tên thiết bị,
    không kết thúc bằng `.` (Windows bỏ dấu chấm cuối nên `thanh-pham/<mã>.` trùng thư mục của phiếu khác)."""
    s = str(ma or "")
    return (
        bool(_MA_HOP_LE.fullmatch(s)) and ".." not in s and not s.endswith(".") and not _TEN_THIET_BI.fullmatch(s)
    )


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
# Ô "CEO hỏi lại cho rõ trước khi làm" của hộp Giao việc: máy chủ ghi lời dặn này thành dòng đầu mô tả phiếu,
# tệp sao thấy dòng đó thì thêm `hoi_lai_truoc: có` (không cần cột riêng; bỏ dòng dặn là bỏ yêu cầu).
LOI_DAN_HOI_LAI = (
    "Chủ muốn CEO hỏi lại cho rõ trước khi làm: dùng biểu mẫu (AskUserQuestion) hỏi 1–3 câu có phương án "
    "(mục đích, khách hàng, kênh, số lượng, hạn), nhận trả lời rồi mới chia việc."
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
    # Mô tả
    mo_ta = _val(row, "mo_ta").strip()
    if mo_ta.startswith(LOI_DAN_HOI_LAI):  # ô tuỳ chọn, chỉ có khi chủ bật: phiếu cũ giữ nguyên khuôn
        co_hoi_lai: dict[str, Any] = {}
        for k, v in fm.items():
            co_hoi_lai[k] = v
            if k == "can_chu_duyet":
                co_hoi_lai["hoi_lai_truoc"] = "có"
        fm = co_hoi_lai
    dau = yaml.safe_dump(fm, allow_unicode=True, sort_keys=False, width=10000)

    # Yêu cầu
    yeu_cau = (
        f"- **Ràng buộc:** {_mot_dong(_val(row, 'constraints_text'))}".rstrip()
        + f"\n- **Xong khi:** {_mot_dong(_val(row, 'done_criteria'))}".rstrip()
        + f"\n- **Skill dùng:** {_mot_dong(_val(row, 'skill_name')) or 'Không có'}"
    )
    # Đầu vào
    from .thu_vien_video import doc_chon, dong_dau_vao

    chon = doc_chon(_val(row, "video_chon"))
    dong_vao = [_mot_dong(x) for x in dong_dau_vao(chon)] if chon else []
    dong_vao += [_mot_dong(x) for x in _val(row, "dau_vao").split("\n") if x.strip()]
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
    def dong_nk(gio: Any, tg: str, nd: str, *, du: bool = False) -> str:
        # Bình luận ghi đủ: cắt ở 500 ký tự thì chỉ đạo của CEO mất nửa sau (khách 24/12/2026: 93 trên 236 bình luận).
        chu = _mot_dong(nd)
        cat = chu if du or len(chu) <= _CAT_NHAT_KY else f"{chu[:_CAT_NHAT_KY].rstrip()}… (còn {len(chu) - _CAT_NHAT_KY} chữ)"
        return f"- {_gio_vn_tu(gio)} {tg}: {cat}"

    duyet: list[str] = []
    if _val(row, "decision_id"):
        duyet.append(f"- Mã quyết định: {_val(row, 'decision_id')}")
    for h in sorted((x for x in hoat_dong if _val(x, "loai") == "duyet"), key=_khoa_sap):
        duyet.append(dong_nk(_val(h, "tao_luc"), _val(h, "tac_gia") or "hệ thống", _noi_dung_hoat_dong(h), du=True))
    chu_duyet = "\n".join(duyet) if duyet else "Chưa có."
    # Nhật ký
    moi: list[tuple[tuple[float, int, int], str]] = []
    for b in binh_luan:
        k = _khoa_sap(b)
        moi.append(((k[0], k[1], 0), dong_nk(_val(b, "tao_luc"), _tac_gia_binh_luan(b), _val(b, "noi_dung"), du=True)))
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


_KHOA_CHO_TOI_DA_S = 15.0


@contextmanager
def _khoa_tep_sao(duong: Path) -> Iterator[None]:
    """Khoá giữa các tiến trình (máy chủ web, MCP của từng đoạn chat, hook) quanh việc kiểm và ghi một tệp sao.

    Trong khoá: đọc tệp và mã băm, sinh lại, ghi tệp, ghi mã băm rồi commit. Tiến trình khác vì thế không bao giờ thấy
    tệp mới nằm cạnh mã băm cũ chưa commit (sẽ thành báo nhầm "tệp bị sửa ngoài"). Chờ quá lâu thì OSError.
    """
    duong.parent.mkdir(parents=True, exist_ok=True)
    han = time.monotonic() + _KHOA_CHO_TOI_DA_S
    with open(duong, "a+b") as f:
        if os.name == "nt":
            import msvcrt

            def khoa() -> None:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)

            def mo() -> None:
                f.seek(0)
                msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            def khoa() -> None:
                fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)

            def mo() -> None:
                fcntl.flock(f.fileno(), fcntl.LOCK_UN)

        while True:
            try:
                khoa()
                break
            except OSError:
                if time.monotonic() > han:
                    raise
                time.sleep(0.01)
        try:
            yield
        finally:
            mo()


def _sinh_tu_bang(conn: Any, row: Mapping[str, Any], ten_vai: Mapping[str, str]) -> bytes:
    from . import phieu_giao

    ma_p = str(row["task_code"])
    du_an = ""
    if row.get("du_an_id") is not None:
        d = conn.execute("SELECT ten FROM du_an WHERE id = ?", (row["du_an_id"],)).fetchone()
        du_an = "" if d is None else str(d[0])
    return sinh_tep_sao(
        row,
        ten_vai=ten_vai,
        binh_luan=phieu_giao.liet_ke_binh_luan(conn, ma_p),
        hoat_dong=phieu_giao.liet_ke_hoat_dong(conn, ma_p),
        viec_con=_dong_bang(conn, "SELECT * FROM office_tasks WHERE parent_task_code = ? ORDER BY id", (ma_p,)),
        cham_cheo=_dong_bang(
            conn, "SELECT * FROM peer_reviews WHERE task_code = ? ORDER BY review_round, id", (ma_p,)
        ),
        ten_du_an=du_an,
    ).encode("utf-8")


def dong_bo_tep_phieu(
    ops: "OfficeOperationsEngine", *, ma: str | None = None, chi_kiem: bool = False
) -> dict[str, Any]:
    """Sinh lại tệp sao từ bảng. Chưa có mốc chuyển dữ liệu (hoặc DB trong bộ nhớ) thì không ghi gì.

    `ma`: chỉ phiếu đó và phiếu cha của nó. `chi_kiem`: chỉ sinh lại tệp bị sửa, bị mất hay chưa có mã băm.
    Tệp chỉ bị coi là sửa ngoài khi khác mã băm đã ghi VÀ khác bản sinh từ bảng lúc này; mỗi tệp được kiểm, ghi và
    ghi mã băm trong một khoá giữa các tiến trình, commit ngay.
    """
    from . import thong_bao
    from .phieu_kho import MOC_DA_CHUYEN, doc_moc, ghi_hoat_dong

    ket: dict[str, Any] = {"bo_qua": False, "da_ghi": [], "bi_sua": []}
    conn = ops.conn
    if ops.store.is_memory_db or doc_moc(conn, MOC_DA_CHUYEN) is None:
        ket["bo_qua"] = True
        return ket
    # Không giữ giao dịch dở (khoá ghi, ảnh chụp đọc cũ) trong lúc chờ khoá tệp sao; hàm này vốn commit.
    conn.commit()
    office_root = Path(ops.office_root)
    if ma is None:
        cac_ma = [str(r[0]) for r in conn.execute("SELECT task_code FROM office_tasks ORDER BY id").fetchall()]
    else:
        ma = nfc(str(ma))
        r = conn.execute("SELECT parent_task_code FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
        cac_ma = [] if r is None else [ma] + ([str(r[0])] if r[0] else [])
    ten_vai = {str(v["slug"]): str(v["display_name"] or v["slug"]) for v in ops.get_roster(active_only=False)}
    db = getattr(ops.store, "db_path_str", "") or str(office_root / ".memory" / "office_brain.db")
    duong_khoa = Path(f"{db}.tep-sao.khoa")
    for ma_p in cac_ma:
        try:
            tep = duong_tep_phieu(office_root, ma_p)
        except ValueError:
            continue
        try:
            with _khoa_tep_sao(duong_khoa):
                rows = _dong_bang(conn, "SELECT * FROM office_tasks WHERE task_code = ?", (ma_p,))
                if not rows:
                    continue
                row = rows[0]
                cu = tep.read_bytes() if tep.is_file() else None
                r = conn.execute("SELECT bam FROM phieu_tep_bam WHERE ma_phieu = ?", (ma_p,)).fetchone()
                bam_cu = None if r is None else str(r[0])
                khop_bam = cu is not None and bam_cu is not None and hashlib.sha256(cu).hexdigest() == bam_cu
                if chi_kiem and khop_bam:
                    continue
                moi = _sinh_tu_bang(conn, row, ten_vai)
                if cu != moi:
                    # Khác bản sinh từ bảng lúc này VÀ khác mã băm đã ghi: tệp bị sửa từ ngoài. Tệp đã đúng bản sinh
                    # từ bảng (ví dụ tiến trình khác vừa sinh lại) thì không phải bị sửa, chỉ cần ghi lại mã băm.
                    bi_sua = bam_cu is not None and not khop_bam
                    if bi_sua:
                        ghi_hoat_dong(
                            conn, ma_p, "tep_bi_sua", tac_gia="hệ thống", chi_tiet="tệp phiếu bị sửa ngoài, đã khôi phục"
                        )
                        moi = _sinh_tu_bang(conn, row, ten_vai)  # bản sao mang luôn dòng hoạt động vừa ghi
                    tep.parent.mkdir(parents=True, exist_ok=True)
                    tep.write_bytes(moi)
                    ket["da_ghi"].append(ma_p)
                    if bi_sua:
                        ket["bi_sua"].append(ma_p)
                bam_moi = hashlib.sha256(moi).hexdigest()
                if bam_cu != bam_moi:
                    conn.execute(
                        "INSERT OR REPLACE INTO phieu_tep_bam (ma_phieu, bam, ghi_luc) VALUES (?, ?, ?)",
                        (ma_p, bam_moi, now_iso()),
                    )
                conn.commit()
        except OSError:
            # Tệp bị khoá, thiếu quyền, đầy ổ: bỏ phần ghi dở của phiếu này (dòng `tep_bi_sua` chưa commit), đi tiếp;
            # lần đồng bộ sau sinh lại tệp.
            conn.rollback()
            logger.warning("Không sinh lại được tệp sao của phiếu %s", ma_p, exc_info=True)
    if ket["bi_sua"]:
        try:
            thong_bao.gui_nguoi_cai_dat("Tệp phiếu bị sửa từ ngoài, đã khôi phục: " + ", ".join(ket["bi_sua"]))
        except Exception:
            pass
    return ket
