"""Chuyển phiếu cũ (tasks/*.md do AI ghi) sang khuôn phiếu mới: trường thêm, bình luận, dự án, mục tiêu.

Đây là đường duy nhất còn đọc tệp phiếu vào bảng. Tệp sao (`ban_sao`, do máy chủ sinh) không bao giờ được đọc lại.
"""
from __future__ import annotations

import datetime as dt
import logging
import re
import shutil
from pathlib import Path, PurePosixPath
from typing import TYPE_CHECKING, Any

from ai_office.bai_tuan import VN_TZ
from ai_office.du_an_muc_tieu import _GOAL_KHONG_GAN, muc_tieu_theo_goal_title, tao_du_an
from ai_office.memory_store import now_iso
from ai_office.phieu_giao import them_binh_luan
from ai_office.phieu_kho import MOC_DA_CHUYEN, dat_moc, doc_moc, tac_gia
from ai_office.phieu_tep import (
    DONG_NHAT_KY_MAY_CHU,
    dong_bo_tep_phieu,
    khoa_dong_nhat_ky,
    la_o_mau,
    la_tep_sao,
    tach_trang_thai_ket,
)
from ai_office.text_vn import fold_vn, nfc

if TYPE_CHECKING:
    from ai_office.office_ops import OfficeOperationsEngine

DONG_NHAT_KY = re.compile(r"^-\s*\[?(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\]?\s+(.+?):\s+(.+)$")
_TEN_CHUYEN = "chuyen_du_lieu"
logger = logging.getLogger(__name__)


def _sach(v: Any) -> str:
    s = nfc(str(v if v is not None else "")).strip()
    return "" if (not s or la_o_mau(s)) else s


def doc_phieu_tep(md_path: Path) -> dict[str, Any] | None:
    from ai_office.office_ops import OfficeOperationsEngine

    base = OfficeOperationsEngine._parse_markdown_task_ticket(Path(md_path))
    if base is None:
        return None
    import yaml

    raw = nfc(Path(md_path).read_text(encoding="utf-8-sig").replace("\r\n", "\n").replace("\r", "\n"))
    parts = raw.split("---\n", 2)
    fm = yaml.safe_load(tach_trang_thai_ket(parts[1])[0]) or {}
    body = parts[2]
    out = dict(base)
    nq = re.search(r"\d+", _sach(fm.get("nac_quyen")))
    dtc = re.search(r"\d+", _sach(fm.get("diem_tu_cham")))
    out["loai_viec"] = _sach(fm.get("loai_viec")) or None
    out["nac_quyen"] = int(nq.group(0)) if nq else None
    out["phong"] = _sach(fm.get("phong"))
    out["duong_dung"] = _sach(fm.get("duong_dung"))
    out["diem_tu_cham"] = int(dtc.group(0)) if dtc else None
    out["ban_chung"] = _sach(fm.get("ban_chung")).replace("\\", "/")
    out["campaign_shared_brief_path"] = out["ban_chung"] or None
    m = re.search(r"^- \*\*Kết quả cần có:\*\*[ \t]*(.*)$", body, re.M)
    out["mo_ta"] = _sach(m.group(1)) if m else ""
    out["tao_luc_utc"] = _tao_luc_fm(fm.get("tao_luc"))
    nhat_ky: list[tuple[str, str, str]] = []
    ket_qua: list[str] = []
    in_nk = in_kq = False
    for dong in body.split("\n"):
        if dong.startswith("## "):
            in_nk = dong.strip() == "## Nhật ký"
            in_kq = dong.strip() == "## Kết quả"
            continue
        if in_kq:
            ket_qua.append(dong.rstrip())
        if in_nk:
            k = DONG_NHAT_KY.match(dong.strip())
            if k:
                try:
                    _tao_luc(k.group(1))
                except ValueError:
                    continue  # ngày giờ không có thật: bỏ dòng này, không làm hỏng cả phiếu
                tg, nd = k.group(2).strip(), k.group(3).strip()
                if tg == "chủ" and nd in DONG_NHAT_KY_MAY_CHU:
                    continue  # dòng máy chủ tự sinh (ví dụ "tạo phiếu trên web."), không phải lời chủ
                nhat_ky.append((k.group(1), tg, nd))
    out["nhat_ky"] = nhat_ky
    # Mục "Kết quả" do AI ghi trong tệp cũ (tệp nào, ở đâu, tóm tắt): sau lần chuyển tệp thành tệp sao, nên mục này
    # thành trường kết quả (`draft_output`) để bản sao và trang Kết quả của phiếu vẫn chỉ đúng các tệp đó.
    kq = "\n".join(ket_qua).strip()
    out["ket_qua"] = "" if la_o_mau(kq) else kq
    return out


def _chuan_ten(s: str) -> str:
    t = nfc(s).strip()
    t = re.sub(r"^phòng\s+", "", t, flags=re.I)
    t = t.replace("&", " và ")
    t = re.sub(r"^phong\s+", "", fold_vn(t).lower())
    return " ".join(t.split())


def _tac_gia_dong(tho: str, vai: list[Any]) -> tuple[str, str]:
    s = nfc(tho).replace("＠[", "").replace("@[", "").replace("]", "").strip()
    chuan = _chuan_ten(s)
    if fold_vn(s).lower() in ("chu", "chủ"):
        return "chu", "chu"
    for r in vai:
        slug = str(r["slug"])
        if chuan in (slug.lower(), _chuan_ten(str(r["display_name"] or ""))):
            return "vai", slug
        if int(r["is_department_head"] or 0) == 1 and chuan == _chuan_ten(str(r["department_name"] or "")):
            return "vai", slug
    return "he_thong", nfc(tho).strip()


def _tao_luc(gio_vn: str) -> str:
    t = dt.datetime.strptime(gio_vn, "%Y-%m-%d %H:%M").replace(tzinfo=VN_TZ)
    return t.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat()


def _tao_luc_fm(v: Any) -> str | None:
    """`tao_luc` trong front-matter (giờ Việt Nam) sang UTC ISO; trống, ô mẫu hay sai dạng thì None."""
    if isinstance(v, dt.datetime):
        t = v if v.tzinfo else v.replace(tzinfo=VN_TZ)
    elif isinstance(v, dt.date):
        t = dt.datetime(v.year, v.month, v.day, tzinfo=VN_TZ)
    else:
        s = _sach(v)
        t = None
        for dang in ("%Y-%m-%d %H:%M", "%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d"):
            try:
                t = dt.datetime.strptime(s, dang).replace(tzinfo=VN_TZ)
                break
            except ValueError:
                continue
        if t is None:
            return None
    return t.astimezone(dt.timezone.utc).replace(microsecond=0).isoformat()


def _khoa(ma: str, tg: str, noi_dung: str, gio: str) -> str:
    return khoa_dong_nhat_ky(ma, tg, noi_dung, gio)


def _thu_muc_chung(brief: str | None) -> str:
    if not brief:
        return ""
    p = PurePosixPath(brief.replace("\\", "/"))
    if p.is_absolute() or ".." in p.parts or not p.parts or p.parts[0] != "campaigns" or len(p.parts) < 3:
        return ""
    return str(p.parent)


def _ma_trong_tep(p: Path) -> str | None:
    """Giá trị `ma:` thô trong front-matter (không cần YAML đọc được)."""
    try:
        raw = nfc(p.read_text(encoding="utf-8-sig", errors="replace"))
    except OSError:
        return None
    m = re.search(r"^ma:[ \t]*[\"']?(.*?)[\"']?[ \t]*$", raw.split("\n---", 1)[0], re.M)
    return m.group(1).strip() if m and m.group(1).strip() else None


def _la_tep_sao(p: Path) -> bool:
    try:
        return la_tep_sao(p.read_bytes().decode("utf-8", errors="replace"))
    except OSError:
        return False


def chuyen_du_lieu_phieu(ops: "OfficeOperationsEngine", *, thu: bool = False) -> dict[str, Any]:
    """Đọc tệp phiếu kiểu cũ vào bảng (lần đầu), rồi đặt mốc và sinh lại mọi tệp thành tệp sao.

    Đã có mốc (đã lật chiều, bảng là nguồn duy nhất): tệp không bao giờ ghi đè phiếu đã có. Tệp sao bị sửa được khôi
    phục trước; tệp mang mã đã có trong bảng (hoặc đã có mã băm tệp sao) bị bỏ qua (`bo_qua_da_co`); chỉ mã chưa có
    trong bảng mới được đọc vào.
    """
    conn = ops.conn
    goc = Path(ops.office_root)
    tasks = goc / "tasks"
    da_lat = doc_moc(conn, MOC_DA_CHUYEN) is not None
    if da_lat and not thu:
        # Tệp sao bị sửa (kể cả bị bỏ dòng ban_sao) được khôi phục trước khi đọc gì.
        try:
            dong_bo_tep_phieu(ops, chi_kiem=True)
        except Exception:  # noqa: BLE001 - vẫn an toàn: tệp mang mã đã có bị bỏ qua ở dưới
            logger.warning("Chưa khôi phục được tệp sao trước khi chuyển lại", exc_info=True)
    tep = sorted(p for p in tasks.glob("*.md") if p.name.lower() != "readme.md") if tasks.is_dir() else []
    # Tệp sao do máy chủ sinh từ bảng không phải phiếu cũ: không đọc lại, không tính vào da_chuyen, không đọc bình luận.
    tep = [p for p in tep if not _la_tep_sao(p)]
    vai = list(conn.execute(
        "SELECT slug, display_name, department_name, is_department_head FROM office_roster WHERE active = 1"
    ).fetchall())

    phieu: list[tuple[Path, dict[str, Any]]] = []
    hong: list[Path] = []
    for p in tep:
        try:
            d = doc_phieu_tep(p)
        except Exception:  # noqa: BLE001 - tệp hỏng (sai mã hoá, YAML lạ...) thành phiếu Kẹt
            hong.append(p)
            continue
        if d is not None:
            phieu.append((p, d))
        elif nfc(p.read_text(encoding="utf-8-sig", errors="replace")).lstrip("\ufeff").startswith("---"):
            hong.append(p)

    bo_qua_da_co: list[str] = []
    if da_lat:
        # Sau mốc, thay đổi trong tệp không bao giờ được đọc vào phiếu đã có (spec 5.1).
        co_san = {nfc(str(m)) for (m,) in conn.execute("SELECT task_code FROM office_tasks").fetchall()}
        co_san |= {nfc(str(m)) for (m,) in conn.execute("SELECT ma_phieu FROM phieu_tep_bam").fetchall()}
        giu: list[tuple[Path, dict[str, Any]]] = []
        for p, d in phieu:
            if d["task_code"] in co_san or nfc(p.stem) in co_san:
                bo_qua_da_co.append(p.name)
            else:
                giu.append((p, d))
        phieu = giu
        bo_qua_da_co += [p.name for p in hong if nfc(p.stem) in co_san]
        hong = [p for p in hong if nfc(p.stem) not in co_san]

    def _dem(bang: str) -> int:
        return int(conn.execute(f"SELECT COUNT(*) FROM {bang}").fetchone()[0])

    if thu:
        khoa_co = {r[0] for r in conn.execute("SELECT khoa_nguon FROM phieu_binh_luan WHERE khoa_nguon IS NOT NULL")}
        n_bl = n_da = 0
        goals: set[str] = set()
        for _p, d in phieu:
            for gio, tg, nd in d["nhat_ky"]:
                if _khoa(d["task_code"], tg, nd, gio) not in khoa_co:
                    n_bl += 1
            r = conn.execute(
                "SELECT du_an_id, muc_tieu_id FROM office_tasks WHERE task_code = ?", (d["task_code"],)
            ).fetchone()
            if d["ticket_type"] == "phong" and (r is None or r[0] is None):
                n_da += 1
            g = " ".join(str(d["goal_title"]).split())
            if (r is None or r[1] is None) and g and fold_vn(g).lower().strip() not in _GOAL_KHONG_GAN:
                if conn.execute("SELECT 1 FROM muc_tieu WHERE nguon_goal_title = ?", (g,)).fetchone() is None:
                    goals.add(g)
        ma_file = {d["task_code"] for _p, d in phieu}
        n_da += sum(
            1
            for (m,) in conn.execute(
                "SELECT task_code FROM office_tasks WHERE ticket_type = 'phong' AND du_an_id IS NULL"
            ).fetchall()
            if m not in ma_file
        )
        return {"ok": True, "thu": True, "sao_luu": None, "da_chuyen": len(phieu), "binh_luan_moi": n_bl,
                "du_an_moi": n_da, "muc_tieu_moi": len(goals), "khong_doc_duoc": [p.name for p in hong],
                "bo_qua_da_co": bo_qua_da_co}

    sao_luu: str | None = None
    if tasks.is_dir() and tep:
        gio = dt.datetime.now(VN_TZ)
        dich = goc / "luu-tru" / f"truoc-nang-cap-{gio:%y%m%d}-phieu-{gio:%H%M%S}"
        shutil.copytree(tasks, dich, dirs_exist_ok=True)
        sao_luu = str(dich)

    # Mã đã có trong bảng TRƯỚC lần chạy này, trừ mã của tệp đọc được: chỉ dòng cũ của chính tệp hỏng mới cho bỏ qua Kẹt.
    ma_cu = {nfc(str(m)) for (m,) in conn.execute("SELECT task_code FROM office_tasks").fetchall()} - {
        d["task_code"] for _p, d in phieu
    }

    bl0, da0, mt0 = _dem("phieu_binh_luan"), _dem("du_an"), _dem("muc_tieu")

    n_xong = 0
    that_bai: list[Path] = []
    for p, d in phieu:
        ma = d["task_code"]
        try:
            # Mục tiêu tạo hoặc lấy TRƯỚC khối tác giả: tao_muc_tieu tự commit, không được commit giữa khối.
            r0 = conn.execute("SELECT muc_tieu_id FROM office_tasks WHERE task_code = ?", (ma,)).fetchone()
            mt = muc_tieu_theo_goal_title(conn, d["goal_title"]) if (r0 is None or r0[0] is None) else None
            # tac_gia() chốt giao dịch; bình luận có khối tác giả riêng nên chạy sau, không lồng nhau.
            with tac_gia(conn, _TEN_CHUYEN):
                ops.upsert_markdown_task_file(p, commit=False)
                conn.execute(
                    "UPDATE office_tasks SET loai_viec = COALESCE(?, loai_viec), nac_quyen = COALESCE(?, nac_quyen), "
                    "phong = COALESCE(?, phong), duong_dung = COALESCE(?, duong_dung), "
                    "diem_tu_cham = COALESCE(?, diem_tu_cham), "
                    "campaign_shared_brief_path = COALESCE(?, campaign_shared_brief_path) WHERE task_code = ?",
                    (d["loai_viec"], d["nac_quyen"], d["phong"] or None, d["duong_dung"] or None, d["diem_tu_cham"],
                     d["campaign_shared_brief_path"], ma),
                )
                if d["mo_ta"]:
                    conn.execute(
                        "UPDATE office_tasks SET mo_ta = ? WHERE task_code = ? AND COALESCE(mo_ta, '') = ''",
                        (d["mo_ta"], ma),
                    )
                if d["ket_qua"]:
                    conn.execute(
                        "UPDATE office_tasks SET draft_output = ? WHERE task_code = ? "
                        "AND COALESCE(draft_output, '') = ''",
                        (d["ket_qua"], ma),
                    )
                if mt is not None:
                    conn.execute(
                        "UPDATE office_tasks SET muc_tieu_id = ? WHERE task_code = ? AND muc_tieu_id IS NULL", (mt, ma)
                    )
                t = d["tao_luc_utc"]
                if t:
                    # Giờ tạo thật từ tệp (biểu đồ 14 ngày không dồn vào ngày nâng cấp); chỉ lùi về trước, giữ giây của phiếu web.
                    conn.execute(
                        "UPDATE office_tasks SET created_at = ? WHERE task_code = ? "
                        "AND (COALESCE(created_at, '') = '' OR substr(created_at, 1, 16) > substr(?, 1, 16))",
                        (t, ma, t),
                    )
                    conn.execute(
                        "UPDATE phieu_hoat_dong SET tao_luc = ? WHERE ma_phieu = ? AND loai = 'tao' "
                        "AND substr(tao_luc, 1, 16) > substr(?, 1, 16)",
                        (t, ma, t),
                    )
            for gio_vn, tg_tho, nd in d["nhat_ky"]:
                loai, ten = _tac_gia_dong(tg_tho, vai)
                them_binh_luan(
                    ops, ma, noi_dung=nd, tac_gia_loai=loai, tac_gia=ten, nguon="chuyen_du_lieu",
                    khoa_nguon=_khoa(ma, tg_tho, nd, gio_vn), tao_luc=_tao_luc(gio_vn), hieu_ung=False,
                )
            n_xong += 1
        except Exception:  # noqa: BLE001 - một phiếu lỗi không được chặn các phiếu còn lại
            conn.rollback()
            that_bai.append(p)

    ten_hong: list[str] = []
    ten_moi: list[str] = []
    for p in hong + that_bai:
        ten_hong.append(p.name)
        ma = nfc(p.stem)
        # Mã cũ có dấu hay khoảng trắng bị bộ đọc từ chối nhưng bảng đã có dòng cho phiếu đó: không thêm dòng Kẹt thứ hai.
        ma_tho = _ma_trong_tep(p)
        da_co = ma in ma_cu or (ma_tho is not None and ma_tho in ma_cu)
        if not da_co and conn.execute("SELECT 1 FROM office_tasks WHERE task_code = ?", (ma,)).fetchone() is None:
            ten_moi.append(p.name)
            now = now_iso()
            # Sau lần chuyển, tasks/<mã>.md thành tệp sao: lý do Kẹt chỉ tới tệp gốc trong bản sao lưu để kiểm tay.
            ban_goc = f" (bản gốc ở {Path(sao_luu).relative_to(goc).as_posix()}/{p.name})" if sao_luu else ""
            with tac_gia(conn, _TEN_CHUYEN):
                conn.execute(
                    "INSERT INTO office_tasks (task_code, goal_title, title, assignee_slug, reviewer_slug, delegated_by, "
                    "delegation_depth, status, blocked_reason, requires_ceo_approval, action_type, ticket_type, "
                    "created_at, updated_at) VALUES (?, 'Phiếu việc Claude Cowork', ?, 'ceo', 'ceo', ?, 1, 'blocked', ?, 0, "
                    "'standard_work', 'le', ?, ?)",
                    (ma, ma, _TEN_CHUYEN, nfc(f"chuyển dữ liệu không đọc được: tasks/{p.name}{ban_goc}"), now, now),
                )

    # Dự án cho mỗi phiếu phòng trong BẢNG (kể cả phiếu chỉ có trong bảng); phiếu con gắn theo cha (kể cả cháu).
    ban_file = {d["task_code"]: d["ban_chung"] for _p, d in phieu if d["ban_chung"]}
    for r in conn.execute(
        "SELECT task_code, title, campaign_shared_brief_path FROM office_tasks "
        "WHERE ticket_type = 'phong' AND du_an_id IS NULL"
    ).fetchall():
        ma = r[0]
        ten_da = " ".join(str(r[1] or ma).split())[:120] or ma
        try:
            da = tao_du_an(conn, ten=ten_da, thu_muc=_thu_muc_chung(ban_file.get(ma) or r[2]), office_root=goc)
        except ValueError:  # thư mục bản chung trỏ ra ngoài công ty: tạo dự án không có thư mục
            da = tao_du_an(conn, ten=ten_da, office_root=goc)
        with tac_gia(conn, _TEN_CHUYEN):
            conn.execute("UPDATE office_tasks SET du_an_id = ? WHERE task_code = ?", (da["id"], ma))
    with tac_gia(conn, _TEN_CHUYEN):
        while conn.execute(
            "UPDATE office_tasks SET du_an_id = (SELECT c.du_an_id FROM office_tasks c WHERE c.task_code = office_tasks.parent_task_code) "
            "WHERE du_an_id IS NULL AND parent_task_code IS NOT NULL AND EXISTS "
            "(SELECT 1 FROM office_tasks c WHERE c.task_code = office_tasks.parent_task_code AND c.du_an_id IS NOT NULL)"
        ).rowcount:
            pass

    if ten_moi:
        try:
            from ai_office.thong_bao import gui_nguoi_cai_dat

            gui_nguoi_cai_dat(
                "Chuyển phiếu cũ: không đọc được " + ", ".join(ten_moi) + ". Các phiếu này đã thành phiếu Kẹt để kiểm tra tay."
            )
        except Exception:  # noqa: BLE001 - không có Telegram vẫn phải chạy xong
            pass

    dat_moc(conn, MOC_DA_CHUYEN, now_iso())
    # Từ đây bảng là nguồn duy nhất: mọi tệp phiếu thành tệp sao sinh từ bảng (bản gốc nằm trong bản sao lưu).
    try:
        dong_bo_tep_phieu(ops)
    except Exception:  # noqa: BLE001 - dữ liệu đã chuyển xong; tệp sao sẽ được sinh lại ở lần đồng bộ sau
        logger.warning("Chuyển phiếu xong nhưng chưa sinh lại được tệp sao", exc_info=True)
    return {
        "ok": True, "thu": False, "sao_luu": sao_luu, "da_chuyen": n_xong,
        "binh_luan_moi": _dem("phieu_binh_luan") - bl0, "du_an_moi": _dem("du_an") - da0,
        "muc_tieu_moi": _dem("muc_tieu") - mt0, "khong_doc_duoc": ten_hong, "bo_qua_da_co": bo_qua_da_co,
    }


def chuyen_neu_can(ops: "OfficeOperationsEngine") -> dict[str, Any] | None:
    """Đã có mốc chuyển dữ liệu thì None; chưa có thì chuyển một lần và trả kết quả."""
    if doc_moc(ops.conn, MOC_DA_CHUYEN):
        return None
    return chuyen_du_lieu_phieu(ops)
