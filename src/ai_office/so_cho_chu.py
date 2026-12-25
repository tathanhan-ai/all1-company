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
_THU_TU = ("can_chu", "cau_hoi", "lan_do", "thay_bai", "bai", "gom_xong", "gom_cu", "ho_so", "de_xuat", "ket_qua", "so_tay", "dieu_cu", "ky_nang", "len_cap")
GOM_XONG, GOM_CU = "gom_xong", "gom_cu"  # nhiều phiếu trong một dòng (`phieu_cu.gom`)
THAY_BAI = "thay_bai"  # bài mới đã đồng ý, bài cũ còn giữ giờ trên Facebook (`so_duyet.bai_ket_gio`): ma = bài cũ, ban = bài mới
DUYET_BANG_SO = frozenset({"lan_do", "de_xuat", "ket_qua", "so_tay", "ho_so", "dieu_cu", GOM_XONG, GOM_CU, THAY_BAI, "bai", "ky_nang"})
_DAU = {
    "can_chu": "Đang kẹt, cần anh/chị",
    "cau_hoi": "Hỏi",
    "lan_do": "⚠ Duyệt (ra ngoài hoặc động tới tiền)",
    THAY_BAI: "Gỡ bài cũ để đăng bài mới",
    "bai": "Bài Fanpage chờ đồng ý",
    GOM_XONG: "Cho xong một lượt",
    GOM_CU: "Đóng một lượt",
    "ho_so": "Duyệt hồ sơ",
    "de_xuat": "Duyệt",
    "ket_qua": "Duyệt kết quả",
    "so_tay": "Duyệt sổ tay",
    "dieu_cu": "Xác nhận điều đã chốt",
    "ky_nang": "Duyệt chỉnh kỹ năng",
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
        ma, _, ban = con.partition("|" if loai in ("bai", THAY_BAI) else ":")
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
    gom = {str(i): m.chi_tiet.split("\n") for i, m in hien if m.loai in (GOM_XONG, GOM_CU) and m.chi_tiet}
    return {
        "ok": True,
        "tong": len(ds),
        **({"trong_dong_gop": gom} if gom else {}),
        "danh_sach": "\n".join(_dong(i, m) for i, m in hien),
        "con_lai": con_lai,
        "cach_lam": (
            "Không có việc nào chờ chủ." if not ds else
            "Chép nguyên các dòng này vào cuối câu trả lời, giữ đúng số."
            + (f" Mời chủ nhắn, ví dụ “{vi_du}”." if vi_du and len(ds) > 1 else " Chỉ một việc nên chủ nhắn “ok” là được." if vi_du else "")
            + (" “Duyệt hết” không gồm dòng ⚠ và bài đăng, trừ khi chủ nói rõ “cả làn đỏ”, “cả bài”." if len(ds) > 1 and any(
                m.lan_do or m.loai == "bai" for _i, m in hien) else "")
            + (" Dòng gộp: chủ hỏi gồm việc nào thì đọc `trong_dong_gop`; chủ muốn giữ lại một việc thì làm từng việc bằng ma." if gom else "")
            + (f" Còn {con_lai} việc: nói số còn lại, chủ muốn xem thì gọi lại với tu={tu + len(hien)}." if con_lai else "")
            + " Chủ nhắn số thì ghi_lenh_chu với đúng câu đó, rồi lam_theo_lenh với so=[…]. Mục “Hỏi”: chủ trả lời bằng"
            " lời thì ghi_lenh_chu rồi lam_theo_lenh(loai=\"tra_loi\", so=[số đó]); máy chuyển câu trả lời tới đúng nhân sự."
            " Mục “Đang kẹt” cũng vậy: câu của chủ vào phiếu và phiếu chạy lại."
        ),
    }


# --- đọc câu chủ nhắn: số nào được duyệt, số nào bỏ ---------------------------------------------------------------------

_TU = re.compile(
    r"(?P<so>(?<![\w.,/:-])\d{1,3}(?!\w|[.,/:]\d|\s+(?:bài|cái|việc|mục|phiếu|clip|phim|video|trang|đề xuất)(?!\w)))"
    r"|(?<!\w)(?P<het>hết|tất cả|toàn bộ|het|tat ca|toan bo)(?!\w)"
    r"|(?<!\w)(?P<tru>trừ|ngoại trừ|riêng|còn|tru|rieng|con)(?!\w)"
    r"|(?<!\w)(?P<khoan>không (?:đăng|được|ok|đồng ý|chốt|làm)|khong (?:dang|duoc|ok|dong y|chot|lam)|(?:khoan|để sau|để lại|chưa|đừng|chờ|de sau|de lai|chua|dung)"
    r"(?:\s+(?:hãy |vội )?(?:duyệt|đăng|làm|gỡ|chốt|bỏ|sửa|cho|duyet|dang|lam|go|chot|bo|sua))?)(?!\w)"
    r"|(?<!\w)(?P<bac_bo>bác bỏ|bác|bỏ|huỷ|hủy|đóng|không duyệt|bac bo|bac|bo|huy|khong duyet)(?!\w)"
    r"|(?<!\w)(?P<sua>sửa|chỉnh|sua|chinh)(?!\w)"
    r"|(?<!\w)(?P<go>gỡ|go)(?!\w)"
    r"|(?<!\w)(?P<duyet>duyệt|đồng ý|nhất trí|chốt|ok|oke|okay|được|đăng|ừ|ừm|uh|làm đi|làm luôn|cho làm|cho xong|duyet|dong y"
    r"|nhat tri|chot|duoc|lam di|lam luon|cho lam)(?!\w)"
    r"|(?P<ngat>[.;!?\n])",
    re.IGNORECASE,
)
_THI = re.compile(r"\s*(?:thì|thi)(?!\w)", re.IGNORECASE)  # "2 thì sửa lại": động từ của số này đứng sau


def _bo_trang(chu: str, i: int) -> int:
    while i < len(chu) and chu[i] == " ":
        i += 1
    return i


def _dong_tu_sau(chu: str, vi_tri: int, so_truoc: bool) -> bool:
    """"1 ok, 2 sửa": động từ đứng ngay sau số là của số đó, trừ khi câu đặt động từ trước ("duyệt 1 bỏ 2")."""
    m = _TU.match(chu, _bo_trang(chu, vi_tri))
    if m is None or m.lastgroup not in ("duyet", "bac_bo", "sua", "khoan", "go"):
        return False
    ke = _TU.match(chu, _bo_trang(chu, m.end()))
    return so_truoc or ke is None or ke.lastgroup not in ("so", "het")


_SO_CHU = {"hai": 2, "ba": 3, "bốn": 4, "năm": 5, "sáu": 6, "bảy": 7, "tám": 8, "chín": 9, "mười": 10}
_DANH_TU = r"(?:bài|cái|việc|mục|phiếu|clip|phim|video|trang|đề xuất|điều|câu)"
_CA_DEM = re.compile(rf"(?<!\w)cả\s+(?P<n>\d{{1,3}}|{'|'.join(_SO_CHU)})(?!\w|[.,/:]\d)(?:\s+(?P<ten>{_DANH_TU})(?!\w))?", re.IGNORECASE)
_KHOANG = re.compile(r"(?<![\w.,/:-])(\d{1,3})\s*(?:-|–|đến|tới|den|toi)\s*(\d{1,3})(?!\w)", re.IGNORECASE)


def doc_so(cau: str) -> tuple[dict[int, str], str | None]:
    """({số: hành động}, hành động cho "hết"). Mỗi số theo động từ đứng gần nhất phía trước; "2 thì bỏ" cũng hiểu."""
    chu = _KHOANG.sub(
        lambda m: ", ".join(str(i) for i in range(int(m[1]), int(m[2]) + 1)) if 0 < int(m[2]) - int(m[1]) < 40 else m[0],
        _CA_DEM.sub(" ", nfc(cau or "")),
    )
    so: dict[int, str] = {}
    het: str | None = None
    dang = ""  # động từ đang có hiệu lực
    cho: list[int] = []  # số đứng trước động từ của nó: "1, 3 ok"
    co_dong_tu = False
    dau = next((m for m in _TU.finditer(chu) if m.lastgroup != "ngat"), None)
    so_truoc = dau is not None and dau.lastgroup == "so"
    for m in _TU.finditer(chu):
        loai = str(m.lastgroup)
        if loai == "so":
            n = int(m["so"])
            if dang and not _THI.match(chu, m.end()) and not _dong_tu_sau(chu, m.end(), so_truoc):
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


_CON_NGHI = re.compile(
    r"(?<!\w)(?:để (?:anh|chị|em|tôi|mình|xem|mai|tối|chiều|tuần)|xem (?:đã|lại|thử)|nhưng|suy nghĩ|tính (?:sau|đã)|hỏi)(?!\w)"
)


def _ca_dem(cau: str, muc: Mapping[int, Mapping[str, Any]]) -> tuple[str | None, set[int]]:
    """"Đồng ý cả 6 bài", "duyệt cả hai": (hành động, các số) khi đếm đúng bằng số dòng vừa đọc cho chủ."""
    chu = nfc(cau or "")
    m = _CA_DEM.search(chu)
    if m is None:
        return None, set()
    n = int(m["n"]) if m["n"].isdigit() else _SO_CHU[m["n"].lower()]
    da_doc = {i for i, r in muc.items() if r["da_doc"]}
    bai = {i for i in da_doc if muc[i]["loai"] == "bai"}
    chon = bai if (m["ten"] or "").lower() in ("bài", "clip", "phim", "video") and len(bai) == n else da_doc
    y = {str(t.lastgroup) for t in _TU.finditer(_CA_DEM.sub(" ", chu))} - {"ngat", "so"}
    if len(chon) != n or len(y) != 1 or not y <= {"duyet", "bac_bo", "sua", "go"} or chu.strip().endswith("?"):
        return None, set()
    return y.pop(), chon


def _mot_loi(cau: str) -> str | None:
    """Câu ngắn chỉ có một ý, không nêu số: "ok em", "đồng ý nhé", "thôi bỏ đi". Có chữ khoan hay là câu hỏi thì None."""
    chu = nfc(cau or "").strip()
    if not chu or chu.endswith("?") or len(chu.split()) > 12 or _CON_NGHI.search(chu.lower()):
        return None
    y = {str(m.lastgroup) for m in _TU.finditer(chu)} - {"ngat"}
    return y.pop() if len(y) == 1 and y <= {"duyet", "bac_bo", "sua", "go"} else None


_LAN_DO_RE = r"(?:làn đỏ|(?:cả|kể cả)(?: việc| mục| cái)? đỏ|dấu ⚠)"
_BAI_RE = r"(?:bài|đăng)"
_KY_NANG_RE = r"kỹ năng"


def _co_nhac(cau: str, mau: str) -> bool:
    """Chủ nói "hết" mà có nhắc cả loại này, không phải nhắc để chừa ra."""
    chu = nfc(cau or "").lower()
    if re.search(rf"(?<!\w)(?:trừ|không|chưa|khoan|đừng|để lại|để sau|riêng)(?!\w)[^.;!?\n]{{0,25}}{mau}(?!\w)", chu):
        return False
    return re.search(rf"(?<!\w){mau}(?!\w)", chu) is not None


_HET = r"(?:hết|tất cả|toàn bộ)(?: các| mấy| mọi| những| số)?"
_CHI_BAI_RE = re.compile(rf"(?<!\w){_HET} (?:bài|clip|phim|video)(?!\w)", re.IGNORECASE)
_CHI_LAN_DO_RE = re.compile(rf"(?<!\w){_HET}(?: việc)? làn đỏ(?!\w)", re.IGNORECASE)


def _het_gom(cau: str, r: Mapping[str, Any]) -> bool:
    """"Duyệt hết" gồm việc trong nhà. Việc ra ngoài hay động tới tiền thì chủ phải nói rõ là gồm cả loại đó; "hết các bài"
    thì chỉ là các bài."""
    chu = nfc(cau or "")
    chi = [c for c, mau in (("bai", _CHI_BAI_RE), ("lan_do", _CHI_LAN_DO_RE)) if mau.search(chu)]
    if chi and ("lan_do" if r["lan_do"] else r["loai"]) not in chi:
        return False
    if r["lan_do"]:
        return _co_nhac(cau, _LAN_DO_RE)
    if r["loai"] == "bai":
        return _co_nhac(cau, _BAI_RE)
    if r["loai"] == "ky_nang":
        return _co_nhac(cau, _KY_NANG_RE)
    return r["loai"] in DUYET_BANG_SO


CON_NONG = dt.timedelta(hours=3)


def _vua_doc(r: Mapping[str, Any], now: dt.datetime | None) -> bool:
    try:
        return now is None or now - dt.datetime.fromisoformat(str(r["luc"])) <= CON_NONG
    except (KeyError, TypeError, ValueError):
        return False


def so_duoc(cau: str, hanh_dong: str, muc: Mapping[int, Mapping[str, Any]], now: dt.datetime | None = None) -> set[int]:
    """Các số mà câu của chủ thật sự bảo làm `hanh_dong`. Câu không nêu số thì danh sách phải vừa đọc trong `CON_NONG`."""
    so, het = doc_so(cau)
    y = lambda n, h: "duyet" if h == "go" and n in muc and muc[n]["loai"] == THAY_BAI else h  # noqa: E731 - "gỡ 2" ở dòng gỡ bài
    ra = {n for n, h in so.items() if y(n, h) == hanh_dong}
    if het == hanh_dong:
        ra |= {n for n, r in muc.items() if n not in so and r["da_doc"] and _het_gom(cau, r)}
    if not all(_vua_doc(r, now) for r in muc.values()):
        return ra
    da_doc = [n for n, r in muc.items() if r["da_doc"]]
    if not so and het is None and len(muc) == 1 and da_doc and (loi := _mot_loi(cau)) and y(da_doc[0], loi) == hanh_dong:
        ra.add(da_doc[0])  # cả danh sách chỉ có một việc: "ok" là đủ
    ca, cac = _ca_dem(cau, muc)
    if ca is not None and not so:
        ra |= {n for n in cac if y(n, ca) == hanh_dong}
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


def cau_hoi_cua_ceo(conn: sqlite3.Connection) -> str:
    """Câu hỏi của chính CEO còn nằm trên web lúc chủ nhắn ở đây: chủ thường trả lời luôn trong chat, thẻ trên web phải đóng theo."""
    try:
        rows = conn.execute(
            "SELECT question_id, questions_json FROM office_questions WHERE role_slug = 'ceo' AND status = 'cho_web' "
            "ORDER BY created_at DESC LIMIT 3"
        ).fetchall()
    except sqlite3.Error:
        return ""
    dong = []
    for ma, raw in rows:
        try:
            cau = " / ".join(str(q.get("question") or "") for q in json.loads(raw or "[]") if isinstance(q, dict))
        except (ValueError, AttributeError):
            continue
        dong.append(f"{ma}: “{cau if len(cau) <= 200 else cau[:199] + '…'}”")
    if not dong:
        return ""
    return nfc(
        "Trên web còn câu hỏi của bạn: " + "; ".join(dong) + " Chủ vừa nhắn trả lời câu nào thì đưa mã đó vào `cau_hoi` khi gọi "
        "ghi_lenh_chu hay ghi_loi_chu, web tự đóng thẻ. Chưa trả lời thì để nguyên, đừng hỏi lại câu y hệt."
    )


def _dem_moi(conn: sqlite3.Connection, tu: str) -> int:
    """Việc phát sinh sau lần đọc trước: câu hỏi mới của đội, phiếu vừa kẹt chờ chủ, phiếu vừa tới lượt chủ duyệt."""
    try:
        moc = dt.datetime.fromisoformat(tu).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    except ValueError:
        return 1
    try:
        return int(conn.execute(
            "SELECT (SELECT COUNT(*) FROM office_questions WHERE status IN ('pending', 'cho_web') AND nguoi_nhan = 'chu' "
            "AND created_at > ?) + (SELECT COUNT(*) FROM office_tasks WHERE status = 'blocked' "
            "AND blocked_reason LIKE '%CHO_CHU%' AND updated_at > ?) + (SELECT COUNT(*) FROM office_tasks "
            "WHERE status = 'awaiting_ceo' AND updated_at > ?)", (moc, moc, moc)).fetchone()[0])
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

