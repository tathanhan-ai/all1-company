"""
Omnichannel 1->10 Repurposer, Dual-Layer GEO Compiler (`llms.txt` v2.1 + `@graph` JSON-LD),
and Red-Lane Safe-Draft CMS / Postiz Publishers (`ai_office.geo_publisher`)
===========================================================================================
Implements Wave-3 Production Architecture:
1. Dual-Layer GEO Compiler: Synchronized visible HTML `<details>` FAQ + Schema.org `@graph`
   JSON-LD (`Organization`, `Person`, `BreadcrumbList`, `BlogPosting`, `FAQPage`, `Offer`)
   with strict 1:1 Visible Content Parity and XSS-safe `</script>` escaping.
2. `llmstxt.org` v2.1 Static Bundle Compiler (`llms.txt`, `llms-full.txt`, clean `.md` mirrors)
   with hard `status in ('publish', 'published')` leak prevention.
3. Omnichannel `1 -> 10` Campaign Scaffolder & Provenance DAG (`CORE_TRUTH_PACK.yaml` +
   `ASSET_DEPENDENCY_GRAPH.json` + `.stale_lock.json` quarantine when `FACT_LEDGER.md` changes).
4. Safe-Draft Publishers for WordPress REST API, Ghost Admin API v6.0 (hex-decoded HS256 JWT +
   newsletter blast block), and Postiz Public API v1 (batched multi-channel `type='draft'`),
   guarded by `require_red_lane_approval()` before any live promotion.
"""

from __future__ import annotations

import base64
import datetime as dt
import hashlib
import hmac
import html
import json
import re
import time
import urllib.request
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable
from urllib.parse import urlencode, urlparse

import yaml

from .security import RedLaneApprovalRequiredError, redact_secrets, require_red_lane_approval
from .text_vn import nfc, slugify_vn
from .thay_tep import thay_tep

HttpTransport = Callable[[str, str, dict[str, str], bytes | None], dict[str, Any]]


def _default_json_transport(
    method: str,
    url: str,
    headers: dict[str, str],
    body: bytes | None,
) -> dict[str, Any]:
    req = urllib.request.Request(url, data=body, headers=headers, method=method.upper())
    with urllib.request.urlopen(req, timeout=30) as resp:
        raw = resp.read().decode("utf-8")
        return json.loads(raw) if raw.strip() else {}


def _sha256_short(value: str) -> str:
    return hashlib.sha256(nfc(value).encode("utf-8")).hexdigest()[:16]


@dataclass(frozen=True)
class FAQItem:
    question: str
    answer: str


@dataclass
class ArticleDraftSpec:
    title: str
    slug: str
    excerpt: str
    body_html: str
    clean_markdown: str
    canonical_site_url: str
    article_path: str
    author_name: str
    author_url: str
    author_job_title: str
    org_name: str
    org_logo_url: str
    seo_title: str
    seo_description: str
    focus_keyword: str
    og_image_url: str = ""
    og_image_alt: str = ""
    author_same_as: list[str] = field(default_factory=list)
    org_same_as: list[str] = field(default_factory=list)
    faqs: list[FAQItem] = field(default_factory=list)
    offer_price_vnd: int | None = None
    offer_name: str | None = None
    wp_category_ids: list[int] = field(default_factory=list)
    wp_tag_ids: list[int] = field(default_factory=list)
    ghost_tags: list[str] = field(default_factory=lambda: ["#ai-draft-review"])
    published_iso: str = "2026-11-29T09:00:00+07:00"


@dataclass
class PublishedDocEntry:
    section: str
    title: str
    relative_md_path: str
    summary: str
    full_markdown: str
    status: str = "publish"


# ============================================================================
# 1. DUAL-LAYER GEO COMPILER (VISIBLE HTML FAQ + @graph JSON-LD)
# ============================================================================
def compile_dual_layer_geo(
    spec: ArticleDraftSpec,
    *,
    for_ghost_lexical: bool = False,
) -> tuple[str, str, dict[str, Any]]:
    """
    Compile `(final_html_with_visible_faq, safe_jsonld_str, schema_dict)`.
    Enforces 100% Visible Content Parity between HTML `<details>` and `FAQPage` JSON-LD.
    """
    base = spec.canonical_site_url.rstrip("/")
    page_url = f"{base}/{spec.article_path.strip('/')}/"
    body = nfc(spec.body_html)
    og_url = spec.og_image_url or spec.org_logo_url

    faq_html_parts: list[str] = []
    faq_entities: list[dict[str, Any]] = []

    if spec.faqs:
        faq_html_parts.append("<h2>Câu hỏi thường gặp (FAQ)</h2>")
        if for_ghost_lexical:
            faq_html_parts.append("<!--kg-card-begin: html-->")
        faq_html_parts.append('<section class="ai-geo-faq" aria-label="Câu hỏi thường gặp">')

        for idx, item in enumerate(spec.faqs):
            q_clean = nfc(item.question)
            a_clean = nfc(item.answer)
            open_attr = " open" if idx == 0 else ""
            faq_html_parts.append(
                f"  <details{open_attr}>\n"
                f"    <summary><h3>{html.escape(q_clean)}</h3></summary>\n"
                f"    <p>{html.escape(a_clean)}</p>\n"
                f"  </details>"
            )
            faq_entities.append(
                {
                    "@type": "Question",
                    "name": q_clean,
                    "acceptedAnswer": {"@type": "Answer", "text": a_clean},
                }
            )

        faq_html_parts.append("</section>")
        if for_ghost_lexical:
            faq_html_parts.append("<!--kg-card-end: html-->")

    final_html = body + ("\n\n" + "\n".join(faq_html_parts) if faq_html_parts else "")

    graph: list[dict[str, Any]] = [
        {
            "@type": "Organization",
            "@id": f"{base}/#organization",
            "name": nfc(spec.org_name),
            "url": f"{base}/",
            "logo": {"@type": "ImageObject", "url": og_url},
            "sameAs": spec.org_same_as,
        },
        {
            "@type": "Person",
            "@id": f"{spec.author_url.rstrip('/')}/#person",
            "name": nfc(spec.author_name),
            "jobTitle": nfc(spec.author_job_title),
            "url": spec.author_url,
            "worksFor": {"@id": f"{base}/#organization"},
            "sameAs": spec.author_same_as,
        },
        {
            "@type": "BreadcrumbList",
            "@id": f"{page_url}#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Trang chủ", "item": f"{base}/"},
                {"@type": "ListItem", "position": 2, "name": nfc(spec.title), "item": page_url},
            ],
        },
        {
            "@type": "BlogPosting",
            "@id": f"{page_url}#article",
            "mainEntityOfPage": {"@type": "WebPage", "@id": f"{page_url}#webpage", "url": page_url},
            "headline": nfc(spec.title)[:110],
            "description": nfc(spec.seo_description),
            "image": [{"@type": "ImageObject", "url": og_url, "width": 1200, "height": 630}],
            "datePublished": spec.published_iso,
            "dateModified": spec.published_iso,
            "inLanguage": "vi-VN",
            "author": {"@id": f"{spec.author_url.rstrip('/')}/#person"},
            "publisher": {"@id": f"{base}/#organization"},
        },
    ]

    if spec.offer_price_vnd is not None and spec.offer_name:
        graph.append(
            {
                "@type": "Product",
                "@id": f"{page_url}#product",
                "name": nfc(spec.offer_name),
                "offers": {
                    "@type": "Offer",
                    "price": str(int(spec.offer_price_vnd)),
                    "priceCurrency": "VND",
                    "availability": "https://schema.org/InStock",
                    "url": page_url,
                },
            }
        )

    if faq_entities:
        graph.append({"@type": "FAQPage", "@id": f"{page_url}#faq", "mainEntity": faq_entities})

    schema_doc = {"@context": "https://schema.org", "@graph": graph}

    unescaped_html = html.unescape(final_html)
    for entity in faq_entities:
        if entity["name"] not in unescaped_html or entity["acceptedAnswer"]["text"] not in unescaped_html:
            raise ValueError(f"Vi phạm Visible FAQ Parity trên câu hỏi: {entity['name']}")

    jsonld_str = json.dumps(schema_doc, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    return final_html, jsonld_str, schema_doc


# ============================================================================
# 2. LLMSTXT.ORG v2.1 STATIC BUNDLE COMPILER (DRAFT-LEAK PROTECTED)
# ============================================================================
def build_llms_txt_bundle(
    *,
    output_webroot: Path,
    brand_title: str,
    brand_summary: str,
    base_url: str,
    agent_guidance_lines: list[str],
    entries: list[PublishedDocEntry],
) -> dict[str, Any]:
    """
    Generate `llms.txt` (llmstxt.org v2.1), `llms-full.txt`, and clean `.md` mirrors.
    Automatically drops any entry where `status` is not `'publish'` / `'published'`.
    """
    approved = [e for e in entries if e.status.lower() in ("publish", "published")]
    skipped_drafts = len(entries) - len(approved)
    clean_base = base_url.rstrip("/") + "/"

    llms_lines = [
        f"# {nfc(brand_title)}",
        "",
        f"> {nfc(brand_summary)}",
        "",
        f"Base URL: {clean_base}",
        "",
    ]
    if agent_guidance_lines:
        llms_lines.append("### Hướng dẫn tra cứu dành cho AI Agent")
        for line in agent_guidance_lines:
            llms_lines.append(f"- {nfc(line)}")
        llms_lines.append("")

    grouped: dict[str, list[PublishedDocEntry]] = {}
    for item in approved:
        grouped.setdefault(nfc(item.section), []).append(item)

    ordered_sections = [s for s in grouped if s != "Optional"] + (["Optional"] if "Optional" in grouped else [])
    full_blocks = [
        f"# {nfc(brand_title)} — Toàn văn Tri thức Công khai (llms-full.txt)",
        f"> Nguồn gốc chuẩn: {clean_base}llms.txt",
        "",
    ]

    written_mirrors: list[str] = []
    output_webroot.mkdir(parents=True, exist_ok=True)

    for sec in ordered_sections:
        llms_lines.append(f"## {sec}")
        llms_lines.append("")
        for doc in grouped[sec]:
            rel_path = doc.relative_md_path.lstrip("/")
            if not rel_path.endswith(".md"):
                rel_path += ".md"
            one_line = " ".join(redact_secrets(nfc(doc.summary)).splitlines())
            llms_lines.append(f"- [{nfc(doc.title)}]({rel_path}): {one_line}")

            md_target = output_webroot / rel_path
            md_target.parent.mkdir(parents=True, exist_ok=True)
            tmp_md = md_target.with_suffix(".md.tmp")
            clean_body = redact_secrets(nfc(doc.full_markdown))
            tmp_md.write_text(clean_body + "\n", encoding="utf-8")
            thay_tep(tmp_md, md_target)
            written_mirrors.append(str(md_target))

            full_blocks.extend(
                [
                    "---",
                    f"## {nfc(doc.title)}",
                    f"URL: {clean_base}{rel_path[:-3]}",
                    f"Markdown: {clean_base}{rel_path}",
                    "",
                    clean_body,
                    "",
                ]
            )
        llms_lines.append("")

    llms_path = output_webroot / "llms.txt"
    llms_full_path = output_webroot / "llms-full.txt"
    for target, text_content in (
        (llms_path, "\n".join(llms_lines).rstrip() + "\n"),
        (llms_full_path, "\n".join(full_blocks).rstrip() + "\n"),
    ):
        tmp = target.with_suffix(".txt.tmp")
        tmp.write_text(text_content, encoding="utf-8")
        thay_tep(tmp, target)

    return {
        "ok": True,
        "llms_txt": str(llms_path),
        "llms_full_txt": str(llms_full_path),
        "published_count": len(approved),
        "skipped_unapproved_drafts": skipped_drafts,
        "markdown_mirrors": written_mirrors,
    }


# ============================================================================
# 3. OMNICHANNEL 1 -> 10 CAMPAIGN REPURPOSER & FACT PROVENANCE DAG
# ============================================================================
def parse_fact_ledger(ledger_path: Path) -> dict[str, dict[str, str]]:
    """Parse Markdown table rows `| FACT-xxx | ... |` from `ops/FACT_LEDGER.md`."""
    facts: dict[str, dict[str, str]] = {}
    if not ledger_path.exists():
        return facts
    for raw_line in ledger_path.read_text(encoding="utf-8").splitlines():
        s = nfc(raw_line).strip()
        if not s.startswith("|") or "FACT-" not in s:
            continue
        cols = [c.strip(" `") for c in s.strip("|").split("|")]
        if len(cols) >= 5 and re.match(r"^FACT-\d+$", cols[0]):
            fid = cols[0]
            val_txt = cols[2]
            valid_col = cols[5] if len(cols) >= 6 else ""
            facts[fid] = {
                "fact_id": fid,
                "category": cols[1],
                "value_text": val_txt,
                "source": cols[3],
                "verified_date": cols[4],
                "valid_until": valid_col,
                "hash": _sha256_short(f"{val_txt}|{valid_col}"),
            }
    return facts


def safe_eval_derived(expr: str, numeric_env: dict[str, float]) -> float | int:
    allowed = {"round": round, "min": min, "max": max, "abs": abs}
    return eval(expr, {"__builtins__": {}}, {**allowed, **numeric_env})


class OmnichannelRepurposer:
    """
    Compiles 1 verified `CORE_TRUTH_PACK.yaml` + `FACT_LEDGER.md` into 10 synchronized
    omnichannel drafts AND maintains `ASSET_DEPENDENCY_GRAPH.json` to quarantine stale
    assets (`STALE_FACT_FLAGGED`) whenever upstream pricing/policy facts change.
    """

    TEN_ASSET_FILES: tuple[str, ...] = (
        "01_web_pillar_seo_geo.md",
        "02_web_schema_faq_offer.jsonld",
        "03_web_llms_mirror.md",
        "04_fb_founder_story.md",
        "05_fanpage_carousel_7slides.json",
        "06_tiktok_reels_60s_script.md",
        "07_threads_chain_5posts.md",
        "08_linkedin_b2b_authority.md",
        "09_zalo_zbs_followup.json",
        "10_email_b2b_nurture_3steps.md",
    )

    def __init__(self, office_root: Path) -> None:
        self.office_root = Path(office_root)
        self.ledger_path = self.office_root / "ops" / "FACT_LEDGER.md"

    def scaffold_1_to_10_bundle(
        self,
        *,
        campaign_slug: str,
        headline: str,
        primary_fact_id: str,
        price_vnd: int,
        benchmark_cost_vnd: int,
        delivery_days: int = 5,
        primary_voc_id: str = "VOC-001",
        voc_quote: str = "Thuê 2 bạn content mà tối nào cũng phải thức tới 11h đêm sửa từng câu",
        brand_name: str = "ViệtFlow AI",
        site_url: str = "https://vietflow.vn",
    ) -> dict[str, Any]:
        slug = slugify_vn(campaign_slug)
        cdir = self.office_root / "campaigns" / slug
        drafts = cdir / "drafts"
        approved = cdir / "approved"
        drafts.mkdir(parents=True, exist_ok=True)
        approved.mkdir(parents=True, exist_ok=True)

        ledger = parse_fact_ledger(self.ledger_path)
        live_primary = ledger.get(primary_fact_id)
        price_display = (
            live_primary["value_text"]
            if live_primary
            else f"{price_vnd:,}đ/tháng (đã gồm VAT)".replace(",", ".")
        )
        bench_display = f"{benchmark_cost_vnd:,}đ/tháng".replace(",", ".")
        savings_pct = round((benchmark_cost_vnd - price_vnd) / max(benchmark_cost_vnd, 1) * 100)
        savings_vnd = benchmark_cost_vnd - price_vnd
        savings_vnd_str = f"{savings_vnd:,}đ/tháng".replace(",", ".")

        f_key_var = primary_fact_id.replace("-", "_")
        truth_pack = {
            "schema_version": "2026.1",
            "campaign_id": f"CMP-{slug[:24].upper()}",
            "slug": slug,
            "last_verified_date": dt.date.today().isoformat(),
            "canonical_facts": {
                primary_fact_id: {
                    "label": "Giá gói vận hành Văn phòng AI",
                    "numeric_value": price_vnd,
                    "unit": "VND/tháng",
                    "display_text": price_display,
                    "source_ref": f"ops/FACT_LEDGER.md#{primary_fact_id}",
                },
                "FACT-BENCH": {
                    "label": "Chi phí thuê rời 2 nhân sự sơ cấp",
                    "numeric_value": benchmark_cost_vnd,
                    "unit": "VND/tháng",
                    "display_text": bench_display,
                    "source_ref": "ops/FACT_LEDGER.md#FACT-BENCH",
                },
            },
            "derived_metrics": {
                "DERIVED-001": {
                    "depends_on": [primary_fact_id, "FACT-BENCH"],
                    "formula_expr": f"round((FACT_BENCH - {f_key_var}) / FACT_BENCH * 100)",
                    "computed_value": savings_pct,
                    "unit": "%",
                },
                "DERIVED-002": {
                    "depends_on": [primary_fact_id, "FACT-BENCH"],
                    "formula_expr": f"FACT_BENCH - {f_key_var}",
                    "computed_value": savings_vnd,
                    "unit": "VND/tháng",
                },
            },
            "verbatim_voc": {primary_voc_id: nfc(voc_quote)},
        }
        pack_path = cdir / "CORE_TRUTH_PACK.yaml"
        pack_path.write_text(yaml.safe_dump(truth_pack, allow_unicode=True, sort_keys=False), encoding="utf-8")

        faqs = [
            FAQItem(
                question=f"Chi phí vận hành {brand_name} hiện tại là bao nhiêu một tháng?",
                answer=(
                    f"Mức phí niêm yết hiện hành là {price_display} [{primary_fact_id}], giúp tiết kiệm "
                    f"khoảng {savings_pct}% [DERIVED-001] so với mức {bench_display} [FACT-BENCH] khi thuê rời."
                ),
            ),
            FAQItem(
                question="Làm sao ngăn AI tự ý bịa số liệu hoặc tự đăng bài sai lên Fanpage?",
                answer=(
                    "Toàn bộ con số khóa cứng vào Sổ cái FACT_LEDGER.md và mọi ấn phẩm chỉ được lưu ở chế độ "
                    "DRAFT cho tới khi CEO bấm DUYỆT ở Làn Đỏ."
                ),
            ),
        ]
        spec = ArticleDraftSpec(
            title=nfc(headline),
            slug=slug,
            excerpt=f"Kiến trúc Văn phòng AI chuẩn hóa Sổ cái Sự thật với chi phí {price_display} [{primary_fact_id}].",
            body_html=(
                f"<p><strong>{html.escape(nfc(headline))}</strong> giải quyết triệt để tình trạng "
                f"\"{html.escape(nfc(voc_quote))}\" [{primary_voc_id}]. Với mức đầu tư {html.escape(price_display)} "
                f"[{primary_fact_id}], doanh nghiệp giữ lại {savings_vnd_str} tiền mặt [DERIVED-002] "
                f"(tương đương tiết kiệm {savings_pct}% [DERIVED-001]) và nhận bàn giao trong {delivery_days} ngày.</p>"
            ),
            clean_markdown="",
            canonical_site_url=site_url,
            article_path=f"/articles/{slug}/",
            author_name=f"Ban Chiến Lược {brand_name}",
            author_url=f"{site_url}/authors/strategy",
            author_job_title="Kiến trúc sư Hệ thống AI Doanh nghiệp",
            org_name=brand_name,
            org_logo_url=f"{site_url}/assets/logo.png",
            seo_title=nfc(headline)[:60],
            seo_description=f"Triển khai {brand_name} chi phí {price_display}, tiết kiệm {savings_pct}% chi phí cố định.",
            focus_keyword="văn phòng ai đa phòng ban",
            faqs=faqs,
            offer_price_vnd=price_vnd,
            offer_name=f"Gói vận hành {brand_name}",
        )
        _, jsonld_str, _ = compile_dual_layer_geo(spec)

        # 01. Website Pillar SEO + GEO
        (drafts / "01_web_pillar_seo_geo.md").write_text(
            f"# {nfc(headline)}\n\n"
            f"> **Tóm tắt nhanh (TL;DR):** Giải pháp khóa cứng Sổ cái Sự thật với mức phí {price_display} "
            f"`[{primary_fact_id}]`, giúp tiết kiệm {savings_pct}% `[DERIVED-001]` so với chi phí {bench_display} "
            f"`[FACT-BENCH]` và giữ lại {savings_vnd_str} `[DERIVED-002]`.\n\n"
            f"## Vì sao chủ doanh nghiệp vẫn thức khuya sửa bài của AI?\n"
            f"Nhiều chủ doanh nghiệp chia sẻ thật: *\"{nfc(voc_quote)}\"* `[{primary_voc_id}]`. "
            f"Nguyên nhân gốc nằm ở chỗ thiếu bộ nhớ đa thời gian và cổng kiểm duyệt Làn Đỏ.\n\n"
            f"## Câu hỏi thường gặp (FAQ)\n"
            + "\n".join(f"### {f.question}\n{f.answer}\n" for f in faqs),
            encoding="utf-8",
        )
        # 02. JSON-LD Schema
        (drafts / "02_web_schema_faq_offer.jsonld").write_text(jsonld_str + "\n", encoding="utf-8")
        # 03. Clean Markdown Mirror for llms.txt
        (drafts / "03_web_llms_mirror.md").write_text(
            f"# {nfc(headline)}\n\n"
            f"- Chi phí hiện hành: {price_display} `[{primary_fact_id}]`\n"
            f"- Tỷ lệ tối ưu chi phí: {savings_pct}% `[DERIVED-001]` (tiết kiệm {savings_vnd_str} `[DERIVED-002]`)\n",
            encoding="utf-8",
        )
        # 04. Facebook Founder Story (no link in body)
        (drafts / "04_fb_founder_story.md").write_text(
            f"Tuần trước một anh chủ doanh nghiệp nhắn cho mình câu này lúc 11h15 đêm:\n"
            f"\"{nfc(voc_quote)}\" [{primary_voc_id}].\n\n"
            f"Vấn đề chưa bao giờ nằm ở việc thiếu công cụ viết bài. Vấn đề là mỗi nhân sự mở một cửa sổ chat riêng, "
            f"không có Sổ cái Sự thật khóa giá bán.\n\n"
            f"Khi gom toàn bộ về 1 Văn phòng AI chuẩn hóa ({price_display} [{primary_fact_id}]), doanh nghiệp giữ lại "
            f"{savings_vnd_str} mỗi tháng [DERIVED-002]. Mình để bản sơ đồ kiến trúc dưới bình luận đầu tiên cho anh em tham khảo.\n",
            encoding="utf-8",
        )
        # 05. Fanpage/IG 7-Slide Carousel JSON
        carousel_spec = {
            "campaign_id": truth_pack["campaign_id"],
            "format_token": "ig_carousel_4_5",
            "canvas": {"width": 1080, "height": 1350},
            "slides": [
                {"slide_no": 1, "badge": "THỰC TẾ SME", "headline": nfc(voc_quote)[:72], "voc_refs": [primary_voc_id], "fact_refs": []},
                {"slide_no": 2, "badge": "LỖ HỔNG #1", "headline": "Chat rời 5 cửa sổ làm lệch giá bán giữa Web và Zalo", "fact_refs": []},
                {"slide_no": 3, "badge": "LỖ HỔNG #2", "headline": "Văn mẫu dịch máy làm rớt tương tác tự nhiên", "fact_refs": []},
                {"slide_no": 4, "badge": "KIẾN TRÚC MỚI", "headline": "1 Nghiên cứu gốc tách ra 10 ấn phẩm khóa cứng FACT_LEDGER", "fact_refs": []},
                {
                    "slide_no": 5,
                    "badge": "HIỆU QUẢ CHI PHÍ",
                    "headline": f"Giữ lại {savings_vnd_str} tiền mặt [DERIVED-002]",
                    "highlight_stat": f"-{savings_pct}% [DERIVED-001]",
                    "subtext": f"Chi phí {price_display} [{primary_fact_id}] so với {bench_display} [FACT-BENCH]",
                    "fact_refs": [primary_fact_id, "FACT-BENCH"],
                    "derived_refs": ["DERIVED-001", "DERIVED-002"],
                },
                {"slide_no": 6, "badge": "AN TOÀN LÀN ĐỎ", "headline": f"Bàn giao trong {delivery_days} ngày làm việc, 100% chế độ Nháp an toàn", "fact_refs": []},
                {"slide_no": 7, "badge": "BƯỚC TIẾP THEO", "headline": f"Nhận Demo 1-1 cùng {brand_name} trong 15 phút", "fact_refs": []},
            ],
        }
        (drafts / "05_fanpage_carousel_7slides.json").write_text(
            json.dumps(carousel_spec, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        # 06. Short-video 60s script (<= 18 syllables per spoken sentence!)
        (drafts / "06_tiktok_reels_60s_script.md").write_text(
            "# Kịch bản TikTok / Reels 60s (Chuẩn <= 18 âm tiết/hơi thở)\n\n"
            "Thuê hai bạn viết bài mà tối vẫn thức sửa từng câu? [" + primary_voc_id + "]\n"
            "Lỗi nằm ở chỗ AI không có sổ cái sự thật chung.\n"
            "Đổi giá trên web xong, nhân viên Zalo vẫn báo nhầm giá cũ.\n"
            f"Gói vận hành mới chỉ tốn {price_display} [{primary_fact_id}].\n"
            f"Bạn tiết kiệm ngay {savings_pct}% chi phí cố định mỗi tháng [DERIVED-001].\n"
            "Mọi bài đăng đều dừng ở bản nháp chờ sếp bấm duyệt.\n",
            encoding="utf-8",
        )
        # 07. Threads 5-post chain
        (drafts / "07_threads_chain_5posts.md").write_text(
            f"1/5 Nghịch lý 2026: Có AI viết bài nhanh gấp 10 lần nhưng chủ DN lại tốn gấp đôi thời gian đọc soát lỗi [{primary_voc_id}].\n\n"
            "2/5 Lý do số 1: AI quên sạch góp ý sửa bài của tuần trước ngay khi nén hội thoại.\n\n"
            "3/5 Lý do số 2: Giá bán đổi ở phòng Marketing nhưng phòng Content và Zalo CSKH vẫn lấy số cũ.\n\n"
            f"4/5 Khi khóa toàn bộ vào 1 Sổ cái Bi-Temporal ({price_display} [{primary_fact_id}]), chi phí giảm {savings_pct}% [DERIVED-001].\n\n"
            "5/5 Team bạn đang mất nhiều giờ nhất ở khâu viết nháp hay khâu rà soát số liệu?\n",
            encoding="utf-8",
        )
        # 08. LinkedIn B2B post
        (drafts / "08_linkedin_b2b_authority.md").write_text(
            f"# Bài toán Kinh tế Đơn vị (Unit Economics) khi vận hành Văn phòng AI 2026\n\n"
            f"Thay vì phát tài khoản chat rời rạc, mô hình Sổ cái Sự thật + Làn Đỏ giúp doanh nghiệp vận hành ở mức "
            f"{price_display} `[{primary_fact_id}]` — tối ưu {savings_pct}% `[DERIVED-001]` so với mức {bench_display} `[FACT-BENCH]`.\n",
            encoding="utf-8",
        )
        # 09. Zalo ZBS 2026 Template JSON
        zbs_payload = {
            "campaign_id": truth_pack["campaign_id"],
            "channel": "zalo_zbs_2026",
            "approval_lane": "RED_LANE_CEO_REQUIRED",
            "templates": [
                {
                    "template_code": "ZBS_TAG2_CONFIRM_DEMO",
                    "zbs_tag": "Tag 2 - Customer Care",
                    "fact_refs": [primary_fact_id],
                    "derived_refs": ["DERIVED-001"],
                    "body_text": (
                        f"Chào {{{{salutation}}}} {{{{name}}}}, {brand_name} xác nhận lịch Demo 15 phút. "
                        f"Gói tiêu chuẩn hiện hành là {price_display} [{primary_fact_id}] (tối ưu {savings_pct}% [DERIVED-001])."
                    ),
                }
            ],
        }
        (drafts / "09_zalo_zbs_followup.json").write_text(
            json.dumps(zbs_payload, ensure_ascii=False, indent=2) + "\n",
            encoding="utf-8",
        )
        # 10. B2B 3-Step Email Sequence
        (drafts / "10_email_b2b_nurture_3steps.md").write_text(
            f"## Email 1 (D+0): Bản kiểm toán quy trình nội dung cho doanh nghiệp\n"
            f"- Nỗi đau phổ biến: \"{nfc(voc_quote)}\" [{primary_voc_id}]\n\n"
            f"## Email 2 (D+2): Bảng tính tiết kiệm {savings_vnd_str} [DERIVED-002]\n"
            f"- Đối chiếu gói {price_display} [{primary_fact_id}] với mức {bench_display} [FACT-BENCH] (giảm {savings_pct}% [DERIVED-001]).\n\n"
            f"## Email 3 (D+5): Tài liệu 1 trang trình Ban Giám Đốc & lịch Demo 15 phút\n",
            encoding="utf-8",
        )

        graph_info = self.propagate_fact_updates(cdir)
        return {
            "ok": True,
            "campaign_dir": str(cdir),
            "truth_pack": str(pack_path),
            "generated_assets": [str(drafts / fname) for fname in self.TEN_ASSET_FILES],
            "dependency_graph": graph_info,
        }

    def propagate_fact_updates(self, campaign_dir: Path) -> dict[str, Any]:
        """
        Compute SHA-256 hashes against `ops/FACT_LEDGER.md`, recompute `derived_metrics`,
        flag `STALE_FACT_FLAGGED` on downstream assets if any upstream fact changed,
        and write `.stale_lock.json` inside `approved/` to block accidental publishing!
        """
        pack_path = campaign_dir / "CORE_TRUTH_PACK.yaml"
        graph_path = campaign_dir / "ASSET_DEPENDENCY_GRAPH.json"
        if not pack_path.exists():
            return {"ok": False, "error": f"Missing {pack_path}"}

        ledger_facts = parse_fact_ledger(self.ledger_path)
        pack = yaml.safe_load(pack_path.read_text(encoding="utf-8"))
        prev_graph = (
            json.loads(graph_path.read_text(encoding="utf-8"))
            if graph_path.exists()
            else {"fact_hashes": {}, "assets": {}}
        )

        changed_facts: list[str] = []
        current_hashes: dict[str, str] = {}
        numeric_env: dict[str, float] = {}

        for fid, meta in pack.get("canonical_facts", {}).items():
            live = ledger_facts.get(fid)
            live_hash = live["hash"] if live else _sha256_short(str(meta.get("display_text", "")))
            current_hashes[fid] = live_hash
            if fid in prev_graph.get("fact_hashes", {}) and prev_graph["fact_hashes"][fid] != live_hash:
                changed_facts.append(fid)
            # Extract numeric override if live ledger updated a number
            num_val = meta.get("numeric_value")
            if live and fid in changed_facts:
                digits = re.sub(r"[^\d]", "", live["value_text"].split("/")[0])
                if digits:
                    num_val = int(digits)
            if num_val is not None:
                numeric_env[fid.replace("-", "_")] = float(num_val)

        impacted_derived: dict[str, Any] = {}
        for did, dmeta in pack.get("derived_metrics", {}).items():
            deps = dmeta.get("depends_on", [])
            new_val = safe_eval_derived(dmeta["formula_expr"], numeric_env)
            if any(f in changed_facts for f in deps) or new_val != dmeta.get("computed_value"):
                impacted_derived[did] = {
                    "old_value": dmeta.get("computed_value"),
                    "new_value": new_val,
                    "depends_on": deps,
                }

        assets_status: dict[str, Any] = {}
        stale_assets: list[dict[str, Any]] = []

        for sub_name in ("drafts", "approved"):
            sub_dir = campaign_dir / sub_name
            if not sub_dir.exists():
                continue
            for fpath in sorted(sub_dir.rglob("*")):
                if fpath.is_dir() or fpath.name.startswith(".") or fpath.suffix.lower() in (".png", ".jpg", ".webp"):
                    continue
                rel = str(fpath.relative_to(campaign_dir))
                txt = fpath.read_text(encoding="utf-8", errors="ignore")
                f_refs = sorted(set(re.findall(r"FACT-[A-Z0-9]+", txt)))
                d_refs = sorted(set(re.findall(r"DERIVED-\d+", txt)))

                hit_facts = [f for f in f_refs if f in changed_facts]
                hit_derived = [d for d in d_refs if d in impacted_derived]
                is_stale = bool(hit_facts or hit_derived)
                status = "STALE_FACT_FLAGGED" if is_stale else "SYNCED_VALID"

                assets_status[rel] = {
                    "status": status,
                    "fact_refs": f_refs,
                    "derived_refs": d_refs,
                    "triggered_by_facts": hit_facts,
                    "triggered_by_derived": hit_derived,
                    "requires_png_rerender": bool("carousel" in fpath.name and is_stale),
                }
                if is_stale:
                    stale_assets.append({"file": rel, **assets_status[rel]})

        approved_dir = campaign_dir / "approved"
        lock_file = approved_dir / ".stale_lock.json"
        if stale_assets:
            approved_dir.mkdir(parents=True, exist_ok=True)
            lock_file.write_text(
                json.dumps(
                    {
                        "locked_at": dt.datetime.now(dt.timezone.utc).isoformat(),
                        "reason": "Upstream fact changed in ops/FACT_LEDGER.md — Quarantine active!",
                        "changed_facts": changed_facts,
                        "impacted_derived": impacted_derived,
                        "stale_assets": stale_assets,
                    },
                    ensure_ascii=False,
                    indent=2,
                ),
                encoding="utf-8",
            )
        elif lock_file.exists() and not stale_assets:
            lock_file.unlink()

        new_graph = {
            "updated_at": dt.datetime.now(dt.timezone.utc).isoformat(),
            "fact_hashes": current_hashes,
            "impacted_derived_metrics": impacted_derived,
            "assets": assets_status,
        }
        graph_path.write_text(json.dumps(new_graph, ensure_ascii=False, indent=2), encoding="utf-8")
        return {
            "ok": True,
            "campaign": campaign_dir.name,
            "changed_facts": changed_facts,
            "impacted_derived": impacted_derived,
            "stale_asset_count": len(stale_assets),
            "stale_assets": stale_assets,
            "stale_lock_file": str(lock_file) if stale_assets else None,
        }


# ============================================================================
# 4. SAFE-DRAFT & RED-LANE GUARDED CMS / SOCIAL PUBLISHERS
# ============================================================================
def _ensure_no_stale_campaign_lock(campaign_dir: Path | None) -> None:
    if campaign_dir is None:
        return
    lock_file = Path(campaign_dir) / "approved" / ".stale_lock.json"
    if lock_file.exists():
        raise RedLaneApprovalRequiredError(
            f"[STALE-FACT QUARANTINE] Chiến dịch `{campaign_dir.name}` đang bị khóa bởi `{lock_file}` "
            "do sự thật gốc trong `ops/FACT_LEDGER.md` đã thay đổi. Cấm xuất bản ấn phẩm chứa giá/số liệu cũ!"
        )


class WordPressDraftPublisher:
    """Safe-Draft WordPress REST API v2 publisher with RankMath/Yoast + `_ai_office_geo_jsonld`."""

    def __init__(
        self,
        site_url: str,
        username: str,
        app_password: str,
        *,
        decisions_file: Path,
        transport: HttpTransport | None = None,
    ) -> None:
        parsed = urlparse(site_url)
        if parsed.scheme != "https" and not (parsed.hostname or "").endswith((".local", ".test")):
            raise ValueError("WordPress Application Password bắt buộc kết nối qua HTTPS!")
        self.site_url = site_url.rstrip("/")
        self.api_base = f"{self.site_url}/wp-json/wp/v2"
        cred = base64.b64encode(f"{username}:{app_password}".encode("utf-8")).decode("ascii")
        self.headers = {
            "Authorization": f"Basic {cred}",
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        self.decisions_file = decisions_file
        self.transport = transport or _default_json_transport

    def push_safe_draft(self, spec: ArticleDraftSpec, featured_media_id: int | None = None) -> dict[str, Any]:
        full_html, jsonld_str, _ = compile_dual_layer_geo(spec, for_ghost_lexical=False)
        payload: dict[str, Any] = {
            "title": nfc(spec.title),
            "slug": spec.slug,
            "status": "draft",  # HARD INTERLOCK: Always draft on agent push
            "excerpt": nfc(spec.excerpt),
            "content": full_html,
            "categories": spec.wp_category_ids,
            "tags": spec.wp_tag_ids,
            "meta": {
                "rank_math_title": nfc(spec.seo_title)[:60],
                "rank_math_description": nfc(spec.seo_description)[:155],
                "rank_math_focus_keyword": nfc(spec.focus_keyword),
                "_yoast_wpseo_title": nfc(spec.seo_title)[:60],
                "_yoast_wpseo_metadesc": nfc(spec.seo_description)[:155],
                "_yoast_wpseo_focuskw": nfc(spec.focus_keyword),
                "_ai_office_geo_jsonld": jsonld_str,
                "_ai_office_clean_markdown": nfc(spec.clean_markdown),
            },
        }
        if featured_media_id is not None:
            payload["featured_media"] = int(featured_media_id)

        resp = self.transport(
            "POST",
            f"{self.api_base}/posts",
            self.headers,
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        return {
            "cms": "wordpress",
            "post_id": resp.get("id"),
            "status": resp.get("status", "draft"),
            "editor_url": f"{self.site_url}/wp-admin/post.php?post={resp.get('id')}&action=edit",
        }

    def promote_draft_to_publish(
        self,
        post_id: int,
        *,
        decision_id: str | None,
        campaign_dir: Path | None = None,
    ) -> dict[str, Any]:
        _ensure_no_stale_campaign_lock(campaign_dir)
        require_red_lane_approval(f"wordpress_publish_post:{post_id}", decision_id, self.decisions_file)
        resp = self.transport(
            "POST",
            f"{self.api_base}/posts/{int(post_id)}",
            self.headers,
            json.dumps({"status": "publish"}, ensure_ascii=False).encode("utf-8"),
        )
        return {"cms": "wordpress", "post_id": post_id, "status": resp.get("status", "publish"), "decision_id": decision_id}


class GhostDraftPublisher:
    """Ghost Admin API v6.0 Safe-Draft Publisher (Hex-decoded HS256 JWT + Newsletter Blast Block)."""

    def __init__(
        self,
        admin_url: str,
        admin_api_key: str,
        *,
        decisions_file: Path,
        api_version: str = "v6.0",
        transport: HttpTransport | None = None,
    ) -> None:
        if ":" not in admin_api_key:
            raise ValueError("Ghost Admin API Key phải có định dạng '<id>:<hex_secret>'")
        self.admin_url = admin_url.rstrip("/")
        self.admin_base = f"{self.admin_url}/ghost/api/admin"
        self.key_id, self.hex_secret = admin_api_key.split(":", 1)
        self.secret_bytes = bytes.fromhex(self.hex_secret)
        self.api_version = api_version
        self.decisions_file = decisions_file
        self.transport = transport or _default_json_transport

    def mint_jwt(self, now_epoch: int | None = None) -> str:
        iat = int(now_epoch if now_epoch is not None else time.time())
        header = {"alg": "HS256", "typ": "JWT", "kid": self.key_id}
        payload = {"iat": iat, "exp": iat + 300, "aud": "/admin/"}
        b64u = lambda b: base64.urlsafe_b64encode(b).rstrip(b"=").decode("ascii")
        h_b64 = b64u(json.dumps(header, separators=(",", ":")).encode("utf-8"))
        p_b64 = b64u(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
        sig = hmac.new(self.secret_bytes, f"{h_b64}.{p_b64}".encode("ascii"), hashlib.sha256).digest()
        return f"{h_b64}.{p_b64}.{b64u(sig)}"

    def _headers(self) -> dict[str, str]:
        return {
            "Authorization": f"Ghost {self.mint_jwt()}",
            "Accept-Version": self.api_version,
            "Content-Type": "application/json; charset=utf-8",
        }

    def push_safe_draft(self, spec: ArticleDraftSpec, extra_query: dict[str, str] | None = None) -> dict[str, Any]:
        q_params = {"source": "html", **(extra_query or {})}
        if "newsletter" in q_params or "email_segment" in q_params:
            raise RedLaneApprovalRequiredError(
                "[GHOST NEWSLETTER GUARDRAIL] Tuyệt đối cấm truyền tham số `?newsletter=` hoặc `email_segment` từ Agent!"
            )

        full_html, jsonld_str, _ = compile_dual_layer_geo(spec, for_ghost_lexical=True)
        body = {
            "posts": [
                {
                    "title": nfc(spec.title)[:250],
                    "slug": spec.slug,
                    "status": "draft",  # HARD INTERLOCK
                    "email_only": False,
                    "feature_image": spec.og_image_url or None,
                    "feature_image_alt": nfc(spec.og_image_alt)[:120],
                    "custom_excerpt": nfc(spec.excerpt)[:295],
                    "tags": [{"name": nfc(t)} for t in spec.ghost_tags],
                    "meta_title": nfc(spec.seo_title)[:60],
                    "meta_description": nfc(spec.seo_description)[:155],
                    "codeinjection_head": f'<script type="application/ld+json">{jsonld_str}</script>',
                    "html": full_html,
                }
            ]
        }
        url = f"{self.admin_base}/posts/?{urlencode(q_params)}"
        resp = self.transport("POST", url, self._headers(), json.dumps(body, ensure_ascii=False).encode("utf-8"))
        post = (resp.get("posts") or [{}])[0]
        return {
            "cms": "ghost",
            "post_id": post.get("id"),
            "status": post.get("status", "draft"),
            "updated_at": post.get("updated_at"),
        }


class PostizDraftPublisher:
    """
    Postiz Open-Source Social Scheduler v1 Client:
    Batches multi-channel posts (`facebook`, `instagram`, `threads`, `tiktok`, `linkedin`)
    in a single `POST /public/v1/posts` call with `"type": "draft"`, and requires CEO
    Red-Lane approval before calling `PUT /public/v1/posts/{id}/status` (`{"status": "schedule"}`).
    """

    def __init__(
        self,
        base_url: str,
        api_key: str,
        *,
        decisions_file: Path,
        transport: HttpTransport | None = None,
    ) -> None:
        self.api_base = f"{base_url.rstrip('/')}/public/v1"
        # Postiz Public REST API uses raw key in Authorization header (no 'Bearer ')
        self.headers = {
            "Authorization": api_key.strip(),
            "Accept": "application/json",
            "Content-Type": "application/json; charset=utf-8",
        }
        self.decisions_file = decisions_file
        self.transport = transport or _default_json_transport

    def create_omnichannel_draft_bundle(
        self,
        *,
        scheduled_iso: str,
        channel_posts: list[dict[str, Any]],
    ) -> dict[str, Any]:
        posts_array: list[dict[str, Any]] = []
        for item in channel_posts:
            provider = nfc(item["provider"]).lower()
            settings: dict[str, Any] = {"__type": provider, **(item.get("settings") or {})}
            if provider == "linkedin" and item.get("images") and len(item["images"]) > 1:
                settings.setdefault("post_as_images_carousel", True)

            posts_array.append(
                {
                    "integration": {"id": item["integration_id"]},
                    "value": [
                        {
                            "content": nfc(item["content"]),
                            "image": item.get("images", []),
                        }
                    ],
                    "settings": settings,
                }
            )

        payload = {
            "type": "draft",  # HARD INTERLOCK: Never 'now' or 'schedule' from AI Agent!
            "date": scheduled_iso,
            "shortLink": False,
            "tags": [],
            "posts": posts_array,
        }
        resp = self.transport(
            "POST",
            f"{self.api_base}/posts",
            self.headers,
            json.dumps(payload, ensure_ascii=False).encode("utf-8"),
        )
        return {"scheduler": "postiz", "type": "draft", "channels_batched": len(posts_array), "response": resp}

    def approve_and_schedule(
        self,
        post_id: str,
        *,
        decision_id: str | None,
        campaign_dir: Path | None = None,
    ) -> dict[str, Any]:
        _ensure_no_stale_campaign_lock(campaign_dir)
        require_red_lane_approval(f"postiz_schedule_post:{post_id}", decision_id, self.decisions_file)
        resp = self.transport(
            "PUT",
            f"{self.api_base}/posts/{post_id}/status",
            self.headers,
            json.dumps({"status": "schedule"}, ensure_ascii=False).encode("utf-8"),
        )
        return {"scheduler": "postiz", "post_id": post_id, "status": "schedule", "decision_id": decision_id, "response": resp}
