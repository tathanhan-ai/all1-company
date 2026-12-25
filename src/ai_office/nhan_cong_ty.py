"""Đưa một văn phòng đã có sẵn trên máy vào sổ công ty chuẩn (`ai_office.nhan_cong_ty`, docs/36 mục 8).

Trước bản 5.3.80 mỗi máy chỉ chạy một công ty, nên có khách tự dựng văn phòng thứ hai bằng tệp riêng, cổng riêng. `init-company`
không dùng được cho thư mục đó: nó viết lại `company.json`, quên các vai đang bật và cho công ty ở trạng thái tạm dừng. Lệnh này giữ
nguyên dữ liệu, chỉ đổi phần nối với phần mềm: sổ máy, cặp cổng, đường dẫn MCP và hook. Ba tệp bị sửa được chép lại trước.

Không khởi động hay tắt tiến trình nào. Bản dựng riêng còn đang chạy thì lệnh báo để người cài đặt tắt trước.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import shutil
import sqlite3
from pathlib import Path
from typing import Any

from . import nhieu_cong_ty as nct
from . import workspace_manager as wm
from .text_vn import nfc
from .version import ENGINE_VERSION

# Bản dựng riêng hay ghim địa chỉ máy chủ vào biến môi trường; để lại thì hook gọi nhầm cổng khi cổng đổi.
_BIEN_DIA_CHI = ("AI_OFFICE_CORE_URL", "AI_OFFICE_PIXEL_URL", "PIXEL_OFFICE_INTERNAL_URL")
_TEP_SUA = ("company.json", ".mcp.json", ".claude/settings.json")
_MA_KET_NOI = re.compile(r"(?:mcp__)?([A-Za-z0-9_.-]+?)(?:__crm_\w+)?")


def _json(tep: Path) -> dict[str, Any]:
    if not tep.is_file():
        return {}
    try:
        d = json.loads(tep.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError) as exc:
        raise ValueError(f"{tep.name} hỏng, không đọc được: {exc}. Sửa tệp này trước.") from exc
    if not isinstance(d, dict):
        raise ValueError(f"{tep.name} không đúng dạng.")
    return d


def _vai_dang_bat(kho: Path) -> list[str]:
    conn = sqlite3.connect(f"{kho.as_uri()}?mode=ro", uri=True, timeout=5.0)
    try:
        ds = [str(r[0]) for r in conn.execute("SELECT slug FROM office_roster WHERE active = 1 ORDER BY slug")]
    except sqlite3.Error as exc:
        raise ValueError(f"Kho của văn phòng này không đọc được danh sách nhân sự: {exc}.") from exc
    finally:
        conn.close()
    return [x for x in ds if x not in wm.CORE_ROLE_SLUGS]


def _cong(cong: str, so: dict[str, Any], ma: str) -> tuple[int, int] | None:
    if not cong.strip():
        return None
    m = re.fullmatch(r"\s*(\d{2,5})\s*[,;]\s*(\d{2,5})\s*", cong)
    core, web = (int(m[1]), int(m[2])) if m else (0, 0)
    if core not in nct.DAI_CORE or web not in nct.DAI_WEB:
        raise ValueError(
            f"--cong nhận hai số: máy chủ {nct.DAI_CORE.start} đến {nct.DAI_CORE.stop - 1}, web {nct.DAI_WEB.start} đến {nct.DAI_WEB.stop - 1}."
        )
    for khac, e in so["companies"].items():
        c = nct._cong(e) if khac != ma and isinstance(e, dict) else None
        if c is not None and (core == c[0] or web == c[1]):
            raise ValueError(f"Cổng {core} hoặc {web} đã ghi cho công ty {khac}.")
    return core, web


def nhan(
    thu_muc: Path, engine_root: Path, *, ma: str = "", ten: str = "", cong: str = "", thu: bool = False, now: dt.datetime | None = None
) -> dict[str, Any]:
    """`thu=True`: chỉ kiểm tra và nói sẽ làm gì."""
    ws, eng = Path(thu_muc).expanduser().resolve(), Path(engine_root).resolve()
    kho = ws / ".memory" / "office_brain.db"
    if not kho.is_file() or not (ws / "ops").is_dir():
        raise ValueError(f"{ws} không phải thư mục của một văn phòng: thiếu kho trí nhớ hoặc thư mục ops.")
    cu = _json(ws / "company.json")
    mcp, cai_dat = _json(ws / ".mcp.json"), _json(ws / ".claude" / "settings.json")
    slug = wm._validate_slug(ma or str(cu.get("slug") or ""))
    so = wm._load_registry()
    for khac, e in so["companies"].items():
        duong = str(e.get("workspace_path") or "") if isinstance(e, dict) else ""
        if duong and nct._cung_thu_muc(duong, ws):
            raise ValueError(f"Thư mục này đã có trong sổ máy với mã {khac}.")
        if khac == slug:
            raise ValueError(f"Mã {slug} đang là của thư mục {duong}. Hai văn phòng phải khác mã: thêm --slug <mã mới>.")
    cap = _cong(cong, so, slug)
    ten_hien = nfc(ten or str(cu.get("display_name") or "")).strip() or slug
    vai = _vai_dang_bat(kho)
    ban_cu_dang_chay = sorted(c for c in (cap or ()) if nct.dang_nghe(c))
    ke = {
        "ok": True, "thu": thu, "slug": slug, "display_name": ten_hien, "workspace_path": str(ws), "vai_dang_bat": vai,
        "cong_dang_ban": ban_cu_dang_chay,
        "buoc_tiep": [
            *([f"Cổng {', '.join(map(str, ban_cu_dang_chay))} đang có chương trình nghe: tắt bản dựng riêng và tác vụ tự khởi động của nó trước."]
              if ban_cu_dang_chay else []),
            "Nâng cấp tệp của công ty này: ai-office --workspace <thư mục> upgrade-company --apply",
            "Bật văn phòng này trên web, hoặc chạy start-office.ps1 -Company " + slug,
            "Hai văn phòng chung một tài khoản ALL1 Chat thì chỉ một bên được giữ: ai-office giu-all1-chat --ma-ket-noi <mã> --cong-ty <mã công ty>",
            "Mỗi công ty một bot Telegram riêng: nhập lại mã bot nếu trước đây dùng chung.",
        ],
    }
    if thu:
        return ke

    luc = now or dt.datetime.now(dt.timezone.utc)
    giu = ws / "luu-tru" / f"truoc-khi-nhan-{luc:%y%m%d-%H%M%S}"
    for rel in _TEP_SUA:
        if (ws / rel).is_file():
            (giu / rel).parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ws / rel, giu / rel)

    moi = wm._build_mcp_config(eng, ws)["mcpServers"]["ai-office-memory"]
    may = mcp.setdefault("mcpServers", {})
    cu_env = (may.get("ai-office-memory") or {}).get("env") if isinstance(may.get("ai-office-memory"), dict) else None
    moi["env"] = {**{k: v for k, v in (cu_env or {}).items() if k not in _BIEN_DIA_CHI and k != "AI_OFFICE_DB"}, **moi["env"]}
    may["ai-office-memory"] = moi
    wm._write_json_atomic(ws / ".mcp.json", mcp)
    if cai_dat:
        env = cai_dat.get("env")
        if isinstance(env, dict) and any(k in env for k in _BIEN_DIA_CHI):
            cai_dat["env"] = {k: v for k, v in env.items() if k not in _BIEN_DIA_CHI}
            wm._write_json_atomic(ws / ".claude" / "settings.json", cai_dat)
        wm.tro_lai_engine(ws, eng)
        wm.ensure_truc_ban_settings(ws, eng)
    else:
        wm._write_json_atomic(ws / ".claude" / "settings.json", wm._build_claude_settings(eng, ws))
    # Sau cùng: `tro_lai_engine` cần đọc đường dẫn phần mềm cũ trong tệp này.
    wm._write_json_atomic(ws / "company.json", {
        "industry_template": "tong-hop", "roster_preset": "modular_v5", "schema_version": wm.SCHEMA_VERSION, **cu,
        "slug": slug, "display_name": ten_hien, "engine_root": str(eng), "enabled_modules": vai,
    })

    so["companies"][slug] = {
        "slug": slug, "display_name": ten_hien, "workspace_path": nfc(str(ws)),
        "industry_template": str(cu.get("industry_template") or "tong-hop"), "roster_preset": str(cu.get("roster_preset") or "modular_v5"),
        "enabled_modules": vai, "status": "paused", "engine_version": ENGINE_VERSION, "created_at": wm._now_iso(), "last_switched_at": None,
        **({"cong": {"core": cap[0], "web": cap[1]}} if cap else {}),
    }
    so.setdefault("engine_root", str(eng))
    wm._write_json_atomic(wm._registry_file_path(), so)
    ct = nct.bat(slug)
    return {**ke, "cong": {"core": ct.cong_core, "web": ct.cong_web}, "chinh": ct.chinh, "ban_giu": str(giu)}


def giu_all1_chat(ma_ket_noi: str, ma_cong_ty: str) -> dict[str, Any]:
    """Ghi công ty nào được dùng một kết nối ALL1 Chat. Nhận cả tên công cụ đầy đủ mà lời từ chối của hook in ra."""
    m = _MA_KET_NOI.fullmatch(str(ma_ket_noi or "").strip())
    if m is None:
        raise ValueError("Mã kết nối là phần giữa hai dấu __ trong tên công cụ, ví dụ mcp__<mã>__crm_inbox_list.")
    if ma_cong_ty not in wm._load_registry()["companies"]:
        raise ValueError(f"Chưa có công ty {ma_cong_ty} trong sổ máy.")
    tep = wm.resolve_registry_dir() / "cau-hinh-may.json"
    data = _json(tep)
    giu = data.get("ket_noi_all1_chat") if isinstance(data.get("ket_noi_all1_chat"), dict) else {}
    truoc = str(giu.get(m[1]) or "")
    data["ket_noi_all1_chat"] = {**giu, m[1]: ma_cong_ty}
    wm._write_json_atomic(tep, data)
    return {"ok": True, "ma_ket_noi": m[1], "cong_ty": ma_cong_ty, "truoc_do": truoc, "tep": str(tep),
            "nhac": "Công ty không giữ kết nối thì tắt vai Sale & CSKH, để máy không gọi vai đó xem tin mỗi vài phút."}
