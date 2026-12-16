"""Kế hoạch mở đội theo cây, cho lần `/truc-ban` đầu tiên của công ty (`ai_office.mo_doi`).

Chủ chốt 15/12/2026: gõ `/truc-ban` ở công ty mới là đội tự mở, phòng ngang hàng CEO, agent nhỏ nằm trong phòng. Trước đó CEO
tự suy ra cây từ `ops/bots.md` nên có máy ra phẳng, có máy ra nửa lồng; và mở cả loạt thì app từ chối vì đã đủ 5 phiên chạy
cùng lúc (máy `ledat`). Ở đây máy chủ tính sẵn cây, lời mở của từng phòng và chia đợt; CEO và các phòng chỉ làm theo.
"""
from __future__ import annotations

import re
import sqlite3
import time
from pathlib import Path
from typing import Any, Callable

from .text_vn import nfc

# App Claude Desktop từ chối mở thêm khi đã có chừng này đoạn chat đang chạy (thấy trên máy khách 15/12/2026).
TOI_DA_CUNG_LUC = 5
# Một phòng mở tối đa chừng này thành viên mỗi lượt, chờ xong mới mở tiếp.
THANH_VIEN_MOI_LUOT = 3
CHO_TOI_DA_S = 50


def _vai_truong_phong_goi_y(root: Path) -> dict[str, str]:
    """Vai module có chữ "(trưởng phòng)" ở cột phòng gợi ý -> tên phòng, ví dụ `so-lieu` -> `Quảng cáo và Số liệu`."""
    from .bots_tables import _slugs_in, _Table

    try:
        lines = nfc((root / "ops" / "bots.md").read_text(encoding="utf-8-sig")).replace("\r\n", "\n").split("\n")
    except OSError:
        return {}
    t = _Table(lines, "Vai module")
    c_slug = t.col("Tên agent")
    c_phong = t.col("Phòng gợi ý") if t.col("Phòng gợi ý") >= 0 else t.col("Phòng")
    out: dict[str, str] = {}
    if t.ok and c_slug >= 0 and c_phong >= 0:
        for idx in t.rows:
            cells = t.cells(idx)
            slugs = _slugs_in(cells[c_slug])
            if slugs and "(trưởng phòng)" in cells[c_phong].lower():
                out[slugs[0]] = re.sub(r"\s*\(.*?\)\s*", " ", cells[c_phong]).strip()
    return out


def cay_doi(project_root: Path | str) -> list[dict[str, Any]]:
    """Cây mong muốn: mỗi phòng một mục `{"ten", "vai", "bo_nao", "bat", "thanh_vien": [{"ten", "vai", "bo_nao", "bat"}]}`."""
    from .desktop_bridge import department_chats, role_chats
    from .ghi_so_phien import thong_tin_vai

    root = Path(project_root)
    tin: dict[str, dict[str, Any]] = {}
    for r in role_chats(root):
        t = thong_tin_vai(root, r["vai"])
        if t is not None:
            tin[r["vai"]] = t
    phong_cua: dict[str, str] = {}  # tên phòng -> vai trưởng phòng
    thu_tu: list[str] = []
    for d in department_chats(root):
        if d["truong_phong"] in tin:
            phong_cua[d["phong"]] = d["truong_phong"]
            thu_tu.append(d["truong_phong"])
    for vai, phong in _vai_truong_phong_goi_y(root).items():
        if vai in tin and phong not in phong_cua:  # phòng đã có trưởng phòng đang bật thì vai này là thành viên
            phong_cua[phong] = vai
            thu_tu.append(vai)
    if not thu_tu:
        return []
    chinh = "leader" if "leader" in thu_tu else thu_tu[0]

    def _muc(vai: str) -> dict[str, Any]:
        t = tin[vai]
        bo_nao = next((m for m in ("opus", "sonnet", "haiku") if m in str(t["bo_nao"]).lower()), "")
        return {"ten": t["ten"], "vai": vai, "bo_nao": bo_nao, "bat": bool(t["bat"])}

    cay = {vai: {**_muc(vai), "thanh_vien": []} for vai in thu_tu}
    for vai, t in tin.items():
        if vai in cay:
            continue
        phong = re.sub(r"^Phòng\s+", "", t["nam_duoi"])
        cay[phong_cua.get(phong, chinh)]["thanh_vien"].append(_muc(vai))
    return [cay[v] for v in thu_tu]


def _loi_mo_phong(p: dict[str, Any], thieu: list[dict[str, Any]]) -> str:
    dau = "Đoạn chat phòng của công ty AI trong thư mục này. Làm theo skill nhan-vai: ghi sổ bằng dang_ky_phien."
    if not thieu:
        return f"{dau} Phòng không có thành viên để mở."
    ten = ", ".join(f"`{t['ten']}` (vai {t['vai']}{', bộ não ' + t['bo_nao'] if t['bo_nao'] else ''})" for t in thieu)
    return (
        f"{dau} Rồi mở đoạn chat cho đúng các thành viên sau theo bước 5 của nhan-vai, không tách ra: {ten}. "
        f"Mỗi lượt mở tối đa {THANH_VIEN_MOI_LUOT} đoạn chat, gọi mo_doi với cho_vai để chờ xong rồi mở tiếp. "
        "Vai chưa BẬT thì chỉ ghi sổ, mở thành viên, rồi dừng, không nhận việc."
    )


def _chia_dot(phong: list[dict[str, Any]]) -> list[list[dict[str, Any]]]:
    """Gom phòng thành đợt sao cho CEO + phòng + thành viên đang mở của phòng không quá `TOI_DA_CUNG_LUC`."""
    cho = TOI_DA_CUNG_LUC - 1
    dot: list[tuple[int, list[dict[str, Any]]]] = []
    for p in sorted(phong, key=lambda x: -min(len(x["thanh_vien"]), THANH_VIEN_MOI_LUOT)):
        can = 1 + min(len(p["thanh_vien"]), THANH_VIEN_MOI_LUOT)
        for i, (da, ds) in enumerate(dot):
            if da + can <= cho:
                ds.append(p)
                dot[i] = (da + can, ds)
                break
        else:
            dot.append((can, [p]))
    return [ds for _, ds in dot]


def ke_hoach(project_root: Path | str) -> dict[str, Any]:
    """Còn phải mở ai, theo đợt nào. Vai đã có địa chỉ (ĐANG DÙNG hoặc CHỜ GỌI) trong sổ phiên thì bỏ qua."""
    from .desktop_bridge import parse_session_register

    root = Path(project_root)
    co = {
        r["vai"]: r["local_id"]
        for r in parse_session_register(root)["rows"]
        if r["local_id"] and not any(x in r["trang_thai_so"].upper() for x in ("LƯU TRỮ", "NGHỈ"))
    }
    can_mo: list[dict[str, Any]] = []
    thieu_le: list[dict[str, Any]] = []
    tong = 0
    for p in cay_doi(root):
        thieu = [t for t in p["thanh_vien"] if t["vai"] not in co]
        tong += (p["vai"] not in co) + len(thieu)
        if p["vai"] not in co:
            can_mo.append(
                {
                    **p,
                    "thanh_vien": thieu,
                    "prompt": f"/nhan-vai {p['ten']}",
                    "background": _loi_mo_phong(p, thieu),
                }
            )
        elif thieu:
            # Phòng đang có sẵn: app không cho phòng mở đoạn chat khi chỉ được CEO nhắn, chủ phải gõ ở phòng đó.
            thieu_le.append(
                {
                    "phong": p["ten"],
                    "local_id": co[p["vai"]],
                    "thanh_vien": thieu,
                    "cau_chu_go": "Mở đoạn chat thành viên còn thiếu theo bước 5 của skill nhan-vai, không tách ra: "
                    + ", ".join(t["ten"] for t in thieu) + ".",
                }
            )
    return {
        "ok": True,
        "can_mo": bool(can_mo),
        "so_doan_chat": tong,
        "dot": _chia_dot(can_mo),
        "phong_thieu_thanh_vien": thieu_le,
        "toi_da_cung_luc": TOI_DA_CUNG_LUC,
        "toi_da_thanh_vien_moi_luot": THANH_VIEN_MOI_LUOT,
    }


def _xong_luot_dau(root: Path, db_path: Path | str, vai: list[str]) -> list[str]:
    """Các vai trong `vai` chưa chạy xong lượt đầu: chưa có dòng sổ, chưa có mã phiên, hoặc nhịp tim còn `dang_lam`."""
    from .desktop_bridge import _connect, ensure_desktop_bridge_schema, parse_session_register

    rows = {r["vai"]: r for r in parse_session_register(root)["rows"] if r["local_id"]}
    nhip: dict[str, str] = {}
    try:
        conn = _connect(db_path)
        try:
            ensure_desktop_bridge_schema(conn)
            nhip = {str(r[0]): str(r[1]) for r in conn.execute("SELECT session_id, state FROM desktop_heartbeat")}
        finally:
            conn.close()
    except sqlite3.Error:
        pass
    con: list[str] = []
    for v in vai:
        r = rows.get(v)
        state = nhip.get(r["ma_phien"]) if r and r["ma_phien"] else None
        if state is None or state == "dang_lam":
            con.append(v)
    return con


def cho_xong(
    project_root: Path | str,
    db_path: Path | str,
    vai: list[str],
    *,
    toi_da_s: float = CHO_TOI_DA_S,
    nhip_s: float = 2.0,
    ngu: Callable[[float], None] = time.sleep,
    dong_ho: Callable[[], float] = time.monotonic,
) -> dict[str, Any]:
    """Đứng chờ trong cùng một lượt tới khi các đoạn chat vừa mở chạy xong lượt đầu (nhả chỗ cho đợt sau)."""
    root = Path(project_root)
    can = [nfc(str(v)).strip().strip("`").lower() for v in vai if str(v).strip()]
    han = dong_ho() + max(0.0, min(float(toi_da_s), CHO_TOI_DA_S))
    while True:
        con = _xong_luot_dau(root, db_path, can)
        if not con or dong_ho() + nhip_s > han:
            return {
                "ok": True,
                "xong": [v for v in can if v not in con],
                "con_cho": con,
                "ghi_chu": "" if not con else "Gọi lại mo_doi với con_cho để chờ tiếp, tối đa 6 lần.",
            }
        ngu(nhip_s)
