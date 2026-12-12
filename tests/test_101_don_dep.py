"""Dọn ổ đĩa mỗi đêm (11/12/2026): video cũ hơn 3 ngày, bài đã đăng để lại link, bản chép hội thoại, bản lưu nâng cấp."""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import sqlite3
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import don_dep, so_duyet, thong_bao, vong_tuan
from ai_office.bai_tuan import VN_TZ

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 24, 10, 0, tzinfo=VN_TZ)  # thứ Năm, tuần 21/12 đang hiện
TUAN_CU = "2026-12-14"
TUAN_NAY = "2026-12-21"


def _tuoi(p: Path, ngay: float) -> None:
    t = (NOW - timedelta(days=ngay)).timestamp()
    os.utime(p, (t, t))


def _tep(p: Path, noi_dung: bytes, ngay: float) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(noi_dung)
    _tuoi(p, ngay)
    return p


def _bai(ma: str, gio: str, tep: list[str]) -> dict:
    return {
        "ma_bai": ma, "gio_dang": gio, "loai": "video-lai", "mau": "xanh", "vi_sao": "x",
        "chu_thich": f"Bài {ma}.", "tep": tep, "co_ai": False, "co_nguoi_ai": False, "ma_phieu": "261214-01",
    }


def _lo(root: Path, tuan: str, posts: list[dict]) -> None:
    d = root / "campaigns" / f"tuan-{tuan}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")


@pytest.fixture(autouse=True)
def temp_gia(tmp_path: Path, monkeypatch) -> Path:
    """Không bao giờ đụng %TEMP% thật của máy: mọi lượt dọn trong bài kiểm dùng thư mục tạm giả."""
    t = tmp_path / "temp-gia"
    t.mkdir()
    monkeypatch.setattr(tempfile, "gettempdir", lambda: str(t))
    return t


@pytest.fixture()
def ws(tmp_path: Path) -> tuple[Path, sqlite3.Connection, Path]:
    root = tmp_path / "cty"
    (root / ".memory").mkdir(parents=True)
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    conn.execute("CREATE TABLE office_tasks (task_code TEXT, status TEXT)")
    conn.executemany("INSERT INTO office_tasks VALUES (?, ?)", [("261214-01", "done"), ("261223-05", "in_progress")])
    conn.commit()
    so_duyet.ensure_so_duyet_schema(conn)
    home = tmp_path / "home"
    home.mkdir()
    yield root, conn, home
    conn.close()


def _chay(root, conn, home, thu=False):
    return don_dep.don_dep(root, conn, NOW, thu=thu, home=home)


def test_video_cu_xoa_video_moi_va_phieu_chua_xong_thi_giu(ws) -> None:
    root, conn, home = ws
    cu = _tep(root / "thanh-pham" / "261214-01" / "nhap.mp4", b"nhap", 5)
    moi = _tep(root / "thanh-pham" / "261214-01" / "final.mp4", b"final", 1)
    dang_lam = _tep(root / "thanh-pham" / "261223-05" / "canh1.mp4", b"canh1", 6)
    gui_chu = _tep(root / "thanh-pham" / "tep-gui-chu" / "q.mp4", b"q", 4)
    anh = _tep(root / "thanh-pham" / "261214-01" / "anh.png", b"png", 30)
    kq = _chay(root, conn, home)
    assert not cu.exists() and not gui_chu.exists()
    assert moi.exists() and dang_lam.exists() and anh.exists()  # chỉ đụng video
    assert kq["so_xoa"] == 2 and kq["thu"] is False
    so = (root / "nhat-ky" / "don-dep" / "2026-12-24.md").read_text(encoding="utf-8")
    assert "nhap.mp4" in so and "video cũ hơn 3 ngày" in so


def test_che_do_thu_khong_xoa_gi(ws) -> None:
    root, conn, home = ws
    cu = _tep(root / "thanh-pham" / "261214-01" / "nhap.mp4", b"nhap", 5)
    kq = _chay(root, conn, home, thu=True)
    assert cu.exists() and kq["so_xoa"] == 1 and not (root / "nhat-ky" / "don-dep").exists()


def test_bai_da_len_xoa_tep_de_lai_link_ca_ban_sao(ws) -> None:
    root, conn, home = ws
    rel = f"campaigns/tuan-{TUAN_CU}/T1214-01/video.mp4"
    tep = _tep(root / rel, b"video-da-dang", 9)
    ban_sao = _tep(root / "thanh-pham" / "261214-01" / "final.mp4", b"video-da-dang", 9)
    _lo(root, TUAN_CU, [_bai("T1214-01", "2026-12-15T20:00:00+07:00", [rel])])
    so_duyet.ghi_dang(conn, ma_bai="T1214-01", ma_bam="x", trang_thai="da_len",
                      gio_dang="2026-12-15T20:00", link="https://facebook.com/p/1")
    kq = _chay(root, conn, home)
    assert not tep.exists() and not ban_sao.exists()
    for f in (tep, ban_sao):
        ghi = (f.parent / f"{f.name}.da-dang.md").read_text(encoding="utf-8")
        assert "https://facebook.com/p/1" in ghi and "T1214-01" in ghi
    assert all("để lại link" in x["ly_do"] for x in kq["xoa"])


def test_bai_da_len_chua_co_link_giu_toi_14_ngay(ws) -> None:
    root, conn, home = ws
    rel = f"campaigns/tuan-{TUAN_CU}/T1214-02/video.mp4"
    tep = _tep(root / rel, b"chua-link", 9)
    _lo(root, TUAN_CU, [_bai("T1214-02", "2026-12-15T20:00:00+07:00", [rel])])
    so_duyet.ghi_dang(conn, ma_bai="T1214-02", ma_bam="x", trang_thai="da_len", gio_dang="2026-12-15T20:00")
    _chay(root, conn, home)
    assert tep.exists()
    _tuoi(tep, 15)
    _chay(root, conn, home)
    assert not tep.exists()
    assert "chưa chép được link" in (tep.parent / "video.mp4.da-dang.md").read_text(encoding="utf-8")


def test_bai_tuan_dang_hien_va_bai_dang_hen_khong_dong(ws) -> None:
    root, conn, home = ws
    rel = f"campaigns/tuan-{TUAN_NAY}/T1221-01/video.mp4"
    tep = _tep(root / rel, b"tuan-nay", 4)
    _lo(root, TUAN_NAY, [_bai("T1221-01", "2026-12-21T20:00:00+07:00", [rel])])
    # Bản sao ở chỗ khác của một bài đang hiện cũng giữ.
    ban_sao = _tep(root / "thanh-pham" / "261214-01" / "ban-sao.mp4", b"tuan-nay", 4)
    _chay(root, conn, home)
    assert tep.exists() and ban_sao.exists()


def test_du_an_video_ngoai_dang_lam_thi_giu_ca_du_an(ws) -> None:
    root, conn, home = ws
    ngoai = home / "Desktop" / "All1 VideoFlow"
    xong = _tep(ngoai / "ND-01 Flow" / "flow-downloads" / "c01.mp4", b"c01", 5)
    _tep(ngoai / "ND-01 Flow" / "cache" / "poster.jpg", b"jpg", 0.1)  # app tự ghi lại, không tính là đang làm
    dang_cu = _tep(ngoai / "ND-09" / "flow-downloads" / "c01.mp4", b"c09", 5)
    _tep(ngoai / "ND-09" / "xuat" / "final.mp4", b"moi", 0.2)
    kq = _chay(root, conn, home)
    assert not xong.exists() and dang_cu.exists()
    assert any("ND-09" in g["duong"] and "đang làm" in g["ly_do"] for g in kq["giu"])


def _du_an(home: Path, ten: str, ngay: float = 1.5) -> dict[str, Path]:
    d = home / "Desktop" / "All1 VideoFlow" / ten
    return {
        "canh": _tep(d / "flow-downloads" / "c01.mp4", f"{ten}-canh".encode(), ngay),
        "nhap": _tep(d / "xuat" / "v1.mp4", f"{ten}-nhap".encode(), ngay),
        "cuoi": _tep(d / "xuat" / "v2.mp4", f"{ten}-cuoi".encode(), ngay - 0.1),
        "tieng": _tep(d / "cache" / "audio" / "a.wav", b"wav", ngay),
        "nhac": _tep(d / "nhac-nen.mp3", b"mp3", ngay),
        "canh_bao": _tep(d / "workspace.json", b"{}", 0.1),
    }


def test_du_an_nghi_hon_mot_ngay_chi_giu_ban_cuoi(ws) -> None:
    """Chủ duyệt 12/12/2026: cảnh thô, bản nháp, âm thanh tạm chỉ giữ 1 ngày; bản cuối giữ 3 ngày."""
    root, conn, home = ws
    a, b = _du_an(home, "ND-03 Flow"), _du_an(home, "ND-04 Flow")
    ban_sao = _tep(root / "thanh-pham" / "261214-01" / "final.mp4", b"ND-04 Flow-cuoi", 1.4)
    kq = _chay(root, conn, home)
    for d in (a, b):
        assert not d["canh"].exists() and not d["nhap"].exists() and not d["tieng"].exists()
        assert d["nhac"].exists() and d["canh_bao"].exists()  # nhạc nguồn và tệp dự án không đụng
    assert a["cuoi"].exists()  # chưa có bản sao trong thư mục công ty: giữ đủ 3 ngày
    assert not b["cuoi"].exists() and ban_sao.exists()  # có bản y hệt trong công ty: bỏ bản ngoài
    assert kq["so_xoa"] == 7


def test_du_an_nghi_thuoc_phieu_mo_hoac_bai_chua_len_thi_giu_nguyen(ws) -> None:
    root, conn, home = ws
    cha, anh_em, hen, bo = (_du_an(home, t) for t in ("REEL-A", "REEL-B", "REEL-C", "REEL-D"))
    # 261223-05 đang mở; phiếu con 05a đã xong vẫn cùng mã gốc, cảnh của nó đang chờ chủ duyệt.
    _tep(root / "tasks" / "261223-05.md", "Dự án reel-a".encode(), 1)
    _tep(root / "thanh-pham" / "261223-05a" / "c01.json", '{"du_an": "REEL-B"}'.encode(), 1)
    rel = {m: f"campaigns/tuan-{TUAN_NAY}/{m}/v.mp4" for m in ("T1221-01", "T1221-02")}
    _tep(root / rel["T1221-01"], b"REEL-C-cuoi", 1)
    _tep(root / rel["T1221-02"], b"REEL-D-cuoi", 1)
    _lo(root, TUAN_NAY, [_bai(m, "2026-12-26T20:00:00+07:00", [r]) for m, r in rel.items()])
    so_duyet.record(conn, ma_bai="T1221-02", ma_bam="x", hanh_dong="bo", ghi_chu="", giay_xem=0,
                    da_xac_nhan_gia=False, nguon="web", now=NOW)
    kq = _chay(root, conn, home)
    for d in (cha, anh_em, hen):
        assert all(p.exists() for p in d.values())
    assert not bo["canh"].exists()  # chủ đã bỏ bài: không còn gì phải giữ
    assert sum("phiếu đang mở" in g["ly_do"] for g in kq["giu"]) == 2


def test_bai_da_hen_thi_don_ban_nhap_ngay_ca_khi_phieu_con_mo(ws) -> None:
    """Chủ duyệt 12/12/2026: video đã lên lịch Facebook thì cảnh thô, bản nháp không cần nữa; chỉ chừa bản đã hẹn."""
    root, conn, home = ws
    hen, sua, chua = (_du_an(home, t, 0.3) for t in ("REEL-A", "REEL-B", "REEL-C"))  # đều mới làm trong ngày
    _tep(root / "tasks" / "261223-05.md", b"REEL-A REEL-B REEL-C", 1)  # phiếu đang mở
    rel = {m: f"campaigns/tuan-{TUAN_NAY}/{m}/v.mp4" for m in ("T1221-01", "T1221-02", "T1221-03")}
    for (m, r), ten in zip(rel.items(), ("REEL-A", "REEL-B", "REEL-C")):
        _tep(root / r, f"{ten}-cuoi".encode(), 0.2)
    _lo(root, TUAN_NAY, [_bai(m, "2026-12-26T20:00:00+07:00", [r]) for m, r in rel.items()])
    for m in ("T1221-01", "T1221-02"):
        so_duyet.ghi_dang(conn, ma_bai=m, ma_bam="x", trang_thai="da_hen", gio_dang="2026-12-26T20:00")
    conn.execute("UPDATE fanpage_post_log SET luc = ?", ((NOW - timedelta(days=0.1)).isoformat(),))
    conn.commit()
    _tep(home / "Desktop" / "All1 VideoFlow" / "REEL-B" / "xuat" / "v3.mp4", b"sua lai", 0.05)  # mới hơn lúc hẹn
    _chay(root, conn, home)
    assert hen["cuoi"].exists() and not hen["canh"].exists() and not hen["nhap"].exists() and not hen["tieng"].exists()
    assert hen["nhac"].exists() and hen["canh_bao"].exists() and (root / rel["T1221-01"]).exists()
    assert all(p.exists() for p in sua.values())  # đang sửa lại
    assert all(p.exists() for p in chua.values())  # chưa hẹn


def test_cau_hinh_doi_thu_muc_video_ngoai(ws) -> None:
    root, conn, home = ws
    (root / "cau-hinh").mkdir()
    (root / "cau-hinh" / "don-dep.json").write_text(json.dumps({"thu_muc_video_ngoai": ["Videos/Flow"]}), encoding="utf-8")
    khac = _tep(home / "Videos" / "Flow" / "a.mp4", b"a", 5)
    mac_dinh = _tep(home / "Desktop" / "All1 VideoFlow" / "b.mp4", b"b", 5)
    _chay(root, conn, home)
    assert not khac.exists() and mac_dinh.exists()


def test_ban_chep_hoi_thoai_giu_ban_moi_nhat_moi_phien(ws) -> None:
    root, conn, home = ws
    kho = root / ".claude" / "state" / "transcript_archives"
    a1 = _tep(kho / "aaa_20261220_010000_auto.jsonl", b"1", 4)
    a2 = _tep(kho / "aaa_20261221_010000_auto.jsonl", b"12", 3)
    a3 = _tep(kho / "aaa_20261222_010000_manual.jsonl", b"123", 2)
    b1 = _tep(kho / "bbb_20261201_010000_auto.jsonl", b"x", 20)
    _chay(root, conn, home)
    assert [p.exists() for p in (a1, a2, a3, b1)] == [False, False, True, True]


def test_ban_luu_nang_cap_giu_3_ban_moi_nhat_va_nhat_ky_14_ngay(ws) -> None:
    root, conn, home = ws
    ds = []
    for i, ten in enumerate(["truoc-nang-cap-261201", "truoc-nang-cap-261205", "truoc-nang-cap-261210",
                             "truoc-nang-cap-261220", "truoc-nang-cap-261220-phieu-101010"]):
        d = root / "luu-tru" / ten
        _tep(d / "ops" / "a.md", b"a", 1)
        _tuoi(d, 30 - i)
        ds.append(d)
    khac = root / "luu-tru" / "backup-db"
    _tep(khac / "x.db", b"db", 60)
    cu = _tep(root / "nhat-ky" / "runtime" / "core.out.log.20261201.bak", b"log", 20)
    moi = _tep(root / "nhat-ky" / "runtime" / "core.out.log.20261222.bak", b"log", 2)
    _chay(root, conn, home)
    assert [d.exists() for d in ds] == [False, False, True, True, True]
    assert khac.exists() and not cu.exists() and moi.exists()


def test_buoc_vong_tuan_moi_ngay_mot_lan_va_bao_o_day(ws, monkeypatch) -> None:
    root, conn, home = ws
    monkeypatch.setattr(Path, "home", lambda: home)
    tin: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (tin.append(text) or True))
    monkeypatch.setattr(shutil, "disk_usage", lambda p: shutil._ntuple_diskusage(100 * 2**30, 95 * 2**30, 5 * 2**30))
    _tep(root / "thanh-pham" / "261214-01" / "nhap.mp4", b"nhap", 5)
    kq = vong_tuan.chay(root, "don-dep", NOW, conn=conn)
    assert kq["da_gui"] is True and kq["o_trong_gb"] == 5.0
    assert len(tin) == 1 and "5.0 GB" in tin[0]
    assert vong_tuan.chay(root, "don-dep", NOW + timedelta(hours=1), conn=conn)["ly_do"] == "đã dọn hôm nay"
    assert len(tin) == 1


def test_cli_don_dep_thu(ws, capsys, monkeypatch) -> None:
    from ai_office.cli import main

    root, conn, home = ws
    monkeypatch.setattr(Path, "home", lambda: home)  # không đụng thư mục video thật của máy
    cu = _tep(root / "thanh-pham" / "261214-01" / "nhap.mp4", b"nhap", 30)
    assert main(["don-dep", "--thu", "--root", str(root)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["thu"] is True and out["so_xoa"] == 1 and cu.exists()


def test_ban_luu_nang_cap_khong_chep_kho_hoi_thoai(tmp_path) -> None:
    from ai_office import workspace_upgrade

    _tep(tmp_path / ".claude" / "state" / "transcript_archives" / "a_1_2_auto.jsonl", b"x" * 100, 0)
    _tep(tmp_path / ".claude" / "agents" / "ceo.md", b"ceo", 0)
    d = workspace_upgrade._create_backup_dir(tmp_path, dt.datetime(2026, 12, 24, 3, 0))
    assert (d / ".claude" / "agents" / "ceo.md").is_file()
    assert not (d / ".claude" / "state" / "transcript_archives").exists()


def test_lich_windows_co_tac_vu_don_dep() -> None:
    text = (REPO / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8")
    assert "-Name 'DonDep' -Buoc 'don-dep'" in text and "-At '03:30'" in text


def test_don_temp_xoa_muc_cu_giu_muc_moi_va_xet_tung_phien_claude(ws, temp_gia) -> None:
    root, conn, home = ws
    cu = _tep(temp_gia / "pytest-of-x" / "pytest-1" / "a.db", b"a" * 10, 10)
    _tuoi(temp_gia / "pytest-of-x" / "pytest-1", 10)
    _tuoi(temp_gia / "pytest-of-x", 10)
    con_dung = _tep(temp_gia / "node-cache" / "old.bin", b"o", 30)
    _tep(temp_gia / "node-cache" / "moi.bin", b"m", 1)  # còn tệp mới: giữ cả thư mục
    tep_cu = _tep(temp_gia / "abc.tmp", b"t", 9)
    phien_cu = _tep(temp_gia / "claude" / "s" / "111" / "scratchpad" / "x.py", b"x", 12)
    for d in (phien_cu.parent, phien_cu.parent.parent):
        _tuoi(d, 12)
    phien_moi = _tep(temp_gia / "claude" / "s" / "222" / "scratchpad" / "y.py", b"y", 0.5)
    kq = _chay(root, conn, home)
    assert not (temp_gia / "pytest-of-x").exists() and not tep_cu.exists()
    assert con_dung.exists() and phien_moi.exists()
    assert not (temp_gia / "claude" / "s" / "111").exists() and (temp_gia / "claude" / "s").is_dir()
    assert sum(1 for x in kq["xoa"] if "tệp tạm" in x["ly_do"]) == 3


def test_don_temp_che_do_thu_khong_xoa(ws, temp_gia) -> None:
    root, conn, home = ws
    tep_cu = _tep(temp_gia / "abc.tmp", b"t", 9)
    kq = don_dep.don_dep(root, conn, NOW, thu=True, home=home)
    assert tep_cu.exists() and kq["so_xoa"] == 1
