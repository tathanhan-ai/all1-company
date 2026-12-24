"""Social tự thu số liệu và bình luận Fanpage, Leader rút phễu và từ khoá (11/12/2026): bước so-lieu-kenh, pheu-tu-khoa."""

from __future__ import annotations

from datetime import date, datetime
from pathlib import Path
import sqlite3

import pytest

from ai_office import vong_tuan
from ai_office.bai_tuan import VN_TZ
from ai_office.hang_viec import cau_danh_thuc
from ai_office.memory_store import OfficeMemoryStore
from ai_office.office_ops import OfficeOperationsEngine
from ai_office.phieu_giao import LY_DO_DANH_THUC, cau_ly_do

REPO_ROOT = Path(__file__).resolve().parents[1]
THU_TU = datetime(2026, 12, 9, 10, 0, tzinfo=VN_TZ)  # thứ Tư
THU_NAM = datetime(2026, 12, 10, 9, 0, tzinfo=VN_TZ)


@pytest.fixture()
def root(tmp_path: Path) -> Path:
    (tmp_path / "tasks").mkdir()
    store = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    eng = OfficeOperationsEngine(store, roster_preset="modular_v5")
    for vai in ("social", "leader"):
        eng.enable_role(vai)
    eng.update_onboarding_step(2, status="done", evidence="chủ duyệt hồ sơ")
    store.close()
    return tmp_path


def _loi(root: Path, vai: str) -> list[tuple[str, str]]:
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        return [(str(r[0]), str(r[1])) for r in conn.execute("SELECT ly_do, noi_dung FROM danh_thuc WHERE vai = ?", (vai,))]
    finally:
        conn.close()


def test_ly_do_lich_tu_chay_mang_nguyen_loi() -> None:
    assert "lich_tu_chay" in LY_DO_DANH_THUC
    assert cau_ly_do("lich_tu_chay", None, "Vai Social, bước so-lieu-kenh") == "Vai Social, bước so-lieu-kenh"
    loi = cau_danh_thuc([{"id": 7, "ly_do": "lich_tu_chay", "noi_dung": "Vai Social, bước so-lieu-kenh"}], session_id="S1")
    assert "Lịch tự chạy" in loi and "không phải lời chủ" in loi and "phieu_cua_toi(" not in loi


def test_ngay_thuong_thu_so_buoi_sang_va_khong_mo_chrome(root: Path) -> None:
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=5, minute=30))
    assert kq["da_gui"] is False and _loi(root, "social") == []
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=6, minute=0))
    assert kq["da_gui"] is True
    (ly_do, nd), = _loi(root, "social")
    assert ly_do == "lich_tu_chay"
    assert "thu-so-lieu-fanpage" in nd and "không mở Chrome" in nd and "dau-vao/2026-12-09-so-lieu-fanpage.md" in nd
    assert "7 ngày" in nd and "reach" in nd
    # Vai còn đang làm (chưa đủ 3 giờ từ lần xếp trước): không xếp chồng.
    assert vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=8))["da_gui"] is False


def test_chot_ngay_theo_tep_ket_qua_khong_theo_luc_xep(root: Path) -> None:
    sang = THU_TU.replace(hour=6)
    assert vong_tuan.chay(root, "so-lieu-kenh", sang)["da_gui"] is True
    # 21:30 chưa có tệp: xếp bù đúng một lần.
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=21, minute=30))
    assert kq["da_gui"] is True and "bù" in kq["ly_do"]
    assert vong_tuan.chay(root, "so-lieu-kenh", THU_TU.replace(hour=23, minute=59))["da_gui"] is False
    assert len(_loi(root, "social")) == 2
    # Ngày có tệp sẵn (vai làm tay hay lượt trước đã xong): không gọi nữa.
    p = root / "dau-vao" / "2026-12-12-so-lieu-fanpage.md"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("x" * 300, encoding="utf-8")
    from datetime import datetime as _dt

    thu_bay = _dt(2026, 12, 12, 6, 0, tzinfo=VN_TZ)
    kq = vong_tuan.chay(root, "so-lieu-kenh", thu_bay)
    assert kq["da_gui"] is False and kq["ly_do"] == "đã có kết quả hôm nay"


def test_thu_nam_ban_day_du_co_binh_luan_va_bao_cao(root: Path) -> None:
    assert vong_tuan.chay(root, "so-lieu-kenh", THU_NAM)["da_gui"] is True
    (_, nd), = _loi(root, "social")
    for chu in ("Claude in Chrome", "binh-luan-fanpage.md", "bao-cao-kenh", "phan-loai-binh-luan", "12:00"):
        assert chu in nd


def test_leader_rut_pheu_chieu_thu_nam(root: Path) -> None:
    assert vong_tuan.chay(root, "pheu-tu-khoa", THU_NAM.replace(hour=15))["da_gui"] is True
    (ly_do, nd), = _loi(root, "leader")
    assert ly_do == "lich_tu_chay" and "pheu-va-tu-khoa" in nd and "campaigns/pheu-tu-khoa/2026-12-10.md" in nd
    assert "chưa có bài thắng" in nd and "3 người" in nd and "tin nhắn khách" in nd


def test_thu_nam_noi_chuoi_theo_ket_qua(root: Path, monkeypatch) -> None:
    from ai_office import thong_bao

    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda *a, **k: True)
    dv = root / "dau-vao"
    dv.mkdir(parents=True, exist_ok=True)
    sang = THU_NAM.replace(hour=8)
    vong_tuan.chay(root, "gac", sang)
    assert _loi(root, "leader") == []  # Social chưa xong thì chưa gọi Leader
    (dv / "2026-12-10-so-lieu-fanpage.md").write_text("x" * 300, encoding="utf-8")
    (dv / "2026-12-10-binh-luan-fanpage.md").write_text("y" * 100, encoding="utf-8")
    vong_tuan.chay(root, "gac", sang.replace(hour=9))
    assert len(_loi(root, "leader")) == 1  # gọi ngay, không đợi 15:00
    vong_tuan.chay(root, "gac", sang.replace(hour=9, minute=30))
    assert len(_loi(root, "leader")) == 1  # không gọi trùng khi Leader đang làm
    pheu = root / "campaigns" / "pheu-tu-khoa" / "2026-12-10.md"
    pheu.parent.mkdir(parents=True, exist_ok=True)
    pheu.write_text("z" * 300, encoding="utf-8")
    kq = vong_tuan.chay(root, "gac", sang.replace(hour=10))
    assert "nối chuỗi: gọi CEO lập kế hoạch tuần sau" in kq["viec"]
    # Lượt dự phòng 15:00 thấy đã có bản phễu thì không gọi Leader nữa.
    assert vong_tuan.chay(root, "pheu-tu-khoa", THU_NAM.replace(hour=15))["ly_do"] == "đã có kết quả hôm nay"


def test_ke_hoach_chua_du_6_bai_thi_goi_bu(root: Path) -> None:
    import json

    lo = root / "campaigns" / "tuan-2026-12-14"
    lo.mkdir(parents=True, exist_ok=True)
    bai = [
        {"ma_bai": f"T1214-0{i}", "gio_dang": f"2026-12-1{4 + i}T20:00:00+07:00", "loai": "anh-san-pham", "mau": "xanh",
         "vi_sao": "x", "chu_thich": "x", "tep": [], "co_ai": False, "co_nguoi_ai": False, "ma_phieu": "261211-01"}
        for i in range(1, 4)
    ]
    (lo / "lo-bai.json").write_text(json.dumps({"bai": bai}, ensure_ascii=False), encoding="utf-8")
    assert vong_tuan.so_bai_ke_hoach(root, date(2026, 12, 14)) == 3
    thu_sau = THU_NAM.replace(day=11, hour=7)
    kq = vong_tuan.chay(root, "lap-ke-hoach", thu_sau)
    assert kq["da_gui"] is True
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        text = conn.execute("SELECT content_text FROM channel_outbox ORDER BY id DESC LIMIT 1").fetchone()[0]
    finally:
        conn.close()
    assert "3/6 bài" in text and "phiếu tín dụng Flow" in text and "tối đa 5 hashtag" in text


def test_vai_tat_thi_khong_xep(root: Path) -> None:
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    conn.execute("UPDATE office_roster SET active = 0 WHERE slug = 'social'")  # vai lõi không tắt bằng disable_role
    conn.commit()
    conn.close()
    kq = vong_tuan.chay(root, "so-lieu-kenh", THU_NAM)
    assert kq["da_gui"] is False and "social" in kq["ly_do"]


def test_ke_hoach_tuan_dua_tren_ban_pheu_tu_khoa() -> None:
    text = vong_tuan._text_lap_ke_hoach(date(2026, 12, 14))
    assert "campaigns/pheu-tu-khoa/" in text and "chưa có bản phễu và từ khoá" in text


def test_lich_cai_san_co_hai_tac_vu_moi() -> None:
    text = (REPO_ROOT / "deploy" / "windows-vps" / "register-tasks.ps1").read_text(encoding="utf-8")
    assert "-Name 'SoLieuKenh' -Buoc 'so-lieu-kenh'" in text and "-At @('09:00', '21:30')" in text
    assert "-Name 'SoLieuSang' -Buoc 'so-lieu-kenh'" in text and "-At '06:00'" in text
    assert "-Name 'PheuTuKhoa' -Buoc 'pheu-tu-khoa'" in text and "-DaysOfWeek @('Thursday')" in text


def test_skill_co_trong_bo_cai_va_vai() -> None:
    for skill, vai in (("thu-so-lieu-fanpage", "social"), ("pheu-va-tu-khoa", "leader")):
        assert (REPO_ROOT / "templates" / "skills" / skill / "SKILL.md").is_file()
        assert f"  - {skill}\n" in (REPO_ROOT / "templates" / "agents" / f"{vai}.md").read_text(encoding="utf-8")


def test_cap_nhat_tu_them_tac_vu_vong_tuan_con_thieu() -> None:
    vps = REPO_ROOT / "deploy" / "windows-vps"
    reg = (vps / "register-tasks.ps1").read_text(encoding="utf-8")
    assert "[switch]$ChiThieu" in reg
    assert "$taskSpecs = @(@($vongTuanSpecs) + @($tuXaSpec) + @($telegramSpec) | Where-Object { $null -eq (Get-ScheduledTask -TaskName $_.Name" in reg
    cap = (vps / "cap-nhat.ps1").read_text(encoding="utf-8")
    assert "-File $regMoi -ChiThieu" in cap
    assert "if (-not $BoQuaDichVu -and -not $DryRun)" in cap


def test_huong_dan_cai_co_buoc_noi_all1_chat_va_lich_moi() -> None:
    doc = (REPO_ROOT / "docs" / "28-cai-dat-tai-cho-va-thu-tay.md").read_text(encoding="utf-8")
    assert "https://chat.all1.vn/api/v1/brain/mcp" in doc and "AI-Office-SoLieuKenh" in doc and "-ChiThieu" in doc


def test_khung_tuan_theo_cau_hinh_cong_ty(tmp_path: Path) -> None:
    import json

    assert vong_tuan.so_bai_tuan(tmp_path) == 6  # chưa có cấu hình: tuần mẫu 6 bài
    (tmp_path / "cau-hinh").mkdir()
    (tmp_path / "cau-hinh" / "lich-dang.json").write_text(json.dumps({"gio": ["20:00", "11:30"]}), encoding="utf-8")
    mau = vong_tuan.tuan_mau(tmp_path)
    assert len(mau) == 14 and vong_tuan.so_bai_tuan(tmp_path) == 14
    assert [m[3] for m in mau].count("do") == 1  # đúng một bài đỏ mỗi tuần
    assert next(m for m in mau if m[3] == "do")[:2] == (4, "11:30")  # khung đầu thứ Sáu
    assert {(m[0], m[1]) for m in mau} == {(d, g) for d in range(7) for g in ("11:30", "20:00")}
    text = vong_tuan._text_lap_ke_hoach(date(2026, 12, 14), None, mau)
    assert "lập kế hoạch 14 bài" in text and "đúng 14 bài" in text and "T1214-14" in text
    # all1 12/12/2026: mỗi ngày một reel lúc 20:00, không bài ảnh, không bài chữ.
    (tmp_path / "cau-hinh" / "lich-dang.json").write_text(json.dumps({"gio": ["20:00"], "loai": "reel"}), encoding="utf-8")
    reel = vong_tuan.tuan_mau(tmp_path)
    assert [(m[0], m[1]) for m in reel] == [(d, "20:00") for d in range(7)]
    assert all(m[2].startswith("video-") for m in reel) and [m[3] for m in reel].count("do") == 1
    (tmp_path / "cau-hinh" / "lich-dang.json").write_text("{hỏng", encoding="utf-8")
    assert vong_tuan.so_bai_tuan(tmp_path) == 6  # tệp hỏng: quay về tuần mẫu


def test_gac_doi_du_so_bai_theo_cau_hinh(root: Path, monkeypatch) -> None:
    import json

    from ai_office import thong_bao

    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda *a, **k: True)
    (root / "cau-hinh").mkdir()
    (root / "cau-hinh" / "lich-dang.json").write_text(json.dumps({"gio": ["11:30", "20:00"]}), encoding="utf-8")
    lo = root / "campaigns" / "tuan-2026-12-14"
    lo.mkdir(parents=True)
    bai = [
        {"ma_bai": f"T1214-{i:02d}", "gio_dang": f"2026-12-{14 + (i - 1) // 2}T{'11:30' if i % 2 else '20:00'}:00+07:00",
         "loai": "anh-san-pham", "mau": "xanh", "vi_sao": "x", "chu_thich": "x", "tep": [], "co_ai": False,
         "co_nguoi_ai": False, "ma_phieu": "261212-01"}
        for i in range(1, 7)
    ]
    (lo / "lo-bai.json").write_text(json.dumps({"bai": bai}, ensure_ascii=False), encoding="utf-8")
    kq = vong_tuan.chay(root, "gac", THU_NAM.replace(day=11, hour=12, minute=30))
    assert "gửi lại lap-ke-hoach:2026-12-14" in kq["viec"]
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        text = conn.execute("SELECT content_text FROM channel_outbox ORDER BY id DESC LIMIT 1").fetchone()[0]
    finally:
        conn.close()
    assert "6/14 bài" in text


def _lenh(root: Path) -> list[str]:
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        return [str(r[0]) for r in conn.execute("SELECT content_text FROM channel_outbox")]
    finally:
        conn.close()


def test_cho_chu_chot_nhip_thi_khong_lap_ke_hoach(root: Path, monkeypatch) -> None:
    """all1 12/12/2026: từ tuần 21/12 chủ "xem số liệu rồi quyết", máy không được tự sinh lệnh lập kế hoạch."""
    import json

    from ai_office import thong_bao

    bao: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, *a, **k: bao.append(text) or True)
    (root / "cau-hinh").mkdir()
    tep = root / "cau-hinh" / "lich-dang.json"
    tep.write_text(json.dumps({"gio": ["20:00"], "cho_chot_tu": "2026-12-21"}), encoding="utf-8")
    assert not vong_tuan.cho_chot_nhip(root, date(2026, 12, 14))
    assert vong_tuan.cho_chot_nhip(root, date(2026, 12, 21)) and vong_tuan.cho_chot_nhip(root, date(2026, 12, 28))

    sau_lenh = lambda: [c for c in _lenh(root) if "lập kế hoạch 7 bài" in c]  # noqa: E731
    kq = vong_tuan.chay(root, "lap-ke-hoach", datetime(2026, 12, 18, 7, 0, tzinfo=VN_TZ))
    assert kq["da_gui"] is True and "chốt nhịp" in kq["ly_do"] and sau_lenh() == []
    kq = vong_tuan.chay(root, "lap-ke-hoach", datetime(2026, 12, 18, 11, 0, tzinfo=VN_TZ))
    assert kq["da_gui"] is False  # chỉ nhắc một lần
    for gio in (13, 14):
        vong_tuan.chay(root, "gac", datetime(2026, 12, 18, gio, 0, tzinfo=VN_TZ))
    assert sau_lenh() == [] and sum("chưa chốt nhịp" in b for b in bao) == 1

    tep.write_text(json.dumps({"gio": ["20:00"]}), encoding="utf-8")  # chủ đã chốt
    assert vong_tuan.chay(root, "lap-ke-hoach", datetime(2026, 12, 18, 15, 0, tzinfo=VN_TZ))["da_gui"] is True
    assert len(sau_lenh()) == 1


def test_cong_ty_chua_phong_van_thi_lich_khong_tu_giao_viec(root: Path) -> None:
    """23/12/2026: công ty "test" vừa tạo, chưa phỏng vấn, 09:00 lịch đã giao Social thu số liệu và phiếu nằm chờ chủ duyệt."""
    db = root / ".memory" / "office_brain.db"

    def sql(cau: str) -> None:
        conn = sqlite3.connect(db)
        with conn:
            conn.execute(cau)
        conn.close()

    def hang() -> int:
        conn = sqlite3.connect(db)
        try:
            return conn.execute("SELECT COUNT(*) FROM channel_outbox").fetchone()[0] + len(_loi(root, "social")) + len(_loi(root, "leader"))
        finally:
            conn.close()

    sql("UPDATE onboarding_steps SET status = 'pending' WHERE step_number = 2")
    thu_sau = datetime(2026, 12, 11, 7, 0, tzinfo=VN_TZ)
    for buoc, gio in (("so-lieu-kenh", THU_TU), ("pheu-tu-khoa", THU_NAM.replace(hour=15)), ("lap-ke-hoach", thu_sau), ("san-xuat", thu_sau)):
        kq = vong_tuan.chay(root, buoc, gio)
        assert kq["da_gui"] is False and "chưa duyệt hồ sơ phỏng vấn" in kq["ly_do"], buoc
    for gio in (THU_NAM.replace(hour=16), thu_sau.replace(hour=12)):  # người gác cũng không gọi bù thay lịch
        vong_tuan.chay(root, "gac", gio)
    assert hang() == 0
    # Công ty dùng từ trước khi có phỏng vấn: đã có lần chủ bấm duyệt thì lịch chạy như cũ.
    from ai_office import so_duyet

    conn = sqlite3.connect(db)
    so_duyet.ensure_so_duyet_schema(conn)
    cot = [r[1] for r in conn.execute("PRAGMA table_info(owner_approvals)") if r[3] and not r[5]]
    with conn:
        conn.execute(f"INSERT INTO owner_approvals ({', '.join(cot)}) VALUES ({', '.join('?' for _ in cot)})", ["x"] * len(cot))
    conn.close()
    assert vong_tuan.chay(root, "so-lieu-kenh", THU_TU)["da_gui"] is True
