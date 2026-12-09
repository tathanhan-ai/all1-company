"""Final review 2: lời xin duyệt gửi CEO (I1), báo kết cục việc chủ đã duyệt (I2), lượt làm việc (M2),
cập nhật bản dừng máy quảng cáo (I7). Meta giả lập cục bộ, không gọi mạng thật."""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.desktop_bridge import claim_next_instruction, format_instruction_for_claude
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import de_nghi, khoa, may, so, so_lieu
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record
from ai_office.thong_bao import loi_ky_thuat

REPO = Path(__file__).resolve().parents[1]
VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=VN_TZ)
CAM = ("Lv", "token", "phiếu", "vai", "API")


@pytest.fixture()
def db(tmp_path: Path):
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N1', '1', 'nhom', 'Nhóm 1', 'ACTIVE', 300000, 5000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, NULL)")
    c.commit()
    yield c, path
    c.close()
    store.close()


def _seed(m, ngan_sach="300000"):
    m.them_tai_khoan("1", "Shop", "VND")
    m.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm 1", "status": "ACTIVE",
                         "daily_budget": ngan_sach, "bid_amount": "5000", "campaign_id": "C1"}


def _nt(m):
    client = Meta("tok", goc=m.goc)
    return lambda tai_khoan: client


def _tao(c, moi=360000, loai="ngan_sach", now=NOW, **kw):
    kw.setdefault("ly_do", "Nhóm này đang ra đơn tốt")
    kw.setdefault("dan_chung", "số 3 ngày gần nhất")
    return de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai=loai, gia_tri_moi=moi, now=now, **kw)


def _tt(c, ma):
    return c.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def _hang_ceo(c) -> list[tuple[str, str, dict]]:
    if not c.execute("SELECT 1 FROM sqlite_master WHERE name = 'channel_outbox'").fetchone():
        return []
    return [(k, t, json.loads(m or "{}"))
            for k, t, m in c.execute("SELECT event_kind, content_text, meta_json FROM channel_outbox ORDER BY id")]


def _tin_chu(c) -> list[str]:
    h = c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'bao_chu'").fetchone()
    return [d["noi_dung"] for d in json.loads(h[0])] if h else []


def _duyet(c, ma, luc):
    bam = c.execute("SELECT ma_bam FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]
    record(c, ma_bai=ma, ma_bam=bam, hanh_dong="dong_y", nguon="web", now=luc)


# ---- I1: lời xin duyệt gửi CEO ------------------------------------------------------

def test_loi_xin_duyet_la_tin_he_thong_tu_du_nghia(db, meta_gia):
    c, path = db
    _seed(meta_gia)
    ma = _tao(c)["ma"]
    assert de_nghi.xu_ly_moi(c, _nt(meta_gia), NOW) == [ma]
    hang = _hang_ceo(c)
    assert len(hang) == 1
    kind, text, meta = hang[0]
    assert kind == "web_he_thong" and meta["qc_de_nghi"] == ma
    assert text.startswith(f"Phòng Quảng cáo xin anh/chị duyệt ({ma}): ")
    assert "300.000đ → 360.000đ" in text and "Nhóm 1" in text and "Nhóm này đang ra đơn tốt" in text
    assert "CHƯA phải lời duyệt của chủ" in text and "bấm Duyệt" in text
    assert "trang chủ" in text and "Telegram" in text
    assert "chủ doanh nghiệp gửi" not in text
    for cam in CAM:
        assert cam not in text, cam
    # khung lệnh của Trực ban không gọi tin hệ thống là lời chủ gửi
    item = claim_next_instruction(path, session_id="s-ceo")
    khung = format_instruction_for_claude(item)
    assert "[LỆNH TỪ WEB" in khung and "web_he_thong" in khung
    assert "chủ doanh nghiệp gửi" not in khung
    # không ghi vào sơ đồ luồng việc như việc chủ giao
    co_bang = c.execute("SELECT 1 FROM sqlite_master WHERE name = 'desktop_flow'").fetchone()
    assert not co_bang or c.execute("SELECT COUNT(*) FROM desktop_flow WHERE loai = 'chu_giao'").fetchone()[0] == 0


def test_lenh_chu_chi_dao_van_la_loi_chu_gui(db):
    c, path = db
    from ai_office.desktop_bridge import enqueue_web_instruction

    enqueue_web_instruction(c, "Lên kế hoạch tuần")
    khung = format_instruction_for_claude(claim_next_instruction(path, session_id="s"))
    assert "chủ doanh nghiệp gửi" in khung


# ---- I2: báo kết cục việc chủ đã duyệt ----------------------------------------------

def test_chu_duyet_da_lam_bao_ceo_va_chu_dung_mot_lan(db, meta_gia):
    c, _ = db
    ma = _tao(c, trang_thai="cho_chu")["ma"]
    _seed(meta_gia)
    _duyet(c, ma, NOW - timedelta(seconds=30))
    assert de_nghi.xu_ly_duyet(c, _nt(meta_gia), NOW) == [ma]
    assert _tt(c, ma) == "da_lam"
    assert de_nghi.bao_ket_cuc(c, NOW) == [ma]
    hang = _hang_ceo(c)
    assert len(hang) == 1 and hang[0][0] == "web_he_thong"
    assert ma in hang[0][1] and "đã làm xong" in hang[0][1]
    tin = _tin_chu(c)
    assert len(tin) == 1 and "360.000đ" in tin[0] and "đã làm xong" in tin[0]
    assert loi_ky_thuat(tin[0]) == []
    assert c.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = ?", (f"bao_ket_cuc:{ma}",)).fetchone()
    # lần sau không báo lại
    assert de_nghi.bao_ket_cuc(c, NOW + timedelta(seconds=5)) == []
    assert len(_hang_ceo(c)) == 1 and len(_tin_chu(c)) == 1


def test_chu_duyet_nhung_vuot_tran_thi_bao_chua_lam_va_ly_do(db, meta_gia):
    c, _ = db
    ma = _tao(c, trang_thai="cho_chu")["ma"]
    _seed(meta_gia)
    _duyet(c, ma, NOW - timedelta(seconds=30))
    c.execute("UPDATE qc_tran SET tran_ngay = 320000")
    c.commit()
    de_nghi.xu_ly_duyet(c, _nt(meta_gia), NOW)
    assert _tt(c, ma) == "tu_choi"
    assert de_nghi.bao_ket_cuc(c, NOW) == [ma]
    tin = _tin_chu(c)
    assert len(tin) == 1 and "chưa làm được" in tin[0] and "vượt trần" in tin[0]
    assert loi_ky_thuat(tin[0]) == []
    assert "chưa làm được" in _hang_ceo(c)[0][1]


def test_so_da_doi_thi_ceo_bao_nhan_su_de_nghi_lai(db, meta_gia):
    c, _ = db
    ma = _tao(c, trang_thai="cho_chu")["ma"]
    _seed(meta_gia, ngan_sach="350000")  # trên nền tảng đã khác số cũ của đề nghị
    _duyet(c, ma, NOW - timedelta(seconds=30))
    de_nghi.xu_ly_duyet(c, _nt(meta_gia), NOW)
    assert _tt(c, ma) == "huy"
    assert de_nghi.bao_ket_cuc(c, NOW) == [ma]
    ceo = _hang_ceo(c)[0][1]
    assert VAI in ceo and "đề nghị lại" in ceo and "số mới" in ceo
    tin = _tin_chu(c)
    assert len(tin) == 1 and "đã khác" in tin[0] and loi_ky_thuat(tin[0]) == []


def test_so_da_doi_cua_viec_tu_lam_cung_bao_ceo(db, meta_gia):
    c, _ = db
    ma = _tao(c, moi=250000, trang_thai="tu_lam")["ma"]
    _seed(meta_gia, ngan_sach="350000")
    de_nghi.thuc_hien(c, _nt(meta_gia)("1"), ma, nguon="tu_lam", now=NOW)
    assert _tt(c, ma) == "huy"
    assert de_nghi.bao_ket_cuc(c, NOW) == [ma]
    assert "đề nghị lại" in _hang_ceo(c)[0][1]
    assert _tin_chu(c) == []  # chủ chưa duyệt việc này: không nhắn chủ


def test_cho_chu_het_han_ma_chu_chua_bam_thi_ceo_nhac_mot_lan(db, meta_gia):
    c, _ = db
    ma = _tao(c, trang_thai="cho_chu")["ma"]
    _seed(meta_gia)
    assert de_nghi.xu_ly_duyet(c, _nt(meta_gia), NOW + timedelta(hours=25)) == [ma]
    assert de_nghi.bao_ket_cuc(c, NOW + timedelta(hours=25)) == [ma]
    hang = _hang_ceo(c)
    assert len(hang) == 1 and "chưa bấm Duyệt" in hang[0][1] and "nhắc chủ một lần" in hang[0][1].lower()
    assert _tin_chu(c) == []
    assert de_nghi.bao_ket_cuc(c, NOW + timedelta(hours=26)) == []
    assert len(_hang_ceo(c)) == 1


def test_de_nghi_moi_het_han_va_viec_he_thong_khong_bao(db, meta_gia):
    c, _ = db
    _seed(meta_gia)
    moi = _tao(c)["ma"]
    de_nghi.xu_ly_moi(c, _nt(meta_gia), NOW + timedelta(hours=25))
    assert _tt(c, moi) == "het_han"
    he_thong = de_nghi.tao(c, vai="he-thong", tai_khoan="1", doi_tuong="N1", loai="tat", gia_tri_moi=None,
                           ly_do="Cầu chì", dan_chung="x", now=NOW, trang_thai="tu_lam")["ma"]
    c.execute("UPDATE qc_de_nghi SET trang_thai = 'da_lam' WHERE ma = ?", (he_thong,))
    c.commit()
    assert de_nghi.bao_ket_cuc(c, NOW + timedelta(hours=25)) == []
    assert _hang_ceo(c) == [] and _tin_chu(c) == []


def test_ket_cuc_cu_qua_48_gio_khong_bao(db, meta_gia):
    c, _ = db
    ma = _tao(c, trang_thai="cho_chu", now=NOW - timedelta(days=5))["ma"]
    _duyet(c, ma, NOW - timedelta(days=5))
    c.execute("UPDATE qc_de_nghi SET trang_thai = 'da_lam' WHERE ma = ?", (ma,))
    c.commit()
    assert de_nghi.bao_ket_cuc(c, NOW) == []
    assert _hang_ceo(c) == []


def test_khoa_bao_cu_duoc_don(db):
    c, _ = db
    c.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('bao_ket_cuc:QC-CU', ?)",
              ((NOW - timedelta(days=4)).isoformat(timespec="seconds"),))
    c.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('bao_ket_cuc:QC-MOI', ?)",
              ((NOW - timedelta(hours=1)).isoformat(timespec="seconds"),))
    c.commit()
    de_nghi.bao_ket_cuc(c, NOW)
    khoa_con = [r[0] for r in c.execute("SELECT khoa FROM qc_trang_thai WHERE khoa LIKE 'bao_ket_cuc:%'")]
    assert khoa_con == ["bao_ket_cuc:QC-MOI"]


def test_bao_cao_ngay_co_viec_chu_duyet_va_ket_cuc(db, meta_gia):
    c, _ = db
    xong = _tao(c, trang_thai="cho_chu")["ma"]
    cho = _tao(c, moi=330000, trang_thai="cho_chu")["ma"]
    khong = _tao(c, moi=340000, trang_thai="cho_chu")["ma"]
    _duyet(c, xong, NOW - timedelta(minutes=30))
    _duyet(c, cho, NOW - timedelta(minutes=10))
    c.execute("UPDATE qc_de_nghi SET trang_thai = 'da_lam' WHERE ma = ?", (xong,))
    c.commit()
    r = so_lieu.bao_cao_ngay(c, now=NOW)
    ds = {d["ma"]: d for d in r["chu_duyet"]}
    assert set(ds) == {xong, cho} and khong not in ds
    assert ds[xong]["trang_thai"] == "da_lam" and ds[xong]["ket_cuc"] == "đã làm"
    assert ds[cho]["trang_thai"] == "cho_chu" and ds[cho]["ket_cuc"] == "đang chờ làm"
    assert "360.000đ" in ds[xong]["cau"]
    assert so_lieu.bao_cao_ngay(c, date(2026, 12, 7))["chu_duyet"] == []


# ---- I2 qua máy quảng cáo: chủ duyệt TẮT đúng lúc kết nối lỗi xác thực, rồi hết hạn --------------

TOKEN = "EAAB-token-bi-mat-123456"


@pytest.fixture()
def nha(tmp_path, monkeypatch):
    home = tmp_path / "home"
    home.mkdir()
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    (home / "workspaces.json").write_text(
        json.dumps({"engine_root": None, "active_company": None, "companies": {}}), encoding="utf-8")
    return home


def _cong_ty_co_ket_noi(nha: Path, tmp_path: Path, slug: str) -> Path:
    ws = tmp_path / "ws" / slug
    path = ws / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=ws, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    store.close()
    f = nha / "workspaces.json"
    d = json.loads(f.read_text(encoding="utf-8"))
    d["companies"][slug] = {"workspace_path": str(ws), "display_name": "Shop Áo"}
    f.write_text(json.dumps(d), encoding="utf-8")
    c = sqlite3.connect(path)
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai, tep_khoa) VALUES (1, 'meta', 'Shop', "
              "'hoat_dong', ?)", (khoa.luu_token(slug, 1, TOKEN),))
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N1', '1', 'nhom', 'Nhóm 1', 'ACTIVE', 300000, 5000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, 500000)")
    c.commit()
    c.close()
    return path


def test_chu_duyet_tat_dung_luc_loi_xac_thuc_roi_het_han_thi_chu_duoc_bao(nha, tmp_path, meta_gia, monkeypatch):
    monkeypatch.setattr(may, "GOC_META", meta_gia.goc)
    _seed(meta_gia)
    path = _cong_ty_co_ket_noi(nha, tmp_path, "a")
    c = sqlite3.connect(path)
    ma = _tao(c, moi=None, loai="tat", now=NOW - timedelta(minutes=5), trang_thai="cho_chu")["ma"]
    _duyet(c, ma, NOW - timedelta(minutes=1))
    c.close()
    meta_gia.loi_tiep = "190"  # mã bị thu hồi đúng lúc thực hiện
    chu: list[str] = []
    cai_dat: list[str] = []

    def vong(t):
        return may.mot_vong(t, thu_so=False, gui_nguoi_cai_dat=lambda s: cai_dat.append(s) or True,
                            gui_chu=lambda s: chu.append(s) or True)

    vong(NOW)
    c = sqlite3.connect(path)
    assert c.execute("SELECT trang_thai FROM qc_ket_noi").fetchone()[0] == "loi_xac_thuc"
    assert _tt(c, ma) == "cho_chu" and chu == [] and cai_dat
    c.close()
    assert may.cong_ty_co_ket_noi() == []  # kết nối duy nhất đã hỏng
    vong(NOW + timedelta(hours=1))
    assert chu == []  # chưa hết hạn: chưa có kết cục
    vong(NOW + timedelta(hours=25))
    c = sqlite3.connect(path)
    assert _tt(c, ma) == "het_han"
    assert len(chu) == 1 and 'tắt "Nhóm 1"' in chu[0] and "chưa làm được" in chu[0]
    assert loi_ky_thuat(chu[0]) == [] and TOKEN not in chu[0]
    ceo = [t for k, t, m in _hang_ceo(c) if ma in t]
    assert len(ceo) == 1
    c.close()
    vong(NOW + timedelta(hours=26))
    assert len(chu) == 1  # báo đúng một lần


# ---- M2: lời lượt làm việc bảo CEO tạo phiếu -------------------------------------

def test_text_luot_bao_ceo_tao_phieu_bang_tao_viec_con():
    t = may.TEXT_LUOT.format(gio=9)
    for cum in ("tao_viec_con", "facebook-ads", "loai_viec", "doc-so-quang-cao-facebook",
                "de-xuat-ngan-sach-facebook", "qc_so_lieu", "qc_de_nghi"):
        assert cum in t, cum


# ---- I7: cập nhật bản dừng cả máy quảng cáo ----------------------------------------

windows_only = pytest.mark.skipif(sys.platform != "win32" or shutil.which("powershell") is None, reason="PowerShell 5.1")


@windows_only
def test_cap_nhat_dung_ca_may_quang_cao(tmp_path: Path):
    nguon = (REPO / "deploy" / "windows-vps" / "cap-nhat.ps1").read_text(encoding="utf-8-sig")
    m = re.search(r"^function Stop-TienTrinhPhu \{.*?^\}", nguon, re.S | re.M)
    assert m, "không thấy Stop-TienTrinhPhu"
    tien_trinh = [
        ("pythonw.exe", r'"C:\py\pythonw.exe" -m ai_office.quang_cao chay', 101),
        ("python.exe", r'"C:\py\python.exe" -m ai_office.cli telegram chay', 102),
        ("python.exe", r'"C:\py\python.exe" -m ai_office.cli tunnel', 103),
        ("python.exe", r'"C:\py\python.exe" -m pytest tests', 104),
        ("node.exe", r'node ai_office.quang_cao', 105),
    ]
    gia = "\n".join(
        f"[pscustomobject]@{{Name='{ten}'; CommandLine='{cl}'; ProcessId={pid}; ExecutablePath='C:\\py\\{ten}'}}"
        for ten, cl, pid in tien_trinh
    )
    script = (
        "$ErrorActionPreference = 'Stop'\n"
        "$global:DaDung = @()\n"
        "$AiOfficeHome = 'C:\\khong-co'\n"
        f"function Get-CimInstance {{ param($ClassName, $ErrorAction) @(\n{gia}\n) }}\n"
        "function Stop-Process { param($Id, [switch]$Force, $ErrorAction) $global:DaDung += $Id }\n"
        "function Write-CapNhat { param($m) }\n"
        f"{m.group(0)}\n"
        "Stop-TienTrinhPhu\n"
        "Write-Output (($global:DaDung | Sort-Object) -join ',')\n"
    )
    tep = tmp_path / "thu.ps1"
    tep.write_text(script, encoding="utf-8-sig")
    run = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(tep)],
                         capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert run.returncode == 0, run.stderr
    assert run.stdout.strip().splitlines()[-1] == "101,102,103"


# ---- N1: mục đã ở đúng trạng thái yêu cầu thì CEO không nghe "chưa làm" ----------------

def _chu_duyet_bao(db, meta_gia, *, vai, loai, moi, trang_thai_nt, ngan_sach="300000"):
    c, _ = db
    _seed(meta_gia, ngan_sach=ngan_sach)
    meta_gia.doi_tuong["N1"]["status"] = trang_thai_nt
    ma = de_nghi.tao(c, vai=vai, tai_khoan="1", doi_tuong="N1", loai=loai, gia_tri_moi=moi, now=NOW,
                     ly_do="Tắt hết lúc khẩn cấp", dan_chung="chủ yêu cầu", trang_thai="cho_chu")["ma"]
    _duyet(c, ma, NOW - timedelta(seconds=30))
    de_nghi.xu_ly_duyet(c, _nt(meta_gia), NOW)
    assert _tt(c, ma) == "huy"
    assert de_nghi.bao_ket_cuc(c, NOW) == [ma]
    return c, ma, _hang_ceo(c)[0][1]


def test_tat_het_muc_da_tat_san_ceo_bao_da_tat_va_khong_giao_lai(db, meta_gia):
    c, ma, ceo = _chu_duyet_bao(db, meta_gia, vai="chu", loai="tat", moi=None, trang_thai_nt="PAUSED")
    dong = [d for d in ceo.splitlines() if f"({ma})" in d]
    assert len(dong) == 1 and "đã tắt sẵn" in dong[0] and "chưa làm" not in dong[0]
    assert "đề nghị lại" not in ceo and "giao lại" not in ceo
    assert "đã tắt sẵn" in _tin_chu(c)[0] and not any(t in _tin_chu(c)[0] for t in CAM)


def test_bat_muc_dang_chay_san_ceo_bao_da_bat_va_khong_giao_lai(db, meta_gia):
    c, ma, ceo = _chu_duyet_bao(db, meta_gia, vai=VAI, loai="bat", moi=None, trang_thai_nt="ACTIVE")
    dong = [d for d in ceo.splitlines() if f"({ma})" in d]
    assert len(dong) == 1 and "đã chạy sẵn" in dong[0] and "chưa làm" not in dong[0]
    assert "đề nghị lại" not in ceo and "giao lại" not in ceo


def test_ngan_sach_so_da_doi_van_giao_lai_cho_nhan_su(db, meta_gia):
    c, ma, ceo = _chu_duyet_bao(db, meta_gia, vai=VAI, loai="ngan_sach", moi=360000, trang_thai_nt="ACTIVE",
                                ngan_sach="350000")
    assert "đề nghị lại" in ceo and VAI in ceo
