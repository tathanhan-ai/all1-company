"""Trực tin nhắn khách qua ALL1 Chat, 24/24, tiết kiệm lượt Claude (10/12/2026).

Máy không gọi được ALL1 Chat (MCP là connector của claude.ai, nối bằng bấm Cho phép, không có khoá cho máy chủ). Nên
bước `tin-khach` của vòng tuần (tác vụ chạy mỗi phút) chỉ xếp một lời đánh thức `kiem_tin_khach` cho vai Sale & CSKH,
theo nhịp thích ứng để mỗi lượt Claude đều đáng:

* đang có khách (Sale vừa trả lời khách trong 20 phút qua): 1 phút một lần, khách nhắn tiếp được trả lời ngay;
* ban ngày (07:00–22:30) không có khách: 5 phút một lần;
* ban đêm: 15 phút một lần (AI dự phòng của ALL1 Chat vẫn trả lời khi Claude chưa tới lượt).

Kênh đã có AI khác đáp trước thì Sale chỉ là lớp dự phòng: một khách để Sale xem 725 lần trong một ngày rưỡi mà chỉ gửi 33 tin
(docs/36 mục D1). Chủ đổi bằng một câu với CEO (`dat_sale_truc`): dự phòng thì ban ngày 15 phút, ban đêm 30 phút, đang có khách
5 phút. Chưa đặt mà máy thấy gọi nhiều, trả lời ít thì nhắc CEO hỏi chủ đúng một lần (`goi_y_du_phong`).

Đoạn chat Sale không mở thì lời bị bỏ (không đẩy sang CEO). Đã có một lời đang chờ thì không xếp thêm.
Mốc "vừa trả lời khách" do hook ghi khi Sale gọi `crm_inbox_reply` (`ghi_vua_tra_loi`).

Hai việc thêm ngày 24/12/2026 (docs/36 mục 4: B1, B2, B8):

* Ban ngày, mỗi giờ một lời là lượt rà (`DAU_RA`): Sale xem cả khách chờ nhân viên và khách nhân viên đang giữ, tìm người đã đủ
  thông tin mà chưa có đơn. Danh sách "đang chờ" của ALL1 Chat bỏ qua những người này.
* Khiếu nại quá 2 giờ chưa có câu trả lời của chủ: máy nhắc chủ qua bot và nhắc CEO nói với chủ (`nhac_khieu_nai`).
"""

from __future__ import annotations

import json
import re
import sqlite3
from datetime import datetime, time, timedelta
from pathlib import Path
from typing import Any

from .text_vn import nfc

VAI = "sale-cskh"
LY_DO = "kiem_tin_khach"
GIO_BAT_DAU = time(7, 0)
GIO_KET_THUC = time(22, 30)
PHUT_DANG_CO_KHACH = 1
PHUT_BAN_NGAY = 5
PHUT_BAN_DEM = 15
CON_KHACH_TRONG = timedelta(minutes=20)
KHOA_SALE_TRUC = "sale_truc"
CHINH, DU_PHONG = "chinh", "du_phong"
_NHIP: dict[str, tuple[int, int, int]] = {  # đang có khách, ban ngày, ban đêm
    CHINH: (PHUT_DANG_CO_KHACH, PHUT_BAN_NGAY, PHUT_BAN_DEM),
    DU_PHONG: (5, 15, 30),
}
GOI_Y_TU_SO_LAN = 150  # tổng số lần gọi của hai ngày trọn vẹn gần nhất, và số tin trả lời chưa tới một phần mười
TEP_TRANG_THAI = Path(".memory") / "tin-khach.json"
PHUT_GIUA_HAI_LAN_RA = 60
DAU_RA = "RÀ MỖI GIỜ"
LOI_RA = f"{DAU_RA}: kiểm tin khách và tìm khách rơi khỏi danh sách chờ"
KHIEU_NAI_QUA = timedelta(hours=2)
NHAC_KHIEU_NAI_TOI_DA = 3
_RE_KHIEU_NAI = re.compile(r"(?<!\w)khiếu nại(?!\w)", re.IGNORECASE)


def trong_gio_truc(luc: datetime) -> bool:
    """Ban ngày (nhịp 5 phút); ngoài khoảng này là ban đêm (nhịp 15 phút)."""
    t = luc.time()
    return GIO_BAT_DAU <= t <= GIO_KET_THUC


def _doc(root: Path) -> dict[str, Any]:
    try:
        data = json.loads((Path(root) / TEP_TRANG_THAI).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _ghi(root: Path, data: dict[str, Any]) -> None:
    p = Path(root) / TEP_TRANG_THAI
    p.parent.mkdir(parents=True, exist_ok=True)
    tam = p.with_suffix(".tmp")
    tam.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
    tam.replace(p)


def _luc(s: Any) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(s or ""))
    except ValueError:
        return None
    return t if t.tzinfo is not None else None


def ghi_vua_tra_loi(root: Path, now: datetime) -> None:
    """Hook gọi khi vai Sale gửi tin cho khách: mở nhịp dày trong 20 phút tới."""
    data = _doc(root)
    data["lan_tra_loi_cuoi"] = now.isoformat()
    _dem(data, now, "tra_loi")
    _ghi(root, data)


def _dem(data: dict[str, Any], now: datetime, muc: str) -> None:
    dem = data.get("dem") if isinstance(data.get("dem"), dict) else {}
    ngay = now.date().isoformat()
    o = dem.get(ngay) if isinstance(dem.get(ngay), dict) else {}
    dem[ngay] = {**o, muc: int(o.get(muc) or 0) + 1}
    data["dem"] = dict(sorted(dem.items())[-4:])


def sale_truc(conn: sqlite3.Connection) -> str | None:
    """`chinh`, `du_phong` theo lời chủ; None khi chủ chưa nói (máy coi như trả lời chính)."""
    try:
        r = conn.execute("SELECT gia_tri FROM owner_settings WHERE khoa = ?", (KHOA_SALE_TRUC,)).fetchone()
    except sqlite3.Error:
        return None
    return str(r[0]) if r is not None and str(r[0]) in _NHIP else None


def dat_sale_truc(conn: sqlite3.Connection, gia_tri: str) -> str:
    from .phan_lan import dat_cai_dat

    if gia_tri not in _NHIP:
        raise ValueError(f"Chỉ nhận {CHINH} hoặc {DU_PHONG}.")
    return dat_cai_dat(conn, KHOA_SALE_TRUC, gia_tri)


def nhip_phut(root: Path, now: datetime, truc: str | None = CHINH) -> int:
    """Số phút giữa hai lần đánh thức Sale lúc này."""
    co_khach, ngay, dem = _NHIP[truc or CHINH]
    tra_loi = _luc(_doc(root).get("lan_tra_loi_cuoi"))
    if tra_loi is not None and now - tra_loi < CON_KHACH_TRONG:
        return co_khach
    return ngay if trong_gio_truc(now) else dem


def toi_luot_ra(root: Path, now: datetime) -> bool:
    """Ban ngày và đã một giờ từ lượt rà trước (hoặc chưa rà lần nào)."""
    if not trong_gio_truc(now):
        return False
    truoc = _luc(_doc(root).get("lan_ra_cuoi"))
    return truoc is None or now - truoc >= timedelta(minutes=PHUT_GIUA_HAI_LAN_RA) - timedelta(seconds=20)


def _co_loi_dang_cho(conn: sqlite3.Connection) -> bool:
    try:
        r = conn.execute(
            "SELECT 1 FROM danh_thuc WHERE vai = ? AND ly_do = ? AND trang_thai IN ('moi', 'cho') LIMIT 1",
            (VAI, LY_DO),
        ).fetchone()
    except sqlite3.OperationalError:
        return False
    return r is not None


def xep(ops: Any, now: datetime) -> dict[str, Any]:
    """Xếp một lời `kiem_tin_khach` cho vai Sale khi tới lượt theo nhịp, vai bật, chưa tạm dừng, chưa có lời chờ."""
    from . import hang_viec

    root = Path(ops.office_root)
    nhip = nhip_phut(root, now, sale_truc(ops.conn))
    lan_truoc = _luc(_doc(root).get("lan_xep_cuoi"))
    # Trừ 20 giây: tác vụ mỗi phút không chạy đúng từng giây, đừng để trễ thêm một nhịp.
    if lan_truoc is not None and now - lan_truoc < timedelta(minutes=nhip) - timedelta(seconds=20):
        return {"da_xep": False, "ly_do": "chua_toi_luot", "nhip_phut": nhip}
    row = ops._find_roster_row(VAI)
    if row is None or int(row["active"] or 0) == 0:
        return {"da_xep": False, "ly_do": "vai_tat", "nhip_phut": nhip}
    conn = ops.conn
    hang_viec.ensure_hang_viec_schema(conn)
    if hang_viec.dang_tam_dung(conn, VAI):
        return {"da_xep": False, "ly_do": "tam_dung", "nhip_phut": nhip}
    if _co_loi_dang_cho(conn):
        return {"da_xep": False, "ly_do": "dang_co_loi_cho", "nhip_phut": nhip}
    ra = toi_luot_ra(root, now)
    kq = hang_viec.danh_thuc(ops, VAI, ly_do=LY_DO, noi_dung=LOI_RA if ra else "")
    da_xep = kq.get("duong") != "bo"
    if da_xep:
        data = _doc(root)
        data["lan_xep_cuoi"] = now.isoformat()
        _dem(data, now, "goi")
        if ra:
            data["lan_ra_cuoi"] = now.isoformat()
        _ghi(root, data)
    return {"da_xep": da_xep, "ly_do": kq.get("duong") or "", "id": kq.get("id"), "nhip_phut": nhip, "ra_soat": ra and da_xep}


# ---------- khiếu nại chờ quá lâu ----------


def la_cau_khieu_nai(questions: Any) -> bool:
    """Câu hỏi của Sale mang tiêu đề "Khiếu nại" (skill `tra-loi-khach-all1`), hoặc mở đầu bằng chữ đó."""
    if isinstance(questions, str):
        try:
            questions = json.loads(questions or "[]")
        except ValueError:
            return False
    for q in questions if isinstance(questions, list) else []:
        if isinstance(q, dict) and any(
            _RE_KHIEU_NAI.match(nfc(str(q.get(o) or "")).strip()) for o in ("header", "question")
        ):
            return True
    return False


def khieu_nai_dang_cho(conn: sqlite3.Connection) -> list[dict[str, Any]]:
    """Khiếu nại chủ chưa quyết: câu hỏi của đội và phiếu kẹt chờ chủ. Mỗi mục: khoa, tom_tat, tu (giờ bắt đầu chờ)."""
    ra: list[dict[str, Any]] = []
    try:
        for qid, cau, tao in conn.execute(
            "SELECT question_id, questions_json, created_at FROM office_questions "
            "WHERE status IN ('pending', 'cho_web') AND COALESCE(nguoi_nhan, 'chu') = 'chu'"
        ).fetchall():
            tu = _luc(tao)
            if tu is not None and la_cau_khieu_nai(cau):
                dau = next((str(q.get("question") or "") for q in json.loads(cau) if isinstance(q, dict)), "")
                ra.append({"khoa": f"q:{qid}", "tom_tat": " ".join(nfc(dau).split()), "tu": tu})
        for ma, ten, ly_do, luc in conn.execute(
            "SELECT t.task_code, t.title, t.blocked_reason, COALESCE((SELECT h.tao_luc FROM phieu_hoat_dong h "
            "WHERE h.ma_phieu = t.task_code AND h.den = 'blocked' ORDER BY h.id DESC LIMIT 1), t.updated_at) "
            "FROM office_tasks t WHERE t.status = 'blocked' AND t.blocked_reason LIKE '%CHO_CHU%'"
        ).fetchall():
            tu = _luc(luc)
            if tu is not None and _RE_KHIEU_NAI.search(nfc(f"{ly_do or ''}")):
                ra.append({"khoa": f"p:{ma}", "tom_tat": " ".join(nfc(str(ten or "")).split()), "tu": tu})
    except (sqlite3.OperationalError, ValueError):
        return ra  # kho cũ chưa có bảng, hay một dòng câu hỏi hỏng
    return ra


def _cho_bao_lau(cho: timedelta) -> str:
    gio = int(cho.total_seconds() // 3600)
    return f"{gio} giờ" if gio < 24 else f"{gio // 24} ngày"


def nhac_khieu_nai(root: Path, conn: sqlite3.Connection, now: datetime) -> int:
    """Nhắc chủ khiếu nại đã chờ quá 2 giờ: tin qua bot, và một lời cho CEO để CEO nói với chủ trong đoạn chat. Mỗi khiếu nại
    tối đa 3 lần, cách nhau 2 giờ, chỉ trong giờ ban ngày. Trả số khiếu nại vừa nhắc."""
    if not trong_gio_truc(now):
        return 0
    dang = khieu_nai_dang_cho(conn)
    data = _doc(root)
    da_nhac = data.get("khieu_nai") if isinstance(data.get("khieu_nai"), dict) else {}
    con = {d["khoa"]: da_nhac[d["khoa"]] for d in dang if isinstance(da_nhac.get(d["khoa"]), dict)}
    den_luot = []
    for d in dang:
        m = con.get(d["khoa"]) or {}
        truoc = _luc(m.get("luc"))
        if now - d["tu"] < KHIEU_NAI_QUA or int(m.get("lan") or 0) >= NHAC_KHIEU_NAI_TOI_DA:
            continue
        if truoc is None or now - truoc >= KHIEU_NAI_QUA:
            den_luot.append(d)
            con[d["khoa"]] = {"luc": now.isoformat(), "lan": int(m.get("lan") or 0) + 1}
    if con != da_nhac:
        # Ghi trước khi gửi: máy tắt giữa chừng thì thà thiếu một lần nhắc còn hơn nhắn chủ mỗi phút.
        data["khieu_nai"] = con
        _ghi(root, data)
    if not den_luot:
        return 0
    _gui_nhac(root, conn, den_luot, now)
    return len(den_luot)


def _gui_nhac(root: Path, conn: sqlite3.Connection, ds: list[dict[str, Any]], now: datetime) -> None:
    from . import thong_bao
    from .desktop_bridge import enqueue_web_instruction

    dong = [f"- {d['tom_tat'][:160]} (chờ {_cho_bao_lau(now - d['tu'])})" for d in ds]
    dau = f"{len(ds)} khiếu nại của khách chờ anh/chị quyết đã quá 2 giờ:"
    for text in ("\n".join([dau, *dong]), f"{len(ds)} khiếu nại của khách chờ anh/chị quyết đã quá 2 giờ. Khách đang đợi trả lời."):
        try:
            thong_bao.gui_chu(text, can_duyet=True, root=root)
            break
        except ValueError:  # câu của đội có từ kỹ thuật: gửi câu chung
            continue
    enqueue_web_instruction(
        conn,
        "\n".join([
            f"[KHIẾU NẠI CHỜ QUÁ 2 GIỜ] {dau}", *dong,
            "Nói với chủ ngay trong đoạn chat này, một câu ngắn: khách gặp chuyện gì, đã chờ bao lâu, cần anh/chị quyết điều gì. Gọi "
            "viec_cho_chu để lấy số. Không tự hứa đền bù, không trả lời khách thay chủ.",
        ]),
        kind="he_thong", meta={"vai": "ceo", "buoc": "khieu-nai"},
    )


def goi_y_du_phong(root: Path, conn: sqlite3.Connection, now: datetime) -> bool:
    """Gọi nhiều mà trả lời ít: nhắc CEO hỏi chủ một lần. Chủ đã nói rồi thì thôi, máy không tự đổi nhịp."""
    data = _doc(root)
    if data.get("da_goi_y_du_phong") or not trong_gio_truc(now) or sale_truc(conn) is not None:
        return False
    dem = data.get("dem") if isinstance(data.get("dem"), dict) else {}
    hai_ngay = [dem.get((now.date() - timedelta(days=i)).isoformat()) for i in (1, 2)]
    if not all(isinstance(o, dict) for o in hai_ngay):
        return False
    goi, tra_loi = (sum(int(o.get(k) or 0) for o in hai_ngay) for k in ("goi", "tra_loi"))
    if goi < GOI_Y_TU_SO_LAN or tra_loi * 10 >= goi:
        return False
    from .desktop_bridge import enqueue_web_instruction

    data["da_goi_y_du_phong"] = now.isoformat()
    _ghi(root, data)
    enqueue_web_instruction(
        conn,
        f"[SALE ĐƯỢC GỌI NHIỀU MÀ ÍT VIỆC] Hai ngày qua máy gọi Sale xem tin {goi} lần, Sale trả lời khách {tra_loi} lần. Hỏi chủ một câu "
        "ngay trong đoạn chat này: kênh nhắn tin đã có AI khác tự trả lời khách trước chưa? Có rồi thì để Sale làm dự phòng, 15 phút "
        f"xem một lần, đỡ tốn lượt dùng. Chủ đồng ý thì ghi_lenh_chu rồi lam_theo_lenh(loai=\"sale_truc\", ghi_chu=\"{DU_PHONG}\"); chủ "
        f"nói Sale là người trả lời chính thì ghi_chu=\"{CHINH}\". Máy chỉ nhắc lần này.",
        kind="he_thong", meta={"vai": "ceo", "buoc": "sale-truc"},
    )
    return True


def chay_buoc(root: Path, conn: sqlite3.Connection, now: datetime) -> dict[str, Any]:
    """Bước `tin-khach` của vòng tuần (máy, không AI)."""
    from .vong_tuan import _mo_ops

    nhac = nhac_khieu_nai(root, conn, now)
    goi_y_du_phong(root, conn, now)
    with _mo_ops(root, conn) as ops:
        return {"buoc": "tin-khach", **xep(ops, now), "nhac_khieu_nai": nhac}
