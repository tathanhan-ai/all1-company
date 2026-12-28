"""Task 6: vòng tuần, người gác và lịch Windows của fanpage."""

from __future__ import annotations

import hashlib
import json
import sqlite3
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import bai_tuan, dang_bai_cong_cu, den_trang_thai, so_duyet, thong_bao, vong_tuan
from ai_office.bai_tuan import VN_TZ, content_hash, load_week
from ai_office.den_trang_thai import tinh_den
from ai_office.luot_hen_gio import doc_luot
from ai_office.so_duyet import ghi_dang, record, set_paused

REPO = Path(__file__).resolve().parents[1]
TUAN = "2026-12-14"  # Thứ Hai thật
NOW = datetime(2026, 12, 15, 10, 0, tzinfo=VN_TZ)  # Thứ Ba
DUYET = NOW - timedelta(minutes=30)


def _vn(y, m, d, h=0, mi=0):
    return datetime(y, m, d, h, mi, tzinfo=VN_TZ)


class Gui:
    """Telegram giả: ghi lại tin cho chủ và tin cho người cài đặt."""

    def __init__(self):
        self.chu: list[tuple[str, str | None]] = []
        self.ky_thuat: list[str] = []


@pytest.fixture()
def gui(monkeypatch):
    g = Gui()
    monkeypatch.setattr(thong_bao, "gui_chu", lambda text, the=None, **k: (g.chu.append((text, the)) or True))
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (g.ky_thuat.append(text) or True))
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": True, "seconds_since_seen": 5})
    return g


def _bai(ma, gio, chu_thich=None, mau="xanh", tep=None, tuan=TUAN):
    return {
        "ma_bai": ma,
        "gio_dang": gio,
        "loai": "anh-san-pham",
        "mau": mau,
        "vi_sao": "Chuyện thường ngày",
        "chu_thich": chu_thich or f"Nội dung bài {ma}.",
        "tep": tep if tep is not None else [f"campaigns/tuan-{tuan}/{ma}/anh-1.jpg"],
        "co_ai": False,
        "co_nguoi_ai": False,
        "ma_phieu": "261212-03",
    }


def _ws(tmp_path: Path, posts, tuan=TUAN, tao_tep=True) -> Path:
    ws = tmp_path / "ws"
    d = ws / "campaigns" / f"tuan-{tuan}"
    d.mkdir(parents=True, exist_ok=True)
    (d / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")
    if tao_tep:
        for p in posts:
            for rel in p["tep"]:
                f = ws / rel
                f.parent.mkdir(parents=True, exist_ok=True)
                f.write_bytes(b"anh-" + p["ma_bai"].encode())
    return ws


def _db(ws: Path) -> sqlite3.Connection:
    (ws / ".memory").mkdir(exist_ok=True)
    return sqlite3.connect(ws / ".memory" / "office_brain.db")


def _dong_y(ws, conn, ma, luc=DUYET):
    for b in load_week(ws, _vn(2026, 12, 14).date()):
        if b.ma_bai == ma:
            record(conn, ma_bai=ma, ma_bam=content_hash(ws, b), hanh_dong="dong_y", now=luc)
            return content_hash(ws, b)
    raise AssertionError(ma)


def _hang_doi(ws: Path) -> list[tuple[str, str, dict]]:
    conn = _db(ws)
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS channel_outbox (id INTEGER PRIMARY KEY, target_role TEXT, event_kind TEXT, content_text TEXT, meta_json TEXT, created_at TEXT, delivered_at TEXT)")
        rows = conn.execute("SELECT event_kind, content_text, meta_json FROM channel_outbox ORDER BY id").fetchall()
    finally:
        conn.close()
    return [(k, t, {a: b for a, b in json.loads(m).items() if a != "event_kind"}) for k, t, m in rows]


def _da_giao(ws: Path) -> None:
    """Mọi lệnh đang chờ coi như đã giao: lệnh hệ thống y hệt còn chờ thì không xếp thêm (`enqueue_web_instruction`)."""
    conn = _db(ws)
    conn.execute("UPDATE channel_outbox SET delivered_at = '2026-12-01T00:00:00+00:00'")
    conn.commit()
    conn.close()


def _chay(ws, buoc, now=NOW):
    return vong_tuan.chay(ws, buoc, now)


def _ba_bai_5(tmp_path, n=2):
    posts = [_bai(f"T1214-0{i + 1}", f"2026-12-17T{19 + i // 3}:{(i % 3) * 20:02d}:00+07:00") for i in range(n)]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    for p in posts:
        _dong_y(ws, conn, p["ma_bai"])
    conn.close()
    return ws, posts


# ---------- hen-gio ----------


def test_hen_gio_hai_bai_roi_chay_lai_khong_trung(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 2)
    kq = _chay(ws, "hen-gio")
    assert kq["buoc"] == "hen-gio" and kq["da_gui"] is True and isinstance(kq["inbox_id"], int)
    luot = doc_luot(ws, NOW)
    assert luot["loai"] == "hen-gio" and [b["ma_bai"] for b in luot["bai"]] == ["T1214-01", "T1214-02"]
    assert luot["het_han"] == NOW + timedelta(hours=2)
    for b in luot["bai"]:  # sha256 trong lượt bằng sha256 tệp trên đĩa
        assert len(b["tep"]) == 1
        t = b["tep"][0]
        assert t["sha256"] == hashlib.sha256((ws / t["duong"]).read_bytes()).hexdigest()
    hd = _hang_doi(ws)
    assert len(hd) == 1
    kind, text, meta = hd[0]
    assert kind == "web_he_thong" and meta == {"vai": "dang-bai", "buoc": "hen-gio"}
    assert "hen-gio-business-suite" in text and "dang_bai_luot" in text
    truoc = (ws / ".memory" / "luot-hen-gio.json").read_text(encoding="utf-8")
    kq2 = _chay(ws, "hen-gio", NOW + timedelta(minutes=30))
    assert kq2["da_gui"] is False and kq2["ly_do"] == "đã xếp" and kq2["inbox_id"] is None
    assert len(_hang_doi(ws)) == 1
    assert (ws / ".memory" / "luot-hen-gio.json").read_text(encoding="utf-8") == truoc


def test_hen_gio_toi_da_bon_bai_som_nhat(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 6)
    assert _chay(ws, "hen-gio")["da_gui"] is True
    luot = doc_luot(ws, NOW)
    assert [b["ma_bai"] for b in luot["bai"]] == [p["ma_bai"] for p in posts[:4]]


def test_hen_gio_dang_tam_dung(tmp_path, gui):
    ws, _ = _ba_bai_5(tmp_path, 2)
    conn = _db(ws)
    set_paused(conn, True, "chủ bấm")
    conn.close()
    kq = _chay(ws, "hen-gio")
    assert kq["da_gui"] is False and kq["ly_do"] == "đang tạm dừng"
    assert not (ws / ".memory" / "luot-hen-gio.json").exists() and _hang_doi(ws) == []


def test_hen_gio_facebook_canh_bao(tmp_path, gui):
    ws, _ = _ba_bai_5(tmp_path, 2)
    (ws / ".memory" / "canh-bao-facebook.json").write_text(
        json.dumps({"luc": NOW.isoformat(), "het_han": (NOW + timedelta(hours=6)).isoformat(), "ly_do": "x"}), encoding="utf-8"
    )
    kq = _chay(ws, "hen-gio")
    assert kq["da_gui"] is False and kq["ly_do"] == "Facebook đang cảnh báo"
    assert not (ws / ".memory" / "luot-hen-gio.json").exists()


def test_hen_gio_doi_chu_thich_sau_khi_duyet_khong_vao_luot(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 2)
    posts[0]["chu_thich"] = "Chú thích đã sửa sau khi duyệt."
    (ws / "campaigns" / f"tuan-{TUAN}" / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")
    assert _chay(ws, "hen-gio")["da_gui"] is True
    assert [b["ma_bai"] for b in doc_luot(ws, NOW)["bai"]] == ["T1214-02"]


def test_hen_gio_loai_bai_co_trang_thai_chan(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 4)
    conn = _db(ws)
    for ma, st in (("T1214-01", "dang_hen"), ("T1214-02", "da_hen"), ("T1214-03", "da_len"), ("T1214-04", "gui_chu_tu_dang")):
        b = next(b for b in load_week(ws, _vn(2026, 12, 14).date()) if b.ma_bai == ma)
        ghi_dang(conn, ma_bai=ma, ma_bam=content_hash(ws, b), trang_thai=st)
    conn.close()
    kq = _chay(ws, "hen-gio")
    assert kq["da_gui"] is False and doc_luot(ws, NOW) is None


def test_hen_gio_dong_loi_khong_chan(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="loi")
    conn.close()
    assert _chay(ws, "hen-gio")["da_gui"] is True


def test_hen_gio_bai_khop_duyet_that_bai_bi_loai(tmp_path, gui, monkeypatch):
    ws, posts = _ba_bai_5(tmp_path, 2)
    that = dang_bai_cong_cu.bai_khop_duyet

    def gia(root, conn, muc, now):
        if muc["ma_bai"] == "T1214-01":
            return None, "giả: không khớp"
        return that(root, conn, muc, now)

    monkeypatch.setattr(dang_bai_cong_cu, "bai_khop_duyet", gia)
    assert _chay(ws, "hen-gio")["da_gui"] is True
    assert [b["ma_bai"] for b in doc_luot(ws, NOW)["bai"]] == ["T1214-02"]


def test_hen_gio_thieu_tep_bi_loai(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 2)
    (ws / posts[0]["tep"][0]).unlink()
    assert _chay(ws, "hen-gio")["da_gui"] is True
    assert [b["ma_bai"] for b in doc_luot(ws, NOW)["bai"]] == ["T1214-02"]


def test_hen_gio_loi_duyet_chua_du_15_phut(tmp_path, gui):
    posts = [_bai("T1214-01", "2026-12-17T19:00:00+07:00"), _bai("T1214-02", "2026-12-17T20:00:00+07:00")]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01", NOW - timedelta(minutes=14))
    _dong_y(ws, conn, "T1214-02", NOW - timedelta(minutes=15))
    conn.close()
    assert _chay(ws, "hen-gio")["da_gui"] is True
    assert [b["ma_bai"] for b in doc_luot(ws, NOW)["bai"]] == ["T1214-02"]


def test_hen_gio_gio_dang_cach_chua_du_30_phut(tmp_path, gui):
    posts = [
        _bai("T1214-01", (NOW + timedelta(minutes=29)).isoformat()),
        _bai("T1214-02", (NOW + timedelta(minutes=30)).isoformat()),
    ]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    for p in posts:
        _dong_y(ws, conn, p["ma_bai"])
    conn.close()
    assert _chay(ws, "hen-gio")["da_gui"] is True
    assert [b["ma_bai"] for b in doc_luot(ws, NOW)["bai"]] == ["T1214-02"]


def test_hen_gio_tuan_sau_cung_vao_luot(tmp_path, gui):
    ws, _ = _ba_bai_5(tmp_path, 1)
    sau = _bai("T1221-01", "2026-12-21T11:30:00+07:00", tuan="2026-12-21")
    _ws(tmp_path, [sau], tuan="2026-12-21")
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 21).date())[0]
    record(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="dong_y", now=DUYET)
    conn.close()
    assert _chay(ws, "hen-gio")["da_gui"] is True
    assert [b["ma_bai"] for b in doc_luot(ws, NOW)["bai"]] == ["T1214-01", "T1221-01"]


def test_hen_gio_tap_bai_doi_thi_xep_lai(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 2)
    assert _chay(ws, "hen-gio")["da_gui"] is True
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="dang_hen")
    conn.close()
    _da_giao(ws)
    kq = _chay(ws, "hen-gio", NOW + timedelta(minutes=30))
    assert kq["da_gui"] is True and len(_hang_doi(ws)) == 2
    assert [b["ma_bai"] for b in doc_luot(ws, NOW + timedelta(minutes=30))["bai"]] == ["T1214-02"]


def test_hen_gio_khong_co_bai_nao(tmp_path, gui):
    ws = _ws(tmp_path, [_bai("T1214-01", "2026-12-17T19:00:00+07:00")])
    kq = _chay(ws, "hen-gio")
    assert kq["da_gui"] is False and not (ws / ".memory" / "luot-hen-gio.json").exists()


# ---------- nhac ----------


def test_nhac_mot_tin_roi_khong_nhac_lai(tmp_path, gui):
    ws = _ws(tmp_path, [_bai("T1214-01", "2026-12-15T19:00:00+07:00"), _bai("T1214-02", "2026-12-15T22:00:00+07:00")])
    now = _vn(2026, 12, 15, 15, 30)
    kq = _chay(ws, "nhac", now)
    assert kq["da_gui"] is True
    assert gui.chu == [("Bài Thứ Ba, 7 giờ tối chưa được anh/chị đồng ý. Nếu chưa bấm, bài này sẽ không đăng.", "tuan-nay")]
    kq2 = _chay(ws, "nhac", now + timedelta(minutes=30))
    assert kq2["da_gui"] is False and len(gui.chu) == 1


def test_nhac_khong_nhac_bai_da_duyet_hoac_da_qua(tmp_path, gui):
    posts = [_bai("T1214-01", "2026-12-15T19:00:00+07:00"), _bai("T1214-02", "2026-12-15T15:00:00+07:00")]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01")
    conn.close()
    assert _chay(ws, "nhac", _vn(2026, 12, 15, 15, 30))["da_gui"] is False
    assert gui.chu == []


# ---------- gac ----------


def test_gac_bao_chu_khi_den_doi_mau_ke_ca_ve_xanh(tmp_path, gui):
    ws = _ws(tmp_path, [_bai("T1214-01", "2026-12-17T19:00:00+07:00")])
    kq = _chay(ws, "gac")
    assert len(gui.chu) == 1 and gui.chu[0][1] == "tuan-nay" and gui.chu[0][0].startswith("Cần anh/chị")
    assert kq["da_gui"] is True
    assert _chay(ws, "gac", NOW + timedelta(minutes=30))["da_gui"] is False and len(gui.chu) == 1
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01")
    conn.close()
    _chay(ws, "gac", NOW + timedelta(minutes=60))
    assert len(gui.chu) == 2 and gui.chu[1][0].startswith("Mọi thứ ổn") and gui.chu[1][1] == "tuan-nay"
    assert json.loads((ws / ".memory" / "vong-tuan.json").read_text(encoding="utf-8"))


def test_gac_bao_nguoi_cai_dat_khi_dang_hen_ket(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 2)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=40))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="dang_hen")
    conn.close()
    _chay(ws, "gac")
    assert len(gui.ky_thuat) == 1 and "T1214-01" in gui.ky_thuat[0]
    _chay(ws, "gac", NOW + timedelta(minutes=30))
    assert len(gui.ky_thuat) == 1  # mỗi bài một lần


def test_gac_dang_hen_moi_duoc_15_phut_thi_chua_bao(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=15))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="dang_hen")
    conn.close()
    _chay(ws, "gac")
    assert gui.ky_thuat == []


def test_gac_bao_nguoi_cai_dat_khi_dong_loi_moi_nhat(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=2))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="loi", ghi_chu="hỏng")
    conn.close()
    _chay(ws, "gac")
    assert len(gui.ky_thuat) == 1 and "T1214-01" in gui.ky_thuat[0]


def test_gac_lap_ke_hoach_thieu_gui_lai_mot_lan_roi_bao_nguoi_cai_dat(tmp_path, gui):
    ws = _ws(tmp_path, [_bai("T1214-01", "2026-12-17T19:00:00+07:00")])
    sau_11h = _vn(2026, 12, 18, 11, 30)
    _chay(ws, "gac", sau_11h)  # chưa quá 12:00: chưa làm gì
    assert _hang_doi(ws) == [] and gui.ky_thuat == []
    _chay(ws, "gac", _vn(2026, 12, 18, 12, 30))
    hd = _hang_doi(ws)
    assert len(hd) == 1 and hd[0][2] == {"vai": "ceo", "buoc": "lap-ke-hoach"} and gui.ky_thuat == []
    _chay(ws, "gac", _vn(2026, 12, 18, 13, 0))
    assert len(_hang_doi(ws)) == 1 and len(gui.ky_thuat) == 1 and "lo-bai.json" in gui.ky_thuat[0]
    _chay(ws, "gac", _vn(2026, 12, 18, 13, 30))
    assert len(_hang_doi(ws)) == 1 and len(gui.ky_thuat) == 1


def test_gac_lap_ke_hoach_co_lo_roi_thi_im(tmp_path, gui):
    ws = _ws(tmp_path, [_bai("T1214-01", "2026-12-17T19:00:00+07:00")])
    du = [_bai(f"T1221-0{i}", f"2026-12-2{i}T11:30:00+07:00", tuan="2026-12-21") for i in range(1, 7)]
    _ws(tmp_path, du, tuan="2026-12-21")
    _chay(ws, "gac", _vn(2026, 12, 18, 12, 30))
    assert _hang_doi(ws) == [] and gui.ky_thuat == []


def test_gac_lap_ke_hoach_lo_thieu_bai_thi_goi_bu(tmp_path, gui):
    ws = _ws(tmp_path, [_bai("T1214-01", "2026-12-17T19:00:00+07:00")])
    _ws(tmp_path, [_bai("T1221-01", "2026-12-21T11:30:00+07:00", tuan="2026-12-21")], tuan="2026-12-21")
    _chay(ws, "gac", _vn(2026, 12, 18, 12, 30))
    hd = _hang_doi(ws)
    assert len(hd) == 1 and "1/6 bài" in hd[0][1]


def test_gac_kiem_da_len_sang_thieu_ket_qua(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: _vn(2026, 12, 16, 9, 0))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="da_hen")
    conn.close()
    sang = _vn(2026, 12, 18, 8, 30)  # bài đã tới giờ đăng 17/12 19:00
    assert _chay(ws, "kiem-da-len", sang)["da_gui"] is True
    hd = _hang_doi(ws)
    assert hd[-1][2] == {"vai": "dang-bai", "buoc": "kiem-da-len"} and "T1214-01" in hd[-1][1] and "dang_bai_ghi_so" in hd[-1][1]
    _chay(ws, "gac", _vn(2026, 12, 18, 10, 0))  # chưa đủ 2 giờ
    assert len(_hang_doi(ws)) == 1
    _da_giao(ws)
    _chay(ws, "gac", _vn(2026, 12, 18, 10, 40))
    assert len(_hang_doi(ws)) == 2 and gui.ky_thuat == []
    _chay(ws, "gac", _vn(2026, 12, 18, 11, 10))
    assert len(_hang_doi(ws)) == 2 and len(gui.ky_thuat) == 1
    _chay(ws, "gac", _vn(2026, 12, 18, 11, 40))
    assert len(gui.ky_thuat) == 1


def test_gac_kiem_da_len_du_ket_qua_thi_im(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: _vn(2026, 12, 18, 8, 40))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="da_hen")
    assert _chay(ws, "kiem-da-len", _vn(2026, 12, 18, 8, 30))["da_gui"] is True
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="da_len", link="https://www.facebook.com/x/posts/1")
    conn.close()
    _chay(ws, "gac", _vn(2026, 12, 18, 11, 0))
    assert len(_hang_doi(ws)) == 1 and gui.ky_thuat == []


# ---------- đèn vàng khi bài kẹt ----------


def _ghi_ket(ws, ma, trang_thai, luc, monkeypatch):
    conn = _db(ws)
    b = next(b for b in load_week(ws, _vn(2026, 12, 14).date()) if b.ma_bai == ma)
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: luc)
    ghi_dang(conn, ma_bai=ma, ma_bam=content_hash(ws, b), trang_thai=trang_thai)
    return conn


def test_den_vang_khi_bai_ket(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 2)
    conn = _ghi_ket(ws, "T1214-01", "dang_hen", NOW - timedelta(minutes=45), monkeypatch)
    d = tinh_den(conn, ws, NOW)
    assert d["mau"] == "vang" and d["viec"] is None
    assert d["cau"] == "Bài Thứ Năm, 7 giờ tối chưa chắc đã hẹn giờ, em đã báo người cài đặt"


def test_den_vang_khi_dong_loi_va_xanh_lai_khi_da_hen(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _ghi_ket(ws, "T1214-01", "loi", NOW - timedelta(minutes=2), monkeypatch)
    assert tinh_den(conn, ws, NOW)["mau"] == "vang"
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=1))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="da_hen")
    assert tinh_den(conn, ws, NOW)["mau"] == "xanh"


def test_den_ket_nhuong_cho_tam_dung_va_canh_bao(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _ghi_ket(ws, "T1214-01", "dang_hen", NOW - timedelta(minutes=45), monkeypatch)
    set_paused(conn, True, "chủ bấm")
    assert tinh_den(conn, ws, NOW)["mau"] == "do"
    set_paused(conn, False)
    (ws / ".memory" / "canh-bao-facebook.json").write_text(
        json.dumps({"luc": NOW.isoformat(), "het_han": (NOW + timedelta(hours=6)).isoformat(), "ly_do": "x"}), encoding="utf-8"
    )
    assert tinh_den(conn, ws, NOW)["mau"] == "do"


def test_den_bai_dang_hen_chua_qua_30_phut_chua_vang(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _ghi_ket(ws, "T1214-01", "dang_hen", NOW - timedelta(minutes=10), monkeypatch)
    assert tinh_den(conn, ws, NOW)["mau"] == "xanh"


# ---------- gui-lo ----------


def _lo_tuan_sau(tmp_path, ws=None, n=3, hong=False):
    posts = [_bai(f"T1221-0{i + 1}", f"2026-12-2{1 + i}T11:30:00+07:00", tuan="2026-12-21") for i in range(n)]
    ws2 = _ws(tmp_path, posts, tuan="2026-12-21", tao_tep=not hong)
    return ws2


CHU_NHAT = _vn(2026, 12, 20, 17, 0)


def test_gui_lo_du_bai_gui_chu_mot_lan(tmp_path, gui):
    ws = _lo_tuan_sau(tmp_path)
    kq = _chay(ws, "gui-lo", CHU_NHAT)
    assert kq["da_gui"] is True
    assert gui.chu == [("Tuần 21–27/12 · 3 bài chờ anh/chị xem", "tuan-nay")] and gui.ky_thuat == []
    kq2 = _chay(ws, "gui-lo", CHU_NHAT + timedelta(minutes=5))
    assert kq2["da_gui"] is False and len(gui.chu) == 1


def test_gui_lo_chi_dem_bai_con_cho(tmp_path, gui):
    ws = _lo_tuan_sau(tmp_path)
    conn = _db(ws)
    for b in load_week(ws, _vn(2026, 12, 21).date())[:2]:
        so_duyet.record(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="dong_y", ghi_chu="", giay_xem=9,
                        da_xac_nhan_gia=False, nguon="web", now=CHU_NHAT)
    _chay(ws, "gui-lo", CHU_NHAT)
    assert gui.chu == [("Tuần 21–27/12 · 1 bài chờ anh/chị xem", "tuan-nay")]


def test_gui_lo_thieu_hoac_hong_bao_nguoi_cai_dat(tmp_path, gui):
    ws = tmp_path / "ws"
    ws.mkdir()
    kq = _chay(ws, "gui-lo", CHU_NHAT)
    assert kq["da_gui"] is False and gui.chu == [] and len(gui.ky_thuat) == 1
    ws2 = _lo_tuan_sau(tmp_path / "b", hong=True)  # thiếu tệp
    _chay(ws2, "gui-lo", CHU_NHAT)
    assert gui.chu == [] and len(gui.ky_thuat) == 2
    ws3 = _lo_tuan_sau(tmp_path / "c")
    (ws3 / "campaigns" / "tuan-2026-12-21" / "lo-bai.json").write_text("{hỏng", encoding="utf-8")
    _chay(ws3, "gui-lo", CHU_NHAT)
    assert gui.chu == [] and len(gui.ky_thuat) == 3


def test_gui_lo_lo_rong(tmp_path, gui):
    ws = _ws(tmp_path, [], tuan="2026-12-21")
    _chay(ws, "gui-lo", CHU_NHAT)
    assert gui.chu == [] and len(gui.ky_thuat) == 1


def test_gac_gui_lo_qua_17h30_chua_gui(tmp_path, gui):
    ws = _lo_tuan_sau(tmp_path)
    _chay(ws, "gac", _vn(2026, 12, 20, 17, 40))  # chưa chạy gui-lo: chạy lại một lần
    assert any(t.startswith("Tuần 21") for t, _ in gui.chu)
    assert gui.ky_thuat == []


# ---------- lập kế hoạch, sản xuất, kiểm đã lên ----------


def test_lap_ke_hoach_mot_lenh_tu_chua_moi_ngay(tmp_path, gui):
    ws = tmp_path / "ws"
    ws.mkdir()
    thu_sau = _vn(2026, 12, 18, 7, 0)
    kq = _chay(ws, "lap-ke-hoach", thu_sau)
    assert kq["da_gui"] is True and isinstance(kq["inbox_id"], int)
    (kind, text, meta), = _hang_doi(ws)
    assert kind == "web_he_thong" and meta == {"vai": "ceo", "buoc": "lap-ke-hoach"}
    assert "campaigns/tuan-2026-12-21/lo-bai.json" in text
    for tu in ("vi_sao", "mau", "gio_dang", "6 bài", "Video có sử dụng AI"):
        assert tu in text
    # Chủ duyệt từng bài ở Tuần này: phiếu làm bài không đòi CEO duyệt, không viết đề xuất.
    assert "KHÔNG có requires_ceo_approval" in text and "Tuần này" in text
    kq2 = _chay(ws, "lap-ke-hoach", thu_sau + timedelta(hours=1))
    assert kq2["da_gui"] is False and len(_hang_doi(ws)) == 1
    assert _chay(ws, "lap-ke-hoach", thu_sau + timedelta(days=1))["da_gui"] is True


def test_san_xuat_liet_ke_tep_thieu_va_chi_mot_lan_moi_ngay(tmp_path, gui):
    ws = _lo_tuan_sau(tmp_path, hong=True)
    t = _vn(2026, 12, 19, 7, 0)
    kq = _chay(ws, "san-xuat", t)
    assert kq["da_gui"] is True
    (kind, text, meta), = _hang_doi(ws)
    assert meta == {"vai": "ceo", "buoc": "san-xuat"}
    assert "campaigns/tuan-2026-12-21/T1221-01/anh-1.jpg" in text and "final.mp4" in text and "300 MB" in text
    assert "9,5 MB" not in text and "ban-dang.mp4" not in text
    assert _chay(ws, "san-xuat", t + timedelta(minutes=5))["da_gui"] is False
    assert _chay(ws, "san-xuat", t + timedelta(days=1))["da_gui"] is True


def test_san_xuat_du_tep_thi_khong_gui(tmp_path, gui):
    ws = _lo_tuan_sau(tmp_path)
    kq = _chay(ws, "san-xuat", _vn(2026, 12, 19, 7, 0))
    assert kq["da_gui"] is False and _hang_doi(ws) == []


def test_san_xuat_chua_co_lo_bai(tmp_path, gui):
    ws = tmp_path / "ws"
    ws.mkdir()
    assert _chay(ws, "san-xuat", _vn(2026, 12, 19, 7, 0))["da_gui"] is False


def test_kiem_da_len_khong_co_bai_toi_gio_thi_im(tmp_path, gui, monkeypatch):
    """Lệnh #273 all1 12/12/2026: báo "chưa có bài nào ở trạng thái da_hen" trong khi 4 bài đã hẹn, chỉ là chưa tới giờ."""
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 14).date())[0]  # đăng 17/12 19:00
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: _vn(2026, 12, 16, 9, 0))
    ghi_dang(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), trang_thai="da_hen")
    conn.close()
    kq = _chay(ws, "kiem-da-len", _vn(2026, 12, 17, 18, 0))
    assert kq["da_gui"] is False and "tới giờ đăng" in kq["ly_do"] and _hang_doi(ws) == []
    assert _chay(ws, "kiem-da-len", _vn(2026, 12, 17, 21, 30))["da_gui"] is True  # cùng khung tối, nay đã tới giờ


def test_kiem_da_len_mot_lan_moi_khung_moi_ngay(tmp_path, gui, monkeypatch):
    ws = tmp_path / "ws"
    ws.mkdir()
    monkeypatch.setattr(vong_tuan, "_kiem_cho", lambda *a, **k: [{"ma_bai": "T1214-01", "ma_bam": "x"}])
    s = _vn(2026, 12, 16, 8, 30)
    assert _chay(ws, "kiem-da-len", s)["da_gui"] is True
    assert _chay(ws, "kiem-da-len", s + timedelta(minutes=1))["da_gui"] is False
    for luc in (_vn(2026, 12, 16, 21, 0), _vn(2026, 12, 17, 8, 30)):
        _da_giao(ws)
        assert _chay(ws, "kiem-da-len", luc)["da_gui"] is True
    assert [m for _, _, m in _hang_doi(ws)] == [{"vai": "dang-bai", "buoc": "kiem-da-len"}] * 3


def test_buoc_la_bi_tu_choi(tmp_path):
    with pytest.raises(ValueError):
        vong_tuan.chay(tmp_path, "khong-co", NOW)
    assert vong_tuan.BUOC == (
        "lap-ke-hoach", "san-xuat", "gui-lo", "hen-gio", "kiem-da-len", "nhac", "gac", "tin-khach", "so-lieu-kenh", "pheu-tu-khoa",
        "don-dep",
    )


# ---------- CLI, Windows, skill ----------


def test_cli_vong_tuan_in_json(tmp_path, gui, capsys):
    from ai_office.cli import main

    ws = tmp_path / "ws"
    ws.mkdir()
    assert main(["vong-tuan", "nhac", "--root", str(ws)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["buoc"] == "nhac" and out["da_gui"] is False


@pytest.mark.skipif(sys.platform != "win32", reason="PowerShell")
def test_register_tasks_dry_run_liet_ke_bay_tac_vu_moi():
    script = REPO / "deploy" / "windows-vps" / "register-tasks.ps1"
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(script), "-DryRun"],
        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    for name, buoc in (
        ("AI-Office-Tuan-KeHoach", "lap-ke-hoach"),
        ("AI-Office-Tuan-SanXuat", "san-xuat"),
        ("AI-Office-Tuan-GuiLo", "gui-lo"),
        ("AI-Office-HenGio", "hen-gio"),
        ("AI-Office-KiemDaLen", "kiem-da-len"),
        ("AI-Office-Nhac", "nhac"),
        ("AI-Office-Gac", "gac"),
    ):
        dong = next((d for d in proc.stdout.splitlines() if name in d), None)
        assert dong is not None, f"thiếu {name}:\n{proc.stdout}"
        assert f"vong-tuan {buoc}" in dong, dong
    # Máy quảng cáo (Task 12) nằm cùng danh sách tác vụ nhưng không phải bước vòng tuần.
    assert "AI-Office-Ads" in proc.stdout and "ai_office.quang_cao chay" in proc.stdout


def test_register_tasks_co_weekly_va_daily_repeat30():
    text = (REPO / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    assert "'weekly'" in text and "DaysOfWeek" in text and "'daily-repeat30'" in text


def test_skill_lich_noi_dung_tuan_nhac_lo_bai_json():
    text = (REPO / "templates" / "skills" / "lich-noi-dung-tuan" / "SKILL.md").read_text(encoding="utf-8")
    for tu in ("campaigns/tuan-", "lo-bai.json", "vi_sao", "gio_dang", "mau", "ma_bai", "co_nguoi_ai", "ma_phieu", "Video có sử dụng AI"):
        assert tu in text
    assert "KHÔNG bật `requires_ceo_approval`" in text and "trang Tuần này" in text


# ---------- vòng sửa 1 ----------

import threading  # noqa: E402


def _viet_lo(ws, posts, tuan=TUAN):
    (ws / "campaigns" / f"tuan-{tuan}" / "lo-bai.json").write_text(json.dumps({"bai": posts}, ensure_ascii=False), encoding="utf-8")


def test_c1_gac_cham_chay_cung_hen_gio_khong_lam_mat_ghi_nho(tmp_path, monkeypatch):
    posts = [_bai(f"T1214-0{i}", f"2026-12-17T{18 + i}:00:00+07:00") for i in (1, 2, 3)]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01")
    _dong_y(ws, conn, "T1214-02")
    conn.close()  # bài 03 chưa duyệt: đèn vàng, gac có tin để gửi
    bat_dau, tiep, chu, kt = threading.Event(), threading.Event(), [], []

    def cham(text, the=None, **k):
        bat_dau.set()
        tiep.wait(15)
        chu.append(text)
        return True

    monkeypatch.setattr(thong_bao, "gui_chu", cham)
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda t, **k: (kt.append(t) or True))
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": True, "seconds_since_seen": 5})
    t = threading.Thread(target=lambda: _chay(ws, "gac"))
    t.start()
    try:
        assert bat_dau.wait(15)
        assert _chay(ws, "hen-gio")["da_gui"] is True  # gac đang chờ Telegram, hen-gio ghi nhật ký giữa chừng
    finally:
        tiep.set()
        t.join(30)
    assert chu and json.loads((ws / ".memory" / "vong-tuan.json").read_text(encoding="utf-8")).get("den") == "vang"
    kq = _chay(ws, "hen-gio", NOW + timedelta(minutes=30))
    assert kq["da_gui"] is False and kq["ly_do"] == "đã xếp"
    assert len(_hang_doi(ws)) == 1


def test_c2_ban_cu_da_hen_thi_ban_sua_khong_duoc_hen_them(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b1 = load_week(ws, _vn(2026, 12, 14).date())[0]
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=content_hash(ws, b1), trang_thai="da_hen")
    posts[0]["chu_thich"] = "Bản sửa của chủ."
    _viet_lo(ws, posts)
    ma_bam2 = _dong_y(ws, conn, "T1214-01")
    kq = _chay(ws, "hen-gio")
    assert kq["da_gui"] is False and doc_luot(ws, NOW) is None
    assert len(gui.ky_thuat) == 1 and "T1214-01" in gui.ky_thuat[0] and "gỡ bản cũ" in gui.ky_thuat[0]
    _chay(ws, "hen-gio", NOW + timedelta(minutes=30))
    assert len(gui.ky_thuat) == 1
    # kiem cũng từ chối bản sửa dù đã nằm trong một lượt
    from ai_office.luot_hen_gio import ghi_luot

    b2 = load_week(ws, _vn(2026, 12, 14).date())[0]
    tep = [{"duong": r, "sha256": hashlib.sha256((ws / r).read_bytes()).hexdigest()} for r in b2.tep]
    ghi_luot(ws, loai="hen-gio", bai=[{"ma_bai": "T1214-01", "ma_bam": ma_bam2, "tep": tep}], het_han=NOW + timedelta(hours=1))
    k = dang_bai_cong_cu.dang_bai_kiem(ws, conn, "T1214-01", ma_bam2, now=NOW)
    assert k["duoc_dang"] is False and "da_hen" in k["ly_do"]


def test_moi_gio_mot_bai_go_bai_cu_thi_bai_thay_tu_vao_lich(tmp_path, gui):
    """all1 14/12/2026: bản sửa trùng giờ bản cũ chủ chưa gỡ; máy mở lượt và gửi lệnh hẹn lặp mãi."""
    posts = [_bai(f"T1214-0{i}", "2026-12-17T20:00:00+07:00") for i in (1, 2, 3)]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    bam = {p["ma_bai"]: _dong_y(ws, conn, p["ma_bai"]) for p in posts}
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=bam["T1214-01"], trang_thai="da_hen")
    assert _chay(ws, "hen-gio")["da_gui"] is False and doc_luot(ws, NOW) is None
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=bam["T1214-01"], trang_thai="go_khoi_lich")
    record(conn, ma_bai="T1214-01", ma_bam=bam["T1214-01"], hanh_dong="bo", ghi_chu="", giay_xem=0, da_xac_nhan_gia=False,
           nguon="web", now=NOW)
    assert _chay(ws, "hen-gio", NOW + timedelta(minutes=30))["so_bai"] == 1  # hai bài cùng giờ cũng chỉ một bài vào lượt
    assert [b["ma_bai"] for b in doc_luot(ws, NOW + timedelta(minutes=30))["bai"]] == ["T1214-02"]


def test_c2_go_khoi_lich_roi_duyet_lai_thi_hen_duoc(tmp_path, gui):
    ws, posts = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    b1 = load_week(ws, _vn(2026, 12, 14).date())[0]
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=content_hash(ws, b1), trang_thai="da_hen")
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=content_hash(ws, b1), trang_thai="go_khoi_lich")
    assert _chay(ws, "hen-gio")["da_gui"] is True  # cùng bản đã duyệt, đã gỡ khỏi lịch
    assert gui.ky_thuat == []


def test_i3_lo_hong_khong_lam_sap_hen_gio_va_gac(tmp_path, gui, monkeypatch):
    posts = [_bai("T1221-01", "2026-12-21T11:30:00+07:00", tuan="2026-12-21")]
    ws = _ws(tmp_path, posts, tuan="2026-12-21")
    conn = _db(ws)
    b = load_week(ws, _vn(2026, 12, 21).date())[0]
    record(conn, ma_bai=b.ma_bai, ma_bam=content_hash(ws, b), hanh_dong="dong_y", now=DUYET)
    (ws / "campaigns" / f"tuan-{TUAN}").mkdir(parents=True)
    for hong in ("[1, 2]", json.dumps({"bai": ["x"]}), json.dumps({"bai": [_bai("T1214-01", "2026-12-17T19:00:00+07:00") | {"tep": 5}]})):
        (ws / "campaigns" / f"tuan-{TUAN}" / "lo-bai.json").write_text(hong, encoding="utf-8")
        for buoc in ("hen-gio", "nhac"):
            _chay(ws, buoc)
        assert [x["ma_bai"] for x in doc_luot(ws, NOW)["bai"]] == ["T1221-01"]
        (ws / ".memory" / "luot-hen-gio.json").unlink()
        (ws / ".memory" / "vong-tuan.json").unlink()
    # gac vẫn chạy các phần còn lại: bài kẹt trong sổ vẫn được báo
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=50))
    ghi_dang(conn, ma_bai="T9999-01", ma_bam="x", trang_thai="dang_hen")
    conn.close()
    kq = _chay(ws, "gac")
    assert any("T9999-01" in t for t in gui.ky_thuat) and kq["loi"] == []


def test_i3_mot_phan_gac_hong_thi_phan_khac_van_chay(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=50))
    ghi_dang(conn, ma_bai="T1214-01", ma_bam="x", trang_thai="loi")
    conn.close()

    def hong(*a, **k):
        raise RuntimeError("giả")

    monkeypatch.setattr(vong_tuan, "_gac_den", hong)
    kq = _chay(ws, "gac")
    assert kq["loi"] == ["den: RuntimeError"]
    assert any("T1214-01" in t for t in gui.ky_thuat) and any("RuntimeError" in t for t in gui.ky_thuat)
    n = len(gui.ky_thuat)
    _chay(ws, "gac", NOW + timedelta(minutes=30))
    assert len(gui.ky_thuat) == n  # mỗi việc một lần mỗi ngày


def test_i3_cli_buoc_nem_loi_bao_nguoi_cai_dat_mot_lan_va_thoat_khac_0(tmp_path, gui, monkeypatch, capsys):
    from ai_office.cli import main

    ws = tmp_path / "ws"
    ws.mkdir()

    def hong(*a, **k):
        raise RuntimeError("giả")

    monkeypatch.setattr(vong_tuan, "chay", hong)
    assert main(["vong-tuan", "gac", "--root", str(ws)]) == 1
    assert main(["vong-tuan", "gac", "--root", str(ws)]) == 1
    assert len(gui.ky_thuat) == 1 and "gac" in gui.ky_thuat[0] and "RuntimeError" in gui.ky_thuat[0]
    assert json.loads(capsys.readouterr().out.splitlines()[0])["da_gui"] is False


def _ws_mot_bai_duyet(tmp_path, **kieu):
    p = _bai("T1214-01", "2026-12-17T19:00:00+07:00", **{k: v for k, v in kieu.items() if k == "chu_thich"})
    p["co_ai"] = kieu.get("co_ai", False)
    ws = _ws(tmp_path, [p])
    if kieu.get("lon"):
        with (ws / p["tep"][0]).open("r+b") as f:
            f.truncate(bai_tuan.TEP_TOI_DA + 1)
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01")
    conn.close()
    return ws


@pytest.mark.parametrize("kieu", [{"co_ai": True}, {"lon": True}])
def test_i4_bai_kiem_luon_tu_choi_khong_vao_luot_va_bao_mot_lan(tmp_path, gui, kieu, monkeypatch):
    monkeypatch.setattr(bai_tuan, "TEP_TOI_DA", 4096)  # trần thật 300 MB: hạ xuống cho test nhanh
    ws = _ws_mot_bai_duyet(tmp_path, **kieu)
    for i in range(3):
        kq = _chay(ws, "hen-gio", NOW + timedelta(minutes=30 * i))
        assert kq["da_gui"] is False
    assert doc_luot(ws, NOW) is None and _hang_doi(ws) == []
    assert len(gui.ky_thuat) == 1 and "T1214-01" in gui.ky_thuat[0]


def test_i4_validate_bao_loi_tinh_va_gui_lo_coi_la_lo_hong(tmp_path, gui, monkeypatch):
    from ai_office.bai_tuan import validate

    monkeypatch.setattr(bai_tuan, "TEP_TOI_DA", 4096)  # trần thật 300 MB: hạ xuống cho test nhanh
    ws = _lo_tuan_sau(tmp_path)
    b = load_week(ws, _vn(2026, 12, 21).date())[0]
    with (ws / b.tep[0]).open("r+b") as f:
        f.truncate(bai_tuan.TEP_TOI_DA + 1)
    assert any("quá lớn" in e for e in validate(ws, b))
    kq = _chay(ws, "gui-lo", CHU_NHAT)
    assert kq["da_gui"] is False and gui.chu == [] and len(gui.ky_thuat) == 1


def test_i4_gac_quen_hen_gio_sau_9h_gui_lai_mot_lan_roi_bao(tmp_path, gui):
    p = _bai("T1214-01", "2026-12-15T19:00:00+07:00")
    ws = _ws(tmp_path, [p])
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01", _vn(2026, 12, 15, 7, 0))
    conn.close()
    _chay(ws, "gac", _vn(2026, 12, 15, 8, 30))
    assert _hang_doi(ws) == [] and gui.ky_thuat == []
    _chay(ws, "gac", _vn(2026, 12, 15, 9, 30))
    hd = _hang_doi(ws)
    assert len(hd) == 1 and hd[0][2] == {"vai": "dang-bai", "buoc": "hen-gio"} and gui.ky_thuat == []
    _chay(ws, "gac", _vn(2026, 12, 15, 10, 0))
    assert len(gui.ky_thuat) == 1 and "T1214-01" in gui.ky_thuat[0]
    _chay(ws, "gac", _vn(2026, 12, 15, 10, 30))
    assert len(gui.ky_thuat) == 1


def test_i5_cho_duyet_van_dung_truoc_bai_ket(tmp_path, gui, monkeypatch):
    posts = [_bai("T1214-01", "2026-12-17T19:00:00+07:00"), _bai("T1214-02", "2026-12-17T20:00:00+07:00")]
    ws = _ws(tmp_path, posts)
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01")
    b = load_week(ws, _vn(2026, 12, 14).date())[0]
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW - timedelta(minutes=45))
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=content_hash(ws, b), trang_thai="dang_hen")
    d = tinh_den(conn, ws, NOW)
    assert d["mau"] == "vang" and d["cau"].startswith("Cần anh/chị: 1 bài chờ đồng ý")
    assert d["viec"] == {"nhan": "Xem 1 bài", "the": "tuan-nay"}


# ---------- vòng sửa cuối: Tạm dừng không kéo được bài khỏi Facebook, người cài đặt chốt tay ----------


def _cli(ws, *args, capsys):
    from ai_office.cli import main

    ma = main(["dang-bai", "chot", *args, "--root", str(ws)])
    return ma, capsys.readouterr().out


def test_c2_cli_chot_ghi_dung_dong_cho_ban_duyet_moi_nhat(tmp_path, gui, capsys, monkeypatch):
    from ai_office import dang_bai_cong_cu

    # Lệnh dùng giờ thật và chỉ tra lô của tuần gần đây: không cố định ngày thì từ 28/12/2026 bài này tự hỏng.
    monkeypatch.setattr(dang_bai_cong_cu, "_gio", lambda now=None: now or NOW)
    ws, posts = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    h_cu = content_hash(ws, load_week(ws, _vn(2026, 12, 14).date())[0])
    posts[0]["chu_thich"] = "Bản sửa của chủ."
    _viet_lo(ws, posts)
    h_moi = _dong_y(ws, conn, "T1214-01")
    assert h_moi != h_cu
    conn.close()
    ma, out = _cli(ws, "T1214-01", "--da-hen", capsys=capsys)
    assert ma == 0 and "T1214-01" in out and "Đã lên lịch" in out
    ma, out = _cli(ws, "T1214-01", "--go-khoi-lich", "--link", "https://business.facebook.com/latest/posts", capsys=capsys)
    assert ma == 0 and "gỡ khỏi lịch" in out and "hẹn giờ lại được" in out
    conn = _db(ws)
    rows = conn.execute("SELECT ma_bai, ma_bam, trang_thai, gio_dang, link FROM fanpage_post_log ORDER BY id").fetchall()
    assert rows == [
        ("T1214-01", h_moi, "da_hen", "2026-12-17T19:00:00+07:00", ""),
        ("T1214-01", h_moi, "go_khoi_lich", "2026-12-17T19:00:00+07:00", "https://business.facebook.com/latest/posts"),
    ]
    assert so_duyet.bai_bi_chan(conn, "T1214-01") is None


def test_c2_cli_chot_tu_choi_bai_chua_duyet_va_link_la(tmp_path, gui, capsys):
    posts = [_bai("T1214-01", "2026-12-17T19:00:00+07:00")]
    ws = _ws(tmp_path, posts)
    _db(ws).close()
    ma, out = _cli(ws, "T1214-01", "--loi", capsys=capsys)
    assert ma == 1 and "chưa có lần chủ đồng ý" in out
    conn = _db(ws)
    _dong_y(ws, conn, "T1214-01")
    conn.close()
    ma, out = _cli(ws, "T1214-01", "--loi", "--link", "https://evil.example.com/x", capsys=capsys)
    assert ma == 1 and "facebook.com" in out
    conn = _db(ws)
    assert conn.execute("SELECT COUNT(*) FROM fanpage_post_log").fetchone()[0] == 0
    with pytest.raises(SystemExit):
        from ai_office.cli import main

        main(["dang-bai", "chot", "T1214-01", "--root", str(ws)])  # thiếu trạng thái


def test_c2_tam_dung_roi_chot_go_khoi_lich_thi_hen_lai_duoc(tmp_path, gui, capsys):
    ws, _posts = _ba_bai_5(tmp_path, 1)
    conn = _db(ws)
    h = content_hash(ws, load_week(ws, _vn(2026, 12, 14).date())[0])
    ghi_dang(conn, ma_bai="T1214-01", ma_bam=h, trang_thai="da_hen")
    set_paused(conn, True, "đi vắng")
    assert _chay(ws, "hen-gio")["ly_do"] == "đang tạm dừng"
    set_paused(conn, False, "")
    assert _chay(ws, "hen-gio")["da_gui"] is False  # vẫn coi như đang hẹn trên Facebook
    conn.close()
    ma, _out = _cli(ws, "T1214-01", "--go-khoi-lich", capsys=capsys)
    assert ma == 0
    kq = _chay(ws, "hen-gio", NOW + timedelta(minutes=5))
    assert kq["da_gui"] is True and kq["so_bai"] == 1
    assert [b["ma_bai"] for b in doc_luot(ws, NOW + timedelta(minutes=5))["bai"]] == ["T1214-01"]


# ---------- vòng sửa cuối: đèn đỏ vì máy hỏng hay cảnh báo thì người cài đặt thật sự được báo (I3) ----------


def _ky_thuat_su_co(gui) -> list[str]:
    return [t for t in gui.ky_thuat if "đèn của chủ shop đang đỏ" in t]


def test_i3_may_hong_bao_nguoi_cai_dat_mot_lan_moi_dot_do(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    trang = {"online": False, "seconds_since_seen": 4000}
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: dict(trang))
    assert tinh_den(_db(ws), ws, NOW)["mau"] == "do"
    kq = _chay(ws, "gac")
    assert "báo người cài đặt đèn đỏ (may-hong)" in kq["viec"]
    assert len(_ky_thuat_su_co(gui)) == 1 and "Máy văn phòng" in _ky_thuat_su_co(gui)[0]
    _chay(ws, "gac", NOW + timedelta(minutes=30))
    _chay(ws, "gac", NOW + timedelta(minutes=60))
    assert len(_ky_thuat_su_co(gui)) == 1  # cùng một đợt đỏ
    nk = json.loads((ws / ".memory" / "vong-tuan.json").read_text(encoding="utf-8"))
    assert nk["su_co"]["may-hong"] == NOW.isoformat()
    # Máy lên lại: hết đợt, không báo gì; hỏng lần nữa là đợt mới.
    trang.update(online=True, seconds_since_seen=5)
    _chay(ws, "gac", NOW + timedelta(minutes=90))
    assert len(_ky_thuat_su_co(gui)) == 1
    assert json.loads((ws / ".memory" / "vong-tuan.json").read_text(encoding="utf-8"))["su_co"]["may-hong"] == ""
    trang.update(online=False, seconds_since_seen=4000)
    _chay(ws, "gac", NOW + timedelta(minutes=120))
    assert len(_ky_thuat_su_co(gui)) == 2


def test_i3_canh_bao_facebook_bao_mot_lan_va_tam_dung_thi_khong(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    (ws / ".memory").mkdir(exist_ok=True)
    (ws / ".memory" / "canh-bao-facebook.json").write_text(
        json.dumps({"luc": NOW.isoformat(), "het_han": (NOW + timedelta(hours=6)).isoformat(), "ly_do": "checkpoint"}),
        encoding="utf-8",
    )
    _chay(ws, "gac")
    _chay(ws, "gac", NOW + timedelta(minutes=30))
    tin = _ky_thuat_su_co(gui)
    assert len(tin) == 1 and "Facebook đang cảnh báo" in tin[0] and "checkpoint" in tin[0]
    # Chủ tạm dừng: đèn đỏ vì tạm dừng, không phải sự cố, nên không báo người cài đặt.
    ws2 = tmp_path / "khac"
    ws2.mkdir()
    conn = _db(ws2)
    so_duyet.ensure_so_duyet_schema(conn)
    set_paused(conn, True, "đi vắng")
    conn.close()
    trang = {"online": False, "seconds_since_seen": 4000}
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: dict(trang))
    truoc = len(_ky_thuat_su_co(gui))
    _chay(ws2, "gac")
    assert len(_ky_thuat_su_co(gui)) == truoc


def test_i3_telegram_hong_thi_lan_sau_bao_lai(tmp_path, gui, monkeypatch):
    ws, _ = _ba_bai_5(tmp_path, 1)
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": False, "seconds_since_seen": 4000})
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: False)
    _chay(ws, "gac")
    nk = json.loads((ws / ".memory" / "vong-tuan.json").read_text(encoding="utf-8"))
    assert not nk.get("su_co", {}).get("may-hong")
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (gui.ky_thuat.append(text) or True))
    _chay(ws, "gac", NOW + timedelta(minutes=30))
    assert len(_ky_thuat_su_co(gui)) == 1


def test_hen_gio_chay_5_phut_mot_lan():
    """10/12/2026: bài chủ vừa Đồng ý phải tới Đăng bài sớm, không chờ tới 45 phút (15 phút rút lại + nhịp 30 phút)."""
    text = (REPO / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8-sig")
    assert "-Name 'HenGio' -Buoc 'hen-gio' -Schedule 'Daily 06:30-22:00 every 5 min' -TriggerKind 'daily-repeat5'" in text
    assert "'daily-repeat5'" in text and "-Minutes 5)" in text
