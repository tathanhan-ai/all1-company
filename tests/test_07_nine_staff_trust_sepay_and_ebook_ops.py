"""Test Suite 07: 9 Elite Staff, Dual Trust Ladder, Reverse Peer-Review, VietQR/SePay & Ebook Ops."""

from __future__ import annotations

import hashlib
import hmac
import json
import os
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office import phan_lan
from ai_office.bridges.sepay_bridge import (
    generate_vietqr_checkout_payload,
    verify_four_signal_checkout_health,
    verify_sepay_webhook_auth,
)
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import (
    NINE_ELITE_STAFF,
    OfficeOperationsEngine,
    run_three_team_acceptance_tests,
)
from ai_office.webapp.server import create_app


def test_nine_elite_staff_and_three_team_acceptance_tests() -> None:
    assert len(NINE_ELITE_STAFF) == 9
    res = run_three_team_acceptance_tests()
    assert res["ok"] is True, f"Team acceptance tests failed: {res}"
    assert all(res["tests"].values())


def test_dual_trust_ladder_spot_check_and_nighttime_auto_demotion(tmp_path: Path) -> None:
    os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
    store = OfficeMemoryStore(db_path=tmp_path / "trust.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store)

    # 1. Cannot jump to Lv.4 before 10 consecutive >=8/10 passes (without CEO override)
    premature = ops.promote_trust_level("content-studio-writer", target_level=4)
    assert premature["ok"] is False

    # 2. Simulate 10 consecutive tasks passing >= 8/10 peer review at Lv.3 -> unlocks Lv.4!
    ops.promote_trust_level("content-studio-writer", target_level=3, ceo_override=True)
    for i in range(1, 11):
        code = f"STREAK-{i}"
        ops.create_delegated_task(
            task_code=code,
            goal_title="Giữ nhịp video",
            title=f"Kịch bản số {i}",
            assignee_slug="content-studio-writer",
        )
        ops.submit_task_draft_and_self_check(
            task_code=code,
            draft_text="3 giây đầu gọi đúng nỗi đau quên việc của chủ shop và hướng dẫn 3 bước xử lý ngay.",
        )
        rev = ops.submit_peer_review(
            task_code=code,
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=1,
        )
        assert rev["passed"] is True and rev["total_score"] == 9

    promo_ok = ops.promote_trust_level("content-studio-writer", target_level=4)
    assert promo_ok["ok"] is True and promo_ok["new_level"] == 4

    # 3. At Lv.4, deterministic 1-in-5 (20%) spot-check sampling applies (khi chủ chọn duyệt từng phiếu)!
    phan_lan.dat_viec_noi_bo(store.conn, phan_lan.CHU)
    gates = [ops.evaluate_review_gate("content-studio-writer") for _ in range(5)]
    sampled_flags = [g["requires_ceo_approval"] for g in gates]
    assert sum(1 for x in sampled_flags if x) == 1  # Exactly 1 in 5 sampled!

    # 4. Promote to Lv.5 (with CEO override for test), then trigger 1 nighttime error -> instant drop to Lv.3!
    ops.promote_trust_level("content-studio-writer", target_level=5, ceo_override=True)
    assert ops.evaluate_review_gate("content-studio-writer")["requires_ceo_approval"] is False

    dem = ops.trigger_trust_incident(
        "content-studio-writer",
        incident_summary="Viết nhầm hạn ưu đãi trong ca đêm",
        root_cause_type="data_mismatch",
    )
    assert dem["demoted"] is True
    assert dem["old_level"] == 5 and dem["new_level"] == 3

    # 5. Red-Lane actions are hard-capped at Lv.3 forever!
    with pytest.raises(PermissionError, match="LUẬT THÉP LÀN ĐỎ"):
        ops.promote_trust_level("ads-growth-optimizer", target_level=4, action_type="spend_money", ceo_override=True)

    # 6. VERIFIED vs HYPOTHESIS memory confidence filter + Rule-of-3 SOUL promotion
    store.remember(
        title="Giả định giá gói VIP",
        content="Giả định bán gói VIP 19 triệu chưa chốt.",
        department="offer",
        confidence_tier="HYPOTHESIS",
    )
    verified_search = store.recall(query="gói VIP 19 triệu", verified_only=True)
    assert verified_search["count"] == 0
    assert verified_search["fallback_notice"] == "chưa đủ dữ liệu"

    for _ in range(3):
        c_res = store.learn_from_feedback(
            department="content",
            rule_summary="Mở đầu video bắt buộc gọi thẳng nỗi đau trong 3 giây đầu",
            pattern_key="hook-3s-pain",
        )
    assert c_res["status"] == "promoted_to_soul"
    assert c_res["promoted_to_soul"] is True
    assert (tmp_path / "departments" / "content" / "SOUL_EVOLVED_RULES.md").exists()
    assert (tmp_path / "ops" / "LESSONS_BOOK.md").exists()

    store.close()
    os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)


def test_delegation_laws_reverse_peer_review_escalation_and_silent_3h_scan(tmp_path: Path) -> None:
    os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
    store = OfficeMemoryStore(db_path=tmp_path / "ops.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store)

    # Specialist-to-specialist delegation MUST fail (2-layer law)
    with pytest.raises(PermissionError, match="VI PHẠM LUẬT 2 TẦNG"):
        ops.create_delegated_task(
            task_code="BAD-HOP",
            goal_title="Test",
            title="Tự giao ngang",
            assignee_slug="creative-media-producer",
            delegated_by="content-studio-writer",
        )

    # Circular delegation MUST fail
    with pytest.raises(PermissionError, match="VÒNG LẶP"):
        ops.create_delegated_task(
            task_code="BAD-LOOP",
            goal_title="Test",
            title="Giao vòng",
            assignee_slug="market-researcher",
            delegated_by="chief-of-staff",
            delegation_chain=["chief-of-staff", "market-researcher", "chief-of-staff"],
        )

    # 2 consecutive peer-review failures (< 8/10) escalate to CEO with BOTH drafts!
    ops.create_delegated_task(
        task_code="REV-2X",
        goal_title="Sales Page",
        title="Viết Sales Page 9 phần",
        assignee_slug="offer-sales-copywriter",
    )
    ops.submit_task_draft_and_self_check(task_code="REV-2X", draft_text="Bản nháp số 1 ngắn gọn rõ ràng.")
    r1 = ops.submit_peer_review(
        task_code="REV-2X", yeu_cau=1, du_kien=1, thuong_hieu=2, dung_duoc_ngay=1, trong_quyen_han=2
    )
    assert r1["passed"] is False and r1["escalated_to_ceo"] is False and len(r1["three_fixes"]) == 3

    ops.submit_task_draft_and_self_check(task_code="REV-2X", draft_text="Bản nháp số 2 đã chỉnh sửa thêm ý.")
    r2 = ops.submit_peer_review(
        task_code="REV-2X", yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=2, trong_quyen_han=2
    )
    assert r2["passed"] is False and r2["escalated_to_ceo"] is True
    assert r2["both_drafts"]["draft_previous"] == "Bản nháp số 1 ngắn gọn rõ ràng."
    assert r2["both_drafts"]["draft_latest"] == "Bản nháp số 2 đã chỉnh sửa thêm ý."

    # Clear blocked task and verify 3h scanner stays silent (`notify_ceo == False`) when healthy!
    store.conn.execute("UPDATE office_tasks SET status = 'done'")
    store.conn.commit()
    scan_clean = ops.scan_stuck_tasks_3h()
    assert scan_clean["notify_ceo"] is False and scan_clean["silent_mode_kept"] is True

    store.close()
    os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)


def test_sepay_idempotency_three_iron_finance_laws_faceless_qa_and_fastapi_v4(tmp_path: Path) -> None:
    os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
    os.environ["SEPAY_WEBHOOK_API_KEY"] = "secret-sepay-key-2026"
    app = create_app(office_root=tmp_path, db_path=tmp_path / "v4.db", seed_if_empty=True)
    client = TestClient(app)

    # 1. Before any paid order: ROI & AOV MUST obey Law 3 ("— chưa đủ dữ liệu"), even with pending orders & 100k views!
    ord1 = client.post(
        "/api/v4/orders/create",
        json={"order_code": "DH9001", "product_name": "Gói Ebook Thực Chiến", "amount_vnd": 490_000},
    ).json()
    assert ord1["ok"] is True and "img.vietqr.io" in ord1["qr_image_url"]

    ord_unpaid = client.post(
        "/api/v4/orders/create",
        json={"order_code": "DH9002", "product_name": "Đơn Chờ Chuyển Khoản", "amount_vnd": 9_900_000},
    ).json()
    assert ord_unpaid["payment_status"] == "pending"

    fin_before = app.state.ops.compute_finance_and_bot_roi(ignored_views_count=250_000, ignored_likes_count=12_000)
    assert fin_before["net_revenue_vnd"] == 0
    assert fin_before["monthly_roi_pct"] == "— chưa đủ dữ liệu"

    # 2. SePay webhook rejects bad key, accepts valid key + HMAC, and handles duplicate retry idempotently!
    webhook_body = json.dumps(
        {"id": "SEPAY-TX-7788", "content": "Chuyen khoan mua hang DH9001 cam on", "transferAmount": 490_000}
    ).encode("utf-8")

    unauth = client.post("/api/v4/webhooks/sepay", content=webhook_body)
    assert unauth.status_code == 401

    sig = hmac.new(b"secret-sepay-key-2026", webhook_body, hashlib.sha256).hexdigest()
    w1 = client.post(
        "/api/v4/webhooks/sepay",
        content=webhook_body,
        headers={"X-Sepay-Signature": sig, "Content-Type": "application/json"},
    ).json()
    assert w1["ok"] is True and w1["idempotent_replay"] is False

    # Replay exact same bank transaction at 3:00 AM -> idempotent, NOT double counted!
    w2 = client.post(
        "/api/v4/webhooks/sepay",
        content=webhook_body,
        headers={"Authorization": "Apikey secret-sepay-key-2026", "Content-Type": "application/json"},
    ).json()
    assert w2["ok"] is True and w2["idempotent_replay"] is True

    fin_after = app.state.ops.compute_finance_and_bot_roi()
    assert fin_after["verified_paid_orders"] == 1
    assert fin_after["net_revenue_vnd"] == 490_000  # DH9002 unpaid 9.9M strictly excluded!

    # 3. Quick commands, Faceless 1080x1920 QA & 4-signal checkout check
    q_res = client.post("/api/v4/commands/quick", json={"command_text": "Báo cáo nhanh"}).json()
    assert q_res["ok"] is True and len(q_res["lines_3"]) == 3

    face_ok = OfficeOperationsEngine.verify_faceless_video_spec(
        hook_text_at_0s="3 lý do đội AI của bạn hay quên việc",
        duration_sec=52.0,
        subtitle_chunks=["3 lý do chính", "khiến bot hay quên", "và cách khắc phục ngay"],
        subtitle_right_margin_px=150,
        subtitle_bottom_margin_px=290,
    )
    assert face_ok["ok"] is True and face_ok["passed_count"] == 7

    ab = OfficeOperationsEngine.run_ab_skill_shadow_eval(
        candidate_a_output="Trong bối cảnh hiện nay — giải pháp toàn diện cam kết 100% khỏi bệnh.",
        candidate_b_output="Giảm 40% thời gian duyệt bài mỗi tối nhờ quy trình chấm chéo 3 lớp rõ ràng.",
    )
    assert ab["promote_new_skill"] is True

    chk4 = verify_four_signal_checkout_health(
        checkout_http_200=True,
        qr_amount_matches_price=True,
        delivery_email_dispatched=True,
        download_link_accessible=True,
        order_recorded_in_sqlite=True,
    )
    assert chk4["ok"] is True

    app.state.store.close()
    os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)
    os.environ.pop("SEPAY_WEBHOOK_API_KEY", None)


def test_statement_reconciliation_csv_and_conversational_accountant(tmp_path: Path) -> None:
    os.environ["AI_OFFICE_DISABLE_HTTP_PUSH"] = "1"
    os.environ["SEPAY_WEBHOOK_API_KEY"] = "secret-sepay-key-2026"
    try:
        app = create_app(
            office_root=tmp_path,
            db_path=tmp_path / "v4_reconcile.db",
            seed_if_empty=False,
        )
        client = TestClient(app)

        # 1. Create VietQR order without explicit order_code (auto-generated DH...) + record mistyped 5.1M cost
        created_ord = client.post(
            "/api/v4/orders/create",
            json={
                "customer_name": "Anh Minh Đà Nẵng",
                "product_name": "Gói Khởi Động",
                "amount_vnd": 4_900_000,
            },
        ).json()
        assert created_ord["ok"] is True
        order_code = created_ord["order_code"]
        assert order_code.startswith("DH")

        client.post(
            "/api/v4/finance/cost",
            json={
                "title": "Chi quảng cáo tin nhắn T12",
                "cost_group": "Quảng cáo",
                "amount_vnd": 5_100_000,
                "agent_slug": "so-lieu",
            },
        )

        # 2. Unmatched SePay transfer (missing DH code) is NEVER lost — stored as `unmatched` in bank_statement_lines
        unmatched_wh = json.dumps(
            {
                "id": "SEPAY-UNMATCHED-01",
                "content": "Anh Minh chuyen tien coc dot 1",
                "transferAmount": 2_000_000,
            }
        ).encode("utf-8")
        wh_res = client.post(
            "/api/v4/webhooks/sepay",
            content=unmatched_wh,
            headers={
                "Authorization": "Apikey secret-sepay-key-2026",
                "Content-Type": "application/json",
            },
        ).json()
        assert wh_res["ok"] is False
        assert wh_res["reconcile_status"] == "unmatched"

        # 3. Conversational Accountant: fix mistyped 5.100.000đ -> 510k via preview proposal + apply
        chat_fix = client.post(
            "/api/v4/finance/accountant/chat",
            json={
                "message_text": "Sửa khoản chi COST-1 từ 5.100.000đ xuống 510k do nhập dư số 0",
                "sender_role": "owner",
            },
        ).json()
        assert chat_fix["ok"] is True
        assert chat_fix["proposal"]["action_type"] == "update_amount"
        assert chat_fix["proposal"]["new_amount_vnd"] == 510_000

        applied_fix = client.post(
            "/api/v4/finance/adjustments/apply",
            json={
                "decision": "apply",
                "proposal_message_id": chat_fix["reply_message_id"],
                "actor_name": "Chủ doanh nghiệp",
            },
        ).json()
        assert applied_fix["ok"] is True
        assert applied_fix["ledger"]["summary"]["total_cost_vnd"] == 510_000

        # 4. Match unmatched 2M deposit to order via chat -> `partial_deposit` (2M / 4.9M)
        chat_match = client.post(
            "/api/v4/finance/accountant/chat",
            json={
                "message_text": f"Khớp sao kê STMT-1 vào đơn {order_code} là tiền cọc đợt 1",
                "sender_role": "accountant_human",
                "sender_name": "Kế toán Lan",
            },
        ).json()
        assert chat_match["proposal"]["action_type"] == "match_order"
        client.post(
            "/api/v4/finance/adjustments/apply",
            json={
                "decision": "apply",
                "proposal_message_id": chat_match["reply_message_id"],
                "actor_name": "Kế toán Lan",
            },
        )

        # 5. Import CSV with remaining 2.9M balance -> auto-completes order to `paid_verified` (4.9M)!
        csv_payload = (
            "Ngày GD,Mã GD,Tiền vào,Tiền ra,Nội dung\n"
            f"2026-12-03,VCB-9902,2.900.000,0,Thanh toan not don {order_code}\n"
        )
        imp = client.post(
            "/api/v4/finance/statement/import-csv",
            json={"csv_text": csv_payload, "bank_code": "VCB"},
        ).json()
        assert imp["ok"] is True and imp["matched"] == 1

        final_ledger = client.get("/api/v4/finance/ledger").json()
        assert final_ledger["summary"]["net_revenue_vnd"] == 4_900_000
        assert final_ledger["summary"]["total_cost_vnd"] == 510_000
        assert final_ledger["summary"]["net_profit_vnd"] == 4_390_000
        assert len(final_ledger["adjustments"]) == 2

        # 6. Export Excel-safe UTF-8-BOM CSV
        csv_resp = client.get("/api/v4/finance/statement/export.csv")
        assert csv_resp.status_code == 200
        assert csv_resp.content.startswith(b"\xef\xbb\xbf")
        assert order_code in csv_resp.content.decode("utf-8-sig")

        app.state.store.close()
    finally:
        os.environ.pop("AI_OFFICE_DISABLE_HTTP_PUSH", None)
        os.environ.pop("SEPAY_WEBHOOK_API_KEY", None)
