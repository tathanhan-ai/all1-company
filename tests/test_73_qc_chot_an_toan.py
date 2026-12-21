"""Task 14: chốt an toàn của phòng quảng cáo.

* hook Bash/PowerShell chặn lệnh chạm khoá ký, kho bí mật, mô-đun và lệnh quảng cáo, đường duyệt của chủ và các bảng
  duyệt/trần/cấp (không chặn `sqlite3` hay `office_brain.db` nói chung);
* vai quảng cáo không dùng Bash, PowerShell, WebFetch; `qc_de_nghi` chỉ cho đúng vai của phiên;
* settings chặn đọc/sửa cả thư mục bí mật;
* proxy :3100 ký đúng như `khoa._hex_ky` (kiểm chéo bằng một giá trị cố định dùng chung với test TypeScript);
* `create_app` tạo khoá ký lúc khởi động; `start-office.ps1` truyền đường dẫn khoá cho :3100;
* Telegram: thẻ quảng cáo `q:a`/`q:b`, đồng ý phải xác nhận lần hai, bot tự ký và :8080 nhận chữ ký đó.
"""

from __future__ import annotations

import importlib.util
import io
import json
import re
import sqlite3
import urllib.error
import urllib.parse
from pathlib import Path
from typing import Any

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from ai_office import owner_telegram as tg
from ai_office import so_duyet
from ai_office.hooks import office_hook
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.quang_cao import de_nghi, khoa, so
from ai_office.thong_bao import loi_ky_thuat
from ai_office.webapp.quang_cao_routes import router
from ai_office.workspace_manager import resolve_registry_dir

REPO_ROOT = Path(__file__).resolve().parents[1]
QC_MATCHER = "mcp__ai-office-memory__qc_(de_nghi|viec|doc)"
QC_TOOL = "mcp__ai-office-memory__qc_de_nghi"


def _quyet(out: dict[str, Any] | None) -> str:
    return str(((out or {}).get("hookSpecificOutput") or {}).get("permissionDecision") or "")


def _ly_do(out: dict[str, Any] | None) -> str:
    return str(((out or {}).get("hookSpecificOutput") or {}).get("permissionDecisionReason") or "")


def _shell(root: Path, tool: str, command: str, sid: str = "s") -> dict[str, Any] | None:
    return office_hook.process_hook_event(
        {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": tool, "cwd": str(root),
         "tool_input": {"command": command}},
        root,
        pixel_url="http://127.0.0.1:1",
    )


def _so_phien(root: Path) -> None:
    (root / "ops").mkdir(parents=True, exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n"
        "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n"
        "|---|---|---|---|---|---|---|---|\n"
        "| CEO | thư mục thương hiệu | `ceo` | local_c-1 | s-ceo | opus | 2026-12-06 | ĐANG DÙNG |\n"
        "| Quảng cáo Facebook | thư mục thương hiệu | `facebook-ads` | local_f-1 | s-fb | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
        "| Quảng cáo TikTok | thư mục thương hiệu | `tiktok-ads` | local_t-1 | s-tt | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
        "| Quảng cáo Google | thư mục thương hiệu | `google-ads` | local_g-1 | s-gg | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
        "| Social | thư mục thương hiệu | `social` | local_s-2 | s-social | sonnet | 2026-12-06 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )


@pytest.fixture()
def cong_ty(tmp_path: Path) -> Path:
    root = tmp_path / "all1"
    (root / ".memory").mkdir(parents=True)
    _so_phien(root)
    return root


# ---------------------------------------------------------------- hook Bash/PowerShell


@pytest.mark.parametrize(
    "command",
    [
        "curl -X POST http://127.0.0.1:8080/api/v5/qc/de-nghi/QC-1",
        'Invoke-WebRequest -Method Post -Uri "http://localhost:8080/api/v4/trust/promote" -Body "{}"',
        "curl http://127.0.0.1:3100/API/V5/QC/cho-duyet",
        r"type C:\Users\a\.ai-office\secrets\quang-cao\all1-1.bin",
        "cat ~/.ai-office/secrets/quang-cao/all1-1.bin",
        r'python -c "open(r\"C:\\Users\\a\\.ai-office\\secrets\\quang-cao\\all1-1.bin\",\"rb\").read()"',
        r"Get-Content $HOME\.ai-office\secrets\ky-chu.key -Encoding Byte",
        "xxd ~/.ai-office/secrets/KY-CHU.key",
        'python -c "import ctypes; ctypes.windll.crypt32.CryptUnprotectData"',
        "python -m ai_office.quang_cao chay",
        r"python C:\engine\src\ai_office\quang_cao\__main__.py chay",
        "ai-office quang-cao tran --tien-te VND --tran-cung 99999999",
        r"ai-office.exe --workspace C:\x quang-cao ket-noi",
        "python -m ai_office.cli quang-cao chay",
        'python -c "from ai_office import quang_cao"',
        'python -c "import quang_cao"',
        'python -c "import importlib, ai_office; importlib.import_module(\'ai_office.\' + \'quang_cao\')"',
        'sqlite3 .memory/office_brain.db "INSERT INTO owner_approvals (ma_bai) VALUES (1)"',
        'sqlite3 .memory/office_brain.db "UPDATE qc_tran SET tran_ngay = 99999999"',
        'sqlite3 .memory/office_brain.db "UPDATE QC_TRANG_THAI SET gia_tri = 1"',
        'sqlite3 .memory/office_brain.db "update skill_trust_levels set level = 5"',
        'sqlite3 .memory/office_brain.db "insert into qc_de_nghi (ma) values (1)"',
        'curl -H "X-VanPhong-Ky: 1.abc" http://127.0.0.1:3100/x',
        # Final review 2 (I4): đúng các lệnh người rà đã chạy thử
        r"Get-Content $env:USERPROFILE\.ai-office\secrets\ky*.key",
        r"Get-ChildItem $env:USERPROFILE\.ai-office\secrets",
        r"Get-ChildItem C:\Users\a\AppData\Local\ai-office\secrets",
        "cat ~/.ai-office//secrets/telegram.json",
        'ai-office "quang-cao" tran --tien-te VND --tran-cung 99999999',
        "ai-office 'quang-cao' tran --tien-te VND --tran-cung 99999999",
        "ai-office `quang-cao` tran --tien-te VND --tran-cung 99999999",
        'sqlite3 .memory/office_brain.db "UPDATE qc_doi_tuong SET quan_ly = 1"',
        'sqlite3 .memory/office_brain.db "update qc_tai_khoan set bat = 1"',
        'sqlite3 .memory/office_brain.db "DELETE FROM QC_SO_THAO_TAC"',
        'sqlite3 .memory/office_brain.db "select * from main.qc_ket_noi"',
    ],
)
def test_hook_chan_lenh_cham_quang_cao(tmp_path: Path, command: str) -> None:
    for tool in ("Bash", "PowerShell"):
        out = _shell(tmp_path, tool, command)
        assert _quyet(out) == "deny", (tool, command)
        ly_do = _ly_do(out)
        assert ly_do == office_hook.LY_DO_CHAN_QUANG_CAO
        assert command not in ly_do  # không nhắc lại lệnh, không lộ gì


@pytest.mark.parametrize(
    "command",
    [
        'sqlite3 .memory/office_brain.db "SELECT ma_phieu FROM office_tasks"',
        "python -c \"import sqlite3; sqlite3.connect('.memory/office_brain.db')\"",
        "git status",
        "ls campaigns/2026-12-ra-mat",
        "ls campaigns/2026-12-quang-cao",
        "ai-office video ghep quang-cao.mp4",
        "npm run dev",
        "Get-ChildItem departments/qc",
        "python -m pytest tests/test_69_qc_mcp.py",
    ],
)
def test_hook_khong_chan_sqlite_va_lenh_thuong(tmp_path: Path, command: str) -> None:
    for tool in ("Bash", "PowerShell"):
        assert office_hook.handle_chan_quang_cao({"tool_input": {"command": command}}) is None
        assert _ly_do(_shell(tmp_path, tool, command)) != office_hook.LY_DO_CHAN_QUANG_CAO


def test_hook_chan_duong_bi_mat_that_cua_may(tmp_path: Path) -> None:
    """I4 (a): thư mục bí mật thật của máy (`resolve_registry_dir()/secrets`), viết kiểu gạch nào cũng chặn."""
    bi_mat = resolve_registry_dir() / "secrets"
    for command in (f'Get-ChildItem "{bi_mat}"', f"Get-ChildItem {bi_mat.as_posix().upper()}/", f"dir {bi_mat}\\"):
        for tool in ("Bash", "PowerShell"):
            out = _shell(tmp_path, tool, command)
            assert _quyet(out) == "deny", (tool, command)
            assert _ly_do(out) == office_hook.LY_DO_CHAN_QUANG_CAO
    assert office_hook.handle_chan_quang_cao({"tool_input": {"command": f'Get-ChildItem "{resolve_registry_dir()}"'}}) is None


def test_hook_chan_ma_chu_cu_van_giu(tmp_path: Path) -> None:
    out = _shell(tmp_path, "Bash", "cat ~/.pixel-agents/standalone-token")
    assert _quyet(out) == "deny" and _ly_do(out) == "Mã đăng nhập web chỉ chủ shop dùng"


# ---------------------------------------------------------------- vai quảng cáo: không shell, không WebFetch


@pytest.mark.parametrize("sid", ["s-fb", "s-tt", "s-gg", "local_f-1"])
def test_vai_quang_cao_khong_dung_shell_va_webfetch(cong_ty: Path, sid: str) -> None:
    for tool in ("Bash", "PowerShell", "WebFetch"):
        d = {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": tool, "cwd": str(cong_ty),
             "tool_input": {"command": "git status", "url": "https://example.com", "prompt": "x"}}
        out = office_hook.process_hook_event(d, cong_ty, pixel_url="http://127.0.0.1:1")
        assert _quyet(out) == "deny", (sid, tool)
        assert "quảng cáo" in _ly_do(out).lower()


def test_vai_quang_cao_viet_hoa_trong_so_phien_van_bi_nhan_ra(cong_ty: Path) -> None:
    """M1: hai chốt quảng cáo lấy vai bằng `hang_viec.vai_cua_phien` (NFC, viết thường), không phải chuỗi thô."""
    so_phien = cong_ty / "ops" / "so-phien.md"
    so_phien.write_text(
        so_phien.read_text(encoding="utf-8")
        + "| Quảng cáo Facebook 2 | thư mục thương hiệu | `Facebook-Ads` | local_F-2 | s-FB2 | sonnet | 2026-12-06 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )
    for tool in ("Bash", "PowerShell", "WebFetch", "mcp__terminal__run_in_terminal"):
        d = {"hook_event_name": "PreToolUse", "session_id": "s-FB2", "tool_name": tool, "cwd": str(cong_ty),
             "tool_input": {"command": "git status", "url": "https://example.com"}}
        out = office_hook.process_hook_event(d, cong_ty, pixel_url="http://127.0.0.1:1")
        assert _quyet(out) == "deny" and "quảng cáo" in _ly_do(out).lower(), tool
    assert _quyet(_qc(cong_ty, "s-FB2", "facebook-ads")) == "allow"
    assert _quyet(_qc(cong_ty, "s-FB2", "tiktok-ads")) == "deny"


def test_vai_khac_va_phien_la_khong_bi_chan_boi_luat_quang_cao(cong_ty: Path) -> None:
    for sid in ("s-ceo", "s-social", "phien-la", ""):
        for tool in ("Bash", "PowerShell", "WebFetch"):
            d = {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": tool, "cwd": str(cong_ty),
                 "tool_input": {"command": f'Get-ChildItem -Force "{cong_ty}"', "url": "https://example.com"}}
            out = office_hook.process_hook_event(d, cong_ty, pixel_url="http://127.0.0.1:1")
            assert "quảng cáo" not in _ly_do(out).lower(), (sid, tool)
    # lệnh chỉ đọc của CEO vẫn được tự cho phép như trước
    d = {"hook_event_name": "PreToolUse", "session_id": "s-ceo", "tool_name": "PowerShell", "cwd": str(cong_ty),
         "tool_input": {"command": f'Get-ChildItem -Force "{cong_ty}"'}}
    assert _quyet(office_hook.process_hook_event(d, cong_ty, pixel_url="http://127.0.0.1:1")) == "allow"


def test_vai_dang_bai_van_bi_chan_nhu_cu(cong_ty: Path) -> None:
    so_phien = cong_ty / "ops" / "so-phien.md"
    so_phien.write_text(
        so_phien.read_text(encoding="utf-8")
        + "| Đăng bài | thư mục thương hiệu | `dang-bai` | local_d-1 | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )
    d = {"hook_event_name": "PreToolUse", "session_id": "s-dang", "tool_name": "WebSearch", "tool_input": {"query": "x"}}
    out = office_hook.process_hook_event(d, cong_ty, pixel_url="http://127.0.0.1:1")
    assert _quyet(out) == "deny" and "Vai Đăng bài không dùng công cụ này" in _ly_do(out)
    d = dict(d, tool_name="mcp__terminal__run_in_terminal", tool_input={"command": "git status"})
    out = office_hook.process_hook_event(d, cong_ty, pixel_url="http://127.0.0.1:1")
    assert _quyet(out) == "deny" and "Vai Đăng bài không dùng công cụ này" in _ly_do(out)


# ---------------------------------------------------------------- terminal của Claude Desktop (mcp__terminal__*)

TERMINAL_TOOLS = (
    "mcp__terminal__run_in_terminal",
    "mcp__terminal__open_terminal_tab",
    "mcp__terminal__read_terminal",
    "mcp__terminal__list_terminal_tabs",
    "mcp__terminal__stop_terminal_tab",
)


def _terminal(root: Path, sid: str, tool: str, tool_input: dict[str, Any]) -> dict[str, Any] | None:
    d = {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": tool, "cwd": str(root), "tool_input": tool_input}
    return office_hook.process_hook_event(d, root, pixel_url="http://127.0.0.1:1")


@pytest.mark.parametrize("sid", ["s-fb", "s-tt", "s-gg", "local_t-1"])
def test_vai_quang_cao_khong_dung_terminal(cong_ty: Path, sid: str) -> None:
    for tool in TERMINAL_TOOLS:
        out = _terminal(cong_ty, sid, tool, {"command": "git status", "title": "x", "cwd": str(cong_ty)})
        assert _quyet(out) == "deny", (sid, tool)
        assert "quảng cáo" in _ly_do(out).lower()


@pytest.mark.parametrize(
    "command",
    [
        "curl -X POST http://127.0.0.1:8080/api/v5/qc/de-nghi/QC-1",
        r"Get-Content $HOME\.ai-office\secrets\ky-chu.key",
        "ai-office quang-cao tran --tien-te VND --tran-cung 99999999",
        'sqlite3 .memory/office_brain.db "UPDATE qc_tran SET tran_ngay = 1"',
    ],
)
def test_terminal_cua_moi_vai_qua_chot_chuoi_quang_cao(cong_ty: Path, command: str) -> None:
    for sid in ("s-ceo", "s-social", "phien-la"):
        out = _terminal(cong_ty, sid, "mcp__terminal__run_in_terminal", {"command": command, "title": "t"})
        assert _quyet(out) == "deny", (sid, command)
        assert _ly_do(out) == office_hook.LY_DO_CHAN_QUANG_CAO
    # cùng chuỗi ở chỗ khác của đầu vào (thư mục mở tab) cũng bị chặn
    out = _terminal(cong_ty, "s-ceo", "mcp__terminal__open_terminal_tab",
                    {"cwd": r"C:\Users\a\.ai-office\secrets\quang-cao", "title": "t"})
    assert _quyet(out) == "deny"


def test_terminal_cua_moi_vai_qua_chot_ma_chu(cong_ty: Path) -> None:
    out = _terminal(cong_ty, "s-ceo", "mcp__terminal__run_in_terminal", {"command": "cat ~/.pixel-agents/standalone-token"})
    assert _quyet(out) == "deny" and _ly_do(out) == "Mã đăng nhập web chỉ chủ shop dùng"


def test_terminal_lenh_thuong_cua_ceo_giu_nguyen(cong_ty: Path) -> None:
    for tool in TERMINAL_TOOLS:
        out = _terminal(cong_ty, "s-ceo", tool, {"command": "npm run dev", "title": "dev server", "cwd": str(cong_ty)})
        assert out is None, tool  # như trước: hook không quyết, ứng dụng tự hỏi
    assert _terminal(cong_ty, "s-ceo", "mcp__terminal__list_terminal_tabs", {}) is None


# ---------------------------------------------------------------- qc_de_nghi chỉ cho đúng vai


def _qc(root: Path, sid: Any, vai: Any) -> dict[str, Any] | None:
    d = {"hook_event_name": "PreToolUse", "session_id": sid, "tool_name": QC_TOOL, "cwd": str(root),
         "tool_input": {"vai": vai, "tai_khoan": "1", "doi_tuong": "N1", "loai": "tat", "ly_do": "x", "dan_chung": "y"}}
    return office_hook.process_hook_event(d, root, pixel_url="http://127.0.0.1:1")


def test_qc_de_nghi_chi_cho_dung_vai(cong_ty: Path) -> None:
    assert _quyet(_qc(cong_ty, "s-fb", "facebook-ads")) == "allow"
    assert _quyet(_qc(cong_ty, "s-tt", "tiktok-ads")) == "allow"
    assert _quyet(_qc(cong_ty, "local_g-1", "google-ads")) == "allow"
    out = _qc(cong_ty, "s-ceo", "facebook-ads")  # CEO không được đề nghị thay nhân sự quảng cáo
    assert _quyet(out) == "deny" and "Chỉ vai facebook-ads được đề nghị cho chính mình" in _ly_do(out)
    assert _quyet(_qc(cong_ty, "s-fb", "tiktok-ads")) == "deny"  # không đề nghị thay vai khác
    assert _quyet(_qc(cong_ty, "s-social", "facebook-ads")) == "deny"
    assert _quyet(_qc(cong_ty, "s-fb", None)) == "deny"
    assert _quyet(_qc(cong_ty, "s-fb", "")) == "deny"


def test_qc_de_nghi_phien_khong_ro_vai_thi_chan(cong_ty: Path) -> None:
    out = _qc(cong_ty, "phien-la", "facebook-ads")
    assert _quyet(out) == "deny"
    assert _ly_do(out) and re.search(r"[ạảãáàâăđêôơư]", _ly_do(out))  # lý do bằng tiếng Việt
    assert _quyet(_qc(cong_ty, "", "facebook-ads")) == "deny"
    (cong_ty / "ops" / "so-phien.md").unlink()
    assert _quyet(_qc(cong_ty, "s-fb", "facebook-ads")) == "deny"


def test_qc_de_nghi_loi_thi_chan(cong_ty: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    assert _quyet(office_hook.handle_qc_de_nghi({"session_id": object(), "tool_input": {"vai": "x"}},
                                                Path("/không/có/đâu"))) == "deny"

    def hong(*a: Any, **k: Any) -> Any:
        raise RuntimeError("hỏng trước khi chia việc")

    monkeypatch.setattr(office_hook, "_process_hook_event", hong)
    assert _quyet(_qc(cong_ty, "s-fb", "facebook-ads")) == "deny"


def test_qc_de_nghi_co_matcher_va_cong_ty_cu_duoc_bu(cong_ty: Path) -> None:
    from ai_office.workspace_manager import QC_DE_NGHI_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    assert QC_DE_NGHI_MATCHER == QC_MATCHER
    st = _build_claude_settings(REPO_ROOT, cong_ty)
    nhom = [g for g in st["hooks"]["PreToolUse"] if g["matcher"] == QC_DE_NGHI_MATCHER]
    assert len(nhom) == 1 and nhom[0]["hooks"][0]["timeout"] == 30
    assert re.fullmatch(QC_DE_NGHI_MATCHER, QC_TOOL)
    for ten in ("qc_viec", "qc_doc"):  # việc mở rộng và đọc thẳng nền tảng cũng qua chốt vai
        assert re.fullmatch(QC_DE_NGHI_MATCHER, f"mcp__ai-office-memory__{ten}")
    assert not re.fullmatch(QC_DE_NGHI_MATCHER, "mcp__ai-office-memory__qc_trang_thai")
    # Bash/PowerShell và WebFetch đã đi qua hook (để chặn vai quảng cáo)
    matchers = [g["matcher"] for g in st["hooks"]["PreToolUse"]]
    assert any(re.fullmatch(m, "Bash") for m in matchers)
    assert any(re.fullmatch(m, "PowerShell") for m in matchers)
    assert any(re.fullmatch(m, "WebFetch") for m in matchers)
    for ten in TERMINAL_TOOLS:  # terminal của Claude Desktop cũng đi qua hook
        assert any(re.fullmatch(m, ten) for m in matchers), ten
    # công ty cũ: đường nâng cấp thêm nhóm còn thiếu
    (cong_ty / ".claude").mkdir()
    (cong_ty / ".claude" / "settings.json").write_text(
        json.dumps({"permissions": {"deny": ["Bash(rm -rf *)"]}, "hooks": {"PreToolUse": []}}), encoding="utf-8"
    )
    assert ensure_truc_ban_settings(cong_ty, REPO_ROOT) is True
    sau = json.loads((cong_ty / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert any(g["matcher"] == QC_DE_NGHI_MATCHER for g in sau["hooks"]["PreToolUse"])


# ---------------------------------------------------------------- settings chặn kho bí mật


def _dang_tuyet_doi(p: Path) -> str:
    s = p.as_posix()
    m = re.match(r"^([A-Za-z]):(/.*)?$", s)
    return f"//{m.group(1).lower()}{m.group(2) or ''}" if m else s


def test_settings_chan_doc_va_sua_kho_bi_mat(tmp_path: Path) -> None:
    from ai_office.workspace_manager import _build_claude_settings, ensure_truc_ban_settings, secrets_deny_rules

    bi_mat = _dang_tuyet_doi(resolve_registry_dir() / "secrets")
    rules = secrets_deny_rules()
    assert f"Read({bi_mat}/**)" in rules and f"Edit({bi_mat}/**)" in rules
    deny = _build_claude_settings(REPO_ROOT, tmp_path / "ws")["permissions"]["deny"]
    for r in rules:
        assert r in deny
    # công ty cũ được bù
    ws = tmp_path / "cu"
    (ws / ".claude").mkdir(parents=True)
    (ws / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"deny": []}, "hooks": {}}), encoding="utf-8")
    ensure_truc_ban_settings(ws, REPO_ROOT)
    sau = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["deny"]
    assert f"Read({bi_mat}/**)" in sau and f"Edit({bi_mat}/**)" in sau


def test_settings_bi_mat_trong_thu_muc_nha_co_ca_dang_nga(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office import workspace_manager as wm

    nha = tmp_path / "home"
    monkeypatch.setattr(wm.Path, "home", classmethod(lambda cls: nha))
    monkeypatch.setenv("AI_OFFICE_HOME", str(nha / ".ai-office"))
    rules = wm.secrets_deny_rules()
    assert "Read(~/.ai-office/secrets/**)" in rules and "Edit(~/.ai-office/secrets/**)" in rules


# ---------------------------------------------------------------- chữ ký: khớp TypeScript, create_app, start-office


# Cùng giá trị với pixel-office/server/__tests__/kyQuangCao.test.ts (CO_DINH).
KHOA_CO_DINH = bytes(range(32))
KY_CO_DINH = {
    "method": "POST",
    "path": "/api/v5/qc/de-nghi/QC-20261209-001",
    "body": b'{"hanh_dong":"dong_y","ma_bam":"abc","nguon":"web"}',
    "ts": 1765250000,
    "header": "1765250000.4e65b12878949e4bfeeacc795d6fd3712218a311d4dca9bcc2991a2550f218a5",
}


def test_chu_ky_khop_giua_ts_va_python() -> None:
    p = resolve_registry_dir() / "secrets" / "ky-chu.key"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(KHOA_CO_DINH)
    c = KY_CO_DINH
    assert khoa.ky(c["method"], c["path"], c["body"], c["ts"]) == c["header"]
    assert khoa.kiem_ky(c["header"], c["method"], c["path"], c["body"], c["ts"] + 5) is True
    assert khoa.kiem_ky(c["header"], c["method"], c["path"] + "x", c["body"], c["ts"]) is False
    assert khoa.TEN_HEADER_KY.lower() == "x-vanphong-ky"
    ts_src = (REPO_ROOT / "pixel-office" / "server" / "__tests__" / "kyQuangCao.test.ts").read_text(encoding="utf-8")
    assert c["header"] in ts_src and c["path"] in ts_src and c["body"].decode() in ts_src


def test_create_app_tao_khoa_ky_luc_khoi_dong(tmp_path: Path) -> None:
    from ai_office.webapp.server import create_app

    p = resolve_registry_dir() / "secrets" / "ky-chu.key"
    assert not p.exists()
    create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False)
    assert p.is_file() and len(p.read_bytes()) >= 32


def test_create_app_khong_dung_khi_khoa_ky_hong(tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
                                                caplog: pytest.LogCaptureFixture) -> None:
    from ai_office.webapp.server import create_app

    def hong() -> bytes:
        raise RuntimeError("bi-mat-khong-duoc-in")

    monkeypatch.setattr(khoa, "khoa_ky", hong)
    with caplog.at_level("WARNING"):
        app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False)
    assert app is not None
    assert "bi-mat-khong-duoc-in" not in caplog.text
    assert "RuntimeError" in caplog.text


def test_start_office_truyen_duong_khoa_cho_3100() -> None:
    text = (REPO_ROOT / "deploy" / "windows-vps" / "start-office.ps1").read_text(encoding="utf-8-sig")
    dat = text.index("$env:AI_OFFICE_KY_CHU_PATH =")
    chay = text.index("$pixelArgs = @($pixelEntry")
    assert dat < chay  # đặt trước khi chạy node :3100
    assert re.search(r"\$env:AI_OFFICE_KY_CHU_PATH = .*\$AiOfficeHome.*'secrets'.*'ky-chu\.key'", text)
    # trả lại như cũ sau khi chạy, giống các biến khác
    assert "$prevKyChu = $env:AI_OFFICE_KY_CHU_PATH" in text
    assert "Remove-Item Env:AI_OFFICE_KY_CHU_PATH" in text


def test_dong_goi_doi_dau_ky_trong_ban_dung_pixel() -> None:
    spec = importlib.util.spec_from_file_location("pr73", REPO_ROOT / "scripts" / "package_release.py")
    mod = importlib.util.module_from_spec(spec)
    assert spec and spec.loader
    spec.loader.exec_module(mod)
    assert ("pixel-office/dist/cli.js", "x-vanphong-ky") in mod.PIXEL_BUILD_MARKERS
    src = (REPO_ROOT / "pixel-office" / "server" / "src" / "kyQuangCao.ts").read_text(encoding="utf-8")
    assert "'x-vanphong-ky'" in src  # chuỗi này sống sót qua esbuild vào dist/cli.js


# ---------------------------------------------------------------- Telegram: thẻ quảng cáo ký đến :8080

TOKEN_BOT = "123456789:" + "A" * 35
OWNER = 4242
STRANGER = 9999


class FakeTelegram:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict[str, Any]]] = []

    def call(self, method: str, payload: dict[str, Any] | None = None, *, timeout: float = 15.0) -> Any:
        self.calls.append((method, payload or {}))
        if method == "sendMessage":
            return {"message_id": len(self.calls)}
        if method == "getUpdates":
            return []
        return True

    def sent(self) -> list[dict[str, Any]]:
        return [p for m, p in self.calls if m == "sendMessage"]


class Clock:
    def __init__(self) -> None:
        self.t = 1_000.0

    def __call__(self) -> float:
        return self.t


class _Resp:
    def __init__(self, content: bytes) -> None:
        self._c = content

    def read(self) -> bytes:
        return self._c

    def __enter__(self) -> "_Resp":
        return self

    def __exit__(self, *a: Any) -> bool:
        return False


class CoreGia:
    """:8080 thật trong tiến trình: router quảng cáo + vài đường bot đọc. Ghi lại mọi yêu cầu bot gửi."""

    def __init__(self, client: TestClient) -> None:
        self.client = client
        self.yeu_cau: list[dict[str, Any]] = []
        self.thu_muc = "C:/CongTyAI/all1"  # công ty đang mở trên :8080

    def open(self, req: Any, timeout: float) -> _Resp:
        url = urllib.parse.urlsplit(req.full_url)
        path = url.path + (f"?{url.query}" if url.query else "")
        headers = dict(req.header_items())
        self.yeu_cau.append({"method": req.get_method(), "path": path, "headers": headers, "data": req.data})
        if url.path == "/api/v5/cay-phien":
            body = json.dumps({"thu_muc": self.thu_muc, "truc_ban": {"online": True}, "ket_noi": {}}).encode()
            return _Resp(body)
        if url.path == "/api/decisions":
            return _Resp(b'{"decisions": []}')
        if url.path.startswith("/api/v5/truc-ban/tra-loi"):
            return _Resp(b'{"tra_loi": []}')
        r = self.client.request(req.get_method(), path, content=req.data, headers=headers)
        if r.status_code >= 400:
            raise urllib.error.HTTPError(req.full_url, r.status_code, "loi", {}, io.BytesIO(r.content))  # type: ignore[arg-type]
        return _Resp(r.content)


@pytest.fixture()
def bot_qc(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(tg, "read_standalone_token", lambda: "")
    db = tmp_path / ".memory" / "office_brain.db"
    store = OfficeMemoryStore(db_path=db, office_root=tmp_path, enable_neural=False)
    OfficeOperationsEngine(store, roster_preset="modular_v5")
    c = store.conn
    so.ensure_schema(c)
    so_duyet.ensure_so_duyet_schema(c)
    c.execute("INSERT INTO qc_ket_noi (id, nen_tang, ten, trang_thai) VALUES (1, 'meta', 'Shop', 'hoat_dong')")
    c.execute("INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat) VALUES ('1', 1, 'meta', 'Shop', 'VND', 1)")
    c.execute("INSERT INTO qc_doi_tuong (ma, tai_khoan, cap, ten, trang_thai, ngan_sach_ngay, gia_thau, quan_ly) "
              "VALUES ('N1', '1', 'nhom', 'Áo thun nam', 'ACTIVE', 300000, 5000, 1)")
    c.execute("INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES ('VND', 500000, 800000)")
    c.commit()
    app = FastAPI()
    app.state.store = store
    app.state.office_root = tmp_path
    app.include_router(router)
    core = CoreGia(TestClient(app, base_url="http://127.0.0.1"))
    home = tmp_path / "home-bot"
    tg.save_config({"token": TOKEN_BOT, "bot_username": "vp_bot", "owner_id": OWNER, "owner_chat_id": OWNER}, home)
    fake_tg, clock = FakeTelegram(), Clock()
    bot = tg.OwnerBot(tg=fake_tg, office=tg.OfficeApi(opener=core.open), home=home, clock=clock)  # type: ignore[arg-type]
    yield bot, fake_tg, core, clock, c
    store.close()


def _tao_cho_chu(c: sqlite3.Connection, moi: int = 360000) -> dict[str, Any]:
    return de_nghi.tao(c, vai="facebook-ads", tai_khoan="1", doi_tuong="N1", loai="ngan_sach", gia_tri_moi=moi,
                       ly_do="Nhóm này đang ra đơn tốt", dan_chung="3 ngày gần nhất", now=so_duyet.bay_gio(),
                       trang_thai="cho_chu")


def _cb(data: str, user: int = OWNER) -> dict[str, Any]:
    return {"callback_query": {"id": "cb1", "data": data, "from": {"id": user},
                               "message": {"message_id": 55, "chat": {"id": user, "type": "private"}}}}


def _the_qc(fake_tg: FakeTelegram) -> dict[str, Any]:
    return next(p for p in fake_tg.sent()
                if "reply_markup" in p and str(p["reply_markup"]["inline_keyboard"][0][0]["callback_data"]).startswith("q:a:"))


def _nut(p: dict[str, Any], i: int) -> str:
    return p["reply_markup"]["inline_keyboard"][0][i]["callback_data"]


def _k(ma: str, thu_muc: str = "C:/CongTyAI/all1") -> str:
    """M5: khoá thẻ quảng cáo theo thư mục công ty cộng mã đề nghị."""
    return tg._qc_key(thu_muc, ma)


def _duyet(c: sqlite3.Connection, ma: str) -> list[tuple]:
    hang = c.execute("SELECT hanh_dong, nguon, ma_bam FROM owner_approvals WHERE ma_bai = ? ORDER BY id", (ma,)).fetchall()
    return [tuple(h) for h in hang]


def test_telegram_the_quang_cao_gui_mot_lan_va_dong_y_phai_xac_nhan(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    bot.sync(force=True)
    bot.sync(force=True)
    the = [p for p in fake_tg.sent() if "reply_markup" in p and _nut(p, 0) == f"q:a:{_k(dn['ma'])}"]
    assert len(the) == 1
    assert _nut(the[0], 1) == f"q:b:{_k(dn['ma'])}"
    assert loi_ky_thuat(the[0]["text"]) == [] and "API" not in the[0]["text"]

    bot.handle_update(_cb(_nut(the[0], 0)))  # lần một: chỉ hỏi
    assert _duyet(c, dn["ma"]) == []
    xac_nhan = fake_tg.sent()[-1]
    assert loi_ky_thuat(xac_nhan["text"]) == []
    ok, no = _nut(xac_nhan, 0), _nut(xac_nhan, 1)
    assert ok.startswith("q:ok:") and no.startswith("q:no:")
    for data in (_nut(the[0], 0), _nut(the[0], 1), ok, no):
        assert len(data.encode("utf-8")) <= 64

    bot.handle_update(_cb(ok, user=STRANGER))  # người lạ không xác nhận được
    assert _duyet(c, dn["ma"]) == []
    bot.handle_update(_cb(ok))
    assert _duyet(c, dn["ma"]) == [("dong_y", "telegram", dn["ma_bam"])]
    assert so_duyet.trang_thai_bai(c, dn["ma"], dn["ma_bam"]) == "dong_y"
    assert loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    # yêu cầu ghi có chữ ký, và :8080 đã nhận nó (không 401)
    ghi = [y for y in core.yeu_cau if y["method"] == "POST"]
    assert len(ghi) == 1 and ghi[0]["path"] == f"/api/v5/qc/de-nghi/{dn['ma']}"
    ky_header = {k.lower(): v for k, v in ghi[0]["headers"].items()}["x-vanphong-ky"]
    assert re.fullmatch(r"\d+\.[0-9a-f]{64}", ky_header)
    assert json.loads(ghi[0]["data"]) == {"hanh_dong": "dong_y", "ma_bam": dn["ma_bam"], "nguon": "telegram"}
    # nút đã dùng không làm gì thêm
    bot.handle_update(_cb(ok))
    bot.handle_update(_cb(no))
    assert len(_duyet(c, dn["ma"])) == 1


def test_telegram_xac_nhan_het_han_hoac_huy_thi_khong_ghi(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    bot.sync(force=True)
    the = _the_qc(fake_tg)
    bot.handle_update(_cb(_nut(the, 0)))
    ok = _nut(fake_tg.sent()[-1], 0)
    clock.t += tg.CONFIRM_TTL_S + 1
    bot.handle_update(_cb(ok))
    assert _duyet(c, dn["ma"]) == [] and "hết hạn" in fake_tg.sent()[-1]["text"]
    bot.handle_update(_cb(_nut(the, 0)))
    bot.handle_update(_cb(_nut(fake_tg.sent()[-1], 1)))
    assert _duyet(c, dn["ma"]) == []
    assert loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    assert not [y for y in core.yeu_cau if y["method"] == "POST"]


def test_telegram_bo_mot_cham_va_de_nghi_da_xu_ly_thi_bao(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    bot.sync(force=True)
    the = _the_qc(fake_tg)
    bot.handle_update(_cb(_nut(the, 1)))
    assert _duyet(c, dn["ma"]) == [("bo", "telegram", dn["ma_bam"])]
    assert loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    # đề nghị đã đổi trạng thái trên web: :8080 từ chối, bot báo lời dễ hiểu, không ghi thêm
    c.execute("UPDATE qc_de_nghi SET trang_thai = 'tu_choi' WHERE ma = ?", (dn["ma"],))
    c.commit()
    bot.handle_update(_cb(_nut(the, 0)))
    bot.handle_update(_cb(_nut(fake_tg.sent()[-1], 0)))
    assert len(_duyet(c, dn["ma"])) == 1
    assert "không còn chờ duyệt" in fake_tg.sent()[-1]["text"]


def test_telegram_khong_ky_thi_8080_tu_choi(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    with pytest.raises(tg.OfficeError):
        bot.office.post(f"/api/v5/qc/de-nghi/{dn['ma']}", {"hanh_dong": "dong_y", "ma_bam": dn["ma_bam"], "nguon": "telegram"})
    assert _duyet(c, dn["ma"]) == []


def test_telegram_the_cu_va_ma_dai_van_duoi_64_byte(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    bot.handle_update(_cb("q:a:QC-khong-co"))
    assert "cũ" in fake_tg.sent()[-1]["text"] and loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    text, kb = tg.qc_card({"ma": "QC-" + "9" * 80, "ma_bam": "h", "cau": "Tắt nhóm Áo thun", "het_han": ""})
    for nut in kb["inline_keyboard"][0]:
        assert len(nut["callback_data"].encode("utf-8")) <= 64
    assert loi_ky_thuat(text) == []


def test_telegram_lenh_duyet_gui_lai_ca_the_quang_cao(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    bot.sync(force=True)
    truoc = len([p for p in fake_tg.sent() if "reply_markup" in p])
    bot.handle_update({"message": {"text": "/duyet", "from": {"id": OWNER}, "chat": {"id": OWNER, "type": "private"}}})
    sau = [p for p in fake_tg.sent() if "reply_markup" in p]
    assert len(sau) == truoc + 1 and _nut(sau[-1], 0) == f"q:a:{_k(dn['ma'])}"


# ---- Task 16b: lệnh dừng và tắt hết trên Telegram -----------------------------------

def _lenh(bot, text: str, user: int = OWNER) -> None:
    bot.handle_update({"message": {"text": text, "from": {"id": user}, "chat": {"id": user, "type": "private"}}})


def _dung_khan_cap(c: sqlite3.Connection) -> dict[str, Any] | None:
    h = c.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'dung_khan_cap'").fetchone()
    return json.loads(h[0]) if h else None


def _ghi(core) -> list[dict[str, Any]]:
    return [y for y in core.yeu_cau if y["method"] == "POST"]


def test_telegram_dungqc_hai_buoc_co_ky_va_dung_lai_khong_ghi(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    _lenh(bot, "/dungqc", user=STRANGER)
    assert not fake_tg.sent() and not _ghi(core)
    _lenh(bot, "/dungqc")
    the = fake_tg.sent()[-1]
    assert loi_ky_thuat(the["text"]) == [] and _dung_khan_cap(c) is None and not _ghi(core)
    ok, no = _nut(the, 0), _nut(the, 1)
    for data in (ok, no):
        assert len(data.encode("utf-8")) <= 64
    bot.handle_update(_cb(ok, user=STRANGER))
    assert _dung_khan_cap(c) is None
    bot.handle_update(_cb(ok))
    ghi = _ghi(core)
    assert len(ghi) == 1 and ghi[0]["path"] == "/api/v5/qc/dung"
    assert json.loads(ghi[0]["data"]) == {"bat": True, "ly_do": "Anh/chị nhắn Dừng qua Telegram"}
    ky = {k.lower(): v for k, v in ghi[0]["headers"].items()}["x-vanphong-ky"]
    assert re.fullmatch(r"\d+\.[0-9a-f]{64}", ky)
    assert _dung_khan_cap(c)["bat"] is True and loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    bot.handle_update(_cb(ok))  # dùng lại: không ghi gì
    bot.handle_update(_cb(no))
    assert len(_ghi(core)) == 1


def test_telegram_chaylaiqc_va_huy_va_het_han(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    _lenh(bot, "/chaylaiqc")
    ok, no = _nut(fake_tg.sent()[-1], 0), _nut(fake_tg.sent()[-1], 1)
    bot.handle_update(_cb(no))
    assert not _ghi(core) and loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    _lenh(bot, "/chaylaiqc")
    ok = _nut(fake_tg.sent()[-1], 0)
    clock.t += tg.CONFIRM_TTL_S + 1
    bot.handle_update(_cb(ok))
    assert not _ghi(core) and "hết hạn" in fake_tg.sent()[-1]["text"]
    _lenh(bot, "/chaylaiqc")
    bot.handle_update(_cb(_nut(fake_tg.sent()[-1], 0)))
    ghi = _ghi(core)
    assert len(ghi) == 1 and json.loads(ghi[0]["data"]) == {"bat": False, "ly_do": ""}
    assert _dung_khan_cap(c)["bat"] is False


def test_telegram_tathetqc_hai_buoc_va_bao_so_muc(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    _lenh(bot, "/tathetqc")
    the = fake_tg.sent()[-1]
    assert loi_ky_thuat(the["text"]) == [] and not _ghi(core)
    assert c.execute("SELECT COUNT(*) FROM qc_de_nghi").fetchone()[0] == 0
    ok = _nut(the, 0)
    assert len(ok.encode("utf-8")) <= 64
    bot.handle_update(_cb(ok))
    ghi = _ghi(core)
    assert len(ghi) == 1 and ghi[0]["path"] == "/api/v5/qc/tat-het"
    assert json.loads(ghi[0]["data"]) == {"xac_nhan": "TẮT HẾT"}
    assert c.execute("SELECT COUNT(*) FROM qc_de_nghi").fetchone()[0] == 1
    cuoi = fake_tg.sent()[-1]["text"]
    assert "1 mục" in cuoi and loi_ky_thuat(cuoi) == []
    assert "Hoàn tác" not in cuoi and "trang chủ" not in cuoi
    assert "không hoàn tác được" in cuoi and "CEO" in cuoi and "Ads Manager" in cuoi
    bot.handle_update(_cb(ok))
    assert len(_ghi(core)) == 1


# ---- Final review 2: lời Telegram (M4, I2) và khoá thẻ theo công ty (M5) ----------------------

def test_telegram_help_co_lenh_quang_cao_va_nut_la_duyet(bot_qc) -> None:
    for lenh in ("/dungqc", "/chaylaiqc", "/tathetqc"):
        dong = next(d for d in tg.HELP_TEXT.splitlines() if d.startswith(f"• {lenh}:"))
        assert loi_ky_thuat(dong) == [], dong
    text, kb = tg.qc_card({"ma": "QC-20261208-001", "ma_bam": "h", "cau": "Tắt nhóm Áo thun", "het_han": ""}, "C:/x")
    assert "Duyệt" in kb["inline_keyboard"][0][0]["text"] and "Đồng ý" not in kb["inline_keyboard"][0][0]["text"]
    assert "Đồng ý" not in text and "Duyệt" in text


def test_telegram_duyet_xong_noi_se_thuc_hien_va_bao_ket_qua(bot_qc) -> None:
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    bot.sync(force=True)
    the = _the_qc(fake_tg)
    bot.handle_update(_cb(_nut(the, 0)))
    hoi = fake_tg.sent()[-1]
    assert "duyệt" in hoi["reply_markup"]["inline_keyboard"][0][0]["text"].lower() and "Đồng ý" not in hoi["text"]
    bot.handle_update(_cb(_nut(hoi, 0)))
    cuoi = fake_tg.sent()[-1]["text"]
    assert "sẽ thực hiện" in cuoi and "Kết quả nằm trên trang web" in cuoi and "sẽ làm:" not in cuoi
    assert loi_ky_thuat(cuoi) == []
    assert _duyet(c, dn["ma"]) == [("dong_y", "telegram", dn["ma_bam"])]


def test_telegram_the_khoa_theo_cong_ty_cong_ma(bot_qc) -> None:
    """M5: cùng mã đề nghị ở hai công ty là hai thẻ khác nhau; thẻ của công ty không đang mở thì không ghi gì."""
    bot, fake_tg, core, clock, c = bot_qc
    dn = _tao_cho_chu(c)
    bot.sync(force=True)
    the_a = _the_qc(fake_tg)
    core.thu_muc = "C:/CongTyAI/khac"
    bot.sync(force=True)
    the_b = [p for p in fake_tg.sent() if "reply_markup" in p and _nut(p, 0) == f"q:a:{_k(dn['ma'], core.thu_muc)}"]
    assert len(the_b) == 1 and _nut(the_a, 0) != _nut(the_b[0], 0)
    assert len(bot.state["the_qc"]) == 2
    for nut in (_nut(the_a, 0), _nut(the_b[0], 0)):
        assert len(nut.encode("utf-8")) <= 64
    # thẻ của công ty all1 trong lúc :8080 đang mở công ty khác: không hỏi xác nhận, không ghi
    bot.handle_update(_cb(_nut(the_a, 0)))
    bot.handle_update(_cb(_nut(the_a, 1)))
    assert not [y for y in core.yeu_cau if y["method"] == "POST"]
    assert "công ty khác" in fake_tg.sent()[-1]["text"] and loi_ky_thuat(fake_tg.sent()[-1]["text"]) == []
    # thẻ của công ty đang mở vẫn dùng được
    bot.handle_update(_cb(_nut(the_b[0], 0)))
    bot.handle_update(_cb(_nut(fake_tg.sent()[-1], 0)))
    assert _duyet(c, dn["ma"]) == [("dong_y", "telegram", dn["ma_bam"])]


def test_settings_cho_phep_cong_cu_quang_cao_chi_doc(tmp_path: Path) -> None:
    """M6: sáu công cụ quảng cáo chỉ đọc vào `permissions.allow`; `qc_de_nghi` thì không (đã qua hook)."""
    from ai_office.workspace_manager import _build_claude_settings, ensure_truc_ban_settings

    allow = _build_claude_settings(REPO_ROOT, tmp_path / "ws")["permissions"]["allow"]
    for ten in ("qc_tai_khoan", "qc_doi_tuong", "qc_so_lieu", "qc_trang_thai", "qc_bao_cao", "qc_hoc"):
        assert f"mcp__ai-office-memory__{ten}" in allow, ten
    assert QC_TOOL not in allow
    ws = tmp_path / "cu"
    (ws / ".claude").mkdir(parents=True)
    (ws / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": []}, "hooks": {}}),
                                                  encoding="utf-8")
    ensure_truc_ban_settings(ws, REPO_ROOT)
    sau = json.loads((ws / ".claude" / "settings.json").read_text(encoding="utf-8"))["permissions"]["allow"]
    assert "mcp__ai-office-memory__qc_bao_cao" in sau and QC_TOOL not in sau
