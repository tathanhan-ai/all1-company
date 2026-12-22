"""API cho chủ về phòng quảng cáo (`/api/v5/qc/*`): duyệt đề nghị, dừng khẩn cấp, tắt hết, chỉnh trần, cho lên cấp.

Router riêng; việc gắn vào máy chủ web làm ở task sau. Mọi `POST` phải mang header chữ ký của cổng chủ
(`khoa.TEN_HEADER_KY`), ký trên đúng các byte nhận được, để một tiến trình AI trên máy không giả được lệnh của chủ.
`GET` chỉ đọc nên không ký. Lời nhắn cho chủ là tiếng Việt, xưng "em", gọi "anh/chị".
"""

from __future__ import annotations

import json
import sqlite3
import time
import unicodedata
from datetime import timedelta
from typing import Any

from fastapi import APIRouter, HTTPException, Request

from .. import so_duyet
from ..quang_cao import cap, de_nghi, khoa, luat, so, so_lieu, tao_moi, tien

router = APIRouter(prefix="/api/v5/qc", tags=["quang-cao"])

_HANH_DONG = ("dong_y", "bo", "hoan_tac", "sua")
_NGUON = ("web", "telegram", "chat")  # chat: CEO duyệt theo lệnh đã xác minh của chủ (`lenh_chu`)
_CAU_TAT_HET = "TẮT HẾT"
_TEN_NHAN_SU = {
    "facebook-ads": "Quảng cáo Facebook",
    "tiktok-ads": "Quảng cáo TikTok",
    "google-ads": "Quảng cáo Google",
}


def _conn(request: Request) -> sqlite3.Connection:
    """Sổ của công ty, đã có đủ bảng quảng cáo và sổ duyệt (tạo nếu sổ mới chỉ có bảng của văn phòng)."""
    conn = request.app.state.store.conn
    so.ensure_schema(conn)
    so_duyet.ensure_so_duyet_schema(conn)
    conn.commit()
    return conn


def _loi(ma: int, noi_dung: str) -> HTTPException:
    return HTTPException(status_code=ma, detail=noi_dung)


async def _doc_da_ky(request: Request) -> dict[str, Any]:
    """Kiểm chữ ký trên đúng các byte nhận được, rồi mới đọc JSON."""
    body = await request.body()
    header = request.headers.get(khoa.TEN_HEADER_KY, "")
    if not khoa.kiem_ky(header, request.method, request.url.path, body, int(time.time())):
        raise _loi(401, "Yêu cầu không có chữ ký")
    conn = _conn(request)
    now = so_duyet.bay_gio()
    conn.execute("DELETE FROM qc_chu_ky_da_dung WHERE luc < ?",
                 ((now - timedelta(seconds=khoa.CUA_SO_GIAY)).isoformat(timespec="seconds"),))
    cur = conn.execute("INSERT OR IGNORE INTO qc_chu_ky_da_dung (ky, luc) VALUES (?, ?)",
                       (header, now.isoformat(timespec="seconds")))
    conn.commit()
    if cur.rowcount == 0:
        raise _loi(401, "Yêu cầu này đã được dùng")
    try:
        data = json.loads(body.decode("utf-8")) if body.strip() else {}
    except (UnicodeDecodeError, ValueError):
        raise _loi(400, "Nội dung gửi lên không đọc được") from None
    if not isinstance(data, dict):
        raise _loi(400, "Nội dung gửi lên không đúng dạng")
    return data


def _la_so(x: object) -> bool:
    return isinstance(x, int) and not isinstance(x, bool)


def _cau_cho_chu(conn: sqlite3.Connection, ma: str) -> str:
    try:
        viec = de_nghi.mo_ta(conn, ma)
    except KeyError:
        return ma
    return viec[:1].upper() + viec[1:]


def _cho_duyet(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Thẻ đang chờ chủ. Lệnh tắt của chính chủ ("Tắt hết", vai `chu`) không bao giờ thành thẻ hỏi chủ: thiếu lời
    đồng ý (đã hoàn tác) thì máy huỷ nó (`de_nghi.xu_ly_duyet`)."""
    ra = []
    for ma, ma_bam, het_han in conn.execute(
        "SELECT ma, ma_bam, het_han FROM qc_de_nghi WHERE trang_thai = 'cho_chu' AND COALESCE(vai, '') != 'chu' "
        "ORDER BY luc_tao, ma"
    ).fetchall():
        if so_duyet.trang_thai_bai(conn, ma, ma_bam or "") == "dong_y":
            continue
        try:
            dn = de_nghi.doc(conn, ma)
            tien_te, loai = (dn.tien_te or "").upper(), dn.loai
        except KeyError:
            tien_te, loai = "", ""
        c = tao_moi.doc_cau_hinh(conn, ma) if loai == "tao" else {}
        ra.append({
            "sua_duoc": loai in ("ngan_sach", "gia_thau"),
            "quang_cao_moi": {
                "ten": c["ten"], "trang": c["trang_ten"] or c["trang_id"], "tep": c["tep"], "la_video": tao_moi.la_video(c),
                "loi_chinh": c["loi_chinh"], "tieu_de": c["tieu_de"], "ai_xem": tao_moi.ai_xem(c),
                "ngan_sach_viet": tien.viet(c["ngan_sach_ngay"], tien_te),
            } if c else None,
            "ma": ma, "ma_bam": ma_bam, "cau": _cau_cho_chu(conn, ma), "het_han": het_han,
            "tien_te": tien_te, "so_mu": tien.SO_MU.get(tien_te, 2),  # để ô "Sửa số" đổi ra đơn vị nhỏ nhất
        })
    return ra


# ---- đọc ---------------------------------------------------------------------

@router.get("/cho-duyet")
def cho_duyet(request: Request) -> dict[str, Any]:
    return {"de_nghi": _cho_duyet(_conn(request))}


def _dung_khan_cap_hien_tai(conn: sqlite3.Connection) -> dict[str, Any]:
    """Trạng thái dừng khẩn cấp để giao diện hiện nút đúng; chưa có dòng hay dòng hỏng thì coi như chưa dừng."""
    hang = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = 'dung_khan_cap'").fetchone()
    try:
        d = json.loads(hang[0]) if hang else {}
    except (TypeError, ValueError):
        d = {}
    if not isinstance(d, dict):
        d = {}
    ly_do, luc = d.get("ly_do"), d.get("luc")
    return {
        "bat": d.get("bat") is True,
        "ly_do": ly_do if isinstance(ly_do, str) else "",
        "luc": luc if isinstance(luc, str) else None,
    }


@router.get("/tong-quan")
def tong_quan(request: Request) -> dict[str, Any]:
    conn = _conn(request)
    now = so_duyet.bay_gio()
    bao = so_lieu.bao_cao_ngay(conn, now=now)  # "hôm nay" theo múi giờ của từng tài khoản
    tien_te = []
    for h in bao["theo_tien_te"]:
        ma = h["tien_te"]
        tran = h["tran"]
        tien_te.append({
            "tien_te": ma,
            "chi_hom_nay": h["chi"],
            "chi_hom_nay_viet": tien.viet(h["chi"], ma),
            "tran": tran,
            "tran_viet": tien.viet(tran, ma) if isinstance(tran, int) else None,
        })
    nhan_su = []
    for (slug,) in conn.execute(
        "SELECT agent_slug FROM skill_trust_levels WHERE skill_name = ? ORDER BY agent_slug", (cap.KY_NANG,)
    ).fetchall():
        nhan_su.append({
            "ma": slug,
            "ten": _TEN_NHAN_SU.get(slug, slug),
            "cap": cap.cap_hien_tai(conn, slug),
            "tien_do": cap.tien_do(conn, slug, now),
        })
    return {
        "ngay": bao["ngay"],
        "tien_te": tien_te,
        "nhan_su": nhan_su,
        "so_viec_tu_lam_hom_nay": len(bao["tu_lam"]),
        "so_cho_duyet": len(_cho_duyet(conn)),
        "dung_khan_cap": _dung_khan_cap_hien_tai(conn),
    }


# ---- ghi (có chữ ký) -----------------------------------------------------------

@router.post("/de-nghi/{ma}")
async def duyet_de_nghi(ma: str, request: Request) -> dict[str, Any]:
    data = await _doc_da_ky(request)
    hanh_dong = data.get("hanh_dong")
    ma_bam = data.get("ma_bam")
    nguon = data.get("nguon", "web")
    if hanh_dong not in _HANH_DONG:
        raise _loi(400, "Hành động không hợp lệ")
    if not isinstance(ma_bam, str) or not ma_bam:
        raise _loi(400, "Thiếu mã kiểm của đề nghị")
    if nguon not in _NGUON:
        raise _loi(400, "Nguồn không hợp lệ")
    conn = _conn(request)
    hang = conn.execute("SELECT trang_thai, ma_bam, vai FROM qc_de_nghi WHERE ma = ?", (ma,)).fetchone()
    if hang is None:
        raise _loi(404, "Em không tìm thấy đề nghị này")
    if hang[0] != "cho_chu":
        raise _loi(409, "Đề nghị này không còn chờ duyệt")
    if hang[1] != ma_bam:
        raise _loi(409, "Đề nghị đã thay đổi, anh/chị xem lại rồi duyệt lại")
    now = so_duyet.bay_gio()
    if hanh_dong == "sua":
        moi = data.get("gia_tri_moi")
        if not _la_so(moi):
            raise _loi(400, "Số mới phải là số nguyên lớn hơn 0")
        try:
            con = de_nghi.sua_so(conn, ma, moi, nguon=nguon, now=now)
        except ValueError as e:
            raise _loi(400, str(e)) from None
        ma_bam_moi = conn.execute("SELECT ma_bam FROM qc_de_nghi WHERE ma = ?", (con,)).fetchone()[0]
        return {"ok": True, "ma_moi": con, "ma_bam_moi": ma_bam_moi}  # để giao diện cho "Hoàn tác" 10 giây
    try:
        so_duyet.record(conn, ma_bai=ma, ma_bam=ma_bam, hanh_dong=hanh_dong, nguon=nguon, now=now)
    except ValueError as e:
        raise _loi(400, str(e)) from None
    if hanh_dong == "hoan_tac" and hang[2] == "chu":
        # Hoàn tác "Tắt hết": huỷ ngay lệnh tắt, không để nó thành thẻ hỏi lại chủ.
        conn.execute("UPDATE qc_de_nghi SET trang_thai = 'huy', ket_luan = ? WHERE ma = ? AND trang_thai = 'cho_chu'",
                     (de_nghi.KL_CHU_HOAN_TAC, ma))
        conn.commit()
        return {"ok": True, "trang_thai": "huy"}
    return {"ok": True, "trang_thai": so_duyet.trang_thai_bai(conn, ma, ma_bam)}


@router.post("/dung")
async def dung_khan_cap(request: Request) -> dict[str, Any]:
    data = await _doc_da_ky(request)
    bat = data.get("bat")
    ly_do = data.get("ly_do", "")
    if not isinstance(bat, bool) or not isinstance(ly_do, str):
        raise _loi(400, "Cần cho biết bật hay tắt chế độ dừng")
    conn = _conn(request)
    gia_tri = {"bat": bat, "ly_do": ly_do, "luc": so_duyet.bay_gio().isoformat(timespec="seconds")}
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES ('dung_khan_cap', ?) "
        "ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (json.dumps(gia_tri, ensure_ascii=False),),
    )
    conn.commit()
    return {"ok": True, "bat": bat}


@router.post("/tat-het")
async def tat_het(request: Request) -> dict[str, Any]:
    data = await _doc_da_ky(request)
    xac_nhan = data.get("xac_nhan")
    if not isinstance(xac_nhan, str) or unicodedata.normalize("NFC", xac_nhan) != _CAU_TAT_HET:
        raise _loi(400, f"Anh/chị gõ đúng chữ {_CAU_TAT_HET} để xác nhận")
    conn = _conn(request)
    now = so_duyet.bay_gio()
    # Mọi mục văn phòng quản lý, bất kể sổ đang ghi trạng thái gì (sổ có thể cũ); mục đã dừng thật thì bộ thực
    # hiện đọc lại thấy và huỷ, không gửi lệnh.
    doi_tuong = conn.execute("SELECT ma, tai_khoan FROM qc_doi_tuong WHERE quan_ly = 1 ORDER BY ma").fetchall()
    ds: list[dict[str, str]] = []
    for ma_dt, tai_khoan in doi_tuong:
        try:
            moi = de_nghi.tao(
                conn, vai="chu", tai_khoan=tai_khoan, doi_tuong=ma_dt, loai="tat", gia_tri_moi=None,
                ly_do="Anh/chị bấm Tắt hết", dan_chung="", now=now, trang_thai="cho_chu",
            )
        except ValueError:
            continue
        so_duyet.record(
            conn, ma_bai=moi["ma"], ma_bam=moi["ma_bam"], hanh_dong="dong_y", nguon="chu_tat_het", now=now
        )
        ds.append({"ma": moi["ma"], "ma_bam": moi["ma_bam"]})
    return {"ok": True, "so_luong": len(ds), "de_nghi": ds}  # mã và mã kiểm để giao diện cho "Hoàn tác"


@router.post("/tran")
async def chinh_tran(request: Request) -> dict[str, Any]:
    data = await _doc_da_ky(request)
    tien_te = data.get("tien_te")
    tran_ngay = data.get("tran_ngay")
    go_lai = data.get("go_lai")
    if not isinstance(tien_te, str) or not _la_so(tran_ngay) or not _la_so(go_lai):
        raise _loi(400, "Cần tiền tệ và mức trần mỗi ngày là số nguyên")
    if go_lai != tran_ngay:
        raise _loi(400, "Số gõ lại không khớp")
    conn = _conn(request)
    hang = conn.execute("SELECT tran_cung FROM qc_tran WHERE tien_te = ?", (tien_te,)).fetchone()
    if hang is None:
        raise _loi(400, f"Chưa có trần cho tiền {tien_te}, người cài đặt cần đặt trước")
    if tran_ngay <= 0:
        raise _loi(400, "Mức trần phải lớn hơn 0")
    if hang[0] is None:
        raise _loi(400, "Người cài đặt chưa đặt trần cứng")
    if tran_ngay > int(hang[0]):
        raise _loi(400, "Mức này cao hơn trần người cài đặt đã đặt")
    conn.execute("UPDATE qc_tran SET tran_ngay = ? WHERE tien_te = ?", (tran_ngay, tien_te))
    conn.commit()
    return {"ok": True, "tien_te": tien_te, "tran_ngay": tran_ngay}


@router.post("/cho-len-cap")
async def cho_len_cap(request: Request) -> dict[str, Any]:
    data = await _doc_da_ky(request)
    vai = data.get("vai")
    cap_moi = data.get("cap")
    if not isinstance(vai, str) or vai not in luat.VAI_NEN_TANG:
        raise _loi(400, "Không có người phụ trách này")
    if not _la_so(cap_moi) or cap_moi not in (4, 5):
        raise _loi(400, "Chỉ cho phép lên bậc 4 hoặc bậc 5")
    conn = _conn(request)
    now = so_duyet.bay_gio()
    if cap.tien_do(conn, vai, now)["du_dieu_kien_len"] != cap_moi:
        raise _loi(409, "Chưa đủ điều kiện lên mức này")
    so_duyet.record(conn, ma_bai=f"QC-CAP-{vai}-{cap_moi}", ma_bam="cap", hanh_dong="dong_y", nguon="web", now=now)
    return {"ok": True}


# ---- cài đặt trên web (21/12/2026): thay lệnh PowerShell của người cài đặt ------------------------------------

def _slug_cong_ty(request: Request) -> str:
    try:
        d = json.loads((request.app.state.office_root / "company.json").read_text(encoding="utf-8"))
        slug = str(d.get("slug") or "").strip()
    except (OSError, ValueError, AttributeError):
        slug = ""
    return slug or "cong-ty"


def _lam(ham: Any) -> Any:
    try:
        return ham()
    except ValueError as e:
        raise _loi(400, str(e)) from None


def _so(data: dict[str, Any], khoa_: str, *, bat_buoc: bool = True) -> int | None:
    v = data.get(khoa_)
    if v is None and not bat_buoc:
        return None
    if not _la_so(v):
        raise _loi(400, f"Cần số nguyên cho {khoa_}")
    return int(v)


@router.get("/cai-dat")
def cai_dat_trang_thai(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    return {"ok": True, **cai_dat.trang_thai(_conn(request), so_duyet.bay_gio())}


@router.get("/cai-dat/trang")
def cai_dat_ds_trang(request: Request, tai_khoan: str) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    return {"ok": True, "trang": _lam(lambda: cai_dat.ds_trang(_conn(request), tai_khoan))}


@router.get("/cai-dat/gioi-han")
def cai_dat_gioi_han(request: Request, tai_khoan: str) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    return {"ok": True, **_lam(lambda: cai_dat.gioi_han_chi(_conn(request), tai_khoan))}


@router.post("/cai-dat/ket-noi")
async def cai_dat_ket_noi(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    token = data.get("ma_truy_cap")
    if not isinstance(token, str):
        raise _loi(400, "Thiếu mã truy cập")
    ds = _lam(lambda: cai_dat.ket_noi(_conn(request), slug=_slug_cong_ty(request), ten=str(data.get("ten") or "Meta"),
                                      token=token, now=so_duyet.bay_gio()))
    da_dat_san = _lam(lambda: cai_dat.dat_san_an_toan(_conn(request), ds))
    return {"ok": True, "tai_khoan": ds, "da_dat_san": da_dat_san}  # không bao giờ trả lại mã


@router.post("/cai-dat/tai-khoan")
async def cai_dat_tai_khoan(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    _lam(lambda: cai_dat.bat_tai_khoan(_conn(request), str(data.get("tai_khoan") or ""), data.get("bat") is True))
    return {"ok": True}


@router.post("/cai-dat/tran")
async def cai_dat_tran(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    _lam(lambda: cai_dat.dat_tran(
        _conn(request), tien_te=str(data.get("tien_te") or ""), tran_ngay=_so(data, "tran_ngay"),
        tran_cung=_so(data, "tran_cung", bat_buoc=False), tran_gia_thau=_so(data, "tran_gia_thau", bat_buoc=False),
        nghi_min=_so(data, "nghi_min", bat_buoc=False) or 0, nghi_max=_so(data, "nghi_max", bat_buoc=False) or 0,
    ))
    return {"ok": True}


@router.post("/cai-dat/muc-tieu")
async def cai_dat_muc_tieu(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    _lam(lambda: cai_dat.muc_tieu(_conn(request), str(data.get("tai_khoan") or ""), str(data.get("loai") or ""),
                                  _so(data, "gia")))
    return {"ok": True}


@router.post("/cai-dat/trang")
async def cai_dat_chon_trang(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    _lam(lambda: cai_dat.chon_trang(_conn(request), str(data.get("tai_khoan") or ""), str(data.get("trang") or "")))
    return {"ok": True}


@router.post("/cai-dat/giao")
async def cai_dat_giao(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    giao = [str(x) for x in data.get("chien_dich") or [] if isinstance(x, (str, int))]
    bo = [str(x) for x in data.get("bo_giao") or [] if isinstance(x, (str, int))]
    n = _lam(lambda: cai_dat.giao(_conn(request), str(data.get("tai_khoan") or ""), giao, bo))
    return {"ok": True, "so_giao": n}


@router.post("/cai-dat/quyen")
async def cai_dat_quyen(request: Request) -> dict[str, Any]:
    from ..quang_cao import quyen as quyen_

    data = await _doc_da_ky(request)
    vai = str(data.get("vai") or "")
    if vai not in luat.VAI_NEN_TANG:
        raise _loi(400, "Không có người phụ trách này")
    conn = _conn(request)
    tk = str(data.get("tai_khoan") or "")
    if conn.execute("SELECT 1 FROM qc_tai_khoan WHERE ma = ?", (tk,)).fetchone() is None:
        raise _loi(400, "Không thấy tài khoản quảng cáo này")
    ds = [str(x) for x in data.get("quyen") or [] if isinstance(x, str)]
    return {"ok": True, "quyen": _lam(lambda: quyen_.dat_quyen(conn, vai, tk, ds, so_duyet.bay_gio()))}


@router.post("/cai-dat/chay-thu")
async def cai_dat_chay_thu(request: Request) -> dict[str, Any]:
    from ..quang_cao import bao_ve

    data = await _doc_da_ky(request)
    bao_ve.dat_chay_thu(_conn(request), data.get("bat") is True)
    return {"ok": True}


@router.post("/cai-dat/gioi-han")
async def cai_dat_dat_gioi_han(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    data = await _doc_da_ky(request)
    kq = _lam(lambda: cai_dat.dat_gioi_han_chi(_conn(request), str(data.get("tai_khoan") or ""), _so(data, "so")))
    return {"ok": True, **kq}


@router.post("/cai-dat/thu-ngay")
async def cai_dat_thu_ngay(request: Request) -> dict[str, Any]:
    from ..quang_cao import cai_dat

    await _doc_da_ky(request)
    cai_dat.thu_ngay(_conn(request))
    return {"ok": True}


@router.post("/cai-dat/nho-chuan-bi")
async def cai_dat_nho_chuan_bi(request: Request) -> dict[str, Any]:
    """Chủ nhờ AI chuẩn bị Business: mở cửa Chrome 2 giờ cho vai Quảng cáo Facebook và xếp lời cho CEO."""
    from ..desktop_bridge import enqueue_web_instruction
    from ..quang_cao import cai_dat

    await _doc_da_ky(request)
    conn = _conn(request)
    den = cai_dat.cho_phep_chuan_bi(conn, so_duyet.bay_gio())
    enqueue_web_instruction(conn, cai_dat.LOI_NHO_CHUAN_BI, kind="chi_dao")
    return {"ok": True, "den": den}
