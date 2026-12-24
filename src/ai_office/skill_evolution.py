# python 3.12 / src/ai_office/skill_evolution.py / sqlite3 + governed 2-tier company skill overlay engine
"""
Governed 2-Tier Company Skill Overlay & Evolution Engine (`ai_office.skill_evolution`)
======================================================================================
Keeps bundled starter `.claude/skills/<slug>/SKILL.md` files 100% SHA-256 identical to
`luu-tru/khuon-goc/` while evolving per-company operational standards into bounded
`.claude/skills/<slug>/rieng-cong-ty.md` files (`<= 2,500` UTF-8 bytes) gated by
Red-Lane `modify_rules_agents_skills` owner approval, `SkillOpt` rejected-proposal
suppression, PII-redacted Golden Examples, and 1-click immutable ledger rollback.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from typing import Any

from .bridges.decision_writer import apply_ceo_decision_to_blackboard, enqueue_decision_request
from .security import SECRET_PATTERNS, redact_secrets
from .text_vn import fold_vn, nfc
from .thay_tep import thay_tep

MAX_OVERLAY_BYTES = 2500
MAX_WORKFLOW_NOTES = 3
MAX_EXTRA_CHECKS = 3
MAX_GOLDEN_EXAMPLES = 2
MAX_BULLET_CHARS = 220

VALID_SKILL_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
RESERVED_SKILL_SLUGS: frozenset[str] = frozenset({"proposals"})

_VN_MOBILE_RE = re.compile(r"(?<!\d)(0[35789]\d{8})(?!\d)")
_EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-])[A-Za-z0-9._%+-]*@([A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")

# Seasonal price / promo / campaign date detector (blocks ephemeral facts from entering skills)
_CONCRETE_PRICE_OR_PCT_RE = re.compile(
    r"(?i)(?<!\w)\d[\d.,]*\s*(?:k|nghìn|ngàn|tr|triệu|đ|vnđ|vnd|%)(?!\w)"
)
_PROMO_CODE_OR_THRESHOLD_RE = re.compile(
    r"(?i)\b(?:mã\s+giảm|voucher\s+[a-z0-9]+|freeship\s+đơn\s+từ|mua\s+\d+\s+tặng\s+\d+)\b"
)
_CAMPAIGN_DATE_RANGE_RE = re.compile(
    r"(?i)\b(?:từ\s+ngày\s+|từ\s+)?\d{1,2}/\d{1,2}(?:/\d{2,4})?\s*(?:đến|tới|-)\s*\d{1,2}/\d{1,2}(?:/\d{2,4})?\b"
)

VALID_AXIS_LABELS: tuple[str, ...] = (
    "Đúng đề",
    "Đúng dữ kiện",
    "Đúng thương hiệu",
    "Dùng được ngay",
    "Đúng quyền hạn",
)

_ONBOARDING_STATUS_LABELS: dict[str, str] = {
    "pending": "CHƯA LÀM",
    "in_progress": "ĐANG LÀM",
    "done": "XONG",
}


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def _today_iso() -> str:
    return dt.date.today().isoformat()


def _stamp_compact() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")


def validate_skill_slug(raw_slug: str) -> str:
    clean = nfc(str(raw_slug or "")).strip()
    if not clean or clean in RESERVED_SKILL_SLUGS or not VALID_SKILL_SLUG_RE.fullmatch(clean):
        raise ValueError(f"Invalid skill slug: {raw_slug!r}")
    return clean


def _assert_contained(path: Path, root: Path) -> Path:
    resolved = path.resolve()
    resolved_root = root.resolve()
    if not resolved.is_relative_to(resolved_root):
        raise ValueError(f"Path {resolved} escapes workspace root {resolved_root}")
    return resolved


def _write_text_nfc(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    normalized = nfc(text.replace("\r\n", "\n").replace("\r", "\n"))
    if not normalized.endswith("\n"):
        normalized += "\n"
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    try:
        tmp.write_bytes(normalized.encode("utf-8"))
        thay_tep(tmp, path)
    except Exception:
        try:
            tmp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def redact_company_pii(text: str) -> str:
    """Mask secrets, Vietnamese mobile phone numbers, and email addresses before writing to overlays."""
    cleaned = redact_secrets(nfc(str(text or "")).replace("\r\n", "\n").replace("\r", "\n"))
    cleaned = _VN_MOBILE_RE.sub(lambda m: f"{m.group(1)[:3]}***{m.group(1)[-2:]}", cleaned)
    cleaned = _EMAIL_RE.sub(lambda m: f"{m.group(1)}***@{m.group(2)}", cleaned)
    return cleaned


def ensure_skill_evolution_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS skill_overlay_proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            proposal_code TEXT NOT NULL UNIQUE,
            skill_slug TEXT NOT NULL,
            agent_slug TEXT NOT NULL DEFAULT '',
            trigger_source TEXT NOT NULL,
            root_cause_type TEXT NOT NULL,
            target_section TEXT NOT NULL,
            axis_label TEXT NOT NULL DEFAULT 'Đúng đề',
            summary_title TEXT NOT NULL,
            proposed_bullet TEXT NOT NULL,
            reason_evidence TEXT NOT NULL DEFAULT '',
            source_task_codes_json TEXT NOT NULL DEFAULT '[]',
            before_markdown TEXT NOT NULL DEFAULT '',
            after_markdown TEXT NOT NULL DEFAULT '',
            occurrences INTEGER NOT NULL DEFAULT 1,
            proposal_hash TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'staged',
            decision_id TEXT,
            actor_name TEXT,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_skill_proposals_slug_status
            ON skill_overlay_proposals (skill_slug, status);

        CREATE TABLE IF NOT EXISTS skill_golden_examples (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_slug TEXT NOT NULL,
            agent_slug TEXT NOT NULL DEFAULT '',
            task_code TEXT NOT NULL UNIQUE,
            total_score INTEGER NOT NULL,
            excerpt_markdown TEXT NOT NULL,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_skill_golden_slug
            ON skill_golden_examples (skill_slug, total_score DESC, id DESC);

        CREATE TABLE IF NOT EXISTS skill_mutation_ledger (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            skill_slug TEXT NOT NULL,
            version_no INTEGER NOT NULL,
            action_type TEXT NOT NULL,
            proposal_code TEXT,
            actor_name TEXT NOT NULL,
            summary_note TEXT NOT NULL,
            before_content TEXT NOT NULL,
            after_content TEXT NOT NULL,
            archive_rel_path TEXT,
            reverted INTEGER NOT NULL DEFAULT 0,
            created_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_skill_ledger_slug
            ON skill_mutation_ledger (skill_slug, id DESC);

        CREATE TABLE IF NOT EXISTS skill_rejected_hashes (
            proposal_hash TEXT PRIMARY KEY,
            skill_slug TEXT NOT NULL,
            rejected_bullet TEXT NOT NULL,
            actor_name TEXT NOT NULL,
            reason_note TEXT NOT NULL DEFAULT '',
            created_at TEXT NOT NULL
        );
        """
    )

    skill_trust_exists = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'skill_trust_levels'"
    ).fetchone()
    if skill_trust_exists is not None:
        existing_cols = {
            str(r[1]) for r in conn.execute("PRAGMA table_info(skill_trust_levels)").fetchall()
        }
        if "canary_target_level" not in existing_cols:
            conn.execute("ALTER TABLE skill_trust_levels ADD COLUMN canary_target_level INTEGER")
        if "canary_remaining" not in existing_cols:
            conn.execute(
                "ALTER TABLE skill_trust_levels ADD COLUMN canary_remaining INTEGER NOT NULL DEFAULT 0"
            )
    conn.commit()


def lint_skill_overlay_bullet(bullet_text: str) -> dict[str, Any]:
    """
    4-Way Attribution & Hygiene Gate:
    - Blocks API keys / credentials (`blocked_secret`).
    - Redirects concrete prices, discount %, promo thresholds, or campaign date ranges
      to `wiki/san-pham.md` (`wiki_fact_redirect`) while allowing procedural source-check rules.
    """
    clean = nfc(str(bullet_text or "")).strip()
    if not clean:
        return {
            "ok": False,
            "route": "empty_rejected",
            "suggested_wiki_page": None,
            "reason": "Nội dung quy tắc tinh chỉnh không được để trống.",
        }

    for rx, _ in SECRET_PATTERNS:
        if rx.search(clean):
            return {
                "ok": False,
                "route": "blocked_secret",
                "suggested_wiki_page": None,
                "reason": "Phát hiện chuỗi khóa bí mật/token trong nội dung đề xuất; hệ thống đã chặn tự động.",
            }

    has_price_or_pct = bool(_CONCRETE_PRICE_OR_PCT_RE.search(clean))
    has_promo_threshold = bool(_PROMO_CODE_OR_THRESHOLD_RE.search(clean))
    has_date_range = bool(_CAMPAIGN_DATE_RANGE_RE.search(clean))

    if has_price_or_pct or has_promo_threshold or has_date_range:
        folded = fold_vn(clean)
        target_wiki = (
            "wiki/ho-so-doanh-nghiep.md"
            if any(k in folded for k in ("hotline", "dia chi", "chi nhanh", "gio mo cua"))
            else "wiki/san-pham.md"
        )
        return {
            "ok": False,
            "route": "wiki_fact_redirect",
            "suggested_wiki_page": target_wiki,
            "reason": (
                f"Giá bán, mức giảm giá hoặc thời hạn khuyến mãi là dữ kiện theo đợt — vui lòng cập nhật tại "
                f"`{target_wiki}` thay vì đưa cứng vào quy trình kỹ năng."
            ),
        }

    return {
        "ok": True,
        "route": "overlay_ok",
        "suggested_wiki_page": None,
        "reason": "Hợp lệ cho chuẩn riêng công ty (`rieng-cong-ty.md`).",
    }


def _trim_unicode_chars(text: str, max_chars: int) -> str:
    clean = " ".join(redact_company_pii(text).split()).strip()
    if len(clean) <= max_chars:
        return clean
    return clean[: max(12, max_chars - 1)].rstrip() + "…"


def parse_overlay_markdown(markdown_text: str) -> dict[str, list[str]]:
    """Extract existing `workflow_notes` and `extra_checks` bullets from `rieng-cong-ty.md`."""
    notes: list[str] = []
    checks: list[str] = []
    if not markdown_text or not markdown_text.strip():
        return {"workflow_notes": notes, "extra_checks": checks}

    section: str | None = None
    for raw_line in nfc(markdown_text).replace("\r\n", "\n").splitlines():
        line = raw_line.strip()
        if line.startswith("## 1."):
            section = "workflow_notes"
            continue
        if line.startswith("## 2."):
            section = "extra_checks"
            continue
        if line.startswith("## 3."):
            section = "golden"
            continue
        if line.startswith("- ") and section in ("workflow_notes", "extra_checks"):
            item = line[2:].strip()
            if item and item != "Chưa có lưu ý bổ sung." and item != "Chưa có tiêu chí kiểm bổ sung.":
                if section == "workflow_notes":
                    notes.append(item)
                else:
                    checks.append(item)
    return {"workflow_notes": notes, "extra_checks": checks}


# Lời chủ dặn trực tiếp (`lenh_chu`): giữ nguyên chữ, đứng đầu tệp, và còn nguyên khi các mục 1-3 được máy viết lại.
DAU_CHU_DAN = "## 0. Chủ dặn trực tiếp (làm đúng, không tự bỏ)"
MAX_CHU_DAN_BYTES = 1_000
_CHU_DAN_RE = re.compile(r"^## 0\.[^\n]*\n(.*?)(?=^## |\Z)", re.MULTILINE | re.DOTALL)


def phan_chu_dan(markdown_text: str) -> list[str]:
    m = _CHU_DAN_RE.search(nfc(markdown_text or "").replace("\r\n", "\n"))
    return [d.strip()[2:].strip() for d in m.group(1).splitlines() if d.strip().startswith("- ")] if m else []


def _khoi_chu_dan(chu_dan: list[str]) -> str:
    return DAU_CHU_DAN + "\n" + "\n".join(f"- {d}" for d in chu_dan) + "\n\n" if chu_dan else ""


def them_chu_dan(conn: sqlite3.Connection, skill_slug: str, hien_tai: str, dong: list[str]) -> str:
    """Bản mới của `rieng-cong-ty.md` khi chủ dặn thêm `dong`. Quá dài thì `ValueError` với câu tiếng Việt."""
    chu_dan = phan_chu_dan(hien_tai)
    chu_dan += [d for d in dict.fromkeys(nfc(x).strip() for x in dong) if d and d not in chu_dan]
    khoi = _khoi_chu_dan(chu_dan)
    if len(khoi.encode("utf-8")) > MAX_CHU_DAN_BYTES:
        raise ValueError(f"Phần chủ dặn của skill này sẽ quá {MAX_CHU_DAN_BYTES} byte. Rút gọn các dòng cũ bằng sua_tep (tim, thay) trước.")
    if hien_tai.strip() and "## 1." not in hien_tai:  # tệp công ty tự viết theo dạng khác: chỉ thêm khối này ở cuối
        moi = _CHU_DAN_RE.sub("", hien_tai).rstrip() + "\n\n" + khoi
        if len(moi.encode("utf-8")) > MAX_OVERLAY_BYTES:
            raise ValueError(f"Tệp sẽ quá {MAX_OVERLAY_BYTES} byte. Rút gọn phần cũ bằng sua_tep (tim, thay) trước.")
        return moi
    cu = parse_overlay_markdown(hien_tai)
    return render_overlay_markdown(
        skill_slug, workflow_notes=cu["workflow_notes"], extra_checks=cu["extra_checks"],
        golden_examples=_load_golden_examples_for_skill(conn, skill_slug), chu_dan=chu_dan,
    )


def _build_overlay_text(
    skill_slug: str,
    *,
    notes: list[str],
    checks: list[str],
    examples: list[dict[str, Any]],
    bullet_char_cap: int,
    excerpt_char_cap: int,
) -> str:
    lines: list[str] = [
        f"# Chuẩn riêng công ty — `{skill_slug}`",
        "",
        "> Lớp phủ vận hành riêng của doanh nghiệp (tự động bảo toàn khi nâng cấp Engine). Nhân sự AI bắt buộc áp dụng ưu tiên các quy tắc và tiêu chí kiểm dưới đây cùng với `SKILL.md` gốc.",
        "",
        "## 1. Lưu ý bước làm riêng (tối đa 3 mục)",
    ]
    if notes:
        for item in notes:
            lines.append(f"- {_trim_unicode_chars(item, bullet_char_cap)}")
    else:
        lines.append("- Chưa có lưu ý bổ sung.")

    lines.extend(["", "## 2. Tiêu chí kiểm bổ sung khi tự chấm & chấm chéo (tối đa 3 mục)"])
    if checks:
        for item in checks:
            lines.append(f"- {_trim_unicode_chars(item, bullet_char_cap)}")
    else:
        lines.append("- Chưa có tiêu chí kiểm bổ sung.")

    if examples and excerpt_char_cap > 0:
        lines.extend(["", "## 3. Ví dụ Vàng thực tế của công ty (tối đa 2 mẫu đạt >= 9/10)"])
        for idx, ex in enumerate(examples, start=1):
            t_code = _trim_unicode_chars(str(ex.get("task_code") or f"mau-{idx}"), 32)
            score = int(ex.get("total_score") or 9)
            excerpt = _trim_unicode_chars(str(ex.get("excerpt_markdown") or ""), excerpt_char_cap)
            if excerpt:
                lines.append(f"### Mẫu #{idx} — Phiếu `{t_code}` ({score}/10)")
                lines.append(f"> {excerpt}")

    lines.append("")
    return nfc("\n".join(lines))


def render_overlay_markdown(
    skill_slug: str,
    *,
    workflow_notes: list[str],
    extra_checks: list[str],
    golden_examples: list[dict[str, Any]],
    chu_dan: list[str] | None = None,
) -> str:
    """
    Render bounded 3-section `rieng-cong-ty.md` guaranteed `<= 2,500` UTF-8 bytes in Unicode NFC + LF.
    Keeps at most the latest 3 `workflow_notes`, latest 3 `extra_checks`, and top 2 `golden_examples`.
    """
    clean_slug = validate_skill_slug(skill_slug)
    khoi = _khoi_chu_dan(chu_dan or [])
    tran = MAX_OVERLAY_BYTES - len(khoi.encode("utf-8"))

    dedup_notes: list[str] = []
    for n in workflow_notes:
        c = nfc(str(n or "")).strip()
        if c and c not in dedup_notes:
            dedup_notes.append(c)
    kept_notes = dedup_notes[-MAX_WORKFLOW_NOTES:]

    dedup_checks: list[str] = []
    for ch in extra_checks:
        c = nfc(str(ch or "")).strip()
        if c and c not in dedup_checks:
            dedup_checks.append(c)
    kept_checks = dedup_checks[-MAX_EXTRA_CHECKS:]

    sorted_examples = sorted(
        [ex for ex in golden_examples if str(ex.get("excerpt_markdown") or "").strip()],
        key=lambda x: (int(x.get("total_score") or 0), str(x.get("task_code") or "")),
        reverse=True,
    )[:MAX_GOLDEN_EXAMPLES]

    # Progressive Unicode-safe budget fitting to guarantee <= 2,500 UTF-8 bytes
    budget_steps = (
        (MAX_BULLET_CHARS, 360),
        (MAX_BULLET_CHARS, 240),
        (180, 150),
        (140, 90),
        (110, 0),
    )
    for bullet_cap, excerpt_cap in budget_steps:
        candidate = _build_overlay_text(
            clean_slug,
            notes=kept_notes,
            checks=kept_checks,
            examples=sorted_examples,
            bullet_char_cap=bullet_cap,
            excerpt_char_cap=excerpt_cap,
        )
        if len(candidate.encode("utf-8")) <= tran:
            return candidate.replace("## 1.", khoi + "## 1.", 1)

    return _build_overlay_text(
        clean_slug,
        notes=kept_notes[:2],
        checks=kept_checks[:2],
        examples=[],
        bullet_char_cap=90,
        excerpt_char_cap=0,
    ).replace("## 1.", khoi + "## 1.", 1)


def _compute_proposal_hash(skill_slug: str, target_section: str, raw_bullet: str) -> str:
    # Strip leading `[YYYY-MM-DD]` or `[Trục]` prefix so semantic duplicates share the same hash
    core = re.sub(r"^\[[^\]]+\]\s*", "", nfc(raw_bullet).strip())
    basis = f"{skill_slug}:{target_section}:{fold_vn(core)}"
    return hashlib.sha256(basis.encode("utf-8")).hexdigest()[:16]


def _format_section_bullet(target_section: str, axis_label: str, raw_bullet: str) -> str:
    clean = re.sub(r"^[-*•]\s*", "", nfc(raw_bullet).strip())
    if clean.startswith("["):
        return clean
    if target_section == "workflow_notes":
        return f"[{_today_iso()}] {clean}"
    safe_axis = axis_label if axis_label in VALID_AXIS_LABELS else "Đúng đề"
    return f"[{safe_axis}] {clean}"


def _load_golden_examples_for_skill(conn: sqlite3.Connection, skill_slug: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT task_code, total_score, excerpt_markdown, agent_slug, created_at
          FROM skill_golden_examples
         WHERE skill_slug = ?
         ORDER BY total_score DESC, id DESC
         LIMIT ?
        """,
        (skill_slug, MAX_GOLDEN_EXAMPLES),
    ).fetchall()
    return [dict(r) for r in rows]


def _read_current_overlay(office_root: Path, skill_slug: str) -> str:
    overlay_path = _assert_contained(
        office_root / ".claude" / "skills" / skill_slug / "rieng-cong-ty.md",
        office_root,
    )
    if not overlay_path.is_file():
        return ""
    return nfc(overlay_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n"))


def _preview_after_overlay(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    skill_slug: str,
    target_section: str,
    formatted_bullet: str,
) -> tuple[str, str]:
    before_md = _read_current_overlay(office_root, skill_slug)
    parsed = parse_overlay_markdown(before_md)
    notes = list(parsed["workflow_notes"])
    checks = list(parsed["extra_checks"])
    if target_section == "workflow_notes":
        notes.append(formatted_bullet)
    else:
        checks.append(formatted_bullet)
    examples = _load_golden_examples_for_skill(conn, skill_slug)
    after_md = render_overlay_markdown(
        skill_slug,
        workflow_notes=notes,
        extra_checks=checks,
        golden_examples=examples,
        chu_dan=phan_chu_dan(before_md),
    )
    return before_md, after_md


def _next_proposal_code(conn: sqlite3.Connection) -> str:
    nxt = int(conn.execute("SELECT COALESCE(MAX(id), 0) + 1 FROM skill_overlay_proposals").fetchone()[0])
    ymd = dt.date.today().strftime("%y%m%d")
    return f"SKP-{ymd}-{nxt:03d}"


def classify_and_stage_skill_feedback(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    skill_slug: str,
    proposed_bullet: str,
    trigger_source: str,
    target_section: str = "extra_checks",
    axis_label: str = "Đúng đề",
    agent_slug: str = "",
    task_code: str = "",
    reason_evidence: str = "",
    is_memory_db: bool = False,
) -> dict[str, Any]:
    ensure_skill_evolution_schema(conn)
    clean_slug = validate_skill_slug(skill_slug)
    sec = "workflow_notes" if target_section == "workflow_notes" else "extra_checks"
    src = nfc(trigger_source).strip() or "repeated_peer_fix"

    lint = lint_skill_overlay_bullet(proposed_bullet)
    if not lint["ok"]:
        return {
            "ok": False,
            "route": lint["route"],
            "status": lint["route"],
            "skill_slug": clean_slug,
            "suggested_wiki_page": lint["suggested_wiki_page"],
            "message": lint["reason"],
        }

    p_hash = _compute_proposal_hash(clean_slug, sec, proposed_bullet)

    if src != "owner_manual":
        rejected = conn.execute(
            "SELECT * FROM skill_rejected_hashes WHERE proposal_hash = ?",
            (p_hash,),
        ).fetchone()
        if rejected is not None:
            return {
                "ok": True,
                "route": "suppressed_rejected",
                "status": "suppressed_rejected",
                "skill_slug": clean_slug,
                "proposal_hash": p_hash,
                "message": "Đề xuất tương tự từng được Chủ doanh nghiệp bỏ qua nên hệ thống không nhắc lặp lại.",
            }

    weight = 2 if src in {"gold_disagreement", "incident_breaker", "owner_manual", "coaching_rule", "loi_lap"} else 1
    formatted_bullet = _format_section_bullet(sec, axis_label, proposed_bullet)
    root_cause = "workflow_step" if sec == "workflow_notes" else "checklist_gap"
    now = _now_iso()
    clean_task = nfc(task_code).strip()
    clean_reason = redact_company_pii(reason_evidence or "Tổng hợp từ kết quả vận hành thực tế")

    existing = conn.execute(
        """
        SELECT * FROM skill_overlay_proposals
         WHERE proposal_hash = ? AND status IN ('staged', 'pending')
         ORDER BY id DESC LIMIT 1
        """,
        (p_hash,),
    ).fetchone()

    if existing is not None:
        new_occ = int(existing["occurrences"]) + weight
        try:
            codes = json.loads(str(existing["source_task_codes_json"] or "[]"))
        except ValueError:
            codes = []
        if clean_task and clean_task not in codes:
            codes.append(clean_task)
        new_status = "pending" if new_occ >= 2 else "staged"
        before_md, after_md = _preview_after_overlay(
            conn,
            office_root,
            skill_slug=clean_slug,
            target_section=sec,
            formatted_bullet=formatted_bullet,
        )
        decision_id = existing["decision_id"]
        if new_status == "pending" and not decision_id:
            decision_id = f"RED-SKILL-{int(existing['id']):03d}"
            if not is_memory_db:
                enqueue_decision_request(
                    office_root / "ops" / "DECISIONS.md",
                    decision_id=decision_id,
                    department=nfc(agent_slug).strip().lower() or "ceo",
                    proposal=(
                        f"Tinh chỉnh kỹ năng `{clean_slug}` (rieng-cong-ty.md): "
                        f"{_trim_unicode_chars(formatted_bullet, 140)}"
                    ),
                    lane="Làn Đỏ",
                )

        conn.execute(
            """
            UPDATE skill_overlay_proposals
               SET occurrences = ?,
                   status = ?,
                   reason_evidence = ?,
                   source_task_codes_json = ?,
                   before_markdown = ?,
                   after_markdown = ?,
                   decision_id = ?,
                   updated_at = ?
             WHERE id = ?
            """,
            (
                new_occ,
                new_status,
                clean_reason,
                json.dumps(codes, ensure_ascii=False),
                before_md,
                after_md,
                decision_id,
                now,
                int(existing["id"]),
            ),
        )
        conn.commit()
        return {
            "ok": True,
            "route": "proposal_pending" if new_status == "pending" else "proposal_staged",
            "status": new_status,
            "proposal_code": str(existing["proposal_code"]),
            "decision_id": decision_id,
            "skill_slug": clean_slug,
            "occurrences": new_occ,
            "before_markdown": before_md,
            "after_markdown": after_md,
        }

    p_code = _next_proposal_code(conn)
    new_occ = weight
    new_status = "pending" if new_occ >= 2 else "staged"
    codes = [clean_task] if clean_task else []
    before_md, after_md = _preview_after_overlay(
        conn,
        office_root,
        skill_slug=clean_slug,
        target_section=sec,
        formatted_bullet=formatted_bullet,
    )
    summary_title = (
        f"Bổ sung lưu ý bước làm cho `{clean_slug}`"
        if sec == "workflow_notes"
        else f"Bổ sung tiêu chí kiểm [{axis_label}] cho `{clean_slug}`"
    )

    cur = conn.execute(
        """
        INSERT INTO skill_overlay_proposals (
            proposal_code, skill_slug, agent_slug, trigger_source, root_cause_type,
            target_section, axis_label, summary_title, proposed_bullet, reason_evidence,
            source_task_codes_json, before_markdown, after_markdown, occurrences,
            proposal_hash, status, decision_id, created_at, updated_at
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            p_code,
            clean_slug,
            nfc(agent_slug).strip(),
            src,
            root_cause,
            sec,
            axis_label if axis_label in VALID_AXIS_LABELS else "Đúng đề",
            summary_title,
            formatted_bullet,
            clean_reason,
            json.dumps(codes, ensure_ascii=False),
            before_md,
            after_md,
            new_occ,
            p_hash,
            new_status,
            None,
            now,
            now,
        ),
    )
    row_id = int(cur.lastrowid)
    decision_id: str | None = None
    if new_status == "pending":
        decision_id = f"RED-SKILL-{row_id:03d}"
        conn.execute(
            "UPDATE skill_overlay_proposals SET decision_id = ? WHERE id = ?",
            (decision_id, row_id),
        )
        if not is_memory_db:
            enqueue_decision_request(
                office_root / "ops" / "DECISIONS.md",
                decision_id=decision_id,
                department=nfc(agent_slug).strip().lower() or "ceo",
                proposal=(
                    f"Tinh chỉnh kỹ năng `{clean_slug}` (rieng-cong-ty.md): "
                    f"{_trim_unicode_chars(formatted_bullet, 140)}"
                ),
                lane="Làn Đỏ",
            )
    conn.commit()
    return {
        "ok": True,
        "route": "proposal_pending" if new_status == "pending" else "proposal_staged",
        "status": new_status,
        "proposal_code": p_code,
        "decision_id": decision_id,
        "skill_slug": clean_slug,
        "occurrences": new_occ,
        "before_markdown": before_md,
        "after_markdown": after_md,
    }


def _mark_onboarding_step_10_done(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    evidence: str,
    is_memory_db: bool,
) -> None:
    tbl = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'onboarding_steps'"
    ).fetchone()
    if tbl is None:
        return
    step10 = conn.execute("SELECT * FROM onboarding_steps WHERE step_number = 10").fetchone()
    if step10 is None:
        return
    now = _now_iso()
    if str(step10["status"]) != "done":
        conn.execute(
            "UPDATE onboarding_steps SET status = 'done', evidence = ?, updated_at = ? WHERE step_number = 10",
            (nfc(evidence).strip(), now),
        )
    if is_memory_db:
        return
    rows = conn.execute("SELECT * FROM onboarding_steps ORDER BY step_number ASC").fetchall()
    done_count = sum(1 for r in rows if str(r["status"]) == "done")
    lines = [
        "# Tiến Độ Triển Khai 10 Bước (`ops/tien-do-trien-khai.md`)",
        "",
        f"- **Hoàn thành:** `{done_count}/{len(rows)}` bước",
        "",
        "| Bước | Hạng mục triển khai | Phụ trách | Trạng thái | Mã trạng thái | Bằng chứng | Cập nhật |",
        "| :-: | :--- | :-: | :-: | :-: | :--- | :--- |",
    ]
    for r in rows:
        st = str(r["status"])
        st_label = _ONBOARDING_STATUS_LABELS.get(st, st)
        ev_cell = (str(r["evidence"] or "") or "—").replace("|", "/")
        title_cell = str(r["title"]).replace("|", "/")
        lines.append(
            f"| {r['step_number']} | {title_cell} | `{r['owner_role']}` | "
            f"**{st_label}** | `{st}` | {ev_cell} | {r['updated_at']} |"
        )
    _write_text_nfc(office_root / "ops" / "tien-do-trien-khai.md", "\n".join(lines))


def _activate_canary_for_skill_update(conn: sqlite3.Connection, skill_slug: str, now: str) -> int:
    """Place `Lv.4–5` holders of `skill_slug` into 3-task Canary Fast Re-verification (`Lv.3`)."""
    from ai_office.quang_cao.cap import KY_NANG

    if skill_slug == KY_NANG:
        return 0  # cấp chi tiền quảng cáo do máy quảng cáo giữ, không đi đường canary
    tbl = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'skill_trust_levels'"
    ).fetchone()
    if tbl is None:
        return 0
    high_rows = conn.execute(
        "SELECT agent_slug, trust_level, canary_target_level FROM skill_trust_levels WHERE skill_name = ? AND trust_level >= 4",
        (skill_slug,),
    ).fetchall()
    for hr in high_rows:
        prev_lvl = int(hr["canary_target_level"] or hr["trust_level"])
        conn.execute(
            """
            UPDATE skill_trust_levels
               SET trust_level = 3,
                   canary_target_level = ?,
                   canary_remaining = 3,
                   updated_at = ?
             WHERE agent_slug = ? AND skill_name = ?
            """,
            (prev_lvl, now, str(hr["agent_slug"]), skill_slug),
        )
    return len(high_rows)


def _dong_bai_hoc_cho_duyet(conn: sqlite3.Connection, row: sqlite3.Row) -> str:
    """Luật rút từ lỗi lặp (`so_loi`) đã có lời chủ: đóng mục trí nhớ "chờ duyệt". Trả câu luật, rỗng khi không phải loại này."""
    from .so_loi import NGUON_DE_XUAT, khoa_nho

    if str(row["trigger_source"]) != NGUON_DE_XUAT:
        return ""
    luat = re.sub(r"^\[[^\]]+\]\s*", "", str(row["proposed_bullet"]))
    try:
        conn.execute(
            "UPDATE memories SET status = 'superseded' WHERE subject_key = ? AND status = 'active'",
            (khoa_nho(str(row["skill_slug"]), luat),),
        )
    except sqlite3.OperationalError:
        pass  # kho không có bảng trí nhớ
    return luat


def luat_da_duyet(conn: sqlite3.Connection, dong: str) -> bool:
    """Dòng sổ bài học do máy ghi sau khi chủ duyệt đúng đề xuất đó (`SKP-…`): không phải trình chủ lần nữa."""
    ma = re.findall(r"SKP-\d{6}-\d+", dong)
    if not ma:
        return False
    try:
        return conn.execute(
            f"SELECT COUNT(*) FROM skill_overlay_proposals WHERE status = 'applied' AND proposal_code IN ({', '.join('?' * len(ma))})", ma
        ).fetchone()[0] == len(set(ma))
    except sqlite3.OperationalError:
        return False


def apply_skill_proposal_verdict(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    proposal_code: str,
    action: str,
    actor_name: str = "CEO",
    note: str = "",
    is_memory_db: bool = False,
    sync_blackboard: bool = True,
) -> dict[str, Any]:
    ensure_skill_evolution_schema(conn)
    clean_code = nfc(proposal_code).strip()
    row = conn.execute(
        "SELECT * FROM skill_overlay_proposals WHERE UPPER(proposal_code) = UPPER(?)",
        (clean_code,),
    ).fetchone()
    if row is None:
        raise KeyError(f"Unknown skill proposal: {proposal_code!r}")

    act_fold = fold_vn(nfc(action).strip())
    if act_fold in {"approve", "approved", "duyet", "apply"}:
        verdict = "approve"
    elif act_fold in {"reject", "rejected", "bac_bo", "bac bo", "huy", "skip"}:
        verdict = "reject"
    else:
        raise ValueError(f"Unsupported skill proposal action: {action!r}")

    cur_status = str(row["status"])
    skill_slug = validate_skill_slug(str(row["skill_slug"]))
    actor_clean = nfc(actor_name).strip() or "CEO"
    note_clean = redact_company_pii(note).strip()

    # Idempotency guard for bidirectional RED-SKILL-* <-> proposal card sync
    if cur_status in {"applied", "rejected"}:
        latest_ver = int(
            conn.execute(
                "SELECT COALESCE(MAX(version_no), 0) FROM skill_mutation_ledger WHERE skill_slug = ?",
                (skill_slug,),
            ).fetchone()[0]
        )
        return {
            "ok": True,
            "idempotent_noop": True,
            "status": cur_status,
            "proposal_code": str(row["proposal_code"]),
            "skill_slug": skill_slug,
            "version_no": latest_ver,
        }

    now = _now_iso()
    did = row["decision_id"]
    decisions_path = office_root / "ops" / "DECISIONS.md"

    if verdict == "reject":
        conn.execute(
            """
            UPDATE skill_overlay_proposals
               SET status = 'rejected', actor_name = ?, updated_at = ?
             WHERE id = ?
            """,
            (actor_clean, now, int(row["id"])),
        )
        conn.execute(
            """
            INSERT OR REPLACE INTO skill_rejected_hashes (
                proposal_hash, skill_slug, rejected_bullet, actor_name, reason_note, created_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                str(row["proposal_hash"]),
                skill_slug,
                str(row["proposed_bullet"]),
                actor_clean,
                note_clean,
                now,
            ),
        )
        _dong_bai_hoc_cho_duyet(conn, row)
        conn.commit()
        if sync_blackboard and not is_memory_db and did and decisions_path.is_file():
            apply_ceo_decision_to_blackboard(
                decisions_path,
                decision_id=str(did),
                action="reject",
                actor_name=actor_clean,
                note=note_clean,
            )
        return {
            "ok": True,
            "status": "rejected",
            "proposal_code": str(row["proposal_code"]),
            "skill_slug": skill_slug,
        }

    # Apply proposal to `.claude/skills/<slug>/rieng-cong-ty.md` (NEVER touching `SKILL.md`)
    before_md, after_md = _preview_after_overlay(
        conn,
        office_root,
        skill_slug=skill_slug,
        target_section=str(row["target_section"]),
        formatted_bullet=str(row["proposed_bullet"]),
    )
    next_ver = (
        int(
            conn.execute(
                "SELECT COALESCE(MAX(version_no), 0) FROM skill_mutation_ledger WHERE skill_slug = ?",
                (skill_slug,),
            ).fetchone()[0]
        )
        + 1
    )

    archive_rel: str | None = None
    if before_md and not is_memory_db:
        archive_rel = f"luu-tru/skills/{skill_slug}-rieng-{_stamp_compact()}-v{next_ver - 1}.md"
        archive_path = _assert_contained(office_root / archive_rel, office_root)
        _write_text_nfc(archive_path, before_md)

    if not is_memory_db:
        overlay_path = _assert_contained(
            office_root / ".claude" / "skills" / skill_slug / "rieng-cong-ty.md",
            office_root,
        )
        _write_text_nfc(overlay_path, after_md)

    conn.execute(
        """
        INSERT INTO skill_mutation_ledger (
            skill_slug, version_no, action_type, proposal_code, actor_name,
            summary_note, before_content, after_content, archive_rel_path, reverted, created_at
        ) VALUES (?, ?, 'apply_proposal', ?, ?, ?, ?, ?, ?, 0, ?)
        """,
        (
            skill_slug,
            next_ver,
            str(row["proposal_code"]),
            actor_clean,
            note_clean or str(row["summary_title"]),
            before_md,
            after_md,
            archive_rel,
            now,
        ),
    )
    conn.execute(
        """
        UPDATE skill_overlay_proposals
           SET status = 'applied',
               before_markdown = ?,
               after_markdown = ?,
               actor_name = ?,
               updated_at = ?
         WHERE id = ?
        """,
        (before_md, after_md, actor_clean, now, int(row["id"])),
    )

    canary_count = _activate_canary_for_skill_update(conn, skill_slug, now)
    _mark_onboarding_step_10_done(
        conn,
        office_root,
        evidence=f"Đã duyệt tinh chỉnh `{skill_slug}/rieng-cong-ty.md` ({row['proposal_code']})",
        is_memory_db=is_memory_db,
    )
    luat = _dong_bai_hoc_cho_duyet(conn, row)
    conn.commit()

    if not is_memory_db:
        try:
            src_codes = json.loads(str(row["source_task_codes_json"] or "[]"))
        except ValueError:
            src_codes = []
        sync_lesson_to_wiki_so_bai_hoc(
            office_root,
            lesson_date=_today_iso(),
            error_summary=luat or str(row["reason_evidence"] or row["summary_title"]),
            task_code=str(src_codes[0]) if src_codes else "chưa có dữ liệu",
            role_slug=str(row["agent_slug"] or "ceo"),
            impact=str(row["reason_evidence"]) if luat else "Tinh chỉnh chuẩn riêng công ty",
            root_cause=(
                "Skill thiếu bước"
                if str(row["root_cause_type"]) == "workflow_step"
                else "Danh sách kiểm chưa bắt được lỗi"
            ),
            fix_target=f"`.claude/skills/{skill_slug}/rieng-cong-ty.md` ({row['proposal_code']})",
            approved_date=_today_iso(),
        )

    if sync_blackboard and not is_memory_db and did and decisions_path.is_file():
        apply_ceo_decision_to_blackboard(
            decisions_path,
            decision_id=str(did),
            action="approve",
            actor_name=actor_clean,
            note=note_clean,
        )

    return {
        "ok": True,
        "status": "applied",
        "proposal_code": str(row["proposal_code"]),
        "skill_slug": skill_slug,
        "version_no": next_ver,
        "archive_rel_path": archive_rel,
        "canary_activated_count": canary_count,
        "overlay_bytes": len(after_md.encode("utf-8")),
    }


def capture_golden_example(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    skill_slug: str,
    agent_slug: str,
    task_code: str,
    total_score: int,
    draft_output: str,
    is_memory_db: bool = False,
) -> dict[str, Any]:
    ensure_skill_evolution_schema(conn)
    clean_slug = validate_skill_slug(skill_slug)
    excerpt = _trim_unicode_chars(draft_output, 360)
    if int(total_score) < 9 or not excerpt:
        return {"ok": False, "reason": "Requires total_score >= 9 and non-empty output."}

    now = _now_iso()
    conn.execute(
        """
        INSERT INTO skill_golden_examples (
            skill_slug, agent_slug, task_code, total_score, excerpt_markdown, created_at
        ) VALUES (?, ?, ?, ?, ?, ?)
        ON CONFLICT(task_code) DO UPDATE SET
            total_score = excluded.total_score,
            excerpt_markdown = excluded.excerpt_markdown
        """,
        (clean_slug, nfc(agent_slug).strip(), nfc(task_code).strip(), int(total_score), excerpt, now),
    )

    # Prune excess golden examples beyond top MAX_GOLDEN_EXAMPLES for this skill
    keep_rows = conn.execute(
        """
        SELECT id FROM skill_golden_examples
         WHERE skill_slug = ?
         ORDER BY total_score DESC, id DESC
         LIMIT ?
        """,
        (clean_slug, MAX_GOLDEN_EXAMPLES),
    ).fetchall()
    keep_ids = [int(r["id"]) for r in keep_rows]
    if keep_ids:
        placeholders = ",".join("?" for _ in keep_ids)
        conn.execute(
            f"DELETE FROM skill_golden_examples WHERE skill_slug = ? AND id NOT IN ({placeholders})",
            [clean_slug, *keep_ids],
        )
    conn.commit()

    # If the company already has an active `rieng-cong-ty.md` for this skill, refresh Section 3 safely
    if not is_memory_db:
        overlay_path = _assert_contained(
            office_root / ".claude" / "skills" / clean_slug / "rieng-cong-ty.md",
            office_root,
        )
        if overlay_path.is_file():
            cur_md = _read_current_overlay(office_root, clean_slug)
            parsed = parse_overlay_markdown(cur_md)
            refreshed = render_overlay_markdown(
                clean_slug,
                workflow_notes=parsed["workflow_notes"],
                extra_checks=parsed["extra_checks"],
                golden_examples=_load_golden_examples_for_skill(conn, clean_slug),
                chu_dan=phan_chu_dan(cur_md),
            )
            _write_text_nfc(overlay_path, refreshed)

    return {
        "ok": True,
        "skill_slug": clean_slug,
        "task_code": nfc(task_code).strip(),
        "total_score": int(total_score),
        "excerpt_markdown": excerpt,
    }


def rollback_skill_overlay(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    skill_slug: str,
    actor_name: str = "CEO",
) -> dict[str, Any]:
    """
    1-Click Rollback using the undo stack of non-reverted forward mutations in `skill_mutation_ledger`.
    Restores `before_content` (or removes `rieng-cong-ty.md` when rolling back v1 to pristine state).
    """
    ensure_skill_evolution_schema(conn)
    clean_slug = validate_skill_slug(skill_slug)
    active_mut = conn.execute(
        """
        SELECT * FROM skill_mutation_ledger
         WHERE skill_slug = ? AND action_type != 'rollback' AND reverted = 0
         ORDER BY id DESC
         LIMIT 1
        """,
        (clean_slug,),
    ).fetchone()
    if active_mut is None:
        raise ValueError(f"Không có phiên bản tinh chỉnh nào để khôi phục cho kỹ năng `{clean_slug}`.")

    current_md = _read_current_overlay(office_root, clean_slug)
    restored_md = str(active_mut["before_content"] or "")
    overlay_path = _assert_contained(
        office_root / ".claude" / "skills" / clean_slug / "rieng-cong-ty.md",
        office_root,
    )

    if restored_md.strip():
        _write_text_nfc(overlay_path, restored_md)
        restored_has_overlay = True
    else:
        overlay_path.unlink(missing_ok=True)
        restored_has_overlay = False

    next_ver = (
        int(
            conn.execute(
                "SELECT COALESCE(MAX(version_no), 0) FROM skill_mutation_ledger WHERE skill_slug = ?",
                (clean_slug,),
            ).fetchone()[0]
        )
        + 1
    )
    now = _now_iso()
    actor_clean = nfc(actor_name).strip() or "CEO"

    conn.execute(
        "UPDATE skill_mutation_ledger SET reverted = 1 WHERE id = ?",
        (int(active_mut["id"]),),
    )
    if active_mut["proposal_code"]:
        conn.execute(
            "UPDATE skill_overlay_proposals SET status = 'rolled_back', updated_at = ? WHERE proposal_code = ?",
            (now, str(active_mut["proposal_code"])),
        )
    conn.execute(
        """
        INSERT INTO skill_mutation_ledger (
            skill_slug, version_no, action_type, proposal_code, actor_name,
            summary_note, before_content, after_content, archive_rel_path, reverted, created_at
        ) VALUES (?, ?, 'rollback', ?, ?, ?, ?, ?, NULL, 1, ?)
        """,
        (
            clean_slug,
            next_ver,
            active_mut["proposal_code"],
            actor_clean,
            f"Khôi phục về trước phiên bản v{active_mut['version_no']}",
            current_md,
            restored_md,
            now,
        ),
    )
    conn.commit()
    return {
        "ok": True,
        "skill_slug": clean_slug,
        "version_no": next_ver,
        "restored_has_overlay": restored_has_overlay,
        "overlay_markdown": restored_md,
    }


def list_skill_proposals(
    conn: sqlite3.Connection,
    *,
    status: str | None = None,
    skill_slug: str | None = None,
) -> list[dict[str, Any]]:
    ensure_skill_evolution_schema(conn)
    clauses: list[str] = []
    params: list[Any] = []
    if status:
        clauses.append("status = ?")
        params.append(nfc(status).strip())
    if skill_slug:
        clauses.append("skill_slug = ?")
        params.append(validate_skill_slug(skill_slug))
    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    rows = conn.execute(
        f"SELECT * FROM skill_overlay_proposals {where_sql} ORDER BY id DESC LIMIT 200",
        params,
    ).fetchall()
    out: list[dict[str, Any]] = []
    for r in rows:
        item = dict(r)
        try:
            item["source_task_codes"] = json.loads(str(item.get("source_task_codes_json") or "[]"))
        except ValueError:
            item["source_task_codes"] = []
        out.append(item)
    return out


def _locate_skill_markdown(office_root: Path, engine_root: Path, skill_slug: str) -> tuple[str, bool]:
    ws_skill = _assert_contained(
        office_root / ".claude" / "skills" / skill_slug / "SKILL.md",
        office_root,
    )
    base_skill = _assert_contained(
        office_root / "luu-tru" / "khuon-goc" / ".claude" / "skills" / skill_slug / "SKILL.md",
        office_root,
    )
    if ws_skill.is_file():
        live_raw = nfc(ws_skill.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n"))
        if base_skill.is_file():
            base_raw = nfc(base_skill.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n"))
            return live_raw, (live_raw != base_raw)
        return live_raw, True

    candidates = [
        engine_root / "templates" / "skills" / skill_slug / "SKILL.md",
        engine_root / "templates" / ".claude" / "skills" / skill_slug / "SKILL.md",
        *sorted((engine_root / "templates" / "modules").glob(f"*/skills/{skill_slug}/SKILL.md")),
    ]
    for cand in candidates:
        if cand.is_file():
            return nfc(cand.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n")), False
    raise FileNotFoundError(f"Skill `{skill_slug}` not found in workspace or engine templates.")


def get_skill_detail(
    conn: sqlite3.Connection,
    office_root: Path,
    engine_root: Path,
    *,
    skill_slug: str,
) -> dict[str, Any]:
    ensure_skill_evolution_schema(conn)
    clean_slug = validate_skill_slug(skill_slug)
    skill_md, base_modified = _locate_skill_markdown(office_root, engine_root, clean_slug)
    overlay_md = _read_current_overlay(office_root, clean_slug)

    ledger_rows = conn.execute(
        """
        SELECT id, version_no, action_type, proposal_code, actor_name,
               summary_note, archive_rel_path, reverted, created_at
          FROM skill_mutation_ledger
         WHERE skill_slug = ?
         ORDER BY id DESC
         LIMIT 30
        """,
        (clean_slug,),
    ).fetchall()
    can_rollback = any(
        str(r["action_type"]) != "rollback" and int(r["reverted"]) == 0 for r in ledger_rows
    )
    active_version = int(ledger_rows[0]["version_no"]) if ledger_rows else 0

    return {
        "ok": True,
        "slug": clean_slug,
        "has_overlay": bool(overlay_md.strip()),
        "base_modified": base_modified,
        "overlay_version": active_version,
        "can_rollback": can_rollback,
        "skill_markdown": skill_md,
        "overlay_markdown": overlay_md,
        "golden_examples": _load_golden_examples_for_skill(conn, clean_slug),
        "ledger_history": [dict(r) for r in ledger_rows],
        "pending_proposals": list_skill_proposals(conn, status="pending", skill_slug=clean_slug),
    }


def sync_lesson_to_wiki_so_bai_hoc(
    office_root: Path,
    *,
    lesson_date: str,
    error_summary: str,
    task_code: str = "chưa có dữ liệu",
    role_slug: str = "chưa có dữ liệu",
    impact: str = "Chủ sửa bài / Chấm chéo",
    root_cause: str = "Danh sách kiểm chưa bắt được lỗi",
    fix_target: str = "chưa có dữ liệu",
    approved_date: str = "chưa có dữ liệu",
) -> Path | None:
    """Append a canonical 9-column NFC/LF row into `wiki/so-bai-hoc.md` when `wiki/` exists."""
    wiki_dir = office_root / "wiki"
    if not wiki_dir.is_dir():
        return None
    so_path = _assert_contained(wiki_dir / "so-bai-hoc.md", office_root)
    if not so_path.is_file():
        base_doc = (
            "# Sổ bài học\n\n"
            "- Chủ trang (`owner_role`): `ceo` (CEO / Điều Hành)\n"
            "- Trạng thái: CHƯA DUYỆT\n"
            f"- Cập nhật: {lesson_date}\n\n"
            "Mỗi lỗi một dòng: lỗi do chủ thấy, khách phản ánh, hoặc bị chấm trượt. Skill dùng để viết trang: `vong-doi-skill`.\n\n"
            "| Số | Ngày | Lỗi gì | Mã việc | Vai làm | Ảnh hưởng | Nguyên nhân gốc | Sửa ở đâu | Chủ duyệt ngày |\n"
            "|---|---|---|---|---|---|---|---|---|\n"
            "| chưa có dữ liệu | | | | | | | | |\n\n"
            "## Lịch sử duyệt\n\n"
            "- chưa có dữ liệu\n"
        )
        _write_text_nfc(so_path, base_doc)

    raw_lines = nfc(so_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n")).splitlines()
    out_lines: list[str] = []
    in_main_table = False
    inserted = False
    existing_row_count = 0

    def _cell(val: str, limit: int = 120) -> str:
        c = _trim_unicode_chars(val or "chưa có dữ liệu", limit).replace("|", "/")
        return c or "chưa có dữ liệu"

    new_cells = (
        _cell(lesson_date, 20),
        _cell(error_summary, 140),
        _cell(task_code, 32),
        _cell(role_slug, 32),
        _cell(impact, 60),
        _cell(root_cause, 60),
        _cell(fix_target, 90),
        _cell(approved_date, 24),
    )

    for idx, line in enumerate(raw_lines):
        stripped = line.strip()
        if stripped.startswith("- Cập nhật:"):
            out_lines.append(f"- Cập nhật: {lesson_date}")
            continue
        if stripped.startswith("| Số | Ngày |"):
            in_main_table = True
            out_lines.append(line)
            continue
        if in_main_table:
            if stripped.startswith("|---"):
                out_lines.append(line)
                continue
            if stripped.startswith("|") and "chưa có dữ liệu" in stripped and stripped.count("|") >= 9:
                # Replace placeholder row if it is the empty starter row (`| chưa có dữ liệu | | ...`)
                cols = [c.strip() for c in stripped.strip("|").split("|")]
                if cols and cols[0].lower() == "chưa có dữ liệu":
                    existing_row_count += 1
                    out_lines.append(f"| {existing_row_count} | " + " | ".join(new_cells) + " |")
                    inserted = True
                    in_main_table = False
                    continue
            if stripped.startswith("|"):
                existing_row_count += 1
                out_lines.append(line)
                continue
            # End of main table reached -> append new numbered row right after last table row
            if not inserted:
                existing_row_count += 1
                out_lines.append(f"| {existing_row_count} | " + " | ".join(new_cells) + " |")
                inserted = True
            in_main_table = False
            out_lines.append(line)
            continue
        out_lines.append(line)

    if in_main_table and not inserted:
        existing_row_count += 1
        out_lines.append(f"| {existing_row_count} | " + " | ".join(new_cells) + " |")

    _write_text_nfc(so_path, "\n".join(out_lines))
    return so_path


def collect_department_overlay_digest(
    conn: sqlite3.Connection,
    office_root: Path,
    *,
    department: str = "global",
    max_chars: int = 900,
) -> str:
    """
    Build a compact digest of active `.claude/skills/*/rieng-cong-ty.md` rules for `build_startup_brief`.
    Prioritizes skills mapped to roles in `department` while including company-wide overlays within budget.
    """
    skills_dir = office_root / ".claude" / "skills"
    if not skills_dir.is_dir():
        return ""

    overlay_files = sorted(skills_dir.glob("*/rieng-cong-ty.md"))
    if not overlay_files:
        return ""

    preferred_skills: set[str] = set()
    dept_norm = fold_vn(nfc(department).strip().lower())
    roster_exists = conn.execute(
        "SELECT name FROM sqlite_master WHERE type = 'table' AND name = 'office_roster'"
    ).fetchone()
    if roster_exists is not None and dept_norm not in ("", "global", "all", "executive"):
        for r in conn.execute("SELECT slug, department_name, default_skills_json FROM office_roster").fetchall():
            slug_fold = fold_vn(str(r["slug"] or "")).lower()
            dname_fold = fold_vn(str(r["department_name"] or "")).lower()
            if dept_norm in slug_fold or dept_norm in dname_fold:
                try:
                    sk_list = json.loads(str(r["default_skills_json"] or "[]"))
                except ValueError:
                    sk_list = []
                if isinstance(sk_list, list):
                    preferred_skills.update(str(s) for s in sk_list)

    def _sort_key(p: Path) -> tuple[int, str]:
        sk = p.parent.name
        return (0 if sk in preferred_skills else 1, sk)

    digest_lines: list[str] = []
    used_chars = 0
    for ov_file in sorted(overlay_files, key=_sort_key):
        sk_slug = ov_file.parent.name
        try:
            raw = nfc(ov_file.read_text(encoding="utf-8-sig").replace("\r\n", "\n"))
        except OSError:
            continue
        parsed = parse_overlay_markdown(raw)
        bullets = [*phan_chu_dan(raw), *parsed["workflow_notes"], *parsed["extra_checks"]]
        if not bullets:
            continue
        line = f"- [{sk_slug}] " + " ; ".join(_trim_unicode_chars(b, 120) for b in bullets[:3])
        if used_chars + len(line) + 1 > max_chars:
            break
        digest_lines.append(line)
        used_chars += len(line) + 1

    return "\n".join(digest_lines)
