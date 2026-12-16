"""Phỏng vấn khởi tạo trên web, do Claude (đoạn chat Trực ban) dẫn dắt.

Chủ chat trên trang web → lệnh `web_phong_van` vào hàng đợi Trực ban (xem `desktop_bridge`) → Claude hỏi tiếp
bằng `tra_loi_web`. Khung 6 chủ đề bắt buộc giữ nguyên; Claude tự quyết câu hỏi trong từng chủ đề. Cuối mỗi chủ
đề Claude gửi một **đề xuất** (`phong_van_de_xuat`) để chủ bấm Duyệt / Yêu cầu sửa / Từ chối trên web. Đề xuất
cuối (`tong_ket`) mang đúng các trường của biểu mẫu khảo sát cũ, nên khi chủ duyệt, máy chủ web ghi hồ sơ, wiki
nháp và bật vai bằng đúng đường ghi đã có (`/api/v4/onboarding/brand-survey`).

Trạng thái chủ đề: `chua` → `dang_hoi` (Claude báo) → `cho_duyet` (có đề xuất) → `da_duyet` (chỉ chủ duyệt).
Claude không bao giờ tự đặt `da_duyet`.
"""

from __future__ import annotations

import datetime as dt
import json
import sqlite3
from typing import Any

from .desktop_bridge import (
    MAX_REPLY_CHARS,
    enqueue_web_instruction,
    ensure_desktop_bridge_schema,
    post_reply,
)
from .text_vn import nfc

INTERVIEW_CHANNEL = "phong_van"

# (slug, nhãn, các trường biểu mẫu khảo sát mà chủ đề này lấp)
TOPICS: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("doanh_nghiep", "Doanh nghiệp & kênh bán", ("brand_name", "one_line_pitch", "industry_template")),
    ("san_pham", "Sản phẩm & chính sách", ("main_products",)),
    ("khach_hang", "Khách hàng & khác biệt", ("target_customer", "why_choose_us", "competitors")),
    ("giong_dieu", "Giọng nói & điều cấm", ("taboo_and_rules",)),
    ("kenh_ngan_sach", "Kênh & ngân sách", ("channels_and_budget",)),
    ("muc_tieu", "Mục tiêu 90 ngày & cách báo cáo", ("goal_90_days", "working_preferences")),
)
FINAL_TOPIC = "tong_ket"
FINAL_LABEL = "Tổng kết: hồ sơ & đội hình"
TOPIC_LABELS: dict[str, str] = {slug: label for slug, label, _ in TOPICS} | {FINAL_TOPIC: FINAL_LABEL}
TOPIC_SLUGS: tuple[str, ...] = tuple(slug for slug, _, _ in TOPICS) + (FINAL_TOPIC,)

SURVEY_TEXT_FIELDS: tuple[str, ...] = (
    "industry_template",
    "brand_name",
    "one_line_pitch",
    "target_customer",
    "main_products",
    "why_choose_us",
    "competitors",
    "channels_and_budget",
    "goal_90_days",
    "taboo_and_rules",
    "working_preferences",
)
FINAL_ALLOWED_KEYS = frozenset(SURVEY_TEXT_FIELDS) | {"enabled_modules"}
MAX_FIELD_CHARS = 4000
MAX_PROPOSAL_DATA_CHARS = 30000

TOPIC_STATUSES = ("chua", "dang_hoi", "cho_duyet", "da_duyet")
CLAUDE_SETTABLE_STATUSES = frozenset({"chua", "dang_hoi"})
DECISIONS = {"duyet": "da_duyet", "sua": "can_sua", "tu_choi": "tu_choi"}
DECISION_LABELS = {"duyet": "DUYỆT", "sua": "YÊU CẦU SỬA", "tu_choi": "TỪ CHỐI"}


def _now() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def _norm_ts(value: Any) -> str:
    """`channel_outbox` ghi `…+00:00`, `desktop_replies` ghi `…Z`: đưa về một dạng để so sánh đúng thứ tự."""
    text = str(value or "")
    try:
        parsed = dt.datetime.fromisoformat(text.replace("Z", "+00:00"))
    except ValueError:
        return text
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=dt.timezone.utc)
    return parsed.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat().replace("+00:00", "Z")


def ensure_web_interview_schema(conn: sqlite3.Connection) -> None:
    ensure_desktop_bridge_schema(conn)
    conn.executescript(
        """
        CREATE TABLE IF NOT EXISTS web_interview_topics (
            topic TEXT PRIMARY KEY,
            status TEXT NOT NULL,
            note TEXT NOT NULL DEFAULT '',
            updated_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS web_proposals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            topic TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            data_json TEXT NOT NULL DEFAULT '{}',
            inbox_id INTEGER,
            reply_id INTEGER,
            status TEXT NOT NULL DEFAULT 'cho_duyet',
            owner_note TEXT NOT NULL DEFAULT '',
            result_json TEXT NOT NULL DEFAULT '{}',
            created_at TEXT NOT NULL,
            decided_at TEXT
        );
        CREATE INDEX IF NOT EXISTS idx_web_proposals_status ON web_proposals(status, id);
        """
    )
    conn.commit()


def _clean_topic(topic: str) -> str:
    slug = nfc(str(topic or "")).strip().lower().replace("-", "_")
    if slug not in TOPIC_SLUGS:
        raise ValueError(f"Chủ đề không hợp lệ: {topic!r}. Dùng một trong: {', '.join(TOPIC_SLUGS)}")
    return slug


def _set_status(conn: sqlite3.Connection, topic: str, status: str, note: str = "") -> None:
    conn.execute(
        """
        INSERT INTO web_interview_topics (topic, status, note, updated_at) VALUES (?, ?, ?, ?)
        ON CONFLICT(topic) DO UPDATE SET status = excluded.status, note = excluded.note,
                                         updated_at = excluded.updated_at
        """,
        (topic, status, nfc(str(note or ""))[:500], _now()),
    )
    conn.commit()


def topic_states(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    ensure_web_interview_schema(conn)
    rows = {
        str(r["topic"]): r
        for r in conn.execute("SELECT topic, status, note, updated_at FROM web_interview_topics").fetchall()
    }
    out: list[dict[str, Any]] = []
    fields = {slug: list(f) for slug, _, f in TOPICS} | {FINAL_TOPIC: sorted(FINAL_ALLOWED_KEYS)}
    for slug in TOPIC_SLUGS:
        row = rows.get(slug)
        out.append(
            {
                "chu_de": slug,
                "nhan": TOPIC_LABELS[slug],
                "truong": fields[slug],
                "trang_thai": str(row["status"]) if row else "chua",
                "ghi_chu": str(row["note"]) if row else "",
                "cap_nhat": str(row["updated_at"]) if row else None,
            }
        )
    return out


def set_topic_progress(conn: sqlite3.Connection, topic: str, status: str = "dang_hoi", note: str = "") -> dict[str, Any]:
    """Claude báo đang hỏi một chủ đề. Không được tự đặt `cho_duyet`/`da_duyet`."""
    ensure_web_interview_schema(conn)
    slug = _clean_topic(topic)
    clean_status = nfc(str(status or "")).strip().lower()
    if clean_status not in CLAUDE_SETTABLE_STATUSES:
        raise ValueError("Chỉ được báo 'dang_hoi' hoặc 'chua'. Duyệt là việc của chủ trên trang web.")
    current = next(t for t in topic_states(conn) if t["chu_de"] == slug)
    if current["trang_thai"] == "da_duyet":
        raise ValueError(f"Chủ đề {slug} đã được chủ duyệt; muốn sửa hãy gửi đề xuất mới.")
    _set_status(conn, slug, clean_status, note)
    return next(t for t in topic_states(conn) if t["chu_de"] == slug)


def _validate_final_data(data: dict[str, Any]) -> dict[str, Any]:
    unknown = sorted(set(data) - FINAL_ALLOWED_KEYS)
    if unknown:
        raise ValueError(f"Trường không có trong biểu mẫu khảo sát: {', '.join(unknown)}")
    clean: dict[str, Any] = {}
    for key in SURVEY_TEXT_FIELDS:
        if key in data:
            value = data[key]
            if not isinstance(value, str):
                raise ValueError(f"Trường {key} phải là chuỗi")
            clean[key] = nfc(value).strip()[:MAX_FIELD_CHARS]
    if "enabled_modules" in data:
        mods = data["enabled_modules"]
        if not isinstance(mods, list) or not all(isinstance(m, str) for m in mods):
            raise ValueError("enabled_modules phải là danh sách slug vai")
        clean["enabled_modules"] = [nfc(m).strip() for m in mods if nfc(m).strip()][:20]
    if not clean.get("brand_name"):
        raise ValueError("Đề xuất tổng kết phải có brand_name")
    return clean


def create_proposal(
    conn: sqlite3.Connection,
    *,
    topic: str,
    title: str,
    content: str,
    data: dict[str, Any] | None = None,
    inbox_id: int | None = None,
    session_id: str = "",
) -> dict[str, Any]:
    """Claude gửi đề xuất cho một chủ đề; web hiện thẻ Duyệt / Yêu cầu sửa / Từ chối."""
    ensure_web_interview_schema(conn)
    slug = _clean_topic(topic)
    clean_title = nfc(str(title or "")).strip()[:200] or TOPIC_LABELS[slug]
    clean_content = nfc(str(content or "")).strip()
    if not clean_content:
        raise ValueError("Đề xuất cần nội dung để chủ đọc và duyệt")
    payload = dict(data or {})
    if slug == FINAL_TOPIC:
        payload = _validate_final_data(payload)
    data_json = json.dumps(payload, ensure_ascii=False)
    if len(data_json) > MAX_PROPOSAL_DATA_CHARS:
        raise ValueError("Dữ liệu đề xuất quá lớn")
    # Đề xuất cũ còn chờ của cùng chủ đề được thay bằng bản mới.
    conn.execute(
        "UPDATE web_proposals SET status = 'thay_the', decided_at = ? WHERE topic = ? AND status = 'cho_duyet'",
        (_now(), slug),
    )
    cur = conn.execute(
        """
        INSERT INTO web_proposals (topic, title, content, data_json, inbox_id, status, created_at)
        VALUES (?, ?, ?, ?, ?, 'cho_duyet', ?)
        """,
        (slug, clean_title, clean_content[:MAX_REPLY_CHARS], data_json, int(inbox_id) if inbox_id else None, _now()),
    )
    proposal_id = int(cur.lastrowid or 0)
    conn.commit()
    reply_id = post_reply(
        conn,
        content=f"{clean_title}\n\n{clean_content}",
        inbox_id=inbox_id,
        kind="de_xuat",
        session_id=session_id,
        meta={"kenh": INTERVIEW_CHANNEL, "de_xuat_id": proposal_id, "chu_de": slug},
    )
    conn.execute("UPDATE web_proposals SET reply_id = ? WHERE id = ?", (reply_id, proposal_id))
    conn.commit()
    _set_status(conn, slug, "cho_duyet", f"đề xuất #{proposal_id}")
    return get_proposal(conn, proposal_id) or {}


def _proposal_row(r: sqlite3.Row) -> dict[str, Any]:
    def _load(raw: Any) -> Any:
        try:
            return json.loads(str(raw or "{}"))
        except ValueError:
            return {}

    return {
        "id": int(r["id"]),
        "chu_de": str(r["topic"]),
        "nhan_chu_de": TOPIC_LABELS.get(str(r["topic"]), str(r["topic"])),
        "tieu_de": str(r["title"]),
        "noi_dung": str(r["content"]),
        "du_lieu": _load(r["data_json"]),
        "inbox_id": r["inbox_id"],
        "reply_id": r["reply_id"],
        "trang_thai": str(r["status"]),
        "ghi_chu_chu": str(r["owner_note"]),
        "ket_qua": _load(r["result_json"]),
        "tao_luc": str(r["created_at"]),
        "quyet_luc": r["decided_at"],
    }


def get_proposal(conn: sqlite3.Connection, proposal_id: int) -> dict[str, Any] | None:
    ensure_web_interview_schema(conn)
    row = conn.execute("SELECT * FROM web_proposals WHERE id = ?", (int(proposal_id),)).fetchone()
    return _proposal_row(row) if row else None


def list_proposals(conn: sqlite3.Connection, *, limit: int = 100) -> list[dict[str, Any]]:
    ensure_web_interview_schema(conn)
    rows = conn.execute(
        "SELECT * FROM web_proposals ORDER BY id DESC LIMIT ?", (max(1, min(int(limit), 500)),)
    ).fetchall()
    return [_proposal_row(r) for r in rows]


def pending_proposals(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Đề xuất đang chờ chủ duyệt, theo thứ tự gửi; bản tổng kết luôn đứng cuối."""
    ds = [p for p in list_proposals(conn, limit=500) if p["trang_thai"] == "cho_duyet"]
    return sorted(ds, key=lambda p: (p["chu_de"] == FINAL_TOPIC, p["id"]))


def decide_proposal(
    conn: sqlite3.Connection, proposal_id: int, decision: str, note: str = ""
) -> dict[str, Any]:
    """Chủ quyết trên web. Chỉ đề xuất đang `cho_duyet` mới quyết được."""
    ensure_web_interview_schema(conn)
    clean_decision = nfc(str(decision or "")).strip().lower()
    if clean_decision not in DECISIONS:
        raise ValueError("Quyết định phải là duyet, sua hoặc tu_choi")
    proposal = get_proposal(conn, proposal_id)
    if proposal is None:
        raise KeyError(f"Không có đề xuất #{proposal_id}")
    if proposal["trang_thai"] != "cho_duyet":
        raise ValueError(f"Đề xuất #{proposal_id} đã ở trạng thái {proposal['trang_thai']}")
    clean_note = nfc(str(note or "")).strip()[:2000]
    if clean_decision == "sua" and not clean_note:
        raise ValueError("Yêu cầu sửa cần ghi rõ sửa chỗ nào")
    conn.execute(
        "UPDATE web_proposals SET status = ?, owner_note = ?, decided_at = ? WHERE id = ?",
        (DECISIONS[clean_decision], clean_note, _now(), int(proposal_id)),
    )
    conn.commit()
    topic_status = "da_duyet" if clean_decision == "duyet" else "dang_hoi"
    _set_status(conn, proposal["chu_de"], topic_status, f"chủ {DECISION_LABELS[clean_decision]} #{proposal_id}")
    return get_proposal(conn, proposal_id) or {}


def record_result(conn: sqlite3.Connection, proposal_id: int, result: dict[str, Any]) -> None:
    conn.execute(
        "UPDATE web_proposals SET result_json = ? WHERE id = ?",
        (json.dumps(result, ensure_ascii=False, default=str)[:MAX_PROPOSAL_DATA_CHARS], int(proposal_id)),
    )
    conn.commit()


def notify_decision(conn: sqlite3.Connection, proposal: dict[str, Any], *, result_summary: str = "") -> int:
    """Báo Trực ban kết quả chủ quyết, để Claude làm bước kế tiếp."""
    decision_word = {"da_duyet": "DUYỆT", "can_sua": "YÊU CẦU SỬA", "tu_choi": "TỪ CHỐI"}.get(
        proposal["trang_thai"], proposal["trang_thai"]
    )
    lines = [
        f"Chủ {decision_word} đề xuất #{proposal['id']} ({proposal['nhan_chu_de']}): {proposal['tieu_de']}.",
    ]
    if proposal.get("ghi_chu_chu"):
        lines.append(f"Ghi chú của chủ: {proposal['ghi_chu_chu']}")
    if result_summary:
        lines.append(result_summary)
    return enqueue_web_instruction(
        conn,
        "\n".join(lines),
        kind="duyet",
        meta={"kenh": INTERVIEW_CHANNEL, "de_xuat_id": proposal["id"], "chu_de": proposal["chu_de"]},
    )


def start_interview(conn: sqlite3.Connection) -> int:
    ensure_web_interview_schema(conn)
    return enqueue_web_instruction(
        conn,
        "Bắt đầu phỏng vấn khởi tạo doanh nghiệp.",
        kind="phong_van",
        meta={"kenh": INTERVIEW_CHANNEL, "bat_dau": "1"},
    )


def send_owner_message(conn: sqlite3.Connection, text: str) -> int:
    ensure_web_interview_schema(conn)
    return enqueue_web_instruction(conn, text, kind="phong_van", meta={"kenh": INTERVIEW_CHANNEL})


def chat_history(conn: sqlite3.Connection, *, limit: int = 200) -> list[dict[str, Any]]:
    """Tin của chủ (lệnh `web_phong_van`/`web_duyet` thuộc kênh phỏng vấn) và tin Claude trả về, theo thời gian."""
    ensure_web_interview_schema(conn)
    owner_rows = conn.execute(
        """
        SELECT id, event_kind, content_text, meta_json, created_at, delivered_at
          FROM channel_outbox
         WHERE target_role = 'ceo' AND event_kind IN ('web_phong_van', 'web_duyet')
         ORDER BY id DESC LIMIT ?
        """,
        (max(1, min(int(limit), 500)),),
    ).fetchall()
    messages: list[dict[str, Any]] = []
    owner_ids: set[int] = set()
    for r in owner_rows:
        try:
            meta = json.loads(str(r["meta_json"] or "{}"))
        except ValueError:
            meta = {}
        if meta.get("kenh") != INTERVIEW_CHANNEL:
            continue
        owner_ids.add(int(r["id"]))
        messages.append(
            {
                "khoa": f"c{int(r['id'])}",
                "tu": "chu" if r["event_kind"] == "web_phong_van" else "he_thong",
                "loai": "bat_dau" if meta.get("bat_dau") else str(r["event_kind"]).removeprefix("web_"),
                "noi_dung": str(r["content_text"]),
                "inbox_id": int(r["id"]),
                "da_nhan": r["delivered_at"] is not None,
                "luc": _norm_ts(r["created_at"]),
                "de_xuat_id": int(meta["de_xuat_id"]) if str(meta.get("de_xuat_id", "")).isdigit() else None,
            }
        )
    reply_rows = conn.execute(
        """
        SELECT id, inbox_id, kind, content, meta_json, created_at
          FROM desktop_replies ORDER BY id DESC LIMIT ?
        """,
        (max(1, min(int(limit), 500)),),
    ).fetchall()
    for r in reply_rows:
        try:
            meta = json.loads(str(r["meta_json"] or "{}"))
        except ValueError:
            meta = {}
        in_channel = meta.get("kenh") == INTERVIEW_CHANNEL or (r["inbox_id"] is not None and int(r["inbox_id"]) in owner_ids)
        if not in_channel:
            continue
        de_xuat_id = meta.get("de_xuat_id")
        messages.append(
            {
                "khoa": f"r{int(r['id'])}",
                "tu": "claude",
                "loai": str(r["kind"]),
                "noi_dung": str(r["content"]),
                "inbox_id": r["inbox_id"],
                "da_nhan": True,
                "luc": _norm_ts(r["created_at"]),
                "de_xuat_id": int(de_xuat_id) if isinstance(de_xuat_id, int) or str(de_xuat_id or "").isdigit() else None,
            }
        )
    messages.sort(key=_chat_order)
    return messages[-limit:]


def _chat_order(m: dict[str, Any]) -> tuple[str, int]:
    """Dấu thời gian chỉ tới giây; trong cùng một giây, trả lời đứng ngay sau đúng tin nó trả lời
    (tin chủ #n → 2n, trả lời cho #n → 2n+1, trả lời không gắn tin → sau cùng)."""
    num = int(m["khoa"][1:])
    if m["khoa"].startswith("c"):
        return (m["luc"], 2 * num)
    if m["inbox_id"] is not None:
        return (m["luc"], 2 * int(m["inbox_id"]) + 1)
    return (m["luc"], 10**12 + num)


def interview_snapshot(conn: sqlite3.Connection, *, history_limit: int = 200) -> dict[str, Any]:
    topics = topic_states(conn)
    approved = sum(1 for t in topics if t["trang_thai"] == "da_duyet")
    return {
        "chu_de": topics,
        "da_duyet": approved,
        "tong_chu_de": len(topics),
        "de_xuat": list_proposals(conn),
        "tin_nhan": chat_history(conn, limit=history_limit),
    }


def survey_payload_from_proposal(proposal: dict[str, Any]) -> dict[str, Any]:
    """Dữ liệu đề xuất tổng kết → đúng tham số của biểu mẫu khảo sát (chủ đã bấm duyệt nên duyệt wiki)."""
    data = _validate_final_data(dict(proposal.get("du_lieu") or {}))
    payload: dict[str, Any] = {key: data.get(key, "") for key in SURVEY_TEXT_FIELDS if key in data}
    payload["enabled_modules"] = data.get("enabled_modules", [])
    payload["approve_wiki"] = True
    return payload
