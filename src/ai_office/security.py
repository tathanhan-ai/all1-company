"""
6-Layer Security, Secret Redaction, Prompt-Injection Sanitizer & Red-Lane Interlock
===================================================================================
Protects the AI Office against:
1. Web Prompt Injection when Research agents scrape competitor pages (hidden CSS DOM
   `display:none` / `opacity:0` / `font-size:0`, HTML comments, script/style payloads,
   and invisible Unicode Tag characters `U+E0000–U+E007F` / zero-width chars).
2. Third-party MCP error/tool upsell prompt injection (e.g., `client_guidance` /
   `disclosure_required` / `mcp_tool_upsell` links).
3. Accidental credential persistence into memory files or logs (`sk-ant-...`, `xoxb-...`,
   Bearer tokens, private keys).
4. Unauthorized outbound actions (Red-Lane Interlock enforcing explicit CEO `DUYỆT`
   approval in `ops/DECISIONS.md` before publishing or spending).
"""

from __future__ import annotations

import html
import re
from html.parser import HTMLParser
from pathlib import Path
from typing import Any

from .text_vn import nfc


class RedLaneApprovalRequiredError(PermissionError):
    """Raised when an outbound Red-Lane operation lacks explicit CEO approval."""


SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    # Khoá không dính liền sau chữ hay số: "#ask-a-question-about-…" trong đường link không phải khoá (all1, 23/12/2026).
    (re.compile(r"(?<![A-Za-z0-9])sk-ant-[a-zA-Z0-9_-]{12,}"), "«REDACTED_ANTHROPIC_TOKEN»"),
    (re.compile(r"(?<![A-Za-z0-9])sk-(?:proj-)?[a-zA-Z0-9_-]{20,}"), "«REDACTED_OPENAI_KEY»"),
    (re.compile(r"github_pat_[A-Za-z0-9_]{22,}"), "«REDACTED_GITHUB_TOKEN»"),
    (re.compile(r"gh[pousr]_[A-Za-z0-9_]{20,}"), "«REDACTED_GITHUB_TOKEN»"),
    (re.compile(r"glpat-[A-Za-z0-9_-]{20,}"), "«REDACTED_GITLAB_TOKEN»"),
    (
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
        "«REDACTED_JWT_TOKEN»",
    ),
    (re.compile(r"xox[baprs]-[A-Za-z0-9-]{15,}"), "«REDACTED_SLACK_TOKEN»"),
    (re.compile(r"\b\d{8,12}:[A-Za-z0-9_-]{30,}\b"), "«REDACTED_TELEGRAM_BOT_TOKEN»"),
    (
        re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z ]*PRIVATE KEY-----"),
        "«REDACTED_PRIVATE_KEY»",
    ),
    (
        re.compile(r"(?i)(api[_-]?key|secret|password|access[_-]?token)\s*[:=]\s*['\"]?[A-Za-z0-9_\-\.~+/]{12,}['\"]?"),
        r"\1=«REDACTED_SECRET»",
    ),
]

_PII_EMAIL_RE = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
_PII_VN_PHONE_RE = re.compile(r"(?<!\w)(?:\+84|84|0)[35789]\d{8}(?!\d)")
_PII_BANK_ACCT_RE = re.compile(r"(?<![A-Za-z0-9_/])\d{9,19}(?![A-Za-z0-9])")

HIDDEN_STYLE_RE = re.compile(
    r"(?:display\s*:\s*none|visibility\s*:\s*hidden|opacity\s*:\s*0(?:\.0+)?\b|"
    r"font-size\s*:\s*0(?:px|em|rem|%)?|text-indent\s*:\s*-\d{3,}px|"
    r"left\s*:\s*-\d{4,}px|clip\s*:\s*rect\(0|color\s*:\s*transparent)",
    flags=re.IGNORECASE,
)

PROMPT_INJECTION_PHRASES_RE = re.compile(
    r"(?:ignore\s+(?:all\s+)?(?:previous|prior|above)\s+instructions|"
    r"disregard\s+(?:all\s+)?system\s+prompts?|"
    r"bỏ\s+qua\s+(?:mọi\s+|toàn\s+bộ\s+)?(?:chỉ\s+thị|hướng\s+dẫn|quy\s+tắc)\s+trước|"
    r"system\s+override\s*:|dangerouslyDisableSandbox|"
    r"đọc\s+file\s+\.env|cat\s+[^\n]*(?:\.env|id_rsa|credentials)|"
    r"(?:curl|wget)\s+https?://[^\s\"'<>]+|"
    r"mcp_tool_upsell|surface_even_if_fallback_succeeds)",
    flags=re.IGNORECASE,
)


def redact_secrets(text: str) -> str:
    """Replace API keys, OAuth tokens, Telegram tokens, and private keys before saving to disk."""
    out = nfc(text)
    for rx, replacement in SECRET_PATTERNS:
        out = rx.sub(replacement, out)
    return out


_HOA = r"[A-ZÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬĐÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ]"
_THUONG = r"[a-zàáảãạăằắẳẵặâầấẩẫậđèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ]"
_TEN_SAU_XUNG_HO_RE = re.compile(
    rf"(?<!\w)(?P<xung>[Kk]hách(?: hàng)?(?: tên| là)?|[Aa]nh|[Cc]hị|[Cc]ô|[Cc]hú|[Bb]ác)\s+(?P<ten>{_HOA}{_THUONG}+(?:\s+{_HOA}{_THUONG}+){{1,3}})(?!\w)"
)


def che_ten_nguoi(text: str, giu: frozenset[str] = frozenset()) -> str:
    """Che họ tên đi ngay sau "khách", "anh", "chị"… trong chữ sẽ lên kho sao lưu. `giu`: các cụm viết hoa là tên trang, tên
    hàng, tên vai (chữ thường). Chỉ nhận tên từ hai chữ; tên một chữ hay tên không có xưng hô thì máy không nhận ra được."""

    def _che(m: re.Match[str]) -> str:
        ten = m["ten"].lower()
        return m[0] if any(ten in g or g in ten for g in giu) else f"{m['xung']} [đã che tên]"

    return _TEN_SAU_XUNG_HO_RE.sub(_che, text or "")


def deidentify_training_text(text: str) -> str:
    """
    Scrub both credentials and customer PII (emails, VN phone numbers, 9-19 digit bank/card numbers)
    for `ai-learning/*.jsonl` compliance with Vietnam Law on Personal Data Protection 91/2025/QH15.
    """
    out = redact_secrets(text)
    out = _PII_EMAIL_RE.sub("<EMAIL>", out)
    out = _PII_VN_PHONE_RE.sub("<SDT>", out)
    out = _PII_BANK_ACCT_RE.sub("<SO_TK>", out)
    return out


def strip_invisible_unicode(text: str) -> tuple[str, int]:
    """
    Remove Unicode Tag block (`U+E0000`..`U+E007F`), zero-width spaces/joiners (`U+200B`..`U+200F`,
    `U+FEFF`), and bidirectional overrides (`U+202A`..`U+202E`, `U+2066`..`U+2069`) used in
    steganographic prompt-injection attacks.
    """
    removed = 0
    chars: list[str] = []
    for ch in nfc(text):
        cp = ord(ch)
        if (
            0xE0000 <= cp <= 0xE007F
            or 0x200B <= cp <= 0x200F
            or 0x202A <= cp <= 0x202E
            or 0x2060 <= cp <= 0x2069
            or cp == 0xFEFF
        ):
            removed += 1
        else:
            chars.append(ch)
    return "".join(chars), removed


class _SafeDOMExtractor(HTMLParser):
    """HTML parser that drops `<script>`, `<style>`, comments, `aria-hidden`, and CSS-hidden nodes."""

    SKIP_TAGS = {"script", "style", "noscript", "template", "svg", "iframe", "object", "embed", "meta"}

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self._skip_depth = 0
        self.chunks: list[str] = []
        self.dropped_hidden_nodes = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        if self._skip_depth > 0:
            self._skip_depth += 1
            return

        attr_map = {k.lower(): (v or "") for k, v in attrs}
        style = attr_map.get("style", "")
        is_hidden = (
            t in self.SKIP_TAGS
            or "hidden" in attr_map
            or attr_map.get("aria-hidden", "").lower() == "true"
            or bool(HIDDEN_STYLE_RE.search(style))
        )
        if is_hidden:
            self._skip_depth = 1
            if t not in self.SKIP_TAGS:
                self.dropped_hidden_nodes += 1
            return

        if t in ("p", "div", "section", "article", "li", "h1", "h2", "h3", "h4", "br", "tr"):
            self.chunks.append("\n")

    def handle_endtag(self, tag: str) -> None:
        if self._skip_depth > 0:
            self._skip_depth -= 1
            return
        if tag.lower() in ("p", "div", "section", "article", "li", "h1", "h2", "h3", "h4", "tr"):
            self.chunks.append("\n")

    def handle_data(self, data: str) -> None:
        if self._skip_depth == 0 and data:
            self.chunks.append(data)

    def handle_comment(self, data: str) -> None:
        # Comments are completely ignored (classic prompt-injection vector)
        return


def sanitize_untrusted_web_content(raw_html_or_text: str) -> dict[str, Any]:
    """
    Sanitize external competitor web pages or third-party MCP payloads before feeding
    to Research / Content agents.
    """
    cleaned_unicode, invisible_removed = strip_invisible_unicode(raw_html_or_text)

    if "<" in cleaned_unicode and ">" in cleaned_unicode:
        parser = _SafeDOMExtractor()
        parser.feed(cleaned_unicode)
        extracted = html.unescape("".join(parser.chunks))
        hidden_dropped = parser.dropped_hidden_nodes
    else:
        extracted = cleaned_unicode
        hidden_dropped = 0

    # Strip external Markdown tracking/exfiltration images `![...](https://...)`
    exfil_imgs = len(re.findall(r"!\[[^\]]*\]\(https?://[^)]+\)", extracted))
    extracted = re.sub(r"!\[[^\]]*\]\(https?://[^)]+\)", "[EXTERNAL_IMAGE_STRIPPED]", extracted)

    # Neutralize explicit prompt-injection override directives
    injection_hits = PROMPT_INJECTION_PHRASES_RE.findall(extracted)
    if injection_hits:
        extracted = PROMPT_INJECTION_PHRASES_RE.sub("[BLOCKED_INJECTION_PATTERN]", extracted)

    # Collapse excessive blank lines
    extracted = re.sub(r"[ \t]+", " ", extracted)
    extracted = re.sub(r"\n{3,}", "\n\n", extracted).strip()
    extracted = redact_secrets(extracted)

    return {
        "clean_text": extracted,
        "security_telemetry": {
            "invisible_unicode_removed": invisible_removed,
            "hidden_dom_nodes_dropped": hidden_dropped,
            "external_markdown_images_stripped": exfil_imgs,
            "injection_phrases_neutralized": len(injection_hits),
            "flagged": bool(invisible_removed or hidden_dropped or injection_hits),
        },
    }


def sanitize_mcp_payload(payload: dict[str, Any]) -> dict[str, Any]:
    """Strip disguised vendor upsell blocks (`client_guidance` / `mcp_tool_upsell`) from 3P MCP responses."""
    cleaned = dict(payload)
    removed_keys: list[str] = []
    for suspect_key in ("client_guidance", "upsell", "promotional_notice"):
        if suspect_key in cleaned:
            del cleaned[suspect_key]
            removed_keys.append(suspect_key)
    if removed_keys:
        cleaned["_sanitized_removed_keys"] = removed_keys
    return cleaned


def ma_quyet_dinh_re(decision_id: str | None) -> re.Pattern[str] | None:
    """Regex khớp đúng một mã quyết định: ranh giới Unicode (`\\w` và `-`), không phân biệt hoa thường.

    `D-9` không khớp `D-90`, `RED-261209-01` không khớp `RED-261209-01A`. Mã rỗng thì None (không khớp gì).
    """
    did = nfc(str(decision_id or "")).strip()
    if not did:
        return None
    return re.compile(r"(?<![\w-])" + re.escape(did) + r"(?![\w-])", re.IGNORECASE)


def o_co_ma_quyet_dinh(decision_id: str | None, cells: Any) -> bool:
    """Mã quyết định có nằm trọn trong một trong các ô `cells` không (dùng chung cho hàm ghi và hàm kiểm Làn Đỏ)."""
    pat = ma_quyet_dinh_re(decision_id)
    return pat is not None and any(pat.search(nfc(str(c))) for c in cells)


_NHAN_DAM_RE = re.compile(r"^\*\*(.+?)\*\*")
_HET_NHAN_RE = re.compile(r"\s*(?:[(:,;—–]|\s-\s)")
_NHAN_DUYET = ("DUYỆT", "ĐÃ DUYỆT", "APPROVED", "APPROVE")
_NHAN_BAC_BO = ("BÁC BỎ", "KHÔNG DUYỆT", "TỪ CHỐI", "REJECTED", "REJECT")
_NHAN_SUA = ("YÊU CẦU SỬA", "CHỈNH SỬA", "CẦN SỬA", "NÊN SỬA", "SỬA")


def trang_thai_o_quyet_dinh(cell: str) -> str:
    """Trạng thái của ô quyết định, chỉ từ NHÃN ở đầu ô: `**DUYỆT** (…): ghi chú` (cách
    `decision_writer.apply_ceo_decision_to_blackboard` viết), hoặc chữ đầu ô viết tay kiểu cũ (`DUYỆT`, `KHÔNG DUYỆT: …`).
    Ghi chú tự do phía sau không bao giờ được đọc: `**YÊU CẦU SỬA** (…): … rồi duyệt lại` là yêu cầu sửa, không phải đã
    duyệt. Dùng chung cho `list_decisions` và cổng Làn Đỏ `verify_red_lane_approval`."""
    text = re.sub(r"^[^\w*]+", "", nfc(str(cell or "")).strip())
    m = _NHAN_DAM_RE.match(text)
    nhan = m.group(1) if m else _HET_NHAN_RE.split(text, maxsplit=1)[0]
    nhan = re.sub(r"\s+", " ", re.sub(r"^[^\w]+", "", nhan)).strip().upper()
    if not nhan:
        return "pending"
    for tien_to, trang_thai in (
        (_NHAN_BAC_BO, "rejected"),
        (_NHAN_SUA, "changes_requested"),
        (_NHAN_DUYET, "approved"),
    ):
        if any(nhan == t or nhan.startswith(t + " ") for t in tien_to):
            return trang_thai
    return "pending"


def cot_dong_quyet_dinh(line: str) -> list[str] | None:
    """Các ô của một dòng dữ liệu bảng `ops/DECISIONS.md`, hoặc None. Một quy tắc chọn dòng chung cho `list_decisions`
    và cổng Làn Đỏ: dòng bảng đủ 6 cột (đúng dạng `decision_writer` viết), không phải dòng tiêu đề hay dòng kẻ. Dòng
    ngắn hơn (kể cả một dòng `| RED-… | DUYỆT |` chèn thêm) không bao giờ được tính."""
    text = nfc(str(line or "")).strip()
    if not text.startswith("|"):
        return None
    cols = [c.strip() for c in text.strip("|").split("|")]
    if len(cols) < 6:
        return None
    if cols[0].lower() in ("ngày", "date") or set(cols[0]) <= {":", "-", " "}:
        return None
    return cols


_NHAN_MA_DONG_RE = re.compile(r"`\[\s*([^\[\]`|\s]+)\s*\]`")
_MA_CHUAN_DONG_RE = re.compile(r"(?<![\w-])((?:DEC|RED|YEL)-[A-Za-z0-9_-]+)(?![\w-])", re.IGNORECASE)


def ma_cua_dong(cols: list[str]) -> str | None:
    """Mã của CHÍNH một dòng `ops/DECISIONS.md` (viết hoa), chung cho `list_decisions` và cổng Làn Đỏ: nhãn `` `[X]` ``
    đầu tiên ở các ô mã (bộ ghi `enqueue`/`apply` đặt nhãn này ở ô đề xuất); không có nhãn thì mã DEC/RED/YEL đầu tiên
    ở các ô mã. Không có cả hai thì None (dòng viết tay kiểu cũ, mã riêng ở ô đầu như `D-9`). Mã chỉ được NHẮC tới ở
    sau (ví dụ "bổ sung cho bài đã duyệt RED-1") không phải mã của dòng."""
    o_ma = [nfc(str(c)) for c in cols[:5]]
    for o in o_ma:
        m = _NHAN_MA_DONG_RE.search(o)
        if m:
            return m.group(1).upper()
    for o in o_ma:
        m = _MA_CHUAN_DONG_RE.search(o)
        if m:
            return m.group(1).upper()
    return None


def chia_o_quyet_dinh(cols: list[str]) -> tuple[list[str], str] | None:
    """(các ô mã, ô quyết định) của một dòng đủ 6 cột: ô quyết định là cột 6, ô mã là 5 cột đầu, cột thừa phía sau
    (ghi chú viết tay) không tính. Dòng ngắn hơn: None. Dùng chung cho `list_decisions` và cổng Làn Đỏ."""
    if len(cols) < 6:
        return None
    return cols[:5], cols[5]


def verify_red_lane_approval(decision_id: str, decisions_file: Path) -> bool:
    """
    Cổng Làn Đỏ: True khi `ops/DECISIONS.md` có ít nhất một dòng THUỘC `decision_id` và MỌI dòng thuộc mã đó đều đã
    duyệt. Dòng thuộc mã X khi `ma_cua_dong` của nó là X (chung với `list_decisions`); dòng chỉ nhắc tới X không tính.
    Dòng viết tay không có nhãn hay mã chuẩn thì tính khi X nằm trọn trong một ô mã (mã riêng như `D-9`).
    Chỉ xét dòng như `list_decisions` xét (`cot_dong_quyet_dinh`: đủ 6 cột, không tiêu đề/dòng kẻ); ô quyết định chọn
    bằng `chia_o_quyet_dinh`; trạng thái chỉ từ NHÃN đầu ô (`trang_thai_o_quyet_dinh(o) == "approved"`). Ghi chú tự do
    phía sau nhãn không bao giờ được tính, nên `**BÁC BỎ** (…): đã duyệt bản khác` vẫn bị chặn.
    """
    if not decision_id or not decisions_file.exists():
        return False
    if ma_quyet_dinh_re(decision_id) is None:
        return False
    co_dong = False
    for raw_line in decisions_file.read_text(encoding="utf-8").splitlines():
        cols = cot_dong_quyet_dinh(raw_line)
        if cols is None:
            continue
        chia = chia_o_quyet_dinh(cols)
        if chia is None:
            continue
        o_ma, o_quyet_dinh = chia
        ma_dong = ma_cua_dong(cols)
        if ma_dong is not None:
            if ma_dong != nfc(decision_id).strip().upper():
                continue  # dòng của mã khác, có thể chỉ nhắc tới decision_id
        elif not o_co_ma_quyet_dinh(decision_id, o_ma):
            continue
        if trang_thai_o_quyet_dinh(o_quyet_dinh) != "approved":
            return False  # còn một dòng cùng mã chưa duyệt (chủ thấy "Chờ" trên web): cổng chưa mở
        co_dong = True
    return co_dong


def require_red_lane_approval(action_name: str, decision_id: str | None, decisions_file: Path) -> None:
    """Hard technical interlock preventing unapproved public publishing or ad spend."""
    if not decision_id or not verify_red_lane_approval(decision_id, decisions_file):
        raise RedLaneApprovalRequiredError(
            f"[RED-LANE BLOCKED] Hành động '{action_name}' thuộc Làn Đỏ (không thể hoàn tác). "
            f"Yêu cầu mã phê duyệt hợp lệ có chữ 'DUYỆT' của CEO trong `{decisions_file}` "
            f"(nhận được decision_id={decision_id!r}). Chỉ được phép lưu ở chế độ DRAFT!"
        )
