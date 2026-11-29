# -*- coding: utf-8 -*-
"""Ghép BẢN CUỐI: master (hình) + lớp chữ/đồ họa PNG có alpha + giọng + hiệu ứng âm (SFX) + nhạc nền -> một file mp4.

Âm thanh: giọng giữ nguyên làm chuẩn; nhạc nền được đặt thấp hơn giọng đúng --nhac-db dB (đo theo độ lớn LUFS, không theo đỉnh), SFX trộn thêm;
rồi chuẩn hóa tổng về --chuan LUFS bằng loudnorm 2 lượt. Hình: master giữ nguyên (không dựng lại màu), lớp chữ chồng lên bằng ffmpeg,
có thể giữ khung cuối thêm N giây để nhạc chốt ngân (--giu-khung-cuoi).

Vì sao ghép bằng ffmpeg thay vì dựng lại hình: nhiều bộ dựng chữ làm đổi màu video (đổi không gian màu); chữ vẽ riêng trên nền trong suốt rồi chồng lên thì hình gốc không bị đụng tới.

Đầu vào:
    master          video đã dựng (dung_clip.py ghi master.mp4). Tiếng trong master KHÔNG dùng nếu có --giong; nếu không có --giong sẽ lấy tiếng của master.
    --giong         giọng/tiếng thoại (giong.wav của dung_clip.py)
    --overlay       lớp chữ: thư mục chuỗi PNG (element-0000.png...), mẫu glob, hoặc video có alpha (.mov ProRes 4444, .webm VP9 alpha); khung k ứng với khung k của master
    --sfx           WAV hiệu ứng đã soạn (soan_sfx.py), đặt đúng giờ từ giây 0
    --nhac          WAV/MP3 nhạc nền (soan_nhac.py hoặc nhạc người dùng có bản quyền)
Ra: -o ban-cuoi.mp4 (và ban-cuoi-720p.mp4 nếu --ban-nhe-720).

Mức tham khảo: --nhac-db -11 (nhạc nghe rõ nhưng không át lời); nhạc buồn/trầm có thể -13; nếu người nghe chủ yếu dùng loa điện thoại ngoài trời nên giữ -11 đến -9.
--nhuong-giong bật thêm "nhạc tự hạ khi có giọng" (sidechain nhẹ: đo thử với giọng thường, nhạc hạ khoảng 6 dB lúc có tiếng nói và gần như không đổi lúc im), hợp khi nhạc có nhiều dải giữa.

Ví dụ:
    python ghep_cuoi.py dung/master.mp4 -o ban-cuoi.mp4 --giong dung/giong.wav --overlay chu/ --nhac nhac.wav --sfx sfx.wav
    python ghep_cuoi.py dung/master.mp4 -o ban-cuoi.mp4 --giong dung/giong.wav --nhac nhac.wav --nhac-db -13 --giu-khung-cuoi 2 --ban-nhe-720
    python ghep_cuoi.py dung/master.mp4 -o ban-cuoi.mp4 --overlay chu.webm      # chỉ thêm chữ, giữ tiếng gốc của master

Cần: ffmpeg (không cần thư viện Python nào khác).
"""
from __future__ import annotations

import glob
import math
import os
import re
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

SR = 48000


def mau_png(ds):
    """Từ danh sách PNG đã sắp xếp, suy ra mẫu printf (element-%04d.png) và số bắt đầu."""
    ten = Path(ds[0]).name
    m = re.search(r"(\d+)(\.[A-Za-z0-9]+)$", ten)
    if not m:
        C.loi("Tên tệp PNG overlay phải kết thúc bằng số thứ tự (ví dụ element-0000.png), nhận được '%s'." % ten)
    so = m.group(1)
    mau = ten[:m.start(1)] + "%0" + str(len(so)) + "d" + m.group(2)
    return str(Path(ds[0]).parent / mau), int(so)


def nguon_overlay(duong_dan, fps):
    """Trả (danh sách tham số -i cho ffmpeg, rộng, cao) của overlay."""
    p = str(duong_dan)
    if os.path.isdir(p):
        ds = C.sap_xep_tu_nhien(glob.glob(os.path.join(p, "*.png")))
    elif any(c in p for c in "*?["):
        ds = C.sap_xep_tu_nhien(glob.glob(p))
    elif os.path.isfile(p) and p.lower().endswith(".png"):
        ds = [p]
    else:
        ds = None
    if ds is not None:
        if not ds:
            C.loi("Không tìm thấy PNG overlay trong '%s'." % p)
        mau, bat_dau = mau_png(ds)
        im = C.thong_tin(ds[0])["video"]
        return ["-framerate", "%s" % fps, "-start_number", str(bat_dau), "-i", mau], im["w"], im["h"], len(ds)
    if os.path.isfile(p):
        tt = C.thong_tin(p)
        if not tt["video"]:
            C.loi("Overlay '%s' không có hình." % p)
        giai_ma = ["-c:v", "libvpx-vp9"] if p.lower().endswith(".webm") else []
        return giai_ma + ["-i", p], tt["video"]["w"], tt["video"]["h"], None
    C.loi("Không thấy overlay: %s" % p)


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("master", help="video master (hình) đã dựng")
    ap.add_argument("-o", "--ra", required=True, metavar="BAN-CUOI.mp4", help="tệp mp4 ra")
    ap.add_argument("--giong", metavar="WAV", help="giọng/tiếng thoại (mặc định lấy tiếng của master)")
    ap.add_argument("--overlay", metavar="THƯ_MỤC|GLOB|VIDEO", help="lớp chữ có alpha")
    ap.add_argument("--fps-overlay", type=float, help="fps chuỗi PNG (mặc định bằng fps master)")
    ap.add_argument("--sfx", metavar="WAV", help="hiệu ứng âm đã soạn sẵn")
    ap.add_argument("--sfx-db", type=float, default=0.0, help="tăng/giảm SFX, dB (mặc định 0)")
    ap.add_argument("--nhac", metavar="WAV|MP3", help="nhạc nền")
    ap.add_argument("--nhac-db", type=float, default=-11.0, help="nhạc thấp hơn giọng bao nhiêu dB LUFS (mặc định -11)")
    ap.add_argument("--nhuong-giong", action="store_true", help="nhạc tự hạ thêm ~6 dB khi có giọng (sidechain nhẹ)")
    ap.add_argument("--lap-nhac", action="store_true", help="nhạc ngắn hơn video thì lặp lại (mặc định để trống phần thiếu)")
    ap.add_argument("--giu-khung-cuoi", type=float, default=0.0, metavar="GIÂY", help="giữ khung hình cuối thêm X giây (nhạc chốt ngân, chữ kêu gọi nằm lại)")
    ap.add_argument("--tong-giay", type=float, help="ép tổng độ dài ra (giây); dài hơn master thì giữ khung cuối, ngắn hơn thì cắt")
    ap.add_argument("--chuan", type=float, default=-16.0, help="độ lớn tổng đích, LUFS (mặc định -16); 0 = không chuẩn lại")
    ap.add_argument("--dinh", type=float, default=-1.5, help="đỉnh thật tối đa, dBTP (mặc định -1,5)")
    ap.add_argument("--fade-ra", type=float, default=0.8, help="mờ tiếng ở cuối, giây (mặc định 0,8; 0 = tắt)")
    ap.add_argument("--crf", type=int, default=15, help="chất lượng x264 (mặc định 15)")
    ap.add_argument("--preset", default="medium", help="preset x264 (mặc định medium)")
    ap.add_argument("--ban-nhe-720", action="store_true", help="xuất thêm bản nhẹ cạnh ngắn 720 px (để gửi duyệt)")
    ap.add_argument("--giu-tam", action="store_true", help="giữ thư mục tạm chứa mix.wav")
    a = ap.parse_args()

    C.can_ffmpeg()
    tm = C.thong_tin(a.master)
    v = tm["video"]
    if not v:
        C.loi("'%s' không có hình." % a.master)
    fps = v["fps"] or 24.0
    dai_v = tm["dai"]
    giu = max(0.0, a.giu_khung_cuoi)
    tong = a.tong_giay if a.tong_giay else dai_v + giu
    giu = max(0.0, tong - dai_v)
    C.in_("Master: %dx%d, %.2f fps, %.2f s; giữ khung cuối %.2f s; tổng %.2f s" % (v["w"], v["h"], fps, dai_v, giu, tong))

    tmpd = tempfile.mkdtemp(prefix="ghepcuoi_")
    try:
        master_dung = a.master
        if a.overlay:
            dong_nhat, to_hop = C.the_mau_dong_nhat(a.master)
            if not dong_nhat:
                C.canh_bao("Master có %d bộ thẻ màu khác nhau (các clip gốc gắn matrix/range khác nhau). Nếu để nguyên, lớp chữ sẽ BIẾN MẤT sau chỗ đổi thẻ. "
                           "Đang gắn lại thẻ BT.709 cho cả master (mã hóa lại 1 lần, crf 12; màu của clip gốc gắn thẻ khác có thể lệch nhẹ). "
                           "Lần sau dựng master bằng dung_clip.py (chuyển màu đúng và gắn thẻ thống nhất) để tránh bước này." % len(to_hop))
                master_dung = os.path.join(tmpd, "master-chuan.mp4")
                C.ffmpeg(["-i", a.master, "-map", "0:v:0", "-an", "-vf", "setparams=colorspace=bt709:color_primaries=bt709:color_trc=bt709:range=tv", "-c:v", "libx264",
                          "-crf", 12, "-preset", "fast", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv",
                          master_dung])
        # ---------- âm thanh ----------
        nguon_giong = a.giong or (a.master if tm["am"] else None)
        if a.giong:
            C.phai_co_tep(a.giong, "giọng")
        L_giong = None
        if nguon_giong:
            dg = C.do_do_lon(nguon_giong)
            L_giong = dg["i"] if dg and math.isfinite(dg["i"]) else None
            C.in_("Giọng: %s LUFS" % ("%.1f" % L_giong if L_giong is not None else "(im lặng)"))
        else:
            C.canh_bao("Không có giọng (master không có tiếng và không có --giong).")
        inputs, nhan_am, fc = [], [], []

        n_in = 0
        if nguon_giong:
            inputs += ["-i", str(nguon_giong)]
            fc.append("[%d:a]aformat=sample_rates=%d:channel_layouts=stereo,apad=whole_dur=%.3f,atrim=0:%.3f[vo0]" % (n_in, SR, tong, tong))
            n_in += 1
        if a.nhac:
            C.phai_co_tep(a.nhac, "nhạc")
            dm = C.do_do_lon(a.nhac)
            if not dm or not math.isfinite(dm["i"]):
                C.loi("Nhạc '%s' im lặng hoặc không đọc được." % a.nhac)
            ref = L_giong if L_giong is not None else -20.0 - a.nhac_db
            gain = (ref + a.nhac_db) - dm["i"]
            C.in_("Nhạc: %.1f LUFS -> %+.1f dB (đích %.1f LUFS = giọng %+.0f dB)" % (dm["i"], gain, ref + a.nhac_db, a.nhac_db))
            if a.lap_nhac:
                inputs += ["-stream_loop", "-1"]
            inputs += ["-i", str(a.nhac)]
            dai_nhac = C.thoi_luong(a.nhac)
            if not a.lap_nhac and dai_nhac < tong - 0.3:
                C.canh_bao("Nhạc (%.1f s) ngắn hơn bản cuối (%.1f s): phần cuối sẽ không có nhạc. Soạn nhạc dài hơn hoặc dùng --lap-nhac." % (dai_nhac, tong))
            mu = "[%d:a]aformat=sample_rates=%d:channel_layouts=stereo,volume=%.2fdB,apad=whole_dur=%.3f,atrim=0:%.3f[mu0]" % (n_in, SR, gain, tong, tong)
            fc.append(mu)
            if a.nhuong_giong and nguon_giong:
                fc.append("[vo0]asplit[vo][vosc]")
                fc.append("[mu0][vosc]sidechaincompress=threshold=0.05:ratio=2:attack=30:release=500:makeup=1[mu]")
            else:
                if nguon_giong:
                    fc.append("[vo0]anull[vo]")
                fc.append("[mu0]anull[mu]")
            nhan_am.append("mu")
            n_in += 1
        if nguon_giong and not a.nhac:
            fc.append("[vo0]anull[vo]")
        if nguon_giong:
            nhan_am.insert(0, "vo")
        if a.sfx:
            C.phai_co_tep(a.sfx, "SFX")
            inputs += ["-i", str(a.sfx)]
            fc.append("[%d:a]aformat=sample_rates=%d:channel_layouts=stereo,volume=%.2fdB,apad=whole_dur=%.3f,atrim=0:%.3f[fx]" % (n_in, SR, a.sfx_db, tong, tong))
            nhan_am.append("fx")
            n_in += 1
        mix_wav = os.path.join(tmpd, "mix.wav")
        if not nhan_am:
            C.canh_bao("Không có nguồn âm thanh nào: bản cuối sẽ không có tiếng.")
            co_am = False
        else:
            co_am = True
            if len(nhan_am) == 1:
                fc.append("[%s]anull[mix]" % nhan_am[0])
            else:
                fc.append("%samix=inputs=%d:normalize=0:duration=longest:dropout_transition=0[mix]" % ("".join("[%s]" % x for x in nhan_am), len(nhan_am)))
            C.ffmpeg(inputs + ["-filter_complex", ";".join(x for x in fc if x), "-map", "[mix]", "-t", "%.3f" % tong, "-ar", SR, "-ac", 2, "-c:a", "pcm_f32le", mix_wav])
            if a.chuan:
                d1 = C.do_do_lon(mix_wav, I=a.chuan, TP=a.dinh, LRA=9)
                loc = C.bo_loc_chuan_am(d1, a.chuan, a.dinh, 9)
                C.in_("Trộn: %.1f LUFS, đỉnh %.1f dBTP -> chuẩn %.0f LUFS" % (d1["i"], d1["tp"], a.chuan))
            else:
                loc = None
            cuoi = (loc + "," if loc else "") + "alimiter=limit=0.944"
            if a.fade_ra > 0:
                cuoi += ",afade=t=out:st=%.3f:d=%.3f" % (max(0.0, tong - a.fade_ra), a.fade_ra)
            mix2 = os.path.join(tmpd, "mix-chuan.wav")
            C.ffmpeg(["-i", mix_wav, "-af", cuoi, "-ar", SR, "-ac", 2, "-c:a", "pcm_s16le", mix2])
            mix_wav = mix2

        # ---------- hình ----------
        cmd = ["-i", master_dung]
        fv = []
        base = "[0:v]"
        if giu > 0.001:
            fv.append("%stpad=stop_mode=clone:stop_duration=%.3f[b]" % (base, giu))
            base = "[b]"
        ov_idx = 1
        if a.overlay:
            tham_so_ov, ow, oh, so_anh = nguon_overlay(a.overlay, a.fps_overlay or fps)
            if so_anh is not None:
                C.in_("Overlay: %d ảnh PNG, %dx%d" % (so_anh, ow, oh))
                if so_anh < int(dai_v * (a.fps_overlay or fps)) - 2:
                    C.canh_bao("Chuỗi PNG ngắn hơn master (%d ảnh < %d khung): khung cuối của lớp chữ sẽ được giữ." % (so_anh, int(dai_v * fps)))
            cmd += tham_so_ov
            nguon_ov = "[1:v]"
            if (ow, oh) != (v["w"], v["h"]):
                C.canh_bao("Overlay %dx%d khác master %dx%d: sẽ co/giãn cho vừa." % (ow, oh, v["w"], v["h"]))
                fv.append("[1:v]scale=%d:%d[ov]" % (v["w"], v["h"]))
                nguon_ov = "[ov]"
            fv.append("%s%soverlay=0:0:eof_action=repeat:format=auto,format=yuv420p[v]" % (base, nguon_ov))
            ov_idx = 2
        else:
            fv.append("%sformat=yuv420p[v]" % base)
        if co_am:
            cmd += ["-i", mix_wav]
        ra = Path(a.ra)
        ra.parent.mkdir(parents=True, exist_ok=True)
        tham_so = cmd + ["-filter_complex", ";".join(fv), "-map", "[v]"]
        if co_am:
            tham_so += ["-map", "%d:a" % ov_idx, "-c:a", "aac", "-b:a", "192k", "-ar", SR]
        tham_so += ["-c:v", "libx264", "-crf", a.crf, "-preset", a.preset, "-pix_fmt", "yuv420p", "-t", "%.3f" % tong, "-movflags", "+faststart", ra]
        C.ffmpeg(tham_so)
        tr = C.thong_tin(ra)
        d2 = C.do_do_lon(str(ra), I=a.chuan or -16, TP=a.dinh) if tr["am"] else None
        C.in_("XONG: %s  %dx%d  %.2f s  %.2f fps%s" % (ra, tr["video"]["w"], tr["video"]["h"], tr["dai"], tr["video"]["fps"],
                                                       ("  |  %.1f LUFS, đỉnh %.1f dBTP" % (d2["i"], d2["tp"])) if d2 else "  |  không tiếng"))
        if a.ban_nhe_720:
            nhe = ra.with_name(ra.stem + "-720p" + ra.suffix)
            vf = "scale=720:-2" if v["w"] <= v["h"] else "scale=-2:720"
            tso = ["-i", ra, "-vf", vf, "-c:v", "libx264", "-crf", 23, "-preset", "veryfast", "-pix_fmt", "yuv420p"]
            tso += ["-c:a", "aac", "-b:a", "128k"] if tr["am"] else ["-an"]
            C.ffmpeg(tso + ["-movflags", "+faststart", nhe])
            C.in_("Bản nhẹ: %s (%.1f MB)" % (nhe, nhe.stat().st_size / 1e6))
    finally:
        if not a.giu_tam:
            import shutil
            shutil.rmtree(tmpd, ignore_errors=True)
        else:
            C.in_("Giữ tệp tạm tại: " + tmpd)


if __name__ == "__main__":
    main()
