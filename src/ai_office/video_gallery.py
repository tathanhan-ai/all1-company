"""Video đội đã dựng, xem ngay trên web (`ai_office.video_gallery`).

Vai Sản xuất video ghi MP4 vào `thanh-pham/<phiếu>/` (bản cuối `final.mp4`, bản nháp `nhap.mp4`); gói đăng nằm ở
`ban-giao/`, chiến dịch cũ ở `campaigns/`. Web liệt kê các tệp đó và phát thẳng qua `GET /api/v5/video/tep`, chỉ
trong ba thư mục này của chính công ty và chỉ các đuôi video.
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

VIDEO_DIRS = ("thanh-pham", "ban-giao", "campaigns")
VIDEO_TYPES = {".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime", ".m4v": "video/mp4"}
MAX_VIDEOS = 60
_TICKET = re.compile(r"(?<![0-9])\d{6}-\d{2}[a-z]?(?![0-9a-z])")


def list_videos(root: Path, *, limit: int = MAX_VIDEOS) -> list[dict[str, Any]]:
    """Videos under the company's output folders, newest first."""
    root = Path(root)
    found: list[tuple[float, Path]] = []
    for name in VIDEO_DIRS:
        base = root / name
        if not base.is_dir():
            continue
        for path in base.rglob("*"):
            if path.suffix.lower() in VIDEO_TYPES and path.is_file():
                try:
                    found.append((path.stat().st_mtime, path))
                except OSError:
                    continue
    found.sort(key=lambda x: x[0], reverse=True)
    out: list[dict[str, Any]] = []
    for mtime, path in found[: max(1, int(limit))]:
        rel = path.relative_to(root).as_posix()
        ticket = _TICKET.search(rel)
        out.append(
            {
                "duong_dan": rel,
                "ten": path.name,
                "thu_muc": path.parent.relative_to(root).as_posix(),
                "phieu": ticket.group(0) if ticket else "",
                "kich_thuoc": path.stat().st_size,
                "luc": dt.datetime.fromtimestamp(mtime, dt.timezone.utc).isoformat(timespec="seconds"),
                "url": "/api/v5/video/tep?duong=" + quote(rel, safe=""),
            }
        )
    return out


def resolve_video(root: Path, rel: str) -> tuple[Path, str] | None:
    """The file to stream and its media type, or None when `rel` is not a video inside the allowed folders."""
    clean = str(rel or "").replace("\\", "/").strip().lstrip("/")
    if not clean or clean.split("/", 1)[0] not in VIDEO_DIRS:
        return None
    media_type = VIDEO_TYPES.get(Path(clean).suffix.lower())
    if media_type is None:
        return None
    try:
        root_r = Path(root).resolve()
        target = (root_r / clean).resolve()
    except (OSError, ValueError):
        return None
    if root_r not in target.parents or not target.is_file():
        return None
    # Checked again after resolving: "thanh-pham/../dau-vao/x.mp4" starts in an allowed folder but ends elsewhere.
    if target.relative_to(root_r).parts[0] not in VIDEO_DIRS:
        return None
    return target, media_type
