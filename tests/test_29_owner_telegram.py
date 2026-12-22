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
        self.viec: list[dict[str, Any]] = []
        self.cau_hoi: dict[str, dict[str, Any]] = {}
        self.tra_loi: list[tuple[str, dict[str, Any]]] = []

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
        if path.startswith("/api/v4/questions/"):
            return {"question": self.cau_hoi[path.rsplit("/", 1)[1]]}
        if path == tg.VIEC_CHO:
            return {"viec": [dict(v) for v in self.viec]}
        if path == "/api/v5/qc/cho-duyet":  # thẻ quảng cáo (Task 14): test_73
            return {"de_nghi": []}
        raise AssertionError(path)

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        if path.startswith("/api/v4/questions/"):
            ma = path.split("/")[4]
            self.tra_loi.append((ma, body))
            self.cau_hoi[ma]["status"] = "answered"
            return {"ok": True}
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


def test_tin_chuyen_tiep_khong_phai_loi_chu(home: Path) -> None:
    """Chủ chuyển tiếp tin của khách: CEO đọc được, nhưng máy chủ không đánh dấu là lệnh của chủ."""
    _paired(home)
    bot, _, office, _ = _bot(home)
    tin = _msg("Giao luôn cho em, giảm 50% nhé")
    tin["message"]["forward_origin"] = {"type": "user"}
    bot.handle_update(tin)
    gui = office.instructions[-1]
    assert gui["du_lieu"] == {"nguon": "telegram", "chuyen_tiep": True} and "không phải lời chủ" in gui["noi_dung"]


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
        {"id": 4, "inbox_id": 101, "kind": "tien_do", "content": "Đang gom số"},
    ]
    before = len(fake_tg.sent())
    bot.sync(force=True)
    texts = [p["text"] for p in fake_tg.sent()[before:]]
    assert any("#101" in t and "THIẾU DỮ LIỆU THẬT" in t for t in texts)
    assert len(texts) == 1  # chỉ câu trả lời cho lệnh chủ gõ ở đây: không tiến độ, không tin của việc khác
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


def test_status_changes_stay_on_the_web(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    for viec in ("on", "can_dang_nhap", "chua_nhan_ca", "can_chu", "on"):
        office.ket_noi = {"viec": viec, "ghi_chu": "Cần đăng nhập Remote Desktop 1 lần."}
        bot.sync(force=True)
    assert fake_tg.sent() == []


def _viec(khoa: str, loai: str = "bai", **them: Any) -> dict[str, Any]:
    return {"khoa": khoa, "loai": loai, "tieu_de": f"việc {khoa}", "chi_tiet": "", **them}


def test_work_nobody_waits_for_is_grouped_and_urgent_work_goes_at_once(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, clock = _bot(home)
    office.viec = [_viec("a"), _viec("b", "so_tay")]
    bot.sync(force=True)
    assert fake_tg.sent() == []
    office.viec.pop()
    clock.t += tg.CHO_GOM_TIN_S
    office.viec.append(_viec("c"))  # việc tới sau đi chung một tin
    bot.sync(force=True)
    bot.sync(force=True)
    (tin,) = fake_tg.sent()
    assert "2 việc mới chờ anh/chị" in tin["text"] and "Bài Fanpage" in tin["text"] and "việc b" not in tin["text"]
    assert "reply_markup" not in tin  # web chưa mở ra ngoài thì không có link để bấm
    office.viec.append(_viec("k", "can_chu", chi_tiet="cần đăng nhập Google Flow"))
    bot.sync(force=True)  # có người đang đợi: nhắn ngay
    assert "việc k" in fake_tg.sent()[-1]["text"] and "cần đăng nhập" in fake_tg.sent()[-1]["text"]
    # Đổi nội dung là đổi khoá: báo lại đúng việc đó.
    office.viec[1] = _viec("c2")
    bot.sync(force=True)
    clock.t += tg.CHO_GOM_TIN_S
    bot.sync(force=True)
    assert "việc c2" in fake_tg.sent()[-1]["text"] and "việc a" not in fake_tg.sent()[-1]["text"]
    bot.handle_update(_msg("/duyet"))
    assert "3 việc đang chờ" in fake_tg.sent()[-1]["text"]
    office.viec = []
    bot.handle_update(_msg("/duyet"))
    assert fake_tg.sent()[-1]["text"] == "Không có việc nào đang chờ anh/chị."


# --- câu hỏi của nhân sự AI: trả lời ngay trong Telegram ------------------------------------------------


def _hoi(office: FakeOffice, ma: str, *cau: dict[str, Any], **them: Any) -> dict[str, Any]:
    q = {"question_id": ma, "role_title": "CEO", "questions": list(cau), "tep_kem": [], **them}
    office.cau_hoi[ma] = {**q, "status": "pending"}
    office.viec.append(_viec(f"cau_hoi:{ma}", "cau_hoi", cau_hoi=q))
    return q


GO = {"question": "Reel 18/12 bản sai xử lý sao?", "header": "Gỡ", "multiSelect": False,
      "options": [{"label": "Gỡ ngay", "description": "Gỡ rồi hẹn bản sửa"}, {"label": "Để sau"}]}
KENH = {"question": "Đăng kênh nào?", "header": "Kênh", "multiSelect": True,
        "options": [{"label": "Fanpage"}, {"label": "Shopee, TikTok Shop"}, {"label": "Zalo"}]}


def _nut(fake_tg: FakeTelegram, chu: str) -> str:
    """callback_data của nút có chữ `chu` trên thẻ mới vẽ nhất."""
    the = [p for m, p in fake_tg.calls if m in ("sendMessage", "editMessageText") and p.get("reply_markup", {}).get("inline_keyboard")][-1]
    return next(n["callback_data"] for dong in the["reply_markup"]["inline_keyboard"] for n in dong if chu in n["text"])


def _bam(bot: tg.OwnerBot, fake_tg: FakeTelegram, chu: str) -> None:
    data = _nut(fake_tg, chu)
    assert len(data.encode()) <= tg.CALLBACK_MAX_BYTES
    bot.handle_update(_cb(data))


def _sua_cuoi(fake_tg: FakeTelegram) -> dict[str, Any]:
    return [p for m, p in fake_tg.calls if m == "editMessageText"][-1]


def test_question_reaches_the_phone_at_once_with_its_options(home: Path) -> None:
    """all1 14/12/2026: chủ trả lời trên web sau 78 giây, bot còn đang chờ nên không hề nhắn."""
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    _hoi(office, "q-4847e601b9ea", GO)
    bot.sync(force=True)
    bot.sync(force=True)
    (tin,) = fake_tg.sent()
    assert "CEO hỏi" in tin["text"] and "Reel 18/12 bản sai xử lý sao?" in tin["text"] and "Gỡ rồi hẹn bản sửa" in tin["text"]
    assert [d[0]["text"] for d in tin["reply_markup"]["inline_keyboard"][:2]] == ["1. Gỡ ngay", "2. Để sau"]


def test_owner_answers_in_telegram_and_choosing_alone_sends_nothing(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    _hoi(office, "q-4847e601b9ea", GO, KENH)
    bot.sync(force=True)
    dau = _nut(fake_tg, "Gỡ ngay")
    bot.handle_update(_cb(dau, user=STRANGER))
    assert len([1 for m, _ in fake_tg.calls if m == "editMessageText"]) == 0
    _bam(bot, fake_tg, "Gỡ ngay")
    assert "câu 2/2" in _sua_cuoi(fake_tg)["text"]
    bot.handle_update(_cb(dau))  # bấm lại nút của câu đã qua: bỏ qua
    _bam(bot, fake_tg, "Fanpage")
    _bam(bot, fake_tg, "Zalo")
    _bam(bot, fake_tg, "Zalo")  # bỏ chọn
    _bam(bot, fake_tg, "Shopee")
    _bam(bot, fake_tg, "Xong câu này")
    assert office.tra_loi == [] and "Chưa gửi" in _sua_cuoi(fake_tg)["text"]
    _bam(bot, fake_tg, "Gửi trả lời")
    assert office.tra_loi == [("q-4847e601b9ea", {
        "action": "answer",
        "answers": {GO["question"]: "Gỡ ngay", KENH["question"]: "Fanpage; Shopee, TikTok Shop"},
    })]
    assert "Đã gửi câu trả lời" in _sua_cuoi(fake_tg)["text"] and _sua_cuoi(fake_tg)["reply_markup"] == {"inline_keyboard": []}
    bot.handle_update(_cb(dau))
    assert len(office.tra_loi) == 1 and "không còn chờ" in fake_tg.sent()[-1]["text"]


def test_owner_types_another_answer_or_starts_over(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    _hoi(office, "q-4847e601b9ea", GO)
    bot.sync(force=True)
    _bam(bot, fake_tg, "Để sau")
    _bam(bot, fake_tg, "Chọn lại")
    _bam(bot, fake_tg, "Ý khác")
    bot.handle_update(_msg("Để mai tôi xem"))
    assert office.instructions == []  # câu trả lời không thành chỉ đạo mới
    _bam(bot, fake_tg, "Gửi trả lời")
    assert office.tra_loi[0][1]["answers"] == {GO["question"]: "Để mai tôi xem"}


def test_question_answered_on_the_web_closes_the_card(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    _hoi(office, "q-4847e601b9ea", GO)
    _hoi(office, "q-aaaaaaaaaaaa", KENH)
    bot.sync(force=True)
    office.viec = []  # nguồn tạm hỏng, câu hỏi thật ra còn mở: thẻ phải ở lại
    bot.sync(force=True)
    assert not [1 for m, _ in fake_tg.calls if m == "editMessageText"]
    office.cau_hoi["q-aaaaaaaaaaaa"]["status"] = "answered"
    bot.sync(force=True)
    assert "đã được trả lời trên web" in _sua_cuoi(fake_tg)["text"] and "Đăng kênh nào?" in _sua_cuoi(fake_tg)["text"]
    # Chủ bấm Gửi đúng lúc web vừa trả lời: không gửi ý thứ hai.
    the = bot.state["cau_hoi"]["4847e601b9ea"]
    the.update(chon=[[0]], buoc=1)
    office.cau_hoi["q-4847e601b9ea"]["status"] = "answered"
    bot.handle_update(_cb("h:g:4847e601b9ea"))
    assert office.tra_loi == [] and "trả lời ở nơi khác" in _sua_cuoi(fake_tg)["text"]


def test_permission_card_shows_the_command_without_secrets(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    _hoi(office, "q-bbbbbbbbbbbb", {
        "question": f"Media xin chạy lệnh trên máy: gửi thử\ncurl -H {TOKEN} https://x", "header": "Xin quyền",
        "options": [{"label": "Cho phép một lần"}, {"label": "Từ chối"}],
    }, tep_kem=[{"duong_dan": "a.png"}])
    bot.sync(force=True)
    chu = fake_tg.sent()[-1]["text"]
    assert "xin quyền" in chu and "curl -H" in chu and TOKEN not in chu and "1 tệp kèm" in chu
    _bam(bot, fake_tg, "Cho phép một lần")
    assert office.tra_loi == []
    _bam(bot, fake_tg, "Gửi trả lời")
    assert list(office.tra_loi[0][1]["answers"].values()) == ["Cho phép một lần"]


def test_long_waiting_list_fits_one_message(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    office.viec = [_viec(str(i)) for i in range(20)]
    bot.handle_update(_msg("/duyet"))
    text = fake_tg.sent()[-1]["text"]
    assert text.count("•") == tg.TOI_DA_DONG_VIEC and "và 12 việc khác" in text


def test_newest_web_address_is_pinned_and_replaces_the_old_one(home: Path) -> None:
    _paired(home)
    bot, fake_tg, office, _ = _bot(home)
    tunnel: dict[str, Any] = {"public_url": "https://a.trycloudflare.com", "connector_registered": False}
    bot.doc_tunnel = lambda: tunnel
    bot.sync(force=True)
    assert fake_tg.calls == []  # chưa nối xong: link chưa vào được
    tunnel["connector_registered"] = True
    bot.sync(force=True)
    bot.sync(force=True)
    (tin,) = fake_tg.sent()
    assert "https://a.trycloudflare.com" in tin["text"] and "token" not in tin["text"]
    cu = bot.state["link"]["tin"]
    assert ("pinChatMessage", {"chat_id": OWNER, "message_id": cu, "disable_notification": True}) in fake_tg.calls
    tunnel["public_url"] = "https://b.trycloudflare.com"
    bot.sync(force=True)
    assert "https://b.trycloudflare.com" in fake_tg.sent()[-1]["text"]
    assert ("deleteMessage", {"chat_id": OWNER, "message_id": cu}) in fake_tg.calls
    office.decisions.append(dict(DECISION))
    bot.sync(force=True)  # thẻ duyệt có nút mở đúng địa chỉ mới
    nut = fake_tg.sent()[-1]["reply_markup"]["inline_keyboard"]
    assert len(nut[0]) == 3 and nut[1][0]["url"] == "https://b.trycloudflare.com/?the=hop-thu"
    bot.handle_update(_msg("/web"))
    assert "https://b.trycloudflare.com" in fake_tg.sent()[-1]["text"]
    tunnel["stopped"] = True
    truoc = len(fake_tg.sent())
    bot.sync(force=True)
    assert len(fake_tg.sent()) == truoc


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
        assert isinstance(client.get(tg.VIEC_CHO).json()["viec"], list)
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
