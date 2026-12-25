"""Lời chủ chốt thành trí nhớ (`ai_office.loi_chu`, docs/36 mục 7: E1, E2, E6).

Khách bản 5.3.62 có 17 quyết định của chủ nằm trong tệp riêng, không tệp nào tra được. Hỏi tên shop, trí nhớ vẫn đưa tên cũ
kèm nhãn "đã duyệt" dù chủ đã đổi. Nay CEO gọi `ghi_loi_chu` ngay khi chủ chốt một điều:

* máy kiểm câu trích đúng là chữ chủ gõ, cùng cách với `ghi_lenh_chu`, rồi mới gắn nhãn đã duyệt;
* mỗi số tiền trong điều ghi lại phải có trong lời chủ hoặc trong câu CEO vừa hỏi chủ;
* điều mới về cùng một chuyện thì điều cũ tự hết hiệu lực, và máy kê các chỗ còn viết theo điều cũ;
* điều chỉ cho một khách, một đơn thì không vào quy tắc chung.

Chỉ ghi điều chủ đã nói. Điều CEO tự thấy thì ghi bằng `memory_remember` (chưa duyệt).
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from . import cau_lenh
from .text_vn import fold_vn, nfc, slugify_vn
from .thay_tep import thay_tep

if TYPE_CHECKING:
    from .memory_store import OfficeMemoryStore
    from .office_ops import OfficeOperationsEngine

CONG_CU = "ghi_loi_chu"
DAU_KHOA = "chu:"
_GIO_VN = dt.timezone(dt.timedelta(hours=7))
DAI_NOI_DUNG = 320  # vào CURRENT_RULES.md, mọi vai đọc đầu mỗi phiên: ngắn thì mới được đọc
DAI_GHI_THEM = 900
TOI_DA_CHO_CU = 20

# Nhóm: tên hiện trong quy tắc hiện hành, và phòng ban giữ mục trí nhớ.
NHOM: dict[str, tuple[str, str]] = {
    "doanh_nghiep": ("Doanh nghiệp, mục tiêu, nguồn lực", "executive"),
    "gia_chinh_sach": ("Giá, phí, chính sách", "offer"),
    "san_pham": ("Sản phẩm", "offer"),
    "xung_ho_giong": ("Tên gọi, xưng hô, giọng", "marketing"),
    "quy_trinh": ("Cách làm việc của đội", "executive"),
    "dieu_cam": ("Không được làm, không được nói", "global"),
    "lam_viec_voi_chu": ("Cách làm việc với chủ", "executive"),
    "khac": ("Điều khác", "global"),
}
CHUNG, RIENG = "chung", "rieng"

_SCHEMA = """
CREATE TABLE IF NOT EXISTS loi_chu (
    ma TEXT PRIMARY KEY,
    chu_de TEXT NOT NULL,
    khoa TEXT NOT NULL,
    nhom TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    trich TEXT NOT NULL,
    nguon TEXT NOT NULL,
    pham_vi TEXT NOT NULL DEFAULT 'chung',
    ap_dung_cho TEXT NOT NULL DEFAULT '',
    tep TEXT NOT NULL,
    ghi_them TEXT NOT NULL DEFAULT '',
    het_han TEXT NOT NULL DEFAULT '',
    thay_bang TEXT NOT NULL DEFAULT '',
    hieu_luc INTEGER NOT NULL DEFAULT 1,
    da_doc_lai INTEGER NOT NULL DEFAULT 0,
    luc TEXT NOT NULL,
    tim_cu TEXT NOT NULL DEFAULT '[]'
);
CREATE INDEX IF NOT EXISTS idx_loi_chu_khoa ON loi_chu (khoa, hieu_luc);
"""

MCP_CONG_CU: dict[str, Any] = {
    "name": CONG_CU,
    "description": (
        "Chỉ CEO: chủ vừa chốt một điều phải nhớ (giá, phí, chính sách, cách xưng hô, điều cấm, quy trình, cách làm việc với "
        "chủ) thì gọi ngay trong lượt. Máy kiểm câu trích đúng là lời chủ, lưu nguyên văn vào quyet-dinh/, thành trí nhớ đã "
        "duyệt cho cả đội và vào CURRENT_RULES.md, đóng điều cũ cùng chuyện, và trả `con_ghi_cu`: các chỗ còn viết theo điều "
        "cũ để giao sửa. Điều chỉ cho một khách hay một đơn: pham_vi=\"rieng\" kèm ap_dung_cho. Chủ rút lại một điều: đưa bo. "
        "Tệp quyết định cũ chưa vào trí nhớ: đưa tu_tep thay cho trich, mỗi điều một lần gọi, chủ xác nhận bằng số sau."
    ),
    "inputSchema": {
        "type": "object",
        "required": ["ma_phien"],
        "properties": {
            "ma_phien": {"type": "string", "description": "Dòng 'Mã phiên này' do hook in ra"},
            "trich": {"type": "string", "description": "Đúng từng chữ câu của chủ. Bắt buộc, trừ khi dùng tu_tep"},
            "chu_de": {"type": "string", "description": "Chuyện gì, vài chữ, gọi thống nhất: “phí ship gậy massage”"},
            "noi_dung": {
                "type": "string",
                "description": f"Chỉ điều chủ chốt, một hai câu (tối đa {DAI_NOI_DUNG} ký tự), người không đọc đoạn chat vẫn hiểu",
            },
            "ghi_them": {
                "type": "string",
                "description": (
                    "Phần của bạn, không phải lời chủ: làm ở đâu, đã làm gì, muốn quay lại thì sao, chỗ nào chưa rõ. Nằm trong tệp "
                    "quyết định và trí nhớ, có ghi rõ là CEO thêm"
                ),
            },
            "nhom": {"type": "string", "enum": list(NHOM)},
            "pham_vi": {"type": "string", "enum": [CHUNG, RIENG], "default": CHUNG},
            "ap_dung_cho": {"type": "string", "description": "Khi pham_vi là rieng: khách nào, đơn nào (không ghi số điện thoại)"},
            "tim_cu": {
                "type": "array", "items": {"type": "string"},
                "description": "Vài cụm chữ của điều cũ để máy tìm chỗ còn ghi, ví dụ “Phí ship 30.000đ”",
            },
            "thay_cho": {"type": "string", "description": "Mã QD-… của điều cũ mà điều này thay, khi máy hỏi"},
            "chuyen_khac": {"type": "boolean", "description": "Chỉ dùng sau khi máy hỏi có trùng không, và đây đúng là chuyện khác"},
            "het_han": {"type": "string", "description": "YYYY-MM-DD, khi chủ nói rõ áp dụng tới ngày nào"},
            "bo": {"type": "string", "description": "Mã QD-… chủ vừa bảo bỏ; khi đó chỉ cần thêm trich"},
            "lenh_so": {"type": "integer", "description": "Số lệnh web, khi chủ nói từ trang web"},
            "cau_hoi": {
                "type": "array", "items": {"type": "string"},
                "description": "Mã câu hỏi q-… còn nằm trên web mà câu này của chủ đã trả lời; máy đóng thẻ, hoặc chuyển tới nhân sự đã hỏi",
            },
            "tu_tep": {"type": "string", "description": "Tệp cũ trong quyet-dinh/ đang được đưa vào trí nhớ"},
            "khong_can": {
                "type": "boolean",
                "description": "Đi cùng tu_tep: tệp đã hết hiệu lực, là lời duyệt một lần, hoặc do AI tự quyết, không cần nhớ",
            },
        },
    },
}


class LoiGhi(ValueError):
    """Câu từ chối trả thẳng cho CEO."""


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)
    if "tim_cu" not in {r[1] for r in conn.execute("PRAGMA table_info(loi_chu)")}:
        conn.execute("ALTER TABLE loi_chu ADD COLUMN tim_cu TEXT NOT NULL DEFAULT '[]'")


def _gon(x: Any) -> str:
    return " ".join(nfc(str(x or "")).split())


def _dong(conn: sqlite3.Connection, dieu_kien: str = "1=1", tham_so: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    cur = conn.cursor()
    cur.row_factory = sqlite3.Row
    return cur.execute(f"SELECT * FROM loi_chu WHERE {dieu_kien} ORDER BY luc DESC, ma DESC", tham_so).fetchall()


def dang_hieu_luc(conn: sqlite3.Connection, *, hom_nay: str = "", ca_rieng: bool = False) -> list[sqlite3.Row]:
    """Các điều còn hiệu lực, mới nhất trước. Kho cũ chưa có bảng thì rỗng."""
    ngay = hom_nay or dt.datetime.now(_GIO_VN).date().isoformat()
    try:
        ds = _dong(conn, "hieu_luc = 1 AND (het_han = '' OR het_han >= ?)", (ngay,))
    except sqlite3.OperationalError:
        return []
    return [r for r in ds if ca_rieng or r["pham_vi"] == CHUNG]


def _ma_moi(conn: sqlite3.Connection, luc: dt.datetime) -> str:
    dau = f"QD-{luc:%y%m%d}-"
    lon = conn.execute("SELECT MAX(ma) FROM loi_chu WHERE ma LIKE ?", (dau + "%",)).fetchone()[0]
    return f"{dau}{int(str(lon).rsplit('-', 1)[1]) + 1 if lon else 1:02d}"


_TU_BO = frozenset("cho cua va la khi thi mot cac nhung ve o co khong duoc voi tren page trang shop chu".split())


def _tu_khoa(chu: str) -> set[str]:
    return {t for t in re.findall(r"[a-z0-9]+", fold_vn(nfc(chu)).lower()) if len(t) > 1 and t not in _TU_BO}


def _gan_giong(conn: sqlite3.Connection, chu_de: str, khoa: str) -> list[sqlite3.Row]:
    """Điều còn hiệu lực có tên chuyện gần giống: hai mục cùng chuyện mà khác tên thì trí nhớ thành hai câu trả lời."""
    moi = _tu_khoa(chu_de)
    ra = []
    for r in dang_hieu_luc(conn):
        cu = _tu_khoa(str(r["chu_de"]))
        if r["khoa"] != khoa and moi and cu and len(moi & cu) / min(len(moi), len(cu)) >= 0.67:
            ra.append(r)
    return ra


_PHAN_TRAM = re.compile(r"\d+(?:[.,]\d+)?\s*%")


def _so_la(noi_dung: str, nguon: str) -> list[str]:
    """Số tiền, phần trăm có trong điều ghi lại mà không có trong lời chủ hay câu CEO vừa hỏi."""
    co = set(cau_lenh.so_tien(nguon))
    co_phan = {re.sub(r"\s", "", x) for x in _PHAN_TRAM.findall(nguon)}
    tho = {int(x) for x in re.findall(r"(?<![\d.,])\d{1,7}(?![\d.,]*\d)", nguon)}  # chủ gõ "159" để nói 159.000đ
    la = [noi_dung[t.dau:t.cuoi] for t in cau_lenh.cac_tien(noi_dung) if t.gia not in co and t.gia // 1000 not in tho]
    return la + [x for x in _PHAN_TRAM.findall(noi_dung) if re.sub(r"\s", "", x) not in co_phan]


_NOI_TIM = (
    "wiki/*.md", ".claude/skills/*/rieng-cong-ty.md", "campaigns/**/*.md", "dang-bai/**/*.md", "ban-giao/**/*.md",
    "thanh-pham/**/*.md", "dau-vao/**/*.md",
)


def tim_cho_cu(root: Path, cum: Iterable[str], *, tru: Iterable[str] = ()) -> list[str]:
    """`đường dẫn:dòng` còn ghi một trong các cụm chữ cũ, không phân biệt hoa thường."""
    tim = [c for c in (_gon(x).lower() for x in cum) if len(c) >= 4][:5]
    bo = set(tru)
    ra: list[str] = []
    if not tim:
        return ra
    for mau in _NOI_TIM:
        for tep in sorted(Path(root).glob(mau)):
            rel = tep.relative_to(root).as_posix()
            if rel in bo or not tep.is_file() or tep.stat().st_size > 1_000_000:
                continue
            try:
                dong = nfc(tep.read_text(encoding="utf-8")).splitlines()
            except (OSError, UnicodeDecodeError):
                continue
            for i, d in enumerate(dong, 1):
                if "~~" not in d and any(c in " ".join(d.lower().split()) for c in tim):
                    ra.append(f"{rel}:{i}")
                    if len(ra) >= TOI_DA_CHO_CU:
                        return ra
    return ra


def _ghi_tep(root: Path, rel: str, chu: str) -> None:
    tep = Path(root) / rel
    tep.parent.mkdir(parents=True, exist_ok=True)
    tam = tep.with_name(f".{tep.name}.tmp")
    tam.write_text(nfc(chu), encoding="utf-8", newline="\n")
    thay_tep(tam, tep)


def _ten_tep(root: Path, ngay: str, khoa: str) -> str:
    goc = f"quyet-dinh/{ngay}-{khoa[:60].strip('-')}"
    rel, i = f"{goc}.md", 2
    while (Path(root) / rel).exists():
        rel, i = f"{goc}-{i}.md", i + 1
    return rel


def _than_tep(r: Mapping[str, Any], cu: sqlite3.Row | None, boi_canh: str, luc: dt.datetime) -> str:
    cho = f"chỉ {r['ap_dung_cho']}" if r["pham_vi"] == RIENG else "chung"
    dong = [
        f"# {r['chu_de']}", "",
        f"- **Mã:** {r['ma']} (máy ghi, đã kiểm đúng chữ chủ gõ)",
        f"- **Chủ nói nguyên văn:** “{r['trich']}”",
        f"- **Lúc:** {luc:%Y-%m-%d %H:%M}",
        f"- **Từ giờ là:** {r['noi_dung']}",
        f"- **Phạm vi:** {cho}",
    ]
    if r["ghi_them"]:
        dong.append(f"- **CEO ghi thêm (không phải lời chủ):** {r['ghi_them']}")
    if cu is not None:
        dong.append(f"- **Thay cho:** {cu['ma']} (`{cu['tep']}`): {cu['noi_dung']}")
    if r["het_han"]:
        dong.append(f"- **Áp dụng tới:** {r['het_han']}")
    if boi_canh:
        dong += ["", "## Câu CEO vừa hỏi chủ", "", "> " + _gon(boi_canh)[-600:]]
    return "\n".join(dong) + "\n"


def _danh_dau_cu(root: Path, cu: sqlite3.Row, cau: str) -> None:
    try:
        tep = Path(root) / str(cu["tep"])
        _ghi_tep(root, str(cu["tep"]), f"> {cau}\n\n{tep.read_text(encoding='utf-8')}")
    except (OSError, UnicodeDecodeError):
        pass  # tệp cũ đã bị dời: bảng vẫn ghi đúng


def _dong_dieu_cu(store: "OfficeMemoryStore", cu: sqlite3.Row, bang: str) -> None:
    store.conn.execute("UPDATE loi_chu SET hieu_luc = 0, thay_bang = ? WHERE ma = ?", (bang, cu["ma"]))
    store.conn.execute(
        "UPDATE memories SET status = 'superseded' WHERE subject_key = ? AND status = 'active'", (_khoa_nho(str(cu["khoa"])),)
    )
    store.conn.commit()


def _khoa_nho(khoa: str) -> str:
    return f"{DAU_KHOA}{khoa}"


def ghi(
    store: "OfficeMemoryStore", *, trich: str, chu_noi: str, boi_canh: str = "", nguon: str = "chat", chu_de: str, noi_dung: str,
    ghi_them: str = "", nhom: str = "khac", pham_vi: str = CHUNG, ap_dung_cho: str = "", tim_cu: Iterable[str] = (), thay_cho: str = "",
    chuyen_khac: bool = False, het_han: str = "", now: dt.datetime | None = None,
) -> dict[str, Any]:
    """Ghi một điều đã xác minh là lời chủ. `LoiGhi` khi thiếu hoặc không khớp lời chủ."""
    conn, root = store.conn, Path(store.office_root)
    ensure_schema(conn)
    luc = (now or dt.datetime.now(dt.timezone.utc)).astimezone(_GIO_VN)
    chu_de, noi_dung, ap_dung_cho, het_han = _gon(chu_de), _gon(noi_dung), _gon(ap_dung_cho), _gon(het_han)
    ghi_them = _gon(ghi_them)
    if not 3 <= len(chu_de) <= 80:
        raise LoiGhi("chu_de: gọi tên chuyện này bằng vài chữ (3 đến 80 ký tự).")
    if not 10 <= len(noi_dung) <= DAI_NOI_DUNG:
        raise LoiGhi(
            f"noi_dung: chỉ điều chủ chốt, 10 đến {DAI_NOI_DUNG} ký tự (đang {len(noi_dung)}). Cách làm, chỗ chưa rõ, điều bạn tự "
            "thêm thì đưa sang ghi_them."
        )
    if len(ghi_them) > DAI_GHI_THEM:
        raise LoiGhi(f"ghi_them dài quá {DAI_GHI_THEM} ký tự: giữ phần người làm sau cần.")
    if nhom not in NHOM or pham_vi not in (CHUNG, RIENG):
        raise LoiGhi(f"nhom chỉ nhận {', '.join(NHOM)}; pham_vi chỉ nhận {CHUNG}, {RIENG}.")
    if pham_vi == RIENG and len(ap_dung_cho) < 3:
        raise LoiGhi("Điều chỉ cho một khách hay một đơn phải ghi rõ ap_dung_cho.")
    if het_han and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", het_han):
        raise LoiGhi("het_han phải dạng YYYY-MM-DD.")
    if la := _so_la(noi_dung, f"{chu_noi}\n{boi_canh}"):
        raise LoiGhi(
            f"Số {', '.join(la)} không có trong lời chủ, cũng không có trong câu bạn vừa hỏi chủ. Ghi đúng số chủ nói; chưa rõ thì "
            "hỏi chủ một câu có con số đó."
        )
    khoa = slugify_vn(chu_de) if pham_vi == CHUNG else slugify_vn(f"rieng {ap_dung_cho} {chu_de}")
    cu = next(iter(_dong(conn, "khoa = ? AND hieu_luc = 1", (khoa,))), None)
    if thay_cho:
        cu = next(iter(_dong(conn, "UPPER(ma) = UPPER(?) AND hieu_luc = 1", (_gon(thay_cho),))), None)
        if cu is None:
            raise LoiGhi(f"Không có điều nào còn hiệu lực mang mã {thay_cho}.")
        khoa = str(cu["khoa"]) if cu["pham_vi"] == pham_vi else khoa
    elif cu is None and pham_vi == CHUNG and not chuyen_khac and (giong := _gan_giong(conn, chu_de, khoa)):
        ke = "; ".join(f"{r['ma']} “{r['chu_de']}”: {r['noi_dung']}" for r in giong[:3])
        raise LoiGhi(
            f"Đang có điều gần giống: {ke}. Cùng một chuyện thì gọi lại với thay_cho là mã đó; chuyện khác thì gọi lại với "
            "chuyen_khac=true."
        )
    if cu is not None and _gon(cu["noi_dung"]).lower() == noi_dung.lower():
        return {"ok": True, "ma": cu["ma"], "tep": cu["tep"], "nhac": "Điều này đã ghi rồi, vẫn đang hiệu lực."}

    ma, tep = _ma_moi(conn, luc), _ten_tep(root, f"{luc:%Y-%m-%d}", khoa)
    r = {
        "ma": ma, "chu_de": chu_de, "khoa": khoa, "nhom": nhom, "noi_dung": noi_dung, "trich": _gon(trich)[:600], "nguon": nguon,
        "pham_vi": pham_vi, "ap_dung_cho": ap_dung_cho, "tep": tep, "ghi_them": ghi_them, "het_han": het_han, "luc": luc.isoformat(timespec="seconds"),
    }
    cum = [c for c in (_gon(x)[:120] for x in tim_cu) if len(c) >= 4][:5]
    r["tim_cu"] = json.dumps(cum if pham_vi == CHUNG else [], ensure_ascii=False)  # đêm nào máy cũng dò lại chỗ còn ghi điều cũ
    _ghi_tep(root, tep, _than_tep(r, cu, boi_canh, luc))
    if cu is not None:
        _dong_dieu_cu(store, cu, ma)
        _danh_dau_cu(root, cu, f"**Hết hiệu lực từ {luc:%Y-%m-%d %H:%M}.** Thay bằng {ma} (`{tep}`).")
    conn.execute(f"INSERT INTO loi_chu ({', '.join(r)}) VALUES ({', '.join('?' * len(r))})", tuple(r.values()))
    conn.commit()
    dau = f"CHỈ ÁP DỤNG CHO {ap_dung_cho}, không dùng cho khách khác. " if pham_vi == RIENG else ""
    store.remember(
        title=f"Chủ chốt: {chu_de}",
        content=f"{dau}{noi_dung} (Chủ nói {luc:%d/%m/%Y %H:%M}: “{r['trich']}”)"
        + (f"\nCEO ghi thêm, không phải lời chủ: {ghi_them}" if ghi_them else ""),
        department=NHOM[nhom][1],
        category="chu_chot",
        subject_key=_khoa_nho(khoa),
        source_ref=tep,
        valid_from=f"{luc:%Y-%m-%d}",  # ngày chủ nói, không phải ngày ghi: ghi bù lời cũ thì người đọc vẫn biết điều nào mới hơn
        valid_until=het_han or None,
        created_by="chu",
        confidence_tier="VERIFIED",
    )
    from .wiki_sync import lam_moi_quy_tac

    lam_moi_quy_tac(store)
    con = tim_cho_cu(root, cum, tru=[tep]) if pham_vi == CHUNG else []
    return {
        "ok": True, "ma": ma, "tep": tep, "thay_cho": str(cu["ma"]) if cu is not None else "", "con_ghi_cu": con,
        "nhac": (
            f"Đã nhớ. Sửa sổ tay theo điều này thì ghi nguồn `{tep}` ở đúng dòng đó: dòng có nguồn này không phải chờ duyệt lại."
            + (f" Còn {len(con)} chỗ ghi điều cũ: giao vai giữ tệp sửa hết, gồm cả mẫu tin và bot ở ngoài, rồi mới báo chủ xong."
               if con else " Mẫu tin nhanh, chatbot và AI của các kênh ở ngoài máy không dò được: nhớ sửa nếu có ghi điều cũ.")
        ),
    }


def bo(store: "OfficeMemoryStore", ma: str, trich: str, now: dt.datetime | None = None) -> dict[str, Any]:
    """Chủ rút lại một điều."""
    ensure_schema(store.conn)
    cu = next(iter(_dong(store.conn, "UPPER(ma) = UPPER(?) AND hieu_luc = 1", (_gon(ma),))), None)
    if cu is None:
        raise LoiGhi(f"Không có điều nào còn hiệu lực mang mã {ma}.")
    luc = (now or dt.datetime.now(dt.timezone.utc)).astimezone(_GIO_VN)
    _dong_dieu_cu(store, cu, "chu_bo")
    _danh_dau_cu(Path(store.office_root), cu, f"**Chủ bỏ lúc {luc:%Y-%m-%d %H:%M}:** “{_gon(trich)[:200]}”")
    from .wiki_sync import lam_moi_quy_tac

    lam_moi_quy_tac(store)
    return {"ok": True, "ma": cu["ma"], "nhac": f"Đã bỏ: {cu['chu_de']}. Hỏi chủ điều thay thế nếu đội vẫn cần dùng."}


def chay_cong_cu(ops: "OfficeOperationsEngine", args: Mapping[str, Any], *, now: dt.datetime | None = None) -> dict[str, Any]:
    """Công cụ `ghi_loi_chu`."""
    from . import lenh_chu

    ma_phien = _gon(args.get("ma_phien"))
    if not lenh_chu._la_ceo(ops, ma_phien):
        return lenh_chu._loi("Chỉ đoạn chat CEO được ghi lời chủ.")
    try:
        if args.get("tu_tep"):
            from . import quyet_dinh_cu

            return quyet_dinh_cu.de_nghi(ops.store, args, now=now)
        loi = lenh_chu.cau_cua_chu(ops.conn, ma_phien, args.get("trich"), args.get("lenh_so"), now)
        trich = _gon(args.get("trich")).strip("\"'“”‘’ ")
        if args.get("bo"):
            kq = bo(ops.store, str(args["bo"]), trich, now)
            return {**kq, **lenh_chu.dong_cau_da_dap(ops, loi, trich, chi_dinh=args.get("cau_hoi"))} if kq.get("ok") else kq
        tim = args.get("tim_cu") or []
        kq = ghi(
            ops.store, trich=trich, chu_noi=loi.chu, boi_canh=loi.boi_canh, nguon=f"{loi.nguon}:{loi.ma}"[:120],
            chu_de=str(args.get("chu_de") or ""), noi_dung=str(args.get("noi_dung") or ""), ghi_them=str(args.get("ghi_them") or ""),
            nhom=str(args.get("nhom") or "khac"), pham_vi=str(args.get("pham_vi") or CHUNG),
            ap_dung_cho=str(args.get("ap_dung_cho") or ""), tim_cu=[tim] if isinstance(tim, str) else [str(x) for x in tim],
            thay_cho=str(args.get("thay_cho") or ""), chuyen_khac=bool(args.get("chuyen_khac")),
            het_han=str(args.get("het_han") or ""), now=now,
        )
        return {**kq, **lenh_chu.dong_cau_da_dap(ops, loi, trich, chi_dinh=args.get("cau_hoi"))} if kq.get("ok") else kq
    except (LoiGhi, lenh_chu.LoiLenh) as exc:
        return lenh_chu._loi(str(exc))


# --- đọc ra: quy tắc hiện hành, bản tóm đầu ca, đọc lại cho chủ, nguồn của dòng sổ tay -------------------------------------


def dong_quy_tac(conn: sqlite3.Connection, *, toi_da: int = 80) -> list[str]:
    """Các điều chung còn hiệu lực, gom theo nhóm, mỗi điều một dòng trọn vẹn."""
    ds = dang_hieu_luc(conn)
    ra: list[str] = []
    con = toi_da
    for nhom, (ten, _phong) in NHOM.items():
        muc = [r for r in ds if r["nhom"] == nhom][:con]
        if muc:
            ra.append(f"**{ten}**")
            ra += [
                f"- {r['chu_de']}: {r['noi_dung']}" + (f" Áp dụng tới {r['het_han']}." if r["het_han"] else "")
                + f" [{r['ma']}, {str(r['luc'])[:10]}]"
                # Chỗ chưa rõ, chỗ phải kiểm trước nằm trong phần CEO ghi thêm: không nói ở đây thì vai khác làm luôn theo dòng ngắn.
                + (f" CEO có ghi thêm, đọc trước khi làm: `{r['tep']}`" if r["ghi_them"] else "")
                for r in muc
            ]
            con -= len(muc)
    if len(ds) > toi_da:
        ra.append(f"- Còn {len(ds) - toi_da} điều cũ hơn: tra bằng `memory_recall(verified_only=True)`.")
    return ra


def dong_moi_nhat(conn: sqlite3.Connection, *, toi_da: int = 8) -> list[str]:
    """Vài điều chủ chốt gần đây nhất, cho bản tóm đầu ca."""
    ds = dang_hieu_luc(conn)
    ra = [f"- {r['chu_de']}: {r['noi_dung']} [{str(r['luc'])[:10]}]" for r in ds[:toi_da]]
    return ra + ([f"- Còn {len(ds) - toi_da} điều nữa trong CURRENT_RULES.md, mục “Điều chủ đã chốt”."] if len(ds) > toi_da else [])


def moi_ghi(conn: sqlite3.Connection, *, danh_dau: bool = True) -> list[str]:
    """Điều vừa ghi mà chưa đọc lại cho chủ nghe: chủ thấy hiểu sai thì sửa ngay."""
    try:
        ds = _dong(conn, "da_doc_lai = 0 AND hieu_luc = 1")
    except sqlite3.OperationalError:
        return []
    if danh_dau and ds:
        conn.execute("UPDATE loi_chu SET da_doc_lai = 1 WHERE da_doc_lai = 0")
        conn.commit()
    return [
        f"- {r['chu_de']}: {r['noi_dung']}" + (f" (chỉ {r['ap_dung_cho']})" if r["pham_vi"] == RIENG else "") for r in reversed(ds)
    ]


_NGUON_DONG = re.compile(r"quyet-dinh/[^\s`|)\]]+?\.md")


def dong_co_loi_chu(conn: sqlite3.Connection, dong: str, so_da_duyet: set[int]) -> bool:
    """Dòng sổ tay này ghi nguồn là một điều chủ đã chốt còn hiệu lực, và không đưa thêm số tiền nào ngoài điều đó."""
    tep = set(_NGUON_DONG.findall(nfc(dong)))
    if not tep:
        return False
    try:
        co = [r for r in _dong(conn, "hieu_luc = 1 AND pham_vi = ?", (CHUNG,)) if r["tep"] in tep]
    except sqlite3.OperationalError:
        return False
    if not co:
        return False
    duoc = so_da_duyet | {s for r in co for s in cau_lenh.so_tien(f"{r['noi_dung']} {r['trich']}")}
    return set(cau_lenh.so_tien(dong)) <= duoc
