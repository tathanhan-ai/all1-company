r"""Người gác web văn phòng: giữ core FastAPI `:8080` và Văn phòng 2D/3D `:3100` luôn chạy.

Chạy trong mỗi vòng `desktop-watch` (tác vụ `AI-Office-Desktop`, mỗi 2 phút), không phải trong `vong-tuan gac`
(mỗi 30 phút): hai lần kiểm hỏng liền là bật lại sau khoảng 2–4 phút thay vì 30–60 phút.

* Kiểm `http://127.0.0.1:8080/api/overview` (phải có `"ok": true`) và `http://127.0.0.1:3100/api/health`
  (phải có `"status": "ok"`). Cổng lấy từ `<AI_OFFICE_HOME>\pids.json` do `start-office.ps1` ghi.
* Không có `pids.json`: `stop-office.ps1` đã dọn (người cài cố ý tắt web, `switch-company.ps1 -PauseOnly`,
  `cap-nhat.ps1` đang thay bản) hoặc web chưa bật lần nào. Người gác không bật gì.
* `pids.json` ghi `"pixel": null`: lần bật trước `start-office.ps1` đã không chạy được `:3100` (thiếu node hay bản
  dựng). Bật lại cũng không ra nên chỉ gác `:8080`.
* Hỏng `LAN_HONG_TOI_THIEU` lần kiểm liền thì bật lại **qua tác vụ** `AI-Office-Startup` (`Start-ScheduledTask`),
  không bao giờ chạy `start-office.ps1` trực tiếp: lệnh bật từ trong Claude Desktop nằm trong vùng chứa MSIX của app
  và chết theo app (VPS-07, docs/20; sự cố 10/12/2026).
* Chống bật lặp: giữa hai lần bật cách ít nhất `CACH_BAT_GIAY` (10, 30, rồi 60 phút khi bật liền mà web vẫn không
  lên). Trạng thái ở `<công ty>\.claude\state\gac-web.json`.
* Báo kênh Telegram của người cài đặt (không bao giờ báo chủ shop): một tin khi phải bật lại (một lần mỗi đợt; đợt
  hết khi web chạy ổn `ON_DINH_GIAY` sau lần bật cuối), một tin khi bật `LAN_BAT_BAO_KHO` lần liền mà vẫn không lên,
  một tin khi không gọi được tác vụ.

Biến `AI_OFFICE_GAC_WEB=0` tắt hẳn bước này (bộ test đặt sẵn để không bao giờ gọi tác vụ Windows thật).
"""

from __future__ import annotations

import http.client
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Callable

from .thay_tep import thay_tep

TAC_VU_KHOI_DONG = "AI-Office-Startup"
TRANG_THAI_REL = Path(".claude") / "state" / "gac-web.json"
BIEN_TAT = "AI_OFFICE_GAC_WEB"
CONG_CORE = 8080
CONG_PIXEL = 3100
LAN_HONG_TOI_THIEU = 2
CACH_BAT_GIAY = (600, 1800, 3600)  # sau lần bật liền thứ 1, 2, 3 trở đi mà web chưa lên lại
LAN_BAT_BAO_KHO = 3
ON_DINH_GIAY = 1800
HET_GIO_CORE_GIAY = 10.0  # /api/overview đi qua khoá API của core: chừa chỗ cho một yêu cầu chậm
HET_GIO_PIXEL_GIAY = 5.0
HET_GIO_TAC_VU_GIAY = 60.0

_VN = timezone(timedelta(hours=7))
_TEN_TAC_VU_RE = re.compile(r"^[A-Za-z0-9._-]+$")

# Kết quả gọi tác vụ (dòng cuối PowerShell in ra).
_LY_DO_KHONG_BAT = {
    "khong_co": "máy không có tác vụ {ten} (chạy lại register-tasks.ps1)",
    "bi_tat": "tác vụ {ten} đang bị tắt (Disabled)",
    "loi": "gọi Start-ScheduledTask lỗi: {chi_tiet}",
}


# --- trạng thái ----------------------------------------------------------------------


def _duong(root: Path) -> Path:
    return Path(root) / TRANG_THAI_REL


def doc_trang_thai(root: Path) -> dict[str, Any]:
    try:
        data = json.loads(_duong(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _ghi_trang_thai(root: Path, st: dict[str, Any]) -> None:
    path = _duong(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(st, ensure_ascii=False, indent=2), encoding="utf-8")
    thay_tep(tmp, path)


def _so(v: Any) -> int:
    return v if isinstance(v, int) and not isinstance(v, bool) else 0


def _gio(now: float) -> str:
    return datetime.fromtimestamp(now, _VN).strftime("%H:%M %d/%m")


# --- đích kiểm --------------------------------------------------------------------------


def ai_office_home() -> Path:
    from .workspace_manager import resolve_registry_dir

    return resolve_registry_dir()


def doc_pids(home: Path | None = None, song_song: str = "") -> dict[str, Any] | None:
    """`pids.json` của `start-office.ps1`; None khi không có (đã dừng có chủ ý) hoặc hỏng. Công ty chạy song song với
    công ty chính (`nhieu_cong_ty`) có tệp riêng `pids-<mã>.json`."""
    path = Path(home if home is not None else ai_office_home()) / (f"pids-{song_song}.json" if song_song else "pids.json")
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def _cong(muc: Any, mac_dinh: int) -> int:
    port = muc.get("port") if isinstance(muc, dict) else None
    return port if isinstance(port, int) and 0 < port < 65536 else mac_dinh


def cac_dich(pids: dict[str, Any]) -> list[tuple[str, str, str]]:
    """[(tên, url, kiểu)] cần kiểm. Bỏ `:3100` khi lần bật trước ghi `"pixel": null`."""
    core = f":{_cong(pids.get('core'), CONG_CORE)}"
    dich = [(core, f"http://127.0.0.1{core}/api/overview", "core")]
    if not _khong_gac_pixel(pids):
        pixel = f":{_cong(pids.get('pixel'), CONG_PIXEL)}"
        dich.append((pixel, f"http://127.0.0.1{pixel}/api/health", "pixel"))
    return dich


def _khong_gac_pixel(pids: dict[str, Any]) -> bool:
    return "pixel" in pids and pids["pixel"] is None


def kiem_url(url: str, kieu: str) -> tuple[bool, str]:
    """(sống?, chi tiết ngắn). Không qua proxy; chỉ địa chỉ 127.0.0.1."""
    het_gio = HET_GIO_CORE_GIAY if kieu == "core" else HET_GIO_PIXEL_GIAY
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    try:
        with opener.open(urllib.request.Request(url, method="GET"), timeout=het_gio) as resp:
            data = json.loads(resp.read(1_000_000).decode("utf-8", errors="replace"))
    except urllib.error.HTTPError as exc:
        return False, f"trả mã {exc.code}"
    except (OSError, http.client.HTTPException) as exc:  # URLError, từ chối kết nối, hết giờ, ngắt giữa chừng
        reason = getattr(exc, "reason", exc)
        return False, f"không trả lời ({type(reason).__name__})"
    except ValueError:
        return False, "trả lời không phải JSON"
    if kieu == "core":
        ok = isinstance(data, dict) and data.get("ok") is True
    else:
        ok = isinstance(data, dict) and data.get("status") == "ok"
    return (True, "ok") if ok else (False, "trả lời sai dạng")


# --- bật qua tác vụ -----------------------------------------------------------------------


def _powershell() -> str:
    root = os.environ.get("SystemRoot") or r"C:\Windows"
    exe = Path(root) / "System32" / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    return str(exe) if exe.is_file() else "powershell.exe"


def lenh_bat_tac_vu(ten: str = TAC_VU_KHOI_DONG) -> str:
    """Mã PowerShell: in một dòng `khong_co` | `dang_chay` | `bi_tat` | `da_bat` | `loi <lý do>`."""
    if not _TEN_TAC_VU_RE.match(ten):
        raise ValueError(f"Tên tác vụ không hợp lệ: {ten!r}")
    return (
        "try { [Console]::OutputEncoding = [Text.Encoding]::UTF8 } catch { }; $ErrorActionPreference = 'Stop'; "
        f"try {{ $t = Get-ScheduledTask -TaskName '{ten}' | Select-Object -First 1 }} catch {{ $t = $null }}; "
        "if ($null -eq $t) { 'khong_co'; exit 0 }; "
        "$s = [string]$t.State; "
        "if ($s -eq 'Running' -or $s -eq 'Queued') { 'dang_chay'; exit 0 }; "
        "if ($s -eq 'Disabled') { 'bi_tat'; exit 0 }; "
        "try { Start-ScheduledTask -InputObject $t; 'da_bat' } "
        "catch { 'loi ' + ($_.Exception.Message -replace '\\s+', ' ') }"
    )


def bat_tac_vu(ten: str = TAC_VU_KHOI_DONG) -> tuple[str, str]:
    """Nhờ Task Scheduler chạy `ten`. Trả (mã, chi tiết); mã là một khoá của `_LY_DO_KHONG_BAT`, `dang_chay` hay `da_bat`."""
    if sys.platform != "win32":
        return "loi", "chỉ chạy trên Windows"
    try:
        out = subprocess.run(
            [_powershell(), "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", lenh_bat_tac_vu(ten)],
            stdin=subprocess.DEVNULL, capture_output=True, timeout=HET_GIO_TAC_VU_GIAY,
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except subprocess.TimeoutExpired:
        return "loi", "PowerShell không trả lời"
    except OSError as exc:
        return "loi", f"không chạy được PowerShell ({type(exc).__name__})"
    return doc_ket_qua_bat(out.stdout.decode("utf-8", errors="replace"))


def doc_ket_qua_bat(stdout: str) -> tuple[str, str]:
    dong = [d.strip() for d in stdout.splitlines() if d.strip()]
    cuoi = dong[-1] if dong else ""
    if cuoi in ("khong_co", "dang_chay", "bi_tat", "da_bat"):
        return cuoi, ""
    if cuoi.startswith("loi"):
        return "loi", cuoi[3:].strip()[:200] or "không rõ"
    return "loi", "PowerShell không in kết quả"


# --- quyết định (thuần) ------------------------------------------------------------------


def khoang_cho(lan_bat_lien: int) -> int:
    """Số giây tối thiểu từ lần bật trước tới lần bật sau."""
    return CACH_BAT_GIAY[min(max(lan_bat_lien, 1), len(CACH_BAT_GIAY)) - 1]


def quyet(st: dict[str, Any], hong: list[str], now: float) -> str:
    """Việc của vòng này (đã cập nhật đếm trong `st`): on | cho_kiem_lai | dang_cho | bat_lai."""
    if not hong:
        st["lan_hong"] = 0
        st["lan_bat_lien"] = 0
        bat_luc = st.get("bat_luc")
        da_bao = [k for k in st.get("da_bao") or [] if k == "bat_lai"]
        if not (isinstance(bat_luc, (int, float)) and 0 <= now - bat_luc < ON_DINH_GIAY):
            da_bao = []  # chạy ổn đủ lâu: lần chết sau là đợt mới, báo lại
        st["da_bao"] = da_bao
        return "on"
    st["lan_hong"] = _so(st.get("lan_hong")) + 1
    if st["lan_hong"] < LAN_HONG_TOI_THIEU:
        return "cho_kiem_lai"
    bat_luc = st.get("bat_luc")
    if isinstance(bat_luc, (int, float)) and 0 <= now - bat_luc < khoang_cho(_so(st.get("lan_bat_lien"))):
        return "dang_cho"
    return "bat_lai"


# --- một vòng -----------------------------------------------------------------------------


def _tin(loai: str, st: dict[str, Any], chi_tiet: str, ten: str, ket_qua: tuple[str, str], now: float) -> str:
    if loai == "bat_lai":
        return (
            f"Web văn phòng không trả lời {st['lan_hong']} lần kiểm liền ({chi_tiet}). Người gác đã bật lại qua tác vụ "
            f"{ten} lúc {_gio(now)}. Nếu vẫn không lên sẽ thử lại sau 10, 30 rồi 60 phút và báo tiếp."
        )
    if loai == "chua_len":
        return (
            f"Web văn phòng đã được bật lại {st['lan_bat_lien']} lần liền qua tác vụ {ten} mà vẫn không lên "
            f"({chi_tiet}). Cần xem máy: nhat-ky\\runtime\\core-8080.err.log và pixel-3100.err.log trong thư mục công ty. "
            "Người gác vẫn thử lại mỗi 60 phút."
        )
    ma, them = ket_qua
    ly_do = _LY_DO_KHONG_BAT.get(ma, _LY_DO_KHONG_BAT["loi"]).format(ten=ten, chi_tiet=them or "không rõ")
    return (
        f"Web văn phòng không trả lời ({chi_tiet}) mà người gác không bật lại được: {ly_do}. "
        f"Cần vào máy chạy Start-ScheduledTask -TaskName '{ten}' trong PowerShell thường."
    )


def vong(
    root: Path,
    now: float | None = None,
    *,
    home: Path | None = None,
    dry_run: bool = False,
    kiem: Callable[[str, str], tuple[bool, str]] | None = None,
    bat: Callable[[str], tuple[str, str]] | None = None,
    bao: Callable[[str], bool] | None = None,
    ten: str = TAC_VU_KHOI_DONG,
) -> dict[str, Any]:
    """Một vòng gác web: kiểm, quyết, bật qua tác vụ nếu cần, báo người cài đặt. `dry_run` chỉ kiểm và nói sẽ làm gì."""
    root = Path(root)
    now = time.time() if now is None else now
    if os.environ.get(BIEN_TAT, "").strip() == "0":
        return {"viec": "tat", "ghi_chu": f"Bước gác web đang tắt ({BIEN_TAT}=0)."}
    song_song = _ma_song_song(root)
    if song_song and bat is None:
        bat = _nho_bat(song_song)  # chỉ bật lại công ty này, không khởi động lại công ty chính
    pids = doc_pids(home, song_song)
    st = doc_trang_thai(root)
    if pids is None:
        if not dry_run and (_so(st.get("lan_hong")) or _so(st.get("lan_bat_lien"))):
            st.update(lan_hong=0, lan_bat_lien=0)
            _ghi_trang_thai(root, st)
        return {
            "viec": "bo_qua",
            "ghi_chu": "Không có pids.json: web đã được dừng có chủ ý (stop-office.ps1) hoặc chưa bật lần nào.",
        }

    kiem = kiem or kiem_url
    hong: list[str] = []
    for ten_dich, url, kieu in cac_dich(pids):
        ok, chi = kiem(url, kieu)
        if not ok:
            hong.append(f"{ten_dich} {chi}")
    chi_tiet = "; ".join(hong)
    viec = quyet(st, hong, now)
    kq: dict[str, Any] = {"viec": viec, "hong": hong}
    if _khong_gac_pixel(pids):
        kq["pixel"] = "khong_gac"  # lần bật trước không chạy được :3100
    st["luc"] = datetime.fromtimestamp(now, _VN).isoformat(timespec="seconds")
    st["hong"] = hong

    if viec == "bat_lai" and not dry_run:
        ma, them = (bat or bat_tac_vu)(ten)
        st["ket_qua_bat"] = ma if not them else f"{ma}: {them}"
        kq["ket_qua_bat"] = st["ket_qua_bat"]
        if ma == "dang_chay":
            viec = "dang_khoi_dong"  # tác vụ đang chạy (ví dụ vừa khởi động máy): chờ, không tính là một lần bật
        else:
            st["bat_luc"] = now
            st["lan_bat_lien"] = _so(st.get("lan_bat_lien")) + 1
            if ma == "da_bat":
                st["tong_lan_bat"] = _so(st.get("tong_lan_bat")) + 1
            else:
                viec = "khong_bat_duoc"
        kq["viec"] = viec
        bao = bao or _bao_nguoi_cai_dat
        da_bao: list[str] = [k for k in st.get("da_bao") or [] if isinstance(k, str)]
        can: list[str] = []
        if ma == "da_bat":
            if "bat_lai" not in da_bao:
                can.append("bat_lai")
            if st["lan_bat_lien"] >= LAN_BAT_BAO_KHO and "chua_len" not in da_bao:
                can.append("chua_len")
        elif ma != "dang_chay" and f"khong_bat:{ma}" not in da_bao:
            can.append(f"khong_bat:{ma}")
        for loai in can:
            if bao(_tin(loai.split(":")[0], st, chi_tiet, ten, (ma, them), now)):
                da_bao.append(loai)
                kq.setdefault("da_bao", []).append(loai)
        st["da_bao"] = da_bao

    kq["ghi_chu"] = _ghi_chu(kq["viec"], st, chi_tiet, now, ten)
    st["viec"] = kq["viec"]
    if dry_run:
        kq["thu"] = True
        return kq
    _ghi_trang_thai(root, st)
    return kq


def _ma_song_song(root: Path) -> str:
    """Mã công ty khi nó chạy song song với công ty chính; công ty chính hay chưa ghi sổ thì rỗng."""
    from .nhieu_cong_ty import cua_thu_muc

    ct, _ = cua_thu_muc(root)
    return ct.ma if ct is not None and not ct.chinh else ""


def _nho_bat(ma: str) -> Callable[[str], tuple[str, str]]:
    def bat(_ten: str) -> tuple[str, str]:
        from .nhieu_cong_ty import nho_bat

        ma_kq, _, them = nho_bat(ma).partition(" ")
        return ma_kq, them

    return bat


def _bao_nguoi_cai_dat(text: str) -> bool:
    from . import thong_bao

    return thong_bao.gui_nguoi_cai_dat(text)


def _ghi_chu(viec: str, st: dict[str, Any], chi_tiet: str, now: float, ten: str) -> str:
    if viec == "on":
        return "Web văn phòng đang chạy."
    if viec == "cho_kiem_lai":
        return f"Web không trả lời ({chi_tiet}); chờ lần kiểm sau mới bật lại."
    if viec == "dang_cho":
        bat_luc = float(st.get("bat_luc") or now)
        sau = bat_luc + khoang_cho(_so(st.get("lan_bat_lien")))
        return f"Đã bật lại lúc {_gio(bat_luc)}, đang chờ web lên ({chi_tiet}); lần bật sau không trước {_gio(sau)}."
    if viec == "bat_lai":
        return f"Web không trả lời ({chi_tiet}): đã bật lại qua tác vụ {ten}."
    if viec == "dang_khoi_dong":
        return f"Tác vụ {ten} đang chạy; chờ nó bật xong."
    if viec == "khong_bat_duoc":
        return f"Web không trả lời ({chi_tiet}) và không bật lại được: {st.get('ket_qua_bat')}."
    return viec
