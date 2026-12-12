"""Kinh nghiệm (EXP) và đường lên cấp của từng vai (`ai_office.trust_exp`).

Đội trên Claude Desktop chấm chéo trong phiếu việc (`tasks/*.md`, ô `diem_cham_cheo`); bộ đồng bộ đưa điểm vào
`office_tasks.review_score` nhưng không đi qua `submit_peer_review`, nên `trust_ladder` đứng yên ở Lv.1 dù đội đã có
nhiều phiếu 9–10 điểm (all1, 2026-12-07). Ở đây EXP tính thẳng từ các phiếu đã chấm:

* 1 EXP = 1 phiếu của vai đó được chấm từ `EXP_PASS_SCORE`/10.
* Chuỗi đạt = số phiếu gần nhất (theo mã phiếu) liền nhau đều đạt.
* Lv.2 và Lv.3 tự lên khi đủ điều kiện: từ Lv.1 tới Lv.3 chủ vẫn duyệt 100% kết quả, nên lên cấp không nới cổng
  duyệt nào. Lv.4 và Lv.5 chỉ đánh dấu "đủ điều kiện", chủ bấm lên cấp (LUAT-CHUNG mục 7).
"""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

EXP_PASS_SCORE = 8
# Kỹ năng đã vững: chừng này phiếu liền đạt. Chỉ kỹ năng vững mới theo Lv.4, Lv.5 chủ cho vai.
CHUOI_KY_NANG_VUNG = 3

# Current level -> what the next level asks for.
LEVEL_GOALS: dict[int, dict[str, Any]] = {
    1: {"toi": 2, "exp": 3, "chuoi": 0, "ngay": 0, "chu_duyet": False,
        "dieu_kien": "3 phiếu đạt chuẩn (chấm chéo từ 8/10)"},
    2: {"toi": 3, "exp": 6, "chuoi": 3, "ngay": 0, "chu_duyet": False,
        "dieu_kien": "6 phiếu đạt chuẩn, 3 phiếu gần nhất liền đạt"},
    3: {"toi": 4, "exp": 0, "chuoi": 10, "ngay": 0, "chu_duyet": True,
        "dieu_kien": "10 phiếu liền đạt từ 8/10, chủ duyệt lên cấp"},
    4: {"toi": 5, "exp": 0, "chuoi": 0, "ngay": 14, "chu_duyet": True,
        "dieu_kien": "14 ngày liền không lỗi tới tay khách, chủ duyệt lên cấp"},
}


def experience_by_role(conn: sqlite3.Connection) -> dict[str, dict[str, int]]:
    """Role slug -> {"exp": passed tickets, "chuoi": trailing run of passes, "da_cham": graded tickets}."""
    rows = conn.execute(
        "SELECT assignee_slug, task_code, review_score FROM office_tasks "
        "WHERE review_score IS NOT NULL AND status != 'cancelled' ORDER BY task_code ASC"
    ).fetchall()
    scores: dict[str, list[int]] = {}
    for r in rows:
        slug = str(r[0] or "").strip().lower()
        if slug:
            scores.setdefault(slug, []).append(int(r[2]))
    out: dict[str, dict[str, int]] = {}
    for slug, seq in scores.items():
        streak = 0
        for s in reversed(seq):
            if s < EXP_PASS_SCORE:
                break
            streak += 1
        out[slug] = {"exp": sum(1 for s in seq if s >= EXP_PASS_SCORE), "chuoi": streak, "da_cham": len(seq)}
    return out


def level_progress(level: int, *, exp: int, chuoi: int, ngay: int) -> dict[str, Any]:
    """Progress from `level` to the next one: the bar's share, its short label and whether it is reached."""
    goal = LEVEL_GOALS.get(int(level))
    base = {"cap": int(level), "exp": exp, "chuoi_dat": chuoi, "ngay_sach": ngay}
    if goal is None:
        return {**base, "toi": None, "ty_le": 1.0, "du_dieu_kien": False, "chu_duyet": False,
                "dieu_kien": "Cấp cao nhất", "nhan": "Cấp cao nhất"}
    parts: list[float] = []
    labels: list[str] = []
    if goal["exp"]:
        parts.append(min(1.0, exp / goal["exp"]))
        labels.append(f"{min(exp, goal['exp'])}/{goal['exp']} EXP")
    if goal["chuoi"]:
        parts.append(min(1.0, chuoi / goal["chuoi"]))
        labels.append(f"liền {min(chuoi, goal['chuoi'])}/{goal['chuoi']}")
    if goal["ngay"]:
        parts.append(min(1.0, ngay / goal["ngay"]))
        labels.append(f"{min(ngay, goal['ngay'])}/{goal['ngay']} ngày sạch")
    reached = all(p >= 1.0 for p in parts)
    return {
        **base,
        "toi": goal["toi"],
        "can_exp": goal["exp"],
        "can_chuoi": goal["chuoi"],
        "can_ngay": goal["ngay"],
        "ty_le": round(min(parts), 3) if parts else 1.0,
        "du_dieu_kien": reached,
        "chu_duyet": bool(goal["chu_duyet"]),
        "dieu_kien": goal["dieu_kien"],
        "nhan": " · ".join(labels),
    }


def ngay_sach(tu: object, den: object) -> int:
    """Số ngày trọn từ lúc lên Lv.4 (sự cố thì vai bị hạ cấp và mốc bị xoá). Giờ không đọc được thì 0."""
    try:
        return max(0, (datetime.fromisoformat(str(den)) - datetime.fromisoformat(str(tu))).days)
    except (TypeError, ValueError):
        return 0


def role_progress(row: Any, experience: dict[str, dict[str, int]]) -> dict[str, Any]:
    """Progress of one `trust_ladder` row; the ticket record and the peer-review counters, whichever is ahead."""
    slug = str(row["agent_slug"])
    seen = experience.get(slug, {})
    exp = max(int(seen.get("exp", 0)), int(row["total_done_tasks"] or 0))
    chuoi = max(int(seen.get("chuoi", 0)), int(row["consecutive_pass_streak"] or 0))
    return level_progress(int(row["trust_level"]), exp=exp, chuoi=chuoi, ngay=int(row["clean_days_streak"] or 0))


def automatic_level(level: int, *, exp: int, chuoi: int, ngay: int) -> int:
    """The level a role reaches on its own (never past Lv.3, never down)."""
    current = int(level)
    while True:
        goal = LEVEL_GOALS.get(current)
        if goal is None or goal["chu_duyet"]:
            return current
        if not level_progress(current, exp=exp, chuoi=chuoi, ngay=ngay)["du_dieu_kien"]:
            return current
        current = int(goal["toi"])
