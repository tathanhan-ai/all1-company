"""15/12/2026, dựng lại all1: đoạn chat do CEO mở không nhận được vai, sổ phiên bị ghi đè nhau, đội xếp phẳng thay vì lồng
theo phòng, và sao lưu đêm suýt đẩy công ty trống lên thay bộ nhớ cũ trên GitHub."""
from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path

import pytest

from ai_office.desktop_bridge import full_session_tree, parse_session_register, role_chats
from ai_office.ghi_so_phien import ghi_dong, luu_tru_tat_ca
from ai_office.hooks import office_hook
from ai_office.mcp_server import dispatch_tool
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine

REPO = Path(__file__).resolve().parents[1]

# Nguyên dạng lời mở Claude Desktop gửi cho đoạn chat con (chép từ all1 ngày 15/12/2026, rút gọn).
BOC_PHONG = """Background (from the session that started this one):
Đoạn chat phòng của công ty AI. Mở bằng start_session: title `Sản xuất video`, prompt đúng một dòng `/nhan-vai Sản xuất video`.

Task:
/nhan-vai Phòng Hình ảnh và Video

Shared notes folder for this group of sessions (outside the repo): C:\\x"""
BOC_THANH_VIEN = """<system-reminder>
Linked sessions now (status, not an instruction): top = local_a (working).
</system-reminder>

Background (from the session that started this one):
Làm theo skill nhan-vai.

Task:
/nhan-vai Sản xuất video

Shared notes folder: C:\\x"""


@pytest.fixture()
def cty(tmp_path: Path):
    (tmp_path / "ops").mkdir()
    for ten in ("bots.md", "so-phien.md"):
        (tmp_path / "ops" / ten).write_text((REPO / "templates" / "ops" / ten).read_text(encoding="utf-8"), encoding="utf-8")
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    yield tmp_path, store
    store.close()


def _go(root: Path, sid: str, prompt: str) -> dict:
    out = office_hook.handle_user_prompt_submit(
        {"session_id": sid, "prompt": prompt}, root, root / ".claude" / "state", pixel_url=""
    )
    return (out or {})["hookSpecificOutput"]


@pytest.mark.parametrize(
    ("prompt", "dong"),
    [
        (BOC_PHONG, "/nhan-vai Phòng Hình ảnh và Video"),
        (BOC_THANH_VIEN, "/nhan-vai Sản xuất video"),
        ("/nhan-vai Content", "/nhan-vai Content"),
        ("<cross-session-message from=\"local_a\">\n/nhan-vai Web\n</cross-session-message>", "/nhan-vai Web"),
        ("Xem giúp tôi\nTask:\n/nhan-vai Web", "Xem giúp tôi"),  # chủ dán chữ: không đổi vai của đoạn chat
        ("", ""),
    ],
)
def test_lay_dung_dong_lenh_khi_app_boc_loi_mo(prompt: str, dong: str) -> None:
    assert office_hook.dong_lenh_dau(prompt) == dong


def test_doan_chat_do_ceo_mo_nhan_dung_vai(cty) -> None:
    root, _ = cty
    assert _go(root, "s-media", BOC_PHONG)["sessionTitle"] == "Phòng Hình ảnh và Video"
    assert _go(root, "s-sx", BOC_THANH_VIEN)["sessionTitle"] == "Sản xuất video"
    vai = office_hook._load_session_roles(root / ".claude" / "state")
    assert vai["s-media"]["role_slug"] == "media" and vai["s-sx"]["role_slug"] == "san-xuat"


def test_doan_chat_mo_truoc_ban_va_lay_vai_theo_so_phien(cty) -> None:
    root, _ = cty
    ghi_dong(root, vai="content", local_id="local_content1", ma_phien="s-cu")
    _go(root, "s-cu", "Chào")
    assert office_hook._get_session_role(root / ".claude" / "state", "s-cu")["role_slug"] == "content"
    _go(root, "s-la", "Chào")
    assert office_hook._get_session_role(root / ".claude" / "state", "s-la") is None


def test_hook_tu_dien_ma_phien_con_trong(cty) -> None:
    root, _ = cty
    st = root / ".claude" / "state"
    _go(root, "s-sx", BOC_THANH_VIEN)  # nhận vai trước khi có dòng trong sổ
    ghi_dong(root, vai="san-xuat", local_id="local_sx-0001")
    office_hook.handle_stop({"session_id": "s-sx", "last_assistant_message": "xong"}, st, root)

    def _ma() -> str:
        return next(r["ma_phien"] for r in parse_session_register(root)["rows"] if r["vai"] == "san-xuat")

    assert _ma() == "s-sx"
    _go(root, "s-khac", "/nhan-vai Sản xuất video")  # không thay mã đã có
    assert _ma() == "s-sx"


def test_nhieu_doan_chat_nhan_vai_cung_luc_khong_mat_vai(cty) -> None:
    root, _ = cty
    st = root / ".claude" / "state"
    with ThreadPoolExecutor(12) as ex:
        list(ex.map(lambda i: office_hook._save_session_role(st, f"s{i}", title="Content", role_slug="content"), range(24)))
    assert len(office_hook._load_session_roles(st)) == 24


def test_so_vai_dang_bi_giu_thi_khong_ghi_de_thanh_so_rong(cty, monkeypatch) -> None:
    from ai_office import thay_tep as tt

    root, _ = cty
    st = root / ".claude" / "state"
    office_hook._save_session_role(st, "s1", title="Leader", role_slug="leader")
    tep = office_hook._session_roles_path(st)
    monkeypatch.setattr(tt, "CHO_TOI_DA_GIAY", 0.1)
    that = Path.read_text

    def bi_giu(self: Path, *a, **k):
        if self == tep:
            raise PermissionError(5, "Access is denied")
        return that(self, *a, **k)

    monkeypatch.setattr(Path, "read_text", bi_giu)
    office_hook._save_session_role(st, "s2", title="Content", role_slug="content")
    monkeypatch.setattr(Path, "read_text", that)
    assert set(office_hook._load_session_roles(st)) == {"s1"}  # không đọc được thì không ghi, vai cũ còn nguyên
    office_hook._save_session_role(st, "s2", title="Content", role_slug="content")
    assert set(office_hook._load_session_roles(st)) == {"s1", "s2"}


def test_ca_doi_ghi_so_cung_luc_khong_de_nhau(cty) -> None:
    root, _ = cty
    ds = role_chats(root)
    duoi = (root / "ops" / "so-phien.md").read_text(encoding="utf-8").split("## Gọi tên khi điều phối")[1]

    def _mo(r: dict) -> None:
        assert ghi_dong(root, vai=r["vai"], local_id=f"local_{r['vai']}-01")["ok"]  # người mở ghi địa chỉ
        assert ghi_dong(root, vai=r["vai"], local_id=f"local_{r['vai']}-01", ma_phien=f"s-{r['vai']}")["ok"]  # tự ghi mã

    with ThreadPoolExecutor(16) as ex:
        list(ex.map(_mo, ds))
    rows = {x["vai"]: x for x in parse_session_register(root)["rows"]}
    assert set(rows) == {r["vai"] for r in ds} | {"ceo"}
    for r in ds:
        x = rows[r["vai"]]
        assert x["ten"] == r["doan_chat"] and x["ma_phien"] == f"s-{r['vai']}"
        assert x["trang_thai_so"] == ("ĐANG DÙNG" if r["bat"] else "CHỜ GỌI")
    assert rows["leader"]["nam_duoi"] == "thư mục thương hiệu"
    assert rows["san-xuat"]["nam_duoi"] == "Phòng Hình ảnh và Video"
    assert rows["facebook-ads"]["nam_duoi"] == rows["so-lieu"]["nam_duoi"] == "Phòng Quảng cáo và Số liệu"
    assert (root / "ops" / "so-phien.md").read_text(encoding="utf-8").split("## Gọi tên khi điều phối")[1] == duoi
    assert not list((root / "ops").glob("*.tmp"))


def test_dia_chi_moi_thi_dong_cu_sang_luu_tru_va_web_khong_hien_lai(cty) -> None:
    root, store = cty
    for ma in ("local_cu-001", "local_moi-01"):
        res = dispatch_tool(store, "dang_ky_phien", {"local_id": ma, "vai": "content", "tieu_de": "Content"})
        assert res["ok"] and res["so_phien"]["ok"]
    assert res["so_phien"]["da_luu_tru"] == ["local_cu-001"]
    dispatch_tool(store, "dang_ky_phien", {"local_id": "local_web-001", "vai": "web-seo", "tieu_de": "Web"})

    def _phang(ns: list[dict]) -> list[str]:
        return [x for n in ns for x in (n["local_id"], *_phang(n["children"]))]

    hien = _phang(full_session_tree(store.conn, root)["cay"])
    assert "local_moi-01" in hien and "local_cu-001" not in hien and "local_web-001" not in hien


def test_ghi_so_tu_choi_vai_la_va_vai_dang_tat(cty) -> None:
    root, _ = cty
    assert not ghi_dong(root, vai="vai-la", local_id="local_abc12")["ok"]
    assert not ghi_dong(root, vai="content", local_id="abc")["ok"]
    assert not ghi_dong(root, vai="web-seo", local_id="local_abc12", trang_thai="ĐANG DÙNG")["ok"]
    assert ghi_dong(root, vai="content", local_id="local_abc12", trang_thai="NGHỈ")["trang_thai"] == "NGHỈ"


def test_luu_tru_tat_ca_giu_mot_dong_ceo_trong(cty) -> None:
    root, _ = cty
    ghi_dong(root, vai="ceo", local_id="local_ceo-001", ma_phien="s1")
    ghi_dong(root, vai="content", local_id="local_con-001")
    assert luu_tru_tat_ca(root, "máy cũ") == 2
    rows = parse_session_register(root)["rows"]
    assert [(r["vai"], r["local_id"]) for r in rows] == [("ceo", "")]


def test_skill_mo_doi_long_theo_phong_khong_tach() -> None:
    sk = REPO / "templates" / "skills"
    mo = (sk / "mo-doan-chat" / "SKILL.md").read_text(encoding="utf-8")
    nhan = (sk / "nhan-vai" / "SKILL.md").read_text(encoding="utf-8")
    # Chủ chốt 15/12/2026: phòng ngang hàng CEO, agent nhỏ nằm trong phòng. CEO chỉ tách phòng, sau khi phòng đã mở xong.
    assert "Không bao giờ tách thành viên" in mo and "làm sau cùng" in mo and "├─ Phòng Hình ảnh và Video\n│  └─ Sản xuất video" in mo
    assert "mở thành viên được liệt kê" in nhan and "Không tách" in nhan and "dang_ky_phien(" in nhan
    assert "KHOI-PHUC-BO-NHO.cmd" in (sk / "phong-van-web" / "SKILL.md").read_text(encoding="utf-8")
    luat = (REPO / "templates" / "LUAT-CHUNG.md").read_text(encoding="utf-8")
    assert "nằm lồng trong đoạn chat phòng của mình" in luat


# --- sao lưu và khôi phục GitHub ---------------------------------------------------------------------


def _dung(ws: Path) -> None:
    from ai_office.workspace_manager import init_company_workspace

    init_company_workspace(
        slug="cty-demo", display_name="Cty Demo", workspace_path=ws, industry_template="ban-hang-online", engine_root=REPO
    )


def test_cai_lai_thi_khong_de_ban_cu_va_khoi_phuc_tai_cho(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.github_backup import (
        restore_company_from_github,
        save_github_backup_config,
        sync_company_to_github,
        xem_ban_tren_github,
    )
    from test_21_github_backup_and_ai_learning import _MockGitHubState, _start_mock_github_server

    tok = "github_pat_11ABCDEFG0123456789abcdef_XYZ0123456789abcdefghij"
    state = _MockGitHubState()
    srv = _start_mock_github_server(state)
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        # Lần cài trước: có bộ nhớ, có đội, đã sao lưu.
        monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "may-cu"))
        cu = tmp_path / "cu" / "cty-demo"
        _dung(cu)
        ghi_dong(cu, vai="content", local_id="local_maycu-01", ma_phien="s-may-cu")
        (cu / "wiki" / "san-pham.md").write_text("# Sản phẩm\n\nTrà sen của lần cài trước\n", encoding="utf-8")
        st = OfficeMemoryStore(db_path=cu / ".memory" / "office_brain.db", office_root=cu, enable_neural=False)
        st.remember(department="sales", title="Bảo hành", content="12 tháng", confidence_tier="VERIFIED")
        save_github_backup_config("cty-demo", github_repo="khach/kho-cty", github_token=tok)
        assert sync_company_to_github(st, OfficeOperationsEngine(st), api_base=base, uploads_base=base)["ok"]
        st.close()
        goi_cu, dau_cu = set(state.assets), state.branch_heads["main"]

        # Cài lại từ đầu, nối đúng kho đó. Sao lưu phải dừng, kho giữ nguyên.
        monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "may-moi"))
        moi = tmp_path / "moi" / "cty-demo"
        _dung(moi)
        ghi_dong(moi, vai="ceo", local_id="local_ceomoi-1", ma_phien="s-moi")
        save_github_backup_config("cty-demo", github_repo="khach/kho-cty", github_token=tok)
        dang_mo = OfficeMemoryStore(db_path=moi / ".memory" / "office_brain.db", office_root=moi, enable_neural=False)
        dang_mo.remember(department="sales", title="Của máy mới", content="x", confidence_tier="HYPOTHESIS")
        ops = OfficeOperationsEngine(dang_mo)
        for _ in range(2):
            r = sync_company_to_github(dang_mo, ops, force=True, api_base=base, uploads_base=base)
            assert r["ok"] is False and r["status"] == "can_khoi_phuc" and "KHOI-PHUC-BO-NHO.cmd" in r["error"]
        assert set(state.assets) == goi_cu and state.branch_heads["main"] == dau_cu

        xem = xem_ban_tren_github(github_repo="khach/kho-cty", github_token=tok, api_base=base)
        assert xem["co_bo_nho"] and xem["goi_day_du"].startswith("vps-migrate-") and xem["so_trang_wiki"] > 0

        # Khôi phục khi một đoạn chat vẫn đang giữ bộ nhớ (MCP): bản cũ về đủ, không hỏng tệp.
        res = restore_company_from_github(moi, github_repo="khach/kho-cty", github_token=tok, api_base=base)
        assert res["ok"] and res["used_release_zip"] and res["doan_chat_may_cu"] == 1
        assert dang_mo.conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        ten = {x[0] for x in dang_mo.conn.execute("SELECT title FROM memories").fetchall()}
        assert "Bảo hành" in ten and "Của máy mới" not in ten
        assert "lần cài trước" in (moi / "wiki" / "san-pham.md").read_text(encoding="utf-8")
        cat = moi / res["ban_truoc_khi_khoi_phuc"]
        assert (cat / "office_brain.db").is_file() and (cat / "ops" / "so-phien.md").is_file()
        assert [x["local_id"] for x in parse_session_register(moi)["rows"]] == ["local_ceomoi-1"]
        cfg = json.loads((moi / "company.json").read_text(encoding="utf-8-sig"))
        assert Path(cfg["engine_root"]) == REPO

        # Sau khôi phục, sao lưu chạy tiếp bình thường.
        assert sync_company_to_github(dang_mo, ops, force=True, api_base=base, uploads_base=base)["ok"]
        dang_mo.close()
    finally:
        srv.shutdown()


def test_chu_chon_bo_ban_cu_thi_moi_ghi_de(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office.github_backup import save_github_backup_config, sync_company_to_github
    from test_21_github_backup_and_ai_learning import _MockGitHubState, _start_mock_github_server

    tok = "github_pat_11ABCDEFG0123456789abcdef_XYZ0123456789abcdefghij"
    state = _MockGitHubState()
    srv = _start_mock_github_server(state)
    base = f"http://127.0.0.1:{srv.server_port}"
    try:
        for ten, ghi_de in (("a", False), ("b", True)):
            monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / f"home-{ten}"))
            ws = tmp_path / ten / "cty-demo"
            _dung(ws)
            save_github_backup_config("cty-demo", github_repo="khach/kho-cty", github_token=tok)
            st = OfficeMemoryStore(db_path=ws / ".memory" / "office_brain.db", office_root=ws, enable_neural=False)
            r = sync_company_to_github(
                st, OfficeOperationsEngine(st), ghi_de_ban_cu=ghi_de, force=True, api_base=base, uploads_base=base
            )
            st.close()
            assert r["ok"] is True
    finally:
        srv.shutdown()


def test_bo_cai_co_tep_khoi_phuc() -> None:
    raw = (REPO / "KHOI-PHUC-BO-NHO.cmd").read_bytes()
    assert b"\r\n" in raw and raw.isascii() and b"khoi-phuc-bo-nho.ps1" in raw
    ps = (REPO / "deploy" / "windows-vps" / "khoi-phuc-bo-nho.ps1").read_bytes()
    assert ps.startswith(b"\xef\xbb\xbf")
    chu = ps.decode("utf-8-sig")
    assert "AsSecureString" in chu and "'--token'" not in chu  # mã không nằm trên dòng lệnh
    assert "KHOI-PHUC-BO-NHO.cmd" in (REPO / "scripts" / "package_release.py").read_text(encoding="utf-8")
    assert "khoi-phuc-bo-nho.ps1" in (REPO / "deploy" / "windows-vps" / "khoi-dong-nhanh.ps1").read_text(encoding="utf-8-sig")


def test_kiem_thu_khong_cham_web_that() -> None:
    assert office_hook._resolve_core_url(None).endswith(":59998") and office_hook._resolve_pixel_url(None).endswith(":59998")


def test_tep_moi_da_vao_git_de_co_trong_goi() -> None:
    """Trình đóng gói chỉ lấy tệp git theo dõi: gói 5.3.62 đóng lần đầu thiếu ba tệp này."""
    import subprocess

    if not (REPO / ".git").exists():
        pytest.skip("không chạy trong kho git")
    tep = ["CAP-NHAT.cmd", "deploy/windows-vps/cap-nhat-nhanh.ps1", "KHOI-PHUC-BO-NHO.cmd", "deploy/windows-vps/khoi-phuc-bo-nho.ps1", "src/ai_office/ghi_so_phien.py", "src/ai_office/mo_doi.py"]
    out = subprocess.run(["git", "ls-files", *tep], cwd=REPO, capture_output=True, text=True, check=True).stdout.split()
    assert sorted(out) == sorted(tep)


def test_bo_gac_mo_claude_tu_thu_muc_nguoi_dung(monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office import desktop_watchdog as dw

    goi: list = []
    monkeypatch.setattr(dw.sys, "platform", "win32")
    monkeypatch.setattr(dw.os, "startfile", lambda url, **kw: goi.append((url, kw)), raising=False)
    dw._open_link("claude://x")
    assert goi == [("claude://x", {"cwd": str(Path.home())})]


def test_cong_ty_tro_lai_ban_cai_moi(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    import shutil

    from ai_office.workspace_manager import init_company_workspace, tro_lai_engine

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    ban = {}
    for v in ("VanPhongAI-v1", "VanPhongAI-v1.5"):  # tên bản mới có tên bản cũ ở đầu: không được thay chồng
        ban[v] = tmp_path / v
        for d in ("templates", "bin", "mcp"):
            shutil.copytree(REPO / d, ban[v] / d)
        (ban[v] / "src" / "ai_office" / "hooks").mkdir(parents=True)
    cu, moi = ban["VanPhongAI-v1"], ban["VanPhongAI-v1.5"]
    ws = tmp_path / "banhang"
    init_company_workspace(slug="banhang", display_name="Bán hàng", workspace_path=ws, industry_template="an-uong", engine_root=cu)
    st = ws / ".claude" / "settings.json"
    d = json.loads(st.read_text(encoding="utf-8"))
    d["hooks"]["Stop"].append({"hooks": [{"type": "command", "command": "chu-tu-them"}]})
    st.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    shutil.rmtree(cu)

    kq = tro_lai_engine(ws, moi)
    assert kq["doi"] and set(kq["tep"]) == {".mcp.json", ".claude/settings.json", "company.json"}
    srv = json.loads((ws / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["ai-office-memory"]
    assert Path(srv["command"]).is_file() and Path(srv["args"][0]).is_file() and srv["env"]["AI_OFFICE_ROOT"] == str(ws)
    text = st.read_text(encoding="utf-8")
    assert "VanPhongAI-v1.5" in text and "VanPhongAI-v1\\" not in text and "v1.5.5" not in text and "chu-tu-them" in text
    assert tro_lai_engine(ws, moi)["doi"] is False  # chạy lại không đổi gì


def test_khoi_dong_mo_lai_doan_chat_ceo_cu(cty) -> None:
    import os
    import re
    import subprocess

    if os.name != "nt":
        pytest.skip("chỉ Windows")
    root, _ = cty
    ps = (REPO / "deploy" / "windows-vps" / "khoi-dong-nhanh.ps1").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    ham = re.search(r"function Get-LinkDoanChatCeo.*?\n}\n", ps, re.S).group(0)
    tep = root / "thu.ps1"
    tep.write_text(ham + f"Write-Output ('[' + (Get-LinkDoanChatCeo '{root}') + ']')\n", encoding="utf-8-sig")

    def _chay() -> str:
        return subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(tep)],
                              capture_output=True, text=True, check=True).stdout.strip()

    assert _chay() == "[]"  # chưa có đoạn chat CEO: mở đoạn chat mới với /truc-ban
    ghi_dong(root, vai="content", local_id="local_content-9")
    ghi_dong(root, vai="ceo", local_id="local_def2c6d5-1a2b", ma_phien="s1")
    assert _chay() == "[claude://claude.ai/epitaxy/local_def2c6d5-1a2b]"


def test_cong_ty_ban_cu_duoc_cap_nhat_khi_khoi_dong(tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys) -> None:
    import shutil

    from ai_office import cli
    from ai_office.workspace_manager import init_company_workspace

    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "home"))
    cu = tmp_path / "ban-cu"
    shutil.copytree(REPO / "templates", cu / "templates")
    rel = Path("skills") / "mo-doan-chat" / "SKILL.md"
    (cu / "templates" / rel).write_text("---\nname: mo-doan-chat\ndescription: \"cũ\"\n---\n\n# Xếp phẳng\n", encoding="utf-8")
    ws = tmp_path / "banhang"
    init_company_workspace(slug="banhang", display_name="Bán hàng", workspace_path=ws, industry_template="an-uong", engine_root=cu)
    sk = ws / ".claude" / rel
    assert "Xếp phẳng" in sk.read_text(encoding="utf-8")
    lenh = ["--workspace", str(ws), "upgrade-company", "--apply", "--neu-can", "--engine-root", str(REPO)]
    assert cli.main(lenh) == 0
    assert "Không bao giờ tách thành viên" in sk.read_text(encoding="utf-8")
    capsys.readouterr()
    assert cli.main(lenh) == 0 and '"da_moi"' in capsys.readouterr().out  # lần sau không làm gì, không thêm bản sao lưu


def test_thu_muc_pixel_agents_giu_quyen_ke_thua(tmp_path: Path) -> None:
    import os
    import subprocess

    from ai_office.tunnel import ensure_standalone_token

    if os.name != "nt":
        pytest.skip("quyền thư mục Windows")
    ensure_standalone_token(tmp_path)
    out = subprocess.run(["icacls", str(tmp_path / ".pixel-agents")], capture_output=True, text=True, errors="replace").stdout
    assert "(I)" in out  # quyền kế thừa từ thư mục cha, không phải danh sách riêng chỉ cho chủ sở hữu


@pytest.mark.parametrize(
    ("thieu", "duong", "du"),
    [("", "C:\\Moi\\deploy\\windows-vps", True), ("TuXa", "C:\\Moi\\deploy\\windows-vps", False), ("", "C:\\Cu\\deploy\\windows-vps", False)],
)
def test_khoi_dong_biet_thieu_viec_hen_gio(tmp_path: Path, thieu: str, duong: str, du: bool) -> None:
    """Máy khách 15/12/2026: thiếu AI-Office-TuXa / Telegram mà không ai báo, bot và tunnel kẹt "Đang khởi động"."""
    import os
    import re
    import subprocess

    if os.name != "nt":
        pytest.skip("chỉ Windows")
    ps = (REPO / "deploy" / "windows-vps" / "khoi-dong-nhanh.ps1").read_text(encoding="utf-8-sig").replace("\r\n", "\n")
    ham = re.search(r"function Test-ViecHenGioDu.*?\n}\n", ps, re.S).group(0).replace("$PSScriptRoot", "'C:\\Moi\\deploy\\windows-vps'")
    gia = (
        "function Get-ScheduledTask { param($TaskName, $ErrorAction)\n"
        f"  if ($TaskName -eq 'AI-Office-{thieu}') {{ return $null }}\n"
        f"  [pscustomobject]@{{ Actions = @([pscustomobject]@{{ Arguments = '-File \"{duong}\\start-office.ps1\"' }}) }} }}\n"
    )
    tep = tmp_path / "thu.ps1"
    tep.write_text(gia + ham + "Write-Output (Test-ViecHenGioDu)\n", encoding="utf-8-sig")
    out = subprocess.run(["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(tep)], capture_output=True, text=True)
    assert out.stdout.strip() == str(du), out.stdout + out.stderr
    # Kiểm cả khi máy đã có công ty, không chỉ lúc tạo công ty đầu.
    assert "if (-not $KhongHoiTuKhoiDong) {\n    Register-AiOfficeAutoStart" in ps and "-Verb RunAs" in ps


# --- /truc-ban lần đầu tự mở đội --------------------------------------------------------------------


def test_ke_hoach_mo_doi_dung_cay_va_khong_qua_5_doan_chat(cty) -> None:
    from ai_office.mo_doi import THANH_VIEN_MOI_LUOT, TOI_DA_CUNG_LUC

    root, store = cty
    kh = dispatch_tool(store, "mo_doi", {})
    assert kh["can_mo"] and kh["so_doan_chat"] == len(role_chats(root)) == 16
    cay = {p["ten"]: [t["ten"] for t in p["thanh_vien"]] for d in kh["dot"] for p in d}
    assert {k: set(v) for k, v in cay.items()} == {
        "Phòng Chiến lược và Nội dung": {"Nghiên cứu", "Content", "Social", "Seeding", "Đăng bài"},
        "Phòng Hình ảnh và Video": {"Sản xuất video"},
        "Số liệu": {"Facebook Ads", "TikTok Ads", "Google Ads"},
        "Sản phẩm": {"Sale"},
        "Tech": {"Web"},
    }
    for d in kh["dot"]:
        assert 1 + sum(1 + min(len(p["thanh_vien"]), THANH_VIEN_MOI_LUOT) for p in d) <= TOI_DA_CUNG_LUC
        for p in d:
            assert p["prompt"] == f"/nhan-vai {p['ten']}" and p["bo_nao"] in ("opus", "sonnet", "haiku")
            assert all(f"`{t['ten']}`" in p["background"] for t in p["thanh_vien"]) and "không tách ra" in p["background"]


def test_mo_do_dang_thi_chi_con_phan_thieu(cty) -> None:
    root, store = cty
    ghi_dong(root, vai="leader", local_id="local_lead-001")
    for v in ("nghien-cuu", "content", "social", "seeding"):
        ghi_dong(root, vai=v, local_id=f"local_{v}-1")
    kh = dispatch_tool(store, "mo_doi", {})
    assert "Phòng Chiến lược và Nội dung" not in [p["ten"] for d in kh["dot"] for p in d]
    le = kh["phong_thieu_thanh_vien"]
    assert [t["ten"] for t in le[0]["thanh_vien"]] == ["Đăng bài"] and le[0]["local_id"] == "local_lead-001"
    for r in role_chats(root):
        ghi_dong(root, vai=r["vai"], local_id=f"local_{r['vai']}-9")
    kh = dispatch_tool(store, "mo_doi", {})
    assert kh["can_mo"] is False and kh["dot"] == [] and kh["phong_thieu_thanh_vien"] == []


def test_cho_doan_chat_chay_xong_luot_dau(cty) -> None:
    from ai_office.desktop_bridge import SESSION_HEARTBEAT_ROLE, touch_heartbeat
    from ai_office.mo_doi import cho_xong

    root, store = cty
    db = store.db_path_str
    ghi_dong(root, vai="content", local_id="local_content-1", ma_phien="s-c")
    touch_heartbeat(db, session_id="s-c", role=SESSION_HEARTBEAT_ROLE, state="dang_lam")
    gio = iter(range(0, 1000, 2))
    kq = cho_xong(root, db, ["content", "social"], toi_da_s=6, ngu=lambda _s: None, dong_ho=lambda: next(gio))
    assert kq["con_cho"] == ["content", "social"] and kq["xong"] == []

    def _xong(_s: float) -> None:  # trong lúc chờ: content xong, social ghi sổ và xong
        ghi_dong(root, vai="social", local_id="local_social-1", ma_phien="s-s")
        for sid in ("s-c", "s-s"):
            touch_heartbeat(db, session_id=sid, role=SESSION_HEARTBEAT_ROLE, state="ranh")

    assert cho_xong(root, db, ["content", "social"], ngu=_xong)["con_cho"] == []


def test_skill_truc_ban_tu_mo_doi_lan_dau() -> None:
    sk = REPO / "templates" / "skills"
    tb = (sk / "truc-ban" / "SKILL.md").read_text(encoding="utf-8")
    assert "tự mở đội ngay ở lượt này" in tb and "`mo_doi()`" in tb and "/truc-ban chỉ ceo" in tb
    mo = (sk / "mo-doan-chat" / "SKILL.md").read_text(encoding="utf-8")
    assert "mo_doi(cho_vai=" in mo and "vừa gõ `/truc-ban`" in mo
    assert "tối đa 3 đoạn chat một lần" in (sk / "nhan-vai" / "SKILL.md").read_text(encoding="utf-8")
    assert "`mo_doi()`" in (sk / "phong-van-web" / "SKILL.md").read_text(encoding="utf-8")


def test_ma_phien_cua_nguoi_mo_khong_ghi_cho_thanh_vien(cty) -> None:
    root, _ = cty
    ghi_dong(root, vai="media", local_id="local_media-1", ma_phien="s-media")
    assert ghi_dong(root, vai="san-xuat", local_id="local_sx-0001", ma_phien="s-media")["ma_phien"] == ""
    assert ghi_dong(root, vai="san-xuat", local_id="local_sx-0001", ma_phien="s-sx")["ma_phien"] == "s-sx"
    assert ghi_dong(root, vai="media", local_id="local_media-1", ma_phien="s-media")["ma_phien"] == "s-media"


def test_mo_xong_thi_dong_dung_the_xin_quyen_do(cty) -> None:
    root, store = cty
    ops = OfficeOperationsEngine(store, roster_preset="modular_v5")
    cong_cu = "mcp__ccd_session__start_session"
    ma = {}
    for ten in ("Content", "Social"):
        q = office_hook.permission_question(cong_cu, {"title": ten, "prompt": f"/nhan-vai {ten}"}, "CEO")
        ma[ten] = ops.enqueue_question(session_id="s1", role_slug="ceo", role_title="CEO", questions=[q])["question_id"]
    goi = {"session_id": "s1", "tool_name": cong_cu, "tool_input": {"title": "Content"}}
    assert office_hook.dong_the_xin_quyen(goi, root) == 1
    tt = dict(store.conn.execute("SELECT question_id, status FROM office_questions").fetchall())
    assert tt[ma["Content"]] == office_hook.QUESTION_EXPIRED and tt[ma["Social"]] == "pending"
    assert office_hook.dong_the_xin_quyen({**goi, "session_id": "s-khac"}, root) == 0


def test_phan_ho_so_cho_duyet_len_hop_thu_va_telegram(tmp_path: Path) -> None:
    from fastapi.testclient import TestClient

    from ai_office.web_interview import create_proposal
    from ai_office.webapp.server import create_app

    app = create_app(office_root=tmp_path, enable_neural=False, seed_if_empty=False)
    with TestClient(app) as c:
        truoc = c.get("/api/v6/tong-quan").json()["cho_duyet"]
        conn = app.state.store.conn
        ma = [create_proposal(conn, topic=cd, title=f"Phần {cd}", content="Nội dung")["id"] for cd in ("san_pham", "khach_hang")]
        ds = c.get("/api/v5/phong-van/cho-duyet").json()["de_xuat"]
        assert [p["id"] for p in ds] == ma
        assert c.get("/api/v6/tong-quan").json()["cho_duyet"] == truoc + 2
        viec = [v for v in c.get("/api/v5/telegram/viec-cho").json()["viec"] if v["loai"] == "ho_so"]
        assert [v["tieu_de"] for v in viec] == ["Phần san_pham", "Phần khach_hang"]
        c.post(f"/api/v5/de-xuat/{ma[0]}/quyet-dinh", json={"quyet_dinh": "duyet"})
        assert [p["id"] for p in c.get("/api/v5/phong-van/cho-duyet").json()["de_xuat"]] == ma[1:]
