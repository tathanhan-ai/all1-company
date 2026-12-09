"""Lượt chạy của từng vai ghi từ hook, phát hiện lượt bị ngắt."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

import pytest

from ai_office import luot_chay as lc
from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import claim_next_instruction, enqueue_web_instruction, start_duty, touch_heartbeat
from ai_office.hang_viec import danh_thuc
from ai_office.hooks import truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import liet_ke_hoat_dong, tao_phieu_cua_chu

DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_CONTENT = "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-09 | ĐANG DÙNG |"
KHOA_DTO = {
    "id", "vai", "ten_vai", "ma_phieu", "ly_do", "nhan_ly_do", "bat_dau_luc", "ket_thuc_luc",
    "ket_qua", "nhan_ket_qua", "so_cong_cu", "tom_tat", "local_id",
}


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    for vai in ("content", "social", "leader"):
        eng.enable_role(vai)
    try:
        yield eng
    finally:
        store.close()


def _db(ops) -> str:
    return ops.store.db_path_str


def _so_phien(root: Path) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU_SO + "\n|---|---|---|---|---|---|---|---|\n"
        + DONG_CONTENT + "\n\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.setenv("AI_OFFICE_TRUC_BAN_WAIT_S", "1")
    monkeypatch.setenv("AI_OFFICE_TRUC_BAN_WATCH_OWNER", "0")
    return truc_ban_hook.process(data)


def _luot(ops, **where) -> list[sqlite3.Row]:
    ops.conn.row_factory = sqlite3.Row
    return ops.conn.execute("SELECT * FROM luot_chay ORDER BY id").fetchall()


def _iso(giay: float) -> str:
    return (dt.datetime.now(dt.timezone.utc) - dt.timedelta(seconds=giay)).replace(microsecond=0).isoformat()


def _tao(ops) -> str:
    return tao_phieu_cua_chu(ops, tieu_de="Viết bài", nguoi_nhan="content")["task_code"]


def test_bat_dau_va_ket_thuc_luot(ops):
    ma = _tao(ops)
    a = lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec")
    b = lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="chu_go", ma_phieu=ma)
    assert a == b
    cu = lc.luot_dang_chay(ops.conn, "S2")
    assert cu["ma_phieu"] == ma and cu["ly_do"] == "giao_viec"
    assert lc.bat_dau_luot(ops.conn, vai="social", session_id="S3", ly_do="la_hoac") != a
    assert lc.luot_dang_chay(ops.conn, "S3")["ly_do"] == "khac"
    assert lc.ket_thuc_luot(ops.conn, session_id="S2", tom_tat="x" * 400) == a
    r = [x for x in _luot(ops) if x["id"] == a][0]
    assert r["ket_qua"] == "thanh_cong" and len(r["tom_tat"]) == 300 and r["ket_thuc_luc"]
    assert any(h["loai"] == "luot_chay" for h in liet_ke_hoat_dong(ops.conn, ma))
    assert lc.ket_thuc_luot(ops.conn, session_id="S2") is None


def test_dong_luot_khi_ghi_hoat_dong_loi(ops, monkeypatch):
    ma = _tao(ops)
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec", ma_phieu=ma)

    def hong(*a, **k):
        raise sqlite3.OperationalError("no such table: phieu_hoat_dong")

    monkeypatch.setattr(lc, "ghi_hoat_dong", hong)
    id_ = lc.ket_thuc_luot(ops.conn, session_id="S2", tom_tat="xong")
    ops.conn.rollback()
    r = [x for x in _luot(ops) if x["id"] == id_][0]
    assert r["ket_qua"] == "thanh_cong" and r["ket_thuc_luc"] and r["tom_tat"] == "xong"


def test_khong_co_viec(ops):
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="chay_ngay")
    lc.danh_dau_khong_co_viec(ops.conn, session_id="S2")
    lc.ket_thuc_luot(ops.conn, session_id="S2", tom_tat="Không có việc.")
    assert _luot(ops)[0]["ket_qua"] == "khong_co_viec"


def test_dem_cong_cu_va_loi_api(ops, tmp_path):
    moc = dt.datetime(2026, 12, 9, 10, 0, 0, tzinfo=dt.timezone.utc)

    def dong(giay: int, n: int = 0, loi: bool = False) -> str:
        o = {
            "type": "assistant",
            "timestamp": (moc + dt.timedelta(seconds=giay)).strftime("%Y-%m-%dT%H:%M:%S.123Z"),
            "message": {"content": [{"type": "text", "text": "a"}] + [{"type": "tool_use", "name": "t"}] * n},
        }
        if loi:
            o["isApiErrorMessage"] = True
        return json.dumps(o)

    tep = tmp_path / "t.jsonl"
    tep.write_text("\n".join([dong(-60, 2), "khong phai json", dong(1, 1), dong(5, 2), dong(9, 0, True)]), encoding="utf-8")
    assert lc.dem_cong_cu(str(tep), moc.isoformat()) == (3, True)
    assert lc.dem_cong_cu(str(tep), (moc + dt.timedelta(seconds=7)).isoformat()) == (0, True)
    assert lc.dem_cong_cu(str(tmp_path / "khong-co.jsonl"), moc.isoformat()) == (0, False)
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="chu_go")
    lc.ket_thuc_luot(ops.conn, session_id="S2", loi=True, so_cong_cu=3)
    r = _luot(ops)[0]
    assert r["ket_qua"] == "loi" and r["so_cong_cu"] == 3


def test_luot_bi_ngat_khi_phien_dong(ops):
    ma = _tao(ops)
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec", ma_phieu=ma)
    lc.bat_dau_luot(ops.conn, vai="social", session_id="S3", ly_do="chu_go", luc=_iso(4000))
    lc.bat_dau_luot(ops.conn, vai="leader", session_id="S4", ly_do="chu_go", luc=_iso(4000))
    touch_heartbeat(_db(ops), session_id="S2", role="phien", state="da_dong")
    touch_heartbeat(_db(ops), session_id="S3", role="phien", state="dang_lam")
    touch_heartbeat(_db(ops), session_id="S4", role="phien", state="dang_lam")
    ops.conn.execute("UPDATE desktop_heartbeat SET last_seen = ? WHERE session_id = 'S3'", (_iso(1801),))
    ops.conn.execute("UPDATE desktop_heartbeat SET last_seen = ? WHERE session_id = 'S4'", (_iso(10),))
    ops.conn.commit()
    assert ma in lc.phieu_dang_chay(ops.conn)
    assert lc.don_luot_bi_ngat(ops.conn) == 2
    kq = {r["session_id"]: r["ket_qua"] for r in _luot(ops)}
    assert kq == {"S2": "bi_ngat", "S3": "bi_ngat", "S4": "dang_chay"}
    assert lc.phieu_dang_chay(ops.conn) == set()
    assert lc.vai_dang_chay(ops.conn) == {"leader"}


def test_luot_dto_dung_khoa(ops):
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec", local_id="local_c")
    (d,) = lc.liet_ke_luot(ops.conn, ten_vai={"content": "Content"})
    assert set(d) == KHOA_DTO
    assert d["nhan_ly_do"] == "Được giao việc" and d["nhan_ket_qua"] == "Đang chạy"
    assert d["ten_vai"] == "Content" and d["local_id"] == "local_c" and d["ma_phieu"] is None
    assert lc.liet_ke_luot(ops.conn, ten_vai={}, vai="social") == []
    assert lc.liet_ke_luot(ops.conn, ten_vai={}, gioi_han=0)[0]["ten_vai"] == "content"


def test_luot_theo_ngay(ops):
    for i, kq in enumerate(("thanh_cong", "khong_co_viec", "bi_ngat", "dang_chay")):
        lc.bat_dau_luot(ops.conn, vai="content", session_id=f"S{i}", ly_do="chu_go")
        if kq != "dang_chay":
            ops.conn.execute("UPDATE luot_chay SET ket_qua = ? WHERE session_id = ?", (kq, f"S{i}"))
    ops.conn.commit()
    hom_nay = dt.datetime.now(VN_TZ).date()
    assert lc.luot_theo_ngay(ops.conn, hom_nay=hom_nay) == {hom_nay.isoformat(): {"thanh_cong": 2, "loi": 1}}
    assert lc.luot_theo_ngay(ops.conn, vai="social", hom_nay=hom_nay) == {}


def test_hook_ghi_luot_vai(ops, tmp_path, monkeypatch):
    _so_phien(tmp_path)
    touch_heartbeat(_db(ops), session_id="S2", role="phien", state="cho_lenh")
    assert _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S2", "prompt": "làm đi"}, monkeypatch, tmp_path) == (0, "", "")
    (r,) = _luot(ops)
    assert r["ket_qua"] == "dang_chay" and r["ly_do"] == "chu_go" and r["local_id"] == "local_c" and r["vai"] == "content"

    bat_dau = r["bat_dau_luc"]
    tep = tmp_path / "t.jsonl"
    tep.write_text(
        json.dumps({"type": "assistant", "timestamp": "2999-01-01T00:00:00Z", "message": {"content": [{"type": "tool_use"}] * 4}}),
        encoding="utf-8",
    )
    ma = _tao(ops)  # trigger sinh lời giao việc đang chờ cho content
    danh_thuc(ops, "content", ly_do="giao_viec", ma_phieu=ma)
    code, _, err = _hook(
        {"hook_event_name": "Stop", "session_id": "S2", "last_assistant_message": "Xong rồi", "transcript_path": str(tep)},
        monkeypatch,
        tmp_path,
    )
    assert code == 2 and "[ĐÁNH THỨC #" in err
    cu, moi = _luot(ops)
    assert cu["ket_qua"] == "thanh_cong" and cu["so_cong_cu"] == 4 and cu["tom_tat"] == "Xong rồi" and cu["bat_dau_luc"] == bat_dau
    assert moi["ket_qua"] == "dang_chay" and moi["ly_do"] == "giao_viec" and moi["ma_phieu"] == ma


def test_hook_ghi_luot_truc_ban(ops, tmp_path, monkeypatch):
    start_duty(tmp_path, "S1")
    touch_heartbeat(_db(ops), session_id="S1", role="ceo", state="cho_lenh")
    ma = _tao(ops)
    while claim_next_instruction(_db(ops), session_id="S1"):  # bỏ lời sinh khi tạo phiếu
        pass
    enqueue_web_instruction(
        ops.conn, "phiếu bị trả về", kind="he_thong", meta={"vai": "ceo", "ly_do": "bi_tra_ve", "ma_phieu": ma}
    )
    code, _, err = _hook({"hook_event_name": "Stop", "session_id": "S1"}, monkeypatch, tmp_path)
    assert code == 2 and "LỆNH TỪ WEB" in err
    (r,) = _luot(ops)
    assert r["vai"] == "ceo" and r["ly_do"] == "bi_tra_ve" and r["ma_phieu"] == ma and r["ket_qua"] == "dang_chay"
    enqueue_web_instruction(ops.conn, "chỉ đạo mới", kind="chi_dao")
    _hook({"hook_event_name": "Stop", "session_id": "S1", "last_assistant_message": "ok"}, monkeypatch, tmp_path)
    cu, moi = _luot(ops)
    assert cu["ket_qua"] == "thanh_cong" and moi["ly_do"] == "chu_go" and moi["ma_phieu"] is None


def test_hook_khong_hong_khi_thieu_bang(tmp_path, monkeypatch):
    db = tmp_path / ".memory" / "office_brain.db"
    db.parent.mkdir(parents=True)
    conn = sqlite3.connect(db)
    conn.execute(
        "CREATE TABLE desktop_heartbeat (session_id TEXT PRIMARY KEY, role TEXT, state TEXT, detail TEXT, last_seen TEXT)"
    )
    conn.commit()
    conn.close()
    _so_phien(tmp_path)
    assert _hook({"hook_event_name": "UserPromptSubmit", "session_id": "S2", "prompt": "x"}, monkeypatch, tmp_path) == (0, "", "")
    assert _hook({"hook_event_name": "Stop", "session_id": "S2", "last_assistant_message": "x"}, monkeypatch, tmp_path)[0] in (0, 2)


def test_session_start_ngat_luot_cu_cua_vai(ops, tmp_path, monkeypatch):
    """App khởi động lại giữa lượt: SessionStart đóng lượt cũ thành bị ngắt, lời đánh thức sau mở lượt mới."""
    _so_phien(tmp_path)
    touch_heartbeat(_db(ops), session_id="S2", role="phien", state="cho_lenh")
    cu = lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec", luc=_iso(7200))
    # SessionStart nguồn khác (không phải khởi động lại) không đụng lượt.
    assert _hook({"hook_event_name": "SessionStart", "session_id": "S2", "source": "compact"}, monkeypatch, tmp_path) == (0, "", "")
    assert _luot(ops)[0]["ket_qua"] == "dang_chay"
    ma = _tao(ops)  # lời giao việc đang chờ cho content
    code, _, err = _hook({"hook_event_name": "SessionStart", "session_id": "S2", "source": "resume"}, monkeypatch, tmp_path)
    assert code == 2 and "[ĐÁNH THỨC #" in err
    dong = {r["id"]: r for r in _luot(ops)}
    assert dong[cu]["ket_qua"] == "bi_ngat" and dong[cu]["ket_thuc_luc"]
    moi = [r for i, r in dong.items() if i != cu]
    assert len(moi) == 1 and moi[0]["ket_qua"] == "dang_chay" and moi[0]["ma_phieu"] == ma


def test_session_start_ngat_luot_cu_cua_truc_ban(ops, tmp_path, monkeypatch):
    start_duty(tmp_path, "S1")
    touch_heartbeat(_db(ops), session_id="S1", role="ceo", state="cho_lenh")
    cu = lc.bat_dau_luot(ops.conn, vai="ceo", session_id="S1", ly_do="chu_go")
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="chu_go")
    assert _hook({"hook_event_name": "SessionStart", "session_id": "S1", "source": "startup"}, monkeypatch, tmp_path)[0] in (0, 2)
    kq = {r["session_id"]: r["ket_qua"] for r in _luot(ops)}
    assert kq == {"S1": "bi_ngat", "S2": "dang_chay"}
    assert [r["id"] for r in _luot(ops) if r["ket_qua"] == "bi_ngat"] == [cu]
