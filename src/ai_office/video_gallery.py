"""Video sắp đăng, xem ngay trên web (`ai_office.video_gallery`).

Chủ chốt 14/12/2026: trang Video chỉ hiện video của bài sắp đăng (chờ duyệt, chờ hẹn giờ, đã hẹn). Cảnh gốc, bản nháp, bản
sao và video đã đăng không hiện (đợt dọn đêm `don_dep` xoá). Trước đó trang liệt kê mọi tệp video và bắt trình duyệt mở cả
47 video một lúc, nên lag: nay mỗi thẻ là một ảnh bìa nhẹ (`GET /api/v5/video/bia`), bấm phát mới tải đúng video đó.

Ảnh bìa do ffmpeg cắt một khung, cất ở `.memory/anh-bia/<sha256 của video>.jpg` nên mỗi video chỉ làm một lần, và bài đã
dọn video vẫn còn ảnh. Không có ffmpeg thì web hiện biểu tượng thay ảnh.
"""

from __future__ import annotations

import os
import re
import shutil
import sqlite3
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import quote

from .thay_tep import thay_tep

VIDEO_DIRS = ("thanh-pham", "ban-giao", "campaigns")
VIDEO_TYPES = {".mp4": "video/mp4", ".webm": "video/webm", ".mov": "video/quicktime", ".m4v": "video/mp4"}
THU_MUC_BIA = ".memory/anh-bia"
RONG_BIA = 360
GIU_BIA_NGAY = 30
_SHA_RE = re.compile(r"[0-9a-f]{64}")
_khoa_bia = threading.Lock()  # mỗi lúc một ffmpeg: mở trang không được làm máy bận thêm


def la_video(rel: str) -> bool:
    return Path(str(rel)).suffix.lower() in VIDEO_TYPES


def url_video(rel: str) -> str:
    return "/api/v5/video/tep?duong=" + quote(rel, safe="")


def url_bia(rel: str) -> str:
    return "/api/v5/video/bia?duong=" + quote(rel, safe="")


def video_sap_dang(conn: sqlite3.Connection, root: Path, now: datetime) -> list[dict[str, Any]]:
    """Video của các bài chưa tới giờ đăng, bài lên trước đứng trước."""
    from . import so_duyet
    from .bai_tuan import _gio_vn, _resolve_inside, content_hash_hien_thi, gio_bang_chu

    root = Path(root)
    ra: list[dict[str, Any]] = []
    for b in sorted(so_duyet.bai_dang_hien(root, now), key=lambda x: _gio_vn(x.gio_dang)):
        video = [rel for rel in b.tep if la_video(rel)]
        if not video or _gio_vn(b.gio_dang) <= now:
            continue
        dang = so_duyet.trang_thai_dang(conn, b.ma_bai)
        duyet = so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash_hien_thi(root, b))
        if dang == "da_len" or (duyet == "bo" and dang not in so_duyet.TRANG_THAI_DANG_HEN):
            continue
        if dang in so_duyet.TRANG_THAI_DANG_HEN:
            trang_thai = "dang_go" if duyet == "bo" else "da_hen"
        else:
            trang_thai = {"cho": "cho_duyet", "sua": "dang_sua"}.get(duyet, "cho_hen")
        for rel in video:
            full = _resolve_inside(root, rel)
            if full is None or not full.is_file():
                continue
            ra.append(
                {
                    "ma_bai": b.ma_bai,
                    "phieu": b.ma_phieu,
                    "gio_dang": _gio_vn(b.gio_dang).isoformat(),
                    "gio_chu": gio_bang_chu(b.gio_dang),
                    "tieu_de": next((d.strip() for d in b.chu_thich.splitlines() if d.strip()), ""),
                    "trang_thai": trang_thai,
                    "duong_dan": rel,
                    "kich_thuoc": full.stat().st_size,
                    "url": url_video(rel),
                    "bia": url_bia(rel),
                }
            )
    return ra


def video_chua_xep(conn: sqlite3.Connection, root: Path, now: datetime) -> list[dict[str, Any]]:
    """Video đã duyệt mà chưa nằm trong bài nào: giữ tới khi đăng hay chủ bấm Bỏ. Mới trước."""
    from .bai_tuan import _sha_tep_nho
    from .don_dep import _bai_moi_tuan, _resolve_inside, sha_da_don
    from .video_da_duyet import da_bo, video_da_duyet

    root = Path(root).resolve()
    tep = [f for f in sorted((root / "thanh-pham").rglob("*"), key=lambda p: (len(p.parts), str(p))) if la_video(f.name) and f.is_file()]
    duyet = video_da_duyet(root, conn, tep)
    if not duyet:
        return []
    cua_bai: set[str | None] = set()
    for b in _bai_moi_tuan(root):
        for rel in b.tep:
            if la_video(rel) and (full := _resolve_inside(root, rel)) is not None:
                cua_bai.add(_sha_tep_nho(full) if full.is_file() else sha_da_don(full))
    bo = da_bo(conn)
    ra: list[dict[str, Any]] = []
    da_co: set[str] = set()
    for f in tep:
        if f not in duyet or (sha := _sha_tep_nho(f)) is None or sha in cua_bai or sha in da_co:
            continue
        da_co.add(sha)
        rel, st = f.relative_to(root).as_posix(), f.stat()
        ra.append(
            {
                "ma_bai": "",
                "phieu": duyet[f].phieu,
                "gio_dang": "",
                "gio_chu": "",
                "luc": datetime.fromtimestamp(st.st_mtime, tz=now.tzinfo).isoformat(timespec="seconds"),
                "tieu_de": duyet[f].tieu_de,
                "trang_thai": "se_xoa" if sha in bo else "chua_xep",
                "duong_dan": rel,
                "kich_thuoc": st.st_size,
                "url": url_video(rel),
                "bia": url_bia(rel),
            }
        )
    return sorted(ra, key=lambda v: v["luc"], reverse=True)


def resolve_video(root: Path, rel: str) -> tuple[Path, str] | None:
    """The file to stream and its media type, or None when `rel` is not a video inside the allowed folders."""
    target = _trong_cho_phep(root, rel)
    return (target, VIDEO_TYPES[target.suffix.lower()]) if target is not None and target.is_file() else None


def _trong_cho_phep(root: Path, rel: str) -> Path | None:
    clean = str(rel or "").replace("\\", "/").strip().lstrip("/")
    if not clean or clean.split("/", 1)[0] not in VIDEO_DIRS or not la_video(clean):
        return None
    try:
        root_r = Path(root).resolve()
        target = (root_r / clean).resolve()
    except (OSError, ValueError):
        return None
    if root_r not in target.parents:
        return None
    # Checked again after resolving: "thanh-pham/../dau-vao/x.mp4" starts in an allowed folder but ends elsewhere.
    return target if target.relative_to(root_r).parts[0] in VIDEO_DIRS else None


def _ffmpeg() -> str | None:
    """ffmpeg của bản cài (`<AI_OFFICE_HOME>/tools`), không thì của máy."""
    home = Path(os.environ.get("AI_OFFICE_HOME") or Path.home() / ".ai-office")
    for ten in ("ffmpeg.exe", "ffmpeg"):
        p = home / "tools" / "ffmpeg" / "bin" / ten
        if p.is_file():
            return str(p)
    return shutil.which("ffmpeg")


def anh_bia(root: Path, rel: str) -> Path | None:
    """Ảnh bìa của một video (tạo lần đầu nếu chưa có); None khi không có video hay không tạo được."""
    from .bai_tuan import _sha_tep_nho, sha_da_don

    video = _trong_cho_phep(root, rel)
    if video is None:
        return None
    con = video.is_file()
    sha = _sha_tep_nho(video) if con else sha_da_don(video)
    if sha is None or not _SHA_RE.fullmatch(sha):
        return None
    anh = Path(root).resolve() / THU_MUC_BIA / f"{sha}.jpg"
    if anh.is_file():
        return anh
    cong_cu = _ffmpeg() if con else None
    if cong_cu is None:
        return None
    with _khoa_bia:
        if anh.is_file():
            return anh
        anh.parent.mkdir(parents=True, exist_ok=True)
        tam = anh.with_suffix(".tam.jpg")
        for giay in ("1", "0"):  # video ngắn hơn một giây thì lấy khung đầu
            try:
                subprocess.run(
                    [cong_cu, "-v", "error", "-y", "-ss", giay, "-i", str(video), "-frames:v", "1", "-an",
                     "-vf", f"scale={RONG_BIA}:-2", "-q:v", "5", str(tam)],
                    stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30, check=True,
                    creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
                )
            except (OSError, subprocess.SubprocessError):
                continue
            if tam.is_file() and tam.stat().st_size > 0:
                thay_tep(tam, anh)
                return anh
        tam.unlink(missing_ok=True)
    return None


def don_anh_bia(root: Path, *, thu: bool = False) -> int:
    """Bỏ ảnh bìa tạo đã quá `GIU_BIA_NGAY` ngày (còn cần thì web tự tạo lại). Trả số ảnh."""
    n = 0
    for p in (Path(root) / THU_MUC_BIA).glob("*.jpg"):
        try:
            if time.time() - p.stat().st_mtime > GIU_BIA_NGAY * 86400:
                n += 1
                if not thu:
                    p.unlink()
        except OSError:
            continue
    return n
