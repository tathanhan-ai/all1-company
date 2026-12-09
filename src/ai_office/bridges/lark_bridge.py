"""
Lark Suite Interactive Card 2.0 Red-Lane Approval Bridge (`ai_office.bridges.lark_bridge`)
=========================================================================================
1. `X-Lark-Signature` SHA-256 webhook verification (`timestamp + nonce + encrypt_key + raw_body`).
2. Schema 2.0 Interactive Approval Card builder (`[✅ DUYỆT]`, `[✏️ YÊU CẦU SỬA]`, `[🛑 BÁC BỎ]`).
3. `< 3s` synchronous callback handler locking the card button & atomically updating `ops/DECISIONS.md`.
"""

from __future__ import annotations

import hashlib
import hmac
import time
from pathlib import Path
from typing import Any

from ..security import trang_thai_o_quyet_dinh
from ..text_vn import nfc
from .decision_writer import apply_ceo_decision_to_blackboard


def verify_lark_callback_signature(
    timestamp: str,
    nonce: str,
    encrypt_key: str,
    raw_body: bytes,
    signature: str,
) -> bool:
    payload_bytes = f"{timestamp}{nonce}{encrypt_key}".encode("utf-8") + raw_body
    digest = hashlib.sha256(payload_bytes).hexdigest()
    return hmac.compare_digest(digest, signature.strip())


def build_lark_red_lane_card(
    *,
    decision_id: str,
    department: str,
    proposal: str,
    options: str = "A: DUYỆT / B: YÊU CẦU SỬA / C: BÁC BỎ",
) -> dict[str, Any]:
    did = nfc(decision_id).strip().upper()
    return {
        "schema": "2.0",
        "header": {
            "title": {"tag": "plain_text", "content": f"🔴 PHÊ DUYỆT LÀN ĐỎ: {did}"},
            "template": "red",
        },
        "body": {
            "elements": [
                {
                    "tag": "markdown",
                    "content": (
                        f"**Phòng trình:** `{nfc(department)}`\n"
                        f"**Đề xuất:** {nfc(proposal)}\n"
                        f"**Phương án:** {nfc(options)}"
                    ),
                },
                {
                    "tag": "column_set",
                    "columns": [
                        {
                            "tag": "column",
                            "elements": [
                                {
                                    "tag": "button",
                                    "text": {"tag": "plain_text", "content": "✅ DUYỆT ĐĂNG"},
                                    "type": "primary",
                                    "value": {"decision_id": did, "action": "approve"},
                                }
                            ],
                        },
                        {
                            "tag": "column",
                            "elements": [
                                {
                                    "tag": "button",
                                    "text": {"tag": "plain_text", "content": "✏️ YÊU CẦU SỬA"},
                                    "type": "default",
                                    "value": {"decision_id": did, "action": "revise"},
                                }
                            ],
                        },
                        {
                            "tag": "column",
                            "elements": [
                                {
                                    "tag": "button",
                                    "text": {"tag": "plain_text", "content": "🛑 BÁC BỎ"},
                                    "type": "danger",
                                    "value": {"decision_id": did, "action": "reject"},
                                }
                            ],
                        },
                    ],
                },
            ]
        },
    }


def build_lark_card_instant_response(decision_label: str, actor_name: str, decision_id: str) -> dict[str, Any]:
    now_vn = time.strftime("%H:%M %d/%m/%Y")
    is_approved = trang_thai_o_quyet_dinh(decision_label) == "approved"
    return {
        "toast": {
            "type": "success" if is_approved else "info",
            "content": f"Đã ghi nhận [{decision_label}] cho mã {decision_id}",
        },
        "card": {
            "type": "raw",
            "data": {
                "schema": "2.0",
                "header": {
                    "title": {"tag": "plain_text", "content": f"✅ ĐÃ XỬ LÝ LÀN ĐỎ: {decision_id}"},
                    "template": "green" if is_approved else "orange",
                },
                "body": {
                    "elements": [
                        {
                            "tag": "markdown",
                            "content": (
                                f"**Trạng thái:** `{decision_label}`\n"
                                f"**Người duyệt:** {nfc(actor_name)}\n"
                                f"**Thời điểm:** {now_vn}\n"
                                f"*Đã đồng bộ nguyên tử vào `ops/DECISIONS.md`.*"
                            ),
                        }
                    ]
                },
            },
        },
    }


def handle_lark_card_action(
    callback_event: dict[str, Any],
    *,
    decisions_file: Path,
    allowed_open_ids: set[str] | None = None,
) -> dict[str, Any]:
    operator = callback_event.get("event", {}).get("operator", {}) or callback_event.get("operator", {})
    open_id = str(operator.get("open_id", ""))
    if allowed_open_ids is not None and open_id not in allowed_open_ids:
        return {
            "toast": {"type": "error", "content": "Tài khoản không thuộc danh sách CEO được quyền phê duyệt Làn Đỏ!"}
        }

    action_val = (
        callback_event.get("event", {}).get("action", {}).get("value", {})
        or callback_event.get("action", {}).get("value", {})
    )
    decision_id = str(action_val.get("decision_id", ""))
    act = str(action_val.get("action", ""))
    actor_name = str(operator.get("name") or open_id or "CEO Lark")

    res = apply_ceo_decision_to_blackboard(
        decisions_file,
        decision_id=decision_id,
        action=act,
        actor_name=actor_name,
    )
    if not res.get("ok"):
        return {"toast": {"type": "error", "content": str(res.get("error", "Lỗi cập nhật DECISIONS.md"))}}
    return build_lark_card_instant_response(res["verdict_label"], actor_name, res["decision_id"])
