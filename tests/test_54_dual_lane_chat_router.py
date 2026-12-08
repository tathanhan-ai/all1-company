"""Kiểm thử kho luồng chat (chat_router phần lưu trữ)."""
from __future__ import annotations

import sqlite3
import unicodedata
from pathlib import Path

import pytest

from ai_office import chat_router as cr
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine


@pytest.fixture()
def conn(tmp_path: Path):
    c = sqlite3.connect(tmp_path / "b.db")
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA journal_mode=WAL")
    cr.ensure_chat_schema(c)
    yield c
    c.close()


@pytest.fixture()
def real_task(tmp_path: Path):
    """Tạo phiếu thật trong một DB riêng, trả (conn, task)."""
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    ops.submit_six_line_goal(
        muc_tieu="Ra 3 video ngắn thử nghiệm",
        han="3 ngày",
        ngan_sach_vnd=500_000,
        rang_buoc="Không hứa thu nhập",
        xong_khi="Đạt 8/10",
        can_toi_duyet="Kịch bản cuối",
        preset_type="core_6_video_chain",
    )
    store.conn.row_factory = sqlite3.Row
    cr.ensure_chat_schema(store.conn)
    row = store.conn.execute("SELECT task_code, title, assignee_slug FROM office_tasks").fetchone()
    assert row is not None
    yield store.conn, dict(row)
    store.conn.close()


def test_schema_idempotent(conn):
    cr.ensure_chat_schema(conn)
    cr.ensure_chat_schema(conn)
    names = {r[0] for r in conn.execute("SELECT name FROM sqlite_master")}
    assert {"chat_threads", "chat_messages", "chat_inbox_links"} <= names
    assert "idx_chat_messages_thread" in names


def test_parse_thread_key():
    assert cr.parse_thread_key("agent:noi-dung") == ("agent", "noi-dung")
    assert cr.parse_thread_key("issue:T-01.2") == ("issue", "T-01.2")
    for bad in ["agent:", "agent:../x", "agent:CEO", "issue:A B", "foo:bar", "",
                "agent:ceo\n", "issue:T1\n"]:
        with pytest.raises(ValueError):
            cr.parse_thread_key(bad)


def test_issue_thread_takes_assignee_and_title(real_task):
    conn, task = real_task
    th = cr.ensure_thread(conn, f"issue:{task['task_code']}")
    assert th["role_slug"] == task["assignee_slug"]
    assert th["title"] == task["title"]
    assert th["task_code"] == task["task_code"]
    ghost = cr.ensure_thread(conn, "issue:KHONG-CO")
    assert ghost["role_slug"] == "ceo"
    assert ghost["title"] == "KHONG-CO"
    ag = cr.ensure_thread(conn, "agent:noi-dung")
    assert ag["role_slug"] == "noi-dung" and ag["title"] == "noi-dung"


def test_add_message_nfc_and_redacts_secret(conn):
    content = unicodedata.normalize("NFD", "Tiếng Việt") + " sk-ant-oat01-" + "a" * 30
    mid = cr.add_message(
        conn, "agent:ceo", sender_type="agent", sender_slug="ceo",
        content=content, meta={"input": "sk-ant-api03-" + "b" * 30},
    )
    msg = cr.list_messages(conn, "agent:ceo")["messages"][0]
    assert msg["id"] == mid
    assert unicodedata.is_normalized("NFC", msg["content"])
    assert "Tiếng Việt" in msg["content"]
    assert "«REDACTED_ANTHROPIC_TOKEN»" in msg["content"]
    assert "a" * 30 not in msg["content"]
    assert "b" * 30 not in str(msg["meta"])
    assert "REDACTED" in str(msg["meta"])


def test_add_message_rejects_bad_values_and_truncates(conn):
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="robot", content="x")
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content="x", kind="x")
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content="x", lane="y")
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content="   ")
    cr.add_message(conn, "agent:ceo", sender_type="owner", content="a" * 25000)
    msg = cr.list_messages(conn, "agent:ceo")["messages"][0]
    assert len(msg["content"]) == 20000


def test_unread_counts_non_owner_and_mark_read(conn):
    cr.add_message(conn, "agent:ceo", sender_type="owner", content="chào")
    cr.add_message(conn, "agent:ceo", sender_type="agent", sender_slug="ceo", content="một")
    cr.add_message(conn, "agent:ceo", sender_type="agent", sender_slug="ceo", content="hai")
    assert cr.get_thread(conn, "agent:ceo")["unread_count"] == 2
    cr.mark_read(conn, "agent:ceo")
    assert cr.get_thread(conn, "agent:ceo")["unread_count"] == 0


def test_keyset_paging(conn):
    ids = [
        cr.add_message(conn, "agent:ceo", sender_type="owner", content=f"tin {i}")
        for i in range(1, 51)
    ]
    page = cr.list_messages(conn, "agent:ceo")
    assert len(page["messages"]) == 40
    assert page["messages"][0]["id"] == ids[10]
    assert page["messages"][-1]["id"] == ids[49]
    assert page["has_more"] is True

    older = cr.list_messages(conn, "agent:ceo", before_id=ids[10])
    assert len(older["messages"]) == 10
    assert older["messages"][0]["id"] == ids[0]
    assert older["has_more"] is False

    newer = cr.list_messages(conn, "agent:ceo", after_id=ids[44])
    assert len(newer["messages"]) == 5
    assert newer["messages"][0]["id"] == ids[45]
    assert newer["has_more"] is False

    big = cr.list_messages(conn, "agent:ceo", limit=1000)
    assert len(big["messages"]) <= 200


def test_recent_context_last_8(conn):
    for i in range(1, 13):
        cr.add_message(conn, "agent:ceo", sender_type="owner", content=f"tin số {i}.")
    ctx = cr.recent_context(conn, "agent:ceo")
    assert ctx.startswith("Ngữ cảnh 8 tin gần nhất")
    assert "tin số 5." in ctx and "tin số 12." in ctx
    assert "tin số 4." not in ctx
    assert "Chủ: tin số 12." in ctx


def test_inbox_link_roundtrip(conn):
    cr.link_inbox(conn, 7, "issue:T1")
    assert cr.thread_for_inbox(conn, 7) == "issue:T1"
    assert cr.thread_for_inbox(conn, 8) is None


def test_public_thread_hides_session(conn):
    cr.ensure_thread(conn, "agent:ceo")
    cr.update_thread(conn, "agent:ceo", claude_session_id="abc")
    th = cr.get_thread(conn, "agent:ceo")
    assert th["claude_session_id"] == "abc"
    pub = cr.public_thread(th)
    assert "claude_session_id" not in pub
    assert pub["has_session"] is True
    cr.update_thread(conn, "agent:ceo", claude_session_id=None)
    assert cr.public_thread(cr.get_thread(conn, "agent:ceo"))["has_session"] is False
    with pytest.raises(ValueError):
        cr.update_thread(conn, "agent:ceo", run_status="bogus")


def test_issue_meta_and_virtual_thread(real_task):
    conn, task = real_task
    meta = cr.issue_meta(conn, task["task_code"])
    assert meta["task_code"] == task["task_code"]
    assert meta["peer_reviews"] == []
    assert cr.issue_meta(conn, "KHONG-CO") is None
    v = cr.virtual_thread("agent:ceo")
    assert v["run_status"] == "idle" and v["unread_count"] == 0 and v["has_session"] is False


def test_meta_is_nfc(conn):
    cr.add_message(
        conn, "agent:ceo", sender_type="owner", content="x",
        meta={"ghi_chu": unicodedata.normalize("NFD", "Tiếng Việt")},
    )
    row = conn.execute("SELECT meta_json FROM chat_messages").fetchone()
    assert unicodedata.is_normalized("NFC", row[0])
    assert "Tiếng Việt" in row[0]


def test_bad_key_creates_nothing(conn):
    with pytest.raises(ValueError):
        cr.add_message(conn, "agent:../x", sender_type="owner", content="x")
    assert conn.execute("SELECT COUNT(*) FROM chat_threads").fetchone()[0] == 0
    assert conn.execute("SELECT COUNT(*) FROM chat_messages").fetchone()[0] == 0
