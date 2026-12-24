"""Đợt 2 của docs/36: lượt rà mỗi giờ, đồng hồ khiếu nại, kỹ năng chăm khách mới, thay biểu mẫu khi nâng cấp."""
from __future__ import annotations

import json
import re
import shutil
import subprocess
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from test_96_tin_khach_all1 import DONG_SALE, TRONG_GIO, _so_phien, ops  # noqa: F401

from ai_office import so_cho_chu, thong_bao, tin_khach, viec_cho_chu
from ai_office.bai_tuan import VN_TZ
from ai_office.desktop_bridge import touch_heartbeat
from ai_office.hang_viec import cau_danh_thuc
from ai_office.roster_catalog import get_canonical_role
from ai_office.workspace_manager import init_company_workspace
from ai_office.workspace_upgrade import _BIEU_MAU_TUNG_PHAT_HANH, _hash_file, apply_company_upgrade, plan_company_upgrade

REPO = Path(__file__).resolve().parents[1]
MAU = REPO / "templates"


def _doc(duong: str) -> str:
    return (MAU / duong).read_text(encoding="utf-8")


# ---------- lượt rà mỗi giờ


def test_moi_gio_mot_luot_ra(ops) -> None:
    root = Path(ops.office_root)
    _so_phien(root, DONG_SALE)
    touch_heartbeat(ops.store.db_path_str, session_id="S-SALE", role="phien", state="cho_lenh")

    def xep(phut: int) -> bool:
        kq = tin_khach.xep(ops, TRONG_GIO + timedelta(minutes=phut))
        assert kq["da_xep"], kq
        ops.conn.execute("UPDATE danh_thuc SET trang_thai = 'da_nhan'")
        ops.conn.commit()
        return kq["ra_soat"]

    assert [xep(p) for p in (0, 5, 30, 60, 65, 120)] == [True, False, False, True, False, True]
    assert not tin_khach.toi_luot_ra(root, datetime(2026, 12, 11, 2, 0, tzinfo=VN_TZ))  # ban đêm không rà


def test_loi_danh_thuc_ra_chi_dung_tep() -> None:
    loi = {"id": 1, "ly_do": "kiem_tin_khach", "ma_phieu": None}
    ra = cau_danh_thuc([{**loi, "noi_dung": tin_khach.LOI_RA}], session_id="S")
    assert "ra-moi-gio.md" in ra and "bốn danh sách" in ra and "dừng ngay" not in ra
    assert "dừng ngay" in cau_danh_thuc([{**loi, "noi_dung": ""}], session_id="S")
    s = _doc("modules/sale-cskh/skills/tra-loi-khach-all1/SKILL.md")
    assert tin_khach.DAU_RA in s and "ra-moi-gio.md" in s


# ---------- đồng hồ khiếu nại


def _hoi(ops, ma: str, header: str, cau: str, tao: datetime) -> None:
    ops.conn.execute(
        "INSERT INTO office_questions (question_id, session_id, role_slug, role_title, questions_json, status, created_at, nguoi_nhan) "
        "VALUES (?, 'S-SALE', 'sale-cskh', 'Sale', ?, 'cho_web', ?, 'chu')",
        (ma, json.dumps([{"header": header, "question": cau, "options": []}], ensure_ascii=False),
         tao.astimezone(timezone.utc).isoformat()))
    ops.conn.commit()


@pytest.fixture()
def tin(monkeypatch: pytest.MonkeyPatch) -> list[str]:
    ds: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_chu", lambda text, **kw: ds.append(text) or bool(kw.get("can_duyet")))
    return ds


def _nhac(ops, luc: datetime) -> int:
    return tin_khach.nhac_khieu_nai(Path(ops.office_root), ops.conn, luc)


def _lenh_ceo(ops) -> list[str]:
    return [r[0] for r in ops.conn.execute("SELECT content_text FROM channel_outbox WHERE content_text LIKE '%KHIẾU NẠI%'")]


def test_khieu_nai_qua_hai_gio_thi_nhac_chu_va_ceo(ops, tin) -> None:
    _hoi(ops, "q-1", "Khiếu nại", "Khách báo máy nóng, đòi trả hàng. Anh/chị quyết sao?", TRONG_GIO)
    _hoi(ops, "q-2", "Giảm giá", "Khách xin bớt 10%?", TRONG_GIO)
    assert _nhac(ops, TRONG_GIO + timedelta(minutes=119)) == 0 and tin == []
    assert _nhac(ops, TRONG_GIO + timedelta(minutes=121)) == 1
    assert len(tin) == 1 and "máy nóng" in tin[0] and "2 giờ" in tin[0] and "xin bớt" not in tin[0]
    assert len(_lenh_ceo(ops)) == 1 and "viec_cho_chu" in _lenh_ceo(ops)[0]
    assert _nhac(ops, TRONG_GIO + timedelta(minutes=122)) == 0  # mỗi phút chạy một lần, không nhắn dồn
    assert [_nhac(ops, TRONG_GIO + timedelta(minutes=m)) for m in (242, 363, 484, 610)] == [1, 1, 0, 0]  # tối đa 3 lần


def test_chu_tra_loi_roi_thi_thoi(ops, tin) -> None:
    _hoi(ops, "q-1", "Khiếu nại", "Khách đòi hoàn tiền", TRONG_GIO)
    ops.conn.execute("UPDATE office_questions SET status = 'answered'")
    ops.conn.commit()
    assert _nhac(ops, TRONG_GIO + timedelta(hours=5)) == 0


def test_ban_dem_doi_toi_sang(ops, tin) -> None:
    _hoi(ops, "q-1", "Khiếu nại", "Khách đòi hoàn tiền", datetime(2026, 12, 10, 22, 0, tzinfo=VN_TZ))
    assert _nhac(ops, datetime(2026, 12, 11, 2, 0, tzinfo=VN_TZ)) == 0
    assert _nhac(ops, datetime(2026, 12, 11, 7, 1, tzinfo=VN_TZ)) == 1


def test_phieu_ket_khieu_nai_cung_tinh_gio_tu_luc_ket(ops, tin) -> None:
    ops.create_delegated_task(task_code="261210-01", goal_title="CSKH", title="Chuyển khiếu nại giao trễ", assignee_slug="sale-cskh",
                              delegated_by="ceo", ticket_type="le", skill_name="chuyen-khieu-nai")
    ops.conn.execute("UPDATE office_tasks SET status = 'blocked', blocked_reason = 'CHO_CHU: khiếu nại, mức cao', updated_at = ?",
                     (TRONG_GIO.astimezone(timezone.utc).isoformat(),))
    ops.conn.execute("DELETE FROM phieu_hoat_dong")
    ops.conn.commit()
    assert _nhac(ops, TRONG_GIO + timedelta(hours=1)) == 0
    assert _nhac(ops, TRONG_GIO + timedelta(hours=3)) == 1 and "giao trễ" in tin[0]


def test_cau_co_tu_ky_thuat_thi_gui_cau_chung(ops, monkeypatch) -> None:
    gui: list[str] = []

    def _gui(text, **kw):
        if thong_bao.loi_ky_thuat(text):
            raise ValueError("x")
        gui.append(text)
        return True

    monkeypatch.setattr(thong_bao, "gui_chu", _gui)
    _hoi(ops, "q-1", "Khiếu nại", "Khách của phiếu 261210-01 đòi hoàn tiền", TRONG_GIO)
    assert _nhac(ops, TRONG_GIO + timedelta(hours=3)) == 1 and len(gui) == 1 and "phiếu" not in gui[0]


def test_khieu_nai_dung_dau_danh_sach_cho_chu() -> None:
    cu = datetime.now(timezone.utc) - timedelta(hours=3, minutes=5)
    ds = viec_cho_chu._cau_hoi([
        {"question_id": "a", "role_title": "Sale", "created_at": cu.isoformat(), "questions": [{"header": "Giá", "question": "Báo giá nào?"}]},
        {"question_id": "b", "role_title": "Sale", "created_at": cu.isoformat(), "questions": [{"header": "Khiếu nại", "question": "Khách đòi trả hàng?"}]},
    ])
    assert "Khiếu nại (chờ 3 giờ)" in ds[1]["tieu_de"]
    ket = {"khoa": "can_chu:261210-02", "tieu_de": "Thiếu ảnh sản phẩm", "chi_tiet": ""}
    assert [m.ma for m in so_cho_chu.tu_web([*ds, ket], [])] == ["b", "261210-02", "a"]


# ---------- kỹ năng


def test_ky_nang_moi_du_muc_va_vai_sale_co() -> None:
    s = _doc("modules/sale-cskh/skills/soat-ai-kenh-chat/SKILL.md")
    for muc in ("## Khi nào dùng", "## Đầu vào bắt buộc", "## Các bước", "## Mẫu đầu ra", "## Danh sách kiểm", "## Ví dụ đạt",
                "## Ví dụ không đạt", "## Luật cứng", "## Sau khi làm xong"):
        assert muc in s, muc
    cau = re.findall(r"^\s+\| (\d+) \| ", s, re.MULTILINE)
    assert cau == [str(i) for i in range(1, 11)]
    assert "soat-ai-kenh-chat" in get_canonical_role("sale-cskh")["default_skills"]
    assert "  - soat-ai-kenh-chat\n" in _doc("agents/sale-cskh.md")
    assert "## soat-ai-kenh-chat" in _doc("modules/sale-cskh/DANH-MUC-SKILL.md")


def test_cac_dieu_hoc_duoc_nam_dung_cho() -> None:
    s = _doc("modules/sale-cskh/skills/tra-loi-khach-all1/SKILL.md")
    for chu in ("Xong nghĩa là đơn", "Đã gửi chưa phải là đã tới", "không theo nhãn", "ngừng dùng ngay", "`Khiếu nại`"):
        assert chu in s, chu
    ra = _doc("modules/sale-cskh/skills/tra-loi-khach-all1/ra-moi-gio.md")
    for chu in ("crm_pending_replies", 'state="WAITING"', 'state="OPEN"', 'state="AI"', "chưa có đơn", "viec_mo", "Chưa kiểm"):
        assert chu in ra, chu
    assert "đủ 10 dòng" in _doc("modules/sale-cskh/skills/cham-khach-im-lang/SKILL.md")
    dung = _doc("modules/sale-cskh/skills/cham-khach-im-lang/SKILL.md").split("## Khi nào dừng")[1].split("##")[0]
    assert len([d for d in dung.splitlines() if d.startswith("| ")]) == 11  # 10 dòng và dòng đầu bảng
    assert "CHO_CHU: khiếu nại" in _doc("modules/sale-cskh/skills/chuyen-khieu-nai/SKILL.md")
    assert "Chưa kiểm" in _doc("modules/sale-cskh/skills/bao-cao-hoi-thoai/SKILL.md")
    assert "Bản sao ngoài máy" in _doc("modules/san-pham-dao-tao/skills/bang-gia-va-chinh-sach/SKILL.md")


def test_phan_chung_khong_mang_rieng_nganh_do_suc_khoe() -> None:
    for tep in ("tra-loi-khach-all1/SKILL.md", "tra-loi-khach-all1/ra-moi-gio.md", "soat-ai-kenh-chat/SKILL.md"):
        s = _doc(f"modules/sale-cskh/skills/{tep}").lower()
        for chu in ("massage", "giác hơi", "đồ spa", "gậy", "chất liệu"):
            assert chu not in s, (tep, chu)
    nganh = _doc("modules/sale-cskh/skills/tra-loi-khach-all1/theo-nganh/ban-hang-online.md")
    assert "Đồ chăm sóc sức khoẻ" in nganh and "4,5%" in nganh and "Chưa biết vì sao" in nganh


def test_cong_ty_dang_chay_thay_ky_nang_moi(ops) -> None:
    from ai_office.office_ops import OfficeOperationsEngine

    def mo(ky_nang: list[str]) -> list[str]:
        ops.conn.execute("UPDATE office_roster SET default_skills_json = ? WHERE slug = 'sale-cskh'", (json.dumps(ky_nang),))
        ops.conn.commit()
        eng = OfficeOperationsEngine(ops.store, roster_preset="modular_v5")
        return json.loads(eng.conn.execute("SELECT default_skills_json FROM office_roster WHERE slug = 'sale-cskh'").fetchone()[0])

    chuan = list(get_canonical_role("sale-cskh")["default_skills"])
    cu = [k for k in chuan if k not in ("cham-khach-im-lang", "chung-cat-hoi-thoai", "soat-ai-kenh-chat")]
    assert mo(cu) == chuan
    assert mo(cu[1:]) == cu[1:]  # chủ đã bớt một kỹ năng gốc: danh sách của chủ, không đụng
    assert mo([*cu, "ky-nang-rieng"]) == [*cu, "ky-nang-rieng"]


# ---------- biểu mẫu khi nâng cấp


def test_moi_ban_bieu_mau_dang_phat_hanh_deu_co_trong_so() -> None:
    """Sửa một biểu mẫu thì bản cũ phải còn trong sổ: công ty dựng trước 5.3.85 không có bản gốc để so."""
    r = subprocess.run(["git", "ls-tree", "-r", "--name-only", "2f4ca17", "templates/forms"], cwd=REPO, capture_output=True, text=True)
    if r.returncode != 0:
        pytest.skip("không có lịch sử git")
    for p in (MAU / "forms").glob("*.md"):
        cu = subprocess.run(["git", "show", f"2f4ca17:templates/forms/{p.name}"], cwd=REPO, capture_output=True).stdout
        tam = p.with_name(p.name)
        if cu and cu.replace(b"\r\n", b"\n") == tam.read_bytes().replace(b"\r\n", b"\n"):
            assert _hash_file(p, is_agent=False)[:16] in _BIEU_MAU_TUNG_PHAT_HANH, p.name


@pytest.fixture()
def cong_ty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> tuple[Path, Path]:
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "nha"))
    may = tmp_path / "may"
    shutil.copytree(MAU, may / "templates")
    ws = init_company_workspace(slug="cty", display_name="Cty", workspace_path=tmp_path / "cty", industry_template="b2b-dich-vu", engine_root=may)
    return Path(ws["workspace_path"]), may


BAN_CU = subprocess.run(["git", "show", "4d65489:templates/forms/bao-cao-ngay.md"], cwd=REPO, capture_output=True).stdout


@pytest.mark.skipif(not BAN_CU, reason="không có lịch sử git")
def test_nang_cap_thay_bieu_mau_nguyen_goc_giu_ban_sua_tay(cong_ty) -> None:
    ws, may = cong_ty
    shutil.rmtree(ws / "luu-tru" / "khuon-goc" / "forms")  # công ty dựng từ bản cũ: không có bản gốc của biểu mẫu
    (ws / "forms" / "bao-cao-ngay.md").write_bytes(BAN_CU.replace(b"\n", b"\r\n"))
    tay = ws / "forms" / "quyet-dinh.md"
    tay.write_text(tay.read_text(encoding="utf-8") + "\nDòng công ty tự thêm\n", encoding="utf-8")
    loai = {i["rel_path"]: i["category"] for i in plan_company_upgrade(ws, may)["items"] if i["rel_path"].startswith("forms/")}
    assert loai["forms/bao-cao-ngay.md"] == "replaceable" and loai["forms/quyet-dinh.md"] == "unknown"
    kq = apply_company_upgrade(ws, may)
    assert "viec_cho_chu" in (ws / "forms" / "bao-cao-ngay.md").read_text(encoding="utf-8")
    assert "Dòng công ty tự thêm" in tay.read_text(encoding="utf-8") and "forms/quyet-dinh.md" in kq["skipped"]
    assert (Path(kq["backup_dir"]) / "forms" / "bao-cao-ngay.md").read_bytes() == BAN_CU.replace(b"\n", b"\r\n")
    assert (ws / "luu-tru" / "khuon-goc" / "forms" / "bao-cao-ngay.md").is_file()


def test_cong_ty_moi_khong_co_gi_phai_nang_cap(cong_ty) -> None:
    ws, may = cong_ty
    dem = plan_company_upgrade(ws, may)["counts"]
    assert dem["new"] == dem["replaceable"] == dem["custom_modified"] == dem["unknown"] == 0
