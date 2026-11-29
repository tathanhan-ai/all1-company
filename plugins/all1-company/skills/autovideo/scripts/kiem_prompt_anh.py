# -*- coding: utf-8 -*-
"""Rà một PROMPT ẢNH trước khi gửi cho công cụ tạo ảnh (không đụng tới ảnh hay mạng).

Kiểm ba thứ: (1) từ làm ảnh ra kiểu quảng cáo ("glass skin", "cinematic", "bokeh"...) còn lọt vào phần khẳng định,
(2) khối quan trọng còn thiếu (tỉ lệ khung, giữ mặt hai lần, nước ảnh phẳng-bẩn-nét sâu, cấm chữ, vật có màu,
tuổi người lớn...), (3) độ dài so với giới hạn của công cụ. Chạy được cho nhiều tệp một lượt.

Đây là phép rà thô, chỉ chỉ chỗ cần nhìn lại. Nó không biết ảnh ra sao: ảnh đã tạo phải xem bằng mắt ở 100% cạnh ảnh tham chiếu.
Chỉ rà prompt ẢNH (không rà prompt video).

Đầu vào: tệp .json/.txt/.md chứa prompt (JSON kiểu khung 14 khối, hoặc văn bản thường). Tệp kiểu prompts/C01.txt có hai phần
"Prompt ảnh:" và "Prompt video:" thì chỉ lấy phần ảnh. Dấu "-" đọc từ bàn phím/pipe.
Mức: LỖI (nên sửa chắc chắn), CẢNH BÁO (rất nên sửa), GỢI Ý (cân nhắc). Mã thoát 0; chỉ 3 khi thêm --nghiem và còn LỖI/CẢNH BÁO.
"""
from __future__ import annotations

import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

VI_DU = """Ví dụ:
  python kiem_prompt_anh.py prompts/C01.txt --toi-da 3700            # prompt ảnh cho Flow (<= ~3.700 ký tự)
  python kiem_prompt_anh.py prompts/*.txt -o kiem-prompt.json          # nhiều tệp, ghi kết quả JSON
  python kiem_prompt_anh.py anh-neo.json --khong-tham-chieu            # tạo ảnh neo, chưa có ảnh tham chiếu mặt
  python kiem_prompt_anh.py anh-dien-anh.txt --che-do dien-anh         # kiểu điện ảnh: bỏ luật 'nước ảnh điện thoại'"""

# ----------------------------------------------------------------------------
# Từ điển
# ----------------------------------------------------------------------------

# nhóm: (danh sách từ, lý do + cách sửa)
TU_CAM = [
    (["glass skin", "dewy", "radiant", "glowing", "luminous", "flawless", "poreless", "micro-luminosity", "porcelain",
      "airbrushed", "beauty filter"],
     "ra da nhựa, da phát sáng. Dùng 'visible pores, patchy shine, unretouched'"),
    (["cinematic", "editorial", "magazine quality", "glamour", "professional photography", "stock photo", "masterpiece"],
     "ra ảnh quảng cáo. Bỏ; muốn kiểu điện ảnh thì dùng --che-do dien-anh"),
    (["85mm", "f/1.4", "f/1.8", "8k", "ultra-detailed", "ultra detailed", "portrait mode", "dslr", "bokeh", "background blur",
      "shallow depth of field"],
     "ra ảnh studio và xóa phông. Dùng câu khẳng định: hậu cảnh 'as sharp as the face', kể tên 3 vật"),
    (["golden hour", "rim light", "backlight", "softbox", "studio lighting", "dramatic lighting"],
     "ánh sáng nghệ thuật lộ AI. Dùng 'plain ambient daylight, flat lighting'"),
    (["film grain", "noise", "jpeg artifacts", "grainy"],
     "ảnh điện thoại thật rất sạch; thêm vào làm ảnh vỡ và bẩn. Dùng 'CLEAN and sharp phone image'"),
    (["no makeup"], "kết quả thường tệ hơn. Dùng 'light minimal makeup'"),
    (["camera app", "default camera", "camera interface"],
     "công cụ vẽ luôn giao diện app. Tả kết quả là 'an ordinary photograph taken with an iPhone', không nhắc chữ 'app'"),
    (["tripod"], "công cụ vẽ chân máy vào hình. Bỏ"),
    (["beautiful", "stunning", "gorgeous", "perfect"],
     "từ khen không giúp công cụ. Thay bằng chi tiết cụ thể (cơ mặt, vật, ánh sáng)"),
]

TU_TRE_EM = ["child", "children", "kid", "kids", "teen", "teens", "teenager", "schoolgirl", "schoolboy", "underage", "minor",
             "toddler", "baby", "little girl", "little boy", "preteen", "infant"]

# các mục của khối nước ảnh: (khóa, regex, mô tả mục thiếu)
MUC_NUOC_ANH = [
    ("phang", r"\bflat\b", "ánh sáng/mặt PHẲNG (flatness_rule: 'FLAT phone-HDR look', không bóng điêu khắc)"),
    ("mau_ban", r"dirty colou?r|colou?r cast|desaturated|low contrast", "màu hơi BẨN, tương phản thấp (dirty_color_rule)"),
    ("bong_loang", r"(uneven|patchy)[^.]{0,60}(shine|specular)|(shine|specular)[^.]{0,60}(uneven|patchy)", "da bóng LOANG LỔ (uneven_shine)"),
    ("net_sau", r"in focus|as sharp as|deep focus|sharp as", "hậu cảnh NÉT cả khung, kể tên vật (background_sharpness)"),
    ("sach", r"\bclean\b|no (visible )?(film )?(grain|noise)", "ảnh SẠCH, không grain/noise (quality)"),
    ("vignette", r"vignette", "không tối góc (no_vignette)"),
]

MAU = ["red", "orange", "yellow", "mustard", "green", "blue", "pink", "purple", "violet", "turquoise", "beige", "brown", "maroon",
       "navy", "cream", "teal", "lime", "coral", "burgundy", "olive", "lavender", "magenta"]

RE_PHU_DINH = re.compile(r"\b(no|not|never|without|nor|neither|avoid|none|isn't|isnt|doesn't|don't|cannot|can't|zero)\b", re.I)
RE_NGAT_CAU = re.compile(r"[.;:!?\n]")

RE_MAT_NEO = re.compile(r"exact same person|identical face|same face|face must match|match(?:es)? the attached reference|"
                        r"only source (?:for|of) (?:her|his|their|the) face|identical to the (?:attached )?reference", re.I)
RE_THAM_CHIEU = re.compile(r"reference|attached", re.I)
RE_TI_LE = re.compile(r"aspect ratio|portrait orientation|vertical|taller than wide|\b9\s*:\s*16\b|\b4\s*:\s*5\b|\b3\s*:\s*4\b|"
                      r"\b16\s*:\s*9\b|\b1\s*:\s*1\b|\b2\s*:\s*3\b|\b3\s*:\s*2\b|landscape|square|horizontal", re.I)
RE_CAM_CHU = re.compile(r"\b(no|nothing|never|without)\b[^.]{0,80}(writing|text|logo|letters|brand)", re.I)
RE_NGUOI = re.compile(r"\b(man|woman|girl|boy|person|people|he|she|his|her|him|they|their)\b", re.I)
RE_TUOI = re.compile(r"\b(\d{1,2})[\s-]*(?:years?[\s-]*old|yo|y/o)\b", re.I)
RE_NGUOI_LON = re.compile(r"\badult\b", re.I)
RE_CHI_DA = re.compile(r"\b(neck|shoulders?|arms?|forearms?|chest|collarbones?|legs?|thighs?|stomach|midriff|hands?|cleavage|back)\b", re.I)
RE_DA_DONG_BO = re.compile(r"same (real )?(texture|pores)|never smoother|exactly the same|same pores", re.I)
RE_TAY = re.compile(r"\b(hands?|fingers?|holding|holds|holding|grip|gripping|gripped)\b", re.I)
RE_NAM_NGON = re.compile(r"five fingers|5 fingers", re.I)
RE_ANH_CHUP = re.compile(r"not a screenshot|final photograph", re.I)
RE_DIEN_THOAI = re.compile(r"iphone|smartphone|phone", re.I)
RE_FLASH = re.compile(r"\bflash\b", re.I)
RE_FLASH_HE_QUA = re.compile(r"hard (dark )?shadow|blown[\s-]?out", re.I)

NEG_YEU_TO = [
    ("film grain", "grain/noise"), ("background blur", "xóa phông"), ("cinematic", "kiểu điện ảnh"), ("glass skin", "da bóng"),
    ("golden hour", "giờ vàng"), ("vignette", "tối góc"),
]


# ----------------------------------------------------------------------------
# Đọc và tách prompt
# ----------------------------------------------------------------------------


def _lam_phang(o, duong=""):
    """Duyệt JSON, trả (đường_dẫn_khóa, giá_trị_chữ)."""
    if isinstance(o, dict):
        for k, v in o.items():
            yield from _lam_phang(v, (duong + "/" + str(k)) if duong else str(k))
    elif isinstance(o, list):
        for v in o:
            yield from _lam_phang(v, duong)
    else:
        yield duong, str(o)


def _thu_json(chu):
    chu = chu.strip()
    ung = [chu]
    a, b = chu.find("{"), chu.rfind("}")
    if 0 <= a < b:
        ung.append(chu[a:b + 1])
    for khoi in re.findall(r"```(?:json)?\s*(.*?)```", chu, re.S):
        ung.append(khoi.strip())
    ung.sort(key=len, reverse=True)
    for u in ung:
        if u.startswith("{"):
            try:
                j = json.loads(u)
                if isinstance(j, dict):
                    return j
            except Exception:
                continue
    return None


def doc_noi_dung(duong_dan):
    if duong_dan == "-":
        return sys.stdin.read()
    C.phai_co_tep(duong_dan, "tệp prompt")
    with open(duong_dan, "r", encoding="utf-8-sig", errors="replace") as f:
        return f.read()


def chi_lay_phan_anh(chu):
    """Tệp có 'Prompt ảnh:' ... 'Prompt video:' thì chỉ lấy phần ảnh."""
    m = re.search(r"(?im)^\s*(?:#+\s*)?prompt\s+ảnh\s*[:：]\s*", chu)
    if not m:
        return chu
    sau = chu[m.end():]
    k = re.search(r"(?im)^\s*(?:#+\s*)?(?:prompt\s+video|công\s*cụ|thông\s*số)\s*[:：]", sau)
    return sau[:k.start()] if k else sau


def tach(chu):
    """Trả dict: duong (danh sách (đường, giá trị)), dang ('json'|'chu'), khang_dinh, phu_dinh, nuoc_anh, canh, rang_buoc_cuoi, co_khoi_look."""
    chu = chi_lay_phan_anh(chu)
    j = _thu_json(chu)
    if j is not None:
        muc = list(_lam_phang(j))
        kd = [(d, v) for d, v in muc if "NEGATIVE" not in d.upper()]
        pd = " ".join(v for d, v in muc if "NEGATIVE" in d.upper())
        look = "\n".join(v for d, v in kd if "PHOTO_LOOK" in d.upper() or "PHOTOLOOK" in d.upper())
        canh = "\n".join(v for d, v in kd if "SCENE" in d.upper())
        rb = [v for d, v in kd if "CONSTRAINT" in d.upper()]
        van = "\n".join("%s: %s" % (d.split("/")[-1], v) for d, v in kd)
        return {"dang": "json", "khang_dinh": van, "phu_dinh": pd, "nuoc_anh": look or van, "co_khoi_look": bool(look),
                "canh": canh or van, "rang_buoc_cuoi": rb[-1] if rb else van[-500:], "tong_chu": chu,
                "do_dai_gon": len(json.dumps(j, ensure_ascii=False, separators=(",", ":")))}
    # văn bản thường: tách phần negative ở dòng bắt đầu bằng "Negative..."
    m = re.search(r"(?im)^\s*(negative(?:\s+prompt)?|không\s+muốn)\s*[:：]", chu)
    kd = chu[:m.start()] if m else chu
    pd = chu[m.end():] if m else ""
    return {"dang": "chu", "khang_dinh": kd, "phu_dinh": pd, "nuoc_anh": kd, "co_khoi_look": bool(re.search(r"photo[_ ]?look", kd, re.I)),
            "canh": kd, "rang_buoc_cuoi": kd[-500:], "tong_chu": chu}


# ----------------------------------------------------------------------------
# Các phép kiểm
# ----------------------------------------------------------------------------


def bi_phu_dinh(van, vt):
    """Từ ở vị trí vt có nằm trong mệnh đề phủ định ('no X', 'NOT X'...) không."""
    dau = max([van.rfind(c, 0, vt) for c in ".;:!?\n"] + [-1]) + 1
    dau = max(dau, vt - 90)
    return bool(RE_PHU_DINH.search(van[dau:vt]))


def tim_tu(van, tu):
    mau = re.compile(r"(?<![\w/])" + re.escape(tu) + r"(?![\w])", re.I)
    ra = []
    for m in mau.finditer(van):
        ra.append((m.start(), bi_phu_dinh(van, m.start())))
    return ra


def kiem(chu, che_do="chan-that", co_tham_chieu=True, toi_da=0):
    t = tach(chu)
    kd = t["khang_dinh"]
    van_thuong = kd.lower()
    loi, canh_bao, goi_y = [], [], []

    def them(ds, ma, noi_dung, cach=""):
        ds.append({"ma": ma, "noi_dung": noi_dung, "cach_sua": cach})

    # --- độ dài (JSON đếm ở dạng nén gọn một dòng: dán vào công cụ ở dạng đó, đừng thụt dòng)
    n = t.get("do_dai_gon") or len(chu.strip())
    n_tho = len(chu.strip())
    if toi_da and n > toi_da:
        them(loi, "do_dai", "Prompt dài %d ký tự%s, vượt giới hạn %d." % (n, " (nén gọn một dòng)" if t.get("do_dai_gon") else "", toi_da),
             "Rút: bỏ khối không dùng, dùng nước ảnh gọn, bỏ dòng 12_CONSTRAINTS không đánh dấu ★ (xem phong-cach/khung-prompt-anh-chan-that.md, bản rút gọn).")
    elif toi_da and n_tho > toi_da and t.get("do_dai_gon"):
        them(goi_y, "do_dai", "Bản thụt dòng dài %d ký tự (vượt %d); bản nén gọn %d thì vừa." % (n_tho, toi_da, n),
             "Dán JSON dạng nén gọn một dòng (không thụt dòng) để khỏi vượt giới hạn.")
    elif not toi_da and n > 3700:
        them(goi_y, "do_dai", "Prompt dài %d ký tự." % n, "Flow chỉ nhận prompt ảnh ≤ ~3.700 ký tự; chạy lại với --toi-da 3700 nếu dùng Flow.")

    # --- chỗ trống của khung chưa điền
    so_trong = chu.count("⟨")
    if so_trong:
        them(loi, "chua_dien", "Còn %d chỗ ⟨…⟩ của khung chưa điền." % so_trong,
             "Điền hoặc xóa hẳn khối không dùng; công cụ sẽ vẽ luôn chữ trong ngoặc nếu để nguyên.")

    # --- tỉ lệ khung
    if not RE_TI_LE.search(kd):
        them(loi, "khung_doc", "Chưa nói tỉ lệ khung hình.",
             "Thêm khối 0_OUTPUT_FORMAT ('ASPECT RATIO 9:16 VERTICAL PORTRAIT ... taller than wide'). Không ghi thì hay ra ảnh vuông.")

    # --- trẻ em / tuổi
    for tu in TU_TRE_EM:
        for vt, phu in tim_tu(kd, tu):
            if not phu:
                them(loi, "tre_em", "Có từ chỉ trẻ em hoặc thiếu niên: '%s'." % tu,
                     "Không tạo ảnh chân thật của trẻ em; nhân vật phải là người lớn (xem references/luat-chung.md). Công cụ cũng hay chặn.")
                break
    for m in RE_TUOI.finditer(kd):
        if int(m.group(1)) < 18 and not bi_phu_dinh(kd, m.start()):
            them(loi, "tuoi", "Tuổi ghi trong prompt là %s (dưới 18)." % m.group(1), "Nhân vật chân thật phải là người lớn, ghi tuổi từ 20 trở lên.")
    if RE_NGUOI.search(kd) and not RE_NGUOI_LON.search(kd) and not any(int(x) >= 18 for x in RE_TUOI.findall(kd)):
        them(canh_bao, "nguoi_lon", "Có người trong ảnh nhưng chưa ghi tuổi người lớn.", "Ghi rõ, ví dụ 'a 28-year-old woman', và dòng 'adult ..., fully clothed' trong 12_CONSTRAINTS.")

    # --- giữ mặt
    if co_tham_chieu:
        if RE_THAM_CHIEU.search(kd):
            so_lan = len(RE_MAT_NEO.findall(kd))
            if so_lan == 0:
                them(loi, "giu_mat", "Có nhắc ảnh tham chiếu nhưng không có lệnh giữ mặt.",
                     "Thêm khối 1_FACE_MOST_IMPORTANT ('Use the attached reference image as the ONLY source for her face ... EXACT SAME PERSON').")
            elif so_lan == 1:
                them(canh_bao, "giu_mat_2", "Mới nhắc giữ mặt một lần.", "Nhắc lại ở dòng cuối 12_CONSTRAINTS (FINAL REMINDER, HIGHEST PRIORITY).")
            cuoi = t["rang_buoc_cuoi"]
            if so_lan >= 1 and not (re.search(r"face", cuoi, re.I) and RE_THAM_CHIEU.search(cuoi)):
                them(canh_bao, "nhac_cuoi", "Dòng ràng buộc cuối chưa nhắc lại mặt.",
                     "Dòng cuối của 12_CONSTRAINTS nên là FINAL REMINDER về mặt kèm 2–3 đặc điểm dễ trôi nhất.")
        else:
            them(goi_y, "khong_tham_chieu", "Prompt không nhắc ảnh tham chiếu mặt.",
                 "Đang tạo ảnh neo thì bình thường (dùng --khong-tham-chieu để tắt gợi ý này); còn lại nên đính ảnh tham chiếu.")

    # --- cấm chữ
    if not RE_CAM_CHU.search(kd):
        them(canh_bao, "cam_chu", "Chưa có câu cấm chữ trong ảnh.",
             "Thêm no_writing_rule ('NOTHING in the frame carries readable writing ... no logo, no brand name, no numbers').")

    if che_do == "chan-that":
        # --- từ cấm (chỉ trong phần khẳng định, bỏ qua ngữ cảnh phủ định)
        for ds, ly_do in TU_CAM:
            thay = []
            for tu in ds:
                dem = sum(1 for _, phu in tim_tu(kd, tu) if not phu)
                if dem:
                    thay.append("%s×%d" % (tu, dem) if dem > 1 else tu)
            if thay:
                them(canh_bao, "tu_cam", "Còn từ nên tránh trong phần khẳng định: %s." % ", ".join(thay), ly_do)

        # --- khối nước ảnh
        look = t["nuoc_anh"]
        if not t["co_khoi_look"]:
            them(canh_bao, "khoi_look", "Không thấy khối PHOTO_LOOK riêng (rà các mục nước ảnh trên toàn prompt).",
                 "Dán một trong ba công thức ở phong-cach/chan-that-dien-thoai.md mục 3 (hoặc bản gọn trong khung-prompt-anh-chan-that.md).")
        thieu = [mo_ta for k, mau, mo_ta in MUC_NUOC_ANH if not re.search(mau, look, re.I)]
        if len(thieu) == len(MUC_NUOC_ANH):
            them(loi, "nuoc_anh", "Không có mục nước ảnh nào (phẳng, bẩn, loang, nét sâu, sạch, không tối góc).",
                 "Thiếu cả khối là ảnh nghiêng về kiểu quảng cáo. Dán nguyên một công thức PHOTO_LOOK.")
        elif thieu:
            them(canh_bao, "nuoc_anh", "Khối nước ảnh còn thiếu: " + "; ".join(thieu) + ".", "Thiếu một mục con là ảnh nghiêng về kiểu quảng cáo; dán đủ mục.")
        if any(bi is False for _, bi in tim_tu(kd, "flash")) and not RE_FLASH_HE_QUA.search(kd):
            them(canh_bao, "flash_suong", "Có nhắc flash nhưng không tả hệ quả nhìn thấy được.",
                 "Thêm 'flash_PROVE_IT': bóng đen gắt in trên tường phía sau, trán và mũi cháy trắng, xa hai mét rơi vào đen.")

        # --- vật có màu
        canh = t["canh"]
        dem_mau = sum(len(re.findall(r"\b" + c + r"\b", canh, re.I)) for c in MAU)
        if dem_mau < 4:
            them(canh_bao, "vat_mau", "Bối cảnh mới nhắc %d màu cụ thể (cần kể tên ≥ 4 vật có màu)." % dem_mau,
                 "Ví dụ: a RED jacket, a MUSTARD-YELLOW shirt, a small GREEN plant, a PINK towel. Thiếu thì ảnh một tông.")

        # --- da đồng bộ, tay, ảnh chụp
        if RE_CHI_DA.search(kd) and not RE_DA_DONG_BO.search(kd):
            them(goi_y, "da_thanh", "Có vùng da ngoài mặt nhưng chưa có khối da đồng bộ.",
                 "Thêm 5_REAL_SKIN_TEXTURE_EVERYWHERE: da cổ, vai, tay phải có lỗ chân lông như mặt, không mịn bóng hơn.")
        if RE_TAY.search(kd) and not RE_NAM_NGON.search(kd):
            them(goi_y, "tay", "Có nhắc tay hoặc cầm đồ nhưng chưa ghi số ngón.", "Thêm 'exactly five fingers' (khối 4_ARM_AND_HAND_RULE).")
        if RE_DIEN_THOAI.search(kd) and not RE_ANH_CHUP.search(kd):
            them(goi_y, "anh_chup", "Chưa nói đây là ảnh thành phẩm, không phải ảnh màn hình.",
                 "Thêm vào 12_CONSTRAINTS: 'this is the final photograph itself, NOT a screenshot, NOT a phone screen, NOT a camera app interface'.")

        # --- negative
        pd = t["phu_dinh"].lower()
        if not pd.strip():
            them(goi_y, "negative", "Chưa có phần negative.", "Negative là lớp yếu nhưng nên có: dán nhóm LÕI + NƯỚC ẢNH từ phong-cach/negative-anh-chan-that.md.")
        else:
            thieu_neg = [mo for tu, mo in NEG_YEU_TO if tu not in pd]
            if len(thieu_neg) >= 3:
                them(goi_y, "negative_nuoc_anh", "Negative thiếu nhóm nước ảnh (%s)." % ", ".join(thieu_neg), "Dán nhóm NƯỚC ẢNH ở phong-cach/negative-anh-chan-that.md.")

    return {"so_ky_tu": n, "so_ky_tu_tho": n_tho, "dang": t["dang"], "loi": loi, "canh_bao": canh_bao, "goi_y": goi_y}


# ----------------------------------------------------------------------------
# Chạy
# ----------------------------------------------------------------------------


def in_ket_qua(ten, kq):
    C.in_("== %s (%d ký tự%s, %s) ==" % (ten, kq["so_ky_tu"], " nén gọn" if kq["dang"] == "json" else "",
                                        "JSON" if kq["dang"] == "json" else "văn bản thường"))
    nhan = (("loi", "✗ LỖI"), ("canh_bao", "! CẢNH BÁO"), ("goi_y", "i GỢI Ý"))
    co = False
    for khoa, tieu_de in nhan:
        if kq[khoa]:
            co = True
            C.in_("%s (%d)" % (tieu_de, len(kq[khoa])))
            for d in kq[khoa]:
                C.in_("  [%s] %s" % (d["ma"], d["noi_dung"]))
                if d["cach_sua"]:
                    C.in_("      → " + d["cach_sua"])
    if not co:
        C.in_("Không thấy vấn đề nào ở mức rà thô.")


def main():
    ap = C.tao_parser(__doc__, VI_DU)
    ap.add_argument("tep", nargs="+", help="tệp prompt ảnh (.json, .txt, .md); '-' để đọc từ bàn phím")
    ap.add_argument("--che-do", choices=["chan-that", "dien-anh"], default="chan-that",
                    help="chan-that (mặc định): luật ảnh điện thoại thật; dien-anh: bỏ luật từ cấm và nước ảnh, chỉ kiểm tỉ lệ, giữ mặt, cấm chữ, tuổi, độ dài")
    ap.add_argument("--khong-tham-chieu", action="store_true", help="đang tạo ảnh neo từ mô tả, chưa có ảnh tham chiếu mặt: bỏ kiểm giữ mặt")
    ap.add_argument("--toi-da", type=int, default=0, help="giới hạn ký tự của công cụ (Flow: 3700); vượt thì báo LỖI")
    ap.add_argument("-o", "--ra", default="", help="ghi kết quả JSON ra tệp này")
    ap.add_argument("--nghiem", action="store_true", help="còn LỖI hoặc CẢNH BÁO thì thoát mã 3 (mặc định luôn thoát 0)")
    a = ap.parse_args()

    tat_ca = {}
    ok = True
    for tep in a.tep:
        chu = doc_noi_dung(tep)
        if not chu.strip():
            C.canh_bao("Tệp rỗng: %s" % tep)
            continue
        kq = kiem(chu, che_do=a.che_do, co_tham_chieu=not a.khong_tham_chieu, toi_da=a.toi_da)
        tat_ca[tep] = kq
        in_ket_qua(tep, kq)
        if kq["loi"] or kq["canh_bao"]:
            ok = False
    if len(tat_ca) > 1:
        C.in_("\nTỔNG: %d tệp, %d còn LỖI, %d còn CẢNH BÁO" % (len(tat_ca), sum(1 for k in tat_ca.values() if k["loi"]),
                                                              sum(1 for k in tat_ca.values() if k["canh_bao"])))
    if a.ra:
        C.ghi_json(a.ra, tat_ca)
        C.in_("Đã ghi: " + a.ra)
    C.in_("KẾT LUẬN: " + ("không có LỖI hay CẢNH BÁO; xem ảnh bằng mắt ở 100% trước khi chốt." if ok
                          else "còn LỖI/CẢNH BÁO ở trên; sửa rồi chạy lại. Đây là phép rà thô, không thay mắt nhìn ảnh."))
    C.thoat_theo(ok, a.nghiem)


if __name__ == "__main__":
    main()
