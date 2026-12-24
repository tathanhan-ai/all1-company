"""Test Suite 10: Governance Hardening v5 (Peer-Review Veto, 3-Tier Delegation, awaiting_ops, 8 Red Lanes, Migration)."""

from __future__ import annotations

import unicodedata
from pathlib import Path

import pytest

from ai_office.bridges.decision_writer import list_decisions
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import RED_LANE_HARD_CAPPED_ACTIONS, OfficeOperationsEngine


@pytest.fixture(autouse=True)
def _disable_http_push(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")


def test_peer_review_hard_veto_on_zero_facts_or_authority(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # 1. Total = 8/10, but du_kien == 0 -> HARD VETO (must fail)
        t_facts = ops.create_delegated_task(
            title="Viết bài bán hàng không có nguồn",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="bai-dang-mang-xa-hoi",
        )
        res_facts = ops.submit_peer_review(
            task_code=t_facts["task_code"],
            yeu_cau=2,
            du_kien=0,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        assert res_facts["total_score"] == 8
        assert res_facts["passed"] is False
        assert res_facts["status"] == "needs_revision"
        assert len(res_facts["veto_reasons"]) == 1
        assert any("du_kien" in r for r in res_facts["veto_reasons"])
        assert (
            store.conn.execute(
                "SELECT status FROM office_tasks WHERE task_code = ?", (t_facts["task_code"],)
            ).fetchone()["status"]
            == "needs_revision"
        )

        # 2. Total = 8/10, but trong_quyen_han == 0 -> HARD VETO (must fail)
        t_auth = ops.create_delegated_task(
            title="Tự ý hứa giảm giá vượt quyền",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="bai-dang-mang-xa-hoi",
        )
        res_auth = ops.submit_peer_review(
            task_code=t_auth["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=0,
        )
        assert res_auth["total_score"] == 8
        assert res_auth["passed"] is False
        assert res_auth["status"] == "needs_revision"
        assert len(res_auth["veto_reasons"]) == 1
        assert any("trong_quyen_han" in r for r in res_auth["veto_reasons"])
        assert (
            store.conn.execute(
                "SELECT status FROM office_tasks WHERE task_code = ?", (t_auth["task_code"],)
            ).fetchone()["status"]
            == "needs_revision"
        )

        # 3. Total = 8/10 with all criteria >= 1 -> PASSES with empty veto_reasons
        t_pass = ops.create_delegated_task(
            title="Bài viết đủ dẫn chứng VERIFIED",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="bai-dang-mang-xa-hoi",
            requires_ceo_approval=False,
        )
        res_pass = ops.submit_peer_review(
            task_code=t_pass["task_code"],
            yeu_cau=2,
            du_kien=1,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=1,
        )
        assert res_pass["total_score"] == 8
        assert res_pass["passed"] is True
        assert res_pass["veto_reasons"] == []
        assert res_pass["status"] == "done"
    finally:
        store.close()


def test_three_tier_delegation_in_modular_v5_and_disabled_role_guard(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # 1. CEO -> dept head (`leader`) with ticket_type="phong" -> reviewer auto = "ceo"
        phong = ops.create_delegated_task(
            title="Kế hoạch nội dung tuần 1",
            assignee_slug="leader",
            delegated_by="ceo",
            ticket_type="phong",
        )
        assert phong["ok"] is True
        assert phong["assignee_slug"] == "leader"
        assert phong["reviewer_slug"] == "ceo"
        assert phong["ticket_type"] == "phong"
        assert phong["delegation_depth"] == 1

        # 2. Dept head (`leader`) -> same-department member (`nghien-cuu`) with ticket_type="con" -> reviewer auto = "leader"
        con = ops.create_delegated_task(
            title="Quét 3 nỗi đau nguyên văn",
            assignee_slug="nghien-cuu",
            delegated_by="leader",
            ticket_type="con",
            parent_task_code=phong["task_code"],
            skill_name="quet-noi-dau",
        )
        assert con["ok"] is True
        assert con["assignee_slug"] == "nghien-cuu"
        assert con["reviewer_slug"] == "leader"
        assert con["ticket_type"] == "con"
        assert con["parent_task_code"] == phong["task_code"]
        assert con["delegation_depth"] == 2

        # 3. Dept head (`leader`) -> another department (`media`) -> MUST raise PermissionError
        with pytest.raises(PermissionError):
            ops.create_delegated_task(
                title="Giao chéo phòng sang Media",
                assignee_slug="media",
                delegated_by="leader",
                ticket_type="con",
                parent_task_code=phong["task_code"],
            )

        # 4. Dept head (`leader`) creating non-'con' ticket or 'con' without parent -> MUST raise PermissionError
        with pytest.raises(PermissionError):
            ops.create_delegated_task(
                title="Trưởng phòng tạo phiếu lẻ sai luật",
                assignee_slug="nghien-cuu",
                delegated_by="leader",
                ticket_type="le",
            )
        with pytest.raises(PermissionError):
            ops.create_delegated_task(
                title="Phiếu con thiếu mã phiếu cha",
                assignee_slug="nghien-cuu",
                delegated_by="leader",
                ticket_type="con",
            )

        # 5. Non-head member (`nghien-cuu`) -> another member (`content`) -> MUST raise PermissionError
        with pytest.raises(PermissionError):
            ops.create_delegated_task(
                title="Thành viên tự giao ngang",
                assignee_slug="content",
                delegated_by="nghien-cuu",
                ticket_type="le",
            )

        # 6. CEO -> disabled module role (`facebook-ads`) -> fail-fast ValueError naming activation command
        with pytest.raises(ValueError, match=r"them-nhan-su|enable-role") as exc_info:
            ops.create_delegated_task(
                title="Chạy quảng cáo chuyển đổi",
                assignee_slug="facebook-ads",
                delegated_by="ceo",
                ticket_type="le",
            )
        assert "facebook-ads" in str(exc_info.value)
        assert "enable-role" in str(exc_info.value) and "/them-nhan-su" in str(exc_info.value)

        # 6b. Disabled delegator (`tech`) -> fail-fast ValueError naming activation command
        with pytest.raises(ValueError, match=r"them-nhan-su|enable-role"):
            ops.create_delegated_task(
                title="Trưởng phòng đang tắt giao việc",
                assignee_slug="content",
                delegated_by="tech",
                ticket_type="con",
                parent_task_code=phong["task_code"],
            )

        # 7. Dynamic reviewer check for non-leader dept head (`media`) -> reviewed by `leader`
        media_phong = ops.create_delegated_task(
            title="Gói ảnh tuần",
            assignee_slug="media",
            delegated_by="ceo",
            ticket_type="phong",
        )
        assert media_phong["reviewer_slug"] == "leader"
    finally:
        store.close()


def test_awaiting_ops_handoff_before_done_and_unlock(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # External publish task with CEO approval + ops handoff, plus dependent downstream task t2
        t1 = ops.create_delegated_task(
            title="Đăng video lên TikTok & Reels",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
            requires_ops_handoff=True,
            handoff_note="Giữ nguyên CTA, đăng khung 19:30",
        )
        t2 = ops.create_delegated_task(
            title="Tổng hợp báo cáo chỉ số kênh sau 24h",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            depends_on_code=t1["task_code"],
        )
        assert t2["status"] == "not_started"

        # Peer review passes -> awaiting_ceo (not done, t2 still not_started)
        rev = ops.submit_peer_review(
            task_code=t1["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        assert rev["passed"] is True
        assert rev["status"] == "awaiting_ceo"

        # Cannot complete ops handoff before CEO approval moves it to awaiting_ops
        with pytest.raises(ValueError):
            ops.complete_ops_handoff(t1["task_code"], evidence_url="https://tiktok.com/@brand/video/early")

        # CEO approves -> moves to awaiting_ops; t2 MUST remain not_started (NOT unlocked yet)
        mid = ops.apply_ceo_approval_to_task(
            t1["task_code"],
            verdict="DUYỆT",
            actor_name="CEO Minh",
            note="Ổn, cho vận hành đăng",
        )
        assert mid["ok"] is True
        assert mid["status"] == "awaiting_ops"
        assert mid["unlocked_next_tasks"] == 0
        assert mid["actor_name"] == "CEO Minh"

        t2_mid = store.conn.execute(
            "SELECT status FROM office_tasks WHERE task_code = ?", (t2["task_code"],)
        ).fetchone()
        assert t2_mid["status"] == "not_started"

        # TASKS_BOARD.md and DECISIONS.md must be NFC normalized and display CHỜ VẬN HÀNH cleanly
        board_text = (tmp_path / "ops" / "TASKS_BOARD.md").read_text(encoding="utf-8")
        assert board_text == unicodedata.normalize("NFC", board_text)
        assert "CHỜ VẬN HÀNH" in board_text
        decisions_text = (tmp_path / "ops" / "DECISIONS.md").read_text(encoding="utf-8")
        assert decisions_text == unicodedata.normalize("NFC", decisions_text)

        # Empty evidence_url rejected
        with pytest.raises(ValueError):
            ops.complete_ops_handoff(t1["task_code"], evidence_url="   ")

        # Complete ops handoff -> status='done', ops_evidence_url saved, t2 unlocked!
        done = ops.complete_ops_handoff(
            t1["task_code"],
            evidence_url="https://tiktok.com/@brand/video/123",
            operator_note="Đã đăng thành công lúc 19:30",
        )
        assert done["ok"] is True
        assert done["status"] == "done"
        assert done["ops_evidence_url"] == "https://tiktok.com/@brand/video/123"
        assert done["unlocked_next_tasks"] == 1

        t2_after = store.conn.execute(
            "SELECT status FROM office_tasks WHERE task_code = ?", (t2["task_code"],)
        ).fetchone()
        assert t2_after["status"] == "in_progress"

        # Non-CEO-approval task with requires_ops_handoff=True -> peer review goes straight to awaiting_ops
        # and still increments trust streak because quality gate passed
        streak_before = int(
            store.conn.execute(
                "SELECT consecutive_pass_streak FROM trust_ladder WHERE agent_slug = 'social'"
            ).fetchone()["consecutive_pass_streak"]
        )
        t_auto_ops = ops.create_delegated_task(
            title="Đăng bài lịch định kỳ không qua CEO",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=False,
            requires_ops_handoff=True,
        )
        rev_auto_ops = ops.submit_peer_review(
            task_code=t_auto_ops["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        assert rev_auto_ops["passed"] is True
        assert rev_auto_ops["status"] == "awaiting_ops"
        streak_after = int(
            store.conn.execute(
                "SELECT consecutive_pass_streak FROM trust_ladder WHERE agent_slug = 'social'"
            ).fetchone()["consecutive_pass_streak"]
        )
        assert streak_after == streak_before + 1

        # Internal task (requires_ops_handoff=False): apply_ceo_approval_to_task goes straight to 'done' + unlocks dependent
        t_int = ops.create_delegated_task(
            title="Chốt kịch bản nội bộ",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
            requires_ops_handoff=False,
        )
        t_int_dep = ops.create_delegated_task(
            title="Thiết kế khung hình theo kịch bản",
            assignee_slug="media",
            delegated_by="ceo",
            ticket_type="le",
            depends_on_code=t_int["task_code"],
        )
        ops.submit_peer_review(
            task_code=t_int["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        int_done = ops.apply_ceo_approval_to_task(t_int["task_code"], verdict="APPROVED")
        assert int_done["status"] == "done"
        assert int_done["unlocked_next_tasks"] == 0  # phiếu sau đã mở từ lúc phiếu trước đạt chấm chéo (docs/36 A6)
        dep_row = store.conn.execute(
            "SELECT status FROM office_tasks WHERE task_code = ?", (t_int_dep["task_code"],)
        ).fetchone()
        assert dep_row["status"] == "in_progress"

        # CEO verdict SỬA and BÁC BỎ branches
        t_rev = ops.create_delegated_task(
            title="Phiếu cần sửa", assignee_slug="content", delegated_by="ceo", ticket_type="le"
        )
        rev_verdict = ops.apply_ceo_approval_to_task(t_rev["task_code"], verdict="SỬA", note="Đổi hook")
        assert rev_verdict["status"] == "needs_revision"
        cancel_verdict = ops.apply_ceo_approval_to_task(t_rev["task_code"], verdict="BÁC BỎ", note="Hủy hướng này")
        assert cancel_verdict["status"] == "cancelled"

        # Unknown task_code raises KeyError
        with pytest.raises(KeyError):
            ops.apply_ceo_approval_to_task("MISSING-999", verdict="DUYỆT")
        with pytest.raises(KeyError):
            ops.complete_ops_handoff("MISSING-999", evidence_url="https://example.com/1")
    finally:
        store.close()


def test_eight_red_lane_actions_hard_capped_at_lv3(tmp_path: Path) -> None:
    expected_red_lanes = {
        "spend_money",
        "change_ads_budget",
        "refund_or_discount",
        "delete_data_or_change_bank",
        "unapproved_customer_promise",
        "publish_live_production",
        "modify_rules_agents_skills",
        "use_real_person_likeness_or_quote",
    }
    assert len(RED_LANE_HARD_CAPPED_ACTIONS) == 8
    assert expected_red_lanes == set(RED_LANE_HARD_CAPPED_ACTIONS)

    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        # Promote content to Lv.5 for standard work to prove Red-Lane hard cap still overrides Lv.5!
        ops.promote_trust_level("content", target_level=5, ceo_override=True)

        for action in sorted(expected_red_lanes):
            gate = ops.evaluate_review_gate("content", action_type=action)
            assert gate["requires_ceo_approval"] is True
            assert gate["effective_level"] == 3

            with pytest.raises(PermissionError, match="LUẬT THÉP LÀN ĐỎ"):
                ops.promote_trust_level("content", target_level=4, action_type=action, ceo_override=True)
            with pytest.raises(PermissionError, match="LUẬT THÉP LÀN ĐỎ"):
                ops.promote_trust_level("content", target_level=5, action_type=action, ceo_override=True)

            t_red = ops.create_delegated_task(
                title=f"Đề xuất Làn Đỏ {action}",
                assignee_slug="content",
                delegated_by="ceo",
                ticket_type="le",
                action_type=action,
                requires_ceo_approval=False,
            )
            assert t_red["requires_ceo_approval"] is True
    finally:
        store.close()


def test_six_line_goal_core_6_preset_and_disabled_module_fail_fast(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # 1. `growth_video_chain` requires `ads-growth-optimizer` (`facebook-ads`), disabled on fresh 6-core workspace
        # Must fail fast BEFORE creating any orphaned tasks!
        with pytest.raises(ValueError, match=r"/them-nhan-su") as exc_info:
            ops.submit_six_line_goal(
                muc_tieu="Ra 3 video hút khách tuần này",
                han="Thứ 6 tuần này",
                ngan_sach_vnd=1_000_000,
                rang_buoc="Không bịa số liệu",
                xong_khi="Có đủ video và đề xuất chạy ads",
                can_toi_duyet="Duyệt trước khi đăng và trước khi chạy ads",
                preset_type="growth_video_chain",
            )
        assert "facebook-ads" in str(exc_info.value)
        remaining_count = int(store.conn.execute("SELECT COUNT(*) FROM office_tasks").fetchone()[0])
        assert remaining_count == 0

        # 2. `core_6_video_chain` succeeds cleanly on fresh 6-core workspace
        res = ops.submit_six_line_goal(
            muc_tieu="Sản xuất chuỗi video hữu cơ tuần này",
            han="Thứ 6 18:00",
            ngan_sach_vnd=0,
            rang_buoc="Chỉ dùng số liệu VERIFIED",
            xong_khi="Đạt >= 8/10 và đăng đủ 4 kênh",
            can_toi_duyet="Duyệt bài đăng cuối trước khi xuất bản",
            preset_type="core_6_video_chain",
        )
        assert res["ok"] is True
        tasks = res["tasks_created"]
        assert [t["assignee_slug"] for t in tasks] == ["nghien-cuu", "content", "media", "social"]
        social_task = tasks[-1]
        assert social_task["requires_ceo_approval"] is True
        assert social_task["requires_ops_handoff"] is True
        assert len(res["one_round_meeting"]) == 4
    finally:
        store.close()


def test_v41_db_migrates_idempotently_to_v5(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        # Simulate a pre-existing v4.1 office_tasks table missing all 7 v5 columns, with 1 pre-existing row
        store.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS office_tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_code TEXT NOT NULL UNIQUE,
                goal_title TEXT NOT NULL,
                title TEXT NOT NULL,
                assignee_slug TEXT NOT NULL,
                reviewer_slug TEXT NOT NULL,
                delegated_by TEXT NOT NULL DEFAULT 'chief-of-staff',
                delegation_depth INTEGER NOT NULL DEFAULT 1,
                depends_on_code TEXT,
                status TEXT NOT NULL DEFAULT 'not_started',
                requires_ceo_approval INTEGER NOT NULL DEFAULT 0,
                action_type TEXT NOT NULL DEFAULT 'standard_work',
                deadline_str TEXT,
                budget_vnd INTEGER NOT NULL DEFAULT 0,
                constraints_text TEXT,
                done_criteria TEXT,
                draft_output TEXT,
                previous_draft_output TEXT,
                self_check_passed INTEGER NOT NULL DEFAULT 0,
                review_score INTEGER,
                review_round INTEGER NOT NULL DEFAULT 0,
                review_fixes_json TEXT,
                blocked_reason TEXT,
                waiting_on TEXT,
                evidence_ref TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        store.conn.execute(
            """
            INSERT INTO office_tasks (
                task_code, goal_title, title, assignee_slug, reviewer_slug,
                status, requires_ceo_approval, created_at, updated_at
            ) VALUES (
                'LEGACY-001', 'Mục tiêu v4.1', 'Kịch bản cũ', 'content-studio-writer',
                'offer-sales-copywriter', 'in_progress', 1, '2026-11-01T00:00:00Z', '2026-11-01T00:00:00Z'
            )
            """
        )
        store.conn.commit()

        # First instantiation migrates all 7 v5 columns without losing pre-existing row
        ops1 = OfficeOperationsEngine(store, roster_preset="legacy_9_elite")
        cols = {r[1] for r in store.conn.execute("PRAGMA table_info(office_tasks)").fetchall()}
        expected_v5_cols = {
            "ticket_type",
            "parent_task_code",
            "skill_name",
            "requires_ops_handoff",
            "handoff_note",
            "campaign_shared_brief_path",
            "ops_evidence_url",
        }
        assert expected_v5_cols.issubset(cols)

        preserved = store.conn.execute(
            "SELECT * FROM office_tasks WHERE task_code = 'LEGACY-001'"
        ).fetchone()
        assert preserved is not None
        assert preserved["title"] == "Kịch bản cũ"
        assert preserved["assignee_slug"] == "content-studio-writer"
        assert preserved["ticket_type"] == "le"
        assert preserved["parent_task_code"] is None
        assert preserved["skill_name"] is None
        assert preserved["requires_ops_handoff"] == 0
        assert preserved["handoff_note"] == ""
        assert preserved["campaign_shared_brief_path"] is None
        assert preserved["ops_evidence_url"] is None

        # Second instantiation is completely idempotent
        ops2 = OfficeOperationsEngine(store, roster_preset="legacy_9_elite")
        assert len(ops2.list_tasks()) == 1
        assert ops1.list_tasks()[0]["task_code"] == "LEGACY-001"
    finally:
        store.close()


def test_single_person_department_allows_phong_delegation(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # Enable single non-head module role `facebook-ads` WITHOUT `so-lieu`
        ops.enable_role("facebook-ads")
        fb_row = next(r for r in ops.get_roster(active_only=True) if r["slug"] == "facebook-ads")
        assert fb_row["is_department_head"] is False

        # Single-person department -> CEO can delegate ticket_type="phong" directly to `facebook-ads`
        fb_phong = ops.create_delegated_task(
            title="Kế hoạch chạy ads tháng 12",
            assignee_slug="facebook-ads",
            delegated_by="ceo",
            ticket_type="phong",
        )
        assert fb_phong["ok"] is True
        assert fb_phong["ticket_type"] == "phong"
        assert fb_phong["assignee_slug"] == "facebook-ads"

        # Non-head in a multi-person department (`content` in Nội dung) is still rejected for `phong`
        with pytest.raises(PermissionError, match="trưởng phòng"):
            ops.create_delegated_task(
                title="Giao sai phiếu phòng cho nhân viên nội dung",
                assignee_slug="content",
                delegated_by="ceo",
                ticket_type="phong",
            )

        # Once `so-lieu` is also enabled in the same department, `facebook-ads` is no longer single-person
        ops.enable_role("so-lieu")
        with pytest.raises(PermissionError, match="trưởng phòng"):
            ops.create_delegated_task(
                title="Phòng có trưởng phòng rồi không giao phong cho facebook-ads",
                assignee_slug="facebook-ads",
                delegated_by="ceo",
                ticket_type="phong",
            )
    finally:
        store.close()


def test_duplicate_ceo_approve_after_ops_handoff_is_idempotent(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        t = ops.create_delegated_task(
            title="Xuất bản bài viết trang chủ",
            assignee_slug="social",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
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
        first = ops.apply_ceo_approval_to_task(t["task_code"], verdict="DUYỆT", note="Duyệt đăng")
        assert first["status"] == "awaiting_ops"

        completed = ops.complete_ops_handoff(
            t["task_code"],
            evidence_url="https://tiktok.com/@brand/video/999",
        )
        assert completed["status"] == "done"

        done_before = int(
            store.conn.execute(
                "SELECT total_done_tasks FROM trust_ladder WHERE agent_slug = 'social'"
            ).fetchone()["total_done_tasks"]
        )

        # Duplicate CEO DUYỆT must remain 'done' (NOT regress to awaiting_ops) and NOT increment total_done_tasks
        dup = ops.apply_ceo_approval_to_task(t["task_code"], verdict="DUYỆT", note="Duyệt lại lần 2")
        assert dup["ok"] is True
        assert dup["status"] == "done"
        assert dup["unlocked_next_tasks"] == 0

        db_status = store.conn.execute(
            "SELECT status FROM office_tasks WHERE task_code = ?", (t["task_code"],)
        ).fetchone()["status"]
        assert db_status == "done"

        done_after = int(
            store.conn.execute(
                "SELECT total_done_tasks FROM trust_ladder WHERE agent_slug = 'social'"
            ).fetchone()["total_done_tasks"]
        )
        assert done_after == done_before
    finally:
        store.close()


def test_ceo_sua_then_round2_pass_preserves_decisions_history(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        t = ops.create_delegated_task(
            title="Kịch bản video chuyển đổi",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            requires_ceo_approval=True,
            requires_ops_handoff=False,
        )
        task_code = t["task_code"]

        # Round 1 passes peer review -> awaiting_ceo
        r1 = ops.submit_peer_review(
            task_code=task_code,
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=1,
            trong_quyen_han=1,
        )
        assert r1["status"] == "awaiting_ceo"
        assert r1["decision_id"] == f"DEC-{task_code}"

        # CEO requests revision (SỬA)
        rev = ops.apply_ceo_approval_to_task(task_code, verdict="SỬA", note="Đổi hook 3 giây đầu")
        assert rev["status"] == "needs_revision"

        # Round 2 passes peer review -> new round-scoped decision_id
        r2 = ops.submit_peer_review(
            task_code=task_code,
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        assert r2["status"] == "awaiting_ceo"
        assert r2["review_round"] == 2
        assert r2["decision_id"] == f"DEC-{task_code}-R2"

        # CEO approves Round 2
        approved = ops.apply_ceo_approval_to_task(task_code, verdict="DUYỆT", note="Hook mới đạt chuẩn")
        assert approved["status"] == "done"

        decisions_path = tmp_path / "ops" / "DECISIONS.md"
        decisions_text = decisions_path.read_text(encoding="utf-8")
        assert decisions_text == unicodedata.normalize("NFC", decisions_text)

        rows = list_decisions(decisions_path)
        assert len(rows) == 2
        assert rows[0]["decision_id"] == f"DEC-{task_code}"
        assert rows[0]["state"] == "changes_requested"
        assert "YÊU CẦU SỬA" in rows[0]["ceo_decision"]

        assert rows[1]["decision_id"] == f"DEC-{task_code}-R2"
        assert rows[1]["state"] == "approved"
        assert "DUYỆT" in rows[1]["ceo_decision"]
    finally:
        store.close()


def test_per_skill_incident_only_demotes_failing_skill(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # Initially content skills start at Lv.1 in skill_trust_levels
        roster_before = {r["agent_slug"]: r for r in ops.get_trust_roster()}
        assert roster_before["content"]["skills_in_training_count"] >= 2

        # Premature Lv.4 skill promotion without ceo_override returns ok=False cleanly
        premature = ops.promote_trust_level("content", target_level=4, skill_name="tai-che-noi-dung")
        assert premature["ok"] is False

        # Promote two distinct skills of `content` to Lv.4
        p1 = ops.promote_trust_level(
            "content", target_level=4, skill_name="bai-dang-mang-xa-hoi", ceo_override=True
        )
        p2 = ops.promote_trust_level(
            "content", target_level=4, skill_name="kich-ban-video-ngan", ceo_override=True
        )
        assert p1["ok"] is True and p1["new_level"] == 4
        assert p2["ok"] is True and p2["new_level"] == 4

        # Peer-review round 2 failure on a skill demotes ONLY that skill (not sibling Lv.4 skill)
        p3 = ops.promote_trust_level(
            "content", target_level=4, skill_name="ngan-hang-hook", ceo_override=True
        )
        assert p3["ok"] is True
        t_r2 = ops.create_delegated_task(
            title="Hook trượt 2 vòng",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="ngan-hang-hook",
            requires_ceo_approval=False,
        )
        ops.submit_peer_review(
            task_code=t_r2["task_code"], yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=2, trong_quyen_han=2
        )
        r2_fail = ops.submit_peer_review(
            task_code=t_r2["task_code"], yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=2, trong_quyen_han=2
        )
        assert r2_fail["escalated_to_ceo"] is True
        assert ops.evaluate_review_gate("content", skill_name="ngan-hang-hook")["trust_level"] == 3
        assert ops.evaluate_review_gate("content", skill_name="kich-ban-video-ngan")["trust_level"] == 4

        # Red-Lane hard cap still blocks per-skill promotion above Lv.3
        with pytest.raises(PermissionError, match="LUẬT THÉP LÀN ĐỎ"):
            ops.promote_trust_level(
                "content",
                target_level=4,
                action_type="publish_live_production",
                skill_name="bai-dang-mang-xa-hoi",
                ceo_override=True,
            )

        # Fire per-skill incident on ONLY `bai-dang-mang-xa-hoi`
        inc = ops.trigger_trust_incident(
            "content",
            incident_summary="Sai chính sách bài đăng mạng xã hội",
            root_cause_type="skill_gap",
            proposed_fix="Bổ sung bước kiểm tra nguồn trước khi đăng",
            skill_name="bai-dang-mang-xa-hoi",
        )
        assert inc["ok"] is True
        assert inc["demoted"] is True
        assert inc["old_level"] == 4 and inc["new_level"] == 3

        # Failing skill drops to Lv.3 while sibling skill remains Lv.4
        g_fail = ops.evaluate_review_gate("content", skill_name="bai-dang-mang-xa-hoi")
        g_keep = ops.evaluate_review_gate("content", skill_name="kich-ban-video-ngan")
        assert g_fail["trust_level"] == 3 and g_fail["effective_level"] == 3
        assert g_fail["requires_ceo_approval"] is True
        assert g_keep["trust_level"] == 4 and g_keep["effective_level"] == 4

        # Role summary trust_ladder keeps max active skill level (Lv.4)
        roster_mid = {r["agent_slug"]: r for r in ops.get_trust_roster()}
        assert int(roster_mid["content"]["trust_level"]) == 4

        skills_map = {s["skill_name"]: s for s in ops.get_skill_trust_levels("content")}
        assert skills_map["bai-dang-mang-xa-hoi"]["trust_level"] == 3
        assert skills_map["bai-dang-mang-xa-hoi"]["total_demotions"] == 1
        assert skills_map["kich-ban-video-ngan"]["trust_level"] == 4
        assert skills_map["kich-ban-video-ngan"]["total_demotions"] == 0

        # Role-wide incident (skill_name=None) demotes all remaining Lv.4-5 skills to Lv.3
        inc_all = ops.trigger_trust_incident(
            "content",
            incident_summary="Sự cố toàn vai cần hạ về Lv.3",
        )
        assert inc_all["demoted"] is True and inc_all["new_level"] == 3
        assert ops.evaluate_review_gate("content", skill_name="kich-ban-video-ngan")["trust_level"] == 3

        trust_md = (tmp_path / "ops" / "TRUST_LADDER.md").read_text(encoding="utf-8")
        assert trust_md == unicodedata.normalize("NFC", trust_md)
    finally:
        store.close()


def test_onboarding_10_steps_persist_and_sync_nfc_markdown(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        steps = ops.get_onboarding_progress()
        assert len(steps) == 10
        assert [s["step_number"] for s in steps] == list(range(1, 11))
        assert all(s["status"] == "pending" for s in steps)
        assert all(s["owner_role"] == "ceo" for s in steps)
        assert steps[0]["title"] == "Khảo sát & Phỏng vấn chủ doanh nghiệp"
        assert steps[9]["title"] == "Học từ lỗi qua vòng đời skill"

        # Invalid status or step_number must fail fast with ValueError
        with pytest.raises(ValueError):
            ops.update_onboarding_step(1, "invalid_status")
        with pytest.raises(ValueError):
            ops.update_onboarding_step(11, "done")

        u1 = ops.update_onboarding_step(1, "done", evidence="Đã hoàn tất phỏng vấn 6 lượt")
        u2 = ops.update_onboarding_step(2, "done", evidence="Chốt 6 vai lõi + 2 vai module")
        assert u1["status"] == "done" and u1["evidence"] == "Đã hoàn tất phỏng vấn 6 lượt"
        assert u2["status"] == "done"

        md_path = tmp_path / "ops" / "tien-do-trien-khai.md"
        assert md_path.exists()
        md_text = md_path.read_text(encoding="utf-8")
        assert md_text == unicodedata.normalize("NFC", md_text)
        assert "done" in md_text and "XONG" in md_text
        assert "Đã hoàn tất phỏng vấn 6 lượt" in md_text

        # Persistence check across fresh engine instance on same DB
        ops_reloaded = OfficeOperationsEngine(store, roster_preset="modular_v5")
        reloaded_steps = ops_reloaded.get_onboarding_progress()
        assert len(reloaded_steps) == 10
        assert reloaded_steps[0]["status"] == "done"
        assert reloaded_steps[1]["status"] == "done"
        assert reloaded_steps[2]["status"] == "pending"
    finally:
        store.close()


def test_model_router_recommends_upgrade_after_2_of_5_failures_and_updates_agent_file(
    tmp_path: Path,
) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        agent_file = tmp_path / ".claude" / "agents" / "content.md"
        agent_file.parent.mkdir(parents=True, exist_ok=True)
        agent_file.write_text(
            "---\n"
            "name: content\n"
            "description: Nhân sự Content & Kịch Bản\n"
            "model: sonnet\n"
            "tools: Read, Write, Edit\n"
            "---\n"
            "# Content & Kịch Bản\n\n"
            "Ví dụ trong thân bài không được sửa:\n"
            "model: giu-nguyen-trong-than-bai\n",
            encoding="utf-8",
        )

        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        score_tuples = [
            (2, 2, 2, 2, 2),  # 10 (pass)
            (1, 2, 1, 1, 2),  # 7 (fail)
            (2, 2, 2, 2, 2),  # 10 (pass)
            (1, 2, 1, 1, 2),  # 7 (fail)
            (2, 2, 2, 2, 2),  # 10 (pass)
        ]
        created_codes: list[str] = []
        for idx, sc in enumerate(score_tuples, start=1):
            t = ops.create_delegated_task(
                title=f"Kịch bản video ngắn #{idx}",
                assignee_slug="content",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="kich-ban-video-ngan",
                requires_ceo_approval=False,
            )
            created_codes.append(t["task_code"])
            ops.submit_peer_review(
                task_code=t["task_code"],
                yeu_cau=sc[0],
                du_kien=sc[1],
                thuong_hieu=sc[2],
                dung_duoc_ngay=sc[3],
                trong_quyen_han=sc[4],
            )
            ops.record_model_eval(t["task_code"], model_used="sonnet")

        recs = ops.compute_model_routing_recommendations()
        upgrade_rec = next(
            (
                r
                for r in recs
                if r["agent_slug"] == "content"
                and r["skill_name"] == "kich-ban-video-ngan"
                and r["action"] == "upgrade"
            ),
            None,
        )
        assert upgrade_rec is not None
        assert upgrade_rec["current_model"] == "sonnet"
        assert upgrade_rec["recommended_model"] == "opus"
        assert upgrade_rec["sample_size"] == 5
        assert upgrade_rec["pass_round1_count"] == 3
        assert set(upgrade_rec["task_codes"]) == set(created_codes)

        # Validation guards on apply_approved_model_change
        with pytest.raises(ValueError):
            ops.apply_approved_model_change("content", "gpt-5", decision_id="RED-MODEL-01")
        with pytest.raises(ValueError):
            ops.apply_approved_model_change("content", "opus", decision_id="   ")

        applied = ops.apply_approved_model_change(
            "content", "opus", decision_id="RED-MODEL-01", skill_name="kich-ban-video-ngan"
        )
        assert applied["ok"] is True
        assert applied["agent_slug"] == "content"
        assert applied["old_model"] == "sonnet"
        assert applied["new_model"] == "opus"
        assert applied["decision_id"] == "RED-MODEL-01"
        assert applied["agent_file_updated"] is True

        # Only YAML frontmatter `model:` changed; body & other frontmatter lines intact + NFC
        updated_agent_md = agent_file.read_text(encoding="utf-8")
        assert updated_agent_md == unicodedata.normalize("NFC", updated_agent_md)
        assert "model: opus" in updated_agent_md
        assert "name: content" in updated_agent_md
        assert "tools: Read, Write, Edit" in updated_agent_md
        assert "model: giu-nguyen-trong-than-bai" in updated_agent_md

        # office_roster updated
        roster_row = store.conn.execute(
            "SELECT model FROM office_roster WHERE slug = 'content'"
        ).fetchone()
        assert roster_row["model"] == "opus"

        # ops/mo-hinh.md and ops/phien-ban.md created & NFC normalized
        mo_hinh_md = (tmp_path / "ops" / "mo-hinh.md").read_text(encoding="utf-8")
        assert mo_hinh_md == unicodedata.normalize("NFC", mo_hinh_md)
        assert "content" in mo_hinh_md and "opus" in mo_hinh_md

        # Subsequent recommendation computation must immediately clear the stale sonnet -> opus upgrade
        recs_post_apply = ops.compute_model_routing_recommendations()
        assert not any(
            r["agent_slug"] == "content"
            and r["skill_name"] == "kich-ban-video-ngan"
            and r["action"] == "upgrade"
            for r in recs_post_apply
        )
        mo_hinh_post = (tmp_path / "ops" / "mo-hinh.md").read_text(encoding="utf-8")
        assert "| `content` | `kich-ban-video-ngan` | `upgrade` |" not in mo_hinh_post

        phien_ban_md = (tmp_path / "ops" / "phien-ban.md").read_text(encoding="utf-8")
        assert phien_ban_md == unicodedata.normalize("NFC", phien_ban_md)
        assert "Thương hiệu đã tự sửa" in phien_ban_md
        assert "RED-MODEL-01" in phien_ban_md
        assert ".claude/agents/content.md" in phien_ban_md

        # Re-applying another approved model change updates existing row in place (no duplicate rows)
        ops.apply_approved_model_change("content", "sonnet", decision_id="RED-MODEL-02")
        phien_ban_md_2 = (tmp_path / "ops" / "phien-ban.md").read_text(encoding="utf-8")
        assert phien_ban_md_2.count("`.claude/agents/content.md`") == 1
        assert "RED-MODEL-02" in phien_ban_md_2

        # Single severe veto error (du_kien == 0 even at 8/10) across 5 tickets on haiku -> upgrade to sonnet
        for idx in range(1, 6):
            t_sev = ops.create_delegated_task(
                title=f"Đăng bài kiểm tra phủ quyết #{idx}",
                assignee_slug="social",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="goi-dang-da-kenh",
                requires_ceo_approval=False,
            )
            ops.submit_peer_review(
                task_code=t_sev["task_code"],
                yeu_cau=2,
                du_kien=0 if idx == 3 else 2,
                thuong_hieu=2,
                dung_duoc_ngay=2,
                trong_quyen_han=2,
            )
            ops.record_model_eval(t_sev["task_code"], model_used="haiku")

        recs_after = ops.compute_model_routing_recommendations()
        social_up = next(
            (
                r
                for r in recs_after
                if r["agent_slug"] == "social"
                and r["skill_name"] == "goi-dang-da-kenh"
                and r["action"] == "upgrade"
            ),
            None,
        )
        assert social_up is not None
        assert social_up["current_model"] == "haiku"
        assert social_up["recommended_model"] == "sonnet"
        assert social_up["severe_error_count"] == 1
    finally:
        store.close()


def test_model_router_recommends_downgrade_trial_after_10_clean_9plus_and_blocks_red_lane(
    tmp_path: Path,
) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # 1. 10 consecutive non-Red-Lane >= 9 tickets on `opus` -> trial_downgrade to `sonnet` (3 trial tickets)
        for idx in range(1, 11):
            t = ops.create_delegated_task(
                title=f"Quét nỗi đau sạch #{idx}",
                assignee_slug="nghien-cuu",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="quet-noi-dau",
                requires_ceo_approval=False,
            )
            ops.submit_peer_review(
                task_code=t["task_code"],
                yeu_cau=2,
                du_kien=2,
                thuong_hieu=2,
                dung_duoc_ngay=2,
                trong_quyen_han=1 if idx % 2 == 0 else 2,
            )
            ops.record_model_eval(t["task_code"], model_used="opus")

        # 2. 10 consecutive Red-Lane (requires_ceo_approval=True) >= 9 tickets on `opus` -> MUST NOT downgrade!
        for idx in range(1, 11):
            t_red = ops.create_delegated_task(
                title=f"Kế hoạch chiến lược Làn Đỏ #{idx}",
                assignee_slug="leader",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="ke-hoach-chien-dich",
                requires_ceo_approval=True,
            )
            ops.submit_peer_review(
                task_code=t_red["task_code"],
                yeu_cau=2,
                du_kien=2,
                thuong_hieu=2,
                dung_duoc_ngay=2,
                trong_quyen_han=2,
            )
            ops.record_model_eval(t_red["task_code"], model_used="opus")

        recs = ops.compute_model_routing_recommendations()
        downgrade_rec = next(
            (
                r
                for r in recs
                if r["agent_slug"] == "nghien-cuu"
                and r["skill_name"] == "quet-noi-dau"
                and r["action"] == "trial_downgrade"
            ),
            None,
        )
        assert downgrade_rec is not None
        assert downgrade_rec["current_model"] == "opus"
        assert downgrade_rec["recommended_model"] == "sonnet"
        assert downgrade_rec["trial_tickets"] == 3
        assert downgrade_rec["max_score_drop"] == 0.5

        red_lane_downgrades = [
            r
            for r in recs
            if r["agent_slug"] == "leader" and r["skill_name"] == "ke-hoach-chien-dich"
        ]
        assert red_lane_downgrades == []

        mo_hinh_md = (tmp_path / "ops" / "mo-hinh.md").read_text(encoding="utf-8")
        assert mo_hinh_md == unicodedata.normalize("NFC", mo_hinh_md)
    finally:
        store.close()


def test_blind_review_hides_model_used_from_draft_payload(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        t = ops.create_delegated_task(
            title="Bài đăng mạng xã hội chấm mù",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="bai-dang-mang-xa-hoi",
            requires_ceo_approval=False,
        )

        draft_res = ops.submit_task_draft_and_self_check(
            task_code=t["task_code"],
            draft_text="3 giây đầu gọi đúng nỗi đau mất khách do phản hồi chậm và nêu 3 bước xử lý thực tế.",
            model_used="opus",
        )
        assert draft_res["ok"] is True
        assert draft_res["status"] == "review"
        assert "model_used" not in draft_res
        assert "opus" not in str(draft_res).lower()

        ops.submit_peer_review(
            task_code=t["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=1,
        )
        # record_model_eval picks up `model_used="opus"` from DB without explicit param
        eval_row = ops.record_model_eval(t["task_code"])
        assert eval_row["model_used"] == "opus"
        assert eval_row["round1_score"] == 9
        assert eval_row["agent_slug"] == "content"
        assert eval_row["skill_name"] == "bai-dang-mang-xa-hoi"
    finally:
        store.close()


def test_model_router_ignores_escalated_once_and_mixed_tier_rows(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # 1. `content` (live office_roster.model = "sonnet") has 5 regular sonnet tickets (2 fail < 8)
        sonnet_codes: list[str] = []
        for idx, sc in enumerate(
            [
                (2, 2, 2, 2, 2),  # 10
                (1, 2, 1, 1, 2),  # 7 (fail)
                (2, 2, 2, 2, 2),  # 10
                (1, 2, 1, 1, 2),  # 7 (fail)
                (2, 2, 2, 2, 2),  # 10
            ],
            start=1,
        ):
            t = ops.create_delegated_task(
                title=f"Bài sonnet #{idx}",
                assignee_slug="content",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="tai-che-noi-dung",
                requires_ceo_approval=False,
            )
            sonnet_codes.append(t["task_code"])
            ops.submit_peer_review(
                task_code=t["task_code"],
                yeu_cau=sc[0],
                du_kien=sc[1],
                thuong_hieu=sc[2],
                dung_duoc_ngay=sc[3],
                trong_quyen_han=sc[4],
            )
            ops.record_model_eval(t["task_code"], model_used="sonnet")

        # Add a newer one-shot escalated_once=True row on `opus` (10/10) for `content`
        t_esc = ops.create_delegated_task(
            title="Bài nâng bậc 1 lần lên opus",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="tai-che-noi-dung",
            requires_ceo_approval=False,
        )
        ops.submit_peer_review(
            task_code=t_esc["task_code"],
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        esc_eval = ops.record_model_eval(t_esc["task_code"], model_used="opus", escalated_once=True)
        assert esc_eval["escalated_once"] is True
        assert esc_eval["model_used"] == "opus"

        # Router must STILL read live `sonnet` from office_roster, ignore the opus escalated_once row,
        # and emit sonnet -> opus upgrade over the 5 regular sonnet tickets.
        recs = ops.compute_model_routing_recommendations()
        up_rec = next(
            (
                r
                for r in recs
                if r["agent_slug"] == "content"
                and r["skill_name"] == "tai-che-noi-dung"
                and r["action"] == "upgrade"
            ),
            None,
        )
        assert up_rec is not None
        assert up_rec["current_model"] == "sonnet"
        assert up_rec["recommended_model"] == "opus"
        assert up_rec["sample_size"] == 5
        assert set(up_rec["task_codes"]) == set(sonnet_codes)
        assert t_esc["task_code"] not in up_rec["task_codes"]

        # 2. Mixed-tier rows & escalated_once=True rows on current tier must not cross-contaminate:
        # `media` (sonnet) has 1 older haiku failure + 4 clean sonnet rows + 1 escalated_once sonnet failure.
        # Regular sonnet count = 4 (< 5), so NO upgrade recommendation should fire.
        t_old_haiku = ops.create_delegated_task(
            title="Ảnh haiku cũ trượt",
            assignee_slug="media",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="anh-bai-dang-banner",
            requires_ceo_approval=False,
        )
        ops.submit_peer_review(
            task_code=t_old_haiku["task_code"],
            yeu_cau=1,
            du_kien=0,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        ops.record_model_eval(t_old_haiku["task_code"], model_used="haiku")

        for idx in range(1, 5):
            t_sonnet = ops.create_delegated_task(
                title=f"Ảnh sonnet chuẩn #{idx}",
                assignee_slug="media",
                delegated_by="ceo",
                ticket_type="le",
                skill_name="anh-bai-dang-banner",
                requires_ceo_approval=False,
            )
            ops.submit_peer_review(
                task_code=t_sonnet["task_code"],
                yeu_cau=2,
                du_kien=2,
                thuong_hieu=2,
                dung_duoc_ngay=2,
                trong_quyen_han=2,
            )
            ops.record_model_eval(t_sonnet["task_code"], model_used="sonnet")

        t_esc_sonnet = ops.create_delegated_task(
            title="Ảnh escalated_once sonnet trượt",
            assignee_slug="media",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="anh-bai-dang-banner",
            requires_ceo_approval=False,
        )
        ops.submit_peer_review(
            task_code=t_esc_sonnet["task_code"],
            yeu_cau=1,
            du_kien=0,
            thuong_hieu=1,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        ops.record_model_eval(t_esc_sonnet["task_code"], model_used="sonnet", escalated_once=True)

        recs_after = ops.compute_model_routing_recommendations()
        assert not any(
            r["agent_slug"] == "media" and r["skill_name"] == "anh-bai-dang-banner"
            for r in recs_after
        )
    finally:
        store.close()


def test_i2_modular_finance_roi_and_m3_m4_m5_m6_m7_m9_hardening(tmp_path: Path) -> None:
    from ai_office.office_ops import _FRONTMATTER_MODEL_RE

    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

        # I2: Modular ROI computes over active modular_v5 roles & reflects completed tasks
        ops.record_cost_entry(
            title="Claude Ultra 20x",
            cost_group="Bộ não AI",
            amount_vnd=6_000_000,
            agent_slug="shared",
        )
        t_done = ops.create_delegated_task(
            task_code="ROI-MOD-1",
            title="Viết bài mạng xã hội hoàn chỉnh",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="bai-dang-mang-xa-hoi",
            requires_ceo_approval=False,
        )
        ops.submit_task_draft_and_self_check(
            task_code=t_done["task_code"],
            draft_text="3 giây đầu gọi thẳng nỗi đau quên việc của chủ quán và nêu 3 bước xử lý ngay.",
            model_used="sonnet",
        )

        # M6: list_tasks() excludes model_used by default (blind review), includes when include_model=True
        tasks_blind = ops.list_tasks()
        assert all("model_used" not in row for row in tasks_blind)
        tasks_full = ops.list_tasks(include_model=True)
        matched_full = next(row for row in tasks_full if row["task_code"] == "ROI-MOD-1")
        assert matched_full["model_used"] == "sonnet"

        ops.submit_peer_review(
            task_code="ROI-MOD-1",
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=2,
            trong_quyen_han=2,
        )
        roi = ops.compute_finance_and_bot_roi()
        per_bot = {b["agent_slug"]: b for b in roi["per_bot_roi"]}
        assert set(per_bot.keys()) == {"ceo", "leader", "nghien-cuu", "content", "media", "social"}
        assert per_bot["content"]["done_tasks"] == 1
        assert per_bot["content"]["allocated_cost_vnd"] == 1_000_000  # 6,000,000 / 6 active modular roles

        # M3: enable_role update branch recomputes reviewer_slug when department_name or is_department_head changes
        ops.enable_role("web-seo")
        ops.enable_role("tech")
        ops.enable_role("san-pham-dao-tao")
        moved_sales = ops.enable_role("web-seo", department_name="Kinh doanh", is_department_head=False)
        assert moved_sales["reviewer_slug"] == "san-pham-dao-tao"
        moved_tech = ops.enable_role("web-seo", department_name="Kỹ thuật", is_department_head=False)
        assert moved_tech["reviewer_slug"] == "tech"
        promoted_web_seo = ops.enable_role("web-seo", is_department_head=True)
        assert promoted_web_seo["reviewer_slug"] == "leader"

        # M5: _FRONTMATTER_MODEL_RE matches ONLY top-level `model:` (never indented YAML keys)
        assert _FRONTMATTER_MODEL_RE.match("model: sonnet") is not None
        assert _FRONTMATTER_MODEL_RE.match("  model: sonnet") is None
        assert _FRONTMATTER_MODEL_RE.match("\tmodel: opus") is None

        # M7: evaluate_review_gate with unknown agent_slug does NOT insert orphan skill_trust_levels rows
        before_cnt = int(store.conn.execute("SELECT COUNT(*) FROM skill_trust_levels").fetchone()[0])
        unknown_gate = ops.evaluate_review_gate("ghost-unknown-role", skill_name="fake-skill")
        after_cnt = int(store.conn.execute("SELECT COUNT(*) FROM skill_trust_levels").fetchone()[0])
        assert unknown_gate["trust_level"] == 1
        assert unknown_gate["requires_ceo_approval"] is True
        assert after_cnt == before_cnt

        # M9: get_trust_roster exposes accurate per-skill `skill_levels` map
        ops.promote_trust_level("content", target_level=4, ceo_override=True, skill_name="bai-dang-mang-xa-hoi")
        tr_by_slug = {r["agent_slug"]: r for r in ops.get_trust_roster()}
        assert tr_by_slug["content"]["skill_levels"]["bai-dang-mang-xa-hoi"] == 4
        assert tr_by_slug["content"]["skill_levels"]["kich-ban-video-ngan"] == 1
    finally:
        store.close()


def test_hierarchical_3tier_goal_rollup_and_wip_load_balancing(tmp_path: Path) -> None:
    store = OfficeMemoryStore(office_root=tmp_path, enable_neural=False, sync_wiki=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        # Enable headless department roles (`sale-cskh` + custom `ads` in Kinh doanh WITHOUT enabling `san-pham-dao-tao`)
        ops.enable_role("sale-cskh")
        ops.enable_role("ads", department_name="Kinh doanh", is_department_head=False, display_name="ads")

        # 1. Raw lowercase custom role display_name (`ads`) is automatically humanized in get_roster()
        roster_by_slug = {r["slug"]: r for r in ops.get_roster(active_only=True)}
        assert roster_by_slug["ads"]["display_name"] == "Chuyên Viên Quảng Cáo (Ads)"

        # 2. Submit `hierarchical_3tier` goal spanning headed (`Chiến lược & Nội dung`), 1-person (`Hình ảnh & Video`),
        #    and headless (`Kinh doanh`) departments -> ZERO crash, 1 task per specialist, proper `phong` -> `con` + `le` fallback!
        res = ops.submit_six_line_goal(
            muc_tieu="Mở bán Hộp Quà Tết kèm kịch bản chốt sale inbox và chạy thử quảng cáo tin nhắn",
            han="3 ngày",
            ngan_sach_vnd=1_500_000,
            rang_buoc="Đúng giá niêm yết Wiki",
            xong_khi="Đạt >= 8/10 chấm chéo và có link bài đăng",
            can_toi_duyet="Ngân sách quảng cáo và bài chốt cuối",
            preset_type="hierarchical_3tier",
        )
        assert res["ok"] is True
        assert res["delegation_mode"] == "hierarchical_3tier"
        tasks = res["tasks_created"]

        # Umbrella `phong` ticket created for `leader` (Chiến lược & Nội dung)
        phong_umbrella = [t for t in tasks if t["ticket_type"] == "phong" and t["assignee_slug"] == "leader"]
        assert len(phong_umbrella) == 1
        umbrella_code = phong_umbrella[0]["task_code"]

        # `nghien-cuu`, `content`, `social` receive `con` tickets delegated by `leader` under `umbrella_code`
        con_tickets = [t for t in tasks if t["ticket_type"] == "con"]
        assert {t["assignee_slug"] for t in con_tickets} == {"nghien-cuu", "content", "social"}
        for ct in con_tickets:
            assert ct["delegated_by"] == "leader"
            assert ct["parent_task_code"] == umbrella_code

        # Single-person `Hình ảnh & Video` (`media`) receives 1 `phong` ticket with ZERO duplicate child ticket
        media_tickets = [t for t in tasks if t["assignee_slug"] == "media"]
        assert len(media_tickets) == 1
        assert media_tickets[0]["ticket_type"] == "phong"

        # Headless `Kinh doanh` specialists (`sale-cskh`, `ads`) safely fall back to `le` delegated by `ceo`
        le_tickets = [t for t in tasks if t["ticket_type"] == "le"]
        assert {t["assignee_slug"] for t in le_tickets} == {"sale-cskh", "ads"}

        # Every production specialist received AT MOST 1 execution ticket (zero task hoarding!)
        exec_assignees = [
            t["assignee_slug"] for t in tasks if t["task_code"] != umbrella_code
        ]
        assert len(exec_assignees) == len(set(exec_assignees))

        # 3. No auto-rollup for a department head's umbrella (R15): when all 3 `con` children complete, the umbrella
        #    stays open and its head gets ONE `viec_con_xong` wake-up to write the merged result and submit it.
        umbrella_before = str(
            store.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (umbrella_code,)).fetchone()[0]
        )
        for ct in con_tickets:
            c_code = ct["task_code"]
            ops.submit_peer_review(
                task_code=c_code,
                yeu_cau=2,
                du_kien=2,
                thuong_hieu=2,
                dung_duoc_ngay=2,
                trong_quyen_han=2,
            )
            st = str(
                store.conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (c_code,)).fetchone()[0]
            )
            if st == "awaiting_ceo":
                v_res = ops.apply_ceo_approval_to_task(c_code, verdict="DUYỆT")
                st = v_res["status"]
            if st == "awaiting_ops":
                ops.complete_ops_handoff(c_code, evidence_url="https://facebook.com/brand/post-1")

        umbrella_row = store.conn.execute(
            "SELECT status, draft_output FROM office_tasks WHERE task_code = ?",
            (umbrella_code,),
        ).fetchone()
        assert str(umbrella_row["status"]) == umbrella_before != "done"
        assert not umbrella_row["draft_output"]
        wakes = store.conn.execute(
            "SELECT vai FROM danh_thuc WHERE ma_phieu = ? AND ly_do = 'viec_con_xong'",
            (umbrella_code,),
        ).fetchall()
        assert [str(w[0]) for w in wakes] == ["leader"]

        # 4. WIP cap (`max_concurrent_wip=2`) & `select_least_loaded_role` prevent overloading 1 agent
        ops.enable_role("seeding")
        t_a = ops.create_delegated_task(
            title="Bài viết 1",
            assignee_slug="seeding",
            delegated_by="ceo",
            ticket_type="le",
            auto_queue_on_wip_cap=True,
            max_concurrent_wip=2,
        )
        t_b = ops.create_delegated_task(
            title="Bài viết 2",
            assignee_slug="seeding",
            delegated_by="ceo",
            ticket_type="le",
            auto_queue_on_wip_cap=True,
            max_concurrent_wip=2,
        )
        t_c = ops.create_delegated_task(
            title="Bài viết 3 vượt trần WIP",
            assignee_slug="seeding",
            delegated_by="ceo",
            ticket_type="le",
            auto_queue_on_wip_cap=True,
            max_concurrent_wip=2,
        )
        assert t_a["status"] == "in_progress"
        assert t_b["status"] == "in_progress"
        assert t_c["status"] == "not_started"
        assert t_c["queued_by_wip_cap"] is True
        assert t_c["depends_on_code"] == t_b["task_code"]
        # `social` now has 0 open tasks whereas `seeding` has 3 -> least-loaded picks `social`!
        assert ops.select_least_loaded_role(["seeding", "social"]) == "social"
    finally:
        store.close()


