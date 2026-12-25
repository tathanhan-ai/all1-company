"""Vòng tuần của fanpage: các bước một tác vụ Windows gọi, người gác (`gac`) và lượt hẹn giờ (`hen-gio`).

Mỗi bước làm một trong ba việc: chạy kiểm tra bằng Python, gửi Telegram, hoặc xếp một lệnh tự chứa cho Trực ban
(kind `he_thong`). Chạy lại cùng một bước không gây trùng: nhật ký chống trùng nằm ở `<root>/.memory/vong-tuan.json`.
Mọi giờ là giờ Việt Nam.
"""

from __future__ import annotations

import contextlib
import copy
import json
import sqlite3
import sys
import threading
import time
import uuid
from collections.abc import Callable
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from . import all1_workflow, bai_le, dang_bai_cong_cu, den_trang_thai, so_duyet, thong_bao
from .bai_tuan import VN_TZ, BaiDang, _gio_vn, content_hash, gio_bang_chu, kiem_tinh, load_week, monday_of, validate
from .den_trang_thai import tinh_den
from .desktop_bridge import enqueue_web_instruction
from .luot_hen_gio import doc_luot, ghi_luot
from .thay_tep import thay_tep

BUOC = (
    "lap-ke-hoach", "san-xuat", "gui-lo", "hen-gio", "kiem-da-len", "nhac", "gac", "tin-khach", "so-lieu-kenh", "pheu-tu-khoa",
    "don-dep",
)

# Bước tự giao việc mới cho đội; công ty chưa phỏng vấn xong thì chưa chạy (xem `chua_khoi_tao`).
BUOC_GIAO_VIEC = frozenset({"lap-ke-hoach", "san-xuat", "so-lieu-kenh", "pheu-tu-khoa"})
GAC_GIAO_VIEC = frozenset({"buoc-tuan", "noi-chuoi"})

TEN_NHAT_KY = "vong-tuan.json"
TOI_DA_MOT_LUOT = 4
LUOT_GIO = 2
CACH_DUYET_PHUT = 15
CACH_GIO_DANG_PHUT = dang_bai_cong_cu.CACH_GIO_HEN_PHUT + 10  # 30 phút: hơn mức của kiem (20) để còn chừa lề
GIO_KIEM_HEN = 9  # docs/27: số bài đã hẹn phải bằng số bài đã duyệt trước 09:00
KHOA_CHO_GIAY = 30.0
NHAC_TRUOC_GIO = 4
KIEM_CHO_GIO = 2
KET_TAM_THOI_PHUT = 30  # Kẹt `TAM_THOI:` quá chừng này thì người gác tự mở lại
TOI_DA_TU_MO_KET = 3  # số lần tự mở lại mỗi phiếu; quá thì chuyển CEO

TEXT_HEN_GIO = "Vai Đăng bài: hẹn giờ lượt đang mở theo skill hen-gio-business-suite (gọi dang_bai_luot)"

# Tuần mẫu khởi đầu (docs/27): (thứ 0=Hai, giờ, loại, màu, cách làm).
TUAN_MAU = (
    (0, "11:30", "anh-san-pham", "vang", "ảnh/album sản phẩm: ảnh thật của shop + chữ theo bảng sản phẩm"),
    (1, "20:00", "video-lai", "vang", "video lai 20–30 giây: 1 cảnh mở đầu từ Flow + ảnh/clip thật + giọng đọc + phụ đề"),
    (2, "11:30", "cau-hoi-meo", "xanh", "câu hỏi tương tác hoặc mẹo: chữ + ảnh shop"),
    (3, "20:00", "video-meo", "xanh", "video mẹo/hướng dẫn 20–35 giây: FFmpeg từ ảnh thật"),
    (4, "11:30", "hang-ve-uu-dai", "do", "hàng về, ưu đãi, \"Nhắn tin cho shop\": ảnh + chữ có giá (đúng 1 bài mỗi tuần)"),
    (6, "20:00", "video-hau-truong", "xanh", "video hậu trường/câu chuyện shop: FFmpeg từ ảnh/clip thật"),
)

# Công ty chỉ đăng reel (`"loai": "reel"` trong cau-hinh/lich-dang.json): mọi khung là video dọc, kể cả bài đỏ.
_MAU_DO_REEL = (4, "20:00", "video-uu-dai", "do", "reel hàng về, ưu đãi, \"Nhắn tin cho shop\": video dọc, chữ có giá (đúng 1 bài mỗi tuần)")

TEP_LICH_DANG = "cau-hinh/lich-dang.json"
GIO_HOP_LE = 4  # "HH:MM"


def tuan_mau(root: Path) -> tuple[tuple[int, str, str, str, str], ...]:
    """Khung bài một tuần của công ty: `TUAN_MAU` (6 bài) khi chưa có `cau-hinh/lich-dang.json`.

    `{"gio": ["11:30", "20:00"], "ngay": [0, 1, 2, 3, 4, 5, 6]}` (0 = thứ Hai; bỏ "ngay" là cả tuần) cho mỗi ngày đã chọn
    một bài ở mỗi giờ. Loại bài xoay vòng theo tuần mẫu; đúng một bài đỏ (hàng về, ưu đãi) mỗi tuần, đặt ở khung đầu
    của thứ Sáu nếu có. Thêm `"loai": "reel"` thì mọi bài là reel, không có bài ảnh hay bài chữ. Chủ đổi tần suất (all1 12/12/2026: 2 bài mỗi ngày) thì đổi tệp này, không đổi mã.
    """
    try:
        cfg = json.loads((Path(root) / TEP_LICH_DANG).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return TUAN_MAU
    if not isinstance(cfg, dict):
        return TUAN_MAU
    gio = [str(g) for g in cfg.get("gio", []) if isinstance(g, str)]
    gio = sorted({g for g in gio if len(g) == 5 and g[2] == ":" and g[:2].isdigit() and g[3:].isdigit()
                  and int(g[:2]) < 24 and int(g[3:]) < 60})
    ngay = cfg.get("ngay", list(range(7)))
    ngay = sorted({int(d) for d in ngay if isinstance(d, int) and 0 <= d <= 6}) if isinstance(ngay, list) else []
    if not gio or not ngay:
        return TUAN_MAU
    chi_reel = cfg.get("loai") == "reel"
    do = _MAU_DO_REEL if chi_reel else next(m for m in TUAN_MAU if m[3] == "do")
    con_lai = [m for m in TUAN_MAU if m[3] != "do" and (not chi_reel or m[2].startswith("video-"))]
    khung = [(d, g) for d in ngay for g in gio]
    vi_tri_do = next((k for k, (d, _g) in enumerate(khung) if d == 4), len(khung) - 1)
    out: list[tuple[int, str, str, str, str]] = []
    xoay = 0
    for k, (d, g) in enumerate(khung):
        if k == vi_tri_do:
            out.append((d, g, do[2], do[3], do[4]))
        else:
            m = con_lai[xoay % len(con_lai)]
            xoay += 1
            out.append((d, g, m[2], m[3], m[4]))
    return tuple(out)


def cho_chot_nhip(root: Path, monday: date) -> bool:
    """Tuần `monday` còn chờ chủ chốt nhịp đăng: `"cho_chot_tu": "2026-12-21"` trong cau-hinh/lich-dang.json giữ lại mọi
    tuần từ ngày đó (all1 12/12/2026: chủ muốn xem số liệu rồi mới quyết). Chốt xong thì sửa nhịp và xoá khoá này."""
    try:
        cfg = json.loads((Path(root) / TEP_LICH_DANG).read_text(encoding="utf-8"))
        return monday >= date.fromisoformat(str(cfg["cho_chot_tu"]))
    except (OSError, ValueError, KeyError, TypeError):
        return False


def so_bai_tuan(root: Path) -> int:
    return len(tuan_mau(root))


# ---------- nhật ký chống trùng ----------


def _duong_nhat_ky(root: Path) -> Path:
    return Path(root) / ".memory" / TEN_NHAT_KY


class NhatKy(dict):
    """Nhật ký đã đọc; `goc` là bản sao lúc đọc để `_ghi` chỉ ghi phần bước này đã đổi."""

    goc: dict[str, Any]


def _doc_tho(root: Path) -> dict[str, Any]:
    try:
        data = json.loads(_duong_nhat_ky(root).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def _doc(root: Path) -> NhatKy:
    st = NhatKy(_doc_tho(root))
    st.goc = copy.deepcopy(dict(st))
    return st


_KHOA_LUONG = threading.RLock()
_KHOA_SAU = threading.local()


@contextlib.contextmanager
def _khoa(root: Path):
    """Khoá liên tiến trình quanh việc đọc-sửa-ghi nhật ký (`.memory/vong-tuan.lock`); vào lại được trong cùng luồng.

    Windows dùng msvcrt.locking, nơi khác dùng fcntl.flock. Quá KHOA_CHO_GIAY thì chạy tiếp không khoá (không để bỏ lỡ vòng).
    """
    sau = getattr(_KHOA_SAU, "n", 0)
    if sau > 0:
        _KHOA_SAU.n = sau + 1
        try:
            yield
        finally:
            _KHOA_SAU.n -= 1
        return
    with _KHOA_LUONG:
        duong = Path(root) / ".memory" / "vong-tuan.lock"
        duong.parent.mkdir(parents=True, exist_ok=True)
        f = open(duong, "a+b")
        da_khoa = False
        try:
            han = time.monotonic() + KHOA_CHO_GIAY
            while True:
                try:
                    if sys.platform == "win32":
                        import msvcrt

                        f.seek(0)
                        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(f.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
                    da_khoa = True
                    break
                except OSError:
                    if time.monotonic() >= han:
                        break
                    time.sleep(0.05)
            _KHOA_SAU.n = 1
            try:
                yield
            finally:
                _KHOA_SAU.n = 0
        finally:
            if da_khoa:
                try:
                    if sys.platform == "win32":
                        import msvcrt

                        f.seek(0)
                        msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
                    else:
                        import fcntl

                        fcntl.flock(f.fileno(), fcntl.LOCK_UN)
                except OSError:
                    pass
            f.close()


def _gop(cur: dict[str, Any], st: dict[str, Any], goc: dict[str, Any]) -> None:
    """Đưa vào `cur` (bản mới đọc lại) những khoá con mà `st` đã đổi so với `goc`."""
    for k, v in st.items():
        g = goc.get(k)
        if v == g:
            continue
        if isinstance(v, dict) and isinstance(cur.get(k, {}), dict):
            c = cur.setdefault(k, {})
            gd = g if isinstance(g, dict) else {}
            for sk, sv in v.items():
                if sv != gd.get(sk):
                    c[sk] = sv
        elif isinstance(v, list) and isinstance(cur.get(k, []), list):
            c = cur.setdefault(k, [])
            for item in v:
                if item not in c:
                    c.append(item)
        else:
            cur[k] = v


def _ghi(root: Path, st: dict[str, Any]) -> None:
    """Ghi phần bước này đã đổi: khoá, đọc lại tệp, gộp khoá con đã đổi, ghi nguyên tử."""
    goc = getattr(st, "goc", {})
    with _khoa(root):
        cur = _doc_tho(root)
        _gop(cur, st, goc)
        path = _duong_nhat_ky(root)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_name(f"{path.name}.{uuid.uuid4().hex}.tmp")
        try:
            tmp.write_text(json.dumps(cur, ensure_ascii=False, indent=2), encoding="utf-8")
            thay_tep(tmp, path)
        finally:
            if tmp.exists():
                tmp.unlink(missing_ok=True)
        # Giữ nguyên các đối tượng con của `st` (người gọi còn giữ tham chiếu); chỉ đặt lại mốc so sánh.
        st.goc = copy.deepcopy(dict(st))


def _muc(st: dict[str, Any], khoa: str) -> dict[str, Any]:
    v = st.get(khoa)
    if not isinstance(v, dict):
        v = {}
        st[khoa] = v
    return v


def _ds(st: dict[str, Any], khoa: str) -> list[Any]:
    v = st.get(khoa)
    if not isinstance(v, list):
        v = []
        st[khoa] = v
    return v


# ---------- tiện ích ----------


def _kq(buoc: str, da_gui: bool, ly_do: str, inbox_id: int | None = None, **them: Any) -> dict[str, Any]:
    return {"buoc": buoc, "da_gui": da_gui, "inbox_id": inbox_id, "ly_do": ly_do, **them}


def _xep(conn: sqlite3.Connection, text: str, vai: str, buoc: str) -> int:
    return enqueue_web_instruction(conn, text, kind="he_thong", meta={"vai": vai, "buoc": buoc})


def _tuan_sau(now: datetime) -> date:
    return monday_of(now.date()) + timedelta(days=7)


def _lo_bai_rel(monday: date) -> str:
    return f"campaigns/tuan-{monday.isoformat()}/lo-bai.json"


def _khoang_tuan(monday: date) -> str:
    cn = monday + timedelta(days=6)
    if cn.month == monday.month:
        return f"{monday.day}–{cn.day}/{cn.month}"
    return f"{monday.day}/{monday.month}–{cn.day}/{cn.month}"


def _gio_dang_cua(root: Path, ma_bai: str, now: datetime) -> datetime | None:
    thu_hai = monday_of(now.date())
    for monday in (thu_hai, thu_hai - timedelta(days=7), thu_hai + timedelta(days=7)):
        try:
            for b in load_week(root, monday):
                if b.ma_bai == ma_bai:
                    return _gio_vn(b.gio_dang)
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            continue
    return None


def _gio_chu_bai(root: Path, ma_bai: str, now: datetime) -> str:
    gio = _gio_dang_cua(root, ma_bai, now)
    return gio_bang_chu(gio) if gio is not None else ma_bai


# ---------- lệnh tự chứa cho CEO ----------


def _text_lap_ke_hoach(
    monday: date, cac_bai_le: list[BaiDang] | None = None, mau: tuple[tuple[int, str, str, str, str], ...] | None = None
) -> str:
    """Lệnh lập kế hoạch tuần. `cac_bai_le`: bài lẻ đã có trong lô (them_bai_le): giữ nguyên, mã kế hoạch đánh tiếp sau.
    `mau`: khung tuần của công ty (`tuan_mau`), mặc định 6 bài."""
    mau = mau or TUAN_MAU
    n = len(mau)
    ma = f"T{monday.strftime('%m%d')}"
    cac_bai_le = list(cac_bai_le or [])
    dau = 0
    for b in cac_bai_le:
        duoi = b.ma_bai[len(ma) + 1:] if b.ma_bai.upper().startswith(f"{ma}-") else ""
        if duoi.isdigit():
            dau = max(dau, int(duoi))
    dong = []
    for i, (thu, gio, loai, mau_bai, cach) in enumerate(mau, 1):
        ngay = monday + timedelta(days=thu)
        dong.append(f"- {ma}-{dau + i:02d}: {ngay.isoformat()}T{gio}:00+07:00, loai \"{loai}\", mau \"{mau_bai}\", {cach}.")
    giu = ""
    if cac_bai_le:
        ds = ", ".join(f"{b.ma_bai} ({gio_bang_chu(b.gio_dang)})" for b in cac_bai_le)
        giu = (
            f"\nTệp này đã có {len(cac_bai_le)} bài lẻ (khoá \"bai_le\": true, thêm bằng them_bai_le): {ds}. Giữ nguyên các bài "
            f"đó từng chữ, không sửa, không xoá, không đổi thứ tự (sửa là mất lời đồng ý của chủ); {n} bài kế hoạch ghi nối "
            "vào sau trong cùng danh sách \"bai\", đúng mã như trên."
        )
    return (
        f"Vai CEO, bước lap-ke-hoach: lập kế hoạch {n} bài cho tuần {monday.isoformat()} (thứ Hai đến Chủ nhật) và ghi vào "
        f"{_lo_bai_rel(monday)} (thư mục campaigns/tuan-{monday.isoformat()}/), dạng JSON {{\"bai\": [...]}}, đúng {n} bài theo tuần mẫu"
        + (" (ngoài các bài lẻ đã có)" if cac_bai_le else "")
        + ":\n"
        + "\n".join(dong)
        + giu
        + "\nMỗi bài có đủ các khoá: ma_bai, gio_dang (ISO có +07:00), loai, mau, vi_sao (một câu \"Vì sao có bài này\" bằng tiếng Việt "
        "thường ngày, nêu căn cứ), chu_thich, tep (danh sách đường dẫn tính từ thư mục công ty, ví dụ "
        f"campaigns/tuan-{monday.isoformat()}/{ma}-01/anh-1.jpg; video thì final.mp4, bản gốc không nén), co_ai, co_nguoi_ai, ma_phieu.\n"
        "Bài có dùng AI (co_ai true) thì chu_thich phải có dòng \"Video có sử dụng AI\". Bài có người do AI tạo (co_nguoi_ai true) "
        "luôn xếp màu đỏ. Mỗi tuần đúng 1 bài đỏ là bài hàng về/ưu đãi. Chỉ dùng số liệu và giá có nguồn trong sổ sự thật; "
        "chưa có thì không ghi. Chưa cần làm tệp ảnh/video ở bước này (bước san-xuat làm). "
        "Phiếu việc làm bài (mã ghi ở ma_phieu) mở KHÔNG có requires_ceo_approval và không viết đề xuất vào ops/DECISIONS.md: "
        "chủ đồng ý từng bài ở trang Tuần này; ma_phieu chỉ ghi mã phiếu thật đã làm ra bài đó. "
        "Không hẹn giờ, không đăng, không gửi tin cho chủ shop: chủ sẽ duyệt từng bài sau khi lô được gửi chiều Chủ nhật. "
        "Chọn bài theo bản phễu và từ khoá mới nhất trong campaigns/pheu-tu-khoa/ (vai Leader làm thứ Năm): ít nhất "
        f"{max(3, n // 2)} trong {n} bài có vi_sao trích căn cứ từ bản đó (bài thắng được nhân bản có biến tấu, từ khoá khách dùng, giai đoạn phễu "
        "đang thiếu), và tuyến nội dung vẫn theo wiki/tuyen-noi-dung.md. Chưa có bản nào thì vi_sao ghi căn cứ khác và ghi rõ "
        "\"chưa có bản phễu và từ khoá\". Bản phễu ghi \"chưa có bài thắng\" thì không nhân bản bài nào, thử định dạng khác.\n"
        "Video dùng cảnh Google Flow: gom MỘT phiếu tín dụng Flow cho cả tuần (giao vai Sản xuất), ghi kịch bản từng cảnh, mô "
        "hình, số lần tạo tối đa mỗi cảnh (tính cả trường hợp một lệnh ra 2 video) và trần tín dụng; phiếu cần chủ Duyệt trước "
        "12:00 thứ Sáu, chưa duyệt thì không tạo. Danh sách kiểm trước khi đăng cho từng bài: video AI có dòng \"Video có sử "
        "dụng AI\" và bật nhãn AI nếu có, tối đa 5 hashtag, không đăng lại video cũ, mỗi video có ít nhất một yếu tố thật của "
        "shop (ảnh, clip, giọng, sản phẩm thật)."
    )


def _text_chot_nhip(monday: date) -> str:
    return (
        f"Vai CEO: tuần {monday.isoformat()} chưa lập kế hoạch bài Fanpage vì chủ chưa chốt nhịp đăng. Hỏi chủ bằng biểu mẫu: "
        "mỗi tuần mấy bài, giờ nào, loại bài nào, kèm số liệu các bài đã lên và tín dụng đã dùng. Chủ trả lời rồi thì báo "
        "người cài đặt sửa cau-hinh/lich-dang.json và bỏ khoá cho_chot_tu; máy sẽ gửi lệnh lập kế hoạch sau đó. "
        "Chưa có câu trả lời thì không lập kế hoạch, không giao làm bài cho tuần này."
    )


def _tep_thieu(root: Path, bai: list[BaiDang]) -> dict[str, list[str]]:
    thieu: dict[str, list[str]] = {}
    for b in bai:
        ds = [r for r in b.tep if not (Path(root) / r).is_file()]
        if ds:
            thieu[b.ma_bai] = ds
    return thieu


def _text_san_xuat(monday: date, thieu: dict[str, list[str]]) -> str:
    dong = [f"- {ma}: " + ", ".join(ds) for ma, ds in thieu.items()]
    return (
        f"Vai CEO, bước san-xuat: làm các tệp còn thiếu của lô bài tuần {monday.isoformat()} "
        f"({_lo_bai_rel(monday)}). Tệp thiếu theo từng bài:\n"
        + "\n".join(dong)
        + "\nCách làm: ảnh thật của shop dùng trước (kho ảnh shop), chỉ tạo ảnh/clip bằng AI khi thật sự thiếu và trong trần "
        "của phiếu tín dụng Flow tuần đã được chủ Duyệt (chạm trần thì dừng, mở phiếu mới, không \"sửa nhẹ\" kịch bản đã "
        "duyệt); chạy Flow trong 07:00–12:00, tránh 21:00–24:00 giờ cao điểm, tải tệp về ngay; mỗi video xong trước giờ đăng "
        "ít nhất 48 giờ; "
        "video làm bằng FFmpeg từ ảnh/clip thật, giọng đọc và phụ đề, lưu bản gốc final.mp4, không nén (nén làm vỡ nét), "
        "tối đa 300 MB mỗi tệp (vai Đăng bài tự chia tệp lớn khi gắn); mỗi bài chạy cổng kiểm tự động trước khi coi là xong. "
        "Ghi tệp đúng đường dẫn nêu trong lô bài. Không sửa chu_thich hay danh sách tệp của bài đã được chủ duyệt "
        "(sửa là mất lời duyệt). Không hẹn giờ, không đăng, không gửi tin cho chủ shop."
    )


def _text_kiem_da_len(cho: list[dict[str, str]]) -> str:
    ds = "; ".join(f"{c['ma_bai']} (ma_bam {c['ma_bam']})" for c in cho)
    return (
        "Vai Đăng bài, bước kiem-da-len (chỉ đọc, không đăng, không sửa gì trên Facebook): mở Business Suite, đọc danh sách bài "
        "đã đăng của Trang. Bài nào trong danh sách dưới đây đã lên Trang thì ghi sổ bằng dang_bai_ghi_so với trang_thai da_len, "
        "ma_bai và ma_bam đúng như dưới, gio_dang là giờ đã lên, link là đường dẫn bài trên facebook.com. "
        f"Bài đã hẹn và đã tới giờ đăng, chờ xác nhận: {ds}. Bài chưa thấy trên Trang thì không ghi gì. Trang hiện cảnh báo của Facebook thì dừng và gọi dang_bai_canh_bao."
    )


# ---------- các bước ----------


SO_LAN_XEP_TOI_DA = 2  # mỗi bước mỗi ngày: lần đầu và một lần bù khi chưa có kết quả
GIO_GIUA_HAI_LAN_XEP = 3  # lần bù cách lần trước ít nhất chừng này giờ (vai có thể đang làm dở)


def _theo_ngay(
    root: Path, st: dict[str, Any], buoc: str, now: datetime, xep, xong: Callable[[], bool] | None = None
) -> dict[str, Any]:
    """Xếp lệnh của bước một lần mỗi ngày.

    Có `xong` (bước làm ra tệp kết quả): ngày được coi là xong khi CÓ TỆP, không phải khi đã xếp lệnh (báo cáo nhịp
    quy trình 12/12/2026: một lượt thử tay buổi sáng từng chiếm chỗ lượt 21:30). Chưa có tệp thì được xếp bù thêm một
    lần, cách lần trước ít nhất `GIO_GIUA_HAI_LAN_XEP` giờ. Không có `xong`: giữ cách cũ, mỗi ngày đúng một lần.
    """
    ngay = now.date().isoformat()
    if xong is not None:
        try:
            if xong():
                return _kq(buoc, False, "đã có kết quả hôm nay")
        except OSError:
            pass
    ghi = _muc(st, "ngay")
    lan = _muc(st, "lan_xep")
    khoa = f"{buoc}:{ngay}"
    if ghi.get(buoc) == ngay:
        if xong is None:
            return _kq(buoc, False, "đã xếp hôm nay")
        m = lan.get(khoa) if isinstance(lan.get(khoa), dict) else {"n": 1, "luc": ""}
        if int(m.get("n", 1)) >= SO_LAN_XEP_TOI_DA:
            return _kq(buoc, False, "đã xếp đủ số lần hôm nay, chưa có kết quả")
        try:
            truoc = _gio_vn(datetime.fromisoformat(str(m.get("luc"))))
        except ValueError:
            truoc = None
        if truoc is not None and now - truoc < timedelta(hours=GIO_GIUA_HAI_LAN_XEP):
            return _kq(buoc, False, "đã xếp, đang chờ kết quả")
    inbox_id, ly_do = xep()
    if inbox_id is None:
        return _kq(buoc, False, ly_do)
    n = int((lan.get(khoa) or {}).get("n", 0)) + 1 if ghi.get(buoc) == ngay else 1
    ghi[buoc] = ngay
    lan[khoa] = {"n": n, "luc": now.isoformat(timespec="seconds")}
    for cu in [k for k in lan if not str(k).endswith(ngay)]:
        lan.pop(cu, None)  # chỉ giữ ngày hiện tại
    _ghi(root, st)
    return _kq(buoc, True, "đã xếp lệnh" if n == 1 else "đã xếp bù (chưa có kết quả)", inbox_id)


def _bai_le_cua(root: Path, monday: date) -> list[BaiDang]:
    """Các bài lẻ (them_bai_le, khoá "bai_le": true) trong lô tuần `monday`; lô vắng hay hỏng thì rỗng."""
    ma = bai_le.ma_bai_le(root, monday)
    if not ma:
        return []
    try:
        return [b for b in load_week(root, monday) if b.ma_bai in ma]
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return []


def _co_ke_hoach(root: Path, monday: date) -> bool:
    """Lô tuần `monday` đã có bài kế hoạch, không chỉ bài lẻ. Lô hỏng coi là có (bước gửi lô sẽ báo lô hỏng)."""
    if not (Path(root) / _lo_bai_rel(monday)).is_file():
        return False
    try:
        bai = load_week(root, monday)
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return True
    ma_le = bai_le.ma_bai_le(root, monday)
    return any(b.ma_bai not in ma_le for b in bai)


def so_bai_ke_hoach(root: Path, monday: date) -> int:
    """Số bài trong lô tuần `monday`, tính cả bài lẻ (chủ đặt tần suất theo tổng số bài lên Trang); lô vắng hay hỏng là 0."""
    try:
        return len(load_week(root, monday))
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return 0


def _lap_ke_hoach(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    """CEO lập kế hoạch tuần sau: người gác gọi chiều thứ Năm ngay khi có bản phễu; tác vụ thứ Sáu 07:00 là dự phòng.

    Xong khi lô tuần sau đủ số bài của `tuan_mau` (khung tuần của công ty); lượt bù nói rõ còn thiếu mấy bài.
    """
    monday = _tuan_sau(now)
    if cho_chot_nhip(root, monday):
        nhac = _muc(st, "nhac_chot_nhip")
        if monday.isoformat() in nhac:
            return _kq("lap-ke-hoach", False, "chờ chủ chốt nhịp đăng")
        inbox_id = _xep(conn, _text_chot_nhip(monday), "ceo", "lap-ke-hoach")
        nhac[monday.isoformat()] = now.isoformat(timespec="seconds")
        _ghi(root, st)
        return _kq("lap-ke-hoach", True, "đã nhắc CEO hỏi chủ chốt nhịp đăng, chưa lập kế hoạch", inbox_id)
    mau = tuan_mau(root)
    can = len(mau)

    def xep() -> tuple[int, str]:
        co = so_bai_ke_hoach(root, monday)
        text = _text_lap_ke_hoach(monday, _bai_le_cua(root, monday), mau)
        if 0 < co < can:
            text += f"\nLô hiện mới có {co}/{can} bài: giữ nguyên các bài đã có, thêm cho đủ {can} bài."
        return _xep(conn, text, "ceo", "lap-ke-hoach"), ""

    return _theo_ngay(
        root, st, "lap-ke-hoach", now, xep,
        xong=lambda: so_bai_ke_hoach(root, monday) >= can,
    )


def _san_xuat(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    monday = _tuan_sau(now)
    if not (Path(root) / _lo_bai_rel(monday)).is_file():
        return _kq("san-xuat", False, "chưa có lô bài tuần sau")
    try:
        bai = load_week(root, monday)
    except (OSError, ValueError, KeyError):
        return _kq("san-xuat", False, "lô bài tuần sau đọc không được")
    thieu = _tep_thieu(root, bai)
    if not thieu:
        return _kq("san-xuat", False, "đủ tệp")
    return _theo_ngay(root, st, "san-xuat", now, lambda: (_xep(conn, _text_san_xuat(monday, thieu), "ceo", "san-xuat"), ""))


def _khung_kiem(now: datetime) -> str:
    return "sang" if now.hour < 15 else "toi"


def _kiem_cho(root: Path, conn: sqlite3.Connection, now: datetime, moc: datetime | None = None) -> list[dict[str, str]]:
    """Bài đang "da_hen" (dòng mới nhất) mà giờ đăng đã tới (hoặc chưa biết giờ)."""
    cho = []
    for c in so_duyet.dong_cuoi(conn, "da_hen", now):
        gio: datetime | None = None
        if c["gio_dang"]:
            try:
                gio = _gio_vn(datetime.fromisoformat(c["gio_dang"]))
            except ValueError:
                gio = None
        if gio is None:
            gio = _gio_dang_cua(root, c["ma_bai"], now)
        if moc is None or gio is None or gio <= moc:
            cho.append(c)
    return cho


def _kiem_da_len(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    khoa = f"{now.date().isoformat()}:{_khung_kiem(now)}"
    kiem = _muc(st, "kiem")
    if khoa in kiem:
        return _kq("kiem-da-len", False, "đã xếp trong khung giờ này")
    cho = _kiem_cho(root, conn, now, now)
    if not cho:
        # Không gọi vai dậy để đọc một danh sách rỗng; chưa đánh dấu khung nên trong khung có bài tới giờ vẫn kiểm được.
        return _kq("kiem-da-len", False, "chưa có bài đã hẹn nào tới giờ đăng")
    inbox_id = _xep(conn, _text_kiem_da_len(cho), "dang-bai", "kiem-da-len")
    kiem[khoa] = {"luc": now.isoformat(), "gui_lai": False, "da_bao": False}
    _ghi(root, st)
    return _kq("kiem-da-len", True, "đã xếp lệnh", inbox_id)


def _lo_hop_le(root: Path, monday: date, conn: sqlite3.Connection | None = None) -> tuple[list[BaiDang], str]:
    """(bài, "") khi lô tuần `monday` hợp lệ và có ít nhất 1 bài; (rỗng, lý do) nếu không."""
    if not (Path(root) / _lo_bai_rel(monday)).is_file():
        return [], f"thiếu {_lo_bai_rel(monday)}"
    try:
        bai = load_week(root, monday)
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        return [], f"đọc không được ({exc.__class__.__name__}: {exc})"
    if not bai:
        return [], "lô không có bài nào"
    if conn is not None:  # bài chủ đã bỏ thì video đã bị dọn: không phải lô hỏng
        bai = [b for b in bai if so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) != "bo"]
    loi = [f"{b.ma_bai}: {e}" for b in bai for e in validate(root, b)]
    if loi:
        return [], "; ".join(loi[:5])
    return bai, ""


def _gui_lo(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    monday = _tuan_sau(now)
    da = _ds(st, "gui_lo")
    if monday.isoformat() in da:
        return _kq("gui-lo", False, "đã gửi tuần này")
    bai, ly_do = _lo_hop_le(root, monday, conn)
    if not bai and not ly_do:
        return _kq("gui-lo", False, "chủ đã bỏ hết bài của lô")
    if not bai:
        thong_bao.gui_nguoi_cai_dat(f"Lô bài tuần {monday.isoformat()} bị thiếu hoặc hỏng, chưa gửi được cho chủ shop: {ly_do}.")
        return _kq("gui-lo", False, f"lô thiếu hoặc hỏng: {ly_do}")
    # Bài của lô có khi đã được duyệt từ giữa tuần: chỉ đếm bài còn chờ, hết bài chờ thì khỏi nhắn.
    cho = sum(1 for b in bai if so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) == "cho")
    ok = not cho or thong_bao.gui_chu(
        f"Tuần {_khoang_tuan(monday)} · {cho} bài chờ anh/chị xem", the="tuan-nay", can_duyet=True, root=root
    )
    if not ok:
        return _kq("gui-lo", False, "chưa gửi được tin Telegram")
    da.append(monday.isoformat())
    _ghi(root, st)
    return _kq("gui-lo", True, "đã gửi chủ shop")


def _bao_mot_lan(root: Path, st: dict[str, Any], khoa_ds: str, khoa: str, text: str) -> None:
    """Báo người cài đặt một lần cho `khoa`; chỉ ghi nhớ khi tin đã đi."""
    da = _ds(st, khoa_ds)
    if khoa in da:
        return
    if thong_bao.gui_nguoi_cai_dat(text):
        da.append(khoa)
        _ghi(root, st)


def _gio_da_co_bai(conn: sqlite3.Connection, cac_bai: list[BaiDang]) -> dict[datetime, str]:
    """Giờ đăng -> mã bài đã nằm trong lịch Facebook (hay đang hẹn dở) ở đúng giờ đó."""
    return {gio: b.ma_bai for gio, b in so_duyet.gio_da_co_bai(conn, cac_bai).items()}


def _bai_hen_gio(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> list[tuple[datetime, dict[str, Any]]]:
    ung: list[tuple[datetime, dict[str, Any]]] = []
    cac_bai = so_duyet.bai_hai_tuan(root, now)
    da_co = _gio_da_co_bai(conn, cac_bai)
    for b in cac_bai:
        gio = _gio_vn(b.gio_dang)
        if gio < now + timedelta(minutes=CACH_GIO_DANG_PHUT):
            continue
        # Mỗi giờ một bài (all1 14/12/2026: bản sửa của một reel trùng giờ bản cũ chủ chưa gỡ, máy gửi lệnh hẹn lặp mãi).
        # Chủ gỡ bài đang giữ giờ đó thì bài này tự vào lượt sau.
        if da_co.get(gio, b.ma_bai) != b.ma_bai:
            continue
        ma_bam = content_hash(root, b)  # băm thật: lượt hẹn giờ là chốt an toàn, không dùng bộ nhớ đệm hiển thị
        duyet = so_duyet.trang_thai_bai(conn, b.ma_bai, ma_bam) == "dong_y"
        tinh = kiem_tinh(root, b, bao_tep_khong_doc_duoc=False)
        if tinh:
            # Bài chủ đã duyệt mà kiem sẽ luôn từ chối: không đưa vào lượt, báo người cài đặt một lần.
            if duyet:
                _bao_mot_lan(
                    root, st, "bao_tinh", f"{b.ma_bai}|{ma_bam}",
                    f"Bài {b.ma_bai} đã được chủ duyệt nhưng không hẹn giờ được: {tinh[0]}",
                )
            continue
        if validate(root, b) or not duyet:
            continue
        chan = so_duyet.bai_bi_chan(conn, b.ma_bai)
        if chan is not None:
            if so_duyet.bai_bi_chan(conn, b.ma_bai, ma_bam) is None:
                _bao_mot_lan(
                    root, st, "bao_ban_cu", f"{b.ma_bai}|{ma_bam}",
                    f"Bài {b.ma_bai} đã hẹn giờ bản cũ; chủ vừa duyệt bản sửa — cần gỡ bản cũ trên Facebook rồi hẹn lại",
                )
            continue
        row = conn.execute(
            "SELECT luc FROM owner_approvals WHERE ma_bai = ? AND ma_bam = ? ORDER BY id DESC LIMIT 1", (b.ma_bai, ma_bam)
        ).fetchone()
        try:
            luc = _gio_vn(datetime.fromisoformat(str(row[0])))
        except (TypeError, ValueError):
            continue
        if now - luc < timedelta(minutes=CACH_DUYET_PHUT):
            continue
        tep = []
        for rel in b.tep:
            sha = dang_bai_cong_cu._sha_tep((Path(root).resolve() / rel).resolve())
            if sha is None:
                break
            tep.append({"duong": rel, "sha256": sha})
        else:
            muc = {"ma_bai": b.ma_bai, "ma_bam": ma_bam, "tep": tep}
            khop, _ly_do = dang_bai_cong_cu.bai_khop_duyet(root, conn, muc, now)
            if khop is not None:
                ung.append((gio, muc))
                da_co[gio] = b.ma_bai
    ung.sort(key=lambda x: x[0])
    return ung


def _hen_gio(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], ep: bool = False) -> dict[str, Any]:
    dung, _ly = so_duyet.paused(conn)
    if dung:
        return _kq("hen-gio", False, "đang tạm dừng")
    if dang_bai_cong_cu.canh_bao_con_han(root, now):
        return _kq("hen-gio", False, "Facebook đang cảnh báo")
    chon = [muc for _gio, muc in _bai_hen_gio(root, conn, now, st)[:TOI_DA_MOT_LUOT]]
    if not chon:
        return _kq("hen-gio", False, "chưa có bài đủ điều kiện")
    tap = sorted(f"{m['ma_bai']}|{m['ma_bam']}" for m in chon)
    hen = _muc(st, "hen_gio")
    luot = doc_luot(root, now)
    if not ep and hen.get("tap") == tap and luot is not None and luot["loai"] == "hen-gio" and sorted(
        f"{b['ma_bai']}|{b['ma_bam']}" for b in luot["bai"]
    ) == tap:
        return _kq("hen-gio", False, "đã xếp")
    ghi_luot(root, loai="hen-gio", bai=chon, het_han=now + timedelta(hours=LUOT_GIO))
    inbox_id = _xep(conn, TEXT_HEN_GIO, "dang-bai", "hen-gio")
    hen["tap"] = tap
    hen["luc"] = now.isoformat()
    _ghi(root, st)
    return _kq("hen-gio", True, "đã xếp lượt hẹn giờ", inbox_id, so_bai=len(chon))


def _nhac(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    da = _ds(st, "da_nhac")
    gui = 0
    for b in so_duyet.bai_hai_tuan(root, now):
        gio = _gio_vn(b.gio_dang)
        if not (now < gio <= now + timedelta(hours=NHAC_TRUOC_GIO)):
            continue
        ma_bam = content_hash(root, b)
        khoa = f"{b.ma_bai}|{ma_bam}"
        if khoa in da or so_duyet.trang_thai_bai(conn, b.ma_bai, ma_bam) != "cho":
            continue
        text = f"Bài {gio_bang_chu(gio)} chưa được anh/chị đồng ý. Nếu chưa bấm, bài này sẽ không đăng."
        if thong_bao.gui_chu(text, the="tuan-nay", can_duyet=True, root=root):
            da.append(khoa)
            gui += 1
            _ghi(root, st)
    return _kq("nhac", gui > 0, f"đã nhắc {gui} bài" if gui else "không có bài cần nhắc", so_tin=gui)


# ---------- người gác ----------

_CAU_MAU = {"do": "Đang tạm dừng đăng bài.", "vang": "Có việc cần anh/chị xem.", "xanh": "Mọi thứ ổn."}


def _gac_den(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    den = tinh_den(conn, root, now)
    truoc = str(st.get("den") or "xanh")
    if den["mau"] == truoc:
        return
    try:
        ok = thong_bao.gui_chu(den["cau"], the="tuan-nay", root=root)
    except ValueError:  # lời lẽ kỹ thuật lọt vào câu (ví dụ lý do tạm dừng): gửi câu chung theo màu
        ok = thong_bao.gui_chu(_CAU_MAU[den["mau"]], the="tuan-nay", root=root)
    if ok:
        st["den"] = den["mau"]
        _ghi(root, st)
        viec.append(f"đèn {truoc} -> {den['mau']}")


_TIN_SU_CO = {
    "may-hong": (
        "Máy văn phòng không liên lạc được hơn 30 phút (Claude Desktop hoặc Trực ban không chạy): "
        "đèn của chủ shop đang đỏ và ghi là đã báo người cài đặt. Cần kiểm máy ngay."
    ),
    "canh-bao": (
        "Facebook đang cảnh báo tài khoản Trang nên đăng bài đang nghỉ: đèn của chủ shop đang đỏ và ghi là đã báo "
        "người cài đặt. Cần mở Business Suite xem cảnh báo."
    ),
}


def _ly_do_den_do(root: Path, conn: sqlite3.Connection, now: datetime) -> str | None:
    """Lý do đèn đỏ mà câu trên đèn hứa "đã báo người cài đặt": "canh-bao", "may-hong", hoặc None (kể cả khi chủ tạm dừng)."""
    if so_duyet.paused(conn)[0]:
        return None
    if den_trang_thai._canh_bao_facebook_con_han(root, now):
        return "canh-bao"
    if den_trang_thai._may_hong(conn):
        return "may-hong"
    return None


def _gac_su_co(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Đèn đỏ vì máy hỏng hay Facebook cảnh báo: báo người cài đặt MỘT lần mỗi đợt đỏ (mỗi lý do).

    Đợt ghi ở khoá "su_co" của vong-tuan.json: {lý do: giờ bắt đầu, "" khi đã hết}. Đọc lại tệp, gửi và ghi trong cùng
    khoá tệp, nên hai lần gac chạy chồng cũng chỉ một tin.
    """
    ly_do = _ly_do_den_do(root, conn, now)
    with _khoa(root):
        moi = _doc(root)
        m = _muc(moi, "su_co")
        doi = False
        for loai in _TIN_SU_CO:
            if loai != ly_do and m.get(loai):
                m[loai] = ""  # hết đợt: lần đỏ sau báo lại
                doi = True
        if ly_do is not None and not m.get(ly_do):
            text = _TIN_SU_CO[ly_do]
            if ly_do == "canh-bao":
                chi_tiet = dang_bai_cong_cu.canh_bao_con_han(root, now)
                text += f" {chi_tiet}" if chi_tiet else ""
            if thong_bao.gui_nguoi_cai_dat(text):
                m[ly_do] = now.isoformat()
                doi = True
                viec.append(f"báo người cài đặt đèn đỏ ({ly_do})")
        if doi:
            # `st` của gac không đổi khoá "su_co" nên các lần `_ghi(root, st)` sau không ghi đè phần này.
            _ghi(root, moi)


_TIN_WORKFLOW = {
    "mat_ket_noi": "ALL1 WorkFlow không phục vụ hai lần kiểm liền ({chi_tiet}). Watchdog đang mở lại; cần xem máy nếu còn.",
    "can_dang_nhap": (
        "ALL1 WorkFlow báo Google Flow chưa đăng nhập. Cần chủ shop đăng nhập lại qua điều khiển từ xa "
        "(chủ shop tự gõ mật khẩu)."
    ),
    "chua_cai": (
        "Công ty đã khai video_flow nhưng máy không có máy chủ MCP tta-videoflow. "
        "Cần cài lại gói MCP của TTA rồi chạy cai-dat.ps1 -Phan videoflow."
    ),
}


def _gac_workflow(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Kiểm ALL1 WorkFlow mỗi lần gac; báo người cài đặt MỘT lần mỗi đợt (khoá "su_co_workflow", như `_gac_su_co`)."""
    if all1_workflow.cau_hinh_cong_ty(root) is None:
        return
    kq = all1_workflow.trang_thai()
    lan = all1_workflow.ghi_lan_kiem(root, kq, now)
    loai = all1_workflow.trang_thai_cho_den(root)
    if loai is None and lan.get("trang_thai") == "chua_cai":
        loai = "chua_cai"
    with _khoa(root):
        moi = _doc(root)
        m = _muc(moi, "su_co_workflow")
        doi = False
        for k in _TIN_WORKFLOW:
            if k != loai and m.get(k):
                m[k] = ""  # hết đợt: lần sau báo lại
                doi = True
        if loai is not None and not m.get(loai):
            text = _TIN_WORKFLOW[loai].format(chi_tiet=lan.get("chi_tiet") or "không rõ")
            if thong_bao.gui_nguoi_cai_dat(text):
                m[loai] = now.isoformat()
                doi = True
                viec.append(f"báo người cài đặt ALL1 WorkFlow ({loai})")
        if doi:
            _ghi(root, moi)


def _gui_lai_roi_bao(
    root: Path, st: dict[str, Any], khoa: str, gui_lai, bao_text: str, viec: list[str]
) -> None:
    """Lần đầu thiếu: gửi lại lệnh. Lần sau vẫn thiếu: báo người cài đặt một lần."""
    m = _muc(_muc(st, "gac"), khoa)
    if not m.get("gui_lai"):
        gui_lai()
        m["gui_lai"] = True
        viec.append(f"gửi lại {khoa}")
    elif not m.get("da_bao"):
        thong_bao.gui_nguoi_cai_dat(bao_text)
        m["da_bao"] = True
        viec.append(f"báo người cài đặt {khoa}")
    else:
        return
    _ghi(root, st)


def _gac_buoc_tuan(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    thu_hai = monday_of(now.date())
    sau = thu_hai + timedelta(days=7)
    t = lambda d, h, m=0: datetime(d.year, d.month, d.day, h, m, tzinfo=VN_TZ)  # noqa: E731
    thu_sau = thu_hai + timedelta(days=4)
    chu_nhat = thu_hai + timedelta(days=6)
    # lap-ke-hoach: trước 12:00 thứ Sáu phải có lô tuần sau (lô chỉ có bài lẻ thì chưa phải kế hoạch).
    co_bai = so_bai_ke_hoach(root, sau)
    mau = tuan_mau(root)
    can = len(mau)
    cho_chot = cho_chot_nhip(root, sau)
    if cho_chot and now >= t(thu_sau, 12):
        _bao_mot_lan(
            root, st, "bao_cho_chot_nhip", sau.isoformat(),
            f"Tuần {sau.isoformat()} chưa lập kế hoạch bài vì chủ chưa chốt nhịp đăng (cho_chot_tu trong {TEP_LICH_DANG}).",
        )
    if now >= t(thu_sau, 12) and co_bai < can and not cho_chot:
        def gui_lai_ke_hoach() -> None:
            text = _text_lap_ke_hoach(sau, _bai_le_cua(root, sau), mau)
            if co_bai:
                text += f"\nLô hiện mới có {co_bai}/{can} bài: giữ nguyên các bài đã có, thêm cho đủ {can} bài."
            _xep(conn, text, "ceo", "lap-ke-hoach")

        _gui_lai_roi_bao(
            root, st, f"lap-ke-hoach:{sau.isoformat()}",
            gui_lai_ke_hoach,
            f"Bước lập kế hoạch tuần {sau.isoformat()} quá hạn 12:00 thứ Sáu mà lô mới có {co_bai}/{can} bài "
            f"trong {_lo_bai_rel(sau)}; đã gửi lại lệnh một lần.",
            viec,
        )
    # gui-lo: trước 17:30 Chủ nhật phải gửi lô cho chủ.
    if now >= t(chu_nhat, 17, 30) and sau.isoformat() not in _ds(st, "gui_lo") and (co_bai or not cho_chot):
        _gui_lai_roi_bao(
            root, st, f"gui-lo:{sau.isoformat()}",
            lambda: _gui_lo(root, conn, now, st),
            f"Lô bài tuần {sau.isoformat()} chưa gửi được cho chủ shop sau 17:30 Chủ nhật; đã chạy lại bước gửi lô một lần.",
            viec,
        )
    # kiem-da-len buổi sáng: trong 2 giờ phải có dòng da_len cho bài đã tới giờ đăng.
    khoa = f"{now.date().isoformat()}:sang"
    m = _muc(st, "kiem").get(khoa)
    if isinstance(m, dict):
        try:
            luc = _gio_vn(datetime.fromisoformat(str(m["luc"])))
        except (KeyError, ValueError):
            return
        if now >= luc + timedelta(hours=KIEM_CHO_GIO):
            cho = _kiem_cho(root, conn, now, luc)
            if cho:
                ma = ", ".join(c["ma_bai"] for c in cho)

                def gui_lai() -> None:
                    _xep(conn, _text_kiem_da_len(cho), "dang-bai", "kiem-da-len")

                _gui_lai_roi_bao(
                    root, st, f"kiem-da-len:{khoa}", gui_lai,
                    f"Kiểm đã lên buổi sáng không có kết quả sau 2 giờ cho bài: {ma}; đã gửi lại lệnh một lần.", viec,
                )


def _gac_bai_ket(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    da = _ds(st, "bao_bai")
    for k in so_duyet.bai_ket(conn, now):
        khoa = f"{k['ma_bai']}|{k['ma_bam']}|{k['trang_thai']}"
        if khoa in da:
            continue
        nhan = "đang giữ chỗ quá 30 phút" if k["trang_thai"] == "dang_hen" else "có dòng lỗi mới nhất"
        if thong_bao.gui_nguoi_cai_dat(
            f"Bài {k['ma_bai']} {nhan} trong sổ đăng bài (trạng thái {k['trang_thai']}, lúc {k['luc']}): "
            "có thể chưa hẹn giờ được, cần mở Đã lên lịch kiểm rồi chốt tay."
        ):
            da.append(khoa)
            viec.append(f"báo bài kẹt {k['ma_bai']}")
            _ghi(root, st)


GO_CHO_PHUT = 60  # chủ bảo gỡ mà chừng này phút bài còn trong lịch: giao Đăng bài lại một lần


def _gac_thay_bai(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Bài chủ đã đồng ý bị bài cũ cùng giờ chặn, chủ chưa bảo gỡ bài cũ: báo CEO một lần. Vòng hẹn giờ chỉ lặng lẽ bỏ qua
    bài đó (all1 24/12/2026)."""
    from .go_lich import buoc_tiep_ket_gio

    if so_duyet.paused(conn)[0]:
        return
    da = _ds(st, "bao_thay_bai")
    for k in so_duyet.bai_ket_gio(conn, root, now):
        khoa = f"{k.moi.ma_bai}|{k.cu.ma_bai}"
        ket = None if k.dang_go or khoa in da else buoc_tiep_ket_gio(conn, root, k.moi, now)
        if ket is None or now - _luc_duyet(conn, k.moi.ma_bai, now) < timedelta(minutes=CACH_DUYET_PHUT):
            continue
        _xep(
            conn,
            f"Bài {k.moi.ma_bai} ({gio_bang_chu(k.moi.gio_dang)}) chủ đã đồng ý mà chưa hẹn giờ được. {ket[0]}\n{ket[1]}\n"
            "Lượt này không có lời chủ thì hỏi chủ trước, chủ trả lời mới ghi_lenh_chu.",
            "ceo", "thay-bai",
        )
        da.append(khoa)
        _ghi(root, st)
        viec.append(f"báo CEO bài {k.moi.ma_bai} bị {k.cu.ma_bai} giữ giờ")


def _luc_duyet(conn: sqlite3.Connection, ma_bai: str, now: datetime) -> datetime:
    """Lúc chủ quyết gần nhất với bài; không đọc được thì coi như vừa xong."""
    r = conn.execute("SELECT luc FROM owner_approvals WHERE ma_bai = ? ORDER BY id DESC LIMIT 1", (ma_bai,)).fetchone()
    try:
        return _gio_vn(datetime.fromisoformat(str(r[0])))
    except (TypeError, ValueError):
        return now


def _gac_go_cham(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Chủ đã bảo gỡ mà bài vẫn trong lịch: để vậy thì bài lên đúng giờ, trái ý chủ. Giao lại một lần, rồi báo người cài đặt."""
    from . import go_lich

    if so_duyet.paused(conn)[0] or dang_bai_cong_cu.canh_bao_con_han(root, now):
        return  # tạm dừng có đường gỡ riêng; Facebook đang cảnh báo thì Đăng bài không được bấm gì
    for b in so_duyet.bai_dang_hen(conn, root, now):
        ma_bam = so_duyet.ban_duyet_moi_nhat(conn, b.ma_bai)
        if ma_bam is None or so_duyet.quyet_moi_nhat(conn, b.ma_bai) != "bo":
            continue
        luc = _luc_duyet(conn, b.ma_bai, now)
        khoa = f"go-khoi-lich:{b.ma_bai}|{luc.isoformat()}"
        gui_luc = _muc(_muc(st, "gac"), khoa).get("luc")
        if now - (_gio_vn(datetime.fromisoformat(gui_luc)) if gui_luc else luc) < timedelta(minutes=GO_CHO_PHUT):
            continue
        _muc(_muc(st, "gac"), khoa)["luc"] = now.isoformat()
        _gui_lai_roi_bao(
            root, st, khoa, lambda b=b, m=ma_bam: go_lich.giao_dang_bai(conn, b, m),
            f"Chủ đã bảo gỡ bài {b.ma_bai} ({gio_bang_chu(b.gio_dang)}) khỏi lịch Facebook, đã giao Đăng bài hai lần mà sổ vẫn "
            "ghi đang hẹn. Cần mở Business Suite chuyển bài về bản nháp trước giờ đăng, rồi chạy "
            f"\"ai-office dang-bai chot {b.ma_bai} --go-khoi-lich\".",
            viec,
        )


def _gac_hen_gio_sang(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """docs/27: từ 09:00, bài hôm nay đã duyệt mà chưa được hẹn (không có dòng chặn) thì chạy lại hen-gio một lần, rồi báo."""
    if now < now.replace(hour=GIO_KIEM_HEN, minute=0, second=0, microsecond=0):
        return
    thieu: list[str] = []
    cac_bai = so_duyet.bai_hai_tuan(root, now)
    da_co = _gio_da_co_bai(conn, cac_bai)
    for b in cac_bai:
        if _gio_vn(b.gio_dang).date() != now.date() or da_co.get(_gio_vn(b.gio_dang), b.ma_bai) != b.ma_bai:
            continue
        if so_duyet.trang_thai_bai(conn, b.ma_bai, content_hash(root, b)) != "dong_y":
            continue
        if so_duyet.bai_bi_chan(conn, b.ma_bai) is None:
            thieu.append(b.ma_bai)
    if not thieu:
        return

    def gui_lai() -> None:
        with _khoa(root):
            _hen_gio(root, conn, now, _doc(root), ep=True)

    _gui_lai_roi_bao(
        root, st, f"hen-gio:{now.date().isoformat()}", gui_lai,
        "Quá 09:00 mà bài đã duyệt hôm nay chưa được hẹn giờ: " + ", ".join(thieu) + "; đã chạy lại bước hẹn giờ một lần.",
        viec,
    )


@contextlib.contextmanager
def _mo_ops(root: Path, conn: sqlite3.Connection):
    """Bộ máy phiếu trên CSDL của công ty: người gác chỉ có kết nối sqlite thô, còn mở lại phiếu và đánh thức cần `ops`."""
    from .memory_store import OfficeMemoryStore
    from .office_ops import OfficeOperationsEngine

    store = OfficeMemoryStore(db_path=Path(root) / ".memory" / "office_brain.db", office_root=Path(root), enable_neural=False)
    try:
        yield OfficeOperationsEngine(store)
    finally:
        store.close()


def _luc_utc(s: Any) -> datetime | None:
    try:
        t = datetime.fromisoformat(str(s or "").replace("Z", "+00:00"))
    except ValueError:
        return None
    return t if t.tzinfo is not None else t.replace(tzinfo=timezone.utc)


def _gac_ket_tam_thoi(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Phiếu Kẹt với lý do `TAM_THOI:` (lỗi mạng, dịch vụ ngoài: đã tự thử lại vẫn lỗi) quá 30 phút: tự mở lại một lần
    (tác giả `he_thong`) và đánh thức người làm. Tối đa 3 lần mỗi phiếu, đếm ở `st["ket_tam_thoi"]`; quá 3 lần thì chuyển
    CEO (`co_viec_ket`) một lần cho mỗi lần Kẹt. Không đụng Kẹt khác loại hay Kẹt do chủ đặt."""
    from . import cong_cu_phieu
    from .can_chu import TAC_GIA_CHU, la_tam_thoi

    try:
        rows = conn.execute("SELECT task_code, blocked_reason FROM office_tasks WHERE status = 'blocked'").fetchall()
    except sqlite3.Error:
        return  # công ty chưa có bảng phiếu
    moc = now.astimezone(timezone.utc) - timedelta(minutes=KET_TAM_THOI_PHUT)
    den_han: list[tuple[str, str]] = []
    for r in rows:
        if not la_tam_thoi(r[1]):
            continue
        ma = str(r[0])
        hd = conn.execute(
            "SELECT tac_gia, tao_luc FROM phieu_hoat_dong WHERE ma_phieu = ? AND den = 'blocked' ORDER BY id DESC LIMIT 1",
            (ma,),
        ).fetchone()
        if hd is None or str(hd[0] or "").strip().lower() in TAC_GIA_CHU:
            continue
        luc = _luc_utc(hd[1])
        if luc is None or luc > moc:
            continue
        den_han.append((ma, str(hd[1])))
    if not den_han:
        return
    dem = _muc(st, "ket_tam_thoi")
    with _mo_ops(root, conn) as ops:
        for ma, luc in den_han:
            m = dem.get(ma) if isinstance(dem.get(ma), dict) else {}
            lan = int(m.get("lan") or 0)
            if lan < TOI_DA_TU_MO_KET:
                if cong_cu_phieu.tu_mo_ket_tam_thoi(ops, ma, lan=lan + 1, toi_da=TOI_DA_TU_MO_KET):
                    dem[ma] = {**m, "lan": lan + 1, "luc": luc}
                    viec.append(f"tự mở lại phiếu {ma} Kẹt tạm thời (lần {lan + 1}/{TOI_DA_TU_MO_KET})")
                    _ghi(root, st)
            elif m.get("bao_ceo") != luc:
                if cong_cu_phieu.bao_ceo_ket_tam_thoi(ops, ma, so_lan=lan):
                    dem[ma] = {**m, "bao_ceo": luc}
                    viec.append(f"chuyển CEO phiếu {ma}: Kẹt tạm thời đã tự thử lại {lan} lần")
                    _ghi(root, st)


PHIEU_DUNG_YEN_GIO = 24  # phiếu đang làm, bị trả về hay chờ chấm mà chừng này giờ không ai ghi gì
PHIEU_CHO_VAN_HANH_GIO = 72
NHAC_DUNG_YEN_TOI_DA = 2  # nhắc người giữ phiếu chừng này lần (mỗi lần cách một ngày) rồi chuyển CEO


def _han_vn(s: Any) -> datetime | None:
    """Hạn phiếu dạng "2026-12-13 18:00" hay "2026-12-13" (hết ngày), giờ Việt Nam; "24h" và chữ khác thì None."""
    chu = str(s or "").strip()
    try:
        t = datetime.fromisoformat(chu)
    except ValueError:
        return None
    if len(chu) <= 10:
        t = t.replace(hour=23, minute=59)
    return _gio_vn(t)


def _gac_phieu_dung_yen(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Phiếu đứng yên: vai làm xong mà quên nộp, hay đang chờ mà không ghi chờ gì, thì phiếu nằm ở "Đang làm" mãi (all1
    12/12/2026: 261210-10b hẹn giờ xong từ 10/12 vẫn mở). Quá hạn im lặng thì đánh thức người giữ phiếu (người chấm nếu
    phiếu chờ chấm), mỗi ngày tối đa một lần; nhắc đủ số lần vẫn im thì chuyển CEO một lần.

    "Có động tĩnh" là đổi trạng thái, nộp, chấm hay bình luận; lượt chạy không tính (bị đánh thức rồi dừng không phải là
    trả lời), câu "Chưa ai nhận" hệ thống tự ghi khi nhắc cũng không (tính thì lần nhắc nào cũng đếm lại từ đầu). Không nhắc phiếu chưa tới hạn, phiếu còn việc con đang mở, vai đang tạm dừng."""
    from . import hang_viec

    cho = ", ".join("?" for _ in hang_viec.TRANG_THAI_CO_THE_DUNG_YEN)
    try:
        rows = conn.execute(
            f"""SELECT t.task_code, t.title, t.status, t.assignee_slug, t.reviewer_slug, t.deadline_str,
                   MAX(t.created_at,
                       COALESCE((SELECT MAX(h.tao_luc) FROM phieu_hoat_dong h
                                  WHERE h.ma_phieu = t.task_code AND h.loai NOT IN ('luot_chay', 'chua_ai_nhan')), ''),
                       COALESCE((SELECT MAX(b.tao_luc) FROM phieu_binh_luan b
                                  WHERE b.ma_phieu = t.task_code AND b.tac_gia_loai <> 'he_thong'), ''))
                FROM office_tasks t
               WHERE t.status IN ({cho})
                 AND NOT EXISTS (SELECT 1 FROM office_tasks c WHERE c.parent_task_code = t.task_code
                                 AND c.status NOT IN ('done', 'cancelled'))""",
            hang_viec.TRANG_THAI_CO_THE_DUNG_YEN,
        ).fetchall()
    except sqlite3.Error:
        return  # công ty chưa có bảng phiếu
    dem = _muc(st, "phieu_dung_yen")
    mo = {str(r[0]) for r in rows}
    for cu in [k for k in dem if k not in mo]:
        dem.pop(cu, None)  # phiếu đã xong, huỷ hay chuyển bước: quên đi
    can_nhac = []
    for ma, ten, tt, nguoi_lam, nguoi_cham, han, cuoi in rows:
        luc, den_han = _luc_utc(cuoi), _han_vn(han)
        gio = PHIEU_CHO_VAN_HANH_GIO if tt == "awaiting_ops" else PHIEU_DUNG_YEN_GIO
        if luc is None or now - luc < timedelta(hours=gio) or (den_han is not None and den_han > now):
            continue
        m = dem.get(ma) if isinstance(dem.get(ma), dict) and dem[ma].get("moc") == cuoi else {"moc": cuoi, "lan": 0}
        truoc = _luc_utc(m.get("luc"))
        if truoc is not None and now - truoc < timedelta(hours=PHIEU_DUNG_YEN_GIO):
            continue
        vai = str((nguoi_cham if tt == "review" else nguoi_lam) or "")
        if m.get("bao_ceo") or not vai or hang_viec.dang_tam_dung(conn, vai):
            continue
        can_nhac.append((str(ma), str(ten or ""), vai, int((now - luc).total_seconds() // 3600), m))
    if not can_nhac:
        return
    with _mo_ops(root, conn) as ops:
        for ma, ten, vai, gio_im, m in can_nhac:
            sang_ceo = m["lan"] >= NHAC_DUNG_YEN_TOI_DA
            if sang_ceo:
                loi = (
                    f"Phiếu {ma} \"{ten[:120]}\" (vai {vai}) đứng yên {gio_im} giờ, đã nhắc {m['lan']} lần không ai trả lời. "
                    "Đọc phiếu rồi quyết: giao lại, huỷ, hoặc báo người cài đặt nếu đoạn chat của vai đó không chạy."
                )
            else:
                loi = (
                    f"Phiếu {ma} \"{ten[:120]}\" đứng yên {gio_im} giờ, không ai ghi gì. Đọc lại phiếu rồi chọn đúng một cách: "
                    "việc đã xong thì nộp kết quả hoặc chấm ngay; còn làm thì làm tiếp; đang chờ ai hay chờ tới ngày nào thì "
                    "bình luận rõ chờ gì, tới khi nào (chờ quá một ngày thì báo Kẹt kèm lý do); không cần nữa thì bình luận xin CEO huỷ."
                )
            hang_viec.danh_thuc(ops, hang_viec.TRUC_BAN_ROLE if sang_ceo else vai, ly_do="phieu_dung_yen", ma_phieu=ma, noi_dung=loi)
            dem[ma] = {**m, "lan": m["lan"] + (0 if sang_ceo else 1), "luc": now.isoformat(), "bao_ceo": sang_ceo}
            viec.append(f"phiếu {ma} đứng yên {gio_im} giờ: " + ("chuyển CEO" if sang_ceo else f"nhắc {vai}"))
            _ghi(root, st)


def _bao_loi_gac(root: Path, st: dict[str, Any], now: datetime, ten: str, exc: BaseException) -> None:
    khoa = f"gac/{ten}:{now.date().isoformat()}"
    try:
        _bao_mot_lan(root, st, "bao_loi", khoa, f"Bước gac, phần {ten} lỗi: {exc.__class__.__name__}")
    except Exception:  # noqa: BLE001
        pass


GIO_SAO_LUU_CU = 36  # sao lưu đêm chạy 03:00: quá 36 giờ không có bản mới là đã lỡ ít nhất một đêm


def tin_sao_luu_hong(root: Path, conn: sqlite3.Connection, now: datetime) -> str | None:
    """Câu báo người cài đặt khi sao lưu GitHub đã gắn mà lỗi hoặc quá lâu chưa có bản mới; None khi ổn.

    Chưa gắn kho thì không báo (danh sách thiết lập lúc cài lo việc đó). Lỗi một phần (`partial_warning`) cũng báo:
    phần hỏng thường là gói đầy đủ có `office_brain.db`, thứ cứu hộ cần nhất.
    """
    from .company_backup import resolve_company_identity
    from .workspace_manager import load_company_secrets

    ident = resolve_company_identity(root)
    sec = load_company_secrets(ident["company_slug"])
    if not sec.get("AI_OFFICE_GITHUB_REPO", "").strip() or not sec.get("AI_OFFICE_GITHUB_TOKEN", "").strip():
        return None
    try:
        row = conn.execute(
            "SELECT last_status, last_synced_at, last_error FROM github_sync_state WHERE company_slug = ?",
            (ident["company_slug"],),
        ).fetchone()
    except sqlite3.OperationalError:  # chưa đẩy lần nào: bảng chưa có
        return None
    if row is None:
        return None
    trang_thai, luc, loi = str(row[0] or ""), str(row[1] or ""), str(row[2] or "")
    ten = ident.get("display_name") or ident["company_slug"]
    huong = "Vào Cài đặt, thẻ Sao lưu, kiểm mã kết nối GitHub rồi bấm Sao lưu lên GitHub ngay."
    if trang_thai in ("failed", "partial_warning"):
        chi_tiet = f": {loi}" if loi else ""
        moc = f" Bản đầy đủ gần nhất: {luc[:16].replace('T', ' ')} (UTC)." if luc else ""
        return f"Sao lưu GitHub của {ten} lỗi{chi_tiet}.{moc} {huong}"
    if luc:
        try:
            cuoi = datetime.fromisoformat(luc.replace("Z", "+00:00"))
        except ValueError:
            return None
        if cuoi.tzinfo is None:
            cuoi = cuoi.replace(tzinfo=timezone.utc)
        if now - cuoi > timedelta(hours=GIO_SAO_LUU_CU):
            return f"Sao lưu GitHub của {ten} đã hơn {GIO_SAO_LUU_CU} giờ không có bản mới (lần cuối {luc[:16].replace('T', ' ')} UTC). {huong}"
    return None


def _gac_sao_luu(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Sao lưu GitHub hỏng: báo người cài đặt một lần mỗi ngày."""
    text = tin_sao_luu_hong(root, conn, now)
    if text is None:
        return
    khoa = _gio_vn(now).date().isoformat()
    if khoa in _ds(st, "bao_sao_luu"):
        return
    _bao_mot_lan(root, st, "bao_sao_luu", khoa, text)
    if khoa in _ds(st, "bao_sao_luu"):
        viec.append("báo người cài đặt sao lưu GitHub hỏng")


GIO_BAO_THIEU_SO_LIEU = 12  # đến trưa mà chưa có tệp số liệu hôm nay (đã xếp lệnh) thì báo người cài đặt


def _gac_noi_chuoi(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any], viec: list[str]) -> None:
    """Nối chuỗi theo kết quả, không theo giờ đoán trước (báo cáo nhịp quy trình 12/12/2026).

    Thứ Năm: Social có tệp số liệu và bình luận thì gọi Leader rút phễu ngay; có bản phễu thì gọi CEO lập kế hoạch tuần
    sau ngay. Tác vụ 15:00 thứ Năm và 07:00 thứ Sáu giữ làm lượt dự phòng. Mọi ngày: đến trưa vẫn chưa có tệp số liệu
    thì báo người cài đặt một lần.
    """
    hom_nay = now.date()
    if now.weekday() == THU_NAM and now.hour >= GIO_SO_LIEU_SOM:
        if _co_tep(tep_so_lieu(root, hom_nay)) and _co_tep(tep_binh_luan(root, hom_nay), 50):
            if _pheu_tu_khoa(root, conn, now, st)["da_gui"]:
                viec.append("nối chuỗi: gọi Leader rút phễu và từ khoá")
        if _co_tep(tep_pheu(root, hom_nay)):
            if _lap_ke_hoach(root, conn, now, st)["da_gui"]:
                viec.append("nối chuỗi: gọi CEO lập kế hoạch tuần sau")
    if (
        now.hour >= GIO_BAO_THIEU_SO_LIEU
        and _muc(st, "ngay").get("so-lieu-kenh") == hom_nay.isoformat()
        and not _co_tep(tep_so_lieu(root, hom_nay))
    ):
        _bao_mot_lan(
            root, st, "bao_thieu_so_lieu", hom_nay.isoformat(),
            f"Đến {GIO_BAO_THIEU_SO_LIEU}:00 vẫn chưa có tệp số liệu Fanpage hôm nay (dau-vao/{hom_nay.isoformat()}-so-lieu-"
            "fanpage.md) dù đã gọi vai Social. Xem đoạn chat Social và kết nối ALL1 Chat MCP.",
        )


def chua_khoi_tao(conn: sqlite3.Connection) -> bool:
    """Chủ chưa duyệt hồ sơ và đội hình (bước 2 của tiến độ khởi tạo), cũng chưa từng bấm duyệt gì trong sổ duyệt.

    Công ty mới tạo có đoạn chat là lịch chung của máy đã giao việc cho nó: 23/12/2026 công ty "test" chưa phỏng vấn mà
    09:00 đã có phiếu thu số liệu Fanpage chờ chủ duyệt. Công ty cũ dùng từ trước khi có phỏng vấn thì đã có dòng trong sổ
    duyệt, nên lịch vẫn chạy."""
    try:
        buoc = conn.execute("SELECT status FROM onboarding_steps WHERE step_number = 2").fetchone()
        if buoc is None or str(buoc[0]) == "done":
            return False
        return conn.execute("SELECT 1 FROM owner_approvals LIMIT 1").fetchone() is None
    except sqlite3.Error:
        return False  # kho cũ chưa có bảng: chạy như trước nay


def _gac(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    viec: list[str] = []
    loi: list[str] = []
    nghi = GAC_GIAO_VIEC if chua_khoi_tao(conn) else frozenset()
    for ten, ham in (
        ("workflow", _gac_workflow),
        ("den", _gac_den),
        ("su-co", _gac_su_co),
        ("buoc-tuan", _gac_buoc_tuan),
        ("hen-gio-sang", _gac_hen_gio_sang),
        ("bai-ket", _gac_bai_ket),
        ("thay-bai", _gac_thay_bai),
        ("go-cham", _gac_go_cham),
        ("ket-tam-thoi", _gac_ket_tam_thoi),
        ("phieu-dung-yen", _gac_phieu_dung_yen),
        ("sao-luu", _gac_sao_luu),
        ("noi-chuoi", _gac_noi_chuoi),
    ):
        if ten in nghi:
            continue
        try:
            ham(root, conn, now, st, viec)
        except Exception as exc:  # noqa: BLE001 - một phần hỏng không được làm các phần còn lại im lặng
            loi.append(f"{ten}: {exc.__class__.__name__}")
            _bao_loi_gac(root, st, now, ten, exc)
    ly_do = "; ".join(viec + [f"lỗi {x}" for x in loi]) or "không có gì cần báo"
    return _kq("gac", bool(viec), ly_do, viec=viec, loi=loi)


def bao_loi_buoc(root: Path, buoc: str, now: datetime, exc: BaseException) -> None:
    """Bước vòng tuần ném lỗi: báo người cài đặt một lần mỗi bước mỗi ngày."""
    try:
        with _khoa(root):
            st = _doc(root)
            _bao_mot_lan(root, st, "bao_loi", f"{buoc}:{_gio_vn(now).date().isoformat()}", f"Bước {buoc} lỗi: {exc.__class__.__name__}")
    except Exception:  # noqa: BLE001
        pass


def _tin_khach(root: Path, conn: sqlite3.Connection, now: datetime, _st: dict[str, Any]) -> dict[str, Any]:
    """Xếp lời "kiểm tin khách" cho vai Sale (ALL1 Chat), xem `tin_khach`."""
    from .tin_khach import chay_buoc

    return chay_buoc(root, conn, now)


THU_NAM = 3  # datetime.weekday(): thứ Năm, ngày đọc bình luận, rút phễu và lập kế hoạch tuần sau
GIO_SO_LIEU_SOM = 6  # thu số mỗi sáng từ 06:00 (tác vụ 06:00; 09:00 và 21:30 là lượt bù khi chưa có tệp)
SO_BAI_KE_HOACH = len(TUAN_MAU)  # mặc định khi công ty chưa có cau-hinh/lich-dang.json (xem `tuan_mau`)


def tep_so_lieu(root: Path, ngay: date) -> Path:
    return Path(root) / "dau-vao" / f"{ngay.isoformat()}-so-lieu-fanpage.md"


def tep_binh_luan(root: Path, ngay: date) -> Path:
    return Path(root) / "dau-vao" / f"{ngay.isoformat()}-binh-luan-fanpage.md"


def tep_pheu(root: Path, ngay: date) -> Path:
    return Path(root) / "campaigns" / "pheu-tu-khoa" / f"{ngay.isoformat()}.md"


def _co_tep(p: Path, toi_thieu: int = 200) -> bool:
    """Tệp kết quả hợp lệ: có thật và không rỗng (một dòng lỗi ngắn chưa tính là xong)."""
    try:
        return p.is_file() and p.stat().st_size >= toi_thieu
    except OSError:
        return False


def _text_so_lieu_kenh(now: datetime) -> str:
    ngay = now.date().isoformat()
    chung = (
        "Kéo lại số của mọi bài đăng trong 7 ngày gần nhất (Meta về số trễ tới 4 ngày, số cũ còn đổi), ghi tuổi bài (giờ từ "
        "lúc đăng) và đánh dấu bài đã qua mốc 24 giờ, 72 giờ, 7 ngày; dùng lượt xem, bỏ cột reach (Meta đang bỏ chỉ số này). "
    )
    if now.weekday() == THU_NAM:
        return (
            f"Vai Social, bước so-lieu-kenh (thứ Năm, bản đầy đủ): làm skill thu-so-lieu-fanpage đủ ba phần cho ngày {ngay}. "
            "1) Số liệu từng bài qua ALL1 Chat MCP (đồng bộ rồi đọc); không gọi được MCP thì đọc Meta Business Suite bằng Claude "
            f"in Chrome, chỉ đọc. {chung}2) Đọc hết bình luận các bài đăng trong 14 ngày qua bằng Claude in Chrome, chỉ đọc, che "
            f"tên người bình luận. Ghi dau-vao/{ngay}-so-lieu-fanpage.md và dau-vao/{ngay}-binh-luan-fanpage.md. 3) Chạy tiếp "
            "skill bao-cao-kenh và phan-loai-binh-luan cho 7 ngày qua. Xong hai tệp là vai Leader được gọi rút phễu ngay "
            "(hạn 12:00). Trang hiện cảnh báo của Facebook thì dừng mọi thao tác Chrome, không thử lại."
        )
    return (
        f"Vai Social, bước so-lieu-kenh (buổi sáng, bản ngắn): làm phần số liệu của skill thu-so-lieu-fanpage cho ngày {ngay}, "
        f"chỉ qua ALL1 Chat MCP (đồng bộ rồi đọc). {chung}Bài nào lệch hẳn so với trung vị (gấp đôi, hay dưới một nửa) thì "
        "ghi một dòng \"Bất thường\" ở đầu tệp. Không gọi được MCP thì ghi lỗi vào tệp rồi dừng, không mở Chrome: Chrome chỉ "
        f"dùng ngày thứ Năm. Ghi dau-vao/{ngay}-so-lieu-fanpage.md."
    )


def _text_pheu_tu_khoa(now: datetime) -> str:
    ngay = now.date().isoformat()
    dau_thang = now.day <= 7
    return (
        f"Vai Leader, bước pheu-tu-khoa: làm skill pheu-va-tu-khoa cho 14 ngày tới ngày {ngay}. Đọc các tệp "
        "dau-vao/*-so-lieu-fanpage.md và dau-vao/*-binh-luan-fanpage.md của 14 ngày qua, báo cáo kênh, bản phân loại bình "
        "luận mới nhất của Social, và tin nhắn khách của vai Sale nếu có (dau-vao/*-tin-khach*.md hay ghi chú hội thoại; đáy "
        "phễu nằm ở tin nhắn). So từng bài với trung vị của chính Trang, kết luận theo nhóm bài chứ không theo một bài; chưa "
        "có bài nào gấp đôi trung vị thì ghi \"chưa có bài thắng\", không ép chọn. Từ khoá chỉ lên danh sách chính thức khi "
        f"có ít nhất 3 người dùng ở 2 bài trở lên; còn lại là ứng viên. Ghi campaigns/pheu-tu-khoa/{ngay}.md. Xong tệp là vai "
        "CEO được gọi lập kế hoạch tuần sau ngay. Tệp của Social hôm nay chưa có thì dùng tệp gần nhất và ghi rõ ngày."
        + (
            " Hôm nay là thứ Năm đầu tháng: thêm phần \"Rà 28 ngày\" (từ khoá chính thức, giờ đăng tốt, định dạng thắng/thua, "
            "đề xuất sửa wiki; đổi tuyến nội dung thì chờ chủ đồng ý)."
            if dau_thang
            else ""
        )
    )


def _xep_lich(root: Path, conn: sqlite3.Connection, vai: str, text: str) -> tuple[int | None, str]:
    """Đánh thức thẳng một vai (lý do `lich_tu_chay`), không qua CEO; vai tắt hay không có thì (None, lý do)."""
    from . import hang_viec

    with _mo_ops(root, conn) as ops:
        hang_viec.ensure_hang_viec_schema(ops.conn)
        kq = hang_viec.danh_thuc(ops, vai, ly_do="lich_tu_chay", noi_dung=text)
    if kq.get("duong") == "bo":
        return None, f"vai {vai} đang tắt hoặc chưa có"
    return int(kq["id"]), ""


def _xong_so_lieu(root: Path, now: datetime) -> bool:
    hom_nay = now.date()
    if not _co_tep(tep_so_lieu(root, hom_nay)):
        return False
    return now.weekday() != THU_NAM or _co_tep(tep_binh_luan(root, hom_nay), 50)


def _so_lieu_kenh(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    """Social thu số liệu Fanpage mỗi sáng từ 06:00, cả cuối tuần; thứ Năm bản đầy đủ có đọc bình luận.

    Một ngày xong khi có tệp số liệu (thứ Năm: cả tệp bình luận); các lượt 09:00 và 21:30 chỉ xếp bù khi còn thiếu.
    """
    if now.hour < GIO_SO_LIEU_SOM:
        return _kq("so-lieu-kenh", False, f"xếp từ {GIO_SO_LIEU_SOM:02d}:00")
    from .nhieu_cong_ty import thieu_trang_rieng

    if thieu_trang_rieng(root):  # chưa có Trang riêng mà đi thu thì chỉ thu được số của công ty khác trên máy
        return _kq("so-lieu-kenh", False, "công ty này chưa ghi Trang Facebook của mình")
    return _theo_ngay(
        root, st, "so-lieu-kenh", now,
        lambda: _xep_lich(root, conn, "social", _text_so_lieu_kenh(now)),
        xong=lambda: _xong_so_lieu(root, now),
    )


def _pheu_tu_khoa(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    """Leader rút phễu khách và từ khoá thứ Năm: người gác gọi ngay khi Social xong; tác vụ 15:00 là lượt dự phòng."""
    return _theo_ngay(
        root, st, "pheu-tu-khoa", now,
        lambda: _xep_lich(root, conn, "leader", _text_pheu_tu_khoa(now)),
        xong=lambda: _co_tep(tep_pheu(root, now.date())),
    )


def _don_dep(root: Path, conn: sqlite3.Connection, now: datetime, st: dict[str, Any]) -> dict[str, Any]:
    """Dọn ổ đĩa mỗi đêm (xem `don_dep`); ổ còn ít chỗ thì báo người cài đặt một lần mỗi ngày."""
    from . import don_dep

    ngay = _gio_vn(now).date().isoformat()
    ghi = _muc(st, "ngay")
    if ghi.get("don-dep") == ngay:
        return _kq("don-dep", False, "đã dọn hôm nay")
    kq = don_dep.don_dep(root, conn, now)
    try:
        from .tri_nho_dem import chay_dem

        kq["tri_nho"] = chay_dem(root, now)
    except Exception as exc:  # noqa: BLE001 - soát trí nhớ hỏng không được làm hỏng lượt dọn ổ đĩa
        kq["loi"] = [*kq["loi"], f"tri-nho: {exc.__class__.__name__}: {exc}"]
    with _khoa(root):
        st2 = _doc(root)
        _muc(st2, "ngay")["don-dep"] = ngay
        _ghi(root, st2)
        if kq["o_day"]:
            _bao_mot_lan(
                root, st2, "bao_o_day", ngay,
                f"Ổ đĩa VPS chỉ còn {kq['o_trong_gb']} GB trống (dưới {don_dep.O_TRONG_TOI_THIEU_GB} GB) sau lượt dọn đêm. "
                "Cần xem lại thư mục video, Downloads và tệp tạm trên máy.",
            )
    ly_do = f"đã xoá {kq['so_xoa']} mục, giải phóng {kq['giai_phong_mb']} MB, ổ còn {kq['o_trong_gb']} GB"
    return _kq("don-dep", kq["so_xoa"] > 0, ly_do, giai_phong_mb=kq["giai_phong_mb"], o_trong_gb=kq["o_trong_gb"], loi=kq["loi"], tri_nho=kq.get("tri_nho"))


_HAM = {
    "lap-ke-hoach": _lap_ke_hoach,
    "san-xuat": _san_xuat,
    "gui-lo": _gui_lo,
    "hen-gio": _hen_gio,
    "kiem-da-len": _kiem_da_len,
    "nhac": _nhac,
    "gac": _gac,
    "tin-khach": _tin_khach,
    "so-lieu-kenh": _so_lieu_kenh,
    "pheu-tu-khoa": _pheu_tu_khoa,
    "don-dep": _don_dep,
}


def chay(root: Path, buoc: str, now: datetime, *, conn: sqlite3.Connection | None = None) -> dict[str, Any]:
    """Chạy một bước của vòng tuần. `now` là giờ hiện tại (naive coi là giờ Việt Nam)."""
    if buoc not in _HAM:
        raise ValueError(f"Bước không hợp lệ: {buoc!r}; chọn một trong {', '.join(BUOC)}")
    root = Path(root)
    now = _gio_vn(now)
    own = conn is None
    if conn is None:
        (root / ".memory").mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(str(root / ".memory" / "office_brain.db"), timeout=15.0)
    try:
        so_duyet.ensure_so_duyet_schema(conn)
        if buoc in BUOC_GIAO_VIEC and chua_khoi_tao(conn):
            return _kq(buoc, False, "chủ chưa duyệt hồ sơ phỏng vấn nên lịch chưa tự giao việc")
        if buoc == "tin-khach":
            # 3 phút một lần: không giữ khoá vòng tuần (không đọc hay ghi vong-tuan.json).
            return _HAM[buoc](root, conn, now, {})
        if buoc == "don-dep":
            # Băm video có thể mất cả phút: không giữ khoá vòng tuần, chỉ khoá lúc ghi nhật ký.
            return _HAM[buoc](root, conn, now, _doc(root))
        if buoc == "gac":
            # gac gửi Telegram chậm: không giữ khoá cả bước, chỉ khoá lúc ghi (`_ghi` gộp phần đã đổi).
            return _HAM[buoc](root, conn, now, _doc(root))
        with _khoa(root):
            return _HAM[buoc](root, conn, now, _doc(root))
    finally:
        if own:
            conn.close()
