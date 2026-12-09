"""Task 7: vòng đời đề nghị và lời duyệt của chủ (Meta giả lập cục bộ, không gọi mạng thật)."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import cap, de_nghi, so
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record

VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=VN_TZ)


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
    yield c
    c.close()
    store.close()


def _seed(m, ngan_sach="300000"):
    m.them_tai_khoan("1", "Shop", "VND")
    m.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm 1", "status": "ACTIVE",
                         "daily_budget": ngan_sach, "bid_amount": "5000", "campaign_id": "C1"}


def _nt(m):
    client = Meta("tok", goc=m.goc)
    return lambda tai_khoan: client


def _posts(m):
    return [c for c in m.lan_goi if c[0] == "POST"]


def _tt(conn, ma):
    return conn.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def _bam(conn, ma):
    return conn.execute("SELECT ma_bam FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def _tao(conn, moi=360000, loai="ngan_sach", now=NOW, **kw):
    kw.setdefault("ly_do", "Nhóm này đang ra đơn tốt")
    kw.setdefault("dan_chung", "số 3 ngày gần nhất")
    return de_nghi.tao(conn, vai=VAI, tai_khoan="1", doi_tuong="N1", loai=loai, gia_tri_moi=moi, now=now, **kw)


def _datcap(conn, level):
    conn.execute("DELETE FROM skill_trust_levels WHERE agent_slug=? AND skill_name=?", (VAI, cap.KY_NANG))
    conn.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) "
                 "VALUES (?,?,?,?)", (VAI, cap.KY_NANG, level, NOW.isoformat(timespec="seconds")))
    conn.commit()


def _cho_chu(conn, meta_gia, moi=360000):
    _seed(meta_gia)
    return _tao(conn, moi=moi, trang_thai="cho_chu")["ma"]


# ---- tao -----------------------------------------------------------------

def test_tao_fills_old_value_currency_code_hash_and_expiry(db):
    r = _tao(db)
    assert r["ma"] == "QC-20261208-001"
    assert (r["gia_tri_cu"], r["gia_tri_moi"], r["tien_te"], r["trang_thai"]) == (300000, 360000, "VND", "moi")
    assert r["luc_tao"] == NOW.isoformat(timespec="seconds")
    assert r["het_han"] == (NOW + timedelta(hours=24)).isoformat(timespec="seconds")
    assert len(r["ma_bam"]) == 64
    assert _tao(db, moi=330000)["ma"] == "QC-20261208-002"
    assert _tao(db, moi=330000, now=NOW + timedelta(days=1))["ma"] == "QC-20261209-001"


def test_tao_forces_tat_bat_values_and_validates(db):
    t = _tao(db, moi=None, loai="tat")
    assert (t["gia_tri_cu"], t["gia_tri_moi"]) == (1, 0)
    b = _tao(db, moi=99, loai="bat")
    assert (b["gia_tri_cu"], b["gia_tri_moi"]) == (1, 1)
    for loi in (dict(moi=0), dict(moi=-5), dict(moi=None), dict(moi=True), dict(moi=1.5)):
        with pytest.raises(ValueError):
            _tao(db, **loi)
    with pytest.raises(ValueError):
        _tao(db, loai="xoa")
    with pytest.raises(ValueError):
        de_nghi.tao(db, vai=VAI, tai_khoan="1", doi_tuong="NOPE", loai="tat", gia_tri_moi=None,
                    ly_do="x", dan_chung="x", now=NOW)
    db.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, tien_te, bat) VALUES ('2', 1, 'meta', 'VND', 1)")
    with pytest.raises(ValueError):
        de_nghi.tao(db, vai=VAI, tai_khoan="2", doi_tuong="N1", loai="tat", gia_tri_moi=None,
                    ly_do="x", dan_chung="x", now=NOW)


def test_tao_refuses_copy_of_recently_refused(db):
    ma = _tao(db)["ma"]
    db.execute("UPDATE qc_de_nghi SET trang_thai='tu_choi' WHERE ma=?", (ma,))
    db.commit()
    with pytest.raises(ValueError):
        _tao(db, now=NOW + timedelta(hours=23))
    assert _tao(db, now=NOW + timedelta(hours=25))["ma"].endswith("001")  # quá 24 giờ, ngày khác
    assert _tao(db, moi=370000)["gia_tri_moi"] == 370000  # số khác thì được


def test_doc_returns_de_nghi(db):
    ma = _tao(db)["ma"]
    d = de_nghi.doc(db, ma)
    assert (d.ma, d.vai, d.doi_tuong, d.loai, d.gia_tri_moi, d.tien_te) == (ma, VAI, "N1", "ngan_sach", 360000, "VND")


# ---- xu_ly_moi -------------------------------------------------------------

def test_ask_goes_to_ceo_queue_with_plain_words(db, meta_gia):
    _seed(meta_gia)
    ma = _tao(db)["ma"]
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW) == [ma]
    assert _tt(db, ma) == "cho_chu"
    assert db.execute("SELECT ket_luan FROM qc_de_nghi WHERE ma=?", (ma,)).fetchone()[0]
    hang = db.execute("SELECT event_kind, content_text, meta_json FROM channel_outbox").fetchall()
    assert len(hang) == 1
    kind, text, meta = hang[0]
    # Final review 2 (I1): lời xin duyệt là tin hệ thống, không phải lời duyệt của chủ
    assert kind == "web_he_thong"
    assert json.loads(meta)["qc_de_nghi"] == ma
    assert "300.000đ → 360.000đ" in text and "Nhóm 1" in text and "đổi ngân sách ngày" in text
    assert "Nhóm này đang ra đơn tốt" in text
    assert text.startswith(f"Phòng Quảng cáo xin anh/chị duyệt ({ma}): ")
    assert "bấm Duyệt trên trang chủ hoặc Telegram" in text
    for cam in ("Lv", "token", "phiếu", "vai", "API"):
        assert cam not in text
    assert _posts(meta_gia) == []
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW) == []  # không xếp hai lần


def test_new_proposal_auto_runs_when_level_allows(db, meta_gia):
    _seed(meta_gia)
    _datcap(db, 5)
    ma = _tao(db)["ma"]
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW) == [ma]
    assert _tt(db, ma) == "da_lam"
    assert meta_gia.doi_tuong["N1"]["daily_budget"] == "360000"
    assert db.execute("SELECT nguon FROM qc_so_thao_tac").fetchall() == [("tu_lam",)]


def test_new_proposal_refused_keeps_reason(db, meta_gia):
    _seed(meta_gia)
    ma = _tao(db, moi=600000)["ma"]  # vượt trần 500.000đ
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW) == [ma]
    assert _tt(db, ma) == "tu_choi"
    assert "trần" in db.execute("SELECT ket_luan FROM qc_de_nghi WHERE ma=?", (ma,)).fetchone()[0]
    assert _posts(meta_gia) == []


def test_transient_failure_leaves_proposal_new(db, meta_gia):
    _seed(meta_gia)
    _datcap(db, 5)
    ma = _tao(db)["ma"]
    meta_gia.loi_tiep = "190"
    de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW)
    assert _tt(db, ma) == "moi"


# ---- xu_ly_duyet -----------------------------------------------------------

def test_owner_approval_waits_10s_then_executes(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", nguon="web", now=NOW)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=5)) == []
    assert _tt(db, ma) == "cho_chu" and _posts(meta_gia) == []
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=10)) == []
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=11)) == [ma]
    assert _tt(db, ma) == "da_lam"
    assert len(_posts(meta_gia)) == 1
    assert meta_gia.doi_tuong["N1"]["daily_budget"] == "360000"
    assert db.execute("SELECT nguon FROM qc_so_thao_tac").fetchall() == [("chu_duyet",)]
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=30)) == []
    assert len(_posts(meta_gia)) == 1


def test_undo_within_10s_blocks(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", now=NOW)
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="hoan_tac", now=NOW + timedelta(seconds=4))
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=30)) == []
    assert _tt(db, ma) == "cho_chu" and _posts(meta_gia) == []


def test_emergency_stop_during_undo_window_blocks(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", now=NOW)
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', ?)",
               (json.dumps({"bat": True, "ly_do": "chủ bấm", "luc": NOW.isoformat()}),))
    db.commit()
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=11)) == [ma]
    assert _tt(db, ma) == "tu_choi"
    assert "dừng khẩn cấp" in db.execute("SELECT ket_luan FROM qc_de_nghi WHERE ma=?", (ma,)).fetchone()[0]
    assert _posts(meta_gia) == []


def test_emergency_stop_leaves_new_proposals_untouched(db, meta_gia):
    """I8: đang dừng khẩn cấp thì phòng chỉ còn đề nghị: không quyết, không từ chối; quá 24 giờ thì hết hạn."""
    _seed(meta_gia)
    _datcap(db, 5)
    ma = _tao(db)["ma"]
    ma_tat = _tao(db, moi=None, loai="tat")["ma"]
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', ?)",
               (json.dumps({"bat": True, "ly_do": "chủ bấm", "luc": NOW.isoformat()}),))
    db.commit()
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(minutes=1)) == []
    assert _tt(db, ma) == "moi" and _tt(db, ma_tat) == "moi"
    assert db.execute("SELECT ket_luan FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0] is None
    assert _posts(meta_gia) == [] and _so_hang_cho_ceo(db) == 0
    # không bị từ chối nên vai gửi lại y hệt vẫn được (không khoá trùng 24 giờ)
    assert _tao(db, moi=360000)["trang_thai"] == "moi"
    # vẫn hết hạn sau 24 giờ
    assert ma in de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(hours=25))
    assert _tt(db, ma) == "het_han"
    # bỏ dừng thì xét như thường
    db.execute("UPDATE qc_trang_thai SET gia_tri = ? WHERE khoa = 'dung_khan_cap'", (json.dumps({"bat": False}),))
    db.commit()
    moi = _tao(db, moi=330000, now=NOW + timedelta(hours=25))["ma"]
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(hours=25)) == [moi]
    assert _tt(db, moi) == "da_lam"


def test_stale_approval_after_24h_expires(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", now=NOW)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(hours=25)) == [ma]
    assert _tt(db, ma) == "het_han"
    assert _posts(meta_gia) == []


def test_unapproved_proposal_expires_too(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(hours=23)) == []
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(hours=25)) == [ma]
    assert _tt(db, ma) == "het_han"


def test_owner_rejects(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="bo", now=NOW)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=1)) == [ma]
    assert _tt(db, ma) == "tu_choi"
    assert db.execute("SELECT ket_luan FROM qc_de_nghi WHERE ma=?", (ma,)).fetchone()[0] == \
        "Anh/chị đã bỏ đề nghị này"
    assert _posts(meta_gia) == []


def test_approval_hash_mismatch_not_executed(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    record(db, ma_bai=ma, ma_bam="mot-ma-bam-khac", hanh_dong="dong_y", now=NOW)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(minutes=5)) == []
    assert _tt(db, ma) == "cho_chu" and _posts(meta_gia) == []


def test_owner_approval_still_bounded_by_cap(db, meta_gia):
    ma = _cho_chu(db, meta_gia, moi=600000)  # vượt trần 500.000đ
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", now=NOW)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=11)) == [ma]
    assert _tt(db, ma) == "tu_choi"
    assert _posts(meta_gia) == []


def test_approved_turn_off_runs_even_under_emergency_stop(db, meta_gia):
    _seed(meta_gia)
    ma = _tao(db, moi=None, loai="tat", trang_thai="cho_chu")["ma"]
    db.execute("INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', ?)",
               (json.dumps({"bat": True}),))
    db.commit()
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", now=NOW)
    de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=11))
    assert _tt(db, ma) == "da_lam" and meta_gia.doi_tuong["N1"]["status"] == "PAUSED"


def test_owner_turn_off_all_executes_without_trust_row_for_chu(db, meta_gia):
    _seed(meta_gia)
    ma = de_nghi.tao(db, vai="chu", tai_khoan="1", doi_tuong="N1", loai="tat", gia_tri_moi=None,
                     ly_do="Anh/chị bấm Tắt hết", dan_chung="", now=NOW, trang_thai="cho_chu")["ma"]
    record(db, ma_bai=ma, ma_bam=_bam(db, ma), hanh_dong="dong_y", nguon="chu_tat_het", now=NOW)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=11)) == [ma]
    assert _tt(db, ma) == "da_lam" and meta_gia.doi_tuong["N1"]["status"] == "PAUSED"
    assert db.execute("SELECT COUNT(*) FROM skill_trust_levels WHERE agent_slug = 'chu'").fetchone()[0] == 0


# ---- sua_so ----------------------------------------------------------------

def test_edit_amount_creates_child_and_executes_after_undo_window(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    con = de_nghi.sua_so(db, ma, 330000, nguon="web", now=NOW)
    assert con != ma and _tt(db, ma) == "huy"
    assert "330.000đ" in db.execute("SELECT ket_luan FROM qc_de_nghi WHERE ma=?", (ma,)).fetchone()[0]
    row = db.execute("SELECT cha, loai, gia_tri_cu, gia_tri_moi, trang_thai, ly_do, vai FROM qc_de_nghi "
                     "WHERE ma=?", (con,)).fetchone()
    assert row == (ma, "ngan_sach", 300000, 330000, "cho_chu", "Chủ sửa số", VAI)
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=5)) == []
    assert de_nghi.xu_ly_duyet(db, _nt(meta_gia), NOW + timedelta(seconds=11)) == [con]
    assert _tt(db, con) == "da_lam"
    assert meta_gia.doi_tuong["N1"]["daily_budget"] == "330000"


def test_edit_amount_over_cap_refused(db, meta_gia):
    ma = _cho_chu(db, meta_gia)
    with pytest.raises(ValueError, match="trần"):
        de_nghi.sua_so(db, ma, 900000, nguon="web", now=NOW)
    assert _tt(db, ma) == "cho_chu"
    assert db.execute("SELECT COUNT(*) FROM qc_de_nghi").fetchone()[0] == 1
    assert db.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0


def test_edit_amount_only_for_waiting_money_proposals(db, meta_gia):
    _seed(meta_gia)
    tat = _tao(db, moi=None, loai="tat", trang_thai="cho_chu")["ma"]
    with pytest.raises(ValueError):
        de_nghi.sua_so(db, tat, 100000, nguon="web", now=NOW)
    moi = _tao(db)["ma"]  # đang 'moi', chưa hỏi chủ
    with pytest.raises(ValueError):
        de_nghi.sua_so(db, moi, 330000, nguon="web", now=NOW)
    ma = _tao(db, moi=330000, trang_thai="cho_chu")["ma"]
    for xau in (0, -1, None):
        with pytest.raises(ValueError):
            de_nghi.sua_so(db, ma, xau, nguon="web", now=NOW)


# ---- vòng sửa 1 ------------------------------------------------------------

def test_fuse_and_owner_paths_not_blocked_by_refused_duplicate(db):
    ma = _tao(db, moi=None, loai="tat")["ma"]
    db.execute("UPDATE qc_de_nghi SET trang_thai='tu_choi' WHERE ma=?", (ma,))
    db.commit()
    with pytest.raises(ValueError):
        _tao(db, moi=None, loai="tat")  # đề nghị thứ hai của vai vẫn bị chặn
    assert _tao(db, moi=None, loai="tat", trang_thai="tu_lam")["trang_thai"] == "tu_lam"
    assert _tao(db, moi=None, loai="tat", trang_thai="cho_chu")["trang_thai"] == "cho_chu"


def test_new_proposal_expires_after_24h(db, meta_gia):
    _seed(meta_gia)
    ma = _tao(db)["ma"]
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(hours=25)) == [ma]
    assert _tt(db, ma) == "het_han"
    assert _so_hang_cho_ceo(db) == 0


def _so_hang_cho_ceo(db):
    ok = db.execute("SELECT 1 FROM sqlite_master WHERE name = 'channel_outbox'").fetchone()
    return db.execute("SELECT COUNT(*) FROM channel_outbox").fetchone()[0] if ok else 0


def _so_dong(db, ma, trang_thai, luc):
    db.execute("INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, trang_thai, nguon, luc) "
               "VALUES (?, '1', 'N1', 'ngan_sach', ?, 'tu_lam', ?)", (ma, trang_thai, luc.isoformat(timespec="seconds")))
    db.commit()


@pytest.mark.parametrize("tt", ["da_gui", "khong_ro"])
def test_new_proposal_already_sent_is_left_to_doi_soat(db, meta_gia, tt):
    _seed(meta_gia)
    ma = _tao(db)["ma"]
    _so_dong(db, ma, tt, NOW)
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(minutes=5)) == []
    assert _tt(db, ma) == "moi"
    assert _so_hang_cho_ceo(db) == 0


def test_new_proposal_backs_off_60s_after_error(db, meta_gia):
    _seed(meta_gia)
    ma = _tao(db)["ma"]
    _so_dong(db, ma, "loi", NOW)
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(seconds=30)) == []
    assert _tt(db, ma) == "moi"
    assert de_nghi.xu_ly_moi(db, _nt(meta_gia), NOW + timedelta(seconds=61)) == [ma]
    assert _tt(db, ma) == "cho_chu"


def test_edit_amount_resets_streak(db, meta_gia):
    for i in range(3):
        m = f"DN-{i}"
        db.execute("INSERT INTO qc_de_nghi (ma, vai, ma_bam, trang_thai, luc_tao) VALUES (?,?,?,?,?)",
                   (m, VAI, "h" + m, "da_lam", (NOW - timedelta(days=10 - i)).isoformat(timespec="seconds")))
        record(db, ma_bai=m, ma_bam="h" + m, hanh_dong="dong_y", now=NOW - timedelta(days=9))
    db.commit()
    ma = _cho_chu(db, meta_gia)
    assert cap.tien_do(db, VAI, NOW)["chuoi"] == 3
    de_nghi.sua_so(db, ma, 330000, nguon="web", now=NOW)
    assert cap.tien_do(db, VAI, NOW)["chuoi"] == 0
