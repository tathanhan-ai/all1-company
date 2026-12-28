"""Mỗi công ty một CEO (máy khách 27/12/2026: đoạn chat mở thêm trong thư mục công ty tự thành CEO thứ hai, chạy song song
cả đêm mà chủ không được báo). Đoạn mở thêm phải mang tên "CEO phụ", nói cho chủ biết CEO chính ở đâu, không làm việc của
công ty, và không tự ghi đè dòng CEO trong sổ phiên."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest

from ai_office import ceo_phu, desktop_watchdog, doi_ma_phien
from ai_office.desktop_bridge import (
    CHAT_CLOSED_STATE,
    parse_session_register,
    read_truc_ban_state,
    start_duty,
    touch_heartbeat,
)
from ai_office.hooks import office_hook, truc_ban_hook
from ai_office.memory_store import OfficeMemoryStore

DAU = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n|---|---|---|---|---|---|---|---|\n"
CEO = "| CEO | thư mục thương hiệu | `ceo` | local_chinh1 | S-CHINH | theo gói | 2026-12-22 | ĐANG DÙNG |\n"
SALE = "| Sale | thư mục thương hiệu | `sale-cskh` | local_sale11 | S-SALE | sonnet | 2026-12-22 | ĐANG DÙNG |\n"
TRONG = "| CEO | thư mục thương hiệu | `ceo` | chưa có dữ liệu | chưa có dữ liệu | theo gói | chưa có dữ liệu | chưa có dữ liệu |\n"


def _so(root: Path, *dong: str) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU + "".join(dong)
        + "\n## Đoạn chat đã lưu trữ\n\n| Đoạn chat | Vai | Địa chỉ nhắn | Lưu trữ ngày | Lý do |\n|---|---|---|---|---|\n",
        encoding="utf-8",
    )  # fmt: skip


@pytest.fixture()
def dia_chi(monkeypatch: pytest.MonkeyPatch) -> dict[str, str]:
    """Bảng mã phiên → địa chỉ mà app Claude Desktop đang giữ."""
    bang = {"S-CHINH": "local_chinh1", "S-SALE": "local_sale11", "S-HAI": "local_hai222"}
    monkeypatch.setattr(desktop_watchdog, "desktop_local_id_for", lambda sid, dirs=None: bang.get(sid))
    return bang


@pytest.fixture()
def cty(tmp_path: Path, dia_chi):
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    _so(tmp_path, CEO, SALE)
    start_duty(tmp_path, "S-CHINH")
    touch_heartbeat(store.db_path_str, session_id="S-CHINH", role="truc_ban", state="cho_lenh")
    try:
        yield store
    finally:
        store.close()


def _gui(store, ev: str, sid: str, **them) -> dict:
    root = Path(store.office_root)
    ra = office_hook.process_hook_event({"hook_event_name": ev, "session_id": sid, "cwd": str(root), **them}, root)
    if ev == "UserPromptSubmit":
        truc_ban_hook.handle_user_prompt_submit({"session_id": sid, **them}, root)
    return (ra or {}).get("hookSpecificOutput", {})


def _go(store, sid: str, chu: str, **them) -> dict:
    return _gui(store, "UserPromptSubmit", sid, prompt=chu, **them)


def _cu_ghi(store) -> list[tuple[str, str]]:
    return [(r["ma_phien"], r["local_id"]) for r in parse_session_register(Path(store.office_root))["rows"] if r["vai"] == "ceo"]


# --- Đúng sự cố ở máy khách ---------------------------------------------------------------------------


def test_doan_mo_them_thanh_ceo_phu_va_noi_ngay_cho_chu(cty) -> None:
    mo = _gui(cty, "SessionStart", "S-HAI", source="startup")
    assert "sessionTitle" not in mo and "Tên phiên: CEO" not in mo["additionalContext"]
    dau = _go(cty, "S-HAI", "Kiểm tra tin nhắn khách giúp chị")
    assert dau["sessionTitle"] == "CEO phụ"
    assert "[CEO](#local_chinh1)" in dau["additionalContext"] and "Không nhắn khách" in dau["additionalContext"]
    sau = _go(cty, "S-HAI", "Thế gửi giá cho khách đi")
    assert "vẫn là CEO phụ" in sau["additionalContext"] and "sessionTitle" not in sau
    assert len(sau["additionalContext"]) < len(dau["additionalContext"]) / 2


def test_ceo_chinh_va_nhan_su_khong_bi_dung_toi(cty) -> None:
    for sid in ("S-CHINH", "S-SALE"):
        ra = _go(cty, sid, "Hôm nay có gì")
        assert "CEO phụ" not in ra["additionalContext"] and "sessionTitle" not in ra
    assert _gui(cty, "SessionStart", "S-CHINH", source="resume")["sessionTitle"] == "CEO"
    assert ceo_phu.dang_mo(cty.conn, cty.office_root) == []


def test_mo_lai_doan_phu_van_mang_ten_ceo_phu(cty) -> None:
    _go(cty, "S-HAI", "Chào em")
    assert _gui(cty, "SessionStart", "S-HAI", source="resume")["sessionTitle"] == "CEO phụ"


def test_go_nhan_vai_ceo_o_doan_thu_hai_van_la_phu(cty) -> None:
    ra = _go(cty, "S-HAI", "/nhan-vai CEO")
    assert ra["sessionTitle"] == "CEO phụ" and "[CEO PHỤ]" in ra["additionalContext"]


def test_nhan_vai_khac_thi_khong_con_la_phu(cty) -> None:
    _go(cty, "S-HAI", "Chào em")
    ra = _go(cty, "S-HAI", "/nhan-vai Content")
    assert ra["sessionTitle"] == "Content"
    assert "CEO phụ" not in _go(cty, "S-HAI", "Viết bài đi")["additionalContext"]


# --- Chủ muốn chuyển hẳn CEO sang đoạn mới ------------------------------------------------------------


def test_truc_ban_o_doan_moi_thi_doan_moi_la_ceo_doan_cu_thanh_phu(cty, dia_chi) -> None:
    _go(cty, "S-HAI", "Chào em")
    ra = _go(cty, "S-HAI", "/truc-ban")
    assert ra["sessionTitle"] == "CEO" and "Đoạn CEO cũ còn đang mở ([CEO](#local_chinh1))" in ra["additionalContext"]
    assert read_truc_ban_state(cty.office_root)["session_id"] == "S-HAI"
    assert _dang_ky(cty, "local_hai222", "S-HAI")["so_phien"]["ok"] is True
    assert _cu_ghi(cty) == [("S-HAI", "local_hai222")]
    touch_heartbeat(cty.db_path_str, session_id="S-HAI", role="truc_ban", state="cho_lenh")
    assert "CEO phụ" not in _go(cty, "S-HAI", "Làm tiếp")["additionalContext"]
    cu = _go(cty, "S-CHINH", "Làm tiếp")
    assert cu["sessionTitle"] == "CEO phụ" and "[CEO](#local_hai222)" in cu["additionalContext"]


def test_truc_ban_khi_ceo_cu_da_luu_tru_thi_khong_noi_gi_them(cty) -> None:
    touch_heartbeat(cty.db_path_str, session_id="S-CHINH", role="truc_ban", state=CHAT_CLOSED_STATE)
    assert "Đoạn CEO cũ" not in _go(cty, "S-HAI", "/truc-ban")["additionalContext"]


# --- Không nhận nhầm -----------------------------------------------------------------------------------


def test_cong_ty_moi_chua_co_ceo_thi_doan_dau_tien_la_ceo(tmp_path, dia_chi) -> None:
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    try:
        _so(tmp_path, TRONG)
        assert _gui(store, "SessionStart", "S-HAI", source="startup")["sessionTitle"] == "CEO"
        assert "CEO phụ" not in _go(store, "S-HAI", "Chào em")["additionalContext"]
    finally:
        store.close()


def test_doan_ceo_mo_lai_voi_ma_moi_khong_bi_goi_la_phu(cty, dia_chi) -> None:
    dia_chi["S-MOI"] = "local_chinh1"  # cùng đoạn chat, app cấp mã phiên mới, nhịp tim mã cũ còn mới
    assert _gui(cty, "SessionStart", "S-MOI", source="startup")["sessionTitle"] == "CEO"
    assert "CEO phụ" not in _go(cty, "S-MOI", "Tiếp tục")["additionalContext"]


def test_chua_tra_duoc_dia_chi_thi_luot_sau_tu_sua(cty, dia_chi) -> None:
    assert "[CEO PHỤ]" in _go(cty, "S-MOI", "Tiếp tục")["additionalContext"]
    dia_chi["S-MOI"] = "local_chinh1"
    ra = _go(cty, "S-MOI", "Tiếp tục")
    assert ra["sessionTitle"] == "CEO" and "chính là CEO của công ty" in ra["additionalContext"]


def test_chua_tra_duoc_dia_chi_ma_ceo_chinh_da_dong_thi_khong_ket_luan(cty, dia_chi) -> None:
    dia_chi.pop("S-HAI")
    touch_heartbeat(cty.db_path_str, session_id="S-CHINH", role="truc_ban", state=CHAT_CLOSED_STATE)
    assert "CEO phụ" not in _go(cty, "S-HAI", "Chào em")["additionalContext"]


def test_dau_ban_ghi_con_ten_ceo_ma_chua_biet_dia_chi_thi_khong_ket_luan(cty, dia_chi, tmp_path) -> None:
    dia_chi.pop("S-HAI")
    tep = tmp_path / "S-HAI.jsonl"
    tep.write_text(json.dumps({"type": "custom-title", "customTitle": "CEO"}) + "\n", encoding="utf-8")
    assert "CEO phụ" not in _go(cty, "S-HAI", "Chào em", transcript_path=str(tep))["additionalContext"]


@pytest.mark.parametrize(
    "loi",
    ['<scheduled-task name="hoc-moi-toi" file="x">\nĐọc hộp thư 24 giờ qua', "Task (from the session CEO):\nĐếm tệp trong dau-vao"],
)
def test_viec_khong_do_chu_mo_thi_khong_bao_hai_ceo(cty, loi) -> None:
    ra = _go(cty, "S-HAI", loi)
    assert "việc hẹn giờ" in ra["additionalContext"] and "sessionTitle" not in ra
    touch_heartbeat(cty.db_path_str, session_id="S-HAI", role="phien", state="ranh")
    assert ceo_phu.dang_mo(cty.conn, cty.office_root) == []


# --- Chốt -----------------------------------------------------------------------------------------------


@pytest.mark.parametrize(
    ("cong_cu", "tham_so"),
    [
        ("mcp__ai-office-memory__phieu_cua_toi", {"ma_phien": "S-HAI"}),
        ("mcp__ai-office-memory__ghi_lenh_chu", {"ma_phien": "S-HAI"}),
        ("mcp__abc__crm_inbox_reply", {"text": "Dạ em báo giá"}),
        ("SendMessage", {"to": "local_sale11", "message": "x"}),
        ("mcp__ccd_session__start_session", {"title": "Content", "prompt": "/nhan-vai Content"}),
    ],
)
def test_ceo_phu_bi_chan_va_duoc_chi_dung_cho(cty, cong_cu, tham_so) -> None:
    _go(cty, "S-HAI", "Kiểm tra tin nhắn khách giúp chị")
    ra = _gui(cty, "PreToolUse", "S-HAI", tool_name=cong_cu, tool_input=tham_so)
    assert ra["permissionDecision"] == "deny" and ra["permissionDecisionReason"] == ceo_phu.CAU_TU_CHOI


def test_ceo_phu_chuyen_duoc_viec_do_sang_ceo_chinh(cty) -> None:
    _go(cty, "S-HAI", "Kiểm tra tin nhắn khách giúp chị")
    ra = _gui(cty, "PreToolUse", "S-HAI", tool_name="SendMessage", tool_input={"to": "local_chinh1", "message": "x"})
    assert ra["permissionDecision"] == "allow"


def _dang_ky(store, local_id: str, ma_phien: str) -> dict:
    from ai_office.mcp_server import dispatch_tool

    return dispatch_tool(store, "dang_ky_phien", {"local_id": local_id, "vai": "ceo", "tieu_de": "CEO", "ma_phien": ma_phien})


def test_ceo_phu_khong_tu_ghi_de_dong_ceo(cty) -> None:
    for ma in ("S-HAI", ""):
        ra = _dang_ky(cty, "local_hai222", ma)
        assert ra["ok"] is False and ra["error"] == ceo_phu.CAU_TU_CHOI
    assert _cu_ghi(cty) == [("S-CHINH", "local_chinh1")]
    assert _dang_ky(cty, "local_chinh1", "S-CHINH")["so_phien"]["ok"] is True


def test_ceo_cu_da_dong_thi_dang_ky_doan_moi_nhu_truoc(cty) -> None:
    touch_heartbeat(cty.db_path_str, session_id="S-CHINH", role="truc_ban", state=CHAT_CLOSED_STATE)
    assert _dang_ky(cty, "local_hai222", "S-HAI")["so_phien"]["ok"] is True


def test_doan_khac_ten_ceo_khong_lay_dong_ceo_khi_doan_chinh_dong(cty, tmp_path) -> None:
    """Trước đây con thứ hai cũng tên CEO nên CEO chính đóng 10 phút là nó chiếm dòng, còn địa chỉ nhắn vẫn của đoạn cũ."""
    touch_heartbeat(cty.db_path_str, session_id="S-CHINH", role="truc_ban", state=CHAT_CLOSED_STATE)
    tep = tmp_path / "S-HAI.jsonl"
    tep.write_text(
        json.dumps({"type": "agent-setting", "agentSetting": "ceo"}) + "\n"
        + json.dumps({"type": "custom-title", "customTitle": "CEO"}) + "\n",
        encoding="utf-8",
    )  # fmt: skip
    assert doi_ma_phien.cap_nhat_khi_mo_lai(tmp_path, "S-HAI", str(tep))["doi"] is False
    assert _cu_ghi(cty) == [("S-CHINH", "local_chinh1")]


# --- Báo chủ trên web và Telegram -----------------------------------------------------------------------


def test_the_bao_hai_ceo_dan_ve_ceo_chinh_roi_tu_mat(cty) -> None:
    from ai_office.viec_cho_chu import _o_may

    _go(cty, "S-HAI", "Kiểm tra tin nhắn khách giúp chị")
    [the] = ceo_phu.dang_mo(cty.conn, cty.office_root)
    assert the["local_id"] == "local_chinh1" and the["loai_ten"] == "Có hai đoạn chat CEO"
    [viec] = _o_may(cty.conn, Path(cty.office_root))
    assert viec["loai"] == "o_may" and "Có hai đoạn chat CEO" in viec["tieu_de"]
    _go(cty, "S-HAI", "Nhắn tiếp")
    assert _o_may(cty.conn, Path(cty.office_root))[0]["khoa"] == viec["khoa"], "nhắn tiếp không được báo Telegram lần nữa"
    sau = dt.datetime.now(dt.timezone.utc) + dt.timedelta(hours=3)
    assert ceo_phu.dang_mo(cty.conn, cty.office_root, now=sau) == []


def test_api_web_tra_the_kem_duong_mo_ceo_chinh(cty) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    _go(cty, "S-HAI", "Kiểm tra tin nhắn khách giúp chị")
    with TestClient(create_app(office_root=Path(cty.office_root), enable_neural=False, seed_if_empty=False)) as c:
        cho = c.get("/api/v5/cho-chu").json()["cho"]
    assert [i["loai"] for i in cho] == ["ceo_phu"] and cho[0]["link"].endswith("/local_chinh1")


def test_nhat_ky_ghi_mot_dong_moi_doan_phu(cty) -> None:
    for chu in ("Một", "Hai", "Ba"):
        _go(cty, "S-HAI", chu)
    dong = [json.loads(x) for x in (Path(cty.office_root) / "ops" / "phien-tu-dong.jsonl").read_text(encoding="utf-8").splitlines()]
    assert [(d["session_id"], d["ceo_chinh"]) for d in dong if d["event"] == "ceo_phu"] == [("S-HAI", "S-CHINH")]


def test_tra_dia_chi_chi_phan_tich_dung_tep(tmp_path, monkeypatch) -> None:
    """Mỗi tệp của app nặng cả MB; đọc hết JSON của mọi đoạn chat mất hơn một giây trên máy đang bận."""
    d = tmp_path / "a" / "b"
    d.mkdir(parents=True)
    for i in range(5):
        (d / f"local_x{i}.json").write_text(json.dumps({"sessionId": f"local_x{i}", "cliSessionId": f"S-{i}"}), encoding="utf-8")
    dem = []
    that = json.loads
    monkeypatch.setattr(desktop_watchdog.json, "loads", lambda s, *a, **k: dem.append(1) or that(s, *a, **k))
    assert desktop_watchdog.desktop_local_id_for("S-3", [tmp_path]) == "local_x3" and len(dem) == 1
