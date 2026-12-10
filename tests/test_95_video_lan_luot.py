"""Dựng video lần lượt từng cái trên VPS cấu hình thấp (brief lan-luot, 10/12/2026).

- Khoá toàn máy `<AI_OFFICE_HOME>/khoa-dung-video.lock` (khoá tệp của hệ điều hành): hai tiến trình nối tiếp,
  tiến trình chết thì khoá tự nhả, gọi lồng nhau (biến AI_OFFICE_DANG_GIU_KHOA_VIDEO) không treo.
- `ai-office video lan-luot -- <lệnh>`: giữ khoá, chạy lệnh con, trả nguyên mã thoát; thêm `--workers` cho
  `node …/video.mjs` của Lemo-Opuscar khi thiếu.
- Lệnh nặng của VanPhongAI tự giữ khoá; thời gian chờ khoá không tính vào trần chạy lệnh.
- Khuôn vai và skill dựng có luật "lần lượt" và `ai-office video lan-luot`.
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import textwrap
import time
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
SRC = REPO_ROOT / "src"
sys.path.insert(0, str(SRC))

from ai_office import cli, khoa_video, video_pipeline  # noqa: E402


@pytest.fixture(autouse=True)
def _sach_bien(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv(khoa_video.BIEN_DANG_GIU, raising=False)
    monkeypatch.delenv(khoa_video.BIEN_SO_LUONG_RENDER, raising=False)
    monkeypatch.delenv(khoa_video.BIEN_MA_PHIEU, raising=False)


def _env_con() -> dict[str, str]:
    env = dict(os.environ)
    env["PYTHONPATH"] = str(SRC) + os.pathsep + env.get("PYTHONPATH", "")
    env["PYTHONUTF8"] = "1"
    env.pop(khoa_video.BIEN_DANG_GIU, None)
    return env


def _cho_nguoi_giu(ra: Path) -> dict:
    """Chờ tiến trình con ghi tệp khoá. PID trong tệp là của python thật (trình khởi chạy của venv là tiến trình cha)."""
    han = time.monotonic() + 20
    while time.monotonic() < han:
        nguoi = khoa_video.doc_nguoi_giu() or {}
        if nguoi.get("lenh") == "thu " + str(ra):
            return nguoi
        time.sleep(0.1)
    raise AssertionError("tiến trình con chưa giữ khoá")


def _script(tmp_path: Path, ten: str, noi_dung: str) -> Path:
    p = tmp_path / ten
    p.write_text(textwrap.dedent(noi_dung), encoding="utf-8")
    return p


_GIU_VA_NGU = """
import json, sys, time
from ai_office import khoa_video
ra = sys.argv[1]
with khoa_video.giu_luot("thu " + ra, cho_toi_da_s=60, nhip_bao_s=1):
    dau = time.time()
    time.sleep(float(sys.argv[2]))
    cuoi = time.time()
open(ra, "w", encoding="utf-8").write(json.dumps([dau, cuoi]))
"""


def test_duong_khoa_nam_trong_ai_office_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    assert khoa_video.duong_khoa() == tmp_path / "home" / "khoa-dung-video.lock"


def test_hai_tien_trinh_chay_noi_tiep(tmp_path: Path) -> None:
    sc = _script(tmp_path, "giu.py", _GIU_VA_NGU)
    a, b = tmp_path / "a.json", tmp_path / "b.json"
    env = _env_con()
    p1 = subprocess.Popen([sys.executable, str(sc), str(a), "1"], env=env)
    p2 = subprocess.Popen([sys.executable, str(sc), str(b), "1"], env=env, stderr=subprocess.PIPE)
    assert p1.wait(timeout=60) == 0
    _out, err = p2.communicate(timeout=60)
    assert p2.returncode == 0
    k1, k2 = json.loads(a.read_text()), json.loads(b.read_text())
    truoc, sau = sorted([k1, k2])
    assert sau[0] >= truoc[1] - 0.05, (k1, k2)  # không chồng thời gian
    assert sau[1] - truoc[0] >= 1.9


def test_dong_cho_bao_bang_tieng_viet(tmp_path: Path) -> None:
    sc = _script(tmp_path, "giu.py", _GIU_VA_NGU)
    env = _env_con()
    p1 = subprocess.Popen([sys.executable, str(sc), str(tmp_path / "a.json"), "2.5"], env=env)
    try:
        nguoi = _cho_nguoi_giu(tmp_path / "a.json")
        assert nguoi["pid"] > 0 and nguoi["bat_dau"]
        p2 = subprocess.run(
            [sys.executable, str(sc), str(tmp_path / "b.json"), "0"],
            env=env, capture_output=True, text=True, encoding="utf-8", timeout=60,
        )
    finally:
        p1.wait(timeout=60)
    assert p2.returncode == 0
    assert "Đang chờ lượt dựng video: thu " in p2.stderr
    assert "(bắt đầu " in p2.stderr


def test_tien_trinh_giu_khoa_bi_giet_thi_khoa_tu_nha(tmp_path: Path) -> None:
    sc = _script(tmp_path, "giu.py", _GIU_VA_NGU)
    p1 = subprocess.Popen([sys.executable, str(sc), str(tmp_path / "a.json"), "120"], env=_env_con())
    try:
        pid_giu = _cho_nguoi_giu(tmp_path / "a.json")["pid"]
        with pytest.raises(khoa_video.HetGioChoLuot):
            with khoa_video.giu_luot("thu cho", cho_toi_da_s=0.5, nhip_bao_s=60):
                pass
        os.kill(pid_giu, 9)  # giết đúng tiến trình giữ khoá, không cho nó nhả khoá
    finally:
        p1.kill()
        p1.wait(timeout=30)
    dau = time.monotonic()
    with khoa_video.giu_luot("sau khi giet", cho_toi_da_s=15, nhip_bao_s=60) as luot:
        assert luot["da_giu_san"] is False
        assert khoa_video.doc_nguoi_giu()["pid"] == os.getpid()
    assert time.monotonic() - dau < 10


def test_het_gio_cho_bao_loi_ro(tmp_path: Path) -> None:
    sc = _script(tmp_path, "giu.py", _GIU_VA_NGU)
    p1 = subprocess.Popen([sys.executable, str(sc), str(tmp_path / "a.json"), "5"], env=_env_con())
    try:
        _cho_nguoi_giu(tmp_path / "a.json")
        with pytest.raises(khoa_video.HetGioChoLuot) as exc:
            with khoa_video.giu_luot("thu cho", cho_toi_da_s=0.6, nhip_bao_s=60):
                pass
        assert "Hết thời gian chờ lượt dựng video" in str(exc.value)
        assert isinstance(exc.value, TimeoutError)
    finally:
        p1.kill()
        p1.wait(timeout=30)


def test_goi_long_nhau_khong_treo(tmp_path: Path) -> None:
    # Trong cùng tiến trình: vào lại không tự khoá chết.
    with khoa_video.giu_luot("ngoai", cho_toi_da_s=5) as ngoai:
        assert ngoai["da_giu_san"] is False
        with khoa_video.giu_luot("trong", cho_toi_da_s=1) as trong:
            assert trong["da_giu_san"] is True
        env = khoa_video.moi_truong_con()
        assert env[khoa_video.BIEN_DANG_GIU] == "1"
        # Tiến trình con mang biến giữ khoá: không chờ.
        con = _script(
            tmp_path,
            "lenh_con.py",
            """
            from ai_office import khoa_video
            with khoa_video.giu_luot("con", cho_toi_da_s=2) as l:
                print("da_giu_san", l["da_giu_san"])
            """,
        )
        env_con = _env_con()
        env_con.update({khoa_video.BIEN_DANG_GIU: "1"})
        r = subprocess.run([sys.executable, str(con)], env=env_con, capture_output=True, text=True, timeout=30)
        assert r.returncode == 0, r.stderr
        assert "da_giu_san True" in r.stdout
    # Biến môi trường của chính tiến trình không bị đổi.
    assert khoa_video.BIEN_DANG_GIU not in os.environ
    # Khoá đã nhả: lấy lại ngay.
    with khoa_video.giu_luot("lai", cho_toi_da_s=2):
        pass


def test_lan_luot_long_nhau_qua_cli(tmp_path: Path) -> None:
    con = _script(
        tmp_path,
        "lenh_con.py",
        """
        import sys
        from ai_office import khoa_video
        with khoa_video.giu_luot("trong", cho_toi_da_s=2):
            print("trong-xong")
        sys.exit(7)
        """,
    )
    r = subprocess.run(
        [sys.executable, "-m", "ai_office.cli", "video", "lan-luot", "--", sys.executable, str(con)],
        env=_env_con(), capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert r.returncode == 7, r.stderr
    assert "trong-xong" in r.stdout


def test_lan_luot_giu_nguyen_stdout_stderr_ma_thoat(
    tmp_path: Path, capfd: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    con = _script(
        tmp_path,
        "lenh_con.py",
        """
        import os, sys
        from ai_office import khoa_video
        print("ra-stdout", os.environ.get(khoa_video.BIEN_DANG_GIU))
        print("ra-stderr", file=sys.stderr)
        sys.exit(3)
        """,
    )
    monkeypatch.setenv("PYTHONPATH", _env_con()["PYTHONPATH"])
    code = cli.main(["video", "lan-luot", "--", sys.executable, str(con)])
    out, err = capfd.readouterr()
    assert code == 3
    assert "ra-stdout 1" in out
    assert "ra-stderr" in err
    # Khoá đã nhả sau lệnh con.
    with khoa_video.giu_luot("sau", cho_toi_da_s=2):
        pass


def test_lan_luot_khong_co_lenh_bao_loi(capfd: pytest.CaptureFixture[str]) -> None:
    code = cli.main(["video", "lan-luot"])
    _out, err = capfd.readouterr()
    assert code == 2
    assert "lan-luot" in err


def test_them_workers_cho_video_mjs_cua_lemo(monkeypatch: pytest.MonkeyPatch) -> None:
    lemo = ["node", "C:/Users/x/lemo-opuscar/core/render/video.mjs", "C:/phim/a", "--size", "1080x1920"]
    assert khoa_video.them_workers(lemo) == [*lemo, "--workers", "1"]
    # Đã có --workers thì giữ nguyên (cả dạng --workers=N).
    co_san = ["node", "core/render/video.mjs", "phim", "--workers", "2"]
    assert khoa_video.them_workers(co_san) == co_san
    co_bang = ["node.exe", "core\\render\\video.mjs", "phim", "--workers=4"]
    assert khoa_video.them_workers(co_bang) == co_bang
    # Lệnh khác không đổi.
    for khac in (
        ["node", "core/render/still.mjs", "phim"],
        ["npx", "remotion", "render", "video.mjs"],
        ["ffmpeg", "-i", "video.mjs", "ra.mp4"],
        ["python", "video.mjs"],
        ["sh", "build.sh"],
    ):
        assert khoa_video.them_workers(khac) == khac
    # Tuỳ chọn của node đứng trước script vẫn nhận ra.
    tuy_chon = ["node", "--max-old-space-size=2048", "/lib/core/render/video.mjs", "phim"]
    assert khoa_video.them_workers(tuy_chon)[-2:] == ["--workers", "1"]
    # Số luồng theo cấu hình máy.
    monkeypatch.setenv(khoa_video.BIEN_SO_LUONG_RENDER, "2")
    assert khoa_video.them_workers(lemo)[-2:] == ["--workers", "2"]


def test_so_luong_render_mac_dinh_1_bien_va_tep(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path))
    assert khoa_video.so_luong_render() == 1
    (tmp_path / "cau-hinh-may.json").write_text(json.dumps({"so_luong_render": 3}), encoding="utf-8")
    assert khoa_video.so_luong_render() == 3
    monkeypatch.setenv(khoa_video.BIEN_SO_LUONG_RENDER, "2")
    assert khoa_video.so_luong_render() == 2
    for xau in ("0", "-1", "abc", "99"):
        monkeypatch.setenv(khoa_video.BIEN_SO_LUONG_RENDER, xau)
        assert khoa_video.so_luong_render() == 3  # giá trị hỏng của biến thì bỏ, rơi về tệp
    monkeypatch.delenv(khoa_video.BIEN_SO_LUONG_RENDER)
    (tmp_path / "cau-hinh-may.json").write_text("{hỏng", encoding="utf-8")
    assert khoa_video.so_luong_render() == 1


def test_lan_luot_cli_them_workers(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    da_chay: list[list[str]] = []

    def _gia(cmd, **kw):
        da_chay.append(list(cmd))
        assert kw["env"][khoa_video.BIEN_DANG_GIU] == "1"
        return subprocess.CompletedProcess(cmd, 0)

    monkeypatch.setattr(khoa_video.subprocess, "run", _gia)
    monkeypatch.setattr(khoa_video.shutil, "which", lambda name: None)
    assert cli.main(["video", "lan-luot", "--", "node", "/lib/core/render/video.mjs", "phim"]) == 0
    assert da_chay[-1] == ["node", "/lib/core/render/video.mjs", "phim", "--workers", "1"]
    assert cli.main(["video", "lan-luot", "--", "node", "/lib/core/render/video.mjs", "phim", "--workers", "3"]) == 0
    assert da_chay[-1][-2:] == ["--workers", "3"]
    assert cli.main(["video", "lan-luot", "--phieu", "P-12", "--", "ffmpeg", "-i", "a.mp4", "b.mp4"]) == 0
    assert da_chay[-1] == ["ffmpeg", "-i", "a.mp4", "b.mp4"]


def test_lan_luot_ghi_ma_phieu(tmp_path: Path) -> None:
    con = _script(
        tmp_path,
        "lenh_con.py",
        """
        import json
        from ai_office import khoa_video
        print(json.dumps(khoa_video.doc_nguoi_giu(), ensure_ascii=False))
        """,
    )
    r = subprocess.run(
        [sys.executable, "-m", "ai_office.cli", "video", "lan-luot", "--phieu", "PV-7", "--", sys.executable, str(con)],
        env=_env_con(), capture_output=True, text=True, encoding="utf-8", timeout=60,
    )
    assert r.returncode == 0, r.stderr
    nguoi = json.loads(r.stdout.strip().splitlines()[-1])
    assert nguoi["ma_phieu"] == "PV-7"
    assert nguoi["pid"] > 0 and nguoi["bat_dau"]
    assert "lenh_con.py" in nguoi["lenh"]


def _engine_gia(tmp_path: Path, ten: str, noi_dung: str) -> Path:
    eng = tmp_path / "eng"
    scripts = eng / "templates" / "skills" / "autovideo" / "scripts"
    scripts.mkdir(parents=True)
    (scripts / ten).write_text(textwrap.dedent(noi_dung), encoding="utf-8")
    return eng


def test_thoi_gian_cho_khoa_khong_tinh_vao_tran(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_VIDEO_PYTHON", sys.executable)
    eng = _engine_gia(
        tmp_path,
        "dung_khung_doc.py",
        """
        import os, time
        time.sleep(0.5)
        print("dung-xong", os.environ.get("AI_OFFICE_DANG_GIU_KHOA_VIDEO"))
        """,
    )
    sc = _script(tmp_path, "giu.py", _GIU_VA_NGU)
    p1 = subprocess.Popen([sys.executable, str(sc), str(tmp_path / "a.json"), "3"], env=_env_con())
    try:
        _cho_nguoi_giu(tmp_path / "a.json")
        dau = time.monotonic()
        res = video_pipeline.run_autovideo_script("dung_khung_doc.py", [], engine_root=eng, timeout_sec=2)
        da_cho = time.monotonic() - dau
    finally:
        p1.wait(timeout=60)
    assert res["ok"], res
    assert "dung-xong 1" in res["stdout"]
    assert da_cho >= 2.0  # đã chờ lượt lâu hơn cả trần 2 giây mà lệnh vẫn không bị cắt
    assert res.get("cho_luot_s", 0) >= 1.5


def test_script_nhe_khong_giu_khoa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("AI_OFFICE_VIDEO_PYTHON", sys.executable)
    eng = _engine_gia(
        tmp_path,
        "tao_giong.py",
        """
        import os
        print("giong", os.environ.get("AI_OFFICE_DANG_GIU_KHOA_VIDEO"))
        """,
    )
    assert "tao_giong.py" not in video_pipeline.KICH_BAN_NANG
    assert {"dung_khung_doc.py", "dung_clip.py", "ghep_cuoi.py"} <= video_pipeline.KICH_BAN_NANG
    with khoa_video.giu_luot("tien trinh khac", cho_toi_da_s=2):
        pass
    sc = _script(tmp_path, "giu.py", _GIU_VA_NGU)
    p1 = subprocess.Popen([sys.executable, str(sc), str(tmp_path / "a.json"), "3"], env=_env_con())
    try:
        _cho_nguoi_giu(tmp_path / "a.json")
        dau = time.monotonic()
        res = video_pipeline.run_autovideo_script("tao_giong.py", [], engine_root=eng, timeout_sec=20)
        assert time.monotonic() - dau < 2.5  # không chờ lượt
    finally:
        p1.wait(timeout=60)
    assert res["ok"], res
    assert "giong None" in res["stdout"]


def test_lenh_nang_cua_van_phong_giu_khoa(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    giu: list[tuple[str, bool]] = []

    def _gia_run(script_name, extra_args=None, *, cwd=None, engine_root=None, timeout_sec=120, giu_luot_video=None):
        giu.append((script_name, giu_luot_video))
        return {"ok": True, "exit_code": 0, "script": script_name, "python": "py", "stdout": "", "stderr": "", "output": ""}

    monkeypatch.setattr(video_pipeline, "run_autovideo_script", _gia_run)
    guide = tmp_path / "huong-dan-dung.json"
    guide.write_text("{}", encoding="utf-8")
    mp4 = tmp_path / "final.mp4"
    mp4.write_bytes(b"0")
    video_pipeline.video_build_vertical(guide)
    video_pipeline.video_build_vertical(guide, validate_only=True)
    video_pipeline.video_upload_copy(mp4)
    assert giu == [("dung_khung_doc.py", True), ("dung_khung_doc.py", False), ("dung_khung_doc.py", True)]


_TEP_LUAT = [
    "templates/agents/san-xuat.md",
    "templates/agents/media.md",
    "templates/agents/leader.md",
    "templates/modules/san-xuat/DANH-MUC-SKILL.md",
    "templates/modules/san-xuat/skills/dung-video-khung-doc/SKILL.md",
    "templates/modules/san-xuat/skills/dung-video-flow/SKILL.md",
    "templates/kho-skill-ngoai.md",
]


@pytest.mark.parametrize("tep", _TEP_LUAT)
def test_khuon_co_luat_lan_luot(tep: str) -> None:
    chu = (REPO_ROOT / tep).read_text(encoding="utf-8")
    assert "lần lượt" in chu, tep
    assert "ai-office video lan-luot" in chu, tep


def test_khuon_san_xuat_lemo_workers_1() -> None:
    chu = (REPO_ROOT / "templates/agents/san-xuat.md").read_text(encoding="utf-8")
    assert "--workers 1" in chu
    assert "ai-office video lan-luot -- node core/render/video.mjs" in chu
    assert "Không mở nhiều tác vụ con dựng cùng lúc" in chu

