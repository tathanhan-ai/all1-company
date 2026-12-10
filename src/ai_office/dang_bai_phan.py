"""Chia tệp gốc lớn hơn 9,5 MB thành các phần để vai Đăng bài gắn từng phần vào Business Suite rồi ghép lại trong trang.

Công cụ `file_upload` của Claude in Chrome nhận tối đa khoảng 10 MB mỗi lần gọi. Chủ dự án bỏ trần 9,5 MB ngày
10/12/2026 (đăng bản gốc, không nén), nên Python chia tệp gốc thành các phần `KICH_THUOC_PHAN` byte:

    .memory/dang-bai/phan/<sha256 tệp gốc>/phan-<NN>-tren-<MM>.bin

`.memory/` AI không ghi được (chỉ Python ghi), còn `file_upload` đọc được. Hook Chrome chỉ cho gắn một phần khi nội dung
phần đúng bằng lát cắt tương ứng của tệp gốc trong lượt đã duyệt (`phan_khop_goc`).
"""

from __future__ import annotations

import hashlib
import os
import re
import shutil
import time
import uuid
from pathlib import Path

from .bai_tuan import KICH_THUOC_PHAN, TEP_GAN_THANG

PHAN_REL = ".memory/dang-bai/phan"
TUOI_DON_GIAY = 2 * 24 * 3600  # thư mục phần không thuộc lượt đang mở và cũ hơn 2 ngày thì xoá
SO_PHAN_TOI_DA = 99  # tên phần có hai chữ số
_KHOI = 1024 * 1024
_SHA256 = re.compile(r"[0-9a-f]{64}")
_TEN_TAM = re.compile(r"[0-9a-f]{64}\.[0-9a-f]+\.tmp")


def thu_muc_goc(root: Path) -> Path:
    return Path(root) / PHAN_REL


def so_phan(co: int) -> int:
    """MM: số phần của tệp `co` byte (làm tròn lên)."""
    return max(1, -(-int(co) // KICH_THUOC_PHAN))


def ten_phan(nn: int, mm: int) -> str:
    return f"phan-{nn:02d}-tren-{mm:02d}.bin"


def co_phan(co: int, nn: int, mm: int) -> int:
    """Cỡ đúng của phần NN trong MM phần của tệp `co` byte."""
    return KICH_THUOC_PHAN if nn < mm else int(co) - (mm - 1) * KICH_THUOC_PHAN


def _du_phan(thu_muc: Path, ten: list[str], can: list[int]) -> bool:
    try:
        if not thu_muc.is_dir() or sorted(os.listdir(thu_muc)) != sorted(ten):
            return False
        return all((thu_muc / t).is_file() and (thu_muc / t).stat().st_size == c for t, c in zip(ten, can))
    except OSError:
        return False


def _chia_vao_thu_muc_tam(goc: Path, tam: Path, sha256: str, ten: list[str], can: list[int]) -> None:
    """Ghi các phần vào `tam`, đồng thời băm lại tệp gốc; gốc đổi giữa chừng (cỡ hay mã băm) thì ValueError."""
    h = hashlib.sha256()
    with goc.open("rb") as f:
        for t, c in zip(ten, can):
            with (tam / t).open("wb") as ra:
                con = c
                while con:
                    khoi = f.read(min(_KHOI, con))
                    if not khoi:
                        raise ValueError("Tệp gốc ngắn đi trong lúc chia (đang bị ghi?), không chia.")
                    h.update(khoi)
                    ra.write(khoi)
                    con -= len(khoi)
        if f.read(1):
            raise ValueError("Tệp gốc dài ra trong lúc chia (đang bị ghi?), không chia.")
    if h.hexdigest() != sha256:
        raise ValueError("Tệp gốc đã khác mã băm ghi trong lượt nên không chia.")


def chia_phan(root: Path, goc: Path, sha256: str) -> list[Path]:
    """Các phần (đường dẫn tuyệt đối, theo thứ tự) của tệp gốc lớn hơn 9,5 MB; tệp nhỏ thì [].

    Đã có đủ phần đúng tên, đúng cỡ thì dùng lại. Chưa có (hay thiếu, thừa, sai cỡ) thì chia vào thư mục tạm rồi đổi tên
    một lần, nên không bao giờ để lại bộ phần dở dang. Tệp gốc phải đúng `sha256`, nếu không thì ValueError.
    """
    sha256 = str(sha256 or "")
    if not _SHA256.fullmatch(sha256):
        raise ValueError("Mã băm tệp gốc không hợp lệ.")
    goc = Path(goc)
    co = goc.stat().st_size
    if co <= TEP_GAN_THANG:
        return []
    mm = so_phan(co)
    if mm > SO_PHAN_TOI_DA:
        raise ValueError(f"Tệp gốc cần {mm} phần, quá {SO_PHAN_TOI_DA} phần nên không chia.")
    ten = [ten_phan(nn, mm) for nn in range(1, mm + 1)]
    can = [co_phan(co, nn, mm) for nn in range(1, mm + 1)]
    thu_muc = thu_muc_goc(root) / sha256
    ket_qua = [(thu_muc / t).resolve() for t in ten]
    if _du_phan(thu_muc, ten, can):
        return ket_qua
    thu_muc.parent.mkdir(parents=True, exist_ok=True)
    tam = thu_muc.parent / f"{sha256}.{uuid.uuid4().hex}.tmp"
    tam.mkdir()
    try:
        _chia_vao_thu_muc_tam(goc, tam, sha256, ten, can)
        if thu_muc.exists():
            shutil.rmtree(thu_muc)
        try:
            os.rename(tam, thu_muc)
        except OSError:
            if not _du_phan(thu_muc, ten, can):  # tiến trình khác vừa chia xong thì dùng bộ của nó
                raise
    finally:
        shutil.rmtree(tam, ignore_errors=True)
    return [(thu_muc / t).resolve() for t in ten]


def don_phan(root: Path, giu: set[str], *, bay_gio: float | None = None, tuoi_giay: int = TUOI_DON_GIAY) -> list[str]:
    """Xoá thư mục phần (và thư mục tạm) không thuộc `giu` (mã băm tệp của lượt đang mở) và cũ hơn `tuoi_giay`.

    Chỉ đụng tới thư mục tên đúng mẫu do `chia_phan` tạo; trả tên các thư mục đã xoá.
    """
    goc = thu_muc_goc(root)
    if not goc.is_dir():
        return []
    luc = time.time() if bay_gio is None else bay_gio
    da_xoa: list[str] = []
    for muc in goc.iterdir():
        ten = muc.name
        if not (_SHA256.fullmatch(ten) and ten not in giu) and not _TEN_TAM.fullmatch(ten):
            continue
        try:
            if muc.is_symlink() or not muc.is_dir() or luc - muc.stat().st_mtime <= tuoi_giay:
                continue
            shutil.rmtree(muc)
            da_xoa.append(ten)
        except OSError:
            continue
    return da_xoa


def sha_tep(p: Path) -> str | None:
    h = hashlib.sha256()
    try:
        with Path(p).open("rb") as f:
            for khoi in iter(lambda: f.read(_KHOI), b""):
                h.update(khoi)
    except OSError:
        return None
    return h.hexdigest()


def phan_khop_goc(goc: Path, phan: Path, sha256: str, nn: int, mm: int) -> str | None:
    """Lý do (tiếng Việt) khi phần NN/MM không đúng là lát cắt của tệp gốc, hoặc None khi đúng.

    Đúng nghĩa là: MM bằng số phần của tệp gốc; 1 ≤ NN ≤ MM; cỡ phần đúng bằng cỡ lát cắt; tệp gốc còn đúng `sha256`;
    từng byte của phần bằng gốc[(NN-1)*KICH_THUOC_PHAN : ...]. Đọc từng khối, không nạp cả tệp vào bộ nhớ.
    """
    try:
        if not Path(goc).is_file():
            return "Tệp gốc của phần này không còn trên đĩa."
        co_goc = Path(goc).stat().st_size
        if mm != so_phan(co_goc):
            return f"Tổng số phần MM={mm:02d} không khớp cỡ tệp gốc (cần {so_phan(co_goc):02d} phần)."
        if not 1 <= nn <= mm:
            return f"Số thứ tự phần NN={nn:02d} phải từ 01 đến MM={mm:02d}."
        if Path(phan).stat().st_size != co_phan(co_goc, nn, mm):
            return "Cỡ phần không bằng cỡ lát cắt tương ứng của tệp gốc."
        if sha_tep(goc) != sha256:
            return "Tệp gốc đã khác mã băm ghi trong lượt."
        with Path(goc).open("rb") as g, Path(phan).open("rb") as p:
            g.seek((nn - 1) * KICH_THUOC_PHAN)
            while True:
                a = p.read(_KHOI)
                if not a:
                    break
                if g.read(len(a)) != a:
                    return "Nội dung phần khác lát cắt tương ứng của tệp gốc."
    except OSError:
        return "Không đọc được tệp gốc hay phần để so."
    return None
