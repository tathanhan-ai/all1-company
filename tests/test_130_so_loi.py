"""Lỗi lặp thành luật chung (`ai_office.so_loi`, docs/36: D4, E7): từ hai phiếu, xét cả ba điểm sửa, không dính mã hay tên."""
from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from test_120_lenh_chu import CEO, CONTENT, _nha, ops  # noqa: F401

from ai_office import mcp_server, so_loi
from ai_office.skill_evolution import apply_skill_proposal_verdict, list_skill_proposals
from ai_office.workspace_manager import CHI_CEO_MATCHER, CHI_CEO_MCP_TOOLS

KY_NANG = "bai-dang-mang-xa-hoi"
LUAT = "Mỗi con số trong bài có tên trang sổ tay đi kèm, mở ra đúng số đó"


def _phieu_truot(ops, ma: str, *sua: str) -> None:
    ops.create_delegated_task(
        task_code=ma, goal_title="Mục tiêu", title="Viết bài", assignee_slug="content", delegated_by="ceo", ticket_type="le",
        skill_name=KY_NANG,
    )
    ops.submit_task_draft_and_self_check(task_code=ma, draft_text="Buổi sáng pha ấm trà nóng bên hiên nhà.")
    ops.submit_peer_review(
        task_code=ma, yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=1, trong_quyen_han=2, three_fixes=list(sua)
    )


def _goi(ops, viec: str, phien: str = CEO, **kw: Any) -> dict[str, Any]:
    return so_loi.chay_cong_cu(ops, {"ma_phien": phien, "viec": viec, **kw})


@pytest.mark.parametrize(("chu", "mat"), [
    ("Link https://example.com/a?b=1 ở phiếu 261224-05f sai", ("https", "261224")),
    ("Khách chị Nguyễn Thị Lan 0912345678 bị nhắn hai lần", ("Lan", "0912345678")),
    ("Hội thoại 7f3a9c1e-1111-2222-3333-444455556666 chưa trả lời", ("7f3a9c1e",)),
    ("Xem thanh-pham/261224-05/bai.md dòng 3, trái DEC-261224-05E", ("261224", "bai.md", "DEC")),
])
def test_bo_ma_ten_duong_dan(chu: str, mat: tuple[str, ...]) -> None:
    s = so_loi.lam_sach(chu)
    assert s and not any(m in s for m in mat), s


def test_giu_nguyen_chu_noi_sai_gi() -> None:
    cau = "Thiếu nguồn cho giá, sửa thành giá trong wiki/san-pham.md mục 1"
    assert so_loi.lam_sach(cau) == cau


def test_khong_ghi_cau_soan_san_may_chem(ops) -> None:
    _phieu_truot(ops, "261224-01", "Thiếu lời mời hành động")
    assert [r[0] for r in ops.conn.execute("SELECT noi_dung FROM so_loi")] == ["Thiếu lời mời hành động"]


def test_mot_phieu_truot_khong_de_ra_de_xuat(ops) -> None:
    _phieu_truot(ops, "261224-01", "Thiếu nguồn cho giá ở câu mở", "Câu kết dài", "Sai giọng thương hiệu")
    assert ops.conn.execute("SELECT COUNT(*) FROM so_loi").fetchone()[0] == 3  # đủ cả ba điểm sửa
    assert list_skill_proposals(ops.conn, status="pending") == [] == list_skill_proposals(ops.conn, status="staged")
    assert _goi(ops, "xem")["nhom"] == []


def test_lap_hai_phieu_thi_ceo_viet_luat_chu_duyet_moi_vao_ky_nang(ops) -> None:
    _phieu_truot(ops, "261224-01", "Câu mở chậm", "Giá ở câu hai không có nguồn")
    _phieu_truot(ops, "261224-02", "Không ghi nguồn của mức giảm")
    nhom = _goi(ops, "xem")["nhom"]
    assert [n["ky_nang"] for n in nhom] == [KY_NANG] and nhom[0]["so_phieu"] == 2
    so = [x["so"] for x in nhom[0]["loi"] if "nguồn" in x["loi"]]
    kq = _goi(ops, "ghi_luat", cac_so=so, luat=LUAT)
    assert kq["ok"] and kq["ma_de_xuat"].startswith("RED-SKILL-"), kq
    nho = ops.store.recall(query="số trong bài có tên trang sổ tay")
    assert LUAT in str(nho)
    tep = Path(ops.office_root) / ".claude" / "skills" / KY_NANG / "rieng-cong-ty.md"
    assert not tep.exists()  # chủ chưa duyệt
    dx = list_skill_proposals(ops.conn, status="pending")[0]
    assert "261224" not in dx["proposed_bullet"] and dx["trigger_source"] == so_loi.NGUON_DE_XUAT
    (Path(ops.office_root) / "wiki").mkdir(exist_ok=True)
    apply_skill_proposal_verdict(ops.conn, Path(ops.office_root), proposal_code=dx["proposal_code"], action="approve")
    assert LUAT in tep.read_text(encoding="utf-8")
    dong = next(d for d in (Path(ops.office_root) / "wiki" / "so-bai-hoc.md").read_text(encoding="utf-8").splitlines() if LUAT in d)
    from ai_office.wiki_sync import dong_cho_duyet

    assert dong_cho_duyet(ops.store, "# Sổ bài học\n", f"# Sổ bài học\n\n{dong}\n") == []  # vừa duyệt xong, không trình lần nữa
    assert ops.conn.execute(
        "SELECT COUNT(*) FROM memories WHERE subject_key LIKE 'bai-hoc/%' AND status = 'active'").fetchone()[0] == 0


def test_da_doc_ma_khong_co_gi_moi_thi_khong_doc_lai(ops) -> None:
    _phieu_truot(ops, "261224-01", "Câu mở quá chậm")
    _phieu_truot(ops, "261224-02", "Thiếu lời mời hành động")
    assert _goi(ops, "xem")["nhom"] and _goi(ops, "xem")["nhom"] == []
    _phieu_truot(ops, "261224-03", "Câu mở lại chậm")
    assert len(_goi(ops, "xem")["nhom"][0]["loi"]) == 3


def test_cong_ty_dang_chay_co_bai_hoc_tu_lich_su(ops) -> None:
    _phieu_truot(ops, "261224-01", "Giá ở câu hai không có nguồn")
    _phieu_truot(ops, "261224-02", "Không ghi nguồn của mức giảm", "Câu kết dài")
    ops.conn.execute("DROP TABLE so_loi")  # kho của bản trước chưa có sổ lỗi, chỉ có lịch sử phiếu
    ops.conn.commit()
    loi = [x["loi"] for x in _goi(ops, "xem")["nhom"][0]["loi"]]
    assert sorted(loi) == sorted(["Giá ở câu hai không có nguồn", "Không ghi nguồn của mức giảm", "Câu kết dài"])
    assert _goi(ops, "xem")["nhom"] == []  # nạp lại không đẻ dòng trùng


def test_ky_nang_nhieu_loi_thi_doc_het_dan(ops) -> None:
    for i in range(1, 7):
        _phieu_truot(ops, f"261224-0{i}", *(f"Lỗi số {i}{c} trong đoạn văn" for c in "abc"))
    lan = [_goi(ops, "xem")["nhom"] for _ in range(3)]
    assert len(lan[0][0]["loi"]) == 12 and len({x["so"] for n in lan[:2] for x in n[0]["loi"]}) == 18 and lan[2] == []


@pytest.mark.parametrize(("luat", "vi_sao"), [
    ("Giá ở câu hai không có nguồn", "bản chép"),
    ("Kiểm nguồn như đã sửa ở phiếu 261224-01 trước khi nộp", "mã"),
    ("Luôn ghi giá 250.000đ vào câu mở của bài", "wiki/"),
    ("Kiểm nguồn", "ký tự"),
])
def test_luat_viet_chua_dat_thi_noi_ro(ops, luat: str, vi_sao: str) -> None:
    _phieu_truot(ops, "261224-01", "Giá ở câu hai không có nguồn")
    _phieu_truot(ops, "261224-02", "Không ghi nguồn của mức giảm")
    kq = _goi(ops, "ghi_luat", cac_so=[1, 2], luat=luat)
    assert not kq["ok"] and vi_sao in kq["loi"], kq


def test_hai_loi_cua_mot_phieu_chua_phai_lap(ops) -> None:
    _phieu_truot(ops, "261224-01", "Giá ở câu hai không có nguồn", "Mức giảm không có nguồn")
    assert "một phiếu" in _goi(ops, "ghi_luat", cac_so=[1, 2], luat=LUAT)["loi"]


def test_mot_dong_hai_loi_dung_cho_hai_luat_va_khong_do_qua_nhieu_cho_chu(ops) -> None:
    _phieu_truot(ops, "261224-01", "Giá không có nguồn, câu kết lại quá dài")
    _phieu_truot(ops, "261224-02", "Mức giảm không có nguồn, câu kết dài dòng")
    luat = [LUAT, "Câu kết của bài chỉ nói một ý và đọc trong một hơi", "Câu mở nói ngay điều người đọc được lợi gì", "Mỗi đoạn trong bài chỉ có một ý"]
    kq = [_goi(ops, "ghi_luat", cac_so=[1, 2], luat=x) for x in luat]
    assert [k["ok"] for k in kq] == [True, True, True, False] and "chờ chủ duyệt" in kq[3]["loi"]
    assert _goi(ops, "xem")["nhom"] == []


def test_noi_truoc_dong_cu_bi_thay(ops) -> None:
    tep = Path(ops.office_root) / ".claude" / "skills" / KY_NANG / "rieng-cong-ty.md"
    tep.parent.mkdir(parents=True)
    from ai_office.skill_evolution import render_overlay_markdown

    tep.write_text(render_overlay_markdown(KY_NANG, workflow_notes=[], extra_checks=["Dòng một cũ", "Dòng hai", "Dòng ba"], golden_examples=[]), encoding="utf-8")
    _phieu_truot(ops, "261224-01", "Giá ở câu hai không có nguồn")
    _phieu_truot(ops, "261224-02", "Không ghi nguồn của mức giảm")
    assert "Dòng một cũ" in _goi(ops, "ghi_luat", cac_so=[1, 2], luat=LUAT)["cau"]


def test_chi_ceo(ops) -> None:
    assert not _goi(ops, "xem", phien=CONTENT)["ok"]
    assert so_loi.CONG_CU in CHI_CEO_MCP_TOOLS and so_loi.CONG_CU in CHI_CEO_MATCHER
    assert so_loi.CONG_CU in {t["name"] for t in mcp_server.MCP_TOOLS_V3}
    kq = mcp_server.dispatch_tool(ops.store, so_loi.CONG_CU, {"ma_phien": CONTENT, "viec": "xem"})
    assert kq["ok"] is False


def test_su_co_toi_khach_cung_vao_so(ops) -> None:
    ops.trigger_trust_incident("content", incident_summary="Bài đăng ghi sai giờ mở cửa", skill_name=KY_NANG)
    assert ops.conn.execute("SELECT nguon, noi_dung FROM so_loi").fetchone()[:] == ("su_co", "Bài đăng ghi sai giờ mở cửa")
