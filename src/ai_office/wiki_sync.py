"""
13 Canonical `wiki/*.md` Pages <-> `office_brain.db` Bidirectional Sync (`ai_office.wiki_sync`)
===============================================================================================
Maintains the strict boundary between:
1. The 13 top-level canonical enterprise wiki pages (`wiki/*.md`), edited directly by their
   Single-Writer `owner_role` and gated by CEO approval (`CHƯA DUYỆT` vs `ĐÃ DUYỆT`).
2. `office_brain.db` (`OfficeMemoryStore`), where unapproved wiki edits are ingested strictly
   as `confidence_tier="HYPOTHESIS"` so `store.recall(..., verified_only=True)` never leaks
   unapproved facts or prices until CEO approval promotes them to `VERIFIED` and refreshes
   the delimited sync block in `CURRENT_RULES.md`.
"""

from __future__ import annotations

import datetime as dt
import difflib
import hashlib
import re
from pathlib import Path
from typing import Any

from .memory_store import OfficeMemoryStore
from .roster_catalog import (
    CANONICAL_ROLE_DEPARTMENT_KEYS,
    VALID_MEMORY_DEPARTMENTS,
    resolve_canonical_slug,
)
from .security import redact_secrets
from .text_vn import nfc

STATUS_APPROVED = "ĐÃ DUYỆT"
STATUS_UNAPPROVED = "CHƯA DUYỆT"
STATUS_MISSING = "CHƯA TẠO"

CURRENT_RULES_SYNC_START = "<!-- AI_OFFICE_WIKI_SYNC_START -->"
CURRENT_RULES_SYNC_END = "<!-- AI_OFFICE_WIKI_SYNC_END -->"

CANONICAL_WIKI_PAGES: dict[str, str] = {
    "ho-so-doanh-nghiep.md": "ceo",
    "thuong-hieu.md": "leader",
    "bo-nhan-dien.md": "media",
    "san-pham.md": "san-pham-dao-tao",
    "khach-hang.md": "nghien-cuu",
    "doi-thu.md": "nghien-cuu",
    "nguon-nghien-cuu.md": "nghien-cuu",
    "faq-da-duyet.md": "sale-cskh",
    "bang-chung.md": "leader",
    "ngan-hang-hook.md": "content",
    "kenh-tai-nguyen.md": "social",
    "tuyen-noi-dung.md": "leader",
    "so-bai-hoc.md": "ceo",
}

PINNED_CANONICAL_WIKI_PAGES: frozenset[str] = frozenset(
    {
        "ho-so-doanh-nghiep.md",
        "san-pham.md",
        "thuong-hieu.md",
    }
)

LIVING_LOG_WIKI_PAGES: frozenset[str] = frozenset(
    {
        "ngan-hang-hook.md",
        "bang-chung.md",
        "so-bai-hoc.md",
    }
)

STEP4_CORE_WIKI_ORDER: tuple[str, ...] = (
    "san-pham.md",
    "nguon-nghien-cuu.md",
    "khach-hang.md",
    "doi-thu.md",
    "thuong-hieu.md",
    "bo-nhan-dien.md",
    "faq-da-duyet.md",
    "kenh-tai-nguyen.md",
    "tuyen-noi-dung.md",
)

WIKI_DRAFT_SKILL_MAP: dict[str, str | None] = {
    "ho-so-doanh-nghiep.md": "phong-van-thuong-hieu",
    "san-pham.md": None,
    "nguon-nghien-cuu.md": "quet-noi-dau",
    "khach-hang.md": "chan-dung-khach-hang",
    "doi-thu.md": "ho-so-doi-thu",
    "thuong-hieu.md": "chien-luoc-thuong-hieu",
    "bo-nhan-dien.md": "bo-nhan-dien-thuong-hieu",
    "faq-da-duyet.md": None,
    "kenh-tai-nguyen.md": "thiet-lap-kenh",
    "tuyen-noi-dung.md": "tuyen-noi-dung",
    "ngan-hang-hook.md": None,
    "bang-chung.md": None,
    "so-bai-hoc.md": "vong-doi-skill",
}

WIKI_PAGE_TITLES_VI: dict[str, str] = {
    "ho-so-doanh-nghiep.md": "Hồ sơ Doanh nghiệp",
    "thuong-hieu.md": "Chiến lược & Định vị Thương hiệu",
    "bo-nhan-dien.md": "Bộ Nhận diện Hình ảnh & Màu sắc",
    "san-pham.md": "Danh mục Sản phẩm & Bảng giá",
    "khach-hang.md": "Chân dung Khách hàng Mục tiêu",
    "doi-thu.md": "Hồ sơ Đối thủ Cạnh tranh",
    "nguon-nghien-cuu.md": "Nguồn Dữ liệu & Nghiên cứu Thị trường",
    "faq-da-duyet.md": "Câu hỏi Thường gặp Đã duyệt (FAQ)",
    "bang-chung.md": "Kho Bằng chứng & Số liệu Thực tế",
    "ngan-hang-hook.md": "Ngân hàng Câu mở đầu (Hook)",
    "kenh-tai-nguyen.md": "Kênh Truyền thông & Tài nguyên số",
    "tuyen-noi-dung.md": "Tuyến Nội dung Chủ lực",
    "so-bai-hoc.md": "Sổ Bài học Vận hành Đúc kết",
}

_ENGINE_TEMPLATES_WIKI_DIR = Path(__file__).resolve().parents[2] / "templates" / "wiki"

CURRENT_RULES_SYNC_PAGES: tuple[tuple[str, str], ...] = (
    ("ho-so-doanh-nghiep.md", "Hồ sơ doanh nghiệp"),
    ("san-pham.md", "Sản phẩm & Bảng giá"),
)

_STATUS_LINE_RE = re.compile(
    r"^(?P<prefix>[ \t]*(?:[-*>][ \t]+)?"
    r"(?:"
    r"\*\*Trạng[ \t]+thái[ \t]*:\*\*"
    r"|\*\*Trạng[ \t]+thái\*\*[ \t]*:"
    r"|(?P<line_bold>\*\*)Trạng[ \t]+thái[ \t]*:"
    r"|Trạng[ \t]+thái[ \t]*:"
    r")"
    r"[ \t]*)"
    r"(?P<raw_value>[^\n]*?)[ \t]*$",
    flags=re.IGNORECASE | re.MULTILINE,
)
_H1_RE = re.compile(r"^#[ \t]+[^\n]*$", flags=re.MULTILINE)
_APPROVAL_HISTORY_HEADING_RE = re.compile(
    r"^##[ \t]+Lịch\s+sử\s+duyệt[ \t]*$",
    flags=re.IGNORECASE | re.MULTILINE,
)
_NEXT_H2_RE = re.compile(r"^##[ \t]+", flags=re.MULTILINE)
_MISSING_DATA_RE = re.compile(r"chưa\s+có\s+dữ\s+liệu", flags=re.IGNORECASE)
_META_HEADER_LINE_RE = re.compile(
    r"^[ \t]*(?:[-*>][ \t]+)?\*{0,2}(Chủ\s+trang|Trạng\s+thái|Cập\s+nhật)\b[^\n]*$",
    flags=re.IGNORECASE,
)
_INTERVIEW_SECTION_RE = re.compile(
    r"(^##[ \t]+Từ\s+buổi\s+phỏng\s+vấn[ \t]*\n(?:.*?\n)*?)(?=-+[ \t]*chưa\s+có\s+dữ\s+liệu)",
    flags=re.IGNORECASE | re.MULTILINE,
)


def _strip_approval_history_section(text_nfc: str) -> str:
    m = _APPROVAL_HISTORY_HEADING_RE.search(text_nfc)
    if not m:
        return text_nfc
    after = text_nfc[m.end() :]
    next_h2 = _NEXT_H2_RE.search(after)
    if next_h2:
        return text_nfc[: m.start()] + after[next_h2.start() :]
    return text_nfc[: m.start()]


def _load_template_baseline_lines(page_name: str, office_root: Path | str | None = None) -> set[str]:
    lines: set[str] = set()
    candidates = [_ENGINE_TEMPLATES_WIKI_DIR / page_name]
    if office_root is not None:
        candidates.append(Path(office_root) / "luu-tru" / "khuon-goc" / "wiki" / page_name)
    for cand in candidates:
        if cand.is_file():
            try:
                raw, _ = _read_markdown_nfc(cand)
                for ln in _strip_approval_history_section(raw).splitlines():
                    stripped = ln.strip()
                    if stripped:
                        lines.add(stripped)
            except OSError:
                continue
    return lines


def has_substantive_wiki_content(
    page_name: str,
    text_nfc: str,
    office_root: Path | str | None = None,
) -> bool:
    """Return True iff `text_nfc` contains real company facts beyond template boilerplate and `chưa có dữ liệu`."""
    canonical_name = _normalize_canonical_page_name(page_name)
    baseline_lines = _load_template_baseline_lines(canonical_name, office_root)
    body = _strip_approval_history_section(nfc(text_nfc))
    alnum_count = 0

    for raw_line in body.splitlines():
        s = raw_line.strip()
        if not s or s.startswith("#"):
            continue
        if _META_HEADER_LINE_RE.match(s) or _STATUS_LINE_RE.match(s):
            continue
        if s in baseline_lines:
            continue
        # Remove template missing-data placeholders and Markdown punctuation/labels
        cleaned = _MISSING_DATA_RE.sub("", s)
        # Handle bullet labels like `- Tên thương hiệu: chưa có dữ liệu` where prefix matches template structure
        if ":" in s and _MISSING_DATA_RE.search(s.split(":", 1)[1]):
            prefix_as_blank = f"{s.split(':', 1)[0]}: chưa có dữ liệu"
            if prefix_as_blank in baseline_lines or not _MISSING_DATA_RE.sub("", s.split(":", 1)[1]).strip():
                continue
        cleaned = re.sub(r"[|\-:*`_>\[\]()\s]+", "", cleaned)
        if not cleaned:
            continue
        alnum_count += sum(1 for ch in cleaned if ch.isalnum())
        if alnum_count >= 3:
            return True
    return False


def resolve_effective_wiki_assignee(page_name: str, active_roles: set[str] | None = None) -> str:
    canonical_name = _normalize_canonical_page_name(page_name)
    owner = CANONICAL_WIKI_PAGES[canonical_name]
    if active_roles is None or owner in active_roles:
        return owner
    if owner in {"san-pham-dao-tao", "sale-cskh", "social"} and "ceo" in active_roles:
        return "ceo"
    return owner


def count_active_desktop_sessions(office_root: Path | str) -> dict[str, Any]:
    """Parse `ops/so-phien.md` to report active fixed Claude Desktop chats (`local_...` rows marked `ĐANG DÙNG`)."""
    so_phien = Path(office_root) / "ops" / "so-phien.md"
    if not so_phien.is_file():
        return {"exists": False, "active_count": 0, "roles": []}
    try:
        text_nfc, _ = _read_markdown_nfc(so_phien)
    except OSError:
        return {"exists": False, "active_count": 0, "roles": []}

    # Stop before `## Đoạn chat đã lưu trữ`
    archived_idx = text_nfc.find("## Đoạn chat đã lưu trữ")
    active_section = text_nfc[:archived_idx] if archived_idx != -1 else text_nfc
    roles: list[str] = []
    for line in active_section.splitlines():
        s = line.strip()
        if not s.startswith("|") or "---" in s:
            continue
        cells = [c.strip().strip("`") for c in s.strip("|").split("|")]
        if len(cells) < 8:
            continue
        role_val, addr_val, status_val = cells[2], cells[3], cells[7].upper()
        if "ĐANG DÙNG" in status_val and addr_val and "chưa có dữ liệu" not in addr_val.lower():
            if role_val and role_val not in roles:
                roles.append(role_val)
    return {"exists": True, "active_count": len(roles), "roles": roles}


def _memory_department_for_role(role_slug: str) -> str:
    canonical = resolve_canonical_slug(role_slug)
    dept = CANONICAL_ROLE_DEPARTMENT_KEYS.get(canonical, "global")
    return dept if dept in VALID_MEMORY_DEPARTMENTS else "global"


def _normalize_canonical_page_name(page_name: str) -> str:
    clean = nfc(page_name).strip()
    if not clean or "/" in clean or "\\" in clean:
        raise ValueError(f"Invalid canonical wiki page name: {page_name!r}")
    if not clean.endswith(".md"):
        clean = f"{clean}.md"
    if clean not in CANONICAL_WIKI_PAGES:
        raise ValueError(
            f"Unknown canonical wiki page {clean!r}; expected one of the 13 canonical pages in wiki/."
        )
    return clean


def _read_markdown_nfc(path: Path) -> tuple[str, bool]:
    """Read Markdown handling UTF-8 BOM and return `(nfc_text, needed_normalization)`."""
    raw_bytes = path.read_bytes()
    has_bom = raw_bytes.startswith(b"\xef\xbb\xbf")
    raw_text = raw_bytes.decode("utf-8-sig")
    if "\r\n" in raw_text or "\r" in raw_text:
        raw_text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    normalized = nfc(raw_text)
    return normalized, (has_bom or normalized != raw_text)


def _write_markdown_nfc(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(nfc(text), encoding="utf-8", newline="\n")


_WIKI_VN_PHONE_RE = re.compile(r"(?<!\d)(0[35789]\d{8})(?!\d)")
_WIKI_FENCE_OPEN_RE = re.compile(r"^(`{3,}|~{3,})(.*)$")


def sanitize_wiki_content_for_safety_audit(text: str) -> str:
    """
    Redact live API keys/tokens and mask unmasked 10-digit Vietnamese mobile numbers
    (`0912345678` -> `0912***678`) outside fenced code blocks so Web Wiki edits never
    trigger `phone_leak` / `secret_leak` during scheduled 03h/07h safety audits.
    """
    cleaned = redact_secrets(nfc(str(text or "")).replace("\r\n", "\n").replace("\r", "\n"))
    had_trailing_nl = cleaned.endswith("\n")
    out_lines: list[str] = []
    active_fence: tuple[str, int] | None = None
    for line in cleaned.splitlines():
        stripped = line.lstrip()
        if active_fence is not None:
            f_char, f_len = active_fence
            rest = stripped.lstrip(f_char)
            if (len(stripped) - len(rest)) >= f_len and not rest.strip():
                active_fence = None
            out_lines.append(line)
            continue
        m_open = _WIKI_FENCE_OPEN_RE.match(stripped)
        if m_open:
            fence_token = m_open.group(1)
            rest = m_open.group(2)
            f_char = fence_token[0]
            f_len = len(fence_token)
            if (f_char * f_len) not in rest and (f_char != "`" or "`" not in rest):
                active_fence = (f_char, f_len)
                out_lines.append(line)
                continue
        out_lines.append(
            _WIKI_VN_PHONE_RE.sub(lambda m: f"{m.group(1)[:4]}***{m.group(1)[-3:]}", line)
        )
    result = "\n".join(out_lines)
    if had_trailing_nl and not result.endswith("\n"):
        result += "\n"
    return result


def _extract_approval_status(text_nfc: str) -> str:
    m = _STATUS_LINE_RE.search(text_nfc)
    if not m:
        return STATUS_UNAPPROVED
    val = nfc(m.group("raw_value")).strip().strip("*").strip().upper()
    if STATUS_UNAPPROVED in val:
        return STATUS_UNAPPROVED
    if STATUS_APPROVED in val:
        return STATUS_APPROVED
    return STATUS_UNAPPROVED


def _format_status_replacement(match: re.Match[str], new_status: str) -> str:
    prefix = match.group("prefix")
    if not prefix.endswith((" ", "\t")):
        prefix = f"{prefix} "
    raw_value = match.group("raw_value").strip()
    if match.group("line_bold"):
        return f"{prefix}{new_status}**"
    if raw_value.startswith("**") and raw_value.endswith("**") and len(raw_value) >= 4:
        return f"{prefix}**{new_status}**"
    return f"{prefix}{new_status}"


def _set_approval_status(text_nfc: str, new_status: str) -> str:
    if _STATUS_LINE_RE.search(text_nfc):
        return _STATUS_LINE_RE.sub(
            lambda m: _format_status_replacement(m, new_status),
            text_nfc,
            count=1,
        )
    status_line = f"- Trạng thái: {new_status}"
    h1 = _H1_RE.search(text_nfc)
    if h1:
        insert_pos = h1.end()
        rest = text_nfc[insert_pos:]
        if rest.startswith("\n"):
            return f"{text_nfc[:insert_pos]}\n{status_line}{rest}"
        return f"{text_nfc[:insert_pos]}\n{status_line}\n{rest}"
    if not text_nfc.strip():
        return f"{status_line}\n"
    return f"{status_line}\n\n{text_nfc}"


def _append_approval_audit_line(text_nfc: str, audit_line: str) -> str:
    m = _APPROVAL_HISTORY_HEADING_RE.search(text_nfc)
    if not m:
        base = text_nfc.rstrip("\n")
        return f"{base}\n\n## Lịch sử duyệt\n\n{audit_line}\n"
    next_h2 = _NEXT_H2_RE.search(text_nfc, m.end())
    if next_h2:
        before = text_nfc[: next_h2.start()].rstrip("\n")
        after = text_nfc[next_h2.start() :]
        return f"{before}\n{audit_line}\n\n{after}"
    base = text_nfc.rstrip("\n")
    return f"{base}\n{audit_line}\n"


def _strip_stray_sync_markers(text: str) -> str:
    cleaned = re.sub(
        rf"^[ \t]*(?:{re.escape(CURRENT_RULES_SYNC_START)}|{re.escape(CURRENT_RULES_SYNC_END)})[ \t]*\n?",
        "",
        text,
        flags=re.MULTILINE,
    )
    return cleaned.replace(CURRENT_RULES_SYNC_START, "").replace(CURRENT_RULES_SYNC_END, "")


def _bo_lich_su(text_nfc: str) -> str:
    """Bỏ mục "Lịch sử duyệt", giữ các mục đứng sau nó."""
    m = _APPROVAL_HISTORY_HEADING_RE.search(text_nfc)
    if not m:
        return text_nfc
    sau = _NEXT_H2_RE.search(text_nfc, m.end())
    dau = text_nfc[: m.start()].rstrip()
    return f"{dau}\n\n{text_nfc[sau.start():]}" if sau else dau


def _bo_dau_trang(text_nfc: str) -> list[str]:
    """Bỏ phần đầu trang (chủ trang, trạng thái duyệt, ngày cập nhật), giữ "Trạng thái: Đang mở bán" của từng sản phẩm."""
    ra: list[str] = []
    da_bo: set[str] = set()
    dau = True
    for d in text_nfc.splitlines():
        dau = dau and not d.lstrip().startswith("##")
        if m := _META_HEADER_LINE_RE.match(d):
            loai = " ".join(nfc(m.group(1)).lower().split())
            if STATUS_APPROVED in d or STATUS_UNAPPROVED in d or (dau and loai not in da_bo):
                da_bo.add(loai)
                continue
        ra.append(d)
    return ra


_COT_BO = frozenset({"nguồn", "cập nhật"})
_HANG_BANG_RE = re.compile(r"^\s*\|.*\|\s*$")


def _bo_cot_nguon(dong: list[str]) -> list[str]:
    """Bỏ cột "Nguồn", "Cập nhật" trong bảng: quy tắc hiện hành đọc ở đầu mỗi phiên, nguồn nằm trong sổ tay."""
    ra: list[str] = []
    bo: set[int] = set()
    trong_bang = False
    for d in dong:
        if not _HANG_BANG_RE.match(d):
            trong_bang = False
            ra.append(d)
            continue
        o = d.strip().strip("|").split("|")
        if not trong_bang:
            trong_bang = True
            bo = {i for i, x in enumerate(o) if x.strip().lower() in _COT_BO}
        ra.append("|" + "|".join(x for i, x in enumerate(o) if i not in bo) + "|" if bo else d)
    return ra


def _rut_gon_trang(text_nfc: str, max_chars: int) -> str:
    """Nội dung trang cho quy tắc hiện hành: cắt giữa hai dòng, không bao giờ giữa câu, và nói rõ còn những mục nào.

    Bản cũ cắt đúng 2.500 ký tự: khách 24/12/2026 mất cả mục tiêu, điều cấm và cách làm việc với chủ mà không ai hay."""
    sach = redact_secrets(_bo_lich_su(text_nfc)).replace(CURRENT_RULES_SYNC_START, "").replace(CURRENT_RULES_SYNC_END, "")
    dong = [
        d.rstrip() for d in _bo_dau_trang(sach)
        if d.strip() and not d.strip().startswith("# ") and "~~" not in d
    ]
    ra: list[str] = []
    dai, con = 0, []
    for d in _bo_cot_nguon(dong):
        if con or dai + len(d) + 1 > max_chars:
            con.append(d)
            continue
        ra.append(d)
        dai += len(d) + 1
    if con:
        while ra and ra[-1].startswith("#"):  # đừng để lại một tiêu đề không có nội dung
            con.insert(0, ra.pop())
        muc = [d.lstrip("# ").strip() for d in con if d.startswith("#")]
        ra.append(
            f"(Còn {len(con)} dòng" + (f", gồm các mục: {'; '.join(muc)}" if muc else " của mục trên") + ". Đọc tiếp trong sổ tay.)"
        )
    return "\n".join(ra).strip()


def _extract_approved_page_summary(
    page_path: Path, max_chars: int = 5000, store: OfficeMemoryStore | None = None
) -> str | None:
    """Phần đã duyệt của trang. Trang đang có dòng mới chờ duyệt thì lấy bản chủ đã duyệt gần nhất."""
    text_nfc = _read_markdown_nfc(page_path)[0] if page_path.is_file() else ""
    if _extract_approval_status(text_nfc) != STATUS_APPROVED:
        text_nfc = (ban_da_duyet(store, page_path.stem) if store is not None else None) or ""
    return _rut_gon_trang(text_nfc, max_chars) or None


# --- Duyệt theo dòng (docs/36 A7, E3) -------------------------------------------------------------------------------------
#
# Trước đây sửa một chữ là cả trang về "chưa duyệt": trang giá của một khách bị kéo về 21 lần, chủ duyệt lúc 10:22 mà tra
# "chỉ mục đã duyệt" thì không ra giá nào. Nay bản chủ duyệt gần nhất vẫn là sự thật đang hiệu lực; chỉ các dòng mới chờ.

_NGAY_GIO_RE = re.compile(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2})?")
_VACH_BANG_RE = re.compile(r"^[\s|:\-]+$")


def ban_da_duyet(store: OfficeMemoryStore, stem: str) -> str | None:
    """Nội dung trang ở lần chủ duyệt gần nhất. Chỉ tính mục do máy ghi từ trang: vai AI bản cũ ghi được cùng khoá này."""
    r = store.conn.execute(
        "SELECT content FROM memories WHERE subject_key = ? AND confidence_tier = 'VERIFIED' AND category = 'canonical_wiki' "
        "ORDER BY status = 'active' DESC, id DESC LIMIT 1",
        (f"wiki:{stem}",),
    ).fetchone()
    return nfc(str(r[0])) if r is not None else None


def _dong_that(text_nfc: str) -> list[str]:
    """Các dòng có nghĩa của trang: bỏ tiêu đề, dòng trạng thái, lịch sử, vạch bảng và ô "chưa có dữ liệu"."""
    return [
        " ".join(d.split())
        for d in _bo_dau_trang(redact_secrets(_bo_lich_su(text_nfc)))
        if d.strip()
        and not d.lstrip().startswith("#")
        and not _VACH_BANG_RE.match(d)
        and _MISSING_DATA_RE.sub("", d).strip(" -*|.:")
    ]


def _bo_ngay(dong: str) -> str:
    return _NGAY_GIO_RE.sub("", dong)


def _cung_mot_dong(cu: str, moi: str) -> bool:
    """`moi` là bản viết lại của `cu`: cùng ô đầu trong bảng, hoặc câu chữ phần lớn giống nhau."""
    if _HANG_BANG_RE.match(cu) and _HANG_BANG_RE.match(moi):
        o = [x.strip().strip("|").split("|")[0].strip().lower() for x in (cu, moi)]
        if o[0] and o[0] == o[1]:
            return True
    return cu in moi or difflib.SequenceMatcher(None, cu, moi).ratio() >= 0.5


def dong_cho_duyet(store: OfficeMemoryStore, da_duyet: str, moi: str) -> list[str]:
    """Các dòng khác bản đã duyệt mà chưa có lời chủ. Đổi ngày cập nhật, dời chỗ, hay dòng ghi nguồn là điều chủ đã chốt
    (`loi_chu`) và không thêm số tiền nào khác thì không phải chờ."""
    from .cau_lenh import so_tien
    from .loi_chu import dong_co_loi_chu
    from .skill_evolution import luat_da_duyet

    a, b = _dong_that(da_duyet), _dong_that(moi)
    khoa_a, khoa_b = [_bo_ngay(x) for x in a], [_bo_ngay(x) for x in b]
    co_a, co_b = set(khoa_a), set(khoa_b)
    so_cu = {s for x in a for s in so_tien(x)}
    cho: list[str] = []
    for loai, i1, i2, j1, j2 in difflib.SequenceMatcher(None, khoa_a, khoa_b, autojunk=False).get_opcodes():
        if loai == "equal":
            continue
        them = [b[j] for j in range(j1, j2) if khoa_b[j] not in co_a]
        bot = [a[i] for i in range(i1, i2) if khoa_a[i] not in co_b]
        cho += [x for x in them if not dong_co_loi_chu(store.conn, x, so_cu) and not luat_da_duyet(store.conn, x)]
        cho += [
            f"Bỏ: {x}" for x in bot
            if not any(_cung_mot_dong(x, y) for y in them)
        ]
    return cho


def _khoa_cho(stem: str) -> str:
    return f"wiki:{stem}:cho-duyet"


def cac_dong_cho(conn: Any, stem: str) -> list[str]:
    """Các dòng mới của trang đang chờ chủ, để đọc cho chủ nghe khi mời duyệt."""
    r = conn.execute(
        "SELECT content FROM memories WHERE subject_key = ? AND status = 'active' ORDER BY id DESC LIMIT 1", (_khoa_cho(stem),)
    ).fetchone()
    return [d[2:] for d in str(r[0]).splitlines() if d.startswith("- ")] if r is not None else []


def _dong_muc_cho(store: OfficeMemoryStore, stem: str) -> None:
    store.conn.execute("UPDATE memories SET status = 'superseded' WHERE subject_key = ? AND status = 'active'", (_khoa_cho(stem),))
    store.conn.commit()


def _nho_dong_cho(store: OfficeMemoryStore, page_name: str, owner_role: str, cho: list[str], created_by: str) -> dict[str, Any]:
    stem = Path(page_name).stem
    noi_dung = f"Các dòng mới ở wiki/{page_name} chủ chưa duyệt, không dùng cho khách:\n" + "\n".join(f"- {x}" for x in cho)
    cu = store.conn.execute(
        "SELECT id, content FROM memories WHERE subject_key = ? AND status = 'active' ORDER BY id DESC LIMIT 1", (_khoa_cho(stem),)
    ).fetchone()
    if cu is not None and str(cu[1]) == redact_secrets(nfc(noi_dung).strip()):
        return {"ok": True, "id": int(cu[0])}
    return store.remember(
        title=f"Dòng chưa duyệt: {page_name}", content=noi_dung, department=_memory_department_for_role(owner_role),
        category="canonical_wiki", subject_key=_khoa_cho(stem), source_ref=f"wiki/{page_name}", confidence_tier="HYPOTHESIS",
        created_by=created_by,
    )


def _giu_ban_da_duyet(store: OfficeMemoryStore, page_name: str, owner_role: str, da_duyet: str) -> None:
    """Bản đã duyệt phải là mục đang hiệu lực (kho từ bản cũ hơn đã đóng nó lại ngay lần sửa đầu tiên)."""
    r = store.conn.execute(
        "SELECT confidence_tier FROM memories WHERE subject_key = ? AND status = 'active'", (f"wiki:{Path(page_name).stem}",)
    ).fetchall()
    if [str(x[0]) for x in r] != ["VERIFIED"]:
        _remember_canonical_page(
            store, page_name=page_name, content_nfc=da_duyet, owner_role=owner_role, confidence_tier="VERIFIED", created_by="chu"
        )


def lam_moi_quy_tac(store: OfficeMemoryStore) -> bool:
    return _refresh_current_rules(store.office_root, store)


_O_MAU: tuple[tuple[str, str, str], ...] = (
    ("`[Cập nhật sau bước phỏng vấn wiki/ho-so-doanh-nghiep.md]`", "ho-so-doanh-nghiep.md", "mục tiêu 90"),
    ("`[Cập nhật từ wiki/khach-hang.md]`", "ho-so-doanh-nghiep.md", "khách hàng mục tiêu"),
)
_O_MAU_SAN_PHAM = "`[Chỉ sử dụng thông số đã ĐÃ DUYỆT trong wiki/san-pham.md]`"


def _dong_dau_cua_muc(text_nfc: str, ten_muc: str) -> str:
    """Dòng nội dung đầu tiên dưới tiêu đề có `ten_muc`, rỗng khi chưa có."""
    trong = False
    for d in _bo_lich_su(text_nfc).splitlines():
        if d.startswith("#"):
            trong = ten_muc in nfc(d).lower()
        elif trong and _MISSING_DATA_RE.sub("", d).strip(" -*|.:") and not _HANG_BANG_RE.match(d):
            return d.strip().lstrip("-* ").strip()
    return ""


def _dien_o_mau(rules: str, trang: dict[str, str]) -> str:
    """Các ô còn chữ mẫu của bản cài đầu: điền từ sổ tay đã duyệt; chưa có thì nói thẳng là chưa có."""
    for o, ten, muc in _O_MAU:
        if o in rules:
            rules = rules.replace(o, _dong_dau_cua_muc(trang.get(ten, ""), muc) or "chưa có dữ liệu, hỏi chủ")
    return rules.replace(_O_MAU_SAN_PHAM, "xem mục Sản phẩm & Bảng giá bên dưới")


def _refresh_current_rules(office_root: Path, store: OfficeMemoryStore | None = None) -> bool:
    wiki_dir = office_root / "wiki"
    timestamp = dt.datetime.now().strftime("%Y-%m-%d %H:%M")

    block_lines = [
        CURRENT_RULES_SYNC_START,
        "## Thông Số Đồng Bộ Tự Động Từ Wiki Đã Duyệt",
        "",
        f"> Tự động cập nhật lúc `{timestamp}` sau khi CEO duyệt `wiki/ho-so-doanh-nghiep.md` hoặc `wiki/san-pham.md`, "
        "hoặc khi chủ chốt một điều mới.",
        "",
    ]
    if store is not None:
        from .loi_chu import dong_quy_tac

        if dieu := dong_quy_tac(store.conn):
            block_lines += [
                "### Điều chủ đã chốt, đang hiệu lực", "",
                "Mới hơn sổ tay: hai nơi nói khác nhau thì theo mục này.", "", *dieu, "",
            ]

    sections_added = 0
    for filename, heading in CURRENT_RULES_SYNC_PAGES:
        summary = _extract_approved_page_summary(wiki_dir / filename, store=store)
        if summary:
            sections_added += 1
            block_lines.append(f"### {heading} (`wiki/{filename}`)")
            block_lines.append(summary)
            block_lines.append("")

    if sections_added == 0:
        block_lines.append("_Chưa có trang `ho-so-doanh-nghiep.md` hoặc `san-pham.md` nào ở trạng thái ĐÃ DUYỆT._")
        block_lines.append("")

    block_lines.append(CURRENT_RULES_SYNC_END)
    sync_block = "\n".join(block_lines)

    rules_path = office_root / "CURRENT_RULES.md"
    if rules_path.is_file():
        existing, _ = _read_markdown_nfc(rules_path)
        blocks: list[tuple[int, int]] = []
        search_from = 0
        while True:
            s_idx = existing.find(CURRENT_RULES_SYNC_START, search_from)
            if s_idx == -1:
                break
            e_idx = existing.find(CURRENT_RULES_SYNC_END, s_idx + len(CURRENT_RULES_SYNC_START))
            if e_idx == -1:
                break
            end_of_marker = e_idx + len(CURRENT_RULES_SYNC_END)
            blocks.append((s_idx, end_of_marker))
            search_from = end_of_marker

        if blocks:
            first_start, first_end = blocks[0]
            before = _strip_stray_sync_markers(existing[:first_start])
            tail_parts: list[str] = []
            prev_end = first_end
            for dup_start, dup_end in blocks[1:]:
                between = _strip_stray_sync_markers(existing[prev_end:dup_start])
                if between.strip():
                    tail_parts.append(between.strip("\n"))
                prev_end = dup_end
            after_last = _strip_stray_sync_markers(existing[prev_end:])
            if after_last.strip():
                tail_parts.append(after_last.strip("\n"))

            tail = "\n\n".join(tail_parts)
            prefix = f"{before.rstrip()}\n\n" if before.strip() else ""
            suffix = f"\n\n{tail}\n" if tail else "\n"
            updated = f"{prefix}{sync_block}{suffix}"
        else:
            base = _strip_stray_sync_markers(existing).strip("\n")
            updated = f"{base}\n\n{sync_block}\n" if base else f"{sync_block}\n"
    else:
        updated = (
            "# QUY TẮC & THÔNG SỐ HIỆN HÀNH (`CURRENT_RULES.md`)\n\n"
            f"{sync_block}\n"
        )

    ho_so = _read_markdown_nfc(wiki_dir / "ho-so-doanh-nghiep.md")[0] if (wiki_dir / "ho-so-doanh-nghiep.md").is_file() else ""
    if _extract_approval_status(ho_so) != STATUS_APPROVED:
        ho_so = (ban_da_duyet(store, "ho-so-doanh-nghiep") if store is not None else None) or ""
    if ho_so:
        updated = _dien_o_mau(updated, {"ho-so-doanh-nghiep.md": ho_so})
    _write_markdown_nfc(rules_path, updated)
    return True


def _remember_canonical_page(
    store: OfficeMemoryStore,
    *,
    page_name: str,
    content_nfc: str,
    owner_role: str,
    confidence_tier: str,
    created_by: str,
) -> dict[str, Any]:
    stem = Path(page_name).stem
    subject_key = f"wiki:{stem}"
    dept = _memory_department_for_role(owner_role)
    return store.remember(
        title=f"Wiki chuẩn: {page_name}",
        content=content_nfc,
        department=dept,
        category="canonical_wiki",
        subject_key=subject_key,
        source_ref=f"wiki/{page_name}",
        confidence_tier=confidence_tier,
        pinned=(page_name in PINNED_CANONICAL_WIKI_PAGES),
        created_by=created_by,
    )


def is_canonical_wiki_page(file_path: Path | str, office_root: Path | str) -> bool:
    """Return True iff `file_path` is one of the 13 top-level canonical pages under `<office_root>/wiki/`."""
    p = Path(file_path)
    wiki_dir = (Path(office_root) / "wiki").resolve()
    try:
        resolved = p.resolve()
    except OSError:
        return False
    return resolved.parent == wiki_dir and resolved.name in CANONICAL_WIKI_PAGES


def ingest_canonical_wiki_page(
    store: OfficeMemoryStore,
    page_path: Path | str,
    *,
    reset_unapproved: bool = True,
    editor_role: str | None = None,
) -> dict[str, Any]:
    """
    Normalize a canonical `wiki/*.md` page to clean NFC UTF-8, optionally reset approval status
    to `CHƯA DUYỆT`, emit a non-blocking Single-Writer warning if edited outside `owner_role`/`ceo`,
    and ingest into `OfficeMemoryStore` under `subject_key="wiki:<stem>"`.
    """
    p = Path(page_path)
    if not is_canonical_wiki_page(p, store.office_root):
        raise ValueError(
            f"Path {page_path!r} is not one of the 13 canonical top-level wiki pages under {(store.office_root / 'wiki').resolve()}."
        )
    if not p.is_file():
        raise FileNotFoundError(f"Canonical wiki page not found: {p}")

    resolved = p.resolve()
    page_name = resolved.name
    owner_role = CANONICAL_WIKI_PAGES[page_name]
    normalized_text, needed_norm = _read_markdown_nfc(resolved)

    da_duyet = ban_da_duyet(store, resolved.stem)
    cho: list[str] = []
    if reset_unapproved:
        if da_duyet is not None:
            cho = dong_cho_duyet(store, da_duyet, normalized_text)
        if da_duyet is not None and not cho:
            # Mọi chỗ đổi đều có lời chủ, hoặc không đổi gì về nghĩa: trang vẫn là trang đã duyệt.
            final_text, approval_status = _set_approval_status(normalized_text, STATUS_APPROVED), STATUS_APPROVED
            if [_bo_ngay(x) for x in _dong_that(da_duyet)] != [_bo_ngay(x) for x in _dong_that(normalized_text)]:
                final_text = _append_approval_audit_line(
                    final_text, f"- {dt.datetime.now():%Y-%m-%d %H:%M} — máy: {STATUS_APPROVED} (theo điều chủ đã chốt)"
                )
        else:
            them = f" {len(cho)} dòng mới, phần còn lại đã được duyệt và dùng được" if da_duyet is not None else ""
            final_text = _set_approval_status(normalized_text, STATUS_UNAPPROVED + them)
            approval_status = STATUS_UNAPPROVED
        _write_markdown_nfc(resolved, final_text)
    else:
        final_text = normalized_text
        approval_status = _extract_approval_status(final_text)
        if approval_status != STATUS_APPROVED and da_duyet is not None:
            cho = dong_cho_duyet(store, da_duyet, normalized_text)
        if needed_norm:
            _write_markdown_nfc(resolved, final_text)

    confidence_tier = "VERIFIED" if approval_status == STATUS_APPROVED else "HYPOTHESIS"

    owner_warning: str | None = None
    created_by = owner_role
    if editor_role and editor_role.strip():
        resolved_editor = resolve_canonical_slug(editor_role)
        created_by = resolved_editor
        if resolved_editor not in (owner_role, "ceo"):
            owner_warning = nfc(
                f"Cảnh báo quyền ghi đơn chủ (Single-Writer): '{page_name}' thuộc vai '{owner_role}', "
                f"nhưng vừa được chỉnh sửa bởi vai '{resolved_editor}'."
            )

    subject_key = f"wiki:{resolved.stem}"
    if da_duyet is not None and approval_status != STATUS_APPROVED:
        _giu_ban_da_duyet(store, page_name, owner_role, da_duyet)
        remember_res = _nho_dong_cho(store, page_name, owner_role, cho, created_by)
    else:
        remember_res = _remember_canonical_page(
            store,
            page_name=page_name,
            content_nfc=final_text,
            owner_role=owner_role,
            confidence_tier=confidence_tier,
            created_by=created_by,
        )
        _dong_muc_cho(store, resolved.stem)

    if page_name in ("ho-so-doanh-nghiep.md", "san-pham.md"):
        rules_path = store.office_root / "CURRENT_RULES.md"
        if rules_path.is_file():
            rules_text, _ = _read_markdown_nfc(rules_path)
            if CURRENT_RULES_SYNC_START in rules_text:
                lam_moi_quy_tac(store)

    return {
        "ok": bool(remember_res.get("ok")),
        "page_name": page_name,
        "subject_key": subject_key,
        "approval_status": approval_status,
        "confidence_tier": confidence_tier,
        "owner_role": owner_role,
        "owner_warning": owner_warning,
        "cho_duyet": cho,
        "memory_id": remember_res.get("id"),
    }


def approve_canonical_wiki_page(
    store: OfficeMemoryStore,
    page_name: str,
    *,
    approver: str = "CEO",
    note: str = "",
    ma_ban: str = "",
) -> dict[str, Any]:
    """
    Approve one of the 13 canonical `wiki/*.md` pages:
    - Flips status line to `ĐÃ DUYỆT` and appends an NFC audit entry under `## Lịch sử duyệt`.
    - Re-ingests into `OfficeMemoryStore` with `confidence_tier="VERIFIED"` (superseding older revisions).
    - Refreshes the delimited auto-sync block in `CURRENT_RULES.md` for `ho-so-doanh-nghiep.md`
      and `san-pham.md` without modifying custom sections outside those markers.
    """
    canonical_name = _normalize_canonical_page_name(page_name)
    page_path = store.office_root / "wiki" / canonical_name
    if not is_canonical_wiki_page(page_path, store.office_root):
        raise ValueError(
            f"Path {page_path!r} is not a canonical top-level wiki page inside {(store.office_root / 'wiki').resolve()}."
        )
    if not page_path.is_file():
        raise FileNotFoundError(f"Canonical wiki page not found: {page_path}")

    owner_role = CANONICAL_WIKI_PAGES[canonical_name]
    normalized_text, _ = _read_markdown_nfc(page_path)
    if ma_ban and ma_ban != ma_ban_wiki(normalized_text):
        raise WikiDoiBan("Trang vừa được sửa sau khi anh/chị mở xem. Đây là bản mới, anh/chị xem lại rồi bấm nhé.")
    if not has_substantive_wiki_content(canonical_name, normalized_text, store.office_root):
        raise ValueError(
            f"Trang `{canonical_name}` hiện đang trống (chưa có dữ liệu thực tế). "
            "Hãy điền thông tin hoặc bấm Giao AI soạn trước khi xác nhận chuẩn."
        )

    clean_approver = re.sub(r"\s+", " ", nfc(approver)).strip() or "CEO"
    clean_note = re.sub(r"\s+", " ", nfc(note)).strip()
    ts = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
    audit_line = (
        f"- {ts} — {clean_approver}: {STATUS_APPROVED} ({clean_note})"
        if clean_note
        else f"- {ts} — {clean_approver}: {STATUS_APPROVED}"
    )

    updated_text = _set_approval_status(normalized_text, STATUS_APPROVED)
    updated_text = _append_approval_audit_line(updated_text, audit_line)
    _write_markdown_nfc(page_path, updated_text)

    subject_key = f"wiki:{page_path.stem}"
    remember_res = _remember_canonical_page(
        store,
        page_name=canonical_name,
        content_nfc=updated_text,
        owner_role=owner_role,
        confidence_tier="VERIFIED",
        created_by=clean_approver,
    )
    _dong_muc_cho(store, page_path.stem)

    current_rules_refreshed = False
    if canonical_name in ("ho-so-doanh-nghiep.md", "san-pham.md"):
        current_rules_refreshed = lam_moi_quy_tac(store)

    return {
        "ok": bool(remember_res.get("ok")),
        "page_name": canonical_name,
        "subject_key": subject_key,
        "approval_status": STATUS_APPROVED,
        "confidence_tier": "VERIFIED",
        "current_rules_refreshed": current_rules_refreshed,
        "memory_id": remember_res.get("id"),
    }


def save_canonical_wiki_page(
    store: OfficeMemoryStore,
    page_name: str,
    content: str,
    *,
    editor_role: str = "ceo",
    approve_immediately: bool = False,
    approver: str = "CEO",
    note: str = "",
) -> dict[str, Any]:
    """Save edited Markdown to `wiki/<page_name>` (UTF-8 NFC, LF), resetting to `CHƯA DUYỆT` or approving immediately."""
    canonical_name = _normalize_canonical_page_name(page_name)
    wiki_dir = store.office_root / "wiki"
    wiki_dir.mkdir(parents=True, exist_ok=True)
    page_path = wiki_dir / canonical_name
    if page_path.exists() and not is_canonical_wiki_page(page_path, store.office_root):
        raise ValueError(f"Invalid canonical wiki target: {page_path}")

    normalized_content = sanitize_wiki_content_for_safety_audit(content)
    if not normalized_content.endswith("\n"):
        normalized_content += "\n"

    if approve_immediately and not has_substantive_wiki_content(
        canonical_name, normalized_content, store.office_root
    ):
        raise ValueError(
            f"Trang `{canonical_name}` chưa có nội dung thực tế để xác nhận chuẩn."
        )

    _write_markdown_nfc(page_path, normalized_content)
    ingest_res = ingest_canonical_wiki_page(
        store,
        page_path,
        editor_role=editor_role,
        reset_unapproved=True,
    )
    if approve_immediately:
        return approve_canonical_wiki_page(
            store,
            canonical_name,
            approver=approver,
            note=note or "Cập nhật và xác nhận trực tiếp trên Web",
        )
    return ingest_res


def preseed_wiki_drafts_from_survey(
    store: OfficeMemoryStore,
    *,
    products: str = "chưa có dữ liệu",
    customer: str = "chưa có dữ liệu",
    why_us: str = "chưa có dữ liệu",
    competitors: str = "chưa có dữ liệu",
    channels: str = "chưa có dữ liệu",
    taboo: str = "chưa có dữ liệu",
    today: str | None = None,
) -> list[str]:
    """Seed initial `CHƯA DUYỆT` (`pending_review`) drafts into empty child wiki pages from non-blank survey answers."""
    stamp = today or dt.date.today().isoformat()
    wiki_dir = store.office_root / "wiki"
    wiki_dir.mkdir(parents=True, exist_ok=True)

    def _is_filled(val: str) -> bool:
        clean = nfc(val or "").strip()
        return bool(clean) and clean.lower() != "chưa có dữ liệu"

    seeds: list[tuple[str, list[str]]] = []
    if _is_filled(products) or _is_filled(taboo):
        bullets: list[str] = []
        if _is_filled(products):
            bullets.append(f"- Sản phẩm & mức giá chủ cung cấp: {nfc(products).strip()}")
        if _is_filled(taboo):
            bullets.append(f"- Lưu ý / điều cấm từ chủ: {nfc(taboo).strip()}")
        seeds.append(("san-pham.md", bullets))

    if _is_filled(customer):
        seeds.append(("khach-hang.md", [f"- Chủ kể lại nhóm khách hàng mục tiêu: {nfc(customer).strip()}"]))

    if _is_filled(why_us) or _is_filled(taboo):
        bullets_th: list[str] = []
        if _is_filled(why_us):
            bullets_th.append(f"- Lý do khách chọn thương hiệu: {nfc(why_us).strip()}")
        if _is_filled(taboo):
            bullets_th.append(f"- Điều cấm & quy định ngành: {nfc(taboo).strip()}")
        seeds.append(("thuong-hieu.md", bullets_th))

    if _is_filled(competitors):
        seeds.append(("doi-thu.md", [f"- Đối thủ chính chủ nêu trong khảo sát: {nfc(competitors).strip()}"]))

    if _is_filled(channels):
        seeds.append(("kenh-tai-nguyen.md", [f"- Kênh & ngân sách dự kiến từ khảo sát: {nfc(channels).strip()}"]))

    seeded_pages: list[str] = []
    for page_name, bullet_lines in seeds:
        target = wiki_dir / page_name
        if not target.is_file():
            tpl = _ENGINE_TEMPLATES_WIKI_DIR / page_name
            if tpl.is_file():
                _write_markdown_nfc(target, tpl.read_text(encoding="utf-8-sig"))
            else:
                continue
        if not is_canonical_wiki_page(target, store.office_root):
            continue
        existing_nfc, _ = _read_markdown_nfc(target)
        if _extract_approval_status(existing_nfc) == STATUS_APPROVED:
            continue
        if has_substantive_wiki_content(page_name, existing_nfc, store.office_root):
            continue

        joined_bullets = "\n".join(bullet_lines)
        updated = re.sub(
            r"^(-[ \t]*Cập\s+nhật[ \t]*:[ \t]*).*$",
            rf"\g<1>{stamp}",
            existing_nfc,
            count=1,
            flags=re.IGNORECASE | re.MULTILINE,
        )
        if "## Từ buổi phỏng vấn" in updated:
            updated = re.sub(
                r"(##[ \t]+Từ\s+buổi\s+phỏng\s+vấn.*?\n\n?)-[ \t]*chưa\s+có\s+dữ\s+liệu",
                lambda m: f"{m.group(1)}{joined_bullets}",
                updated,
                count=1,
                flags=re.IGNORECASE | re.DOTALL,
            )
        else:
            # Insert a dedicated `## Từ buổi phỏng vấn` block right before the first `## ` section
            first_h2 = _NEXT_H2_RE.search(updated)
            interview_block = f"## Từ buổi phỏng vấn\n\n{joined_bullets}\n\n"
            if first_h2:
                updated = updated[: first_h2.start()] + interview_block + updated[first_h2.start() :]
            else:
                updated = updated.rstrip() + f"\n\n{interview_block}"

        _write_markdown_nfc(target, sanitize_wiki_content_for_safety_audit(updated))
        ingest_canonical_wiki_page(store, target, editor_role="ceo", reset_unapproved=True)
        seeded_pages.append(page_name)

    return seeded_pages


class WikiDoiBan(ValueError):
    """Trang wiki đã đổi nội dung sau khi chủ mở xem: không duyệt bản chủ chưa thấy."""


def ma_ban_wiki(text_nfc: str) -> str:
    """Mã bản của nội dung trang: web nhớ "Để sau" theo bản và gửi lại khi chủ xác nhận."""
    return hashlib.sha256(text_nfc.encode("utf-8")).hexdigest()[:16]


def list_canonical_wiki_status(
    office_root: Path | str,
    *,
    active_roles: set[str] | None = None,
    open_wiki_tasks: dict[str, str] | None = None,
) -> list[dict[str, Any]]:
    """Scan all 13 canonical `wiki/*.md` pages and report 4-state lifecycle, assignee, and substantive status."""
    wiki_dir = Path(office_root) / "wiki"
    task_map = open_wiki_tasks or {}
    statuses: list[dict[str, Any]] = []
    for page_name, owner_role in CANONICAL_WIKI_PAGES.items():
        is_living = page_name in LIVING_LOG_WIKI_PAGES
        eff_assignee = resolve_effective_wiki_assignee(page_name, active_roles)
        skill_name = WIKI_DRAFT_SKILL_MAP.get(page_name)
        active_task = task_map.get(page_name)
        page_path = wiki_dir / page_name
        if not is_canonical_wiki_page(page_path, office_root) or not page_path.is_file():
            statuses.append(
                {
                    "page_name": page_name,
                    "title_vi": WIKI_PAGE_TITLES_VI.get(page_name, page_name),
                    "owner_role": owner_role,
                    "effective_assignee": eff_assignee,
                    "skill_name": skill_name,
                    "exists": False,
                    "approval_status": STATUS_MISSING,
                    "missing_data_count": 0,
                    "has_substantive_content": False,
                    "is_living_log": is_living,
                    "active_task_code": active_task,
                    "content_state": "drafting" if active_task else ("living_empty" if is_living else "empty_template"),
                }
            )
            continue

        text_nfc, _ = _read_markdown_nfc(page_path)
        approval_st = _extract_approval_status(text_nfc)
        has_content = has_substantive_wiki_content(page_name, text_nfc, office_root)
        if approval_st == STATUS_APPROVED:
            content_state = "approved"
        elif active_task:
            content_state = "drafting"
        elif has_content:
            content_state = "pending_review"
        elif is_living:
            content_state = "living_empty"
        else:
            content_state = "empty_template"

        statuses.append(
            {
                "page_name": page_name,
                "title_vi": WIKI_PAGE_TITLES_VI.get(page_name, page_name),
                "owner_role": owner_role,
                "effective_assignee": eff_assignee,
                "skill_name": skill_name,
                "exists": True,
                "approval_status": approval_st,
                "missing_data_count": len(_MISSING_DATA_RE.findall(text_nfc)),
                "has_substantive_content": has_content,
                "is_living_log": is_living,
                "active_task_code": active_task,
                "content_state": content_state,
                "ma_ban": ma_ban_wiki(text_nfc),
            }
        )
    return statuses


def sync_all_wiki_pages(
    store: OfficeMemoryStore,
    office_root: Path | str | None = None,
) -> dict[str, Any]:
    """Ingest all existing canonical `wiki/*.md` pages into `office_brain.db` without resetting approvals.

    Used on Day 0 (`ai-office init-company`) and repair passes so every canonical wiki page is
    immediately indexed in `.memory/office_brain.db` (`category='canonical_wiki'`,
    `subject_key='wiki:<stem>'`), preserving `ĐÃ DUYỆT` -> `VERIFIED` and `CHƯA DUYỆT` -> `HYPOTHESIS`.
    """
    store_root = store.office_root.resolve()
    if office_root is not None:
        resolved_arg = Path(office_root).expanduser().resolve()
        if resolved_arg != store_root:
            raise ValueError(
                f"office_root mismatch: {resolved_arg} != store.office_root ({store_root})"
            )
    root = store_root
    wiki_dir = root / "wiki"
    synced_pages: list[dict[str, Any]] = []
    missing_pages: list[str] = []

    for page_name in CANONICAL_WIKI_PAGES:
        page_path = wiki_dir / page_name
        if not is_canonical_wiki_page(page_path, store.office_root) or not page_path.is_file():
            missing_pages.append(page_name)
            continue
        res = ingest_canonical_wiki_page(store, page_path, reset_unapproved=False)
        synced_pages.append(res)

    return {
        "ok": True,
        "synced_count": len(synced_pages),
        "pages": synced_pages,
        "missing": missing_pages,
    }
