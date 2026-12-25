"""Dọn và tự soát trí nhớ mỗi đêm (docs/36 E10, E11)."""
from __future__ import annotations

import datetime as dt
import gzip
import json
from pathlib import Path

import pytest

from ai_office import loi_chu, tri_nho_dem as tnd
from ai_office.memory_store import OfficeMemoryStore

NAY = dt.datetime(2026, 12, 24, 3, 30, tzinfo=dt.timezone(dt.timedelta(hours=7)))
BANG = "# Sản phẩm\n\n| Tên | Giá |\n|---|---|\n"


@pytest.fixture
def kho(tmp_path: Path):
    s = OfficeMemoryStore(db_path=tmp_path / ".memory" / "office_brain.db", office_root=tmp_path, enable_neural=False)
    yield s
    s.close()


def _ban(kho, ngay: str, noi: str, *, duyet: bool = False, trang: str = "san-pham") -> int:
    return kho.remember(
        title=f"Wiki chuẩn: {trang}.md", content=noi, department="offer", category="canonical_wiki", subject_key=f"wiki:{trang}",
        valid_from=ngay, confidence_tier="VERIFIED" if duyet else "HYPOTHESIS", source_ref=f"wiki/{trang}.md",
    )["id"]


def _con(kho) -> list[int]:
    return [r[0] for r in kho.conn.execute("SELECT id FROM memories ORDER BY id")]


def _theo_ngay(kho, ngay: str) -> list[str]:
    return [r["content"] for r in kho.recall(query="bánh mây giá", as_of=ngay, limit=20)["results"]]


def test_moi_ngay_giu_ban_cuoi_va_ban_chu_duyet(kho, tmp_path) -> None:
    a = _ban(kho, "2026-12-10", BANG + "| Bánh mây | 40.000đ |")
    b = _ban(kho, "2026-12-10", BANG + "| Bánh mây | 41.000đ |", duyet=True)
    c = _ban(kho, "2026-12-10", BANG + "| Bánh mây | 42.000đ |")
    d = _ban(kho, "2026-12-10", BANG + "| Bánh mây | 43.000đ |")
    e = _ban(kho, "2026-12-12", BANG + "| Bánh mây | 43.000đ |")  # y hệt bản trước
    f = _ban(kho, "2026-12-15", BANG + "| Bánh mây | 45.000đ |")
    g = _ban(kho, "2026-12-23", BANG + "| Bánh mây | 46.000đ |")  # mới hôm qua, còn đang làm
    h = _ban(kho, "2026-12-23", BANG + "| Bánh mây | 47.000đ |")
    truoc = {n: _theo_ngay(kho, n) for n in ("2026-12-10", "2026-12-11", "2026-12-13", "2026-12-16", "2026-12-24")}
    rieng = kho.remember(title="Khách quen", content="Bánh mây giá quen", subject_key="khach-quen", category="fact", source_ref="x")["id"]

    assert tnd.gom_ban_cu(kho, NAY) == 3
    assert _con(kho) == [b, d, f, g, h, rieng]
    sau = {n: [x for x in _theo_ngay(kho, n) if "giá quen" not in x] for n in truoc}
    assert sau == truoc and "43.000đ" in sau["2026-12-13"][0]  # tra theo ngày vẫn ra như cũ, kể cả khoảng của bản đã gộp
    noi = kho.conn.execute("SELECT id, superseded_by FROM memories WHERE status = 'superseded'").fetchall()
    assert all(r[1] in _con(kho) for r in noi)

    cat = [json.loads(x) for x in gzip.open(tmp_path / tnd.THU_MUC_CU / "2026-12.jsonl.gz", "rt", encoding="utf-8")]
    assert sorted(x["id"] for x in cat) == [a, c, e] and cat[0]["content"].startswith("# Sản phẩm")
    assert tnd.gom_ban_cu(kho, NAY) == 0


def test_khong_cat_duoc_thi_khong_bo(kho, monkeypatch) -> None:
    for g in ("40.000đ", "41.000đ", "42.000đ"):
        _ban(kho, "2026-12-10", BANG + f"| Bánh mây | {g} |")
    monkeypatch.setattr(tnd, "_cat", lambda *a: (_ for _ in ()).throw(OSError("đầy ổ")))
    with pytest.raises(OSError):
        tnd.gom_ban_cu(kho, NAY)
    assert len(_con(kho)) == 3


def test_ban_soi_khong_chua_lich_su(kho, tmp_path) -> None:
    _ban(kho, "2026-12-10", BANG + "| Bánh mây | 40.000đ |")
    _ban(kho, "2026-12-11", BANG + "| Bánh mây | 45.000đ |")
    soi = tmp_path / "wiki" / "offer" / "wiki-san-pham.md"
    chu = soi.read_text(encoding="utf-8")
    assert "45.000đ" in chu and "40.000đ" not in chu and "Có 1 bản cũ" in chu
    soi.write_text(chu + "\n## Lịch sử đã thay thế / hết hạn\n- ~~40.000đ~~\n", encoding="utf-8")
    assert tnd.ve_lai_ban_soi(kho) == 1 and "40.000đ" not in soi.read_text(encoding="utf-8")
    assert tnd.ve_lai_ban_soi(kho) == 0


class _MoHinhGia:
    """Mọi câu cùng một véc-tơ: bản cũ nào cũng "gần" bằng bản đang dùng, như các bản của cùng một trang."""

    def embed_passages(self, ds):
        return [[1.0] + [0.0] * 383 for _ in ds]

    def embed_query(self, _):
        return [1.0] + [0.0] * 383


def test_tim_theo_nghia_khong_bi_ban_cu_chiem_cho(tmp_path) -> None:
    kho = OfficeMemoryStore(db_path=tmp_path / "k.db", office_root=tmp_path, embedder=_MoHinhGia())
    if not kho.vec_enabled:
        pytest.skip("máy này không nạp được sqlite-vec")
    try:
        for i in range(45):
            _ban(kho, "2026-12-10", BANG + f"| Bánh mây | {40 + i}.000đ |")
        kq = kho.recall(query="zzz")
        assert [r["status"] for r in kq["results"]] == ["active"]
        assert tnd.gom_ban_cu(kho, NAY) == 44
        kho._backfill_missing_vectors()
        assert kho.conn.execute("SELECT count(*) FROM memories_vec").fetchone()[0] == 1
    finally:
        kho.close()


# --- soát ---


def _trang(root: Path, ten: str, chu: str) -> None:
    p = root / "wiki" / ten
    p.parent.mkdir(exist_ok=True)
    p.write_text(chu, encoding="utf-8")


def test_soat_ra_bon_loai_sai(kho, tmp_path) -> None:
    loi_chu.ghi(
        kho, trich="phí giao bánh lấy 25k nhé", chu_noi="phí giao bánh lấy 25k nhé", chu_de="phí giao bánh", noi_dung="Phí giao bánh là 25.000đ.",
        nhom="gia_chinh_sach", tim_cu=["Phí giao 30.000đ"],
    )
    kho.remember(title="Dặn của khách sỉ", content="Khách sỉ muốn nhận hàng trước ngày 20 và cần…", subject_key="khach-si", source_ref="x")
    _trang(tmp_path, "san-pham.md", BANG + "| Bánh mây | 45.000đ |\n| Bánh gió | 30.000đ |\n\nPhí giao bánh: 30.000đ một đơn.\n")
    _trang(tmp_path, "faq-da-duyet.md", "| Món | Trả lời |\n|---|---|\n| Bánh mây | Dạ 40.000đ ạ |\n| Bánh gió | Dạ 30.000đ ạ |\n\nPhí giao 30.000đ.\n")
    (tmp_path / "CURRENT_RULES.md").write_text("# Quy tắc\n\n- Khách: `[Cập nhật từ wiki/khach-hang.md]`\n", encoding="utf-8")
    cau = dict(tnd.soat(kho.conn, tmp_path))
    dau = sorted(k.split(":")[0] for k in cau)
    assert dau == ["chu", "cu", "cut", "gia", "mau"], cau
    chu = "\n".join(cau.values())
    assert "“Bánh mây” có hai giá" in chu and "Bánh gió" not in chu and "wiki/faq-da-duyet.md:6" in chu


def test_kho_sach_thi_im_va_moi_cho_nhac_ba_dem(kho, tmp_path) -> None:
    _trang(tmp_path, "san-pham.md", BANG + "| Bánh mây | 45.000đ |\n")
    _trang(tmp_path, "faq-da-duyet.md", "| Bánh mây | Dạ 45.000đ, mua 2 cái 80.000đ ạ |\n")
    assert tnd.chay_dem(tmp_path, NAY)["can_sua"] == 0 and tnd.can_sua(tmp_path) == []
    _trang(tmp_path, "faq-da-duyet.md", "| Bánh mây | Dạ 40.000đ ạ |\n")
    for dem in range(4):
        tnd.chay_dem(tmp_path, NAY + dt.timedelta(days=dem))
        assert len(tnd.can_sua(tmp_path)) == (1 if dem < 3 else 0)
    _trang(tmp_path, "faq-da-duyet.md", "| Bánh mây | Dạ 45.000đ ạ |\n")
    tnd.chay_dem(tmp_path, NAY)
    _trang(tmp_path, "faq-da-duyet.md", "| Bánh mây | Dạ 40.000đ ạ |\n")
    tnd.chay_dem(tmp_path, NAY)
    assert len(tnd.can_sua(tmp_path)) == 1  # sửa xong rồi hỏng lại thì nhắc lại từ đầu
