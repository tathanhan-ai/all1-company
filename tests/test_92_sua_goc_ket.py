"""Bốn sửa gốc sau sự cố 10/12 trên all1.

1. Người làm hoặc người chấm tự gỡ Kẹt chính vai AI đã báo (`doi_trang_thai(trang_thai="dang_lam")`).
2. Đoạn chat vai mở lại với mã phiên mới: sổ phiên tự đổi mã (chỉ khi mã cũ đã chết, đúng một dòng).
3. Việc `chua_ai_nhan` quá 5 phút mà vai không có waiter: báo chủ một lần kèm link `claude://`; web có nút mở.
4. Bộ nhớ đệm mã băm chỉ cho đường hiển thị web; chốt Chrome và lời Đồng ý của chủ vẫn băm thật.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import bai_tuan, hang_viec, luot_hen_gio, so_duyet, thong_bao
from ai_office import cong_cu_phieu as ccp
from ai_office.desktop_bridge import (
    CHAT_CLOSED_STATE,
    parse_session_register,
    read_truc_ban_state,
    start_duty,
    touch_heartbeat,
)
from ai_office.hooks import truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import liet_ke_binh_luan, tao_phieu_cua_chu, them_binh_luan
from ai_office.phieu_kho import tac_gia

DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_CEO = "| CEO | thư mục thương hiệu | `ceo` | local_ceo | OLD-CEO | theo gói | 2026-12-06 | ĐANG DÙNG |"
DONG_CONTENT = "| Content | Phòng Chiến lược và Nội dung | `content` | local_c | OLD-C | sonnet | 2026-12-09 | ĐANG DÙNG |"
DONG_LEADER = "| Leader | thư mục thương hiệu | `leader` | local_l | S-L | sonnet | 2026-12-09 | ĐANG DÙNG |"
DONG_SOCIAL = "| Social | Phòng Kinh doanh | `social` | local_s | S-S | sonnet | 2026-12-09 | ĐANG DÙNG |"
NHAP = "3 giây đầu gọi đúng nỗi đau quên việc của chủ shop và hướng dẫn 3 bước xử lý ngay."
TU_CHAM_9 = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=1)


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    eng.enable_role("leader")
    eng.enable_role("social", department_name="Kinh doanh")
    try:
        yield eng
    finally:
        store.close()


def _db(ops) -> str:
    return ops.store.db_path_str


def _so_phien(root: Path, *dong: str) -> Path:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\nThương hiệu: Thử · Thư mục: X\n\n" + DAU_SO
        + "\n|---|---|---|---|---|---|---|---|\n" + "".join(d + "\n" for d in dong)
        + "\n## Đoạn chat đã lưu trữ\n\n| Đoạn chat | Vai | Địa chỉ nhắn | Lưu trữ ngày | Lý do |\n|---|---|---|---|---|\n",
        encoding="utf-8",
    )  # fmt: skip
    return p


def _tao(ops, **kw) -> str:
    kw.setdefault("tieu_de", "Viết bài")
    kw.setdefault("nguoi_nhan", "content")
    return tao_phieu_cua_chu(ops, **kw)["task_code"]


def _phieu(ops, ma: str) -> sqlite3.Row:
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()


# =========================================================================================================
# 1. Tự gỡ Kẹt
# =========================================================================================================


def _ket(ops, ma: str, vai: str = "content", ly_do: str = "chờ lượt hẹn giờ") -> None:
    r = ccp.doi_trang_thai(ops, vai=vai, ma=ma, trang_thai="blocked", ly_do=ly_do)
    assert r["ok"] is True, r
    assert _phieu(ops, ma)["status"] == "blocked"


def test_go_ket_nguoi_lam_tu_go_ket_cua_minh(ops):
    ma = _tao(ops)
    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    _ket(ops, ma)
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do="đã hẹn giờ xong")
    assert r["ok"] is True, r
    assert r["trang_thai"] == "in_progress"
    row = _phieu(ops, ma)
    assert row["status"] == "in_progress" and row["blocked_reason"] is None
    bl = liet_ke_binh_luan(ops.conn, ma)
    assert bl[-1]["noi_dung"] == "Hết Kẹt: đã hẹn giờ xong"
    assert bl[-1]["tac_gia"] == "content" and bl[-1]["tac_gia_loai"] == "vai"
    # Tên nội bộ cũng nhận.
    _ket(ops, ma, ly_do="lần hai")
    assert ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="in_progress", ly_do="xong")["ok"] is True


def test_go_ket_nguoi_cham_go_duoc(ops):
    ma = _tao(ops)
    cham = str(_phieu(ops, ma)["reviewer_slug"])
    assert cham and cham != "content"
    _ket(ops, ma, vai=cham, ly_do="chờ số liệu tuần")
    r = ccp.doi_trang_thai(ops, vai=cham, ma=ma, trang_thai="dang_lam", ly_do="đã có số liệu")
    assert r["ok"] is True, r
    assert _phieu(ops, ma)["status"] == "in_progress"
    # Người làm được đánh thức vì người gỡ không phải người làm.
    loi = ops.conn.execute(
        "SELECT vai FROM danh_thuc WHERE ma_phieu = ? AND ly_do = 'het_bi_chan'", (ma,)
    ).fetchall()
    assert [str(x[0]) for x in loi] == ["content"]


def test_go_ket_vai_khac_bi_tu_choi(ops):
    ma = _tao(ops)
    _ket(ops, ma)
    r = ccp.doi_trang_thai(ops, vai="social", ma=ma, trang_thai="dang_lam", ly_do="tôi gỡ hộ")
    assert r["ok"] is False
    assert _phieu(ops, ma)["status"] == "blocked"


def test_go_ket_phieu_chu_dat_ket_bi_tu_choi(ops):
    ma = _tao(ops)
    with tac_gia(ops.conn, "chu"):
        ops.conn.execute(
            "UPDATE office_tasks SET status = 'blocked', blocked_reason = 'Chờ chủ gửi ảnh' WHERE task_code = ?", (ma,)
        )
    them_binh_luan(ops, ma, noi_dung="Kẹt: chờ chủ gửi ảnh", tac_gia_loai="chu", tac_gia="chu", hieu_ung=False)
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do="tôi thấy xong rồi")
    assert r["ok"] is False
    assert "chủ" in r["loi"].lower()
    assert _phieu(ops, ma)["status"] == "blocked"


def test_go_ket_he_thong_dat_ket_bi_tu_choi(ops):
    """Kẹt do máy chủ đặt (chấm chéo vòng 2 trượt), dù trước đó vai từng báo Kẹt rồi được mở lại."""
    ma = _tao(ops)
    _ket(ops, ma)
    ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do="hết kẹt")
    # Vài giây sau, máy chủ đặt Kẹt (không có bình luận "Kẹt:" mới), trigger gán tác giả về người chấm như cham_cheo.
    ops.conn.execute("UPDATE phieu_binh_luan SET tao_luc = '2026-01-01T00:00:00+00:00' WHERE ma_phieu = ?", (ma,))
    ops.conn.execute(
        "UPDATE office_tasks SET status = 'blocked', waiting_on = 'ceo', blocked_reason = 'Trả lại 2 vòng' "
        "WHERE task_code = ?",
        (ma,),
    )
    ops.conn.execute(
        "UPDATE phieu_hoat_dong SET tac_gia = 'leader' WHERE ma_phieu = ? AND den = 'blocked' AND tac_gia = ''", (ma,)
    )
    ops.conn.commit()
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do="tự gỡ")
    assert r["ok"] is False
    assert _phieu(ops, ma)["status"] == "blocked"


def test_go_ket_thieu_ly_do_bi_tu_choi(ops):
    ma = _tao(ops)
    _ket(ops, ma)
    for ly in ("", "   "):
        r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do=ly)
        assert r["ok"] is False and "ly_do" in r["loi"]
    assert _phieu(ops, ma)["status"] == "blocked"


@pytest.mark.parametrize("trang_thai", ["awaiting_ceo", "awaiting_ops", "done", "cancelled", "in_progress"])
def test_go_ket_phieu_khong_dang_ket_bi_tu_choi(ops, trang_thai):
    ma = _tao(ops)
    _ket(ops, ma)
    ops.conn.execute("UPDATE office_tasks SET status = ? WHERE task_code = ?", (trang_thai, ma))
    ops.conn.commit()
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do="xong rồi")
    assert r["ok"] is False
    assert _phieu(ops, ma)["status"] == trang_thai


def test_go_ket_xong_nop_ket_qua_duoc(ops):
    ma = _tao(ops)
    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    _ket(ops, ma)
    assert ccp.nop_ket_qua(ops, vai="content", ma=ma, ket_qua=NHAP, tu_cham=TU_CHAM_9)["ok"] is False
    assert ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="dang_lam", ly_do="đã có ảnh")["ok"] is True
    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    r = ccp.nop_ket_qua(ops, vai="content", ma=ma, ket_qua=NHAP, tu_cham=TU_CHAM_9)
    assert r["ok"] is True, r
    assert _phieu(ops, ma)["status"] == "review"


def test_go_ket_cau_va_luoc_do_mcp(ops):
    assert "Đang làm" in ccp.CAU_CHI_KET_HOAC_HUY
    ma = _tao(ops)
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="done")
    assert r["ok"] is False and r["loi"] == ccp.CAU_CHI_KET_HOAC_HUY
    luoc = next(s for s in ccp.MCP_CONG_CU_PHIEU if s["name"] == "doi_trang_thai")
    assert "dang_lam" in luoc["inputSchema"]["properties"]["trang_thai"]["enum"]
    assert "gỡ Kẹt" in luoc["description"]


def test_go_ket_luat_trong_templates():
    goc = Path(__file__).resolve().parents[1] / "templates"
    for rel in (
        "LUAT-CHUNG.md",
        "agents/ceo.md",
        "agents/leader.md",
        "agents/dang-bai.md",
        "modules/dang-bai/skills/hen-gio-business-suite/SKILL.md",
    ):
        text = (goc / rel).read_text(encoding="utf-8")
        assert 'trang_thai="dang_lam"' in text, rel
    assert (goc / "agents" / "ceo.md").stat().st_size <= 24_000


# =========================================================================================================
# 2. Tự đổi mã phiên khi đoạn chat vai mở lại
# =========================================================================================================


def _transcript(
    path: Path,
    sid: str,
    *,
    ten: str = "Content",
    agent: str = "ceo",
    truoc: tuple[tuple[str | None, str], ...] = (("OLD-C", "compact"),),
) -> str:
    """Đầu tệp transcript như Claude Desktop ghi (đúng thứ tự trên all1, 10/12)."""
    dong = [
        {"type": "custom-title", "customTitle": ten, "sessionId": sid},
        {"type": "agent-name", "agentName": ten, "sessionId": sid},
        {"type": "agent-setting", "agentSetting": agent, "sessionId": sid},
        {"type": "mode", "mode": "normal", "sessionId": sid},
    ]
    if truoc:
        dong.append(
            {
                "type": "derived-from",
                "v": 1,
                "sessionId": sid,
                "sessions": [{"type": "claude_code_session", "id": i, "via": v} for i, v in truoc],
            }
        )
    dong.append({"type": "user", "message": {"role": "user", "content": "xin chào"}, "sessionId": sid})
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong), encoding="utf-8")
    return str(path)


def _ma_phien(root: Path, vai: str) -> list[str]:
    return [r["ma_phien"] for r in parse_session_register(root)["rows"] if r["vai"] == vai]


def _nhat_ky(root: Path) -> list[dict]:
    p = root / "ops" / "phien-tu-dong.jsonl"
    if not p.is_file():
        return []
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines() if x.strip()]


def _doi(root: Path, sid: str, tp: str | None) -> dict:
    from ai_office import doi_ma_phien

    return doi_ma_phien.cap_nhat_khi_mo_lai(root, sid, tp)


def test_doi_ma_phien_ma_cu_da_chet(ops, tmp_path):
    p = _so_phien(tmp_path, DONG_CEO, DONG_CONTENT, DONG_LEADER)
    touch_heartbeat(_db(ops), session_id="OLD-C", role="phien", state=CHAT_CLOSED_STATE)
    truoc = p.read_text(encoding="utf-8")
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C")
    kq = _doi(tmp_path, "NEW-C", tp)
    assert kq["doi"] is True and kq["vai"] == "content"
    assert _ma_phien(tmp_path, "content") == ["NEW-C"]
    assert _ma_phien(tmp_path, "ceo") == ["OLD-CEO"] and _ma_phien(tmp_path, "leader") == ["S-L"]
    sau = p.read_text(encoding="utf-8")
    assert sau == truoc.replace("| OLD-C |", "| NEW-C |")  # chỉ đổi đúng một ô
    assert not list(p.parent.glob("*.tmp"))
    nk = [x for x in _nhat_ky(tmp_path) if x.get("event") == "doi_ma_phien"]
    assert nk and nk[-1]["tu"] == "OLD-C" and nk[-1]["sang"] == "NEW-C" and nk[-1]["vai"] == "content"
    assert hang_viec.vai_cua_phien(tmp_path, "NEW-C") == "content"
    # Gọi lại: mã đã có trong sổ, không đổi gì.
    assert _doi(tmp_path, "NEW-C", tp)["doi"] is False


def test_doi_ma_phien_theo_agent_setting_va_ten(ops, tmp_path):
    """Không có dòng derived-from: cần cả agentSetting đúng slug lẫn tên đoạn chat đúng ô "Đoạn chat"."""
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C", agent="content", truoc=())
    assert _doi(tmp_path, "NEW-C", tp)["doi"] is True  # không có nhịp tim nào: mã cũ coi là đã chết
    assert _ma_phien(tmp_path, "content") == ["NEW-C"]


def test_doi_ma_phien_ceo_doi_ca_phien_truc(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    start_duty(tmp_path, "OLD-CEO")
    touch_heartbeat(_db(ops), session_id="OLD-CEO", role="ceo", state=CHAT_CLOSED_STATE)
    tp = _transcript(tmp_path / "tx" / "NEW-CEO.jsonl", "NEW-CEO", ten="CEO", truoc=(("OLD-CEO", "compact"),))
    assert _doi(tmp_path, "NEW-CEO", tp)["doi"] is True
    assert _ma_phien(tmp_path, "ceo") == ["NEW-CEO"]
    assert read_truc_ban_state(tmp_path)["session_id"] == "NEW-CEO"
    assert hang_viec.vai_cua_phien(tmp_path, "NEW-CEO") == "ceo"


def test_doi_ma_phien_ma_cu_con_song_khong_doi(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    touch_heartbeat(_db(ops), session_id="OLD-C", role="phien", state="cho_lenh")
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C")
    kq = _doi(tmp_path, "NEW-C", tp)
    assert kq["doi"] is False and "sống" in kq["ly_do"]
    assert _ma_phien(tmp_path, "content") == ["OLD-C"]
    assert any(x.get("event") == "doi_ma_phien_bo_qua" for x in _nhat_ky(tmp_path))
    # Rảnh mới vài phút (đoạn chat còn mở, chưa có waiter) cũng coi là còn sống.
    touch_heartbeat(_db(ops), session_id="OLD-C", role="phien", state="ranh")
    assert _doi(tmp_path, "NEW-C", tp)["doi"] is False
    assert _ma_phien(tmp_path, "content") == ["OLD-C"]


def test_doi_ma_phien_hai_dong_cung_vai_khong_doi(ops, tmp_path):
    hai = "| Content 2 | Phòng Chiến lược và Nội dung | `content` | local_c2 | OLD-C2 | sonnet | 2026-12-09 | ĐANG DÙNG |"
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT, hai)
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C")
    assert _doi(tmp_path, "NEW-C", tp)["doi"] is False
    assert _ma_phien(tmp_path, "content") == ["OLD-C", "OLD-C2"]


@pytest.mark.parametrize("kieu", ["thieu", "rong", "hong", "khong_jsonl", "khong_dau_hieu", "none"])
def test_doi_ma_phien_transcript_hong_hoac_thieu(ops, tmp_path, kieu):
    p = _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    truoc = p.read_text(encoding="utf-8")
    tx = tmp_path / "tx" / "NEW-C.jsonl"
    tx.parent.mkdir(parents=True)
    tp: str | None = str(tx)
    if kieu == "rong":
        tx.write_text("", encoding="utf-8")
    elif kieu == "hong":
        tx.write_bytes(b"\xff\xfe{khong phai json\n\x00\x00{\"type\": \n")
    elif kieu == "khong_jsonl":
        tx = tx.with_suffix(".txt")
        tx.write_text(json.dumps({"type": "agent-setting", "agentSetting": "content"}) + "\n", encoding="utf-8")
        tp = str(tx)
    elif kieu == "khong_dau_hieu":
        tx.write_text(json.dumps({"type": "user", "message": "x"}) + "\n", encoding="utf-8")
    elif kieu == "none":
        tp = None
    kq = _doi(tmp_path, "NEW-C", tp)
    assert kq["doi"] is False
    assert p.read_text(encoding="utf-8") == truoc


def test_doi_ma_phien_doan_chat_moi_mo_tu_doan_chat_khac_khong_cuop_dong_ceo(ops, tmp_path):
    """Đoạn chat con vừa được mở (derived-from chỉ có `launch` từ đoạn chat cha) mang đầu "CEO"/`ceo` như mọi đoạn
    chat của công ty: không bao giờ được ghi đè dòng CEO, kể cả khi đoạn chat CEO cũ đã chết."""
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT, DONG_LEADER)
    touch_heartbeat(_db(ops), session_id="OLD-CEO", role="ceo", state=CHAT_CLOSED_STATE)
    tp = _transcript(tmp_path / "tx" / "moi-mo.jsonl", "MOI-MO", ten="CEO", truoc=(("S-L", "launch"),))
    assert _doi(tmp_path, "MOI-MO", tp)["doi"] is False
    assert _ma_phien(tmp_path, "ceo") == ["OLD-CEO"]
    # Tên "CEO" mà agentSetting khác: cũng không.
    tp2 = _transcript(tmp_path / "tx" / "X.jsonl", "X", ten="Đăng bài", truoc=())
    assert _doi(tmp_path, "X", tp2)["doi"] is False
    assert _ma_phien(tmp_path, "ceo") == ["OLD-CEO"]


def test_doi_ma_phien_dong_luu_tru_khong_tinh(ops, tmp_path):
    luu = "| Content cũ | Phòng Chiến lược và Nội dung | `content` | local_x | OLD-C | sonnet | 2026-12-01 | LƯU TRỮ |"
    _so_phien(tmp_path, DONG_CEO, luu)
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C")
    assert _doi(tmp_path, "NEW-C", tp)["doi"] is False


def _hook(data: dict, monkeypatch: pytest.MonkeyPatch, root: Path) -> tuple[int, str, str]:
    monkeypatch.setenv("AI_OFFICE_ROOT", str(root))
    monkeypatch.delenv("CLAUDE_PROJECT_DIR", raising=False)
    monkeypatch.setenv("AI_OFFICE_TRUC_BAN_WAIT_S", "1")
    monkeypatch.setenv("AI_OFFICE_TRUC_BAN_WATCH_OWNER", "0")
    return truc_ban_hook.process(data)


def test_hook_session_start_doi_ma_roi_nhan_loi_dang_cho(ops, tmp_path, monkeypatch):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    ma = _tao(ops)  # không ai sống: lời nằm ở chua_ai_nhan
    dt_row = ops.conn.execute("SELECT trang_thai FROM danh_thuc WHERE ma_phieu = ?", (ma,)).fetchone()
    assert dt_row["trang_thai"] == "chua_ai_nhan"
    touch_heartbeat(_db(ops), session_id="OLD-C", role="phien", state=CHAT_CLOSED_STATE)
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C")
    code, _, err = _hook(
        {"hook_event_name": "SessionStart", "session_id": "NEW-C", "source": "resume", "transcript_path": tp},
        monkeypatch,
        tmp_path,
    )
    assert code == 2 and "[ĐÁNH THỨC #" in err and ma in err
    assert _ma_phien(tmp_path, "content") == ["NEW-C"]


def test_hook_session_start_ceo_vao_lai_ca(ops, tmp_path, monkeypatch):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    start_duty(tmp_path, "OLD-CEO")
    touch_heartbeat(_db(ops), session_id="OLD-CEO", role="ceo", state=CHAT_CLOSED_STATE)
    ma = _tao(ops, nguoi_nhan="ceo")
    tp = _transcript(tmp_path / "tx" / "NEW-CEO.jsonl", "NEW-CEO", ten="CEO", truoc=(("OLD-CEO", "fork"),))
    code, _, err = _hook(
        {"hook_event_name": "SessionStart", "session_id": "NEW-CEO", "source": "startup", "transcript_path": tp},
        monkeypatch,
        tmp_path,
    )
    assert code == 2 and ma in err
    assert read_truc_ban_state(tmp_path)["session_id"] == "NEW-CEO"


def test_hook_stop_cung_tu_doi_ma(ops, tmp_path, monkeypatch):
    """SessionStart có thể chạy trước khi transcript có dòng đầu: hết lượt đầu (Stop) thì sửa sổ."""
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    tp = _transcript(tmp_path / "tx" / "NEW-C.jsonl", "NEW-C")
    _hook({"hook_event_name": "Stop", "session_id": "NEW-C", "transcript_path": tp}, monkeypatch, tmp_path)
    assert _ma_phien(tmp_path, "content") == ["NEW-C"]


# =========================================================================================================
# 3. Báo việc không ai nhận
# =========================================================================================================


def _lui(ops, phut: int) -> None:
    luc = (datetime.now(dt.timezone.utc) - timedelta(minutes=phut)).replace(microsecond=0).isoformat()
    ops.conn.execute("UPDATE danh_thuc SET tao_luc = ?", (luc,))
    ops.conn.commit()


def _gui_gia() -> tuple[list[str], object]:
    tin: list[str] = []

    def gui(text: str) -> bool:
        tin.append(text)
        return True

    return tin, gui


def test_bao_khong_ai_nhan_qua_5_phut_bao_mot_lan(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    ma = _tao(ops)
    _lui(ops, 6)
    tin, gui = _gui_gia()
    kq = hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui)
    assert len(tin) == 1 and len(kq) == 1
    assert tin[0].startswith(
        f"Việc {ma} giao cho Content chưa có ai nhận vì đoạn chat Content đang tắt. "
        "Anh/chị mở lại đoạn chat đó trong Claude Desktop."
    )
    assert "claude://claude.ai/epitaxy/local_c" in tin[0]
    assert kq[0]["link"] == "claude://claude.ai/epitaxy/local_c"
    assert thong_bao.loi_ky_thuat(tin[0]) == []  # đi được qua gui_chu
    # Gọi lại: không báo trùng.
    assert hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui) == []
    assert len(tin) == 1


def test_bao_khong_ai_nhan_chua_du_5_phut(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    _tao(ops)
    _lui(ops, 3)
    tin, gui = _gui_gia()
    assert hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui) == []
    assert tin == []


def test_bao_khong_ai_nhan_co_waiter_thi_khong_bao(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    _tao(ops)
    _lui(ops, 6)
    touch_heartbeat(_db(ops), session_id="OLD-C", role="phien", state="cho_lenh")
    tin, gui = _gui_gia()
    assert hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui) == []
    assert tin == []


def test_bao_khong_ai_nhan_chua_ghep_telegram_thi_thu_lai(ops, tmp_path, monkeypatch):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    _tao(ops)
    _lui(ops, 6)
    goi: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, *a, **k: goi.append(text) or False)
    assert hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path) == []  # mặc định: kênh người cài đặt
    assert len(goi) == 1
    tin, gui = _gui_gia()
    assert len(hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui)) == 1  # chưa đi thì lần sau thử lại


def test_bao_khong_ai_nhan_ceo_truc_ban_tat(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    ma = _tao(ops, nguoi_nhan="ceo")
    _lui(ops, 10)
    tin, gui = _gui_gia()
    assert len(hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui)) == 1
    assert f"Việc {ma} giao cho CEO" in tin[0] and "claude://claude.ai/epitaxy/local_ceo" in tin[0]


def test_bao_khong_ai_nhan_phieu_da_xong_khong_bao(ops, tmp_path):
    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    ma = _tao(ops)
    _lui(ops, 6)
    ops.conn.execute("UPDATE office_tasks SET status = 'done' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    tin, gui = _gui_gia()
    assert hang_viec.bao_viec_khong_ai_nhan(ops.conn, tmp_path, gui=gui) == []


def test_bao_khong_ai_nhan_db_trong_khong_loi(tmp_path):
    c = sqlite3.connect(":memory:")
    assert hang_viec.bao_viec_khong_ai_nhan(c, tmp_path, gui=lambda t: True) == []


def test_watchdog_chay_buoc_bao(ops, tmp_path, monkeypatch):
    from ai_office import desktop_watchdog

    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    _tao(ops)
    _lui(ops, 6)
    tin, gui = _gui_gia()
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, *a, **k: gui(text))
    monkeypatch.setenv("AI_OFFICE_GAC_WEB", "0")
    monkeypatch.setattr(desktop_watchdog, "machine_status", lambda: {"gui": True, "desktop_chay": True})
    plan = desktop_watchdog.run_once(tmp_path, dry_run=True)
    assert tin == []  # thử thì không gửi gì
    plan = desktop_watchdog.run_once(tmp_path, opener=lambda url: None, sleep=lambda s: None)
    assert len(tin) == 1 and plan["chua_ai_nhan"][0]["vai"] == "content"


def test_api_nhan_su_tra_link_doan_chat(ops, tmp_path):
    from ai_office.nhan_su import lay_nhan_su

    _so_phien(tmp_path, DONG_CEO, DONG_CONTENT)
    ns = lay_nhan_su(ops, "content")
    assert ns["trang_thai"] == "chua_co_doan_chat"
    assert ns["link_doan_chat"] == "claude://claude.ai/epitaxy/local_c"
    assert lay_nhan_su(ops, "social")["link_doan_chat"] is None


# =========================================================================================================
# 4. Bộ nhớ đệm mã băm cho đường hiển thị
# =========================================================================================================


@pytest.fixture()
def dem_bam(monkeypatch):
    dem = {"n": 0}
    goc = bai_tuan._sha_tep

    def boc(full):
        dem["n"] += 1
        return goc(full)

    monkeypatch.setattr(bai_tuan, "_sha_tep", boc)
    bai_tuan.xoa_bo_nho_bam()
    yield dem
    bai_tuan.xoa_bo_nho_bam()


def _bai(root: Path, *tep: str) -> bai_tuan.BaiDang:
    for rel in tep:
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(b"video-" + rel.encode())
    return bai_tuan.BaiDang(
        ma_bai="B1",
        gio_dang=datetime(2026, 12, 17, 20, 0, tzinfo=bai_tuan.VN_TZ),
        loai="video",
        mau="xanh",
        vi_sao="",
        chu_thich="Chào cả nhà",
        tep=list(tep),
        co_ai=False,
        co_nguoi_ai=False,
        ma_phieu="",
    )


def test_bo_nho_bam_goi_hai_lan_khong_doc_lai(tmp_path, dem_bam):
    b = _bai(tmp_path, "media/a.mp4", "media/b.jpg")
    h1 = bai_tuan.content_hash_hien_thi(tmp_path, b)
    assert dem_bam["n"] == 2
    h2 = bai_tuan.content_hash_hien_thi(tmp_path, b)
    assert dem_bam["n"] == 2 and h1 == h2
    assert h1 == bai_tuan.content_hash(tmp_path, b)


def test_bo_nho_bam_doi_tep_thi_tinh_lai(tmp_path, dem_bam):
    b = _bai(tmp_path, "media/a.mp4")
    p = tmp_path / "media" / "a.mp4"
    h1 = bai_tuan.content_hash_hien_thi(tmp_path, b)
    p.write_bytes(b"video dai hon truoc")  # đổi cỡ
    h2 = bai_tuan.content_hash_hien_thi(tmp_path, b)
    assert dem_bam["n"] == 2 and h2 != h1 and h2 == bai_tuan.content_hash(tmp_path, b)
    st = p.stat()
    p.write_bytes(b"video dai hon trucc")  # cùng cỡ, đổi mtime
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns + 5_000_000_000))
    n = dem_bam["n"]
    h3 = bai_tuan.content_hash_hien_thi(tmp_path, b)
    assert dem_bam["n"] == n + 1 and h3 != h2


def test_bam_that_khong_dung_bo_nho(tmp_path, dem_bam):
    b = _bai(tmp_path, "media/a.mp4")
    bai_tuan.content_hash_hien_thi(tmp_path, b)
    n = dem_bam["n"]
    bai_tuan.content_hash(tmp_path, b)
    bai_tuan.content_hash(tmp_path, b)
    assert dem_bam["n"] == n + 2


def _doi_noi_dung_giu_mtime(p: Path, moi: bytes) -> None:
    st = p.stat()
    assert len(moi) == st.st_size
    p.write_bytes(moi)
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))


SO_PHIEN_CHROME = (
    "| Đăng bài | thư mục thương hiệu | `dang-bai` | local_dang | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |"
)


def test_chot_chrome_va_bai_khop_duyet_van_bam_that(tmp_path):
    """Bộ nhớ đệm bị lừa (đổi nội dung, giữ cỡ và mtime) vẫn không lọt được chốt Chrome."""
    from ai_office.dang_bai_cong_cu import bai_khop_duyet
    from ai_office.hooks.office_hook import handle_chrome_tool

    root = tmp_path / "all1"
    _so_phien(root, SO_PHIEN_CHROME)
    (root / ".memory").mkdir()
    lo = root / "campaigns" / "tuan-2026-12-14"
    lo.mkdir(parents=True)
    (lo / "a.jpg").write_bytes(b"AAAA")
    rel = "campaigns/tuan-2026-12-14/a.jpg"
    bai = {
        "ma_bai": "B1", "gio_dang": "2026-12-17T20:00:00+07:00", "loai": "anh-san-pham", "mau": "xanh",
        "vi_sao": "", "chu_thich": "Ảnh mới về", "tep": [rel], "co_ai": False, "co_nguoi_ai": False, "ma_phieu": "",
    }  # fmt: skip
    (lo / "lo-bai.json").write_text(json.dumps({"bai": [bai]}, ensure_ascii=False), encoding="utf-8")
    b = bai_tuan.load_week(root, datetime(2026, 12, 14).date())[0]
    h = bai_tuan.content_hash(root, b)
    c = sqlite3.connect(str(root / ".memory" / "office_brain.db"))
    so_duyet.ensure_so_duyet_schema(c)
    so_duyet.record(c, ma_bai="B1", ma_bam=h, hanh_dong="dong_y")
    c.close()
    t1000 = datetime(2026, 12, 14, 10, 0, tzinfo=bai_tuan.VN_TZ)
    muc = {"ma_bai": "B1", "ma_bam": h, "tep": [{"duong": rel, "sha256": hashlib.sha256(b"AAAA").hexdigest()}]}
    luot_hen_gio.ghi_luot(root, loai="hen-gio", bai=[muc], het_han=t1000 + timedelta(hours=2))

    def ghi() -> str:
        out = handle_chrome_tool(
            {"session_id": "s-dang", "tool_name": "mcp__claude-in-chrome__form_input", "tool_input": {}}, root, now=t1000
        )
        return out["hookSpecificOutput"]["permissionDecision"]

    assert ghi() == "allow"
    bai_tuan.xoa_bo_nho_bam()
    assert bai_tuan.content_hash_hien_thi(root, b) == h  # bộ nhớ đệm đã có bản cũ
    _doi_noi_dung_giu_mtime(lo / "a.jpg", b"BBBB")
    assert bai_tuan.content_hash_hien_thi(root, b) == h  # đường hiển thị thấy bản cũ (chỉ để vẽ)
    assert bai_tuan.content_hash(root, b) != h  # băm thật thấy bản mới
    assert ghi() == "deny"
    c = sqlite3.connect(str(root / ".memory" / "office_brain.db"))
    try:
        khop, _ = bai_khop_duyet(root, c, muc, t1000)
    finally:
        c.close()
    assert khop is None
    bai_tuan.xoa_bo_nho_bam()


def test_api_tuan_nay_dung_bo_nho_duyet_bai_bam_that(tmp_path, monkeypatch, dem_bam):
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: datetime(2026, 12, 15, 9, 0, tzinfo=bai_tuan.VN_TZ))
    ws = tmp_path / "ws"
    lo = ws / "campaigns" / "tuan-2026-12-14"
    lo.mkdir(parents=True)
    (lo / "v.mp4").write_bytes(b"video-1")
    bai = {
        "ma_bai": "T1214-02", "gio_dang": "2026-12-16T11:30:00+07:00", "loai": "video-meo", "mau": "xanh",
        "vi_sao": "", "chu_thich": "Mẹo nhỏ.", "tep": ["campaigns/tuan-2026-12-14/v.mp4"],
    }  # fmt: skip
    (lo / "lo-bai.json").write_text(json.dumps({"bai": [bai]}, ensure_ascii=False), encoding="utf-8")
    app = create_app(office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5")
    with TestClient(app) as tc:
        h = tc.get("/api/v5/chu/tuan-nay").json()["bai"][0]["ma_bam"]
        n = dem_bam["n"]
        for _ in range(3):
            assert tc.get("/api/v5/chu/tuan-nay").json()["bai"][0]["ma_bam"] == h
            assert tc.get("/api/v5/chu/cho-duyet").status_code == 200
            assert tc.get("/api/v5/chu/den").status_code == 200
        assert dem_bam["n"] == n  # không đọc lại video
        _doi_noi_dung_giu_mtime(lo / "v.mp4", b"video-2")
        assert tc.get("/api/v5/chu/tuan-nay").json()["bai"][0]["ma_bam"] == h  # hiển thị chưa biết
        r = tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": h})
        assert r.status_code == 409  # lời Đồng ý so với mã băm thật lúc ghi
        # 409 xoá bộ nhớ của bài: tải lại trang thấy bản mới, duyệt được.
        h2 = tc.get("/api/v5/chu/tuan-nay").json()["bai"][0]["ma_bam"]
        assert h2 != h
        r = tc.post("/api/v5/chu/bai/T1214-02", json={"hanh_dong": "dong_y", "ma_bam": h2})
        assert r.status_code == 200 and r.json()["trang_thai"] == "dong_y"
