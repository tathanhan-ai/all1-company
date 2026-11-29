# -*- coding: utf-8 -*-
"""Kiểm lớp chữ/đồ họa (overlay) có che MẶT người trong video không, trên từng khung hình.

Vì sao cần: phụ đề, tiêu đề, logo, nhãn chèn lên hình rất dễ đè vào mặt nhân vật khi nhân vật di chuyển hoặc khi đổi khung hình;
xem bằng mắt cả video để bắt từng khung là không khả thi. Script dò mặt trên video gốc (chưa có chữ), rồi xem ở từng khung
phần "có nội dung" của overlay có đè lên vùng mặt (mặt + trán + cằm + lề) hay không.

Đầu vào:
  VIDEO     video gốc (chưa chèn chữ), có người.
  OVERLAY   lớp chữ có kênh alpha, một trong:
              - thư mục chứa chuỗi ảnh PNG (ví dụ do Remotion xuất: element-0000.png, element-0001.png...),
              - mẫu glob có dấu * (ví dụ "chu/khung-*.png"),
              - một video có alpha (.mov ProRes 4444, .webm VP9 alpha).
            Khung thứ k của overlay ứng với khung thứ k của video (cùng fps; khác fps thì đặt --fps-overlay).
            Overlay ngắn hơn video: khung cuối được giữ (giống cách ghep_cuoi.py ghép).
            PNG không có alpha: pixel không đen coi là nội dung (kém chính xác, sẽ có cảnh báo).
Cách xét: pixel overlay có alpha > --nguong-alpha (mặc định 40/255) là "có chữ". Vùng mặt = hộp mặt dò được, nới --le-ngang/--le-tren/--le-duoi
(theo kích thước hộp mặt, mặc định 0,30/0,45/0,20 để gồm tóc, trán, cằm và chừa lề). Khung bị tính là che nếu tỉ lệ diện tích vùng mặt có chữ
> --dung-sai (mặc định 0,4 %, bỏ qua viền mờ/bóng chữ). Mục tiêu giao: tổng khung bị che = 0.

Giới hạn: dò mặt bằng Haar (đi kèm opencv): tốt với mặt nhìn thẳng/hơi nghiêng, kém khi mặt nghiêng nhiều, nhỏ, bị che, ngược sáng.
Khung không dò thấy mặt được lấy theo khung dò được gần nhất trong --khoang-noi giây. Mặt nhỏ hơn 35 % mặt lớn nhất trong khung (người phía sau) bị bỏ qua.
Nếu video không dò được mặt nào, script nói rõ chứ không báo "đạt".

Ví dụ:
    python kiem_chu_mat.py video-goc.mp4 chu/                       # chuỗi PNG trong thư mục chu/
    python kiem_chu_mat.py video-goc.mp4 chu.webm --buoc 3 --anh-loi anh-loi/
    python kiem_chu_mat.py video-goc.mp4 "chu/element-*.png" --fps-overlay 30 -o che-mat.json --nghiem

Cần: ffmpeg + numpy + opencv-python-headless.
"""
from __future__ import annotations

import glob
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


class NguonOverlay:
    """Cho mặt nạ 'có chữ' tại giây t, theo kích thước phân tích (w, h)."""

    def __init__(self, duong_dan, fps_ov, w, h, nguong, fps_mau, tong_mau, video_fps):
        self.w, self.h, self.nguong = w, h, nguong
        self.fps_ov = fps_ov
        self.kieu = None
        self.ds = []
        self.cache = {}
        self.khong_alpha = False
        p = str(duong_dan)
        if os.path.isdir(p):
            self.ds = C.sap_xep_tu_nhien(glob.glob(os.path.join(p, "*.png")))
            if not self.ds:
                C.loi("Thư mục overlay '%s' không có tệp .png nào." % p)
            self.kieu = "png"
        elif any(c in p for c in "*?["):
            self.ds = C.sap_xep_tu_nhien(glob.glob(p))
            if not self.ds:
                C.loi("Mẫu overlay '%s' không khớp tệp nào." % p)
            self.kieu = "png"
        elif os.path.isfile(p):
            self.kieu = "video"
            self.video = p
        else:
            C.loi("Không thấy overlay: %s" % p)
        if self.kieu == "png":
            self.fps_ov = fps_ov or video_fps
            C.in_("Overlay: %d ảnh PNG, coi như %.3f fps." % (len(self.ds), self.fps_ov))
        else:
            tt = C.thong_tin(self.video)
            if not tt["video"]:
                C.loi("Overlay '%s' không có hình." % p)
            giai_ma = "libvpx-vp9" if p.lower().endswith(".webm") else None
            C.in_("Overlay: video %dx%d, %.2f s." % (tt["video"]["w"], tt["video"]["h"], tt["dai"]))
            self.masks = []
            for f in C.doc_khung(self.video, w, h, fps=fps_mau, kenh=4, giai_ma=giai_ma):
                self.masks.append(np.packbits(f[..., 3] > nguong))
            if not self.masks:
                C.loi("Không đọc được khung nào từ overlay '%s'." % p)
            if self.masks and all(self.giai(m).all() for m in self.masks[:5]):
                C.loi("Overlay '%s' không có kênh alpha (mọi pixel đặc) nên không xác định được chỗ có chữ. Xuất lớp chữ dạng chuỗi PNG, .mov ProRes 4444 hoặc .webm VP9 alpha." % p)

    def giai(self, goi):
        return np.unpackbits(goi)[: self.w * self.h].reshape(self.h, self.w).astype(bool)

    def mat_na(self, k, t):
        if self.kieu == "video":
            return self.giai(self.masks[min(k, len(self.masks) - 1)])
        j = min(len(self.ds) - 1, max(0, int(round(t * self.fps_ov))))
        if j in self.cache:
            return self.cache[j]
        im = C.doc_anh(self.ds[j], giu_alpha=True)
        if im.ndim == 3 and im.shape[2] == 4:
            al = im[..., 3]
        else:
            self.khong_alpha = True
            g = im if im.ndim == 2 else cv2.cvtColor(im, cv2.COLOR_BGR2GRAY)
            al = np.where(g > 40, 255, 0).astype(np.uint8)
        al = cv2.resize(al, (self.w, self.h), interpolation=cv2.INTER_AREA)
        m = al > self.nguong
        if len(self.cache) > 64:
            self.cache.clear()
        self.cache[j] = m
        return m


def vung_mat(box, le_ngang, le_tren, le_duoi, w, h):
    x, y, bw, bh = box
    x0 = max(0, int(round(x - le_ngang * bw)))
    x1 = min(w, int(round(x + bw + le_ngang * bw)))
    y0 = max(0, int(round(y - le_tren * bh)))
    y1 = min(h, int(round(y + bh + le_duoi * bh)))
    return x0, y0, x1, y1


def doc_khoang_bo_qua(s):
    ds = []
    for p in (s or "").replace(";", ",").split(","):
        if "-" in p:
            a, b = p.split("-", 1)
            ds.append((C.doc_giay(a), C.doc_giay(b)))
    return ds


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("video", help="video gốc (chưa có chữ)")
    ap.add_argument("overlay", help="thư mục PNG, mẫu glob, hoặc video có alpha")
    ap.add_argument("--fps-overlay", type=float, help="fps của chuỗi PNG (mặc định bằng fps video)")
    ap.add_argument("--buoc", type=int, default=2, help="kiểm mỗi N khung hình (mặc định 2)")
    ap.add_argument("--rong-do", type=int, default=800, help="bề rộng ảnh dùng để dò mặt/so mặt nạ, px (mặc định 800)")
    ap.add_argument("--le-ngang", type=float, default=0.30, help="nới vùng mặt hai bên, theo bề rộng hộp mặt (mặc định 0,30)")
    ap.add_argument("--le-tren", type=float, default=0.45, help="nới phía trên (tóc, trán), theo bề cao hộp (mặc định 0,45)")
    ap.add_argument("--le-duoi", type=float, default=0.20, help="nới phía dưới (cằm), theo bề cao hộp (mặc định 0,20)")
    ap.add_argument("--dung-sai", type=float, default=0.004, help="tỉ lệ diện tích vùng mặt bị chữ che mà vẫn bỏ qua (mặc định 0,004)")
    ap.add_argument("--nguong-alpha", type=int, default=40, help="alpha (0-255) trên mức này tính là có chữ (mặc định 40)")
    ap.add_argument("--mat-nho", type=float, default=0.04, help="cạnh mặt nhỏ nhất theo tỉ lệ bề rộng khung (mặc định 0,04)")
    ap.add_argument("--khoang-noi", type=float, default=0.5, help="khung không dò thấy mặt thì lấy mặt gần nhất trong X giây (mặc định 0,5)")
    ap.add_argument("--bo-qua", metavar="G1-G2,...", help="các đoạn giây không cần kiểm (cảnh không có mặt, hiệu ứng chớp...)")
    ap.add_argument("--anh-loi", metavar="THƯ_MỤC", help="ghi ảnh minh họa khung che nặng nhất của từng đoạn (xanh = vùng mặt, đỏ = chữ)")
    ap.add_argument("-o", "--ra", metavar="TEP.json", help="ghi kết quả ra JSON")
    ap.add_argument("--nghiem", action="store_true", help="mã thoát 3 nếu còn khung che mặt")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.yeu_cau("numpy", np, "kiem_chu_mat.py")
    C.yeu_cau("opencv", cv2, "kiem_chu_mat.py")
    tt = C.thong_tin(a.video)
    v = tt["video"]
    if not v:
        C.loi("'%s' không có hình." % a.video)
    fps = v["fps"] or 25.0
    w, h = C.kich_thuoc_phan_tich(v["w"], v["h"], a.rong_do)
    buoc = max(1, a.buoc)
    fps_mau = fps / buoc
    bo_qua = doc_khoang_bo_qua(a.bo_qua)
    cac_haar = C.tai_haar()

    # --- 1) dò mặt trên video gốc ---
    C.in_("Đang dò mặt trên video gốc (mỗi %d khung hình)..." % buoc)
    mat_tho = []
    for k, f in enumerate(C.doc_khung(a.video, w, h, fps=fps_mau)):
        xam = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY)
        bs = C.tim_mat(xam, cac_haar, a.mat_nho)
        if bs:
            lon = max(b[2] * b[3] for b in bs)
            bs = [b for b in bs if b[2] * b[3] >= 0.35 * lon]
        mat_tho.append(bs)
    n = len(mat_tho)
    if n == 0:
        C.loi("Không đọc được khung nào từ video.")
    co_mat = [k for k in range(n) if mat_tho[k]]
    C.in_("  dò thấy mặt ở %d/%d khung mẫu." % (len(co_mat), n))
    if not co_mat:
        C.in_("KẾT LUẬN: KHÔNG dò được mặt nào trong video (mặt nghiêng/nhỏ/che, hoặc video không có người).")
        C.in_("  Việc kiểm chưa làm được. Thử --mat-nho 0.02, hoặc xem bằng to_khung.py rồi kiểm bằng mắt.")
        if a.ra:
            C.ghi_json(a.ra, {"tep": Path(a.video).name, "ket_luan": "khong-do-duoc-mat", "so_khung_mau": n})
        C.thoat_theo(False, a.nghiem)
    gap = int(round(a.khoang_noi * fps_mau))
    mat = []
    so_suy = 0
    for k in range(n):
        if mat_tho[k]:
            mat.append((mat_tho[k], False))
            continue
        gan = None
        for d in range(1, gap + 1):
            for kk in (k - d, k + d):
                if 0 <= kk < n and mat_tho[kk]:
                    gan = mat_tho[kk]
                    break
            if gan:
                break
        mat.append((gan or [], bool(gan)))
        so_suy += 1 if gan else 0

    # --- 2) overlay ---
    ov = NguonOverlay(a.overlay, a.fps_overlay, w, h, a.nguong_alpha, fps_mau, n, fps)

    # --- 3) so từng khung ---
    xau = []        # các khung vi phạm
    da_kiem = 0
    for k in range(n):
        t = k * buoc / fps
        if any(x0 <= t < x1 for x0, x1 in bo_qua):
            continue
        boxes, _ = mat[k]
        if not boxes:
            continue
        m = ov.mat_na(k, t)
        if (m.mean() > 0.5):
            continue    # khung bị phủ gần kín (chuyển cảnh/nháy trắng): bỏ qua như cách kiểm gốc
        da_kiem += 1
        toi_da, vung_xau = 0.0, None
        for b in boxes:
            x0, y0, x1, y1 = vung_mat(b, a.le_ngang, a.le_tren, a.le_duoi, w, h)
            if x1 <= x0 or y1 <= y0:
                continue
            ty_le = float(m[y0:y1, x0:x1].mean())
            if ty_le > toi_da:
                toi_da, vung_xau = ty_le, (x0, y0, x1, y1)
        if toi_da > a.dung_sai:
            ys, xs = np.nonzero(m)
            xau.append({"k": k, "t": t, "ty_le": toi_da, "vung_mat": vung_xau, "chu": (int(xs.min()), int(ys.min()), int(xs.max()), int(ys.max())) if len(xs) else None,
                        "mat_na": m if a.anh_loi else None})

    # --- 4) gộp đoạn ---
    doan = []
    for x in xau:
        if doan and x["k"] - doan[-1][-1]["k"] <= 3:
            doan[-1].append(x)
        else:
            doan.append([x])
    C.in_("Đã kiểm %d khung (mỗi %d khung hình) có mặt." % (da_kiem, buoc))
    ket_doan = []
    sx, sy = v["w"] / float(w), v["h"] / float(h)
    for i, d in enumerate(doan):
        xau_nhat = max(d, key=lambda r: r["ty_le"])
        zx = [int(c * s_) for c, s_ in zip(xau_nhat["vung_mat"], (sx, sy, sx, sy))]
        cx = [int(c * s_) for c, s_ in zip(xau_nhat["chu"], (sx, sy, sx, sy))] if xau_nhat["chu"] else None
        r = {"tu": round(d[0]["t"], 2), "den": round(d[-1]["t"] + buoc / fps, 2), "so_khung_mau": len(d), "che_toi_da_%": round(100 * xau_nhat["ty_le"], 1),
             "vung_mat_px": zx, "hop_chu_px": cx, "t_xau_nhat": round(xau_nhat["t"], 2)}
        if a.anh_loi:
            fr = C.lay_mot_khung(a.video, xau_nhat["t"], rong=w, thong=tt)
            if fr is not None:
                m = xau_nhat["mat_na"]
                lop = fr.copy()
                lop[m] = (0.45 * lop[m] + 0.55 * np.array([0, 0, 255])).astype(np.uint8)
                x0, y0, x1, y1 = xau_nhat["vung_mat"]
                cv2.rectangle(lop, (x0, y0), (x1, y1), (0, 255, 0), 2)
                C.ve_chu(lop, "t=%.2fs che %.1f%%" % (xau_nhat["t"], 100 * xau_nhat["ty_le"]), 4, 4)
                dich = Path(a.anh_loi) / ("che-mat-%02d-%.2fs.jpg" % (i + 1, xau_nhat["t"]))
                C.ghi_anh(dich, lop)
                r["anh"] = str(dich)
        ket_doan.append(r)
        C.in_("  đoạn %d: giây %.2f - %.2f  (%d khung mẫu), che tối đa %.1f%% vùng mặt; chữ nằm x=%s..%s y=%s..%s; vùng mặt x=%d..%d y=%d..%d%s" % (
            i + 1, r["tu"], r["den"], r["so_khung_mau"], r["che_toi_da_%"], cx[0] if cx else "?", cx[2] if cx else "?", cx[1] if cx else "?", cx[3] if cx else "?",
            zx[0], zx[2], zx[1], zx[3], ("  -> " + r["anh"]) if r.get("anh") else ""))
    tong = len(xau)
    if ov.khong_alpha:
        C.canh_bao("Có PNG không có kênh alpha: đã coi pixel sáng là chữ, độ chính xác thấp.")
    ok = tong == 0 and da_kiem > 0
    C.in_("-" * 60)
    if da_kiem == 0:
        C.in_("KẾT LUẬN: CHƯA KIỂM ĐƯỢC: không khung nào đủ điều kiện (mọi khung có mặt đều nằm trong --bo-qua hoặc bị overlay phủ quá nửa khung).")
    elif ok:
        C.in_("KẾT LUẬN: ĐẠT, không khung mẫu nào bị chữ che mặt (trong những khung dò được mặt%s)." % (", có %d khung dùng mặt suy từ khung lân cận" % so_suy if so_suy else ""))
    else:
        C.in_("KẾT LUẬN: CÒN %d khung mẫu che mặt, %d đoạn. Dời/thu nhỏ chữ hoặc đổi vị trí khung hình ở các đoạn trên rồi kiểm lại." % (tong, len(doan)))
    if a.ra:
        C.ghi_json(a.ra, {"tep": Path(a.video).name, "so_khung_mau": n, "khung_co_mat": len(co_mat), "da_kiem": da_kiem, "tong_khung_che": tong, "doan": ket_doan,
                          "ket_luan": "chua-kiem-duoc" if da_kiem == 0 else ("dat" if ok else "che-mat")})
        C.in_("Đã ghi " + a.ra)
    C.thoat_theo(ok, a.nghiem)


if __name__ == "__main__":
    main()
