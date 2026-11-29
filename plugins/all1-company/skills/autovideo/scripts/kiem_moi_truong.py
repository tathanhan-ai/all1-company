# -*- coding: utf-8 -*-
"""Kiểm tra máy đã đủ công cụ để chạy bộ script Autovideo chưa, và in cách cài phần còn thiếu.

Kiểm: Python, Node.js (chỉ cần khi dựng bằng Remotion), ffmpeg + ffprobe (kèm bộ mã hóa/bộ lọc
mà các script dùng), numpy, opencv-python-headless (dò mặt Haar), faster-whisper (mốc từng từ).
Nên chạy đầu tiên trên máy mới, hoặc khi script khác báo "thiếu thư viện".

Ví dụ:
    python kiem_moi_truong.py
    python kiem_moi_truong.py --json ket-qua.json
    python kiem_moi_truong.py --nghiem        # mã thoát 3 nếu còn thiếu thứ BẮT BUỘC

Mã thoát: 0 = chạy xong; 3 = (chỉ khi có --nghiem) còn thiếu thứ bắt buộc.
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import sys
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

LOC_CAN = ["loudnorm", "ebur128", "blackdetect", "freezedetect", "silencedetect", "sidechaincompress",
           "colorchannelmixer", "tpad", "overlay", "tile", "scale", "fps", "afade", "amix", "apad", "atempo", "aresample"]
MA_HOA_CAN = ["libx264", "aac"]
MA_HOA_TUY = ["libvpx-vp9"]


def phien_ban_dong(lenh):
    r = C.chay(lenh, kiem=False)
    if r.returncode != 0:
        return ""
    return (r.stdout or r.stderr).strip().splitlines()[0] if (r.stdout or r.stderr).strip() else ""


def kiem_python():
    v = sys.version_info
    ok = v >= (3, 8)
    ct = "Python %d.%d.%d (%s) tại %s" % (v[0], v[1], v[2], platform.system(), sys.executable)
    return {"ten": "Python >= 3.8", "can_cho": "tất cả script", "bat_buoc": True, "ok": ok, "chi_tiet": ct,
            "cach_cai": "Cài Python 3.10+ từ python.org (Windows: tick 'Add to PATH')"}


def kiem_node():
    exe = shutil.which("node")
    he = platform.system()
    goi_y = {"Windows": "winget install OpenJS.NodeJS.LTS", "Darwin": "brew install node"}.get(he, "cài Node LTS bằng nvm hoặc 'sudo apt install nodejs npm'")
    if not exe:
        return {"ten": "Node.js >= 18", "can_cho": "dựng bằng Remotion (remotion-kit/)", "bat_buoc": False, "ok": False,
                "chi_tiet": "không thấy 'node' trong PATH", "cach_cai": goi_y}
    ver = phien_ban_dong(["node", "--version"])
    m = re.match(r"v?(\d+)", ver)
    major = int(m.group(1)) if m else 0
    npx = "có npx" if shutil.which("npx") else "THIẾU npx (cài lại Node kèm npm)"
    return {"ten": "Node.js >= 18", "can_cho": "dựng bằng Remotion (remotion-kit/)", "bat_buoc": False, "ok": major >= 18 and bool(shutil.which("npx")),
            "chi_tiet": "node %s, %s" % (ver, npx), "cach_cai": goi_y + "  (cần bản 18 trở lên; tra lại yêu cầu của Remotion trước khi cài)"}


def kiem_ffmpeg():
    kq = []
    cai = C.goi_y_cai_ffmpeg()
    for ten in ("ffmpeg", "ffprobe"):
        exe = shutil.which(ten)
        if not exe:
            kq.append({"ten": ten, "can_cho": "gần như mọi script", "bat_buoc": True, "ok": False, "chi_tiet": "không thấy trong PATH", "cach_cai": cai})
            continue
        r = C.chay([ten, "-version"], kiem=False)
        dong = r.stdout.splitlines()[0] if r.stdout else "?"
        kq.append({"ten": ten, "can_cho": "gần như mọi script", "bat_buoc": True, "ok": True, "chi_tiet": dong[:70], "cach_cai": ""})
    if shutil.which("ffmpeg"):
        bo_loc = C.chay(["ffmpeg", "-hide_banner", "-filters"], kiem=False).stdout
        ma_hoa = C.chay(["ffmpeg", "-hide_banner", "-encoders"], kiem=False).stdout

        def co(ds, ten):
            return re.search(r"\s%s\s" % re.escape(ten), ds) is not None
        thieu_loc = [t for t in LOC_CAN if not co(bo_loc, t)]
        thieu_mh = [t for t in MA_HOA_CAN if not co(ma_hoa, t)]
        ok = not thieu_loc and not thieu_mh
        ct = "đủ bộ lọc/bộ mã hóa cần dùng" if ok else "THIẾU: " + ", ".join(thieu_loc + thieu_mh)
        kq.append({"ten": "ffmpeg: bộ lọc + libx264/aac", "can_cho": "dựng, chuẩn âm, kiểm bản giao", "bat_buoc": True, "ok": ok, "chi_tiet": ct,
                   "cach_cai": "cài bản ffmpeg 'full' (Windows: winget install Gyan.FFmpeg; Mac: brew install ffmpeg)"})
        thieu_tuy = [t for t in MA_HOA_TUY if not co(ma_hoa, t)]
        kq.append({"ten": "ffmpeg: libvpx-vp9 (đọc webm có alpha)", "can_cho": "kiem_chu_mat.py / ghep_cuoi.py khi lớp chữ là .webm", "bat_buoc": False,
                   "ok": not thieu_tuy, "chi_tiet": "có" if not thieu_tuy else "không có (vẫn dùng được chuỗi PNG hoặc .mov ProRes 4444)", "cach_cai": "bản ffmpeg 'full'"})
    return kq


def kiem_numpy():
    try:
        import numpy
        return {"ten": "numpy", "can_cho": "hầu hết script (đo, tổng hợp âm, ảnh)", "bat_buoc": True, "ok": True, "chi_tiet": "numpy " + numpy.__version__, "cach_cai": ""}
    except Exception as e:
        return {"ten": "numpy", "can_cho": "hầu hết script (đo, tổng hợp âm, ảnh)", "bat_buoc": True, "ok": False, "chi_tiet": "không nhập được (%s)" % str(e)[:60],
                "cach_cai": "pip install numpy"}


def kiem_opencv():
    ten = "opencv-python-headless"
    can = "to_khung, do_mau, kiem_chu_mat, kiem_nhan_dang, che_goc_logo (xem trước)"
    try:
        import cv2
    except Exception as e:
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": "không nhập được (%s)" % str(e)[:70],
                "cach_cai": "pip install opencv-python-headless==4.10.0.84   (nếu báo lỗi numpy: pip install \"numpy<2.3\")"}
    ct = "cv2 " + cv2.__version__
    thu_muc = getattr(getattr(cv2, "data", None), "haarcascades", None)
    if not thu_muc or not (Path(thu_muc) / "haarcascade_frontalface_default.xml").is_file():
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": ct + " nhưng KHÔNG kèm mô hình dò mặt Haar",
                "cach_cai": "pip install opencv-python-headless==4.10.0.84   (bản 5.x không kèm Haar)"}
    try:
        C.tai_haar()
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": True, "chi_tiet": ct + ", nạp được mô hình dò mặt Haar", "cach_cai": ""}
    except SystemExit:
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": ct + ", nhưng nạp mô hình Haar lỗi", "cach_cai": "pip install --force-reinstall opencv-python-headless==4.10.0.84"}


def thu_muc_cache_hf():
    goc = os.environ.get("HF_HOME") or os.path.join(os.path.expanduser("~"), ".cache", "huggingface")
    return Path(os.environ.get("HF_HUB_CACHE") or os.path.join(goc, "hub"))


def kiem_whisper():
    ten = "faster-whisper"
    can = "moc_tu.py, kiem_tieng.py --chep"
    try:
        import faster_whisper
    except Exception as e:
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": "không nhập được (%s)" % str(e)[:70], "cach_cai": "pip install faster-whisper"}
    ver = getattr(faster_whisper, "__version__", "?")
    cache = thu_muc_cache_hf()
    mo_hinh = sorted(p.name.replace("models--", "").replace("--", "/") for p in cache.glob("models--*faster-whisper*")) if cache.is_dir() else []
    gpu = ""
    try:
        import ctranslate2
        gpu = ", GPU CUDA: %s" % ("có" if ctranslate2.get_cuda_device_count() > 0 else "không (chạy CPU được, chậm hơn)")
    except Exception:
        pass
    ct = "faster-whisper %s%s; mô hình đã tải: %s" % (ver, gpu, ", ".join(mo_hinh) if mo_hinh else "chưa có (lần chạy đầu sẽ tự tải, cần mạng: small ~0,5 GB, large-v3-turbo ~1,6 GB)")
    return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": True, "chi_tiet": ct, "cach_cai": ""}


def kiem_edge_tts():
    ten = "edge-tts (giọng đọc miễn phí)"
    can = "tao_giong.py, remotion-kit/kit/scripts/gen_voice.py (clip câm + lồng tiếng, video giải thích)"
    try:
        import importlib.metadata as md
        ver = md.version("edge-tts")
    except Exception:
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": "chưa cài", "cach_cai": "pip install -U edge-tts"}
    return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": True,
            "chi_tiet": "edge-tts %s (cần mạng khi dùng; nếu gặp lỗi 403 thì nâng cấp: pip install -U edge-tts)" % ver, "cach_cai": ""}


def kiem_gemini():
    ten = "Gemini API key (biến môi trường GEMINI_API_KEY)"
    can = "xem_video_gemini.py (cho Gemini xem video mẫu, hiểu cả hình và tiếng)"
    if os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY"):
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": True, "chi_tiet": "đã đặt (không in khóa ra)", "cach_cai": ""}
    return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": "chưa đặt (nếu agent tự xem được video thì không cần)",
            "cach_cai": "lấy khóa miễn phí ở Google AI Studio rồi đặt biến môi trường GEMINI_API_KEY (xem CAI-DAT.md mục 4)"}


def _co_goi(module):
    import importlib.util
    try:
        return importlib.util.find_spec(module) is not None
    except Exception:
        return False


def kiem_tuy_chon():
    """Các thứ chỉ cần trong một số việc: không có cũng không sao."""
    kq = []
    mau = [
        ("Pillow", "PIL", "pip install pillow", "vẽ sticker/chữ bằng ảnh, tờ khung hình (không bắt buộc)"),
        ("Playwright (python)", "playwright", "pip install playwright", "agent điều khiển trình duyệt khi nó không có công cụ trình duyệt sẵn (dùng Chrome/Edge đã cài, không cần tải thêm trình duyệt)"),
        ("rembg", "rembg", "pip install rembg", "tách người khỏi nền (dạng thẻ xoay, người đứng trên đồ họa); tải mô hình ở lần chạy đầu"),
        ("yt-dlp", "yt_dlp", "pip install yt-dlp", "tải video mẫu từ đường dẫn, CHỈ khi bạn có quyền dùng video đó"),
        ("resemblyzer (+torch)", "resemblyzer", "/all1-company:cai-dat mức 3 (cài tay: pip install webrtcvad-wheels librosa torch, rồi pip install --no-deps resemblyzer)", "so giọng giữa các clip (nặng, thường không cần)"),
    ]
    for ten, mod, lenh, can in mau:
        ok = _co_goi(mod)
        kq.append({"ten": ten, "can_cho": can, "bat_buoc": False, "ok": ok, "chi_tiet": "có" if ok else "chưa cài", "cach_cai": lenh})
    if shutil.which("ffmpeg"):
        bo_loc = C.chay(["ffmpeg", "-hide_banner", "-filters"], kiem=False).stdout
        ok = re.search(r"\srubberband\s", bo_loc) is not None
        kq.append({"ten": "ffmpeg: bộ lọc rubberband", "can_cho": "đổi cao độ giữ nguyên độ dài (chỉnh giọng lồng); bản ffmpeg 'full' có sẵn",
                   "bat_buoc": False, "ok": ok, "chi_tiet": "có" if ok else "không có trong bản ffmpeg này", "cach_cai": C.goi_y_cai_ffmpeg()})
    return kq


def kiem_dia():
    try:
        trong = shutil.disk_usage(os.getcwd()).free / 1e9
    except Exception:
        return None
    return {"ten": "Ổ đĩa tại thư mục hiện tại", "can_cho": "tệp trung gian khi dựng", "bat_buoc": False, "ok": trong >= 5, "chi_tiet": "còn trống %.1f GB (nên >= 5 GB)" % trong,
            "cach_cai": "dọn bớt ổ đĩa hoặc chạy ở ổ khác"}


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("--json", metavar="TEP.json", help="ghi thêm kết quả ra tệp JSON")
    ap.add_argument("--nghiem", action="store_true", help="mã thoát 3 nếu còn thiếu thứ bắt buộc (dùng trong script tự động)")
    a = ap.parse_args()

    ds = [kiem_python(), kiem_node()] + kiem_ffmpeg() + [kiem_numpy(), kiem_opencv(), kiem_whisper(), kiem_edge_tts(), kiem_gemini()] + kiem_tuy_chon()
    d = kiem_dia()
    if d:
        ds.append(d)

    C.in_("=" * 74)
    C.in_("KIỂM TRA MÔI TRƯỜNG AUTOVIDEO  (%s, Python %s)" % (platform.platform(), platform.python_version()))
    C.in_("=" * 74)
    for x in ds:
        nhan = "[ OK ]" if x["ok"] else ("[THIẾU]" if x["bat_buoc"] else "[chưa có]")
        C.in_("%-9s %s" % (nhan, x["ten"]))
        C.in_("          %s" % x["chi_tiet"])
        if not x["ok"]:
            C.in_("          cần cho: %s" % x["can_cho"])
            C.in_("          cách cài: %s" % x["cach_cai"])
    thieu_bb = [x for x in ds if x["bat_buoc"] and not x["ok"]]
    thieu_tc = [x for x in ds if not x["bat_buoc"] and not x["ok"]]
    C.in_("-" * 74)
    if not thieu_bb and not thieu_tc:
        C.in_("KẾT LUẬN: máy đủ đồ nghề cho toàn bộ script.")
    else:
        if thieu_bb:
            C.in_("KẾT LUẬN: còn THIẾU thứ bắt buộc: " + ", ".join(x["ten"] for x in thieu_bb))
        if thieu_tc:
            C.in_("Chưa có (tùy chọn, chỉ cần khi dùng script liên quan): " + ", ".join(x["ten"] for x in thieu_tc))
        pip = []
        for x in thieu_bb + thieu_tc:
            if x["cach_cai"].startswith("pip install"):
                pip.append(x["cach_cai"].split("   (")[0].replace("pip install ", ""))
        if pip:
            C.in_("Cài một lượt các gói Python thiếu:  python -m pip install " + " ".join(pip))
    if a.json:
        C.ghi_json(a.json, {"may": platform.platform(), "python": platform.python_version(), "muc": ds, "thieu_bat_buoc": [x["ten"] for x in thieu_bb]})
        C.in_("Đã ghi " + a.json)
    C.thoat_theo(not thieu_bb, a.nghiem)


if __name__ == "__main__":
    main()
