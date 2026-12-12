"""Dọn ổ đĩa định kì cho VPS ít chỗ (chủ duyệt 11/12/2026, bước vòng tuần `don-dep`, 03:30 mỗi đêm).

Chỉ xoá hẳn (không qua Thùng rác, vì Thùng rác không trả lại chỗ) trong đúng các chỗ sau, và ghi sổ từng thứ đã xoá vào
`nhat-ky/don-dep/<ngày>.md`:

1. Video (`.mp4 .mov .webm .mkv .m4v .avi`) cũ hơn `GIU_VIDEO_NGAY` ngày trong `thanh-pham/`, `campaigns/` và các thư mục
   dự án video ngoài công ty (mặc định `~/Desktop/All1 VideoFlow`, nơi ALL1 WorkFlow xuất clip; đổi trong
   `cau-hinh/don-dep.json`, khoá `thu_muc_video_ngoai`). Luôn giữ:
   - tệp của bài thuộc tuần trang chủ shop đang hiện và tuần sau (`bai_hai_tuan`, `bai_dang_hien`), kể cả bản sao cùng nội dung;
   - video trùng nội dung một bài đang hẹn trên Facebook mà chưa lên;
   - video trong `thanh-pham/<mã phiếu>/` khi phiếu chưa xong (chưa `done` hay `cancelled`);
   - mọi video của một dự án video ngoài công ty có video mới trong 24 giờ qua (`GIU_DU_AN_DANG_LAM_NGAY`, đang làm dở).
   Video trùng nội dung một bài đã lên Fanpage: xoá tệp, để lại `<tên>.da-dang.md` ghi link bài đã đăng. Bài đã lên mà
   chưa chép được link thì giữ tệp thêm, tới `CHO_LINK_NGAY` ngày mới xoá (vẫn để lại tệp ghi chú).
   Dự án video ngoài công ty đã nghỉ (`GIU_DU_AN_DANG_LAM_NGAY` ngày không có video mới; chủ duyệt 12/12/2026) thì không
   chờ đủ 3 ngày: xoá cảnh thô, bản nháp, âm thanh tạm của app (`cache/`), và bản cuối nào đã có bản y hệt trong thư mục
   công ty. Bản cuối (video mới nhất trong `xuat/`) chưa có bản sao thì vẫn theo luật 3 ngày. Giữ nguyên cả dự án khi:
   - tên dự án có trong phiếu đang mở, hay phiếu anh em cùng mã gốc với phiếu đang mở (`261212-07h` và `261212-07`):
     cảnh chờ chủ duyệt có thể nằm im lâu mà tạo lại tốn tín dụng;
   - có video của một bài chưa lên Fanpage và chưa hẹn (chờ duyệt, hay đã duyệt mà chưa vào lịch).
   Bài đã hẹn trên Facebook thì video đã tải lên đó rồi (chủ duyệt 12/12/2026): dọn cảnh thô và bản nháp của dự án ngay, kể
   cả khi phiếu còn mở, chỉ chừa bản đã hẹn; trừ khi dự án có video mới hơn lúc hẹn (đang sửa lại).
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
from .bai_tuan import BaiDang, _gio_vn, _sha_tep, load_week
from .text_vn import nfc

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
PHIEU_XONG = ("done", "cancelled")
DANG_HEN = so_duyet.TRANG_THAI_DANG_HEN


@dataclass
class _DaDang:
    ma_bai: str
    gio_dang: str
    trang_thai: str
    link: str = ""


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


def _bai_dang_hien(root: Path, conn: sqlite3.Connection, now: datetime) -> list[BaiDang]:
    ds = {b.ma_bai: b for b in so_duyet.bai_hai_tuan(root, now)}
    for b in so_duyet.bai_dang_hien(root, now):
        ds.setdefault(b.ma_bai, b)
    return list(ds.values())


def _ban_do_bai(root: Path, conn: sqlite3.Connection, now: datetime) -> tuple[dict[str, _DaDang], set[str], set[Path]]:
    """(sha256 tệp -> bài đã đăng hoặc đang hẹn, sha256 phải giữ, đường tệp phải giữ)."""
    root = Path(root).resolve()
    dang: dict[str, _DaDang] = {}
    giu_sha: set[str] = set()
    giu_duong: set[Path] = set()
    for b in _bai_dang_hien(root, conn, now):
        for rel in b.tep:
            full = (root / rel).resolve()
            giu_duong.add(full)
            sha = _sha_tep(full) if full.is_file() else None
            if sha:
                giu_sha.add(sha)
    for b in _bai_moi_tuan(root):
        tt = so_duyet.trang_thai_dang(conn, b.ma_bai) or ""
        if tt not in ("da_len", *DANG_HEN):
            continue
        len_ = so_duyet.lan_len_gan_nhat(conn, b.ma_bai) if tt == "da_len" else None
        info = _DaDang(b.ma_bai, (len_[0] if len_ else "") or str(b.gio_dang), tt, (len_[1] if len_ else "") or "")
        for rel in b.tep:
            full = (root / rel).resolve()
            if not full.is_file() or full.suffix.lower() not in DUOI_VIDEO:
                continue
            sha = _sha_tep(full)
            if not sha:
                continue
            if tt in DANG_HEN and _gio_vn(b.gio_dang) > now:
                giu_sha.add(sha)
            if tt == "da_len" or sha not in dang:
                dang[sha] = info
    return dang, giu_sha, giu_duong


def _phieu_chua_xong(conn: sqlite3.Connection) -> set[str]:
    try:
        rows = conn.execute(
            f"SELECT task_code FROM office_tasks WHERE status NOT IN ({','.join('?' * len(PHIEU_XONG))})", PHIEU_XONG
        ).fetchall()
    except sqlite3.OperationalError:
        return set()
    return {str(r[0]).lower() for r in rows}


def _ghi_chu_da_dang(tep: Path, sha: str, co: int, info: _DaDang, now: datetime) -> None:
    link = info.link or "(chưa chép được link bài)"
    noi_dung = (
        f"# {tep.name} đã đăng lên Fanpage\n\n"
        f"- Bài: {info.ma_bai}\n"
        f"- Giờ lên: {info.gio_dang}\n"
        f"- Link bài đã đăng: {link}\n"
        f"- Tệp video đã xoá khỏi VPS ngày {now.date().isoformat()} để giữ chỗ trống ổ đĩa"
        f" ({round(co / 1048576, 1)} MB, sha256 {sha}). Muốn xem lại thì mở link trên.\n"
    )
    (tep.parent / f"{tep.name}{DUOI_GHI_CHU}").write_text(noi_dung, encoding="utf-8", newline="\n")


def _sha_bai_chua_len(
    root: Path, conn: sqlite3.Connection, now: datetime
) -> tuple[set[str], dict[str, datetime]]:
    """(sha256 video của bài chưa tới giờ đăng, chưa hẹn và chủ chưa bỏ; sha256 -> lúc hẹn của bài đang hẹn)."""
    out: set[str] = set()
    hen: dict[str, datetime] = {}
    for b in _bai_dang_hien(root, conn, now):
        row = conn.execute(
            "SELECT hanh_dong FROM owner_approvals WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (b.ma_bai,)
        ).fetchone()
        if _gio_vn(b.gio_dang) <= now or (row is not None and str(row[0]) == "bo"):
            continue
        for rel in b.tep:
            full = (Path(root) / rel).resolve()
            sha = _sha_tep(full) if full.is_file() and full.suffix.lower() in DUOI_VIDEO else None
            if not sha:
                continue
            log = conn.execute(
                "SELECT trang_thai, luc FROM fanpage_post_log WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (b.ma_bai,)
            ).fetchone()
            if log is not None and str(log[0]) == "da_hen":
                try:
                    hen[sha] = _gio_vn(datetime.fromisoformat(str(log[1])))
                    continue
                except ValueError:
                    pass
            out.add(sha)
    return out, hen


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


def _ban_da_hen(tep: list[Path], hen: dict[str, datetime], chua_len: set[str], now: datetime) -> Path | None:
    """Bản video của bài đang hẹn nằm trong dự án, khi dự án không còn gì dở; None thì xét theo luật thường."""
    video = [f for f in tep if f.suffix.lower() in DUOI_VIDEO and not f.is_symlink()]
    ban: Path | None = None
    luc_hen: datetime | None = None
    for f in video if hen else ():
        sha = _sha_tep(f)
        if sha in chua_len:
            return None  # dự án còn một bài khác chưa hẹn
        if sha in hen and (luc_hen is None or hen[sha] > luc_hen):
            ban, luc_hen = f, hen[sha]
    if ban is None or luc_hen is None:
        return None
    if any(datetime.fromtimestamp(f.stat().st_mtime, tz=now.tzinfo) > luc_hen for f in video):
        return None  # có video mới hơn lúc hẹn: đang sửa lại
    return ban


def _don_am_thanh_tam(du_an: Path, cha: Path, tep: list[Path], kq: KetQua, ly_do: str) -> None:
    for f in tep:
        if f.suffix.lower() in DUOI_AM_THANH_TAM and "cache" in f.relative_to(du_an).parts[:-1]:
            _xoa(f, cha, kq, ly_do)


def _don_du_an_nghi(du_an: Path, cha: Path, tep: list[Path], sha_cong_ty: Callable[[Path], bool], kq: KetQua) -> set[Path]:
    """Dọn một dự án video đã nghỉ; trả các tệp đã xử lý (đã xoá, hay sẽ xoá khi chạy thử)."""
    video = [f for f in tep if f.suffix.lower() in DUOI_VIDEO and not f.is_symlink()]
    xuat = [f for f in video if f.parent.name.lower() == "xuat"] or video
    cuoi = max(xuat, key=lambda f: f.stat().st_mtime) if xuat else None
    xong: set[Path] = set()
    for f in video:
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
    han = timedelta(days=GIU_VIDEO_NGAY)
    dang, giu_sha, giu_duong = _ban_do_bai(root, conn, now)
    chua_xong = _phieu_chua_xong(conn)

    ung: list[tuple[Path, Path]] = []  # (tệp, chỗ được dọn)
    for ten in ("thanh-pham", "campaigns"):
        goc = root / ten
        if not goc.is_dir():
            continue
        for f in goc.rglob("*"):
            if f.suffix.lower() not in DUOI_VIDEO or not f.is_file() or f.is_symlink():
                continue
            if ten == "thanh-pham":
                ma = f.relative_to(goc).parts[0].lower() if len(f.relative_to(goc).parts) > 1 else ""
                if ma and ma in chua_xong:
                    continue
            ung.append((f, goc))
    trong_cty: dict[int, list[Path]] = {}
    for ten in ("thanh-pham", "campaigns"):
        for f in (root / ten).rglob("*") if (root / ten).is_dir() else ():
            if f.suffix.lower() in DUOI_VIDEO and f.is_file() and not f.is_symlink():
                trong_cty.setdefault(f.stat().st_size, []).append(f)

    def co_ban_sao(f: Path) -> bool:
        ung_vien = trong_cty.get(f.stat().st_size, [])  # cùng cỡ mới băm, khỏi đọc cả kho video
        sha = _sha_tep(f) if ung_vien else None
        return sha is not None and any(_sha_tep(u) == sha for u in ung_vien)

    chu_phieu = _chu_phieu_dang_mo(root, chua_xong)
    chua_len, hen = _sha_bai_chua_len(root, conn, now)
    for ngoai in thu_muc_video_ngoai(root, home):
        for du_an in [ngoai, *[d for d in ngoai.iterdir() if d.is_dir() and not d.is_symlink()]]:
            tep = [f for f in (du_an.glob("*") if du_an == ngoai else du_an.rglob("*")) if f.is_file()]
            ban_hen = _ban_da_hen(tep, hen, chua_len, now) if du_an != ngoai else None
            if ban_hen is not None:
                for f in tep:
                    if f != ban_hen and f.suffix.lower() in DUOI_VIDEO and not f.is_symlink():
                        _xoa(f, ngoai, kq, "cảnh thô, bản nháp của bài đã hẹn trên Facebook")
                _don_am_thanh_tam(du_an, ngoai, tep, kq, "âm thanh tạm của bài đã hẹn trên Facebook")
                kq.giu.append({"duong": str(ban_hen), "ly_do": "bản đã hẹn trên Facebook"})
                continue
            # Chỉ xét video: app tự ghi lại ảnh bìa (cache/poster.jpg) và workspace.json cả khi không ai làm dự án.
            if du_an != ngoai and any(
                f.suffix.lower() in DUOI_VIDEO and _tuoi(f, now) < timedelta(days=GIU_DU_AN_DANG_LAM_NGAY) for f in tep
            ):
                kq.giu.append({"duong": str(du_an), "ly_do": "dự án video đang làm (có video mới trong 24 giờ qua)"})
                continue
            if du_an != ngoai:
                if nfc(du_an.name).lower() in chu_phieu:
                    kq.giu.append({"duong": str(du_an), "ly_do": "dự án video thuộc phiếu đang mở"})
                    continue
                if any(f.suffix.lower() in DUOI_VIDEO and _sha_tep(f) in chua_len for f in tep):
                    kq.giu.append({"duong": str(du_an), "ly_do": "dự án video có bài chưa lên Fanpage"})
                    continue
                xong = _don_du_an_nghi(du_an, ngoai, tep, co_ban_sao, kq)
                tep = [f for f in tep if f not in xong]
            ung.extend((f, ngoai) for f in tep if f.suffix.lower() in DUOI_VIDEO and not f.is_symlink())

    for f, cha in ung:
        if _tuoi(f, now) < han or f.resolve() in giu_duong:
            continue
        sha = _sha_tep(f)
        if sha is None:
            continue
        if sha in giu_sha:
            kq.giu.append({"duong": str(f), "ly_do": "bài đang chờ duyệt, đang hẹn hoặc thuộc tuần đang hiện"})
            continue
        info = dang.get(sha)
        if info is None:
            _xoa(f, cha, kq, f"video cũ hơn {GIU_VIDEO_NGAY} ngày")
            continue
        if info.trang_thai != "da_len":
            continue  # đang hẹn, giờ đã qua nhưng chưa ghi lên: chờ bước kiểm đã lên
        if not info.link and _tuoi(f, now) < timedelta(days=CHO_LINK_NGAY):
            kq.giu.append({"duong": str(f), "ly_do": f"bài {info.ma_bai} đã lên nhưng chưa có link"})
            continue
        co = _co(f)
        if _xoa(f, cha, kq, f"đã đăng ({info.ma_bai}), để lại link"):
            if not kq.thu:
                try:
                    _ghi_chu_da_dang(f, sha, co, info, now)
                except OSError as exc:
                    kq.loi.append(f"không ghi được tệp link cho {f}: {exc.__class__.__name__}")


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
