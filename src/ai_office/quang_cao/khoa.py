"""Kho chìa khoá (DPAPI) và khoá ký của chủ cho phòng quảng cáo.

Token nền tảng quảng cáo chỉ nằm trong tệp mã hoá bằng DPAPI, không bao giờ vào SQLite, log
hay thông báo lỗi. Khoá ký dùng để chứng minh một đề nghị duyệt đến từ cổng của chủ.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import secrets
import tempfile
from pathlib import Path

from ai_office.workspace_manager import resolve_registry_dir

from ..thay_tep import thay_tep

TEN_HEADER_KY = "X-VanPhong-Ky"
CUA_SO_GIAY = 120
_ENTROPY = b"VanPhongAI-quang-cao"
_CRYPTPROTECT_UI_FORBIDDEN = 0x1


def _thu_muc_bi_mat() -> Path:
    p = resolve_registry_dir() / "secrets"
    p.mkdir(parents=True, exist_ok=True)
    return p


def thu_muc() -> Path:
    p = _thu_muc_bi_mat() / "quang-cao"
    p.mkdir(parents=True, exist_ok=True)
    return p


def _ghi_nguyen_tu(dich: Path, data: bytes) -> None:
    fd, tmp = tempfile.mkstemp(dir=str(dich.parent), prefix=dich.name + ".", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        thay_tep(tmp, dich)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# --- DPAPI -----------------------------------------------------------------

def _dpapi(ma_hoa: bool, data: bytes) -> bytes:
    import ctypes
    from ctypes import wintypes

    windll = getattr(ctypes, "windll", None)
    if windll is None:
        raise RuntimeError("DPAPI chỉ có trên Windows")

    class _Blob(ctypes.Structure):
        _fields_ = [("cbData", wintypes.DWORD), ("pbData", ctypes.POINTER(ctypes.c_char))]

    def _blob(b: bytes):
        buf = ctypes.create_string_buffer(b, len(b))
        return _Blob(len(b), ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))), buf

    crypt32 = windll.crypt32
    kernel32 = windll.kernel32
    kernel32.LocalFree.argtypes = [ctypes.c_void_p]
    kernel32.LocalFree.restype = ctypes.c_void_p
    ham = crypt32.CryptProtectData if ma_hoa else crypt32.CryptUnprotectData
    ham.restype = wintypes.BOOL
    ham.argtypes = [
        ctypes.POINTER(_Blob), ctypes.c_void_p, ctypes.POINTER(_Blob), ctypes.c_void_p,
        ctypes.c_void_p, wintypes.DWORD, ctypes.POINTER(_Blob),
    ]

    vao, _giu1 = _blob(data)
    entropy, _giu2 = _blob(_ENTROPY)
    ra = _Blob()
    if not ham(ctypes.byref(vao), None, ctypes.byref(entropy), None, None,
               _CRYPTPROTECT_UI_FORBIDDEN, ctypes.byref(ra)):
        raise RuntimeError("Không mã hoá được chìa khoá" if ma_hoa else "Không giải mã được chìa khoá")
    try:
        return ctypes.string_at(ra.pbData, ra.cbData)
    finally:
        kernel32.LocalFree(ra.pbData)


def _kiem_ten_tep(ten_tep: str) -> str:
    if (
        not isinstance(ten_tep, str)
        or not ten_tep
        or ".." in ten_tep
        or "/" in ten_tep
        or "\\" in ten_tep
        or os.sep in ten_tep
        or (os.altsep and os.altsep in ten_tep)
        or ":" in ten_tep
    ):
        raise ValueError("Tên tệp chìa khoá không hợp lệ")
    return ten_tep


def luu_token(slug: str, ket_noi_id: int, token: str) -> str:
    ten = _kiem_ten_tep(f"{slug}-{int(ket_noi_id)}.bin")
    _ghi_nguyen_tu(thu_muc() / ten, _dpapi(True, token.encode("utf-8")))
    return ten


def doc_token(ten_tep: str) -> str:
    duong_dan = thu_muc() / _kiem_ten_tep(ten_tep)
    raw = duong_dan.read_bytes()
    try:
        return _dpapi(False, raw).decode("utf-8")
    except RuntimeError:
        raise RuntimeError("Không giải mã được chìa khoá đã lưu") from None


def xoa_token(ten_tep: str) -> None:
    duong_dan = thu_muc() / _kiem_ten_tep(ten_tep)
    try:
        duong_dan.unlink()
    except FileNotFoundError:
        pass


# --- Khoá ký của chủ -------------------------------------------------------

_DO_DAI_KHOA_KY = 32


def khoa_ky() -> bytes:
    """Khoá ký của chủ (tạo một lần). Tệp có mà ngắn hơn 32 byte là hỏng: báo lỗi, không dùng, không tự ghi đè."""
    duong_dan = _thu_muc_bi_mat() / "ky-chu.key"
    if not duong_dan.exists():
        _ghi_nguyen_tu(duong_dan, secrets.token_bytes(_DO_DAI_KHOA_KY))
    khoa = duong_dan.read_bytes()
    if len(khoa) < _DO_DAI_KHOA_KY:
        raise RuntimeError("Khoá ký hỏng")
    return khoa


def _hex_ky(method: str, path: str, body: bytes, ts: int) -> str:
    thong_diep = f"{method}\n{path}\n{ts}\n{hashlib.sha256(body).hexdigest()}"
    return hmac.new(khoa_ky(), thong_diep.encode("utf-8"), hashlib.sha256).hexdigest()


def ky(method: str, path: str, body: bytes, ts: int) -> str:
    return f"{ts}.{_hex_ky(method, path, body, ts)}"


def kiem_ky(header: str, method: str, path: str, body: bytes, now_ts: int) -> bool:
    try:
        ts_xau, hex_ky = header.split(".")
        ts = int(ts_xau)
    except (AttributeError, ValueError):
        return False
    if not hex_ky or abs(now_ts - ts) > CUA_SO_GIAY:
        return False
    return hmac.compare_digest(hex_ky.encode("utf-8"), _hex_ky(method, path, body, ts).encode("ascii"))
