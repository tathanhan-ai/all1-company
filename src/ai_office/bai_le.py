"""Bài lẻ vào Tuần này: một bài Fanpage ngoài kế hoạch tuần, ví dụ bài của một gói đăng chủ đã duyệt qua phiếu.

Phiếu 261210-04b (all1, 10/12/2026) kẹt vì bài Reels ND-04 không nằm trong lô tuần, nên vòng hẹn giờ không bao giờ
thấy nó. `them_bai_le` nối bài vào `campaigns/tuan-<thứ Hai>/lo-bai.json` (khoá `"bai_le": true`) để chủ thấy trên
thẻ Tuần này. Thêm vào lô KHÔNG phải lời duyệt: chủ vẫn bấm Đồng ý, lời đồng ý gắn mã băm nội dung
(`bai_tuan.content_hash`). Bài đã có trong lô không bao giờ bị sửa (sửa là mất lời duyệt).

Tệp: chép đúng tệp gốc, không thu nhỏ (chủ dự án muốn đăng đúng tệp gốc), không có luật dung lượng riêng ở đây: luật
dung lượng chỉ nằm ở `bai_tuan.validate` / `kiem_tinh` (đường đăng tệp lớn do nhánh `dang-tep-lon` lo).
"""

from __future__ import annotations

import json
import re
import shutil
import sqlite3
import unicodedata
import uuid
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Iterable

from . import question_files, rui_ro, so_duyet
from .bai_tuan import DONG_AI, VN_TZ, BaiDang, _gio_vn, monday_of, validate
from .thay_tep import thay_tep

KHOA_BAI_LE = "bai_le"
LOAI_XEM_DUOC = frozenset({"hinh", "video"})  # âm thanh, PDF không đăng Fanpage
MAU_MAC_DINH = "vang"
CANH_BAO_NHAN_AI = "đã thêm dòng nhãn AI"
CAU_CHO_CHU = "Bài {ma} đã vào Tuần này, anh/chị nhắn “đăng bài {ma}” hoặc bấm Đồng ý trên thẻ Tuần này để em hẹn giờ."
SAI_DANG_GIO = (
    "Giờ đăng phải là ISO có múi giờ (ví dụ 2026-12-12T20:00:00+07:00) hoặc dạng 2026-12-12 20:00 (giờ Việt Nam)."
)

_GIO_VN_RE = re.compile(r"^(\d{4})-(\d{2})-(\d{2}) (\d{1,2}):(\d{2})$")


def _nfc(s: Any) -> str:
    return unicodedata.normalize("NFC", str(s or ""))


def doc_gio_dang(gio_dang: str | datetime) -> datetime:
    """Giờ đăng theo giờ VN. Nhận ISO có múi giờ, hoặc `YYYY-MM-DD HH:MM` hiểu là giờ VN. Sai thì ValueError."""
    if isinstance(gio_dang, datetime):
        if gio_dang.tzinfo is None or gio_dang.utcoffset() is None:
            raise ValueError(SAI_DANG_GIO)
        return gio_dang.astimezone(VN_TZ)
    text = _nfc(gio_dang).strip()
    m = _GIO_VN_RE.match(text)
    try:
        if m:
            y, mo, d, h, mi = (int(x) for x in m.groups())
            return datetime(y, mo, d, h, mi, tzinfo=VN_TZ)
        t = datetime.fromisoformat(text)
    except ValueError:
        raise ValueError(SAI_DANG_GIO) from None
    if t.tzinfo is None or t.utcoffset() is None:
        raise ValueError(SAI_DANG_GIO)
    return t.astimezone(VN_TZ)


def _co_phan_an(parts: Iterable[str]) -> bool:
    return any(p.startswith(".") for p in parts)


def tim_tep_nguon(root: Path, raw: Any) -> tuple[Path | None, str]:
    """(tệp nguồn đã resolve, "") hoặc (None, lỗi tiếng Việt).

    Nhận: đường dẫn trong thư mục công ty (tương đối hay tuyệt đối), hoặc đường dẫn tuyệt đối trong các thư mục media
    của người dùng (`question_files.THU_MUC_NGUON_NGOAI` dưới `question_files._home()`, cùng luật với tệp kèm câu hỏi).
    Không lấy từ thư mục hay tệp ẩn (tên mở đầu bằng dấu chấm). Chỉ hình và video.
    """
    text = _nfc(raw).strip().strip('"')
    if not text:
        return None, "Đường dẫn tệp đang trống."
    ten = Path(text).name
    loai = question_files.file_kind(text)
    if loai == "am_thanh":
        return None, f"Âm thanh không đăng Fanpage: {ten}."
    if loai not in LOAI_XEM_DUOC:
        return None, f"Chỉ nhận tệp hình hoặc video: {ten}."
    root_r = Path(root).resolve()
    p = Path(text)
    try:
        if p.is_absolute():
            full = p.resolve(strict=True)
        elif p.anchor:
            return None, f"Đường dẫn không hợp lệ: {text}."
        else:
            full = (root_r / p).resolve(strict=True)
    except (OSError, RuntimeError, ValueError):
        return None, f"Không thấy tệp {text}."
    if not full.is_file():
        return None, f"Không thấy tệp {text}."
    if root_r in full.parents:
        if _co_phan_an(full.relative_to(root_r).parts):
            return None, f"Không lấy tệp trong thư mục ẩn: {text}."
        return full, ""
    if not p.is_absolute():
        return None, f"Tệp nằm ngoài thư mục công ty: {text}."
    try:
        home = question_files._home().resolve()
    except (OSError, RuntimeError):
        home = None
    if home is not None:
        for name in question_files.THU_MUC_NGUON_NGOAI:
            base = (home / name).resolve()
            if base in full.parents:
                if _co_phan_an(full.relative_to(base).parts):
                    return None, f"Không lấy tệp trong thư mục ẩn: {text}."
                return full, ""
    return None, (
        "Tệp phải nằm trong thư mục công ty, hoặc trong một thư mục "
        f"{', '.join(question_files.THU_MUC_NGUON_NGOAI)} của máy: {text}."
    )


def _lo_bai_rel(monday: date) -> str:
    return f"campaigns/tuan-{monday.isoformat()}/lo-bai.json"


def ma_bai_le(root: Path, monday: date) -> set[str]:
    """Mã các bài lẻ (khoá `"bai_le": true`) trong lô tuần `monday`; lô vắng hay hỏng thì rỗng."""
    try:
        data = _doc_lo(root, monday)
    except ValueError:
        return set()
    return {str(raw.get("ma_bai", "")) for raw in data["bai"] if isinstance(raw, dict) and raw.get(KHOA_BAI_LE) is True}


def _doc_lo(root: Path, monday: date) -> dict[str, Any]:
    """Nội dung thô của lô tuần (`{"bai": []}` nếu chưa có). Hỏng thì ValueError: không bao giờ ghi đè tệp hỏng."""
    path = Path(root) / _lo_bai_rel(monday)
    if not path.exists():
        return {"bai": []}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise ValueError(
            f"Lô bài tuần {_lo_bai_rel(monday)} đọc không được ({exc.__class__.__name__}), nên không ghi đè. "
            "Người cài đặt sửa tệp rồi gọi lại."
        ) from None
    if not isinstance(data, dict) or not isinstance(data.get("bai", []), list):
        raise ValueError(f"Lô bài tuần {_lo_bai_rel(monday)} sai dạng {{\"bai\": [...]}}, nên không ghi đè.")
    data.setdefault("bai", [])
    return data


def _ma_ke_tiep(thu_muc_tuan: Path, monday: date, bai_raw: list[Any]) -> str:
    """`T<MMDD thứ Hai>-<NN>`: NN kế tiếp sau mọi mã trong lô và mọi thư mục bài đã có (không dùng lại thư mục sót)."""
    tien_to = f"T{monday.strftime('%m%d')}-"
    mau = re.compile(rf"^{re.escape(tien_to)}(\d{{2}})$", re.IGNORECASE)
    so = [0]
    for raw in bai_raw:
        m = mau.match(str(raw.get("ma_bai", "")).strip()) if isinstance(raw, dict) else None
        if m:
            so.append(int(m.group(1)))
    if thu_muc_tuan.is_dir():
        for d in thu_muc_tuan.iterdir():
            m = mau.match(d.name)
            if m:
                so.append(int(m.group(1)))
    n = max(so) + 1
    if n > 99:
        raise ValueError(f"Lô tuần {monday.isoformat()} đã dùng hết mã bài (tối đa 99).")
    return f"{tien_to}{n:02d}"


def _ten_rieng(ten: str, da_dung: set[str]) -> str:
    p = Path(ten)
    cand, i = ten, 1
    while cand.lower() in da_dung:
        i += 1
        cand = f"{p.stem}-{i}{p.suffix}"
    da_dung.add(cand.lower())
    return cand


def _chep(src: Path, dich: Path) -> None:
    tmp = dich.with_name(dich.name + ".dang-chep")
    try:
        shutil.copyfile(src, tmp)
        thay_tep(tmp, dich)
    finally:
        tmp.unlink(missing_ok=True)


def _ghi_lo(root: Path, monday: date, data: dict[str, Any]) -> None:
    path = Path(root) / _lo_bai_rel(monday)
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
    try:
        tmp.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8", newline="\n")
        thay_tep(tmp, path)
    finally:
        tmp.unlink(missing_ok=True)


def _thu_muc_moi_dau_tien(p: Path) -> Path | None:
    """Thư mục tổ tiên đầu tiên (kể cả `p`) chưa có: để dọn sạch khi ghi hỏng."""
    moc = None
    for d in (p, *p.parents):
        if d.exists():
            break
        moc = d
    return moc


def _ket_qua(ok: bool, *, ma_bai: str = "", tuan: str = "", tep: list[str] | None = None,
             canh_bao: list[str] | None = None, loi: list[str] | None = None, **them: Any) -> dict[str, Any]:
    return {"ok": ok, "ma_bai": ma_bai, "tuan": tuan, "tep": tep or [], "canh_bao": canh_bao or [], "loi": loi or [], **them}


def them_bai_le(
    root: Path,
    *,
    gio_dang: str | datetime,
    loai: str,
    chu_thich: str,
    tep_nguon: Iterable[Any],
    vi_sao: str,
    co_ai: bool,
    co_nguoi_ai: bool,
    ma_phieu: str,
    mau: str = MAU_MAC_DINH,
    now: datetime | None = None,
    conn: sqlite3.Connection | None = None,
) -> dict[str, Any]:
    """Nối một bài lẻ vào lô tuần của giờ đăng. Không phải lời duyệt; không sửa bài nào đã có trong lô.

    Trả `{"ok", "ma_bai", "tuan", "tep", "canh_bao", "loi"}`, thêm `cau_cho_chu` khi được (và `da_co` khi bài cùng
    phiếu, cùng giờ đăng đã có sẵn: trả bài cũ, không ghi gì). Có lỗi thì không ghi gì.
    """
    from .duyet_chat import loai_ma
    from .vong_tuan import CACH_GIO_DANG_PHUT, _khoa

    root = Path(root)
    now = _gio_vn(now) if now is not None else so_duyet.bay_gio()
    loai = _nfc(loai).strip()
    vi_sao = _nfc(vi_sao).strip()
    ma_phieu = _nfc(ma_phieu).strip()
    chu_thich = _nfc(chu_thich).strip()
    nguon = [t for t in (tep_nguon or [])]

    try:
        gio = doc_gio_dang(gio_dang)
    except ValueError as exc:
        return _ket_qua(False, loi=[str(exc)])
    monday = monday_of(gio.date())
    tuan = monday.isoformat()
    if not ma_phieu:
        return _ket_qua(False, tuan=tuan, loi=["Thiếu mã phiếu đã làm ra bài (ma_phieu), ví dụ 261210-04a."])
    if loai_ma(ma_phieu) != "phieu":
        return _ket_qua(False, tuan=tuan, loi=[f"Mã phiếu {ma_phieu!r} không đúng dạng mã phiếu (ví dụ 261210-04a)."])

    with _khoa(root):
        try:
            data = _doc_lo(root, monday)
        except ValueError as exc:
            return _ket_qua(False, tuan=tuan, loi=[str(exc)])

        cau = CAU_CHO_CHU
        for raw in data["bai"]:
            if not isinstance(raw, dict) or _nfc(raw.get("ma_phieu")).strip() != ma_phieu:
                continue
            try:
                gio_cu = _gio_vn(datetime.fromisoformat(str(raw.get("gio_dang"))))
            except (TypeError, ValueError):
                continue
            if gio_cu == gio:
                ma_cu = str(raw.get("ma_bai", ""))
                return _ket_qua(
                    True, ma_bai=ma_cu, tuan=tuan, tep=[str(t) for t in raw.get("tep") or []],
                    canh_bao=["Bài cùng phiếu, cùng giờ đăng đã có trong Tuần này: không thêm lần nữa, không sửa bài đó."],
                    da_co=True, cau_cho_chu=cau.format(ma=ma_cu),
                )

        loi: list[str] = []
        if gio < now + timedelta(minutes=CACH_GIO_DANG_PHUT):
            loi.append(
                f"Giờ đăng {gio.strftime('%H:%M %d/%m/%Y')} phải sau lúc này ít nhất {CACH_GIO_DANG_PHUT} phút "
                "để còn kịp chủ đồng ý và hẹn giờ."
            )
        if not loai:
            loi.append("Thiếu loại bài (loai), ví dụ video-lai hay anh-san-pham.")
        if not vi_sao:
            loi.append("Thiếu câu \"Vì sao có bài này\" (vi_sao).")
        if not chu_thich:
            loi.append("Chú thích đang trống.")
        tep: list[Path] = []
        for raw in nguon:
            full, ly_do = tim_tep_nguon(root, raw)
            if full is None:
                loi.append(ly_do)
            else:
                tep.append(full)
        if not nguon:
            loi.append("Bài cần ít nhất một tệp hình hoặc video.")
        if any(question_files.file_kind(p.name) == "video" for p in tep) and len(nguon) > 1:
            loi.append("Bài video chỉ được một tệp video, không kèm hình hay video khác.")
        loi.extend(f"Tệp {p.name} rỗng." for p in tep if p.stat().st_size <= 0)
        if loi:
            return _ket_qua(False, tuan=tuan, loi=loi)

        canh_bao: list[str] = []
        if co_ai and DONG_AI not in chu_thich:
            chu_thich = f"{chu_thich}\n\n{DONG_AI}"
            canh_bao.append(CANH_BAO_NHAN_AI)

        thu_muc_tuan = root / "campaigns" / f"tuan-{tuan}"
        try:
            ma_bai = _ma_ke_tiep(thu_muc_tuan, monday, data["bai"])
        except ValueError as exc:
            return _ket_qua(False, tuan=tuan, loi=[str(exc)])
        dich_dir = thu_muc_tuan / ma_bai
        moc = _thu_muc_moi_dau_tien(dich_dir)
        rels: list[str] = []
        try:
            dich_dir.mkdir(parents=True, exist_ok=False)
            da_dung: set[str] = set()
            for p in tep:
                ten = _ten_rieng(_nfc(p.name), da_dung)
                _chep(p, dich_dir / ten)
                rels.append(f"campaigns/tuan-{tuan}/{ma_bai}/{ten}")
            bai = BaiDang(
                ma_bai=ma_bai,
                gio_dang=gio,
                loai=loai,
                mau=rui_ro.ep_mau(chu_thich, mau, co_nguoi_ai),
                vi_sao=vi_sao,
                chu_thich=chu_thich,
                tep=rels,
                co_ai=bool(co_ai),
                co_nguoi_ai=bool(co_nguoi_ai),
                ma_phieu=ma_phieu,
            )
            loi = validate(root, bai)
            if not loi:
                data["bai"].append(
                    {
                        "ma_bai": bai.ma_bai,
                        "gio_dang": gio.isoformat(),
                        "loai": bai.loai,
                        "mau": bai.mau,
                        "vi_sao": bai.vi_sao,
                        "chu_thich": bai.chu_thich,
                        "tep": rels,
                        "co_ai": bai.co_ai,
                        "co_nguoi_ai": bai.co_nguoi_ai,
                        "ma_phieu": ma_phieu,
                        KHOA_BAI_LE: True,
                    }
                )
                _ghi_lo(root, monday, data)
        except OSError as exc:
            loi = [f"Không chép hay ghi được tệp ({exc.__class__.__name__}: {exc})."]
        if loi:
            if moc is not None:
                shutil.rmtree(moc, ignore_errors=True)
            return _ket_qua(False, tuan=tuan, loi=loi)

    if monday > monday_of(now.date()) + timedelta(days=7):
        canh_bao.append(
            f"Bài thuộc tuần từ thứ Hai {monday.strftime('%d/%m')}: thẻ Tuần này hiện bài này từ thứ Hai "
            f"{(monday - timedelta(days=7)).strftime('%d/%m')}, chủ bấm Đồng ý từ lúc ấy."
        )
    if conn is not None:
        from .go_lich import buoc_tiep_ket_gio

        try:
            ket = buoc_tiep_ket_gio(conn, root, bai, now)
        except (sqlite3.Error, OSError):  # chỉ là lời nhắc: bài đã vào lô rồi
            ket = None
        if ket is not None:
            canh_bao.append(" ".join(ket))
    return _ket_qua(True, ma_bai=ma_bai, tuan=tuan, tep=rels, canh_bao=canh_bao, cau_cho_chu=CAU_CHO_CHU.format(ma=ma_bai))


__all__ = ["them_bai_le", "tim_tep_nguon", "doc_gio_dang", "ma_bai_le", "KHOA_BAI_LE"]
