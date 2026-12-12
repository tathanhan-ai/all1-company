"""Lượt chạy của từng vai (`ai_office.luot_chay`).

Một lượt chạy là một quãng làm việc của đoạn chat một vai: từ lúc nhận lời đánh thức (hoặc chủ gõ vào đoạn chat)
tới lúc `Stop`. Hook `truc_ban_hook` mở và đóng lượt; web chỉ đọc. Lượt mà đoạn chat bị đóng giữa chừng thì
`don_luot_bi_ngat` đổi thành `bi_ngat`.
"""
from __future__ import annotations

import datetime as dt
import json
import sqlite3
from collections.abc import Mapping
from typing import Any

from .bai_tuan import VN_TZ
from .desktop_bridge import BUSY_STALE_SEC, CHAT_CLOSED_STATE, _parse_ts
from .hang_viec import NHAN_LY_DO
from .memory_store import now_iso
from .phieu_kho import ghi_hoat_dong
from .text_vn import nfc

LY_DO_LUOT_CHAY = (
    "giao_viec",
    "binh_luan_chu",
    "bi_tra_ve",
    "viec_con_xong",
    "het_bi_chan",
    "co_viec_ket",
    "kiem_tin_khach",
    "lich_tu_chay",
    "phieu_dung_yen",
    "chay_ngay",
    "chu_go",
    "khac",
)
KET_QUA = ("dang_chay", "thanh_cong", "loi", "bi_ngat", "khong_co_viec")
NHAN_KET_QUA: dict[str, str] = {
    "dang_chay": "Đang chạy",
    "thanh_cong": "Thành công",
    "loi": "Lỗi",
    "bi_ngat": "Bị ngắt",
    "khong_co_viec": "Không có việc",
}
TOM_TAT_TOI_DA = 300
SO_NGAY_BIEU_DO = 14

_SCHEMA = """
CREATE TABLE IF NOT EXISTS luot_chay (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    vai TEXT NOT NULL,
    session_id TEXT NOT NULL,
    local_id TEXT,
    ma_phieu TEXT,
    ly_do TEXT NOT NULL,
    bat_dau_luc TEXT NOT NULL,
    ket_thuc_luc TEXT,
    ket_qua TEXT NOT NULL DEFAULT 'dang_chay',
    so_cong_cu INTEGER NOT NULL DEFAULT 0,
    tom_tat TEXT NOT NULL DEFAULT '',
    khong_co_viec INTEGER NOT NULL DEFAULT 0
);
CREATE INDEX IF NOT EXISTS idx_luot_chay_vai ON luot_chay(vai, id);
CREATE INDEX IF NOT EXISTS idx_luot_chay_phien ON luot_chay(session_id, ket_qua);
CREATE INDEX IF NOT EXISTS idx_luot_chay_phieu ON luot_chay(ma_phieu);
"""


def ensure_luot_chay_schema(conn: sqlite3.Connection) -> None:
    """Bảng `luot_chay` và chỉ mục; chạy lại nhiều lần vẫn an toàn."""
    conn.executescript(_SCHEMA)
    conn.commit()


def _dang_chay(conn: sqlite3.Connection, session_id: str) -> dict[str, Any] | None:
    cu = conn.execute(
        "SELECT * FROM luot_chay WHERE session_id = ? AND ket_qua = 'dang_chay' ORDER BY id DESC LIMIT 1",
        (str(session_id or ""),),
    )
    cot = [d[0] for d in cu.description or []]
    r = cu.fetchone()
    return None if r is None else dict(zip(cot, tuple(r)))


def luot_dang_chay(conn: sqlite3.Connection, session_id: str) -> dict[str, Any] | None:
    """Lượt `dang_chay` của phiên (dạng dict), hoặc None."""
    return _dang_chay(conn, session_id)


def bat_dau_luot(
    conn: sqlite3.Connection,
    *,
    vai: str,
    session_id: str,
    ly_do: str,
    ma_phieu: str | None = None,
    local_id: str | None = None,
    luc: str | None = None,
) -> int:
    """Mở lượt; phiên đã có lượt đang chạy thì trả lượt đó (điền phiếu nếu lượt chưa có)."""
    sid = str(session_id or "").strip()
    ma = nfc(str(ma_phieu)) if ma_phieu else None
    cu = _dang_chay(conn, sid)
    if cu is not None:
        if ma and not cu.get("ma_phieu"):
            conn.execute("UPDATE luot_chay SET ma_phieu = ? WHERE id = ?", (ma, int(cu["id"])))
            conn.commit()
        return int(cu["id"])
    lydo = ly_do if ly_do in LY_DO_LUOT_CHAY else "khac"
    cur = conn.execute(
        "INSERT INTO luot_chay (vai, session_id, local_id, ma_phieu, ly_do, bat_dau_luc) VALUES (?, ?, ?, ?, ?, ?)",
        (nfc(str(vai or "")).strip().lower(), sid, nfc(local_id) if local_id else None, ma, lydo, luc or now_iso()),
    )
    conn.commit()
    return int(cur.lastrowid)


def gan_phieu(conn: sqlite3.Connection, *, session_id: str, ma_phieu: str) -> None:
    """Gắn phiếu cuối cùng vai chạm vào lượt đang chạy của phiên."""
    if not ma_phieu:
        return
    conn.execute(
        "UPDATE luot_chay SET ma_phieu = ? WHERE session_id = ? AND ket_qua = 'dang_chay'",
        (nfc(str(ma_phieu)), str(session_id or "")),
    )
    conn.commit()


def danh_dau_khong_co_viec(conn: sqlite3.Connection, *, session_id: str) -> None:
    conn.execute(
        "UPDATE luot_chay SET khong_co_viec = 1 WHERE session_id = ? AND ket_qua = 'dang_chay'",
        (str(session_id or ""),),
    )
    conn.commit()


def ket_thuc_luot(
    conn: sqlite3.Connection,
    *,
    session_id: str,
    tom_tat: str = "",
    so_cong_cu: int = 0,
    loi: bool = False,
    luc: str | None = None,
) -> int | None:
    """Đóng lượt đang chạy của phiên; không có lượt thì None."""
    cu = _dang_chay(conn, session_id)
    if cu is None:
        return None
    ma = str(cu.get("ma_phieu") or "")
    if loi:
        ket_qua = "loi"
    elif int(cu.get("khong_co_viec") or 0) and not ma:
        ket_qua = "khong_co_viec"
    else:
        ket_qua = "thanh_cong"
    gon = nfc(" ".join(str(tom_tat or "").split()))[:TOM_TAT_TOI_DA]
    id_ = int(cu["id"])
    conn.execute(
        "UPDATE luot_chay SET ket_qua = ?, ket_thuc_luc = ?, so_cong_cu = ?, tom_tat = ? WHERE id = ?",
        (ket_qua, luc or now_iso(), max(0, int(so_cong_cu)), gon, id_),
    )
    conn.commit()  # đóng lượt trước: dòng nhật ký lỗi không được làm lượt treo "đang chạy"
    if ma:
        try:
            ghi_hoat_dong(conn, ma, "luot_chay", tac_gia=str(cu["vai"]), den=ket_qua, chi_tiet={"id": id_})
            conn.commit()
        except Exception:  # noqa: BLE001
            try:
                conn.rollback()
            except sqlite3.Error:
                pass
    return id_


def dem_cong_cu(transcript_path: str, tu_luc: str) -> tuple[int, bool]:
    """(số khối `tool_use` của dòng assistant, có dòng `isApiErrorMessage`) từ mốc `tu_luc` trở đi."""
    moc = _parse_ts(tu_luc)
    if not transcript_path or moc is None:
        return 0, False
    if moc.tzinfo is None:
        moc = moc.replace(tzinfo=dt.timezone.utc)
    so, loi = 0, False
    try:
        with open(transcript_path, encoding="utf-8", errors="replace") as f:
            for dong in f:
                dong = dong.strip()
                if not dong.startswith("{"):
                    continue
                try:
                    o = json.loads(dong)
                except ValueError:
                    continue
                if not isinstance(o, dict):
                    continue
                luc = _parse_ts(str(o.get("timestamp") or ""))
                if luc is None:
                    continue
                if luc.tzinfo is None:
                    luc = luc.replace(tzinfo=dt.timezone.utc)
                if luc < moc:
                    continue
                if o.get("isApiErrorMessage") is True:
                    loi = True
                if o.get("type") != "assistant":
                    continue
                msg = o.get("message")
                noi_dung = msg.get("content") if isinstance(msg, dict) else None
                if isinstance(noi_dung, list):
                    so += sum(1 for b in noi_dung if isinstance(b, dict) and b.get("type") == "tool_use")
    except OSError:
        return 0, False
    return so, loi


def ngat_luot_cua_phien(conn: sqlite3.Connection, *, session_id: str, luc: str | None = None) -> int:
    """Tiến trình của đoạn chat vừa khởi động lại (`SessionStart` startup/resume): lượt đang chạy của phiên đã chết
    theo tiến trình cũ, thành `bi_ngat`. Trả số lượt đã đóng."""
    cur = conn.execute(
        "UPDATE luot_chay SET ket_qua = 'bi_ngat', ket_thuc_luc = ? WHERE session_id = ? AND ket_qua = 'dang_chay'",
        (luc or now_iso(), str(session_id or "").strip()),
    )
    conn.commit()
    return int(cur.rowcount or 0)


def don_luot_bi_ngat(conn: sqlite3.Connection, *, now: dt.datetime | None = None) -> int:
    """Lượt `dang_chay` mà đoạn chat đã đóng, hoặc quá `BUSY_STALE_SEC` không có tin gì, thành `bi_ngat`."""
    if now is None:
        now = dt.datetime.now(dt.timezone.utc)
    elif now.tzinfo is None:
        now = now.replace(tzinfo=dt.timezone.utc)
    dem = 0
    for r in conn.execute("SELECT id, session_id, bat_dau_luc FROM luot_chay WHERE ket_qua = 'dang_chay'").fetchall():
        id_, sid, bat_dau = int(r[0]), str(r[1]), _parse_ts(str(r[2]))
        if bat_dau is not None and bat_dau.tzinfo is None:
            bat_dau = bat_dau.replace(tzinfo=dt.timezone.utc)  # mốc không múi giờ (dòng cũ, ghi tay) coi là UTC
        try:
            b = conn.execute("SELECT state, last_seen FROM desktop_heartbeat WHERE session_id = ?", (sid,)).fetchone()
        except sqlite3.Error:
            b = None
        ngat = False
        moc = bat_dau
        if b is not None:
            if str(b[0] or "") == CHAT_CLOSED_STATE:
                ngat = True
            seen = _parse_ts(str(b[1] or ""))
            if seen is not None and (moc is None or seen.replace(tzinfo=seen.tzinfo or dt.timezone.utc) > moc):
                moc = seen
        if not ngat and moc is not None:
            if moc.tzinfo is None:
                moc = moc.replace(tzinfo=dt.timezone.utc)
            ngat = (now - moc).total_seconds() > BUSY_STALE_SEC
        if ngat:
            conn.execute(
                "UPDATE luot_chay SET ket_qua = 'bi_ngat', ket_thuc_luc = ? WHERE id = ? AND ket_qua = 'dang_chay'",
                (now.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat(), id_),
            )
            dem += 1
    if dem:
        conn.commit()
    return dem


def luot_dto(row: Mapping[str, Any], *, ten_vai: Mapping[str, str]) -> dict[str, Any]:
    """Đúng 13 khoá của `LuotChay` trong hợp đồng API."""
    vai = str(row["vai"])
    ly_do = str(row["ly_do"])
    ket_qua = str(row["ket_qua"])
    return {
        "id": int(row["id"]),
        "vai": vai,
        "ten_vai": str(ten_vai.get(vai) or vai),
        "ma_phieu": (str(row["ma_phieu"]) if row["ma_phieu"] else None),
        "ly_do": ly_do,
        "nhan_ly_do": NHAN_LY_DO.get(ly_do, NHAN_LY_DO["khac"]),
        "bat_dau_luc": str(row["bat_dau_luc"]),
        "ket_thuc_luc": (str(row["ket_thuc_luc"]) if row["ket_thuc_luc"] else None),
        "ket_qua": ket_qua,
        "nhan_ket_qua": NHAN_KET_QUA.get(ket_qua, ket_qua),
        "so_cong_cu": int(row["so_cong_cu"] or 0),
        "tom_tat": str(row["tom_tat"] or ""),
        "local_id": (str(row["local_id"]) if row["local_id"] else None),
    }


def liet_ke_luot(
    conn: sqlite3.Connection,
    *,
    ten_vai: Mapping[str, str],
    vai: str | None = None,
    ma_phieu: str | None = None,
    gioi_han: int = 20,
) -> list[dict[str, Any]]:
    """Lượt chạy, mới trước; lọc theo vai và/hoặc phiếu."""
    dk: list[str] = []
    args: list[Any] = []
    if vai:
        dk.append("vai = ?")
        args.append(nfc(vai).strip().lower())
    if ma_phieu:
        dk.append("ma_phieu = ?")
        args.append(nfc(ma_phieu))
    sql = "SELECT * FROM luot_chay" + (" WHERE " + " AND ".join(dk) if dk else "") + " ORDER BY id DESC LIMIT ?"
    args.append(max(1, min(200, int(gioi_han))))
    cu = conn.execute(sql, tuple(args))
    cot = [d[0] for d in cu.description or []]
    return [luot_dto(dict(zip(cot, tuple(r))), ten_vai=ten_vai) for r in cu.fetchall()]


def phieu_dang_chay(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute(
        "SELECT DISTINCT ma_phieu FROM luot_chay WHERE ket_qua = 'dang_chay' AND ma_phieu IS NOT NULL AND ma_phieu <> ''"
    ).fetchall()
    return {str(r[0]) for r in rows}


def vai_dang_chay(conn: sqlite3.Connection) -> set[str]:
    rows = conn.execute("SELECT DISTINCT vai FROM luot_chay WHERE ket_qua = 'dang_chay'").fetchall()
    return {str(r[0]) for r in rows}


def luot_theo_ngay(
    conn: sqlite3.Connection, *, vai: str | None = None, hom_nay: dt.date | None = None
) -> dict[str, dict[str, int]]:
    """Số lượt theo ngày bắt đầu (giờ Việt Nam) trong 14 ngày tới `hom_nay`; chỉ ngày có lượt.

    `thanh_cong` = thanh_cong + khong_co_viec; `loi` = loi + bi_ngat; lượt đang chạy không đếm.
    """
    hom_nay = hom_nay or dt.datetime.now(VN_TZ).date()
    tu = hom_nay - dt.timedelta(days=SO_NGAY_BIEU_DO - 1)
    sql = "SELECT bat_dau_luc, ket_qua FROM luot_chay WHERE ket_qua <> 'dang_chay'"
    args: tuple[Any, ...] = ()
    if vai:
        sql += " AND vai = ?"
        args = (nfc(vai).strip().lower(),)
    out: dict[str, dict[str, int]] = {}
    for bat_dau, ket_qua in conn.execute(sql, args).fetchall():
        t = _parse_ts(str(bat_dau))
        if t is None:
            continue
        if t.tzinfo is None:
            t = t.replace(tzinfo=dt.timezone.utc)
        ngay = t.astimezone(VN_TZ).date()
        if ngay < tu or ngay > hom_nay:
            continue
        o = out.setdefault(ngay.isoformat(), {"thanh_cong": 0, "loi": 0})
        o["thanh_cong" if ket_qua in ("thanh_cong", "khong_co_viec") else "loi"] += 1
    return out
