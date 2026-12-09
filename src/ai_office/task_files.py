"""Kết quả của một phiếu, xem ngay trên web (`ai_office.task_files`).

Bấm vào thẻ phiếu trên bảng việc, chủ thấy "Nhân sự AI đang thực hiện và chưa nộp bản nháp" dù phiếu đã chấm 8/10:
kết quả thật nằm trong tệp (hình, video, giọng đọc, biên bản nghiệm thu), không nằm trong ô bản nháp (all1,
2026-12-07). Đây gom các tệp đó: những tệp mục "## Kết quả" của `tasks/<mã>.md` nhắc tới, cộng thư mục
`thanh-pham/<mã>/`; web phát lại qua `GET /api/v5/phieu/tep` (chỉ trong các thư mục đầu ra, chỉ loại xem được).
"""

from __future__ import annotations

import datetime as dt
import re
from pathlib import Path
from typing import Any
from urllib.parse import quote

from ai_office.phieu_tep import duong_tep_phieu, ma_phieu_hop_le
from ai_office.question_files import FILE_KINDS

OUTPUT_DIRS = ("thanh-pham", "ban-giao", "campaigns", "de-xuat")
TEXT_KINDS: dict[str, str] = {".md": "text/plain", ".txt": "text/plain", ".srt": "text/plain", ".ass": "text/plain", ".csv": "text/plain"}
WORKING_PARTS = frozenset({"du-an", "assets", "tam", "_tam"})
MAX_FILES = 120
MAX_TEXT = 12000
FILE_URL = "/api/v5/phieu/tep?duong="
_PATH_RE = re.compile(r"(?:%s)/[^\s`'\"()\[\],;<>|*]+" % "|".join(OUTPUT_DIRS))


def file_kind(name: str) -> tuple[str, str]:
    """(kind, media type): hinh, video, am_thanh, pdf, van_ban; ("khac", "") for files the web does not open."""
    suffix = Path(name).suffix.lower()
    if suffix in FILE_KINDS:
        return FILE_KINDS[suffix]
    if suffix in TEXT_KINDS:
        return "van_ban", TEXT_KINDS[suffix]
    return "khac", ""  # .svg and .html stay out: opened from this origin they could run scripts


def resolve_output_file(root: Path, rel: str) -> tuple[Path, str] | None:
    """The file to serve and its media type, or None unless `rel` is a viewable file inside an output folder."""
    clean = str(rel or "").replace("\\", "/").strip().lstrip("/")
    if not clean or clean.split("/", 1)[0] not in OUTPUT_DIRS:
        return None
    kind, media_type = file_kind(clean)
    if kind == "khac":
        return None
    try:
        root_r = Path(root).resolve()
        target = (root_r / clean).resolve()
    except (OSError, ValueError):
        return None
    if root_r not in target.parents or not target.is_file():
        return None
    if target.relative_to(root_r).parts[0] not in OUTPUT_DIRS:  # "thanh-pham/../ops/x.md"
        return None
    return target, media_type


def _section(text: str, title: str) -> str:
    """The body of a `## <title>` section of a ticket."""
    match = re.search(rf"^##\s+{re.escape(title)}\s*$(.*?)(?=^##\s|\Z)", text, flags=re.M | re.S)
    return match.group(1) if match else ""


def _entry(root_r: Path, path: Path) -> dict[str, Any]:
    rel = path.relative_to(root_r).as_posix()
    kind, _ = file_kind(path.name)
    stat = path.stat()
    out: dict[str, Any] = {
        "duong_dan": rel,
        "ten": path.name,
        "loai": kind,
        "kich_thuoc": stat.st_size,
        "luc": dt.datetime.fromtimestamp(stat.st_mtime, dt.timezone.utc).isoformat(timespec="seconds"),
    }
    if kind != "khac":
        out["url"] = FILE_URL + quote(rel, safe="")
    return out


def _expand(root_r: Path, raw: str) -> list[Path]:
    """Files a path in the ticket names: the file itself, or the files directly inside a named folder."""
    clean = raw.rstrip(".:")
    try:
        target = (root_r / clean).resolve()
    except (OSError, ValueError):
        return []
    if root_r not in target.parents or target.relative_to(root_r).parts[0] not in OUTPUT_DIRS:
        return []
    if target.is_file():
        return [target]
    if target.is_dir():
        return sorted(p for p in target.iterdir() if p.is_file())
    return []


def list_task_files(root: Path, task_code: str) -> dict[str, Any]:
    """`{"ket_qua": [...], "lam_viec": [...], "noi_dung": str, "thu_muc": str}` for one ticket.

    ket_qua: files the "## Kết quả" section names, then the top of `thanh-pham/<mã>/` and its non-working
    subfolders (e.g. `hinh/`); lam_viec: the rest of that folder (`du-an/`, `assets/`). Newest first within each.
    """
    code = str(task_code or "").strip()
    empty: dict[str, Any] = {"ket_qua": [], "lam_viec": [], "noi_dung": "", "thu_muc": ""}
    if not ma_phieu_hop_le(code):
        return empty
    root_r = Path(root).resolve()
    try:
        ticket = duong_tep_phieu(root_r, code)  # đường duy nhất tới tệp phiếu
    except ValueError:
        return empty
    text = ""
    if ticket.is_file():
        try:
            text = ticket.read_text(encoding="utf-8", errors="replace")
        except OSError:
            text = ""
    named: list[Path] = []
    for raw in _PATH_RE.findall(_section(text, "Kết quả")):
        for path in _expand(root_r, raw):
            if path not in named:
                named.append(path)
    folder = root_r / "thanh-pham" / code
    main: list[Path] = []
    working: list[Path] = []
    if folder.is_dir():
        for path in folder.rglob("*"):
            if not path.is_file() or path in named:
                continue
            parts = set(path.relative_to(folder).parts[:-1])
            (working if parts & WORKING_PARTS else main).append(path)

    def newest(paths: list[Path]) -> list[Path]:
        return sorted(paths, key=lambda p: p.stat().st_mtime, reverse=True)

    ket_qua = [_entry(root_r, p) for p in (named + newest(main))[:MAX_FILES]]
    lam_viec = [_entry(root_r, p) for p in newest(working)[: max(0, MAX_FILES - len(ket_qua))]]
    body = re.sub(r"\A---\n.*?\n---\n", "", text, count=1, flags=re.S).strip()
    return {
        "ket_qua": ket_qua,
        "lam_viec": lam_viec,
        "noi_dung": body[:MAX_TEXT],
        "thu_muc": f"thanh-pham/{code}/" if folder.is_dir() else "",
    }
