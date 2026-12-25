"""Bài lẻ vào Tuần này (`them_bai_le`): một bài Fanpage ngoài lô tuần, chủ vẫn bấm Đồng ý trên thẻ Tuần này.

Phiếu 261210-04b (all1, 10/12/2026) kẹt vì bài Reels ND-04 chủ duyệt qua gói đăng không nằm trong lô tuần, nên
vai Đăng bài không có lượt hẹn giờ nào. Thêm bài vào lô KHÔNG phải lời duyệt: lời đồng ý gắn mã băm nội dung.
Chủ dự án muốn đăng đúng tệp gốc: không tự nén video, không cảnh báo dung lượng (trần dung lượng do nhánh khác gỡ).
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from ai_office import bai_le, den_trang_thai, question_files, so_duyet, thong_bao, video_pipeline, vong_tuan
from ai_office.bai_tuan import DONG_AI, VN_TZ, content_hash, kiem_tinh, load_week, validate

REPO = Path(__file__).resolve().parents[1]
NOW = datetime(2026, 12, 10, 10, 0, tzinfo=VN_TZ)  # Thứ Năm, tuần 2026-12-07
TUAN = "2026-12-07"
THU_HAI = datetime(2026, 12, 7).date()
CHU_THICH = "Reels ND-04: một buổi sáng ở xưởng.\n\nNhắn shop để xem thêm mẫu."


class Gui:
    def __init__(self):
        self.chu: list[tuple[str, str | None]] = []
        self.ky_thuat: list[str] = []


@pytest.fixture()
def cong_ty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    root = tmp_path / "cong-ty"
    (root / ".memory").mkdir(parents=True)
    home = tmp_path / "home"
    (home / "Desktop").mkdir(parents=True)
    monkeypatch.setattr(question_files, "_home", lambda: home)
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)

    def khong_nen(*a, **k):  # chủ dự án chưa cho tự nén: không được gọi
        raise AssertionError("không được tự thu nhỏ video")

    monkeypatch.setattr(video_pipeline, "video_upload_copy", khong_nen)
    return root, home


@pytest.fixture()
def gui(monkeypatch):
    g = Gui()
    monkeypatch.setattr(thong_bao, "gui_chu", lambda text, the=None, **k: (g.chu.append((text, the)) or True))
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (g.ky_thuat.append(text) or True))
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": True, "seconds_since_seen": 5})
    return g


def _tep(path: Path, data: bytes = b"video-nd04") -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    return path


def _lon(path: Path, size: int = 12 * 1024 * 1024) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("wb") as f:
        f.truncate(size)
    return path


def _goi(root: Path, tep: list[str], **kw):
    tham = {
        "gio_dang": "2026-12-12 20:00",
        "loai": "video-lai",
        "chu_thich": CHU_THICH,
        "tep_nguon": tep,
        "vi_sao": "Chủ đã duyệt gói đăng 261210-04a cho Fanpage.",
        "co_ai": False,
        "co_nguoi_ai": False,
        "ma_phieu": "261210-04a",
        "now": NOW,
    }
    tham.update(kw)
    return bai_le.them_bai_le(root, **tham)


def _lo(root: Path, tuan: str = TUAN) -> dict:
    return json.loads((root / "campaigns" / f"tuan-{tuan}" / "lo-bai.json").read_text(encoding="utf-8"))


def _viet_lo(root: Path, bai: list[dict], tuan: str = TUAN, **khac) -> Path:
    p = root / "campaigns" / f"tuan-{tuan}" / "lo-bai.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({**khac, "bai": bai}, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def _bai_ke_hoach(root: Path, ma: str, gio: str, tuan: str = TUAN) -> dict:
    rel = f"campaigns/tuan-{tuan}/{ma}/anh-1.jpg"
    _tep(root / rel, b"anh-" + ma.encode())
    return {
        "ma_bai": ma, "gio_dang": gio, "loai": "anh-san-pham", "mau": "vang", "vi_sao": "Tuần mẫu",
        "chu_thich": f"Nội dung bài {ma}.", "tep": [rel], "co_ai": False, "co_nguoi_ai": False, "ma_phieu": "261205-02",
    }


def _khong_ghi_gi(root: Path) -> None:
    assert not (root / "campaigns").exists() or not list((root / "campaigns").rglob("*")), list((root / "campaigns").rglob("*"))


# ---------- thêm bài ----------


def test_them_bai_tu_tep_trong_cong_ty(cong_ty):
    root, _home = cong_ty
    _tep(root / "thanh-pham" / "261210-04a" / "nd04.mp4")
    kq = _goi(root, ["thanh-pham/261210-04a/nd04.mp4"])
    assert kq["ok"] is True and kq["loi"] == []
    assert kq["ma_bai"] == "T1207-01" and kq["tuan"] == TUAN
    assert kq["tep"] == ["campaigns/tuan-2026-12-07/T1207-01/nd04.mp4"]
    assert (root / kq["tep"][0]).read_bytes() == b"video-nd04"
    assert (root / "thanh-pham" / "261210-04a" / "nd04.mp4").is_file()  # tệp nguồn còn nguyên
    assert kq["cau_cho_chu"] == "Bài T1207-01 đã vào Tuần này, anh/chị nhắn “đăng bài T1207-01” hoặc bấm Đồng ý trên thẻ Tuần này để em hẹn giờ."
    data = _lo(root)
    assert list(data) == ["bai"] and len(data["bai"]) == 1
    raw = data["bai"][0]
    assert raw["bai_le"] is True and raw["gio_dang"] == "2026-12-12T20:00:00+07:00" and raw["ma_phieu"] == "261210-04a"
    for khoa in ("ma_bai", "gio_dang", "loai", "mau", "vi_sao", "chu_thich", "tep", "co_ai", "co_nguoi_ai", "ma_phieu"):
        assert khoa in raw, khoa
    (b,) = load_week(root, THU_HAI)
    assert validate(root, b) == [] and b.chu_thich == CHU_THICH
    assert bai_le.ma_bai_le(root, THU_HAI) == {"T1207-01"}
    # Thêm vào lô không phải lời duyệt: bài đang chờ chủ.
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        assert so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) == "cho"
        assert conn.execute("SELECT COUNT(*) FROM owner_approvals").fetchone()[0] == 0
    finally:
        conn.close()
    # Đường dẫn tuyệt đối trong thư mục công ty cũng được nhận.
    _tep(root / "thanh-pham" / "261210-04a" / "anh.jpg", b"jpg")
    kq2 = _goi(root, [str(root / "thanh-pham" / "261210-04a" / "anh.jpg")], gio_dang="2026-12-13 11:30", loai="anh-san-pham")
    assert kq2["ok"] is True and kq2["tep"] == ["campaigns/tuan-2026-12-07/T1207-02/anh.jpg"]


def test_them_bai_tu_desktop_chep_vao_dung_cho(cong_ty):
    root, home = cong_ty
    src = _tep(home / "Desktop" / "All1 VideoFlow" / "ND-04 Flow" / "xuat" / "nd04-v2.mp4")
    kq = _goi(root, [str(src)])
    assert kq["ok"] is True, kq
    assert kq["tep"] == ["campaigns/tuan-2026-12-07/T1207-01/nd04-v2.mp4"]
    assert (root / "campaigns" / "tuan-2026-12-07" / "T1207-01" / "nd04-v2.mp4").read_bytes() == b"video-nd04"
    assert src.is_file()


@pytest.mark.parametrize(
    "duong, cum",
    [
        ("Desktop/.an/clip.mp4", "ẩn"),
        ("AppData/Local/clip.mp4", "thư mục"),
        ("Desktop/nhac.mp3", "Âm thanh"),
        ("Desktop/ghi-chu.txt", "hình hoặc video"),
        ("Desktop/khong-co.mp4", "Không thấy"),
    ],
)
def test_tep_khong_hop_le_thi_khong_ghi_gi(cong_ty, duong, cum):
    root, home = cong_ty
    if "khong-co" not in duong:
        _tep(home / duong)
    kq = _goi(root, [str(home / duong)])
    assert kq["ok"] is False and kq["ma_bai"] == "" and any(cum in e for e in kq["loi"]), kq
    _khong_ghi_gi(root)


def test_tep_ngoai_cong_ty_va_ngoai_thu_muc_media_bi_tu_choi(cong_ty, tmp_path):
    root, _home = cong_ty
    la = _tep(tmp_path / "noi-khac" / "clip.mp4")
    kq = _goi(root, [str(la)])
    assert kq["ok"] is False and kq["loi"]
    _tep(root / ".memory" / "bi-mat.jpg")
    kq = _goi(root, [".memory/bi-mat.jpg"])
    assert kq["ok"] is False and any("ẩn" in e for e in kq["loi"])
    kq = _goi(root, ["../noi-khac/clip.mp4"])
    assert kq["ok"] is False
    _khong_ghi_gi(root)


def test_bai_video_chi_mot_tep_va_phai_co_tep(cong_ty):
    root, home = cong_ty
    v = _tep(home / "Desktop" / "a.mp4")
    h = _tep(home / "Pictures" / "b.jpg")
    kq = _goi(root, [str(v), str(h)])
    assert kq["ok"] is False and any("một tệp video" in e for e in kq["loi"])
    assert _goi(root, [])["ok"] is False
    assert _goi(root, [str(v)], ma_phieu="")["ok"] is False
    assert _goi(root, [str(v)], ma_phieu="không phải mã")["ok"] is False
    assert _goi(root, [str(v)], vi_sao="  ")["ok"] is False
    _khong_ghi_gi(root)


def test_nhieu_hinh_trung_ten_khong_de_nhau(cong_ty):
    root, home = cong_ty
    a = _tep(home / "Pictures" / "x" / "anh.jpg", b"1")
    b = _tep(home / "Downloads" / "anh.jpg", b"2")
    kq = _goi(root, [str(a), str(b)], loai="anh-san-pham")
    assert kq["ok"] is True
    assert kq["tep"] == ["campaigns/tuan-2026-12-07/T1207-01/anh.jpg", "campaigns/tuan-2026-12-07/T1207-01/anh-2.jpg"]
    assert [(root / t).read_bytes() for t in kq["tep"]] == [b"1", b"2"]


# ---------- tệp gốc: không tự nén, không cảnh báo dung lượng ----------
# Trần dung lượng (bai_tuan.TEP_TOI_DA) do nhánh dang-tep-lon gỡ; ở đây chỉ dùng tệp nhỏ.


def test_chep_dung_tep_goc_khong_tu_nen(cong_ty):
    root, home = cong_ty
    goc = bytes(range(256)) * 64
    src = _tep(home / "Videos" / "nd04-v2.mp4", goc)
    kq = _goi(root, [str(src)])
    assert kq["ok"] is True, kq
    assert kq["tep"] == ["campaigns/tuan-2026-12-07/T1207-01/nd04-v2.mp4"]
    assert (root / kq["tep"][0]).read_bytes() == goc  # đúng từng byte của tệp gốc
    assert not list((root / "campaigns").rglob("ban-dang*.mp4"))
    assert not any("MB" in c for c in kq["canh_bao"])  # video_upload_copy bị chặn trong fixture: không được gọi


# ---------- nhãn AI, giờ đăng ----------


def test_tu_them_dong_nhan_ai(cong_ty):
    root, home = cong_ty
    src = _tep(home / "Desktop" / "nd04.mp4")
    kq = _goi(root, [str(src)], co_ai=True)
    assert kq["ok"] is True and "đã thêm dòng nhãn AI" in kq["canh_bao"]
    raw = _lo(root)["bai"][0]
    assert raw["co_ai"] is True and raw["chu_thich"] == CHU_THICH + "\n\n" + DONG_AI
    (b,) = load_week(root, THU_HAI)
    assert kiem_tinh(root, b) == []
    co_san = f"Video mới.\n{DONG_AI}"
    kq2 = _goi(root, [str(src)], co_ai=True, chu_thich=co_san, gio_dang="2026-12-13 20:00")
    assert kq2["ok"] is True and "đã thêm dòng nhãn AI" not in kq2["canh_bao"]
    assert _lo(root)["bai"][1]["chu_thich"] == co_san


def test_gio_duoi_30_phut_hoac_sai_dang_thi_bao_loi(cong_ty):
    root, home = cong_ty
    src = _tep(home / "Desktop" / "nd04.mp4")
    for gio in (
        (NOW + timedelta(minutes=20)).isoformat(),
        "2026-12-10 10:29",
        "2026-12-09 20:00",
        "12/12 20h",
        "2026-12-12T20:00:00",  # ISO không kèm múi giờ
    ):
        kq = _goi(root, [str(src)], gio_dang=gio)
        assert kq["ok"] is False and kq["loi"], gio
    assert any("30 phút" in e for e in _goi(root, [str(src)], gio_dang="2026-12-10 10:29")["loi"])
    _khong_ghi_gi(root)
    kq = _goi(root, [str(src)], gio_dang="2026-12-10 10:30")
    assert kq["ok"] is True
    kq = _goi(root, [str(src)], gio_dang="2026-12-12T13:00:00+00:00")  # cùng lúc 20:00 giờ VN
    assert kq["ok"] is True and _lo(root)["bai"][-1]["gio_dang"] == "2026-12-12T20:00:00+07:00"


# ---------- gọi lại, không sửa bài cũ, mã tăng dần ----------


def test_goi_lai_cung_phieu_cung_gio_khong_nhan_doi(cong_ty):
    root, home = cong_ty
    src = _tep(home / "Desktop" / "nd04.mp4")
    kq1 = _goi(root, [str(src)])
    kq2 = _goi(root, [str(src)], gio_dang="2026-12-12T20:00:00+07:00")
    assert kq1["ok"] and kq2["ok"] and kq2["ma_bai"] == kq1["ma_bai"] == "T1207-01" and kq2["tep"] == kq1["tep"]
    assert kq2.get("da_co") is True
    assert len(_lo(root)["bai"]) == 1
    assert not (root / "campaigns" / "tuan-2026-12-07" / "T1207-02").exists()
    # Khác giờ hoặc khác phiếu: là bài khác.
    assert _goi(root, [str(src)], gio_dang="2026-12-13 20:00")["ma_bai"] == "T1207-02"


def test_khong_sua_bai_da_co_trong_lo(cong_ty):
    root, home = cong_ty
    cu = [_bai_ke_hoach(root, "T1207-01", "2026-12-11T11:30:00+07:00"),
          _bai_ke_hoach(root, "T1207-02", "2026-12-12T20:00:00+07:00")]
    _viet_lo(root, cu, tuan=TUAN, tuan_ghi_chu="giữ khoá này")
    truoc = {b.ma_bai: content_hash(root, b) for b in load_week(root, THU_HAI)}
    conn = sqlite3.connect(root / ".memory" / "office_brain.db")
    try:
        so_duyet.record(conn, ma_bai="T1207-01", ma_bam=truoc["T1207-01"], hanh_dong="dong_y", now=NOW)
        kq = _goi(root, [str(_tep(home / "Desktop" / "nd04.mp4"))])
        assert kq["ok"] is True and kq["ma_bai"] == "T1207-03"
        data = _lo(root)
        assert data["bai"][:2] == cu and data["tuan_ghi_chu"] == "giữ khoá này"
        sau = {b.ma_bai: content_hash(root, b) for b in load_week(root, THU_HAI)}
        assert {k: sau[k] for k in truoc} == truoc
        assert so_duyet.trang_thai_bai(conn, "T1207-01", sau["T1207-01"]) == "dong_y"
    finally:
        conn.close()


def test_lo_hong_thi_khong_ghi_de(cong_ty):
    root, home = cong_ty
    p = root / "campaigns" / f"tuan-{TUAN}" / "lo-bai.json"
    p.parent.mkdir(parents=True)
    p.write_text("{hỏng", encoding="utf-8")
    kq = _goi(root, [str(_tep(home / "Desktop" / "nd04.mp4"))])
    assert kq["ok"] is False and kq["loi"]
    assert p.read_text(encoding="utf-8") == "{hỏng"


def test_ma_bai_tang_dan(cong_ty):
    root, home = cong_ty
    _viet_lo(root, [_bai_ke_hoach(root, "T1207-01", "2026-12-11T11:30:00+07:00"),
                    _bai_ke_hoach(root, "T1207-03", "2026-12-13T20:00:00+07:00")])
    (root / "campaigns" / f"tuan-{TUAN}" / "T1207-05").mkdir()  # thư mục sót lại: không dùng lại mã đó
    src = _tep(home / "Desktop" / "nd04.mp4")
    assert _goi(root, [str(src)])["ma_bai"] == "T1207-06"
    assert _goi(root, [str(src)], gio_dang="2026-12-13 21:00")["ma_bai"] == "T1207-07"
    # Tuần sau: mã theo thứ Hai của tuần đó.
    assert _goi(root, [str(src)], gio_dang="2026-12-15 20:00")["ma_bai"] == "T1214-01"
    for m in ("T1207-06", "T1207-07"):
        assert re.fullmatch(r"T\d{4}-\d{2}", m)


def test_chi_bai_xa_hon_tuan_sau_moi_co_canh_bao_the_tuan_nay(cong_ty):
    """Web hiện bài tuần sau ngay khi có lô (từ 10/12/2026); bài xa hơn thì hiện từ thứ Hai của tuần liền trước."""
    root, home = cong_ty
    src = str(_tep(home / "Desktop" / "nd04.mp4"))
    kq = _goi(root, [src], gio_dang="2026-12-15 20:00")
    assert kq["ok"] is True and kq["tuan"] == "2026-12-14" and kq["canh_bao"] == []
    xa = _goi(root, [src], gio_dang="2026-12-22 20:00")
    assert xa["ok"] is True and any("từ thứ Hai 14/12" in c for c in xa["canh_bao"])


# ---------- vòng tuần: lô chỉ có bài lẻ ----------


def _hang_doi(ws: Path) -> list[tuple[str, str, dict]]:
    conn = sqlite3.connect(ws / ".memory" / "office_brain.db")
    try:
        conn.execute("CREATE TABLE IF NOT EXISTS channel_outbox (id INTEGER PRIMARY KEY, target_role TEXT, event_kind TEXT, content_text TEXT, meta_json TEXT, created_at TEXT, delivered_at TEXT)")
        rows = conn.execute("SELECT event_kind, content_text, meta_json FROM channel_outbox ORDER BY id").fetchall()
    finally:
        conn.close()
    return [(k, t, {a: b for a, b in json.loads(m).items() if a != "event_kind"}) for k, t, m in rows]


THU_SAU = datetime(2026, 12, 18, 8, 0, tzinfo=VN_TZ)
CHU_NHAT = datetime(2026, 12, 20, 17, 0, tzinfo=VN_TZ)


def test_lo_chi_co_bai_le_khong_hong_gui_lo_va_lap_ke_hoach(cong_ty, gui, monkeypatch):
    root, home = cong_ty
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: THU_SAU)
    src = _tep(home / "Desktop" / "nd04.mp4")
    kq = _goi(root, [str(src)], gio_dang="2026-12-22 20:00", now=THU_SAU)
    assert kq["ok"] is True and kq["ma_bai"] == "T1221-01"
    # lap-ke-hoach: lô chỉ có bài lẻ vẫn là "chưa có kế hoạch" -> gác vẫn gửi lại lệnh lập kế hoạch.
    vong_tuan.chay(root, "gac", datetime(2026, 12, 18, 12, 30, tzinfo=VN_TZ))
    hd = [h for h in _hang_doi(root) if h[2].get("buoc") == "lap-ke-hoach"]
    assert len(hd) == 1
    text = hd[0][1]
    assert "T1221-01" in text and "Giữ nguyên" in text and "6 bài" in text
    assert "T1221-02: 2026-12-21T11:30:00+07:00" in text and "T1221-07: 2026-12-27T20:00:00+07:00" in text
    # Lệnh lap-ke-hoach theo lịch cũng nói giữ bài lẻ.
    kq_lap = vong_tuan.chay(root, "lap-ke-hoach", datetime(2026, 12, 18, 7, 0, tzinfo=VN_TZ))
    assert kq_lap["da_gui"] is True and "T1221-01" in _hang_doi(root)[-1][1]
    # gui-lo: lô chỉ có bài lẻ vẫn gửi được cho chủ.
    truoc = (root / "campaigns" / "tuan-2026-12-21" / "lo-bai.json").read_bytes()
    kq_gui = vong_tuan.chay(root, "gui-lo", CHU_NHAT)
    assert kq_gui["da_gui"] is True, kq_gui
    # Lô tuần sau đã có nên bài lẻ chờ duyệt được báo ngay giữa tuần (đèn vàng), rồi Chủ nhật gửi lô như cũ.
    assert gui.chu[-1] == ("Tuần 21–27/12 · 1 bài chờ anh/chị xem", "tuan-nay")
    assert any(c.startswith("Cần anh/chị: 1 bài chờ đồng ý") for c, _ in gui.chu[:-1])
    assert (root / "campaigns" / "tuan-2026-12-21" / "lo-bai.json").read_bytes() == truoc  # không đổi lô


def test_gui_lo_khong_tu_nen_khong_doi_lo(cong_ty, gui):
    """Chủ dự án bỏ việc tự thu nhỏ ở gui-lo: bước gửi lô chỉ đọc lô, không đổi `tep`, không làm tệp mới."""
    root, _home = cong_ty
    p = _bai_ke_hoach(root, "T1221-01", "2026-12-22T20:00:00+07:00", tuan="2026-12-21")
    p["tep"] = ["campaigns/tuan-2026-12-21/T1221-01/video.mp4"]
    _lon(root / p["tep"][0])
    lo = _viet_lo(root, [p], tuan="2026-12-21")
    truoc = lo.read_bytes()
    tep_truoc = sorted(x.name for x in lo.parent.rglob("*"))
    vong_tuan.chay(root, "gui-lo", CHU_NHAT)  # gửi hay không là luật dung lượng của nhánh dang-tep-lon
    assert lo.read_bytes() == truoc
    assert sorted(x.name for x in lo.parent.rglob("*")) == tep_truoc


def test_lo_du_bai_tinh_ca_bai_le_thi_gac_im(cong_ty, gui):
    root, home = cong_ty
    ke_hoach = [
        _bai_ke_hoach(root, f"T1221-0{i}", f"2026-12-2{i}T11:30:00+07:00", tuan="2026-12-21") for i in range(1, 6)
    ]
    _viet_lo(root, ke_hoach, tuan="2026-12-21")
    kq = _goi(root, [str(_tep(home / "Desktop" / "nd04.mp4"))], gio_dang="2026-12-22 20:00", now=THU_SAU)
    assert kq["ma_bai"] == "T1221-06"
    # 5 bài kế hoạch + 1 bài lẻ = 6 bài, đủ tuần mẫu: người gác không đòi thêm.
    vong_tuan.chay(root, "gac", datetime(2026, 12, 18, 12, 30, tzinfo=VN_TZ))
    assert [h for h in _hang_doi(root) if h[2].get("buoc") == "lap-ke-hoach"] == []


# ---------- CLI, MCP, hook, settings ----------


def test_cli_them_bai_le(cong_ty, capsys):
    from ai_office.cli import main

    root, home = cong_ty
    src = _tep(home / "Desktop" / "All1 VideoFlow" / "nd04-v2.mp4")
    txt = home / "Desktop" / "chu-thich.txt"
    txt.write_text("Dòng một.\n\nDòng ba có dấu: Đẹp.\n", encoding="utf-8")
    ma = main([
        "dang-bai", "them-bai-le", "--gio", "2026-12-12 20:00", "--loai", "video-lai",
        "--chu-thich-tep", str(txt), "--tep", str(src), "--vi-sao", "Gói đăng 261210-04a đã duyệt",
        "--co-ai", "--ma-phieu", "261210-04a", "--root", str(root),
    ])
    out = json.loads(capsys.readouterr().out)
    assert ma == 0 and out["ok"] is True and out["ma_bai"] == "T1207-01"
    raw = _lo(root)["bai"][0]
    assert raw["chu_thich"] == "Dòng một.\n\nDòng ba có dấu: Đẹp.\n\n" + DONG_AI
    assert raw["co_ai"] is True and raw["co_nguoi_ai"] is False
    ma2 = main([
        "dang-bai", "them-bai-le", "--gio", "2026-12-10 10:05", "--loai", "video-lai",
        "--chu-thich-tep", str(txt), "--tep", str(src), "--vi-sao", "x", "--ma-phieu", "261210-04a", "--root", str(root),
    ])
    out2 = json.loads(capsys.readouterr().out)
    assert ma2 == 1 and out2["ok"] is False
    with pytest.raises(SystemExit):
        main(["dang-bai", "them-bai-le", "--root", str(root)])  # thiếu tham số bắt buộc


def test_mcp_them_bai_le_co_trong_danh_sach_va_chay_duoc(cong_ty):
    from ai_office.mcp_server import MCP_TOOLS_V3, dispatch_tool
    from ai_office.memory_store import OfficeMemoryStore

    root, home = cong_ty
    cong_cu = {t["name"]: t for t in MCP_TOOLS_V3}
    assert "them_bai_le" in cong_cu
    mo_ta = cong_cu["them_bai_le"]["description"]
    assert "không phải lời duyệt" in mo_ta and "Đồng ý" in mo_ta and "Tuần này" in mo_ta
    schema = cong_cu["them_bai_le"]["inputSchema"]
    assert {"gio_dang", "loai", "chu_thich", "tep", "vi_sao", "co_ai", "co_nguoi_ai", "ma_phieu"} <= set(schema["required"])
    src = _tep(home / "Desktop" / "nd04.mp4")
    store = OfficeMemoryStore(db_path=root / ".memory" / "office_brain.db", office_root=root, enable_neural=False, sync_wiki=False)
    try:
        kq = dispatch_tool(store, "them_bai_le", {
            "gio_dang": "2026-12-12 20:00", "loai": "video-lai", "chu_thich": CHU_THICH, "tep": [str(src)],
            "vi_sao": "Gói đăng đã duyệt", "co_ai": True, "co_nguoi_ai": False, "ma_phieu": "261210-04a",
        })
    finally:
        store.close()
    assert kq["ok"] is True and kq["ma_bai"] == "T1207-01"
    assert _lo(root)["bai"][0]["chu_thich"].endswith(DONG_AI)


def test_hook_chan_vai_dang_bai_va_settings_cho_phep(cong_ty):
    from ai_office.hooks.office_hook import process_hook_event
    from ai_office.workspace_manager import THEM_BAI_LE_MATCHER, _build_claude_settings, ensure_truc_ban_settings

    root, _home = cong_ty
    (root / "ops").mkdir(exist_ok=True)
    (root / "ops" / "so-phien.md").write_text(
        "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n|---|---|---|---|---|---|---|---|\n"
        "| Đăng bài | thư mục thương hiệu | `dang-bai` | local_d-1 | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
        "| Phòng Chiến lược | thư mục thương hiệu | `leader` | local_l-2 | s-leader | opus | 2026-12-06 | ĐANG DÙNG |\n",
        encoding="utf-8",
    )
    ten = "mcp__ai-office-memory__them_bai_le"

    def quyet(sid: str) -> dict:
        d = {"hook_event_name": "PreToolUse", "tool_name": ten, "session_id": sid, "tool_input": {"ma_phieu": "261210-04a"}}
        return (process_hook_event(d, root, pixel_url="http://127.0.0.1:1") or {}).get("hookSpecificOutput", {})

    h = quyet("s-dang")
    assert h.get("permissionDecision") == "deny" and "Vai Đăng bài" in h.get("permissionDecisionReason", "")
    assert quyet("s-leader").get("permissionDecision") != "deny"
    assert quyet("phien-ceo").get("permissionDecision") != "deny"
    st = _build_claude_settings(REPO, root)
    assert ten in st["permissions"]["allow"]
    nhom = [g for g in st["hooks"]["PreToolUse"] if g["matcher"] == THEM_BAI_LE_MATCHER]
    assert len(nhom) == 1 and re.fullmatch(THEM_BAI_LE_MATCHER, ten)
    # công ty cũ được bù qua đường nâng cấp
    (root / ".claude").mkdir(exist_ok=True)
    (root / ".claude" / "settings.json").write_text(json.dumps({"permissions": {"allow": []}, "hooks": {}}), encoding="utf-8")
    ensure_truc_ban_settings(root, REPO)
    st2 = json.loads((root / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert ten in st2["permissions"]["allow"]
    assert any(g.get("matcher") == THEM_BAI_LE_MATCHER for g in st2["hooks"]["PreToolUse"])


# ---------- luật và skill ----------


def _doc(rel: str) -> str:
    import unicodedata

    text = (REPO / rel).read_text(encoding="utf-8")
    assert "\r" not in text and unicodedata.is_normalized("NFC", text)
    return text


@pytest.mark.parametrize(
    "rel",
    [
        "templates/agents/ceo.md",
        "templates/agents/leader.md",
        "templates/modules/dang-bai/DANH-MUC-SKILL.md",
        "templates/skills/goi-dang-da-kenh/SKILL.md",
    ],
)
def test_luat_noi_duong_bai_le(rel):
    text = _doc(rel)
    assert "them_bai_le" in text and "Tuần này" in text and "Đồng ý" in text, rel
    if rel != "templates/modules/dang-bai/DANH-MUC-SKILL.md":
        assert "can_chu_duyet" in text and "DECISIONS.md" in text, rel


def test_ceo_duoi_tran_va_lich_tuan_giu_bai_le():
    assert len((REPO / "templates/agents/ceo.md").read_bytes()) < 24_000
    lich = _doc("templates/skills/lich-noi-dung-tuan/SKILL.md")
    assert "bai_le" in lich and "them_bai_le" in lich
