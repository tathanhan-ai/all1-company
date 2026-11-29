# -*- coding: utf-8 -*-
"""Dựng MASTER không chữ từ nhiều clip: cắt từng đoạn, đưa về cùng độ phân giải/fps, cân độ lớn tiếng từng đoạn, nối lại.

Ra thư mục -o:   master.mp4 (hình đã nối + tiếng),  giong.wav (toàn bộ tiếng 48 kHz stereo, để trộn nhạc/hiệu ứng sau),
                 moc-clip.json (giờ bắt đầu/kết thúc của từng đoạn trong master: dùng đặt chữ, hiệu ứng, kiểm chỗ nối).

Mỗi đoạn mô tả bằng một chuỗi:
    clip.mp4              cả clip
    clip.mp4#1.2-8.5      theo GIÂY: từ giây 1,2 đến giây 8,5 (bỏ trống một đầu = từ đầu/tới cuối: clip.mp4#-8.5, clip.mp4#2-)
    clip.mp4@157          theo KHUNG: giữ 157 khung đầu (cắt đuôi chính xác tới khung, hợp khi đã biết khung cuối của lời nói)
    clip.mp4#2@100        kết hợp: bắt đầu giây 2, giữ 100 khung
hoặc viết trong edit.json (nên dùng khi nhiều clip; cat_shot.py --loi đề xuất sẵn ss/to):
    [{"clip": "C01", "ss": 0, "to": 6.4},
     {"clip": "C02.mp4", "khung": 157, "khop_tong": true},
     {"clip": "C03", "ss": 1.0, "tat_tieng": true}]
    (tên không có đuôi sẽ tự thêm .mp4; đường dẫn tương đối tính từ --thu-muc-clip hoặc thư mục hiện tại)

Việc làm cho từng đoạn:
  - đưa về --kich-thuoc (mặc định theo clip đầu) và --fps (mặc định theo clip đầu); khác tỉ lệ thì --co-gian: crop (cắt tràn, mặc định),
    pad (viền đen), keo (kéo méo);
  - cân độ lớn tiếng về --chuan-am LUFS (loudnorm 2 lượt, đo trên đúng đoạn dùng; mặc định -17, đặt 0 để tắt) kèm mờ vào/ra 20/50 ms
    chống tiếng "tách" ở chỗ nối. Clip không có tiếng hoặc "tat_tieng": im lặng;
  - --duoi-tieng 0.14: giữ thêm 0,14 s tiếng SAU chỗ cắt hình rồi trộn đè lên đầu đoạn kế (khi chữ cuối bị cụt). Mặc định 0, bật chỉ khi cần
    vì đuôi có thể kéo theo tiếng thừa của cảnh bị cắt (kiểm bằng kiem_tieng.py);
  - --khop-tong (hoặc "khop_tong": true cho từng đoạn): khớp TÔNG màu đầu đoạn với cuối đoạn trước, chỉ chỉnh tông (R/G/B gain, kẹp ±3 %,
    giữ nguyên độ sáng). CHỈ nên dùng khi hai đoạn là CÙNG MỘT CẢNH và công cụ AI trôi màu giữa hai clip; đừng dùng khi đổi cảnh thật.

Ví dụ:
    python dung_clip.py -o dung/ C01.mp4#0-6.4 C02.mp4@157 C03.mp4
    python dung_clip.py -o dung/ --edit edit.json --thu-muc-clip clip-sach --kich-thuoc 1080x1920 --fps 24
    python dung_clip.py -o dung/ --edit edit.json --khop-tong --duoi-tieng 0.14

Cần: ffmpeg + numpy.
"""
from __future__ import annotations

import json
import math
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

try:
    import numpy as np
except Exception:
    np = None

SR = 48000


def fps_dep(f):
    """Đổi fps thực về dạng chuẩn (23.976 -> 24000/1001...) để nối clip không lệch."""
    for gan, chuoi in ((23.976, "24000/1001"), (29.97, "30000/1001"), (59.94, "60000/1001")):
        if abs(f - gan) < 0.02:
            return chuoi
    if abs(f - round(f)) < 0.02:
        return str(int(round(f)))
    return "%.3f" % f


def fps_so(chuoi):
    if "/" in chuoi:
        a, b = chuoi.split("/")
        return float(a) / float(b)
    return float(chuoi)


def doc_spec(s):
    """Tách 'duong_dan[#ss-to][@N]' -> dict."""
    if Path(s).is_file():
        return {"clip": s}
    m = re.search(r"@(\d+)$", s)
    khung = None
    if m:
        khung = int(m.group(1))
        s = s[:m.start()]
    ss = to = None
    m = re.search(r"#([0-9.:]*)-([0-9.:]*)$", s)
    if m:
        ss = C.doc_giay(m.group(1)) if m.group(1) else None
        to = C.doc_giay(m.group(2)) if m.group(2) else None
        s = s[:m.start()]
    else:
        m = re.search(r"#([0-9.:]+)$", s)
        if m:
            ss = C.doc_giay(m.group(1))
            s = s[:m.start()]
    d = {"clip": s}
    if ss is not None:
        d["ss"] = ss
    if to is not None:
        d["to"] = to
    if khung is not None:
        d["khung"] = khung
    return d


def tim_tep_clip(ten, thu_muc):
    p = Path(ten)
    cac = [p] if p.is_absolute() else [Path(thu_muc) / p, p]
    for c in cac:
        for ext in ("", ".mp4", ".mov", ".mkv", ".webm"):
            q = Path(str(c) + ext)
            if q.is_file():
                return q
    C.loi("Không thấy clip '%s' (đã tìm trong '%s' và thư mục hiện tại, thử cả đuôi .mp4/.mov/.mkv/.webm)." % (ten, thu_muc))


MA_TRAN = {"bt709": "bt709", "smpte170m": "smpte170m", "bt470bg": "bt470bg", "fcc": "fcc", "smpte240m": "smpte240m", "bt2020nc": "bt2020ncl", "bt2020c": "bt2020cl"}


def bo_loc_mau(v):
    """Chuẩn hóa mọi đoạn về BT.709 giới hạn dải (tv) để master có thẻ màu đồng nhất.

    Vì sao: các clip gốc hay gắn thẻ màu khác nhau (vd matrix smpte170m = kiểu 601, hay không gắn). Nối chúng thành một master có nhiều thẻ khác nhau thì
    ffmpeg dựng lại bộ lọc ở chỗ đổi thẻ và lớp chữ chồng lên sẽ biến mất, trình phát cũng có thể hiển thị màu lệch.
    Màu thật được GIỮ: chuyển ma trận bằng bộ lọc `colorspace` (swscale không chuyển ma trận được); chỉ đổi ma trận, giữ nguyên primaries/transfer.
    Clip không gắn thẻ: theo thói quen trình phát (cao >= 720 coi là BT.709, thấp hơn coi là BT.601). Không xử lý nguồn HDR/BT.2020.
    """
    cs = (v.get("color_space") or "").lower()
    vao = MA_TRAN.get(cs) or ("bt709" if v["h"] >= 720 else "smpte170m")
    pc = (v.get("color_range") or "").lower() in ("pc", "jpeg")
    loc = []
    if vao != "bt709" or pc:
        loc.append("format=yuv420p")
        loc.append("colorspace=space=bt709:primaries=bt709:trc=bt709:range=tv:ispace=%s:iprimaries=bt709:itrc=bt709:irange=%s:format=yuv420p" % (vao, "pc" if pc else "tv"))
    return loc


def bo_loc_hinh(v, w, h, co_gian):
    loc = []
    if (v["w"], v["h"]) != (w, h):
        if co_gian == "crop":
            loc.append("scale=%d:%d:force_original_aspect_ratio=increase:flags=lanczos,crop=%d:%d" % (w, h, w, h))
        elif co_gian == "pad":
            loc.append("scale=%d:%d:force_original_aspect_ratio=decrease:flags=lanczos,pad=%d:%d:(ow-iw)/2:(oh-ih)/2:color=black" % (w, h, w, h))
        else:
            loc.append("scale=%d:%d:flags=lanczos" % (w, h))
    return loc + bo_loc_mau(v)


def do_ben(src, ss, d, fps_ra, vung):
    """Trung bình BGR của 6 khung đầu và 12 khung cuối đoạn (đọc thu nhỏ). Trả (dau, cuoi) hoặc (None, None)."""
    tt = C.thong_tin(src)
    w, h = C.kich_thuoc_phan_tich(tt["video"]["w"], tt["video"]["h"], 160)
    fr = [f for f in C.doc_khung(src, w, h, fps=fps_ra, ss=ss, t=d)]
    if len(fr) < 2:
        return None, None

    def tb(ds):
        x0, y0, x1, y1 = vung
        H, W = ds[0].shape[:2]
        vals = [f[int(H * y0):max(int(H * y1), int(H * y0) + 1), int(W * x0):max(int(W * x1), int(W * x0) + 1)].reshape(-1, 3).mean(0) for f in ds]
        return np.median(np.array(vals), axis=0)       # BGR
    return tb(fr[:6]), tb(fr[-12:])


def am_da_loc(src, ss, t, af):
    """Đọc âm thanh đã qua bộ lọc `af` thành mảng (2, n) float32 48 kHz."""
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error", "-ss", "%.4f" % ss, "-i", str(src), "-t", "%.4f" % t, "-vn"]
    if af:
        cmd += ["-af", af]
    cmd += ["-ac", "2", "-ar", str(SR), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0:
        C.loi("ffmpeg không đọc được tiếng của '%s':\n%s" % (src, C.duoi(r.stderr.decode("utf-8", "replace"), 600)))
    x = np.frombuffer(r.stdout, dtype="<f4")
    return x[: len(x) // 2 * 2].reshape(-1, 2).T.copy()


def can_do_dai(x, n):
    if x.shape[1] >= n:
        return x[:, :n]
    return np.concatenate([x, np.zeros((2, n - x.shape[1]), dtype=x.dtype)], axis=1)


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("doan", nargs="*", help="các đoạn theo thứ tự nối (xem cách viết ở trên) hoặc dùng --edit")
    ap.add_argument("-o", "--ra", required=True, metavar="THƯ_MỤC", help="thư mục ra (master.mp4, giong.wav, moc-clip.json)")
    ap.add_argument("--edit", metavar="EDIT.json", help="danh sách đoạn trong JSON (thay cho các đoạn viết ở dòng lệnh)")
    ap.add_argument("--thu-muc-clip", default=".", help="thư mục chứa clip khi tên trong edit.json/dòng lệnh là tên tương đối (mặc định thư mục hiện tại)")
    ap.add_argument("--kich-thuoc", metavar="RỘNGxCAO", help="ví dụ 1080x1920 (mặc định theo clip đầu)")
    ap.add_argument("--fps", help="số khung/giây ra: 24, 30, 23.976... (mặc định theo clip đầu)")
    ap.add_argument("--co-gian", choices=["crop", "pad", "keo"], default="crop", help="khi khác tỉ lệ: crop (mặc định), pad (viền đen), keo (kéo méo)")
    ap.add_argument("--crf", type=int, default=14, help="chất lượng x264, nhỏ = đẹp/nặng (mặc định 14)")
    ap.add_argument("--preset", default="medium", help="preset x264 (mặc định medium)")
    ap.add_argument("--chuan-am", type=float, default=-17.0, help="LUFS đích cho từng đoạn; 0 = không chuẩn (mặc định -17)")
    ap.add_argument("--dinh", type=float, default=-1.5, help="đỉnh thật tối đa dBTP khi chuẩn âm (mặc định -1,5)")
    ap.add_argument("--duoi-tieng", type=float, default=0.0, help="giữ thêm X giây tiếng sau chỗ cắt hình (mặc định 0; thử 0,14)")
    ap.add_argument("--khop-tong", action="store_true", help="khớp tông màu đầu mỗi đoạn với cuối đoạn trước (chỉ cho cùng một cảnh)")
    ap.add_argument("--gioi-han-tong", type=float, default=0.03, help="mức chỉnh tông tối đa mỗi kênh (mặc định 0,03 = 3%%)")
    ap.add_argument("--khop-ca-do-sang", action="store_true", help="khi khớp tông, khớp luôn độ sáng (mặc định chỉ tông để khỏi tối dần qua nhiều đoạn)")
    ap.add_argument("--vung-tong", default="0,0,1,1", metavar="x0,y0,x1,y1", help="vùng khung dùng để đo tông (tỉ lệ 0-1; nên chọn mảng nền tĩnh). Mặc định cả khung")
    ap.add_argument("--khong-tieng", action="store_true", help="master.mp4 không kèm tiếng (giong.wav vẫn ghi)")
    ap.add_argument("--giu-doan", action="store_true", help="giữ lại thư mục doan/ chứa các đoạn trung gian")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.yeu_cau("numpy", np, "dung_clip.py")
    if a.edit and a.doan:
        C.loi("Chỉ dùng MỘT trong hai: các đoạn ở dòng lệnh hoặc --edit.")
    if a.edit:
        C.phai_co_tep(a.edit, "edit.json")
        edit = json.loads(Path(a.edit).read_text(encoding="utf-8"))
        if isinstance(edit, dict):
            edit = edit.get("doan") or edit.get("edit") or edit.get("clips") or []
    elif a.doan:
        edit = [doc_spec(s) for s in a.doan]
    else:
        C.loi("Chưa có đoạn nào. Đưa các clip ở dòng lệnh hoặc --edit edit.json. Xem: python dung_clip.py --help")
    if not edit:
        C.loi("Danh sách đoạn rỗng.")
    try:
        vung_tong = tuple(float(x) for x in a.vung_tong.split(","))
        assert len(vung_tong) == 4
    except Exception:
        C.loi("--vung-tong phải là bốn số x0,y0,x1,y1.")

    out = Path(a.ra)
    out.mkdir(parents=True, exist_ok=True)
    tmp = out / "doan"
    tmp.mkdir(exist_ok=True)

    nguon = []
    for it in edit:
        nguon.append(tim_tep_clip(it["clip"], a.thu_muc_clip))
    tt0 = C.thong_tin(nguon[0])
    if not tt0["video"]:
        C.loi("'%s' không có hình." % nguon[0])
    if a.kich_thuoc:
        W, H = C.doc_hai_so(a.kich_thuoc, "--kich-thuoc")
    else:
        W, H = tt0["video"]["w"], tt0["video"]["h"]
    W -= W % 2
    H -= H % 2
    fps_chuoi = a.fps if a.fps else fps_dep(tt0["video"]["fps"])
    FPS = fps_so(fps_chuoi)
    C.in_("Đích: %dx%d, %s fps, %d đoạn, chuẩn âm %s" % (W, H, fps_chuoi, len(edit), ("%.0f LUFS" % a.chuan_am) if a.chuan_am else "tắt"))

    moc, am_thanh_doan, duoi_doan, vid_files = [], [], [], []
    t_khung = 0
    cuoi_tru = None      # BGR cuối đoạn trước sau khi đã chỉnh (cho --khop-tong)
    dung_tong = a.khop_tong or any(bool(e.get("khop_tong")) for e in edit)
    for i, (it, src) in enumerate(zip(edit, nguon)):
        tt = C.thong_tin(src)
        v = tt["video"]
        if not v:
            C.loi("'%s' không có hình." % src)
        sfps = v["fps"] or FPS
        ss = float(it["ss"]) if it.get("ss") is not None else 0.0
        khung = it.get("khung", it.get("so_khung"))
        if it.get("to") is not None:
            to = float(it["to"])
        elif khung:
            to = ss + int(khung) / sfps
        else:
            to = tt["dai"]
        to = min(to, tt["dai"])
        if to - ss <= 0.05:
            C.loi("Đoạn %d (%s): điểm vào %.2f s không nhỏ hơn điểm ra %.2f s (clip dài %.2f s)." % (i + 1, src.name, ss, to, tt["dai"]))
        n_khung = max(1, int(round((to - ss) * FPS)))
        d = n_khung / FPS

        # --- tông màu ---
        gain = None
        if dung_tong:
            dau, cuoi = do_ben(src, ss, d, FPS, vung_tong)
            if bool(it.get("khop_tong", a.khop_tong)) and i > 0 and cuoi_tru is not None and dau is not None:
                g_tho = cuoi_tru / np.maximum(dau, 1.0)
                g = np.clip(g_tho, 1 - a.gioi_han_tong, 1 + a.gioi_han_tong)
                if np.any(np.abs(g_tho / math.exp(float(np.mean(np.log(g_tho)))) - 1) > a.gioi_han_tong):
                    C.canh_bao("Đoạn %d: tông lệch hơn mức chỉnh tối đa (%.0f%%/kênh), chỉnh xong vẫn còn lệch. Nên tạo lại clip hoặc đổi chỗ cắt." % (i + 1, 100 * a.gioi_han_tong))
                if not a.khop_ca_do_sang:
                    g = g / math.exp(float(np.mean(np.log(g))))
                gain = g                                   # thứ tự BGR
                C.in_("  [tông] đoạn %d: gain R/G/B = %.3f / %.3f / %.3f" % (i + 1, g[2], g[1], g[0]))
            cuoi_tru = None if cuoi is None else cuoi * (gain if gain is not None else 1.0)

        # --- hình ---
        seg = tmp / ("seg_%02d.mp4" % i)
        loc = bo_loc_hinh(v, W, H, a.co_gian)
        if gain is not None:
            loc.append("colorchannelmixer=rr=%.5f:gg=%.5f:bb=%.5f" % (gain[2], gain[1], gain[0]))
        loc += ["fps=%s" % fps_chuoi, "setsar=1", "format=yuv420p", "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv"]
        C.ffmpeg(["-ss", "%.4f" % ss, "-i", src, "-frames:v", n_khung, "-an", "-vf", ",".join(loc), "-c:v", "libx264", "-crf", a.crf,
                  "-preset", a.preset, "-pix_fmt", "yuv420p", "-r", fps_chuoi, "-video_track_timescale", "90000",
                  "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv", seg])
        n_that = C.thong_tin(seg)["video"]["so_khung"] or n_khung
        if n_that != n_khung:
            C.canh_bao("Đoạn %d (%s): chỉ có %d/%d khung (đoạn vượt quá độ dài clip)." % (i + 1, src.name, n_that, n_khung))
        n_khung = n_that
        d = n_khung / FPS
        vid_files.append(seg)

        # --- tiếng ---
        n_mau = int(round(d * SR))
        co_tieng = tt["am"] is not None and not it.get("tat_tieng")
        if not co_tieng:
            body = np.zeros((2, n_mau), dtype=np.float32)
            tail = None
            ghi = "im lặng" + (" (tắt)" if it.get("tat_tieng") else " (clip không có tiếng)")
        else:
            loc_am = None
            ghi = "không chuẩn"
            if a.chuan_am:
                do = C.do_do_lon(str(src), ss=ss, t=d, I=a.chuan_am, TP=a.dinh)
                loc_am = C.bo_loc_chuan_am(do, a.chuan_am, a.dinh)
                if do is None or loc_am is None:
                    ghi = "gần im lặng, giữ nguyên"
                else:
                    ghi = "%.1f -> %.0f LUFS" % (do["i"], a.chuan_am)
            dai_doc = d + (a.duoi_tieng if a.duoi_tieng > 0 and to < tt["dai"] - 0.02 else 0.0)
            x = am_da_loc(src, ss, dai_doc, loc_am)
            body = can_do_dai(x, n_mau)
            tail = x[:, n_mau:] if x.shape[1] > n_mau else None
            nv, nr = int(0.02 * SR), int(0.05 * SR)
            body = body.copy()
            body[:, :min(nv, n_mau)] *= np.linspace(0, 1, min(nv, n_mau))[None, :]
            if tail is None:
                body[:, -min(nr, n_mau):] *= np.linspace(1, 0, min(nr, n_mau))[None, :]
            else:
                tail = tail.copy()
                tail[:, -min(nr, tail.shape[1]):] *= np.linspace(1, 0, min(nr, tail.shape[1]))[None, :]
        am_thanh_doan.append(body)
        duoi_doan.append(tail)
        moc.append({"stt": i + 1, "clip": src.name, "ss": round(ss, 3), "to": round(ss + d, 3), "t0": round(t_khung / FPS, 3), "t1": round((t_khung + n_khung) / FPS, 3),
                    "so_khung": n_khung, "khop_tong": gain is not None, "tieng": ghi})
        C.in_("Đoạn %2d  %-22s %6.2f-%-6.2f -> %7.2f s   tiếng: %s" % (i + 1, src.name[:22], ss, ss + d, t_khung / FPS, ghi))
        t_khung += n_khung

    # --- ghép tiếng ---
    tong_mau = sum(x.shape[1] for x in am_thanh_doan)
    mix = np.zeros((2, tong_mau + SR), dtype=np.float32)
    pos = 0
    for k, body in enumerate(am_thanh_doan):
        mix[:, pos:pos + body.shape[1]] += body
        if duoi_doan[k] is not None and k + 1 < len(am_thanh_doan):
            tl = duoi_doan[k]
            mix[:, pos + body.shape[1]:pos + body.shape[1] + tl.shape[1]] += tl
        pos += body.shape[1]
    mix = mix[:, :tong_mau]
    dinh = float(np.max(np.abs(mix))) if mix.size else 0.0
    if dinh > 1.0:
        C.canh_bao("Tiếng ghép vượt 0 dBFS (%.2f): hạ nhỏ lại để khỏi méo." % dinh)
        mix = mix / dinh * 0.98
    giong = out / "giong.wav"
    C.ghi_wav(giong, mix, SR)

    # --- nối hình ---
    ds = tmp / "ds.txt"
    ds.write_text("".join("file '%s'\n" % p.name for p in vid_files), encoding="utf-8")
    master = out / "master.mp4"
    cmd = ["-f", "concat", "-safe", "0", "-i", ds]
    if a.khong_tieng:
        cmd += ["-c:v", "copy", "-an"]
    else:
        cmd += ["-i", giong, "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-shortest"]
    C.ffmpeg(cmd + ["-movflags", "+faststart", master])
    C.ghi_json(out / "moc-clip.json", moc)
    if not a.giu_doan:
        shutil.rmtree(tmp, ignore_errors=True)
    tt_ra = C.thong_tin(master)
    C.in_("XONG: %s  %dx%d  %.2f s  %.2f fps  | %s | %s" % (master, tt_ra["video"]["w"], tt_ra["video"]["h"], tt_ra["dai"], tt_ra["video"]["fps"], giong, out / "moc-clip.json"))


if __name__ == "__main__":
    main()
