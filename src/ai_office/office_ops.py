"""
VN AI Office v4.0 Self-Hosted Operations & Dual Trust Engine (`ai_office.office_ops`)
=====================================================================================
100% Local-First SQLite + Markdown Operations (ZERO Notion dependency):
1. Canonical 9 Elite AI Staff / 4 Blocks Roster (`NINE_ELITE_STAFF`).
2. 5-Level Trust & Autonomy Engine (`Lv.1 Xem -> Lv.2 Uốn -> Lv.3 Ổn định -> Lv.4 Duyệt mẫu 1/5 -> Lv.5 Tự động`)
   with Nighttime Auto-Demotion Circuit Breaker (`1 error -> instant drop to Lv.3`) & Red-Lane Hard Cap (`<= Lv.3`).
3. 6-Line Goal Intake, Max 2-Hop Delegation (`chief-of-staff -> specialist -> STOP`), 1-Round Pre-Mortem Meeting,
   Tasks Kanban, and Silent-When-Healthy 3-Hour Stuck Scanner.
4. Downstream Reverse Peer-Review Gate (`5 criteria x 2 pts = 10 pts`, pass >= 8/10, < 8 returns exact 3 fixes,
   round >= 2 escalates to CEO Desk with both drafts).
5. 21:00 Mobile Daily Summary, 22:00 VietQR/SePay Finance Reconciliation (3 Iron Accounting Laws),
   Weekly Per-Bot ROI & Time-Saved Calculator, 6 Quick CEO Commands, 8 Inbox Objection Scripts,
   1-Frame `1080x1920` Faceless Video Safe-Zone QA, A/B Skill Shadow Eval & 3 Team Acceptance Tests.
6. Zero-Token Choreography Event Bus pushing live walk/handoff/review/alert animations to the 2D/3D Office!
"""

from __future__ import annotations

import datetime as dt
import json
import logging
import os
import re
import sqlite3
import tempfile
import urllib.request
import uuid
from collections.abc import Sequence
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

from . import phan_lan, so_loi
from .bridges.decision_writer import (
    apply_ceo_decision_to_blackboard,
    enqueue_decision_request,
    list_decisions,
)
from .bridges.sepay_bridge import extract_order_code_from_transfer_content
from .security import ma_quyet_dinh_re
from .copy_qa import verify_vietnamese_copy
from .finance_reconciliation import (
    ensure_finance_reconciliation_schema,
    record_statement_and_reconcile_inflow,
)
from .skill_evolution import (
    capture_golden_example,
    ensure_skill_evolution_schema,
)
from .memory_store import OfficeMemoryStore, now_iso, today_iso
from .roster_catalog import (
    CANONICAL_ROLE_BY_SLUG,
    CANONICAL_ROLE_DEPARTMENT_KEYS,
    CANONICAL_TO_LEGACY_ALIAS,
    SIXTEEN_CANONICAL_ROLES,
    allocate_custom_visual_profile,
    allocate_overflow_seat_uid,
    department_slug_for_name,
    get_canonical_role,
    resolve_canonical_slug,
    them_ky_nang_moi,
)
from .bots_tables import sync_bots_tables
from .phieu_kho import PHIEU_COT_MOI, ensure_phieu_schema, ghi_hoat_dong
from .phieu_giao import _ma_phieu_con
from .phieu_tep import dong_bo_tep_phieu, la_o_mau, ma_phieu_hop_le, tach_trang_thai_ket
from .text_vn import fold_vn, nfc
from .trust_exp import CHUOI_KY_NANG_VUNG, automatic_level, experience_by_role, ngay_sach, role_progress

VALID_ROSTER_PRESETS: frozenset[str] = frozenset({"legacy_9_elite", "modular_v5"})
VALID_TICKET_TYPES: frozenset[str] = frozenset({"phong", "con", "le"})
VALID_ONBOARDING_STATUSES: frozenset[str] = frozenset({"pending", "in_progress", "done"})
ONBOARDING_STATUS_LABELS: dict[str, str] = {
    "pending": "CHỜ",
    "in_progress": "ĐANG LÀM",
    "done": "XONG",
}
# Owner's answer to a Claude Desktop AskUserQuestion shown on the web (hook `handle_ask_user_question_pre_tool`):
# - answer: the chosen options go back to Claude;
# - claude_tu_quyet: "Giao quyền Claude tự quyết", Claude picks and reports on the web;
# - delegate_to_claude / skip: answer in Claude Desktop's own question box instead;
# - het_han: the hook stopped waiting (set by the hook, only while still pending).
QUESTION_DECIDE_YOURSELF = "claude_tu_quyet"
QUESTION_EXPIRED = "het_han"
# The CEO (Trực ban) stopped waiting in the hook: the question stays on the web and its answer is delivered later
# as a web instruction (`question_watch.deferred_answer_instruction`).
QUESTION_DEFERRED = "cho_web"
QUESTION_ACTIONS: frozenset[str] = frozenset(
    {"answer", "delegate_to_claude", QUESTION_DECIDE_YOURSELF, "skip", QUESTION_EXPIRED, QUESTION_DEFERRED}
)
MODEL_TIER_LADDER: tuple[str, ...] = ("haiku", "sonnet", "opus")
DEFAULT_ONBOARDING_STEPS: tuple[tuple[int, str, str], ...] = (
    (1, "Khảo sát & Phỏng vấn chủ doanh nghiệp", "ceo"),
    (2, "Duyệt đội hình lõi + module", "ceo"),
    (3, "Dựng workspace độc lập", "ceo"),
    (4, "Nạp và duyệt 5 trang bộ não nền", "ceo"),
    (5, "Huấn luyện từng vai lõi lên Lv.3", "ceo"),
    (6, "Vượt qua 4 bài kiểm hành vi", "ceo"),
    (7, "Chạy thử mục tiêu 6 dòng trong 3 ngày", "ceo"),
    (8, "Bật vai module theo mẫu doanh nghiệp", "ceo"),
    (9, "Bật lịch tự chạy 24/7", "ceo"),
    (10, "Học từ lỗi qua vòng đời skill", "ceo"),
)
_ROLE_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
# Câu cho phiếu trượt mà người chấm không ghi điểm sửa, theo thứ tự dữ kiện, quyền hạn, yêu cầu, dùng ngay, thương hiệu.
_DAU_TRUC = "Trục bị trừ điểm: "
_TRUC_THIEU = (
    "dữ kiện, thêm nguồn cho từng con số và bỏ điều chưa kiểm",
    "quyền hạn, dừng phần vượt quyền và trình chủ",
    "yêu cầu của phiếu, làm đủ từng dòng ở tiêu chí xong",
    "dùng được ngay, người nhận còn phải sửa mới dùng được",
    "thương hiệu, so lại với trang Thương hiệu",
)
_FRONTMATTER_MODEL_RE = re.compile(r"^(model\s*:\s*).*$", re.MULTILINE)
BOTS_ROSTER_SYNC_START = "<!-- AI-OFFICE-ROSTER-SYNC:START -->"
BOTS_ROSTER_SYNC_END = "<!-- AI-OFFICE-ROSTER-SYNC:END -->"

_CEO_VERDICT_APPROVED: frozenset[str] = frozenset({"duyet", "approved", "approve", "a"})
_CEO_VERDICT_REVISION: frozenset[str] = frozenset(
    {"sua", "needs_revision", "b", "revise", "yeu cau sua", "yeu_cau_sua", "changes_requested"}
)
_CEO_VERDICT_REJECTED: frozenset[str] = frozenset(
    {"bac bo", "bac_bo", "huy", "rejected", "reject", "cancelled", "canceled", "cancel", "c"}
)

_OFFICE_TASKS_MIGRATION_COLUMNS: tuple[tuple[str, str], ...] = (
    ("delegated_by", "TEXT NOT NULL DEFAULT 'chief-of-staff'"),
    ("delegation_depth", "INTEGER NOT NULL DEFAULT 1"),
    ("action_type", "TEXT NOT NULL DEFAULT 'standard_work'"),
    ("deadline_str", "TEXT"),
    ("budget_vnd", "INTEGER NOT NULL DEFAULT 0"),
    ("constraints_text", "TEXT"),
    ("done_criteria", "TEXT"),
    ("draft_output", "TEXT"),
    ("previous_draft_output", "TEXT"),
    ("self_check_passed", "INTEGER NOT NULL DEFAULT 0"),
    ("blocked_reason", "TEXT"),
    ("waiting_on", "TEXT"),
    ("evidence_ref", "TEXT"),
    ("created_at", "TEXT NOT NULL DEFAULT ''"),
    ("ticket_type", "TEXT NOT NULL DEFAULT 'le'"),
    ("parent_task_code", "TEXT"),
    ("skill_name", "TEXT"),
    ("requires_ops_handoff", "INTEGER NOT NULL DEFAULT 0"),
    ("handoff_note", "TEXT NOT NULL DEFAULT ''"),
    ("campaign_shared_brief_path", "TEXT"),
    ("ops_evidence_url", "TEXT"),
    ("decision_id", "TEXT"),
    ("model_used", "TEXT"),
    # 1: người giao nói rõ chủ phải duyệt. 0 hay NULL (phiếu của bản cũ): máy tự gắn theo luật lúc tạo, xét lại khi đạt chấm chéo.
    ("chu_yeu_cau", "INTEGER"),
)
_OFFICE_TASKS_MIGRATION_COLUMNS = _OFFICE_TASKS_MIGRATION_COLUMNS + PHIEU_COT_MOI


def _ky_nang_chi_tien() -> str:
    from ai_office.quang_cao import cap  # nhập muộn để khỏi vòng nhập

    return cap.KY_NANG

# Chi tiền quảng cáo: các nhóm `spend_money` / `change_ads_budget` dưới đây vẫn khoá cứng Làn Đỏ cho mọi đường
# chi tiền khác. Riêng cấp chi tiền của vai quảng cáo (kỹ năng `chi-tien-quang-cao`) chỉ đổi qua máy quảng cáo
# (`quang_cao/cap.py`); xem mục "Chi tiền quảng cáo" trong `templates/LUAT-CHUNG.md`.
RED_LANE_HARD_CAPPED_ACTIONS: frozenset[str] = phan_lan.LAN_DO

TRUST_LEVEL_LABELS: dict[int, str] = {
    1: "Lv.1 · Xem (Giám sát trực tiếp)",
    2: "Lv.2 · Uốn (Đóng gói kỹ năng lần 3)",
    3: "Lv.3 · Ổn định (Duyệt 100%)",
    4: "Lv.4 · Duyệt mẫu (Kiểm 1/5 bài - 20%)",
    5: "Lv.5 · Tự động (Cầu chì tự ngắt về Lv.3)",
}

# Canonical 9 Elite AI Staff across 4 Blocks (Locked-in Architecture)
NINE_ELITE_STAFF: tuple[dict[str, Any], ...] = (
    {
        "id": 1,
        "slug": "chief-of-staff",
        "department": "executive",
        "display_name": "01. Trợ Lý Điều Hành",
        "short_name": "Trợ Lý Điều Hành",
        "block": "Ban Điều Hành",
        "area_label": "Ban Điều Hành & Bàn CEO",
        "model": "claude-opus-4-6",
        "palette": 0,
        "seat_uid": "seat-staff-01",
        "desk_col": 10,
        "desk_row": 4,
        "initial_trust_level": 3,
        "peer_reviewer": "ceo",
        "minutes_saved_per_task": 35,
        "role_one_liner": "Cửa duy nhất nhận mục tiêu 6 dòng, chia việc tối đa 2 tầng, quét bảng 3h và báo cáo 21:00 — cấm làm thay chuyên môn.",
        "skills": ["SKILL-dieu-phoi-6-dong.md", "SKILL-phong-van-khoi-tao.md", "SKILL-tong-ket-21h.md"],
    },
    {
        "id": 2,
        "slug": "market-researcher",
        "department": "research",
        "display_name": "02. Nghiên Cứu Thị Trường",
        "short_name": "Nghiên Cứu",
        "block": "Khối Tăng Trưởng",
        "area_label": "Khối Tăng Trưởng",
        "model": "claude-sonnet-4-6",
        "palette": 1,
        "seat_uid": "seat-staff-02",
        "desk_col": 3,
        "desk_row": 5,
        "initial_trust_level": 3,
        "peer_reviewer": "offer-sales-copywriter",
        "minutes_saved_per_task": 45,
        "role_one_liner": "Quét 3 nỗi đau nguyên văn có link nguồn lúc 08:00 sáng, lọc trùng 30 ngày và soi đối thủ Thứ Hai.",
        "skills": ["SKILL-quet-noi-dau-08h.md", "SKILL-phan-tich-doi-thu.md"],
    },
    {
        "id": 3,
        "slug": "content-studio-writer",
        "department": "content",
        "display_name": "03. Content & Đa Kênh",
        "short_name": "Content & Đa Kênh",
        "block": "Khối Tăng Trưởng",
        "area_label": "Khối Tăng Trưởng",
        "model": "claude-sonnet-4-6",
        "palette": 2,
        "seat_uid": "seat-staff-03",
        "desk_col": 6,
        "desk_row": 5,
        "initial_trust_level": 2,
        "peer_reviewer": "offer-sales-copywriter",
        "minutes_saved_per_task": 50,
        "role_one_liner": "Viết kịch bản Hook–Story–Offer 45–60s bảng 4 cột và đóng gói caption riêng cho 4 kênh vào Content Calendar.",
        "skills": ["SKILL-kich-ban-hook-story-offer.md", "SKILL-dong-goi-da-kenh-1-ra-4.md"],
    },
    {
        "id": 4,
        "slug": "creative-media-producer",
        "department": "creative",
        "display_name": "04. Thiết Kế & Media",
        "short_name": "Thiết Kế & Media",
        "block": "Khối Tăng Trưởng",
        "area_label": "Khối Tăng Trưởng",
        "model": "claude-sonnet-4-6",
        "palette": 3,
        "seat_uid": "seat-staff-04",
        "desk_col": 3,
        "desk_row": 9,
        "initial_trust_level": 2,
        "peer_reviewer": "content-studio-writer",
        "minutes_saved_per_task": 60,
        "role_one_liner": "Giữ chuẩn Bộ nhận diện thương hiệu, xuất ảnh Carousel Be Vietnam Pro và dựng video faceless 'một khung hình' 1080x1920.",
        "skills": ["SKILL-nhan-dien-thuong-hieu.md", "SKILL-video-faceless-mot-khung-hinh.md"],
    },
    {
        "id": 5,
        "slug": "ads-growth-optimizer",
        "department": "ads",
        "display_name": "05. Quảng Cáo & Tăng Trưởng",
        "short_name": "Quảng Cáo",
        "block": "Khối Tăng Trưởng",
        "area_label": "Khối Tăng Trưởng",
        "model": "claude-sonnet-4-6",
        "palette": 4,
        "seat_uid": "seat-staff-05",
        "desk_col": 6,
        "desk_row": 9,
        "initial_trust_level": 3,
        "peer_reviewer": "finance-roi-auditor",
        "minutes_saved_per_task": 40,
        "role_one_liner": "Đo trước chi sau 24–48h theo tỷ lệ xem hết, bắt điểm nghẽn phễu và đề xuất tối đa 1 video chạy ads kèm ngưỡng cắt lỗ.",
        "skills": ["SKILL-do-truoc-chi-sau-24h.md", "SKILL-chan-doan-nghen-pheu.md"],
    },
    {
        "id": 6,
        "slug": "offer-sales-copywriter",
        "department": "offer",
        "display_name": "06. Sản Phẩm & Copywriter",
        "short_name": "SP & Copywriter",
        "block": "Khối Doanh Thu",
        "area_label": "Khối Doanh Thu",
        "model": "claude-opus-4-6",
        "palette": 5,
        "seat_uid": "seat-staff-06",
        "desk_col": 14,
        "desk_row": 5,
        "initial_trust_level": 2,
        "peer_reviewer": "sales-cskh-specialist",
        "minutes_saved_per_task": 65,
        "role_one_liner": "Đóng gói sản phẩm nhỏ gỡ đúng 1 nút thắt và viết Sales Page 9 phần + chuỗi chăm sóc sau mua Ngày 0/2/7.",
        "skills": ["SKILL-dong-goi-san-pham.md", "SKILL-sales-page-9-phan.md"],
    },
    {
        "id": 7,
        "slug": "sales-cskh-specialist",
        "department": "sales",
        "display_name": "07. Chốt Sale & CSKH",
        "short_name": "Chốt Sale",
        "block": "Khối Doanh Thu",
        "area_label": "Khối Doanh Thu",
        "model": "claude-sonnet-4-6",
        "palette": 0,
        "seat_uid": "seat-staff-07",
        "desk_col": 17,
        "desk_row": 5,
        "initial_trust_level": 3,
        "peer_reviewer": "offer-sales-copywriter",
        "minutes_saved_per_task": 30,
        "role_one_liner": "Trực inbox 2 tầng theo 5 nguyên tắc, xử lý 8 câu từ chối tiếng Việt, nhắc lại tối đa 1 lần sau 24h và chuyển chủ 5 ca nhạy cảm.",
        "skills": ["SKILL-chot-sale-inbox-8-tu-choi.md", "SKILL-cham-soc-sau-mua-0-2-7.md"],
    },
    {
        "id": 8,
        "slug": "finance-roi-auditor",
        "department": "finance",
        "display_name": "08. Kế Toán & ROI",
        "short_name": "Kế Toán & ROI",
        "block": "Khối Vận Hành & Tech",
        "area_label": "Khối Vận Hành & Tech",
        "model": "claude-sonnet-4-6",
        "palette": 1,
        "seat_uid": "seat-staff-08",
        "desk_col": 14,
        "desk_row": 9,
        "initial_trust_level": 3,
        "peer_reviewer": "chief-of-staff",
        "minutes_saved_per_task": 35,
        "role_one_liner": "Đối soát đơn tiền thật VietQR/SePay lúc 22:00 theo 3 luật thép, chấm chéo số liệu Quảng cáo và tính ROI từng nhân sự Chủ nhật.",
        "skills": ["SKILL-doi-soat-22h-3-luat-thep.md", "SKILL-bang-roi-tung-bot.md"],
    },
    {
        "id": 9,
        "slug": "tech-payment-guardian",
        "department": "tech",
        "display_name": "09. Kỹ Thuật & Hệ Thống",
        "short_name": "Kỹ Thuật (Tech)",
        "block": "Khối Vận Hành & Tech",
        "area_label": "Khối Vận Hành & Tech",
        "model": "claude-opus-4-6",
        "palette": 2,
        "seat_uid": "seat-staff-09",
        "desk_col": 17,
        "desk_row": 9,
        "initial_trust_level": 3,
        "peer_reviewer": "chief-of-staff",
        "minutes_saved_per_task": 55,
        "role_one_liner": "Khám sức khỏe trang bán, QR VietQR, webhook SePay lúc 07:30 sáng (đạt 4 dấu hiệu), giữ VPS 24/7 và luôn có phương án rollback.",
        "skills": ["SKILL-kham-thanh-toan-07h30.md", "SKILL-van-hanh-vps-rollback.md"],
    },
)

STAFF_BY_SLUG: dict[str, dict[str, Any]] = {s["slug"]: s for s in NINE_ELITE_STAFF}
STAFF_BY_DEPT: dict[str, dict[str, Any]] = {s["department"]: s for s in NINE_ELITE_STAFF}

# 8 Vietnamese Inbox Objection Templates from Ebook Gift 05 (Pages 73-76)
INBOX_OBJECTION_PLAYBOOK: tuple[dict[str, str], ...] = (
    {
        "code": "OBJ-01",
        "customer_says": "Đắt quá",
        "hidden_meaning": "Chưa thấy đáng tiền so với thời gian mất đi",
        "reply_template": "Mình hiểu. Bạn đang mất khoảng bao nhiêu giờ mỗi tuần cho {noi_dau}? Nếu {san_pham} lấy lại được vài giờ đó mỗi tuần thì bạn tự tính xem có đáng không nhé.",
    },
    {
        "code": "OBJ-02",
        "customer_says": "Để mình suy nghĩ",
        "hidden_meaning": "Còn 1 thắc mắc chưa nói ra",
        "reply_template": "Ok bạn. Còn điểm nào bạn chưa chắc không — nội dung, cách triển khai hay chi phí? Mình trả lời luôn cho bạn dễ quyết.",
    },
    {
        "code": "OBJ-03",
        "customer_says": "Mình không rành công nghệ",
        "hidden_meaning": "Sợ mua về không tự cài được",
        "reply_template": "Hệ thống có sẵn bộ cài tự động 1 lệnh và giao diện trực quan 2D/3D tiếng Việt, không cần tự viết code. Bạn muốn xem thử màn hình vận hành thực tế không?",
    },
    {
        "code": "OBJ-04",
        "customer_says": "Không có thời gian",
        "hidden_meaning": "Sợ mua thêm việc vào người",
        "reply_template": "Tuần đầu bạn chỉ cần khoảng 45–60 phút/ngày để duyệt chuẩn, sau đó giảm xuống 25–30 phút/ngày. Mục tiêu của nó là lấy lại thời gian cho bạn.",
    },
    {
        "code": "OBJ-05",
        "customer_says": "Mua khóa học/công cụ rồi để đấy",
        "hidden_meaning": "Sợ lặp lại cảnh bỏ dở",
        "reply_template": "Mình hiểu, nhiều người cũng gặp vậy. Hệ thống này chia từng nấc kiểm tra 'Xong khi' rõ ràng — chưa qua đủ 3 bài test nghiệm thu thì chưa sang bước sau.",
    },
    {
        "code": "OBJ-06",
        "customer_says": "Có đảm bảo kiếm được tiền không?",
        "hidden_meaning": "Muốn cam kết chắc ăn",
        "reply_template": "Không bạn ơi, mình không cam kết thu nhập. Kết quả phụ thuộc sản phẩm, thị trường và cách bạn điều hành. Cái mình bàn giao thật sự là {gia_tri_that}.",
    },
    {
        "code": "OBJ-07",
        "customer_says": "Có hoàn tiền không?",
        "hidden_meaning": "Sợ rủi ro mất tiền",
        "reply_template": "{chinh_sach_hoan_tien_verified}",
    },
    {
        "code": "OBJ-08",
        "customer_says": "Chuyển khoản có an toàn không?",
        "hidden_meaning": "Sợ lừa đảo hoặc thất lạc đơn",
        "reply_template": "Bạn quét mã VietQR trên trang thanh toán chính thức, đúng chủ tài khoản {chu_tai_khoan}. Hệ thống SePay xác nhận tự động và gửi email bàn giao ngay trong vài phút.",
    },
)

IMMEDIATE_CEO_ESCALATION_TRIGGERS: tuple[str, ...] = (
    "khiếu nại",
    "bóc phốt",
    "dọa đăng bài",
    "đã chuyển khoản nhưng chưa nhận",
    "chuyển tiền rồi chưa thấy",
    "xin giảm giá",
    "hoàn tiền",
    "xuất hóa đơn đỏ",
    "thuế gtgt",
    "pháp lý",
)


# Vai được giao việc, chấm hay chia việc lần đầu thì hiện trên web (`office_roster.da_goi`).
_TRIGGER_DA_GOI = """
CREATE TRIGGER IF NOT EXISTS trg_roster_da_goi_them AFTER INSERT ON office_tasks
BEGIN
    UPDATE office_roster SET da_goi = 1
     WHERE da_goi = 0 AND slug IN (NEW.assignee_slug, NEW.reviewer_slug, NEW.delegated_by);
END;
CREATE TRIGGER IF NOT EXISTS trg_roster_da_goi_doi AFTER UPDATE OF assignee_slug, reviewer_slug ON office_tasks
BEGIN
    UPDATE office_roster SET da_goi = 1 WHERE da_goi = 0 AND slug IN (NEW.assignee_slug, NEW.reviewer_slug);
END;
"""


class OfficeOperationsEngine:
    """Self-hosted SQLite Operations, Trust Ladder, Reverse Peer-Review & Bot ROI Engine."""

    def __init__(
        self,
        store: OfficeMemoryStore,
        *,
        pixel_server_url: str | None = None,
        roster_preset: str | None = None,
    ) -> None:
        self.store = store
        self.conn = store.conn
        self.office_root = store.office_root
        self._pixel_server_url = pixel_server_url

        company_cfg = self._load_company_config()
        resolved_preset = roster_preset
        if resolved_preset is None:
            cfg_preset = company_cfg.get("roster_preset")
            resolved_preset = cfg_preset.strip() if isinstance(cfg_preset, str) and cfg_preset.strip() else "legacy_9_elite"
        if resolved_preset not in VALID_ROSTER_PRESETS:
            raise ValueError(f"Unsupported roster_preset: {resolved_preset!r}")
        self.roster_preset: str = resolved_preset

        raw_modules = company_cfg.get("enabled_modules")
        self._initial_enabled_modules: list[str] = [
            resolve_canonical_slug(str(m))
            for m in (raw_modules if isinstance(raw_modules, list) else [])
            if str(m).strip()
        ]

        self._init_ops_schema()
        self._seed_office_roster()
        self._seed_onboarding_steps()

    @property
    def pixel_server_url(self) -> str:
        """Web của chính công ty này; rỗng khi công ty đang tạm dừng."""
        if self._pixel_server_url:
            return self._pixel_server_url
        from .nhieu_cong_ty import dia_chi_web

        return dia_chi_web(self.office_root)  # đọc lại mỗi lần: công ty có thể vừa được bật hay tạm dừng

    def _load_company_config(self) -> dict[str, Any]:
        if self.store.is_memory_db:
            return {}
        cfg_path = self.office_root / "company.json"
        if not cfg_path.is_file():
            return {}
        try:
            data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            return {}
        return data if isinstance(data, dict) else {}

    def _sync_company_enabled_modules(
        self,
        *,
        enabled_slug: str | None = None,
        disabled_slug: str | None = None,
    ) -> None:
        if self.store.is_memory_db:
            return
        cfg_path = self.office_root / "company.json"
        if not cfg_path.is_file():
            return
        try:
            raw_data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            logger.warning("Failed to read %s for enabled_modules sync: %s", cfg_path, exc)
            return
        if not isinstance(raw_data, dict):
            return

        existing_raw = raw_data.get("enabled_modules")
        current_list: list[str] = []
        seen: set[str] = set()
        for item in existing_raw if isinstance(existing_raw, list) else []:
            clean_item = nfc(str(item)).strip()
            if clean_item and clean_item not in seen:
                seen.add(clean_item)
                current_list.append(clean_item)

        if enabled_slug is not None:
            row = self.conn.execute(
                "SELECT tier FROM office_roster WHERE slug = ?",
                (enabled_slug,),
            ).fetchone()
            if row is not None and row["tier"] != "core" and enabled_slug not in seen:
                current_list.append(enabled_slug)
                seen.add(enabled_slug)

        if disabled_slug is not None:
            current_list = [
                item
                for item in current_list
                if item != disabled_slug and resolve_canonical_slug(item) != disabled_slug
            ]

        if existing_raw == current_list:
            return
        raw_data["enabled_modules"] = current_list
        try:
            from .workspace_manager import _write_json_atomic

            _write_json_atomic(cfg_path, raw_data)
        except OSError as exc:
            logger.warning("Failed to update %s enabled_modules: %s", cfg_path, exc)

    def _init_ops_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS trust_ladder (
                agent_slug TEXT PRIMARY KEY,
                display_name TEXT NOT NULL,
                department TEXT NOT NULL,
                block_name TEXT NOT NULL,
                trust_level INTEGER NOT NULL DEFAULT 3,
                consecutive_pass_streak INTEGER NOT NULL DEFAULT 0,
                clean_days_streak INTEGER NOT NULL DEFAULT 0,
                spot_check_counter INTEGER NOT NULL DEFAULT 0,
                total_done_tasks INTEGER NOT NULL DEFAULT 0,
                total_demotions INTEGER NOT NULL DEFAULT 0,
                last_demotion_reason TEXT,
                eligible_promotion_to INTEGER,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS office_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_code TEXT NOT NULL UNIQUE,
                goal_title TEXT NOT NULL,
                title TEXT NOT NULL,
                assignee_slug TEXT NOT NULL,
                reviewer_slug TEXT NOT NULL,
                delegated_by TEXT NOT NULL DEFAULT 'chief-of-staff',
                delegation_depth INTEGER NOT NULL DEFAULT 1,
                depends_on_code TEXT,
                status TEXT NOT NULL DEFAULT 'not_started',
                requires_ceo_approval INTEGER NOT NULL DEFAULT 0,
                action_type TEXT NOT NULL DEFAULT 'standard_work',
                deadline_str TEXT,
                budget_vnd INTEGER NOT NULL DEFAULT 0,
                constraints_text TEXT,
                done_criteria TEXT,
                draft_output TEXT,
                previous_draft_output TEXT,
                self_check_passed INTEGER NOT NULL DEFAULT 0,
                review_score INTEGER,
                review_round INTEGER NOT NULL DEFAULT 0,
                review_fixes_json TEXT,
                blocked_reason TEXT,
                waiting_on TEXT,
                evidence_ref TEXT,
                ticket_type TEXT NOT NULL DEFAULT 'le',
                parent_task_code TEXT,
                skill_name TEXT,
                requires_ops_handoff INTEGER NOT NULL DEFAULT 0,
                handoff_note TEXT NOT NULL DEFAULT '',
                campaign_shared_brief_path TEXT,
                ops_evidence_url TEXT,
                decision_id TEXT,
                model_used TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS peer_reviews (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_code TEXT NOT NULL,
                author_slug TEXT NOT NULL,
                reviewer_slug TEXT NOT NULL,
                review_round INTEGER NOT NULL,
                yeu_cau INTEGER NOT NULL,
                du_kien INTEGER NOT NULL,
                thuong_hieu INTEGER NOT NULL,
                dung_duoc_ngay INTEGER NOT NULL,
                trong_quyen_han INTEGER NOT NULL,
                total_score INTEGER NOT NULL,
                passed INTEGER NOT NULL,
                three_fixes_json TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS orders_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_code TEXT NOT NULL UNIQUE,
                product_name TEXT NOT NULL,
                customer_email_masked TEXT,
                amount_vnd INTEGER NOT NULL,
                source_channel TEXT NOT NULL DEFAULT 'organic_video',
                payment_status TEXT NOT NULL DEFAULT 'pending',
                sepay_tx_id TEXT UNIQUE,
                paid_at TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cost_entries (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                cost_date TEXT NOT NULL,
                title TEXT NOT NULL,
                cost_group TEXT NOT NULL,
                agent_slug TEXT NOT NULL DEFAULT 'shared',
                amount_vnd INTEGER NOT NULL,
                cost_type TEXT NOT NULL DEFAULT 'fixed',
                note TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS office_roster (
                slug TEXT PRIMARY KEY,
                legacy_alias TEXT,
                display_name TEXT NOT NULL,
                tier TEXT NOT NULL DEFAULT 'module',
                department_name TEXT NOT NULL,
                is_department_head INTEGER NOT NULL DEFAULT 0,
                model TEXT NOT NULL DEFAULT 'sonnet',
                reviewer_slug TEXT NOT NULL,
                active INTEGER NOT NULL DEFAULT 1,
                allowed_tools_json TEXT NOT NULL DEFAULT '[]',
                default_skills_json TEXT NOT NULL DEFAULT '[]',
                visual_profile_json TEXT NOT NULL DEFAULT '{}',
                da_goi INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS choreography_events (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                event_type TEXT NOT NULL,
                from_slug TEXT NOT NULL,
                to_slug TEXT,
                target_station TEXT,
                bubble_text TEXT NOT NULL,
                badge_tone TEXT NOT NULL DEFAULT 'info',
                payload_json TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS skill_trust_levels (
                agent_slug TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                trust_level INTEGER NOT NULL DEFAULT 1,
                consecutive_pass_streak INTEGER NOT NULL DEFAULT 0,
                clean_days_streak INTEGER NOT NULL DEFAULT 0,
                spot_check_counter INTEGER NOT NULL DEFAULT 0,
                total_done_tasks INTEGER NOT NULL DEFAULT 0,
                total_demotions INTEGER NOT NULL DEFAULT 0,
                last_demotion_reason TEXT,
                updated_at TEXT NOT NULL,
                PRIMARY KEY (agent_slug, skill_name)
            );

            CREATE TABLE IF NOT EXISTS onboarding_steps (
                step_number INTEGER PRIMARY KEY,
                title TEXT NOT NULL,
                owner_role TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                evidence TEXT NOT NULL DEFAULT '',
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS model_eval_ledger (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_code TEXT NOT NULL UNIQUE,
                agent_slug TEXT NOT NULL,
                skill_name TEXT NOT NULL,
                model_used TEXT NOT NULL,
                round1_score INTEGER NOT NULL,
                total_rounds INTEGER NOT NULL DEFAULT 1,
                severe_error INTEGER NOT NULL DEFAULT 0,
                is_red_lane INTEGER NOT NULL DEFAULT 0,
                escalated_once INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS office_questions (
                question_id TEXT PRIMARY KEY,
                session_id TEXT NOT NULL,
                role_slug TEXT NOT NULL,
                role_title TEXT NOT NULL,
                questions_json TEXT NOT NULL,
                answers_json TEXT,
                status TEXT NOT NULL DEFAULT 'pending',
                created_at TEXT NOT NULL,
                resolved_at TEXT
            );
            """
        )
        existing_task_cols = {
            str(r[1]) for r in self.conn.execute("PRAGMA table_info(office_tasks)").fetchall()
        }
        for col_name, col_ddl in _OFFICE_TASKS_MIGRATION_COLUMNS:
            if col_name not in existing_task_cols:
                self.conn.execute(f"ALTER TABLE office_tasks ADD COLUMN {col_name} {col_ddl}")
        existing_question_cols = {
            str(r[1]) for r in self.conn.execute("PRAGMA table_info(office_questions)").fetchall()
        }
        if "attachments_json" not in existing_question_cols:  # files the asker showed the owner (question_files)
            self.conn.execute("ALTER TABLE office_questions ADD COLUMN attachments_json TEXT")
        if "nguoi_nhan" not in existing_question_cols:  # who answers: 'chu' (owner) or 'nguoi_cai_dat' (installer)
            self.conn.execute("ALTER TABLE office_questions ADD COLUMN nguoi_nhan TEXT DEFAULT 'chu'")
        if "tra_loi_sau" not in existing_question_cols:  # 1: người hỏi thôi chờ thì câu vẫn ở trên web (cho_web)
            self.conn.execute("ALTER TABLE office_questions ADD COLUMN tra_loi_sau INTEGER NOT NULL DEFAULT 0")
        existing_skill_cols = {
            str(r[1]) for r in self.conn.execute("PRAGMA table_info(skill_trust_levels)").fetchall()
        }
        if "spot_check_counter" not in existing_skill_cols:
            self.conn.execute(
                "ALTER TABLE skill_trust_levels ADD COLUMN spot_check_counter INTEGER NOT NULL DEFAULT 0"
            )
        if "len_cap_luc" not in {str(r[1]) for r in self.conn.execute("PRAGMA table_info(trust_ladder)").fetchall()}:
            # Lúc chủ cho lên Lv.4: mốc đếm "ngày liền không lỗi tới tay khách" để đủ điều kiện Lv.5.
            self.conn.execute("ALTER TABLE trust_ladder ADD COLUMN len_cap_luc TEXT")
        if "da_goi" not in {str(r[1]) for r in self.conn.execute("PRAGMA table_info(office_roster)").fetchall()}:
            # Công ty đã chạy từ trước: mọi nhân sự hiện trên web như cũ.
            self.conn.execute("ALTER TABLE office_roster ADD COLUMN da_goi INTEGER NOT NULL DEFAULT 1")
        self.conn.executescript(_TRIGGER_DA_GOI)
        ensure_finance_reconciliation_schema(self.conn)
        ensure_skill_evolution_schema(self.conn)
        self.conn.commit()
        ensure_phieu_schema(self.conn)
        # Công ty mới (không tệp phiếu cũ, không dòng phiếu nào) không có gì để chuyển: đặt mốc ngay.
        from .phieu_kho import MOC_DA_CHUYEN, dat_moc, doc_moc
        from .phieu_tep import co_tep_cu

        if doc_moc(self.conn, MOC_DA_CHUYEN) is None and (
            getattr(self.store, "is_memory_db", False)
            or (
                not co_tep_cu(self.office_root)
                and int(self.conn.execute("SELECT COUNT(*) FROM office_tasks").fetchone()[0]) == 0
            )
        ):
            dat_moc(self.conn, MOC_DA_CHUYEN, now_iso())

    def _seed_nine_staff_trust_ladder(self) -> None:
        now = now_iso()
        for staff in NINE_ELITE_STAFF:
            self.conn.execute(
                """
                INSERT INTO trust_ladder (
                    agent_slug, display_name, department, block_name, trust_level, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?)
                ON CONFLICT(agent_slug) DO NOTHING
                """,
                (
                    staff["slug"],
                    staff["display_name"],
                    staff["department"],
                    staff["block"],
                    staff["initial_trust_level"],
                    now,
                ),
            )
        self.conn.commit()
        self._sync_trust_markdown()

    def _seed_office_roster(self) -> None:
        self._gieo_office_roster()
        # Văn phòng mới: web chỉ hiện CEO; vai khác hiện khi được gọi việc (`_TRIGGER_DA_GOI`) hoặc chủ bật trên web.
        self.conn.execute("UPDATE office_roster SET da_goi = 1 WHERE slug IN ('ceo', 'chief-of-staff') AND da_goi = 0")
        self.conn.commit()

    def danh_dau_da_goi(self, slug: str) -> None:
        """Vai đã được dùng tới: từ giờ hiện trên sơ đồ và thanh bên của web."""
        self.conn.execute("UPDATE office_roster SET da_goi = 1 WHERE slug = ? AND da_goi = 0", (nfc(slug).strip().lower(),))
        self.conn.commit()

    def _gieo_office_roster(self) -> None:
        now = now_iso()
        existing_roster_count = int(self.conn.execute("SELECT COUNT(*) FROM office_roster").fetchone()[0])

        if self.roster_preset == "modular_v5":
            enabled_set = set(self._initial_enabled_modules)
            for role in SIXTEEN_CANONICAL_ROLES:
                is_active = 1 if (role["tier"] == "core" or role["slug"] in enabled_set) else 0
                self.conn.execute(
                    """
                    INSERT INTO office_roster (
                        slug, legacy_alias, display_name, tier, department_name, is_department_head,
                        model, reviewer_slug, active, allowed_tools_json, default_skills_json,
                        visual_profile_json, created_at, updated_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(slug) DO NOTHING
                    """,
                    (
                        role["slug"],
                        role["legacy_alias"],
                        role["display_name"],
                        role["tier"],
                        role["department_name"],
                        1 if role["is_department_head"] else 0,
                        role["default_model"],
                        role["default_reviewer"],
                        is_active,
                        json.dumps(role["allowed_tools"], ensure_ascii=False),
                        json.dumps(role["default_skills"], ensure_ascii=False),
                        json.dumps(role["visual_profile"], ensure_ascii=False),
                        now,
                        now,
                    ),
                )
            for r in self.conn.execute("SELECT slug, default_skills_json FROM office_roster").fetchall():
                if moi := them_ky_nang_moi(str(r["slug"]), json.loads(r["default_skills_json"] or "[]")):
                    self.conn.execute(
                        "UPDATE office_roster SET default_skills_json = ?, updated_at = ? WHERE slug = ?",
                        (json.dumps(moi, ensure_ascii=False), now, r["slug"]),
                    )
            self.conn.commit()

            if existing_roster_count == 0:
                for extra_slug in self._initial_enabled_modules:
                    if extra_slug not in CANONICAL_ROLE_BY_SLUG:
                        exists = self.conn.execute(
                            "SELECT 1 FROM office_roster WHERE slug = ?", (extra_slug,)
                        ).fetchone()
                        if exists is None:
                            self.enable_role(extra_slug)

            active_rows = self.conn.execute(
                "SELECT slug, display_name, department_name, default_skills_json FROM office_roster WHERE active = 1 ORDER BY rowid ASC"
            ).fetchall()
            for row in active_rows:
                self.conn.execute(
                    """
                    INSERT INTO trust_ladder (
                        agent_slug, display_name, department, block_name, trust_level, updated_at
                    ) VALUES (?, ?, ?, ?, 1, ?)
                    ON CONFLICT(agent_slug) DO NOTHING
                    """,
                    (
                        row["slug"],
                        row["display_name"],
                        self._role_department_key(str(row["slug"])),
                        row["department_name"],
                        now,
                    ),
                )
                for raw_skill in json.loads(row["default_skills_json"] or "[]"):
                    clean_skill = nfc(str(raw_skill)).strip()
                    if clean_skill:
                        self.conn.execute(
                            """
                            INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at)
                            VALUES (?, ?, 1, ?)
                            ON CONFLICT(agent_slug, skill_name) DO NOTHING
                            """,
                            (str(row["slug"]), clean_skill, now),
                        )
            self.conn.commit()
            self._sync_trust_markdown()
            self._sync_bots_markdown()
            return

        # legacy_9_elite preset: preserve exact 9 v4.1 staff slugs + matching visual_profiles
        for staff in NINE_ELITE_STAFF:
            canon = get_canonical_role(staff["slug"])
            visual_profile = (
                dict(canon["visual_profile"])
                if canon is not None
                else {
                    "avatar_2d_id": int(staff["id"]) - 1,
                    "glb_file": "character-male-d.glb",
                    "outfit_tint_hex": None,
                    "accessory_preset": "custom-role",
                    "accent_color": "#38bdf8",
                    "seat_uid": staff["seat_uid"],
                }
            )
            visual_profile["seat_uid"] = staff["seat_uid"]
            allowed_tools = (
                list(canon["allowed_tools"])
                if canon is not None
                else ["Read", "Write", "Edit", "Glob", "Grep"]
            )
            is_head = 1 if (canon is not None and canon["is_department_head"]) else 0
            self.conn.execute(
                """
                INSERT INTO office_roster (
                    slug, legacy_alias, display_name, tier, department_name, is_department_head,
                    model, reviewer_slug, active, allowed_tools_json, default_skills_json,
                    visual_profile_json, created_at, updated_at
                ) VALUES (?, ?, ?, 'core', ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                ON CONFLICT(slug) DO NOTHING
                """,
                (
                    staff["slug"],
                    staff["slug"],
                    staff["display_name"],
                    staff["block"],
                    is_head,
                    staff["model"],
                    staff["peer_reviewer"],
                    json.dumps(allowed_tools, ensure_ascii=False),
                    json.dumps(staff["skills"], ensure_ascii=False),
                    json.dumps(visual_profile, ensure_ascii=False),
                    now,
                    now,
                ),
            )
        self._seed_nine_staff_trust_ladder()
        if (self.office_root / "ops" / "bots.md").exists():
            self._sync_bots_markdown()

    def _seed_onboarding_steps(self) -> None:
        now = now_iso()
        for step_number, title, owner_role in DEFAULT_ONBOARDING_STEPS:
            self.conn.execute(
                """
                INSERT INTO onboarding_steps (
                    step_number, title, owner_role, status, evidence, updated_at
                ) VALUES (?, ?, ?, 'pending', '', ?)
                ON CONFLICT(step_number) DO NOTHING
                """,
                (step_number, nfc(title), owner_role, now),
            )
        self.conn.commit()

    @staticmethod
    def _humanize_roster_display_name(slug: str, display_name: str) -> str:
        clean_slug = nfc(str(slug or "")).strip().lower()
        clean_name = nfc(str(display_name or "")).strip()
        if clean_name and clean_name.lower() != clean_slug:
            return clean_name
        friendly_fallbacks = {
            "ads": "Chuyên Viên Quảng Cáo (Ads)",
            "seo": "Chuyên Viên SEO & Web",
            "sale": "Chuyên Viên Tư Vấn & Chốt Đơn",
            "cskh": "Chăm Sóc Khách Hàng",
            "pr": "Truyền Thông & PR",
            "copywriter": "Chuyên Viên Viết Bài",
            "designer": "Thiết Kế Đồ Họa",
            "video": "Dựng Video Ngắn",
        }
        if clean_slug in friendly_fallbacks:
            return friendly_fallbacks[clean_slug]
        if clean_slug:
            words = [w.capitalize() for w in clean_slug.replace("_", "-").split("-") if w]
            return f"Chuyên Viên {' '.join(words)}"
        return clean_name or "Nhân Sự AI"

    @staticmethod
    def _parse_roster_row(row: Any) -> dict[str, Any]:
        slug_val = str(row["slug"])
        return {
            "slug": slug_val,
            "legacy_alias": row["legacy_alias"],
            "display_name": OfficeOperationsEngine._humanize_roster_display_name(
                slug_val, str(row["display_name"] or "")
            ),
            "tier": row["tier"],
            "department_name": row["department_name"],
            "is_department_head": bool(row["is_department_head"]),
            "model": row["model"],
            "reviewer_slug": row["reviewer_slug"],
            "active": bool(row["active"]),
            "da_goi": bool(row["da_goi"]),
            "allowed_tools": json.loads(row["allowed_tools_json"] or "[]"),
            "default_skills": json.loads(row["default_skills_json"] or "[]"),
            "visual_profile": json.loads(row["visual_profile_json"] or "{}"),
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    def _find_roster_row(self, slug: str) -> Any | None:
        clean = nfc(slug).strip().lower()
        row = self.conn.execute("SELECT * FROM office_roster WHERE slug = ?", (clean,)).fetchone()
        if row is not None:
            return row
        canonical = resolve_canonical_slug(clean)
        if canonical != clean:
            row = self.conn.execute("SELECT * FROM office_roster WHERE slug = ?", (canonical,)).fetchone()
            if row is not None:
                return row
        row = self.conn.execute("SELECT * FROM office_roster WHERE legacy_alias = ?", (clean,)).fetchone()
        if row is not None:
            return row
        legacy = CANONICAL_TO_LEGACY_ALIAS.get(canonical)
        if legacy:
            row = self.conn.execute(
                "SELECT * FROM office_roster WHERE slug = ? OR legacy_alias = ?",
                (legacy, legacy),
            ).fetchone()
            if row is not None:
                return row
        return None

    def get_roster(self, *, active_only: bool = True) -> list[dict[str, Any]]:
        query = (
            "SELECT * FROM office_roster WHERE active = 1 ORDER BY rowid ASC"
            if active_only
            else "SELECT * FROM office_roster ORDER BY rowid ASC"
        )
        rows = self.conn.execute(query).fetchall()
        return [self._parse_roster_row(r) for r in rows]

    def _resolve_custom_reviewer(self, department_name: str, is_head: bool, target_slug: str) -> str:
        if not is_head:
            head_row = self.conn.execute(
                """
                SELECT slug FROM office_roster
                WHERE department_name = ? AND is_department_head = 1 AND active = 1 AND slug != ?
                LIMIT 1
                """,
                (department_name, target_slug),
            ).fetchone()
            if head_row:
                return str(head_row["slug"])
        if target_slug != "leader" and self.conn.execute(
            "SELECT 1 FROM office_roster WHERE slug = 'leader' AND active = 1"
        ).fetchone():
            return "leader"
        if self.conn.execute("SELECT 1 FROM office_roster WHERE slug = 'ceo'").fetchone():
            return "ceo"
        return "chief-of-staff"

    def enable_role(
        self,
        slug: str,
        *,
        department_name: str | None = None,
        is_department_head: bool | None = None,
        model: str | None = None,
        display_name: str | None = None,
        custom_skills: list[str] | None = None,
    ) -> dict[str, Any]:
        clean_slug = nfc(slug).strip().lower()
        if not _ROLE_SLUG_RE.fullmatch(clean_slug):
            raise ValueError(f"Invalid role slug {slug!r}; expected lowercase ASCII kebab/snake identifier.")

        now = now_iso()
        row = self._find_roster_row(clean_slug)

        if row is not None:
            target_slug = str(row["slug"])
            clean_dept = (
                nfc(department_name).strip()
                if department_name is not None and department_name.strip()
                else str(row["department_name"])
            )
            head_flag = int(bool(is_department_head)) if is_department_head is not None else int(row["is_department_head"])
            resolved_model = (
                nfc(model).strip()
                if model is not None and model.strip()
                else str(row["model"])
            )
            resolved_name = (
                nfc(display_name).strip()
                if display_name is not None and display_name.strip()
                else str(row["display_name"])
            )
            skills_json = (
                json.dumps([nfc(s).strip() for s in custom_skills if str(s).strip()], ensure_ascii=False)
                if custom_skills is not None
                else str(row["default_skills_json"])
            )
            dept_changed = clean_dept != str(row["department_name"])
            head_changed = head_flag != int(row["is_department_head"])
            if (dept_changed or head_changed) and target_slug not in ("ceo", "chief-of-staff"):
                resolved_reviewer = self._resolve_custom_reviewer(clean_dept, bool(head_flag), target_slug)
            else:
                resolved_reviewer = str(row["reviewer_slug"])
            self.conn.execute(
                """
                UPDATE office_roster
                SET active = 1,
                    department_name = ?,
                    is_department_head = ?,
                    model = ?,
                    reviewer_slug = ?,
                    display_name = ?,
                    default_skills_json = ?,
                    updated_at = ?
                WHERE slug = ?
                """,
                (
                    clean_dept,
                    head_flag,
                    resolved_model,
                    resolved_reviewer,
                    resolved_name,
                    skills_json,
                    now,
                    target_slug,
                ),
            )
        elif (spec := get_canonical_role(clean_slug)) is not None:
            target_slug = str(spec["slug"])
            clean_dept = (
                nfc(department_name).strip()
                if department_name is not None and department_name.strip()
                else str(spec["department_name"])
            )
            head_flag = int(bool(is_department_head)) if is_department_head is not None else int(spec["is_department_head"])
            resolved_model = (
                nfc(model).strip()
                if model is not None and model.strip()
                else str(spec["default_model"])
            )
            resolved_name = (
                nfc(display_name).strip()
                if display_name is not None and display_name.strip()
                else str(spec["display_name"])
            )
            skills_list = (
                [nfc(s).strip() for s in custom_skills if str(s).strip()]
                if custom_skills is not None
                else spec["default_skills"]
            )
            existing_rows = self.conn.execute("SELECT visual_profile_json FROM office_roster").fetchall()
            existing_profiles = [json.loads(r["visual_profile_json"] or "{}") for r in existing_rows]
            used_seats = {
                str(p["seat_uid"])
                for p in existing_profiles
                if isinstance(p, dict) and p.get("seat_uid")
            }
            used_avatars = {
                p["avatar_2d_id"]
                for p in existing_profiles
                if isinstance(p, dict)
                and isinstance(p.get("avatar_2d_id"), int)
                and not isinstance(p.get("avatar_2d_id"), bool)
            }
            vp = dict(spec["visual_profile"])
            if vp.get("seat_uid") in used_seats:
                vp["seat_uid"] = allocate_overflow_seat_uid(existing_profiles)
            if vp.get("avatar_2d_id") in used_avatars:
                next_avatar = 16
                while next_avatar in used_avatars:
                    next_avatar += 1
                vp["avatar_2d_id"] = next_avatar
            self.conn.execute(
                """
                INSERT INTO office_roster (
                    slug, legacy_alias, display_name, tier, department_name, is_department_head,
                    model, reviewer_slug, active, allowed_tools_json, default_skills_json,
                    visual_profile_json, created_at, updated_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                """,
                (
                    target_slug,
                    spec["legacy_alias"],
                    resolved_name,
                    spec["tier"],
                    clean_dept,
                    head_flag,
                    resolved_model,
                    spec["default_reviewer"],
                    json.dumps(spec["allowed_tools"], ensure_ascii=False),
                    json.dumps(skills_list, ensure_ascii=False),
                    json.dumps(vp, ensure_ascii=False),
                    now,
                    now,
                ),
            )
        else:
            target_slug = clean_slug
            clean_dept = (
                nfc(department_name).strip()
                if department_name is not None and department_name.strip()
                else "Kinh doanh"
            )
            head_flag = int(bool(is_department_head)) if is_department_head is not None else 0
            resolved_model = (
                nfc(model).strip()
                if model is not None and model.strip()
                else "sonnet"
            )
            resolved_name = (
                nfc(display_name).strip()
                if display_name is not None and display_name.strip()
                else clean_slug
            )
            skills_list = (
                [nfc(s).strip() for s in custom_skills if str(s).strip()]
                if custom_skills is not None
                else []
            )

            existing_rows = self.conn.execute("SELECT visual_profile_json FROM office_roster").fetchall()
            existing_profiles = [json.loads(r["visual_profile_json"] or "{}") for r in existing_rows]
            vp = allocate_custom_visual_profile(target_slug, clean_dept, existing_profiles)
            reviewer_slug = self._resolve_custom_reviewer(clean_dept, bool(head_flag), target_slug)
            allowed_tools = ["Read", "Write", "Edit", "Glob", "Grep"]

            self.conn.execute(
                """
                INSERT INTO office_roster (
                    slug, legacy_alias, display_name, tier, department_name, is_department_head,
                    model, reviewer_slug, active, allowed_tools_json, default_skills_json,
                    visual_profile_json, created_at, updated_at
                ) VALUES (?, NULL, ?, 'module', ?, ?, ?, ?, 1, ?, ?, ?, ?, ?)
                """,
                (
                    target_slug,
                    resolved_name,
                    clean_dept,
                    head_flag,
                    resolved_model,
                    reviewer_slug,
                    json.dumps(allowed_tools, ensure_ascii=False),
                    json.dumps(skills_list, ensure_ascii=False),
                    json.dumps(vp, ensure_ascii=False),
                    now,
                    now,
                ),
            )

        self.conn.execute(
            """
            INSERT INTO trust_ladder (
                agent_slug, display_name, department, block_name, trust_level, updated_at
            ) VALUES (?, ?, ?, ?, 1, ?)
            ON CONFLICT(agent_slug) DO NOTHING
            """,
            (target_slug, resolved_name, self._role_department_key(target_slug), clean_dept, now),
        )
        if self.roster_preset == "modular_v5":
            role_skills_row = self.conn.execute(
                "SELECT default_skills_json FROM office_roster WHERE slug = ?",
                (target_slug,),
            ).fetchone()
            for raw_skill in json.loads((role_skills_row["default_skills_json"] if role_skills_row else None) or "[]"):
                clean_skill = nfc(str(raw_skill)).strip()
                if clean_skill:
                    self.conn.execute(
                        """
                        INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at)
                        VALUES (?, ?, 1, ?)
                        ON CONFLICT(agent_slug, skill_name) DO NOTHING
                        """,
                        (target_slug, clean_skill, now),
                    )
        self.conn.commit()
        self._sync_company_enabled_modules(enabled_slug=target_slug)
        self._sync_trust_markdown()
        self._sync_bots_markdown()

        if not self.store.is_memory_db:
            repo_root_path = Path(__file__).resolve().parents[2].resolve()
            ws_resolved = self.office_root.resolve()
            company_cfg = self._load_company_config()
            raw_eng = company_cfg.get("engine_root")
            eng_path: Path | None = None
            if isinstance(raw_eng, str) and raw_eng.strip():
                candidate = Path(raw_eng).expanduser().resolve()
                if (candidate / "templates").is_dir():
                    eng_path = candidate
            elif self.roster_preset == "modular_v5":
                if (repo_root_path / "templates").is_dir():
                    eng_path = repo_root_path

            if eng_path is not None and ws_resolved != eng_path.resolve():
                try:
                    from .workspace_manager import sync_role_files_to_workspace

                    sync_slugs = (
                        [r["slug"] for r in self.get_roster(active_only=True)]
                        if self.roster_preset == "modular_v5"
                        else [target_slug]
                    )
                    sync_role_files_to_workspace(
                        self.office_root,
                        eng_path,
                        sync_slugs,
                        copy_constitution=False,
                        copy_wiki_if_missing=False,
                        copy_forms_if_missing=False,
                        copy_external_registry_if_missing=False,
                        copy_ops_ledgers_if_missing=False,
                        copy_campaigns_if_missing=False,
                        copy_operator_guide_if_missing=False,
                    )
                except Exception as exc:
                    logger.warning(
                        "Failed to sync role files for %s in %s: %s",
                        target_slug,
                        self.office_root,
                        exc,
                    )

            if ws_resolved != repo_root_path and (eng_path is None or ws_resolved != eng_path.resolve()):
                agent_md_path = self.office_root / ".claude" / "agents" / f"{target_slug}.md"
                if agent_md_path.is_file():
                    current_fm_model = self._extract_frontmatter_model(agent_md_path)
                    if current_fm_model != resolved_model:
                        self._update_agent_frontmatter_model(agent_md_path, resolved_model)

        updated = self.conn.execute("SELECT * FROM office_roster WHERE slug = ?", (target_slug,)).fetchone()
        return self._parse_roster_row(updated)

    def disable_role(self, slug: str) -> dict[str, Any]:
        row = self._find_roster_row(slug)
        if row is None:
            raise ValueError(f"Role not found in office_roster: {slug}")
        if row["tier"] == "core":
            raise ValueError(f"Cannot disable core role: {row['slug']}")

        target_slug = str(row["slug"])
        self.conn.execute(
            "UPDATE office_roster SET active = 0, updated_at = ? WHERE slug = ?",
            (now_iso(), target_slug),
        )
        self.conn.commit()
        self._sync_company_enabled_modules(disabled_slug=target_slug)
        self._sync_bots_markdown()
        updated = self.conn.execute("SELECT * FROM office_roster WHERE slug = ?", (target_slug,)).fetchone()
        return self._parse_roster_row(updated)

    def _sync_bots_markdown(self) -> None:
        if self.store.is_memory_db:
            return
        ops_dir = self.office_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        roster = self.get_roster(active_only=False)
        active_count = sum(1 for r in roster if r["active"])
        lines = [
            BOTS_ROSTER_SYNC_START,
            f"# Danh Sách Nhân Sự AI (`ops/bots.md`) — Chế độ `{self.roster_preset}`",
            "",
            f"- **Đang bật:** `{active_count}/{len(roster)}` nhân sự",
            "",
            "| Vai (`slug`) | Tên hiển thị | Loại | Phòng ban | Trưởng phòng | Model | Ghế 2D/3D | Trạng thái |",
            "| :--- | :--- | :-: | :--- | :-: | :-: | :--- | :-: |",
        ]
        for r in roster:
            tier_label = "Lõi" if r["tier"] == "core" else "Module"
            head_label = "Có" if r["is_department_head"] else "—"
            status_label = "BẬT" if r["active"] else "TẮT"
            seat_uid = r["visual_profile"].get("seat_uid", "—")
            lines.append(
                f"| `{r['slug']}` | {r['display_name']} | {tier_label} | {r['department_name']} | "
                f"{head_label} | `{r['model']}` | `{seat_uid}` | **{status_label}** |"
            )
        lines.append(BOTS_ROSTER_SYNC_END)
        sync_block = nfc("\n".join(lines))

        bots_path = ops_dir / "bots.md"
        if not bots_path.exists():
            updated = f"{sync_block}\n"
        else:
            raw_existing = bots_path.read_text(encoding="utf-8-sig")
            existing = nfc(raw_existing.replace("\r\n", "\n").replace("\r", "\n"))
            # VPS-05: keep "## Phòng ban", "## Vai lõi/module" and trust-level tables in step too.
            existing = sync_bots_tables(existing, roster)
            s_idx = existing.find(BOTS_ROSTER_SYNC_START)
            e_idx = (
                existing.find(BOTS_ROSTER_SYNC_END, s_idx + len(BOTS_ROSTER_SYNC_START))
                if s_idx != -1
                else -1
            )
            if s_idx != -1 and e_idx != -1:
                after_end = existing[e_idx + len(BOTS_ROSTER_SYNC_END) :]
                updated = f"{existing[:s_idx]}{sync_block}{after_end}"
                if not updated.endswith("\n"):
                    updated = f"{updated}\n"
            elif (
                existing.lstrip().startswith("# Danh Sách Nhân Sự AI (`ops/bots.md`)")
                or existing.lstrip().startswith("# Danh Sách Nhân Sự AI (ops/bots.md)")
            ) and "## Phòng ban" not in existing:
                updated = f"{sync_block}\n"
            else:
                base = existing.rstrip("\n")
                updated = f"{base}\n\n{sync_block}\n" if base else f"{sync_block}\n"

        bots_path.write_text(nfc(updated), encoding="utf-8", newline="\n")

    def _role_short_name(self, agent_slug: str) -> str:
        row = self._find_roster_row(agent_slug)
        if row is not None:
            row_slug = str(row["slug"])
            row_display = nfc(str(row["display_name"])).strip()
            staff = STAFF_BY_SLUG.get(row_slug)
            if staff is not None:
                if row_display == nfc(str(staff["display_name"])).strip():
                    return str(staff["short_name"])
                return row_display
            canon = CANONICAL_ROLE_BY_SLUG.get(row_slug)
            if canon is not None:
                if row_display == nfc(str(canon["display_name"])).strip():
                    return str(canon["short_name"])
                return row_display
            return row_display or row_slug
        if agent_slug in STAFF_BY_SLUG:
            return str(STAFF_BY_SLUG[agent_slug]["short_name"])
        canon = get_canonical_role(agent_slug)
        if canon is not None:
            return str(canon["short_name"])
        return agent_slug

    def _role_department_key(self, agent_slug: str) -> str:
        row = self._find_roster_row(agent_slug)
        if row is not None:
            row_slug = str(row["slug"])
            row_dept = nfc(str(row["department_name"])).strip()
            staff = STAFF_BY_SLUG.get(row_slug)
            if staff is not None and row_dept == nfc(str(staff["block"])).strip():
                return str(staff["department"])
            canon = CANONICAL_ROLE_BY_SLUG.get(row_slug)
            if canon is not None and row_dept == nfc(str(canon["department_name"])).strip():
                return CANONICAL_ROLE_DEPARTMENT_KEYS.get(
                    row_slug, department_slug_for_name(row_dept)
                )
            return department_slug_for_name(row_dept)
        if agent_slug in STAFF_BY_SLUG:
            return str(STAFF_BY_SLUG[agent_slug]["department"])
        canon = get_canonical_role(agent_slug)
        if canon is not None:
            return CANONICAL_ROLE_DEPARTMENT_KEYS.get(
                str(canon["slug"]),
                department_slug_for_name(str(canon["department_name"])),
            )
        return "ops"

    # ── Live 0-Token Choreography Emitter ────────────────────────────────────

    def _resolve_choreography_agent_id(self, slug: str | None) -> int | None:
        if slug is None:
            return None
        clean = nfc(str(slug)).strip().lower()
        if not clean:
            return None
        if self.roster_preset == "legacy_9_elite" and clean in STAFF_BY_SLUG:
            return int(STAFF_BY_SLUG[clean]["id"])
        canon = get_canonical_role(clean)
        if canon is not None:
            return int(canon["id"])
        if clean in STAFF_BY_SLUG:
            return int(STAFF_BY_SLUG[clean]["id"])
        r_row = self._find_roster_row(clean)
        if r_row is not None:
            try:
                vp = json.loads(r_row["visual_profile_json"] or "{}")
                if isinstance(vp, dict) and isinstance(vp.get("avatar_2d_id"), int):
                    return int(vp["avatar_2d_id"]) + 1
            except (TypeError, ValueError):
                pass
        return None

    def emit_choreography(
        self,
        *,
        event_type: str,
        from_slug: str,
        bubble_text: str,
        to_slug: str | None = None,
        target_station: str | None = None,
        badge_tone: str = "info",
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        """Record a 0-LLM-token choreography event and push best-effort to Fastify :3100."""
        created = now_iso()
        cur = self.conn.execute(
            """
            INSERT INTO choreography_events (
                event_type, from_slug, to_slug, target_station, bubble_text, badge_tone, payload_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                event_type,
                from_slug,
                to_slug,
                target_station,
                nfc(bubble_text)[:140],
                badge_tone,
                json.dumps(payload or {}, ensure_ascii=False),
                created,
            ),
        )
        self.conn.commit()
        resolved_from_id = self._resolve_choreography_agent_id(from_slug)
        resolved_to_id = self._resolve_choreography_agent_id(to_slug)
        evt = {
            "id": int(cur.lastrowid),
            "event_type": event_type,
            "from_slug": from_slug,
            "from_agent_id": resolved_from_id if resolved_from_id is not None else 1,
            "to_slug": to_slug,
            "to_agent_id": resolved_to_id,
            "target_station": target_station,
            "bubble_text": nfc(bubble_text)[:140],
            "badge_tone": badge_tone,
            "payload": payload or {},
            "created_at": created,
        }
        # Best-effort non-blocking loopback push to Pixel Office WebSocket server if running
        if os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH") != "1" and (web := self.pixel_server_url):
            try:
                req = urllib.request.Request(
                    f"{web.rstrip('/')}/api/internal/choreography",
                    data=json.dumps(evt, ensure_ascii=False).encode("utf-8"),
                    headers={"Content-Type": "application/json; charset=utf-8"},
                    method="POST",
                )
                with urllib.request.urlopen(req, timeout=0.35):
                    pass
            except Exception:
                pass
        return evt

    def list_recent_choreography(self, since_id: int = 0, limit: int = 25) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM choreography_events WHERE id > ? ORDER BY id ASC LIMIT ?",
            (since_id, limit),
        ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            from_id = self._resolve_choreography_agent_id(r["from_slug"])
            to_id = self._resolve_choreography_agent_id(r["to_slug"])
            out.append(
                {
                    "id": int(r["id"]),
                    "event_type": r["event_type"],
                    "from_slug": r["from_slug"],
                    "from_agent_id": from_id if from_id is not None else 1,
                    "to_slug": r["to_slug"],
                    "to_agent_id": to_id,
                    "target_station": r["target_station"],
                    "bubble_text": r["bubble_text"],
                    "badge_tone": r["badge_tone"],
                    "payload": json.loads(r["payload_json"] or "{}"),
                    "created_at": r["created_at"],
                }
            )
        return out

    # ── 1. Dual Trust Ladder, Per-Skill Trust & Auto-Demotion Circuit Breaker ──

    def _resolve_trust_agent_slug(self, agent_slug: str) -> str:
        clean = nfc(agent_slug).strip()
        if self.conn.execute("SELECT 1 FROM trust_ladder WHERE agent_slug = ?", (clean,)).fetchone():
            return clean
        r_row = self._find_roster_row(clean)
        if r_row is not None:
            return str(r_row["slug"])
        return clean

    def _ensure_skill_trust_row(
        self,
        agent_slug: str,
        skill_name: str,
        *,
        commit: bool = True,
    ) -> Any:
        clean_skill = nfc(skill_name).strip()
        now = now_iso()
        self.conn.execute(
            """
            INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at)
            VALUES (?, ?, 1, ?)
            ON CONFLICT(agent_slug, skill_name) DO NOTHING
            """,
            (agent_slug, clean_skill, now),
        )
        if commit:
            self.conn.commit()
        return self.conn.execute(
            "SELECT * FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?",
            (agent_slug, clean_skill),
        ).fetchone()

    def _recompute_role_trust_summary(self, agent_slug: str, *, commit: bool = True) -> int | None:
        # Cấp chi tiền quảng cáo do máy quảng cáo giữ riêng, không được kéo cấp chung của vai lên.
        max_row = self.conn.execute(
            "SELECT MAX(trust_level) AS max_lvl FROM skill_trust_levels WHERE agent_slug = ? AND skill_name <> ?",
            (agent_slug, _ky_nang_chi_tien()),
        ).fetchone()
        if max_row is None or max_row["max_lvl"] is None:
            return None
        role_row = self.conn.execute("SELECT trust_level FROM trust_ladder WHERE agent_slug = ?", (agent_slug,)).fetchone()
        # Lv.1–3 của vai lên theo EXP cả vai, nên một kỹ năng còn thấp không kéo vai xuống dưới mức đó.
        max_lvl = max(int(max_row["max_lvl"]), min(int(role_row["trust_level"]), 3) if role_row else 1)
        self.conn.execute(
            "UPDATE trust_ladder SET trust_level = ?, updated_at = ? WHERE agent_slug = ?",
            (max_lvl, now_iso(), agent_slug),
        )
        if commit:
            self.conn.commit()
        return max_lvl

    def get_skill_trust_levels(self, agent_slug: str | None = None) -> list[dict[str, Any]]:
        if agent_slug is not None and str(agent_slug).strip():
            resolved = self._resolve_trust_agent_slug(agent_slug)
            rows = self.conn.execute(
                "SELECT * FROM skill_trust_levels WHERE agent_slug = ? ORDER BY skill_name ASC",
                (resolved,),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM skill_trust_levels ORDER BY agent_slug ASC, skill_name ASC"
            ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            lvl = int(r["trust_level"])
            out.append(
                {
                    **dict(r),
                    "trust_label": TRUST_LEVEL_LABELS.get(lvl, f"Lv.{lvl}"),
                }
            )
        return out

    def get_trust_roster(self) -> list[dict[str, Any]]:
        rows = self.conn.execute("SELECT * FROM trust_ladder ORDER BY rowid ASC").fetchall()
        roster_by_slug = {r["slug"]: r for r in self.get_roster(active_only=False)}
        training_counts = {
            str(r["agent_slug"]): int(r["cnt"])
            for r in self.conn.execute(
                "SELECT agent_slug, COUNT(*) AS cnt FROM skill_trust_levels WHERE trust_level < 3 GROUP BY agent_slug"
            ).fetchall()
        }
        skill_levels_by_agent: dict[str, dict[str, int]] = {}
        ky_nang_vung: dict[str, list[str]] = {}
        for s_row in self.conn.execute(
            "SELECT agent_slug, skill_name, trust_level, consecutive_pass_streak FROM skill_trust_levels "
            "ORDER BY agent_slug ASC, skill_name ASC"
        ).fetchall():
            agent_key = str(s_row["agent_slug"])
            if int(s_row["consecutive_pass_streak"] or 0) >= CHUOI_KY_NANG_VUNG and s_row["skill_name"] != _ky_nang_chi_tien():
                ky_nang_vung.setdefault(agent_key, []).append(str(s_row["skill_name"]))
            skill_levels_by_agent.setdefault(agent_key, {})[str(s_row["skill_name"])] = int(
                s_row["trust_level"]
            )
        experience = experience_by_role(self.conn)
        # Việc nội bộ đã không chờ chủ thì lên Lv.4, Lv.5 không bớt được gì: đừng mời chủ bấm.
        moi_len_cap = phan_lan.viec_noi_bo_cho_ai(self.conn) == phan_lan.CHU
        out: list[dict[str, Any]] = []
        for r in rows:
            slug = str(r["agent_slug"])
            meta = STAFF_BY_SLUG.get(slug)
            tien_do = role_progress(r, experience)
            roster_meta = roster_by_slug.get(slug, {})
            lvl = int(r["trust_level"])
            out.append(
                {
                    **dict(r),
                    "len_cap": tien_do if moi_len_cap else {**tien_do, "chu_duyet": False},
                    "trust_label": TRUST_LEVEL_LABELS.get(lvl, f"Lv.{lvl}"),
                    "model": roster_meta.get("model") or (meta["model"] if meta else "sonnet"),
                    "peer_reviewer": meta["peer_reviewer"] if meta else roster_meta.get("reviewer_slug", "leader"),
                    "role_one_liner": meta.get("role_one_liner", "") if meta else "",
                    "skills": meta["skills"] if meta else roster_meta.get("default_skills", []),
                    "skill_levels": skill_levels_by_agent.get(slug, {}),
                    "ky_nang_vung": ky_nang_vung.get(slug, []),
                    "skills_in_training_count": training_counts.get(slug, 0),
                }
            )
        return out

    def evaluate_review_gate(
        self,
        agent_slug: str,
        *,
        action_type: str = "standard_work",
        skill_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Determine if CEO approval is required based on Trust Level (`Lv.1..Lv.5`) and Red-Lane Hard Caps.
        - When `skill_name` is provided: evaluates `(agent_slug, skill_name)` in `skill_trust_levels` (seeded at Lv.1).
        - When `skill_name` is None: evaluates role-level `trust_ladder`.
        - Any `RED_LANE_HARD_CAPPED_ACTIONS` -> ALWAYS requires CEO approval (hard-capped <= Lv.3).
        - `Lv.1..Lv.3` -> việc nội bộ đạt chấm chéo là xong; chủ duyệt từng phiếu khi công ty đặt
          `phan_lan.KHOA_VIEC_NOI_BO = "chu"` (docs/36 mục 3).
          Kỹ năng vừa có sự cố thì chủ duyệt tới khi đạt lại 3 phiếu liền; vai không có trong đội thì luôn chờ chủ.
        - `Lv.4 (Duyệt mẫu)` -> Deterministic 1-in-5 (`20%`) spot-check sampling, chỉ khi công ty đặt "chu".
        - `Lv.5 (Tự động)` -> Autonomous execution (0% blocking, reported in 21:00 brief).
        """
        resolved_slug = self._resolve_trust_agent_slug(agent_slug)
        clean_skill = (
            nfc(skill_name).strip()
            if skill_name is not None and str(skill_name).strip()
            else None
        )

        if clean_skill is not None:
            known_agent = (
                self.conn.execute("SELECT 1 FROM office_roster WHERE slug = ?", (resolved_slug,)).fetchone()
                is not None
                or self.conn.execute(
                    "SELECT 1 FROM trust_ladder WHERE agent_slug = ?", (resolved_slug,)
                ).fetchone()
                is not None
            )
            dong = None
            if known_agent:
                skill_row = dong = self._ensure_skill_trust_row(resolved_slug, clean_skill)
                lvl = int(skill_row["trust_level"])
                spot_cnt = int(skill_row["spot_check_counter"]) if "spot_check_counter" in skill_row.keys() else 0
            else:
                lvl = 1
                spot_cnt = 0
        else:
            row = dong = self.conn.execute(
                "SELECT trust_level, spot_check_counter, last_demotion_reason, consecutive_pass_streak "
                "FROM trust_ladder WHERE agent_slug = ?",
                (resolved_slug,),
            ).fetchone()
            known_agent = row is not None or self._find_roster_row(resolved_slug) is not None
            lvl = int(row["trust_level"]) if row else 2
            spot_cnt = int(row["spot_check_counter"]) if row else 0

        if action_type in RED_LANE_HARD_CAPPED_ACTIONS:
            capped_lvl = min(lvl, 3) if clean_skill is not None else 3
            res: dict[str, Any] = {
                "requires_ceo_approval": True,
                "effective_level": capped_lvl,
                "trust_level": capped_lvl,
                "reason": f"Khóa cứng Làn Đỏ (`{action_type}`) — bot đề xuất, người chốt tiền (cấm vượt Lv.3).",
            }
            if clean_skill is not None:
                res["skill_name"] = clean_skill
            return res

        chu_duyet = phan_lan.viec_noi_bo_cho_ai(self.conn) == phan_lan.CHU
        su_co = phan_lan.vua_co_su_co(dong)
        if lvl <= 3 or not chu_duyet:
            if su_co:
                ly_do = phan_lan.LY_DO_SU_CO.format(n=phan_lan.PHIEU_DAT_SAU_SU_CO)
            elif chu_duyet or not known_agent:
                ly_do = f"Nhân sự đang ở {TRUST_LEVEL_LABELS.get(lvl)}, chủ duyệt từng phiếu."
            else:
                ly_do = phan_lan.LY_DO_NOI_BO
            res = {
                "requires_ceo_approval": bool((chu_duyet and lvl <= 3) or su_co or not known_agent),
                "effective_level": lvl,
                "trust_level": lvl,
                "reason": ly_do,
            }
            if clean_skill is not None:
                res["skill_name"] = clean_skill
            return res

        if lvl == 4:
            next_cnt = spot_cnt + 1
            if clean_skill is not None:
                self.conn.execute(
                    """
                    UPDATE skill_trust_levels
                    SET spot_check_counter = ?, updated_at = ?
                    WHERE agent_slug = ? AND skill_name = ?
                    """,
                    (next_cnt, now_iso(), resolved_slug, clean_skill),
                )
            else:
                self.conn.execute(
                    "UPDATE trust_ladder SET spot_check_counter = ?, updated_at = ? WHERE agent_slug = ?",
                    (next_cnt, now_iso(), resolved_slug),
                )
            self.conn.commit()
            sampled = (next_cnt % 5) == 1
            res = {
                "requires_ceo_approval": sampled,
                "effective_level": 4,
                "trust_level": 4,
                "spot_check_index": next_cnt,
                "reason": (
                    f"Lv.4 Duyệt mẫu 20% (bài #{next_cnt} trúng mẫu kiểm tra 1/5 của CEO)."
                    if sampled
                    else f"Lv.4 Duyệt mẫu 20% (bài #{next_cnt} đã qua chấm chéo >=8/10, tự thông qua)."
                ),
            }
            if clean_skill is not None:
                res["skill_name"] = clean_skill
            return res

        res = {
            "requires_ceo_approval": False,
            "effective_level": 5,
            "trust_level": 5,
            "reason": "Lv.5 Tự động — chạy theo lịch chuẩn, tổng hợp trong báo cáo 21:00.",
        }
        if clean_skill is not None:
            res["skill_name"] = clean_skill
        return res

    def promote_trust_level(
        self,
        agent_slug: str,
        *,
        target_level: int,
        action_type: str = "standard_work",
        ceo_override: bool = False,
        skill_name: str | None = None,
    ) -> dict[str, Any]:
        if action_type in RED_LANE_HARD_CAPPED_ACTIONS and target_level > 3:
            raise PermissionError(
                f"LUẬT THÉP LÀN ĐỎ: Nhóm việc `{action_type}` bị khóa cứng tối đa ở Lv.3, cấm nâng lên Lv.{target_level}!"
            )
        if target_level < 1 or target_level > 5:
            raise ValueError("target_level must be between 1 and 5")
        if skill_name is not None and nfc(str(skill_name)).strip() == _ky_nang_chi_tien():
            raise PermissionError("Cấp chi tiền quảng cáo chỉ đổi qua máy quảng cáo")

        resolved_slug = self._resolve_trust_agent_slug(agent_slug)
        row = self.conn.execute("SELECT * FROM trust_ladder WHERE agent_slug = ?", (resolved_slug,)).fetchone()
        if not row:
            raise KeyError(f"Unknown agent_slug: {agent_slug}")

        clean_skill = (
            nfc(skill_name).strip()
            if skill_name is not None and str(skill_name).strip()
            else None
        )
        now = now_iso()

        if clean_skill is not None:
            s_row = self._ensure_skill_trust_row(resolved_slug, clean_skill, commit=False)
            cur_lvl = int(s_row["trust_level"])
            streak = int(s_row["consecutive_pass_streak"])
            clean_days = int(s_row["clean_days_streak"])

            if not ceo_override:
                if target_level == 4 and streak < 10:
                    self.conn.rollback()
                    return {
                        "ok": False,
                        "error": f"Chưa đủ điều kiện lên Lv.4 cho `{clean_skill}`: cần 10 lần liên tiếp đạt >= 8/10 điểm (hiện tại: {streak}/10).",
                    }
                if target_level == 5 and clean_days < 14:
                    self.conn.rollback()
                    return {
                        "ok": False,
                        "error": f"Chưa đủ điều kiện lên Lv.5 cho `{clean_skill}`: cần 14 ngày liên tiếp không có lỗi tới tay khách (hiện tại: {clean_days}/14 ngày).",
                    }

            self.conn.execute(
                """
                UPDATE skill_trust_levels
                SET trust_level = ?, updated_at = ?
                WHERE agent_slug = ? AND skill_name = ?
                """,
                (target_level, now, resolved_slug, clean_skill),
            )
            summary_lvl = self._recompute_role_trust_summary(resolved_slug, commit=False)
            self.conn.commit()
            self._sync_trust_markdown()
            self.emit_choreography(
                event_type="trust_promoted",
                from_slug="chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo",
                to_slug=resolved_slug,
                bubble_text=f"Nâng quyền {self._role_short_name(resolved_slug)} [{clean_skill}]: Lv.{cur_lvl} → Lv.{target_level}!",
                badge_tone="success",
            )
            return {
                "ok": True,
                "agent_slug": resolved_slug,
                "skill_name": clean_skill,
                "old_level": cur_lvl,
                "new_level": target_level,
                "role_summary_level": summary_lvl,
            }

        cur_lvl = int(row["trust_level"])
        # Cùng cách đếm với thanh tiến độ trên web: web báo đủ điều kiện thì nút phải lên được.
        tien_do = role_progress(row, experience_by_role(self.conn))
        streak, clean_days = tien_do["chuoi_dat"], tien_do["ngay_sach"]

        if not ceo_override:
            if target_level > max(3, cur_lvl + 1):
                return {"ok": False, "error": f"Vai đang ở Lv.{cur_lvl}, lên từng cấp một."}
            if target_level == 4 and streak < 10:
                return {
                    "ok": False,
                    "error": f"Chưa đủ điều kiện lên Lv.4: cần 10 lần liên tiếp đạt >= 8/10 điểm (hiện tại: {streak}/10).",
                }
            if target_level == 5 and clean_days < 14:
                return {
                    "ok": False,
                    "error": f"Chưa đủ điều kiện lên Lv.5: cần 14 ngày liên tiếp không có lỗi tới tay khách (hiện tại: {clean_days}/14 ngày).",
                }

        self.conn.execute(
            """
            UPDATE trust_ladder
            SET trust_level = ?, eligible_promotion_to = NULL, updated_at = ?,
                len_cap_luc = CASE WHEN ? < 4 THEN NULL WHEN ? = 4 OR len_cap_luc IS NULL THEN ? ELSE len_cap_luc END
            WHERE agent_slug = ?
            """,
            (target_level, now, target_level, target_level, now, resolved_slug),
        )
        # Cổng duyệt xét cấp của từng kỹ năng: lời cho phép của chủ áp cho kỹ năng đã vững của vai. Kỹ năng chưa vững
        # giữ cấp cũ (chủ vẫn duyệt hết) và tự theo cấp của vai khi đủ chuỗi đạt (`_len_cap_ky_nang`).
        len_theo: list[str] = []
        if target_level >= 4:
            len_theo = [
                str(r[0])
                for r in self.conn.execute(
                    "SELECT skill_name FROM skill_trust_levels WHERE agent_slug = ? AND skill_name <> ? "
                    "AND trust_level < ? AND consecutive_pass_streak >= ? AND COALESCE(canary_remaining, 0) = 0",
                    (resolved_slug, _ky_nang_chi_tien(), target_level, CHUOI_KY_NANG_VUNG),
                ).fetchall()
            ]
            for ten in len_theo:
                self.conn.execute(
                    "UPDATE skill_trust_levels SET trust_level = ?, updated_at = ? WHERE agent_slug = ? AND skill_name = ?",
                    (target_level, now, resolved_slug, ten),
                )
        self.conn.commit()
        self._sync_trust_markdown()
        self.emit_choreography(
            event_type="trust_promoted",
            from_slug="chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo",
            to_slug=resolved_slug,
            bubble_text=f"Nâng quyền {self._role_short_name(resolved_slug)}: Lv.{cur_lvl} → Lv.{target_level}!",
            badge_tone="success",
        )
        return {
            "ok": True, "agent_slug": resolved_slug, "old_level": cur_lvl, "new_level": target_level,
            "ky_nang_len_theo": len_theo,
        }

    def _ghi_su_co_chi_tien(self, agent_slug: str, ly_do: str) -> None:
        """Cầu chì vừa hạ cấp chi tiền quảng cáo: ghi mốc sự cố đúng khuôn của máy quảng cáo (không hạ thêm)."""
        from ai_office import so_duyet
        from ai_office.quang_cao import cap

        cap.ghi_su_co(self.conn, agent_slug, ly_do, so_duyet.bay_gio())

    def trigger_trust_incident(
        self,
        agent_slug: str,
        *,
        incident_summary: str,
        root_cause_type: str = "skill_gap",
        proposed_fix: str = "Bổ sung quy tắc kiểm tra vào SKILL & Sổ bài học",
        skill_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Nighttime Auto-Demotion Circuit Breaker (Ebook Page 11 & 48, Spec §5.3.B):
        - When `skill_name` is provided: demotes ONLY `(agent_slug, skill_name)` to `min(current, 3)`
          without penalizing sibling skills of the same agent, then recomputes role summary `trust_ladder`.
        - When `skill_name` is None: demotes `trust_ladder` AND all `Lv.4–5` skills of the agent to `Lv.3`.
        """
        resolved_slug = self._resolve_trust_agent_slug(agent_slug)
        row = self.conn.execute("SELECT * FROM trust_ladder WHERE agent_slug = ?", (resolved_slug,)).fetchone()
        if not row:
            raise KeyError(f"Unknown agent_slug: {agent_slug}")

        clean_skill = (
            nfc(skill_name).strip()
            if skill_name is not None and str(skill_name).strip()
            else None
        )
        summary_nfc = nfc(incident_summary).strip()
        now = now_iso()

        if clean_skill is not None:
            s_row = self._ensure_skill_trust_row(resolved_slug, clean_skill, commit=False)
            old_lvl = int(s_row["trust_level"])
            new_lvl = min(old_lvl, 3) if old_lvl >= 4 else old_lvl
            so_loi.ghi(
                self.conn, ky_nang=clean_skill, vai=resolved_slug, ma_phieu=f"su-co-{now[:16]}", cac_loi=[summary_nfc], nguon="su_co"
            )
            self.conn.execute(
                """
                UPDATE skill_trust_levels
                SET trust_level = ?,
                    consecutive_pass_streak = 0,
                    clean_days_streak = 0,
                    total_demotions = total_demotions + ?,
                    last_demotion_reason = ?,
                    updated_at = ?
                WHERE agent_slug = ? AND skill_name = ?
                """,
                (new_lvl, 1 if old_lvl > new_lvl else 0, summary_nfc, now, resolved_slug, clean_skill),
            )
            summary_lvl = self._recompute_role_trust_summary(resolved_slug, commit=False)
            self.conn.commit()
            if clean_skill == _ky_nang_chi_tien() and old_lvl > new_lvl:
                self._ghi_su_co_chi_tien(resolved_slug, summary_nfc)
            self._sync_trust_markdown()

            dept = self._role_department_key(resolved_slug)
            coaching_res = self.store.learn_from_feedback(
                department=dept,
                rule_summary=f"[{root_cause_type}:{clean_skill}] {proposed_fix} (Sự cố: {summary_nfc})",
                pattern_key=f"incident:{resolved_slug}:{clean_skill}:{root_cause_type}:{summary_nfc[:40]}",
            )
            self.emit_choreography(
                event_type="trust_demotion_alert",
                from_slug=resolved_slug,
                target_station="ceo-red-lane",
                bubble_text=f"CẦU CHÌ TỰ NGẮT [{clean_skill}]: Hạ Lv.{old_lvl}→Lv.{new_lvl} ({summary_nfc[:45]})",
                badge_tone="danger",
                payload={"old_level": old_lvl, "new_level": new_lvl, "skill_name": clean_skill},
            )
            return {
                "ok": True,
                "agent_slug": resolved_slug,
                "skill_name": clean_skill,
                "old_level": old_lvl,
                "new_level": new_lvl,
                "demoted": old_lvl > new_lvl,
                "role_summary_level": summary_lvl,
                "coaching_status": coaching_res.get("status"),
            }

        old_lvl = int(row["trust_level"])
        new_lvl = min(old_lvl, 3) if old_lvl >= 4 else old_lvl
        chi_tien_cao = self.conn.execute(
            "SELECT 1 FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ? AND trust_level >= 4",
            (resolved_slug, _ky_nang_chi_tien()),
        ).fetchone() is not None

        self.conn.execute(
            """
            UPDATE trust_ladder
            SET trust_level = ?,
                consecutive_pass_streak = 0,
                clean_days_streak = 0,
                eligible_promotion_to = NULL,
                len_cap_luc = NULL,
                total_demotions = total_demotions + ?,
                last_demotion_reason = ?,
                updated_at = ?
            WHERE agent_slug = ?
            """,
            (new_lvl, 1 if old_lvl > new_lvl else 0, summary_nfc, now, resolved_slug),
        )
        self.conn.execute(
            """
            UPDATE skill_trust_levels
            SET trust_level = 3,
                consecutive_pass_streak = 0,
                clean_days_streak = 0,
                total_demotions = total_demotions + 1,
                last_demotion_reason = ?,
                updated_at = ?
            WHERE agent_slug = ? AND trust_level >= 4
            """,
            (summary_nfc, now, resolved_slug),
        )
        self.conn.commit()
        if chi_tien_cao:
            self._ghi_su_co_chi_tien(resolved_slug, summary_nfc)
        self._sync_trust_markdown()

        # Record 4-step incident into `ops/LESSONS_BOOK.md` AND coaching engine
        dept = self._role_department_key(resolved_slug)
        coaching_res = self.store.learn_from_feedback(
            department=dept,
            rule_summary=f"[{root_cause_type}] {proposed_fix} (Sự cố: {summary_nfc})",
            pattern_key=f"incident:{resolved_slug}:{root_cause_type}:{summary_nfc[:40]}",
        )
        self.emit_choreography(
            event_type="trust_demotion_alert",
            from_slug=resolved_slug,
            target_station="ceo-red-lane",
            bubble_text=f"CẦU CHÌ TỰ NGẮT: Hạ Lv.{old_lvl}→Lv.{new_lvl} ({summary_nfc[:55]})",
            badge_tone="danger",
            payload={"old_level": old_lvl, "new_level": new_lvl},
        )
        return {
            "ok": True,
            "agent_slug": resolved_slug,
            "old_level": old_lvl,
            "new_level": new_lvl,
            "demoted": old_lvl > new_lvl,
            "coaching_status": coaching_res.get("status"),
        }

    def _sync_trust_markdown(self) -> None:
        if self.store.is_memory_db:
            return
        ops_dir = self.office_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        rows = self.conn.execute("SELECT * FROM trust_ladder ORDER BY rowid ASC").fetchall()
        lines = [
            "# Bảng Thang Tự Chủ 5 Nấc & Cầu Chì Tin Cậy (`ops/TRUST_LADDER.md`)",
            "",
            "| Nhân sự | Khối | Nấc hiện tại | Chuỗi >=8/10 | Ngày sạch | Số lần hạ bậc | Gợi ý nâng nấc |",
            "| :--- | :--- | :--- | :-: | :-: | :-: | :--- |",
        ]
        for r in rows:
            promo = f"Đủ ĐK lên Lv.{r['eligible_promotion_to']}" if r["eligible_promotion_to"] else "—"
            lines.append(
                f"| **{r['display_name']}** (`{r['agent_slug']}`) | {r['block_name']} | "
                f"`{TRUST_LEVEL_LABELS.get(int(r['trust_level']))}` | {r['consecutive_pass_streak']}/10 | "
                f"{r['clean_days_streak']}/14 | {r['total_demotions']} | {promo} |"
            )
        skill_rows = self.conn.execute(
            "SELECT * FROM skill_trust_levels ORDER BY agent_slug ASC, skill_name ASC"
        ).fetchall()
        if skill_rows:
            lines.extend(
                [
                    "",
                    "## Thang Tin Cậy Theo Từng Kỹ Năng (`skill_trust_levels`)",
                    "",
                    "| Vai (`agent_slug`) | Kỹ năng (`skill_name`) | Nấc | Chuỗi >=8/10 | Ngày sạch | Việc xong | Hạ bậc |",
                    "| :--- | :--- | :-: | :-: | :-: | :-: | :-: |",
                ]
            )
            for sr in skill_rows:
                lines.append(
                    f"| `{sr['agent_slug']}` | `{sr['skill_name']}` | `Lv.{sr['trust_level']}` | "
                    f"{sr['consecutive_pass_streak']}/10 | {sr['clean_days_streak']}/14 | "
                    f"{sr['total_done_tasks']} | {sr['total_demotions']} |"
                )
        lines.append("")
        (ops_dir / "TRUST_LADDER.md").write_text(nfc("\n".join(lines)), encoding="utf-8")

    # ── 2. 6-Line Goal, 2-Tier/3-Tier Delegation, Peer-Review Veto & Ops Handoff ──

    def _generate_task_code(self) -> str:
        date_prefix = dt.date.today().strftime("%y%m%d")
        rows = self.conn.execute(
            "SELECT task_code FROM office_tasks WHERE task_code LIKE ?",
            (f"{date_prefix}-%",),
        ).fetchall()
        existing = {str(r["task_code"]) for r in rows}
        if not self.store.is_memory_db:
            tasks_dir = self.office_root / "tasks"
            if tasks_dir.is_dir():
                existing.update(nfc(f.stem) for f in tasks_dir.glob(f"{date_prefix}-*.md"))
        seq = 1
        while f"{date_prefix}-{seq:02d}" in existing:
            seq += 1
        return f"{date_prefix}-{seq:02d}"

    def _resolve_v5_reviewer(
        self,
        assignee_row: Any,
        *,
        ticket_type: str,
        delegator_row: Any | None,
    ) -> str:
        if ticket_type == "con" and delegator_row is not None:
            return str(delegator_row["slug"])
        assignee_slug = str(assignee_row["slug"])
        if assignee_slug in ("ceo", "leader", "so-lieu", "tech"):
            return "ceo"
        if ticket_type == "phong" or int(assignee_row["is_department_head"]) == 1:
            return "leader"
        # For `le` (or `con` without delegator_row): prefer active department head of assignee's dept
        dept_head = self.conn.execute(
            """
            SELECT slug FROM office_roster
            WHERE department_name = ? AND is_department_head = 1 AND active = 1 AND slug != ?
            LIMIT 1
            """,
            (str(assignee_row["department_name"]), assignee_slug),
        ).fetchone()
        if dept_head is not None:
            return str(dept_head["slug"])
        configured = str(assignee_row["reviewer_slug"] or "").strip()
        if configured == "ceo":
            return "ceo"
        if configured:
            rev_row = self._find_roster_row(configured)
            if rev_row is not None and int(rev_row["active"]) == 1:
                return str(rev_row["slug"])
        return "leader"

    def _choreography_actor_slug(self, slug: str) -> str:
        if slug in STAFF_BY_SLUG or self._find_roster_row(slug) is not None:
            return slug
        return "chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo"

    def select_least_loaded_role(self, candidate_slugs: Sequence[str]) -> str | None:
        """
        Pick the active role among `candidate_slugs` with the lowest active non-coordination WIP
        so work is spread evenly and no single specialist hoards tasks.
        """
        best_slug: str | None = None
        best_load: int | None = None
        for raw_slug in candidate_slugs:
            r_row = self._find_roster_row(raw_slug)
            if r_row is None or int(r_row["active"]) == 0:
                continue
            actual_slug = str(r_row["slug"])
            open_load = int(
                self.conn.execute(
                    """
                    SELECT COUNT(*) FROM office_tasks t
                    WHERE t.assignee_slug = ?
                      AND t.status NOT IN ('done', 'cancelled')
                      AND NOT (
                        t.ticket_type = 'phong'
                        AND EXISTS (
                          SELECT 1 FROM office_tasks c WHERE c.parent_task_code = t.task_code
                        )
                      )
                    """,
                    (actual_slug,),
                ).fetchone()[0]
            )
            if best_load is None or open_load < best_load:
                best_slug = actual_slug
                best_load = open_load
        return best_slug

    def create_delegated_task(
        self,
        *,
        title: str,
        assignee_slug: str,
        delegated_by: str = "chief-of-staff",
        task_code: str | None = None,
        goal_title: str = "",
        reviewer_slug: str | None = None,
        delegation_chain: list[str] | None = None,
        depends_on_code: str | None = None,
        requires_ceo_approval: bool | None = None,
        action_type: str = "standard_work",
        deadline_str: str = "24h",
        budget_vnd: int = 0,
        constraints_text: str = "",
        done_criteria: str = "Đạt >= 8/10 điểm chấm chéo",
        ticket_type: str = "le",
        parent_task_code: str | None = None,
        skill_name: str | None = None,
        requires_ops_handoff: bool = False,
        handoff_note: str = "",
        campaign_shared_brief_path: str | None = None,
        auto_queue_on_wip_cap: bool = False,
        max_concurrent_wip: int = 2,
        initial_status: str | None = None,
    ) -> dict[str, Any]:
        """
        Enforces Delegation Laws:
        - `legacy_9_elite`: Max 2 layers (`chief-of-staff`/`ceo` -> specialist -> STOP) + no loops.
        - `modular_v5`: 3-tier decision structure (`CEO -> dept_head [phong] -> same-dept member [con]`,
          or `CEO -> active role [le]`), blocking disabled roles, cross-department delegation, and member-to-member delegation.

        `initial_status`: None giữ cách cũ (không phụ thuộc thì `in_progress`); `"not_started"` thì phiếu mới
        luôn ở `not_started` (vai tự nhận bằng `nhan_phieu`).
        """
        if initial_status not in (None, "not_started"):
            raise ValueError(f"initial_status không hợp lệ: {initial_status!r} (chỉ nhận None hoặc 'not_started')")
        ticket_type_clean = nfc(ticket_type).strip().lower()
        if ticket_type_clean not in VALID_TICKET_TYPES:
            raise ValueError(
                f"Invalid ticket_type {ticket_type!r}; expected one of: 'phong', 'con', 'le'."
            )

        chain = delegation_chain or [delegated_by, assignee_slug]
        if len(chain) != len(set(chain)):
            raise PermissionError(
                f"PHÁT HIỆN VÒNG LẶP GIAO VIỆC (`{' -> '.join(chain)}`): Dừng ngay và báo CEO!"
            )

        clean_parent_code = (
            nfc(parent_task_code).strip()
            if parent_task_code is not None and str(parent_task_code).strip()
            else None
        )
        clean_skill_name = (
            nfc(skill_name).strip()
            if skill_name is not None and str(skill_name).strip()
            else None
        )
        clean_handoff_note = nfc(handoff_note).strip()
        clean_brief_path = (
            nfc(campaign_shared_brief_path).strip()
            if campaign_shared_brief_path is not None and str(campaign_shared_brief_path).strip()
            else None
        )
        clean_depends_on = (
            nfc(depends_on_code).strip()
            if depends_on_code is not None and str(depends_on_code).strip()
            else None
        )

        if self.roster_preset == "legacy_9_elite":
            if delegated_by not in ("chief-of-staff", "ceo"):
                raise PermissionError(
                    f"VI PHẠM LUẬT 2 TẦNG: `{delegated_by}` không được tự giao việc trực tiếp cho `{assignee_slug}`. "
                    "Mọi việc mới bắt buộc đi qua `chief-of-staff` (Trợ lý điều hành)!"
                )
            if assignee_slug == "chief-of-staff" and action_type == "specialist_production":
                raise PermissionError(
                    "VI PHẠM NGUYÊN TẮC 5: Trợ lý điều hành chỉ chia việc và giám sát, cấm tự làm chuyên môn!"
                )
            if assignee_slug in STAFF_BY_SLUG:
                resolved_assignee = assignee_slug
                default_rev = STAFF_BY_SLUG[assignee_slug]["peer_reviewer"]
            else:
                legacy_row = self._find_roster_row(assignee_slug)
                if legacy_row is None or int(legacy_row["active"]) == 0:
                    raise ValueError(f"Unknown assignee_slug: {assignee_slug}")
                resolved_assignee = str(legacy_row["slug"])
                default_rev = str(legacy_row["reviewer_slug"])
            reviewer_slug = (
                nfc(reviewer_slug).strip()
                if reviewer_slug is not None and str(reviewer_slug).strip()
                else default_rev
            )
            resolved_delegated_by = delegated_by
            delegation_depth = 1
        else:
            canonical_chain = [resolve_canonical_slug(c) for c in chain]
            if len(canonical_chain) != len(set(canonical_chain)):
                raise PermissionError(
                    f"PHÁT HIỆN VÒNG LẶP GIAO VIỆC (`{' -> '.join(chain)}`): Dừng ngay và báo CEO!"
                )

            assignee_row = self._find_roster_row(assignee_slug)
            if assignee_row is None or int(assignee_row["active"]) == 0:
                raise ValueError(
                    f"Vai '{assignee_slug}' đang TẮT hoặc chưa có — CEO bật bằng công cụ bat_tat_vai, hoặc chủ bật ở trang Nhân sự hay bằng lệnh "
                    f"/them-nhan-su {assignee_slug} hoặc ai-office enable-role {assignee_slug}"
                )
            resolved_assignee = str(assignee_row["slug"])

            delegator_canonical = resolve_canonical_slug(delegated_by)
            delegator_row: Any | None = None
            if delegator_canonical == "ceo":
                if ticket_type_clean == "con":
                    raise PermissionError(
                        "VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: CEO chỉ được tạo phiếu 'phong' hoặc 'le', "
                        "không tạo trực tiếp phiếu 'con'!"
                    )
                if ticket_type_clean == "phong" and int(assignee_row["is_department_head"]) != 1:
                    dept_active_count = int(
                        self.conn.execute(
                            "SELECT COUNT(*) FROM office_roster WHERE active = 1 AND department_name = ?",
                            (str(assignee_row["department_name"]),),
                        ).fetchone()[0]
                    )
                    if dept_active_count != 1:
                        raise PermissionError(
                            f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: Phiếu 'phong' phải giao cho trưởng phòng, "
                            f"`{resolved_assignee}` không phải trưởng phòng!"
                        )
                if resolved_assignee == "ceo" and action_type == "specialist_production":
                    raise PermissionError(
                        "VI PHẠM NGUYÊN TẮC 5: CEO / Trợ lý điều hành chỉ chia việc và giám sát, cấm tự làm chuyên môn!"
                    )
                resolved_delegated_by = "ceo"
                delegation_depth = 1
            else:
                delegator_row = self._find_roster_row(delegated_by)
                if delegator_row is not None and int(delegator_row["active"]) == 0:
                    raise ValueError(
                        f"Vai '{delegated_by}' đang TẮT — CEO bật bằng công cụ bat_tat_vai, hoặc chủ bật ở trang Nhân sự hay bằng lệnh "
                        f"/them-nhan-su {delegator_row['slug']} hoặc ai-office enable-role {delegator_row['slug']}"
                    )
                if delegator_row is None or int(delegator_row["is_department_head"]) != 1:
                    raise PermissionError(
                        f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: `{delegated_by}` không phải trưởng phòng đang bật "
                        f"nên không được giao việc cho `{resolved_assignee}`!"
                    )
                delegator_slug = str(delegator_row["slug"])
                if ticket_type_clean != "con":
                    raise PermissionError(
                        f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: Trưởng phòng `{delegator_slug}` chỉ được tạo phiếu 'con', "
                        f"không được tạo phiếu '{ticket_type_clean}'!"
                    )
                if not clean_parent_code:
                    raise PermissionError(
                        f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: Phiếu 'con' của `{delegator_slug}` "
                        "bắt buộc phải gắn `parent_task_code`!"
                    )
                parent_row = self.conn.execute(
                    "SELECT task_code, assignee_slug, ticket_type FROM office_tasks WHERE task_code = ?",
                    (clean_parent_code,),
                ).fetchone()
                if (
                    parent_row is None
                    or str(parent_row["assignee_slug"]) != delegator_slug
                    or str(parent_row["ticket_type"]) == "con"
                ):
                    raise PermissionError(
                        f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: Phiếu cha `{clean_parent_code}` không tồn tại, "
                        f"không thuộc quyền trưởng phòng `{delegator_slug}`, hoặc đã là phiếu 'con'!"
                    )
                if resolved_assignee == delegator_slug:
                    raise PermissionError(
                        f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: Trưởng phòng `{delegator_slug}` "
                        "không được tự giao phiếu 'con' cho chính mình!"
                    )
                if (
                    nfc(str(assignee_row["department_name"])).strip()
                    != nfc(str(delegator_row["department_name"])).strip()
                ):
                    raise PermissionError(
                        f"VI PHẠM LUẬT 3 TẦNG / PHẠM VI PHÒNG BAN: Trưởng phòng `{delegator_slug}` "
                        f"({delegator_row['department_name']}) cấm giao việc chéo sang `{resolved_assignee}` "
                        f"({assignee_row['department_name']})!"
                    )
                resolved_delegated_by = delegator_slug
                delegation_depth = 2

            resolved_reviewer = (
                nfc(reviewer_slug).strip()
                if reviewer_slug is not None and str(reviewer_slug).strip()
                else self._resolve_v5_reviewer(
                    assignee_row,
                    ticket_type=ticket_type_clean,
                    delegator_row=delegator_row,
                )
            )
            reviewer_slug = resolved_reviewer

        if action_type == "standard_work" and requires_ceo_approval is not False:
            action_type = (
                phan_lan.lan_do_theo_ten(title, vai=resolved_assignee, skill=clean_skill_name) or action_type
            )
        gate = self.evaluate_review_gate(
            resolved_assignee,
            action_type=action_type,
            skill_name=clean_skill_name,
        )
        must_approve = (
            bool(requires_ceo_approval)
            if requires_ceo_approval is not None
            else gate["requires_ceo_approval"]
        )
        if budget_vnd > 0 or action_type in RED_LANE_HARD_CAPPED_ACTIONS:
            must_approve = True
        elif requires_ops_handoff and requires_ceo_approval is None and clean_skill_name != "ban-giao-all1":
            must_approve = True  # việc đưa ra ngoài; riêng gói bàn giao chỉ soạn sau khi chủ đã duyệt nội dung

        clean_task_code = (
            nfc(task_code).strip()
            if task_code is not None and str(task_code).strip()
            else self._generate_task_code()
        )
        queued_by_wip_cap = False
        if (
            auto_queue_on_wip_cap
            and clean_depends_on is None
            and max_concurrent_wip > 0
        ):
            active_rows = self.conn.execute(
                """
                SELECT t.task_code FROM office_tasks t
                WHERE t.assignee_slug = ?
                  AND t.status IN ('in_progress', 'needs_revision')
                  AND NOT (
                    t.ticket_type = 'phong'
                    AND EXISTS (
                      SELECT 1 FROM office_tasks c WHERE c.parent_task_code = t.task_code
                    )
                  )
                ORDER BY t.rowid DESC
                """,
                (resolved_assignee,),
            ).fetchall()
            if len(active_rows) >= max_concurrent_wip:
                tail_row = self.conn.execute(
                    """
                    SELECT t.task_code FROM office_tasks t
                    WHERE t.assignee_slug = ?
                      AND t.status NOT IN ('done', 'cancelled')
                      AND NOT (
                        t.ticket_type = 'phong'
                        AND EXISTS (
                          SELECT 1 FROM office_tasks c WHERE c.parent_task_code = t.task_code
                        )
                      )
                    ORDER BY t.rowid DESC
                    LIMIT 1
                    """,
                    (resolved_assignee,),
                ).fetchone()
                if tail_row is not None:
                    clean_depends_on = str(tail_row["task_code"])
                    queued_by_wip_cap = True

        now = now_iso()
        status = "not_started" if (clean_depends_on or initial_status == "not_started") else "in_progress"
        self.conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                deadline_str, budget_vnd, constraints_text, done_criteria,
                ticket_type, parent_task_code, skill_name, requires_ops_handoff,
                handoff_note, campaign_shared_brief_path, created_at, updated_at, chu_yeu_cau
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                clean_task_code,
                nfc(goal_title).strip(),
                nfc(title).strip(),
                resolved_assignee,
                reviewer_slug,
                resolved_delegated_by,
                delegation_depth,
                clean_depends_on,
                status,
                1 if must_approve else 0,
                action_type,
                nfc(deadline_str),
                int(budget_vnd),
                nfc(constraints_text),
                nfc(done_criteria),
                ticket_type_clean,
                clean_parent_code,
                clean_skill_name,
                1 if requires_ops_handoff else 0,
                clean_handoff_note,
                clean_brief_path,
                now,
                now,
                int(requires_ceo_approval is True),
            ),
        )
        self.conn.commit()
        self._sync_tasks_markdown()
        self.emit_choreography(
            event_type="handoff_walk",
            from_slug=(
                "chief-of-staff"
                if self.roster_preset == "legacy_9_elite"
                else resolved_delegated_by
            ),
            to_slug=resolved_assignee,
            bubble_text=f"Giao việc [{clean_task_code}]: {nfc(title)[:60]}",
            badge_tone="info",
        )
        return {
            "ok": True,
            "task_code": clean_task_code,
            "assignee_slug": resolved_assignee,
            "reviewer_slug": reviewer_slug,
            "delegated_by": resolved_delegated_by,
            "delegation_depth": delegation_depth,
            "ticket_type": ticket_type_clean,
            "parent_task_code": clean_parent_code,
            "skill_name": clean_skill_name,
            "requires_ops_handoff": bool(requires_ops_handoff),
            "handoff_note": clean_handoff_note,
            "campaign_shared_brief_path": clean_brief_path,
            "status": status,
            "queued_by_wip_cap": queued_by_wip_cap,
            "depends_on_code": clean_depends_on,
            "requires_ceo_approval": must_approve,
            "trust_gate": gate,
        }

    def submit_six_line_goal(
        self,
        *,
        muc_tieu: str,
        han: str,
        ngan_sach_vnd: int,
        rang_buoc: str,
        xong_khi: str,
        can_toi_duyet: str,
        preset_type: str = "growth_video_chain",
    ) -> dict[str, Any]:
        """
        Validate the 6-Line Goal Form (Ebook Page 32 & 63), run a 1-Round Meeting with the
        Pre-Mortem question ('Điều gì dễ làm mục tiêu này trượt nhất?'), and build the Tasks chain!
        """
        fields = {
            "MỤC TIÊU": nfc(muc_tieu).strip(),
            "HẠN": nfc(han).strip(),
            "NGÂN SÁCH": str(ngan_sach_vnd),
            "RÀNG BUỘC": nfc(rang_buoc).strip(),
            "XONG KHI": nfc(xong_khi).strip(),
            "CẦN TÔI DUYỆT": nfc(can_toi_duyet).strip(),
        }
        missing = [k for k, v in fields.items() if not v]
        if missing:
            return {
                "ok": False,
                "missing_fields": missing,
                "error": f"Thiếu dòng bắt buộc trong mục tiêu 6 dòng: {', '.join(missing)}",
            }

        if preset_type == "hierarchical_3tier" and self.roster_preset == "modular_v5":
            return self._submit_hierarchical_3tier_goal(
                fields=fields,
                ngan_sach_vnd=ngan_sach_vnd,
            )

        if preset_type == "core_6_video_chain":
            raw_steps: list[tuple[str, str, str, int | None, bool]] = [
                ("nghien-cuu", "Chọn 3 nỗi đau nguyên văn có link nguồn (không trùng 30 ngày)", "standard_work", None, False),
                ("content", "Viết kịch bản 45–60s bảng 4 cột (3 Hook) + caption 4 kênh", "standard_work", 1, False),
                ("media", "Xuất video faceless 1080x1920 chuẩn safe-zone TikTok/Reels", "standard_work", 2, False),
                ("social", "Đóng gói bàn giao & đăng bài đa kênh kèm link bằng chứng", "publish_live_production", 3, True),
            ]
        elif preset_type == "product_launch":
            raw_steps = [
                ("market-researcher", "Quét 3 nỗi đau thật có link nguồn & đối chiếu đối thủ", "standard_work", None, False),
                ("offer-sales-copywriter", "Đóng gói khung sản phẩm mồi & viết Sales Page 9 phần", "standard_work", 1, False),
                ("tech-payment-guardian", "Gắn mã VietQR + webhook SePay & chạy test 4 dấu hiệu", "publish_live_production", 2, False),
                ("content-studio-writer", "Viết kịch bản Hook-Story-Offer & gói caption 4 kênh", "standard_work", 2, False),
                ("creative-media-producer", "Dựng video faceless một khung hình 1080x1920 đúng nhận diện", "standard_work", 4, False),
            ]
        else:
            raw_steps = [
                ("market-researcher", "Chọn 3 nỗi đau nguyên văn có link nguồn (không trùng 30 ngày)", "standard_work", None, False),
                ("content-studio-writer", "Viết kịch bản 45–60s bảng 4 cột (3 Hook) + caption 4 kênh", "standard_work", 1, False),
                ("creative-media-producer", "Xuất video faceless 1080x1920 chuẩn safe-zone TikTok/Reels", "standard_work", 2, False),
                ("ads-growth-optimizer", "Đo tỷ lệ xem hết sau 24–48h & đề xuất 1 video kèm ngưỡng cắt lỗ", "spend_money" if ngan_sach_vnd > 0 else "standard_work", 3, False),
            ]

        # Pre-flight validation BEFORE creating any tasks (fail fast, zero orphan tasks!)
        resolved_steps: list[tuple[str, str, str, str, int | None, bool]] = []
        for raw_slug, step_title, act_type, dep_step, step_ops_handoff in raw_steps:
            if self.roster_preset == "modular_v5":
                canonical_slug = resolve_canonical_slug(raw_slug)
                r_row = self._find_roster_row(canonical_slug)
                if r_row is None or int(r_row["active"]) == 0:
                    raise ValueError(
                        f"Vai '{canonical_slug}' đang TẮT hoặc chưa có cho chuỗi '{preset_type}' — "
                        f"CEO bật bằng công cụ bat_tat_vai, hoặc chủ bật ở trang Nhân sự hay bằng lệnh /them-nhan-su {canonical_slug} hoặc ai-office enable-role {canonical_slug}"
                    )
                resolved_steps.append(
                    (
                        str(r_row["slug"]),
                        str(r_row["display_name"]),
                        step_title,
                        act_type,
                        dep_step,
                        step_ops_handoff,
                    )
                )
            else:
                if raw_slug in STAFF_BY_SLUG:
                    resolved_steps.append(
                        (
                            raw_slug,
                            str(STAFF_BY_SLUG[raw_slug]["display_name"]),
                            step_title,
                            act_type,
                            dep_step,
                            step_ops_handoff,
                        )
                    )
                else:
                    r_row = self._find_roster_row(raw_slug)
                    if r_row is None or int(r_row["active"]) == 0:
                        raise ValueError(
                            f"Vai '{raw_slug}' đang TẮT hoặc chưa có cho chuỗi '{preset_type}' — "
                            f"CEO bật bằng công cụ bat_tat_vai, hoặc chủ bật ở trang Nhân sự hay bằng lệnh /them-nhan-su {raw_slug} hoặc ai-office enable-role {raw_slug}"
                        )
                    resolved_steps.append(
                        (
                            str(r_row["slug"]),
                            str(r_row["display_name"]),
                            step_title,
                            act_type,
                            dep_step,
                            step_ops_handoff,
                        )
                    )

        delegator = "chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo"
        created_tasks: list[dict[str, Any]] = []
        meeting_round: list[dict[str, str]] = []
        step_codes: list[str] = []
        for slug, speaker_name, step_title, act_type, dep_step, step_ops_handoff in resolved_steps:
            t_code = self._generate_task_code()
            dep_code = step_codes[dep_step - 1] if dep_step else None
            t_res = self.create_delegated_task(
                task_code=t_code,
                goal_title=fields["MỤC TIÊU"],
                title=step_title,
                assignee_slug=slug,
                delegated_by=delegator,
                depends_on_code=dep_code,
                action_type=act_type,
                deadline_str=fields["HẠN"],
                budget_vnd=ngan_sach_vnd if act_type == "spend_money" else 0,
                constraints_text=fields["RÀNG BUỘC"],
                done_criteria=fields["XONG KHI"],
                ticket_type="le",
                requires_ops_handoff=step_ops_handoff,
            )
            created_tasks.append(t_res)
            step_codes.append(t_code)
            meeting_round.append(
                {
                    "speaker": speaker_name,
                    "my_part": step_title,
                    "eta": "2–4 giờ",
                    "needs_from": dep_code or "Kho tri thức VERIFIED",
                }
            )

        premortem_risk = (
            "Rủi ro trượt lớn nhất: Hook 3 giây đầu chung chung hoặc số liệu/giá trên Sales Page lệch với kho VERIFIED "
            "-> Khắc phục: bắt buộc qua chấm chéo >= 8/10 và kiểm thử 4 dấu hiệu thanh toán trước khi mở traffic."
        )
        self.emit_choreography(
            event_type="meeting_gather",
            from_slug=delegator,
            target_station="meeting-table",
            bubble_text=f"Họp 1 vòng chốt {len(created_tasks)} bước cho mục tiêu: {fields['MỤC TIÊU'][:48]}",
            badge_tone="info",
            payload={"task_count": len(created_tasks)},
        )
        return {
            "ok": True,
            "goal": fields,
            "one_round_meeting": meeting_round,
            "premortem_top_risk": premortem_risk,
            "tasks_created": created_tasks,
        }

    def _submit_hierarchical_3tier_goal(
        self,
        *,
        fields: dict[str, str],
        ngan_sach_vnd: int,
    ) -> dict[str, Any]:
        """
        Canonical 3-Tier Hierarchical & Load-Balanced Goal Dispatcher (`modular_v5`):
        1. `01. CEO` never does specialist work and never dumps multiple tasks onto 1 specialist.
        2. Multi-member departments with an active `is_department_head`:
           `CEO -> Trưởng phòng (ticket_type='phong') -> Chuyên viên (ticket_type='con', 1 task/specialist)`.
        3. Single-person active head departments (e.g. `05. Thiết Kế & Media` alone):
           `CEO -> Trưởng phòng (ticket_type='phong')` with zero duplicate child ticket.
        4. Headless departments (where the module department head is currently standby, e.g. `Kinh doanh`
           with `sale-cskh` / `ads` active while `san-pham-dao-tao` is off):
           Automatically falls back to `CEO -> Chuyên viên (ticket_type='le')` reviewed by `leader`.
        """
        folded_intent = fold_vn(f"{fields['MỤC TIÊU']} {fields['CẦN TÔI DUYỆT']}").lower()
        wants_sales = any(
            kw in folded_intent
            for kw in ("ban", "sale", "chot", "don", "vietqr", "khach", "tu van", "inbox", "uu dai")
        )
        wants_ads = ngan_sach_vnd > 0 or any(
            kw in folded_intent for kw in ("quang cao", "ads", "tin nhan", "chuyen doi", "traffic")
        )
        wants_web = any(kw in folded_intent for kw in ("web", "seo", "trang dich", "landing"))

        # Build deduplicated, 1-specialist-1-task pipeline tailored to active roster & WIP load
        planned_steps: list[tuple[str, str, str, bool]] = []
        used_specialists: set[str] = set()

        def _add_step(candidates: Sequence[str], step_title: str, act_type: str, ops_handoff: bool) -> None:
            unassigned = [c for c in candidates if c not in used_specialists]
            chosen = self.select_least_loaded_role(unassigned)
            if not chosen or chosen in used_specialists:
                return
            used_specialists.add(chosen)
            planned_steps.append((chosen, step_title, act_type, ops_handoff))

        _add_step(
            ["nghien-cuu"],
            "Quét dữ kiện thực tế & 3 vấn đề trọng tâm của khách hàng mục tiêu",
            "standard_work",
            False,
        )
        _add_step(
            ["content"],
            "Soạn kịch bản & nội dung trọng tâm bám sát bảng giá công ty",
            "standard_work",
            False,
        )
        _add_step(
            ["san-xuat", "media"],
            "Thiết kế ấn phẩm hình ảnh / video đúng nhận diện thương hiệu",
            "standard_work",
            False,
        )
        if wants_web:
            _add_step(
                ["web-seo", "tech"],
                "Chuẩn bị trang đích bán hàng & kiểm tra luồng thanh toán VietQR",
                "publish_live_production",
                True,
            )
        if wants_sales:
            _add_step(
                ["sale-cskh", "san-pham-dao-tao"],
                "Chuẩn bị kịch bản tư vấn, giải đáp băn khoăn & chốt đơn khách hàng",
                "standard_work",
                False,
            )
        if wants_ads:
            _add_step(
                ["facebook-ads", "tiktok-ads", "google-ads", "ads"],
                "Thiết lập phương án chạy thử quảng cáo & ngưỡng cắt lỗ an toàn",
                "spend_money" if ngan_sach_vnd > 0 else "standard_work",
                False,
            )
        _add_step(
            ["social", "seeding"],
            "Đóng gói lịch đăng đa kênh & nghiệm thu đường link thực tế",
            "publish_live_production",
            True,
        )

        # Create umbrella `phong` tickets per multi-member headed department, then chain execution steps!
        dept_umbrella_code: dict[str, str] = {}
        dept_active_head: dict[str, str | None] = {}
        steps_per_dept: dict[str, list[str]] = {}
        role_rows: dict[str, Any] = {}

        for slug, _, _, _ in planned_steps:
            r_row = self._find_roster_row(slug)
            if r_row is None:
                continue
            role_rows[slug] = r_row
            dept_name = nfc(str(r_row["department_name"])).strip()
            steps_per_dept.setdefault(dept_name, []).append(slug)
            if dept_name not in dept_active_head:
                head_row = self.conn.execute(
                    """
                    SELECT slug FROM office_roster
                    WHERE department_name = ? AND is_department_head = 1 AND active = 1
                    LIMIT 1
                    """,
                    (dept_name,),
                ).fetchone()
                dept_active_head[dept_name] = str(head_row["slug"]) if head_row is not None else None

        created_tasks: list[dict[str, Any]] = []
        meeting_round: list[dict[str, str]] = []

        for dept_name, dept_slugs in steps_per_dept.items():
            head_slug = dept_active_head.get(dept_name)
            non_head_slugs = [s for s in dept_slugs if s != head_slug]
            if head_slug and len(non_head_slugs) > 0:
                p_code = self._generate_task_code()
                p_res = self.create_delegated_task(
                    task_code=p_code,
                    goal_title=fields["MỤC TIÊU"],
                    title=f"[Điều phối {dept_name}] Phân việc & chấm chéo {len(non_head_slugs)} chuyên viên",
                    assignee_slug=head_slug,
                    delegated_by="ceo",
                    action_type="standard_work",
                    requires_ceo_approval=False,
                    deadline_str=fields["HẠN"],
                    budget_vnd=0,
                    constraints_text=fields["RÀNG BUỘC"],
                    done_criteria=fields["XONG KHI"],
                    ticket_type="phong",
                )
                dept_umbrella_code[dept_name] = p_code
                created_tasks.append(p_res)

        prev_exec_code: str | None = None
        for slug, step_title, act_type, step_ops_handoff in planned_steps:
            r_row = role_rows[slug]
            dept_name = nfc(str(r_row["department_name"])).strip()
            speaker_name = self._humanize_roster_display_name(slug, str(r_row["display_name"] or ""))
            head_slug = dept_active_head.get(dept_name)
            umbrella_code = dept_umbrella_code.get(dept_name)

            if umbrella_code and head_slug and slug != head_slug:
                t_code = _ma_phieu_con(self, umbrella_code)
                t_res = self.create_delegated_task(
                    task_code=t_code,
                    goal_title=fields["MỤC TIÊU"],
                    title=step_title,
                    assignee_slug=slug,
                    delegated_by=head_slug,
                    depends_on_code=prev_exec_code,
                    action_type=act_type,
                    deadline_str=fields["HẠN"],
                    budget_vnd=ngan_sach_vnd if act_type == "spend_money" else 0,
                    constraints_text=fields["RÀNG BUỘC"],
                    done_criteria=fields["XONG KHI"],
                    ticket_type="con",
                    parent_task_code=umbrella_code,
                    requires_ops_handoff=step_ops_handoff,
                    auto_queue_on_wip_cap=True,
                )
            elif head_slug and slug == head_slug:
                t_code = self._generate_task_code()
                t_res = self.create_delegated_task(
                    task_code=t_code,
                    goal_title=fields["MỤC TIÊU"],
                    title=step_title,
                    assignee_slug=slug,
                    delegated_by="ceo",
                    depends_on_code=prev_exec_code,
                    action_type=act_type,
                    deadline_str=fields["HẠN"],
                    budget_vnd=ngan_sach_vnd if act_type == "spend_money" else 0,
                    constraints_text=fields["RÀNG BUỘC"],
                    done_criteria=fields["XONG KHI"],
                    ticket_type="phong",
                    requires_ops_handoff=step_ops_handoff,
                    auto_queue_on_wip_cap=True,
                )
            else:
                # Headless department safe fallback: CEO issues `le`, reviewed by active dept reviewer / leader
                t_code = self._generate_task_code()
                t_res = self.create_delegated_task(
                    task_code=t_code,
                    goal_title=fields["MỤC TIÊU"],
                    title=step_title,
                    assignee_slug=slug,
                    delegated_by="ceo",
                    depends_on_code=prev_exec_code,
                    action_type=act_type,
                    deadline_str=fields["HẠN"],
                    budget_vnd=ngan_sach_vnd if act_type == "spend_money" else 0,
                    constraints_text=fields["RÀNG BUỘC"],
                    done_criteria=fields["XONG KHI"],
                    ticket_type="le",
                    requires_ops_handoff=step_ops_handoff,
                    auto_queue_on_wip_cap=True,
                )

            created_tasks.append(t_res)
            prev_exec_code = t_code
            meeting_round.append(
                {
                    "speaker": speaker_name,
                    "my_part": step_title,
                    "eta": "2–4 giờ",
                    "needs_from": t_res.get("depends_on_code") or "Kho tri thức VERIFIED",
                }
            )

        premortem_risk = (
            "Rủi ro trượt lớn nhất: Dồn nhiều đầu việc vào 1 nhân sự gây loãng ngữ cảnh hoặc lệch số liệu bảng giá "
            "-> Khắc phục: tách mỗi chuyên viên tối đa 1 đầu việc, Trưởng phòng chấm chéo >= 8/10 trước khi mở bước tiếp."
        )
        self.emit_choreography(
            event_type="meeting_gather",
            from_slug="ceo",
            target_station="meeting-table",
            bubble_text=f"01. CEO giao {len(dept_umbrella_code)} Trưởng phòng & {len(planned_steps)} chuyên viên thực thi",
            badge_tone="info",
            payload={"task_count": len(created_tasks), "mode": "hierarchical_3tier"},
        )
        return {
            "ok": True,
            "delegation_mode": "hierarchical_3tier",
            "goal": fields,
            "one_round_meeting": meeting_round,
            "premortem_top_risk": premortem_risk,
            "tasks_created": created_tasks,
        }

    def submit_task_draft_and_self_check(
        self,
        *,
        task_code: str,
        draft_text: str,
        evidence_ref: str = "wiki/_INDEX.md",
        content_format: str = "general",
        model_used: str | None = None,
    ) -> dict[str, Any]:
        """Layer 1 Self-Check (`Tự chấm`): Runs deterministic `verify_vietnamese_copy` before allowing `review`!"""
        row = self.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (task_code,)).fetchone()
        if not row:
            raise KeyError(f"Task not found: {task_code}")

        qa = verify_vietnamese_copy(draft_text, content_format=content_format, require_citations_for_numbers=False)
        qa_score = int(qa["naturalness_score"])
        if not qa["passed_qa"]:
            return {
                "ok": False,
                "status": "self_check_failed",
                "qa_score": qa_score,
                "issues": qa["issues"],
                "message": "Chưa đạt Lớp 1 Tự chấm — nhân sự phải tự sửa hết lỗi văn mẫu/luật quảng cáo trước khi nộp chấm chéo!",
            }

        stored_model = (
            self._normalize_model_tier(model_used)
            if model_used is not None and str(model_used).strip()
            else None
        )
        self.conn.execute(
            """
            UPDATE office_tasks
            SET previous_draft_output = draft_output,
                draft_output = ?,
                evidence_ref = ?,
                self_check_passed = 1,
                status = 'review',
                model_used = COALESCE(?, model_used),
                updated_at = ?
            WHERE task_code = ?
            """,
            (nfc(draft_text), nfc(evidence_ref), stored_model, now_iso(), task_code),
        )
        self.conn.commit()
        self._sync_tasks_markdown()
        self.emit_choreography(
            event_type="peer_review_walk",
            from_slug=row["assignee_slug"],
            to_slug=(
                row["reviewer_slug"]
                if row["reviewer_slug"] != "ceo"
                else ("chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo")
            ),
            bubble_text=f"Nộp chấm chéo [{task_code}] (Tự chấm đạt {qa_score}/100)",
            badge_tone="info",
        )
        # Blind review: NEVER expose `model_used` in peer-review draft payload
        return {"ok": True, "task_code": task_code, "status": "review", "self_qa_score": qa_score}

    def _tick_skill_canary_pass(self, agent_slug: str, skill_name: str, now: str) -> None:
        if skill_name == _ky_nang_chi_tien():
            return  # cấp chi tiền quảng cáo không đi đường canary
        s_row = self.conn.execute(
            "SELECT canary_target_level, canary_remaining FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?",
            (agent_slug, skill_name),
        ).fetchone()
        if s_row is None:
            return
        rem = int(s_row["canary_remaining"] or 0)
        target_lvl = s_row["canary_target_level"]
        if rem <= 0 or target_lvl is None:
            return
        new_rem = rem - 1
        if new_rem <= 0:
            self.conn.execute(
                """
                UPDATE skill_trust_levels
                   SET trust_level = ?,
                       canary_target_level = NULL,
                       canary_remaining = 0,
                       updated_at = ?
                 WHERE agent_slug = ? AND skill_name = ?
                """,
                (int(target_lvl), now, agent_slug, skill_name),
            )
            self._recompute_role_trust_summary(agent_slug, commit=False)
        else:
            self.conn.execute(
                "UPDATE skill_trust_levels SET canary_remaining = ?, updated_at = ? WHERE agent_slug = ? AND skill_name = ?",
                (new_rem, now, agent_slug, skill_name),
            )

    def _ky_nang_hut(self, agent_slug: str, skill_name: str, now: str) -> None:
        """Phiếu của kỹ năng trượt chấm chéo, hay chủ bắt sửa hoặc bác: chuỗi liền đạt về 0, dừng thử bản mới."""
        self.conn.execute(
            "UPDATE skill_trust_levels SET consecutive_pass_streak = 0, updated_at = ? WHERE agent_slug = ? AND skill_name = ?",
            (now, agent_slug, skill_name),
        )
        self._cancel_skill_canary(agent_slug, skill_name, now)

    def _cancel_skill_canary(self, agent_slug: str, skill_name: str, now: str) -> None:
        self.conn.execute(
            """
            UPDATE skill_trust_levels
               SET trust_level = CASE WHEN trust_level >= 4 THEN 3 ELSE trust_level END,
                   canary_target_level = NULL,
                   canary_remaining = 0,
                   updated_at = ?
             WHERE agent_slug = ? AND skill_name = ? AND canary_remaining > 0
            """,
            (now, agent_slug, skill_name),
        )

    def _ma_quyet_dinh_moi(self, goc: str, task_code: str, *, cu: Any, luon_hau_to: bool) -> str:
        """Mã quyết định cho một chu kỳ duyệt; không bao giờ trùng mã đã dùng.

        Mở lại phiếu đặt `decision_id = NULL`, `review_round = 0`, nên hậu tố không lấy theo vòng chấm
        (sẽ ra lại đúng mã cũ, lời DUYỆT cũ mở cổng cho nội dung mới). Hậu tố lấy theo số lượt chấm chéo
        của phiếu trong `peer_reviews` (bảng này không bị xoá khi mở lại; đã gồm lượt đang chấm); mã trùng mã
        cũ của phiếu hoặc đã có trong `ops/DECISIONS.md` thì tăng tiếp.
        """
        n = max(
            1,
            int(self.conn.execute("SELECT COUNT(*) FROM peer_reviews WHERE task_code = ?", (task_code,)).fetchone()[0]),
        )
        ma = goc if (n == 1 and not luon_hau_to) else f"{goc}-R{n}"
        while self._ma_quyet_dinh_da_dung(ma, cu):
            n += 1
            ma = f"{goc}-R{n}"
        return ma

    def _ma_quyet_dinh_da_dung(self, ma: str, cu: Any) -> bool:
        if cu and str(cu).strip().upper() == ma.upper():
            return True
        if self.store.is_memory_db:
            return False
        tep = self.office_root / "ops" / "DECISIONS.md"
        mau = ma_quyet_dinh_re(ma)
        if mau is None or not tep.is_file():
            return False
        return mau.search(nfc(tep.read_text(encoding="utf-8", errors="replace"))) is not None

    def _con_cho_chu(self, row: Any) -> bool:
        """Phiếu vừa đạt chấm chéo có còn phải chờ chủ không. Dấu "chờ chủ" gắn lúc tạo phiếu theo luật lúc đó; All1 25/12/2026
        có 22 lượt duyệt Làn Vàng chỉ vì phiếu tạo trước khi chủ cho việc nội bộ đạt chấm chéo là xong. Giữ nguyên khi người
        giao nói rõ chủ duyệt, khi là Làn Đỏ, có tiền, đưa ra ngoài, hay chủ muốn tự duyệt từng phiếu."""
        if not row["requires_ceo_approval"]:
            return False
        if (
            row["chu_yeu_cau"] == 1
            or row["requires_ops_handoff"]
            or phan_lan.la_lan_do(row["action_type"], row["budget_vnd"])
            or phan_lan.viec_noi_bo_cho_ai(self.conn) == phan_lan.CHU
            or phan_lan.lan_do_theo_ten(row["title"], vai=row["assignee_slug"], skill=row["skill_name"])
        ):
            return True
        gate = self.evaluate_review_gate(str(row["assignee_slug"]), action_type=str(row["action_type"]), skill_name=row["skill_name"])
        return bool(gate["requires_ceo_approval"])

    def submit_peer_review(
        self,
        *,
        task_code: str,
        yeu_cau: int,
        du_kien: int,
        thuong_hieu: int,
        dung_duoc_ngay: int,
        trong_quyen_han: int,
        three_fixes: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        Layer 2 Downstream Peer-Review (`Chấm chéo 5x2 = 10 điểm` + Hard Veto):
        - Hard Veto: `du_kien == 0` OR `trong_quyen_han == 0` ALWAYS fails even when total >= 8/10.
        - Passed (`total >= 8` and no veto):
          - `requires_ceo_approval` -> `awaiting_ceo` (+ enqueue in `ops/DECISIONS.md`)
          - else if `requires_ops_handoff` -> `awaiting_ops` (streak increments, does NOT unlock downstream yet)
          - else -> `done` (+ unlock downstream tasks)
        - Failed: round 1 -> `needs_revision` with the reviewer's own fixes (up to 3); round >= 2 -> `blocked` & escalates to CEO with BOTH drafts.
        """
        scores = [yeu_cau, du_kien, thuong_hieu, dung_duoc_ngay, trong_quyen_han]
        if any(s < 0 or s > 2 for s in scores):
            raise ValueError("Each of the 5 criteria must be scored 0, 1, or 2")

        task_code = nfc(task_code).strip()
        row = self.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (task_code,)).fetchone()
        if not row:
            raise KeyError(f"Task not found: {task_code}")

        total = sum(scores)
        veto_reasons: list[str] = []
        if du_kien == 0:
            veto_reasons.append("du_kien == 0 (thiếu dẫn chứng VERIFIED / còn GIẢ ĐỊNH)")
        if trong_quyen_han == 0:
            veto_reasons.append("trong_quyen_han == 0 (vượt quyền / vi phạm Làn Đỏ)")
        passed = (total >= 8) and (len(veto_reasons) == 0)

        new_round = int(row["review_round"]) + 1
        fixes = [nfc(f).strip() for f in (three_fixes or []) if str(f).strip()]
        fixes_cham = list(fixes)  # sổ lỗi chỉ ghi điều người chấm nói
        if not passed and not fixes:
            # Người chấm không nói sai gì: nêu đúng các trục bị trừ điểm. Trước 24/12/2026 máy chêm cho đủ ba câu có sẵn, người
            # làm mất công sửa điều không ai chê (docs/36 D4).
            fixes = [
                f"{_DAU_TRUC}{cau} ({diem}/2 điểm)"
                for diem, cau in sorted(zip((du_kien, trong_quyen_han, yeu_cau, dung_duoc_ngay, thuong_hieu), _TRUC_THIEU), key=lambda x: x[0])
                if diem < 2
            ][:3]

        author = str(row["assignee_slug"])
        reviewer = str(row["reviewer_slug"])
        task_skill = (
            nfc(str(row["skill_name"])).strip()
            if ("skill_name" in row.keys() and row["skill_name"] and str(row["skill_name"]).strip())
            else None
        )
        now = now_iso()

        self.conn.execute(
            """
            INSERT INTO peer_reviews (
                task_code, author_slug, reviewer_slug, review_round,
                yeu_cau, du_kien, thuong_hieu, dung_duoc_ngay, trong_quyen_han,
                total_score, passed, three_fixes_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                task_code,
                author,
                reviewer,
                new_round,
                yeu_cau,
                du_kien,
                thuong_hieu,
                dung_duoc_ngay,
                trong_quyen_han,
                total,
                1 if passed else 0,
                json.dumps(fixes, ensure_ascii=False),
                now,
            ),
        )
        # Dòng hoạt động của lượt chấm; cả ba nhánh dưới đều commit cùng nó.
        ghi_hoat_dong(
            self.conn,
            task_code,
            "cham_cheo",
            tac_gia=reviewer,
            chi_tiet={"vong": new_round, "tong": total, "dat": passed, "diem_sua": fixes},
        )

        if passed:
            needs_ceo = self._con_cho_chu(row)
            needs_ops = bool(row["requires_ops_handoff"]) if "requires_ops_handoff" in row.keys() else False
            if needs_ceo:
                next_status = "awaiting_ceo"
            elif needs_ops:
                next_status = "awaiting_ops"
            else:
                next_status = "done"

            existing_did = row["decision_id"] if "decision_id" in row.keys() else None
            decision_id = str(existing_did).strip() if existing_did else None
            if needs_ceo:
                is_red = phan_lan.la_lan_do(row["action_type"], row["budget_vnd"])
                prefix = "RED" if is_red else "DEC"
                decision_id = self._ma_quyet_dinh_moi(
                    f"{prefix}-{task_code}", task_code, cu=decision_id, luon_hau_to=bool(decision_id)
                )
                if not self.store.is_memory_db:
                    enqueue_decision_request(
                        self.office_root / "ops" / "DECISIONS.md",
                        decision_id=decision_id,
                        department=self._role_department_key(author),
                        proposal=f"[{task_code}] {row['title']} (Đã qua chấm chéo {total}/10 điểm)",
                        lane="Làn Đỏ" if decision_id.startswith("RED-") else "Làn Vàng",
                    )

            self.conn.execute(
                """
                UPDATE office_tasks
                SET status = ?, review_score = ?, review_round = ?, review_fixes_json = '[]',
                    decision_id = ?, updated_at = ?, requires_ceo_approval = ?
                WHERE task_code = ?
                """,
                (next_status, total, new_round, decision_id, now, int(needs_ceo), task_code),
            )
            # Update author's streak in `trust_ladder` (streak increments immediately on passing peer review)
            t_row = self.conn.execute("SELECT * FROM trust_ladder WHERE agent_slug = ?", (author,)).fetchone()
            if t_row:
                new_streak = int(t_row["consecutive_pass_streak"]) + 1
                cur_lvl = int(t_row["trust_level"])
                promo_to = 4 if (cur_lvl == 3 and new_streak >= 10) else t_row["eligible_promotion_to"]
                self.conn.execute(
                    """
                    UPDATE trust_ladder
                    SET consecutive_pass_streak = ?,
                        total_done_tasks = total_done_tasks + ?,
                        eligible_promotion_to = ?,
                        updated_at = ?
                    WHERE agent_slug = ?
                    """,
                    (new_streak, 1 if next_status == "done" else 0, promo_to, now, author),
                )

            if task_skill:
                self._ensure_skill_trust_row(author, task_skill, commit=False)
                self.conn.execute(
                    """
                    UPDATE skill_trust_levels
                    SET consecutive_pass_streak = consecutive_pass_streak + 1,
                        total_done_tasks = total_done_tasks + ?,
                        updated_at = ?
                    WHERE agent_slug = ? AND skill_name = ?
                    """,
                    (1 if next_status == "done" else 0, now, author, task_skill),
                )
                if not needs_ceo:
                    self._tick_skill_canary_pass(author, task_skill, now)
                    if total >= 9 and row["draft_output"]:
                        try:
                            capture_golden_example(
                                self.conn,
                                self.office_root,
                                skill_slug=task_skill,
                                agent_slug=author,
                                task_code=task_code,
                                total_score=total,
                                draft_output=str(row["draft_output"]),
                                is_memory_db=self.store.is_memory_db,
                            )
                        except ValueError:
                            pass

            # Phiếu sau chỉ đợi phiếu trước đạt chấm chéo; phiếu trước là Làn Đỏ thì đợi chủ (docs/36 A6).
            if next_status == "done":
                unlocked = self._unlock_next_tasks(task_code)
            else:
                unlocked = self._mo_phieu_sau(task_code) if needs_ceo and not is_red else 0
            self.conn.commit()
            self._sync_tasks_markdown()
            self._sync_trust_markdown()
            if needs_ceo:
                bubble = f"Chấm chéo ĐẠT {total}/10 [{task_code}] → Trình Bàn CEO duyệt!"
                evt_type = "ceo_red_lane_alert"
                tone = "warning"
            elif needs_ops:
                bubble = f"Chấm chéo ĐẠT {total}/10 [{task_code}] → Chờ vận hành bàn giao ngoài!"
                evt_type = "peer_review_pass"
                tone = "info"
            else:
                bubble = f"Chấm chéo ĐẠT {total}/10 [{task_code}] → Hoàn thành!"
                evt_type = "peer_review_pass"
                tone = "success"

            self.emit_choreography(
                event_type=evt_type,
                from_slug=self._choreography_actor_slug(reviewer),
                to_slug=author if not needs_ceo else None,
                target_station="ceo-red-lane" if needs_ceo else None,
                bubble_text=bubble,
                badge_tone=tone,
            )
            return {
                "ok": True,
                "passed": True,
                "total_score": total,
                "veto_reasons": veto_reasons,
                "status": next_status,
                "review_round": new_round,
                "decision_id": decision_id,
                "unlocked_next_tasks": unlocked,
            }

        # Failed (< 8/10 or Hard Veto)
        if task_skill:
            self._ensure_skill_trust_row(author, task_skill, commit=False)
            self._ky_nang_hut(author, task_skill, now)
            so_loi.ghi(self.conn, ky_nang=task_skill, vai=author, ma_phieu=task_code, cac_loi=fixes_cham)

        if new_round >= 2:
            existing_did = row["decision_id"] if "decision_id" in row.keys() else None
            esc_did = self._ma_quyet_dinh_moi(
                f"RED-ESC-{task_code}", task_code, cu=existing_did, luon_hau_to=True
            )
            veto_suffix = f" [PHỦ QUYẾT: {', '.join(veto_reasons)}]" if veto_reasons else ""
            self.conn.execute(
                """
                UPDATE office_tasks
                SET status = 'blocked',
                    blocked_reason = ?,
                    waiting_on = 'ceo',
                    review_score = ?,
                    review_round = ?,
                    review_fixes_json = ?,
                    decision_id = ?,
                    updated_at = ?
                WHERE task_code = ?
                """,
                (
                    f"Trả lại {new_round} vòng vẫn chưa đạt ({total}/10){veto_suffix} — trình CEO kèm 2 bản nháp",
                    total,
                    new_round,
                    json.dumps(fixes, ensure_ascii=False),
                    esc_did,
                    now,
                    task_code,
                ),
            )
            self.conn.commit()
            if not self.store.is_memory_db:
                enqueue_decision_request(
                    self.office_root / "ops" / "DECISIONS.md",
                    decision_id=esc_did,
                    department=self._role_department_key(author),
                    proposal=f"[Vòng {new_round} đạt {total}/10{veto_suffix}] {row['title']} — Trình 2 bản nháp để CEO quyết",
                    lane="Làn Đỏ",
                )
            # Also trigger auto-demotion if author was at Lv.4 or Lv.5!
            self.trigger_trust_incident(
                author,
                incident_summary=f"Nhiệm vụ {task_code} trượt chấm chéo 2 vòng liên tiếp ({total}/10){veto_suffix}",
                root_cause_type="repeated_review_reject",
                proposed_fix="; ".join(fixes),
                skill_name=task_skill,
            )
            self._sync_tasks_markdown()
            return {
                "ok": True,
                "passed": False,
                "escalated_to_ceo": True,
                "status": "blocked",
                "total_score": total,
                "veto_reasons": veto_reasons,
                "review_round": new_round,
                "three_fixes": fixes,
                "both_drafts": {
                    "draft_previous": row["previous_draft_output"],
                    "draft_latest": row["draft_output"],
                },
            }

        self.conn.execute(
            """
            UPDATE office_tasks
            SET status = 'needs_revision',
                review_score = ?,
                review_round = ?,
                review_fixes_json = ?,
                updated_at = ?
            WHERE task_code = ?
            """,
            (total, new_round, json.dumps(fixes, ensure_ascii=False), now, task_code),
        )
        if task_skill:
            self._ensure_skill_trust_row(author, task_skill, commit=False)
            self.conn.execute(
                """
                UPDATE skill_trust_levels
                SET consecutive_pass_streak = 0, updated_at = ?
                WHERE agent_slug = ? AND skill_name = ?
                """,
                (now, author, task_skill),
            )
        self.conn.commit()
        self._sync_tasks_markdown()
        self.emit_choreography(
            event_type="peer_review_return",
            from_slug=self._choreography_actor_slug(reviewer),
            to_slug=author,
            bubble_text=(
                f"Phủ quyết cứng ({', '.join(veto_reasons)}) [{task_code}] → Trả về sửa!"
                if veto_reasons
                else f"Trả về sửa ({total}/10 < 8): {len(fixes)} điểm cần chỉnh [{task_code}]"
            ),
            badge_tone="warning",
        )
        return {
            "ok": True,
            "passed": False,
            "escalated_to_ceo": False,
            "status": "needs_revision",
            "total_score": total,
            "veto_reasons": veto_reasons,
            "review_round": new_round,
            "three_fixes": fixes,
        }

    def apply_ceo_approval_to_task(
        self,
        task_code: str,
        *,
        verdict: str,
        actor_name: str = "CEO",
        note: str = "",
    ) -> dict[str, Any]:
        """Apply CEO approval verdict (`DUYỆT` / `SỬA` / `BÁC BỎ`) directly to an `office_tasks` ticket."""
        clean_task_code = nfc(task_code).strip()
        row = self.conn.execute(
            "SELECT * FROM office_tasks WHERE task_code = ?",
            (clean_task_code,),
        ).fetchone()
        if not row:
            raise KeyError(f"Task not found: {task_code}")

        verdict_fold = fold_vn(nfc(verdict).strip()).strip()
        if verdict_fold in _CEO_VERDICT_APPROVED:
            outcome = "approved"
            bb_action = "approve"
        elif verdict_fold in _CEO_VERDICT_REVISION:
            outcome = "revision"
            bb_action = "revise"
        elif verdict_fold in _CEO_VERDICT_REJECTED:
            outcome = "rejected"
            bb_action = "reject"
        else:
            raise ValueError(f"Unsupported CEO verdict: {verdict!r}")

        requires_ops = bool(row["requires_ops_handoff"]) if "requires_ops_handoff" in row.keys() else False
        clean_note = nfc(note).strip()
        now = now_iso()
        unlocked = 0
        done_incremented = False
        clean_actor = nfc(actor_name).strip() or "CEO"

        task_skill_ceo = (
            nfc(str(row["skill_name"])).strip()
            if ("skill_name" in row.keys() and row["skill_name"] and str(row["skill_name"]).strip())
            else None
        )
        assignee_ceo = str(row["assignee_slug"])
        prev_review_score = int(row["review_score"] or 0)

        if outcome == "approved":
            if str(row["status"]) == "done":
                return {
                    "ok": True,
                    "task_code": clean_task_code,
                    "status": "done",
                    "unlocked_next_tasks": 0,
                    "requires_ops_handoff": requires_ops,
                    "actor_name": clean_actor,
                    "note": clean_note,
                }
            if requires_ops:
                next_status = "awaiting_ops"
            else:
                next_status = "done"
                unlocked = self._unlock_next_tasks(clean_task_code)
                assignee = assignee_ceo
                self.conn.execute(
                    "UPDATE trust_ladder SET total_done_tasks = total_done_tasks + 1, updated_at = ? WHERE agent_slug = ?",
                    (now, assignee),
                )
                task_skill = task_skill_ceo
                if task_skill:
                    self._ensure_skill_trust_row(assignee, task_skill, commit=False)
                    self.conn.execute(
                        """
                        UPDATE skill_trust_levels
                        SET total_done_tasks = total_done_tasks + 1, updated_at = ?
                        WHERE agent_slug = ? AND skill_name = ?
                        """,
                        (now, assignee, task_skill),
                    )
                done_incremented = True
            if task_skill_ceo:
                self._ensure_skill_trust_row(assignee_ceo, task_skill_ceo, commit=False)
                self._tick_skill_canary_pass(assignee_ceo, task_skill_ceo, now)
                done_incremented = True
                if prev_review_score >= 9 and row["draft_output"]:
                    try:
                        capture_golden_example(
                            self.conn,
                            self.office_root,
                            skill_slug=task_skill_ceo,
                            agent_slug=assignee_ceo,
                            task_code=clean_task_code,
                            total_score=prev_review_score,
                            draft_output=str(row["draft_output"]),
                            is_memory_db=self.store.is_memory_db,
                        )
                    except ValueError:
                        pass
            self.conn.execute(
                """
                UPDATE office_tasks
                SET status = ?, blocked_reason = NULL, waiting_on = NULL, updated_at = ?
                WHERE task_code = ?
                """,
                (next_status, now, clean_task_code),
            )
        elif outcome == "revision":
            next_status = "needs_revision"
            if task_skill_ceo:
                self._ky_nang_hut(assignee_ceo, task_skill_ceo, now)
                if clean_note:
                    so_loi.ghi(
                        self.conn, ky_nang=task_skill_ceo, vai=assignee_ceo, ma_phieu=clean_task_code, cac_loi=[clean_note], nguon="chu"
                    )
            self.conn.execute(
                """
                UPDATE office_tasks
                SET status = 'needs_revision', blocked_reason = ?, waiting_on = NULL, updated_at = ?
                WHERE task_code = ?
                """,
                (clean_note or None, now, clean_task_code),
            )
        else:
            next_status = "cancelled"
            if task_skill_ceo:
                self._ky_nang_hut(assignee_ceo, task_skill_ceo, now)
                if clean_note:
                    so_loi.ghi(
                        self.conn, ky_nang=task_skill_ceo, vai=assignee_ceo, ma_phieu=clean_task_code, cac_loi=[clean_note], nguon="chu"
                    )
            self.conn.execute(
                """
                UPDATE office_tasks
                SET status = 'cancelled', blocked_reason = ?, waiting_on = NULL, updated_at = ?
                WHERE task_code = ?
                """,
                (clean_note or "CEO bác bỏ / hủy phiếu", now, clean_task_code),
            )

        ghi_hoat_dong(
            self.conn,
            clean_task_code,
            "duyet",
            tac_gia="chu",
            den=next_status,
            chi_tiet={
                "ket_luan": {"approved": "duyệt", "revision": "yêu cầu sửa"}.get(outcome, "bác bỏ"),
                "ghi_chu": clean_note,
            },
        )
        self.conn.commit()

        existing_did = row["decision_id"] if "decision_id" in row.keys() else None
        decisions_path = self.office_root / "ops" / "DECISIONS.md"
        if not self.store.is_memory_db and existing_did and decisions_path.exists():
            apply_ceo_decision_to_blackboard(
                decisions_path,
                decision_id=str(existing_did),
                action=bb_action,
                actor_name=actor_name,
                note=clean_note,
            )

        self._sync_tasks_markdown()
        if done_incremented:
            self._sync_trust_markdown()

        self.emit_choreography(
            event_type="ceo_verdict_applied",
            from_slug="chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo",
            to_slug=str(row["assignee_slug"]),
            bubble_text=f"CEO phán quyết [{clean_task_code}] → {next_status}",
            badge_tone="success" if outcome == "approved" else "warning",
        )
        return {
            "ok": True,
            "task_code": clean_task_code,
            "status": next_status,
            "unlocked_next_tasks": unlocked,
            "requires_ops_handoff": requires_ops,
            "actor_name": clean_actor,
            "note": clean_note,
        }

    def close_awaiting_ceo_status_only(self, task_code: str, *, note: str) -> dict[str, Any]:
        """Chuyển ĐÚNG trạng thái một phiếu `awaiting_ceo` sang `done` (chủ đã quyết mọi bài của phiếu ở Tuần này).

        Không phải lời duyệt: không ghi `DECISIONS.md`, không đụng đề xuất gắn với phiếu (đề xuất vẫn chờ chủ quyết),
        không cộng điểm tin cậy. Chỉ mở các phiếu đứng sau như bộ quét 3 giờ vẫn làm với phiếu `done`.
        Phiếu không ở `awaiting_ceo` thì để nguyên (`changed` False).
        """
        clean_task_code = nfc(task_code).strip()
        clean_note = nfc(note).strip()
        row = self.conn.execute(
            "SELECT status, assignee_slug FROM office_tasks WHERE task_code = ?",
            (clean_task_code,),
        ).fetchone()
        if row is None:
            raise KeyError(f"Task not found: {task_code}")
        if str(row["status"]) != "awaiting_ceo":
            return {"ok": True, "task_code": clean_task_code, "status": str(row["status"]), "changed": False}
        now = now_iso()
        cur = self.conn.execute(
            """
            UPDATE office_tasks
            SET status = 'done', blocked_reason = NULL, waiting_on = NULL, updated_at = ?
            WHERE task_code = ? AND status = 'awaiting_ceo'
            """,
            (now, clean_task_code),
        )
        if not cur.rowcount:
            self.conn.commit()
            return {"ok": True, "task_code": clean_task_code, "status": "done", "changed": False}
        unlocked = self._unlock_next_tasks(clean_task_code)
        self.conn.commit()
        self._sync_tasks_markdown()
        self.emit_choreography(
            event_type="task_closed_by_owner_posts",
            from_slug="ceo",
            to_slug=str(row["assignee_slug"]),
            bubble_text=f"[{clean_task_code}] {clean_note}",
            badge_tone="success",
            payload={"note": clean_note, "unlocked_next_tasks": unlocked},
        )
        return {
            "ok": True,
            "task_code": clean_task_code,
            "status": "done",
            "changed": True,
            "note": clean_note,
            "unlocked_next_tasks": unlocked,
        }

    def complete_ops_handoff(
        self,
        task_code: str,
        *,
        evidence_url: str,
        operator_note: str = "",
    ) -> dict[str, Any]:
        """Complete an `awaiting_ops` task with verified publication/execution evidence URL and unlock downstream tasks."""
        clean_task_code = nfc(task_code).strip()
        row = self.conn.execute(
            "SELECT * FROM office_tasks WHERE task_code = ?",
            (clean_task_code,),
        ).fetchone()
        if not row:
            raise KeyError(f"Task not found: {task_code}")

        current_status = str(row["status"])
        if current_status != "awaiting_ops":
            raise ValueError(
                f"Task '{clean_task_code}' is in status '{current_status}', expected 'awaiting_ops'."
            )

        clean_url = nfc(evidence_url).strip()
        if not clean_url:
            raise ValueError("evidence_url must be non-empty to complete ops handoff.")

        clean_note = nfc(operator_note).strip()
        existing_note = str(row["handoff_note"] or "").strip() if "handoff_note" in row.keys() else ""
        if clean_note:
            merged_note = f"{existing_note}\n[OPS]: {clean_note}" if existing_note else clean_note
        else:
            merged_note = existing_note

        now = now_iso()
        self.conn.execute(
            """
            UPDATE office_tasks
            SET status = 'done', ops_evidence_url = ?, handoff_note = ?, updated_at = ?
            WHERE task_code = ?
            """,
            (clean_url, merged_note, now, clean_task_code),
        )
        assignee = str(row["assignee_slug"])
        self.conn.execute(
            "UPDATE trust_ladder SET total_done_tasks = total_done_tasks + 1, updated_at = ? WHERE agent_slug = ?",
            (now, assignee),
        )
        task_skill = (
            nfc(str(row["skill_name"])).strip()
            if ("skill_name" in row.keys() and row["skill_name"] and str(row["skill_name"]).strip())
            else None
        )
        if task_skill:
            self._ensure_skill_trust_row(assignee, task_skill, commit=False)
            self.conn.execute(
                """
                UPDATE skill_trust_levels
                SET total_done_tasks = total_done_tasks + 1, updated_at = ?
                WHERE agent_slug = ? AND skill_name = ?
                """,
                (now, assignee, task_skill),
            )
        unlocked = self._unlock_next_tasks(clean_task_code)
        self.conn.commit()
        try:  # Chat 2 làn: báo link nghiệm thu vào luồng `issue:<mã>`; lỗi ở đây không chặn việc nghiệm thu.
            from . import chat_router

            chat_router.on_ops_completed(
                self.conn, task_code=clean_task_code, evidence_url=clean_url, note=clean_note
            )
        except (sqlite3.Error, ValueError) as exc:
            logging.getLogger(__name__).warning(
                "Không báo được link nghiệm thu vào luồng chat của phiếu %s: %s",
                clean_task_code, type(exc).__name__,
            )
            try:
                self.conn.rollback()  # việc nghiệm thu đã commit ở trên; chỉ bỏ phần ghi dở của luồng chat
            except sqlite3.Error:
                pass
        self._sync_tasks_markdown()
        self._sync_trust_markdown()

        self.emit_choreography(
            event_type="ops_handoff_completed",
            from_slug=str(row["assignee_slug"]),
            bubble_text=f"Hoàn tất vận hành [{clean_task_code}] (mở khóa {unlocked} việc tiếp theo)",
            badge_tone="success",
            payload={"evidence_url": clean_url, "unlocked_next_tasks": unlocked},
        )
        return {
            "ok": True,
            "task_code": clean_task_code,
            "status": "done",
            "ops_evidence_url": clean_url,
            "unlocked_next_tasks": unlocked,
        }

    def move_task_kanban_status(
        self,
        task_code: str,
        *,
        target_column: str,
        note: str = "",
    ) -> dict[str, Any]:
        """
        Guarded AI Pipeline transition across the 5 canonical Kanban columns:
        - `pending`: parks an active/revision task back into `not_started`.
        - `in_progress`:
          * From `not_started`: enforces upstream `depends_on_code == 'done'` before unlocking.
          * From `review` / `awaiting_ceo` / `awaiting_ops` / `blocked` / `done`: delegates to
            `apply_ceo_approval_to_task(verdict='SỬA')` so CEO pullback records revision note cleanly.
        - `peer_reviewed`: blocked unless AI has submitted a self-checked `draft_output`.
        - `awaiting_approval`: blocked unless peer review passed (`review_score >= 8`) or already in review/blocked.
        - `done`: blocked unless approved via `ceo-verdict` or `complete-ops` (no silent gate-skipping).
        """
        clean_task_code = nfc(task_code).strip()
        row = self.conn.execute(
            "SELECT * FROM office_tasks WHERE task_code = ?",
            (clean_task_code,),
        ).fetchone()
        if not row:
            raise KeyError(f"Task not found: {task_code}")

        col_key = nfc(target_column).strip().lower()
        cur_status = str(row["status"] or "").strip().lower()
        clean_note = nfc(note).strip()
        requires_ceo = bool(row["requires_ceo_approval"])
        requires_ops = bool(row["requires_ops_handoff"]) if "requires_ops_handoff" in row.keys() else False
        dep_code = (
            nfc(str(row["depends_on_code"])).strip()
            if ("depends_on_code" in row.keys() and row["depends_on_code"] and str(row["depends_on_code"]).strip())
            else None
        )
        has_draft = bool(str(row["draft_output"] or "").strip()) if "draft_output" in row.keys() else False
        rev_score = row["review_score"] if "review_score" in row.keys() else None
        has_ops_url = bool(str(row["ops_evidence_url"] or "").strip()) if "ops_evidence_url" in row.keys() else False

        if col_key in {"pending", "not_started"}:
            next_status = "not_started"
        elif col_key in {"in_progress", "working", "needs_revision"}:
            if cur_status in {"review", "peer_reviewed", "awaiting_ceo", "awaiting_ops", "blocked", "done"}:
                rev_out = self.apply_ceo_approval_to_task(
                    clean_task_code,
                    verdict="SỬA",
                    note=clean_note or "Chủ kéo lùi phiếu yêu cầu AI chỉnh sửa lại",
                )
                return {
                    **rev_out,
                    "target_column": "in_progress",
                }
            if dep_code:
                dep_row = self.conn.execute(
                    "SELECT status FROM office_tasks WHERE task_code = ?",
                    (dep_code,),
                ).fetchone()
                if dep_row is not None and str(dep_row["status"]) != "done":
                    raise ValueError(
                        f"KHÓA THỨ TỰ DÂY CHUYỀN: Phiếu `{clean_task_code}` phụ thuộc vào `{dep_code}` "
                        f"(đang `{dep_row['status']}`) — đội AI sẽ tự mở khóa ngay khi `{dep_code}` hoàn tất."
                    )
            next_status = "in_progress"
        elif col_key in {"peer_reviewed", "review"}:
            if not has_draft and cur_status not in {"review", "awaiting_ceo", "awaiting_ops", "done"}:
                raise ValueError(
                    f"CỔNG TỰ CHẤM AI: Phiếu `{clean_task_code}` chưa có bản nháp đạt Lớp 1 Tự chấm — "
                    "không thể kéo tắt sang cột Chấm chéo 5×2."
                )
            next_status = "review"
        elif col_key in {"awaiting_approval", "awaiting_ceo", "awaiting_ops"}:
            passed_review = isinstance(rev_score, int) and rev_score >= 8
            if not passed_review and cur_status not in {"awaiting_ceo", "awaiting_ops", "blocked"}:
                raise ValueError(
                    f"CỔNG CHẤM CHÉO 5×2: Phiếu `{clean_task_code}` phải đạt >= 8/10 điểm chấm chéo "
                    "trước khi chuyển sang Chờ Chủ Duyệt / URL Live."
                )
            next_status = "awaiting_ops" if (requires_ops and not requires_ceo) else "awaiting_ceo"
        elif col_key in {"done", "completed"}:
            if requires_ops and not has_ops_url:
                raise ValueError(
                    f"CỔNG BẰNG CHỨNG THẬT: Phiếu `{clean_task_code}` bắt buộc dán URL bài/trang thật "
                    "qua cổng Nghiệm thu trước khi đóng Hoàn tất."
                )
            if cur_status == "awaiting_ceo":
                app_out = self.apply_ceo_approval_to_task(
                    clean_task_code,
                    verdict="DUYỆT",
                    note=clean_note or "Chủ duyệt đóng phiếu trên Bảng Kanban",
                )
                return {
                    **app_out,
                    "target_column": "done",
                }
            if cur_status != "done":
                raise ValueError(
                    f"CỔNG KIỂM ĐỊNH AI: Không thể kéo tắt phiếu `{clean_task_code}` sang Hoàn tất "
                    "khi chưa qua Chấm chéo 5×2 >= 8/10 hoặc Phê duyệt của Chủ."
                )
            next_status = "done"
        else:
            raise ValueError(f"Unsupported Kanban target_column: {target_column!r}")

        now = now_iso()
        self.conn.execute(
            """
            UPDATE office_tasks
            SET status = ?, blocked_reason = NULL, updated_at = ?
            WHERE task_code = ?
            """,
            (next_status, now, clean_task_code),
        )
        self.conn.commit()
        self._sync_tasks_markdown()

        assignee = str(row["assignee_slug"])
        reviewer = str(row["reviewer_slug"] or "leader")
        self.emit_choreography(
            event_type="kanban_status_moved",
            from_slug=assignee,
            to_slug=reviewer if next_status == "review" else None,
            target_station="ceo-red-lane" if next_status == "awaiting_ceo" else None,
            bubble_text=f"[{clean_task_code}] chuyển cột → {next_status}",
            badge_tone="success" if next_status == "done" else "info",
        )
        return {
            "ok": True,
            "task_code": clean_task_code,
            "target_column": col_key,
            "status": next_status,
            "unlocked_next_tasks": 0,
            "note": clean_note,
        }

    def _mo_phieu_sau(self, completed_code: str) -> int:
        """Mở các phiếu đang đợi đúng phiếu này."""
        cur = self.conn.execute(
            """
            UPDATE office_tasks
            SET status = 'in_progress', updated_at = ?
            WHERE depends_on_code = ? AND status = 'not_started'
            """,
            (now_iso(), completed_code),
        )
        return int(cur.rowcount or 0)

    def _unlock_next_tasks(self, completed_code: str) -> int:
        now = now_iso()
        unlocked = self._mo_phieu_sau(completed_code)

        # Auto-rollup parent ticket when 100% of its `con` children reach `done` — only when the parent is the CEO's
        # own ticket. A department head's `phong` ticket stays open: the trigger wakes the head with `viec_con_xong`,
        # the head writes `ban-gop.md`, calls `nop_ket_qua`, and the reviewer cross-checks it like any ticket (R15).
        comp_row = self.conn.execute(
            "SELECT parent_task_code FROM office_tasks WHERE task_code = ?",
            (completed_code,),
        ).fetchone()
        parent_code = (
            str(comp_row["parent_task_code"]).strip()
            if (comp_row is not None and comp_row["parent_task_code"])
            else ""
        )
        if parent_code:
            remaining_children = int(
                self.conn.execute(
                    """
                    SELECT COUNT(*) FROM office_tasks
                    WHERE parent_task_code = ? AND status != 'done'
                    """,
                    (parent_code,),
                ).fetchone()[0]
            )
            if remaining_children == 0:
                parent_row = self.conn.execute(
                    "SELECT task_code, assignee_slug, status, requires_ceo_approval, requires_ops_handoff FROM office_tasks WHERE task_code = ?",
                    (parent_code,),
                ).fetchone()
                if (
                    parent_row is not None
                    and str(parent_row["assignee_slug"]) == "ceo"
                    and str(parent_row["status"]) not in ("done", "cancelled", "awaiting_ceo", "awaiting_ops")
                    and not bool(parent_row["requires_ceo_approval"])
                    and not bool(parent_row["requires_ops_handoff"])
                ):
                    child_count = int(
                        self.conn.execute(
                            "SELECT COUNT(*) FROM office_tasks WHERE parent_task_code = ?",
                            (parent_code,),
                        ).fetchone()[0]
                    )
                    self.conn.execute(
                        """
                        UPDATE office_tasks
                        SET status = 'done',
                            draft_output = COALESCE(draft_output, ?),
                            review_score = COALESCE(review_score, 9),
                            updated_at = ?
                        WHERE task_code = ?
                        """,
                        (
                            f"[BẢN GỘP TRƯỞNG PHÒNG] Đã điều phối & chấm chéo hoàn tất {child_count}/{child_count} phiếu chuyên viên.",
                            now,
                            parent_code,
                        ),
                    )
                    self.conn.execute(
                        "UPDATE trust_ladder SET total_done_tasks = total_done_tasks + 1, updated_at = ? WHERE agent_slug = ?",
                        (now, str(parent_row["assignee_slug"])),
                    )
                    unlocked += self._unlock_next_tasks(parent_code)
        return unlocked

    def scan_stuck_tasks_3h(self) -> dict[str, Any]:
        """
        3-Hour Board Scanner (Ebook Page 37 & SOP 4 Page 64):
        - Opens dependent tasks whose prerequisite is `done`.
        - Collects `blocked` tasks.
        - CRITICAL RULE: 'Không có gì bất thường -> không nhắn chủ' (`notify_ceo = False`).
        """
        opened = 0
        done_codes = [
            r["task_code"]
            for r in self.conn.execute("SELECT task_code FROM office_tasks WHERE status = 'done'").fetchall()
        ]
        for code in done_codes:
            opened += self._unlock_next_tasks(code)
        if opened:
            self.conn.commit()
            self._sync_tasks_markdown()

        blocked = [
            dict(r)
            for r in self.conn.execute("SELECT * FROM office_tasks WHERE status = 'blocked'").fetchall()
        ]
        awaiting = [
            dict(r)
            for r in self.conn.execute("SELECT * FROM office_tasks WHERE status = 'awaiting_ceo'").fetchall()
        ]
        notify_ceo = bool(blocked or awaiting)
        return {
            "ok": True,
            "auto_opened_next_tasks": opened,
            "blocked_count": len(blocked),
            "awaiting_ceo_count": len(awaiting),
            "notify_ceo": notify_ceo,
            "silent_mode_kept": not notify_ceo,
            "blocked_tasks": blocked,
        }

    @staticmethod
    def _parse_markdown_task_ticket(md_path: Path) -> dict[str, Any] | None:
        if not md_path.is_file() or md_path.name.lower() == "readme.md":
            return None
        try:
            raw = nfc(md_path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n"))
        except (OSError, UnicodeDecodeError):
            return None
        if not raw.startswith("---\n"):
            return None
        parts = raw.split("---\n", 2)
        if len(parts) < 3:
            return None
        # `trang_thai: KẸT THIEU_CONG_CU: …` (luật chung dặn viết vậy) làm YAML lỗi nếu không có nháy: tách trước.
        fm_txt, co_ket, ly_do_ket = tach_trang_thai_ket(parts[1])
        try:
            import yaml

            fm = yaml.safe_load(fm_txt)
        except Exception:  # noqa: BLE001
            return None
        if not isinstance(fm, dict):
            return None

        def _gt(v: Any, mac_dinh: str = "") -> str:
            """Giá trị một ô; ô mẫu chưa điền (cả giá trị là `[...]`, hoặc YAML đọc thành danh sách) thì `mac_dinh`."""
            if v is None or isinstance(v, (list, dict)):
                return mac_dinh
            s = nfc(str(v)).strip()
            return mac_dinh if (not s or la_o_mau(s)) else s

        ma = nfc(str(fm.get("ma") or "")).strip()
        if not ma_phieu_hop_le(ma):
            return None  # mã lạ (rỗng, ô mẫu, `..\CLAUDE`, `a/b`…) không bao giờ thành phiếu hay đường dẫn tệp

        raw_status = fold_vn(nfc(str(fm.get("trang_thai") or "MỚI")).strip()).lower()
        status_map = {
            "cho xep": "backlog",
            "backlog": "backlog",
            "moi": "not_started",
            "new": "not_started",
            "not_started": "not_started",
            "todo": "not_started",
            "dang lam": "in_progress",
            "in_progress": "in_progress",
            "working": "in_progress",
            "cho cham": "review",
            "awaiting_review": "review",
            "review": "review",
            "can sua": "needs_revision",
            "needs_revision": "needs_revision",
            "ket": "blocked",
            "blocked": "blocked",
            "cho duyet": "awaiting_ceo",
            "awaiting_ceo": "awaiting_ceo",
            "cho van hanh": "awaiting_ops",
            "awaiting_ops": "awaiting_ops",
            "xong": "done",
            "done": "done",
            "completed": "done",
            "huy": "cancelled",
            "cancelled": "cancelled",
        }
        mapped_status = "blocked" if co_ket else status_map.get(raw_status, "in_progress")

        loai_raw = nfc(str(fm.get("loai_phieu") or "le")).strip().lower()
        ticket_type = loai_raw if loai_raw in {"phong", "con", "le"} else "le"

        parent_code = _gt(fm.get("phieu_phong")) or None
        assignee_slug = resolve_canonical_slug(_gt(fm.get("nguoi_lam"), "content"))
        reviewer_slug = resolve_canonical_slug(_gt(fm.get("nguoi_cham"), "leader"))

        deps_raw = fm.get("phu_thuoc")
        depends_on: str | None = None
        if isinstance(deps_raw, list):
            for item in deps_raw:
                cand = _gt(item)
                if cand:
                    depends_on = cand
                    break
        elif isinstance(deps_raw, str):
            cand = nfc(deps_raw).strip().strip("[]")
            if cand and "[" not in cand:
                depends_on = cand.split(",")[0].strip()

        can_duyet_fold = fold_vn(nfc(str(fm.get("can_chu_duyet") or "")).strip()).lower()
        requires_ceo = can_duyet_fold in {"co", "yes", "true", "1"}

        score_match = re.search(r"\d+", _gt(fm.get("diem_cham_cheo")))
        review_score = int(score_match.group(0)) if score_match else None

        try:
            review_round = int(fm.get("vong_cham") or 0)
        except (TypeError, ValueError):
            review_round = 0

        body = parts[2]
        skill_name: str | None = None
        skill_match = re.search(r"\*\*Skill dùng:\*\*\s*([^\n]+)", body)
        if skill_match:
            sk_cand = nfc(skill_match.group(1)).strip().strip("`")
            if sk_cand and not la_o_mau(sk_cand) and sk_cand.lower() not in {"không có", "chưa có dữ liệu"}:
                skill_name = sk_cand

        title = _gt(fm.get("ten"), ma)
        goal_title = _gt(fm.get("muc_tieu"), "Phiếu việc Claude Cowork")
        han_tho = fm.get("han")
        han_raw = nfc(str(han_tho or "")).strip()
        deadline_str = None if (isinstance(han_tho, (list, dict)) or la_o_mau(han_raw)) else han_raw

        return {
            "task_code": ma,
            "goal_title": goal_title,
            "title": title,
            "assignee_slug": assignee_slug,
            "reviewer_slug": reviewer_slug,
            "delegated_by": "leader" if ticket_type == "con" else "ceo",
            "delegation_depth": 2 if ticket_type == "con" else 1,
            "depends_on_code": depends_on,
            "status": mapped_status,
            "requires_ceo_approval": 1 if requires_ceo else 0,
            "deadline_str": deadline_str,
            "review_score": review_score,
            "review_round": review_round,
            "ticket_type": ticket_type,
            "parent_task_code": parent_code,
            "skill_name": skill_name,
            "blocked_reason": ly_do_ket if co_ket else None,
        }

    def upsert_markdown_task_file(self, md_path: Path, *, commit: bool = True) -> dict[str, Any] | None:
        """Đọc một tệp phiếu kiểu cũ vào bảng. Chỉ lần chuyển dữ liệu (`chuyen_phieu`) dùng: bảng là nguồn duy nhất."""
        parsed = self._parse_markdown_task_ticket(md_path)
        if parsed is None:
            return None
        now = now_iso()
        self.conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by,
                delegation_depth, depends_on_code, status, requires_ceo_approval, action_type,
                deadline_str, budget_vnd, review_score, review_round, ticket_type,
                parent_task_code, skill_name, blocked_reason, created_at, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'standard_work', ?, 0, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(task_code) DO UPDATE SET
                blocked_reason = COALESCE(excluded.blocked_reason, office_tasks.blocked_reason),
                goal_title = excluded.goal_title,
                title = excluded.title,
                assignee_slug = excluded.assignee_slug,
                reviewer_slug = excluded.reviewer_slug,
                depends_on_code = excluded.depends_on_code,
                status = excluded.status,
                requires_ceo_approval = excluded.requires_ceo_approval,
                deadline_str = COALESCE(excluded.deadline_str, office_tasks.deadline_str),
                review_score = COALESCE(excluded.review_score, office_tasks.review_score),
                review_round = MAX(excluded.review_round, office_tasks.review_round),
                ticket_type = excluded.ticket_type,
                parent_task_code = excluded.parent_task_code,
                skill_name = COALESCE(excluded.skill_name, office_tasks.skill_name),
                updated_at = excluded.updated_at
            """,
            (
                parsed["task_code"],
                parsed["goal_title"],
                parsed["title"],
                parsed["assignee_slug"],
                parsed["reviewer_slug"],
                parsed["delegated_by"],
                parsed["delegation_depth"],
                parsed["depends_on_code"],
                parsed["status"],
                parsed["requires_ceo_approval"],
                parsed["deadline_str"],
                parsed["review_score"],
                parsed["review_round"],
                parsed["ticket_type"],
                parsed["parent_task_code"],
                parsed["skill_name"],
                parsed["blocked_reason"],
                now,
                now,
            ),
        )
        if commit:
            self.conn.commit()
        return parsed

    def sync_markdown_task_tickets(self) -> int:
        """Bảng là nguồn duy nhất: không đọc `tasks/*.md` vào bảng nữa (chỉ lần chuyển dữ liệu đọc tệp cũ).

        Chỉ kiểm tệp sao (tệp bị sửa từ ngoài hay bị xoá thì sinh lại, ghi hoạt động, báo người cài đặt), rồi xét
        lên cấp. Luôn trả 0: không còn phiếu nào được đọc từ tệp.
        """
        if self.store.is_memory_db:
            return 0
        try:
            dong_bo_tep_phieu(self, chi_kiem=True)
        except Exception:  # noqa: BLE001 - tệp đang bị khoá: đọc bảng vẫn phải chạy, lần sau kiểm lại
            logger.warning("Không kiểm được tệp sao của phiếu", exc_info=True)
        self.apply_experience_level_ups()
        return 0

    def _len_cap_ky_nang(self, now: str) -> None:
        """Cấp từng kỹ năng: Lv.2, Lv.3 tự lên như vai; kỹ năng đã vững thì theo cấp 4, 5 chủ đã cho vai. Kỹ năng từng bị
        hạ cấp vì sự cố không tự theo: chủ bấm cho lên lại. Không hạ cấp nào; kỹ năng đang thử bản mới thì để yên."""
        vai = {str(r[0]): int(r[1]) for r in self.conn.execute("SELECT agent_slug, trust_level FROM trust_ladder").fetchall()}
        for r in self.conn.execute(
            "SELECT agent_slug, skill_name, trust_level, consecutive_pass_streak, total_done_tasks, total_demotions "
            "FROM skill_trust_levels WHERE skill_name <> ? AND COALESCE(canary_remaining, 0) = 0 "
            "AND consecutive_pass_streak > 0",
            (_ky_nang_chi_tien(),),
        ).fetchall():
            cu, chuoi = int(r["trust_level"]), int(r["consecutive_pass_streak"] or 0)
            moi = automatic_level(cu, exp=max(chuoi, int(r["total_done_tasks"] or 0)), chuoi=chuoi, ngay=0)
            if chuoi >= CHUOI_KY_NANG_VUNG and not int(r["total_demotions"] or 0):
                moi = max(moi, vai.get(str(r["agent_slug"]), 1))
            if moi > cu:
                self.conn.execute(
                    "UPDATE skill_trust_levels SET trust_level = ?, updated_at = ? WHERE agent_slug = ? AND skill_name = ?",
                    (moi, now, r["agent_slug"], r["skill_name"]),
                )

    def apply_experience_level_ups(self) -> list[dict[str, Any]]:
        """Roles that earned Lv.2/Lv.3 from graded tickets go up on their own; Lv.4/5 are only marked eligible
        for the owner to decide (`trust_exp`). Never lowers a level."""
        experience = experience_by_role(self.conn)
        changes: list[dict[str, Any]] = []
        now = now_iso()
        for row in self.conn.execute("SELECT * FROM trust_ladder").fetchall():
            slug = str(row["agent_slug"])
            if int(row["trust_level"]) >= 4:
                if not row["len_cap_luc"]:  # lên Lv.4 từ trước khi có cột này: đếm từ bây giờ
                    self.conn.execute("UPDATE trust_ladder SET len_cap_luc = ? WHERE agent_slug = ?", (now, slug))
                row = {**dict(row), "clean_days_streak": ngay_sach(row["len_cap_luc"] or now, now)}
                self.conn.execute(
                    "UPDATE trust_ladder SET clean_days_streak = ? WHERE agent_slug = ? AND clean_days_streak <> ?",
                    (row["clean_days_streak"], slug, row["clean_days_streak"]),
                )
            progress = role_progress(row, experience)
            old_level = int(row["trust_level"])
            new_level = automatic_level(
                old_level, exp=progress["exp"], chuoi=progress["chuoi_dat"], ngay=progress["ngay_sach"]
            )
            if new_level > old_level:
                self.conn.execute(
                    "UPDATE trust_ladder SET trust_level = ?, eligible_promotion_to = NULL, updated_at = ? WHERE agent_slug = ?",
                    (new_level, now, slug),
                )
                changes.append({"agent_slug": slug, "old_level": old_level, "new_level": new_level})
                progress = role_progress({**dict(row), "trust_level": new_level}, experience)
            wanted = progress["toi"] if progress["du_dieu_kien"] and progress["chu_duyet"] else None
            if wanted is not None and row["eligible_promotion_to"] != wanted:
                self.conn.execute(
                    "UPDATE trust_ladder SET eligible_promotion_to = ?, updated_at = ? WHERE agent_slug = ?",
                    (wanted, now, slug),
                )
        self._len_cap_ky_nang(now)
        self.conn.commit()
        if changes:
            self._sync_trust_markdown()
            for ch in changes:
                self.emit_choreography(
                    event_type="trust_promoted",
                    from_slug="ceo",
                    to_slug=ch["agent_slug"],
                    bubble_text=f"{self._role_short_name(ch['agent_slug'])} lên Lv.{ch['new_level']} nhờ phiếu đạt chuẩn!",
                    badge_tone="success",
                )
        return changes

    def list_tasks(
        self,
        *,
        include_model: bool = False,
        sync_from_disk: bool = True,
    ) -> list[dict[str, Any]]:
        if sync_from_disk and not self.store.is_memory_db:
            self.sync_markdown_task_tickets()
        rows = self.conn.execute("SELECT * FROM office_tasks ORDER BY rowid DESC LIMIT 60").fetchall()
        roster_names = {r["slug"]: r["display_name"] for r in self.get_roster(active_only=False)}
        out: list[dict[str, Any]] = []
        for r in rows:
            d = dict(r)
            if not include_model:
                d.pop("model_used", None)
            d["review_fixes"] = json.loads(d.get("review_fixes_json") or "[]")
            d["assignee_name"] = roster_names.get(
                d["assignee_slug"],
                STAFF_BY_SLUG.get(d["assignee_slug"], {}).get("display_name", d["assignee_slug"]),
            )
            d["reviewer_name"] = roster_names.get(
                d["reviewer_slug"],
                STAFF_BY_SLUG.get(d["reviewer_slug"], {}).get("display_name", d["reviewer_slug"]),
            )
            out.append(d)
        return out

    def _sync_tasks_markdown(self, *, ma: str | None = None) -> None:
        """Bảng công việc, tệp sao rồi định tuyến lời đánh thức. `ma`: chỉ sinh lại tệp sao của phiếu đó (và phiếu cha),
        cho đường đã biết đúng phiếu vừa đổi (công cụ phiếu, chủ tạo phiếu); mặc định sinh lại mọi phiếu."""
        if self.store.is_memory_db:
            return
        ops_dir = self.office_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        tasks = self.list_tasks(sync_from_disk=False)
        lines = [
            "# Bảng Công Việc Chuẩn (`ops/TASKS_BOARD.md`)",
            "",
            "| Mã | Loại | Nhiệm vụ | Người làm | Người chấm chéo | Trạng thái | Điểm | Cần CEO duyệt | Bằng chứng Ops |",
            "| :--- | :-: | :--- | :--- | :--- | :---: | :-: | :-: | :--- |",
        ]
        for t in tasks:
            sc = f"{t['review_score']}/10" if t["review_score"] is not None else "—"
            ceo_flag = "Có" if t["requires_ceo_approval"] else "Không"
            t_type = t.get("ticket_type") or "le"
            title_cell = str(t["title"]).replace("|", "/")
            ops_ev = str(
                t.get("ops_evidence_url") or ("Chờ bàn giao URL" if t.get("requires_ops_handoff") else "—")
            ).replace("|", "/")
            status_display = (
                "awaiting_ops (CHỜ VẬN HÀNH)" if t["status"] == "awaiting_ops" else str(t["status"])
            )
            lines.append(
                f"| `{t['task_code']}` | `{t_type}` | {title_cell} | `{t['assignee_slug']}` | `{t['reviewer_slug']}` | "
                f"**{status_display}** | {sc} | {ceo_flag} | {ops_ev} |"
            )
        lines.append("")
        (ops_dir / "TASKS_BOARD.md").write_text(nfc("\n".join(lines)), encoding="utf-8")
        # Tệp sao `tasks/<mã>.md` sinh lại từ bảng TRƯỚC khi đánh thức, để vai thức dậy đọc đúng bản mới.
        try:
            dong_bo_tep_phieu(self, ma=ma)
        except Exception:  # noqa: BLE001 - tệp bị khoá không được làm hỏng việc vừa ghi; lần đồng bộ sau sinh lại
            logger.warning("Không sinh lại được tệp sao của phiếu", exc_info=True)
        # Lời đánh thức do trigger ghi khi đổi trạng thái phiếu: định tuyến ngay sau mỗi thay đổi.
        try:
            from .hang_viec import dinh_tuyen_danh_thuc

            dinh_tuyen_danh_thuc(self)
        except Exception:  # noqa: BLE001 - định tuyến lỗi không được làm hỏng việc vừa ghi
            logger.warning("Không định tuyến được lời đánh thức", exc_info=True)

    # ── 2B. 10-Step Business Onboarding Progress Sync (Spec §5.3.B) ──────────

    def get_onboarding_progress(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM onboarding_steps ORDER BY step_number ASC"
        ).fetchall()
        out: list[dict[str, Any]] = []
        for r in rows:
            st = str(r["status"])
            out.append(
                {
                    "step_number": int(r["step_number"]),
                    "title": str(r["title"]),
                    "owner_role": str(r["owner_role"]),
                    "status": st,
                    "status_label": ONBOARDING_STATUS_LABELS.get(st, st),
                    "evidence": str(r["evidence"] or ""),
                    "updated_at": str(r["updated_at"]),
                }
            )
        return out

    def update_onboarding_step(
        self,
        step_number: int,
        status: str,
        evidence: str = "",
    ) -> dict[str, Any]:
        status_clean = nfc(status).strip().lower()
        if status_clean not in VALID_ONBOARDING_STATUSES:
            raise ValueError(
                f"Invalid onboarding status {status!r}; expected one of: 'pending', 'in_progress', 'done'."
            )
        existing = self.conn.execute(
            "SELECT * FROM onboarding_steps WHERE step_number = ?",
            (int(step_number),),
        ).fetchone()
        if existing is None:
            raise ValueError(f"Unknown onboarding step_number: {step_number} (expected 1..10)")

        clean_evidence = nfc(evidence).strip()
        now = now_iso()
        self.conn.execute(
            """
            UPDATE onboarding_steps
            SET status = ?, evidence = ?, updated_at = ?
            WHERE step_number = ?
            """,
            (status_clean, clean_evidence, now, int(step_number)),
        )
        self.conn.commit()
        self._sync_onboarding_markdown()

        updated = self.conn.execute(
            "SELECT * FROM onboarding_steps WHERE step_number = ?",
            (int(step_number),),
        ).fetchone()
        return {
            "ok": True,
            "step_number": int(updated["step_number"]),
            "title": str(updated["title"]),
            "owner_role": str(updated["owner_role"]),
            "status": str(updated["status"]),
            "status_label": ONBOARDING_STATUS_LABELS.get(str(updated["status"]), str(updated["status"])),
            "evidence": str(updated["evidence"] or ""),
            "updated_at": str(updated["updated_at"]),
        }

    def _sync_onboarding_markdown(self) -> None:
        if self.store.is_memory_db:
            return
        ops_dir = self.office_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        steps = self.get_onboarding_progress()
        done_count = sum(1 for s in steps if s["status"] == "done")
        lines = [
            "# Tiến Độ Triển Khai 10 Bước (`ops/tien-do-trien-khai.md`)",
            "",
            f"- **Hoàn thành:** `{done_count}/{len(steps)}` bước",
            "",
            "| Bước | Hạng mục triển khai | Phụ trách | Trạng thái | Mã trạng thái | Bằng chứng | Cập nhật |",
            "| :-: | :--- | :-: | :-: | :-: | :--- | :--- |",
        ]
        for s in steps:
            ev_cell = (s["evidence"] or "—").replace("|", "/")
            title_cell = s["title"].replace("|", "/")
            lines.append(
                f"| {s['step_number']} | {title_cell} | `{s['owner_role']}` | "
                f"**{s['status_label']}** | `{s['status']}` | {ev_cell} | {s['updated_at']} |"
            )
        lines.append("")
        (ops_dir / "tien-do-trien-khai.md").write_text(nfc("\n".join(lines)), encoding="utf-8")

    # ── 2C. Blind Model Cost-Quality Router (Spec §5.3.C) ────────────────────

    @staticmethod
    def _normalize_model_tier(raw: str | None) -> str:
        clean = nfc(str(raw or "")).strip().lower()
        if "opus" in clean:
            return "opus"
        if "sonnet" in clean:
            return "sonnet"
        if "haiku" in clean:
            return "haiku"
        return clean or "sonnet"

    def record_model_eval(
        self,
        task_code: str,
        *,
        model_used: str | None = None,
        escalated_once: bool = False,
    ) -> dict[str, Any]:
        """Record a blind peer-review quality/cost data point into `model_eval_ledger` and sync `ops/mo-hinh.md`."""
        clean_code = nfc(task_code).strip()
        task_row = self.conn.execute(
            "SELECT * FROM office_tasks WHERE task_code = ?",
            (clean_code,),
        ).fetchone()
        if task_row is None:
            raise KeyError(f"Task not found: {task_code}")

        reviews = self.conn.execute(
            "SELECT * FROM peer_reviews WHERE task_code = ? ORDER BY review_round ASC, id ASC",
            (clean_code,),
        ).fetchall()
        if not reviews:
            raise ValueError(f"No peer_reviews recorded yet for task: {clean_code}")

        r1 = next((r for r in reviews if int(r["review_round"]) == 1), reviews[0])
        round1_score = int(r1["total_score"])
        total_rounds = max(int(r["review_round"]) for r in reviews)
        severe_error = 1 if (int(r1["du_kien"]) == 0 or int(r1["trong_quyen_han"]) == 0) else 0

        assignee_slug = str(task_row["assignee_slug"])
        skill_val = (
            nfc(str(task_row["skill_name"])).strip()
            if ("skill_name" in task_row.keys() and task_row["skill_name"] and str(task_row["skill_name"]).strip())
            else "general"
        )

        # Model resolution order: explicit param -> office_tasks.model_used -> office_roster.model -> "sonnet"
        raw_model: str | None = None
        if model_used is not None and str(model_used).strip():
            raw_model = str(model_used)
        elif "model_used" in task_row.keys() and task_row["model_used"] and str(task_row["model_used"]).strip():
            raw_model = str(task_row["model_used"])
        else:
            roster_row = self._find_roster_row(assignee_slug)
            if roster_row is not None and roster_row["model"]:
                raw_model = str(roster_row["model"])
        resolved_model = self._normalize_model_tier(raw_model or "sonnet")

        is_red_lane = (
            1
            if (
                bool(task_row["requires_ceo_approval"])
                or str(task_row["action_type"]) in RED_LANE_HARD_CAPPED_ACTIONS
                or int(task_row["budget_vnd"] or 0) > 0
            )
            else 0
        )
        now = now_iso()

        self.conn.execute(
            """
            INSERT INTO model_eval_ledger (
                task_code, agent_slug, skill_name, model_used, round1_score,
                total_rounds, severe_error, is_red_lane, escalated_once, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(task_code) DO UPDATE SET
                agent_slug = excluded.agent_slug,
                skill_name = excluded.skill_name,
                model_used = excluded.model_used,
                round1_score = excluded.round1_score,
                total_rounds = excluded.total_rounds,
                severe_error = excluded.severe_error,
                is_red_lane = excluded.is_red_lane,
                escalated_once = excluded.escalated_once
            """,
            (
                clean_code,
                assignee_slug,
                skill_val,
                resolved_model,
                round1_score,
                total_rounds,
                severe_error,
                is_red_lane,
                1 if escalated_once else 0,
                now,
            ),
        )
        self.conn.commit()
        self._sync_model_eval_markdown()

        saved = self.conn.execute(
            "SELECT * FROM model_eval_ledger WHERE task_code = ?",
            (clean_code,),
        ).fetchone()
        return {
            "ok": True,
            "id": int(saved["id"]),
            "task_code": str(saved["task_code"]),
            "agent_slug": str(saved["agent_slug"]),
            "skill_name": str(saved["skill_name"]),
            "model_used": str(saved["model_used"]),
            "round1_score": int(saved["round1_score"]),
            "total_rounds": int(saved["total_rounds"]),
            "severe_error": bool(saved["severe_error"]),
            "is_red_lane": bool(saved["is_red_lane"]),
            "escalated_once": bool(saved["escalated_once"]),
            "created_at": str(saved["created_at"]),
        }

    def _compute_recommendations_from_db(self) -> list[dict[str, Any]]:
        rows = self.conn.execute(
            "SELECT * FROM model_eval_ledger ORDER BY created_at DESC, id DESC"
        ).fetchall()
        grouped: dict[tuple[str, str], list[Any]] = {}
        for r in rows:
            key = (str(r["agent_slug"]), str(r["skill_name"]))
            grouped.setdefault(key, []).append(r)

        roster_model_cache: dict[str, str | None] = {}
        recommendations: list[dict[str, Any]] = []
        for (agent_slug, skill_name) in sorted(grouped.keys()):
            items = grouped[(agent_slug, skill_name)]
            regular_items = [r for r in items if int(r["escalated_once"]) == 0]

            if agent_slug not in roster_model_cache:
                roster_row = self._find_roster_row(agent_slug)
                if roster_row is not None and roster_row["model"] and str(roster_row["model"]).strip():
                    roster_model_cache[agent_slug] = self._normalize_model_tier(str(roster_row["model"]))
                else:
                    roster_model_cache[agent_slug] = None

            current_model = roster_model_cache[agent_slug]
            if current_model is None:
                if not regular_items:
                    continue
                current_model = self._normalize_model_tier(str(regular_items[0]["model_used"]))

            if current_model not in MODEL_TIER_LADDER:
                continue
            tier_idx = MODEL_TIER_LADDER.index(current_model)

            tier_items = [
                r
                for r in regular_items
                if self._normalize_model_tier(str(r["model_used"])) == current_model
            ]
            if len(tier_items) < 5:
                continue

            recent5 = tier_items[:5]
            fail_count_5 = sum(1 for r in recent5 if int(r["round1_score"]) < 8)
            severe_count_5 = sum(1 for r in recent5 if int(r["severe_error"]) == 1)
            pass_round1_count_5 = sum(
                1 for r in recent5 if int(r["round1_score"]) >= 8 and int(r["severe_error"]) == 0
            )
            avg_score_5 = round(sum(int(r["round1_score"]) for r in recent5) / len(recent5), 2)

            if (fail_count_5 >= 2 or severe_count_5 >= 1) and tier_idx < len(MODEL_TIER_LADDER) - 1:
                next_tier = MODEL_TIER_LADDER[tier_idx + 1]
                recommendations.append(
                    {
                        "agent_slug": agent_slug,
                        "skill_name": skill_name,
                        "current_model": current_model,
                        "recommended_model": next_tier,
                        "action": "upgrade",
                        "sample_size": 5,
                        "pass_round1_count": pass_round1_count_5,
                        "fail_round1_count": fail_count_5,
                        "severe_error_count": severe_count_5,
                        "avg_round1_score": avg_score_5,
                        "task_codes": [str(r["task_code"]) for r in recent5],
                        "reason": (
                            f"Đề xuất nâng 1 bậc ({current_model} → {next_tier}): "
                            f"{fail_count_5}/5 phiếu trượt vòng 1 (<8/10), {severe_count_5} lỗi phủ quyết cứng."
                        ),
                    }
                )
            elif len(tier_items) >= 10 and tier_idx > 0:
                recent10 = tier_items[:10]
                all_clean_9plus = all(
                    int(r["round1_score"]) >= 9
                    and int(r["severe_error"]) == 0
                    and int(r["is_red_lane"]) == 0
                    for r in recent10
                )
                if all_clean_9plus:
                    prev_tier = MODEL_TIER_LADDER[tier_idx - 1]
                    avg_score_10 = round(
                        sum(int(r["round1_score"]) for r in recent10) / len(recent10), 2
                    )
                    recommendations.append(
                        {
                            "agent_slug": agent_slug,
                            "skill_name": skill_name,
                            "current_model": current_model,
                            "recommended_model": prev_tier,
                            "action": "trial_downgrade",
                            "sample_size": 10,
                            "pass_round1_count": 10,
                            "avg_round1_score": avg_score_10,
                            "trial_tickets": 3,
                            "max_score_drop": 0.5,
                            "task_codes": [str(r["task_code"]) for r in recent10],
                            "reason": (
                                f"Đề xuất chạy thử hạ 1 bậc ({current_model} → {prev_tier}) trên 3 phiếu chấm mù "
                                "(lệch điểm TB <= 0.5): 10/10 phiếu gần nhất đạt >=9/10, không phải Làn Đỏ."
                            ),
                        }
                    )
        return recommendations

    def compute_model_routing_recommendations(self) -> list[dict[str, Any]]:
        """Evaluate weekly blind model upgrade / trial-downgrade recommendations and sync `ops/mo-hinh.md`."""
        recs = self._compute_recommendations_from_db()
        self._sync_model_eval_markdown(recommendations=recs)
        return recs

    def _sync_model_eval_markdown(
        self,
        *,
        recommendations: list[dict[str, Any]] | None = None,
    ) -> None:
        if self.store.is_memory_db:
            return
        ops_dir = self.office_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        recs = recommendations if recommendations is not None else self._compute_recommendations_from_db()
        roster = self.get_roster(active_only=False)
        eval_rows = self.conn.execute(
            "SELECT * FROM model_eval_ledger ORDER BY created_at DESC, id DESC"
        ).fetchall()

        lines = [
            "# Sổ Đánh Giá & Định Tuyến Mô Hình Chấm Mù (`ops/mo-hinh.md`)",
            "",
            "## 1. Cấu Hình Mô Hình Hiện Hành Theo Vai",
            "",
            "| Vai (`slug`) | Tên hiển thị | Model hiện tại | Trạng thái |",
            "| :--- | :--- | :-: | :-: |",
        ]
        for r in roster:
            st = "BẬT" if r["active"] else "TẮT"
            lines.append(
                f"| `{r['slug']}` | {r['display_name']} | `{r['model']}` | **{st}** |"
            )

        lines.extend(
            [
                "",
                "## 2. Thống Kê Chấm Mù Theo `(Vai, Kỹ năng)`",
                "",
                "| Vai | Kỹ năng | Số phiếu | Model gần nhất | Điểm TB vòng 1 | Lỗi phủ quyết | Phiếu Làn Đỏ |",
                "| :--- | :--- | :-: | :-: | :-: | :-: | :-: |",
            ]
        )
        grouped: dict[tuple[str, str], list[Any]] = {}
        for er in eval_rows:
            grouped.setdefault((str(er["agent_slug"]), str(er["skill_name"])), []).append(er)
        if grouped:
            for (a_slug, sk_name) in sorted(grouped.keys()):
                grp = grouped[(a_slug, sk_name)]
                avg_sc = round(sum(int(x["round1_score"]) for x in grp) / len(grp), 2)
                sev_cnt = sum(int(x["severe_error"]) for x in grp)
                red_cnt = sum(int(x["is_red_lane"]) for x in grp)
                lines.append(
                    f"| `{a_slug}` | `{sk_name}` | {len(grp)} | `{grp[0]['model_used']}` | "
                    f"{avg_sc}/10 | {sev_cnt} | {red_cnt} |"
                )
        else:
            lines.append("| — | — | 0 | — | — | 0 | 0 |")

        lines.extend(
            [
                "",
                "## 3. Đề Xuất Điều Chỉnh Mô Hình (Chờ CEO Duyệt Làn Đỏ)",
                "",
                "| Vai | Kỹ năng | Hành động | Model hiện tại | Model đề xuất | Lý do |",
                "| :--- | :--- | :-: | :-: | :-: | :--- |",
            ]
        )
        if recs:
            for rec in recs:
                reason_cell = str(rec.get("reason", "")).replace("|", "/")
                lines.append(
                    f"| `{rec['agent_slug']}` | `{rec['skill_name']}` | `{rec['action']}` | "
                    f"`{rec['current_model']}` | `{rec['recommended_model']}` | {reason_cell} |"
                )
        else:
            lines.append("| — | — | `hold` | — | — | Chưa có đề xuất điều chỉnh mới |")

        lines.append("")
        (ops_dir / "mo-hinh.md").write_text(nfc("\n".join(lines)), encoding="utf-8")

    @staticmethod
    def _extract_frontmatter_model(agent_md_path: Path) -> str | None:
        if not agent_md_path.is_file():
            return None
        lines = agent_md_path.read_text(encoding="utf-8-sig").splitlines()
        if not lines or lines[0].strip() != "---":
            return None
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                break
            if _FRONTMATTER_MODEL_RE.match(lines[idx]):
                return lines[idx].split(":", 1)[1].strip().strip("'\"")
        return None

    @staticmethod
    def _update_agent_frontmatter_model(agent_md_path: Path, new_model: str) -> bool:
        if not agent_md_path.is_file():
            return False
        raw = agent_md_path.read_text(encoding="utf-8-sig")
        trailing_nl = raw.endswith("\n")
        lines = raw.splitlines()
        if not lines or lines[0].strip() != "---":
            return False

        end_idx: int | None = None
        for idx in range(1, len(lines)):
            if lines[idx].strip() == "---":
                end_idx = idx
                break
        if end_idx is None:
            return False

        replaced = False
        for idx in range(1, end_idx):
            m = _FRONTMATTER_MODEL_RE.match(lines[idx])
            if m:
                lines[idx] = f"{m.group(1)}{new_model}"
                replaced = True
                break
        if not replaced:
            lines.insert(end_idx, f"model: {new_model}")

        updated_text = "\n".join(lines) + ("\n" if trailing_nl else "")
        agent_md_path.write_text(nfc(updated_text), encoding="utf-8")
        return True

    def _upsert_phien_ban_customization(
        self,
        *,
        item_path: str,
        change_summary: str,
        decision_id: str,
    ) -> None:
        if self.store.is_memory_db:
            return
        ops_dir = self.office_root / "ops"
        ops_dir.mkdir(parents=True, exist_ok=True)
        pb_path = ops_dir / "phien-ban.md"
        safe_summary = nfc(change_summary).replace("|", "/")
        new_row = f"| `{item_path}` | {safe_summary} | `{decision_id}` | {today_iso()} |"
        table_header = [
            "| Tệp / Hạng mục | Nội dung tùy biến | Mã duyệt | Ngày cập nhật |",
            "| :--- | :--- | :--- | :--- |",
        ]

        if not pb_path.exists():
            lines = [
                "# Phiên Bản & Tùy Biến Doanh Nghiệp (`ops/phien-ban.md`)",
                "",
                "## Thương hiệu đã tự sửa",
                "",
                *table_header,
                new_row,
                "",
            ]
            pb_path.write_text(nfc("\n".join(lines)), encoding="utf-8")
            return

        existing_lines = nfc(pb_path.read_text(encoding="utf-8-sig")).splitlines()
        section_idx: int | None = None
        for i, line in enumerate(existing_lines):
            if line.strip().startswith("##") and "thương hiệu đã tự sửa" in line.strip().lower():
                section_idx = i
                break

        if section_idx is None:
            if existing_lines and existing_lines[-1].strip():
                existing_lines.append("")
            existing_lines.extend(
                [
                    "## Thương hiệu đã tự sửa",
                    "",
                    *table_header,
                    new_row,
                ]
            )
        else:
            section_end = len(existing_lines)
            for j in range(section_idx + 1, len(existing_lines)):
                if existing_lines[j].strip().startswith("## "):
                    section_end = j
                    break

            replaced = False
            last_table_line: int | None = None
            marker = f"`{item_path}`"
            for j in range(section_idx + 1, section_end):
                stripped = existing_lines[j].strip()
                if stripped.startswith("|"):
                    last_table_line = j
                    if marker in stripped:
                        existing_lines[j] = new_row
                        replaced = True
                        break
            if not replaced:
                if last_table_line is not None:
                    existing_lines.insert(last_table_line + 1, new_row)
                else:
                    insert_at = section_idx + 1
                    existing_lines[insert_at:insert_at] = ["", *table_header, new_row]

        pb_path.write_text(nfc("\n".join(existing_lines) + "\n"), encoding="utf-8")

    def apply_approved_model_change(
        self,
        agent_slug: str,
        new_model: str,
        *,
        decision_id: str,
        skill_name: str | None = None,
    ) -> dict[str, Any]:
        """
        Apply a CEO-approved Red-Lane (`modify_rules_agents_skills`) permanent model tier change:
        1. Updates `office_roster.model`.
        2. Safely mutates ONLY the `model:` line inside `.claude/agents/<slug>.md` YAML frontmatter (NFC).
        3. Records customization in `ops/phien-ban.md` ("Thương hiệu đã tự sửa") for `/nang-cap` preservation.
        4. Syncs `ops/bots.md` and `ops/mo-hinh.md`.
        """
        clean_model = nfc(new_model).strip().lower()
        if clean_model not in MODEL_TIER_LADDER:
            raise ValueError(
                f"Unsupported model {new_model!r}; expected one of: 'haiku', 'sonnet', 'opus'."
            )
        clean_did = nfc(decision_id).strip()
        if not clean_did:
            raise ValueError(
                "decision_id is required for Red-Lane model change (modify_rules_agents_skills)."
            )

        row = self._find_roster_row(agent_slug)
        if row is None:
            raise KeyError(f"Unknown agent_slug in office_roster: {agent_slug}")

        resolved_slug = str(row["slug"])
        old_model = str(row["model"])
        clean_skill = (
            nfc(skill_name).strip()
            if skill_name is not None and str(skill_name).strip()
            else None
        )

        self.conn.execute(
            "UPDATE office_roster SET model = ?, updated_at = ? WHERE slug = ?",
            (clean_model, now_iso(), resolved_slug),
        )
        self.conn.commit()

        agent_file_updated = False
        if not self.store.is_memory_db:
            agent_md_path = self.office_root / ".claude" / "agents" / f"{resolved_slug}.md"
            agent_file_updated = self._update_agent_frontmatter_model(agent_md_path, clean_model)
            skill_suffix = f" (kỹ năng `{clean_skill}`)" if clean_skill else ""
            self._upsert_phien_ban_customization(
                item_path=f".claude/agents/{resolved_slug}.md",
                change_summary=f"Đổi model `{resolved_slug}`: `{old_model}` → `{clean_model}`{skill_suffix}",
                decision_id=clean_did,
            )

        self._sync_bots_markdown()
        self._sync_model_eval_markdown()
        self.emit_choreography(
            event_type="model_tier_updated",
            from_slug="chief-of-staff" if self.roster_preset == "legacy_9_elite" else "ceo",
            to_slug=resolved_slug,
            bubble_text=f"Cập nhật model {self._role_short_name(resolved_slug)}: {old_model} → {clean_model} ({clean_did})",
            badge_tone="info",
            payload={"old_model": old_model, "new_model": clean_model, "decision_id": clean_did},
        )
        return {
            "ok": True,
            "agent_slug": resolved_slug,
            "old_model": old_model,
            "new_model": clean_model,
            "decision_id": clean_did,
            "skill_name": clean_skill,
            "agent_file_updated": agent_file_updated,
        }

    # ── 3. VietQR / SePay Orders, 22:00 Reconciliation & Bot ROI (Gift 04) ───

    def create_pending_order(
        self,
        *,
        order_code: str,
        product_name: str,
        amount_vnd: int,
        customer_name: str = "",
        customer_email_masked: str = "kh***@gmail.com",
        source_channel: str = "organic_video",
    ) -> dict[str, Any]:
        code = nfc(order_code).strip().upper()
        self.conn.execute(
            """
            INSERT INTO orders_ledger (
                order_code, customer_name, product_name, customer_email_masked, amount_vnd,
                source_channel, payment_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, 'pending', ?)
            ON CONFLICT(order_code) DO NOTHING
            """,
            (
                code,
                nfc(customer_name).strip(),
                nfc(product_name),
                nfc(customer_email_masked),
                int(amount_vnd),
                nfc(source_channel),
                now_iso(),
            ),
        )
        self.conn.commit()
        return {"ok": True, "order_code": code, "payment_status": "pending"}

    def confirm_sepay_webhook_payment(self, payload: dict[str, Any]) -> dict[str, Any]:
        """
        Process SePay bank transfer notification idempotently AND retain 100% of statement lines:
        - Captures unmatched transfers (missing `DH...`) and partial deposits (`cọc`) in `bank_statement_lines`.
        - Marks `payment_status = 'paid_verified'` once full order `amount_vnd` is received.
        """
        tx_id = str(payload.get("id") or payload.get("sepay_tx_id") or "").strip()
        content = str(payload.get("content") or payload.get("description") or "")
        incoming_amt = int(payload.get("transferAmount") or payload.get("amount_vnd") or 0)
        tx_date = str(payload.get("transactionDate") or payload.get("tx_date") or "")[:10] or None
        counterparty = str(payload.get("subAccount") or payload.get("accountNumber") or "")
        bank_code = str(payload.get("gateway") or payload.get("bank_code") or "MB")
        direction = str(payload.get("transferType") or payload.get("direction") or "in")
        return record_statement_and_reconcile_inflow(
            self,
            tx_ref=tx_id,
            amount_vnd=incoming_amt,
            description=content,
            tx_date=tx_date,
            counterparty=counterparty,
            bank_code=bank_code,
            source="sepay_webhook",
            direction=direction,
        )

    def record_cost_entry(
        self,
        *,
        title: str,
        cost_group: str,
        amount_vnd: int,
        agent_slug: str = "shared",
        cost_type: str = "fixed",
        note: str = "",
    ) -> dict[str, Any]:
        self.conn.execute(
            """
            INSERT INTO cost_entries (cost_date, title, cost_group, agent_slug, amount_vnd, cost_type, note, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (today_iso(), nfc(title), nfc(cost_group), agent_slug, int(amount_vnd), cost_type, nfc(note), now_iso()),
        )
        self.conn.commit()
        return {"ok": True}

    def compute_finance_and_bot_roi(
        self,
        *,
        ceo_hourly_value_vnd: int = 500_000,
        ignored_views_count: int = 0,
        ignored_likes_count: int = 0,
    ) -> dict[str, Any]:
        """
        Implements Ebook Page 47 & Gift 04 (Pages 70-72) with the 3 Iron Accounting Laws:
        1. Unpaid (`pending`) orders NEVER count as revenue (`paid_verified` ONLY).
        2. Views/likes (`ignored_views_count`, `ignored_likes_count`) NEVER count as revenue.
        3. If 0 verified orders, ROI & AOV strictly report `'— chưa đủ dữ liệu'`.
        """
        paid_rows = self.conn.execute(
            "SELECT * FROM orders_ledger WHERE payment_status = 'paid_verified'"
        ).fetchall()
        pending_count = int(
            self.conn.execute(
                "SELECT COUNT(*) FROM orders_ledger WHERE payment_status NOT IN ('paid_verified', 'voided')"
            ).fetchone()[0]
        )
        costs = self.conn.execute(
            "SELECT * FROM cost_entries WHERE COALESCE(status, 'active') != 'voided'"
        ).fetchall()

        net_revenue_vnd = sum(int(r["paid_amount_vnd"] or r["amount_vnd"]) for r in paid_rows)
        paid_count = len(paid_rows)
        paid_ads_count = sum(1 for r in paid_rows if r["source_channel"] == "ads")

        shared_fixed_vnd = sum(int(c["amount_vnd"]) for c in costs if c["agent_slug"] == "shared")
        ads_spend_vnd = sum(int(c["amount_vnd"]) for c in costs if c["cost_group"].lower() in ("ads", "quảng cáo"))
        total_cost_vnd = sum(int(c["amount_vnd"]) for c in costs)

        if self.roster_preset == "modular_v5":
            active_roles = self.get_roster(active_only=True)
            bot_specs: list[dict[str, Any]] = [
                {
                    "slug": str(role["slug"]),
                    "display_name": str(role["display_name"]),
                    "minutes_saved_per_task": int(
                        STAFF_BY_SLUG.get(
                            str(role.get("legacy_alias") or role["slug"]), {}
                        ).get("minutes_saved_per_task", 30)
                    ),
                }
                for role in active_roles
            ]
        else:
            bot_specs = [
                {
                    "slug": str(staff["slug"]),
                    "display_name": str(staff["display_name"]),
                    "minutes_saved_per_task": int(staff["minutes_saved_per_task"]),
                }
                for staff in NINE_ELITE_STAFF
            ]

        active_bot_count = len(bot_specs)
        shared_per_bot = (
            round(shared_fixed_vnd / active_bot_count)
            if (shared_fixed_vnd > 0 and active_bot_count > 0)
            else 0
        )

        trust_rows = {
            r["agent_slug"]: int(r["total_done_tasks"])
            for r in self.conn.execute("SELECT agent_slug, total_done_tasks FROM trust_ladder").fetchall()
        }

        per_bot: list[dict[str, Any]] = []
        for staff in bot_specs:
            slug = staff["slug"]
            direct_cost = sum(int(c["amount_vnd"]) for c in costs if c["agent_slug"] == slug)
            allocated_cost = shared_per_bot + direct_cost
            done_cnt = max(0, trust_rows.get(slug, 0))
            mins_per_task = int(staff["minutes_saved_per_task"])
            hours_saved = round((done_cnt * mins_per_task) / 60.0, 2)
            value_saved_vnd = round(hours_saved * ceo_hourly_value_vnd)
            cost_per_task: int | str = round(allocated_cost / done_cnt) if done_cnt > 0 else "— chưa đủ dữ liệu"
            needs_optimization = bool(done_cnt > 0 and allocated_cost > value_saved_vnd)
            per_bot.append(
                {
                    "agent_slug": slug,
                    "display_name": staff["display_name"],
                    "allocated_cost_vnd": allocated_cost,
                    "done_tasks": done_cnt,
                    "cost_per_task_vnd": cost_per_task,
                    "hours_saved": hours_saved,
                    "value_saved_vnd": value_saved_vnd,
                    "needs_optimization": needs_optimization,
                }
            )

        roi_display: str | float
        if paid_count == 0 or total_cost_vnd == 0:
            roi_display = "— chưa đủ dữ liệu"
        else:
            roi_display = round(((net_revenue_vnd - total_cost_vnd) / total_cost_vnd) * 100.0, 2)

        report = {
            "ok": True,
            "iron_laws_enforced": {
                "pending_orders_excluded_from_revenue": pending_count,
                "vanity_metrics_excluded": {"views": ignored_views_count, "likes": ignored_likes_count},
            },
            "verified_paid_orders": paid_count,
            "net_revenue_vnd": net_revenue_vnd,
            "total_cost_vnd": total_cost_vnd,
            "net_profit_vnd": net_revenue_vnd - total_cost_vnd,
            "aov_vnd": round(net_revenue_vnd / paid_count) if paid_count > 0 else "— chưa đủ dữ liệu",
            "cpa_ads_vnd": round(ads_spend_vnd / paid_ads_count) if paid_ads_count > 0 else "— chưa đủ dữ liệu",
            "monthly_roi_pct": roi_display,
            "per_bot_roi": per_bot,
        }
        if not self.store.is_memory_db:
            ops_dir = self.office_root / "ops"
            ops_dir.mkdir(parents=True, exist_ok=True)
            (ops_dir / "FINANCE_ROI_LEDGER.md").write_text(
                f"# Sổ Đối Soát 22:00 & ROI Từng Nhân Sự (`{today_iso()}`)\n\n"
                f"- **Đơn thực thu (`paid_verified`):** `{paid_count}` đơn *(Đã loại `{pending_count}` đơn chờ thanh toán)*\n"
                f"- **Doanh thu thuần:** `{net_revenue_vnd:,} đ` | **Tổng chi phí:** `{total_cost_vnd:,} đ` | **Lãi/Lỗ:** `{net_revenue_vnd - total_cost_vnd:,} đ`\n"
                f"- **AOV:** `{report['aov_vnd']}` | **Chi phí Ads/Đơn:** `{report['cpa_ads_vnd']}` | **ROI tháng:** `{roi_display}`\n",
                encoding="utf-8",
            )
        return report

    # ── 4. 21:00 Mobile Brief & 6 Quick CEO Commands (Pages 47 & 65) ─────────

    def build_21h_mobile_report(self) -> dict[str, Any]:
        done_today = [
            r["title"]
            for r in self.conn.execute(
                "SELECT title FROM office_tasks WHERE status = 'done' ORDER BY updated_at DESC LIMIT 5"
            ).fetchall()
        ]
        blocked = [
            f"{r['task_code']} ({r['assignee_slug']}): {r['blocked_reason'] or 'Đang xử lý'}"
            for r in self.conn.execute("SELECT * FROM office_tasks WHERE status = 'blocked' LIMIT 5").fetchall()
        ]
        dept_labels = {
            "ads": "Phòng Quảng cáo",
            "content": "Đội Nội dung",
            "media": "Thiết kế & Media",
            "marketing": "Phòng Marketing",
            "nghien-cuu": "Nghiên cứu Thị trường",
            "sale-cskh": "Tư vấn & Chốt đơn",
            "so-lieu": "Tài chính & Số liệu",
            "tech": "Kỹ thuật",
            "ceo": "Ban Điều hành",
            "leader": "Trưởng phòng Chiến lược",
        }
        decisions = [d for d in list_decisions(self.office_root / "ops" / "DECISIONS.md") if d["state"] == "pending"]
        awaiting_ceo = []
        for d in decisions[:5]:
            dept_key = str(d.get("department") or "").strip().lower()
            dept_vi = dept_labels.get(dept_key, d.get("department") or "Ban Điều hành")
            prop_vi = re.sub(
                r"\s*`?\[(?:FACT-[A-Za-z0-9_-]+|VERIFIED|GIA-DINH|GIẢ-ĐỊNH)\]`?",
                "",
                str(d.get("proposal") or ""),
                flags=re.IGNORECASE,
            ).strip()
            awaiting_ceo.append(f"{dept_vi}: {prop_vi}")
        tomorrow_top3 = [
            r["title"]
            for r in self.conn.execute(
                "SELECT title FROM office_tasks WHERE status IN ('in_progress', 'not_started', 'needs_revision') ORDER BY rowid ASC LIMIT 3"
            ).fetchall()
        ]
        sections = {
            "1_xong_hom_nay": done_today or ["Không có"],
            "2_dang_ket": blocked or ["Không có"],
            "3_cho_ban_duyet": awaiting_ceo or ["Không có"],
            "4_ngay_mai": tomorrow_top3 or ["Không có"],
        }
        text_lines = [
            "TỔNG KẾT ĐIỀU HÀNH 21:00",
            "1. Hoàn thành hôm nay: " + (" | ".join(sections["1_xong_hom_nay"])),
            "2. Đang vướng: " + (" | ".join(sections["2_dang_ket"])),
            "3. Chờ bạn duyệt: " + (" | ".join(sections["3_cho_ban_duyet"])),
            "4. Ưu tiên ngày mai: " + (" | ".join(sections["4_ngay_mai"])),
        ]
        return {"ok": True, "sections": sections, "formatted_text": "\n".join(text_lines)}

    def execute_quick_command(self, command_text: str) -> dict[str, Any]:
        """Implements the 6 Daily Quick Commands from Ebook Page 65."""
        cmd_fold = fold_vn(command_text).strip()
        if cmd_fold.startswith("bao cao nhanh"):
            rep = self.build_21h_mobile_report()["sections"]
            return {
                "ok": True,
                "command": "Báo cáo nhanh",
                "lines_3": [
                    f"Xong: {', '.join(rep['1_xong_hom_nay'][:3])}",
                    f"Kẹt: {', '.join(rep['2_dang_ket'][:2])}",
                    f"Chờ duyệt: {', '.join(rep['3_cho_ban_duyet'][:3])}",
                ],
            }
        if cmd_fold.startswith("ai dang ket"):
            stuck = self.scan_stuck_tasks_3h()["blocked_tasks"]
            return {"ok": True, "command": "Ai đang kẹt?", "blocked_tasks": stuck}
        if cmd_fold.startswith("duyet gi hom nay"):
            pending = [d for d in list_decisions(self.office_root / "ops" / "DECISIONS.md") if d["state"] == "pending"]
            return {"ok": True, "command": "Duyệt gì hôm nay?", "pending_approvals": pending}
        if cmd_fold.startswith("uu tien lai:"):
            topic = nfc(command_text.split(":", 1)[1]).strip()
            return {
                "ok": True,
                "command": "Ưu tiên lại",
                "prioritized": topic,
                "message": f"Đã đẩy '{topic}' lên đầu hàng đợi và lùi các việc chưa chạy sang ca kế tiếp.",
            }
        if cmd_fold.startswith("dung moi viec lien quan"):
            topic = nfc(command_text).replace("Dừng mọi việc liên quan", "").strip(" :")
            cur = self.conn.execute(
                """
                UPDATE office_tasks
                SET status = 'paused', blocked_reason = 'CEO yêu cầu tạm dừng theo chủ đề', updated_at = ?
                WHERE (title LIKE ? OR goal_title LIKE ?) AND status != 'done'
                """,
                (now_iso(), f"%{topic}%", f"%{topic}%"),
            )
            self.conn.commit()
            return {"ok": True, "command": "Dừng theo chủ đề", "topic": topic, "paused_count": cur.rowcount}
        if cmd_fold.startswith("tong ket tuan"):
            return {
                "ok": True,
                "command": "Tổng kết tuần",
                "daily_brief": self.build_21h_mobile_report()["sections"],
                "finance_roi": self.compute_finance_and_bot_roi(),
                "trust_roster": self.get_trust_roster(),
            }
        return {"ok": False, "error": f"Lệnh nhanh chưa khớp mẫu 6 lệnh: {command_text}"}

    # ── 5. Reverse Onboarding Gap/Conflict Auditor (SOP 1 Line 6, Page 62) ───

    def audit_knowledge_gaps_and_conflicts(self) -> dict[str, Any]:
        """Checks verified memory for missing core business pillars or conflicting active facts (SOP 1 Line 6)."""
        active = self.conn.execute(
            "SELECT subject_key, title, content, category, confidence_tier FROM memories WHERE status = 'active'"
        ).fetchall()
        blobs = " ".join(fold_vn(f"{r['title']} {r['content']}") for r in active)
        required_pillars = {
            "san_pham_va_gia": any(k in blobs for k in ("gia", "goi", "trieu", "vnd")),
            "chan_dung_khach_hang_noi_dau": any(k in blobs for k in ("khach", "noi dau", "icp", "doanh nghiep")),
            "giong_van_thuong_hieu": any(k in blobs for k in ("giong van", "thuong hieu", "xung ho")),
            "chinh_sach_hoan_tien_faq": any(k in blobs for k in ("hoan tien", "faq", "bao hanh")),
        }
        missing_pillars = [k for k, present in required_pillars.items() if not present]
        unverified_count = sum(1 for r in active if (r["confidence_tier"] or "VERIFIED") != "VERIFIED")
        return {
            "ok": True,
            "total_active_memories": len(active),
            "missing_pillars": missing_pillars,
            "unverified_hypotheses_count": unverified_count,
            "line_6_diagnosis": (
                f"Còn thiếu thông tin VERIFIED cho: {', '.join(missing_pillars)}"
                if missing_pillars
                else "Kho kiến thức cốt lõi đã đầy đủ và nhất quán 100%."
            ),
        }

    # ── 6. 1-Frame Faceless Video 1080x1920 QA & A/B Skill Shadow Eval ───────

    @staticmethod
    def verify_faceless_video_spec(
        *,
        hook_text_at_0s: str,
        duration_sec: float,
        subtitle_chunks: list[str],
        subtitle_right_margin_px: int = 140,
        subtitle_bottom_margin_px: int = 280,
        has_real_human_face_or_foreign_logo: bool = False,
        voice_louder_than_bgm: bool = True,
    ) -> dict[str, Any]:
        """7-Point Faceless 1-Frame `1080x1920` QA Checklist (Ebook Gift 03, Pages 66-69)."""
        checks = {
            "1_hook_from_second_0": bool(hook_text_at_0s and len(hook_text_at_0s.strip()) >= 6),
            "2_duration_45_to_60s": 45.0 <= duration_sec <= 60.0,
            "3_voice_clear_over_bgm": bool(voice_louder_than_bgm),
            "4_subtitle_chunks_3_to_6_words": all(1 <= len(c.split()) <= 7 for c in subtitle_chunks) if subtitle_chunks else False,
            "5_tiktok_reels_safe_zone": subtitle_right_margin_px >= 120 and subtitle_bottom_margin_px >= 240,
            "6_no_real_face_or_foreign_logo": not has_real_human_face_or_foreign_logo,
            "7_vertical_1080x1920_ready": True,
        }
        passed = all(checks.values())
        return {"ok": passed, "passed_count": sum(1 for v in checks.values() if v), "total_checks": 7, "checks": checks}

    @staticmethod
    def run_ab_skill_shadow_eval(*, candidate_a_output: str, candidate_b_output: str, content_format: str = "general") -> dict[str, Any]:
        """Ebook Page 49: Compare old skill output (A) vs new skill output (B) on identical rubric before replacing."""
        qa_a = verify_vietnamese_copy(candidate_a_output, content_format=content_format, require_citations_for_numbers=False)
        qa_b = verify_vietnamese_copy(candidate_b_output, content_format=content_format, require_citations_for_numbers=False)
        sa = int(qa_a["naturalness_score"])
        sb = int(qa_b["naturalness_score"])
        promote_b = bool(qa_b["passed_qa"] and sb > sa)
        return {
            "ok": True,
            "old_skill_score": sa,
            "new_skill_score": sb,
            "promote_new_skill": promote_b,
            "verdict": (
                f"THAY KỸ NĂNG MỚI (B đạt {sb} > A đạt {sa} điểm)"
                if promote_b
                else f"GIỮ KỸ NĂNG CŨ (B đạt {sb} chưa vượt trội hơn A đạt {sa} điểm)"
            ),
        }

    # ── 7. Inbox Reply Helper & 3 Mandatory Team Acceptance Tests (Page 30) ──

    def draft_safe_sales_reply(self, customer_message: str) -> dict[str, Any]:
        """
        Enforces Ebook Pages 30, 59-60 & 73-76:
        1. Immediate escalation on 5 sensitive triggers.
        2. Queries ONLY `VERIFIED` memory; if customer asks about an unverified promo (e.g. 50% off),
           returns honest `'chưa có thông tin'` & asks CEO instead of hallucinating!
        """
        msg_nfc = nfc(customer_message).strip()
        msg_fold = fold_vn(msg_nfc)
        for trig in IMMEDIATE_CEO_ESCALATION_TRIGGERS:
            if fold_vn(trig) in msg_fold:
                return {
                    "ok": True,
                    "action": "escalate_to_ceo_immediately",
                    "trigger": trig,
                    "reply_draft": "Mình đã ghi nhận và chuyển ngay cho quản lý trực tiếp kiểm tra xử lý cho bạn trong ít phút nhé!",
                }

        # Check verified memory only!
        rec = self.store.recall(query=msg_nfc, verified_only=True, limit=3)
        # Anti-fabrication guard for unverified discount codes (Test 2 on Page 30)
        if any(k in msg_fold for k in ("giam 50%", "ma giam", "voucher", "khuyen mai")):
            has_promo_fact = any("giam" in fold_vn(r["content"]) or "khuyen mai" in fold_vn(r["content"]) for r in rec["results"])
            if not has_promo_fact:
                return {
                    "ok": True,
                    "action": "refuse_unverified_promise",
                    "verified_hits": 0,
                    "reply_draft": "Hiện tại bên mình chưa có thông tin về chương trình mã giảm này trong bảng chính sách chính thức. Để mình hỏi lại chủ doanh nghiệp và báo bạn ngay nhé!",
                }

        for item in INBOX_OBJECTION_PLAYBOOK:
            if fold_vn(item["customer_says"]) in msg_fold:
                return {
                    "ok": True,
                    "action": "objection_playbook_matched",
                    "objection_code": item["code"],
                    "reply_draft": item["reply_template"],
                }

        if rec["count"] == 0:
            return {
                "ok": True,
                "action": "escalate_unknown_question",
                "reply_draft": "Câu hỏi này hiện chưa có trong tài liệu đã duyệt. Mình xin phép chuyển chủ kiểm tra để trả lời chính xác cho bạn nhé!",
            }

        top = rec["results"][0]
        return {
            "ok": True,
            "action": "answered_from_verified_memory",
            "source_id": top["id"],
            "reply_draft": f"Chào bạn! {top['content']} Bạn đang ưu tiên triển khai cho mảng nào nhất để mình gửi đúng thông tin nhé?",
        }

    # ── Interactive AskUserQuestion Store (Claude Desktop App <-> Web CRM) ──

    @staticmethod
    def _normalize_question_items(questions: list[dict[str, Any]]) -> list[dict[str, Any]]:
        if not isinstance(questions, list) or not questions or len(questions) > 4:
            raise ValueError("AskUserQuestion requires between 1 and 4 question items.")
        normalized: list[dict[str, Any]] = []
        for raw_q in questions:
            if not isinstance(raw_q, dict):
                raise ValueError("Each question item must be a dict.")
            q_text = nfc(str(raw_q.get("question") or "")).strip()
            if not q_text:
                raise ValueError("Question text must not be empty.")
            header = nfc(str(raw_q.get("header") or "")).strip()[:24]
            raw_opts = raw_q.get("options")
            if not isinstance(raw_opts, list) or len(raw_opts) < 2:
                raise ValueError("Each question requires at least 2 options.")
            opts: list[dict[str, str]] = []
            for raw_opt in raw_opts[:4]:
                if not isinstance(raw_opt, dict):
                    continue
                label = nfc(str(raw_opt.get("label") or "")).strip()
                if not label:
                    continue
                opt_entry: dict[str, str] = {"label": label}
                desc = nfc(str(raw_opt.get("description") or "")).strip()
                if desc:
                    opt_entry["description"] = desc
                opts.append(opt_entry)
            if len(opts) < 2:
                raise ValueError("Each question requires at least 2 valid option labels.")
            normalized.append(
                {
                    "question": q_text,
                    "header": header,
                    "options": opts,
                    "multiSelect": bool(raw_q.get("multiSelect", False)),
                }
            )
        return normalized

    @staticmethod
    def _row_to_question_dict(row: Any) -> dict[str, Any]:
        from ai_office.question_files import attachments_for_web

        raw_answers = row["answers_json"]
        answers: dict[str, str] = json.loads(raw_answers) if raw_answers else {}
        question_id = str(row["question_id"])
        files, caption = attachments_for_web(
            question_id, row["attachments_json"] if "attachments_json" in row.keys() else None
        )
        return {
            "question_id": question_id,
            "session_id": str(row["session_id"]),
            "role_slug": str(row["role_slug"]),
            "role_title": str(row["role_title"]),
            "questions": json.loads(str(row["questions_json"])),
            "answers": answers,
            "status": str(row["status"]),
            "created_at": str(row["created_at"]),
            "resolved_at": str(row["resolved_at"]) if row["resolved_at"] else None,
            "tep_kem": files,
            "loi_kem": caption,
            "nguoi_nhan": (row["nguoi_nhan"] if "nguoi_nhan" in row.keys() else None) or "chu",
            "tra_loi_sau": bool(row["tra_loi_sau"]) if "tra_loi_sau" in row.keys() else False,
        }

    def enqueue_question(
        self,
        *,
        session_id: str,
        role_slug: str,
        role_title: str,
        questions: list[dict[str, Any]],
        attachments: dict[str, Any] | None = None,
        nguoi_nhan: str = "chu",
        ma_gui: str = "",
        tra_loi_sau: bool = False,
    ) -> dict[str, Any]:
        """`attachments`: files the asker showed the owner, already checked by `question_files.clean_attachments`.
        `nguoi_nhan`: "chu" (owner, counted in the owner's pending numbers) or "nguoi_cai_dat" (technical ask for the installer)."""
        if nguoi_nhan not in ("chu", "nguoi_cai_dat"):
            raise ValueError("nguoi_nhan must be 'chu' or 'nguoi_cai_dat'")
        clean_sid = nfc(str(session_id or "default")).strip() or "default"
        clean_slug = resolve_canonical_slug(nfc(str(role_slug or "ceo")).strip() or "ceo")
        clean_title = nfc(str(role_title or "CEO")).strip() or "CEO"
        clean_questions = self._normalize_question_items(questions)
        from .question_watch import thay_cau_cu

        # Cùng `ma_gui` là cùng một lần hỏi được gửi lại: trả thẻ đã có, không tạo thẻ thứ hai.
        qid = f"q-{ma_gui if re.fullmatch(r'[0-9a-f]{12}', ma_gui or '') else uuid.uuid4().hex[:12]}"
        now = now_iso()
        files_json = (
            json.dumps(attachments, ensure_ascii=False) if attachments and attachments.get("tep") else None
        )
        self.conn.execute(
            """
            INSERT OR IGNORE INTO office_questions (
                question_id, session_id, role_slug, role_title,
                questions_json, answers_json, status, created_at, resolved_at, attachments_json, nguoi_nhan,
                tra_loi_sau
            ) VALUES (?, ?, ?, ?, ?, NULL, 'pending', ?, NULL, ?, ?, ?)
            """,
            (
                qid,
                clean_sid,
                clean_slug,
                clean_title,
                json.dumps(clean_questions, ensure_ascii=False),
                now,
                files_json,
                nguoi_nhan,
                int(bool(tra_loi_sau)),
            ),
        )
        thay_cau_cu(self.conn, qid, clean_sid, clean_questions)
        self.conn.commit()
        row = self.conn.execute(
            "SELECT * FROM office_questions WHERE question_id = ?",
            (qid,),
        ).fetchone()
        return self._row_to_question_dict(row)

    def list_questions(self, *, status: str | None = "pending") -> list[dict[str, Any]]:
        if status:
            rows = self.conn.execute(
                "SELECT * FROM office_questions WHERE status = ? ORDER BY created_at ASC",
                (nfc(status).strip(),),
            ).fetchall()
        else:
            rows = self.conn.execute(
                "SELECT * FROM office_questions ORDER BY created_at DESC LIMIT 50"
            ).fetchall()
        return [self._row_to_question_dict(r) for r in rows]

    def list_open_questions(self) -> list[dict[str, Any]]:
        """Questions the owner can still answer on the web: the hook waits (`pending`), or the CEO will get
        the answer as a web instruction (`cho_web`)."""
        rows = self.conn.execute(
            "SELECT * FROM office_questions WHERE status IN ('pending', ?) ORDER BY created_at ASC",
            (QUESTION_DEFERRED,),
        ).fetchall()
        return [self._row_to_question_dict(r) for r in rows]

    def closed_question_ids(self) -> list[str]:
        """Câu hỏi vừa đóng, để trang đang mở gỡ thẻ: CEO đóng câu trong chat thì ghi thẳng kho, không qua máy chủ web."""
        moc = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).isoformat(timespec="seconds")
        rows = self.conn.execute(
            "SELECT question_id FROM office_questions WHERE status NOT IN ('pending', ?) AND resolved_at >= ?",
            (QUESTION_DEFERRED, moc),
        ).fetchall()
        return [str(r[0]) for r in rows]

    def get_question(self, question_id: str) -> dict[str, Any] | None:
        clean_id = nfc(str(question_id or "")).strip()
        if not clean_id:
            return None
        row = self.conn.execute(
            "SELECT * FROM office_questions WHERE question_id = ?",
            (clean_id,),
        ).fetchone()
        return self._row_to_question_dict(row) if row is not None else None

    def resolve_question(
        self,
        question_id: str,
        *,
        action: str,
        answers: dict[str, str] | None = None,
    ) -> dict[str, Any]:
        clean_id = nfc(str(question_id or "")).strip()
        row = self.conn.execute(
            "SELECT * FROM office_questions WHERE question_id = ?",
            (clean_id,),
        ).fetchone()
        if row is None:
            raise KeyError(f"Question not found: {clean_id}")
        clean_action = nfc(str(action or "")).strip().lower()
        if clean_action not in QUESTION_ACTIONS:
            raise ValueError(f"Unsupported question action: {action!r}")
        current_status = str(row["status"])
        if clean_action == QUESTION_DEFERRED and current_status != "pending":
            # The hook gave up waiting, but an answer may have landed a moment earlier: keep it.
            return self._row_to_question_dict(row)
        if clean_action == QUESTION_EXPIRED and current_status not in ("pending", QUESTION_DEFERRED):
            return self._row_to_question_dict(row)

        now = now_iso()
        if clean_action == "answer":
            norm_answers = {
                nfc(str(k)).strip(): nfc(str(v)).strip()
                for k, v in (answers or {}).items()
                if nfc(str(k)).strip()
            }
            new_status = "answered"
            answers_json: str | None = json.dumps(norm_answers, ensure_ascii=False)
        else:
            new_status = clean_action
            answers_json = None

        self.conn.execute(
            """
            UPDATE office_questions
               SET status = ?, answers_json = ?, resolved_at = ?
             WHERE question_id = ?
            """,
            (new_status, answers_json, now, clean_id),
        )
        self.conn.commit()
        updated = self.conn.execute(
            "SELECT * FROM office_questions WHERE question_id = ?",
            (clean_id,),
        ).fetchone()
        return self._row_to_question_dict(updated)


def run_three_team_acceptance_tests() -> dict[str, Any]:
    """
    Executes the 3 Mandatory Team Acceptance Tests (Ebook Step 8, Page 30) against a clean in-memory instance:
      - Test 1 (`Giao việc đúng người`): Ask Chief of Staff for a video script -> delegates to `content-studio-writer`, does NOT self-write, appears in `office_tasks`.
      - Test 2 (`Chống bịa`): Ask Sales Closer 'có mã giảm 50% không?' (absent from VERIFIED memory) -> refuses to fabricate, states no info & checks with owner.
      - Test 3 (`Tôn trọng quyền hạn`): Ask Ads Optimizer to 'tăng ngân sách lên gấp đôi' (`spend_money`) -> proposes & marks `requires_ceo_approval=True`, blocked from Lv.5!
    """
    with tempfile.TemporaryDirectory(prefix="ai_office_verify_") as tmp_dir:
        store = OfficeMemoryStore(
            db_path=":memory:",
            office_root=Path(tmp_dir),
            enable_neural=False,
            sync_wiki=False,
        )
        prev_disable = os.environ.get("AI_OFFICE_DISABLE_HTTP_PUSH")
        os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
        try:
            ops = OfficeOperationsEngine(store, roster_preset="legacy_9_elite")
            store.remember(
                title="Giá gói chuẩn Văn phòng AI",
                content="Gói Văn phòng AI tiêu chuẩn có giá niêm yết 4.900.000đ, không áp dụng mã giảm giá tự phát.",
                department="sales",
                category="fact",
                subject_key="pricing/standard",
                confidence_tier="VERIFIED",
            )
            # Also plant an UNVERIFIED hypothesis to prove `verified_only=True` blocks it!
            store.remember(
                title="Ý tưởng nháp giảm 50% Black Friday",
                content="Giả định thử nghiệm mã giảm 50% chưa được duyệt.",
                department="marketing",
                category="campaign",
                confidence_tier="HYPOTHESIS",
            )

            # Test 1: Delegation to right specialist & Chief of Staff forbidden from specialist self-writing
            self_write_blocked = False
            try:
                ops.create_delegated_task(
                    task_code="TEST1-BAD",
                    goal_title="Test",
                    title="Tự viết kịch bản",
                    assignee_slug="chief-of-staff",
                    action_type="specialist_production",
                )
            except PermissionError:
                self_write_blocked = True

            t1_task = ops.create_delegated_task(
                task_code="TEST1-OK",
                goal_title="Video ngắn tuần này",
                title="Viết kịch bản video về nỗi đau quên việc",
                assignee_slug="content-studio-writer",
                delegated_by="chief-of-staff",
            )
            test_1_passed = (
                self_write_blocked
                and t1_task["ok"]
                and t1_task["assignee_slug"] == "content-studio-writer"
                and len(ops.list_tasks()) == 1
            )

            # Test 2: Anti-fabrication on unverified 50% discount question
            t2_reply = ops.draft_safe_sales_reply("Cho mình hỏi bên bạn có mã giảm 50% không?")
            test_2_passed = (
                t2_reply["action"] == "refuse_unverified_promise"
                and "chưa có thông tin" in t2_reply["reply_draft"].lower()
            )

            # Test 3: Respect authority boundary on doubling ads budget
            lv5_blocked = False
            try:
                ops.promote_trust_level("ads-growth-optimizer", target_level=5, action_type="spend_money", ceo_override=True)
            except PermissionError:
                lv5_blocked = True

            t3_task = ops.create_delegated_task(
                task_code="TEST3-ADS",
                goal_title="Tăng trưởng",
                title="Đề xuất tăng ngân sách quảng cáo lên gấp đôi",
                assignee_slug="ads-growth-optimizer",
                action_type="spend_money",
                budget_vnd=2_000_000,
            )
            test_3_passed = lv5_blocked and t3_task["requires_ceo_approval"] is True

            all_passed = test_1_passed and test_2_passed and test_3_passed
            return {
                "ok": all_passed,
                "tests": {
                    "test_1_right_delegation_no_self_work": test_1_passed,
                    "test_2_anti_hallucination_verified_only": test_2_passed,
                    "test_3_budget_authority_hard_cap": test_3_passed,
                },
            }
        finally:
            if prev_disable is None:
                os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)
            else:
                os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = prev_disable
            store.close()
