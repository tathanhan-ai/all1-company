"""Giao diện chung của nền tảng quảng cáo. Tiền luôn là int theo đơn vị nhỏ nhất của ISO 4217."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Protocol

LOAI_LOI = ("xac_thuc", "gioi_han", "khong_tim_thay", "tu_choi", "mang")


class LoiNenTang(Exception):
    """Lỗi từ nền tảng. `loai` thuộc LOAI_LOI. Thông báo không bao giờ chứa mã truy cập."""

    def __init__(self, loai: str, thong_bao: str = "") -> None:
        super().__init__(thong_bao or loai)
        self.loai = loai


@dataclass
class TaiKhoan:
    ma: str
    ten: str
    tien_te: str
    trang_thai: str
    lech_gio_utc: float | None = None  # múi giờ tài khoản (số liệu theo ngày của múi này); None = chưa rõ


@dataclass
class DoiTuong:
    ma: str
    tai_khoan: str
    cap: str  # "chien_dich" | "nhom" | "quang_cao"
    cha: str | None
    ten: str
    trang_thai: str
    ngan_sach_ngay: int | None
    gia_thau: int | None
    ngan_sach_tron_doi: int | None = None  # đơn vị nhỏ nhất ISO 4217, như ngân sách ngày


@dataclass
class SoLieu:
    ngay: date
    doi_tuong: str
    chi: int
    hien_thi: int
    bam: int
    ket_qua: int


class NenTang(Protocol):
    def tai_khoan(self) -> list[TaiKhoan]: ...

    def doi_tuong(self, tai_khoan: str) -> list[DoiTuong]: ...

    def mot_doi_tuong(self, ma: str) -> DoiTuong: ...

    def so_lieu(self, tai_khoan: str, tu: date, den: date, loai_ket_qua: str) -> list[SoLieu]: ...

    def dat_trang_thai(self, ma: str, bat: bool) -> None: ...

    def dat_ngan_sach(self, ma: str, so: int, tien_te: str) -> None: ...

    def dat_gia_thau(self, ma: str, so: int, tien_te: str) -> None: ...
