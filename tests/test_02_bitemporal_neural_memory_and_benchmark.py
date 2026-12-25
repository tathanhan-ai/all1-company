"""Test Suite 02: Bi-Temporal Neural + VN-FTS5 Memory Engine & 20-Query Scientific Benchmark."""

from __future__ import annotations

from pathlib import Path

from ai_office.eval_harness import run_full_scientific_benchmark
from ai_office.memory_store import OfficeMemoryStore


def test_bitemporal_supersede_time_travel_and_wiki_mirror(tmp_path: Path) -> None:
    db_file = tmp_path / ".memory" / "test_brain.db"
    store = OfficeMemoryStore(db_path=db_file, office_root=tmp_path, enable_neural=True, sync_wiki=True)
    assert store.vec_enabled is True

    # Competitor/metric facts without source_ref must be rejected
    bad = store.remember(title="Số liệu trôi nổi", content="Thị phần 99%", category="metric", source_ref="")
    assert bad["ok"] is False

    # 1. Insert Q1-Q3 price
    r1 = store.remember(
        title="Giá gói Pro Q1-Q3",
        content="Giá gói Pro là 6.000.000đ/tháng kèm khóa đào tạo sk-ant-secret1234567890abcdef",
        department="marketing",
        subject_key="pricing/pro-plan",
        valid_from="2026-01-01",
        tags=["giá gói Pro", "6 triệu"],
    )
    assert r1["ok"] is True

    # Secret must never persist in SQLite or Obsidian Wiki
    stored_row = store.conn.execute("SELECT content FROM memories WHERE id = ?", (r1["id"],)).fetchone()
    assert "sk-ant-" not in stored_row["content"]
    assert "REDACTED_ANTHROPIC_TOKEN" in stored_row["content"]

    # 2. Insert Q4 price with same subject_key -> auto-supersedes r1
    r2 = store.remember(
        title="Giá gói Pro Q4 mới",
        content="Từ Q4/2026 giá gói Pro giảm còn 4.500.000đ/tháng để mở rộng thị phần",
        department="marketing",
        subject_key="pricing/pro-plan",
        valid_from="2026-10-01",
        tags=["giá gói Pro", "4.5 triệu"],
    )
    assert r1["id"] in r2["superseded_old_ids"]

    # Active recall from Content department (cross-department visibility!) returns ONLY 4.5M
    now_res = store.recall(query="gia goi pro hien tai bao nhieu", department="content")
    assert now_res["count"] >= 1
    assert "4.500.000đ" in now_res["results"][0]["content"]
    assert all("6.000.000đ" not in x["content"] for x in now_res["results"])

    # Historical time-travel query (`as_of='2026-05-20'`) returns 6.0M!
    past_res = store.recall(query="gia goi pro bao nhieu", as_of="2026-05-20")
    assert past_res["count"] >= 1
    assert "6.000.000đ" in past_res["results"][0]["content"]

    # Bản soi chỉ mang điều đang hiệu lực và số bản cũ (docs/36 E10); bản cũ tra bằng as_of như trên
    wiki_file = Path(r2["wiki_page"])
    assert wiki_file.exists()
    wiki_txt = wiki_file.read_text(encoding="utf-8")
    assert "4.500.000đ/tháng" in wiki_txt
    assert "6.000.000đ" not in wiki_txt and "Có 1 bản cũ" in wiki_txt
    assert (tmp_path / "wiki" / "_INDEX.md").exists()
    store.close()


def test_full_20_query_vietnamese_scientific_benchmark(tmp_path: Path) -> None:
    out_json = tmp_path / "benchmark_results.json"
    summary = run_full_scientific_benchmark(out_json)
    assert out_json.exists()

    by_name = {r["engine"]: r for r in summary["retrieval_benchmark"]}
    mausbot = by_name["1. OpenMausBot-style WordOverlap (No NFC/đ/Temporal)"]
    fts_d_trap = by_name["3. SQLite FTS5 (remove_diacritics 2 AND — U+0111 đ Trap)"]
    untagged_lex = by_name["4. AI-Office Lexical (VN-FTS5 + đ/Đ + Temporal, Untagged)"]
    untagged_hyb = by_name["5. AI-Office v3.0 Hybrid (VN-FTS5 + E5-Small INT8, Untagged)"]
    champion = summary["champion_metrics"]

    # Prove OpenMausBot & stock FTS5 suffer 100% stale-fact leak and fail on unaccented `đ`
    assert mausbot["stale_contamination_pct"] == 100.0
    assert mausbot["category_hit_at_1_pct"]["2_unaccented_d"] == 0.0
    assert fts_d_trap["category_hit_at_1_pct"]["2_unaccented_d"] < 50.0

    # Prove Neural Hybrid beats Lexical-only on untagged raw notes
    assert untagged_hyb["hit_at_3_pct"] > untagged_lex["hit_at_3_pct"]
    assert untagged_hyb["stale_contamination_pct"] == 0.0

    # Prove Champion architecture hits >= 95% Hit@1, 100% Hit@3, and 0% stale contamination!
    assert champion["hit_at_1_pct"] >= 95.0
    assert champion["hit_at_3_pct"] == 100.0
    assert champion["stale_contamination_pct"] == 0.0
    assert all(summary["copy_qa_suite"].values())
    assert all(summary["security_suite"].values())
