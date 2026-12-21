"""Meta giả lập: máy chủ HTTP cục bộ (127.0.0.1, cổng ngẫu nhiên) cho test, không gọi mạng thật."""

from __future__ import annotations

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable

import pytest

_BANG_CAP = {"campaigns": "campaign", "adsets": "adset", "ads": "ad"}
_LOAI = {"campaign": "Campaign", "adset": "AdSet", "ad": "Ad"}
_TRUONG_HOP_LE = {
    "campaign": {"id", "name", "status", "daily_budget", "lifetime_budget", "account_id"},
    "adset": {"id", "name", "status", "daily_budget", "lifetime_budget", "bid_amount", "campaign_id", "account_id"},
    "ad": {"id", "name", "status", "adset_id", "campaign_id", "account_id"},
}


class MetaGia:
    def __init__(self) -> None:
        self.doi_tuong: dict[str, dict] = {}  # id -> trường kiểu Meta (+ "cap": campaign|adset|ad)
        self.tai_khoan_gia: dict[str, dict] = {}  # account_id -> {account_id, name, currency, account_status}
        self.trang_gia: list[dict] = []  # me/accounts
        self.kho: dict[str, dict] = {}  # video, ảnh, mẫu đã tải hoặc tạo
        self.video_status = "ready"
        self.insights: dict[str, list[dict]] = {}  # account_id -> các dòng insights
        self.lan_goi: list[tuple[str, str, dict]] = []
        self.lan_goi_tho: list[str] = []  # đường dẫn thô kèm query, đúng như máy khách gửi
        self.http_tho: int | None = None  # một lần: trả mã HTTP này với thân không phải JSON
        self.token_vao_next: str | None = None  # nhét access_token này vào liên kết paging.next
        self.tieu_de_xac_thuc: list[str] = []
        self.loi_tiep: str | None = None
        self.thong_bao_loi: str | None = None
        self.ngat_tiep = False
        self.khi_goi: Callable[[str, str, dict], None] | None = None
        self.kich_thuoc_trang = 100
        self._may: ThreadingHTTPServer | None = None
        self._luong: threading.Thread | None = None
        self.goc = ""

    # ---- gieo dữ liệu ----
    def them_tai_khoan(
        self, ma: str, ten: str, tien_te: str, trang_thai: str = "1", lech_gio: float | None = None
    ) -> None:
        self.tai_khoan_gia[ma] = {"account_id": ma, "name": ten, "currency": tien_te, "account_status": trang_thai}
        if lech_gio is not None:  # Meta trả số giờ lệch UTC của múi giờ tài khoản (vd. -8, 7, 5.5)
            self.tai_khoan_gia[ma]["timezone_offset_hours_utc"] = lech_gio

    # ---- vòng đời ----
    def __enter__(self) -> "MetaGia":
        gia = self

        class XuLy(BaseHTTPRequestHandler):
            def log_message(self, *a: object) -> None:  # im lặng
                pass

            def _tra(self, ma: int, du_lieu: dict) -> None:
                body = json.dumps(du_lieu).encode()
                self.send_response(ma)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def _xu_ly(self, method: str) -> None:
                u = urllib.parse.urlsplit(self.path)
                if method == "POST":
                    n = int(self.headers.get("Content-Length") or 0)
                    tho = self.rfile.read(n)
                    if "multipart/form-data" in (self.headers.get("Content-Type") or ""):
                        form = {"source": str(len(tho))}
                    else:
                        form = {k: v[0] for k, v in urllib.parse.parse_qs(tho.decode()).items()}
                else:
                    form = {k: v[0] for k, v in urllib.parse.parse_qs(u.query).items()}
                gia.lan_goi.append((method, u.path, form))
                gia.lan_goi_tho.append(self.path)
                gia.tieu_de_xac_thuc.append(self.headers.get("Authorization", ""))
                if gia.khi_goi:
                    gia.khi_goi(method, u.path, form)
                if gia.http_tho is not None:
                    ma, gia.http_tho = gia.http_tho, None
                    body = b"<html>upstream error</html>"
                    self.send_response(ma)
                    self.send_header("Content-Length", str(len(body)))
                    self.end_headers()
                    self.wfile.write(body)
                    return
                if gia.loi_tiep is not None:
                    ma, gia.loi_tiep = gia.loi_tiep, None
                    msg = gia.thong_bao_loi or (
                        "Unsupported request: object does not exist" if ma == "100" else "Loi gia lap")
                    gia.thong_bao_loi = None
                    return self._tra(401 if ma in ("190", "102") else 400,
                                     {"error": {"message": msg, "code": int(ma)}})
                phan = [p for p in u.path.split("/") if p]
                phan = phan[1:]  # bỏ phiên bản
                if method == "POST":
                    return self._ghi(phan, form)
                self._doc(phan, form, u)

            def _tao(self, tk: str, canh: str, form: dict) -> None:
                if tk not in gia.tai_khoan_gia:
                    return self._tra(400, {"error": {"message": "Object does not exist", "code": 100}})
                ma = f"{canh}-{len(gia.kho) + len(gia.doi_tuong) + 1}"
                if canh in _BANG_CAP:
                    gia.doi_tuong[ma] = {**form, "id": ma, "cap": _BANG_CAP[canh], "account_id": tk}
                else:
                    gia.kho[ma] = {**form, "id": ma}
                if gia.ngat_tiep:
                    return self._ngat()
                self._tra(200, {"images": {"bytes": {"hash": ma}}} if canh == "adimages" else {"id": ma})

            def _ngat(self) -> None:
                """Đã nhận lệnh rồi mới đứt mạng."""
                gia.ngat_tiep = False
                self.close_connection = True
                try:
                    self.connection.shutdown(2)
                except OSError:
                    pass

            def _ghi(self, phan: list[str], form: dict) -> None:
                if len(phan) == 2 and phan[0].startswith("act_"):
                    return self._tao(phan[0][4:], phan[1], form)
                if len(phan) == 1 and phan[0].startswith("act_") and phan[0][4:] in gia.tai_khoan_gia:
                    # Giới hạn chi tiêu của tài khoản (spend_cap).
                    gia.tai_khoan_gia[phan[0][4:]].update({k: v for k, v in form.items() if k == "spend_cap"})
                    return self._tra(200, {"success": True})
                ob = gia.doi_tuong.get(phan[0]) if phan else None
                if ob is None:
                    return self._tra(400, {"error": {"message": "Object does not exist", "code": 100}})
                for k in ("status", "daily_budget", "bid_amount"):
                    if k in form:
                        ob[k] = form[k]
                if gia.ngat_tiep:
                    return self._ngat()
                self._tra(200, {"success": True})

            def _trang(self, hang: list[dict], form: dict, u: urllib.parse.SplitResult) -> None:
                bd = int(form.get("after", 0))
                out = {"data": hang[bd:bd + gia.kich_thuoc_trang]}
                if bd + gia.kich_thuoc_trang < len(hang):
                    q = dict(form)
                    q["after"] = str(bd + gia.kich_thuoc_trang)
                    if gia.token_vao_next:
                        q["access_token"] = gia.token_vao_next
                    out["paging"] = {"next": f"{gia.goc}{u.path}?{urllib.parse.urlencode(q)}"}
                self._tra(200, out)

            def _doc(self, phan: list[str], form: dict, u: urllib.parse.SplitResult) -> None:
                truong = [t for t in form.get("fields", "").split(",") if t]

                def loc(h: dict) -> dict:
                    return {k: v for k, v in h.items() if k != "cap" and (not truong or k in truong or k == "id")}

                if phan == ["me", "adaccounts"]:
                    return self._trang([loc(a) for a in gia.tai_khoan_gia.values()], form, u)
                if phan == ["me", "accounts"]:
                    return self._trang(gia.trang_gia, form, u)
                if phan and phan[0] in gia.kho:
                    return self._tra(200, {"id": phan[0], "status": {"video_status": gia.video_status},
                                           "picture": "https://anh.test/bia.jpg"})
                if phan and phan[0].startswith("act_"):
                    tk = phan[0][4:]
                    if len(phan) == 1:
                        a = gia.tai_khoan_gia.get(tk)
                        if a is None:
                            return self._tra(400, {"error": {"message": "Object does not exist", "code": 100}})
                        return self._tra(200, {**loc(a), "id": phan[0]})
                    if phan[1] in _BANG_CAP:
                        loi = self._kiem_truong(_BANG_CAP[phan[1]], truong)
                        if loi:
                            return self._tra(400, loi)
                        hang = [loc(o) for o in gia.doi_tuong.values()
                                if o.get("account_id") == tk and o.get("cap") == _BANG_CAP[phan[1]]]
                        return self._trang(hang, form, u)
                    if phan[1] == "insights":
                        return self._trang(list(gia.insights.get(tk, [])), form, u)
                ob = gia.doi_tuong.get(phan[0]) if phan else None
                if ob is None:
                    return self._tra(400, {"error": {"message": "Object does not exist", "code": 100}})
                loi = self._kiem_truong(ob.get("cap", ""), truong)
                if loi:
                    return self._tra(400, loi)
                kq = loc(ob)
                if form.get("metadata") == "1":
                    kq["metadata"] = {"type": _LOAI.get(ob.get("cap", ""), "")}
                self._tra(200, kq)

            def _kiem_truong(self, cap: str, truong: list[str]) -> dict | None:
                for t in truong:
                    if cap in _TRUONG_HOP_LE and t not in _TRUONG_HOP_LE[cap]:
                        return {"error": {"code": 100, "message": (
                            f"(#100) Tried accessing nonexisting field ({t}) on node type ({_LOAI[cap]})")}}
                return None

            def do_GET(self) -> None:
                self._xu_ly("GET")

            def do_POST(self) -> None:
                self._xu_ly("POST")

        self._may = ThreadingHTTPServer(("127.0.0.1", 0), XuLy)
        self._may.daemon_threads = True
        self.goc = f"http://127.0.0.1:{self._may.server_address[1]}"
        self._luong = threading.Thread(target=self._may.serve_forever, daemon=True)
        self._luong.start()
        return self

    def __exit__(self, *a: object) -> None:
        if self._may:
            self._may.shutdown()
            self._may.server_close()


@pytest.fixture
def meta_gia():
    with MetaGia() as m:
        yield m
