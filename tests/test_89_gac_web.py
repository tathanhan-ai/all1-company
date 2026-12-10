"""Người gác web văn phòng (`gac_web`): :8080 và :3100 chết giữa chừng thì bật lại qua tác vụ AI-Office-Startup.

Sự cố 10/12/2026: dịch vụ bật từ trong Claude Desktop nằm trong vùng chứa của app, app khởi động lại thì chết theo,
và không có gì bật lại. Bước gác chạy trong `desktop-watch` (mỗi 2 phút); mọi lần bật đi qua Task Scheduler (VPS-07).
Bộ test không bao giờ gọi tác vụ Windows thật: kiểm, bật và báo đều là hàm giả (trừ một lần hỏi tên tác vụ không có).
"""
from __future__ import annotations

import json
import socket
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from ai_office import desktop_watchdog as wd
from ai_office import gac_web, thong_bao
from ai_office.memory_store import OfficeMemoryStore

TEN = gac_web.TAC_VU_KHOI_DONG
_BAT_TAC_VU_THAT = gac_web.bat_tac_vu
MUOI_PHUT, BA_MUOI_PHUT, SAU_MUOI_PHUT = gac_web.CACH_BAT_GIAY


@pytest.fixture(autouse=True)
def _bat_buoc_gac(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(gac_web.BIEN_TAT, raising=False)
    # Lưới an toàn: một test quên truyền hàm giả cũng không chạm tác vụ thật hay Telegram.
    monkeypatch.setattr(gac_web, "bat_tac_vu", lambda ten=TEN: pytest.fail("gọi tác vụ thật"))
    monkeypatch.setattr(thong_bao, "gui_chu", lambda *a, **k: pytest.fail("báo chủ shop"))


class May:
    """Máy giả: trạng thái hai cổng, các lần gọi tác vụ và các tin gửi người cài đặt."""

    def __init__(self, home: Path, *, pixel: object = "co") -> None:
        self.home = home
        self.song = {"core": True, "pixel": True}
        self.goi_kiem: list[str] = []
        self.goi_bat: list[str] = []
        self.ket_qua_bat: tuple[str, str] = ("da_bat", "")
        self.tin: list[str] = []
        self.gui_duoc = True
        pids = {"company_slug": "tra-viet", "core": {"pid": 11, "port": 8080, "marker": "ai_office.cli"}}
        pids["pixel"] = None if pixel is None else {"pid": 12, "port": 3100, "marker": "pixel-office"}
        self.ghi_pids(pids)

    def ghi_pids(self, pids: dict) -> None:
        (self.home / "pids.json").write_text(json.dumps(pids), encoding="utf-8-sig")

    def kiem(self, url: str, kieu: str) -> tuple[bool, str]:
        self.goi_kiem.append(url)
        return (True, "ok") if self.song[kieu] else (False, "không trả lời (ConnectionRefusedError)")

    def bat(self, ten: str) -> tuple[str, str]:
        self.goi_bat.append(ten)
        return self.ket_qua_bat

    def bao(self, text: str) -> bool:
        self.tin.append(text)
        return self.gui_duoc

    def vong(self, root: Path, now: float, **kw) -> dict:
        return gac_web.vong(root, now, home=self.home, kiem=self.kiem, bat=self.bat, bao=self.bao, **kw)

    def chet(self, *kieu: str) -> None:
        for k in kieu or ("core", "pixel"):
            self.song[k] = False

    def song_lai(self) -> None:
        self.song = {"core": True, "pixel": True}


@pytest.fixture()
def may(tmp_path: Path) -> May:
    home = tmp_path / "home"
    home.mkdir()
    return May(home)


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    r = tmp_path / "cong-ty"
    r.mkdir()
    return r


def test_web_song_khong_lam_gi(may: May, root: Path) -> None:
    kq = may.vong(root, 1000.0)
    assert kq["viec"] == "on" and kq["hong"] == []
    assert may.goi_kiem == ["http://127.0.0.1:8080/api/overview", "http://127.0.0.1:3100/api/health"]
    assert may.goi_bat == [] and may.tin == []
    assert gac_web.doc_trang_thai(root)["lan_hong"] == 0


def test_chet_hai_lan_lien_thi_bat_qua_tac_vu_va_bao_mot_lan(may: May, root: Path) -> None:
    may.chet()
    # Lần hỏng đầu: chờ lần kiểm sau (một lần chập chờn không đáng bật lại).
    assert may.vong(root, 0.0)["viec"] == "cho_kiem_lai"
    assert may.goi_bat == []

    # Lần thứ hai liền (2 phút sau): bật lại qua AI-Office-Startup, báo người cài đặt một tin.
    kq = may.vong(root, 120.0)
    assert kq["viec"] == "bat_lai" and kq["ket_qua_bat"] == "da_bat" and kq["da_bao"] == ["bat_lai"]
    assert may.goi_bat == ["AI-Office-Startup"]
    assert len(may.tin) == 1
    assert "AI-Office-Startup" in may.tin[0] and ":8080" in may.tin[0] and ":3100" in may.tin[0]
    st = gac_web.doc_trang_thai(root)
    assert st["bat_luc"] == 120.0 and st["lan_bat_lien"] == 1 and st["tong_lan_bat"] == 1 and st["da_bao"] == ["bat_lai"]

    # Trong 10 phút sau lần bật: chỉ chờ, không bật thêm, không báo thêm.
    for t in (240.0, 360.0, 120.0 + MUOI_PHUT - 1):
        assert may.vong(root, t)["viec"] == "dang_cho"
    assert may.goi_bat == ["AI-Office-Startup"] and len(may.tin) == 1


def test_bat_lien_ma_khong_len_gian_cach_tang_dan_roi_bao_can_xem_may(may: May, root: Path) -> None:
    may.chet("core")
    may.vong(root, 0.0)
    may.vong(root, 120.0)  # lần bật 1
    t2 = 120.0 + MUOI_PHUT
    assert may.vong(root, t2)["viec"] == "bat_lai"  # lần bật 2, sau 10 phút
    assert len(may.tin) == 1  # cùng đợt: không báo lại
    assert may.vong(root, t2 + BA_MUOI_PHUT - 1)["viec"] == "dang_cho"
    t3 = t2 + BA_MUOI_PHUT
    kq = may.vong(root, t3)  # lần bật 3, sau 30 phút: báo "vẫn không lên"
    assert kq["viec"] == "bat_lai" and kq["da_bao"] == ["chua_len"]
    assert len(may.goi_bat) == 3 and len(may.tin) == 2
    assert "3 lần" in may.tin[1] and "core-8080.err.log" in may.tin[1]
    # Từ đó cách 60 phút, không báo thêm.
    assert may.vong(root, t3 + SAU_MUOI_PHUT - 1)["viec"] == "dang_cho"
    assert may.vong(root, t3 + SAU_MUOI_PHUT)["viec"] == "bat_lai"
    assert len(may.goi_bat) == 4 and len(may.tin) == 2
    assert gac_web.doc_trang_thai(root)["lan_bat_lien"] == 4


def test_song_lai_reset_dem_va_dot_moi_moi_bao_lai(may: May, root: Path) -> None:
    may.chet()
    may.vong(root, 0.0)
    may.vong(root, 120.0)  # bật, báo
    may.song_lai()
    assert may.vong(root, 240.0)["viec"] == "on"
    st = gac_web.doc_trang_thai(root)
    assert st["lan_hong"] == 0 and st["lan_bat_lien"] == 0 and st["da_bao"] == ["bat_lai"]

    # Chết lại ngay sau đó (chưa ổn 30 phút): vẫn giữ khoảng cách 10 phút từ lần bật trước, và không báo lần hai.
    may.chet()
    assert may.vong(root, 360.0)["viec"] == "cho_kiem_lai"
    assert may.vong(root, 480.0)["viec"] == "dang_cho"
    assert may.vong(root, 120.0 + MUOI_PHUT)["viec"] == "bat_lai"
    assert len(may.goi_bat) == 2 and len(may.tin) == 1

    # Chạy ổn hơn 30 phút sau lần bật cuối: đợt đóng lại; lần chết sau là đợt mới và được báo.
    may.song_lai()
    t_on = 120.0 + MUOI_PHUT + gac_web.ON_DINH_GIAY
    assert may.vong(root, t_on)["viec"] == "on"
    assert gac_web.doc_trang_thai(root)["da_bao"] == []
    may.chet("pixel")
    may.vong(root, t_on + 120)
    assert may.vong(root, t_on + 240)["viec"] == "bat_lai"
    assert len(may.tin) == 2 and ":3100" in may.tin[1] and ":8080" not in may.tin[1]


def test_khong_co_pids_la_da_dung_co_chu_y(may: May, root: Path) -> None:
    may.chet()
    may.vong(root, 0.0)  # một lần hỏng đã đếm
    (may.home / "pids.json").unlink()  # stop-office.ps1 dọn pids.json (cũng là lúc cap-nhat.ps1 thay bản)
    may.goi_kiem.clear()
    for t in (120.0, 240.0, 360.0):
        assert may.vong(root, t)["viec"] == "bo_qua"
    assert may.goi_kiem == [] and may.goi_bat == [] and may.tin == []
    assert gac_web.doc_trang_thai(root)["lan_hong"] == 0  # bật lại sau đó thì đếm từ đầu


def test_lan_bat_truoc_khong_chay_duoc_pixel_thi_chi_gac_core(tmp_path: Path, root: Path) -> None:
    home = tmp_path / "home"
    home.mkdir()
    may = May(home, pixel=None)
    may.chet("pixel")
    for t in (0.0, 120.0, 240.0):
        kq = may.vong(root, t)
        assert kq["viec"] == "on" and kq["pixel"] == "khong_gac"
    assert all(u.endswith("/api/overview") for u in may.goi_kiem) and may.goi_bat == []


def test_cong_lay_tu_pids(may: May, root: Path) -> None:
    may.ghi_pids({"core": {"pid": 1, "port": 18080}, "pixel": {"pid": 2, "port": 13100}})
    may.vong(root, 0.0)
    assert may.goi_kiem == ["http://127.0.0.1:18080/api/overview", "http://127.0.0.1:13100/api/health"]


def test_khong_co_tac_vu_bao_mot_lan_va_van_gian_cach(may: May, root: Path) -> None:
    may.chet()
    may.ket_qua_bat = ("khong_co", "")
    may.vong(root, 0.0)
    kq = may.vong(root, 120.0)
    assert kq["viec"] == "khong_bat_duoc" and kq["da_bao"] == ["khong_bat:khong_co"]
    assert "register-tasks.ps1" in may.tin[0] and "Start-ScheduledTask" in may.tin[0]
    assert "tong_lan_bat" not in gac_web.doc_trang_thai(root)
    assert may.vong(root, 240.0)["viec"] == "dang_cho"
    assert may.vong(root, 120.0 + MUOI_PHUT)["viec"] == "khong_bat_duoc"
    assert len(may.goi_bat) == 2 and len(may.tin) == 1


def test_tac_vu_dang_chay_thi_cho_khong_tinh_lan_bat(may: May, root: Path) -> None:
    may.chet()
    may.ket_qua_bat = ("dang_chay", "")  # vừa khởi động máy: AI-Office-Startup còn đang bật dịch vụ
    may.vong(root, 0.0)
    assert may.vong(root, 120.0)["viec"] == "dang_khoi_dong"
    st = gac_web.doc_trang_thai(root)
    assert "bat_luc" not in st and not st.get("lan_bat_lien") and may.tin == []
    may.ket_qua_bat = ("da_bat", "")
    assert may.vong(root, 240.0)["viec"] == "bat_lai"  # tác vụ chạy xong mà web vẫn chết: bật ngay
    assert len(may.tin) == 1


def test_telegram_loi_thi_lan_bat_sau_bao_lai(may: May, root: Path) -> None:
    may.chet()
    may.gui_duoc = False
    may.vong(root, 0.0)
    kq = may.vong(root, 120.0)
    assert "da_bao" not in kq and gac_web.doc_trang_thai(root)["da_bao"] == []
    may.gui_duoc = True
    assert may.vong(root, 120.0 + MUOI_PHUT).get("da_bao") == ["bat_lai"]


def test_dry_run_chi_noi_se_lam_gi(may: May, root: Path) -> None:
    may.chet()
    may.vong(root, 0.0)
    before = gac_web.doc_trang_thai(root)
    kq = may.vong(root, 120.0, dry_run=True)
    assert kq["viec"] == "bat_lai" and kq["thu"] is True
    assert may.goi_bat == [] and may.tin == [] and gac_web.doc_trang_thai(root) == before


def test_bien_tat(may: May, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(gac_web.BIEN_TAT, "0")
    may.chet()
    for t in (0.0, 120.0, 240.0):
        assert may.vong(root, t)["viec"] == "tat"
    assert may.goi_kiem == [] and may.goi_bat == []


def test_mac_dinh_chi_bao_kenh_nguoi_cai_dat(may: May, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    gui: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (gui.append(text) or True))
    may.chet()
    gac_web.vong(root, 0.0, home=may.home, kiem=may.kiem, bat=may.bat)
    gac_web.vong(root, 120.0, home=may.home, kiem=may.kiem, bat=may.bat)
    assert len(gui) == 1 and "AI-Office-Startup" in gui[0]  # gui_chu bị chặn bởi fixture: không bao giờ báo chủ shop


def test_quyet_thuan() -> None:
    st: dict = {}
    assert gac_web.quyet(st, ["x"], 0.0) == "cho_kiem_lai"
    assert gac_web.quyet(st, ["x"], 120.0) == "bat_lai"
    st.update(bat_luc=120.0, lan_bat_lien=1)
    assert gac_web.quyet(st, ["x"], 120.0 + MUOI_PHUT - 1) == "dang_cho"
    assert gac_web.quyet(st, ["x"], 120.0 + MUOI_PHUT) == "bat_lai"
    assert gac_web.quyet(st, [], 200.0) == "on" and st["lan_hong"] == 0 and st["lan_bat_lien"] == 0
    assert [gac_web.khoang_cho(n) for n in (0, 1, 2, 3, 9)] == [MUOI_PHUT, MUOI_PHUT, BA_MUOI_PHUT, SAU_MUOI_PHUT, SAU_MUOI_PHUT]


# --- kiểm HTTP thật trên cổng tạm của 127.0.0.1 ---------------------------------------------


class _Tra(BaseHTTPRequestHandler):
    tra: dict[str, tuple[int, bytes]] = {}

    def do_GET(self) -> None:  # noqa: N802
        ma, than = self.tra.get(self.path, (404, b"{}"))
        self.send_response(ma)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(than)

    def log_message(self, *a) -> None:  # noqa: D401
        pass


@pytest.fixture()
def may_chu():
    srv = ThreadingHTTPServer(("127.0.0.1", 0), _Tra)
    th = threading.Thread(target=srv.serve_forever, daemon=True)
    th.start()
    try:
        yield f"http://127.0.0.1:{srv.server_address[1]}"
    finally:
        srv.shutdown()
        srv.server_close()


def test_kiem_url_that(may_chu: str) -> None:
    _Tra.tra = {
        "/api/overview": (200, b'{"ok": true, "decisions": []}'),
        "/api/health": (200, b'{"status": "ok", "uptime": 3}'),
        "/sai": (200, b'{"ok": false}'),
        "/loi": (500, b"{}"),
        "/khong-json": (200, b"<html>"),
    }
    assert gac_web.kiem_url(may_chu + "/api/overview", "core") == (True, "ok")
    assert gac_web.kiem_url(may_chu + "/api/health", "pixel") == (True, "ok")
    assert gac_web.kiem_url(may_chu + "/api/health", "core") == (False, "trả lời sai dạng")
    assert gac_web.kiem_url(may_chu + "/sai", "core") == (False, "trả lời sai dạng")
    assert gac_web.kiem_url(may_chu + "/loi", "core") == (False, "trả mã 500")
    assert gac_web.kiem_url(may_chu + "/khong-json", "pixel") == (False, "trả lời không phải JSON")
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    cong = s.getsockname()[1]
    s.close()  # cổng trống: từ chối kết nối
    ok, chi = gac_web.kiem_url(f"http://127.0.0.1:{cong}/api/overview", "core")
    assert ok is False and chi.startswith("không trả lời")


# --- lệnh gọi tác vụ ------------------------------------------------------------------------


def test_lenh_bat_tac_vu_chi_qua_task_scheduler() -> None:
    lenh = gac_web.lenh_bat_tac_vu()
    assert "Start-ScheduledTask" in lenh and "'AI-Office-Startup'" in lenh
    assert "start-office" not in lenh.lower()  # không bao giờ bật dịch vụ trực tiếp (VPS-07)
    with pytest.raises(ValueError):
        gac_web.lenh_bat_tac_vu("AI-Office'; Remove-Item x")


@pytest.mark.parametrize(
    ("stdout", "mong"),
    [
        ("da_bat\r\n", ("da_bat", "")),
        ("WARNING: x\ndang_chay\n", ("dang_chay", "")),
        ("bi_tat", ("bi_tat", "")),
        ("khong_co\n", ("khong_co", "")),
        ("loi Access is denied.\n", ("loi", "Access is denied.")),
        ("", ("loi", "PowerShell không in kết quả")),
    ],
)
def test_doc_ket_qua_bat(stdout: str, mong: tuple[str, str]) -> None:
    assert gac_web.doc_ket_qua_bat(stdout) == mong


@pytest.mark.skipif(sys.platform != "win32", reason="Task Scheduler chỉ có trên Windows")
def test_hoi_tac_vu_khong_co_tren_may_that() -> None:
    # Chỉ hỏi một tên không tồn tại: Get-ScheduledTask không đổi gì trên máy, Start-ScheduledTask không được gọi.
    assert _BAT_TAC_VU_THAT("AI-Office-KhongCo-Test-89") == ("khong_co", "")


# --- nối vào desktop-watch ------------------------------------------------------------------


@pytest.fixture()
def office(root: Path):
    store = OfficeMemoryStore(db_path=root / ".memory" / "office_brain.db", office_root=root, enable_neural=False)
    try:
        yield store
    finally:
        store.close()


def test_desktop_watch_chay_buoc_gac_web(office: OfficeMemoryStore, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": True, "desktop_chay": True})
    goi: list[tuple] = []

    def vong(r, now, *, dry_run=False):
        goi.append((Path(r), now, dry_run))
        return {"viec": "bat_lai", "ghi_chu": "giả"}

    monkeypatch.setattr(gac_web, "vong", vong)
    plan = wd.run_once(root, opener=lambda u: None, sleep=lambda s: None, now=500.0)
    assert plan["web"] == {"viec": "bat_lai", "ghi_chu": "giả"} and goi == [(root, 500.0, False)]
    assert wd.run_once(root, dry_run=True, now=600.0)["web"]["viec"] == "bat_lai" and goi[-1][2] is True


def test_gac_web_loi_khong_lam_hong_vong_desktop(office: OfficeMemoryStore, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": True, "desktop_chay": True})

    def hong(*a, **k):
        raise RuntimeError("x")

    monkeypatch.setattr(gac_web, "vong", hong)
    plan = wd.run_once(root, opener=lambda u: None, sleep=lambda s: None, now=500.0)
    assert plan["web"] == {"viec": "loi", "ghi_chu": "RuntimeError"} and plan["viec"] == "chua_nhan_ca"


def test_desktop_watch_mac_dinh_tat_trong_bo_test(office: OfficeMemoryStore, root: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv(gac_web.BIEN_TAT, "0")  # như conftest đặt cho mọi test khác
    monkeypatch.setattr(wd, "machine_status", lambda: {"gui": True, "desktop_chay": True})
    assert wd.run_once(root, dry_run=True)["web"]["viec"] == "tat"
