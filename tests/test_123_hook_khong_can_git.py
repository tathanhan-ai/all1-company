"""Hook của văn phòng gọi thẳng python.exe, không qua Git Bash hay PowerShell (5.3.80).

Dạng cũ `"…ai-office-python.cmd" "…office_hook.py"` cần Git Bash: máy không có Git thì Claude đưa cho PowerShell và mọi hook lỗi,
CEO không vào ca được. Đã thử bằng Claude Code 2.1.354 thật ngày 22/12/2026.
"""
from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "src"))

from ai_office import workspace_manager as wm  # noqa: E402

chi_windows = pytest.mark.skipif(os.name != "nt", reason="chỉ Windows đổi dạng lệnh hook")


def _moi_hook(settings: dict[str, Any]) -> list[dict[str, Any]]:
    return [h for nhom in settings["hooks"].values() for g in nhom for h in g["hooks"]]


def _cu(engine: Path, ten: str, **them: Any) -> dict[str, Any]:
    return {"type": "command", "command": f'"{engine}\\bin\\ai-office-python.cmd" "{engine}\\src\\ai_office\\hooks\\{ten}"', "timeout": 15, **them}


@chi_windows
def test_moi_hook_cua_van_phong_goi_thang_python(tmp_path: Path) -> None:
    ds = _moi_hook(wm._build_claude_settings(REPO_ROOT, tmp_path))
    assert len(ds) > 25
    for h in ds:
        assert h["command"].lower().endswith("python.exe") and '"' not in h["command"] and Path(h["command"]).is_file()
        assert h["args"][:2] == ["-X", "utf8"] and Path(h["args"][2]).is_file() and h["timeout"] > 0


@chi_windows
def test_cong_ty_da_cai_tu_chuyen_va_giu_hook_cua_chu(tmp_path: Path) -> None:
    ws, cu = tmp_path / "cty", Path(r"C:\Van Phong AI")  # đường dẫn có dấu cách, thư mục cài cũ khác thư mục mới
    (ws / ".claude").mkdir(parents=True)
    rieng = {"type": "command", "command": 'node "C:\\cua-toi\\hook.js"', "timeout": 5}
    goi_ten = {"type": "command", "command": "python ghi-lai.py C:\\x\\src\\ai_office\\hooks\\office_hook.py"}
    data = {"env": {"CUA_TOI": "1"}, "hooks": {
        "Stop": [{"hooks": [_cu(cu, "office_hook.py"), _cu(cu, "truc_ban_hook.py", asyncRewake=True, timeout=86400), rieng, goi_ten]}],
        "PreToolUse": [{"matcher": "AskUserQuestion", "hooks": [_cu(cu, "office_hook.py", timeout=600)]}],
    }}
    tep = ws / ".claude" / "settings.json"
    tep.write_text(json.dumps(data), encoding="utf-8")
    assert wm.refresh_workspace_runtime_env(ws, REPO_ROOT) is True  # `sua-duong-dan`, chạy mỗi lần bật văn phòng
    sau = json.loads(tep.read_text(encoding="utf-8"))
    a, b, c, d = sau["hooks"]["Stop"][0]["hooks"]
    assert a == {"type": "command", "timeout": 15, **wm.lenh_hook(REPO_ROOT, "office_hook.py")}
    assert b == {"type": "command", "timeout": 86400, "asyncRewake": True, **wm.lenh_hook(REPO_ROOT, "truc_ban_hook.py")}
    assert (c, d) == (rieng, goi_ten) and sau["env"]["CUA_TOI"] == "1"
    assert sau["hooks"]["PreToolUse"][0]["matcher"] == "AskUserQuestion" and sau["hooks"]["PreToolUse"][0]["hooks"][0]["timeout"] == 600
    assert wm.doi_lenh_hook(sau, REPO_ROOT) is False  # lần sau không ghi lại tệp


@chi_windows
def test_nang_cap_khong_them_trung_hook_truc_ban(tmp_path: Path) -> None:
    ws = tmp_path / "cty"
    (ws / ".claude").mkdir(parents=True)
    tep = ws / ".claude" / "settings.json"
    tep.write_text(json.dumps({"hooks": {"Stop": [{"hooks": [_cu(REPO_ROOT, "truc_ban_hook.py", asyncRewake=True)]}]}}), encoding="utf-8")
    assert wm.ensure_truc_ban_settings(ws, REPO_ROOT) is True
    assert wm.ensure_truc_ban_settings(ws, REPO_ROOT) is False
    dung = [h for g in json.loads(tep.read_text(encoding="utf-8"))["hooks"]["Stop"] for h in g["hooks"]]
    assert sum("truc_ban_hook.py" in wm.chuoi_lenh_hook(h) for h in dung) == 1
    assert "ai-office-python.cmd" not in tep.read_text(encoding="utf-8")


@chi_windows
def test_doi_thu_muc_cai_hay_doi_python_thi_lenh_moi_theo(tmp_path: Path) -> None:
    data = {"hooks": {"Stop": [{"hooks": [{"type": "command", "command": r"D:\cu\venv\Scripts\python.exe", "timeout": 9,
                                           "args": ["-X", "utf8", r"D:\VanPhongAI\src\ai_office\hooks\office_hook.py"]}]}]}}
    assert wm.doi_lenh_hook(data, REPO_ROOT) is True
    assert data["hooks"]["Stop"][0]["hooks"][0] == {"type": "command", "timeout": 9, **wm.lenh_hook(REPO_ROOT, "office_hook.py")}


@chi_windows
def test_goi_dung_nhu_claude_goi(tmp_path: Path) -> None:
    """Không shell, không PYTHONUTF8 trong môi trường: hook vẫn đọc ghi tiếng Việt đúng."""
    from ai_office.workspace_manager import init_company_workspace

    ws = tmp_path / "cty"
    init_company_workspace(slug="cty", display_name="Mỹ Phẩm Xanh", workspace_path=ws, industry_template="ban-hang-online", engine_root=REPO_ROOT)
    h = wm.lenh_hook(REPO_ROOT, "office_hook.py")
    env = {k: v for k, v in os.environ.items() if not k.startswith("PYTHON")}
    vao = {"hook_event_name": "UserPromptSubmit", "session_id": "phien-thu-0001", "cwd": str(ws), "prompt": "Viết bài về da nhạy cảm"}
    ra = subprocess.run([h["command"], *h["args"]], input=json.dumps(vao, ensure_ascii=False).encode("utf-8"), cwd=ws,
                        env={**env, "AI_OFFICE_ROOT": str(ws), "AI_OFFICE_DISABLE_HTTP_PUSH": "1"}, capture_output=True, timeout=90)
    assert ra.returncode == 0, ra.stderr.decode("utf-8", "replace")
    assert "Giờ hiện tại" in json.loads(ra.stdout.decode("utf-8"))["hookSpecificOutput"]["additionalContext"]


def test_bo_cai_tu_cai_git_va_khong_coi_la_loi() -> None:
    cai = (REPO_ROOT / "deploy" / "windows-vps" / "cai-dat.ps1").read_text(encoding="utf-8-sig")
    assert "$canCai = @('node', 'vanphong-core', 'pixel-office', 'git-bash')" in cai  # CAI-DAT-NHANH dùng mức 1
    assert "Set-BienNguoiDung 'CLAUDE_CODE_GIT_BASH_PATH' $bash" in cai and "Văn phòng vẫn chạy bình thường" in cai
    assert "Invoke-CaiPhan $ThuMucCai 'git-bash' $ThuMucCai -SuaBien" in (REPO_ROOT / "deploy/windows-vps/cap-nhat.ps1").read_text(encoding="utf-8-sig")
