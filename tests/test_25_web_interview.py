"""Phỏng vấn khởi tạo trên web do Claude dẫn (docs/21, giai đoạn 2)."""
from __future__ import annotations

from pathlib import Path

import pytest

from ai_office.desktop_bridge import claim_next_instruction, enqueue_web_instruction, list_replies, post_reply
from ai_office.memory_store import OfficeMemoryStore
from ai_office.web_interview import (
    FINAL_TOPIC,
    TOPIC_SLUGS,
    chat_history,
    create_proposal,
    decide_proposal,
    list_proposals,
    send_owner_message,
    set_topic_progress,
    start_interview,
    survey_payload_from_proposal,
    topic_states,
)

REPO_ROOT = Path(__file__).resolve().parents[1]

FINAL_DATA = {
    "industry_template": "ban-hang-online",
    "brand_name": "Rang Sớm",
    "one_line_pitch": "Cà phê rang mộc giao trong 48 giờ sau khi rang",
    "main_products": "Gói 250g Sớm Mai 165.000đ",
    "target_customer": "Dân văn phòng TP.HCM tự pha phin",
    "goal_90_days": "300 đơn mỗi tháng",
    "enabled_modules": ["sale-cskh"],
}


@pytest.fixture()
def office(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        yield store
    finally:
        store.close()


def _status(conn, topic: str) -> str:
    return next(t["trang_thai"] for t in topic_states(conn) if t["chu_de"] == topic)


def test_six_topics_plus_summary_start_unasked(office: OfficeMemoryStore) -> None:
    topics = topic_states(office.conn)
    assert [t["chu_de"] for t in topics] == list(TOPIC_SLUGS)
    assert len(topics) == 7 and topics[-1]["chu_de"] == FINAL_TOPIC
    assert all(t["trang_thai"] == "chua" for t in topics)


def test_claude_can_mark_asking_but_never_approve(office: OfficeMemoryStore) -> None:
    assert set_topic_progress(office.conn, "san-pham")["trang_thai"] == "dang_hoi"  # dash accepted
    for forbidden in ("da_duyet", "cho_duyet"):
        with pytest.raises(ValueError):
            set_topic_progress(office.conn, "san_pham", forbidden)
    with pytest.raises(ValueError):
        set_topic_progress(office.conn, "khong_co")


def test_proposal_posts_card_reply_and_newer_one_supersedes(office: OfficeMemoryStore) -> None:
    inbox = send_owner_message(office.conn, "Bán cà phê rang mộc, gói 250g 165k")
    first = create_proposal(office.conn, topic="san_pham", title="Sản phẩm", content="Gói 250g 165.000đ", inbox_id=inbox)
    assert first["trang_thai"] == "cho_duyet" and _status(office.conn, "san_pham") == "cho_duyet"
    reply = list_replies(office.conn)[-1]
    assert reply["kind"] == "de_xuat" and reply["meta"]["de_xuat_id"] == first["id"] and reply["inbox_id"] == inbox

    second = create_proposal(office.conn, topic="san_pham", title="Sản phẩm v2", content="Gói 250g 175.000đ")
    by_id = {p["id"]: p for p in list_proposals(office.conn)}
    assert by_id[first["id"]]["trang_thai"] == "thay_the" and by_id[second["id"]]["trang_thai"] == "cho_duyet"
    with pytest.raises(ValueError):
        create_proposal(office.conn, topic="san_pham", title="x", content="  ")


def test_owner_decisions_move_topic_state(office: OfficeMemoryStore) -> None:
    p = create_proposal(office.conn, topic="khach_hang", title="Khách", content="Dân văn phòng")
    with pytest.raises(ValueError):
        decide_proposal(office.conn, p["id"], "sua")  # revision needs a note
    revised = decide_proposal(office.conn, p["id"], "sua", "Thêm sinh viên")
    assert revised["trang_thai"] == "can_sua" and _status(office.conn, "khach_hang") == "dang_hoi"
    with pytest.raises(ValueError):
        decide_proposal(office.conn, p["id"], "duyet")  # already decided

    p2 = create_proposal(office.conn, topic="khach_hang", title="Khách v2", content="Văn phòng + sinh viên")
    assert decide_proposal(office.conn, p2["id"], "duyet")["trang_thai"] == "da_duyet"
    assert _status(office.conn, "khach_hang") == "da_duyet"
    with pytest.raises(ValueError):
        set_topic_progress(office.conn, "khach_hang")  # approved topics are frozen for Claude
    with pytest.raises(KeyError):
        decide_proposal(office.conn, 999, "duyet")
    with pytest.raises(ValueError):
        decide_proposal(office.conn, p2["id"], "xoa")


def test_final_proposal_only_accepts_survey_fields(office: OfficeMemoryStore) -> None:
    with pytest.raises(ValueError, match="không có trong biểu mẫu"):
        create_proposal(office.conn, topic=FINAL_TOPIC, title="t", content="c", data={**FINAL_DATA, "mat_khau": "x"})
    with pytest.raises(ValueError, match="chuỗi"):
        create_proposal(office.conn, topic=FINAL_TOPIC, title="t", content="c", data={**FINAL_DATA, "brand_name": 5})
    with pytest.raises(ValueError, match="brand_name"):
        create_proposal(office.conn, topic=FINAL_TOPIC, title="t", content="c", data={"main_products": "x"})
    ok = create_proposal(office.conn, topic=FINAL_TOPIC, title="Tổng kết", content="Hồ sơ…", data=FINAL_DATA)
    payload = survey_payload_from_proposal(ok)
    assert payload["brand_name"] == "Rang Sớm" and payload["approve_wiki"] is True
    assert payload["enabled_modules"] == ["sale-cskh"]


def test_chat_history_merges_owner_and_claude_and_skips_other_commands(office: OfficeMemoryStore) -> None:
    start = start_interview(office.conn)
    enqueue_web_instruction(office.conn, "Báo cáo doanh thu", kind="chi_dao")  # not part of the interview
    post_reply(office.conn, content="Chào anh/chị, thương hiệu tên gì?", inbox_id=start, kind="tra_loi")
    answer = send_owner_message(office.conn, "Rang Sớm")
    post_reply(office.conn, content="Không liên quan", kind="hoan_tat")  # no inbox link, no channel tag

    history = chat_history(office.conn)
    assert [(m["tu"], m["loai"]) for m in history] == [("chu", "bat_dau"), ("claude", "tra_loi"), ("chu", "phong_van")]
    assert history[2]["inbox_id"] == answer and history[2]["da_nhan"] is False
    claim_next_instruction(office.db_path_str, session_id="S1")
    assert chat_history(office.conn)[0]["da_nhan"] is True


def test_mcp_interview_tools(office: OfficeMemoryStore) -> None:
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool

    assert {"phong_van_trang_thai", "phong_van_tien_do", "phong_van_de_xuat"} <= {t["name"] for t in MCP_TOOLS_V3}
    assert dispatch_tool(office, "phong_van_tien_do", {"chu_de": "doanh_nghiep"})["chu_de"]["trang_thai"] == "dang_hoi"
    assert dispatch_tool(office, "phong_van_tien_do", {"chu_de": "doanh_nghiep", "trang_thai": "da_duyet"})["ok"] is False
    made = dispatch_tool(office, "phong_van_de_xuat", {"chu_de": "doanh_nghiep", "tieu_de": "DN", "noi_dung": "Rang Sớm"})
    assert made["ok"] is True and made["trang_thai"] == "cho_duyet"
    bad = dispatch_tool(office, "phong_van_de_xuat", {"chu_de": FINAL_TOPIC, "noi_dung": "x", "du_lieu": {"so_tk": "1"}})
    assert bad["ok"] is False
    snap = dispatch_tool(office, "phong_van_trang_thai", {"so_tin": 5})
    assert snap["de_xuat"][0]["id"] == made["de_xuat_id"] and len(snap["chu_de"]) == 7


def test_web_api_full_interview_round_trip(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False)
    with TestClient(app) as client:
        snap = client.get("/api/v5/phong-van").json()
        assert snap["ok"] and snap["tin_nhan"] == [] and snap["truc_ban"]["online"] is False

        start = client.post("/api/v5/phong-van/bat-dau").json()["inbox_id"]
        msg = client.post("/api/v5/phong-van/tin-nhan", json={"noi_dung": "Thương hiệu Rang Sớm"}).json()["inbox_id"]
        assert client.post("/api/v5/phong-van/tin-nhan", json={"noi_dung": ""}).status_code == 422
        conn = app.state.store.conn
        kinds = [r[0] for r in conn.execute("SELECT event_kind FROM channel_outbox WHERE id IN (?, ?)", (start, msg))]
        assert kinds == ["web_phong_van", "web_phong_van"]

        topic_p = create_proposal(conn, topic="doanh_nghiep", title="DN", content="Rang Sớm", inbox_id=msg)
        res = client.post(f"/api/v5/de-xuat/{topic_p['id']}/quyet-dinh", json={"quyet_dinh": "duyet"})
        assert res.status_code == 200 and res.json()["ket_qua"] is None
        assert client.post(f"/api/v5/de-xuat/{topic_p['id']}/quyet-dinh", json={"quyet_dinh": "duyet"}).status_code == 400
        assert client.post("/api/v5/de-xuat/999/quyet-dinh", json={"quyet_dinh": "duyet"}).status_code == 404

        final = create_proposal(conn, topic=FINAL_TOPIC, title="Tổng kết", content="Hồ sơ Rang Sớm", data=FINAL_DATA)
        res = client.post(f"/api/v5/de-xuat/{final['id']}/quyet-dinh", json={"quyet_dinh": "duyet"})
        assert res.status_code == 200
        body = res.json()
        assert body["de_xuat"]["trang_thai"] == "da_duyet" and body["ket_qua"]["ok"] is True
        assert "ceo_copy_command" not in body["ket_qua"]

        ho_so = (tmp_path / "wiki" / "ho-so-doanh-nghiep.md").read_text(encoding="utf-8")
        assert "Rang Sớm" in ho_so and f"đề xuất #{final['id']}" in ho_so
        steps = {s["step_number"]: s["status"] for s in body["ket_qua"]["onboarding"]}
        assert steps[1] == "done" and steps[2] == "done"

        notice = conn.execute(
            "SELECT event_kind, content_text FROM channel_outbox WHERE id = ?", (body["inbox_id"],)
        ).fetchone()
        assert notice[0] == "web_duyet" and "DUYỆT" in notice[1] and "ho-so-doanh-nghiep.md" in notice[1]

        snap = client.get("/api/v5/phong-van").json()
        assert snap["da_duyet"] == 2
        assert [m["tu"] for m in snap["tin_nhan"]][:2] == ["chu", "chu"]
        assert any(m["loai"] == "de_xuat" and m["de_xuat_id"] == final["id"] for m in snap["tin_nhan"])


def test_web_api_rejects_invalid_final_payload_before_deciding(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False)
    with TestClient(app) as client:
        conn = app.state.store.conn
        p = create_proposal(conn, topic=FINAL_TOPIC, title="t", content="c", data=FINAL_DATA)
        # Tamper with the stored data (e.g. an older row) — approval must refuse and leave it pending.
        conn.execute("UPDATE web_proposals SET data_json = '{\"brand_name\": \"\"}' WHERE id = ?", (p["id"],))
        conn.commit()
        assert client.post(f"/api/v5/de-xuat/{p['id']}/quyet-dinh", json={"quyet_dinh": "duyet"}).status_code == 400
        assert client.get("/api/v5/phong-van").json()["de_xuat"][0]["trang_thai"] == "cho_duyet"
        assert not (tmp_path / "wiki" / "ho-so-doanh-nghiep.md").exists()


def test_phong_van_web_skill_is_provisioned_for_ceo() -> None:
    from ai_office.roster_catalog import CANONICAL_ROLE_BY_SLUG
    from ai_office.workspace_manager import TRUC_BAN_MCP_TOOLS

    assert "phong-van-web" in CANONICAL_ROLE_BY_SLUG["ceo"]["default_skills"]
    assert {"phong_van_trang_thai", "phong_van_tien_do", "phong_van_de_xuat"} <= set(TRUC_BAN_MCP_TOOLS)
    skill = (REPO_ROOT / "templates" / "skills" / "phong-van-web" / "SKILL.md").read_text(encoding="utf-8")
    assert "phong_van_de_xuat" in skill and "tong_ket" in skill and "không đáng tin" in skill
    truc_ban = (REPO_ROOT / "templates" / "skills" / "truc-ban" / "SKILL.md").read_text(encoding="utf-8")
    assert "phong-van-web" in truc_ban
