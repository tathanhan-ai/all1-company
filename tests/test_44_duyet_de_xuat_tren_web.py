"""Bấm "Duyệt ngay" trên web phải ghi được phán quyết (2026-12-08: "phần này bấm duyệt nhưng không được").

DEC-261207-14I chờ duyệt trong ops/DECISIONS.md, phiếu 261207-14i gắn với nó đang ở `review` (không phải
`awaiting_ceo`). Máy chủ coi đó là "đã xử lý", trả ok mà không ghi gì, nên thẻ cứ "Chờ bạn duyệt".
"""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient


def test_a_pending_decision_is_written_even_when_its_ticket_is_not_awaiting_ceo(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as client:
        task = app.state.ops.create_delegated_task(
            title="Vẽ lại 5 hình video ND-01", assignee_slug="media", delegated_by="ceo", ticket_type="le",
            requires_ceo_approval=True,
        )
        code = task["task_code"]
        assert client.post(
            "/api/decisions/enqueue",
            json={"decision_id": "DEC-261207-14I", "department": "creative", "proposal": f"[{code}] Vẽ lại 5 hình"},
        ).status_code == 200
        # The ticket is linked to the decision but sits in `review` (synced from its markdown file).
        app.state.store.conn.execute(
            "UPDATE office_tasks SET decision_id = ?, status = 'review' WHERE task_code = ?", ("DEC-261207-14i", code)
        )
        app.state.store.conn.commit()

        def state() -> str:
            rows = client.get("/api/decisions").json()["decisions"]
            return next(d["state"] for d in rows if d["decision_id"].upper() == "DEC-261207-14I")

        assert state() == "pending"
        r = client.post(
            "/api/decisions/verdict",
            json={"decision_id": "DEC-261207-14I", "action": "approve", "actor_name": "CEO", "note": "ok", "nguon": "web"},
        )
        assert r.status_code == 200 and r.json().get("idempotent_noop") is not True
        assert state() != "pending"  # the card leaves "Chờ bạn duyệt"
        decisions = (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8")
        assert "DEC-261207-14I" in decisions and "Chờ CEO duyệt" not in decisions.split("DEC-261207-14I", 1)[1].split("\n", 1)[0]

        # Deciding again is the no-op (the decision now carries a verdict), and changes nothing.
        again = client.post(
            "/api/decisions/verdict", json={"decision_id": "DEC-261207-14I", "action": "reject", "actor_name": "CEO"}
        )
        assert again.status_code == 200 and again.json()["idempotent_noop"] is True
        assert (ws / "ops" / "DECISIONS.md").read_text(encoding="utf-8") == decisions
