"""Lệnh cho người cài đặt phòng quảng cáo: `python -m ai_office.quang_cao <lệnh> --cong-ty <slug> ...`.

Mã 0 là thành công, mã 2 là đầu vào sai (lời giải thích ở stderr). Mã truy cập chỉ nhập bằng `getpass`
(không hiện khi gõ), không bao giờ in ra, ghi vào sổ hay vào log.
"""

from __future__ import annotations

import argparse
import getpass
import sqlite3
import sys
from datetime import datetime
from pathlib import Path

from ai_office.so_duyet import bay_gio, ensure_so_duyet_schema
from ai_office.workspace_manager import list_registered_companies

from . import cap, khoa, luat, may, so, tien
from .nen_tang.chung import LoiNenTang
from .nen_tang.meta import META_OFFSET, Meta

VAI_META = "facebook-ads"
LOAI_KET_QUA = ("tin_nhan", "don_hang", "khach_tiem_nang")


class _Loi(Exception):
    """Đầu vào sai: in lời giải thích rồi thoát mã 2."""


class _Parser(argparse.ArgumentParser):
    def error(self, message: str) -> None:  # type: ignore[override]
        self.print_usage(sys.stderr)
        self.exit(2, f"Lỗi: {message}\n")


def _so_nguyen_duong(chuoi: str) -> int:
    try:
        n = int(chuoi)
    except ValueError:
        raise argparse.ArgumentTypeError("phải là số nguyên") from None
    if n <= 0:
        raise argparse.ArgumentTypeError("phải lớn hơn 0")
    return n


def _dung_parser() -> argparse.ArgumentParser:
    p = _Parser(prog="python -m ai_office.quang_cao", description="Lệnh cài đặt phòng quảng cáo.")
    sub = p.add_subparsers(dest="lenh", required=True, parser_class=_Parser)

    def moi(ten: str, tro_giup: str, *, cong_ty: bool = True) -> argparse.ArgumentParser:
        s = sub.add_parser(ten, help=tro_giup, description=tro_giup)
        if cong_ty:
            s.add_argument("--cong-ty", required=True, metavar="SLUG", help="mã công ty (slug) đã đăng ký trên máy")
        return s

    s = moi("ket-noi", "Nối một tài khoản nền tảng quảng cáo (mã truy cập nhập ẩn, không in ra).")
    s.add_argument("--nen-tang", required=True, help="nền tảng; giai đoạn này chỉ có: meta")
    s.add_argument("--ten", required=True, help="tên gọi của kết nối")

    s = moi("tai-khoan", "Xem danh sách tài khoản quảng cáo; bật hoặc tắt để máy quản lý.")
    s.add_argument("--bat", action="append", default=[], metavar="MA", help="bật tài khoản (nhắc lại được)")
    s.add_argument("--tat", action="append", default=[], metavar="MA", help="tắt tài khoản (nhắc lại được)")

    s = moi("giao", "Giao cho văn phòng quản lý chiến dịch của một tài khoản.")
    s.add_argument("--tai-khoan", required=True, metavar="MA")
    nhom = s.add_mutually_exclusive_group(required=True)
    nhom.add_argument("--tat-ca", action="store_true", help="giao mọi thứ trong tài khoản")
    nhom.add_argument("--chien-dich", action="append", metavar="MA", help="giao một chiến dịch (nhắc lại được)")

    s = moi("tran", "Đặt trần chi tiền: trần ngày (cầu chì mềm) và trần cứng.")
    s.add_argument("--tien-te", required=True, help="mã tiền tệ, ví dụ VND")
    s.add_argument("--tran-ngay", required=True, type=_so_nguyen_duong, help="trần chi mỗi ngày (đơn vị nhỏ nhất)")
    s.add_argument("--tran-cung", type=_so_nguyen_duong, help="trần cứng; bỏ trống thì bằng trần ngày")

    s = moi("muc-tieu", "Đặt loại kết quả và giá mục tiêu của một tài khoản.")
    s.add_argument("--tai-khoan", required=True, metavar="MA")
    s.add_argument("--loai", required=True, choices=LOAI_KET_QUA)
    s.add_argument("--gia", required=True, type=_so_nguyen_duong, help="giá mục tiêu mỗi kết quả")

    s = moi("trang", "Chọn Trang Facebook đứng tên quảng cáo mới của một tài khoản; không có --trang thì liệt kê.")
    s.add_argument("--tai-khoan", required=True, metavar="MA")
    s.add_argument("--trang", metavar="MA", help="mã Trang (lấy từ danh sách lệnh này in ra)")

    s = moi("chay", "Chạy máy quảng cáo (một bản duy nhất trên máy).", cong_ty=False)
    s.add_argument("--mot-vong", action="store_true", help="chạy đúng một vòng (có thu số liệu) rồi thoát")

    moi("trang-thai", "Xem kết nối, tài khoản, trần, cấp từng vai và số đề nghị đang chờ.")
    return p


def _in(*dong: str) -> None:
    print("\n".join(dong))


def _mo_cong_ty(slug: str) -> sqlite3.Connection:
    cong_ty = (list_registered_companies().get("companies") or {}).get(slug)
    if not isinstance(cong_ty, dict) or not cong_ty.get("workspace_path"):
        raise _Loi(f"Không thấy công ty \"{slug}\" trên máy này.")
    duong = Path(str(cong_ty["workspace_path"])) / ".memory" / "office_brain.db"
    if not duong.is_file():
        raise _Loi(f"Công ty \"{slug}\" chưa có sổ dữ liệu ({duong}).")
    conn = sqlite3.connect(duong, timeout=30)
    so.ensure_schema(conn)
    ensure_so_duyet_schema(conn)
    conn.commit()
    return conn


def _tai_khoan_co(conn: sqlite3.Connection, ma: str) -> None:
    if conn.execute("SELECT 1 FROM qc_tai_khoan WHERE ma = ?", (ma,)).fetchone() is None:
        raise _Loi(f"Không thấy tài khoản quảng cáo {ma}. Xem danh sách bằng lệnh tai-khoan.")


def _che(chuoi: str, token: str) -> str:
    return chuoi.replace(token, "***") if token else chuoi


def _canh_bao_mui_gio(ma: str, lech: object) -> str | None:
    """Dòng nhắc khi tài khoản không theo giờ Việt Nam (+7); chưa rõ múi (NULL) thì máy dùng +7, không nhắc."""
    if not isinstance(lech, (int, float)) or isinstance(lech, bool) or lech == 7:
        return None
    return (f"  Lưu ý: tài khoản {ma} tính ngày theo múi giờ UTC{lech:+g}, không phải giờ Việt Nam (UTC+7): "
            "số liệu \"hôm nay\" và cầu chì tiền theo ngày của tài khoản này.")


def _cay_tron_doi(conn: sqlite3.Connection, chien_dich: str) -> bool:
    """Chiến dịch hoặc nhóm con của nó có ngân sách trọn đời."""
    return conn.execute(
        "SELECT 1 FROM qc_doi_tuong WHERE (ma = ? OR cha = ?) AND ngan_sach_tron_doi > 0 LIMIT 1",
        (chien_dich, chien_dich),
    ).fetchone() is not None


_LOI_TRON_DOI = (
    "Chiến dịch {ma} dùng ngân sách trọn đời (ở chiến dịch hoặc nhóm con). Phòng quảng cáo chỉ tính trần tiền theo "
    "ngân sách ngày, nên chưa giao được. Đổi sang ngân sách ngày trên Ads Manager, chạy \"chay --mot-vong\", rồi giao lại."
)


# ---- các lệnh ---------------------------------------------------------------

def _ket_noi(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    if a.nen_tang != "meta":
        raise _Loi(f"Nền tảng \"{a.nen_tang}\" chưa hỗ trợ ở giai đoạn này, hiện chỉ có meta.")
    token = getpass.getpass("Dán mã truy cập Meta (không hiện khi gõ): ").strip()
    if not token:
        raise _Loi("Chưa nhập mã truy cập.")
    try:
        tai_khoan = Meta(token, goc=may.GOC_META).tai_khoan()
    except LoiNenTang as e:
        raise _Loi(f"Meta không nhận mã truy cập này: {_che(str(e), token)}") from None
    except Exception as e:  # noqa: BLE001
        raise _Loi(f"Không kiểm được mã truy cập ({type(e).__name__}).") from None
    if not tai_khoan:
        raise _Loi("Mã truy cập hợp lệ nhưng không thấy tài khoản quảng cáo nào.")

    luc = now.isoformat(timespec="seconds")
    cu = conn.execute("SELECT id FROM qc_ket_noi WHERE nen_tang = 'meta' AND ten = ? ORDER BY id LIMIT 1", (a.ten,)).fetchone()
    moi = cu is None
    if moi:
        kn_id = int(conn.execute(
            "INSERT INTO qc_ket_noi (nen_tang, ten, trang_thai, luc) VALUES ('meta', ?, 'hoat_dong', ?)", (a.ten, luc)
        ).lastrowid)
    else:
        kn_id = int(cu[0])
    try:
        tep = khoa.luu_token(slug, kn_id, token)
    except Exception as e:  # noqa: BLE001
        if moi:
            conn.execute("DELETE FROM qc_ket_noi WHERE id = ?", (kn_id,))
            conn.commit()
        raise _Loi(f"Không lưu được chìa khoá an toàn ({type(e).__name__}).") from None
    conn.execute("UPDATE qc_ket_noi SET trang_thai = 'hoat_dong', tep_khoa = ?, luc = ? WHERE id = ?", (tep, luc, kn_id))
    for t in tai_khoan:
        conn.execute(
            "INSERT INTO qc_tai_khoan (ma, ket_noi_id, nen_tang, ten, tien_te, bat, lech_gio_utc) "
            "VALUES (?, ?, 'meta', ?, ?, 0, ?) "
            "ON CONFLICT(ma) DO UPDATE SET ket_noi_id = excluded.ket_noi_id, nen_tang = 'meta', "
            "ten = excluded.ten, tien_te = excluded.tien_te, lech_gio_utc = excluded.lech_gio_utc",
            (t.ma, kn_id, t.ten, t.tien_te, t.lech_gio_utc),
        )
    conn.commit()
    cap.khoi_tao(conn, VAI_META, now)
    _in(f"Đã nối kết nối \"{a.ten}\" (Meta). Các tài khoản quảng cáo tìm thấy, đang để TẮT:")
    for t in tai_khoan:
        _in(f"  {t.ma}  {t.ten}  ({t.tien_te})")
    _in("Bật tài khoản bằng: tai-khoan --bat MA. Rồi đặt trần tiền bằng lệnh tran.")
    return 0


def _tai_khoan(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    for ma in [*a.bat, *a.tat]:
        _tai_khoan_co(conn, ma)
    if set(a.bat) & set(a.tat):
        raise _Loi("Một tài khoản không thể vừa bật vừa tắt.")
    for ma in a.bat:
        tt = (conn.execute("SELECT tien_te FROM qc_tai_khoan WHERE ma = ?", (ma,)).fetchone()[0] or "").upper()
        if tt not in tien.SO_MU or tt not in META_OFFSET:
            raise _Loi(f"Tài khoản {ma} dùng tiền tệ {tt or '(chưa rõ)'}, văn phòng chưa hỗ trợ nên không bật.")
    for ma in a.bat:
        conn.execute("UPDATE qc_tai_khoan SET bat = 1 WHERE ma = ?", (ma,))
    for ma in a.tat:
        conn.execute("UPDATE qc_tai_khoan SET bat = 0 WHERE ma = ?", (ma,))
    conn.commit()
    hang = conn.execute("SELECT ma, ten, tien_te, bat, lech_gio_utc FROM qc_tai_khoan ORDER BY ma").fetchall()
    if not hang:
        _in("Chưa có tài khoản quảng cáo nào. Nối bằng lệnh ket-noi.")
    for ma, ten, tien_te, bat, _lech in hang:
        _in(f"  {ma}  {ten or ''}  ({tien_te or ''})  {'BẬT' if bat else 'tắt'}")
    for ma, _ten, _tien_te, _bat, lech in hang:
        canh_bao = _canh_bao_mui_gio(ma, lech) if ma in a.bat else None
        if canh_bao:
            _in(canh_bao)
    return 0


def _giao(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    _tai_khoan_co(conn, a.tai_khoan)
    if a.tat_ca:
        tron_doi = conn.execute(
            "SELECT ma, cap, cha FROM qc_doi_tuong WHERE tai_khoan = ? AND ngan_sach_tron_doi > 0 ORDER BY ma LIMIT 1",
            (a.tai_khoan,),
        ).fetchone()
        if tron_doi:
            ma, cap_dt, cha = tron_doi
            raise _Loi(_LOI_TRON_DOI.format(ma=cha if cap_dt == "nhom" and cha else ma))
        n = conn.execute("UPDATE qc_doi_tuong SET quan_ly = 1 WHERE tai_khoan = ?", (a.tai_khoan,)).rowcount
        if n == 0:
            raise _Loi("Tài khoản này chưa có chiến dịch nào trong sổ. Chạy \"chay --mot-vong\" để thu về trước.")
        conn.commit()
        _in(f"Đã giao {n} mục của tài khoản {a.tai_khoan} cho văn phòng quản lý.")
        return 0
    for ma in a.chien_dich:
        h = conn.execute("SELECT tai_khoan, cap FROM qc_doi_tuong WHERE ma = ?", (ma,)).fetchone()
        if h is None or h[0] != a.tai_khoan or h[1] != "chien_dich":
            raise _Loi(f"Không thấy chiến dịch {ma} trong tài khoản {a.tai_khoan}.")
        if _cay_tron_doi(conn, ma):
            raise _Loi(_LOI_TRON_DOI.format(ma=ma))
    for ma in a.chien_dich:
        conn.execute("UPDATE qc_doi_tuong SET quan_ly = 1 WHERE ma = ?", (ma,))
    conn.commit()
    _in(f"Đã giao {len(a.chien_dich)} chiến dịch cho văn phòng quản lý.")
    return 0


def _tran(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    tien_te = a.tien_te.strip().upper()
    if not tien_te.isalpha() or len(tien_te) != 3:
        raise _Loi("Tiền tệ phải là mã 3 chữ cái, ví dụ VND.")
    if tien_te not in tien.SO_MU:
        raise _Loi(f"Tiền tệ {tien_te} chưa được hỗ trợ. Hỗ trợ: {', '.join(sorted(tien.SO_MU))}.")
    co = sorted({r[0].upper() for r in conn.execute("SELECT tien_te FROM qc_tai_khoan WHERE tien_te IS NOT NULL")})
    if tien_te not in co:
        raise _Loi(
            f"Chưa có tài khoản quảng cáo nào dùng tiền tệ {tien_te}. Tiền tệ của các tài khoản đã nối: "
            f"{', '.join(co) if co else '(chưa nối tài khoản nào, chạy ket-noi trước)'}."
        )
    tran_cung = a.tran_cung if a.tran_cung is not None else a.tran_ngay
    if tran_cung < a.tran_ngay:
        raise _Loi("Trần cứng không được nhỏ hơn trần ngày.")
    conn.execute(
        "INSERT INTO qc_tran (tien_te, tran_ngay, tran_cung) VALUES (?, ?, ?) "
        "ON CONFLICT(tien_te) DO UPDATE SET tran_ngay = excluded.tran_ngay, tran_cung = excluded.tran_cung",
        (tien_te, a.tran_ngay, tran_cung),
    )
    conn.commit()
    _in(f"Đã đặt trần {tien_te}: ngày {tien.viet(a.tran_ngay, tien_te)}, cứng {tien.viet(tran_cung, tien_te)}.")
    return 0


def _muc_tieu(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    _tai_khoan_co(conn, a.tai_khoan)
    conn.execute("UPDATE qc_tai_khoan SET loai_ket_qua = ?, gia_muc_tieu = ? WHERE ma = ?", (a.loai, a.gia, a.tai_khoan))
    conn.commit()
    tien_te = conn.execute("SELECT tien_te FROM qc_tai_khoan WHERE ma = ?", (a.tai_khoan,)).fetchone()[0] or ""
    _in(f"Đã đặt mục tiêu của tài khoản {a.tai_khoan}: {a.loai}, giá {tien.viet(a.gia, tien_te)} mỗi kết quả.")
    return 0


def _trang(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    _tai_khoan_co(conn, a.tai_khoan)
    try:
        ds = may.nen_tang_cua(conn)(a.tai_khoan).trang()  # type: ignore[attr-defined]
    except Exception as e:  # noqa: BLE001
        raise _Loi(f"Không đọc được danh sách Trang ({type(e).__name__}). Mã truy cập cần thêm quyền pages_show_list, "
                   "pages_read_engagement, pages_manage_ads.") from None
    ten = dict(ds)
    if not a.trang:
        _in("Các Trang dùng được:", *([f"  {m}  {t}" for m, t in ds] or ["  (không có; giao Trang cho System User trước)"]))
        return 0
    if a.trang not in ten:
        raise _Loi(f"Không thấy Trang {a.trang}. Chạy lại lệnh không có --trang để xem danh sách.")
    conn.execute("UPDATE qc_tai_khoan SET trang_id = ?, trang_ten = ? WHERE ma = ?", (a.trang, ten[a.trang], a.tai_khoan))
    conn.commit()
    _in(f"Quảng cáo mới của tài khoản {a.tai_khoan} sẽ đứng tên Trang {ten[a.trang]} ({a.trang}).")
    return 0


def _trang_thai(conn: sqlite3.Connection, slug: str, a: argparse.Namespace, now: datetime) -> int:
    _in(f"Công ty: {slug}", "Kết nối:")
    kn = conn.execute("SELECT id, nen_tang, ten, trang_thai FROM qc_ket_noi ORDER BY id").fetchall()
    for id_, nen, ten, tt in kn:
        _in(f"  #{id_}  {nen}  {ten or ''}  {tt}")
    if not kn:
        _in("  (chưa có)")
    _in("Tài khoản:")
    tk = conn.execute(
        "SELECT ma, ten, tien_te, bat, loai_ket_qua, gia_muc_tieu, ket_noi_id, lech_gio_utc FROM qc_tai_khoan ORDER BY ma"
    ).fetchall()
    for ma, ten, tien_te, bat, loai, gia, kn_id, lech in tk:
        quan_ly = conn.execute("SELECT COUNT(*) FROM qc_doi_tuong WHERE tai_khoan = ? AND quan_ly = 1", (ma,)).fetchone()[0]
        muc = f", mục tiêu {loai} {tien.viet(gia, tien_te or '')}" if loai and isinstance(gia, int) else ""
        _in(f"  {ma}  {ten or ''}  ({tien_te or ''})  {'BẬT' if bat else 'tắt'}  kết nối #{kn_id}, giao {quan_ly} mục{muc}")
        canh_bao = _canh_bao_mui_gio(ma, lech)
        if canh_bao:
            _in(canh_bao)
        if bat and not conn.execute("SELECT 1 FROM qc_tran WHERE tien_te = ?", ((tien_te or "").upper(),)).fetchone():
            _in(f"CẢNH BÁO: tài khoản {ma} đang BẬT nhưng chưa có trần chi tiền cho {tien_te or '(chưa rõ)'}. "
                f"Đặt bằng lệnh tran.")
    if not tk:
        _in("  (chưa có)")
    _in("Trần chi tiền:")
    tran = conn.execute("SELECT tien_te, tran_ngay, tran_cung FROM qc_tran ORDER BY tien_te").fetchall()
    for tien_te, ngay, cung in tran:
        n = tien.viet(ngay, tien_te) if isinstance(ngay, int) else "chưa đặt"
        c = tien.viet(cung, tien_te) if isinstance(cung, int) else "chưa đặt"
        _in(f"  {tien_te}: ngày {n}, cứng {c}")
    if not tran:
        _in("  (chưa đặt)")
    _in("Cấp từng vai:")
    for vai in luat.VAI_NEN_TANG:
        try:
            _in(f"  {vai}: cấp {cap.cap_hien_tai(conn, vai)}")
        except sqlite3.Error:
            _in(f"  {vai}: chưa rõ")
    cho = conn.execute("SELECT COUNT(*) FROM qc_de_nghi WHERE trang_thai IN ('moi', 'cho_chu')").fetchone()[0]
    _in(f"Đề nghị đang chờ: {cho}")
    return 0


_LENH = {
    "ket-noi": _ket_noi, "tai-khoan": _tai_khoan, "giao": _giao, "tran": _tran, "muc-tieu": _muc_tieu,
    "trang": _trang,
    "trang-thai": _trang_thai,
}


def _chay_lenh(a: argparse.Namespace) -> int:
    if a.mot_vong:
        giu = may._lay_khoa_mot_ban()  # cùng khoá với máy chạy mãi: không để hai bên cùng thực hiện một đề nghị
        if giu is None:
            _in("Máy quảng cáo đang chạy, không chạy thêm vòng.")
            return 0
        try:
            kq = may.mot_vong(bay_gio(), thu_so=True)
        finally:
            giu.close()
        tong = 0
        for slug, r in kq["cong_ty"].items():
            for dong in r["loi"]:
                tong += 1
                _in(f"[{slug}] {dong}")
        for dong in kq["loi"]:
            tong += 1
            _in(dong)
        _in(f"Đã chạy một vòng cho {len(kq['cong_ty'])} công ty, {tong} lỗi.")
        ds = kq["cong_ty"].values()
        hong_het = bool(ds) and all(r["loi"] for r in ds)
        return 1 if hong_het or (not ds and kq["loi"]) else 0
    may.chay()
    return 0


def main(argv: list[str] | None = None) -> int:
    try:
        a = _dung_parser().parse_args(argv)
    except SystemExit as e:
        return int(e.code) if isinstance(e.code, int) else 2
    try:
        if a.lenh == "chay":
            return _chay_lenh(a)
        conn = _mo_cong_ty(a.cong_ty)
        try:
            return _LENH[a.lenh](conn, a.cong_ty, a, bay_gio())
        finally:
            conn.close()
    except _Loi as e:
        print(str(e), file=sys.stderr)
        return 2
