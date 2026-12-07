"""Lịch sử trò chuyện chủ ↔ CEO (docs/24): phân trang con trỏ trên hai bảng, không sót không lặp."""

from __future__ import annotations

import sqlite3
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office.channel_outbox import enqueue_channel_notification
from ai_office.desktop_bridge import (
    conversation_page,
    enqueue_web_instruction,
    ensure_desktop_bridge_schema,
    post_reply,
)


def _conn(tmp_path: Path) -> sqlite3.Connection:
    conn = sqlite3.connect(str(tmp_path / "hoi-thoai.db"))
    conn.row_factory = sqlite3.Row
    ensure_desktop_bridge_schema(conn)
    return conn


def _seed(conn: sqlite3.Connection, events: list[tuple[str, str, int]]) -> list[str]:
    """events: (side, text, minute). side "o" = owner instruction, "r" = CEO reply. Returns keys in time order."""
    keys: list[tuple[int, str]] = []
    for side, text, minute in events:
        ts_o = f"2026-12-06T10:{minute:02d}:00+00:00"
        ts_r = f"2026-12-06T10:{minute:02d}:00Z"  # replies are stamped with Z: merging must not compare strings
        if side == "o":
            oid = enqueue_web_instruction(conn, text)
            conn.execute("UPDATE channel_outbox SET created_at = ? WHERE id = ?", (ts_o, oid))
            keys.append((minute, f"o:{oid}"))
        else:
            rid = post_reply(conn, content=text)
            conn.execute("UPDATE desktop_replies SET created_at = ? WHERE id = ?", (ts_r, rid))
            keys.append((minute, f"r:{rid}"))
    conn.commit()
    return [k for _, k in sorted(keys)]


def _walk_back(conn: sqlite3.Connection, size: int) -> tuple[list[str], int]:
    page = conversation_page(conn, limit=size)
    seen = [m["khoa"] for m in page["tin"]]
    pages = 1
    while page["con_cu"]:
        cur = page["con_tro"]
        page = conversation_page(conn, truoc_o=cur["truoc_o"], truoc_r=cur["truoc_r"], limit=size)
        assert len(page["tin"]) <= size
        seen = [m["khoa"] for m in page["tin"]] + seen
        pages += 1
        assert pages < 50
    return seen, pages


def test_empty_conversation(tmp_path: Path) -> None:
    page = conversation_page(_conn(tmp_path))
    assert page["tin"] == [] and page["con_cu"] is False
    assert page["con_tro"]["sau_o"] == 0 and page["con_tro"]["sau_r"] == 0


@pytest.mark.parametrize("size", [1, 4, 10, 30])
def test_walking_back_returns_everything_once_in_time_order(tmp_path: Path, size: int) -> None:
    conn = _conn(tmp_path)
    events = [("o" if i % 3 != 2 else "r", f"tin {i}", i) for i in range(25)]
    expected = _seed(conn, events)
    seen, _pages = _walk_back(conn, size)
    assert seen == expected


def test_one_table_far_newer_than_the_other(tmp_path: Path) -> None:
    conn = _conn(tmp_path)
    expected = _seed(conn, [("o", f"lệnh {i}", i) for i in range(12)] + [("r", f"trả lời {i}", 30 + i) for i in range(7)])
    first = conversation_page(conn, limit=5)
    assert [m["nguon"] for m in first["tin"]] == ["ceo"] * 5
    assert first["con_tro"]["truoc_o"] is None  # no instruction shown yet: the next page starts from the newest one
    seen, _ = _walk_back(conn, 5)
    assert seen == expected


def test_newer_poll_and_delivery_refresh(tmp_path: Path) -> None:
    conn = _conn(tmp_path)
    _seed(conn, [("o", "a", 1), ("r", "b", 2)])
    first = conversation_page(conn)
    cur = first["con_tro"]

    later = _seed(conn, [("o", "Báo cáo hôm nay cho tôi", 5), ("r", "Đã nhận, đang tổng hợp.", 6)])
    newer = conversation_page(conn, sau_o=cur["sau_o"], sau_r=cur["sau_r"])
    assert [m["khoa"] for m in newer["tin"]] == later
    assert newer["con_moi"] is False
    owner = newer["tin"][0]
    assert owner["nguon"] == "chu" and owner["loai"] == "web_chi_dao" and owner["da_nhan_luc"] is None

    conn.execute("UPDATE channel_outbox SET delivered_at = '2026-12-06T10:05:30+00:00' WHERE id = ?", (owner["id"],))
    conn.commit()
    again = conversation_page(conn, sau_o=owner["id"] - 1, sau_r=newer["con_tro"]["sau_r"])
    assert [m["khoa"] for m in again["tin"]] == [owner["khoa"]]
    assert again["tin"][0]["da_nhan_luc"] == "2026-12-06T10:05:30+00:00"


def test_newer_poll_is_paged_too(tmp_path: Path) -> None:
    conn = _conn(tmp_path)
    keys = _seed(conn, [("o", f"x{i}", i) for i in range(7)])
    page = conversation_page(conn, sau_o=0, sau_r=0, limit=3)
    got = [m["khoa"] for m in page["tin"]]
    while page["con_moi"]:
        page = conversation_page(conn, sau_o=page["con_tro"]["sau_o"], sau_r=page["con_tro"]["sau_r"], limit=3)
        got += [m["khoa"] for m in page["tin"]]
    assert got == keys


def test_message_sources(tmp_path: Path) -> None:
    conn = _conn(tmp_path)
    enqueue_web_instruction(conn, "Câu phỏng vấn", kind="phong_van")
    enqueue_channel_notification(conn, event_kind="wiki_approved", content_text="[WEB-CRM] Trang wiki đã duyệt", target_role="ceo")
    enqueue_channel_notification(conn, event_kind="web_chi_dao", content_text="việc của phòng khác", target_role="leader")
    post_reply(conn, content="Xong", kind="hoan_tat")
    tin = conversation_page(conn)["tin"]
    assert [(m["nguon"], m["loai"]) for m in tin] == [
        ("chu", "web_phong_van"),
        ("he_thong", "wiki_approved"),
        ("ceo", "hoan_tat"),
    ]


def test_api_sends_to_the_duty_queue_and_reads_it_back(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates").mkdir(parents=True)
    ws = init_company_workspace(
        slug="ht", display_name="HT", workspace_path=tmp_path / "ht", industry_template="b2b-dich-vu", engine_root=eng
    )
    app = create_app(office_root=Path(ws["workspace_path"]), enable_neural=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        sent = client.post("/api/v5/truc-ban/lenh", json={"noi_dung": "Báo cáo hôm nay cho tôi", "loai": "chi_dao"})
        assert sent.status_code == 200 and sent.json()["ok"] is True
        page = client.get("/api/v5/truc-ban/hoi-thoai").json()
        assert page["ok"] is True
        assert [(m["nguon"], m["noi_dung"]) for m in page["tin"]] == [("chu", "Báo cáo hôm nay cho tôi")]
        assert page["con_cu"] is False
        assert "online" in page["truc_ban"]
        assert client.get("/api/v5/truc-ban/hoi-thoai", params={"gioi_han": 0}).json()["ok"] is True
