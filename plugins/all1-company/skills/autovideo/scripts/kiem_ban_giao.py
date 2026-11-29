# -*- coding: utf-8 -*-
"""Kiểm BẢN CUỐI trước khi giao: độ dài, khung hình/giây, độ phân giải, độ lớn tiếng, khung đen, đứng hình, tiếng lặng, lệch tiếng-hình thô,
và vài điều kỹ thuật làm hỏng việc phát (tệp không "faststart", định dạng điểm ảnh lạ, thẻ màu lẫn lộn).

Vì sao cần: lỗi giao hàng hay nằm ở thứ không ai nhìn lại: video dài thừa 2 giây khung đen ở cuối, tiếng to nhỏ lệch chuẩn nền tảng, fps/độ phân giải
không đúng yêu cầu, tiếng lệch hình sau khi ghép. Chạy một lệnh, thấy bảng ĐẠT/CẢNH BÁO/LỖI.

Mức mặc định (đổi bằng tùy chọn): độ lớn -16 LUFS +-1,5 và đỉnh thật <= -1 dBTP (hợp xem trên điện thoại/mạng xã hội); khung đen > 0,2 s là cảnh báo,
> 0,5 s là lỗi; đứng hình > 1,5 s là cảnh báo (khung cuối giữ cố ý <= 3 s không tính); lệch độ dài tiếng-hình > 0,3 s là cảnh báo.
Các điều kiện có thể đặt: --kich-thuoc 1080x1920, --fps 24, --do-dai 45 --sai-so-do-dai 1.5 (hoặc --dai-toi-thieu/--dai-toi-da).

Lệch tiếng-hình thô: luôn so giờ bắt đầu và độ dài của hai luồng. Thêm --tuong-quan để đo lệch theo nội dung (so nhịp động của hình với nhịp tiếng
trong +-0,6 s; cần numpy). Chỉ là gợi ý: với video có người nói, nhịp miệng/cử động khớp tiếng khá tốt; với cảnh tĩnh hoặc nhạc nền lấn, không đủ tin cậy
(script sẽ nói "không đủ tương quan"). Muốn chắc: xem/nghe lại chỗ có hiệu ứng nổ, vỗ tay, đóng cửa.

Ví dụ:
    python kiem_ban_giao.py ban-cuoi.mp4
    python kiem_ban_giao.py ban-cuoi.mp4 --kich-thuoc 1080x1920 --fps 24 --do-dai 45 --sai-so-do-dai 2 --tuong-quan -o kiem-giao.json
    python kiem_ban_giao.py ban-cuoi.mp4 --nghiem          # mã thoát 3 nếu có LỖI

Cần: ffmpeg + ffprobe. numpy chỉ khi dùng --tuong-quan.
"""
from __future__ import annotations

import math
import os
import re
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np
except Exception:
    np = None

OK, CB, LOI = "OK", "CANH-BAO", "LOI"
NHAN = {OK: "[  OK  ]", CB: "[CẢNH BÁO]", LOI: "[ LỖI ]"}


class Bang:
    def __init__(self):
        self.dong = []

    def them(self, muc, ten, chi_tiet):
        self.dong.append({"muc": muc, "kiem": ten, "chi_tiet": chi_tiet})
        C.in_("%-10s %-26s %s" % (NHAN[muc], ten, chi_tiet))


def co_faststart(duong_dan):
    """True nếu hộp 'moov' nằm trước 'mdat' (phát được ngay khi đang tải). None nếu không phải mp4/mov."""
    try:
        with open(str(duong_dan), "rb") as f:
            pos = 0
            vi_tri = {}
            for _ in range(64):
                f.seek(pos)
                h = f.read(8)
                if len(h) < 8:
                    break
                size = int.from_bytes(h[:4], "big")
                loai = h[4:8].decode("latin-1")
                if size == 1:
                    size = int.from_bytes(f.read(8), "big")
                vi_tri.setdefault(loai, pos)
                if "moov" in vi_tri and "mdat" in vi_tri:
                    break
                if size == 0:
                    break
                pos += size
            if "moov" in vi_tri and "mdat" in vi_tri:
                return vi_tri["moov"] < vi_tri["mdat"]
    except OSError:
        return None
    return None


def quet_ffmpeg(duong_dan, co_hinh, co_tieng):
    """Một lượt ffmpeg chạy blackdetect + freezedetect + silencedetect. Trả dict các khoảng."""
    tham_so = ["-i", duong_dan]
    if co_hinh:
        tham_so += ["-vf", "blackdetect=d=0.1:pix_th=0.10,freezedetect=n=-60dB:d=1.0"]
    else:
        tham_so += ["-vn"]
    if co_tieng:
        tham_so += ["-af", "silencedetect=n=-50dB:d=1.0"]
    else:
        tham_so += ["-an"]
    tham_so += ["-f", "null", "-"]
    kq = C.ffmpeg(tham_so, kiem=False, log="info")
    err = kq.stderr
    den = [(float(a), float(b)) for a, b in re.findall(r"black_start:([0-9.]+)\s+black_end:([0-9.]+)", err)]
    dung = []
    bd = None
    for dong in err.splitlines():
        m = re.search(r"freeze_start:\s*([0-9.]+)", dong)
        if m:
            bd = float(m.group(1))
        m = re.search(r"freeze_end:\s*([0-9.]+)", dong)
        if m and bd is not None:
            dung.append((bd, float(m.group(1))))
            bd = None
    if bd is not None:
        dung.append((bd, None))     # đứng hình tới hết video
    lang = []
    bl = None
    for dong in err.splitlines():
        m = re.search(r"silence_start:\s*([0-9.]+)", dong)
        if m:
            bl = float(m.group(1))
        m = re.search(r"silence_end:\s*([0-9.]+)", dong)
        if m and bl is not None:
            lang.append((bl, float(m.group(1))))
            bl = None
    if bl is not None:
        lang.append((bl, None))
    return {"den": den, "dung": dung, "lang": lang, "loi_ffmpeg": kq.returncode != 0}


def tuong_quan_am_hinh(duong_dan, dai):
    """Trả (độ trễ ms, hệ số tương quan, số mẫu) hoặc None. Độ trễ dương = tiếng đến SAU hình."""
    FPS = 25
    w, h = 64, 36
    gio = []
    truoc = None
    for f in C.doc_khung(duong_dan, w, h, fps=FPS):
        g = f.astype(np.float32).mean(axis=2)
        if truoc is not None:
            gio.append(float(np.abs(g - truoc).mean()))
        truoc = g
    if len(gio) < FPS * 3:
        return None
    hinh = np.array(gio)                       # gio[i] ứng với giây (i+1)/FPS
    x = C.doc_am(duong_dan, sr=16000)
    if len(x) < 16000 * 3:
        return None
    hop = 16000 // FPS
    k = len(x) // hop
    env = 20 * np.log10(np.sqrt((x[: k * hop].reshape(k, hop).astype(np.float64) ** 2).mean(axis=1)) + 1e-6)
    ons = np.abs(np.diff(env))                 # ons[i] ứng với giây (i+1)/FPS; lấy trị tuyệt đối để khớp với 'độ đổi' của hình
    n = min(len(hinh), len(ons))
    hinh, ons = hinh[:n], ons[:n]
    # làm nổi sự kiện: trừ trung bình trượt 1 s
    def chuan(v):
        ker = np.ones(FPS) / FPS
        v = v - np.convolve(v, ker, mode="same")
        s = v.std()
        return (v - v.mean()) / (s if s > 1e-9 else 1.0)
    a_, b_ = chuan(hinh), chuan(ons)
    toi_da = int(0.6 * FPS)                     # +-0,6 s: xa hơn thì nhịp lặp của cảnh dễ gây nhầm đỉnh
    best_l, best_c = 0, -1.0
    for l in range(-toi_da, toi_da + 1):
        if l >= 0:
            c = float(np.mean(a_[: n - l] * b_[l:]))
        else:
            c = float(np.mean(a_[-l:] * b_[: n + l]))
        if c > best_c:
            best_c, best_l = c, l
    return best_l * 1000 // FPS, best_c, n


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("video", help="bản cuối cần kiểm (mp4)")
    ap.add_argument("--kich-thuoc", metavar="RỘNGxCAO", help="độ phân giải mong đợi, ví dụ 1080x1920")
    ap.add_argument("--fps", type=float, help="số khung/giây mong đợi, ví dụ 24 hoặc 30")
    ap.add_argument("--do-dai", type=float, help="độ dài mong đợi, giây")
    ap.add_argument("--sai-so-do-dai", type=float, default=1.0, help="sai số cho phép quanh --do-dai, giây (mặc định 1)")
    ap.add_argument("--dai-toi-thieu", type=float, help="độ dài tối thiểu, giây")
    ap.add_argument("--dai-toi-da", type=float, help="độ dài tối đa, giây")
    ap.add_argument("--lufs", type=float, default=-16.0, help="độ lớn đích LUFS (mặc định -16)")
    ap.add_argument("--sai-so-lufs", type=float, default=1.5, help="sai số cho phép (mặc định 1,5)")
    ap.add_argument("--dinh-toi-da", type=float, default=-1.0, help="đỉnh thật tối đa dBTP (mặc định -1)")
    ap.add_argument("--khong-can-tieng", action="store_true", help="video không cần tiếng (bỏ kiểm tiếng)")
    ap.add_argument("--dung-hinh-toi-da", type=float, default=1.5, help="đứng hình dài hơn số giây này là cảnh báo (mặc định 1,5)")
    ap.add_argument("--giu-cuoi-toi-da", type=float, default=3.0, help="đứng hình kéo tới hết video và không dài quá X giây coi là giữ khung cuối cố ý (mặc định 3)")
    ap.add_argument("--tuong-quan", action="store_true", help="đo thêm lệch tiếng-hình theo nội dung (cần numpy; chỉ để tham khảo)")
    ap.add_argument("-o", "--ra", metavar="TEP.json", help="ghi kết quả ra JSON")
    ap.add_argument("--nghiem", action="store_true", help="mã thoát 3 nếu có dòng LỖI")
    a = ap.parse_args()

    C.can_ffmpeg()
    tt = C.thong_tin(a.video)
    v, am = tt["video"], tt["am"]
    b = Bang()
    C.in_("Kiểm bản giao: %s" % a.video)
    C.in_("-" * 78)
    if not v:
        b.them(LOI, "luồng hình", "không có hình")
        C.thoat_theo(False, a.nghiem)
    dai = tt["dai"]

    # --- độ dài ---
    muc = OK
    ct = "%.2f s" % dai
    if a.do_dai is not None:
        if abs(dai - a.do_dai) > a.sai_so_do_dai:
            muc, ct = LOI, "%.2f s, lệch %.2f s so với mong đợi %.2f s (cho phép +-%.1f)" % (dai, dai - a.do_dai, a.do_dai, a.sai_so_do_dai)
    if a.dai_toi_thieu is not None and dai < a.dai_toi_thieu:
        muc, ct = LOI, "%.2f s ngắn hơn mức tối thiểu %.1f s" % (dai, a.dai_toi_thieu)
    if a.dai_toi_da is not None and dai > a.dai_toi_da:
        muc, ct = LOI, "%.2f s dài hơn mức tối đa %.1f s" % (dai, a.dai_toi_da)
    b.them(muc, "độ dài", ct)

    # --- kích thước, fps, codec ---
    ct = "%dx%d" % (v["w"], v["h"])
    muc = OK
    if a.kich_thuoc:
        W, H = C.doc_hai_so(a.kich_thuoc, "--kich-thuoc")
        if (v["w"], v["h"]) != (W, H):
            muc, ct = LOI, "%dx%d, mong đợi %dx%d" % (v["w"], v["h"], W, H)
    b.them(muc, "độ phân giải", ct)
    muc, ct = OK, "%.3f fps" % v["fps"]
    if a.fps and abs(v["fps"] - a.fps) > 0.02:
        muc, ct = LOI, "%.3f fps, mong đợi %g" % (v["fps"], a.fps)
    b.them(muc, "khung hình/giây", ct)
    muc = OK
    ct = "%s, %s" % (v["codec"], v["pix_fmt"])
    if v["pix_fmt"] and v["pix_fmt"] != "yuv420p":
        muc = CB
        ct += " (nền tảng/trình phát phổ thông cần yuv420p)"
    if v["codec"] not in ("h264", "hevc"):
        muc = CB
        ct += " (nên dùng h264 để phát được mọi nơi)"
    b.them(muc, "mã hóa hình", ct)
    dong_nhat, to_hop = C.the_mau_dong_nhat(a.video)
    b.them(OK if dong_nhat else CB, "thẻ màu", "đồng nhất (%s)" % (", ".join(x for x in to_hop[0].split(",") if x) if to_hop else "không gắn") if dong_nhat
           else "%d bộ thẻ màu khác nhau trong cùng video (màu có thể nhảy ở chỗ nối trên một số trình phát)" % len(to_hop))
    fs = co_faststart(a.video)
    if fs is False:
        b.them(CB, "faststart", "hộp moov nằm sau dữ liệu: phát trực tuyến sẽ chậm bắt đầu. Ghi lại với -movflags +faststart")
    elif fs is True:
        b.them(OK, "faststart", "phát được ngay khi tải")

    # --- tiếng ---
    if am is None:
        b.them(OK if a.khong_can_tieng else LOI, "luồng tiếng", "không có tiếng" + ("" if a.khong_can_tieng else " (video cần có tiếng)"))
        dl = None
    else:
        ct = "%s, %d Hz, %d kênh" % (am["codec"], am["sr"], am["kenh"])
        b.them(OK if am["sr"] in (44100, 48000) else CB, "luồng tiếng", ct)
        dl = C.do_do_lon(a.video, I=a.lufs)
        if dl is None or not math.isfinite(dl["i"]):
            b.them(LOI, "độ lớn tiếng", "tiếng im lặng hoặc không đo được")
        else:
            muc = OK
            ct = "%.1f LUFS, đỉnh thật %.1f dBTP, dải động %.1f LU" % (dl["i"], dl["tp"], dl["lra"])
            if abs(dl["i"] - a.lufs) > a.sai_so_lufs:
                muc = CB
                ct += "  (lệch %+.1f so với đích %.0f: chạy chuan_am.py)" % (dl["i"] - a.lufs, a.lufs)
            if dl["tp"] > a.dinh_toi_da:
                muc = LOI if dl["tp"] > -0.3 else CB
                ct += "  (đỉnh cao hơn %.1f dBTP: dễ méo khi nền tảng nén lại)" % a.dinh_toi_da
            b.them(muc, "độ lớn tiếng", ct)

    # --- một lượt quét đen / đứng hình / lặng ---
    quet = quet_ffmpeg(a.video, True, am is not None)
    for (t0, t1) in quet["den"]:
        d = t1 - t0
        muc = LOI if d > 0.5 else (CB if d > 0.2 else OK)
        b.them(muc, "khung đen", "giây %.2f - %.2f (%.2f s)%s" % (t0, t1, d, "" if muc != OK else " (ngắn, chấp nhận được)"))
    if not quet["den"]:
        b.them(OK, "khung đen", "không thấy")
    co_dung = False
    for (t0, t1) in quet["dung"]:
        het = t1 is None or t1 >= dai - 0.1
        t1 = dai if t1 is None else t1
        d = t1 - t0
        if het and d <= a.giu_cuoi_toi_da:
            b.them(OK, "giữ khung cuối", "giây %.2f - hết (%.2f s): bình thường nếu cố ý giữ khung cuối" % (t0, d))
        elif d > a.dung_hinh_toi_da:
            co_dung = True
            b.them(CB, "đứng hình", "giây %.2f - %.2f (%.2f s): hình không đổi, kiểm lại có phải clip bị đơ không" % (t0, t1, d))
    if not co_dung and not any(t1 is None or t1 >= dai - 0.1 for _, t1 in quet["dung"]):
        b.them(OK, "đứng hình", "không có đoạn đứng quá %.1f s" % a.dung_hinh_toi_da)
    if am is not None:
        dau_lang = [(t0, t1) for t0, t1 in quet["lang"] if t0 < 0.3]
        if dau_lang and (dau_lang[0][1] is None or dau_lang[0][1] > 1.2):
            b.them(CB, "lặng đầu", "tiếng im %.2f s đầu video (người xem có thể tưởng lỗi tiếng)" % (dai if dau_lang[0][1] is None else dau_lang[0][1]))
        dai_lang = [(t0, (dai if t1 is None else t1)) for t0, t1 in quet["lang"] if t0 >= 0.3 and ((dai if t1 is None else t1) - t0) >= 2.0]
        for t0, t1 in dai_lang:
            b.them(OK, "khoảng im dài", "giây %.2f - %.2f (%.1f s): thông tin, kiểm xem có chủ ý không" % (t0, t1, t1 - t0))

    # --- lệch tiếng-hình ---
    if am is not None:
        ls = abs((v["bat_dau"] or 0) - (am["bat_dau"] or 0))
        ld = abs(v["dai"] - am["dai"])
        muc = CB if (ls > 0.1 or ld > 0.3) else OK
        b.them(muc, "đồng bộ (thô)", "giờ bắt đầu hình %.3f / tiếng %.3f; độ dài hình %.2f / tiếng %.2f s%s" % (
            v["bat_dau"] or 0, am["bat_dau"] or 0, v["dai"], am["dai"], "" if muc == OK else "  <-- lệch, kiểm lại bước ghép"))
        if a.tuong_quan:
            C.yeu_cau("numpy", np, "--tuong-quan")
            r = tuong_quan_am_hinh(a.video, dai)
            if r is None:
                b.them(OK, "tương quan tiếng-hình", "video quá ngắn hoặc thiếu tiếng để đo")
            else:
                lag, cc, n = r
                if cc < 0.25:
                    b.them(OK, "tương quan tiếng-hình", "hệ số %.2f quá thấp: không đủ tương quan để kết luận (thường gặp với cảnh tĩnh hoặc nhạc nền lấn)" % cc)
                elif abs(lag) > 160:
                    b.them(CB, "tương quan tiếng-hình", "nghi lệch %+d ms (%s), hệ số %.2f: THAM KHẢO, hãy nghe/xem lại chỗ có hiệu ứng rõ" % (lag, "tiếng đến sau hình" if lag > 0 else "tiếng đến trước hình", cc))
                else:
                    b.them(OK, "tương quan tiếng-hình", "độ trễ ước lượng %+d ms, hệ số %.2f: khớp" % (lag, cc))

    so_loi = sum(1 for d in b.dong if d["muc"] == LOI)
    so_cb = sum(1 for d in b.dong if d["muc"] == CB)
    C.in_("-" * 78)
    if so_loi:
        kl = "KHÔNG ĐẠT: %d lỗi, %d cảnh báo. Sửa lỗi rồi kiểm lại trước khi giao." % (so_loi, so_cb)
    elif so_cb:
        kl = "ĐẠT, CÓ %d CẢNH BÁO: xem từng dòng [CẢNH BÁO], quyết định chấp nhận hay sửa." % so_cb
    else:
        kl = "ĐẠT: không thấy vấn đề kỹ thuật."
    C.in_("KẾT LUẬN: " + kl)
    C.in_("(Phép kiểm kỹ thuật không thay cho việc xem và nghe bản cuối một lần từ đầu đến cuối.)")
    if a.ra:
        C.ghi_json(a.ra, {"tep": Path(a.video).name, "dai": round(dai, 3), "ket_qua": b.dong, "so_loi": so_loi, "so_canh_bao": so_cb,
                          "ket_luan": "khong-dat" if so_loi else ("dat-co-canh-bao" if so_cb else "dat")})
        C.in_("Đã ghi " + a.ra)
    C.thoat_theo(so_loi == 0, a.nghiem)


if __name__ == "__main__":
    main()
