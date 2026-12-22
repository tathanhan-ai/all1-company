"""Hướng A (10/12/2026): chủ điều hành trên web bằng cách nhắn CEO; nhân viên vướng thì CEO xử lý; lỗi tạm thời tự thử lại.

1. CEO gỡ được Kẹt do vai AI đặt (kể cả vai khác); Kẹt của chủ vẫn chỉ chủ gỡ.
2. Vai báo Kẹt thì CEO được đánh thức (`co_viec_ket`).
3. Danh sách "Cần anh/chị" (`GET /api/v6/can-chu`) và nút "Cho chạy lại" dùng đúng đường bình luận của chủ.
5. Lỗi tạm thời: `tao_giong.py` tự thử lại 5/15/45 giây; người gác tự mở lại Kẹt `TAM_THOI:` quá 30 phút, tối đa 3 lần.
"""
from __future__ import annotations

import asyncio
import contextlib
import importlib.util
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest

from ai_office import can_chu, hang_viec, vong_tuan
from ai_office import cong_cu_phieu as ccp
from ai_office.bai_tuan import VN_TZ
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import LY_DO_DANH_THUC, cau_ly_do, liet_ke_binh_luan, tao_phieu_cua_chu, them_binh_luan
from ai_office.phieu_kho import tac_gia

REPO = Path(__file__).resolve().parents[1]


@pytest.fixture()
def ops(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("san-xuat")
    eng.enable_role("social", department_name="Kinh doanh")
    try:
        yield eng
    finally:
        store.close()


def _tao(ops, nguoi_nhan: str = "san-xuat", **kw) -> str:
    kw.setdefault("tieu_de", "Giọng đọc video Tết")
    return tao_phieu_cua_chu(ops, nguoi_nhan=nguoi_nhan, **kw)["task_code"]


def _phieu(ops, ma: str):
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()


def _ket(ops, ma: str, vai: str = "san-xuat", ly_do: str = "edge-tts lỗi mạng, chờ người cài đặt kiểm kết nối") -> None:
    assert ccp.nhan_phieu(ops, vai=vai, ma=ma)["ok"] is True or _phieu(ops, ma)["status"] != "not_started"
    r = ccp.doi_trang_thai(ops, vai=vai, ma=ma, trang_thai="blocked", ly_do=ly_do)
    assert r["ok"] is True, r
    assert _phieu(ops, ma)["status"] == "blocked"


def _ket_cua_chu(ops, ma: str) -> None:
    with tac_gia(ops.conn, "chu"):
        ops.conn.execute(
            "UPDATE office_tasks SET status = 'blocked', blocked_reason = 'Chờ chủ gửi ảnh' WHERE task_code = ?", (ma,)
        )
    them_binh_luan(ops, ma, noi_dung="Kẹt: chờ chủ gửi ảnh", tac_gia_loai="chu", tac_gia="chu", hieu_ung=False)


def _ket_he_thong(ops, ma: str, ly_do: str, *, tac: str = "he_thong") -> None:
    with tac_gia(ops.conn, tac):
        ops.conn.execute(
            "UPDATE office_tasks SET status = 'blocked', blocked_reason = ? WHERE task_code = ?", (ly_do, ma)
        )


def _loi(ops, vai: str, ly_do: str, ma: str | None = None) -> list[dict]:
    sql = "SELECT * FROM danh_thuc WHERE vai = ? AND ly_do = ?"
    args: list = [vai, ly_do]
    if ma:
        sql += " AND ma_phieu = ?"
        args.append(ma)
    return [dict(r) for r in ops.conn.execute(sql + " ORDER BY id", args).fetchall()]


# =========================================================================================================
# 1. CEO gỡ Kẹt
# =========================================================================================================


def test_ceo_go_ket_do_san_xuat_dat(ops):
    ma = _tao(ops)
    _ket(ops, ma)
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="dang_lam", ly_do="lỗi mạng tạm thời, đã thử lại được")
    assert r["ok"] is True, r
    row = _phieu(ops, ma)
    assert row["status"] == "in_progress" and row["blocked_reason"] is None
    bl = [b for b in liet_ke_binh_luan(ops.conn, ma) if b["tac_gia_loai"] == "vai"][-1]
    assert bl["noi_dung"] == "Hết Kẹt (CEO): lỗi mạng tạm thời, đã thử lại được"
    assert bl["tac_gia"] == "ceo"
    assert [x["vai"] for x in _loi(ops, "san-xuat", "het_bi_chan", ma)] == ["san-xuat"]


def test_ceo_khong_go_ket_cua_chu(ops):
    ma = _tao(ops)
    _ket_cua_chu(ops, ma)
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="dang_lam", ly_do="tôi thấy xong rồi")
    assert r["ok"] is False
    assert "chủ" in r["loi"].lower()
    assert _phieu(ops, ma)["status"] == "blocked"


def test_vai_khac_khong_go_duoc(ops):
    ma = _tao(ops)
    _ket(ops, ma)
    r = ccp.doi_trang_thai(ops, vai="social", ma=ma, trang_thai="dang_lam", ly_do="tôi gỡ hộ")
    assert r["ok"] is False
    assert "CEO" in r["loi"]
    assert _phieu(ops, ma)["status"] == "blocked"


def test_ceo_go_ket_thieu_ly_do(ops):
    ma = _tao(ops)
    _ket(ops, ma)
    for ly in ("", "   "):
        r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="dang_lam", ly_do=ly)
        assert r["ok"] is False and "ly_do" in r["loi"]
    assert _phieu(ops, ma)["status"] == "blocked"


def test_ceo_go_ket_ky_thuat_tam_thoi_cua_he_thong(ops):
    ma = _tao(ops)
    _ket_he_thong(ops, ma, "TAM_THOI: edge-tts lỗi 1006")
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="dang_lam", ly_do="mạng đã ổn")
    assert r["ok"] is True, r
    assert _phieu(ops, ma)["status"] == "in_progress"


def test_ceo_khong_go_ket_he_thong_khac(ops):
    """Kẹt máy chủ đặt khi chấm chéo 2 vòng vẫn trượt là việc chủ quyết, không phải kẹt kỹ thuật."""
    ma = _tao(ops)
    _ket_he_thong(ops, ma, "Trả lại 2 vòng vẫn chưa đạt (6/10) — trình CEO kèm 2 bản nháp", tac="leader")
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="dang_lam", ly_do="tự gỡ")
    assert r["ok"] is False
    assert _phieu(ops, ma)["status"] == "blocked"
    # Chủ đặt Kẹt với lý do TAM_THOI vẫn là Kẹt của chủ.
    ma2 = _tao(ops)
    _ket_he_thong(ops, ma2, "TAM_THOI: chủ tự đặt", tac="chu")
    assert ccp.doi_trang_thai(ops, vai="ceo", ma=ma2, trang_thai="dang_lam", ly_do="x")["ok"] is False


def test_khong_ai_go_ket_leo_thang_cham_cheo(ops):
    """Kẹt leo thang 2 vòng chấm (mã RED-ESC) là việc chủ quyết, kể cả khi vai re-báo Kẹt TAM_THOI lên trên."""
    ma = _tao(ops)
    _ket(ops, ma, ly_do="TAM_THOI: lỗi mạng")
    ops.conn.execute("UPDATE office_tasks SET decision_id = 'RED-ESC-X-1' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    for vai in ("ceo", "san-xuat"):
        assert ccp.doi_trang_thai(ops, vai=vai, ma=ma, trang_thai="dang_lam", ly_do="x")["ok"] is False, vai
    assert ccp.tu_mo_ket_tam_thoi(ops, ma, lan=1, toi_da=3) is False
    assert ma in {p["ma"] for p in can_chu.phieu_can_chu(ops)}


def test_nguoi_lam_van_khong_go_ket_cua_vai_khac_dat(ops):
    """Luật cũ giữ nguyên: người làm không gỡ được Kẹt do người khác (CEO) đánh dấu cần chủ."""
    ma = _tao(ops)
    _ket(ops, ma)
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="blocked", ly_do="CHO_CHU: cần chủ đăng nhập lại")
    assert r["ok"] is True, r
    assert ccp.doi_trang_thai(ops, vai="san-xuat", ma=ma, trang_thai="dang_lam", ly_do="x")["ok"] is False
    # CEO rút lại dấu của chính mình được.
    assert ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="dang_lam", ly_do="đã tự xử lý")["ok"] is True


# =========================================================================================================
# 2. Đánh thức CEO khi nhân viên báo Kẹt
# =========================================================================================================


def test_ly_do_co_viec_ket_co_nhan():
    assert "co_viec_ket" in LY_DO_DANH_THUC
    assert hang_viec.LY_DO_SANG_LUOT["co_viec_ket"] == "co_viec_ket"
    assert hang_viec.NHAN_LY_DO["co_viec_ket"] == "Nhân viên báo Kẹt"
    from ai_office.luot_chay import LY_DO_LUOT_CHAY

    assert "co_viec_ket" in LY_DO_LUOT_CHAY
    assert "261210-09b" in cau_ly_do("co_viec_ket", "261210-09b")
    assert cau_ly_do("co_viec_ket", "X", "Nội dung riêng") == "Nội dung riêng"


def test_vai_bao_ket_danh_thuc_ceo(ops):
    ma = _tao(ops)
    _ket(ops, ma, ly_do="edge-tts lỗi 1006")
    loi = _loi(ops, "ceo", "co_viec_ket", ma)
    assert len(loi) == 1
    nd = loi[0]["noi_dung"]
    assert ma in nd and "san-xuat" in nd and "edge-tts lỗi 1006" in nd


def test_ceo_tu_bao_ket_khong_tu_danh_thuc(ops):
    ma = _tao(ops, nguoi_nhan="ceo")
    _ket(ops, ma, vai="ceo", ly_do="chờ số liệu")
    assert _loi(ops, "ceo", "co_viec_ket") == []


def test_ket_tam_thoi_khong_danh_thuc_ceo_ngay(ops):
    """Kẹt TAM_THOI để người gác tự thử lại; CEO chỉ được báo khi đã thử 3 lần."""
    ma = _tao(ops)
    _ket(ops, ma, ly_do="TAM_THOI: edge-tts lỗi 1006 sau 3 lần thử")
    assert _loi(ops, "ceo", "co_viec_ket", ma) == []


def test_ceo_chi_danh_dau_can_chu_tren_phieu_nguoi_khac(ops):
    ma = _tao(ops)
    assert ccp.nhan_phieu(ops, vai="san-xuat", ma=ma)["ok"] is True
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="blocked", ly_do="giữ lại cho chắc")
    assert r["ok"] is False and "CHO_CHU" in r["loi"]
    assert _phieu(ops, ma)["status"] == "in_progress"
    r = ccp.doi_trang_thai(ops, vai="ceo", ma=ma, trang_thai="blocked", ly_do="CHO_CHU: cần chủ chọn giọng nam hay nữ")
    assert r["ok"] is True, r
    assert _phieu(ops, ma)["status"] == "blocked"


# =========================================================================================================
# 3. Danh sách "Cần anh/chị"
# =========================================================================================================


def test_la_cho_chu_va_tam_thoi():
    for ly in ("CHO_CHU: x", "cho_chu x", "KẸT CHO_CHU: y", "Kẹt: CHO_CHU", "  CHO_CHU"):
        assert can_chu.la_cho_chu(ly), ly
    for ly in ("chờ chủ gửi ảnh", "TAM_THOI: mạng", "", None):
        assert not can_chu.la_cho_chu(ly), ly
    assert can_chu.la_tam_thoi("TAM_THOI: lỗi 1006")
    assert can_chu.la_tam_thoi("tam_thoi: lỗi")
    assert not can_chu.la_tam_thoi("CHO_CHU: x")


def test_phieu_can_chu(ops):
    a = _tao(ops, tieu_de="Chủ đặt Kẹt")
    _ket_cua_chu(ops, a)
    b = _tao(ops, tieu_de="Cần chủ đăng nhập")
    _ket(ops, b, ly_do="CHO_CHU: cần chủ đăng nhập Facebook")
    c = _tao(ops, tieu_de="Kẹt thường")
    _ket(ops, c, ly_do="thiếu ảnh sản phẩm")
    d = _tao(ops, tieu_de="Lỗi mạng")
    _ket(ops, d, ly_do="TAM_THOI: lỗi 1006")
    e = _tao(ops, tieu_de="Đang làm")
    ccp.nhan_phieu(ops, vai="san-xuat", ma=e)
    f = _tao(ops, tieu_de="Hai vòng trượt")
    _ket_he_thong(ops, f, "Trả lại 2 vòng vẫn chưa đạt", tac="leader")
    ds = can_chu.phieu_can_chu(ops)
    theo_ma = {p["ma"]: p for p in ds}
    assert set(theo_ma) == {a, b, f}
    assert theo_ma[a]["loai"] == "chu_dat"
    assert theo_ma[b]["loai"] == "cho_chu"
    assert theo_ma[b]["ly_do_ket"] == "CHO_CHU: cần chủ đăng nhập Facebook"
    assert theo_ma[b]["nguoi_dat_ket"] == "san-xuat"
    assert theo_ma[f]["loai"] == "chi_chu_go"
    for p in ds:
        assert {"ma", "tieu_de", "nguoi_nhan", "ten_nguoi_nhan", "ly_do_ket", "nguoi_dat_ket", "ket_luc", "loai"} <= set(p)


SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}


@pytest.fixture()
def web(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(
        office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET
    )
    with TestClient(app) as tc:
        app.state.ops.enable_role("san-xuat")
        yield app, tc


def test_api_can_chu_va_cho_chay_lai(web):
    app, tc = web
    ops = app.state.ops
    ma = _tao(ops)
    _ket(ops, ma, ly_do="CHO_CHU: cần chủ cấp quyền")
    khac = _tao(ops, tieu_de="Kẹt thường")
    _ket(ops, khac, ly_do="thiếu ảnh")
    r = tc.get("/api/v6/can-chu")
    assert r.status_code == 200
    assert [p["ma"] for p in r.json()["phieu"]] == [ma]
    # "Cho chạy lại" = bình luận của chủ (cần mã chủ), mở lại phiếu.
    assert tc.post(f"/api/v6/phieu/{ma}/binh-luan", json={"noi_dung": "Cho chạy lại", "mo_lai": True}).status_code == 403
    r = tc.post(f"/api/v6/phieu/{ma}/binh-luan", json={"noi_dung": "Cho chạy lại", "mo_lai": True}, headers=HDR)
    assert r.status_code == 200 and r.json()["mo_lai"] is True
    assert tc.get("/api/v6/can-chu").json()["phieu"] == []


# =========================================================================================================
# 5c. Người gác: Kẹt TAM_THOI quá 30 phút thì tự mở lại
# =========================================================================================================


@pytest.fixture()
def gac(ops, tmp_path, monkeypatch):
    monkeypatch.setattr(vong_tuan, "_mo_ops", lambda root, conn: contextlib.nullcontext(ops))

    def chay(now: datetime) -> list[str]:
        st = vong_tuan._doc(tmp_path)
        viec: list[str] = []
        vong_tuan._gac_ket_tam_thoi(tmp_path, ops.conn, now, st, viec)
        return viec

    return chay


def _sau(phut: int) -> datetime:
    return datetime.now(VN_TZ) + timedelta(minutes=phut)


def test_gac_mo_lai_ket_tam_thoi_qua_30_phut(ops, gac):
    ma = _tao(ops)
    _ket(ops, ma, ly_do="TAM_THOI: edge-tts lỗi 1006")
    viec = gac(_sau(31))
    assert viec and ma in viec[0]
    row = _phieu(ops, ma)
    assert row["status"] == "in_progress" and row["blocked_reason"] is None
    loi = _loi(ops, "san-xuat", "het_bi_chan", ma)
    assert len(loi) == 1 and "1/3" in loi[0]["noi_dung"]
    bl = liet_ke_binh_luan(ops.conn, ma)
    assert any(b["tac_gia_loai"] == "he_thong" and "1/3" in b["noi_dung"] for b in bl)
    hd = ops.conn.execute(
        "SELECT tac_gia FROM phieu_hoat_dong WHERE ma_phieu = ? AND tu = 'blocked' ORDER BY id DESC LIMIT 1", (ma,)
    ).fetchone()
    assert hd[0] == "he_thong"


def test_gac_chua_du_30_phut_khong_mo(ops, gac):
    ma = _tao(ops)
    _ket(ops, ma, ly_do="TAM_THOI: edge-tts lỗi 1006")
    assert gac(_sau(20)) == []
    assert _phieu(ops, ma)["status"] == "blocked"


def test_gac_lan_thu_4_chuyen_ceo(ops, gac):
    ma = _tao(ops)
    for lan in (1, 2, 3):
        _ket(ops, ma, ly_do=f"TAM_THOI: lỗi mạng lần {lan}")
        gac(_sau(31))
        assert _phieu(ops, ma)["status"] == "in_progress", lan
    _ket(ops, ma, ly_do="TAM_THOI: lỗi mạng lần 4")
    viec = gac(_sau(31))
    assert _phieu(ops, ma)["status"] == "blocked"
    assert viec and "CEO" in viec[0]
    loi = _loi(ops, "ceo", "co_viec_ket", ma)
    assert len(loi) == 1 and "đã tự thử lại 3 lần" in loi[0]["noi_dung"]
    assert len(_loi(ops, "san-xuat", "het_bi_chan", ma)) == 3
    # Lượt gác sau không báo CEO lần nữa cho cùng lần Kẹt.
    assert gac(_sau(65)) == []
    assert len(_loi(ops, "ceo", "co_viec_ket", ma)) == 1


def test_gac_khong_dung_ket_cho_chu_va_ket_thuong(ops, gac):
    a = _tao(ops)
    _ket(ops, a, ly_do="CHO_CHU: cần chủ đăng nhập")
    b = _tao(ops)
    _ket(ops, b, ly_do="thiếu ảnh")
    c = _tao(ops)
    _ket_cua_chu(ops, c)
    assert gac(_sau(120)) == []
    for ma in (a, b, c):
        assert _phieu(ops, ma)["status"] == "blocked"


def test_gac_goi_ket_tam_thoi(ops, tmp_path, monkeypatch):
    """`_gac` chạy cả phần mới (các phần khác thay bằng hàm rỗng)."""
    for ten in ("_gac_workflow", "_gac_den", "_gac_su_co", "_gac_buoc_tuan", "_gac_hen_gio_sang", "_gac_bai_ket"):
        monkeypatch.setattr(vong_tuan, ten, lambda *a, **k: None)
    monkeypatch.setattr(vong_tuan, "_mo_ops", lambda root, conn: contextlib.nullcontext(ops))
    ma = _tao(ops)
    _ket(ops, ma, ly_do="TAM_THOI: lỗi mạng")
    kq = vong_tuan.chay(tmp_path, "gac", _sau(31), conn=ops.conn)
    assert kq["da_gui"] is True and not kq["loi"]
    assert _phieu(ops, ma)["status"] == "in_progress"


# =========================================================================================================
# 5a. tao_giong.py tự thử lại lỗi mạng
# =========================================================================================================


@pytest.fixture()
def tao_giong(monkeypatch):
    duong = REPO / "templates" / "skills" / "autovideo" / "scripts" / "tao_giong.py"
    spec = importlib.util.spec_from_file_location("tao_giong_thu", duong)
    mod = importlib.util.module_from_spec(spec)
    monkeypatch.setattr(sys, "dont_write_bytecode", True)
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    yield mod
    sys.modules.pop("_chung", None)


class _LoiWs(Exception):
    pass


_LoiWs.__module__ = "aiohttp.client_exceptions"


def _chay(mod, monkeypatch, tmp_path, loi: list[BaseException], cho: list[float] | None = None, goi=None):
    cho = [] if cho is None else cho
    goi = {"n": 0} if goi is None else goi

    async def ngu(s):
        cho.append(s)

    async def tao_mot(d, giong, rate, pitch, ra):
        goi["n"] += 1
        if loi:
            raise loi.pop(0)
        Path(ra).write_bytes(b"mp3")

    monkeypatch.setattr(mod, "_ngu", ngu)
    monkeypatch.setattr(mod, "tao_mot", tao_mot)
    ds = [{"id": "c08", "text": "Xin chào"}]
    asyncio.run(mod.tao_tat_ca(ds, "vi-VN-HoaiMyNeural", "+0%", "+0Hz", tmp_path))
    return ds, cho, goi["n"]


def test_tao_giong_thu_lai_3_lan_roi_thanh_cong(tao_giong, monkeypatch, tmp_path):
    assert tuple(tao_giong.CHO_THU_LAI) == (5, 15, 45)
    loi = [
        _LoiWs("WebSocket closed with code 1006"),
        TimeoutError("timed out"),
        ConnectionResetError("Connection reset by peer"),
    ]
    ds, cho, n = _chay(tao_giong, monkeypatch, tmp_path, loi)
    assert n == 4
    assert cho == [5, 15, 45]
    assert ds[0]["tep"] == "c08.mp3"


def test_tao_giong_loi_khong_phai_mang_khong_thu_lai(tao_giong, monkeypatch, tmp_path):
    cho: list[float] = []
    goi = {"n": 0}
    with pytest.raises(SystemExit):
        _chay(tao_giong, monkeypatch, tmp_path, [ValueError("Invalid rate '+abc'")], cho, goi)
    assert cho == [] and goi["n"] == 1


def test_tao_giong_phan_loai_loi(tao_giong):
    la = tao_giong.la_loi_tam_thoi
    assert la(_LoiWs("x"))
    assert la(TimeoutError())
    assert la(asyncio.TimeoutError())
    assert la(ConnectionResetError())
    assert la(OSError("WebSocket connection closed: 1006"))
    assert la(tao_giong.TepRaRong("tệp ra rỗng"))
    assert not la(ValueError("Invalid voice"))
    assert not la(TypeError("x"))
    assert not la(PermissionError("Access is denied"))
    assert not la(FileNotFoundError("x"))


def test_tao_giong_het_tran_thoi_gian_thi_dung(tao_giong, monkeypatch, tmp_path):
    """Tổng thời gian chờ phải nằm trong trần của `video run` (900 giây)."""
    gio = {"t": 0.0}
    monkeypatch.setattr(tao_giong, "_dong_ho", lambda: gio["t"])

    async def ngu(s):
        gio["t"] += s

    lan: dict[str, int] = {}

    async def tao_mot(d, giong, rate, pitch, ra):
        # Mỗi đoạn lỗi 3 lần rồi được: 4 lần gọi 10 giây + chờ 65 giây = 105 giây một đoạn.
        gio["t"] += 10
        lan[d["id"]] = lan.get(d["id"], 0) + 1
        if lan[d["id"]] <= 3:
            raise TimeoutError("timed out")
        Path(ra).write_bytes(b"mp3")

    monkeypatch.setattr(tao_giong, "_ngu", ngu)
    monkeypatch.setattr(tao_giong, "tao_mot", tao_mot)
    ds = [{"id": "c%02d" % i, "text": "x"} for i in range(1, 30)]
    with pytest.raises(SystemExit):
        asyncio.run(tao_giong.tao_tat_ca(ds, "g", "+0%", "+0Hz", tmp_path))
    assert 5 <= len(lan) < len(ds)  # dừng giữa chừng vì hết trần, không chạy hết 29 đoạn
    # Mỗi lần gọi thật bị chặn bởi wait_for(min(120, thời gian còn lại)); đồng hồ giả chỉ lố tối đa một lần gọi 10 giây.
    assert gio["t"] <= tao_giong.GIOI_HAN_GIAY + 10
    assert tao_giong.GIOI_HAN_GIAY + 60 <= 900


def test_video_run_tran_theo_script(monkeypatch, tmp_path):
    from ai_office import video_pipeline

    assert video_pipeline.tran_cua_script("tao_giong.py") == 900
    assert video_pipeline.tran_cua_script("kiem_ban_giao.py") == 120
    da_goi: dict = {}

    def gia_run(cmd, **kw):
        da_goi["timeout"] = kw["timeout"]

        class P:
            stdout = "ok"
            stderr = ""
            returncode = 0

        return P()

    monkeypatch.setattr(video_pipeline.subprocess, "run", gia_run)
    video_pipeline.run_autovideo_script("tao_giong.py", ["--help"], engine_root=REPO)
    assert da_goi["timeout"] == 900
    video_pipeline.run_autovideo_script("kiem_ban_giao.py", [], engine_root=REPO)
    assert da_goi["timeout"] == 120
    video_pipeline.run_autovideo_script("tao_giong.py", [], engine_root=REPO, timeout_sec=60)
    assert da_goi["timeout"] == 60


# =========================================================================================================
# 7. Người gác: phiếu đứng yên (all1 12/12/2026: việc xong từ 10/12 mà phiếu vẫn "Đang làm")
# =========================================================================================================


@pytest.fixture()
def gac_yen(ops, tmp_path, monkeypatch):
    monkeypatch.setattr(vong_tuan, "_mo_ops", lambda root, conn: contextlib.nullcontext(ops))

    def chay(gio: float) -> list[str]:
        st, viec = vong_tuan._doc(tmp_path), []
        vong_tuan._gac_phieu_dung_yen(tmp_path, ops.conn, _sau(int(gio * 60)), st, viec)
        return viec

    return chay


def _dang_lam(ops, **kw) -> str:
    ma = _tao(ops, **kw)
    ops.conn.execute("UPDATE office_tasks SET status = 'in_progress' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    return ma


def test_gac_nhac_phieu_dung_yen_roi_chuyen_ceo(ops, gac_yen):
    ma = _dang_lam(ops)
    assert gac_yen(23) == []
    assert len(gac_yen(25)) == 1
    loi = _loi(ops, "san-xuat", "phieu_dung_yen", ma)
    assert len(loi) == 1 and "nộp kết quả" in loi[0]["noi_dung"] and "chờ gì" in loi[0]["noi_dung"]
    assert gac_yen(30) == []  # mỗi ngày tối đa một lần
    assert len(gac_yen(50)) == 1 and _loi(ops, "ceo", "phieu_dung_yen", ma) == []
    assert "chuyển CEO" in gac_yen(75)[0]
    assert len(_loi(ops, "ceo", "phieu_dung_yen", ma)) == 1
    # Câu "Chưa ai nhận" hệ thống ghi khi nhắc, dù muộn hơn, không phải động tĩnh của ai.
    sau = _sau(76 * 60).astimezone(timezone.utc).isoformat(timespec="seconds")
    assert ops.conn.execute("UPDATE phieu_binh_luan SET tao_luc = ? WHERE tac_gia_loai = 'he_thong'", (sau,)).rowcount
    ops.conn.execute("UPDATE phieu_hoat_dong SET tao_luc = ? WHERE loai = 'chua_ai_nhan'", (sau,))
    ops.conn.commit()
    assert gac_yen(200) == []  # CEO chỉ được báo một lần


def test_gac_phieu_dung_yen_bo_qua_cho_hop_le(ops, gac_yen):
    han = _dang_lam(ops)
    ops.conn.execute(
        "UPDATE office_tasks SET deadline_str = ? WHERE task_code = ?", (_sau(60 * 60).strftime("%Y-%m-%d %H:%M"), han)
    )
    cha, con = _dang_lam(ops, tieu_de="Cha"), _dang_lam(ops, tieu_de="Con")
    ops.conn.execute("UPDATE office_tasks SET parent_task_code = ? WHERE task_code = ?", (cha, con))
    ops.conn.execute("UPDATE office_tasks SET status = 'awaiting_ceo' WHERE task_code = ?", (con,))
    ops.conn.commit()
    assert gac_yen(30) == []  # chưa tới hạn; còn việc con mở; chờ chủ duyệt
    assert [han in v for v in gac_yen(61)] == [True]  # quá hạn thì nhắc


def test_gac_phieu_cho_cham_thi_nhac_nguoi_cham(ops, gac_yen):
    ma = _dang_lam(ops)
    ops.conn.execute("UPDATE office_tasks SET status = 'review' WHERE task_code = ?", (ma,))
    ops.conn.commit()
    cham = _phieu(ops, ma)["reviewer_slug"]
    assert gac_yen(25) and len(_loi(ops, cham, "phieu_dung_yen", ma)) == 1 and cham != "san-xuat"
