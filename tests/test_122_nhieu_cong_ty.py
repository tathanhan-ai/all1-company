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

    def mo(root: Path, mo_hinh: Any = None) -> int:
        cong = _cong_ranh()
        app = create_app(office_root=root, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=MA_CHU)
        app.state.store.embedder = mo_hinh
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


def test_so_may_dang_bi_doc_thi_ghi_lai_chu_khong_hong(hai: dict[str, Path]) -> None:
    """22/12/2026: tạo công ty thứ hai hỏng vì đúng lúc ghi sổ máy có tiến trình khác đang mở đọc tệp."""
    import threading
    import time

    dang_doc = open(_registry_file_path(), encoding="utf-8")  # noqa: SIM115 - Windows không cho thay tệp đang mở
    threading.Thread(target=lambda: (time.sleep(0.5), dang_doc.close())).start()
    assert nct.bat("cty-b").ma == "cty-b"
    assert list_registered_companies()["companies"]["cty-b"]["status"] == "active"
    assert not list(_registry_file_path().parent.glob("*.tmp"))


def test_chua_bat_duoc_may_chu_thi_cong_ty_van_tao_xong(web, monkeypatch: pytest.MonkeyPatch) -> None:
    c, goi = web

    def hong(ma: str) -> None:
        raise PermissionError(5, "Access is denied")

    monkeypatch.setattr(nct, "bat", hong)
    kq = c.post("/api/v4/workspaces/create", json={"display_name": "Tiệm Hoa", "industry_template": "an-uong"})
    assert kq.status_code == 200 and kq.json()["created"] and kq.json()["chay_rieng"] and not kq.json()["dang_chay"] and goi == []
    lai = c.post("/api/v4/workspaces/create", json={"display_name": "Tiệm Hoa", "industry_template": "an-uong"})
    assert lai.status_code == 409 and "góc trên bên trái" in lai.json()["detail"]


def test_chu_ngoi_o_may_chu_thi_web_tu_mo_claude_khong_nho_ceo_kia(web, hai: dict[str, Path]) -> None:
    from ai_office.desktop_bridge import TRUC_BAN_ROLE, touch_heartbeat

    c, _goi = web
    touch_heartbeat(hai["cty-a"] / ".memory" / "office_brain.db", session_id="S1", role=TRUC_BAN_ROLE, state="cho_lenh")
    tao = lambda ten, tai_may: c.post(  # noqa: E731
        "/api/v4/workspaces/create", json={"display_name": ten, "industry_template": "an-uong", "mo_tai_may": tai_may}
    ).json()["ceo_session"]
    o_may = tao("Tiệm Trà", True)
    assert o_may["cach"] == "thu_cong" and "inbox_id" not in o_may and o_may["deeplink"].startswith("claude://code/new?folder=")
    assert tao("Tiệm Kem", False)["cach"] == "truc_ban"  # chủ ở điện thoại: nhờ CEO đang trực mở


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


# --- bot Telegram: mỗi công ty một bot ----------------------------------------------------------------------------------

MA_BOT_B = "987654321:" + "B" * 35


def _de_xuat_do(ten: str) -> dict[str, Any]:
    return {"decision_id": "RED-20261222-01", "state": "pending", "proposal": ten, "department": "Marketing", "lane": "Làn Đỏ", "date": "2026-12-22"}


@pytest.fixture()
def bot_a(hai: dict[str, Path]):
    """Bot của công ty A trên máy đang chạy hai công ty."""
    from test_29_owner_telegram import OWNER, TOKEN, Clock, FakeOffice, FakeTelegram

    nct.bat("cty-b")
    tg.save_config({"token": TOKEN, "bot_username": "a_bot", "owner_id": OWNER, "owner_chat_id": OWNER})
    a, fake = FakeOffice(), FakeTelegram()
    bot = tg.OwnerBot(tg=fake, office=a, clock=Clock(), ma="cty-a", ten="Công ty A", nhieu=lambda: True)  # type: ignore[arg-type]
    return bot, fake, a


def test_moi_cong_ty_mot_bot_rieng(hai: dict[str, Path]) -> None:
    from test_29_owner_telegram import TOKEN

    nct.bat("cty-b")
    goc = tg._home()
    tg.save_config({"token": TOKEN, "bot_username": "a_bot", "owner_id": 1, "owner_chat_id": 1})  # tệp của bản cũ, chưa ghi của ai
    a, b = tg.nha_bot_cua(hai["cty-a"]), tg.nha_bot_cua(hai["cty-b"])
    assert a == goc and b == tg.NhaBot(goc, "cty-b")
    assert tg.public_status(a)["da_ghep"] and not tg.public_status(b)["da_co_token"]  # công ty mới không thừa hưởng bot cũ
    assert len({tg.config_path(x) for x in (a, b)} | {tg.state_path(x) for x in (a, b)} | {tg.nhip_path(x) for x in (a, b)}) == 6
    with pytest.raises(ValueError, match="Bot này đang dùng cho công ty Công ty A"):
        tg.set_token(TOKEN, "a_bot", b)
    tg.set_token(MA_BOT_B, "b_bot", b)
    with pytest.raises(ValueError, match="Công ty B"):
        tg.set_token(MA_BOT_B, "b_bot", a)
    assert tg.load_config(a)["token"] == TOKEN and tg.load_config(b)["token"] == MA_BOT_B
    assert not tg.public_status(b)["da_ghep"]  # tài khoản ghép cũng riêng


def test_doi_cong_ty_chinh_thi_bot_van_theo_cong_ty_cua_no(hai: dict[str, Path]) -> None:
    from test_29_owner_telegram import TOKEN

    from ai_office.workspace_manager import switch_active_company

    nct.bat("cty-b")
    tg.save_config({"token": TOKEN, "bot_username": "a_bot"})
    tg._dong_dau(tg._home())
    switch_active_company("cty-b")
    assert tg.nha_bot("cty-a") == tg._home() and tg.nha_bot("cty-b") == tg.NhaBot(tg._home(), "cty-b")


def test_bot_chi_goi_may_chu_cua_cong_ty_minh(hai: dict[str, Path]) -> None:
    b = nct.bat("cty-b")
    cua = tg._cua_cong_ty("cty-b")
    assert cua._doc_base() == b.may_chu and cua.cong_ty == "cty-b"
    nct.tam_dung("cty-b")  # bot vẫn sống: lời gọi báo công ty đang nghỉ, không sang nhờ công ty kia
    with pytest.raises(tg.OfficeError, match="tạm dừng"):
        cua.get("/api/decisions")
    nct.bat("cty-b")
    assert cua._doc_base() == b.may_chu


def test_giu_moi_bot_moi_cong_ty_mot_luong(hai: dict[str, Path]) -> None:
    import threading

    mo: list[Any] = []
    nghi: list[str] = []
    khoa = threading.Lock()

    def giu(nha: Any, *, dung: Any, ngu: Any, **_k: Any) -> int:
        with khoa:
            mo.append(nha)
        while not dung():
            ngu(0.01)
        with khoa:
            nghi.append(getattr(nha, "ma", "dau"))
        return 0

    vong = iter(range(4))
    so = _registry_file_path()

    def ngu(_s: float) -> None:
        n = next(vong)
        if n == 1:  # gỡ công ty B khỏi máy
            d = list_registered_companies()
            d["companies"].pop("cty-b")
            _write_json_atomic(so, d)

    dem = iter([False, False, False, True])
    assert tg.giu_moi_bot(dung=lambda: next(dem), ngu=ngu, giu=giu, log=lambda _m: None) == 0
    assert mo == [tg._home(), tg.NhaBot(tg._home(), "cty-b")]  # luồng còn sống thì không mở thêm
    han = time.monotonic() + 20
    while len(nghi) < 2 and time.monotonic() < han:  # luồng của công ty vừa gỡ tự nghỉ, không ai chờ nó
        time.sleep(0.02)
    assert sorted(nghi) == ["cty-b", "dau"]


def test_bot_link_mo_dung_cong_ty_va_khong_ghi_ten_cong_ty_khac(bot_a) -> None:
    bot, fake, a = bot_a
    bot.doc_tunnel = lambda: {"public_url": "https://vp.example", "connector_registered": True}
    a.decisions = [_de_xuat_do("việc của A")]
    bot.sync(force=True)
    chu = [m["text"] for m in fake.sent()]
    assert "https://vp.example/?cong_ty=cty-a\n" in chu[0]
    assert not any("🏢" in c or "Công ty B" in c for c in chu)
    nut = [x for m in fake.sent() for d in (m.get("reply_markup") or {}).get("inline_keyboard", []) for x in d if x.get("url")]
    assert nut and all(x["url"].endswith("&cong_ty=cty-a") for x in nut)
    bot.nhieu = lambda: False  # máy một công ty: link gọn như cũ
    assert bot._link_web("https://vp.example") == "https://vp.example"


def test_the_cong_ty_khac_tu_bot_chung_cu_khong_ghi_sang_cong_ty_nay(bot_a) -> None:
    """All1 còn thẻ của công ty "test" do bản 5.3.80 gửi bằng bot chung."""
    from test_29_owner_telegram import _cb, _msg

    bot, fake, a = bot_a
    a.decisions = [_de_xuat_do("việc của A")]
    did = "RED-20261222-01"
    cua_b, cua_a, rat_cu = tg._card_key(f"cty-b\n{did}"), tg._card_key(f"cty-a\n{did}"), tg._card_key(did)
    bot.state.update({"the": dict.fromkeys((cua_b, cua_a, rat_cu), did), "thuoc": {cua_b: "cty-b", "tin:88": "cty-b", "b1": "cty-b"}})
    bot.handle_update(_cb(f"d:r:{cua_b}"))
    assert "công ty khác" in fake.sent()[-1]["text"] and a.verdicts == []
    bot.state["thuoc"].pop(cua_b)  # sổ cũ đã tỉa mất dòng này: khoá thẻ vẫn cho biết không phải của mình
    bot.handle_update(_cb(f"d:r:{cua_b}"))
    assert "công ty khác" in fake.sent()[-1]["text"] and a.verdicts == []
    tra_loi = _msg("Ừ, làm đi")
    tra_loi["message"]["reply_to_message"] = {"message_id": 88}
    bot.handle_update(tra_loi)
    bot.state["cho_ghi_chu"] = {"cty": "cty-b", "id": did, "het_han": bot.clock() + 60, "the": 1}
    bot.handle_update(_msg("Đổi giá lại nhé"))
    assert a.instructions == a.verdicts == [] and "cho_ghi_chu" not in bot.state
    bot.state["cau_hoi"] = {"b1": {"id": "q-b1"}}
    bot.sync(force=True)
    assert "b1" in bot.state["cau_hoi"]  # câu của công ty khác: không báo "đã trả lời"
    for khoa in (cua_a, rat_cu):  # thẻ của chính công ty này vẫn bấm được
        a.decisions = [_de_xuat_do("việc của A")]
        bot.handle_update(_cb(f"d:r:{khoa}"))
    assert len(a.verdicts) == 2
    bot.handle_update(_msg("Báo cáo hôm nay"))
    assert len(a.instructions) == 1


def test_the_telegram_tren_web_theo_cong_ty(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    from test_29_owner_telegram import TOKEN

    from ai_office.webapp import telegram_routes as r

    nct.bat("cty-b")
    tg.save_config({"token": TOKEN, "bot_username": "a_bot"})
    yc = lambda ma: SimpleNamespace(app=SimpleNamespace(state=SimpleNamespace(office_root=hai[ma])))  # noqa: E731
    assert r.telegram_trang_thai(yc("cty-a"))["bot"] == "a_bot"
    assert r.telegram_trang_thai(yc("cty-b"))["da_co_token"] is False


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


def test_tin_gui_chu_di_bang_bot_cua_dung_cong_ty(hai: dict[str, Path]) -> None:
    from test_29_owner_telegram import OWNER, TOKEN, FakeTelegram

    from ai_office import thong_bao

    tg.save_config({"token": TOKEN, "owner_chat_id": OWNER, "office_url": "https://vp.example"})
    fake = FakeTelegram()
    gui = lambda ma: thong_bao.gui_chu("Bài chờ xem", the="tuan-nay", can_duyet=True, api=fake, root=hai[ma])  # noqa: E731
    assert gui("cty-a") and fake.sent()[-1]["text"].endswith("/?the=tuan-nay")
    nct.bat("cty-b")
    da_gui = len(fake.sent())
    assert gui("cty-b") is False and len(fake.sent()) == da_gui  # B chưa cài bot: không gửi nhờ bot của A
    tg.save_config({"token": MA_BOT_B, "owner_chat_id": 77, "cong_ty": "cty-b"}, tg.nha_bot_cua(hai["cty-b"]))
    assert gui("cty-b") and fake.sent()[-1]["chat_id"] == 77
    assert fake.sent()[-1]["text"] == fake.sent()[-1]["text"].replace("🏢", "") and fake.sent()[-1]["text"].endswith("/?the=tuan-nay&cong_ty=cty-b")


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


# --- sức máy: đoạn chat mượn mô hình tìm kiếm của máy chủ công ty (23/12/2026) -------------------------------------------


def test_doan_chat_muon_mo_hinh_cua_may_chu_cong_ty(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    from ai_office import memory_store as ms

    pytest.importorskip("sqlite_vec")
    monkeypatch.setattr(ms, "get_shared_embedder", lambda: pytest.fail("đoạn chat không được tự nạp mô hình 450 MB"))
    assert ms.mo_hinh_cho_doan_chat(tmp_path / "chua-ghi-so") is None  # bản phát triển: tự nạp như cũ
    muon = ms.mo_hinh_cho_doan_chat(hai["cty-a"])
    goi: list[tuple[str, int]] = []

    def hoi(loai: str, van_ban: list[str]) -> list[list[float]]:
        goi.append((loai, len(van_ban)))
        return [[1.0] + [0.0] * (ms.EMBED_DIM - 1)] * len(van_ban)

    monkeypatch.setattr(muon, "_hoi", hoi)
    kho = ms.OfficeMemoryStore(db_path=hai["cty-a"] / ".memory" / "office_brain.db", office_root=hai["cty-a"], sync_wiki=False, embedder=muon)
    if not kho.vec_enabled:
        pytest.skip("Python này không nạp được sqlite-vec")
    assert goi == []  # mở kho không hỏi gì
    assert kho.remember(title="Giá áo", content="Áo khoác 350.000 đồng")["neural_indexed"] is True
    kq = kho.recall(query="áo khoác bao nhiêu tiền")
    assert kq["neural_active"] and kq["count"] == 1 and goi == [("passage", 1), ("query", 1)]

    def nghi(_loai: str, _van_ban: list[str]) -> list[list[float]]:
        raise ConnectionRefusedError

    monkeypatch.setattr(muon, "_hoi", nghi)  # máy chủ đang khởi động lại: vẫn ghi, vẫn tìm theo chữ
    assert kho.remember(title="Giá quần", content="Quần jean 420.000 đồng")["neural_indexed"] is False
    kq = kho.recall(query="quần jean")
    assert not kq["neural_active"] and kq["results"][0]["title"] == "Giá quần"
    kho.close()


def test_may_chu_tinh_ho_vec_to(hai: dict[str, Path], chay) -> None:
    from ai_office import memory_store as ms
    from ai_office.webapp.server import _is_lock_free_api_path

    class MoHinhGia:
        def embed_passages(self, passages: list[str]) -> list[list[float]]:
            return [[float(len(p))] * ms.EMBED_DIM for p in passages]

        def embed_query(self, query: str) -> list[float]:
            return [-1.0] * ms.EMBED_DIM

    def dat_cong(cong: int) -> None:
        so = list_registered_companies()
        so["companies"]["cty-b"].update(status="active", cong={"core": cong, "web": 9})
        _write_json_atomic(_registry_file_path(), so)

    assert _is_lock_free_api_path("POST", ms.DUONG_NHUNG)
    muon = ms.mo_hinh_cho_doan_chat(hai["cty-b"])
    with pytest.raises(OSError):  # công ty đang nghỉ: không mượn máy chủ của công ty khác
        muon.embed_query("áo khoác")
    dat_cong(chay(hai["cty-b"], MoHinhGia()))
    assert muon.embed_query("áo khoác")[0] == -1.0
    assert [v[0] for v in muon.embed_passages(["áo"] * 70 + ["quần jean"])] == [2.0] * 70 + [9.0]  # quá 64 đoạn thì chia lượt
    dat_cong(chay(hai["cty-b"]))
    with pytest.raises(OSError):  # máy chủ không có mô hình: đoạn chat lùi về tìm theo chữ
        muon.embed_query("áo khoác")


# --- tài khoản dùng chung: ALL1 Chat và Trang Facebook (23/12/2026) ------------------------------------------------------

ALL1 = "mcp__e7e7b798-a2b5-4138-94a1-333c661b7b9c__crm_"


def _hook_all1(root: Path, viec: str) -> dict[str, Any]:
    d = {"hook_event_name": "PreToolUse", "tool_name": ALL1 + viec, "session_id": "x", "tool_input": {}, "cwd": str(root)}
    return (office_hook.process_hook_event(d, root, pixel_url="http://127.0.0.1:1") or {}).get("hookSpecificOutput", {})


def test_all1_chat_chi_cong_ty_giu_ket_noi_duoc_dung(hai: dict[str, Path]) -> None:
    a, b = hai["cty-a"], hai["cty-b"]
    assert _hook_all1(b, "social_posts_list") == {}  # chỉ một công ty chạy: như cũ, để app tự quyết
    nct.bat("cty-b")
    assert _hook_all1(a, "social_posts_list") == {}
    for viec in ("social_channels_list", "inbox_read", "inbox_reply", "draft_order"):
        kq = _hook_all1(b, viec)
        assert kq["permissionDecision"] == "deny" and "của công ty Công ty A" in kq["permissionDecisionReason"], viec
    may = _registry_file_path().parent / "cau-hinh-may.json"
    may.write_text(json.dumps({"ket_noi_all1_chat": {ALL1.split("__")[1]: "cty-b"}}), encoding="utf-8")
    assert _hook_all1(b, "inbox_read") == {} and "Công ty B" in _hook_all1(a, "inbox_read")["permissionDecisionReason"]


def test_hook_phu_het_cong_cu_all1_chat_ma_khong_chay_hai_lan(tmp_path: Path) -> None:
    import re

    from ai_office.workspace_manager import ALL1_CHAT_DOC_MATCHER, ALL1_CHAT_MATCHER, _build_claude_settings

    for viec in ("inbox_reply", "draft_order", "social_post_create", "inbox_read", "social_posts_list", "inbox_reply_draft"):
        assert [bool(re.fullmatch(m, ALL1 + viec)) for m in (ALL1_CHAT_MATCHER, ALL1_CHAT_DOC_MATCHER)].count(True) == 1, viec
    nhom = [g["matcher"] for g in _build_claude_settings(Path(__file__).resolve().parents[1], tmp_path)["hooks"]["PreToolUse"]]
    assert ALL1_CHAT_MATCHER in nhom and ALL1_CHAT_DOC_MATCHER in nhom


def _ghi_kenh(root: Path, dong: str) -> None:
    (root / "wiki").mkdir(exist_ok=True)
    (root / "wiki" / "kenh-tai-nguyen.md").write_text(
        f"# Kênh\n\nMẫu https://www.facebook.com/khong-phai\n\n## 1. Kênh\n\n| Kênh | Link |\n|---|---|\n{dong}\n\n"
        "## 5. Quảng cáo\n\n| Trang | https://facebook.com/trang-khac |\n", encoding="utf-8")


def test_cong_ty_chua_ghi_trang_thi_khong_dung_facebook(hai: dict[str, Path]) -> None:
    from datetime import datetime

    from ai_office import vong_tuan
    from ai_office.bai_tuan import VN_TZ

    b = hai["cty-b"]
    _ghi_kenh(b, "| chưa có dữ liệu | |")
    assert nct.trang_facebook(b) == [] and nct.thieu_trang_rieng(b) == ""  # máy một công ty: không chặn gì
    nct.bat("cty-b")
    assert "chưa ghi Trang Facebook" in nct.thieu_trang_rieng(b)
    kq = vong_tuan._so_lieu_kenh(b, None, datetime(2026, 12, 23, 6, 0, tzinfo=VN_TZ), {})  # type: ignore[arg-type]
    assert kq["da_gui"] is False and "chưa ghi Trang" in kq["ly_do"]
    _ghi_kenh(b, "| Fanpage B | [xem](https://www.facebook.com/shopb) |")
    assert nct.trang_facebook(b) == [{"ten": "Fanpage B", "link": "https://www.facebook.com/shopb"}] and nct.thieu_trang_rieng(b) == ""


def test_dang_bai_kem_trang_de_so_khi_may_nhieu_cong_ty(hai: dict[str, Path], monkeypatch: pytest.MonkeyPatch) -> None:
    from types import SimpleNamespace

    from ai_office import dang_bai_cong_cu as db

    a = hai["cty-a"]
    muc = {"ma_bai": "T1", "ma_bam": "m", "tep": []}
    monkeypatch.setattr(db, "doc_luot", lambda *_: {"loai": "hen-gio", "bai": [muc]})
    monkeypatch.setattr(db, "canh_bao_con_han", lambda *_: None)
    bai = SimpleNamespace(ma_bai="T1", gio_dang="2026-12-24T20:00:00+07:00", chu_thich="x", co_ai=False)
    monkeypatch.setattr(db, "bai_khop_duyet", lambda *_: (bai, ""))
    monkeypatch.setattr(db.so_duyet, "paused", lambda _c: (False, ""))
    monkeypatch.setattr(db, "_gio_vn", lambda _g: __import__("datetime").datetime(2026, 12, 24, 20, 0, tzinfo=db.VN_TZ))
    conn = sqlite3.connect(":memory:")
    assert "kiem_trang" not in db.dang_bai_luot(a, conn)  # máy một công ty: lượt y như cũ
    nct.bat("cty-b")
    kq = db.dang_bai_luot(a, conn)
    assert kq["bai"] == [] and "chưa ghi Trang Facebook" in kq["ly_do"]
    assert "chưa ghi Trang Facebook" in db.dang_bai_kiem(a, conn, "T1", "m")["ly_do"]
    _ghi_kenh(a, "| Fanpage A | https://www.facebook.com/shopa |")
    kq = db.dang_bai_luot(a, conn)
    assert len(kq["bai"]) == 1 and kq["kiem_trang"][0]["link"].endswith("/shopa")
