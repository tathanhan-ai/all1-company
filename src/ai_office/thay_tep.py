"""Thay tệp cũ bằng tệp vừa ghi xong, chịu được lúc tiến trình khác đang mở đọc tệp cũ.

Windows từ chối (WinError 5 hoặc 32) khi tệp đích đang được mở, dù chỉ để đọc. Sổ máy, trạng thái trực ban... được nhiều
tiến trình đọc liên tục, nên việc này xảy ra thật: 22/12/2026 tạo công ty thứ hai trên web hỏng ở đúng bước ghi sổ máy.
"""

from __future__ import annotations

import os
import time
from collections.abc import Callable
from pathlib import Path
from typing import TypeVar

T = TypeVar("T")
CHO_TOI_DA_GIAY = 3.0
NGHI_GIAY = 0.03


def kien_tri(viec: Callable[[], T]) -> T:
    """Làm `viec`; tệp đang bị giữ thì thử lại, quá `CHO_TOI_DA_GIAY` mới báo lỗi."""
    han = time.monotonic() + CHO_TOI_DA_GIAY
    while True:
        try:
            return viec()
        except PermissionError:
            if os.name != "nt" or time.monotonic() >= han:
                raise
            time.sleep(NGHI_GIAY)


def thay_tep(tam: Path | str, dich: Path | str) -> None:
    kien_tri(lambda: os.replace(tam, dich))
