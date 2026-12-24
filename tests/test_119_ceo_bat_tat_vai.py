"""CEO tự bật, tắt vai module bằng `bat_tat_vai`; mọi giới hạn nằm trong mã, API bật tắt vai chỉ nhận chủ."""
from __future__ import annotations

import copy
import datetime as dt
import json
import re
from pathlib import Path

import pytest

from ai_office import doi_hinh as dh
from ai_office.hooks import office_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

REPO_ROOT = Path(__file__).resolve().parents[1]
SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
LUC = dt.datetime(2026, 12, 22, 3, 0, tzinfo=dt.timezone.utc)  # 10:00 giờ Việt Nam
LY_DO = "Có 3 phiếu đối soát doanh thu đang chờ."
DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"


@pytest.fixture(autouse=True)
def _khong_day_http(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")


def _so_phien(root: Path) -> None:
    p = root / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    dong = [
        "| CEO |  | ceo | local_ceo | S1 | opus | 2026-12-15 | ĐANG DÙNG |",
        "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-15 | ĐANG DÙNG |",
        "| Số liệu | Phòng Quảng cáo và Số liệu | so-lieu | local_sl | S3 | opus | 2026-12-15 | CHỜ GỌI |",
    ]
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU_SO + "\n|---|---|---|---|---|---|---|---|\n"
        + "\n".join(dong) + "\n\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "company.json").write_text(json.dumps({"roster_preset": "modular_v5"}), encoding="utf-8")
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    _so_phien(tmp_path)
    try:
        yield eng
    finally:
        store.close()


def _goi(ops, vai: str, bat: object = True, *, phien: str = "S1", ly_do: str = LY_DO, now: dt.datetime = LUC):
    return dh.bat_tat_vai(ops, {"ma_phien": phien, "vai": vai, "bat": bat, "ly_do": ly_do}, now=now)


def _dang_bat(ops, vai: str) -> bool:
    return any(r["slug"] == vai for r in ops.get_roster(active_only=True))


def test_ceo_bat_roi_tat_mot_vai(ops) -> None:
    kq = _goi(ops, "so-lieu")
    assert kq["ok"] and kq["da_doi"] and kq["da_bao_chu"] and kq["con_lai_hom_nay"] == 2
    assert _dang_bat(ops, "so-lieu")
    assert "/nhan-vai Số liệu" in kq["buoc_tiep"] and "local_sl" in kq["buoc_tiep"]
    assert ops.conn.execute("SELECT da_goi FROM office_roster WHERE slug = 'so-lieu'").fetchone()[0] == 1

    tat = _goi(ops, "so-lieu", False, ly_do="Đã đối soát xong, tuần này không còn việc")
    assert tat["ok"] and not _dang_bat(ops, "so-lieu") and "buoc_tiep" not in tat

    # Chủ thấy từng lần đổi trên web, kèm lý do, không có hai dấu chấm liền nhau.
    tin = [str(r[0]) for r in ops.conn.execute("SELECT content FROM desktop_replies ORDER BY id")]
    assert len(tin) == 2 and "Em vừa bật vai" in tin[0] and "Em vừa tắt vai" in tin[1]
    assert LY_DO in tin[0] and ".." not in tin[0]


def test_da_dung_trang_thai_thi_khong_ghi_gi(ops) -> None:
    ops.enable_role("so-lieu")
    kq = _goi(ops, "so-lieu")
    assert kq["ok"] and kq["da_doi"] is False and kq["buoc_tiep"]
    assert dh._nhat_ky(ops.conn, "so-lieu") == []


def test_chi_phien_ceo(ops) -> None:
    for phien in ("S2", "S9", ""):
        assert _goi(ops, "so-lieu", phien=phien) == {"ok": False, "loi": dh.CAU_CHI_CEO}
    assert not _dang_bat(ops, "so-lieu")


@pytest.mark.parametrize("vai", sorted(dh.VAI_CHU_QUYET))
def test_vai_quang_cao_chi_chu(ops, vai: str) -> None:
    kq = _goi(ops, vai)
    assert not kq["ok"] and "chỉ chủ" in kq["loi"] and not _dang_bat(ops, vai)
    ops.enable_role(vai)
    assert not _goi(ops, vai, False)["ok"] and _dang_bat(ops, vai)


@pytest.mark.parametrize("vai", sorted(dh.VAI_CHU_MO_TRUOC))
def test_vai_nhan_khach_va_chay_lenh_chu_bat_lan_dau(ops, vai: str) -> None:
    kq = _goi(ops, vai)
    assert not kq["ok"] and "lần đầu" in kq["loi"] and not _dang_bat(ops, vai)

    ops.enable_role(vai)
    dh.ghi_doi_hinh(ops.conn, vai, True, boi=dh.BOI_CHU, now=LUC - dt.timedelta(days=30))
    assert _goi(ops, vai, False)["ok"]
    assert _goi(ops, vai)["ok"] and _dang_bat(ops, vai)


def test_vai_loi_vai_la_va_tham_so_sai(ops) -> None:
    assert "vai lõi" in _goi(ops, "content", False)["loi"] and _dang_bat(ops, "content")
    assert "Không có vai" in _goi(ops, "ke-toan-truong")["loi"]
    assert "Không có vai" in _goi(ops, "")["loi"]
    assert "true" in _goi(ops, "so-lieu", "false")["loi"]  # chuỗi "false" không được hiểu thành bật
    assert "ly_do" in _goi(ops, "so-lieu", ly_do="cần")["loi"]
    assert not _dang_bat(ops, "so-lieu")


def test_lua_chon_cua_chu_thang(ops) -> None:
    # Chủ đã tắt: CEO không bật lại, kể cả lâu sau đó.
    dh.ghi_doi_hinh(ops.conn, "seeding", False, boi=dh.BOI_CHU, now=LUC - dt.timedelta(days=90))
    assert "Chủ đã tắt" in _goi(ops, "seeding")["loi"] and not _dang_bat(ops, "seeding")
    # Chủ bật lại thì CEO tắt được sau 7 ngày, không sớm hơn.
    ops.enable_role("seeding")
    dh.ghi_doi_hinh(ops.conn, "seeding", True, boi=dh.BOI_CHU, now=LUC)
    assert "Chủ vừa bật" in _goi(ops, "seeding", False, now=LUC + dt.timedelta(days=6))["loi"]
    assert _goi(ops, "seeding", False, now=LUC + dt.timedelta(days=7))["ok"]
    # CEO tự tắt thì CEO tự bật lại được.
    assert _goi(ops, "seeding", now=LUC + dt.timedelta(days=8))["ok"]


def test_con_phieu_mo_thi_khong_tat(ops) -> None:
    ops.enable_role("so-lieu")
    ma = ops.create_delegated_task(title="Đối soát tuần", assignee_slug="so-lieu", delegated_by="ceo")["task_code"]
    kq = _goi(ops, "so-lieu", False)
    assert not kq["ok"] and ma in kq["loi"] and _dang_bat(ops, "so-lieu")
    ops.conn.execute("UPDATE office_tasks SET status = 'done' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    assert _goi(ops, "so-lieu", False)["ok"]


def test_tran_moi_ngay_theo_gio_viet_nam(ops) -> None:
    for vai in ("so-lieu", "seeding", "tech"):
        assert _goi(ops, vai)["ok"], vai
    assert "hết lượt" in _goi(ops, "web-seo")["loi"] and not _dang_bat(ops, "web-seo")
    # 23:59 giờ Việt Nam vẫn là hôm nay; 00:00 là ngày mới.
    assert not _goi(ops, "web-seo", now=dt.datetime(2026, 12, 22, 16, 59, tzinfo=dt.timezone.utc))["ok"]
    assert _goi(ops, "web-seo", now=dt.datetime(2026, 12, 22, 17, 0, tzinfo=dt.timezone.utc))["ok"]


def test_tran_so_vai_bat(ops) -> None:
    for r in ops.get_roster(active_only=False):
        if len(ops.get_roster(active_only=True)) < dh.TRAN_VAI_BAT and r["slug"] != "so-lieu":
            ops.enable_role(r["slug"])
    assert len(ops.get_roster(active_only=True)) == dh.TRAN_VAI_BAT
    assert "chạm trần" in _goi(ops, "so-lieu")["loi"] and not _dang_bat(ops, "so-lieu")


def test_nhan_chu_loi_thi_vai_van_doi(ops, monkeypatch: pytest.MonkeyPatch) -> None:
    import ai_office.desktop_bridge as db

    def hong(*a, **k):
        raise ValueError("giả lập")

    monkeypatch.setattr(db, "post_reply", hong)
    kq = _goi(ops, "so-lieu")
    assert kq["ok"] and kq["da_bao_chu"] is False and _dang_bat(ops, "so-lieu")


def test_mcp_lo_cong_cu(ops) -> None:
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool

    muc = [t for t in MCP_TOOLS_V3 if t["name"] == "bat_tat_vai"]
    assert len(muc) == 1 and muc[0]["inputSchema"]["required"] == ["ma_phien", "vai", "bat", "ly_do"]
    kq = dispatch_tool(ops.store, "bat_tat_vai", {"ma_phien": "S1", "vai": "tech", "bat": True, "ly_do": LY_DO})
    assert kq["ok"] and _dang_bat(ops, "tech")


def _hook(root: Path, sid: str, ma_phien: str) -> str:
    ra = office_hook.process_hook_event(
        {
            "hook_event_name": "PreToolUse",
            "tool_name": "mcp__ai-office-memory__bat_tat_vai",
            "session_id": sid,
            "tool_input": {"ma_phien": ma_phien, "vai": "so-lieu", "bat": True, "ly_do": LY_DO},
            "cwd": str(root),
        },
        root,
    )
    return ra["hookSpecificOutput"]["permissionDecision"]


def test_hook_chi_cho_dung_phien_ceo(ops, tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert _hook(tmp_path, "S1", "S1") == "allow"
    assert _hook(tmp_path, "S2", "S1") == "deny"  # vai khác mượn mã phiên của CEO
    assert _hook(tmp_path, "S2", "S2") == "deny"
    assert _hook(tmp_path, "S9", "S9") == "deny"
    assert _hook(tmp_path, "S1", "") == "deny"

    import ai_office.hang_viec as hv

    def hong(*a, **k):
        raise RuntimeError("giả lập")

    monkeypatch.setattr(hv, "vai_cua_phien", hong)
    assert _hook(tmp_path, "S1", "S1") == "deny"  # lỗi bất kỳ: chốt đóng


def test_cong_ty_cu_duoc_them_quyen_va_chot(tmp_path: Path) -> None:
    from ai_office.workspace_manager import CHI_CEO_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    ten = "mcp__ai-office-memory__bat_tat_vai"
    assert re.fullmatch(CHI_CEO_MATCHER, ten)
    ws = tmp_path / "ws"
    (ws / ".claude").mkdir(parents=True)
    moi = _build_claude_settings(REPO_ROOT, ws)
    assert ten in moi["permissions"]["allow"]
    cu = copy.deepcopy(moi)
    cu["permissions"]["allow"].remove(ten)
    cu["hooks"]["PreToolUse"] = [g for g in cu["hooks"]["PreToolUse"] if g.get("matcher") != CHI_CEO_MATCHER]
    tep = ws / ".claude" / "settings.json"
    tep.write_text(json.dumps(cu, ensure_ascii=False), encoding="utf-8")
    assert ensure_truc_ban_settings(ws, REPO_ROOT) is True
    sau = json.loads(tep.read_text(encoding="utf-8"))
    assert ten in sau["permissions"]["allow"]
    assert [g.get("matcher") for g in sau["hooks"]["PreToolUse"]].count(CHI_CEO_MATCHER) == 1


def test_nang_cap_thay_han_nhom_hook_ceo_ban_cu(tmp_path: Path) -> None:
    from ai_office.workspace_manager import CHI_CEO_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    ws = tmp_path / "ws"
    (ws / ".claude").mkdir(parents=True)
    ban_cu = "mcp__ai-office-memory__(bat_tat_vai|ghi_lenh_chu|lam_theo_lenh|mo_lai_chrome)"
    cu = _build_claude_settings(REPO_ROOT, ws)
    nhom = next(g for g in cu["hooks"]["PreToolUse"] if g.get("matcher") == CHI_CEO_MATCHER)
    nhom["matcher"] = ban_cu
    rieng = {"matcher": "mcp__ai-office-memory__(bat_tat_vai|lam_theo_lenh)", "hooks": [{"type": "command", "command": "cua-chu.cmd"}]}
    cu["hooks"]["PreToolUse"].append(rieng)
    tep = ws / ".claude" / "settings.json"
    tep.write_text(json.dumps(cu, ensure_ascii=False), encoding="utf-8")
    assert ensure_truc_ban_settings(ws, REPO_ROOT) is True
    sau = json.loads(tep.read_text(encoding="utf-8"))["hooks"]["PreToolUse"]
    khop = [g.get("matcher") for g in sau]
    assert ban_cu not in khop and khop.count(CHI_CEO_MATCHER) == 1
    assert rieng in sau  # hook chủ tự thêm thì giữ
    assert ensure_truc_ban_settings(ws, REPO_ROOT) is False


def test_api_bat_tat_vai_chi_nhan_chu(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(
        office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET
    )
    with TestClient(app) as tc:
        eng = tc.app.state.ops
        for duong in ("enable", "disable"):
            assert tc.post(f"/api/v4/roster/{duong}", json={"slug": "so-lieu"}).status_code == 403
        assert not _dang_bat(eng, "so-lieu")
        assert tc.post("/api/v4/roster/enable", json={"slug": "so-lieu"}, headers=HDR).status_code == 200
        assert _dang_bat(eng, "so-lieu")
        assert tc.post("/api/v4/roster/disable", json={"slug": "so-lieu"}, headers=HDR).status_code == 200
        assert [(d[0], d[1]) for d in dh._nhat_ky(eng.conn, "so-lieu")] == [(False, "chu"), (True, "chu")]


def test_luat_va_skill_noi_dung_gioi_han() -> None:
    tpl = REPO_ROOT / "templates"
    ceo = (tpl / "agents" / "ceo.md").read_text(encoding="utf-8")
    skill = (tpl / "skills" / "de-xuat-doi-hinh" / "SKILL.md").read_text(encoding="utf-8")
    luat = (tpl / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    for van_ban in (ceo, skill, luat):
        assert "`bat_tat_vai`" in van_ban
        assert all(f"`{v}`" in van_ban for v in dh.VAI_CHU_MO_TRUOC)
    assert "Không tự bật, tự tắt vai" not in skill
    assert f"tối đa {dh.TRAN_VAI_BAT} vai bật cùng lúc và {dh.TRAN_DOI_MOI_NGAY} lần đổi mỗi ngày" in skill
    assert f"{dh.GIU_VAI_CHU_BAT.days} ngày sau CEO mới được tắt" in skill
