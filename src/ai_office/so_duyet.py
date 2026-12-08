"""Sổ duyệt của chủ shop và sổ đăng bài fanpage (bảng trong office_brain.db, chỉ nối thêm).

Lời đồng ý gắn với đúng bản nội dung (`ma_bam`): chú thích hay tệp đổi thì mã băm đổi và bài quay về "chờ".
Hook trình duyệt chỉ cho hẹn giờ bài có `trang_thai_bai(...) == "dong_y"` theo mã băm hiện tại.
"""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path

from .bai_tuan import VN_TZ, BaiDang, _gio_vn, content_hash, load_week, monday_of, tuan_mac_dinh
from .text_vn import nfc

HANH_DONG = ("dong_y", "bo", "sua", "hoan_tac")
TRANG_THAI_DANG = ("dang_hen", "da_hen", "da_len", "loi", "gui_chu_tu_dang", "go_khoi_lich")
HOAN_TAC_GIAY = 10
# Một dòng nào trong số này (sau lần gỡ khỏi lịch gần nhất) chặn hẹn giờ mọi bản của bài; "loi" một mình không chặn.
TRANG_THAI_CHAN = ("dang_hen", "da_hen", "da_len", "gui_chu_tu_dang")

_KHOA_TAM_DUNG = "tam_dung"
_KHOA_LY_DO = "tam_dung_ly_do"


def bay_gio() -> datetime:
    """Đồng hồ của sổ; test thay hàm này (monkeypatch) để không phụ thuộc ngày thật."""
    return datetime.now(VN_TZ)


def _gio(t: datetime | None) -> datetime:
    if t is None:
        return bay_gio()
    if t.tzinfo is None:
        return t.replace(tzinfo=VN_TZ)
    return t


def ensure_so_duyet_schema(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS owner_approvals (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_bai TEXT NOT NULL,
            ma_bam TEXT NOT NULL DEFAULT '',
            hanh_dong TEXT NOT NULL,
            ghi_chu TEXT NOT NULL DEFAULT '',
            giay_xem INTEGER NOT NULL DEFAULT 0,
            da_xac_nhan_gia INTEGER NOT NULL DEFAULT 0,
            nguon TEXT NOT NULL DEFAULT 'web',
            luc TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_owner_approvals_bai ON owner_approvals (ma_bai, ma_bam, id)")
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS fanpage_post_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            ma_bai TEXT NOT NULL,
            ma_bam TEXT NOT NULL DEFAULT '',
            trang_thai TEXT NOT NULL,
            gio_dang TEXT NOT NULL DEFAULT '',
            link TEXT NOT NULL DEFAULT '',
            ghi_chu TEXT NOT NULL DEFAULT '',
            luc TEXT NOT NULL
        )
        """
    )
    conn.execute("CREATE INDEX IF NOT EXISTS idx_fanpage_post_log_bai ON fanpage_post_log (ma_bai, id)")
    conn.execute("CREATE TABLE IF NOT EXISTS owner_settings (khoa TEXT PRIMARY KEY, gia_tri TEXT NOT NULL DEFAULT '')")


def record(
    conn: sqlite3.Connection,
    *,
    ma_bai: str,
    ma_bam: str,
    hanh_dong: str,
    ghi_chu: str = "",
    giay_xem: int = 0,
    da_xac_nhan_gia: bool = False,
    nguon: str = "web",
    now: datetime | None = None,
) -> int:
    """Ghi một dòng vào sổ duyệt. Hoàn tác chỉ được trong 10 giây sau lần đồng ý mới nhất (ValueError nếu quá)."""
    ensure_so_duyet_schema(conn)
    if hanh_dong not in HANH_DONG:
        raise ValueError(f"Hành động không hợp lệ: {hanh_dong!r}")
    t = _gio(now)
    if hanh_dong == "hoan_tac":
        last = conn.execute(
            "SELECT hanh_dong, luc FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? ORDER BY id DESC LIMIT 1",
            (ma_bai, ma_bam),
        ).fetchone()
        if last is None or last[0] != "dong_y":
            raise ValueError("Bài này chưa có lần đồng ý nào để hoàn tác")
        if t - _gio(datetime.fromisoformat(last[1])) > timedelta(seconds=HOAN_TAC_GIAY):
            raise ValueError("Đã quá 10 giây, không hoàn tác được nữa")
    cur = conn.execute(
        """
        INSERT INTO owner_approvals (ma_bai, ma_bam, hanh_dong, ghi_chu, giay_xem, da_xac_nhan_gia, nguon, luc)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            ma_bai,
            ma_bam,
            hanh_dong,
            nfc(ghi_chu or "").strip(),
            max(0, int(giay_xem or 0)),
            1 if da_xac_nhan_gia else 0,
            nguon or "web",
            t.isoformat(timespec="seconds"),
        ),
    )
    conn.commit()
    return int(cur.lastrowid)


def trang_thai_bai(conn: sqlite3.Connection, ma_bai: str, ma_bam: str) -> str:
    """"cho" | "dong_y" | "bo" | "sua", theo dòng mới nhất của đúng bản nội dung này."""
    ensure_so_duyet_schema(conn)
    row = conn.execute(
        "SELECT hanh_dong FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? ORDER BY id DESC LIMIT 1",
        (ma_bai, ma_bam),
    ).fetchone()
    if row is None or row[0] == "hoan_tac":
        return "cho"
    return str(row[0])


def ghi_dang(
    conn: sqlite3.Connection,
    *,
    ma_bai: str,
    ma_bam: str,
    trang_thai: str,
    gio_dang: str = "",
    link: str = "",
    ghi_chu: str = "",
) -> int:
    ensure_so_duyet_schema(conn)
    if trang_thai not in TRANG_THAI_DANG:
        raise ValueError(f"Trạng thái đăng không hợp lệ: {trang_thai!r}")
    cur = conn.execute(
        """
        INSERT INTO fanpage_post_log (ma_bai, ma_bam, trang_thai, gio_dang, link, ghi_chu, luc)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (ma_bai, ma_bam, trang_thai, gio_dang or "", link or "", nfc(ghi_chu or ""), bay_gio().isoformat(timespec="seconds")),
    )
    conn.commit()
    return int(cur.lastrowid)


def trang_thai_dang(conn: sqlite3.Connection, ma_bai: str) -> str | None:
    """Trạng thái đăng ở dòng mới nhất của bài, hoặc None."""
    ensure_so_duyet_schema(conn)
    row = conn.execute(
        "SELECT trang_thai FROM fanpage_post_log WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (ma_bai,)
    ).fetchone()
    return None if row is None else str(row[0])


def lan_len_gan_nhat(conn: sqlite3.Connection, ma_bai: str) -> tuple[str, str] | None:
    """(gio_dang, link) của dòng "da_len" mới nhất, hoặc None."""
    ensure_so_duyet_schema(conn)
    row = conn.execute(
        "SELECT gio_dang, link FROM fanpage_post_log WHERE ma_bai = ? AND trang_thai = 'da_len' ORDER BY id DESC LIMIT 1",
        (ma_bai,),
    ).fetchone()
    return None if row is None else (str(row[0]), str(row[1]))


def set_paused(conn: sqlite3.Connection, bat: bool, ly_do: str = "") -> None:
    ensure_so_duyet_schema(conn)
    conn.execute(
        "INSERT INTO owner_settings (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (_KHOA_TAM_DUNG, "1" if bat else "0"),
    )
    conn.execute(
        "INSERT INTO owner_settings (khoa, gia_tri) VALUES (?, ?) ON CONFLICT(khoa) DO UPDATE SET gia_tri = excluded.gia_tri",
        (_KHOA_LY_DO, nfc(ly_do or "").strip() if bat else ""),
    )
    conn.commit()


def paused(conn: sqlite3.Connection) -> tuple[bool, str]:
    ensure_so_duyet_schema(conn)
    rows = dict(
        conn.execute("SELECT khoa, gia_tri FROM owner_settings WHERE khoa IN (?, ?)", (_KHOA_TAM_DUNG, _KHOA_LY_DO)).fetchall()
    )
    return rows.get(_KHOA_TAM_DUNG) == "1", str(rows.get(_KHOA_LY_DO, ""))


def bai_cho(conn: sqlite3.Connection, root: Path, now: datetime) -> list[BaiDang]:
    """Bài của tuần mặc định đang chờ chủ đồng ý và chưa đến giờ đăng, xếp theo giờ đăng."""
    now = _gio(now)
    try:
        tuan = load_week(root, tuan_mac_dinh(root, now.astimezone(VN_TZ).date()))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []
    out = [
        b
        for b in tuan
        if _gio_vn(b.gio_dang) > now and trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) == "cho"
    ]
    out.sort(key=lambda b: _gio_vn(b.gio_dang))
    return out


KET_SAU_PHUT = 30
KET_TRONG_NGAY = 14


def bai_hai_tuan(root: Path, now: datetime) -> list[BaiDang]:
    """Bài của tuần này và tuần sau (lô tuần nào hỏng hoặc vắng thì bỏ qua), xếp theo giờ đăng."""
    thu_hai = monday_of(_gio(now).astimezone(VN_TZ).date())
    out: list[BaiDang] = []
    for monday in (thu_hai, thu_hai + timedelta(days=7)):
        try:
            out.extend(load_week(root, monday))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    out.sort(key=lambda b: _gio_vn(b.gio_dang))
    return out


def bai_cua_phieu(root: Path, ma_phieu: str, now: datetime | None = None) -> list[BaiDang]:
    """Mọi bài mang mã phiếu này trong lô tuần này và tuần sau (rỗng nếu mã trống)."""
    ma = (ma_phieu or "").strip()
    if not ma:
        return []
    return [b for b in bai_hai_tuan(root, now or bay_gio()) if b.ma_phieu.strip() == ma]


def phieu_co_bai(root: Path, ma_phieu: str) -> bool:
    """Phiếu việc này sinh ra bài trong lô tuần hiện hành (duyệt ở thẻ Tuần này, không duyệt ở phiếu)."""
    return bool(bai_cua_phieu(root, ma_phieu))


def de_xuat_cua_bai_dang(conn: sqlite3.Connection, root: Path, decision_id: str | None = None) -> set[str]:
    """Mã đề xuất (in hoa) gắn với phiếu bài đăng còn phải duyệt; phiếu đã `done`/`awaiting_ops` thì không tính.
    Cho `decision_id` thì chỉ xét mã đó."""
    sql = "SELECT task_code, decision_id FROM office_tasks WHERE decision_id IS NOT NULL AND TRIM(decision_id) != '' AND status NOT IN ('done', 'awaiting_ops')"
    args: tuple = ()
    if decision_id:
        sql += " AND UPPER(decision_id) = UPPER(?)"
        args = (decision_id,)
    try:
        rows = conn.execute(sql, args).fetchall()
    except sqlite3.Error:
        return set()
    if not rows:
        return set()
    ma_co_bai = {b.ma_phieu.strip() for b in bai_hai_tuan(root, bay_gio()) if b.ma_phieu.strip()}
    return {str(r[1]).strip().upper() for r in rows if str(r[0]).strip() in ma_co_bai}


def bai_ket(conn: sqlite3.Connection, now: datetime) -> list[dict[str, str]]:
    """Bài có thể chưa hẹn giờ được: dòng mới nhất của (ma_bai, ma_bam) là "dang_hen" quá 30 phút, hoặc là "loi".

    Chỉ xét dòng trong 14 ngày gần đây. Mỗi phần tử: ma_bai, ma_bam, trang_thai, luc (ISO).
    """
    ensure_so_duyet_schema(conn)
    now = _gio(now)
    rows = conn.execute(
        """
        SELECT ma_bai, ma_bam, trang_thai, luc FROM fanpage_post_log
        WHERE id IN (SELECT MAX(id) FROM fanpage_post_log GROUP BY ma_bai, ma_bam)
        ORDER BY id
        """
    ).fetchall()
    out: list[dict[str, str]] = []
    for ma_bai, ma_bam, trang_thai, luc in rows:
        if trang_thai not in ("dang_hen", "loi"):
            continue
        try:
            t = _gio(datetime.fromisoformat(str(luc)))
        except ValueError:
            continue
        if now - t > timedelta(days=KET_TRONG_NGAY):
            continue
        if trang_thai == "dang_hen" and now - t <= timedelta(minutes=KET_SAU_PHUT):
            continue
        out.append({"ma_bai": str(ma_bai), "ma_bam": str(ma_bam), "trang_thai": str(trang_thai), "luc": str(luc)})
    return out


def dong_cuoi(conn: sqlite3.Connection, trang_thai: str, now: datetime, trong_ngay: int = KET_TRONG_NGAY) -> list[dict[str, str]]:
    """Các (ma_bai, ma_bam) mà dòng mới nhất trong sổ đăng có `trang_thai` này, trong `trong_ngay` ngày gần đây."""
    ensure_so_duyet_schema(conn)
    now = _gio(now)
    rows = conn.execute(
        """
        SELECT ma_bai, ma_bam, trang_thai, gio_dang, luc FROM fanpage_post_log
        WHERE id IN (SELECT MAX(id) FROM fanpage_post_log GROUP BY ma_bai, ma_bam)
        ORDER BY id
        """
    ).fetchall()
    out: list[dict[str, str]] = []
    for ma_bai, ma_bam, st, gio_dang, luc in rows:
        if st != trang_thai:
            continue
        try:
            if now - _gio(datetime.fromisoformat(str(luc))) > timedelta(days=trong_ngay):
                continue
        except ValueError:
            continue
        out.append({"ma_bai": str(ma_bai), "ma_bam": str(ma_bam), "gio_dang": str(gio_dang), "luc": str(luc)})
    return out


def bai_bi_chan(conn: sqlite3.Connection, ma_bai: str, ma_bam: str | None = None) -> str | None:
    """Trạng thái chặn hẹn giờ của bài, hoặc None.

    Xét các dòng sổ đăng của `ma_bai` (mọi `ma_bam`) viết SAU dòng "go_khoi_lich" mới nhất của bài. Có dòng nào thuộc
    `TRANG_THAI_CHAN` thì mọi bản của bài bị chặn (đã hẹn bản cũ thì bản sửa không được hẹn thêm). Truyền `ma_bam` để chỉ xét
    các dòng của đúng bản đó.
    """
    ensure_so_duyet_schema(conn)
    row = conn.execute(
        "SELECT MAX(id) FROM fanpage_post_log WHERE ma_bai = ? AND trang_thai = 'go_khoi_lich'", (ma_bai,)
    ).fetchone()
    sau = int(row[0]) if row and row[0] is not None else 0
    sql = (
        "SELECT trang_thai FROM fanpage_post_log WHERE ma_bai = ? AND id > ? "
        f"AND trang_thai IN ({','.join('?' * len(TRANG_THAI_CHAN))})"
    )
    args: list[object] = [ma_bai, sau, *TRANG_THAI_CHAN]
    if ma_bam is not None:
        sql += " AND ma_bam = ?"
        args.append(ma_bam)
    r = conn.execute(sql + " ORDER BY id DESC LIMIT 1", args).fetchone()
    return None if r is None else str(r[0])
