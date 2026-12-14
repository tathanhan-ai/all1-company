"""Task 8: Telegram cho chủ shop (tiếng Việt thường) và kênh người cài đặt (tin kỹ thuật)."""
from __future__ import annotations

import json
import unicodedata
from pathlib import Path
from typing import Any

import pytest

from ai_office import owner_telegram as tg
from ai_office import thong_bao

TOKEN = "123456789:" + "A" * 35
OWNER = 4242
INSTALLER = 7777


class Fake:
    def __init__(self, fail: bool = False) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []
        self.fail = fail

    def call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 15.0) -> Any:
        if self.fail:
            raise tg.TelegramError("hỏng")
        self.calls.append((method, payload or {}))
        return {"message_id": 1}

    def chats(self) -> list[Any]:
        return [p["chat_id"] for _, p in self.calls]


@pytest.fixture()
def home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    monkeypatch.setattr(thong_bao, "read_tunnel_state", lambda *a, **k: None)
    return tmp_path / "home"


def _cfg(home: Path, **extra: Any) -> None:
    cfg = {"token": TOKEN, "owner_chat_id": OWNER, "installer_chat_ids": [INSTALLER]}
    cfg.update(extra)
    tg.save_config(cfg, home)


def test_gui_chu_sends_to_owner_with_link(home: Path) -> None:
    _cfg(home)
    api = Fake()
    assert thong_bao.gui_chu("Em đã soạn xong bài tuần này, anh/chị xem giúp em.", "tuan-nay", can_duyet=True, api=api, home=home)
    assert api.chats() == [OWNER]
    text = api.calls[0][1]["text"]
    assert text.endswith("?the=tuan-nay")
    assert tg.DEFAULT_OFFICE_URL + "/?the=tuan-nay" in text


def test_link_prefers_tunnel_then_config(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cfg(home, office_url="https://cfg.example")
    api = Fake()
    thong_bao.gui_chu("Em chào anh/chị", "a", can_duyet=True, api=api, home=home)
    assert api.calls[0][1]["text"].endswith("https://cfg.example/?the=a")
    monkeypatch.setattr(thong_bao, "read_tunnel_state", lambda *a, **k: {"public_url": "https://t.example/"})
    api2 = Fake()
    thong_bao.gui_chu("Em chào anh/chị", "a", can_duyet=True, api=api2, home=home)
    assert api2.calls[0][1]["text"].endswith("https://t.example/?the=a")


def test_no_token_in_link(home: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    _cfg(home)
    monkeypatch.setattr(thong_bao, "read_tunnel_state", lambda *a, **k: {"public_url": "https://t.example", "token": "SECRETX"})
    api = Fake()
    thong_bao.gui_chu("Em chào anh/chị", "a", can_duyet=True, api=api, home=home)
    text = api.calls[0][1]["text"]
    assert "token=" not in text and "SECRETX" not in text and TOKEN not in text


def test_gui_chu_without_the_has_no_link(home: Path) -> None:
    _cfg(home)
    api = Fake()
    assert thong_bao.gui_chu("Em chào anh/chị", can_duyet=True, api=api, home=home)
    assert "?the=" not in api.calls[0][1]["text"]


def test_tin_khong_can_duyet_khong_toi_dien_thoai_chu(home: Path) -> None:
    """Chủ dặn 14/12/2026: điện thoại chỉ nhận địa chỉ web mới và việc cần duyệt. Bên gọi coi như đã xong, không gửi lại."""
    _cfg(home)
    api = Fake()
    assert thong_bao.gui_chu("Mọi thứ ổn.", "tuan-nay", api=api, home=home) is True
    assert api.calls == []


def test_gui_chu_rejects_technical(home: Path) -> None:
    _cfg(home)
    api = Fake()
    with pytest.raises(ValueError, match="tin kỹ thuật đi kênh người cài đặt"):
        thong_bao.gui_chu("Anh/chị mở PowerShell giúp em", can_duyet=True, api=api, home=home)
    assert api.calls == []


def test_not_configured_returns_false(home: Path) -> None:
    api = Fake()
    assert thong_bao.gui_chu("Em chào anh/chị", can_duyet=True, api=api, home=home) is False
    assert thong_bao.gui_nguoi_cai_dat("lỗi", api=api, home=home) is False
    tg.save_config({"token": TOKEN}, home)
    assert thong_bao.gui_chu("Em chào anh/chị", can_duyet=True, api=api, home=home) is False
    assert thong_bao.gui_nguoi_cai_dat("lỗi", api=api, home=home) is False
    tg.save_config({"owner_chat_id": OWNER, "installer_chat_ids": [INSTALLER]}, home)
    assert thong_bao.gui_chu("Em chào anh/chị", can_duyet=True, api=api, home=home) is False
    assert thong_bao.gui_nguoi_cai_dat("lỗi", api=api, home=home) is False
    assert api.calls == []


def test_telegram_error_returns_false(home: Path) -> None:
    _cfg(home)
    bad = Fake(fail=True)
    assert thong_bao.gui_chu("Em chào anh/chị", can_duyet=True, api=bad, home=home) is False
    assert thong_bao.gui_nguoi_cai_dat("lỗi", api=bad, home=home) is False


def test_installer_only_to_installers_never_owner(home: Path) -> None:
    _cfg(home, installer_chat_ids=[INSTALLER, OWNER, 8888])
    api = Fake()
    assert thong_bao.gui_nguoi_cai_dat("Lỗi PowerShell .ps1 token", api=api, home=home)
    assert api.chats() == [INSTALLER, 8888]
    _cfg(home, installer_chat_ids=[OWNER])
    api2 = Fake()
    assert thong_bao.gui_nguoi_cai_dat("x", api=api2, home=home) is False
    assert api2.calls == []


def test_installer_partial_success(home: Path) -> None:
    _cfg(home, installer_chat_ids=[1, 2])

    class Half(Fake):
        def call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 15.0) -> Any:
            if (payload or {}).get("chat_id") == 1:
                raise tg.TelegramError("x")
            return super().call(method, payload)

    api = Half()
    assert thong_bao.gui_nguoi_cai_dat("x", api=api, home=home) is True
    assert api.chats() == [2]


def test_message_length_capped(home: Path) -> None:
    _cfg(home)
    api = Fake()
    thong_bao.gui_chu("Em " + "a" * 9000, "t", can_duyet=True, api=api, home=home)
    thong_bao.gui_nguoi_cai_dat("b" * 9000, api=api, home=home)
    assert all(len(p["text"]) <= tg.MAX_MESSAGE_CHARS for _, p in api.calls)


def test_wording_gate() -> None:
    f = thong_bao.loi_ky_thuat
    assert f("Anh/chị chọn vai nào") == ["vai"]
    assert f("Áo vải đẹp lắm") == []
    assert f("Ôm đôi vai") == []
    assert f("Em nhờ người cài đặt kiểm tra giúp") == []
    assert f("Bài này bùng nổ, viral") == ["viral", "bùng nổ"] or set(f("Bài này bùng nổ, viral")) == {"viral", "bùng nổ"}
    assert "token" in f("TOKEN hết hạn") and "session" in f("Session hết")
    assert "Làn Đỏ" in f("Việc này thuộc Làn Đỏ")
    assert "Lv" in f("Lv2") and "OPUS" in f("opus 5")
    assert "phiếu" in f("Phiếu duyệt")
    for bad in ["PowerShell", "terminal", "cmd", "chạy lệnh", "chép tệp", "sửa tệp", "cài lại", "khởi động lại máy",
                "chạy a.ps1", "file x.py", "ở C:\\Code", "Claude Code"]:
        assert f(f"Anh/chị {bad} giúp"), bad
    nfd = unicodedata.normalize("NFD", "Làn Đỏ")
    assert f(nfd) == ["Làn Đỏ"]
    assert f("") == []


def test_cli_installer_idempotent_and_remove(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    from ai_office import cli

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "reg"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    tg.save_config({"token": TOKEN})
    assert cli.main(["telegram", "nguoi-cai-dat", "--chat-id", "555"]) == 0
    assert cli.main(["telegram", "nguoi-cai-dat", "--chat-id", "555"]) == 0
    assert tg.load_config()["installer_chat_ids"] == [555]
    assert tg.load_config()["token"] == TOKEN
    assert TOKEN not in capsys.readouterr().out
    assert cli.main(["telegram", "nguoi-cai-dat", "--chat-id", "555", "--xoa"]) == 0
    assert tg.load_config()["installer_chat_ids"] == []
    assert cli.main(["telegram", "nguoi-cai-dat", "--chat-id", "abc"]) == 1
    json.dumps(tg.load_config())


def test_set_token_keeps_installer_ids(tmp_path: Path) -> None:
    h = tmp_path / "home"
    tg.set_token(TOKEN, "bot_a", h)
    cfg = tg.load_config(h)
    cfg["installer_chat_ids"] = [555]
    cfg["owner_chat_id"] = OWNER
    tg.save_config(cfg, h)
    tg.set_token("987654321:" + "B" * 35, "bot_b", h)
    cfg = tg.load_config(h)
    assert cfg["installer_chat_ids"] == [555]
    assert "owner_chat_id" not in cfg
