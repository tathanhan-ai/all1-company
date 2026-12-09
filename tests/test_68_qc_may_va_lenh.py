"""Task 9: máy quảng cáo (một vòng, khoá một bản) và lệnh cho người cài đặt (Meta giả lập cục bộ)."""

from __future__ import annotations

import json
import os
import sqlite3
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.desktop_bridge import ensure_desktop_bridge_schema
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import cap, de_nghi, khoa, lenh, may, so
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record

VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=VN_TZ)
TOKEN = "EAAB-token-bi-mat-123456"
SRC = str(Path(__file__).resolve().parents[1] / "src")


@pytest.fixture()
def nha(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    (home / "workspaces.json").write_text(
        json.dumps({"engine_root": None, "active_company": None, "companies": {}}), encoding="utf-8")
    return home


def _dang_ky(nha: Path, slug: str, ws: Path) -> None:
    f = nha / "workspaces.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["companies"][slug] = {"workspace_path": str(ws)}
    f.write_text(json.dumps(d), encoding="utf-8")


def _tao_cong_ty(nha: Path, tmp_path: Path, slug: str) -> Path:
    """Cơ sở dữ liệu như do cài đặt công ty bình thường tạo (chưa có bảng quảng cáo)."""
    ws = tmp_path / "ws" / slug
    path = ws / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.close()
    _dang_ky(nha, slug, ws)
    return path


def _noi_ket_noi(path: Path, slug: str) -> None:
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    ten = khoa.luu_token(slug, 1, TOKEN)
    c.execute("UPDATE qc_ket_noi SET tep_khoa = ? WHERE id = 1", (ten,))
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N1', '1', 'nhom', 'Nhóm 1', 'ACTIVE', 300000, 5000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, 500000)")
    c.commit()
    c.close()


def _de_nghi_da_duyet(path: Path) -> str:
    c = sqlite3.connect(path)
    r = de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=360000,
                    ly_do="Nhóm này đang ra đơn tốt", dan_chung="số 3 ngày", now=NOW - timedelta(minutes=5),
                    trang_thai="cho_chu")
    record(c, ma_bai=r["ma"], ma_bam=r["ma_bam"], hanh_dong="dong_y", nguon="web", now=NOW - timedelta(minutes=1))
    c.close()
    return r["ma"]


def _seed_meta(m) -> None:
    m.them_tai_khoan("1", "Shop", "VND")
    m.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm 1", "status": "ACTIVE",
                         "daily_budget": "300000", "bid_amount": "5000", "campaign_id": "C1"}


def _posts(m):
    return [c for c in m.lan_goi if c[0] == "POST"]


def _tt(path: Path, ma: str) -> str:
    c = sqlite3.connect(path)
    try:
        return c.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]
    finally:
        c.close()


@pytest.fixture()
def may_co_meta(nha, tmp_path, meta_gia, monkeypatch):
    monkeypatch.setattr(may, "GOC_META", meta_gia.goc)
    _seed_meta(meta_gia)
    return meta_gia


# ---- khoá một bản --------------------------------------------------------

def test_two_runners_only_one_holds_lock(nha):
    env = {**os.environ, "AI_OFFICE_HOME": str(nha), "PYTHONPATH": SRC, "AI_OFFICE_DISABLE_HTTP_PUSH": "1"}
    cmd = [sys.executable, "-m", "ai_office.quang_cao", "chay"]
    dau = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    try:
        khoa_tep = nha / "state" / "quang-cao.lock"
        han = time.time() + 20
        while not khoa_tep.exists() and time.time() < han:
            time.sleep(0.1)
        assert khoa_tep.exists()
        time.sleep(1.0)
        hai = subprocess.Popen(cmd, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            assert hai.wait(timeout=20) == 0
        except subprocess.TimeoutExpired:
            hai.kill()
            raise
        assert dau.poll() is None  # bản đầu vẫn sống và giữ khoá
    finally:
        dau.kill()
        dau.wait()


# ---- một vòng ------------------------------------------------------------

def test_company_list_only_active_connections(nha, tmp_path):
    a = _tao_cong_ty(nha, tmp_path, "a")
    _tao_cong_ty(nha, tmp_path, "trong")
    _noi_ket_noi(a, "a")
    assert [s for s, _ in may.cong_ty_co_ket_noi()] == ["a"]
    c = sqlite3.connect(a)
    c.execute("UPDATE qc_ket_noi SET trang_thai = 'loi_xac_thuc'")
    c.commit()
    c.close()
    assert may.cong_ty_co_ket_noi() == []


def test_round_never_executes_twice(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    ma = _de_nghi_da_duyet(path)
    kq = may.mot_vong(NOW, thu_so=False)
    assert kq["cong_ty"]["a"]["loi"] == []
    assert _tt(path, ma) == "da_lam"
    may.mot_vong(NOW + timedelta(seconds=30), thu_so=False)
    assert len(_posts(may_co_meta)) == 1
    assert may_co_meta.doi_tuong["N1"]["daily_budget"] == "360000"


def test_one_company_error_does_not_stop_others(nha, tmp_path, may_co_meta, caplog):
    a = _tao_cong_ty(nha, tmp_path, "a")
    b = _tao_cong_ty(nha, tmp_path, "b")
    _noi_ket_noi(a, "a")
    _noi_ket_noi(b, "b")
    ma_a = _de_nghi_da_duyet(a)
    ma_b = _de_nghi_da_duyet(b)
    ten = sqlite3.connect(a).execute("SELECT tep_khoa FROM qc_ket_noi").fetchone()[0]
    khoa.xoa_token(ten)  # công ty a mất chìa khoá
    with caplog.at_level("WARNING"):
        kq = may.mot_vong(NOW, thu_so=False)
    nhat_ky = [r for r in caplog.records if r.levelname == "WARNING" and ma_a in r.getMessage()]
    assert nhat_ky and TOKEN not in caplog.text
    assert TOKEN not in json.dumps(kq, ensure_ascii=False)
    assert _tt(a, ma_a) == "cho_chu"
    assert kq["cong_ty"]["b"]["loi"] == []
    assert _tt(b, ma_b) == "da_lam"
    assert len(_posts(may_co_meta)) == 1


def test_round_collects_numbers_and_skips_when_not_asked(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("DELETE FROM qc_doi_tuong")
    c.commit()
    c.close()
    may.mot_vong(NOW, thu_so=False)
    assert sqlite3.connect(path).execute("SELECT COUNT(*) FROM qc_doi_tuong").fetchone()[0] == 0
    kq = may.mot_vong(NOW, thu_so=True)
    assert kq["cong_ty"]["a"]["loi"] == []
    assert sqlite3.connect(path).execute("SELECT COUNT(*) FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == 1


def test_round_applies_owner_approved_promotion(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?,?,3,?)",
              (VAI, cap.KY_NANG, (NOW - timedelta(days=1)).isoformat(timespec="seconds")))
    for i in range(20):
        r = de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=310000 + i,
                        ly_do="x", dan_chung="x", now=NOW - timedelta(days=2, minutes=i), trang_thai="cho_chu")
        c.execute("UPDATE qc_de_nghi SET trang_thai='da_lam' WHERE ma=?", (r["ma"],))
        record(c, ma_bai=r["ma"], ma_bam=r["ma_bam"], hanh_dong="dong_y", nguon="web", now=NOW - timedelta(days=2))
    record(c, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", nguon="web", now=NOW - timedelta(hours=1))
    c.commit()
    c.close()
    may.mot_vong(NOW, thu_so=False)
    c = sqlite3.connect(path)
    assert cap.cap_hien_tai(c, VAI) == 4
    c.close()


def test_auth_error_notifies_installer_channel_only(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    ma = _de_nghi_da_duyet(path)
    may_co_meta.loi_tiep = "190"
    da_gui: list[str] = []
    gui_chu: list[str] = []
    may.mot_vong(NOW, thu_so=False, gui_nguoi_cai_dat=lambda t: da_gui.append(t) or True,
                 gui_chu=lambda t: gui_chu.append(t) or True)
    c = sqlite3.connect(path)
    assert c.execute("SELECT trang_thai FROM qc_ket_noi").fetchone()[0] == "loi_xac_thuc"
    # Tin xếp hàng đã chuyển sang kênh người cài đặt (Task 12) và khoá được xoá; kênh của chủ không nhận gì.
    assert da_gui and gui_chu == []
    assert c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'bao_nguoi_cai_dat'").fetchone() is None
    assert _tt(path, ma) != "da_lam"
    ensure_desktop_bridge_schema(c)
    hang = c.execute("SELECT content_text FROM channel_outbox").fetchall()
    assert not [h for h in hang if "token" in (h[0] or "").lower()]
    c.close()
    assert _posts(may_co_meta) == []


# ---- nen_tang_cua ---------------------------------------------------------

def test_nen_tang_cua_requires_active_connection(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    nt = may.nen_tang_cua(c)
    assert nt("1") is nt("1")  # bộ nhớ đệm trong một vòng
    c.execute("UPDATE qc_ket_noi SET trang_thai = 'tat'")
    with pytest.raises(RuntimeError):
        may.nen_tang_cua(c)("1")
    c.close()


# ---- lệnh -----------------------------------------------------------------

def test_cli_connect_stores_encrypted_and_lists_accounts(nha, tmp_path, meta_gia, monkeypatch, capsys):
    monkeypatch.setattr(may, "GOC_META", meta_gia.goc)
    path = _tao_cong_ty(nha, tmp_path, "a")
    meta_gia.them_tai_khoan("111", "Shop A", "VND")
    meta_gia.them_tai_khoan("222", "Shop B", "USD")
    monkeypatch.setattr("getpass.getpass", lambda *a, **k: TOKEN)
    assert lenh.main(["ket-noi", "--cong-ty", "a", "--nen-tang", "meta", "--ten", "Shop"]) == 0
    ra = capsys.readouterr()
    assert "111" in ra.out and "Shop B" in ra.out and "USD" in ra.out
    assert TOKEN not in ra.out + ra.err
    c = sqlite3.connect(path)
    assert c.execute("SELECT trang_thai FROM qc_ket_noi").fetchone()[0] == "hoat_dong"
    assert c.execute("SELECT ma, bat FROM qc_tai_khoan ORDER BY ma").fetchall() == [("111", 0), ("222", 0)]
    assert cap.cap_hien_tai(c, VAI) == 1
    assert c.execute("SELECT 1 FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?",
                     (VAI, cap.KY_NANG)).fetchone()
    dump = "\n".join(c.iterdump())
    c.close()
    assert TOKEN not in dump
    tep = [p for p in khoa.thu_muc().iterdir()]
    assert len(tep) == 1 and TOKEN.encode() not in tep[0].read_bytes()
    assert khoa.doc_token(tep[0].name) == TOKEN
    # chạy lại không nhân đôi tài khoản và không tắt tài khoản đã bật
    c = sqlite3.connect(path)
    c.execute("UPDATE qc_tai_khoan SET bat = 1 WHERE ma = '111'")
    c.commit()
    c.close()
    assert lenh.main(["ket-noi", "--cong-ty", "a", "--nen-tang", "meta", "--ten", "Shop"]) == 0
    c = sqlite3.connect(path)
    assert c.execute("SELECT ma, bat FROM qc_tai_khoan ORDER BY ma").fetchall() == [("111", 1), ("222", 0)]
    c.close()


def test_cli_connect_bad_token_exits_2_without_leak(nha, tmp_path, meta_gia, monkeypatch, capsys):
    monkeypatch.setattr(may, "GOC_META", meta_gia.goc)
    path = _tao_cong_ty(nha, tmp_path, "a")
    monkeypatch.setattr("getpass.getpass", lambda *a, **k: TOKEN)
    meta_gia.loi_tiep = "190"
    meta_gia.thong_bao_loi = f"Invalid OAuth access token {TOKEN}"
    assert lenh.main(["ket-noi", "--cong-ty", "a", "--nen-tang", "meta", "--ten", "Shop"]) == 2
    ra = capsys.readouterr()
    assert TOKEN not in ra.out + ra.err and ra.err.strip()
    c = sqlite3.connect(path)
    assert c.execute("SELECT COUNT(*) FROM qc_ket_noi").fetchone()[0] == 0
    c.close()
    assert not list(khoa.thu_muc().iterdir())


def test_cli_rejects_other_platforms_and_unknown_company(nha, tmp_path, capsys):
    _tao_cong_ty(nha, tmp_path, "a")
    assert lenh.main(["ket-noi", "--cong-ty", "a", "--nen-tang", "tiktok", "--ten", "x"]) == 2
    assert "chưa hỗ trợ" in capsys.readouterr().err
    assert lenh.main(["trang-thai", "--cong-ty", "khong-co"]) == 2
    assert capsys.readouterr().err.strip()


def test_cli_cap_requires_hard_cap_not_below_daily(nha, tmp_path, capsys):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("DELETE FROM qc_tran")
    c.commit()
    c.close()
    assert lenh.main(["tran", "--cong-ty", "a", "--tien-te", "VND", "--tran-ngay", "500000",
                      "--tran-cung", "400000"]) == 2
    assert capsys.readouterr().err.strip()
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    assert c.execute("SELECT COUNT(*) FROM qc_tran").fetchone()[0] == 0
    c.close()
    assert lenh.main(["tran", "--cong-ty", "a", "--tien-te", "VND", "--tran-ngay", "500000"]) == 0
    c = sqlite3.connect(path)
    assert c.execute("SELECT tien_te, tran_ngay, tran_cung FROM qc_tran").fetchall() == [("VND", 500000, 500000)]
    c.close()
    assert lenh.main(["tran", "--cong-ty", "a", "--tien-te", "VND", "--tran-ngay", "300000",
                      "--tran-cung", "800000"]) == 0
    c = sqlite3.connect(path)
    assert c.execute("SELECT tran_ngay, tran_cung FROM qc_tran").fetchall() == [(300000, 800000)]
    c.close()


def test_cli_accounts_assign_goal_and_status(nha, tmp_path, may_co_meta, capsys):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("UPDATE qc_tai_khoan SET bat = 0")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, quan_ly) "
              "VALUES ('C1', '1', 'chien_dich', 'CD 1', 'ACTIVE', 0)")
    c.commit()
    c.close()
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--bat", "1"]) == 0
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--bat", "999"]) == 2
    capsys.readouterr()
    c = sqlite3.connect(path)
    assert c.execute("SELECT bat FROM qc_tai_khoan WHERE ma='1'").fetchone()[0] == 1
    c.close()
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--tat", "1"]) == 0
    c = sqlite3.connect(path)
    assert c.execute("SELECT bat FROM qc_tai_khoan WHERE ma='1'").fetchone()[0] == 0
    c.close()
    assert lenh.main(["giao", "--cong-ty", "a", "--tai-khoan", "1", "--chien-dich", "C1"]) == 0
    assert lenh.main(["giao", "--cong-ty", "a", "--tai-khoan", "1", "--chien-dich", "NOPE"]) == 2
    c = sqlite3.connect(path)
    assert c.execute("SELECT quan_ly FROM qc_doi_tuong WHERE ma='C1'").fetchone()[0] == 1
    assert c.execute("SELECT quan_ly FROM qc_doi_tuong WHERE ma='N1'").fetchone()[0] == 1
    c.execute("UPDATE qc_doi_tuong SET quan_ly = 0")
    c.commit()
    c.close()
    assert lenh.main(["giao", "--cong-ty", "a", "--tai-khoan", "1", "--tat-ca"]) == 0
    c = sqlite3.connect(path)
    assert c.execute("SELECT COUNT(*) FROM qc_doi_tuong WHERE quan_ly = 0").fetchone()[0] == 0
    c.close()
    assert lenh.main(["muc-tieu", "--cong-ty", "a", "--tai-khoan", "1", "--loai", "don_hang", "--gia", "80000"]) == 0
    assert lenh.main(["muc-tieu", "--cong-ty", "a", "--tai-khoan", "1", "--loai", "don_hang", "--gia", "0"]) == 2
    c = sqlite3.connect(path)
    assert c.execute("SELECT loai_ket_qua, gia_muc_tieu FROM qc_tai_khoan WHERE ma='1'").fetchone() == ("don_hang", 80000)
    c.close()
    capsys.readouterr()
    assert lenh.main(["trang-thai", "--cong-ty", "a"]) == 0
    out = capsys.readouterr().out
    assert "Shop" in out and "500.000đ" in out
    assert TOKEN not in out and ".bin" not in out
    assert sqlite3.connect(path).execute("SELECT tep_khoa FROM qc_ket_noi").fetchone()[0] not in out


def _dong_ho_ve_now(monkeypatch) -> None:
    """Đồng hồ mà lệnh `chay` và máy đọc (so_duyet.bay_gio đã nhập vào từng mô-đun) trả NOW: test không phụ thuộc
    ngày chạy (đề nghị tạo lúc NOW hết hạn sau 24 giờ)."""
    monkeypatch.setattr(lenh, "bay_gio", lambda: NOW)
    monkeypatch.setattr(may, "bay_gio", lambda: NOW)


def test_cli_run_one_round(nha, tmp_path, may_co_meta, capsys, monkeypatch):
    _dong_ho_ve_now(monkeypatch)
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    ma = _de_nghi_da_duyet(path)
    assert lenh.main(["chay", "--mot-vong"]) == 0
    assert _tt(path, ma) == "da_lam"
    assert TOKEN not in capsys.readouterr().out


# ---- vòng sửa 1 ------------------------------------------------------------

def test_one_round_command_respects_singleton_lock(nha, tmp_path, may_co_meta, capsys, monkeypatch):
    _dong_ho_ve_now(monkeypatch)
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    ma = _de_nghi_da_duyet(path)
    giu = may._lay_khoa_mot_ban()
    assert giu is not None
    try:
        assert lenh.main(["chay", "--mot-vong"]) == 0
    finally:
        giu.close()
    assert "đang chạy" in capsys.readouterr().out
    assert _posts(may_co_meta) == [] and _tt(path, ma) == "cho_chu"
    assert lenh.main(["chay", "--mot-vong"]) == 0  # nhả khoá thì chạy được
    assert _tt(path, ma) == "da_lam"


def _xin_len_cap(path: Path, luc: datetime, sau=None) -> None:
    c = sqlite3.connect(path)
    c.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?,?,3,?)",
              (VAI, cap.KY_NANG, (NOW - timedelta(days=1)).isoformat(timespec="seconds")))
    for i in range(20):
        r = de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=310000 + i,
                        ly_do="x", dan_chung="x", now=NOW - timedelta(days=2, minutes=i), trang_thai="cho_chu")
        c.execute("UPDATE qc_de_nghi SET trang_thai='da_lam' WHERE ma=?", (r["ma"],))
        record(c, ma_bai=r["ma"], ma_bam=r["ma_bam"], hanh_dong="dong_y", nguon="web", now=NOW - timedelta(days=2))
    record(c, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="dong_y", nguon="web", now=luc)
    if sau:
        record(c, ma_bai=f"QC-CAP-{VAI}-4", ma_bam="cap", hanh_dong="hoan_tac", nguon="web", now=sau)
    c.commit()
    c.close()


def _cap_cua(path: Path) -> int:
    c = sqlite3.connect(path)
    try:
        return cap.cap_hien_tai(c, VAI)
    finally:
        c.close()


def test_promotion_waits_out_undo_window(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    _xin_len_cap(path, NOW - timedelta(seconds=5))
    may.mot_vong(NOW, thu_so=False)
    assert _cap_cua(path) == 3
    may.mot_vong(NOW + timedelta(seconds=7), thu_so=False)  # đã 12 giây
    assert _cap_cua(path) == 4


def test_promotion_not_applied_after_undo(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    _xin_len_cap(path, NOW - timedelta(seconds=30), sau=NOW - timedelta(seconds=25))
    may.mot_vong(NOW, thu_so=False)
    assert _cap_cua(path) == 3


# ---- rà soát cuối ------------------------------------------------------------

def test_cli_assign_refuses_lifetime_budget_tree(nha, tmp_path, may_co_meta, capsys):
    """C2: không giao chiến dịch có ngân sách trọn đời (ở chiến dịch hay nhóm con)."""
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, quan_ly) "
              "VALUES ('C1', '1', 'chien_dich', 'CD 1', 'ACTIVE', 0)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_tron_doi, quan_ly) "
              "VALUES ('N7', '1', 'nhom', 'C1', 'Nhóm trọn đời', 'ACTIVE', 2000000, 0)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, quan_ly) "
              "VALUES ('C2', '1', 'chien_dich', 'CD 2', 'ACTIVE', 100000, 0)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_tron_doi, quan_ly) "
              "VALUES ('C3', '1', 'chien_dich', 'CD 3', 'PAUSED', 5000000, 0)")
    c.execute("UPDATE qc_doi_tuong SET quan_ly = 0")
    c.commit()
    c.close()
    capsys.readouterr()
    for lenh_giao in (["--chien-dich", "C1"], ["--chien-dich", "C3"], ["--chien-dich", "C2", "--chien-dich", "C1"],
                      ["--tat-ca"]):
        assert lenh.main(["giao", "--cong-ty", "a", "--tai-khoan", "1", *lenh_giao]) == 2, lenh_giao
        assert "trọn đời" in capsys.readouterr().err
    c = sqlite3.connect(path)
    assert c.execute("SELECT COUNT(*) FROM qc_doi_tuong WHERE quan_ly = 1").fetchone()[0] == 0
    c.close()
    assert lenh.main(["giao", "--cong-ty", "a", "--tai-khoan", "1", "--chien-dich", "C2"]) == 0


def test_cli_connect_stores_account_timezone_and_warns(nha, tmp_path, meta_gia, monkeypatch, capsys):
    """I1: lưu giờ lệch UTC của tài khoản; trang-thai và tai-khoan --bat nhắc khi không phải +7."""
    monkeypatch.setattr(may, "GOC_META", meta_gia.goc)
    path = _tao_cong_ty(nha, tmp_path, "a")
    meta_gia.them_tai_khoan("111", "Shop A", "VND", lech_gio=7)
    meta_gia.them_tai_khoan("222", "Shop B", "USD", lech_gio=-8)
    monkeypatch.setattr("getpass.getpass", lambda *a, **k: TOKEN)
    assert lenh.main(["ket-noi", "--cong-ty", "a", "--nen-tang", "meta", "--ten", "Shop"]) == 0
    c = sqlite3.connect(path)
    assert c.execute("SELECT ma, lech_gio_utc FROM qc_tai_khoan ORDER BY ma").fetchall() == [("111", 7.0), ("222", -8.0)]
    c.close()
    capsys.readouterr()
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--bat", "111"]) == 0
    assert "múi giờ" not in capsys.readouterr().out
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--bat", "222"]) == 0
    dong = [d for d in capsys.readouterr().out.splitlines() if "múi giờ" in d]
    assert len(dong) == 1 and "222" in dong[0] and "UTC-8" in dong[0]
    assert lenh.main(["trang-thai", "--cong-ty", "a"]) == 0
    dong = [d for d in capsys.readouterr().out.splitlines() if "múi giờ" in d]
    assert len(dong) == 1 and "222" in dong[0] and "UTC-8" in dong[0]


def test_every_round_runs_money_fuse(nha, tmp_path, may_co_meta):
    """I3: cầu chì chạy mọi vòng, không chỉ vòng có thu số liệu."""
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, quan_ly) "
              "VALUES ('A1', '1', 'quang_cao', 'N1', 'QC 1', 'ACTIVE', 0)")
    c.execute("INSERT INTO qc_so_lieu (ngay, doi_tuong, chi, hien_thi, bam, ket_qua) "
              "VALUES ('2026-12-08', 'A1', 600000, 0, 0, 0)")
    c.execute("INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, gia_tri_cu, gia_tri_moi, trang_thai, "
              "nguon, luc) VALUES (NULL, '1', 'N1', 'ngan_sach', 250000, 300000, 'xong', 'tu_lam', ?)",
              ((NOW - timedelta(hours=1)).isoformat(timespec="seconds"),))
    c.commit()
    c.close()
    kq = may.mot_vong(NOW, thu_so=False)
    assert kq["cong_ty"]["a"]["loi"] == []
    assert may_co_meta.doi_tuong["N1"]["status"] == "PAUSED"


def test_round_log_has_error_type_only(nha, tmp_path, may_co_meta, monkeypatch, caplog):
    """M3: log của máy không chứa nội dung ngoại lệ (có thể mang lời của nền tảng)."""
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")

    def hong(*a, **k):
        raise RuntimeError("chi-tiet-bi-mat-789")

    monkeypatch.setattr(may.thuc_hien, "doi_soat", hong)
    with caplog.at_level("WARNING"):
        kq = may.mot_vong(NOW, thu_so=False)
    assert kq["cong_ty"]["a"]["loi"]
    assert "RuntimeError" in caplog.text and "chi-tiet-bi-mat-789" not in caplog.text


def test_runner_logs_to_rotating_file_without_secrets(nha, monkeypatch):
    """M3: máy chạy mãi ghi log vào logs/quang-cao.log (xoay vòng 1 MB × 3, UTF-8), không có mã truy cập."""
    import logging
    import logging.handlers

    class Dung(BaseException):
        pass

    def vong(now, *, thu_so):
        raise RuntimeError(f"hỏng với {TOKEN}")

    def ngu(_giay):
        raise Dung()

    monkeypatch.setattr(may, "mot_vong", vong)
    monkeypatch.setattr(may.time, "sleep", ngu)
    log = logging.getLogger("ai_office.quang_cao")
    truoc = list(log.handlers)
    try:
        with pytest.raises(Dung):
            may.chay()
        h = [x for x in log.handlers if isinstance(x, logging.handlers.RotatingFileHandler)]
        assert len(h) == 1
        assert Path(h[0].baseFilename) == nha / "logs" / "quang-cao.log"
        assert h[0].maxBytes == 1024 * 1024 and h[0].backupCount == 3
        assert h[0].encoding.lower().replace("-", "") == "utf8"
        h[0].flush()
        noi = (nha / "logs" / "quang-cao.log").read_text(encoding="utf-8")
        assert "RuntimeError" in noi and TOKEN not in noi and "hỏng với" not in noi
    finally:
        for x in log.handlers[:]:
            if x not in truoc:
                log.removeHandler(x)
                x.close()


def test_runner_keeps_running_when_log_file_cannot_be_created(nha, monkeypatch):
    """12a-6: không tạo được thư mục hoặc tệp log thì máy vẫn chạy tiếp (không có log tệp), không dừng."""
    import logging
    import logging.handlers

    class Dung(BaseException):
        pass

    (nha / "logs").write_text("đây là tệp, không phải thư mục", encoding="utf-8")
    vong: list[bool] = []

    def ngu(_giay):
        raise Dung()

    monkeypatch.setattr(may, "mot_vong", lambda now, *, thu_so: vong.append(thu_so) or {})
    monkeypatch.setattr(may.time, "sleep", ngu)
    log = logging.getLogger("ai_office.quang_cao")
    truoc = list(log.handlers)
    try:
        with pytest.raises(Dung):
            may.chay()
        assert vong == [True]
        assert not [x for x in log.handlers if x not in truoc and isinstance(x, logging.handlers.RotatingFileHandler)]
    finally:
        for x in log.handlers[:]:
            if x not in truoc:
                log.removeHandler(x)
                x.close()


def test_broken_connection_does_not_stall_other_proposals(nha, tmp_path, may_co_meta):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    ten_b = khoa.luu_token("a", 2, TOKEN)
    c.execute("UPDATE qc_tran SET tran_ngay = 1000000, tran_cung = 1000000")
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai, tep_khoa) VALUES (2, 'meta', 'Hỏng', 'loi_xac_thuc', 'x.bin')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) VALUES ('2', 2, 'meta', 'B', 'VND', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N2', '2', 'nhom', 'Nhóm 2', 'ACTIVE', 300000, 5000, 1)")
    c.commit()
    r2 = de_nghi.tao(c, vai=VAI, tai_khoan="2", doi_tuong="N2", loai="ngan_sach", gia_tri_moi=330000, ly_do="x",
                     dan_chung="x", now=NOW - timedelta(minutes=6), trang_thai="cho_chu")
    record(c, ma_bai=r2["ma"], ma_bam=r2["ma_bam"], hanh_dong="dong_y", nguon="web", now=NOW - timedelta(minutes=2))
    c.close()
    ma_ok = _de_nghi_da_duyet(path)  # tạo sau: xếp sau đề nghị của kết nối hỏng
    may.mot_vong(NOW, thu_so=False)
    assert _tt(path, r2["ma"]) == "cho_chu"
    assert _tt(path, ma_ok) == "da_lam"
    assert len(_posts(may_co_meta)) == 1


# ---- Task 16: lệnh cài đặt chặt hơn ----------------------------------------

def test_cli_cap_rejects_currency_not_on_connected_account(nha, tmp_path, capsys):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")  # tài khoản VND
    c = sqlite3.connect(path)
    c.execute("DELETE FROM qc_tran")
    c.commit()
    c.close()
    capsys.readouterr()
    for ma in ("XYZ", "USD"):  # XYZ không hỗ trợ; USD hỗ trợ nhưng không có tài khoản nào dùng
        assert lenh.main(["tran", "--cong-ty", "a", "--tien-te", ma, "--tran-ngay", "100"]) == 2
        assert "VND" in capsys.readouterr().err
    assert sqlite3.connect(path).execute("SELECT COUNT(*) FROM qc_tran").fetchone()[0] == 0
    assert lenh.main(["tran", "--cong-ty", "a", "--tien-te", "vnd", "--tran-ngay", "100000"]) == 0


def test_cli_cap_without_any_account_exits_2(nha, tmp_path, capsys):
    _tao_cong_ty(nha, tmp_path, "a")
    assert lenh.main(["tran", "--cong-ty", "a", "--tien-te", "VND", "--tran-ngay", "100000"]) == 2
    assert capsys.readouterr().err.strip()


def test_cli_one_round_exits_1_when_every_company_failed(nha, tmp_path, may_co_meta, capsys, monkeypatch):
    _dong_ho_ve_now(monkeypatch)
    a = _tao_cong_ty(nha, tmp_path, "a")
    b = _tao_cong_ty(nha, tmp_path, "b")
    _noi_ket_noi(a, "a")
    _noi_ket_noi(b, "b")
    for p in (a, b):
        khoa.xoa_token(sqlite3.connect(p).execute("SELECT tep_khoa FROM qc_ket_noi").fetchone()[0])
    assert lenh.main(["chay", "--mot-vong"]) == 1
    capsys.readouterr()
    ten_b = sqlite3.connect(b).execute("SELECT tep_khoa FROM qc_ket_noi").fetchone()[0]
    khoa.luu_token("b", 1, TOKEN)  # b lành lại: một công ty chạy sạch thì mã 0
    assert ten_b
    assert lenh.main(["chay", "--mot-vong"]) == 0


def test_cli_one_round_exits_0_without_companies(nha, capsys, monkeypatch):
    _dong_ho_ve_now(monkeypatch)
    assert lenh.main(["chay", "--mot-vong"]) == 0


def test_cli_enable_refuses_unsupported_currency_and_status_warns(nha, tmp_path, capsys):
    path = _tao_cong_ty(nha, tmp_path, "a")
    _noi_ket_noi(path, "a")
    c = sqlite3.connect(path)
    c.execute("UPDATE qc_tai_khoan SET bat = 0")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('2', 1, 'meta', 'Lạ', 'XYZ', 0)")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('3', 1, 'meta', 'Đô', 'USD', 1)")
    c.commit()
    c.close()
    capsys.readouterr()
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--bat", "2"]) == 2
    assert "XYZ" in capsys.readouterr().err
    assert sqlite3.connect(path).execute("SELECT bat FROM qc_tai_khoan WHERE ma='2'").fetchone()[0] == 0
    assert lenh.main(["tai-khoan", "--cong-ty", "a", "--bat", "1"]) == 0  # VND hỗ trợ
    capsys.readouterr()
    assert lenh.main(["trang-thai", "--cong-ty", "a"]) == 0
    out = capsys.readouterr().out
    assert "CẢNH BÁO" in out and "3" in out and "USD" in out  # USD bật nhưng chưa có hàng trần
    assert out.count("CẢNH BÁO") == 1  # chỉ tài khoản 3 (tài khoản 1 là VND, đã có hàng trần)
