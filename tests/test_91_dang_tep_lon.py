"""Đăng tệp gốc lớn hơn 9,5 MB qua Business Suite: chia phần, gắn từng phần, ghép trong trang, kiểm SHA-256 rồi gắn.

Chủ dự án bỏ trần 9,5 MB ngày 10/12/2026 (đăng bản gốc, không nén). Trần mới 300 MB mỗi tệp. Chốt an toàn giữ nguyên:
chỉ vai `dang-bai`, chỉ lượt đã duyệt, chỉ đoạn mã đã duyệt (cố định, hoặc đoạn ghép đúng mã băm của tệp trong lượt),
lỗi thì `deny`.
"""

from __future__ import annotations

import hashlib
import json
import os
import random
import shutil
import sqlite3
import subprocess
import time
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest

from ai_office import bai_tuan, luot_hen_gio, so_duyet
from ai_office import dang_bai_cong_cu as dbc
from ai_office.bai_tuan import VN_TZ, content_hash, load_week, validate
from ai_office.hooks.office_hook import _chrome_ly_do_cam_tep, handle_chrome_tool

REPO_ROOT = Path(__file__).resolve().parents[1]
TPL = REPO_ROOT / "templates"
SKILL = TPL / "modules" / "dang-bai" / "skills" / "hen-gio-business-suite" / "SKILL.md"
PRE = "mcp__claude-in-chrome__"
NOW = datetime(2026, 12, 14, 10, 0, tzinfo=VN_TZ)  # Thứ Hai
GIO_DANG = datetime(2026, 12, 17, 20, 5, tzinfo=VN_TZ)
TUAN = "campaigns/tuan-2026-12-14"
VIDEO_REL = f"{TUAN}/B1/final.mp4"
ANH_REL = f"{TUAN}/B2/anh.jpg"
CO_LON = 20_000_000  # 20 MB: 3 phần 9.000.000 + 9.000.000 + 2.000.000
CHU_THICH_AI = "Video mới của shop.\nVideo có sử dụng AI"

SO_PHIEN = (
    "# Sổ phiên\n\n## Đoạn chat đang dùng\n\n"
    "| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |\n"
    "|---|---|---|---|---|---|---|---|\n"
    "| Đăng bài | thư mục thương hiệu | `dang-bai` | local_d-1 | s-dang | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
    "| Social | thư mục thương hiệu | `social` | local_s-2 | s-social | sonnet | 2026-12-06 | ĐANG DÙNG |\n"
)

_DU_LIEU: dict[int, bytes] = {}


def _du_lieu(n: int, hat: int = 91) -> bytes:
    key = n * 1000 + hat
    if key not in _DU_LIEU:
        _DU_LIEU[key] = random.Random(hat).randbytes(n)
    return _DU_LIEU[key]


def _ghi(p: Path, data: bytes) -> Path:
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(data)
    return p


def _sha_tep(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def _bai(ma: str, tep: str, chu_thich: str = "Mẹo phối đồ mùa đông", co_ai: bool = False) -> dict:
    return {
        "ma_bai": ma, "gio_dang": GIO_DANG.isoformat(), "loai": "video-meo", "mau": "xanh", "vi_sao": "mẹo",
        "chu_thich": chu_thich, "tep": [tep], "co_ai": co_ai, "co_nguoi_ai": False, "ma_phieu": "P1",
    }


def _lo_bai(root: Path, bai: list[dict]) -> None:
    p = root / TUAN / "lo-bai.json"
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps({"tuan": "2026-12-14", "bai": bai}, ensure_ascii=False), encoding="utf-8")


@pytest.fixture()
def cong_ty(tmp_path: Path, monkeypatch: pytest.MonkeyPatch):
    monkeypatch.setattr(so_duyet, "bay_gio", lambda: NOW)
    root = tmp_path / "all1"
    (root / ".memory").mkdir(parents=True)
    (root / "ops").mkdir()
    (root / "ops" / "so-phien.md").write_text(SO_PHIEN, encoding="utf-8")
    _ghi(root / VIDEO_REL, _du_lieu(CO_LON))
    _ghi(root / ANH_REL, b"jpg-B2")
    _lo_bai(root, [_bai("B1", VIDEO_REL, CHU_THICH_AI, co_ai=True), _bai("B2", ANH_REL)])
    conn = sqlite3.connect(str(root / ".memory" / "office_brain.db"))
    so_duyet.ensure_so_duyet_schema(conn)
    yield root, conn
    conn.close()


def _hash(root: Path, ma: str) -> str:
    return content_hash(root, next(b for b in load_week(root, date(2026, 12, 14)) if b.ma_bai == ma))


def _san_sang(root: Path, conn: sqlite3.Connection, ma: tuple[str, ...] = ("B1", "B2"), *, duyet: bool = True) -> None:
    """Chủ đồng ý các bài `ma` (bản đang có trong lô) và mở lượt hẹn giờ gồm đúng các bài đó."""
    muc = []
    for b in load_week(root, date(2026, 12, 14)):
        if b.ma_bai not in ma:
            continue
        mb = content_hash(root, b)
        if duyet:
            so_duyet.record(conn, ma_bai=b.ma_bai, ma_bam=mb, hanh_dong="dong_y", now=NOW)
        muc.append({"ma_bai": b.ma_bai, "ma_bam": mb, "tep": [{"duong": r, "sha256": _sha_tep(root / r)} for r in b.tep]})
    conn.commit()
    luot_hen_gio.ghi_luot(root, loai="hen-gio", bai=muc, het_han=NOW + timedelta(hours=2))


def _goi(root: Path, tool: str, sid: str = "s-dang", **inp) -> dict:
    return handle_chrome_tool({"session_id": sid, "tool_name": PRE + tool, "tool_input": inp}, root, now=NOW)


def _quyet(out: dict) -> str:
    return out["hookSpecificOutput"]["permissionDecision"]


def _ly_do(out: dict) -> str:
    return out["hookSpecificOutput"]["permissionDecisionReason"]


def _up(root: Path, p: Path | str, sid: str = "s-dang") -> dict:
    return _goi(root, "file_upload", sid, paths=[str(p)], ref="ref_9")


def _js(root: Path, text, sid: str = "s-dang") -> dict:
    return _goi(root, "javascript_tool", sid, action="javascript_exec", text=text)


def _luot_cua(root: Path, conn: sqlite3.Connection) -> dict:
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    return {b["ma_bai"]: b for b in r["bai"]}


# ============================================================ hằng và bai_tuan


def test_hang_so_tran_moi() -> None:
    assert bai_tuan.TEP_GAN_THANG == 9_961_472
    assert bai_tuan.TEP_TOI_DA == 300 * 1024 * 1024
    assert bai_tuan.KICH_THUOC_PHAN == 9_000_000
    assert bai_tuan.KICH_THUOC_PHAN <= bai_tuan.TEP_GAN_THANG


def test_validate_tep_20mb_qua(cong_ty) -> None:
    root, _ = cong_ty
    b = next(b for b in load_week(root, date(2026, 12, 14)) if b.ma_bai == "B1")
    assert (root / VIDEO_REL).stat().st_size == CO_LON
    assert validate(root, b) == []
    assert bai_tuan.kiem_tinh(root, b) == []


def test_validate_tep_tren_300mb_bi_chan(cong_ty) -> None:
    root, _ = cong_ty
    with (root / VIDEO_REL).open("r+b") as f:
        f.truncate(bai_tuan.TEP_TOI_DA + 1)  # NTFS không ghi số 0 khi kéo dài: nhanh, không tốn RAM
    b = next(b for b in load_week(root, date(2026, 12, 14)) if b.ma_bai == "B1")
    loi = validate(root, b)
    assert any("quá lớn" in e and "300 MB" in e for e in loi), loi
    with (root / VIDEO_REL).open("r+b") as f:
        f.truncate(bai_tuan.TEP_TOI_DA)
    assert validate(root, b) == []


def test_tep_lon_duoi_khong_ghep_duoc_bi_chan(cong_ty) -> None:
    """Tệp lớn hơn 9,5 MB chỉ đăng được bằng đoạn ghép, mà đoạn ghép chỉ biết vài loại tệp: báo ngay từ lúc kiểm lô."""
    root, _ = cong_ty
    rel = f"{TUAN}/B1/final.mkv"
    _ghi(root / rel, _du_lieu(CO_LON))
    _lo_bai(root, [_bai("B1", rel)])
    b = load_week(root, date(2026, 12, 14))[0]
    loi = validate(root, b)
    assert any("mp4" in e and "9,5 MB" in e for e in loi), loi
    # Tệp nhỏ đuôi lạ vẫn gắn thẳng được như cũ.
    (root / rel).write_bytes(b"nho")
    assert validate(root, b) == []


def test_content_hash_khong_doi_khi_doc_tung_khoi(cong_ty) -> None:
    root, _ = cong_ty
    b = next(b for b in load_week(root, date(2026, 12, 14)) if b.ma_bai == "B1")
    h = hashlib.sha256()
    h.update(hashlib.sha256(b.chu_thich.encode("utf-8")).hexdigest().encode("ascii"))
    h.update(b"\ngio_dang:" + GIO_DANG.isoformat().encode("ascii"))
    h.update(b"\n" + _sha_tep(root / VIDEO_REL).encode("utf-8"))
    assert content_hash(root, b) == h.hexdigest()


# ============================================================ chia phần


def test_chia_20mb_dung_so_phan_dung_co_ghep_lai_dung_byte(cong_ty) -> None:
    from ai_office.dang_bai_phan import chia_phan

    root, _ = cong_ty
    goc = root / VIDEO_REL
    sha = _sha_tep(goc)
    phan = chia_phan(root, goc, sha)
    assert [p.name for p in phan] == ["phan-01-tren-03.bin", "phan-02-tren-03.bin", "phan-03-tren-03.bin"]
    assert all(p.parent == (root / ".memory" / "dang-bai" / "phan" / sha).resolve() for p in phan)
    assert [p.stat().st_size for p in phan] == [9_000_000, 9_000_000, 2_000_000]
    assert b"".join(p.read_bytes() for p in phan) == goc.read_bytes()
    # Không để lại thư mục tạm.
    assert sorted(x.name for x in (root / ".memory" / "dang-bai" / "phan").iterdir()) == [sha]


def test_chia_lai_thi_dung_lai_khong_chia_lai(cong_ty, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office import dang_bai_phan

    root, _ = cong_ty
    goc = root / VIDEO_REL
    sha = _sha_tep(goc)
    phan = dang_bai_phan.chia_phan(root, goc, sha)
    moc = [p.stat().st_mtime_ns for p in phan]

    def cam_chia(*a, **k):
        raise AssertionError("không được chia lại khi đã đủ phần")

    monkeypatch.setattr(dang_bai_phan, "_chia_vao_thu_muc_tam", cam_chia)
    assert dang_bai_phan.chia_phan(root, goc, sha) == phan
    assert [p.stat().st_mtime_ns for p in phan] == moc
    monkeypatch.undo()
    # Thiếu một phần hay sai cỡ: chia lại cả bộ.
    phan[1].unlink()
    assert [p.stat().st_size for p in dang_bai_phan.chia_phan(root, goc, sha)] == [9_000_000, 9_000_000, 2_000_000]
    with phan[2].open("ab") as f:
        f.write(b"x")
    lai = dang_bai_phan.chia_phan(root, goc, sha)
    assert b"".join(p.read_bytes() for p in lai) == goc.read_bytes()


def test_chia_tep_nho_khong_chia(cong_ty) -> None:
    from ai_office.dang_bai_phan import chia_phan

    root, _ = cong_ty
    nho = _ghi(root / f"{TUAN}/B3/vua.mp4", _du_lieu(bai_tuan.TEP_GAN_THANG))
    assert chia_phan(root, nho, _sha_tep(nho)) == []
    assert not (root / ".memory" / "dang-bai").exists()


def test_chia_sai_ma_bam_khong_de_lai_gi(cong_ty) -> None:
    from ai_office.dang_bai_phan import chia_phan

    root, _ = cong_ty
    with pytest.raises(ValueError):
        chia_phan(root, root / VIDEO_REL, "0" * 64)
    thu_muc = root / ".memory" / "dang-bai" / "phan"
    assert not thu_muc.exists() or list(thu_muc.iterdir()) == []
    with pytest.raises(ValueError):
        chia_phan(root, root / VIDEO_REL, "khong-phai-ma-bam")


def test_don_phan_cu_khong_thuoc_luot(cong_ty) -> None:
    from ai_office.dang_bai_phan import don_phan

    root, _ = cong_ty
    goc = root / ".memory" / "dang-bai" / "phan"
    cu = time.time() - 3 * 86400
    ten = {"giu_luot": "a" * 64, "cu_la": "b" * 64, "moi_la": "c" * 64, "tam_cu": "d" * 64 + ".1234.tmp", "khac": "ghi-chu"}
    for t in ten.values():
        (goc / t).mkdir(parents=True)
        (goc / t / "phan-01-tren-02.bin").write_bytes(b"x")
    for k in ("giu_luot", "cu_la", "tam_cu", "khac"):
        os.utime(goc / ten[k], (cu, cu))
    xoa = don_phan(root, {"a" * 64})
    assert sorted(xoa) == sorted([ten["cu_la"], ten["tam_cu"]])
    con = sorted(p.name for p in goc.iterdir())
    assert con == sorted([ten["giu_luot"], ten["moi_la"], ten["khac"]])
    assert don_phan(root / "khong-co", set()) == []


# ============================================================ dang_bai_luot


def test_luot_tra_tep_chi_tiet_co_phan_voi_tep_lon(cong_ty) -> None:
    from ai_office.chrome_ma_duyet import khuon_doan_ghep

    root, conn = cong_ty
    _san_sang(root, conn)
    bai = _luot_cua(root, conn)
    assert set(bai) == {"B1", "B2"}
    b1, b2 = bai["B1"], bai["B2"]
    video = (root / VIDEO_REL).resolve()
    sha = _sha_tep(video)
    # `tep` cũ giữ nguyên: danh sách đường dẫn tuyệt đối.
    assert b1["tep"] == [str(video)] and b1["loai"] == "thuoc_phim"
    (ct,) = b1["tep_chi_tiet"]
    assert ct["duong"] == str(video) and ct["sha256"] == sha and ct["co"] == CO_LON
    assert [Path(p).name for p in ct["phan"]] == ["phan-01-tren-03.bin", "phan-02-tren-03.bin", "phan-03-tren-03.bin"]
    assert all(Path(p).is_absolute() and Path(p).is_file() for p in ct["phan"])
    assert b"".join(Path(p).read_bytes() for p in ct["phan"]) == video.read_bytes()
    assert ct["doan_ghep"] == khuon_doan_ghep(sha, "mp4")
    (ct2,) = b2["tep_chi_tiet"]
    assert ct2 == {"duong": str((root / ANH_REL).resolve()), "sha256": _sha_tep(root / ANH_REL), "co": 6, "phan": [], "doan_ghep": None}


def test_luot_don_thu_muc_phan_cu(cong_ty) -> None:
    root, conn = cong_ty
    rac = root / ".memory" / "dang-bai" / "phan" / ("e" * 64)
    rac.mkdir(parents=True)
    (rac / "phan-01-tren-02.bin").write_bytes(b"x")
    cu = time.time() - 3 * 86400
    os.utime(rac, (cu, cu))
    _san_sang(root, conn)
    bai = _luot_cua(root, conn)
    assert not rac.exists()
    assert all(Path(p).is_file() for p in bai["B1"]["tep_chi_tiet"][0]["phan"])


def test_luot_bo_qua_tep_lon_doi_sau_khi_chia_khong_duoc(cong_ty, monkeypatch: pytest.MonkeyPatch) -> None:
    from ai_office import dang_bai_phan

    root, conn = cong_ty
    _san_sang(root, conn)

    def hong(*a, **k):
        raise OSError("đĩa đầy")

    monkeypatch.setattr(dang_bai_phan, "_chia_vao_thu_muc_tam", hong)
    r = dbc.dang_bai_luot(root, conn, now=NOW)
    assert [b["ma_bai"] for b in r["bai"]] == ["B2"]
    assert r["bo_qua"][0]["ma_bai"] == "B1" and "đĩa đầy" in r["bo_qua"][0]["ly_do"]


# ============================================================ hook file_upload: phần chia


def test_file_upload_phan_dung_duoc_phep(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    phan = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"]
    for p in phan:
        out = _up(root, p)
        assert _quyet(out) == "allow", (p, _ly_do(out))


def test_file_upload_phan_sua_mot_byte_bi_chan(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    phan = [Path(p) for p in _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"]]
    data = bytearray(phan[1].read_bytes())
    data[4_500_000] ^= 0x01
    phan[1].write_bytes(bytes(data))
    out = _up(root, phan[1])
    assert _quyet(out) == "deny" and "lát cắt" in _ly_do(out)
    assert _quyet(_up(root, phan[0])) == "allow"
    # Phần cắt ngắn đi (dù đúng là đầu của lát cắt) cũng bị chặn.
    phan[2].write_bytes(phan[2].read_bytes()[:-1])
    assert _quyet(_up(root, phan[2])) == "deny"


def test_file_upload_phan_cua_sha_khong_thuoc_luot_bi_chan(cong_ty) -> None:
    from ai_office.dang_bai_phan import chia_phan

    root, conn = cong_ty
    _san_sang(root, conn)
    la = _ghi(root / "campaigns" / "la.mp4", _du_lieu(CO_LON, hat=7))
    phan_la = chia_phan(root, la, _sha_tep(la))
    out = _up(root, phan_la[0])
    assert _quyet(out) == "deny" and "không thuộc tệp nào trong lượt" in _ly_do(out)
    # Phần của B1 đã chia sẵn, nhưng lượt mới chỉ có B2: chặn.
    phan_b1 = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"]
    _san_sang(root, conn, ("B2",))
    out = _up(root, phan_b1[0])
    assert _quyet(out) == "deny" and "không thuộc tệp nào trong lượt" in _ly_do(out)


def test_file_upload_phan_cua_bai_chua_duoc_chu_dong_y_bi_chan(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    p = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"][0]
    conn.execute("DELETE FROM owner_approvals")
    conn.commit()
    assert _quyet(_up(root, p)) == "deny"
    luot = luot_hen_gio.doc_luot(root, NOW)
    ly_do = _chrome_ly_do_cam_tep(root, luot, {"paths": [p], "ref": "r"}, NOW)
    assert ly_do and "không khớp bản chủ đã duyệt" in ly_do
    # Lượt giả mang mã băm đúng của tệp nhưng mã bài đã duyệt lại không khớp lô: chặn.
    so_duyet.record(conn, ma_bai="B1", ma_bam="ma-cu", hanh_dong="dong_y", now=NOW)
    conn.commit()
    tep = [{"duong": VIDEO_REL, "sha256": _sha_tep(root / VIDEO_REL)}]
    luot_hen_gio.ghi_luot(root, loai="hen-gio", bai=[{"ma_bai": "B1", "ma_bam": "ma-cu", "tep": tep}], het_han=NOW + timedelta(hours=2))
    ly_do = _chrome_ly_do_cam_tep(root, luot_hen_gio.doc_luot(root, NOW), {"paths": [p]}, NOW)
    assert ly_do and "không khớp bản chủ đã duyệt" in ly_do


def test_file_upload_phan_tep_goc_doi_bi_chan(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    p = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"][0]
    luot = luot_hen_gio.doc_luot(root, NOW)
    data = bytearray((root / VIDEO_REL).read_bytes())
    data[-1] ^= 0xFF  # đổi phần cuối của gốc; phần 1 vẫn đúng lát cắt
    (root / VIDEO_REL).write_bytes(bytes(data))
    ly_do = _chrome_ly_do_cam_tep(root, luot, {"paths": [p]}, NOW)
    assert ly_do and "mã băm" in ly_do
    assert _quyet(_up(root, p)) == "deny"


@pytest.mark.parametrize(
    "ten",
    ["phan-1-tren-03.bin", "phan-01-tren-3.bin", "phan-01-tren-03.bin.bak", "phan-01-tren-03.mp4", "khac.bin",
     "phan-01-of-03.bin", "x/phan-01-tren-03.bin", "phan-00-tren-03.bin"],
)
def test_file_upload_ten_phan_sai_mau_bi_chan(cong_ty, ten: str) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    p1 = Path(_luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"][0])
    sai = p1.parent / ten
    sai.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(p1, sai)
    assert _quyet(_up(root, sai)) == "deny", ten


def test_file_upload_phan_nn_lon_hon_mm_hoac_mm_sai_bi_chan(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    phan = [Path(p) for p in _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"]]
    nn_lon = phan[0].parent / "phan-04-tren-03.bin"
    shutil.copyfile(phan[2], nn_lon)
    out = _up(root, nn_lon)
    assert _quyet(out) == "deny" and "NN" in _ly_do(out)
    mm_sai = phan[0].parent / "phan-01-tren-04.bin"
    shutil.copyfile(phan[0], mm_sai)
    out = _up(root, mm_sai)
    assert _quyet(out) == "deny" and "MM" in _ly_do(out)
    # Đúng nội dung phần 3 nhưng gắn dưới tên phần 2: chặn.
    doi_cho = phan[0].parent / "phan-02-tren-03.bin"
    shutil.copyfile(phan[2], doi_cho)
    assert _quyet(_up(root, doi_cho)) == "deny"


def test_file_upload_gan_thang_tep_lon_bi_chan_voi_cau_moi(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    out = _up(root, (root / VIDEO_REL).resolve())
    assert _quyet(out) == "deny"
    assert "Tệp lớn hơn 9,5 MB: gắn bằng các phần mà dang_bai_luot trả về (mục phan)" in _ly_do(out)
    assert _quyet(_up(root, (root / ANH_REL).resolve())) == "allow"


def test_file_upload_phan_van_can_vai_dang_bai_va_luot(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    p = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["phan"][0]
    out = _up(root, p, sid="s-social")
    assert _quyet(out) == "deny" and "Chỉ vai Đăng bài" in _ly_do(out)
    (root / ".memory" / "luot-hen-gio.json").unlink()
    out = _up(root, p)
    assert _quyet(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


# ============================================================ đoạn mã: DOAN_NAP_PHAN và đoạn ghép


def test_doan_nap_phan_va_ma_da_duyet() -> None:
    from ai_office.chrome_ma_duyet import DOAN_AN_O, DOAN_CHAN, DOAN_DOC, DOAN_NAP_PHAN, MA_DA_DUYET, ma_bam_doan_ma

    assert MA_DA_DUYET == frozenset({ma_bam_doan_ma(x) for x in (DOAN_CHAN, DOAN_DOC, DOAN_NAP_PHAN, DOAN_AN_O)})
    for cum in ("vpai-phan-input", "window.__vpaiPhan = []", "'change'", "return 'ready'", "type = 'file'"):
        assert cum in DOAN_NAP_PHAN, cum


@pytest.mark.parametrize(
    "duoi,ten,loai",
    [("mp4", "video.mp4", "video/mp4"), ("mov", "video.mov", "video/quicktime"), ("jpg", "anh.jpg", "image/jpeg"),
     ("jpeg", "anh.jpeg", "image/jpeg"), ("png", "anh.png", "image/png"), ("webp", "anh.webp", "image/webp")],
)
def test_khuon_doan_ghep_va_nhan_dang(duoi: str, ten: str, loai: str) -> None:
    from ai_office.chrome_ma_duyet import doc_doan_ghep, khuon_doan_ghep

    sha = hashlib.sha256(duoi.encode()).hexdigest()
    text = khuon_doan_ghep(sha, duoi)
    assert f"'{sha}'" in text and f"'{ten}'" in text and f"'{loai}'" in text
    for cum in ("window.__vpaiPhan", "crypto.subtle.digest('SHA-256'", "'ma-bam-khac'", "'chua-bat-o-tep'",
                "window.__vpai", "new DataTransfer()", "new Event('input', { bubbles: true })",
                "new Event('change', { bubbles: true })", "ok: true, co: tep.size", "async"):
        assert cum in text, cum
    assert doc_doan_ghep(text) == (sha, duoi)
    assert doc_doan_ghep("\r\n".join(d + "  " for d in text.split("\n")) + "\n") == (sha, duoi)


def test_doc_doan_ghep_khong_nhan_doan_khac() -> None:
    from ai_office.chrome_ma_duyet import DOAN_CHAN, DOAN_NAP_PHAN, doc_doan_ghep, khuon_doan_ghep

    sha = "ab" * 32
    text = khuon_doan_ghep(sha, "mp4")
    assert doc_doan_ghep(text.replace("'ma-bam-khac'", "'ma-bam-khaC'")) is None
    assert doc_doan_ghep(text.replace("video/mp4", "video/quicktime")) is None
    assert doc_doan_ghep(text + "\nfetch('https://x.vn')") is None
    assert doc_doan_ghep(text.replace(sha, sha.upper())) is None
    for la in (DOAN_CHAN, DOAN_NAP_PHAN, "", "document.title", sha):
        assert doc_doan_ghep(la) is None
    with pytest.raises(ValueError):
        khuon_doan_ghep(sha, "mkv")
    with pytest.raises(ValueError):
        khuon_doan_ghep(sha.upper(), "mp4")
    with pytest.raises(ValueError):
        khuon_doan_ghep("x'; alert(1); '" + sha, "mp4")


# ============================================================ hook javascript_tool


def test_js_cho_doan_nap_phan(cong_ty) -> None:
    from ai_office.chrome_ma_duyet import DOAN_NAP_PHAN

    root, conn = cong_ty
    _san_sang(root, conn)
    assert _quyet(_js(root, DOAN_NAP_PHAN)) == "allow"
    out = _js(root, DOAN_NAP_PHAN.replace("vpai-phan-input", "vpai-phan-inpuT"))
    assert _quyet(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)
    assert _quyet(_js(root, DOAN_NAP_PHAN, sid="s-social")) == "deny"


def test_js_cho_doan_ghep_dung_sha_cua_luot(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    doan = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["doan_ghep"]
    assert _quyet(_js(root, doan)) == "allow"
    assert _quyet(_js(root, doan.replace("\n", "\r\n") + "\r\n")) == "allow"
    batch = {"actions": [{"name": "javascript_tool", "input": {"action": "javascript_exec", "text": doan}}]}
    assert _quyet(_goi(root, "browser_batch", **batch)) == "allow"


def test_js_chan_doan_ghep_sha_la(cong_ty) -> None:
    from ai_office.chrome_ma_duyet import khuon_doan_ghep

    root, conn = cong_ty
    _san_sang(root, conn)
    out = _js(root, khuon_doan_ghep("0" * 64, "mp4"))
    assert _quyet(out) == "deny" and "không thuộc tệp nào trong lượt" in _ly_do(out)
    # Đúng mã băm của tệp trong lượt nhưng sai đuôi: chặn.
    out = _js(root, khuon_doan_ghep(_sha_tep(root / VIDEO_REL), "mov"))
    assert _quyet(out) == "deny"
    # Lượt mới không còn B1: đoạn ghép cũ của B1 bị chặn.
    doan = khuon_doan_ghep(_sha_tep(root / VIDEO_REL), "mp4")
    assert _quyet(_js(root, doan)) == "allow"
    _san_sang(root, conn, ("B2",))
    assert _quyet(_js(root, doan)) == "deny"


def test_js_chan_doan_ghep_sua_mot_ky_tu(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    doan = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["doan_ghep"]
    for sua in (doan.replace("'chua-bat-o-tep'", "'chua-bat-o-teP'"), doan.replace("bubbles: true", "bubbles: !0", 1),
                doan[:-1] + ";fetch('/x')"):
        out = _js(root, sua)
        assert _quyet(out) == "deny" and "Đoạn mã này chưa được duyệt" in _ly_do(out)


def test_js_chan_doan_ma_khac_va_ngoai_luot(cong_ty) -> None:
    root, conn = cong_ty
    _san_sang(root, conn)
    doan = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]["doan_ghep"]
    for la in ("document.title", "window.__vpaiPhan", "(async () => { return 1; })()"):
        assert _quyet(_js(root, la)) == "deny", la
    assert _quyet(_js(root, doan, sid="s-social")) == "deny"
    conn.execute("DELETE FROM owner_approvals")
    conn.commit()
    assert _quyet(_js(root, doan)) == "deny"
    (root / ".memory" / "luot-hen-gio.json").unlink()
    out = _js(root, doan)
    assert _quyet(out) == "deny" and "chưa có lượt hẹn giờ đã duyệt" in _ly_do(out)


# ============================================================ chạy thật đoạn mã (node, Chromium của Playwright)


def _node() -> str | None:
    return shutil.which("node")


def test_doan_ma_moi_dung_cu_phap_js(tmp_path: Path) -> None:
    from ai_office.chrome_ma_duyet import DOAN_NAP_PHAN, khuon_doan_ghep

    node = _node()
    if node is None:
        pytest.skip("máy không có node")
    for ten, text in (("nap.js", DOAN_NAP_PHAN), ("ghep.js", khuon_doan_ghep("ab" * 32, "mp4"))):
        p = tmp_path / ten
        p.write_text(text + ";\n", encoding="utf-8")
        kq = subprocess.run([node, "--check", str(p)], capture_output=True, text=True, encoding="utf-8",
                            errors="replace", timeout=60)
        assert kq.returncode == 0, kq.stderr


def _playwright() -> Path | None:
    ung_vien = []
    if os.environ.get("VPAI_PLAYWRIGHT"):
        ung_vien.append(Path(os.environ["VPAI_PLAYWRIGHT"]))
    ung_vien.append(REPO_ROOT / "pixel-office" / "node_modules" / "playwright")
    try:
        chung = subprocess.run(["git", "rev-parse", "--git-common-dir"], cwd=REPO_ROOT, capture_output=True, text=True, timeout=10)
        if chung.returncode == 0 and chung.stdout.strip():
            ung_vien.append((REPO_ROOT / chung.stdout.strip()).resolve().parent / "pixel-office" / "node_modules" / "playwright")
    except (OSError, subprocess.SubprocessError):
        pass
    return next((p for p in ung_vien if (p / "package.json").is_file()), None)


def _chromium_co_san() -> str | None:
    """Chromium headless mà Playwright đã tải về máy (bản nào cũng được), khi bản đúng phiên bản Playwright chưa có."""
    goc = Path(os.environ.get("PLAYWRIGHT_BROWSERS_PATH") or Path(os.environ.get("LOCALAPPDATA", "")) / "ms-playwright")
    ds = sorted(goc.glob("chromium_headless_shell-*/chrome-headless-shell-*/chrome-headless-shell.exe"))
    ds += sorted(goc.glob("chromium-*/chrome-win*/chrome.exe"))
    return str(ds[-1]) if ds else None


_KICH_BAN_TRINH_DUYET = r"""
const fs = require('fs');
const http = require('http');
const { chromium } = require(process.argv[2]);
const cfg = JSON.parse(fs.readFileSync(process.argv[3], 'utf8'));
(async () => {
  // crypto.subtle chỉ có trong ngữ cảnh an toàn (https như Business Suite, hoặc localhost): dựng trang trên 127.0.0.1.
  const server = http.createServer((req, res) => {
    res.writeHead(200, { 'Content-Type': 'text/html; charset=utf-8' });
    res.end('<html><body><p>trinh soan</p></body></html>');
  });
  await new Promise((ok) => server.listen(0, '127.0.0.1', ok));
  const url = 'http://127.0.0.1:' + server.address().port + '/';
  let browser;
  try {
    browser = await chromium.launch();
  } catch (e) {
    if (!cfg.exe) throw e;
    browser = await chromium.launch({ executablePath: cfg.exe });
  }
  const out = {};
  try {
    const page = await browser.newPage();
    await page.goto(url);
    out.secure = await page.evaluate('window.isSecureContext');
    out.chan = await page.evaluate(cfg.chan);
    // Giống Business Suite: ô tệp ngoài DOM, gọi click() sau khi bấm "Add video"; trang nghe sự kiện change.
    await page.evaluate(() => {
      window.__nhan = [];
      const o = document.createElement('input');
      o.type = 'file';
      o.addEventListener('change', async () => {
        const f = o.files[0];
        const b = new Uint8Array(await crypto.subtle.digest('SHA-256', await f.arrayBuffer()));
        window.__nhan.push({ n: o.files.length, ten: f.name, co: f.size, loai: f.type,
          sha: Array.from(b, (x) => x.toString(16).padStart(2, '0')).join('') });
      });
      o.click();
    });
    const napVaGan = async (cacPhan) => {
      const r = await page.evaluate(cfg.nap);
      for (const p of cacPhan) await page.setInputFiles('input[aria-label="vpai-phan-input"]', p);
      return r;
    };
    out.nap = await napVaGan(cfg.phan);
    out.ok = await page.evaluate(cfg.ghep);
    await page.waitForFunction('window.__nhan.length === 1');
    out.nhan = await page.evaluate('window.__nhan');
    out.con_lai = await page.evaluate('window.__vpaiPhan.length');
    await napVaGan([cfg.phan[0], ...cfg.phan]);
    out.trung = await page.evaluate(cfg.ghep);
    await napVaGan(cfg.phan);
    out.sai_sha = await page.evaluate(cfg.ghep_sai);
    await napVaGan(cfg.phan.slice(0, -1));
    out.thieu = await page.evaluate(cfg.ghep);
    await napVaGan([cfg.phan[0], cfg.phan[2]]);
    out.hong_thu_tu = await page.evaluate(cfg.ghep);
    out.so_input = await page.evaluate('document.querySelectorAll("input[aria-label=\\"vpai-phan-input\\"]").length');
    const page2 = await browser.newPage();
    await page2.goto(url);
    await page2.evaluate(cfg.nap);
    for (const p of cfg.phan) await page2.setInputFiles('input[aria-label="vpai-phan-input"]', p);
    out.chua_bat = await page2.evaluate(cfg.ghep);
  } finally {
    await browser.close();
    server.close();
  }
  process.stdout.write(JSON.stringify(out));
})().catch((e) => { process.stderr.write(String(e && e.stack || e)); process.exit(1); });
"""


def test_doan_ghep_chay_that_trong_chromium(cong_ty, tmp_path: Path) -> None:
    """Chạy DOAN_CHAN, DOAN_NAP_PHAN và đoạn ghép trong Chromium thật (Playwright), gắn phần bằng setInputFiles
    (cùng cơ chế CDP với file_upload). Không có node hay Playwright thì bỏ qua (báo cáo ghi rõ đã chạy tới đâu)."""
    from ai_office.chrome_ma_duyet import DOAN_CHAN, DOAN_NAP_PHAN, khuon_doan_ghep

    node, pw = _node(), _playwright()
    if node is None or pw is None:
        pytest.skip("không có node hoặc Playwright")
    root, conn = cong_ty
    _san_sang(root, conn)
    ct = _luot_cua(root, conn)["B1"]["tep_chi_tiet"][0]
    cfg = {"chan": DOAN_CHAN, "nap": DOAN_NAP_PHAN, "ghep": ct["doan_ghep"], "phan": ct["phan"],
           "ghep_sai": khuon_doan_ghep("0" * 64, "mp4"), "exe": _chromium_co_san()}
    (tmp_path / "cfg.json").write_text(json.dumps(cfg), encoding="utf-8")
    (tmp_path / "chay.js").write_text(_KICH_BAN_TRINH_DUYET, encoding="utf-8")
    kq = subprocess.run([node, str(tmp_path / "chay.js"), str(pw), str(tmp_path / "cfg.json")],
                        capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=180)
    if kq.returncode != 0 and ("Executable doesn't exist" in kq.stderr or "browserType.launch" in kq.stderr):
        pytest.skip("Playwright chưa có trình duyệt: " + kq.stderr[:200])
    assert kq.returncode == 0, kq.stderr
    out = json.loads(kq.stdout)
    assert out["secure"] is True and out["chan"] == "installed" and out["nap"] == "ready"
    assert out["ok"] == {"ok": True, "co": CO_LON}
    assert out["nhan"] == [{"n": 1, "ten": "video.mp4", "co": CO_LON, "loai": "video/mp4", "sha": ct["sha256"]}]
    assert out["con_lai"] == 0
    assert out["trung"] == {"ok": True, "co": CO_LON}  # gắn lại một phần hai lần vẫn ghép đúng
    assert out["sai_sha"] == {"ok": False, "ly_do": "ma-bam-khac"}
    assert out["thieu"]["ok"] is False and out["thieu"]["ly_do"] in ("so-phan-khac", "thieu-phan")
    assert out["hong_thu_tu"]["ok"] is False
    assert out["so_input"] == 1
    assert out["chua_bat"] == {"ok": False, "ly_do": "chua-bat-o-tep"}


# ============================================================ skill, mô tả công cụ, khuôn


def test_skill_co_nhanh_tep_co_phan() -> None:
    from ai_office.chrome_ma_duyet import DOAN_NAP_PHAN

    t = SKILL.read_text(encoding="utf-8")
    assert "```js\n" + DOAN_NAP_PHAN + "\n```" in t
    for cum in ("tep_chi_tiet", "phan", "doan_ghep", "vpai-phan-input", "browser_batch", "ok:false",
                "mỗi phần một lần gọi riêng", "không tự gõ"):
        assert cum in t, cum
    assert "9,5 MB" in t  # tệp nhỏ vẫn gắn thẳng như cũ


def test_mo_ta_cong_cu_theo_luat_moi() -> None:
    from ai_office.mcp_server import MCP_TOOLS_V3

    mo_ta = {t["name"]: t["description"] for t in MCP_TOOLS_V3}
    assert "không quá 9,5 MB" not in mo_ta["dang_bai_kiem"] and "300 MB" in mo_ta["dang_bai_kiem"]
    for cum in ("tep_chi_tiet", "phan", "doan_ghep"):
        assert cum in mo_ta["dang_bai_luot"], cum


def test_khuon_san_xuat_khong_con_bat_ban_nen() -> None:
    flow = (TPL / "modules" / "san-xuat" / "skills" / "dung-video-flow" / "SKILL.md").read_text(encoding="utf-8")
    khung = (TPL / "modules" / "san-xuat" / "skills" / "dung-video-khung-doc" / "SKILL.md").read_text(encoding="utf-8")
    danh_muc = (TPL / "modules" / "san-xuat" / "DANH-MUC-SKILL.md").read_text(encoding="utf-8")
    agent = (TPL / "agents" / "san-xuat.md").read_text(encoding="utf-8")
    lich = (TPL / "skills" / "lich-noi-dung-tuan" / "SKILL.md").read_text(encoding="utf-8")
    for ten, t in (("flow", flow), ("khung", khung), ("danh_muc", danh_muc), ("agent", agent), ("lich", lich)):
        assert "9,5 MB" not in t, ten
    lo_tuan = khung.split("## Video cho lô bài tuần")[1].split("\n## ")[0]
    assert "final.mp4" in lo_tuan and "300 MB" in lo_tuan and "tuỳ chọn" in lo_tuan
    assert "`final.mp4`" in lich and "300 MB" in lich and "ban-dang.mp4" not in lich
    for t in (flow, khung, danh_muc, agent):
        assert "tuỳ chọn" in t


def test_lenh_vong_tuan_dung_ban_goc() -> None:
    from ai_office import vong_tuan

    lap = vong_tuan._text_lap_ke_hoach(date(2026, 12, 21))
    sx = vong_tuan._text_san_xuat(date(2026, 12, 21), {"T1221-02": ["campaigns/tuan-2026-12-21/T1221-02/final.mp4"]})
    assert "ban-dang.mp4" not in lap and "final.mp4" in lap
    assert "9,5 MB" not in sx and "300 MB" in sx and "final.mp4" in sx and "không nén" in sx


def test_huong_dan_van_hanh_bo_tran_9_5() -> None:
    doc = (REPO_ROOT / "docs" / "31-huong-dan-van-hanh-tung-buoc.md").read_text(encoding="utf-8")
    assert "bản đăng ≤ 9,5 MB" not in doc and "Tệp trên 9,5 MB" not in doc
    assert "300 MB" in doc
