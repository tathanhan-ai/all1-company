"""Dọn ổ đĩa định kì cho VPS ít chỗ (chủ duyệt 11/12/2026, bước vòng tuần `don-dep`, 03:30 mỗi đêm).

Chỉ xoá hẳn (không qua Thùng rác, vì Thùng rác không trả lại chỗ) trong đúng các chỗ sau, và ghi sổ từng thứ đã xoá vào
`nhat-ky/don-dep/<ngày>.md`:

1. Video (`.mp4 .mov .webm .mkv .m4v .avi`) trong `thanh-pham/`, `campaigns/` và các thư mục dự án video ngoài công ty
   (mặc định `~/Desktop/All1 VideoFlow`; đổi trong `cau-hinh/don-dep.json`, khoá `thu_muc_video_ngoai`). Luật theo số phận
   của bài, chủ chốt 14/12/2026 (trước đó xét theo tuổi tệp nên video đã đăng và bản nháp nằm lại nhiều ngày):
   - bài đã lên Fanpage và có link: xoá mọi bản ngay đêm đó, để lại `<tên>.da-dang.md` ghi link. Chưa chép được link thì
     giữ, tới `CHO_LINK_NGAY` ngày mới xoá;
   - bài chủ đã bỏ (và không còn hẹn trên Facebook): xoá mọi bản ngay đêm đó;
   - bài đã hẹn giờ: chỉ giữ đúng tệp lô bài trỏ tới; bản sao, cảnh gốc, bản nháp xoá ngay đêm đó. Có bản mới hơn lúc hẹn
     là đang sửa lại: giữ;
   - bài chưa hẹn (chờ duyệt, chờ hẹn, đang sửa): giữ hết, kể cả bản sao và bản nháp cùng tên gốc;
   - video đã duyệt mà chưa xếp vào bài nào (kết quả nộp của phiếu đã xong nêu tên, xem `video_da_duyet`): giữ một bản tới khi
     bài lên hay chủ bấm Bỏ trên trang Video;
   - video khác không thuộc bài nào: giữ khi phiếu (hay phiếu cùng mã gốc) còn mở; phiếu đóng thì xoá, chừa video mới trong
     24 giờ. Không rõ của phiếu nào thì giữ `GIU_VIDEO_NGAY` ngày. Video đính kèm câu hỏi chủ chưa trả lời: giữ.
   Bản nháp nhận ra bài của nó qua tên gốc (`_goc_ten`: `reel-1612-ghep-thu-2` và `reel-1612` cùng gốc).
   Dự án video ngoài công ty: có video của bài đã hẹn, đã lên hay đã bỏ thì dọn cả dự án; dự án khác đang làm (video mới trong
   24 giờ), có tên trong phiếu đang mở, hay có bài chưa hẹn thì giữ nguyên; còn lại xoá cảnh thô, bản nháp, âm thanh tạm, bản
   cuối chưa có bản sao trong công ty thì giữ `GIU_VIDEO_NGAY` ngày.
   Khoá `giu_toi_khi_len` của `cau-hinh/don-dep.json` (`{"luu-tru/<thư mục>": ["<mã bài>", …]}`): thư mục cất riêng, xoá khi mọi
   bài ghi ở đó đã lên hoặc đã bỏ.
2. Bản chép hội thoại cũ `.claude/state/transcript_archives/`: mỗi phiên chỉ giữ bản mới nhất (bản sau chứa cả bản trước).
3. Bản lưu trước nâng cấp `luu-tru/truoc-nang-cap-*`: giữ `GIU_BAN_NANG_CAP` bản mới nhất.
4. Nhật ký chạy đã xoay vòng `nhat-ky/runtime/*.bak` cũ hơn `GIU_NHAT_KY_NGAY` ngày.
5. Thư mục tạm Windows của người dùng (`%TEMP%`): mục nào không có tệp nào sửa trong `GIU_TEMP_NGAY` ngày thì xoá (tệp tạm của
   bài kiểm, trình dựng, phiên Claude cũ...). Thư mục chứa nhiều phiên (`claude`, `claude/s`) thì xét từng phiên bên trong.
   Tệp đang mở thì bỏ qua, lượt sau thử lại.

Ổ còn trống dưới `O_TRONG_TOI_THIEU_GB` GB thì kết quả có `o_day: true` để người gác báo người cài đặt.
"""

from __future__ import annotations

import json
import os
import re
import shutil
import sqlite3
import tempfile
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any, Callable

from . import so_duyet
from .bai_tuan import BaiDang, _gio_vn, _resolve_inside, _sha_tep, content_hash, load_week, sha_da_don
from .text_vn import nfc
from .video_da_duyet import da_bo, video_da_duyet
from .video_gallery import don_anh_bia

GIU_VIDEO_NGAY = 3
GIU_DU_AN_DANG_LAM_NGAY = 1  # dự án video ngoài công ty có video mới trong 24 giờ: đang làm, chưa dọn
CHO_LINK_NGAY = 14
GIU_BAN_NANG_CAP = 3
GIU_NHAT_KY_NGAY = 14
GIU_TEMP_NGAY = 7
TEMP_CHUA = ("claude", "claude/s")  # thư mục trong %TEMP% chứa nhiều phiên: xét từng mục con, không xét cả khối
O_TRONG_TOI_THIEU_GB = 10
DUOI_AM_THANH_TAM = frozenset({".wav", ".peaks", ".m4a", ".mp3", ".aac"})  # chỉ trong cache/ của dự án video
_MA_GOC = re.compile(r"^\d{6}-\d{2}")
DUOI_VIDEO = frozenset({".mp4", ".mov", ".webm", ".mkv", ".m4v", ".avi"})
THU_MUC_VIDEO_NGOAI_MAC_DINH = ("Desktop/All1 VideoFlow",)
TEP_CAU_HINH = "cau-hinh/don-dep.json"
DUOI_GHI_CHU = ".da-dang.md"
DUOI_GHI_CHU_BO = ".da-xoa.md"
PHIEU_XONG = ("done", "cancelled")
DANG_HEN = so_duyet.TRANG_THAI_DANG_HEN


@dataclass
class _BaiVideo:
    """Một bài có video và số phận của nó. `loai`: `song` (chưa hẹn), `da_hen`, `da_len`, `bo`, `cu` (quá giờ mà không hẹn)."""

    ma_bai: str
    loai: str
    tep: dict[Path, str]  # tệp lô bài trỏ tới -> sha256
    moc: datetime | None = None  # lúc hẹn, lúc lên hay lúc bỏ: bản nháp mới hơn mốc này là đang làm lại
    gio_dang: str = ""
    link: str = ""
    goc: set[str] = field(default_factory=set)  # tên gốc của video, để nhận ra cảnh gốc và bản nháp của bài


@dataclass
class KetQua:
    thu: bool
    xoa: list[dict[str, Any]] = field(default_factory=list)
    giu: list[dict[str, Any]] = field(default_factory=list)
    loi: list[str] = field(default_factory=list)
    o_trong_gb: float | None = None

    def them_xoa(self, duong: Path, co: int, ly_do: str) -> None:
        self.xoa.append({"duong": str(duong), "mb": round(co / 1048576, 1), "ly_do": ly_do})

    def to_dict(self) -> dict[str, Any]:
        return {
            "thu": self.thu,
            "so_xoa": len(self.xoa),
            "giai_phong_mb": round(sum(x["mb"] for x in self.xoa), 1),
            "o_trong_gb": self.o_trong_gb,
            "o_day": self.o_trong_gb is not None and self.o_trong_gb < O_TRONG_TOI_THIEU_GB,
            "xoa": self.xoa,
            "giu": self.giu,
            "loi": self.loi,
        }


def _co(p: Path) -> int:
    try:
        if p.is_dir():
            return sum(f.stat().st_size for f in p.rglob("*") if f.is_file() and not f.is_symlink())
        return p.stat().st_size
    except OSError:
        return 0


def _tuoi(p: Path, now: datetime) -> timedelta:
    try:
        return now - datetime.fromtimestamp(p.stat().st_mtime, tz=now.tzinfo)
    except OSError:
        return timedelta(0)


def _trong(con: Path, cha: Path) -> bool:
    try:
        con.resolve().relative_to(cha.resolve())
        return True
    except (OSError, ValueError):
        return False


def _xoa(p: Path, cha: Path, kq: KetQua, ly_do: str, *, bo_qua_loi: bool = False) -> bool:
    """Xoá hẳn `p` (tệp hoặc thư mục) nằm trong `cha`; không bao giờ đi theo liên kết.

    `bo_qua_loi`: tệp đang mở hay không xoá được thì để lại, xoá được bao nhiêu tính bấy nhiêu (dùng cho %TEMP%).
    """
    if p.is_symlink() or not _trong(p, cha):
        kq.loi.append(f"bỏ qua (ngoài chỗ được dọn hoặc là liên kết): {p}")
        return False
    co = _co(p)
    if not kq.thu:
        try:
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=bo_qua_loi)
            else:
                p.unlink()
        except OSError as exc:
            if not bo_qua_loi:
                kq.loi.append(f"không xoá được {p}: {exc.__class__.__name__}")
            return False
        if bo_qua_loi and p.exists():
            co = max(0, co - _co(p))  # còn tệp đang mở: chỉ tính phần đã xoá
            if co == 0:
                return False
    kq.them_xoa(p, co, ly_do)
    return True


# ---------- cấu hình ----------


def doc_cau_hinh(root: Path) -> dict[str, Any]:
    try:
        data = json.loads((Path(root) / TEP_CAU_HINH).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def thu_muc_video_ngoai(root: Path, home: Path | None = None) -> list[Path]:
    """Thư mục dự án video ngoài công ty (đường tương đối tính từ thư mục người dùng); chỉ những thư mục có thật."""
    home = Path(home) if home is not None else Path.home()
    ds = doc_cau_hinh(root).get("thu_muc_video_ngoai", list(THU_MUC_VIDEO_NGOAI_MAC_DINH))
    out: list[Path] = []
    for raw in ds if isinstance(ds, list) else []:
        p = Path(str(raw)).expanduser()
        p = p if p.is_absolute() else home / p
        if p.is_dir() and not _trong(p, root):
            out.append(p)
    return out


# ---------- bài đã đăng / đang chờ ----------


def _cac_tuan(root: Path) -> list[date]:
    out: list[date] = []
    camp = Path(root) / "campaigns"
    if not camp.is_dir():
        return out
    for d in camp.glob("tuan-*"):
        try:
            out.append(date.fromisoformat(d.name[len("tuan-"):]))
        except ValueError:
            continue
    return sorted(out)


def _bai_moi_tuan(root: Path) -> list[BaiDang]:
    out: list[BaiDang] = []
    for monday in _cac_tuan(root):
        try:
            out.extend(load_week(root, monday))
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return out


def _luc(v: Any) -> datetime | None:
    try:
        return _gio_vn(datetime.fromisoformat(str(v)))
    except (TypeError, ValueError):
        return None


def _bai_video(root: Path, conn: sqlite3.Connection, now: datetime) -> list[_BaiVideo]:
    """Mọi bài có video trong các lô tuần, kèm số phận. Lời chủ xét theo đúng bản nội dung (`content_hash`, băm thật): bài bị bỏ
    rồi sửa lại là bài mới."""
    root = Path(root).resolve()
    so_duyet.ensure_so_duyet_schema(conn)
    hien = {b.ma_bai for b in so_duyet.bai_dang_hien(root, now)}
    ra: list[_BaiVideo] = []
    for b in _bai_moi_tuan(root):
        tep: dict[Path, str] = {}
        for rel in b.tep:
            full = _resolve_inside(root, rel)
            if full is None or full.suffix.lower() not in DUOI_VIDEO:
                continue
            # Tệp đã dọn: nhớ mã cũ để bản sao còn sót vẫn nhận ra bài của nó.
            if sha := _sha_tep(full) if full.is_file() else sha_da_don(full):
                tep[full] = sha
        ten = [Path(rel) for rel in b.tep if Path(rel).suffix.lower() in DUOI_VIDEO]
        if not ten:
            continue
        ma_bam = content_hash(root, b)
        dang = conn.execute(
            "SELECT trang_thai, luc FROM fanpage_post_log WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (b.ma_bai,)
        ).fetchone()
        tt = str(dang[0]) if dang is not None else ""
        moc, link, gio = _luc(dang[1]) if dang is not None else None, "", str(b.gio_dang)
        if tt == "da_len":
            loai = "da_len"
            len_ = so_duyet.lan_len_gan_nhat(conn, b.ma_bai)
            gio, link = ((len_[0] or gio), len_[1] or "") if len_ else (gio, "")
        elif tt == "da_hen":
            loai = "da_hen"
        elif tt in DANG_HEN:
            loai = "song"  # đang hẹn dở, hay chờ chủ tự đăng: còn cần tệp và bản nháp
        elif so_duyet.trang_thai_bai(conn, b.ma_bai, ma_bam) == "bo":
            loai = "bo"
            bo = conn.execute(
                "SELECT luc FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? ORDER BY id DESC LIMIT 1", (b.ma_bai, ma_bam)
            ).fetchone()
            moc = max([m for m in (moc, _luc(bo[0]) if bo else None) if m is not None], default=None)
        else:
            loai = "song" if _gio_vn(b.gio_dang) > now or b.ma_bai in hien else "cu"
        ra.append(_BaiVideo(b.ma_bai, loai, tep, moc, gio, link, {g for p in ten if (g := _goc_ten(p.name))}))
    return ra


_MA_GUI = re.compile(r"^[0-9a-f]{8}-")  # tệp trong `thanh-pham/tep-gui-chu/` có mã 8 ký tự đứng trước tên gốc
_DUOI_BAN = re.compile(r"[-_ ](?:v\d+|c\d+(?:-c?\d+)*|\d+-?canh(?:-\d+-luot)?|ghep(?:-thu)?(?:-\d+)?|thu(?:-\d+)?|nhap|final|ban-dang|sua(?:-\w+)?)$")


def _goc_ten(ten: str) -> str:
    """Tên gốc chung của các bản cùng một video: `58b8a6d3-reel-1812-ghep-thu.mp4` -> `reel-1812`. Rỗng khi tên không đủ riêng
    (`final.mp4`, `video.mp4`) để nhận ra bài."""
    goc = _MA_GUI.sub("", nfc(Path(ten).stem).lower())
    while (ngan := _DUOI_BAN.sub("", goc)) != goc:
        goc = ngan
    return goc if len(goc) >= 4 and re.search(r"[a-z]", goc) and re.search(r"\d", goc) else ""


def _phieu_chua_xong(conn: sqlite3.Connection) -> set[str]:
    try:
        rows = conn.execute(
            f"SELECT task_code FROM office_tasks WHERE status NOT IN ({','.join('?' * len(PHIEU_XONG))})", PHIEU_XONG
        ).fetchall()
    except sqlite3.OperationalError:
        return set()
    return {str(r[0]).lower() for r in rows}


def _ghi_chu_da_dang(tep: Path, sha: str, co: int, bai: _BaiVideo, now: datetime) -> None:
    link = bai.link or "(chưa chép được link bài)"
    noi_dung = (
        f"# {tep.name} đã đăng lên Fanpage\n\n"
        f"- Bài: {bai.ma_bai}\n"
        f"- Giờ lên: {bai.gio_dang}\n"
        f"- Link bài đã đăng: {link}\n"
        f"- Tệp video đã xoá khỏi VPS ngày {now.date().isoformat()} để giữ chỗ trống ổ đĩa"
        f" ({round(co / 1048576, 1)} MB, sha256 {sha}). Muốn xem lại thì mở link trên.\n"
    )
    (tep.parent / f"{tep.name}{DUOI_GHI_CHU}").write_text(noi_dung, encoding="utf-8", newline="\n")


def _ghi_chu_da_bo(tep: Path, sha: str, co: int, bai: _BaiVideo, now: datetime) -> None:
    (tep.parent / f"{tep.name}{DUOI_GHI_CHU_BO}").write_text(
        f"# {tep.name} của bài chủ đã bỏ\n\n- Bài: {bai.ma_bai}\n"
        f"- Tệp video đã xoá khỏi VPS ngày {now.date().isoformat()} ({round(co / 1048576, 1)} MB, sha256 {sha}).\n",
        encoding="utf-8", newline="\n",
    )


def _chu_phieu_dang_mo(root: Path, chua_xong: set[str]) -> str:
    """Toàn bộ chữ của phiếu đang mở và phiếu cùng mã gốc, kèm tệp chữ trong thanh-pham/ của chúng (chữ thường, NFC)."""
    goc = {m.group(0) for ma in chua_xong if (m := _MA_GOC.match(ma))}
    chu: list[str] = []
    for g in goc:
        tep = list((Path(root) / "tasks").glob(f"{g}*.md"))
        for d in (Path(root) / "thanh-pham").glob(f"{g}*"):
            if d.is_dir() and not d.is_symlink():
                tep += [f for f in d.rglob("*") if f.suffix.lower() in (".md", ".json", ".txt")]
        for f in tep:
            try:
                chu.append(f.read_text(encoding="utf-8", errors="ignore"))
            except OSError:
                continue
    return nfc("\n".join(chu)).lower()


# ---------- từng phần dọn ----------

_SO_PHAN_XONG = {"bo": "bài chủ đã bỏ", "da_len": "bài đã đăng", "da_hen": "bài đã hẹn trên Facebook"}


def _dinh_kem_dang_hoi(conn: sqlite3.Connection, root: Path) -> set[Path]:
    """Tệp kèm câu hỏi chủ chưa trả lời: chủ còn phải xem."""
    ra: set[Path] = set()
    try:
        rows = conn.execute(
            "SELECT attachments_json FROM office_questions WHERE status IN ('pending', 'cho_web') AND attachments_json IS NOT NULL"
        ).fetchall()
    except sqlite3.OperationalError:
        return ra
    for (chu,) in rows:
        try:
            ra |= {(Path(root) / str(t["duong_dan"])).resolve() for t in json.loads(chu).get("tep", [])}
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return ra


def _ma_phieu(conn: sqlite3.Connection) -> set[str]:
    try:
        return {str(r[0]).lower() for r in conn.execute("SELECT task_code FROM office_tasks").fetchall()}
    except sqlite3.OperationalError:
        return set()


def _du_an_xong(video: dict[Path, str], bai: list[_BaiVideo], now: datetime) -> str:
    """Lý do dọn cả dự án: mọi bài có video trong dự án đã hẹn, đã lên hay đã bỏ. Rỗng: còn dở, xét theo luật thường."""
    co = [b for b in bai if set(b.tep.values()) & set(video.values())]
    if not co or any(b.loai not in _SO_PHAN_XONG for b in co):
        return ""
    moc = max((b.moc for b in co if b.moc is not None), default=None)
    if moc is None or any(datetime.fromtimestamp(f.stat().st_mtime, tz=now.tzinfo) > moc for f in video):
        return ""  # có video mới hơn lúc hẹn: đang sửa lại
    goc = {g for b in co for g in b.goc}
    if any(b.loai == "song" and b.goc & goc for b in bai):
        return ""  # bài thay thế cùng tên gốc chưa hẹn
    return _SO_PHAN_XONG[max(co, key=lambda b: list(_SO_PHAN_XONG).index(b.loai)).loai]


def _don_am_thanh_tam(du_an: Path, cha: Path, tep: list[Path], kq: KetQua, ly_do: str) -> None:
    for f in tep:
        if f.suffix.lower() in DUOI_AM_THANH_TAM and "cache" in f.relative_to(du_an).parts[:-1]:
            _xoa(f, cha, kq, ly_do)


def _don_du_an_nghi(
    du_an: Path, cha: Path, tep: list[Path], sha_cong_ty: Callable[[Path], bool], kq: KetQua, giu: set[Path] = frozenset()
) -> set[Path]:
    """Dọn một dự án video đã nghỉ; trả các tệp đã xử lý (đã xoá, hay sẽ xoá khi chạy thử)."""
    video = [f for f in tep if f.suffix.lower() in DUOI_VIDEO and not f.is_symlink()]
    xuat = [f for f in video if f.parent.name.lower() == "xuat"] or video
    cuoi = max(xuat, key=lambda f: f.stat().st_mtime) if xuat else None
    xong: set[Path] = set()
    for f in video:
        if f in giu and not sha_cong_ty(f):
            continue  # video đã duyệt chưa có bản trong công ty: xét ở `_don_video`
        if f == cuoi and not sha_cong_ty(f):
            kq.giu.append({"duong": str(f), "ly_do": f"bản cuối chưa có bản sao trong thư mục công ty, giữ {GIU_VIDEO_NGAY} ngày"})
            continue
        ly = "bản cuối đã có bản y hệt trong thư mục công ty" if f == cuoi else "cảnh thô, bản nháp của dự án đã nghỉ"
        if _xoa(f, cha, kq, ly):
            xong.add(f)
    _don_am_thanh_tam(du_an, cha, tep, kq, "âm thanh tạm của dự án đã nghỉ")
    return xong


def _don_video(root: Path, conn: sqlite3.Connection, now: datetime, kq: KetQua, home: Path | None) -> None:
    root = Path(root).resolve()
    bai = _bai_video(root, conn, now)
    theo_sha: dict[str, list[_BaiVideo]] = {}
    for b in bai:
        for sha in b.tep.values():
            theo_sha.setdefault(sha, []).append(b)
    chua_xong = _phieu_chua_xong(conn)
    goc_mo = {m.group(0) for ma in chua_xong if (m := _MA_GOC.match(ma))}
    co_phieu = _ma_phieu(conn)
    dang_hoi = _dinh_kem_dang_hoi(conn, root)

    ung: list[tuple[Path, Path, str]] = []  # (tệp, chỗ được dọn, sha256)
    trong_cty: set[str] = set()
    for ten in ("thanh-pham", "campaigns"):
        goc = root / ten
        for f in sorted(goc.rglob("*")) if goc.is_dir() else ():
            if f.suffix.lower() in DUOI_VIDEO and f.is_file() and not f.is_symlink() and (sha := _sha_tep(f)):
                ung.append((f, goc, sha))
                trong_cty.add(sha)

    chu_phieu = _chu_phieu_dang_mo(root, chua_xong)
    cac_ngoai = thu_muc_video_ngoai(root, home)
    video_ngoai = [
        f for d in cac_ngoai for f in d.rglob("*") if f.suffix.lower() in DUOI_VIDEO and f.is_file() and not f.is_symlink()
    ]
    duyet = video_da_duyet(root, conn, [*(u[0] for u in ung), *video_ngoai])
    for ngoai in cac_ngoai:
        for du_an in [ngoai, *sorted(d for d in ngoai.iterdir() if d.is_dir() and not d.is_symlink())]:
            tep = [f for f in (du_an.glob("*") if du_an == ngoai else du_an.rglob("*")) if f.is_file()]
            video = {f: sha for f in tep if f.suffix.lower() in DUOI_VIDEO and not f.is_symlink() and (sha := _sha_tep(f))}
            if du_an != ngoai and (xong := _du_an_xong(video, bai, now)):
                for f, sha in video.items():
                    if sha in theo_sha:
                        ung.append((f, ngoai, sha))  # bản cuối: theo luật chung bên dưới (bản sao, để lại link…)
                    else:
                        _xoa(f, ngoai, kq, f"cảnh gốc, bản nháp của {xong}")
                _don_am_thanh_tam(du_an, ngoai, tep, kq, f"âm thanh tạm của {xong}")
                continue
            # Chỉ xét video: app tự ghi lại ảnh bìa (cache/poster.jpg) và workspace.json cả khi không ai làm dự án.
            if du_an != ngoai and any(_tuoi(f, now) < timedelta(days=GIU_DU_AN_DANG_LAM_NGAY) for f in video):
                kq.giu.append({"duong": str(du_an), "ly_do": "dự án video đang làm (có video mới trong 24 giờ qua)"})
                continue
            if du_an != ngoai:
                if nfc(du_an.name).lower() in chu_phieu:
                    kq.giu.append({"duong": str(du_an), "ly_do": "dự án video thuộc phiếu đang mở"})
                    continue
                if any(b.loai == "song" for sha in video.values() for b in theo_sha.get(sha, ())):
                    kq.giu.append({"duong": str(du_an), "ly_do": "dự án video có bài chưa lên Fanpage"})
                    continue
                da_xu_ly = _don_du_an_nghi(du_an, ngoai, tep, lambda f: video.get(f) in trong_cty, kq, set(duyet))
                video = {f: sha for f, sha in video.items() if f not in da_xu_ly}
            ung.extend((f, ngoai, sha) for f, sha in video.items())

    bo = da_bo(conn)
    giu_duyet: dict[str, Path] = {}  # sha256 -> bản được giữ của video đã duyệt chưa đăng; ưu tiên bản trong công ty
    for f, _cha, sha in sorted(ung, key=lambda u: (not _trong(u[0], root), len(u[0].parts), str(u[0]))):
        if f in duyet and sha not in theo_sha and sha not in bo and not _ban_cu_cua_bai(f, bai, now):
            giu_duyet.setdefault(sha, f)
    for f, cha, sha in ung:
        cua = theo_sha.get(sha, [])
        if cua:
            _don_ban_cua_bai(f, cha, sha, cua, kq, now)
        elif sha in bo:
            _xoa(f, cha, kq, "chủ đã bỏ video này trên trang Video")
        elif giu_duyet.get(sha) == f:
            kq.giu.append({"duong": str(f), "ly_do": f"video đã duyệt (phiếu {duyet[f].phieu}), chưa đăng"})
        elif sha in giu_duyet:
            if _tuoi(f, now) >= timedelta(days=GIU_DU_AN_DANG_LAM_NGAY) and f.resolve() not in dang_hoi:
                _xoa(f, cha, kq, f"bản sao của video đã duyệt ({giu_duyet[sha].name})")
        else:
            _don_video_le(f, cha, root, bai, goc_mo, co_phieu, dang_hoi, kq, now)
    _don_cat_rieng(root, bai, kq)


def _ban_cu_cua_bai(f: Path, bai: list[_BaiVideo], now: datetime) -> str:
    """`f` cùng tên gốc với video của các bài đã hẹn, đã lên hay đã bỏ, và có từ trước mốc đó: cảnh gốc, bản nháp, bản cũ của
    bài. Trả lý do xoá, rỗng nếu không phải."""
    cua = [b for b in bai if (g := _goc_ten(f.name)) and g in b.goc]
    if not cua or any(b.loai not in _SO_PHAN_XONG for b in cua):
        return ""
    moc = max((b.moc for b in cua if b.moc is not None), default=None)
    if moc is None or now - _tuoi(f, now) > moc:
        return ""
    return f"cảnh gốc, bản nháp của {_SO_PHAN_XONG[cua[-1].loai]} ({cua[-1].ma_bai})"


def _don_ban_cua_bai(f: Path, cha: Path, sha: str, cua: list[_BaiVideo], kq: KetQua, now: datetime) -> None:
    """`f` trùng nội dung video của các bài `cua`."""
    song = [b for b in cua if b.loai in ("song", "da_hen")]
    if song:
        if any(f.resolve() in b.tep for b in song):
            kq.giu.append({"duong": str(f), "ly_do": f"bản sẽ đăng của bài {song[0].ma_bai}"})
        elif all(b.loai == "da_hen" for b in song):
            _xoa(f, cha, kq, f"bản sao của bài đã hẹn trên Facebook ({song[0].ma_bai})")
        else:
            kq.giu.append({"duong": str(f), "ly_do": f"bài {song[0].ma_bai} chưa hẹn giờ"})
        return
    len_ = [b for b in cua if b.loai == "da_len"]
    if len_:
        b = next((x for x in len_ if x.link), len_[0])
        if not b.link and _tuoi(f, now) < timedelta(days=CHO_LINK_NGAY):
            kq.giu.append({"duong": str(f), "ly_do": f"bài {b.ma_bai} đã lên nhưng chưa có link"})
            return
        ly_do, ghi = f"đã đăng ({b.ma_bai}), để lại link", _ghi_chu_da_dang
    elif all(b.loai == "bo" for b in cua):
        b, ly_do, ghi = cua[0], f"chủ đã bỏ bài {cua[0].ma_bai}", _ghi_chu_da_bo
    else:  # bài quá giờ mà chưa từng hẹn: chủ còn có thể dời ngày
        if _tuoi(f, now) >= timedelta(days=GIU_VIDEO_NGAY):
            _xoa(f, cha, kq, f"bài {cua[0].ma_bai} đã quá giờ đăng, video cũ hơn {GIU_VIDEO_NGAY} ngày")
        return
    co = _co(f)
    if _xoa(f, cha, kq, ly_do) and not kq.thu and (ghi is _ghi_chu_da_dang or any(f.resolve() in x.tep for x in cua)):
        try:
            ghi(f, sha, co, b, now)
        except OSError as exc:
            kq.loi.append(f"không ghi được ghi chú cho {f}: {exc.__class__.__name__}")


def _don_video_le(
    f: Path, cha: Path, root: Path, bai: list[_BaiVideo], goc_mo: set[str], co_phieu: set[str], dang_hoi: set[Path],
    kq: KetQua, now: datetime,
) -> None:
    """`f` không trùng video của bài nào: cảnh gốc, bản nháp, bản cũ, hay video thử."""
    if f.resolve() in dang_hoi:
        kq.giu.append({"duong": str(f), "ly_do": "kèm câu hỏi chủ chưa trả lời"})
        return
    tuoi = _tuoi(f, now)
    cua = [b for b in bai if (g := _goc_ten(f.name)) and g in b.goc]
    if any(b.loai == "song" for b in cua):
        kq.giu.append({"duong": str(f), "ly_do": f"bản nháp của bài {next(b for b in cua if b.loai == 'song').ma_bai} chưa hẹn giờ"})
        return
    if ly_do := _ban_cu_cua_bai(f, bai, now):
        _xoa(f, cha, kq, ly_do)
        return
    phan = f.relative_to(cha).parts
    ma = phan[0].lower() if cha == root / "thanh-pham" and len(phan) > 1 else ""
    goc = m.group(0) if (m := _MA_GOC.match(ma)) else ""
    if goc and goc in goc_mo:
        return  # phiếu, hay phiếu cùng mã gốc, còn mở
    if ma and ma in co_phieu:
        if tuoi >= timedelta(days=GIU_DU_AN_DANG_LAM_NGAY):
            _xoa(f, cha, kq, f"phiếu {ma} đã đóng, video không thuộc bài nào")
        return
    if tuoi >= timedelta(days=GIU_VIDEO_NGAY):
        _xoa(f, cha, kq, f"video cũ hơn {GIU_VIDEO_NGAY} ngày")


def _don_cat_rieng(root: Path, bai: list[_BaiVideo], kq: KetQua) -> None:
    """Thư mục cất riêng trong `luu-tru/` (`giu_toi_khi_len`): xoá khi mọi bài ghi ở đó đã lên hay đã bỏ."""
    muc = doc_cau_hinh(root).get("giu_toi_khi_len")
    loai = {b.ma_bai: b.loai for b in bai}
    for rel, ma in muc.items() if isinstance(muc, dict) else ():
        full = _resolve_inside(root, str(rel))
        luu = root / "luu-tru"
        if full is None or full == luu or not _trong(full, luu) or not full.is_dir() or not isinstance(ma, list) or not ma:
            continue
        if all(loai.get(str(m)) in ("da_len", "bo") for m in ma):
            _xoa(full, luu, kq, f"cất riêng tới khi bài lên, nay đã xong ({', '.join(map(str, ma))})")
        else:
            kq.giu.append({"duong": str(full), "ly_do": f"cất riêng tới khi bài lên ({', '.join(map(str, ma))})"})


def _don_ban_chep_hoi_thoai(root: Path, kq: KetQua) -> None:
    kho = Path(root) / ".claude" / "state" / "transcript_archives"
    if not kho.is_dir():
        return
    theo_phien: dict[str, list[Path]] = {}
    for f in kho.glob("*.jsonl"):
        phan = f.stem.rsplit("_", 3)
        if len(phan) != 4 or not phan[0]:
            continue
        theo_phien.setdefault(phan[0], []).append(f)
    for ds in theo_phien.values():
        ds.sort(key=lambda p: p.stat().st_mtime, reverse=True)
        for f in ds[1:]:
            _xoa(f, kho, kq, "bản chép hội thoại cũ (đã có bản mới hơn của cùng phiên)")


def _don_ban_nang_cap(root: Path, kq: KetQua) -> None:
    luu = Path(root) / "luu-tru"
    if not luu.is_dir():
        return
    ds = [d for d in luu.glob("truoc-nang-cap-*") if d.is_dir() and not d.is_symlink()]
    ds.sort(key=lambda d: d.stat().st_mtime, reverse=True)
    for d in ds[GIU_BAN_NANG_CAP:]:
        _xoa(d, luu, kq, f"bản lưu trước nâng cấp cũ (giữ {GIU_BAN_NANG_CAP} bản mới nhất)")


def _don_nhat_ky(root: Path, now: datetime, kq: KetQua) -> None:
    rt = Path(root) / "nhat-ky" / "runtime"
    if not rt.is_dir():
        return
    for f in rt.glob("*.bak"):
        if f.is_file() and _tuoi(f, now) > timedelta(days=GIU_NHAT_KY_NGAY):
            _xoa(f, rt, kq, f"nhật ký chạy cũ hơn {GIU_NHAT_KY_NGAY} ngày")


def _moi_nhat(p: Path) -> float:
    """mtime mới nhất của `p` và mọi tệp, thư mục bên trong (không đi theo liên kết)."""
    try:
        moi = p.lstat().st_mtime
    except OSError:
        return 0.0
    if p.is_dir() and not p.is_symlink():
        for goc, thu_muc, tep in os.walk(p, followlinks=False):
            for ten in (*thu_muc, *tep):
                try:
                    moi = max(moi, os.lstat(os.path.join(goc, ten)).st_mtime)
                except OSError:
                    continue
    return moi


def _don_temp(now: datetime, kq: KetQua, temp: Path | None) -> None:
    goc = Path(temp) if temp is not None else Path(tempfile.gettempdir())
    if not goc.is_dir():
        return
    han = (now - timedelta(days=GIU_TEMP_NGAY)).timestamp()
    chua = {(goc / rel).resolve() for rel in TEMP_CHUA}
    hang = [goc]
    while hang:
        d = hang.pop()
        try:
            muc = list(d.iterdir())
        except OSError:
            continue
        for m in muc:
            if m.is_symlink():
                continue
            if m.is_dir() and m.resolve() in chua:
                hang.append(m)
                continue
            if _moi_nhat(m) < han:
                _xoa(m, goc, kq, f"tệp tạm không dùng hơn {GIU_TEMP_NGAY} ngày", bo_qua_loi=True)


def _ghi_so(root: Path, now: datetime, kq: KetQua) -> None:
    if kq.thu or not kq.xoa:
        return
    d = Path(root) / "nhat-ky" / "don-dep"
    d.mkdir(parents=True, exist_ok=True)
    tep = d / f"{now.date().isoformat()}.md"
    tong = round(sum(x["mb"] for x in kq.xoa), 1)
    dong = [f"\n## {now.strftime('%H:%M')} · đã xoá {len(kq.xoa)} mục, giải phóng {tong} MB, ổ còn trống {kq.o_trong_gb} GB\n"]
    dong += [f"- {x['duong']} ({x['mb']} MB): {x['ly_do']}" for x in kq.xoa]
    with tep.open("a", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(dong) + "\n")


def don_dep(
    root: Path,
    conn: sqlite3.Connection,
    now: datetime,
    *,
    thu: bool = False,
    home: Path | None = None,
    temp: Path | None = None,
) -> dict[str, Any]:
    """Một lượt dọn. `thu=True`: chỉ liệt kê, không xoá gì. `temp`: thư mục tạm (mặc định %TEMP% của người chạy)."""
    root = Path(root).resolve()
    now = _gio_vn(now)
    kq = KetQua(thu=thu)
    for ten, ham in (
        ("video", lambda: _don_video(root, conn, now, kq, home)),
        ("ban-chep-hoi-thoai", lambda: _don_ban_chep_hoi_thoai(root, kq)),
        ("ban-nang-cap", lambda: _don_ban_nang_cap(root, kq)),
        ("nhat-ky", lambda: _don_nhat_ky(root, now, kq)),
        ("anh-bia", lambda: don_anh_bia(root, thu=thu)),
        ("temp", lambda: _don_temp(now, kq, temp)),
    ):
        try:
            ham()
        except Exception as exc:  # noqa: BLE001 - một phần hỏng không được chặn các phần còn lại
            kq.loi.append(f"{ten}: {exc.__class__.__name__}: {exc}")
    try:
        kq.o_trong_gb = round(shutil.disk_usage(root).free / 1073741824, 1)
    except OSError:
        kq.o_trong_gb = None
    _ghi_so(root, now, kq)
    return kq.to_dict()


__all__ = ["don_dep", "thu_muc_video_ngoai", "GIU_VIDEO_NGAY", "O_TRONG_TOI_THIEU_GB"]
