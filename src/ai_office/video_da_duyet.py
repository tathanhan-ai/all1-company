"""Video đã duyệt mà chưa đăng (`ai_office.video_da_duyet`): giữ tới khi lên Fanpage hay chủ bấm Bỏ (chủ chốt 14/12/2026).

Trước đó đợt dọn đêm coi mọi video của phiếu đã đóng là "video thử" và xoá: all1 mất reel "Báo giá lúc nửa đêm" chủ đã duyệt.

Nhận theo sổ, không đoán theo tên: phiếu `done` và kết quả nộp của nó (`office_tasks.draft_output`) nêu tên tệp. Phiếu `done` mà
không tệp nào trong thư mục của nó được nêu tên (kết quả ghi thiếu, hay tệp dựng lại sau khi nộp) thì giữ video mới nhất không
phải bản nháp: thà giữ thừa, chủ thấy trên trang Video và bấm Bỏ. Cảnh thử, bản ghép thử (`la_ban_nhap`) không tính.
"""
from __future__ import annotations

import re
import sqlite3
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

from .text_vn import nfc

DUOI_VIDEO = frozenset({".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"})
MA_GOC = re.compile(r"^\d{6}-\d{2}")
_TEN_TEP = re.compile(r"[^\s`'\"()\[\]<>|*,;]+\.(?:mp4|mov|webm|mkv|m4v|avi)\b", re.IGNORECASE)
_BAN_NHAP = re.compile(r"(?:^|[-_ ])(?:c\d+|\d*canh\d*|ghep|thu|nhap|tho|draft)(?=$|[-_ ])", re.IGNORECASE)


@dataclass(frozen=True)
class VideoDuyet:
    phieu: str
    tieu_de: str


def la_ban_nhap(ten: str) -> bool:
    """Cảnh lẻ, bản thử, bản ghép thử, bản thô theo tên tệp."""
    return bool(_BAN_NHAP.search(nfc(Path(ten).stem).lower()))


def _ten_trong(chu: object) -> set[str]:
    return {t.replace("\\", "/").strip("/").lower() for t in _TEN_TEP.findall(nfc(str(chu or "")))}


def video_da_duyet(root: Path, conn: sqlite3.Connection, tep: Iterable[Path]) -> dict[Path, VideoDuyet]:
    """Trong các video `tep`, tệp nào là kết quả của một phiếu đã xong. `tep` gồm cả video ngoài thư mục công ty."""
    try:
        rows = conn.execute("SELECT task_code, title, draft_output FROM office_tasks WHERE status = 'done'").fetchall()
    except sqlite3.OperationalError:
        return {}
    phieu = [(str(r[0]).lower(), VideoDuyet(str(r[0]), nfc(str(r[1] or ""))), _ten_trong(r[2])) for r in rows]
    theo_goc: dict[str, list[tuple[str, VideoDuyet, set[str]]]] = {}
    for p in phieu:
        if m := MA_GOC.match(p[0]):
            theo_goc.setdefault(m.group(0), []).append(p)
    thanh_pham = Path(root).resolve() / "thanh-pham"
    ra: dict[Path, VideoDuyet] = {}
    con_lai: dict[str, list[Path]] = {}  # thư mục phiếu đã xong -> video không được nêu tên
    for f in tep:
        duong = nfc(f.as_posix()).lower()
        ten = f.name.lower()
        try:
            phan = f.resolve().relative_to(thanh_pham).parts
        except (OSError, ValueError):
            phan = ()
        thu_muc = phan[0].lower() if len(phan) > 1 else ""
        goc = m.group(0) if (m := MA_GOC.match(thu_muc)) else ""
        if la_ban_nhap(ten):
            continue
        # Tên trơn chỉ khớp trong thư mục của phiếu hay phiếu cùng mã gốc; đường có thư mục khớp theo đuôi đường dẫn
        # (tên thư mục có dấu cách thì chữ trong phiếu chỉ còn phần sau dấu cách).
        chu = next((p for p in theo_goc.get(goc, ()) if ten in {Path(t).name for t in p[2]}), None) or next(
            (p for p in phieu if any("/" in t and duong.endswith(("/" + t, " " + t)) for t in p[2])), None
        )
        if chu is not None:
            ra[f] = chu[1]
        elif any(p[0] == thu_muc for p in theo_goc.get(goc, ())):
            con_lai.setdefault(thu_muc, []).append(f)
    co = {f.resolve().relative_to(thanh_pham).parts[0].lower() for f in ra if thanh_pham in f.resolve().parents}
    for thu_muc, ds in con_lai.items():
        if thu_muc not in co:
            moi = max(ds, key=lambda p: p.stat().st_mtime)
            ra[moi] = next(p[1] for p in phieu if p[0] == thu_muc)
    # Cùng thư mục, chỉ khác số phiên bản (`final-v4`, `final-v5`): bản số lớn hơn cũng đã duyệt thì bản trước là bản cũ.
    moi_nhat: dict[tuple[Path, str], int] = {}
    for f in ra:
        khoa, so = _phien_ban(f)
        moi_nhat[khoa] = max(so, moi_nhat.get(khoa, 0))
    return {f: v for f, v in ra.items() if _phien_ban(f)[1] == moi_nhat[_phien_ban(f)[0]]}


def _phien_ban(f: Path) -> tuple[tuple[Path, str], int]:
    m = re.fullmatch(r"(.+?)(?:-v(\d+))?", nfc(f.stem).lower())
    return (f.parent, m.group(1) if m else f.stem), int(m.group(2) or 1) if m else 1


# --- chủ bấm Bỏ ------------------------------------------------------------------------------------------------------


def _bang(conn: sqlite3.Connection) -> None:
    conn.execute("CREATE TABLE IF NOT EXISTS video_chu_bo (sha256 TEXT PRIMARY KEY, duong_dan TEXT NOT NULL, luc TEXT NOT NULL)")


def ghi_bo(conn: sqlite3.Connection, sha: str, duong_dan: str, bo: bool, now: datetime) -> None:
    """Chủ bỏ một video đã duyệt (đợt dọn đêm xoá), hay đổi ý giữ lại. Nhớ theo nội dung nên mọi bản sao đi cùng."""
    _bang(conn)
    if bo:
        conn.execute("INSERT OR REPLACE INTO video_chu_bo VALUES (?, ?, ?)", (sha, duong_dan, now.isoformat(timespec="seconds")))
    else:
        conn.execute("DELETE FROM video_chu_bo WHERE sha256 = ?", (sha,))
    conn.commit()


def da_bo(conn: sqlite3.Connection) -> set[str]:
    try:
        return {str(r[0]) for r in conn.execute("SELECT sha256 FROM video_chu_bo").fetchall()}
    except sqlite3.OperationalError:
        return set()
