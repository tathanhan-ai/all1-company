"""Hàng đánh thức theo vai, trigger đánh thức theo trạng thái, hook chờ của đoạn chat vai."""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path

import pytest

from ai_office import thong_bao
from ai_office.desktop_bridge import (
    claim_next_instruction,
    ensure_desktop_bridge_schema,
    start_duty,
    touch_heartbeat,
)
from ai_office.hang_viec import (
    cau_danh_thuc,
    danh_thuc,
    danh_thuc_trong_loi,
    dat_tam_dung,
    dinh_tuyen_danh_thuc,
    la_the_he_moi,
    nhan_danh_thuc,
    tang_the_he,
    vai_cua_phien,
)
from ai_office.hooks import truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore, now_iso
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import liet_ke_binh_luan, liet_ke_hoat_dong, tao_phieu_cua_chu
from ai_office.phieu_kho import tac_gia

DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_CONTENT = "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-09 | ĐANG DÙNG |"
NHAP = "3 giây đầu gọi đúng nỗi đau quên việc của chủ shop và hướng dẫn 3 bước xử lý ngay."
_DAT = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=2)
_TRUOT = dict(yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=1, trong_quyen_han=1)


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


@pytest.fixture()
def duong(monkeypatch: pytest.MonkeyPatch) -> list[dict]:
    """Ghi lại kết quả mỗi lần `hang_viec.danh_thuc` được gọi (kể cả từ phieu_giao)."""
    import ai_office.hang_viec as hv

    goc = hv.danh_thuc
    ghi: list[dict] = []

    def boc(*a, **k):
        r = goc(*a, **k)
        ghi.append(r)
        return r

    monkeypatch.setattr(hv, "danh_thuc", boc)
    return ghi


def _db(ops) -> str:
    return ops.store.db_path_str


def _so_phien(root: Path, *dong: str) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n"
        + DAU_SO
        + "\n|---|---|---|---|---|---|---|---|\n"
        + "".join(d + "\n" for d in dong)
        + "\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )


def _content_song(ops, root: Path) -> None:
    _so_phien(root, DONG_CONTENT)
    touch_heartbeat(_db(ops), session_id="S2", role="phien", state="cho_lenh")


def _truc_ban_song(ops, root: Path) -> None:
    start_duty(root, "S1")
    touch_heartbeat(_db(ops), session_id="S1", role="ceo", state="cho_lenh")


def _hang_doi(ops) -> list[sqlite3.Row]:
    ensure_desktop_bridge_schema(ops.conn)
    return ops.conn.execute("SELECT * FROM channel_outbox ORDER BY id").fetchall()


def _loi(ops, ma: str, ly_do: str) -> list[str]:
    rows = ops.conn.execute(
        "SELECT vai FROM danh_thuc WHERE ma_phieu = ? AND ly_do = ? ORDER BY id", (ma, ly_do)
    ).fetchall()
    return [str(r[0]) for r in rows]


def _dong_dt(ops, id_: int) -> sqlite3.Row:
    return ops.conn.execute("SELECT * FROM danh_thuc WHERE id = ?", (id_,)).fetchone()


def _phieu(ops, ma: str) -> sqlite3.Row:
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()


def _tao(ops, **kw) -> str:
    kw.setdefault("tieu_de", "Viết bài")
    kw.setdefault("nguoi_nhan", "content")
    return tao_phieu_cua_chu(ops, **kw)["task_code"]


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path, **env: str) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.setenv("AI_OFFICE_TRUC_BAN_WAIT_S", "1")
    monkeypatch.setenv("AI_OFFICE_TRUC_BAN_WATCH_OWNER", "0")
    for k, v in env.items():
        monkeypatch.setenv(k, v)
    return truc_ban_hook.process(data)


# --- định tuyến -------------------------------------------------------------------------------------------


def test_vai_song_thi_vao_hang_rieng(ops, tmp_path, duong):
    _content_song(ops, tmp_path)
    ma = _tao(ops)
    assert [r["duong"] for r in duong] == ["vai"]
    assert _hang_doi(ops) == []
    assert _dong_dt(ops, duong[0]["id"])["trang_thai"] == "cho"
    cac = nhan_danh_thuc(_db(ops), vai="content", session_id="S2")
    assert cac is not None and len(cac) == 1
    assert cac[0]["ly_do"] == "giao_viec" and cac[0]["ma_phieu"] == ma and cac[0]["id"] == duong[0]["id"]
    assert f"nhận phiếu {ma}" in cac[0]["noi_dung"]
    d = _dong_dt(ops, duong[0]["id"])
    assert d["trang_thai"] == "da_nhan" and d["nhan_boi"] == "S2" and d["nhan_luc"]
    assert nhan_danh_thuc(_db(ops), vai="content", session_id="S2") is None


def test_khong_co_doan_chat_thi_qua_truc_ban(ops, tmp_path, duong):
    _truc_ban_song(ops, tmp_path)
    ma = _tao(ops)
    assert [r["duong"] for r in duong] == ["truc_ban"]
    hang = _hang_doi(ops)
    assert len(hang) == 1
    assert "[ĐÁNH THỨC #" in hang[0]["content_text"] and f"nhận phiếu {ma}" in hang[0]["content_text"]
    assert hang[0]["content_text"].startswith(f"＠[04. Content & Kịch Bản] [ĐÁNH THỨC #{duong[0]['id']}] ")
    d = _dong_dt(ops, duong[0]["id"])
    assert d["trang_thai"] == "qua_truc_ban" and d["outbox_id"] == hang[0]["id"]


def test_khong_ai_song_thi_canh_bao(ops, tmp_path, duong, monkeypatch):
    cai_dat: list[str] = []
    chu: list[tuple] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: cai_dat.append(text) or True)
    monkeypatch.setattr(thong_bao, "gui_chu", lambda *a, **k: chu.append(a) or True)
    ma = _tao(ops)
    assert [r["duong"] for r in duong] == ["chua_ai_nhan"]
    he_thong = [b for b in liet_ke_binh_luan(ops.conn, ma) if b["tac_gia_loai"] == "he_thong"]
    assert len(he_thong) == 1
    assert "Chưa ai nhận: " in he_thong[0]["noi_dung"] and "chưa có đoạn chat đang mở" in he_thong[0]["noi_dung"]
    assert any(h["loai"] == "chua_ai_nhan" for h in liet_ke_hoat_dong(ops.conn, ma))
    assert cai_dat == [f"Phiếu {ma} chưa ai nhận: vai content chưa có đoạn chat đang mở và Trực ban không trực."]
    assert chu == []
    hang = _hang_doi(ops)
    assert len(hang) == 1 and hang[0]["delivered_at"] is None  # vẫn chờ Trực ban
    assert _dong_dt(ops, duong[0]["id"])["trang_thai"] == "chua_ai_nhan"

    # Lần định tuyến sau không thêm bình luận lần hai cho cùng phiếu.
    dinh_tuyen_danh_thuc(ops)
    assert len([b for b in liet_ke_binh_luan(ops.conn, ma) if b["tac_gia_loai"] == "he_thong"]) == 1

    ma2 = _tao(ops, tieu_de="Viết bài hai")
    assert duong[-1]["duong"] == "chua_ai_nhan"
    assert len(cai_dat) == 1  # tối đa một tin cho mỗi vai trong 1 giờ
    assert any("Chưa ai nhận: " in b["noi_dung"] for b in liet_ke_binh_luan(ops.conn, ma2))
    assert chu == []


def test_vai_nhan_truoc_thi_truc_ban_khong_nhan_lai(ops, tmp_path, duong):
    """Review Focus 1: lời đã qua Trực ban nhưng Trực ban chưa nhận; đoạn chat vai nhận trước thì Trực ban không nhận lại."""
    _truc_ban_song(ops, tmp_path)
    ma = _tao(ops)
    assert [r["duong"] for r in duong] == ["truc_ban"]
    _content_song(ops, tmp_path)
    cac = nhan_danh_thuc(_db(ops), vai="content", session_id="S2")
    assert cac is not None and [c["ma_phieu"] for c in cac] == [ma]
    assert claim_next_instruction(_db(ops), session_id="S1") is None
    hang = _hang_doi(ops)
    assert len(hang) == 1 and hang[0]["delivered_via"] == "vai:S2" and hang[0]["delivered_at"]
    # Định tuyến lại không gửi lần hai.
    dinh_tuyen_danh_thuc(ops)
    assert len(_hang_doi(ops)) == 1
    assert nhan_danh_thuc(_db(ops), vai="content", session_id="S2") is None


def test_truc_ban_nhan_truoc_thi_vai_khong_nhan_lai(ops, tmp_path, duong):
    _truc_ban_song(ops, tmp_path)
    _tao(ops)
    assert claim_next_instruction(_db(ops), session_id="S1") is not None
    _content_song(ops, tmp_path)
    assert nhan_danh_thuc(_db(ops), vai="content", session_id="S2") is None


def test_doan_chat_vai_chet_thi_loi_dang_cho_chuyen_qua_truc_ban(ops, tmp_path, duong):
    import datetime as dt

    _content_song(ops, tmp_path)
    _tao(ops)
    assert duong[0]["duong"] == "vai"
    _truc_ban_song(ops, tmp_path)
    sau = dt.datetime.now(dt.timezone.utc) + dt.timedelta(seconds=300)
    # Trực ban vẫn trực lúc đó (nhịp tim mới), đoạn chat vai im quá 180 giây.
    touch_heartbeat(_db(ops), session_id="S1", role="ceo", state="dang_lam")
    ket = dinh_tuyen_danh_thuc(ops, now=sau)
    assert [(k["id"], k["duong"]) for k in ket] == [(duong[0]["id"], "truc_ban")]
    assert _dong_dt(ops, duong[0]["id"])["trang_thai"] == "qua_truc_ban"


def test_tam_dung_giu_loi_danh_thuc(ops, tmp_path, duong):
    _content_song(ops, tmp_path)
    dat_tam_dung(ops, "content", True)
    ma = _tao(ops)
    assert [r["duong"] for r in duong] == ["tam_dung"]
    assert any("đang tạm dừng" in b["noi_dung"] for b in liet_ke_binh_luan(ops.conn, ma))
    assert nhan_danh_thuc(_db(ops), vai="content", session_id="S2") is None
    assert _hang_doi(ops) == []
    dat_tam_dung(ops, "content", False)
    cac = nhan_danh_thuc(_db(ops), vai="content", session_id="S2")
    assert cac is not None and [c["ma_phieu"] for c in cac] == [ma]
    with pytest.raises(KeyError):
        dat_tam_dung(ops, "khong-co-vai-nay", True)


def test_trigger_sinh_loi_danh_thuc(ops, tmp_path):
    p = _tao(ops, tieu_de="Chiến dịch Tết", nguoi_nhan="leader", can_chu_duyet=True)
    ops.conn.execute("UPDATE office_tasks SET ticket_type = 'phong' WHERE task_code = ?", (p,))
    ops.conn.commit()
    pa = _tao(ops, tieu_de="Bài một", phieu_cha=p)
    pb = _tao(ops, tieu_de="Bài hai", phieu_cha=p)
    d = _tao(ops, tieu_de="Đăng bài", nguoi_nhan="social")
    ops.conn.execute("UPDATE office_tasks SET depends_on_code = ? WHERE task_code = ?", (pa, d))
    ops.conn.commit()
    nguoi_cham = str(_phieu(ops, pa)["reviewer_slug"])

    assert ops.submit_task_draft_and_self_check(task_code=pa, draft_text=NHAP)["ok"] is True
    assert _loi(ops, pa, "can_cham") == [nguoi_cham]

    ops.submit_peer_review(task_code=pa, **_TRUOT)
    assert _phieu(ops, pa)["status"] == "needs_revision"
    assert _loi(ops, pa, "bi_tra_ve") == ["content"]

    ops.submit_peer_review(task_code=pa, **_DAT)
    assert _phieu(ops, pa)["status"] == "done"
    assert _phieu(ops, d)["status"] == "in_progress"
    assert _loi(ops, d, "het_bi_chan") == ["social"]
    assert _loi(ops, p, "viec_con_xong") == []

    ops.submit_peer_review(task_code=pb, **_DAT)
    assert _phieu(ops, pb)["status"] == "done"
    assert _phieu(ops, p)["status"] not in ("done", "cancelled")
    assert _loi(ops, p, "viec_con_xong") == ["leader"]


def test_loi_do_trigger_co_cau_chi_dan(ops):
    """Lời do trigger ghi (noi_dung rỗng) tới đoạn chat vai vẫn có câu chỉ dẫn theo lý do."""
    ma = _tao(ops)
    nguoi_cham = str(_phieu(ops, ma)["reviewer_slug"])
    assert ops.submit_task_draft_and_self_check(task_code=ma, draft_text=NHAP)["ok"] is True
    cac = nhan_danh_thuc(_db(ops), vai=nguoi_cham, session_id="S3")
    assert cac is not None and [c["ly_do"] for c in cac] == ["can_cham"]
    cau = cau_danh_thuc(cac, session_id="S3")
    assert f"- chấm chéo phiếu {ma}, đọc tasks/{ma}.md" in cau.split("\n")

    # Nhiều lời một lượt: lời sau lời đầu cũng mang lý do của nó.
    ops.submit_peer_review(task_code=ma, **_TRUOT)
    cac = nhan_danh_thuc(_db(ops), vai="content", session_id="S2")
    assert cac is not None and [c["ly_do"] for c in cac] == ["giao_viec", "bi_tra_ve"]
    dong = cau_danh_thuc(cac, session_id="S2").split("\n")
    assert dong[1] == f"- nhận phiếu {ma}, đọc tasks/{ma}.md"
    assert dong[2] == f"- phiếu {ma} bị trả về, đọc bình luận của người chấm trong tasks/{ma}.md"


def test_vai_tu_nhan_phieu_khong_tu_danh_thuc_minh(ops):
    a = _tao(ops, tieu_de="Việc trước")
    b = _tao(ops, tieu_de="Việc sau", nguoi_nhan="social")
    ops.conn.execute("UPDATE office_tasks SET depends_on_code = ? WHERE task_code = ?", (a, b))
    ops.conn.commit()
    with tac_gia(ops.conn, "social"):
        ops.conn.execute("UPDATE office_tasks SET status = 'in_progress' WHERE task_code = ?", (b,))
    assert _loi(ops, b, "het_bi_chan") == []


def test_chuyen_du_lieu_khong_sinh_danh_thuc(ops):
    ma = _tao(ops)

    def dem() -> int:
        return int(ops.conn.execute("SELECT COUNT(*) FROM danh_thuc").fetchone()[0])

    truoc = dem()
    with tac_gia(ops.conn, "chuyen_du_lieu"):
        ops.conn.execute("UPDATE office_tasks SET status = 'needs_revision' WHERE task_code = ?", (ma,))
    assert dem() == truoc
    # Đối chứng: ngoài khối chuyển dữ liệu thì có lời đánh thức.
    ops.conn.execute("UPDATE office_tasks SET status = 'in_progress' WHERE task_code = ?", (ma,))
    ops.conn.execute("UPDATE office_tasks SET status = 'needs_revision' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    assert dem() == truoc + 1


def test_loi_cu_bi_bo(ops):
    ma = _tao(ops)
    ops.conn.execute("UPDATE office_tasks SET status = 'done' WHERE task_code = ?", (ma,))
    ma2 = _tao(ops, tieu_de="Việc đang làm")
    ops.conn.execute("UPDATE office_tasks SET status = 'in_progress' WHERE task_code = ?", (ma2,))
    ids = []
    for m, ly_do in ((ma, "bi_tra_ve"), (ma2, "can_cham"), (ma, "binh_luan_chu")):
        cur = ops.conn.execute(
            "INSERT INTO danh_thuc (vai, ma_phieu, ly_do, noi_dung, tao_luc) VALUES ('content', ?, ?, 'x', ?)",
            (m, ly_do, now_iso()),
        )
        ids.append(int(cur.lastrowid))
    ops.conn.commit()
    ket = {k["id"]: k for k in dinh_tuyen_danh_thuc(ops)}
    assert ket[ids[0]] == {"id": ids[0], "vai": "content", "ma_phieu": ma, "duong": "bo"}
    assert _dong_dt(ops, ids[0])["trang_thai"] == "bo"
    assert _dong_dt(ops, ids[1])["trang_thai"] == "bo"
    # Bình luận của chủ trên phiếu đã xong vẫn được đưa tới (không coi là cũ).
    assert _dong_dt(ops, ids[2])["trang_thai"] != "bo"


def test_vai_ceo_di_hang_truc_ban(ops, tmp_path):
    ma = _tao(ops)
    r = danh_thuc(ops, "ceo", ly_do="giao_viec", ma_phieu=ma)
    d = _dong_dt(ops, r["id"])
    assert d["outbox_id"] is not None and r["duong"] == "chua_ai_nhan"
    o = ops.conn.execute("SELECT * FROM channel_outbox WHERE id = ?", (d["outbox_id"],)).fetchone()
    assert '"vai": "ceo"' in o["meta_json"] and f'"danh_thuc_id": "{r["id"]}"' in o["meta_json"]
    assert o["event_kind"] == "web_chi_dao"
    _truc_ban_song(ops, tmp_path)
    r2 = danh_thuc(ops, "ceo", ly_do="bi_tra_ve", ma_phieu=ma)
    assert r2["duong"] == "bo"  # phiếu không còn bị trả về
    ops.conn.execute("UPDATE office_tasks SET status = 'needs_revision' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    r3 = danh_thuc(ops, "ceo", ly_do="bi_tra_ve", ma_phieu=ma)
    assert r3["duong"] == "truc_ban"
    o3 = ops.conn.execute(
        "SELECT * FROM channel_outbox WHERE id = ?", (_dong_dt(ops, r3["id"])["outbox_id"],)
    ).fetchone()
    assert o3["event_kind"] == "web_he_thong"
    assert f"phiếu {ma} bị trả về, đọc bình luận của người chấm trong tasks/{ma}.md" in o3["content_text"]
    with pytest.raises(ValueError):
        danh_thuc(ops, "content", ly_do="khong_ro", ma_phieu=ma)


def test_cau_danh_thuc_va_bat_ma():
    cau = cau_danh_thuc(
        [
            {"id": 7, "ly_do": "can_cham", "ma_phieu": "261209-01", "noi_dung": "chấm chéo phiếu 261209-01, đọc tasks/261209-01.md"},
            {"id": 9, "ly_do": "binh_luan_chu", "ma_phieu": "261209-02", "noi_dung": "Nhớ thêm giá"},
        ],
        session_id="S2",
    )
    dong = cau.split("\n")
    assert dong[0] == "[ĐÁNH THỨC #7 · Được giao việc]"
    assert dong[1] == "- chấm chéo phiếu 261209-01, đọc tasks/261209-01.md"
    assert dong[2] == "- chủ vừa bình luận phiếu 261209-02: Nhớ thêm giá"
    assert dong[3] == "[HẾT ĐÁNH THỨC #7]"
    assert re.match(
        r"Mã phiên này: S2\. Giờ hiện tại: \d{4}-\d\d-\d\d \d\d:\d\d\. Làm theo skill nhan-vai: gọi phieu_cua_toi\(ma_phien=\"S2\"\)", dong[4]
    )
    assert danh_thuc_trong_loi("＠[Content] [ĐÁNH THỨC #42] nhận phiếu") == 42
    assert danh_thuc_trong_loi("[ĐÁNH THỨC #7 · Được giao việc]") is None
    assert danh_thuc_trong_loi("không có gì") is None


def test_vai_cua_phien(ops, tmp_path):
    assert vai_cua_phien(tmp_path, "S2") is None
    _so_phien(tmp_path, DONG_CONTENT)
    assert vai_cua_phien(tmp_path, "S2") == "content"
    start_duty(tmp_path, "S1")
    assert vai_cua_phien(tmp_path, "S1") == "ceo"


# --- hook -------------------------------------------------------------------------------------------------


def test_hook_stop_vai_cho_va_danh_thuc(ops, tmp_path, monkeypatch):
    _content_song(ops, tmp_path)
    ma = _tao(ops)
    code, out, err = _hook({"hook_event_name": "Stop", "session_id": "S2"}, monkeypatch, tmp_path)
    assert code == 2 and out == ""
    assert "[ĐÁNH THỨC #" in err and 'ma_phien="S2"' in err and ma in err
    hb = ops.conn.execute("SELECT state, detail FROM desktop_heartbeat WHERE session_id = 'S2'").fetchone()
    assert hb["state"] == "dang_lam" and hb["detail"].startswith("danh thuc #")

    bat_dau = time.monotonic()
    assert _hook({"hook_event_name": "Stop", "session_id": "S2"}, monkeypatch, tmp_path) == (0, "", "")
    assert time.monotonic() - bat_dau < 15
    hb = ops.conn.execute("SELECT state, role FROM desktop_heartbeat WHERE session_id = 'S2'").fetchone()
    assert hb["state"] == "cho_lenh" and hb["role"] == "phien"


def test_hook_stop_che_do_block_va_phien_khong_vai(ops, tmp_path, monkeypatch):
    _content_song(ops, tmp_path)
    _tao(ops)
    # Chế độ block: đoạn chat vai không chờ, đánh dấu rảnh như cũ.
    assert _hook(
        {"hook_event_name": "Stop", "session_id": "S2"}, monkeypatch, tmp_path, AI_OFFICE_TRUC_BAN_MODE="block"
    ) == (0, "", "")
    hb = ops.conn.execute("SELECT state FROM desktop_heartbeat WHERE session_id = 'S2'").fetchone()
    assert hb["state"] == "ranh"
    # Phiên không có dòng sổ phiên: rảnh, không chờ.
    assert _hook({"hook_event_name": "Stop", "session_id": "S9"}, monkeypatch, tmp_path) == (0, "", "")
    assert nhan_danh_thuc(_db(ops), vai="content", session_id="S2") is not None


def test_hook_session_start_vai_vao_lai(ops, tmp_path, monkeypatch):
    _content_song(ops, tmp_path)
    _tao(ops)
    code, _, err = _hook(
        {"hook_event_name": "SessionStart", "session_id": "S2", "source": "resume"}, monkeypatch, tmp_path
    )
    assert code == 2 and "[ĐÁNH THỨC #" in err
    assert _hook(
        {"hook_event_name": "SessionStart", "session_id": "S7", "source": "startup"}, monkeypatch, tmp_path
    ) == (0, "", "")


def test_the_he_moi_thay_the_cu(ops):
    assert tang_the_he(_db(ops), "S2") == 1
    assert tang_the_he(_db(ops), "S2") == 2
    assert la_the_he_moi(_db(ops), "S2", 1) is False
    assert la_the_he_moi(_db(ops), "S2", 2) is True
    assert la_the_he_moi(_db(ops), "S9", 1) is False


def test_loi_nhan_chuyen_tu_truc_ban(ops, tmp_path, monkeypatch, duong):
    _truc_ban_song(ops, tmp_path)
    _tao(ops)
    id_ = duong[0]["id"]
    lenh = claim_next_instruction(_db(ops), session_id="S1")
    assert lenh is not None and f"[ĐÁNH THỨC #{id_}]" in lenh["text"]
    _so_phien(tmp_path, DONG_CONTENT)
    assert _hook(
        {"hook_event_name": "UserPromptSubmit", "session_id": "S2", "prompt": lenh["text"]}, monkeypatch, tmp_path
    ) == (0, "", "")
    d = _dong_dt(ops, id_)
    assert d["trang_thai"] == "da_nhan" and d["nhan_boi"] == "S2"
