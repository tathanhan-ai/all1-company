# -*- coding: utf-8 -*-
"""Kiểm tra máy đã đủ công cụ để chạy bộ script Autovideo chưa, và in cách cài phần còn thiếu.

Kiểm: Python, Node.js (chỉ cần khi dựng bằng Remotion), ffmpeg + ffprobe (kèm bộ mã hóa/bộ lọc
mà các script dùng), numpy, opencv-python-headless (dò mặt Haar), faster-whisper (mốc từng từ).
Nên chạy đầu tiên trên máy mới, hoặc khi script khác báo "thiếu thư viện".

Mức kiểm (--muc):
    day-du     (mặc định) toàn bộ script Autovideo.
    khung-doc  chỉ đường dựng video khung dọc của vai Sản xuất video (docs/26): ffmpeg + ffprobe có libass,
               zoompan, xfade, loudnorm; edge-tts; phông đóng kèm. Thêm --thu để dựng thử 3 giây và đọc thử một câu.
    flow       đường tạo video bằng Google Flow trong ứng dụng ALL1 WorkFlow (TTA VideoFlow) qua MCP tta-videoflow:
               có ứng dụng, có máy chủ MCP, MCP đã đăng ký với Claude chưa; skill autovideo, tta-flow, humanizer ở
               mức máy (~/.claude/skills) có đè bản của công ty không. Chỉ kiểm tệp có hay không và đọc tệp cấu hình
               Claude; không đọc tệp kết nối của ứng dụng, không chạy máy chủ MCP. Chủ tự cài các gói của TTA.
               Khi import được ai_office (chạy trong venv VanPhongAI) thêm bốn dòng đọc trạng thái thật: ứng dụng đang
               phục vụ, Google Flow đã đăng nhập, thư mục làm việc có du-an/nen.
Trong VanPhongAI, cách cài phần thiếu luôn là bộ cài chính thức (phần video-co-ban, giong-doc, python...), không
winget hay pip lẻ; JSON có "phan_thieu" là tên phần của bộ cài.

Ví dụ:
    python kiem_moi_truong.py
    python kiem_moi_truong.py --json ket-qua.json
    python kiem_moi_truong.py --nghiem        # mã thoát 3 nếu còn thiếu thứ BẮT BUỘC
    python kiem_moi_truong.py --muc khung-doc --thu --nghiem

Mã thoát: 0 = chạy xong; 3 = (chỉ khi có --nghiem) còn thiếu thứ bắt buộc.
"""
from __future__ import annotations

import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

LOC_CAN = ["loudnorm", "ebur128", "blackdetect", "freezedetect", "silencedetect", "sidechaincompress",
           "colorchannelmixer", "tpad", "overlay", "tile", "scale", "fps", "afade", "amix", "apad", "atempo", "aresample"]
MA_HOA_CAN = ["libx264", "aac"]
MA_HOA_TUY = ["libvpx-vp9"]
LOC_KHUNG_DOC = ["ass", "subtitles", "zoompan", "xfade", "loudnorm", "overlay", "scale", "crop", "fade", "eq", "apad", "aresample", "amix"]
THU_MUC_PHONG = Path(__file__).resolve().parent.parent / "phong-chu"

# Tên mục kiểm -> phần của bộ cài VanPhongAI (cai-dat.ps1 -Phan ...).
PHAN_BO_CAI = {
    "Python >= 3.8": "vanphong-core",
    "Node.js >= 18": "node",
    "ffmpeg": "video-co-ban",
    "ffprobe": "video-co-ban",
    "ffmpeg: bộ lọc + libx264/aac": "video-co-ban",
    "ffmpeg: bộ lọc dựng khung dọc": "video-co-ban",
    "ffmpeg: libvpx-vp9 (đọc webm có alpha)": "video-co-ban",
    "ffmpeg: bộ lọc rubberband": "video-co-ban",
    "edge-tts (giọng đọc miễn phí)": "giong-doc",
    "numpy": "python",
    "opencv-python-headless": "python",
    "faster-whisper": "python",
    "Pillow": "python-day-du",
    "Playwright (python)": "python-day-du",
    "rembg": "python-day-du",
    "yt-dlp": "python-day-du",
    "resemblyzer (+torch)": "python-day-du",
    "MCP tta-videoflow": "videoflow",
    "MCP tta-videoflow đã đăng ký với Claude": "videoflow",
}

TEN_MCP_FLOW = "tta-videoflow"
# Chủ tự cài từ gói của TTA; bộ cài VanPhongAI chỉ kiểm (cai-dat.ps1 -Phan videoflow).
CACH_CAI_FLOW = ("chủ tự cài: ứng dụng TTA VideoFlow (TTA-VideoFlow-Setup.exe), rồi gói TTA-VideoFlow-MCP (bấm CAI-DAT.cmd, "
                 "thoát hẳn Claude trước). Bộ cài VanPhongAI không cài hộ. Nhân sự AI: đặt phiếu KẸT THIEU_CONG_CU: videoflow")
SKILL_TTA_MUC_MAY = ("autovideo", "tta-flow", "humanizer")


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


def kiem_ffmpeg(muc="day-du"):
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
        loc_can = LOC_KHUNG_DOC if muc == "khung-doc" else LOC_CAN
        thieu_loc = [t for t in loc_can if not co(bo_loc, t)]
        thieu_mh = [t for t in MA_HOA_CAN if not co(ma_hoa, t)]
        ok = not thieu_loc and not thieu_mh
        ct = "đủ bộ lọc/bộ mã hóa cần dùng" if ok else "THIẾU: " + ", ".join(thieu_loc + thieu_mh)
        ten_loc = "ffmpeg: bộ lọc dựng khung dọc" if muc == "khung-doc" else "ffmpeg: bộ lọc + libx264/aac"
        kq.append({"ten": ten_loc, "can_cho": "dựng, chuẩn âm, kiểm bản giao", "bat_buoc": True, "ok": ok, "chi_tiet": ct,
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


def kiem_phong():
    tep = sorted(x.name for x in THU_MUC_PHONG.glob("*.ttf")) if THU_MUC_PHONG.is_dir() else []
    ok = any(n.startswith("BeVietnamPro") for n in tep)
    return {"ten": "Phông đóng kèm đủ dấu tiếng Việt", "can_cho": "dung_khung_doc.py (chữ, phụ đề trên video)", "bat_buoc": True, "ok": ok,
            "chi_tiet": ", ".join(tep) if tep else "không thấy thư mục %s" % THU_MUC_PHONG,
            "cach_cai": "thư mục phong-chu/ đi kèm skill autovideo: cập nhật bản mới hoặc chép lại skill"}


def kiem_edge_tts():
    ten = "edge-tts (giọng đọc miễn phí)"
    can = "tao_giong.py, remotion-kit/kit/scripts/gen_voice.py (clip câm + lồng tiếng, video giải thích)"
    try:
        import importlib.metadata as md
        ver = md.version("edge-tts")
    except Exception:
        return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": False, "chi_tiet": "chưa cài", "cach_cai": "pip install -U edge-tts"}
    nang = "cài lại phần giong-doc của bộ cài VanPhongAI" if C.trong_van_phong_ai() else "pip install -U edge-tts"
    return {"ten": ten, "can_cho": can, "bat_buoc": False, "ok": True,
            "chi_tiet": "edge-tts %s (cần mạng khi dùng; lỗi 403: kiểm giờ máy, thử lại, rồi %s)" % (ver, nang), "cach_cai": ""}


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
        ("resemblyzer (+torch)", "resemblyzer", "deploy/windows-vps/cai-dat.ps1 -Muc 3 (cài tay: pip install webrtcvad-wheels librosa torch, rồi pip install --no-deps resemblyzer)", "so giọng giữa các clip (nặng, thường không cần)"),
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


def _chay_script(ten, tham_so, thoi_gian=300):
    lenh = [sys.executable, "-B", str(Path(__file__).with_name(ten))] + [str(x) for x in tham_so]
    try:
        r = subprocess.run(lenh, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=thoi_gian)
    except subprocess.TimeoutExpired:
        return 124, "quá %d giây" % thoi_gian
    dong = [x for x in ((r.stdout or "") + "\n" + (r.stderr or "")).splitlines() if x.strip()]
    return r.returncode, (dong[-1] if dong else "")


def kiem_thu():
    """Dựng thử 3 giây có chữ tiếng Việt và đọc thử một câu (cần mạng). Ghi tệp vào thư mục tạm của hệ thống."""
    tam = Path(tempfile.mkdtemp(prefix="vanphongai-kiem-dung-"))
    kq = []
    ma, dong = _chay_script("dung_khung_doc.py", ["--tu-kiem", tam / "dung"])
    khung = tam / "dung" / "khung" / "khung-01.png"
    kq.append({"ten": "Dựng thử 3 giây 1080 × 1920", "can_cho": "dung_khung_doc.py", "bat_buoc": True, "ok": ma == 0,
               "chi_tiet": (dong[:160] + ("; xem dấu tiếng Việt ở %s" % khung if khung.is_file() else "")),
               "cach_cai": "đọc dòng lỗi; thiếu ffmpeg hoặc phông thì xem các dòng trên"})
    if C.nhap_tuy_chon("edge_tts") is None:
        return kq
    ma, dong = _chay_script("tao_giong.py", ["-o", tam / "giong", "--text", "Xin chào, đây là giọng đọc thử."], thoi_gian=120)
    kq.append({"ten": "Đọc thử giọng edge-tts", "can_cho": "tao_giong.py (cần mạng)", "bat_buoc": True, "ok": ma == 0, "chi_tiet": dong[:160],
               "cach_cai": "lỗi 403: kiểm giờ máy rồi thử lại; vẫn lỗi thì cài lại phần giong-doc (bản mới)"})
    return kq


def _ho_so():
    raw = os.environ.get("USERPROFILE", "").strip()
    return Path(raw) if raw else Path.home()


def tim_mcp_videoflow():
    """Máy chủ MCP tta-videoflow: biến TTA_VIDEOFLOW_MCP, chỗ gói của TTA chép vào, hoặc chỗ của bộ all1."""
    duoi = ".exe" if os.name == "nt" else ""
    ung_vien = [os.environ.get("TTA_VIDEOFLOW_MCP", "").strip()]
    ung_vien += [str(_ho_so() / "TTA-VideoFlow-MCP" / ("tta-videoflow-mcp" + duoi)),
                 str(_ho_so() / ".all1" / "tools" / "videoflow-mcp" / ("tta-videoflow-mcp" + duoi))]
    for x in ung_vien:
        if x and Path(x).is_file():
            return Path(x)
    return None


def tim_ung_dung_videoflow():
    """Ứng dụng TTA VideoFlow ở chỗ cài thường gặp. Chỉ xem thư mục có hay không, không mở bên trong."""
    ung_vien = []
    if os.name == "nt":
        for bien in ("LOCALAPPDATA", "ProgramFiles", "ProgramFiles(x86)"):
            goc = os.environ.get(bien, "").strip()
            if goc:
                ung_vien.append(Path(goc) / ("Programs" if bien == "LOCALAPPDATA" else "") / "TTA VideoFlow")
    elif sys.platform == "darwin":
        ung_vien += [Path("/Applications/TTA VideoFlow.app"), _ho_so() / "Applications" / "TTA VideoFlow.app"]
    for x in ung_vien:
        if x.is_dir():
            return x
    return None


def _co_mcp_trong(tep, ten=TEN_MCP_FLOW):
    try:
        import json
        d = json.loads(Path(tep).read_text(encoding="utf-8-sig"))
    except (OSError, ValueError):
        return False
    return isinstance(d, dict) and isinstance(d.get("mcpServers"), dict) and ten in d["mcpServers"]


def noi_dang_ky_mcp_flow():
    """Những nơi MCP tta-videoflow đã đăng ký: Claude Code mức người dùng (~/.claude.json), Claude Desktop
    (bản thường và bản Store trong Packages). Chỉ đọc khoá mcpServers."""
    noi = []
    if _co_mcp_trong(_ho_so() / ".claude.json"):
        noi.append("Claude Code (~/.claude.json)")
    cfg = []
    appdata = os.environ.get("APPDATA", "").strip()
    if appdata:
        cfg.append(Path(appdata) / "Claude" / "claude_desktop_config.json")
    local = os.environ.get("LOCALAPPDATA", "").strip()
    if local:
        cfg += sorted((Path(local) / "Packages").glob("Claude_*/LocalCache/Roaming/Claude/claude_desktop_config.json"))
    for f in cfg:
        if f.is_file() and _co_mcp_trong(f):
            noi.append("Claude Desktop (%s)" % f)
    return noi


def skill_muc_may_de_cong_ty(goc_cong_ty=None):
    """Skill trùng tên ở ~/.claude/skills thắng skill của công ty (.claude/skills) trong mọi phiên của công ty."""
    may = _ho_so() / ".claude" / "skills"
    cong_ty = Path(goc_cong_ty or os.environ.get("AI_OFFICE_ROOT", "") or os.getcwd()) / ".claude" / "skills"
    ra = []
    for ten in SKILL_TTA_MUC_MAY:
        if (may / ten / "SKILL.md").is_file():
            ra.append({"ten": ten, "muc_may": str(may / ten), "cong_ty_co": (cong_ty / ten / "SKILL.md").is_file()})
    return ra


def kiem_flow():
    """Đường ALL1 WorkFlow (docs/26). Tự động hóa đã bật chưa chỉ biết khi vai gọi videoflow_version."""
    ds = []
    app = tim_ung_dung_videoflow()
    ds.append({"ten": "Ứng dụng ALL1 WorkFlow (TTA VideoFlow)", "can_cho": "tạo video bằng Google Flow", "bat_buoc": False,
               "ok": app is not None, "chi_tiet": str(app) if app else "không thấy ở chỗ cài thường gặp (cài chỗ khác thì bỏ qua dòng này)",
               "cach_cai": CACH_CAI_FLOW, "chu_tu_cai": True})
    mcp = tim_mcp_videoflow()
    ds.append({"ten": "MCP tta-videoflow", "can_cho": "vai Sản xuất video điều khiển ứng dụng", "bat_buoc": True,
               "ok": mcp is not None, "chi_tiet": str(mcp) if mcp else "chưa có tta-videoflow-mcp ở %s" % (_ho_so() / "TTA-VideoFlow-MCP"),
               "cach_cai": CACH_CAI_FLOW, "chu_tu_cai": True})
    noi = noi_dang_ky_mcp_flow()
    ds.append({"ten": "MCP tta-videoflow đã đăng ký với Claude", "can_cho": "đoạn chat thấy công cụ mcp__tta-videoflow__*",
               "bat_buoc": True, "ok": bool(noi), "chi_tiet": "; ".join(noi) if noi else "chưa đăng ký ở Claude Code hay Claude Desktop",
               "cach_cai": CACH_CAI_FLOW, "chu_tu_cai": True})
    for sk in skill_muc_may_de_cong_ty():
        de = sk["ten"] == "autovideo" and sk["cong_ty_co"]
        ds.append({"ten": "Skill %s mức máy" % sk["ten"], "can_cho": "giữ đúng skill của VanPhongAI trong mọi công ty",
                   "bat_buoc": False, "ok": False,
                   "chi_tiet": ("%s đè bản autovideo của công ty (skill mức máy thắng skill cùng tên của dự án)" % sk["muc_may"]) if de
                   else "%s (gói TTA-Flow-Skills chép vào); mọi đoạn chat đều thấy" % sk["muc_may"],
                   "cach_cai": "chạy cai-dat.ps1 -Phan videoflow (dời sang lưu trữ), máy của chủ dự án thêm -GiuSkillTta. Nhân sự AI không tự gỡ",
                   "chu_tu_cai": True, "luu_y": True})
    ds.extend(kiem_trang_thai_flow())
    return ds


def kiem_trang_thai_flow():
    """Bốn dòng đọc trạng thái thật của ứng dụng (chỉ khi import được ai_office; không thì bỏ qua, không lỗi)."""
    try:
        import ai_office.all1_workflow as W
        from pathlib import Path as _P
        try:
            from ai_office.desktop_watchdog import active_workspace
        except Exception:
            active_workspace = None
        tt = W.trang_thai()
        if not isinstance(tt, dict):
            return []
        trang = tt.get("trang_thai")
        ds = [{"ten": "ALL1 WorkFlow đang phục vụ", "can_cho": "vai Sản xuất video điều khiển ứng dụng", "bat_buoc": True,
               "ok": trang in ("phuc_vu", "can_dang_nhap"), "chi_tiet": str(tt.get("chi_tiet") or trang),
               "cach_cai": "mở ứng dụng ALL1 WorkFlow, mở dự án nen, bật Cài đặt > Tự động hóa > Script và ứng dụng", "chu_tu_cai": True},
              {"ten": "Google Flow đã đăng nhập", "can_cho": "tạo video bằng Google Flow", "bat_buoc": True,
               "ok": tt.get("logged_in") is True,
               "chi_tiet": "đã đăng nhập" if tt.get("logged_in") is True else "chưa đăng nhập hoặc chưa đọc được trạng thái",
               "cach_cai": "chủ shop tự đăng nhập Google Flow trong ứng dụng (người cài không gõ mật khẩu hộ)", "chu_tu_cai": True}]
        thu_muc, ok = "", False
        try:
            root = active_workspace() if active_workspace else None
            cfg = W.cau_hinh_cong_ty(root) if root else None
            thu_muc = str((cfg or {}).get("thu_muc") or "")
            ok = bool(thu_muc) and (_P(thu_muc) / "du-an" / "nen").is_dir()
        except Exception:
            pass
        ds.append({"ten": "Thư mục làm việc ALL1 WorkFlow", "can_cho": "dự án nền để ứng dụng mở lại sau khi khởi động",
                   "bat_buoc": False, "ok": ok,
                   "chi_tiet": thu_muc if ok else ("%s thiếu du-an/nen" % thu_muc if thu_muc else "công ty chưa khai video_flow.thu_muc"),
                   "cach_cai": "tạo dự án nen trong %USERPROFILE%/VanPhongAI-Flow/<mã công ty>/du-an", "chu_tu_cai": True})
        app_ok, app_ct = False, "chưa có đường dẫn ứng dụng"
        try:
            app = str(W.doc_cau_hinh_may().get("app") or "")
            app_ok = bool(app) and _P(app).is_file()
            if app:
                app_ct = app if app_ok else "%s không còn" % app
        except Exception:
            pass
        ds.append({"ten": "Đường dẫn ứng dụng cho watchdog", "can_cho": "watchdog biết mở ứng dụng nào khi ứng dụng tắt",
                   "bat_buoc": False, "ok": app_ok, "chi_tiet": app_ct,
                   "cach_cai": "chạy cai-dat.ps1 -Phan videoflow (ghi đường dẫn ứng dụng vào cấu hình máy)", "chu_tu_cai": True})
        return ds
    except Exception:
        return []


def ap_cach_cai_van_phong(ds):
    """Trong VanPhongAI: mọi cách cài trỏ về phần của bộ cài chính thức. Trả danh sách phần còn thiếu."""
    phan_thieu = []
    for x in ds:
        phan = PHAN_BO_CAI.get(x["ten"])
        if not phan:
            continue
        if not x["ok"]:
            if not x.get("chu_tu_cai"):
                x["cach_cai"] = C.cach_cai_van_phong(phan)
            if x["bat_buoc"] and phan not in phan_thieu:
                phan_thieu.append(phan)
    return phan_thieu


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
    ap.add_argument("--muc", choices=["day-du", "khung-doc", "flow"], default="day-du", help="phạm vi kiểm (mặc định day-du)")
    ap.add_argument("--thu", action="store_true", help="dựng thử 3 giây và đọc thử một câu (cần mạng)")
    a = ap.parse_args()

    if a.muc == "flow":
        ds = [kiem_python()] + kiem_ffmpeg("khung-doc") + kiem_flow()
    elif a.muc == "khung-doc":
        tts = kiem_edge_tts()
        tts["bat_buoc"] = True
        ds = [kiem_python()] + kiem_ffmpeg("khung-doc") + [kiem_numpy(), tts, kiem_phong()]
    else:
        ds = [kiem_python(), kiem_node()] + kiem_ffmpeg() + [kiem_numpy(), kiem_opencv(), kiem_whisper(), kiem_edge_tts(), kiem_gemini()] + kiem_tuy_chon()
    if a.thu and a.muc != "flow" and not [x for x in ds if x["bat_buoc"] and not x["ok"]]:
        ds += kiem_thu()
    d = kiem_dia()
    if d:
        ds.append(d)
    van_phong = C.trong_van_phong_ai()
    phan_thieu = ap_cach_cai_van_phong(ds) if van_phong else []

    C.in_("=" * 74)
    C.in_("KIỂM TRA MÔI TRƯỜNG AUTOVIDEO  (%s, Python %s)" % (platform.platform(), platform.python_version()))
    C.in_("=" * 74)
    for x in ds:
        nhan = "[ OK ]" if x["ok"] else ("[THIẾU]" if x["bat_buoc"] else ("[LƯU Ý]" if x.get("luu_y") else "[chưa có]"))
        C.in_("%-9s %s" % (nhan, x["ten"]))
        C.in_("          %s" % x["chi_tiet"])
        if not x["ok"]:
            C.in_("          cần cho: %s" % x["can_cho"])
            C.in_("          %s: %s" % ("việc cần làm" if x.get("luu_y") else "cách cài", x["cach_cai"]))
    thieu_bb = [x for x in ds if x["bat_buoc"] and not x["ok"]]
    thieu_tc = [x for x in ds if not x["bat_buoc"] and not x["ok"] and not x.get("luu_y")]
    luu_y = [x for x in ds if x.get("luu_y")]
    C.in_("-" * 74)
    if not thieu_bb and not thieu_tc:
        C.in_("KẾT LUẬN: máy đủ đồ nghề cho phạm vi đã kiểm.")
    else:
        if thieu_bb:
            C.in_("KẾT LUẬN: còn THIẾU thứ bắt buộc: " + ", ".join(x["ten"] for x in thieu_bb))
        if thieu_tc:
            C.in_("Chưa có (tùy chọn, chỉ cần khi dùng script liên quan): " + ", ".join(x["ten"] for x in thieu_tc))
    if luu_y:
        C.in_("LƯU Ý cho chủ: " + ", ".join(x["ten"] for x in luu_y))
        if van_phong:
            if phan_thieu:
                C.in_("Phần cần cài qua bộ cài VanPhongAI: %s. Nhân sự AI: đặt phiếu KẸT THIEU_CONG_CU: %s; không đưa lệnh cài cho chủ."
                      % (", ".join(phan_thieu), ", ".join(phan_thieu)))
        else:
            pip = []
            for x in thieu_bb + thieu_tc:
                if x["cach_cai"].startswith("pip install"):
                    pip.append(x["cach_cai"].split("   (")[0].replace("pip install ", ""))
            if pip:
                C.in_("Cài một lượt các gói Python thiếu:  python -m pip install " + " ".join(pip))
    if a.json:
        C.ghi_json(a.json, {"may": platform.platform(), "python": platform.python_version(), "pham_vi": a.muc, "muc": ds,
                            "thieu_bat_buoc": [x["ten"] for x in thieu_bb], "van_phong_ai": van_phong, "phan_thieu": phan_thieu,
                            "luu_y": [x["ten"] for x in luu_y]})
        C.in_("Đã ghi " + a.json)
    C.thoat_theo(not thieu_bb, a.nghiem)


if __name__ == "__main__":
    main()
