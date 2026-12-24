"""Sổ việc chờ chủ, đọc và duyệt theo số ngay trong đoạn chat CEO (`ai_office.so_cho_chu`, docs/36 mục 3: A5).

Có chủ chỉ nhắn với CEO trên Claude, không mở web: 20 phiếu chờ duyệt nằm trên web mà không ai biết (khách bản 5.3.62,
24/12/2026). CEO gọi `viec_cho_chu` lấy danh sách đánh số, chép vào cuối câu trả lời; chủ nhắn "duyệt 1, 3, bỏ 2"; CEO
ghi lệnh như thường rồi gọi `lam_theo_lenh(so=[1, 3])`.

Số nào là việc gì do máy giữ, không do CEO nhớ. Máy đọc lại câu chủ gõ xem chủ có thật sự duyệt đúng số đó không
(`so_duoc`); "duyệt hết" không gồm Làn Đỏ, việc Làn Đỏ phải gọi đúng số.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .text_vn import nfc

CONG_CU = "viec_cho_chu"
MOI_TRANG = 5
HAN_SO = dt.timedelta(hours=36)  # danh sách cũ hơn thì số không còn dùng được: chủ đang nói về danh sách nào?
NHAC_LAI = dt.timedelta(hours=20)

_SCHEMA = """
CREATE TABLE IF NOT EXISTS so_cho_chu (
    phien TEXT NOT NULL,
    so INTEGER NOT NULL,
    loai TEXT NOT NULL,
    ma TEXT NOT NULL,
    ban TEXT NOT NULL DEFAULT '',
    tieu_de TEXT NOT NULL,
    lan_do INTEGER NOT NULL DEFAULT 0,
    da_doc INTEGER NOT NULL DEFAULT 0,
    luc TEXT NOT NULL,
    PRIMARY KEY (phien, so)
);
"""

# Loại việc theo thứ tự đọc cho chủ, và việc nào duyệt được bằng số.
_THU_TU = ("can_chu", "cau_hoi", "lan_do", "bai", "ho_so", "de_xuat", "ket_qua", "so_tay", "ky_nang", "len_cap")
DUYET_BANG_SO = frozenset({"lan_do", "de_xuat", "ket_qua", "so_tay", "ho_so"})
_DAU = {
    "can_chu": "Đang kẹt, cần anh/chị",
    "cau_hoi": "Hỏi",
    "lan_do": "⚠ Duyệt (ra ngoài hoặc động tới tiền)",
    "bai": "Bài Fanpage chờ đồng ý",
    "ho_so": "Duyệt hồ sơ",
    "de_xuat": "Duyệt",
    "ket_qua": "Duyệt kết quả",
    "so_tay": "Duyệt sổ tay",
    "ky_nang": "Đề xuất chỉnh kỹ năng (duyệt trên web)",
    "len_cap": "Lên cấp (bấm trên web)",
}


@dataclass(frozen=True)
class Muc:
    loai: str
    ma: str
    tieu_de: str
    chi_tiet: str = ""
    ban: str = ""

    @property
    def lan_do(self) -> bool:
        return self.loai == "lan_do"


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)


_DUOI_DE_XUAT = re.compile(r"\s*\(Đã qua chấm chéo[^)]*\)\s*$")
_MA_DAU_DE_XUAT = re.compile(r"^\s*(?:`?\[[^\]]+\]`?\s*)+")


def tu_web(viec: Iterable[Mapping[str, Any]], de_xuat: Iterable[Mapping[str, Any]]) -> list[Muc]:
    """Gộp danh sách của web (`viec_cho_chu.viec_cho_chu`) với các đề xuất đang chờ."""
    ra: list[Muc] = []
    for d in de_xuat:
        if d.get("state") != "pending":
            continue
        ma = str(d.get("decision_id") or "").strip().upper()
        ten = _DUOI_DE_XUAT.sub("", _MA_DAU_DE_XUAT.sub("", nfc(str(d.get("proposal") or "")))).strip() or ma
        ra.append(Muc("lan_do" if ma.startswith("RED-") or "đỏ" in nfc(str(d.get("lane") or "")).lower() else "de_xuat", ma, ten))
    for v in viec:
        loai, _, con = str(v.get("khoa") or "").partition(":")
        if loai not in _THU_TU:
            continue  # hộp xin quyền, hộp của Claude Desktop: chủ đang ngồi ở đoạn chat thì tự thấy
        ma, _, ban = con.partition("|" if loai == "bai" else ":")
        ra.append(Muc(loai, ma, nfc(str(v.get("tieu_de") or ma)), nfc(str(v.get("chi_tiet") or "")), ban))
    # Khiếu nại của khách đứng đầu: chủ đọc năm dòng đầu, và đây là việc không được đợi.
    return sorted(ra, key=lambda m: (not (m.loai in ("cau_hoi", "can_chu") and "khiếu nại" in f"{m.tieu_de} {m.chi_tiet}".lower()), _THU_TU.index(m.loai)))


def lay(api: Any) -> list[Muc]:
    return tu_web(api.get("/api/v5/telegram/viec-cho").get("viec") or [], api.get("/api/decisions").get("decisions") or [])


def _dong(so: int, m: Muc) -> str:
    them = f" {m.chi_tiet}" if m.chi_tiet and m.loai in ("cau_hoi", "can_chu", "so_tay") else ""
    ma = f" ({m.ma})" if m.loai in ("lan_do", "de_xuat", "ket_qua", "bai") and m.ma not in m.tieu_de else ""
    return f"{so}. {_DAU[m.loai]}: {m.tieu_de}{ma}{'.' if them and m.tieu_de[-1:] not in '.?!' else ''}{them}"


def cat_so(conn: sqlite3.Connection, phien: str, ds: list[Muc], now: dt.datetime) -> None:
    ensure_schema(conn)
    conn.execute("DELETE FROM so_cho_chu WHERE phien = ?", (phien,))
    conn.executemany(
        "INSERT INTO so_cho_chu (phien, so, loai, ma, ban, tieu_de, lan_do, luc) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
        [(phien, i, m.loai, m.ma, m.ban, m.tieu_de, int(m.lan_do), now.isoformat()) for i, m in enumerate(ds, 1)],
    )
    conn.commit()


def trang(conn: sqlite3.Connection, phien: str, ds: list[Muc], tu: int, now: dt.datetime) -> dict[str, Any]:
    """Một trang danh sách. Trang đầu cất lại số; trang sau dùng đúng số đã cất nên chủ duyệt được cả hai trang."""
    tu = max(1, tu)
    if tu == 1:
        cat_so(conn, phien, ds, now)
    else:
        ds = [Muc(r[0], r[1], r[2], "", r[3]) for r in conn.execute(
            "SELECT loai, ma, tieu_de, ban FROM so_cho_chu WHERE phien = ? ORDER BY so", (phien,))]
    hien = list(enumerate(ds, 1))[tu - 1 : tu - 1 + MOI_TRANG]
    conn.executemany("UPDATE so_cho_chu SET da_doc = 1 WHERE phien = ? AND so = ?", [(phien, i) for i, _ in hien])
    conn.commit()
    con_lai = max(0, len(ds) - (tu - 1) - len(hien))
    duyet = [i for i, m in hien if m.loai in DUYET_BANG_SO]
    vi_du = f"duyệt {', '.join(map(str, duyet[:2]))}" + (f", bỏ {duyet[2]}" if len(duyet) > 2 else "") if duyet else ""
    return {
        "ok": True,
        "tong": len(ds),
        "danh_sach": "\n".join(_dong(i, m) for i, m in hien),
        "con_lai": con_lai,
        "cach_lam": (
            "Không có việc nào chờ chủ." if not ds else
            "Chép nguyên các dòng này vào cuối câu trả lời, giữ đúng số."
            + (f" Mời chủ nhắn, ví dụ “{vi_du}”." if vi_du else "")
            + (f" Còn {con_lai} việc: nói số còn lại, chủ muốn xem thì gọi lại với tu={tu + len(hien)}." if con_lai else "")
            + " Chủ nhắn số thì ghi_lenh_chu với đúng câu đó, rồi lam_theo_lenh với so=[…]. Mục “Hỏi”: chủ trả lời bằng"
            " lời thì ghi_lenh_chu rồi lam_theo_lenh(loai=\"tra_loi\", so=[số đó]); máy chuyển câu trả lời tới đúng nhân sự."
        ),
    }


# --- đọc câu chủ nhắn: số nào được duyệt, số nào bỏ ---------------------------------------------------------------------

_TU = re.compile(
    r"(?P<so>(?<![\w.,/:-])\d{1,3}(?!\w|[.,/:]\d))"
    r"|(?<!\w)(?P<het>hết|tất cả|toàn bộ|het|tat ca|toan bo)(?!\w)"
    r"|(?<!\w)(?P<tru>trừ|ngoại trừ|riêng|còn|tru|rieng|con)(?!\w)"
    r"|(?<!\w)(?P<khoan>khoan|để sau|để lại|chưa|đừng|chờ|de sau|de lai|chua|dung)(?!\w)"
    r"|(?<!\w)(?P<bac_bo>bác bỏ|bác|bỏ|huỷ|hủy|không duyệt|bac bo|bac|bo|huy|khong duyet)(?!\w)"
    r"|(?<!\w)(?P<sua>sửa|chỉnh|sua|chinh)(?!\w)"
    r"|(?<!\w)(?P<duyet>duyệt|đồng ý|chốt|ok|oke|okay|được|cho làm|duyet|dong y|chot|duoc|cho lam)(?!\w)"
    r"|(?P<ngat>[.;!?\n])",
    re.IGNORECASE,
)
_THI = re.compile(r"\s*(?:thì|thi)(?!\w)", re.IGNORECASE)  # "2 thì sửa lại": động từ của số này đứng sau
_KHOANG = re.compile(r"(?<![\w.,/:-])(\d{1,3})\s*(?:-|–|đến|tới|den|toi)\s*(\d{1,3})(?!\w)", re.IGNORECASE)


def doc_so(cau: str) -> tuple[dict[int, str], str | None]:
    """({số: hành động}, hành động cho "hết"). Mỗi số theo động từ đứng gần nhất phía trước; "2 thì bỏ" cũng hiểu."""
    chu = _KHOANG.sub(
        lambda m: ", ".join(str(i) for i in range(int(m[1]), int(m[2]) + 1)) if 0 < int(m[2]) - int(m[1]) < 40 else m[0],
        nfc(cau or ""),
    )
    so: dict[int, str] = {}
    het: str | None = None
    dang = ""  # động từ đang có hiệu lực
    cho: list[int] = []  # số đứng trước động từ của nó: "1, 3 ok"
    co_dong_tu = False
    for m in _TU.finditer(chu):
        loai = str(m.lastgroup)
        if loai == "so":
            n = int(m["so"])
            if dang and not _THI.match(chu, m.end()):
                so[n] = dang
            else:
                cho.append(n)
        elif loai == "het":
            het = dang or "duyet"
        elif loai == "ngat":
            dang = ""
        elif loai == "tru":
            dang = "khoan" if het else ""  # "duyệt hết trừ 2": số 2 để lại; "duyệt 1, còn 2 thì bỏ": chờ động từ sau
        else:
            co_dong_tu = True
            for n in cho:
                so[n] = loai
            cho, dang = [], loai
    if cho and not co_dong_tu and not re.search(r"[^\W\d_]{3,}", chu):
        so.update({n: "duyet" for n in cho})  # chủ chỉ nhắn "1, 3"
    return so, het


def so_duoc(cau: str, hanh_dong: str, muc: Mapping[int, Mapping[str, Any]]) -> set[int]:
    """Các số mà câu của chủ thật sự bảo làm `hanh_dong`."""
    so, het = doc_so(cau)
    ra = {n for n, h in so.items() if h == hanh_dong}
    if het == hanh_dong:
        ra |= {n for n, r in muc.items() if n not in so and not r["lan_do"] and r["da_doc"] and r["loai"] in DUYET_BANG_SO}
    return ra


def cac_muc(conn: sqlite3.Connection, phien: str, now: dt.datetime) -> dict[int, dict[str, Any]]:
    """Danh sách số chủ đang nhìn thấy trong đoạn chat này; rỗng khi chưa đọc cho chủ hoặc đã quá cũ."""
    ensure_schema(conn)
    cur = conn.cursor()
    cur.row_factory = sqlite3.Row
    ra = {}
    for r in cur.execute("SELECT * FROM so_cho_chu WHERE phien = ?", (phien,)):
        try:
            luc = dt.datetime.fromisoformat(str(r["luc"]))
        except ValueError:
            continue
        if now - luc <= HAN_SO:
            ra[int(r["so"])] = dict(r)
    return ra


def xong(conn: sqlite3.Connection, phien: str, so: int) -> None:
    conn.execute("DELETE FROM so_cho_chu WHERE phien = ? AND so = ?", (phien, so))
    conn.commit()


# --- nhắc CEO đọc sổ cho chủ -------------------------------------------------------------------------------------------


def _dem(conn: sqlite3.Connection, cau: str) -> int:
    try:
        return int(conn.execute(cau).fetchone()[0])
    except sqlite3.Error:
        return 0


def dem_nhanh(conn: sqlite3.Connection) -> tuple[int, int, int]:
    """(phiếu chờ duyệt, câu hỏi chưa trả lời, phiếu kẹt cần chủ). Chỉ đếm trong kho: hook gọi mỗi lần chủ nhắn."""
    return (
        _dem(conn, "SELECT COUNT(*) FROM office_tasks WHERE status = 'awaiting_ceo'"),
        _dem(conn, "SELECT COUNT(*) FROM office_questions WHERE status IN ('pending', 'cho_web') AND nguoi_nhan = 'chu'"),
        _dem(conn, "SELECT COUNT(*) FROM office_tasks WHERE status = 'blocked' AND blocked_reason LIKE '%CHO_CHU%'"),
    )


def cau_nhac(conn: sqlite3.Connection, phien: str, now: dt.datetime) -> str:
    """Một câu cho CEO khi chủ vừa nhắn, hoặc rỗng: không có việc chờ, hay đã đọc trong 20 giờ qua mà không có gì mới."""
    duyet, hoi, ket = dem_nhanh(conn)
    ghi = _dem(conn, "SELECT COUNT(*) FROM loi_chu WHERE da_doc_lai = 0 AND hieu_luc = 1")
    if not duyet + hoi + ket + ghi:
        return ""
    ensure_schema(conn)
    r = conn.execute("SELECT MAX(luc), COUNT(*) FROM so_cho_chu WHERE phien = ?", (phien,)).fetchone()
    moi = _dem_moi(conn, str(r[0] or "")) if r[0] else 1
    if r[0] and not moi:
        try:
            if now - dt.datetime.fromisoformat(str(r[0])) < NHAC_LAI:
                return ""
        except ValueError:
            pass
    phan = [f"{n} {ten}" for n, ten in (
        (ket, "việc kẹt cần chủ"), (hoi, "câu hỏi của đội"), (duyet, "phiếu chờ duyệt"), (ghi, "điều vừa ghi cần đọc lại cho chủ"),
    ) if n]
    return (
        f"Sổ việc chờ chủ: {', '.join(phan)}. Trả lời việc chủ vừa nói trước; cuối câu trả lời thì gọi {CONG_CU} và chép "
        "danh sách cho chủ duyệt bằng số ngay tại đây."
    )


def _dem_moi(conn: sqlite3.Connection, tu: str) -> int:
    """Việc gấp phát sinh sau lần đọc trước: câu hỏi mới của đội, phiếu vừa kẹt chờ chủ."""
    try:
        moc = dt.datetime.fromisoformat(tu).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    except ValueError:
        return 1
    try:
        return int(conn.execute(
            "SELECT (SELECT COUNT(*) FROM office_questions WHERE status IN ('pending', 'cho_web') AND nguoi_nhan = 'chu' "
            "AND created_at > ?) + (SELECT COUNT(*) FROM office_tasks WHERE status = 'blocked' "
            "AND blocked_reason LIKE '%CHO_CHU%' AND updated_at > ?)", (moc, moc)).fetchone()[0])
    except sqlite3.Error:
        return 0


# --- chủ đang dùng cửa nào ------------------------------------------------------------------------------------------------

CLAUDE, WEB = "claude", "web"
_TEP_CUA = Path(".memory") / "cua-chu.json"
_CUA_CON_MOI = dt.timedelta(days=7)


def ghi_cua_claude(root: Path, now: dt.datetime) -> None:
    """Hook gọi khi chủ tự gõ trong đoạn chat CEO."""
    from .thay_tep import thay_tep

    tep = Path(root) / _TEP_CUA
    tep.parent.mkdir(parents=True, exist_ok=True)
    tam = tep.with_name(f"{tep.name}.tmp")
    tam.write_text(json.dumps({"claude": now.isoformat()}), encoding="utf-8")
    thay_tep(tam, tep)


def chu_dang_nhan_o_day(conn: sqlite3.Connection, phien: str, now: dt.datetime) -> dt.datetime | None:
    """Lúc chủ gõ câu mở lượt đang chạy của đoạn chat này, None khi lượt do máy, do lệnh web hay do đoạn chat khác mở.

    Đoạn chat Trực ban có thể nhận lệnh web ngay trong một lượt chủ đã mở từ trước: lệnh web tới sau câu chủ gõ thì chủ
    đang ở web."""
    from .lenh_chu import loi_chu_trong_luot

    luc = max((t for x in loi_chu_trong_luot(phien, now) if (t := _doc_gio(x.luc)) is not None), default=None)
    if luc is None:
        return None
    try:
        r = conn.execute(
            "SELECT MAX(delivered_at) FROM channel_outbox WHERE delivered_via = ?", (f"truc_ban:{phien}"[:120],)
        ).fetchone()
    except sqlite3.Error:
        return luc
    web = _doc_gio(r[0]) if r is not None else None
    return None if web is not None and web > luc else luc


def _doc_gio(raw: Any) -> dt.datetime | None:
    try:
        t = dt.datetime.fromisoformat(str(raw or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo is not None else t.replace(tzinfo=dt.timezone.utc)


def cua_chinh(root: Path, conn: sqlite3.Connection, now: dt.datetime) -> str:
    """Nơi chủ nói chuyện gần đây nhất. Chưa từng gõ trong Claude, hay lần cuối dùng web muộn hơn, thì là web."""
    try:
        claude = _doc_gio(json.loads((Path(root) / _TEP_CUA).read_text(encoding="utf-8")).get("claude"))
    except (OSError, ValueError, AttributeError):
        return WEB
    if claude is None or now - claude > _CUA_CON_MOI:
        return WEB
    web: list[dt.datetime] = []
    for cau in (
        "SELECT created_at FROM channel_outbox WHERE meta_json LIKE '%\"chu\": \"1\"%' ORDER BY id DESC LIMIT 1",
        "SELECT resolved_at FROM office_questions WHERE status = 'answered' ORDER BY resolved_at DESC LIMIT 1",
        "SELECT luc FROM owner_approvals WHERE nguon = 'web' ORDER BY id DESC LIMIT 1",
    ):
        try:
            r = conn.execute(cau).fetchone()
        except sqlite3.Error:
            continue
        if r is not None and (t := _doc_gio(r[0])) is not None:
            web.append(t)
    return WEB if web and max(web) > claude else CLAUDE

