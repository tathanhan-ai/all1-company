"""Cài bot Telegram ngay trên web (13/12/2026): dán mã @BotFather, tự bật, mã QR ghép, tác vụ AI-Office-Telegram."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_office import owner_telegram as tg
from ai_office.webapp.chu_routes import TIEU_DE_CHU
from ai_office.webapp.telegram_routes import router

REPO = Path(__file__).resolve().parents[1]
MA = "123456789:" + "A" * 35
MA_2 = "987654321:" + "B" * 35
MA_CHU = "ma-chu-thu-0123456789"
TIN_BOTFATHER = (
    "Done! Congratulations on your new bot. You will find it at t.me/vanphong_bot.\n\n"
    f"Use this token to access the HTTP API:\n{MA}\nKeep your token secure and store it safely."
)


class ApiGia:
    """Telegram giả: `loi` là câu Telegram trả khi không nhận mã."""

    loi = ""
    webhook = ""
    token_nhan: list[str] = []

    def __init__(self, token: str, **_k: Any) -> None:
        ApiGia.token_nhan.append(token)

    def call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 15.0) -> Any:
        if ApiGia.loi:
            raise tg.TelegramError(ApiGia.loi)
        return {"getMe": {"username": "vanphong_bot"}, "getWebhookInfo": {"url": ApiGia.webhook}}[method]


@pytest.fixture(autouse=True)
def _api_gia(monkeypatch: pytest.MonkeyPatch) -> None:
    ApiGia.loi, ApiGia.webhook, ApiGia.token_nhan = "", "", []
    monkeypatch.setattr(tg, "TelegramApi", ApiGia)


def _client(home: Path) -> TestClient:
    app = FastAPI()
    app.include_router(router)
    app.state.ai_office_home = home
    app.state.office_root = home
    app.state.chu_secret = MA_CHU
    return TestClient(app)


def test_tim_token_trong_tin_botfather() -> None:
    assert tg.tim_token(TIN_BOTFATHER) == MA and tg.tim_token(f"  {MA} ") == MA
    for sai in ("", "chào bot", "123:abc", f"{MA}\n{MA_2}"):  # không có mã, hoặc hai mã khác nhau: không đoán
        assert tg.tim_token(sai) == ""


def test_dan_mot_lan_la_luu_bat_va_co_ma_ghep(tmp_path: Path) -> None:
    c, chu = _client(tmp_path), {TIEU_DE_CHU: MA_CHU}
    assert c.post("/api/v5/telegram/cai", json={"ma": MA}).status_code == 403  # không phải chủ bấm
    r = c.post("/api/v5/telegram/cai", json={"ma": TIN_BOTFATHER}, headers=chu)
    d = r.json()
    assert r.status_code == 200 and d["da_co_token"] and d["bat"] and d["bot"] == "vanphong_bot"
    assert d["ghep"]["lien_ket"] == f"https://t.me/vanphong_bot?start={d['ghep']['ma']}" and d["dang_cho_ghep"]
    assert MA not in r.text and tg.load_config(tmp_path)["token"] == MA
    xem = c.get("/api/v5/telegram")
    assert MA not in xem.text and d["ghep"]["ma"] not in xem.text  # mã ghép chỉ đưa cho người vừa bấm tạo
    # Bấm Bắt đầu trên điện thoại = Telegram gửi /start <mã>.
    bot = tg.build_bot(tmp_path)
    bot.tg = type("T", (), {"call": lambda *a, **k: None})()
    bot.handle_update({"message": {"text": f"/start {d['ghep']['ma']}", "from": {"id": 7, "first_name": "An"}, "chat": {"id": 7, "type": "private"}}})
    assert c.get("/api/v5/telegram").json()["ten_chu"] == "An"
    # Dán lại đúng mã cũ: giữ người đã ghép, không phát mã ghép mới.
    assert c.post("/api/v5/telegram/cai", json={"ma": MA}, headers=chu).json()["ghep"] is None


@pytest.mark.parametrize(
    ("dan", "loi", "webhook", "cau"),
    [
        ("không có mã", "", "", "Chưa thấy mã bot"),
        (MA, "Unauthorized", "", "không nhận mã này"),
        (MA, "Không gọi được Telegram (URLError).", "", "Kiểm tra mạng"),
        (MA, "", "https://khac.vn/hook", "phần mềm khác"),
    ],
)
def test_loi_thi_noi_ro_va_khong_luu_gi(tmp_path: Path, dan: str, loi: str, webhook: str, cau: str) -> None:
    ApiGia.loi, ApiGia.webhook = loi, webhook
    r = _client(tmp_path).post("/api/v5/telegram/cai", json={"ma": dan}, headers={TIEU_DE_CHU: MA_CHU})
    assert r.status_code == 400 and cau in r.json()["detail"] and MA not in r.text
    assert not tg.config_path(tmp_path).exists()


def test_hoi_telegram_khong_giu_khoa_chung() -> None:
    from ai_office.webapp.server import _is_lock_free_api_path

    assert _is_lock_free_api_path("POST", "/api/v5/telegram/cai")


def test_cong_tac_va_ma_ghep_can_chu(tmp_path: Path) -> None:
    c, chu = _client(tmp_path), {TIEU_DE_CHU: MA_CHU}
    assert c.post("/api/v5/telegram/ma-ghep").status_code == 403 and c.post("/api/v5/telegram/bat", json={"bat": True}).status_code == 403
    assert c.post("/api/v5/telegram/bat", json={"bat": True}, headers=chu).status_code == 400  # chưa có mã bot
    tg.set_token(MA, "vanphong_bot", tmp_path)
    assert c.post("/api/v5/telegram/bat", json={"bat": False}, headers=chu).json()["bat"] is False
    assert tg.load_config(tmp_path)["token"] == MA  # tắt không mất mã
    assert c.post("/api/v5/telegram/bat", json={"bat": True}, headers=chu).json()["bat"] is True


class BotGia:
    def __init__(self, ten: str) -> None:
        self.ten, self.cho, self.loi = ten, [], ""

    def poll_once(self, *, timeout: int = 25) -> int:
        self.cho.append(timeout)
        if self.loi:
            raise tg.TelegramError(self.loi)
        return 0


def _chay(home: Path, buoc: list[Any], bots: list[BotGia], ngu: Any = lambda _s: None) -> None:
    vong = {"i": 0}

    def dung() -> bool:
        if vong["i"] >= len(buoc):
            return True
        buoc[vong["i"]]()
        vong["i"] += 1
        return False

    def tao(h: Path, **_k: Any) -> BotGia:
        bots.append(BotGia(tg.load_config(h)["token"]))
        return bots[-1]

    assert tg.giu_bot(home, dung=dung, ngu=ngu, tao=tao, log=lambda _m: None) == 0


def test_giu_bot_lam_theo_ma_va_cong_tac(tmp_path: Path) -> None:
    bots: list[BotGia] = []
    thay: list[dict[str, Any]] = []
    xem = lambda: thay.append(tg.public_status(tmp_path))  # noqa: E731
    _chay(
        tmp_path,
        [
            lambda: None,  # chưa có mã: nằm chờ, không thoát
            xem,
            lambda: tg.set_token(MA, "b1", tmp_path),
            xem,
            lambda: tg.set_token(MA_2, "b2", tmp_path),  # đổi bot: dựng bot mới
            lambda: tg.dat_cong_tac(False, tmp_path),
            xem,
            lambda: tg.dat_cong_tac(True, tmp_path),
        ],
        bots,
    )
    assert [b.ten for b in bots] == [MA, MA_2, MA_2]
    assert bots[0].cho == [0, tg.NGHE_S]  # lượt đầu hỏi ngay để web biết bot sống, sau đó mới chờ dài
    assert [(t["giu_song"], t["dang_chay"]) for t in thay] == [(True, False), (True, True), (True, False)]


def test_giu_bot_bao_loi_len_web_va_het_loi_khi_doi_ma(tmp_path: Path) -> None:
    tg.set_token(MA, "b1", tmp_path)
    ngu: list[float] = []
    bots: list[BotGia] = []
    _chay(tmp_path, [lambda: None, lambda: setattr(bots[0], "loi", "Unauthorized"), lambda: None], bots, ngu.append)
    st = tg.public_status(tmp_path)
    assert st["loi"] == "Unauthorized" and st["dang_chay"] is False and ngu
    tg.set_token(MA_2, "b2", tmp_path)
    assert tg.public_status(tmp_path)["loi"] == ""  # lỗi của bot cũ không gán cho bot mới
    assert tg.public_status(tmp_path, now=__import__("time").time() + tg.NHIP_SONG_S + 1)["giu_song"] is False


def test_doi_bot_thi_bo_so_thu_tu_tin_cua_bot_cu(tmp_path: Path) -> None:
    tg.set_token(MA, "b1", tmp_path)
    bot = tg.build_bot(tmp_path)
    bot.state["offset"] = 999
    bot._save_state()
    assert tg.build_bot(tmp_path).state["offset"] == 999
    tg.set_token(MA_2, "b2", tmp_path)
    assert "offset" not in tg.build_bot(tmp_path).state


def test_lich_va_script() -> None:
    vps = REPO / "deploy" / "windows-vps"
    reg = (vps / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    assert "-m ai_office.cli telegram chay" in reg and "@($tuXaSpec) + @($telegramSpec)" in reg  # máy cũ cập nhật cũng có
    ps = (vps / "telegram.ps1").read_text(encoding="utf-8-sig")
    assert "Unregister-ScheduledTask" not in ps  # tắt bằng script rồi vẫn bật lại được trên web
