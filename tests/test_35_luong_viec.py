"""Luồng việc sống trên sơ đồ tổ chức: ai giao, nhắn, báo ai giữa các đoạn chat Claude Desktop, ai đang làm.

Lần cài tay 2026-12-07: đội làm việc qua tin nhắn giữa các đoạn chat, nhưng sơ đồ 2D chỉ đọc bảng việc nên chủ
không thấy việc chạy giữa CEO, trưởng phòng và thành viên.
"""

from __future__ import annotations

import datetime as dt
import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.desktop_bridge import enqueue_web_instruction, ensure_desktop_bridge_schema, post_reply, touch_heartbeat
from ai_office.hooks.office_hook import process_hook_event
from ai_office.work_flow import chat_roles, flow_feed, insert_flow_event, live_states, preview

BOTS = """# Đội

## Phòng ban

| Phòng | Đoạn chat của phòng | Trưởng phòng | Thành viên đang bật | Người chấm trưởng phòng | Mảng việc |
|---|---|---|---|---|---|
| Điều hành | CEO | `ceo` | | Chủ doanh nghiệp | Chia việc |
| Chiến lược và Nội dung | Phòng Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content` | `ceo` | Viết |
| Hình ảnh và Video | Phòng Hình ảnh và Video | `media` | | `leader` | Ảnh |

## Vai lõi

| Vai | Tên agent | Đoạn chat | Trạng thái | Phòng | Bộ não | Người chấm |
|---|---|---|---|---|---|---|
| CEO AI | `ceo` | CEO | BẬT | Điều hành | theo phiên | Chủ doanh nghiệp |
| Nghiên cứu | `nghien-cuu` | Nghiên cứu | BẬT | Chiến lược và Nội dung | opus | `leader` |
| Content | `content` | Content | BẬT | Chiến lược và Nội dung | sonnet | `leader` |
"""

SO_PHIEN = """# Sổ phiên

## Đoạn chat đang dùng

Thương hiệu: Thử · Thư mục: {root}

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | local_ceo-0001 | sid-ceo | theo gói | 2026-12-06 | ĐANG DÙNG |
| Phòng Chiến lược và Nội dung | thư mục thương hiệu | `leader` | local_ld-00002 | sid-leader | opus | 2026-12-06 | ĐANG DÙNG |
| Nghiên cứu | Phòng Chiến lược và Nội dung | `nghien-cuu` | local_nc-00003 | sid-nc | opus | 2026-12-06 | ĐANG DÙNG |
| Content | Phòng Chiến lược và Nội dung | `content` | local_old-0004 | sid-old | sonnet | 2026-12-05 | ĐÃ LƯU TRỮ |

## Đoạn chat đã lưu trữ
"""


@pytest.fixture(autouse=True)
def _no_live_push(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")  # hooks must not poke the office running on this machine


@pytest.fixture()
def company(tmp_path: Path) -> Path:
    root = tmp_path / "cong-ty"
    (root / "ops").mkdir(parents=True)
    (root / ".memory").mkdir()
    (root / "ops" / "bots.md").write_text(BOTS, encoding="utf-8")
    (root / "ops" / "so-phien.md").write_text(SO_PHIEN.format(root=root), encoding="utf-8")
    sqlite3.connect(str(root / ".memory" / "office_brain.db")).close()
    return root


def _conn(root: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(root / ".memory" / "office_brain.db"))
    conn.row_factory = sqlite3.Row
    ensure_desktop_bridge_schema(conn)
    return conn


def _hook(root: Path, event: str, **fields) -> dict | None:
    return process_hook_event({"hook_event_name": event, **fields}, root)


def _route(feed: dict) -> list[tuple[str, str, str]]:
    return [(e["loai"], e["tu"]["vai"], e["den"]["vai"]) for e in feed["su_kien"]]


def test_roles_are_resolved_from_the_session_register_when_read(company: Path) -> None:
    conn = _conn(company)
    # Written before the member chat had its row: the register is read at read time, not write time.
    insert_flow_event(conn, loai="nhan_tin", tu_phien="sid-leader", den_phien="local_nc-00003", noi_dung="Nhận phiếu")
    insert_flow_event(conn, loai="nhan_tin", tu_phien="sid-nc", den_phien="local_ld-00002", noi_dung="Xong phiếu")
    insert_flow_event(conn, loai="nhan_tin", tu_phien="sid-la", den_phien="local_la-99999")
    feed = flow_feed(conn, company)
    assert _route(feed) == [
        ("nhan_tin", "leader", "nghien-cuu"),
        ("nhan_tin", "nghien-cuu", "leader"),
        ("nhan_tin", "", ""),  # a chat the register does not know is kept, the web just cannot place it
    ]
    assert feed["su_kien"][0]["tu"]["ten"] == "Phòng Chiến lược và Nội dung"
    assert feed["con_tro"] == feed["moi_nhat"] == feed["su_kien"][-1]["id"]


def test_feed_pages_forward_from_the_cursor(company: Path) -> None:
    conn = _conn(company)
    ids = [insert_flow_event(conn, loai="giao_tac_vu", tu_vai="leader", den_vai="content", noi_dung=f"b{i}") for i in range(7)]
    first = flow_feed(conn, company, limit=3)
    assert [e["id"] for e in first["su_kien"]] == ids[-3:]  # newest steps first time, oldest of them first
    assert flow_feed(conn, company, sau=first["con_tro"])["su_kien"] == []
    assert flow_feed(conn, company, sau=first["con_tro"])["con_tro"] == first["con_tro"]
    page = flow_feed(conn, company, sau=ids[1], limit=2)
    assert [e["id"] for e in page["su_kien"]] == ids[2:4] and page["con_tro"] == ids[3]
    # A cursor from another database (company switched): the cursor falls back to the newest step.
    assert flow_feed(conn, company, sau=ids[-1] + 50)["con_tro"] == ids[-1]


def test_owner_and_ceo_messages_are_steps(company: Path) -> None:
    conn = _conn(company)
    enqueue_web_instruction(conn, "Làm bài giới thiệu sản phẩm mới")
    enqueue_web_instruction(conn, "Mở đoạn chat công ty mới", kind="he_thong")  # system, not the owner
    post_reply(conn, content="Đã giao Phòng Chiến lược", session_id="sid-ceo")
    feed = flow_feed(conn, company)
    assert _route(feed) == [("chu_giao", "chu", "ceo"), ("bao_chu", "ceo", "chu")]
    assert feed["su_kien"][0]["tu"]["ten"] == "Chủ doanh nghiệp"
    assert feed["su_kien"][0]["noi_dung"] == "Làm bài giới thiệu sản phẩm mới"


def test_preview_is_short_and_single_line() -> None:
    text = preview("dòng 1\n\n   dòng 2 " + "x" * 400)
    assert "\n" not in text and len(text) == 160 and text.endswith("…")


def test_live_state_per_role(company: Path) -> None:
    conn = _conn(company)
    db = company / ".memory" / "office_brain.db"
    touch_heartbeat(db, session_id="sid-leader", role="phien", state="dang_lam")
    touch_heartbeat(db, session_id="sid-nc", role="phien", state="ranh")
    touch_heartbeat(db, session_id="sid-old", role="phien", state="dang_lam")  # archived chat
    states = live_states(conn, company)
    assert states["leader"]["trang_thai"] == "dang_lam" and states["leader"]["local_id"] == "local_ld-00002"
    assert states["nghien-cuu"]["trang_thai"] == "ranh"
    assert states["ceo"]["trang_thai"] == "chua_ro"
    assert "content" not in states
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=2)
    assert live_states(conn, company, now=later)["leader"]["trang_thai"] == "chua_ro"  # a turn that never ended


def test_chat_titles_map_to_roles(company: Path) -> None:
    roles = chat_roles(company)
    assert roles["ceo"] == "ceo"
    assert roles["phòng chiến lược và nội dung"] == "leader"
    assert roles["nghiên cứu"] == "nghien-cuu"


def test_hook_records_team_messages_only_inside_the_company(company: Path) -> None:
    _hook(company, "PreToolUse", session_id="sid-leader", tool_name="SendMessage",
          tool_input={"to": "local_nc-00003", "message": "Phiếu 261207-02: nghiên cứu đối thủ"})
    _hook(company, "PreToolUse", session_id="sid-nc", tool_name="mcp__ccd_session_mgmt__send_message",
          tool_input={"session_id": "local_ld-00002", "message": "Xong 261207-02"})
    _hook(company, "PreToolUse", session_id="sid-leader", tool_name="SendMessage",
          tool_input={"to": "local_ngoai-99999", "message": "x"})  # another company's chat: the app asks, no step
    feed = flow_feed(_conn(company), company)
    assert _route(feed) == [("nhan_tin", "leader", "nghien-cuu"), ("nhan_tin", "nghien-cuu", "leader")]
    assert [e["ma_phieu"] for e in feed["su_kien"]] == ["261207-02", "261207-02"]


def test_hook_records_tasks_for_team_roles_only(company: Path) -> None:
    _hook(company, "PreToolUse", session_id="sid-leader", tool_name="Agent",
          tool_input={"subagent_type": "nghien-cuu", "description": "Nghiên cứu đối thủ 261207-03"})
    _hook(company, "PreToolUse", session_id="sid-leader", tool_name="Agent",
          tool_input={"subagent_type": "Explore", "description": "tìm file"})
    _hook(company, "SubagentStop", session_id="sid-leader", agent_id="a1", agent_type="nghien-cuu")
    _hook(company, "SubagentStop", session_id="sid-leader", agent_id="a2", agent_type="Explore")
    _hook(company, "SubagentStop", session_id="sid-leader", agent_id="a3")
    feed = flow_feed(_conn(company), company)
    assert _route(feed) == [("giao_tac_vu", "leader", "nghien-cuu"), ("xong_tac_vu", "nghien-cuu", "leader")]
    assert feed["su_kien"][0]["ma_phieu"] == "261207-03"


def test_hook_records_a_chat_opened_by_a_chat(company: Path) -> None:
    _hook(company, "PostToolUse", session_id="sid-ceo", tool_name="mcp__ccd_session__start_session",
          tool_input={"title": "Phòng Hình ảnh và Video"},
          tool_response={"content": [{"type": "text", "text": "Started session local_4f1c2a9e-1111 (name: media)"}]})
    _hook(company, "PostToolUse", session_id="sid-ceo", tool_name="mcp__ccd_session__start_session",
          tool_input={"title": "Phòng Hình ảnh và Video"}, tool_response={"content": "refused"})  # nothing opened
    feed = flow_feed(_conn(company), company)
    assert _route(feed) == [("mo_phien", "ceo", "media")]
    assert feed["su_kien"][0]["noi_dung"] == "Phòng Hình ảnh và Video"


def test_hook_without_a_company_database_writes_nothing(tmp_path: Path) -> None:
    root = tmp_path / "trong"
    (root / "ops").mkdir(parents=True)
    _hook(root, "SubagentStop", session_id="s", agent_id="a", agent_type="ceo")
    assert not (root / ".memory" / "office_brain.db").exists()


def test_api_returns_steps_and_live_states(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = init_company_workspace(
        slug="lv", display_name="LV", workspace_path=tmp_path / "lv", industry_template="b2b-dich-vu", engine_root=eng
    )
    app = create_app(office_root=Path(ws["workspace_path"]), enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        client.post("/api/v5/truc-ban/lenh", json={"noi_dung": "Viết bài ra mắt", "loai": "chi_dao"})
        body = client.get("/api/v5/luong-viec").json()
        assert body["ok"] is True and isinstance(body["trang_thai"], dict)
        assert [(e["loai"], e["tu"]["vai"], e["den"]["vai"]) for e in body["su_kien"]] == [("chu_giao", "chu", "ceo")]
        again = client.get("/api/v5/luong-viec", params={"sau": body["con_tro"]}).json()
        assert again["su_kien"] == [] and again["con_tro"] == body["con_tro"]
        assert client.get("/api/v5/luong-viec", params={"gioi_han": 0}).json()["ok"] is True
