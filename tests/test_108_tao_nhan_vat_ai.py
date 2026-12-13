"""Nút Tạo nhân vật bằng AI (13/12/2026): mã Google của chủ, 4 ảnh mỗi lượt, trần ngày, không lộ mã. Google giả, không ra mạng."""
from __future__ import annotations

import base64
import io
import json
import threading
import urllib.error
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from PIL import Image

from ai_office import tao_nhan_vat as tnv
from ai_office import thu_vien_video as tv
from ai_office.webapp.chu_routes import TIEU_DE_CHU
from ai_office.webapp.server import _is_lock_free_api_path
from ai_office.webapp.tao_nhan_vat_routes import router

MA = "AIza" + "x" * 35
MA_CHU = "ma-chu-thu-0123456789"
DU = {"gioi": "nu", "tuoi": "26-35", "mo_ta": "chủ tiệm tạp hoá, cười hiền", "toc": "tóc ngang vai", "trang_phuc": ""}


def _png() -> bytes:
    ra = io.BytesIO()
    Image.new("RGB", (864, 1152), "tan").save(ra, "PNG")
    return ra.getvalue()


class Google:
    """`loi`: lỗi trả cho từng lời gọi tạo ảnh, theo thứ tự; hết danh sách thì trả ảnh."""

    def __init__(self) -> None:
        self.goi: list[tuple[str, dict[str, Any] | None, str | None]] = []
        self.loi: list[tuple[int, str]] = []
        self.khong_co: set[str] = set()
        self.rong = False
        self._khoa = threading.Lock()

    def __call__(self, req: Any, timeout: float) -> Any:
        than = json.loads(req.data) if req.data else None
        with self._khoa:
            self.goi.append((req.full_url, than, req.get_header("X-goog-api-key")))
            loi = self.loi.pop(0) if than is not None and self.loi else None
        if any(m in req.full_url for m in self.khong_co):
            loi = (404, "not found")
        if loi:
            raise urllib.error.HTTPError(req.full_url, loi[0], "x", {}, io.BytesIO(loi[1].encode()))  # type: ignore[arg-type]
        phan = [{"text": "nghĩ", "thought": True}]
        if not self.rong:
            phan.append({"inlineData": {"mimeType": "image/png", "data": base64.b64encode(_png()).decode()}})
        return io.BytesIO(json.dumps({"candidates": [{"content": {"parts": phan}}]}).encode())


def _san(tmp_path: Path) -> tuple[Path, Path, Google]:
    g = Google()
    tnv.cai_ma(f" {MA}\n", tmp_path / "home", mo=g)
    g.goi.clear()
    return tmp_path / "ws", tmp_path / "home", g


def test_cai_ma_kiem_truoc_khi_luu(tmp_path: Path) -> None:
    g = Google()
    with pytest.raises(ValueError, match="đúng dạng"):
        tnv.cai_ma("abc", tmp_path, mo=g)
    assert g.goi == []

    def tu_choi(req: Any, _t: float) -> Any:
        raise urllib.error.HTTPError(req.full_url, 400, "x", {}, io.BytesIO(b'{"reason": "API_KEY_INVALID"}'))  # type: ignore[arg-type]

    with pytest.raises(ValueError, match="không nhận mã") as e:
        tnv.cai_ma(MA, tmp_path, mo=tu_choi)
    assert MA not in str(e.value) and not tnv.trang_thai(tmp_path)["co_ma"]
    tt = tnv.cai_ma(MA, tmp_path, mo=g)
    assert tt["co_ma"] and MA not in json.dumps(tt)
    assert all(MA not in url for url, _, _ in g.goi) and g.goi[0][1] is None  # mã đi ở tiêu đề, kiểm không tạo ảnh
    assert tnv.bo_ma(tmp_path)["co_ma"] is False


def test_tao_bon_anh_vao_thu_muc_tam(tmp_path: Path) -> None:
    ws, home, g = _san(tmp_path)
    kq = tnv.tao(ws, DU, home, mo=g)
    assert len(kq["anh"]) == 4 and kq["con_lai_hom_nay"] == tnv.TRAN_NGAY - 4
    assert all((ws / tv.THU_MUC_TAM / a["tep"]).read_bytes() == _png() for a in kq["anh"])
    than = g.goi[0][1]
    assert than is not None and than["generationConfig"]["imageConfig"] == {"aspectRatio": "3:4", "imageSize": "1K"}
    assert {k for _, _, k in g.goi} == {MA}


def test_hong_mot_anh_van_tra_ba_anh_va_chi_dem_ba(tmp_path: Path) -> None:
    ws, home, g = _san(tmp_path)
    g.loi = [(503, "busy")]
    kq = tnv.tao(ws, DU, home, mo=g)
    assert len(kq["anh"]) == 3 and kq["con_lai_hom_nay"] == tnv.TRAN_NGAY - 3


@pytest.mark.parametrize(
    ("ma", "than", "cau"),
    [(429, "quota", "thanh toán"), (400, "billing not enabled", "thanh toán"), (403, "x", "không nhận mã"), (400, "x", "lỗi 400")],
)
def test_loi_google_thanh_cau_tieng_viet(tmp_path: Path, ma: int, than: str, cau: str) -> None:
    ws, home, g = _san(tmp_path)
    g.loi = [(ma, than)] * 4
    with pytest.raises(ValueError, match=cau) as e:
        tnv.tao(ws, DU, home, mo=g)
    assert MA not in str(e.value) and tnv.trang_thai(home)["con_lai_hom_nay"] == tnv.TRAN_NGAY


def test_google_chan_mo_ta_va_mau_cu(tmp_path: Path) -> None:
    ws, home, g = _san(tmp_path)
    g.rong = True
    with pytest.raises(ValueError, match="không tạo ảnh cho mô tả"):
        tnv.tao(ws, DU, home, mo=g)
    g.rong, g.khong_co = False, {tnv.MAU_ANH[0]}
    assert len(tnv.tao(ws, DU, home, mo=g)["anh"]) == 4  # mẫu mới chưa mở: lùi về mẫu trước


def test_tran_ngay_va_chua_co_ma(tmp_path: Path) -> None:
    ws, home, g = _san(tmp_path)
    tnv._cong_dem(home, tnv.TRAN_NGAY - 3)
    with pytest.raises(ValueError, match="trần"):
        tnv.tao(ws, DU, home, mo=g)
    assert g.goi == []
    with pytest.raises(ValueError, match="Chưa có mã"):
        tnv.tao(ws, DU, tmp_path / "khac", mo=g)


def test_mot_luot_mot_luc(tmp_path: Path) -> None:
    ws, home, g = _san(tmp_path)
    assert tnv._DANG_TAO.acquire(blocking=False)
    try:
        with pytest.raises(ValueError, match="lượt ảnh khác"):
            tnv.tao(ws, DU, home, mo=g)
    finally:
        tnv._DANG_TAO.release()
    assert len(tnv.tao(ws, DU, home, mo=g)["anh"]) == 4


def test_mo_ta_nguoi_lon_khong_giong_ai_that() -> None:
    chu = tnv.viet_mo_ta({**DU, "mo_ta": 'cười "hiền"'})
    assert "adult" in chu and "must not resemble any real" in chu and "cười 'hiền'" in chu and "tóc ngang vai" in chu
    for xau in ("giống Sơn Tùng", "mặt giống hệt ca sĩ Mỹ Tâm", "trông như Lan Ngọc"):
        with pytest.raises(ValueError, match="người có thật"):
            tnv.viet_mo_ta({**DU, "mo_ta": xau})
    for duoc in ("hiền như cô giáo", "dáng giống người mẫu", "Như một chủ quán"):
        tnv.viet_mo_ta({**DU, "mo_ta": duoc})
    for sai in ({"tuoi": "12-17"}, {"gioi": ""}, {"mo_ta": "a" * 401}):
        with pytest.raises(ValueError):
            tnv.viet_mo_ta({**DU, **sai})


def test_api_chi_chu_va_khong_giu_khoa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    app = FastAPI()
    app.include_router(router)
    app.state.ai_office_home = tmp_path
    app.state.chu_secret = MA_CHU
    tc = TestClient(app)
    for duong in ("ma", "mo-ta", "anh"):
        assert tc.post(f"/api/v6/tao-nhan-vat/{duong}", json={"ma": "", **DU}).status_code == 403
        assert duong == "mo-ta" or _is_lock_free_api_path("POST", f"/api/v6/tao-nhan-vat/{duong}")  # chờ Google lâu
    hdr = {TIEU_DE_CHU: MA_CHU}
    assert "fictional adult" in tc.post("/api/v6/tao-nhan-vat/mo-ta", json=DU, headers=hdr).json()["mo_ta"]
    monkeypatch.setattr(tnv.cai_ma, "__kwdefaults__", {"mo": Google()})
    r = tc.post("/api/v6/tao-nhan-vat/ma", json={"ma": MA}, headers=hdr)
    assert r.json()["co_ma"] is True and MA not in r.text and MA not in tc.get("/api/v6/tao-nhan-vat").text
    assert tc.post("/api/v6/tao-nhan-vat/ma", json={"ma": ""}, headers=hdr).json()["co_ma"] is False
