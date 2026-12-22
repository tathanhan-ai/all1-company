"""docs/22: code, install and company data stay apart.

- CLI without --workspace never writes runtime data into an installed engine.
- cap-nhat.ps1 installs only from a release zip, keeps the old install, rolls back on failure.
- go-cai-dat.ps1 moves (never deletes) the install into a backup, keeps company data by default.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
VPS_DIR = REPO_ROOT / "deploy" / "windows-vps"
sys.path.insert(0, str(REPO_ROOT / "src"))

from ai_office import cli  # noqa: E402

windows_only = pytest.mark.skipif(sys.platform != "win32" or shutil.which("powershell") is None, reason="PowerShell 5.1")


def _write_registry(home: Path, ws: Path, slug: str = "cty-a", engine: Path | None = None) -> None:
    home.mkdir(parents=True, exist_ok=True)
    reg = {
        "engine_root": str(engine) if engine else None,
        "active_company": slug,
        "companies": {slug: {"slug": slug, "workspace_path": str(ws), "status": "active"}},
    }
    (home / "workspaces.json").write_text(json.dumps(reg), encoding="utf-8")


# ---------------------------------------------------------------------------
# CLI root resolution
# ---------------------------------------------------------------------------


def test_cli_root_uses_active_company_not_installed_engine(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    home = tmp_path / "home"
    engine = tmp_path / "VanPhongAI"
    ws = tmp_path / "CongTyAI" / "cty-a"
    engine.mkdir()
    ws.mkdir(parents=True)
    _write_registry(home, ws, engine=engine)
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    # The installer sets this user variable; before the fix it made the engine the company root.
    monkeypatch.setenv("AI_OFFICE_ENGINE_ROOT", str(engine))

    assert cli._resolve_root(None) == ws.resolve()

    # Explicit --workspace and AI_OFFICE_ROOT still win.
    other = tmp_path / "other"
    other.mkdir()
    assert cli._resolve_root(other) == other.resolve()
    monkeypatch.setenv("AI_OFFICE_ROOT", str(other))
    assert cli._resolve_root(None) == other.resolve()
    monkeypatch.delenv("AI_OFFICE_ROOT")

    # A dev checkout doubles as a demo company (it has ops/), so it keeps working as before.
    (engine / "ops").mkdir()
    assert cli._resolve_root(None) == engine.resolve()


def test_cli_root_falls_back_to_engine_without_active_company(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    engine = tmp_path / "VanPhongAI"
    engine.mkdir()
    monkeypatch.setenv("AI_OFFICE_ENGINE_ROOT", str(engine))
    # conftest gives an empty AI_OFFICE_HOME: no registry, so nothing better than the engine.
    assert cli._resolve_root(None) == engine.resolve()

    # Registered company whose folder is gone: do not invent it.
    home = tmp_path / "home"
    _write_registry(home, tmp_path / "missing")
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    assert cli._resolve_root(None) == engine.resolve()


# ---------------------------------------------------------------------------
# Fake install + release zip
# ---------------------------------------------------------------------------

STUB_OK = "﻿exit 0\n"
# Thay cho bộ cài thật (tải từ mạng): ghi lại lượt gọi, tạo thư viện web; THU_MAT_MANG=1 giả lập mất mạng.
STUB_CAI_DAT = """﻿param([string]$Phan, [string]$ThuMuc, [string]$EngineRoot, [switch]$KhongSuaPath)
Add-Content -LiteralPath (Join-Path $ThuMuc 'cai-dat.goi') "$Phan|$KhongSuaPath"
if ($env:THU_MAT_MANG -eq '1') { exit 1 }
if ($env:THU_TIEN_TRINH_CON -eq '1') { Start-Process -FilePath ping.exe -ArgumentList '-n 100 127.0.0.1' -WindowStyle Hidden }
if ($Phan -eq 'pixel-office') {
    $d = Join-Path $EngineRoot 'pixel-office\\node_modules\\fastify'
    New-Item -ItemType Directory -Force -Path $d | Out-Null
    Set-Content -LiteralPath (Join-Path $d 'index.js') 'module.exports = 2'
}
exit 0
"""


def _make_engine(root: Path, version: str, *, node_deps: dict[str, str] | None = None, node_modules: bool = True,
                 extra_deps: str = "") -> Path:
    (root / "src" / "ai_office").mkdir(parents=True)
    (root / "src" / "ai_office" / "cli.py").write_text(f"VERSION = {version!r}\n", encoding="utf-8")
    (root / "pyproject.toml").write_text(
        f'[project]\nname = "vn-ai-office"\nversion = "{version}"\ndependencies = ["fastapi"{extra_deps}]\n',
        encoding="utf-8",
    )
    vps = root / "deploy" / "windows-vps"
    vps.mkdir(parents=True)
    shutil.copy2(VPS_DIR / "cap-nhat.ps1", vps / "cap-nhat.ps1")
    shutil.copy2(VPS_DIR / "cap-nhat-nhanh.ps1", vps / "cap-nhat-nhanh.ps1")
    shutil.copy2(REPO_ROOT / "CAP-NHAT.cmd", root / "CAP-NHAT.cmd")
    shutil.copy2(VPS_DIR / "_common.ps1", vps / "_common.ps1")
    (vps / "start-office.ps1").write_text(STUB_OK, encoding="utf-8")
    (vps / "stop-office.ps1").write_text(STUB_OK, encoding="utf-8")
    (vps / "cai-dat.ps1").write_text(STUB_CAI_DAT, encoding="utf-8")
    px = root / "pixel-office"
    (px / "dist" / "webview").mkdir(parents=True)
    (px / "dist" / "cli.js").write_text(f"// {version}\n", encoding="utf-8")
    (px / "dist" / "webview" / "index.html").write_text("<html></html>\n", encoding="utf-8")
    deps = node_deps if node_deps is not None else {"fastify": "^5.0.0"}
    (px / "package.json").write_text(json.dumps({"name": "pixel-agents", "dependencies": deps}), encoding="utf-8")
    if node_modules:
        (px / "node_modules" / "fastify").mkdir(parents=True)
        (px / "node_modules" / "fastify" / "index.js").write_text("module.exports = 1\n", encoding="utf-8")
    (root / "vanphong-ai-plugin.zip").write_bytes(f"plugin {version}".encode())
    return root


def _make_release(tmp: Path, version: str, *, drop: str = "", top: str = "", **kw) -> Path:
    top_dir = top or f"VanPhongAI-v{version}"
    src = _make_engine(tmp / "build" / version / top_dir, version, node_modules=False, **kw)
    out = tmp / "dist" / f"VanPhongAI-v{version}.zip"
    out.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(out, "w") as zf:
        for f in sorted(src.rglob("*")):
            if f.is_file():
                rel = f.relative_to(src).as_posix()
                if rel == drop:
                    continue
                zf.write(f, f"{top_dir}/{rel}")
    digest = hashlib.sha256(out.read_bytes()).hexdigest()
    Path(f"{out}.sha256").write_text(f"{digest}  {out.name}\n", encoding="utf-8")
    return out


def _run_ps(script: str, args: list[str], home: Path, extra_env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    import os

    env = dict(os.environ)
    env["AI_OFFICE_HOME"] = str(home)
    env.pop("AI_OFFICE_ENGINE_ROOT", None)
    if extra_env:
        env.update(extra_env)
    return subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(VPS_DIR / script), *args],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=env,
        timeout=180,
    )


def _engine_version(engine: Path) -> str:
    return (engine / "src" / "ai_office" / "cli.py").read_text(encoding="utf-8").strip()


# ---------------------------------------------------------------------------
# cap-nhat.ps1
# ---------------------------------------------------------------------------


@windows_only
def test_cap_nhat_dry_run_changes_nothing(tmp_path: Path) -> None:
    engine = _make_engine(tmp_path / "VanPhongAI", "5.0.0")
    zip_path = _make_release(tmp_path, "5.1.0")
    home = tmp_path / "home"
    proc = _run_ps("cap-nhat.ps1", ["-Goi", str(zip_path), "-ThuMucCai", str(engine), "-DryRun", "-BoQuaDichVu"], home)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "5.0.0" in proc.stdout and "5.1.0" in proc.stdout
    assert _engine_version(engine) == "VERSION = '5.0.0'"
    assert not (tmp_path / "VanPhongAI-cap-nhat").exists()
    assert not (home / "logs").exists()


@windows_only
def test_cap_nhat_swaps_engine_keeps_backup_and_node_modules(tmp_path: Path) -> None:
    engine = _make_engine(tmp_path / "VanPhongAI", "5.0.0")
    zip_path = _make_release(tmp_path, "5.1.0")
    home = tmp_path / "home"
    proc = _run_ps("cap-nhat.ps1", ["-Goi", str(zip_path), "-ThuMucCai", str(engine), "-BoQuaDichVu"], home)
    assert proc.returncode == 0, proc.stdout + proc.stderr

    assert _engine_version(engine) == "VERSION = '5.1.0'"
    # Unchanged pixel-office dependencies: node_modules moved over from the old install.
    assert (engine / "pixel-office" / "node_modules" / "fastify" / "index.js").is_file()

    work = tmp_path / "VanPhongAI-cap-nhat"
    backups = sorted((work / "ban-cu").iterdir())
    assert len(backups) == 1 and backups[0].name.startswith("5.0.0-")
    assert _engine_version(backups[0]) == "VERSION = '5.0.0'"
    # Relocated runner and unpacked staging are cleaned up.
    assert not any((work / "chay").iterdir()) if (work / "chay").exists() else True
    assert not any((work / "giai-nen").iterdir())

    state = json.loads((home / "state" / "cap-nhat.json").read_text(encoding="utf-8"))
    assert state["ket_qua"] == "xong" and state["ban_cu"] == "5.0.0" and state["ban_moi"] == "5.1.0"
    assert "Plugin đã đổi" in proc.stdout
    assert (home / "logs" / "cap-nhat.log").is_file()


@windows_only
def test_cap_nhat_rolls_back_when_a_step_fails(tmp_path: Path) -> None:
    engine = _make_engine(tmp_path / "VanPhongAI", "5.0.0")
    zip_path = _make_release(tmp_path, "5.1.0")
    home = tmp_path / "home"
    proc = _run_ps(
        "cap-nhat.ps1", ["-Goi", str(zip_path), "-ThuMucCai", str(engine), "-BoQuaDichVu", "-ThuLoiSauKhiDoi"], home
    )
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert _engine_version(engine) == "VERSION = '5.0.0'"
    assert (engine / "pixel-office" / "node_modules" / "fastify" / "index.js").is_file()
    ban_cu = tmp_path / "VanPhongAI-cap-nhat" / "ban-cu"
    names = [p.name for p in ban_cu.iterdir()]
    assert any(n.startswith("hong-5.1.0-") for n in names)
    assert not any(n.startswith("5.0.0-") for n in names)
    state = json.loads((home / "state" / "cap-nhat.json").read_text(encoding="utf-8"))
    assert state["ket_qua"] == "quay_lai"


@windows_only
@pytest.mark.parametrize(
    "case",
    ["sha_sai", "ha_ban", "thieu_file", "sai_goc", "co_git", "chua_cai"],
)
def test_cap_nhat_refuses_without_touching_install(tmp_path: Path, case: str) -> None:
    engine = _make_engine(tmp_path / "VanPhongAI", "5.0.0")
    home = tmp_path / "home"
    args_extra: list[str] = []
    if case == "sha_sai":
        zip_path = _make_release(tmp_path, "5.1.0")
        Path(f"{zip_path}.sha256").write_text("0" * 64 + "  x.zip\n", encoding="utf-8")
    elif case == "ha_ban":
        zip_path = _make_release(tmp_path, "4.9.0")
    elif case == "thieu_file":
        zip_path = _make_release(tmp_path, "5.1.0", drop="pixel-office/dist/cli.js")
    elif case == "sai_goc":
        zip_path = _make_release(tmp_path, "5.1.0", top="VanPhongAI-v5.2.0")
    elif case == "co_git":
        zip_path = _make_release(tmp_path, "5.1.0")
        (engine / ".git").mkdir()
    else:
        zip_path = _make_release(tmp_path, "5.1.0")
        shutil.rmtree(engine)
    proc = _run_ps("cap-nhat.ps1", ["-Goi", str(zip_path), "-ThuMucCai", str(engine), "-BoQuaDichVu", *args_extra], home)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "LỖI" in proc.stdout
    if case != "chua_cai":
        assert _engine_version(engine) == "VERSION = '5.0.0'"
    assert not (tmp_path / "VanPhongAI-cap-nhat" / "ban-cu").exists()


def _bam_dup(engine: Path, home: Path, *args: str, nguoi_dung: Path | None = None) -> subprocess.CompletedProcess:
    """Chạy CAP-NHAT.cmd như khi nhấp đúp: thư mục làm việc là chính thư mục chứa tệp."""
    import os

    env = dict(os.environ)
    env.update({"AI_OFFICE_HOME": str(home), "AI_OFFICE_NO_PAUSE": "1"})
    if nguoi_dung:
        env["USERPROFILE"] = str(nguoi_dung)
    env.pop("AI_OFFICE_ENGINE_ROOT", None)
    return subprocess.run(
        ["cmd", "/c", str(engine / "CAP-NHAT.cmd"), *args],
        cwd=engine, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=240,
        stdin=subprocess.DEVNULL,
    )


THU = ("-KhongHoi", "-BoQuaDichVu", "-KhongVideo")


@windows_only
def test_cap_nhat_bam_dup_trong_thu_muc_vua_giai_nen(tmp_path: Path) -> None:
    """Máy khách đang cài bản chưa có CAP-NHAT.cmd: chạy tệp của gói mới, bản mới vào đúng thư mục cũ."""
    cai = _make_engine(tmp_path / "Van Phong AI", "5.0.0")
    moi = _make_engine(tmp_path / "Tai ve" / "VanPhongAI-v5.1.0", "5.1.0", node_modules=False)
    home = tmp_path / "home"
    _write_registry(home, tmp_path / "khong-co", engine=cai)
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ĐÃ CẬP NHẬT: 5.0.0 -> 5.1.0" in proc.stdout
    assert _engine_version(cai) == "VERSION = '5.1.0'" and _engine_version(moi) == "VERSION = '5.1.0'"
    assert (cai / "pixel-office" / "node_modules" / "fastify" / "index.js").is_file()
    assert "không cần cập nhật" in _bam_dup(moi, home, *THU).stdout


@windows_only
@pytest.mark.parametrize("co_sha", [True, False])
def test_cap_nhat_bam_dup_trong_thu_muc_dang_cai(tmp_path: Path, co_sha: bool) -> None:
    """Tự tìm gói mới nhất ở Tải xuống; thư mục đang đứng bị thay mà lệnh vẫn chạy trọn."""
    cai = _make_engine(tmp_path / "o-cai" / "VanPhongAI", "5.0.0")
    nguoi = tmp_path / "nguoi"
    (nguoi / "Downloads").mkdir(parents=True)
    for ban in ("4.9.0", "5.1.0", "5.0.9"):
        z = _make_release(tmp_path, ban)
        shutil.copy2(z, nguoi / "Downloads" / z.name)
        if co_sha:
            shutil.copy2(f"{z}.sha256", nguoi / "Downloads" / f"{z.name}.sha256")
    home = tmp_path / "home"
    _write_registry(home, tmp_path / "khong-co", engine=cai)
    proc = _bam_dup(cai, home, *THU, nguoi_dung=nguoi)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert _engine_version(cai) == "VERSION = '5.1.0'"
    assert not list((tmp_path / "o-cai" / "VanPhongAI-cap-nhat").glob("goi-*"))


@windows_only
def test_cap_nhat_bam_dup_khi_khong_co_gi_de_lam(tmp_path: Path) -> None:
    moi = _make_engine(tmp_path / "VanPhongAI-v5.1.0", "5.1.0")
    home = tmp_path / "home"
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 1 and "CAI-DAT-NHANH.cmd" in proc.stdout
    cai = _make_engine(tmp_path / "VanPhongAI", "5.2.0")
    _write_registry(home, tmp_path / "khong-co", engine=cai)
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 1 and "cũ hơn" in proc.stdout and _engine_version(cai) == "VERSION = '5.2.0'"


# --- lỡ xoá thư mục cài, dữ liệu công ty còn (chủ gặp 22/12/2026) -------------------------------------------------------


def _mat_thu_muc(tmp_path: Path, con_sot: tuple[str, ...] | None = None, ban_cu: str = "5.0.0") -> tuple[Path, Path, Path]:
    """Máy từng cài ở `VanPhongAI`; thư mục đó đã bị xoá, hoặc xoá dở chỉ còn `con_sot`."""
    cai = _make_engine(tmp_path / "VanPhongAI", ban_cu)
    cong_ty = tmp_path / "CongTyAI" / "tra-viet"
    (cong_ty / ".memory").mkdir(parents=True)
    (cong_ty / ".memory" / "office_brain.db").write_bytes(b"bo nho")
    home = tmp_path / "home"
    _write_registry(home, cong_ty, engine=cai)
    for f in [p for p in cai.rglob("*") if p.is_file()]:
        if con_sot is None or not f.relative_to(cai).as_posix().startswith(con_sot):
            f.unlink()
    if con_sot is None:
        shutil.rmtree(cai)
    return cai, home, cong_ty


@windows_only
@pytest.mark.parametrize("con_sot", [None, ("src/", "pyproject.toml"), ("deploy/",)])
def test_cap_nhat_cai_lai_khi_thu_muc_cai_da_mat(tmp_path: Path, con_sot: tuple[str, ...] | None) -> None:
    cai, home, cong_ty = _mat_thu_muc(tmp_path, con_sot)
    moi = _make_engine(tmp_path / "Tai ve" / "VanPhongAI-v5.1.0", "5.1.0", node_modules=False)
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "đã cài Văn phòng AI ở" in proc.stdout and "ĐÃ CÀI LẠI bản 5.1.0" in proc.stdout
    assert "CAI-DAT-NHANH" not in proc.stdout
    assert _engine_version(cai) == "VERSION = '5.1.0'" and (cai / "pixel-office/node_modules/fastify/index.js").is_file()
    assert (cong_ty / ".memory" / "office_brain.db").read_bytes() == b"bo nho"
    ban_cu = list((tmp_path / "VanPhongAI-cap-nhat" / "ban-cu").glob("*"))
    assert len(ban_cu) == (0 if con_sot is None else 1)  # phần còn sót được cất, không xoá
    goi = (home / "cai-dat.goi").read_text(encoding="utf-8").split()
    assert goi == ["pixel-office|True", "vanphong-core|True"]  # không đụng biến môi trường của người dùng Windows
    assert "không cần cập nhật" in _bam_dup(moi, home, *THU).stdout  # bấm lần nữa thì biết là đã xong


@windows_only
def test_cap_nhat_cai_lai_khi_goi_moi_nam_dung_cho_cu(tmp_path: Path) -> None:
    """Xoá thư mục cũ rồi giải nén gói mới vào đúng tên đó và bấm CAP-NHAT ngay trong đó."""
    cai, home, _ = _mat_thu_muc(tmp_path)
    _make_engine(cai, "5.1.0", node_modules=False)
    proc = _bam_dup(cai, home, *THU)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ĐÃ CÀI LẠI bản 5.1.0" in proc.stdout and (cai / "pixel-office/node_modules/fastify/index.js").is_file()
    assert not list((tmp_path / "VanPhongAI-cap-nhat").glob("goi-*"))


@windows_only
def test_cap_nhat_khong_treo_theo_tien_trinh_con_chay_mai(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Máy không có việc hẹn giờ thì web được bật ngay trong lượt cập nhật và chạy mãi: cửa sổ vẫn phải xong (22/12/2026)."""
    import time

    _, home, _ = _mat_thu_muc(tmp_path)
    moi = _make_engine(tmp_path / "Tai ve" / "VanPhongAI-v5.1.0", "5.1.0", node_modules=False)
    monkeypatch.setenv("THU_TIEN_TRINH_CON", "1")
    luc = time.monotonic()
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 0 and "ĐÃ CÀI LẠI" in proc.stdout and time.monotonic() - luc < 85


@windows_only
def test_cap_nhat_cai_lai_mat_mang_thi_chua_doi_gi(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    cai, home, _ = _mat_thu_muc(tmp_path, ("src/",))
    moi = _make_engine(tmp_path / "Tai ve" / "VanPhongAI-v5.1.0", "5.1.0", node_modules=False)
    monkeypatch.setenv("THU_MAT_MANG", "1")
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 1 and "Kiểm mạng" in proc.stdout and "còn nguyên" in proc.stdout
    assert _engine_version(cai) == "VERSION = '5.0.0'" and not (cai / "pyproject.toml").exists()
    monkeypatch.delenv("THU_MAT_MANG")
    assert "ĐÃ CÀI LẠI" in _bam_dup(moi, home, *THU).stdout


@windows_only
def test_cap_nhat_cai_lai_khong_nhan_goi_cu_hon_va_khong_dung_thu_muc_la(tmp_path: Path) -> None:
    cai, home, _ = _mat_thu_muc(tmp_path)
    (home / "state").mkdir(exist_ok=True)
    (home / "state" / "cap-nhat.json").write_text(json.dumps({"ket_qua": "xong", "ban_moi": "5.2.0", "thu_muc_cai": str(cai)}), encoding="utf-8")
    moi = _make_engine(tmp_path / "Tai ve" / "VanPhongAI-v5.1.0", "5.1.0", node_modules=False)
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 1 and "cũ hơn bản đang dùng 5.2.0" in proc.stdout and not cai.exists()
    (home / "state" / "cap-nhat.json").unlink()
    cai.mkdir()
    (cai / "anh-gia-dinh.jpg").write_bytes(b"x")
    proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 1 and "đang chứa thứ khác" in proc.stdout
    assert [p.name for p in cai.iterdir()] == ["anh-gia-dinh.jpg"]


@windows_only
def test_cap_nhat_cai_lai_khi_phan_con_sot_dang_bi_giu(tmp_path: Path) -> None:
    """Xoá không hết vì có chương trình đang mở tệp trong đó: không dời được thì chép bản mới đè lên."""
    cai, home, _ = _mat_thu_muc(tmp_path, ("templates/", "src/"))
    moi = _make_engine(tmp_path / "Tai ve" / "VanPhongAI-v5.1.0", "5.1.0", node_modules=False)
    (cai / "templates").mkdir()
    with (cai / "templates" / "dang-mo.txt").open("w", encoding="utf-8"):
        proc = _bam_dup(moi, home, *THU)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "ĐÃ CÀI LẠI" in proc.stdout and _engine_version(cai) == "VERSION = '5.1.0'"


def test_bo_cai_co_tep_cap_nhat() -> None:
    raw = (REPO_ROOT / "CAP-NHAT.cmd").read_bytes()
    assert raw.isascii() and b"\r\n" in raw and b"cap-nhat-nhanh.ps1" in raw
    assert (VPS_DIR / "cap-nhat-nhanh.ps1").read_bytes().startswith(b"\xef\xbb\xbf")
    assert "CAP-NHAT.cmd" in (REPO_ROOT / "scripts" / "package_release.py").read_text(encoding="utf-8")
    assert "CAP-NHAT.cmd" in (REPO_ROOT / "README.md").read_text(encoding="utf-8")


@windows_only
def test_cap_nhat_reinstalls_node_modules_when_dependencies_change(tmp_path: Path) -> None:
    engine = _make_engine(tmp_path / "VanPhongAI", "5.0.0")
    zip_path = _make_release(tmp_path, "5.1.0", node_deps={"fastify": "^5.0.0", "left-pad": "1.3.0"})
    home = tmp_path / "home"
    # No npm on PATH: the update must fail and roll back instead of running with stale modules.
    import os

    path_wo_npm = os.pathsep.join(p for p in os.environ.get("PATH", "").split(os.pathsep) if not (Path(p) / "npm.cmd").exists())
    proc = _run_ps(
        "cap-nhat.ps1", ["-Goi", str(zip_path), "-ThuMucCai", str(engine), "-BoQuaDichVu"], home, {"PATH": path_wo_npm}
    )
    assert proc.returncode == 2, proc.stdout + proc.stderr
    assert "npm" in proc.stdout
    assert _engine_version(engine) == "VERSION = '5.0.0'"
    assert (engine / "pixel-office" / "node_modules" / "fastify" / "index.js").is_file()


# ---------------------------------------------------------------------------
# go-cai-dat.ps1
# ---------------------------------------------------------------------------


def _install_fixture(tmp_path: Path) -> tuple[Path, Path, Path, Path]:
    engine = _make_engine(tmp_path / "VanPhongAI", "5.1.0")
    (tmp_path / "VanPhongAI-cap-nhat" / "ban-cu" / "5.0.0-20260101-000000").mkdir(parents=True)
    home = tmp_path / "home"
    ws = tmp_path / "CongTyAI" / "cty-a"
    (ws / "ops").mkdir(parents=True)
    (ws / "ops" / "DECISIONS.md").write_text("# quyết định\n", encoding="utf-8")
    _write_registry(home, ws, engine=engine)
    (home / "secrets").mkdir()
    (home / "secrets" / "telegram.json").write_text("{}", encoding="utf-8")
    (home / "venv").mkdir()
    profile = tmp_path / "profile"
    (profile / ".pixel-agents").mkdir(parents=True)
    return engine, home, ws, profile


@windows_only
def test_go_cai_dat_dry_run_and_needs_confirmation(tmp_path: Path) -> None:
    engine, home, ws, profile = _install_fixture(tmp_path)
    env = {"USERPROFILE": str(profile)}
    backup = tmp_path / "SaoLuu"
    proc = _run_ps("go-cai-dat.ps1", ["-ThuMucCai", str(engine), "-NoiSaoLuu", str(backup), "-BoQuaDichVu", "-DryRun"], home, env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "giữ công ty" in proc.stdout and "cty-a" in proc.stdout
    # No confirmation in a non-interactive run: refuse and change nothing.
    proc = _run_ps("go-cai-dat.ps1", ["-ThuMucCai", str(engine), "-NoiSaoLuu", str(backup), "-BoQuaDichVu"], home, env)
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert engine.is_dir() and (home / "secrets" / "telegram.json").is_file() and not backup.exists()


@windows_only
def test_go_cai_dat_moves_install_and_keeps_company(tmp_path: Path) -> None:
    engine, home, ws, profile = _install_fixture(tmp_path)
    backup = tmp_path / "SaoLuu"
    proc = _run_ps(
        "go-cai-dat.ps1",
        ["-ThuMucCai", str(engine), "-NoiSaoLuu", str(backup), "-BoQuaDichVu", "-XacNhan", "đồng ý"],
        home,
        {"USERPROFILE": str(profile)},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    stamp_dir = next(backup.iterdir())
    assert _engine_version(stamp_dir / "ban-cai") == "VERSION = '5.1.0'"
    assert (stamp_dir / "cap-nhat" / "ban-cu").is_dir()
    assert (stamp_dir / "ai-office" / "secrets" / "telegram.json").is_file()
    assert (stamp_dir / "pixel-agents").is_dir()
    assert (stamp_dir / "DOC-TRUOC.txt").is_file()
    assert not engine.exists() and not (tmp_path / "VanPhongAI-cap-nhat").exists()
    # Company data stays, and stays registered for the reinstall.
    assert (ws / "ops" / "DECISIONS.md").is_file()
    assert sorted(p.name for p in home.iterdir()) == ["workspaces.json"]


@windows_only
def test_go_cai_dat_xoa_ca_du_lieu_moves_company_too(tmp_path: Path) -> None:
    engine, home, ws, profile = _install_fixture(tmp_path)
    backup = tmp_path / "SaoLuu"
    proc = _run_ps(
        "go-cai-dat.ps1",
        ["-ThuMucCai", str(engine), "-NoiSaoLuu", str(backup), "-BoQuaDichVu", "-XoaCaDuLieu", "-XacNhan", "đồng ý"],
        home,
        {"USERPROFILE": str(profile)},
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    stamp_dir = next(backup.iterdir())
    assert (stamp_dir / "cong-ty" / "cty-a" / "ops" / "DECISIONS.md").is_file()
    assert not ws.exists() and not home.exists()


@windows_only
def test_go_cai_dat_stops_before_moving_when_company_folder_is_locked(tmp_path: Path) -> None:
    # A Claude Desktop chat standing in the company folder keeps it as its working directory, so Windows
    # refuses to move it. The script must find that out before moving anything (install included).
    engine, home, ws, profile = _install_fixture(tmp_path)
    backup = tmp_path / "SaoLuu"
    holder = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(120)"], cwd=str(ws))
    try:
        proc = _run_ps(
            "go-cai-dat.ps1",
            ["-ThuMucCai", str(engine), "-NoiSaoLuu", str(backup), "-BoQuaDichVu", "-XoaCaDuLieu", "-XacNhan", "đồng ý"],
            home,
            {"USERPROFILE": str(profile)},
        )
    finally:
        holder.kill()
        holder.wait()
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert "BỊ KHOÁ" in proc.stdout and "archive" in proc.stdout
    assert engine.is_dir() and (home / "venv").is_dir() and (ws / "ops" / "DECISIONS.md").is_file()
    assert not backup.exists()
    assert not [p for p in tmp_path.rglob("*.~kiem-*")]


@windows_only
def test_go_cai_dat_refuses_code_checkout(tmp_path: Path) -> None:
    engine, home, ws, profile = _install_fixture(tmp_path)
    (engine / ".git").mkdir()
    proc = _run_ps(
        "go-cai-dat.ps1",
        ["-ThuMucCai", str(engine), "-NoiSaoLuu", str(tmp_path / "SaoLuu"), "-BoQuaDichVu", "-XacNhan", "đồng ý"],
        home,
        {"USERPROFILE": str(profile)},
    )
    assert proc.returncode == 1, proc.stdout + proc.stderr
    assert engine.is_dir() and (home / "venv").is_dir()
