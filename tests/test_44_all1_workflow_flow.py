"""ALL1 WorkFlow (TTA VideoFlow) trong phòng Hình ảnh & Video (docs/26).

Media soạn bảng cảnh (`bang-canh-flow`), vai Sản xuất video nạp, chạy, xuất qua MCP `tta-videoflow`
(`dung-video-flow`). Chạy Google Flow tốn tín dụng của chủ: Làn Đỏ. Gói VanPhongAI không đóng kèm ứng dụng,
máy chủ MCP (AGPL-3.0) hay bộ skill của TTA; bộ cài và `check-env --muc flow` chỉ kiểm.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from ai_office import roster_catalog
from ai_office.video_pipeline import CHECK_ENV_SCOPES

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "templates"
KIEM = TPL / "skills" / "autovideo" / "scripts" / "kiem_moi_truong.py"
MCP_DENY = "mcp__tta-videoflow__*"


def _front(path: Path) -> dict:
    return yaml.safe_load(path.read_text(encoding="utf-8").split("---\n", 2)[1])


def _deny(fm: dict) -> set[str]:
    return {t.strip() for t in str(fm.get("disallowedTools", "")).split(",") if t.strip()}


def test_only_san_xuat_may_use_the_videoflow_mcp() -> None:
    for p in sorted((TPL / "agents").glob("*.md")):
        deny = _deny(_front(p))
        if p.stem == "san-xuat":
            assert not any(t.startswith("mcp__tta-videoflow") for t in deny)
        else:
            assert MCP_DENY in deny, p.name
    form = (TPL / "forms" / "ho-so-nhan-su.md").read_text(encoding="utf-8")
    assert MCP_DENY in re.search(r"(?m)^disallowedTools: .*$", form).group(0)


def test_new_skills_are_wired_to_their_roles() -> None:
    roles = roster_catalog.CANONICAL_ROLE_BY_SLUG
    assert "bang-canh-flow" in roles["media"]["default_skills"]
    assert "dung-video-flow" in roles["san-xuat"]["default_skills"]
    assert _front(TPL / "agents" / "media.md")["skills"] == list(roles["media"]["default_skills"])
    assert _front(TPL / "agents" / "san-xuat.md")["skills"] == list(roles["san-xuat"]["default_skills"])
    assert (TPL / "skills" / "bang-canh-flow" / "SKILL.md").is_file()
    assert (TPL / "modules" / "san-xuat" / "skills" / "dung-video-flow" / "SKILL.md").is_file()
    bots = (TPL / "ops" / "bots.md").read_text(encoding="utf-8")
    assert "| `media` | `bang-canh-flow` | 1 | 0 | |" in bots


def test_tao_video_flow_gates_credits_and_never_toggles_the_app() -> None:
    sk = (TPL / "modules" / "san-xuat" / "skills" / "dung-video-flow" / "SKILL.md").read_text(encoding="utf-8")
    for must in ("tác vụ con `san-xuat`", "mcp_rules", "videoflow_version", "flow_status", "flow_set_plan",
                 "flow_get_plan", "estimatedCredits", "CHỜ DUYỆT", "spend_money", "creditCap", "flow_wait_plan",
                 "flow_export_project", "ai-office video ban-dang", "qa-delivery", "check-env --muc flow",
                 "KẸT CHO_CHU", "KẸT THIEU_CONG_CU: videoflow", "Không gọi `flow_run_tool`",
                 "Không bật hay tắt Tự động hóa", "automation.json"):
        assert must in sk, must
    # Mỗi lượt chạy có lời duyệt kèm số tín dụng; lượt đầu chỉ C01.
    assert "Nạp C01 trước" in sk and "không quá trần chủ đã duyệt" in sk
    media = (TPL / "skills" / "bang-canh-flow" / "SKILL.md").read_text(encoding="utf-8")
    for must in ("flow_set_plan", "32 đến 35", "NV1:", "no text", "không gọi công cụ của MCP `tta-videoflow`",
                 "Không đổi một chữ của lời thoại đã duyệt", "văn bản cho phép dùng mặt"):
        assert must in media, must
    ceo = (TPL / "agents" / "ceo.md").read_text(encoding="utf-8")
    buoc15 = re.search(r"(?m)^15\. .*$", ceo).group(0)
    for must in ("bang-canh-flow", "dung-video-flow", "spend_money", "KẸT CHO_CHU", "-Phan videoflow", "không bật Tự động hóa"):
        assert must in buoc15, must
    luat = (TPL / "LUAT-CHUNG.md").read_text(encoding="utf-8").split("## 9.", 1)[1].split("## 10.", 1)[0]
    assert "tta-videoflow" in luat and "spend_money" in luat
    san_xuat = (TPL / "agents" / "san-xuat.md").read_text(encoding="utf-8")
    assert "phiếu `loai_viec: dung-video-flow`" in san_xuat and "Không gọi `flow_run_tool`" in san_xuat


def test_package_ships_no_tta_binaries_or_tta_flow_verbatim() -> None:
    tracked = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True).stdout.splitlines()
    assert not [f for f in tracked if re.search(r"tta-videoflow-mcp|VCRUNTIME140\.dll", f, re.I)]
    assert not (TPL / "skills" / "tta-flow").exists()
    assert not (TPL / "skills" / "humanizer").exists()
    assert not (TPL / "skills" / "autovideo" / "scripts" / "mo_chrome.py").exists()
    for p in TPL.rglob("*.md"):
        text = p.read_text(encoding="utf-8")
        assert "Tiểu Mẫn Nhi" not in text and "nbang" not in text, p
    notices = (ROOT / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")
    assert "jub0t/Concat" in notices and "AGPL-3.0" in notices
    assert notices == (TPL / "THIRD-PARTY-NOTICES.md").read_text(encoding="utf-8")


def test_check_env_flow_scope_is_exposed() -> None:
    assert "flow" in CHECK_ENV_SCOPES
    assert '"enum": ["day-du", "khung-doc", "flow"]' in (ROOT / "src" / "ai_office" / "mcp_server.py").read_text(encoding="utf-8")


def _run_kiem(tmp_path: Path, home: Path, company: Path) -> dict:
    env = {k: v for k, v in os.environ.items() if not k.startswith(("AI_OFFICE", "TTA_"))}
    env.update({"USERPROFILE": str(home), "HOME": str(home), "APPDATA": str(home / "AppData" / "Roaming"),
                "LOCALAPPDATA": str(home / "AppData" / "Local"), "ProgramFiles": str(home / "pf"),
                "ProgramFiles(x86)": str(home / "pf86"), "AI_OFFICE_ROOT": str(company), "PYTHONUTF8": "1"})
    out = tmp_path / "kq.json"
    subprocess.run([sys.executable, str(KIEM), "--muc", "flow", "--json", str(out)], cwd=company, env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180, check=True)
    return json.loads(out.read_text(encoding="utf-8"))


def test_kiem_flow_reports_missing_parts_without_install_commands(tmp_path: Path) -> None:
    home, company = tmp_path / "home", tmp_path / "cty"
    home.mkdir()
    company.mkdir()
    kq = _run_kiem(tmp_path, home, company)
    muc = {m["ten"]: m for m in kq["muc"]}
    assert muc["MCP tta-videoflow"]["ok"] is False
    assert muc["MCP tta-videoflow đã đăng ký với Claude"]["ok"] is False
    assert "videoflow" in kq["phan_thieu"]
    cach = muc["MCP tta-videoflow"]["cach_cai"]
    assert "chủ tự cài" in cach and "KẸT THIEU_CONG_CU: videoflow" in cach
    assert "winget" not in cach and "pip" not in cach and "-Phan videoflow" not in cach
    assert kq["luu_y"] == []


def test_kiem_flow_finds_app_mcp_registration_and_shadowing_skill(tmp_path: Path) -> None:
    home, company = tmp_path / "home", tmp_path / "cty"
    exe = home / "TTA-VideoFlow-MCP" / ("tta-videoflow-mcp" + (".exe" if os.name == "nt" else ""))
    exe.parent.mkdir(parents=True)
    exe.write_bytes(b"")  # chỉ kiểm có tệp, không chạy
    (home / ".claude.json").write_text(json.dumps({"mcpServers": {"tta-videoflow": {"command": str(exe)}}}), encoding="utf-8")
    for d in (home / ".claude" / "skills" / "autovideo", company / ".claude" / "skills" / "autovideo"):
        d.mkdir(parents=True)
        (d / "SKILL.md").write_text("---\nname: autovideo\n---\n", encoding="utf-8")
    if os.name == "nt":
        (home / "AppData" / "Local" / "Programs" / "TTA VideoFlow").mkdir(parents=True)
    kq = _run_kiem(tmp_path, home, company)
    muc = {m["ten"]: m for m in kq["muc"]}
    assert muc["MCP tta-videoflow"]["ok"] is True
    assert muc["MCP tta-videoflow đã đăng ký với Claude"]["ok"] is True
    if os.name == "nt":
        assert muc["Ứng dụng ALL1 WorkFlow (TTA VideoFlow)"]["ok"] is True
    assert "videoflow" not in kq["phan_thieu"]
    assert kq["luu_y"] == ["Skill autovideo mức máy"]
    assert "đè bản autovideo của công ty" in muc["Skill autovideo mức máy"]["chi_tiet"]


def test_installer_videoflow_part_only_checks() -> None:
    ps1 = (ROOT / "deploy" / "windows-vps" / "cai-dat.ps1").read_text(encoding="utf-8-sig")
    assert "'video-co-ban', 'videoflow')]" in ps1
    body = ps1.split("function Show-KiemVideoflow {", 1)[1].split("\n}\n", 1)[0]
    for banned in ("mcp add", "WriteAllText", "Set-Content", "Copy-Item", "Remove-Item", "Start-Process",
                   "Invoke-WebRequest", "& $mcp", "Get-Content"):
        assert banned not in body, banned
    assert "if ($ph -eq 'videoflow') { $kiemFlow = $true; continue }" in ps1


@pytest.mark.skipif(os.name != "nt" or not shutil.which("powershell"), reason="cần Windows PowerShell")
def test_installer_videoflow_part_runs_read_only(tmp_path: Path) -> None:
    home = tmp_path / "home"
    (home / "AppData" / "Local").mkdir(parents=True)
    (home / "AppData" / "Roaming").mkdir(parents=True)
    env = dict(os.environ, USERPROFILE=str(home), APPDATA=str(home / "AppData" / "Roaming"),
               LOCALAPPDATA=str(home / "AppData" / "Local"), ProgramFiles=str(home / "pf"))
    env.pop("TTA_VIDEOFLOW_MCP", None)
    r = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File",
                        str(ROOT / "deploy" / "windows-vps" / "cai-dat.ps1"), "-Phan", "videoflow", "-ThuMuc", str(tmp_path / "ai"), "-DryRun", "-GiuSkillTta"],
                       env=env, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=120)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "kiểm và nối" in r.stdout and "Chủ tự cài" in r.stdout
    assert not (tmp_path / "ai").exists()  # không tạo thư mục công cụ
    assert sorted(p.name for p in home.iterdir()) == ["AppData"]


def test_templates_follow_owner_decisions_on_all1() -> None:
    """Phiếu 261207-16, 261208-01 của all1: tên skill dung-video-flow, ô duong_dung, nhân vật AI khi chủ cho phép,
    luật công ty thắng rules của MCP, CEO không tự sửa .claude/."""
    sk = (TPL / "modules" / "san-xuat" / "skills" / "dung-video-flow" / "SKILL.md").read_text(encoding="utf-8")
    assert _front(TPL / "modules" / "san-xuat" / "skills" / "dung-video-flow" / "SKILL.md")["name"] == "dung-video-flow"
    for must in ("duong_dung: flow", "luật công ty và phiếu thắng", "use_real_person_likeness_or_quote",
                 "không giống người thật nào", "câu hỏi ghi vào phiếu"):
        assert must in sk, must
    assert not (TPL / "modules" / "san-xuat" / "skills" / "tao-video-flow").exists()
    media = (TPL / "skills" / "bang-canh-flow" / "SKILL.md").read_text(encoding="utf-8")
    assert "prompt-chan-dung.md" in media and "duong_dung: flow" in media
    wiki = (TPL / "wiki" / "kenh-tai-nguyen.md").read_text(encoding="utf-8")
    assert "| Nhân vật do AI tạo (video Google Flow) |" in wiki
    san_xuat = (TPL / "agents" / "san-xuat.md").read_text(encoding="utf-8")
    assert "Ô `duong_dung` của phiếu chọn đường dựng" in san_xuat and "luật công ty thắng" in san_xuat
    ceo = (TPL / "agents" / "ceo.md").read_text(encoding="utf-8")
    assert "Không tự Edit hay Write vào `.claude/`" in ceo and "duong_dung: flow" in ceo


# ---- Task 6: kiem_flow đọc trạng thái thật (trang_thai được giả, không chạy tta-videoflow-mcp)

def _nap_kiem():
    import importlib.util

    sys.path.insert(0, str(KIEM.parent))
    spec = importlib.util.spec_from_file_location("kiem_moi_truong_t6", KIEM)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def _ba_dong(ds: list[dict]) -> dict:
    ten = ("ALL1 WorkFlow đang phục vụ", "Google Flow đã đăng nhập", "Thư mục làm việc ALL1 WorkFlow",
           "Đường dẫn ứng dụng cho watchdog")
    return {x["ten"]: x for x in ds if x["ten"] in ten}


def _cong_ty_co_flow(tmp_path: Path, monkeypatch) -> Path:
    from ai_office import desktop_watchdog

    thu_muc = tmp_path / "VanPhongAI-Flow" / "cty"
    (thu_muc / "du-an" / "nen").mkdir(parents=True)
    cty = tmp_path / "cty"
    cty.mkdir()
    (cty / "company.json").write_text(json.dumps({"video_flow": {"kieu_a": False, "thu_muc": str(thu_muc)}}), encoding="utf-8")
    monkeypatch.setattr(desktop_watchdog, "active_workspace", lambda: cty)
    return cty


def test_kiem_flow_co_ba_dong_trang_thai_khi_co_ai_office(tmp_path: Path, monkeypatch) -> None:
    from ai_office import all1_workflow

    _cong_ty_co_flow(tmp_path, monkeypatch)
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home-trong"))
    monkeypatch.setattr(all1_workflow, "trang_thai", lambda **kw: {
        "trang_thai": "phuc_vu", "open_project": "nen", "logged_in": True, "chi_tiet": "Đang phục vụ."})
    dong = _ba_dong(_nap_kiem().kiem_flow())
    assert len(dong) == 4
    assert dong["Đường dẫn ứng dụng cho watchdog"]["ok"] is False and dong["Đường dẫn ứng dụng cho watchdog"]["bat_buoc"] is False
    assert all(x["ok"] is True for k, x in dong.items() if k != "Đường dẫn ứng dụng cho watchdog")
    assert dong["ALL1 WorkFlow đang phục vụ"]["bat_buoc"] is True
    assert dong["ALL1 WorkFlow đang phục vụ"]["chi_tiet"] == "Đang phục vụ."
    assert dong["Google Flow đã đăng nhập"]["bat_buoc"] is True
    assert dong["Thư mục làm việc ALL1 WorkFlow"]["bat_buoc"] is False


def test_kiem_flow_duong_dan_app_cho_watchdog_ok_khi_co_tep(tmp_path: Path, monkeypatch) -> None:
    from ai_office import all1_workflow

    _cong_ty_co_flow(tmp_path, monkeypatch)
    home = tmp_path / "home"
    (home / "tools").mkdir(parents=True)
    exe = tmp_path / "TTA VideoFlow.exe"
    exe.write_text("x", encoding="utf-8")
    all1_workflow.ghi_cau_hinh_may(exe, home)
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    monkeypatch.setattr(all1_workflow, "trang_thai", lambda **kw: {
        "trang_thai": "phuc_vu", "open_project": "nen", "logged_in": True, "chi_tiet": "Đang phục vụ."})
    dong = _ba_dong(_nap_kiem().kiem_flow())
    assert dong["Đường dẫn ứng dụng cho watchdog"]["ok"] is True
    exe.unlink()
    dong = _ba_dong(_nap_kiem().kiem_flow())
    assert dong["Đường dẫn ứng dụng cho watchdog"]["ok"] is False


def test_kiem_flow_chua_dang_nhap_bat_buoc_hong(tmp_path: Path, monkeypatch) -> None:
    from ai_office import all1_workflow

    _cong_ty_co_flow(tmp_path, monkeypatch)
    monkeypatch.setattr(all1_workflow, "trang_thai", lambda **kw: {
        "trang_thai": "can_dang_nhap", "open_project": "nen", "logged_in": False,
        "chi_tiet": "Cần đăng nhập Google Flow trong ứng dụng."})
    dong = _ba_dong(_nap_kiem().kiem_flow())
    assert dong["ALL1 WorkFlow đang phục vụ"]["ok"] is True
    dn = dong["Google Flow đã đăng nhập"]
    assert dn["ok"] is False and dn["bat_buoc"] is True


def test_kiem_flow_khong_ai_office_van_chay(monkeypatch) -> None:
    monkeypatch.setitem(sys.modules, "ai_office.all1_workflow", None)  # import báo ImportError
    ds = _nap_kiem().kiem_flow()
    assert ds and not _ba_dong(ds)
    assert any(x["ten"] == "MCP tta-videoflow" for x in ds)
