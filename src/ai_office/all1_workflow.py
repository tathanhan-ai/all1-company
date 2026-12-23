"""ALL1 WorkFlow (TTA VideoFlow): trình khách MCP chỉ đọc và tệp trạng thái.

Nói chuyện với máy chủ MCP `tta-videoflow` qua stdio (JSON-RPC 2.0, mỗi dòng một tin).
Cổng chung `goi` chỉ cho phép các công cụ đọc trong `CONG_CU_CHI_DOC`; riêng `mo_du_an`
đi qua cổng hẹp chỉ cho phép đúng `project_open`.
"""
from __future__ import annotations

import json
import os
import queue
import subprocess
import sys
import threading
import time
import unicodedata
from datetime import datetime
from pathlib import Path

from .bai_tuan import _gio_vn
from .thay_tep import thay_tep

CONG_CU_CHI_DOC: tuple[str, ...] = ("videoflow_version", "flow_status", "flow_get_plan")
_CONG_CU_MO_DU_AN: tuple[str, ...] = ("project_open",)

TRANG_THAI_REL = ".memory/all1-workflow.json"
_PROTOCOL = "2025-06-18"
_TEN_EXE = "tta-videoflow-mcp.exe"


class LoiMcp(RuntimeError):
    """Lỗi khi nói chuyện với máy chủ MCP (không chạy được, treo, hết hạn, công cụ báo lỗi)."""


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


# ---------------------------------------------------------------- tìm lệnh

def tim_mcp_exe() -> Path | None:
    raw = os.environ.get("TTA_VIDEOFLOW_MCP", "").strip()
    if raw:
        p = Path(raw)
        if p.is_file():
            return p
    profile = os.environ.get("USERPROFILE", "").strip() or str(Path.home())
    p = Path(profile) / "TTA-VideoFlow-MCP" / _TEN_EXE
    return p if p.is_file() else None


def lenh_mac_dinh() -> list[str] | None:
    exe = tim_mcp_exe()
    return [str(exe), "auto"] if exe else None


# ---------------------------------------------------------------- trình khách stdio

def _doc_luong(stdout, q: "queue.Queue[str | None]") -> None:
    try:
        for dong in stdout:  # luồng nhị phân: không dịch xuống dòng
            q.put(dong.decode("utf-8", errors="replace"))
    except Exception:  # noqa: BLE001 - tiến trình con bị kill giữa chừng
        pass
    finally:
        q.put(None)


def _chay(lenh: list[str], loi_goi: list[tuple[str, dict]], timeout_s: float) -> list[dict]:
    """Mở một tiến trình, bắt tay, chạy lần lượt các lời gọi, trả kết quả đã giải mã. Hết hạn thì kill."""
    if not lenh:
        raise LoiMcp("Thiếu lệnh chạy máy chủ MCP.")
    kwargs: dict = {}
    if sys.platform == "win32":
        kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW
    try:
        proc = subprocess.Popen(
            lenh, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
            env=dict(os.environ), **kwargs,
        )
    except (OSError, ValueError) as e:
        raise LoiMcp(f"Không chạy được máy chủ MCP: {e}") from e

    q: "queue.Queue[str | None]" = queue.Queue()
    threading.Thread(target=_doc_luong, args=(proc.stdout, q), daemon=True).start()
    han = time.monotonic() + timeout_s
    next_id = 0

    def gui(msg: dict) -> None:
        try:
            # UTF-8 nhị phân, mỗi tin kết thúc bằng LF (không CRLF trên Windows)
            proc.stdin.write(json.dumps(msg, ensure_ascii=False).encode("utf-8") + b"\n")
            proc.stdin.flush()
        except (OSError, ValueError) as e:
            raise LoiMcp(f"Không ghi được vào máy chủ MCP: {e}") from e

    def yeu_cau(method: str, params: dict) -> dict:
        nonlocal next_id
        next_id += 1
        rid = next_id
        gui({"jsonrpc": "2.0", "id": rid, "method": method, "params": params})
        while True:
            con = han - time.monotonic()
            if con <= 0:
                raise LoiMcp(f"Máy chủ MCP không trả lời trong {timeout_s:g} giây.")
            try:
                dong = q.get(timeout=con)
            except queue.Empty:
                raise LoiMcp(f"Máy chủ MCP không trả lời trong {timeout_s:g} giây.") from None
            if dong is None:
                raise LoiMcp("Máy chủ MCP đã đóng kết nối.")
            dong = dong.strip()
            if not dong:
                continue
            try:
                msg = json.loads(dong)
            except ValueError:
                continue
            if not isinstance(msg, dict) or msg.get("id") != rid:
                continue
            if msg.get("error"):
                err = msg["error"]
                raise LoiMcp(str(err.get("message", err)) if isinstance(err, dict) else str(err))
            res = msg.get("result")
            return res if isinstance(res, dict) else {}

    try:
        yeu_cau("initialize", {
            "protocolVersion": _PROTOCOL, "capabilities": {},
            "clientInfo": {"name": "vanphongai", "version": "1"},
        })
        gui({"jsonrpc": "2.0", "method": "notifications/initialized"})
        ket_qua: list[dict] = []
        for ten, doi_so in loi_goi:
            res = yeu_cau("tools/call", {"name": ten, "arguments": doi_so})
            content = res.get("content")
            text = ""
            if isinstance(content, list) and content and isinstance(content[0], dict):
                text = str(content[0].get("text", ""))
            if res.get("isError"):
                raise LoiMcp(text or f"Công cụ {ten} báo lỗi.")
            try:
                du_lieu = json.loads(text)
            except ValueError as e:
                raise LoiMcp(f"Kết quả {ten} không phải JSON.") from e
            ket_qua.append(du_lieu if isinstance(du_lieu, dict) else {"gia_tri": du_lieu})
        return ket_qua
    finally:
        try:
            proc.kill()
        except OSError:
            pass
        try:
            proc.wait(timeout=5)
        except Exception:  # noqa: BLE001
            pass
        for f in (proc.stdin, proc.stdout):
            try:
                f.close()
            except Exception:  # noqa: BLE001
                pass


def _lenh_hoac_loi(lenh: list[str] | None) -> list[str]:
    lenh = lenh if lenh is not None else lenh_mac_dinh()
    if not lenh:
        raise LoiMcp("Chưa cài ALL1 WorkFlow (không thấy tta-videoflow-mcp).")
    return lenh


def goi(ten: str, doi_so: dict | None = None, *, lenh: list[str] | None = None,
        timeout_s: float = 20.0) -> dict:
    if ten not in CONG_CU_CHI_DOC:
        raise ValueError(f"Công cụ không được phép (chỉ đọc): {ten}")
    return _chay(_lenh_hoac_loi(lenh), [(ten, doi_so or {})], timeout_s)[0]


def mo_du_an(path: Path, *, lenh: list[str] | None = None, timeout_s: float = 30.0) -> dict:
    """Cổng hẹp: chỉ gọi `project_open` với đường dẫn đã cho."""
    ten = _CONG_CU_MO_DU_AN[0]
    return _chay(_lenh_hoac_loi(lenh), [(ten, {"path": str(path)})], timeout_s)[0]


# ---------------------------------------------------------------- trạng thái

def trang_thai(*, lenh: list[str] | None = None, timeout_s: float = 20.0) -> dict:
    """Không bao giờ ném: mọi lỗi (kể cả khi phân tích trả lời) quy về `mat_ket_noi`."""
    def kq(tt: str, chi_tiet: str, open_project=None, logged_in=None, che_do=None) -> dict:
        return {"trang_thai": tt, "open_project": open_project, "logged_in": logged_in,
                "che_do": che_do, "chi_tiet": _nfc(chi_tiet)}

    try:
        lenh = lenh if lenh is not None else lenh_mac_dinh()
        if not lenh:
            return kq("chua_cai", "Chưa cài ALL1 WorkFlow (không thấy tta-videoflow-mcp).")
        try:
            ver, fs = _chay(lenh, [("videoflow_version", {}), ("flow_status", {})], timeout_s)
        except LoiMcp as e:
            return kq("mat_ket_noi", f"Không nói chuyện được với ALL1 WorkFlow: {e}")

        mcp = ver.get("mcp") if isinstance(ver.get("mcp"), dict) else {}
        che_do = mcp.get("mode") if isinstance(mcp.get("mode"), str) else None
        open_project = ver.get("openProject") or None
        logged_in = fs.get("loggedIn") if isinstance(fs.get("loggedIn"), bool) else None
        if che_do != "window":
            return kq("mat_ket_noi", "Ứng dụng chưa mở cửa sổ (chế độ không cửa sổ).", open_project, logged_in, che_do)
        if "flow" not in (ver.get("capabilities") or ()):
            return kq("mat_ket_noi", "Ứng dụng không có khả năng điều khiển Flow.", open_project, logged_in, che_do)
        if not open_project:
            return kq("mat_ket_noi", "Ứng dụng chưa mở dự án nào.", None, logged_in, che_do)
        if fs.get("loggedIn") is not True:
            return kq("can_dang_nhap", "Cần đăng nhập Google Flow trong ứng dụng.", open_project, logged_in, che_do)
        return kq("phuc_vu", "Đang phục vụ.", open_project, True, che_do)
    except Exception as e:  # noqa: BLE001 - trả lời lạ không được làm hỏng người gọi
        return kq("mat_ket_noi", f"Không đọc được trả lời của ALL1 WorkFlow ({type(e).__name__}).")


# ---------------------------------------------------------------- cấu hình

def cau_hinh_cong_ty(root: Path) -> dict | None:
    try:
        data = json.loads((Path(root) / "company.json").read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return None
    vf = data.get("video_flow") if isinstance(data, dict) else None
    return vf if isinstance(vf, dict) else None


def _home(home: Path | None) -> Path:
    if home is not None:
        return Path(home)
    from .lemo_opuscar import ai_office_home
    return ai_office_home()


def _ghi_json_nguyen_tu(dich: Path, data: dict) -> None:
    dich.parent.mkdir(parents=True, exist_ok=True)
    tmp = dich.with_name(dich.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    thay_tep(tmp, dich)


def doc_cau_hinh_may(home: Path | None = None) -> dict:
    try:
        data = json.loads((_home(home) / "config" / "videoflow.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def ghi_cau_hinh_may(app: Path, home: Path | None = None) -> Path:
    dich = _home(home) / "config" / "videoflow.json"
    _ghi_json_nguyen_tu(dich, {"app": str(app), "ten_tien_trinh": Path(app).name.lower()})
    return dich


# ---------------------------------------------------------------- tệp lần kiểm

_KHOA_GIU = ("luc_watchdog_kiem", "watchdog_cuoi")


def cap_nhat_trang_thai(root: Path, **khoa) -> None:
    """Ghi thêm/đổi vài khoá vào tệp lần kiểm, giữ các khoá khác."""
    cu = doc_lan_kiem(root) or {}
    cu.update(khoa)
    _ghi_json_nguyen_tu(Path(root) / TRANG_THAI_REL, cu)


def doc_lan_kiem(root: Path) -> dict | None:
    try:
        data = json.loads((Path(root) / TRANG_THAI_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def ghi_lan_kiem(root: Path, kq: dict, now: datetime) -> dict:
    cu = doc_lan_kiem(root) or {}
    tt = kq.get("trang_thai")
    lan_cu = cu.get("lan_mat_lien_tiep")
    lan_cu = lan_cu if isinstance(lan_cu, int) else 0
    moi = {
        "luc": _gio_vn(now).isoformat(),
        "trang_thai": tt,
        "chi_tiet": _nfc(str(kq.get("chi_tiet", ""))),
        "open_project": kq.get("open_project"),
        "lan_mat_lien_tiep": lan_cu + 1 if tt == "mat_ket_noi" else 0,
        "luc_mo_app": cu.get("luc_mo_app"),
    }
    for khoa in _KHOA_GIU:
        if khoa in cu:
            moi[khoa] = cu[khoa]
    _ghi_json_nguyen_tu(Path(root) / TRANG_THAI_REL, moi)
    return moi


def trang_thai_cho_den(root: Path) -> str | None:
    d = doc_lan_kiem(root)
    if not d:
        return None
    lan = d.get("lan_mat_lien_tiep")
    if isinstance(lan, int) and lan >= 2:
        return "mat_ket_noi"
    if d.get("trang_thai") == "can_dang_nhap":
        return "can_dang_nhap"
    return None


# ---------------------------------------------------------------- watchdog: mở lại ứng dụng và dự án

CO_REL = ".memory/khoi-dong-lai-workflow.json"
CACH_BAM_GIAY = 300
MO_APP_CACH_GIAY = 300
MOI_MO_GIAY = 600
KIEM_LAI_GIAY = 360


def _doc_iso(v) -> datetime | None:
    if not isinstance(v, str) or not v:
        return None
    try:
        return _gio_vn(datetime.fromisoformat(v))
    except ValueError:
        return None


def doc_co(root: Path) -> dict | None:
    try:
        data = json.loads((Path(root) / CO_REL).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def dat_co_khoi_dong_lai(root: Path, now: datetime, nguoi: str = "chu") -> tuple[bool, str]:
    cu = doc_co(root)
    luc_cu = _doc_iso(cu.get("luc_bam")) if cu else None
    if luc_cu is not None and 0 <= (_gio_vn(now) - luc_cu).total_seconds() < CACH_BAM_GIAY:
        return False, (f"Em vừa mở lại lúc {luc_cu.strftime('%H:%M')}, "
                       "anh/chị chờ vài phút rồi bấm lại giúp em.")
    _ghi_json_nguyen_tu(Path(root) / CO_REL,
                        {"luc_bam": _gio_vn(now).isoformat(), "nguoi": nguoi, "xu_ly": None})
    return True, "Đã ghi yêu cầu mở lại ứng dụng."


def dang_mo_lai(root: Path, now: datetime) -> bool:
    """Watchdog vừa xử lý cờ khởi động lại dưới MOI_MO_GIAY giây trước."""
    luc = _doc_iso((doc_co(root) or {}).get("xu_ly"))
    return luc is not None and 0 <= (_gio_vn(now) - luc).total_seconds() < MOI_MO_GIAY


def ghi_luc_mo_app(root: Path, now: datetime) -> None:
    cu = doc_lan_kiem(root) or {}
    cu["luc_mo_app"] = _gio_vn(now).isoformat()
    _ghi_json_nguyen_tu(Path(root) / TRANG_THAI_REL, cu)


def du_an_gan_nhat(thu_muc: Path) -> Path | None:
    goc = Path(thu_muc) / "du-an"
    try:
        con = [p for p in goc.iterdir() if p.is_dir()]
        return max(con, key=lambda p: p.stat().st_mtime) if con else None
    except OSError:
        return None


def _bang_tien_trinh_mac_dinh() -> dict:
    from .hooks.proc_watch import _process_table
    return _process_table()


def _co_tien_trinh(ten: str, bang: dict) -> bool:
    ten = ten.lower()
    return any(str(v[1]).lower() == ten for v in bang.values())


def _dong_app_mac_dinh(ten: str) -> None:
    kw: dict = {"capture_output": True}
    if sys.platform == "win32":
        kw["creationflags"] = subprocess.CREATE_NO_WINDOW
    subprocess.run(["taskkill", "/IM", ten], **kw)
    han = time.monotonic() + 10
    while time.monotonic() < han:
        if not _co_tien_trinh(ten, _bang_tien_trinh_mac_dinh()):
            return
        time.sleep(0.5)
    subprocess.run(["taskkill", "/F", "/IM", ten], **kw)


def _mo_app_mac_dinh(app: Path) -> None:
    subprocess.Popen([str(app)], cwd=str(Path(app).parent))


def vong_watchdog(root, now, **kw) -> dict:
    """Một vòng watchdog; lưu kết quả vòng gần nhất (`watchdog_cuoi`) để người cài đọc từ xa."""
    root = Path(root)
    now = _gio_vn(now)
    kq = _vong_watchdog(root, now, **kw)
    if kq.get("viec") != "bo_qua":
        try:
            cap_nhat_trang_thai(root, watchdog_cuoi={
                "luc": now.isoformat(), "viec": kq.get("viec"), "ghi_chu": kq.get("ghi_chu")})
        except OSError:
            pass
    return kq


def _vong_watchdog(root, now, *, bang_tien_trinh=None, mo_app=None, dong_app=None, lenh_mcp=None) -> dict:
    root = Path(root)
    now = _gio_vn(now)

    def kq(viec: str, ghi_chu: str) -> dict:
        return {"viec": viec, "ghi_chu": ghi_chu}

    vf = cau_hinh_cong_ty(root)
    may = doc_cau_hinh_may()
    app = may.get("app")
    ten = str(may.get("ten_tien_trinh") or (Path(app).name.lower() if app else ""))
    if not vf or not app or not ten:
        return kq("bo_qua", "Chưa cấu hình ALL1 WorkFlow.")
    app = Path(app)
    mo_app = mo_app or _mo_app_mac_dinh
    dong_app = dong_app or _dong_app_mac_dinh

    co = doc_co(root)
    if co and co.get("luc_bam") and not co.get("xu_ly"):
        dong_app(ten)
        co["xu_ly"] = now.isoformat()  # ghi trước khi mở: mo_app ném lỗi cũng không đóng lần nữa ở vòng sau
        _ghi_json_nguyen_tu(root / CO_REL, co)
        mo_app(app)
        ghi_luc_mo_app(root, now)
        return kq("khoi_dong_lai", "Đã đóng và mở lại ứng dụng theo yêu cầu.")

    bang = bang_tien_trinh if bang_tien_trinh is not None else _bang_tien_trinh_mac_dinh()
    if not bang:  # chụp danh sách tiến trình lỗi: chưa biết, không mở thêm một bản ứng dụng
        return kq("on", "không đọc được danh sách tiến trình")
    lan_kiem = doc_lan_kiem(root) or {}
    luc_mo = _doc_iso(lan_kiem.get("luc_mo_app"))
    tuoi = (now - luc_mo).total_seconds() if luc_mo else None
    if not _co_tien_trinh(ten, bang):
        if tuoi is None or tuoi < 0 or tuoi > MO_APP_CACH_GIAY:
            mo_app(app)
            ghi_luc_mo_app(root, now)
            return kq("mo_app", "Ứng dụng đang tắt, đã mở lại.")
        return kq("on", "Đã mở ứng dụng, đang chờ nó lên.")

    vua_mo = tuoi is not None and 0 <= tuoi <= MOI_MO_GIAY
    if not vua_mo:
        if trang_thai_cho_den(root) is None:
            return kq("on", "Ứng dụng đang chạy.")
        luc_kiem = _doc_iso(lan_kiem.get("luc_watchdog_kiem"))
        if luc_kiem is not None and 0 <= (now - luc_kiem).total_seconds() < KIEM_LAI_GIAY:
            return kq("on", "Ứng dụng đang chạy, đèn đang báo lỗi, chưa tới lúc kiểm lại.")
    try:
        cap_nhat_trang_thai(root, luc_watchdog_kiem=now.isoformat())
        tt = trang_thai(lenh=lenh_mcp)
        if tt.get("trang_thai") in ("phuc_vu", "can_dang_nhap"):
            ghi_lan_kiem(root, tt, now)  # không bao giờ lưu mat_ket_noi từ watchdog (giữ luật hai lần gác liền)
        if (tt.get("che_do") == "window" and tt.get("open_project") is None
                and tt.get("trang_thai") == "mat_ket_noi"):
            thu_muc = vf.get("thu_muc")
            du_an = du_an_gan_nhat(Path(thu_muc)) if thu_muc else None
            if du_an is None:
                return kq("on", "Ứng dụng chưa mở dự án nhưng chưa có dự án nào để mở.")
            mo_du_an(du_an, lenh=lenh_mcp)
            return kq("mo_du_an", f"Đã mở lại dự án {du_an.name}.")
    except Exception as e:  # noqa: BLE001 - watchdog không được làm hỏng vòng chạy
        return kq("on", f"Chưa nói chuyện được với ứng dụng ({type(e).__name__}).")
    return kq("on", "Ứng dụng đang chạy.")
