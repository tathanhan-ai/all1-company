# -*- coding: utf-8 -*-
"""Mốc thời gian TỪNG TỪ của lời nói trong video/âm thanh, bằng faster-whisper (chạy ngay trên máy, không gửi dữ liệu đi đâu).

Dùng để: đặt chữ nhấn/hiệu ứng âm đúng từ khóa, cắt clip theo lời (cat_shot.py --loi), quét tiếng lặp/vấp (kiem_tieng.py),
và KIỂM clip AI có nói đúng kịch bản không (căn lời kịch bản với kết quả nghe được: --loi-kich-ban).

Kết quả JSON: {"ngon_ngu", "do_dai", "van_ban", "cau": [{s,e,text}], "tu": [{w,s,e}], "can_loi": {...nếu có kịch bản}}.
Tiếng Việt: mỗi "từ" của whisper thường là một âm tiết, giống cách bạn tách chữ theo dấu cách.

Ví dụ:
    python moc_tu.py clip.mp4 -o clip-moc-tu.json
    python moc_tu.py giong.wav --ngon-ngu en --mo-hinh small -o giong.json
    python moc_tu.py clip.mp4 --loi-kich-ban kich-ban-clip.txt -o clip.json     # xem lời nói có đúng kịch bản không
    python moc_tu.py clip.mp4 --cham -o clip.json     # nghe ở nửa tốc độ: lộ từ lặp mà whisper hay gộp ("ngồi ngồi")

Mô hình: mặc định large-v3-turbo (chính xác nhất, ~1,6 GB, lần đầu tự tải, cần mạng). Máy yếu/cần nhanh: --mo-hinh small (~0,5 GB) hay base.
--goi-y "tên riêng, thuật ngữ" giúp whisper viết đúng từ lạ. Cần: ffmpeg + faster-whisper (pip install faster-whisper).
"""
from __future__ import annotations

import difflib
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402


def chuan_bi_am(media, thu_muc, cham=False):
    """Đổi media thành WAV 16 kHz mono (atempo=0.5 nếu cham). Trả đường dẫn WAV."""
    out = os.path.join(thu_muc, "am.wav")
    tham_so = ["-i", media, "-vn", "-ac", "1", "-ar", "16000"]
    if cham:
        tham_so += ["-af", "atempo=0.5"]
    C.ffmpeg(tham_so + [out])
    return out


def chep_tu(media, ngon_ngu="vi", mo_hinh="large-v3-turbo", thiet_bi="auto", vad=True, goi_y=None, cham=False, beam=5, im_lang=False):
    """Chép lời có mốc từng từ. Trả (danh_sach_tu, danh_sach_cau). Dùng được từ script khác: from moc_tu import chep_tu."""
    try:
        from faster_whisper import WhisperModel
    except Exception:
        C.yeu_cau("faster-whisper", None, "chép lời có mốc từ")
    chia = 2.0 if cham else 1.0
    ngon = None if ngon_ngu in ("auto", "", None) else ngon_ngu
    thu = []
    if thiet_bi == "auto":
        thu = [("cuda", "float16"), ("cpu", "int8")]
    elif thiet_bi == "cuda":
        thu = [("cuda", "float16")]
    else:
        thu = [("cpu", "int8")]
    with tempfile.TemporaryDirectory(prefix="autovideo_") as td:
        wav = chuan_bi_am(media, td, cham)
        loi_cuoi = None
        for dev, kieu in thu:
            try:
                if not im_lang:
                    C.in_("Đang nạp mô hình whisper '%s' (%s)... lần đầu có thể phải tải về." % (mo_hinh, dev))
                m = WhisperModel(mo_hinh, device=dev, compute_type=kieu)
                tham_so = dict(language=ngon, word_timestamps=True, beam_size=beam, vad_filter=(vad and not cham))
                if cham:
                    tham_so.update(condition_on_previous_text=False, temperature=0)
                if goi_y:
                    tham_so["initial_prompt"] = goi_y
                segs, info = m.transcribe(wav, **tham_so)
                tu, cau = [], []
                for s in segs:
                    cau.append({"s": round(s.start / chia, 3), "e": round(s.end / chia, 3), "text": s.text.strip()})
                    for w in (s.words or []):
                        chu = w.word.strip()
                        if chu:
                            tu.append({"w": chu, "s": round(w.start / chia, 3), "e": round(w.end / chia, 3)})
                return tu, cau, getattr(info, "language", ngon)
            except Exception as e:  # thiết bị cuda hay thiếu thư viện: lùi về CPU
                loi_cuoi = e
                if dev == "cuda" and thiet_bi == "auto":
                    C.canh_bao("Chạy GPU không được (%s), chuyển sang CPU." % str(e).splitlines()[0][:100])
                    continue
                break
        C.loi("Whisper gặp lỗi: %s" % loi_cuoi)


def tuong_dong(a, b):
    """Độ giống 0-1 giữa hai từ (so cả bản bỏ dấu)."""
    r1 = difflib.SequenceMatcher(None, a, b).ratio()
    r2 = difflib.SequenceMatcher(None, C.bo_dau(a), C.bo_dau(b)).ratio()
    return max(r1, 0.9 * r2)


def can_loi(kich_ban, tu_nghe, dai):
    """Căn từng từ của kịch bản với từ nghe được. Trả dict {ty_le_khop, tu: [{w,s,e,khop}], thieu, thua}."""
    kb = [t for t in kich_ban.split() if C.chuan_hoa_tu(t)]
    khoa_kb = [C.chuan_hoa_tu(t) for t in kb]
    nghe = [x for x in tu_nghe if C.chuan_hoa_tu(x["w"])]
    khoa_nghe = [C.chuan_hoa_tu(x["w"]) for x in nghe]
    ghep = {}   # chỉ số kịch bản -> (chỉ số nghe, loại)
    da_dung = set()
    sm = difflib.SequenceMatcher(None, khoa_kb, khoa_nghe, autojunk=False)
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == "equal":
            for k in range(i2 - i1):
                ghep[i1 + k] = (j1 + k, "dung")
                da_dung.add(j1 + k)
        elif tag == "replace":
            if (i2 - i1) == (j2 - j1):      # cùng số từ: coi là thay từ, ghép theo vị trí
                for k in range(i2 - i1):
                    r = tuong_dong(khoa_kb[i1 + k], khoa_nghe[j1 + k])
                    ghep[i1 + k] = (j1 + k, "gan-dung" if r >= 0.6 else "khac")
                    da_dung.add(j1 + k)
            else:
                j = j1
                for i in range(i1, i2):
                    tot, jt = 0.0, None
                    for jj in range(j, min(j2, j + 3)):
                        r = tuong_dong(khoa_kb[i], khoa_nghe[jj])
                        if r > tot:
                            tot, jt = r, jj
                    if jt is not None and tot >= 0.6:
                        ghep[i] = (jt, "gan-dung")
                        da_dung.add(jt)
                        j = jt + 1
    ds = []
    for i, t in enumerate(kb):
        if i in ghep:
            x = nghe[ghep[i][0]]
            ds.append({"w": t, "s": x["s"], "e": x["e"], "khop": ghep[i][1]})
        else:
            ds.append({"w": t, "s": None, "e": None, "khop": "noi-suy"})
    # nội suy các từ chưa khớp: chia đều khoảng trống giữa hai từ khớp kề nhau
    i = 0
    while i < len(ds):
        if ds[i]["s"] is None:
            j = i
            while j < len(ds) and ds[j]["s"] is None:
                j += 1
            t0 = ds[i - 1]["e"] if i > 0 else (nghe[0]["s"] if nghe else 0.0)
            t1 = ds[j]["s"] if j < len(ds) else (nghe[-1]["e"] if nghe else dai)
            if t1 < t0:
                t1 = t0
            n = j - i
            for k in range(n):
                ds[i + k]["s"] = round(t0 + (t1 - t0) * k / n, 3)
                ds[i + k]["e"] = round(t0 + (t1 - t0) * (k + 1) / n, 3)
            i = j
        else:
            i += 1
    thieu = [ds[i]["w"] for i in range(len(ds)) if ds[i]["khop"] in ("noi-suy", "khac")]
    thua = [nghe[j]["w"] for j in range(len(nghe)) if j not in da_dung] + [nghe[ghep[i][0]]["w"] for i in ghep if ghep[i][1] == "khac"]
    return {"so_tu_kich_ban": len(kb), "ty_le_khop": round((len(kb) - len(thieu)) / float(len(kb)), 3) if kb else 0.0,
            "tu": ds, "thieu": thieu, "thua": thua}


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("media", help="video hoặc âm thanh (mp4, mov, wav, mp3...)")
    ap.add_argument("-o", "--ra", metavar="TEP.json", help="ghi kết quả ra JSON (mặc định chỉ in ra màn hình)")
    ap.add_argument("--ngon-ngu", default="vi", help="mã ngôn ngữ: vi, en, ja... hoặc 'auto' để tự nhận (mặc định vi)")
    ap.add_argument("--mo-hinh", default="large-v3-turbo", help="tên mô hình whisper: tiny/base/small/medium/large-v3/large-v3-turbo (mặc định large-v3-turbo)")
    ap.add_argument("--thiet-bi", choices=["auto", "cpu", "cuda"], default="auto", help="auto = thử GPU rồi lùi về CPU")
    ap.add_argument("--khong-vad", action="store_true", help="tắt bộ lọc khoảng lặng (VAD)")
    ap.add_argument("--goi-y", help="văn bản gợi ý tên riêng/thuật ngữ cho whisper")
    ap.add_argument("--cham", action="store_true", help="nghe ở nửa tốc độ để lộ từ lặp/vấp (mốc vẫn quy về thời gian thật)")
    ap.add_argument("--loi-kich-ban", metavar="TEP.txt", help="tệp lời kịch bản của clip (văn bản thường) để căn với lời nghe được")
    ap.add_argument("--in-tu", action="store_true", help="in cả danh sách từ có giây (mặc định chỉ in từng câu)")
    a = ap.parse_args()

    C.can_ffmpeg()
    C.phai_co_tep(a.media, "media")
    tt = C.thong_tin(a.media)
    if tt["am"] is None:
        C.loi("'%s' không có tiếng." % a.media)
    tu, cau, ngon = chep_tu(a.media, a.ngon_ngu, a.mo_hinh, a.thiet_bi, not a.khong_vad, a.goi_y, a.cham)
    ket = {"tep": Path(a.media).name, "ngon_ngu": ngon, "mo_hinh": a.mo_hinh, "do_dai": round(tt["dai"], 3), "van_ban": " ".join(c["text"] for c in cau),
           "cau": cau, "tu": tu}
    C.in_("--- %d câu, %d từ (ngôn ngữ: %s) ---" % (len(cau), len(tu), ngon))
    for c in cau:
        C.in_("[%s - %s] %s" % (C.giay_ra_chuoi(c["s"]), C.giay_ra_chuoi(c["e"]), c["text"]))
    if a.in_tu:
        C.in_(" | ".join("%.2f %s" % (x["s"], x["w"]) for x in tu))
    if a.loi_kich_ban:
        C.phai_co_tep(a.loi_kich_ban, "tệp kịch bản")
        kb = Path(a.loi_kich_ban).read_text(encoding="utf-8")
        cl = can_loi(kb, tu, tt["dai"])
        ket["can_loi"] = cl
        C.in_("--- Căn với kịch bản: %d từ kịch bản, khớp %.0f%% ---" % (cl["so_tu_kich_ban"], 100 * cl["ty_le_khop"]))
        C.in_("Thiếu (kịch bản có, nghe không thấy): %s" % (" ".join(cl["thieu"]) or "không"))
        C.in_("Thừa (nghe thấy, kịch bản không có): %s" % (" ".join(cl["thua"]) or "không"))
        if cl["ty_le_khop"] < 0.85:
            C.in_("KẾT LUẬN: lời nói lệch kịch bản đáng kể: nên tạo lại clip hoặc sửa kịch bản theo lời nghe được.")
    if a.ra:
        C.ghi_json(a.ra, ket)
        C.in_("Đã ghi " + a.ra)


if __name__ == "__main__":
    main()
