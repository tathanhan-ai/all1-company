"""Câu hỏi của nhân sự AI trên Telegram: hiện đủ lựa chọn, chủ bấm trả lời ngay (`ai_office.telegram_cau_hoi`).

all1 14/12/2026: bot chờ 45 giây rồi mới báo "có câu hỏi" kèm link, chủ trả lời trên web sau 78 giây nên Telegram không hề nhắn.
Nay mỗi câu hỏi là một thẻ gửi ngay: bấm lựa chọn (câu nhiều đáp án thì bấm từng ô), hết câu thì xem lại rồi bấm Gửi. Gửi là
bước thứ hai nên lỡ tay bấm một lựa chọn chưa trả lời gì. Câu đã trả lời ở nơi khác thì thẻ tự đóng.

`callback_data` là `h:<việc>:<mã câu hỏi không có "q-">`. Việc: `c<câu>-<ô>` chọn, `x<câu>` xong câu nhiều đáp án, `k<câu>` gõ ý
khác, `g` gửi, `l` chọn lại.
"""
from __future__ import annotations

import re
import urllib.parse
from typing import Any

from .security import redact_secrets
from .text_vn import nfc

CAU_CON_MO = ("pending", "cho_web")
MA_CAU_RE = re.compile(r"q-[0-9a-f]{6,32}")
NHAN_TOI_DA = 60
CHU_TOI_DA = 1500
GIU_THE = 100


def duong_cau_hoi(ma: str) -> str:
    return f"/api/v4/questions/{urllib.parse.quote(ma, safe='')}"


def _chu(v: Any) -> str:
    return redact_secrets(nfc(str(v or ""))).strip()


def the_moi(cau_hoi: dict[str, Any], tin: int | None = None) -> dict[str, Any]:
    """Trạng thái một thẻ: câu hỏi nguyên văn, các ô đã chọn (theo số ô), chữ chủ gõ."""
    return {
        "id": str(cau_hoi["question_id"]),
        "ten": str(cau_hoi.get("role_title") or "Nhân sự AI"),
        "cau": cau_hoi["questions"],
        "tep": len(cau_hoi.get("tep_kem") or []),
        "chon": [[] for _ in cau_hoi["questions"]],
        "go": ["" for _ in cau_hoi["questions"]],
        "buoc": 0,
        "tin": tin,
    }


def _tra_loi(the: dict[str, Any], i: int) -> str:
    """Câu trả lời thứ `i`, cùng cách ghép chữ với web (nhiều đáp án: dấu phẩy, hay chấm phẩy khi nhãn có dấu phẩy)."""
    nhan = [str(the["cau"][i]["options"][o]["label"]) for o in the["chon"][i]]
    chon = ("; " if any("," in n for n in nhan) else ", ").join(nhan)
    go = the["go"][i]
    return f"{chon} — Ghi chú: {go}" if chon and go else chon or go


def cac_tra_loi(the: dict[str, Any]) -> dict[str, str]:
    return {str(c["question"]): _tra_loi(the, i) for i, c in enumerate(the["cau"])}


def _nut(chu: str, viec: str, the: dict[str, Any]) -> dict[str, str]:
    return {"text": chu[:NHAN_TOI_DA], "callback_data": f"h:{viec}:{the['id'].removeprefix('q-')}"}


def ve(the: dict[str, Any], nut_web: list[dict[str, str]]) -> tuple[str, dict[str, Any]]:
    """Chữ và bàn phím của thẻ ở bước hiện tại."""
    n, i = len(the["cau"]), int(the["buoc"])
    xin_quyen = the["cau"][0].get("header") == "Xin quyền"
    dau = f"🔐 {the['ten']} xin quyền" if xin_quyen else f"❓ {the['ten']} hỏi anh/chị"
    if i >= n:
        dong = [f"{dau}\n", "Anh/chị chọn:"]
        for k, c in enumerate(the["cau"]):
            dong.append(f"\n{f'{k + 1}. ' if n > 1 else ''}{_chu(c['question'])[:300]}\n→ {_chu(_tra_loi(the, k))[:600]}")
        dong.append("\nChưa gửi. Bấm Gửi trả lời để gửi.")
        ban_phim = [[_nut("✅ Gửi trả lời", "g", the), _nut("↩️ Chọn lại", "l", the)]]
        return "\n".join(dong), {"inline_keyboard": ban_phim}
    c = the["cau"][i]
    cau = _chu(c["question"])
    dong = [dau + (f" (câu {i + 1}/{n})" if n > 1 else ""), "", cau if len(cau) <= CHU_TOI_DA else cau[:CHU_TOI_DA] + "… (xem đủ trên web)", ""]
    nhieu = bool(c.get("multiSelect"))
    ban_phim = []
    for o, lua in enumerate(c["options"]):
        dong.append(f"{o + 1}. {_chu(lua['label'])}" + (f"\n   {_chu(lua['description'])[:300]}" if lua.get("description") else ""))
        dau_o = ("☑️ " if o in the["chon"][i] else "⬜ ") if nhieu else f"{o + 1}. "
        ban_phim.append([_nut(dau_o + _chu(lua["label"]), f"c{i}-{o}", the)])
    if nhieu:
        dong.append("\nChọn được nhiều ô, xong thì bấm Xong câu này.")
        if the["chon"][i]:
            ban_phim.append([_nut("✅ Xong câu này", f"x{i}", the)])
    if the["tep"]:
        dong.append(f"\n📎 Có {the['tep']} tệp kèm, mở web để xem.")
    ban_phim.append([_nut("✍️ Ý khác", f"k{i}", the), *nut_web])
    return "\n".join(dong), {"inline_keyboard": ban_phim}


def bam(the: dict[str, Any], viec: str) -> str:
    """Áp một lần bấm vào thẻ. Trả `gui` (chủ bấm Gửi), `go:<câu>` (chờ gõ ý khác), `ve` (vẽ lại) hay `` (nút cũ, bỏ qua)."""
    n, i = len(the["cau"]), int(the["buoc"])
    if viec == "l":
        the.update(chon=[[] for _ in range(n)], go=["" for _ in range(n)], buoc=0)
        return "ve"
    if viec == "g":
        return "gui" if i >= n else ""
    m = re.fullmatch(r"([cxk])(\d)(?:-(\d))?", viec)
    if not m or int(m.group(2)) != i or i >= n:
        return ""
    c = the["cau"][i]
    if m.group(1) == "k":
        return f"go:{i}"
    if m.group(1) == "x":
        if not the["chon"][i]:
            return ""
        the["buoc"] = i + 1
        return "ve"
    o = int(m.group(3) or 99)
    if o >= len(c["options"]):
        return ""
    if c.get("multiSelect"):
        the["chon"][i] = sorted(set(the["chon"][i]) ^ {o})
    else:
        the["chon"][i], the["buoc"] = [o], i + 1
    return "ve"


def go_y_khac(the: dict[str, Any], i: int, chu: str) -> bool:
    """Chủ gõ ý khác cho câu `i`. Câu nhiều đáp án giữ các ô đã chọn và thêm ghi chú."""
    if int(the["buoc"]) != i or i >= len(the["cau"]):
        return False
    if not the["cau"][i].get("multiSelect"):
        the["chon"][i] = []
    the["go"][i] = nfc(chu).strip()[:1000]
    the["buoc"] = i + 1
    return True
