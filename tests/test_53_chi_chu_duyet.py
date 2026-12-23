"""Task 7b: chỉ cú bấm của chủ mới duyệt được.

Lõi :8080 không đòi xác thực nên phiên AI nào cũng gửi được "duyệt" thay chủ (sự cố web tự duyệt 07/12). Các đường ghi lời
duyệt của chủ đòi tiêu đề `X-VanPhong-Chu` đúng bằng mã web đứng riêng; chỉ proxy (khi yêu cầu có mã) và bot Telegram của chủ
mới gắn tiêu đề đó.
"""

from __future__ import annotations

import json
import os
import shutil
import time
import urllib.error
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
        ("POST", "/api/v5/chu/anh", {"anh": []}),
        ("POST", "/api/decisions/verdict", {"decision_id": "D-1", "action": "approve"}),
        ("POST", "/api/v4/wiki/approve", {"page_name": "doi-thu.md"}),
        ("PUT", "/api/v4/wiki/page", {"page_name": "doi-thu.md", "content": "x", "approve_immediately": True}),
        ("POST", "/api/v4/questions/q-aaaaaa/answer", {"action": "answer", "answers": {}}),
        ("POST", "/api/v4/tasks/T-1/ceo-verdict", {"verdict": "approve"}),
        ("POST", "/api/v5/de-xuat/1/quyet-dinh", {"quyet_dinh": "duyet"}),
        ("POST", "/api/v4/skills/proposals/SP-1/verdict", {"action": "approve"}),
        ("POST", "/api/v4/onboarding/brand-survey", {}),
        ("POST", "/api/v4/onboarding/step", {"step_number": 1, "status": "done"}),
        ("POST", "/api/v4/trust/promote", {}),
        ("POST", "/api/v4/tasks/T-1/move-status", {"status": "done"}),
        ("POST", "/api/v4/finance/adjustments/apply", {}),
        ("POST", "/api/v5/ky-nang-ngoai/lemo-opuscar/cai", {"dong_y": True, "nguoi": "x"}),
        ("POST", "/api/v5/truc-ban/lenh", {"noi_dung": "Chủ đã chọn DUYỆT", "loai": "duyet"}),
        ("POST", "/api/v5/phong-van/tin-nhan", {"noi_dung": "Thương hiệu Rang Sớm"}),
        ("POST", "/api/v4/questions/q-aaaaaa/answer", {"action": "claude_tu_quyet"}),
        ("POST", "/api/v4/questions/q-aaaaaa/answer", {"action": "skip"}),
        ("POST", "/api/v4/questions/q-aaaaaa/answer", {"action": "delegate_to_claude"}),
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
    conn = app.state.store.conn
    assert conn.execute("SELECT 1 FROM sqlite_master WHERE name = 'owner_approvals'").fetchone()  # đúng tên bảng
    assert conn.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0
    # Có tiêu đề thì sổ mới có dòng: chứng tỏ phép kiểm trên không rỗng.
    ok = tc.post(
        "/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": _ma_bam(tc), "tuan": TUAN}, headers=HDR
    )
    assert ok.status_code == 200
    assert conn.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 1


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

    monkeypatch.setattr(tg, "read_standalone_token", lambda *a, **k: SECRET)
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
    assert "Read(~/.pixel-agents/**)" in deny
    assert "Edit(~/.pixel-agents/**)" in deny
    assert any(r.startswith("Read(") and r.endswith("/.pixel-agents/**)") and not r.startswith("Read(~") for r in deny)
    assert "Bash(rm -rf *)" in deny  # giữ các dòng cũ

    # Công ty cũ: bản nâng cấp thêm dòng chặn, giữ dòng chủ tự thêm.
    ws = tmp_path / "old"
    (ws / ".claude").mkdir(parents=True)
    (ws / ".claude" / "settings.json").write_text(
        json.dumps({"permissions": {"deny": ["Bash(del *)"]}}), encoding="utf-8"
    )
    assert ensure_truc_ban_settings(ws, tmp_path / "engine") is True
    merged = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    assert "Bash(del *)" in merged and "Read(~/.pixel-agents/**)" in merged
    assert ensure_truc_ban_settings(ws, tmp_path / "engine") is False  # chạy lại không đổi gì


# ---------- hook hỏi chủ chạy với máy chủ đã đặt mã ----------


def test_question_hook_flow_works_against_a_locked_core(tmp_path, monkeypatch):
    """Hook báo cho_web / het_han không mang mã chủ: máy chủ phải cho qua; lựa chọn của chủ thì vẫn đòi mã."""
    import threading
    import time

    import uvicorn

    from ai_office.hooks.office_hook import _post_question_action, handle_ask_user_question_pre_tool
    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    app = create_app(office_root=tmp_path / "ws", enable_neural=False, seed_if_empty=False,
                     roster_preset="modular_v5", chu_secret=SECRET)
    cfg = uvicorn.Config(app, host="127.0.0.1", port=0, log_level="warning")
    srv = uvicorn.Server(cfg)
    th = threading.Thread(target=srv.run, daemon=True)
    th.start()
    for _ in range(100):
        if srv.started:
            break
        time.sleep(0.05)
    assert srv.started
    port = srv.servers[0].sockets[0].getsockname()[1]
    core = f"http://127.0.0.1:{port}"
    try:
        questions = [{"question": "Nguồn quét nào?", "header": "Nguồn", "multiSelect": False,
                      "options": [{"label": "Từ khoá"}, {"label": "Đối thủ"}]}]
        # 1. Hết giờ chờ: hook đặt het_han không cần mã.
        out = handle_ask_user_question_pre_tool(
            {"hook_event_name": "PreToolUse", "session_id": "s1", "tool_name": "AskUserQuestion",
             "tool_input": {"questions": questions}},
            tmp_path, tmp_path / ".claude" / "state", core_url=core, poll_interval_sec=0.05, max_wait_sec=0.3,
        )
        assert out is None
        assert [q["status"] for q in app.state.ops.list_questions(status="het_han")] == ["het_han"]
        # 2. Chuyển sang cho_web cũng không cần mã; lời chủ thì cần.
        q = app.state.ops.enqueue_question(session_id="s2", role_slug="ceo", role_title="CEO", questions=questions)
        url = f"{core}/api/v4/questions/{q['question_id']}"
        assert _post_question_action(url, "cho_web") == "cho_web"
        body = json.dumps({"action": "answer", "answers": {"Nguồn quét nào?": "Từ khoá"}}).encode()
        req = urllib.request.Request(f"{url}/answer", data=body, method="POST",
                                     headers={"Content-Type": "application/json"})
        with pytest.raises(urllib.error.HTTPError) as exc:
            urllib.request.urlopen(req, timeout=5)
        assert exc.value.code == 403
        req2 = urllib.request.Request(f"{url}/answer", data=body, method="POST",
                                      headers={"Content-Type": "application/json", **HDR})
        assert urllib.request.urlopen(req2, timeout=5).status == 200
        assert app.state.ops.get_question(q["question_id"])["status"] == "answered"
    finally:
        srv.should_exit = True
        th.join(timeout=5)


# ---------- xoay mã ----------


def test_rotated_token_file_takes_effect_and_old_token_is_refused(make_client, tmp_path):
    tok_old = "11111111-aaaa-bbbb-cccc-111111111111"
    tok_new = "22222222-aaaa-bbbb-cccc-222222222222"
    f = tmp_path / "standalone-token"
    f.write_text(tok_old + "\n", encoding="utf-8")
    app, tc = make_client(None)
    app.state.chu_secret_file = f
    body = {"hanh_dong": "dong_y", "ma_bam": _ma_bam(tc), "tuan": TUAN}
    assert tc.post("/api/v5/chu/bai/T1214-02", json=body, headers={"X-VanPhong-Chu": tok_old}).status_code == 200
    f.write_text(tok_new + "\n", encoding="utf-8")  # --rotate-token
    os.utime(f, (time.time() + 5, time.time() + 5))  # mtime chắc chắn đổi dù đồng hồ thô
    assert tc.post("/api/v5/chu/bai/T1214-02", json=body, headers={"X-VanPhong-Chu": tok_old}).status_code == 403
    assert tc.post("/api/v5/chu/bai/T1214-02", json=body, headers={"X-VanPhong-Chu": tok_new}).status_code == 200
    f.unlink()  # tệp mất: từ chối, không tự tạo mã
    assert tc.post("/api/v5/chu/bai/T1214-02", json=body, headers={"X-VanPhong-Chu": tok_new}).status_code == 403
    assert not f.exists()


def test_cli_serve_also_passes_the_token_file(tmp_path, monkeypatch):
    import uvicorn

    from ai_office import cli
    from ai_office.webapp import server

    seen: dict = {}
    monkeypatch.setattr(server, "create_app", lambda **kw: seen.update(kw) or object())
    monkeypatch.setattr(uvicorn, "run", lambda *a, **k: None)
    monkeypatch.setattr(cli, "ensure_standalone_token", lambda *a, **k: "tok-from-file-0123456789")
    ws = tmp_path / "ws"
    ws.mkdir()
    assert cli.main(["--workspace", str(ws), "serve"]) == 0
    assert Path(seen["chu_secret_file"]).name == "standalone-token"


def test_telegram_sends_the_header_on_truc_ban_lenh(monkeypatch):
    from ai_office import owner_telegram as tg

    monkeypatch.setattr(tg, "read_standalone_token", lambda *a, **k: SECRET)
    got: list = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"ok": true, "inbox_id": 1}'

    tg.OfficeApi(opener=lambda r, t: got.append(r) or Resp()).post("/api/v5/truc-ban/lenh", {"noi_dung": "x"})
    assert got[0].full_url.endswith("/api/v5/truc-ban/lenh") and got[0].get_header("X-vanphong-chu") == SECRET


# ---------- Task 7c: mã web không lộ trong nhật ký ----------


def test_telegram_office_api_reads_the_token_without_minting_it(monkeypatch, tmp_path):
    from ai_office import owner_telegram as tg

    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("HOME", str(tmp_path))
    captured: list = []

    class Resp:
        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return b'{"ok": true}'

    tg.OfficeApi(opener=lambda r, t: captured.append(r) or Resp()).post("/api/decisions/verdict", {})
    assert captured[0].get_header("X-vanphong-chu") is None
    assert not (tmp_path / ".pixel-agents").exists()

    token_file = tmp_path / ".pixel-agents" / "standalone-token"
    token_file.parent.mkdir()
    token_file.write_text("\n", encoding="utf-8")
    tg.OfficeApi(opener=lambda r, t: captured.append(r) or Resp()).post("/api/decisions/verdict", {})
    assert captured[1].get_header("X-vanphong-chu") is None
    assert token_file.read_text(encoding="utf-8") == "\n"

    token_file.write_text(SECRET + "\n", encoding="utf-8")
    tg.OfficeApi(opener=lambda r, t: captured.append(r) or Resp()).post("/api/decisions/verdict", {})
    assert captured[2].get_header("X-vanphong-chu") == SECRET


_POWERSHELL = shutil.which("powershell") or shutil.which("pwsh")


@pytest.mark.skipif(_POWERSHELL is None, reason="cần PowerShell")
def test_hide_token_in_logs_rewrites_only_the_token(tmp_path):
    import subprocess

    common = Path(__file__).resolve().parents[1] / "deploy" / "windows-vps" / "_common.ps1"
    logs = tmp_path / "runtime"
    logs.mkdir()
    pixel = logs / "pixel-3100.out.log"
    core = logs / "core-8080.out.log"
    old = logs / "pixel-3100.out.log.20261201-010101.bak"
    clean = logs / "pixel-3100.err.log"
    other = logs / "ghi-chu.txt"
    before = (
        "  Pixel Agents server running at http://127.0.0.1:3100/?token=abc-123_XYZ\r\n"
        'GET "/ws?token=abc123&x=1" Văn phòng đã mở\n'
        "token=tok1 token=tok2'x\nkhông có gì\n"
    )
    pixel.write_bytes(before.encode("utf-8"))
    core.write_bytes("INFO /api?token=zzz999 200\n".encode("utf-8"))
    old.write_bytes("?token=oldtok\n".encode("utf-8"))
    clean_bytes = "Lỗi nhẹ: chưa có gì\n".encode("utf-8")
    clean.write_bytes(clean_bytes)
    other.write_bytes(b"token=keepme\n")
    clean_mtime = clean.stat().st_mtime_ns

    run = subprocess.run(
        [_POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", f'. "{common}"; Hide-TokenInLogs -Folder "{logs}"'],
        capture_output=True,
        timeout=60,
    )
    assert run.returncode == 0, run.stderr.decode("utf-8", "replace")
    for secret in (b"abc-123_XYZ", b"abc123", b"tok1", b"tok2", b"zzz999", b"oldtok"):
        assert secret not in run.stdout + run.stderr
    hide = "token=<ẩn>"
    assert pixel.read_bytes() == (
        f"  Pixel Agents server running at http://127.0.0.1:3100/?{hide}\r\n"
        f'GET "/ws?{hide}&x=1" Văn phòng đã mở\n'
        f"{hide} {hide}'x\nkhông có gì\n"
    ).encode("utf-8")
    assert core.read_bytes() == f"INFO /api?{hide} 200\n".encode("utf-8")
    assert old.read_bytes() == f"?{hide}\n".encode("utf-8")
    assert clean.read_bytes() == clean_bytes and clean.stat().st_mtime_ns == clean_mtime
    assert other.read_bytes() == b"token=keepme\n"
    again = pixel.read_bytes()
    subprocess.run(
        [_POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", f'. "{common}"; Hide-TokenInLogs -Folder "{logs}"'],
        capture_output=True,
        timeout=60,
        check=True,
    )
    assert pixel.read_bytes() == again


@pytest.mark.skipif(_POWERSHELL is None, reason="cần PowerShell")
def test_nhat_ky_da_xoay_vong_chi_doc_mot_lan(tmp_path):
    """22/12/2026: mỗi lần bật đọc lại 180 MB nhật ký cũ, máy bận thì web lên mất 12 phút."""
    import subprocess

    common = Path(__file__).resolve().parents[1] / "deploy" / "windows-vps" / "_common.ps1"
    bak, dang_ghi = tmp_path / "pixel-3100.out.log.20261216-083338.bak", tmp_path / "pixel-3100.out.log"
    bak.write_bytes(b"?token=cu111\n")
    dang_ghi.write_bytes(b"?token=moi1\n")

    def lam() -> None:
        subprocess.run([_POWERSHELL, "-NoProfile", "-NonInteractive", "-Command", f'. "{common}"; Hide-TokenInLogs -Folder "{tmp_path}"'],
                       capture_output=True, timeout=60, check=True)

    lam()
    sach = bak.read_bytes()
    assert b"cu111" not in sach and b"moi1" not in dang_ghi.read_bytes()
    so = (tmp_path / "da-lam-sach.txt").read_text(encoding="utf-8")
    assert so.split() == [f"{bak.name}|{len(sach)}"] and "cu111" not in so
    # Cùng tên cùng cỡ: bỏ qua, không đọc lại. Tệp đang ghi thì lần nào cũng làm sạch.
    gia = b"?token=abcde\n".ljust(len(sach), b".")
    bak.write_bytes(gia)
    dang_ghi.write_bytes(b"?token=moi2\n")
    lam()
    assert bak.read_bytes() == gia and b"moi2" not in dang_ghi.read_bytes()
    bak.write_bytes(gia + b"them")  # khác cỡ: không phải tệp đã xem, làm sạch lại
    lam()
    assert b"abcde" not in bak.read_bytes()


@pytest.mark.skipif(_POWERSHELL is None, reason="cần PowerShell")
@pytest.mark.parametrize(
    ("web_len_giay", "viec_xong_giay", "bat_them", "cho_toi_da"),
    [(200, 999, 0, 210), (9999, 60, 1, 100), (9999, 9999, 1, 430)],
    ids=["may_ban_thi_cho_tiep", "viec_da_dung_thi_bat_thang", "treo_han_thi_thoi"],
)
def test_cap_nhat_khong_bat_chong_luot_thu_hai(tmp_path, web_len_giay, viec_xong_giay, bat_them, cho_toi_da):
    import subprocess

    cap_nhat = (Path(__file__).resolve().parents[1] / "deploy" / "windows-vps" / "cap-nhat.ps1").read_text(encoding="utf-8-sig")
    ham = cap_nhat[cap_nhat.index("function Start-DichVu") : cap_nhat.index("if (-not $BoQuaDichVu) {\n    $servicesWereUp")]
    ham = ham.replace("([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)", "$true")
    kich_ban = tmp_path / "thu.ps1"
    kich_ban.write_text(
        "\ufeff$script:t = 0; $script:them = 0; $BoQuaDichVu = $false; $servicesWereUp = $true\n"
        "$taskState = @([pscustomobject]@{ Name = 'AI-Office-Startup'; Path = '\\'; WasEnabled = $true })\n"
        "function Get-Date { ([datetime]'2026-12-22').AddSeconds($script:t) }\n"
        "function Start-Sleep { param($Seconds) $script:t += $Seconds }\n"
        "function Get-ScheduledTask { param($TaskName, $TaskPath, $ErrorAction) [pscustomobject]@{\n"
        f"  State = $(if ($script:t -lt {viec_xong_giay}) {{ 'Running' }} else {{ 'Ready' }}); Actions = @([pscustomobject]@{{ Arguments = '-File C:\\VP\\x.ps1' }}) }} }}\n"
        "function Enable-ScheduledTask { param($TaskName, $TaskPath, $ErrorAction) }\n"
        "function Start-ScheduledTask { param($TaskName, $TaskPath, $ErrorAction) }\n"
        "function Set-UuTienDichVu { }\nfunction Write-CapNhat { param($m) }\n"
        "function Get-NetTCPConnection { param($State, $LocalPort, $ErrorAction)\n"
        f"  if ($script:t -ge {web_len_giay}) {{ 8080, 3100 | ForEach-Object {{ [pscustomobject]@{{ LocalPort = $_ }} }} }} }}\n"
        "function Test-LoopbackOverview { param($TimeoutSec) 1 }\n"
        "function Invoke-EngineScript { $script:them++; 0 }\n"
        + ham + "\n$rc = Start-DichVu 'C:\\VP'\n\"$rc $script:them $script:t\"\n",
        encoding="utf-8",
    )
    ra = subprocess.run([_POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(kich_ban)], capture_output=True, text=True, timeout=60)
    rc, them, giay = ra.stdout.split()[-3:]
    assert (rc, int(them)) == ("0", bat_them) and int(giay) <= cho_toi_da, ra.stdout + ra.stderr


def test_dich_vu_chu_cho_tra_loi_khong_chay_muc_uu_tien_thap():
    goc = Path(__file__).resolve().parents[1] / "deploy" / "windows-vps"
    chung, dang_ky, cap_nhat = ((goc / f).read_text(encoding="utf-8-sig") for f in ("_common.ps1", "register-tasks.ps1", "cap-nhat.ps1"))
    assert "$script:DichVuUuTien = @('AI-Office-Startup', 'AI-Office-Telegram', 'AI-Office-TuXa')" in chung
    assert dang_ky.index("$taskSettings.Priority = $(if ($script:DichVuUuTien -contains $spec.Name) { 5 }") < dang_ky.index("    Register-ScheduledTask `")
    assert cap_nhat.index("Set-UuTienDichVu | Out-Null") < cap_nhat.index("Start-ScheduledTask -TaskName $k.Name")


def test_start_office_hides_tokens_before_starting_servers():
    text = (Path(__file__).resolve().parents[1] / "deploy" / "windows-vps" / "start-office.ps1").read_text(encoding="utf-8-sig")
    assert text.index("Hide-TokenInLogs -Folder $runtimeLogDir") < text.index("Start-DetachedOfficeProcess")


@pytest.mark.skipif(_POWERSHELL is None, reason="cần PowerShell")
def test_shown_url_has_no_token_when_output_is_redirected(tmp_path):
    import subprocess

    common = Path(__file__).resolve().parents[1] / "deploy" / "windows-vps" / "_common.ps1"
    token = "aaaabbbb-cccc-4ddd-8eee-ffff00001111"
    (tmp_path / ".pixel-agents").mkdir()
    (tmp_path / ".pixel-agents" / "standalone-token").write_text(token + "\n", encoding="utf-8")

    def shown(flag: str) -> str:
        run = subprocess.run(
            [_POWERSHELL, "-NoProfile", "-NonInteractive", "-Command",
             f'$env:USERPROFILE="{tmp_path}"; . "{common}"; Get-PixelOfficeShownUrl -Port 3100 -OutputRedirected {flag}'],
            capture_output=True, timeout=60,
        )
        assert run.returncode == 0, run.stderr.decode("utf-8", "replace")
        return run.stdout.decode("utf-8", "replace").strip()

    assert shown("$true") == "http://127.0.0.1:3100"
    assert shown("$false") == f"http://127.0.0.1:3100/?token={token}"


def test_start_and_update_scripts_keep_the_token_out_of_logs():
    root = Path(__file__).resolve().parents[1] / "deploy" / "windows-vps"
    start = (root / "start-office.ps1").read_text(encoding="utf-8-sig")
    assert "Get-PixelOfficeShownUrl" in start and "Get-PixelOfficeLocalUrl" not in start
    update = (root / "cap-nhat.ps1").read_text(encoding="utf-8-sig")
    assert "Hide-TokenInLogs" in update
    assert update.index("Hide-TokenInLogs") < update.index("function Write-CapNhat")
