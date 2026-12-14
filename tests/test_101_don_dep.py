"""Dọn ổ đĩa mỗi đêm: video theo số phận của bài (chủ chốt 14/12/2026), bản chép hội thoại, bản lưu nâng cấp, thư mục tạm."""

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
from ai_office.bai_tuan import VN_TZ, content_hash, content_hash_hien_thi, load_week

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


def _bo(root: Path, conn: sqlite3.Connection, ma: str, luc: datetime = NOW) -> None:
    b = next(x for x in load_week(root, dt.date.fromisoformat(TUAN_NAY)) if x.ma_bai == ma)
    so_duyet.record(conn, ma_bai=ma, ma_bam=content_hash(root, b), hanh_dong="bo", ghi_chu="", giay_xem=0,
                    da_xac_nhan_gia=False, nguon="web", now=luc)


def _hen(conn: sqlite3.Connection, ma: str, trang_thai: str = "da_hen", link: str = "", truoc_ngay: float = 0.0) -> None:
    so_duyet.ghi_dang(conn, ma_bai=ma, ma_bam="x", trang_thai=trang_thai, gio_dang="2026-12-26T20:00", link=link)
    conn.execute("UPDATE fanpage_post_log SET luc = ? WHERE id = (SELECT MAX(id) FROM fanpage_post_log)",
                 ((NOW - timedelta(days=truoc_ngay)).isoformat(),))
    conn.commit()


def _bai_reel(root: Path, *ma_va_ten: tuple[str, str, bytes], gio: str = "2026-12-26T20:00:00+07:00", ngay: float = 1) -> list[Path]:
    posts, ra = [], []
    for ma, ten, noi_dung in ma_va_ten:
        rel = f"campaigns/tuan-{TUAN_NAY}/{ma}/{ten}"
        ra.append(_tep(root / rel, noi_dung, ngay))
        posts.append(_bai(ma, gio, [rel]))
    _lo(root, TUAN_NAY, posts)
    return ra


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
    moi = _tep(root / "thanh-pham" / "261214-01" / "final.mp4", b"final", 0.5)
    dang_lam = _tep(root / "thanh-pham" / "261223-05" / "canh1.mp4", b"canh1", 6)
    gui_chu = _tep(root / "thanh-pham" / "tep-gui-chu" / "q.mp4", b"q", 4)
    anh = _tep(root / "thanh-pham" / "261214-01" / "anh.png", b"png", 30)
    kq = _chay(root, conn, home)
    assert not cu.exists() and not gui_chu.exists()
    assert moi.exists() and dang_lam.exists() and anh.exists()  # chỉ đụng video
    assert kq["so_xoa"] == 2 and kq["thu"] is False
    so = (root / "nhat-ky" / "don-dep" / "2026-12-24.md").read_text(encoding="utf-8")
    assert "nhap.mp4" in so and "phiếu 261214-01 đã đóng" in so and "video cũ hơn 3 ngày" in so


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
    ban_sao = _tep(root / "thanh-pham" / "261223-05" / "final.mp4", b"ND-04 Flow-cuoi", 1.4)  # phiếu còn mở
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
    _bo(root, conn, "T1221-02")
    kq = _chay(root, conn, home)
    for d in (cha, anh_em, hen):
        assert all(p.exists() for p in d.values())
    assert not bo["canh"].exists() and not bo["cuoi"].exists()  # chủ đã bỏ bài: không còn gì phải giữ
    assert not (root / rel["T1221-02"]).exists()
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
    assert not any(hen[k].exists() for k in ("cuoi", "canh", "nhap", "tieng"))  # đã có đúng một bản trong lô bài
    assert hen["nhac"].exists() and hen["canh_bao"].exists() and (root / rel["T1221-01"]).exists()
    assert all(p.exists() for p in sua.values())  # đang sửa lại
    assert all(p.exists() for p in chua.values())  # chưa hẹn


@pytest.mark.parametrize(
    ("ten", "goc"),
    [
        ("reel-1612.mp4", "reel-1612"), ("reel-1912-v2.mp4", "reel-1912"), ("58b8a6d3-reel-1812-ghep-thu.mp4", "reel-1812"),
        ("84abe463-reel-1612-ghep-thu-2.mp4", "reel-1612"), ("1ca04259-reel-1612-c02-c03.mp4", "reel-1612"),
        ("reel-2012-3canh.mp4", "reel-2012"), ("nd03-v4.mp4", "nd03"),
        ("final-v2.mp4", ""), ("final.mp4", ""), ("video.mp4", ""), ("canh1-thu.mp4", "canh1"),
    ],
)
def test_ten_goc_cua_ban_nhap(ten: str, goc: str) -> None:
    assert don_dep._goc_ten(ten) == goc


def test_da_len_co_link_thi_xoa_ngay_dem_do(ws) -> None:
    """Chủ chốt 14/12/2026: trước đó còn giữ 3 ngày, và giữ mọi bài của tuần đang hiện."""
    root, conn, home = ws
    (tep,) = _bai_reel(root, ("T1221-01", "nd03-v4.mp4", b"len"), gio="2026-12-23T20:00:00+07:00", ngay=0.6)
    gui = _tep(root / "thanh-pham" / "tep-gui-chu" / "00acb954-nd03-v4.mp4", b"len", 0.6)
    nhap = _tep(root / "thanh-pham" / "tep-gui-chu" / "11acb954-nd03-v2.mp4", b"nhap", 0.9)
    _hen(conn, "T1221-01", "da_len", "https://fb.com/1", 0.2)
    b = load_week(root, dt.date.fromisoformat(TUAN_NAY))[0]
    truoc = content_hash(root, b)
    _chay(root, conn, home)
    assert not tep.exists() and not gui.exists() and not nhap.exists()
    assert "https://fb.com/1" in (tep.parent / "nd03-v4.mp4.da-dang.md").read_text(encoding="utf-8")
    assert content_hash(root, b) == truoc == content_hash_hien_thi(root, b)


def test_bai_da_bo_xoa_ngay_va_khong_bat_lai_thanh_cho_duyet(ws) -> None:
    root, conn, home = ws
    (tep,) = _bai_reel(root, ("T1221-01", "final-v2.mp4", b"bo"), ngay=0.1)
    ban_sao = _tep(root / "thanh-pham" / "261214-01" / "kb" / "final-v2.mp4", b"bo", 0.1)
    _bo(root, conn, "T1221-01")
    _chay(root, conn, home)
    assert not tep.exists() and not ban_sao.exists()
    assert so_duyet.bai_cho(conn, root, NOW) == []  # mất tệp mà đổi mã thì bài bật lại chờ duyệt, bot lại nhắn chủ
    # Lô tuần có bài đã bỏ không bị coi là lô hỏng.
    assert vong_tuan._lo_hop_le(root, dt.date.fromisoformat(TUAN_NAY), conn) == ([], "")


def test_bai_bi_bo_nhung_facebook_con_hen_thi_giu(ws) -> None:
    root, conn, home = ws
    (tep,) = _bai_reel(root, ("T1221-01", "reel-1.mp4", b"x"))
    _hen(conn, "T1221-01")
    _bo(root, conn, "T1221-01")
    _chay(root, conn, home)
    assert tep.exists()
    _hen(conn, "T1221-01", "go_khoi_lich")
    _chay(root, conn, home)
    assert not tep.exists()


def test_bai_bo_roi_sua_lai_la_bai_moi(ws) -> None:
    root, conn, home = ws
    (tep,) = _bai_reel(root, ("T1221-01", "reel-1.mp4", b"x"))
    _bo(root, conn, "T1221-01")
    tep.write_bytes(b"ban moi")
    _chay(root, conn, home)
    assert tep.exists()


def test_bai_da_hen_chi_giu_ban_se_dang(ws) -> None:
    root, conn, home = ws
    (dang,) = _bai_reel(root, ("T1221-01", "reel-1912-v2.mp4", b"dung"))
    gui = root / "thanh-pham" / "tep-gui-chu"
    thua = [
        _tep(gui / "8d146a28-reel-1912-v2.mp4", b"dung", 1), _tep(gui / "24784e8b-reel-1912-c01.mp4", b"c01", 1),
        _tep(gui / "c2e3982d-reel-1912-ghep-thu.mp4", b"ghep", 1), _tep(root / "thanh-pham" / "261223-05" / "reel-1912.mp4", b"v1", 1),
    ]
    sua = _tep(gui / "ffffffff-reel-1912-v3.mp4", b"v3", 0.1)  # làm sau lúc hẹn: đang sửa
    khac = _tep(gui / "eeeeeeee-reel-2012-c01.mp4", b"khac", 1)  # bài khác, chưa có trong lô
    _hen(conn, "T1221-01", truoc_ngay=0.5)
    _chay(root, conn, home)
    assert dang.exists() and not any(f.exists() for f in thua)
    assert sua.exists() and khac.exists()


def test_bai_chua_hen_giu_ca_ban_sao_va_ban_nhap(ws) -> None:
    root, conn, home = ws
    cu, moi = _bai_reel(root, ("T1221-01", "reel-1812.mp4", b"sai chu"), ("T1221-02", "reel-1812-v3.mp4", b"dung chu"), ngay=5)
    ghep = _tep(root / "thanh-pham" / "tep-gui-chu" / "58b8a6d3-reel-1812-ghep-thu.mp4", b"ghep", 5)
    sao = _tep(root / "thanh-pham" / "261214-01" / "reel-1812-v3.mp4", b"dung chu", 5)
    _hen(conn, "T1221-01")  # bản cũ đã hẹn, bản thay thế còn chờ
    _chay(root, conn, home)
    assert all(f.exists() for f in (cu, moi, ghep, sao))


def test_hai_bai_dung_chung_mot_video_mot_bai_bo_thi_giu(ws) -> None:
    root, conn, home = ws
    a, b = _bai_reel(root, ("T1221-01", "reel-1.mp4", b"chung"), ("T1221-02", "reel-1.mp4", b"chung"), ngay=5)
    _bo(root, conn, "T1221-01")
    _hen(conn, "T1221-02", truoc_ngay=0)
    _chay(root, conn, home)
    assert b.exists() and not a.exists()


def test_video_thu_cho_phieu_dong_va_cau_hoi_dang_mo(ws) -> None:
    root, conn, home = ws
    conn.execute("CREATE TABLE office_questions (status TEXT, attachments_json TEXT)")
    hoi = _tep(root / "thanh-pham" / "tep-gui-chu" / "a.mp4", b"hoi", 9)
    conn.execute("INSERT INTO office_questions VALUES ('cho_web', ?)",
                 (json.dumps({"tep": [{"duong_dan": "thanh-pham/tep-gui-chu/a.mp4"}]}),))
    conn.execute("INSERT INTO office_tasks VALUES ('261223-05a', 'done')")
    conn.commit()
    con = _tep(root / "thanh-pham" / "261223-05a" / "thu.mp4", b"con", 9)  # phiếu con xong, phiếu cha 261223-05 còn mở
    xong = _tep(root / "thanh-pham" / "261214-01" / "thu.mp4", b"xong", 1.1)
    vua = _tep(root / "thanh-pham" / "261214-01" / "vua.mp4", b"vua", 0.4)
    _chay(root, conn, home)
    assert hoi.exists() and con.exists() and vua.exists() and not xong.exists()


def _phieu(conn: sqlite3.Connection, ma: str, trang_thai: str, ket_qua: str = "") -> None:
    cot = {r[1] for r in conn.execute("PRAGMA table_info(office_tasks)")}
    for c in {"title", "draft_output"} - cot:
        conn.execute(f"ALTER TABLE office_tasks ADD COLUMN {c} TEXT")
    conn.execute("INSERT INTO office_tasks (task_code, status, title, draft_output) VALUES (?, ?, ?, ?)",
                 (ma, trang_thai, f"Việc {ma}", ket_qua))
    conn.commit()


def test_video_da_duyet_chua_dang_thi_giu(ws) -> None:
    """all1 14/12/2026: reel "Báo giá lúc nửa đêm" chủ duyệt, phiếu đóng, chưa đăng; đợt dọn xoá mất cả hai bản."""
    root, conn, home = ws
    _phieu(conn, "261211-12", "done", "Bản xem: thanh-pham/261211-12/final-bao-gia.mp4 (21,2 giây). Chưa đăng.")
    _phieu(conn, "261211-12e", "done", "Cảnh thử: canh1-thu.mp4")
    _phieu(conn, "261211-12b", "cancelled", "thanh-pham/261211-12b/final.mp4")
    d = root / "thanh-pham" / "261211-12"
    duyet = _tep(d / "final-bao-gia.mp4", b"bao gia", 40)
    cu, thu = _tep(d / "final.mp4", b"ban cu", 40), _tep(d / "canh1-thu.mp4", b"canh", 40)
    huy = _tep(root / "thanh-pham" / "261211-12b" / "final.mp4", b"huy", 40)
    flow = _tep(home / "Desktop" / "All1 VideoFlow" / "ND-09 nua dem" / "xuat" / "final-bao-gia.mp4", b"bao gia", 40)
    gui = _tep(root / "thanh-pham" / "tep-gui-chu" / "1234abcd-final-bao-gia.mp4", b"bao gia", 40)
    kq = _chay(root, conn, home)
    assert duyet.exists() and not any(f.exists() for f in (cu, thu, huy, flow, gui))
    assert any("đã duyệt (phiếu 261211-12)" in g["ly_do"] for g in kq["giu"])
    _chay(root, conn, home)
    assert duyet.exists()


def test_video_da_duyet_chi_co_trong_du_an_ngoai_cung_giu(ws) -> None:
    root, conn, home = ws
    _phieu(conn, "261211-12", "done", r"C:\Users\A\Desktop\All1 VideoFlow\ND-09 nua dem\xuat\final-bao-gia.mp4")
    d = home / "Desktop" / "All1 VideoFlow" / "ND-09 nua dem"
    duyet, canh = _tep(d / "xuat" / "final-bao-gia.mp4", b"bao gia", 40), _tep(d / "flow-downloads" / "c01.mp4", b"c", 40)
    moi_hon = _tep(d / "xuat" / "thu-nhac.mp4", b"thu", 39)
    _chay(root, conn, home)
    assert duyet.exists() and not canh.exists() and not moi_hon.exists()


def test_ket_qua_khong_neu_ten_thi_giu_ban_moi_nhat_khong_phai_nhap(ws) -> None:
    root, conn, home = ws
    _phieu(conn, "261211-12", "done", "Xong, đã gửi chủ xem.")
    d = root / "thanh-pham" / "261211-12"
    cu, moi, thu = _tep(d / "v1.mp4", b"1", 9), _tep(d / "v2.mp4", b"2", 8), _tep(d / "reel-ghep-thu.mp4", b"3", 7)
    _chay(root, conn, home)
    assert moi.exists() and not cu.exists() and not thu.exists()


def test_nhieu_phien_ban_da_duyet_chi_giu_ban_moi_nhat(ws) -> None:
    root, conn, home = ws
    _phieu(conn, "261211-12", "done", "final.mp4")
    _phieu(conn, "261211-12a", "done", "final-v2.mp4")
    _phieu(conn, "261211-12c", "done", "final-v10.mp4, final-bao-gia.mp4")
    d = root / "thanh-pham" / "261211-12"
    v1, v2, v10, khac = (_tep(d / t, t.encode(), 9) for t in ("final.mp4", "final-v2.mp4", "final-v10.mp4", "final-bao-gia.mp4"))
    _chay(root, conn, home)
    assert v10.exists() and khac.exists() and not v1.exists() and not v2.exists()


def test_ban_duyet_cu_cua_bai_da_hen_thi_don_ban_lam_sau_thi_giu(ws) -> None:
    root, conn, home = ws
    _phieu(conn, "261211-12", "done", "nd05-v2.mp4")
    _phieu(conn, "261211-14", "done", "nd05-v5.mp4")
    cu = _tep(root / "thanh-pham" / "261211-12" / "nd05-v2.mp4", b"v2", 9)
    sau = _tep(root / "thanh-pham" / "261211-14" / "nd05-v5.mp4", b"v5", 1.5)
    _bai_reel(root, ("T1221-01", "nd05-v4.mp4", b"v4"))
    _hen(conn, "T1221-01", truoc_ngay=2)
    _chay(root, conn, home)
    assert sau.exists() and not cu.exists()


def test_video_da_duyet_dang_xong_thi_xoa_chu_bo_thi_xoa(ws) -> None:
    from ai_office.video_da_duyet import ghi_bo

    root, conn, home = ws
    _phieu(conn, "261211-12", "done", "reel-a.mp4, reel-b.mp4")
    d = root / "thanh-pham" / "261211-12"
    a, b = _tep(d / "reel-a.mp4", b"A", 9), _tep(d / "reel-b.mp4", b"B", 9)
    (lo,) = _bai_reel(root, ("T1221-01", "reel-a.mp4", b"A"), gio="2026-12-23T20:00:00+07:00")
    _hen(conn, "T1221-01", "da_len", "https://fb.com/1")
    _chay(root, conn, home)
    assert not a.exists() and not lo.exists() and b.exists()
    sot = _tep(d / "reel-a.mp4", b"A", 9)  # bản sao còn sót của bài đã đăng, video trong lô đã dọn
    sha = don_dep._sha_tep(b)
    ghi_bo(conn, sha, "x", True, NOW)
    ghi_bo(conn, sha, "x", False, NOW)  # đổi ý
    _chay(root, conn, home)
    assert b.exists() and not sot.exists()
    ghi_bo(conn, sha, "x", True, NOW)
    _chay(root, conn, home)
    assert not b.exists()


@pytest.mark.parametrize(
    ("ten", "nhap"),
    [("canh1-thu.mp4", True), ("reel-1612-c02-c03.mp4", True), ("reel-1612-ghep-thu-2.mp4", True), ("reel-1912-3canh.mp4", True),
     ("nd09-tho.mp4", True), ("nhap.mp4", True), ("final-bao-gia.mp4", False), ("reel-1812-v3.mp4", False),
     ("thuc-don-tet.mp4", False), ("canh-tranh.mp4", True), ("final.mp4", False)],
)
def test_nhan_ra_ban_nhap(ten: str, nhap: bool) -> None:
    from ai_office.video_da_duyet import la_ban_nhap

    assert la_ban_nhap(ten) is nhap


def test_thu_muc_cat_rieng_giu_toi_khi_moi_bai_len(ws) -> None:
    root, conn, home = ws
    _bai_reel(root, ("T1221-01", "reel-1.mp4", b"1"), ("T1221-02", "reel-2.mp4", b"2"))
    cat = _tep(root / "luu-tru" / "canh-goc" / "REEL-1" / "c01.mp4", b"goc", 9)
    khac = _tep(root / "luu-tru" / "khac" / "x.mp4", b"x", 9)
    (root / "cau-hinh").mkdir()
    (root / "cau-hinh" / "don-dep.json").write_text(json.dumps({"giu_toi_khi_len": {
        "luu-tru/canh-goc": ["T1221-01", "T1221-02"], "luu-tru": ["T1221-01"], "thanh-pham": ["T1221-01"], "../ngoai": ["T1221-01"],
    }}), encoding="utf-8")
    _hen(conn, "T1221-01", "da_len", "https://fb.com/1")
    _chay(root, conn, home)
    assert cat.exists()
    _bo(root, conn, "T1221-02")
    _chay(root, conn, home)
    assert not cat.exists() and khac.exists() and (root / "thanh-pham").exists() is False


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
