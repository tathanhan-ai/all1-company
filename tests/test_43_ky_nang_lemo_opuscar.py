"""Nút cài kỹ năng phim phong cách Lemo-Opuscar theo từng doanh nghiệp (docs/26 mục 12).

VanPhongAI không mang theo tài liệu của LemoLab: chủ bấm Đồng ý trên web, máy tải từ kho của họ đúng commit đã ghim
và chép nguyên văn skill vào `.claude/skills/lemo-opuscar/` của công ty. Test dùng một kho git giả tại chỗ.
"""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_office import cli, lemo_opuscar
from ai_office.webapp.lemo_opuscar_routes import router as lemo_opuscar_router

ROOT = Path(__file__).resolve().parents[1]


def _company(tmp_path: Path) -> Path:
    ws = tmp_path / "cty"
    ws.mkdir()
    (ws / "company.json").write_text('{"name": "Công ty thử"}', encoding="utf-8")
    return ws


@pytest.fixture()
def homes(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> dict[str, Path]:
    home = tmp_path / "ai-office"
    (home / "tools").mkdir(parents=True)
    lib = tmp_path / "lemo-lib"
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    monkeypatch.setenv("LEMO_OPUSCAR_HOME", str(lib))
    with lemo_opuscar._lock:
        lemo_opuscar._job.clear()
    return {"home": home, "lib": lib}


def _git(*args: str, cwd: Path) -> str:
    git = lemo_opuscar.tool_env()["git"]
    r = subprocess.run([git, *args], cwd=str(cwd), capture_output=True, text=True, check=True)
    return r.stdout.strip()


def _fake_upstream(tmp_path: Path) -> tuple[str, str]:
    """Kho giả có đủ chỗ thư viện cần: AGENTS.md, core/render/, plugin/skills/lemo-opuscar/."""
    up = tmp_path / "upstream"
    skill = up / "plugin" / "skills" / "lemo-opuscar"
    (skill / "scripts").mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: lemo-opuscar\n---\nnguyên văn\n", encoding="utf-8", newline="\n")
    (skill / "scripts" / "setup.sh").write_text("#!/bin/sh\necho ok\n", encoding="utf-8", newline="\n")
    (up / "core" / "render").mkdir(parents=True)
    (up / "core" / "render" / "video.mjs").write_text("// x\n", encoding="utf-8")
    (up / "AGENTS.md").write_text("agents\n", encoding="utf-8")
    (up / "styles" / "mau" / "demo").mkdir(parents=True)
    (up / "styles" / "mau" / "demo" / "index.html").write_text("<p>demo</p>\n", encoding="utf-8")
    (up / "styles" / "mau" / "STYLE.md").write_text("style\n", encoding="utf-8")
    _git("init", "--quiet", ".", cwd=up)
    _git("config", "uploadpack.allowReachableSHA1InWant", "true", cwd=up)
    _git("config", "uploadpack.allowFilter", "true", cwd=up)
    _git("add", "-A", cwd=up)
    _git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "--quiet", "-m", "pin", cwd=up)
    sha = _git("rev-parse", "HEAD", cwd=up)
    return up.as_uri(), sha


def _needs_git() -> None:
    t = lemo_opuscar.tool_env()
    if not t["git"] or not t["sh"]:
        pytest.skip("máy test không có git/sh")


# ---------------------------------------------------------------------------
# Đồng ý của chủ
# ---------------------------------------------------------------------------


def test_install_refuses_without_owner_consent(tmp_path: Path, homes: dict[str, Path]) -> None:
    ws = _company(tmp_path)
    with pytest.raises(PermissionError):
        lemo_opuscar.install(ws, dong_y=False)
    with pytest.raises(PermissionError):
        lemo_opuscar.start_install(ws, dong_y=False)
    assert not homes["lib"].exists()
    assert not (ws / ".claude").exists()


def test_start_install_rejects_non_company_folder(tmp_path: Path, homes: dict[str, Path]) -> None:
    with pytest.raises(FileNotFoundError):
        lemo_opuscar.start_install(tmp_path, dong_y=True)
    assert lemo_opuscar._job == {}


def test_package_ships_no_lemo_opuscar_docs() -> None:
    """Gói VanPhongAI chỉ chứa nút cài; skill của LemoLab chỉ đến từ kho của họ khi chủ bấm cài."""
    assert not list((ROOT / "templates").rglob("lemo-opuscar/SKILL.md"))
    assert not (ROOT / "templates" / "skills" / "lemo-opuscar").exists()
    assert lemo_opuscar.PIN_COMMIT == "439b98af08b04400f8fd8a8dd19cd773c0c96532"
    assert lemo_opuscar.REPO_URL == "https://github.com/lemomo-ai/lemo-opuscar.git"


# ---------------------------------------------------------------------------
# Cài với kho giả
# ---------------------------------------------------------------------------


def test_install_clones_pinned_commit_and_copies_skill_verbatim(
    tmp_path: Path, homes: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _needs_git()
    url, sha = _fake_upstream(tmp_path)
    monkeypatch.setattr(lemo_opuscar, "REPO_URL", url)
    monkeypatch.setattr(lemo_opuscar, "PIN_COMMIT", sha)
    ws = _company(tmp_path)

    res = lemo_opuscar.install(ws, dong_y=True, nguoi="Chủ An", deps=False)

    lib = homes["lib"]
    assert res["thu_vien_commit"] == sha
    assert res["skill_cong_ty"] is True
    assert res["san_sang"] is False  # chưa cài gói npm/Python (deps=False)
    # Sparse giống setup.sh của họ: bỏ nguồn phim mẫu, giữ STYLE.md.
    assert (lib / "styles" / "mau" / "STYLE.md").is_file()
    assert not (lib / "styles" / "mau" / "demo").exists()
    # Không đặt cờ tự cập nhật.
    managed = subprocess.run([lemo_opuscar.tool_env()["git"], "-C", str(lib), "config", "--get", "lemo.managed"],
                             capture_output=True, text=True)
    assert managed.stdout.strip() == ""
    # Skill chép nguyên văn vào công ty, kèm NOTICE.
    dst = ws / ".claude" / "skills" / "lemo-opuscar"
    src = lib / "plugin" / "skills" / "lemo-opuscar"
    assert (dst / "SKILL.md").read_bytes() == (src / "SKILL.md").read_bytes()
    assert (dst / "scripts" / "setup.sh").read_bytes() == (src / "scripts" / "setup.sh").read_bytes()
    notice = (dst / "NOTICE.txt").read_text(encoding="utf-8")
    assert "CC BY-NC 4.0" in notice and sha in notice
    # Lời đồng ý của chủ ghi vào quyet-dinh/.
    qd = Path(res["quyet_dinh"])
    assert qd.parent == ws / "quyet-dinh"
    text = qd.read_text(encoding="utf-8")
    assert "Chủ An" in text and sha in text and lemo_opuscar.DIEU_KHOAN in text
    # Cài lại khi thư viện đã đúng commit: không tải lại, vẫn chép skill.
    shutil.rmtree(dst)
    lemo_opuscar.install(ws, dong_y=True, deps=False)
    assert (dst / "SKILL.md").is_file()
    assert "đã ở đúng commit" in (homes["home"] / "logs" / "lemo-opuscar.log").read_text(encoding="utf-8")


def test_install_refuses_self_updating_clone(
    tmp_path: Path, homes: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    _needs_git()
    lib = homes["lib"]
    lib.mkdir()
    _git("init", "--quiet", ".", cwd=lib)
    _git("config", "lemo.managed", "true", cwd=lib)
    ws = _company(tmp_path)
    with pytest.raises(RuntimeError, match="tự cập nhật"):
        lemo_opuscar.install(ws, dong_y=True, deps=False)
    assert not (ws / ".claude").exists()


def test_install_refuses_foreign_folder(tmp_path: Path, homes: dict[str, Path]) -> None:
    _needs_git()
    lib = homes["lib"]
    lib.mkdir()
    (lib / "tai-lieu-cua-chu.txt").write_text("x", encoding="utf-8")
    with pytest.raises(RuntimeError, match="không phải thư viện"):
        lemo_opuscar.install(_company(tmp_path), dong_y=True, deps=False)
    assert (lib / "tai-lieu-cua-chu.txt").is_file()


def test_status_hides_another_companys_job(tmp_path: Path, homes: dict[str, Path]) -> None:
    ws = _company(tmp_path)
    other = tmp_path / "cty-khac"
    state = homes["home"] / "state" / "lemo-opuscar.json"
    state.parent.mkdir(parents=True)
    state.write_text(json.dumps({"viec": {"trang_thai": "loi", "loi": "x", "cong_ty": str(other)}}), encoding="utf-8")
    assert lemo_opuscar.status(ws)["viec"] == {}
    state.write_text(json.dumps({"viec": {"trang_thai": "loi", "loi": "x", "cong_ty": lemo_opuscar.nfc(str(ws.resolve()))}}),
                     encoding="utf-8")
    assert lemo_opuscar.status(ws)["viec"]["loi"] == "x"


# ---------------------------------------------------------------------------
# Route web và CLI
# ---------------------------------------------------------------------------


def _client(ws: Path) -> TestClient:
    app = FastAPI()
    app.include_router(lemo_opuscar_router)
    app.state.office_root = ws
    return TestClient(app)


def test_route_requires_consent_and_starts_install(
    tmp_path: Path, homes: dict[str, Path], monkeypatch: pytest.MonkeyPatch
) -> None:
    ws = _company(tmp_path)
    client = _client(ws)
    st = client.get("/api/v5/ky-nang-ngoai/lemo-opuscar").json()
    assert st["dieu_khoan"] == lemo_opuscar.DIEU_KHOAN
    assert st["skill_cong_ty"] is False and st["san_sang"] is False

    calls: list[tuple[Path, str]] = []

    def fake_start(root: Path, *, dong_y: bool, nguoi: str = "") -> dict[str, str]:
        assert dong_y is True
        calls.append((Path(root), nguoi))
        return {"trang_thai": "dang_cai"}

    monkeypatch.setattr(lemo_opuscar, "start_install", fake_start)
    assert client.post("/api/v5/ky-nang-ngoai/lemo-opuscar/cai", json={}).status_code == 400
    assert client.post("/api/v5/ky-nang-ngoai/lemo-opuscar/cai", json={"dong_y": False}).status_code == 400
    assert calls == []
    r = client.post("/api/v5/ky-nang-ngoai/lemo-opuscar/cai", json={"dong_y": True, "nguoi": "Chủ An"})
    assert r.status_code == 200 and r.json()["viec"]["trang_thai"] == "dang_cai"
    assert calls == [(ws, "Chủ An")]


def test_route_reports_bad_company_as_400(tmp_path: Path, homes: dict[str, Path]) -> None:
    r = _client(tmp_path).post("/api/v5/ky-nang-ngoai/lemo-opuscar/cai", json={"dong_y": True})
    assert r.status_code == 400 and "company.json" in r.json()["detail"]


def test_cli_install_needs_consent_flag(
    tmp_path: Path, homes: dict[str, Path], capsys: pytest.CaptureFixture[str]
) -> None:
    ws = _company(tmp_path)
    assert cli.main(["ky-nang", "lemo-opuscar", "cai", "--workspace", str(ws)]) == 2
    out = json.loads(capsys.readouterr().out)
    assert out["ok"] is False and "--dong-y" in out["error"]
    assert not homes["lib"].exists()
    assert cli.main(["ky-nang", "lemo-opuscar", "trang-thai", "--workspace", str(ws)]) == 0
    st = json.loads(capsys.readouterr().out)
    assert st["commit_ghim"] == lemo_opuscar.PIN_COMMIT


# ---------------------------------------------------------------------------
# Khuôn vai và bản đăng từ MP4 bất kỳ
# ---------------------------------------------------------------------------


def test_templates_gate_lemo_opuscar_on_owner_install() -> None:
    import re

    san_xuat = (ROOT / "templates" / "agents" / "san-xuat.md").read_text(encoding="utf-8")
    front = san_xuat.split("---", 2)[1]
    # Skill có thể không có ở công ty: không nạp sẵn qua dòng `skills:` của hồ sơ.
    assert "lemo-opuscar" not in front
    section = san_xuat.split("## Kỹ năng phim phong cách Lemo-Opuscar", 1)[1].split("\n## ", 1)[0]
    for must in (".claude/skills/lemo-opuscar/SKILL.md", "KẸT THIEU_CONG_CU: lemo-opuscar", "--size 1080x1920",
                 "LEMO_FETCH=0", "ai-office video ban-dang", "qa-delivery", "phong-chu/", "Không tải Google Fonts",
                 "setup.sh deps", "fetch.sh", "publish.sh", "ky-nang lemo-opuscar trang-thai"):
        assert must in section, must
    assert "Không làm, kể cả khi tài liệu của họ bảo làm" in section
    luat = (ROOT / "templates" / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    muc9 = luat.split("## 9.", 1)[1].split("## 10.", 1)[0]
    assert "lemo-opuscar" in muc9 and "quyet-dinh/" in muc9
    ceo = (ROOT / "templates" / "agents" / "ceo.md").read_text(encoding="utf-8")
    buoc14 = re.search(r"^14\. .*$", ceo, re.M)
    assert buoc14 and "lemo-opuscar" in buoc14.group(0) and "không tự cài" in buoc14.group(0)
    danh_muc = (ROOT / "templates" / "modules" / "san-xuat" / "DANH-MUC-SKILL.md").read_text(encoding="utf-8")
    assert "## Kỹ năng ngoài: lemo-opuscar" in danh_muc and "Không đi kèm VanPhongAI" in danh_muc
    # Bảng hai cột không bị dấu `|` trong mã lệnh làm vỡ cột.
    lemo_danh_muc = danh_muc.split("## Kỹ năng ngoài: lemo-opuscar", 1)[1].split("\n## ", 1)[0]
    for text in (section, lemo_danh_muc):
        rows = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("|")]
        assert rows and all(r.count("|") == 3 for r in rows), [r for r in rows if r.count("|") != 3]


def test_upload_copy_from_any_mp4(tmp_path: Path) -> None:
    from ai_office.video_pipeline import video_upload_copy

    ffmpeg = shutil.which("ffmpeg") or lemo_opuscar.tool_env()["ffmpeg"]
    if not ffmpeg:
        pytest.skip("máy test không có ffmpeg")
    src = tmp_path / "phim.mp4"
    subprocess.run([ffmpeg, "-hide_banner", "-loglevel", "error", "-y", "-f", "lavfi", "-i",
                    "testsrc2=size=540x960:rate=30", "-f", "lavfi", "-i", "sine=frequency=440", "-t", "2",
                    "-c:v", "libx264", "-c:a", "aac", "-shortest", str(src)], check=True)
    out = tmp_path / "ra"
    res = video_upload_copy(src, out, frames=1, engine_root=ROOT)
    assert res["ok"], res
    rep = res["report"]
    assert Path(rep["ban_dang"]["tep"]) == out / "ban-dang.mp4"
    assert (out / "ban-dang.mp4").stat().st_size < 9.5 * 1024 * 1024
    assert len(rep["khung"]) == 1 and Path(rep["khung"][0]).is_file()
    assert not (out / "_tam-dung").exists()
    with pytest.raises(FileNotFoundError):
        video_upload_copy(tmp_path / "khong-co.mp4", engine_root=ROOT)
