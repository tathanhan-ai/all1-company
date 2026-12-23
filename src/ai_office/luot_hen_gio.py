"""Lượt hẹn giờ đang mở của agent đăng bài (tệp `<root>/.memory/luot-hen-gio.json`).

Hook công cụ Chrome (`office_hook.handle_chrome_tool`) chỉ cho vai `dang-bai` ghi lên Facebook khi có lượt còn hạn:

    {"loai": "hen-gio" | "go-khoi-lich", "het_han": "<ISO +07:00>", "bai": [{"ma_bai": "...", "ma_bam": "...", "tep": [{"duong": "...", "sha256": "..."}]}]}

`tep` (không bắt buộc) là các tệp ảnh/video đã duyệt của bài: đường dẫn tính từ thư mục công ty (dấu `/`) và sha256 của
tệp. Hook chỉ cho `file_upload` đúng những tệp đó, đúng mã băm.

* `hen-gio`: lượt hẹn giờ các bài chủ đã duyệt (hook kiểm lại sổ duyệt cho từng bài).
* `go-khoi-lich`: lượt gỡ bài đã hẹn về bản nháp khi chủ bấm tạm dừng (`bai` có thể rỗng).
"""

from __future__ import annotations

import json
import re
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any

from .bai_tuan import VN_TZ
from .thay_tep import thay_tep

LOAI_HOP_LE = ("hen-gio", "go-khoi-lich")
TEN_TEP = "luot-hen-gio.json"
_SHA256 = re.compile(r"^[0-9a-fA-F]{64}$")


def duong_dan(root: Path) -> Path:
    return Path(root) / ".memory" / TEN_TEP


def _gio(t: datetime) -> datetime:
    return t.replace(tzinfo=VN_TZ) if t.tzinfo is None else t


def _tep_ghi(tep: Any) -> list[dict[str, str]]:
    return [{"duong": str(t["duong"]), "sha256": str(t["sha256"]).lower()} for t in tep]


def _tep_doc(tep: Any) -> list[dict[str, str]] | None:
    """Danh sách tệp hợp lệ, hoặc None khi sai dạng."""
    if not isinstance(tep, list):
        return None
    sach: list[dict[str, str]] = []
    for t in tep:
        if not isinstance(t, dict):
            return None
        duong, sha = t.get("duong"), t.get("sha256")
        if not isinstance(duong, str) or not duong or not isinstance(sha, str) or not _SHA256.match(sha):
            return None
        sach.append({"duong": duong, "sha256": sha.lower()})
    return sach


def ghi_luot(root: Path, *, loai: str, bai: list[dict[str, Any]], het_han: datetime) -> Path:
    """Ghi lượt (tệp tạm rồi thay thế, không bao giờ để tệp dở dang)."""
    if loai not in LOAI_HOP_LE:
        raise ValueError(f"loai không hợp lệ: {loai!r}")
    if loai == "go-khoi-lich" and any(b.get("tep") for b in bai):
        raise ValueError("lượt go-khoi-lich không được kèm tệp (tep)")
    path = duong_dan(root)
    path.parent.mkdir(parents=True, exist_ok=True)
    body = {
        "loai": loai,
        "het_han": _gio(het_han).isoformat(),
        "bai": [
            {"ma_bai": str(b["ma_bai"]), "ma_bam": str(b["ma_bam"]), **({"tep": _tep_ghi(b["tep"])} if "tep" in b else {})}
            for b in bai
        ],
    }
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(body, ensure_ascii=False, indent=2), encoding="utf-8")
        thay_tep(tmp, path)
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
        sach = []
        for b in bai:
            if not isinstance(b, dict) or "ma_bai" not in b or "ma_bam" not in b:
                return None
            muc: dict[str, Any] = {"ma_bai": str(b["ma_bai"]), "ma_bam": str(b["ma_bam"])}
            if "tep" in b:
                tep = _tep_doc(b["tep"])
                if tep is None:
                    return None
                muc["tep"] = tep
            sach.append(muc)
        return {"loai": data["loai"], "het_han": het_han, "bai": sach}
    except (OSError, ValueError, KeyError, TypeError):
        return None
