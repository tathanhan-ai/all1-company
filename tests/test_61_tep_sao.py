"""Kiểm thử tệp sao của phiếu: khuôn sinh từ bảng, mốc chuyển dữ liệu, mã băm phát hiện tệp bị sửa ngoài."""
from __future__ import annotations

import json
import sqlite3
import unicodedata
from pathlib import Path

import pytest
import yaml

from ai_office import thong_bao
from ai_office.memory_store import OfficeMemoryStore, now_iso
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import liet_ke_binh_luan, liet_ke_hoat_dong, them_binh_luan
from ai_office.phieu_kho import MOC_DA_CHUYEN, dat_moc, doc_moc, ghi_hoat_dong
from ai_office.phieu_tep import (
    CAU_TEP_SAO,
    DAU_MUC_TEP_SAO,
    KHOA_TEP_SAO,
    co_tep_cu,
    dong_bo_tep_phieu,
    la_tep_sao,
    sinh_tep_sao,
)
from ai_office.text_vn import nfc

MA = "261209-01"


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / "t.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    eng.enable_role("leader")
    store.conn.row_factory = sqlite3.Row
    return eng


def _them(ops, ma=MA, *, tieu_de="Viết bài Facebook", cha=None, **cot):
    ops.conn.execute(
        "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by, "
        "status, ticket_type, parent_task_code, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
        (ma, "", nfc(tieu_de), "content", "leader", "chu", "not_started", "con" if cha else "le", cha,
         "2026-12-09T03:00:00+00:00", "2026-12-09T04:30:00+00:00"),
    )
    for k, v in cot.items():
        ops.conn.execute(f"UPDATE office_tasks SET {k} = ? WHERE task_code = ?", (v, ma))
    ops.conn.commit()
    return ma


def _du_lieu(ops, ma):
    c = ops.conn
    row = c.execute("SELECT * FROM office_tasks WHERE task_code=?", (ma,)).fetchone()
    return dict(
        row=dict(row),
        ten_vai={"content": "Nội dung", "leader": "Trưởng phòng"},
        binh_luan=liet_ke_binh_luan(c, ma),
        hoat_dong=liet_ke_hoat_dong(c, ma),
        viec_con=[dict(r) for r in c.execute("SELECT * FROM office_tasks WHERE parent_task_code=?", (ma,))],
        cham_cheo=[dict(r) for r in c.execute("SELECT * FROM peer_reviews WHERE task_code=?", (ma,))],
    )


def _tach(van_ban):
    fm = van_ban.split("---\n")[1]
    return yaml.safe_load(fm), van_ban


def test_sinh_tep_sao_du_muc(ops):
    ma = _them(
        ops,
        tu_cham_json=json.dumps(
            {"yeu_cau": 2, "du_kien": 2, "thuong_hieu": 2, "dung_duoc_ngay": 2, "trong_quyen_han": 1,
             "bang_chung": "đã đối chiếu"},
            ensure_ascii=False,
        ),
    )
    _them(ops, ma + "a", tieu_de="Con 1", cha=ma)
    them_binh_luan(ops, ma, noi_dung="Làm gấp giúp tôi", hieu_ung=False)
    ops.conn.execute(
        "INSERT INTO peer_reviews (task_code, author_slug, reviewer_slug, review_round, yeu_cau, du_kien, "
        "thuong_hieu, dung_duoc_ngay, trong_quyen_han, total_score, passed, three_fixes_json, created_at) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (ma, "content", "leader", 1, 2, 1, 1, 2, 1, 7, 0, json.dumps(["a", "b"]), now_iso()),
    )
    ops.conn.commit()
    van_ban = sinh_tep_sao(**_du_lieu(ops, ma), ten_du_an="Dự án thử")
    fm, _ = _tach(van_ban)
    assert tuple(fm) == KHOA_TEP_SAO
    assert fm["ban_sao"] == "có"
    assert fm["trang_thai"] == "MỚI" and fm["tao_luc"] == "2026-12-09 10:00"
    muc = [d[3:] for d in van_ban.split("\n") if d.startswith("## ")]
    assert tuple(muc) == DAU_MUC_TEP_SAO
    assert "chủ: Làm gấp giúp tôi" in van_ban
    assert "| 1 | leader | 7 |" in van_ban
    assert "| **Tổng** | 9 |" in van_ban
    assert f"> {CAU_TEP_SAO}" in van_ban
    assert "| 261209-01a | Nội dung | Cần làm |" in van_ban
    assert van_ban.endswith("\n") and "\r" not in van_ban
    assert la_tep_sao(van_ban)


def test_sinh_tep_sao_on_dinh(ops):
    ma = _them(ops)
    them_binh_luan(ops, ma, noi_dung="Một ý", hieu_ung=False)
    d = _du_lieu(ops, ma)
    a, b = sinh_tep_sao(**d), sinh_tep_sao(**d)
    assert a == b
    import datetime as dt

    assert str(dt.date.today().year + 1) not in a


def test_dong_bo_chi_sau_moc(ops, tmp_path):
    ma = _them(ops)
    tep = tmp_path / "tasks" / f"{ma}.md"
    ops.conn.execute("DELETE FROM phieu_moc")  # engine mới trên thư mục trống tự có mốc; xoá để giống công ty cũ
    ops.conn.commit()
    r = dong_bo_tep_phieu(ops)
    assert r["bo_qua"] is True and not tep.exists()
    dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    assert doc_moc(ops.conn, MOC_DA_CHUYEN)
    r = dong_bo_tep_phieu(ops)
    assert r["bo_qua"] is False and r["da_ghi"] == [ma]
    assert "ban_sao:" in tep.read_text(encoding="utf-8")
    assert ops.conn.execute("SELECT COUNT(*) FROM phieu_tep_bam WHERE ma_phieu=?", (ma,)).fetchone()[0] == 1


def test_tep_bi_sua_ngoai_duoc_khoi_phuc(ops, tmp_path, monkeypatch):
    ma = _them(ops)
    dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    dong_bo_tep_phieu(ops)
    tep = tmp_path / "tasks" / f"{ma}.md"
    tep.write_text("---\nma: x\ntrang_thai: XONG\n---\n", encoding="utf-8")
    goi: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda t, **k: goi.append(t) or True)
    r = dong_bo_tep_phieu(ops, chi_kiem=True)
    assert r["bi_sua"] == [ma]
    sinh = sinh_tep_sao(**_du_lieu(ops, ma))
    assert tep.read_text(encoding="utf-8") == sinh
    assert la_tep_sao(tep.read_text(encoding="utf-8"))
    assert ops.conn.execute("SELECT status FROM office_tasks WHERE task_code=?", (ma,)).fetchone()[0] == "not_started"
    assert any(h["loai"] == "tep_bi_sua" for h in liet_ke_hoat_dong(ops.conn, ma))
    assert len(goi) == 1 and ma in goi[0]
    r2 = dong_bo_tep_phieu(ops, chi_kiem=True)
    assert r2["bi_sua"] == [] and len(goi) == 1


def test_tep_bi_xoa_duoc_sinh_lai(ops, tmp_path, monkeypatch):
    ma = _them(ops)
    dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    dong_bo_tep_phieu(ops)
    tep = tmp_path / "tasks" / f"{ma}.md"
    tep.unlink()
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda t, **k: True)
    r = dong_bo_tep_phieu(ops, chi_kiem=True)
    assert tep.is_file() and ma in r["bi_sua"]


def test_tep_cu_chua_co_bam_ghi_de_im_lang(ops, tmp_path):
    ma = _them(ops)
    dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    tep = tmp_path / "tasks" / f"{ma}.md"
    tep.write_text(f'---\nma: "{ma}"\ntrang_thai: MỚI\n---\n\n# {ma} cũ\n', encoding="utf-8")
    assert co_tep_cu(tmp_path)
    r = dong_bo_tep_phieu(ops)
    assert r["bi_sua"] == [] and la_tep_sao(tep.read_text(encoding="utf-8"))
    assert not co_tep_cu(tmp_path)


def test_co_tep_cu(ops, tmp_path):
    ma = _them(ops)
    dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    dong_bo_tep_phieu(ops)
    (tmp_path / "tasks" / "README.md").write_text("# Phiếu\n", encoding="utf-8")
    assert co_tep_cu(tmp_path) is False
    (tmp_path / "tasks" / "261209-99.md").write_text("---\nma: x\n---\n", encoding="utf-8")
    assert co_tep_cu(tmp_path) is True


def test_tieu_de_ky_tu_la(ops):
    tieu_de = unicodedata.normalize("NFD", 'Giá "sốc" | 50%: chốt đơn')
    ma = _them(ops, tieu_de=tieu_de)
    fm, _ = _tach(sinh_tep_sao(**_du_lieu(ops, ma)))
    assert fm["ten"] == nfc(tieu_de)


def test_ghi_hoat_dong_dict_va_nfc(ops):
    ma = _them(ops)
    ghi_hoat_dong(ops.conn, ma, "tu_cham", tac_gia=unicodedata.normalize("NFD", "hệ thống"), chi_tiet={"tong": 9})
    h = [x for x in liet_ke_hoat_dong(ops.conn, ma) if x["loai"] == "tu_cham"][0]
    assert h["tac_gia"] == "hệ thống" and json.loads(h["chi_tiet"]) == {"tong": 9}
    assert "tự chấm 9/10" in sinh_tep_sao(**_du_lieu(ops, ma))


def test_nhat_ky_dung_dang_hoat_dong_cac_task_sau(ops):
    ma = _them(ops)
    c = ops.conn
    ghi_hoat_dong(c, ma, "luot_chay", tac_gia="content", den="thanh_cong", chi_tiet={"id": 5})
    ghi_hoat_dong(c, ma, "tu_cham", tac_gia="content", chi_tiet={"tong": 9, "truc": {"yeu_cau": 2}})
    ghi_hoat_dong(c, ma, "cham_cheo", tac_gia="leader",
                  chi_tiet={"vong": 1, "tong": 7, "dat": False, "diem_sua": ["a"]})
    ghi_hoat_dong(c, ma, "duyet", tac_gia="chu", den="done", chi_tiet={"ket_luan": "duyệt", "ghi_chu": "x"})
    ghi_hoat_dong(c, ma, "doi_trang_thai", tu="not_started", den="in_progress")
    ghi_hoat_dong(c, ma, "giao_lai", tu="content", den="social")
    c.commit()
    van_ban = sinh_tep_sao(**_du_lieu(ops, ma))
    for mong in (
        "content: lượt chạy: Thành công\n",
        "content: tự chấm 9/10\n",
        "leader: chấm chéo vòng 1: 7/10, trượt\n",
        "chu: chủ duyệt\n",
        "đổi trạng thái Cần làm → Đang làm\n",
        "giao lại content → social\n",
    ):
        assert mong in van_ban, mong
    assert '{"id"' not in van_ban
