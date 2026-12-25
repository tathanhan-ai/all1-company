"""Mỗi đêm dọn và tự soát trí nhớ (`ai_office.tri_nho_dem`, docs/36 mục 7: E10, E11).

**Dọn (E10).** Mỗi lần một vai sửa trang sổ tay, trí nhớ chép lại cả trang. All1 sau chín ngày có 172 bản cho 13 trang, bản cũ
chiếm 95% số chữ, và khi tra theo nghĩa thì bản cũ chiếm chỗ của bản đang dùng. Nay mỗi trang giữ: bản đang dùng, mọi bản chủ
đã duyệt, và bản cuối của mỗi ngày nếu khác bản trước đó. Tra theo ngày (`as_of`) vẫn ra đúng như trước, vì trong một ngày chỉ bản
cuối ngày có hiệu lực. Bản bỏ ra được cất nguyên vẹn vào `.memory/tri-nho-cu/<tháng>.jsonl.gz`, có đi theo gói sao lưu đầy đủ.

**Soát (E11).** Những điều máy chắc chắn nhìn ra, không cần AI: chữ bị cắt cụt, ô mẫu chưa điền trong quy tắc hiện hành, chỗ còn ghi điều
chủ đã đổi, hai nơi hai giá cho cùng một món, và tệp quyết định cũ chưa vào trí nhớ. Kết quả đưa CEO ở báo cáo ngày (`so_loi`), mỗi chỗ nhắc tối đa `NHAC_TOI_DA` ngày.
"""
from __future__ import annotations

import datetime as dt
import gzip
import json
import re
import sqlite3
from collections.abc import Iterable
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .cau_lenh import so_tien
from .text_vn import fold_vn, nfc

if TYPE_CHECKING:
    from .memory_store import OfficeMemoryStore

THU_MUC_CU = Path(".memory") / "tri-nho-cu"
TEP_SOAT = Path(".memory") / "soat-tri-nho.json"
DE_YEN = dt.timedelta(days=2)  # bản của hai ngày gần nhất chưa gom: việc còn đang làm
NHAC_TOI_DA = 3
DAI_NHAT = 8
_GIO_VN = dt.timezone(dt.timedelta(hours=7))
_COT_CAT = (
    "id", "external_id", "subject_key", "title", "content", "tags", "source_ref", "valid_from", "valid_until", "status", "created_by",
    "created_at", "confidence_tier",
)


# --- E10: gom bản cũ -------------------------------------------------------------------------------------------------


def _y(noi_dung: str) -> frozenset[str]:
    from .wiki_sync import _bo_ngay, _dong_that

    return frozenset(_bo_ngay(d).strip() for d in _dong_that(nfc(noi_dung)))


def _bo_duoc(ban: list[sqlite3.Row], truoc_ngay: str) -> list[tuple[int, int | None]]:
    """[(vị trí bản bỏ, vị trí bản trước nhận khoảng hiệu lực của nó hoặc None)] cho các bản của một trang, cũ trước."""
    ra: list[tuple[int, int | None]] = []
    giu: int | None = None
    for i, r in enumerate(ban):
        duyet = str(r["confidence_tier"] or "VERIFIED") == "VERIFIED"
        if r["status"] != "superseded" or str(r["valid_from"]) >= truoc_ngay:
            giu = i
            continue
        if not duyet and any(b["valid_from"] == r["valid_from"] for b in ban[i + 1 :]):
            ra.append((i, None))
            continue
        cu = ban[giu] if giu is not None else None
        if cu is not None and cu["status"] == "superseded" and _y(cu["content"]) == _y(r["content"]):
            if not duyet or str(cu["confidence_tier"] or "VERIFIED") == "VERIFIED":
                ra.append((i, giu))
                continue
        giu = i
    return ra


def _cat(root: Path, ds: Iterable[sqlite3.Row], now: dt.datetime) -> None:
    """Cất nguyên các bản sắp bỏ. Ghi và đọc lại được thì mới cho bỏ."""
    d = Path(root) / THU_MUC_CU
    d.mkdir(parents=True, exist_ok=True)
    dong = [json.dumps({**{c: r[c] for c in _COT_CAT}, "cat_luc": now.isoformat(timespec="seconds")}, ensure_ascii=False) for r in ds]
    goi = gzip.compress(("\n".join(dong) + "\n").encode("utf-8"))
    if gzip.decompress(goi).decode("utf-8").count("\n") != len(dong):
        raise OSError("bản cất trí nhớ cũ không đọc lại được")
    with (d / f"{now.astimezone(_GIO_VN):%Y-%m}.jsonl.gz").open("ab") as fh:  # gzip nối tiếp nhau vẫn đọc như một tệp
        fh.write(goi)
        fh.flush()


def gom_ban_cu(store: "OfficeMemoryStore", now: dt.datetime) -> int:
    """Bỏ khỏi kho các bản cũ thừa của trang sổ tay, sau khi đã cất. Trả số bản đã bỏ."""
    conn = store.conn
    truoc_ngay = (now.astimezone(_GIO_VN).date() - DE_YEN).isoformat()
    khoa = [r[0] for r in conn.execute(
        "SELECT subject_key FROM memories WHERE category = 'canonical_wiki' AND subject_key LIKE 'wiki:%' "
        "GROUP BY subject_key HAVING SUM(status = 'superseded') > 0"
    )]
    tong = 0
    for k in khoa:
        ban = conn.execute(
            "SELECT * FROM memories WHERE subject_key = ? AND category = 'canonical_wiki' ORDER BY id", (k,)
        ).fetchall()
        bo = _bo_duoc(ban, truoc_ngay)
        if not bo:
            continue
        _cat(Path(store.office_root), [ban[i] for i, _ in bo], now)
        mat = {ban[i]["id"] for i, _ in bo}
        with conn:
            for i, nhan in bo:
                if nhan is not None:
                    conn.execute("UPDATE memories SET valid_until = ? WHERE id = ?", (ban[i]["valid_until"], ban[nhan]["id"]))
            con = [r["id"] for r in ban if r["id"] not in mat]
            for r in ban:
                if r["id"] not in mat and r["superseded_by"] in mat:
                    conn.execute(
                        "UPDATE memories SET superseded_by = ? WHERE id = ?", (next((x for x in con if x > r["id"]), None), r["id"])
                    )
            conn.executemany("DELETE FROM memories WHERE id = ?", [(x,) for x in mat])
        tong += len(bo)
    return tong


def ve_lai_ban_soi(store: "OfficeMemoryStore") -> int:
    """Bản soi do bản cũ của phần mềm viết còn mang cả lịch sử: viết lại một lần. Trả số tệp đã viết lại."""
    wiki = Path(store.office_root) / "wiki"
    n = 0
    for r in store.conn.execute(
        "SELECT DISTINCT department, subject_key, title FROM memories WHERE status = 'active' AND subject_key IS NOT NULL"
    ).fetchall():
        tep = store.duong_ban_soi(str(r["department"]), str(r["subject_key"]))
        if tep.is_file() and tep.parent.parent == wiki.resolve() and "\n## Lịch sử đã thay thế" in tep.read_text(encoding="utf-8"):
            store.sync_wiki_mirror(department=str(r["department"]), subject_key=str(r["subject_key"]), fallback_title=str(r["title"]))
            n += 1
    return n


# --- E11: tự soát ----------------------------------------------------------------------------------------------------

_CUT_RE = re.compile(r"(?:…|\.\.\.)\s*$")
_O_MAU_RE = re.compile(r"`?\[(?:Cập nhật|Điền|Nhập|Ghi|Chỉ|Tên|Chưa)[^`\]]*\]`?|\{\{[^}]+\}\}")
_TRANG_GIA = ("san-pham.md", "faq-da-duyet.md")


def _gon(x: Any, dai: int = 90) -> str:
    s = " ".join(nfc(str(x or "")).split())
    return s if len(s) <= dai else s[: dai - 1].rstrip() + "…"


def _dong_tep(tep: Path) -> list[str]:
    from .wiki_sync import _bo_lich_su

    try:
        return _bo_lich_su(nfc(tep.read_text(encoding="utf-8-sig"))).splitlines()
    except (OSError, UnicodeDecodeError):
        return []


def _chu_cut(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    ra = []
    for r in conn.execute("SELECT id, title, content FROM memories WHERE status = 'active' AND category <> 'canonical_wiki'").fetchall():
        if _CUT_RE.search(str(r[2])):
            ra.append((f"cut:{r[0]}", f"Trí nhớ “{_gon(r[1])}” bị cắt cụt ở cuối: “{_gon(str(r[2])[-60:])}”. Ghi lại cho đủ câu, cùng subject_key."))
    for r in conn.execute("SELECT department, viec_mo, next_steps FROM handoffs").fetchall():
        if _CUT_RE.search(str(r[2] or "")):
            ra.append((f"ca:{r[0]}", f"Bàn giao ca của {r[0]} bị cắt cụt ở phần việc tiếp theo. Ghi lại bằng save_handoff."))
    return ra


def _o_mau(root: Path) -> list[tuple[str, str]]:
    ra = []
    for i, d in enumerate(_dong_tep(root / "CURRENT_RULES.md"), 1):
        if m := _O_MAU_RE.search(d):
            ra.append((f"mau:{fold_vn(m[0])}", f"CURRENT_RULES.md dòng {i} còn ô chưa điền {_gon(m[0], 60)}. Điền trang sổ tay nguồn, máy tự dựng lại quy tắc."))
    return ra


def _con_ghi_cu(conn: sqlite3.Connection, root: Path) -> list[tuple[str, str]]:
    from .loi_chu import dang_hieu_luc, tim_cho_cu

    ra = []
    for r in dang_hieu_luc(conn):
        try:
            cum = json.loads(str(r["tim_cu"] or "[]"))
        except (ValueError, IndexError, KeyError):
            continue
        if cum and (cho := tim_cho_cu(root, cum, tru=[str(r["tep"])])):
            ra.append((
                f"cu:{r['ma']}:{len(cho)}",
                f"Chủ đã chốt “{_gon(r['noi_dung'])}” ({r['ma']}) nhưng còn {len(cho)} chỗ ghi điều cũ: {', '.join(cho[:4])}.",
            ))
    return ra


def _hai_gia(conn: sqlite3.Connection, root: Path) -> list[tuple[str, str]]:
    """Cùng một món mà hai nơi ghi hai giá: so các hàng bảng cùng tên, và so điều chủ chốt với dòng sổ tay nói đúng chuyện đó."""
    from .loi_chu import _tu_khoa, dang_hieu_luc

    hang: dict[str, list[tuple[str, int, str, frozenset[int]]]] = {}
    dong_gia: list[tuple[str, int, str, frozenset[int]]] = []
    for ten in _TRANG_GIA:
        for i, d in enumerate(_dong_tep(root / "wiki" / ten), 1):
            gia = frozenset(so_tien(d))
            if not gia or "~~" in d:
                continue
            dong_gia.append((ten, i, d, gia))
            o = [x.strip() for x in d.strip().strip("|").split("|")] if d.strip().startswith("|") else []
            if o and len(khoa := " ".join(fold_vn(re.sub(r"[*`_]", "", o[0])).split())) >= 4 and not so_tien(o[0]):
                hang.setdefault(khoa, []).append((ten, i, o[0], gia))
    ra = []
    for khoa, ds in hang.items():
        for a in ds:
            for b in ds:
                if a[0] < b[0] and not a[3] & b[3]:
                    ra.append((f"gia:{khoa}", f"“{_gon(a[2], 50)}” có hai giá khác nhau: wiki/{a[0]} dòng {a[1]} và wiki/{b[0]} dòng {b[1]}."))
    for r in dang_hieu_luc(conn):
        gia, tu = frozenset(so_tien(str(r["noi_dung"]))), _tu_khoa(str(r["chu_de"]))
        if not gia or len(tu) < 2:
            continue
        for ten, i, d, g in dong_gia:
            if tu <= _tu_khoa(d) and not gia & g and str(r["tep"]) not in d:
                ra.append((
                    f"chu:{r['ma']}:{ten}",
                    f"Chủ chốt “{_gon(r['noi_dung'])}” ({r['ma']}), wiki/{ten} dòng {i} ghi khác: “{_gon(d.strip('| '))}”.",
                ))
                break
    return ra


def _tep_quyet_dinh_cu(conn: sqlite3.Connection, root: Path) -> list[tuple[str, str]]:
    from .quyet_dinh_cu import con_lai

    ds = con_lai(conn, root)
    if not ds:
        return []
    return [(
        f"quyet-dinh:{len(ds)}",
        f"Còn {len(ds)} tệp trong quyet-dinh/ chưa vào trí nhớ: {', '.join(x.split('/', 1)[1] for x in ds[:5])}. Mỗi ngày đọc tối đa 5 tệp. "
        "Điều chủ chốt mà còn dùng: ghi_loi_chu(tu_tep=…, chu_de, noi_dung, nhom), mỗi điều một lần gọi, chủ xác nhận bằng số trong "
        "viec_cho_chu. Tệp hết hiệu lực, lời duyệt một lần, điều AI tự quyết: ghi_loi_chu(tu_tep=…, khong_can=true).",
    )]


def soat(conn: sqlite3.Connection, root: Path) -> list[tuple[str, str]]:
    """[(khoá, câu cho CEO)], mỗi khoá một lần. Một phần hỏng thì các phần kia vẫn chạy."""
    ra: dict[str, str] = {}
    for ham in (lambda: _con_ghi_cu(conn, root), lambda: _hai_gia(conn, root), lambda: _chu_cut(conn), lambda: _o_mau(root),
                lambda: _tep_quyet_dinh_cu(conn, root)):
        try:
            for khoa, cau in ham():
                ra.setdefault(khoa, cau)
        except (sqlite3.Error, OSError, ValueError):
            continue
    return list(ra.items())


def _doc(root: Path) -> dict[str, Any]:
    try:
        d = json.loads((Path(root) / TEP_SOAT).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return d if isinstance(d, dict) else {}


def can_sua(root: Path) -> list[str]:
    """Các chỗ CEO còn phải lo, từ lượt soát đêm gần nhất."""
    m = _doc(root).get("muc")
    return [str(x.get("cau")) for x in m if isinstance(x, dict) and int(x.get("dem") or 0) <= NHAC_TOI_DA][:DAI_NHAT] if isinstance(m, list) else []


def chay_dem(root: Path, now: dt.datetime) -> dict[str, Any]:
    """Bước đêm: dọn rồi soát. Gọi từ `vong_tuan._don_dep`."""
    from .memory_store import OfficeMemoryStore
    from .wiki_sync import lam_moi_quy_tac

    root = Path(root)
    store = OfficeMemoryStore(db_path=root / ".memory" / "office_brain.db", office_root=root, enable_neural=False)
    try:
        het_han = store.expire_outdated()
        gom, soi = gom_ban_cu(store, now), ve_lai_ban_soi(store)
        lam_moi_quy_tac(store)  # công ty vừa nâng cấp còn giữ quy tắc do bản cũ dựng, chờ ai sửa sổ tay mới dựng lại thì lâu
        thay = soat(store.conn, root)
    finally:
        store.close()
    cu = {str(x.get("khoa")): int(x.get("dem") or 0) for x in _doc(root).get("muc") or [] if isinstance(x, dict)}
    muc = [{"khoa": k, "cau": c, "dem": cu.get(k, 0) + 1} for k, c in thay]
    tep = root / TEP_SOAT
    tam = tep.with_suffix(".tmp")
    tam.write_text(json.dumps({"luc": now.isoformat(timespec="seconds"), "muc": muc}, ensure_ascii=False, indent=1), encoding="utf-8")
    tam.replace(tep)
    return {"het_han": het_han, "gom_ban_cu": gom, "ban_soi_viet_lai": soi, "can_sua": len(muc)}
