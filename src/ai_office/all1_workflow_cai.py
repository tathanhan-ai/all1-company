"""Nối VanPhongAI vào ALL1 WorkFlow (TTA VideoFlow) lúc cài.

Người cài tự cài ứng dụng và máy chủ MCP của TTA; mô-đun này chỉ làm phía VanPhongAI:
đăng ký MCP vào `~/.claude.json`, dời skill TTA mức máy, tạo thư mục làm việc, ghi `company.json`.
Không chạy ứng dụng hay máy chủ MCP. Với `dry_run=True` không ghi gì cả.
"""
from __future__ import annotations

import json
import os
import shutil
import unicodedata
from datetime import datetime
from pathlib import Path

from . import all1_workflow

TEN_MCP = "tta-videoflow"
SKILL_TTA: tuple[str, ...] = ("tta-flow", "autovideo", "humanizer")


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s)


def noi_mcp_claude_code(claude_json: Path, exe: Path, *, dry_run: bool = False) -> str:
    """Thêm `mcpServers["tta-videoflow"]` vào `claude_json`. Trả `da_co`, `da_them` hoặc `loi_doc`."""
    claude_json = Path(claude_json)
    try:
        raw = claude_json.read_text(encoding="utf-8")
        data = json.loads(raw)
    except (OSError, ValueError):
        return "loi_doc"
    if not isinstance(data, dict):
        return "loi_doc"
    servers = data.get("mcpServers")
    if servers is None:
        servers = {}
    if not isinstance(servers, dict):
        return "loi_doc"
    if TEN_MCP in servers:
        return "da_co"
    if dry_run:
        return "da_them"
    servers[TEN_MCP] = {"type": "stdio", "command": str(exe), "args": ["auto"], "env": {}}
    data["mcpServers"] = servers
    indent = 2
    for dong in raw.splitlines()[1:3]:
        n = len(dong) - len(dong.lstrip(" "))
        if n:
            indent = n
            break
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    shutil.copy2(claude_json, claude_json.with_name(f".claude.json.bak-vanphong-{ts}"))
    tmp = claude_json.with_name(claude_json.name + f".{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=indent), encoding="utf-8")
    os.replace(tmp, claude_json)
    return "da_them"


def doi_skill_tta(skills_dir: Path, luu_tru: Path, *, dry_run: bool = False) -> list[str]:
    """Dời skill TTA mức máy ra khỏi `skills_dir` sang `luu_tru`. Trả tên đã dời (dry_run: tên sẽ dời)."""
    skills_dir, luu_tru = Path(skills_dir), Path(luu_tru)
    co = [t for t in SKILL_TTA if (skills_dir / t).is_dir()]
    if dry_run or not co:
        return co
    luu_tru.mkdir(parents=True, exist_ok=True)
    da: list[str] = []
    for t in co:
        dich = luu_tru / t
        if dich.exists():
            continue
        shutil.move(str(skills_dir / t), str(dich))
        da.append(t)
    return da


def tao_thu_muc_lam_viec(goc: Path, slug: str, *, dry_run: bool = False) -> Path:
    thu_muc = Path(goc) / slug
    if not dry_run:
        (thu_muc / "du-an").mkdir(parents=True, exist_ok=True)
        (thu_muc / "xuat").mkdir(parents=True, exist_ok=True)
    return thu_muc


def ghi_video_flow_cong_ty(root: Path, thu_muc: Path, *, dry_run: bool = False) -> dict:
    tep = Path(root) / "company.json"
    try:
        data = json.loads(tep.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        data = {}
    if not isinstance(data, dict):
        data = {}
    cu = data.get("video_flow")
    kieu_a = cu.get("kieu_a", False) if isinstance(cu, dict) else False
    data["video_flow"] = {"kieu_a": kieu_a, "thu_muc": str(thu_muc)}
    if not dry_run:
        tmp = tep.with_name(tep.name + f".{os.getpid()}.tmp")
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        os.replace(tmp, tep)
    return data["video_flow"]


def noi(*, root: Path | None, app: Path | None, giu_skill_tta: bool, dry_run: bool,
        profile: Path, home: Path) -> dict:
    profile, home = Path(profile), Path(home)
    viec_tay: list[str] = []
    exe = all1_workflow.tim_mcp_exe()
    if exe is None:
        mcp = "chua_co_mcp"
        viec_tay.append("Chưa thấy tta-videoflow-mcp.exe: cài gói TTA-VideoFlow-MCP rồi chạy lại.")
    else:
        mcp = noi_mcp_claude_code(profile / ".claude.json", exe, dry_run=dry_run)
        if mcp == "loi_doc":
            viec_tay.append("Không đọc được ~/.claude.json: không sửa gì, kiểm tay rồi chạy lại.")

    da_doi: list[str] = []
    if not giu_skill_tta:
        luu_tru = home / "luu-tru" / f"skill-tta-{datetime.now().strftime('%Y%m%d')}"
        da_doi = doi_skill_tta(profile / ".claude" / "skills", luu_tru, dry_run=dry_run)

    app_str: str | None = None
    if app is not None and Path(app).exists():
        app_str = str(app)
        if not dry_run:
            all1_workflow.ghi_cau_hinh_may(Path(app), home)
    else:
        viec_tay.append("Không thấy ứng dụng ALL1 WorkFlow: đưa đường dẫn bằng -AppVideoflow rồi chạy lại.")

    thu_muc_str: str | None = None
    du_an_nen = False
    if root is not None:
        root = Path(root)
        slug = root.name
        try:
            cj = json.loads((root / "company.json").read_text(encoding="utf-8"))
            if isinstance(cj, dict) and str(cj.get("slug") or "").strip():
                slug = str(cj["slug"]).strip()
        except (OSError, ValueError):
            pass
        thu_muc = tao_thu_muc_lam_viec(profile / "VanPhongAI-Flow", slug, dry_run=dry_run)
        ghi_video_flow_cong_ty(root, thu_muc, dry_run=dry_run)
        thu_muc_str = str(thu_muc)
        du_an_nen = (thu_muc / "du-an" / "nen").is_dir()
        if not du_an_nen:
            viec_tay.append(f"Mở ALL1 WorkFlow, tạo dự án tên nen trong {thu_muc}\\du-an, để cửa sổ ở dự án đó")
    else:
        viec_tay.append("Chưa có công ty đang dùng: chạy lại với --workspace.")

    return {"mcp": mcp, "skill_da_doi": da_doi, "app": app_str, "thu_muc": thu_muc_str,
            "du_an_nen": du_an_nen, "viec_tay": [_nfc(v) for v in viec_tay]}
