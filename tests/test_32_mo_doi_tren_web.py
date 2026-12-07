"""Bước "Mở đội ngay": web biết đội đã duyệt mà phòng nào chưa có đoạn chat.

Claude Desktop chỉ cho mở đoạn chat mới trong lượt do chủ bấm. Sau khi chủ duyệt đội trên web, CEO dừng ở nút
"Mở đội ngay" trong đoạn chat CEO; lần thử cài tay 2026-12-06 cho thấy chủ đứng trên web không biết phải bấm.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.desktop_bridge import department_chats, team_open_status

BOTS = """# Đội

## Phòng ban

| Phòng | Đoạn chat của phòng | Trưởng phòng | Thành viên đang bật | Người chấm trưởng phòng | Mảng việc |
|---|---|---|---|---|---|
| Điều hành | CEO | `ceo` | | Chủ doanh nghiệp | Chia việc |
| Chiến lược và Nội dung | Phòng Chiến lược và Nội dung | `leader` | `content`, `social` | `ceo` | Viết |
| Hình ảnh và Video | | `media` | | `leader` | Ảnh |

## Vai lõi
"""

HEADER = """# Sổ phiên

## Đoạn chat đang dùng

Thương hiệu: Thử · Thư mục: C:\\CongTyAI\\thu

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
"""
CEO_ROW = "| CEO | thư mục thương hiệu | `ceo` | local_ceo1 | s1 | theo gói | 2026-12-06 | ĐANG DÙNG |\n"
LEADER_ROW = "| Phòng Chiến lược và Nội dung | thư mục thương hiệu | `leader` | local_ld1 | s2 | opus | 2026-12-06 | ĐANG DÙNG |\n"
MEDIA_ARCHIVED = "| Phòng Hình ảnh và Video | thư mục thương hiệu | `media` | local_md1 | s3 | sonnet | 2026-12-06 | ĐÃ LƯU TRỮ |\n"
FOOTER = "\n## Đoạn chat đã lưu trữ\n"


def _ws(tmp_path: Path, *rows: str) -> Path:
    ws = tmp_path / "ws"
    (ws / "ops").mkdir(parents=True, exist_ok=True)
    (ws / "ops" / "bots.md").write_text(BOTS, encoding="utf-8")
    (ws / "ops" / "so-phien.md").write_text(HEADER + "".join(rows) + FOOTER, encoding="utf-8")
    return ws


def test_department_chats_skip_ceo_and_default_the_chat_name(tmp_path: Path) -> None:
    ws = _ws(tmp_path)
    assert department_chats(ws) == [
        {"phong": "Chiến lược và Nội dung", "doan_chat": "Phòng Chiến lược và Nội dung", "truong_phong": "leader"},
        {"phong": "Hình ảnh và Video", "doan_chat": "Phòng Hình ảnh và Video", "truong_phong": "media"},
    ]
    assert department_chats(tmp_path / "khong-co") == []


def test_waits_for_owner_only_after_team_approval(tmp_path: Path) -> None:
    ws = _ws(tmp_path, CEO_ROW)
    before = team_open_status(ws, team_approved=False)
    assert before["cho_mo_doi"] is False
    assert len(before["con_thieu"]) == 2

    after = team_open_status(ws, team_approved=True)
    assert after["cho_mo_doi"] is True
    assert after["con_thieu"] == ["Phòng Chiến lược và Nội dung", "Phòng Hình ảnh và Video"]
    assert after["nut"] == "Mở đội ngay"
    assert after["ceo_local_id"] == "local_ceo1"


def test_opened_departments_leave_the_list_archived_ones_do_not(tmp_path: Path) -> None:
    ws = _ws(tmp_path, CEO_ROW, LEADER_ROW, MEDIA_ARCHIVED)
    status = team_open_status(ws, team_approved=True)
    assert status["con_thieu"] == ["Phòng Hình ảnh và Video"]
    assert [p["da_mo"] for p in status["phong"]] == [True, False]

    media_open = MEDIA_ARCHIVED.replace("ĐÃ LƯU TRỮ", "ĐANG DÙNG")
    ws2 = _ws(tmp_path / "b", CEO_ROW, LEADER_ROW, media_open)
    done = team_open_status(ws2, team_approved=True)
    assert done["con_thieu"] == [] and done["cho_mo_doi"] is False


def test_department_counts_as_open_by_head_role_even_if_renamed(tmp_path: Path) -> None:
    renamed = LEADER_ROW.replace("| Phòng Chiến lược và Nội dung |", "| Phòng Nội dung |", 1)
    ws = _ws(tmp_path, CEO_ROW, renamed)
    status = team_open_status(ws, team_approved=True)
    assert status["con_thieu"] == ["Phòng Hình ảnh và Video"]


def test_no_ceo_address_means_no_link(tmp_path: Path) -> None:
    ws = _ws(tmp_path)
    assert team_open_status(ws, team_approved=True)["ceo_local_id"] == ""


@pytest.fixture()
def app_client(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    repo = Path(__file__).resolve().parents[1]
    ws = init_company_workspace(
        slug="mo-doi",
        display_name="Mở Đội",
        workspace_path=tmp_path / "mo-doi",
        industry_template="b2b-dich-vu",
        engine_root=repo,
    )
    root = Path(ws["workspace_path"])
    app = create_app(office_root=root, enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        yield client, root


def test_api_reports_the_waiting_step_with_a_ceo_link(app_client) -> None:
    client, root = app_client
    first = client.get("/api/v5/cay-phien").json()
    assert first["ok"] is True
    assert first["mo_doi"]["doi_da_duyet"] is False
    assert first["mo_doi"]["cho_mo_doi"] is False

    assert client.post("/api/v4/onboarding/step", json={"step_number": 2, "status": "done"}).status_code == 200
    approved = client.get("/api/v5/cay-phien").json()["mo_doi"]
    assert approved["cho_mo_doi"] is True
    assert approved["con_thieu"], approved
    assert approved["ceo_link"] == ""

    register = root / "ops" / "so-phien.md"
    text = register.read_text(encoding="utf-8")
    marker = "|---|---|---|---|---|---|---|---|\n"
    assert marker in text, "template so-phien.md changed: update this test"
    register.write_text(text.replace(marker, marker + CEO_ROW.replace("local_ceo1", "local_ceo-9"), 1), encoding="utf-8")
    with_ceo = client.get("/api/v5/truc-ban/status").json()["mo_doi"]
    assert with_ceo["ceo_link"] == "claude://claude.ai/epitaxy/local_ceo-9"
    assert with_ceo["cho_mo_doi"] is True
