"""Cây đoạn chat Claude Desktop + tự mở đoạn chat CEO khi tạo công ty (docs/21, giai đoạn 3)."""
from __future__ import annotations

from pathlib import Path
import sqlite3

import pytest

from ai_office.desktop_bridge import (
    SESSION_HEARTBEAT_ROLE,
    TRUC_BAN_ROLE,
    bridge_status,
    full_session_tree,
    list_instructions,
    new_company_session_instruction,
    parse_session_register,
    read_truc_ban_state,
    register_session,
    start_duty,
    touch_heartbeat,
)
from ai_office.hooks import truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore

REPO_ROOT = Path(__file__).resolve().parents[1]

REGISTER = """# Sổ phiên

## Đoạn chat đang dùng

Thương hiệu: Trà Việt · Thư mục: C:\\CongTyAI\\tra-viet

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | local_ceo | uuid-ceo | theo gói | 2026-12-05 | ĐANG DÙNG |
| Phòng Chiến lược và Nội dung | thư mục thương hiệu | `leader` | local_phong | uuid-phong | opus | 2026-12-05 | ĐANG DÙNG |
| Nghiên cứu | Phòng Chiến lược và Nội dung | `nghien-cuu` | local_nc | chưa có dữ liệu | sonnet | 2026-12-05 | ĐANG DÙNG |
| Content cũ | Phòng Chiến lược và Nội dung | `content` | local_old | uuid-old | sonnet | 2026-11-01 | LƯU TRỮ |

## Đoạn chat đã lưu trữ

| Đoạn chat | Vai | Địa chỉ nhắn | Lưu trữ ngày | Lý do |
|---|---|---|---|---|
| Social | `social` | local_gone | 2026-11-02 | thay đoạn chat |
"""


@pytest.fixture()
def office(tmp_path: Path):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        yield store
    finally:
        store.close()


def _write_register(root: Path, text: str = REGISTER) -> None:
    (root / "ops").mkdir(parents=True, exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(text, encoding="utf-8")


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    return truc_ban_hook.process(data)


def _beat(conn: sqlite3.Connection, session_id: str) -> dict | None:
    row = conn.execute("SELECT role, state FROM desktop_heartbeat WHERE session_id = ?", (session_id,)).fetchone()
    return dict(row) if row else None


# --- sổ phiên → cây ----------------------------------------------------------


def test_parse_register_reads_active_table_only(tmp_path: Path) -> None:
    _write_register(tmp_path)
    reg = parse_session_register(tmp_path)
    assert reg["exists"] is True
    assert reg["thuong_hieu"] == "Trà Việt" and reg["thu_muc"] == "C:\\CongTyAI\\tra-viet"
    names = [r["ten"] for r in reg["rows"]]
    assert names == ["CEO", "Phòng Chiến lược và Nội dung", "Nghiên cứu", "Content cũ"]  # archive table ignored
    assert reg["rows"][0]["vai"] == "ceo" and reg["rows"][0]["local_id"] == "local_ceo"
    assert reg["rows"][2]["ma_phien"] == ""  # "chưa có dữ liệu" → blank


def test_parse_register_missing_or_template_file(tmp_path: Path) -> None:
    assert parse_session_register(tmp_path) == {"exists": False, "thuong_hieu": "", "thu_muc": "", "rows": []}
    template = (REPO_ROOT / "templates" / "ops" / "so-phien.md").read_text(encoding="utf-8")
    _write_register(tmp_path, template)
    reg = parse_session_register(tmp_path)
    assert reg["thuong_hieu"] == "" and [r["ten"] for r in reg["rows"]] == ["CEO"]
    assert reg["rows"][0]["local_id"] == "" and reg["rows"][0]["ma_phien"] == ""


def test_full_tree_nests_by_parent_and_merges_live_state(office: OfficeMemoryStore, tmp_path: Path) -> None:
    _write_register(tmp_path)
    db = office.db_path_str
    start_duty(tmp_path, "uuid-ceo")
    touch_heartbeat(db, session_id="uuid-ceo", role=TRUC_BAN_ROLE, state="cho_lenh")
    touch_heartbeat(db, session_id="uuid-phong", role=SESSION_HEARTBEAT_ROLE, state="dang_lam")
    # Member registered only through MCP `dang_ky_phien`, not yet in the register.
    register_session(office.conn, local_id="local_content", role_slug="content", title="Content", parent_local_id="local_phong")

    tree = full_session_tree(office.conn, tmp_path)
    assert tree["thuong_hieu"] == "Trà Việt" and tree["co_so_phien"] is True
    roots = tree["cay"]
    assert [n["ten"] for n in roots] == ["CEO", "Phòng Chiến lược và Nội dung"]
    ceo, phong = roots
    assert ceo["truc_ban"] is True and ceo["trang_thai"] == "cho_lenh"
    assert phong["truc_ban"] is False and phong["trang_thai"] == "dang_lam"
    kids = {c["ten"]: c for c in phong["children"]}
    assert set(kids) == {"Nghiên cứu", "Content"}  # archived "Content cũ" skipped
    assert kids["Nghiên cứu"]["trang_thai"] == "chua_ro"
    assert kids["Content"]["nguon"] == "dang_ky_phien"


def test_unfilled_ceo_row_shows_the_duty_session(office: OfficeMemoryStore, tmp_path: Path) -> None:
    template = (REPO_ROOT / "templates" / "ops" / "so-phien.md").read_text(encoding="utf-8")
    _write_register(tmp_path, template)
    assert full_session_tree(office.conn, tmp_path)["cay"][0]["truc_ban"] is False
    start_duty(tmp_path, "uuid-duty")
    touch_heartbeat(office.db_path_str, session_id="uuid-duty", role=TRUC_BAN_ROLE, state="cho_lenh")
    ceo = full_session_tree(office.conn, tmp_path)["cay"][0]
    assert ceo["truc_ban"] is True and ceo["trang_thai"] == "cho_lenh"


def test_full_tree_marks_long_busy_session_unknown(office: OfficeMemoryStore, tmp_path: Path) -> None:
    import datetime as dt

    _write_register(tmp_path)
    touch_heartbeat(office.db_path_str, session_id="uuid-phong", role=SESSION_HEARTBEAT_ROLE, state="dang_lam")
    later = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)
    tree = full_session_tree(office.conn, tmp_path, now=later)
    assert tree["cay"][1]["trang_thai"] == "chua_ro"


def test_full_tree_without_register_uses_registrations(office: OfficeMemoryStore, tmp_path: Path) -> None:
    register_session(office.conn, local_id="local_ceo", role_slug="ceo", title="CEO")
    tree = full_session_tree(office.conn, tmp_path)
    assert tree["co_so_phien"] is False and tree["thu_muc"] == str(tmp_path)
    assert [n["ten"] for n in tree["cay"]] == ["CEO"]


# --- hook: nhịp tim cho mọi đoạn chat ----------------------------------------


def test_hook_heartbeats_every_session_without_touching_duty(
    office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "M1", "prompt": "/nhan-vai Nghiên cứu"}, monkeypatch, tmp_path)
    assert _beat(office.conn, "M1") == {"role": SESSION_HEARTBEAT_ROLE, "state": "dang_lam"}
    assert bridge_status(office.conn)["online"] is False  # a department chat is not the Trực ban
    assert _hook({"hook_event_name": "Stop", "session_id": "M1"}, monkeypatch, tmp_path) == (0, "", "")
    assert _beat(office.conn, "M1") == {"role": SESSION_HEARTBEAT_ROLE, "state": "ranh"}

    # The duty session keeps its Trực ban role when the owner types to it directly.
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "/truc-ban"}, monkeypatch, tmp_path)
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "Tóm tắt hôm nay"}, monkeypatch, tmp_path)
    assert _beat(office.conn, "S1") == {"role": TRUC_BAN_ROLE, "state": "dang_lam"}
    assert read_truc_ban_state(tmp_path)["session_id"] == "S1"


def test_released_duty_reads_offline(office: OfficeMemoryStore, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "/truc-ban"}, monkeypatch, tmp_path)
    assert bridge_status(office.conn)["online"] is True
    _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S1", "prompt": "/truc-ban nghỉ"}, monkeypatch, tmp_path)
    assert bridge_status(office.conn)["online"] is False


# --- tạo công ty → mở đoạn chat CEO ------------------------------------------


def test_new_company_instruction_names_folder_and_steps() -> None:
    text = new_company_session_instruction(display_name="Nha Khoa Á Đông", workspace_path="C:\\CongTyAI\\nha-khoa", slug="nha-khoa")
    assert "Nha Khoa Á Đông" in text and "C:\\CongTyAI\\nha-khoa" in text
    assert 'prompt=\\"/truc-ban\\"' not in text and 'prompt="/truc-ban"' in text
    assert "detach_session" in text and "hoan_tat" in text and "Mở đoạn chat CEO cho công ty mới" in text
    # Lượt do hook đánh thức không được mở phiên: chủ bấm "Mở ngay" mới mở.
    assert "KHÔNG gọi start_session" in text and "Mở ngay" in text and "tien_do" in text


def _make_engine(base: Path) -> Path:
    eng = base / "engine"
    (eng / "templates" / "wiki").mkdir(parents=True, exist_ok=True)
    (eng / "templates" / "LUAT-CHUNG.md").write_text("# Luật chung\n", encoding="utf-8")
    return eng


def _create_app_for(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws_a = tmp_path / "workspaces" / "tra-viet"
    init_company_workspace(
        slug="tra-viet",
        display_name="Trà Việt",
        workspace_path=ws_a,
        industry_template="an-uong",
        engine_root=_make_engine(tmp_path),
    )
    return ws_a, create_app(office_root=ws_a, enable_neural=False, seed_if_empty=False)


def test_create_company_asks_online_truc_ban_to_open_ceo_chat(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    ws_a, app = _create_app_for(tmp_path, monkeypatch)
    old_db = ws_a / ".memory" / "office_brain.db"
    with TestClient(app) as client:
        touch_heartbeat(old_db, session_id="S1", role=TRUC_BAN_ROLE, state="cho_lenh")
        res = client.post("/api/v4/workspaces/create", json={"display_name": "Nha Khoa Á Đông", "industry_template": "dich-vu-dia-phuong"})
        assert res.status_code == 200
        body = res.json()
        new_ws = Path(body["workspace_path"])
        assert body["active_company"] == "nha-khoa-a-dong"
        ceo = body["ceo_session"]
        assert ceo["cach"] == "truc_ban" and ceo["inbox_id"] > 0 and ceo["thu_muc"] == str(new_ws)
        assert ceo["deeplink"].startswith("claude://code/new?folder=") and "%2Ftruc-ban" in ceo["deeplink"]
        # The new company's tree is served from its own folder.
        tree = client.get("/api/v5/cay-phien").json()
        assert tree["ok"] is True and tree["truc_ban"]["online"] is False

    conn = sqlite3.connect(old_db)
    conn.row_factory = sqlite3.Row
    try:
        queued = list_instructions(conn)
    finally:
        conn.close()
    assert queued[0]["kind"] == "web_he_thong"
    assert str(new_ws) in queued[0]["text"] and "Nha Khoa Á Đông" in queued[0]["text"]


def test_create_company_without_truc_ban_offers_deeplink(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    ws_a, app = _create_app_for(tmp_path, monkeypatch)
    with TestClient(app) as client:
        body = client.post("/api/v4/workspaces/create", json={"display_name": "Tiệm Bánh Mây", "industry_template": "an-uong"}).json()
        ceo = body["ceo_session"]
        assert ceo["cach"] == "thu_cong" and "inbox_id" not in ceo
        assert "Enter" in ceo["ghi_chu"]
    conn = sqlite3.connect(ws_a / ".memory" / "office_brain.db")
    conn.row_factory = sqlite3.Row
    try:
        assert list_instructions(conn) == []
    finally:
        conn.close()


def test_skills_cover_phase_three() -> None:
    truc_ban = (REPO_ROOT / "templates" / "skills" / "truc-ban" / "SKILL.md").read_text(encoding="utf-8")
    assert "Mở đoạn chat CEO cho công ty mới" in truc_ban and "mo_phien_cong_ty" in truc_ban
    assert "Tự ghi dòng CEO vào `ops/so-phien.md`" in truc_ban
    assert "chỉ cho mở phiên mới trong lượt do chủ khởi động" in truc_ban and "Mở ngay" in truc_ban
    mo_doan_chat = (REPO_ROOT / "templates" / "skills" / "mo-doan-chat" / "SKILL.md").read_text(encoding="utf-8")
    assert "Bỏ câu hỏi này" in mo_doan_chat and "tong_ket" in mo_doan_chat
    # A turn woken by the web or by another chat cannot open sessions (the app refuses): the team opens
    # in the owner's own turn, one click on "Mở đội ngay"; later a waiting chat is called by message.
    assert "Mở đội ngay" in mo_doan_chat and "Nhắn được ở mọi lượt, không cần chủ bấm" in mo_doan_chat
    phong_van = (REPO_ROOT / "templates" / "skills" / "phong-van-web" / "SKILL.md").read_text(encoding="utf-8")
    assert "Mở đội ngay" in phong_van and "**Không** gọi công cụ mở phiên ở lượt này" in phong_van
    assert "chỉ có đoạn chat CEO" in truc_ban and "Mở đội ngay" in truc_ban
