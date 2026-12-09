"""Tám công cụ phiếu cho AI (thư viện, chưa lộ ra MCP); hoạt động tự chấm, chấm chéo, duyệt."""
from __future__ import annotations

import inspect
import json
import sqlite3
import unicodedata
from pathlib import Path

import pytest

from ai_office import cong_cu_phieu as ccp
from ai_office import luot_chay as lc
from ai_office.desktop_bridge import touch_heartbeat
from ai_office.du_an_muc_tieu import tao_du_an, tao_muc_tieu
from ai_office.hang_viec import dat_tam_dung
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import liet_ke_binh_luan, liet_ke_hoat_dong, tao_phieu_cua_chu

DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_SO = (
    "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-09 | ĐANG DÙNG |",
    "| Leader | Phòng Chiến lược và Nội dung | leader | local_l | S3 | sonnet | 2026-12-09 | ĐANG DÙNG |",
    "| Social | Phòng Kinh doanh | social | local_s | S4 | sonnet | 2026-12-09 | ĐANG DÙNG |",
)
NHAP = "3 giây đầu gọi đúng nỗi đau quên việc của chủ shop và hướng dẫn 3 bước xử lý ngay."
VAN_MAU = "Trong bối cảnh hiện nay, siêu phẩm số 1 Việt Nam cam kết 100% tăng 300% doanh thu!"
TU_CHAM_9 = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=1)
DAT = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=2)
TRUOT = dict(yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=1, trong_quyen_han=1)
KHOA_PHAN_TU = {"ma", "tieu_de", "trang_thai", "nhan_trang_thai", "buoc_con", "bi_tra_ve", "uu_tien", "han", "tep"}


@pytest.fixture()
def ops(tmp_path: Path):
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    eng.enable_role("content")
    eng.enable_role("leader")
    eng.enable_role("social", department_name="Kinh doanh")
    p = tmp_path / "ops" / "so-phien.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n" + DAU_SO + "\n|---|---|---|---|---|---|---|---|\n"
        + "".join(d + "\n" for d in DONG_SO) + "\n## Đoạn chat đã lưu trữ\n",
        encoding="utf-8",
    )
    for sid in ("S2", "S3", "S4"):
        touch_heartbeat(store.db_path_str, session_id=sid, role="phien", state="cho_lenh")
    try:
        yield eng
    finally:
        store.close()


def _tao(ops, **kw) -> str:
    kw.setdefault("tieu_de", "Viết bài")
    kw.setdefault("nguoi_nhan", "content")
    return tao_phieu_cua_chu(ops, **kw)["task_code"]


def _dat(ops, ma: str, **cot) -> None:
    gan = ", ".join(f"{k} = ?" for k in cot)
    ops.conn.execute(f"UPDATE office_tasks SET {gan} WHERE task_code = ?", (*cot.values(), ma))
    ops.conn.commit()


def _phieu(ops, ma: str) -> sqlite3.Row:
    return ops.conn.execute("SELECT * FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()


def _loi(ops, ma: str, ly_do: str) -> list[str]:
    rows = ops.conn.execute(
        "SELECT vai FROM danh_thuc WHERE ma_phieu = ? AND ly_do = ? ORDER BY id", (ma, ly_do)
    ).fetchall()
    return [str(r[0]) for r in rows]


def _hoat_dong(ops, ma: str, loai: str) -> list[dict]:
    return [h for h in liet_ke_hoat_dong(ops.conn, ma) if h["loai"] == loai]


def _luot(ops, sid: str) -> list[dict]:
    cu = ops.conn.execute("SELECT * FROM luot_chay WHERE session_id = ? ORDER BY id", (sid,))
    cot = [d[0] for d in cu.description]
    return [dict(zip(cot, tuple(r))) for r in cu.fetchall()]


def _nop(ops, ma: str, vai: str = "content", **kw) -> dict:
    kw.setdefault("ket_qua", NHAP)
    kw.setdefault("tu_cham", TU_CHAM_9)
    return ccp.nop_ket_qua(ops, vai=vai, ma=ma, **kw)


# --- phieu_cua_toi ----------------------------------------------------------------------------------------


def test_phieu_cua_toi_thu_tu(ops):
    a = _tao(ops, tieu_de="Đang viết")
    _dat(ops, a, status="in_progress")
    c = _tao(ops, tieu_de="Việc thấp", uu_tien="low")
    b = _tao(ops, tieu_de="Việc cao", uu_tien="high")
    chua_xong = _tao(ops, tieu_de="Việc trước", nguoi_nhan="social")
    e = _tao(ops, tieu_de="Việc bị chặn", uu_tien="critical")
    _dat(ops, e, depends_on_code=chua_xong)
    d = _tao(ops, tieu_de="Bài của social", nguoi_nhan="social")
    _dat(ops, d, reviewer_slug="content", status="review")
    xong = _tao(ops, tieu_de="Việc đã xong")
    _dat(ops, xong, status="done")
    ket = _tao(ops, tieu_de="Việc kẹt")
    _dat(ops, ket, status="blocked", blocked_reason="THIEU_CONG_CU: video-co-ban")

    r = ccp.phieu_cua_toi(ops, vai="content")
    assert r["ok"] is True and r["vai"] == "content"
    assert [x["ma"] for x in r["dang_lam"]] == [a]
    assert [x["ma"] for x in r["cho_cham"]] == [d]
    assert [x["ma"] for x in r["can_lam"]] == [b, c]
    assert [x["ma"] for x in r["dang_ket"]] == [ket]
    tat_ca = [x["ma"] for k in ("dang_lam", "cho_cham", "can_lam", "dang_ket") for x in r[k]]
    assert e not in tat_ca and xong not in tat_ca
    assert "goi_y" not in r
    pt = r["can_lam"][0]
    assert set(pt) == KHOA_PHAN_TU
    assert pt["tep"] == f"tasks/{b}.md" and pt["uu_tien"] == "high"
    assert pt["trang_thai"] == "todo" and pt["nhan_trang_thai"] == "Cần làm"
    assert r["cho_cham"][0]["buoc_con"] == "Đang chấm chéo vòng 1"


def test_phieu_cua_toi_rong(ops):
    ket = _tao(ops, tieu_de="Việc kẹt")
    _dat(ops, ket, status="blocked", blocked_reason="Chờ chủ gửi ảnh")
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="chay_ngay")
    r = ccp.phieu_cua_toi(ops, vai="content", ma_phien="S2")
    assert r["ok"] is True
    assert r["dang_lam"] == [] and r["cho_cham"] == [] and r["can_lam"] == []
    assert [x["ma"] for x in r["dang_ket"]] == [ket]
    assert r["goi_y"] == "Không có việc. Trả lời đúng một câu \"Không có việc.\" rồi dừng."
    lc.ket_thuc_luot(ops.conn, session_id="S2", tom_tat="Không có việc.")
    assert _luot(ops, "S2")[-1]["ket_qua"] == "khong_co_viec"


# --- nhan_phieu -------------------------------------------------------------------------------------------


def test_nhan_phieu(ops):
    cua_social = _tao(ops, tieu_de="Đăng bài", nguoi_nhan="social")
    r = ccp.nhan_phieu(ops, vai="content", ma=cua_social)
    assert r["ok"] is False and "social" in r["loi"]

    truoc = _tao(ops, tieu_de="Việc trước", nguoi_nhan="social")
    sau = _tao(ops, tieu_de="Việc sau")
    _dat(ops, sau, depends_on_code=truoc)
    r = ccp.nhan_phieu(ops, vai="content", ma=sau)
    assert r["ok"] is False and "bị chặn" in r["loi"] and truoc in r["loi"]
    assert _phieu(ops, sau)["status"] == "not_started"

    ma = _tao(ops)
    dat_tam_dung(ops, "content", True)
    r = ccp.nhan_phieu(ops, vai="content", ma=ma)
    assert r["ok"] is False and "tạm dừng" in r["loi"]
    assert _phieu(ops, ma)["status"] == "not_started"
    dat_tam_dung(ops, "content", False)

    assert ccp.nhan_phieu(ops, vai="content", ma="khong-co")["ok"] is False

    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec")
    r = ccp.nhan_phieu(ops, vai="content", ma=ma, ma_phien="S2")
    assert r["ok"] is True and r["trang_thai"] == "in_progress"
    assert _phieu(ops, ma)["status"] == "in_progress"
    hd = _hoat_dong(ops, ma, "doi_trang_thai")
    assert hd[-1]["tac_gia"] == "content" and hd[-1]["den"] == "in_progress"
    assert lc.luot_dang_chay(ops.conn, "S2")["ma_phieu"] == ma

    # Đã nhận rồi: ok, không đổi gì. Bị trả về: giữ nhãn "Bị trả về".
    so_hd = len(liet_ke_hoat_dong(ops.conn, ma))
    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    assert len(liet_ke_hoat_dong(ops.conn, ma)) == so_hd
    _dat(ops, ma, status="needs_revision")
    r = ccp.nhan_phieu(ops, vai="content", ma=ma)
    assert r["ok"] is True and r["bi_tra_ve"] is True
    assert _phieu(ops, ma)["status"] == "needs_revision"

    _dat(ops, ma, status="review")
    r = ccp.nhan_phieu(ops, vai="content", ma=ma)
    assert r["ok"] is False and "Chờ xem lại" in r["loi"]


# --- binh_luan --------------------------------------------------------------------------------------------


def test_binh_luan_ai_duoc_viet(ops):
    cha = _tao(ops, tieu_de="Chiến dịch Tết", nguoi_nhan="leader")
    con = ccp.tao_viec_con(ops, vai="leader", tieu_de="Viết bài", nguoi_nhan="content", phieu_cha=cha)
    assert con["ok"] is True
    ma = con["ma"]
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec")
    r = ccp.binh_luan(ops, vai="content", ma=ma, noi_dung="Đã có dàn ý", ma_phien="S2")
    assert r["ok"] is True
    assert lc.luot_dang_chay(ops.conn, "S2")["ma_phieu"] == ma
    assert ccp.binh_luan(ops, vai="leader", ma=ma, noi_dung="Nhớ thêm giá")["ok"] is True
    assert ccp.binh_luan(ops, vai="ceo", ma=ma, noi_dung="Cần trước 20h")["ok"] is True
    # Người làm của phiếu cha cũng được bình luận phiếu con; vai không liên quan thì không.
    assert ccp.binh_luan(ops, vai="leader", ma=cha, noi_dung="Gộp xong báo chủ")["ok"] is True
    r = ccp.binh_luan(ops, vai="social", ma=ma, noi_dung="Xin chen ngang")
    assert r["ok"] is False and r["loi"]
    assert ccp.binh_luan(ops, vai="content", ma=ma, noi_dung="   ")["ok"] is False
    bl = liet_ke_binh_luan(ops.conn, ma)
    assert [(b["tac_gia"], b["tac_gia_loai"], b["nguon"]) for b in bl] == [
        ("content", "vai", "cong_cu"),
        ("leader", "vai", "cong_cu"),
        ("ceo", "vai", "cong_cu"),
    ]


# --- doi_trang_thai ---------------------------------------------------------------------------------------


def test_doi_trang_thai_ket_va_huy(ops):
    ma = _tao(ops)
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="blocked")
    assert r["ok"] is False
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="blocked", ly_do="  ")
    assert r["ok"] is False
    assert ccp.doi_trang_thai(ops, vai="social", ma=ma, trang_thai="blocked", ly_do="x")["ok"] is False

    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="blocked", ly_do="THIEU_CONG_CU: video-co-ban")
    assert r["ok"] is True and r["trang_thai"] == "blocked"
    row = _phieu(ops, ma)
    assert row["status"] == "blocked" and row["blocked_reason"] == "THIEU_CONG_CU: video-co-ban"
    assert any(b["tac_gia"] == "content" and b["tac_gia_loai"] == "vai" for b in liet_ke_binh_luan(ops.conn, ma))
    assert _hoat_dong(ops, ma, "doi_trang_thai")[-1]["tac_gia"] == "content"

    # Huỷ: chỉ người tạo phiếu.
    assert ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="cancelled")["ok"] is False
    cha = _tao(ops, tieu_de="Chiến dịch Tết", nguoi_nhan="leader")
    con = ccp.tao_viec_con(ops, vai="leader", tieu_de="Viết bài", nguoi_nhan="content", phieu_cha=cha)
    assert con["ok"] is True
    assert ccp.doi_trang_thai(ops, vai="content", ma=con["ma"], trang_thai="cancelled")["ok"] is False
    r = ccp.doi_trang_thai(ops, vai="leader", ma=con["ma"], trang_thai="cancelled")
    assert r["ok"] is True and _phieu(ops, con["ma"])["status"] == "cancelled"
    assert _hoat_dong(ops, con["ma"], "doi_trang_thai")[-1]["tac_gia"] == "leader"
    # Phiếu đã huỷ thì không báo Kẹt, không huỷ lại.
    r = ccp.doi_trang_thai(ops, vai="content", ma=con["ma"], trang_thai="blocked", ly_do="x")
    assert r["ok"] is False
    assert ccp.doi_trang_thai(ops, vai="leader", ma=con["ma"], trang_thai="cancelled")["ok"] is False

    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="done")
    assert r["ok"] is False and r["loi"] == "Chỉ đổi được sang Kẹt (kèm lý do) hoặc Huỷ"


# --- nop_ket_qua ------------------------------------------------------------------------------------------


def test_nop_ket_qua_tu_cham_duoi_8(ops):
    ma = _tao(ops)
    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    r = _nop(ops, ma, tu_cham=dict(yeu_cau=2, du_kien=2, thuong_hieu=1, dung_duoc_ngay=1, trong_quyen_han=1))
    assert r["ok"] is False
    assert r["loi"] == "Tự chấm dưới 8 hoặc có trục phủ quyết bằng 0: tự sửa rồi chấm lại (mục 6 của CLAUDE.md)."
    row = _phieu(ops, ma)
    assert row["status"] == "in_progress" and row["diem_tu_cham"] is None and not row["draft_output"]

    r = _nop(ops, ma, tu_cham=dict(yeu_cau=2, du_kien=0, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=2))
    assert r["ok"] is False
    r = _nop(ops, ma, tu_cham=dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=0))
    assert r["ok"] is False
    assert _nop(ops, ma, tu_cham=dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2))["ok"] is False
    assert _nop(ops, ma, tu_cham=dict(TU_CHAM_9, yeu_cau=3))["ok"] is False
    assert _nop(ops, ma, vai="social")["ok"] is False
    row = _phieu(ops, ma)
    assert row["status"] == "in_progress" and row["diem_tu_cham"] is None
    assert _hoat_dong(ops, ma, "tu_cham") == []


def test_nop_ket_qua_van_mau(ops):
    ma = _tao(ops)
    ccp.nhan_phieu(ops, vai="content", ma=ma)
    r = _nop(ops, ma, ket_qua=VAN_MAU)
    assert r["ok"] is False and r["issues"] and isinstance(r["qa_score"], int) and r["loi"]
    row = _phieu(ops, ma)
    assert row["status"] == "in_progress" and row["diem_tu_cham"] is None and row["tu_cham_json"] == ""
    assert _hoat_dong(ops, ma, "tu_cham") == []


def test_nop_ket_qua_dat(ops):
    ma = _tao(ops)
    ccp.nhan_phieu(ops, vai="content", ma=ma)
    nguoi_cham = str(_phieu(ops, ma)["reviewer_slug"])
    assert nguoi_cham == "leader"
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec")
    r = _nop(
        ops, ma, bang_chung="Số liệu lấy từ ops/FACT_LEDGER.md", gui_vai_ke_tiep="social: đăng lúc 20h", ma_phien="S2"
    )
    assert r["ok"] is True and r["trang_thai"] == "in_review"
    row = _phieu(ops, ma)
    assert row["status"] == "review" and row["diem_tu_cham"] == 9
    assert row["draft_output"] == NHAP
    tc = json.loads(row["tu_cham_json"])
    assert tc == dict(TU_CHAM_9, bang_chung="Số liệu lấy từ ops/FACT_LEDGER.md")
    assert row["gui_vai_ke_tiep"] == "social: đăng lúc 20h"
    hd = _hoat_dong(ops, ma, "tu_cham")
    assert len(hd) == 1 and hd[0]["tac_gia"] == "content"
    ct = json.loads(hd[0]["chi_tiet"])
    assert ct["tong"] == 9 and ct["truc"] == TU_CHAM_9
    assert _hoat_dong(ops, ma, "doi_trang_thai")[-1]["tac_gia"] == "content"
    assert _loi(ops, ma, "can_cham") == [nguoi_cham]
    assert lc.luot_dang_chay(ops.conn, "S2")["ma_phieu"] == ma
    # Đang chờ chấm thì không nộp lại được.
    assert _nop(ops, ma)["ok"] is False


# --- cham_cheo --------------------------------------------------------------------------------------------


def test_cham_cheo(ops):
    ma = _tao(ops)
    ccp.nhan_phieu(ops, vai="content", ma=ma)
    assert ccp.cham_cheo(ops, vai="leader", ma=ma, **DAT)["ok"] is False  # chưa nộp
    assert _nop(ops, ma)["ok"] is True

    r = ccp.cham_cheo(ops, vai="content", ma=ma, **DAT)
    assert r["ok"] is False
    assert ccp.cham_cheo(ops, vai="social", ma=ma, **DAT)["ok"] is False
    assert _phieu(ops, ma)["status"] == "review"

    lc.bat_dau_luot(ops.conn, vai="leader", session_id="S3", ly_do="giao_viec")
    r = ccp.cham_cheo(
        ops, vai="leader", ma=ma, **TRUOT, diem_sua=["Sửa câu mở", "Thêm nguồn", "Gọn lại"], ma_phien="S3"
    )
    assert r["ok"] is True and r["dat"] is False and r["tong"] == 5
    assert r["trang_thai"] == "in_progress" and r["bi_tra_ve"] is True
    assert _phieu(ops, ma)["status"] == "needs_revision"
    assert _loi(ops, ma, "bi_tra_ve") == ["content"]
    assert lc.luot_dang_chay(ops.conn, "S3")["ma_phieu"] == ma
    hd = _hoat_dong(ops, ma, "cham_cheo")
    assert len(hd) == 1 and hd[0]["tac_gia"] == "leader"
    ct = json.loads(hd[0]["chi_tiet"])
    assert ct == {"vong": 1, "tong": 5, "dat": False, "diem_sua": ["Sửa câu mở", "Thêm nguồn", "Gọn lại"]}
    assert _hoat_dong(ops, ma, "doi_trang_thai")[-1]["tac_gia"] == "leader"
    assert ccp.cham_cheo(ops, vai="leader", ma=ma, **DAT)["ok"] is False  # chưa nộp lại

    assert _nop(ops, ma)["ok"] is True
    r = ccp.cham_cheo(ops, vai="leader", ma=ma, **DAT)
    assert r["ok"] is True and r["dat"] is True and r["tong"] == 10
    assert r["trang_thai"] == "done" and r["buoc_con"] is None
    assert json.loads(_hoat_dong(ops, ma, "cham_cheo")[-1]["chi_tiet"])["vong"] == 2

    do = _tao(ops, tieu_de="Chạy quảng cáo", can_chu_duyet=True)
    ccp.nhan_phieu(ops, vai="content", ma=do)
    assert _nop(ops, do)["ok"] is True
    r = ccp.cham_cheo(ops, vai="leader", ma=do, **DAT)
    assert r["ok"] is True and r["trang_thai"] == "in_review" and r["buoc_con"] == "Chờ anh/chị duyệt"
    assert _phieu(ops, do)["status"] == "awaiting_ceo"


# --- tao_viec_con -----------------------------------------------------------------------------------------


def test_tao_viec_con_theo_so_do(ops):
    r = ccp.tao_viec_con(
        ops,
        vai="ceo",
        tieu_de="Viết bài Tết",
        nguoi_nhan="content",
        mo_ta="Bài 800 chữ",
        uu_tien="high",
        dau_vao=["ops/FACT_LEDGER.md", "wiki/tet.md"],
    )
    assert r["ok"] is True and set(r) == {"ok", "ma", "nguoi_nhan", "nguoi_cham", "trang_thai"}
    assert r["nguoi_nhan"] == "content" and r["trang_thai"] == "todo"
    row = _phieu(ops, r["ma"])
    assert row["status"] == "not_started" and row["ticket_type"] == "le" and row["delegated_by"] == "ceo"
    assert row["mo_ta"] == "Bài 800 chữ" and row["uu_tien"] == "high"
    assert row["dau_vao"] == "ops/FACT_LEDGER.md\nwiki/tet.md" and row["goal_title"] == "việc lẻ"
    assert _loi(ops, r["ma"], "giao_viec") == ["content"]
    assert _hoat_dong(ops, r["ma"], "tao")[0]["tac_gia"] == "ceo"

    du_an = tao_du_an(ops.conn, ten="Tết 2027")
    muc = tao_muc_tieu(ops.conn, ten="Doanh thu Tết")
    cha = _tao(ops, tieu_de="Chiến dịch Tết", nguoi_nhan="leader", du_an_id=du_an["id"], muc_tieu_id=muc["id"])
    lc.bat_dau_luot(ops.conn, vai="leader", session_id="S3", ly_do="giao_viec")
    r = ccp.tao_viec_con(
        ops, vai="leader", tieu_de="Kịch bản video", nguoi_nhan="content", phieu_cha=cha,
        loai_viec="kich-ban", duong_dung="flow", ma_phien="S3",
    )
    assert r["ok"] is True and r["ma"] == f"{cha}a" and r["nguoi_cham"] == "leader"
    row = _phieu(ops, r["ma"])
    assert row["ticket_type"] == "con" and row["parent_task_code"] == cha and row["status"] == "not_started"
    assert row["du_an_id"] == du_an["id"] and row["muc_tieu_id"] == muc["id"]
    assert row["goal_title"] == _phieu(ops, cha)["goal_title"]
    assert row["loai_viec"] == "kich-ban" and row["duong_dung"] == "flow" and row["uu_tien"] == "medium"
    assert _loi(ops, r["ma"], "giao_viec") == ["content"]
    assert lc.luot_dang_chay(ops.conn, "S3")["ma_phieu"] == r["ma"]

    r = ccp.tao_viec_con(ops, vai="leader", tieu_de="Đăng bài", nguoi_nhan="social", phieu_cha=cha)
    assert r["ok"] is False and "PHÒNG BAN" in r["loi"]
    assert _phieu(ops, f"{cha}b") is None
    assert ccp.tao_viec_con(ops, vai="leader", tieu_de="Không có cha", nguoi_nhan="content")["ok"] is False
    assert ccp.tao_viec_con(ops, vai="ceo", tieu_de="Ưu tiên lạ", nguoi_nhan="content", uu_tien="gap")["ok"] is False

    # Chuyên viên không tạo phiếu: báo đúng luật sơ đồ (trước cả câu về phieu_cha).
    r = ccp.tao_viec_con(ops, vai="content", tieu_de="Tự giao", nguoi_nhan="social")
    assert r == {"ok": False, "loi": "Chỉ CEO hoặc trưởng phòng được tạo phiếu"}
    r = ccp.tao_viec_con(ops, vai="content", tieu_de="Tự giao", nguoi_nhan="social", phieu_cha=cha)
    assert r == {"ok": False, "loi": "Chỉ CEO hoặc trưởng phòng được tạo phiếu"}


def test_create_delegated_task_initial_status(ops):
    cu = ops.create_delegated_task(title="Cách cũ", assignee_slug="content", delegated_by="ceo")
    assert cu["status"] == "in_progress"
    moi = ops.create_delegated_task(
        title="Chưa bắt đầu", assignee_slug="content", delegated_by="ceo", initial_status="not_started"
    )
    assert moi["status"] == "not_started" and _phieu(ops, moi["task_code"])["status"] == "not_started"
    with pytest.raises(ValueError):
        ops.create_delegated_task(title="Sai", assignee_slug="content", delegated_by="ceo", initial_status="done")


# --- dan_link_van_hanh ------------------------------------------------------------------------------------


def test_dan_link_van_hanh(ops):
    ma = _tao(ops)
    assert ccp.dan_link_van_hanh(ops, vai="content", ma=ma, link="https://facebook.com/p/1")["ok"] is False
    _dat(ops, ma, status="awaiting_ops", requires_ops_handoff=1)
    r = ccp.dan_link_van_hanh(ops, vai="social", ma=ma, link="https://facebook.com/p/1")
    assert r["ok"] is False and _phieu(ops, ma)["status"] == "awaiting_ops"
    assert ccp.dan_link_van_hanh(ops, vai="content", ma=ma, link="  ")["ok"] is False

    lc.bat_dau_luot(ops.conn, vai="content", session_id="S2", ly_do="giao_viec")
    r = ccp.dan_link_van_hanh(
        ops, vai="content", ma=ma, link="https://facebook.com/p/1", ghi_chu="Đã đăng lúc 20h", ma_phien="S2"
    )
    assert r["ok"] is True and r["trang_thai"] == "done"
    row = _phieu(ops, ma)
    assert row["status"] == "done" and row["ops_evidence_url"] == "https://facebook.com/p/1"
    assert _hoat_dong(ops, ma, "doi_trang_thai")[-1]["tac_gia"] == "content"
    assert lc.luot_dang_chay(ops.conn, "S2")["ma_phieu"] == ma

    ceo_ma = _tao(ops, tieu_de="Đăng video")
    _dat(ops, ceo_ma, status="awaiting_ops", requires_ops_handoff=1)
    assert ccp.dan_link_van_hanh(ops, vai="ceo", ma=ceo_ma, link="https://tiktok.com/v/2")["ok"] is True


# --- chay_cong_cu -----------------------------------------------------------------------------------------


def test_chay_cong_cu_tu_ma_phien(ops):
    ma = _tao(ops)
    r = ccp.chay_cong_cu(ops, "binh_luan", {"ma_phien": "khong-co", "ma": ma, "noi_dung": "x"})
    assert r == {"ok": False, "loi": ccp.CAU_CHUA_NHAN_VAI}
    assert ccp.chay_cong_cu(ops, "binh_luan", {"ma": ma, "noi_dung": "x"})["loi"] == ccp.CAU_CHUA_NHAN_VAI
    r = ccp.chay_cong_cu(ops, "xoa_het_phieu", {"ma_phien": "S2"})
    assert r["ok"] is False and r["loi"]

    goc = "Đã viết xong phần mở đầu, chờ ảnh của chủ"
    nfd = unicodedata.normalize("NFD", goc)
    assert nfd != goc
    # Khoá `vai` lạ trong args không đổi được vai: vai luôn lấy từ mã phiên.
    r = ccp.chay_cong_cu(ops, "binh_luan", {"ma_phien": "S2", "ma": ma, "noi_dung": nfd, "vai": "ceo"})
    assert r["ok"] is True
    bl = liet_ke_binh_luan(ops.conn, ma)[-1]
    assert bl["noi_dung"] == goc and bl["tac_gia"] == "content"

    r = ccp.chay_cong_cu(ops, "nhan_phieu", {"ma_phien": "S2"})
    assert r["ok"] is False and "ma" in r["loi"]
    r = ccp.chay_cong_cu(ops, "nhan_phieu", {"ma_phien": "S4", "ma": ma})
    assert r["ok"] is False and "content" in r["loi"]

    assert ccp.CONG_CU_PHIEU == (
        "phieu_cua_toi", "nhan_phieu", "binh_luan", "doi_trang_thai",
        "nop_ket_qua", "cham_cheo", "tao_viec_con", "dan_link_van_hanh",
    )
    assert [s["name"] for s in ccp.MCP_CONG_CU_PHIEU] == list(ccp.CONG_CU_PHIEU)
    for s in ccp.MCP_CONG_CU_PHIEU:
        sch = s["inputSchema"]
        assert sch["type"] == "object" and "ma_phien" in sch["required"]
        assert sch["properties"]["ma_phien"]["description"] == "Dòng 'Mã phiên này' do hook in ra"
        assert set(sch["required"]) <= set(sch["properties"])
        assert s["description"]
        # Khoá của lược đồ đúng như chữ ký hàm (trừ ops, vai); tham số không mặc định là bắt buộc.
        chu_ky = inspect.signature(getattr(ccp, s["name"])).parameters
        assert set(sch["properties"]) == set(chu_ky) - {"ops", "vai"}
        bat_buoc = {k for k, p in chu_ky.items() if p.default is inspect.Parameter.empty} - {"ops", "vai"}
        assert set(sch["required"]) == bat_buoc | {"ma_phien"}


# --- duyệt ------------------------------------------------------------------------------------------------


def test_duyet_ghi_hoat_dong(ops):
    ma = _tao(ops, can_chu_duyet=True)
    _dat(ops, ma, status="awaiting_ceo")
    r = ops.apply_ceo_approval_to_task(ma, verdict="SỬA", note="x")
    assert r["status"] == "needs_revision"
    hd = _hoat_dong(ops, ma, "duyet")
    assert len(hd) == 1 and hd[0]["tac_gia"] == "chu" and hd[0]["den"] == "needs_revision"
    assert json.loads(hd[0]["chi_tiet"]) == {"ket_luan": "yêu cầu sửa", "ghi_chu": "x"}

    _dat(ops, ma, status="awaiting_ceo")
    ops.apply_ceo_approval_to_task(ma, verdict="DUYỆT")
    hd = _hoat_dong(ops, ma, "duyet")
    assert len(hd) == 2 and hd[-1]["den"] == "done"
    assert json.loads(hd[-1]["chi_tiet"])["ket_luan"] == "duyệt"
