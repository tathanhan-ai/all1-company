from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from ai_office import all1_workflow_cai, cli

EXE = Path(r"C:\U\TTA-VideoFlow-MCP\tta-videoflow-mcp.exe")


def _snap(root: Path) -> list[str]:
    return sorted(str(p.relative_to(root)) for p in root.rglob("*"))


def test_noi_mcp_them_khi_thieu_va_giu_khoa_khac(tmp_path):
    cj = tmp_path / ".claude.json"
    cj.write_text(json.dumps({"projects": {"a": 1}, "mcpServers": {"khac": {"command": "x"}}}), encoding="utf-8")
    assert all1_workflow_cai.noi_mcp_claude_code(cj, EXE) == "da_them"
    d = json.loads(cj.read_text(encoding="utf-8"))
    assert d["projects"] == {"a": 1} and "khac" in d["mcpServers"]
    assert d["mcpServers"]["tta-videoflow"] == {"type": "stdio", "command": str(EXE), "args": ["auto"], "env": {}}
    assert list(tmp_path.glob(".claude.json.bak-vanphong-*"))
    assert not list(tmp_path.glob("*.tmp"))


def test_noi_mcp_da_co_khong_ghi(tmp_path):
    cj = tmp_path / ".claude.json"
    cj.write_text(json.dumps({"mcpServers": {"tta-videoflow": {"command": "y"}}}), encoding="utf-8")
    os.utime(cj, (1_000_000_000, 1_000_000_000))
    assert all1_workflow_cai.noi_mcp_claude_code(cj, EXE) == "da_co"
    assert cj.stat().st_mtime == 1_000_000_000
    assert not list(tmp_path.glob(".claude.json.bak-vanphong-*"))


def test_noi_mcp_tep_hong_khong_dong(tmp_path):
    cj = tmp_path / ".claude.json"
    cj.write_text("{hỏng", encoding="utf-8")
    assert all1_workflow_cai.noi_mcp_claude_code(cj, Path("x.exe")) == "loi_doc"
    assert cj.read_text(encoding="utf-8") == "{hỏng"
    assert _snap(tmp_path) == [".claude.json"]


def test_noi_mcp_dry_run_khong_ghi(tmp_path):
    cj = tmp_path / ".claude.json"
    cj.write_text("{}", encoding="utf-8")
    assert all1_workflow_cai.noi_mcp_claude_code(cj, EXE, dry_run=True) == "da_them"
    assert cj.read_text(encoding="utf-8") == "{}" and _snap(tmp_path) == [".claude.json"]


def test_doi_skill_tta_chi_ba_ten(tmp_path):
    for t in ("tta-flow", "autovideo", "humanizer", "khac"):
        (tmp_path / "skills" / t).mkdir(parents=True)
    da = all1_workflow_cai.doi_skill_tta(tmp_path / "skills", tmp_path / "luu")
    assert sorted(da) == ["autovideo", "humanizer", "tta-flow"]
    assert (tmp_path / "skills" / "khac").is_dir() and (tmp_path / "luu" / "tta-flow").is_dir()
    assert not (tmp_path / "skills" / "tta-flow").exists()


def test_ghi_video_flow_giu_kieu_a_cu(tmp_path):
    (tmp_path / "company.json").write_text(
        json.dumps({"slug": "all1", "x": 1, "video_flow": {"kieu_a": True}}), encoding="utf-8")
    all1_workflow_cai.ghi_video_flow_cong_ty(tmp_path, tmp_path / "VanPhongAI-Flow" / "all1")
    d = json.loads((tmp_path / "company.json").read_text(encoding="utf-8"))
    assert d["video_flow"]["kieu_a"] is True and d["x"] == 1 and d["slug"] == "all1"
    assert d["video_flow"]["thu_muc"].endswith("all1")


def _may(tmp_path, monkeypatch, *, co_mcp=True):
    profile = tmp_path / "profile"
    home = tmp_path / "home"
    root = tmp_path / "cty"
    for p in (profile, home, root):
        p.mkdir()
    (root / "company.json").write_text(json.dumps({"slug": "all1"}), encoding="utf-8")
    (profile / ".claude.json").write_text(json.dumps({"mcpServers": {"tta-videoflow": {}}}), encoding="utf-8")
    (profile / ".claude" / "skills" / "tta-flow").mkdir(parents=True)
    app = tmp_path / "TTA VideoFlow.exe"
    app.write_bytes(b"")
    monkeypatch.setattr("ai_office.all1_workflow.tim_mcp_exe", lambda: EXE if co_mcp else None)
    return profile, home, root, app


def test_noi_cong_ty_moi_kieu_a_false_va_viec_tay(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=False, dry_run=False, profile=profile, home=home)
    assert kq["mcp"] == "da_co" and kq["du_an_nen"] is False
    assert any("dự án tên nen" in v for v in kq["viec_tay"])
    assert kq["skill_da_doi"] == ["tta-flow"]
    thu_muc = profile / "VanPhongAI-Flow" / "all1"
    assert (thu_muc / "du-an").is_dir() and (thu_muc / "xuat").is_dir()
    d = json.loads((root / "company.json").read_text(encoding="utf-8"))
    assert d["video_flow"] == {"kieu_a": False, "thu_muc": str(thu_muc)}
    assert json.loads((home / "config" / "videoflow.json").read_text(encoding="utf-8"))["app"] == str(app)


def test_noi_du_an_nen_co_san(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    (profile / "VanPhongAI-Flow" / "all1" / "du-an" / "nen").mkdir(parents=True)
    kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
    assert kq["du_an_nen"] is True and not any("dự án tên nen" in v for v in kq["viec_tay"])


def test_noi_giu_skill_tta(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
    assert kq["skill_da_doi"] == []
    assert (profile / ".claude" / "skills" / "tta-flow").is_dir()


def test_noi_thieu_app(tmp_path, monkeypatch):
    profile, home, root, _ = _may(tmp_path, monkeypatch)
    kq = all1_workflow_cai.noi(root=root, app=None, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
    assert kq["app"] is None and any("-AppVideoflow" in v for v in kq["viec_tay"])
    assert not (home / "config").exists()


def test_dry_run_khong_ghi_gi(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch, co_mcp=True)
    (profile / ".claude.json").write_text("{}", encoding="utf-8")
    truoc = (_snap(tmp_path), (root / "company.json").read_bytes(), (profile / ".claude.json").read_bytes())
    kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=False, dry_run=True, profile=profile, home=home)
    assert kq["mcp"] == "da_them" and kq["skill_da_doi"] == ["tta-flow"]
    assert (_snap(tmp_path), (root / "company.json").read_bytes(), (profile / ".claude.json").read_bytes()) == truoc


def test_cli_videoflow_noi_dry_run(tmp_path, monkeypatch, capsys):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    monkeypatch.setenv("USERPROFILE", str(profile))
    monkeypatch.setenv("AI_OFFICE_HOME", str(home))
    truoc = _snap(tmp_path)
    rc = cli.main(["videoflow", "noi", "--workspace", str(root), "--app", str(app), "--dry-run"])
    assert rc == 0
    kq = json.loads(capsys.readouterr().out)
    assert kq["mcp"] == "da_co" and kq["thu_muc"].endswith("all1")
    assert _snap(tmp_path) == truoc


def test_cli_videoflow_trang_thai(monkeypatch, capsys):
    monkeypatch.setattr("ai_office.all1_workflow.trang_thai", lambda **k: {"trang_thai": "chua_cai"})
    assert cli.main(["videoflow", "trang-thai"]) == 0
    assert json.loads(capsys.readouterr().out)["trang_thai"] == "chua_cai"


# ---------------------------------------------------------------- vòng sửa 1

def test_noi_mcp_doi_trong_luc_ghi_khong_de_ban_cua_claude(tmp_path, monkeypatch):
    cj = tmp_path / ".claude.json"
    cj.write_text(json.dumps({"projects": {}}), encoding="utf-8")
    cua_claude = json.dumps({"projects": {"moi": 1}, "mcpServers": {}}, indent=3)

    def claude_ghi_xen_vao():
        cj.write_text(cua_claude, encoding="utf-8")

    monkeypatch.setattr(all1_workflow_cai, "_truoc_khi_thay", claude_ghi_xen_vao)
    assert all1_workflow_cai.noi_mcp_claude_code(cj, EXE) == "doi_trong_luc_ghi"
    assert cj.read_text(encoding="utf-8") == cua_claude
    assert not list(tmp_path.glob("*.tmp"))


def test_noi_mcp_sao_luu_la_ban_da_doc(tmp_path):
    cj = tmp_path / ".claude.json"
    goc = json.dumps({"projects": {"a": 1}}, indent=2)
    cj.write_text(goc, encoding="utf-8")
    assert all1_workflow_cai.noi_mcp_claude_code(cj, EXE) == "da_them"
    (bak,) = tmp_path.glob(".claude.json.bak-vanphong-*")
    assert bak.read_text(encoding="utf-8") == goc


def test_noi_mcp_loi_ghi_khong_traceback(tmp_path, monkeypatch):
    cj = tmp_path / ".claude.json"
    cj.write_text(json.dumps({"a": 1}), encoding="utf-8")
    truoc = cj.read_bytes()

    def hong(*a, **k):
        raise PermissionError("khoa")

    monkeypatch.setattr(all1_workflow_cai.os, "replace", hong)
    assert all1_workflow_cai.noi_mcp_claude_code(cj, EXE) == "loi_ghi"
    assert cj.read_bytes() == truoc
    assert not list(tmp_path.glob("*.tmp"))


def test_noi_khong_no_khi_loi_ghi_va_doi_trong_luc_ghi(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    for tt, tu_khoa in (("loi_ghi", "ghi"), ("doi_trong_luc_ghi", "đóng Claude")):
        monkeypatch.setattr(all1_workflow_cai, "noi_mcp_claude_code", lambda *a, _t=tt, **k: _t)
        kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
        assert kq["mcp"] == tt and any(tu_khoa in v for v in kq["viec_tay"])


def test_company_json_hong_khong_bi_xoa(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    (root / "company.json").write_text("{hỏng", encoding="utf-8")
    kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
    assert (root / "company.json").read_text(encoding="utf-8") == "{hỏng"
    assert any("company.json" in v for v in kq["viec_tay"])


def test_company_json_khong_phai_dict_giu_nguyen(tmp_path):
    (tmp_path / "company.json").write_text("[1, 2]", encoding="utf-8")
    assert all1_workflow_cai.ghi_video_flow_cong_ty(tmp_path, tmp_path / "x") is None
    assert (tmp_path / "company.json").read_text(encoding="utf-8") == "[1, 2]"


def test_company_json_thieu_khong_tao(tmp_path, monkeypatch):
    profile, home, root, app = _may(tmp_path, monkeypatch)
    (root / "company.json").unlink()
    kq = all1_workflow_cai.noi(root=root, app=app, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
    assert not (root / "company.json").exists()
    assert any("company.json" in v for v in kq["viec_tay"])


@pytest.mark.parametrize("ten", ["Uninstall TTA VideoFlow.exe", "unins000.exe", "UNINSTALL.EXE"])
def test_noi_tu_choi_exe_go_cai(tmp_path, monkeypatch, ten):
    profile, home, root, _ = _may(tmp_path, monkeypatch)
    gc = tmp_path / ten
    gc.write_bytes(b"")
    kq = all1_workflow_cai.noi(root=root, app=gc, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
    assert kq["app"] is None and any("-AppVideoflow" in v for v in kq["viec_tay"])
    assert not (home / "config" / "videoflow.json").exists()


def test_noi_tu_choi_thu_muc_va_khong_phai_exe(tmp_path, monkeypatch):
    profile, home, root, _ = _may(tmp_path, monkeypatch)
    thu_muc = tmp_path / "TTA VideoFlow"
    thu_muc.mkdir()
    bat = tmp_path / "chay.bat"
    bat.write_bytes(b"")
    for a in (thu_muc, bat):
        kq = all1_workflow_cai.noi(root=root, app=a, giu_skill_tta=True, dry_run=False, profile=profile, home=home)
        assert kq["app"] is None and any("-AppVideoflow" in v for v in kq["viec_tay"])
    assert not (home / "config" / "videoflow.json").exists()
