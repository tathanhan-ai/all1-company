"""Gỡ, thay một bài đang hẹn ngay trong chat (bản 5.3.87).

All1 24/12/2026: chủ nhắn "Ổn, gỡ bản cũ", CEO tự chuyển bài cũ về bản nháp trên Facebook, sổ đăng vẫn ghi bài cũ đang
hẹn. Bài thay cùng giờ được đồng ý ba lần mà vòng hẹn giờ lặng lẽ bỏ qua, không ai biết vì sao."""
from __future__ import annotations

import datetime as dt
import json
from pathlib import Path
from typing import Any

import pytest
from fastapi.testclient import TestClient

from ai_office import bai_le, den_trang_thai, so_cho_chu, so_duyet, thong_bao, vong_tuan
from ai_office import lenh_chu as lc
from ai_office.bai_tuan import VN_TZ, content_hash, load_week, monday_of
from ai_office.dang_bai_cong_cu import dang_bai_ghi_so, dang_bai_go_kiem
from ai_office.viec_cho_chu import _thay_bai as viec_thay_bai
from ai_office.webapp.server import create_app

from test_120_lenh_chu import CEO, _ban_ghi, _go, _lam, _nha, _ra_lenh, ops  # noqa: F401 - fixture dùng chung

CU, MOI, KHAC = "-01", "-02", "-03"


class _QuaWeb:
    """Công cụ của CEO gọi thẳng máy chủ web thật, như ngoài đời."""

    def __init__(self, root: Path) -> None:
        self.app = create_app(office_root=root)
        self.tc = TestClient(self.app)
        self.goi: list[str] = []

    def post(self, path: str, body: dict[str, Any]) -> dict[str, Any]:
        self.goi.append(path)
        r = self.tc.post(path, json=body)
        assert r.status_code == 200, r.text
        return r.json()


@pytest.fixture()
def bay_gio() -> dt.datetime:
    return dt.datetime.now(VN_TZ)


@pytest.fixture()
def ma(ops, bay_gio) -> dict[str, str]:  # noqa: F811
    """Hai bài cùng 20:00 ngày kia: bài cũ đã hẹn trên Facebook, bài mới chờ chủ; thêm một bài giờ khác."""
    root = Path(ops.office_root)
    gio = (bay_gio + dt.timedelta(days=2)).replace(hour=20, minute=0, second=0, microsecond=0)
    tuan = monday_of(gio.date())
    lo = root / "campaigns" / f"tuan-{tuan.isoformat()}"
    ds = []
    for duoi, chu, luc in ((CU, "Bài cũ", gio), (MOI, "Bài mới", gio), (KHAC, "Bài khác", gio.replace(hour=11))):
        m = f"T{tuan:%m%d}{duoi}"
        anh = lo / m / "anh-1.jpg"
        anh.parent.mkdir(parents=True)
        anh.write_bytes(b"anh-" + m.encode())
        ds.append({
            "ma_bai": m, "gio_dang": luc.isoformat(), "loai": "anh-san-pham", "mau": "xanh", "vi_sao": "Chuyện thường ngày",
            "chu_thich": f"{chu}: mẹo giữ áo len bền.", "tep": [anh.relative_to(root).as_posix()], "co_ai": False,
            "co_nguoi_ai": False, "ma_phieu": "261212-03",
        })
    (lo / "lo-bai.json").write_text(json.dumps({"bai": ds}, ensure_ascii=False), encoding="utf-8")
    ma = {"cu": ds[0]["ma_bai"], "moi": ds[1]["ma_bai"], "khac": ds[2]["ma_bai"], "tuan": tuan.isoformat()}
    luc = bay_gio - dt.timedelta(hours=3)
    _dong_y(ops, ma["cu"], luc)
    so_duyet.ghi_dang(ops.conn, ma_bai=ma["cu"], ma_bam=_bam(ops, ma["cu"]), trang_thai="da_hen", gio_dang=gio.isoformat())
    return ma


@pytest.fixture()
def ky_thuat(monkeypatch) -> list[str]:
    tin: list[str] = []
    monkeypatch.setattr(thong_bao, "gui_chu", lambda *a, **k: True)
    monkeypatch.setattr(thong_bao, "gui_nguoi_cai_dat", lambda text, **k: (tin.append(text) or True))
    monkeypatch.setattr(den_trang_thai, "bridge_status", lambda conn: {"online": True, "seconds_since_seen": 5})
    return tin


def _bai(ops, ma_bai: str):  # noqa: F811
    root = Path(ops.office_root)
    return next(b for p in (root / "campaigns").glob("tuan-*") for b in load_week(root, dt.date.fromisoformat(p.name[5:])) if b.ma_bai == ma_bai)


def _bam(ops, ma_bai: str) -> str:  # noqa: F811
    return content_hash(Path(ops.office_root), _bai(ops, ma_bai))


def _dong_y(ops, ma_bai: str, luc: dt.datetime) -> None:  # noqa: F811
    so_duyet.record(ops.conn, ma_bai=ma_bai, ma_bam=_bam(ops, ma_bai), hanh_dong="dong_y", now=luc)


def _se_hen(ops, luc: dt.datetime) -> list[str]:  # noqa: F811
    return [m["ma_bai"] for _g, m in vong_tuan._bai_hen_gio(Path(ops.office_root), ops.conn, luc, {})]


def _lenh_dang_bai(ops) -> list[str]:  # noqa: F811
    return [r[0] for r in ops.conn.execute("SELECT noi_dung FROM danh_thuc WHERE vai = 'dang-bai' ORDER BY id")]


def _tin_ceo(ops) -> list[str]:  # noqa: F811
    return [r[0] for r in ops.conn.execute(
        "SELECT content_text FROM channel_outbox WHERE meta_json LIKE '%thay-bai%' ORDER BY id")]


def test_go_ban_cu_trong_chat_thi_bai_moi_vao_lich(ops, _nha, ma, bay_gio) -> None:  # noqa: F811
    root, web = Path(ops.office_root), _QuaWeb(Path(ops.office_root))
    _dong_y(ops, ma["moi"], bay_gio - dt.timedelta(hours=2))
    sau = bay_gio + dt.timedelta(minutes=30)
    assert _se_hen(ops, sau) == []  # bài mới đã được đồng ý mà không vào lượt: đúng ca hỏng trên all1

    _ban_ghi(_nha, _go("Ổn, gỡ bản cũ"))
    kq = lc.ghi_lenh_chu(ops, {
        "ma_phien": CEO, "trich": "Ổn, gỡ bản cũ", "can_dung": ["chrome"],
        "viec": f"Chuyển bài cũ {ma['cu']} về bản nháp để bài mới {ma['moi']} thay vào",
    })
    assert kq["ok"] and ma["cu"] in kq["nhac"] and 'loai="bac_bo"' in kq["nhac"] and ma["moi"] not in kq["nhac"]

    kq = _lam(ops, kq["ma_lenh"], "bac_bo", ma=ma["cu"], api=web)
    assert kq["ok"] and "bản nháp" in kq["ket_qua"], kq
    assert web.goi == [f"/api/v5/chu/bai/{ma['cu']}/go-khoi-lich"]
    dong = ops.conn.execute(
        "SELECT hanh_dong, nguon, ghi_chu FROM owner_approvals WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (ma["cu"],)).fetchone()
    assert tuple(dong[:2]) == ("bo", "theo-lenh") and "Ổn, gỡ bản cũ" in dong[2]
    (viec,) = _lenh_dang_bai(ops)
    assert ma["cu"] in viec and "Move to Drafts" in viec and "đã được chuyển từ trước" in viec
    assert _se_hen(ops, sau) == []  # Đăng bài chưa ghi sổ thì giờ đó vẫn có chủ

    assert dang_bai_go_kiem(root, ops.conn, ma["cu"])["duoc_go"] is True
    assert dang_bai_ghi_so(ops.conn, ma["cu"], _bam(ops, ma["cu"]), "go_khoi_lich", root=root)["ok"]
    assert _se_hen(ops, sau) == [ma["moi"]]  # đúng bài mới, không phải hẹn lại bài cũ


def test_duyet_bai_bi_giu_gio_thi_noi_ngay_vi_sao(ops, _nha, ma, bay_gio) -> None:  # noqa: F811
    web, lenh = _QuaWeb(Path(ops.office_root)), _ra_lenh(ops, _nha, "Đăng hai bài đúng lịch đi")
    kq = _lam(ops, lenh, "duyet", ma=ma["moi"], api=web)
    assert kq["ok"] and "Chưa vào lịch được" in kq["ket_qua"] and ma["cu"] in kq["ket_qua"]
    assert f'lam_theo_lenh(loai="bac_bo", ma="{ma["cu"]}")' in kq["buoc_tiep"]
    khac = _lam(ops, lenh, "duyet", ma=ma["khac"], api=web)
    assert khac["ok"] and "buoc_tiep" not in khac and "Chưa vào lịch" not in khac["ket_qua"]
    assert _lam(ops, lenh, "bac_bo", ma=ma["cu"], api=web)["ok"]
    lai = _lam(ops, lenh, "duyet", ma=ma["moi"], api=web)
    assert "đang được gỡ" in lai["ket_qua"] and "bac_bo" not in lai["buoc_tiep"]


def test_bo_bai_chua_hen_van_nhu_cu(ops, _nha, ma) -> None:  # noqa: F811
    web, lenh = _QuaWeb(Path(ops.office_root)), _ra_lenh(ops, _nha, "Bỏ bài đó đi")
    kq = _lam(ops, lenh, "bac_bo", ma=ma["khac"], api=web)
    assert kq["ket_qua"] == f"Đã bỏ bài {ma['khac']}." and web.goi == [f"/api/v5/chu/bai/{ma['khac']}"]
    assert _lenh_dang_bai(ops) == []


@pytest.mark.parametrize(("trich", "viec"), [
    ("Đăng luôn đi", "Đăng bài {moi} lên Trang đúng giờ đã hẹn"),
    ("Gỡ cái đó đi", "Gỡ dòng khuyến mãi trong mẫu tin nhanh của Trang"),
    ("Bỏ bài mới đi", "Bỏ bài {moi} khỏi lô tuần này"),
])
def test_lenh_khac_khong_bi_nhac_go(ops, _nha, ma, trich, viec) -> None:  # noqa: F811
    _ban_ghi(_nha, _go(trich))
    kq = lc.ghi_lenh_chu(ops, {"ma_phien": CEO, "trich": trich, "viec": viec.format(**ma)})
    assert kq["ok"] and "đang hẹn trên Facebook" not in kq["nhac"]


def _muc(ops, luc: dt.datetime) -> list[so_cho_chu.Muc]:  # noqa: F811
    return so_cho_chu.tu_web(viec_thay_bai(ops.conn, Path(ops.office_root), luc), [])


def test_chu_go_bai_cu_bang_so(ops, _nha, ma, bay_gio) -> None:  # noqa: F811
    web = _QuaWeb(Path(ops.office_root))
    assert _muc(ops, bay_gio) == []  # bài mới chưa được đồng ý thì chưa có gì phải hỏi
    _dong_y(ops, ma["moi"], bay_gio)
    ds = _muc(ops, bay_gio)
    assert [(m.loai, m.ma, m.ban) for m in ds] == [("thay_bai", ma["cu"], ma["moi"])]
    trang = so_cho_chu.trang(ops.conn, CEO, ds, 1, dt.datetime.now(dt.timezone.utc))
    assert trang["danh_sach"].startswith("1. Gỡ bài cũ để đăng bài mới: ") and "Bài mới: mẹo giữ áo len" in trang["danh_sach"]
    bo = _lam(ops, _ra_lenh(ops, _nha, "bỏ 1"), "bac_bo", so=[1], api=web)
    assert not bo["ok"] and ma["moi"] in bo["loi"] and web.goi == []
    kq = _lam(ops, _ra_lenh(ops, _nha, "duyệt 1"), "duyet", so=[1], api=web)
    assert kq["ok"] and f"máy tự hẹn bài {ma['moi']}" in kq["ket_qua"], kq
    assert len(_lenh_dang_bai(ops)) == 1 and _muc(ops, bay_gio) == []  # đang gỡ thì không hỏi lại
    so_cho_chu.trang(ops.conn, CEO, ds, 1, dt.datetime.now(dt.timezone.utc))
    assert "không còn đụng giờ" in _lam(ops, _ra_lenh(ops, _nha, "duyệt 1"), "duyet", so=[1], api=web)["loi"]


def test_nguoi_gac_bao_ceo_mot_lan(ops, ma, bay_gio, ky_thuat) -> None:  # noqa: F811
    root = Path(ops.office_root)

    def gac(luc: dt.datetime) -> list[str]:
        viec: list[str] = []
        vong_tuan._gac_thay_bai(root, ops.conn, luc, vong_tuan._doc(root), viec)
        return viec

    assert gac(bay_gio) == []
    _dong_y(ops, ma["moi"], bay_gio)
    assert gac(bay_gio + dt.timedelta(minutes=5)) == []  # vừa duyệt: CEO hay chủ có thể đang gỡ
    assert len(gac(bay_gio + dt.timedelta(minutes=20))) == 1 and gac(bay_gio + dt.timedelta(minutes=40)) == []
    (tin,) = _tin_ceo(ops)
    assert ma["moi"] in tin and ma["cu"] in tin and "hỏi chủ trước" in tin


def test_bao_go_ma_bai_con_trong_lich_thi_giao_lai_roi_bao(ops, ma, bay_gio, ky_thuat) -> None:  # noqa: F811
    root = Path(ops.office_root)
    so_duyet.record(ops.conn, ma_bai=ma["cu"], ma_bam=_bam(ops, ma["cu"]), hanh_dong="bo", now=bay_gio)

    def gac(phut: int) -> None:
        vong_tuan._gac_go_cham(root, ops.conn, bay_gio + dt.timedelta(minutes=phut), vong_tuan._doc(root), [])

    from ai_office.hang_viec import ensure_hang_viec_schema

    ensure_hang_viec_schema(ops.conn)
    gac(30)
    assert _lenh_dang_bai(ops) == []
    gac(61), gac(90)
    assert len(_lenh_dang_bai(ops)) == 1 and ky_thuat == []
    gac(125), gac(200), gac(400)
    assert len(_lenh_dang_bai(ops)) == 1 and len(ky_thuat) == 1 and f"chot {ma['cu']} --go-khoi-lich" in ky_thuat[0]


def test_ca_hai_viec_gac_deu_chay_trong_buoc_gac() -> None:
    ma_nguon = Path(vong_tuan.__file__).read_text(encoding="utf-8")
    than = ma_nguon[ma_nguon.index("def _gac(") :]
    assert '("thay-bai", _gac_thay_bai)' in than and '("go-cham", _gac_go_cham)' in than


def test_them_bai_trung_gio_bai_dang_hen_thi_bao_truoc(ops, ma, bay_gio, monkeypatch, tmp_path) -> None:  # noqa: F811
    root = Path(ops.office_root)
    anh = root / "thanh-pham" / "a.jpg"
    anh.parent.mkdir(parents=True)
    anh.write_bytes(b"anh")
    chung = dict(loai="anh-san-pham", chu_thich="Bài thay", tep_nguon=["thanh-pham/a.jpg"], vi_sao="thay bản cũ", co_ai=False, co_nguoi_ai=False)
    cu = _bai(ops, ma["cu"])
    kq = bai_le.them_bai_le(root, gio_dang=cu.gio_dang, ma_phieu="261212-04", conn=ops.conn, **chung)
    assert kq["ok"] and any(ma["cu"] in c and "bac_bo" in c for c in kq["canh_bao"]), kq
    khac = bai_le.them_bai_le(root, gio_dang=cu.gio_dang.replace(hour=15), ma_phieu="261212-05", conn=ops.conn, **chung)
    assert khac["ok"] and khac["canh_bao"] == []


def test_web_noi_bai_nao_dang_giu_gio(ops, ma, bay_gio) -> None:  # noqa: F811
    _dong_y(ops, ma["moi"], bay_gio)
    web = _QuaWeb(Path(ops.office_root))

    def doc() -> dict[str, Any]:
        return {b["ma_bai"]: b["bai_giu_gio"] for b in web.tc.get(f"/api/v5/chu/tuan-nay?tuan={ma['tuan']}").json()["bai"]}

    assert doc() == {ma["cu"]: None, ma["moi"]: {"ma_bai": ma["cu"], "dang_go": False}, ma["khac"]: None}
    assert web.tc.post(f"/api/v5/chu/bai/{ma['cu']}/go-khoi-lich").status_code == 200  # nút web gửi không kèm thân
    assert doc()[ma["moi"]] == {"ma_bai": ma["cu"], "dang_go": True}
