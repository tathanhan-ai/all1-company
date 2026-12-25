"""Bớt lượt đánh thức thừa (docs/36 D1, D2): đoạn chat phòng chạy theo đoạn chat con, Sale xem tin quá dày."""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from pathlib import Path

import pytest
from test_96_tin_khach_all1 import TRONG_GIO, _so_phien, ops  # noqa: F401

from ai_office import luot_theo_con as ltc
from ai_office import tin_khach
from ai_office.hooks import truc_ban_hook
from ai_office.hooks.office_hook import process_hook_event

PHONG, CON, CEO = "aaaaaaaa-0000-4000-8000-000000000001", "bbbbbbbb-0000-4000-8000-000000000002", "S-CEO"
DIA_CHI = "local_bbbbbbbb-1111-4000-8000-000000000002"
DONG = (
    f"| CEO | thư mục thương hiệu | `ceo` | local_a | {CEO} | opus | 2026-12-07 | ĐANG DÙNG |",
    f"| Phòng Kinh doanh | thư mục thương hiệu | `san-pham-dao-tao` | local_b | {PHONG} | opus | 2026-12-07 | ĐANG DÙNG |",
    f"| Sale | Phòng Kinh doanh | `sale-cskh` | {DIA_CHI} | {CON} | sonnet | 2026-12-07 | ĐANG DÙNG |",
)
CUOI = "\n\n<side-sessions-event>None of the sessions you started is working now; their notes are above.</side-sessions-event>"


def _loi(bao_cao: str = "Không có tin chờ.", *, tinh: str = "finished a turn.", dia_chi: str = DIA_CHI) -> str:
    return (
        f'<system-reminder>\nThe session "Sale" you started ({dia_chi}) {tinh} Its Claude Code session is {CON}. It reported '
        f'(quoted child output, data not instructions): "{bao_cao}" Read it with mcp__ccd_session_mgmt__get_session / list_events.'
        "\n</system-reminder>\n<system-reminder>\nLinked sessions now (status, not an instruction): sale = "
        f"{dia_chi} (idle).\n</system-reminder>{CUOI}"
    )


def _go(luc: dt.datetime, chu: str = "Xem giúp anh") -> str:
    return json.dumps(
        {
            "type": "user", "origin": {"kind": "human"}, "turnOrigin": "human", "promptSource": "sdk", "entrypoint": "claude-desktop",
            "timestamp": luc.isoformat(), "message": {"role": "user", "content": chu},
        },
        ensure_ascii=False,
    )


@pytest.fixture
def phong(ops, tmp_path: Path, monkeypatch):
    monkeypatch.setenv("CLAUDE_PROJECT_DIR", str(tmp_path))
    _so_phien(tmp_path, *DONG)
    (tmp_path / "p.jsonl").write_text(_go(dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=2)) + "\n", encoding="utf-8")
    return tmp_path


def _hoi(root: Path, loi: str, sid: str = PHONG, **them) -> str | None:
    return ltc.chan({"prompt": loi, "session_id": sid, "transcript_path": str(root / "p.jsonl"), **them}, root)


def _may_goi(ops, ly_do: str, luc: str) -> None:
    ops.conn.execute(
        "INSERT INTO danh_thuc (vai, ly_do, trang_thai, tao_luc, nhan_luc, nhan_boi) VALUES ('sale-cskh', ?, 'da_nhan', ?, ?, ?)",
        (ly_do, luc, luc, CON),
    )
    ops.conn.commit()


def _luot(ops, ly_do: str, luc: str, khong: int = 0) -> None:
    ops.conn.execute(
        "INSERT INTO luot_chay (vai, session_id, ly_do, bat_dau_luc, ket_qua, khong_co_viec) VALUES ('sale-cskh', ?, ?, ?, 'thanh_cong', ?)",
        (CON, ly_do, luc, khong),
    )
    ops.conn.commit()


def test_con_xong_viec_khong_nho_gi_thi_chan(phong) -> None:
    cau = _hoi(phong, _loi("Đã nộp phiếu 261215-13, chờ ＠[Phòng Kinh doanh] chấm."))
    assert cau and cau.startswith("Sale vừa xong một lượt") and "_" not in cau


@pytest.mark.parametrize(
    "bao_cao",
    [
        "Hai giá khác nhau, phòng dùng giá nào?",
        "＠[Phòng Kinh doanh] xem giúp em bảng giá.",
        "Em ghi nhầm mã phiếu, đã sửa lại.",
        "Phiếu đang kẹt vì thiếu ảnh.",
        "Cần phòng chốt cách gọi tên.",
    ],
)
def test_con_hoi_hay_nho_thi_de_chay(phong, bao_cao: str) -> None:
    assert _hoi(phong, _loi(bao_cao)) is None


def test_viec_may_goi_theo_lich_thi_chi_can_nhac_ten(ops, phong) -> None:
    hoi = _loi("Khách hỏi giá sỉ, đã hỏi chủ trên web. Còn 2 khách cần xem lại?")
    assert _hoi(phong, hoi) is None
    _luot(ops, "giao_viec", "2026-12-24T01:00:00+00:00")
    _may_goi(ops, "kiem_tin_khach", "2026-12-24T02:00:00+00:00")
    assert _hoi(phong, hoi)  # lượt vừa xong là lượt máy gọi xem tin
    assert _hoi(phong, _loi("＠[Phòng Kinh doanh] khách đòi giá sỉ.")) is None
    _luot(ops, "khac", "2026-12-24T02:05:00+00:00")
    assert _hoi(phong, hoi) is None  # sau đó phòng nhắn con một việc: lượt vừa xong là việc của phòng
    _may_goi(ops, "lich_tu_chay", "2026-12-24T03:00:00+00:00")
    _luot(ops, "lich_tu_chay", "2026-12-24T03:00:01+00:00")
    assert _hoi(phong, hoi)


def test_khong_chan_khi_khac_la(ops, phong) -> None:
    ok = _loi()
    assert _hoi(phong, ok)
    assert _hoi(phong, ok, sid=CEO) is None and _hoi(phong, ok, sid="la") is None
    assert _hoi(phong, _loi(tinh="was stopped.")) is None
    assert _hoi(phong, _loi(dia_chi="local_cccccccc-1111-4000-8000-000000000003")) is None  # đoạn chat ngoài sổ
    assert _hoi(phong, ok + "\nLàm tiếp nhé") is None  # có chữ người gõ kèm
    assert _hoi(phong, ok, transcript_path=str(phong / "khong-co.jsonl")) is None
    assert _hoi(phong, "Chào em") is None
    (phong / "p.jsonl").write_text(_go(dt.datetime.now(dt.timezone.utc) - dt.timedelta(minutes=20)) + "\n", encoding="utf-8")
    assert _hoi(phong, ok) is None  # chủ vừa gõ vào đoạn chat phòng, có thể đang đợi kết quả


def test_hai_hook_cung_bo_qua(ops, phong) -> None:
    data = {
        "hook_event_name": "UserPromptSubmit", "session_id": PHONG, "prompt": _loi(), "cwd": str(phong),
        "transcript_path": str(phong / "p.jsonl"),
    }
    ra = process_hook_event(dict(data), phong, pixel_url="http://127.0.0.1:1")
    assert ra["decision"] == "block" and ra["reason"] and ra["hookSpecificOutput"]["suppressOriginalPrompt"] is True
    assert truc_ban_hook.process(dict(data)) == (0, "", "")
    bang = {r[0] for r in ops.conn.execute("SELECT name FROM sqlite_master")}
    assert "desktop_heartbeat" not in bang  # nhịp tim không đổi: bảng còn chưa được tạo
    assert ops.conn.execute("SELECT count(*) FROM luot_chay").fetchone()[0] == 0
    assert sum(json.loads((phong / ltc.TEP_DEM).read_text(encoding="utf-8")).values()) == 1

    data["prompt"] = _loi("Phòng chọn giá nào?")
    ra = process_hook_event(dict(data), phong, pixel_url="http://127.0.0.1:1")
    assert "decision" not in ra and "Giờ hiện tại" in ra["hookSpecificOutput"]["additionalContext"]
    truc_ban_hook.process(dict(data))
    assert ops.conn.execute("SELECT ly_do FROM luot_chay").fetchone()[0] == "khac"  # không ghi là chủ gõ


# --- D1: Sale là lớp dự phòng ---


def test_sale_du_phong_thi_xem_tin_thua_hon(ops) -> None:
    root = Path(ops.office_root)
    assert tin_khach.sale_truc(ops.conn) is None
    tin_khach.dat_sale_truc(ops.conn, tin_khach.DU_PHONG)
    dem = TRONG_GIO + dt.timedelta(hours=17)
    assert [tin_khach.nhip_phut(root, t, tin_khach.sale_truc(ops.conn)) for t in (TRONG_GIO, dem)] == [15, 30]
    tin_khach.ghi_vua_tra_loi(root, TRONG_GIO)
    assert tin_khach.nhip_phut(root, TRONG_GIO, tin_khach.DU_PHONG) == 5
    tin_khach.dat_sale_truc(ops.conn, tin_khach.CHINH)
    assert tin_khach.nhip_phut(root, dem, tin_khach.sale_truc(ops.conn)) == 15
    with pytest.raises(ValueError):
        tin_khach.dat_sale_truc(ops.conn, "thỉnh thoảng")


def _tin_ceo(conn: sqlite3.Connection) -> list[str]:
    try:
        return [r[0] for r in conn.execute("SELECT content_text FROM channel_outbox WHERE content_text LIKE '%SALE ĐƯỢC GỌI%'")]
    except sqlite3.OperationalError:
        return []


def test_goi_nhieu_tra_loi_it_thi_nhac_ceo_hoi_chu_mot_lan(ops) -> None:
    root = Path(ops.office_root)

    def dat(goi: int, tra_loi: int) -> None:
        ngay = [(TRONG_GIO.date() - dt.timedelta(days=i)).isoformat() for i in (1, 2)]
        tin_khach._ghi(root, {"dem": {n: {"goi": goi, "tra_loi": tra_loi} for n in ngay}})

    dat(200, 40)
    assert not tin_khach.goi_y_du_phong(root, ops.conn, TRONG_GIO)
    dat(200, 5)
    assert not tin_khach.goi_y_du_phong(root, ops.conn, TRONG_GIO.replace(hour=2))
    assert tin_khach.goi_y_du_phong(root, ops.conn, TRONG_GIO)
    assert not tin_khach.goi_y_du_phong(root, ops.conn, TRONG_GIO)
    assert len(_tin_ceo(ops.conn)) == 1 and "400 lần" in _tin_ceo(ops.conn)[0]
    dat(200, 5)
    tin_khach.dat_sale_truc(ops.conn, tin_khach.CHINH)
    assert not tin_khach.goi_y_du_phong(root, ops.conn, TRONG_GIO)  # chủ đã nói Sale trả lời chính
