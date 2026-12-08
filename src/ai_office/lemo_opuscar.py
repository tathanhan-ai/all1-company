"""
Kỹ năng phim phong cách Lemo-Opuscar, cài theo yêu cầu của từng doanh nghiệp (`ai_office.lemo_opuscar`)
=====================================================================================================
VanPhongAI KHÔNG mang theo tài liệu hay skill của Lemo-Opuscar (tài liệu theo CC BY-NC 4.0). Khi chủ doanh nghiệp
bấm cài trên web và đồng ý điều khoản của LemoLab, máy tải thẳng từ kho gốc của LemoLab, đúng commit đã ghim, rồi:

1. Thư viện (sparse clone giống `setup.sh` của họ: hướng dẫn, `core/`, mọi `STYLE.md`, bỏ nguồn phim mẫu và ảnh lớn)
   đặt ở `%USERPROFILE%\\lemo-opuscar` (chỗ mặc định skill của họ tìm). Không đặt cờ `lemo.managed`, nên `setup.sh`
   dùng nguyên bản đã ghim, không tự cập nhật từ mạng.
2. Chép nguyên văn `plugin/skills/lemo-opuscar/` vào `.claude/skills/lemo-opuscar/` của chính công ty, thêm `NOTICE.txt`.
3. Chạy `sh setup.sh deps` của họ: gói npm (`playwright-core`, `three`), trình duyệt không đầu, venv Python lõi.
4. Ghi lời đồng ý của chủ vào `quyet-dinh/` của công ty và trạng thái vào `<AI_OFFICE_HOME>/state/lemo-opuscar.json`.

Chạy từ máy chủ web (dịch vụ ngoài Claude Desktop) để thư mục mới không rơi vào kho ảo hoá MSIX.
"""

from __future__ import annotations

import datetime as dt
import json
import os
import shutil
import subprocess
import threading
from pathlib import Path
from typing import Any, Callable

from .text_vn import nfc

REPO_URL = "https://github.com/lemomo-ai/lemo-opuscar.git"
PIN_COMMIT = "439b98af08b04400f8fd8a8dd19cd773c0c96532"
SKILL_NAME = "lemo-opuscar"
# Cùng mẫu sparse với setup.sh của họ: mọi thứ ở gốc, bỏ nguồn phim mẫu, trang trưng bày, ảnh README, ảnh bìa.
SPARSE_PATTERNS: tuple[str, ...] = (
    "/*",
    "!/styles/*/demo/",
    "!/styleboard/",
    "!/docs/readme/",
    "!/docs/cover.jpg",
    "!/styles/*/poster.jpg",
)
NOTICE_TEXT = (
    "Lemo-Opuscar by Lemomo (LemoLab), https://github.com/lemomo-ai/lemo-opuscar\n"
    "Docs: CC BY-NC 4.0 - https://creativecommons.org/licenses/by-nc/4.0/\n"
    "Code: MIT. Full terms: LICENSE and LICENSES/ in the library folder.\n"
    "Installed by the business itself, downloaded from the LemoLab repository, under the additional permission\n"
    "for the docs (LICENSE, 'ADDITIONAL PERMISSION FOR THE DOCS'), to make its own films.\n"
    "Memphis Diorama by EianLu, in Lemo-Opuscar by Lemomo (LemoLab).\n"
    "Crayon World 3D by 2nd1st, in Lemo-Opuscar by Lemomo (LemoLab).\n"
)
DIEU_KHOAN = (
    "Lemo-Opuscar là bộ phong cách phim của LemoLab (không thuộc VanPhongAI). Tài liệu và skill theo giấy phép "
    "CC BY-NC 4.0, code theo MIT. LemoLab cho phép doanh nghiệp đọc, làm theo, chép và sửa tài liệu để làm phim "
    "của chính mình, kể cả phim thương mại. Không được bán hay đưa tài liệu vào sản phẩm khác. Máy sẽ tải từ "
    "github.com/lemomo-ai/lemo-opuscar, cài gói npm, trình duyệt không đầu và Python (khoảng 500 MB)."
)

_lock = threading.Lock()
_job: dict[str, Any] = {}


# ---------------------------------------------------------------------------
# Đường dẫn
# ---------------------------------------------------------------------------


def _profile() -> Path:
    raw = os.environ.get("USERPROFILE", "").strip()
    return Path(raw) if raw else Path.home()


def ai_office_home() -> Path:
    """Thư mục công cụ của bộ cài. Biến tiến trình có thể cũ (Claude Desktop giữ giá trị lúc mở app): chỉ nhận chỗ có `tools/`."""
    for raw in (os.environ.get("AI_OFFICE_HOME", ""), str(_profile() / ".ai-office")):
        raw = raw.strip()
        if raw and (Path(raw) / "tools").is_dir():
            return Path(raw)
    return _profile() / ".ai-office"


def library_dir() -> Path:
    raw = os.environ.get("LEMO_OPUSCAR_HOME", "").strip()
    return Path(raw) if raw else _profile() / "lemo-opuscar"


def _state_file() -> Path:
    return ai_office_home() / "state" / "lemo-opuscar.json"


def _log_file() -> Path:
    return ai_office_home() / "logs" / "lemo-opuscar.log"


def _find_exe(names: tuple[str, ...], extra_dirs: list[Path]) -> str | None:
    for d in extra_dirs:
        for n in names:
            p = d / n
            if p.is_file():
                return str(p)
    for n in names:
        found = shutil.which(n)
        if found:
            return found
    return None


def _git_dirs() -> list[Path]:
    home = ai_office_home()
    dirs = [home / "tools" / "git" / "cmd", home / "tools" / "git" / "bin", home / "tools" / "git" / "usr" / "bin"]
    for base in (os.environ.get("ProgramFiles", r"C:\Program Files"), os.environ.get("ProgramFiles(x86)", "")):
        if base:
            dirs += [Path(base) / "Git" / "cmd", Path(base) / "Git" / "bin", Path(base) / "Git" / "usr" / "bin"]
    return dirs


def tool_env() -> dict[str, Any]:
    """Tìm git, sh, node/npm, uv, ffmpeg và dựng PATH cho các lệnh cài, dựng (không phụ thuộc PATH cũ của tiến trình)."""
    home = ai_office_home()
    tools = home / "tools"
    git = _find_exe(("git.exe", "git"), _git_dirs())
    sh = _find_exe(("sh.exe", "sh", "bash.exe", "bash"), [Path(p) for p in (
        str(Path(git).parent.parent / "bin") if git else "",
        str(Path(git).parent.parent / "usr" / "bin") if git else "",
    ) if p] + _git_dirs())
    node = _find_exe(("node.exe", "node"), [tools / "node"])
    npm = _find_exe(("npm.cmd", "npm"), [tools / "node"])
    uv = _find_exe(("uv.exe", "uv"), [tools / "uv"])
    ffmpeg = _find_exe(("ffmpeg.exe", "ffmpeg"), [tools / "ffmpeg" / "bin"])
    path_dirs = [str(Path(x).parent) for x in (git, sh, node, npm, uv, ffmpeg) if x]
    seen: list[str] = []
    for d in path_dirs + os.environ.get("PATH", "").split(os.pathsep):
        if d and d not in seen:
            seen.append(d)
    env = dict(os.environ)
    env["PATH"] = os.pathsep.join(seen)
    env["LEMO_OPUSCAR_HOME"] = str(library_dir())
    env["PYTHONUTF8"] = "1"
    env["PYTHONIOENCODING"] = "utf-8"
    # Không đặt MSYS_NO_PATHCONV cho cả tiến trình: setup.sh cần Git Bash đổi /c/... sang C:/ cho uv, pip.
    env.pop("MSYS_NO_PATHCONV", None)
    return {"git": git, "sh": sh, "node": node, "npm": npm, "uv": uv, "ffmpeg": ffmpeg, "env": env}


# ---------------------------------------------------------------------------
# Trạng thái
# ---------------------------------------------------------------------------


def _git_head(lib: Path, git: str | None) -> str | None:
    if not git or not (lib / ".git").exists():
        return None
    try:
        r = subprocess.run([git, "-C", str(lib), "rev-parse", "HEAD"], capture_output=True, text=True, timeout=30)
        return r.stdout.strip() or None if r.returncode == 0 else None
    except (OSError, subprocess.SubprocessError):
        return None


def _read_state() -> dict[str, Any]:
    try:
        return json.loads(_state_file().read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


def _write_state(data: dict[str, Any]) -> None:
    f = _state_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def status(workspace_root: Path | str) -> dict[str, Any]:
    ws = Path(workspace_root).expanduser().resolve()
    lib = library_dir()
    t = tool_env()
    skill = ws / ".claude" / "skills" / SKILL_NAME / "SKILL.md"
    head = _git_head(lib, t["git"])
    node_ok = (lib / "node_modules" / ".lemo-ok").is_file()
    py_ok = (lib / ".venv" / ".lemo-core").is_file()
    with _lock:
        job = dict(_job)
    if not job:
        saved = _read_state()
        job = saved.get("viec") or {}
    # Việc cài của công ty khác (thư viện dùng chung cả máy, skill thì theo từng công ty) không hiện ở đây.
    if job.get("cong_ty") and job.get("cong_ty") != nfc(str(ws)):
        job = {}
    return {
        "ok": True,
        "dieu_khoan": DIEU_KHOAN,
        "nguon": REPO_URL,
        "commit_ghim": PIN_COMMIT,
        "thu_vien": nfc(str(lib)),
        "thu_vien_co": (lib / "core" / "render").is_dir(),
        "thu_vien_commit": head,
        "skill_cong_ty": skill.is_file(),
        "goi_node": node_ok,
        "goi_python": py_ok,
        "san_sang": skill.is_file() and node_ok and py_ok and (lib / "core" / "render").is_dir(),
        "cong_cu": {k: bool(t[k]) for k in ("git", "sh", "node", "npm", "uv", "ffmpeg")},
        "viec": job,
    }


# ---------------------------------------------------------------------------
# Cài
# ---------------------------------------------------------------------------


def _log(msg: str) -> None:
    f = _log_file()
    f.parent.mkdir(parents=True, exist_ok=True)
    with f.open("a", encoding="utf-8") as fh:
        fh.write(f"{dt.datetime.now().isoformat(timespec='seconds')} {msg}\n")
    with _lock:
        if _job:
            _job.setdefault("nhat_ky", []).append(msg)
            _job["nhat_ky"] = _job["nhat_ky"][-40:]


def _run(cmd: list[str], *, cwd: Path | None, env: dict[str, str], timeout: int) -> None:
    _log("$ " + " ".join(cmd))
    r = subprocess.run(cmd, cwd=str(cwd) if cwd else None, env=env, capture_output=True, text=True,
                       encoding="utf-8", errors="replace", timeout=timeout)
    for line in ((r.stdout or "") + (r.stderr or "")).splitlines()[-15:]:
        if line.strip():
            _log("  " + line.strip()[:300])
    if r.returncode != 0:
        raise RuntimeError(f"lệnh trả mã {r.returncode}: {' '.join(cmd[:4])}")


def _clone_pinned(lib: Path, git: str, env: dict[str, str]) -> None:
    """Thư viện đúng commit đã ghim. Git tự kiểm mã băm của từng đối tượng tải về."""
    g = [git, "-c", "core.autocrlf=false"]
    if (lib / ".git").exists():
        if (lib / "AGENTS.md").is_file() and (lib / "core" / "render").is_dir() and _git_head(lib, git) == PIN_COMMIT:
            _log(f"thư viện đã ở đúng commit {PIN_COMMIT[:7]}")
            return
        managed = subprocess.run([git, "-C", str(lib), "config", "--get", "lemo.managed"], capture_output=True, text=True)
        if managed.stdout.strip() == "true":
            raise RuntimeError(f"{lib} là bản clone tự cập nhật do skill tự tạo; đổi tên thư mục đó rồi cài lại")
        _run(g + ["-C", str(lib), "fetch", "--quiet", "--depth", "1", "--filter=blob:none", "origin", PIN_COMMIT], cwd=lib, env=env, timeout=900)
        _run(g + ["-C", str(lib), "checkout", "--quiet", "--detach", "FETCH_HEAD"], cwd=lib, env=env, timeout=900)
    else:
        if lib.exists() and any(lib.iterdir()):
            raise RuntimeError(f"{lib} đã có và không phải thư viện Lemo-Opuscar")
        lib.mkdir(parents=True, exist_ok=True)
        _run(g + ["init", "--quiet", str(lib)], cwd=lib, env=env, timeout=60)
        _run(g + ["-C", str(lib), "remote", "add", "origin", REPO_URL], cwd=lib, env=env, timeout=60)
        _run(g + ["-C", str(lib), "sparse-checkout", "set", "--no-cone", *SPARSE_PATTERNS], cwd=lib, env=env, timeout=60)
        _run(g + ["-C", str(lib), "fetch", "--quiet", "--depth", "1", "--filter=blob:none", "origin", PIN_COMMIT], cwd=lib, env=env, timeout=1800)
        _run(g + ["-C", str(lib), "checkout", "--quiet", "--detach", "FETCH_HEAD"], cwd=lib, env=env, timeout=1800)
    head = _git_head(lib, git)
    if head != PIN_COMMIT:
        raise RuntimeError(f"thư viện ở commit {head}, không phải {PIN_COMMIT}")
    if not (lib / "plugin" / "skills" / SKILL_NAME / "SKILL.md").is_file():
        raise RuntimeError("thư viện thiếu plugin/skills/lemo-opuscar/SKILL.md")


def _install_skill(ws: Path, lib: Path) -> Path:
    src = lib / "plugin" / "skills" / SKILL_NAME
    dst = ws / ".claude" / "skills" / SKILL_NAME
    if dst.exists():
        shutil.rmtree(dst)
    shutil.copytree(src, dst)
    notice = NOTICE_TEXT + f"Changes: none (verbatim). Source commit: {PIN_COMMIT}\n"
    (dst / "NOTICE.txt").write_text(notice, encoding="utf-8", newline="\n")
    _log(f"đã chép skill vào {dst}")
    return dst


def _record_consent(ws: Path, nguoi: str, now: dt.datetime) -> Path:
    qd = ws / "quyet-dinh"
    qd.mkdir(parents=True, exist_ok=True)
    f = qd / f"{now:%y%m%d}-cai-lemo-opuscar.md"
    f.write_text(
        "# Cài kỹ năng phim phong cách Lemo-Opuscar\n\n"
        f"- Thời điểm: {now.isoformat(timespec='seconds')}\n"
        f"- Người đồng ý: {nfc(nguoi) or 'chủ doanh nghiệp (bấm trên web)'}\n"
        f"- Nguồn: {REPO_URL}, commit `{PIN_COMMIT}`\n"
        f"- Điều khoản đã hiện cho chủ: {DIEU_KHOAN}\n"
        "- Phạm vi: chỉ để công ty làm phim của chính mình. Không bán, không đưa tài liệu vào sản phẩm khác.\n",
        encoding="utf-8",
        newline="\n",
    )
    return f


def install(workspace_root: Path | str, *, dong_y: bool, nguoi: str = "",
            deps: bool = True, on_step: Callable[[str], None] | None = None) -> dict[str, Any]:
    """Cài (chạy đồng bộ). Chỉ chạy khi chủ đã đồng ý điều khoản (`dong_y=True`)."""
    if dong_y is not True:
        raise PermissionError("chủ doanh nghiệp chưa đồng ý điều khoản của LemoLab")
    ws = Path(workspace_root).expanduser().resolve()
    if not (ws / "company.json").is_file():
        raise FileNotFoundError(f"{ws} không phải thư mục công ty (thiếu company.json)")
    t = tool_env()
    for k in ("git", "sh") + (("node", "npm") if deps else ()):
        if not t[k]:
            raise RuntimeError(f"máy thiếu {k}: cài Git for Windows (đi kèm Claude Code) và phần node của bộ cài VanPhongAI")
    now = dt.datetime.now()
    lib = library_dir()
    steps: list[tuple[str, Callable[[], Any]]] = [
        ("tải thư viện", lambda: _clone_pinned(lib, t["git"], t["env"])),
        ("chép skill vào công ty", lambda: _install_skill(ws, lib)),
    ]
    if deps:
        setup = str(lib / "plugin" / "skills" / SKILL_NAME / "scripts" / "setup.sh")
        steps.append(("cài gói npm, trình duyệt, Python", lambda: _run([t["sh"], setup, "deps"], cwd=lib, env=t["env"], timeout=3600)))
        steps.append(("kiểm thư viện", lambda: _run([t["sh"], setup], cwd=lib, env=t["env"], timeout=600)))
    for name, fn in steps:
        if on_step:
            on_step(name)
        _log(f"== {name}")
        fn()
    qd = _record_consent(ws, nguoi, now)
    res = status(ws)
    res["quyet_dinh"] = nfc(str(qd))
    return res


def start_install(workspace_root: Path | str, *, dong_y: bool, nguoi: str = "") -> dict[str, Any]:
    """Cài trong luồng nền (cho web). Trả trạng thái việc; gọi `status` để theo dõi."""
    if dong_y is not True:
        raise PermissionError("chủ doanh nghiệp chưa đồng ý điều khoản của LemoLab")
    ws = Path(workspace_root).expanduser().resolve()
    if not (ws / "company.json").is_file():
        raise FileNotFoundError(f"{ws} không phải thư mục công ty (thiếu company.json)")
    with _lock:
        if _job.get("trang_thai") == "dang_cai":
            return dict(_job)
        _job.clear()
        _job.update({"trang_thai": "dang_cai", "buoc": "bắt đầu", "bat_dau": dt.datetime.now().isoformat(timespec="seconds"),
                     "cong_ty": nfc(str(ws)), "nhat_ky": []})

    def _step(name: str) -> None:
        with _lock:
            _job["buoc"] = name

    def _worker() -> None:
        try:
            install(ws, dong_y=True, nguoi=nguoi, on_step=_step)
            with _lock:
                _job.update({"trang_thai": "xong", "buoc": "xong"})
        except Exception as exc:  # noqa: BLE001 - mọi lỗi đều báo lên web
            _log(f"LỖI: {exc}")
            with _lock:
                _job.update({"trang_thai": "loi", "loi": str(exc)})
        finally:
            with _lock:
                _job["ket_thuc"] = dt.datetime.now().isoformat(timespec="seconds")
                snapshot = dict(_job)
            _write_state({"viec": snapshot})

    threading.Thread(target=_worker, name="lemo-opuscar-install", daemon=True).start()
    with _lock:
        return dict(_job)
