"""Sổ lỗi: lỗi lặp ở từ hai phiếu thì thành một luật chung (`ai_office.so_loi`, docs/36 mục 4 và 7: D4, E7).

Trước đợt này máy lấy nguyên câu sửa đầu tiên của một phiếu làm "bài học": ở văn phòng khách bản 5.3.62 cả ba đề xuất đều là
bản chép lỗi một lần, còn dính đường dẫn và mã khách, trong khi sổ bài học trống dù tám lượt chấm trượt. Nay:

* Mỗi lần bài bị bắt sửa, máy ghi đủ các điểm sửa vào sổ, đã bỏ mã, tên, đường dẫn.
* Kỹ năng nào có lỗi ở từ hai phiếu thì CEO đọc (`viec="xem"`, trong báo cáo ngày), tự thấy dòng nào là cùng một lỗi, viết một
  luật chung (`viec="ghi_luat"`). Máy kiểm: đúng là hai phiếu khác nhau, luật không chép lại câu lỗi, không dính mã hay giá.
* Luật đi vào trí nhớ ngay (mức chưa duyệt), và vào kỹ năng khi chủ duyệt: sửa kỹ năng là Làn Đỏ.
"""
from __future__ import annotations

import datetime as dt
import json
import re
import sqlite3
from collections import Counter
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any

from .security import che_ten_nguoi
from .text_vn import fold_vn, nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

CONG_CU = "so_loi"
NGUON = {"cham_cheo": "chấm chéo bắt sửa", "chu": "chủ bắt sửa", "su_co": "lỗi đã tới khách"}
NGUON_DE_XUAT = "loi_lap"
SO_PHIEU_LAP = 2
CON_XET = dt.timedelta(days=45)
DAI_LOI = 600  # một điểm sửa thật dài tới vài trăm chữ; cắt giữa câu thì không biết sai gì
DAI_LUAT = (20, 200)
MOI_KY_NANG, MOI_LAN = 12, 3
TOI_DA_CHO_DUYET = 3  # chủ đọc danh sách năm dòng: đừng đổ chín luật một lúc
# Câu máy tự viết khi người chấm không ghi điểm sửa (`office_ops.submit_peer_review`, ba câu đầu là của bản trước 5.3.86): không
# phải lỗi ai thấy.
_CAU_MAY_CHEM = ("Trục bị trừ điểm: ", "Bổ sung dẫn chứng nguồn VERIFIED", "Cô đọng câu mở đầu 3 giây", "Đối chiếu lại quy chuẩn thương hiệu", "Phủ quyết cứng ")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS so_loi (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ky_nang TEXT NOT NULL,
    vai TEXT NOT NULL DEFAULT '',
    ma_phieu TEXT NOT NULL,
    nguon TEXT NOT NULL,
    noi_dung TEXT NOT NULL,
    trang_thai TEXT NOT NULL DEFAULT 'moi',
    da_xem INTEGER NOT NULL DEFAULT 0,
    luat TEXT NOT NULL DEFAULT '',
    luc TEXT NOT NULL,
    UNIQUE (ma_phieu, noi_dung)
);
CREATE INDEX IF NOT EXISTS idx_so_loi_ky_nang ON so_loi (ky_nang, trang_thai);
"""

MCP_CONG_CU: dict[str, Any] = {
    "name": CONG_CU,
    "description": (
        "Chỉ CEO: biến lỗi lặp thành luật chung. viec=\"xem\": các lỗi bị bắt sửa, theo kỹ năng, chỉ kỹ năng có lỗi ở từ 2 "
        "phiếu; kèm các chỗ trí nhớ sai mà máy soát ra đêm qua. viec=\"ghi_luat\": đưa cac_so (các dòng cùng một lỗi, ở ít nhất 2 phiếu khác nhau) và luat (một câu nói việc "
        "phải làm, đúng cho mọi phiếu sau, không mã, tên, đường dẫn, giá); máy đưa vào trí nhớ và danh sách chờ chủ duyệt. "
        "viec=\"bo_qua\": các dòng không đáng thành luật."
    ),
    "inputSchema": {
        "type": "object",
        "required": ["ma_phien", "viec"],
        "properties": {
            "ma_phien": {"type": "string", "description": "Dòng 'Mã phiên này' do hook in ra"},
            "viec": {"type": "string", "enum": ["xem", "ghi_luat", "bo_qua"]},
            "cac_so": {"type": "array", "items": {"type": "integer"}, "description": "Số của các dòng lỗi"},
            "luat": {"type": "string", "description": f"Một câu, {DAI_LUAT[0]} đến {DAI_LUAT[1]} ký tự"},
            "loai": {
                "type": "string", "enum": ["kiem", "buoc_lam"], "default": "kiem",
                "description": "kiem: thêm một dòng vào danh sách kiểm. buoc_lam: kỹ năng thiếu hẳn một bước",
            },
        },
    },
}


class LoiSo(ValueError):
    """Câu từ chối trả thẳng cho CEO."""


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(_SCHEMA)


# --- bỏ phần riêng của một phiếu, một khách ----------------------------------------------------------------------------

_BO: tuple[tuple[re.Pattern[str], str], ...] = tuple(
    (re.compile(mau, co), thay)
    for mau, co, thay in (
        (r"\b(?:https?://|www\.)\S+", re.I, "[đường dẫn]"),
        (r"[\w.+-]+(?:@|\*{3}@)[\w-]+(?:\.[\w-]+)+", 0, "[thư điện tử]"),
        # Tệp của một phiếu: thư mục bài làm, đầu vào, bản nháp. Trang sổ tay (wiki/…) là nơi chung nên giữ.
        (r"`?(?:[A-Za-z]:[\\/])?(?:thanh-pham|dau-vao|tasks|ban-giao|campaigns|quyet-dinh|de-xuat)[\\/][^\s`,;)]*`?", 0, "tệp bài làm"),
        (r"`?\b(?:DEC|RED|SKP|MT|QC|QD|LC|SOUL|FACT)-[\w-]*\d[\w-]*`?", 0, "[mã]"),
        (r"`?\b\d{6}-\d{2,3}[a-z]{0,2}\b`?", re.I, "[mã]"),
        (r"`?\bT\d{4}-\d{2}[a-z]?\b`?", 0, "[mã]"),
        (r"`?\b[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}\b`?", re.I, "[mã]"),
        (r"`?\b(?=[\w-]*\d)(?=[\w-]*[a-z])[a-z]{0,12}[_-]?[0-9a-z]{10,}\b`?", re.I, "[mã]"),
        (r"(?<![\w.,])\+?\d[\d .]{7,}\d(?![\w,])", 0, "[số]"),
        (r"\b\d{2,4}\*{2,}\d{0,4}\b", 0, "[số]"),
    )
)
_THUA = re.compile(r"\(\s*[,;]?\s*\)|\[\s*\]|\s+(?=[,.;:!?)])")
_CHO_TRONG = re.compile(r"\[(?:đường dẫn|thư điện tử|mã|số|đã che tên)\]|\btệp bài làm\b")


def lam_sach(chu: Any) -> str:
    """Bỏ mã, tên, đường dẫn, số điện thoại: phần còn lại là chuyện gì sai."""
    from .skill_evolution import redact_company_pii

    s = che_ten_nguoi(redact_company_pii(nfc(str(chu or ""))))
    for mau, thay in _BO:
        s = mau.sub(thay, s)
    return " ".join(_THUA.sub("", " ".join(s.split())).split()).strip(" -•*")


def _loi_nghia(chu: str) -> str:
    """Chữ để so hai câu có là một không: bỏ dấu, bỏ chỗ đã che."""
    return " ".join(re.findall(r"\w+", fold_vn(_CHO_TRONG.sub(" ", chu)).lower()))


def _gon(s: str) -> str:
    return s if len(s) <= DAI_LOI else s[: DAI_LOI - 1].rsplit(" ", 1)[0] + "…"


# --- ghi lỗi ----------------------------------------------------------------------------------------------------------


def ghi(
    conn: sqlite3.Connection, *, ky_nang: str, vai: str, ma_phieu: str, cac_loi: Iterable[Any], nguon: str = "cham_cheo",
    now: dt.datetime | None = None,
) -> int:
    """Ghi mọi điểm sửa của một lần bị bắt sửa. Trả số dòng mới. Không commit: bên gọi đang ở trong giao dịch của phiếu."""
    ky_nang, ma_phieu = nfc(str(ky_nang or "")).strip(), nfc(str(ma_phieu or "")).strip()
    if not ky_nang or not ma_phieu:
        return 0
    if conn.execute("SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = 'so_loi'").fetchone() is None:
        for cau in _SCHEMA.split(";"):  # `executescript` tự commit giao dịch đang mở
            if cau.strip():
                conn.execute(cau)
    luc = (now or dt.datetime.now(dt.timezone.utc)).astimezone(dt.timezone.utc).isoformat(timespec="seconds")
    moi = 0
    for x in cac_loi:
        s = lam_sach(x)
        if len(_loi_nghia(s)) < 8:
            continue  # "sửa lại", "[mã]": không nói sai gì
        cur = conn.execute(
            "INSERT OR IGNORE INTO so_loi (ky_nang, vai, ma_phieu, nguon, noi_dung, luc) VALUES (?, ?, ?, ?, ?, ?)",
            (ky_nang, nfc(str(vai or "")).strip(), ma_phieu, nguon if nguon in NGUON else "cham_cheo", _gon(s), luc),
        )
        moi += cur.rowcount
    return moi


def nap_lich_su(conn: sqlite3.Connection, now: dt.datetime) -> int:
    """Lấy các lần bị bắt sửa còn trong lịch sử phiếu (45 ngày): công ty đang chạy có bài học ngay, không đợi mắc lại từ đầu.

    Gọi lại bao nhiêu lần cũng được: dòng đã có thì bỏ qua, dòng đã thành luật giữ nguyên."""
    try:
        ds = conn.execute(
            "SELECT h.ma_phieu, t.skill_name, t.assignee_slug, h.loai, h.chi_tiet, h.tao_luc FROM phieu_hoat_dong h "
            "JOIN office_tasks t ON t.task_code = h.ma_phieu WHERE h.loai IN ('cham_cheo', 'duyet') AND h.tao_luc >= ? "
            "AND COALESCE(t.skill_name, '') <> ''", (_moc(now),),
        ).fetchall()
    except sqlite3.OperationalError:
        return 0  # kho cũ chưa có lịch sử phiếu
    moi = 0
    for ma, ky_nang, vai, loai, chi_tiet, luc in ds:
        try:
            d, t = json.loads(str(chi_tiet or "{}")), dt.datetime.fromisoformat(str(luc))
        except ValueError:
            continue
        if loai == "cham_cheo" and d.get("dat") is False:
            loi = [x for x in d.get("diem_sua") or [] if not str(x).startswith(_CAU_MAY_CHEM)]
            moi += ghi(conn, ky_nang=ky_nang, vai=vai, ma_phieu=ma, cac_loi=loi, now=t)
        elif loai == "duyet" and d.get("ket_luan") in ("yêu cầu sửa", "bác bỏ") and d.get("ghi_chu"):
            moi += ghi(conn, ky_nang=ky_nang, vai=vai, ma_phieu=ma, cac_loi=[d["ghi_chu"]], nguon="chu", now=t)
    return moi


# --- CEO đọc và viết luật -----------------------------------------------------------------------------------------------


def _moc(now: dt.datetime) -> str:
    return (now - CON_XET).astimezone(dt.timezone.utc).isoformat(timespec="seconds")


def nhom_lap(conn: sqlite3.Connection, now: dt.datetime) -> list[dict[str, Any]]:
    """Kỹ năng có lỗi chưa học ở từ hai phiếu, và có dòng CEO chưa đọc. Kỹ năng nhiều phiếu bị sửa đứng trước."""
    ensure_schema(conn)
    theo: dict[str, list[tuple[Any, ...]]] = {}
    for r in conn.execute(
        "SELECT id, ky_nang, ma_phieu, nguon, noi_dung, da_xem FROM so_loi WHERE trang_thai = 'moi' AND luc >= ? ORDER BY da_xem, luc DESC, id DESC",
        (_moc(now),),
    ).fetchall():
        theo.setdefault(str(r[1]), []).append(tuple(r))
    ra = []
    for ky_nang, dong in theo.items():
        phieu = {d[2] for d in dong}
        if len(phieu) < SO_PHIEU_LAP or all(d[5] for d in dong):
            continue
        ra.append({
            "ky_nang": ky_nang, "so_phieu": len(phieu),
            "loi": [
                {"so": int(d[0]), "phieu": str(d[2]), "ai_thay": NGUON.get(str(d[3]), str(d[3])), "loi": str(d[4])}
                for d in dong[:MOI_KY_NANG]
            ],
        })
    return sorted(ra, key=lambda n: -n["so_phieu"])


def _so_cho_duyet(conn: sqlite3.Connection) -> int:
    try:
        return int(conn.execute(
            "SELECT COUNT(*) FROM skill_overlay_proposals WHERE status = 'pending' AND trigger_source = ?", (NGUON_DE_XUAT,)
        ).fetchone()[0])
    except sqlite3.OperationalError:
        return 0


_CAU_DAY = f"Đang có {TOI_DA_CHO_DUYET} luật chờ chủ duyệt. Đọc các luật đó cho chủ trước; chủ duyệt xong thì viết tiếp, lỗi vẫn nằm trong sổ."


def xem(conn: sqlite3.Connection, root: Path, now: dt.datetime) -> dict[str, Any]:
    from .skill_evolution import _read_current_overlay, parse_overlay_markdown

    ensure_schema(conn)
    nap_lich_su(conn, now)
    if _so_cho_duyet(conn) >= TOI_DA_CHO_DUYET:
        conn.commit()
        return {"ok": True, "nhom": [], "con_ky_nang_khac": 0, "cach_lam": _CAU_DAY}
    tat_ca = nhom_lap(conn, now)
    nhom = tat_ca[:MOI_LAN]
    for n in nhom:
        try:
            cu = parse_overlay_markdown(_read_current_overlay(root, n["ky_nang"]))
        except (OSError, ValueError):
            cu = {}
        n["da_co_luat"] = [*cu.get("workflow_notes", []), *cu.get("extra_checks", [])]
        conn.executemany("UPDATE so_loi SET da_xem = 1 WHERE id = ?", [(x["so"],) for x in n["loi"]])
    conn.commit()
    return {
        "ok": True, "nhom": nhom, "con_ky_nang_khac": len(tat_ca) - len(nhom),
        "cach_lam": (
            "Không có lỗi nào lặp." if not nhom else
            "Trong từng kỹ năng, tìm các dòng là cùng một lỗi ở ít nhất 2 phiếu khác nhau. Có thì viết một luật chung: nói việc phải "
            f"làm, người chưa đọc phiếu nào vẫn hiểu, tối đa {DAI_LUAT[1]} ký tự; không chép lại câu lỗi, không mã, tên, đường dẫn, giá. "
            "Gọi so_loi(viec=\"ghi_luat\", cac_so=[…], luat=\"…\"). Một dòng nói hai lỗi thì dùng được cho hai luật. "
            f"Tối đa {TOI_DA_CHO_DUYET} luật chờ duyệt một lúc: chọn lỗi lặp ở nhiều phiếu nhất, gộp các lỗi gần nhau. da_co_luat đã nói "
            "điều đó mà vẫn lặp: viết lại luật cho rõ hơn. Lỗi mới thấy ở một phiếu thì để yên, máy giữ trong sổ chờ lặp; chỉ bo_qua "
            "dòng không phải lỗi. Đừng ghép cho có."
        ),
    }


def _cac_dong(conn: sqlite3.Connection, cac_so: Any) -> list[tuple[Any, ...]]:
    ds = cac_so if isinstance(cac_so, (list, tuple)) else [cac_so]
    so = list(dict.fromkeys(int(x) for x in ds if str(x).strip().lstrip("-").isdigit()))
    if not so:
        raise LoiSo("Thiếu cac_so: số của các dòng lỗi, lấy từ viec=\"xem\".")
    dong = conn.execute(
        f"SELECT id, ky_nang, vai, ma_phieu, noi_dung FROM so_loi WHERE trang_thai <> 'bo_qua' AND id IN ({', '.join('?' * len(so))})", so
    ).fetchall()
    if len(dong) != len(so):
        thieu = sorted(set(so) - {int(d[0]) for d in dong})
        raise LoiSo(f"Không có dòng {', '.join(map(str, thieu))}, hoặc dòng đó đã bỏ qua. Gọi viec=\"xem\" lấy lại số.")
    return [tuple(d) for d in dong]


def kiem_luat(luat: str, cac_loi: Iterable[str]) -> str:
    """Luật đã gọn, hoặc `LoiSo` nói phải sửa gì."""
    from .skill_evolution import lint_skill_overlay_bullet

    s = " ".join(nfc(str(luat or "")).split()).strip(" -•*")
    if not DAI_LUAT[0] <= len(s) <= DAI_LUAT[1]:
        raise LoiSo(f"luat: một câu, {DAI_LUAT[0]} đến {DAI_LUAT[1]} ký tự (đang {len(s)}).")
    if lam_sach(s) != s.strip(" -•*"):
        raise LoiSo("Luật còn mã, tên người, đường dẫn hoặc số riêng của một phiếu. Bỏ đi, viết cho mọi phiếu sau.")
    kq = lint_skill_overlay_bullet(s)
    if not kq["ok"]:
        raise LoiSo(str(kq["reason"]))
    nghia = _loi_nghia(s)
    if any(nghia == _loi_nghia(x) for x in cac_loi):
        raise LoiSo("Đây là bản chép câu lỗi. Viết thành việc phải làm: làm gì, lúc nào, so với cái gì.")
    return s


def ghi_luat(
    ops: "OfficeOperationsEngine", *, cac_so: Any, luat: str, loai: str = "kiem", now: dt.datetime | None = None
) -> dict[str, Any]:
    from .skill_evolution import classify_and_stage_skill_feedback

    conn, luc = ops.conn, now or dt.datetime.now(dt.timezone.utc)
    ensure_schema(conn)
    dong = _cac_dong(conn, cac_so)
    ky_nang = {str(d[1]) for d in dong}
    if len(ky_nang) > 1:
        raise LoiSo(f"Các dòng thuộc nhiều kỹ năng ({', '.join(sorted(ky_nang))}). Mỗi luật cho một kỹ năng.")
    phieu = list(dict.fromkeys(str(d[3]) for d in dong))
    if len(phieu) < SO_PHIEU_LAP:
        raise LoiSo("Mới thấy ở một phiếu. Lỗi một lần chưa thành luật: để lại sổ, lặp nữa thì ghi.")
    cau = kiem_luat(luat, [str(d[4]) for d in dong])
    if _so_cho_duyet(conn) >= TOI_DA_CHO_DUYET:
        conn.executemany("UPDATE so_loi SET da_xem = 0 WHERE id = ? AND trang_thai = 'moi'", [(d[0],) for d in dong])
        conn.commit()
        raise LoiSo(_CAU_DAY)
    slug, vai = ky_nang.pop(), Counter(str(d[2]) for d in dong).most_common(1)[0][0]
    ghi_chu = f"Lặp ở {len(phieu)} phiếu: {', '.join(phieu)}"
    try:
        kq = classify_and_stage_skill_feedback(
            conn, Path(ops.office_root), skill_slug=slug, proposed_bullet=cau, trigger_source=NGUON_DE_XUAT,
            target_section="workflow_notes" if loai == "buoc_lam" else "extra_checks", axis_label="Đúng đề", agent_slug=vai,
            task_code=phieu[0], reason_evidence=ghi_chu, is_memory_db=ops.store.is_memory_db,
        )
    except ValueError as exc:
        raise LoiSo(f"Chưa ghi được luật cho kỹ năng {slug}: {exc}") from exc
    if kq.get("route") == "suppressed_rejected":
        _dat(conn, dong, "bo_qua", cau)
        return {"ok": True, "da_bo": True, "cau": "Chủ từng bác một luật như vậy nên không trình lại. Các dòng lỗi đã đóng."}
    _dat(conn, dong, "da_hoc", cau)
    ops.store.remember(
        title=f"Bài học ({slug}): {cau[:80]}", content=f"{cau} [{ghi_chu}; chờ chủ duyệt mới vào kỹ năng {slug}]",
        department=ops._role_department_key(vai) or "global", category="lesson", subject_key=khoa_nho(slug, cau),
        tags=["bài học", "lỗi lặp"], source_ref=f"so_loi:{','.join(str(d[0]) for d in dong)}", created_by="ceo",
        confidence_tier="HYPOTHESIS",
    )
    return {
        "ok": True, "ma_de_xuat": kq.get("decision_id") or kq.get("proposal_code"), "ky_nang": slug, "luat": cau,
        "cau": (
            f"Đã ghi. Luật vào trí nhớ ngay, và vào kỹ năng {slug} khi chủ duyệt. Đọc cho chủ trong danh sách viec_cho_chu: "
            f"“{cau}” (đội mắc {len(phieu)} lần).{_dong_bi_day_ra(Path(ops.office_root), slug, loai)}"
        ),
    }


def _dong_bi_day_ra(root: Path, ky_nang: str, loai: str) -> str:
    """Tệp riêng của một kỹ năng chỉ giữ ba dòng mỗi mục: luật mới vào thì dòng cũ nhất rơi ra, phải nói trước."""
    from .skill_evolution import MAX_EXTRA_CHECKS, MAX_WORKFLOW_NOTES, _read_current_overlay, parse_overlay_markdown

    muc, tran = ("workflow_notes", MAX_WORKFLOW_NOTES) if loai == "buoc_lam" else ("extra_checks", MAX_EXTRA_CHECKS)
    try:
        cu = parse_overlay_markdown(_read_current_overlay(root, ky_nang))[muc]
    except (OSError, ValueError):
        return ""
    return f" Kỹ năng này đã đủ {tran} dòng: duyệt luật mới thì dòng cũ nhất bị thay: “{cu[0]}”. Còn cần thì gộp hai điều làm một." if len(cu) >= tran else ""


def khoa_nho(ky_nang: str, luat: str) -> str:
    import hashlib

    return f"bai-hoc/{ky_nang}/{hashlib.sha256(_loi_nghia(luat).encode()).hexdigest()[:10]}"


def _dat(conn: sqlite3.Connection, dong: Iterable[tuple[Any, ...]], trang_thai: str, luat: str = "") -> None:
    conn.executemany("UPDATE so_loi SET trang_thai = ?, luat = ? WHERE id = ?", [(trang_thai, luat, int(d[0])) for d in dong])
    conn.commit()


def chay_cong_cu(ops: "OfficeOperationsEngine", args: Mapping[str, Any], *, now: dt.datetime | None = None) -> dict[str, Any]:
    """Công cụ `so_loi`."""
    from . import lenh_chu

    if not lenh_chu._la_ceo(ops, nfc(str(args.get("ma_phien") or "")).strip()):
        return lenh_chu._loi("Chỉ đoạn chat CEO được đọc và viết sổ lỗi.")
    viec, luc = str(args.get("viec") or "xem"), now or dt.datetime.now(dt.timezone.utc)
    try:
        if viec == "xem":
            from .tri_nho_dem import can_sua

            kq = xem(ops.conn, Path(ops.office_root), luc)
            if muc := can_sua(Path(ops.office_root)):
                kq["tri_nho_can_sua"] = muc
                kq["cach_lam"] += (
                    " tri_nho_can_sua là các chỗ máy soát đêm qua thấy sai: tự sửa hoặc giao vai giữ tệp sửa trong hôm nay. Không rõ "
                    "giá nào đúng thì hỏi chủ một câu có cả hai số."
                )
            return kq
        if viec == "ghi_luat":
            return ghi_luat(ops, cac_so=args.get("cac_so"), luat=str(args.get("luat") or ""), loai=str(args.get("loai") or "kiem"), now=luc)
        if viec == "bo_qua":
            ensure_schema(ops.conn)
            dong = _cac_dong(ops.conn, args.get("cac_so"))
            _dat(ops.conn, dong, "bo_qua")
            return {"ok": True, "cau": f"Đã bỏ qua {len(dong)} dòng."}
        raise LoiSo("viec chỉ nhận xem, ghi_luat, bo_qua.")
    except LoiSo as exc:
        return lenh_chu._loi(str(exc))
