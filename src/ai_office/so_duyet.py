"""Sổ duyệt của chủ shop và sổ đăng bài fanpage (bảng trong office_brain.db, chỉ nối thêm).

Lời đồng ý gắn với đúng bản nội dung (`ma_bam`): chú thích, giờ đăng hay tệp đổi thì mã băm đổi và bài quay về "chờ".
Hook trình duyệt chỉ cho hẹn giờ bài có `trang_thai_bai(...) == "dong_y"` theo mã băm hiện tại.
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

from .bai_tuan import (
    VN_TZ,
    BaiDang,
    _gio_vn,
    cac_tuan_hien,
    content_hash,
    content_hash_hien_thi,
    load_week,
    monday_of,
)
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


def bai_dang_hien(root: Path, now: datetime) -> list[BaiDang]:
    """Bài của các tuần trang chủ shop đang hiện (`cac_tuan_hien`); lô tuần nào hỏng hay vắng thì bỏ qua."""
    out: list[BaiDang] = []
    for monday in cac_tuan_hien(root, _gio(now)):
        try:
            out.extend(load_week(root, monday))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def bai_cho(conn: sqlite3.Connection, root: Path, now: datetime, *, hien_thi: bool = False) -> list[BaiDang]:
    """Bài đang chờ chủ đồng ý và chưa đến giờ đăng, xếp theo giờ đăng.

    Tính các tuần trang đang hiện: tuần này; Chủ nhật từ 17:00 có lô tuần sau thì thêm cả tuần sau
    (bài Chủ nhật tối của tuần này vẫn được đếm).
    """
    now = _gio(now)
    bam = content_hash_hien_thi if hien_thi else content_hash  # hien_thi: chỉ để đếm, vẽ web
    out = [
        b
        for b in bai_dang_hien(root, now)
        if _gio_vn(b.gio_dang) > now and trang_thai_bai(conn, b.ma_bai, bam(root, b)) == "cho"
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


TRANG_THAI_DANG_HEN = ("dang_hen", "da_hen", "gui_chu_tu_dang")


def bai_dang_hen(conn: sqlite3.Connection, root: Path, now: datetime) -> list[BaiDang]:
    """Bài tuần này và tuần sau chưa tới giờ đăng mà vẫn nằm trong tay Facebook hay người đăng tay.

    Dòng chặn mới nhất của bài (sau lần `go_khoi_lich` gần nhất, mọi bản) là `dang_hen`, `da_hen` hay `gui_chu_tu_dang`.
    Bài đã lên (`da_len`) hay đã quá giờ thì không còn gỡ được nên không tính.
    """
    now = _gio(now)
    return [
        b
        for b in bai_hai_tuan(root, now)
        if _gio_vn(b.gio_dang) > now and bai_bi_chan(conn, b.ma_bai) in TRANG_THAI_DANG_HEN
    ]


def quyet_moi_nhat(conn: sqlite3.Connection, ma_bai: str) -> str | None:
    """Việc chủ quyết gần nhất với bài (mọi bản): "dong_y", "bo", "sua", "hoan_tac", hoặc None."""
    ensure_so_duyet_schema(conn)
    row = conn.execute(
        "SELECT hanh_dong FROM owner_approvals WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (ma_bai,)
    ).fetchone()
    return None if row is None else str(row[0])


def gio_da_co_bai(conn: sqlite3.Connection, cac_bai: list[BaiDang]) -> dict[datetime, BaiDang]:
    """Giờ đăng -> bài đã nằm trong lịch Facebook (hay đang hẹn dở) ở đúng giờ đó. Mỗi giờ máy chỉ hẹn một bài."""
    return {_gio_vn(b.gio_dang): b for b in cac_bai if trang_thai_dang(conn, b.ma_bai) in TRANG_THAI_DANG_HEN}


def bai_giu_gio(conn: sqlite3.Connection, root: Path, bai: BaiDang, now: datetime) -> tuple[BaiDang, bool] | None:
    """(bài khác đang giữ đúng giờ đăng của `bai`, chủ đã bảo gỡ bài đó chưa), hoặc None khi giờ còn trống."""
    cu = gio_da_co_bai(conn, bai_hai_tuan(root, now)).get(_gio_vn(bai.gio_dang))
    if cu is None or cu.ma_bai == bai.ma_bai:
        return None
    return cu, quyet_moi_nhat(conn, cu.ma_bai) == "bo"


@dataclass(frozen=True)
class KetGio:
    """Bài `moi` chủ đã đồng ý mà không vào lượt hẹn giờ được, vì bài `cu` còn giữ đúng giờ đó."""

    moi: BaiDang
    cu: BaiDang
    dang_go: bool


def bai_ket_gio(conn: sqlite3.Connection, root: Path, now: datetime, *, hien_thi: bool = False) -> list[KetGio]:
    now = _gio(now)
    bam = content_hash_hien_thi if hien_thi else content_hash
    cac_bai = bai_hai_tuan(root, now)
    giu = gio_da_co_bai(conn, cac_bai)
    ra: list[KetGio] = []
    for b in cac_bai:
        cu = giu.get(_gio_vn(b.gio_dang))
        if cu is None or cu.ma_bai == b.ma_bai or _gio_vn(b.gio_dang) <= now or bai_bi_chan(conn, b.ma_bai) is not None:
            continue
        if trang_thai_bai(conn, b.ma_bai, bam(root, b)) == "dong_y":
            ra.append(KetGio(b, cu, quyet_moi_nhat(conn, cu.ma_bai) == "bo"))
    return ra


def ban_duyet_moi_nhat(conn: sqlite3.Connection, ma_bai: str) -> str | None:
    """Mã băm của lần chủ đồng ý mới nhất của bài (mọi bản), hoặc None nếu chưa từng đồng ý."""
    ensure_so_duyet_schema(conn)
    row = conn.execute(
        "SELECT ma_bam FROM owner_approvals WHERE ma_bai = ? AND hanh_dong = 'dong_y' ORDER BY id DESC LIMIT 1",
        (ma_bai,),
    ).fetchone()
    return None if row is None else str(row[0])


def bai_cua_phieu(root: Path, ma_phieu: str, now: datetime | None = None) -> list[BaiDang]:
    """Mọi bài mang mã phiếu này trong lô tuần này và tuần sau (rỗng nếu mã trống)."""
    ma = (ma_phieu or "").strip()
    if not ma:
        return []
    return [b for b in bai_hai_tuan(root, now or bay_gio()) if b.ma_phieu.strip() == ma]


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
