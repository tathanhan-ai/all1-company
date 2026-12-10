"""Làm video theo video mẫu bằng `flow_decompose_video` của ALL1 WorkFlow (TTA VideoFlow).

Vai Sản xuất video phân tích mẫu (skill `lam-theo-video-mau`, không tốn tín dụng); Media lập bảng cảnh từ bản phân tích
(`bang-canh-flow`, chỉ đọc tệp, không gọi MCP). Luật quyền: mặc định `analyze_only`; lấy chuyển động, nền, mặt từ mẫu
cần văn bản cho phép; không bao giờ ghép mặt người thật vào video của người khác.
"""

from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from ai_office import roster_catalog

ROOT = Path(__file__).resolve().parents[1]
TPL = ROOT / "templates"
SKILL = TPL / "modules" / "san-xuat" / "skills" / "lam-theo-video-mau" / "SKILL.md"


def _doc(p: Path) -> str:
    return p.read_text(encoding="utf-8")


def _front(p: Path) -> dict:
    return yaml.safe_load(_doc(p).split("---\n", 2)[1])


def test_skill_moi_co_luat_quyen_va_cong_cu_phan_tich() -> None:
    fm = _front(SKILL)
    assert fm["name"] == "lam-theo-video-mau" and fm["user-invocable"] is False
    sk = _doc(SKILL)
    for must in ("flow_decompose_video", "applyToPlan: false", "`analyze_only` (mặc định)", "Phiếu không ghi chế độ thì dùng `analyze_only`",
                 "motion_clone", "clean_background", "face_swap", "có văn bản cho phép dùng", "văn bản cho phép dùng mặt",
                 "Không bao giờ ghép mặt người thật vào video của người khác", "KẸT CHO_CHU",
                 "Không tự hạ xuống chế độ thấp hơn", "được thay bảng cảnh", "T/phan-tich-mau/decompose.json",
                 "T/phan-tich-mau.md", "CHỜ CHẤM", "tác vụ con `san-xuat`", "mcp_rules", "không tốn tín dụng",
                 "references/<tag>/decompose.json", "automation.json"):
        assert must in sk, must
    # Phân tích không chạy tạo video: không có flow_run_plan được phép trong skill này.
    luat = sk.split("## Luật cứng", 1)[1]
    assert "Không gọi `flow_run_plan`, `flow_redo_scene`, `flow_run_tool`" in luat
    for muc in ("## Đầu vào bắt buộc", "## Các bước", "## Danh sách kiểm", "## Ví dụ đạt", "## Ví dụ không đạt", "## Luật cứng"):
        assert muc in sk, muc


def test_bang_canh_flow_doc_phan_tich_mau_va_khong_goi_mcp() -> None:
    media = _doc(TPL / "skills" / "bang-canh-flow" / "SKILL.md")
    assert "không gọi công cụ của MCP `tta-videoflow`" in media
    phan = media.split("## Khi phiếu có phân tích video mẫu", 1)[1].split("\n## ", 1)[0]
    for must in ("phan-tich-mau.md", "phan-tich-mau/decompose.json", "refStartSecs", "refEndSecs", "sourceFrame",
                 "attachRefVideo", "`analyze_only` thì để `null`", "Không chép lời", "kịch bản đã duyệt", '"dialect": "neutral"'):
        assert must in phan, must
    assert "không gọi công cụ của MCP `tta-videoflow`" in phan


def test_danh_muc_va_ho_so_tro_toi_skill_moi() -> None:
    danh_muc = _doc(TPL / "modules" / "san-xuat" / "DANH-MUC-SKILL.md")
    assert "## lam-theo-video-mau" in danh_muc
    muc = danh_muc.split("## lam-theo-video-mau", 1)[1].split("\n## ", 1)[0]
    for must in ("**Dùng khi:**", "**Đầu vào:**", "**Đầu ra:**", "**Danh sách kiểm:**", "flow_decompose_video", "analyze_only"):
        assert must in muc, must
    roles = roster_catalog.CANONICAL_ROLE_BY_SLUG
    assert "lam-theo-video-mau" in roles["san-xuat"]["default_skills"]
    assert _front(TPL / "agents" / "san-xuat.md")["skills"] == list(roles["san-xuat"]["default_skills"])
    assert "`lam-theo-video-mau`" in _doc(TPL / "agents" / "san-xuat.md")
    assert "`lam-theo-video-mau`" in _doc(TPL / "agents" / "media.md")
    assert "lam-theo-video-mau" in _doc(TPL / "skills" / "autovideo" / "formats" / "bam-mau-video-co-san.md")
    assert "lam-theo-video-mau" in _doc(TPL / "kho-skill-ngoai.md")
    assert "`lam-theo-video-mau`" in _doc(ROOT / "THIRD-PARTY-NOTICES.md")
    for p in (TPL / "agents" / "san-xuat.md", TPL / "agents" / "media.md"):
        assert p.stat().st_size <= 24_000, p.name


@pytest.mark.parametrize("bat_san_xuat", [True, False])
def test_cong_ty_moi_co_skill_khi_bat_san_xuat(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bat_san_xuat: bool) -> None:
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    ws = tmp_path / "cty"
    init_company_workspace(slug="cty-mau", display_name="Cty Mẫu", workspace_path=ws, industry_template="b2b-dich-vu",
                           engine_root=ROOT, enabled_modules=["san-xuat"] if bat_san_xuat else [])
    sk = ws / ".claude" / "skills" / "lam-theo-video-mau" / "SKILL.md"
    flow = ws / ".claude" / "skills" / "dung-video-flow" / "SKILL.md"
    assert sk.is_file() is bat_san_xuat and flow.is_file() is bat_san_xuat
    if bat_san_xuat:
        assert sk.read_bytes() == SKILL.read_bytes()
        assert "## lam-theo-video-mau" in _doc(ws / "ops" / "danh-muc" / "san-xuat.md")
    # Bảng cảnh của Media là skill lõi: công ty nào cũng có phần mới.
    assert "## Khi phiếu có phân tích video mẫu" in _doc(ws / ".claude" / "skills" / "bang-canh-flow" / "SKILL.md")
