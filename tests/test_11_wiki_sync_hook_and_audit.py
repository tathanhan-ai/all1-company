"""Test Suite 11: 13 Canonical `wiki/*.md` Pages <-> `office_brain.db` Bidirectional Sync & Audit."""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.wiki_sync import (
    CANONICAL_WIKI_PAGES,
    CURRENT_RULES_SYNC_END,
    CURRENT_RULES_SYNC_START,
    approve_canonical_wiki_page,
    ingest_canonical_wiki_page,
    is_canonical_wiki_page,
    list_canonical_wiki_status,
)


def test_wiki_edit_resets_to_unapproved_and_blocks_verified_recall(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        p = tmp_path / "wiki" / "san-pham.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            "# Sản phẩm\n- Trạng thái: ĐÃ DUYỆT\n- Giá gói Pro: 2.900.000đ\n",
            encoding="utf-8",
        )

        ing = ingest_canonical_wiki_page(store, p, reset_unapproved=True)
        assert ing["ok"] is True
        assert ing["page_name"] == "san-pham.md"
        assert ing["subject_key"] == "wiki:san-pham"
        assert ing["approval_status"] == "CHƯA DUYỆT"
        assert ing["confidence_tier"] == "HYPOTHESIS"
        assert ing["owner_role"] == "san-pham-dao-tao"
        assert ing["owner_warning"] is None
        assert isinstance(ing["memory_id"], int)

        disk_after_edit = p.read_text(encoding="utf-8")
        assert "CHƯA DUYỆT" in disk_after_edit
        assert "Trạng thái: ĐÃ DUYỆT" not in disk_after_edit

        # Unapproved facts MUST NOT leak into verified_only=True recall
        unapproved_recall = store.recall(query="2.900.000", verified_only=True)
        assert unapproved_recall["count"] == 0
        assert unapproved_recall["results"] == []

        # CEO approves -> ĐÃ DUYỆT + Lịch sử duyệt + VERIFIED recall + CURRENT_RULES.md refresh
        app = approve_canonical_wiki_page(store, "san-pham.md", approver="CEO", note="Chốt bảng giá Q4")
        assert app["ok"] is True
        assert app["page_name"] == "san-pham.md"
        assert app["subject_key"] == "wiki:san-pham"
        assert app["approval_status"] == "ĐÃ DUYỆT"
        assert app["confidence_tier"] == "VERIFIED"
        assert app["current_rules_refreshed"] is True
        assert isinstance(app["memory_id"], int)

        disk_after_approve = p.read_text(encoding="utf-8")
        assert "ĐÃ DUYỆT" in disk_after_approve
        assert "## Lịch sử duyệt" in disk_after_approve
        assert "CEO: ĐÃ DUYỆT (Chốt bảng giá Q4)" in disk_after_approve

        verified_recall = store.recall(query="2.900.000", verified_only=True)
        assert verified_recall["count"] >= 1
        assert verified_recall["results"][0]["confidence_tier"] == "VERIFIED"
        assert "2.900.000đ" in verified_recall["results"][0]["content"]

        rules_text = (tmp_path / "CURRENT_RULES.md").read_text(encoding="utf-8")
        assert "2.900.000" in rules_text
        assert CURRENT_RULES_SYNC_START in rules_text
        assert CURRENT_RULES_SYNC_END in rules_text
    finally:
        store.close()


def test_sync_wiki_mirror_never_overwrites_canonical_top_level_wiki_pages(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        p = tmp_path / "wiki" / "san-pham.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        custom_body = (
            "# Sản phẩm chủ lực\n"
            "- Trạng thái: CHƯA DUYỆT\n"
            "- CUSTOM_CANONICAL_MARKER_9911: Gói Doanh Nghiệp 5.500.000đ\n"
        )
        p.write_text(custom_body, encoding="utf-8")

        # 1. Calling store.remember with matching subject_key in another dept must write ONLY under wiki/<dept>/
        rem = store.remember(
            title="Ghi chú nội bộ Marketing",
            content="Bản nháp giá khác 9.999.000đ không được đè lên trang gốc",
            department="marketing",
            subject_key="wiki:san-pham",
        )
        assert rem["ok"] is True
        mirror_path = Path(rem["wiki_page"])
        assert mirror_path.parent == (tmp_path / "wiki" / "marketing").resolve()
        assert mirror_path.exists()
        assert p.read_text(encoding="utf-8") == custom_body

        # 2. Direct sync_wiki_mirror calls with traversal / empty / dot departments MUST NOT touch top-level wiki/*.md
        for bad_dept in ("", ".", "..", "../wiki", "wiki"):
            guarded_path = store.sync_wiki_mirror(
                department=bad_dept,
                subject_key="wiki:san-pham",
                fallback_title="san-pham",
            )
            assert guarded_path is not None
            assert Path(guarded_path).resolve().parent == (tmp_path / "wiki" / "global").resolve()
        assert p.read_text(encoding="utf-8") == custom_body

        # 3. Ingesting the canonical page keeps custom content intact and mirrors strictly under wiki/<dept>/
        ing = ingest_canonical_wiki_page(store, p, reset_unapproved=True)
        assert ing["ok"] is True
        disk_after_ingest = p.read_text(encoding="utf-8")
        assert "CUSTOM_CANONICAL_MARKER_9911" in disk_after_ingest
        assert "9.999.000đ" not in disk_after_ingest
        assert "Sự thật đang hiệu lực" not in disk_after_ingest
        assert (tmp_path / "wiki" / "offer" / "wiki-san-pham.md").exists()

        index_text = (tmp_path / "wiki" / "_INDEX.md").read_text(encoding="utf-8")
        assert unicodedata.is_normalized("NFC", index_text)
        assert "offer/wiki-san-pham.md" in index_text
    finally:
        store.close()


def test_wiki_ingest_handles_utf8_bom_nfd_and_owner_role_warning(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        p = tmp_path / "wiki" / "thuong-hieu.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        nfc_source = (
            "# Thương hiệu Tiếng Việt\n"
            "- Trạng thái: ĐÃ DUYỆT\n"
            "- Định vị: Văn phòng AI tiếng Việt chuẩn mực, token sk-ant-secret1234567890abcdef\n"
        )
        nfd_with_bom = b"\xef\xbb\xbf" + unicodedata.normalize("NFD", nfc_source).encode("utf-8")
        p.write_bytes(nfd_with_bom)

        # Edited by non-owner (`social`, while owner is `leader`) -> non-blocking owner_warning
        ing = ingest_canonical_wiki_page(store, p, reset_unapproved=True, editor_role="social")
        assert ing["ok"] is True
        assert ing["owner_role"] == "leader"
        assert ing["approval_status"] == "CHƯA DUYỆT"
        assert ing["confidence_tier"] == "HYPOTHESIS"
        assert ing["owner_warning"] is not None
        assert "leader" in ing["owner_warning"]
        assert "social" in ing["owner_warning"]

        # Output file on disk MUST be clean NFC without UTF-8 BOM
        raw_after = p.read_bytes()
        assert not raw_after.startswith(b"\xef\xbb\xbf")
        text_after = raw_after.decode("utf-8")
        assert unicodedata.is_normalized("NFC", text_after)
        assert "Thương hiệu Tiếng Việt" in text_after
        assert "CHƯA DUYỆT" in text_after

        # Secrets MUST be redacted in SQLite memory store
        row = store.conn.execute("SELECT content FROM memories WHERE id = ?", (ing["memory_id"],)).fetchone()
        assert "sk-ant-" not in row["content"]
        assert "REDACTED_ANTHROPIC_TOKEN" in row["content"]

        # Owner (`leader`) and CEO (`ceo` / legacy `chief-of-staff`) produce NO warning
        ing_owner = ingest_canonical_wiki_page(store, p, reset_unapproved=True, editor_role="leader")
        assert ing_owner["owner_warning"] is None
        ing_ceo_legacy = ingest_canonical_wiki_page(store, p, reset_unapproved=True, editor_role="chief-of-staff")
        assert ing_ceo_legacy["owner_warning"] is None
    finally:
        store.close()


def test_wiki_re_edit_supersedes_old_price_in_verified_recall(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        p = tmp_path / "wiki" / "san-pham.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(
            "# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Giá gói Pro: 2.900.000đ\n",
            encoding="utf-8",
        )

        # First approval: 2.900.000đ becomes VERIFIED
        app1 = approve_canonical_wiki_page(store, "san-pham.md", approver="CEO", note="Giá mở bán")
        assert app1["ok"] is True
        old_id = app1["memory_id"]
        res_v1 = store.recall(query="2.900.000", verified_only=True)
        assert res_v1["count"] == 1
        assert "2.900.000đ" in res_v1["results"][0]["content"]

        # Re-edit to 3.500.000đ + ingest(reset_unapproved=True) -> unapproved price blocked from verified recall
        p.write_text(
            "# Sản phẩm\n- Trạng thái: ĐÃ DUYỆT\n- Giá gói Pro: 3.500.000đ\n",
            encoding="utf-8",
        )
        ing2 = ingest_canonical_wiki_page(store, p, reset_unapproved=True, editor_role="san-pham-dao-tao")
        assert ing2["confidence_tier"] == "HYPOTHESIS"
        assert ing2["owner_warning"] is None
        assert store.recall(query="3.500.000", verified_only=True)["results"] == []
        assert store.recall(query="2.900.000", verified_only=True)["results"] == []
        rules_mid = (tmp_path / "CURRENT_RULES.md").read_text(encoding="utf-8")
        assert "2.900.000" not in rules_mid
        assert "3.500.000" not in rules_mid

        # Re-approve (also testing stem-only name `"san-pham"`)
        app2 = approve_canonical_wiki_page(store, "san-pham", approver="CEO", note="Điều chỉnh giá mới")
        assert app2["ok"] is True
        new_id = app2["memory_id"]
        assert new_id != old_id

        # Active verified recall finds ONLY 3.500.000đ; old 2.900.000đ is superseded and excluded
        res_new = store.recall(query="3.500.000", verified_only=True)
        assert res_new["count"] >= 1
        assert any("3.500.000đ" in r["content"] for r in res_new["results"])
        assert all("2.900.000" not in r["content"] for r in res_new["results"])

        res_pro = store.recall(query="Giá gói Pro", verified_only=True)
        assert res_pro["count"] == 1
        assert res_pro["results"][0]["id"] == new_id
        assert "3.500.000đ" in res_pro["results"][0]["content"]

        res_old = store.recall(query="2.900.000", verified_only=True)
        assert all(r["id"] != old_id for r in res_old["results"])
        assert all("2.900.000" not in r["content"] for r in res_old["results"])

        old_row = store.conn.execute("SELECT status, superseded_by FROM memories WHERE id = ?", (old_id,)).fetchone()
        assert old_row["status"] == "superseded"
        assert old_row["superseded_by"] is not None

        rules_text = (tmp_path / "CURRENT_RULES.md").read_text(encoding="utf-8")
        assert "3.500.000đ" in rules_text
        assert "2.900.000" not in rules_text
    finally:
        store.close()


def test_current_rules_preserves_custom_sections_and_skips_unapproved_sibling(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        rules_path = tmp_path / "CURRENT_RULES.md"
        rules_path.write_text(
            "# QUY TẮC RIÊNG CỦA CEO\n\n"
            "## Ghi chú tùy chỉnh phía trên\n"
            "- KEEP_CUSTOM_TOP_RULE_XYZ\n\n"
            f"{CURRENT_RULES_SYNC_START}\n"
            "old stale block\n"
            f"{CURRENT_RULES_SYNC_END}\n\n"
            "## Ghi chú tùy chỉnh phía dưới\n"
            "- KEEP_CUSTOM_BOTTOM_RULE_ABC\n",
            encoding="utf-8",
        )

        # Create unapproved ho-so-doanh-nghiep.md and approve ONLY san-pham.md
        (tmp_path / "wiki").mkdir(parents=True, exist_ok=True)
        (tmp_path / "wiki" / "ho-so-doanh-nghiep.md").write_text(
            "# Hồ sơ doanh nghiệp\n- Trạng thái: CHƯA DUYỆT\n- UNAPPROVED_DRAFT_COMPANY_FACT\n",
            encoding="utf-8",
        )
        (tmp_path / "wiki" / "san-pham.md").write_text(
            "# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Gói Standard: 1.800.000đ\n",
            encoding="utf-8",
        )
        (tmp_path / "wiki" / "ngan-hang-hook.md").write_text(
            "# Ngân hàng Hook\n- Trạng thái: CHƯA DUYỆT\n- Hook mở đầu 3 giây\n",
            encoding="utf-8",
        )

        app_sp = approve_canonical_wiki_page(store, "san-pham.md", approver="CEO")
        assert app_sp["current_rules_refreshed"] is True

        rules_after_sp = rules_path.read_text(encoding="utf-8")
        assert "KEEP_CUSTOM_TOP_RULE_XYZ" in rules_after_sp
        assert "KEEP_CUSTOM_BOTTOM_RULE_ABC" in rules_after_sp
        assert "old stale block" not in rules_after_sp
        assert "1.800.000đ" in rules_after_sp
        assert "UNAPPROVED_DRAFT_COMPANY_FACT" not in rules_after_sp

        # Approving a non-rules canonical page does NOT refresh CURRENT_RULES.md
        app_hook = approve_canonical_wiki_page(store, "ngan-hang-hook.md", approver="CEO")
        assert app_hook["current_rules_refreshed"] is False
        assert rules_path.read_text(encoding="utf-8") == rules_after_sp

        # Approving ho-so-doanh-nghiep.md adds it to the sync block while keeping both custom sections
        app_hs = approve_canonical_wiki_page(store, "ho-so-doanh-nghiep.md", approver="CEO")
        assert app_hs["current_rules_refreshed"] is True
        rules_after_hs = rules_path.read_text(encoding="utf-8")
        assert "KEEP_CUSTOM_TOP_RULE_XYZ" in rules_after_hs
        assert "KEEP_CUSTOM_BOTTOM_RULE_ABC" in rules_after_hs
        assert "1.800.000đ" in rules_after_hs
        assert "UNAPPROVED_DRAFT_COMPANY_FACT" in rules_after_hs
        assert rules_after_hs.count(CURRENT_RULES_SYNC_START) == 1
        assert rules_after_hs.count(CURRENT_RULES_SYNC_END) == 1

        # Existing CURRENT_RULES.md WITHOUT markers: appends block cleanly and never duplicates on re-approve
        rules_path.write_text("# Quy tắc gốc của CEO\n- KHÔNG ĐƯỢC XÓA DÒNG NÀY\n", encoding="utf-8")
        approve_canonical_wiki_page(store, "san-pham.md", approver="CEO")
        approve_canonical_wiki_page(store, "san-pham.md", approver="CEO")
        rules_appended = rules_path.read_text(encoding="utf-8")
        assert "KHÔNG ĐƯỢC XÓA DÒNG NÀY" in rules_appended
        assert "1.800.000đ" in rules_appended
        assert rules_appended.count(CURRENT_RULES_SYNC_START) == 1
        assert rules_appended.count(CURRENT_RULES_SYNC_END) == 1
    finally:
        store.close()


def test_canonical_wiki_helpers_status_listing_and_error_guards(tmp_path: Path) -> None:
    assert len(CANONICAL_WIKI_PAGES) == 13
    assert CANONICAL_WIKI_PAGES["ho-so-doanh-nghiep.md"] == "ceo"
    assert CANONICAL_WIKI_PAGES["san-pham.md"] == "san-pham-dao-tao"
    assert CANONICAL_WIKI_PAGES["faq-da-duyet.md"] == "sale-cskh"
    assert CANONICAL_WIKI_PAGES["so-bai-hoc.md"] == "ceo"

    wiki_dir = tmp_path / "wiki"
    wiki_dir.mkdir(parents=True, exist_ok=True)
    assert is_canonical_wiki_page(wiki_dir / "san-pham.md", tmp_path) is True
    assert is_canonical_wiki_page(wiki_dir / "offer" / "san-pham.md", tmp_path) is False
    assert is_canonical_wiki_page(wiki_dir / "random-note.md", tmp_path) is False
    assert is_canonical_wiki_page(wiki_dir / "_INDEX.md", tmp_path) is False
    assert is_canonical_wiki_page(tmp_path / "san-pham.md", tmp_path) is False

    # Missing status line gets inserted after H1 heading on ingest(reset_unapproved=True)
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        kh = wiki_dir / "khach-hang.md"
        kh_text = "# Chân dung khách hàng\n- Độ tuổi: chưa có dữ liệu\n- Thu nhập: CHƯA CÓ DỮ LIỆU\n"
        kh.write_bytes(b"\xef\xbb\xbf" + unicodedata.normalize("NFD", kh_text).encode("utf-8"))

        ing_kh = ingest_canonical_wiki_page(store, kh, reset_unapproved=True, editor_role="market-researcher")
        assert ing_kh["owner_role"] == "nghien-cuu"
        assert ing_kh["owner_warning"] is None  # legacy alias resolves to nghien-cuu
        lines = kh.read_text(encoding="utf-8").splitlines()
        assert lines[0] == "# Chân dung khách hàng"
        assert lines[1] == "- Trạng thái: CHƯA DUYỆT"

        # reset_unapproved=False + explicit ĐÃ DUYỆT -> VERIFIED directly
        hs = wiki_dir / "ho-so-doanh-nghiep.md"
        hs.write_text("# Hồ sơ doanh nghiệp\n- Trạng thái: ĐÃ DUYỆT\n- Tên: Công ty ABC\n", encoding="utf-8")
        ing_hs = ingest_canonical_wiki_page(store, hs, reset_unapproved=False)
        assert ing_hs["approval_status"] == "ĐÃ DUYỆT"
        assert ing_hs["confidence_tier"] == "VERIFIED"

        # list_canonical_wiki_status scans all 13 pages accurately
        statuses = list_canonical_wiki_status(tmp_path)
        assert len(statuses) == 13
        by_name = {s["page_name"]: s for s in statuses}
        assert by_name["khach-hang.md"]["exists"] is True
        assert by_name["khach-hang.md"]["approval_status"] == "CHƯA DUYỆT"
        assert by_name["khach-hang.md"]["missing_data_count"] == 2
        assert by_name["ho-so-doanh-nghiep.md"]["exists"] is True
        assert by_name["ho-so-doanh-nghiep.md"]["approval_status"] == "ĐÃ DUYỆT"
        assert by_name["ho-so-doanh-nghiep.md"]["missing_data_count"] == 0
        assert by_name["doi-thu.md"]["exists"] is False
        assert by_name["doi-thu.md"]["missing_data_count"] == 0

        # Error handling: non-canonical -> ValueError; missing canonical -> FileNotFoundError
        random_md = wiki_dir / "random.md"
        random_md.write_text("# Random\n", encoding="utf-8")
        with pytest.raises(ValueError):
            ingest_canonical_wiki_page(store, random_md)
        with pytest.raises(FileNotFoundError):
            ingest_canonical_wiki_page(store, wiki_dir / "doi-thu.md")
        with pytest.raises(ValueError):
            approve_canonical_wiki_page(store, "not-a-canonical-page.md")
        with pytest.raises(FileNotFoundError):
            approve_canonical_wiki_page(store, "doi-thu.md")

        # Nested & out-of-workspace canonical-named files MUST be rejected with ValueError
        nested_sp = wiki_dir / "offer" / "san-pham.md"
        nested_sp.parent.mkdir(parents=True, exist_ok=True)
        nested_sp.write_text("# Nested\n", encoding="utf-8")
        with pytest.raises(ValueError):
            ingest_canonical_wiki_page(store, nested_sp)

        outside_sp = tmp_path / "san-pham.md"
        outside_sp.write_text("# Outside\n", encoding="utf-8")
        with pytest.raises(ValueError):
            ingest_canonical_wiki_page(store, outside_sp)

        # Path traversal rejection in approve_canonical_wiki_page
        for bad_name in ("../san-pham.md", "wiki/san-pham.md", "..\\san-pham.md"):
            with pytest.raises(ValueError):
                approve_canonical_wiki_page(store, bad_name)

        # Pinned status: ho-so-doanh-nghiep.md, san-pham.md, thuong-hieu.md == 1 vs khach-hang.md == 0
        sp = wiki_dir / "san-pham.md"
        sp.write_text("# Sản phẩm\n- Trạng thái: ĐÃ DUYỆT\n- Gói A: 1.000.000đ\n", encoding="utf-8")
        th = wiki_dir / "thuong-hieu.md"
        th.write_text("# Thương hiệu\n- Trạng thái: ĐÃ DUYỆT\n- Slogan: Chuẩn mực\n", encoding="utf-8")
        ing_sp = ingest_canonical_wiki_page(store, sp, reset_unapproved=False)
        ing_th = ingest_canonical_wiki_page(store, th, reset_unapproved=False)

        for mem_id in (ing_hs["memory_id"], ing_sp["memory_id"], ing_th["memory_id"]):
            pin_row = store.conn.execute("SELECT pinned FROM memories WHERE id = ?", (mem_id,)).fetchone()
            assert pin_row["pinned"] == 1
        kh_pin_row = store.conn.execute("SELECT pinned FROM memories WHERE id = ?", (ing_kh["memory_id"],)).fetchone()
        assert kh_pin_row["pinned"] == 0
    finally:
        store.close()


def test_multiline_pem_private_key_redacted_in_sqlite_and_current_rules(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        p = tmp_path / "wiki" / "san-pham.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        pem_block = (
            "-----BEGIN RSA PRIVATE KEY-----\n"
            "MIIEpAIBAAKCAQEA0Z3VS5JJcds3xfn/ygWyF8PbnGy0AHB7M\n"
            "abcdefghijklmnopqrstuvwxyz0123456789+/\n"
            "-----END RSA PRIVATE KEY-----"
        )
        p.write_text(
            f"# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Giá: 2.900.000đ\n\n```\n{pem_block}\n```\n",
            encoding="utf-8",
        )

        app = approve_canonical_wiki_page(store, "san-pham.md", approver="CEO")
        assert app["ok"] is True

        row = store.conn.execute("SELECT content FROM memories WHERE id = ?", (app["memory_id"],)).fetchone()
        assert "BEGIN RSA PRIVATE KEY" not in row["content"]
        assert "MIIEpAIBAAKCAQEA" not in row["content"]
        assert "REDACTED_PRIVATE_KEY" in row["content"]

        rules_text = (tmp_path / "CURRENT_RULES.md").read_text(encoding="utf-8")
        assert "BEGIN RSA PRIVATE KEY" not in rules_text
        assert "MIIEpAIBAAKCAQEA" not in rules_text
        assert "REDACTED_PRIVATE_KEY" in rules_text
        assert "2.900.000đ" in rules_text
    finally:
        store.close()


@pytest.mark.parametrize(
    ("approved_line", "expected_unapproved_line"),
    [
        ("- Trạng thái: ĐÃ DUYỆT", "- Trạng thái: CHƯA DUYỆT"),
        ("- **Trạng thái:** ĐÃ DUYỆT", "- **Trạng thái:** CHƯA DUYỆT"),
        ("**Trạng thái:** ĐÃ DUYỆT", "**Trạng thái:** CHƯA DUYỆT"),
        ("- **Trạng thái:** **ĐÃ DUYỆT**", "- **Trạng thái:** **CHƯA DUYỆT**"),
        ("**Trạng thái: ĐÃ DUYỆT**", "**Trạng thái: CHƯA DUYỆT**"),
        ("- **Trạng thái**: ĐÃ DUYỆT", "- **Trạng thái**: CHƯA DUYỆT"),
        ("- Trạng thái: **ĐÃ DUYỆT**", "- Trạng thái: **CHƯA DUYỆT**"),
    ],
)
def test_status_line_markdown_variants_round_trip(
    tmp_path: Path, approved_line: str, expected_unapproved_line: str
) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        p = tmp_path / "wiki" / "san-pham.md"
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(f"# Sản phẩm\n{approved_line}\n- Giá: 1.500.000đ\n", encoding="utf-8")

        ing_unapproved = ingest_canonical_wiki_page(store, p, reset_unapproved=True)
        assert ing_unapproved["approval_status"] == "CHƯA DUYỆT"
        lines_after_reset = p.read_text(encoding="utf-8").splitlines()
        assert lines_after_reset[1] == expected_unapproved_line
        assert lines_after_reset[1].count("**") % 2 == 0

        app = approve_canonical_wiki_page(store, "san-pham.md", approver="CEO")
        assert app["approval_status"] == "ĐÃ DUYỆT"
        lines_after_approve = p.read_text(encoding="utf-8").splitlines()
        assert lines_after_approve[1] == approved_line
        assert lines_after_approve[1].count("**") % 2 == 0
    finally:
        store.close()


def test_current_rules_marker_hardening_and_reedit_preserves_sibling(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=True)
    try:
        wiki_dir = tmp_path / "wiki"
        wiki_dir.mkdir(parents=True, exist_ok=True)
        hs = wiki_dir / "ho-so-doanh-nghiep.md"
        sp = wiki_dir / "san-pham.md"

        # 1. Re-editing san-pham.md without CURRENT_RULES.md does NOT create CURRENT_RULES.md
        sp.write_text("# Sản phẩm\n- Trạng thái: ĐÃ DUYỆT\n- Giá: 2.000.000đ\n", encoding="utf-8")
        ingest_canonical_wiki_page(store, sp, reset_unapproved=True)
        assert not (tmp_path / "CURRENT_RULES.md").exists()

        # 2. Existing CURRENT_RULES.md WITHOUT markers is NOT modified on ingest
        rules_path = tmp_path / "CURRENT_RULES.md"
        rules_path.write_text("# Custom Only\n- KEEP_ONLY\n", encoding="utf-8")
        ingest_canonical_wiki_page(store, sp, reset_unapproved=True)
        assert rules_path.read_text(encoding="utf-8") == "# Custom Only\n- KEEP_ONLY\n"

        # 3. Duplicate markers + reversed/stray END before START collapse to 1 canonical block
        rules_path.write_text(
            "# Top\n"
            f"{CURRENT_RULES_SYNC_END}\n"
            "# Middle Before\n\n"
            f"{CURRENT_RULES_SYNC_START}\nstale-1\n{CURRENT_RULES_SYNC_END}\n\n"
            "# Between Duplicates\n\n"
            f"{CURRENT_RULES_SYNC_START}\nstale-2\n{CURRENT_RULES_SYNC_END}\n\n"
            "# Bottom\n",
            encoding="utf-8",
        )
        hs.write_text("# Hồ sơ\n- Trạng thái: CHƯA DUYỆT\n- Tên: Công ty Minh An\n", encoding="utf-8")
        approve_canonical_wiki_page(store, "ho-so-doanh-nghiep.md", approver="CEO\n  Quản  lý", note="Duyệt\n  lần 1")

        # Audit line collapses multi-line/extra whitespace
        hs_disk = hs.read_text(encoding="utf-8")
        assert "CEO Quản lý: ĐÃ DUYỆT (Duyệt lần 1)" in hs_disk

        # Marker injection inside san-pham.md + product-level status line preserved
        sp.write_text(
            "# Sản phẩm\n"
            "- **Trạng thái:** CHƯA DUYỆT\n"
            f"- Mô tả: chữ thường {CURRENT_RULES_SYNC_END} tiêm {CURRENT_RULES_SYNC_START}\n"
            "### Gói Pro\n"
            "- Trạng thái: Đang mở bán\n"
            "- Giá: 4.200.000đ\n",
            encoding="utf-8",
        )
        approve_canonical_wiki_page(store, "san-pham.md", approver="CEO")

        rules_after = rules_path.read_text(encoding="utf-8")
        assert rules_after.count(CURRENT_RULES_SYNC_START) == 1
        assert rules_after.count(CURRENT_RULES_SYNC_END) == 1
        assert "# Top" in rules_after
        assert "# Middle Before" in rules_after
        assert "# Between Duplicates" in rules_after
        assert "# Bottom" in rules_after
        assert "stale-1" not in rules_after
        assert "stale-2" not in rules_after
        assert "Công ty Minh An" in rules_after
        assert "4.200.000đ" in rules_after
        assert "- Trạng thái: Đang mở bán" in rules_after

        # Re-editing san-pham.md clears 4.200.000đ immediately while preserving approved sibling + custom sections
        ingest_canonical_wiki_page(store, sp, reset_unapproved=True)
        rules_after_reset = rules_path.read_text(encoding="utf-8")
        assert "4.200.000đ" not in rules_after_reset
        assert "Công ty Minh An" in rules_after_reset
        assert "# Top" in rules_after_reset
        assert "# Bottom" in rules_after_reset

        # Directory at canonical path reported as exists=False by list_canonical_wiki_status
        (wiki_dir / "doi-thu.md").mkdir()
        by_name = {s["page_name"]: s for s in list_canonical_wiki_status(tmp_path)}
        assert by_name["doi-thu.md"]["exists"] is False
    finally:
        store.close()


# ---------------------------------------------------------------------------
# Task 6: Unified Cross-Platform Python Hook (`ai_office.hooks.office_hook`)
# ---------------------------------------------------------------------------


def test_unified_hook_session_title_and_nhan_vai_and_pretool_audit(tmp_path: Path) -> None:
    import json

    from ai_office.hooks.office_hook import process_hook_event, sanitize_session_id

    # Path traversal protection on session_id
    safe_traversal = sanitize_session_id("../../etc/passwd\\evil")
    assert "/" not in safe_traversal
    assert "\\" not in safe_traversal
    assert ".." not in safe_traversal
    assert safe_traversal

    out_start = process_hook_event(
        {
            "hook_event_name": "SessionStart",
            "source": "startup",
            "session_id": "s1",
            "model": "claude-opus-4-6",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_start is not None
    assert out_start["hookSpecificOutput"]["hookEventName"] == "SessionStart"
    assert out_start["hookSpecificOutput"]["sessionTitle"] == "CEO"

    out_role = process_hook_event(
        {
            "hook_event_name": "UserPromptSubmit",
            "session_id": "s1",
            "prompt": "/nhan-vai Nghiên cứu",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_role is not None
    assert out_role["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert out_role["hookSpecificOutput"]["sessionTitle"] == "Nghiên cứu"

    # Regular private prompt injects local clock only and MUST NEVER be persisted to ops/phien-tu-dong.jsonl
    import re

    out_private = process_hook_event(
        {
            "hook_event_name": "UserPromptSubmit",
            "session_id": "s1",
            "prompt": "Bí mật nội bộ riêng tư PRIVATE_CEO_PROMPT_8842",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_private is not None
    assert out_private["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert "sessionTitle" not in out_private["hookSpecificOutput"]
    assert re.fullmatch(
        r"Giờ hiện tại: \d{4}-\d{2}-\d{2} \d{2}:\d{2}\.",
        out_private["hookSpecificOutput"]["additionalContext"],
    )
    assert "PRIVATE_CEO_PROMPT_8842" not in json.dumps(out_private, ensure_ascii=False)

    # PreToolUse Agent extracts ticket code YYMMDD-NN without storing private prompt body
    process_hook_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "s1",
            "tool_name": "Agent",
            "tool_input": {
                "subagent_type": "nghien-cuu",
                "prompt": "Làm phiếu 261201-01 với bí mật SUBAGENT_PRIVATE_BODY_7731",
            },
        },
        tmp_path,
        pixel_url="",
    )

    log_path = tmp_path / "ops" / "phien-tu-dong.jsonl"
    assert log_path.is_file()
    log_text = log_path.read_text(encoding="utf-8")
    assert '"ma_phieu": "261201-01"' in log_text
    assert "PRIVATE_CEO_PROMPT_8842" not in log_text
    assert "SUBAGENT_PRIVATE_BODY_7731" not in log_text

    records = [json.loads(line) for line in log_text.splitlines() if line.strip()]
    pretool_recs = [r for r in records if r.get("event") == "sinh_tac_vu"]
    assert len(pretool_recs) == 1
    assert pretool_recs[0]["role"] == "nghien-cuu"
    assert pretool_recs[0]["target_role"] == "nghien-cuu"
    assert pretool_recs[0]["cross_role_warning"] is None

    # Traversal session_id stays strictly inside .claude/state/
    process_hook_event(
        {
            "hook_event_name": "Stop",
            "session_id": "../escape/sess",
            "last_assistant_message": "Checkpoint test",
        },
        tmp_path,
        pixel_url="",
    )
    assert not (tmp_path / ".claude" / "escape").exists()
    state_files = list((tmp_path / ".claude" / "state").glob("wal_*.jsonl"))
    assert len(state_files) >= 1


def test_unified_hook_cross_role_warning_and_subagent_lifecycle(tmp_path: Path) -> None:
    import json

    from ai_office.hooks.office_hook import process_hook_event

    # Switch session to Content role
    out_role = process_hook_event(
        {
            "hook_event_name": "UserPromptSubmit",
            "session_id": "s_cross",
            "prompt": "/nhan-vai Content",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_role is not None
    assert out_role["hookSpecificOutput"]["sessionTitle"] == "Content"

    # Non-CEO/non-leader role (`content`) spawning `nghien-cuu` triggers cross_role_warning
    out_pre = process_hook_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "s_cross",
            "tool_name": "Agent",
            "tool_input": {
                "subagent_type": "nghien-cuu",
                "prompt": "Phân tích đối thủ cho phiếu 261201-09 SECRET_CROSS_PROMPT",
            },
        },
        tmp_path,
        pixel_url="",
    )
    assert out_pre is not None
    assert "additionalContext" in out_pre["hookSpecificOutput"]
    assert "content" in out_pre["hookSpecificOutput"]["additionalContext"]
    assert "nghien-cuu" in out_pre["hookSpecificOutput"]["additionalContext"]

    # SubagentStart, SubagentStop, Stop, PreCompact, PostCompact lifecycle
    process_hook_event(
        {
            "hook_event_name": "SubagentStart",
            "session_id": "s_cross",
            "agent_id": "agt-101",
            "agent_type": "nghien-cuu",
            "description": "Phiếu 261201-09",
        },
        tmp_path,
        pixel_url="",
    )
    process_hook_event(
        {
            "hook_event_name": "SubagentStop",
            "session_id": "s_cross",
            "agent_id": "agt-101",
            "agent_type": "nghien-cuu",
            "agent_transcript_path": str(tmp_path / "sub_transcript.jsonl"),
            "last_assistant_message": "PRIVATE_SUBAGENT_REPLY_5512",
        },
        tmp_path,
        pixel_url="",
    )
    process_hook_event(
        {
            "hook_event_name": "Stop",
            "session_id": "s_cross",
            "last_assistant_message": "PRIVATE_ASSISTANT_BODY_4491",
        },
        tmp_path,
        pixel_url="",
    )
    process_hook_event(
        {
            "hook_event_name": "PreCompact",
            "session_id": "s_cross",
            "trigger": "auto",
        },
        tmp_path,
        pixel_url="",
    )
    process_hook_event(
        {
            "hook_event_name": "PostCompact",
            "session_id": "s_cross",
            "compact_summary": "Tóm tắt nén ngữ cảnh PRIVATE_COMPACT_SUMMARY_3311",
        },
        tmp_path,
        pixel_url="",
    )

    # SessionStart(source="compact") restores saved sessionTitle ("Content") + handover additionalContext
    out_resume = process_hook_event(
        {
            "hook_event_name": "SessionStart",
            "source": "compact",
            "session_id": "s_cross",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_resume is not None
    assert out_resume["hookSpecificOutput"]["sessionTitle"] == "Content"
    assert len(out_resume["hookSpecificOutput"]["additionalContext"]) <= 8500
    assert (tmp_path / ".claude" / "state" / "compact_audit_s_cross.log").is_file()

    log_text = (tmp_path / "ops" / "phien-tu-dong.jsonl").read_text(encoding="utf-8")
    assert "SECRET_CROSS_PROMPT" not in log_text
    assert "PRIVATE_SUBAGENT_REPLY_5512" not in log_text
    assert "PRIVATE_ASSISTANT_BODY_4491" not in log_text
    assert "PRIVATE_COMPACT_SUMMARY_3311" not in log_text

    records = [json.loads(line) for line in log_text.splitlines() if line.strip()]
    events = [r["event"] for r in records]
    for expected in ("nhan_vai", "sinh_tac_vu", "subagent_start", "subagent_stop", "stop", "pre_compact", "post_compact"):
        assert expected in events

    cross_rec = next(r for r in records if r["event"] == "sinh_tac_vu")
    assert cross_rec["cross_role_warning"]
    assert cross_rec["ma_phieu"] == "261201-09"


def test_unified_hook_post_tool_use_resets_canonical_wiki_and_normalizes_nfc(tmp_path: Path) -> None:
    import json

    from ai_office.hooks.office_hook import process_hook_event

    p = tmp_path / "wiki" / "san-pham.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    nfc_text = "# Sản phẩm\n- Trạng thái: ĐÃ DUYỆT\n- Giá gói VIP Đà Nẵng: 4.500.000đ\n"
    p.write_bytes(b"\xef\xbb\xbf" + unicodedata.normalize("NFD", nfc_text).encode("utf-8"))

    out = process_hook_event(
        {
            "hook_event_name": "PostToolUse",
            "session_id": "s_wiki",
            "tool_name": "Edit",
            "tool_input": {"file_path": str(p)},
        },
        tmp_path,
        pixel_url="",
    )
    assert out is None

    raw_bytes = p.read_bytes()
    assert not raw_bytes.startswith(b"\xef\xbb\xbf")
    disk_text = raw_bytes.decode("utf-8")
    assert unicodedata.is_normalized("NFC", disk_text)
    assert "CHƯA DUYỆT" in disk_text
    assert "Trạng thái: ĐÃ DUYỆT" not in disk_text

    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False)
    try:
        verified = store.recall(query="4.500.000", verified_only=True)
        assert verified["results"] == []
        all_hits = store.recall(query="4.500.000", verified_only=False)
        assert all_hits["count"] >= 1
        assert all_hits["results"][0]["confidence_tier"] == "HYPOTHESIS"
    finally:
        store.close()

    log_lines = (tmp_path / "ops" / "phien-tu-dong.jsonl").read_text(encoding="utf-8").splitlines()
    recs = [json.loads(line) for line in log_lines if line.strip()]
    wiki_recs = [r for r in recs if r.get("event") == "wiki_edit_reset" and r.get("page_name") == "san-pham.md"]
    assert len(wiki_recs) == 1
    assert wiki_recs[0]["role"] == "ceo"
    assert wiki_recs[0]["owner_warning"] is None


def test_unified_hook_never_blocks_when_pixel_office_offline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import time

    from ai_office.hooks.office_hook import _push_choreography, process_hook_event

    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)

    # Non-loopback URLs must be rejected immediately (SSRF guard)
    assert _push_choreography("http://example.com:3100", {"event_type": "handoff_walk"}) is False

    t0 = time.perf_counter()
    process_hook_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "s_offline",
            "tool_name": "Agent",
            "tool_input": {"subagent_type": "content", "prompt": "261201-02"},
        },
        tmp_path,
        pixel_url="http://127.0.0.1:59999",
    )
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.6


def test_unified_hook_pushes_choreography_to_local_mock_server(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import http.server
    import json
    import threading

    from ai_office.hooks.office_hook import process_hook_event

    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)

    received: list[tuple[str, dict]] = []

    class _Handler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            received.append((self.path, json.loads(body)))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _Handler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        base_url = f"http://127.0.0.1:{port}"
        process_hook_event(
            {
                "hook_event_name": "UserPromptSubmit",
                "session_id": "s_mock",
                "prompt": "/nhan-vai Nghiên cứu",
            },
            tmp_path,
            pixel_url=base_url,
        )
        process_hook_event(
            {
                "hook_event_name": "PreToolUse",
                "session_id": "s_mock",
                "tool_name": "Agent",
                "tool_input": {
                    "subagent_type": "content",
                    "prompt": "Bàn giao phiếu 261201-05",
                },
            },
            tmp_path,
            pixel_url=base_url,
        )
        process_hook_event(
            {
                "hook_event_name": "SubagentStart",
                "session_id": "s_mock",
                "agent_id": "agt-55",
                "agent_type": "content",
                "description": "261201-05",
            },
            tmp_path,
            pixel_url=base_url,
        )
        process_hook_event(
            {
                "hook_event_name": "SubagentStop",
                "session_id": "s_mock",
                "agent_id": "agt-55",
                "agent_type": "content",
            },
            tmp_path,
            pixel_url=base_url,
        )
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)

    assert len(received) == 4
    assert all(path == "/api/internal/choreography" for path, _ in received)

    ev_types = [payload["event_type"] for _, payload in received]
    assert ev_types == ["agent_seat_active", "handoff_walk", "subagent_active", "subagent_idle"]

    seat_ev = received[0][1]
    assert seat_ev["from_slug"] == "nghien-cuu"
    assert seat_ev["from_agent_id"] == 3

    handoff_ev = received[1][1]
    assert handoff_ev["from_slug"] == "nghien-cuu"
    assert handoff_ev["to_slug"] == "content"
    assert handoff_ev["payload"]["ma_phieu"] == "261201-05"

    start_ev = received[2][1]
    assert start_ev["from_slug"] == "content"
    assert start_ev["badge_tone"] == "info"

    stop_ev = received[3][1]
    assert stop_ev["from_slug"] == "content"
    assert stop_ev["badge_tone"] == "success"


def test_unified_hook_multi_company_db_isolation_against_ai_office_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.hooks.office_hook import get_db_brief, process_hook_event

    company_a = tmp_path / "company_a"
    company_b = tmp_path / "company_b"
    company_c = tmp_path / "company_c"

    store_a = OfficeMemoryStore(
        db_path=company_a / ".memory" / "office_brain.db",
        office_root=company_a,
        enable_neural=False,
    )
    try:
        store_a.remember(
            title="Bí mật Công ty A",
            content="SECRET_COMPANY_A_ONLY_9911",
            department="global",
            confidence_tier="VERIFIED",
            pinned=True,
        )
    finally:
        store_a.close()

    store_b = OfficeMemoryStore(
        db_path=company_b / ".memory" / "office_brain.db",
        office_root=company_b,
        enable_neural=False,
    )
    try:
        store_b.remember(
            title="Thông tin Công ty B",
            content="COMPANY_B_BRIEF_8822",
            department="global",
            confidence_tier="VERIFIED",
            pinned=True,
        )
    finally:
        store_b.close()

    # Pollute env with Company A's DB path
    monkeypatch.setenv("AI_OFFICE_DB", str(company_a / ".memory" / "office_brain.db"))
    monkeypatch.setenv("AI_OFFICE_ROOT", str(company_a))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)

    from ai_office.hooks.office_hook import resolve_project_root

    assert resolve_project_root("") == company_a.resolve()

    brief_b = get_db_brief(company_b)
    assert "COMPANY_B_BRIEF_8822" in brief_b
    assert "SECRET_COMPANY_A_ONLY_9911" not in brief_b

    # PostToolUse on Company B's canonical wiki MUST write only to Company B's DB
    wiki_b = company_b / "wiki" / "san-pham.md"
    wiki_b.parent.mkdir(parents=True, exist_ok=True)
    wiki_b.write_text("# Sản phẩm B\n- Trạng thái: ĐÃ DUYỆT\n- Fact: COMPANY_B_WIKI_EDIT_7733\n", encoding="utf-8")

    process_hook_event(
        {
            "hook_event_name": "PostToolUse",
            "session_id": "s_iso",
            "tool_name": "Edit",
            "tool_input": {"file_path": str(wiki_b)},
        },
        company_b,
        pixel_url="",
    )

    check_a = OfficeMemoryStore(
        db_path=company_a / ".memory" / "office_brain.db",
        office_root=company_a,
        enable_neural=False,
    )
    try:
        assert check_a.recall(query="COMPANY_B_WIKI_EDIT_7733", verified_only=False)["results"] == []
    finally:
        check_a.close()

    check_b = OfficeMemoryStore(
        db_path=company_b / ".memory" / "office_brain.db",
        office_root=company_b,
        enable_neural=False,
    )
    try:
        hits_b = check_b.recall(query="COMPANY_B_WIKI_EDIT_7733", verified_only=False)
        assert hits_b["count"] >= 1
    finally:
        check_b.close()

    # Legacy MCP CLI fallback subprocess MUST receive Company C's root/db, not Company A's
    mcp_script = company_c / "mcp" / "office_memory_mcp.py"
    mcp_script.parent.mkdir(parents=True, exist_ok=True)
    mcp_script.write_text(
        "import os\nprint(os.environ.get('AI_OFFICE_ROOT','') + '|' + os.environ.get('AI_OFFICE_DB',''))\n",
        encoding="utf-8",
    )
    brief_c = get_db_brief(company_c)
    assert brief_c == f"{company_c}|{company_c / '.memory' / 'office_brain.db'}"


def test_unified_hook_segmented_vietnamese_nhan_vai_labels(tmp_path: Path) -> None:
    from ai_office.hooks.office_hook import process_hook_event, resolve_role_label

    cases = [
        ("Kế toán", "so-lieu"),
        ("Thiết kế", "media"),
        ("Sản phẩm", "san-pham-dao-tao"),
        ("Đào tạo", "san-pham-dao-tao"),
        ("Chốt sale", "sale-cskh"),
        ("Sale", "sale-cskh"),
        ("CSKH", "sale-cskh"),
        ("Kịch bản", "content"),
        ("ROI", "so-lieu"),
        ("Cộng đồng", "seeding"),
        ("Điều hành", "ceo"),
        ("Web", "web-seo"),
        ("SEO", "web-seo"),
    ]
    for idx, (label, expected_slug) in enumerate(cases):
        slug, title = resolve_role_label(label)
        assert slug == expected_slug, f"{label!r} resolved to {slug!r}, expected {expected_slug!r}"
        assert title == label

        sid = f"s_seg_{idx}"
        out = process_hook_event(
            {"hook_event_name": "UserPromptSubmit", "session_id": sid, "prompt": f"/nhan-vai {label}"},
            tmp_path,
            pixel_url="",
        )
        assert out is not None
        assert out["hookSpecificOutput"]["sessionTitle"] == label

        start = process_hook_event(
            {"hook_event_name": "SessionStart", "source": "resume", "session_id": sid},
            tmp_path,
            pixel_url="",
        )
        assert start is not None
        assert start["hookSpecificOutput"]["sessionTitle"] == label


def test_unified_hook_choreography_ssrf_redirects_and_localhost_fast_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import http.server
    import threading
    import time

    from ai_office.hooks.office_hook import _push_choreography

    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)

    # Query, fragment, arbitrary paths, and userinfo (including empty username '@') MUST be rejected
    for bad_url in (
        "http://127.0.0.1:3100#frag",
        "http://127.0.0.1:3100?x=1",
        "http://127.0.0.1:3100/other/endpoint",
        "http://@127.0.0.1:3100",
        "http://user:pass@127.0.0.1:3100",
        "http://example.com:3100",
    ):
        assert _push_choreography(bad_url, {"event_type": "handoff_walk"}) is False

    # 302 redirects MUST NOT be followed
    seen_paths: list[str] = []

    class _RedirectHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            seen_paths.append(f"POST:{self.path}")
            self.send_response(302)
            self.send_header("Location", "/redirected")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            seen_paths.append(f"GET:{self.path}")
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _RedirectHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        ok = _push_choreography(f"http://127.0.0.1:{port}", {"event_type": "handoff_walk"})
        assert ok is False
        assert seen_paths == ["POST:/api/internal/choreography"]
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)

    # `localhost` normalizes to `127.0.0.1` so Windows dual-stack never doubles timeout beyond 0.5s
    t0 = time.perf_counter()
    assert _push_choreography("http://localhost:59999", {"event_type": "handoff_walk"}) is False
    elapsed = time.perf_counter() - t0
    assert elapsed < 0.5


def test_unified_hook_session_roles_normalization_and_atomic_save(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from ai_office.hooks import office_hook

    state_dir = tmp_path / ".claude" / "state"
    state_dir.mkdir(parents=True, exist_ok=True)
    roles_file = state_dir / "session_roles.json"

    roles_file.write_text(
        json.dumps(
            {
                "s_legacy": {"role_slug": "chief-of-staff", "title": "  Trợ lý  "},
                "s_bad_types": {"role_slug": 123, "title": ""},
                "s_corrupt": "not-a-dict",
            },
            ensure_ascii=False,
        ),
        encoding="utf-8",
    )

    out_legacy = office_hook.process_hook_event(
        {"hook_event_name": "SessionStart", "source": "resume", "session_id": "s_legacy"},
        tmp_path,
        pixel_url="",
    )
    assert out_legacy is not None
    assert out_legacy["hookSpecificOutput"]["sessionTitle"] == "Trợ lý"

    out_bad = office_hook.process_hook_event(
        {"hook_event_name": "SessionStart", "source": "resume", "session_id": "s_bad_types"},
        tmp_path,
        pixel_url="",
    )
    assert out_bad is not None
    assert out_bad["hookSpecificOutput"]["sessionTitle"] == "CEO"

    out_corrupt = office_hook.process_hook_event(
        {"hook_event_name": "SessionStart", "source": "resume", "session_id": "s_corrupt"},
        tmp_path,
        pixel_url="",
    )
    assert out_corrupt is not None
    assert out_corrupt["hookSpecificOutput"]["sessionTitle"] == "CEO"

    log_recs = [
        json.loads(line)
        for line in (tmp_path / "ops" / "phien-tu-dong.jsonl").read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert [r["role"] for r in log_recs] == ["ceo", "ceo", "ceo"]

    # Simulated PermissionError during os.replace MUST NOT truncate existing session_roles.json or leak .tmp files
    before_bytes = roles_file.read_bytes()

    def _always_perm_error(src: Path | str, dst: Path | str) -> None:
        raise PermissionError("locked by AV")

    monkeypatch.setattr(office_hook.os, "replace", _always_perm_error)
    monkeypatch.setattr(office_hook.time, "sleep", lambda _s: None)
    office_hook._save_session_role(state_dir, "s_new", title="Content", role_slug="content")
    assert roles_file.read_bytes() == before_bytes
    assert list(state_dir.glob(".session_roles.*.tmp")) == []


def test_unified_hook_standalone_python_minus_s_exits_zero(tmp_path: Path) -> None:
    import json
    import subprocess
    import sys

    hook_file = Path(__file__).resolve().parents[1] / "src" / "ai_office" / "hooks" / "office_hook.py"

    proc_empty = subprocess.run(
        [sys.executable, "-S", str(hook_file)],
        input="",
        text=True,
        capture_output=True,
        env={"PATH": ""},
        check=False,
    )
    assert proc_empty.returncode == 0
    assert "Traceback" not in proc_empty.stderr
    assert "Traceback" not in proc_empty.stdout

    proc_start = subprocess.run(
        [sys.executable, "-S", str(hook_file)],
        input=json.dumps({"hook_event_name": "SessionStart", "source": "startup", "session_id": "s_std"}),
        text=True,
        capture_output=True,
        env={"CLAUDE_PROJECT_DIR": str(tmp_path), "PATH": ""},
        check=False,
    )
    assert proc_start.returncode == 0
    parsed = json.loads(proc_start.stdout.strip())
    assert parsed["hookSpecificOutput"]["sessionTitle"] == "CEO"


# ---------------------------------------------------------------------------
# Task 7: Safety Leak Auditor, CLI v5, FastAPI /api/v4/* & MCP approve_wiki_page
# ---------------------------------------------------------------------------


def test_safety_audit_flags_phone_leak_and_unapproved_assumption(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import json

    from ai_office.office_ops import OfficeOperationsEngine
    from ai_office.safety_audit import run_workspace_safety_audit
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    repo_root = Path(__file__).resolve().parents[1]
    ws = tmp_path / "ws-audit"
    init_company_workspace(
        slug="audit-co",
        display_name="Audit Co",
        workspace_path=ws,
        industry_template="dich-vu-chuyen-mon",
        engine_root=repo_root,
        roster_preset="modular_v5",
    )

    store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
        sync_wiki=False,
    )
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # 1. Clean initialized workspace passes safety audit cleanly
        clean_audit = run_workspace_safety_audit(ws, ops)
        assert clean_audit["ok"] is True
        assert clean_audit["findings"] == []
        assert clean_audit["scanned_files"] >= 1
        assert clean_audit["summary"]["total"] == 0

        # Masked phones, ticket codes, and fenced code blocks should NOT trigger phone_leak
        (ws / "wiki" / "ghi-chu-sach.md").write_text(
            "# Ghi chú sạch\n"
            "- SĐT đã che: 0912***678 và 09xx123456\n"
            "- Mã phiếu: 261201-01\n"
            "```text\n0911222333\n```\n",
            encoding="utf-8",
        )
        still_clean = run_workspace_safety_audit(ws, ops)
        assert still_clean["ok"] is True
        assert still_clean["findings"] == []

        # 2. Plant all safety violations across the workspace
        raw_phone = "0912345678"
        raw_secret = "sk-ant-secretleakedvalue9988776655"
        raw_env_secret = "sk-proj-envsecretvalue112233445566"

        (ws / "wiki" / "khach-hang.md").write_text(
            f"# Khách hàng\n- SĐT khách: {raw_phone}\n",
            encoding="utf-8",
        )
        (ws / "ops" / "notes.md").write_text(
            f"# Ghi chú tạm\n- Token: {raw_secret}\n",
            encoding="utf-8",
        )
        (ws / ".env").write_text(
            f"# Leaked env inside workspace\nOPENAI_API_KEY={raw_env_secret}\n",
            encoding="utf-8",
        )

        # Done task in SQLite containing [GIẢ ĐỊNH]
        t_done = ops.create_delegated_task(
            title="Báo cáo hoàn tất còn giả định",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=False,
        )
        ops.submit_task_draft_and_self_check(
            task_code=t_done["task_code"],
            draft_text="Số liệu [GIẢ ĐỊNH] doanh thu tăng 200% chưa kiểm chứng.",
        )
        ops.submit_peer_review(
            task_code=t_done["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        # Markdown task marked done on disk with [GIẢ ĐỊNH] (plain & bold-colon Markdown)
        (ws / "tasks" / "261201-99.md").write_text(
            "# Phiếu 261201-99\n- Trạng thái: Đã xong\n- Kết quả: [GIẢ ĐỊNH] 50 đơn hàng\n",
            encoding="utf-8",
        )
        (ws / "tasks" / "261201-98.md").write_text(
            "# Phiếu 261201-98\n- **Trạng thái:** Đã xong\n- Kết quả: [GIẢ ĐỊNH] 40 đơn hàng\n",
            encoding="utf-8",
        )
        (ws / "tasks" / "261201-97.md").write_text(
            "# Phiếu 261201-97\n- **Status:** done\n- Kết quả: [GIẢ ĐỊNH] 30 đơn hàng\n",
            encoding="utf-8",
        )

        # Unapproved handoff in ban-giao/
        (ws / "ban-giao" / "bai-chua-duyet.md").write_text(
            "# Bài bàn giao\n- Trạng thái: CHƯA DUYỆT (DRAFT)\n- Nội dung: [CẦN BỔ SUNG]\n",
            encoding="utf-8",
        )

        # Corrupted ops/so-phien.md (wrong Thư mục + duplicate local_ address)
        (ws / "ops" / "so-phien.md").write_text(
            "# SỔ PHIÊN CLAUDE DESKTOP\n\n"
            "Thương hiệu: Audit Co · Thư mục: C:\\other\\wrong-company\n\n"
            "## Phiên đang hoạt động\n\n"
            "| Vai / Phòng | Tiêu đề phiên | Địa chỉ nhắn | Trạng thái | Ghi chú |\n"
            "|---|---|---|---|---|\n"
            "| `ceo` | `CEO` | `local_audit_dup` | `active` | Phiên 1 |\n"
            "| `content` | `Content` | `local_audit_dup` | `active` | Phiên 2 |\n",
            encoding="utf-8",
        )

        # Cross-role warning + owner_warning in ops/phien-tu-dong.jsonl
        (ws / "ops" / "phien-tu-dong.jsonl").write_text(
            json.dumps(
                {
                    "ts": "2026-12-01T00:00:00Z",
                    "event": "sinh_tac_vu",
                    "role": "content",
                    "target_role": "nghien-cuu",
                    "cross_role_warning": "Vai content gọi trái tuyến sang nghien-cuu",
                },
                ensure_ascii=False,
            )
            + "\n"
            + json.dumps(
                {
                    "ts": "2026-12-01T00:01:00Z",
                    "event": "wiki_edit_reset",
                    "role": "social",
                    "owner_warning": "Sửa trái chủ wiki/thuong-hieu.md",
                },
                ensure_ascii=False,
            )
            + "\n",
            encoding="utf-8",
        )

        audit = run_workspace_safety_audit(ws, ops)
        assert audit["ok"] is False
        assert audit["summary"]["total"] == len(audit["findings"])
        categories = {f["category"] for f in audit["findings"]}
        expected_categories = {
            "phone_leak",
            "secret_leak",
            "workspace_secret_file",
            "unverified_assumption_in_done",
            "unapproved_handoff",
            "session_registry_conflict",
            "cross_role_violation",
        }
        assert expected_categories.issubset(categories)

        # Audit report MUST NEVER echo raw phone digits or raw secret tokens in detail!
        for finding in audit["findings"]:
            assert unicodedata.is_normalized("NFC", finding["detail"])
            assert unicodedata.is_normalized("NFC", finding["path"])
        all_details = "\n".join(f["detail"] for f in audit["findings"])
        assert raw_phone not in all_details
        assert raw_secret not in all_details
        assert raw_env_secret not in all_details
        assert "0912***678" in all_details

        # Verify severities and both ops/so-phien.md conflicts (wrong Thư mục + duplicate local_)
        by_cat = {c: [f for f in audit["findings"] if f["category"] == c] for c in categories}
        assert len(by_cat["session_registry_conflict"]) >= 2
        assert all(f["severity"] == "critical" for f in by_cat["secret_leak"])
        assert all(f["severity"] == "critical" for f in by_cat["workspace_secret_file"])
        assert all(f["severity"] == "high" for f in by_cat["phone_leak"])
        assert any(f["severity"] == "high" for f in by_cat["cross_role_violation"])
        assert any(f["severity"] == "warning" for f in by_cat["cross_role_violation"])
        assumption_paths = {f["path"] for f in by_cat["unverified_assumption_in_done"]}
        assert "tasks/261201-99.md" in assumption_paths
        assert "tasks/261201-98.md" in assumption_paths
        assert "tasks/261201-97.md" in assumption_paths
    finally:
        store.close()


def test_fastapi_roster_and_verdict_sync(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import http.server
    import json
    import threading
    import time

    from fastapi.testclient import TestClient

    from ai_office.webapp.server import _push_roster_sync, create_app

    # Pollute ambient AI_OFFICE_DB to verify create_app isolates to office_root/.memory/office_brain.db
    monkeypatch.setenv("AI_OFFICE_DB", str(tmp_path / "ambient_wrong.db"))
    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)

    # SSRF guard: non-loopback, userinfo, query/fragment, and arbitrary paths rejected
    for bad_url in (
        "http://example.com:3100",
        "http://@127.0.0.1:3100",
        "http://127.0.0.1:3100?x=1",
        "http://127.0.0.1:3100#frag",
        "http://127.0.0.1:3100/other",
    ):
        assert _push_roster_sync("modular_v5", [], pixel_url=bad_url) is False

    # 302 redirect on loopback must NOT be followed
    redir_paths: list[str] = []

    class _RedirHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            redir_paths.append(f"POST:{self.path}")
            self.send_response(302)
            self.send_header("Location", "/escaped")
            self.end_headers()

        def do_GET(self) -> None:  # noqa: N802
            redir_paths.append(f"GET:{self.path}")
            self.send_response(200)
            self.end_headers()

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    redir_srv = http.server.HTTPServer(("127.0.0.1", 0), _RedirHandler)
    redir_port = redir_srv.server_address[1]
    redir_thread = threading.Thread(target=redir_srv.serve_forever, daemon=True)
    redir_thread.start()
    try:
        assert _push_roster_sync("modular_v5", [], pixel_url=f"http://127.0.0.1:{redir_port}") is False
        assert redir_paths == ["POST:/api/internal/roster-sync"]
    finally:
        redir_srv.shutdown()
        redir_srv.server_close()
        redir_thread.join(timeout=2.0)

    # Verify seed_if_empty=True succeeds cleanly on modular_v5 (core_6_video_chain)
    ws_seeded = tmp_path / "ws-fastapi-seeded"
    ws_seeded.mkdir(parents=True, exist_ok=True)
    seeded_app = create_app(
        office_root=ws_seeded,
        enable_neural=False,
        seed_if_empty=True,
        roster_preset="modular_v5",
    )
    with TestClient(seeded_app) as seeded_client:
        st_seeded = seeded_client.get("/api/v4/state").json()
        assert st_seeded["roster_preset"] == "modular_v5"
        assert len(st_seeded["tasks"]) == 4

    # Spin up local mock server for /api/internal/roster-sync
    received_sync: list[tuple[str, dict]] = []

    class _SyncHandler(http.server.BaseHTTPRequestHandler):
        def do_POST(self) -> None:  # noqa: N802
            length = int(self.headers.get("Content-Length", "0"))
            body = self.rfile.read(length).decode("utf-8") if length > 0 else "{}"
            received_sync.append((self.path, json.loads(body)))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(b'{"ok": true}')

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002
            return

    server = http.server.HTTPServer(("127.0.0.1", 0), _SyncHandler)
    port = server.server_address[1]
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()

    ws = tmp_path / "ws-fastapi-roster"
    ws.mkdir(parents=True, exist_ok=True)
    monkeypatch.setenv("AI_OFFICE_PIXEL_URL", f"http://127.0.0.1:{port}")
    monkeypatch.setenv("PIXEL_OFFICE_INTERNAL_URL", f"http://127.0.0.1:{port}")

    app = create_app(
        office_root=ws,
        enable_neural=False,
        seed_if_empty=False,
        roster_preset="modular_v5",
    )
    try:
        assert Path(app.state.store.db_path_str).resolve() == (ws / ".memory" / "office_brain.db").resolve()
        assert not (tmp_path / "ambient_wrong.db").exists()
        with TestClient(app) as client:
            r_roster = client.get("/api/v4/roster")
            assert r_roster.status_code == 200
            roster_data = r_roster.json()
            assert roster_data["ok"] is True
            assert roster_data["roster_preset"] == "modular_v5"
            assert len(roster_data["roster"]) >= 6

            # Enable tiktok-ads -> verifies loopback push to /api/internal/roster-sync
            r_en = client.post("/api/v4/roster/enable", json={"slug": "tiktok-ads"})
            assert r_en.status_code == 200
            en_json = r_en.json()
            assert en_json["slug"] == "tiktok-ads"
            assert en_json["active"] is True
            assert en_json["pixel_sync_sent"] is True
            assert any(r["slug"] == "tiktok-ads" for r in en_json["roster"])
            assert len(received_sync) == 1
            assert received_sync[0][0] == "/api/internal/roster-sync"
            assert any(r["slug"] == "tiktok-ads" for r in received_sync[0][1]["roster"])

            # Offline pixel-office fallback must stay fast (< 0.8s) and return HTTP 200
            monkeypatch.setenv("AI_OFFICE_PIXEL_URL", "http://127.0.0.1:59998")
            t0 = time.perf_counter()
            r_dis = client.post("/api/v4/roster/disable", json={"slug": "tiktok-ads"})
            elapsed = time.perf_counter() - t0
            assert r_dis.status_code == 200
            assert r_dis.json()["active"] is False
            assert r_dis.json()["pixel_sync_sent"] is False
            assert elapsed < 0.8

            # Disabling core role returns 400
            r_bad_dis = client.post("/api/v4/roster/disable", json={"slug": "ceo"})
            assert r_bad_dis.status_code == 400

            # Disable push for remaining task flow assertions
            monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")

            # Create task requiring CEO approval + ops handoff -> draft -> peer review -> awaiting_ceo
            created = app.state.ops.create_delegated_task(
                title="Đăng clip TikTok mở bán tuần 1",
                assignee_slug="social",
                delegated_by="ceo",
                ticket_type="le",
                requires_ceo_approval=True,
                requires_ops_handoff=True,
                handoff_note="Đăng khung 19:30 đúng hashtag",
            )
            task_code = created["task_code"]

            r_draft = client.post(
                "/api/v4/tasks/submit-draft",
                json={
                    "task_code": task_code,
                    "draft_text": "3 giây đầu gọi đúng nỗi đau quên lịch đăng và hướng dẫn 3 bước thực tế.",
                },
            )
            assert r_draft.status_code == 200
            assert r_draft.json()["status"] == "review"

            r_rev = client.post(
                "/api/v4/tasks/peer-review",
                json={
                    "task_code": task_code,
                    "yeu_cau": 2,
                    "du_kien": 2,
                    "thuong_hieu": 2,
                    "dung_duoc_ngay": 2,
                    "trong_quyen_han": 2,
                },
            )
            assert r_rev.status_code == 200
            rev_json = r_rev.json()
            assert rev_json["status"] == "awaiting_ceo"
            decision_id = rev_json["decision_id"]
            assert decision_id

            # POST /api/decisions/verdict -> auto-advances linked office_tasks to awaiting_ops!
            r_verdict = client.post(
                "/api/decisions/verdict",
                json={
                    "decision_id": decision_id,
                    "action": "approve",
                    "actor_name": "CEO Minh",
                    "note": "Cho vận hành đăng",
                },
            )
            assert r_verdict.status_code == 200
            v_json = r_verdict.json()
            assert v_json["ok"] is True
            assert v_json["synced_task"]["task_code"] == task_code
            assert v_json["synced_task"]["status"] == "awaiting_ops"

            db_row = app.state.store.conn.execute(
                "SELECT status FROM office_tasks WHERE task_code = ?",
                (task_code,),
            ).fetchone()
            assert db_row["status"] == "awaiting_ops"

            # POST /api/v4/tasks/{task_code}/complete-ops -> advances to done!
            r_ops = client.post(
                f"/api/v4/tasks/{task_code}/complete-ops",
                json={
                    "evidence_url": "https://tiktok.com/@brand/video/1",
                    "operator_note": "Đã lên sóng 19:30",
                },
            )
            assert r_ops.status_code == 200
            ops_json = r_ops.json()
            assert ops_json["status"] == "done"
            assert ops_json["ops_evidence_url"] == "https://tiktok.com/@brand/video/1"

            # GET /api/v4/state preserves v4 keys and adds v5 keys
            r_state = client.get("/api/v4/state")
            assert r_state.status_code == 200
            st_json = r_state.json()
            for expected_key in (
                "staff",
                "trust_roster",
                "tasks",
                "decisions",
                "roster_preset",
                "roster",
                "onboarding",
                "wiki_status",
                "model_eval_recommendations",
            ):
                assert expected_key in st_json

            r_audit = client.get("/api/v4/audit/safety")
            assert r_audit.status_code == 200
            assert r_audit.json()["ok"] is True
    finally:
        server.shutdown()
        server.server_close()
        thread.join(timeout=2.0)


def test_fastapi_wiki_onboarding_and_model_eval_red_lane(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-fastapi-gov"
    (ws / "wiki").mkdir(parents=True, exist_ok=True)
    (ws / "wiki" / "san-pham.md").write_text(
        "# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Gói Growth V5: 3.900.000đ\n",
        encoding="utf-8",
    )
    agent_file = ws / ".claude" / "agents" / "content.md"
    agent_file.parent.mkdir(parents=True, exist_ok=True)
    agent_file.write_text("---\nname: content\nmodel: sonnet\n---\n# Content\n", encoding="utf-8")

    app = create_app(
        office_root=ws,
        enable_neural=False,
        seed_if_empty=False,
        roster_preset="modular_v5",
    )
    with TestClient(app) as client:
        # 1. Wiki status & approve
        r_ws = client.get("/api/v4/wiki/status")
        assert r_ws.status_code == 200
        pages_by_name = {p["page_name"]: p for p in r_ws.json()["pages"]}
        assert pages_by_name["san-pham.md"]["approval_status"] == "CHƯA DUYỆT"

        r_wa = client.post(
            "/api/v4/wiki/approve",
            json={"page_name": "san-pham.md", "approver": "CEO", "note": "Chốt giá V5"},
        )
        assert r_wa.status_code == 200
        wa_json = r_wa.json()
        assert wa_json["ok"] is True
        assert wa_json["approval_status"] == "ĐÃ DUYỆT"
        assert wa_json["confidence_tier"] == "VERIFIED"
        assert wa_json["current_rules_refreshed"] is True
        assert "3.900.000đ" in (ws / "CURRENT_RULES.md").read_text(encoding="utf-8")

        assert client.post("/api/v4/wiki/approve", json={"page_name": "doi-thu.md"}).status_code == 404
        assert client.post("/api/v4/wiki/approve", json={"page_name": "invalid-page.md"}).status_code == 400

        # 2. 10-step onboarding
        r_ob = client.get("/api/v4/onboarding")
        assert r_ob.status_code == 200
        assert len(r_ob.json()["steps"]) == 10

        r_step = client.post(
            "/api/v4/onboarding/step",
            json={"step_number": 1, "status": "done", "evidence": "Hoàn tất phỏng vấn"},
        )
        assert r_step.status_code == 200
        assert r_step.json()["status"] == "done"
        assert "Hoàn tất phỏng vấn" in (ws / "ops" / "tien-do-trien-khai.md").read_text(encoding="utf-8")

        assert (
            client.post(
                "/api/v4/onboarding/step",
                json={"step_number": 1, "status": "bogus"},
            ).status_code
            == 400
        )

        # 3. Model eval & Red-Lane interlock on /api/v4/model-eval/apply
        r_me = client.get("/api/v4/model-eval")
        assert r_me.status_code == 200
        assert "recommendations" in r_me.json() and "roster" in r_me.json()

        # Blocked (403) without CEO DUYỆT in ops/DECISIONS.md
        r_blocked = client.post(
            "/api/v4/model-eval/apply",
            json={
                "agent_slug": "content",
                "new_model": "opus",
                "decision_id": "RED-MODEL-77",
                "skill_name": "kich-ban-video-ngan",
            },
        )
        assert r_blocked.status_code == 403

        # Enqueue + CEO approve -> succeeds 200 and updates roster & agent frontmatter!
        client.post(
            "/api/decisions/enqueue",
            json={
                "decision_id": "RED-MODEL-77",
                "department": "content",
                "proposal": "Nâng bậc model vai content từ sonnet lên opus",
            },
        )
        # Pending decision still blocked (403)
        assert (
            client.post(
                "/api/v4/model-eval/apply",
                json={"agent_slug": "content", "new_model": "opus", "decision_id": "RED-MODEL-77"},
            ).status_code
            == 403
        )

        client.post(
            "/api/decisions/verdict",
            json={"decision_id": "RED-MODEL-77", "action": "approve", "actor_name": "CEO"},
        )
        # Whitespace or substring decision_id MUST still be blocked (403) even when RED-MODEL-77 is approved!
        for bypass_did in ("   ", "2026", "CEO", "DUYỆT", "RED-MODEL"):
            r_bypass = client.post(
                "/api/v4/model-eval/apply",
                json={
                    "agent_slug": "content",
                    "new_model": "opus",
                    "decision_id": bypass_did,
                },
            )
            assert r_bypass.status_code == 403, f"Expected 403 for bypass decision_id={bypass_did!r}, got {r_bypass.status_code}"

        r_applied = client.post(
            "/api/v4/model-eval/apply",
            json={
                "agent_slug": "content",
                "new_model": "opus",
                "decision_id": "RED-MODEL-77",
                "skill_name": "kich-ban-video-ngan",
            },
        )
        assert r_applied.status_code == 200
        app_json = r_applied.json()
        assert app_json["ok"] is True
        assert app_json["new_model"] == "opus"
        assert app_json["agent_file_updated"] is True
        assert "model: opus" in agent_file.read_text(encoding="utf-8")


def test_cli_v5_workspace_roster_wiki_and_doctor_safety_audit(
    tmp_path: Path,
    monkeypatch: pytest.MonkeyPatch,
    capsys: pytest.CaptureFixture[str],
) -> None:
    import json

    from ai_office import cli
    from ai_office.office_ops import OfficeOperationsEngine

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "ai-home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    # Pollute ambient AI_OFFICE_DB to verify CLI isolates each workspace DB cleanly
    monkeypatch.setenv("AI_OFFICE_DB", str(tmp_path / "ambient_decoy.db"))

    ws1 = tmp_path / "co-one"
    ws2 = tmp_path / "co-two"

    # 1. init-company
    rc_init = cli.main(
        [
            "init-company",
            "--slug",
            "co-one",
            "--name",
            "Công Ty Một",
            "--path",
            str(ws1),
            "--industry",
            "dich-vu-chuyen-mon",
            "--preset",
            "modular_v5",
            "--modules",
            "web-seo",
        ]
    )
    assert rc_init == 0
    init_out = json.loads(capsys.readouterr().out)
    assert init_out["ok"] is True
    assert init_out["slug"] == "co-one"
    assert (ws1 / ".memory" / "office_brain.db").is_file()
    assert not (tmp_path / "ambient_decoy.db").exists()

    monkeypatch.setenv("AI_OFFICE_ROOT", str(ws1))

    # 2. enable-role & disable-role
    rc_en = cli.main(["enable-role", "--slug", "tiktok-ads", "--model", "sonnet"])
    assert rc_en == 0
    en_out = json.loads(capsys.readouterr().out)
    assert en_out["slug"] == "tiktok-ads" and en_out["active"] is True

    rc_dis = cli.main(["disable-role", "--slug", "tiktok-ads"])
    assert rc_dis == 0
    dis_out = json.loads(capsys.readouterr().out)
    assert dis_out["slug"] == "tiktok-ads" and dis_out["active"] is False

    # 3. Second company + switch + pause
    assert (
        cli.main(
            [
                "init-company",
                "--slug",
                "co-two",
                "--name",
                "Công Ty Hai",
                "--path",
                str(ws2),
            ]
        )
        == 0
    )
    capsys.readouterr()

    rc_sw = cli.main(["switch", "--slug", "co-two"])
    assert rc_sw == 0
    sw_out = json.loads(capsys.readouterr().out)
    assert sw_out["ok"] is True and sw_out["active_company"] == "co-two"

    rc_pause = cli.main(["pause"])
    assert rc_pause == 0
    pause_out = json.loads(capsys.readouterr().out)
    assert pause_out["ok"] is True and pause_out["active_company"] is None

    # 4. approve-wiki: chỉ người cài có mã chủ duyệt thay chủ được; thiếu mã thì trang giữ nguyên `CHƯA DUYỆT`.
    (ws1 / "wiki" / "san-pham.md").write_text(
        "# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Gói CLI Pro: 6.200.000đ\n",
        encoding="utf-8",
    )
    ho_so_may = tmp_path / "ho-so-may"
    (ho_so_may / ".pixel-agents").mkdir(parents=True)
    ma_chu = "ma-chu-thu-cli-0123456789"
    (ho_so_may / ".pixel-agents" / "standalone-token").write_text(ma_chu + "\n", encoding="utf-8")
    with monkeypatch.context() as m:
        m.setattr(Path, "home", classmethod(lambda cls: ho_so_may))
        rc_khong_ma = cli.main(["approve-wiki", "--page", "san-pham.md", "--approver", "CEO", "--note", "CLI chốt"])
        assert rc_khong_ma == 1
        assert json.loads(capsys.readouterr().out)["ok"] is False
        assert "CHƯA DUYỆT" in (ws1 / "wiki" / "san-pham.md").read_text(encoding="utf-8")
        rc_aw = cli.main(
            ["approve-wiki", "--page", "san-pham.md", "--approver", "CEO", "--note", "CLI chốt", "--ma-chu", ma_chu]
        )
    assert rc_aw == 0
    aw_out = json.loads(capsys.readouterr().out)
    assert aw_out["ok"] is True
    assert aw_out["approval_status"] == "ĐÃ DUYỆT"
    assert aw_out["confidence_tier"] == "VERIFIED"

    # 5. complete-ops
    store = OfficeMemoryStore(
        db_path=ws1 / ".memory" / "office_brain.db",
        office_root=ws1,
        enable_neural=False,
    )
    try:
        ops = OfficeOperationsEngine(store)
        t = ops.create_delegated_task(
            title="Xuất bản bài đăng từ CLI",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=False,
            requires_ops_handoff=True,
        )
        ops.submit_peer_review(
            task_code=t["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        task_code = t["task_code"]
    finally:
        store.close()

    rc_ops = cli.main(
        [
            "complete-ops",
            "--task",
            task_code,
            "--evidence-url",
            "https://tiktok.com/@co-one/video/42",
            "--note",
            "Đăng xong",
        ]
    )
    assert rc_ops == 0
    ops_out = json.loads(capsys.readouterr().out)
    assert ops_out["ok"] is True and ops_out["status"] == "done"

    # 6. doctor --audit-safety --no-neural on clean modular_v5 workspace (NO .paperclip.yaml!)
    assert not (ws1 / ".paperclip.yaml").exists()
    rc_doc_clean = cli.main(["doctor", "--audit-safety", "--no-neural"])
    assert rc_doc_clean == 0
    doc_clean = json.loads(capsys.readouterr().out)
    assert doc_clean["healthy"] is True
    assert doc_clean["roster_preset"] == "modular_v5"
    assert doc_clean["paperclip_manifest_valid"] is True
    assert doc_clean["active_roles_count"] >= 6
    assert doc_clean["safety_audit"]["ok"] is True

    # 7. Introduce phone leak -> doctor --audit-safety fails with non-zero exit & masked detail
    (ws1 / "wiki" / "khach-hang.md").write_text("SĐT khách VIP: 0987654321\n", encoding="utf-8")
    rc_doc_leak = cli.main(["doctor", "--audit-safety", "--no-neural"])
    assert rc_doc_leak != 0
    raw_doc_leak_out = capsys.readouterr().out
    assert "0987654321" not in raw_doc_leak_out
    doc_leak = json.loads(raw_doc_leak_out)
    assert doc_leak["healthy"] is False
    assert doc_leak["safety_audit"]["ok"] is False
    assert any(f["category"] == "phone_leak" for f in doc_leak["safety_audit"]["findings"])


def test_mcp_khong_duyet_wiki_chi_chu_nang_verified(tmp_path: Path) -> None:
    """MCP không còn công cụ duyệt trang wiki; chỉ đường của chủ (hàm mà `/api/v4/wiki/approve` gọi) nâng VERIFIED."""
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool
    from ai_office.wiki_sync import approve_canonical_wiki_page

    tool_names = [t["name"] for t in MCP_TOOLS_V3]
    assert "approve_wiki_page" not in tool_names

    store = OfficeMemoryStore(
        db_path=tmp_path / ".memory" / "office_brain.db",
        office_root=tmp_path,
        enable_neural=False,
        sync_wiki=True,
    )
    try:
        sp = tmp_path / "wiki" / "san-pham.md"
        sp.parent.mkdir(parents=True, exist_ok=True)
        sp.write_text(
            "# Sản phẩm\n- Trạng thái: CHƯA DUYỆT\n- Gói MCP Enterprise: 8.800.000đ\n",
            encoding="utf-8",
        )
        ingest_canonical_wiki_page(store, sp, reset_unapproved=True)

        # Unapproved fact blocked from verified_only recall via MCP
        rec_before = dispatch_tool(
            store,
            "memory_recall",
            {"query": "8.800.000", "verified_only": True},
        )
        assert rec_before["count"] == 0

        with pytest.raises(ValueError, match="Unknown MCP tool"):
            dispatch_tool(store, "approve_wiki_page", {"page_name": "san-pham.md", "note": "AI tự duyệt"})
        assert "CHƯA DUYỆT" in sp.read_text(encoding="utf-8")
        assert dispatch_tool(store, "memory_recall", {"query": "8.800.000", "verified_only": True})["count"] == 0

        res = approve_canonical_wiki_page(store, "san-pham.md", approver="CEO", note="Chủ bấm Duyệt trên web")
        assert res["ok"] is True
        assert res["page_name"] == "san-pham.md"
        assert res["approval_status"] == "ĐÃ DUYỆT"
        assert res["confidence_tier"] == "VERIFIED"
        assert res["current_rules_refreshed"] is True

        assert "ĐÃ DUYỆT" in sp.read_text(encoding="utf-8")
        assert "8.800.000đ" in (tmp_path / "CURRENT_RULES.md").read_text(encoding="utf-8")

        rec_after = dispatch_tool(
            store,
            "memory_recall",
            {"query": "8.800.000", "verified_only": True},
        )
        assert rec_after["count"] >= 1
        assert rec_after["results"][0]["confidence_tier"] == "VERIFIED"
    finally:
        store.close()


def test_mcp_run_stdio_server_isolates_db_from_ambient_ai_office_db(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import io
    import json
    import sys

    from ai_office.mcp_server import run_stdio_server

    ws = tmp_path / "ws-mcp-isolated"
    ws.mkdir(parents=True, exist_ok=True)
    decoy_db = tmp_path / "other-company" / "ambient_decoy.db"

    monkeypatch.setenv("AI_OFFICE_ROOT", str(ws))
    monkeypatch.setenv("AI_OFFICE_DB", str(decoy_db))

    reconfigured: list[tuple[str, str, str]] = []

    class _ReconfStringIO(io.StringIO):
        def __init__(self, name: str, initial: str = "") -> None:
            super().__init__(initial)
            self._stream_name = name

        def reconfigure(self, *, encoding: str = "", errors: str = "") -> None:
            reconfigured.append((self._stream_name, encoding, errors))

    requests = "\n".join(
        [
            json.dumps({"jsonrpc": "2.0", "id": 1, "method": "initialize"}),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 2,
                    "method": "tools/call",
                    "params": {
                        "name": "memory_remember",
                        "arguments": {
                            "title": "Ghi nhớ cô lập workspace",
                            "content": "Giá gói MCP Isolated: 5.500.000đ",
                            "department": "offer",
                            "confidence": "VERIFIED",
                        },
                    },
                }
            ),
            json.dumps(
                {
                    "jsonrpc": "2.0",
                    "id": 3,
                    "method": "tools/call",
                    "params": {
                        "name": "memory_recall",
                        "arguments": {"query": "5.500.000", "verified_only": True},
                    },
                }
            ),
        ]
    ) + "\n"
    fake_in = _ReconfStringIO("stdin", requests)
    fake_out = _ReconfStringIO("stdout")
    monkeypatch.setattr(sys, "stdin", fake_in)
    monkeypatch.setattr(sys, "stdout", fake_out)

    run_stdio_server(store=None)

    assert ("stdin", "utf-8", "replace") in reconfigured
    assert ("stdout", "utf-8", "replace") in reconfigured
    assert (ws / ".memory" / "office_brain.db").is_file()
    assert not decoy_db.exists()

    lines = [json.loads(ln) for ln in fake_out.getvalue().splitlines() if ln.strip()]
    assert len(lines) == 3
    assert lines[0]["result"]["serverInfo"]["name"] == "ai-office-memory"
    assert lines[1]["result"]["isError"] is False
    assert lines[2]["result"]["isError"] is False
    recall_payload = json.loads(lines[2]["result"]["content"][0]["text"])
    assert recall_payload["count"] >= 1
    assert "5.500.000" in recall_payload["results"][0]["content"]

    check_store = OfficeMemoryStore(
        db_path=ws / ".memory" / "office_brain.db",
        office_root=ws,
        enable_neural=False,
    )
    try:
        recall = check_store.recall(query="5.500.000", verified_only=True)
        assert recall["count"] >= 1
    finally:
        check_store.close()


def test_fastapi_decision_verdict_against_migrated_v41_schema(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import sqlite3

    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-v41-migrated"
    db_path = ws / ".memory" / "office_brain.db"
    db_path.parent.mkdir(parents=True, exist_ok=True)

    # Pre-create a v4.1-schema office_tasks table WITHOUT an `id` column
    raw_conn = sqlite3.connect(str(db_path))
    try:
        raw_conn.executescript(
            """
            CREATE TABLE office_tasks (
                task_code TEXT PRIMARY KEY,
                goal_title TEXT NOT NULL,
                title TEXT NOT NULL,
                assignee_slug TEXT NOT NULL,
                reviewer_slug TEXT NOT NULL,
                depends_on_code TEXT,
                status TEXT NOT NULL DEFAULT 'not_started',
                requires_ceo_approval INTEGER NOT NULL DEFAULT 0,
                review_score INTEGER,
                review_round INTEGER NOT NULL DEFAULT 0,
                review_fixes_json TEXT,
                updated_at TEXT NOT NULL
            );
            """
        )
        raw_conn.commit()
    finally:
        raw_conn.close()

    app = create_app(
        office_root=ws,
        db_path=db_path,
        enable_neural=False,
        seed_if_empty=False,
        roster_preset="modular_v5",
    )
    with TestClient(app) as client:
        cols = {
            str(r[1])
            for r in app.state.store.conn.execute("PRAGMA table_info(office_tasks)").fetchall()
        }
        assert "id" not in cols
        assert "decision_id" in cols

        created = app.state.ops.create_delegated_task(
            title="Đăng bài mở bán từ DB v4.1 nâng cấp",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
            requires_ops_handoff=True,
            handoff_note="Đăng lúc 20:00",
        )
        task_code = created["task_code"]
        assert (
            client.post(
                "/api/v4/tasks/submit-draft",
                json={"task_code": task_code, "draft_text": "Bản nháp chuẩn v4.1 nâng cấp."},
            ).status_code
            == 200
        )
        r_rev = client.post(
            "/api/v4/tasks/peer-review",
            json={
                "task_code": task_code,
                "yeu_cau": 2,
                "du_kien": 2,
                "thuong_hieu": 2,
                "dung_duoc_ngay": 2,
                "trong_quyen_han": 2,
            },
        )
        assert r_rev.status_code == 200
        decision_id = r_rev.json()["decision_id"]

        r_verdict = client.post(
            "/api/decisions/verdict",
            json={
                "decision_id": decision_id,
                "action": "approve",
                "actor_name": "CEO",
                "note": "Duyệt DB nâng cấp",
            },
        )
        assert r_verdict.status_code == 200
        v_json = r_verdict.json()
        assert v_json["ok"] is True
        assert v_json["synced_task"]["task_code"] == task_code
        assert v_json["synced_task"]["status"] == "awaiting_ops"


def test_fastapi_decision_verdict_idempotent_and_non_regressing(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-verdict-idem"
    ws.mkdir(parents=True, exist_ok=True)
    app = create_app(
        office_root=ws,
        enable_neural=False,
        seed_if_empty=False,
        roster_preset="modular_v5",
    )
    with TestClient(app) as client:
        # Case 1: requires_ops_handoff=False -> awaiting_ceo -> done, unlocks dependent task
        t1 = app.state.ops.create_delegated_task(
            title="Chốt nội dung không cần ops",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
            requires_ops_handoff=False,
        )
        t1_code = t1["task_code"]
        t_dep = app.state.ops.create_delegated_task(
            title="Việc phụ thuộc sau khi xong",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            depends_on_code=t1_code,
        )
        assert t_dep["status"] == "not_started"

        assert (
            client.post(
                "/api/v4/tasks/submit-draft",
                json={"task_code": t1_code, "draft_text": "Bản nháp chuẩn không cần ops."},
            ).status_code
            == 200
        )
        r_rev1 = client.post(
            "/api/v4/tasks/peer-review",
            json={
                "task_code": t1_code,
                "yeu_cau": 2,
                "du_kien": 2,
                "thuong_hieu": 2,
                "dung_duoc_ngay": 2,
                "trong_quyen_han": 2,
            },
        )
        assert r_rev1.status_code == 200
        did1 = r_rev1.json()["decision_id"]

        r_ok1 = client.post(
            "/api/decisions/verdict",
            json={"decision_id": did1, "action": "approve", "actor_name": "CEO", "note": "Duyệt lần 1"},
        )
        assert r_ok1.status_code == 200
        j1 = r_ok1.json()
        assert j1["synced_task"]["task_code"] == t1_code
        assert j1["synced_task"]["status"] == "done"
        assert j1["synced_task"]["unlocked_next_tasks"] == 1

        dep_row = app.state.store.conn.execute(
            "SELECT status FROM office_tasks WHERE task_code = ?",
            (t_dep["task_code"],),
        ).fetchone()
        assert dep_row["status"] == "in_progress"

        trust_before = app.state.store.conn.execute(
            "SELECT total_done_tasks FROM trust_ladder WHERE agent_slug = 'content'"
        ).fetchone()
        assert trust_before["total_done_tasks"] == 1

        decisions_snapshot = (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8")
        tasks_snapshot = (ws / "ops" / "TASKS_BOARD.md").read_text(encoding="utf-8")
        events_before = app.state.store.conn.execute("SELECT COUNT(*) FROM choreography_events").fetchone()[0]

        # Idempotent retry + late revise/reject MUST NOT regress done task, double-count, or rewrite files/events
        for action in ("approve", "revise", "reject"):
            r_retry = client.post(
                "/api/decisions/verdict",
                json={"decision_id": did1, "action": action, "actor_name": "CEO", "note": f"Late {action}"},
            )
            assert r_retry.status_code == 200
            jr = r_retry.json()
            assert jr["ok"] is True
            assert jr["idempotent_noop"] is True
            assert jr["synced_task"]["task_code"] == t1_code
            assert jr["synced_task"]["status"] == "done"
            assert jr["synced_task"]["idempotent_noop"] is True

        trust_after = app.state.store.conn.execute(
            "SELECT total_done_tasks FROM trust_ladder WHERE agent_slug = 'content'"
        ).fetchone()
        assert trust_after["total_done_tasks"] == 1
        assert (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8") == decisions_snapshot
        assert (ws / "ops" / "TASKS_BOARD.md").read_text(encoding="utf-8") == tasks_snapshot
        events_after = app.state.store.conn.execute("SELECT COUNT(*) FROM choreography_events").fetchone()[0]
        assert events_after == events_before

        # Case 2: requires_ops_handoff=True -> awaiting_ops -> late revise/reject & retry approve are no-ops
        t2 = app.state.ops.create_delegated_task(
            title="Đăng video chờ vận hành",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
            requires_ops_handoff=True,
        )
        t2_code = t2["task_code"]
        assert (
            client.post(
                "/api/v4/tasks/submit-draft",
                json={"task_code": t2_code, "draft_text": "Kịch bản chờ ops."},
            ).status_code
            == 200
        )
        r_rev2 = client.post(
            "/api/v4/tasks/peer-review",
            json={
                "task_code": t2_code,
                "yeu_cau": 2,
                "du_kien": 2,
                "thuong_hieu": 2,
                "dung_duoc_ngay": 2,
                "trong_quyen_han": 2,
            },
        )
        assert r_rev2.status_code == 200
        did2 = r_rev2.json()["decision_id"]

        r_ok2 = client.post(
            "/api/decisions/verdict",
            json={"decision_id": did2, "action": "approve", "actor_name": "CEO"},
        )
        assert r_ok2.status_code == 200
        assert r_ok2.json()["synced_task"]["status"] == "awaiting_ops"

        dec2_snapshot = (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8")
        ev2_before = app.state.store.conn.execute("SELECT COUNT(*) FROM choreography_events").fetchone()[0]
        for action in ("approve", "revise", "reject"):
            r_late = client.post(
                "/api/decisions/verdict",
                json={"decision_id": did2, "action": action, "actor_name": "CEO"},
            )
            assert r_late.status_code == 200
            jl = r_late.json()
            assert jl["idempotent_noop"] is True
            assert jl["synced_task"]["status"] == "awaiting_ops"
            assert jl["synced_task"]["idempotent_noop"] is True
        assert (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8") == dec2_snapshot
        ev2_after = app.state.store.conn.execute("SELECT COUNT(*) FROM choreography_events").fetchone()[0]
        assert ev2_after == ev2_before


def test_safety_audit_markdown_parsing_edge_cases(tmp_path: Path) -> None:
    from ai_office.safety_audit import run_workspace_safety_audit

    ws = tmp_path / "ws-md-edges"
    for d in ("wiki", "tasks", "ops", "ban-giao", "thanh-pham"):
        (ws / d).mkdir(parents=True, exist_ok=True)

    # 1. Bold/backtick done-task Markdown variants with [GIẢ ĐỊNH]
    (ws / "tasks" / "edge-bold-after-colon.md").write_text(
        "# Task A\n- **Trạng thái:** Đã xong\n- Ghi chú: [GIẢ ĐỊNH] 10%\n",
        encoding="utf-8",
    )
    (ws / "tasks" / "edge-backtick-status.md").write_text(
        "# Task B\n- Trạng thái: `done`\n- Ghi chú: [GIẢ ĐỊNH] 20%\n",
        encoding="utf-8",
    )
    (ws / "tasks" / "edge-bold-both.md").write_text(
        "# Task C\n- **Status:** **Hoàn thành**\n- Ghi chú: [GIẢ ĐỊNH] 30%\n",
        encoding="utf-8",
    )

    # 2. **Thư mục:** <valid_path> must NOT falsely trigger session_registry_conflict
    (ws / "ops" / "so-phien.md").write_text(
        f"# SỔ PHIÊN\n- **Thư mục:** {ws.resolve()}\n",
        encoding="utf-8",
    )

    # 3. Fenced code-block state tracking (single-line inline ```phone```, nested ``` inside ````, ~~~ fences)
    (ws / "wiki" / "fence-edges.md").write_text(
        "# Fence Edge Cases\n"
        "- Inline triple backticks: ```0912345678```\n"
        "- Prose after inline triple backticks: 0987654321\n"
        "````markdown\n"
        "```\n"
        "0911222333\n"
        "```\n"
        "````\n"
        "~~~text\n"
        "```\n"
        "0922333444\n"
        "~~~not-closing\n"
        "0933444555\n"
        "~~~   \n"
        "- Prose after tilde fence close: 0944555666\n",
        encoding="utf-8",
    )

    audit = run_workspace_safety_audit(ws, ops=None)
    assert audit["ok"] is False

    by_cat: dict[str, list[dict[str, str]]] = {}
    for f in audit["findings"]:
        by_cat.setdefault(f["category"], []).append(f)

    assert "session_registry_conflict" not in by_cat

    done_paths = {f["path"] for f in by_cat.get("unverified_assumption_in_done", [])}
    assert done_paths == {
        "tasks/edge-bold-after-colon.md",
        "tasks/edge-backtick-status.md",
        "tasks/edge-bold-both.md",
    }

    phone_details = [f["detail"] for f in by_cat.get("phone_leak", [])]
    joined_phones = "\n".join(phone_details)
    assert "0912***678" in joined_phones
    assert "0987***321" in joined_phones
    assert "0944***666" in joined_phones
    # Numbers properly inside 4-backtick and tilde fences MUST NOT be flagged
    assert "0911***333" not in joined_phones
    assert "0922***444" not in joined_phones
    assert "0933***555" not in joined_phones


def test_c2_goals_submit_defaults_to_core_6_on_modular_v5_and_i1_choreography(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    repo_root = Path(__file__).resolve().parents[1]
    ws = tmp_path / "modular-goal-co"
    init_company_workspace(
        slug="modular-goal-co",
        display_name="Modular Goal Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=repo_root,
        roster_preset="modular_v5",
    )

    app = create_app(office_root=ws, seed_if_empty=False, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        # C2: POST /api/v4/goals/submit WITHOUT preset_type returns 200 OK on fresh 6-core modular_v5!
        resp = client.post(
            "/api/v4/goals/submit",
            json={
                "muc_tieu": "Ra 3 video ngắn đầu tuần từ nỗi đau khách hàng",
                "han": "3 ngày",
                "ngan_sach_vnd": 0,
                "rang_buoc": "Video faceless chuẩn bộ nhận diện",
                "xong_khi": "Đạt >= 8/10 điểm chấm chéo",
                "can_toi_duyet": "Kịch bản cuối",
            },
        )
        assert resp.status_code == 200, resp.text
        data = resp.json()
        assert data["ok"] is True
        assignees = [t["assignee_slug"] for t in data["tasks_created"]]
        assert assignees == ["leader", "nghien-cuu", "content", "media", "social"]

        # I1: choreography events resolve canonical modular_v5 IDs & preserve from_slug/to_slug
        ch_resp = client.post(
            "/api/v4/choreography/emit",
            json={
                "event_type": "handoff_walk",
                "from_slug": "leader",
                "to_slug": "social",
                "bubble_text": "Chốt lịch đăng tuần cho Social!",
            },
        )
        assert ch_resp.status_code == 200, ch_resp.text
        evt = ch_resp.json()
        assert evt["from_slug"] == "leader"
        assert evt["to_slug"] == "social"
        assert evt["from_agent_id"] == 2  # leader canonical role_id=2 (not fallback 1!)
        assert evt["to_agent_id"] == 6  # social canonical role_id=6 (not None!)

        state_resp = client.get("/api/v4/state")
        assert state_resp.status_code == 200
        choreos = state_resp.json()["choreography"]
        matched = next((c for c in choreos if c["from_slug"] == "leader" and c["to_slug"] == "social"), None)
        assert matched is not None
        assert matched["from_agent_id"] == 2
        assert matched["to_agent_id"] == 6


def test_i5_cli_roster_sync_m1_doctor_engine_built_and_m14_secrets_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    from ai_office import cli
    from ai_office.workspace_manager import init_company_workspace

    home_dir = tmp_path / "home"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home_dir))
    repo_root = Path(__file__).resolve().parents[1]

    # M14: Reject initializing a workspace inside or overlapping <AI_OFFICE_HOME>/secrets
    with pytest.raises(ValueError, match="secrets"):
        init_company_workspace(
            slug="bad-sec-1",
            display_name="Bad Sec 1",
            workspace_path=home_dir / "secrets" / "nested",
            industry_template="an-uong",
            engine_root=repo_root,
        )
    with pytest.raises(ValueError, match="secrets"):
        init_company_workspace(
            slug="bad-sec-2",
            display_name="Bad Sec 2",
            workspace_path=home_dir,
            industry_template="an-uong",
            engine_root=repo_root,
        )

    ws = tmp_path / "sync-co"
    init_company_workspace(
        slug="sync-co",
        display_name="Sync Co",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=repo_root,
    )

    # M1: run_doctor checks engine_root pixel-office/dist for isolated workspaces
    doc = cli.run_doctor(ws, enable_neural=False)
    expected_built = (
        (repo_root / "pixel-office" / "dist" / "cli.js").exists()
        and (repo_root / "pixel-office" / "dist" / "webview" / "index.html").exists()
    )
    assert doc["pixel_2d_3d_office_built"] is expected_built

    # I5: CLI enable-role and disable-role push /api/internal/roster-sync best-effort
    pushed: list[dict[str, object]] = []

    def _fake_push(roster_preset: str, roster: list[dict], **kwargs: object) -> bool:
        pushed.append({"roster_preset": roster_preset, "count": len(roster), **kwargs})
        return True

    monkeypatch.setattr(cli, "push_roster_sync", _fake_push)
    rc_en = cli.main(["--workspace", str(ws), "enable-role", "web-seo"])
    assert rc_en == 0
    en_out = json.loads(capsys.readouterr().out)
    assert en_out["ok"] is True
    assert en_out["pixel_sync_sent"] is True
    assert len(pushed) == 1 and pushed[0]["action"] == "enable" and pushed[0]["slug"] == "web-seo"

    rc_dis = cli.main(["--workspace", str(ws), "disable-role", "web-seo"])
    assert rc_dis == 0
    dis_out = json.loads(capsys.readouterr().out)
    assert dis_out["ok"] is True
    assert dis_out["pixel_sync_sent"] is True
    assert len(pushed) == 2 and pushed[1]["action"] == "disable" and pushed[1]["slug"] == "web-seo"

    # Best-effort: even if :3100 is down (returns False), CLI still exits 0
    monkeypatch.setattr(cli, "push_roster_sync", lambda *a, **kw: False)
    rc_offline = cli.main(["--workspace", str(ws), "enable-role", "seeding"])
    assert rc_offline == 0
    off_out = json.loads(capsys.readouterr().out)
    assert off_out["ok"] is True and off_out["pixel_sync_sent"] is False


def test_unified_hook_child_ticket_codes_and_local_clock_injection(tmp_path: Path) -> None:
    import re

    from ai_office.hooks.office_hook import _extract_ticket_code, process_hook_event

    clock_re = re.compile(r"Giờ hiện tại: \d{4}-\d{2}-\d{2} \d{2}:\d{2}\.")

    # 1. Child ticket code extraction: valid parent/child codes match; malformed boundaries do NOT
    assert _extract_ticket_code("Phiếu phòng 261130-09") == "261130-09"
    assert _extract_ticket_code("Làm phiếu con 261130-09a cho nghiên cứu") == "261130-09a"
    assert _extract_ticket_code("Đọc tasks/261130-09b-kich-ban.md") == "261130-09b"
    assert _extract_ticket_code("Mã sai 261130-09ab không hợp lệ") is None
    assert _extract_ticket_code("Mã sai 1261130-09 không hợp lệ") is None
    assert _extract_ticket_code("Mã sai 261130-09A chữ hoa không hợp lệ") is None

    # 2. SessionStart (startup CEO) injects Mã phiên + Tên phiên + Giờ hiện tại
    out_start = process_hook_event(
        {
            "hook_event_name": "SessionStart",
            "source": "startup",
            "session_id": "s_clock",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_start is not None
    start_ctx = out_start["hookSpecificOutput"]["additionalContext"]
    assert "Mã phiên này: s_clock." in start_ctx
    assert "Tên phiên: CEO." in start_ctx
    assert clock_re.search(start_ctx)

    # 3. UserPromptSubmit on `/nhan-vai ...` preserves sessionTitle + Mã phiên + Giờ hiện tại
    out_role = process_hook_event(
        {
            "hook_event_name": "UserPromptSubmit",
            "session_id": "s_clock",
            "prompt": "/nhan-vai Nghiên cứu",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_role is not None
    assert out_role["hookSpecificOutput"]["sessionTitle"] == "Nghiên cứu"
    role_ctx = out_role["hookSpecificOutput"]["additionalContext"]
    assert "Mã phiên này: s_clock." in role_ctx
    assert "Tên phiên đã đặt: Nghiên cứu." in role_ctx
    assert clock_re.search(role_ctx)

    # 4. SessionStart (resume) also injects Giờ hiện tại while keeping saved sessionTitle
    out_resume = process_hook_event(
        {
            "hook_event_name": "SessionStart",
            "source": "resume",
            "session_id": "s_clock",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_resume is not None
    assert out_resume["hookSpecificOutput"]["sessionTitle"] == "Nghiên cứu"
    assert clock_re.search(out_resume["hookSpecificOutput"]["additionalContext"])

    # 5. Regular non-/nhan-vai UserPromptSubmit injects Giờ hiện tại without logging prompt text
    out_regular = process_hook_event(
        {
            "hook_event_name": "UserPromptSubmit",
            "session_id": "s_clock",
            "prompt": "Kiểm tiến độ hôm nay SECRET_TURN_TEXT_9123",
        },
        tmp_path,
        pixel_url="",
    )
    assert out_regular is not None
    assert out_regular["hookSpecificOutput"]["hookEventName"] == "UserPromptSubmit"
    assert clock_re.fullmatch(out_regular["hookSpecificOutput"]["additionalContext"])
    assert "SECRET_TURN_TEXT_9123" not in json.dumps(out_regular, ensure_ascii=False)

    # 6. PreToolUse extracts child ticket code `261130-09a` and ignores `261130-09ab`
    process_hook_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "s_clock",
            "tool_name": "Agent",
            "tool_input": {
                "subagent_type": "nghien-cuu",
                "prompt": "Đọc tasks/261130-09a-quet-noi-dau.md và thực hiện",
            },
        },
        tmp_path,
        pixel_url="",
    )
    process_hook_event(
        {
            "hook_event_name": "PreToolUse",
            "session_id": "s_clock",
            "tool_name": "Agent",
            "tool_input": {
                "subagent_type": "nghien-cuu",
                "prompt": "Đọc tasks/261130-09ab-malformed.md",
            },
        },
        tmp_path,
        pixel_url="",
    )

    log_text = (tmp_path / "ops" / "phien-tu-dong.jsonl").read_text(encoding="utf-8")
    assert "SECRET_TURN_TEXT_9123" not in log_text
    pretool_recs = [
        json.loads(line)
        for line in log_text.splitlines()
        if line.strip() and json.loads(line).get("event") == "sinh_tac_vu"
    ]
    assert [r["ma_phieu"] for r in pretool_recs] == ["261130-09a", None]


def test_safety_audit_duplicate_and_malformed_child_ticket_codes(tmp_path: Path) -> None:
    from ai_office.safety_audit import run_workspace_safety_audit

    # 1. Missing tasks/ directory is handled gracefully
    empty_ws = tmp_path / "ws-no-tasks"
    empty_ws.mkdir(parents=True, exist_ok=True)
    res_empty = run_workspace_safety_audit(empty_ws, ops=None)
    assert res_empty["ok"] is True
    assert res_empty["findings"] == []

    # 2. Valid parent + child tickets + README.md + placeholder template -> clean (ok: True)
    ws = tmp_path / "ws-ticket-audit"
    tasks_dir = ws / "tasks"
    tasks_dir.mkdir(parents=True, exist_ok=True)

    (tasks_dir / "README.md").write_text(
        "---\nma: 261130-09\nloai_phieu: con\nphieu_phong: 261130-09\n---\n# README skipped\n",
        encoding="utf-8",
    )
    (tasks_dir / "mau-phieu.md").write_text(
        '---\nma: "[YYMMDD-NN cho phiếu phong và le]"\nloai_phieu: "[phong | con | le]"\nphieu_phong: ""\n---\n',
        encoding="utf-8",
    )
    (tasks_dir / "261130-09-chien-dich.md").write_text(
        "---\nma: 261130-09\nloai_phieu: phong\nphieu_phong: \"\"\n---\n# Phiếu phòng\n",
        encoding="utf-8",
    )
    (tasks_dir / "261130-09a-quet-noi-dau.md").write_text(
        "---\nma: \"261130-09a\"\nloai_phieu: con\nphieu_phong: \"261130-09\"\n---\n# Phiếu con A\n",
        encoding="utf-8",
    )
    res_clean = run_workspace_safety_audit(ws, ops=None)
    assert res_clean["ok"] is True
    assert res_clean["findings"] == []

    # 3. Malformed child ticket code (`loai_phieu: con`, `phieu_phong: 261130-09`, `ma: 261130-10`) -> warning (ok: True)
    bad_child = tasks_dir / "261130-10-con-sai-dang.md"
    bad_child.write_text(
        "---\nma: 261130-10\nloai_phieu: con\nphieu_phong: 261130-09\n---\n# Phiếu con sai mã\n",
        encoding="utf-8",
    )
    res_warn = run_workspace_safety_audit(ws, ops=None)
    assert res_warn["ok"] is True
    assert len(res_warn["findings"]) == 1
    warn_f = res_warn["findings"][0]
    assert warn_f["category"] == "invalid_child_ticket_code"
    assert warn_f["severity"] == "warning"
    assert warn_f["path"] == "tasks/261130-10-con-sai-dang.md"
    assert "261130-10" in warn_f["detail"]
    assert "261130-09" in warn_f["detail"]

    # 4. Duplicate `ma: 261130-10` across two tasks/*.md files -> high (ok: False)
    dup_file = tasks_dir / "261130-10-phieu-phong-trung.md"
    dup_file.write_text(
        "---\nma: \"261130-10\"\nloai_phieu: phong\nphieu_phong: \"\"\n---\n# Phiếu phòng trùng mã\n",
        encoding="utf-8",
    )
    res_dup = run_workspace_safety_audit(ws, ops=None)
    assert res_dup["ok"] is False
    dup_findings = [f for f in res_dup["findings"] if f["category"] == "duplicate_ticket_code"]
    assert len(dup_findings) == 1
    assert dup_findings[0]["severity"] == "high"
    assert "261130-10" in dup_findings[0]["detail"]
    assert "tasks/261130-10-con-sai-dang.md" in dup_findings[0]["detail"]
    assert "tasks/261130-10-phieu-phong-trung.md" in dup_findings[0]["detail"]



