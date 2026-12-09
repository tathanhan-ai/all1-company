"""Chủ duyệt bằng gõ chữ trong chat: `Duyệt <mã>` / `Sửa <mã>: <lý do>` / `Bác bỏ <mã>`, mỗi lệnh một dòng.

Hai bước, vì lúc hook `UserPromptSubmit` chạy chưa có gì cho biết ai gửi prompt (đo thật 09/12):

1. `UserPromptSubmit` (`nhan_prompt`): lớp chặn nhanh (`la_chu_go`: phần đầu do ứng dụng gắn, tin chuyển tới, lượt chạy
   ẩn `AI_OFFICE_HEADLESS=1`). Có lệnh thì chỉ ghi một bản "chờ xác nhận"; KHÔNG gọi máy chủ.
2. `Stop` (`xu_ly_khi_dung` → `xac_nhan_va_ap`): đọc bản ghi phiên. Chỉ áp khi dòng của đúng `prompt_id` có
   `origin.kind == "human"` và `turnOrigin == "human"`, không phải dòng meta, mới (≤ 15 phút) và chữ của dòng chứa
   trọn từng dòng lệnh. Việc hẹn giờ, đoạn chat do AI mở và tin chuyển tới không có dấu đó (đo thật 09/12). Lượt
   `claude -p` lồng nhau CHƯA đo: với nó, lớp chặn `office_hook.handle_chan_duyet_ho` (PreToolUse) là cố gắng tối đa.

Không viết lại logic duyệt: lời duyệt đi đúng hai đường của nút web (`/api/decisions/verdict` và
`/api/v4/tasks/{mã}/ceo-verdict`), kèm tiêu đề chủ như bot Telegram (`owner_telegram.OfficeApi`). Chỉ câu "Đã ghi …"
là lời duyệt đã có hiệu lực. Bài Fanpage tuần không duyệt bằng chat.
"""

from __future__ import annotations

import json
import os
import re
import time
import urllib.parse
from collections.abc import Mapping
from pathlib import Path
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
TOI_DA_LENH = 10
HAN_GIO = 5.0  # giây: tổng thời gian chờ máy chủ cho cả lượt, để hook không treo lượt gõ của chủ
HAN_CHO = 15 * 60  # giây: bản chờ (và dòng chủ gõ) cũ hơn thì không áp, kèm câu báo
TOI_DA_BAN_CHO = 20
GIU_DAU_DA_AP = 2 * 24 * 3600  # giây: giữ dấu "đã áp" của mỗi prompt_id

THU_MUC = "duyet-chat"  # trong thư mục trạng thái của hook (.claude/state)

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


def _api_mac_dinh(env: Mapping[str, str]) -> Any:
    """`api` thật của hook: OfficeApi kèm tiêu đề chủ. Chạy thử (`AI_OFFICE_DISABLE_HTTP_PUSH=1`) thì không gọi gì,
    để test không bao giờ chạm :8080 thật của máy."""
    if env.get("AI_OFFICE_DISABLE_HTTP_PUSH") == "1":
        return _KhongGoi()
    from .owner_telegram import OfficeApi

    return OfficeApi(timeout=HAN_GIO)


def _ap_voi(lenh: list[LenhDuyet], goi: _GoiCoHan) -> list[str]:
    dong = [ap_lenh(x, api=goi) for x in lenh[:TOI_DA_LENH]]
    if len(lenh) > TOI_DA_LENH:
        con = len(lenh) - TOI_DA_LENH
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
    """Có chuỗi nào (kể cả lồng trong dict/list) chứa trọn một dòng lệnh duyệt không. Lồng quá sâu thì coi là có."""
    if isinstance(gia_tri, str):
        return bool(tach_lenh(gia_tri))
    if sau > 32:
        return True
    if isinstance(gia_tri, Mapping):
        return any(co_dong_duyet(v, sau=sau + 1) for v in gia_tri.values())
    if isinstance(gia_tri, (list, tuple)):
        return any(co_dong_duyet(v, sau=sau + 1) for v in gia_tri)
    return False


# --- bản chờ xác nhận (thư mục trạng thái của hook) ----------------------------------------------------------------


def _thu_muc(state_dir: Path | str, ten: str) -> Path:
    return Path(state_dir) / THU_MUC / ten


def _an_toan(x: Any) -> str:
    return re.sub(r"[^A-Za-z0-9_-]", "_", str(x or ""))[:96] or "_"


def _ghi_nguyen_tu(path: Path, data: Any) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f".{path.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, path)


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


def _cac_ban_cho(state_dir: Path | str) -> list[tuple[Path, dict[str, Any]]]:
    thu_muc = _thu_muc(state_dir, "cho")
    if not thu_muc.is_dir():
        return []
    out: list[tuple[Path, dict[str, Any]]] = []
    for f in thu_muc.glob("*.json"):
        ban = _doc_json(f)
        if isinstance(ban, dict):
            out.append((f, ban))
        else:
            _xoa(f)
    out.sort(key=lambda x: (float(x[1].get("tao_luc") or 0), x[0].name))
    return out


def _ghi_ban_cho(
    state_dir: Path | str, *, session_id: str, prompt_id: str, transcript_path: str, lenh: list[LenhDuyet], now: float
) -> None:
    ban = {
        "prompt_id": prompt_id,
        "session_id": session_id,
        "transcript_path": transcript_path,
        "lenh": [{"hanh_dong": x.hanh_dong, "ma": x.ma, "ly_do": x.ly_do, "nguyen_van": x.nguyen_van} for x in lenh],
        "tao_luc": now,
    }
    _ghi_nguyen_tu(_thu_muc(state_dir, "cho") / f"{_an_toan(session_id)}__{_an_toan(prompt_id)}.json", ban)
    for f, _ban in _cac_ban_cho(state_dir)[:-TOI_DA_BAN_CHO]:
        _xoa(f)
    da_ap = _thu_muc(state_dir, "da-ap")
    if da_ap.is_dir():
        for f in da_ap.iterdir():
            try:
                if now - f.stat().st_mtime > GIU_DAU_DA_AP:
                    f.unlink()
            except OSError:
                pass


def _danh_dau_da_ap(state_dir: Path | str, prompt_id: str) -> bool:
    """Giành quyền áp cho `prompt_id` (tạo tệp dấu, nguyên tử). False: prompt này đã áp rồi."""
    thu_muc = _thu_muc(state_dir, "da-ap")
    thu_muc.mkdir(parents=True, exist_ok=True)
    try:
        fd = os.open(thu_muc / _an_toan(prompt_id), os.O_CREAT | os.O_EXCL | os.O_WRONLY)
    except FileExistsError:
        return False
    os.close(fd)
    return True


def _de_lai(state_dir: Path | str, session_id: str, dong: list[str]) -> None:
    f = _thu_muc(state_dir, "ket-qua") / f"{_an_toan(session_id)}.json"
    cu = _doc_json(f)
    _ghi_nguyen_tu(f, (cu if isinstance(cu, list) else []) + dong)


def _lay_de_lai(state_dir: Path | str, session_id: str) -> list[str]:
    f = _thu_muc(state_dir, "ket-qua") / f"{_an_toan(session_id)}.json"
    cu = _doc_json(f)
    _xoa(f)
    return [str(x) for x in cu] if isinstance(cu, list) else []


def _lenh_tu_ban(ban: Mapping[str, Any]) -> list[LenhDuyet]:
    out: list[LenhDuyet] = []
    for x in ban.get("lenh") or []:
        if isinstance(x, dict) and x.get("hanh_dong") in _ACTION and x.get("ma") and x.get("nguyen_van"):
            out.append(LenhDuyet(str(x["hanh_dong"]), str(x["ma"]), str(x.get("ly_do") or ""), str(x["nguyen_van"])))
    return out


# --- bản ghi phiên (transcript) ----------------------------------------------------------------------------------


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


def la_dong_chu_go(dong: list[dict[str, Any]], lenh: list[LenhDuyet], *, now: float | None = None) -> bool:
    """Đúng một dòng `origin.kind == "human"`, `turnOrigin == "human"`, không meta, mới (≤ HAN_CHO) và chữ của dòng có
    trọn từng dòng lệnh. Các dòng kèm cùng `promptId` (meta, tóm tắt sau nén, lệnh nội bộ) không được tính."""
    nguoi = [d for d in dong if isinstance(d.get("origin"), dict) and d["origin"].get("kind") == "human"]
    if len(nguoi) != 1 or not lenh:
        return False
    d = nguoi[0]
    if d.get("turnOrigin") != "human" or d.get("isMeta"):
        return False
    luc = _luc_cua_dong(d)
    if luc is None or abs((time.time() if now is None else now) - luc) > HAN_CHO:
        return False  # không có giờ hoặc dòng cũ: không cho phát lại một lời duyệt cũ
    co = {(x.hanh_dong, x.ma, x.nguyen_van) for x in tach_lenh(_chu_cua_dong(d))}
    return all((x.hanh_dong, x.ma, x.nguyen_van) in co for x in lenh)


def _cung_tep(a: Any, b: Any) -> bool:
    if not a or not b:
        return False
    try:
        return os.path.normcase(os.path.abspath(str(a))) == os.path.normcase(os.path.abspath(str(b)))
    except (TypeError, ValueError):
        return False


# --- hai bước ----------------------------------------------------------------------------------------------------


def xac_nhan_va_ap(
    session_id: str,
    transcript_path: str,
    state_dir: Path | str,
    *,
    api: Any = None,
    env: Mapping[str, str] | None = None,
    now: float | None = None,
) -> list[str]:
    """Các bản chờ của phiên: dòng của prompt đã có và đúng là chủ gõ thì áp (mỗi `prompt_id` một lần); chưa có thì giữ
    tới khi quá hạn. Trả các câu kết quả (rỗng khi không có gì để báo)."""
    sid = str(session_id or "")
    if not sid:
        return []
    cua_phien = [(f, b) for f, b in _cac_ban_cho(state_dir) if b.get("session_id") == sid]
    if not cua_phien:
        return []
    luc = time.time() if now is None else now
    moi_truong = os.environ if env is None else env
    tp = str(transcript_path or "")
    dong_theo = _doc_dong_theo_prompt(
        tp, {str(b.get("prompt_id") or "") for _f, b in cua_phien if _cung_tep(b.get("transcript_path"), tp)}
    )
    goi: _GoiCoHan | None = None
    out: list[str] = []
    for f, ban in cua_phien:
        lenh = _lenh_tu_ban(ban)
        ma = ", ".join(x.ma for x in lenh) or "?"
        pid = str(ban.get("prompt_id") or "")
        if luc - float(ban.get("tao_luc") or 0) > HAN_CHO:
            _xoa(f)
            out.append(
                f"Không ghi {ma}: quá 15 phút chưa xác nhận được đây là chữ chủ tự gõ. "
                "Anh/chị gõ lại hoặc bấm nút trên Hộp thư."
            )
            continue
        if not pid or not _cung_tep(ban.get("transcript_path"), tp):
            _xoa(f)
            out.extend(_cau_khong_xac_nhan(x.ma) for x in lenh or [LenhDuyet("duyet", ma, "", "")])
            continue
        dong = dong_theo.get(pid) or []
        if not dong:
            continue  # bản ghi phiên chưa có dòng của prompt này: giữ tới lần sau
        _xoa(f)
        if not _danh_dau_da_ap(state_dir, pid):
            continue  # prompt này đã áp rồi
        if not la_dong_chu_go(dong, lenh, now=luc):
            out.extend(_cau_khong_xac_nhan(x.ma) for x in lenh or [LenhDuyet("duyet", ma, "", "")])
            continue
        if goi is None:
            goi = _GoiCoHan(_api_mac_dinh(moi_truong) if api is None else api, dat_gio=api is None)
        out.extend(_ap_voi(lenh, goi))
    return out


def nhan_prompt(
    data: Mapping[str, Any],
    state_dir: Path | str,
    *,
    api: Any = None,
    env: Mapping[str, str] | None = None,
    now: float | None = None,
) -> str | None:
    """`UserPromptSubmit`: báo kết quả còn để lại và áp bản chờ cũ của phiên (lượt trước bị ngắt), rồi ghi bản chờ cho
    prompt này nếu nó có dòng duyệt. Không bao giờ áp prompt này ngay. Trả đoạn thêm vào `additionalContext` hoặc None."""
    moi_truong = os.environ if env is None else env
    luc = time.time() if now is None else now
    sid = str(data.get("session_id") or "")
    tp = str(data.get("transcript_path") or "")
    phan: list[str] = []
    ket_qua = _lay_de_lai(state_dir, sid) + xac_nhan_va_ap(sid, tp, state_dir, api=api, env=moi_truong, now=luc)
    if ket_qua:
        phan.append(f"{khoi_ket_qua(ket_qua)}\n{CAU_HIEU_LUC}")
    prompt = str(data.get("prompt") or "")
    lenh = tach_lenh(prompt) if la_chu_go(prompt, env=moi_truong) else []
    if lenh:
        nhan_thay = "; ".join(x.nguyen_van for x in lenh[:TOI_DA_LENH])
        pid = str(data.get("prompt_id") or "").strip()
        if pid and sid and tp:
            _ghi_ban_cho(state_dir, session_id=sid, prompt_id=pid, transcript_path=tp, lenh=lenh, now=luc)
            phan.append(f"Hệ thống nhận thấy dòng duyệt: {nhan_thay}. {CAU_CHUA_HIEU_LUC}")
        else:
            phan.append(
                f"Hệ thống nhận thấy dòng duyệt: {nhan_thay}, nhưng không xác nhận được nguồn (thiếu mã lượt gõ) nên "
                "không ghi. Báo chủ bấm nút trên Hộp thư; không tự coi câu nào là lời duyệt."
            )
    return "\n".join(phan) or None


def xu_ly_khi_dung(
    data: Mapping[str, Any],
    state_dir: Path | str,
    *,
    api: Any = None,
    env: Mapping[str, str] | None = None,
    now: float | None = None,
) -> str | None:
    """`Stop`: xác nhận nguồn và áp các bản chờ của phiên. Trả lý do để chặn dừng (AI báo kết quả cho chủ), hoặc None.

    Đã `stop_hook_active` thì vẫn áp nhưng không chặn lần nữa: câu kết quả để lại cho `UserPromptSubmit` kế tiếp."""
    sid = str(data.get("session_id") or "")
    dong = xac_nhan_va_ap(sid, str(data.get("transcript_path") or ""), state_dir, api=api, env=env, now=now)
    if not dong:
        return None
    if data.get("stop_hook_active"):
        _de_lai(state_dir, sid, dong)
        return None
    return f"{khoi_ket_qua(dong)}\n{CAU_BAO_CHU}"
