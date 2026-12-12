"""Cấp chi tiền của từng vai quảng cáo (Lv.1-5), lưu ở `skill_trust_levels` với kỹ năng `chi-tien-quang-cao`.

Cấp quyết định vai được tự đổi quảng cáo tới đâu mà không hỏi chủ. Mọi vai bắt đầu ở Lv.1 dù thang tin cậy
của vai là bao nhiêu. Lv.2 và Lv.3 tự lên; Lv.4 và Lv.5 chỉ lên khi chủ đã cho phép (sổ duyệt). Sự cố hạ về Lv.3.
Bảng `skill_trust_levels` do `OfficeOperationsEngine` tạo, module này không tạo.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta

from ai_office.so_duyet import VN_TZ, trang_thai_bai

KY_NANG = "chi-tien-quang-cao"
NGAY_SU_CO = 14
NGAY_O_LV4 = 28
NGAY_HAN_CHO_PHEP = 7  # lời chủ cho lên Lv.4/Lv.5 cũ hơn số ngày này thì bỏ qua


def _iso(now: datetime) -> str:
    return now.isoformat(timespec="seconds")


def _gio(chuoi: str | None) -> datetime | None:
    if not chuoi:
        return None
    try:
        t = datetime.fromisoformat(chuoi)
    except ValueError:
        return None
    return t if t.tzinfo else t.replace(tzinfo=VN_TZ)


def _dong(conn: sqlite3.Connection, vai: str) -> tuple | None:
    return conn.execute(
        "SELECT trust_level, updated_at FROM skill_trust_levels WHERE agent_slug = ? AND skill_name = ?",
        (vai, KY_NANG),
    ).fetchone()


def cap_hien_tai(conn: sqlite3.Connection, vai: str) -> int:
    row = _dong(conn, vai)
    return int(row[0]) if row else 1


def khoi_tao(conn: sqlite3.Connection, vai: str, now: datetime) -> None:
    """Tạo dòng Lv.1 nếu chưa có; không bao giờ ghi đè dòng đã có."""
    conn.execute(
        "INSERT OR IGNORE INTO skill_trust_levels (agent_slug, skill_name, trust_level, updated_at) VALUES (?, ?, 1, ?)",
        (vai, KY_NANG, _iso(now)),
    )
    conn.commit()


def _dat_cap(conn: sqlite3.Connection, vai: str, cap_moi: int, now: datetime) -> None:
    khoi_tao(conn, vai, now)
    conn.execute(
        "UPDATE skill_trust_levels SET trust_level = ?, updated_at = ? WHERE agent_slug = ? AND skill_name = ?",
        (cap_moi, _iso(now), vai, KY_NANG),
    )
    conn.commit()


def _ds_su_co(conn: sqlite3.Connection, vai: str) -> list:
    """Danh sách thô các mốc sự cố. Giá trị hỏng (không phải danh sách JSON) tính là một sự cố: [None]."""
    row = conn.execute("SELECT gia_tri FROM qc_trang_thai WHERE khoa = ?", (f"su_co:{vai}",)).fetchone()
    if row is None:
        return []
    try:
        ds = json.loads(row[0]) if row[0] else None
    except (ValueError, TypeError):
        return [None]
    return ds if isinstance(ds, list) else [None]


def _moc_su_co(conn: sqlite3.Connection, vai: str, now: datetime) -> list[datetime]:
    """Các mốc sự cố đã giải mã. Mốc không đọc được tính là sự cố vừa xảy ra (an toàn hơn)."""
    return [(_gio(x) if isinstance(x, str) else None) or now for x in _ds_su_co(conn, vai)]


def _duyet_khong_sua(conn: sqlite3.Connection, ma: str, ma_bam: str) -> bool:
    if trang_thai_bai(conn, ma, ma_bam or "") != "dong_y":
        return False
    return conn.execute("SELECT 1 FROM qc_de_nghi WHERE cha = ? LIMIT 1", (ma,)).fetchone() is None


def _dem(conn: sqlite3.Connection, vai: str) -> tuple[int, int]:
    """(số đề nghị duyệt không sửa, chuỗi liền cuối cùng). Không tính `tao`: chủ khen nội dung, không phải cách chi tiền."""
    rows = conn.execute(
        """
        SELECT ma, ma_bam, trang_thai FROM qc_de_nghi
        WHERE vai = ? AND cha IS NULL AND loai IS NOT 'tao'
        ORDER BY luc_tao, ma
        """,
        (vai,),
    ).fetchall()
    tong = 0
    chuoi = 0
    for ma, ma_bam, trang_thai in rows:
        dat = _duyet_khong_sua(conn, ma, ma_bam)
        hoi_chu = dat or trang_thai == "het_han" or conn.execute(
            "SELECT 1 FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? LIMIT 1", (ma, ma_bam or "")
        ).fetchone() is not None
        if dat:
            tong += 1
        if not hoi_chu:
            continue
        chuoi = chuoi + 1 if dat else 0
    return tong, chuoi


def tien_do(conn: sqlite3.Connection, vai: str, now: datetime) -> dict:
    cap = cap_hien_tai(conn, vai)
    tong, chuoi = _dem(conn, vai)
    moc = now - timedelta(days=NGAY_SU_CO)
    su_co = sum(1 for t in _moc_su_co(conn, vai, now) if t > moc)
    row = _dong(conn, vai)
    t0 = _gio(row[1]) if row else None
    ngay = max(0, (now - t0).days) if t0 else 0

    len_duoc: int | None = None
    if cap == 1 and tong >= 5:
        len_duoc = 2
    elif cap == 2 and tong >= 10 and chuoi >= 3 and su_co == 0:
        len_duoc = 3
    elif cap == 3 and tong >= 20 and su_co == 0:
        len_duoc = 4
    elif cap == 4 and ngay >= NGAY_O_LV4 and su_co == 0:
        len_duoc = 5
    return {
        "cap": cap,
        "duyet_khong_sua": tong,
        "chuoi": chuoi,
        "su_co_14_ngay": su_co,
        "ngay_o_cap": ngay,
        "du_dieu_kien_len": len_duoc,
        "can_chu_cho_phep": len_duoc in (4, 5),
    }


def tu_len_cap(conn: sqlite3.Connection, vai: str, now: datetime) -> int | None:
    """Tự lên Lv.2 hoặc Lv.3 (mỗi lần một bậc). Trả cấp mới, hoặc None nếu không đổi."""
    len_duoc = tien_do(conn, vai, now)["du_dieu_kien_len"]
    if len_duoc not in (2, 3):
        return None
    _dat_cap(conn, vai, len_duoc, now)
    return len_duoc


def len_cap_co_chu(conn: sqlite3.Connection, vai: str, cap_moi: int, now: datetime) -> dict:
    """Lên Lv.4 hoặc Lv.5 chỉ khi đủ điều kiện và chủ đã đồng ý đúng cấp đó trong 7 ngày qua, sau sự cố gần nhất."""
    if cap_moi not in (4, 5):
        return {"ok": False, "ly_do": "Chỉ cấp 4 và cấp 5 mới cần chủ cho phép."}
    if tien_do(conn, vai, now)["du_dieu_kien_len"] != cap_moi:
        return {"ok": False, "ly_do": f"Chưa đủ điều kiện lên cấp {cap_moi}."}
    ma_bai = f"QC-CAP-{vai}-{cap_moi}"
    if trang_thai_bai(conn, ma_bai, "cap") != "dong_y":
        return {"ok": False, "ly_do": f"Anh/chị chưa cho phép lên cấp {cap_moi}."}
    luc = conn.execute(
        "SELECT luc FROM owner_approvals WHERE ma_bai = ? AND ma_bam = 'cap' AND hanh_dong = 'dong_y' ORDER BY id DESC LIMIT 1",
        (ma_bai,),
    ).fetchone()
    t_duyet = _gio(luc[0]) if luc else None
    if t_duyet is None or now - t_duyet > timedelta(days=NGAY_HAN_CHO_PHEP):
        return {"ok": False, "ly_do": f"Lời cho phép lên cấp {cap_moi} đã quá {NGAY_HAN_CHO_PHEP} ngày, "
                                      "cần anh/chị cho phép lại."}
    moc = _moc_su_co(conn, vai, now)
    if moc and (t_duyet is None or t_duyet <= max(moc)):
        return {"ok": False, "ly_do": f"Từ lần anh/chị cho phép trước đã có sự cố, nên cần anh/chị cho phép lại lên cấp {cap_moi}."}
    _dat_cap(conn, vai, cap_moi, now)
    return {"ok": True, "cap": cap_moi}


def ghi_su_co(conn: sqlite3.Connection, vai: str, ly_do: str, now: datetime) -> None:
    """Chỉ ghi mốc sự cố (ISO) vào `su_co:<vai>`, không đổi cấp. Là khuôn sự cố duy nhất của phòng quảng cáo."""
    from ai_office.quang_cao import so

    so.ensure_schema(conn)
    ds = _ds_su_co(conn, vai)
    if ds == [None]:
        ds = []  # giá trị hỏng được thay bằng sự cố mới này
    ds.append(_iso(now))
    conn.execute(
        "INSERT INTO qc_trang_thai (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (f"su_co:{vai}", json.dumps(ds)),
    )
    conn.commit()


def su_co(conn: sqlite3.Connection, vai: str, ly_do: str, now: datetime) -> int:
    """Ghi một sự cố; cấp trên 3 thì hạ về 3. Trả cấp mới."""
    khoi_tao(conn, vai, now)
    ghi_su_co(conn, vai, ly_do, now)
    cap = cap_hien_tai(conn, vai)
    moi = min(cap, 3)
    conn.execute(
        """
        UPDATE skill_trust_levels
        SET trust_level = ?, total_demotions = total_demotions + 1, last_demotion_reason = ?, updated_at = ?
        WHERE agent_slug = ? AND skill_name = ?
        """,
        (moi, ly_do, _iso(now), vai, KY_NANG),
    )
    conn.commit()
    return moi
