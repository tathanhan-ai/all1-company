"""Đưa văn phòng dựng riêng vào sổ công ty chuẩn, quyết định cũ thành trí nhớ (docs/36 mục 8)."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path

import pytest
from test_120_lenh_chu import CEO, _nha, _ra_lenh, ops  # noqa: F401
from test_122_nhieu_cong_ty import _tao_cong_ty
from test_126_so_cho_chu import MayChu

from ai_office import cli, lenh_chu, loi_chu, nhan_cong_ty as nhan, nhieu_cong_ty as nct, quyet_dinh_cu, tri_nho_dem
from ai_office import workspace_manager as wm

ENGINE = Path(__file__).resolve().parents[1]


@pytest.fixture
def may(tmp_path: Path, monkeypatch):
    monkeypatch.setenv("AI_OFFICE_HOME", str(tmp_path / "nha-may"))
    for k in nhan._BIEN_DIA_CHI:
        monkeypatch.delenv(k, raising=False)
    a, b = _tao_cong_ty(tmp_path, "cty-a"), _tao_cong_ty(tmp_path, "cty-b")
    wm._write_json_atomic(wm._registry_file_path(), {
        "engine_root": str(ENGINE), "active_company": "cty-a",
        "companies": {"cty-a": {"slug": "cty-a", "display_name": "A", "workspace_path": str(a), "status": "active"}},
    })
    (b / ".claude").mkdir()
    (b / ".mcp.json").write_text(json.dumps({"mcpServers": {
        "ai-office-memory": {"command": "python", "args": ["D:/tu-dung/mcp/office_memory_mcp.py"],
                             "env": {"AI_OFFICE_ROOT": str(b), "AI_OFFICE_CORE_URL": "http://127.0.0.1:8081", "RIENG": "1"}},
        "kho-rieng": {"command": "x"},
    }}), encoding="utf-8")
    (b / ".claude" / "settings.json").write_text(json.dumps({
        "env": {"AI_OFFICE_CORE_URL": "http://127.0.0.1:8081", "KHAC": "giữ"}, "permissions": {"allow": ["Bash(git status)"]},
    }), encoding="utf-8")
    return a, b


def test_nhan_giu_du_lieu_va_noi_lai_phan_mem(may) -> None:
    _, b = may
    import sqlite3

    k = sqlite3.connect(b / ".memory" / "office_brain.db")
    k.execute("UPDATE office_roster SET active = 1 WHERE slug = 'sale-cskh'")
    k.commit()
    k.close()
    thu = nhan.nhan(b, ENGINE, cong="8081,3101", thu=True)
    assert thu["vai_dang_bat"] == ["sale-cskh"] and "cty-b" not in wm._load_registry()["companies"]

    kq = nhan.nhan(b, ENGINE, cong="8081,3101", ten="Shop B")
    ct, trong_so = nct.cua_thu_muc(b)
    assert trong_so and ct is not None and (ct.cong_core, ct.cong_web, ct.chinh) == (8081, 3101, False)
    assert nct.dia_chi_may_chu(b) == "http://127.0.0.1:8081"
    assert wm._load_registry()["active_company"] == "cty-a"  # công ty chính không đổi

    cty = json.loads((b / "company.json").read_text(encoding="utf-8"))
    assert cty["display_name"] == "Shop B" and cty["enabled_modules"] == ["sale-cskh"] and Path(cty["engine_root"]) == ENGINE
    mcp = json.loads((b / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]
    env = mcp["ai-office-memory"]["env"]
    assert "kho-rieng" in mcp and env["RIENG"] == "1" and "AI_OFFICE_CORE_URL" not in env
    assert Path(mcp["ai-office-memory"]["args"][0]) == ENGINE / "mcp" / "office_memory_mcp.py"
    cd = json.loads((b / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert cd["env"]["KHAC"] == "giữ" and "AI_OFFICE_CORE_URL" not in cd["env"]
    assert "Bash(git status)" in cd["permissions"]["allow"] and "UserPromptSubmit" in cd["hooks"]
    cu = json.loads((Path(kq["ban_giu"]) / ".claude" / "settings.json").read_text(encoding="utf-8"))
    assert cu["env"]["AI_OFFICE_CORE_URL"].endswith(":8081")
    with pytest.raises(ValueError, match="đã có trong sổ máy"):
        nhan.nhan(b, ENGINE)


def test_tu_choi_khi_trung_ma_trung_cong_hay_khong_phai_van_phong(may, tmp_path) -> None:
    a, b = may
    (b / "company.json").write_text(json.dumps({"slug": "cty-a"}), encoding="utf-8")
    with pytest.raises(ValueError, match="phải khác mã"):
        nhan.nhan(b, ENGINE)
    with pytest.raises(ValueError, match="nhận hai số"):
        nhan.nhan(b, ENGINE, ma="cty-b", cong="8080,3100")
    assert nhan.nhan(b, ENGINE, ma="cty-b", cong="8081,3101")["slug"] == "cty-b"
    c = _tao_cong_ty(tmp_path, "cty-c")
    with pytest.raises(ValueError, match="đã ghi cho công ty cty-b"):
        nhan.nhan(c, ENGINE, cong="8081,3105")
    assert nhan.nhan(c, ENGINE)["cong"]["core"] != 8081  # không nêu cổng thì máy chọn cổng trống
    (tmp_path / "trong").mkdir()
    with pytest.raises(ValueError, match="không phải thư mục"):
        nhan.nhan(tmp_path / "trong", ENGINE)
    (c / ".mcp.json").write_text("{hỏng", encoding="utf-8")
    wm._write_json_atomic(wm._registry_file_path(), {"engine_root": None, "active_company": None, "companies": {}})
    with pytest.raises(ValueError, match="hỏng"):
        nhan.nhan(c, ENGINE)
    assert (c / ".mcp.json").read_text(encoding="utf-8") == "{hỏng"


def test_chon_cong_ty_giu_all1_chat(may, capsys) -> None:
    _, b = may
    nhan.nhan(b, ENGINE, cong="8081,3101")
    assert nct.chu_ket_noi_all1_chat(b, "abc-123") == "A"  # mặc định là của công ty chính
    assert cli.main(["giu-all1-chat", "--ma-ket-noi", "mcp__abc-123__crm_inbox_list", "--cong-ty", "cty-b"]) == 0
    assert json.loads(capsys.readouterr().out)["ma_ket_noi"] == "abc-123"
    assert nct.chu_ket_noi_all1_chat(b, "abc-123") is None and nct.chu_ket_noi_all1_chat(may[0], "abc-123")
    assert cli.main(["giu-all1-chat", "--ma-ket-noi", "abc-123", "--cong-ty", "la"]) == 1
    assert cli.main(["nhan-cong-ty", "--path", str(b)]) == 1 and "đã có trong sổ máy" in capsys.readouterr().out


# --- quyết định cũ thành trí nhớ ---


def _tep(ops, ten: str, chu: str) -> str:
    p = Path(ops.office_root) / "quyet-dinh" / ten
    p.parent.mkdir(exist_ok=True)
    p.write_text(chu, encoding="utf-8")
    return f"quyet-dinh/{ten}"


def _dua(ops, tep: str, **kw):
    return loi_chu.chay_cong_cu(ops, {"ma_phien": CEO, "tu_tep": tep, **kw})


def test_quyet_dinh_cu_cho_chu_xac_nhan_roi_moi_thanh_tri_nho(ops, _nha) -> None:
    ten = _tep(ops, "2026-12-10-ten-tiem.md", "# Tên tiệm\n\nChủ chọn: xưng Mây Bakery. Phí giao 25.000đ.\n")
    phi = "Phí giao bánh là 25.000đ một đơn."
    may = _tep(ops, "261211-tu-quyet.md", "AI tự quyết: dùng ảnh nền xanh.\n")
    root = Path(ops.office_root)
    assert quyet_dinh_cu.con_lai(ops.conn, root) == [ten, may]
    assert any("Còn 2 tệp trong quyet-dinh/" in c for _, c in tri_nho_dem.soat(ops.conn, root))

    assert not _dua(ops, ten, chu_de="phí giao bánh", noi_dung="Phí giao bánh là 30.000đ một đơn.")["ok"]  # số không có trong tệp
    assert not _dua(ops, "quyet-dinh/../company.json", chu_de="gì đó", noi_dung="Một điều dài hơn mười chữ.")["ok"]
    assert _dua(ops, ten, chu_de="tên tiệm khi nhắn khách", noi_dung="Nhắn khách thì xưng Mây Bakery.", nhom="xung_ho_giong")["ok"]
    assert _dua(ops, ten, chu_de="phí giao bánh", noi_dung=phi, nhom="gia_chinh_sach")["ok"]
    assert _dua(ops, may, khong_can=True)["ok"] and quyet_dinh_cu.con_lai(ops.conn, root) == []
    assert loi_chu.dang_hieu_luc(ops.conn) == []  # chủ chưa xác nhận thì chưa phải trí nhớ đã duyệt

    web = MayChu()
    kq = lenh_chu.xem_viec_cho_chu(ops, {"ma_phien": CEO}, api=web)
    assert kq["tong"] == 2 and "1. Xác nhận điều đã chốt: tên tiệm khi nhắn khách: Nhắn khách thì xưng Mây Bakery. (ngày 10/12)" in kq["danh_sach"]
    ma = _ra_lenh(ops, _nha, "duyệt 1, bỏ 2")
    for loai, so in (("duyet", 1), ("bac_bo", 2)):
        assert lenh_chu.lam_theo_lenh(ops, {"ma_phien": CEO, "ma_lenh": ma, "loai": loai, "so": [so]}, api=web)["ok"]
    con = loi_chu.dang_hieu_luc(ops.conn)
    assert [(r["noi_dung"], str(r["luc"])[:10], r["da_doc_lai"]) for r in con] == [("Nhắn khách thì xưng Mây Bakery.", "2026-12-10", 1)]
    nho = ops.store.recall(query="tên tiệm khi nhắn khách", verified_only=True)["results"]
    assert nho and nho[0]["valid_from"] == "2026-12-10" and "đồng ý khi CEO đọc lại" in nho[0]["content"]
    assert lenh_chu.xem_viec_cho_chu(ops, {"ma_phien": CEO}, api=web)["tong"] == 0
    assert quyet_dinh_cu.con_lai(ops.conn, root) == []  # tệp máy vừa sinh ra không bị coi là tệp cũ


def test_dieu_cu_khong_de_len_dieu_chu_moi_chot(ops) -> None:
    tep = _tep(ops, "2026-12-10-phi-giao.md", "Phí giao 30.000đ.\n")
    moi = "Mọi đơn bánh được miễn phí giao."
    cho = _dua(ops, tep, chu_de="phí giao bánh", noi_dung="Phí giao bánh là 30.000đ.", nhom="gia_chinh_sach")
    assert cho["ok"]
    loi_chu.ghi(ops.store, trich="miễn phí giao", chu_noi="miễn phí giao", chu_de="phí giao bánh", noi_dung=moi, nhom="gia_chinh_sach",
                now=dt.datetime(2026, 12, 20, tzinfo=dt.timezone.utc))
    assert "điều mới hơn" in quyet_dinh_cu.quyet(ops.store, quyet_dinh_cu.cho_chu(ops.conn)[0][0], True)
    assert [r["noi_dung"] for r in loi_chu.dang_hieu_luc(ops.conn)] == [moi]
    kq = _dua(ops, tep, chu_de="phí giao bánh", noi_dung="Phí giao bánh là 30.000đ.")
    assert not kq["ok"] and "mới hơn" in kq["loi"]
