"""Task 7b: chỉ cú bấm của chủ mới duyệt được.

Lõi :8080 không đòi xác thực nên phiên AI nào cũng gửi được "duyệt" thay chủ (sự cố web tự duyệt 07/12). Các đường ghi lời
duyệt của chủ đòi tiêu đề `X-VanPhong-Chu` đúng bằng mã web đứng riêng; chỉ proxy (khi yêu cầu có mã) và bot Telegram của chủ
mới gắn tiêu đề đó.
"""

from __future__ import annotations

import json
import urllib.request
from datetime import datetime
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai_office import so_duyet
from ai_office.bai_tuan import VN_TZ

SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
LOI = "Chỉ chủ shop bấm trên web mới duyệt được"
TUAN = "2026-12-14"
BAY_GIO = datetime(2026, 12, 15, 9, 0, tzinfo=VN_TZ)
BAI = {
    "ma_bai": "T1214-02",
    "gio_dang": "2026-12-16T11:30:00+07:00",
    "loai": "doi-thuong",
    "mau": "xanh",
    "vi_sao": "Chuyện thường ngày",
    "chu_thich": "Chào buổi sáng cả nhà.",
    "tep": [],
}


def _ws(tmp_path: Path) -> Path:
    ws = tmp_path / "ws"
    d = ws / "campaigns" / f"tuan-{TUAN}"
    d.mkdir(parents=True)
    (d / "lo-bai.json").write_text(json.dumps({"bai": [BAI]}, ensure_ascii=False), encoding="utf-8")
    return ws


@pytest.fixture()
def make_client(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: BAY_GIO)
    from ai_office.webapp.server import create_app

    opened: list[TestClient] = []

    def make(secret: str | None):
        app = create_app(
            office_root=_ws(tmp_path), enable_neural=False, seed_if_empty=False, roster_preset="modular_v5",
            chu_secret=secret,
        )
        tc = TestClient(app)
        tc.__enter__()
        opened.append(tc)
        return app, tc

    yield make
    for tc in opened:
        tc.__exit__(None, None, None)


def _ma_bam(tc) -> str:
    return tc.get("/api/v5/chu/tuan-nay", params={"tuan": TUAN}).json()["bai"][0]["ma_bam"]


# Mỗi dòng: (phương thức, đường, thân). Không có tiêu đề thì phải 403 dù thân hợp lệ hay không.
def _protected(ma_bam: str) -> list[tuple[str, str, dict]]:
    return [
        ("POST", "/api/v5/chu/bai/T1214-02", {"hanh_dong": "dong_y", "ma_bam": ma_bam, "tuan": TUAN}),
        ("POST", "/api/v5/chu/tam-dung", {"bat": True, "ly_do": "x"}),
        ("POST", "/api/decisions/verdict", {"decision_id": "D-1", "action": "approve"}),
        ("POST", "/api/v4/wiki/approve", {"page_name": "doi-thu.md"}),
        ("PUT", "/api/v4/wiki/page", {"page_name": "doi-thu.md", "content": "x", "approve_immediately": True}),
        ("POST", "/api/v4/questions/q-aaaaaa/answer", {"action": "answer", "answers": {}}),
        ("POST", "/api/v4/tasks/T-1/ceo-verdict", {"verdict": "approve"}),
        ("POST", "/api/v5/de-xuat/1/quyet-dinh", {"quyet_dinh": "duyet"}),
        ("POST", "/api/v4/skills/proposals/SP-1/verdict", {"action": "approve"}),
        ("POST", "/api/v4/onboarding/brand-survey", {}),
    ]


def test_every_owner_endpoint_is_403_without_the_header(make_client):
    _, tc = make_client(SECRET)
    for method, path, body in _protected(_ma_bam(tc)):
        r = tc.request(method, path, json=body)
        assert r.status_code == 403, (method, path, r.status_code)
        assert r.json()["detail"] == LOI
        r2 = tc.request(method, path, json=body, headers={"X-VanPhong-Chu": "sai"})
        assert r2.status_code == 403, (method, path)
        assert r2.json()["detail"] == LOI


def test_nothing_is_recorded_when_refused(make_client):
    app, tc = make_client(SECRET)
    r = tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": _ma_bam(tc), "tuan": TUAN})
    assert r.status_code == 403
    assert tc.get("/api/v5/chu/tuan-nay", params={"tuan": TUAN}).json()["bai"][0]["trang_thai"] == "cho"
    assert app.state.store.conn.execute("SELECT COUNT(*) FROM fanpage_approvals").fetchone()[0] == 0 if _has_table(app) else True


def _has_table(app) -> bool:
    return bool(
        app.state.store.conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'fanpage_approvals'").fetchone()
    )


def test_with_the_header_the_old_behaviour_is_kept(make_client):
    _, tc = make_client(SECRET)
    r = tc.post(
        "/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": _ma_bam(tc), "tuan": TUAN}, headers=HDR
    )
    assert r.status_code == 200 and r.json()["trang_thai"] == "dong_y"
    assert tc.post("/api/v5/chu/tam-dung", json={"bat": False}, headers=HDR).status_code == 200
    # Các đường khác qua được lớp chặn: lỗi là của nghiệp vụ (404/400), không phải 403.
    assert tc.post("/api/v4/wiki/approve", json={"page_name": "doi-thu.md"}, headers=HDR).status_code == 404
    assert tc.post("/api/v4/wiki/approve", json={"page_name": "invalid.md"}, headers=HDR).status_code == 400
    assert tc.post(
        "/api/v4/questions/q-aaaaaa/answer", json={"action": "answer", "answers": {}}, headers=HDR
    ).status_code == 404
    assert tc.post("/api/decisions/verdict", json={"decision_id": "D-9", "action": "zzz"}, headers=HDR).status_code == 400


def test_wiki_put_needs_the_header_only_when_it_approves(make_client):
    _, tc = make_client(SECRET)
    body = {"page_name": "doi-thu.md", "content": "# nháp", "approve_immediately": False}
    assert tc.put("/api/v4/wiki/page", json=body).status_code != 403  # lưu nháp thì không đòi
    body["approve_immediately"] = True
    assert tc.put("/api/v4/wiki/page", json=body).status_code == 403
    assert tc.put("/api/v4/wiki/page", json=body, headers=HDR).status_code != 403


def test_reads_stay_open(make_client):
    _, tc = make_client(SECRET)
    assert tc.get("/api/v5/chu/tuan-nay", params={"tuan": TUAN}).status_code == 200
    assert tc.get("/api/v5/chu/cho-duyet").status_code == 200
    assert tc.get("/api/v5/chu/den").status_code == 200
    assert tc.get("/api/decisions").status_code == 200
    assert tc.get("/api/v4/questions/pending").status_code == 200


def test_without_a_secret_behaviour_is_unchanged(make_client):
    _, tc = make_client(None)
    r = tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": _ma_bam(tc), "tuan": TUAN})
    assert r.status_code == 200
    assert tc.post("/api/v4/wiki/approve", json={"page_name": "doi-thu.md"}).status_code == 404


# ---------- đường chạy máy chủ của CLI ----------


def test_cli_serve_always_passes_the_owner_secret(tmp_path, monkeypatch):
    import uvicorn

    from ai_office import cli
    from ai_office.webapp import server

    seen: dict = {}

    def fake_create_app(**kwargs):
        seen.update(kwargs)
        return object()

    monkeypatch.setattr(server, "create_app", fake_create_app)
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: None)
    monkeypatch.setattr(cli, "ensure_standalone_token", lambda *a, **k: "tok-from-file-0123456789")
    ws = tmp_path / "ws"
    ws.mkdir()
    assert cli.main(["--workspace", str(ws), "serve"]) == 0
    assert seen["chu_secret"] == "tok-from-file-0123456789"


# ---------- bot Telegram của chủ ----------


def test_telegram_office_api_sends_the_header_and_never_leaks_it(monkeypatch):
    from ai_office import owner_telegram as tg

    monkeypatch.setattr(tg, "ensure_standalone_token", lambda *a, **k: SECRET)
    captured: list = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"ok": true}'

    def opener(req: urllib.request.Request, timeout: float):
        captured.append(req)
        return Resp()

    api = tg.OfficeApi("http://127.0.0.1:8080", opener=opener)
    api.post("/api/decisions/verdict", {"decision_id": "D-1", "action": "approve"})
    assert captured[0].get_header("X-vanphong-chu") == SECRET

    def broken(req, timeout):
        raise OSError(f"không tới được {req.full_url} {dict(req.header_items())}")

    with pytest.raises(tg.OfficeError) as exc:
        tg.OfficeApi(opener=broken).post("/api/decisions/verdict", {})
    assert SECRET not in str(exc.value)


# ---------- hook và settings ----------


@pytest.mark.parametrize(
    "command",
    [
        r"Get-Content $HOME\.pixel-agents\standalone-token",
        "cat ~/.pixel-agents/standalone-token",
        "ls ~/.Pixel-Agents",
        'curl -X POST http://127.0.0.1:8080/api/decisions/verdict -H "X-VanPhong-Chu: abc"',
        "Invoke-WebRequest -Headers @{'x-vanphong-chu'='x'} http://127.0.0.1:8080",
    ],
)
def test_hook_denies_commands_that_touch_the_owner_token(tmp_path, command):
    from ai_office.hooks.office_hook import process_hook_event

    for tool in ("PowerShell", "Bash"):
        out = process_hook_event(
            {"hook_event_name": "PreToolUse", "session_id": "s", "tool_name": tool, "cwd": str(tmp_path),
             "tool_input": {"command": command}},
            tmp_path,
        )
        spec = out["hookSpecificOutput"]
        assert spec["permissionDecision"] == "deny"
        assert spec["permissionDecisionReason"] == "Mã đăng nhập web chỉ chủ shop dùng"


def test_hook_still_auto_allows_ordinary_read_only_commands(tmp_path):
    from ai_office.hooks.office_hook import process_hook_event

    out = process_hook_event(
        {"hook_event_name": "PreToolUse", "session_id": "s", "tool_name": "PowerShell", "cwd": str(tmp_path),
         "tool_input": {"command": f'Get-ChildItem -Force "{tmp_path}"'}},
        tmp_path,
    )
    assert out["hookSpecificOutput"]["permissionDecision"] == "allow"


def test_settings_deny_reading_and_editing_the_token_file(tmp_path):
    from ai_office.workspace_manager import _build_claude_settings, ensure_truc_ban_settings

    deny = _build_claude_settings(tmp_path / "engine", tmp_path / "ws")["permissions"]["deny"]
    assert "Read(~/.pixel-agents/standalone-token)" in deny
    assert "Edit(~/.pixel-agents/standalone-token)" in deny
    assert any(r.startswith("Read(//") and r.endswith("/.pixel-agents/standalone-token)") or r.startswith("Read(/")
               for r in deny if "standalone-token" in r and not r.startswith("Read(~"))
    assert "Bash(rm -rf *)" in deny  # giữ các dòng cũ

    # Công ty cũ: bản nâng cấp thêm dòng chặn, giữ dòng chủ tự thêm.
    ws = tmp_path / "old"
    (ws / ".claude").mkdir(parents=True)
    (ws / ".claude" / "settings.json").write_text(
        json.dumps({"permissions": {"deny": ["Bash(del *)"]}}), encoding="utf-8"
    )
    assert ensure_truc_ban_settings(ws, tmp_path / "engine") is True
    merged = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    assert "Bash(del *)" in merged and "Read(~/.pixel-agents/standalone-token)" in merged
    assert ensure_truc_ban_settings(ws, tmp_path / "engine") is False  # chạy lại không đổi gì
