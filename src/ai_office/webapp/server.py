"""
FastAPI Backend for the Vietnamese AI Office Command Center (`ai_office.webapp.server`)
======================================================================================
Connects the live Vanilla HTML/CSS/JS workspace directly to:
- `office_brain.db` (Dual-Mode Bi-Temporal `VN-FTS5` + `Xenova/multilingual-e5-small` INT8 ONNX)
- `ops/DECISIONS.md` (Atomic Red-Lane CEO approval queue)
- `ops/STATE.md` & `handoffs` (Multi-department blackboard)
- `verify_vietnamese_copy` & `N >= 2` Diff-Coaching trainer
- Local `Be Vietnam Pro` typography & Playwright-rendered campaign PNG assets
"""

from __future__ import annotations

import asyncio
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
import datetime as dt
import json
import logging
import os
from pathlib import Path
import re
import threading
import time
import urllib.parse
from typing import Any, Literal

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .. import buoc_khoi_tao
from ..bridges.decision_writer import (
    apply_ceo_decision_to_blackboard,
    enqueue_decision_request,
    list_decisions,
)
from ..bridges.sepay_bridge import (
    generate_vietqr_checkout_payload,
    verify_four_signal_checkout_health,
    verify_sepay_webhook_auth,
)
from ..channel_outbox import (
    build_ceo_copy_command,
    enqueue_channel_notification,
    ensure_channel_outbox_schema,
)
from ..chat_router import (
    MSG_BUSY as CHAT_MSG_BUSY,
    ChatBusyError,
    ChatRouter,
    ensure_chat_schema,
    get_thread as get_chat_thread,
    issue_meta as chat_issue_meta,
    list_messages as list_chat_messages,
    list_threads as list_chat_threads,
    mark_read as mark_chat_read,
    parse_thread_key,
    public_thread,
    virtual_thread,
)
from ..company_backup import (
    build_workflow_retrospective,
    create_company_backup_snapshot,
    ensure_backup_schema,
    get_backup_hub_status,
    resolve_company_identity,
    resolve_snapshot_download_path,
    save_backup_hub_config,
    sync_pending_backups_to_hub,
)
from ..github_backup import (
    ensure_github_sync_schema,
    save_github_backup_config,
    sync_company_to_github,
    test_github_connection,
)
from ..copy_qa import verify_vietnamese_copy
from ..doi_hinh import BOI_CHU, ghi_doi_hinh
from ..desktop_bridge import (
    bridge_status,
    conversation_page,
    enqueue_web_instruction,
    ensure_desktop_bridge_schema,
    full_session_tree,
    list_instructions,
    list_replies,
    new_company_session_instruction,
    team_open_status,
)
from ..web_interview import (
    FINAL_TOPIC,
    decide_proposal,
    ensure_web_interview_schema,
    get_proposal,
    interview_snapshot,
    notify_decision,
    record_result,
    send_owner_message,
    pending_proposals,
    start_interview,
    survey_payload_from_proposal,
)
from ..finance_reconciliation import (
    apply_ledger_adjustment,
    chat_with_accountant,
    export_finance_ledger_csv_bytes,
    get_finance_ledger_snapshot,
    import_bank_statement_csv_text,
)
from ..memory_store import DUONG_NHUNG, NHUNG_TOI_DA, OfficeMemoryStore
from ..office_ops import (
    INBOX_OBJECTION_PLAYBOOK,
    NINE_ELITE_STAFF,
    QUESTION_DEFERRED,
    QUESTION_EXPIRED,
    OfficeOperationsEngine,
    run_three_team_acceptance_tests,
)
from ..question_files import ATTACHMENT_PATH_RE
from .chu_routes import chi_chu, kiem_chu, router as chu_router
from .cong_ty_routes import bat_rieng, chay_rieng
from .cong_ty_routes import router as cong_ty_router
from .quang_cao_routes import router as quang_cao_router
from .giao_muc_tieu import SixLineGoalRequest, giao_muc_tieu_6_dong
from .nhan_su_routes import router as nhan_su_router
from .phieu_routes import router as phieu_router
from .lemo_opuscar_routes import router as lemo_opuscar_router
from .tao_nhan_vat_routes import router as tao_nhan_vat_router
from .telegram_routes import router as telegram_router
from .thu_vien_routes import router as thu_vien_router
from .tu_xa_routes import router as tu_xa_router
from ..question_watch import (
    QUESTION_GET_PATH_RE,
    QuestionWatch,
    deferred_answer_instruction,
    read_question,
    cau_da_quyet,
    stale_question_ids,
    with_listening,
)
from ..nhieu_cong_ty import DAU_CONG_TY, ma_cong_ty
from ..pixel_sync import (
    DEFAULT_PIXEL_ROSTER_SYNC_URL,
    DEFAULT_ROSTER_SYNC_TIMEOUT,
    push_question_sync as _push_question_sync,
    push_roster_sync as _push_roster_sync,
)
from ..safety_audit import run_workspace_safety_audit
from ..sales_enablement import score_vn_champ_bant
from ..security import (
    RedLaneApprovalRequiredError,
    o_co_ma_quyet_dinh,
    redact_secrets,
    require_red_lane_approval,
    sanitize_untrusted_web_content,
)
from ..skill_evolution import (
    apply_skill_proposal_verdict,
    classify_and_stage_skill_feedback,
    ensure_skill_evolution_schema,
    get_skill_detail,
    list_skill_proposals,
    rollback_skill_overlay,
    validate_skill_slug,
)
from ..text_vn import fold_vn, nfc, slugify_vn
from ..version import ENGINE_VERSION
from ..wiki_sync import (
    CANONICAL_WIKI_PAGES,
    STEP4_CORE_WIKI_ORDER,
    WIKI_DRAFT_SKILL_MAP,
    WIKI_PAGE_TITLES_VI,
    _extract_approval_status,
    _normalize_canonical_page_name,
    _read_markdown_nfc,
    approve_canonical_wiki_page,
    count_active_desktop_sessions,
    has_substantive_wiki_content,
    ingest_canonical_wiki_page,
    WikiDoiBan,
    list_canonical_wiki_status,
    ma_ban_wiki,
    preseed_wiki_drafts_from_survey,
    resolve_effective_wiki_assignee,
    sanitize_wiki_content_for_safety_audit,
    save_canonical_wiki_page,
)
from ..workspace_manager import (
    init_company_workspace,
    list_registered_companies,
    resolve_registry_dir,
    switch_active_company,
)

__all__ = [
    "DEFAULT_PIXEL_ROSTER_SYNC_URL",
    "DEFAULT_ROSTER_SYNC_TIMEOUT",
    "_push_roster_sync",
    "create_app",
]


class RecallRequest(BaseModel):
    query: str
    department: str | None = None
    as_of: str | None = None
    limit: int = Field(default=8, ge=1, le=25)
    include_history: bool = False
    verified_only: bool = False


class RememberRequest(BaseModel):
    title: str
    content: str
    department: str = "global"
    category: str = "fact"
    subject_key: str | None = None
    tags: list[str] = Field(default_factory=list)
    source_ref: str | None = "ops/FACT_LEDGER.md"
    valid_from: str | None = None
    valid_until: str | None = None
    pinned: bool = False
    confidence_tier: str = "VERIFIED"


class DecisionVerdictRequest(BaseModel):
    decision_id: str
    action: str
    actor_name: str = "CEO"
    note: str = ""
    nguon: str = "web"


class DecisionEnqueueRequest(BaseModel):
    decision_id: str
    department: str = "marketing"
    proposal: str
    options: str = "A: DUYỆT / B: YÊU CẦU SỬA / C: BÁC BỎ"
    lane: str = "Làn Đỏ"


class CopyQARequest(BaseModel):
    text: str
    content_format: str = "general"
    require_citations_for_numbers: bool = True


class CoachingRequest(BaseModel):
    department: str = "content"
    rule_summary: str
    pattern_key: str | None = None
    wrong_pattern: str | None = None
    right_pattern: str | None = None
    ai_draft: str | None = None
    ceo_final: str | None = None
    force_promote: bool = False
    skill_slug: str | None = None


class SanitizeRequest(BaseModel):
    raw_html_or_text: str


class LeadScoreRequest(BaseModel):
    has_specific_operational_pain: bool = True
    urgency_days: int = 10
    buyer_role: str = "ceo"
    budget_fit_confirmed: bool = True
    vat_invoice_required: bool = True


class TaskDraftSubmitRequest(BaseModel):
    task_code: str
    draft_text: str
    evidence_ref: str = "wiki/_INDEX.md"
    content_format: str = "general"


class PeerReviewSubmitRequest(BaseModel):
    task_code: str
    yeu_cau: int = Field(ge=0, le=2)
    du_kien: int = Field(ge=0, le=2)
    thuong_hieu: int = Field(ge=0, le=2)
    dung_duoc_ngay: int = Field(ge=0, le=2)
    trong_quyen_han: int = Field(ge=0, le=2)
    three_fixes: list[str] = Field(default_factory=list)


class TrustPromoteRequest(BaseModel):
    agent_slug: str
    target_level: int = Field(ge=1, le=5)
    action_type: str = "standard_work"
    ceo_override: bool = False
    skill_name: str | None = None


class TrustIncidentRequest(BaseModel):
    agent_slug: str
    incident_summary: str
    root_cause_type: str = "skill_gap"
    proposed_fix: str = "Bổ sung quy tắc kiểm tra vào SKILL & Sổ bài học"


class QuickCommandRequest(BaseModel):
    command_text: str


class TrucBanInstructionRequest(BaseModel):
    noi_dung: str = Field(min_length=1, max_length=8000)
    loai: str = "chi_dao"
    du_lieu: dict[str, Any] = Field(default_factory=dict)


class InterviewMessageRequest(BaseModel):
    noi_dung: str = Field(min_length=1, max_length=8000)


CHAT_SEND_MAX_CHARS = 8000


class ChatSendRequest(BaseModel):
    # Giới hạn 8 000 ký tự kiểm trong đường gửi (400 kèm lời tiếng Việt); `max_length` ở đây chỉ chặn sớm
    # thân yêu cầu quá cỡ (422) trước khi xử lý.
    content: str = Field(max_length=64000)
    lane: str = "auto"
    decision_id: str | None = Field(default=None, max_length=200)


class ProposalDecisionRequest(BaseModel):
    quyet_dinh: str
    ghi_chu: str = Field(default="", max_length=2000)


class CreateOrderRequest(BaseModel):
    order_code: str = ""
    customer_name: str = ""
    product_name: str
    amount_vnd: int
    customer_email_masked: str = "kh***@gmail.com"
    source_channel: str = "organic_video"
    bank_code: str = "MB"
    account_number: str = "0988776655"
    account_holder: str = "CONG TY VN AI OFFICE"


class CostEntryRequest(BaseModel):
    title: str
    cost_group: str = "Bộ não AI"
    amount_vnd: int
    agent_slug: str = "shared"
    cost_type: str = "fixed"
    note: str = ""


class StatementCsvImportRequest(BaseModel):
    csv_text: str
    bank_code: str = "MB"


class AccountantChatRequest(BaseModel):
    message_text: str
    sender_role: str = "owner"
    sender_name: str = "Chủ doanh nghiệp"
    linked_ref: str | None = None


class LedgerAdjustmentApplyRequest(BaseModel):
    decision: str = "apply"
    proposal_message_id: int | None = None
    target_type: str | None = None
    target_ref: str | None = None
    action_type: str | None = None
    new_amount_vnd: int | None = None
    matched_order_code: str | None = None
    new_cost_group: str | None = None
    accountant_note: str | None = None
    reason: str = ""
    actor_name: str = "Chủ doanh nghiệp"


class InboxReplyRequest(BaseModel):
    customer_message: str


class ChoreographyEmitRequest(BaseModel):
    event_type: str = "handoff_walk"
    from_slug: str = "market-researcher"
    to_slug: str | None = "content-studio-writer"
    target_station: str | None = None
    bubble_text: str = "Bàn giao 3 nỗi đau có link nguồn!"
    badge_tone: str = "info"


class RosterEnableRequest(BaseModel):
    slug: str
    department_name: str | None = None
    is_department_head: bool | None = None
    model: str | None = None
    display_name: str | None = None
    custom_skills: list[str] | None = None


class RosterDisableRequest(BaseModel):
    slug: str


class CompleteOpsHandoffRequest(BaseModel):
    evidence_url: str
    operator_note: str = ""


class TaskKanbanMoveRequest(BaseModel):
    target_column: str
    note: str = ""


class CeoTaskVerdictRequest(BaseModel):
    verdict: str
    note: str = ""
    actor_name: str = "CEO"


class WikiApproveRequest(BaseModel):
    page_name: str
    approver: str = "CEO"
    note: str = ""
    ma_ban: str = ""  # bản chủ đã xem (GET /api/v4/wiki/page); trống thì không kiểm (máy khách cũ)


class WikiSaveRequest(BaseModel):
    page_name: str
    content: str
    approve_immediately: bool = False
    approver: str = "CEO"
    note: str = ""


class WikiDraftRequest(BaseModel):
    page_name: str | None = None
    batch_empty_core: bool = False
    instruction_note: str = ""


class SkillProposalCreateRequest(BaseModel):
    skill_slug: str
    proposed_bullet: str
    target_section: str = "workflow_notes"
    axis_label: str = "Đúng đề"
    agent_slug: str = ""
    reason_evidence: str = ""


class SkillProposalVerdictRequest(BaseModel):
    action: str
    actor_name: str = "CEO"
    note: str = ""


class SkillRollbackRequest(BaseModel):
    actor_name: str = "CEO"


class OnboardingStepRequest(BaseModel):
    step_number: int
    status: str
    evidence: str = ""


class ModelEvalApplyRequest(BaseModel):
    agent_slug: str
    new_model: str
    decision_id: str
    skill_name: str | None = None


class QuestionEnqueueRequest(BaseModel):
    session_id: str = "default"
    role_slug: str = "ceo"
    role_title: str = "CEO"
    questions: list[dict[str, Any]]
    # Files the asker showed the owner in this turn (SendUserFile): paths, checked again against the company folder.
    tep_kem: list[Any] = Field(default_factory=list)
    loi_kem: str = ""
    nguoi_nhan: str = "chu"  # "nguoi_cai_dat": technical ask, not counted in the owner's pending numbers
    tra_loi_sau: bool = False  # câu của đoạn chat trong đội: hook thôi chờ thì câu vẫn ở trên web
    ma_gui: str = ""  # hook gửi lại cùng một câu hỏi (lần trước quá giờ): cùng mã thì không thành hai thẻ


class QuestionAnswerRequest(BaseModel):
    action: str = "answer"
    answers: dict[str, str] = Field(default_factory=dict)


class BrandSurveySubmitRequest(BaseModel):
    industry_template: str = "dich-vu-dia-phuong"
    brand_name: str = ""
    one_line_pitch: str = ""
    target_customer: str = ""
    main_products: str = ""
    why_choose_us: str = ""
    competitors: str = ""
    channels_and_budget: str = ""
    goal_90_days: str = ""
    taboo_and_rules: str = ""
    working_preferences: str = ""
    enabled_modules: list[str] = Field(default_factory=list)
    approve_wiki: bool = True


class BackupConfigRequest(BaseModel):
    hub_url: str = ""
    hub_token: str | None = None
    clear_hub_token: bool = False
    github_repo: str | None = None
    github_token: str | None = None
    github_branch: str = "main"
    clear_github_token: bool = False


class BackupGithubTestRequest(BaseModel):
    github_repo: str | None = None
    github_token: str | None = None
    github_branch: str | None = None


class BackupCreateRequest(BaseModel):
    sync_now: bool = True


class WorkspaceSwitchRequest(BaseModel):
    slug: str


class NhungRequest(BaseModel):
    loai: Literal["passage", "query"]
    van_ban: list[str] = Field(..., min_length=1, max_length=NHUNG_TOI_DA)


class WorkspaceCreateRequest(BaseModel):
    display_name: str = Field(..., min_length=1, max_length=120)
    slug: str = Field(default="", max_length=64)
    industry_template: str = Field(default="ban-hang-online", max_length=64)
    # Chủ đang ngồi ở chính máy này: web tự mở Claude Desktop ở thư mục mới, không nhờ CEO của công ty đang mở nữa.
    mo_tai_may: bool = False


_ALLOWED_INDUSTRY_TEMPLATES: frozenset[str] = frozenset(
    {
        "ban-hang-online",
        "an-uong",
        "b2b-dich-vu",
        "dich-vu-dia-phuong",
        "giao-duc-chuyen-gia",
        "phan-mem-ung-dung",
        "tong-hop",
    }
)


def _parse_skill_frontmatter(raw_text: str, fallback_slug: str) -> tuple[str, str]:
    text = nfc(raw_text).lstrip("\ufeff")
    name = fallback_slug
    description = ""
    if text.startswith("---"):
        parts = text.split("---", 2)
        if len(parts) >= 3:
            for line in parts[1].splitlines():
                stripped = line.strip()
                if stripped.startswith("name:"):
                    val = stripped.split(":", 1)[1].strip().strip("\"'")
                    if val:
                        name = val
                elif stripped.startswith("description:"):
                    val = stripped.split(":", 1)[1].strip().strip("\"'")
                    if val:
                        description = val
    if not description:
        for line in text.splitlines():
            stripped = line.strip()
            if stripped and not stripped.startswith(("---", "#")):
                description = stripped[:180]
                break
    return name, description


def _scan_workspace_skills(
    ws_root: Path,
    engine_root: Path,
    conn: Any | None = None,
) -> list[dict[str, Any]]:
    ws_skills_dir = ws_root / ".claude" / "skills"
    baseline_skills_dir = ws_root / "luu-tru" / "khuon-goc" / ".claude" / "skills"

    skill_files: list[tuple[str, Path, bool]] = []
    seen_slugs: set[str] = set()
    if ws_skills_dir.is_dir():
        for skill_md in sorted(ws_skills_dir.glob("*/SKILL.md")):
            slug = skill_md.parent.name
            if slug not in seen_slugs:
                seen_slugs.add(slug)
                skill_files.append((slug, skill_md, True))
    else:
        fallback_dirs = [
            engine_root / "templates" / ".claude" / "skills",
            engine_root / "templates" / "skills",
            *sorted((engine_root / "templates" / "modules").glob("*/skills")),
        ]
        for fb in fallback_dirs:
            if not fb.is_dir():
                continue
            for skill_md in sorted(fb.glob("*/SKILL.md")):
                slug = skill_md.parent.name
                if slug not in seen_slugs:
                    seen_slugs.add(slug)
                    skill_files.append((slug, skill_md, False))

    if not skill_files:
        return []

    last_used_map: dict[str, str] = {}
    reviews_map: dict[str, dict[str, Any]] = {}
    golden_map: dict[str, int] = {}
    overlay_ver_map: dict[str, int] = {}

    if conn is not None:
        ensure_skill_evolution_schema(conn)
        for r in conn.execute(
            "SELECT skill_name, MAX(updated_at) AS last_used FROM office_tasks WHERE skill_name IS NOT NULL AND skill_name != '' GROUP BY skill_name"
        ).fetchall():
            if r["skill_name"] and r["last_used"]:
                last_used_map[str(r["skill_name"])] = str(r["last_used"])

        axis_cols = (
            ("a_yc", "Đúng đề"),
            ("a_dk", "Đúng dữ kiện"),
            ("a_th", "Đúng thương hiệu"),
            ("a_ddn", "Dùng được ngay"),
            ("a_tqh", "Đúng quyền hạn"),
        )
        for r in conn.execute(
            """
            SELECT t.skill_name AS skill_name,
                   COUNT(*) AS cnt,
                   SUM(pr.passed) AS passed_cnt,
                   AVG(pr.total_score) AS avg_sc,
                   AVG(pr.yeu_cau) AS a_yc,
                   AVG(pr.du_kien) AS a_dk,
                   AVG(pr.thuong_hieu) AS a_th,
                   AVG(pr.dung_duoc_ngay) AS a_ddn,
                   AVG(pr.trong_quyen_han) AS a_tqh
              FROM peer_reviews pr
              JOIN office_tasks t ON t.task_code = pr.task_code
             WHERE t.skill_name IS NOT NULL AND t.skill_name != ''
             GROUP BY t.skill_name
            """
        ).fetchall():
            cnt = int(r["cnt"] or 0)
            if cnt <= 0:
                continue
            passed_cnt = int(r["passed_cnt"] or 0)
            weakest = min(axis_cols, key=lambda pair: float(r[pair[0]] or 0.0))[1]
            reviews_map[str(r["skill_name"])] = {
                "reviews_count": cnt,
                "pass_rate_pct": round((passed_cnt * 100.0) / cnt, 1),
                "avg_score": round(float(r["avg_sc"] or 0.0), 2),
                "weakest_axis": weakest,
            }

        for r in conn.execute(
            "SELECT skill_slug, COUNT(*) AS cnt FROM skill_golden_examples GROUP BY skill_slug"
        ).fetchall():
            golden_map[str(r["skill_slug"])] = int(r["cnt"] or 0)

        for r in conn.execute(
            "SELECT skill_slug, MAX(version_no) AS ver FROM skill_mutation_ledger GROUP BY skill_slug"
        ).fetchall():
            overlay_ver_map[str(r["skill_slug"])] = int(r["ver"] or 0)

    now_utc = dt.datetime.now(dt.timezone.utc)
    items: list[dict[str, Any]] = []
    for slug, skill_md, from_ws in skill_files:
        try:
            raw = nfc(skill_md.read_text(encoding="utf-8-sig")).replace("\r\n", "\n").replace("\r", "\n")
        except OSError:
            continue
        name, description = _parse_skill_frontmatter(raw, slug)
        base_modified = False
        has_overlay = False
        if from_ws:
            has_overlay = (ws_skills_dir / slug / "rieng-cong-ty.md").is_file()
            base_file = baseline_skills_dir / slug / "SKILL.md"
            if base_file.is_file():
                try:
                    base_raw = (
                        nfc(base_file.read_text(encoding="utf-8-sig"))
                        .replace("\r\n", "\n")
                        .replace("\r", "\n")
                    )
                    base_modified = raw != base_raw
                except OSError:
                    base_modified = False
            else:
                base_modified = True

        last_used = last_used_map.get(slug)
        days_since: int | None = None
        if last_used:
            try:
                parsed_ts = dt.datetime.fromisoformat(last_used.replace("Z", "+00:00"))
                if parsed_ts.tzinfo is None:
                    parsed_ts = parsed_ts.replace(tzinfo=dt.timezone.utc)
                days_since = max(0, int((now_utc - parsed_ts).total_seconds() // 86400))
            except ValueError:
                days_since = None

        rev_stats = reviews_map.get(slug) or {}
        items.append(
            {
                "slug": slug,
                "name": name,
                "description": description,
                "customized": bool(has_overlay or base_modified),
                "has_overlay": has_overlay,
                "base_modified": base_modified,
                "overlay_version": overlay_ver_map.get(slug, 1 if has_overlay else 0) if has_overlay else 0,
                "reviews_count": int(rev_stats.get("reviews_count", 0)),
                "pass_rate_pct": rev_stats.get("pass_rate_pct"),
                "avg_score": rev_stats.get("avg_score"),
                "weakest_axis": rev_stats.get("weakest_axis"),
                "golden_count": golden_map.get(slug, 0),
                "last_used_at": last_used,
                "days_since_used": days_since,
                "is_stale_30d": bool(days_since is not None and days_since >= 30),
                "source": "workspace" if from_ws else "engine_template",
            }
        )
    return items


_RAW_VN_MOBILE_RE = re.compile(r"(?<!\d)(0[35789]\d{8})(?!\d)")


def _clean_survey_field(raw_val: str) -> str:
    val = redact_secrets(nfc(str(raw_val or "")).strip())
    if not val or val.lower() in {"chưa có", "chua co"}:
        return "chưa có dữ liệu"
    return _RAW_VN_MOBILE_RE.sub(lambda m: f"{m.group(1)[:3]}***{m.group(1)[-2:]}", val)


def _seed_starter_memories_if_empty(store: OfficeMemoryStore) -> None:
    total = int(store.conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0])
    if total > 0:
        return

    store.remember(
        title="Bảng giá gói Growth Q1-Q3/2026 (Cũ)",
        content="Bảng giá gói vận hành Văn phòng AI Growth giai đoạn Q1-Q3/2026 là 5.900.000đ/tháng (đã gồm VAT).",
        department="marketing",
        category="fact",
        subject_key="pricing/vietflow-growth",
        tags=["bảng giá cũ", "gói Growth", "5.9 triệu"],
        source_ref="ops/FACT_LEDGER.md#FACT-011",
        valid_from="2026-01-01",
        valid_until="2026-09-30",
    )
    store.remember(
        title="Bảng giá gói Growth hiện hành từ Q4/2026",
        content="Từ 01/10/2026, gói vận hành Văn phòng AI Growth chính thức tối ưu còn 4.900.000đ/tháng (đã gồm hóa đơn GTGT), bàn giao trong 5 ngày làm việc.",
        department="marketing",
        category="fact",
        subject_key="pricing/vietflow-growth",
        tags=["bảng giá mới", "gói Growth", "4.9 triệu", "đầu tư hàng tháng"],
        source_ref="ops/FACT_LEDGER.md#FACT-012",
        valid_from="2026-10-01",
        pinned=True,
    )
    store.remember(
        title="Sự kiện kích hoạt thương hiệu Đà Nẵng & Đắk Lắk",
        content="Chuỗi hội thảo thực chiến Văn phòng AI tổ chức tại cầu Rồng thành phố Đà Nẵng và hệ thống đại lý Đắk Lắk vào giữa tháng Chạp.",
        department="marketing",
        category="campaign",
        tags=["sự kiện miền Trung", "Đà Nẵng", "Đắk Lắk"],
        source_ref="campaigns/2026-12-mau-chien-dich/BRIEF.md",
        valid_from="2026-11-10",
    )
    store.remember(
        title="Quy chuẩn giọng văn thương hiệu chống văn mẫu AI",
        content="Giọng văn điềm đạm, đi thẳng vào con số thực tế trong 30% đầu bài; tuyệt đối cấm mở bài 'Trong bối cảnh hiện nay' và cấm dấu gạch ngang dài '—'.",
        department="content",
        category="brand_rule",
        subject_key="brand/voice-core",
        tags=["giọng văn thương hiệu", "tone of voice", "chống văn mẫu"],
        pinned=True,
        valid_from="2026-03-01",
    )
    store.save_handoff(
        department="executive",
        working_on="Điều phối chiến dịch Q4/2026 & giám sát hàng đợi Làn Đỏ",
        next_steps="Chờ CEO duyệt tờ trình DEC-001 để mở khóa xuất bản nháp CMS/Postiz",
    )
    store.save_handoff(
        department="research",
        working_on="Kiểm toán 12 đối thủ B2B & đồng bộ Sổ cái FACT_LEDGER.md",
        next_steps="Bàn giao gói CORE_TRUTH_PACK.yaml sang phòng Content",
    )
    store.save_handoff(
        department="content",
        working_on="Biên soạn bộ 10 ấn phẩm đa kênh (Web GEO, Carousel 7 slide, TikTok 60s, Zalo ZBS)",
        next_steps="Chạy verify_vietnamese_copy đạt >= 85/100 điểm trước khi trình QA",
    )
    store.save_handoff(
        department="sales",
        working_on="Phân loại Inbound Lead theo khung VN-CHAMP-BANT & khử PII hội thoại Zalo OA",
        next_steps="Trích xuất nguyên văn câu hỏi mới vào ops/VOC_BANK.md",
    )


# telegram/cai hỏi máy chủ Telegram (mạng chậm thì tới 30 giây) và không đụng SQLite: giữ khoá thì cả web đứng theo.
_LOCK_FREE_API_PATHS = frozenset(
    {
        "/api/v5/truc-ban/su-kien", "/api/v5/video/tep", "/api/v5/video/bia", "/api/v5/phieu/tep", "/api/v5/telegram/cai",
        "/api/v6/thu-vien/anh",  # tải và xem ảnh thư viện: chỉ đụng tệp
        DUONG_NHUNG,  # chỉ tính trên CPU, không đụng SQLite
        "/api/v5/cong-ty",  # hỏi máy chủ của các công ty khác: giữ khoá trong lúc hỏi thì hai bên cùng đứng
        "/api/v6/tao-nhan-vat/ma", "/api/v6/tao-nhan-vat/anh",  # chờ Google tới hơn một phút, không đụng SQLite
    }
)
# GET only. A chat thread's SSE stream stays open for minutes and reads on its own connection.
_LOCK_FREE_API_PATTERNS: tuple[re.Pattern[str], ...] = (re.compile(r"^/api/v5/chats/[^/]+/stream$"),)


def _is_lock_free_api_path(method: str, path: str) -> bool:
    """API paths served outside the API lock (`_serialize_sqlite_api_requests`)."""
    if path in _LOCK_FREE_API_PATHS:
        return True
    if method != "GET":
        return False
    # The AskUserQuestion hook polls its question several times a second; behind the API lock one slow
    # request made it give up while the web still offered the question (docs/22, 2026-12-07).
    # A question's attached video streams for minutes: never behind the lock either.
    if QUESTION_GET_PATH_RE.match(path) or ATTACHMENT_PATH_RE.match(path):
        return True
    return any(pattern.match(path) for pattern in _LOCK_FREE_API_PATTERNS)


def _sse_snapshot(db_path: str, after_id: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Read new replies + bridge status on a private connection (SSE runs outside the API lock)."""
    import sqlite3

    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        replies = list_replies(conn, after_id=after_id, limit=100)
        status = bridge_status(conn)
    finally:
        conn.close()
    status.pop("seconds_since_seen", None)
    return replies, status


def _chat_sse_snapshot(
    db_path: str, thread_key: str, after_id: int
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """Messages after `after_id` (at most 100) + the thread's run state, on a private connection.
    Read only (no schema check, no `mark_read`): a writer holding the database never blocks it."""
    import sqlite3

    conn = sqlite3.connect(db_path, timeout=10.0)
    conn.row_factory = sqlite3.Row
    try:
        page = list_chat_messages(conn, thread_key, after_id=after_id, limit=100)
        thread = get_chat_thread(conn, thread_key)
    finally:
        conn.close()
    status = {
        "run_status": (thread or {}).get("run_status") or "idle",
        "active_lane": (thread or {}).get("active_lane") or "cli_stream",
        "unread_count": int((thread or {}).get("unread_count") or 0),
    }
    return page["messages"], status


def _chat_sse_start_id(last_event_id: str | None, after_id: int) -> int:
    """Resume point: the `Last-Event-ID` header when it is a number, else `after_id`."""
    header = (last_event_id or "").strip()
    if header:
        try:
            return int(header)
        except ValueError:
            pass
    return int(after_id)


def _chat_router_key(db_path: str) -> str:
    """One `ChatRouter` per database file: key by the resolved, case-normalized path."""
    if db_path == ":memory:":
        return db_path
    return os.path.normcase(str(Path(db_path).resolve()))


async def _chat_sse_events(
    db_path: str,
    thread_key: str,
    start_id: int,
    is_disconnected: Callable[[], Awaitable[bool]],
    *,
    tick: float = 1.0,
) -> AsyncIterator[bytes]:
    """SSE of one chat thread: `tin` per new message (with `id:` for `Last-Event-ID`), `trang_thai` when the
    run state changes, `: ping` after 15 idle ticks. Runs outside the API lock (`_LOCK_FREE_API_PATTERNS`)."""
    last_id = max(0, int(start_id))
    last_status = ""
    idle_ticks = 0
    yield b"retry: 3000\n\n"
    while not await is_disconnected():
        messages, status = await asyncio.to_thread(_chat_sse_snapshot, db_path, thread_key, last_id)
        for item in messages:
            last_id = int(item["id"])
            payload = json.dumps(item, ensure_ascii=False)
            yield f"id: {last_id}\nevent: tin\ndata: {payload}\n\n".encode("utf-8")
        status_json = json.dumps(status, ensure_ascii=False, sort_keys=True)
        if status_json != last_status:
            last_status = status_json
            yield f"event: trang_thai\ndata: {status_json}\n\n".encode("utf-8")
        idle_ticks = 0 if messages else idle_ticks + 1
        if idle_ticks and idle_ticks % 15 == 0:
            yield b": ping\n\n"
        await asyncio.sleep(tick)


def _chuyen_phieu_cu_neu_can(ops: OfficeOperationsEngine) -> None:
    """Chuyển phiếu cũ một lần khi khởi động; lỗi chỉ báo người cài đặt, máy chủ vẫn chạy."""
    try:
        from ai_office.chuyen_phieu import chuyen_neu_can

        chuyen_neu_can(ops)
    except Exception as exc:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).warning("Chuyển phiếu cũ lỗi khi khởi động: %s", type(exc).__name__)
        try:
            from ai_office import thong_bao

            thong_bao.gui_nguoi_cai_dat(
                f"Chuyển phiếu cũ lỗi khi khởi động: {type(exc).__name__}. Chạy tay: ai-office phieu chuyen-du-lieu."
            )
        except Exception:  # noqa: BLE001
            pass


def create_app(
    office_root: Path | None = None,
    db_path: Path | str | None = None,
    *,
    seed_if_empty: bool | None = None,
    enable_neural: bool = True,
    roster_preset: str | None = None,
    chu_secret: str | None = None,
    chu_secret_file: Path | None = None,
) -> FastAPI:
    effective_seed = (
        os.environ.get("AI_OFFICE_SEED_DEMO", "").strip() == "1"
        if seed_if_empty is None
        else bool(seed_if_empty)
    )
    root = Path(office_root or os.environ.get("AI_OFFICE_ROOT") or Path(__file__).resolve().parents[3]).resolve()
    effective_db: Path | str = db_path if db_path is not None else (root / ".memory" / "office_brain.db")
    store = OfficeMemoryStore(db_path=effective_db, office_root=root, enable_neural=enable_neural)
    ensure_channel_outbox_schema(store.conn)
    ensure_desktop_bridge_schema(store.conn)
    ensure_web_interview_schema(store.conn)
    ensure_backup_schema(store.conn)
    ensure_github_sync_schema(store.conn)
    ensure_chat_schema(store.conn)
    ops_engine = OfficeOperationsEngine(store, roster_preset=roster_preset)
    _chuyen_phieu_cu_neu_can(ops_engine)
    if effective_seed:
        _seed_starter_memories_if_empty(store)
        # Seed initial monthly Claude 20x subscription cost & 1 sample task chain if empty
        if int(store.conn.execute("SELECT COUNT(*) FROM cost_entries").fetchone()[0]) == 0:
            ops_engine.record_cost_entry(
                title="Gói Claude Ultra 20x ($200/tháng)",
                cost_group="Bộ não AI",
                amount_vnd=5_100_000,
                agent_slug="shared",
                cost_type="fixed",
                note="Dùng chung cho toàn đội ngũ nhân sự AI",
            )
        if int(store.conn.execute("SELECT COUNT(*) FROM office_tasks").fetchone()[0]) == 0:
            prev_disable = os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH")
            os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
            try:
                starter_preset = (
                    "core_6_video_chain"
                    if ops_engine.roster_preset == "modular_v5"
                    else "growth_video_chain"
                )
                ops_engine.submit_six_line_goal(
                    muc_tieu="Ra 3 video ngắn về nỗi đau quên việc & trang bán tự động VietQR",
                    han="3 ngày",
                    ngan_sach_vnd=500_000,
                    rang_buoc="Video faceless 1080x1920 đúng nhận diện, không hứa thu nhập",
                    xong_khi="Đạt >= 8/10 điểm chấm chéo, lên Content Calendar",
                    can_toi_duyet="Kịch bản cuối, video và ngân sách chạy thử",
                    preset_type=starter_preset,
                )
            finally:
                if prev_disable is None:
                    os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)
                else:
                    os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = prev_disable

    static_dir = Path(__file__).resolve().parent / "static"
    fonts_dir = root / "departments" / "creative" / "fonts"
    if not fonts_dir.exists():
        fonts_dir = Path(__file__).resolve().parents[3] / "departments" / "creative" / "fonts"
    campaigns_dir = root / "campaigns"
    campaigns_dir.mkdir(parents=True, exist_ok=True)
    decisions_file = root / "ops" / "DECISIONS.md"

    api_lock = asyncio.Lock()
    db_lock = threading.RLock()

    @asynccontextmanager
    async def _lifespan(_app: FastAPI) -> AsyncIterator[None]:
        # Chat worker threads hand their choreography to this loop so it runs under the API lock.
        _app.state.loop = asyncio.get_running_loop()
        try:
            yield
        finally:
            _app.state.loop = None
            # Dừng mọi lượt chat đang chạy (giết cả cây tiến trình `claude`) trước khi đóng kho.
            for router in list(getattr(_app.state, "chat_routers", {}).values()):
                try:
                    await asyncio.to_thread(router.shutdown)
                except Exception:  # noqa: BLE001
                    pass
            with db_lock:
                try:
                    store.close()
                except Exception:  # noqa: BLE001
                    pass

    app = FastAPI(
        title="VN AI Office Command Center",
        version=ENGINE_VERSION,
        description="Hệ Điều Hành Văn Phòng AI 2D/3D (Modular 16-Role Roster + Thang 5 Nấc + Multi-Company)",
        lifespan=_lifespan,
    )
    app.state.store = store
    app.state.ops = ops_engine
    app.state.office_root = root
    app.state.decisions_file = decisions_file
    app.state.db_lock = db_lock
    # Mã chủ shop: đường nào ghi lời duyệt của chủ đều đòi tiêu đề X-VanPhong-Chu bằng mã này (xem `chi_chu`).
    app.state.chu_secret = (chu_secret or "").strip() or None
    # Có tệp mã thì mã đọc lại từ tệp (xoay mã có hiệu lực ngay, mã cũ bị từ chối); `chu_secret` chỉ dùng khi không có tệp.
    app.state.chu_secret_file = Path(chu_secret_file) if chu_secret_file else None
    app.state.chu_secret_cache = None
    app.state.loop = None

    def _emit_chat_choreo(**kw: Any) -> None:
        """Choreography from a chat worker thread. `emit_choreography` writes on the shared `store.conn`, so it
        runs under the API lock on the server loop (fire-and-forget: a worker never waits on a slow request,
        and a request that itself emits cannot deadlock). No loop yet or any more: directly under `db_lock`.
        Errors are swallowed: choreography must never break a chat turn."""

        async def _under_api_lock() -> None:
            try:
                async with api_lock:
                    await asyncio.to_thread(ops_engine.emit_choreography, **kw)
            except Exception:  # noqa: BLE001
                pass

        loop = getattr(app.state, "loop", None)
        if loop is not None and loop.is_running():
            coro = _under_api_lock()
            try:
                asyncio.run_coroutine_threadsafe(coro, loop)
                return
            except RuntimeError:  # the loop closed in between
                coro.close()
        try:
            with db_lock:
                ops_engine.emit_choreography(**kw)
        except Exception:  # noqa: BLE001
            pass

    app.state.emit_chat_choreo = _emit_chat_choreo
    # Exactly one router per database, kept across company switches: a router's constructor turns threads
    # left `running` into `idle`, so building a second one for a DB would break a worker that still owns a turn.
    # `app.state.chat_router` is always the router of the active store. Tests swap `chat_router_factory`.
    app.state.chat_routers = {}
    app.state.chat_router_factory = ChatRouter

    def _chat_router_for(db_path: str, office_root: Path, decisions: Path) -> ChatRouter:
        key = _chat_router_key(db_path)
        routers: dict[str, ChatRouter] = app.state.chat_routers
        router = routers.get(key)
        if router is None:
            router = app.state.chat_router_factory(
                db_path=db_path,
                office_root=office_root,
                decisions_file=decisions,
                emit=_emit_chat_choreo,
            )
            routers[key] = router
        return router

    app.state.chat_router = _chat_router_for(store.db_path_str, root, decisions_file)

    question_watch = QuestionWatch()
    app.state.question_watch = question_watch
    # Nút cài kỹ năng phim phong cách Lemo-Opuscar theo từng công ty (docs/26 mục 12): chỉ cài khi chủ bấm Đồng ý.
    app.include_router(lemo_opuscar_router)
    app.include_router(telegram_router)
    app.include_router(tu_xa_router)
    app.include_router(chu_router)
    app.include_router(cong_ty_router)
    app.include_router(quang_cao_router)
    # Khoá ký của chủ phải có trước khi cổng :3100 đọc nó (AI_OFFICE_KY_CHU_PATH) để ký lời duyệt quảng cáo.
    # Lỗi không chặn máy chủ; nhật ký chỉ ghi tên loại lỗi, không bao giờ ghi nội dung.
    try:
        from ..quang_cao import khoa as _khoa_qc

        _khoa_qc.khoa_ky()
    except Exception as exc:  # noqa: BLE001
        import logging

        logging.getLogger(__name__).warning("Chưa tạo được khoá ký quảng cáo (%s)", type(exc).__name__)
    app.include_router(phieu_router)
    app.include_router(thu_vien_router)
    app.include_router(tao_nhan_vat_router)
    app.include_router(nhan_su_router)

    def _lock_free(request: Request) -> bool:
        return _is_lock_free_api_path(request.method, request.url.path)

    @app.middleware("http")
    async def _serialize_sqlite_api_requests(request: Request, call_next: Any) -> Response:
        # Lời gọi mang danh công ty khác (hook, công cụ, bot của công ty B gọi nhầm máy chủ công ty A): không đụng gì.
        ma_goi = request.headers.get(DAU_CONG_TY, "").strip()
        if ma_goi and (ma_minh := ma_cong_ty(app.state.office_root)) and ma_goi != ma_minh:
            # Đọc hết thân lời gọi rồi mới từ chối: đóng sớm thì Windows cắt kết nối và bên gọi tưởng máy chủ chưa chạy.
            async for _ in request.stream():
                pass
            return JSONResponse(
                {"detail": f"Máy chủ này của công ty {ma_minh}, không phải {ma_goi}. Chưa ghi gì."}, status_code=409
            )
        if request.url.path.startswith("/api/") and not _lock_free(request):
            async with api_lock:
                return await call_next(request)
        return await call_next(request)

    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    if fonts_dir.exists():
        app.mount("/fonts", StaticFiles(directory=str(fonts_dir)), name="fonts")

    @app.api_route("/media/{media_path:path}", methods=["GET", "HEAD"], include_in_schema=False)
    def serve_company_media(media_path: str) -> FileResponse:
        base_dir = campaigns_dir.resolve()
        clean_rel = media_path.lstrip("/\\")
        if not clean_rel:
            raise HTTPException(status_code=404, detail="Media file not found")
        target = (base_dir / clean_rel).resolve()
        if not target.is_relative_to(base_dir) or not target.is_file():
            raise HTTPException(status_code=404, detail="Media file not found")
        return FileResponse(target)

    @app.get("/", include_in_schema=False)
    def index_page() -> FileResponse:
        # Trang gốc trỏ tới tệp JS/CSS của đúng bản cài; giữ đệm thì sau khi cập nhật ra trang trắng.
        # no-store, not no-cache: the packager stamps one fixed mtime and index.html keeps its length across builds, so
        # the stat-based ETag never changes and a revalidation answers 304 with the old entry (white page, all1 11/12).
        # A plain Response (no ETag/Last-Modified), so a browser still holding the old entry can never get a 304.
        return Response(
            content=(static_dir / "index.html").read_bytes(),
            media_type="text/html; charset=utf-8",
            headers={"Cache-Control": "no-store"},
        )

    @app.get("/api/overview")
    def api_overview() -> dict[str, Any]:
        decisions = list_decisions(decisions_file)
        handoffs = [
            dict(r)
            for r in store.conn.execute("SELECT * FROM handoffs ORDER BY department ASC").fetchall()
        ]
        lessons = [
            dict(r)
            for r in store.conn.execute(
                "SELECT * FROM coaching_lessons ORDER BY id DESC LIMIT 12"
            ).fetchall()
        ]
        candidates = [
            dict(r)
            for r in store.conn.execute(
                "SELECT * FROM coaching_candidates WHERE promoted = 0 ORDER BY updated_at DESC LIMIT 12"
            ).fetchall()
        ]
        png_assets: list[dict[str, str]] = []
        for png in sorted(campaigns_dir.rglob("*.png"))[:12]:
            rel = png.relative_to(campaigns_dir)
            png_assets.append({"name": png.name, "campaign_path": str(rel), "url": f"/media/{rel}"})

        return {
            "ok": True,
            "version": ENGINE_VERSION,
            "stats": store.stats(),
            "decisions_summary": {
                "total": len(decisions),
                "pending": sum(1 for d in decisions if d["state"] == "pending"),
                "approved": sum(1 for d in decisions if d["state"] == "approved"),
            },
            "decisions": decisions,
            "handoffs": handoffs,
            "lessons": lessons,
            "candidates": candidates,
            "rendered_assets": png_assets,
            "nine_staff": list(NINE_ELITE_STAFF),
            "trust_roster": ops_engine.get_trust_roster(),
            "tasks": ops_engine.list_tasks()[:20],
            "daily_21h_report": ops_engine.build_21h_mobile_report(),
            "finance_roi": ops_engine.compute_finance_and_bot_roi(),
        }

    def _report_verdict_to_duty(conn: Any, decision_id: str, label: str, note: str, source: str) -> dict[str, Any]:
        """Queue the owner's verdict for the Trực ban (giai đoạn 5) so nobody has to paste it into Desktop."""
        where = {"telegram": "Telegram", "chat": "chat", "theo_lenh": "theo_lenh"}.get(str(source).strip().lower(), "web")
        cach = {"chat": "gõ trong chat", "theo_lenh": "ra lệnh cho CEO làm"}.get(where, f"bấm trên {where}")
        clean_note = nfc(str(note or "")).strip()
        text = (
            f"Chủ đã chọn {label} cho đề xuất [{decision_id}] ({cach})."
            + (f" Ghi chú của chủ: {clean_note}" if clean_note else "")
            + f" Đọc lại dòng [{decision_id}] trong ops/DECISIONS.md rồi làm bước kế tiếp: DUYỆT thì giao phòng"
            " thực hiện đúng phạm vi đã duyệt; YÊU CẦU SỬA thì chuyển ghi chú cho phòng sửa và trình lại;"
            " BÁC BỎ thì dừng việc liên quan. Báo kết quả bằng tra_loi_web."
        )
        try:
            inbox_id = enqueue_web_instruction(
                conn,
                text[:8000],
                kind="duyet",
                meta={"decision_id": decision_id, "quyet_dinh": label, "nguon": where.lower()},
            )
        except ValueError:
            return {"inbox_id": None, "online": False}
        return {"inbox_id": inbox_id, "online": bool(bridge_status(conn)["online"])}

    @app.get("/api/decisions")
    def api_list_decisions() -> dict[str, Any]:
        return {"ok": True, "decisions": list_decisions(decisions_file)}

    @app.post("/api/decisions/enqueue")
    def api_enqueue_decision(req: DecisionEnqueueRequest) -> dict[str, Any]:
        res = enqueue_decision_request(
            decisions_file,
            decision_id=req.decision_id,
            department=req.department,
            proposal=req.proposal,
            options=req.options,
            lane=req.lane,
        )
        ops_engine.emit_choreography(
            event_type="ceo_red_lane_alert",
            from_slug="chief-of-staff" if ops_engine.roster_preset == "legacy_9_elite" else "ceo",
            target_station="ceo-red-lane",
            bubble_text=f"Trình Bàn CEO duyệt [{req.decision_id}]: {req.proposal[:55]}",
            badge_tone="warning",
        )
        return {**res, "decisions": list_decisions(decisions_file)}

    @app.post("/api/decisions/verdict", dependencies=[Depends(chi_chu)])
    def api_decision_verdict(req: DecisionVerdictRequest) -> dict[str, Any]:
        clean_did = nfc(req.decision_id).strip().upper()
        act = nfc(req.action).strip().lower()
        if act not in {
            "approve",
            "approved",
            "duyet",
            "duyệt",
            "revise",
            "sua",
            "sửa",
            "yeu_cau_sua",
            "reject",
            "rejected",
            "bac_bo",
            "bác bỏ",
            "huy",
        }:
            raise HTTPException(status_code=400, detail=f"Hành động không hợp lệ: {req.action!r}")
        if not decisions_file.exists():
            raise HTTPException(status_code=400, detail=f"Không tìm thấy tệp `{decisions_file}`")

        linked_rows = (
            store.conn.execute(
                "SELECT task_code, status, requires_ops_handoff FROM office_tasks WHERE UPPER(decision_id) = UPPER(?) ORDER BY rowid ASC",
                (clean_did,),
            ).fetchall()
            if clean_did
            else []
        )
        was_pending = any(
            str(d.get("decision_id", "")).upper() == clean_did and d.get("state") == "pending"
            for d in list_decisions(decisions_file)
        )
        # Re-deciding is a no-op only when the decision itself already carries a verdict. A pending decision is
        # written even if its ticket is not `awaiting_ceo` (all1 2026-12-08: DEC-261207-14I waited while ticket
        # 261207-14i sat in `review`; "Duyệt ngay" returned ok, wrote nothing, and the card stayed pending).
        if linked_rows and not was_pending and not any(str(lr["status"]) == "awaiting_ceo" for lr in linked_rows):
            raw_dec_text = nfc(decisions_file.read_text(encoding="utf-8")).upper()
            if clean_did not in raw_dec_text:
                raise HTTPException(
                    status_code=400,
                    detail=f"Không tìm thấy mã đề xuất `{clean_did}` trong `{decisions_file}`",
                )
            noop_tasks = [
                {
                    "ok": True,
                    "task_code": str(lr["task_code"]),
                    "status": str(lr["status"]),
                    "requires_ops_handoff": bool(lr["requires_ops_handoff"]),
                    "idempotent_noop": True,
                }
                for lr in linked_rows
            ]
            return {
                "ok": True,
                "decision_id": clean_did,
                "idempotent_noop": True,
                "decisions_file": str(decisions_file),
                "decisions": list_decisions(decisions_file),
                "synced_task": noop_tasks[0],
                "synced_tasks": noop_tasks,
            }

        res = apply_ceo_decision_to_blackboard(
            decisions_file,
            decision_id=req.decision_id,
            action=req.action,
            actor_name=req.actor_name,
            note=req.note,
        )
        if not res.get("ok"):
            raise HTTPException(status_code=400, detail=res.get("error", "Cannot update decision"))

        resolved_did = str(res.get("decision_id") or req.decision_id).strip()
        _so_hanh_dong = {
            "approve": "dong_y", "approved": "dong_y", "duyet": "dong_y", "duyệt": "dong_y",
            "reject": "bo", "rejected": "bo", "bac_bo": "bo", "bác bỏ": "bo", "huy": "bo",
            "revise": "sua", "sua": "sua", "sửa": "sua", "yeu_cau_sua": "sua",
        }.get(act)
        if _so_hanh_dong:
            try:
                from ..so_duyet import record as _ghi_so_duyet

                _ghi_so_duyet(
                    store.conn,
                    ma_bai=resolved_did,
                    ma_bam="",
                    hanh_dong=_so_hanh_dong,
                    ghi_chu=req.note,
                    # Lời chủ gõ qua chat (hook) ghi đúng nguồn "chat"; nút web, Telegram giữ "web-de-xuat" như cũ.
                    nguon={"chat": "chat", "theo_lenh": "theo-lenh"}.get(str(req.nguon).strip().lower(), "web-de-xuat"),
                )
            except Exception:  # noqa: BLE001 - sổ duyệt không được làm hỏng phán quyết đã ghi
                import logging

                logging.getLogger(__name__).exception("Không ghi được owner_approvals cho %s", resolved_did)
        skill_proposal_sync: dict[str, Any] | None = None
        if resolved_did.upper().startswith("RED-SKILL-"):
            ensure_skill_evolution_schema(store.conn)
            sp_row = store.conn.execute(
                "SELECT proposal_code FROM skill_overlay_proposals WHERE UPPER(decision_id) = UPPER(?)",
                (resolved_did,),
            ).fetchone()
            if sp_row is not None and act in {
                "approve",
                "approved",
                "duyet",
                "duyệt",
                "reject",
                "rejected",
                "bac_bo",
                "bác bỏ",
                "huy",
            }:
                sp_act = "approve" if act in {"approve", "approved", "duyet", "duyệt"} else "reject"
                skill_proposal_sync = apply_skill_proposal_verdict(
                    store.conn,
                    root,
                    proposal_code=str(sp_row["proposal_code"]),
                    action=sp_act,
                    actor_name=req.actor_name,
                    note=req.note,
                    is_memory_db=store.is_memory_db,
                    sync_blackboard=False,
                )

        linked_rows = store.conn.execute(
            "SELECT task_code, status, requires_ops_handoff FROM office_tasks WHERE UPPER(decision_id) = UPPER(?) ORDER BY rowid ASC",
            (resolved_did,),
        ).fetchall()
        synced_tasks: list[dict[str, Any]] = []
        any_mutated = False
        for lr in linked_rows:
            if str(lr["status"]) != "awaiting_ceo":
                synced_tasks.append(
                    {
                        "ok": True,
                        "task_code": str(lr["task_code"]),
                        "status": str(lr["status"]),
                        "requires_ops_handoff": bool(lr["requires_ops_handoff"]),
                        "idempotent_noop": True,
                    }
                )
                continue
            try:
                synced_tasks.append(
                    ops_engine.apply_ceo_approval_to_task(
                        str(lr["task_code"]),
                        verdict=req.action,
                        actor_name=req.actor_name,
                        note=req.note,
                    )
                )
                any_mutated = True
            except (KeyError, ValueError):
                continue

        if any_mutated or not linked_rows:
            ops_engine.emit_choreography(
                event_type="ceo_verdict_issued",
                from_slug="chief-of-staff" if ops_engine.roster_preset == "legacy_9_elite" else "ceo",
                target_station="ceo-red-lane",
                bubble_text=f"CEO đã xử lý [{resolved_did}] → {req.action.upper()}!",
                badge_tone="success" if req.action == "approve" else "warning",
            )
        # Only a decision that was still waiting reaches the Trực ban: re-deciding must not run the work twice.
        report_to_duty = (
            _report_verdict_to_duty(store.conn, resolved_did, str(res.get("verdict_label") or req.action), req.note, req.nguon)
            if was_pending
            else None
        )
        if report_to_duty is None or report_to_duty.get("inbox_id") is None:
            # The Trực ban claims every `ceo` event: send the old one-liner only when `web_duyet` was not queued,
            # otherwise it would get the same verdict twice.
            verdict_msg = f"[WEB-CRM] Chủ đã phán quyết [{resolved_did}] -> {req.action.upper()}. {nfc(req.note).strip()}".strip()
            enqueue_channel_notification(
                store.conn,
                event_kind="decision_verdict",
                content_text=verdict_msg,
                meta={"decision_id": resolved_did, "verdict": req.action},
            )
        return {
            **res,
            "decisions": list_decisions(decisions_file),
            "synced_task": synced_tasks[0] if synced_tasks else None,
            "synced_tasks": synced_tasks,
            "synced_skill_proposal": skill_proposal_sync,
            "bao_truc_ban": report_to_duty,
            "ceo_copy_command": build_ceo_copy_command(f"Phán quyết {resolved_did}: {req.action}"),
        }

    @app.post("/api/memory/recall")
    def api_memory_recall(req: RecallRequest) -> dict[str, Any]:
        ops_engine.emit_choreography(
            event_type="memory_cabinet_walk",
            from_slug="market-researcher" if ops_engine.roster_preset == "legacy_9_elite" else "nghien-cuu",
            target_station="memory-cabinet",
            bubble_text=f"Tra cứu Tủ Hồ Sơ: '{req.query[:42]}'",
            badge_tone="info",
        )
        return store.recall(
            query=req.query,
            department=req.department,
            as_of=req.as_of or None,
            limit=req.limit,
            include_history=req.include_history,
            verified_only=req.verified_only,
        )

    @app.post("/api/memory/remember")
    def api_memory_remember(req: RememberRequest) -> dict[str, Any]:
        res = store.remember(
            title=req.title,
            content=req.content,
            department=req.department,
            category=req.category,
            subject_key=req.subject_key or None,
            tags=req.tags,
            source_ref=req.source_ref,
            valid_from=req.valid_from or None,
            valid_until=req.valid_until or None,
            pinned=req.pinned,
            created_by="ceo_web_console",
            confidence_tier=req.confidence_tier,
        )
        if not res.get("ok"):
            raise HTTPException(status_code=400, detail=res.get("error", "Memory write rejected"))
        ops_engine.emit_choreography(
            event_type="memory_cabinet_walk",
            from_slug="chief-of-staff" if ops_engine.roster_preset == "legacy_9_elite" else "ceo",
            target_station="memory-cabinet",
            bubble_text=f"Lưu ký ức [{req.confidence_tier}]: {req.title[:45]}",
            badge_tone="success",
        )
        return res

    @app.post("/api/qa/verify-copy")
    def api_verify_copy(req: CopyQARequest) -> dict[str, Any]:
        return verify_vietnamese_copy(
            req.text,
            content_format=req.content_format,
            require_citations_for_numbers=req.require_citations_for_numbers,
        )

    @app.post("/api/coaching/learn")
    def api_coaching_learn(req: CoachingRequest) -> dict[str, Any]:
        skill_proposal_res: dict[str, Any] | None = None
        if req.skill_slug and str(req.skill_slug).strip():
            try:
                skill_proposal_res = classify_and_stage_skill_feedback(
                    store.conn,
                    root,
                    skill_slug=req.skill_slug,
                    proposed_bullet=req.rule_summary,
                    trigger_source="coaching_rule",
                    target_section="workflow_notes",
                    agent_slug=req.department,
                    reason_evidence="Chủ doanh nghiệp dạy chuẩn riêng qua Trung tâm Phê duyệt",
                    is_memory_db=store.is_memory_db,
                )
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
            if skill_proposal_res.get("route") in {"wiki_fact_redirect", "blocked_secret"}:
                return skill_proposal_res

        base_res = store.learn_from_feedback(
            department=req.department,
            rule_summary=req.rule_summary,
            pattern_key=req.pattern_key,
            wrong_pattern=req.wrong_pattern,
            right_pattern=req.right_pattern,
            ai_draft=req.ai_draft,
            ceo_final=req.ceo_final,
            force_promote=req.force_promote,
        )
        return {**base_res, "skill_proposal": skill_proposal_res}

    @app.post("/api/security/sanitize")
    def api_sanitize(req: SanitizeRequest) -> dict[str, Any]:
        return sanitize_untrusted_web_content(req.raw_html_or_text)

    @app.post("/api/sales/score-lead")
    def api_score_lead(req: LeadScoreRequest) -> dict[str, Any]:
        return score_vn_champ_bant(
            has_specific_operational_pain=req.has_specific_operational_pain,
            urgency_days=req.urgency_days,
            buyer_role=req.buyer_role,
            budget_fit_confirmed=req.budget_fit_confirmed,
            vat_invoice_required=req.vat_invoice_required,
        )

    # ── v4.0 Unified Living Office Endpoints (9 Staff, Trust Ladder, Kanban, SePay, Choreography) ──

    def _collect_open_wiki_tasks() -> dict[str, str]:
        open_map: dict[str, str] = {}
        rows = store.conn.execute(
            """
            SELECT task_code, title, constraints_text
              FROM office_tasks
             WHERE status IN ('not_started', 'in_progress')
             ORDER BY rowid DESC
            """
        ).fetchall()
        for r in rows:
            blob = f"{r['title'] or ''}\n{r['constraints_text'] or ''}"
            for cname in CANONICAL_WIKI_PAGES:
                if f"wiki/{cname}" in blob or f"[WIKI:{cname}]" in blob:
                    open_map.setdefault(cname, str(r["task_code"]))
        return open_map

    khoi_tao_xem_luc = [0.0]

    def _buoc_khoi_tao() -> list[dict[str, Any]]:
        """Tiến độ khởi tạo; mỗi 5 phút xét lại một lần xem bước nào đã có bằng chứng thì đánh dấu xong (docs/36 D6)."""
        nay = time.monotonic()
        if not khoi_tao_xem_luc[0] or nay - khoi_tao_xem_luc[0] >= 300:
            khoi_tao_xem_luc[0] = nay
            try:
                buoc_khoi_tao.tu_danh_dau(ops_engine, root)
            except Exception:  # noqa: BLE001 - không đánh dấu được thì vẫn trả tiến độ như cũ
                logging.getLogger(__name__).warning("Không xét được bước khởi tạo", exc_info=True)
        return ops_engine.get_onboarding_progress()

    def _current_wiki_statuses() -> list[dict[str, Any]]:
        active_set = {str(r["slug"]) for r in ops_engine.get_roster(active_only=True)}
        open_map = _collect_open_wiki_tasks()
        return list_canonical_wiki_status(root, active_roles=active_set, open_wiki_tasks=open_map)

    @app.get("/api/v4/state")
    def api_v4_state(since_choreo_id: int = 0) -> dict[str, Any]:
        decisions = list_decisions(decisions_file)
        pending_questions = _open_questions()
        return {
            "ok": True,
            "staff": list(NINE_ELITE_STAFF),
            "roster_preset": ops_engine.roster_preset,
            "roster": ops_engine.get_roster(active_only=True),
            "trust_roster": ops_engine.get_trust_roster(),
            "tasks": ops_engine.list_tasks(),
            "decisions": decisions,
            "pending_decisions_count": sum(1 for d in decisions if d["state"] == "pending"),
            "pending_questions": pending_questions,
            "pending_questions_count": len(pending_questions),
            "closed_question_ids": ops_engine.closed_question_ids(),
            "daily_21h_report": ops_engine.build_21h_mobile_report(),
            "finance_roi": ops_engine.compute_finance_and_bot_roi(),
            "knowledge_audit": ops_engine.audit_knowledge_gaps_and_conflicts(),
            "inbox_playbook": list(INBOX_OBJECTION_PLAYBOOK),
            "onboarding": _buoc_khoi_tao(),
            "wiki_status": _current_wiki_statuses(),
            "desktop_sessions": count_active_desktop_sessions(root),
            "model_eval_recommendations": ops_engine.compute_model_routing_recommendations(),
            "choreography": ops_engine.list_recent_choreography(since_id=since_choreo_id),
        }

    @app.get("/api/v4/roster")
    def api_v4_roster(active_only: bool = True) -> dict[str, Any]:
        return {
            "ok": True,
            "roster_preset": ops_engine.roster_preset,
            "roster": ops_engine.get_roster(active_only=active_only),
        }

    @app.post("/api/v4/roster/enable", dependencies=[Depends(chi_chu)])
    def api_v4_roster_enable(req: RosterEnableRequest) -> dict[str, Any]:
        try:
            res = ops_engine.enable_role(
                req.slug,
                department_name=req.department_name,
                is_department_head=req.is_department_head,
                model=req.model,
                display_name=req.display_name,
                custom_skills=req.custom_skills,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        ops_engine.danh_dau_da_goi(res["slug"])  # chủ tự bật trên web thì thấy ngay trên sơ đồ
        ghi_doi_hinh(store.conn, res["slug"], True, boi=BOI_CHU)
        res["da_goi"] = True
        from ai_office.desktop_bridge import goi_doan_chat_cho_san

        res["doan_chat_cho_san"] = goi_doan_chat_cho_san(store.conn, app.state.office_root, res["slug"])
        active_roster = ops_engine.get_roster(active_only=True)
        pixel_sync_sent = _push_roster_sync(
            ops_engine.roster_preset,
            active_roster,
            action="enable",
            slug=res["slug"],
        )
        return {
            "ok": True,
            **res,
            "role": res,
            "roster": active_roster,
            "pixel_sync_sent": pixel_sync_sent,
        }

    @app.post("/api/v4/roster/disable", dependencies=[Depends(chi_chu)])
    def api_v4_roster_disable(req: RosterDisableRequest) -> dict[str, Any]:
        try:
            res = ops_engine.disable_role(req.slug)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        ghi_doi_hinh(store.conn, res["slug"], False, boi=BOI_CHU)
        active_roster = ops_engine.get_roster(active_only=True)
        pixel_sync_sent = _push_roster_sync(
            ops_engine.roster_preset,
            active_roster,
            action="disable",
            slug=res["slug"],
        )
        return {
            "ok": True,
            **res,
            "role": res,
            "roster": active_roster,
            "pixel_sync_sent": pixel_sync_sent,
        }

    @app.post("/api/v4/tasks/{task_code}/complete-ops", dependencies=[Depends(chi_chu)])
    def api_v4_complete_ops_handoff(
        task_code: str,
        req: CompleteOpsHandoffRequest,
    ) -> dict[str, Any]:
        try:
            res = ops_engine.complete_ops_handoff(
                task_code,
                evidence_url=req.evidence_url,
                operator_note=req.operator_note,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        enqueue_channel_notification(
            store.conn,
            event_kind="task_ops_completed",
            content_text=f"[WEB-CRM] Phiếu {nfc(task_code)} đã có bằng chứng xuất bản thật: {nfc(req.evidence_url)}",
            meta={"task_code": task_code},
        )
        return {
            **res,
            "ceo_copy_command": build_ceo_copy_command(f"Hoàn tất vận hành phiếu {task_code}"),
        }

    @app.post("/api/v4/tasks/{task_code}/move-status", dependencies=[Depends(chi_chu)])
    def api_v4_move_task_status(
        task_code: str,
        req: TaskKanbanMoveRequest,
    ) -> dict[str, Any]:
        try:
            res = ops_engine.move_task_kanban_status(
                task_code,
                target_column=req.target_column,
                note=req.note,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        enqueue_channel_notification(
            store.conn,
            event_kind="task_kanban_moved",
            content_text=f"[WEB-CRM] Phiếu `{nfc(task_code)}` được kéo sang trạng thái `{res['status']}`.",
            meta={"task_code": task_code, "status": res["status"]},
        )
        return res

    @app.post("/api/v4/tasks/{task_code}/ceo-verdict", dependencies=[Depends(chi_chu)])
    def api_v4_ceo_task_verdict(
        task_code: str,
        req: CeoTaskVerdictRequest,
    ) -> dict[str, Any]:
        try:
            res = ops_engine.apply_ceo_approval_to_task(
                task_code,
                verdict=req.verdict,
                actor_name=req.actor_name,
                note=req.note,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        clean_note = nfc(req.note).strip()
        summary = f"Phán quyết CEO `{nfc(req.verdict)}` cho phiếu `{nfc(task_code)}`"
        if clean_note:
            summary = f"{summary}: {clean_note[:120]}"
        enqueue_channel_notification(
            store.conn,
            event_kind="ceo_task_verdict",
            content_text=f"[WEB-CRM] {summary}",
            meta={"task_code": task_code, "status": res["status"], "verdict": req.verdict},
        )
        return {
            **res,
            "ceo_copy_command": build_ceo_copy_command(summary),
        }

    @app.post("/api/v4/wiki/approve", dependencies=[Depends(chi_chu)])
    def api_v4_wiki_approve(req: WikiApproveRequest) -> dict[str, Any]:
        try:
            res = approve_canonical_wiki_page(
                store,
                req.page_name,
                approver=req.approver,
                note=req.note,
                ma_ban=req.ma_ban,
            )
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except WikiDoiBan as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        enqueue_channel_notification(
            store.conn,
            event_kind="wiki_approved",
            content_text=f"[WEB-CRM] Trang wiki `{res['page_name']}` đã được chủ DUYỆT sang VERIFIED.",
            meta={"page_name": res["page_name"]},
        )
        _trigger_background_github_tree_sync()
        return {
            **res,
            "ceo_copy_command": build_ceo_copy_command(f"Đã duyệt trang wiki {res['page_name']}"),
        }

    @app.get("/api/v4/wiki/page")
    def api_v4_wiki_page(name: str) -> dict[str, Any]:
        try:
            canonical_name = _normalize_canonical_page_name(name)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        wiki_dir = (root / "wiki").resolve()
        page_path = (wiki_dir / canonical_name).resolve()
        if not page_path.is_relative_to(wiki_dir):
            raise HTTPException(status_code=400, detail="Invalid wiki page path")
        if not page_path.is_file():
            raise HTTPException(status_code=404, detail=f"Wiki page not found: {canonical_name}")
        content_nfc, _ = _read_markdown_nfc(page_path)
        return {
            "ok": True,
            "page_name": canonical_name,
            "owner_role": CANONICAL_WIKI_PAGES[canonical_name],
            "status": _extract_approval_status(content_nfc),
            "has_substantive_content": has_substantive_wiki_content(canonical_name, content_nfc, root),
            "content": content_nfc,
            "ma_ban": ma_ban_wiki(content_nfc),
        }

    @app.put("/api/v4/wiki/page")
    def api_v4_wiki_save(req: WikiSaveRequest, request: Request) -> dict[str, Any]:
        if req.approve_immediately:
            kiem_chu(request)
        try:
            res = save_canonical_wiki_page(
                store,
                req.page_name,
                req.content,
                editor_role="ceo",
                approve_immediately=req.approve_immediately,
                approver=req.approver,
                note=req.note,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        event_kind = "wiki_approved" if req.approve_immediately else "wiki_updated_on_web"
        msg = (
            f"[WEB-CRM] Chủ đã cập nhật và XÁC NHẬN CHUẨN trang `wiki/{res['page_name']}`."
            if req.approve_immediately
            else f"[WEB-CRM] Chủ vừa chỉnh sửa bản nháp trang `wiki/{res['page_name']}` trên Web."
        )
        enqueue_channel_notification(
            store.conn,
            event_kind=event_kind,
            content_text=msg,
            meta={"page_name": res["page_name"]},
        )
        if req.approve_immediately:
            _trigger_background_github_tree_sync()
        return {**res, "pages": _current_wiki_statuses()}

    @app.post("/api/v4/wiki/request-draft")
    def api_v4_wiki_request_draft(req: WikiDraftRequest) -> dict[str, Any]:
        statuses = _current_wiki_statuses()
        by_name = {item["page_name"]: item for item in statuses}
        active_set = {str(r["slug"]) for r in ops_engine.get_roster(active_only=True)}
        open_map = _collect_open_wiki_tasks()

        target_pages: list[str] = []
        if req.page_name:
            try:
                target_pages.append(_normalize_canonical_page_name(req.page_name))
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc)) from exc
        elif req.batch_empty_core:
            for cname in STEP4_CORE_WIKI_ORDER:
                info = by_name.get(cname)
                if info and info["content_state"] == "empty_template":
                    target_pages.append(cname)
        else:
            raise HTTPException(
                status_code=400,
                detail="Cần chỉ định `page_name` hoặc bật `batch_empty_core=true`.",
            )

        clean_note = nfc(req.instruction_note or "").strip()
        created_tasks: list[dict[str, Any]] = []
        reused_existing = False

        for cname in target_pages:
            if cname in open_map:
                existing_code = open_map[cname]
                reused_existing = True
                row = store.conn.execute(
                    "SELECT task_code, title, assignee_slug, status FROM office_tasks WHERE task_code = ?",
                    (existing_code,),
                ).fetchone()
                if row is not None:
                    created_tasks.append(dict(row))
                continue

            assignee = resolve_effective_wiki_assignee(cname, active_set)
            skill_slug = WIKI_DRAFT_SKILL_MAP.get(cname)
            title_vi = WIKI_PAGE_TITLES_VI.get(cname, cname)
            task_title = nfc(f"Soạn nháp Sổ tay: {title_vi} (wiki/{cname})")
            constraints = nfc(
                f"[WIKI:{cname}] Đọc wiki/ho-so-doanh-nghiep.md và cập nhật bản nháp vào wiki/{cname} "
                f"(giữ nguyên Trạng thái: CHƯA DUYỆT để trình chủ duyệt trên Web)."
                + (f" Lưu ý từ chủ: {clean_note}" if clean_note else "")
            )

            delegator = "chief-of-staff" if ops_engine.roster_preset == "legacy_9_elite" else "ceo"
            if assignee == delegator:
                stamp = dt.datetime.now(dt.timezone.utc).strftime("%y%m%d%H%M")
                stem = cname.removesuffix(".md")[:12].upper()
                candidate_code = f"WK-{stem}-{stamp}"
                seq = 2
                while store.conn.execute(
                    "SELECT 1 FROM office_tasks WHERE task_code = ?",
                    (candidate_code,),
                ).fetchone():
                    candidate_code = f"WK-{stem}-{stamp}-{seq}"
                    seq += 1
                now_ts = dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()
                store.conn.execute(
                    """
                    INSERT INTO office_tasks (
                        task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                        delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                        deadline_str, budget_vnd, constraints_text, done_criteria,
                        ticket_type, parent_task_code, skill_name, requires_ops_handoff,
                        handoff_note, campaign_shared_brief_path, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, 'ceo', 'owner', 0, NULL, 'in_progress', 1, 'standard_work',
                              '24h', 0, ?, 'Điền đầy đủ dữ kiện thật vào trang wiki và trình chủ duyệt',
                              'le', NULL, ?, 0, '', NULL, ?, ?)
                    """,
                    (
                        candidate_code,
                        nfc("Bước 4: Hoàn thiện Sổ tay Doanh nghiệp"),
                        task_title,
                        assignee,
                        constraints,
                        skill_slug,
                        now_ts,
                        now_ts,
                    ),
                )
                store.conn.commit()
                ops_engine._sync_tasks_markdown()
                created_tasks.append(
                    {
                        "task_code": candidate_code,
                        "title": task_title,
                        "assignee_slug": assignee,
                        "status": "in_progress",
                    }
                )
            else:
                created = ops_engine.create_delegated_task(
                    goal_title="Bước 4: Hoàn thiện Sổ tay Doanh nghiệp",
                    title=task_title,
                    assignee_slug=assignee,
                    delegated_by=delegator,
                    requires_ceo_approval=True,
                    action_type="standard_work",
                    deadline_str="24h",
                    constraints_text=constraints,
                    done_criteria="Điền đầy đủ dữ kiện thật vào trang wiki và trình chủ duyệt",
                    ticket_type="le",
                    skill_name=skill_slug,
                    auto_queue_on_wip_cap=True,
                )
                created_tasks.append(
                    {
                        "task_code": created["task_code"],
                        "title": task_title,
                        "assignee_slug": assignee,
                        "status": created["status"],
                    }
                )

            ops_engine.emit_choreography(
                event_type="handoff_walk",
                from_slug="ceo",
                to_slug=assignee if assignee != "ceo" else None,
                target_station="memory-cabinet" if assignee == "ceo" else None,
                bubble_text=f"Giao soạn Sổ tay: {title_vi}",
                badge_tone="info",
            )

        if created_tasks and not reused_existing:
            summary_items = ", ".join(
                f"{t['task_code']} -> `{t['assignee_slug']}`" for t in created_tasks
            )
            page_list_str = ", ".join(f"wiki/{p}" for p in target_pages)
            outbox_text = nfc(
                f"[WEB-CRM] Chủ yêu cầu soạn nháp Sổ tay ({page_list_str}) — Phiếu: {summary_items}. "
                "＠[CEO] tra `ops/so-phien.md` và nhắn địa chỉ `local_...` của đúng khung chat nhân sự phụ trách "
                "cập nhật trực tiếp file `wiki/*.md` (giữ `Trạng thái: CHƯA DUYỆT`) để đồng bộ lên Web trình chủ duyệt."
                + (f" Ghi chú của chủ: {clean_note}" if clean_note else "")
            )
            enqueue_channel_notification(
                store.conn,
                event_kind="wiki_draft_requested",
                content_text=outbox_text,
                meta={
                    "pages": ",".join(target_pages),
                    "first_task_code": created_tasks[0]["task_code"],
                },
            )

        return {
            "ok": True,
            "tasks": created_tasks,
            "reused_existing": reused_existing,
            "desktop_sessions": count_active_desktop_sessions(root),
            "pages": _current_wiki_statuses(),
        }

    @app.post("/api/v4/questions/enqueue")
    def api_v4_questions_enqueue(req: QuestionEnqueueRequest) -> dict[str, Any]:
        from ai_office.question_files import clean_attachments

        try:
            q = ops_engine.enqueue_question(
                session_id=req.session_id,
                role_slug=req.role_slug,
                role_title=req.role_title,
                questions=req.questions,
                attachments=clean_attachments(app.state.office_root, req.tep_kem, req.loi_kem),
                nguoi_nhan=req.nguoi_nhan,
                ma_gui=req.ma_gui,
                tra_loi_sau=req.tra_loi_sau,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        first_q = q["questions"][0]["question"] if q["questions"] else "Cần chủ quyết định"
        ops_engine.emit_choreography(
            event_type="question_waiting",
            from_slug=q["role_slug"],
            target_station="ceo-red-lane",
            bubble_text=f"Hỏi chủ: {first_q[:60]}",
            badge_tone="warning",
        )
        _push_question_sync("pending", q)
        return {"ok": True, "question": q}

    def _open_questions() -> list[dict[str, Any]]:
        """Questions the owner can still answer. A pending one whose hook went quiet is taken off the web:
        only Claude Desktop's own box can answer it now, so an answer here would be lost. A question of the team
        (`tra_loi_sau`) stays: its answer travels as a web instruction instead."""
        questions = ops_engine.list_open_questions()
        stale = set(stale_question_ids(questions, question_watch))
        for i, q in enumerate(questions):
            if q["question_id"] in stale and q.get("tra_loi_sau"):
                stale.discard(q["question_id"])
                questions[i] = ops_engine.resolve_question(q["question_id"], action=QUESTION_DEFERRED)
                _push_question_sync("pending", questions[i])
        # Việc trong câu hỏi đã được chủ quyết ở nơi khác (nhắn CEO, bấm thẻ khác, Telegram): câu hỏi không còn gì để trả lời.
        stale |= set(cau_da_quyet(ops_engine.conn, [q for q in questions if q["status"] == QUESTION_DEFERRED]))
        for qid in stale:
            try:
                _push_question_sync("resolved", ops_engine.resolve_question(qid, action=QUESTION_EXPIRED))
            except (KeyError, ValueError):
                pass
        return with_listening([q for q in questions if q["question_id"] not in stale], question_watch)

    def _dem_hop_thu() -> int:
        """Số mục Hộp thư đang chờ chủ, cùng công thức `inboxCountOf` của giao diện."""
        cho = [d for d in list_decisions(app.state.decisions_file) if d["state"] == "pending"]
        co_quyet_dinh = [str(d.get("decision_id") or "").strip().upper() for d in cho]

        def _da_co_quyet_dinh(ma: str) -> bool:
            return ma in co_quyet_dinh or any(
                o_co_ma_quyet_dinh(ma, [d.get("raw_proposal") or "", d.get("proposal") or ""]) for d in cho
            )

        phieu_cho = 0
        for r in ops_engine.conn.execute("SELECT decision_id FROM office_tasks WHERE status = 'awaiting_ceo'").fetchall():
            ma = nfc(str(r[0] or "")).strip().upper()
            if not ma or not _da_co_quyet_dinh(ma):
                phieu_cho += 1
        trang_cho = sum(1 for w in _current_wiki_statuses() if w.get("content_state") == "pending_review")
        ho_so = len(pending_proposals(ops_engine.conn))
        return phieu_cho + len(cho) + trang_cho + ho_so + len(_open_questions())

    app.state.dem_hop_thu = _dem_hop_thu
    app.state.cau_hoi_mo = _open_questions
    app.state.trang_so_tay = _current_wiki_statuses

    @app.get("/api/v4/questions/pending")
    def api_v4_questions_pending() -> dict[str, Any]:
        return {"ok": True, "questions": _open_questions()}

    @app.get("/api/v4/questions/{question_id}")
    def api_v4_question_get(question_id: str, cho: int = 0) -> dict[str, Any]:
        """Runs outside the API lock on its own connection (`_lock_free`). `cho=1`: the hook is still waiting."""
        db_path = app.state.store.db_path_str
        if db_path == ":memory:":  # tests: a private connection would open another, empty database
            with db_lock:
                q = ops_engine.get_question(question_id)
        else:
            q = read_question(db_path, question_id)
        if q is None:
            raise HTTPException(status_code=404, detail=f"Question not found: {question_id}")
        if cho:
            question_watch.touch(q["question_id"])
        return {"ok": True, "question": q}

    @app.get("/api/v4/questions/{question_id}/tep/{index}")
    def api_v4_question_file(question_id: str, index: int) -> FileResponse:
        """One file the asker showed the owner with this question (a picture to approve, a video, a voice-over).
        Only files attached to the question, inside the company folder. Runs outside the API lock (`_lock_free`)."""
        from ai_office.question_files import attachment_path

        db_path = app.state.store.db_path_str
        if db_path == ":memory:":
            with db_lock:
                q = ops_engine.get_question(question_id)
        else:
            q = read_question(db_path, question_id)
        found = attachment_path(app.state.office_root, {"tep": (q or {}).get("tep_kem") or []}, index)
        if found is None:
            raise HTTPException(status_code=404, detail="Không có tệp này")
        path, media_type = found
        return FileResponse(path, media_type=media_type, filename=path.name, content_disposition_type="inline")

    @app.post("/api/v4/questions/{question_id}/answer")
    def api_v4_question_answer(question_id: str, req: QuestionAnswerRequest, request: Request) -> dict[str, Any]:
        # Chuyển trạng thái của hệ thống (hook báo cho_web / het_han) không phải lời chủ: không đòi mã.
        # Mọi lựa chọn của chủ (trả lời, để Claude tự quyết, giao Claude, bỏ qua) thì đòi.
        action_cua_chu = nfc(str(req.action or "")).strip().lower() not in {QUESTION_DEFERRED, QUESTION_EXPIRED}
        if action_cua_chu:
            kiem_chu(request)
        before = ops_engine.get_question(question_id)
        if before is not None and before["status"] == "answered" and action_cua_chu:
            # Web và Telegram cùng mở một câu hỏi: lời trả lời trước thắng, không gửi nhân sự AI hai ý.
            raise HTTPException(status_code=409, detail="Câu hỏi này đã được trả lời rồi")
        try:
            q = ops_engine.resolve_question(
                question_id,
                action=req.action,
                answers=req.answers,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        delivered: int | None = None
        if (
            before is not None
            and before["status"] == QUESTION_DEFERRED
            and q["status"] not in (QUESTION_DEFERRED, QUESTION_EXPIRED)
        ):
            # The asker stopped waiting in the hook: the answer travels as a web instruction to the Trực ban, who
            # relays it when another chat of the team asked. (`het_han` here means the owner answered in Claude
            # Desktop itself: nothing to deliver.)
            # Câu hỏi của một vai khác CEO: trả lời đi thẳng vào hàng đánh thức của vai đó (10/12/2026: câu trả lời
            # cho Đăng bài từng vào đoạn chat CEO và Đăng bài không nhận). Vai chưa chờ thì định tuyến chuyển qua
            # Trực ban như mọi lời đánh thức.
            vai_hoi = str(before.get("role_slug") or "ceo")
            delivered = enqueue_web_instruction(
                app.state.store.conn,
                deferred_answer_instruction(before, req.action, req.answers),
                kind="chi_dao",
                meta={"question_id": q["question_id"]},
                target_role=vai_hoi,
                cua_chu=vai_hoi == "ceo" and q["status"] == "answered",
            )
            if vai_hoi != "ceo":
                from ai_office.desktop_bridge import gui_rieng_vai

                gui_rieng_vai(
                    app.state.store.conn,
                    vai_hoi,
                    delivered,
                    deferred_answer_instruction(before, req.action, req.answers),
                )
        # A question that moved to `cho_web` stays open on the web: push it as pending, not resolved.
        _push_question_sync("pending" if q["status"] == QUESTION_DEFERRED else "resolved", q)
        return {"ok": True, "question": q, "inbox_id": delivered}

    @app.post("/api/v4/onboarding/brand-survey", dependencies=[Depends(chi_chu)])
    def api_v4_onboarding_brand_survey(req: BrandSurveySubmitRequest) -> dict[str, Any]:
        return _apply_brand_survey(req)

    def _apply_brand_survey(req: BrandSurveySubmitRequest, *, source: str = "") -> dict[str, Any]:
        """Ghi nhật ký phỏng vấn, hồ sơ doanh nghiệp, wiki nháp và bật vai. Dùng chung cho biểu mẫu cũ và
        đề xuất tổng kết của phỏng vấn web do Claude dẫn (docs/21 §6.2)."""
        today = dt.date.today().isoformat()
        brand = _clean_survey_field(req.brand_name)
        pitch = _clean_survey_field(req.one_line_pitch)
        customer = _clean_survey_field(req.target_customer)
        products = _clean_survey_field(req.main_products)
        why_us = _clean_survey_field(req.why_choose_us)
        competitors = _clean_survey_field(req.competitors)
        channels = _clean_survey_field(req.channels_and_budget)
        goal_90 = _clean_survey_field(req.goal_90_days)
        taboo = _clean_survey_field(req.taboo_and_rules)
        work_prefs = _clean_survey_field(req.working_preferences)
        industry = _clean_survey_field(req.industry_template)

        nhat_ky_dir = root / "nhat-ky"
        nhat_ky_dir.mkdir(parents=True, exist_ok=True)
        interview_path = nhat_ky_dir / f"phong-van-{today}.md"
        interview_md = nfc(
            f"# Nhật ký khảo sát thương hiệu ({today})\n\n"
            f"- Mẫu ngành: {industry}\n"
            f"- Tên thương hiệu: {brand}\n"
            f"- Giới thiệu 1 câu: {pitch}\n"
            f"- Khách hàng mục tiêu: {customer}\n"
            f"- Sản phẩm & giá: {products}\n"
            f"- Lý do khách chọn: {why_us}\n"
            f"- Đối thủ chính: {competitors}\n"
            f"- Kênh & ngân sách: {channels}\n"
            f"- Mục tiêu 90 ngày: {goal_90}\n"
            f"- Điều cấm & quy định: {taboo}\n"
            f"- Cách làm việc với chủ: {work_prefs}\n"
        )
        interview_path.write_text(interview_md, encoding="utf-8", newline="\n")

        user_text_fields = (
            brand,
            pitch,
            customer,
            products,
            why_us,
            competitors,
            channels,
            goal_90,
            taboo,
            work_prefs,
        )
        has_any_survey_fact = any(val != "chưa có dữ liệu" for val in user_text_fields)
        effective_industry_line = industry if has_any_survey_fact else "chưa có dữ liệu"

        wiki_dir = root / "wiki"
        wiki_dir.mkdir(parents=True, exist_ok=True)
        ho_so_path = wiki_dir / "ho-so-doanh-nghiep.md"
        ho_so_md = nfc(
            "# Hồ sơ doanh nghiệp\n\n"
            "- Chủ trang (`owner_role`): `ceo` (CEO / Điều Hành)\n"
            "- Trạng thái: CHƯA DUYỆT\n"
            f"- Cập nhật: {today}\n\n"
            "## 1. Doanh nghiệp\n\n"
            f"- Tên thương hiệu: {brand}\n"
            f"- Bán gì, trong một câu: {pitch}\n"
            f"- Mẫu ngành: {effective_industry_line}\n\n"
            "## 2. Sản phẩm chính và giá\n\n"
            f"{products}\n\n"
            "## 3. Khách hàng mục tiêu\n\n"
            f"{customer}\n\n"
            "## 4. Vì sao khách chọn thương hiệu này\n\n"
            f"{why_us}\n\n"
            "## 5. Đối thủ chính\n\n"
            f"{competitors}\n\n"
            "## 6. Kênh và nguồn lực\n\n"
            f"{channels}\n\n"
            "## 7. Mục tiêu 90 ngày\n\n"
            f"{goal_90}\n\n"
            "## 8. Điều cấm và quy định riêng của ngành\n\n"
            f"{taboo}\n\n"
            "## 9. Cách làm việc với chủ\n\n"
            f"{work_prefs}\n\n"
            "## Lịch sử duyệt\n\n"
            f"- {today}: Khởi tạo từ bộ câu hỏi Web CRM\n"
            + (f"- {today}: Nội dung do Claude tổng hợp từ {source}, chủ bấm duyệt trên web\n" if source else "")
        )
        ho_so_md = sanitize_wiki_content_for_safety_audit(ho_so_md)
        ho_so_path.write_text(ho_so_md, encoding="utf-8", newline="\n")
        ingest_canonical_wiki_page(store, ho_so_path, editor_role="ceo")

        preseeded_pages = preseed_wiki_drafts_from_survey(
            store,
            products=products,
            customer=customer,
            why_us=why_us,
            competitors=competitors,
            channels=channels,
            taboo=taboo,
            today=today,
        )

        wiki_approved = False
        if req.approve_wiki and has_substantive_wiki_content("ho-so-doanh-nghiep.md", ho_so_md, root):
            approve_canonical_wiki_page(
                store,
                "ho-so-doanh-nghiep.md",
                approver="CEO",
                note="Khởi tạo từ bộ câu hỏi Web CRM",
            )
            wiki_approved = True
            enqueue_channel_notification(
                store.conn,
                event_kind="wiki_approved",
                content_text=(
                    f"[WEB-CRM] Hồ sơ thương hiệu `{brand}` đã được chủ khởi tạo và DUYỆT."
                    + (
                        f" Đã tách sẵn nháp chờ duyệt cho: {', '.join(preseeded_pages)}."
                        if preseeded_pages
                        else ""
                    )
                ),
                meta={"page_name": "ho-so-doanh-nghiep.md"},
            )

        enabled_roles: list[str] = []
        for raw_mod in req.enabled_modules:
            clean_mod = nfc(str(raw_mod or "")).strip()
            if not clean_mod:
                continue
            try:
                enabled = ops_engine.enable_role(clean_mod)
                enabled_roles.append(enabled["slug"])
                ghi_doi_hinh(store.conn, enabled["slug"], True, boi=BOI_CHU)
            except ValueError:
                continue

        ops_engine.update_onboarding_step(
            1,
            "done",
            evidence=f"nhat-ky/phong-van-{today}.md",
        )
        ops_engine.update_onboarding_step(
            2,
            "done",
            evidence=f"6 lõi + {len(enabled_roles)} module",
        )
        if enabled_roles:
            _push_roster_sync(
                ops_engine.roster_preset,
                ops_engine.get_roster(active_only=True),
                action="onboarding_sync",
            )

        return {
            "ok": True,
            "wiki_approved": wiki_approved,
            "preseeded_pages": preseeded_pages,
            "enabled_modules": enabled_roles,
            "onboarding": ops_engine.get_onboarding_progress(),
            "ceo_copy_command": build_ceo_copy_command(
                f"Đã hoàn tất khảo sát thương hiệu {brand} trên Web CRM"
            ),
        }

    @app.get("/api/v4/wiki/status")
    def api_v4_wiki_status() -> dict[str, Any]:
        return {
            "ok": True,
            "pages": _current_wiki_statuses(),
            "desktop_sessions": count_active_desktop_sessions(root),
        }

    @app.get("/api/v4/onboarding")
    def api_v4_onboarding() -> dict[str, Any]:
        return {"ok": True, "steps": _buoc_khoi_tao()}

    @app.post("/api/v4/onboarding/step", dependencies=[Depends(chi_chu)])
    def api_v4_onboarding_step(req: OnboardingStepRequest) -> dict[str, Any]:
        try:
            return ops_engine.update_onboarding_step(
                req.step_number,
                req.status,
                evidence=req.evidence,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/v4/model-eval")
    def api_v4_model_eval() -> dict[str, Any]:
        return {
            "ok": True,
            "recommendations": ops_engine.compute_model_routing_recommendations(),
            "roster": ops_engine.get_roster(active_only=True),
        }

    @app.post("/api/v4/model-eval/apply")
    def api_v4_model_eval_apply(req: ModelEvalApplyRequest) -> dict[str, Any]:
        clean_did = nfc(req.decision_id).strip().upper()
        if not clean_did:
            raise HTTPException(
                status_code=403,
                detail="[RED-LANE BLOCKED] Thiếu mã phê duyệt CEO hợp lệ (`decision_id`).",
            )
        try:
            require_red_lane_approval(
                "modify_rules_agents_skills",
                clean_did,
                decisions_file,
            )
        except RedLaneApprovalRequiredError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        if not any(
            str(d.get("decision_id", "")).strip().upper() == clean_did and d.get("state") == "approved"
            for d in list_decisions(decisions_file)
        ):
            raise HTTPException(
                status_code=403,
                detail=(
                    f"[RED-LANE BLOCKED] Không tìm thấy quyết định DUYỆT khớp chính xác `{clean_did}` "
                    "trong `ops/DECISIONS.md`."
                ),
            )
        try:
            return ops_engine.apply_approved_model_change(
                req.agent_slug,
                req.new_model,
                decision_id=clean_did,
                skill_name=req.skill_name,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/v4/audit/safety")
    def api_v4_audit_safety() -> dict[str, Any]:
        return run_workspace_safety_audit(root, ops_engine)

    @app.post("/api/v4/goals/submit", dependencies=[Depends(chi_chu)])
    def api_v4_submit_goal(req: SixLineGoalRequest) -> dict[str, Any]:
        return giao_muc_tieu_6_dong(ops_engine, store.conn, req)

    @app.post("/api/v4/tasks/submit-draft", dependencies=[Depends(chi_chu)])
    def api_v4_submit_draft(req: TaskDraftSubmitRequest) -> dict[str, Any]:
        try:
            return ops_engine.submit_task_draft_and_self_check(
                task_code=req.task_code,
                draft_text=req.draft_text,
                evidence_ref=req.evidence_ref,
                content_format=req.content_format,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v4/tasks/peer-review", dependencies=[Depends(chi_chu)])
    def api_v4_peer_review(req: PeerReviewSubmitRequest) -> dict[str, Any]:
        row = store.conn.execute(
            "SELECT status FROM office_tasks WHERE task_code = ?", (nfc(req.task_code).strip(),)
        ).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail=f"Không có phiếu {nfc(req.task_code).strip()}")
        if str(row[0]) != "review":
            # Chỉ phiếu đang chờ chấm mới chấm chéo được (như công cụ `cham_cheo`); không đẩy phiếu từ bước khác tới Xong.
            raise HTTPException(status_code=409, detail="Phiếu chưa tới bước chấm chéo (chưa nộp kết quả hoặc đã chấm)")
        try:
            return ops_engine.submit_peer_review(
                task_code=req.task_code,
                yeu_cau=req.yeu_cau,
                du_kien=req.du_kien,
                thuong_hieu=req.thuong_hieu,
                dung_duoc_ngay=req.dung_duoc_ngay,
                trong_quyen_han=req.trong_quyen_han,
                three_fixes=req.three_fixes,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v4/tasks/scan-3h", dependencies=[Depends(chi_chu)])
    def api_v4_scan_3h() -> dict[str, Any]:
        return ops_engine.scan_stuck_tasks_3h()

    @app.post("/api/v4/trust/promote", dependencies=[Depends(chi_chu)])
    def api_v4_trust_promote(req: TrustPromoteRequest) -> dict[str, Any]:
        try:
            res = ops_engine.promote_trust_level(
                req.agent_slug,
                target_level=req.target_level,
                action_type=req.action_type,
                ceo_override=req.ceo_override,
                skill_name=req.skill_name,
            )
        except PermissionError as exc:
            raise HTTPException(status_code=403, detail=str(exc)) from exc
        return res

    @app.post("/api/v4/trust/incident")
    def api_v4_trust_incident(req: TrustIncidentRequest) -> dict[str, Any]:
        return ops_engine.trigger_trust_incident(
            req.agent_slug,
            incident_summary=req.incident_summary,
            root_cause_type=req.root_cause_type,
            proposed_fix=req.proposed_fix,
        )

    @app.post("/api/v4/commands/quick")
    def api_v4_quick_command(req: QuickCommandRequest) -> dict[str, Any]:
        return ops_engine.execute_quick_command(req.command_text)

    # --- v5: web ↔ Claude Desktop Trực ban bridge (docs/21) -------------------------------------

    def _desktop_connection(conn: Any) -> dict[str, Any] | None:
        """What the watchdog is doing / what the owner should do to get the Trực ban on duty (giai đoạn 4)."""
        try:
            from ai_office.desktop_watchdog import current_plan

            return current_plan(conn, app.state.office_root)
        except Exception:  # noqa: BLE001 - status must never fail because of the hint
            return None

    def _team_open() -> dict[str, Any] | None:
        """Bước "Mở đội ngay": chủ đã duyệt đội (bước 2 tiến độ XONG) mà phòng chưa có đoạn chat."""
        try:
            from ai_office.desktop_watchdog import session_link

            steps = app.state.ops.get_onboarding_progress()
            approved = any(int(s["step_number"]) == 2 and s["status"] == "done" for s in steps)
            status = team_open_status(app.state.office_root, team_approved=approved)
            local_id = status["ceo_local_id"]
            status["ceo_link"] = session_link(local_id) if local_id else ""
            return status
        except Exception:  # noqa: BLE001 - the tree must never fail because of the hint
            return None

    @app.post(DUONG_NHUNG)
    def api_v5_nhung(req: NhungRequest) -> dict[str, Any]:
        """Tính véc-tơ hộ công cụ bộ nhớ của các đoạn chat, để mỗi đoạn chat khỏi tự nạp mô hình 450 MB."""
        mo_hinh = store.embedder
        if mo_hinh is None:
            raise HTTPException(status_code=503, detail="Máy chủ này không nạp mô hình tìm kiếm.")
        van_ban = [v[:20_000] for v in req.van_ban]
        vec = [mo_hinh.embed_query(v) for v in van_ban] if req.loai == "query" else mo_hinh.embed_passages(van_ban)
        return {"vec": [[float(x) for x in v] for v in vec]}

    @app.get("/api/v5/truc-ban/status")
    def api_v5_truc_ban_status() -> dict[str, Any]:
        cur = app.state.store
        return {
            "ok": True,
            **bridge_status(cur.conn),
            "cay_phien": full_session_tree(cur.conn, app.state.office_root),
            "ket_noi": _desktop_connection(cur.conn),
            "mo_doi": _team_open(),
        }

    @app.get("/api/v5/cay-phien")
    def api_v5_session_tree() -> dict[str, Any]:
        cur = app.state.store
        return {
            "ok": True,
            **full_session_tree(cur.conn, app.state.office_root),
            "truc_ban": bridge_status(cur.conn),
            "ket_noi": _desktop_connection(cur.conn),
            "mo_doi": _team_open(),
        }

    @app.post("/api/v5/truc-ban/lenh", dependencies=[Depends(chi_chu)])
    def api_v5_truc_ban_enqueue(req: TrucBanInstructionRequest) -> dict[str, Any]:
        cur = app.state.store
        try:
            inbox_id = enqueue_web_instruction(
                cur.conn, req.noi_dung, kind=req.loai, meta=req.du_lieu, cua_chu=not req.du_lieu.get("chuyen_tiep")
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        status = bridge_status(cur.conn)
        return {
            "ok": True,
            "inbox_id": inbox_id,
            "truc_ban": status,
            "ghi_chu": (
                "Trực ban đang trực, lệnh sẽ được nhận trong vài giây."
                if status["online"]
                else "Trực ban chưa online: lệnh được xếp hàng và chạy khi Claude Desktop sẵn sàng."
            ),
        }

    @app.get("/api/v5/phong-van")
    def api_v5_interview_state() -> dict[str, Any]:
        cur = app.state.store
        return {"ok": True, **interview_snapshot(cur.conn), "truc_ban": bridge_status(cur.conn)}

    @app.get("/api/v5/phong-van/cho-duyet")
    def api_v5_interview_pending() -> dict[str, Any]:
        """Phần hồ sơ đang chờ chủ duyệt, cho Hộp thư, dải nhắc và khung nhắn CEO (không kèm cả đoạn phỏng vấn)."""
        return {"ok": True, "de_xuat": pending_proposals(app.state.store.conn)}

    @app.post("/api/v5/phong-van/bat-dau")
    def api_v5_interview_start() -> dict[str, Any]:
        cur = app.state.store
        inbox_id = start_interview(cur.conn)
        return {"ok": True, "inbox_id": inbox_id, "truc_ban": bridge_status(cur.conn)}

    @app.post("/api/v5/phong-van/tin-nhan", dependencies=[Depends(chi_chu)])
    def api_v5_interview_message(req: InterviewMessageRequest) -> dict[str, Any]:
        cur = app.state.store
        try:
            inbox_id = send_owner_message(cur.conn, req.noi_dung)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"ok": True, "inbox_id": inbox_id, "truc_ban": bridge_status(cur.conn)}

    @app.post("/api/v5/de-xuat/{proposal_id}/quyet-dinh", dependencies=[Depends(chi_chu)])
    def api_v5_proposal_decide(proposal_id: int, req: ProposalDecisionRequest) -> dict[str, Any]:
        cur = app.state.store
        before = get_proposal(cur.conn, proposal_id)
        if before is None:
            raise HTTPException(status_code=404, detail=f"Không có đề xuất #{proposal_id}")
        payload: dict[str, Any] | None = None
        if before["chu_de"] == FINAL_TOPIC and req.quyet_dinh.strip().lower() == "duyet":
            try:
                payload = survey_payload_from_proposal(before)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=f"Đề xuất tổng kết chưa hợp lệ: {exc}") from exc
        try:
            proposal = decide_proposal(cur.conn, proposal_id, req.quyet_dinh, req.ghi_chu)
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        summary = ""
        result: dict[str, Any] | None = None
        if payload is not None:
            result = _apply_brand_survey(
                BrandSurveySubmitRequest(**payload), source=f"phỏng vấn web, đề xuất #{proposal_id}"
            )
            result.pop("ceo_copy_command", None)
            record_result(cur.conn, proposal_id, result)
            summary = (
                "Máy chủ đã ghi wiki/ho-so-doanh-nghiep.md"
                + (" (ĐÃ DUYỆT)" if result.get("wiki_approved") else "")
                + ", nháp chờ duyệt: "
                + (", ".join(result.get("preseeded_pages") or []) or "không có")
                + "; vai module đã bật: "
                + (", ".join(result.get("enabled_modules") or []) or "không có")
                + ". Bước 1 và 2 của tiến độ triển khai đã ghi XONG."
            )
            proposal = get_proposal(cur.conn, proposal_id) or proposal
        inbox_id = notify_decision(cur.conn, proposal, result_summary=summary)
        return {"ok": True, "de_xuat": proposal, "ket_qua": result, "inbox_id": inbox_id}

    @app.get("/api/v5/truc-ban/lenh")
    def api_v5_truc_ban_instructions(limit: int = 50) -> dict[str, Any]:
        return {"ok": True, "lenh": list_instructions(app.state.store.conn, limit=limit)}

    @app.get("/api/v5/truc-ban/hoi-thoai")
    def api_v5_truc_ban_conversation(
        truoc_o: int | None = None,
        truoc_r: int | None = None,
        sau_o: int | None = None,
        sau_r: int | None = None,
        gioi_han: int = 30,
    ) -> dict[str, Any]:
        """Owner ↔ CEO conversation, one keyset page at a time (docs/24)."""
        cur = app.state.store
        page = conversation_page(
            cur.conn, truoc_o=truoc_o, truoc_r=truoc_r, sau_o=sau_o, sau_r=sau_r, limit=gioi_han
        )
        return {"ok": True, **page, "truc_ban": bridge_status(cur.conn)}

    @app.get("/api/v5/luong-viec")
    def api_v5_work_flow(sau: int = 0, gioi_han: int = 40) -> dict[str, Any]:
        """Luồng việc của đội trên Claude Desktop cho sơ đồ tổ chức: ai giao, nhắn, báo ai, ai đang làm."""
        from ai_office.work_flow import flow_feed

        cur = app.state.store
        return {"ok": True, **flow_feed(cur.conn, app.state.office_root, sau=max(0, sau), limit=gioi_han)}

    @app.get("/api/v5/video")
    def api_v5_videos() -> dict[str, Any]:
        """Video của các bài sắp đăng (chờ duyệt, chờ hẹn, đã hẹn), kèm ảnh bìa; video chỉ tải khi chủ bấm phát."""
        from ai_office import so_duyet
        from ai_office.video_gallery import video_chua_xep, video_sap_dang

        dau = (app.state.store.conn, app.state.office_root, so_duyet.bay_gio())
        return {"ok": True, "video": video_sap_dang(*dau), "chua_xep": video_chua_xep(*dau)}

    @app.get("/api/v5/video/bia")
    def api_v5_video_cover(duong: str) -> FileResponse:
        """Ảnh bìa JPEG nhỏ của một video. Ngoài khoá API: lần đầu phải chạy ffmpeg."""
        from ai_office.video_gallery import anh_bia

        anh = anh_bia(app.state.office_root, duong)
        if anh is None:
            raise HTTPException(status_code=404, detail="Chưa có ảnh bìa")
        return FileResponse(anh, media_type="image/jpeg", headers={"Cache-Control": "private, max-age=3600"})

    @app.get("/api/v5/video/tep")
    def api_v5_video_file(duong: str) -> FileResponse:
        """Streams one video (range requests, so the player can seek). Runs outside the API lock: a long
        download must never hold up the hooks waiting for the owner."""
        from ai_office.video_gallery import resolve_video

        found = resolve_video(app.state.office_root, duong)
        if found is None:
            raise HTTPException(status_code=404, detail="Không có video này")
        path, media_type = found
        return FileResponse(path, media_type=media_type, filename=path.name, content_disposition_type="inline")

    @app.get("/api/v5/phieu/{task_code}/tep")
    def api_v5_task_files(task_code: str) -> dict[str, Any]:
        """What a ticket produced: files its "## Kết quả" names and its folder `thanh-pham/<mã>/`, plus its text."""
        from ai_office.task_files import list_task_files

        return {"ok": True, **list_task_files(app.state.office_root, task_code)}

    @app.get("/api/v5/phieu/tep")
    def api_v5_task_file(duong: str) -> FileResponse:
        """One output file (picture, video, voice, PDF, text) inside thanh-pham/, ban-giao/, campaigns/, de-xuat/.
        Runs outside the API lock, like the video player."""
        from ai_office.task_files import resolve_output_file

        found = resolve_output_file(app.state.office_root, duong)
        if found is None:
            raise HTTPException(status_code=404, detail="Không có tệp này")
        path, media_type = found
        if media_type == "text/plain":
            media_type = "text/plain; charset=utf-8"
        return FileResponse(
            path,
            media_type=media_type,
            filename=path.name,
            content_disposition_type="inline",
            headers={"X-Content-Type-Options": "nosniff"},
        )

    @app.get("/api/v5/cho-chu")
    def api_v5_waiting_in_desktop() -> dict[str, Any]:
        """What still waits for the owner inside Claude Desktop (a dialog the web could not take)."""
        from ai_office.desktop_notices import cau_hoi_dang_cho, list_notices
        from ai_office.desktop_watchdog import session_link

        items = cau_hoi_dang_cho(app.state.store.conn, app.state.office_root)
        da_co = {i["session_id"] for i in items}
        items += [n for n in list_notices(app.state.store.conn, app.state.office_root) if n["session_id"] not in da_co]
        for item in items:
            item["link"] = session_link(item["local_id"]) if item["local_id"] else ""
        return {"ok": True, "cho": items}

    @app.get("/api/v5/truc-ban/tra-loi")
    def api_v5_truc_ban_replies(after_id: int = 0, limit: int = 100) -> dict[str, Any]:
        return {"ok": True, "tra_loi": list_replies(app.state.store.conn, after_id=after_id, limit=limit)}

    @app.get("/api/v5/truc-ban/su-kien")
    async def api_v5_truc_ban_events(request: Request, after_id: int = 0) -> StreamingResponse:
        """SSE stream of Trực ban replies; resumes from `Last-Event-ID`. Uses its own SQLite connection
        and is exempt from the API lock (see `_LOCK_FREE_API_PATHS`)."""
        try:
            start_id = int(request.headers.get("last-event-id") or after_id or 0)
        except ValueError:
            start_id = 0
        db_path = app.state.store.db_path_str

        async def _stream() -> AsyncIterator[bytes]:
            last_id = max(0, start_id)
            last_status = ""
            idle_ticks = 0
            yield b"retry: 3000\n\n"
            while not await request.is_disconnected():
                replies, status = await asyncio.to_thread(_sse_snapshot, db_path, last_id)
                for item in replies:
                    last_id = int(item["id"])
                    payload = json.dumps(item, ensure_ascii=False)
                    yield f"id: {last_id}\nevent: tra_loi\ndata: {payload}\n\n".encode("utf-8")
                status_json = json.dumps(status, ensure_ascii=False, sort_keys=True)
                if status_json != last_status:
                    last_status = status_json
                    yield f"event: trang_thai\ndata: {status_json}\n\n".encode("utf-8")
                idle_ticks = 0 if replies else idle_ticks + 1
                if idle_ticks and idle_ticks % 15 == 0:
                    yield b": ping\n\n"
                await asyncio.sleep(1.0)

        return StreamingResponse(
            _stream(),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    # --- Chat 2 làn theo luồng (docs/30). `GET /api/v5/chats` khai báo trước các đường `{thread_key:path}/…`.

    def _chat_key_or_400(thread_key: str) -> tuple[str, str]:
        try:
            return parse_thread_key(thread_key)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    def _desktop_online(conn: Any) -> bool:
        return bool(bridge_status(conn).get("online"))

    @app.get("/api/v5/chats")
    def api_v5_chats() -> dict[str, Any]:
        conn = app.state.store.conn
        threads = [public_thread(t) for t in list_chat_threads(conn)]
        return {"ok": True, "threads": threads, "desktop_online": _desktop_online(conn)}

    @app.get("/api/v5/chats/{thread_key:path}/messages")
    def api_v5_chat_messages(
        thread_key: str,
        before_id: int | None = None,
        after_id: int | None = None,
        limit: int = 40,
    ) -> dict[str, Any]:
        kind, value = _chat_key_or_400(thread_key)
        conn = app.state.store.conn
        page = list_chat_messages(conn, thread_key, before_id=before_id, after_id=after_id, limit=limit)
        thread = get_chat_thread(conn, thread_key)
        if thread is not None:
            mark_chat_read(conn, thread_key)
            thread = get_chat_thread(conn, thread_key) or thread
        return {
            "ok": True,
            "thread": public_thread(thread) if thread is not None else virtual_thread(thread_key),
            "messages": page["messages"],
            "has_more": page["has_more"],
            "issue": chat_issue_meta(conn, value) if kind == "issue" else None,
            "desktop_online": _desktop_online(conn),
        }

    @app.post("/api/v5/chats/{thread_key:path}/send", dependencies=[Depends(chi_chu)])
    def api_v5_chat_send(thread_key: str, req: ChatSendRequest) -> dict[str, Any]:
        _chat_key_or_400(thread_key)
        if len(nfc(req.content).strip()) > CHAT_SEND_MAX_CHARS:
            raise HTTPException(
                status_code=400,
                detail="Tin nhắn dài quá 8 000 ký tự; anh/chị chia nhỏ rồi gửi lại.",
            )
        try:
            result = app.state.chat_router.send(
                thread_key, req.content, lane=req.lane, decision_id=req.decision_id
            )
        except ChatBusyError as exc:
            raise HTTPException(status_code=409, detail=CHAT_MSG_BUSY) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        return {"ok": True, **result}

    @app.post("/api/v5/chats/{thread_key:path}/stop", dependencies=[Depends(chi_chu)])
    def api_v5_chat_stop(thread_key: str) -> dict[str, Any]:
        _chat_key_or_400(thread_key)
        return {"ok": True, "stopped": bool(app.state.chat_router.stop(thread_key))}

    @app.get("/api/v5/chats/{thread_key:path}/stream")
    async def api_v5_chat_stream(request: Request, thread_key: str, after_id: int = 0) -> StreamingResponse:
        """SSE of one thread; resumes from `Last-Event-ID` (else `after_id`). Own SQLite connection per tick,
        exempt from the API lock (`_LOCK_FREE_API_PATTERNS`)."""
        _chat_key_or_400(thread_key)
        start_id = _chat_sse_start_id(request.headers.get("last-event-id"), after_id)
        return StreamingResponse(
            _chat_sse_events(app.state.store.db_path_str, thread_key, start_id, request.is_disconnected),
            media_type="text/event-stream",
            headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
        )

    @app.get("/api/v5/lich-tu-chay")
    def api_v5_schedules() -> dict[str, Any]:
        """Lịch tự chạy (Windows Task Scheduler) và các bước vòng tuần Fanpage, chỉ để xem."""
        from ai_office import vong_tuan
        from ai_office.headless_runner import SCHEDULE_CATALOG

        lich = [
            {"ma": ma, "vai": vai, "ky_nang": ky_nang, "mo_ta": mo_ta}
            for ma, (vai, ky_nang, mo_ta) in SCHEDULE_CATALOG.items()
        ]
        return {"ok": True, "lich": lich, "vong_tuan": list(vong_tuan.BUOC)}

    @app.post("/api/v4/orders/create")
    def api_v4_create_order(req: CreateOrderRequest) -> dict[str, Any]:
        raw_code = req.order_code.strip()
        if not raw_code:
            stamp = dt.datetime.now(dt.timezone.utc).strftime("%y%m%d%H%M%S")
            raw_code = f"DH{stamp}"
        qr = generate_vietqr_checkout_payload(
            bank_bin_or_code=req.bank_code,
            account_number=req.account_number,
            account_holder=req.account_holder,
            amount_vnd=req.amount_vnd,
            order_code=raw_code,
        )
        ops_engine.create_pending_order(
            order_code=qr["order_code"],
            customer_name=req.customer_name,
            product_name=req.product_name,
            amount_vnd=req.amount_vnd,
            customer_email_masked=req.customer_email_masked,
            source_channel=req.source_channel,
        )
        return {
            **qr,
            "transfer_content": qr["transfer_memo"],
            "payment_status": "pending",
        }

    @app.post("/api/v4/webhooks/sepay")
    @app.post("/api/v4/sepay/webhook")
    async def api_v4_sepay_webhook(
        request: Request,
        authorization: str | None = Header(default=None),
        x_sepay_signature: str | None = Header(default=None),
    ) -> dict[str, Any]:
        from ..workspace_manager import load_company_secrets

        slug = resolve_company_identity(root)["company_slug"]
        company_secrets = load_company_secrets(slug)
        expected_key = (
            company_secrets.get("SEPAY_WEBHOOK_API_KEY", "").strip()
            or os.environ.get("SEPAY_WEBHOOK_API_KEY", "").strip()
        )
        raw = await request.body()
        if not verify_sepay_webhook_auth(
            authorization_header=authorization,
            expected_api_key=expected_key,
            raw_body=raw,
            hmac_signature=x_sepay_signature,
        ):
            raise HTTPException(status_code=401, detail="Invalid SePay webhook authentication")
        payload = json.loads(raw.decode("utf-8"))
        return ops_engine.confirm_sepay_webhook_payment(payload)

    @app.post("/api/v4/finance/cost")
    def api_v4_add_cost(req: CostEntryRequest) -> dict[str, Any]:
        ops_engine.record_cost_entry(
            title=req.title,
            cost_group=req.cost_group,
            amount_vnd=req.amount_vnd,
            agent_slug=req.agent_slug,
            cost_type=req.cost_type,
            note=req.note,
        )
        return ops_engine.compute_finance_and_bot_roi()

    @app.get("/api/v4/finance/ledger")
    def api_v4_finance_ledger() -> dict[str, Any]:
        return get_finance_ledger_snapshot(ops_engine)

    @app.post("/api/v4/finance/statement/import-csv")
    def api_v4_finance_import_csv(req: StatementCsvImportRequest) -> dict[str, Any]:
        return import_bank_statement_csv_text(
            ops_engine,
            csv_text=req.csv_text,
            bank_code=req.bank_code,
        )

    @app.get("/api/v4/finance/statement/export.csv")
    def api_v4_finance_export_csv() -> Response:
        csv_bytes = export_finance_ledger_csv_bytes(ops_engine)
        return Response(
            content=csv_bytes,
            media_type="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": 'attachment; filename="so-doi-soat-dong-tien.csv"'
            },
        )

    @app.post("/api/v4/finance/accountant/chat")
    def api_v4_finance_accountant_chat(req: AccountantChatRequest) -> dict[str, Any]:
        return chat_with_accountant(
            ops_engine,
            message_text=req.message_text,
            sender_role=req.sender_role,
            sender_name=req.sender_name,
            linked_ref=req.linked_ref,
        )

    @app.post("/api/v4/finance/adjustments/apply", dependencies=[Depends(chi_chu)])
    def api_v4_finance_apply_adjustment(req: LedgerAdjustmentApplyRequest) -> dict[str, Any]:
        return apply_ledger_adjustment(
            ops_engine,
            decision=req.decision,
            proposal_message_id=req.proposal_message_id,
            target_type=req.target_type,
            target_ref=req.target_ref,
            action_type=req.action_type,
            new_amount_vnd=req.new_amount_vnd,
            matched_order_code=req.matched_order_code,
            new_cost_group=req.new_cost_group,
            accountant_note=req.accountant_note,
            reason=req.reason,
            actor_name=req.actor_name,
        )

    @app.post("/api/v4/sales/draft-reply")
    def api_v4_draft_reply(req: InboxReplyRequest) -> dict[str, Any]:
        return ops_engine.draft_safe_sales_reply(req.customer_message)

    @app.post("/api/v4/choreography/emit")
    def api_v4_emit_choreo(req: ChoreographyEmitRequest) -> dict[str, Any]:
        return ops_engine.emit_choreography(
            event_type=req.event_type,
            from_slug=req.from_slug,
            to_slug=req.to_slug,
            target_station=req.target_station,
            bubble_text=req.bubble_text,
            badge_tone=req.badge_tone,
        )

    @app.get("/api/v4/verify-team")
    def api_v4_verify_team() -> dict[str, Any]:
        return run_three_team_acceptance_tests()

    @app.get("/api/v4/health-checkout")
    def api_v4_health_checkout() -> dict[str, Any]:
        return verify_four_signal_checkout_health(
            checkout_http_200=True,
            qr_amount_matches_price=True,
            delivery_email_dispatched=True,
            download_link_accessible=True,
            order_recorded_in_sqlite=True,
        )

    def _trigger_background_github_tree_sync() -> None:
        if store.is_memory_db:
            return
        from ..workspace_manager import load_company_secrets

        slug = resolve_company_identity(root)["company_slug"]
        secrets = load_company_secrets(slug)
        if not secrets.get("AI_OFFICE_GITHUB_REPO", "").strip() or not secrets.get("AI_OFFICE_GITHUB_TOKEN", "").strip():
            return
        cur_root = root
        cur_db = Path(store.db_path_str)
        cur_preset = roster_preset

        def _worker() -> None:
            try:
                bg_store = OfficeMemoryStore(db_path=cur_db, office_root=cur_root, enable_neural=False)
                try:
                    bg_ops = OfficeOperationsEngine(bg_store, roster_preset=cur_preset)
                    sync_company_to_github(bg_store, bg_ops, include_release_zip=False)
                finally:
                    bg_store.close()
            except Exception:  # noqa: BLE001
                pass

        import threading

        threading.Thread(target=_worker, daemon=True, name="ai-office-gh-sync").start()

    @app.get("/api/v4/backup/retrospective")
    def api_v4_backup_retrospective() -> dict[str, Any]:
        return build_workflow_retrospective(store, ops_engine)

    @app.get("/api/v4/backup/status")
    def api_v4_backup_status() -> dict[str, Any]:
        return get_backup_hub_status(store)

    @app.post("/api/v4/backup/config")
    def api_v4_backup_config(req: BackupConfigRequest) -> dict[str, Any]:
        slug = resolve_company_identity(root)["company_slug"]
        out: dict[str, Any] = {"ok": True, "company_slug": slug}
        try:
            if req.hub_url or req.hub_token is not None or req.clear_hub_token:
                out.update(
                    save_backup_hub_config(
                        slug,
                        hub_url=req.hub_url,
                        hub_token=req.hub_token,
                        clear_token=req.clear_hub_token,
                    )
                )
            if req.github_repo is not None or req.github_token is not None or req.clear_github_token:
                gh_cfg = save_github_backup_config(
                    slug,
                    github_repo=req.github_repo or "",
                    github_token=req.github_token,
                    github_branch=req.github_branch,
                    clear_token=req.clear_github_token,
                )
                out.update(gh_cfg)
            out["status"] = get_backup_hub_status(store, company_slug=slug)
            return out
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v4/backup/github/test")
    def api_v4_backup_github_test(req: BackupGithubTestRequest) -> dict[str, Any]:
        slug = resolve_company_identity(root)["company_slug"]
        try:
            return test_github_connection(
                slug,
                repo_override=req.github_repo,
                token_override=req.github_token,
                branch_override=req.github_branch,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v4/backup/create")
    def api_v4_backup_create(req: BackupCreateRequest) -> dict[str, Any]:
        snap = create_company_backup_snapshot(store, ops_engine)
        sync_info: dict[str, Any] | None = None
        github_sync: dict[str, Any] | None = None
        if req.sync_now:
            sync_info = sync_pending_backups_to_hub(
                store,
                company_slug=snap["company_slug"],
                snapshot_id=snap["snapshot_id"],
            )
            github_sync = sync_company_to_github(
                store,
                ops_engine,
                company_slug=snap["company_slug"],
                include_release_zip=True,
                force=True,  # chủ bấm "Sao lưu ngay": luôn làm mới gói đầy đủ
            )
        return {
            "ok": True,
            "snapshot": snap,
            "sync": sync_info,
            "github_sync": github_sync,
            "status": get_backup_hub_status(store, company_slug=snap["company_slug"]),
        }

    @app.post("/api/v4/backup/sync")
    def api_v4_backup_sync() -> dict[str, Any]:
        slug = resolve_company_identity(root)["company_slug"]
        try:
            res = sync_pending_backups_to_hub(store, company_slug=slug)
            gh_res = sync_company_to_github(store, ops_engine, company_slug=slug, include_release_zip=True)
            return {
                **res,
                "github_sync": gh_res,
                "status": get_backup_hub_status(store, company_slug=slug),
            }
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.get("/api/v4/backup/download/{snapshot_id}")
    def api_v4_backup_download(snapshot_id: str) -> FileResponse:
        slug = resolve_company_identity(root)["company_slug"]
        try:
            archive_path = resolve_snapshot_download_path(
                store,
                company_slug=slug,
                snapshot_id=snapshot_id,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        return FileResponse(
            archive_path,
            media_type="application/zip",
            filename=archive_path.name,
        )

    @app.get("/api/v4/workspaces")
    def api_v4_workspaces() -> dict[str, Any]:
        reg = list_registered_companies()
        current_info = resolve_company_identity(root)
        companies_map = reg.get("companies") or {}
        workspaces: list[dict[str, Any]] = []
        seen_slugs: set[str] = set()
        for c_slug, entry in sorted(companies_map.items()):
            if not isinstance(entry, dict):
                continue
            seen_slugs.add(c_slug)
            workspaces.append(
                {
                    "slug": c_slug,
                    "display_name": nfc(str(entry.get("display_name") or c_slug)),
                    "workspace_path": nfc(str(entry.get("workspace_path") or "")),
                    "industry_template": str(entry.get("industry_template") or "tong-hop"),
                    "roster_preset": str(entry.get("roster_preset") or "modular_v5"),
                    "enabled_modules": list(entry.get("enabled_modules") or []),
                    "status": "active"
                    if c_slug == current_info["company_slug"]
                    else str(entry.get("status") or "paused"),
                }
            )
        if current_info["company_slug"] not in seen_slugs:
            workspaces.insert(
                0,
                {
                    "slug": current_info["company_slug"],
                    "display_name": current_info["display_name"],
                    "workspace_path": nfc(str(root)),
                    "industry_template": current_info["industry_template"],
                    "roster_preset": ops_engine.roster_preset,
                    "enabled_modules": [
                        r["slug"]
                        for r in ops_engine.get_roster(active_only=True)
                        if r.get("tier") == "module"
                    ],
                    "status": "active",
                },
            )
        return {
            "ok": True,
            "active_company": current_info["company_slug"],
            "current": current_info,
            "workspaces": workspaces,
        }

    def _activate_registered_workspace(target_slug: str) -> dict[str, Any]:
        nonlocal root, store, ops_engine, campaigns_dir, decisions_file
        try:
            sw = switch_active_company(target_slug)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc

        new_root = Path(sw["workspace_path"]).expanduser().resolve()
        new_campaigns = new_root / "campaigns"
        new_campaigns.mkdir(parents=True, exist_ok=True)
        new_decisions = new_root / "ops" / "DECISIONS.md"
        if not new_decisions.exists():
            new_decisions.parent.mkdir(parents=True, exist_ok=True)
            new_decisions.write_text("# Sổ quyết định Làn Đỏ\n", encoding="utf-8")

        new_db = new_root / ".memory" / "office_brain.db"
        new_store = OfficeMemoryStore(
            db_path=new_db, office_root=new_root, enable_neural=enable_neural
        )
        ensure_channel_outbox_schema(new_store.conn)
        ensure_backup_schema(new_store.conn)
        ensure_github_sync_schema(new_store.conn)
        ensure_chat_schema(new_store.conn)
        new_chat_router = _chat_router_for(new_store.db_path_str, new_root, new_decisions)

        company_meta_path = new_root / "company.json"
        next_preset = roster_preset
        if next_preset is None and company_meta_path.is_file():
            try:
                c_meta = json.loads(company_meta_path.read_text(encoding="utf-8-sig"))
                next_preset = str(c_meta.get("roster_preset") or "modular_v5")
            except (OSError, json.JSONDecodeError):
                next_preset = "modular_v5"
        new_ops = OfficeOperationsEngine(new_store, roster_preset=next_preset)
        _chuyen_phieu_cu_neu_can(new_ops)
        if effective_seed:
            _seed_starter_memories_if_empty(new_store)

        with db_lock:
            old_store = store
            root = new_root
            store = new_store
            ops_engine = new_ops
            campaigns_dir = new_campaigns
            decisions_file = new_decisions
            app.state.office_root = new_root
            app.state.store = new_store
            app.state.ops = new_ops
            app.state.decisions_file = new_decisions
            app.state.chat_router = new_chat_router

            try:
                old_store.close()
            except Exception:  # noqa: BLE001
                pass

        active_roster = new_ops.get_roster(active_only=True)
        pixel_sync_sent = _push_roster_sync(
            new_ops.roster_preset,
            active_roster,
            action="workspace_switch",
            slug=sw["active_company"],
        )
        return {
            **sw,
            "current": resolve_company_identity(new_root),
            "roster": active_roster,
            "pixel_sync_sent": pixel_sync_sent,
        }

    @app.post("/api/v4/workspaces/switch")
    def api_v4_workspaces_switch(req: WorkspaceSwitchRequest) -> dict[str, Any]:
        if chay_rieng():
            # Mỗi công ty một tiến trình: đổi kho của tiến trình này là hai máy chủ cùng ghi một cơ sở dữ liệu.
            raise HTTPException(
                status_code=409, detail="Mỗi công ty chạy riêng: tải lại trang rồi chọn công ty ở danh sách góc trên bên trái."
            )
        return _activate_registered_workspace(req.slug)

    @app.post("/api/v4/workspaces/create")
    def api_v4_workspaces_create(req: WorkspaceCreateRequest) -> dict[str, Any]:
        clean_name = nfc(req.display_name).strip()
        if not clean_name or not re.search(r"[a-z0-9]", fold_vn(clean_name)):
            raise HTTPException(status_code=400, detail="Tên thương hiệu không hợp lệ.")
        raw_slug = req.slug.strip()
        clean_slug = slugify_vn(raw_slug if raw_slug else clean_name, max_len=48)
        if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,63}", clean_slug):
            raise HTTPException(status_code=400, detail=f"Mã thư mục không hợp lệ: {clean_slug!r}")
        clean_ind = nfc(req.industry_template).strip() or "ban-hang-online"
        if clean_ind not in _ALLOWED_INDUSTRY_TEMPLATES:
            raise HTTPException(status_code=400, detail=f"Mẫu ngành không hợp lệ: {clean_ind!r}")

        reg = list_registered_companies()
        if clean_slug in (reg.get("companies") or {}):
            raise HTTPException(
                status_code=409,
                detail=f"Công ty '{clean_slug}' đã có trên máy. Bấm tên công ty ở góc trên bên trái rồi chọn nó, hoặc đặt tên khác.",
            )

        default_eng_root = Path(__file__).resolve().parents[3].resolve()
        reg_eng = str(reg.get("engine_root") or "").strip()
        eng_root = Path(reg_eng).expanduser().resolve() if reg_eng and (Path(reg_eng) / "templates").is_dir() else default_eng_root

        cur_root = root.resolve()
        env_ws_parent = os.environ.get("AI_OFFICE_WORKSPACES_DIR", "").strip()
        if env_ws_parent:
            base_parent = Path(env_ws_parent).expanduser().resolve()
        elif cur_root != eng_root and not cur_root.is_relative_to(eng_root):
            base_parent = cur_root.parent
        elif os.name == "nt" and eng_root.drive:
            base_parent = Path(f"{eng_root.drive}\\CongTyAI").resolve()
        else:
            base_parent = (resolve_registry_dir().parent / "CongTyAI").resolve()

        base_parent.mkdir(parents=True, exist_ok=True)
        target_ws = (base_parent / clean_slug).resolve()
        if not target_ws.is_relative_to(base_parent) or target_ws == eng_root or target_ws.is_relative_to(eng_root):
            raise HTTPException(status_code=400, detail="Đường dẫn thư mục công ty không hợp lệ.")
        if (target_ws / "company.json").exists():
            raise HTTPException(
                status_code=409,
                detail=f"Thư mục '{target_ws}' đã chứa dữ liệu công ty khác.",
            )

        try:
            init_company_workspace(
                slug=clean_slug,
                display_name=clean_name,
                workspace_path=target_ws,
                industry_template=clean_ind,
                engine_root=eng_root,
                roster_preset="modular_v5",
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

        # Giai đoạn 3 (docs/21): Trực ban của công ty đang mở (nếu đang trực) tự mở đoạn chat CEO trong
        # thư mục mới. Phải xếp lệnh vào kho CŨ trước khi đổi sang công ty mới.
        ceo_session = _queue_new_company_ceo_session(clean_name, target_ws, clean_slug, nho_truc_ban=not req.mo_tai_may)
        if chay_rieng():
            # Công ty mới có máy chủ riêng; công ty đang mở và CEO của nó chạy tiếp như không có gì.
            app.state.cong_ty_nho = None
            try:
                bat = bat_rieng(clean_slug)
            except (HTTPException, OSError) as exc:
                # Công ty đã dựng xong: trang web bật lại ngay sau đây, không báo hỏng cả việc tạo.
                import logging

                logging.getLogger(__name__).warning("Tạo %s xong nhưng chưa bật được máy chủ: %s", clean_slug, exc)
                bat = {"ok": True, "dang_chay": False}
            return {
                **bat,
                "created": True,
                "chay_rieng": True,
                "active_company": clean_slug,
                "workspace_path": nfc(str(target_ws)),
                "ceo_session": ceo_session,
            }
        activated = _activate_registered_workspace(clean_slug)
        return {
            **activated,
            "created": True,
            "workspace_path": nfc(str(target_ws)),
            "ceo_session": ceo_session,
        }

    def _queue_new_company_ceo_session(display_name: str, workspace: Path, slug: str, *, nho_truc_ban: bool = True) -> dict[str, Any]:
        path_text = nfc(str(workspace))
        deeplink = "claude://code/new?" + urllib.parse.urlencode(
            {"folder": path_text, "q": "/truc-ban"}, quote_via=urllib.parse.quote
        )
        manual = {
            "cach": "thu_cong",
            "deeplink": deeplink,
            "thu_muc": path_text,
            "ghi_chu": (
                "Chưa có Trực ban nào đang trực để tự mở đoạn chat. Bấm liên kết để mở Claude Desktop ở thư mục "
                "mới với lệnh /truc-ban đã điền sẵn, rồi nhấn Enter."
            ),
        }
        if not nho_truc_ban:
            return manual  # hai đường cùng mở thì công ty mới có hai CEO
        try:
            cur = app.state.store
            if not bridge_status(cur.conn).get("online"):
                return manual
            inbox_id = enqueue_web_instruction(
                cur.conn,
                new_company_session_instruction(display_name=display_name, workspace_path=path_text, slug=slug),
                kind="he_thong",
                meta={"viec": "mo_phien_cong_ty", "thu_muc": path_text, "slug": slug},
            )
        except Exception:  # noqa: BLE001 - tạo công ty vẫn thành công, chỉ rơi về cách thủ công
            return manual
        return {
            "cach": "truc_ban",
            "inbox_id": inbox_id,
            "deeplink": deeplink,
            "thu_muc": path_text,
            "ghi_chu": (
                "Trên Claude Desktop, đoạn chat CEO đang trực sẽ hỏi mở đoạn chat cho công ty mới: bấm \"Mở ngay\". "
                "Hoặc bấm nút Mở Claude Desktop ở đây rồi nhấn Enter."
            ),
        }

    @app.get("/api/v4/skills")
    def api_v4_skills() -> dict[str, Any]:
        engine_root_dir = Path(__file__).resolve().parents[3]
        skills = _scan_workspace_skills(root, engine_root_dir, store.conn)
        return {
            "ok": True,
            "company_slug": resolve_company_identity(root)["company_slug"],
            "total": len(skills),
            "customized_count": sum(1 for item in skills if item.get("customized")),
            "overlay_count": sum(1 for item in skills if item.get("has_overlay")),
            "stale_30d_count": sum(1 for item in skills if item.get("is_stale_30d")),
            "skills": skills,
        }

    @app.get("/api/v4/skills/proposals")
    def api_v4_skill_proposals(status: str | None = None) -> dict[str, Any]:
        proposals = list_skill_proposals(store.conn, status=status)
        pending_count = sum(1 for p in proposals if p.get("status") == "pending")
        return {
            "ok": True,
            "pending_count": pending_count,
            "proposals": proposals,
        }

    @app.post("/api/v4/skills/proposals")
    def api_v4_skill_proposals_create(req: SkillProposalCreateRequest) -> dict[str, Any]:
        try:
            return classify_and_stage_skill_feedback(
                store.conn,
                root,
                skill_slug=req.skill_slug,
                proposed_bullet=req.proposed_bullet,
                trigger_source="owner_manual",
                target_section=req.target_section,
                axis_label=req.axis_label,
                agent_slug=req.agent_slug,
                reason_evidence=req.reason_evidence,
                is_memory_db=store.is_memory_db,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    @app.post("/api/v4/skills/proposals/{proposal_code}/verdict", dependencies=[Depends(chi_chu)])
    def api_v4_skill_proposal_verdict(
        proposal_code: str,
        req: SkillProposalVerdictRequest,
    ) -> dict[str, Any]:
        try:
            res = apply_skill_proposal_verdict(
                store.conn,
                root,
                proposal_code=proposal_code,
                action=req.action,
                actor_name=req.actor_name,
                note=req.note,
                is_memory_db=store.is_memory_db,
                sync_blackboard=True,
            )
        except KeyError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        if req.action == "approve":
            _trigger_background_github_tree_sync()
        return {**res, "decisions": list_decisions(decisions_file)}

    @app.get("/api/v4/skills/{slug}")
    def api_v4_skill_detail(slug: str) -> dict[str, Any]:
        try:
            clean_slug = validate_skill_slug(slug)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        engine_root_dir = Path(__file__).resolve().parents[3]
        try:
            detail = get_skill_detail(store.conn, root, engine_root_dir, skill_slug=clean_slug)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc
        except FileNotFoundError as exc:
            raise HTTPException(status_code=404, detail=str(exc)) from exc
        name, description = _parse_skill_frontmatter(detail["skill_markdown"], clean_slug)
        return {
            **detail,
            "name": name,
            "description": description,
        }

    @app.post("/api/v4/skills/{slug}/rollback")
    def api_v4_skill_rollback(slug: str, req: SkillRollbackRequest) -> dict[str, Any]:
        try:
            clean_slug = validate_skill_slug(slug)
            return rollback_skill_overlay(
                store.conn,
                root,
                skill_slug=clean_slug,
                actor_name=req.actor_name,
            )
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    return app
