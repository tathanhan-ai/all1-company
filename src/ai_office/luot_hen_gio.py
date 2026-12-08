"""Lượt hẹn giờ đang mở của agent đăng bài (tệp `<root>/.memory/luot-hen-gio.json`).

Hook công cụ Chrome (`office_hook.handle_chrome_tool`) chỉ cho vai `dang-bai` ghi lên Facebook khi có lượt còn hạn:

    {"loai": "hen-gio" | "go-khoi-lich", "het_han": "<ISO +07:00>", "bai": [{"ma_bai": "...", "ma_bam": "..."}]}

* `hen-gio`: lượt hẹn giờ các bài chủ đã duyệt (hook kiểm lại sổ duyệt cho từng bài).
* `go-khoi-lich`: lượt gỡ bài đã hẹn về bản nháp khi chủ bấm tạm dừng (`bai` có thể rỗng).
"""

from __future__ import annotations

import json
import os
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from .bai_tuan import VN_TZ

LOAI_HOP_LE = ("hen-gio", "go-khoi-lich")
TEN_TEP = "luot-hen-gio.json"


def duong_dan(root: Path) -> Path:
    return Path(root) / ".memory" / TEN_TEP


def _gio(t: datetime) -> datetime:
    return t.replace(tzinfo=VN_TZ) if t.tzinfo is None else t


def ghi_luot(root: Path, *, loai: str, bai: list[dict[str, str]], het_han: datetime) -> Path:
    """Ghi lượt (tệp tạm rồi thay thế, không bao giờ để tệp dở dang)."""
    if loai not in LOAI_HOP_LE:
        raise ValueError(f"loai không hợp lệ: {loai!r}")
    path = duong_dan(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "loai": loai,
        "het_han": _gio(het_han).isoformat(),
        "bai": [{"ma_bai": str(b["ma_bai"]), "ma_bam": str(b["ma_bam"])} for b in bai],
    }
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, path)
    finally:
        if tmp.exists():
            tmp.unlink(missing_ok=True)
    return path


def doc_luot(root: Path, now: datetime) -> dict[str, Any] | None:
    """Lượt còn hạn, hoặc None khi tệp vắng, hết hạn, hỏng hay `loai` lạ."""
    path = duong_dan(root)
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(data, dict) or data.get("loai") not in LOAI_HOP_LE:
            return None
        het_han = _gio(datetime.fromisoformat(str(data["het_han"])))
        if _gio(now) >= het_han:
            return None
        bai = data.get("bai")
        if not isinstance(bai, list):
            return None
        sach = [
            {"ma_bai": str(b["ma_bai"]), "ma_bam": str(b["ma_bam"])}
            for b in bai
            if isinstance(b, dict) and "ma_bai" in b and "ma_bam" in b
        ]
        if len(sach) != len(bai):
            return None
        return {"loai": data["loai"], "het_han": het_han, "bai": sach}
    except (OSError, ValueError, KeyError, TypeError):
        return None
