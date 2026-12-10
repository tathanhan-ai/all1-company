"""Khoá "mỗi lúc một video" cho cả máy (`ai_office.khoa_video`).

VPS cấu hình thấp: dựng nhiều video cùng lúc làm CPU lên 100% và hook bảo vệ của các đoạn chat quá giờ
(10/12/2026: một lệnh `node …/video.mjs` của Lemo-Opuscar với mặc định `--workers 3` đã đủ làm nghẹt máy).
Mọi việc dựng nặng xếp hàng qua một khoá tệp chung:

- Tệp khoá `<AI_OFFICE_HOME>/khoa-dung-video.lock` (`workspace_manager.resolve_registry_dir`). Khoá của hệ điều
  hành (Windows `msvcrt.locking`, POSIX `fcntl.flock`): tiến trình chết thì hệ điều hành tự nhả khoá.
- Người giữ ghi vào đầu tệp một dòng JSON: `pid`, `lenh`, `bat_dau`, `ma_phieu` (để người chờ biết đang chờ ai).
  Trên Windows vùng khoá là một byte ở xa (`_VI_TRI_KHOA`), không trùng phần chữ, nên người chờ vẫn đọc được.
- Vào lại: trong cùng luồng thì đếm lồng nhau; tiến trình con của người giữ nhận biến
  `AI_OFFICE_DANG_GIU_KHOA_VIDEO=1` (`moi_truong_con`) nên `ai-office video lan-luot -- ai-office video ban-dang`
  không tự khoá chết. Biến chỉ đặt vào môi trường của tiến trình con, không vào `os.environ` của tiến trình đang
  giữ: máy chủ MCP nhiều luồng không vì thế mà cho luồng khác bỏ qua hàng.
- `chay_lan_luot`: lõi của `ai-office video lan-luot -- <lệnh>`, giữ khoá, chạy lệnh con (stdout, stderr, mã thoát
  giữ nguyên), nhả khoá; thêm `--workers <so_luong_render>` cho `node …/video.mjs` của Lemo-Opuscar khi thiếu.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import threading
import time
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path
from typing import IO, Any

from .text_vn import nfc
from .workspace_manager import resolve_registry_dir

BIEN_DANG_GIU = "AI_OFFICE_DANG_GIU_KHOA_VIDEO"
BIEN_MA_PHIEU = "AI_OFFICE_MA_PHIEU"
BIEN_SO_LUONG_RENDER = "AI_OFFICE_RENDER_WORKERS"
TEN_TEP_KHOA = "khoa-dung-video.lock"
TEN_TEP_CAU_HINH_MAY = "cau-hinh-may.json"
SO_LUONG_RENDER_MAC_DINH = 1
SO_LUONG_RENDER_TOI_DA = 16
MA_THOAT_HET_GIO_CHO = 75  # EX_TEMPFAIL: chờ lượt quá trần, lệnh con chưa chạy

_VI_TRI_KHOA = 1 << 30  # byte khoá trên Windows, ngoài phần chữ ở đầu tệp
_NHIP_THU_S = 0.2
_TOI_DA_CHU_LENH = 300

_trong_luong = threading.local()


class HetGioChoLuot(TimeoutError):
    """Chờ lượt dựng video quá `cho_toi_da_s` giây."""


def duong_khoa() -> Path:
    return resolve_registry_dir() / TEN_TEP_KHOA


def _sau_long() -> int:
    return int(getattr(_trong_luong, "sau", 0))


def dang_giu_san() -> bool:
    """Đúng khi luồng này đang giữ khoá, hoặc tiến trình là con của người giữ (biến môi trường)."""
    return _sau_long() > 0 or os.environ.get(BIEN_DANG_GIU, "").strip() not in ("", "0")


def moi_truong_con(env: dict[str, str] | None = None) -> dict[str, str]:
    """Môi trường cho tiến trình con của người đang giữ khoá: con gọi `giu_luot` thì không chờ."""
    ra = dict(os.environ if env is None else env)
    ra[BIEN_DANG_GIU] = "1"
    return ra


def doc_nguoi_giu() -> dict[str, Any] | None:
    """Đọc dòng thông tin người đang giữ khoá; None khi chưa ai ghi hoặc tệp hỏng."""
    try:
        raw = duong_khoa().read_bytes()[:4096].decode("utf-8", errors="replace").strip()
    except OSError:
        return None
    if not raw:
        return None
    try:
        data = json.loads(raw.splitlines()[0])
    except (ValueError, IndexError):
        return None
    return data if isinstance(data, dict) else None


def _khoa_khong_cho(f: IO[bytes]) -> bool:
    try:
        if os.name == "nt":
            import msvcrt

            f.seek(_VI_TRI_KHOA)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        return False
    return True


def _mo_khoa(f: IO[bytes]) -> None:
    try:
        f.seek(0)
        f.truncate()
    except OSError:
        pass
    try:
        if os.name == "nt":
            import msvcrt

            f.seek(_VI_TRI_KHOA)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl

            fcntl.flock(f.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass  # đóng tệp ngay sau đây cũng nhả khoá


def _ghi_thong_tin(f: IO[bytes], mo_ta: str, ma_phieu: str | None) -> None:
    info = {
        "pid": os.getpid(),
        "lenh": nfc(mo_ta)[:_TOI_DA_CHU_LENH],
        "bat_dau": datetime.now().astimezone().isoformat(timespec="seconds"),
        "ma_phieu": ma_phieu or None,
    }
    try:
        f.seek(0)
        f.truncate()
        f.write((json.dumps(info, ensure_ascii=False) + "\n").encode("utf-8"))
        f.flush()
    except OSError:
        pass  # thông tin chỉ để người chờ đọc; khoá vẫn giữ


def _gio_bat_dau(info: dict[str, Any] | None) -> str:
    raw = str((info or {}).get("bat_dau") or "")
    try:
        return datetime.fromisoformat(raw).strftime("%H:%M")
    except ValueError:
        return "không rõ giờ"


def _mo_ta_nguoi_giu(info: dict[str, Any] | None) -> str:
    lenh = str((info or {}).get("lenh") or "").strip() or "một lệnh dựng khác"
    phieu = str((info or {}).get("ma_phieu") or "").strip()
    return f"{lenh} [phiếu {phieu}]" if phieu else lenh


@contextmanager
def giu_luot(
    mo_ta: str,
    cho_toi_da_s: float = 7200,
    nhip_bao_s: float = 60,
    *,
    ma_phieu: str | None = None,
    luong_bao: IO[str] | None = None,
) -> Iterator[dict[str, Any]]:
    """Chờ tới lượt dựng video của cả máy, giữ khoá trong khối `with`, rồi nhả.

    Mỗi `nhip_bao_s` giây chờ in một dòng tiếng Việt ra stderr. Chờ quá `cho_toi_da_s` thì `HetGioChoLuot`.
    Trả dict: `da_giu_san` (vào lại, không khoá thêm) và `cho_s` (số giây đã chờ).
    """
    if dang_giu_san():
        _trong_luong.sau = _sau_long() + 1
        try:
            yield {"da_giu_san": True, "cho_s": 0.0}
        finally:
            _trong_luong.sau = _sau_long() - 1
        return

    phieu = (ma_phieu or os.environ.get(BIEN_MA_PHIEU, "")).strip() or None
    path = duong_khoa()
    path.parent.mkdir(parents=True, exist_ok=True)
    f = open(path, "a+b", buffering=0)  # noqa: SIM115 - giữ mở suốt thời gian giữ khoá
    try:
        dau = time.monotonic()
        lan_bao_sau = dau
        while not _khoa_khong_cho(f):
            bay_gio = time.monotonic()
            if bay_gio - dau >= cho_toi_da_s:
                nguoi = doc_nguoi_giu()
                raise HetGioChoLuot(
                    f"Hết thời gian chờ lượt dựng video sau {int(cho_toi_da_s)} giây: "
                    f"{_mo_ta_nguoi_giu(nguoi)} (bắt đầu {_gio_bat_dau(nguoi)}) vẫn đang chạy. "
                    "Lệnh này chưa chạy; thử lại khi video kia dựng xong."
                )
            if bay_gio >= lan_bao_sau:
                nguoi = doc_nguoi_giu()
                print(
                    f"Đang chờ lượt dựng video: {_mo_ta_nguoi_giu(nguoi)} (bắt đầu {_gio_bat_dau(nguoi)})…",
                    file=luong_bao or sys.stderr,
                    flush=True,
                )
                lan_bao_sau = bay_gio + max(float(nhip_bao_s), _NHIP_THU_S)
            time.sleep(_NHIP_THU_S)
        cho_s = time.monotonic() - dau
        _ghi_thong_tin(f, mo_ta, phieu)
        _trong_luong.sau = 1
        try:
            yield {"da_giu_san": False, "cho_s": cho_s}
        finally:
            _trong_luong.sau = 0
            _mo_khoa(f)
    finally:
        f.close()


# ---------------------------------------------------------------------------
# Số luồng render
# ---------------------------------------------------------------------------


def _so_hop_le(raw: object) -> int | None:
    if isinstance(raw, bool):
        return None
    try:
        so = int(str(raw).strip())
    except (TypeError, ValueError):
        return None
    return so if 1 <= so <= SO_LUONG_RENDER_TOI_DA else None


def so_luong_render() -> int:
    """Số luồng render cho công cụ dựng bên ngoài. Mặc định 1 (VPS cấu hình thấp).

    Thứ tự: biến `AI_OFFICE_RENDER_WORKERS`, rồi khoá `so_luong_render` trong `<AI_OFFICE_HOME>/cau-hinh-may.json`
    (người cài đặt tự đặt khi máy mạnh hơn), rồi 1. Giá trị ngoài 1..16 bị bỏ qua.
    """
    tu_bien = _so_hop_le(os.environ.get(BIEN_SO_LUONG_RENDER, ""))
    if tu_bien is not None:
        return tu_bien
    try:
        cfg = json.loads((resolve_registry_dir() / TEN_TEP_CAU_HINH_MAY).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        cfg = None
    if isinstance(cfg, dict):
        tu_tep = _so_hop_le(cfg.get("so_luong_render"))
        if tu_tep is not None:
            return tu_tep
    return SO_LUONG_RENDER_MAC_DINH


def _ten_tep(raw: str) -> str:
    return raw.replace("\\", "/").rsplit("/", 1)[-1].lower()


def la_lenh_lemo_video(cmd: list[str]) -> bool:
    """`node [tuỳ chọn node] …/video.mjs …`: lệnh dựng phim của Lemo-Opuscar (`core/render/video.mjs`).

    Chỉ nhận đúng tên tệp `video.mjs` chạy bằng `node`: đó là lệnh render của Lemo-Opuscar, mặc định `--workers 3`
    (3 trình duyệt + 3 ffmpeg). Các lệnh khác của họ (`still.mjs`, `events.mjs`…) và mọi công cụ khác không đổi.
    """
    if not cmd or _ten_tep(cmd[0]) not in ("node", "node.exe"):
        return False
    script = next((a for a in cmd[1:] if not a.startswith("-")), None)
    return script is not None and _ten_tep(script) == "video.mjs"


def them_workers(cmd: list[str], so: int | None = None) -> list[str]:
    """Thêm `--workers <so_luong_render>` vào lệnh Lemo-Opuscar `video.mjs` khi lệnh chưa có `--workers`."""
    if not la_lenh_lemo_video(cmd):
        return list(cmd)
    if any(a == "--workers" or a.startswith("--workers=") for a in cmd):
        return list(cmd)
    return [*cmd, "--workers", str(so if so is not None else so_luong_render())]


def chay_lan_luot(
    cmd: list[str],
    *,
    cho_toi_da_s: float = 7200,
    nhip_bao_s: float = 60,
    ma_phieu: str | None = None,
) -> int:
    """Giữ lượt dựng video, chạy `cmd` (stdout, stderr nối thẳng), nhả lượt. Trả mã thoát của lệnh con."""
    lenh = them_workers([str(a) for a in cmd])
    with giu_luot(" ".join(lenh), cho_toi_da_s=cho_toi_da_s, nhip_bao_s=nhip_bao_s, ma_phieu=ma_phieu):
        # Windows: CreateProcess không tự tìm `.cmd`/`.exe` theo PATHEXT (ví dụ `ai-office`, `npx`).
        chay = list(lenh)
        tim = shutil.which(chay[0])
        if tim:
            chay[0] = tim
        try:
            proc = subprocess.run(chay, env=moi_truong_con(), check=False)
        except FileNotFoundError:
            print(f"Không tìm thấy lệnh: {lenh[0]}", file=sys.stderr, flush=True)
            return 127
    code = int(proc.returncode)
    return code if code >= 0 else 128 - code
