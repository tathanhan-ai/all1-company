"""docs/26 bước 1: đội tự dựng video khung dọc, chủ không gõ lệnh cài.

- Bộ cài: phần giong-doc (edge-tts ghim bản), gói video-co-ban, mức 1 cài kèm video (bỏ bằng -KhongVideo).
- Bộ cài và _common.ps1 bỏ qua AI_OFFICE_HOME cũ trỏ vào AppData khi ở đó không có bản cài thật
  (Claude Desktop giữ biến cũ; một tiến trình mang biến cũ có thể tạo lại thư mục trong kho ảo hoá).
- cap-nhat.ps1 cài bổ sung video-co-ban khi máy thiếu, bỏ bằng -KhongVideo.
- Script autovideo: tự tìm FFmpeg của bộ cài, trong VanPhongAI không gợi ý winget/pip, khớp phụ đề giữ nguyên chữ,
  dựng khung dọc bằng một lệnh FFmpeg (dựng thật khi máy có FFmpeg).
- Cầu nối ai-office video: check-env --muc khung-doc, dung-khung-doc, khop-phu-de.
- Khuôn vai san-xuat và CEO không còn bảo chủ tự cài.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
VPS_DIR = REPO_ROOT / "deploy" / "windows-vps"
SCRIPTS = REPO_ROOT / "templates" / "skills" / "autovideo" / "scripts"
sys.path.insert(0, str(REPO_ROOT / "src"))

windows_only = pytest.mark.skipif(sys.platform != "win32" or shutil.which("powershell") is None, reason="PowerShell 5.1")


def _nap_test_30():
    spec = importlib.util.spec_from_file_location("_t30_helpers", Path(__file__).with_name("test_30_tach_code_va_ban_cai.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ffmpeg_bin() -> Path | None:
    """FFmpeg thật để dựng thử: PATH, hoặc thư mục công cụ của bộ cài trên máy này."""
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return Path(shutil.which("ffmpeg")).parent
    for goc in (os.environ.get("USERPROFILE", ""), str(Path.home())):
        b = Path(goc) / ".ai-office" / "tools" / "ffmpeg" / "bin"
        if (b / "ffmpeg.exe").is_file() or (b / "ffmpeg").is_file():
            return b
    return None


def _env_khong_ffmpeg(tmp_path: Path, co_van_phong: bool) -> dict[str, str]:
    """Môi trường không thấy FFmpeg nào: PATH chỉ còn thư mục hệ thống, hồ sơ người dùng là thư mục tạm."""
    env = dict(os.environ)
    he_thong = [p for p in env.get("PATH", "").split(os.pathsep) if p.lower().startswith(("c:\\windows", "/usr/bin", "/bin"))]
    env["PATH"] = os.pathsep.join(he_thong)
    profile = tmp_path / "profile"
    profile.mkdir(parents=True, exist_ok=True)
    env["USERPROFILE"] = str(profile)
    env["HOME"] = str(profile)
    env.pop("AI_OFFICE_ENGINE_ROOT", None)
    env.pop("AI_OFFICE_ROOT", None)
    if co_van_phong:
        home = tmp_path / "ai-office-home"
        (home / "tools").mkdir(parents=True, exist_ok=True)
        (home / ".ai-office-cai-dat").write_text("x", encoding="utf-8")
        env["AI_OFFICE_HOME"] = str(home)
    else:
        env.pop("AI_OFFICE_HOME", None)
    env["PYTHONUTF8"] = "1"
    return env


def _chay(script: str, args: list[str], env: dict[str, str] | None = None, timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(
        [sys.executable, "-B", str(SCRIPTS / script), *args],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=timeout,
    )


# ---------------------------------------------------------------------------
# Bộ cài
# ---------------------------------------------------------------------------


def test_cai_dat_ps1_has_video_parts_and_pinned_edge_tts() -> None:
    ps1 = (VPS_DIR / "cai-dat.ps1").read_text(encoding="utf-8-sig")
    assert "'giong-doc', 'video-co-ban'" in ps1
    assert "$PhienBanEdgeTts = '7.4.2'" in ps1
    assert "[switch]$KhongVideo" in ps1
    # Mức 1 (mặc định của CAI-DAT-NHANH) cài kèm video, trừ khi -KhongVideo.
    assert "if (-not $KhongVideo) { $canCai += @('ffmpeg', 'giong-doc') }" in ps1
    assert "if ($ph -eq 'video-co-ban') { $canCai += @('ffmpeg', 'giong-doc') }" in ps1
    # FFmpeg tìm cả trong tools\ffmpeg\bin (tiến trình mở trước lúc cài chưa thấy PATH mới).
    assert "function Get-LenhFfmpeg" in ps1
    sh = (VPS_DIR / "cai-dat.sh").read_text(encoding="utf-8")
    assert 'PHIEN_BAN_EDGE_TTS="7.4.2"' in sh and "giong-doc)" in sh and "video-co-ban" in sh


@windows_only
def test_cai_dat_kiem_reports_giong_doc_read_only(tmp_path: Path) -> None:
    home = tmp_path / "home"
    out = tmp_path / "kiem.json"
    env = dict(os.environ)
    env["AI_OFFICE_HOME"] = str(home)
    proc = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-File", str(VPS_DIR / "cai-dat.ps1"),
         "-Muc", "kiem", "-Json", str(out)],
        capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=180,
    )
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "giong-doc" in proc.stdout
    data = json.loads(out.read_text(encoding="utf-8-sig"))
    assert "giong-doc" in data
    assert not home.exists(), "-Muc kiem phải chỉ đọc"


def _user_env_home() -> str:
    if sys.platform != "win32":
        return ""
    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment") as k:
            return str(winreg.QueryValueEx(k, "AI_OFFICE_HOME")[0]).strip()
    except OSError:
        return ""


@windows_only
def test_common_home_skips_stale_appdata_value_recreated_in_app(tmp_path: Path) -> None:
    """Chỗ cũ trong AppData chỉ có secrets\\ (tiến trình mang biến cũ tạo lại): không coi là bản cài."""
    profile = tmp_path / "profile"
    cu = profile / "AppData" / "Local" / "ai-office"
    (cu / "secrets").mkdir(parents=True)
    env = dict(os.environ)
    env["USERPROFILE"] = str(profile)
    env["AI_OFFICE_HOME"] = str(cu)
    common = VPS_DIR / "_common.ps1"
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f". '{common}'; Get-AiOfficeHome"],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
    )
    assert proc.returncode == 0, proc.stderr
    reg = _user_env_home()
    want = reg if reg and Path(reg).resolve() != cu.resolve() else str(profile / ".ai-office")
    assert proc.stdout.strip() == want

    # Có bản cài thật ở chỗ cũ (venv) thì vẫn giữ chỗ cũ.
    (cu / "venv" / "Scripts").mkdir(parents=True)
    (cu / "venv" / "Scripts" / "python.exe").write_bytes(b"")
    proc = subprocess.run(
        ["powershell.exe", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f". '{common}'; Get-AiOfficeHome"],
        capture_output=True, text=True, encoding="utf-8", env=env, timeout=60,
    )
    assert proc.stdout.strip() == str(cu)


STUB_CAI_DAT = """\ufeffparam([string[]]$Phan, [string]$ThuMuc, [string]$EngineRoot)
# video-co-ban
Set-Content -LiteralPath (Join-Path $ThuMuc 'goi-cai-dat.txt') -Value ("Phan=" + ($Phan -join ',') + ";ThuMuc=" + $ThuMuc) -Encoding UTF8
exit 0
"""


@windows_only
@pytest.mark.parametrize("khong_video", [False, True])
def test_cap_nhat_installs_missing_video_tools(tmp_path: Path, khong_video: bool) -> None:
    t30 = _nap_test_30()
    engine = t30._make_engine(tmp_path / "VanPhongAI", "5.0.0")
    zip_path = t30._make_release(tmp_path, "5.1.0")
    # Đổi cai-dat.ps1 trong gói thành bản giả ghi lại tham số (ghi đè, không thêm trùng tên: bản giải nén sẽ hỏng).
    import hashlib
    import zipfile

    ten = "VanPhongAI-v5.1.0/deploy/windows-vps/cai-dat.ps1"
    with zipfile.ZipFile(zip_path) as zf:
        tep = {i.filename: zf.read(i) for i in zf.infolist() if not i.is_dir()}
    with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as zf:
        for k, v in {**tep, ten: STUB_CAI_DAT.encode("utf-8")}.items():
            zf.writestr(k, v)
    digest = hashlib.sha256(zip_path.read_bytes()).hexdigest()
    Path(f"{zip_path}.sha256").write_text(f"{digest}  {zip_path.name}\n", encoding="utf-8")

    home = tmp_path / "home"
    home.mkdir()
    args = ["-Goi", str(zip_path), "-ThuMucCai", str(engine), "-BoQuaDichVu"]
    if khong_video:
        args.append("-KhongVideo")
    dry = t30._run_ps("cap-nhat.ps1", args + ["-DryRun"], home)
    assert dry.returncode == 0, dry.stdout + dry.stderr
    assert ("bỏ qua (-KhongVideo)" if khong_video else "sẽ cài bổ sung") in dry.stdout

    proc = t30._run_ps("cap-nhat.ps1", args, home, {"PATH": os.environ.get("SystemRoot", r"C:\Windows") + r"\System32;" + os.environ.get("SystemRoot", r"C:\Windows") + r"\System32\WindowsPowerShell\v1.0"})
    assert proc.returncode == 0, proc.stdout + proc.stderr
    ghi = home / "goi-cai-dat.txt"
    if khong_video:
        assert not ghi.exists()
    else:
        noi_dung = ghi.read_text(encoding="utf-8-sig")
        assert "Phan=video-co-ban" in noi_dung and str(home) in noi_dung


# ---------------------------------------------------------------------------
# Script autovideo
# ---------------------------------------------------------------------------


def test_kiem_moi_truong_in_van_phong_ai_never_suggests_winget_or_pip(tmp_path: Path) -> None:
    env = _env_khong_ffmpeg(tmp_path, co_van_phong=True)
    out = tmp_path / "kiem.json"
    proc = _chay("kiem_moi_truong.py", ["--muc", "khung-doc", "--json", str(out)], env)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    data = json.loads(out.read_text(encoding="utf-8"))
    assert data["van_phong_ai"] is True
    assert "video-co-ban" in data["phan_thieu"]
    cach = " ".join(x["cach_cai"] for x in data["muc"] if not x["ok"])
    assert "winget install" not in cach and "pip install" not in cach
    assert "KẸT THIEU_CONG_CU" in proc.stdout

    # Ngoài VanPhongAI vẫn giữ lời khuyên cũ cho người dùng skill độc lập.
    env2 = _env_khong_ffmpeg(tmp_path / "ngoai", co_van_phong=False)
    out2 = tmp_path / "kiem2.json"
    proc2 = _chay("kiem_moi_truong.py", ["--muc", "khung-doc", "--json", str(out2)], env2)
    data2 = json.loads(out2.read_text(encoding="utf-8"))
    assert data2["van_phong_ai"] is False and data2["phan_thieu"] == []
    assert proc2.returncode == 0


def test_chung_finds_installer_ffmpeg_when_path_lacks_it(tmp_path: Path) -> None:
    env = _env_khong_ffmpeg(tmp_path, co_van_phong=True)
    bin_dir = Path(env["AI_OFFICE_HOME"]) / "tools" / "ffmpeg" / "bin"
    bin_dir.mkdir(parents=True)
    duoi = ".exe" if os.name == "nt" else ""
    for ten in ("ffmpeg", "ffprobe"):
        (bin_dir / (ten + duoi)).write_bytes(b"")
    code = ("import sys; sys.path.insert(0, %r); import _chung as C, shutil; "
            "print(shutil.which('ffmpeg') or 'KHONG')") % str(SCRIPTS)
    proc = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, encoding="utf-8", env=env, timeout=60)
    assert proc.returncode == 0, proc.stderr
    assert Path(proc.stdout.strip()).parent == bin_dir


def _srt(ds: list[tuple[float, float, str]]) -> str:
    def m(t: float) -> str:
        ms = int(round(t * 1000))
        return "%02d:%02d:%02d,%03d" % (ms // 3600000, ms // 60000 % 60, ms // 1000 % 60, ms % 1000)
    return "\n".join("%d\n%s --> %s\n%s\n" % (i, m(a), m(b), c) for i, (a, b, c) in enumerate(ds, 1))


def test_khop_phu_de_keeps_text_and_follows_voice(tmp_path: Path) -> None:
    (tmp_path / "phu-de.srt").write_text(_srt([
        (0, 1.5, "Khách nhắn hỏi, shop rep"), (1.5, 3.0, "chậm là khách chê."),
        (3.0, 5.0, "Tin nhắn cứ nằm đó."),
    ]), encoding="utf-8")
    (tmp_path / "giong.json").write_text(json.dumps({"doan": [
        {"id": "c01", "text": "Khách nhắn hỏi, shop rep chậm là khách chê.", "bat_dau": 0.0, "ket_thuc": 3.5},
        {"id": "c02", "text": "Tin nhắn cứ nằm đó.", "bat_dau": 3.8, "ket_thuc": 6.1},
    ]}, ensure_ascii=False), encoding="utf-8")
    proc = _chay("khop_phu_de.py", ["--phu-de", str(tmp_path / "phu-de.srt"), "--giong", str(tmp_path / "giong.json"),
                                    "-o", str(tmp_path / "khop.srt")])
    assert proc.returncode == 0, proc.stdout + proc.stderr
    spec = importlib.util.spec_from_file_location("khop_phu_de", SCRIPTS / "khop_phu_de.py")
    kpd = importlib.util.module_from_spec(spec)
    sys.path.insert(0, str(SCRIPTS))
    spec.loader.exec_module(kpd)
    goc = kpd.doc_srt(str(tmp_path / "phu-de.srt"))
    khop = kpd.doc_srt(str(tmp_path / "khop.srt"))
    assert [x["chu"] for x in khop] == [x["chu"] for x in goc]
    assert khop[0]["bat_dau"] == 0.0
    assert abs(khop[1]["ket_thuc"] - 3.5) < 0.01          # câu 1 hết đúng lúc giọng câu 1 hết
    assert abs(khop[2]["bat_dau"] - 3.8) < 0.01 and abs(khop[2]["ket_thuc"] - 6.1) < 0.01

    # Chữ phụ đề lệch lời đọc: dừng mã 2, không ghi bừa.
    (tmp_path / "le.srt").write_text(_srt([(0, 2, "Một câu hoàn toàn khác hẳn lời đọc ở trên kia")]), encoding="utf-8")
    proc = _chay("khop_phu_de.py", ["--phu-de", str(tmp_path / "le.srt"), "--giong", str(tmp_path / "giong.json"),
                                    "-o", str(tmp_path / "le-khop.srt")])
    assert proc.returncode == 2 and "lệch lời đọc" in proc.stderr


def _hdd(tmp_path: Path, **them) -> Path:
    hdd = {"khung": "1080x1920", "fps": 30, "nen": "#F8FAF7", "tieu_de": "Thử tiếng Việt", "ten_kenh": "kenh",
           "canh": [{"tu": 0, "den": 1.5, "nen": "#047857"}, {"tu": 1.5, "den": 3, "nen": "#1F2937"}], "do_dai": 3}
    hdd.update(them)
    p = tmp_path / "huong-dan-dung.json"
    p.write_text(json.dumps(hdd, ensure_ascii=False), encoding="utf-8")
    return p


def test_dung_khung_doc_validates_guide(tmp_path: Path) -> None:
    ok = _chay("dung_khung_doc.py", [str(_hdd(tmp_path)), "--kiem"])
    assert ok.returncode == 0, ok.stdout + ok.stderr
    assert "2 cảnh" in ok.stdout

    ho = _chay("dung_khung_doc.py", [str(_hdd(tmp_path, canh=[{"tu": 0, "den": 2, "nen": "#000000"},
                                                                {"tu": 2.5, "den": 3, "nen": "#000000"}])), "--kiem"])
    assert ho.returncode == 2 and "nối liền" in ho.stderr
    thieu = _chay("dung_khung_doc.py", [str(_hdd(tmp_path, canh=[{"tu": 0, "den": 3, "hinh": "khong-co.png"}])), "--kiem"])
    assert thieu.returncode == 2 and "không thấy tệp hình" in thieu.stderr
    mau = _chay("dung_khung_doc.py", [str(_hdd(tmp_path, nen="xanh")), "--kiem"])
    assert mau.returncode == 2 and "#RRGGBB" in mau.stderr


def test_dung_khung_doc_filtergraph_counts_inputs_not_arguments(tmp_path: Path) -> None:
    """Chỉ số đầu vào FFmpeg phải đếm theo đầu vào (lỗi cũ: đếm theo số tham số -> 'Invalid file index')."""
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("dung_khung_doc", SCRIPTS / "dung_khung_doc.py")
    dkd = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dkd)
    (tmp_path / "hinh.png").write_bytes(b"\x89PNG")
    (tmp_path / "logo.png").write_bytes(b"\x89PNG")
    (tmp_path / "giong.wav").write_bytes(b"RIFF")
    cfg = dkd.doc_huong_dan(str(_hdd(tmp_path, canh=[{"tu": 0, "den": 2, "hinh": "hinh.png"}, {"tu": 2, "den": 3, "nen": "#000000"}],
                                     logo={"tep": "logo.png", "tu": 1, "cao": 100}, giong="giong.wav")))
    lenh = dkd.dung_lenh(cfg, 3.0, "final.mp4")
    so_vao = lenh.count("-i")
    loc = lenh[lenh.index("-filter_complex") + 1]
    assert so_vao == 3
    assert "[0:v]" in loc and "[1:v]" in loc and "[2:a]" in loc
    assert "ass=chu.ass:fontsdir=phong" in loc


@pytest.mark.skipif(_ffmpeg_bin() is None, reason="máy không có FFmpeg (bộ cài chưa cài phần video-co-ban)")
def test_dung_khung_doc_renders_vietnamese_sample_and_upload_copy(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    env = dict(os.environ)
    env["PATH"] = str(_ffmpeg_bin()) + os.pathsep + env.get("PATH", "")
    tu_kiem = _chay("dung_khung_doc.py", ["--tu-kiem", str(tmp_path / "thu"), "--json", str(tmp_path / "thu.json")], env)
    assert tu_kiem.returncode == 0, tu_kiem.stdout + tu_kiem.stderr
    kq = json.loads((tmp_path / "thu.json").read_text(encoding="utf-8"))
    assert kq["dat"] is True and kq["rong"] == 1080 and kq["cao"] == 1920 and kq["co_tieng"]
    assert Path(kq["khung"][0]).is_file()

    # Bản đăng <= 9,5 MB, kể cả khi giới hạn nhỏ hơn nhiều so với bản cuối.
    sys.path.insert(0, str(SCRIPTS))
    spec = importlib.util.spec_from_file_location("dung_khung_doc", SCRIPTS / "dung_khung_doc.py")
    dkd = importlib.util.module_from_spec(spec)
    monkeypatch.setenv("PATH", env["PATH"])
    spec.loader.exec_module(dkd)
    tam = tmp_path / "tam"
    tam.mkdir()
    mb = dkd.xuat_ban_dang(Path(kq["tep"]), tmp_path / "ban-dang.mp4", tam, 3.0, gioi_han_mb=0.3)
    assert mb <= 0.3 and (tmp_path / "ban-dang.mp4").is_file()


# ---------------------------------------------------------------------------
# Cầu nối ai-office video
# ---------------------------------------------------------------------------


def test_video_bridge_scope_and_new_commands(tmp_path: Path, capsys: pytest.CaptureFixture[str]) -> None:
    from ai_office import video_pipeline as vp

    with pytest.raises(ValueError):
        vp.video_check_env(engine_root=REPO_ROOT, scope="sai")
    res = vp.video_build_vertical(_hdd(tmp_path), validate_only=True, engine_root=REPO_ROOT)
    assert res["ok"], res["output"]
    assert res["report"]["hop_le"] is True
    with pytest.raises(ValueError):
        vp.video_build_vertical(_hdd(tmp_path), frames=99, engine_root=REPO_ROOT)
    with pytest.raises(FileNotFoundError):
        vp.video_match_subtitles(tmp_path / "khong.srt", tmp_path / "g.json", tmp_path / "o.srt", engine_root=REPO_ROOT)

    from ai_office import cli

    ws = tmp_path / "ws"
    ws.mkdir()
    assert cli.main(["video", "dung-khung-doc", str(_hdd(tmp_path)), "--kiem", "--workspace", str(ws)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["report"]["so_canh"] == 2
    assert cli.main(["video", "check-env", "--muc", "khung-doc", "--workspace", str(ws)]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["scope"] == "khung-doc" and isinstance(out["missing_parts"], list)


# ---------------------------------------------------------------------------
# Khuôn vai và luật
# ---------------------------------------------------------------------------


def test_templates_never_tell_owner_to_install_by_hand() -> None:
    san_xuat = (REPO_ROOT / "templates" / "agents" / "san-xuat.md").read_text(encoding="utf-8")
    assert "lệnh cài để chủ tự chạy" not in san_xuat and "npx --no-install" not in san_xuat
    assert "KẸT THIEU_CONG_CU" in san_xuat
    ceo = (REPO_ROOT / "templates" / "agents" / "ceo.md").read_text(encoding="utf-8")
    assert "THIEU_CONG_CU" in ceo and "Bật / Tắt Chuyên Viên Mở Rộng" in ceo
    for skill in ("doc-loi-tieng-viet", "chuan-bi-hinh", "dung-video-khung-doc"):
        t = (REPO_ROOT / "templates" / "modules" / "san-xuat" / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        assert "KẸT THIEU_CONG_CU" in t, skill
        assert "ghi đúng một lệnh cài" not in t and "gợi ý chủ chạy" not in t and "Đường dựng" not in t, skill
        assert "`pip install -U edge-tts`" not in t and "winget install" not in t, skill
    dung = (REPO_ROOT / "templates" / "modules" / "san-xuat" / "skills" / "dung-video-khung-doc" / "SKILL.md").read_text(encoding="utf-8")
    assert "ai-office video dung-khung-doc" in dung and "--ban-dang" in dung
    media = (REPO_ROOT / "templates" / "skills" / "video-mot-khung-hinh" / "SKILL.md").read_text(encoding="utf-8")
    assert "huong-dan-dung.json" in media
    luat = (REPO_ROOT / "templates" / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    assert "KẸT THIEU_CONG_CU" in luat
    phong = REPO_ROOT / "templates" / "skills" / "autovideo" / "phong-chu"
    assert (phong / "BeVietnamPro-Bold.ttf").is_file() and (phong / "OFL-BeVietnamPro.txt").is_file()
    assert (phong / "NotoSans-VF.ttf").is_file() and (phong / "OFL-NotoSans.txt").is_file()


def test_flow_chi_ghi_mo_hinh_dang_co_va_video_lo_tuan_dang_duoc_len_facebook() -> None:
    tpl = REPO_ROOT / "templates"
    flow = (tpl / "skills" / "autovideo" / "tools" / "flow.md").read_text(encoding="utf-8")
    assert "Omni Flash 1.2" in flow and "Veo 3.1 Lite" in flow
    # Hai bản đã bị Google rút không còn được nhắc như lựa chọn.
    for cu in ("Veo 3.1 Fast", "Lite/Fast", "Quality"):
        assert cu not in flow, cu
    dung = (tpl / "modules" / "san-xuat" / "skills" / "dung-video-khung-doc" / "SKILL.md").read_text(encoding="utf-8")
    # Bỏ trần 9,5 MB (10/12/2026): lô bài dùng bản gốc final.mp4, bản nén chỉ là tuỳ chọn.
    assert "final.mp4" in dung and "300 MB" in dung and "≤ 9,5 MB" not in dung
    assert "20% đáy khung" in dung and "1536" in dung
    # Thiết kế 27: thước phim che 35% phía dưới, nên riêng phụ đề phải cao hơn mức đó.
    lo_tuan = dung.split("## Video cho lô bài tuần")[1].split("\n## ")[0]
    assert "35% đáy khung" in lo_tuan and "1248" in lo_tuan


def test_san_xuat_chat_delegates_commands_to_subagent() -> None:
    """Lỗi thật trên all1: đoạn chat Sản xuất video (chạy dưới hồ sơ CEO, không Bash) xin chủ cấp công cụ.

    Lệnh dựng phải chạy trong tác vụ con san-xuat (có Bash); khuôn phải nói rõ, không để đoạn chat xin chủ.
    """
    tpl = REPO_ROOT / "templates"
    san_xuat = (tpl / "agents" / "san-xuat.md").read_text(encoding="utf-8")
    assert "## Chạy lệnh ở đâu" in san_xuat and 'subagent_type: "san-xuat"' in san_xuat
    assert "Không báo \"thiếu công cụ chạy lệnh\"" in san_xuat
    nhan_vai = (tpl / "skills" / "nhan-vai" / "SKILL.md").read_text(encoding="utf-8")
    assert "`subagent_type` là tên vai" in nhan_vai
    ceo = (tpl / "agents" / "ceo.md").read_text(encoding="utf-8")
    assert "không có công cụ chạy lệnh" in ceo and "Chạy lệnh ở đâu" in ceo
    for skill in ("doc-loi-tieng-viet", "chuan-bi-hinh", "dung-video-khung-doc"):
        t = (tpl / "modules" / "san-xuat" / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
        assert "tác vụ con `san-xuat`" in t, skill
    # Hồ sơ san-xuat vẫn để mở Bash cho tác vụ con; hồ sơ CEO vẫn cấm Bash.
    assert "disallowedTools: NotebookEdit, WebSearch, WebFetch" in san_xuat
    assert "disallowedTools: Bash, NotebookEdit" in ceo


def test_bundled_fonts_are_used_not_downloaded() -> None:
    """Lỗi thật trên all1: CEO bảo chủ tải Noto Sans từ fonts.google.com rồi tự tải bằng Invoke-WebRequest."""
    tpl = REPO_ROOT / "templates"
    for rel in ("agents/ceo.md", "agents/san-xuat.md", "modules/san-xuat/DANH-MUC-SKILL.md",
                "modules/san-xuat/skills/chuan-bi-hinh/SKILL.md", "modules/san-xuat/skills/dung-video-khung-doc/SKILL.md",
                "skills/bo-nhan-dien-thuong-hieu/SKILL.md", "wiki/bo-nhan-dien.md"):
        t = (tpl / rel).read_text(encoding="utf-8")
        assert "fonts.google.com" not in t, rel
    for rel in ("agents/ceo.md", "agents/san-xuat.md", "skills/bo-nhan-dien-thuong-hieu/SKILL.md", "wiki/bo-nhan-dien.md",
                "modules/san-xuat/skills/chuan-bi-hinh/SKILL.md"):
        t = (tpl / rel).read_text(encoding="utf-8")
        assert ".claude/skills/autovideo/phong-chu/" in t, rel
    ceo = (tpl / "agents" / "ceo.md").read_text(encoding="utf-8")
    assert "`Invoke-WebRequest`" in ceo
    bo_nd = (tpl / "skills" / "bo-nhan-dien-thuong-hieu" / "SKILL.md").read_text(encoding="utf-8")
    assert "Be Vietnam Pro, Roboto, Inter" not in bo_nd

    # upgrade-company đưa thư mục phông mới vào skill autovideo của công ty đã bật san-xuat (tệp nhị phân cũng được quản lý).
    phong = sorted((tpl / "skills" / "autovideo" / "phong-chu").glob("*.ttf"))
    assert {p.name for p in phong} >= {"BeVietnamPro-Bold.ttf", "BeVietnamPro-Regular.ttf", "NotoSans-VF.ttf"}


@pytest.mark.parametrize("chu_da_sua", [False, True])
def test_san_xuat_model_fixed_to_opus_on_upgrade(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys, chu_da_sua: bool) -> None:
    """Chủ chốt 2026-12-07: vai Sản xuất video cố định opus. Công ty cũ (model: sonnet) phải lên opus khi upgrade-company,
    kể cả khi chủ đã tự sửa thân hồ sơ (khi đó chỉ dòng model đổi, thân giữ nguyên). Vai khác vẫn giữ model của công ty."""
    from ai_office import cli
    from ai_office.roster_catalog import CANONICAL_ROLE_BY_SLUG, FIXED_MODEL_ROLES
    from ai_office.workspace_manager import init_company_workspace
    from ai_office.workspace_upgrade import apply_company_upgrade, plan_company_upgrade

    assert FIXED_MODEL_ROLES["san-xuat"] == "opus"
    assert CANONICAL_ROLE_BY_SLUG["san-xuat"]["default_model"] == "opus"
    assert "\nmodel: opus\n" in (REPO_ROOT / "templates" / "agents" / "san-xuat.md").read_text(encoding="utf-8")

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    engine = tmp_path / "engine"
    shutil.copytree(REPO_ROOT / "templates", engine / "templates")
    ws = init_company_workspace(slug="sx-co", display_name="SX Co", workspace_path=tmp_path / "sx-co",
                                industry_template="b2b-dich-vu", engine_root=engine)
    wroot = Path(ws["workspace_path"])
    assert cli.main(["--workspace", str(wroot), "enable-role", "san-xuat", "--dept", "Hình ảnh và Video"]) == 0
    capsys.readouterr()

    agent = wroot / ".claude" / "agents" / "san-xuat.md"
    goc = wroot / "luu-tru" / "khuon-goc" / ".claude" / "agents" / "san-xuat.md"
    assert agent.is_file()
    # Giả lập công ty bật vai từ bản cũ: hồ sơ và bản gốc đều ghi model: sonnet.
    for f in (agent, goc):
        if f.is_file():
            f.write_text(f.read_text(encoding="utf-8").replace("model: opus", "model: sonnet", 1), encoding="utf-8", newline="\n")
    if chu_da_sua:
        agent.write_text(agent.read_text(encoding="utf-8") + "\n<!-- luật riêng của chủ -->\n", encoding="utf-8", newline="\n")

    plan = plan_company_upgrade(wroot, engine)
    assert plan["fixed_model_changes"].get("san-xuat") == {"from": "sonnet", "to": "opus"}
    item = next(x for x in plan["items"] if x["rel_path"] == ".claude/agents/san-xuat.md")
    assert item["fixed_model"] == "opus" and item["preserved_model"] is None

    res = apply_company_upgrade(wroot, engine)
    assert res["fixed_models"].get("san-xuat") == "opus"
    assert "san-xuat" not in res["preserved_models"]
    text = agent.read_text(encoding="utf-8")
    assert "\nmodel: opus\n" in text and "model: sonnet" not in text
    if chu_da_sua:
        assert "<!-- luật riêng của chủ -->" in text, "chỉ dòng model đổi, thân hồ sơ chủ sửa phải giữ nguyên"

    # Lần nâng cấp sau: không còn gì đổi bộ não.
    assert plan_company_upgrade(wroot, engine)["fixed_model_changes"] == {}
