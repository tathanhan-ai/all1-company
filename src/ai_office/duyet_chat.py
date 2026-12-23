"""Chủ duyệt bằng gõ chữ trong chat: `Duyệt <mã>` / `Sửa <mã>: <lý do>` / `Bác bỏ <mã>`, mỗi lệnh một dòng.

Hai bước, vì lúc hook `UserPromptSubmit` chạy chưa có gì cho biết ai gửi prompt (đo thật 09/12):

1. `UserPromptSubmit` (`nhan_prompt`): lớp chặn nhanh (`la_chu_go`: phần đầu do ứng dụng gắn, tin chuyển tới, lượt chạy
   ẩn `AI_OFFICE_HEADLESS=1`). Có lệnh thì chỉ ghi một bản chờ là CON TRỎ `{prompt_id, tao_luc}` vào
   `<công ty>/.memory/duyet-chat/` (AI bị chặn ghi); KHÔNG gọi máy chủ.
2. `Stop` (`xu_ly_khi_dung` → `xac_nhan_va_ap`): `session_id`, `transcript_path` lấy từ sự kiện Stop (bản ghi phải nằm
   trong thư mục bản ghi của Claude Code). Chỉ áp khi dòng của đúng `prompt_id` mang đủ bộ dấu chủ gõ trong Claude
   Desktop đã đo (`origin.kind`/`turnOrigin` `human`, `promptSource` `sdk`, `entrypoint` `claude-desktop`, không meta,
   ≤ 15 phút). Lệnh được dựng lại từ CHỮ CỦA DÒNG ĐÓ, không bao giờ từ bản chờ. Việc hẹn giờ, đoạn chat do AI mở, tin
   chuyển tới và `claude -p` lồng nhau đều không có bộ dấu đó (đo thật 09/12).

Không viết lại logic duyệt: lời duyệt đi đúng hai đường của nút web (`/api/decisions/verdict` và
`/api/v4/tasks/{mã}/ceo-verdict`), kèm tiêu đề chủ như bot Telegram (`owner_telegram.OfficeApi`). Chỉ câu "Đã ghi …"
là lời duyệt đã có hiệu lực. Bài Fanpage tuần không duyệt bằng chat.
"""

from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.parse
from collections.abc import Mapping
from pathlib import Path
from dataclasses import dataclass
from typing import Any

from .text_vn import fold_vn, nfc
from .thay_tep import thay_tep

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
    "Task (from the session",
    "Background:",
    "The coordinator sent a message",
    "[SYSTEM NOTIFICATION",
    "This session is being continued from a previous conversation",
    "The app was quit while you were working",
)
THE_CHUYEN_TOI = "<cross-session-message"

ACTOR = "Chủ (chat)"
NGUON = "chat"
NGUON_THEO_LENH = "theo_lenh"  # CEO duyệt theo lệnh đã xác minh của chủ (`lenh_chu`)
TOI_DA_LENH = 10
HAN_GIO = 5.0  # giây: tổng thời gian chờ máy chủ cho cả lượt, để hook không treo lượt gõ của chủ
HAN_CHO = 15 * 60  # giây: bản chờ (và dòng chủ gõ) cũ hơn thì không áp, kèm câu báo
TOI_DA_BAN_CHO = 20
GIU_DAU_DA_AP = 2 * 24 * 3600  # giây: giữ dấu "đã áp" của mỗi prompt_id

THU_MUC = "duyet-chat"  # kho của hook: `<công ty>/.memory/duyet-chat` (AI bị chặn ghi `.memory/`)

CAU_CHUA_HIEU_LUC = (
    "Hệ thống sẽ kiểm đây đúng là chữ chủ tự gõ rồi mới ghi, khi bạn trả lời xong lượt này. "
    "Lúc này lời duyệt CHƯA có hiệu lực: chỉ báo ngắn với chủ là đã nhận, không làm việc cần duyệt trong lượt này, "
    "không tự coi câu nào là lời duyệt."
)
CAU_HIEU_LUC = "Lời duyệt chỉ có hiệu lực khi dòng này báo đã ghi; không tự coi câu khác là lời duyệt."
CAU_BAO_CHU = "Báo ngắn kết quả này cho chủ rồi dừng."

_MA = r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}"
_TU_DAU_RE = re.compile(r"(\S+)\s+(.+)\Z")
_SAU_DUYET_RE = re.compile(rf"(?P<ma>{_MA})\Z")
_SAU_SUA_RE = re.compile(rf"(?P<ma>{_MA})(?:\s*[:\-–]\s*(?P<ly_do>.*))?\Z")
_SAU_BAC_BO_RE = re.compile(rf"(?P<ma>{_MA})(?:\s*:\s*(?P<ly_do>.*))?\Z")
# Chỉ các dạng mã hệ thống sinh ra (đợt sửa cuối, M1 + M10):
# - quyết định: `(DEC|RED|YEL)-…` có chữ số (`DEC-<mã phiếu>`, `RED-ESC-<mã phiếu>`, hậu tố `-R<n>`,
#   `RED-SKILL-001`, `DEC-001` của `decision_writer`);
# - phiếu: `YYMMDD-NN` (`_generate_task_code`), phiếu con thêm chữ thường (`phieu_giao._ma_phieu_con`, `261209-03a`);
#   phiếu sửa wiki `WK-<TRANG>-<yymmddHHMM>[-n]` (`server.py`); phiếu lịch tự chạy `SCH-<yymmdd>-<tên>`
#   (`headless_runner`);
# - bài Fanpage trong lo-bai.json: "T" + ngày thứ Hai MMDD + số thứ tự (`T1214-02`, skill lich-noi-dung-tuan);
# - đề nghị quảng cáo: `QC-<YYYYMMDD>-<NNN>` (`quang_cao.de_nghi`), lên cấp `QC-CAP-<vai>-<cấp>` (`quang_cao.cap`).
_MA_QUYET_DINH_RE = re.compile(r"^(?:DEC|RED|YEL)-[A-Z0-9-]*\d[A-Z0-9-]*$", re.IGNORECASE)
_MA_PHIEU_RE = re.compile(
    r"^(?:\d{6}-\d{2,3}[a-z]{0,3}|WK-[A-Z0-9_-]+-\d{10}(?:-\d+)?|SCH-\d{6}-[A-Z0-9_-]+)$", re.IGNORECASE
)
_MA_BAI_FANPAGE_RE = re.compile(r"^T\d{4}-\d{2}$", re.IGNORECASE)
_MA_QUANG_CAO_RE = re.compile(r"^QC-(?:\d{8}-\d{3,}|CAP-[A-Z0-9_-]+-\d+)$", re.IGNORECASE)
# Mã chỉ để trả câu hướng dẫn (không bao giờ ghi qua chat), và chỉ với hành động Duyệt.
_LOAI_CHI_HUONG_DAN = frozenset({"fanpage", "quang_cao"})

_ACTION = {"duyet": "approve", "sua": "revise", "bac_bo": "reject"}
_VERDICT_PHIEU = {"duyet": "DUYỆT", "sua": "SỬA", "bac_bo": "BÁC BỎ"}
_NHAN = {"duyet": "DUYỆT", "sua": "YÊU CẦU SỬA", "bac_bo": "BÁC BỎ"}
_DA_XU_LY = {"approved": "đã duyệt", "rejected": "đã bác bỏ", "changes_requested": "đã yêu cầu sửa"}

CAU_FANPAGE = (
    "Bài Fanpage duyệt bằng nút Đồng ý trên thẻ Tuần này (lời đồng ý gắn với đúng nội dung bài); "
    "gõ trong chat không ghi gì."
)
CAU_QUANG_CAO = (
    "Đề nghị quảng cáo duyệt bằng nút Duyệt trên trang chủ hoặc Telegram (cần chữ ký của chủ); "
    "gõ trong chat không ghi gì."
)


def loai_ma(ma: str) -> str | None:
    """Loại mã theo đúng dạng hệ thống sinh: "quyet_dinh", "phieu", "fanpage", "quang_cao", hoặc None."""
    if _MA_QUYET_DINH_RE.match(ma):
        return "quyet_dinh"
    if _MA_PHIEU_RE.match(ma):
        return "phieu"
    if _MA_BAI_FANPAGE_RE.match(ma):
        return "fanpage"
    if _MA_QUANG_CAO_RE.match(ma):
        return "quang_cao"
    return None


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
    ma = m3.group("ma").rstrip(".")  # "Duyệt RED-1." : dấu chấm cuối câu không thuộc mã
    loai = loai_ma(ma)
    if loai is None:
        return None  # "Sửa H1: ngắn hơn", "Duyệt 2", "Sửa caption": lời dặn thường của đội, không phải mã hệ thống
    if loai in _LOAI_CHI_HUONG_DAN and hanh_dong != "duyet":
        return None  # "Sửa T1214-02: đổi ảnh": lời dặn sửa bài, AI tự xử lý
    return LenhDuyet(hanh_dong, ma, (m3.groupdict().get("ly_do") or "").strip(), dong)


def tach_lenh(prompt: str) -> list[LenhDuyet]:
    """Các dòng khớp TRỌN một lệnh duyệt (không nhận lệnh giữa câu, trong trích dẫn hay trong khối ```); mã phải đúng
    dạng hệ thống sinh (`loai_ma`); bỏ trùng, giữ dòng đầu."""
    out: list[LenhDuyet] = []
    da_co: set[tuple[str, str]] = set()
    trong_khoi = False
    for raw in nfc(prompt or "").splitlines():
        dong = raw.strip()
        if dong.startswith("```"):
            trong_khoi = not trong_khoi
            continue
        if trong_khoi:
            continue
        lenh = _mot_dong(dong) if dong else None
        if lenh is None or (lenh.hanh_dong, lenh.ma) in da_co:
            continue
        da_co.add((lenh.hanh_dong, lenh.ma))
        out.append(lenh)
    return out


def _ghi_chu(lenh: LenhDuyet, nguon: str = NGUON) -> str:
    note = f"{'Theo lệnh của chủ' if nguon == NGUON_THEO_LENH else 'Chủ gõ trong chat'}: {lenh.nguyen_van}"
    # Lý do đã nằm trong nguyên văn (luôn vậy khi tách từ dòng chủ gõ) thì không nối lặp.
    return f"{note}. Lý do: {lenh.ly_do}" if lenh.ly_do and lenh.ly_do not in lenh.nguyen_van else note


def _than_de_xuat(lenh: LenhDuyet, decision_id: str, nguon: str, nguoi: str) -> dict[str, Any]:
    return {
        "decision_id": decision_id,
        "action": _ACTION[lenh.hanh_dong],
        "actor_name": nguoi,
        "note": _ghi_chu(lenh, nguon),
        "nguon": nguon,
    }


def _q(ma: str) -> str:
    return urllib.parse.quote(ma, safe="")


def _chi_tiet_loi(exc: BaseException) -> str:
    text = nfc(str(exc)).strip()
    return (text[:200] if text else type(exc).__name__) or "lỗi không rõ"


def _ghi_de_xuat_theo_ma(lenh: LenhDuyet, api: Any, nguon: str, nguoi: str) -> str:
    """Mã DEC-/RED-/YEL-: như bot Telegram, chỉ ghi khi đề xuất còn chờ (không ghi đè lời đã quyết)."""
    did = lenh.ma.upper()
    ds = api.get("/api/decisions").get("decisions") or []
    hien = next((d for d in ds if str(d.get("decision_id", "")).upper() == did), None)
    if hien is None:
        return f"Không có đề xuất {did} trong ops/DECISIONS.md; không ghi gì."
    if hien.get("state") != "pending":
        da = _DA_XU_LY.get(str(hien.get("state")), "đã quyết")
        return f"Đề xuất {did} đã được xử lý trước đó ({da}); không ghi lại."
    res = api.post("/api/decisions/verdict", _than_de_xuat(lenh, did, nguon, nguoi))
    if res.get("idempotent_noop"):
        return f"Đề xuất {did} đã được xử lý trước đó; không ghi lại."
    return f"Đã ghi {res.get('verdict_label') or _NHAN[lenh.hanh_dong]} cho đề xuất {did}."


def ap_lenh(lenh: LenhDuyet, *, api: Any, nguon: str = NGUON, nguoi: str = ACTOR) -> str:
    """Áp một lệnh qua đường của nút web; trả một câu tiếng Việt. Chỉ câu "Đã ghi …" là lời duyệt đã có hiệu lực.

    `nguon`, `nguoi` khác mặc định khi CEO duyệt theo lệnh của chủ (`lenh_chu`)."""
    ma = lenh.ma
    loai = loai_ma(ma)
    if loai == "fanpage":
        return f"{ma}: {CAU_FANPAGE}"
    if loai == "quang_cao":
        return f"{ma}: {CAU_QUANG_CAO}"
    try:
        if loai == "quyet_dinh":
            return _ghi_de_xuat_theo_ma(lenh, api, nguon, nguoi)
        try:
            phieu = api.get(f"/api/v6/phieu/{_q(ma)}").get("phieu") or {}
        except Exception as exc:  # noqa: BLE001 - 404 là "không có phiếu", lỗi khác xử lý ở dưới
            if getattr(exc, "status", None) != 404:
                raise
            return f"Không có phiếu {ma}; không ghi gì."
        if phieu.get("trang_thai_goc") != "awaiting_ceo":
            dang = phieu.get("nhan_trang_thai") or phieu.get("trang_thai_goc") or "không rõ"
            return f"Phiếu {ma} không chờ anh/chị duyệt (đang: {dang}); không ghi gì."
        did = str(phieu.get("decision_id") or "").strip()
        if did:
            res = api.post("/api/decisions/verdict", _than_de_xuat(lenh, did, nguon, nguoi))
            if res.get("idempotent_noop"):
                return f"Phiếu {ma} (đề xuất {did}) đã được xử lý trước đó; không ghi lại."
            return f"Đã ghi {res.get('verdict_label') or _NHAN[lenh.hanh_dong]} cho phiếu {ma} (đề xuất {did})."
        api.post(
            f"/api/v4/tasks/{_q(ma)}/ceo-verdict",
            {"verdict": _VERDICT_PHIEU[lenh.hanh_dong], "note": _ghi_chu(lenh, nguon), "actor_name": nguoi},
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


def _api_mac_dinh(env: Mapping[str, str], root: Path | str | None = None) -> Any:
    """`api` thật của hook: OfficeApi kèm tiêu đề chủ. Chạy thử (`AI_OFFICE_DISABLE_HTTP_PUSH=1`) thì không gọi gì,
    để test không bao giờ chạm :8080 thật của máy. `root`: thư mục công ty của đoạn chat, để lời duyệt vào đúng công ty."""
    if env.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return _KhongGoi()
    from .owner_telegram import OfficeApi

    return OfficeApi(timeout=HAN_GIO) if root is None else OfficeApi.cua_thu_muc(root, timeout=HAN_GIO)


_TEN_HANH_DONG = {"duyet": "Duyệt", "sua": "Sửa", "bac_bo": "Bác bỏ"}


def _ap_voi(lenh: list[LenhDuyet], goi: _GoiCoHan) -> list[str]:
    """Áp từng lệnh. Một mã có hơn một hành động trong cùng tin (`Duyệt X` và `Bác bỏ X`) thì không áp gì cho mã đó."""
    hanh_dong_theo_ma: dict[str, list[str]] = {}
    for x in lenh:
        ds = hanh_dong_theo_ma.setdefault(x.ma.upper(), [])
        if x.hanh_dong not in ds:
            ds.append(x.hanh_dong)
    dong: list[str] = []
    da_bao: set[str] = set()
    hop_le: list[LenhDuyet] = []
    for x in lenh:
        khoa = x.ma.upper()
        if len(hanh_dong_theo_ma[khoa]) > 1:
            if khoa not in da_bao:
                ca = " và ".join(_TEN_HANH_DONG[h] for h in hanh_dong_theo_ma[khoa])
                dong.append(f"Không ghi {x.ma}: một tin có cả {ca}; anh/chị gõ lại một lệnh.")
                da_bao.add(khoa)
            continue
        hop_le.append(x)
    dong.extend(ap_lenh(x, api=goi) for x in hop_le[:TOI_DA_LENH])
    if len(hop_le) > TOI_DA_LENH:
        con = len(hop_le) - TOI_DA_LENH
        dong.append(f"Còn {con} lệnh chưa xử lý: mỗi tin tối đa {TOI_DA_LENH} lệnh, anh/chị gửi tiếp ở tin sau.")
    return dong


def ap_cac_lenh(lenh: list[LenhDuyet], *, api: Any = None, env: Mapping[str, str] | None = None) -> list[str]:
    """Áp các lệnh ĐÃ xác nhận là chủ tự gõ (tối đa `TOI_DA_LENH`); mỗi lệnh một câu kết quả."""
    if not lenh:
        return []
    moi_truong = os.environ if env is None else env
    return _ap_voi(lenh, _GoiCoHan(_api_mac_dinh(moi_truong) if api is None else api, dat_gio=api is None))


def khoi_ket_qua(dong: list[str]) -> str:
    return "Hệ thống duyệt qua chat:\n" + "\n".join(f"- {d}" for d in dong)


def _cau_khong_xac_nhan(ma: str) -> str:
    return f"Không ghi {ma}: hệ thống không xác nhận được đây là chữ chủ tự gõ. Anh/chị bấm nút trên Hộp thư."


# --- dòng duyệt trong chữ AI gửi sang chỗ khác (PreToolUse) ------------------------------------------------------


def co_dong_duyet(gia_tri: Any, *, sau: int = 0) -> bool:
    """Có chuỗi nào (kể cả lồng trong dict/list) chứa trọn một dòng lệnh duyệt ghi được (mã quyết định hay mã phiếu)
    không. Dòng `Duyệt <mã bài Fanpage / mã quảng cáo>` chỉ nhận câu hướng dẫn nên không tính. Lồng quá sâu thì coi
    là có."""
    if isinstance(gia_tri, str):
        return any(loai_ma(x.ma) in ("quyet_dinh", "phieu") for x in tach_lenh(gia_tri))
    if sau > 32:
        return True
    if isinstance(gia_tri, Mapping):
        return any(co_dong_duyet(v, sau=sau + 1) for v in gia_tri.values())
    if isinstance(gia_tri, (list, tuple)):
        return any(co_dong_duyet(v, sau=sau + 1) for v in gia_tri)
    return False


# --- kho của hook: bản chờ (con trỏ) và dấu "đã áp" -----------------------------------------------------------------
#
# `kho` là `<công ty>/.memory/duyet-chat/`: `.memory/` có luật chặn Write/Edit của AI trong cài đặt, và bộ chặn shell
# chặn chuỗi `duyet-chat`. Dù vậy, không tin gì trong kho ngoài việc "có một prompt cần kiểm": bản chờ chỉ là con trỏ
# `{prompt_id, tao_luc}`; lệnh luôn dựng lại từ dòng chủ gõ trong bản ghi phiên.


def _an_toan(x: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(x or ""))[:96] or "_"


def _ghi_nguyen_tu(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    thay_tep(tmp, path)


def _doc_json(path: Path) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _xoa(path: Path) -> None:
    try:
        path.unlink()
    except OSError:
        pass


def _doc_ban_cho(f: Path, luc: float) -> tuple[str, float] | None:
    """(prompt_id, tao_luc) của một bản chờ, hoặc None khi hỏng hay bất thường (tạo "ở tương lai": không bao giờ hết
    hạn, chỉ có thể là bản dựng tay)."""
    ban = _doc_json(f)
    if not isinstance(ban, dict):
        return None
    pid = ban.get("prompt_id")
    tao = ban.get("tao_luc")
    # Chỉ nhận một số giây hợp lệ: không chuỗi, không bool, hữu hạn, dương, không ở tương lai.
    if isinstance(tao, bool) or not isinstance(tao, (int, float)):
        return None
    tao = float(tao)
    if not math.isfinite(tao) or tao <= 0 or tao > luc + 5:
        return None
    if not isinstance(pid, str) or not pid.strip():
        return None
    return pid.strip(), tao


def _ghi_ban_cho(kho: Path | str, *, session_id: str, prompt_id: str, luc: float) -> None:
    thu_muc = Path(kho) / "cho"
    _ghi_nguyen_tu(thu_muc / _an_toan(session_id) / f"{_an_toan(prompt_id)}.json", {"prompt_id": prompt_id, "tao_luc": luc})
    # Giữ tối đa TOI_DA_BAN_CHO bản: bỏ bản hỏng/bất thường trước, rồi tới bản cũ nhất.
    tot: list[tuple[float, str, Path]] = []
    for f in thu_muc.glob("*/*.json"):
        doc = _doc_ban_cho(f, luc)
        if doc is None:
            _xoa(f)
        else:
            tot.append((doc[1], f.name, f))
    tot.sort()
    for _tao, _ten, f in tot[: max(0, len(tot) - TOI_DA_BAN_CHO)]:
        _xoa(f)
    da_ap = Path(kho) / "da-ap"
    if da_ap.is_dir():
        for f in da_ap.iterdir():
            try:
                if luc - f.stat().st_mtime > GIU_DAU_DA_AP:
                    f.unlink()
            except OSError:
                pass


def _danh_dau_da_ap(kho: Path | str, prompt_id: str) -> bool:
    """Giành quyền áp cho `prompt_id` (tạo tệp dấu, nguyên tử). False: prompt này đã áp rồi."""
    thu_muc = Path(kho) / "da-ap"
    thu_muc.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(thu_muc / _an_toan(prompt_id), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def _de_lai(kho: Path | str, session_id: str, dong: list[str]) -> None:
    f = Path(kho) / "ket-qua" / f"{_an_toan(session_id)}.json"
    cu = _doc_json(f)
    _ghi_nguyen_tu(f, (cu if isinstance(cu, list) else []) + dong)


def _lay_de_lai(kho: Path | str, session_id: str) -> list[str]:
    f = Path(kho) / "ket-qua" / f"{_an_toan(session_id)}.json"
    cu = _doc_json(f)
    _xoa(f)
    return [str(x) for x in cu] if isinstance(cu, list) else []


# --- bản ghi phiên (transcript) ----------------------------------------------------------------------------------


def _goc_ban_ghi() -> list[Path]:
    """Thư mục bản ghi phiên của Claude Code: `~/.claude/projects`, và `$CLAUDE_CONFIG_DIR/projects` nếu có đặt."""
    goc = [Path.home() / ".claude" / "projects"]
    cau_hinh = os.environ.get("CLAUDE_CONFIG_DIR", "").strip()
    if cau_hinh:
        goc.append(Path(cau_hinh).expanduser() / "projects")
    return goc


def _ban_ghi_tin_duoc(transcript_path: str) -> bool:
    """Tệp `*.jsonl` nằm trong thư mục bản ghi phiên của Claude Code (sự kiện Stop giả trỏ tệp khác thì không tin)."""
    if not transcript_path or not str(transcript_path).lower().endswith(".jsonl"):
        return False
    try:
        dich = os.path.normcase(os.path.abspath(str(transcript_path)))
        for goc in _goc_ban_ghi():
            g = os.path.normcase(os.path.abspath(str(goc)))
            if dich.startswith(g.rstrip("\\/") + os.sep):
                return Path(dich).is_file()
    except (OSError, TypeError, ValueError):
        return False
    return False


def _chi_ket_qua_cong_cu(dong: Mapping[str, Any]) -> bool:
    msg = dong.get("message")
    cont = msg.get("content") if isinstance(msg, dict) else None
    return isinstance(cont, list) and bool(cont) and all(isinstance(b, dict) and b.get("type") == "tool_result" for b in cont)


def _doc_dong_theo_prompt(transcript_path: str, prompt_ids: set[str]) -> dict[str, list[dict[str, Any]]]:
    """Một lượt đọc bản ghi phiên: các dòng `type == "user"` của từng `promptId`, bỏ dòng chỉ chứa kết quả công cụ
    (đo thật: mọi lượt có công cụ đều có các dòng tool_result mang cùng `promptId`)."""
    out: dict[str, list[dict[str, Any]]] = {pid: [] for pid in prompt_ids if pid}
    if not transcript_path or not out:
        return out
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as fh:
            for raw in fh:
                if not any(pid in raw for pid in out):
                    continue
                try:
                    dong = json.loads(raw)
                except ValueError:
                    continue
                if not isinstance(dong, dict) or dong.get("type") != "user":
                    continue
                pid = dong.get("promptId")
                if isinstance(pid, str) and pid in out and not _chi_ket_qua_cong_cu(dong):
                    out[pid].append(dong)
    except OSError:
        return {pid: [] for pid in out}
    return out


def doc_dong_cua_prompt(transcript_path: str, prompt_id: str) -> list[dict[str, Any]]:
    """Các dòng `type == "user"` có `promptId == prompt_id` (trừ dòng chỉ chứa kết quả công cụ)."""
    return _doc_dong_theo_prompt(transcript_path, {prompt_id}).get(prompt_id, [])


def _chu_cua_dong(dong: Mapping[str, Any]) -> str:
    msg = dong.get("message")
    cont = msg.get("content") if isinstance(msg, dict) else None
    if isinstance(cont, str):
        return nfc(cont)
    if isinstance(cont, list):
        return nfc("\n".join(str(b.get("text") or "") for b in cont if isinstance(b, dict) and b.get("type") == "text"))
    return ""


def _luc_cua_dong(dong: Mapping[str, Any]) -> float | None:
    raw = str(dong.get("timestamp") or "").strip()
    if not raw:
        return None
    try:
        from datetime import datetime

        return datetime.fromisoformat(raw.replace("Z", "+00:00")).timestamp()
    except ValueError:
        return None


def dong_chu_go(dong: list[dict[str, Any]], *, now: float | None = None) -> dict[str, Any] | None:
    """Dòng chủ tự gõ trong Claude Desktop, hoặc None. Đòi đủ bộ dấu đã đo (09/12): đúng một dòng
    `origin.kind == "human"`, và dòng đó có `turnOrigin == "human"`, `promptSource == "sdk"`,
    `entrypoint == "claude-desktop"`, không `isMeta`, `timestamp` trong vòng HAN_CHO. Các dòng kèm cùng `promptId`
    (meta, tóm tắt sau nén, lệnh nội bộ) không được tính. Nguồn khác (Remote Control, CLI…) mang dấu khác thì bị từ
    chối: hỏng an toàn, chủ bấm nút."""
    nguoi = [d for d in dong if isinstance(d.get("origin"), dict) and d["origin"].get("kind") == "human"]
    if len(nguoi) != 1:
        return None
    d = nguoi[0]
    if (
        d.get("turnOrigin") != "human"
        or d.get("promptSource") != "sdk"
        or d.get("entrypoint") != "claude-desktop"
        or d.get("isMeta")
    ):
        return None
    luc = _luc_cua_dong(d)
    if luc is None or abs((time.time() if now is None else now) - luc) > HAN_CHO:
        return None  # không có giờ hoặc dòng cũ: không cho phát lại một lời duyệt cũ
    return d


def _ma_de_bao(dong: list[dict[str, Any]]) -> str:
    """Mã nhắc trong câu báo (chỉ để báo, không bao giờ để áp): lấy từ chữ của các dòng cùng prompt."""
    ma: list[str] = []
    for d in dong:
        for x in tach_lenh(_chu_cua_dong(d)):
            if x.ma not in ma:
                ma.append(x.ma)
    return ", ".join(ma)


# --- hai bước ----------------------------------------------------------------------------------------------------


def xac_nhan_va_ap(
    session_id: str,
    transcript_path: str,
    kho: Path | str,
    *,
    api: Any = None,
    env: Mapping[str, str] | None = None,
    now: float | None = None,
    bo_qua: frozenset[str] | set[str] = frozenset(),
) -> list[str]:
    """Các bản chờ của phiên `session_id` (lấy từ sự kiện, không từ bản chờ), đọc trong `transcript_path` của sự kiện.
    Dòng của prompt chưa có thì giữ tới khi quá hạn; có thì mỗi `prompt_id` chỉ xử lý một lần: đúng là chủ gõ trong
    Claude Desktop thì áp ĐÚNG các lệnh dựng lại từ chữ của dòng đó. Trả các câu kết quả."""
    sid = str(session_id or "")
    thu_muc = Path(kho) / "cho" / _an_toan(sid)
    if not sid or not thu_muc.is_dir():
        return []
    luc = time.time() if now is None else now
    cua_phien: list[tuple[Path, str, float]] = []
    for f in sorted(thu_muc.glob("*.json")):
        doc = _doc_ban_cho(f, luc)
        if doc is None:
            _xoa(f)  # hỏng hay bất thường: không phải bản do hook ghi
        elif doc[0] not in bo_qua:
            cua_phien.append((f, doc[0], doc[1]))
    if not cua_phien:
        return []
    cua_phien.sort(key=lambda x: x[2])
    tp = str(transcript_path or "")
    tin_duoc = _ban_ghi_tin_duoc(tp)
    dong_theo = _doc_dong_theo_prompt(tp, {pid for _f, pid, _t in cua_phien}) if tin_duoc else {}
    moi_truong = os.environ if env is None else env
    goi: _GoiCoHan | None = None
    out: list[str] = []
    for f, pid, tao in cua_phien:
        # Mỗi bản chờ một `try`: một bản lỗi không làm hỏng các bản khác, câu kết quả đã có vẫn được trả.
        try:
            dong = dong_theo.get(pid) or []
            # `tao` đã kiểm ở `_doc_ban_cho` (số hữu hạn, dương, không ở tương lai) trước khi đưa vào localtime.
            ma = _ma_de_bao(dong) or f"lời duyệt gõ lúc {time.strftime('%H:%M', time.localtime(tao))}"
            if luc - tao > HAN_CHO:
                _xoa(f)
                out.append(
                    f"Không ghi {ma}: quá 15 phút chưa xác nhận được đây là chữ chủ tự gõ. "
                    "Anh/chị gõ lại hoặc bấm nút trên Hộp thư."
                )
                continue
            if not tin_duoc:
                _xoa(f)
                out.append(_cau_khong_xac_nhan(ma))
                continue
            if not dong:
                continue  # bản ghi phiên chưa có dòng của prompt này: giữ tới lần sau
            _xoa(f)
            if not _danh_dau_da_ap(kho, pid):
                continue  # prompt này đã xử lý rồi
            chu = dong_chu_go(dong, now=luc)
            lenh = tach_lenh(_chu_cua_dong(chu)) if chu is not None else []
            if not lenh:
                out.append(_cau_khong_xac_nhan(ma))
                continue
            if goi is None:
                goi = _GoiCoHan(_api_mac_dinh(moi_truong, Path(kho).parents[1]) if api is None else api, dat_gio=api is None)
            out.extend(_ap_voi(lenh, goi))
        except Exception:  # noqa: BLE001 - lỗi của một bản chờ: báo chung, đi tiếp
            _xoa(f)
            out.append(
                "Không xử lý được một lời duyệt gõ trong chat (lỗi hệ thống). "
                "Anh/chị kiểm Hộp thư và bấm nút nếu việc vẫn đang chờ."
            )
    return out


def nhan_prompt(
    data: Mapping[str, Any],
    kho: Path | str,
    *,
    api: Any = None,
    env: Mapping[str, str] | None = None,
    now: float | None = None,
) -> str | None:
    """`UserPromptSubmit`: ghi bản chờ cho prompt này nếu nó có dòng duyệt (trước tiên, để hook bị ngắt giữa chừng
    cũng không mất), rồi báo kết quả còn để lại và áp bản chờ cũ của phiên (lượt trước bị ngắt). Không bao giờ áp
    prompt này ngay. Trả đoạn thêm vào `additionalContext` hoặc None."""
    moi_truong = os.environ if env is None else env
    luc = time.time() if now is None else now
    sid = str(data.get("session_id") or "")
    tp = str(data.get("transcript_path") or "")
    pid = str(data.get("prompt_id") or "").strip()
    prompt = str(data.get("prompt") or "")
    lenh = tach_lenh(prompt) if la_chu_go(prompt, env=moi_truong) else []
    bao_moi: str | None = None
    if lenh:
        nhan_thay = "; ".join(x.nguyen_van for x in lenh[:TOI_DA_LENH])
        if pid and sid and tp:
            _ghi_ban_cho(kho, session_id=sid, prompt_id=pid, luc=luc)
            bao_moi = f"Hệ thống nhận thấy dòng duyệt: {nhan_thay}. {CAU_CHUA_HIEU_LUC}"
        else:
            bao_moi = (
                f"Hệ thống nhận thấy dòng duyệt: {nhan_thay}, nhưng không xác nhận được nguồn (thiếu mã lượt gõ) nên "
                "không ghi. Báo chủ bấm nút trên Hộp thư; không tự coi câu nào là lời duyệt."
            )
    phan: list[str] = []
    try:
        ket_qua = _lay_de_lai(kho, sid) + xac_nhan_va_ap(
            sid, tp, kho, api=api, env=moi_truong, now=luc, bo_qua={pid} if pid else set()
        )
    except Exception:  # noqa: BLE001 - bản chờ cũ hỏng không được làm mất lời báo của prompt này
        ket_qua = []
    if ket_qua:
        phan.append(f"{khoi_ket_qua(ket_qua)}\n{CAU_HIEU_LUC}")
    if bao_moi:
        phan.append(bao_moi)
    return "\n".join(phan) or None


def xu_ly_khi_dung(
    data: Mapping[str, Any],
    kho: Path | str,
    *,
    api: Any = None,
    env: Mapping[str, str] | None = None,
    now: float | None = None,
) -> str | None:
    """`Stop`: xác nhận nguồn và áp các bản chờ của phiên. `session_id` và `transcript_path` lấy từ sự kiện. Trả lý do
    để chặn dừng (AI báo kết quả cho chủ), hoặc None.

    Đã `stop_hook_active` thì vẫn áp nhưng không chặn lần nữa: câu kết quả để lại cho `UserPromptSubmit` kế tiếp."""
    sid = str(data.get("session_id") or "")
    dong = xac_nhan_va_ap(sid, str(data.get("transcript_path") or ""), kho, api=api, env=env, now=now)
    if not dong:
        return None
    if data.get("stop_hook_active"):
        _de_lai(kho, sid, dong)
        return None
    return f"{khoi_ket_qua(dong)}\n{CAU_BAO_CHU}"
