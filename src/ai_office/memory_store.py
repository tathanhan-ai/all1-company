"""
Dual-Mode Bi-Temporal Vietnamese Memory Engine v3.0 (`ai_office.memory_store`)
==============================================================================
Combines:
1. Dual-Column Vietnamese SQLite FTS5 (`unicode61 remove_diacritics 2` + `đ/Đ -> d/D` `norm_blob`)
   + 2-Syllable Vietnamese Compound Bigrams + BM25 Collision Gate.
2. Local CPU Neural Vector Search (`sqlite-vec` cosine `vec0` + quantized `Xenova/multilingual-e5-small`
   INT8 ONNX, ~112 MiB RAM, ~10.8ms p50 query latency, fused via weighted RRF).
   Gracefully degrades to VN-FTS5 lexical mode if neural runtime is disabled or absent.
3. Bi-Temporal Truth Lineage (`valid_from`, `valid_until`, `subject_key` auto-supersede,
   and `as_of='YYYY-MM-DD'` point-in-time historical queries -> 0% stale fact leak).
4. Automatic Secret Redaction + Karpathy/Obsidian Markdown Wiki Mirror (`wiki/<dept>/<slug>.md`
   + `wiki/_INDEX.md`) + Atomic Blackboard Sync (`ops/STATE.md`).
"""

from __future__ import annotations

import datetime as dt
import http.client
import importlib.util
import json
import os
import sqlite3 as _stdlib_sqlite3
import struct
import urllib.request
from pathlib import Path
from typing import Any

if hasattr(_stdlib_sqlite3.Connection, "enable_load_extension"):
    sqlite3 = _stdlib_sqlite3
else:
    try:
        import pysqlite3 as sqlite3  # type: ignore[no-redef]
    except ImportError:
        sqlite3 = _stdlib_sqlite3

from .coaching import record_coaching_feedback
from .security import redact_secrets
from .text_vn import extract_vn_search_tokens, fold_vn, nfc, slugify_vn

EMBED_DIM = 384
_SHARED_EMBEDDER: "_OnnxMultilingualE5Embedder | None" = None
_EMBEDDER_LOAD_FAILED = False


def today_iso() -> str:
    return dt.date.today().isoformat()


def now_iso() -> str:
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def _pack_f32(vec: Any) -> bytes:
    vals = vec.tolist() if hasattr(vec, "tolist") else list(vec)
    return struct.pack(f"{len(vals)}f", *vals)


def rrf_fuse(rank_lists: list[list[int]], weights: list[float] | None = None, k: int = 20) -> list[int]:
    """Weighted Reciprocal Rank Fusion over ranked memory IDs."""
    if not rank_lists:
        return []
    if weights is None:
        weights = [1.0] * len(rank_lists)
    scores: dict[int, float] = {}
    for rlist, weight in zip(rank_lists, weights):
        for rank_idx, doc_id in enumerate(rlist):
            scores[doc_id] = scores.get(doc_id, 0.0) + weight * (1.0 / (k + rank_idx + 1))
    return [doc_id for doc_id, _ in sorted(scores.items(), key=lambda x: x[1], reverse=True)]


class _OnnxMultilingualE5Embedder:
    """Lightweight CPU INT8 ONNX wrapper for `Xenova/multilingual-e5-small` (384-d)."""

    REPO_ID = "Xenova/multilingual-e5-small"

    def __init__(self) -> None:
        import numpy as np
        import onnxruntime as ort
        from huggingface_hub import hf_hub_download
        from tokenizers import Tokenizer

        self._np = np
        try:
            model_path = hf_hub_download(self.REPO_ID, "onnx/model_quantized.onnx", local_files_only=True)
            tok_path = hf_hub_download(self.REPO_ID, "tokenizer.json", local_files_only=True)
        except Exception:
            model_path = hf_hub_download(self.REPO_ID, "onnx/model_quantized.onnx")
            tok_path = hf_hub_download(self.REPO_ID, "tokenizer.json")

        self.tokenizer = Tokenizer.from_file(tok_path)
        self.tokenizer.enable_padding(pad_id=1, pad_token="<pad>")
        self.tokenizer.enable_truncation(max_length=512)

        sess_opts = ort.SessionOptions()
        sess_opts.intra_op_num_threads = 2
        self.session = ort.InferenceSession(
            model_path,
            sess_options=sess_opts,
            providers=["CPUExecutionProvider"],
        )
        self.input_names = {inp.name for inp in self.session.get_inputs()}

    def _encode(self, texts: list[str]) -> Any:
        np = self._np
        encs = self.tokenizer.encode_batch(texts)
        input_ids = np.array([e.ids for e in encs], dtype=np.int64)
        attention_mask = np.array([e.attention_mask for e in encs], dtype=np.int64)
        feed: dict[str, Any] = {"input_ids": input_ids, "attention_mask": attention_mask}
        if "token_type_ids" in self.input_names:
            feed["token_type_ids"] = np.zeros_like(input_ids)
        outputs = self.session.run(None, feed)[0]
        mask = np.expand_dims(attention_mask, axis=-1).astype(np.float32)
        pooled = (outputs * mask).sum(axis=1) / np.clip(mask.sum(axis=1), 1e-9, None)
        norms = np.linalg.norm(pooled, axis=1, keepdims=True)
        return (pooled / np.clip(norms, 1e-9, None)).astype(np.float32)

    def embed_passages(self, passages: list[str]) -> Any:
        return self._encode([f"passage: {p}" for p in passages])

    def embed_query(self, query: str) -> Any:
        return self._encode([f"query: {query}"])[0]


def get_shared_embedder() -> _OnnxMultilingualE5Embedder | None:
    global _SHARED_EMBEDDER, _EMBEDDER_LOAD_FAILED
    if _SHARED_EMBEDDER is not None:
        return _SHARED_EMBEDDER
    if _EMBEDDER_LOAD_FAILED:
        return None
    try:
        _SHARED_EMBEDDER = _OnnxMultilingualE5Embedder()
        return _SHARED_EMBEDDER
    except Exception:
        _EMBEDDER_LOAD_FAILED = True
        return None


DUONG_NHUNG = "/api/v5/nhung"  # máy chủ công ty tính véc-tơ hộ các đoạn chat của công ty đó
NHUNG_TOI_DA = 64  # số đoạn chữ mỗi lần hỏi


class MuonMoHinhMayChu:
    """Mô hình tìm kiếm mượn của máy chủ công ty, cho công cụ bộ nhớ chạy trong từng đoạn chat.

    Mỗi đoạn chat tự nạp một bản thì tốn khoảng 450 MB RAM: đội của một công ty là hơn 4 GB, máy 16 GB cạn bộ nhớ và Claude
    Desktop tự đóng các đoạn chat rảnh, kể cả CEO của công ty khác (all1, 23/12/2026). Máy chủ của công ty vốn đã có sẵn một
    bản. Máy chủ không trả lời thì ném `OSError`: lần tìm đó chỉ dùng tìm theo chữ, không nạp bản riêng."""

    def __init__(self, root: Path | str) -> None:
        self.root = Path(root)

    def _hoi(self, loai: str, van_ban: list[str]) -> list[list[float]]:
        from .nhieu_cong_ty import dau_cong_ty, dia_chi_may_chu

        goc = dia_chi_may_chu(self.root)
        if not goc:
            raise OSError("máy chủ công ty đang nghỉ")
        req = urllib.request.Request(
            goc.rstrip("/") + DUONG_NHUNG,
            data=json.dumps({"loai": loai, "van_ban": van_ban}, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json; charset=utf-8", **dau_cong_ty(self.root)},
            method="POST",
        )
        try:
            with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=10) as resp:
                vec = json.loads(resp.read())["vec"]
        except (ValueError, KeyError, TypeError, http.client.HTTPException) as exc:
            raise OSError("máy chủ công ty trả lời không đúng dạng") from exc
        if len(vec) != len(van_ban) or any(len(v) != EMBED_DIM for v in vec):
            raise OSError("máy chủ công ty trả thiếu véc-tơ")
        return vec

    def embed_passages(self, passages: list[str]) -> list[list[float]]:
        return [v for i in range(0, len(passages), NHUNG_TOI_DA) for v in self._hoi("passage", passages[i : i + NHUNG_TOI_DA])]

    def embed_query(self, query: str) -> list[float]:
        return self._hoi("query", [query])[0]


def mo_hinh_cho_doan_chat(root: Path | str) -> MuonMoHinhMayChu | None:
    """Công ty có trong sổ máy thì mượn mô hình của máy chủ; thư mục khác (bản phát triển) thì None: tự nạp như cũ."""
    from .nhieu_cong_ty import cua_thu_muc

    return MuonMoHinhMayChu(root) if cua_thu_muc(root)[1] else None


class OfficeMemoryStore:
    """Bi-Temporal Vietnamese Institutional Memory & Coaching Store (v3.0)."""

    VALID_DEPARTMENTS: tuple[str, ...] = (
        "global",
        "executive",
        "research",
        "marketing",
        "content",
        "creative",
        "ads",
        "offer",
        "sales",
        "finance",
        "tech",
        "qa",
        "analytics",
        "strategy",
        "ops",
    )

    def __init__(
        self,
        db_path: Path | str | None = None,
        office_root: Path | str | None = None,
        *,
        enable_neural: bool = True,
        sync_wiki: bool = True,
        embedder: MuonMoHinhMayChu | None = None,
    ) -> None:
        default_root = Path(os.environ.get("AI_OFFICE_ROOT", Path(__file__).resolve().parents[2]))
        self.office_root = Path(office_root) if office_root else default_root
        if db_path is None:
            env_db = os.environ.get("AI_OFFICE_DB")
            resolved_db: Path | str = Path(env_db) if env_db else (self.office_root / ".memory" / "office_brain.db")
        else:
            resolved_db = db_path

        self.is_memory_db = str(resolved_db) == ":memory:"
        if not self.is_memory_db:
            Path(resolved_db).parent.mkdir(parents=True, exist_ok=True)
        self.db_path_str = str(resolved_db)
        self.sync_wiki_enabled = sync_wiki and not self.is_memory_db

        self.conn = sqlite3.connect(self.db_path_str, timeout=15.0, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row
        if not self.is_memory_db:
            self.conn.execute("PRAGMA journal_mode=WAL;")
        self.conn.execute("PRAGMA foreign_keys=ON;")

        self.vec_enabled = False
        self.embedder: _OnnxMultilingualE5Embedder | MuonMoHinhMayChu | None = None
        if enable_neural and hasattr(self.conn, "enable_load_extension"):
            try:
                # Nạp thẳng tệp mở rộng: `import sqlite_vec` kéo theo numpy, mỗi đoạn chat giữ thêm hơn 200 MB bộ nhớ ảo.
                goi = importlib.util.find_spec("sqlite_vec")
                if goi is None or not goi.origin:
                    raise ImportError("sqlite_vec")
                self.conn.enable_load_extension(True)
                self.conn.load_extension(str(Path(goi.origin).with_name("vec0")))
                self.conn.enable_load_extension(False)
                self.embedder = embedder or get_shared_embedder()
                if self.embedder is not None:
                    self.vec_enabled = True
            except Exception:
                self.vec_enabled = False

        self._init_schema()
        if self.vec_enabled and not isinstance(self.embedder, MuonMoHinhMayChu):  # mượn: máy chủ tự bù lúc nó khởi động
            self._backfill_missing_vectors()

    def close(self) -> None:
        self.conn.close()

    def _init_schema(self) -> None:
        self.conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS memories (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                external_id TEXT,
                department TEXT NOT NULL DEFAULT 'global',
                category TEXT NOT NULL DEFAULT 'fact',
                subject_key TEXT,
                title TEXT NOT NULL,
                content TEXT NOT NULL,
                tags TEXT DEFAULT '',
                norm_blob TEXT NOT NULL,
                source_ref TEXT,
                valid_from TEXT NOT NULL,
                valid_until TEXT,
                status TEXT NOT NULL DEFAULT 'active',
                superseded_by INTEGER,
                pinned INTEGER NOT NULL DEFAULT 0,
                created_by TEXT DEFAULT 'agent',
                created_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_memories_subject
                ON memories(subject_key, status);
            CREATE INDEX IF NOT EXISTS idx_memories_dept_status
                ON memories(department, status, pinned);
            CREATE INDEX IF NOT EXISTS idx_memories_temporal
                ON memories(valid_from, valid_until, status);

            CREATE VIRTUAL TABLE IF NOT EXISTS memories_fts USING fts5(
                title,
                content,
                tags,
                norm_blob,
                subject_key,
                tokenize='unicode61 remove_diacritics 2'
            );

            CREATE TRIGGER IF NOT EXISTS memories_ai AFTER INSERT ON memories BEGIN
                INSERT INTO memories_fts(rowid, title, content, tags, norm_blob, subject_key)
                VALUES (new.id, new.title, new.content, COALESCE(new.tags, ''), new.norm_blob, COALESCE(new.subject_key, ''));
            END;

            CREATE TRIGGER IF NOT EXISTS memories_ad AFTER DELETE ON memories BEGIN
                DELETE FROM memories_fts WHERE rowid = old.id;
            END;

            CREATE TRIGGER IF NOT EXISTS memories_au AFTER UPDATE ON memories BEGIN
                DELETE FROM memories_fts WHERE rowid = old.id;
                INSERT INTO memories_fts(rowid, title, content, tags, norm_blob, subject_key)
                VALUES (new.id, new.title, new.content, COALESCE(new.tags, ''), new.norm_blob, COALESCE(new.subject_key, ''));
            END;

            CREATE TABLE IF NOT EXISTS coaching_candidates (
                pattern_hash TEXT PRIMARY KEY,
                department TEXT NOT NULL,
                rule_summary TEXT NOT NULL,
                wrong_pattern TEXT,
                right_pattern TEXT,
                diff_excerpt TEXT,
                occurrences INTEGER NOT NULL DEFAULT 1,
                promoted INTEGER NOT NULL DEFAULT 0,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS coaching_lessons (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                department TEXT NOT NULL,
                rule_summary TEXT NOT NULL,
                wrong_pattern TEXT,
                right_pattern TEXT,
                diff_excerpt TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS handoffs (
                department TEXT PRIMARY KEY,
                working_on TEXT NOT NULL,
                completed TEXT,
                blocked_by TEXT,
                next_steps TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );
            """
        )
        # Ensure `external_id` and `confidence_tier` exist when upgrading an older SQLite DB
        if "viec_mo" not in {r[1] for r in self.conn.execute("PRAGMA table_info(handoffs)").fetchall()}:
            self.conn.execute("ALTER TABLE handoffs ADD COLUMN viec_mo TEXT NOT NULL DEFAULT '[]'")
        cols = {r[1] for r in self.conn.execute("PRAGMA table_info(memories)").fetchall()}
        if "external_id" not in cols:
            self.conn.execute("ALTER TABLE memories ADD COLUMN external_id TEXT;")
        if "confidence_tier" not in cols:
            self.conn.execute("ALTER TABLE memories ADD COLUMN confidence_tier TEXT NOT NULL DEFAULT 'VERIFIED';")

        if self.vec_enabled:
            self.conn.execute(
                f"CREATE VIRTUAL TABLE IF NOT EXISTS memories_vec USING vec0("
                f"rowid INTEGER PRIMARY KEY, embedding float[{EMBED_DIM}] distance_metric=cosine)"
            )
        self.conn.commit()

    def _format_embedding_passage(self, dept: str, title: str, content: str, tags: str) -> str:
        prefix = f"[{dept}]"
        if tags:
            prefix += f" {tags}:"
        if title and title.lower() not in content.lower():
            return f"{prefix} {title} — {content}"
        return f"{prefix} {content}"

    def _backfill_missing_vectors(self) -> None:
        if not self.vec_enabled or self.embedder is None:
            return
        # Mục đã rời kho trong lượt dọn đêm (`tri_nho_dem`, chạy không nạp phần véc-tơ) thì véc-tơ của nó cũng đi.
        self.conn.execute("DELETE FROM memories_vec WHERE rowid NOT IN (SELECT id FROM memories)")
        self.conn.commit()
        missing = self.conn.execute(
            """
            SELECT m.id, m.department, m.title, m.content, m.tags
            FROM memories m
            LEFT JOIN memories_vec v ON v.rowid = m.id
            WHERE v.rowid IS NULL
            """
        ).fetchall()
        if not missing:
            return
        texts = [
            self._format_embedding_passage(r["department"], r["title"], r["content"], r["tags"] or "")
            for r in missing
        ]
        vecs = self.embedder.embed_passages(texts)
        for row, vec in zip(missing, vecs):
            self.conn.execute(
                "INSERT INTO memories_vec(rowid, embedding) VALUES (?, ?)",
                (int(row["id"]), _pack_f32(vec)),
            )
        self.conn.commit()

    def expire_outdated(self, reference_date: str | None = None) -> int:
        ref = reference_date or today_iso()
        cur = self.conn.execute(
            """
            UPDATE memories
            SET status = 'expired'
            WHERE status = 'active'
              AND valid_until IS NOT NULL
              AND valid_until != ''
              AND valid_until < ?
            """,
            (ref,),
        )
        self.conn.commit()
        return cur.rowcount

    def duong_ban_soi(self, department: str, subject_key: str) -> Path:
        """Tệp bản soi của một chủ đề trong `wiki/<phòng>/`."""
        dept = nfc(department).lower().strip()
        if dept not in self.VALID_DEPARTMENTS:
            dept = "global"
        return (self.office_root / "wiki" / dept / f"{slugify_vn(subject_key.replace('/', '-'))}.md").resolve()

    def sync_wiki_mirror(self, *, department: str, subject_key: str | None, fallback_title: str) -> str | None:
        if not self.sync_wiki_enabled:
            return None
        dept = nfc(department).lower().strip()
        if dept not in self.VALID_DEPARTMENTS:
            dept = "global"
        wiki_root = (self.office_root / "wiki").resolve()
        dept_dir = (wiki_root / dept).resolve()
        if dept_dir.parent != wiki_root:
            raise ValueError(f"Unsafe wiki mirror department directory: {dept_dir}")
        dept_dir.mkdir(parents=True, exist_ok=True)

        if subject_key:
            rows = self.conn.execute(
                "SELECT * FROM memories WHERE subject_key = ? ORDER BY id DESC",
                (subject_key,),
            ).fetchall()
            page_path = self.duong_ban_soi(dept, subject_key)
        else:
            page_path = (dept_dir / f"{slugify_vn(fallback_title)}.md").resolve()
            rows = self.conn.execute(
                "SELECT * FROM memories WHERE department = ? AND title = ? ORDER BY id DESC",
                (dept, fallback_title),
            ).fetchall()

        # Strict guard: mirror writes ONLY to wiki/<department>/<slug>.md — NEVER top-level canonical wiki/*.md!
        if page_path.parent != dept_dir or page_path.parent == wiki_root:
            raise ValueError(f"Refusing to overwrite top-level wiki path: {page_path}")
        if rows:
            latest = rows[0]
            latest_tier = latest["confidence_tier"] if "confidence_tier" in latest.keys() else "VERIFIED"
            md = [
                "---",
                f'title: "{latest["title"]}"',
                f"department: {dept}",
                f"category: {latest['category']}",
                f"subject_key: {subject_key or ''}",
                f"confidence_tier: {latest_tier}",
                f"updated_at: {today_iso()}",
                "---",
                "",
                f"# {latest['title']}",
                "",
                "## Sự thật đang hiệu lực (Active Truth)",
            ]
            for r in [x for x in rows if x["status"] == "active"]:
                r_tier = r["confidence_tier"] if "confidence_tier" in r.keys() else "VERIFIED"
                tier_tag = " | HYPOTHESIS — CHƯA DUYỆT" if r_tier != "VERIFIED" else ""
                md.append(f"- **[#{r['id']} | Hiệu lực từ {r['valid_from']}{tier_tag}]** {r['content']}")
                if r["source_ref"]:
                    md.append(f"  - *Nguồn kiểm chứng:* `{r['source_ref']}`")
                if r["valid_until"]:
                    md.append(f"  - *Hiệu lực đến:* `{r['valid_until']}`")
                if r["tags"]:
                    md.append(f"  - *Tags đồng nghĩa:* `{r['tags']}`")

            # Chỉ ghi số bản cũ: chép cả lịch sử thì tệp phình gấp nhiều lần trang gốc và AI đọc nhầm điều đã hết hiệu lực.
            if so_cu := sum(1 for x in rows if x["status"] != "active"):
                md.append(f"\n*Có {so_cu} bản cũ đã hết hiệu lực. Cần xem thì tra trí nhớ với `include_history` hoặc `as_of`.*")
            md.append("")
            page_path.write_text(nfc("\n".join(md)), encoding="utf-8")

        active_all = self.conn.execute(
            """
            SELECT id, department, category, subject_key, title, valid_from
            FROM memories
            WHERE status = 'active'
            ORDER BY department ASC, pinned DESC, id DESC
            LIMIT 250
            """
        ).fetchall()
        idx_lines = [
            "# Mục Lục Kho Tri Thức Sống — Văn Phòng AI (`wiki/_INDEX.md`)",
            "",
            "> Tự động biên dịch theo kiến trúc Karpathy LLM Wiki (UTF-8 NFC). Mở bằng Obsidian để duyệt đồ thị tri thức.",
            "",
            "| ID | Phòng ban | Loại | Chủ đề / Tiêu đề | Tệp Wiki | Cập nhật |",
            "| :-: | :--- | :--- | :--- | :--- | :--- |",
        ]
        for r in active_all:
            r_dept = r["department"] if r["department"] in self.VALID_DEPARTMENTS else "global"
            s_slug = slugify_vn((r["subject_key"] or r["title"]).replace("/", "-"))
            rel_link = f"{r_dept}/{s_slug}.md"
            idx_lines.append(
                f"| #{r['id']} | `{r_dept}` | `{r['category']}` | {r['title']} | [{rel_link}]({rel_link}) | {r['valid_from']} |"
            )
        idx_lines.append("")
        wiki_root.mkdir(parents=True, exist_ok=True)
        (wiki_root / "_INDEX.md").write_text(nfc("\n".join(idx_lines)), encoding="utf-8")
        return str(page_path)

    def remember(
        self,
        *,
        title: str,
        content: str,
        department: str = "global",
        category: str = "fact",
        subject_key: str | None = None,
        tags: list[str] | str | None = None,
        source_ref: str | None = None,
        valid_from: str | None = None,
        valid_until: str | None = None,
        pinned: bool = False,
        created_by: str = "agent",
        external_id: str | None = None,
        confidence_tier: str = "VERIFIED",
    ) -> dict[str, Any]:
        self.expire_outdated()
        title_nfc = redact_secrets(nfc(title).strip())
        content_nfc = redact_secrets(nfc(content).strip())
        dept = nfc(department).lower().strip()
        if dept not in self.VALID_DEPARTMENTS:
            dept = "global"
        cat = nfc(category).lower().strip()
        conf_tier = nfc(confidence_tier).upper().strip()
        if conf_tier not in ("VERIFIED", "HYPOTHESIS"):
            conf_tier = "HYPOTHESIS"

        if cat in ("competitor", "metric") and not (source_ref and source_ref.strip()):
            return {
                "ok": False,
                "error": (
                    "Sự thật thuộc nhóm 'competitor' hoặc 'metric' BẮT BUỘC phải có `source_ref` "
                    "(URL, mã FACT-xxx, hoặc đường dẫn báo cáo gốc) để chống bịa số liệu."
                ),
            }

        if isinstance(tags, list):
            tags_str = " | ".join(redact_secrets(nfc(str(t)).strip()) for t in tags if str(t).strip())
        elif isinstance(tags, str):
            tags_str = redact_secrets(nfc(tags).strip())
        else:
            tags_str = ""

        norm_key = fold_vn(subject_key).replace(" ", "-") if subject_key and subject_key.strip() else None
        v_from = nfc(valid_from).strip() if valid_from and valid_from.strip() else today_iso()
        v_until = nfc(valid_until).strip() if valid_until and valid_until.strip() else None

        initial_status = "active"
        if v_until and v_until < today_iso():
            initial_status = "expired"

        superseded_ids: list[int] = []
        if norm_key and initial_status == "active":
            old_rows = self.conn.execute(
                "SELECT id, valid_from, valid_until FROM memories WHERE subject_key = ? AND status = 'active'",
                (norm_key,),
            ).fetchall()
            superseded_ids = [int(r["id"]) for r in old_rows]

        norm_blob = fold_vn(f"{title_nfc} {content_nfc} {tags_str} {norm_key or ''}")
        vec = None  # tính trước khi mở giao dịch ghi: hỏi máy chủ mà giữ khoá kho thì nơi khác phải đứng chờ
        if self.vec_enabled and self.embedder is not None:
            try:
                vec = self.embedder.embed_passages([self._format_embedding_passage(dept, title_nfc, content_nfc, tags_str)])[0]
            except OSError:
                pass  # máy chủ công ty chưa trả lời: ghi nhớ vẫn xong, máy chủ bù véc-tơ lần khởi động sau
        cur = self.conn.execute(
            """
            INSERT INTO memories (
                external_id, department, category, subject_key, title, content, tags, norm_blob,
                source_ref, valid_from, valid_until, status, pinned, created_by, created_at, confidence_tier
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                external_id,
                dept,
                cat,
                norm_key,
                title_nfc,
                content_nfc,
                tags_str,
                norm_blob,
                redact_secrets(nfc(source_ref).strip()) if source_ref else None,
                v_from,
                v_until,
                initial_status,
                1 if pinned else 0,
                nfc(created_by).strip() or "agent",
                now_iso(),
                conf_tier,
            ),
        )
        new_id = int(cur.lastrowid)

        if superseded_ids:
            # Close old validity window cleanly (day before new `v_from` when possible)
            try:
                closed_until = (dt.date.fromisoformat(v_from) - dt.timedelta(days=1)).isoformat()
            except ValueError:
                closed_until = v_from
            for old_id in superseded_ids:
                old_row = self.conn.execute(
                    "SELECT valid_from, valid_until FROM memories WHERE id = ?", (old_id,)
                ).fetchone()
                effective_until = old_row["valid_until"]
                if not effective_until:
                    effective_until = closed_until if closed_until >= old_row["valid_from"] else v_from
                self.conn.execute(
                    """
                    UPDATE memories
                    SET status = 'superseded',
                        superseded_by = ?,
                        valid_until = ?
                    WHERE id = ?
                    """,
                    (new_id, effective_until, old_id),
                )

        if vec is not None:
            self.conn.execute(
                "INSERT OR REPLACE INTO memories_vec(rowid, embedding) VALUES (?, ?)",
                (new_id, _pack_f32(vec)),
            )

        self.conn.commit()
        wiki_page = self.sync_wiki_mirror(department=dept, subject_key=norm_key, fallback_title=title_nfc)
        return {
            "ok": True,
            "id": new_id,
            "external_id": external_id,
            "department": dept,
            "subject_key": norm_key,
            "status": initial_status,
            "confidence_tier": conf_tier,
            "neural_indexed": vec is not None,
            "superseded_old_ids": superseded_ids,
            "wiki_page": wiki_page,
        }

    def _build_fts_expressions(self, query: str) -> tuple[str, str]:
        kept_orig, kept_folded, bigrams = extract_vn_search_tokens(query)
        if not kept_folded:
            return "", ""

        strict_clauses: list[str] = []
        for orig, fld in zip(kept_orig[:8], kept_folded[:8]):
            safe_o = orig.replace('"', "")
            safe_f = fld.replace('"', "")
            if safe_o != safe_f:
                strict_clauses.append(f'("{safe_o}"* OR norm_blob:"{safe_f}"*)')
            else:
                strict_clauses.append(f'("{safe_f}"* OR norm_blob:"{safe_f}"*)')
        strict_q = " AND ".join(strict_clauses)

        or_clauses: list[str] = []
        for bg in bigrams[:12]:
            safe_bg = bg.replace('"', "")
            if safe_bg == fold_vn(safe_bg):
                or_clauses.append(f'"{safe_bg}"')
                or_clauses.append(f'norm_blob:"{safe_bg}"')
            else:
                or_clauses.append(f'"{safe_bg}"')
                or_clauses.append(f'norm_blob:"{fold_vn(safe_bg)}"')

        for orig, fld in zip(kept_orig[:12], kept_folded[:12]):
            safe_o = orig.replace('"', "")
            safe_f = fld.replace('"', "")
            or_clauses.append(f'"{safe_o}"*')
            or_clauses.append(f'norm_blob:"{safe_f}"*')

        return strict_q, " OR ".join(dict.fromkeys(or_clauses))

    def _is_row_temporally_valid(self, row: sqlite3.Row, as_of: str | None, include_history: bool) -> bool:
        if as_of and as_of.strip():
            pt = as_of.strip()
            if row["valid_from"] > pt:
                return False
            v_until = row["valid_until"]
            if v_until and v_until < pt:
                return False
            # Handle same-day supersede edge case (`valid_until == pt` and already superseded on `pt`)
            if v_until and v_until == pt and row["status"] == "superseded" and row["valid_from"] == pt:
                return False
            return True
        if include_history:
            return True
        return row["status"] == "active" and (not row["valid_until"] or row["valid_until"] >= today_iso())

    def recall(
        self,
        *,
        query: str,
        department: str | None = None,
        strict_department: bool = False,
        as_of: str | None = None,
        limit: int = 8,
        include_history: bool = False,
        verified_only: bool = False,
    ) -> dict[str, Any]:
        self.expire_outdated()
        q_nfc = nfc(query).strip()
        if not q_nfc:
            return {"ok": True, "query": "", "mode": "empty_query", "count": 0, "results": []}

        pref_dept = nfc(department).strip().lower() if department else "global"
        strict_q, hybrid_q = self._build_fts_expressions(q_nfc)

        def _fts_query(match_expr: str, top_n: int = 20) -> list[tuple[int, float]]:
            if not match_expr:
                return []
            rows = self.conn.execute(
                """
                SELECT
                    m.id, m.department, m.valid_from, m.valid_until, m.status, m.confidence_tier,
                    -bm25(memories_fts, 2.8, 2.0, 2.4, 1.4, 2.0) AS pos_bm25
                FROM memories_fts
                JOIN memories m ON m.id = memories_fts.rowid
                WHERE memories_fts MATCH ?
                ORDER BY bm25(memories_fts, 2.8, 2.0, 2.4, 1.4, 2.0) ASC
                LIMIT ?
                """,
                (match_expr, top_n * 2),
            ).fetchall()
            scored: list[tuple[int, float]] = []
            for r in rows:
                if not self._is_row_temporally_valid(r, as_of, include_history):
                    continue
                if verified_only and (r["confidence_tier"] or "VERIFIED") != "VERIFIED":
                    continue
                if strict_department and pref_dept not in ("all", "") and r["department"] not in (pref_dept, "global"):
                    continue
                scored.append((int(r["id"]), float(r["pos_bm25"])))
                if len(scored) >= top_n:
                    break
            return scored

        # 1. Lexical VN-FTS5 Candidate Ranking (Strict AND + Score-Gated Bigram OR)
        strict_scored = _fts_query(strict_q, top_n=15)
        hybrid_scored = _fts_query(hybrid_q, top_n=20)

        strict_ids: list[int] = [mid for mid, _ in strict_scored]
        fts_ranked_ids: list[int] = list(strict_ids)
        seen_fts = set(fts_ranked_ids)
        # Gate out weak single-syllable Vietnamese collisions (e.g. lone 'hàng' or 'trình') when neural is active
        qv = None
        if self.vec_enabled and self.embedder is not None:
            try:
                qv = self.embedder.embed_query(q_nfc)
            except OSError:
                qv = None  # máy chủ công ty chưa trả lời: lần này chỉ tìm theo chữ
        bm25_gate = 4.5 if qv is not None else 1.2
        for mid, score in hybrid_scored:
            if mid not in seen_fts and score >= bm25_gate:
                fts_ranked_ids.append(mid)
                seen_fts.add(mid)

        # 2. Neural `sqlite-vec` Candidate Ranking (Multilingual-E5-Small INT8 ONNX)
        vec_ranked_ids: list[int] = []
        if qv is not None:
            total_docs = max(30, int(self.conn.execute("SELECT COUNT(*) FROM memories").fetchone()[0]))
            k_search = min(total_docs, max(30, limit * 5))
            # Chỉ tìm trong bản đang dùng, trừ khi hỏi chuyện cũ: kho có 95% là bản cũ của trang, để chúng vào thì trong 30 kết
            # quả gần nhất chỉ còn 1 đến 6 trang đang dùng trên 13 (all1, 24/12/2026).
            con_dung = "" if include_history or (as_of and as_of.strip()) else (
                "AND v.rowid IN (SELECT id FROM memories WHERE status = 'active')"
            )
            v_rows = self.conn.execute(
                f"""
                SELECT m.id, m.department, m.valid_from, m.valid_until, m.status, m.confidence_tier, v.distance
                FROM memories_vec v
                JOIN memories m ON m.id = v.rowid
                WHERE v.embedding MATCH ? AND k = ? {con_dung}
                ORDER BY v.distance ASC
                """,
                (_pack_f32(qv), k_search),
            ).fetchall()
            for r in v_rows:
                if not self._is_row_temporally_valid(r, as_of, include_history):
                    continue
                if verified_only and (r["confidence_tier"] or "VERIFIED") != "VERIFIED":
                    continue
                if strict_department and pref_dept not in ("all", "") and r["department"] not in (pref_dept, "global"):
                    continue
                if float(r["distance"]) <= 0.35:
                    vec_ranked_ids.append(int(r["id"]))
                if len(vec_ranked_ids) >= 15:
                    break

        if self.vec_enabled and vec_ranked_ids:
            fused_ids = rrf_fuse([strict_ids, fts_ranked_ids, vec_ranked_ids], weights=[1.15, 0.85, 1.35], k=20)
            mode = "hybrid_vn_fts5_plus_e5_vec_rrf"
        else:
            # Lexical-only fallback
            if not fts_ranked_ids and hybrid_scored:
                fts_ranked_ids = [mid for mid, sc in hybrid_scored if sc >= 1.0]
            fused_ids = fts_ranked_ids
            mode = "lexical_vn_fts5_bigram"

        if not fused_ids:
            return {
                "ok": True,
                "query": q_nfc,
                "as_of": as_of,
                "verified_only": verified_only,
                "fallback_notice": "chưa đủ dữ liệu",
                "mode": mode,
                "count": 0,
                "results": [],
            }

        top_ids = fused_ids[:limit]
        placeholders = ",".join("?" for _ in top_ids)
        fetched = {
            int(r["id"]): r
            for r in self.conn.execute(
                f"SELECT * FROM memories WHERE id IN ({placeholders})",
                top_ids,
            ).fetchall()
        }

        results: list[dict[str, Any]] = []
        for rank_pos, mid in enumerate(top_ids, start=1):
            r = fetched.get(mid)
            if r is None:
                continue
            results.append(
                {
                    "rank": rank_pos,
                    "id": int(r["id"]),
                    "external_id": r["external_id"],
                    "department": r["department"],
                    "category": r["category"],
                    "subject_key": r["subject_key"],
                    "title": r["title"],
                    "content": r["content"],
                    "tags": r["tags"],
                    "source_ref": r["source_ref"],
                    "valid_from": r["valid_from"],
                    "valid_until": r["valid_until"],
                    "status": r["status"],
                    "superseded_by": r["superseded_by"],
                    "pinned": bool(r["pinned"]),
                    "confidence_tier": r["confidence_tier"] if "confidence_tier" in r.keys() else "VERIFIED",
                }
            )

        return {
            "ok": True,
            "query": q_nfc,
            "as_of": as_of,
            "verified_only": verified_only,
            "mode": mode,
            "neural_active": qv is not None,
            "count": len(results),
            "results": results,
        }

    def learn_from_feedback(
        self,
        *,
        department: str,
        rule_summary: str,
        pattern_key: str | None = None,
        wrong_pattern: str | None = None,
        right_pattern: str | None = None,
        ai_draft: str | None = None,
        ceo_final: str | None = None,
        force_promote: bool = False,
    ) -> dict[str, Any]:
        return record_coaching_feedback(
            self,
            department=department,
            rule_summary=redact_secrets(rule_summary),
            pattern_key=pattern_key,
            wrong_pattern=redact_secrets(wrong_pattern) if wrong_pattern else None,
            right_pattern=redact_secrets(right_pattern) if right_pattern else None,
            ai_draft=redact_secrets(ai_draft) if ai_draft else None,
            ceo_final=redact_secrets(ceo_final) if ceo_final else None,
            force_promote=force_promote,
            office_root=self.office_root,
        )

    def save_handoff(
        self,
        *,
        department: str,
        working_on: str,
        next_steps: str,
        completed: str = "",
        blocked_by: str = "Không có",
        viec_mo: Any = None,
    ) -> dict[str, Any]:
        from .ban_giao_ca import dong_doc, gio_vn, xet, xet_chu

        dept = nfc(department).strip().lower()
        ts = now_iso()
        dong_mo, can_sua = xet(viec_mo, dt.datetime.now(dt.timezone.utc))
        can_sua += xet_chu(working_on=working_on, next_steps=next_steps, blocked_by=blocked_by)
        self.conn.execute(
            """
            INSERT INTO handoffs (department, working_on, completed, blocked_by, next_steps, updated_at, viec_mo)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(department) DO UPDATE SET
                working_on = excluded.working_on,
                completed = excluded.completed,
                blocked_by = excluded.blocked_by,
                next_steps = excluded.next_steps,
                updated_at = excluded.updated_at,
                viec_mo = excluded.viec_mo
            """,
            (
                dept,
                redact_secrets(nfc(working_on).strip()),
                redact_secrets(nfc(completed).strip()),
                redact_secrets(nfc(blocked_by).strip()),
                redact_secrets(nfc(next_steps).strip()),
                ts,
                json.dumps(dong_mo, ensure_ascii=False),
            ),
        )
        self.conn.commit()

        state_path: str | None = None
        if not self.is_memory_db:
            rows = self.conn.execute("SELECT * FROM handoffs ORDER BY department ASC").fetchall()
            state_file = self.office_root / "ops" / "STATE.md"
            state_file.parent.mkdir(parents=True, exist_ok=True)
            md_lines = [
                "# Bảng Điều Phối Trạng Thái Văn Phòng AI (`ops/STATE.md`)",
                "",
                "> Đồng bộ nguyên tử từ `office_brain.db`. Mỗi phòng sở hữu 1 dòng trạng thái.",
                "",
                "| Phòng ban | Đang thực hiện | Vướng mắc (Blocked) | Bước bàn giao tiếp theo | Cập nhật lúc (giờ Việt Nam) |",
                "| :--- | :--- | :--- | :--- | :--- |",
            ]
            for r in rows:
                md_lines.append(
                    f"| `{r['department']}` | {r['working_on']} | {r['blocked_by'] or 'Không'} "
                    f"| {r['next_steps']} | {gio_vn(r['updated_at'])} |"
                )
            for r in rows:
                if dong := dong_doc(r["viec_mo"], toi_da=20):
                    md_lines += ["", f"## Việc còn dở của `{r['department']}`", "", *(f"- {d[4:]}" for d in dong)]
            md_lines.append("")
            state_file.write_text("\n".join(md_lines), encoding="utf-8")
            state_path = str(state_file)

        kq: dict[str, Any] = {"ok": True, "department": dept, "state_file": state_path, "updated_at": ts}
        if can_sua:
            kq["can_sua"] = can_sua
            kq["cach_lam"] = "Đã lưu, nhưng người nhận sẽ không hiểu các chỗ trên. Sửa rồi gọi save_handoff lại một lần."
        return kq

    def build_startup_brief(self, *, department: str = "global", max_chars: int = 7000) -> str:
        self.expire_outdated()
        dept = nfc(department).strip().lower()

        pinned_rows = self.conn.execute(
            """
            SELECT id, department, category, title, content
            FROM memories
            WHERE status = 'active' AND pinned = 1
            ORDER BY CASE WHEN department IN (?, 'global') THEN 0 ELSE 1 END, id DESC
            LIMIT 12
            """,
            (dept,),
        ).fetchall()

        handoffs = self.conn.execute(
            "SELECT * FROM handoffs ORDER BY CASE WHEN department = ? THEN 0 ELSE 1 END, updated_at DESC LIMIT 8",
            (dept,),
        ).fetchall()

        lessons = self.conn.execute(
            """
            SELECT id, department, rule_summary, wrong_pattern
            FROM coaching_lessons
            WHERE department IN (?, 'global')
            ORDER BY id DESC
            LIMIT 8
            """,
            (dept,),
        ).fetchall()

        engine_badge = "Hybrid VN-FTS5 + E5-Small INT8 Vec" if self.vec_enabled else "Lexical VN-FTS5"
        sections = [
            f"=== AI OFFICE BRIEF (Phòng: {dept.upper()} | Ngày: {today_iso()} | Engine: {engine_badge}) ==="
        ]

        from .loi_chu import dong_moi_nhat

        if dieu := dong_moi_nhat(self.conn):
            # Đứng đầu: tóm tắt dài quá thì cắt từ cuối, điều chủ vừa chốt không được rơi mất.
            sections.append("\n[0. Điều chủ đã chốt, đang hiệu lực (mới hơn sổ tay)]")
            sections += dieu

        if handoffs:
            from .ban_giao_ca import dong_doc, gio_vn

            sections.append("\n[1. Bàn giao phiên trước & Trạng thái Blackboard]")
            for h in handoffs:
                sections.append(
                    f"- [{h['department']}, {gio_vn(h['updated_at'])}] Đang làm: {h['working_on']} | Tiếp theo: {h['next_steps']}"
                    + (f" | Nghẽn: {h['blocked_by']}" if h["blocked_by"] and h["blocked_by"] != "Không có" else "")
                )
                if h["department"] == dept or dept == "global":
                    sections += dong_doc(h["viec_mo"], toi_da=10 if h["department"] == dept else 3)

        if lessons:
            sections.append("\n[2. Luật đã học từ bản sửa của CEO (BẮT BUỘC TUÂN THỦ)]")
            for l in lessons:
                line = f"- (#{l['id']}/{l['department']}) {l['rule_summary']}"
                if l["wrong_pattern"]:
                    line += f" [Cấm: {l['wrong_pattern']}]"
                sections.append(line)

        if pinned_rows:
            sections.append("\n[3. Sự thật cốt lõi đang hiệu lực (Active Pinned Facts)]")
            from .wiki_sync import _rut_gon_trang

            for p in pinned_rows:
                la_trang = p["category"] == "canonical_wiki"
                sections.append(f"- [{p['category']}] {p['title']}: {_rut_gon_trang(p['content'], 1500) if la_trang else p['content']}")

        if not self.is_memory_db:
            from .skill_evolution import collect_department_overlay_digest

            overlay_digest = collect_department_overlay_digest(
                self.conn,
                self.office_root,
                department=dept,
                max_chars=900,
            )
            if overlay_digest:
                sections.append("\n[4. Chuẩn riêng công ty theo Kỹ năng (rieng-cong-ty.md)]")
                sections.append(overlay_digest)

        brief = "\n".join(sections)
        if len(brief) > max_chars:
            cat = brief[: max_chars - 90].rsplit("\n", 1)[0]  # cắt giữa hai dòng, không giữa câu
            brief = f"{cat}\n...(còn nữa, đã giới hạn độ dài; gọi `memory_recall` hoặc đọc `wiki/` để xem tiếp)..."
        return brief

    def stats(self) -> dict[str, Any]:
        counts = dict(self.conn.execute("SELECT status, COUNT(*) FROM memories GROUP BY status").fetchall())
        by_dept = dict(
            self.conn.execute(
                "SELECT department, COUNT(*) FROM memories WHERE status = 'active' GROUP BY department"
            ).fetchall()
        )
        lessons_cnt = int(self.conn.execute("SELECT COUNT(*) FROM coaching_lessons").fetchone()[0])
        staged_cnt = int(
            self.conn.execute("SELECT COUNT(*) FROM coaching_candidates WHERE promoted = 0").fetchone()[0]
        )
        handoffs_cnt = int(self.conn.execute("SELECT COUNT(*) FROM handoffs").fetchone()[0])
        vec_cnt = 0
        if self.vec_enabled:
            vec_cnt = int(self.conn.execute("SELECT COUNT(*) FROM memories_vec").fetchone()[0])
        return {
            "db_path": self.db_path_str,
            "neural_vec_enabled": self.vec_enabled,
            "vector_embeddings_count": vec_cnt,
            "memories_by_status": counts,
            "active_by_department": by_dept,
            "promoted_lessons": lessons_cnt,
            "staged_candidates": staged_cnt,
            "active_handoffs": handoffs_cnt,
        }
