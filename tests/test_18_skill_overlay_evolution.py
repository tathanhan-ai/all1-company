# python 3.12 / tests/test_18_skill_overlay_evolution.py / pytest
from __future__ import annotations

import hashlib
from pathlib import Path
import unicodedata

import pytest

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office import so_loi
from ai_office.skill_evolution import (
    MAX_OVERLAY_BYTES,
    apply_skill_proposal_verdict,
    capture_golden_example,
    classify_and_stage_skill_feedback,
    lint_skill_overlay_bullet,
    list_skill_proposals,
    render_overlay_markdown,
    rollback_skill_overlay,
)


def test_hygiene_gate_blocks_seasonal_prices_but_allows_procedural_wiki_check() -> None:
    promo = lint_skill_overlay_bullet(
        "Giảm 30% còn 499k freeship đơn từ 2 hộp từ 01/12 đến 15/12"
    )
    assert promo["ok"] is False
    assert promo["route"] == "wiki_fact_redirect"
    assert promo["suggested_wiki_page"] == "wiki/san-pham.md"

    secret = lint_skill_overlay_bullet(
        "Luôn đính kèm mã sk-ant-api03-1234567890abcdefghijklmnop khi gọi kiểm tra"
    )
    assert secret["ok"] is False
    assert secret["route"] == "blocked_secret"

    procedural = lint_skill_overlay_bullet(
        "Luôn đối chiếu giá bán và phí freeship trên trang wiki/san-pham.md trước khi viết"
    )
    assert procedural["ok"] is True
    assert procedural["route"] == "overlay_ok"


def test_overlay_renderer_enforces_2500_utf8_byte_cap_on_dense_vietnamese_text() -> None:
    dense_note = (
        "Mở đầu kịch bản phải đi thẳng vào tình huống thực tế của người mua hàng Việt Nam, "
        "tuyệt đối tránh lối dẫn chuyện vòng vo sáo rỗng kiểu văn mẫu."
    )
    workflow_notes = [f"[2026-12-0{i}] {dense_note}" for i in range(1, 6)]
    extra_checks = [
        f"[Đúng dữ kiện] Kiểm tra kỹ điều khoản giao nhận số {i} khớp trang sản phẩm đã duyệt."
        for i in range(1, 6)
    ]
    golden_examples = [
        {
            "task_code": f"261203-0{i}",
            "total_score": 9 + (i % 2),
            "excerpt_markdown": (
                "Chị Lan (0912345678, email khachhang@doanhnghiep.vn) đặt câu hỏi thực tế về "
                "quy trình đóng gói chống sốc khi gửi đi tỉnh xa. " * 4
            ),
        }
        for i in range(1, 4)
    ]

    md = render_overlay_markdown(
        "kich-ban-video-ngan",
        workflow_notes=workflow_notes,
        extra_checks=extra_checks,
        golden_examples=golden_examples,
    )
    encoded = md.encode("utf-8")
    assert len(encoded) <= MAX_OVERLAY_BYTES
    assert "\r" not in md
    assert md == unicodedata.normalize("NFC", md)

    # Capped at latest 3 workflow notes, latest 3 extra checks, and top 2 golden examples
    assert md.count("\n- [2026-12-0") == 3
    assert "[2026-12-01]" not in md
    assert "[2026-12-05]" in md
    assert md.count("\n- [Đúng dữ kiện]") == 3
    assert md.count("\n### Mẫu #") == 2

    # PII masked cleanly
    assert "0912345678" not in md
    assert "091***78" in md
    assert "khachhang@doanhnghiep.vn" not in md
    assert "k***@doanhnghiep.vn" in md


def test_proposal_lifecycle_preserves_base_skill_sha256_supports_rejected_buffer_and_rollback(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-company"
    skill_dir = ws / ".claude" / "skills" / "kich-ban-video-ngan"
    base_dir = ws / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "kich-ban-video-ngan"
    skill_dir.mkdir(parents=True, exist_ok=True)
    base_dir.mkdir(parents=True, exist_ok=True)

    pristine_skill = (
        "---\n"
        "name: kich-ban-video-ngan\n"
        'description: "Dùng khi viết kịch bản video ngắn."\n'
        "---\n\n"
        "# Kịch bản video ngắn\n\n"
        "Nội dung khuôn gốc chuẩn Engine.\n"
    )
    (skill_dir / "SKILL.md").write_text(pristine_skill, encoding="utf-8")
    (base_dir / "SKILL.md").write_text(pristine_skill, encoding="utf-8")
    before_sha = hashlib.sha256((skill_dir / "SKILL.md").read_bytes()).hexdigest()

    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

    # 1st peer-review fix -> staged (occurrences = 1, not yet pending)
    r1 = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="kich-ban-video-ngan",
        proposed_bullet="Kiểm tra phạm vi giao hàng khớp đúng trang wiki/san-pham.md, không tự ghi giao toàn quốc",
        trigger_source="repeated_peer_fix",
        target_section="extra_checks",
        axis_label="Đúng dữ kiện",
        agent_slug="content",
        task_code="261203-01",
        reason_evidence="Trượt chấm chéo vòng 1 do ghi sai khu vực giao hàng",
    )
    assert r1["status"] == "staged"
    assert r1["occurrences"] == 1
    assert not (skill_dir / "rieng-cong-ty.md").exists()

    # 2nd occurrence -> promoted to pending + enqueues RED-SKILL-* in ops/DECISIONS.md
    r2 = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="kich-ban-video-ngan",
        proposed_bullet="Kiểm tra phạm vi giao hàng khớp đúng trang wiki/san-pham.md, không tự ghi giao toàn quốc",
        trigger_source="repeated_peer_fix",
        target_section="extra_checks",
        axis_label="Đúng dữ kiện",
        agent_slug="content",
        task_code="261203-02",
        reason_evidence="Lặp lại lần 2 ở phiếu 261203-02",
    )
    assert r2["status"] == "pending"
    assert r2["occurrences"] == 2
    p_code = r2["proposal_code"]
    assert r2["decision_id"].startswith("RED-SKILL-")
    assert r2["decision_id"] in (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8")

    # Approve v1 -> writes rieng-cong-ty.md, keeps SKILL.md SHA-256 identical, completes Onboarding Step 10
    v1 = apply_skill_proposal_verdict(
        store.conn,
        ws,
        proposal_code=p_code,
        action="approve",
        actor_name="CEO",
        note="Đồng ý áp dụng chuẩn kiểm tra giao hàng",
    )
    assert v1["ok"] is True
    assert v1["status"] == "applied"
    assert v1["version_no"] == 1
    after_sha = hashlib.sha256((skill_dir / "SKILL.md").read_bytes()).hexdigest()
    assert after_sha == before_sha

    overlay_file = skill_dir / "rieng-cong-ty.md"
    assert overlay_file.is_file()
    v1_content = overlay_file.read_text(encoding="utf-8")
    assert "Kiểm tra phạm vi giao hàng khớp đúng trang wiki/san-pham.md" in v1_content
    assert len(v1_content.encode("utf-8")) <= MAX_OVERLAY_BYTES

    step10 = [s for s in ops.get_onboarding_progress() if s["step_number"] == 10][0]
    assert step10["status"] == "done"
    assert (ws / "ops" / "tien-do-trien-khai.md").is_file()

    # Apply a 2nd manual workflow note -> version 2 + archives v1 to luu-tru/skills/
    manual = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="kich-ban-video-ngan",
        proposed_bullet="Mở đầu 3 giây đầu luôn đặt câu hỏi trực diện từ góc nhìn người mua",
        trigger_source="owner_manual",
        target_section="workflow_notes",
        agent_slug="content",
        reason_evidence="Chủ doanh nghiệp bổ sung lưu ý riêng",
    )
    assert manual["status"] == "pending"
    v2 = apply_skill_proposal_verdict(
        store.conn,
        ws,
        proposal_code=manual["proposal_code"],
        action="approve",
        actor_name="CEO",
    )
    assert v2["version_no"] == 2
    assert v2["archive_rel_path"].startswith("luu-tru/skills/kich-ban-video-ngan-rieng-")
    assert (ws / v2["archive_rel_path"]).is_file()
    assert "Mở đầu 3 giây đầu" in overlay_file.read_text(encoding="utf-8")

    # 1-Click Rollback from v2 -> restores exact v1 content
    rb1 = rollback_skill_overlay(store.conn, ws, skill_slug="kich-ban-video-ngan", actor_name="CEO")
    assert rb1["ok"] is True
    assert rb1["restored_has_overlay"] is True
    assert overlay_file.read_text(encoding="utf-8") == v1_content

    # 2nd Rollback from v1 (where v1 before_content was empty) -> removes rieng-cong-ty.md cleanly
    rb2 = rollback_skill_overlay(store.conn, ws, skill_slug="kich-ban-video-ngan", actor_name="CEO")
    assert rb2["ok"] is True
    assert rb2["restored_has_overlay"] is False
    assert not overlay_file.exists()

    # Rejected proposal -> enters skill_rejected_hashes and suppresses repeat suggestions
    rej_cand = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="kich-ban-video-ngan",
        proposed_bullet="Luôn viết hoa toàn bộ tiêu đề phụ trong kịch bản",
        trigger_source="gold_disagreement",
        target_section="workflow_notes",
        agent_slug="content",
        reason_evidence="Thử nghiệm quy tắc viết hoa",
    )
    assert rej_cand["status"] == "pending"
    rej_res = apply_skill_proposal_verdict(
        store.conn,
        ws,
        proposal_code=rej_cand["proposal_code"],
        action="reject",
        actor_name="CEO",
        note="Không phù hợp phong cách thương hiệu",
    )
    assert rej_res["status"] == "rejected"

    suppressed = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="kich-ban-video-ngan",
        proposed_bullet="Luôn viết hoa toàn bộ tiêu đề phụ trong kịch bản",
        trigger_source="repeated_peer_fix",
        target_section="workflow_notes",
    )
    assert suppressed["route"] == "suppressed_rejected"
    assert len(list_skill_proposals(store.conn, status="pending")) == 0

    # Golden example capture works standalone too
    ge = capture_golden_example(
        store.conn,
        ws,
        skill_slug="kich-ban-video-ngan",
        agent_slug="content",
        task_code="261203-09",
        total_score=10,
        draft_output="Cảnh 1: Chị Minh 0987654321 mở hộp kiểm tra tem niêm phong rõ nét.",
    )
    assert ge["ok"] is True
    assert "0987654321" not in ge["excerpt_markdown"]
    assert "098***21" in ge["excerpt_markdown"]
    store.close()


def test_workspace_upgrade_updates_base_skill_md_while_preserving_rieng_cong_ty_overlay(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.workspace_manager import init_company_workspace
    from ai_office.workspace_upgrade import (
        _assert_not_protected,
        apply_company_upgrade,
        plan_company_upgrade,
    )

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")

    # Protected-path guard explicitly protects `.claude/skills/<slug>/rieng-cong-ty.md`
    with pytest.raises(ValueError, match="Protected workspace path"):
        _assert_not_protected(".claude/skills/bai-dang-mang-xa-hoi/rieng-cong-ty.md")

    eng = tmp_path / "engine"
    (eng / "templates" / "wiki").mkdir(parents=True, exist_ok=True)
    (eng / "templates" / "LUAT-CHUNG.md").write_text("# Luật chung v1\n", encoding="utf-8")
    tpl_skill = eng / "templates" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md"
    tpl_skill.parent.mkdir(parents=True, exist_ok=True)
    tpl_skill.write_text(
        '---\nname: bai-dang-mang-xa-hoi\ndescription: "Dùng khi viết bài MXH v1."\n---\n\n# Bản v1\n',
        encoding="utf-8",
    )

    ws = tmp_path / "workspaces" / "tra-viet"
    init_company_workspace(
        slug="tra-viet",
        display_name="Trà Việt",
        workspace_path=ws,
        industry_template="an-uong",
        engine_root=eng,
    )

    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")

    prop = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="bai-dang-mang-xa-hoi",
        proposed_bullet="Cuối bài luôn có dòng mời khách nhắn tin nhận tư vấn theo nhu cầu",
        trigger_source="owner_manual",
        target_section="workflow_notes",
        agent_slug="content",
    )
    apply_skill_proposal_verdict(
        store.conn,
        ws,
        proposal_code=prop["proposal_code"],
        action="approve",
        actor_name="CEO",
    )
    overlay_path = ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "rieng-cong-ty.md"
    overlay_before = overlay_path.read_text(encoding="utf-8")

    # Upstream Engine releases v2 of `bai-dang-mang-xa-hoi/SKILL.md`
    tpl_skill.write_text(
        '---\nname: bai-dang-mang-xa-hoi\ndescription: "Dùng khi viết bài MXH v2 nâng cấp."\n---\n\n# Bản v2 nâng cấp\n',
        encoding="utf-8",
    )

    plan = plan_company_upgrade(ws, eng)
    assert plan["counts"]["custom_modified"] == 0
    assert plan["counts"]["replaceable"] >= 1

    res = apply_company_upgrade(ws, eng)
    assert ".claude/skills/bai-dang-mang-xa-hoi/SKILL.md" in res["applied"]
    assert "Bản v2 nâng cấp" in (ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md").read_text(
        encoding="utf-8"
    )
    assert overlay_path.read_text(encoding="utf-8") == overlay_before
    store.close()


def test_gold_disagreement_golden_example_capture_and_three_task_canary_reverification(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-canary"
    (ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi").mkdir(parents=True, exist_ok=True)
    (ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md").write_text(
        '---\nname: bai-dang-mang-xa-hoi\ndescription: "Dùng khi viết bài MXH."\n---\n\n# Gốc\n',
        encoding="utf-8",
    )

    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

    # Elevate `(content, bai-dang-mang-xa-hoi)` to Lv.4
    ops._ensure_skill_trust_row("content", "bai-dang-mang-xa-hoi", commit=False)
    store.conn.execute(
        "UPDATE skill_trust_levels SET trust_level = 4, consecutive_pass_streak = 10 WHERE agent_slug = 'content' AND skill_name = 'bai-dang-mang-xa-hoi'"
    )
    store.conn.commit()

    # Create task requiring CEO approval, pass peer review with 9/10, then CEO clicks SỬA -> Gold Disagreement!
    ops.create_delegated_task(
        task_code="261203-10",
        goal_title="Chiến dịch Trà Tết",
        title="Viết bài giới thiệu hộp trà biếu",
        assignee_slug="content",
        delegated_by="ceo",
        ticket_type="le",
        skill_name="bai-dang-mang-xa-hoi",
        requires_ceo_approval=True,
    )
    ops.submit_task_draft_and_self_check(
        task_code="261203-10",
        draft_text="Buổi sáng mùa đông pha ấm trà nóng thơm dịu bên gia đình thật ấm cúng.",
    )
    ops.submit_peer_review(
        task_code="261203-10",
        yeu_cau=2,
        du_kien=2,
        thuong_hieu=2,
        dung_duoc_ngay=1,
        trong_quyen_han=2,
    )
    ops.apply_ceo_approval_to_task(
        "261203-10",
        verdict="SỬA",
        actor_name="CEO",
        note="Luôn nêu rõ thời gian giao nội thành trong ngày ở đoạn kết bài",
    )

    # Chủ bắt sửa một phiếu thì chưa thành luật; lặp ở phiếu thứ hai thì CEO viết luật chung (docs/36: D4, E7).
    assert list_skill_proposals(store.conn, status="pending", skill_slug="bai-dang-mang-xa-hoi") == []
    so_loi.ghi(
        store.conn, ky_nang="bai-dang-mang-xa-hoi", vai="content", ma_phieu="261203-09", cac_loi=["Kết bài thiếu giờ giao hàng"], nguon="chu"
    )
    so_loi.ghi_luat(ops, cac_so=[1, 2], luat="Đoạn kết bài nêu thời gian giao, đúng như trang sản phẩm ghi")
    pending = list_skill_proposals(store.conn, status="pending", skill_slug="bai-dang-mang-xa-hoi")
    assert len(pending) == 1
    assert pending[0]["trigger_source"] == "loi_lap"

    # Approve proposal -> activates 3-task Canary (`trust_level = 3`, `canary_target_level = 4`, `canary_remaining = 3`)
    apply_skill_proposal_verdict(
        store.conn,
        ws,
        proposal_code=pending[0]["proposal_code"],
        action="approve",
        actor_name="CEO",
    )
    s_row = store.conn.execute(
        "SELECT trust_level, canary_target_level, canary_remaining FROM skill_trust_levels WHERE agent_slug = 'content' AND skill_name = 'bai-dang-mang-xa-hoi'"
    ).fetchone()
    assert int(s_row["trust_level"]) == 3
    assert int(s_row["canary_target_level"]) == 4
    assert int(s_row["canary_remaining"]) == 3

    # Pass 3 consecutive tasks (`>= 9/10` + CEO approve) -> restores `Lv.4` AND captures redacted Golden Example!
    for idx in range(1, 4):
        t_code = f"261203-1{idx}"
        ops.create_delegated_task(
            task_code=t_code,
            goal_title="Chiến dịch Trà Tết",
            title=f"Bài đăng kiểm chứng #{idx}",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="bai-dang-mang-xa-hoi",
            requires_ceo_approval=True,
        )
        ops.submit_task_draft_and_self_check(
            task_code=t_code,
            draft_text=f"Ấm trà Ô Long thanh vị cho buổi họp mặt cuối năm cùng anh Tuấn 0934567890 (bài #{idx}).",
        )
        ops.submit_peer_review(
            task_code=t_code,
            yeu_cau=2,
            du_kien=2,
            thuong_hieu=2,
            dung_duoc_ngay=1,
            trong_quyen_han=2,
        )
        ops.apply_ceo_approval_to_task(t_code, verdict="DUYỆT", actor_name="CEO")

    restored = store.conn.execute(
        "SELECT trust_level, canary_target_level, canary_remaining FROM skill_trust_levels WHERE agent_slug = 'content' AND skill_name = 'bai-dang-mang-xa-hoi'"
    ).fetchone()
    assert int(restored["trust_level"]) == 4
    assert restored["canary_target_level"] is None
    assert int(restored["canary_remaining"]) == 0

    g_rows = store.conn.execute(
        "SELECT * FROM skill_golden_examples WHERE skill_slug = 'bai-dang-mang-xa-hoi'"
    ).fetchall()
    assert len(g_rows) == 2
    assert all("0934567890" not in str(r["excerpt_markdown"]) for r in g_rows)
    assert "### Mẫu #1" in (ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "rieng-cong-ty.md").read_text(
        encoding="utf-8"
    )

    # Second skill at Lv.4 enters canary and FAILS a peer review -> cancels canary safely at Lv.3
    ops._ensure_skill_trust_row("content", "kich-ban-video-ngan", commit=False)
    store.conn.execute(
        "UPDATE skill_trust_levels SET trust_level = 4, canary_target_level = 4, canary_remaining = 3 WHERE agent_slug = 'content' AND skill_name = 'kich-ban-video-ngan'"
    )
    store.conn.commit()
    ops.create_delegated_task(
        task_code="261203-20",
        goal_title="Video thử thách",
        title="Kịch bản ngắn thử thách",
        assignee_slug="content",
        delegated_by="ceo",
        ticket_type="le",
        skill_name="kich-ban-video-ngan",
    )
    ops.submit_task_draft_and_self_check(
        task_code="261203-20",
        draft_text="Cảnh mở hộp trà buổi sớm đơn giản gần gũi.",
    )
    ops.submit_peer_review(
        task_code="261203-20",
        yeu_cau=1,
        du_kien=1,
        thuong_hieu=1,
        dung_duoc_ngay=1,
        trong_quyen_han=2,
        three_fixes=["Thiếu câu dẫn 3 giây đầu", "Thiếu bối cảnh", "Kết bài chưa rõ"],
    )
    cancelled_canary = store.conn.execute(
        "SELECT trust_level, canary_target_level, canary_remaining FROM skill_trust_levels WHERE agent_slug = 'content' AND skill_name = 'kich-ban-video-ngan'"
    ).fetchone()
    assert int(cancelled_canary["canary_remaining"]) == 0
    assert cancelled_canary["canary_target_level"] is None
    store.close()


def test_coaching_syncs_wiki_so_bai_hoc_and_startup_brief_injects_overlay(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-brief"
    (ws / "wiki").mkdir(parents=True, exist_ok=True)
    (ws / "wiki" / "so-bai-hoc.md").write_text(
        "# Sổ bài học\n\n"
        "- Chủ trang (`owner_role`): `ceo` (CEO / Điều Hành)\n"
        "- Trạng thái: CHƯA DUYỆT\n"
        "- Cập nhật: chưa có dữ liệu\n\n"
        "| Số | Ngày | Lỗi gì | Mã việc | Vai làm | Ảnh hưởng | Nguyên nhân gốc | Sửa ở đâu | Chủ duyệt ngày |\n"
        "|---|---|---|---|---|---|---|---|---|\n"
        "| chưa có dữ liệu | | | | | | | | |\n\n"
        "## Lịch sử duyệt\n\n- chưa có dữ liệu\n",
        encoding="utf-8",
    )

    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")

    res = store.learn_from_feedback(
        department="content",
        rule_summary="Không xưng shop mà luôn xưng Tụi mình khi viết bài chia sẻ",
        wrong_pattern="Shop xin giới thiệu",
        right_pattern="Tụi mình gửi bạn",
        force_promote=True,
    )
    assert res["ok"] is True
    so_bai_hoc = (ws / "wiki" / "so-bai-hoc.md").read_text(encoding="utf-8")
    assert "| chưa có dữ liệu | | | |" not in so_bai_hoc
    assert "\n| 1 |" in so_bai_hoc
    assert "Không xưng shop mà luôn xưng Tụi mình" in so_bai_hoc

    prop = classify_and_stage_skill_feedback(
        store.conn,
        ws,
        skill_slug="bai-dang-mang-xa-hoi",
        proposed_bullet="Luôn giữ câu kết ngắn dưới 18 chữ mời người đọc để lại bình luận",
        trigger_source="owner_manual",
        target_section="workflow_notes",
        agent_slug="content",
    )
    apply_skill_proposal_verdict(
        store.conn,
        ws,
        proposal_code=prop["proposal_code"],
        action="approve",
        actor_name="CEO",
    )

    brief = store.build_startup_brief(department="content")
    assert "[4. Chuẩn riêng công ty theo Kỹ năng (rieng-cong-ty.md)]" in brief
    assert "bai-dang-mang-xa-hoi" in brief
    assert "Luôn giữ câu kết ngắn dưới 18 chữ" in brief
    store.close()


def test_skills_api_marks_stale_30d_only_when_previously_used(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    import datetime as dt
    from fastapi.testclient import TestClient
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-api-stale"
    for slug in ("unused-starter", "used-old-35d", "used-recent-2d"):
        s_dir = ws / ".claude" / "skills" / slug
        b_dir = ws / "luu-tru" / "khuon-goc" / ".claude" / "skills" / slug
        s_dir.mkdir(parents=True, exist_ok=True)
        b_dir.mkdir(parents=True, exist_ok=True)
        txt = f'---\nname: {slug}\ndescription: "Kỹ năng {slug}"\n---\n\n# {slug}\n'
        (s_dir / "SKILL.md").write_text(txt, encoding="utf-8")
        (b_dir / "SKILL.md").write_text(txt, encoding="utf-8")

    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        ops: OfficeOperationsEngine = app.state.ops
        store: OfficeMemoryStore = app.state.store

        ops.create_delegated_task(
            task_code="261001-01",
            goal_title="Chiến dịch cũ",
            title="Việc cách đây 35 ngày",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="used-old-35d",
        )
        old_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=35)).replace(microsecond=0).isoformat()
        store.conn.execute("UPDATE office_tasks SET updated_at = ? WHERE task_code = '261001-01'", (old_ts,))

        ops.create_delegated_task(
            task_code="261201-01",
            goal_title="Chiến dịch mới",
            title="Việc cách đây 2 ngày",
            assignee_slug="content",
            delegated_by="ceo",
            ticket_type="le",
            skill_name="used-recent-2d",
        )
        recent_ts = (dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)).replace(microsecond=0).isoformat()
        store.conn.execute("UPDATE office_tasks SET updated_at = ? WHERE task_code = '261201-01'", (recent_ts,))
        store.conn.commit()

        res = client.get("/api/v4/skills")
        assert res.status_code == 200
        body = res.json()
        by_slug = {item["slug"]: item for item in body["skills"]}

        assert by_slug["unused-starter"]["last_used_at"] is None
        assert by_slug["unused-starter"]["is_stale_30d"] is False

        assert by_slug["used-old-35d"]["days_since_used"] >= 35
        assert by_slug["used-old-35d"]["is_stale_30d"] is True

        assert by_slug["used-recent-2d"]["is_stale_30d"] is False


def test_skills_endpoints_prevent_route_shadowing_and_path_traversal(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-api-routes"
    s_dir = ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi"
    s_dir.mkdir(parents=True, exist_ok=True)
    (s_dir / "SKILL.md").write_text(
        '---\nname: bai-dang-mang-xa-hoi\ndescription: "Viết bài MXH"\n---\n\n# Nội dung đầy đủ 10 mục\n',
        encoding="utf-8",
    )

    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        # Static `/api/v4/skills/proposals` MUST NOT be shadowed by `/api/v4/skills/{slug}`
        props = client.get("/api/v4/skills/proposals")
        assert props.status_code == 200
        assert props.json()["ok"] is True
        assert isinstance(props.json()["proposals"], list)

        # Seasonal price proposal returns friendly redirect without 500
        bad_price = client.post(
            "/api/v4/skills/proposals",
            json={
                "skill_slug": "bai-dang-mang-xa-hoi",
                "proposed_bullet": "Ghi giá khuyến mãi 299k giảm 40% tuần lễ vàng",
            },
        )
        assert bad_price.status_code == 200
        assert bad_price.json()["route"] == "wiki_fact_redirect"
        assert bad_price.json()["suggested_wiki_page"] == "wiki/san-pham.md"

        # Valid skill detail returns full SKILL.md
        detail = client.get("/api/v4/skills/bai-dang-mang-xa-hoi")
        assert detail.status_code == 200
        assert "# Nội dung đầy đủ 10 mục" in detail.json()["skill_markdown"]

        # Invalid / traversal slugs return HTTP 400
        for bad_slug in ("a..b", "UPPER_BAD", "khong$hop$le"):
            bad = client.get(f"/api/v4/skills/{bad_slug}")
            assert bad.status_code == 400


def test_bidirectional_red_skill_decision_and_proposal_verdict_is_idempotent(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from fastapi.testclient import TestClient
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-api-sync"
    s_dir = ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi"
    b_dir = ws / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "bai-dang-mang-xa-hoi"
    s_dir.mkdir(parents=True, exist_ok=True)
    b_dir.mkdir(parents=True, exist_ok=True)
    txt = '---\nname: bai-dang-mang-xa-hoi\ndescription: "Viết bài MXH"\n---\n\n# Gốc\n'
    (s_dir / "SKILL.md").write_text(txt, encoding="utf-8")
    (b_dir / "SKILL.md").write_text(txt, encoding="utf-8")

    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        created = client.post(
            "/api/v4/skills/proposals",
            json={
                "skill_slug": "bai-dang-mang-xa-hoi",
                "proposed_bullet": "Luôn kết bài bằng một câu hỏi gợi mở đúng tâm lý khách hàng",
                "target_section": "workflow_notes",
            },
        ).json()
        assert created["ok"] is True
        p_code = created["proposal_code"]
        did = created["decision_id"]

        # Owner approves via generic `/api/decisions/verdict` on `RED-SKILL-...`
        dec_res = client.post(
            "/api/decisions/verdict",
            json={"decision_id": did, "action": "approve", "actor_name": "CEO", "note": "Duyệt chuẩn mới"},
        )
        assert dec_res.status_code == 200
        assert (s_dir / "rieng-cong-ty.md").is_file()

        # Subsequent call to `/api/v4/skills/proposals/{code}/verdict` is an idempotent no-op (`version_no == 1`)
        dup_res = client.post(
            f"/api/v4/skills/proposals/{p_code}/verdict",
            json={"action": "approve", "actor_name": "CEO"},
        )
        assert dup_res.status_code == 200
        assert dup_res.json()["version_no"] == 1
        assert dup_res.json().get("idempotent_noop") is True

        # Enriched `/api/v4/skills` reflects `has_overlay: True, base_modified: False, overlay_version: 1`
        cat = client.get("/api/v4/skills").json()
        item = [s for s in cat["skills"] if s["slug"] == "bai-dang-mang-xa-hoi"][0]
        assert item["has_overlay"] is True
        assert item["base_modified"] is False
        assert item["customized"] is True
        assert item["overlay_version"] == 1

        # 1-Click Rollback via `/api/v4/skills/bai-dang-mang-xa-hoi/rollback`
        rb = client.post("/api/v4/skills/bai-dang-mang-xa-hoi/rollback", json={"actor_name": "CEO"})
        assert rb.status_code == 200
        assert rb.json()["restored_has_overlay"] is False
        assert not (s_dir / "rieng-cong-ty.md").exists()


def test_claude_desktop_markdown_tasks_sync_live_into_sqlite_and_hook_choreography(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    # Sau khi lật chiều (bảng là nguồn duy nhất, `tasks/<mã>.md` là bản sao chỉ đọc), phiếu của đoạn chat Desktop
    # đi vào bảng bằng công cụ phiếu, không bằng tệp: dựng phiếu bằng bảng rồi xem /api/v4/state thấy ngay.
    from fastapi.testclient import TestClient
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-live-flow"
    (ws / "tasks").mkdir(parents=True, exist_ok=True)

    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")

    def _phieu(code: str, title: str, who: str, **cot: object) -> None:
        ops.create_delegated_task(
            title=title, assignee_slug=who, delegated_by="ceo", task_code=code, ticket_type="le",
            goal_title="Ra mắt hộp trà Tết",
        )
        gan = ", ".join(f"{k} = ?" for k in cot)
        ops.conn.execute(f"UPDATE office_tasks SET {gan} WHERE task_code = ?", (*cot.values(), code))
        ops.conn.commit()

    try:
        # 1. CEO tạo phiếu phòng `261203-01` cho leader
        _phieu("261203-01", "Triển khai chiến dịch nội dung Tết", "leader",
               ticket_type="phong", reviewer_slug="ceo", status="in_progress")
        # 2. Trưởng phòng chia phiếu con `261203-01a` (đang làm) và `261203-01b` (phụ thuộc 01a)
        _phieu("261203-01a", "Viết bài mở bán hộp trà Tết", "content",
               ticket_type="con", parent_task_code="261203-01", delegated_by="leader", reviewer_slug="leader",
               requires_ceo_approval=1, skill_name="bai-dang-mang-xa-hoi", status="in_progress")
        _phieu("261203-01b", "Đăng lịch bài lên fanpage", "social",
               ticket_type="con", parent_task_code="261203-01", delegated_by="leader", reviewer_slug="leader",
               requires_ceo_approval=1, skill_name="lich-dang-bai", depends_on_code="261203-01a",
               status="not_started")
    finally:
        store.close()

    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        st = client.get("/api/v4/state").json()
        by_code = {t["task_code"]: t for t in st["tasks"]}
        assert {"261203-01", "261203-01a", "261203-01b"}.issubset(by_code.keys())
        assert by_code["261203-01"]["ticket_type"] == "phong"
        assert by_code["261203-01a"]["parent_task_code"] == "261203-01"
        assert by_code["261203-01a"]["assignee_slug"] == "content"
        assert by_code["261203-01a"]["status"] == "in_progress"
        assert by_code["261203-01a"]["skill_name"] == "bai-dang-mang-xa-hoi"
        assert by_code["261203-01b"]["depends_on_code"] == "261203-01a"
        assert by_code["261203-01b"]["status"] == "not_started"

        # 3. Content hits KẸT (blocked) then XONG (done) -> OrgChart state updates live!
        conn = app.state.store.conn
        conn.execute("UPDATE office_tasks SET status = 'blocked' WHERE task_code = '261203-01a'")
        conn.commit()
        st_blocked = client.get("/api/v4/state").json()
        assert {t["task_code"]: t for t in st_blocked["tasks"]}["261203-01a"]["status"] == "blocked"

        conn.execute("UPDATE office_tasks SET status = 'done', review_score = 9 WHERE task_code = '261203-01a'")
        conn.commit()
        st_done = client.get("/api/v4/state").json()
        done_item = {t["task_code"]: t for t in st_done["tasks"]}["261203-01a"]
        assert done_item["status"] == "done"
        assert done_item["review_score"] == 9
