"""Bản sao lưu đủ trí nhớ từng vai, bình luận, lời chủ; giữ nhiều gói; che tên khách (docs/36 E5, E9)."""
from __future__ import annotations

import json
from pathlib import Path

import pytest

from ai_office import company_backup as cb
from ai_office import github_backup as gb
from ai_office import loi_chu, phieu_giao
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_tep import dong_bo_tep_phieu
from ai_office.security import che_ten_nguoi


def _mo(goc: Path) -> OfficeOperationsEngine:
    goc.mkdir(parents=True, exist_ok=True)
    (goc / "company.json").write_text(json.dumps({"slug": "cty", "display_name": "Công ty"}), encoding="utf-8")
    kho = OfficeMemoryStore(db_path=goc / ".memory" / "office_brain.db", office_root=goc, enable_neural=False)
    return OfficeOperationsEngine(kho, roster_preset="modular_v5")


@pytest.fixture
def ops(tmp_path):
    may = _mo(tmp_path / "cty")
    yield may
    may.store.close()


def _tep(goc: Path, rel: str, chu: str) -> None:
    (goc / rel).parent.mkdir(parents=True, exist_ok=True)
    (goc / rel).write_text(chu, encoding="utf-8")


def test_tri_nho_tung_vai_nam_trong_ca_hai_ban_sao_luu(ops) -> None:
    goc = Path(ops.office_root)
    _tep(goc, ".claude/agent-memory/san-xuat/MEMORY.md", "Chờ timeline nạp xong rồi mới xuất.")
    _tep(goc, "quyet-dinh/2026-12-24-a.md", "Miễn ship")
    tren_kho = gb.export_github_tree_files(ops.store, ops)
    tai_may = dict(cb._iter_safe_workspace_files(goc))
    for rel in (".claude/agent-memory/san-xuat/MEMORY.md", "quyet-dinh/2026-12-24-a.md"):
        assert rel in tren_kho and rel in tai_may


def _binh_luan(ops, chu: str) -> str:
    ma = ops.create_delegated_task(title="Trực khách", assignee_slug="content", delegated_by="ceo")["task_code"]
    phieu_giao.them_binh_luan(ops, ma, noi_dung=chu, tac_gia_loai="vai", tac_gia="ceo", nguon="cong_cu")
    dong_bo_tep_phieu(ops, ma=ma)
    return ma


def test_chi_dao_dai_khong_bi_cat_trong_ban_sao_phieu(ops) -> None:
    dai = "1. Không nhắn trùng. " + "Đọc lại hội thoại trước khi gửi. " * 30 + "2. Việc gấp gọi CEO ngay."
    ma = _binh_luan(ops, dai)
    chu = (Path(ops.office_root) / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
    assert "2. Việc gấp gọi CEO ngay." in chu


def test_loi_chu_va_binh_luan_song_sot_qua_ban_chu(ops, tmp_path) -> None:
    ma = _binh_luan(ops, "Chủ dặn gọi khách Trần Minh Đức trước 10 giờ")
    loi_chu.ghi(ops.store, trich="miễn ship gối", chu_noi="miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")
    cay = gb.export_github_tree_files(ops.store, ops)
    assert "Trần Minh Đức" not in cay["company-ledger/operations_state.jsonl"].decode()
    moi = _mo(tmp_path / "moi")
    try:
        loi_chu.ensure_schema(moi.conn)
        gb._replay_jsonl_into_store(moi.store, cay)
        assert [r["noi_dung"] for r in loi_chu.dang_hieu_luc(moi.conn)] == ["Gối cỏ miễn phí giao."]
        assert "[đã che tên]" in moi.conn.execute("SELECT noi_dung FROM phieu_binh_luan WHERE ma_phieu = ?", (ma,)).fetchone()[0]
        assert any("miễn phí giao" in r["content"] for r in moi.store.recall(query="phí giao gối", verified_only=True)["results"])
    finally:
        moi.store.close()


@pytest.mark.parametrize("con_goi", [True, False], ids=["goi-day-du", "chi-ban-chu"])
def test_khoi_phuc_sang_thu_muc_khac_du_tri_nho_va_binh_luan(tmp_path, monkeypatch, con_goi) -> None:
    from ai_office.workspace_manager import init_company_workspace
    from test_21_github_backup_and_ai_learning import _MockGitHubState, _start_mock_github_server

    tok, repo = "github_pat_11ABCDEFG0123456789abcdef_XYZ0123456789abcdefghij", "khach/kho-cty"
    trang_thai = _MockGitHubState()
    may_chu = _start_mock_github_server(trang_thai)
    goc_api = f"http://127.0.0.1:{may_chu.server_port}"
    dai = "1. Không nhắn trùng. " + "Đọc lại hội thoại trước khi gửi. " * 30 + "2. Việc gấp gọi CEO ngay."
    try:
        monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "may-cu"))
        cu = tmp_path / "cu" / "cty-demo"
        init_company_workspace(
            slug="cty-demo", display_name="Cty Demo", workspace_path=cu, industry_template="ban-hang-online",
            engine_root=Path(__file__).resolve().parents[1],
        )
        may = OfficeOperationsEngine(OfficeMemoryStore(db_path=cu / ".memory" / "office_brain.db", office_root=cu, enable_neural=False))
        _tep(cu, ".claude/agent-memory/san-xuat/MEMORY.md", "Chờ timeline nạp xong rồi mới xuất.")
        ma = _binh_luan(may, dai)
        loi = loi_chu.ghi(may.store, trich="miễn ship gối", chu_noi="miễn ship gối", chu_de="phí giao gối", noi_dung="Gối cỏ miễn phí giao.")
        gb.save_github_backup_config("cty-demo", github_repo=repo, github_token=tok)
        assert gb.sync_company_to_github(may.store, may, api_base=goc_api, uploads_base=goc_api)["ok"]
        may.store.close()
        if not con_goi:
            trang_thai.assets.clear()

        monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "may-moi"))
        moi = tmp_path / "moi" / "cty-demo"
        kq = gb.restore_company_from_github(moi, github_repo=repo, github_token=tok, api_base=goc_api)
        assert kq["ok"] and kq["used_release_zip"] is con_goi
        assert "timeline" in (moi / ".claude/agent-memory/san-xuat/MEMORY.md").read_text(encoding="utf-8")
        assert "miễn phí giao" in (moi / loi["tep"]).read_text(encoding="utf-8")
        assert "2. Việc gấp gọi CEO ngay." in (moi / "tasks" / f"{ma}.md").read_text(encoding="utf-8")
        kho = OfficeMemoryStore(db_path=moi / ".memory" / "office_brain.db", office_root=moi, enable_neural=False)
        try:
            assert [r["noi_dung"] for r in loi_chu.dang_hieu_luc(kho.conn)] == ["Gối cỏ miễn phí giao."]
            assert dai in [r[0] for r in kho.conn.execute("SELECT noi_dung FROM phieu_binh_luan WHERE ma_phieu = ?", (ma,))]
            assert any("miễn phí giao" in r["content"] for r in kho.recall(query="phí giao gối", verified_only=True)["results"])
        finally:
            kho.close()
    finally:
        may_chu.shutdown()


def test_loi_duyet_khong_dung_lai_tu_tep_chu() -> None:
    assert not {"owner_approvals", "lenh_chu", "lenh_chu_viec"} & gb._RESTORABLE_LEDGER_TABLES


def _goi(ma: int, ngay: str, gio: str = "030000") -> dict:
    return {"id": ma, "name": f"vps-migrate-cty-{ngay}-{gio}-ab12.zip"}


def test_giu_bay_ngay_gan_nhat() -> None:
    cu = [_goi(i, f"202612{i:02d}") for i in range(10, 20)] + [_goi(30, "20261219", "150000")]
    thua = {a["id"] for a in gb.goi_thua(cu, "20261220")}
    assert thua == {10, 11, 12, 13, 19}  # gói 03:00 ngày 19 nhường gói 15:00 cùng ngày; còn 14 đến 18 và 30 là sáu ngày
    assert {a["id"] for a in gb.goi_thua([_goi(1, "20261220"), _goi(2, "20261219")], "20261220")} == {1}
    assert gb.goi_thua([{"id": 5, "name": "vps-migrate-la.zip"}], "20261220") == [{"id": 5, "name": "vps-migrate-la.zip"}]


def test_tep_qua_lon_thi_bao(ops) -> None:
    goc = Path(ops.office_root)
    _tep(goc, "thanh-pham/x/so.md", "a" * (gb._MAX_TREE_TEXT_FILE_BYTES + 1))
    _tep(goc, "wiki/offer/wiki-san-pham.md", "a" * (gb._MAX_TREE_TEXT_FILE_BYTES + 1))
    cay = gb.export_github_tree_files(ops.store, ops)
    assert json.loads(cay["manifest.json"])["tep_qua_lon_khong_luu"] == ["thanh-pham/x/so.md"]


@pytest.mark.parametrize("chu,mong", [
    ("Khách Đinh Hương đã nhận tin", "Khách [đã che tên] đã nhận tin"),
    ("gọi chị Nguyễn Thị Lan trước", "gọi chị [đã che tên] trước"),
    ("khách Giác Hơi hỏi giá", "khách Giác Hơi hỏi giá"),
    ("Khách hỏi giá, anh/chị xem giúp", "Khách hỏi giá, anh/chị xem giúp"),
    ("anh duyệt giúp em", "anh duyệt giúp em"),
])
def test_che_ten_khach(chu, mong) -> None:
    assert che_ten_nguoi(chu, frozenset({"bộ giác hơi hút chân không"})) == mong


def test_so_tay_va_quyet_dinh_giu_nguyen_chu(ops) -> None:
    goc = Path(ops.office_root)
    for rel in ("wiki/ho-so-doanh-nghiep.md", "quyet-dinh/a.md", "nhat-ky/a.md"):
        _tep(goc, rel, "Người duyệt: anh Phạm Văn Bình\n")
    cay = {k: v.decode() for k, v in gb._collect_safe_tree_workspace_files(goc).items()}
    assert "Phạm Văn Bình" in cay["wiki/ho-so-doanh-nghiep.md"] and "Phạm Văn Bình" in cay["quyet-dinh/a.md"]
