"""Ghi sổ phiên `ops/so-phien.md` qua máy chủ, có khoá (`ai_office.ghi_so_phien`).

Sự cố 15/12/2026 khi dựng all1 mới: 16 đoạn chat mở cùng lúc, đoạn nào cũng tự sửa `ops/so-phien.md` bằng công cụ Edit,
nên ghi đè lên nhau (mất mã phiên, đuôi tệp bị lặp). Từ 5.3.62 mọi dòng đi qua `ghi_dong`: giữ tệp khoá, đọc bản mới
nhất, chỉ đổi đúng dòng của một vai, ghi tệp tạm rồi `os.replace`.

Tên, phòng, bộ não, trạng thái lấy từ `ops/bots.md`; người gọi chỉ cần vai và địa chỉ `local_…`. Vai đã có dòng với địa
chỉ khác: dòng cũ chuyển sang bảng "Đoạn chat đã lưu trữ".
"""
from __future__ import annotations

import datetime as dt
import os
import re
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Any, Iterator

from .text_vn import nfc

SO_REL = Path("ops") / "so-phien.md"
KHOA_REL = Path(".claude") / "state" / "so-phien.lock"
KHOA_CU_S = 30.0
CHO_KHOA_S = 15.0
CHUA_CO = "chưa có dữ liệu"
GOC = "thư mục thương hiệu"
DANG_DUNG = "ĐANG DÙNG"
CHO_GOI = "CHỜ GỌI"
TRANG_THAI = (DANG_DUNG, CHO_GOI, "NGHỈ")
_MUC_DUNG = "## Đoạn chat đang dùng"
_MUC_LUU = "## Đoạn chat đã lưu trữ"
_LOCAL_RE = re.compile(r"^local_[0-9A-Za-z][0-9A-Za-z_-]{1,110}$")


@contextmanager
def khoa_tep(tep_khoa: Path, *, cho_s: float = CHO_KHOA_S, cu_s: float = KHOA_CU_S) -> Iterator[bool]:
    """Khoá bằng tệp (nhiều tiến trình). Cho ra False khi chờ hết giờ: người gọi tự quyết."""
    tep_khoa.parent.mkdir(parents=True, exist_ok=True)
    han = time.monotonic() + cho_s
    co = False
    while True:
        try:
            os.close(os.open(tep_khoa, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
            co = True
            break
        except FileExistsError:
            try:
                if time.time() - tep_khoa.stat().st_mtime > cu_s:  # tiến trình giữ khoá đã chết
                    tep_khoa.unlink(missing_ok=True)
                    continue
            except OSError:
                pass
        except PermissionError:  # Windows: tệp khoá vừa bị xoá, chưa nhả xong
            pass
        if time.monotonic() >= han:
            break
        time.sleep(0.03)
    try:
        yield co
    finally:
        if co:
            for _ in range(10):
                try:
                    tep_khoa.unlink(missing_ok=True)
                    break
                except OSError:
                    time.sleep(0.02)


def _thay_tep(path: Path, text: str) -> None:
    tmp = path.with_name(f"{path.name}.{os.getpid()}.tmp")
    tmp.write_bytes(text.encode("utf-8"))
    for lan in range(40):
        try:
            os.replace(tmp, path)
            return
        except PermissionError:  # Windows: có tiến trình đang đọc tệp
            if lan == 39:
                tmp.unlink(missing_ok=True)
                raise
            time.sleep(0.05)


def _o(v: Any, macdinh: str = CHUA_CO) -> str:
    s = " ".join(nfc(str(v or "")).replace("|", "/").split())
    return s or macdinh


def _sach(v: str) -> str:
    s = nfc(v).strip().strip("`").strip()
    return "" if CHUA_CO in s.lower() else s


def _o_bang(line: str) -> list[str]:
    return [c.strip() for c in line.strip().strip("|").split("|")]


def _la_dong(line: str) -> bool:
    s = line.strip()
    return s.startswith("|") and not set(s) <= {"|", "-", " ", ":"} and not s.startswith("| Đoạn chat |")


def _khoang(lines: list[str], muc: str) -> tuple[int, int] | None:
    dau = next((i for i, x in enumerate(lines) if nfc(x).strip().startswith(muc)), None)
    if dau is None:
        return None
    cuoi = next((i for i in range(dau + 1, len(lines)) if lines[i].startswith("## ")), len(lines))
    return dau, cuoi


def thong_tin_vai(root: Path, vai: str) -> dict[str, Any] | None:
    """Tên đoạn chat, chỗ nằm, bộ não, bật/tắt của một vai theo `ops/bots.md`."""
    from .bots_tables import _slugs_in, _Table
    from .desktop_bridge import department_chats, role_chats

    if vai == "ceo":
        return {"ten": "CEO", "nam_duoi": GOC, "bo_nao": "theo gói", "bat": True, "truong_phong": False}
    chat = next((r for r in role_chats(root) if r["vai"] == vai), None)
    if chat is None:
        return None
    try:
        lines = nfc((root / "ops" / "bots.md").read_text(encoding="utf-8-sig")).replace("\r\n", "\n").split("\n")
    except OSError:
        return None
    phong, bo_nao = "", ""
    for heading in ("Vai lõi", "Vai module"):
        t = _Table(lines, heading)
        c_slug = t.col("Tên agent")
        if not t.ok or c_slug < 0:
            continue
        for idx in t.rows:
            cells = t.cells(idx)
            if (_slugs_in(cells[c_slug]) or [""])[0] != vai:
                continue
            for cot in ("Phòng", "Phòng gợi ý"):
                if t.col(cot) >= 0:
                    phong = re.sub(r"\s*\(.*?\)\s*", " ", cells[t.col(cot)]).strip()
            for cot in ("Bộ não", "Bộ não gợi ý"):
                if t.col(cot) >= 0:
                    bo_nao = cells[t.col(cot)]
    truong = chat["bat"] and any(d["truong_phong"] == vai for d in department_chats(root))
    nam = GOC if truong or not phong else (phong if phong.startswith("Phòng ") else f"Phòng {phong}")
    return {"ten": chat["doan_chat"], "nam_duoi": nam, "bo_nao": bo_nao, "bat": chat["bat"], "truong_phong": truong}


def ghi_dong(
    project_root: Path | str,
    *,
    vai: str,
    local_id: str,
    ma_phien: str = "",
    trang_thai: str = "",
    hom_nay: str | None = None,
) -> dict[str, Any]:
    """Thêm hoặc sửa đúng một dòng của `vai` trong bảng "Đoạn chat đang dùng"."""
    root = Path(project_root)
    path = root / SO_REL
    vai = nfc(str(vai or "")).strip().strip("`").lower()
    local_id = str(local_id or "").strip()
    if not _LOCAL_RE.match(local_id):
        return {"ok": False, "ly_do": "địa chỉ nhắn phải dạng local_…"}
    if not path.is_file():
        return {"ok": False, "ly_do": "công ty chưa có ops/so-phien.md"}
    tt = nfc(str(trang_thai or "")).strip().upper()
    if tt and tt not in TRANG_THAI:
        return {"ok": False, "ly_do": f"trạng thái phải là một trong: {', '.join(TRANG_THAI)}"}
    tin = thong_tin_vai(root, vai)
    if tin is None:
        return {"ok": False, "ly_do": f"vai '{vai}' không có trong ops/bots.md"}
    if tt == DANG_DUNG and not tin["bat"]:
        return {"ok": False, "ly_do": f"vai '{vai}' đang TẮT: chỉ ghi được {CHO_GOI}; chủ bật vai trước"}
    tt = tt or (DANG_DUNG if tin["bat"] else CHO_GOI)
    ngay = hom_nay or dt.date.today().isoformat()

    with khoa_tep(root / KHOA_REL) as co:
        if not co:
            return {"ok": False, "ly_do": "sổ phiên đang bận, gọi lại sau vài giây"}
        lines = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
        kh = _khoang(lines, _MUC_DUNG)
        if kh is None:
            return {"ok": False, "ly_do": f"sổ phiên thiếu mục '{_MUC_DUNG}'"}
        cua_vai: list[int] = []
        cuoi_bang = kh[0]
        for i in range(kh[0] + 1, kh[1]):
            if lines[i].strip().startswith("|"):
                cuoi_bang = i
                cells = _o_bang(lines[i])
                if _la_dong(lines[i]) and len(cells) >= 8 and _sach(cells[2]).lower() == vai:
                    cua_vai.append(i)
        giu = next((i for i in cua_vai if _sach(_o_bang(lines[i])[3]) == local_id), None)
        if giu is None:
            giu = next((i for i in cua_vai if not _sach(_o_bang(lines[i])[3])), None)
        cu = _o_bang(lines[giu]) if giu is not None else []
        luu = [_o_bang(lines[i]) for i in cua_vai if i != giu and _sach(_o_bang(lines[i])[3])]
        ma = str(ma_phien or "").strip()
        # Người mở hay gửi nhầm mã phiên của chính mình cho thành viên: mã đã thuộc vai khác thì bỏ, hook của thành viên tự điền.
        if ma and any(
            _la_dong(lines[i]) and len(_o_bang(lines[i])) >= 8 and i not in cua_vai and _sach(_o_bang(lines[i])[4]) == ma
            for i in range(kh[0] + 1, kh[1])
        ):
            ma = ""
        ma = ma or (_sach(cu[4]) if cu else "")
        mo = (_sach(cu[6]) if cu else "") or ngay
        dong = (
            f"| {_o(tin['ten'])} | {_o(tin['nam_duoi'])} | `{vai}` | {local_id} | {_o(ma)} "
            f"| {_o(tin['bo_nao'])} | {mo} | {tt} |"
        )
        bo = {i for i in cua_vai if i != giu}
        moi: list[str] = []
        for i, line in enumerate(lines):
            if i in bo:
                pass
            elif i == giu:
                moi.append(dong)
            else:
                moi.append(line)
            if giu is None and i == cuoi_bang:
                moi.append(dong)
        if luu:
            _them_luu_tru(moi, luu, ngay, "thay bằng đoạn chat mới")
        _thay_tep(path, "\n".join(moi))
    return {
        "ok": True, "doan_chat": tin["ten"], "nam_duoi": tin["nam_duoi"], "vai": vai, "bo_nao": tin["bo_nao"],
        "trang_thai": tt, "ma_phien": ma, "da_luu_tru": [_sach(c[3]) for c in luu],
    }


def dien_ma_phien(project_root: Path | str, vai: str, ma_phien: str) -> bool:
    """Hook biết mã phiên, đoạn chat thì có lúc không (15/12/2026: 4 đoạn chat để trống, CEO phải điền tay). Chỉ điền vào
    ô đang trống của đúng một dòng của vai; không bao giờ thay mã đã có."""
    from .desktop_bridge import parse_session_register

    root = Path(project_root)
    ma_phien = str(ma_phien or "").strip()
    if not ma_phien or not vai:
        return False
    rows = parse_session_register(root)["rows"]
    cua_vai = [r for r in rows if r["vai"] == vai and r["local_id"]]
    if len(cua_vai) != 1 or cua_vai[0]["ma_phien"] or any(r["ma_phien"] == ma_phien for r in rows):
        return False
    with khoa_tep(root / KHOA_REL, cho_s=3.0) as co:
        if not co:
            return False
        path = root / SO_REL
        lines = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
        kh = _khoang(lines, _MUC_DUNG)
        for i in range(kh[0] + 1, kh[1]) if kh else ():
            cells = _o_bang(lines[i])
            if _la_dong(lines[i]) and len(cells) >= 8 and _sach(cells[3]) == cua_vai[0]["local_id"] and not _sach(cells[4]):
                cells[4] = ma_phien
                lines[i] = "| " + " | ".join(cells) + " |"
                _thay_tep(path, "\n".join(lines))
                return True
    return False


def _them_luu_tru(lines: list[str], dong_cu: list[list[str]], ngay: str, ly_do: str) -> None:
    kh = _khoang(lines, _MUC_LUU)
    them = [f"| {c[0]} | {c[2]} | {_sach(c[3])} | {ngay} | {_o(ly_do)} |" for c in dong_cu]
    if kh is None:
        lines.extend(["", _MUC_LUU, "", "| Đoạn chat | Vai | Địa chỉ nhắn | Lưu trữ ngày | Lý do |", "|---|---|---|---|---|", *them])
        return
    bang = [i for i in range(kh[0] + 1, kh[1]) if lines[i].strip().startswith("|")]
    cho = (bang[-1] if bang else kh[0]) + 1
    lines[cho:cho] = them


def luu_tru_tat_ca(project_root: Path | str, ly_do: str, *, hom_nay: str | None = None) -> int:
    """Sau khi khôi phục từ máy khác: mọi địa chỉ trong sổ là của máy cũ, chuyển hết sang bảng lưu trữ."""
    root = Path(project_root)
    path = root / SO_REL
    if not path.is_file():
        return 0
    with khoa_tep(root / KHOA_REL) as co:
        if not co:
            return 0
        lines = path.read_text(encoding="utf-8-sig").replace("\r\n", "\n").split("\n")
        kh = _khoang(lines, _MUC_DUNG)
        if kh is None:
            return 0
        cu: list[list[str]] = []
        moi: list[str] = []
        for i, line in enumerate(lines):
            if kh[0] < i < kh[1] and _la_dong(line) and len(_o_bang(line)) >= 8:
                cells = _o_bang(line)
                if _sach(cells[3]).startswith("local_"):
                    cu.append(cells)
                if _sach(cells[2]).lower() == "ceo":  # giữ một dòng CEO trống để Trực ban điền lại
                    moi.append(f"| CEO | {GOC} | `ceo` | {CHUA_CO} | {CHUA_CO} | theo gói | {CHUA_CO} | {CHUA_CO} |")
                continue
            moi.append(line)
        if cu:
            _them_luu_tru(moi, cu, hom_nay or dt.date.today().isoformat(), ly_do)
        _thay_tep(path, "\n".join(moi))
    return len(cu)


def dia_chi_trong_so(project_root: Path | str) -> set[str]:
    """Mọi mã `local_…` có trong sổ (đang dùng, chờ gọi, đã lưu trữ)."""
    try:
        text = (Path(project_root) / SO_REL).read_text(encoding="utf-8-sig")
    except OSError:
        return set()
    return set(re.findall(r"local_[0-9A-Za-z][0-9A-Za-z_-]+", text))
