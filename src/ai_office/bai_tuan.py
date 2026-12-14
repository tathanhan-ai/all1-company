"""Lô bài tuần của fanpage: đọc lo-bai.json, ép màu rủi ro, băm nội dung, kiểm tra tệp."""

from __future__ import annotations

import hashlib
import json
import re
import threading
import unicodedata
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from ai_office import rui_ro
from ai_office.chrome_ma_duyet import LOAI_THEO_DUOI

# Việt Nam không có giờ mùa hè nên độ lệch cố định là đúng (máy không có tzdata).
VN_TZ = timezone(timedelta(hours=7), "ICT")

# Chủ dự án bỏ trần 9,5 MB ngày 10/12/2026: đăng đúng tệp gốc, không nén. Tệp lớn hơn TEP_GAN_THANG được Python chia
# thành các phần KICH_THUOC_PHAN byte (dang_bai_phan), vai Đăng bài gắn từng phần rồi ghép lại trong trang.
TEP_GAN_THANG = 9_961_472  # 9,5 MB: trần một lần file_upload của Claude in Chrome (gắn thẳng một tệp)
TEP_TOI_DA = 300 * 1024 * 1024  # 300 MB mỗi tệp: trần thực dụng (ghép và băm trong trang trình duyệt)
KICH_THUOC_PHAN = 9_000_000  # byte mỗi phần chia, dưới TEP_GAN_THANG
DONG_AI = "Video có sử dụng AI"

_THU = ("Thứ Hai", "Thứ Ba", "Thứ Tư", "Thứ Năm", "Thứ Sáu", "Thứ Bảy", "Chủ nhật")


@dataclass
class BaiDang:
    ma_bai: str
    gio_dang: datetime
    loai: str
    mau: str
    vi_sao: str
    chu_thich: str
    tep: list[str] = field(default_factory=list)
    co_ai: bool = False
    co_nguoi_ai: bool = False
    ma_phieu: str = ""


def monday_of(d: date) -> date:
    return d - timedelta(days=d.weekday())


GIO_DOI_TUAN = 17  # Chủ nhật 17:00: giờ gửi lô tuần sau cho chủ, trang mới chuyển sang tuần sau


def tuan_mac_dinh(root: Path, luc: date | datetime) -> date:
    """Thứ Hai của tuần mặc định: tuần này; Chủ nhật từ 17:00 (giờ VN) thì sang tuần sau nếu lô bài tuần sau đã có.

    Truyền một ngày (không có giờ) thì coi là đầu ngày, nên Chủ nhật vẫn là tuần này.
    """
    if isinstance(luc, datetime):
        t = _gio_vn(luc)
        hom_nay, gio = t.date(), t.hour
    else:
        hom_nay, gio = luc, 0
    thu_hai = monday_of(hom_nay)
    if hom_nay.weekday() == 6 and gio >= GIO_DOI_TUAN:
        sau = thu_hai + timedelta(days=7)
        if (Path(root) / _tuan_dir(sau)).is_file():
            return sau
    return thu_hai


def cac_tuan_hien(root: Path, luc: datetime) -> list[date]:
    """Các tuần trang chủ shop đang hiện: tuần này, cộng tuần sau **bất cứ lúc nào lô tuần sau đã có**.

    Trước 10/12/2026 tuần sau chỉ hiện từ Chủ nhật 17:00 (giờ gửi lô); bài lẻ hay bài CEO lên lịch sớm cho tuần sau
    vì thế không bật lên chờ duyệt, chủ phải tự tìm tới phiếu. Tuần mặc định của trang (tiêu đề) vẫn theo
    `tuan_mac_dinh`.
    """
    nay = monday_of(_gio_vn(luc).date())
    sau = nay + timedelta(days=7)
    return [nay, sau] if (Path(root) / _tuan_dir(sau)).is_file() else [nay]


def _sha(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _sha_tep(full: Path) -> str | None:
    """sha256 của tệp, đọc từng khối 1 MB (tệp tới 300 MB không nạp cả vào bộ nhớ); không đọc được thì None."""
    h = hashlib.sha256()
    try:
        with full.open("rb") as f:
            for khoi in iter(lambda: f.read(1024 * 1024), b""):
                h.update(khoi)
    except OSError:
        return None
    return h.hexdigest()


def _nfc(s: str) -> str:
    return unicodedata.normalize("NFC", s or "")


def _gio_vn(t: datetime) -> datetime:
    if t.tzinfo is None:
        return t.replace(tzinfo=VN_TZ)
    return t.astimezone(VN_TZ)


def gio_bang_chu(t: datetime) -> str:
    """"Thứ Năm, 8 giờ tối"; giờ không tròn: "Thứ Hai, 11 giờ 30 trưa". Naive coi là giờ VN."""
    t = _gio_vn(t)
    h = t.hour
    if 5 <= h <= 10:
        buoi = "sáng"
    elif h in (11, 12):
        buoi = "trưa"
    elif 13 <= h <= 17:
        buoi = "chiều"
    elif 18 <= h <= 22:
        buoi = "tối"
    else:
        buoi = "đêm"
    h12 = h % 12 or 12
    gio = f"{h12} giờ" if t.minute == 0 else f"{h12} giờ {t.minute}"
    return f"{_THU[t.weekday()]}, {gio} {buoi}"


_TRUE = {"true", "1", "co", "có"}
_FALSE = {"false", "0", "khong", "không", ""}


def _norm_flag(v: object) -> str:
    return _nfc(str(v)).strip().lower()


def _co_ai(v: object) -> bool:
    """Chặt: chỉ True/1/"true"/"1"/"co"/"có" mới là True."""
    if v is True or (type(v) is int and v == 1):
        return True
    return isinstance(v, str) and _norm_flag(v) in _TRUE


def _co_nguoi_ai(v: object) -> bool:
    """Đóng khi nghi ngờ: mọi giá trị không phải rõ ràng "sai" đều là True."""
    if v is None or v is False or (type(v) is int and v == 0):
        return False
    if isinstance(v, str):
        return _norm_flag(v) not in _FALSE
    return True


def _tuan_dir(monday: date) -> str:
    return f"campaigns/tuan-{monday.isoformat()}/lo-bai.json"


def load_week(root: Path, monday: date) -> list[BaiDang]:
    """Đọc lô bài tuần; ép màu qua rui_ro.ep_mau; xếp đỏ trước rồi theo giờ đăng."""
    path = Path(root) / _tuan_dir(monday)
    if not path.is_file():
        return []
    data = json.loads(path.read_text(encoding="utf-8"))
    out: list[BaiDang] = []
    for raw in data.get("bai", []):
        chu_thich = _nfc(str(raw.get("chu_thich", "")))
        co_nguoi_ai = _co_nguoi_ai(raw.get("co_nguoi_ai"))
        out.append(
            BaiDang(
                ma_bai=str(raw["ma_bai"]),
                gio_dang=datetime.fromisoformat(str(raw["gio_dang"])),
                loai=str(raw.get("loai", "")),
                mau=rui_ro.ep_mau(chu_thich, str(raw.get("mau", "")), co_nguoi_ai),
                vi_sao=str(raw.get("vi_sao", "")),
                chu_thich=chu_thich,
                tep=[str(p) for p in raw.get("tep", [])],
                co_ai=_co_ai(raw.get("co_ai")),
                co_nguoi_ai=co_nguoi_ai,
                ma_phieu=str(raw.get("ma_phieu", "")),
            )
        )
    out.sort(key=lambda b: (b.mau != "do", _gio_vn(b.gio_dang)))
    return out


def _resolve_inside(root: Path, rel: str) -> Path | None:
    """Đường dẫn tuyệt đối trong thư mục công ty, hoặc None nếu nằm ngoài."""
    p = Path(rel)
    if p.is_absolute() or p.anchor:
        return None
    base = Path(root).resolve()
    full = (base / p).resolve()
    try:
        full.relative_to(base)
    except ValueError:
        return None
    return full


# Tệp ghi chú đợt dọn đêm (`don_dep`) để lại cạnh video đã xoá, trong đó có sha256 của video.
DUOI_GHI_CHU_DON = (".da-dang.md", ".da-xoa.md")
_SHA_TRONG_GHI_CHU = re.compile(r"\bsha256 ([0-9a-f]{64})\b")


def sha_da_don(full: Path) -> str | None:
    """sha256 của video đã bị đợt dọn đêm xoá, đọc từ ghi chú để lại; không có ghi chú thì None."""
    for duoi in DUOI_GHI_CHU_DON:
        try:
            khop = _SHA_TRONG_GHI_CHU.search(full.with_name(full.name + duoi).read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        if khop:
            return khop.group(1)
    return None


def _content_hash(root: Path, bai: BaiDang, sha_tep: Callable[[Path], str | None]) -> str:
    h = hashlib.sha256()
    h.update(_sha(_nfc(bai.chu_thich).encode("utf-8")).encode("ascii"))
    h.update(b"\ngio_dang:" + _gio_vn(bai.gio_dang).isoformat().encode("ascii"))
    for rel in bai.tep:
        full = _resolve_inside(root, rel)
        # Video đã dọn thì lấy mã trong ghi chú: bài đã đăng hay đã bỏ giữ nguyên lời chủ, không bật lại thành chờ duyệt.
        # Không đăng nhầm được: hẹn giờ vẫn đòi tệp có thật (`validate`, `bai_khop_duyet`).
        part = None if full is None else sha_tep(full) if full.is_file() else sha_da_don(full)
        if part is None:
            part = f"THIEU:{rel}"
        h.update(b"\n" + part.encode("utf-8"))
    return h.hexdigest()


def content_hash(root: Path, bai: BaiDang) -> str:
    """sha256 của (sha256 chú thích NFC + giờ đăng ISO theo giờ VN +07:00 + sha256 từng tệp theo thứ tự).

    Tệp thiếu -> "THIEU:<path>". Đổi giờ đăng sau khi chủ đồng ý cũng là bản mới (chủ đồng ý cả giờ lên bài).
    Giờ không kèm múi coi là giờ VN, nên cùng một thời điểm viết bằng múi khác vẫn ra cùng mã.

    Luôn đọc lại từng tệp (băm thật). Mọi chốt an toàn dùng hàm này: lời Đồng ý của chủ (`duyet_bai`), `bai_khop_duyet`,
    hook Chrome, lượt hẹn giờ (`vong_tuan._bai_hen_gio`), sổ duyệt, ghi `owner_approvals`. Đường chỉ để vẽ web dùng
    `content_hash_hien_thi`.
    """
    return _content_hash(root, bai, _sha_tep)


# --- Bộ nhớ đệm mã băm tệp, CHỈ cho đường hiển thị web ------------------------------------------------------
# Web hỏi /api/v5/chu/tuan-nay mỗi 15–60 giây; băm lại cả video 30+ MB mỗi lần là phí. Bộ nhớ này nhớ sha256 tệp theo
# (đường dẫn tuyệt đối, cỡ, mtime_ns) trong tiến trình máy chủ. Tệp bị đổi mà giữ nguyên cỡ và mtime_ns sẽ lừa được nó,
# nên KHÔNG BAO GIỜ dùng nó trong chốt an toàn (xem `content_hash`): ở đó luôn băm thật.

BO_NHO_BAM_TOI_DA = 256
_bo_nho_bam: OrderedDict[tuple[str, int, int], str] = OrderedDict()
_khoa_bo_nho_bam = threading.Lock()


def _khoa_tep(full: Path) -> tuple[str, int, int] | None:
    try:
        st = full.stat()
    except OSError:
        return None
    return (str(full), int(st.st_size), int(st.st_mtime_ns))


def _sha_tep_nho(full: Path) -> str | None:
    """sha256 của tệp qua bộ nhớ đệm (chỉ đường hiển thị). Tệp đổi trong lúc băm thì không nhớ."""
    khoa = _khoa_tep(full)
    if khoa is None:
        return _sha_tep(full)
    with _khoa_bo_nho_bam:
        co = _bo_nho_bam.get(khoa)
        if co is not None:
            _bo_nho_bam.move_to_end(khoa)
            return co
    sha = _sha_tep(full)
    if sha is not None and _khoa_tep(full) == khoa:
        with _khoa_bo_nho_bam:
            _bo_nho_bam[khoa] = sha
            _bo_nho_bam.move_to_end(khoa)
            while len(_bo_nho_bam) > BO_NHO_BAM_TOI_DA:
                _bo_nho_bam.popitem(last=False)
    return sha


def content_hash_hien_thi(root: Path, bai: BaiDang) -> str:
    """Như `content_hash` nhưng sha256 tệp lấy qua bộ nhớ đệm. CHỈ để vẽ web (Tuần này, đếm chờ duyệt, đèn); không
    dùng để quyết bài nào được duyệt, hẹn giờ hay gắn tệp."""
    return _content_hash(root, bai, _sha_tep_nho)


def quen_bam_hien_thi(root: Path, bai: BaiDang) -> None:
    """Bỏ mục bộ nhớ của các tệp của bài (lời Đồng ý lệch mã băm thật): lần vẽ sau băm lại."""
    duong = {str(full) for rel in bai.tep if (full := _resolve_inside(root, rel)) is not None}
    with _khoa_bo_nho_bam:
        for k in [k for k in _bo_nho_bam if k[0] in duong]:
            del _bo_nho_bam[k]


def xoa_bo_nho_bam() -> None:
    with _khoa_bo_nho_bam:
        _bo_nho_bam.clear()


def kiem_tinh(root: Path, bai: BaiDang, *, bao_tep_khong_doc_duoc: bool = True) -> list[str]:
    """Điều kiện tĩnh để Business Suite nhận bài: tệp ≤ 300 MB, bài có AI thì chú thích có dòng nhãn AI.

    Tệp lớn hơn 9,5 MB không gắn thẳng được: vai Đăng bài gắn từng phần rồi ghép trong trang, nên tệp đó phải có đuôi
    mà đoạn ghép biết loại (mp4, mov, jpg, jpeg, png, webp).

    Dùng chung cho `validate` (lô bài, gui-lo), `hen-gio` và `dang_bai_kiem`. Rỗng nghĩa là đạt.
    """
    errs: list[str] = []
    if bai.co_ai and DONG_AI not in bai.chu_thich:
        errs.append(f"Bài có dùng AI nhưng chú thích thiếu dòng \"{DONG_AI}\".")
    for rel in bai.tep:
        full = _resolve_inside(root, rel)
        if full is None:
            continue
        try:
            kich_thuoc = full.stat().st_size
        except OSError:
            if bao_tep_khong_doc_duoc:
                errs.append(f"Không đọc được tệp {rel}.")
            continue
        if kich_thuoc > TEP_TOI_DA:
            errs.append(f"Tệp {rel} quá lớn: mỗi tệp đăng tối đa 300 MB.")
        elif kich_thuoc > TEP_GAN_THANG and full.suffix.lower().lstrip(".") not in LOAI_THEO_DUOI:
            errs.append(
                f"Tệp {rel} lớn hơn 9,5 MB nên phải gắn bằng cách chia phần, mà cách này chỉ nhận tệp "
                f"{', '.join(LOAI_THEO_DUOI)}: xuất lại tệp với một trong các đuôi đó."
            )
    return errs


def validate(root: Path, bai: BaiDang) -> list[str]:
    """Danh sách lỗi tiếng Việt; rỗng nghĩa là hợp lệ."""
    errs: list[str] = []
    if bai.mau not in rui_ro.MAU_HOP_LE:
        errs.append(f"Màu rủi ro không hợp lệ: {bai.mau!r}")
    if not _nfc(bai.chu_thich).strip():
        errs.append("Chú thích đang trống")
    if bai.gio_dang.tzinfo is None or bai.gio_dang.utcoffset() is None:
        errs.append("Giờ đăng thiếu múi giờ")
    for rel in bai.tep:
        full = _resolve_inside(root, rel)
        if full is None:
            errs.append(f"Tệp nằm ngoài thư mục công ty: {rel}")
        elif not full.is_file():
            errs.append(f"Thiếu tệp {rel}")
    errs.extend(kiem_tinh(root, bai, bao_tep_khong_doc_duoc=False))
    return errs
