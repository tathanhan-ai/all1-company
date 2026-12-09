"""Đợt sửa sau lượt kiểm cả nhánh (kế hoạch 2, phần mã).

Dòng tác giả không lọt sang tiến trình khác; phiếu chủ giao CEO đi tới Hộp thư; phiếu phòng không tự gộp; lời cũ
không trả cho hook; phiếu từ mục tiêu 6 dòng được đánh thức; lỗi ghi tệp sao sau commit không làm hỏng việc vừa ghi;
gia cố công cụ phiếu.
"""
from __future__ import annotations

import errno
import sqlite3
from contextlib import contextmanager
from pathlib import Path

import pytest

from ai_office import cong_cu_phieu as ccp
from ai_office import hang_viec as hv
from ai_office import luot_chay as lc
from ai_office import phieu_tep
from ai_office.desktop_bridge import touch_heartbeat
from ai_office.hang_viec import dat_tam_dung, nhan_danh_thuc
from ai_office.memory_store import OfficeMemoryStore, now_iso
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import liet_ke_binh_luan, liet_ke_hoat_dong, tao_phieu_cua_chu
from ai_office.phieu_kho import MOC_DA_CHUYEN, dat_moc, doc_moc
from ai_office.phieu_tep import duong_tep_phieu, ma_phieu_hop_le
from ai_office.task_files import list_task_files

DAU_SO = "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |"
DONG_SO = (
    "| Content | Phòng Chiến lược và Nội dung | content | local_c | S2 | sonnet | 2026-12-09 | ĐANG DÙNG |",
    "| Leader | Phòng Chiến lược và Nội dung | leader | local_l | S3 | sonnet | 2026-12-09 | ĐANG DÙNG |",
    "| Social | Phòng Kinh doanh | social | local_s | S4 | sonnet | 2026-12-09 | ĐANG DÙNG |",
)
NHAP = "3 giây đầu gọi đúng nỗi đau quên việc của chủ shop và hướng dẫn 3 bước xử lý ngay."
DAT = dict(yeu_cau=2, du_kien=2, thuong_hieu=2, dung_duoc_ngay=2, trong_quyen_han=2)
TRUOT = dict(yeu_cau=1, du_kien=1, thuong_hieu=1, dung_duoc_ngay=1, trong_quyen_han=1)
SECRET = "chu-secret-0123456789abcdef"
HDR = {"X-VanPhong-Chu": SECRET}
SAU_DONG = {
    "muc_tieu": "Ra 3 bài giới thiệu cà phê rang mộc",
    "han": "3 ngày",
    "ngan_sach_vnd": 0,
    "rang_buoc": "Đúng bộ nhận diện",
    "xong_khi": "Đạt >= 8/10 điểm chấm chéo",
    "can_toi_duyet": "Bài đăng cuối",
}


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


@pytest.fixture()
def web(tmp_path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_DISABLE_HTTP_PUSH", "1")
    from fastapi.testclient import TestClient

    from ai_office.webapp.server import create_app

    ws = tmp_path / "ws"
    ws.mkdir()
    app = create_app(
        office_root=ws, enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET
    )
    with TestClient(app) as tc:
        app.state.ops.enable_role("content")
        yield app, tc, ws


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


def _nop(ops, ma: str, vai: str = "content") -> dict:
    return ccp.nop_ket_qua(ops, vai=vai, ma=ma, ket_qua=NHAP, tu_cham=DAT)


# --- Mục 1: dòng tác giả không lọt sang tiến trình khác ---------------------------------------------------


def _dem_tac_gia_tam(db: str) -> int:
    c = sqlite3.connect(db)
    try:
        return int(c.execute("SELECT COUNT(*) FROM phieu_tac_gia_tam").fetchone()[0])
    finally:
        c.close()


@pytest.fixture()
def nhin_tu_ngoai(ops, monkeypatch) -> list[int]:
    """Mỗi lần `_sync_tasks_markdown` chạy (vài giây ở máy thật), một kết nối khác đọc `phieu_tac_gia_tam`."""
    thay: list[int] = []
    goc = ops._sync_tasks_markdown

    def boc(**kw):
        thay.append(_dem_tac_gia_tam(ops.store.db_path_str))
        return goc(**kw)

    monkeypatch.setattr(ops, "_sync_tasks_markdown", boc)
    return thay


def _khong_lot(thay: list[int]) -> None:
    assert thay, "công cụ phải đi qua _sync_tasks_markdown"
    assert set(thay) == {0}, thay
    thay.clear()


def test_bon_cong_cu_khong_de_lo_dong_tac_gia(ops, nhin_tu_ngoai):
    cha = _tao(ops, tieu_de="Chiến dịch Tết", nguoi_nhan="leader")
    _dat(ops, cha, ticket_type="phong")
    nhin_tu_ngoai.clear()

    con = ccp.tao_viec_con(ops, vai="leader", tieu_de="Viết bài", nguoi_nhan="content", phieu_cha=cha)
    assert con["ok"] is True
    _khong_lot(nhin_tu_ngoai)
    ma = con["ma"]
    assert _hoat_dong(ops, ma, "tao")[0]["tac_gia"] == "leader"

    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    _dat(ops, ma, requires_ceo_approval=0, requires_ops_handoff=1)
    nhin_tu_ngoai.clear()

    assert _nop(ops, ma)["ok"] is True
    _khong_lot(nhin_tu_ngoai)
    assert _hoat_dong(ops, ma, "doi_trang_thai")[-1]["tac_gia"] == "content"

    r = ccp.cham_cheo(ops, vai="leader", ma=ma, **DAT)
    assert r["ok"] is True and _phieu(ops, ma)["status"] == "awaiting_ops"
    _khong_lot(nhin_tu_ngoai)
    assert _hoat_dong(ops, ma, "doi_trang_thai")[-1]["tac_gia"] == "leader"

    r = ccp.dan_link_van_hanh(ops, vai="content", ma=ma, link="https://facebook.com/p/1")
    assert r["ok"] is True and _phieu(ops, ma)["status"] == "done"
    _khong_lot(nhin_tu_ngoai)
    hd = _hoat_dong(ops, ma, "doi_trang_thai")[-1]
    assert hd["den"] == "done" and hd["tac_gia"] == "content"
    assert _dem_tac_gia_tam(ops.store.db_path_str) == 0


def test_chu_dan_link_tren_web_luc_vai_dang_nop_van_danh_thuc(ops, tmp_path, monkeypatch):
    """Kịch bản Z/Y: chủ dán link phiếu Z trên web đúng lúc content đang nộp; phiếu Y chờ Z phải được đánh thức."""
    store_web = OfficeMemoryStore(
        db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False
    )
    try:
        tren_web = OfficeOperationsEngine(store_web, roster_preset="modular_v5")
        x = _tao(ops, tieu_de="Bài của content")
        z = _tao(ops, tieu_de="Đăng bài", nguoi_nhan="social")
        y = _tao(ops, tieu_de="Bài sau khi đăng")
        _dat(ops, y, depends_on_code=z)
        _dat(ops, z, status="awaiting_ops")
        assert ccp.nhan_phieu(ops, vai="content", ma=x)["ok"] is True

        goc = ops._sync_tasks_markdown
        da_chen: list[int] = []

        def boc(**kw):
            if not da_chen:
                da_chen.append(1)
                tren_web.complete_ops_handoff(z, evidence_url="https://facebook.com/p/9")
            return goc(**kw)

        monkeypatch.setattr(ops, "_sync_tasks_markdown", boc)
        assert _nop(ops, x)["ok"] is True
        assert da_chen
        assert _phieu(ops, y)["status"] == "in_progress"
        assert _loi(ops, y, "het_bi_chan") == ["content"]
        hd = _hoat_dong(ops, z, "doi_trang_thai")[-1]
        assert hd["den"] == "done" and hd["tac_gia"] != "content"
        assert _hoat_dong(ops, x, "doi_trang_thai")[-1]["tac_gia"] == "content"
    finally:
        store_web.close()


# --- Mục 3 (R16): phiếu chủ giao thẳng CEO ----------------------------------------------------------------


def test_phieu_chu_giao_ceo_dat_thi_vao_hop_thu(ops):
    ma = _tao(ops, tieu_de="Báo cáo tuần", nguoi_nhan="ceo")
    assert _phieu(ops, ma)["reviewer_slug"] == "ceo" and _phieu(ops, ma)["requires_ceo_approval"] == 0
    assert ccp.nhan_phieu(ops, vai="ceo", ma=ma)["ok"] is True
    assert _nop(ops, ma, vai="ceo")["ok"] is True
    r = ccp.cham_cheo(ops, vai="ceo", ma=ma, **DAT)
    assert r["ok"] is True and r["dat"] is True
    assert r["trang_thai"] == "in_review" and r["buoc_con"] == "Chờ anh/chị duyệt"
    row = _phieu(ops, ma)
    assert row["status"] == "awaiting_ceo" and row["requires_ceo_approval"] == 1
    assert ops.apply_ceo_approval_to_task(ma, verdict="approved")["status"] == "done"
    assert _phieu(ops, ma)["status"] == "done"


def test_phieu_chu_giao_ceo_truot_thi_tra_ve_ceo(ops):
    ma = _tao(ops, tieu_de="Báo cáo tuần", nguoi_nhan="ceo")
    ccp.nhan_phieu(ops, vai="ceo", ma=ma)
    assert _nop(ops, ma, vai="ceo")["ok"] is True
    r = ccp.cham_cheo(ops, vai="ceo", ma=ma, **TRUOT, diem_sua=["Thêm số liệu", "Gọn lại", "Sửa câu mở"])
    assert r["ok"] is True and r["dat"] is False and r["bi_tra_ve"] is True
    row = _phieu(ops, ma)
    assert row["status"] == "needs_revision" and row["assignee_slug"] == "ceo"
    # Nộp lại rồi đạt: vẫn chờ chủ duyệt, không bao giờ thẳng Xong.
    assert _nop(ops, ma, vai="ceo")["ok"] is True
    assert ccp.cham_cheo(ops, vai="ceo", ma=ma, **DAT)["ok"] is True
    assert _phieu(ops, ma)["status"] == "awaiting_ceo"

    # Vai khác vẫn không tự chấm phiếu của mình.
    khac = _tao(ops, tieu_de="Bài tự chấm")
    _dat(ops, khac, reviewer_slug="content", status="review")
    r = ccp.cham_cheo(ops, vai="content", ma=khac, **DAT)
    assert r["ok"] is False and _phieu(ops, khac)["status"] == "review"


# --- Mục 4 (R15): phiếu phòng không tự gộp; mục 4b: lời cũ không trả cho hook -------------------------------


def _viec_con(ops, cha: str, tieu_de: str) -> str:
    con = ccp.tao_viec_con(ops, vai="leader", tieu_de=tieu_de, nguoi_nhan="content", phieu_cha=cha)
    assert con["ok"] is True
    return con["ma"]


def _xong_viec_con(ops, ma: str) -> str:
    assert ccp.nhan_phieu(ops, vai="content", ma=ma)["ok"] is True
    _dat(ops, ma, requires_ceo_approval=0)
    assert _nop(ops, ma)["ok"] is True
    assert ccp.cham_cheo(ops, vai="leader", ma=ma, **DAT)["ok"] is True
    assert _phieu(ops, ma)["status"] == "done"
    return ma


def test_phieu_phong_cho_truong_phong_nop_ban_gop(ops):
    cha = _tao(ops, tieu_de="Chiến dịch Tết", nguoi_nhan="leader")
    _dat(ops, cha, ticket_type="phong")
    assert ccp.nhan_phieu(ops, vai="leader", ma=cha)["ok"] is True
    mot, hai = _viec_con(ops, cha, "Bài một"), _viec_con(ops, cha, "Bài hai")
    _xong_viec_con(ops, mot)
    assert _phieu(ops, cha)["status"] == "in_progress"
    assert _loi(ops, cha, "viec_con_xong") == []
    _xong_viec_con(ops, hai)
    row = _phieu(ops, cha)
    assert row["status"] == "in_progress" and not row["draft_output"]
    assert _loi(ops, cha, "viec_con_xong") == ["leader"]
    dong = ops.conn.execute(
        "SELECT trang_thai FROM danh_thuc WHERE ma_phieu = ? AND ly_do = 'viec_con_xong'", (cha,)
    ).fetchone()
    assert dong[0] != "bo"

    r = _nop(ops, cha, vai="leader")
    assert r["ok"] is True and r["trang_thai"] == "in_review"
    row = _phieu(ops, cha)
    assert row["status"] == "review" and row["reviewer_slug"] == "ceo"


def test_phieu_cha_cua_ceo_van_tu_gop(ops):
    cha = _tao(ops, tieu_de="Việc của CEO", nguoi_nhan="ceo")
    _dat(ops, cha, status="in_progress")
    con = _tao(ops, tieu_de="Phần của content", phieu_cha=cha)
    assert _phieu(ops, con)["ticket_type"] == "con"
    ccp.nhan_phieu(ops, vai="content", ma=con)
    _dat(ops, con, requires_ceo_approval=0)
    assert _nop(ops, con)["ok"] is True
    nguoi_cham = str(_phieu(ops, con)["reviewer_slug"])
    assert ccp.cham_cheo(ops, vai=nguoi_cham, ma=con, **DAT)["ok"] is True
    assert _phieu(ops, cha)["status"] == "done"


def test_nhan_danh_thuc_bo_loi_da_cu(ops):
    xong = _tao(ops, tieu_de="Việc đã xong")
    _dat(ops, xong, status="done")
    dang = _tao(ops, tieu_de="Việc đang làm")
    _dat(ops, dang, status="in_progress")
    ops.conn.execute("DELETE FROM danh_thuc")
    ids = []
    for ma, ly_do in (
        (xong, "can_cham"),
        (dang, "bi_tra_ve"),
        (xong, "binh_luan_chu"),
        (dang, "giao_viec"),
        (dang, "can_cham"),
    ):
        cur = ops.conn.execute(
            "INSERT INTO danh_thuc (vai, ma_phieu, ly_do, noi_dung, trang_thai, tao_luc) "
            "VALUES ('content', ?, ?, 'x', 'cho', ?)",
            (ma, ly_do, now_iso()),
        )
        ids.append(int(cur.lastrowid))
    ops.conn.commit()

    cac = nhan_danh_thuc(ops.store.db_path_str, vai="content", session_id="S2")
    assert [c["id"] for c in cac] == [ids[2], ids[3]]
    tt = dict(ops.conn.execute("SELECT id, trang_thai FROM danh_thuc").fetchall())
    assert [tt[i] for i in ids] == ["bo", "bo", "da_nhan", "da_nhan", "bo"]

    # Chỉ còn lời cũ: không trả gì, lời cũ thành `bo`.
    cur = ops.conn.execute(
        "INSERT INTO danh_thuc (vai, ma_phieu, ly_do, noi_dung, trang_thai, tao_luc) "
        "VALUES ('content', ?, 'can_cham', 'x', 'cho', ?)",
        (xong, now_iso()),
    )
    ops.conn.commit()
    assert nhan_danh_thuc(ops.store.db_path_str, vai="content", session_id="S2") is None
    assert ops.conn.execute("SELECT trang_thai FROM danh_thuc WHERE id = ?", (cur.lastrowid,)).fetchone()[0] == "bo"


# --- Mục 5: phiếu từ mục tiêu 6 dòng được đánh thức ---------------------------------------------------------


def test_sau_dong_danh_thuc_phieu_dang_lam(web):
    app, tc, _ = web
    r = tc.post("/api/v6/phieu", json={"tieu_de": "Mục tiêu", "nguoi_nhan": "ceo", "sau_dong": SAU_DONG}, headers=HDR)
    assert r.status_code == 200, r.text
    conn = app.state.ops.conn
    trang_thai = {}
    for ma in r.json()["ma_phieu"]:
        st = str(conn.execute("SELECT status FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()[0])
        n = int(
            conn.execute(
                "SELECT COUNT(*) FROM danh_thuc WHERE ma_phieu = ? AND ly_do = 'giao_viec'", (ma,)
            ).fetchone()[0]
        )
        assert n == (1 if st == "in_progress" else 0), (ma, st, n)
        trang_thai[ma] = st
    assert "in_progress" in trang_thai.values()
    assert "not_started" in trang_thai.values()


# --- Mục 6: lỗi ghi tệp sao sau commit ---------------------------------------------------------------------


def test_khoa_tep_sao_loi_khong_lam_hong_binh_luan(web, monkeypatch):
    app, tc, _ = web
    ops = app.state.ops
    if doc_moc(ops.conn, MOC_DA_CHUYEN) is None:
        dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    r = tc.post("/api/v6/phieu", json={"tieu_de": "Viết bài Tết", "nguoi_nhan": "content"}, headers=HDR)
    assert r.status_code == 200, r.text
    ma = r.json()["phieu"]["ma"]

    @contextmanager
    def khoa_hong(duong):
        raise OSError(errno.EACCES, "Permission denied", str(duong))
        yield  # pragma: no cover

    monkeypatch.setattr(phieu_tep, "_khoa_tep_sao", khoa_hong)
    r = tc.post(f"/api/v6/phieu/{ma}/binh-luan", json={"noi_dung": "Nhớ ghi rõ giá"}, headers=HDR)
    assert r.status_code == 200, r.text
    assert len([b for b in liet_ke_binh_luan(ops.conn, ma) if b["tac_gia_loai"] == "chu"]) == 1
    assert _loi(ops, ma, "binh_luan_chu") == ["content"]
    assert _hoat_dong(ops, ma, "tep_bi_sua") == []

    r = tc.patch(f"/api/v6/phieu/{ma}", json={"tieu_de": "Tên mới"}, headers=HDR)
    assert r.status_code == 200, r.text
    assert _phieu(ops, ma)["title"] == "Tên mới"


def test_ghi_tep_sao_loi_khong_de_dong_tep_bi_sua(ops, tmp_path, monkeypatch):
    dat_moc(ops.conn, MOC_DA_CHUYEN, now_iso())
    ma = _tao(ops)
    tep = duong_tep_phieu(tmp_path, ma)
    assert tep.is_file()
    tep.write_text("sửa tay ngoài máy chủ", encoding="utf-8")
    goc = Path.write_bytes

    def hong(self, data):
        if self.name == tep.name:
            raise PermissionError(errno.EACCES, "Permission denied", str(self))
        return goc(self, data)

    monkeypatch.setattr(Path, "write_bytes", hong)
    kq = phieu_tep.dong_bo_tep_phieu(ops, ma=ma)
    assert ma not in kq["da_ghi"] and ma not in kq["bi_sua"]
    assert not ops.conn.in_transaction
    assert _hoat_dong(ops, ma, "tep_bi_sua") == []
    c = sqlite3.connect(ops.store.db_path_str)
    try:
        assert c.execute("SELECT COUNT(*) FROM phieu_hoat_dong WHERE loai = 'tep_bi_sua'").fetchone()[0] == 0
    finally:
        c.close()


# --- Mục 9: gia cố công cụ ----------------------------------------------------------------------------------


def test_tao_viec_con_chuan_hoa_hanh_dong(ops):
    r = ccp.tao_viec_con(ops, vai="ceo", tieu_de="Chi quảng cáo", nguoi_nhan="content", hanh_dong="  Spend_Money ")
    assert r["ok"] is True
    row = _phieu(ops, r["ma"])
    assert row["action_type"] == "spend_money" and row["requires_ceo_approval"] == 1
    r = ccp.tao_viec_con(
        ops, vai="ceo", tieu_de="Thử ngân sách", nguoi_nhan="content", ngan_sach_vnd=1, hanh_dong="Standard_Work"
    )
    assert r["ok"] is True
    row = _phieu(ops, r["ma"])
    assert row["action_type"] == "standard_work" and row["requires_ceo_approval"] == 1


def test_tao_viec_con_chuyen_vien_bao_dung_luat(ops):
    r = ccp.tao_viec_con(ops, vai="content", tieu_de="Tự giao", nguoi_nhan="social")
    assert r == {"ok": False, "loi": "Chỉ CEO hoặc trưởng phòng được tạo phiếu"}


def test_nop_ket_qua_khi_bi_chan_hoac_tam_dung(ops):
    truoc = _tao(ops, tieu_de="Việc trước", nguoi_nhan="social")
    ma = _tao(ops, tieu_de="Việc sau")
    _dat(ops, ma, depends_on_code=truoc, status="in_progress")
    r = _nop(ops, ma)
    assert r["ok"] is False and r["loi"] == f"Phiếu đang bị chặn bởi {truoc}"
    assert _phieu(ops, ma)["status"] == "in_progress"

    _dat(ops, ma, depends_on_code=None)
    dat_tam_dung(ops, "content", True)
    r = _nop(ops, ma)
    assert r["ok"] is False and r["loi"] == "Nhân sự đang tạm dừng"
    assert _phieu(ops, ma)["status"] == "in_progress"
    dat_tam_dung(ops, "content", False)
    assert _nop(ops, ma)["ok"] is True


@pytest.mark.parametrize("cho", ["awaiting_ceo", "awaiting_ops"])
def test_khong_bao_ket_khi_dang_o_hop_thu(ops, cho):
    ma = _tao(ops)
    _dat(ops, ma, status=cho)
    r = ccp.doi_trang_thai(ops, vai="content", ma=ma, trang_thai="blocked", ly_do="Thiếu ảnh")
    assert r["ok"] is False and "Hộp thư" in r["loi"]
    assert _phieu(ops, ma)["status"] == cho


def test_dinh_tuyen_loi_mot_dong_khong_chan_dong_sau(ops, monkeypatch):
    ma = _tao(ops)
    ops.conn.execute("DELETE FROM danh_thuc")
    ids = []
    for _ in range(2):
        cur = ops.conn.execute(
            "INSERT INTO danh_thuc (vai, ma_phieu, ly_do, noi_dung, tao_luc) VALUES ('content', ?, 'giao_viec', '', ?)",
            (ma, now_iso()),
        )
        ids.append(int(cur.lastrowid))
    ops.conn.commit()
    goc = hv._dinh_tuyen_mot

    def boc(ops_, r, **kw):
        if int(r["id"]) == ids[0]:
            raise sqlite3.OperationalError("hỏng một dòng")
        return goc(ops_, r, **kw)

    monkeypatch.setattr(hv, "_dinh_tuyen_mot", boc)
    ket = hv.dinh_tuyen_danh_thuc(ops)
    assert [k["id"] for k in ket] == [ids[1]]
    tt = dict(ops.conn.execute("SELECT id, trang_thai FROM danh_thuc").fetchall())
    assert tt[ids[0]] == "moi" and tt[ids[1]] == "cho"


def test_loi_kieu_tham_so_thanh_loi_nghiep_vu(ops):
    cha = _tao(ops, tieu_de="Chiến dịch", nguoi_nhan="leader")
    r = ccp.tao_viec_con(ops, vai="leader", tieu_de="Bài", nguoi_nhan="content", phieu_cha=cha, dau_vao=5)
    assert r["ok"] is False and r["loi"]
    r = ccp.chay_cong_cu(
        ops,
        "tao_viec_con",
        {"ma_phien": "S3", "tieu_de": "Bài", "nguoi_nhan": "content", "phieu_cha": cha, "dau_vao": 5},
    )
    assert r["ok"] is False and r["loi"]


def test_don_luot_bat_dau_khong_mui_gio(ops):
    lc.bat_dau_luot(ops.conn, vai="content", session_id="S8", ly_do="chu_go", luc="2026-01-01T00:00:00")
    touch_heartbeat(ops.store.db_path_str, session_id="S8", role="phien", state="dang_lam")
    lc.bat_dau_luot(ops.conn, vai="social", session_id="S9", ly_do="chu_go", luc="2026-01-01T00:00:00")
    assert lc.don_luot_bi_ngat(ops.conn) == 1
    kq = dict(ops.conn.execute("SELECT session_id, ket_qua FROM luot_chay").fetchall())
    assert kq == {"S8": "dang_chay", "S9": "bi_ngat"}


def test_ma_phieu_khong_ket_thuc_bang_dau_cham(tmp_path):
    assert ma_phieu_hop_le("261209-01") and ma_phieu_hop_le("T1.2")
    assert not ma_phieu_hop_le("261209-01.")
    with pytest.raises(ValueError):
        duong_tep_phieu(tmp_path, "261209-01.")
    (tmp_path / "tasks").mkdir()
    (tmp_path / "tasks" / "261209-01.md").write_text("---\nma: 261209-01\n---\nNội dung phiếu\n", encoding="utf-8")
    assert list_task_files(tmp_path, "261209-01")["noi_dung"] == "Nội dung phiếu"
    assert list_task_files(tmp_path, "261209-01.")["noi_dung"] == ""
