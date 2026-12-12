# python 3.12 / tests/test_20_web_wiki_lifecycle_and_approvals.py / TDD suite for 4-state wiki lifecycle & Claude Desktop outbox bridge
"""Test Suite 20: 4-State Enterprise Wiki Lifecycle, Survey Pre-Seeding, Web Inline Save, Claude Desktop Outbox Dispatch & SePay Webhook Alias."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.webapp.server import create_app

REPO_ROOT = Path(__file__).resolve().parents[1]


def _seed_template_wiki_dir(ws_root: Path) -> None:
    src_wiki = REPO_ROOT / "templates" / "wiki"
    dst_wiki = ws_root / "wiki"
    dst_wiki.mkdir(parents=True, exist_ok=True)
    for md in src_wiki.glob("*.md"):
        shutil.copyfile(md, dst_wiki / md.name)
    cur_rules = ws_root / "CURRENT_RULES.md"
    if not cur_rules.exists():
        cur_rules.write_text(
            "# Luật hiện hành\n\n<!-- AI_OFFICE_WIKI_SYNC_START -->\n<!-- AI_OFFICE_WIKI_SYNC_END -->\n",
            encoding="utf-8",
        )


def test_fresh_13_template_wiki_pages_report_empty_states_and_block_blank_approval(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-empty-wiki"
    _seed_template_wiki_dir(ws)

    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        st = client.get("/api/v4/state").json()
        by_name = {item["page_name"]: item for item in st["wiki_status"]}
        assert len(by_name) == 13

        for name, info in by_name.items():
            assert info["has_substantive_content"] is False, f"{name} should be empty template"
            if name in {"ngan-hang-hook.md", "bang-chung.md", "so-bai-hoc.md"}:
                assert info["is_living_log"] is True
                assert info["content_state"] == "living_empty"
            else:
                assert info["is_living_log"] is False
                assert info["content_state"] == "empty_template"

        # Module role `san-pham-dao-tao` is inactive in 6-core preset -> routes to `ceo`
        assert by_name["san-pham.md"]["effective_assignee"] == "ceo"
        assert by_name["faq-da-duyet.md"]["effective_assignee"] == "ceo"
        assert by_name["khach-hang.md"]["effective_assignee"] == "nghien-cuu"

        # Approving a blank template must be rejected with 400 so "chưa có dữ liệu" never becomes VERIFIED
        bad_approve = client.post(
            "/api/v4/wiki/approve",
            json={"page_name": "san-pham.md", "approver": "CEO"},
        )
        assert bad_approve.status_code == 400


def test_brand_survey_preseeds_non_empty_pages_without_clobbering_and_handles_all_blank(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")

    # Case A: All-blank survey with approve_wiki=True must NOT crash with 400 and must NOT approve empty profile
    ws_blank = tmp_path / "ws-blank-survey"
    _seed_template_wiki_dir(ws_blank)
    app_blank = create_app(office_root=ws_blank, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app_blank) as client_blank:
        r_blank = client_blank.post(
            "/api/v4/onboarding/brand-survey",
            json={"brand_name": "", "one_line_pitch": "", "approve_wiki": True},
        )
        assert r_blank.status_code == 200
        assert r_blank.json()["wiki_approved"] is False
        st_blank = {w["page_name"]: w for w in client_blank.get("/api/v4/wiki/status").json()["pages"]}
        assert st_blank["ho-so-doanh-nghiep.md"]["content_state"] == "empty_template"

    # Case B: Survey with real fields pre-seeds drafts (`pending_review`) without clobbering existing work
    ws = tmp_path / "ws-real-survey"
    _seed_template_wiki_dir(ws)
    existing_doi_thu = (
        "# Đối thủ\n\n"
        "- Chủ trang (`owner_role`): `nghien-cuu`\n"
        "- Trạng thái: CHƯA DUYỆT\n"
        "- Cập nhật: 2026-12-03\n\n"
        "## Danh sách\n\n"
        "- Airalo: đã phân tích chi tiết bảng giá châu Á 19 USD.\n"
    )
    (ws / "wiki" / "doi-thu.md").write_text(existing_doi_thu, encoding="utf-8")

    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        res = client.post(
            "/api/v4/onboarding/brand-survey",
            json={
                "industry_template": "ban-hang-online",
                "brand_name": "Sim3S",
                "one_line_pitch": "Cung cấp eSIM du lịch quốc tế kích hoạt 30 giây",
                "target_customer": "Người Việt đi du lịch Nhật, Hàn, Thái cần mạng ngay khi hạ cánh",
                "main_products": "",
                "why_choose_us": "Rẻ hơn roaming 60%, hỗ trợ tiếng Việt 24/7",
                "competitors": "Gohub, Gigago",
                "channels_and_budget": "TikTok kênh @sim3s và Facebook Ads 15 triệu/tháng",
                "approve_wiki": True,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["wiki_approved"] is True
        assert set(body["preseeded_pages"]) >= {"khach-hang.md", "kenh-tai-nguyen.md", "thuong-hieu.md"}
        assert "san-pham.md" not in body["preseeded_pages"]
        assert "doi-thu.md" not in body["preseeded_pages"]

        # Existing `doi-thu.md` content must remain intact (never clobbered)
        assert "Airalo: đã phân tích chi tiết" in (ws / "wiki" / "doi-thu.md").read_text(encoding="utf-8")

        pages = {w["page_name"]: w for w in client.get("/api/v4/wiki/status").json()["pages"]}
        assert pages["ho-so-doanh-nghiep.md"]["content_state"] == "approved"
        assert pages["khach-hang.md"]["content_state"] == "pending_review"
        assert pages["kenh-tai-nguyen.md"]["content_state"] == "pending_review"
        assert pages["doi-thu.md"]["content_state"] == "pending_review"
        assert pages["san-pham.md"]["content_state"] == "empty_template"


def test_put_wiki_page_demotes_verified_until_reapproved_and_supports_approve_immediately(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-save-wiki"
    _seed_template_wiki_dir(ws)

    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        # 1. Save + approve immediately in 1 click
        r1 = client.put(
            "/api/v4/wiki/page",
            json={
                "page_name": "san-pham.md",
                "content": (
                    "# Sản phẩm\n\n"
                    "- Chủ trang (`owner_role`): `san-pham-dao-tao`\n"
                    "- Trạng thái: CHƯA DUYỆT\n"
                    "- Cập nhật: 2026-12-04\n\n"
                    "## 1. Bảng sản phẩm\n\n"
                    "- Gói eSIM Nhật 7 ngày 10GB: 249.000đ\n"
                ),
                "approve_immediately": True,
                "note": "Chủ điền bảng giá eSIM Nhật",
            },
        )
        assert r1.status_code == 200
        assert r1.json()["approval_status"] == "ĐÃ DUYỆT"
        assert "249.000đ" in (ws / "CURRENT_RULES.md").read_text(encoding="utf-8")

        # 2. Subsequent edit without approve_immediately must demote back to CHƯA DUYỆT + HYPOTHESIS
        r2 = client.put(
            "/api/v4/wiki/page",
            json={
                "page_name": "san-pham.md",
                "content": (
                    "# Sản phẩm\n\n"
                    "- Chủ trang (`owner_role`): `san-pham-dao-tao`\n"
                    "- Trạng thái: ĐÃ DUYỆT\n"
                    "- Cập nhật: 2026-12-04\n\n"
                    "## 1. Bảng sản phẩm\n\n"
                    "- Gói eSIM Nhật 7 ngày 10GB: 199.000đ (giá mới đang sửa)\n"
                ),
                "approve_immediately": False,
            },
        )
        assert r2.status_code == 200
        assert r2.json()["approval_status"] == "CHƯA DUYỆT"
        assert r2.json()["confidence_tier"] == "HYPOTHESIS"
        assert "199.000đ" not in (ws / "CURRENT_RULES.md").read_text(encoding="utf-8")

        pages = {w["page_name"]: w for w in client.get("/api/v4/wiki/status").json()["pages"]}
        assert pages["san-pham.md"]["content_state"] == "pending_review"


def test_request_wiki_draft_dispatches_to_claude_desktop_outbox_and_deduplicates_clicks(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-draft-dispatch"
    _seed_template_wiki_dir(ws)
    (ws / "ops").mkdir(parents=True, exist_ok=True)
    (ws / "ops" / "so-phien.md").write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n"
        "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| CEO | thư mục thương hiệu | `ceo` | local_ceo_01 | s1 | opus | 2026-12-04 | ĐANG DÙNG |\n"
        "| Nghiên cứu | Phòng Chiến lược | `nghien-cuu` | local_nc_02 | s2 | opus | 2026-12-04 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )

    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        # First click creates task + enqueues Claude Desktop outbox event for @[CEO]
        d1 = client.post(
            "/api/v4/wiki/request-draft",
            json={
                "page_name": "doi-thu.md",
                "instruction_note": "Tập trung so sánh 3 đối thủ bán eSIM Nhật Bản",
            },
        )
        assert d1.status_code == 200
        b1 = d1.json()
        assert b1["ok"] is True
        assert len(b1["tasks"]) == 1
        task_code = b1["tasks"][0]["task_code"]
        assert b1["tasks"][0]["assignee_slug"] == "nghien-cuu"
        assert b1["desktop_sessions"]["active_count"] == 2

        # Status immediately reflects `drafting` with active_task_code
        pages = {w["page_name"]: w for w in client.get("/api/v4/wiki/status").json()["pages"]}
        assert pages["doi-thu.md"]["content_state"] == "drafting"
        assert pages["doi-thu.md"]["active_task_code"] == task_code

        # Second click on the same page reuses existing open task instead of duplicating
        d2 = client.post(
            "/api/v4/wiki/request-draft",
            json={"page_name": "doi-thu.md"},
        )
        assert d2.status_code == 200
        b2 = d2.json()
        assert b2["tasks"][0]["task_code"] == task_code
        assert b2["reused_existing"] is True

        outbox_rows = app.state.store.conn.execute(
            "SELECT event_kind, content_text, meta_json FROM channel_outbox WHERE event_kind = 'wiki_draft_requested'"
        ).fetchall()
        assert len(outbox_rows) == 1
        assert "doi-thu.md" in outbox_rows[0]["content_text"]
        assert "Tập trung so sánh 3 đối thủ" in outbox_rows[0]["content_text"]


def test_sepay_webhook_alias_matches_tunnel_url(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setenv("SEPAY_WEBHOOK_API_KEY", "sepay-win-vps-key")
    ws = tmp_path / "ws-sepay"
    _seed_template_wiki_dir(ws)

    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        unauth = client.post("/api/v4/sepay/webhook", json={"id": "TX-1", "transferAmount": 250000})
        assert unauth.status_code == 401

        ord_res = client.post(
            "/api/v4/orders/create",
            json={
                "customer_name": "Chị Lan",
                "product_name": "eSIM Nhật Bản 7 ngày",
                "amount_vnd": 250_000,
            },
        ).json()
        order_code = ord_res["order_code"]

        authed = client.post(
            "/api/v4/sepay/webhook",
            headers={"Authorization": "Apikey sepay-win-vps-key", "Content-Type": "application/json"},
            content=json.dumps(
                {
                    "id": "TX-ALIAS-01",
                    "content": f"Thanh toan {order_code}",
                    "transferAmount": 250_000,
                    "transferType": "in",
                }
            ),
        )
        assert authed.status_code == 200
        assert authed.json()["ok"] is True


def test_web_wiki_save_and_brand_survey_mask_phone_and_pass_safety_audit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.safety_audit import run_workspace_safety_audit

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-audit-wiki"
    _seed_template_wiki_dir(ws)

    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        res_save = client.put(
            "/api/v4/wiki/page",
            json={
                "page_name": "ho-so-doanh-nghiep.md",
                "content": (
                    "# Hồ sơ doanh nghiệp\n\n"
                    "- Thương hiệu: Lotus Spa\n"
                    "- Hotline đặt lịch: 0912345678\n"
                    "- Token dán nhầm: github_pat_11ABCDEFG0123456789abcdef_XYZ0123456789abcdefghij\n"
                ),
                "approve_immediately": True,
            },
        )
        assert res_save.status_code == 200
        saved_disk = (ws / "wiki" / "ho-so-doanh-nghiep.md").read_text(encoding="utf-8")
        assert "0912345678" not in saved_disk
        assert "0912***678" in saved_disk
        assert "github_pat_" not in saved_disk

        res_survey = client.post(
            "/api/v4/onboarding/brand-survey",
            json={
                "brand_name": "Lotus Spa",
                "one_line_pitch": "Chăm sóc da chuyên sâu",
                "products_and_prices": "Liệu trình 599k — liên hệ 0987654321",
                "approve_wiki": True,
            },
        )
        assert res_survey.status_code == 200

        audit = run_workspace_safety_audit(ws, app.state.ops)
        phone_or_secret = [
            f for f in audit["findings"] if f["category"] in ("phone_leak", "secret_leak")
        ]
        assert phone_or_secret == []



def test_duyet_so_tay_dung_ban_chu_da_xem(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """12/12/2026: cửa sổ Sổ tay gửi mã bản chủ vừa đọc; AI sửa trang giữa chừng thì không duyệt bản chủ chưa thấy."""
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-ban"
    _seed_template_wiki_dir(ws)
    trang = ws / "wiki" / "khach-hang.md"
    goc = "# Khách hàng\n\n- Trạng thái: CHƯA DUYỆT\n\n## Nhóm khách chính\n\nChủ shop nhỏ bán online, tự trả lời tin nhắn buổi tối.\n"
    trang.write_text(goc, encoding="utf-8")
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        def trong_state() -> dict:
            return next(w for w in client.get("/api/v4/state").json()["wiki_status"] if w["page_name"] == "khach-hang.md")

        xem = client.get("/api/v4/wiki/page", params={"name": "khach-hang.md"}).json()
        assert trong_state()["content_state"] == "pending_review" and trong_state()["ma_ban"] == xem["ma_ban"]
        trang.write_text(goc + "\nThêm một nhóm khách mới.\n", encoding="utf-8")
        than = {"page_name": "khach-hang.md", "approver": "CEO"}
        cu = client.post("/api/v4/wiki/approve", json={**than, "ma_ban": xem["ma_ban"]})
        assert cu.status_code == 409 and "bản mới" in cu.json()["detail"]
        assert trong_state()["content_state"] == "pending_review" and trong_state()["ma_ban"] != xem["ma_ban"]
        moi = trong_state()["ma_ban"]
        assert client.post("/api/v4/wiki/approve", json={**than, "ma_ban": moi}).status_code == 200
        assert trong_state()["content_state"] == "approved"
