# -*- coding: utf-8 -*-
"""Đo thống kê màu của clip và so màu giữa hai clip/hai khung để bắt "nhảy màu" ở chỗ nối.

Vì sao cần: công cụ AI hay trôi tông màu giữa các clip (clip sau ấm/lạnh/sáng/tối hơn clip trước dù cùng một cảnh) hoặc ngay trong
một clip. Mắt thường thấy là "bị giật màu", nhưng khó mô tả bằng lời, nên đo bằng số cho khách quan.

Chỉ số đo (trên khung đã thu nhỏ, lấy mẫu mỗi --moi giây):
  sáng        độ sáng trung bình 0-255 (công thức Y của BT.601)
  bão hòa     độ bão hòa trung bình, % (HSV)
  R/B trung tính   tỉ lệ đỏ/xanh dương chỉ tính trên pixel "gần xám" (tường trắng, áo trắng, bàn...). ~1,00 là cân bằng trắng chuẩn;
                   > 1,05 ngả vàng/cam; < 0,95 ngả lạnh/xanh. Nếu khung ít pixel xám thì dùng R/B cả khung (kém tin hơn).
  da          màu da vùng má (LAB: L sáng, a đỏ-xanh lục, b vàng-xanh dương) nếu dò được mặt bằng Haar; không có mặt thì bỏ qua.
  vùng        (--vung x0,y0,x1,y1 theo tỉ lệ 0-1 của khung) màu trung bình của một vùng cố định, rất hợp khi camera đứng yên
              và có một mảng tường/bàn trắng: số trên vùng đó trôi là do công cụ trôi tông, không phải do cảnh đổi.

Hai chế độ:
  1) Đo từng clip:     python do_mau.py clip1.mp4 clip2.mp4 [--vung 0.78,0.34,0.98,0.42] [-o do.json] [--chuoi chuoi.csv]
     Ngoài số trung bình còn báo "sự kiện nhảy" trong clip (sáng/tông đổi đột ngột mà hình ảnh không đổi cảnh).
  2) So hai chỗ:       python do_mau.py --so-sanh clipA.mp4 clipB.mp4
     Mặc định so cuối clipA với đầu clipB (cửa sổ --cua-so 0,5 giây). Muốn khung cụ thể: clipA.mp4@12.5 clipB.mp4@0.3 (hoặc ảnh .png/.jpg).
     Kết luận "NHẢY MÀU" nếu vượt các ngưỡng --nguong-*.  Chỉ có nghĩa với hai clip CÙNG MỘT CẢNH; nếu là đổi cảnh thật thì màu lệch là bình thường.

Ngưỡng mặc định (chỉnh bằng --nguong-*): sáng lệch 4 % so với giá trị gốc, R/B lệch 0,03, bão hòa lệch 10 %, da lệch ΔE 4.
Cần: ffmpeg + numpy + opencv-python-headless.
"""
from __future__ import annotations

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
try:
    import cv2
except Exception:
    cv2 = None

DUOI_ANH = (".png", ".jpg", ".jpeg", ".bmp", ".webp")
RONG_PHAN_TICH = 360


def thong_ke_khung(f):
    """f: khung BGR nhỏ. Trả dict số liệu thô một khung."""
    b, g, r = [f[..., i].astype(np.float32) for i in range(3)]
    y = 0.299 * r + 0.587 * g + 0.114 * b
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    s = hsv[..., 1].astype(np.float32)
    v = hsv[..., 2].astype(np.float32)
    xam = (s < 46) & (v > 90) & (v < 245)
    ty_le = float(xam.mean())
    rb_tt = None
    if ty_le >= 0.015:
        rb_tt = float(r[xam].mean() / max(1.0, float(b[xam].mean())))
    rb_all = float(r.mean() / max(1.0, float(b.mean())))
    return {"sang": float(y.mean()), "bao_hoa": float(s.mean() * 100 / 255.0), "rb_tt": rb_tt, "ty_le_xam": ty_le, "rb_all": rb_all}


def mau_da(f, cac_haar):
    """Dò mặt trong khung, lấy LAB trung bình hai má. Trả [L, a, b] hoặc None."""
    xam = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
    mat = C.tim_mat(xam, cac_haar, nho_nhat=0.08)
    if not mat:
        return None
    x, y, w, h = mat[0]
    patch = []
    for x0, x1 in ((0.15, 0.38), (0.62, 0.85)):
        p = f[int(y + 0.52 * h):int(y + 0.75 * h), int(x + x0 * w):int(x + x1 * w)]
        if p.size:
            patch.append(p.reshape(-1, 3).mean(0))
    if not patch:
        return None
    bgr = np.uint8(np.clip(np.mean(patch, axis=0), 0, 255)).reshape(1, 1, 3)
    lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)[0, 0].astype(float)
    return [lab[0] * 100.0 / 255.0, lab[1] - 128.0, lab[2] - 128.0]


def mau_vung(f, vung):
    h, w = f.shape[:2]
    x0, y0, x1, y1 = vung
    p = f[int(h * y0):max(int(h * y1), int(h * y0) + 1), int(w * x0):max(int(w * x1), int(w * x0) + 1)].reshape(-1, 3).mean(0)
    r, g, b = float(p[2]), float(p[1]), float(p[0])
    return {"rgb": [round(r, 1), round(g, 1), round(b, 1)], "rb": round(r / max(1.0, b), 3), "sang": round(0.299 * r + 0.587 * g + 0.114 * b, 1)}


def tong_hop(frames, vungs, cac_haar, moi_n_mat=3):
    """Tổng hợp trung vị trên một danh sách khung (cửa sổ hoặc cả clip)."""
    ds = [thong_ke_khung(f) for f in frames]
    out = {"so_khung": len(frames)}
    out["sang"] = round(float(np.median([d["sang"] for d in ds])), 2)
    out["bao_hoa"] = round(float(np.median([d["bao_hoa"] for d in ds])), 2)
    rbs = [d["rb_tt"] for d in ds if d["rb_tt"] is not None]
    out["rb_trung_tinh"] = round(float(np.median(rbs)), 4) if len(rbs) >= max(1, len(ds) // 3) else None
    out["ty_le_trung_tinh"] = round(float(np.median([d["ty_le_xam"] for d in ds])), 3)
    out["rb_toan_khung"] = round(float(np.median([d["rb_all"] for d in ds])), 4)
    out["rb"] = out["rb_trung_tinh"] if out["rb_trung_tinh"] is not None else out["rb_toan_khung"]
    das = []
    for f in frames[::moi_n_mat]:
        m = mau_da(f, cac_haar) if cac_haar else None
        if m:
            das.append(m)
    out["da_lab"] = [round(float(x), 1) for x in np.median(np.array(das), axis=0)] if das else None
    out["so_lan_do_mat"] = len(das)
    out["vung"] = []
    for v in vungs:
        mv = [mau_vung(f, v) for f in frames]
        out["vung"].append({"toa_do": list(v), "rgb": [round(float(np.median([m["rgb"][k] for m in mv])), 1) for k in range(3)],
                            "rb": round(float(np.median([m["rb"] for m in mv])), 3), "sang": round(float(np.median([m["sang"] for m in mv])), 1)})
    return out


def doc_tat_ca(video, tt, fps_mau, ss=None, t=None):
    w, h = C.kich_thuoc_phan_tich(tt["video"]["w"], tt["video"]["h"], RONG_PHAN_TICH)
    return [f.copy() for f in C.doc_khung(video, w, h, fps=fps_mau, ss=ss, t=t)], w, h


def mo_ta_khung(spec, vai, cua_so):
    """spec: 'file', 'file@giây' hoặc ảnh. vai: 'cuoi' (cuối clip) hay 'dau' (đầu clip) khi không có @. Trả danh sách khung nhỏ BGR + mô tả."""
    tep, giay = spec, None
    if "@" in spec:
        a, _, b = spec.rpartition("@")
        try:
            giay = C.doc_giay(b)
            tep = a
        except ValueError:
            tep = spec
    p = Path(tep)
    if p.suffix.lower() in DUOI_ANH:
        im = C.doc_anh(p)
        h, w = im.shape[:2]
        nh = max(1, int(round(h * RONG_PHAN_TICH / float(w))))
        return [cv2.resize(im, (RONG_PHAN_TICH, nh), interpolation=cv2.INTER_AREA)], "%s (ảnh)" % p.name
    tt = C.thong_tin(tep)
    if not tt["video"]:
        C.loi("'%s' không có hình." % tep)
    if giay is not None:
        t0, d = max(0.0, giay - cua_so / 2), cua_so
        mo_ta = "%s tại %.2f s (±%.2f)" % (p.name, giay, cua_so / 2)
    elif vai == "cuoi":
        t0, d = max(0.0, tt["dai"] - cua_so), cua_so
        mo_ta = "%s cuối clip (%.2f-%.2f s)" % (p.name, t0, tt["dai"])
    else:
        t0, d = 0.0, cua_so
        mo_ta = "%s đầu clip (0-%.2f s)" % (p.name, cua_so)
    fr, _, _ = doc_tat_ca(tep, tt, 12, ss=t0, t=d)
    if not fr:
        C.loi("Không đọc được khung từ %s" % mo_ta)
    return fr, mo_ta


def delta_e(l1, l2):
    return float(np.sqrt(sum((a - b) ** 2 for a, b in zip(l1, l2))))


def so_sanh(a, b, vungs, args, cac_haar):
    fa, ma = mo_ta_khung(a, "cuoi", args.cua_so)
    fb, mb = mo_ta_khung(b, "dau", args.cua_so)
    sa, sb = tong_hop(fa, vungs, cac_haar, 1), tong_hop(fb, vungs, cac_haar, 1)
    C.in_("A = " + ma)
    C.in_("B = " + mb)
    dong = []
    van_de = []

    def them(ten, va, vb, chenh, don_vi, nguong, tuong_doi=False):
        co = abs(chenh) >= nguong
        dong.append("%-22s A=%-9s B=%-9s chênh %+.3f%s  (ngưỡng %s)%s" % (ten, va, vb, chenh, don_vi, ("%g%s" % (nguong, don_vi)), "   <-- LỆCH" if co else ""))
        if co:
            van_de.append(ten)
        return co
    ch_sang = (sb["sang"] - sa["sang"]) / max(1.0, sa["sang"]) * 100
    them("sáng", "%.1f" % sa["sang"], "%.1f" % sb["sang"], ch_sang, "%", args.nguong_sang)
    ch_bh = (sb["bao_hoa"] - sa["bao_hoa"]) / max(1.0, sa["bao_hoa"]) * 100
    them("bão hòa", "%.1f%%" % sa["bao_hoa"], "%.1f%%" % sb["bao_hoa"], ch_bh, "%", args.nguong_bao_hoa)
    nhan_rb = "R/B trung tính" if (sa["rb_trung_tinh"] is not None and sb["rb_trung_tinh"] is not None) else "R/B cả khung"
    them(nhan_rb, "%.3f" % sa["rb"], "%.3f" % sb["rb"], sb["rb"] - sa["rb"], "", args.nguong_rb)
    if sa["da_lab"] and sb["da_lab"]:
        de = delta_e(sa["da_lab"], sb["da_lab"])
        them("da (ΔE LAB)", "L%.0f a%.0f b%.0f" % tuple(sa["da_lab"]), "L%.0f a%.0f b%.0f" % tuple(sb["da_lab"]), de, "", args.nguong_da)
    else:
        dong.append("da: không dò được mặt ở cả hai bên (bỏ qua)")
    for k, v in enumerate(vungs):
        ra, rb_ = sa["vung"][k], sb["vung"][k]
        them("vùng %d R/B" % (k + 1), "%.3f" % ra["rb"], "%.3f" % rb_["rb"], rb_["rb"] - ra["rb"], "", args.nguong_rb)
        them("vùng %d sáng" % (k + 1), "%.1f" % ra["sang"], "%.1f" % rb_["sang"], (rb_["sang"] - ra["sang"]) / max(1.0, ra["sang"]) * 100, "%", args.nguong_sang)
    for d in dong:
        C.in_("  " + d)
    ok = not van_de
    if ok:
        C.in_("KẾT LUẬN: ỔN, không thấy nhảy màu vượt ngưỡng ở chỗ nối.")
    else:
        C.in_("KẾT LUẬN: NHẢY MÀU ở: %s. Cách xử lý: dung_clip.py --khop-tong (chỉnh tông chỗ nối), hoặc tạo lại clip, hoặc đổi chỗ cắt." % ", ".join(van_de))
        if sa["rb"] and sb["rb"] and abs(sa["rb"] - sb["rb"]) >= args.nguong_rb:
            C.in_("  (R/B của B %s A: %s)" % ("cao hơn" if sb["rb"] > sa["rb"] else "thấp hơn", "B ngả ấm/vàng hơn" if sb["rb"] > sa["rb"] else "B ngả lạnh/xanh hơn"))
    return {"a": {"mo_ta": ma, **sa}, "b": {"mo_ta": mb, **sb}, "van_de": van_de, "ket_luan": "ok" if ok else "nhay-mau"}


def cau_truc_nho(f):
    g = cv2.cvtColor(cv2.resize(f, (32, 18), interpolation=cv2.INTER_AREA), cv2.COLOR_BGR2GRAY).astype(np.float32)
    return g / max(1.0, float(g.mean()))


def do_tung_clip(video, vungs, args, cac_haar):
    tt = C.thong_tin(video)
    if not tt["video"]:
        C.loi("'%s' không có hình." % video)
    fps_mau = 1.0 / args.moi
    fr, w, h = doc_tat_ca(video, tt, fps_mau)
    if not fr:
        C.loi("Không đọc được khung nào từ %s" % video)
    tg = tong_hop(fr, vungs, cac_haar)
    ds = [thong_ke_khung(f) for f in fr]
    sang = np.array([d["sang"] for d in ds])
    rb = np.array([d["rb_tt"] if d["rb_tt"] is not None else d["rb_all"] for d in ds])
    bh = np.array([d["bao_hoa"] for d in ds])
    ct = [cau_truc_nho(f) for f in fr]
    su_kien, doi_canh = [], []
    for i in range(1, len(fr)):
        t = i * args.moi
        cau_truc = float(np.abs(ct[i] - ct[i - 1]).mean())
        d_sang = (sang[i] - sang[i - 1]) / max(1.0, sang[i - 1]) * 100
        d_rb = float(rb[i] - rb[i - 1])
        d_bh = (bh[i] - bh[i - 1]) / max(1.0, bh[i - 1]) * 100
        if cau_truc > args.nguong_canh:
            doi_canh.append(round(t, 2))
            continue
        if abs(d_sang) >= args.nguong_sang or abs(d_rb) >= args.nguong_rb or abs(d_bh) >= args.nguong_bao_hoa:
            su_kien.append({"t": round(t, 2), "sang_%": round(d_sang, 1), "rb": round(d_rb, 3), "bao_hoa_%": round(d_bh, 1)})
    C.in_("=== %s  (%.2f s, %dx%d, %d khung đo, mỗi %.2f s)" % (Path(video).name, tt["dai"], tt["video"]["w"], tt["video"]["h"], len(fr), args.moi))
    C.in_("  sáng TB %.1f/255 (P10 %.1f, P90 %.1f) | bão hòa %.1f%% | R/B %s (%.0f%% khung là pixel xám)%s" % (
        tg["sang"], np.percentile(sang, 10), np.percentile(sang, 90), tg["bao_hoa"],
        ("%.3f trung tính" % tg["rb_trung_tinh"]) if tg["rb_trung_tinh"] is not None else ("%.3f cả khung (ít pixel xám)" % tg["rb_toan_khung"]),
        100 * tg["ty_le_trung_tinh"], ""))
    if tg["da_lab"]:
        C.in_("  da (má): L=%.1f a=%.1f b=%.1f  (dò mặt %d lần)" % (tg["da_lab"][0], tg["da_lab"][1], tg["da_lab"][2], tg["so_lan_do_mat"]))
    else:
        C.in_("  da: không dò được mặt (hoặc không có mặt)")
    for k, v in enumerate(tg["vung"]):
        C.in_("  vùng %d %s: RGB=(%.0f,%.0f,%.0f) R/B=%.3f sáng=%.1f" % (k + 1, v["toa_do"], v["rgb"][0], v["rgb"][1], v["rgb"][2], v["rb"], v["sang"]))
    if doi_canh:
        C.in_("  đổi cảnh thật (bỏ qua khi xét nhảy màu): %s" % ", ".join("%.2f" % x for x in doi_canh))
    if su_kien:
        C.in_("  NHẢY MÀU TRONG CLIP (%d chỗ, hình không đổi cảnh nhưng sáng/tông đổi đột ngột):" % len(su_kien))
        for e in su_kien[:8]:
            C.in_("    t=%.2f s  sáng %+.1f%%  R/B %+.3f  bão hòa %+.1f%%" % (e["t"], e["sang_%"], e["rb"], e["bao_hoa_%"]))
    else:
        C.in_("  không thấy nhảy màu đột ngột trong clip.")
    kq = {"tep": Path(video).name, "dai": round(tt["dai"], 3), "moi": args.moi, "tong_hop": tg, "doi_canh": doi_canh, "nhay_mau": su_kien,
          "ket_luan": "nhay-mau" if su_kien else "ok"}
    if args.chuoi:
        kq["chuoi"] = [{"t": round(i * args.moi, 3), "sang": round(float(sang[i]), 2), "rb": round(float(rb[i]), 4), "bao_hoa": round(float(bh[i]), 2)} for i in range(len(fr))]
    return kq


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("clip", nargs="*", help="clip cần đo (chế độ 1)")
    ap.add_argument("--so-sanh", nargs=2, metavar=("A", "B"), help="chế độ 2: so cuối A với đầu B (A, B có thể là clip, clip@giây hoặc ảnh)")
    ap.add_argument("--vung", action="append", metavar="x0,y0,x1,y1", help="vùng cố định theo tỉ lệ khung (dùng được nhiều lần)")
    ap.add_argument("--moi", type=float, default=0.25, help="lấy mẫu mỗi X giây khi đo từng clip (mặc định 0,25)")
    ap.add_argument("--cua-so", type=float, default=0.5, help="độ dài cửa sổ đo khi --so-sanh, giây (mặc định 0,5)")
    ap.add_argument("--nguong-sang", type=float, default=4.0, help="lệch sáng tính bằng %% (mặc định 4)")
    ap.add_argument("--nguong-rb", type=float, default=0.03, help="lệch tỉ lệ R/B (mặc định 0,03)")
    ap.add_argument("--nguong-bao-hoa", type=float, default=10.0, help="lệch bão hòa tính bằng %% (mặc định 10)")
    ap.add_argument("--nguong-da", type=float, default=4.0, help="lệch màu da, ΔE LAB (mặc định 4)")
    ap.add_argument("--nguong-canh", type=float, default=0.35, help="ngưỡng cấu trúc hình để coi là đổi cảnh thật khi tìm nhảy màu trong clip (mặc định 0,35)")
    ap.add_argument("--chuoi", action="store_true", help="ghi thêm chuỗi số theo thời gian vào JSON (cần -o)")
    ap.add_argument("-o", "--ra", metavar="TEP.json", help="ghi kết quả ra JSON")
    ap.add_argument("--nghiem", action="store_true", help="mã thoát 3 nếu phát hiện nhảy màu")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.yeu_cau("numpy", np, "do_mau.py")
    C.yeu_cau("opencv", cv2, "do_mau.py")
    if not a.so_sanh and not a.clip:
        C.loi("Cần đưa clip để đo, hoặc --so-sanh A B. Xem: python do_mau.py --help")
    vungs = []
    for v in (a.vung or []):
        try:
            x = [float(t) for t in v.split(",")]
            assert len(x) == 4 and 0 <= x[0] < x[2] <= 1 and 0 <= x[1] < x[3] <= 1
        except Exception:
            C.loi("--vung phải dạng x0,y0,x1,y1 là bốn số từ 0 đến 1 (x0<x1, y0<y1), nhận được '%s'." % v)
        vungs.append(tuple(x))
    cac_haar = C.tai_haar()
    ket, ok = {}, True
    if a.so_sanh:
        r = so_sanh(a.so_sanh[0], a.so_sanh[1], vungs, a, cac_haar)
        ket["so_sanh"] = r
        ok = r["ket_luan"] == "ok"
    else:
        ket["clips"] = []
        for v in a.clip:
            r = do_tung_clip(v, vungs, a, cac_haar)
            ket["clips"].append(r)
            ok = ok and r["ket_luan"] == "ok"
    if a.ra:
        C.ghi_json(a.ra, ket)
        C.in_("Đã ghi " + a.ra)
    C.thoat_theo(ok, a.nghiem)


if __name__ == "__main__":
    main()
