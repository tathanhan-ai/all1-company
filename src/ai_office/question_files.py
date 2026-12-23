"""Tệp kèm câu hỏi trên web (`ai_office.question_files`).

CEO hay một đoạn chat gửi hình, video, giọng đọc cho chủ bằng công cụ `SendUserFile` rồi hỏi "Anh/chị ưng không?".
Claude Desktop hiện tệp ngay trong đoạn chat, nhưng thẻ hỏi trên web chỉ có chữ, nên chủ không thấy cái mình đang
duyệt (all1, 2026-12-07, phiếu 261207-14i: 3 hình bản v4). Hook gom các tệp đã gửi trong lượt này từ nhật ký phiên
và gắn vào câu hỏi; web chỉ phát lại đúng các tệp đã gắn, nằm trong thư mục công ty và đúng loại xem được.
"""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path
from typing import Any

from ai_office.text_vn import nfc

from .thay_tep import thay_tep

FILE_KINDS: dict[str, tuple[str, str]] = {
    ".png": ("hinh", "image/png"),
    ".jpg": ("hinh", "image/jpeg"),
    ".jpeg": ("hinh", "image/jpeg"),
    ".webp": ("hinh", "image/webp"),
    ".gif": ("hinh", "image/gif"),
    ".mp4": ("video", "video/mp4"),
    ".m4v": ("video", "video/mp4"),
    ".webm": ("video", "video/webm"),
    ".mov": ("video", "video/quicktime"),
    ".mp3": ("am_thanh", "audio/mpeg"),
    ".m4a": ("am_thanh", "audio/mp4"),
    ".wav": ("am_thanh", "audio/wav"),
    ".ogg": ("am_thanh", "audio/ogg"),
    ".pdf": ("pdf", "application/pdf"),
}
MAX_FILES = 8
MAX_CAPTION = 600
SHOW_TOOL = "SendUserFile"
# A question box of an earlier step: files sent before it belong to that question, not this one.
QUESTION_TOOLS = frozenset({"AskUserQuestion", "mcp__ccd_turn__wrap_up"})
_TAIL_BYTES = 4 * 1024 * 1024
# A picture, video or sound the asker sent from OUTSIDE the company folder (ALL1 WorkFlow exports its clips to
# `Desktop/All1 VideoFlow/<du an>/xuat/`): copied here so the web question can show it (all1, 2026-12-10, phiếu
# 261210-03c: the owner was asked about clip C01 but the question box had no video). Only files sent with
# SendUserFile this turn (the owner already sees them in Claude Desktop), only from the user's usual media folders,
# never from dot-folders like `~/.ai-office`; the HTTP path (`clean_attachments` without `chep_ngoai`) stays strict.
TEP_NGOAI_DIR = "thanh-pham/tep-gui-chu"
THU_MUC_NGUON_NGOAI = ("Desktop", "Videos", "Pictures", "Music", "Downloads", "Documents")
MAX_COPY_BYTES = 300 * 1024 * 1024
# GET of one attached file: served outside the API lock (a video must never hold up the hooks waiting for the owner).
ATTACHMENT_PATH_RE = re.compile(r"^/api/v4/questions/q-[0-9a-f]{6,32}/tep/\d{1,2}$")


def file_kind(name: str) -> str:
    return FILE_KINDS.get(Path(name).suffix.lower(), ("khac", ""))[0]


def _inside(root: Path, raw: str) -> Path | None:
    """The file `raw` names, when it is an existing file inside the company folder."""
    text = str(raw or "").strip().strip('"')
    if not text:
        return None
    try:
        root_r = root.resolve()
        path = Path(text)
        target = (path if path.is_absolute() else root_r / path).resolve()
    except (OSError, ValueError):
        return None
    if root_r not in target.parents or not target.is_file():
        return None
    return target


def _home() -> Path:
    return Path.home()


def _copy_in(root: Path, raw: str) -> Path | None:
    """A viewable file (picture, video, sound) the asker sent from the user's media folders, copied into
    `TEP_NGOAI_DIR` of the company (once per source version) so the web can show it. None when not allowed."""
    text = str(raw or "").strip().strip('"')
    if not text or file_kind(text) not in {"hinh", "video", "am_thanh"}:
        return None
    try:
        src = Path(text)
        if not src.is_absolute():
            return None
        src = src.resolve(strict=True)
        home = _home().resolve()
        allowed = [(home / name).resolve() for name in THU_MUC_NGUON_NGOAI]
        if not src.is_file() or not any(base in src.parents for base in allowed):
            return None
        stat = src.stat()
        if stat.st_size <= 0 or stat.st_size > MAX_COPY_BYTES:
            return None
        key = hashlib.sha1(f"{src}|{stat.st_size}|{stat.st_mtime_ns}".encode("utf-8")).hexdigest()[:8]
        dest_dir = Path(root).resolve() / TEP_NGOAI_DIR
        dest = dest_dir / f"{key}-{src.name}"
        if not dest.is_file():
            dest_dir.mkdir(parents=True, exist_ok=True)
            tmp = dest.with_name(dest.name + ".dang-chep")
            shutil.copyfile(src, tmp)
            thay_tep(tmp, dest)
        return dest
    except (OSError, ValueError, RuntimeError):
        return None


def clean_attachments(root: Path, items: Any, caption: Any = "", *, chep_ngoai: bool = False) -> dict[str, Any]:
    """Keep only files inside the company folder, once each, at most MAX_FILES: `{"tep": [...], "loi": str}`.
    `chep_ngoai`: a picture/video/sound from the user's media folders is copied in first (`_copy_in`)."""
    out: list[dict[str, str]] = []
    seen: set[str] = set()
    for item in items if isinstance(items, list) else []:
        raw = item.get("duong_dan") if isinstance(item, dict) else item
        target = _inside(Path(root), str(raw or ""))
        if target is None and chep_ngoai:
            target = _copy_in(Path(root), str(raw or ""))
        if target is None:
            continue
        rel = target.relative_to(Path(root).resolve()).as_posix()
        if rel in seen:
            continue
        seen.add(rel)
        out.append({"duong_dan": rel, "ten": target.name, "loai": file_kind(target.name)})
        if len(out) >= MAX_FILES:
            break
    return {"tep": out, "loi": nfc(str(caption or "")).strip()[:MAX_CAPTION]} if out else {"tep": [], "loi": ""}


def _read_tail(path: Path) -> list[str]:
    try:
        size = path.stat().st_size
        with path.open("rb") as fh:
            if size > _TAIL_BYTES:
                fh.seek(size - _TAIL_BYTES)
                fh.readline()  # drop the partial first line
            return fh.read().decode("utf-8", "replace").splitlines()
    except OSError:
        return []


def _is_owner_prompt(record: dict[str, Any]) -> bool:
    """A message the owner typed: the turn starts there."""
    if record.get("type") != "user" or record.get("isMeta") or record.get("isSidechain"):
        return False
    content = (record.get("message") or {}).get("content")
    if isinstance(content, str):
        return bool(content.strip())
    if isinstance(content, list):
        kinds = {c.get("type") for c in content if isinstance(c, dict)}
        return "tool_result" not in kinds and bool(kinds & {"text", "image"})
    return False


def files_shown_this_turn(transcript_path: str, root: Path, *, current_tool_use_id: str = "") -> dict[str, Any]:
    """Files sent to the owner with `SendUserFile` since the owner's last message (or the last question box),
    in the order sent. `{"tep": [...], "loi": caption}`; empty when none, or none inside the company folder."""
    path = Path(transcript_path) if transcript_path else None
    if path is None or not path.is_file():
        return {"tep": [], "loi": ""}
    sends: list[dict[str, Any]] = []
    for line in reversed(_read_tail(path)):
        try:
            record = json.loads(line)
        except (ValueError, TypeError):
            continue
        if not isinstance(record, dict) or record.get("isSidechain"):
            continue
        if _is_owner_prompt(record):
            break
        if record.get("type") != "assistant":
            continue
        content = (record.get("message") or {}).get("content")
        stop = False
        for block in reversed(content if isinstance(content, list) else []):
            if not isinstance(block, dict) or block.get("type") != "tool_use":
                continue
            name = str(block.get("name") or "")
            if name in QUESTION_TOOLS and str(block.get("id") or "") != current_tool_use_id:
                stop = True
                break
            if name == SHOW_TOOL and isinstance(block.get("input"), dict):
                sends.append(block["input"])
        if stop:
            break
    sends.reverse()
    files: list[Any] = []
    captions: list[str] = []
    for send in sends:
        raw = send.get("files")
        files.extend(raw if isinstance(raw, list) else [raw] if raw else [])
        caption = str(send.get("caption") or "").strip()
        if caption and caption not in captions:
            captions.append(caption)
    return clean_attachments(root, files, " ".join(captions), chep_ngoai=True)


def attachment_path(root: Path, attachments: dict[str, Any] | None, index: int) -> tuple[Path, str] | None:
    """File number `index` of a question's attachments and its media type; None unless it is still a viewable
    file inside the company folder."""
    items = (attachments or {}).get("tep") if isinstance(attachments, dict) else None
    if not isinstance(items, list) or not 0 <= index < len(items):
        return None
    item = items[index]
    rel = str(item.get("duong_dan") or "") if isinstance(item, dict) else ""
    target = _inside(Path(root), rel)
    if target is None or Path(rel).is_absolute():
        return None
    kind, media_type = FILE_KINDS.get(target.suffix.lower(), ("khac", ""))
    if kind == "khac":
        return None
    return target, media_type


def attachments_for_web(question_id: str, raw_json: str | None) -> tuple[list[dict[str, str]], str]:
    """Stored attachments as the web reads them: each file with its URL."""
    try:
        data = json.loads(raw_json) if raw_json else {}
    except (ValueError, TypeError):
        data = {}
    items = data.get("tep") if isinstance(data, dict) else None
    out: list[dict[str, str]] = []
    for i, item in enumerate(items if isinstance(items, list) else []):
        if not isinstance(item, dict):
            continue
        kind = str(item.get("loai") or "khac")
        entry = {"ten": str(item.get("ten") or ""), "loai": kind, "duong_dan": str(item.get("duong_dan") or "")}
        if kind != "khac":
            entry["url"] = f"/api/v4/questions/{question_id}/tep/{i}"
        out.append(entry)
    caption = str(data.get("loi") or "") if isinstance(data, dict) else ""
    return out, caption
