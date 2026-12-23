"""Truy cập từ xa qua Cloudflare Tunnel: công tắc bật tắt, mật khẩu đăng nhập, cấu hình tunnel (11/12/2026).

Cổng 3100 (`pixel-office/server/src/dangNhapTuXa.ts`) khoá mọi yêu cầu đi qua tunnel bằng mật khẩu, theo cách làm của
9router (MIT). Mô-đun này lo phần còn lại:

- `web-truy-cap.json` trong `<AI_OFFICE_HOME>`: `{"tunnel_bat": bool, "che_do": "quick"|"named", "ten_mien": [...]}`.
  Trang Cài đặt (thẻ Truy cập từ xa) đổi tệp này; tác vụ `AI-Office-TuXa` chạy `ai-office tunnel giu` đọc nó vài giây
  một lần và bật hoặc tắt cloudflared theo đó.
- `secrets/cloudflare-tunnel.env`: mã tunnel có tên (`CLOUDFLARE_TUNNEL_TOKEN`), chỉ người cài đặt dán vào.
- `secrets/web-dang-nhap.json`: băm scrypt của mật khẩu, cùng định dạng phía Node; `secrets/web-khoa-phien` là khoá ký
  phiên (xoá đi là mọi phiên hết hiệu lực).
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets as _secrets
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
import urllib.request
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .thay_tep import thay_tep

TEP_CAU_HINH = "web-truy-cap.json"
TEP_MA_TUNNEL = "cloudflare-tunnel.env"
TEP_MAT_KHAU = "web-dang-nhap.json"
TEP_KHOA_PHIEN = "web-khoa-phien"
MAT_KHAU_TOI_THIEU = 8
SCRYPT_N, SCRYPT_R, SCRYPT_P, SCRYPT_DK = 16384, 8, 1, 32
CHE_DO = ("quick", "named")
NHIP_GIAY = 3.0
CHO_KHOI_LAI_GIAY = 15.0
URL_CLOUDFLARED = "https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe"


def _home(home: Path | None) -> Path:
    if home is not None:
        return Path(home)
    from .workspace_manager import resolve_registry_dir

    return resolve_registry_dir()


# ---------- cấu hình ----------


def doc_cau_hinh(home: Path | None = None) -> dict[str, Any]:
    try:
        data = json.loads((_home(home) / TEP_CAU_HINH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def ghi_cau_hinh(home: Path | None = None, **doi: Any) -> dict[str, Any]:
    h = _home(home)
    cfg = doc_cau_hinh(h)
    cfg.update(doi)
    h.mkdir(parents=True, exist_ok=True)
    tmp = h / f"{TEP_CAU_HINH}.tmp"
    tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8", newline="\n")
    thay_tep(tmp, h / TEP_CAU_HINH)
    return cfg


def chuan_ten_mien(raw: str) -> str:
    """`https://Office.Vi-Du.vn/x` -> `office.vi-du.vn`; chuỗi không phải tên miền thì ValueError."""
    s = (raw or "").strip().lower()
    for tien_to in ("https://", "http://"):
        if s.startswith(tien_to):
            s = s[len(tien_to):]
    s = s.split("/", 1)[0].split(":", 1)[0].strip(".")
    phan = s.split(".")
    if len(phan) < 2 or not all(p and len(p) <= 63 and all(c.isalnum() or c == "-" for c in p) for p in phan):
        raise ValueError("Tên miền không hợp lệ, ví dụ: office.ten-mien.vn")
    return s


# ---------- mã tunnel ----------


def _tep_ma(home: Path) -> Path:
    return home / "secrets" / TEP_MA_TUNNEL


def ghi_ma_tunnel(home: Path | None, ma: str) -> None:
    ma = (ma or "").strip()
    if not ma or any(c.isspace() for c in ma) or len(ma) < 40:
        raise ValueError("Mã tunnel không hợp lệ: dán nguyên chuỗi mã Cloudflare đưa (thường bắt đầu bằng eyJ).")
    p = _tep_ma(_home(home))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(f"CLOUDFLARE_TUNNEL_TOKEN={ma}\n", encoding="utf-8", newline="\n")


def co_ma_tunnel(home: Path | None = None) -> bool:
    return bool(_doc_env(_tep_ma(_home(home))).get("CLOUDFLARE_TUNNEL_TOKEN", "").strip())


def _doc_env(p: Path) -> dict[str, str]:
    out: dict[str, str] = {}
    try:
        for dong in p.read_text(encoding="utf-8").splitlines():
            dong = dong.strip()
            if dong and not dong.startswith("#") and "=" in dong:
                k, v = dong.split("=", 1)
                out[k.strip()] = v.strip().strip('"')
    except OSError:
        pass
    return out


# ---------- mật khẩu ----------


def _bam(mat_khau: str, muoi: bytes) -> bytes:
    return hashlib.scrypt(
        unicodedata.normalize("NFC", mat_khau).encode("utf-8"),
        salt=muoi,
        n=SCRYPT_N,
        r=SCRYPT_R,
        p=SCRYPT_P,
        maxmem=64 * 1024 * 1024,
        dklen=SCRYPT_DK,
    )


def da_dat_mat_khau(home: Path | None = None) -> bool:
    try:
        d = json.loads((_home(home) / "secrets" / TEP_MAT_KHAU).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and d.get("thuat_toan") == "scrypt" and len(str(d.get("bam", ""))) == 64


def ghi_mat_khau(home: Path | None, mat_khau: str) -> None:
    """Đặt mật khẩu truy cập từ xa và làm mọi phiên cũ hết hiệu lực (xoá khoá ký phiên)."""
    if len(mat_khau or "") < MAT_KHAU_TOI_THIEU:
        raise ValueError(f"Mật khẩu cần ít nhất {MAT_KHAU_TOI_THIEU} ký tự.")
    h = _home(home)
    muoi = _secrets.token_bytes(16)
    ban = {
        "thuat_toan": "scrypt",
        "n": SCRYPT_N,
        "r": SCRYPT_R,
        "p": SCRYPT_P,
        "muoi": muoi.hex(),
        "bam": _bam(mat_khau, muoi).hex(),
        "doi_luc": datetime.now(timezone.utc).isoformat(timespec="seconds"),
    }
    d = h / "secrets"
    d.mkdir(parents=True, exist_ok=True)
    (d / TEP_MAT_KHAU).write_text(json.dumps(ban), encoding="utf-8", newline="\n")
    (d / TEP_KHOA_PHIEN).unlink(missing_ok=True)


def kiem_mat_khau(home: Path | None, mat_khau: str) -> bool:
    try:
        d = json.loads((_home(home) / "secrets" / TEP_MAT_KHAU).read_text(encoding="utf-8"))
        tinh = hashlib.scrypt(
            unicodedata.normalize("NFC", mat_khau).encode("utf-8"),
            salt=bytes.fromhex(d["muoi"]),
            n=int(d["n"]),
            r=int(d["r"]),
            p=int(d["p"]),
            maxmem=64 * 1024 * 1024,
            dklen=SCRYPT_DK,
        )
    except (OSError, ValueError, KeyError, TypeError):
        return False
    return _secrets.compare_digest(tinh.hex(), str(d["bam"]))


# ---------- cloudflared ----------


def tep_cloudflared(home: Path | None = None) -> Path:
    return _home(home) / "tools" / "cloudflared" / "cloudflared.exe"


def tim_cloudflared(home: Path | None = None) -> str:
    p = tep_cloudflared(home)
    if p.is_file():
        return str(p)
    return shutil.which("cloudflared") or ""


def _chu_ky_cloudflare(p: Path) -> bool:
    """Tệp có chữ ký số hợp lệ của Cloudflare (Windows Authenticode)."""
    lenh = (
        "$s = Get-AuthenticodeSignature -LiteralPath $env:VPAI_TEP; "
        "if ($s.Status -eq 'Valid' -and [string]$s.SignerCertificate.Subject -match 'Cloudflare') { 'ok' } else { 'khong' }"
    )
    try:
        kq = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", lenh],
            capture_output=True,
            text=True,
            timeout=60,
            env={**os.environ, "VPAI_TEP": str(p)},
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    except (OSError, subprocess.SubprocessError):
        return False
    return kq.stdout.strip() == "ok"


def cai_cloudflared(home: Path | None = None, *, tai: Callable[[str, Path], None] | None = None) -> str:
    """Tải cloudflared bản Windows chính thức về `<AI_OFFICE_HOME>/tools/cloudflared/`; chỉ giữ khi chữ ký Cloudflare hợp lệ."""
    co = tim_cloudflared(home)
    if co:
        return co
    if os.name != "nt":
        raise RuntimeError("Chỉ tự cài được trên Windows; máy khác cài cloudflared theo hướng dẫn của Cloudflare.")
    dich = tep_cloudflared(home)
    dich.parent.mkdir(parents=True, exist_ok=True)
    fd, tam = tempfile.mkstemp(prefix="cloudflared-", suffix=".download", dir=str(dich.parent))
    os.close(fd)
    tam_p = Path(tam)
    try:
        (tai or (lambda url, p: urllib.request.urlretrieve(url, p)))(URL_CLOUDFLARED, tam_p)  # noqa: S310 - địa chỉ cố định
        if not _chu_ky_cloudflare(tam_p):
            raise RuntimeError("Tệp tải về không có chữ ký số hợp lệ của Cloudflare, đã xoá, chưa cài.")
        thay_tep(tam_p, dich)
        return str(dich)
    finally:
        tam_p.unlink(missing_ok=True)


# ---------- trạng thái ----------


def trang_thai(home: Path | None = None) -> dict[str, Any]:
    """Trạng thái cho trang Cài đặt. Không có mã tunnel, không có link kèm mã máy chủ."""
    from .tunnel import read_tunnel_state, is_pid_alive

    h = _home(home)
    cfg = doc_cau_hinh(h)
    st = read_tunnel_state() or {}
    dang_chay = bool(st) and not st.get("stopped") and (is_pid_alive(st.get("cloudflared_pid")) or is_pid_alive(st.get("pid")))
    ten_mien = [str(x) for x in cfg.get("ten_mien", []) if isinstance(x, str)]
    return {
        "ok": True,
        "tunnel_bat": cfg.get("tunnel_bat") is True,
        "che_do": cfg.get("che_do") if cfg.get("che_do") in CHE_DO else "quick",
        "ten_mien": ten_mien[0] if ten_mien else "",
        "co_ma_tunnel": co_ma_tunnel(h),
        "cloudflared": bool(tim_cloudflared(h)),
        "da_dat_mat_khau": da_dat_mat_khau(h),
        "dang_chay": dang_chay,
        "dia_chi": str(st.get("public_url") or "") if dang_chay else "",
        "ket_noi_xong": bool(st.get("connector_registered")) if dang_chay else False,
    }


# ---------- giữ tunnel theo công tắc ----------


def _giet_cay(proc: subprocess.Popen[Any]) -> None:
    """Dừng tiến trình giám sát và cloudflared con của nó."""
    if proc.poll() is not None:
        return
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            capture_output=True,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
    else:
        proc.terminate()
    try:
        proc.wait(timeout=10)
    except subprocess.TimeoutExpired:
        proc.kill()


def lenh_giam_sat(home: Path, cfg: dict[str, Any]) -> tuple[list[str], dict[str, str]]:
    """Lệnh chạy `ai-office tunnel run` cho cấu hình hiện tại, và biến môi trường cho nó (có mã tunnel nếu kiểu named)."""
    che_do = cfg.get("che_do") if cfg.get("che_do") in CHE_DO else "quick"
    env = {k: v for k, v in os.environ.items() if not k.startswith(("CLOUDFLARE_TUNNEL_", "TUNNEL_TOKEN"))}
    env["CLOUDFLARE_TUNNEL_MODE"] = che_do
    if che_do == "named":
        env.update({k: v for k, v in _doc_env(_tep_ma(home)).items() if k.startswith("CLOUDFLARE_TUNNEL_")})
        ten = [str(x) for x in cfg.get("ten_mien", []) if isinstance(x, str)]
        if ten:
            env["CLOUDFLARE_TUNNEL_HOSTNAME"] = ten[0]
    python = sys.executable
    if os.name == "nt" and python.lower().endswith("python.exe"):
        thu = Path(python).with_name("pythonw.exe")
        python = str(thu) if thu.is_file() else python
    lenh = [python, "-m", "ai_office.cli", "tunnel", "run", "--mode", che_do, "--cloudflared-bin", tim_cloudflared(home) or "cloudflared"]
    return lenh, env


def giu_tunnel(
    home: Path | None = None,
    *,
    nhip: float = NHIP_GIAY,
    dung: Callable[[], bool] = lambda: False,
    mo: Callable[..., subprocess.Popen[Any]] = subprocess.Popen,
    ngu: Callable[[float], None] = time.sleep,
) -> int:
    """Vòng chạy mãi của tác vụ `AI-Office-TuXa`: công tắc bật thì giữ tunnel chạy, tắt thì dừng hẳn."""
    h = _home(home)
    con: subprocess.Popen[Any] | None = None
    dau_hieu: str = ""
    lan_mo = 0.0
    try:
        while not dung():
            cfg = doc_cau_hinh(h)
            bat = cfg.get("tunnel_bat") is True
            lenh, env = lenh_giam_sat(h, cfg) if bat else ([], {})
            dau_moi = json.dumps([lenh, sorted((k, v) for k, v in env.items() if k.startswith("CLOUDFLARE_"))])
            if con is not None and (not bat or dau_moi != dau_hieu):
                _giet_cay(con)  # tắt, hoặc đổi kiểu/tên miền/mã: chạy lại theo cấu hình mới
                con = None
            if bat and (con is None or con.poll() is not None) and time.monotonic() - lan_mo >= CHO_KHOI_LAI_GIAY:
                if tim_cloudflared(h):
                    lan_mo = time.monotonic()
                    con = mo(lenh, env=env, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                    dau_hieu = dau_moi
            ngu(nhip)
    finally:
        if con is not None:
            _giet_cay(con)
    return 0


__all__ = [
    "doc_cau_hinh",
    "ghi_cau_hinh",
    "chuan_ten_mien",
    "ghi_ma_tunnel",
    "co_ma_tunnel",
    "da_dat_mat_khau",
    "ghi_mat_khau",
    "kiem_mat_khau",
    "tim_cloudflared",
    "cai_cloudflared",
    "trang_thai",
    "giu_tunnel",
]
