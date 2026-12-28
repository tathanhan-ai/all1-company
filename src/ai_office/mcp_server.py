#!/usr/bin/env python3
"""
AI Office Institutional Memory, Security & GEO MCP Server v3.0 (`ai_office.mcp_server`)
======================================================================================
Unified Model Context Protocol (`stdio`) server for Claude Code, Paperclip AI,
OpenMausBot, and Rowboat exposing:
1. `office_brief` — Shift-start briefing (Blackboard handoffs + CEO Coaching Rules + Pinned Facts)
2. `memory_remember` — Bi-temporal NFC + Neural/FTS5 write with automatic secret redaction & Wiki sync
3. `memory_recall` — Hybrid `VN-FTS5 + multilingual-e5-small INT8 ONNX` recall with `as_of` time travel
4. `learn_from_feedback` — `N >= 2` Confidence-Gated Diff Coaching (`draft_v1` vs `ceo_final`)
5. `save_handoff` — Atomic Blackboard state sync (`ops/STATE.md`)
6. `verify_vietnamese_copy` — Deterministic Anti-Slop, Breath (`<=18-20` syllables) & Ads Law QA
7. `sanitize_web_content` — 6-Layer Competitor HTML & Invisible Unicode Prompt-Injection Sanitizer
8. `score_lead_vn_champ_bant` — Vietnamese B2B/SME Inbound Lead Qualification (`VN-CHAMP-BANT`)
9. 8 công cụ phiếu (`phieu_cua_toi`, `nhan_phieu`, `binh_luan`, `doi_trang_thai`, `nop_ket_qua`, `cham_cheo`,
   `tao_viec_con`, `dan_link_van_hanh`) — đoạn chat của vai đổi phiếu trong bảng; vai lấy từ `ma_phien` (sổ phiên)
10. `bat_tat_vai` — chỉ CEO: bật, tắt một vai module trong giới hạn của `ai_office.doi_hinh`
11. `ghi_lenh_chu`, `lam_theo_lenh`, `mo_lai_chrome` — chỉ CEO: làm theo lệnh đã xác minh của chủ (`ai_office.lenh_chu`)
"""

from __future__ import annotations

import json
import math
import os
import sys
from pathlib import Path
from typing import Any

from .channel_outbox import ChannelOutboxPoller
from .cong_cu_phieu import CONG_CU_PHIEU, MCP_CONG_CU_PHIEU, chay_cong_cu
from .doi_hinh import CONG_CU_BAT_TAT_VAI, MCP_DOI_HINH, bat_tat_vai
from . import loi_chu, so_loi
from .ban_giao_ca import MO_TA_VIEC_MO
from .lenh_chu import CONG_CU_LENH_CHU, MCP_LENH_CHU, chay_cong_cu_lenh_chu, tam_dong
from .copy_qa import verify_vietnamese_copy
from .desktop_bridge import (
    TRUC_BAN_ROLE,
    bridge_status,
    format_instruction_for_claude,
    post_reply,
    read_truc_ban_state,
    register_session,
    session_tree,
    touch_heartbeat,
    wait_for_instruction,
)
from .memory_store import OfficeMemoryStore, mo_hinh_cho_doan_chat
from .web_interview import (
    TOPIC_SLUGS,
    create_proposal,
    interview_snapshot,
    set_topic_progress,
)
from .sales_enablement import score_vn_champ_bant
from .security import sanitize_untrusted_web_content
from .video_pipeline import (
    resolve_engine_root,
    video_check_env,
    video_lint_prompt,
    video_qa_delivery,
)
from .wiki_sync import approve_canonical_wiki_page
from .version import ENGINE_VERSION

MCP_TOOLS_V3: list[dict[str, Any]] = [
    {
        "name": "office_brief",
        "description": "Lấy bản tóm tắt đầu ca (bàn giao phiên trước, luật CEO đã dạy, sự thật ghim đang hiệu lực).",
        "inputSchema": {
            "type": "object",
            "properties": {"department": {"type": "string", "default": "global"}},
        },
    },
    {
        "name": "memory_remember",
        "description": (
            "Lưu sự kiện, bảng giá, thông số chiến dịch vào bộ nhớ đa thời gian v3.0 (NFC + Redact Secrets + "
            "sqlite-vec E5-Small + Obsidian Wiki). Truyền `subject_key` để tự động đóng hiệu lực bản cũ (`superseded`). Có "
            "`source_ref` (link, tệp) mới được coi là đã kiểm. Lời chủ chốt thì CEO dùng `ghi_loi_chu`."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["title", "content"],
            "properties": {
                "title": {"type": "string"},
                "content": {"type": "string"},
                "department": {"type": "string", "default": "global"},
                "category": {"type": "string", "default": "fact"},
                "subject_key": {"type": "string"},
                "tags": {"type": "array", "items": {"type": "string"}},
                "source_ref": {"type": "string"},
                "valid_from": {"type": "string"},
                "valid_until": {"type": "string"},
                "pinned": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "memory_recall",
        "description": (
            "Tìm kiếm bộ nhớ tiếng Việt lai (VN-FTS5 chữ đ/Đ + Neural E5-Small INT8 ONNX + từ ghép 2 âm tiết + "
            "truy vấn ngược dòng thời gian qua `as_of='YYYY-MM-DD'`)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["query"],
            "properties": {
                "query": {"type": "string"},
                "department": {"type": "string"},
                "strict_department": {"type": "boolean", "default": False},
                "as_of": {"type": "string"},
                "limit": {"type": "integer", "default": 8},
                "include_history": {"type": "boolean", "default": False},
                "verified_only": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "learn_from_feedback",
        "description": "Huấn luyện nhân sự AI từ bản sửa bài của CEO (Cổng tin cậy N >= 2 chống học vẹt).",
        "inputSchema": {
            "type": "object",
            "required": ["department", "rule_summary"],
            "properties": {
                "department": {"type": "string"},
                "rule_summary": {"type": "string"},
                "pattern_key": {"type": "string"},
                "wrong_pattern": {"type": "string"},
                "right_pattern": {"type": "string"},
                "ai_draft": {"type": "string"},
                "ceo_final": {"type": "string"},
                "force_promote": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "save_handoff",
        "description": (
            "Lưu bàn giao cuối phiên & cập nhật `ops/STATE.md`. Mỗi khách hay phiếu còn dở là một dòng trong `viec_mo`: việc gì, của "
            "ai, mã chép đủ, hạn theo giờ Việt Nam. Kết quả có `can_sua` thì sửa rồi gọi lại."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["department", "working_on", "next_steps"],
            "properties": {
                "department": {"type": "string"},
                "working_on": {"type": "string"},
                "completed": {"type": "string"},
                "blocked_by": {"type": "string"},
                "next_steps": {"type": "string"},
                "viec_mo": MO_TA_VIEC_MO,
            },
        },
    },
    {
        "name": "verify_vietnamese_copy",
        "description": "Chấm điểm tự động bài viết tiếng Việt: bắt văn mẫu AI, nhịp thở video ngắn, NĐ 38/2021 & thiếu [FACT-xxx].",
        "inputSchema": {
            "type": "object",
            "required": ["text"],
            "properties": {
                "text": {"type": "string"},
                "content_format": {
                    "type": "string",
                    "enum": ["general", "short_video", "ads", "seo_geo"],
                    "default": "general",
                },
                "require_citations_for_numbers": {"type": "boolean", "default": True},
            },
        },
    },
    {
        "name": "sanitize_web_content",
        "description": "Khử Prompt Injection (CSS ẩn, comment HTML, Unicode Tags U+E0000, ảnh rò rỉ dữ liệu) từ trang web bên ngoài.",
        "inputSchema": {
            "type": "object",
            "required": ["raw_html_or_text"],
            "properties": {"raw_html_or_text": {"type": "string"}},
        },
    },
    {
        "name": "score_lead_vn_champ_bant",
        "description": "Chấm điểm phân loại khách hàng tiềm năng Inbound (VN-CHAMP-BANT 0..100 điểm & SLA).",
        "inputSchema": {
            "type": "object",
            "required": ["has_specific_operational_pain", "urgency_days", "buyer_role", "budget_fit_confirmed"],
            "properties": {
                "has_specific_operational_pain": {"type": "boolean"},
                "urgency_days": {"type": "integer"},
                "buyer_role": {"type": "string"},
                "budget_fit_confirmed": {"type": "boolean"},
                "vat_invoice_required": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "approve_wiki_page",
        "description": (
            "Duyệt 1 trong 13 trang Wiki chuẩn (`wiki/*.md`): chuyển trạng thái sang ĐÃ DUYỆT, "
            "ghi lịch sử duyệt, nâng bản ghi `office_brain.db` lên VERIFIED và cập nhật `CURRENT_RULES.md`."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["page_name"],
            "properties": {
                "page_name": {"type": "string"},
                "approver": {"type": "string", "default": "CEO"},
                "note": {"type": "string", "default": ""},
            },
        },
    },
    {
        "name": "dang_bai_luot",
        "description": (
            "Vai Đăng bài: lấy các bài trong lượt hẹn giờ đang mở (mã bài, mã băm, giờ đăng, ngày/giờ/phút, loại ảnh hay "
            "thước phim, chú thích nguyên văn, đường dẫn tệp tuyệt đối, có AI hay không). Mỗi bài có tep_chi_tiet: mỗi tệp "
            "gồm duong, sha256, co (byte), phan (tệp lớn hơn 9,5 MB: các phần chia sẵn theo thứ tự, gắn lần lượt mỗi phần một "
            "lần file_upload) và doan_ghep (đoạn mã ghép đã duyệt cho đúng tệp đó, chạy nguyên văn; tệp nhỏ thì phan rỗng, "
            "doan_ghep null). Không có lượt thì trả bai rỗng kèm ly_do; bài không chuẩn bị được phần nằm trong bo_qua."
        ),
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "dang_bai_kiem",
        "description": (
            "Vai Đăng bài: kiểm một bài có được hẹn giờ ngay lúc này không (chưa tạm dừng, không có cảnh báo Facebook, "
            "nằm trong lượt, chủ đã đồng ý đúng mã băm, đủ dòng AI, mỗi tệp không quá 300 MB và tệp lớn hơn 9,5 MB có đuôi "
            "mp4, mov, jpg, jpeg, png hoặc webp, còn ít nhất 20 phút, chưa hẹn trước đó). "
            "Trả duoc_dang và ly_do."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["ma_bai", "ma_bam"],
            "properties": {"ma_bai": {"type": "string"}, "ma_bam": {"type": "string"}},
        },
    },
    {
        "name": "dang_bai_ghi_so",
        "description": (
            "Vai Đăng bài: ghi kết quả vào sổ đăng bài. trang_thai: dang_hen (giữ chỗ ngay trước khi bấm Schedule), da_hen, da_len (kèm link facebook), loi hoặc gui_chu_tu_dang "
            "(hai trạng thái sau cũng báo người cài đặt), go_khoi_lich (đã chuyển bài hẹn về bản nháp khi chủ bấm Gỡ khỏi lịch). Chỉ ghi được cho bài chủ đã đồng ý đúng mã băm; chỉ vai Đăng bài gọi được."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["ma_bai", "ma_bam", "trang_thai"],
            "properties": {
                "ma_bai": {"type": "string"},
                "ma_bam": {"type": "string"},
                "trang_thai": {"type": "string", "enum": ["dang_hen", "da_hen", "da_len", "loi", "gui_chu_tu_dang", "go_khoi_lich"]},
                "gio_dang": {"type": "string", "default": ""},
                "link": {"type": "string", "default": ""},
                "ghi_chu": {"type": "string", "default": ""},
            },
        },
    },
    {
        "name": "dang_bai_go_kiem",
        "description": (
            "Vai Đăng bài: kiểm chủ có thật sự muốn gỡ một bài đang hẹn khỏi lịch Facebook không, đọc từ sổ duyệt (chủ bấm "
            "Gỡ khỏi lịch trên trang quản trị, hoặc đang tạm dừng). Trả duoc_go, ly_do, giờ đăng (ngay, gio, phut) và "
            "dong_dau của chú thích để tìm đúng bài trong Đã lên lịch."
        ),
        "inputSchema": {"type": "object", "required": ["ma_bai"], "properties": {"ma_bai": {"type": "string"}}},
    },
    {
        "name": "dang_bai_canh_bao",
        "description": (
            "Vai Đăng bài: Facebook hiện cảnh báo hay trang kiểm tra bảo mật. Ghi cảnh báo, đèn trạng thái đỏ và dừng đăng bài "
            "nghỉ 6 giờ, lặp lại trong 7 ngày thì 24 giờ, từ lần thứ ba thì 72 giờ. Trả het_han và gio_nghi."
        ),
        "inputSchema": {"type": "object", "required": ["ly_do"], "properties": {"ly_do": {"type": "string"}}},
    },
    {
        "name": "them_bai_le",
        "description": (
            "CEO hoặc trưởng phòng: đưa MỘT bài Fanpage lẻ (ngoài kế hoạch tuần, ví dụ bài của một gói đăng) vào lô tuần "
            "để chủ thấy trên thẻ Tuần này. Đây không phải lời duyệt: chủ vẫn phải bấm Đồng ý trên thẻ Tuần này (lời đồng "
            "ý gắn đúng nội dung bài) thì máy mới hẹn giờ. Không mở phiếu can_chu_duyet, không ghi đề xuất vào "
            "ops/DECISIONS.md cho bài. gio_dang: ISO có múi giờ hoặc 'YYYY-MM-DD HH:MM' (giờ Việt Nam), sau lúc gọi ít "
            "nhất 30 phút. tep: đường dẫn trong thư mục công ty, hoặc đường dẫn tuyệt đối trong Desktop, Videos, "
            "Pictures, Music, Downloads, Documents của máy (không lấy thư mục ẩn); chỉ hình hoặc một video; tệp được "
            "chép vào campaigns/tuan-<thứ Hai>/<mã bài>/. Bài có AI mà chú thích thiếu dòng 'Video có sử dụng AI' thì "
            "tự thêm. Video quá 9,5 MB vẫn vào lô kèm canh_bao (đường đăng qua Chrome chưa tải được, không tự nén). "
            "Không sửa bài nào đã có trong lô; gọi lại cùng ma_phieu và gio_dang thì trả bài cũ. Trả ok, ma_bai, tuan, "
            "tep, canh_bao, loi và cau_cho_chu (câu báo chủ)."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["gio_dang", "loai", "chu_thich", "tep", "vi_sao", "co_ai", "co_nguoi_ai", "ma_phieu"],
            "properties": {
                "gio_dang": {"type": "string"},
                "loai": {"type": "string", "description": "Ví dụ video-lai, anh-san-pham, video-meo"},
                "chu_thich": {"type": "string", "description": "Nguyên văn chú thích đăng (đã qua verify_vietnamese_copy)"},
                "tep": {"type": "array", "items": {"type": "string"}},
                "vi_sao": {"type": "string", "description": "Một câu \"Vì sao có bài này\", nêu căn cứ (phiếu, gói đăng)"},
                "co_ai": {"type": "boolean"},
                "co_nguoi_ai": {"type": "boolean", "description": "Có người do AI tạo: bài luôn xếp màu đỏ"},
                "ma_phieu": {"type": "string", "description": "Mã phiếu thật đã làm ra bài, ví dụ 261210-04a"},
                "mau": {"type": "string", "enum": ["xanh", "vang", "do"], "default": "vang"},
            },
        },
    },
    {
        "name": "video_check_env",
        "description": (
            "Kiểm tra môi trường sản xuất video Autovideo (Python, Node.js/Remotion, FFmpeg/ffprobe, "
            "numpy, OpenCV Haar, faster-whisper, edge-tts, dung lượng ổ đĩa). scope='khung-doc' chỉ kiểm đường "
            "dựng video khung dọc của vai Sản xuất video; trial=true dựng thử 3 giây và đọc thử một câu. "
            "missing_parts là tên phần của bộ cài VanPhongAI còn thiếu: báo phiếu KẸT THIEU_CONG_CU, "
            "không đưa lệnh cài cho chủ."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "strict": {"type": "boolean", "default": False},
                "scope": {"type": "string", "enum": ["day-du", "khung-doc", "flow"], "default": "day-du"},
                "trial": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "video_lint_prompt",
        "description": (
            "Rà prompt ảnh Autovideo (từ cấm kiểu quảng cáo, tỉ lệ khung, khối nước ảnh, giữ mặt, "
            "giới hạn ký tự) qua `kiem_prompt_anh.py`."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["prompt_file"],
            "properties": {
                "prompt_file": {"type": "string"},
                "max_chars": {"type": "integer", "default": 3700},
                "strict": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "video_qa_delivery",
        "description": (
            "Nghiệm thu kỹ thuật video bản giao MP4 (độ phân giải, fps, độ lớn LUFS, khung đen, "
            "đứng hình, tiếng lặng, lệch tiếng-hình, faststart) qua `kiem_ban_giao.py`."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["mp4_path"],
            "properties": {
                "mp4_path": {"type": "string"},
                "resolution": {"type": "string", "default": "1080x1920"},
                "fps": {"type": "number", "default": 24},
                "check_correlation": {"type": "boolean", "default": False},
                "strict": {"type": "boolean", "default": False},
            },
        },
    },
    {
        "name": "nhan_lenh_web",
        "description": (
            "Trực ban: lấy lệnh kế tiếp chủ gửi từ trang web (chờ tối đa `cho_toi_da_giay`, mặc định 20, tối đa 50). "
            "Dùng giữa một lượt dài để kiểm tra lệnh mới; khi rảnh, hook Stop tự đánh thức phiên."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"cho_toi_da_giay": {"type": "integer", "default": 20, "minimum": 0, "maximum": 50}},
        },
    },
    {
        "name": "tra_loi_web",
        "description": (
            "Trực ban: gửi kết quả/câu trả lời về trang web. `loai`: tra_loi | de_xuat (thẻ chờ chủ duyệt) | "
            "tien_do | loi | hoan_tat. Luôn truyền `inbox_id` của lệnh đang xử lý."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["noi_dung"],
            "properties": {
                "noi_dung": {"type": "string"},
                "inbox_id": {"type": "integer"},
                "loai": {
                    "type": "string",
                    "default": "tra_loi",
                    "enum": ["tra_loi", "de_xuat", "tien_do", "loi", "hoan_tat"],
                },
                "du_lieu": {"type": "object", "description": "Dữ liệu có cấu trúc kèm theo (ví dụ nội dung đề xuất)."},
            },
        },
    },
    {
        "name": "tuc_truc",
        "description": "Trực ban: báo vẫn đang trực (cập nhật nhịp tim cho web). Gọi khi hook nhắc giữ phiên.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "dang_ky_phien",
        "description": (
            "Ghi một phiên Claude Desktop (local_…) vào cây phiên của web VÀ vào dòng của vai trong ops/so-phien.md "
            "(tên, phòng, bộ não, ĐANG DÙNG/CHỜ GỌI lấy theo ops/bots.md; địa chỉ cũ của vai tự sang bảng lưu trữ). "
            "Gọi ngay sau start_session (`phien_cha` là local_… của phiên mở nó) và khi đoạn chat nhận vai (kèm `ma_phien`). "
            "Không sửa tay ops/so-phien.md: nhiều đoạn chat sửa cùng lúc sẽ ghi đè nhau."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["local_id", "vai"],
            "properties": {
                "local_id": {"type": "string"},
                "vai": {"type": "string", "description": "slug vai, ví dụ ceo, leader, nghien-cuu"},
                "tieu_de": {"type": "string"},
                "phien_cha": {"type": "string"},
                "ma_phien": {"type": "string", "description": "Mã phiên này do hook in ra; chỉ đoạn chat đó tự biết"},
                "trang_thai": {"type": "string", "enum": ["ĐANG DÙNG", "CHỜ GỌI", "NGHỈ"]},
            },
        },
    },
    {
        "name": "mo_doi",
        "description": (
            "Kế hoạch mở đội theo cây: phòng ngang hàng CEO, agent nhỏ nằm trong phòng. Gọi không tham số: trả các phòng còn "
            "phải mở, chia theo đợt để không vượt số đoạn chat app cho chạy cùng lúc, kèm sẵn title, prompt, background và "
            "bộ não cho từng start_session. Gọi với cho_vai: đứng chờ các đoạn chat đó chạy xong lượt đầu rồi trả về."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {
                "cho_vai": {"type": "array", "items": {"type": "string"}, "description": "slug các vai vừa mở cần chờ"},
                "cho_toi_da_giay": {"type": "integer", "minimum": 0, "maximum": 50, "default": 50},
            },
        },
    },
    {
        "name": "trang_thai_truc_ban",
        "description": "Xem trạng thái cầu nối web: Trực ban online?, số lệnh đang chờ, cây phiên đã đăng ký.",
        "inputSchema": {"type": "object", "properties": {}},
    },
    {
        "name": "phong_van_trang_thai",
        "description": (
            "Phỏng vấn khởi tạo trên web: xem 6 chủ đề + tổng kết đang ở trạng thái nào (chua / dang_hoi / "
            "cho_duyet / da_duyet), các đề xuất (kèm dữ liệu chủ đã duyệt) và các tin nhắn gần nhất."
        ),
        "inputSchema": {
            "type": "object",
            "properties": {"so_tin": {"type": "integer", "minimum": 0, "maximum": 100, "default": 20}},
        },
    },
    {
        "name": "phong_van_tien_do",
        "description": (
            "Báo web đang hỏi chủ đề nào (thanh tiến độ). Chỉ được đặt 'dang_hoi' hoặc 'chua'; "
            "'cho_duyet' tự có khi gửi đề xuất, 'da_duyet' chỉ do chủ bấm trên web."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["chu_de"],
            "properties": {
                "chu_de": {"type": "string", "enum": list(TOPIC_SLUGS)},
                "trang_thai": {"type": "string", "enum": ["dang_hoi", "chua"], "default": "dang_hoi"},
                "ghi_chu": {"type": "string"},
            },
        },
    },
    {
        "name": "phong_van_de_xuat",
        "description": (
            "Gửi đề xuất của một chủ đề để chủ duyệt trên web (thẻ Duyệt / Yêu cầu sửa / Từ chối). "
            "`noi_dung` là bản chủ đọc, viết lại đúng lời chủ. Với chu_de='tong_ket', `du_lieu` BẮT BUỘC "
            "chỉ gồm các trường của biểu mẫu khảo sát (brand_name, one_line_pitch, industry_template, "
            "main_products, target_customer, why_choose_us, competitors, channels_and_budget, goal_90_days, "
            "taboo_and_rules, working_preferences: chuỗi; enabled_modules: danh sách slug vai module); "
            "khi chủ duyệt, máy chủ tự ghi hồ sơ, wiki nháp và bật vai."
        ),
        "inputSchema": {
            "type": "object",
            "required": ["chu_de", "noi_dung"],
            "properties": {
                "chu_de": {"type": "string", "enum": list(TOPIC_SLUGS)},
                "tieu_de": {"type": "string"},
                "noi_dung": {"type": "string"},
                "du_lieu": {"type": "object", "description": "Dữ liệu có cấu trúc của đề xuất."},
                "inbox_id": {"type": "integer", "description": "Lệnh web đang trả lời."},
            },
        },
    },
]
# Tám công cụ phiếu: bảng là nguồn duy nhất, đoạn chat của vai đổi phiếu bằng các công cụ này (không ghi tasks/).
MCP_TOOLS_V3 += MCP_CONG_CU_PHIEU
MCP_TOOLS_V3 += MCP_DOI_HINH
MCP_TOOLS_V3 += MCP_LENH_CHU
MCP_TOOLS_V3.append(loi_chu.MCP_CONG_CU)
MCP_TOOLS_V3.append(so_loi.MCP_CONG_CU)

_OPS_CUA_TIEN_TRINH: tuple[OfficeMemoryStore, Any] | None = None


def _ops(store: OfficeMemoryStore) -> Any:
    """`OfficeOperationsEngine` dùng chung cho cả tiến trình MCP: dựng ở lần gọi công cụ phiếu đầu, rồi dùng lại."""
    global _OPS_CUA_TIEN_TRINH
    if _OPS_CUA_TIEN_TRINH is None or _OPS_CUA_TIEN_TRINH[0] is not store:
        from .office_ops import OfficeOperationsEngine

        _OPS_CUA_TIEN_TRINH = (store, OfficeOperationsEngine(store))
    return _OPS_CUA_TIEN_TRINH[1]


def _resolve_mcp_path(store: OfficeMemoryStore, raw_path: str) -> Path:
    office_root = Path(store.office_root).expanduser().resolve()
    p = Path(str(raw_path)).expanduser()
    if not p.is_absolute():
        p = office_root / p
    resolved = p.resolve()
    if not resolved.is_relative_to(office_root):
        raise ValueError(f"Path escapes active workspace root: {raw_path!r}")
    return resolved


def dispatch_tool(store: OfficeMemoryStore, name: str, args: dict[str, Any]) -> Any:
    if name == "office_brief":
        return {"brief": store.build_startup_brief(department=args.get("department", "global"))}
    if name == "memory_remember":
        khoa = str(args.get("subject_key") or "").strip().lower()
        if khoa.startswith((loi_chu.DAU_KHOA, "wiki:")) or str(args.get("category") or "").strip().lower() == "chu_chot":
            return {"ok": False, "error": (
                "Mục này máy tự giữ: lời chủ ghi bằng ghi_loi_chu (CEO), trang sổ tay sửa thẳng trong wiki/. "
                "Điều bạn tự thấy thì đặt subject_key khác."
            )}
        return store.remember(
            # Nhãn "đã duyệt" cần căn cứ mở lại được. Không ghi nguồn thì là điều AI tự thấy.
            confidence_tier="VERIFIED" if str(args.get("source_ref") or "").strip() else "HYPOTHESIS",
            title=args["title"],
            content=args["content"],
            department=args.get("department", "global"),
            category=args.get("category", "fact"),
            subject_key=args.get("subject_key"),
            tags=args.get("tags"),
            source_ref=args.get("source_ref"),
            valid_from=args.get("valid_from"),
            valid_until=args.get("valid_until"),
            pinned=bool(args.get("pinned", False)),
        )
    if name == "memory_recall":
        return store.recall(
            query=args["query"],
            department=args.get("department"),
            strict_department=bool(args.get("strict_department", False)),
            as_of=args.get("as_of"),
            limit=int(args.get("limit", 8)),
            include_history=bool(args.get("include_history", False)),
            verified_only=bool(args.get("verified_only", False)),
        )
    if name == "learn_from_feedback":
        return store.learn_from_feedback(
            department=args["department"],
            rule_summary=args["rule_summary"],
            pattern_key=args.get("pattern_key"),
            wrong_pattern=args.get("wrong_pattern"),
            right_pattern=args.get("right_pattern"),
            ai_draft=args.get("ai_draft"),
            ceo_final=args.get("ceo_final"),
            force_promote=bool(args.get("force_promote", False)),
        )
    if name == "save_handoff":
        return store.save_handoff(
            department=args["department"],
            working_on=args["working_on"],
            next_steps=args["next_steps"],
            completed=args.get("completed", ""),
            blocked_by=args.get("blocked_by", "Không có"),
            viec_mo=args.get("viec_mo"),
        )
    if name == "verify_vietnamese_copy":
        return verify_vietnamese_copy(
            args["text"],
            content_format=args.get("content_format", "general"),
            require_citations_for_numbers=bool(args.get("require_citations_for_numbers", True)),
        )
    if name == "sanitize_web_content":
        return sanitize_untrusted_web_content(args["raw_html_or_text"])
    if name == "score_lead_vn_champ_bant":
        return score_vn_champ_bant(
            has_specific_operational_pain=bool(args["has_specific_operational_pain"]),
            urgency_days=int(args["urgency_days"]),
            buyer_role=str(args["buyer_role"]),
            budget_fit_confirmed=bool(args["budget_fit_confirmed"]),
            vat_invoice_required=bool(args.get("vat_invoice_required", False)),
        )
    if name == "approve_wiki_page":
        return approve_canonical_wiki_page(
            store,
            str(args["page_name"]),
            approver=str(args.get("approver") or "CEO"),
            note=str(args.get("note") or ""),
        )
    if name == "video_check_env":
        try:
            return video_check_env(
                engine_root=resolve_engine_root(store.office_root),
                strict=bool(args.get("strict", False)),
                scope=str(args.get("scope") or "day-du"),
                trial=bool(args.get("trial", False)),
            )
        except (FileNotFoundError, ValueError, OSError) as exc:
            return {"ok": False, "error": str(exc)}
    if name == "video_lint_prompt":
        raw_prompt = str(args.get("prompt_file") or "").strip()
        if not raw_prompt:
            return {"ok": False, "error": "Missing required argument: prompt_file"}
        try:
            prompt_path = _resolve_mcp_path(store, raw_prompt)
            raw_max = args.get("max_chars")
            if raw_max is None:
                parsed_max = 3700
            elif isinstance(raw_max, bool):
                raise ValueError(f"Invalid max_chars {raw_max!r}; expected positive finite integer.")
            elif isinstance(raw_max, float):
                if not math.isfinite(raw_max) or not raw_max.is_integer() or raw_max <= 0:
                    raise ValueError(f"Invalid max_chars {raw_max!r}; expected positive finite integer.")
                parsed_max = int(raw_max)
            else:
                parsed_max = int(raw_max)
                if parsed_max <= 0:
                    raise ValueError(f"Invalid max_chars {raw_max!r}; expected positive finite integer.")
            return video_lint_prompt(
                prompt_path,
                max_chars=parsed_max,
                strict=bool(args.get("strict", False)),
                engine_root=resolve_engine_root(store.office_root),
            )
        except (FileNotFoundError, ValueError, TypeError, OverflowError, OSError) as exc:
            return {"ok": False, "prompt_file": raw_prompt, "error": str(exc)}
    if name == "video_qa_delivery":
        raw_mp4 = str(args.get("mp4_path") or "").strip()
        if not raw_mp4:
            return {"ok": False, "error": "Missing required argument: mp4_path"}
        try:
            mp4_path = _resolve_mcp_path(store, raw_mp4)
            raw_res = args.get("resolution")
            raw_fps = args.get("fps")
            if raw_fps is None:
                parsed_fps: float | int = 24
            elif isinstance(raw_fps, bool):
                raise ValueError(f"Invalid fps {raw_fps!r}; expected positive finite number.")
            else:
                parsed_fps = float(raw_fps)
                if not math.isfinite(parsed_fps) or parsed_fps <= 0:
                    raise ValueError(f"Invalid fps {raw_fps!r}; expected positive finite number.")
            return video_qa_delivery(
                mp4_path,
                resolution=str(raw_res) if raw_res is not None else "1080x1920",
                fps=parsed_fps,
                check_correlation=bool(args.get("check_correlation", False)),
                strict=bool(args.get("strict", False)),
                engine_root=resolve_engine_root(store.office_root),
            )
        except (FileNotFoundError, ValueError, TypeError, OverflowError, OSError) as exc:
            return {"ok": False, "mp4_path": raw_mp4, "error": str(exc)}
    if name in ("dang_bai_luot", "dang_bai_kiem", "dang_bai_ghi_so", "dang_bai_canh_bao", "dang_bai_go_kiem"):
        from . import dang_bai_cong_cu as _db

        root = Path(store.office_root)
        if name == "dang_bai_luot":
            return _db.dang_bai_luot(root, store.conn)
        if name == "dang_bai_kiem":
            return _db.dang_bai_kiem(root, store.conn, str(args["ma_bai"]), str(args["ma_bam"]))
        if name == "dang_bai_go_kiem":
            return _db.dang_bai_go_kiem(root, store.conn, str(args["ma_bai"]))
        if name == "dang_bai_ghi_so":
            return _db.dang_bai_ghi_so(
                store.conn,
                str(args["ma_bai"]),
                str(args["ma_bam"]),
                str(args["trang_thai"]),
                str(args.get("gio_dang") or ""),
                str(args.get("link") or ""),
                str(args.get("ghi_chu") or ""),
                root=root,
            )
        return _db.dang_bai_canh_bao(root, str(args["ly_do"]))
    if name == "them_bai_le":
        from . import bai_le as _bl
        from .bai_tuan import _co_ai, _co_nguoi_ai

        tep = args.get("tep")
        if isinstance(tep, str):
            tep = [tep]
        return _bl.them_bai_le(
            Path(store.office_root),
            gio_dang=str(args.get("gio_dang") or ""),
            loai=str(args.get("loai") or ""),
            chu_thich=str(args.get("chu_thich") or ""),
            tep_nguon=[str(t) for t in (tep if isinstance(tep, list) else [])],
            vi_sao=str(args.get("vi_sao") or ""),
            co_ai=_co_ai(args.get("co_ai")),
            co_nguoi_ai=_co_nguoi_ai(args.get("co_nguoi_ai")),
            ma_phieu=str(args.get("ma_phieu") or ""),
            mau=str(args.get("mau") or _bl.MAU_MAC_DINH),
            conn=store.conn,
        )
    from .quang_cao.mcp_tools import QC_TOOL_NAMES

    if name in QC_TOOL_NAMES:
        from . import so_duyet as _so_duyet
        from .quang_cao.mcp_tools import dispatch_qc_tool

        return dispatch_qc_tool(store.conn, name, args, _so_duyet.bay_gio())
    if name in DESKTOP_BRIDGE_TOOLS:
        return _dispatch_desktop_bridge(store, name, args)
    if name in CONG_CU_PHIEU:
        return chay_cong_cu(_ops(store), name, args)
    if name == CONG_CU_BAT_TAT_VAI:
        return bat_tat_vai(_ops(store), args)
    if name == loi_chu.CONG_CU:
        return loi_chu.chay_cong_cu(_ops(store), args)
    if name == so_loi.CONG_CU:
        return so_loi.chay_cong_cu(_ops(store), args)
    if name in CONG_CU_LENH_CHU:
        return chay_cong_cu_lenh_chu(_ops(store), name, args)
    raise ValueError(f"Unknown MCP tool: {name}")


def run_stdio_server(
    store: OfficeMemoryStore | None = None,
    *,
    enable_background_poller: bool = True,
) -> None:
    for stream in (sys.stdin, sys.stdout):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:  # noqa: BLE001
                pass

    owns_store = store is None
    if store is None:
        raw_root = os.environ.get("AI_OFFICE_ROOT", "").strip()
        root = Path(raw_root or Path(__file__).resolve().parents[2]).expanduser().resolve()
        mem_store = OfficeMemoryStore(
            db_path=root / ".memory" / "office_brain.db",
            office_root=root,
            embedder=mo_hinh_cho_doan_chat(root),
        )
    else:
        mem_store = store

    poller = ChannelOutboxPoller(db_path=mem_store.db_path_str)
    # Channel push only reaches sessions launched with `--channels` (CLI). In Claude Desktop the
    # notification is silently dropped while the row is marked delivered, losing web instructions;
    # there the Trực ban Stop hook (`truc_ban_hook`) claims the queue instead. Opt in explicitly.
    channel_push = os.environ.get("AI_OFFICE_CHANNEL_PUSH", "").strip() == "1"
    enable_background_poller = enable_background_poller and channel_push
    try:
        for raw_line in sys.stdin:
            line = raw_line.strip()
            if not line:
                continue
            try:
                msg = json.loads(line)
            except json.JSONDecodeError:
                continue

            msg_id = msg.get("id")
            method = msg.get("method", "")
            if msg_id is None:
                if method == "notifications/initialized":
                    poller.mark_initialized()
                    if channel_push:
                        poller.drain_once()
                    if enable_background_poller and poller.is_ready():
                        poller.start_background()
                continue

            post_drain = False
            try:
                if method == "initialize":
                    result = {
                        "protocolVersion": "2024-11-05",
                        "capabilities": {
                            "tools": {},
                            "experimental": {"claude/channel": {}},
                        },
                        "serverInfo": {
                            "name": "ai-office-memory",
                            "version": ENGINE_VERSION,
                            "neuralVecEnabled": mem_store.vec_enabled,
                        },
                    }
                elif method == "ping":
                    result = {}
                elif method == "tools/list":
                    from .quang_cao.mcp_tools import QC_TOOLS

                    result = {"tools": MCP_TOOLS_V3 + QC_TOOLS}
                elif method == "tools/call":
                    params = msg.get("params", {}) or {}
                    tool_name = params.get("name", "")
                    tool_args = params.get("arguments", {}) or {}
                    if tool_name == "office_brief" and isinstance(tool_args, dict):
                        poller.bind_department(tool_args.get("department"))
                        post_drain = True
                    out = dispatch_tool(mem_store, tool_name, tool_args)
                    result = {
                        "content": [{"type": "text", "text": json.dumps(out, ensure_ascii=False, indent=2)}],
                        "isError": bool(isinstance(out, dict) and out.get("ok") is False),
                    }
                else:
                    poller.write_jsonrpc_line(
                        {
                            "jsonrpc": "2.0",
                            "id": msg_id,
                            "error": {"code": -32601, "message": f"Method not found: {method}"},
                        }
                    )
                    continue
                response = {"jsonrpc": "2.0", "id": msg_id, "result": result}
            except Exception as exc:  # noqa: BLE001
                response = {"jsonrpc": "2.0", "id": msg_id, "error": {"code": -32000, "message": str(exc)}}

            poller.write_jsonrpc_line(response)
            if post_drain:
                if channel_push:
                    poller.drain_once()
                if enable_background_poller and poller.is_ready():
                    poller.start_background()
    finally:
        poller.stop()
        if owns_store:
            mem_store.close()


DESKTOP_BRIDGE_TOOLS = frozenset(
    {
        "nhan_lenh_web",
        "tra_loi_web",
        "tuc_truc",
        "dang_ky_phien",
        "trang_thai_truc_ban",
        "mo_doi",
        "phong_van_trang_thai",
        "phong_van_tien_do",
        "phong_van_de_xuat",
    }
)


def _duty_session_id(store: OfficeMemoryStore) -> str:
    return str(read_truc_ban_state(Path(store.office_root)).get("session_id") or "mcp")


def _dispatch_desktop_bridge(store: OfficeMemoryStore, name: str, args: dict[str, Any]) -> Any:
    sid = _duty_session_id(store)
    if name == "nhan_lenh_web":
        try:
            wait_s = max(0, min(int(args.get("cho_toi_da_giay", 20)), 50))
        except (TypeError, ValueError):
            wait_s = 20
        item = wait_for_instruction(store.db_path_str, session_id=sid, timeout_s=float(wait_s))
        if item is None:
            return {"ok": True, "co_lenh": False}
        tam_dong(store.conn, sid)
        return {"ok": True, "co_lenh": True, "inbox_id": item["id"], "lenh": format_instruction_for_claude(item)}
    if name == "tra_loi_web":
        meta = args.get("du_lieu") if isinstance(args.get("du_lieu"), dict) else {}
        try:
            reply_id = post_reply(
                store.conn,
                content=str(args.get("noi_dung") or ""),
                inbox_id=args.get("inbox_id"),
                kind=str(args.get("loai") or "tra_loi"),
                session_id=sid,
                meta=meta,
            )
        except (TypeError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        touch_heartbeat(store.db_path_str, session_id=sid, role=TRUC_BAN_ROLE, state="dang_lam", detail="tra loi web")
        return {"ok": True, "reply_id": reply_id}
    if name == "tuc_truc":
        touch_heartbeat(store.db_path_str, session_id=sid, role=TRUC_BAN_ROLE, state="cho_lenh", detail="tuc truc")
        return {"ok": True}
    if name == "dang_ky_phien":
        from .ceo_phu import chan_dang_ky

        tu_choi = chan_dang_ky(
            Path(store.office_root), vai=str(args.get("vai") or ""), local_id=str(args.get("local_id") or ""),
            ma_phien=str(args.get("ma_phien") or ""),
        )
        if tu_choi:
            return {"ok": False, "error": tu_choi}
        try:
            res = register_session(
                store.conn,
                local_id=str(args.get("local_id") or ""),
                role_slug=str(args.get("vai") or ""),
                title=str(args.get("tieu_de") or ""),
                parent_local_id=args.get("phien_cha"),
            )
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        from .ghi_so_phien import ghi_dong

        try:
            res["so_phien"] = ghi_dong(
                Path(store.office_root),
                vai=str(args.get("vai") or ""),
                local_id=str(args.get("local_id") or ""),
                ma_phien=str(args.get("ma_phien") or ""),
                trang_thai=str(args.get("trang_thai") or ""),
            )
        except OSError as exc:
            res["so_phien"] = {"ok": False, "ly_do": f"không ghi được sổ phiên: {exc}"}
        return res
    if name == "mo_doi":
        from .mo_doi import CHO_TOI_DA_S, cho_xong, ke_hoach

        vai = args.get("cho_vai")
        if isinstance(vai, list) and vai:
            try:
                giay = int(args.get("cho_toi_da_giay", CHO_TOI_DA_S))
            except (TypeError, ValueError):
                giay = CHO_TOI_DA_S
            return cho_xong(Path(store.office_root), store.db_path_str, [str(v) for v in vai], toi_da_s=giay)
        return ke_hoach(Path(store.office_root))
    if name == "trang_thai_truc_ban":
        return {"ok": True, **bridge_status(store.conn), "cay_phien": session_tree(store.conn)}
    if name == "phong_van_trang_thai":
        try:
            n_msgs = max(0, min(int(args.get("so_tin", 20)), 100))
        except (TypeError, ValueError):
            n_msgs = 20
        snap = interview_snapshot(store.conn, history_limit=max(1, n_msgs))
        if n_msgs == 0:
            snap["tin_nhan"] = []
        return {"ok": True, **snap}
    if name == "phong_van_tien_do":
        try:
            topic = set_topic_progress(
                store.conn,
                str(args.get("chu_de") or ""),
                str(args.get("trang_thai") or "dang_hoi"),
                str(args.get("ghi_chu") or ""),
            )
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return {"ok": True, "chu_de": topic}
    if name == "phong_van_de_xuat":
        data = args.get("du_lieu") if isinstance(args.get("du_lieu"), dict) else {}
        try:
            proposal = create_proposal(
                store.conn,
                topic=str(args.get("chu_de") or ""),
                title=str(args.get("tieu_de") or ""),
                content=str(args.get("noi_dung") or ""),
                data=data,
                inbox_id=args.get("inbox_id"),
                session_id=sid,
            )
        except (TypeError, ValueError) as exc:
            return {"ok": False, "error": str(exc)}
        touch_heartbeat(store.db_path_str, session_id=sid, role=TRUC_BAN_ROLE, state="dang_lam", detail="de xuat")
        return {"ok": True, "de_xuat_id": proposal["id"], "trang_thai": proposal["trang_thai"]}
    raise ValueError(f"Unknown MCP tool: {name}")


if __name__ == "__main__":
    run_stdio_server()
