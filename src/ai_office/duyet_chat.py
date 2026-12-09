"""Chủ duyệt bằng gõ chữ trong chat: `Duyệt <mã>` / `Sửa <mã>: <lý do>` / `Bác bỏ <mã>`, mỗi lệnh một dòng.

Hook `UserPromptSubmit` (`hooks/office_hook.py`) gọi `xu_ly_prompt` với đúng prompt vừa gửi, trước khi AI đọc.
Chỉ nhận chữ chủ tự gõ: tin do đoạn chat khác chuyển tới (`<cross-session-message`), thông báo hệ thống và mọi lượt
chạy ẩn `claude -p` (`AI_OFFICE_HEADLESS=1`, do `headless_runner` đặt) đều bị bỏ qua, vì prompt của chúng có thể
chứa chữ do AI viết.

Không viết lại logic duyệt: lời duyệt đi đúng hai đường của nút web (`/api/decisions/verdict` và
`/api/v4/tasks/{mã}/ceo-verdict`), kèm tiêu đề chủ như bot Telegram (`owner_telegram.OfficeApi`). Kết quả là một
đoạn chữ cho AI; chỉ dòng "Đã ghi …" mới là lời duyệt đã có hiệu lực. Bài Fanpage tuần không duyệt bằng chat.
"""

from __future__ import annotations

import os
import re
import time
import urllib.parse
from collections.abc import Mapping
from dataclasses import dataclass
from typing import Any

from .text_vn import fold_vn, nfc

# Phần đầu do ứng dụng gắn vào prompt (so sau `lstrip()`): tin chuyển tới, thông báo hệ thống, lệnh nội bộ.
PHAN_DAU_HE_THONG: tuple[str, ...] = (
    "Another Claude session sent a message",
    "<cross-session-message",
    "<task-notification",
    "<system-reminder",
    "<side-sessions-event",
    "<ci-monitor-event",
    "<command-name>",
    "<local-command",
    "Background (from the session",
)
THE_CHUYEN_TOI = "<cross-session-message"

ACTOR = "Chủ (chat)"
NGUON = "chat"
TOI_DA_LENH = 10
HAN_GIO = 5.0  # giây: tổng thời gian chờ máy chủ cho cả lượt, để hook không treo lượt gõ của chủ

_MA = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"
_TU_DAU_RE = re.compile(r"(\S+)\s+(.+)\Z")
_SAU_DUYET_RE = re.compile(rf"(?P<ma>{_MA})\Z")
_SAU_SUA_RE = re.compile(rf"(?P<ma>{_MA})(?:\s*[:\-–]\s*(?P<ly_do>.*))?\Z")
_SAU_BAC_BO_RE = re.compile(rf"(?P<ma>{_MA})(?:\s*:\s*(?P<ly_do>.*))?\Z")
_MA_QUYET_DINH_RE = re.compile(r"^(?:DEC|RED|YEL)-", re.IGNORECASE)
# Mã bài Fanpage trong lo-bai.json: "T" + ngày thứ Hai MMDD + số thứ tự (T1214-02, skill lich-noi-dung-tuan).
_MA_BAI_FANPAGE_RE = re.compile(r"^T\d{4}-\d{2}$", re.IGNORECASE)

_ACTION = {"duyet": "approve", "sua": "revise", "bac_bo": "reject"}
_VERDICT_PHIEU = {"duyet": "DUYỆT", "sua": "SỬA", "bac_bo": "BÁC BỎ"}
_NHAN = {"duyet": "DUYỆT", "sua": "YÊU CẦU SỬA", "bac_bo": "BÁC BỎ"}
_DA_XU_LY = {"approved": "đã duyệt", "rejected": "đã bác bỏ", "changes_requested": "đã yêu cầu sửa"}

CAU_FANPAGE = (
    "Bài Fanpage duyệt bằng nút Đồng ý trên thẻ Tuần này (lời đồng ý gắn với đúng nội dung bài); "
    "gõ trong chat không ghi gì."
)


@dataclass(frozen=True)
class LenhDuyet:
    hanh_dong: str  # "duyet" | "sua" | "bac_bo"
    ma: str
    ly_do: str
    nguyen_van: str


def la_chu_go(prompt: str, *, env: Mapping[str, str] | None = None) -> bool:
    """Prompt do chủ tự gõ? Sai khi rỗng, mang phần đầu do ứng dụng gắn, chứa tin chuyển tới, hoặc là lượt chạy ẩn."""
    moi_truong = os.environ if env is None else env
    if moi_truong.get("AI_OFFICE_HEADLESS") == "1":
        return False
    text = nfc(prompt or "")
    dau = text.lstrip()
    if not dau:
        return False
    if dau.lower().startswith(tuple(p.lower() for p in PHAN_DAU_HE_THONG)):
        return False
    return THE_CHUYEN_TOI not in text.lower()


def _mot_dong(dong: str) -> LenhDuyet | None:
    m = _TU_DAU_RE.match(dong)
    if not m:
        return None
    tu, con = fold_vn(m.group(1)), m.group(2)
    if tu == "duyet":
        hanh_dong, mau = "duyet", _SAU_DUYET_RE
    elif tu == "sua":
        hanh_dong, mau = "sua", _SAU_SUA_RE
    elif tu == "bac":
        m2 = _TU_DAU_RE.match(con)
        if not m2 or fold_vn(m2.group(1)) != "bo":
            return None
        hanh_dong, mau, con = "bac_bo", _SAU_BAC_BO_RE, m2.group(2)
    else:
        return None
    m3 = mau.match(con)
    if not m3:
        return None
    return LenhDuyet(hanh_dong, m3.group("ma"), (m3.groupdict().get("ly_do") or "").strip(), dong)


def tach_lenh(prompt: str) -> list[LenhDuyet]:
    """Các dòng khớp TRỌN một lệnh duyệt (không nhận lệnh giữa câu hay trong trích dẫn); bỏ trùng, giữ dòng đầu."""
    out: list[LenhDuyet] = []
    da_co: set[tuple[str, str]] = set()
    for raw in nfc(prompt or "").splitlines():
        dong = raw.strip()
        lenh = _mot_dong(dong) if dong else None
        if lenh is None or (lenh.hanh_dong, lenh.ma) in da_co:
            continue
        da_co.add((lenh.hanh_dong, lenh.ma))
        out.append(lenh)
    return out


def _ghi_chu(lenh: LenhDuyet) -> str:
    note = f"Chủ gõ trong chat: {lenh.nguyen_van}"
    return f"{note}. Lý do: {lenh.ly_do}" if lenh.ly_do else note


def _than_de_xuat(lenh: LenhDuyet, decision_id: str) -> dict[str, Any]:
    return {
        "decision_id": decision_id,
        "action": _ACTION[lenh.hanh_dong],
        "actor_name": ACTOR,
        "note": _ghi_chu(lenh),
        "nguon": NGUON,
    }


def _q(ma: str) -> str:
    return urllib.parse.quote(ma, safe="")


def _chi_tiet_loi(exc: BaseException) -> str:
    text = nfc(str(exc)).strip()
    return (text[:200] if text else type(exc).__name__) or "lỗi không rõ"


def _ghi_de_xuat_theo_ma(lenh: LenhDuyet, api: Any) -> str:
    """Mã DEC-/RED-/YEL-: như bot Telegram, chỉ ghi khi đề xuất còn chờ (không ghi đè lời đã quyết)."""
    did = lenh.ma.upper()
    ds = api.get("/api/decisions").get("decisions") or []
    hien = next((d for d in ds if str(d.get("decision_id", "")).upper() == did), None)
    if hien is None:
        return f"Không có đề xuất {did} trong ops/DECISIONS.md; không ghi gì."
    if hien.get("state") != "pending":
        da = _DA_XU_LY.get(str(hien.get("state")), "đã quyết")
        return f"Đề xuất {did} đã được xử lý trước đó ({da}); không ghi lại."
    res = api.post("/api/decisions/verdict", _than_de_xuat(lenh, did))
    if res.get("idempotent_noop"):
        return f"Đề xuất {did} đã được xử lý trước đó; không ghi lại."
    return f"Đã ghi {res.get('verdict_label') or _NHAN[lenh.hanh_dong]} cho đề xuất {did}."


def ap_lenh(lenh: LenhDuyet, *, api: Any) -> str:
    """Áp một lệnh qua đường của nút web; trả một câu tiếng Việt. Chỉ câu "Đã ghi …" là lời duyệt đã có hiệu lực."""
    ma = lenh.ma
    try:
        if _MA_QUYET_DINH_RE.match(ma):
            return _ghi_de_xuat_theo_ma(lenh, api)
        try:
            phieu = api.get(f"/api/v6/phieu/{_q(ma)}").get("phieu") or {}
        except Exception as exc:  # noqa: BLE001 - 404 là "không có phiếu", lỗi khác xử lý ở dưới
            if getattr(exc, "status", None) != 404:
                raise
            if _MA_BAI_FANPAGE_RE.match(ma):
                return f"{ma}: {CAU_FANPAGE}"
            return f"Không có phiếu {ma}; không ghi gì."
        if phieu.get("trang_thai_goc") != "awaiting_ceo":
            dang = phieu.get("nhan_trang_thai") or phieu.get("trang_thai_goc") or "không rõ"
            return f"Phiếu {ma} không chờ anh/chị duyệt (đang: {dang}); không ghi gì."
        did = str(phieu.get("decision_id") or "").strip()
        if did:
            res = api.post("/api/decisions/verdict", _than_de_xuat(lenh, did))
            if res.get("idempotent_noop"):
                return f"Phiếu {ma} (đề xuất {did}) đã được xử lý trước đó; không ghi lại."
            return f"Đã ghi {res.get('verdict_label') or _NHAN[lenh.hanh_dong]} cho phiếu {ma} (đề xuất {did})."
        api.post(
            f"/api/v4/tasks/{_q(ma)}/ceo-verdict",
            {"verdict": _VERDICT_PHIEU[lenh.hanh_dong], "note": _ghi_chu(lenh), "actor_name": ACTOR},
        )
        return f"Đã ghi {_NHAN[lenh.hanh_dong]} cho phiếu {ma}."
    except Exception as exc:  # noqa: BLE001 - mọi lỗi máy chủ đều thành câu "chưa nhận"
        return (
            f"Máy chủ văn phòng chưa nhận lời duyệt {ma} ({_chi_tiet_loi(exc)}). "
            "Anh/chị bấm nút trên Hộp thư sau nhé."
        )


class _ChuaGoi(RuntimeError):
    """Không gọi máy chủ (hết giờ chờ của lượt, máy chủ vừa không trả lời, hoặc chạy thử)."""


class _KhongGoi:
    """`api` khi chạy thử (`AI_OFFICE_DISABLE_HTTP_PUSH=1`): không bao giờ chạm :8080 thật của máy."""

    def get(self, path: str) -> dict[str, Any]:
        raise _ChuaGoi("chế độ chạy thử, không gọi máy chủ")

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        raise _ChuaGoi("chế độ chạy thử, không gọi máy chủ")


class _GoiCoHan:
    """Bọc `api`: cả lượt chờ tối đa `HAN_GIO` giây; máy chủ không trả lời (không phải lỗi HTTP) thì thôi gọi tiếp."""

    def __init__(self, api: Any, *, dat_gio: bool, han: float = HAN_GIO) -> None:
        self._api = api
        self._dat_gio = dat_gio
        self._het = time.monotonic() + han
        self._loi: str | None = None

    def _truoc(self) -> None:
        if self._loi is not None:
            raise _ChuaGoi(self._loi)
        con = self._het - time.monotonic()
        if con < 0.2:
            raise _ChuaGoi("hết thời gian chờ máy chủ")
        if self._dat_gio and hasattr(self._api, "timeout"):
            self._api.timeout = min(HAN_GIO, con)

    def _goi(self, fn: Any) -> dict[str, Any]:
        self._truoc()
        try:
            return fn()
        except Exception as exc:
            if getattr(exc, "status", None) is None:
                self._loi = _chi_tiet_loi(exc)
            raise

    def get(self, path: str) -> dict[str, Any]:
        return self._goi(lambda: self._api.get(path))

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        return self._goi(lambda: self._api.post(path, body))


def xu_ly_prompt(prompt: str, *, api: Any = None, env: Mapping[str, str] | None = None) -> str | None:
    """Đoạn "Hệ thống duyệt qua chat: …" cho AI, hoặc None khi không phải chủ gõ hay không có lệnh nào."""
    moi_truong = os.environ if env is None else env
    if not la_chu_go(prompt, env=moi_truong):
        return None
    lenh = tach_lenh(prompt)
    if not lenh:
        return None
    tu_tao = api is None
    if api is None:
        if moi_truong.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
            api = _KhongGoi()
        else:
            from .owner_telegram import OfficeApi

            api = OfficeApi(timeout=HAN_GIO)
    goi = _GoiCoHan(api, dat_gio=tu_tao)
    dong = [ap_lenh(x, api=goi) for x in lenh[:TOI_DA_LENH]]
    if len(lenh) > TOI_DA_LENH:
        con = len(lenh) - TOI_DA_LENH
        dong.append(f"Còn {con} lệnh chưa xử lý: mỗi tin tối đa {TOI_DA_LENH} lệnh, anh/chị gửi tiếp ở tin sau.")
    return "Hệ thống duyệt qua chat:\n" + "\n".join(f"- {d}" for d in dong)
