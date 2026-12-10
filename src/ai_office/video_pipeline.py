"""
Autovideo Pipeline Python Bridge (`ai_office.video_pipeline`)
=============================================================
Safe cross-platform wrapper around the vendored `templates/skills/autovideo/`
scripts and `remotion-kit/kit/` template:

- Isolated Python resolution (`AI_OFFICE_VIDEO_PYTHON` -> `ALL1_PYTHON` -> `.venv` -> `sys.executable`)
- Strict script allowlist & containment checks (blocks traversal, `_*.py` private helpers, `mo_chrome.py`)
- Forced UTF-8 subprocess environment (`PYTHONUTF8=1`, `PYTHONIOENCODING=utf-8`) for Windows Unicode paths
- Immutable Remotion project scaffolding (`kit/` copied into `<workspace>/campaigns/<slug>/remotion/`)
- One heavy render at a time per machine: scripts in `KICH_BAN_NANG` wait for the machine-wide video lock
  (`khoa_video.giu_luot`) before their timeout starts (low-spec VPS, brief lan-luot 10/12/2026)
"""

from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any

from . import khoa_video
from .text_vn import nfc

ENGINE_ROOT = Path(__file__).resolve().parents[2]

_SCRIPT_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_]*\.py$")
_CAMPAIGN_SLUG_RE = re.compile(r"^[a-z0-9][a-z0-9_-]{0,63}$")
_RESOLUTION_RE = re.compile(r"^\d+[xX]\d+$")
_DISALLOWED_SCRIPTS: frozenset[str] = frozenset({"mo_chrome.py"})

# Scripts that encode or analyse a whole video on the CPU: they wait for the machine-wide video lock, so several
# films are rendered one after another instead of at once. Left out on purpose: `tao_giong.py`,
# `xem_video_gemini.py` (network calls), `kiem_ban_giao.py` (one decode pass of a short finished clip; locking it
# would also make an MCP `video_qa_delivery` call wait behind another film's render), `kiem_moi_truong.py`
# (its `--thu` sample is 3 seconds), and the quick checks (`to_khung`, `do_mau`, `cat_shot`, `kiem_tieng`,
# `kiem_nhan_dang`, `kiem_prompt_anh`, `khop_phu_de`, `soan_nhac`, `soan_sfx`, `tim_sfx`).
KICH_BAN_NANG: frozenset[str] = frozenset(
    {
        "dung_khung_doc.py",  # libx264 render (and two-pass ban-dang.mp4)
        "dung_clip.py",  # cut, rescale and join many clips into master.mp4
        "ghep_cuoi.py",  # final mux with overlays and audio mix
        "che_goc_logo.py",  # crop/zoom re-encode
        "chuan_am.py",  # two-pass loudnorm, may re-encode the picture
        "moc_tu.py",  # faster-whisper on the CPU
        "kiem_chu_mat.py",  # face detection on every frame
    }
)


def resolve_engine_root(
    workspace_root: Path | str | None = None,
    explicit_engine_root: Path | str | None = None,
) -> Path:
    """Resolve the VanPhongAI engine root containing `templates/skills/autovideo/`."""
    if explicit_engine_root is not None:
        return Path(explicit_engine_root).expanduser().resolve()
    if workspace_root is not None:
        cfg_path = Path(workspace_root).expanduser().resolve() / "company.json"
        if cfg_path.is_file():
            try:
                cfg = json.loads(cfg_path.read_text(encoding="utf-8-sig"))
                if isinstance(cfg, dict):
                    raw_eng = cfg.get("engine_root")
                    if isinstance(raw_eng, str) and raw_eng.strip():
                        cand = Path(raw_eng).expanduser().resolve()
                        if (cand / "templates" / "skills" / "autovideo").is_dir():
                            return cand
            except (OSError, ValueError):
                pass
    return ENGINE_ROOT


def _is_symlink_or_junction(p: Path) -> bool:
    return p.is_symlink() or (hasattr(os.path, "isjunction") and os.path.isjunction(p))


def _resolve_existing_executable(raw: str) -> str | None:
    cleaned = raw.strip()
    if not cleaned:
        return None
    cand = Path(cleaned).expanduser()
    if cand.is_file():
        return os.path.abspath(str(cand))
    found = shutil.which(cleaned)
    if found and Path(found).is_file():
        return os.path.abspath(str(found))
    return None


def resolve_video_python(engine_root: Path | str | None = None) -> str:
    """
    Resolve the Python interpreter for autovideo scripts in strict priority order:
    1. `AI_OFFICE_VIDEO_PYTHON` (if set and executable/file exists)
    2. `ALL1_PYTHON` (if set and executable/file exists)
    3. `<engine_root>/.venv/Scripts/python.exe` (Windows) or `<engine_root>/.venv/bin/python` (POSIX)
    4. `sys.executable`
    """
    for env_var in ("AI_OFFICE_VIDEO_PYTHON", "ALL1_PYTHON"):
        resolved = _resolve_existing_executable(os.environ.get(env_var, ""))
        if resolved is not None:
            return resolved

    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    venv_py = eng / ".venv" / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    if venv_py.is_file():
        return os.path.abspath(str(venv_py))

    return sys.executable


def _autovideo_root(engine_root: Path | str | None = None) -> Path:
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    return (eng / "templates" / "skills" / "autovideo").resolve()


def _validate_script_path(script_name: str, engine_root: Path) -> Path:
    if not isinstance(script_name, str) or not script_name:
        raise ValueError("Invalid autovideo script name: must be a non-empty .py filename")
    if "/" in script_name or "\\" in script_name or ".." in script_name:
        raise ValueError(f"Path traversal or separator forbidden in script name: {script_name!r}")
    if not _SCRIPT_NAME_RE.fullmatch(script_name):
        raise ValueError(
            f"Disallowed autovideo script name {script_name!r}; "
            "expected lowercase public .py filename without leading underscore."
        )
    if script_name in _DISALLOWED_SCRIPTS:
        raise ValueError(f"Disallowed autovideo script: {script_name!r}")

    scripts_dir = (_autovideo_root(engine_root) / "scripts").resolve()
    candidate = scripts_dir / script_name
    if candidate.is_symlink() or _is_symlink_or_junction(candidate):
        raise ValueError(f"Autovideo script cannot be a symlink or junction: {script_name!r}")
    resolved = candidate.resolve()
    if (
        not resolved.is_relative_to(scripts_dir)
        or resolved.parent != scripts_dir
        or resolved.name != script_name
    ):
        raise ValueError(f"Autovideo script escapes scripts directory: {script_name!r}")
    if not resolved.is_file():
        raise FileNotFoundError(f"Autovideo script not found: {resolved}")
    return resolved


def _coerce_text(data: str | bytes | None) -> str:
    if data is None:
        return ""
    if isinstance(data, bytes):
        return nfc(data.decode("utf-8", errors="replace"))
    return nfc(data)


TRAN_MAC_DINH_GIAY = 120
# Script gọi mạng hay chạy lâu cần trần dài hơn 120 giây: `tao_giong.py` tự thử lại lỗi mạng của edge-tts (chờ 5, 15,
# 45 giây, cả lượt trong 840 giây); `moc_tu.py` lần đầu tải mô hình whisper (~1,6 GB); `xem_video_gemini.py` tải video
# lên Gemini và chờ khi quá tải. `khop_phu_de.py` chỉ tính trên tệp, giữ trần mặc định.
TRAN_THEO_SCRIPT: dict[str, int] = {
    "tao_giong.py": 900,
    "moc_tu.py": 900,
    "xem_video_gemini.py": 900,
}


def tran_cua_script(script_name: str) -> int:
    """Trần thời gian (giây) mặc định cho `video run` một script."""
    return TRAN_THEO_SCRIPT.get(str(script_name or "").strip(), TRAN_MAC_DINH_GIAY)


def run_autovideo_script(
    script_name: str,
    extra_args: list[str] | None = None,
    *,
    cwd: Path | str | None = None,
    engine_root: Path | str | None = None,
    timeout_sec: int | None = None,
    giu_luot_video: bool | None = None,
) -> dict[str, Any]:
    """Run an allowlisted public script directly inside `templates/skills/autovideo/scripts/`.

    `timeout_sec` None: trần theo script (`tran_cua_script`).
    `giu_luot_video` (default: script in `KICH_BAN_NANG`) waits for the machine-wide video lock first; the wait
    is not part of `timeout_sec`, which starts only once the lock is held. Waiting longer than the lock's limit
    raises `khoa_video.HetGioChoLuot` (a `TimeoutError`) without running the script.
    """
    if timeout_sec is None:
        timeout_sec = tran_cua_script(script_name)
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    script_path = _validate_script_path(script_name, eng)
    py = resolve_video_python(eng)
    if giu_luot_video is None:
        giu_luot_video = script_name in KICH_BAN_NANG
    if not giu_luot_video:
        return _run_script_process(script_name, script_path, py, extra_args, cwd=cwd, timeout_sec=timeout_sec)
    mo_ta = " ".join(["ai-office video run", script_name, *(str(a) for a in (extra_args or []))])
    with khoa_video.giu_luot(mo_ta) as luot:
        res = _run_script_process(
            script_name, script_path, py, extra_args, cwd=cwd, timeout_sec=timeout_sec, giu_khoa=True
        )
    return {**res, "cho_luot_s": round(float(luot["cho_s"]), 1)}


def _run_script_process(
    script_name: str,
    script_path: Path,
    py: str,
    extra_args: list[str] | None,
    *,
    cwd: Path | str | None,
    timeout_sec: int,
    giu_khoa: bool = False,
) -> dict[str, Any]:

    env = dict(os.environ)
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    env["PYTHONUNBUFFERED"] = "1"
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    if giu_khoa:
        env = khoa_video.moi_truong_con(env)

    cmd = [py, "-B", str(script_path), *(str(a) for a in (extra_args or []))]
    run_cwd = str(Path(cwd).expanduser().resolve()) if cwd is not None else None

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            cwd=run_cwd,
            env=env,
            timeout=timeout_sec,
            check=False,
        )
        stdout = nfc(proc.stdout or "")
        stderr = nfc(proc.stderr or "")
        exit_code = int(proc.returncode)
    except subprocess.TimeoutExpired as exc:
        stdout = _coerce_text(exc.stdout)
        timeout_msg = f"Autovideo script {script_name!r} timed out after {timeout_sec}s."
        raw_err = _coerce_text(exc.stderr).strip()
        stderr = f"{raw_err}\n{timeout_msg}".strip() if raw_err else timeout_msg
        exit_code = 124

    out_s = stdout.strip()
    err_s = stderr.strip()
    if exit_code != 0 and out_s and err_s:
        output = f"{out_s}\n{err_s}"
    else:
        output = out_s or err_s
    return {
        "ok": exit_code == 0,
        "exit_code": exit_code,
        "script": script_name,
        "python": nfc(py),
        "stdout": stdout,
        "stderr": stderr,
        "output": output,
    }


def _read_optional_json(path: Path) -> Any:
    if not path.is_file():
        return None
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


CHECK_ENV_SCOPES: frozenset[str] = frozenset({"day-du", "khung-doc", "flow"})


def video_check_env(
    engine_root: Path | str | None = None,
    *,
    strict: bool = False,
    scope: str = "day-du",
    trial: bool = False,
) -> dict[str, Any]:
    """Run `kiem_moi_truong.py` to inspect Python, Node/Remotion, FFmpeg, OpenCV, Whisper & edge-tts.

    `scope="khung-doc"` checks only the vertical-video path of the `san-xuat` role (docs/26); `trial=True` also
    renders a 3-second sample and synthesises one sentence. `missing_parts` lists installer parts (cai-dat.ps1 -Phan)
    still missing, so the team reports `KẸT THIEU_CONG_CU` instead of handing install commands to the owner.
    """
    if scope not in CHECK_ENV_SCOPES:
        raise ValueError(f"Invalid scope {scope!r}; expected one of {sorted(CHECK_ENV_SCOPES)}.")
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    with tempfile.TemporaryDirectory(prefix="ai_office_venv_") as tmp_dir:
        json_out = Path(tmp_dir) / "env.json"
        extra_args = ["--json", str(json_out)]
        if strict:
            extra_args.append("--nghiem")
        if scope != "day-du":
            extra_args += ["--muc", scope]
        if trial:
            extra_args.append("--thu")
        res = run_autovideo_script(
            "kiem_moi_truong.py", extra_args, engine_root=eng, timeout_sec=600 if trial else 120
        )
        report = _read_optional_json(json_out)
    missing = report.get("phan_thieu") if isinstance(report, dict) else None
    return {
        **res,
        "strict": bool(strict),
        "scope": scope,
        "trial": bool(trial),
        "missing_parts": list(missing or []),
        "report": report,
    }


def _existing_file(raw: Path | str, label: str, suffixes: tuple[str, ...]) -> Path:
    p = Path(raw).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"{label} not found: {p}")
    if p.suffix.lower() not in suffixes:
        raise ValueError(f"{label} must be one of {', '.join(suffixes)}: {p}")
    return p


def video_build_vertical(
    guide_json: Path | str,
    out_dir: Path | str | None = None,
    *,
    draft: bool = False,
    upload_copy: bool = False,
    frames: int = 0,
    validate_only: bool = False,
    engine_root: Path | str | None = None,
    timeout_sec: int = 1800,
) -> dict[str, Any]:
    """Run `dung_khung_doc.py`: one FFmpeg render of a vertical video from `huong-dan-dung.json` (docs/26).

    Outputs land in `out_dir` (default: the JSON's folder): final.mp4 or nhap.mp4, ban-dang.mp4 (<= 9.5 MB) with
    `upload_copy`, khung/khung-NN.png with `frames`, and lenh-dung.txt (the exact FFmpeg command).
    """
    guide = _existing_file(guide_json, "Video guide JSON", (".json",))
    if isinstance(frames, bool) or not isinstance(frames, int) or not 0 <= frames <= 12:
        raise ValueError(f"Invalid frames {frames!r}; expected integer 0..12.")
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    with tempfile.TemporaryDirectory(prefix="ai_office_vbuild_") as tmp_dir:
        json_out = Path(tmp_dir) / "build.json"
        args: list[str] = [str(guide), "--json", str(json_out)]
        if validate_only:
            args.append("--kiem")
        else:
            out = Path(out_dir).expanduser().resolve() if out_dir is not None else guide.parent
            args += ["-o", str(out)]
            if draft:
                args.append("--nhap")
            if upload_copy:
                args.append("--ban-dang")
            if frames:
                args += ["--trich-khung", str(frames)]
        res = run_autovideo_script(
            "dung_khung_doc.py",
            args,
            cwd=guide.parent,
            engine_root=eng,
            timeout_sec=timeout_sec,
            giu_luot_video=not validate_only,  # `--kiem` only reads the JSON: no need to wait for a render
        )
        report = _read_optional_json(json_out)
    return {**res, "guide": nfc(str(guide)), "report": report}


def video_upload_copy(
    mp4_path: Path | str,
    out_dir: Path | str | None = None,
    *,
    frames: int = 0,
    engine_root: Path | str | None = None,
    timeout_sec: int = 1800,
) -> dict[str, Any]:
    """Run `dung_khung_doc.py --tu-mp4`: ban-dang.mp4 (<= 9.5 MB, two-pass) from a finished MP4 (e.g. a Lemo-Opuscar film)."""
    src = _existing_file(mp4_path, "Video", (".mp4", ".mov", ".mkv", ".webm"))
    if isinstance(frames, bool) or not isinstance(frames, int) or not 0 <= frames <= 12:
        raise ValueError(f"Invalid frames {frames!r}; expected integer 0..12.")
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    out = Path(out_dir).expanduser().resolve() if out_dir is not None else src.parent
    with tempfile.TemporaryDirectory(prefix="ai_office_vupload_") as tmp_dir:
        json_out = Path(tmp_dir) / "upload.json"
        args: list[str] = ["--tu-mp4", str(src), "-o", str(out), "--json", str(json_out)]
        if frames:
            args += ["--trich-khung", str(frames)]
        res = run_autovideo_script(
            "dung_khung_doc.py", args, cwd=src.parent, engine_root=eng, timeout_sec=timeout_sec, giu_luot_video=True
        )
        report = _read_optional_json(json_out)
    return {**res, "video": nfc(str(src)), "report": report}


def video_match_subtitles(
    subtitles_srt: Path | str,
    voice_json: Path | str,
    out_srt: Path | str,
    *,
    max_drift: float = 0.03,
    engine_root: Path | str | None = None,
) -> dict[str, Any]:
    """Run `khop_phu_de.py`: keep every character of the approved SRT, retime it to the real voice (giong.json)."""
    srt = _existing_file(subtitles_srt, "Subtitle file", (".srt",))
    voice = _existing_file(voice_json, "Voice timing JSON", (".json",))
    out = Path(out_srt).expanduser().resolve()
    if out.suffix.lower() != ".srt":
        raise ValueError(f"Output subtitle file must end with .srt: {out}")
    if isinstance(max_drift, bool) or not isinstance(max_drift, (int, float)) or not 0 < float(max_drift) <= 0.5:
        raise ValueError(f"Invalid max_drift {max_drift!r}; expected 0 < value <= 0.5.")
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    res = run_autovideo_script(
        "khop_phu_de.py",
        ["--phu-de", str(srt), "--giong", str(voice), "-o", str(out), "--lech-toi-da", str(float(max_drift))],
        cwd=srt.parent,
        engine_root=eng,
    )
    return {**res, "out_srt": nfc(str(out))}


def video_lint_prompt(
    prompt_file: Path | str,
    *,
    max_chars: int = 3700,
    strict: bool = False,
    engine_root: Path | str | None = None,
) -> dict[str, Any]:
    """Run `kiem_prompt_anh.py` on an image prompt file (safe with spaces & Vietnamese paths)."""
    if isinstance(max_chars, bool) or not isinstance(max_chars, int) or max_chars <= 0:
        raise ValueError(f"Invalid max_chars {max_chars!r}; expected positive integer.")

    p = Path(prompt_file).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Prompt file not found: {p}")

    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    with tempfile.TemporaryDirectory(prefix="ai_office_vlint_") as tmp_dir:
        json_out = Path(tmp_dir) / "lint.json"
        extra_args = [str(p), "--toi-da", str(max_chars)]
        if strict:
            extra_args.append("--nghiem")
        extra_args.extend(["-o", str(json_out)])

        res = run_autovideo_script(
            "kiem_prompt_anh.py",
            extra_args,
            cwd=p.parent,
            engine_root=eng,
        )
        raw_report = _read_optional_json(json_out)

    report: Any = None
    if isinstance(raw_report, dict):
        if str(p) in raw_report:
            report = raw_report[str(p)]
        elif len(raw_report) == 1:
            report = next(iter(raw_report.values()))
        else:
            report = raw_report

    return {
        "ok": res["ok"],
        "exit_code": res["exit_code"],
        "script": res["script"],
        "python": res["python"],
        "prompt_file": nfc(str(p)),
        "max_chars": max_chars,
        "strict": bool(strict),
        "output": res["output"],
        "stdout": res["stdout"],
        "stderr": res["stderr"],
        "report": report,
    }


def video_qa_delivery(
    mp4_path: Path | str,
    *,
    resolution: str = "1080x1920",
    fps: int | float = 24,
    check_correlation: bool = False,
    strict: bool = False,
    engine_root: Path | str | None = None,
) -> dict[str, Any]:
    """Run `kiem_ban_giao.py` technical QA on a deliverable MP4 file."""
    clean_resolution = str(resolution).strip() if resolution else ""
    if clean_resolution and not _RESOLUTION_RE.fullmatch(clean_resolution):
        raise ValueError(f"Invalid resolution {resolution!r}; expected WIDTHxHEIGHT (e.g. '1080x1920').")

    if isinstance(fps, bool):
        raise ValueError(f"Invalid fps {fps!r}; expected positive finite number.")
    try:
        fps_val = float(fps)
    except (TypeError, ValueError) as exc:
        raise ValueError(f"Invalid fps {fps!r}; expected positive finite number.") from exc
    if not math.isfinite(fps_val) or fps_val <= 0:
        raise ValueError(f"Invalid fps {fps!r}; expected positive finite number.")

    p = Path(mp4_path).expanduser().resolve()
    if not p.is_file():
        raise FileNotFoundError(f"Video file not found: {p}")

    fps_arg = str(int(fps_val) if isinstance(fps, int) else fps_val)
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    with tempfile.TemporaryDirectory(prefix="ai_office_vqa_") as tmp_dir:
        json_out = Path(tmp_dir) / "qa.json"
        extra_args = [str(p)]
        if clean_resolution:
            extra_args.extend(["--kich-thuoc", clean_resolution])
        extra_args.extend(["--fps", fps_arg])
        if check_correlation:
            extra_args.append("--tuong-quan")
        if strict:
            extra_args.append("--nghiem")
        extra_args.extend(["-o", str(json_out)])

        res = run_autovideo_script(
            "kiem_ban_giao.py",
            extra_args,
            cwd=p.parent,
            engine_root=eng,
            timeout_sec=300,
        )
        report = _read_optional_json(json_out)

    return {
        "ok": res["ok"],
        "exit_code": res["exit_code"],
        "script": res["script"],
        "python": res["python"],
        "mp4_path": nfc(str(p)),
        "resolution": clean_resolution,
        "fps": fps if isinstance(fps, int) else fps_val,
        "check_correlation": bool(check_correlation),
        "strict": bool(strict),
        "output": res["output"],
        "stdout": res["stdout"],
        "stderr": res["stderr"],
        "report": report,
    }


def init_remotion_project(
    workspace_root: Path | str,
    campaign_slug: str,
    *,
    engine_root: Path | str | None = None,
    overwrite: bool = False,
) -> dict[str, Any]:
    """
    Copy `templates/skills/autovideo/remotion-kit/kit/` cleanly into
    `<workspace_root>/campaigns/<campaign_slug>/remotion/` without mutating `kit/`.
    """
    if not isinstance(campaign_slug, str):
        raise ValueError(f"Invalid campaign slug {campaign_slug!r}; expected lowercase ASCII kebab/snake identifier.")
    clean_slug = nfc(campaign_slug).strip()
    if not _CAMPAIGN_SLUG_RE.fullmatch(clean_slug):
        raise ValueError(
            f"Invalid campaign slug {campaign_slug!r}; "
            "expected lowercase ASCII kebab/snake identifier (^[a-z0-9][a-z0-9_-]{0,63}$)."
        )

    ws = Path(workspace_root).expanduser().resolve()
    eng = Path(engine_root).expanduser().resolve() if engine_root is not None else ENGINE_ROOT
    src_kit = (_autovideo_root(eng) / "remotion-kit" / "kit").resolve()
    if not src_kit.is_dir():
        raise FileNotFoundError(f"Remotion template kit not found: {src_kit}")

    raw_campaigns = ws / "campaigns"
    raw_slug_dir = raw_campaigns / clean_slug
    raw_dest = raw_slug_dir / "remotion"

    for comp in (raw_campaigns, raw_slug_dir, raw_dest):
        if _is_symlink_or_junction(comp):
            raise ValueError(f"Symlink or junction forbidden in Remotion path: {comp}")

    dest = raw_dest.resolve()
    if (
        dest != raw_dest
        or dest == raw_campaigns
        or not dest.is_relative_to(raw_campaigns)
        or not dest.is_relative_to(ws)
    ):
        raise ValueError(f"Destination escapes workspace campaigns directory: {dest}")
    if dest == src_kit or dest.is_relative_to(src_kit) or src_kit.is_relative_to(dest):
        raise ValueError("Destination Remotion directory must not overlap template kit directory")

    if raw_dest.exists() or _is_symlink_or_junction(raw_dest):
        if _is_symlink_or_junction(raw_dest):
            raise ValueError(f"Symlink or junction forbidden at destination: {raw_dest}")
        if not overwrite:
            raise FileExistsError(
                f"Remotion project already exists at {raw_dest}; pass overwrite=True to replace."
            )
        if not raw_dest.is_dir():
            raise ValueError(f"Destination exists and is not a directory: {raw_dest}")
        shutil.rmtree(dest)

    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(
        src_kit,
        dest,
        ignore=shutil.ignore_patterns("__pycache__", "node_modules", "*.pyc"),
    )
    files_copied = sum(1 for item in dest.rglob("*") if item.is_file())
    return {
        "ok": True,
        "campaign_slug": clean_slug,
        "remotion_dir": nfc(str(dest)),
        "source_kit": nfc(str(src_kit)),
        "files_copied": files_copied,
    }
