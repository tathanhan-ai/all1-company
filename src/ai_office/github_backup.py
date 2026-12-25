# python 3.12 / src/ai_office/github_backup.py / per-company GitHub backup, ai-learning dataset exporter & VPS restore
"""
Per-Company Private GitHub Backup, `ai-learning/` Dataset Exporter & 2-Tier VPS Rescue (`ai_office.github_backup`)
==================================================================================================================
1. Separates `office_brain.db` tables into:
   - `ai-learning/*.jsonl`: De-identified, TRL/Context-Engineering ready datasets (`dpo_preferences.jsonl`,
     `sft_golden_examples.jsonl`, `skill_evolutions.jsonl`, `eval_rubrics.jsonl`, `domain_knowledge.jsonl`).
   - `company-ledger/*.jsonl`: Operational & financial continuity (`finance_ledger.jsonl`, `operations_state.jsonl`).
   - Drops ephemeral/binary noise (`memories_vec`, `memories_fts*`, `choreography_events`, `channel_outbox`,
     `backup_snapshots`).
2. Syncs deterministic text trees via GitHub REST API (`api.github.com`) without requiring `git.exe` or `.git/`
   inside the live workspace, and rotates `vps-migrate-*.zip` safely on `Releases/latest-backup`.
"""

from __future__ import annotations

import datetime as dt
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import urllib.parse
from typing import Any

from . import loi_chu, so_loi
from .company_backup import build_workflow_retrospective, resolve_company_identity
from .memory_store import OfficeMemoryStore
from .office_ops import OfficeOperationsEngine
from .security import che_ten_nguoi, deidentify_training_text, redact_secrets
from .text_vn import nfc

_REPO_PART_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,99}$")
_FORBIDDEN_WORKSPACE_SUFFIXES: frozenset[str] = frozenset({".env", ".key", ".pem", ".p12", ".pfx", ".db", ".sqlite", ".sqlite3"})
_TEXT_WORKSPACE_SUFFIXES: frozenset[str] = frozenset({".md", ".mdx", ".txt", ".json", ".yaml", ".yml", ".jsonl"})
_MAX_TREE_TEXT_FILE_BYTES = 512 * 1024
_LOG_RETENTION_DAYS = 30

# Đủ để dựng lại công ty khi VPS hỏng hay chuyển máy (chỉ tệp chữ; ảnh, video, nhạc không lên git).
_TEP_GOC_CUU_HO: tuple[str, ...] = ("company.json", "CURRENT_RULES.md", "CLAUDE.md", "HUONG-DAN-NGUOI-VAN-HANH.md")
_THU_MUC_CUU_HO: tuple[str, ...] = (
    "wiki",
    "ops",
    "nhat-ky",
    ".claude/skills",
    ".claude/agents",
    ".claude/agent-memory",  # kinh nghiệm riêng của từng vai; trước 24/12/2026 không nằm trong bản sao lưu nào
    "tasks",
    "quyet-dinh",
    "de-xuat",
    "ban-giao",
    "dang-bai",
    "forms",
    "cau-hinh",
    "dau-vao",
    "campaigns",
    "thanh-pham",
)


def parse_github_repo_slug(raw: str) -> str:
    """
    Normalize `owner/repo`, `https://github.com/owner/repo(.git)`, or `git@github.com:owner/repo.git`
    into canonical `owner/repo`. Rejects non-GitHub hosts, embedded credentials, or path traversal.
    """
    clean = nfc(str(raw or "")).strip()
    if not clean:
        raise ValueError("Địa chỉ kho GitHub không được để trống.")

    if clean.startswith("git@github.com:"):
        path_part = clean[len("git@github.com:") :]
    elif "://" in clean:
        parsed = urllib.parse.urlsplit(clean)
        if parsed.scheme.lower() not in ("https", "http"):
            raise ValueError(f"Giao thức URL kho GitHub không hợp lệ: {parsed.scheme!r}")
        if parsed.username is not None or parsed.password is not None:
            raise ValueError("URL kho GitHub không được nhúng trực tiếp tài khoản/mật khẩu.")
        host = (parsed.hostname or "").strip().lower()
        if host not in ("github.com", "www.github.com"):
            raise ValueError(f"Chỉ hỗ trợ kho lưu trữ trên github.com (nhận được: {host!r}).")
        path_part = parsed.path
    else:
        path_part = clean

    path_part = path_part.strip().strip("/")
    if path_part.endswith(".git"):
        path_part = path_part[:-4]

    parts = [p for p in path_part.split("/") if p != ""]
    if len(parts) != 2 or ".." in parts:
        raise ValueError(f"Định dạng kho GitHub phải là 'owner/repo' (nhận được: {raw!r}).")

    owner, repo = parts[0], parts[1]
    if not _REPO_PART_RE.fullmatch(owner) or not _REPO_PART_RE.fullmatch(repo):
        raise ValueError(f"Tên chủ sở hữu hoặc kho GitHub không hợp lệ: '{owner}/{repo}'.")
    return f"{owner}/{repo}"


def compute_git_blob_sha1(data: bytes) -> str:
    """Compute exact Git blob SHA-1 (`sha1('blob <len>\\0' + data)`) without needing `git.exe`."""
    header = f"blob {len(data)}\x00".encode("ascii")
    h = hashlib.sha1()
    h.update(header)
    h.update(data)
    return h.hexdigest()


def _table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type='table' AND name = ? LIMIT 1",
        (table_name,),
    ).fetchone()
    return row is not None


def prune_ephemeral_tables(
    conn: sqlite3.Connection,
    *,
    max_choreo: int = 500,
    outbox_days: int = 7,
) -> dict[str, int]:
    """
    Bound ephemeral UI/IPC queues directly on the live SQLite connection so `office_brain.db`
    stays lean without requiring unsafe `VACUUM` across `vec0` virtual tables.
    """
    choreo_deleted = 0
    outbox_deleted = 0
    if _table_exists(conn, "choreography_events"):
        keep = max(50, int(max_choreo))
        cur = conn.execute(
            """
            DELETE FROM choreography_events
             WHERE id NOT IN (
                 SELECT id FROM choreography_events ORDER BY id DESC LIMIT ?
             )
            """,
            (keep,),
        )
        choreo_deleted = max(0, int(cur.rowcount or 0))

    if _table_exists(conn, "channel_outbox"):
        cutoff = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=max(1, int(outbox_days)))).replace(
            microsecond=0
        ).isoformat()
        cur = conn.execute(
            """
            DELETE FROM channel_outbox
             WHERE delivered_at IS NOT NULL AND delivered_at < ?
            """,
            (cutoff,),
        )
        outbox_deleted = max(0, int(cur.rowcount or 0))

    conn.commit()
    return {"choreography_deleted": choreo_deleted, "outbox_deleted": outbox_deleted}


def _jsonl_bytes(records: list[dict[str, Any]]) -> bytes:
    if not records:
        return b""
    lines = [json.dumps(rec, ensure_ascii=False, sort_keys=True) for rec in records]
    return ("\n".join(lines) + "\n").encode("utf-8")


def _clean_train_val(val: Any) -> Any:
    if isinstance(val, str):
        return deidentify_training_text(val)
    if isinstance(val, list):
        return [_clean_train_val(x) for x in val]
    if isinstance(val, dict):
        return {str(k): _clean_train_val(v) for k, v in val.items()}
    return val


def _clean_ledger_val(val: Any) -> Any:
    if isinstance(val, str):
        return redact_secrets(val)
    if isinstance(val, list):
        return [_clean_ledger_val(x) for x in val]
    if isinstance(val, dict):
        return {str(k): _clean_ledger_val(v) for k, v in val.items()}
    return val


# Nơi hay có họ tên khách trong chữ AI ghi. Sổ tay, luật, quyết định của chủ thì giữ nguyên chữ.
_CHE_TEN: tuple[str, ...] = ("tasks/", "thanh-pham/", "ban-giao/", "nhat-ky/", "dau-vao/")


def _tu_vung_hoa(root: Path) -> frozenset[str]:
    """Các cụm viết hoa trong sổ tay (tên trang, tên hàng, tên vai): không phải tên khách."""
    ra: set[str] = set()
    for tep in [*sorted((root / "wiki").glob("*.md")), root / "ops" / "bots.md", root / "company.json"]:
        try:
            chu = nfc(tep.read_text(encoding="utf-8-sig"))
        except (OSError, UnicodeDecodeError):
            continue
        ra |= {m.lower() for m in re.findall(r"[^\W\d_a-zà-ỹ][^\W\d_]+(?:\s+[^\W\d_a-zà-ỹ][^\W\d_]+)+", chu)}
    return frozenset(ra)


def tep_qua_lon(office_root: Path) -> list[str]:
    """Tệp chữ không lên GitHub vì quá lớn. Bản soi của sổ tay (`wiki/<phòng>/`) thì không kể: bản gốc vẫn được lưu."""
    root = Path(office_root).resolve()
    ra = []
    for thu_muc in _THU_MUC_CUU_HO:
        for fp in (root / thu_muc).rglob("*") if (root / thu_muc).is_dir() else ():
            rel = fp.relative_to(root).as_posix()
            if (
                fp.is_file() and fp.suffix.lower() in _TEXT_WORKSPACE_SUFFIXES and fp.stat().st_size > _MAX_TREE_TEXT_FILE_BYTES
                and not re.fullmatch(r"wiki/[^/]+/.+", rel)
            ):
                ra.append(rel)
    return sorted(ra)


def _collect_safe_tree_workspace_files(office_root: Path) -> dict[str, bytes]:
    root = Path(office_root).resolve()
    giu = _tu_vung_hoa(root)
    files: dict[str, bytes] = {}
    cutoff_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=_LOG_RETENTION_DAYS)).timestamp()

    for single_name in _TEP_GOC_CUU_HO:
        fp = root / single_name
        if fp.is_file():
            cleaned = redact_secrets(nfc(fp.read_text(encoding="utf-8-sig"))).replace("\r\n", "\n")
            files[single_name] = cleaned.encode("utf-8")

    for folder_rel in _THU_MUC_CUU_HO:
        folder = root / folder_rel
        if not folder.is_dir():
            continue
        for fp in sorted(p for p in folder.rglob("*") if p.is_file()):
            if fp.name.startswith(".env") or fp.suffix.lower() in _FORBIDDEN_WORKSPACE_SUFFIXES:
                continue
            rel_posix = fp.relative_to(root).as_posix()
            if "secrets/" in rel_posix or rel_posix.startswith(".claude/state/"):
                continue
            if fp.suffix.lower() not in _TEXT_WORKSPACE_SUFFIXES:
                continue
            try:
                st = fp.stat()
                if st.st_size > _MAX_TREE_TEXT_FILE_BYTES:
                    continue
                if (rel_posix.startswith("nhat-ky/") or rel_posix.startswith("ops/reports/")) and st.st_mtime < cutoff_ts:
                    continue
                cleaned = redact_secrets(nfc(fp.read_text(encoding="utf-8-sig"))).replace("\r\n", "\n")
                if rel_posix.startswith(_CHE_TEN):
                    cleaned = che_ten_nguoi(cleaned, giu)
                files[rel_posix] = cleaned.encode("utf-8")
            except (OSError, UnicodeDecodeError):
                continue
    return files


def _strip_volatile_retrospective_line(report_md: str) -> str:
    """Remove volatile extraction timestamp line from `HO-SO-CAI-TIEN-LUONG.md` so 0-change runs stay deterministic."""
    kept = [
        ln
        for ln in report_md.replace("\r\n", "\n").splitlines()
        if not ln.strip().startswith("- Thời điểm trích xuất:")
    ]
    return "\n".join(kept).strip() + "\n"


def _export_ai_learning_datasets(
    conn: sqlite3.Connection,
    *,
    industry_template: str,
) -> dict[str, bytes]:
    # 1. DPO Preferences (`coaching_lessons` + `coaching_candidates` + `skill_rejected_hashes`)
    dpo_rows: list[dict[str, Any]] = []
    if _table_exists(conn, "coaching_lessons"):
        for r in conn.execute("SELECT * FROM coaching_lessons ORDER BY id ASC").fetchall():
            rule = deidentify_training_text(str(r["rule_summary"] or ""))
            wrong = deidentify_training_text(str(r["wrong_pattern"] or ""))
            right = deidentify_training_text(str(r["right_pattern"] or ""))
            if wrong or right:
                dpo_rows.append(
                    {
                        "id": f"lesson-{r['id']}",
                        "source_table": "coaching_lessons",
                        "industry_template": industry_template,
                        "department": str(r["department"] or "global"),
                        "rule_summary": rule,
                        "prompt": [
                            {
                                "role": "system",
                                "content": f"Ngành: {industry_template} | Phòng ban: {r['department']} | Quy tắc bắt buộc: {rule}",
                            },
                            {"role": "user", "content": "Soạn nội dung tuân thủ đúng quy chuẩn doanh nghiệp."},
                        ],
                        "chosen": [{"role": "assistant", "content": right or rule}],
                        "rejected": [{"role": "assistant", "content": wrong}],
                        "diff_excerpt": deidentify_training_text(str(r["diff_excerpt"] or "")),
                        "created_at": str(r["created_at"] or ""),
                    }
                )
    if _table_exists(conn, "coaching_candidates"):
        for r in conn.execute("SELECT * FROM coaching_candidates ORDER BY pattern_hash ASC").fetchall():
            rule = deidentify_training_text(str(r["rule_summary"] or ""))
            wrong = deidentify_training_text(str(r["wrong_pattern"] or ""))
            right = deidentify_training_text(str(r["right_pattern"] or ""))
            if wrong and right:
                dpo_rows.append(
                    {
                        "id": f"cand-{r['pattern_hash']}",
                        "source_table": "coaching_candidates",
                        "industry_template": industry_template,
                        "department": str(r["department"] or "global"),
                        "occurrences": int(r["occurrences"] or 1),
                        "promoted": int(r["promoted"] or 0),
                        "rule_summary": rule,
                        "prompt": [
                            {
                                "role": "system",
                                "content": f"Ngành: {industry_template} | Phòng ban: {r['department']} | Quy tắc: {rule}",
                            },
                            {"role": "user", "content": "Soạn nội dung chuẩn xác theo phản hồi chủ doanh nghiệp."},
                        ],
                        "chosen": [{"role": "assistant", "content": right}],
                        "rejected": [{"role": "assistant", "content": wrong}],
                        "created_at": str(r["updated_at"] or ""),
                    }
                )
    if _table_exists(conn, "skill_rejected_hashes"):
        for r in conn.execute("SELECT * FROM skill_rejected_hashes ORDER BY proposal_hash ASC").fetchall():
            dpo_rows.append(
                {
                    "id": f"reject-{r['proposal_hash']}",
                    "source_table": "skill_rejected_hashes",
                    "industry_template": industry_template,
                    "department": "skill_evolution",
                    "skill_slug": str(r["skill_slug"] or ""),
                    "rule_summary": deidentify_training_text(str(r["reason_note"] or "Chủ doanh nghiệp bác bỏ quy tắc này")),
                    "prompt": [
                        {
                            "role": "system",
                            "content": f"Kỹ năng: {r['skill_slug']} | Ngành: {industry_template}",
                        },
                        {"role": "user", "content": "Đề xuất quy tắc vận hành bổ sung cho kỹ năng."},
                    ],
                    "chosen": [
                        {
                            "role": "assistant",
                            "content": deidentify_training_text(
                                str(r["reason_note"] or "Giữ quy chuẩn gốc, không thêm quy tắc sai lệch.")
                            ),
                        }
                    ],
                    "rejected": [
                        {"role": "assistant", "content": deidentify_training_text(str(r["rejected_bullet"] or ""))}
                    ],
                    "created_at": str(r["created_at"] or ""),
                }
            )

    # 2. SFT Golden Examples (`skill_golden_examples`)
    sft_rows: list[dict[str, Any]] = []
    if _table_exists(conn, "skill_golden_examples"):
        for r in conn.execute("SELECT * FROM skill_golden_examples ORDER BY id ASC").fetchall():
            excerpt = deidentify_training_text(str(r["excerpt_markdown"] or ""))
            sft_rows.append(
                {
                    "id": int(r["id"]),
                    "industry_template": industry_template,
                    "skill_slug": str(r["skill_slug"] or ""),
                    "agent_slug": str(r["agent_slug"] or ""),
                    "task_code": str(r["task_code"] or ""),
                    "score": int(r["total_score"] or 0),
                    "messages": [
                        {
                            "role": "system",
                            "content": f"Bạn là nhân sự AI phụ trách kỹ năng `{r['skill_slug']}` cho ngành `{industry_template}`.",
                        },
                        {"role": "user", "content": f"Thực hiện nhiệm vụ chuẩn mực cho kỹ năng `{r['skill_slug']}`."},
                        {"role": "assistant", "content": excerpt},
                    ],
                    "excerpt_markdown": excerpt,
                    "created_at": str(r["created_at"] or ""),
                }
            )

    # 3. Skill Evolutions (`skill_overlay_proposals` + `skill_mutation_ledger`)
    evo_rows: list[dict[str, Any]] = []
    if _table_exists(conn, "skill_overlay_proposals"):
        for r in conn.execute("SELECT * FROM skill_overlay_proposals ORDER BY id ASC").fetchall():
            rec = {k: _clean_train_val(r[k]) for k in r.keys()}
            rec["_record_type"] = "overlay_proposal"
            rec["industry_template"] = industry_template
            evo_rows.append(rec)
    if _table_exists(conn, "skill_mutation_ledger"):
        for r in conn.execute("SELECT * FROM skill_mutation_ledger ORDER BY id ASC").fetchall():
            rec = {k: _clean_train_val(r[k]) for k in r.keys()}
            rec["_record_type"] = "mutation_ledger"
            rec["industry_template"] = industry_template
            evo_rows.append(rec)

    # 4. Evaluation Rubrics (`peer_reviews` + `model_eval_ledger`)
    rubric_rows: list[dict[str, Any]] = []
    if _table_exists(conn, "peer_reviews"):
        for r in conn.execute("SELECT * FROM peer_reviews ORDER BY id ASC").fetchall():
            rec = {k: _clean_train_val(r[k]) for k in r.keys()}
            rec["_record_type"] = "peer_review"
            rec["industry_template"] = industry_template
            rubric_rows.append(rec)
    if _table_exists(conn, "model_eval_ledger"):
        for r in conn.execute("SELECT * FROM model_eval_ledger ORDER BY id ASC").fetchall():
            rec = {k: _clean_train_val(r[k]) for k in r.keys()}
            rec["_record_type"] = "model_eval"
            rec["industry_template"] = industry_template
            rubric_rows.append(rec)

    # 5. Domain Knowledge (`memories` without `norm_blob` + resolved `office_questions`)
    domain_rows: list[dict[str, Any]] = []
    if _table_exists(conn, "memories"):
        for r in conn.execute("SELECT * FROM memories ORDER BY id ASC").fetchall():
            rec = {k: _clean_train_val(r[k]) for k in r.keys() if k != "norm_blob"}
            rec["_record_type"] = "memory"
            rec["industry_template"] = industry_template
            domain_rows.append(rec)
    if _table_exists(conn, "office_questions"):
        for r in conn.execute(
            "SELECT * FROM office_questions WHERE status != 'pending' ORDER BY question_id ASC"
        ).fetchall():
            rec = {k: _clean_train_val(r[k]) for k in r.keys()}
            rec["_record_type"] = "resolved_owner_question"
            rec["industry_template"] = industry_template
            domain_rows.append(rec)

    return {
        "ai-learning/dpo_preferences.jsonl": _jsonl_bytes(dpo_rows),
        "ai-learning/sft_golden_examples.jsonl": _jsonl_bytes(sft_rows),
        "ai-learning/skill_evolutions.jsonl": _jsonl_bytes(evo_rows),
        "ai-learning/eval_rubrics.jsonl": _jsonl_bytes(rubric_rows),
        "ai-learning/domain_knowledge.jsonl": _jsonl_bytes(domain_rows),
    }


def _export_company_ledger_files(conn: sqlite3.Connection, giu: frozenset[str] = frozenset()) -> dict[str, bytes]:
    finance_tables = (
        ("orders_ledger", "id ASC"),
        ("bank_statement_lines", "id ASC"),
        ("ledger_adjustments", "id ASC"),
        ("cost_entries", "id ASC"),
        ("accountant_messages", "id ASC"),
    )
    ops_tables = (
        ("memories", "id ASC"),
        ("office_tasks", "id ASC"),
        ("office_roster", "slug ASC"),
        ("trust_ladder", "agent_slug ASC"),
        ("skill_trust_levels", "agent_slug ASC, skill_name ASC"),
        ("onboarding_steps", "step_number ASC"),
        ("handoffs", "department ASC"),
        ("loi_chu", "ma ASC"),
        ("so_loi", "id ASC"),
        ("phieu_binh_luan", "id ASC"),
        # Sổ duyệt và sổ lệnh của chủ: để đọc lại. Khôi phục thì chỉ lấy từ gói đầy đủ, không dựng lời duyệt từ tệp chữ.
        ("owner_approvals", "id ASC"),
        ("lenh_chu", "ma ASC"),
        ("lenh_chu_viec", "id ASC"),
    )
    learning_tables = (
        ("coaching_lessons", "id ASC"),
        ("coaching_candidates", "pattern_hash ASC"),
        ("skill_golden_examples", "id ASC"),
        ("skill_overlay_proposals", "id ASC"),
        ("skill_mutation_ledger", "id ASC"),
        ("skill_rejected_hashes", "proposal_hash ASC"),
        ("peer_reviews", "id ASC"),
        ("model_eval_ledger", "id ASC"),
        ("office_questions", "question_id ASC"),
    )

    fin_rows: list[dict[str, Any]] = []
    for tbl, order_clause in finance_tables:
        if not _table_exists(conn, tbl):
            continue
        for r in conn.execute(f"SELECT * FROM {tbl} ORDER BY {order_clause}").fetchall():
            row_dict = {k: _clean_ledger_val(r[k]) for k in r.keys()}
            fin_rows.append({"_table": tbl, "row": row_dict})

    ops_rows: list[dict[str, Any]] = []
    for tbl, order_clause in ops_tables:
        if not _table_exists(conn, tbl):
            continue
        for r in conn.execute(f"SELECT * FROM {tbl} ORDER BY {order_clause}").fetchall():
            row_dict = {k: _clean_ledger_val(r[k]) for k in r.keys() if k != "norm_blob"}
            if tbl in ("phieu_binh_luan", "lenh_chu"):
                row_dict = {k: che_ten_nguoi(v, giu) if isinstance(v, str) else v for k, v in row_dict.items()}
            ops_rows.append({"_table": tbl, "row": row_dict})

    learn_rows: list[dict[str, Any]] = []
    for tbl, order_clause in learning_tables:
        if not _table_exists(conn, tbl):
            continue
        for r in conn.execute(f"SELECT * FROM {tbl} ORDER BY {order_clause}").fetchall():
            row_dict = {k: _clean_ledger_val(r[k]) for k in r.keys()}
            if tbl == "office_questions":
                row_dict = {k: che_ten_nguoi(v, giu) if isinstance(v, str) else v for k, v in row_dict.items()}
            learn_rows.append({"_table": tbl, "row": row_dict})

    return {
        "company-ledger/finance_ledger.jsonl": _jsonl_bytes(fin_rows),
        "company-ledger/operations_state.jsonl": _jsonl_bytes(ops_rows),
        "company-ledger/learning_state.jsonl": _jsonl_bytes(learn_rows),
    }


def _build_repo_readme(ident: dict[str, str]) -> bytes:
    lines = [
        f"# Kho Sao Lưu Bộ Nhớ Doanh Nghiệp — {ident['display_name']} (`{ident['company_slug']}`)",
        "",
        f"- **Mẫu ngành**: `{ident['industry_template']}`",
        f"- **Phiên bản cấu trúc**: `{ident['schema_version']}`",
        "",
        "## Cấu trúc kho lưu trữ",
        "- `wiki/` & `.claude/`: 13 trang Sổ tay doanh nghiệp và quy trình nhân sự AI (đọc trực tiếp trên GitHub).",
        "- `ai-learning/`: Dữ liệu bài học thực chiến đã ẩn danh SĐT/Email/Khóa bí mật (chuẩn JSONL phục vụ nâng cấp kỹ năng AI & huấn luyện SFT/DPO).",
        "- `company-ledger/`: Sổ cái đơn hàng, đối soát tài chính và trạng thái phiếu việc nội bộ của doanh nghiệp.",
        "- **Mục `Releases -> latest-backup`**: Giữ các gói `vps-migrate-*.zip` của 7 ngày gần nhất, mỗi gói chứa sẵn `.memory/office_brain.db` chụp nóng nguyên vẹn.",
        "",
        "## Cách khôi phục nhanh khi đổi sang Windows VPS mới (1 phút)",
        "```powershell",
        f"ai-office restore-github --workspace D:\\CongTyAI\\{ident['company_slug']} --repo <owner/repo> --token <ma-token>",
        "```",
        "",
    ]
    return "\n".join(lines).encode("utf-8")


def export_github_tree_files(
    store: OfficeMemoryStore,
    ops: OfficeOperationsEngine,
) -> dict[str, bytes]:
    """
    Build the complete, deterministic POSIX-path -> UTF-8-bytes tree for a client's private GitHub `main` branch.
    """
    ident = resolve_company_identity(store.office_root)
    retro = build_workflow_retrospective(store, ops)

    tree_files = _collect_safe_tree_workspace_files(store.office_root)
    tree_files["README.md"] = _build_repo_readme(ident)
    tree_files["HO-SO-CAI-TIEN-LUONG.md"] = _strip_volatile_retrospective_line(
        str(retro.get("report_markdown") or "")
    ).encode("utf-8")

    ai_files = _export_ai_learning_datasets(store.conn, industry_template=ident["industry_template"])
    ledger_files = _export_company_ledger_files(store.conn, _tu_vung_hoa(Path(store.office_root)))
    tree_files.update(ai_files)
    tree_files.update(ledger_files)

    table_counts: dict[str, int] = {}
    for tbl in (
        "memories",
        "coaching_lessons",
        "coaching_candidates",
        "skill_golden_examples",
        "office_tasks",
        "peer_reviews",
        "orders_ledger",
        "cost_entries",
    ):
        if _table_exists(store.conn, tbl):
            table_counts[tbl] = int(store.conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        else:
            table_counts[tbl] = 0

    files_sha256 = {
        path_key: hashlib.sha256(content).hexdigest()
        for path_key, content in sorted(tree_files.items())
    }
    manifest = {
        "company_slug": ident["company_slug"],
        "display_name": ident["display_name"],
        "industry_template": ident["industry_template"],
        "schema_version": ident["schema_version"],
        "table_counts": table_counts,
        "customized_skills": sorted(retro.get("customized_skills") or []),
        "files_sha256": files_sha256,
        "tep_qua_lon_khong_luu": tep_qua_lon(store.office_root),
    }
    tree_files["manifest.json"] = (
        json.dumps(manifest, ensure_ascii=False, indent=2, sort_keys=True) + "\n"
    ).encode("utf-8")
    return dict(sorted(tree_files.items()))


# ---------------------------------------------------------------------------
# GitHub HTTPS Client, Safe Release Rotation & 2-Tier VPS Disaster Recovery
# ---------------------------------------------------------------------------

import base64
import os
import time
import urllib.error
import urllib.request
import uuid
import zipfile

from .company_backup import _online_sqlite_backup_bytes
from .skill_evolution import ensure_skill_evolution_schema
from .text_vn import fold_vn
from .wiki_sync import sync_all_wiki_pages
from .version import ENGINE_VERSION
from .workspace_manager import (
    init_company_workspace,
    load_company_secrets,
    resolve_registry_dir,
    write_company_secrets,
)

_BRANCH_RE = re.compile(r"^[A-Za-z0-9._/-]{1,80}$")
_GITHUB_API_HOSTS: frozenset[str] = frozenset({"api.github.com", "uploads.github.com"})
_GITHUB_ASSET_CDN_SUFFIX = ".githubusercontent.com"
_TREE_BATCH_MAX_ITEMS = 40
_TREE_BATCH_MAX_BYTES = 3 * 1024 * 1024
_MANAGED_REMOTE_PREFIXES: tuple[str, ...] = (
    "wiki/",
    "ops/",
    "nhat-ky/",
    ".claude/skills/",
    ".claude/agents/",
    ".claude/agent-memory/",
    "ai-learning/",
    "company-ledger/",
)
_RESTORABLE_LEDGER_TABLES: frozenset[str] = frozenset(
    {
        "memories",
        "orders_ledger",
        "bank_statement_lines",
        "ledger_adjustments",
        "cost_entries",
        "accountant_messages",
        "office_tasks",
        "office_roster",
        "trust_ladder",
        "skill_trust_levels",
        "onboarding_steps",
        "handoffs",
        "coaching_lessons",
        "coaching_candidates",
        "skill_golden_examples",
        "skill_overlay_proposals",
        "skill_mutation_ledger",
        "skill_rejected_hashes",
        "peer_reviews",
        "model_eval_ledger",
        "office_questions",
        "loi_chu",
        "so_loi",
        "phieu_binh_luan",
    }
)
SO_GOI_GIU = 7


def goi_thua(cu: list[dict[str, Any]], hom_nay: str) -> list[dict[str, Any]]:
    """Các gói đầy đủ cũ cần xoá sau khi gói hôm nay đã lên: giữ gói mới nhất của mỗi ngày, `SO_GOI_GIU` ngày gần nhất.

    Trước đây chỉ giữ một gói: đêm nào kho hỏng thì bản hỏng đè lên bản lành duy nhất."""
    theo_ngay: dict[str, dict[str, Any]] = {}
    for a in sorted(cu, key=lambda x: int(x.get("id") or 0)):
        m = re.search(r"-(\d{8})-\d{6}-[0-9a-f]+\.zip$", str(a.get("name") or ""))
        theo_ngay[m[1] if m else "0"] = a
    giu = {n for n in sorted(theo_ngay, reverse=True) if n not in ("0", hom_nay)}
    giu_id = {int(theo_ngay[n]["id"]) for n in sorted(giu, reverse=True)[: SO_GOI_GIU - 1]}
    return [a for a in cu if int(a.get("id") or 0) not in giu_id]


class _GitHubSafeRedirectHandler(urllib.request.HTTPRedirectHandler):
    """
    Disables redirects on API mutations; permits HTTPS GET asset download redirects strictly to
    `*.githubusercontent.com` while stripping the `Authorization` header (required by GitHub S3/CDN).
    """

    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        parsed = urllib.parse.urlsplit(newurl)
        host = (parsed.hostname or "").strip().lower()
        method = (req.get_method() or "GET").upper()
        if (
            method == "GET"
            and parsed.scheme.lower() == "https"
            and (host == "objects.githubusercontent.com" or host.endswith(_GITHUB_ASSET_CDN_SUFFIX))
        ):
            clean_headers = {
                k: v
                for k, v in req.header_items()
                if k.lower() not in ("authorization", "host", "content-length")
            }
            return urllib.request.Request(newurl, headers=clean_headers, method="GET")
        if fp is not None:
            try:
                fp.close()
            except Exception:  # noqa: BLE001
                pass
        raise urllib.error.URLError(f"Blocked unexpected redirect on GitHub request (HTTP {code})")


_GITHUB_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _GitHubSafeRedirectHandler(),
)


def _now_utc() -> dt.datetime:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0)


def _now_iso() -> str:
    return _now_utc().isoformat()


def _validate_github_endpoint_base(base_url: str, *, env_var: str = "") -> str:
    effective = base_url
    if env_var and base_url in ("https://api.github.com", "https://uploads.github.com"):
        override = os.environ.get(env_var, "").strip()
        if override:
            effective = override
    clean = nfc(str(effective or "")).strip().rstrip("/")
    parsed = urllib.parse.urlsplit(clean)
    scheme = parsed.scheme.lower()
    host = (parsed.hostname or "").strip().lower()
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("GitHub API base URL must not contain credentials.")
    if scheme == "https" and host in _GITHUB_API_HOSTS:
        return clean
    if scheme == "http" and host in ("127.0.0.1", "localhost"):
        return clean
    raise ValueError(f"Disallowed GitHub API base URL: {effective!r}")


def _validate_branch_name(branch: str) -> str:
    clean = nfc(str(branch or "main")).strip().strip("/") or "main"
    if ".." in clean or not _BRANCH_RE.fullmatch(clean):
        raise ValueError(f"Tên nhánh GitHub không hợp lệ: {branch!r}")
    return clean


def _parse_token_expiration(raw_header: str | None) -> tuple[str | None, int | None, bool]:
    if not raw_header or not str(raw_header).strip():
        return None, None, False
    val = str(raw_header).strip()
    parsed_dt: dt.datetime | None = None
    for fmt in ("%Y-%m-%d %H:%M:%S UTC", "%Y-%m-%d %H:%M:%S %z", "%Y-%m-%dT%H:%M:%SZ"):
        try:
            cand = dt.datetime.strptime(val, fmt)
            if cand.tzinfo is None:
                cand = cand.replace(tzinfo=dt.timezone.utc)
            parsed_dt = cand.astimezone(dt.timezone.utc)
            break
        except ValueError:
            continue
    if parsed_dt is None:
        try:
            cand = dt.datetime.fromisoformat(val.replace("Z", "+00:00"))
            if cand.tzinfo is None:
                cand = cand.replace(tzinfo=dt.timezone.utc)
            parsed_dt = cand.astimezone(dt.timezone.utc)
        except ValueError:
            return val, None, False

    delta = parsed_dt - dt.datetime.now(dt.timezone.utc)
    days_rem = max(0, int(delta.total_seconds() // 86400))
    return parsed_dt.replace(microsecond=0).isoformat(), days_rem, days_rem <= 14


CAU_CAN_KHOI_PHUC = (
    "Kho GitHub đang giữ bộ nhớ của lần cài trước, còn máy này chưa khôi phục nên chưa đẩy gì lên. "
    "Chạy KHOI-PHUC-BO-NHO.cmd trong thư mục cài để lấy bộ nhớ cũ về. "
    "Muốn bỏ bản cũ và bắt đầu lại: ai-office backup-sync --ghi-de-ban-cu."
)


def ensure_github_sync_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS github_sync_state (
            company_slug TEXT PRIMARY KEY,
            repo_slug TEXT NOT NULL DEFAULT '',
            branch TEXT NOT NULL DEFAULT 'main',
            last_commit_sha TEXT,
            last_commit_url TEXT,
            last_release_url TEXT,
            last_release_asset TEXT,
            token_expires_at TEXT,
            last_status TEXT NOT NULL DEFAULT 'idle',
            last_synced_at TEXT,
            last_error TEXT
        )
        """
    )
    conn.commit()


def save_github_backup_config(
    company_slug: str,
    *,
    github_repo: str,
    github_token: str | None = None,
    github_branch: str = "main",
    clear_token: bool = False,
) -> dict[str, Any]:
    repo_clean = parse_github_repo_slug(github_repo) if str(github_repo or "").strip() else ""
    branch_clean = _validate_branch_name(github_branch)
    existing = load_company_secrets(company_slug)
    if repo_clean:
        existing["AI_OFFICE_GITHUB_REPO"] = repo_clean
    else:
        existing.pop("AI_OFFICE_GITHUB_REPO", None)
    existing["AI_OFFICE_GITHUB_BRANCH"] = branch_clean
    if clear_token:
        existing.pop("AI_OFFICE_GITHUB_TOKEN", None)
    elif github_token is not None and str(github_token).strip():
        existing["AI_OFFICE_GITHUB_TOKEN"] = nfc(str(github_token)).strip()
    write_company_secrets(company_slug, existing)

    has_tok = bool(existing.get("AI_OFFICE_GITHUB_TOKEN", "").strip())
    return {
        "ok": True,
        "company_slug": company_slug,
        "github_repo": repo_clean,
        "github_branch": branch_clean,
        "github_configured": bool(repo_clean and has_tok),
        "token_configured": has_tok,
        "token_masked": "••••••••" if has_tok else "",
    }


def get_github_backup_status(
    store: OfficeMemoryStore,
    *,
    company_slug: str | None = None,
) -> dict[str, Any]:
    ensure_github_sync_schema(store.conn)
    slug = company_slug or resolve_company_identity(store.office_root)["company_slug"]
    secrets = load_company_secrets(slug)
    repo = secrets.get("AI_OFFICE_GITHUB_REPO", "").strip()
    branch = secrets.get("AI_OFFICE_GITHUB_BRANCH", "main").strip() or "main"
    has_tok = bool(secrets.get("AI_OFFICE_GITHUB_TOKEN", "").strip())

    row = store.conn.execute(
        "SELECT * FROM github_sync_state WHERE company_slug = ?",
        (slug,),
    ).fetchone()

    exp_iso = str(row["token_expires_at"]) if row and row["token_expires_at"] else None
    _, days_rem, exp_soon = _parse_token_expiration(exp_iso)

    return {
        "configured": bool(repo and has_tok),
        "repo": repo,
        "repo_url": f"https://github.com/{repo}" if repo else "",
        "branch": branch,
        "token_configured": has_tok,
        "token_masked": "••••••••" if has_tok else "",
        "token_expires_at": exp_iso,
        "token_days_remaining": days_rem,
        "token_expiring_soon": exp_soon,
        "last_status": str(row["last_status"]) if row else "never_synced",
        "last_commit_sha": str(row["last_commit_sha"] or "") if row else "",
        "last_commit_url": str(row["last_commit_url"] or "") if row else "",
        "last_release_url": str(row["last_release_url"] or "") if row else "",
        "last_release_asset": str(row["last_release_asset"] or "") if row else "",
        "last_synced_at": str(row["last_synced_at"] or "") if row else "",
        "last_error": str(row["last_error"] or "") if row else "",
    }


def _github_request(
    url: str,
    *,
    token: str,
    method: str = "GET",
    json_body: dict[str, Any] | None = None,
    raw_body: bytes | None = None,
    content_type: str = "application/json; charset=utf-8",
    accept: str = "application/vnd.github+json",
    timeout: float = 20.0,
) -> tuple[int, Any, dict[str, str]]:
    payload: bytes | None = raw_body
    if json_body is not None:
        payload = json.dumps(json_body, ensure_ascii=False).encode("utf-8")

    headers: dict[str, str] = {
        "Accept": accept,
        "X-GitHub-Api-Version": "2022-11-28",
        "User-Agent": f"VanPhongAI-Backup/{ENGINE_VERSION}",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"
    if payload is not None:
        headers["Content-Type"] = content_type

    last_exc: Exception | None = None
    for attempt in range(3):
        req = urllib.request.Request(url, data=payload, headers=headers, method=method)
        try:
            with _GITHUB_OPENER.open(req, timeout=timeout) as resp:
                code = int(getattr(resp, "status", 200))
                resp_headers = {k.lower(): v for k, v in resp.headers.items()}
                body_bytes = resp.read()
                if accept == "application/octet-stream":
                    return code, body_bytes, resp_headers
                if not body_bytes:
                    return code, {}, resp_headers
                return code, json.loads(body_bytes.decode("utf-8")), resp_headers
        except urllib.error.HTTPError as http_err:
            code = int(http_err.code)
            resp_headers = {k.lower(): v for k, v in http_err.headers.items()} if http_err.headers else {}
            err_bytes = http_err.read() if http_err.fp else b""
            if code in (429, 502, 503, 504) and attempt < 2:
                time.sleep(0.5 * (2**attempt))
                last_exc = http_err
                continue
            try:
                err_json = json.loads(err_bytes.decode("utf-8")) if err_bytes else {}
            except ValueError:
                err_json = {"message": err_bytes.decode("utf-8", errors="replace")[:240]}
            return code, err_json, resp_headers
        except Exception as exc:  # noqa: BLE001
            last_exc = exc
            if attempt < 2:
                time.sleep(0.4 * (2**attempt))
                continue
            raise
    if last_exc is not None:
        raise last_exc
    raise RuntimeError("Unreachable GitHub request state")


def test_github_connection(
    company_slug: str,
    *,
    repo_override: str | None = None,
    token_override: str | None = None,
    branch_override: str | None = None,
    api_base: str = "https://api.github.com",
) -> dict[str, Any]:
    base = _validate_github_endpoint_base(api_base, env_var="AI_OFFICE_GITHUB_API_BASE")
    secrets = load_company_secrets(company_slug)
    raw_repo = repo_override if repo_override is not None and str(repo_override).strip() else secrets.get("AI_OFFICE_GITHUB_REPO", "")
    repo = parse_github_repo_slug(raw_repo)
    token = (
        nfc(str(token_override)).strip()
        if token_override is not None and str(token_override).strip()
        else secrets.get("AI_OFFICE_GITHUB_TOKEN", "").strip()
    )
    if not token:
        raise ValueError("Chưa nhập mã kết nối GitHub Token.")
    branch = _validate_branch_name(branch_override or secrets.get("AI_OFFICE_GITHUB_BRANCH", "main"))

    code, data, headers = _github_request(f"{base}/repos/{repo}", token=token, method="GET")
    if code == 401:
        raise ValueError("Mã Token GitHub không hợp lệ hoặc đã hết hạn (HTTP 401).")
    if code == 404:
        raise ValueError(f"Không tìm thấy kho '{repo}' hoặc Token chưa được cấp quyền truy cập kho này (HTTP 404).")
    if not (200 <= code < 300):
        msg = redact_secrets(str((data or {}).get("message") or f"HTTP {code}"))
        raise ValueError(f"GitHub từ chối kết nối: {msg}")

    perms = (data or {}).get("permissions") or {}
    can_push = bool(perms.get("push", True))
    exp_iso, days_rem, exp_soon = _parse_token_expiration(headers.get("github-authentication-token-expiration"))
    return {
        "ok": can_push,
        "repo": repo,
        "private": bool((data or {}).get("private", True)),
        "default_branch": str((data or {}).get("default_branch") or branch),
        "can_push": can_push,
        "token_expires_at": exp_iso,
        "token_days_remaining": days_rem,
        "token_expiring_soon": exp_soon,
    }


def _acquire_sync_lock(company_slug: str) -> Path | None:
    lock_dir = (resolve_registry_dir() / "backups" / company_slug).resolve()
    lock_dir.mkdir(parents=True, exist_ok=True)
    lock_file = lock_dir / ".sync.lock"
    if lock_file.is_file():
        try:
            age = time.time() - lock_file.stat().st_mtime
            if age < 600:
                return None
            lock_file.unlink(missing_ok=True)
        except OSError:
            return None
    try:
        fd = os.open(str(lock_file), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(f"{os.getpid()}:{_now_iso()}\n")
        return lock_file
    except OSError:
        return None


def _build_vps_migrate_zip_bytes(
    store: OfficeMemoryStore,
    tree_files: dict[str, bytes],
) -> bytes:
    """
    Build a turnkey `vps-migrate-*.zip` bundle containing `.memory/office_brain.db` (via safe page-level
    online `.backup()` without invoking `VACUUM` across `vec0`) plus clean workspace files and baseline templates.
    """
    import io

    db_bytes = _online_sqlite_backup_bytes(store.conn)
    buf = io.BytesIO()
    root = Path(store.office_root).resolve()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(".memory/office_brain.db", db_bytes)
        for rel_posix, data in sorted(tree_files.items()):
            zf.writestr(rel_posix, data)
        # Khuôn gốc của lần nâng cấp, và các bản trí nhớ cũ đã gom ra khỏi kho (`tri_nho_dem`): không có trong cây tệp chữ.
        for thu_muc in (root / "luu-tru" / "khuon-goc", root / ".memory" / "tri-nho-cu"):
            for fp in sorted(p for p in thu_muc.rglob("*") if p.is_file()) if thu_muc.is_dir() else []:
                rel_posix = fp.relative_to(root).as_posix()
                try:
                    zf.writestr(rel_posix, fp.read_bytes())
                except OSError:
                    continue
    return buf.getvalue()


def _upsert_sync_state(
    conn: sqlite3.Connection,
    *,
    company_slug: str,
    repo_slug: str,
    branch: str,
    last_status: str,
    last_commit_sha: str | None = None,
    last_commit_url: str | None = None,
    last_release_url: str | None = None,
    last_release_asset: str | None = None,
    token_expires_at: str | None = None,
    last_synced_at: str | None = None,
    last_error: str | None = None,
) -> None:
    ensure_github_sync_schema(conn)
    prev = conn.execute("SELECT * FROM github_sync_state WHERE company_slug = ?", (company_slug,)).fetchone()
    conn.execute(
        """
        INSERT INTO github_sync_state (
            company_slug, repo_slug, branch, last_commit_sha, last_commit_url,
            last_release_url, last_release_asset, token_expires_at,
            last_status, last_synced_at, last_error
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(company_slug) DO UPDATE SET
            repo_slug = excluded.repo_slug,
            branch = excluded.branch,
            last_commit_sha = COALESCE(excluded.last_commit_sha, github_sync_state.last_commit_sha),
            last_commit_url = COALESCE(excluded.last_commit_url, github_sync_state.last_commit_url),
            last_release_url = COALESCE(excluded.last_release_url, github_sync_state.last_release_url),
            last_release_asset = COALESCE(excluded.last_release_asset, github_sync_state.last_release_asset),
            token_expires_at = COALESCE(excluded.token_expires_at, github_sync_state.token_expires_at),
            last_status = excluded.last_status,
            last_synced_at = COALESCE(excluded.last_synced_at, github_sync_state.last_synced_at),
            last_error = excluded.last_error
        """,
        (
            company_slug,
            repo_slug,
            branch,
            last_commit_sha if last_commit_sha is not None else (prev["last_commit_sha"] if prev else None),
            last_commit_url if last_commit_url is not None else (prev["last_commit_url"] if prev else None),
            last_release_url if last_release_url is not None else (prev["last_release_url"] if prev else None),
            last_release_asset if last_release_asset is not None else (prev["last_release_asset"] if prev else None),
            token_expires_at if token_expires_at is not None else (prev["token_expires_at"] if prev else None),
            last_status,
            last_synced_at if last_synced_at is not None else (prev["last_synced_at"] if prev else None),
            last_error,
        ),
    )
    conn.commit()


def sync_company_to_github(
    store: OfficeMemoryStore,
    ops: OfficeOperationsEngine,
    *,
    company_slug: str | None = None,
    include_release_zip: bool = True,
    force: bool = False,
    ghi_de_ban_cu: bool = False,
    api_base: str = "https://api.github.com",
    uploads_base: str = "https://uploads.github.com",
) -> dict[str, Any]:
    api_root = _validate_github_endpoint_base(api_base, env_var="AI_OFFICE_GITHUB_API_BASE")
    up_root = _validate_github_endpoint_base(uploads_base, env_var="AI_OFFICE_GITHUB_UPLOADS_BASE")
    ensure_github_sync_schema(store.conn)

    ident = resolve_company_identity(store.office_root)
    slug = company_slug or ident["company_slug"]
    secrets = load_company_secrets(slug)
    raw_repo = secrets.get("AI_OFFICE_GITHUB_REPO", "").strip()
    token = secrets.get("AI_OFFICE_GITHUB_TOKEN", "").strip()
    branch = _validate_branch_name(secrets.get("AI_OFFICE_GITHUB_BRANCH", "main"))

    if not raw_repo or not token:
        return {
            "ok": True,
            "configured": False,
            "status": "skipped",
            "reason": "github_not_configured",
        }

    repo = parse_github_repo_slug(raw_repo)
    lock_file = _acquire_sync_lock(slug)
    if lock_file is None:
        return {
            "ok": True,
            "configured": True,
            "status": "busy",
            "reason": "sync_already_in_progress",
        }

    try:
        prune_ephemeral_tables(store.conn)
        local_files = export_github_tree_files(store, ops)

        # 1. Inspect current branch ref (auto-bootstrap empty repository on 404/409!)
        ref_code, ref_data, ref_headers = _github_request(
            f"{api_root}/repos/{repo}/git/ref/heads/{branch}",
            token=token,
            method="GET",
        )
        exp_iso, days_rem, exp_soon = _parse_token_expiration(
            ref_headers.get("github-authentication-token-expiration")
        )

        bootstrapped_empty = False
        if ref_code in (404, 409):
            readme_b64 = base64.b64encode(local_files["README.md"]).decode("ascii")
            init_code, init_data, _ = _github_request(
                f"{api_root}/repos/{repo}/contents/README.md",
                token=token,
                method="PUT",
                json_body={
                    "message": f"chore(init): khởi tạo kho sao lưu bộ nhớ {ident['display_name']}",
                    "content": readme_b64,
                    "branch": branch,
                },
            )
            if not (200 <= init_code < 300):
                err = redact_secrets(str((init_data or {}).get("message") or f"HTTP {init_code}"))
                raise RuntimeError(f"Không thể khởi tạo kho GitHub rỗng '{repo}': {err}")
            bootstrapped_empty = True
            ref_code, ref_data, _ = _github_request(
                f"{api_root}/repos/{repo}/git/ref/heads/{branch}",
                token=token,
                method="GET",
            )

        if not (200 <= ref_code < 300):
            err = redact_secrets(str((ref_data or {}).get("message") or f"HTTP {ref_code}"))
            raise RuntimeError(f"Không đọc được nhánh '{branch}' trên '{repo}': {err}")

        parent_commit_sha = str(((ref_data or {}).get("object") or {}).get("sha") or "")
        c_code, c_data, _ = _github_request(
            f"{api_root}/repos/{repo}/git/commits/{parent_commit_sha}",
            token=token,
            method="GET",
        )
        if not (200 <= c_code < 300):
            raise RuntimeError(f"Không đọc được commit gốc '{parent_commit_sha}' (HTTP {c_code}).")
        base_tree_sha = str(((c_data or {}).get("tree") or {}).get("sha") or "")

        t_code, t_data, _ = _github_request(
            f"{api_root}/repos/{repo}/git/trees/{base_tree_sha}?recursive=1",
            token=token,
            method="GET",
        )
        remote_shas: dict[str, str] = {}
        if 200 <= t_code < 300 and isinstance((t_data or {}).get("tree"), list):
            for item in t_data["tree"]:
                if item.get("type") == "blob" and item.get("path") and item.get("sha"):
                    remote_shas[str(item["path"])] = str(item["sha"])

        # Máy này chưa từng sao lưu lên kho mà kho đã có bộ nhớ của lần cài trước: đẩy lên là thay bản cũ và xoá gói
        # `vps-migrate-*` (bản duy nhất có office_brain.db). Dừng, chờ khôi phục hoặc chủ chọn ghi đè.
        da_dong_bo = store.conn.execute(
            "SELECT last_synced_at FROM github_sync_state WHERE company_slug = ? AND repo_slug = ?", (slug, repo)
        ).fetchone()
        if (
            not ghi_de_ban_cu
            and not (da_dong_bo and da_dong_bo["last_synced_at"])
            and any(p.startswith("company-ledger/") for p in remote_shas)
        ):
            _upsert_sync_state(
                store.conn,
                company_slug=slug,
                repo_slug=repo,
                branch=branch,
                last_status="can_khoi_phuc",
                token_expires_at=exp_iso,
                last_error=CAU_CAN_KHOI_PHUC,
            )
            return {
                "ok": False,
                "configured": True,
                "status": "can_khoi_phuc",
                "tree_synced": False,
                "release_synced": False,
                "error": CAU_CAN_KHOI_PHUC,
            }

        # 2. Compute exact diff via local Git blob SHA-1
        changed_entries: list[dict[str, Any]] = []
        for path_key, content_bytes in local_files.items():
            local_sha = compute_git_blob_sha1(content_bytes)
            if remote_shas.get(path_key) != local_sha:
                changed_entries.append(
                    {
                        "path": path_key,
                        "mode": "100644",
                        "type": "blob",
                        "content": content_bytes.decode("utf-8"),
                        "_size": len(content_bytes),
                    }
                )

        for rem_path in sorted(remote_shas):
            if rem_path not in local_files and rem_path.startswith(_MANAGED_REMOTE_PREFIXES):
                changed_entries.append(
                    {
                        "path": rem_path,
                        "mode": "100644",
                        "type": "blob",
                        "sha": None,
                        "_size": 0,
                    }
                )

        prev_state = store.conn.execute(
            "SELECT * FROM github_sync_state WHERE company_slug = ?", (slug,)
        ).fetchone()
        has_valid_release = bool(prev_state and prev_state["last_release_asset"])

        if not changed_entries and not bootstrapped_empty and not force and (not include_release_zip or has_valid_release):
            _upsert_sync_state(
                store.conn,
                company_slug=slug,
                repo_slug=repo,
                branch=branch,
                last_status="synced",
                last_commit_sha=parent_commit_sha,
                last_commit_url=f"https://github.com/{repo}/commit/{parent_commit_sha}",
                token_expires_at=exp_iso,
                last_error=None,
            )
            return {
                "ok": True,
                "configured": True,
                "status": "up_to_date",
                "tree_synced": True,
                "release_synced": has_valid_release,
                "changed_files_count": 0,
                "commit_sha": parent_commit_sha,
                "commit_url": f"https://github.com/{repo}/commit/{parent_commit_sha}",
                "token_expires_at": exp_iso,
                "token_days_remaining": days_rem,
                "token_expiring_soon": exp_soon,
            }

        # 3. Commit changed tree batches atomically
        final_commit_sha = parent_commit_sha
        if changed_entries:
            running_tree_sha = base_tree_sha
            batch: list[dict[str, Any]] = []
            batch_bytes = 0

            def _flush_batch(items: list[dict[str, Any]], cur_base: str) -> str:
                clean_tree: list[dict[str, Any]] = []
                for it in items:
                    if "content" in it and int(it["_size"]) > 256 * 1024:
                        b_code, b_res, _ = _github_request(
                            f"{api_root}/repos/{repo}/git/blobs",
                            token=token,
                            method="POST",
                            json_body={"content": it["content"], "encoding": "utf-8"},
                        )
                        if not (200 <= b_code < 300):
                            raise RuntimeError(f"Tạo GitHub blob thất bại cho '{it['path']}' (HTTP {b_code}).")
                        clean_tree.append(
                            {"path": it["path"], "mode": "100644", "type": "blob", "sha": b_res["sha"]}
                        )
                    elif "content" in it:
                        clean_tree.append(
                            {"path": it["path"], "mode": "100644", "type": "blob", "content": it["content"]}
                        )
                    else:
                        clean_tree.append(
                            {"path": it["path"], "mode": "100644", "type": "blob", "sha": None}
                        )
                nt_code, nt_res, _ = _github_request(
                    f"{api_root}/repos/{repo}/git/trees",
                    token=token,
                    method="POST",
                    json_body={"base_tree": cur_base, "tree": clean_tree},
                    timeout=30.0,
                )
                if not (200 <= nt_code < 300):
                    msg = redact_secrets(str((nt_res or {}).get("message") or f"HTTP {nt_code}"))
                    raise RuntimeError(f"Tạo cây GitHub thất bại: {msg}")
                return str(nt_res["sha"])

            for entry in changed_entries:
                esize = int(entry["_size"])
                if batch and (len(batch) >= _TREE_BATCH_MAX_ITEMS or batch_bytes + esize > _TREE_BATCH_MAX_BYTES):
                    running_tree_sha = _flush_batch(batch, running_tree_sha)
                    batch = []
                    batch_bytes = 0
                batch.append(entry)
                batch_bytes += esize
            if batch:
                running_tree_sha = _flush_batch(batch, running_tree_sha)

            cm_code, cm_res, _ = _github_request(
                f"{api_root}/repos/{repo}/git/commits",
                token=token,
                method="POST",
                json_body={
                    "message": f"backup({slug}): đồng bộ {len(changed_entries)} tệp bộ nhớ & ai-learning ({_now_iso()})",
                    "tree": running_tree_sha,
                    "parents": [parent_commit_sha],
                },
            )
            if not (200 <= cm_code < 300):
                raise RuntimeError(f"Tạo commit sao lưu thất bại (HTTP {cm_code}).")
            final_commit_sha = str(cm_res["sha"])

            up_code, _, _ = _github_request(
                f"{api_root}/repos/{repo}/git/refs/heads/{branch}",
                token=token,
                method="PATCH",
                json_body={"sha": final_commit_sha, "force": False},
            )
            if not (200 <= up_code < 300):
                raise RuntimeError(f"Cập nhật nhánh '{branch}' thất bại (HTTP {up_code}).")

        commit_url = f"https://github.com/{repo}/commit/{final_commit_sha}"

        # 4. Optional 2-phase Release `.zip` rotation (`latest-backup`)
        release_synced = False
        release_url: str | None = None
        release_asset_name: str | None = None
        release_err: str | None = None

        if include_release_zip:
            try:
                rel_code, rel_data, _ = _github_request(
                    f"{api_root}/repos/{repo}/releases/tags/latest-backup",
                    token=token,
                    method="GET",
                )
                if rel_code == 404:
                    rel_code, rel_data, _ = _github_request(
                        f"{api_root}/repos/{repo}/releases",
                        token=token,
                        method="POST",
                        json_body={
                            "tag_name": "latest-backup",
                            "target_commitish": branch,
                            "name": f"Bản Chuyển Đổi Nhanh VPS ({ident['display_name']})",
                            "body": "Gói sao lưu nguyên vẹn chứa `.memory/office_brain.db` để khôi phục sang Windows VPS mới.",
                            "draft": False,
                            "prerelease": False,
                        },
                    )
                if not (200 <= rel_code < 300):
                    raise RuntimeError(f"Không truy cập được Release 'latest-backup' (HTTP {rel_code}).")

                release_id = int(rel_data["id"])
                release_url = str(rel_data.get("html_url") or f"https://github.com/{repo}/releases/tag/latest-backup")
                old_assets = [
                    a
                    for a in (rel_data.get("assets") or [])
                    if str(a.get("name") or "").startswith("vps-migrate-")
                ]

                stamp = _now_utc().strftime("%Y%m%d-%H%M%S")
                new_asset_name = f"vps-migrate-{slug}-{stamp}-{uuid.uuid4().hex[:4]}.zip"
                zip_bytes = _build_vps_migrate_zip_bytes(store, local_files)

                up_url = (
                    f"{up_root}/repos/{repo}/releases/{release_id}/assets?"
                    + urllib.parse.urlencode({"name": new_asset_name})
                )
                a_code, a_data, _ = _github_request(
                    up_url,
                    token=token,
                    method="POST",
                    raw_body=zip_bytes,
                    content_type="application/zip",
                    timeout=60.0,
                )
                if a_code != 201 or int((a_data or {}).get("size") or 0) != len(zip_bytes):
                    msg = redact_secrets(str((a_data or {}).get("message") or f"HTTP {a_code}"))
                    raise RuntimeError(f"Upload gói vps-migrate lên Releases thất bại: {msg}")

                new_asset_id = int(a_data["id"])
                release_asset_name = new_asset_name
                release_synced = True

                # Phase 2: Delete older `vps-migrate-*` assets ONLY AFTER the new upload succeeded (`201 Created`)
                for old_a in goi_thua(old_assets, stamp[:8]):
                    old_id = int(old_a["id"])
                    if old_id != new_asset_id:
                        _github_request(
                            f"{api_root}/repos/{repo}/releases/assets/{old_id}",
                            token=token,
                            method="DELETE",
                        )
            except Exception as exc:  # noqa: BLE001
                release_err = redact_secrets(nfc(str(exc)))[:240]

        overall_ok = (not include_release_zip) or release_synced
        _upsert_sync_state(
            store.conn,
            company_slug=slug,
            repo_slug=repo,
            branch=branch,
            last_status="synced" if overall_ok else "partial_warning",
            last_commit_sha=final_commit_sha,
            last_commit_url=commit_url,
            last_release_url=release_url,
            last_release_asset=release_asset_name,
            token_expires_at=exp_iso,
            last_synced_at=_now_iso(),
            last_error=release_err,
        )
        return {
            "ok": overall_ok,
            "configured": True,
            "status": "synced" if overall_ok else "partial_warning",
            "tree_synced": True,
            "release_synced": release_synced,
            "changed_files_count": len(changed_entries),
            "commit_sha": final_commit_sha,
            "commit_url": commit_url,
            "release_url": release_url,
            "release_asset": release_asset_name,
            "token_expires_at": exp_iso,
            "token_days_remaining": days_rem,
            "token_expiring_soon": exp_soon,
            "error": release_err,
        }
    except Exception as exc:  # noqa: BLE001
        err_msg = redact_secrets(nfc(str(exc)))[:240]
        _upsert_sync_state(
            store.conn,
            company_slug=slug,
            repo_slug=repo,
            branch=branch,
            last_status="failed",
            last_error=err_msg,
        )
        return {
            "ok": False,
            "configured": True,
            "status": "failed",
            "tree_synced": False,
            "release_synced": False,
            "error": err_msg,
        }
    finally:
        try:
            lock_file.unlink(missing_ok=True)
        except OSError:
            pass


def _safe_target_path(ws_root: Path, rel_posix: str) -> Path | None:
    clean = rel_posix.replace("\\", "/").strip().lstrip("/")
    if not clean or ".." in clean.split("/") or clean.startswith(".git/"):
        return None
    target = (ws_root / clean).resolve()
    if not target.is_relative_to(ws_root.resolve()):
        return None
    return target


def _replay_jsonl_into_store(
    store: OfficeMemoryStore,
    tree_map: dict[str, bytes],
) -> dict[str, int]:
    conn = store.conn
    replayed_ledger = 0
    replayed_memories = 0
    saw_ledger_memories = False

    for ledger_file in (
        "company-ledger/finance_ledger.jsonl",
        "company-ledger/operations_state.jsonl",
        "company-ledger/learning_state.jsonl",
    ):
        raw = tree_map.get(ledger_file)
        if not raw:
            continue
        for ln in raw.decode("utf-8").splitlines():
            if not ln.strip():
                continue
            item = json.loads(ln)
            tbl = str(item.get("_table") or "")
            row_dict = item.get("row")
            if tbl not in _RESTORABLE_LEDGER_TABLES or not isinstance(row_dict, dict) or not _table_exists(conn, tbl):
                continue
            valid_cols = {
                str(c["name"]) for c in conn.execute(f"PRAGMA table_info({tbl})").fetchall()
            }
            filtered = {k: v for k, v in row_dict.items() if k in valid_cols}
            if tbl == "memories" and "norm_blob" in valid_cols:
                title = str(filtered.get("title") or "")
                content = str(filtered.get("content") or "")
                tags = str(filtered.get("tags") or "")
                subj = str(filtered.get("subject_key") or "")
                filtered["norm_blob"] = fold_vn(f"{title} {content} {tags} {subj}").strip()
                saw_ledger_memories = True
                replayed_memories += 1
            if not filtered:
                continue
            cols_sql = ", ".join(filtered.keys())
            placeholders = ", ".join(["?"] * len(filtered))
            conn.execute(
                f"INSERT OR REPLACE INTO {tbl} ({cols_sql}) VALUES ({placeholders})",
                tuple(filtered.values()),
            )
            if tbl != "memories":
                replayed_ledger += 1

    # Legacy fallback ONLY if `operations_state.jsonl` had no `memories` rows
    dom_raw = tree_map.get("ai-learning/domain_knowledge.jsonl")
    if not saw_ledger_memories and dom_raw and _table_exists(conn, "memories"):
        mem_cols = {str(c["name"]) for c in conn.execute("PRAGMA table_info(memories)").fetchall()}
        existing_ids = {int(r[0]) for r in conn.execute("SELECT id FROM memories").fetchall()}
        for ln in dom_raw.decode("utf-8").splitlines():
            if not ln.strip():
                continue
            rec = json.loads(ln)
            if rec.get("_record_type") != "memory":
                continue
            mid = int(rec.get("id") or 0)
            if mid and mid in existing_ids:
                continue
            title = str(rec.get("title") or "")
            content = str(rec.get("content") or "")
            tags = str(rec.get("tags") or "")
            subj = str(rec.get("subject_key") or "")
            norm_blob = fold_vn(f"{title} {content} {tags} {subj}").strip()
            candidate = {k: v for k, v in rec.items() if k in mem_cols}
            candidate["norm_blob"] = norm_blob
            cols_sql = ", ".join(candidate.keys())
            placeholders = ", ".join(["?"] * len(candidate))
            conn.execute(
                f"INSERT OR REPLACE INTO memories ({cols_sql}) VALUES ({placeholders})",
                tuple(candidate.values()),
            )
            replayed_memories += 1

    conn.commit()
    return {"ledger_rows": replayed_ledger, "memory_rows": replayed_memories}


def xem_ban_tren_github(
    *, github_repo: str, github_token: str, github_branch: str = "main", api_base: str = "https://api.github.com"
) -> dict[str, Any]:
    """Xem kho có gì trước khi khôi phục (chỉ đọc): ngày sao lưu cuối, có gói đầy đủ không, số trang wiki, số phiếu."""
    api_root = _validate_github_endpoint_base(api_base, env_var="AI_OFFICE_GITHUB_API_BASE")
    repo = parse_github_repo_slug(github_repo)
    branch = _validate_branch_name(github_branch)
    token = nfc(str(github_token or "")).strip()
    if not token:
        raise ValueError("Cần mã Token GitHub để đọc kho riêng.")
    r_code, r_data, _ = _github_request(f"{api_root}/repos/{repo}/git/ref/heads/{branch}", token=token, method="GET")
    if not (200 <= r_code < 300):
        raise ValueError(
            f"Không đọc được kho '{repo}', nhánh '{branch}' (HTTP {r_code}). Kiểm tên kho và quyền của mã Token."
        )
    sha = str(((r_data or {}).get("object") or {}).get("sha") or "")
    _, c_data, _ = _github_request(f"{api_root}/repos/{repo}/git/commits/{sha}", token=token, method="GET")
    tree = str(((c_data or {}).get("tree") or {}).get("sha") or "")
    t_code, t_data, _ = _github_request(f"{api_root}/repos/{repo}/git/trees/{tree}?recursive=1", token=token, method="GET")
    if not (200 <= t_code < 300):
        raise ValueError(f"Không đọc được danh sách tệp của kho '{repo}' (HTTP {t_code}).")
    paths = [str(i.get("path") or "") for i in (t_data or {}).get("tree") or [] if i.get("type") == "blob"]
    rel_code, rel_data, _ = _github_request(f"{api_root}/repos/{repo}/releases/tags/latest-backup", token=token, method="GET")
    goi = [
        a for a in ((rel_data or {}).get("assets") or []) if str(a.get("name") or "").startswith("vps-migrate-")
    ] if 200 <= rel_code < 300 else []
    goi.sort(key=lambda a: int(a.get("id") or 0), reverse=True)
    return {
        "ok": True,
        "repo": repo,
        "branch": branch,
        "co_bo_nho": any(p.startswith("company-ledger/") for p in paths) or bool(goi),
        "ngay_sao_luu": str(((c_data or {}).get("committer") or {}).get("date") or ""),
        "goi_day_du": str(goi[0].get("name") or "") if goi else "",
        "goi_day_du_mb": round(int(goi[0].get("size") or 0) / 1048576, 1) if goi else 0,
        "so_trang_wiki": sum(1 for p in paths if p.startswith("wiki/") and p.endswith(".md")),
        "so_phieu": sum(1 for p in paths if p.startswith("tasks/") and p.endswith(".md")),
        "so_tep": len(paths),
    }


def _cat_ban_hien_tai(ws_root: Path) -> str:
    """Trước khi khôi phục đè: cất bộ nhớ, wiki, ops, phiếu đang có vào `luu-tru/truoc-khoi-phuc-<giờ>/`."""
    import shutil

    db = ws_root / ".memory" / "office_brain.db"
    if not db.is_file() and not (ws_root / "ops").is_dir():
        return ""
    noi = ws_root / "luu-tru" / f"truoc-khoi-phuc-{dt.datetime.now().strftime('%Y%m%d-%H%M%S')}"
    noi.mkdir(parents=True, exist_ok=True)
    if db.is_file():
        src, dst = sqlite3.connect(str(db), timeout=15), sqlite3.connect(str(noi / "office_brain.db"))
        try:
            src.backup(dst)
        finally:
            dst.close()
            src.close()
    for ten in ("wiki", "ops", "tasks", "nhat-ky"):
        if (ws_root / ten).is_dir():
            shutil.copytree(ws_root / ten, noi / ten, dirs_exist_ok=True)
    for ten in ("company.json", "CLAUDE.md", "CURRENT_RULES.md"):
        if (ws_root / ten).is_file():
            shutil.copy2(ws_root / ten, noi / ten)
    return noi.relative_to(ws_root).as_posix()


def _nap_db_khoi_phuc(dest: Path, raw: bytes, *, cho_s: float = 60.0) -> None:
    """Thay nội dung `office_brain.db` bằng bản khôi phục qua API backup của SQLite. Không chép đè tệp: tệp `-wal` của bộ
    nhớ mới còn đó sẽ làm hỏng bản cũ, và MCP của các đoạn chat đang mở vẫn giữ tệp."""
    tam = dest.with_name(f"khoi-phuc-{uuid.uuid4().hex[:8]}.db")
    dest.parent.mkdir(parents=True, exist_ok=True)
    tam.write_bytes(raw)
    han = time.monotonic() + cho_s

    def _tien_do(_status: int, _con: int, _tong: int) -> None:
        if time.monotonic() > han:
            raise RuntimeError("Bộ nhớ đang bận quá lâu. Đóng các đoạn chat của công ty trong Claude Desktop rồi chạy lại.")

    src = sqlite3.connect(str(tam))
    try:
        if str(src.execute("PRAGMA quick_check").fetchone()[0]) != "ok":
            raise RuntimeError("Gói bộ nhớ tải về bị hỏng (quick_check không đạt).")
        dst = sqlite3.connect(str(dest), timeout=15)
        try:
            src.backup(dst, pages=2000, progress=_tien_do, sleep=0.1)
        finally:
            dst.close()
    finally:
        src.close()
        for duoi in ("", "-wal", "-shm"):
            tam.with_name(tam.name + duoi).unlink(missing_ok=True)


def _don_dau_vet_may_cu(ws_root: Path, conn: sqlite3.Connection) -> int:
    """Đoạn chat trong bản cũ là của máy cũ: lưu trữ dòng sổ phiên, bỏ đăng ký phiên và nhịp tim."""
    from .ghi_so_phien import luu_tru_tat_ca

    for bang in ("desktop_sessions", "desktop_heartbeat"):
        if _table_exists(conn, bang):
            conn.execute(f"DELETE FROM {bang}")
    conn.commit()
    return luu_tru_tat_ca(ws_root, "Khôi phục từ GitHub: đoạn chat của lần cài trước")


def restore_company_from_github(
    workspace_path: Path,
    *,
    github_repo: str,
    github_token: str | None = None,
    github_branch: str = "main",
    engine_root: Path | None = None,
    api_base: str = "https://api.github.com",
) -> dict[str, Any]:
    """
    2-Tier VPS Disaster Recovery:
    1. Downloads & extracts `vps-migrate-*.zip` from Release `latest-backup` if available (restoring hot B-tree `.db`).
    2. Diffs remote `main` tree against extracted local files (`O(changed)` blob fetches), provisions `workspaces.json`,
       `.mcp.json`, `.claude/settings.json` for the new VPS `engine_root`, replays `company-ledger/*.jsonl`, and runs
       `sync_all_wiki_pages` so bi-temporal supersession and real company contacts remain 100% intact.
    """
    import io

    api_root = _validate_github_endpoint_base(api_base, env_var="AI_OFFICE_GITHUB_API_BASE")
    repo = parse_github_repo_slug(github_repo)
    branch = _validate_branch_name(github_branch)
    ws_root = Path(workspace_path).expanduser().resolve()
    ws_root.mkdir(parents=True, exist_ok=True)
    eng_root = Path(engine_root).expanduser().resolve() if engine_root else Path(__file__).resolve().parents[2]

    token = nfc(str(github_token or "")).strip()
    if not token:
        slug_guess = resolve_company_identity(ws_root)["company_slug"]
        token = load_company_secrets(slug_guess).get("AI_OFFICE_GITHUB_TOKEN", "").strip()
    if not token:
        raise ValueError("Cần cung cấp mã Token GitHub để khôi phục dữ liệu.")

    ban_truoc = ""
    so_phien_hien_tai: bytes | None = None
    so_phien = ws_root / "ops" / "so-phien.md"
    if so_phien.is_file() and b"local_" in so_phien.read_bytes():
        so_phien_hien_tai = so_phien.read_bytes()  # đoạn chat đang mở trên máy này: giữ địa chỉ của chúng

    used_release_zip = False
    extracted_zip_map: dict[str, bytes] = {}
    rel_code, rel_data, _ = _github_request(
        f"{api_root}/repos/{repo}/releases/tags/latest-backup",
        token=token,
        method="GET",
    )
    if 200 <= rel_code < 300 and isinstance((rel_data or {}).get("assets"), list):
        migrate_assets = [
            a
            for a in rel_data["assets"]
            if str(a.get("name") or "").startswith("vps-migrate-")
        ]
        if migrate_assets:
            migrate_assets.sort(key=lambda x: int(x.get("id") or 0), reverse=True)
            asset_id = int(migrate_assets[0]["id"])
            dl_code, zip_bytes, _ = _github_request(
                f"{api_root}/repos/{repo}/releases/assets/{asset_id}",
                token=token,
                method="GET",
                accept="application/octet-stream",
                timeout=60.0,
            )
            if 200 <= dl_code < 300 and isinstance(zip_bytes, (bytes, bytearray)) and len(zip_bytes) > 0:
                with zipfile.ZipFile(io.BytesIO(zip_bytes), "r") as zf:
                    if zf.testzip() is not None:
                        raise ValueError("Gói sao lưu tải về bị hỏng. Chưa đổi gì trên máy; chạy lại sau.")
                    ban_truoc = _cat_ban_hien_tai(ws_root)
                    for member in zf.infolist():
                        if member.is_dir():
                            continue
                        raw_member = zf.read(member.filename)
                        norm_rel = member.filename.replace("\\", "/").strip().lstrip("/")
                        extracted_zip_map[norm_rel] = raw_member
                        if norm_rel.startswith(("ai-learning/", "company-ledger/")) or norm_rel in ("README.md", "manifest.json"):
                            continue
                        dest = _safe_target_path(ws_root, norm_rel)
                        if dest is None:
                            continue
                        if norm_rel.startswith(".memory/office_brain.db"):
                            if norm_rel == ".memory/office_brain.db":
                                _nap_db_khoi_phuc(dest, raw_member)
                            continue
                        dest.parent.mkdir(parents=True, exist_ok=True)
                        dest.write_bytes(raw_member)
                db_candidate = ws_root / ".memory" / "office_brain.db"
                if db_candidate.is_file():
                    chk_conn = sqlite3.connect(str(db_candidate))
                    try:
                        chk_conn.execute("SELECT COUNT(*) FROM sqlite_master").fetchone()
                        used_release_zip = True
                    finally:
                        chk_conn.close()

    # Tier 2: Fetch latest branch tree & download ONLY missing/changed blobs (`O(changed)`)
    ref_code, ref_data, _ = _github_request(
        f"{api_root}/repos/{repo}/git/ref/heads/{branch}",
        token=token,
        method="GET",
    )
    if not (200 <= ref_code < 300):
        raise ValueError(f"Không tìm thấy nhánh '{branch}' trên kho '{repo}' (HTTP {ref_code}).")
    commit_sha = str(((ref_data or {}).get("object") or {}).get("sha") or "")
    c_code, c_data, _ = _github_request(
        f"{api_root}/repos/{repo}/git/commits/{commit_sha}",
        token=token,
        method="GET",
    )
    tree_sha = str(((c_data or {}).get("tree") or {}).get("sha") or "")
    t_code, t_data, _ = _github_request(
        f"{api_root}/repos/{repo}/git/trees/{tree_sha}?recursive=1",
        token=token,
        method="GET",
    )
    if not (200 <= t_code < 300):
        raise ValueError(f"Không tải được cây thư mục từ '{repo}' (HTTP {t_code}).")
    ban_truoc = ban_truoc or _cat_ban_hien_tai(ws_root)

    fetched_tree: dict[str, bytes] = {}
    restored_files_count = 0
    for item in (t_data or {}).get("tree") or []:
        if item.get("type") != "blob" or not item.get("path") or not item.get("sha"):
            continue
        rel_p = str(item["path"])
        expected_sha = str(item["sha"])

        # Reuse local/zip bytes if Git blob SHA-1 already matches!
        cached_bytes: bytes | None = None
        if rel_p in extracted_zip_map and compute_git_blob_sha1(extracted_zip_map[rel_p]) == expected_sha:
            cached_bytes = extracted_zip_map[rel_p]
        else:
            dest_existing = _safe_target_path(ws_root, rel_p)
            if dest_existing is not None and dest_existing.is_file():
                disk_bytes = dest_existing.read_bytes()
                if compute_git_blob_sha1(disk_bytes) == expected_sha:
                    cached_bytes = disk_bytes

        if cached_bytes is not None:
            raw_bytes = cached_bytes
        else:
            b_code, b_data, _ = _github_request(
                f"{api_root}/repos/{repo}/git/blobs/{expected_sha}",
                token=token,
                method="GET",
            )
            if not (200 <= b_code < 300):
                continue
            raw_bytes = base64.b64decode(str(b_data.get("content") or ""))

        fetched_tree[rel_p] = raw_bytes
        if not rel_p.startswith(("ai-learning/", "company-ledger/")) and rel_p not in ("README.md", "manifest.json"):
            dest = _safe_target_path(ws_root, rel_p)
            if dest is not None:
                if not dest.is_file() or dest.read_bytes() != raw_bytes:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(raw_bytes)
                restored_files_count += 1

    # Provision VPS-specific files (`workspaces.json`, `.mcp.json`, `.claude/settings.json`, missing templates)
    raw_company_cfg: dict[str, Any] = {}
    cfg_file = ws_root / "company.json"
    if cfg_file.is_file():
        try:
            raw_company_cfg = json.loads(cfg_file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError):
            raw_company_cfg = {}
    ident_restored = resolve_company_identity(ws_root)
    slug_final = ident_restored["company_slug"]
    enabled_mods = [str(m) for m in (raw_company_cfg.get("enabled_modules") or []) if str(m).strip()]
    preset_final = str(raw_company_cfg.get("roster_preset") or "modular_v5")

    if (eng_root / "templates").is_dir():
        init_company_workspace(
            slug=slug_final,
            display_name=ident_restored["display_name"],
            workspace_path=ws_root,
            industry_template=ident_restored["industry_template"],
            engine_root=eng_root,
            roster_preset=preset_final,
            enabled_modules=enabled_mods,
        )
        # Restore exact `company.json` custom overrides (e.g. model overrides) while updating `engine_root`
        if raw_company_cfg:
            raw_company_cfg["engine_root"] = str(eng_root)
            cfg_file.write_text(
                nfc(json.dumps(raw_company_cfg, ensure_ascii=False, indent=2) + "\n"),
                encoding="utf-8",
            )

    (ws_root / ".memory").mkdir(parents=True, exist_ok=True)
    store = OfficeMemoryStore(db_path=ws_root / ".memory" / "office_brain.db", office_root=ws_root, enable_neural=False)
    try:
        ensure_skill_evolution_schema(store.conn)
        loi_chu.ensure_schema(store.conn)
        so_loi.ensure_schema(store.conn)
        ops = OfficeOperationsEngine(store)
        replay_stats = _replay_jsonl_into_store(store, fetched_tree)
        doan_chat_cu = _don_dau_vet_may_cu(ws_root, store.conn)
        if so_phien_hien_tai is not None:
            so_phien.write_bytes(so_phien_hien_tai)
        # Đã có bộ nhớ của kho: từ giờ máy này được sao lưu tiếp lên kho đó.
        _upsert_sync_state(
            store.conn,
            company_slug=slug_final,
            repo_slug=repo,
            branch=branch,
            last_status="restored",
            last_commit_sha=commit_sha,
            last_synced_at=_now_iso(),
            last_error=None,
        )
        sync_all_wiki_pages(store)
        ops._sync_tasks_markdown()
    finally:
        store.close()

    save_github_backup_config(slug_final, github_repo=repo, github_token=token, github_branch=branch)

    return {
        "ok": True,
        "company_slug": slug_final,
        "workspace_path": nfc(str(ws_root)),
        "repo": repo,
        "commit_sha": commit_sha,
        "used_release_zip": used_release_zip,
        "restored_files_count": restored_files_count,
        "replayed": replay_stats,
        "ban_truoc_khi_khoi_phuc": ban_truoc,
        "doan_chat_may_cu": doan_chat_cu,
    }
