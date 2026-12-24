# python 3.12 / src/ai_office/company_backup.py / sqlite3 online backup + upstream hub sync
"""
Per-Company Hot-Backup, Workflow Retrospective Digest & Upstream Hub Sync (`ai_office.company_backup`)
======================================================================================================
Packages a client company's accumulated institutional intelligence (`.memory/office_brain.db` via
online `sqlite3.Connection.backup()`, `HO-SO-CAI-TIEN-LUONG.md`, `wiki/**`, `ops/*.md`, customized
`.claude/{agents,skills}/**`) into `<registry_dir>/backups/<slug>/<snapshot_id>.zip` and streams it
to the vendor's central Backup Hub when `AI_OFFICE_BACKUP_HUB_URL` is configured in external secrets.
"""

from __future__ import annotations

from collections import Counter
import datetime as dt
import hashlib
import ipaddress
import json
from pathlib import Path
import re
import sqlite3
import tempfile
import urllib.error
import urllib.parse
import urllib.request
import uuid
import zipfile
from typing import Any

from .memory_store import OfficeMemoryStore
from .office_ops import OfficeOperationsEngine
from .security import redact_secrets
from .text_vn import nfc, slugify_vn
from .workspace_manager import (
    SCHEMA_VERSION,
    load_company_secrets,
    resolve_registry_dir,
    write_company_secrets,
)

_LOOPBACK_HOSTS: frozenset[str] = frozenset({"127.0.0.1", "localhost", "::1"})
_SNAPSHOT_ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,95}$")
_FORBIDDEN_BACKUP_SUFFIXES: frozenset[str] = frozenset({".env", ".key", ".pem", ".p12", ".pfx"})


class _NoRedirectHandler(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: Any,
        code: int,
        msg: str,
        headers: Any,
        newurl: str,
    ) -> urllib.request.Request | None:
        if fp is not None:
            try:
                fp.close()
            except Exception:  # noqa: BLE001
                pass
        raise urllib.error.URLError(f"Redirects disabled on backup hub upload (HTTP {code})")


_HUB_OPENER = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoRedirectHandler(),
)


def _now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def _stamp_compact() -> str:
    return dt.datetime.now(dt.timezone.utc).strftime("%Y%m%d-%H%M%S")


def ensure_backup_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS backup_snapshots (
            snapshot_id TEXT PRIMARY KEY,
            company_slug TEXT NOT NULL,
            bundle_filename TEXT NOT NULL,
            bundle_path TEXT NOT NULL,
            bundle_sha256 TEXT NOT NULL,
            size_bytes INTEGER NOT NULL,
            sync_status TEXT NOT NULL DEFAULT 'local_only',
            hub_url TEXT,
            created_at TEXT NOT NULL,
            synced_at TEXT,
            last_error TEXT
        )
        """
    )
    conn.commit()


def resolve_company_identity(office_root: Path) -> dict[str, str]:
    root = Path(office_root).expanduser().resolve()
    cfg_path = root / "company.json"
    if cfg_path.is_file():
        try:
            raw = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
            if isinstance(raw, dict):
                raw_slug = slugify_vn(str(raw.get("slug") or "")).strip("-")
                slug = raw_slug or (slugify_vn(root.name).strip("-") or "default-company")
                return {
                    "company_slug": slug[:64],
                    "display_name": nfc(str(raw.get("display_name") or slug)).strip(),
                    "industry_template": nfc(str(raw.get("industry_template") or "chua-chon")).strip(),
                    "schema_version": nfc(str(raw.get("schema_version") or SCHEMA_VERSION)).strip(),
                }
        except (OSError, ValueError):
            pass
    fallback_slug = slugify_vn(root.name).strip("-") or "default-company"
    return {
        "company_slug": fallback_slug[:64],
        "display_name": nfc(root.name),
        "industry_template": "chua-chon",
        "schema_version": SCHEMA_VERSION,
    }


def _find_customized_claude_files(office_root: Path) -> list[str]:
    root = Path(office_root).resolve()
    baseline_root = root / "luu-tru" / "khuon-goc"
    customized: list[str] = []
    for sub in (".claude/skills", ".claude/agents"):
        live_dir = root / sub
        if not live_dir.is_dir():
            continue
        for live_file in sorted(p for p in live_dir.rglob("*") if p.is_file()):
            rel = live_file.relative_to(root).as_posix()
            base_file = baseline_root / rel
            try:
                live_norm = nfc(live_file.read_text(encoding="utf-8-sig")).replace("\r\n", "\n")
                if not base_file.is_file():
                    customized.append(rel)
                    continue
                base_norm = nfc(base_file.read_text(encoding="utf-8-sig")).replace("\r\n", "\n")
                if live_norm != base_norm:
                    customized.append(rel)
            except (OSError, UnicodeDecodeError):
                continue
    return customized


def build_workflow_retrospective(
    store: OfficeMemoryStore,
    ops: OfficeOperationsEngine,
) -> dict[str, Any]:
    ident = resolve_company_identity(store.office_root)
    conn = store.conn

    pr_rows = conn.execute(
        """
        SELECT pr.*, COALESCE(t.skill_name, 'khong-ro-skill') AS skill_name
          FROM peer_reviews pr
          LEFT JOIN office_tasks t ON t.task_code = pr.task_code
         ORDER BY pr.id DESC
         LIMIT 200
        """
    ).fetchall()

    by_skill: dict[str, list[sqlite3.Row]] = {}
    fix_counter: Counter[str] = Counter()
    for r in pr_rows:
        sk = str(r["skill_name"] or "khong-ro-skill")
        by_skill.setdefault(sk, []).append(r)
        try:
            fixes = json.loads(str(r["three_fixes_json"] or "[]"))
        except ValueError:
            fixes = []
        if isinstance(fixes, list):
            for fx in fixes:
                clean_fx = redact_secrets(nfc(str(fx or "")).strip())
                if clean_fx:
                    fix_counter[clean_fx] += 1

    axis_names = (
        ("yeu_cau", "Đúng yêu cầu"),
        ("du_kien", "Đủ dữ kiện"),
        ("thuong_hieu", "Đúng thương hiệu"),
        ("dung_duoc_ngay", "Dùng được ngay"),
        ("trong_quyen_han", "Trong quyền hạn"),
    )
    skill_bottlenecks: list[dict[str, Any]] = []
    for sk, items in by_skill.items():
        n = len(items)
        passed_cnt = sum(1 for x in items if int(x["passed"]) == 1)
        avg_score = round(sum(float(x["total_score"]) for x in items) / n, 2)
        axis_avgs = {
            label: round(sum(float(x[col]) for x in items) / n, 2)
            for col, label in axis_names
        }
        weakest_axis = min(axis_avgs.items(), key=lambda kv: kv[1])[0]
        skill_bottlenecks.append(
            {
                "skill_name": sk,
                "reviews_count": n,
                "pass_rate_pct": round((passed_cnt * 100.0) / n, 1),
                "avg_score": avg_score,
                "weakest_axis": weakest_axis,
            }
        )
    skill_bottlenecks.sort(key=lambda item: (item["pass_rate_pct"], item["avg_score"]))

    top_fixes = [
        {"fix_text": text, "count": cnt}
        for text, cnt in fix_counter.most_common(12)
    ]

    lessons = [
        {
            "id": int(r["id"]),
            "department": str(r["department"]),
            "rule_summary": redact_secrets(nfc(str(r["rule_summary"]))),
            "wrong_pattern": redact_secrets(nfc(str(r["wrong_pattern"] or ""))),
            "right_pattern": redact_secrets(nfc(str(r["right_pattern"] or ""))),
            "created_at": str(r["created_at"]),
        }
        for r in conn.execute("SELECT * FROM coaching_lessons ORDER BY id DESC LIMIT 30").fetchall()
    ]
    candidates = [
        {
            "department": str(r["department"]),
            "rule_summary": redact_secrets(nfc(str(r["rule_summary"]))),
            "occurrences": int(r["occurrences"]),
            "updated_at": str(r["updated_at"]),
        }
        for r in conn.execute(
            "SELECT * FROM coaching_candidates WHERE promoted = 0 ORDER BY occurrences DESC, updated_at DESC LIMIT 20"
        ).fetchall()
    ]
    demotions = [
        {
            "agent_slug": str(r["agent_slug"]),
            "display_name": str(r["display_name"]),
            "trust_level": int(r["trust_level"]),
            "total_demotions": int(r["total_demotions"]),
            "last_demotion_reason": redact_secrets(nfc(str(r["last_demotion_reason"] or ""))),
        }
        for r in conn.execute(
            "SELECT * FROM trust_ladder WHERE total_demotions > 0 ORDER BY total_demotions DESC"
        ).fetchall()
    ]
    model_eval = ops.compute_model_routing_recommendations()
    customized_skills = _find_customized_claude_files(store.office_root)
    overlay_skills = [p for p in customized_skills if p.endswith("/rieng-cong-ty.md")]
    finance = ops.compute_finance_and_bot_roi()

    md_lines: list[str] = [
        f"# HỒ SƠ CHẨN ĐOÁN & CẢI TIẾN LUỒNG — {ident['display_name']} (`{ident['company_slug']}`)",
        "",
        f"- Mẫu ngành: `{ident['industry_template']}`",
        f"- Phiên bản schema: `{ident['schema_version']}`",
        f"- Thời điểm trích xuất: `{_now_iso()}`",
        "",
        "## 1. Điểm Nghẽn Theo Kỹ Năng (`SKILL.md` × Chấm Chéo 5 Tiêu Chí)",
        "",
    ]
    if skill_bottlenecks:
        for sb in skill_bottlenecks:
            md_lines.append(
                f"- **`{sb['skill_name']}`**: {sb['reviews_count']} lượt chấm · "
                f"Đậu `{sb['pass_rate_pct']}%` · Điểm TB `{sb['avg_score']}/10` · "
                f"Hay hụt nhất ở: *{sb['weakest_axis']}*"
            )
    else:
        md_lines.append("- Chưa có lượt chấm chéo nào được ghi nhận.")

    md_lines.extend(["", "## 2. Top Lỗi Bị Bắt Nhiều Nhất Khi Duyệt Chéo (`three_fixes`)", ""])
    if top_fixes:
        for fx in top_fixes:
            md_lines.append(f"- ({fx['count']} lần) {fx['fix_text']}")
    else:
        md_lines.append("- Chưa có lỗi chấm chéo lặp lại.")

    md_lines.extend(["", "## 3. Bài Học Từ Chủ Sửa Bài (`Diff-Coaching` Đã Thăng Cấp)", ""])
    if lessons:
        for ls in lessons:
            md_lines.append(f"- **[{ls['department']}]** {ls['rule_summary']}")
            if ls["wrong_pattern"] or ls["right_pattern"]:
                md_lines.append(f"  - AI viết cũ: `{ls['wrong_pattern']}` -> Chủ sửa thành: `{ls['right_pattern']}`")
    else:
        md_lines.append("- Chưa có bài học Diff-Coaching nào thăng cấp.")

    md_lines.extend(["", "## 4. Sự Cố Ngắt Cầu Chì Hạ Bậc Tự Chủ (`trust_ladder`)", ""])
    if demotions:
        for dm in demotions:
            md_lines.append(
                f"- `{dm['agent_slug']}` ({dm['display_name']}): hạ bậc {dm['total_demotions']} lần "
                f"(hiện `Lv.{dm['trust_level']}`) — Lý do gần nhất: {dm['last_demotion_reason']}"
            )
    else:
        md_lines.append("- Không có sự cố tụt bậc.")

    md_lines.extend(["", "## 5. Các Tệp Quy Trình `.claude/{skills,agents}` Đã Tùy Biến Riêng", ""])
    if overlay_skills:
        md_lines.append(f"- Lớp phủ chuẩn riêng công ty (`rieng-cong-ty.md` an toàn nâng cấp): `{len(overlay_skills)}` kỹ năng")
    if customized_skills:
        for rel in customized_skills:
            md_lines.append(f"- `{rel}`")
    else:
        md_lines.append("- Đang dùng nguyên bản khuôn gốc.")

    md_lines.extend(
        [
            "",
            "## 6. Tổng Quan Tài Chính & ROI Thực Tế",
            "",
            f"- Doanh thu SePay đã xác thực: `{finance.get('net_revenue_vnd', 0):,}đ`",
            f"- Tổng chi phí ghi nhận: `{finance.get('total_cost_vnd', 0):,}đ`",
            f"- ROI tháng: `{finance.get('monthly_roi_pct', 0)}%`",
            "",
        ]
    )

    report_md = redact_secrets(nfc("\n".join(md_lines)))
    return {
        "ok": True,
        **ident,
        "skill_bottlenecks": skill_bottlenecks,
        "top_peer_review_fixes": top_fixes,
        "coaching_lessons": lessons,
        "coaching_candidates": candidates,
        "trust_demotions": demotions,
        "model_eval_summary": model_eval,
        "customized_skills": customized_skills,
        "overlay_skills": overlay_skills,
        "report_markdown": report_md,
    }


def _online_sqlite_backup_bytes(src_conn: sqlite3.Connection) -> bytes:
    if src_conn.in_transaction:
        src_conn.commit()
    fd, tmp_name = tempfile.mkstemp(prefix="ai_office_bkp_", suffix=".db")
    import os

    os.close(fd)
    tmp_path = Path(tmp_name)
    try:
        dst_conn = sqlite3.connect(str(tmp_path))
        try:
            src_conn.backup(dst_conn)
            dst_conn.commit()
        finally:
            dst_conn.close()
        return tmp_path.read_bytes()
    finally:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass


def _iter_safe_workspace_files(office_root: Path) -> list[tuple[str, bytes]]:
    root = Path(office_root).resolve()
    collected: list[tuple[str, bytes]] = []

    for single_name in ("company.json", "CURRENT_RULES.md", "CLAUDE.md"):
        fp = root / single_name
        if fp.is_file():
            raw = redact_secrets(nfc(fp.read_text(encoding="utf-8-sig"))).encode("utf-8")
            collected.append((single_name, raw))

    for folder_rel in ("wiki", "ops", "nhat-ky", "quyet-dinh", ".claude/skills", ".claude/agents", ".claude/agent-memory"):
        folder = root / folder_rel
        if not folder.is_dir():
            continue
        for fp in sorted(p for p in folder.rglob("*") if p.is_file()):
            if fp.name.startswith(".env") or fp.suffix.lower() in _FORBIDDEN_BACKUP_SUFFIXES:
                continue
            rel_posix = fp.relative_to(root).as_posix()
            if "secrets/" in rel_posix or rel_posix.startswith(".claude/state/"):
                continue
            if fp.suffix.lower() in {".md", ".mdx", ".txt", ".json", ".yaml", ".yml", ".jsonl"}:
                try:
                    cleaned = redact_secrets(nfc(fp.read_text(encoding="utf-8-sig"))).replace("\r\n", "\n")
                    collected.append((rel_posix, cleaned.encode("utf-8")))
                except (OSError, UnicodeDecodeError):
                    continue
    return collected


def create_company_backup_snapshot(
    store: OfficeMemoryStore,
    ops: OfficeOperationsEngine,
    *,
    retain_latest: int = 10,
) -> dict[str, Any]:
    ensure_backup_schema(store.conn)
    retro = build_workflow_retrospective(store, ops)
    slug = retro["company_slug"]
    snapshot_id = f"{slug}-{_stamp_compact()}-{uuid.uuid4().hex[:6]}"

    backups_dir = (resolve_registry_dir() / "backups" / slug).resolve()
    backups_dir.mkdir(parents=True, exist_ok=True)
    bundle_filename = f"{snapshot_id}.zip"
    bundle_path = backups_dir / bundle_filename

    db_bytes = _online_sqlite_backup_bytes(store.conn)
    report_bytes = retro["report_markdown"].encode("utf-8")
    ws_files = _iter_safe_workspace_files(store.office_root)

    file_hashes: dict[str, str] = {
        "HO-SO-CAI-TIEN-LUONG.md": hashlib.sha256(report_bytes).hexdigest(),
        "db/office_brain.db": hashlib.sha256(db_bytes).hexdigest(),
    }
    for rel_posix, data in ws_files:
        file_hashes[rel_posix] = hashlib.sha256(data).hexdigest()

    table_counts: dict[str, int] = {}
    for tbl in (
        "memories",
        "coaching_lessons",
        "coaching_candidates",
        "office_tasks",
        "peer_reviews",
        "orders_ledger",
        "cost_entries",
    ):
        try:
            table_counts[tbl] = int(store.conn.execute(f"SELECT COUNT(*) FROM {tbl}").fetchone()[0])
        except sqlite3.Error:
            table_counts[tbl] = 0

    created_at = _now_iso()
    manifest = {
        "snapshot_id": snapshot_id,
        "company_slug": slug,
        "display_name": retro["display_name"],
        "industry_template": retro["industry_template"],
        "schema_version": retro["schema_version"],
        "created_at": created_at,
        "table_counts": table_counts,
        "customized_skills": retro["customized_skills"],
        "files_sha256": file_hashes,
    }
    manifest_bytes = (json.dumps(manifest, ensure_ascii=False, indent=2) + "\n").encode("utf-8")

    with zipfile.ZipFile(bundle_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("manifest.json", manifest_bytes)
        zf.writestr("HO-SO-CAI-TIEN-LUONG.md", report_bytes)
        zf.writestr("db/office_brain.db", db_bytes)
        for rel_posix, data in ws_files:
            zf.writestr(rel_posix, data)

    raw_zip = bundle_path.read_bytes()
    bundle_sha256 = hashlib.sha256(raw_zip).hexdigest()
    size_bytes = len(raw_zip)

    store.conn.execute(
        """
        INSERT INTO backup_snapshots (
            snapshot_id, company_slug, bundle_filename, bundle_path,
            bundle_sha256, size_bytes, sync_status, hub_url, created_at, synced_at, last_error
        ) VALUES (?, ?, ?, ?, ?, ?, 'local_only', NULL, ?, NULL, NULL)
        """,
        (
            snapshot_id,
            slug,
            bundle_filename,
            nfc(str(bundle_path)),
            bundle_sha256,
            size_bytes,
            created_at,
        ),
    )
    store.conn.commit()

    # Prune old local snapshots beyond `retain_latest`
    all_rows = store.conn.execute(
        "SELECT snapshot_id, bundle_path FROM backup_snapshots WHERE company_slug = ? ORDER BY created_at DESC",
        (slug,),
    ).fetchall()
    for stale in all_rows[max(1, retain_latest) :]:
        try:
            stale_p = Path(str(stale["bundle_path"])).resolve()
            if stale_p.is_relative_to(backups_dir) and stale_p.is_file():
                stale_p.unlink(missing_ok=True)
        except OSError:
            pass

    return {
        "ok": True,
        "snapshot_id": snapshot_id,
        "company_slug": slug,
        "bundle_filename": bundle_filename,
        "bundle_path": nfc(str(bundle_path)),
        "bundle_sha256": bundle_sha256,
        "size_bytes": size_bytes,
        "sync_status": "local_only",
        "created_at": created_at,
    }


def validate_hub_url(hub_url: str) -> str:
    clean = nfc(str(hub_url or "")).strip()
    if not clean:
        return ""
    parsed = urllib.parse.urlsplit(clean)
    scheme = parsed.scheme.lower()
    if scheme not in ("https", "http"):
        raise ValueError(f"Unsupported backup hub URL scheme: {scheme!r} (expected https://)")
    if parsed.username is not None or parsed.password is not None:
        raise ValueError("Backup hub URL must not embed credentials.")
    host = (parsed.hostname or "").strip().lower()
    if not host:
        raise ValueError("Backup hub URL missing hostname.")
    if scheme == "http" and host not in _LOOPBACK_HOSTS:
        raise ValueError("Plain HTTP backup hub URL is only allowed for 127.0.0.1 / localhost testing.")
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or (scheme == "https" and (ip.is_private or ip.is_loopback)):
            raise ValueError(f"Disallowed IP target for backup hub URL: {host}")
    except ValueError as exc:
        if "Disallowed IP" in str(exc):
            raise
    return clean


def save_backup_hub_config(
    company_slug: str,
    *,
    hub_url: str,
    hub_token: str | None = None,
    clear_token: bool = False,
) -> dict[str, Any]:
    validated_url = validate_hub_url(hub_url)
    existing = load_company_secrets(company_slug)
    if validated_url:
        existing["AI_OFFICE_BACKUP_HUB_URL"] = validated_url
    else:
        existing.pop("AI_OFFICE_BACKUP_HUB_URL", None)
    if clear_token:
        existing.pop("AI_OFFICE_BACKUP_HUB_TOKEN", None)
    elif hub_token is not None and str(hub_token).strip():
        existing["AI_OFFICE_BACKUP_HUB_TOKEN"] = nfc(str(hub_token)).strip()

    write_company_secrets(company_slug, existing)

    has_tok = bool(existing.get("AI_OFFICE_BACKUP_HUB_TOKEN", "").strip())
    return {
        "ok": True,
        "company_slug": company_slug,
        "hub_url": validated_url,
        "hub_configured": bool(validated_url),
        "token_configured": has_tok,
        "token_masked": "••••••••" if has_tok else "",
    }


def get_backup_hub_status(
    store: OfficeMemoryStore,
    *,
    company_slug: str | None = None,
) -> dict[str, Any]:
    ensure_backup_schema(store.conn)
    slug = company_slug or resolve_company_identity(store.office_root)["company_slug"]
    secrets = load_company_secrets(slug)
    hub_url = secrets.get("AI_OFFICE_BACKUP_HUB_URL", "").strip()
    has_tok = bool(secrets.get("AI_OFFICE_BACKUP_HUB_TOKEN", "").strip())
    rows = store.conn.execute(
        """
        SELECT snapshot_id, company_slug, bundle_filename, bundle_sha256,
               size_bytes, sync_status, hub_url, created_at, synced_at, last_error
          FROM backup_snapshots
         WHERE company_slug = ?
         ORDER BY created_at DESC
         LIMIT 15
        """,
        (slug,),
    ).fetchall()
    from .github_backup import get_github_backup_status

    return {
        "ok": True,
        "company_slug": slug,
        "hub_url": hub_url,
        "hub_configured": bool(hub_url),
        "token_configured": has_tok,
        "token_masked": "••••••••" if has_tok else "",
        "github": get_github_backup_status(store, company_slug=slug),
        "snapshots": [dict(r) for r in rows],
    }


def sync_pending_backups_to_hub(
    store: OfficeMemoryStore,
    *,
    company_slug: str,
    snapshot_id: str | None = None,
    timeout: float = 15.0,
) -> dict[str, Any]:
    ensure_backup_schema(store.conn)
    secrets = load_company_secrets(company_slug)
    hub_url = validate_hub_url(secrets.get("AI_OFFICE_BACKUP_HUB_URL", ""))
    hub_token = secrets.get("AI_OFFICE_BACKUP_HUB_TOKEN", "").strip()
    if not hub_url:
        return {
            "ok": True,
            "hub_configured": False,
            "synced_count": 0,
            "failed_count": 0,
            "message": "Chưa cấu hình AI_OFFICE_BACKUP_HUB_URL; các bản sao lưu được giữ an toàn ở local_only.",
        }

    if snapshot_id:
        rows = store.conn.execute(
            "SELECT * FROM backup_snapshots WHERE company_slug = ? AND snapshot_id = ?",
            (company_slug, snapshot_id),
        ).fetchall()
    else:
        rows = store.conn.execute(
            """
            SELECT * FROM backup_snapshots
             WHERE company_slug = ? AND sync_status IN ('local_only', 'failed_retry')
             ORDER BY created_at ASC
            """,
            (company_slug,),
        ).fetchall()

    synced_count = 0
    failed_count = 0
    for r in rows:
        sid = str(r["snapshot_id"])
        bpath = Path(str(r["bundle_path"]))
        if not bpath.is_file():
            continue
        payload = bpath.read_bytes()
        headers = {
            "Content-Type": "application/zip",
            "X-VanPhongAI-Company-Slug": company_slug,
            "X-VanPhongAI-Snapshot-Id": sid,
            "X-VanPhongAI-SHA256": str(r["bundle_sha256"]),
            "X-VanPhongAI-Schema-Version": SCHEMA_VERSION,
        }
        if hub_token:
            headers["Authorization"] = f"Bearer {hub_token}"
        try:
            req = urllib.request.Request(hub_url, data=payload, headers=headers, method="POST")
            with _HUB_OPENER.open(req, timeout=timeout) as resp:
                code = int(getattr(resp, "status", 200))
                if not (200 <= code < 300):
                    raise RuntimeError(f"Hub returned HTTP {code}")
            store.conn.execute(
                """
                UPDATE backup_snapshots
                   SET sync_status = 'synced', hub_url = ?, synced_at = ?, last_error = NULL
                 WHERE snapshot_id = ?
                """,
                (hub_url, _now_iso(), sid),
            )
            store.conn.commit()
            synced_count += 1
        except Exception as exc:  # noqa: BLE001
            err_msg = redact_secrets(nfc(str(exc)))[:240]
            store.conn.execute(
                """
                UPDATE backup_snapshots
                   SET sync_status = 'failed_retry', hub_url = ?, last_error = ?
                 WHERE snapshot_id = ?
                """,
                (hub_url, err_msg, sid),
            )
            store.conn.commit()
            failed_count += 1

    return {
        "ok": failed_count == 0,
        "hub_configured": True,
        "synced_count": synced_count,
        "failed_count": failed_count,
    }


def resolve_snapshot_download_path(
    store: OfficeMemoryStore,
    *,
    company_slug: str,
    snapshot_id: str,
) -> Path:
    ensure_backup_schema(store.conn)
    clean_sid = nfc(str(snapshot_id or "")).strip()
    if not _SNAPSHOT_ID_RE.fullmatch(clean_sid) or ".." in clean_sid or "/" in clean_sid or "\\" in clean_sid:
        raise ValueError(f"Invalid snapshot_id: {snapshot_id!r}")
    row = store.conn.execute(
        "SELECT bundle_path FROM backup_snapshots WHERE company_slug = ? AND snapshot_id = ?",
        (company_slug, clean_sid),
    ).fetchone()
    if row is None:
        raise FileNotFoundError(f"Backup snapshot not found: {clean_sid}")
    backups_dir = (resolve_registry_dir() / "backups" / company_slug).resolve()
    resolved = Path(str(row["bundle_path"])).resolve()
    if not resolved.is_relative_to(backups_dir) or not resolved.is_file():
        raise FileNotFoundError(f"Backup archive missing on disk: {clean_sid}")
    return resolved
