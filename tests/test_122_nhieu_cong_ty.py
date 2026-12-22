"""Nhiều công ty trên một máy: lời gọi của công ty nào vào đúng kho công ty đó, và mỗi công ty chạy riêng."""
from __future__ import annotations

import json
import socket
import sqlite3
import threading
import time
from pathlib import Path
from typing import Any

import pytest

from ai_office import duyet_chat, lenh_chu, nhieu_cong_ty as nct, owner_telegram as tg
from ai_office.hooks import office_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.workspace_manager import _registry_file_path, _write_json_atomic, list_registered_companies

MA_CHU = "chu-secret-0123456789abcdef"
MA_PHIEU = "261222-01"


def _cong_ranh() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


def _tao_cong_ty(goc: Path, ma: str) -> Path:
    root = goc / ma
    (root / "ops").mkdir(parents=True)
    (root / "tasks").mkdir()
    (root / "company.json").write_text(
        json.dumps({"slug": ma, "display_name": f"Công ty {ma[-1].upper()}", "roster_preset": "modular_v5"}), encoding="utf-8"
    )
    (root / "ops" / "so-phien.md").write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n"
        "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n|---|---|---|---|---|---|---|---|\n"
        f"| CEO |  | ceo | local_{ma} | phien-ceo-{ma} | opus | 2026-12-22 | ĐANG DÙNG |\n\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )
    store = OfficeMemoryStore(db_path=root / ".memory" / "office_brain.db", office_root=root, enable_neural=False)
    try:
        ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
        luc = "2026-12-22T03:00:00+00:00"
        ops.conn.execute(
            "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, status, "
            "requires_ceo_approval, created_at, updated_at) VALUES (?, 'x', ?, 'content', 'leader', 'awaiting_ceo', 1, ?, ?)",
            (MA_PHIEU, f"Việc của {ma}", luc, luc),
        )
        ops.conn.commit()
    finally:
        store.close()
    return root


def _so_may(goc: Path, chinh: str = "cty-a", **trang_thai: str) -> dict[str, Any]:
    return {
        "engine_root": None,
        "active_company": chinh,
        "companies": {
            ma: {"slug": ma, "display_name": f"Công ty {ma[-1].upper()}", "workspace_path": str(goc / ma), "status": tt}
            for ma, tt in {"cty-a": "active", "cty-b": "paused", **trang_thai}.items()
        },
    }


@pytest.fixture()
def hai(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    for bien in ("AI_OFFICE_CORE_URL", "AI_OFFICE_PIXEL_URL", "PIXEL_OFFICE_INTERNAL_URL"):
        monkeypatch.delenv(bien, raising=False)
    monkeypatch.setattr(tg, "read_standalone_token", lambda *a, **k: MA_CHU)
    ws = {ma: _tao_cong_ty(tmp_path, ma) for ma in ("cty-a", "cty-b")}
    _registry_file_path().parent.mkdir(parents=True, exist_ok=True)
    _write_json_atomic(_registry_file_path(), _so_may(tmp_path))
    return ws


@pytest.fixture()
def chay(monkeypatch: pytest.MonkeyPatch):
    """Chạy máy chủ thật của một công ty ở cổng bất kỳ."""
    import uvicorn

    from ai_office.webapp.server import create_app

    dang: list[tuple[Any, threading.Thread]] = []

    def mo(root: Path) -> int:
        cong = _cong_ranh()
        app = create_app(office_root=root, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=MA_CHU)
        sv = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=cong, log_level="error"))
        t = threading.Thread(target=sv.run, daemon=True)
        t.start()
        han = time.monotonic() + 60
        while not sv.started and time.monotonic() < han:
            time.sleep(0.05)
        assert sv.started
        dang.append((sv, t))
        return cong

    yield mo
    for sv, t in dang:
        sv.should_exit = True
        t.join(timeout=10)


def _doc(root: Path, sql: str) -> list[tuple[Any, ...]]:
    c = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        return c.execute(sql).fetchall()
    finally:
        c.close()


def _phieu(root: Path) -> str:
    return _doc(root, f"SELECT status FROM office_tasks WHERE task_code = '{MA_PHIEU}'")[0][0]


def _hoi(root: Path, ma: str) -> dict[str, Any] | None:
    cau = [{"question": f"[{ma}] Giảm giá còn 99k nhé?", "header": "Giá", "options": [{"label": "Đồng ý"}, {"label": "Không"}]}]
    return office_hook.handle_ask_user_question_pre_tool(
        {"session_id": f"phien-ceo-{ma}", "tool_name": "AskUserQuestion", "tool_input": {"questions": cau}},
        root, root / ".claude" / "state", max_wait_sec=0.5, poll_interval_sec=0.1,
    )


# --- sổ máy ---------------------------------------------------------------------------------------------------------


def test_dia_chi_theo_cong_ty(hai: dict[str, Path], tmp_path: Path) -> None:
    a, b = hai["cty-a"], hai["cty-b"]
    assert (nct.dia_chi_may_chu(a), nct.dia_chi_web(a)) == ("http://127.0.0.1:8080", "http://127.0.0.1:3100")
    assert (nct.dia_chi_may_chu(b), nct.dia_chi_web(b)) == ("", "")  # đang tạm dừng: không gọi nhờ công ty A
    assert nct.dia_chi_may_chu(tmp_path / "chua-ghi-so") == "http://127.0.0.1:8080"
    assert nct.dau_cong_ty(b) == {nct.DAU_CONG_TY: "cty-b"} and nct.dau_cong_ty(tmp_path) == {}


def test_bat_them_cong_ty_khong_dung_cong_ty_dang_chay(hai: dict[str, Path]) -> None:
    ct = nct.bat("cty-b")
    assert not ct.chinh and ct.cong_core in nct.DAI_CORE and ct.cong_web in nct.DAI_WEB
    so = list_registered_companies()
    assert so["active_company"] == "cty-a" and {m: e["status"] for m, e in so["companies"].items()} == {"cty-a": "active", "cty-b": "active"}
    assert [c.ma for c in nct.dang_chay()] == ["cty-a", "cty-b"]
    assert nct.dia_chi_may_chu(hai["cty-b"]) == ct.may_chu and nct.dia_chi_may_chu(hai["cty-a"]) == "http://127.0.0.1:8080"
    assert nct.bat("cty-b") == ct  # bật lại giữ nguyên cổng
    nct.tam_dung("cty-b")
    assert nct.dia_chi_may_chu(hai["cty-b"]) == "" and [c.ma for c in nct.dang_chay()] == ["cty-a"]
    with pytest.raises(ValueError, match="cửa vào chung"):
        nct.tam_dung("cty-a")
    with pytest.raises(KeyError):
        nct.bat("khong-co")


def test_ba_cong_ty_khong_trung_cong(hai: dict[str, Path], tmp_path: Path) -> None:
    _tao_cong_ty(tmp_path, "cty-c")
    _write_json_atomic(_registry_file_path(), _so_may(tmp_path, **{"cty-c": "paused"}))
    ds = [nct.bat("cty-b"), nct.bat("cty-c")]
    assert len({c.cong_core for c in ds} | {8080}) == 3 and len({c.cong_web for c in ds} | {3100}) == 3


# --- không lẫn công ty ------------------------------------------------------------------------------------------------


def test_cau_hoi_va_loi_duyet_khong_sang_cong_ty_khac(hai: dict[str, Path], chay, monkeypatch: pytest.MonkeyPatch) -> None:
    """Đúng tình huống 22/12/2026: chỉ công ty A có máy chủ, CEO công ty B hỏi chủ rồi chủ gõ "Duyệt <mã>"."""
    a, b = hai["cty-a"], hai["cty-b"]
    monkeypatch.setattr(nct, "CONG_CHINH", (chay(a), 9))
    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)
    monkeypatch.setattr(office_hook, "QUESTION_TEAM_GIVE_UP_S", 0.3)
    monkeypatch.setattr(duyet_chat, "HAN_GIO", 60.0)  # máy bận: máy chủ thật trong bài thử trả lời chậm hơn 5 giây

    _hoi(b, "cty-b")
    assert _doc(a, "SELECT session_id FROM office_questions") == []
    assert [r[0] for r in _doc(b, "SELECT session_id FROM office_questions")] == ["phien-ceo-cty-b"]

    lenh = duyet_chat.LenhDuyet("duyet", MA_PHIEU, "", f"Duyệt {MA_PHIEU}")
    cau = duyet_chat.ap_lenh(lenh, api=duyet_chat._api_mac_dinh({}, b))
    assert "chưa nhận" in cau and "tạm dừng" in cau
    assert (_phieu(a), _phieu(b)) == ("awaiting_ceo", "awaiting_ceo")
    # Công ty A thì vẫn duyệt như cũ.
    assert duyet_chat.ap_lenh(lenh, api=duyet_chat._api_mac_dinh({}, a)).startswith("Đã ghi")
    assert (_phieu(a), _phieu(b)) == ("done", "awaiting_ceo")


def test_may_chu_tu_choi_loi_goi_cua_cong_ty_khac(hai: dict[str, Path], chay) -> None:
    """Kể cả khi địa chỉ bị trỏ nhầm: máy chủ công ty A không nhận lời duyệt mang danh công ty B."""
    cong = chay(hai["cty-a"])
    nham = tg.OfficeApi(f"http://127.0.0.1:{cong}", cong_ty="cty-b")
    with pytest.raises(tg.OfficeError, match="không phải cty-b") as loi:
        nham.post(f"/api/v4/tasks/{MA_PHIEU}/ceo-verdict", {"verdict": "approve", "actor_name": "x"})
    assert loi.value.status == 409 and _phieu(hai["cty-a"]) == "awaiting_ceo"
    for _ in range(120):  # từ chối mà chưa đọc hết thân thì khoảng 3% lần Windows cắt kết nối, câu báo sai thành "chưa chạy"
        with pytest.raises(tg.OfficeError, match="không phải cty-b"):
            nham.post(f"/api/v4/tasks/{MA_PHIEU}/ceo-verdict", {"verdict": "approve", "note": "x" * 3000})
    assert office_hook._enqueue_web_question(f"http://127.0.0.1:{cong}", {"questions": [{"question": "x"}]}, hai["cty-b"]) is None
    assert tg.OfficeApi(f"http://127.0.0.1:{cong}", cong_ty="cty-a").get("/api/v4/questions/pending")["questions"] == []


def test_hai_cong_ty_cung_chay_moi_ben_mot_kho(hai: dict[str, Path], chay, monkeypatch: pytest.MonkeyPatch) -> None:
    a, b = hai["cty-a"], hai["cty-b"]
    nct.bat("cty-b")
    so = list_registered_companies()
    so["companies"]["cty-b"]["cong"] = {"core": chay(b), "web": 9}
    _write_json_atomic(_registry_file_path(), so)
    monkeypatch.setattr(nct, "CONG_CHINH", (chay(a), 9))
    monkeypatch.delenv("AI_OFFICE_DISABLE_HTTP_PUSH", raising=False)
    monkeypatch.setattr(office_hook, "QUESTION_TEAM_GIVE_UP_S", 0.3)
    for ma in ("cty-a", "cty-b"):
        _hoi(hai[ma], ma)
        assert [r[0] for r in _doc(hai[ma], "SELECT session_id FROM office_questions")] == [f"phien-ceo-{ma}"]
    goi = lenh_chu._goi_web(b)
    goi.post(f"/api/v4/tasks/{MA_PHIEU}/ceo-verdict", {"verdict": "approve", "actor_name": "x"})
    assert (_phieu(a), _phieu(b)) == ("awaiting_ceo", "done")
    assert nct.goi(nct.dang_chay()[1], "/api/v4/workspaces")["active_company"] == "cty-b"


# --- đường của trang web ------------------------------------------------------------------------------------------------


@pytest.fixture()
def web(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch):
    from fastapi.testclient import TestClient

    from ai_office.webapp import cong_ty_routes
    from ai_office.webapp.server import create_app

    goi: list[str] = []
    monkeypatch.setenv(cong_ty_routes.BIEN_CHAY_RIENG, "1")
    monkeypatch.setattr(nct, "nho_bat", lambda ma: goi.append(ma) or "da_bat")
    monkeypatch.setattr(nct, "CONG_CHINH", (9, 9))
    app = create_app(office_root=hai["cty-a"], enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=MA_CHU)
    with TestClient(app) as c:
        yield c, goi


CHU = {"X-VanPhong-Chu": MA_CHU}


def test_tao_cong_ty_moi_khong_dung_cong_ty_dang_mo(web, hai: dict[str, Path]) -> None:
    c, goi = web
    kq = c.post("/api/v4/workspaces/create", json={"display_name": "Tiệm Bánh Mây", "industry_template": "an-uong"}).json()
    assert kq["ok"] and kq["created"] and kq["chay_rieng"] and kq["active_company"] == "tiem-banh-may", kq
    assert goi == ["tiem-banh-may"]
    so = list_registered_companies()
    assert so["active_company"] == "cty-a" and so["companies"]["cty-a"]["status"] == "active"
    assert so["companies"]["tiem-banh-may"]["status"] == "active" and so["companies"]["tiem-banh-may"]["cong"]
    # Máy chủ này vẫn phục vụ đúng công ty A, và không cho đổi kho giữa chừng.
    assert c.get("/api/v4/workspaces").json()["active_company"] == "cty-a"
    assert c.post("/api/v4/workspaces/switch", json={"slug": "tiem-banh-may"}).status_code == 409


def test_danh_sach_bat_tam_dung(web) -> None:
    c, goi = web
    ds = {x["slug"]: x for x in c.get("/api/v5/cong-ty").json()["cong_ty"]}
    assert (ds["cty-a"]["chinh"], ds["cty-a"]["bat"], ds["cty-b"]["bat"], ds["cty-b"]["dang_chay"]) == (True, True, False, False)
    assert c.post("/api/v5/cong-ty/cty-b/bat").status_code == 403  # chỉ chủ
    assert c.post("/api/v5/cong-ty/cty-b/bat", headers=CHU).json() == {"ok": True, "dang_chay": False} and goi == ["cty-b"]
    assert {x["slug"]: x["bat"] for x in c.get("/api/v5/cong-ty").json()["cong_ty"]} == {"cty-a": True, "cty-b": True}
    assert c.post("/api/v5/cong-ty/khong-co/bat", headers=CHU).status_code == 404
    assert c.post("/api/v5/cong-ty/cty-a/tam-dung", headers=CHU).status_code == 400
    assert c.post("/api/v5/cong-ty/cty-b/tam-dung", headers=CHU).json() == {"ok": True}
    assert nct.dia_chi_may_chu(list_registered_companies()["companies"]["cty-b"]["workspace_path"]) == ""


def test_so_viec_cho_cua_cong_ty_khac(hai: dict[str, Path], chay) -> None:
    from ai_office.webapp.cong_ty_routes import _hoi

    nct.bat("cty-b")
    so = list_registered_companies()
    so["companies"]["cty-b"]["cong"] = {"core": chay(hai["cty-b"]), "web": 9}
    _write_json_atomic(_registry_file_path(), so)
    b = nct.dang_chay()[1]
    assert _hoi(b) == ("cty-b", True, 1)  # đúng một phiếu đang chờ chủ


# --- bot Telegram: một bot, nhiều công ty ------------------------------------------------------------------------------


@pytest.fixture()
def bot_hai(tmp_path: Path):
    from test_29_owner_telegram import OWNER, TOKEN, Clock, FakeOffice, FakeTelegram

    nha = tmp_path / "nha-bot"
    tg.save_config({"token": TOKEN, "bot_username": "b", "owner_id": OWNER, "owner_chat_id": OWNER}, nha)
    a, b, fake = FakeOffice(), FakeOffice(), FakeTelegram()
    goc_b = b.get
    b.get = lambda path: {**goc_b(path), **({"thu_muc": "C:/CongTyAI/cty-b"} if path.endswith("cay-phien") else {})}  # type: ignore[method-assign]
    ds = [tg.CongTyBot("cty-a", "Công ty A", a), tg.CongTyBot("cty-b", "Công ty B", b)]
    bot = tg.OwnerBot(tg=fake, office=a, home=nha, clock=Clock(), cac_cong_ty=lambda: list(ds))  # type: ignore[arg-type]
    return bot, fake, a, b, ds


def _de_xuat_do(ten: str) -> dict[str, Any]:
    return {"decision_id": "RED-20261222-01", "state": "pending", "proposal": ten, "department": "Marketing", "lane": "Làn Đỏ", "date": "2026-12-22"}


def test_bot_moi_the_ve_dung_cong_ty(bot_hai) -> None:
    from test_29_owner_telegram import _cb

    bot, fake, a, b, ds = bot_hai
    a.decisions, b.decisions = [_de_xuat_do("việc của A")], [_de_xuat_do("việc của B")]  # hai công ty trùng mã đề xuất
    bot.sync(force=True)
    the = [m for m in fake.sent() if "RED-20261222-01" in m["text"]]
    assert [m["text"].splitlines()[0] for m in the] == ["🏢 Công ty A", "🏢 Công ty B"]
    nut = [m["reply_markup"]["inline_keyboard"][0][0]["callback_data"] for m in the]
    assert nut[0] != nut[1]
    bot.handle_update(_cb(nut[1]))  # Duyệt trên thẻ của B
    bot.handle_update(_cb(fake.sent()[-1]["reply_markup"]["inline_keyboard"][0][0]["callback_data"]))
    assert (len(a.verdicts), len(b.verdicts)) == (0, 1) and b.verdicts[0]["action"] == "approve"
    bot.handle_update(_cb(nut[0]))
    ds.reverse()  # đổi công ty chính: thẻ cũ vẫn thuộc công ty cũ, kể cả khi gửi lại thẻ cùng mã
    b.decisions = [_de_xuat_do("việc mới của B")]
    bot.state["cong_ty"]["C:/CongTyAI/cty-b"]["da_gui"] = []
    bot.sync(force=True)
    assert bot._thuoc(nut[0].split(":")[2]) == "cty-a"
    ds.reverse()
    ds.pop()  # chỉ còn công ty A chạy: thẻ của B bấm vào không được ghi sang A
    bot.handle_update(_cb(nut[1]))
    assert "tạm dừng" in fake.sent()[-1]["text"] and (len(a.verdicts), len(b.verdicts)) == (0, 1)


def test_bot_tin_go_ve_cong_ty_dang_chon_hay_tin_dang_tra_loi(bot_hai) -> None:
    from test_29_owner_telegram import _cb, _msg

    bot, fake, a, b, _ = bot_hai
    bot.handle_update(_msg("Báo cáo hôm nay"))
    assert (len(a.instructions), len(b.instructions)) == (1, 0) and fake.sent()[-1]["text"].startswith("🏢 Công ty A")
    bot.handle_update(_msg("/congty"))
    chon_b = fake.sent()[-1]["reply_markup"]["inline_keyboard"][1][0]
    assert chon_b["text"] == "Công ty B"
    bot.handle_update(_cb(chon_b["callback_data"]))
    bot.handle_update(_msg("Đăng bài đi"))
    assert (len(a.instructions), len(b.instructions)) == (1, 1)
    bot.state["thuoc"]["tin:77"] = "cty-a"
    tra_loi = _msg("Ừ, làm đi")
    tra_loi["message"]["reply_to_message"] = {"message_id": 77}
    bot.handle_update(tra_loi)
    assert (len(a.instructions), len(b.instructions)) == (2, 1)


def test_bot_khong_chuyen_loi_cua_cong_ty_dang_tam_dung_sang_cong_ty_khac(bot_hai) -> None:
    from test_29_owner_telegram import _cb, _msg

    bot, fake, a, b, ds = bot_hai
    b.decisions = [_de_xuat_do("việc của B")]
    bot.sync(force=True)
    the_b = next(m for m in fake.sent() if "RED-20261222-01" in m["text"])["reply_markup"]["inline_keyboard"][0]
    bot.handle_update(_cb(next(n["callback_data"] for n in the_b if n["callback_data"].startswith("d:s:"))))  # Yêu cầu sửa: chờ ghi chú
    bot.state["thuoc"]["tin:88"] = bot.state["cong_ty_chon"] = "cty-b"
    a.decisions = [_de_xuat_do("việc của A")]
    a_dang_chay = ds.pop(0)
    b_dang_chay = ds.pop()
    bot.handle_update(_msg("Đổi giá lại nhé"))  # sổ máy đang được ghi lại: chưa biết của ai thì chưa gửi
    assert a.verdicts == a.instructions == []
    bot.state["cho_ghi_chu"] = {"cty": b_dang_chay.ma, "id": "RED-20261222-01", "het_han": bot.clock() + 60, "the": 1}
    ds.append(a_dang_chay)  # chủ tạm dừng công ty B
    bot.handle_update(_msg("Đổi giá lại nhé"))  # ghi chú của thẻ B
    assert "tạm dừng" in fake.sent()[-1]["text"]
    tra_loi = _msg("Ừ, làm đi")
    tra_loi["message"]["reply_to_message"] = {"message_id": 88}
    bot.handle_update(tra_loi)
    bot.handle_update(_msg("Đăng bài đi"))  # công ty đang chọn đã nghỉ
    assert "Công ty A" in fake.sent()[-1]["text"]
    assert a.verdicts == a.instructions == b.verdicts == b.instructions == []
    bot.handle_update(_msg("Đăng bài đi"))
    assert len(a.instructions) == 1
    bot.state["thuoc"].clear()
    bot.handle_update(_cb(the_b[0]["callback_data"]))  # sổ không còn ghi thẻ của ai
    assert "đã cũ" in fake.sent()[-1]["text"] and a.verdicts == []


def test_bot_cau_hoi_cua_cong_ty_nay_khong_bi_cong_ty_kia_dong(bot_hai) -> None:
    from test_29_owner_telegram import _cb

    bot, fake, a, b, _ = bot_hai
    hoi = {"question_id": "q-b1", "role_title": "CEO", "questions": [{"question": "Giảm giá nhé?", "options": [{"label": "Có"}, {"label": "Không"}]}], "status": "pending"}
    b.cau_hoi["q-b1"] = hoi
    b.viec = [{"khoa": "cau_hoi:q-b1", "loai": "cau_hoi", "tieu_de": "x", "cau_hoi": hoi}]
    for _ in range(2):  # lần hai: công ty A không có câu này, không được coi là đã trả lời
        bot.sync(force=True)
    assert "b1" in bot.state["cau_hoi"] and bot._thuoc("b1") == "cty-b"
    the = next(m for m in fake.sent() if "Giảm giá nhé?" in m["text"])
    assert the["text"].startswith("🏢 Công ty B")
    nut = [x["callback_data"] for d in the["reply_markup"]["inline_keyboard"] for x in d if x.get("callback_data")]
    for n in nut[:1]:
        bot.handle_update(_cb(n))
    gui = [x["callback_data"] for m in fake.calls if isinstance(m, tuple) for d in (m[1].get("reply_markup") or {}).get("inline_keyboard", []) for x in d if "Gửi" in str(x.get("text")) and x.get("callback_data")]
    if gui:
        bot.handle_update(_cb(gui[-1]))
    assert a.tra_loi == [] and [m for m, _ in b.tra_loi] in ([], ["q-b1"])


def test_bot_may_mot_cong_ty_khong_them_ten(bot_hai) -> None:
    from test_29_owner_telegram import _msg

    bot, fake, a, _, ds = bot_hai
    ds.pop()
    bot.handle_update(_msg("Báo cáo hôm nay"))
    assert len(a.instructions) == 1 and "🏢" not in fake.sent()[-1]["text"]
    bot.handle_update(_msg("/congty"))
    assert "chỉ có một công ty" in fake.sent()[-1]["text"]


# --- thứ cả máy dùng chung ----------------------------------------------------------------------------------------------


def test_hai_cong_ty_khong_cung_luc_dung_chrome(hai: dict[str, Path]) -> None:
    import datetime as dt

    a, b = hai["cty-a"], hai["cty-b"]
    luc = dt.datetime(2026, 12, 22, 12, 0, tzinfo=dt.timezone(dt.timedelta(hours=7)))
    mo = lambda root, sid, gio: office_hook.handle_chrome_tool(  # noqa: E731
        {"tool_name": "mcp__claude-in-chrome__get_page_text", "session_id": sid, "tool_input": {"tabId": 1}, "cwd": str(root)}, root, gio
    )["hookSpecificOutput"]
    assert mo(a, "phien-ceo-cty-a", luc)["permissionDecision"] == "allow"
    assert not nct._tep_chrome().exists()  # một công ty chạy: như cũ
    nct.bat("cty-b")
    assert mo(a, "phien-ceo-cty-a", luc)["permissionDecision"] == "allow"
    chan = mo(b, "phien-ceo-cty-b", luc + dt.timedelta(minutes=5))
    assert chan["permissionDecision"] == "deny" and "Công ty A đang dùng Chrome" in chan["permissionDecisionReason"]
    assert mo(a, "phien-ceo-cty-a", luc + dt.timedelta(minutes=6))["permissionDecision"] == "allow"
    assert mo(b, "phien-ceo-cty-b", luc + dt.timedelta(minutes=22))["permissionDecision"] == "allow"


def test_may_du_nguoi_lam_thi_loi_danh_thuc_cho_nhip_sau(hai: dict[str, Path]) -> None:
    import datetime as dt

    from ai_office import hang_viec, luot_chay

    a, b = hai["cty-a"], hai["cty-b"]
    nct.bat("cty-b")
    for root, so in ((a, 3), (b, 1)):
        c = sqlite3.connect(root / ".memory" / "office_brain.db")
        c.row_factory = sqlite3.Row
        luot_chay.ensure_luot_chay_schema(c) if hasattr(luot_chay, "ensure_luot_chay_schema") else None
        for i in range(so):
            luot_chay.bat_dau_luot(c, vai="content", session_id=f"lam-{root.name}-{i}", ly_do="giao_viec")
        luot_chay.bat_dau_luot(c, vai="ceo", session_id=f"ceo-{root.name}", ly_do="giao_viec")
        c.commit()
        c.close()
    assert nct.het_cho_may() is True  # 3 + 1 nhân sự, hai CEO không tính
    db = b / ".memory" / "office_brain.db"
    c = sqlite3.connect(db)
    hang_viec.ensure_hang_viec_schema(c)
    for ly_do in ("giao_viec",):
        c.execute("INSERT INTO danh_thuc (vai, ma_phieu, ly_do, noi_dung, trang_thai, tao_luc) VALUES ('leader', NULL, ?, 'x', 'moi', '2026-12-22T03:00:00+00:00')", (ly_do,))
    c.commit()
    assert hang_viec.nhan_danh_thuc(db, vai="leader", session_id="s-leader") is None
    assert c.execute("SELECT trang_thai FROM danh_thuc WHERE vai = 'leader'").fetchone()[0] == "moi"  # còn nguyên, không mất
    ca = sqlite3.connect(a / ".memory" / "office_brain.db")
    ca.execute("UPDATE luot_chay SET ket_thuc_luc = '2026-12-22T04:00:00+00:00' WHERE session_id = 'lam-cty-a-0'")
    ca.commit()
    assert nct.het_cho_may() is False
    assert len(hang_viec.nhan_danh_thuc(db, vai="leader", session_id="s-leader") or []) == 1
    nct.tam_dung("cty-b")
    ca.execute("UPDATE luot_chay SET ket_thuc_luc = NULL")
    ca.commit()
    assert nct.het_cho_may(dt.datetime.now(dt.timezone.utc)) is False  # một công ty: không áp trần
    c.close()
    ca.close()


def test_lich_chay_cho_moi_cong_ty_dang_chay(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    from ai_office import cli, vong_tuan

    lam: list[str] = []
    monkeypatch.setattr(vong_tuan, "chay", lambda ws, buoc, gio: lam.append(ws.name) or {"buoc": buoc})
    assert cli.main(["vong-tuan", "gac"]) == 0 and lam == ["cty-a"]
    nct.bat("cty-b")
    lam.clear()

    def chay(ws: Path, buoc: str, gio: Any) -> dict[str, Any]:
        lam.append(ws.name)
        if ws.name == "cty-a":
            raise RuntimeError("hỏng")
        return {"buoc": buoc}

    monkeypatch.setattr(vong_tuan, "chay", chay)
    monkeypatch.setattr(vong_tuan, "bao_loi_buoc", lambda *a, **k: None)
    assert cli.main(["vong-tuan", "gac"]) == 1 and lam == ["cty-a", "cty-b"]  # A hỏng, B vẫn chạy


def test_bo_gac_bat_lai_dung_cong_ty(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office import gac_web

    monkeypatch.delenv(gac_web.BIEN_TAT, raising=False)
    nct.bat("cty-b")
    nha = nct._thu_muc_trang_thai().parent
    _write_json_atomic(nha / "pids-cty-b.json", {"core": {"pid": 1, "port": 8081}, "pixel": {"pid": 2, "port": 3101}})
    bat: list[str] = []
    monkeypatch.setattr(nct, "nho_bat", lambda ma: bat.append(ma) or "da_bat")
    kiem = lambda url, kieu: (False, "không trả lời")  # noqa: E731
    vong = lambda root, gio: gac_web.vong(root, gio, kiem=kiem, bao=lambda t: True)["viec"]  # noqa: E731
    assert [vong(hai["cty-b"], 1000.0), vong(hai["cty-b"], 1120.0)] == ["cho_kiem_lai", "bat_lai"] and bat == ["cty-b"]
    assert vong(hai["cty-a"], 1000.0) == "bo_qua"  # công ty chính chưa có pids.json trong máy thử này


def test_tin_gui_chu_ghi_ten_cong_ty_va_link_dung_cong_ty(hai: dict[str, Path], tmp_path: Path) -> None:
    from test_29_owner_telegram import OWNER, TOKEN, FakeTelegram

    from ai_office import thong_bao

    nha = tmp_path / "nha-tin"
    tg.save_config({"token": TOKEN, "owner_chat_id": OWNER, "public_url": "https://vp.example"}, nha)
    fake = FakeTelegram()
    gui = lambda: thong_bao.gui_chu("Bài chờ xem", the="tuan-nay", can_duyet=True, api=fake, home=nha, root=hai["cty-b"])  # noqa: E731
    assert gui() and "🏢" not in fake.sent()[-1]["text"] and "cong_ty" not in fake.sent()[-1]["text"]
    nct.bat("cty-b")
    assert gui()
    chu = fake.sent()[-1]["text"]
    assert chu.startswith("🏢 Công ty B\n") and chu.endswith("/?the=tuan-nay&cong_ty=cty-b")


def test_doi_cong_ty_chinh_khong_dung_cong_ty_dang_chay(hai: dict[str, Path]) -> None:
    from ai_office.workspace_manager import pause_active_company, switch_active_company

    nct.bat("cty-b")
    switch_active_company("cty-b")
    ds = nct.dang_chay()
    assert [(c.ma, c.chinh) for c in ds] == [("cty-b", True), ("cty-a", False)]
    assert (ds[0].cong_core, ds[0].cong_web) == nct.CONG_CHINH and ds[1].cong_core in nct.DAI_CORE
    pause_active_company()
    assert nct.dang_chay() == []  # tạm dừng cả máy: không sót công ty song song
    switch_active_company("cty-a")
    switch_active_company("cty-b")
    assert [c.ma for c in nct.dang_chay()] == ["cty-b"]  # máy chạy một công ty: đổi là công ty cũ nghỉ, như trước nay


def test_lenh_bat_song_song(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    from ai_office import cli

    bat: list[str] = []
    monkeypatch.setattr(nct, "nho_bat", lambda ma: bat.append(ma) or "da_bat")
    assert cli.main(["switch", "cty-b", "--song-song"]) == 0 and bat == ["cty-b"]
    assert [c.ma for c in nct.dang_chay()] == ["cty-a", "cty-b"]
    assert cli.main(["switch", "khong-co", "--song-song"]) == 1


def test_lenh_ai_office_lam_cho_cong_ty_cua_thu_muc_dang_dung(hai: dict[str, Path], tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """CEO công ty B gõ `ai-office …` trong đoạn chat của mình: không được rơi vào công ty chính A."""
    from ai_office import cli

    may = tmp_path / "ban-cai"  # bản cài: không phải thư mục công ty
    may.mkdir()
    monkeypatch.setenv("AI_OFFICE_ENGINE_ROOT", str(may))
    monkeypatch.delenv("AI_OFFICE_ROOT", raising=False)
    con = hai["cty-b"] / "ops"
    con.mkdir(exist_ok=True)
    monkeypatch.chdir(con)
    assert cli._resolve_root() == cli._cong_ty_cho_lenh() == hai["cty-b"].resolve()
    monkeypatch.chdir(may)
    assert cli._resolve_root() == cli._cong_ty_cho_lenh() == hai["cty-a"].resolve()
