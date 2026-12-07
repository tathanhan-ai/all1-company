# python 3.12 / tests/test_17_v2_workspaces_and_skills_api.py / pytest
from __future__ import annotations

from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from ai_office.version import ENGINE_VERSION
from ai_office.webapp.server import create_app
from ai_office.workspace_manager import init_company_workspace


def _make_mini_engine_root(base: Path) -> Path:
    eng = base / "engine"
    (eng / "templates" / "wiki").mkdir(parents=True, exist_ok=True)
    (eng / "templates" / "LUAT-CHUNG.md").write_text("# Luật chung\n", encoding="utf-8")
    skill_a = eng / "templates" / ".claude" / "skills" / "bai-dang-mang-xa-hoi"
    skill_a.mkdir(parents=True, exist_ok=True)
    (skill_a / "SKILL.md").write_text(
        "---\nname: bai-dang-mang-xa-hoi\ndescription: Viết bài đăng mạng xã hội chống văn mẫu\n---\n# Nội dung gốc\n",
        encoding="utf-8",
    )
    return eng


def test_v4_workspaces_list_and_hot_switch_updates_live_app_state(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = _make_mini_engine_root(tmp_path)

    ws_a = tmp_path / "workspaces" / "tra-viet"
    ws_b = tmp_path / "workspaces" / "my-pham-xanh"
    init_company_workspace(
        slug="tra-viet",
        display_name="Công Ty Trà Việt",
        workspace_path=ws_a,
        industry_template="an-uong",
        engine_root=eng,
        enabled_modules=["sale-cskh"],
    )
    init_company_workspace(
        slug="my-pham-xanh",
        display_name="Mỹ Phẩm Xanh Lab",
        workspace_path=ws_b,
        industry_template="my-pham",
        engine_root=eng,
        enabled_modules=["facebook-ads", "tiktok-ads"],
    )

    (ws_a / "campaigns").mkdir(parents=True, exist_ok=True)
    (ws_a / "campaigns" / "banner-a.txt").write_text("Banner Tra Viet", encoding="utf-8")
    (ws_b / "campaigns").mkdir(parents=True, exist_ok=True)
    (ws_b / "campaigns" / "banner-b.txt").write_text("Banner My Pham Xanh", encoding="utf-8")

    app = create_app(office_root=ws_a, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        assert client.get("/media/banner-a.txt").status_code == 200
        assert client.get("/media/banner-a.txt").text == "Banner Tra Viet"
        assert client.get("/media/banner-b.txt").status_code == 404
        assert client.get("/api/overview").json()["version"] == ENGINE_VERSION

        list_res = client.get("/api/v4/workspaces")
        assert list_res.status_code == 200
        payload = list_res.json()
        assert payload["ok"] is True
        assert payload["current"]["company_slug"] == "tra-viet"
        assert payload["current"]["display_name"] == "Công Ty Trà Việt"
        slugs = {item["slug"] for item in payload["workspaces"]}
        assert {"tra-viet", "my-pham-xanh"}.issubset(slugs)

        # Record a unique memory in tra-viet so we prove hot-switch isolates SQLite brains
        rem = client.post(
            "/api/memory/remember",
            json={
                "title": "Đặc sản Ô Long Cầu Đất",
                "content": "Giá niêm yết hộp quà Tết 890.000đ",
                "department": "sales",
            },
        )
        assert rem.status_code == 200

        # Hot-switch to my-pham-xanh
        sw = client.post("/api/v4/workspaces/switch", json={"slug": "my-pham-xanh"})
        assert sw.status_code == 200
        sw_body = sw.json()
        assert sw_body["ok"] is True
        assert sw_body["active_company"] == "my-pham-xanh"
        assert sw_body["current"]["display_name"] == "Mỹ Phẩm Xanh Lab"

        # Backup status, /media/*, and roster now reflect my-pham-xanh immediately
        b_status = client.get("/api/v4/backup/status").json()
        assert b_status["company_slug"] == "my-pham-xanh"
        assert client.get("/media/banner-b.txt").status_code == 200
        assert client.get("/media/banner-b.txt").text == "Banner My Pham Xanh"
        assert client.get("/media/banner-a.txt").status_code == 404

        recall_in_b = client.post(
            "/api/memory/recall",
            json={"query": "Ô Long Cầu Đất"},
        ).json()
        assert all("Ô Long Cầu Đất" not in r["title"] for r in recall_in_b.get("results", []))

        # Unknown slug returns 404
        missing = client.post("/api/v4/workspaces/switch", json={"slug": "khong-ton-tai"})
        assert missing.status_code == 404

        # Zero-CLI company creation via POST /api/v4/workspaces/create auto-slugifies & switches active company!
        created = client.post(
            "/api/v4/workspaces/create",
            json={
                "display_name": "Nha Khoa Đông Á Quận 1",
                "industry_template": "dich-vu-dia-phuong",
            },
        )
        assert created.status_code == 200
        created_body = created.json()
        assert created_body["ok"] is True
        assert created_body["active_company"] == "nha-khoa-dong-a-quan-1"
        assert created_body["current"]["display_name"] == "Nha Khoa Đông Á Quận 1"
        created_ws_path = Path(created_body["workspace_path"])
        assert created_ws_path.name == "nha-khoa-dong-a-quan-1"
        assert created_ws_path.parent.resolve() == ws_a.parent.resolve()
        assert (created_ws_path / "CLAUDE.md").is_file()
        assert (created_ws_path / ".mcp.json").is_file()
        assert (created_ws_path / ".claude" / "settings.json").is_file()

        # Duplicate slug returns 409 Conflict cleanly
        dup = client.post(
            "/api/v4/workspaces/create",
            json={
                "display_name": "Nha Khoa Đông Á Quận 1",
                "industry_template": "dich-vu-dia-phuong",
            },
        )
        assert dup.status_code == 409


def test_v4_skills_catalog_parses_frontmatter_and_customized_flag(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-skills"

    # Baseline skill (unchanged) + customized skill (modified vs khuon-goc)
    s1 = ws / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md"
    b1 = ws / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "bai-dang-mang-xa-hoi" / "SKILL.md"
    s1.parent.mkdir(parents=True, exist_ok=True)
    b1.parent.mkdir(parents=True, exist_ok=True)
    base_text = "---\nname: bai-dang-mang-xa-hoi\ndescription: Viết bài đăng chuẩn thương hiệu\n---\n# Gốc\n"
    s1.write_text(base_text, encoding="utf-8")
    b1.write_text(base_text, encoding="utf-8")

    s2 = ws / ".claude" / "skills" / "kich-ban-tu-van-chot-don" / "SKILL.md"
    b2 = ws / "luu-tru" / "khuon-goc" / ".claude" / "skills" / "kich-ban-tu-van-chot-don" / "SKILL.md"
    s2.parent.mkdir(parents=True, exist_ok=True)
    b2.parent.mkdir(parents=True, exist_ok=True)
    b2.write_text(
        "---\nname: kich-ban-tu-van-chot-don\ndescription: Kịch bản tư vấn chốt đơn gốc\n---\n# Bản gốc\n",
        encoding="utf-8",
    )
    s2.write_text(
        "---\nname: kich-ban-tu-van-chot-don\ndescription: Kịch bản tư vấn chốt đơn riêng cho Trà Việt\n---\n# Đã tinh chỉnh cho doanh nghiệp\n",
        encoding="utf-8",
    )

    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        res = client.get("/api/v4/skills")
        assert res.status_code == 200
        body = res.json()
        assert body["ok"] is True
        by_slug = {item["slug"]: item for item in body["skills"]}
        assert "bai-dang-mang-xa-hoi" in by_slug
        assert by_slug["bai-dang-mang-xa-hoi"]["customized"] is False
        assert "Viết bài đăng chuẩn thương hiệu" in by_slug["bai-dang-mang-xa-hoi"]["description"]

        assert "kich-ban-tu-van-chot-don" in by_slug
        assert by_slug["kich-ban-tu-van-chot-don"]["customized"] is True
        assert "riêng cho Trà Việt" in by_slug["kich-ban-tu-van-chot-don"]["description"]


def test_v4_guarded_ai_kanban_pipeline_blocks_unverified_skips_and_supports_ceo_verdict(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws-kanban"
    ws.mkdir(parents=True, exist_ok=True)

    app = create_app(office_root=ws, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        goal_res = client.post(
            "/api/v4/goals/submit",
            json={
                "muc_tieu": "Ra mắt hộp quà trà Tết doanh nghiệp",
                "han": "3 ngày",
                "ngan_sach_vnd": 1_000_000,
                "rang_buoc": "Đúng sự thật bảng giá Wiki",
                "xong_khi": "Đạt >= 8/10 điểm chấm chéo",
                "can_toi_duyet": "Bài chốt cuối",
            },
        )
        assert goal_res.status_code == 200
        tasks = goal_res.json()["tasks_created"]
        assert len(tasks) >= 2
        dep_task = next(t for t in tasks if t.get("depends_on_code"))
        step1_code = dep_task["depends_on_code"]
        step2_code = dep_task["task_code"]

        # 1. Step 2 depends on Step 1 -> premature activation to in_progress MUST be blocked
        premature = client.post(
            f"/api/v4/tasks/{step2_code}/move-status",
            json={"target_column": "in_progress"},
        )
        assert premature.status_code == 400
        assert step1_code in premature.json()["detail"]

        # 2. Step 1 has no prerequisite -> activating to in_progress succeeds
        start_s1 = client.post(
            f"/api/v4/tasks/{step1_code}/move-status",
            json={"target_column": "in_progress"},
        )
        assert start_s1.status_code == 200
        assert start_s1.json()["status"] == "in_progress"

        # 3. Skipping AI Self-Check / Peer Review straight to peer_reviewed or done MUST be blocked
        skip_review = client.post(
            f"/api/v4/tasks/{step1_code}/move-status",
            json={"target_column": "peer_reviewed"},
        )
        assert skip_review.status_code == 400

        skip_done = client.post(
            f"/api/v4/tasks/{step1_code}/move-status",
            json={"target_column": "done"},
        )
        assert skip_done.status_code == 400

        # 4. AI submits clean draft -> enters 'review' (column peer_reviewed)
        draft_res = client.post(
            "/api/v4/tasks/submit-draft",
            json={
                "task_code": step1_code,
                "draft_text": (
                    "Ba nỗi đau khách đặt quà Tết doanh nghiệp trích từ phản hồi thật ngày 01/12: "
                    "sợ giao trễ sát 25 tháng Chạp, hộp dễ móp khi gửi tỉnh và thiếu hóa đơn VAT đúng hạn."
                ),
                "evidence_ref": "wiki/khach-hang.md",
            },
        )
        assert draft_res.status_code == 200
        assert draft_res.json()["ok"] is True

        # 5. CEO drags card backward to request AI revision -> status becomes 'needs_revision' with note
        rev_res = client.post(
            f"/api/v4/tasks/{step1_code}/ceo-verdict",
            json={"verdict": "SỬA", "note": "Bổ sung thêm số lượng mẫu khảo sát cụ thể"},
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["status"] == "needs_revision"
        state_after_rev = {
            t["task_code"]: t for t in client.get("/api/v4/state").json()["tasks"]
        }
        assert state_after_rev[step1_code]["status"] == "needs_revision"
        assert "mẫu khảo sát" in (state_after_rev[step1_code]["blocked_reason"] or "")

        # 6. CEO approves Step 1 via ceo-verdict -> Step 1 becomes 'done' AND Step 2 auto-unlocks to 'in_progress'!
        app_res = client.post(
            f"/api/v4/tasks/{step1_code}/ceo-verdict",
            json={"verdict": "DUYỆT", "note": "Đã kiểm tra đủ dữ kiện thật"},
        )
        assert app_res.status_code == 200
        assert app_res.json()["status"] == "done"
        assert app_res.json()["unlocked_next_tasks"] >= 1

        final_tasks = {t["task_code"]: t for t in client.get("/api/v4/state").json()["tasks"]}
        assert final_tasks[step1_code]["status"] == "done"
        assert final_tasks[step2_code]["status"] == "in_progress"


