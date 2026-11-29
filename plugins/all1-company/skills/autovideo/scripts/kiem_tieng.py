# -*- coding: utf-8 -*-
"""Kiểm tiếng của clip hoặc master: khoảng lặng, tiếng vấp/lặp, và "tiếng thừa" quanh chỗ nối clip.

Vì sao cần: clip AI hay có (1) khoảng lặng ngắt mạch giữa câu, (2) từ bị lặp/vấp mà bộ chép lời chuẩn hay gộp mất ("ngồi ngồi" thành "ngồi"),
(3) mẩu tiếng thừa của cảnh bên cạnh (một âm tiết, hơi thở, tiếng nền) lọt vào đầu/cuối đoạn khi cắt, hoặc cắt giữa một từ.
Whisper chép lời "sạch" không phát hiện được những lỗi này, nên phải đo.

Ba phần kiểm, bật tùy dữ liệu bạn đưa:
  A. Khoảng lặng (luôn chạy): dùng RMS cửa sổ 20 ms, ngưỡng thích nghi = max(-47 dBFS, đỉnh P95 - 24 dB).
     Báo lặng đầu/cuối và mọi khoảng lặng >= --lang-toi-thieu giữa lời.
  B. Từ lặp/vấp (cần mốc từ):  --moc-tu words.json (từ moc_tu.py)   hoặc   --chep (script tự chép; thêm --cham nghe nửa tốc độ để lộ lặp).
     Báo từ lặp liền kề, cụm hai từ lặp, tiếng đệm (ờ, ừm, uh...), và khoảng hở giữa hai từ > --ho-toi-da giây.
  C. Chỗ nối (cần biết chỗ nối):  --moc-clip moc-clip.json (do dung_clip.py ghi)  hoặc  --chi-noi 4.5,9.5,...
     Đo RMS cửa sổ 50 ms trong +-0,5 s quanh mỗi chỗ nối và báo: nhảy mức đột ngột (>= 12 dB), mẩu tiếng thừa cô lập sát chỗ nối
     (một đoạn tiếng <= 0,25 s tách khỏi lời chính bởi >= 0,15 s im), nền tiếng nhảy (>= 8 dB), và nếu có mốc từ thì cả "cắt giữa từ".

Đây là phép đo THÔ để chỉ ra chỗ cần nghe lại, không thay cho tai người. Chỗ nào bị báo thì nghe đoạn đó rồi mới quyết định sửa
(dịch điểm cắt, --duoi-tieng ở dung_clip.py, hoặc tạo lại clip).

Ví dụ:
    python kiem_tieng.py clip.mp4
    python kiem_tieng.py master.mp4 --moc-clip dung/moc-clip.json --moc-tu master-moc-tu.json
    python kiem_tieng.py clip.mp4 --chep --cham --mo-hinh small
    python kiem_tieng.py master.mp4 --chi-noi 6.4,11.2 -o kiem-tieng.json

Cần: ffmpeg + numpy; faster-whisper chỉ khi dùng --chep.
"""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np
except Exception:
    np = None

TIENG_DEM = {"ờ", "ừ", "ừm", "ư", "à", "ơ", "hừm", "ưm", "ờm", "ơm", "um", "uh", "er", "erm", "hmm", "uhm", "ah"}
SR = 16000


def cac_doan(co):
    """Mảng bool -> danh sách (bắt_đầu, kết_thúc_không_gồm) các đoạn liên tiếp True."""
    ds = []
    i, n = 0, len(co)
    while i < n:
        if co[i]:
            j = i
            while j < n and co[j]:
                j += 1
            ds.append((i, j))
            i = j
        else:
            i += 1
    return ds


def dat_nguong(rms_db, thu_cong=None):
    if thu_cong is not None:
        return thu_cong
    p95 = float(np.percentile(rms_db, 95)) if len(rms_db) else -60.0
    return max(-47.0, p95 - 24.0)


def kiem_lang(x, a):
    hop = 0.02
    r = C.rms_cua_so(x, SR, hop)
    if len(r) == 0:
        return {"loi": "không có tiếng"}, []
    thr = dat_nguong(r, a.nguong_db)
    v = r > thr
    # lấp lỗ hổng ngắn < 80 ms
    for i0, i1 in cac_doan(~v):
        if (i1 - i0) * hop < 0.08 and i0 > 0 and i1 < len(v):
            v[i0:i1] = True
    dv = cac_doan(v)
    if not dv:
        return {"nguong_db": round(thr, 1), "co_tieng": False}, ["Không có đoạn nào vượt ngưỡng: tiếng gần như im lặng."]
    dau, cuoi = dv[0][0] * hop, dv[-1][1] * hop
    dai = len(r) * hop
    van_de = []
    khoang = []
    for k in range(len(dv) - 1):
        g0, g1 = dv[k][1] * hop, dv[k + 1][0] * hop
        if g1 - g0 >= a.lang_toi_thieu:
            khoang.append({"tu": round(g0, 2), "den": round(g1, 2), "dai": round(g1 - g0, 2)})
    if dau > 0.4:
        van_de.append("lặng đầu %.2f s (tiếng bắt đầu muộn)" % dau)
    if dai - cuoi > 0.8:
        van_de.append("lặng cuối %.2f s" % (dai - cuoi))
    for g in khoang:
        if g["dai"] >= 0.6:
            van_de.append("khoảng lặng dài %.2f s ở giây %.2f-%.2f" % (g["dai"], g["tu"], g["den"]))
    return {"nguong_db": round(thr, 1), "co_tieng": True, "tieng_tu": round(dau, 2), "tieng_den": round(cuoi, 2), "dai": round(dai, 2),
            "khoang_lang": khoang, "p95_db": round(float(np.percentile(r, 95)), 1)}, van_de


def kiem_tu(tu, a):
    van_de, chi_tiet = [], {"lap": [], "lap_cum": [], "tieng_dem": [], "ho": []}
    khoa = [C.chuan_hoa_tu(w["w"]) for w in tu]
    for i in range(1, len(tu)):
        if khoa[i] and khoa[i] == khoa[i - 1]:
            chi_tiet["lap"].append({"tu": tu[i]["w"], "t": round(tu[i]["s"], 2)})
            van_de.append("từ lặp liền kề '%s %s' ở giây %.2f" % (tu[i - 1]["w"], tu[i]["w"], tu[i]["s"]))
    for i in range(3, len(tu)):
        if khoa[i] and khoa[i - 1] and khoa[i] == khoa[i - 2] and khoa[i - 1] == khoa[i - 3] and khoa[i] != khoa[i - 1]:
            chi_tiet["lap_cum"].append({"cum": "%s %s" % (tu[i - 1]["w"], tu[i]["w"]), "t": round(tu[i - 1]["s"], 2)})
            van_de.append("cụm lặp '%s %s' ở giây %.2f" % (tu[i - 1]["w"], tu[i]["w"], tu[i - 1]["s"]))
    for w, k in zip(tu, khoa):
        if k in TIENG_DEM:
            chi_tiet["tieng_dem"].append({"tu": w["w"], "t": round(w["s"], 2)})
            van_de.append("tiếng đệm/ngập ngừng '%s' ở giây %.2f" % (w["w"], w["s"]))
    for i in range(1, len(tu)):
        g = tu[i]["s"] - tu[i - 1]["e"]
        if g > a.ho_toi_da:
            chi_tiet["ho"].append({"giua": "%s > %s" % (tu[i - 1]["w"], tu[i]["w"]), "t": round(tu[i - 1]["e"], 2), "dai": round(g, 2)})
            van_de.append("hở %.2f s giữa '%s' và '%s' (giây %.2f)" % (g, tu[i - 1]["w"], tu[i]["w"], tu[i - 1]["e"]))
    return chi_tiet, van_de


def db_doan(x, a, b):
    i0, i1 = max(0, int(a * SR)), min(len(x), int(b * SR))
    if i1 - i0 < 8:
        return -90.0
    return C.db(float(np.sqrt(np.mean(x[i0:i1].astype(np.float64) ** 2))), 1e-5)


def kiem_noi(x, t, thr, p90, tu, a):
    """Phân tích một chỗ nối tại giây t. Trả (số liệu, danh sách vấn đề)."""
    cs = a.cua_so
    n = int(round(a.vung_xet / cs))
    trai = [db_doan(x, t - (n - k) * cs, t - (n - k - 1) * cs) for k in range(n)]    # n cửa sổ trước chỗ nối (cuối cùng sát t)
    phai = [db_doan(x, t + k * cs, t + (k + 1) * cs) for k in range(n)]
    vt = [d > thr for d in trai]
    vp = [d > thr for d in phai]
    vd = []
    # nhảy mức
    nhay = abs(phai[0] - trai[-1])
    if nhay >= 12 and max(phai[0], trai[-1]) > thr:
        vd.append("nhảy mức %.0f dB ngay tại chỗ nối (%.0f -> %.0f dB)" % (nhay, trai[-1], phai[0]))
    maxlen = int(round(0.25 / cs))
    gap = int(round(0.15 / cs))
    # mẩu tiếng thừa cuối đoạn trước: run voiced kết thúc sát chỗ nối, ngắn, cô lập
    if vt[-1]:
        j = n - 1
        while j >= 0 and vt[j]:
            j -= 1
        dai_run = n - 1 - j
        truoc = vt[max(0, j - gap + 1):j + 1]
        if dai_run <= maxlen and j >= gap - 1 and not any(truoc) and len(truoc) == gap:
            vd.append("mẩu tiếng thừa CUỐI đoạn trước: %.2f s tiếng cô lập sát chỗ nối (im %.2f s trước nó)" % (dai_run * cs, gap * cs))
    # mẩu tiếng thừa đầu đoạn sau
    if vp[0]:
        j = 0
        while j < n and vp[j]:
            j += 1
        sau = vp[j:j + gap]
        if j <= maxlen and len(sau) == gap and not any(sau):
            vd.append("mẩu tiếng thừa ĐẦU đoạn sau: %.2f s tiếng cô lập sát chỗ nối rồi im %.2f s" % (j * cs, gap * cs))
    # nền tiếng
    nen_t = [d for d, v in zip(trai, vt) if not v]
    nen_p = [d for d, v in zip(phai, vp) if not v]
    if len(nen_t) >= 3 and len(nen_p) >= 3:
        ch = float(np.median(nen_p) - np.median(nen_t))
        if abs(ch) >= 8:
            vd.append("nền tiếng nhảy %+.0f dB (%.0f -> %.0f dB): tiếng nền/phòng khác nhau hai bên" % (ch, np.median(nen_t), np.median(nen_p)))
    # cắt giữa từ (cần mốc từ)
    cat_giua = None
    for w in tu or []:
        if w["s"] + 0.03 < t < w["e"] - 0.03:
            cat_giua = w["w"]
            vd.append("CẮT GIỮA TỪ '%s' (%.2f-%.2f)" % (w["w"], w["s"], w["e"]))
            break
    to_tai_cat = (trai[-1] > p90 - 12 and phai[0] > p90 - 12)
    so = {"t": round(t, 3), "rms_truoc_db": [round(d, 0) for d in trai], "rms_sau_db": [round(d, 0) for d in phai],
          "nhay_muc_db": round(nhay, 1), "cat_giua_tu": cat_giua, "tieng_to_hai_ben": bool(to_tai_cat)}
    return so, vd


def doc_cac_noi(a, dai):
    ds = []
    if a.chi_noi:
        ds += C.doc_danh_sach_giay(a.chi_noi)
    if a.moc_clip:
        C.phai_co_tep(a.moc_clip, "moc-clip.json")
        j = json.loads(Path(a.moc_clip).read_text(encoding="utf-8"))
        if isinstance(j, dict):
            j = j.get("moc") or j.get("doan") or []
        for k, m in enumerate(j):
            if isinstance(m, dict):
                if k > 0 and "t0" in m:
                    ds.append(float(m["t0"]))
            else:
                ds.append(float(m))
    return sorted(t for t in set(round(x, 3) for x in ds) if 0 < t < dai)


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("media", help="video hoặc âm thanh cần kiểm")
    ap.add_argument("--moc-tu", metavar="TEP.json", help="mốc từ do moc_tu.py ghi (để kiểm lặp/vấp và cắt giữa từ)")
    ap.add_argument("--chep", action="store_true", help="tự chép lời bằng faster-whisper (thay cho --moc-tu)")
    ap.add_argument("--cham", action="store_true", help="với --chep: nghe ở nửa tốc độ để lộ từ lặp mà whisper hay gộp")
    ap.add_argument("--ngon-ngu", default="vi", help="ngôn ngữ cho --chep (mặc định vi)")
    ap.add_argument("--mo-hinh", default="small", help="mô hình whisper cho --chep (mặc định small, nhanh; large-v3-turbo chính xác hơn)")
    ap.add_argument("--moc-clip", metavar="TEP.json", help="moc-clip.json của dung_clip.py: lấy chỗ nối từ đó")
    ap.add_argument("--chi-noi", metavar="G1,G2,...", help="các giây là chỗ nối clip")
    ap.add_argument("--lang-toi-thieu", type=float, default=0.3, help="khoảng lặng giữa lời ngắn nhất cần liệt kê, giây (mặc định 0,3)")
    ap.add_argument("--ho-toi-da", type=float, default=0.45, help="khoảng hở giữa hai từ coi là dài, giây (mặc định 0,45)")
    ap.add_argument("--cua-so", type=float, default=0.05, help="cửa sổ RMS ở chỗ nối, giây (mặc định 0,05)")
    ap.add_argument("--vung-xet", type=float, default=0.5, help="xét bao nhiêu giây mỗi bên chỗ nối (mặc định 0,5)")
    ap.add_argument("--nguong-db", type=float, help="ngưỡng có tiếng, dBFS (mặc định tự tính)")
    ap.add_argument("-o", "--ra", metavar="TEP.json", help="ghi kết quả ra JSON")
    ap.add_argument("--nghiem", action="store_true", help="mã thoát 3 nếu có vấn đề")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.yeu_cau("numpy", np, "kiem_tieng.py")
    if a.chep:
        try:
            import faster_whisper  # noqa: F401
        except Exception:
            C.yeu_cau("faster-whisper", None, "--chep (chép lời)")
    tt = C.thong_tin(a.media)
    if tt["am"] is None:
        C.loi("'%s' không có tiếng." % a.media)
    x = C.doc_am(a.media, sr=SR, kenh=1)
    if len(x) < SR // 10:
        C.loi("Tiếng quá ngắn để kiểm.")
    dai = tt["dai"]
    ket = {"tep": Path(a.media).name, "dai": round(dai, 3)}
    tat_ca = []

    C.in_("=== A. Khoảng lặng ===")
    lang, vd = kiem_lang(x, a)
    ket["lang"] = lang
    if lang.get("co_tieng"):
        C.in_("  ngưỡng có tiếng %.1f dBFS; tiếng từ %.2f đến %.2f s / %.2f s; %d khoảng lặng >= %.1f s giữa lời" % (lang["nguong_db"], lang["tieng_tu"], lang["tieng_den"], lang["dai"], len(lang["khoang_lang"]), a.lang_toi_thieu))
        for g in lang["khoang_lang"]:
            C.in_("    lặng %.2f s: giây %.2f - %.2f" % (g["dai"], g["tu"], g["den"]))
    for v in vd:
        C.in_("  ! " + v)
    tat_ca += vd

    tu = None
    if a.moc_tu:
        tu = C.doc_moc_tu(a.moc_tu)
    elif a.chep:
        try:
            from moc_tu import chep_tu
        except Exception as e:
            C.loi("Không nạp được moc_tu.py cạnh script này (%s)." % e)
        tu, _, _ = chep_tu(a.media, a.ngon_ngu, a.mo_hinh, "auto", vad=False, cham=a.cham)
    if tu is not None:
        C.in_("=== B. Từ lặp / vấp (%d từ%s) ===" % (len(tu), ", nghe nửa tốc độ" if (a.chep and a.cham) else ""))
        ct, vd = kiem_tu(tu, a)
        ket["tu"] = ct
        if not vd:
            C.in_("  không thấy từ lặp, tiếng đệm hay khoảng hở dài.")
        for v in vd:
            C.in_("  ! " + v)
        if not (a.chep and a.cham):
            C.in_("  (gợi ý: chép ở tốc độ thường hay gộp từ lặp; chạy thêm --chep --cham để soi kỹ)")
        tat_ca += vd
    else:
        C.in_("=== B. Từ lặp / vấp: bỏ qua (không có --moc-tu hay --chep) ===")

    noi = doc_cac_noi(a, dai)
    if noi:
        C.in_("=== C. Chỗ nối (%d chỗ) ===" % len(noi))
        r = C.rms_cua_so(x, SR, 0.02)
        thr = dat_nguong(r, a.nguong_db)
        co = r[r > thr]
        p90 = float(np.percentile(co, 90)) if len(co) else thr + 20
        ket["noi"] = []
        for t in noi:
            so, vd = kiem_noi(x, t, thr, p90, tu, a)
            so["van_de"] = vd
            ket["noi"].append(so)
            C.in_("  nối giây %.2f   trước: %s | sau: %s" % (t, " ".join("%.0f" % d for d in so["rms_truoc_db"][-6:]), " ".join("%.0f" % d for d in so["rms_sau_db"][:6])))
            for v in vd:
                C.in_("    ! " + v)
            if not vd:
                C.in_("    ổn" + (" (tiếng liền hai bên, nghe lại xem có đứt mạch không)" if so["tieng_to_hai_ben"] else ""))
            tat_ca += ["giây %.2f: %s" % (t, v) for v in vd]
    else:
        C.in_("=== C. Chỗ nối: bỏ qua (không có --moc-clip hay --chi-noi) ===")

    ok = not tat_ca
    ket["van_de"] = tat_ca
    ket["ket_luan"] = "ok" if ok else "can-nghe"
    C.in_("-" * 60)
    C.in_("KẾT LUẬN: " + ("không thấy vấn đề tiếng vượt ngưỡng." if ok else "%d điểm cần nghe lại (liệt kê ở trên)." % len(tat_ca)))
    if a.ra:
        C.ghi_json(a.ra, ket)
        C.in_("Đã ghi " + a.ra)
    C.thoat_theo(ok, a.nghiem)


if __name__ == "__main__":
    main()
