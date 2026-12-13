"""Thư viện nhân vật và sản phẩm cho video Google Flow, và lựa chọn của chủ đi theo phiếu.

Chủ lưu nhân vật (ảnh chân dung, giọng, kiểu tóc, trang phục) và sản phẩm (tối đa 8 ảnh) một lần trên web, rồi bấm chọn
khi giao việc. Lúc giao, ảnh được chép sang `dau-vao/video/<mã phiếu>/b<bản>/`: sửa thư viện sau đó không làm lệch video
đang làm. Lựa chọn nằm ở cột `office_tasks.video_chon` (JSON), phiếu con nhận theo phiếu cha.

Không import office_ops (tránh vòng nhập).
"""
from __future__ import annotations

import hashlib
import io
import json
import re
import shutil
import sqlite3
import time
import uuid
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import quote

from .memory_store import now_iso
from .text_vn import fold_vn, nfc

if TYPE_CHECKING:
    from .office_ops import OfficeOperationsEngine

THU_MUC = "dau-vao/thu-vien"
THU_MUC_TAM = f"{THU_MUC}/tam"
THU_MUC_PHIEU = "dau-vao/video"
TEP_MUC_LUC = f"{THU_MUC}/MUC-LUC.md"
TEP_THANH_PHAN = "thanh-phan.json"
DUONG_ANH = "/api/v6/thu-vien/anh?duong="

SO_ANH_TOI_DA = 8  # ô ảnh sản phẩm, bối cảnh của Google Flow trong TTA VideoFlow
SO_NHAN_VAT_TOI_DA = 4
ANH_TOI_DA_BYTE = 10 * 1024 * 1024
CANH_ANH_NHO = 480
GIAY_GIU_ANH_TAM = 24 * 3600

MIEN: dict[str, str] = {"northern": "miền Bắc", "southern": "miền Nam", "neutral": "trung tính"}
GIOI: dict[str, str] = {"nu": "nữ", "nam": "nam"}
LOAI: dict[str, str] = {"ai": "nhân vật do AI tạo", "nguoi_that": "người thật"}
# Danh sách `voices` của app TTA VideoFlow (flow_get_plan, 13/12/2026), chia theo giới; giọng đầu là mặc định.
GIONG: dict[str, tuple[str, ...]] = {
    "nu": (
        "Vindemiatrix", "Aoede", "Kore", "Achernar", "Autonoe", "Callirrhoe", "Despina", "Erinome", "Laomedeia",
        "Leda", "Pulcherrima", "Sulafat", "Zephyr",
    ),
    "nam": (
        "Charon", "Achird", "Algenib", "Algieba", "Alnilam", "Enceladus", "Fenrir", "Gacrux", "Iapetus", "Orus",
        "Puck", "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Umbriel", "Zubenelgenubi",
    ),
}

SCHEMA = """
CREATE TABLE IF NOT EXISTS video_nhan_vat (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten TEXT NOT NULL,
    gioi TEXT NOT NULL,
    mien TEXT NOT NULL,
    giong TEXT NOT NULL,
    toc TEXT NOT NULL DEFAULT '',
    trang_phuc TEXT NOT NULL DEFAULT '',
    ghi_chu TEXT NOT NULL DEFAULT '',
    loai TEXT NOT NULL,
    cho_phep_luc TEXT NOT NULL DEFAULT '',
    mac_dinh INTEGER NOT NULL DEFAULT 0,
    anh TEXT NOT NULL,
    an INTEGER NOT NULL DEFAULT 0,
    tao_luc TEXT NOT NULL,
    cap_nhat TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS video_san_pham (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ten TEXT NOT NULL,
    ghi_chu TEXT NOT NULL DEFAULT '',
    anh_json TEXT NOT NULL,
    an INTEGER NOT NULL DEFAULT 0,
    tao_luc TEXT NOT NULL,
    cap_nhat TEXT NOT NULL
);
"""

_TEN_TEP_TAM = re.compile(r"[0-9a-f]{32}\.(jpg|png)")
LOI_LOAI_ANH = "Anh/chị chỉ gửi ảnh JPG, PNG hoặc WEBP giúp em"
LOI_ANH_NANG = "Có ảnh nặng quá 10 MB, anh/chị chọn ảnh nhỏ hơn giúp em"


def ensure_schema(conn: sqlite3.Connection) -> None:
    conn.executescript(SCHEMA)


# --- Ảnh --------------------------------------------------------------------------------------------------


def _duong_nho(duong: Path) -> Path:
    return duong.with_name(f"{duong.stem}.nho.jpg")


def _ghi_anh_nho(duong: Path) -> None:
    """Ảnh thu nhỏ cho danh sách trên web (ảnh gốc giữ nguyên để nạp vào Flow). Lỗi thì web dùng ảnh gốc."""
    from PIL import Image, ImageOps

    try:
        with Image.open(duong) as goc:
            anh = ImageOps.exif_transpose(goc).convert("RGB")
        anh.thumbnail((CANH_ANH_NHO, CANH_ANH_NHO))
        anh.save(_duong_nho(duong), "JPEG", quality=82)
    except Exception:  # noqa: BLE001
        _duong_nho(duong).unlink(missing_ok=True)


def luu_anh_tam(root: Path, noi_dung: bytes) -> dict[str, str]:
    """Nhận một ảnh vừa tải lên, kiểm theo nội dung, cất ở thư mục tạm; tạo hay sửa thẻ thì chép vào thư viện."""
    from PIL import Image

    if len(noi_dung) > ANH_TOI_DA_BYTE:
        raise ValueError(LOI_ANH_NANG)
    try:
        with Image.open(io.BytesIO(noi_dung)) as anh:
            dang = str(anh.format or "")
            if dang not in ("JPEG", "PNG", "WEBP"):
                raise ValueError(LOI_LOAI_ANH)
            if anh.width * anh.height > 80_000_000:
                raise ValueError("Ảnh quá lớn, anh/chị chọn ảnh dưới 80 triệu điểm ảnh giúp em")
            if min(anh.size) < 256:
                raise ValueError("Ảnh quá nhỏ: mỗi cạnh cần ít nhất 256 điểm ảnh để Flow giữ đúng hình")
            anh.load()
            if dang == "WEBP":  # app nhận JPG/PNG: đổi sang PNG, không mất nét
                ra = io.BytesIO()
                anh.convert("RGBA" if "A" in anh.getbands() else "RGB").save(ra, "PNG")
                noi_dung, dang = ra.getvalue(), "PNG"
    except ValueError:
        raise
    except Exception as exc:  # noqa: BLE001 - tệp hỏng hoặc không phải ảnh
        raise ValueError(LOI_LOAI_ANH) from exc
    tam = Path(root) / THU_MUC_TAM
    tam.mkdir(parents=True, exist_ok=True)
    cu = time.time() - GIAY_GIU_ANH_TAM
    for p in tam.iterdir():  # ảnh chọn rồi bỏ: dọn sau một ngày
        try:
            if p.is_file() and p.stat().st_mtime < cu:
                p.unlink()
        except OSError:
            continue
    dich = tam / f"{uuid.uuid4().hex}.{'jpg' if dang == 'JPEG' else 'png'}"
    dich.write_bytes(noi_dung)
    _ghi_anh_nho(dich)
    return {"tep": dich.name, "url": url_anh(root, f"{THU_MUC_TAM}/{dich.name}")}


def url_anh(root: Path, rel: str) -> str:
    """Đường web của ảnh: bản thu nhỏ nếu có, không thì ảnh gốc."""
    p = _duong_nho(Path(root) / rel)
    if p.is_file():
        rel = f"{rel.rsplit('/', 1)[0]}/{p.name}"
    return DUONG_ANH + quote(rel, safe="")


def tim_anh(root: Path, rel: str) -> tuple[Path, str] | None:
    """Ảnh để web hiện: chỉ JPG/PNG nằm trong thư viện hoặc thư mục ảnh của phiếu."""
    sach = str(rel or "").replace("\\", "/").strip().lstrip("/")
    loai = {".jpg": "image/jpeg", ".png": "image/png"}.get(Path(sach).suffix.lower())
    if loai is None:
        return None
    try:
        goc = Path(root).resolve()
        dich = (goc / sach).resolve()
    except (OSError, ValueError):
        return None
    if not any((goc / d).resolve() in dich.parents for d in (THU_MUC, THU_MUC_PHIEU)) or not dich.is_file():
        return None
    return dich, loai


def _nhan_anh_tam(root: Path, ten: str, thu_muc_rel: str) -> str:
    """Chép một ảnh tạm vào thư viện; trả đường dẫn tính từ thư mục công ty. Bản tạm tự dọn sau một ngày."""
    nguon = Path(root) / THU_MUC_TAM / str(ten or "")
    if not _TEN_TEP_TAM.fullmatch(str(ten or "")) or not nguon.is_file():
        raise ValueError("Ảnh vừa chọn không còn, anh/chị chọn lại giúp em")
    dich = Path(root) / thu_muc_rel / str(ten)
    dich.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(nguon, dich)
    if _duong_nho(nguon).is_file():
        shutil.copyfile(_duong_nho(nguon), _duong_nho(dich))
    return f"{thu_muc_rel}/{ten}"


# --- Thẻ nhân vật, sản phẩm --------------------------------------------------------------------------------


def _chu(v: Any, toi_da: int, ten_o: str) -> str:
    s = " ".join(nfc(str(v or "")).split())
    if len(s) > toi_da:
        raise ValueError(f"{ten_o} dài quá {toi_da} ký tự")
    return s


def _ten(v: Any) -> str:
    s = _chu(v, 60, "Tên")
    if not s:
        raise ValueError("Anh/chị điền tên giúp em")
    return s


def _hang(conn: sqlite3.Connection, sql: str, args: tuple[Any, ...] = ()) -> list[dict[str, Any]]:
    cur = conn.execute(sql, args)
    cot = [c[0] for c in cur.description]
    return [dict(zip(cot, tuple(r))) for r in cur.fetchall()]


def _doc(conn: sqlite3.Connection, bang: str, ma: int) -> dict[str, Any]:
    ds = _hang(conn, f"SELECT * FROM {bang} WHERE id = ?", (int(ma),))
    if not ds:
        raise KeyError("Không có thẻ này trong thư viện")
    return ds[0]


def _kiem_trung_ten(conn: sqlite3.Connection, bang: str, ten: str, tru: int | None) -> None:
    for r in conn.execute(f"SELECT id, ten FROM {bang} WHERE an = 0").fetchall():
        if int(r[0]) != tru and nfc(str(r[1])).casefold() == ten.casefold():
            raise ValueError(f"Đã có tên {ten} trong thư viện, anh/chị đặt tên khác giúp em")


def _giong_tu_chon(conn: sqlite3.Connection, gioi: str) -> str:
    """Giọng chưa nhân vật nào dùng, để mỗi nhân vật một giọng; dùng hết thì lấy giọng mặc định."""
    da = {str(r[0]) for r in conn.execute("SELECT giong FROM video_nhan_vat WHERE an = 0").fetchall()}
    return next((g for g in GIONG[gioi] if g not in da), GIONG[gioi][0])


def _cau_giong(r: Mapping[str, Any]) -> str:
    return f"Giọng {GIOI.get(r['gioi'], '')}, {MIEN.get(r['mien'], '')}"


def _dto_nhan_vat(root: Path, r: Mapping[str, Any]) -> dict[str, Any]:
    giu = ("ten", "gioi", "mien", "giong", "toc", "trang_phuc", "ghi_chu", "loai", "cho_phep_luc")
    return {
        "id": int(r["id"]),
        **{k: r[k] for k in giu},
        "mac_dinh": bool(r["mac_dinh"]),
        "anh": url_anh(root, r["anh"]),
        "mo_ta": _cau_giong(r),
    }


def _dto_san_pham(root: Path, r: Mapping[str, Any]) -> dict[str, Any]:
    return {
        "id": int(r["id"]),
        "ten": r["ten"],
        "ghi_chu": r["ghi_chu"],
        "anh": [{"tep": a, "url": url_anh(root, a)} for a in json.loads(r["anh_json"])],
    }


def _tat_ca(conn: sqlite3.Connection) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    return (
        _hang(conn, "SELECT * FROM video_nhan_vat WHERE an = 0 ORDER BY mac_dinh DESC, id"),
        _hang(conn, "SELECT * FROM video_san_pham WHERE an = 0 ORDER BY id"),
    )


def liet_ke(conn: sqlite3.Connection, root: Path) -> dict[str, Any]:
    nv, sp = _tat_ca(conn)
    return {
        "nhan_vat": [_dto_nhan_vat(root, r) for r in nv],
        "san_pham": [_dto_san_pham(root, r) for r in sp],
        "giong": {k: list(v) for k, v in GIONG.items()},
        "so_anh_toi_da": SO_ANH_TOI_DA,
        "so_nhan_vat_toi_da": SO_NHAN_VAT_TOI_DA,
    }


def ghi_muc_luc(conn: sqlite3.Connection, root: Path) -> None:
    """Bản đọc cho nhân sự AI (không đọc được bảng): có ai, có món gì, ảnh ở đâu."""

    def o(v: Any) -> str:
        return str(v or "").replace("|", "/")

    nv, sp = _tat_ca(conn)
    dong = [
        "# Thư viện nhân vật và sản phẩm cho video",
        "",
        "> Máy chủ tự ghi lại mỗi khi chủ sửa thư viện trên web (trang Nhân vật, sản phẩm). Đừng sửa tệp này.",
        "",
        "## Nhân vật",
        "",
        "| Tên | Mặc định | Ảnh chân dung | Giọng | Miền | Kiểu tóc | Trang phục | Loại | Ghi chú |",
        "|---|---|---|---|---|---|---|---|---|",
    ]
    for r in nv:
        loai = LOAI[r["loai"]]
        if r["cho_phep_luc"]:
            loai += f", chủ xác nhận đã được phép lúc {r['cho_phep_luc']}"
        dong.append(
            f"| {o(r['ten'])} | {'có' if r['mac_dinh'] else ''} | `{r['anh']}` | {r['giong']} ({GIOI[r['gioi']]}) | "
            f"{r['mien']} | {o(r['toc'])} | {o(r['trang_phuc'])} | {loai} | {o(r['ghi_chu'])} |"
        )
    if not nv:
        dong.append("| chưa có | | | | | | | | |")
    dong += ["", "## Sản phẩm", "", "| Tên | Ảnh | Ghi chú |", "|---|---|---|"]
    for r in sp:
        anh = ", ".join(f"`{a}`" for a in json.loads(r["anh_json"]))
        dong.append(f"| {o(r['ten'])} | {anh} | {o(r['ghi_chu'])} |")
    if not sp:
        dong.append("| chưa có | | |")
    tep = Path(root) / TEP_MUC_LUC
    tep.parent.mkdir(parents=True, exist_ok=True)
    tep.write_text(nfc("\n".join(dong) + "\n"), encoding="utf-8", newline="\n")


def _ghi_the(conn: sqlite3.Connection, bang: str, o: dict[str, Any], ma: int | None) -> int:
    gio = now_iso()
    o = {**o, "cap_nhat": gio}
    if ma is None:
        o["tao_luc"] = gio
        cur = conn.execute(
            f"INSERT INTO {bang} ({', '.join(o)}) VALUES ({', '.join('?' * len(o))})", tuple(o.values())
        )
        return int(cur.lastrowid or 0)
    conn.execute(f"UPDATE {bang} SET {', '.join(f'{k} = ?' for k in o)} WHERE id = ?", (*o.values(), int(ma)))
    return int(ma)


def luu_nhan_vat(conn: sqlite3.Connection, root: Path, du: Mapping[str, Any], ma: int | None = None) -> dict[str, Any]:
    """Tạo (`ma` None) hoặc sửa một nhân vật; ô không gửi (None) thì giữ như cũ."""
    cu = _doc(conn, "video_nhan_vat", ma) if ma is not None else {}

    def lay(k: str, mac_dinh: Any = "") -> Any:
        return du[k] if du.get(k) is not None else cu.get(k, mac_dinh)

    ten = _ten(lay("ten"))
    gioi, mien, loai = str(lay("gioi", "nu")), str(lay("mien", "northern")), str(lay("loai"))
    if gioi not in GIOI or mien not in MIEN:
        raise ValueError("Giới tính hoặc miền không hợp lệ")
    if loai not in LOAI:  # không đoán hộ: mặt người thật cần lời đồng ý của người đó
        raise ValueError("Anh/chị chọn ảnh này là nhân vật do AI tạo hay người thật giúp em")
    giong = str(lay("giong") or "")
    if giong and giong not in GIONG[gioi]:
        if du.get("giong"):
            raise ValueError(f"Giọng {giong} không phải giọng {GIOI[gioi]}")
        giong = ""  # chủ chỉ đổi giới tính: chọn lại giọng cho khớp
    giong = giong or _giong_tu_chon(conn, gioi)
    cho_phep_luc = ""
    if loai == "nguoi_that":
        # Ảnh khác là có thể người khác: lời xác nhận cũ chỉ còn giá trị khi giữ nguyên ảnh.
        cu_con = "" if du.get("anh") else str(cu.get("cho_phep_luc") or "")
        cho_phep = du.get("cho_phep")
        cho_phep_luc = cu_con if cho_phep is None else ((cu_con or now_iso()) if cho_phep else "")
        if not cho_phep_luc:
            raise ValueError("Người thật thì anh/chị cần xác nhận người đó đã đồng ý cho dùng hình và giọng")
    _kiem_trung_ten(conn, "video_nhan_vat", ten, ma)
    o: dict[str, Any] = {
        "ten": ten,
        "gioi": gioi,
        "mien": mien,
        "giong": giong,
        "toc": _chu(lay("toc"), 200, "Kiểu tóc"),
        "trang_phuc": _chu(lay("trang_phuc"), 200, "Trang phục"),
        "ghi_chu": _chu(lay("ghi_chu"), 300, "Ghi chú"),
        "loai": loai,
        "cho_phep_luc": cho_phep_luc,
    }
    o["anh"] = _nhan_anh_tam(root, du["anh"], f"{THU_MUC}/nhan-vat") if du.get("anh") else cu.get("anh", "")
    if not o["anh"]:
        raise ValueError("Anh/chị chọn ảnh chân dung giúp em")
    chua_ai = conn.execute("SELECT 1 FROM video_nhan_vat WHERE an = 0 AND mac_dinh = 1").fetchone() is None
    o["mac_dinh"] = int(bool(lay("mac_dinh", chua_ai)))  # nhân vật đầu tiên tự thành mặc định
    try:
        if o["mac_dinh"]:
            conn.execute("UPDATE video_nhan_vat SET mac_dinh = 0")
        ma = _ghi_the(conn, "video_nhan_vat", o, ma)
        conn.commit()
    except BaseException:
        conn.rollback()
        raise
    ghi_muc_luc(conn, root)
    return _dto_nhan_vat(root, _doc(conn, "video_nhan_vat", ma))


def luu_san_pham(conn: sqlite3.Connection, root: Path, du: Mapping[str, Any], ma: int | None = None) -> dict[str, Any]:
    """Tạo hoặc sửa một sản phẩm. `anh` là danh sách cuối cùng theo thứ tự: ảnh tạm vừa tải, hoặc ảnh đang có."""
    cu = _doc(conn, "video_san_pham", ma) if ma is not None else {}
    ten = _ten(du["ten"] if du.get("ten") is not None else cu.get("ten"))
    ghi_chu = _chu(du["ghi_chu"] if du.get("ghi_chu") is not None else cu.get("ghi_chu"), 300, "Ghi chú")
    dang_co: list[str] = json.loads(cu.get("anh_json") or "[]")
    _kiem_trung_ten(conn, "video_san_pham", ten, ma)
    if du.get("anh") is None:
        anh = dang_co
    else:
        chon = list(dict.fromkeys(str(a) for a in du["anh"]))
        if len(chon) > SO_ANH_TOI_DA:
            raise ValueError(f"Mỗi sản phẩm tối đa {SO_ANH_TOI_DA} ảnh")
        anh = [a if a in dang_co else _nhan_anh_tam(root, a, f"{THU_MUC}/san-pham") for a in chon]
    if not anh:
        raise ValueError("Anh/chị chọn ít nhất một ảnh sản phẩm giúp em")
    ma = _ghi_the(conn, "video_san_pham", {"ten": ten, "ghi_chu": ghi_chu, "anh_json": json.dumps(anh)}, ma)
    conn.commit()
    ghi_muc_luc(conn, root)
    return _dto_san_pham(root, _doc(conn, "video_san_pham", ma))


def an_the(conn: sqlite3.Connection, root: Path, loai: str, ma: int) -> None:
    """Bỏ một thẻ khỏi thư viện: chỉ ẩn, ảnh còn nguyên trên máy; phiếu đang làm dùng bản ảnh riêng nên không đổi."""
    bang = {"nhan-vat": "video_nhan_vat", "san-pham": "video_san_pham"}[loai]
    _doc(conn, bang, ma)
    conn.execute(f"UPDATE {bang} SET an = 1, cap_nhat = ? WHERE id = ?", (now_iso(), int(ma)))
    if loai == "nhan-vat":
        conn.execute("UPDATE video_nhan_vat SET mac_dinh = 0 WHERE id = ?", (int(ma),))
    conn.commit()
    ghi_muc_luc(conn, root)


# --- Lựa chọn của chủ theo phiếu ---------------------------------------------------------------------------


def _bam(p: Path) -> str:
    return hashlib.sha256(p.read_bytes()).hexdigest()


def kiem_chon(conn: sqlite3.Connection, root: Path, chon: Mapping[str, Any]) -> dict[str, Any]:
    """Đọc các thẻ chủ chọn, báo lỗi trước khi tạo phiếu. Không chọn ai hay món nào: đội đề xuất."""
    ds_nv = [int(x) for x in dict.fromkeys(chon.get("nhan_vat") or [])]
    ds_sp = [int(x) for x in dict.fromkeys(chon.get("san_pham") or [])]
    khong_nguoi, khong_sp = bool(chon.get("khong_nguoi")), bool(chon.get("khong_san_pham"))
    if (ds_nv and khong_nguoi) or (ds_sp and khong_sp):
        raise ValueError("Đã chọn nhân vật hoặc sản phẩm thì bỏ ô Không có")
    if len(ds_nv) > SO_NHAN_VAT_TOI_DA:
        raise ValueError(f"Mỗi video tối đa {SO_NHAN_VAT_TOI_DA} nhân vật")
    nv = [_doc(conn, "video_nhan_vat", i) for i in ds_nv]
    sp = [_doc(conn, "video_san_pham", i) for i in ds_sp]
    if any(r["an"] for r in (*nv, *sp)):
        raise ValueError("Có thẻ anh/chị chọn vừa bị bỏ khỏi thư viện, chọn lại giúp em")
    anh_sp = [a for r in sp for a in json.loads(r["anh_json"])]
    if len(anh_sp) > SO_ANH_TOI_DA:
        raise ValueError(
            f"Flow nhận tối đa {SO_ANH_TOI_DA} ảnh sản phẩm mỗi video, các món đã chọn có {len(anh_sp)} ảnh"
        )
    if not all((Path(root) / rel).is_file() for rel in [r["anh"] for r in nv] + anh_sp):
        raise ValueError("Có ảnh trong thư viện không còn trên máy, anh/chị tải lại ảnh đó giúp em")
    return {"nhan_vat": nv, "san_pham": sp, "khong_nguoi": khong_nguoi, "khong_san_pham": khong_sp}


def chup_cho_phieu(root: Path, ma_goc: str, da_kiem: Mapping[str, Any], *, ban: int = 1) -> dict[str, Any]:
    """Chép ảnh sang thư mục riêng của phiếu và trả lựa chọn để ghi vào cột `video_chon`."""
    from .phieu_tep import ma_phieu_hop_le

    if not ma_phieu_hop_le(ma_goc):
        raise ValueError(f"Mã phiếu không hợp lệ: {ma_goc!r}")
    thu_muc = f"{THU_MUC_PHIEU}/{ma_goc}/b{int(ban)}"
    dich_goc = Path(root) / thu_muc
    dich_goc.mkdir(parents=True, exist_ok=True)

    def chep(rel: str, nhan: str) -> dict[str, str]:
        nguon = Path(root) / rel
        dich = dich_goc / f"{nhan.lower()}{nguon.suffix.lower()}"
        shutil.copyfile(nguon, dich)
        if _duong_nho(nguon).is_file():
            shutil.copyfile(_duong_nho(nguon), _duong_nho(dich))
        return {"nhan": nhan, "anh": f"{thu_muc}/{dich.name}", "sha256": _bam(dich)}

    giu = ("ten", "gioi", "giong", "mien", "toc", "trang_phuc", "loai", "cho_phep_luc", "ghi_chu")
    nhan_vat = [
        {"id": int(r["id"]), **chep(r["anh"], f"NV{i}"), **{k: r[k] for k in giu}}
        for i, r in enumerate(da_kiem["nhan_vat"], 1)
    ]
    san_pham: list[dict[str, Any]] = []
    so = 0
    for r in da_kiem["san_pham"]:
        anh = []
        for rel in json.loads(r["anh_json"]):
            so += 1
            anh.append(chep(rel, f"SP{so}"))
        san_pham.append({"id": int(r["id"]), "ten": r["ten"], "ghi_chu": r["ghi_chu"], "anh": anh})
    ra = {
        "ma_goc": ma_goc,
        "ban": int(ban),
        "chon_luc": now_iso(),
        "nhan_vat": nhan_vat,
        "khong_nguoi": bool(da_kiem["khong_nguoi"]),
        "san_pham": san_pham,
        "khong_san_pham": bool(da_kiem["khong_san_pham"]),
    }
    (dich_goc / TEP_THANH_PHAN).write_text(
        json.dumps(ra, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n"
    )
    return ra


def doc_chon(v: Any) -> dict[str, Any] | None:
    """Cột `video_chon` thành dict; rỗng hoặc hỏng thì None."""
    try:
        d = json.loads(str(v or ""))
    except ValueError:
        return None
    return d if isinstance(d, dict) and d.get("ma_goc") else None


def ma_hoa(chon: Mapping[str, Any]) -> str:
    return json.dumps(dict(chon), ensure_ascii=False)


def ke_thua(conn: sqlite3.Connection, cac_ma: Iterable[str | None]) -> str:
    """Lựa chọn của phiếu đầu tiên có lựa chọn trong danh sách (phiếu chỉ định, phiếu cha, phiếu phải xong trước)."""
    for ma in cac_ma:
        r = conn.execute("SELECT video_chon FROM office_tasks WHERE task_code = ?", (ma,)).fetchone() if ma else None
        if r is not None and doc_chon(r[0]) is not None:
            return str(r[0])
    return ""


def dong_dau_vao(chon: Mapping[str, Any]) -> list[str]:
    """Các dòng "Đầu vào" của tệp phiếu: nhân sự AI đọc là biết dùng ai, món gì, ảnh nào."""
    chi_tiet = f"{THU_MUC_PHIEU}/{chon['ma_goc']}/b{chon['ban']}/{TEP_THANH_PHAN}"
    dong = [
        f"Video AI (Flow): nhân vật và sản phẩm do chủ chọn trên web, bản {chon['ban']}, chi tiết `{chi_tiet}`. Không hỏi "
        "lại, không tự đổi; chia việc thì ghi phieu_cha (hoặc video_tu_phieu) là phiếu này để phiếu mới tự nhận lựa chọn"
    ]
    for n in chon["nhan_vat"]:
        phan = [f"ảnh `{n['anh']}`", f"voice {n['giong']} (giọng {GIOI.get(n['gioi'], '')}), dialect {n['mien']}"]
        phan += [f"{ten}: {n[k]}" for k, ten in (("toc", "tóc"), ("trang_phuc", "trang phục")) if n[k]]
        if n["loai"] == "nguoi_that":
            phan.append(f"người thật, chủ xác nhận đã được phép dùng hình và giọng lúc {n['cho_phep_luc']}")
        else:
            phan.append("nhân vật do AI tạo, chủ cho phép dùng")
        if n["ghi_chu"]:
            phan.append(f"lưu ý: {n['ghi_chu']}")
        dong.append(f"{n['nhan']} {n['ten']}: " + "; ".join(phan))
    if chon["khong_nguoi"]:
        dong.append("Nhân vật: chủ chọn không có người trong hình")
    elif not chon["nhan_vat"]:
        dong.append(f"Nhân vật: chủ để đội đề xuất, xem `{TEP_MUC_LUC}`")
    for s in chon["san_pham"]:
        ghi = f"; lưu ý: {s['ghi_chu']}" if s["ghi_chu"] else ""
        dong.append(f"Sản phẩm {s['ten']}: " + ", ".join(f"{a['nhan']} `{a['anh']}`" for a in s["anh"]) + ghi)
    if chon["khong_san_pham"]:
        dong.append("Sản phẩm: chủ chọn không có sản phẩm trong hình")
    elif not chon["san_pham"]:
        dong.append(f"Sản phẩm: chủ để đội đề xuất, xem `{TEP_MUC_LUC}`")
    return dong


def dto_chon(root: Path | str | None, chon: Mapping[str, Any] | None) -> dict[str, Any] | None:
    """Phần web hiện trên phiếu: tên và ảnh nhỏ."""
    if chon is None:
        return None
    goc = Path(root or ".")
    return {
        "ma_goc": chon["ma_goc"],
        "ban": chon["ban"],
        "nhan_vat": [
            {"id": n["id"], "nhan": n["nhan"], "ten": n["ten"], "anh": url_anh(goc, n["anh"]), "mo_ta": _cau_giong(n)}
            for n in chon["nhan_vat"]
        ],
        "khong_nguoi": chon["khong_nguoi"],
        "san_pham": [
            {"id": s["id"], "ten": s["ten"], "anh": [url_anh(goc, a["anh"]) for a in s["anh"]]}
            for s in chon["san_pham"]
        ],
        "khong_san_pham": chon["khong_san_pham"],
    }


def cau_chon(chon: Mapping[str, Any]) -> str:
    nv = ", ".join(n["ten"] for n in chon["nhan_vat"]) or ("không có người" if chon["khong_nguoi"] else "đội đề xuất")
    sp = ", ".join(s["ten"] for s in chon["san_pham"]) or (
        "không có sản phẩm" if chon["khong_san_pham"] else "đội đề xuất"
    )
    return f"nhân vật: {nv}; sản phẩm: {sp}"


def _con_chau(conn: sqlite3.Connection, ma: str) -> list[str]:
    ra, hang = [ma], [ma]
    while hang:
        con = conn.execute("SELECT task_code FROM office_tasks WHERE parent_task_code = ?", (hang.pop(),)).fetchall()
        moi = [str(r[0]) for r in con if str(r[0]) not in ra]
        ra += moi
        hang += moi
    return ra


def _ban_ke_tiep(root: Path, ma_goc: str) -> int:
    thu_muc = Path(root) / THU_MUC_PHIEU / ma_goc
    so = [int(p.name[1:]) for p in thu_muc.glob("b*") if p.name[1:].isdigit()] if thu_muc.is_dir() else []
    return max(so, default=0) + 1


def doi_chon_cua_phieu(ops: "OfficeOperationsEngine", ma: str, chon: Mapping[str, Any]) -> dict[str, Any]:
    """Chủ đổi nhân vật, sản phẩm khi việc đang làm: mọi phiếu chưa đóng của cùng video nhận bản mới, người làm được báo."""
    from .phieu_giao import BuocKhongHopLe, _dong_bo_sau_commit, them_binh_luan
    from .phieu_kho import tac_gia

    conn, root = ops.conn, Path(ops.office_root)
    row = conn.execute("SELECT status, video_chon FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
    if row is None:
        raise KeyError(f"Không có phiếu {ma}")
    da_dong = ("done", "cancelled")
    if str(row[0]) in da_dong:
        raise BuocKhongHopLe("Phiếu đã đóng, anh/chị giao việc mới để làm video khác")
    cu = doc_chon(row[1])
    goc = str(cu["ma_goc"]) if cu else ma
    moi = chup_cho_phieu(root, goc, kiem_chon(conn, root, chon), ban=_ban_ke_tiep(root, goc))
    thuoc = None if cu else set(_con_chau(conn, ma))
    cac_ma = [
        str(r["task_code"])
        for r in _hang(conn, "SELECT task_code, status, video_chon FROM office_tasks ORDER BY id")
        if r["status"] not in da_dong
        and (str(r["task_code"]) in thuoc if thuoc is not None else (doc_chon(r["video_chon"]) or {}).get("ma_goc") == goc)
    ]
    with tac_gia(conn, "chu"):
        conn.executemany(
            "UPDATE office_tasks SET video_chon = ?, updated_at = ? WHERE task_code = ?",
            [(ma_hoa(moi), now_iso(), m) for m in cac_ma],
        )
        if cu is None:
            conn.execute(
                "UPDATE office_tasks SET duong_dung = COALESCE(NULLIF(duong_dung, ''), 'flow') WHERE task_code = ?", (ma,)
            )
    for m in cac_ma:
        _dong_bo_sau_commit(ops, m)
    loi = (
        f"Chủ đổi lựa chọn cho video ({cau_chon(moi)}). Đọc lại mục Đầu vào của phiếu, làm lại phần ảnh và giọng trong "
        "bảng cảnh, nạp lại vào Flow trước khi chạy."
    )
    for m in dict.fromkeys([ma, *(x for x in cac_ma if x == goc)]):
        them_binh_luan(ops, m, noi_dung=loi)
    return moi


# --- Chốt trước khi nạp và chạy Flow -------------------------------------------------------------------------

TEP_DA_NAP = ".memory/flow-da-nap.json"
CONG_CU_CHOT = ("flow_set_plan", "flow_run_plan", "flow_redo_scene")


def _la_khung_flow(p: Path) -> bool:
    """Khung đầu do chính Flow tạo trong dự án: skill tta-flow cho dùng lại để giữ mặt, giữ phòng ở lượt sau."""
    return "flow-frames" in p.parts and p.is_file()


def _bam_hoac_rong(p: Path) -> str:
    try:
        return _bam(p)
    except OSError:
        return ""


def loi_ke_hoach(chon: Mapping[str, Any], plan: Mapping[str, Any], root: Path) -> str:
    """Kế hoạch sắp nạp có đúng nhân vật, giọng, ảnh sản phẩm chủ đã chọn không. Đúng thì ''."""

    def duong(v: Any) -> Path:
        p = Path(str(v or ""))
        return p if p.is_absolute() else Path(root) / p

    loi: list[str] = []
    can_nv = chon["nhan_vat"]
    co_nv = [x for x in (plan.get("characters") or []) if isinstance(x, dict)]
    if can_nv and len(co_nv) != len(can_nv):
        loi.append(f"characters có {len(co_nv)} người, chủ chọn {len(can_nv)}: " + ", ".join(n["ten"] for n in can_nv))
    for can, co in zip(can_nv, co_nv):
        p = duong(co.get("image"))
        if _bam_hoac_rong(p) != can["sha256"] and not _la_khung_flow(p):
            loi.append(f"{can['nhan']} phải dùng ảnh {can['anh']} ({can['ten']})")
        if fold_vn(str(co.get("name") or "")) != fold_vn(can["ten"]):
            loi.append(f"{can['nhan']} phải ghi name \"{can['ten']}\"")
        if str(co.get("voice") or "").casefold() != can["giong"].casefold():
            loi.append(f"{can['nhan']} phải ghi voice \"{can['giong']}\"")
    can_sp = [a for s in chon["san_pham"] for a in s["anh"]]
    co_sp = [duong(x) for x in (plan.get("productImages") or [])]
    if [_bam_hoac_rong(p) for p in co_sp[: len(can_sp)]] != [a["sha256"] for a in can_sp]:
        loi.append("productImages phải bắt đầu bằng đúng thứ tự: " + ", ".join(f"{a['nhan']} {a['anh']}" for a in can_sp))
    if chon["khong_san_pham"] and not all(_la_khung_flow(p) for p in co_sp):
        loi.append("chủ chọn không có sản phẩm: bỏ ảnh khỏi productImages")
    return "; ".join(loi)


def _phieu_cua_phien(conn: sqlite3.Connection, sid: str) -> tuple[str, dict[str, Any]] | None:
    """Phiếu chưa đóng mà phiên chạm gần nhất (theo lượt chạy); không rõ thì phiếu video duy nhất Sản xuất đang giữ."""
    r = conn.execute(
        "SELECT t.task_code, t.video_chon FROM luot_chay l JOIN office_tasks t ON t.task_code = l.ma_phieu "
        "WHERE l.session_id = ? AND t.status NOT IN ('done', 'cancelled') ORDER BY l.id DESC LIMIT 1",
        (sid,),
    ).fetchone()
    if r is None:
        rows = conn.execute(
            "SELECT task_code, video_chon FROM office_tasks WHERE assignee_slug = 'san-xuat' AND video_chon != '' "
            "AND status NOT IN ('done', 'cancelled', 'backlog')"
        ).fetchall()
        if len(rows) != 1:
            return None
        r = rows[0]
    chon = doc_chon(r[1])
    return None if chon is None else (str(r[0]), chon)


def chot_flow(root: Path, db: Path, *, ten: str, sid: str, tham_so: Mapping[str, Any]) -> str:
    """Lời chặn cho ba công cụ trong `CONG_CU_CHOT`; được làm thì ''.

    Nạp: ảnh và giọng phải khớp lựa chọn của chủ. Chạy (tốn tín dụng): bản đã nạp phải là bản chủ chọn mới nhất.
    """
    if ten not in CONG_CU_CHOT or not Path(db).is_file():
        return ""
    conn = sqlite3.connect(f"{Path(db).resolve().as_uri()}?mode=ro", uri=True, timeout=5.0)
    try:
        tim = _phieu_cua_phien(conn, sid)
    finally:
        conn.close()
    if tim is None:
        return ""
    ma, chon = tim
    so = Path(root) / TEP_DA_NAP
    try:
        da_nap = json.loads(so.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        da_nap = {}
    if not isinstance(da_nap, dict):
        da_nap = {}
    if ten != "flow_set_plan":
        if da_nap.get(ma) == chon["ban"]:
            return ""
        return (
            f"Phiếu {ma}: chưa nạp bảng cảnh theo nhân vật, sản phẩm chủ chọn (bản {chon['ban']}). Gọi flow_set_plan với "
            f"đúng ảnh và giọng ở mục Đầu vào của tasks/{ma}.md rồi mới chạy; nạp không tốn tín dụng."
        )
    plan = tham_so.get("plan")
    loi = loi_ke_hoach(chon, plan if isinstance(plan, dict) else {}, Path(root))
    if loi:
        return (
            f"Phiếu {ma}: bảng cảnh chưa đúng nhân vật, sản phẩm chủ chọn. Sửa rồi nạp lại: {loi}. Muốn dùng nhân vật hay "
            "sản phẩm khác thì chủ đổi trên phiếu ở web; không tự thay."
        )
    da_nap[ma] = chon["ban"]
    so.parent.mkdir(parents=True, exist_ok=True)
    tam = so.with_name(f"{so.name}.{uuid.uuid4().hex}.tmp")
    tam.write_text(json.dumps(da_nap, ensure_ascii=False), encoding="utf-8")
    tam.replace(so)
    return ""
