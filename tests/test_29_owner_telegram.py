"""Giai đoạn 5 (docs/21): chủ vận hành từ điện thoại.

* bot Telegram riêng của chủ (`owner_telegram`): ghép bằng mã, chỉ nghe chủ, thẻ Làn Đỏ với Duyệt phải xác nhận lần
  hai, tin nhắn thường = chỉ đạo Trực ban, báo khi Trực ban cần chủ;
* duyệt trên web / Telegram tự báo Trực ban (lệnh `web_duyet`), không cần dán tay;
* link tunnel gửi qua bot đã ghép; script Windows `telegram.ps1`, `tu-xa.ps1` không đổi gì khi chạy thử.
"""
from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

from ai_office import owner_telegram as tg

REPO_ROOT = Path(__file__).resolve().parents[1]
DEPLOY = REPO_ROOT / "deploy" / "windows-vps"
TOKEN = "123456789:" + "A" * 35
OWNER = 4242
STRANGER = 9999


class FakeTelegram:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.updates: list[dict[str, Any]] = []

    def call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 15.0) -> Any:
        self.calls.append((method, payload or {}))
        if method == "getUpdates":
            out, self.updates = self.updates, []
            return out
        if method == "sendMessage":
            return {"message_id": len(self.calls)}
        return True

    def sent(self) -> list[dict[str, Any]]:
        return [p for m, p in self.calls if m == "sendMessage"]


class FakeOffice:
    def __init__(self) -> None:
        self.decisions: list[dict[str, Any]] = []
        self.replies: list[dict[str, Any]] = []
        self.instructions: list[dict[str, Any]] = []
        self.verdicts: list[dict[str, Any]] = []
        self.ket_noi: dict[str, Any] = {"viec": "on", "ghi_chu": "Trực ban đang trực."}
        self.online = True

    def get(self, path: str) -> dict[str, Any]:
        if path == "/api/decisions":
            return {"ok": True, "decisions": [dict(d) for d in self.decisions]}
        if path == "/api/v5/cay-phien":
            return {
                "thu_muc": "C:/CongTyAI/tra-viet",
                "thuong_hieu": "Trà Việt",
                "truc_ban": {"online": self.online, "pending": 0},
                "ket_noi": self.ket_noi,
            }
        if path.startswith("/api/v5/truc-ban/tra-loi"):
            after = int(path.split("after_id=")[1].split("&")[0])
            return {"tra_loi": [r for r in self.replies if r["id"] > after]}
        if path == "/api/v5/qc/cho-duyet":  # thẻ quảng cáo (Task 14): test_73
            return {"de_nghi": []}
        raise AssertionError(path)

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if path == "/api/v5/truc-ban/lenh":
            self.instructions.append(body)
            return {"inbox_id": 100 + len(self.instructions), "ghi_chu": "Trực ban đang trực."}
        if path == "/api/decisions/verdict":
            self.verdicts.append(body)
            label = {"approve": "DUYỆT", "revise": "YÊU CẦU SỬA", "reject": "BÁC BỎ"}[body["action"]]
            for d in self.decisions:
                if d["decision_id"] == body["decision_id"]:
                    d["state"] = "approved" if body["action"] == "approve" else "decided"
            return {"ok": True, "verdict_label": label, "bao_truc_ban": {"inbox_id": 7, "online": self.online}}
        raise AssertionError(path)


class Clock:
    def __init__(self) -> None:
        self.t = 1_000.0

    def __call__(self) -> float:
        return self.t


@pytest.fixture()
def home(tmp_path: Path) -> Path:
    return tmp_path / "ai-office-home"


def _paired(home: Path) -> None:
    tg.save_config({"token": TOKEN, "bot_username": "vanphong_bot", "owner_id": OWNER, "owner_chat_id": OWNER}, home)


def _bot(home: Path) -> tuple[tg.OwnerBot, FakeTelegram, FakeOffice, Clock]:
    fake_tg, office, clock = FakeTelegram(), FakeOffice(), Clock()
    bot = tg.OwnerBot(tg=fake_tg, office=office, home=home, clock=clock)  # type: ignore[arg-type]
    return bot, fake_tg, office, clock


def _msg(text: str, user: int = OWNER, chat_type: str = "private") -> dict[str, Any]:
    return {"message": {"text": text, "from": {"id": user, "first_name": "Lan"}, "chat": {"id": user, "type": chat_type}}}


def _cb(data: str, user: int = OWNER) -> dict[str, Any]:
    return {
        "callback_query": {
            "id": "cb1",
            "data": data,
            "from": {"id": user},
            "message": {"message_id": 55, "chat": {"id": user, "type": "private"}},
        }
    }


DECISION = {
    "decision_id": "RED-001",
    "id": "RED-001",
    "date": "2026-12-05",
    "department": "ads",
    "lane": "Làn Đỏ",
    "proposal": "Chạy quảng cáo thử 500.000đ",
    "options": "A: DUYỆT / B: YÊU CẦU SỬA / C: BÁC BỎ",
    "ceo_decision": "*(Chờ CEO duyệt)*",
    "state": "pending",
}


# --- cấu hình & ghép ---------------------------------------------------------------------------


def test_token_and_status_never_expose_secrets(home: Path) -> None:
    assert not tg.valid_token("abc") and tg.valid_token(TOKEN)
    with pytest.raises(ValueError):
        tg.new_pair_code(home)
    status = tg.set_token(TOKEN, "@vanphong_bot", home)
    assert status == {
        "da_co_token": True, "bot": "vanphong_bot", "da_ghep": False, "ten_chu": "", "dang_cho_ghep": False,
        "bat": True, "giu_song": False, "dang_chay": False, "loi": "",
    }
    assert TOKEN not in json.dumps(status)
    code = tg.new_pair_code(home, now=10.0)
    assert len(code["ma"]) == 6 and code["ma"].isdigit()
    assert tg.public_status(home, now=11.0)["dang_cho_ghep"] is True
    assert tg.public_status(home, now=10.0 + tg.PAIR_TTL_S + 1)["dang_cho_ghep"] is False
    assert tg.telegram_targets(home) == ("", [])  # not paired yet: nothing may be sent anywhere
    # Same token again keeps the pairing; a different bot forgets it.
    _paired(home)
    tg.set_token(TOKEN, "vanphong_bot", home)
    assert tg.load_config(home)["owner_id"] == OWNER
    tg.set_token("987654321:" + "B" * 35, "bot2", home)
    assert "owner_id" not in tg.load_config(home)


def test_pairing_binds_only_the_right_code_and_gives_up_after_wrong_guesses(home: Path) -> None:
    tg.set_token(TOKEN, "vanphong_bot", home)
    bot, fake_tg, office, clock = _bot(home)
    code = tg.new_pair_code(home, now=clock.t)["ma"]
    wrong = "000000" if code != "000000" else "111111"
    for _ in range(tg.PAIR_MAX_WRONG):
        bot.handle_update(_msg(f"/start {wrong}", user=STRANGER))
    assert "pair" not in tg.load_config(home) and fake_tg.sent() == []
    bot.handle_update(_msg(f"/start {code}", user=STRANGER))  # the code is dead now
    assert "owner_id" not in tg.load_config(home)

    code = tg.new_pair_code(home, now=clock.t)["ma"]
    bot.handle_update(_msg(f"/start {code}", user=OWNER, chat_type="group"))  # never in a group
    assert "owner_id" not in tg.load_config(home)
    bot.handle_update(_msg(f"/start {code}"))
    cfg = tg.load_config(home)
    assert cfg["owner_id"] == OWNER and cfg["owner_chat_id"] == OWNER and "pair" not in cfg
    assert "Đã ghép xong" in fake_tg.sent()[-1]["text"]
    assert tg.telegram_targets(home) == (TOKEN, [str(OWNER)])

    clock.t += tg.PAIR_TTL_S + 1
    tg.new_pair_code(home, now=1.0)  # expired code
    bot.handle_update(_msg("/start 123456", user=STRANGER))
    assert tg.load_config(home)["owner_id"] == OWNER


# --- tin nhắn của chủ ----------------------------------------------------------------------------


def test_strangers_are_ignored_and_owner_text_becomes_an_instruction(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    bot.handle_update(_msg("Xoá hết dữ liệu", user=STRANGER))
    bot.handle_update(_msg("Báo cáo doanh thu", user=OWNER, chat_type="group"))
    assert office.instructions == [] and fake_tg.sent() == []

    bot.sync(force=True)  # first sight: only remembers where replies start
    office.replies.append({"id": 1, "inbox_id": 55, "kind": "hoan_tat", "content": "việc của web"})
    bot.handle_update(_msg("Báo cáo doanh thu tuần này"))
    assert office.instructions == [
        {"noi_dung": "Báo cáo doanh thu tuần này", "loai": "chi_dao", "du_lieu": {"nguon": "telegram"}}
    ]
    assert "Đã gửi Trực ban (#101)" in fake_tg.sent()[-1]["text"]
    office.replies += [
        {"id": 2, "inbox_id": 101, "kind": "hoan_tat", "content": "Doanh thu tuần: [THIẾU DỮ LIỆU THẬT]"},
        {"id": 3, "inbox_id": 56, "kind": "de_xuat", "content": "Đề xuất từ phòng Quảng cáo"},
    ]
    before = len(fake_tg.sent())
    bot.sync(force=True)
    texts = [p["text"] for p in fake_tg.sent()[before:]]
    assert any("#101" in t and "THIẾU DỮ LIỆU THẬT" in t for t in texts)
    assert any("Đề xuất" in t for t in texts)
    assert not any("việc của web" in t for t in texts)  # web's own threads stay on the web

    bot.handle_update(_msg("/trangthai"))
    assert "Trà Việt" in fake_tg.sent()[-1]["text"]
    bot.handle_update(_msg("/lenh-la"))
    assert "Không có lệnh này" in fake_tg.sent()[-1]["text"]


# --- Làn Đỏ ----------------------------------------------------------------------------------------


def _card_data(fake_tg: FakeTelegram, button: int) -> str:
    card = next(p for p in fake_tg.sent() if "reply_markup" in p and "RED-001" in p["text"])
    return card["reply_markup"]["inline_keyboard"][0][button]["callback_data"]


def test_new_red_lane_card_is_sent_once_and_approve_needs_confirmation(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, clock = _bot(home)
    office.decisions.append(dict(DECISION))
    bot.sync(force=True)
    bot.sync(force=True)
    cards = [p for p in fake_tg.sent() if "RED-001" in p["text"]]
    assert len(cards) == 1 and "Chạy quảng cáo thử" in cards[0]["text"]

    bot.handle_update(_cb(_card_data(fake_tg, 0)))
    assert office.verdicts == []  # first tap only asks
    confirm = fake_tg.sent()[-1]
    assert "Chắc chắn DUYỆT [RED-001]" in confirm["text"]
    ok_data = confirm["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    no_data = confirm["reply_markup"]["inline_keyboard"][0][1]["callback_data"]

    bot.handle_update(_cb(ok_data, user=STRANGER))  # someone else cannot confirm
    assert office.verdicts == []
    bot.handle_update(_cb(ok_data))
    assert office.verdicts == [
        {"decision_id": "RED-001", "action": "approve", "actor_name": tg.ACTOR, "note": "", "nguon": "telegram"}
    ]
    assert "Đã ghi DUYỆT cho [RED-001]" in fake_tg.sent()[-1]["text"] and "Đã báo Trực ban" in fake_tg.sent()[-1]["text"]
    bot.handle_update(_cb(ok_data))  # a used confirmation does nothing
    bot.handle_update(_cb(no_data))
    assert len(office.verdicts) == 1


def test_confirmation_expires_and_cancel_keeps_it_pending(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, clock = _bot(home)
    office.decisions.append(dict(DECISION))
    bot.sync(force=True)
    bot.handle_update(_cb(_card_data(fake_tg, 0)))
    ok_data = fake_tg.sent()[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]
    clock.t += tg.CONFIRM_TTL_S + 1
    bot.handle_update(_cb(ok_data))
    assert office.verdicts == [] and "hết hạn" in fake_tg.sent()[-1]["text"]

    bot.handle_update(_cb(_card_data(fake_tg, 0)))
    no_data = fake_tg.sent()[-1]["reply_markup"]["inline_keyboard"][0][1]["callback_data"]
    bot.handle_update(_cb(no_data))
    assert office.verdicts == [] and "Chưa duyệt [RED-001]" in fake_tg.sent()[-1]["text"]


def test_revise_takes_the_next_message_as_note_and_reject_is_one_tap(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, clock = _bot(home)
    office.decisions.append(dict(DECISION))
    office.decisions.append({**DECISION, "decision_id": "RED-002", "id": "RED-002", "proposal": "Đăng bài giá mới"})
    bot.sync(force=True)
    bot.handle_update(_cb(_card_data(fake_tg, 1)))
    assert "Gõ nội dung cần sửa cho [RED-001]" in fake_tg.sent()[-1]["text"]
    bot.handle_update(_msg("Giảm ngân sách còn 300.000đ"))
    assert office.instructions == []  # the note is not a new instruction
    assert office.verdicts[-1] == {
        "decision_id": "RED-001",
        "action": "revise",
        "actor_name": tg.ACTOR,
        "note": "Giảm ngân sách còn 300.000đ",
        "nguon": "telegram",
    }
    card2 = next(p for p in fake_tg.sent() if "RED-002" in p["text"] and "reply_markup" in p)
    bot.handle_update(_cb(card2["reply_markup"]["inline_keyboard"][0][2]["callback_data"]))
    assert office.verdicts[-1]["decision_id"] == "RED-002" and office.verdicts[-1]["action"] == "reject"
    # Already decided elsewhere (e.g. on the web): say so, write nothing.
    bot.handle_update(_cb(card2["reply_markup"]["inline_keyboard"][0][2]["callback_data"]))
    assert len(office.verdicts) == 2 and "đã được xử lý" in fake_tg.sent()[-1]["text"]
    # /huy drops a pending note.
    office.decisions.append({**DECISION, "decision_id": "RED-003", "id": "RED-003"})
    bot.handle_update(_msg("/duyet"))
    card3 = next(p for p in fake_tg.sent() if "RED-003" in p["text"] and "reply_markup" in p)
    bot.handle_update(_cb(card3["reply_markup"]["inline_keyboard"][0][1]["callback_data"]))
    bot.handle_update(_msg("/huy"))
    bot.handle_update(_msg("Làm báo cáo"))
    assert len(office.verdicts) == 2 and office.instructions[-1]["noi_dung"] == "Làm báo cáo"


def test_owner_is_told_when_the_truc_ban_needs_them_and_when_it_is_back(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    bot.sync(force=True)
    assert fake_tg.sent() == []
    office.ket_noi = {"viec": "goi_lai", "ghi_chu": "Watchdog đang gọi Trực ban."}
    bot.sync(force=True)
    assert fake_tg.sent() == []  # the watchdog handles it, no need to bother the owner
    office.ket_noi = {"viec": "can_dang_nhap", "ghi_chu": "Cần đăng nhập Remote Desktop 1 lần."}
    bot.sync(force=True)
    bot.sync(force=True)
    warnings = [p["text"] for p in fake_tg.sent() if "Remote Desktop" in p["text"]]
    assert len(warnings) == 1
    office.ket_noi = {"viec": "on", "ghi_chu": "Trực ban đang trực."}
    bot.sync(force=True)
    assert "Trực ban đã trực lại" in fake_tg.sent()[-1]["text"]


def test_unpaired_bot_sends_nothing_and_poll_advances_offset(home: Path) -> None:
    tg.set_token(TOKEN, "vanphong_bot", home)
    bot, fake_tg, office, _ = _bot(home)
    office.decisions.append(dict(DECISION))
    fake_tg.updates = [{"update_id": 41, **_msg("chào", user=STRANGER)}]
    assert bot.poll_once(timeout=0) == 1
    assert fake_tg.sent() == [] and tg._read_json(tg.state_path(home))["offset"] == 42


def test_telegram_errors_never_leak_the_token() -> None:
    def broken(req: Any, timeout: float) -> Any:
        raise OSError(f"cannot reach {req.full_url}")

    with pytest.raises(tg.TelegramError) as exc:
        tg.TelegramApi(TOKEN, opener=broken).call("getMe")
    assert TOKEN not in str(exc.value)


# --- máy chủ: duyệt tự báo Trực ban, API ghép ---------------------------------------------------------


def _create_app(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    from ai_office.webapp.server import create_app
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "registry"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    eng = tmp_path / "engine"
    (eng / "templates" / "wiki").mkdir(parents=True)
    (eng / "templates" / "LUAT-CHUNG.md").write_text("# Luật chung\n", encoding="utf-8")
    ws = tmp_path / "ws" / "tra-viet"
    init_company_workspace(slug="tra-viet", display_name="Trà Việt", workspace_path=ws, industry_template="an-uong", engine_root=eng)
    return create_app(office_root=ws, enable_neural=False, seed_if_empty=False)


def test_verdict_on_web_or_telegram_is_queued_for_the_truc_ban(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from ai_office.desktop_bridge import list_instructions

    app = _create_app(tmp_path, monkeypatch)
    with TestClient(app) as client:
        for did in ("RED-T1", "RED-T2"):
            assert client.post(
                "/api/decisions/enqueue", json={"decision_id": did, "department": "ads", "proposal": "Chạy quảng cáo thử"}
            ).status_code == 200
        res = client.post(
            "/api/decisions/verdict",
            json={"decision_id": "RED-T1", "action": "approve", "actor_name": tg.ACTOR, "nguon": "telegram"},
        ).json()
        assert res["verdict_label"] == "DUYỆT" and res["bao_truc_ban"]["online"] is False
        res2 = client.post(
            "/api/decisions/verdict", json={"decision_id": "RED-T2", "action": "revise", "note": "Giảm ngân sách"}
        ).json()
        queued = list_instructions(app.state.store.conn)
        assert [i["kind"] for i in queued].count("decision_verdict") == 0  # one message per verdict, not two
        by_id = {int(i["id"]): i for i in queued}
        first = by_id[res["bao_truc_ban"]["inbox_id"]]
        assert first["kind"] == "web_duyet" and "RED-T1" in first["text"] and "Telegram" in first["text"]
        assert "ops/DECISIONS.md" in first["text"]
        second = by_id[res2["bao_truc_ban"]["inbox_id"]]
        assert "YÊU CẦU SỬA" in second["text"] and "Giảm ngân sách" in second["text"] and "trên web" in second["text"]
        # Deciding again is a no-op and queues nothing more.
        again = client.post("/api/decisions/verdict", json={"decision_id": "RED-T1", "action": "approve"}).json()
        assert again.get("bao_truc_ban") is None
        assert not [i for i in list_instructions(app.state.store.conn) if i["kind"] == "web_duyet" and int(i["id"]) not in by_id]

        status = client.get("/api/v5/telegram").json()
        assert status["da_co_token"] is False
        assert client.post("/api/v5/telegram/ma-ghep").status_code == 400
        tg.set_token(TOKEN, "vanphong_bot")
        code = client.post("/api/v5/telegram/ma-ghep").json()
        assert code["bot"] == "vanphong_bot" and len(code["ma"]) == 6
        status = client.get("/api/v5/telegram").json()
        assert status["dang_cho_ghep"] is True and TOKEN not in json.dumps(status)


def test_tunnel_link_goes_to_the_paired_bot_only_when_no_env_is_given(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    from ai_office.tunnel import notify_ceo_tunnel_url

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    for key in ("TELEGRAM_BOT_TOKEN", "TELEGRAM_CEO_CHAT_ID", "TELEGRAM_ALLOWED_USER_IDS", "LARK_WEBHOOK_URL"):
        monkeypatch.delenv(key, raising=False)
    _paired(tmp_path / "home")
    posts: list[tuple[str, dict[str, Any]]] = []
    kwargs = dict(privileged_url="https://x.trycloudflare.com/?token=t", public_url="https://x.trycloudflare.com",
                  mode="quick", hostname="x.trycloudflare.com", http_post=lambda u, p: posts.append((u, p)) or {})
    res = notify_ceo_tunnel_url(**kwargs)
    assert res["sent_telegram"] == 1 and posts[0][1]["chat_id"] == str(OWNER)
    assert posts[0][1]["disable_web_page_preview"] is True
    posts.clear()
    assert notify_ceo_tunnel_url(env={}, **kwargs)["sent_telegram"] == 0 and posts == []


def test_cli_telegram_status_and_pair_code(tmp_path: Path) -> None:
    env = {"PYTHONPATH": str(REPO_ROOT / "src"), "PYTHONIOENCODING": "utf-8", "AI_OFFICE_HOME": str(tmp_path),
           "SYSTEMROOT": __import__("os").environ.get("SYSTEMROOT", "")}
    run = lambda *a: subprocess.run([sys.executable, "-m", "ai_office.cli", "telegram", *a], capture_output=True,  # noqa: E731
                                    text=True, encoding="utf-8", env=env)
    assert json.loads(run("trang-thai").stdout)["da_co_token"] is False
    assert run("ma-ghep").returncode == 1
    tg.set_token(TOKEN, "vanphong_bot", tmp_path)
    out = run("ma-ghep")
    assert out.returncode == 0 and "/start " in out.stdout and "@vanphong_bot" in out.stdout
    assert run("xoa").returncode == 1 and tg.config_path(tmp_path).exists()
    assert run("xoa", "--xac-nhan").returncode == 0 and not tg.config_path(tmp_path).exists()


# --- script Windows ------------------------------------------------------------------------------------

windows_only = pytest.mark.skipif(sys.platform != "win32", reason="PowerShell scripts for Windows")


def _ps(script: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )


@windows_only
@pytest.mark.parametrize(
    ("script", "runs"),
    [
        ("telegram.ps1", (("-Bat", "-DryRun"), ("-Tat", "-DryRun"))),
        ("tu-xa.ps1", (("-CaiDat", "-DryRun"), ("-Bat", "-DryRun"), ("-Tat", "-DryRun"))),
    ],
)
def test_remote_scripts_change_nothing_in_dry_run(script: str, runs: tuple[tuple[str, ...], ...]) -> None:
    path = DEPLOY / script
    assert path.read_bytes().startswith(b"\xef\xbb\xbf")
    for args in runs:
        res = _ps(path, *args)
        assert res.returncode == 0 and "[DRY-RUN]" in res.stdout, res.stdout + res.stderr
    text = path.read_text(encoding="utf-8-sig")
    assert "privileged_url" not in text.replace("privileged_url có token", "")  # status never prints the token link
    if script == "tu-xa.ps1":
        assert "Get-AuthenticodeSignature" in text and "Cloudflare" in text
