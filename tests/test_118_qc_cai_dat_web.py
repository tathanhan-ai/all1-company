"""21/12/2026: chủ cài phòng quảng cáo Facebook trên web (thay lệnh PowerShell). Mọi POST phải có chữ ký của chủ."""

from __future__ import annotations

import json
import time
from datetime import datetime
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from qc_meta_gia import meta_gia  # noqa: F401  (fixture)

from ai_office import so_duyet
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import bao_ve, cai_dat, quyen, so
from ai_office.quang_cao.khoa import TEN_HEADER_KY, ky
from ai_office.so_duyet import VN_TZ, ensure_so_duyet_schema
from ai_office.webapp.quang_cao_routes import router

NOW = datetime(2026, 12, 21, 9, 0, tzinfo=VN_TZ)
TOKEN = "EAAB" + "x" * 60


@pytest.fixture()
def env(tmp_path: Path, monkeypatch, meta_gia):  # noqa: F811
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "nha"))
    monkeypatch.setattr(cai_dat, "GOC_META", meta_gia.goc)
    (tmp_path / "company.json").write_text(json.dumps({"slug": "shop-a"}), encoding="utf-8")
    path = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=path, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    so.ensure_schema(store.conn)
    ensure_so_duyet_schema(store.conn)
    store.conn.commit()
    app = FastAPI()
    app.state.store = store
    app.state.office_root = tmp_path
    app.include_router(router)
    meta_gia.them_tai_khoan("111", "Shop A", "VND", lech_gio=7)
    meta_gia.trang_gia.append({"id": "777", "name": "Trang Shop A"})
    yield TestClient(app, base_url="http://127.0.0.1"), store.conn, meta_gia, tmp_path
    store.close()


def _post(client, duong, payload):
    raw = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    return client.post(duong, content=raw, headers={TEN_HEADER_KY: ky("POST", duong, raw, int(time.time())),
                                                    "Content-Type": "application/json"})


def test_khong_chu_ky_thi_401(env):
    client, *_ = env
    r = client.post("/api/v5/qc/cai-dat/ket-noi", json={"ma_truy_cap": TOKEN})
    assert r.status_code == 401


def test_noi_bang_ma_dan_tren_web_khong_bao_gio_tra_ma(env):
    client, conn, meta, tmp = env
    r = _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ten": "Shop A", "ma_truy_cap": TOKEN})
    assert r.status_code == 200, r.text
    assert TOKEN not in r.text and r.json()["tai_khoan"][0]["ma"] == "111"
    kn = conn.execute("SELECT trang_thai, tep_khoa FROM qc_ket_noi").fetchone()
    assert kn[0] == "hoat_dong" and kn[1].startswith("shop-a-")  # tệp chìa khoá theo công ty
    assert TOKEN.encode() not in (tmp / "nha" / "secrets" / "quang-cao" / kn[1]).read_bytes() if (
        tmp / "nha" / "secrets" / "quang-cao" / kn[1]).exists() else True
    st = client.get("/api/v5/qc/cai-dat").json()
    assert TOKEN not in json.dumps(st)
    assert st["buoc"]["ket_noi"] and st["buoc"]["tai_khoan"]  # một tài khoản duy nhất: bật sẵn
    assert conn.execute("SELECT 1 FROM qc_trang_thai WHERE khoa = 'thu_ngay'").fetchone()  # máy thu số ngay


def test_ma_sai_bao_loi_khong_lo_ma(env):
    client, _conn, meta, _ = env
    meta.loi_tiep = "190"
    r = _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ma_truy_cap": TOKEN})
    assert r.status_code == 400 and TOKEN not in r.text


def test_ca_bon_buoc_con_lai(env):
    client, conn, meta, _ = env
    _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ma_truy_cap": TOKEN})
    assert _post(client, "/api/v5/qc/cai-dat/tai-khoan", {"tai_khoan": "111", "bat": True}).status_code == 200
    r = _post(client, "/api/v5/qc/cai-dat/tran", {"tien_te": "VND", "tran_ngay": 100000, "tran_cung": 150000,
                                                  "tran_gia_thau": 20000, "nghi_min": 5, "nghi_max": 30})
    assert r.status_code == 200, r.text
    assert bao_ve.tran_gia_thau(conn, "VND") == 20000 and bao_ve.khoang_nghi(conn, "111") == (5, 30)
    assert _post(client, "/api/v5/qc/cai-dat/tran", {"tien_te": "VND", "tran_ngay": 100000, "tran_cung": 50000}
                 ).status_code == 400
    assert _post(client, "/api/v5/qc/cai-dat/muc-tieu", {"tai_khoan": "111", "loai": "tin_nhan", "gia": 25000}
                 ).status_code == 200
    assert client.get("/api/v5/qc/cai-dat/trang", params={"tai_khoan": "111"}).json()["trang"] == [
        {"ma": "777", "ten": "Trang Shop A"}]
    assert _post(client, "/api/v5/qc/cai-dat/trang", {"tai_khoan": "111", "trang": "777"}).status_code == 200
    assert _post(client, "/api/v5/qc/cai-dat/trang", {"tai_khoan": "111", "trang": "999"}).status_code == 400
    conn.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, quan_ly) "
                 "VALUES ('501', '111', 'chien_dich', 'Thử', 'PAUSED', 0)")
    conn.commit()
    assert _post(client, "/api/v5/qc/cai-dat/giao", {"tai_khoan": "111", "chien_dich": ["501"]}).json()["so_giao"] == 1
    r = _post(client, "/api/v5/qc/cai-dat/quyen", {"vai": "facebook-ads", "tai_khoan": "111", "quyen": ["sua"]})
    assert r.json()["quyen"] == ["xem", "sua"] and quyen.quyen_cua(conn, "facebook-ads", "111") == {"xem", "sua"}
    assert _post(client, "/api/v5/qc/cai-dat/chay-thu", {"bat": True}).status_code == 200 and bao_ve.chay_thu(conn)
    st = client.get("/api/v5/qc/cai-dat").json()
    assert st["buoc"] == {"ket_noi": True, "tai_khoan": True, "tran": True, "giao": True, "vai": st["vai_bat"]}
    tk = st["tai_khoan"][0]
    assert tk["trang"] == {"ma": "777", "ten": "Trang Shop A"} and tk["chien_dich"][0]["quan_ly"] is True


def test_gioi_han_chi_tren_meta(env):
    client, conn, meta, _ = env
    _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ma_truy_cap": TOKEN})
    r = _post(client, "/api/v5/qc/cai-dat/gioi-han", {"tai_khoan": "111", "so": 3000000})
    assert r.status_code == 200, r.text
    post = [c for c in meta.lan_goi if c[0] == "POST" and c[1].endswith("act_111")]
    assert post and post[-1][2]["spend_cap"] == "3000000"


def test_nho_chuan_bi_mo_cua_chrome_hai_gio_cho_vai_quang_cao(env, monkeypatch):
    from datetime import timedelta

    from ai_office.hooks import office_hook

    client, conn, _meta, tmp = env
    lam = [("computer", {"action": "left_click", "coordinate": [1, 1]})]
    assert "Nhờ AI chuẩn bị" in office_hook._chrome_xet_chuan_bi_business(tmp, NOW, lam)
    r = _post(client, "/api/v5/qc/cai-dat/nho-chuan-bi", {})
    assert r.status_code == 200, r.text
    loi = conn.execute("SELECT content_text FROM channel_outbox ORDER BY id DESC LIMIT 1").fetchone()[0]
    assert "chuan-bi-business-meta" in loi and "Không bao giờ bấm Tạo mã" in loi
    assert office_hook._chrome_xet_chuan_bi_business(tmp, NOW + timedelta(minutes=30), lam) is None
    js = [("javascript_tool", {"text": "1"})]
    assert "không chạy mã trang" in office_hook._chrome_xet_chuan_bi_business(tmp, NOW, js)
    assert "Nhờ AI chuẩn bị" in office_hook._chrome_xet_chuan_bi_business(tmp, NOW + timedelta(hours=3), lam)


def test_noi_lan_dau_dat_san_muc_an_toan(env):
    client, conn, _meta, _ = env
    r = _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ma_truy_cap": TOKEN})
    assert r.status_code == 200, r.text
    da = r.json()["da_dat_san"]
    assert len(da) == 4 and "Chạy thử" in da[0] and "100.000đ" in da[1] and "150.000đ" in da[1]
    assert bao_ve.chay_thu(conn)
    assert tuple(conn.execute("SELECT tran_ngay, tran_cung, nghi_min, nghi_max FROM qc_tran WHERE tien_te = 'VND'"
                        ).fetchone()) == (100000, 150000, 5, 30)
    assert tuple(conn.execute("SELECT bat, trang_id FROM qc_tai_khoan WHERE ma = '111'").fetchone()) == (1, "777")
    st = client.get("/api/v5/qc/cai-dat").json()
    assert st["buoc"]["tai_khoan"] and st["buoc"]["tran"] and st["chay_thu"] is True


def test_noi_lai_khong_de_len_cai_chu_da_dat(env):
    client, conn, _meta, _ = env
    assert _post(client, "/api/v5/qc/cai-dat/chay-thu", {"bat": False}).status_code == 200
    assert _post(client, "/api/v5/qc/cai-dat/tran", {"tien_te": "VND", "tran_ngay": 50000}).status_code == 200
    r = _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ma_truy_cap": TOKEN})
    assert not any("Chạy thử" in x or "trần" in x for x in r.json()["da_dat_san"])
    assert bao_ve.chay_thu(conn) is False
    assert tuple(conn.execute("SELECT tran_ngay, tran_cung FROM qc_tran WHERE tien_te = 'VND'").fetchone()) == (50000, 50000)
    assert _post(client, "/api/v5/qc/cai-dat/tai-khoan", {"tai_khoan": "111", "bat": False}).status_code == 200
    r = _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ten": "Meta", "ma_truy_cap": TOKEN})
    assert r.status_code == 200, r.text
    assert r.json()["da_dat_san"] == []
    assert tuple(conn.execute("SELECT bat FROM qc_tai_khoan WHERE ma = '111'").fetchone()) == (0,)  # chủ đã tắt: giữ tắt


def test_nhieu_tai_khoan_nhieu_trang_hoac_tien_la_thi_de_chu_chon(env):
    client, conn, meta, _ = env
    meta.them_tai_khoan("222", "Shop B", "USD", lech_gio=7)
    meta.trang_gia.append({"id": "888", "name": "Trang B"})
    r = _post(client, "/api/v5/qc/cai-dat/ket-noi", {"ma_truy_cap": TOKEN})
    da = r.json()["da_dat_san"]
    assert len(da) == 2 and "Chạy thử" in da[0] and "VND" not in da[1]  # trần VND có sẵn, USD không đặt
    assert conn.execute("SELECT COUNT(*) FROM qc_tai_khoan WHERE bat = 1").fetchone()[0] == 0
    assert conn.execute("SELECT 1 FROM qc_tran WHERE tien_te = 'USD'").fetchone() is None
