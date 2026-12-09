"""Task 11: API cho chủ của phòng quảng cáo (`/api/v5/qc/*`), mọi POST phải ký HMAC."""

from __future__ import annotations

import json
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office import so_duyet
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import cap, de_nghi, luat, so
from ai_office.quang_cao.khoa import TEN_HEADER_KY, ky
from ai_office.quang_cao.nen_tang.meta import Meta
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema, record, trang_thai_bai
from ai_office.webapp.quang_cao_routes import router

VAI = "facebook-ads"
NOW = datetime(2026, 12, 8, 9, 0, tzinfo=VN_TZ)
CAM = ("Lv", "token", "vai", "phiếu", "API")


@pytest.fixture()
def env(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = store.conn
    so.ensure_schema(c)
    ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) "
              "VALUES ('1', 1, 'meta', 'Shop', 'VND', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N1', '1', 'nhom', 'Áo thun nam', 'ACTIVE', 300000, 5000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, 800000)")
    c.commit()
    app = FastAPI()
    app.state.store = store
    app.state.office_root = tmp_path
    app.include_router(router)
    client = TestClient(app, base_url="http://127.0.0.1")
    yield client, c
    store.close()


def _post(client, duong_dan, payload, *, ts=None, body=None):
    raw = body if body is not None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    h = ky("POST", duong_dan, raw, int(time.time()) if ts is None else ts)
    return client.post(duong_dan, content=raw, headers={TEN_HEADER_KY: h, "Content-Type": "application/json"})


def _cho_chu(c, moi=360000, loai="ngan_sach"):
    return de_nghi.tao(c, vai=VAI, tai_khoan="1", doi_tuong="N1", loai=loai, gia_tri_moi=moi,
                       ly_do="Nhóm này đang ra đơn tốt", dan_chung="3 ngày gần nhất", now=NOW,
                       trang_thai="cho_chu")


def _tt(c, ma):
    return c.execute("SELECT trang_thai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()[0]


def _seed_meta(m):
    m.them_tai_khoan("1", "Shop", "VND")
    m.doi_tuong["N1"] = {"id": "N1", "cap": "adset", "account_id": "1", "name": "Nhóm 1", "status": "ACTIVE",
                         "daily_budget": "300000", "bid_amount": "5000", "campaign_id": "C1"}


# ---- chữ ký ------------------------------------------------------------------

def test_post_without_signature_is_401(env):
    client, c = env
    dn = _cho_chu(c)
    cac_post = [
        ("/api/v5/qc/de-nghi/" + dn["ma"], {"hanh_dong": "dong_y", "ma_bam": dn["ma_bam"]}),
        ("/api/v5/qc/dung", {"bat": True, "ly_do": "x"}),
        ("/api/v5/qc/tat-het", {"xac_nhan": "TẮT HẾT"}),
        ("/api/v5/qc/tran", {"tien_te": "VND", "tran_ngay": 400000, "go_lai": 400000}),
        ("/api/v5/qc/cho-len-cap", {"vai": VAI, "cap": 4}),
    ]
    for duong_dan, payload in cac_post:
        r = client.post(duong_dan, json=payload)  # base_url là 127.0.0.1, vẫn phải 401
        assert r.status_code == 401 and r.json()["detail"] == "Yêu cầu không có chữ ký", duong_dan
        r = client.post(duong_dan, json=payload, headers={TEN_HEADER_KY: "123.abcd"})
        assert r.status_code == 401, duong_dan
    assert _tt(c, dn["ma"]) == "cho_chu"
    assert c.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0
    assert c.execute("SELECT COUNT(*) FROM qc_trang_thai").fetchone()[0] == 0


def test_signature_covers_exact_bytes_path_and_clock(env):
    client, c = env
    dn = _cho_chu(c)
    duong_dan = "/api/v5/qc/de-nghi/" + dn["ma"]
    ky_hop_le = ky("POST", duong_dan, b'{"hanh_dong": "bo", "ma_bam": "%s"}' % dn["ma_bam"].encode(), int(time.time()))
    # ký cho nội dung khác thì hỏng
    r = client.post(duong_dan, content=json.dumps({"hanh_dong": "dong_y", "ma_bam": dn["ma_bam"]}),
                    headers={TEN_HEADER_KY: ky_hop_le})
    assert r.status_code == 401
    # ký cho đường khác thì hỏng
    raw = json.dumps({"hanh_dong": "bo", "ma_bam": dn["ma_bam"]}).encode()
    r = client.post(duong_dan, content=raw, headers={TEN_HEADER_KY: ky("POST", "/api/v5/qc/dung", raw, int(time.time()))})
    assert r.status_code == 401
    # chữ ký cũ quá 120 giây thì hỏng
    assert _post(client, duong_dan, {"hanh_dong": "bo", "ma_bam": dn["ma_bam"]}, ts=int(time.time()) - 500).status_code == 401
    assert _tt(c, dn["ma"]) == "cho_chu"


def test_get_needs_no_signature(env):
    client, _ = env
    assert client.get("/api/v5/qc/cho-duyet").status_code == 200
    assert client.get("/api/v5/qc/tong-quan").status_code == 200


# ---- duyệt đề nghị -------------------------------------------------------------

def test_approve_with_wrong_hash_409(env):
    client, c = env
    dn = _cho_chu(c)
    r = _post(client, "/api/v5/qc/de-nghi/" + dn["ma"], {"hanh_dong": "dong_y", "ma_bam": "sai-ma-bam"})
    assert r.status_code == 409
    assert trang_thai_bai(c, dn["ma"], dn["ma_bam"]) == "cho"
    assert c.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0


def test_approve_unknown_and_not_waiting(env):
    client, c = env
    assert _post(client, "/api/v5/qc/de-nghi/QC-NOPE", {"hanh_dong": "dong_y", "ma_bam": "x"}).status_code == 404
    dn = _cho_chu(c)
    c.execute("UPDATE qc_de_nghi SET trang_thai = 'het_han' WHERE ma = ?", (dn["ma"],))
    c.commit()
    r = _post(client, "/api/v5/qc/de-nghi/" + dn["ma"], {"hanh_dong": "dong_y", "ma_bam": dn["ma_bam"]})
    assert r.status_code == 409 and r.json()["detail"] == "Đề nghị này không còn chờ duyệt"


def test_approve_then_undo_within_ten_seconds(env):
    client, c = env
    dn = _cho_chu(c)
    duong_dan = "/api/v5/qc/de-nghi/" + dn["ma"]
    r = _post(client, duong_dan, {"hanh_dong": "dong_y", "ma_bam": dn["ma_bam"], "nguon": "telegram"})
    assert r.status_code == 200 and r.json()["trang_thai"] == "dong_y"
    assert c.execute("SELECT nguon FROM owner_approvals").fetchone()[0] == "telegram"
    assert client.get("/api/v5/qc/cho-duyet").json() == {"de_nghi": []}
    r = _post(client, duong_dan, {"hanh_dong": "hoan_tac", "ma_bam": dn["ma_bam"]})
    assert r.status_code == 200 and r.json()["trang_thai"] == "cho"
    assert [d["ma"] for d in client.get("/api/v5/qc/cho-duyet").json()["de_nghi"]] == [dn["ma"]]


def test_late_undo_is_400_with_message(env):
    client, c = env
    dn = _cho_chu(c)
    record(c, ma_bai=dn["ma"], ma_bam=dn["ma_bam"], hanh_dong="dong_y", now=NOW - timedelta(seconds=30))
    r = _post(client, "/api/v5/qc/de-nghi/" + dn["ma"], {"hanh_dong": "hoan_tac", "ma_bam": dn["ma_bam"]})
    assert r.status_code == 400 and "10 giây" in r.json()["detail"]


def test_reject_and_bad_input(env):
    client, c = env
    dn = _cho_chu(c)
    duong_dan = "/api/v5/qc/de-nghi/" + dn["ma"]
    assert _post(client, duong_dan, {"hanh_dong": "xoa", "ma_bam": dn["ma_bam"]}).status_code == 400
    assert _post(client, duong_dan, {"hanh_dong": "bo", "ma_bam": dn["ma_bam"], "nguon": "zalo"}).status_code == 400
    assert _post(client, duong_dan, None, body=b"khong-phai-json").status_code == 400
    r = _post(client, duong_dan, {"hanh_dong": "bo", "ma_bam": dn["ma_bam"]})
    assert r.status_code == 200 and trang_thai_bai(c, dn["ma"], dn["ma_bam"]) == "bo"


def test_edit_amount_creates_child_and_over_cap_is_400(env):
    client, c = env
    dn = _cho_chu(c)
    duong_dan = "/api/v5/qc/de-nghi/" + dn["ma"]
    r = _post(client, duong_dan, {"hanh_dong": "sua", "ma_bam": dn["ma_bam"], "gia_tri_moi": 900000})
    assert r.status_code == 400 and "trần" in r.json()["detail"]
    assert _tt(c, dn["ma"]) == "cho_chu"
    assert _post(client, duong_dan, {"hanh_dong": "sua", "ma_bam": dn["ma_bam"]}).status_code == 400
    r = _post(client, duong_dan, {"hanh_dong": "sua", "ma_bam": dn["ma_bam"], "gia_tri_moi": 330000})
    assert r.status_code == 200
    con = r.json()["ma_moi"]
    assert _tt(c, dn["ma"]) == "huy" and _tt(c, con) == "cho_chu"
    # I9: trả mã kiểm của đề nghị con để giao diện cho "Hoàn tác" trong 10 giây
    ma_bam_moi = r.json()["ma_bam_moi"]
    assert ma_bam_moi == c.execute("SELECT ma_bam FROM qc_de_nghi WHERE ma = ?", (con,)).fetchone()[0]
    assert trang_thai_bai(c, con, ma_bam_moi) == "dong_y"
    r = _post(client, "/api/v5/qc/de-nghi/" + con, {"hanh_dong": "hoan_tac", "ma_bam": ma_bam_moi})
    assert r.status_code == 200 and r.json()["trang_thai"] == "cho"


# ---- dừng khẩn cấp, tắt hết, trần, cho lên cấp ------------------------------------

def test_emergency_stop_upsert(env):
    client, c = env
    assert _post(client, "/api/v5/qc/dung", {"bat": "co", "ly_do": "x"}).status_code == 400
    assert _post(client, "/api/v5/qc/dung", {"bat": True, "ly_do": "Em thấy lạ"}).status_code == 200
    v = json.loads(c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'dung_khan_cap'").fetchone()[0])
    assert v == {"bat": True, "ly_do": "Em thấy lạ", "luc": NOW.isoformat(timespec="seconds")}
    assert _post(client, "/api/v5/qc/dung", {"bat": False, "ly_do": ""}).status_code == 200
    rows = c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'dung_khan_cap'").fetchall()
    assert len(rows) == 1 and json.loads(rows[0][0])["bat"] is False


def test_turn_everything_off_needs_exact_phrase(env, meta_gia):
    client, c = env
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, quan_ly) "
              "VALUES ('N2', '1', 'nhom', 'Nhóm tự chạy', 'ACTIVE', 100000, 0)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, quan_ly) "
              "VALUES ('N3', '1', 'nhom', 'Nhóm đã dừng', 'PAUSED', 100000, 1)")
    c.commit()
    for sai in ("tắt hết", "TẮT", "", "TẮT HẾT!", None, 5):
        r = _post(client, "/api/v5/qc/tat-het", {"xac_nhan": sai})
        assert r.status_code == 400, sai
    assert c.execute("SELECT COUNT(*) FROM qc_de_nghi").fetchone()[0] == 0
    # chữ gõ ở dạng tổ hợp rời (NFD) vẫn đúng sau khi chuẩn hoá
    r = _post(client, "/api/v5/qc/tat-het", {"xac_nhan": unicodedata.normalize("NFD", "TẮT HẾT")})
    # I7: nhắm mọi mục quản lý, kể cả mục sổ đang ghi là đã dừng (sổ có thể cũ)
    assert r.status_code == 200 and r.json()["so_luong"] == 2
    hang = c.execute("SELECT ma, vai, loai, doi_tuong, ma_bam, trang_thai FROM qc_de_nghi ORDER BY doi_tuong").fetchall()
    assert [h[3] for h in hang] == ["N1", "N3"]
    # I9: trả mã và mã kiểm từng đề nghị để giao diện cho "Hoàn tác"
    assert r.json()["de_nghi"] == [{"ma": h[0], "ma_bam": h[4]} for h in hang]
    for ma, vai, loai, doi_tuong, ma_bam, trang_thai in hang:
        assert (vai, loai, trang_thai) == ("chu", "tat", "cho_chu")
        assert trang_thai_bai(c, ma, ma_bam) == "dong_y"
        assert c.execute("SELECT nguon FROM owner_approvals WHERE ma_bai = ?", (ma,)).fetchone()[0] == "chu_tat_het"
    # sau 10 giây hoàn tác thì văn phòng tắt thật, kể cả khi đang dừng khẩn cấp
    _post(client, "/api/v5/qc/dung", {"bat": True, "ly_do": "x"})
    _seed_meta(meta_gia)
    meta_gia.doi_tuong["N3"] = {"id": "N3", "cap": "adset", "account_id": "1", "name": "Nhóm đã dừng",
                                "status": "ACTIVE", "daily_budget": "100000", "campaign_id": "C1"}  # thật ra đang chạy
    client_nt = Meta("tok", goc=meta_gia.goc)
    assert sorted(de_nghi.xu_ly_duyet(c, lambda _tk: client_nt, NOW + timedelta(seconds=11))) == sorted(h[0] for h in hang)
    assert [_tt(c, h[0]) for h in hang] == ["da_lam", "da_lam"]
    assert meta_gia.doi_tuong["N1"]["status"] == "PAUSED" and meta_gia.doi_tuong["N3"]["status"] == "PAUSED"


def test_turn_everything_off_can_be_undone_within_ten_seconds(env, meta_gia):
    """I9: dùng mã trả về để hoàn tác lệnh Tắt hết. Final review 2 (I3): hoàn tác thì huỷ luôn, không để lại thẻ."""
    client, c = env
    r = _post(client, "/api/v5/qc/tat-het", {"xac_nhan": "TẮT HẾT"})
    ds = r.json()["de_nghi"]
    assert r.json()["so_luong"] == len(ds) == 1
    r = _post(client, "/api/v5/qc/de-nghi/" + ds[0]["ma"], {"hanh_dong": "hoan_tac", "ma_bam": ds[0]["ma_bam"]})
    assert r.status_code == 200 and r.json()["trang_thai"] == "huy"
    assert _tt(c, ds[0]["ma"]) == "huy"
    assert client.get("/api/v5/qc/cho-duyet").json() == {"de_nghi": []}
    assert client.get("/api/v5/qc/tong-quan").json()["so_cho_duyet"] == 0
    _seed_meta(meta_gia)
    nt = Meta("tok", goc=meta_gia.goc)
    assert de_nghi.xu_ly_duyet(c, lambda _tk: nt, NOW + timedelta(seconds=11)) == []
    assert not [x for x in meta_gia.lan_goi if x[0] == "POST"]


def test_owner_turn_off_without_approval_is_never_shown_and_gets_cancelled(env, meta_gia):
    """I3: đề nghị tắt của chủ (vai `chu`) thiếu lời đồng ý không bao giờ thành thẻ hỏi chủ; máy huỷ nó."""
    client, c = env
    _seed_meta(meta_gia)
    nt = Meta("tok", goc=meta_gia.goc)
    # hoàn tác đi đường khác (không qua route): còn lời đồng ý rồi hoàn tác trong sổ
    a = de_nghi.tao(c, vai="chu", tai_khoan="1", doi_tuong="N1", loai="tat", gia_tri_moi=None,
                    ly_do="Anh/chị bấm Tắt hết", dan_chung="", now=NOW, trang_thai="cho_chu")
    record(c, ma_bai=a["ma"], ma_bam=a["ma_bam"], hanh_dong="dong_y", nguon="chu_tat_het", now=NOW)
    record(c, ma_bai=a["ma"], ma_bam=a["ma_bam"], hanh_dong="hoan_tac", nguon="web", now=NOW + timedelta(seconds=3))
    # mồ côi: tạo rồi hỏng trước khi kịp ghi lời đồng ý
    b = de_nghi.tao(c, vai="chu", tai_khoan="1", doi_tuong="N1", loai="tat", gia_tri_moi=None,
                    ly_do="Anh/chị bấm Tắt hết", dan_chung="", now=NOW - timedelta(minutes=5), trang_thai="cho_chu")
    # vừa tạo, route chưa kịp ghi lời đồng ý: không huỷ vội
    moi_tao = de_nghi.tao(c, vai="chu", tai_khoan="1", doi_tuong="N1", loai="tat", gia_tri_moi=None,
                          ly_do="Anh/chị bấm Tắt hết", dan_chung="", now=NOW + timedelta(seconds=10),
                          trang_thai="cho_chu")
    assert client.get("/api/v5/qc/cho-duyet").json() == {"de_nghi": []}
    assert client.get("/api/v5/qc/tong-quan").json()["so_cho_duyet"] == 0
    assert sorted(de_nghi.xu_ly_duyet(c, lambda _tk: nt, NOW + timedelta(seconds=11))) == sorted([a["ma"], b["ma"]])
    assert _tt(c, a["ma"]) == "huy" and _tt(c, b["ma"]) == "huy" and _tt(c, moi_tao["ma"]) == "cho_chu"
    assert not [x for x in meta_gia.lan_goi if x[0] == "POST"]


def test_raise_cap_needs_retype_and_hard_cap(env):
    client, c = env
    duong_dan = "/api/v5/qc/tran"

    def tran():
        return c.execute("SELECT tran_ngay FROM qc_tran WHERE tien_te = 'VND'").fetchone()[0]

    r = _post(client, duong_dan, {"tien_te": "VND", "tran_ngay": 600000, "go_lai": 60000})
    assert r.status_code == 400 and r.json()["detail"] == "Số gõ lại không khớp"
    r = _post(client, duong_dan, {"tien_te": "VND", "tran_ngay": 900000, "go_lai": 900000})
    assert r.status_code == 400 and r.json()["detail"] == "Mức này cao hơn trần người cài đặt đã đặt"
    assert _post(client, duong_dan, {"tien_te": "VND", "tran_ngay": 0, "go_lai": 0}).status_code == 400
    assert _post(client, duong_dan, {"tien_te": "VND", "tran_ngay": -5, "go_lai": -5}).status_code == 400
    assert _post(client, duong_dan, {"tien_te": "USD", "tran_ngay": 100, "go_lai": 100}).status_code == 400
    assert tran() == 500000
    assert _post(client, duong_dan, {"tien_te": "VND", "tran_ngay": 700000, "go_lai": 700000}).status_code == 200
    assert tran() == 700000
    assert _post(client, duong_dan, {"tien_te": "VND", "tran_ngay": 400000, "go_lai": 400000}).status_code == 200
    assert tran() == 400000


def test_allow_level_up(env):
    client, c = env
    # I4: chưa đủ điều kiện thì không nhận lời cho phép
    r = _post(client, "/api/v5/qc/cho-len-cap", {"vai": VAI, "cap": 4})
    assert r.status_code == 409 and r.json()["detail"] == "Chưa đủ điều kiện lên mức này"
    assert c.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0
    # đủ điều kiện lên Lv.4: đang Lv.3, 20 đề nghị duyệt không sửa, không sự cố
    c.execute("INSERT INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?,?,3,?)",
              (VAI, cap.KY_NANG, NOW.isoformat(timespec="seconds")))
    for i in range(20):
        c.execute("INSERT INTO qc_de_nghi (ma, vai, ma_bam, trang_thai, luc_tao) VALUES (?,?,?,?,?)",
                  (f"DN-{i:02d}", VAI, f"h{i}", "da_lam", (NOW - timedelta(days=3, minutes=20 - i)).isoformat()))
        record(c, ma_bai=f"DN-{i:02d}", ma_bam=f"h{i}", hanh_dong="dong_y", now=NOW - timedelta(days=2))
    c.commit()
    assert _post(client, "/api/v5/qc/cho-len-cap", {"vai": VAI, "cap": 5}).status_code == 409
    # cùng nội dung với lần đầu: ký ở giây khác để không trùng chữ ký đã dùng
    r = _post(client, "/api/v5/qc/cho-len-cap", {"vai": VAI, "cap": 4}, ts=int(time.time()) - 60)
    assert r.status_code == 200
    assert trang_thai_bai(c, f"QC-CAP-{VAI}-4", "cap") == "dong_y"
    for sai in ({"vai": VAI, "cap": 3}, {"vai": VAI, "cap": "4"}, {"vai": "so-lieu", "cap": 4}, {"cap": 5}):
        assert _post(client, "/api/v5/qc/cho-len-cap", sai).status_code == 400, sai
    assert c.execute("SELECT COUNT(*) FROM owner_approvals WHERE ma_bai LIKE 'QC-CAP-%'").fetchone()[0] == 1


# ---- đọc ---------------------------------------------------------------------

def test_pending_cards_use_owner_words(env):
    client, c = env
    dn = _cho_chu(c)
    ben = _cho_chu(c, moi=None, loai="tat")
    c.execute("UPDATE qc_de_nghi SET trang_thai = 'het_han' WHERE ma = ?", (ben["ma"],))
    c.commit()
    r = client.get("/api/v5/qc/cho-duyet")
    cards = r.json()["de_nghi"]
    assert len(cards) == 1
    assert cards[0]["ma"] == dn["ma"] and cards[0]["ma_bam"] == dn["ma_bam"] and cards[0]["het_han"] == dn["het_han"]
    assert "300.000đ" in cards[0]["cau"] and "360.000đ" in cards[0]["cau"] and "Áo thun nam" in cards[0]["cau"]
    assert cards[0]["tien_te"] == "VND" and cards[0]["so_mu"] == 0
    for tu in CAM:
        assert tu not in json.dumps(cards, ensure_ascii=False), tu


def test_overview_numbers_and_owner_words(env):
    client, c = env
    cap.khoi_tao(c, VAI, NOW)
    dn = _cho_chu(c)
    _cho_chu(c, moi=330000)
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, quan_ly) "
              "VALUES ('Q1', '1', 'quang_cao', 'N1', 'Mẫu 1', 'ACTIVE', 0)")
    c.execute("INSERT INTO qc_so_lieu (ngay, doi_tuong, chi, hien_thi, bam, ket_qua) "
              "VALUES (?, 'Q1', 123000, 0, 0, 3)", (NOW.date().isoformat(),))
    c.execute("INSERT INTO qc_so_thao_tac (de_nghi, tai_khoan, doi_tuong, loai, trang_thai, nguon, luc) "
              "VALUES (?, '1', 'N1', 'ngan_sach', 'xong', 'tu_lam', ?)", (dn["ma"], NOW.isoformat(timespec="seconds")))
    c.commit()
    d = client.get("/api/v5/qc/tong-quan").json()
    vnd = next(x for x in d["tien_te"] if x["tien_te"] == "VND")
    assert vnd["tran"] == 500000 and vnd["tran_viet"] == "500.000đ" and vnd["chi_hom_nay"] == 123000
    assert d["so_viec_tu_lam_hom_nay"] == 1 and d["so_cho_duyet"] == 2
    ns = next(x for x in d["nhan_su"] if x["ma"] == VAI)
    assert ns["cap"] == 1 and ns["tien_do"]["cap"] == 1 and ns["ten"] == "Quảng cáo Facebook"
    for tu in CAM:
        assert tu not in json.dumps(d, ensure_ascii=False), tu


def test_tong_quan_co_dung_khan_cap(env):
    client, c = env
    assert client.get("/api/v5/qc/tong-quan").json()["dung_khan_cap"] == {"bat": False, "ly_do": "", "luc": None}
    assert _post(client, "/api/v5/qc/dung", {"bat": True, "ly_do": "Anh/chị bấm Dừng"}).status_code == 200
    d = client.get("/api/v5/qc/tong-quan").json()["dung_khan_cap"]
    assert d["bat"] is True and d["ly_do"] == "Anh/chị bấm Dừng" and d["luc"]
    assert _post(client, "/api/v5/qc/dung", {"bat": False, "ly_do": ""}).status_code == 200
    assert client.get("/api/v5/qc/tong-quan").json()["dung_khan_cap"]["bat"] is False


# ---- vòng sửa 1 ---------------------------------------------------------------

def test_turn_everything_off_is_not_an_office_pause_lv4_cannot_reenable(env, meta_gia):
    client, c = env
    assert _post(client, "/api/v5/qc/tat-het", {"xac_nhan": "TẮT HẾT"}).json()["so_luong"] == 1
    ma = c.execute("SELECT ma FROM qc_de_nghi").fetchone()[0]
    _seed_meta(meta_gia)
    nt = Meta("tok", goc=meta_gia.goc)
    assert de_nghi.xu_ly_duyet(c, lambda _tk: nt, NOW + timedelta(seconds=11)) == [ma]
    assert c.execute("SELECT nguon FROM qc_so_thao_tac WHERE de_nghi = ?", (ma,)).fetchone()[0] == "chu_tat_het"
    bat = luat.DeNghi("QC-X", VAI, "1", "N1", "bat", 0, 1, "VND", "x", "")
    kl = luat.quyet(c, bat, 4, NOW + timedelta(minutes=5))
    assert kl.ket_qua == "hoi_chu"


def test_owner_role_exception_only_for_turning_off(env):
    _, c = env
    for loai, cu, moi in (("bat", 0, 1), ("ngan_sach", 300000, 200000)):
        dn = luat.DeNghi("QC-X", "chu", "1", "N1", loai, cu, moi, "VND", "x", "")
        assert luat.quyet(c, dn, 5, NOW, chu_da_duyet=True).ket_qua == "tu_choi"


def test_replayed_signed_request_is_401_and_has_no_effect(env):
    client, c = env
    raw = json.dumps({"bat": True, "ly_do": "x"}).encode()
    h = ky("POST", "/api/v5/qc/dung", raw, int(time.time()))
    kw = dict(content=raw, headers={TEN_HEADER_KY: h})
    assert client.post("/api/v5/qc/dung", **kw).status_code == 200
    c.execute("DELETE FROM qc_trang_thai")
    c.commit()
    r = client.post("/api/v5/qc/dung", **kw)
    assert r.status_code == 401 and r.json()["detail"] == "Yêu cầu này đã được dùng"
    assert c.execute("SELECT COUNT(*) FROM qc_trang_thai").fetchone()[0] == 0


def test_old_signature_rows_are_purged(env):
    client, c = env
    c.execute("INSERT INTO qc_chu_ky_da_dung (ky, luc) VALUES ('cu', ?)", ((NOW - timedelta(seconds=500)).isoformat(),))
    c.commit()
    assert _post(client, "/api/v5/qc/dung", {"bat": False, "ly_do": ""}).status_code == 200
    assert c.execute("SELECT COUNT(*) FROM qc_chu_ky_da_dung WHERE ky = 'cu'").fetchone()[0] == 0


def test_routes_work_on_company_db_without_ad_tables(tmp_path: Path, monkeypatch):
    """I5: sổ công ty chỉ do OfficeOperationsEngine tạo vẫn dùng được mọi đường (tự tạo bảng)."""
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    app = FastAPI()
    app.state.store = store
    app.state.office_root = tmp_path
    app.include_router(router)
    client = TestClient(app, base_url="http://127.0.0.1")
    try:
        assert client.get("/api/v5/qc/cho-duyet").json() == {"de_nghi": []}
        assert client.get("/api/v5/qc/tong-quan").status_code == 200
        assert _post(client, "/api/v5/qc/dung", {"bat": True, "ly_do": "x"}).status_code == 200
        assert _post(client, "/api/v5/qc/tat-het", {"xac_nhan": "TẮT HẾT"}).json()["so_luong"] == 0
        assert _post(client, "/api/v5/qc/cho-len-cap", {"vai": VAI, "cap": 4}).status_code == 409
    finally:
        store.close()


def test_cap_refused_when_no_hard_cap(env):
    client, c = env
    c.execute("UPDATE qc_tran SET tran_cung = NULL")
    c.commit()
    r = _post(client, "/api/v5/qc/tran", {"tien_te": "VND", "tran_ngay": 400000, "go_lai": 400000})
    assert r.status_code == 400 and r.json()["detail"] == "Người cài đặt chưa đặt trần cứng"
