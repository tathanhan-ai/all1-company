#!/usr/bin/env python3
"""
Unified Command-Line Interface (`ai-office`) for the Vietnamese AI Office v5.0
==============================================================================
Subcommands:
  - `doctor`        : System, neural memory, hooks, roster, Paperclip & optional `--audit-safety` check
  - `init-company`  : Initialize an isolated per-company workspace & SQLite roster/onboarding DB
  - `enable-role`   : Enable a canonical module role or register a custom `#17+` role
  - `disable-role`  : Disable a module role (core roles are protected)
  - `switch`        : Hot-swap active company workspace (WAL-checkpoints previous DB)
  - `pause`         : WAL-checkpoint and pause the currently active company workspace
  - `upgrade-company`: Safely diff & upgrade managed rules/agents/skills via 3-way hash
  - `approve-wiki`  : Promote a canonical `wiki/*.md` page to `ĐÃ DUYỆT` + `VERIFIED`
  - `complete-ops`  : Complete an `awaiting_ops` task with verified evidence URL
  - `verify-team`   : Run 3 automated team acceptance tests
  - `ab-skill-eval` : Shadow-evaluate old vs. new skill copy output
  - `quick-cmd`     : Execute one of the 6 daily CEO quick commands
  - `brief`         : Print shift-start department brief
  - `remember`      : Store a verified fact in bi-temporal neural/FTS5 memory
  - `recall`        : Query bi-temporal memory (supports unaccented `đ/Đ`, synonyms, `as_of`)
  - `lint-copy`     : Run deterministic Vietnamese Anti-Slop, Breath & Ads Law QA
  - `coach`         : Run `N >= 2` Diff-Coaching trainer from AI draft vs CEO final
  - `repurpose`     : Scaffold synchronized `1 -> 10` omnichannel campaign + Provenance DAG
  - `render-assets` : Render locked `Be Vietnam Pro` 1080x1350 brand PNGs via Playwright
  - `video`         : Autovideo bridge (`check-env`, `lint-prompt`, `qa-delivery`, `init-remotion`, `run`,
                      `lan-luot -- <lệnh>`: one render at a time per machine)
  - `run-task`      : Execute an active-company `office_tasks` ticket via headless `claude -p`
  - `run-scheduled-agent`: Execute a scheduled `Lv.5` headless agent strictly bound to `active_company`
  - `benchmark`     : Run 30-doc, 20-query Vietnamese Retrieval, Copy QA & Security Benchmark
  - `serve`         : Launch the live FastAPI + Vanilla CSS/JS Web Command Center
"""

from __future__ import annotations

import argparse
import json
import os
import sqlite3
import subprocess
import sys
from pathlib import Path
from typing import Any

from .company_backup import (
    create_company_backup_snapshot,
    ensure_backup_schema,
    resolve_company_identity,
    sync_pending_backups_to_hub,
)
from .github_backup import (
    ensure_github_sync_schema,
    restore_company_from_github,
    sync_company_to_github,
)
from .copy_qa import verify_vietnamese_copy
from .doi_hinh import BOI_LENH, ghi_doi_hinh
from .eval_harness import run_full_scientific_benchmark
from .geo_publisher import OmnichannelRepurposer
from .headless_runner import (
    _validate_schedule_name,
    _validate_timeout_sec,
    run_headless_task,
    run_scheduled_agent,
)
from .memory_store import OfficeMemoryStore
from .office_ops import OfficeOperationsEngine, run_three_team_acceptance_tests
from .paperclip_validator import validate_paperclip_package
from .pixel_sync import CLI_ROSTER_SYNC_TIMEOUT, push_roster_sync
from .safety_audit import run_workspace_safety_audit
from .text_vn import nfc
from . import lemo_opuscar
from . import video_pipeline
from .video_pipeline import (
    init_remotion_project,
    run_autovideo_script,
    video_build_vertical,
    video_check_env,
    video_lint_prompt,
    video_match_subtitles,
    video_qa_delivery,
    video_upload_copy,
)
from .tunnel import (
    ensure_standalone_token,
    standalone_token_path,
    get_tunnel_status,
    merged_tunnel_env,
    notify_ceo_tunnel_url,
    run_tunnel_supervisor,
)
from .wiki_sync import approve_canonical_wiki_page, list_canonical_wiki_status, sync_all_wiki_pages
from .workspace_manager import (
    init_company_workspace,
    list_registered_companies,
    pause_active_company,
    switch_active_company,
)
from .workspace_upgrade import apply_company_upgrade, plan_company_upgrade
from .version import ENGINE_VERSION

ENGINE_ROOT = Path(__file__).resolve().parents[2]


def _looks_like_workspace(path: Path) -> bool:
    """A dev checkout doubles as a demo company (it has `ops/`); a release engine has neither marker."""
    return (path / "company.json").is_file() or (path / "ops").is_dir()


def _active_company_root() -> Path | None:
    """Folder of the active company in the host registry (`workspaces.json`), if it exists on disk."""
    from .workspace_manager import _load_registry

    try:
        registry = _load_registry()
    except (OSError, ValueError):
        return None
    slug = registry.get("active_company")
    entry = (registry.get("companies") or {}).get(slug) if slug else None
    raw = entry.get("workspace_path") if isinstance(entry, dict) else None
    if not isinstance(raw, str) or not raw.strip():
        return None
    path = Path(raw).expanduser()
    return path.resolve() if path.is_dir() else None


def _cong_ty_cua_thu_muc_nay() -> Path | None:
    """Công ty (có trong sổ máy) chứa thư mục đang đứng. CEO công ty B gõ `ai-office …` trong đoạn chat của mình là làm cho
    công ty B, không phải công ty chính của máy."""
    from .workspace_manager import _load_registry

    try:
        day = Path.cwd().resolve()
        so = _load_registry()
    except (OSError, ValueError):
        return None
    for e in (so.get("companies") or {}).values():
        raw = str(e.get("workspace_path") or "").strip() if isinstance(e, dict) else ""
        goc = Path(raw).expanduser().resolve() if raw else None
        if goc is not None and (day == goc or goc in day.parents) and goc.is_dir():
            return goc
    return None


def _cong_ty_cho_lenh() -> Path | None:
    """Công ty của thư mục đang đứng, không thì công ty chính của máy."""
    from .desktop_watchdog import active_workspace

    return _cong_ty_cua_thu_muc_nay() or active_workspace()


def _cac_cong_ty_chay(chi_dinh: str | None) -> list[Path]:
    """Thư mục các công ty mà một việc theo lịch phải làm: công ty được chỉ định, không thì mọi công ty đang chạy trên máy."""
    from .desktop_watchdog import active_workspace
    from .nhieu_cong_ty import dang_chay

    if chi_dinh:
        return [Path(chi_dinh).expanduser().resolve()]
    ds = [ct.thu_muc for ct in dang_chay()]
    if not ds and (mot := active_workspace()) is not None:
        ds = [mot]
    return ds


def _resolve_root(explicit_root: Path | None = None) -> Path:
    if explicit_root is not None:
        return Path(explicit_root).expanduser().resolve()
    env_root = os.environ.get("AI_OFFICE_ROOT", "").strip()
    if env_root:
        return Path(env_root).expanduser().resolve()
    env_engine = os.environ.get("AI_OFFICE_ENGINE_ROOT", "").strip()
    engine = Path(env_engine).expanduser().resolve() if env_engine else ENGINE_ROOT
    # docs/22: an installed engine (C:\VanPhongAI, unpacked from the release zip; the installer also
    # sets AI_OFFICE_ENGINE_ROOT to it) is never a company folder. Without --workspace, commands act
    # on the active company instead of writing runtime data (.memory/, ops/) into the install folder,
    # where the next update would overwrite it.
    if not _looks_like_workspace(engine):
        active = _cong_ty_cua_thu_muc_nay() or _active_company_root()
        if active is not None:
            return active
    return engine


def _resolve_engine_root(ws_root: Path, explicit_engine_root: Path | None = None) -> Path:
    if explicit_engine_root is not None:
        return Path(explicit_engine_root).expanduser().resolve()
    cfg_path = ws_root / "company.json"
    if cfg_path.is_file():
        try:
            cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
            if isinstance(cfg, dict):
                raw_eng = cfg.get("engine_root")
                if isinstance(raw_eng, str) and raw_eng.strip():
                    return Path(raw_eng).expanduser().resolve()
        except (OSError, ValueError):
            pass
    env_engine = os.environ.get("AI_OFFICE_ENGINE_ROOT", "").strip()
    if env_engine:
        return Path(env_engine).expanduser().resolve()
    return ENGINE_ROOT


def _open_store(root: Path, *, enable_neural: bool = True) -> OfficeMemoryStore:
    ws_root = Path(root).expanduser().resolve()
    return OfficeMemoryStore(
        db_path=ws_root / ".memory" / "office_brain.db",
        office_root=ws_root,
        enable_neural=enable_neural,
    )


def _emit_json(payload: Any) -> None:
    print(nfc(json.dumps(payload, ensure_ascii=False, indent=2)))


def _has_v5_hook_configured(root: Path) -> bool:
    settings_path = root / ".claude" / "settings.json"
    if not settings_path.is_file():
        return False
    try:
        raw = settings_path.read_text(encoding="utf-8-sig")
    except OSError:
        return False
    return "office_hook.py" in raw


def _is_company_json_valid(root: Path) -> bool:
    cfg_path = root / "company.json"
    if not cfg_path.is_file():
        return False
    try:
        data = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(data, dict) and bool(str(data.get("slug") or "").strip()) and bool(
        str(data.get("roster_preset") or "").strip()
    )


def run_doctor(
    root: Path,
    *,
    audit_safety: bool = False,
    enable_neural: bool = True,
) -> dict[str, Any]:
    ws_root = Path(root).expanduser().resolve()
    store = _open_store(ws_root, enable_neural=enable_neural)
    try:
        ops = OfficeOperationsEngine(store)
        st = store.stats()
        claude_agents = sorted(p.name for p in (ws_root / ".claude" / "agents").glob("*.md"))
        docs_files = sorted(p.name for p in (ws_root / "docs").glob("*.md"))
        legacy_hook_ok = (ws_root / ".claude" / "hooks" / "memory_shield_hook.py").exists()
        v5_hook_ok = _has_v5_hook_configured(ws_root)
        hooks_ok = legacy_hook_ok or v5_hook_ok

        team_tests = run_three_team_acceptance_tests()
        eng_root = _resolve_engine_root(ws_root)
        pixel_cli_built = (
            (ws_root / "pixel-office" / "dist" / "cli.js").exists()
            or (eng_root / "pixel-office" / "dist" / "cli.js").exists()
        )
        pixel_webview_built = (
            (ws_root / "pixel-office" / "dist" / "webview" / "index.html").exists()
            or (eng_root / "pixel-office" / "dist" / "webview" / "index.html").exists()
        )

        has_paperclip_manifest = (ws_root / ".paperclip.yaml").is_file()
        company_json_valid = _is_company_json_valid(ws_root)
        active_roster = ops.get_roster(active_only=True)
        wiki_status = list_canonical_wiki_status(ws_root)

        is_modular_v5 = (ops.roster_preset == "modular_v5") and not has_paperclip_manifest
        if is_modular_v5:
            paperclip_check: dict[str, Any] = {"ok": True, "agent_count": 0, "errors": [], "skipped": True}
        else:
            paperclip_check = validate_paperclip_package(ws_root)

        checks: dict[str, Any] = {
            "version": ENGINE_VERSION,
            "python_version": sys.version.split()[0],
            "office_root": nfc(str(ws_root)),
            "roster_preset": ops.roster_preset,
            "active_roles_count": len(active_roster),
            "company_json_valid": company_json_valid,
            "neural_vec_enabled": st["neural_vec_enabled"],
            "claude_subagents_count": len(claude_agents),
            "claude_subagents": claude_agents,
            "trust_ladder_count": len(ops.get_trust_roster()),
            "team_acceptance_tests_ok": team_tests["ok"],
            "pixel_2d_3d_office_built": pixel_cli_built and pixel_webview_built,
            "handbooks_count": len(docs_files),
            "anti_amnesia_hook_installed": hooks_ok,
            "paperclip_manifest_valid": paperclip_check["ok"],
            "paperclip_agents_count": paperclip_check.get("agent_count", 0),
            "paperclip_errors": paperclip_check.get("errors", []),
            "wiki_status": wiki_status,
            "db_stats": st,
        }

        neural_ok = st["neural_vec_enabled"] if enable_neural else True
        if is_modular_v5:
            base_healthy = bool(
                neural_ok
                and company_json_valid
                and len(active_roster) >= 6
                and hooks_ok
                and team_tests["ok"]
            )
        else:
            base_healthy = bool(
                neural_ok
                and len(claude_agents) == 9
                and hooks_ok
                and paperclip_check["ok"]
                and team_tests["ok"]
            )

        if audit_safety:
            safety_audit = run_workspace_safety_audit(ws_root, ops)
            checks["safety_audit"] = safety_audit
            checks["healthy"] = bool(base_healthy and safety_audit["ok"])
        else:
            checks["healthy"] = base_healthy

        return checks
    finally:
        store.close()


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            try:
                stream.reconfigure(encoding="utf-8", errors="replace")
            except Exception:  # noqa: BLE001
                pass

    parser = argparse.ArgumentParser(
        prog="ai-office",
        description="VN AI Office OS v5.0 CLI (Multi-Company Workspaces + 16-Role Modular Roster + 2D/3D)",
    )
    parser.add_argument(
        "--workspace",
        type=Path,
        default=None,
        help="Đường dẫn thư mục công ty (ghi đè AI_OFFICE_ROOT)",
    )
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_doc = sub.add_parser(
        "doctor",
        help="Kiểm tra sức khỏe toàn diện hệ thống, Neural Memory, Roster, Hook & Kiểm toán an toàn",
    )
    p_doc.add_argument("--audit-safety", action="store_true", help="Chạy kiểm toán rò rỉ SĐT/bí mật/giả định")
    p_doc.add_argument("--no-neural", action="store_true", help="Bỏ qua kiểm tra neural ONNX vector")

    p_init = sub.add_parser("init-company", help="Khởi tạo workspace công ty độc lập và bảng đội hình v5")
    p_init.add_argument("--slug", required=True)
    p_init.add_argument("--name", required=True)
    p_init.add_argument("--path", type=Path, required=True)
    p_init.add_argument("--industry", default="dich-vu-chuyen-mon")
    p_init.add_argument("--preset", default="modular_v5", choices=["modular_v5", "legacy_9_elite"])
    p_init.add_argument("--modules", default="", help="Danh sách slug module phân cách bởi dấu phẩy")

    p_en = sub.add_parser("enable-role", help="Bật vai module chuẩn hoặc tạo vai tùy biến (#17+)")
    p_en.add_argument("role_slug", nargs="?", default=None)
    p_en.add_argument("--slug", dest="slug_opt", default=None)
    p_en.add_argument("--dept", default=None)
    p_en.add_argument("--head", action="store_const", const=True, default=None)
    p_en.add_argument("--model", default=None)
    p_en.add_argument("--display-name", default=None)

    p_dis = sub.add_parser("disable-role", help="Tắt vai module (cấm tắt vai lõi)")
    p_dis.add_argument("role_slug", nargs="?", default=None)
    p_dis.add_argument("--slug", dest="slug_opt", default=None)

    p_sw = sub.add_parser("switch", help="Chuyển công ty đang hoạt động (checkpoint SQLite WAL công ty cũ)")
    p_sw.add_argument("company_slug", nargs="?", default=None)
    p_sw.add_argument("--slug", dest="slug_opt", default=None)
    p_sw.add_argument(
        "--song-song", action="store_true",
        help="Bật công ty này chạy thêm bên cạnh các công ty đang chạy, không đổi công ty chính và không dừng công ty nào",
    )

    p_nct = sub.add_parser(
        "nhan-cong-ty", help="Đưa một văn phòng đã có sẵn trên máy (tự dựng bằng tệp riêng) vào sổ công ty, giữ nguyên dữ liệu"
    )
    p_nct.add_argument("--path", type=Path, required=True, help="Thư mục của văn phòng đó")
    p_nct.add_argument("--slug", default="", help="Mã công ty; bỏ trống thì theo company.json")
    p_nct.add_argument("--name", default="", help="Tên hiện trên web; bỏ trống thì theo company.json")
    p_nct.add_argument("--cong", default="", help="Cổng máy chủ và web muốn giữ, ví dụ 8081,3101; bỏ trống thì máy chọn")
    p_nct.add_argument("--thu", action="store_true", help="Chỉ kiểm tra, không ghi gì")

    p_gac = sub.add_parser("giu-all1-chat", help="Chọn công ty nào trên máy được dùng một kết nối ALL1 Chat")
    p_gac.add_argument("--ma-ket-noi", required=True, help="Mã trong tên công cụ: mcp__<mã>__crm_…")
    p_gac.add_argument("--cong-ty", required=True, help="Mã công ty giữ kết nối")

    sub.add_parser("pause", help="Tạm dừng công ty đang hoạt động và checkpoint SQLite WAL")

    p_upg = sub.add_parser(
        "upgrade-company",
        help="So sánh 3 chiều (dry-run mặc định) và nâng cấp an toàn luật, hồ sơ, skill theo bản Engine mới",
    )
    p_upg.add_argument(
        "--apply",
        action="store_true",
        help="Áp dụng nâng cấp (sao lưu vào luu-tru/truoc-nang-cap-<YYMMDD>/; mặc định chỉ dry-run)",
    )
    p_upg.add_argument(
        "--neu-can",
        action="store_true",
        help="Cùng --apply: không có tệp nào cũ hơn bản đang cài thì thôi, không tạo bản sao lưu",
    )
    p_upg.add_argument(
        "--approve",
        action="append",
        default=[],
        help="Đường dẫn tương đối được phép ghi đè dù thuộc nhóm custom_modified hoặc unknown",
    )
    p_upg.add_argument(
        "--engine-root",
        type=Path,
        default=None,
        help="Đường dẫn thư mục gốc Engine VanPhongAI (mặc định lấy từ company.json hoặc ENGINE_ROOT)",
    )

    p_sdd = sub.add_parser("sua-duong-dan", help="Trỏ công ty về đúng thư mục cài đang dùng (hook, MCP bộ nhớ)")
    p_sdd.add_argument("--engine-root", type=Path, default=None, help="Thư mục cài VanPhongAI")

    p_aw = sub.add_parser("approve-wiki", help="CEO duyệt 1 trong 13 trang wiki chuẩn (wiki/*.md)")
    p_aw.add_argument("page_pos", nargs="?", default=None)
    p_aw.add_argument("--page", dest="page_opt", default=None)
    p_aw.add_argument("--approver", default="CEO")
    p_aw.add_argument("--note", default="")

    p_cops = sub.add_parser("complete-ops", help="Xác nhận hoàn tất bàn giao vận hành (awaiting_ops -> done)")
    p_cops.add_argument("--task", dest="task_code", required=True)
    p_cops.add_argument("--evidence-url", required=True)
    p_cops.add_argument("--note", default="")

    sub.add_parser("verify-team", help="Chạy tự động 3 Bài Test Nghiệm Thu Đội (Giao việc, Chống bịa, Quyền hạn)")

    p_ab = sub.add_parser("ab-skill-eval", help="Chấm đấu thầu A/B kỹ năng cũ vs kỹ năng mới trước khi thay thế")
    p_ab.add_argument("--old-text", required=True)
    p_ab.add_argument("--new-text", required=True)
    p_ab.add_argument("--format", default="general", choices=["general", "short_video", "ads", "seo_geo"])

    p_qcmd = sub.add_parser("quick-cmd", help="Thực thi 1 trong 6 lệnh nhanh hằng ngày của CEO")
    p_qcmd.add_argument("command_text")

    p_brief = sub.add_parser("brief", help="In bản tóm tắt đầu ca cho phòng ban")
    p_brief.add_argument("--dept", default="global")

    p_rem = sub.add_parser("remember", help="Lưu sự thật mới vào bộ nhớ đa thời gian")
    p_rem.add_argument("--title", required=True)
    p_rem.add_argument("--content", required=True)
    p_rem.add_argument("--dept", default="global")
    p_rem.add_argument("--category", default="fact")
    p_rem.add_argument("--subject-key", default=None)
    p_rem.add_argument("--source-ref", default="ops/FACT_LEDGER.md")
    p_rem.add_argument("--valid-from", default=None)
    p_rem.add_argument("--confidence", default="VERIFIED", choices=["VERIFIED", "HYPOTHESIS"])
    p_rem.add_argument("--pinned", action="store_true")

    p_rec = sub.add_parser("recall", help="Tra cứu bộ nhớ tiếng Việt (có dấu / không dấu đ / as_of / verified_only)")
    p_rec.add_argument("query")
    p_rec.add_argument("--dept", default=None)
    p_rec.add_argument("--as-of", default=None)
    p_rec.add_argument("--verified-only", action="store_true")
    p_rec.add_argument("--limit", type=int, default=5)

    p_lint = sub.add_parser("lint-copy", help="Chấm điểm chống văn mẫu AI, nhịp thở & Luật Quảng cáo VN")
    p_lint.add_argument("--text", default=None)
    p_lint.add_argument("--file", type=Path, default=None)
    p_lint.add_argument("--format", default="general", choices=["general", "short_video", "ads", "seo_geo"])

    p_coach = sub.add_parser("coach", help="Huấn luyện nhân sự AI từ bản sửa của CEO (N>=2 thành Rule, N>=3 vào SOUL)")
    p_coach.add_argument("--dept", required=True)
    p_coach.add_argument("--rule", required=True)
    p_coach.add_argument("--draft", default=None)
    p_coach.add_argument("--final", default=None)
    p_coach.add_argument("--force", action="store_true")

    p_rep = sub.add_parser("repurpose", help="Khởi tạo chiến dịch 1-ra-10 đồng bộ + đồ thị khóa sự thật")
    p_rep.add_argument("--slug", required=True)
    p_rep.add_argument("--headline", required=True)
    p_rep.add_argument("--fact-id", default="FACT-012")
    p_rep.add_argument("--price", type=int, default=4900000)
    p_rep.add_argument("--benchmark-cost", type=int, default=18000000)

    sub.add_parser("render-assets", help="Render ấn phẩm thương hiệu 1080x1350 bằng Playwright + Be Vietnam Pro")

    p_kn = sub.add_parser(
        "ky-nang",
        help="Kỹ năng ngoài cài theo từng công ty khi chủ đồng ý (lemo-opuscar: phim phong cách, docs/26)",
    )
    kn_sub = p_kn.add_subparsers(dest="kn_name", required=True)
    p_kn_lemo = kn_sub.add_parser("lemo-opuscar", help="Bộ phong cách phim của LemoLab (không thuộc VanPhongAI)")
    lemo_sub = p_kn_lemo.add_subparsers(dest="lemo_cmd", required=True)
    p_lemo_st = lemo_sub.add_parser("trang-thai", help="Đã cài cho công ty này chưa, công cụ máy, điều khoản")
    p_lemo_st.add_argument("--workspace", dest="kn_workspace", type=Path, default=None)
    p_lemo_in = lemo_sub.add_parser(
        "cai",
        help="Cài cho công ty này (cần --dong-y của chủ). Nên bấm nút trên web: chạy lệnh này từ đoạn chat của "
        "Claude Desktop thì trình duyệt không đầu rơi vào kho ảo hoá của app.",
    )
    p_lemo_in.add_argument("--dong-y", dest="dong_y", action="store_true", help="Chủ đã đọc và đồng ý điều khoản của LemoLab")
    p_lemo_in.add_argument("--nguoi", default="", help="Tên người đồng ý (ghi vào quyet-dinh/)")
    p_lemo_in.add_argument("--khong-goi", dest="no_deps", action="store_true", help="Chỉ tải thư viện và chép skill, không cài gói")
    p_lemo_in.add_argument("--workspace", dest="kn_workspace", type=Path, default=None)

    p_vid = sub.add_parser(
        "video",
        help="Cầu nối dây chuyền Autovideo (check-env, lint-prompt, qa-delivery, dung-khung-doc, ban-dang, khop-phu-de, init-remotion, run, lan-luot)",
    )
    p_vid.add_argument("--workspace", dest="video_group_workspace", type=Path, default=None)
    vid_sub = p_vid.add_subparsers(dest="video_cmd", required=True)

    p_vid_env = vid_sub.add_parser(
        "check-env",
        help="Kiểm tra môi trường Autovideo (Python, Node, FFmpeg, OpenCV, Whisper, edge-tts)",
    )
    p_vid_env.add_argument("--strict", action="store_true", help="Trả mã lỗi nếu thiếu công cụ bắt buộc")
    p_vid_env.add_argument(
        "--muc",
        choices=["day-du", "khung-doc", "flow"],
        default="day-du",
        help="Phạm vi kiểm: day-du (mọi script), khung-doc (đường dựng của vai Sản xuất video) hoặc flow "
        "(ALL1 WorkFlow, MCP tta-videoflow), docs/26",
    )
    p_vid_env.add_argument("--thu", action="store_true", help="Dựng thử 3 giây và đọc thử một câu (cần mạng)")
    p_vid_env.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_build = vid_sub.add_parser(
        "dung-khung-doc",
        help="Dựng video khung dọc bằng một lệnh FFmpeg từ huong-dan-dung.json (dung_khung_doc.py, docs/26)",
    )
    p_vid_build.add_argument("guide_json", type=Path)
    p_vid_build.add_argument("-o", "--out", dest="out_dir", type=Path, default=None)
    p_vid_build.add_argument("--nhap", action="store_true", help="Bản xem nhanh 540x960 (nhap.mp4)")
    p_vid_build.add_argument("--ban-dang", action="store_true", help="Thêm ban-dang.mp4 <= 9,5 MB để tải lên trình duyệt")
    p_vid_build.add_argument("--trich-khung", type=int, default=0, help="Trích N khung PNG để kiểm dấu, bố cục")
    p_vid_build.add_argument("--kiem", action="store_true", help="Chỉ kiểm tệp JSON và tệp đầu vào, không dựng")
    p_vid_build.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_sub = vid_sub.add_parser(
        "khop-phu-de",
        help="Khớp mốc phụ đề theo giọng đọc thật, giữ nguyên chữ (khop_phu_de.py)",
    )
    p_vid_sub.add_argument("--phu-de", dest="subtitles_srt", type=Path, required=True)
    p_vid_sub.add_argument("--giong", dest="voice_json", type=Path, required=True)
    p_vid_sub.add_argument("-o", "--out", dest="out_srt", type=Path, required=True)
    p_vid_sub.add_argument("--lech-toi-da", dest="max_drift", type=float, default=0.03)
    p_vid_sub.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_up = vid_sub.add_parser(
        "ban-dang",
        help="Làm ban-dang.mp4 <= 9,5 MB (nén hai lượt) từ một MP4 đã dựng, ví dụ phim Lemo-Opuscar (docs/26)",
    )
    p_vid_up.add_argument("mp4_path", type=Path)
    p_vid_up.add_argument("-o", "--out", dest="out_dir", type=Path, default=None)
    p_vid_up.add_argument("--trich-khung", type=int, default=0, help="Trích N khung PNG để kiểm dấu, bố cục")
    p_vid_up.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_lint = vid_sub.add_parser("lint-prompt", help="Rà prompt ảnh Autovideo qua kiem_prompt_anh.py")
    p_vid_lint.add_argument("prompt_file", type=Path)
    p_vid_lint.add_argument("--max-chars", type=int, default=3700)
    p_vid_lint.add_argument("--strict", action="store_true")
    p_vid_lint.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_qa = vid_sub.add_parser("qa-delivery", help="Nghiệm thu kỹ thuật bản cuối MP4 qua kiem_ban_giao.py")
    p_vid_qa.add_argument("mp4_path", type=Path)
    p_vid_qa.add_argument("--resolution", default="1080x1920")
    p_vid_qa.add_argument("--fps", type=int, default=24)
    p_vid_qa.add_argument("--check-correlation", action="store_true")
    p_vid_qa.add_argument("--strict", action="store_true")
    p_vid_qa.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_init = vid_sub.add_parser(
        "init-remotion",
        help="Sao chép khuôn remotion-kit/kit/ vào campaigns/<slug>/remotion/ (không sửa khuôn gốc)",
    )
    p_vid_init.add_argument("slug_pos", nargs="?", default=None)
    p_vid_init.add_argument("--slug", dest="slug_opt", default=None)
    p_vid_init.add_argument("--overwrite", action="store_true")
    p_vid_init.add_argument("--workspace", dest="video_workspace", type=Path, default=None)

    p_vid_run = vid_sub.add_parser("run", help="Chạy script công khai trong templates/skills/autovideo/scripts/")
    p_vid_run.add_argument("script_name")
    p_vid_run.add_argument("extra_args", nargs=argparse.REMAINDER)

    p_vid_ll = vid_sub.add_parser(
        "lan-luot",
        help="Chờ tới lượt dựng video của cả máy rồi mới chạy lệnh dựng bên ngoài (Lemo-Opuscar video.mjs, "
        "remotion, ffmpeg dài): ai-office video lan-luot -- <lệnh> [tham số…]",
    )
    p_vid_ll.add_argument(
        "--cho-toi-da", dest="ll_cho_toi_da", type=int, default=7200, help="Số giây chờ lượt tối đa (mặc định 7200)"
    )
    p_vid_ll.add_argument(
        "--nhip-bao", dest="ll_nhip_bao", type=int, default=60, help="Mỗi bao nhiêu giây báo đang chờ (mặc định 60)"
    )
    p_vid_ll.add_argument("--phieu", dest="ll_phieu", default=None, help="Mã phiếu việc, ghi vào tệp khoá")
    p_vid_ll.add_argument("ll_lenh", nargs=argparse.REMAINDER)

    p_qc = sub.add_parser(
        "quang-cao",
        help="Phòng quảng cáo (Meta): chuyển nguyên tham số sang `python -m ai_office.quang_cao` (ket-noi, trang-thai, chay...)",
    )
    p_qc.add_argument("extra_args", nargs=argparse.REMAINDER)

    p_vf = sub.add_parser("videoflow", help="Nối VanPhongAI vào ALL1 WorkFlow (noi, trang-thai)")
    vf_sub = p_vf.add_subparsers(dest="videoflow_cmd", required=True)
    p_vf_noi = vf_sub.add_parser(
        "noi", help="Đăng ký MCP, dời skill TTA mức máy, tạo thư mục làm việc, ghi company.json"
    )
    p_vf_noi.add_argument("--workspace", dest="vf_workspace", type=Path, default=None)
    p_vf_noi.add_argument("--app", type=Path, default=None, help="Đường dẫn ứng dụng ALL1 WorkFlow")
    p_vf_noi.add_argument("--giu-skill-tta", dest="giu_skill_tta", action="store_true", help="Không dời skill TTA mức máy")
    p_vf_noi.add_argument("--dry-run", dest="vf_dry_run", action="store_true", help="Không ghi gì")
    vf_sub.add_parser("trang-thai", help="Trạng thái ALL1 WorkFlow (JSON)")

    p_rtask = sub.add_parser(
        "run-task",
        help="Chạy 1 phiếu việc office_tasks bằng claude -p headless (chỉ công ty đang active)",
    )
    p_rtask.add_argument("task_code")
    p_rtask.add_argument("--workspace", dest="task_workspace", type=Path, default=None)
    p_rtask.add_argument("--timeout", type=int, default=600)
    p_rtask.add_argument("--dry-run", action="store_true")

    p_rsched = sub.add_parser(
        "run-scheduled-agent",
        help="Chạy lịch tự động Lv.5 cho công ty đang active (bỏ qua sạch nếu công ty paused)",
    )
    p_rsched.add_argument("--schedule", required=True)
    p_rsched.add_argument("--company", default=None)
    p_rsched.add_argument("--allow-below-lv5", action="store_true")
    p_rsched.add_argument("--timeout", type=int, default=600)
    p_rsched.add_argument("--dry-run", action="store_true")

    p_bench = sub.add_parser("benchmark", help="Chạy bộ kiểm chứng khoa học 20 truy vấn tiếng Việt + Bảo mật")
    p_bench.add_argument("--out", type=Path, default=None)

    p_watch = sub.add_parser(
        "desktop-watch",
        help="Một vòng watchdog: mở lại Claude Desktop / gọi Trực ban vào ca sau khi app hoặc máy khởi động lại",
    )
    p_watch.add_argument("--dry-run", action="store_true", help="Chỉ in việc sẽ làm, không mở gì")

    p_vt = sub.add_parser(
        "vong-tuan",
        help="Một bước của vòng tuần fanpage (Windows Task Scheduler gọi): in kết quả dạng JSON",
    )
    p_vt.add_argument(
        "buoc",
        choices=[
            "lap-ke-hoach", "san-xuat", "gui-lo", "hen-gio", "kiem-da-len", "nhac", "gac", "tin-khach", "so-lieu-kenh",
            "pheu-tu-khoa", "don-dep",
        ],
        help="Bước cần chạy",
    )
    p_vt.add_argument("--root", type=Path, default=None, help="Thư mục công ty (mặc định: công ty đang hoạt động)")

    p_tx = sub.add_parser(
        "web-tu-xa",
        help="Truy cập web từ xa qua Cloudflare Tunnel: đặt mật khẩu, mã tunnel, tên miền, bật tắt, xem trạng thái",
    )
    p_tx.add_argument(
        "viec", choices=["trang-thai", "mat-khau", "ma-tunnel", "ten-mien", "bat", "tat", "cai-cloudflared"],
        help="mat-khau và ma-tunnel hỏi bằng ô nhập ẩn (không đưa vào lệnh)",
    )
    p_tx.add_argument("gia_tri", nargs="?", default="", help="Tên miền (cho ten-mien) hoặc quick|named (cho bat)")

    p_dd = sub.add_parser(
        "don-dep",
        help="Dọn ổ đĩa ngay (video cũ, bản chép hội thoại, bản lưu nâng cấp, nhật ký cũ); --thu chỉ liệt kê",
    )
    p_dd.add_argument("--thu", action="store_true", help="Chỉ liệt kê thứ sẽ xoá, không xoá gì")
    p_dd.add_argument("--root", type=Path, default=None, help="Thư mục công ty (mặc định: công ty đang hoạt động)")

    p_db_goc = sub.add_parser(
        "dang-bai",
        help="Việc tay của người cài đặt với fanpage (chot: ghi sổ bài đã gỡ khỏi lịch, đã hẹn hay lỗi; "
        "them-bai-le: đưa một bài lẻ vào Tuần này)",
    )
    p_db_sub = p_db_goc.add_subparsers(dest="viec", required=True)
    p_db = p_db_sub.add_parser("chot", help="Ghi một dòng sổ đăng bài cho bản chủ đồng ý mới nhất")
    p_db.add_argument("ma_bai", help="Mã bài, ví dụ T1214-04")
    p_db_tt = p_db.add_mutually_exclusive_group(required=True)
    p_db_tt.add_argument("--go-khoi-lich", dest="trang_thai", action="store_const", const="go_khoi_lich",
                         help="Đã gỡ bài khỏi Đã lên lịch trên Facebook: bài được hẹn lại ở lượt sau")
    p_db_tt.add_argument("--da-hen", dest="trang_thai", action="store_const", const="da_hen",
                         help="Bài đang có trong Đã lên lịch trên Facebook")
    p_db_tt.add_argument("--loi", dest="trang_thai", action="store_const", const="loi", help="Bài không hẹn được")
    p_db.add_argument("--link", default="", help="Link bài trên facebook.com (nếu có)")
    p_db.add_argument("--root", type=Path, default=None, help="Thư mục công ty (mặc định: công ty đang hoạt động)")
    p_tbl = p_db_sub.add_parser(
        "them-bai-le",
        help="Đưa một bài Fanpage lẻ vào lô tuần (Tuần này). Không phải lời duyệt: chủ vẫn bấm Đồng ý. In JSON kết quả",
    )
    p_tbl.add_argument("--gio", required=True, help="Giờ đăng: \"2026-12-12 20:00\" (giờ VN) hoặc ISO có múi giờ")
    p_tbl.add_argument("--loai", required=True, help="Loại bài, ví dụ video-lai, anh-san-pham")
    p_tbl.add_argument("--chu-thich-tep", type=Path, required=True, help="Tệp .txt chứa nguyên văn chú thích (UTF-8)")
    p_tbl.add_argument("--tep", action="append", required=True, help="Tệp hình hay video (lặp lại cho nhiều hình)")
    p_tbl.add_argument("--vi-sao", required=True, help="Một câu: vì sao có bài này")
    p_tbl.add_argument("--co-ai", action="store_true", help="Bài có hình hoặc clip do AI tạo")
    p_tbl.add_argument("--co-nguoi-ai", action="store_true", help="Bài có người do AI tạo (luôn xếp màu đỏ)")
    p_tbl.add_argument("--ma-phieu", required=True, help="Mã phiếu đã làm ra bài, ví dụ 261210-04a")
    p_tbl.add_argument("--mau", choices=["xanh", "vang", "do"], default="vang", help="Màu đề xuất (máy tự ép đỏ khi cần)")
    p_tbl.add_argument("--root", type=Path, default=None, help="Thư mục công ty (mặc định: công ty đang hoạt động)")

    p_ph = sub.add_parser("phieu", help="Việc tay với phiếu việc (chuyen-du-lieu: chuyển phiếu cũ sang khuôn mới, có sao lưu)")
    p_ph.add_argument("viec", choices=["chuyen-du-lieu"], help="chuyen-du-lieu: đọc tasks/*.md vào bảng phiếu, bình luận, dự án, mục tiêu")
    p_ph.add_argument("--thu", action="store_true", help="Chạy thử: chỉ đếm, không ghi gì")
    p_ph.add_argument(
        "--them-ma-moi",
        action="store_true",
        help="Công ty đã chuyển rồi (bảng là nguồn duy nhất): vẫn chạy, nhưng chỉ đọc vào bảng các mã chưa có, "
        "không bao giờ ghi đè phiếu đã có",
    )
    p_ph.add_argument("--root", type=Path, default=None, help="Thư mục công ty (mặc định: công ty đang hoạt động)")

    p_tg = sub.add_parser("telegram", help="Bot Telegram của chủ: cài token, ghép tài khoản, chạy bot (giai đoạn 5)")
    p_tg.add_argument(
        "viec",
        choices=["cai-token", "ma-ghep", "trang-thai", "bat", "tat", "chay", "xoa", "nguoi-cai-dat"],
        help="cai-token (gõ token ẩn), ma-ghep (mã 6 số sống 10 phút), trang-thai, bat / tat (công tắc như trong trang Cài đặt), chay (tác vụ AI-Office-Telegram: chạy mãi, theo mã bot và công tắc), xoa (xoá token), nguoi-cai-dat (thêm kênh người cài đặt)",
    )
    p_tg.add_argument("--chat-id", default=None, help="Với `nguoi-cai-dat`: chat id Telegram của người cài đặt")
    p_tg.add_argument("--xoa", action="store_true", help="Với `nguoi-cai-dat`: bỏ chat id này khỏi danh sách")
    p_tg.add_argument("--cong-ty", default="", help="Mã công ty của bot (mỗi công ty một bot; không ghi: bot của công ty chính)")
    p_tg.add_argument("--xac-nhan", action="store_true", help="Bắt buộc với `xoa`")

    p_serve = sub.add_parser("serve", help="Khởi chạy Singleton Python FastAPI Core (:8080)")
    p_serve.add_argument("--host", default="127.0.0.1")
    p_serve.add_argument("--port", type=int, default=8080)
    p_serve.add_argument(
        "--seed-demo",
        action="store_true",
        help="Nạp dữ liệu mẫu thử nghiệm nếu cơ sở dữ liệu trống (mặc định tắt trên Production/VPS)",
    )

    p_bkp = sub.add_parser(
        "backup-sync",
        help="Đóng gói bản chụp bộ não doanh nghiệp (.zip + ai-learning/) và đẩy lên GitHub / Hub Backup",
    )
    p_bkp.add_argument("--create", action="store_true", help="Luôn chụp gói mới trước khi đồng bộ")
    p_bkp.add_argument(
        "--ghi-de-ban-cu",
        action="store_true",
        help="Bỏ bộ nhớ của lần cài trước trên kho GitHub và thay bằng bản trên máy này (không lấy lại được gói cũ)",
    )

    p_rst = sub.add_parser(
        "restore-github",
        help="Khôi phục toàn bộ bộ nhớ doanh nghiệp (.memory/office_brain.db + wiki/ + ops/) từ kho GitHub riêng",
    )
    p_rst.add_argument("--repo", required=True, help="Địa chỉ kho GitHub (owner/repo hoặc URL https://github.com/...)")
    p_rst.add_argument("--token", default="", help="Mã Token GitHub (nếu bỏ trống sẽ đọc từ secrets/<slug>.env)")
    p_rst.add_argument("--branch", default="main", help="Nhánh GitHub cần khôi phục (mặc định: main)")
    p_rst.add_argument("--xem-truoc", action="store_true", help="Chỉ xem kho có gì, không đổi gì trên máy")

    sub.add_parser("init", help="Khởi tạo cơ sở dữ liệu bộ nhớ SQLite WAL, danh bạ nhân sự & khóa truy cập Web")

    p_tunnel = sub.add_parser(
        "tunnel",
        help="Quản lý Cloudflare Tunnel (Quick *.trycloudflare.com & Named Domain + thông báo Telegram/Lark)",
    )
    p_tunnel.add_argument(
        "action",
        nargs="?",
        default="url",
        choices=["url", "status", "notify", "run", "giu"],
        help="Hành động: url (in link kèm ?token=, chỉ dùng trên máy), status, notify (bắn lại về Telegram/Lark), "
        "run (chạy daemon), giu (tác vụ AI-Office-TuXa: bật tắt tunnel theo công tắc trong trang Cài đặt)",
    )
    p_tunnel.add_argument(
        "--mode",
        default="auto",
        choices=["auto", "quick", "named"],
        help="Chế độ chạy khi action=run (mặc định: auto theo biến môi trường)",
    )
    p_tunnel.add_argument("--upstream", default=None, help="Địa chỉ nội bộ Web Office (mặc định http://127.0.0.1:3100)")
    p_tunnel.add_argument("--cloudflared-bin", default="cloudflared", help="Đường dẫn binary cloudflared")
    p_tunnel.add_argument("--no-notify", action="store_true", help="Không gửi thông báo Telegram/Lark khi khởi chạy")
    p_tunnel.add_argument("--print-token", action="store_true", help="Luôn in link kèm ?token= ra stdout kể cả non-TTY")
    p_tunnel.add_argument("--json", action="store_true", help="In kết quả dạng JSON")

    p_turl = sub.add_parser("tunnel-url", help="In ngay link HTTPS Cloudflare Tunnel đầy đủ kèm ?token=... của CEO")
    p_turl.add_argument("--json", action="store_true", help="In kết quả dạng JSON")

    args = parser.parse_args(argv)
    root = _resolve_root(args.workspace)

    if args.cmd == "init":
        store = _open_store(root, enable_neural=True)
        ops = OfficeOperationsEngine(store)
        roster_len = len(ops.get_trust_roster())
        st = store.stats()
        store.close()
        ensure_standalone_token()
        _emit_json(
            {
                "ok": True,
                "office_root": str(root),
                "trust_roster_seeded": roster_len,
                "neural_vec_enabled": st["neural_vec_enabled"],
                "standalone_token_ready": True,
            }
        )
        return 0

    if args.cmd == "doctor":
        res = run_doctor(
            root,
            audit_safety=bool(args.audit_safety),
            enable_neural=not bool(args.no_neural),
        )
        _emit_json(res)
        return 0 if res["healthy"] else 1

    if args.cmd == "init-company":
        modules = [m.strip() for m in str(args.modules or "").split(",") if m.strip()]
        try:
            ws_res = init_company_workspace(
                slug=args.slug,
                display_name=args.name,
                workspace_path=args.path,
                industry_template=args.industry,
                engine_root=ENGINE_ROOT,
                roster_preset=args.preset,
                enabled_modules=modules,
            )
            ws_path = Path(ws_res["workspace_path"])
            store = _open_store(ws_path, enable_neural=False)
            try:
                ops = OfficeOperationsEngine(store, roster_preset=args.preset)
                wiki_sync_res = sync_all_wiki_pages(store, ws_path)
                active_roles = ops.get_roster(active_only=True)
                onboarding_steps = ops.get_onboarding_progress()
            finally:
                store.close()
        except (ValueError, RuntimeError, OSError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(
            {
                **ws_res,
                "active_roles_count": len(active_roles),
                "onboarding_steps_count": len(onboarding_steps),
                "wiki_synced_count": int(wiki_sync_res["synced_count"]),
            }
        )
        return 0

    if args.cmd in ("nhan-cong-ty", "giu-all1-chat"):
        from . import nhan_cong_ty

        try:
            res = (
                nhan_cong_ty.giu_all1_chat(args.ma_ket_noi, args.cong_ty) if args.cmd == "giu-all1-chat"
                else nhan_cong_ty.nhan(args.path, ENGINE_ROOT, ma=args.slug, ten=args.name, cong=args.cong, thu=args.thu)
            )
        except (ValueError, KeyError, OSError) as exc:
            res = {"ok": False, "error": str(exc.args[0] if exc.args else exc)}
        _emit_json(res)
        return 0 if res["ok"] else 1

    if args.cmd == "enable-role":
        slug = args.slug_opt or args.role_slug
        if not slug:
            _emit_json({"ok": False, "error": "Missing required --slug argument"})
            return 1
        store = _open_store(root, enable_neural=False)
        try:
            ops = OfficeOperationsEngine(store)
            res = ops.enable_role(
                slug,
                department_name=args.dept,
                is_department_head=args.head,
                model=args.model,
                display_name=args.display_name,
            )
            ghi_doi_hinh(ops.conn, res["slug"], True, boi=BOI_LENH)
            active_roster = ops.get_roster(active_only=True)
            roster_preset = ops.roster_preset
        except (ValueError, KeyError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        finally:
            store.close()
        pixel_sync_sent = push_roster_sync(
            roster_preset,
            active_roster,
            action="enable",
            slug=res["slug"],
            timeout=CLI_ROSTER_SYNC_TIMEOUT,
            root=root,
        )
        _emit_json({"ok": True, **res, "pixel_sync_sent": pixel_sync_sent})
        return 0

    if args.cmd == "disable-role":
        slug = args.slug_opt or args.role_slug
        if not slug:
            _emit_json({"ok": False, "error": "Missing required --slug argument"})
            return 1
        store = _open_store(root, enable_neural=False)
        try:
            ops = OfficeOperationsEngine(store)
            res = ops.disable_role(slug)
            ghi_doi_hinh(ops.conn, res["slug"], False, boi=BOI_LENH)
            active_roster = ops.get_roster(active_only=True)
            roster_preset = ops.roster_preset
        except (ValueError, KeyError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        finally:
            store.close()
        pixel_sync_sent = push_roster_sync(
            roster_preset,
            active_roster,
            action="disable",
            slug=res["slug"],
            timeout=CLI_ROSTER_SYNC_TIMEOUT,
            root=root,
        )
        _emit_json({"ok": True, **res, "pixel_sync_sent": pixel_sync_sent})
        return 0

    if args.cmd == "switch":
        slug = args.slug_opt or args.company_slug
        if not slug:
            _emit_json({"ok": False, "error": "Missing required --slug argument"})
            return 1
        if args.song_song:
            from .nhieu_cong_ty import bat, nho_bat

            try:
                ct = bat(slug)
            except (KeyError, ValueError) as exc:
                _emit_json({"ok": False, "error": str(exc.args[0] if exc.args else exc)})
                return 1
            _emit_json({"ok": True, "cong_ty": ct.ma, "core": ct.may_chu, "web": ct.web, "khoi_dong": "" if ct.chinh else nho_bat(ct.ma)})
            return 0
        try:
            res = switch_active_company(slug)
        except (KeyError, ValueError, RuntimeError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        pixel_sync_sent = False
        try:
            target_ws = Path(str(res["workspace_path"])).expanduser().resolve()
            if (target_ws / ".memory" / "office_brain.db").is_file():
                sw_store = _open_store(target_ws, enable_neural=False)
                try:
                    sw_ops = OfficeOperationsEngine(sw_store)
                    sw_roster = sw_ops.get_roster(active_only=True)
                    sw_preset = sw_ops.roster_preset
                finally:
                    sw_store.close()
                pixel_sync_sent = push_roster_sync(
                    sw_preset,
                    sw_roster,
                    action="company_switch",
                    slug=str(res["active_company"]),
                    timeout=CLI_ROSTER_SYNC_TIMEOUT,
                    root=target_ws,
                )
        except Exception:  # noqa: BLE001
            pixel_sync_sent = False
        _emit_json({**res, "pixel_sync_sent": pixel_sync_sent})
        return 0

    if args.cmd == "pause":
        try:
            res = pause_active_company()
        except RuntimeError as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0

    if args.cmd == "upgrade-company":
        eng_root = _resolve_engine_root(root, args.engine_root)
        try:
            if args.apply and args.neu_can and not any(
                i["category"] in ("new", "replaceable") for i in plan_company_upgrade(root, eng_root)["items"]
            ):
                res = {"ok": True, "status": "da_moi", "applied": []}
            elif args.apply:
                res = apply_company_upgrade(
                    root,
                    eng_root,
                    approved_paths=list(args.approve or []),
                )
            else:
                res = plan_company_upgrade(root, eng_root)
        except (ValueError, RuntimeError, OSError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "sua-duong-dan":
        from .workspace_manager import tro_lai_engine

        _emit_json(tro_lai_engine(root, args.engine_root or Path(__file__).resolve().parents[2]))
        return 0

    if args.cmd == "approve-wiki":
        page = args.page_opt or args.page_pos
        if not page:
            _emit_json({"ok": False, "error": "Missing required --page argument"})
            return 1
        store = _open_store(root, enable_neural=False)
        try:
            res = approve_canonical_wiki_page(
                store,
                page,
                approver=args.approver,
                note=args.note,
            )
        except (FileNotFoundError, ValueError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        finally:
            store.close()
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "complete-ops":
        store = _open_store(root, enable_neural=False)
        try:
            ops = OfficeOperationsEngine(store)
            res = ops.complete_ops_handoff(
                args.task_code,
                evidence_url=args.evidence_url,
                operator_note=args.note,
            )
        except (KeyError, ValueError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        finally:
            store.close()
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "verify-team":
        res = run_three_team_acceptance_tests()
        _emit_json(res)
        return 0 if res["ok"] else 1

    if args.cmd == "ab-skill-eval":
        res = OfficeOperationsEngine.run_ab_skill_shadow_eval(
            candidate_a_output=args.old_text,
            candidate_b_output=args.new_text,
            content_format=args.format,
        )
        _emit_json(res)
        return 0

    if args.cmd == "quick-cmd":
        store = _open_store(root)
        try:
            ops = OfficeOperationsEngine(store)
            out = ops.execute_quick_command(args.command_text)
        finally:
            store.close()
        _emit_json(out)
        return 0 if out.get("ok") else 1

    if args.cmd == "brief":
        store = _open_store(root)
        try:
            print(nfc(store.build_startup_brief(department=args.dept)))
        finally:
            store.close()
        return 0

    if args.cmd == "remember":
        store = _open_store(root)
        try:
            out = store.remember(
                title=args.title,
                content=args.content,
                department=args.dept,
                category=args.category,
                subject_key=args.subject_key,
                source_ref=args.source_ref,
                valid_from=args.valid_from,
                pinned=args.pinned,
                confidence_tier=args.confidence,
            )
        finally:
            store.close()
        _emit_json(out)
        return 0 if out.get("ok") else 1

    if args.cmd == "recall":
        store = _open_store(root)
        try:
            out = store.recall(
                query=args.query,
                department=args.dept,
                as_of=args.as_of,
                limit=args.limit,
                verified_only=args.verified_only,
            )
        finally:
            store.close()
        _emit_json(out)
        return 0

    if args.cmd == "lint-copy":
        txt = args.file.read_text(encoding="utf-8") if args.file else (args.text or "")
        out = verify_vietnamese_copy(txt, content_format=args.format)
        _emit_json(out)
        return 0 if out["passed_qa"] else 2

    if args.cmd == "coach":
        store = _open_store(root)
        try:
            out = store.learn_from_feedback(
                department=args.dept,
                rule_summary=args.rule,
                ai_draft=args.draft,
                ceo_final=args.final,
                force_promote=args.force,
            )
        finally:
            store.close()
        _emit_json(out)
        return 0

    if args.cmd == "repurpose":
        rep = OmnichannelRepurposer(root)
        out = rep.scaffold_1_to_10_bundle(
            campaign_slug=args.slug,
            headline=args.headline,
            primary_fact_id=args.fact_id,
            price_vnd=args.price,
            benchmark_cost_vnd=args.benchmark_cost,
        )
        _emit_json(out)
        return 0

    if args.cmd == "render-assets":
        script = root / "scripts" / "generate_brand_assets.py"
        proc = subprocess.run([sys.executable, str(script)], cwd=str(root), check=False)
        return proc.returncode

    if args.cmd == "ky-nang":
        ws_root = _resolve_root(getattr(args, "kn_workspace", None) or args.workspace)
        if args.lemo_cmd == "trang-thai":
            res = lemo_opuscar.status(ws_root)
            _emit_json(res)
            return 0
        if not args.dong_y:
            _emit_json({"ok": False, "error": "Cần chủ đồng ý điều khoản của LemoLab: thêm --dong-y.",
                        "dieu_khoan": lemo_opuscar.DIEU_KHOAN})
            return 2
        try:
            res = lemo_opuscar.install(
                ws_root,
                dong_y=True,
                nguoi=args.nguoi,
                deps=not args.no_deps,
                on_step=lambda name: print(f"== {name}", file=sys.stderr, flush=True),
            )
        except (FileNotFoundError, PermissionError, RuntimeError, OSError, subprocess.SubprocessError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "video" and args.video_cmd == "lan-luot":
        from . import khoa_video

        lenh = list(args.ll_lenh or [])
        if lenh and lenh[0] == "--":
            lenh = lenh[1:]
        if not lenh:
            print("Thiếu lệnh: ai-office video lan-luot -- <lệnh> [tham số…]", file=sys.stderr)
            return 2
        try:
            return khoa_video.chay_lan_luot(
                lenh,
                cho_toi_da_s=max(0, int(args.ll_cho_toi_da)),
                nhip_bao_s=max(1, int(args.ll_nhip_bao)),
                ma_phieu=args.ll_phieu,
            )
        except khoa_video.HetGioChoLuot as exc:
            print(str(exc), file=sys.stderr, flush=True)
            return khoa_video.MA_THOAT_HET_GIO_CHO

    if args.cmd == "video":
        explicit_ws = (
            getattr(args, "video_workspace", None)
            or getattr(args, "video_group_workspace", None)
            or args.workspace
        )
        ws_root = _resolve_root(explicit_ws)
        eng_root = video_pipeline.resolve_engine_root(ws_root)
        try:
            if args.video_cmd == "check-env":
                res = video_check_env(
                    engine_root=eng_root,
                    strict=bool(args.strict),
                    scope=args.muc,
                    trial=bool(args.thu),
                )
            elif args.video_cmd == "dung-khung-doc":
                res = video_build_vertical(
                    args.guide_json,
                    args.out_dir,
                    draft=bool(args.nhap),
                    upload_copy=bool(args.ban_dang),
                    frames=int(args.trich_khung),
                    validate_only=bool(args.kiem),
                    engine_root=eng_root,
                )
            elif args.video_cmd == "ban-dang":
                res = video_upload_copy(
                    args.mp4_path,
                    args.out_dir,
                    frames=int(args.trich_khung),
                    engine_root=eng_root,
                )
            elif args.video_cmd == "khop-phu-de":
                res = video_match_subtitles(
                    args.subtitles_srt,
                    args.voice_json,
                    args.out_srt,
                    max_drift=float(args.max_drift),
                    engine_root=eng_root,
                )
            elif args.video_cmd == "lint-prompt":
                res = video_lint_prompt(
                    args.prompt_file,
                    max_chars=args.max_chars,
                    strict=bool(args.strict),
                    engine_root=eng_root,
                )
            elif args.video_cmd == "qa-delivery":
                res = video_qa_delivery(
                    args.mp4_path,
                    resolution=args.resolution,
                    fps=args.fps,
                    check_correlation=bool(args.check_correlation),
                    strict=bool(args.strict),
                    engine_root=eng_root,
                )
            elif args.video_cmd == "init-remotion":
                slug = args.slug_opt or args.slug_pos
                if not slug:
                    _emit_json({"ok": False, "error": "Missing required --slug argument"})
                    return 1
                res = init_remotion_project(
                    ws_root,
                    slug,
                    engine_root=eng_root,
                    overwrite=bool(args.overwrite),
                )
            elif args.video_cmd == "run":
                extra = list(args.extra_args or [])
                if extra and extra[0] == "--":
                    extra = extra[1:]
                res = run_autovideo_script(
                    args.script_name,
                    extra,
                    cwd=explicit_ws,
                    engine_root=eng_root,
                )
            else:
                _emit_json({"ok": False, "error": f"Unknown video subcommand: {args.video_cmd}"})
                return 1
        except (FileNotFoundError, FileExistsError, ValueError, OSError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "quang-cao":
        from .quang_cao.lenh import main as _qc_main

        extra = list(args.extra_args or [])
        if extra and extra[0] == "--":
            extra = extra[1:]
        return _qc_main(extra)

    if args.cmd == "videoflow":
        from . import all1_workflow

        if args.videoflow_cmd == "trang-thai":
            _emit_json(all1_workflow.trang_thai())
            return 0
        from . import all1_workflow_cai
        from .lemo_opuscar import ai_office_home

        ws_vf = getattr(args, "vf_workspace", None) or args.workspace
        root_vf = Path(ws_vf).expanduser().resolve() if ws_vf else _cong_ty_cho_lenh()
        profile_vf = Path(os.environ.get("USERPROFILE", "").strip() or str(Path.home()))
        _emit_json(all1_workflow_cai.noi(
            root=root_vf, app=args.app, giu_skill_tta=args.giu_skill_tta,
            dry_run=args.vf_dry_run, profile=profile_vf, home=ai_office_home(),
        ))
        return 0

    if args.cmd == "run-task":
        try:
            timeout_sec = _validate_timeout_sec(args.timeout)
        except ValueError as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        explicit_ws = getattr(args, "task_workspace", None) or args.workspace
        if explicit_ws is not None:
            ws_root: Path | None = Path(explicit_ws).expanduser().resolve()
        elif os.environ.get("AI_OFFICE_ROOT", "").strip():
            ws_root = Path(os.environ["AI_OFFICE_ROOT"].strip()).expanduser().resolve()
        else:
            try:
                reg = list_registered_companies()
            except (ValueError, OSError) as exc:
                _emit_json({"ok": False, "error": str(exc)})
                return 1
            active_slug = reg.get("active_company")
            active_entry = (reg.get("companies") or {}).get(active_slug) if active_slug else None
            raw_ws = active_entry.get("workspace_path") if isinstance(active_entry, dict) else None
            if (
                active_slug
                and isinstance(active_entry, dict)
                and active_entry.get("status") == "active"
                and (not isinstance(raw_ws, str) or not raw_ws.strip())
            ):
                _emit_json(
                    {
                        "ok": False,
                        "skipped": False,
                        "error": "registered company missing workspace_path",
                        "company_slug": active_slug,
                        "task_code": args.task_code,
                    }
                )
                return 1
            ws_root = Path(raw_ws).expanduser().resolve() if isinstance(raw_ws, str) and raw_ws.strip() else None
        if ws_root is None:
            _emit_json(
                {
                    "ok": True,
                    "skipped": True,
                    "reason": "skipped: no active company",
                    "task_code": args.task_code,
                }
            )
            return 0
        try:
            res = run_headless_task(
                ws_root,
                args.task_code,
                timeout_sec=timeout_sec,
                dry_run=bool(args.dry_run),
            )
        except (ValueError, PermissionError, OSError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "run-scheduled-agent":
        try:
            timeout_sec = _validate_timeout_sec(args.timeout)
            clean_schedule = _validate_schedule_name(args.schedule)
        except ValueError as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        if args.company is None:
            try:
                reg = list_registered_companies()
            except (ValueError, OSError) as exc:
                _emit_json({"ok": False, "error": str(exc)})
                return 1
            active_slug = reg.get("active_company")
            if not active_slug:
                _emit_json(
                    {
                        "ok": True,
                        "skipped": True,
                        "reason": "skipped: no active company",
                        "schedule_name": clean_schedule,
                    }
                )
                return 0
            company_slug = str(active_slug)
        else:
            company_slug = args.company
            if not str(company_slug).strip():
                _emit_json({"ok": False, "error": "Company slug must not be empty"})
                return 1
        try:
            res = run_scheduled_agent(
                company_slug,
                clean_schedule,
                allow_below_lv5=bool(args.allow_below_lv5),
                dry_run=bool(args.dry_run),
                timeout_sec=timeout_sec,
            )
        except (ValueError, PermissionError, OSError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd == "benchmark":
        out_path = args.out or (root / "verification" / "benchmark_results.json")
        res = run_full_scientific_benchmark(out_path)
        for row in res["retrieval_benchmark"]:
            print(
                f"{row['engine']:<62} | Hit@1={row['hit_at_1_pct']:>5}% | "
                f"Hit@3={row['hit_at_3_pct']:>5}% | MRR={row['mrr']:.3f} | "
                f"Stale={row['stale_contamination_pct']:>5}% | p50={row['p50_ms']:>5}ms"
            )
        print(f"\nSaved JSON report -> {out_path}")
        return 0

    if args.cmd == "telegram":
        from . import owner_telegram as tg

        if args.viec == "chay":
            # pythonw (tác vụ AI-Office-Telegram) không có màn hình: print khi đó không làm gì.
            return tg.giu_moi_bot()
        try:
            chinh, cac = tg._so_cong_ty()
            if args.cong_ty and args.cong_ty not in cac:
                raise ValueError(f"Chưa có công ty {args.cong_ty} trên máy này.")
            nha = tg.nha_bot(args.cong_ty or chinh)
        except (OSError, ValueError) as exc:
            print(str(exc))
            return 1
        if args.viec == "trang-thai":
            print(json.dumps(tg.public_status(nha), ensure_ascii=False))
            return 0
        if args.viec == "ma-ghep":
            try:
                code = tg.new_pair_code(nha)
            except ValueError as exc:
                print(str(exc))
                return 1
            print(f"Trong 10 phút, mở Telegram, nhắn cho @{code['bot']}:  /start {code['ma']}")
            return 0
        if args.viec in ("bat", "tat"):
            try:
                tg.dat_cong_tac(args.viec == "bat", nha)
            except ValueError as exc:
                print(str(exc))
                return 1
            print("Đã bật bot Telegram." if args.viec == "bat" else "Đã tắt bot Telegram (mã bot vẫn giữ).")
            return 0
        if args.viec == "cai-token":
            import getpass

            token = getpass.getpass("Dán token bot do @BotFather cấp (chữ không hiện ra), rồi nhấn Enter: ")
            try:
                status = tg.cai_bot(token, nha)["trang_thai"]
            except ValueError as exc:
                print(f"{exc} Chưa lưu gì.")
                return 1
            print(f"Đã lưu token cho bot @{status['bot']} (ngoài thư mục công ty).")
            if not status["da_ghep"]:
                print("Bước tiếp: trên web bấm 'Tạo mã ghép' hoặc chạy `ai-office telegram ma-ghep`, rồi nhắn /start <mã> cho bot.")
            return 0
        if args.viec == "nguoi-cai-dat":
            try:
                chat_id = int(str(args.chat_id).strip())
            except (TypeError, ValueError):
                print("Cần --chat-id là một số nguyên (chat id Telegram của người cài đặt).")
                return 1
            cfg = tg.load_config()
            ids = [int(i) for i in (cfg.get("installer_chat_ids") or []) if str(i).lstrip("-").isdigit()]
            if args.xoa:
                ids = [i for i in ids if i != chat_id]
            elif chat_id not in ids:
                ids.append(chat_id)
            cfg["installer_chat_ids"] = ids
            tg.save_config(cfg)
            print(f"Kênh người cài đặt hiện có {len(ids)} chat id.")
            return 0
        if args.viec == "xoa":
            if not args.xac_nhan:
                print("Thêm --xac-nhan để xoá token và tài khoản đã ghép.")
                return 1
            tg.config_path(nha).unlink(missing_ok=True)
            print("Đã xoá cấu hình bot Telegram.")
            return 0
        return 1

    if args.cmd == "desktop-watch":
        from .desktop_watchdog import run_once

        cac = [ws for ws in _cac_cong_ty_chay(args.workspace) if (ws / ".memory" / "office_brain.db").is_file()]
        if not cac:
            print(json.dumps({"viec": "bo_qua", "ghi_chu": "Chưa có công ty đang hoạt động."}, ensure_ascii=False))
            return 0
        hong = 0
        for ws in cac:
            try:
                print(json.dumps(run_once(ws, dry_run=args.dry_run), ensure_ascii=False))
            except Exception as exc:  # noqa: BLE001 - một công ty lỗi không được làm mất lượt gác của công ty khác
                if len(cac) == 1:
                    raise
                hong = 1
                print(json.dumps({"viec": "loi", "cong_ty": ws.name, "ghi_chu": type(exc).__name__}, ensure_ascii=False))
        return hong

    if args.cmd == "vong-tuan":
        from . import so_duyet, vong_tuan

        cac = [ws for ws in _cac_cong_ty_chay(args.root) if ws.is_dir()]
        if not cac:
            print(json.dumps({"buoc": args.buoc, "da_gui": False, "inbox_id": None, "ly_do": "chưa có công ty đang hoạt động"}, ensure_ascii=False))
            return 0
        hong = 0
        for ws in cac:  # mỗi công ty một nhịp riêng; công ty này lỗi thì công ty kia vẫn chạy
            gio = so_duyet.bay_gio()
            try:
                kq = vong_tuan.chay(ws, args.buoc, gio)
            except Exception as exc:  # noqa: BLE001 - Task Scheduler cần mã thoát khác 0, người cài đặt cần được báo
                vong_tuan.bao_loi_buoc(ws, args.buoc, gio, exc)
                print(json.dumps({"buoc": args.buoc, "da_gui": False, "inbox_id": None, "ly_do": f"lỗi: {exc.__class__.__name__}"}, ensure_ascii=False))
                hong = 1
                continue
            print(json.dumps(kq, ensure_ascii=False))
        return hong

    if args.cmd == "web-tu-xa":
        import getpass

        from . import tu_xa

        try:
            if args.viec == "mat-khau":
                mk = getpass.getpass("Mật khẩu truy cập từ xa (ít nhất 8 ký tự): ")
                if mk != getpass.getpass("Gõ lại mật khẩu: "):
                    print("Hai lần gõ không khớp, chưa đổi gì.")
                    return 1
                tu_xa.ghi_mat_khau(None, mk)
                print("Đã đặt mật khẩu. Mọi máy đang đăng nhập từ xa phải đăng nhập lại.")
            elif args.viec == "ma-tunnel":
                tu_xa.ghi_ma_tunnel(None, getpass.getpass("Dán mã tunnel Cloudflare: "))
                tu_xa.ghi_cau_hinh(None, che_do="named")
                print("Đã lưu mã tunnel (kiểu tên miền riêng).")
            elif args.viec == "ten-mien":
                ten = tu_xa.chuan_ten_mien(args.gia_tri)
                tu_xa.ghi_cau_hinh(None, ten_mien=[ten])
                print(f"Đã lưu tên miền {ten}.")
            elif args.viec in ("bat", "tat"):
                doi: dict[str, Any] = {"tunnel_bat": args.viec == "bat"}
                if args.gia_tri in tu_xa.CHE_DO:
                    doi["che_do"] = args.gia_tri
                tu_xa.ghi_cau_hinh(None, **doi)
                print("Đã bật truy cập từ xa." if args.viec == "bat" else "Đã tắt truy cập từ xa.")
                if args.viec == "bat" and not tu_xa.da_dat_mat_khau():
                    print("Chú ý: chưa đặt mật khẩu, từ xa chưa ai vào được. Chạy: ai-office web-tu-xa mat-khau")
            elif args.viec == "cai-cloudflared":
                print(f"cloudflared: {tu_xa.cai_cloudflared()}")
            else:
                print(json.dumps(tu_xa.trang_thai(), ensure_ascii=False, indent=2))
        except (ValueError, RuntimeError, OSError) as exc:
            print(f"Chưa làm được: {exc}")
            return 1
        return 0

    if args.cmd == "don-dep":
        import sqlite3 as _sqlite3

        from . import don_dep, so_duyet

        cac = [ws for ws in _cac_cong_ty_chay(args.root) if (ws / ".memory" / "office_brain.db").is_file()]
        if not cac:
            print(json.dumps({"loi": "chưa có công ty đang hoạt động"}, ensure_ascii=False))
            return 1
        for ws in cac:
            conn = _sqlite3.connect(str(ws / ".memory" / "office_brain.db"), timeout=15.0)
            try:
                kq = don_dep.don_dep(ws, conn, so_duyet.bay_gio(), thu=bool(args.thu))
            finally:
                conn.close()
            print(json.dumps(kq, ensure_ascii=False, indent=2))
        return 0

    if args.cmd == "phieu":
        from . import chuyen_phieu

        ws = Path(args.root).expanduser().resolve() if args.root else _cong_ty_cho_lenh()
        if ws is None or not (ws / ".memory" / "office_brain.db").is_file():
            print("Chưa có công ty đang hoạt động (không thấy .memory/office_brain.db), chưa chuyển gì.")
            return 1
        store = None
        try:
            store = _open_store(ws, enable_neural=False)
            ops = OfficeOperationsEngine(store)
            from .phieu_kho import MOC_DA_CHUYEN, doc_moc

            if doc_moc(ops.conn, MOC_DA_CHUYEN) is not None and not args.thu and not args.them_ma_moi:
                print(json.dumps({"ok": False, "loi": (
                    "Công ty này đã chuyển phiếu cũ rồi: bảng là nguồn duy nhất, tệp trong tasks/ chỉ là bản sao. "
                    "Chạy lại thì thêm --them-ma-moi (chỉ đọc vào các mã chưa có trong bảng, không ghi đè phiếu nào)."
                )}, ensure_ascii=False))
                return 1
            kq = chuyen_phieu.chuyen_du_lieu_phieu(ops, thu=bool(args.thu))
        except Exception as exc:  # noqa: BLE001 - người cài đặt chỉ cần câu tiếng Việt, không cần traceback
            print(json.dumps({"ok": False, "loi": f"Chưa chuyển xong phiếu cũ ({exc.__class__.__name__}): {exc}"}, ensure_ascii=False))
            return 1
        finally:
            if store is not None:
                store.conn.close()
        print(json.dumps(kq, ensure_ascii=False))
        return 0

    if args.cmd == "dang-bai" and args.viec == "them-bai-le":
        from . import bai_le, so_duyet

        ws = Path(args.root).expanduser().resolve() if args.root else _cong_ty_cho_lenh()
        if ws is None or not ws.is_dir():
            _emit_json({"ok": False, "loi": ["Chưa có công ty đang hoạt động; truyền --root <thư mục công ty>."]})
            return 1
        try:
            chu_thich = Path(args.chu_thich_tep).expanduser().read_text(encoding="utf-8-sig")
        except (OSError, UnicodeDecodeError) as exc:
            _emit_json({"ok": False, "loi": [f"Không đọc được tệp chú thích {args.chu_thich_tep} ({exc.__class__.__name__})."]})
            return 1
        tep: list[str] = []
        for raw in args.tep:
            p = Path(raw).expanduser()
            # Đường dẫn tương đối gõ ở cửa sổ lệnh: tính từ thư mục đang đứng nếu tệp có ở đó, không thì từ thư mục công ty.
            if not p.is_absolute() and (Path.cwd() / p).is_file():
                p = (Path.cwd() / p).resolve()
            tep.append(str(p))
        kq = bai_le.them_bai_le(
            ws,
            gio_dang=args.gio,
            loai=args.loai,
            chu_thich=chu_thich.replace("\r\n", "\n"),
            tep_nguon=tep,
            vi_sao=args.vi_sao,
            co_ai=bool(args.co_ai),
            co_nguoi_ai=bool(args.co_nguoi_ai),
            ma_phieu=args.ma_phieu,
            mau=args.mau,
            now=so_duyet.bay_gio(),
        )
        _emit_json(kq)
        return 0 if kq.get("ok") else 1

    if args.cmd == "dang-bai":
        import sqlite3

        from . import dang_bai_cong_cu, so_duyet

        ws = Path(args.root).expanduser().resolve() if args.root else _cong_ty_cho_lenh()
        db = ws / ".memory" / "office_brain.db" if ws is not None else None
        if db is None or not db.is_file():
            print("Chưa có công ty đang hoạt động (không thấy .memory/office_brain.db), chưa ghi gì.")
            return 1
        conn = sqlite3.connect(str(db), timeout=15.0)
        try:
            so_duyet.ensure_so_duyet_schema(conn)
            kq = dang_bai_cong_cu.chot_tay(ws, conn, args.ma_bai, args.trang_thai, args.link)
        finally:
            conn.close()
        if not kq["ok"]:
            print("Chưa ghi: " + kq["ly_do"])
            return 1
        ban = kq["ma_bam"][:12]
        if kq["trang_thai"] == "go_khoi_lich":
            cau = f"Đã ghi: bài {kq['ma_bai']} (bản {ban}) đã gỡ khỏi lịch Facebook."
            cau += (
                " Bài hẹn giờ lại được ở lượt sau (khi không tạm dừng và còn cách giờ đăng ít nhất 30 phút)."
                if kq["con_chan"] is None
                else f" Bài vẫn bị chặn bởi dòng \"{kq['con_chan']}\" ghi sau đó."
            )
        elif kq["trang_thai"] == "da_hen":
            cau = f"Đã ghi: bài {kq['ma_bai']} (bản {ban}) đang có trong Đã lên lịch của Facebook; hệ thống không hẹn lại bài này."
        else:
            cau = f"Đã ghi lỗi cho bài {kq['ma_bai']} (bản {ban})."
        print(cau)
        return 0

    if args.cmd == "serve":
        import uvicorn

        from .webapp.server import create_app

        uvicorn.run(
            # Luôn khoá các đường duyệt của chủ bằng mã web đứng riêng (Task 7b): AI chạy curl không có mã này.
            create_app(
                office_root=root,
                seed_if_empty=True if args.seed_demo else None,
                chu_secret=ensure_standalone_token(),
                chu_secret_file=standalone_token_path(),
            ),
            host=args.host,
            port=args.port,
            log_level="info",
        )
        return 0

    if args.cmd == "backup-sync":
        store = _open_store(root, enable_neural=False)
        try:
            ensure_backup_schema(store.conn)
            ensure_github_sync_schema(store.conn)
            ops = OfficeOperationsEngine(store)
            slug = resolve_company_identity(root)["company_slug"]
            pending_cnt = int(
                store.conn.execute(
                    "SELECT COUNT(*) FROM backup_snapshots WHERE company_slug = ? AND sync_status IN ('local_only', 'failed_retry')",
                    (slug,),
                ).fetchone()[0]
            )
            created_snap: dict[str, Any] | None = None
            if args.create or pending_cnt == 0:
                created_snap = create_company_backup_snapshot(store, ops)
            sync_res = sync_pending_backups_to_hub(store, company_slug=slug)
            # force: gói đầy đủ (có office_brain.db) làm mới mỗi lần, kể cả khi các tệp chữ không đổi.
            gh_res = sync_company_to_github(store, ops, company_slug=slug, include_release_zip=True, force=True,
                                            ghi_de_ban_cu=bool(args.ghi_de_ban_cu))
        except (ValueError, OSError) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        finally:
            store.close()
        overall_ok = bool(sync_res.get("ok")) and bool(gh_res.get("ok"))
        _emit_json({**sync_res, "ok": overall_ok, "github_sync": gh_res, "created_snapshot": created_snap})
        return 0 if overall_ok else 1

    if args.cmd == "restore-github":
        # Mã Token đi qua biến môi trường thì không nằm trên dòng lệnh (KHOI-PHUC-BO-NHO.cmd dùng cách này).
        args.token = args.token or os.environ.get("AI_OFFICE_RESTORE_TOKEN", "")
        if args.xem_truoc:
            from .github_backup import xem_ban_tren_github
            from .workspace_manager import load_company_secrets

            try:
                tok = args.token or load_company_secrets(resolve_company_identity(root)["company_slug"]).get(
                    "AI_OFFICE_GITHUB_TOKEN", ""
                )
                _emit_json(xem_ban_tren_github(github_repo=args.repo, github_token=tok, github_branch=args.branch))
            except (ValueError, OSError) as exc:
                _emit_json({"ok": False, "error": str(exc)})
                return 1
            return 0
        try:
            res = restore_company_from_github(
                root,
                github_repo=args.repo,
                github_token=args.token or None,
                github_branch=args.branch,
            )
        except (ValueError, OSError, RuntimeError, sqlite3.Error) as exc:
            _emit_json({"ok": False, "error": str(exc)})
            return 1
        _emit_json(res)
        return 0 if res.get("ok") else 1

    if args.cmd in ("tunnel", "tunnel-url"):
        action = "url" if args.cmd == "tunnel-url" else args.action
        if action == "giu":
            from . import tu_xa

            return tu_xa.giu_tunnel()
        if action == "run":
            if sys.stdout is None or sys.stderr is None:
                # pythonw (task AI-Office-Tunnel) has no console: keep cloudflared's lines in a log.
                # The tokenized link is printed only to a terminal, never to this file.
                from .workspace_manager import resolve_registry_dir

                log_dir = resolve_registry_dir() / "logs"
                log_dir.mkdir(parents=True, exist_ok=True)
                log_fh = open(log_dir / "tunnel.log", "a", encoding="utf-8", buffering=1)  # noqa: SIM115
                sys.stdout = log_fh
                sys.stderr = log_fh
            return run_tunnel_supervisor(
                mode_arg=args.mode,
                upstream_url=args.upstream,
                cloudflared_bin=args.cloudflared_bin,
                notify=not args.no_notify,
                print_token_url=True if args.print_token else None,
            )

        status = get_tunnel_status(cloudflared_bin=getattr(args, "cloudflared_bin", "cloudflared"))
        if action == "status":
            _emit_json(status)
            return 0 if status["ok"] else 1

        if action == "url":
            if getattr(args, "json", False):
                _emit_json(status)
                return 0 if status["privileged_url"] else 1
            if status["privileged_url"]:
                print(status["privileged_url"])
                return 0
            sys.stderr.write(
                "[AI Office Tunnel] Hiện chưa có Cloudflare Tunnel nào đang chạy.\n"
                "  • Bật dịch vụ nền 24/7:  sudo systemctl start ai-office-tunnel\n"
                "  • Hoặc chạy thử ngay:    make tunnel-quick\n"
                "  • Cấu hình tên miền/bot: sudo bash deploy/vps/zero-trust/setup-cloudflare-tunnel.sh\n"
            )
            return 1

        if action == "notify":
            if not status["privileged_url"] or not status["public_url"] or not status["hostname"]:
                sys.stderr.write(
                    "[AI Office Tunnel] Chưa có URL Cloudflare Tunnel đang hoạt động để gửi thông báo.\n"
                )
                return 1
            res = notify_ceo_tunnel_url(
                privileged_url=status["privileged_url"],
                public_url=status["public_url"],
                mode=status["mode"],
                hostname=status["hostname"],
                sepay_webhook_url=status["sepay_webhook_url"] or "",
                env=merged_tunnel_env(),
            )
            _emit_json(res)
            return 0 if res["ok"] else 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
