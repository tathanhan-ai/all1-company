from __future__ import annotations

import json
import unicodedata
from datetime import date, datetime, timezone
from pathlib import Path

from ai_office.bai_tuan import (
    VN_TZ,
    BaiDang,
    content_hash,
    gio_bang_chu,
    load_week,
    monday_of,
    validate,
)
from ai_office.rui_ro import ep_mau, tu_rui_ro


def test_gio_bang_chu():
    assert gio_bang_chu(datetime(2026, 12, 17, 20, 0, tzinfo=VN_TZ)) == "Thứ Năm, 8 giờ tối"
    assert gio_bang_chu(datetime(2026, 12, 14, 11, 30, tzinfo=VN_TZ)) == "Thứ Hai, 11 giờ 30 trưa"
    assert gio_bang_chu(datetime(2026, 12, 20, 20, 0, tzinfo=VN_TZ)) == "Chủ nhật, 8 giờ tối"
    assert gio_bang_chu(datetime(2026, 12, 17, 13, 0, tzinfo=timezone.utc)) == "Thứ Năm, 8 giờ tối"
    # naive = giờ VN
    assert gio_bang_chu(datetime(2026, 12, 17, 20, 0)) == "Thứ Năm, 8 giờ tối"


def test_gio_bang_chu_khung_gio():
    def g(h, m=0):
        return gio_bang_chu(datetime(2026, 12, 15, h, m, tzinfo=VN_TZ))

    assert g(5) == "Thứ Ba, 5 giờ sáng"
    assert g(10) == "Thứ Ba, 10 giờ sáng"
    assert g(12) == "Thứ Ba, 12 giờ trưa"
    assert g(13) == "Thứ Ba, 1 giờ chiều"
    assert g(17, 15) == "Thứ Ba, 5 giờ 15 chiều"
    assert g(18) == "Thứ Ba, 6 giờ tối"
    assert g(22) == "Thứ Ba, 10 giờ tối"
    assert g(23) == "Thứ Ba, 11 giờ đêm"
    assert g(0) == "Thứ Ba, 12 giờ đêm"
    assert g(4) == "Thứ Ba, 4 giờ đêm"


def test_monday_of():
    assert monday_of(date(2026, 12, 17)) == date(2026, 12, 14)
    assert monday_of(date(2026, 12, 14)) == date(2026, 12, 14)
    assert monday_of(date(2026, 12, 20)) == date(2026, 12, 14)


def test_red_words_force_red():
    assert ep_mau("Giảm 20% hôm nay", "xanh", False) == "do"
    assert ep_mau("Áo ấm cho bé 3 tuổi", "vang", False) == "do"
    assert ep_mau("Mẹo phối đồ mùa đông", "xanh", False) == "xanh"
    assert ep_mau("Mẹo phối đồ mùa đông", "xanh", True) == "do"
    assert tu_rui_ro("Giá chỉ 199k, cam kết hoàn tiền") == ["giá", "cam kết"]
    assert tu_rui_ro("Mẹo phối đồ mùa đông") == []


def test_ep_mau_fail_closed_and_keeps_ai_colour():
    assert ep_mau("Mẹo hay", "", False) == "do"
    assert ep_mau("Mẹo hay", "tím", False) == "do"
    assert ep_mau("Mẹo hay", "vang", False) == "vang"
    assert ep_mau("Mẹo hay", "do", False) == "do"


def test_tu_rui_ro_matching_rules():
    assert tu_rui_ro("Sản phẩm số 1, MIỄN PHÍ giao hàng") == ["số 1", "miễn phí"]
    assert tu_rui_ro("Tốt NHẤT") == ["nhất"]
    assert tu_rui_ro("giảm 5%") == ["giảm", "%"]
    assert tu_rui_ro("giá giá GIÁ") == ["giá"]
    assert tu_rui_ro("Phòng bệnh, giữ sức khoẻ và sức khỏe") == ["bệnh", "sức khoẻ", "sức khỏe"]
    assert tu_rui_ro("Bé ngoan") == ["bé"]
    # chữ cái liền kề chặn khớp
    assert tu_rui_ro("bébé") == []
    assert tu_rui_ro("nhấtt") == []
    assert tu_rui_ro("giáo viên") == []
    # chữ số liền kề không chặn khớp
    assert tu_rui_ro("Giá199k") == ["giá"]
    assert tu_rui_ro("giảm20") == ["giảm"]
    assert tu_rui_ro("bé3tuổi") == ["bé"]
    assert tu_rui_ro("khuyến mại 2/9") == ["khuyến mại"]
    assert tu_rui_ro("khuyến mãi 2/9") == ["khuyến mãi"]
    # NFC / NFD đều khớp
    assert tu_rui_ro(unicodedata.normalize("NFD", "Giá rẻ")) == ["giá"]


def _make_week(tmp_path: Path) -> Path:
    root = tmp_path
    tuan = root / "campaigns" / "tuan-2026-12-15"
    for ma in ("T1215-01", "T1215-02"):
        (tuan / ma).mkdir(parents=True)
        (tuan / ma / "anh-1.jpg").write_bytes(b"jpg-" + ma.encode())
    data = {
        "tuan": "2026-12-15",
        "bai": [
            {
                "ma_bai": "T1215-01", "gio_dang": "2026-12-15T11:30:00+07:00",
                "loai": "anh-san-pham", "mau": "xanh", "vi_sao": "mẹo",
                "chu_thich": "Mẹo phối đồ mùa đông",
                "tep": ["campaigns/tuan-2026-12-15/T1215-01/anh-1.jpg"],
                "co_ai": False, "co_nguoi_ai": False, "ma_phieu": "261212-03",
            },
            {
                "ma_bai": "T1215-02", "gio_dang": "2026-12-16T20:00:00+07:00",
                "loai": "anh-san-pham", "mau": "xanh", "vi_sao": "ưu đãi",
                "chu_thich": "Giảm 20% hôm nay",
                "tep": ["campaigns/tuan-2026-12-15/T1215-02/anh-1.jpg"],
                "co_ai": False, "co_nguoi_ai": False, "ma_phieu": "261212-03",
            },
        ],
    }
    (tuan / "lo-bai.json").write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    return root


def test_load_week_missing_file(tmp_path):
    assert load_week(tmp_path, date(2026, 12, 14)) == []


def test_load_week_orders_red_first_and_hash_changes_with_caption(tmp_path):
    root = _make_week(tmp_path)
    bai = load_week(root, date(2026, 12, 15))
    assert [b.ma_bai for b in bai] == ["T1215-02", "T1215-01"]
    assert bai[0].mau == "do"  # ép đỏ dù AI ghi xanh
    assert bai[1].mau == "xanh"
    assert isinstance(bai[0], BaiDang)
    assert bai[1].gio_dang == datetime(2026, 12, 15, 11, 30, tzinfo=VN_TZ)

    b1 = bai[1]
    h1 = content_hash(root, b1)
    assert h1 == content_hash(root, b1)
    b1.chu_thich = "Mẹo phối đồ mùa hè"
    assert content_hash(root, b1) != h1
    assert validate(root, bai[0]) == []


def test_load_week_same_colour_sorted_by_time(tmp_path):
    root = _make_week(tmp_path)
    p = root / "campaigns" / "tuan-2026-12-15" / "lo-bai.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["bai"][0]["chu_thich"] = "Giá tốt"
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    bai = load_week(root, date(2026, 12, 15))
    assert [b.ma_bai for b in bai] == ["T1215-01", "T1215-02"]


def test_load_week_strict_flags(tmp_path):
    root = _make_week(tmp_path)
    p = root / "campaigns" / "tuan-2026-12-15" / "lo-bai.json"
    d = json.loads(p.read_text(encoding="utf-8"))
    d["bai"][0].update(co_ai="false", co_nguoi_ai="maybe")
    d["bai"][1].update(co_ai="Có", co_nguoi_ai="không")
    p.write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
    bai = {b.ma_bai: b for b in load_week(root, date(2026, 12, 15))}
    a = bai["T1215-01"]
    assert a.co_ai is False
    assert a.co_nguoi_ai is True
    assert a.mau == "do"  # co_nguoi_ai mơ hồ -> đóng, ép đỏ
    b = bai["T1215-02"]
    assert b.co_ai is True
    assert b.co_nguoi_ai is False


def test_hash_covers_post_time_normalised_to_vn(tmp_path):
    from datetime import timedelta, timezone

    root = _make_week(tmp_path)
    b = load_week(root, date(2026, 12, 15))[1]
    h = content_hash(root, b)
    gio = b.gio_dang
    # Cùng thời điểm, viết theo UTC hay không kèm múi (coi là giờ VN): cùng mã.
    b.gio_dang = gio.astimezone(timezone.utc)
    assert content_hash(root, b) == h
    b.gio_dang = gio.replace(tzinfo=None)
    assert content_hash(root, b) == h
    # Dời giờ đăng sau khi duyệt: bản mới, chủ phải đồng ý lại.
    b.gio_dang = gio + timedelta(minutes=30)
    assert content_hash(root, b) != h


def test_hash_changes_with_file_bytes_and_missing_file_marker(tmp_path):
    root = _make_week(tmp_path)
    b = load_week(root, date(2026, 12, 15))[1]
    h = content_hash(root, b)
    (root / b.tep[0]).write_bytes(b"khac")
    assert content_hash(root, b) != h
    (root / b.tep[0]).unlink()
    h_missing = content_hash(root, b)  # không ném lỗi
    assert h_missing != h
    assert validate(root, b) == [f"Thiếu tệp {b.tep[0]}"]


def _bai(**kw) -> BaiDang:
    base = dict(
        ma_bai="X", gio_dang=datetime(2026, 12, 15, 11, 30, tzinfo=VN_TZ), loai="anh",
        mau="xanh", vi_sao="", chu_thich="ok", tep=[], co_ai=False, co_nguoi_ai=False,
        ma_phieu="",
    )
    base.update(kw)
    return BaiDang(**base)


def test_validate_outside_root_and_absolute(tmp_path):
    root = tmp_path / "congty"
    root.mkdir()
    (tmp_path / "ngoai.jpg").write_bytes(b"x")
    errs = validate(root, _bai(tep=["../ngoai.jpg"]))
    assert errs == ["Tệp nằm ngoài thư mục công ty: ../ngoai.jpg"]
    abs_path = str(tmp_path / "ngoai.jpg")
    errs = validate(root, _bai(tep=[abs_path]))
    assert errs == [f"Tệp nằm ngoài thư mục công ty: {abs_path}"]


def test_validate_other_problems(tmp_path):
    errs = validate(tmp_path, _bai(mau="tím", chu_thich="  ",
                                   gio_dang=datetime(2026, 12, 15, 11, 30)))
    assert len(errs) == 3
    assert any("màu" in e.lower() for e in errs)
    assert any("chú thích" in e.lower() for e in errs)
    assert any("múi giờ" in e.lower() for e in errs)
    assert validate(tmp_path, _bai()) == []
