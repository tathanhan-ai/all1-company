"""Nhiều công ty chạy cùng lúc trên một máy: ai chạy ở cổng nào, và lời gọi nào là của công ty nào.

Trước bản này cả máy chỉ có một máy chủ (`:8080`) và một web (`:3100`), phục vụ `active_company`. Mọi hook, công cụ và
lời duyệt của mọi công ty đều gọi thẳng hai cổng đó, và máy chủ không hỏi "công ty nào". Tái hiện 22/12/2026: chủ gõ
`Duyệt <mã>` trong đoạn chat CEO công ty B thì phiếu cùng mã của công ty A được duyệt; câu hỏi của CEO B vào kho A.

Nay:

* **Công ty chính** (`active_company`) giữ `:8080` và `:3100` như cũ; máy một công ty không đổi gì. Web của nó kiêm cửa vào
  chung: trình duyệt chọn công ty nào thì nó chuyển lời gọi sang web của công ty đó (`cuaChung.ts`).
* **Công ty khác đang chạy** (`status: active`) có cặp cổng riêng, ghi ở `companies.<mã>.cong` của `workspaces.json`.
* Công ty `paused` không có máy chủ: `dia_chi_may_chu` trả rỗng, hook coi như web đang tắt và ghi thẳng vào kho của
  chính công ty mình; không bao giờ gọi nhờ máy chủ của công ty khác.
* Mọi lời gọi mang danh công ty (`DAU_CONG_TY`). Máy chủ thấy mã khác mã của mình thì từ chối (409).
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import socket
import sqlite3
import subprocess
import sys
import urllib.error
import urllib.request
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

DAU_CONG_TY = "X-VanPhong-CongTy"
CONG_CHINH = (8080, 3100)
DAI_CORE = range(8081, 8100)
DAI_WEB = range(3101, 3120)
TEP_CAN_BAT = "can-bat.json"  # `<AI_OFFICE_HOME>/state/`: công ty mà `start-office.ps1` cần bật thêm, không đụng công ty chính


@dataclass(frozen=True)
class CongTy:
    ma: str
    ten: str
    thu_muc: Path
    cong_core: int
    cong_web: int
    chinh: bool

    @property
    def may_chu(self) -> str:
        return f"http://127.0.0.1:{self.cong_core}"

    @property
    def web(self) -> str:
        return f"http://127.0.0.1:{self.cong_web}"


def _so_may() -> dict[str, Any]:
    from .workspace_manager import _load_registry

    try:
        return _load_registry()
    except (OSError, ValueError):
        return {"active_company": None, "companies": {}}


def _cong(entry: Mapping[str, Any]) -> tuple[int, int] | None:
    c = entry.get("cong")
    if not isinstance(c, dict):
        return None
    core, web = c.get("core"), c.get("web")
    ok = all(isinstance(x, int) and not isinstance(x, bool) and 0 < x < 65536 for x in (core, web))
    return (core, web) if ok else None  # type: ignore[return-value]


def _cua_dong(ma: str, entry: Any, chinh: str | None) -> CongTy | None:
    """Công ty đang chạy (hoặc được bật) theo sổ máy; `paused`, thiếu thư mục hay chưa có cổng thì None."""
    if not isinstance(entry, dict) or entry.get("status") != "active":
        return None
    thu_muc = str(entry.get("workspace_path") or "").strip()
    cong = CONG_CHINH if ma == chinh else _cong(entry)
    if not thu_muc or cong is None:
        return None
    return CongTy(ma, str(entry.get("display_name") or ma), Path(thu_muc), *cong, ma == chinh)


def dang_chay(so: Mapping[str, Any] | None = None) -> list[CongTy]:
    """Mọi công ty được bật trên máy này, công ty chính đứng đầu."""
    so = _so_may() if so is None else so
    chinh = so.get("active_company")
    ds = [ct for ma, e in (so.get("companies") or {}).items() if (ct := _cua_dong(str(ma), e, chinh)) is not None]
    return sorted(ds, key=lambda c: (not c.chinh, c.ma))


def _cung_thu_muc(a: Path | str, b: Path | str) -> bool:
    def chuan(p: Path | str) -> str:
        return os.path.normcase(os.path.abspath(os.path.expanduser(str(p))))

    return chuan(a) == chuan(b)


def ma_cong_ty(root: Path | str) -> str:
    """Mã của công ty ở thư mục này, theo `company.json`; thư mục không phải công ty thì rỗng."""
    try:
        data = json.loads((Path(root) / "company.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return ""
    ma = data.get("slug") if isinstance(data, dict) else None
    return ma.strip() if isinstance(ma, str) else ""


def cua_thu_muc(root: Path | str) -> tuple[CongTy | None, bool]:
    """(công ty đang chạy ở thư mục này, thư mục có trong sổ máy không)."""
    so = _so_may()
    for ma, e in (so.get("companies") or {}).items():
        if isinstance(e, dict) and e.get("workspace_path") and _cung_thu_muc(str(e["workspace_path"]), root):
            return _cua_dong(str(ma), e, so.get("active_company")), True
    return None, False


def _dia_chi(root: Path | str | None, bien: Iterable[str], la_core: bool) -> str:
    for ten in bien:
        if ten in os.environ:  # tiến trình máy chủ và kiểm thử đặt sẵn địa chỉ của chính công ty mình
            return os.environ[ten].strip()
    if root is not None:
        ct, co_trong_so = cua_thu_muc(root)
        if ct is not None:
            return ct.may_chu if la_core else ct.web
        if co_trong_so:
            return ""  # công ty đang tạm dừng: không gọi nhờ máy chủ của công ty khác
    return f"http://127.0.0.1:{CONG_CHINH[0 if la_core else 1]}"


def dia_chi_may_chu(root: Path | str | None) -> str:
    """Máy chủ của công ty ở `root`; rỗng khi công ty đó không chạy. Thư mục chưa ghi sổ (bản phát triển) thì `:8080`."""
    return _dia_chi(root, ("AI_OFFICE_CORE_URL",), True)


def dia_chi_web(root: Path | str | None) -> str:
    return _dia_chi(root, ("AI_OFFICE_PIXEL_URL", "PIXEL_OFFICE_INTERNAL_URL"), False)


def dau_cong_ty(root: Path | str | None) -> dict[str, str]:
    """Tiêu đề ghi rõ lời gọi này của công ty nào."""
    ma = ma_cong_ty(root) if root is not None else ""
    return {DAU_CONG_TY: ma} if ma else {}


# --- Bật, tạm dừng một công ty ----------------------------------------------------------------------------------------


def _cong_ranh(dai: Iterable[int], da_dung: set[int]) -> int:
    for cong in dai:
        if cong in da_dung:
            continue
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
            try:
                s.bind(("127.0.0.1", cong))
            except OSError:
                continue
        return cong
    raise ValueError("Máy không còn cổng trống cho công ty mới. Tạm dừng bớt một công ty rồi thử lại.")


def bat(ma: str) -> CongTy:
    """Ghi sổ máy: công ty `ma` chạy song song với các công ty khác, có cặp cổng riêng. Không khởi động tiến trình."""
    from .workspace_manager import _load_registry, _registry_file_path, _write_json_atomic

    so = _load_registry()
    entry = so["companies"].get(ma)
    if not isinstance(entry, dict):
        raise KeyError(f"Chưa có công ty {ma} trên máy này.")
    if not so.get("active_company"):
        so["active_company"] = ma
    if ma != so["active_company"] and _cong(entry) is None:
        cong = [c for e in so["companies"].values() if isinstance(e, dict) and (c := _cong(e)) is not None]
        entry["cong"] = {
            "core": _cong_ranh(DAI_CORE, {c[0] for c in cong}),
            "web": _cong_ranh(DAI_WEB, {c[1] for c in cong}),
        }
    entry["status"] = "active"
    _write_json_atomic(_registry_file_path(), so)
    ct = _cua_dong(ma, entry, so["active_company"])
    if ct is None:
        raise ValueError(f"Công ty {ma} thiếu thư mục trong sổ máy.")
    return ct


def tam_dung(ma: str) -> None:
    """Ghi sổ máy: công ty `ma` không chạy nữa. Công ty chính thì không: web của nó là cửa vào chung."""
    from .workspace_manager import _load_registry, _registry_file_path, _write_json_atomic

    so = _load_registry()
    entry = so["companies"].get(ma)
    if not isinstance(entry, dict):
        raise KeyError(f"Chưa có công ty {ma} trên máy này.")
    if ma == so.get("active_company"):
        raise ValueError("Công ty chính giữ cửa vào chung nên không tạm dừng được. Chuyển công ty chính trước.")
    entry["status"] = "paused"
    _write_json_atomic(_registry_file_path(), so)


def _thu_muc_trang_thai() -> Path:
    from .workspace_manager import resolve_registry_dir

    return resolve_registry_dir() / "state"


def nho_bat(ma: str) -> str:
    """Nhờ tác vụ khởi động bật tiến trình của công ty `ma` mà không đụng công ty đang chạy. Trả mã kết quả của
    `gac_web.bat_tac_vu`. Đi qua Task Scheduler để tiến trình không nằm trong vùng chứa của Claude Desktop."""
    from . import gac_web
    from .workspace_manager import _write_json_atomic

    tep = _thu_muc_trang_thai() / TEP_CAN_BAT
    try:
        cu = json.loads(tep.read_text(encoding="utf-8")).get("cong_ty") or []
    except (OSError, ValueError, AttributeError):
        cu = []
    _write_json_atomic(tep, {"cong_ty": sorted({*(x for x in cu if isinstance(x, str)), ma})})
    ket, chi_tiet = gac_web.bat_tac_vu()
    if ket in ("da_bat", "dang_chay"):
        return ket
    # Máy chưa có tác vụ (bản cài tay): bật thẳng bằng cùng một kịch bản.
    if sys.platform != "win32":
        return ket
    from .workspace_manager import list_registered_companies

    kich_ban = Path(str(list_registered_companies().get("engine_root") or "")) / "deploy" / "windows-vps" / "start-office.ps1"
    if not kich_ban.is_file():
        return f"{ket} {chi_tiet}".strip()
    subprocess.Popen(
        [gac_web._powershell(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(kich_ban), "-Company", ma],
        stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
        creationflags=subprocess.CREATE_NO_WINDOW | subprocess.DETACHED_PROCESS,
    )
    return "da_bat"


# --- Thứ cả máy dùng chung: sức máy và Chrome ---------------------------------------------------------------------------

SO_VAI_CUNG_LUC = 4  # máy 16 GB: bốn nhân sự làm cùng lúc, cộng các CEO
LUOT_TREO = dt.timedelta(hours=2)  # lượt chưa đóng quá bấy lâu là lượt treo, không tính
CHROME_NGHI = dt.timedelta(minutes=15)  # như khoá Chrome trong một công ty (`office_hook._CHROME_KHOA_PHUT`)


def _cau_hinh_may() -> dict[str, Any]:
    """`<AI_OFFICE_HOME>/cau-hinh-may.json`, người cài đặt sửa tay; không có hay hỏng thì rỗng."""
    from .workspace_manager import resolve_registry_dir

    try:
        data = json.loads((resolve_registry_dir() / "cau-hinh-may.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def so_vai_cung_luc() -> int:
    """Người cài đặt đổi được bằng khoá `so_vai_cung_luc` trong `cau-hinh-may.json`."""
    so = _cau_hinh_may().get("so_vai_cung_luc")
    return so if isinstance(so, int) and not isinstance(so, bool) and 1 <= so <= 40 else SO_VAI_CUNG_LUC


def het_cho_may(now: dt.datetime | None = None) -> bool:
    """Máy đang đủ người làm: lời đánh thức chờ thêm một nhịp. Chỉ xét khi có từ hai công ty cùng chạy (một công ty thì app
    đã tự giới hạn số đoạn chat); CEO không tính và không bao giờ phải chờ."""
    ds = dang_chay()
    if len(ds) < 2:
        return False
    moc = ((now or dt.datetime.now(dt.timezone.utc)) - LUOT_TREO).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    dang_lam = 0
    for ct in ds:
        db = ct.thu_muc / ".memory" / "office_brain.db"
        if not db.is_file():
            continue
        try:
            conn = sqlite3.connect(f"{db.as_uri()}?mode=ro", uri=True, timeout=1.0)
            try:
                dang_lam += int(conn.execute(
                    "SELECT COUNT(DISTINCT session_id) FROM luot_chay WHERE ket_thuc_luc IS NULL AND vai != 'ceo' AND bat_dau_luc >= ?",
                    (moc,),
                ).fetchone()[0])
            finally:
                conn.close()
        except sqlite3.Error:
            continue  # kho đang bận hay chưa có bảng lượt chạy: không vì thế mà bắt công ty khác chờ
    return dang_lam >= so_vai_cung_luc()


def _tep_chrome() -> Path:
    return _thu_muc_trang_thai() / "khoa-chrome.json"


def cong_ty_dang_dung_chrome(root: Path | str, now: dt.datetime) -> str | None:
    """Tên công ty KHÁC đang dùng Chrome của máy, hoặc None. Hai công ty chung một trình duyệt và một tài khoản đăng nhập."""
    ds = dang_chay()
    if len(ds) < 2:
        return None
    try:
        khoa = json.loads(_tep_chrome().read_text(encoding="utf-8"))
        luc = dt.datetime.fromisoformat(str(khoa["luc"]))
        ma = str(khoa["cong_ty"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    if ma == ma_cong_ty(root) or not dt.timedelta(0) <= now - luc < CHROME_NGHI:
        return None
    return next((c.ten for c in ds if c.ma == ma), None)


def ghi_dung_chrome(root: Path | str, now: dt.datetime) -> None:
    from .workspace_manager import _write_json_atomic

    if len(dang_chay()) > 1 and (ma := ma_cong_ty(root)):
        _write_json_atomic(_tep_chrome(), {"cong_ty": ma, "luc": now.isoformat()})


# --- Tài khoản dùng chung: ALL1 Chat và Trang Facebook ------------------------------------------------------------------
# Kết nối ALL1 Chat gắn với tài khoản Claude, Trang Facebook gắn với Chrome của máy: công ty nào trên máy cũng gọi và mở
# được. Không chốt thì công ty mới đọc số liệu, trả lời khách hay đăng bài lên Trang của công ty đang có (23/12/2026).


def chu_ket_noi_all1_chat(root: Path | str, ma_ket_noi: str) -> str | None:
    """Tên công ty KHÁC đang giữ kết nối ALL1 Chat này, None nếu công ty ở `root` được dùng. Mặc định là của công ty chính;
    công ty khác có ALL1 Chat riêng thì người cài đặt ghi `{"ket_noi_all1_chat": {"<mã kết nối>": "<mã công ty>"}}`."""
    ds = dang_chay()
    if len(ds) < 2:
        return None
    so = _cau_hinh_may().get("ket_noi_all1_chat")
    ma = str((so.get(ma_ket_noi) if isinstance(so, dict) else "") or next((c.ma for c in ds if c.chinh), ""))
    if not ma or ma == ma_cong_ty(root):
        return None
    return next((c.ten for c in ds if c.ma == ma), ma)


_LINK_FACEBOOK_RE = re.compile(r"https?://(?:www\.|m\.|web\.)?(?:facebook|fb)\.com/[^\s|)>\]\"']+", re.IGNORECASE)


def trang_facebook(root: Path | str) -> list[dict[str, str]]:
    """Trang Facebook của công ty, theo bảng Kênh (mục 1) trong `wiki/kenh-tai-nguyen.md`: `{"ten", "link"}`."""
    try:
        chu = (Path(root) / "wiki" / "kenh-tai-nguyen.md").read_text(encoding="utf-8-sig")
    except (OSError, ValueError):
        return []
    muc = re.search(r"^## 1\..*?(?=^## |\Z)", chu, re.MULTILINE | re.DOTALL)
    ra = []
    for dong in (muc.group(0) if muc else "").splitlines():
        if dong.lstrip().startswith("|") and (link := _LINK_FACEBOOK_RE.search(dong)):
            ra.append({"ten": dong.strip().strip("|").split("|")[0].strip(), "link": link.group(0).rstrip(".,;")})
    return ra


def thieu_trang_rieng(root: Path | str) -> str:
    """Lý do chưa được đụng Facebook: máy có từ hai công ty mà công ty này chưa ghi Trang của mình. Rỗng là được."""
    if len(dang_chay()) < 2 or trang_facebook(root):
        return ""
    return (
        "Máy này có nhiều công ty dùng chung một Chrome, mà công ty này chưa ghi Trang Facebook của mình. Hỏi chủ link Trang, "
        "ghi vào bảng Kênh (mục 1) của wiki/kenh-tai-nguyen.md rồi làm lại. Không dùng Trang của công ty khác."
    )


# --- Hỏi thăm công ty khác trên cùng máy ------------------------------------------------------------------------------


def goi(ct: CongTy, duong: str, *, timeout: float = 1.5) -> dict[str, Any] | None:
    """GET một đường của máy chủ công ty `ct`; không trả lời được thì None."""
    req = urllib.request.Request(ct.may_chu + duong, headers={DAU_CONG_TY: ct.ma})
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(req, timeout=timeout) as resp:
            data = json.loads(resp.read(4_000_000).decode("utf-8", errors="replace"))
    except (urllib.error.URLError, OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def dang_nghe(cong: int, timeout: float = 0.3) -> bool:
    try:
        with socket.create_connection(("127.0.0.1", cong), timeout=timeout):
            return True
    except OSError:
        return False
