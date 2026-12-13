"""CEO đứng chờ câu hỏi không lên được web (all1 13/12/2026: 15:06 tới nửa đêm, web chỉ báo "máy gặp sự cố").

* Web đọc bản ghi phiên nên thấy câu hỏi đang chờ dù hook không báo; đèn nói đúng CEO chờ gì, từ lúc nào.
* Đoạn chat của đội gửi câu hỏi lên web hỏng thì gửi lại trong 60 giây, cùng mã nên không thành hai thẻ.
"""
from __future__ import annotations

import datetime as dt
import json
import os
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from ai_office import den_trang_thai, thong_bao
from ai_office import desktop_notices as dn
from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import write_truc_ban_state
from ai_office.hooks import office_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

SID = "ea58589c-2579-486f-965d-000000000001"
HOI = dt.datetime(2026, 12, 13, 8, 6, 32, tzinfo=dt.timezone.utc)
NOW = HOI + dt.timedelta(hours=8)
CAU = [{"question": "Bài 01/12 xử lý thế nào?", "options": [{"label": "Sửa"}, {"label": "Gỡ bài"}]}]


def _dong(loai: str, noi_dung: Any, *, ma: str = "m1", luc: dt.datetime = HOI, **them: Any) -> str:
    tin = {"content": noi_dung, **({"id": ma} if loai == "assistant" else {})}
    return json.dumps({"type": loai, "timestamp": luc.isoformat().replace("+00:00", "Z"), "message": tin, **them}, ensure_ascii=False)


def _goi(ma_cong_cu: str = "t1", ten: str = "AskUserQuestion", **kw: Any) -> str:
    return _dong("assistant", [{"type": "tool_use", "id": ma_cong_cu, "name": ten, "input": {"questions": CAU}}], **kw)


def _ket_qua(ma_cong_cu: str) -> str:
    return _dong("user", [{"type": "tool_result", "tool_use_id": ma_cong_cu, "content": "x"}])


@pytest.fixture()
def ban_ghi(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    goc = tmp_path / "projects"
    tep = goc / "C--thu" / f"{SID}.jsonl"
    tep.parent.mkdir(parents=True)
    monkeypatch.setattr("ai_office.duyet_chat._goc_ban_ghi", lambda: [goc])
    monkeypatch.setattr(dn, "_nho_tep", {})
    monkeypatch.setattr(dn, "_nho_doc", {})
    lan = iter(range(1, 1000))

    def ghi(*dong: str) -> None:
        tep.write_text("\n".join(dong) + "\n", encoding="utf-8")
        os.utime(tep, ns=(next(lan) * 10**9,) * 2)

    return ghi


@pytest.fixture()
def ops(tmp_path: Path):
    ws = tmp_path / "ws"
    ws.mkdir()
    store = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
    write_truc_ban_state(ws, {"session_id": SID})
    yield OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.close()


def _cho(ops: Any, now: dt.datetime = NOW) -> list[dict[str, Any]]:
    return dn.cau_hoi_dang_cho(ops.conn, Path(ops.office_root), now=now)


def test_thay_cau_hoi_dang_cho(ban_ghi, ops) -> None:
    hang_cho = json.dumps({"type": "queue-operation", "operation": "enqueue", "content": "tin từ phòng khác"})
    ban_ghi(_dong("user", "chào"), _goi(), hang_cho)  # tin xếp hàng không phải là câu trả lời
    (c,) = _cho(ops)
    assert c["vai"] == "ceo" and c["luc"] == "2026-12-13T08:06:32Z" and c["loai_ten"] == "Câu hỏi đang chờ trả lời"
    assert c["noi_dung"] == "Bài 01/12 xử lý thế nào? (Chọn: Sửa / Gỡ bài)"
    assert _cho(ops, HOI + dt.timedelta(seconds=30)) == []  # hook còn đang gửi lên web


@pytest.mark.parametrize(
    "dong",
    [
        [_goi(), _ket_qua("t1")],
        [_goi(), _dong("user", "thôi làm việc khác")],
        [_goi(), _dong("assistant", [{"type": "text", "text": "xong"}], ma="m2")],
        [_goi(ten="Bash")],
        [_goi(isSidechain=True)],
        ["{hỏng", ""],
    ],
)
def test_khong_con_cho(ban_ghi, ops, dong: list[str]) -> None:
    ban_ghi(*dong)
    assert _cho(ops) == []


def test_goi_nhieu_cong_cu_trong_mot_tin(ban_ghi, ops) -> None:
    ban_ghi(_goi("t0", "Read"), _goi("t1"), _ket_qua("t0"))
    assert len(_cho(ops)) == 1


def test_dang_hoi_tren_web_thi_khong_bao_o_may(ban_ghi, ops) -> None:
    ban_ghi(_goi(luc=dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=5)))
    now = dt.datetime.now(dt.timezone.utc)
    assert len(_cho(ops, now)) == 1
    q = ops.enqueue_question(session_id=SID, role_slug="ceo", role_title="CEO", questions=CAU)
    assert _cho(ops, now) == []
    ops.resolve_question(q["question_id"], action="het_han")  # web thôi nhận: chỉ còn hộp trong Claude Desktop
    assert len(_cho(ops, now)) == 1


def test_den_noi_dung_ceo_cho_gi(ban_ghi, ops, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda _c: {"online": False, "seconds_since_seen": 9999})
    root = Path(ops.office_root)
    ban_ghi(_goi())
    den = den_trang_thai.tinh_den(ops.conn, root, NOW.astimezone(VN_TZ))
    assert den["mau"] == "do" and "CEO đang chờ anh/chị trả lời" in den["cau"] and "15:06" in den["cau"]
    assert "sự cố" not in den["cau"] and not thong_bao.loi_ky_thuat(den["cau"])  # câu này còn gửi Telegram cho chủ
    assert "ngày 13/12" in den_trang_thai.tinh_den(ops.conn, root, (NOW + dt.timedelta(days=1)).astimezone(VN_TZ))["cau"]
    ban_ghi(_goi(), _ket_qua("t1"))
    assert "sự cố" in den_trang_thai.tinh_den(ops.conn, root, NOW.astimezone(VN_TZ))["cau"]  # máy hỏng thật vẫn báo


def test_api_cho_chu_co_cau_hoi(ban_ghi, tmp_path: Path) -> None:
    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws2"
    ws.mkdir()
    write_truc_ban_state(ws, {"session_id": SID})
    ban_ghi(_goi(luc=dt.datetime.now(dt.timezone.utc) - dt.timedelta(hours=1)))
    with TestClient(create_app(office_root=ws, enable_neural=False, seed_if_empty=False)) as tc:
        dn.record_notice(ws / ".memory" / "office_brain.db", session_id=SID, kind="agent_needs_input", message="cần trả lời")
        (c,) = tc.get("/api/v5/cho-chu").json()["cho"]  # một đoạn chat một dòng: bản có câu hỏi thắng
        assert c["loai"] == "ask_user_question" and "Bài 01/12" in c["noi_dung"]


# --- Gửi lại câu hỏi lên web -------------------------------------------------------------------------------------


def _goi_hook(root: Path, sid: str) -> Any:
    return office_hook.handle_ask_user_question_pre_tool(
        {"session_id": sid, "tool_input": {"questions": CAU}}, root, root / ".claude" / "state",
        core_url="http://127.0.0.1:9", max_wait_sec=5.0,
    )


@pytest.fixture()
def web_chap_chon(monkeypatch: pytest.MonkeyPatch):
    """Web nhận câu hỏi ở lần gửi thứ `lan`; trả danh sách các lần gửi."""
    gui: list[dict[str, Any]] = []

    def dat(lan: int) -> list[dict[str, Any]]:
        def enqueue(_origin: str, payload: dict[str, Any]) -> str | None:
            gui.append(payload)
            return "q-1" if len(gui) >= lan else None

        monkeypatch.setattr(office_hook, "_enqueue_web_question", enqueue)
        return gui

    monkeypatch.setattr(office_hook, "QUESTION_RETRY_EVERY_S", 0.01)
    monkeypatch.setattr(office_hook, "QUESTION_RETRY_S", 0.3)
    monkeypatch.setattr(
        office_hook, "_wait_on_web_question",
        lambda *_a, **_k: ("final", {"status": "answered", "answers": {CAU[0]["question"]: "Sửa"}}),
    )
    return dat


def test_ceo_gui_lai_toi_khi_web_nhan(tmp_path: Path, web_chap_chon) -> None:
    write_truc_ban_state(tmp_path, {"session_id": SID})
    gui = web_chap_chon(4)
    out = _goi_hook(tmp_path, SID)
    assert out["hookSpecificOutput"]["updatedInput"]["answers"] == {CAU[0]["question"]: "Sửa"}
    assert len(gui) == 4 and len({g["ma_gui"] for g in gui}) == 1


def test_web_tat_han_thi_moi_mo_hop_o_may(tmp_path: Path, web_chap_chon) -> None:
    write_truc_ban_state(tmp_path, {"session_id": SID})
    gui = web_chap_chon(10**6)
    assert _goi_hook(tmp_path, SID) is None and len(gui) > 2
    gui.clear()
    assert _goi_hook(tmp_path, "phien-cua-nguoi-ngoai") is None and len(gui) == 1  # chủ đang ngồi ở máy: mở hộp ngay


def test_gui_lai_cung_ma_khong_thanh_hai_the(ops) -> None:
    kw: dict[str, Any] = {"session_id": SID, "role_slug": "ceo", "role_title": "CEO", "questions": CAU}
    a, b = ops.enqueue_question(**kw, ma_gui="0123456789ab"), ops.enqueue_question(**kw, ma_gui="0123456789ab")
    assert a["question_id"] == b["question_id"] == "q-0123456789ab"
    assert ops.enqueue_question(**kw, ma_gui="../x")["question_id"] != a["question_id"]
    assert len(ops.list_questions(status="pending")) == 2
