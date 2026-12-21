"""Việc mở rộng của phòng quảng cáo (21/12/2026, ngang Ads Agent): sửa tên/giờ, nhân bản, lưu trữ, xoá, đổi đối
tượng nhắm, đổi nội dung, dựng trọn một chiến dịch mới.

Nội dung việc nằm ở cột `cau_hinh` (JSON) của đề nghị. Mọi đề nghị vẫn đi qua `luat.quyet` và `thuc_hien`: ghi sổ
trước khi gọi, kết quả không rõ thì không bao giờ gửi lại. Riêng dựng chiến dịch là nhiều bước (chiến dịch → nhóm →
quảng cáo); mã từng phần nằm ở `tien_trinh`, bước chưa rõ kết quả thì tìm lại theo tên trước khi tạo lại.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from typing import Any

from . import bao_ve
from .nen_tang.chung import LoiNenTang

LOAI_MO_RONG = ("sua", "sao_chep", "luu_tru", "xoa", "doi_nham", "doi_noi_dung", "tao_day_du")
_SUA_DUOC = ("name", "start_time", "end_time")
_SAU_DUOC = ("deep", "tien_to", "hau_to", "cha_moi", "cho_phep_thieu_nham")
_DA_XONG = ("da_lam", "huy", "tu_choi", "het_han", "loi", "chay_thu")
_CHAN_GUI_LAI = ("da_gui", "khong_ro", "xong")


def _luc(now: datetime) -> str:
    return now.isoformat(timespec="seconds")


def _chuan(x: Any) -> Any:
    return json.loads(json.dumps(x, ensure_ascii=False, sort_keys=True))


def kiem(conn: sqlite3.Connection, tai_khoan: str, doi_tuong: str | None, loai: str, cau_hinh: object) -> dict:
    """Kiểm và chuẩn hoá `cau_hinh` của một việc mở rộng. Sai thì ValueError, lời tiếng Việt."""
    from .nen_tang import meta_tao

    if loai not in LOAI_MO_RONG:
        raise ValueError(f"Em chưa làm được loại việc \"{loai}\".")
    c = cau_hinh if isinstance(cau_hinh, dict) else {}
    if loai == "sua":
        thay = c.get("thay")
        if not isinstance(thay, dict) or not thay:
            raise ValueError("Việc sửa cần `thay`: tên (name), giờ bắt đầu (start_time) hoặc giờ kết thúc (end_time).")
        la = sorted(set(thay) - set(_SUA_DUOC))
        if la:
            raise ValueError(
                f"Không sửa được {', '.join(la)} bằng việc này. Ngân sách và giá thầu đi bằng loai ngan_sach, gia_thau."
            )
        return {"thay": _chuan(thay)}
    if loai == "sao_chep":
        sau = c.get("sau") if isinstance(c.get("sau"), dict) else {}
        la = sorted(set(sau) - set(_SAU_DUOC))
        if la:
            raise ValueError(f"Tuỳ chọn nhân bản lạ: {', '.join(la)}.")
        return {"sau": _chuan(sau)}
    if loai in ("luu_tru", "xoa"):
        return {}
    if loai == "doi_nham":
        nham = c.get("nham")
        if not isinstance(nham, dict) or not nham:
            raise ValueError("Việc đổi đối tượng cần `nham` (targeting của Meta).")
        return {"nham": _chuan(nham), "gop": bool(c.get("gop", True))}
    if loai == "doi_noi_dung":
        nd = c.get("noi_dung")
        if not isinstance(nd, dict) or not nd:
            raise ValueError("Việc đổi nội dung cần `noi_dung`.")
        _can_trang(conn, tai_khoan)
        return {"noi_dung": _chuan(nd)}
    # tao_day_du
    for phan in ("chien_dich", "nhom", "quang_cao"):
        if not isinstance(c.get(phan), dict):
            raise ValueError(f"Dựng chiến dịch mới cần đủ ba phần chien_dich, nhom, quang_cao (thiếu {phan}).")
    _can_trang(conn, tai_khoan)
    cd = meta_tao.kiem_chien_dich(c["chien_dich"])
    nhom = meta_tao.kiem_nhom(c["nhom"], cd["objective"])
    qc = meta_tao.kiem_quang_cao(c["quang_cao"])
    if any(k in cd or k in nhom for k in ("lifetime_budget",)):
        raise ValueError("Giai đoạn này chiến dịch mới chỉ dùng ngân sách ngày, chưa dùng ngân sách trọn đời.")
    ngay = cd.get("daily_budget") or nhom.get("daily_budget")
    if not isinstance(ngay, int) or ngay <= 0:
        raise ValueError("Chiến dịch mới cần ngân sách ngày (daily_budget) ở chiến dịch hoặc ở nhóm.")
    return {"chien_dich": _chuan(cd), "nhom": _chuan(nhom), "quang_cao": _chuan(qc), "ngan_sach_ngay": ngay}


def _can_trang(conn: sqlite3.Connection, tai_khoan: str) -> str:
    h = conn.execute("SELECT trang_id FROM qc_tai_khoan WHERE ma = ?", (tai_khoan,)).fetchone()
    if h is None or not h[0]:
        raise ValueError("Tài khoản chưa chọn Trang đứng tên quảng cáo; chủ chọn ở thẻ cài đặt quảng cáo.")
    return str(h[0])


def mo_ta(conn: sqlite3.Connection, loai: str, doi_tuong: str, cau_hinh: dict, tien_te: str) -> str:
    from . import tien

    h = conn.execute("SELECT ten, cap FROM qc_doi_tuong WHERE ma = ?", (doi_tuong,)).fetchone()
    ten = f'"{h[0] or doi_tuong}"' if h else f'"{doi_tuong}"'
    if loai == "sua":
        nhan = {"name": "tên", "start_time": "giờ bắt đầu", "end_time": "giờ kết thúc"}
        return f"sửa {ten}: " + "; ".join(f"{nhan.get(k, k)} thành {v}" for k, v in cau_hinh.get("thay", {}).items())
    if loai == "sao_chep":
        sau = cau_hinh.get("sau", {})
        kieu = "cả nhóm và quảng cáo bên dưới" if sau.get("deep") else "chỉ riêng mục này"
        return f"nhân bản {ten} ({kieu}), bản sao để tắt"
    if loai == "luu_tru":
        return f"lưu trữ {ten} (ẩn khỏi danh sách, không chạy nữa)"
    if loai == "xoa":
        return f"xoá hẳn {ten}, không hoàn tác được"
    if loai == "doi_nham":
        n = cau_hinh.get("nham", {})
        dia = n.get("geo_locations") or {}
        noi = ", ".join(dia.get("countries") or []) or "giữ nguyên nơi"
        tuoi = f"{n.get('age_min', '?')}–{n.get('age_max', '?')} tuổi" if "age_min" in n or "age_max" in n else ""
        so_thich = len(n.get("interests") or n.get("flexible_spec") or [])
        return f"đổi đối tượng của {ten}: {noi}" + (f", {tuoi}" if tuoi else "") + (
            f", {so_thich} nhóm sở thích" if so_thich else "")
    if loai == "doi_noi_dung":
        nd = cau_hinh.get("noi_dung", {})
        loi = nd.get("message") or (nd.get("creative") or {}).get("message") or ""
        return f"đổi nội dung quảng cáo {ten}" + (f': "{loi}"' if loi else "")
    cd, qc = cau_hinh.get("chien_dich", {}), cau_hinh.get("quang_cao", {})
    loi = qc.get("message") or (qc.get("creative") or {}).get("message") or ""
    return (
        f'dựng chiến dịch mới "{cd.get("name", "")}" (mục tiêu {cd.get("objective", "")}), '
        f"{tien.viet(int(cau_hinh.get('ngan_sach_ngay') or 0), tien_te)} mỗi ngày, dựng xong để tắt"
        + (f'. Nội dung: "{loi}"' if loi else "")
    )


def _ten_duy_nhat(ten: str, ma: str) -> str:
    """Tên kèm mã đề nghị: lần gửi không rõ kết quả thì tìm lại đúng thứ đã tạo, không tạo trùng."""
    return f"{ten} [{ma}]"[:250]


def _tim_hoac_tao(conn: sqlite3.Connection, m: Any, ma: str, tt: dict, buoc: str, cap: str, tai_khoan: str,
                  ten: str, tao: Any) -> str:
    if tt.get(buoc):
        return str(tt[buoc])
    if tt.get(f"dang_{buoc}"):
        tim = m.tim_theo_ten(tai_khoan, cap, ten)
        if tim:
            tt[buoc] = tim
            _luu(conn, ma, tt)
            return tim
    tt[f"dang_{buoc}"] = True
    _luu(conn, ma, tt)
    moi = tao()
    tt[buoc] = moi
    _luu(conn, ma, tt)
    return moi


def _luu(conn: sqlite3.Connection, ma: str, tt: dict) -> None:
    conn.execute("UPDATE qc_de_nghi SET tien_trinh = ? WHERE ma = ?", (json.dumps(tt, ensure_ascii=False), ma))
    conn.commit()


def _gui(conn: sqlite3.Connection, m: Any, ma: str, tai_khoan: str, doi_tuong: str, loai: str, c: dict,
         tien_te: str, tt: dict) -> str:
    """Gửi việc lên nền tảng. Trả lời kết luận để ghi vào đề nghị."""
    from .nen_tang import meta_sua, meta_tao

    cap = (conn.execute("SELECT cap FROM qc_doi_tuong WHERE ma = ?", (doi_tuong,)).fetchone() or [None])[0]
    if loai == "sua":
        meta_sua.sua_truong(m, doi_tuong, cap, c["thay"], tien_te)
        if "name" in c["thay"]:
            conn.execute("UPDATE qc_doi_tuong SET ten = ? WHERE ma = ?", (c["thay"]["name"], doi_tuong))
        return "Đã sửa xong."
    if loai == "sao_chep":
        kq = meta_sua.sao_chep(m, tai_khoan, doi_tuong, cap, sau=c.get("sau", {}))
        moi = str(kq.get("ma_moi") or "")
        if moi:
            try:
                d = m.mot_doi_tuong(moi)
                conn.execute(
                    "INSERT OR REPLACE INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, "
                    "gia_thau, quan_ly, luc_doc, ngan_sach_tron_doi) VALUES (?, ?, ?, ?, ?, ?, ?, ?, 1, NULL, ?)",
                    (d.ma, tai_khoan, d.cap, d.cha, d.ten, d.trang_thai, d.ngan_sach_ngay, d.gia_thau,
                     d.ngan_sach_tron_doi),
                )
            except LoiNenTang:
                pass  # vòng thu số sau sẽ đọc bản sao vào sổ
        return f"Đã nhân bản, bản sao {moi} đang tắt." if moi else "Đã nhân bản, bản sao đang tắt."
    if loai == "luu_tru":
        meta_sua.luu_tru(m, doi_tuong)
        conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'ARCHIVED' WHERE ma = ?", (doi_tuong,))
        return "Đã lưu trữ."
    if loai == "xoa":
        meta_sua.xoa(m, doi_tuong)
        conn.execute("UPDATE qc_doi_tuong SET trang_thai = 'KHONG_CON' WHERE ma = ?", (doi_tuong,))
        return "Đã xoá."
    trang = _can_trang(conn, tai_khoan)
    if loai == "doi_nham":
        meta_tao.doi_nham(m, doi_tuong, c["nham"], gop=bool(c.get("gop", True)))
        return "Đã đổi đối tượng nhắm."
    if loai == "doi_noi_dung":
        mau = meta_tao.doi_noi_dung(m, tai_khoan, doi_tuong, c["noi_dung"], trang)
        return f"Đã đổi nội dung (mẫu mới {mau})."
    # tao_day_du: chiến dịch → nhóm → quảng cáo, mọi thứ để tắt.
    cd, nhom, qc = dict(c["chien_dich"]), dict(c["nhom"]), dict(c["quang_cao"])
    cd["name"] = _ten_duy_nhat(str(cd.get("name") or "Chiến dịch"), ma)
    nhom["name"] = _ten_duy_nhat(str(nhom.get("name") or "Nhóm"), ma)
    qc["name"] = _ten_duy_nhat(str(qc.get("name") or "Quảng cáo"), ma)
    ma_cd = _tim_hoac_tao(conn, m, ma, tt, "chien_dich", "chien_dich", tai_khoan, cd["name"],
                          lambda: meta_tao.tao_chien_dich(m, tai_khoan, cd, tien_te))
    ma_nhom = _tim_hoac_tao(conn, m, ma, tt, "nhom", "nhom", tai_khoan, nhom["name"],
                            lambda: meta_tao.tao_nhom(m, tai_khoan, ma_cd, nhom, cd["objective"], tien_te))
    ma_qc = _tim_hoac_tao(conn, m, ma, tt, "quang_cao", "quang_cao", tai_khoan, qc["name"],
                          lambda: meta_tao.tao_quang_cao(m, tai_khoan, ma_nhom, qc, trang)[0])
    for ma_dt in (ma_cd, ma_nhom, ma_qc):
        try:
            d = m.mot_doi_tuong(ma_dt)
        except LoiNenTang:
            continue
        conn.execute(
            "INSERT OR REPLACE INTO qc_doi_tuong (ma, tai_khoan, cap, cha, ten, trang_thai, ngan_sach_ngay, gia_thau, "
            "quan_ly, luc_doc, ngan_sach_tron_doi) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, NULL, ?)",
            (d.ma, tai_khoan, d.cap, d.cha, d.ten, d.trang_thai, d.ngan_sach_ngay, d.gia_thau,
             1 if ma_dt == ma_cd else 0, d.ngan_sach_tron_doi),
        )
    return f"Đã dựng chiến dịch {ma_cd}, nhóm {ma_nhom}, quảng cáo {ma_qc}; tất cả đang tắt."


def thuc_hien_viec(conn: sqlite3.Connection, m: Any, ma: str, *, nguon: str, now: datetime) -> str:
    """Thực hiện một việc mở rộng. Trả trạng thái đề nghị sau lần gọi. Không bao giờ gửi một việc hai lần."""
    from .thuc_hien import _dat_de_nghi, _dat_so, _ghi_so, _khong_con, _tam, _trang_thai, bao_nguoi_cai_dat

    h = conn.execute(
        "SELECT tai_khoan, doi_tuong, loai, tien_te, trang_thai, cau_hinh, tien_trinh FROM qc_de_nghi WHERE ma = ?",
        (ma,),
    ).fetchone()
    if h is None:
        raise KeyError(ma)
    tai_khoan, doi_tuong, loai, tien_te, trang_thai, cau_hinh, tien_trinh = h
    if trang_thai in _DA_XONG:
        return trang_thai
    if conn.execute(
        f"SELECT 1 FROM qc_so_thao_tac WHERE de_nghi = ? AND trang_thai IN ({','.join('?' * len(_CHAN_GUI_LAI))}) "
        "LIMIT 1", (ma, *_CHAN_GUI_LAI)).fetchone():
        return trang_thai
    c = json.loads(cau_hinh or "{}")
    tt = json.loads(tien_trinh or "{}")
    so_id = _ghi_so(conn, (ma, tai_khoan, doi_tuong, loai, None, None), nguon, now)
    if loai != "tao_day_du":
        try:
            m.mot_doi_tuong(doi_tuong)
        except LoiNenTang as e:
            if e.loai == "khong_tim_thay":
                _khong_con(conn, doi_tuong)
                _dat_so(conn, so_id, "loi", "không tìm thấy đối tượng", now)
                _dat_de_nghi(conn, ma, "huy", "Không còn thấy đối tượng này trên nền tảng.")
                return "huy"
            return _tam(conn, so_id, ma, e, tai_khoan, now)
    _dat_so(conn, so_id, "da_gui", None, now)
    bao_ve.sau_khi_ghi(conn, tai_khoan, now)
    conn.commit()
    try:
        ket_luan = _gui(conn, m, ma, tai_khoan, doi_tuong, loai, c, tien_te or "", tt)
    except LoiNenTang as e:
        if e.loai == "mang":
            _dat_so(conn, so_id, "khong_ro", "mất kết nối khi đang gửi", now)
            bao_nguoi_cai_dat(conn, 0, f"Đề nghị quảng cáo {ma} đã gửi mà chưa rõ kết quả, cần xem trên Ads Manager.",
                              now)
            return _trang_thai(conn, ma)
        if e.loai == "khong_tim_thay":
            _khong_con(conn, doi_tuong)
            _dat_so(conn, so_id, "loi", "không tìm thấy đối tượng", now)
            _dat_de_nghi(conn, ma, "huy", "Không còn thấy đối tượng này trên nền tảng.")
            return "huy"
        if e.loai == "tu_choi":
            _dat_so(conn, so_id, "loi", "nền tảng từ chối lệnh", now)
            _dat_de_nghi(conn, ma, "loi", f"Nền tảng từ chối: {str(e)[:300]}")
            return "loi"
        return _tam(conn, so_id, ma, e, tai_khoan, now)
    except ValueError as e:
        _dat_so(conn, so_id, "loi", "đầu vào sai", now)
        _dat_de_nghi(conn, ma, "loi", str(e)[:300])
        return "loi"
    _dat_so(conn, so_id, "xong", None, now)
    _dat_de_nghi(conn, ma, "da_lam", ket_luan)
    return "da_lam"
