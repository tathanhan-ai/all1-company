# -*- coding: utf-8 -*-
"""Hàm dùng chung cho các script trong thư mục scripts/ (KHÔNG chạy trực tiếp).

Gồm: bật UTF-8 cho màn hình, báo lỗi dễ hiểu khi thiếu thư viện/ffmpeg, đọc thông tin video
(ffprobe), đọc khung hình và âm thanh qua ffmpeg (không dùng cv2.VideoCapture vì nó hay hỏng
với đường dẫn có dấu tiếng Việt trên Windows), đọc/ghi ảnh an toàn với đường dẫn có dấu,
đo độ lớn tiếng (loudnorm), dò mặt bằng Haar, ghép lưới ảnh.

Mỗi script khác chỉ cần: `import _chung as C` (script tự thêm thư mục của nó vào sys.path
nên chạy bằng `python scripts/ten_script.py` hay `python -X utf8 ...` đều được).
"""
from __future__ import annotations

import argparse
import importlib
import json
import math
import os
import platform
import re
import shutil
import subprocess
import sys
import unicodedata
import wave
from pathlib import Path

# ----------------------------------------------------------------------------
# Màn hình UTF-8 và thông báo
# ----------------------------------------------------------------------------


def dung_utf8():
    """Ép stdout/stderr dùng UTF-8 để in tiếng Việt không vỡ trên Windows (mã trang cp1252/cp437)."""
    for luong in (sys.stdout, sys.stderr):
        try:
            luong.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


dung_utf8()


def loi(thong_bao, ma=1):
    """In lỗi tiếng Việt ra stderr rồi thoát."""
    print("LỖI: " + str(thong_bao), file=sys.stderr)
    sys.exit(ma)


def canh_bao(thong_bao):
    print("CẢNH BÁO: " + str(thong_bao), file=sys.stderr)


def in_(*a):
    print(*a, flush=True)


CACH_CAI = {
    "numpy": "pip install numpy",
    "cv2": "pip install opencv-python-headless==4.10.0.84",
    "faster_whisper": "pip install faster-whisper",
}

# ----------------------------------------------------------------------------
# Chạy trong VanPhongAI: công cụ do bộ cài đặt, không cài lẻ (docs/26)
# ----------------------------------------------------------------------------


def cac_thu_muc_ai_office():
    """Các thư mục công cụ có thể có của VanPhongAI, theo thứ tự ưu tiên (chỉ thư mục đang tồn tại).

    Biến AI_OFFICE_HOME của tiến trình có thể đã cũ (Claude Desktop giữ giá trị lúc mở app), nên vẫn xét
    thêm %USERPROFILE%\\.ai-office là chỗ mặc định của bộ cài.
    """
    ung_vien = []
    for raw in (os.environ.get("AI_OFFICE_HOME", ""), os.path.join(os.environ.get("USERPROFILE", "") or os.path.expanduser("~"), ".ai-office")):
        raw = (raw or "").strip()
        if raw and raw not in ung_vien and Path(raw).is_dir():
            ung_vien.append(raw)
    return [Path(x) for x in ung_vien]


def trong_van_phong_ai():
    """Đang chạy trong một máy cài VanPhongAI (có biến của bộ cài hoặc thư mục công cụ)."""
    if os.environ.get("AI_OFFICE_ENGINE_ROOT") or os.environ.get("AI_OFFICE_ROOT"):
        return True
    return any((h / ".ai-office-cai-dat").is_file() or (h / "tools").is_dir() for h in cac_thu_muc_ai_office())


def cach_cai_van_phong(phan):
    """Lời hướng dẫn cài trong VanPhongAI: chỉ qua bộ cài chính thức, theo tên phần của bộ cài."""
    return ("bộ cài VanPhongAI, phần '%s' (cai-dat.ps1 -Phan %s; lần cập nhật bản mới tự cài phần video). "
            "Không cài lẻ bằng winget hay pip. Nhân sự AI: đặt phiếu KẸT THIEU_CONG_CU: %s" % (phan, phan, phan))


def them_ffmpeg_cua_bo_cai_vao_path():
    """FFmpeg do bộ cài đặt ở <AI_OFFICE_HOME>/tools/ffmpeg/bin. Tiến trình mở trước lúc cài (Claude Desktop
    và mọi lệnh con) chưa thấy PATH mới: thêm thư mục đó vào PATH của tiến trình này. Trả thư mục đã thêm."""
    if shutil.which("ffmpeg") and shutil.which("ffprobe"):
        return None
    duoi = ".exe" if os.name == "nt" else ""
    for h in cac_thu_muc_ai_office():
        bin_dir = h / "tools" / "ffmpeg" / "bin"
        if (bin_dir / ("ffmpeg" + duoi)).is_file() and (bin_dir / ("ffprobe" + duoi)).is_file():
            os.environ["PATH"] = str(bin_dir) + os.pathsep + os.environ.get("PATH", "")
            return bin_dir
    return None


them_ffmpeg_cua_bo_cai_vao_path()


def yeu_cau(ten_hien_thi, module, dung_cho=""):
    """Dừng với hướng dẫn cài nếu thư viện tùy chọn chưa nhập được (module là None)."""
    if module is None:
        goi = {"numpy": "numpy", "opencv": "cv2", "cv2": "cv2", "faster-whisper": "faster_whisper"}.get(ten_hien_thi, ten_hien_thi)
        cach = CACH_CAI.get(goi, "pip install " + ten_hien_thi)
        if trong_van_phong_ai():
            cach = cach_cai_van_phong("giong-doc" if goi == "edge_tts" else "python")
        loi("Thiếu thư viện Python '%s'%s.\n  Cài bằng:  %s\n  Kiểm cả máy một lượt:  python kiem_moi_truong.py"
            % (ten_hien_thi, (" (cần cho " + dung_cho + ")") if dung_cho else "", cach))


def nhap_tuy_chon(ten):
    """Nhập module nếu có, không có thì trả None (không dừng)."""
    try:
        return importlib.import_module(ten)
    except Exception:
        return None


def goi_y_cai_ffmpeg():
    if trong_van_phong_ai():
        return cach_cai_van_phong("video-co-ban")
    he = platform.system()
    if he == "Windows":
        return "winget install Gyan.FFmpeg   (hoặc tải từ ffmpeg.org rồi thêm thư mục bin vào PATH)"
    if he == "Darwin":
        return "brew install ffmpeg"
    return "sudo apt install ffmpeg   (hoặc trình quản lý gói của bản Linux đang dùng)"


def can_ffmpeg(ca_ffprobe=True):
    ten = ["ffmpeg"] + (["ffprobe"] if ca_ffprobe else [])
    thieu = [t for t in ten if not shutil.which(t)]
    if thieu:
        loi("Không thấy %s trong PATH.\n  Cài: %s\n  Rồi mở lại cửa sổ dòng lệnh. Kiểm: python kiem_moi_truong.py" % (", ".join(thieu), goi_y_cai_ffmpeg()))


def phai_co_tep(duong_dan, ten="tệp"):
    if not Path(str(duong_dan)).is_file():
        loi("Không thấy %s: %s" % (ten, duong_dan))


def thoat_theo(ok, nghiem):
    """Mã thoát: 0 = chạy xong (kể cả khi có cảnh báo). Chỉ trả 3 khi ok=False và người dùng bật --nghiem."""
    sys.exit(3 if (nghiem and not ok) else 0)


# ----------------------------------------------------------------------------
# Chạy lệnh ngoài
# ----------------------------------------------------------------------------


class KetQua:
    def __init__(self, ma, out, err):
        self.returncode = ma
        self.stdout = out
        self.stderr = err


def chay(lenh, kiem=True, dau_vao=None):
    """Chạy lệnh, trả KetQua(stdout, stderr dạng chữ UTF-8). kiem=True: lỗi thì dừng kèm đuôi stderr."""
    lenh = [str(x) for x in lenh]
    try:
        r = subprocess.run(lenh, capture_output=True, input=dau_vao)
    except FileNotFoundError:
        if lenh[0] in ("ffmpeg", "ffprobe"):
            can_ffmpeg()
        loi("Không chạy được lệnh '%s' (không tìm thấy)." % lenh[0])
    kq = KetQua(r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace"))
    if kiem and kq.returncode != 0:
        loi("Lệnh '%s' báo lỗi (mã %d):\n%s" % (lenh[0], kq.returncode, duoi(kq.stderr)))
    return kq


def duoi(chu, n=1500):
    chu = (chu or "").strip()
    return chu if len(chu) <= n else "..." + chu[-n:]


def ffmpeg(tham_so, kiem=True, log="error"):
    """Gọi ffmpeg với tùy chọn chung. log="info" khi cần đọc số đo trong stderr (loudnorm, scene...)."""
    return chay(["ffmpeg", "-hide_banner", "-nostdin", "-nostats", "-y", "-loglevel", log] + [str(a) for a in tham_so], kiem=kiem)


# ----------------------------------------------------------------------------
# Dòng lệnh tiếng Việt
# ----------------------------------------------------------------------------


class _DinhDang(argparse.RawDescriptionHelpFormatter):
    def add_usage(self, usage, actions, groups, prefix=None):
        return super().add_usage(usage, actions, groups, prefix or "Cách dùng: ")


class _Parser(argparse.ArgumentParser):
    def error(self, message):
        m = (message.replace("the following arguments are required:", "thiếu tham số bắt buộc:")
             .replace("unrecognized arguments:", "tham số không nhận ra:")
             .replace("expected one argument", "thiếu giá trị đi kèm")
             .replace("expected at least one argument", "cần ít nhất một giá trị")
             .replace("invalid choice:", "lựa chọn không hợp lệ:")
             .replace("invalid float value:", "không phải số thực:")
             .replace("invalid int value:", "không phải số nguyên:")
             .replace("not allowed with argument", "không dùng chung được với"))
        self.print_usage(sys.stderr)
        print("LỖI: " + m, file=sys.stderr)
        sys.exit(2)


def tao_parser(mo_ta, vi_du=""):
    """ArgumentParser có chữ trợ giúp tiếng Việt; `mo_ta` thường là __doc__ của script (giữ nguyên xuống dòng)."""
    ap = _Parser(description=mo_ta, epilog=vi_du or None, formatter_class=_DinhDang, add_help=False)
    ap._positionals.title = "tham số bắt buộc"
    ap._optionals.title = "tùy chọn"
    ap.add_argument("-h", "--help", action="help", help="hiện trợ giúp này rồi thoát")
    return ap


# ----------------------------------------------------------------------------
# Thông tin tệp
# ----------------------------------------------------------------------------


def _phan_so(s, mac_dinh=0.0):
    try:
        if "/" in str(s):
            a, b = str(s).split("/")
            return float(a) / float(b) if float(b) else mac_dinh
        return float(s)
    except Exception:
        return mac_dinh


def _so(v, mac_dinh=None):
    try:
        return float(v)
    except Exception:
        return mac_dinh


def thong_tin(duong_dan):
    """Trả dict: dai (giây), kich_thuoc_byte, video {w,h,fps,so_khung,codec,pix_fmt,bat_dau}, am {sr,kenh,codec,bat_dau,dai} (None nếu không có)."""
    phai_co_tep(duong_dan)
    kq = chay(["ffprobe", "-v", "error", "-print_format", "json", "-show_format", "-show_streams", duong_dan], kiem=False)
    if kq.returncode != 0:
        loi("ffprobe không đọc được '%s' (tệp hỏng hoặc không phải video/âm thanh):\n%s" % (duong_dan, duoi(kq.stderr, 600)))
    j = json.loads(kq.stdout)
    fmt = j.get("format", {})
    out = {"dai": _so(fmt.get("duration"), 0.0), "kich_thuoc_byte": int(_so(fmt.get("size"), 0) or 0),
           "bit_rate": _so(fmt.get("bit_rate")), "dinh_dang": fmt.get("format_name", ""), "video": None, "am": None}
    for s in j.get("streams", []):
        if s.get("codec_type") == "video" and out["video"] is None and s.get("disposition", {}).get("attached_pic", 0) != 1:
            fps = _phan_so(s.get("avg_frame_rate"), 0.0) or _phan_so(s.get("r_frame_rate"), 0.0)
            dai_v = _so(s.get("duration"), out["dai"]) or out["dai"]
            nb = int(_so(s.get("nb_frames"), 0) or 0)
            if not nb and fps:
                nb = int(round(dai_v * fps))
            out["video"] = {"w": int(s.get("width", 0)), "h": int(s.get("height", 0)), "fps": fps, "so_khung": nb,
                            "codec": s.get("codec_name", ""), "pix_fmt": s.get("pix_fmt", ""), "bat_dau": _so(s.get("start_time"), 0.0),
                            "dai": dai_v, "xoay": 0, "color_space": s.get("color_space", ""), "color_range": s.get("color_range", ""),
                            "color_primaries": s.get("color_primaries", ""), "color_trc": s.get("color_transfer", "")}
            for sd in s.get("side_data_list", []) or []:
                if "rotation" in sd:
                    out["video"]["xoay"] = int(sd["rotation"])
            if s.get("tags", {}).get("rotate"):
                out["video"]["xoay"] = int(_so(s["tags"]["rotate"], 0) or 0)
            if abs(out["video"]["xoay"]) % 180 == 90:      # ffmpeg tự xoay khi giải mã nên đổi chỗ rộng/cao cho khớp
                out["video"]["w"], out["video"]["h"] = out["video"]["h"], out["video"]["w"]
        elif s.get("codec_type") == "audio" and out["am"] is None:
            out["am"] = {"sr": int(_so(s.get("sample_rate"), 0) or 0), "kenh": int(s.get("channels", 0)), "codec": s.get("codec_name", ""),
                         "bat_dau": _so(s.get("start_time"), 0.0), "dai": _so(s.get("duration"), out["dai"]) or out["dai"]}
    if not out["dai"]:
        out["dai"] = max([x["dai"] for x in (out["video"], out["am"]) if x] or [0.0])
    return out


def thoi_luong(duong_dan):
    return thong_tin(duong_dan)["dai"]


def giay_ra_chuoi(t):
    """12.5 -> '00:12.50'"""
    t = max(0.0, float(t))
    return "%02d:%05.2f" % (int(t // 60), t - 60 * int(t // 60))


def doc_giay(s):
    """Hiểu '12.5', '1:02.5', '00:01:02.5' -> giây (float)."""
    s = str(s).strip().replace(",", ".")
    if ":" in s:
        tong = 0.0
        for p in s.split(":"):
            tong = tong * 60 + float(p)
        return tong
    return float(s)


def doc_danh_sach_giay(s):
    return [doc_giay(x) for x in str(s).replace(";", ",").split(",") if x.strip()]


# ----------------------------------------------------------------------------
# Khung hình và âm thanh qua ffmpeg (cần numpy)
# ----------------------------------------------------------------------------


def kich_thuoc_phan_tich(w, h, rong):
    """Kích thước (rong, cao) giữ tỉ lệ, cao làm tròn về số chẵn."""
    if not rong or rong >= w:
        return (w - w % 2, h - h % 2)
    cao = int(round(h * rong / float(w)))
    return (int(rong), cao + (cao % 2))


def doc_khung(duong_dan, w, h, fps=None, ss=None, t=None, kenh=3, giai_ma=None, bo_loc_truoc=None):
    """Sinh từng khung (mảng uint8 cao x rong x kenh, BGR hoặc BGRA nếu kenh=4) đã đổi về w x h.

    fps: lấy mẫu lại số khung/giây (None = giữ nguyên). ss/t: bắt đầu/độ dài (giây).
    giai_ma: ví dụ 'libvpx-vp9' để đọc kênh alpha của webm.
    """
    import numpy as np  # noqa: WPS433
    vf = []
    if bo_loc_truoc:
        vf.append(bo_loc_truoc)
    if fps:
        vf.append("fps=%s" % fps)
    vf.append("scale=%d:%d:flags=area" % (w, h))
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error"]
    if giai_ma:
        cmd += ["-c:v", giai_ma]
    if ss:
        cmd += ["-ss", "%.4f" % ss]
    cmd += ["-i", str(duong_dan)]
    if t:
        cmd += ["-t", "%.4f" % t]
    cmd += ["-an", "-vf", ",".join(vf), "-f", "rawvideo", "-pix_fmt", "bgr24" if kenh == 3 else "bgra", "-"]
    try:
        p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, bufsize=10 ** 7)
    except FileNotFoundError:
        can_ffmpeg()
        return
    n = w * h * kenh
    dem = 0
    try:
        while True:
            buf = bytearray()
            while len(buf) < n:
                chunk = p.stdout.read(n - len(buf))
                if not chunk:
                    break
                buf += chunk
            if len(buf) < n:
                break
            dem += 1
            yield np.frombuffer(bytes(buf), dtype=np.uint8).reshape(h, w, kenh)
    finally:
        try:
            p.stdout.close()
        except Exception:
            pass
        err = b""
        try:
            err = p.stderr.read()
        except Exception:
            pass
        try:
            p.kill()
        except Exception:
            pass
        p.wait()
        if dem == 0 and err.strip():
            canh_bao("ffmpeg không đọc được khung nào từ '%s':\n%s" % (duong_dan, duoi(err.decode("utf-8", "replace"), 500)))


def lay_mot_khung(duong_dan, t, rong=None, thong=None):
    """Lấy đúng một khung ở giây t (BGR). rong=None: giữ kích thước gốc."""
    tt = thong or thong_tin(duong_dan)
    v = tt["video"]
    if not v:
        loi("'%s' không có hình." % duong_dan)
    w, h = kich_thuoc_phan_tich(v["w"], v["h"], rong)
    t = max(0.0, min(float(t), max(0.0, tt["dai"] - 1.0 / (v["fps"] or 25) - 1e-3)))
    for kh in doc_khung(duong_dan, w, h, ss=t, t=None, bo_loc_truoc=None):
        return kh.copy()
    return None


def co_am_thanh(duong_dan):
    return thong_tin(duong_dan)["am"] is not None


def doc_am(duong_dan, sr=16000, kenh=1, ss=None, t=None):
    """Đọc âm thanh thành mảng float32 [-1,1]. kenh=1: (n,), kenh=2: (2, n). Không có tiếng: mảng rỗng."""
    import numpy as np
    cmd = ["ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error"]
    if ss:
        cmd += ["-ss", "%.4f" % ss]
    cmd += ["-i", str(duong_dan)]
    if t:
        cmd += ["-t", "%.4f" % t]
    cmd += ["-vn", "-ac", str(kenh), "-ar", str(sr), "-f", "f32le", "-"]
    r = subprocess.run(cmd, capture_output=True)
    if r.returncode != 0 or not r.stdout:
        return np.zeros(0, dtype=np.float32) if kenh == 1 else np.zeros((kenh, 0), dtype=np.float32)
    x = np.frombuffer(r.stdout, dtype="<f4")
    if kenh > 1:
        x = x[: len(x) // kenh * kenh].reshape(-1, kenh).T
    return x


def ghi_wav(duong_dan, x, sr):
    """Ghi mảng (n,) hoặc (kenh, n) float [-1,1] thành WAV 16-bit."""
    import numpy as np
    x = np.asarray(x, dtype=np.float64)
    if x.ndim == 1:
        x = x[None, :]
    pcm = (np.clip(x, -1.0, 1.0).T * 32767.0).round().astype("<i2")
    Path(str(duong_dan)).parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(duong_dan), "wb") as w:
        w.setnchannels(x.shape[0])
        w.setsampwidth(2)
        w.setframerate(int(sr))
        w.writeframes(pcm.tobytes())


def db(x, san=1e-9):
    return 20.0 * math.log10(max(float(x), san))


def rms_cua_so(x, sr, cua_so=0.05):
    """RMS (đơn vị dBFS) theo từng cửa sổ liên tiếp `cua_so` giây. Trả mảng dB."""
    import numpy as np
    n = max(1, int(sr * cua_so))
    k = len(x) // n
    if k == 0:
        return np.zeros(0)
    m = x[: k * n].reshape(k, n).astype(np.float64)
    r = np.sqrt((m ** 2).mean(axis=1))
    return 20.0 * np.log10(np.maximum(r, 1e-9))


# ----------------------------------------------------------------------------
# Độ lớn tiếng (loudnorm / EBU R128)
# ----------------------------------------------------------------------------


def do_do_lon(duong_dan, ss=None, t=None, I=-16.0, TP=-1.5, LRA=11.0):
    """Đo độ lớn tích hợp. Trả dict {i (LUFS), tp (dBTP), lra, thresh, offset}; giá trị -inf nếu im lặng."""
    tham_so = []
    if ss:
        tham_so += ["-ss", "%.4f" % ss]
    tham_so += ["-i", duong_dan]
    if t:
        tham_so += ["-t", "%.4f" % t]
    tham_so += ["-vn", "-af", "loudnorm=I=%s:TP=%s:LRA=%s:print_format=json" % (I, TP, LRA), "-f", "null", "-"]
    kq = ffmpeg(tham_so, kiem=False, log="info")
    khoi = re.findall(r"\{[^{}]*\"input_i\"[^{}]*\}", kq.stderr, re.S)
    if not khoi:
        return None
    j = json.loads(khoi[-1])

    def f(k):
        try:
            return float(j[k])
        except Exception:
            return float("-inf")
    return {"i": f("input_i"), "tp": f("input_tp"), "lra": f("input_lra"), "thresh": f("input_thresh"), "offset": f("target_offset"), "tho": j}


def bo_loc_chuan_am(do, I=-16.0, TP=-1.5, LRA=11.0):
    """Chuỗi bộ lọc loudnorm lượt 2 (tuyến tính) từ số đo `do` của do_do_lon. None nếu im lặng (không nên khuếch đại nhiễu)."""
    if do is None or not math.isfinite(do["i"]) or do["i"] < -60:
        return None
    t = do["tho"]
    return ("loudnorm=I=%s:TP=%s:LRA=%s:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
            % (I, TP, LRA, t["input_i"], t["input_tp"], t["input_lra"], t["input_thresh"], t["target_offset"]))


# ----------------------------------------------------------------------------
# Ảnh (an toàn với đường dẫn có dấu)
# ----------------------------------------------------------------------------


def doc_anh(duong_dan, giu_alpha=False):
    import cv2
    import numpy as np
    phai_co_tep(duong_dan, "ảnh")
    buf = np.fromfile(str(duong_dan), dtype=np.uint8)
    im = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED if giu_alpha else cv2.IMREAD_COLOR)
    if im is None:
        loi("Không đọc được ảnh: %s" % duong_dan)
    return im


def ghi_anh(duong_dan, im, chat_luong=92):
    import cv2
    p = Path(str(duong_dan))
    p.parent.mkdir(parents=True, exist_ok=True)
    ext = p.suffix.lower() or ".png"
    tham_so = [cv2.IMWRITE_JPEG_QUALITY, chat_luong] if ext in (".jpg", ".jpeg") else []
    ok, buf = cv2.imencode(ext, im, tham_so)
    if not ok:
        loi("Không ghi được ảnh: %s" % duong_dan)
    buf.tofile(str(p))


def ve_chu(im, chu, x, y, co=0.55, mau=(255, 255, 255), nen=(0, 0, 0)):
    """Vẽ nhãn (chữ ASCII) có nền đặc ở góc trên-trái (x, y). Sửa trực tiếp `im`."""
    import cv2
    chu = unicodedata.normalize("NFKD", str(chu)).encode("ascii", "ignore").decode("ascii")
    (tw, th), base = cv2.getTextSize(chu, cv2.FONT_HERSHEY_SIMPLEX, co, 1)
    cv2.rectangle(im, (x, y), (x + tw + 8, y + th + base + 6), nen, -1)
    cv2.putText(im, chu, (x + 4, y + th + 3), cv2.FONT_HERSHEY_SIMPLEX, co, mau, 1, cv2.LINE_AA)


def ghep_luoi(anh, nhan=None, cot=4, rong_o=320, nen=(24, 24, 24), khoang=4, co_chu=0.5):
    """Ghép danh sách ảnh BGR thành một tờ lưới. Mỗi ô co về rộng `rong_o`, cao theo ô cao nhất; có nhãn nếu truyền `nhan`."""
    import cv2
    import numpy as np
    ds = []
    for im in anh:
        h, w = im.shape[:2]
        ds.append(cv2.resize(im, (rong_o, max(1, int(round(h * rong_o / float(w))))), interpolation=cv2.INTER_AREA))
    cao_o = max(i.shape[0] for i in ds)
    hang = int(math.ceil(len(ds) / float(cot)))
    to = np.zeros((hang * (cao_o + khoang) + khoang, cot * (rong_o + khoang) + khoang, 3), dtype=np.uint8)
    to[:] = nen
    for k, im in enumerate(ds):
        r, c = divmod(k, cot)
        y0 = khoang + r * (cao_o + khoang)
        x0 = khoang + c * (rong_o + khoang)
        to[y0:y0 + im.shape[0], x0:x0 + rong_o] = im
        if nhan:
            ve_chu(to, nhan[k], x0 + 2, y0 + 2, co=co_chu)
    return to


# ----------------------------------------------------------------------------
# Dò mặt (Haar, đi kèm opencv)
# ----------------------------------------------------------------------------


def tai_haar():
    """Nạp bộ dò mặt Haar. Dùng được cả khi thư mục opencv có chữ có dấu (nạp từ bộ nhớ)."""
    import cv2
    thu_muc = getattr(getattr(cv2, "data", None), "haarcascades", None)
    if not thu_muc:
        loi("Bản opencv này không kèm mô hình Haar (opencv 5.x bỏ). Cài bản 4.10:\n  pip install opencv-python-headless==4.10.0.84")
    ds = []
    for ten in ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml"):
        p = Path(thu_muc) / ten
        if not p.is_file():
            continue
        c = cv2.CascadeClassifier(str(p))
        if c.empty():
            try:
                fs = cv2.FileStorage(p.read_text(encoding="utf-8"), cv2.FILE_STORAGE_READ | cv2.FILE_STORAGE_MEMORY)
                c = cv2.CascadeClassifier()
                if not c.read(fs.getFirstTopLevelNode()):
                    c = None
            except Exception:
                c = None
        if c is not None and not c.empty():
            ds.append(c)
    if not ds:
        loi("Không nạp được mô hình dò mặt Haar của opencv. Thử: pip install --force-reinstall opencv-python-headless==4.10.0.84")
    return ds


def _iou(a, b):
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    x1, y1 = max(ax, bx), max(ay, by)
    x2, y2 = min(ax + aw, bx + bw), min(ay + ah, by + bh)
    if x2 <= x1 or y2 <= y1:
        return 0.0
    gi = (x2 - x1) * (y2 - y1)
    return gi / float(aw * ah + bw * bh - gi)


def tim_mat(xam, cac_haar, nho_nhat=0.04):
    """Dò mặt trên ảnh xám. Trả danh sách (x, y, rong, cao) px, loại trùng. nho_nhat: cạnh mặt tối thiểu theo tỉ lệ bề rộng ảnh."""
    h, w = xam.shape[:2]
    toi_thieu = max(24, int(w * nho_nhat))
    thay = []
    for sc, nb in ((1.1, 6), (1.05, 4), (1.03, 3)):
        for c in cac_haar:
            r = c.detectMultiScale(xam, scaleFactor=sc, minNeighbors=nb, minSize=(toi_thieu, toi_thieu))
            thay += [tuple(int(v) for v in b) for b in r]
        if thay:
            break
    thay.sort(key=lambda b: -b[2] * b[3])
    giu = []
    for b in thay:
        if all(_iou(b, g) < 0.3 for g in giu):
            giu.append(b)
    return giu


# ----------------------------------------------------------------------------
# Chữ, lời, mốc từ
# ----------------------------------------------------------------------------


def chuan_hoa_tu(w):
    """Chữ thường, bỏ dấu câu (giữ chữ có dấu tiếng Việt)."""
    return re.sub(r"[^\w]", "", unicodedata.normalize("NFC", str(w)).lower())


def bo_dau(s):
    s = unicodedata.normalize("NFD", str(s).replace("đ", "d").replace("Đ", "D"))
    return "".join(c for c in s if unicodedata.category(c) != "Mn")


def doc_moc_tu(duong_dan):
    """Đọc JSON mốc từ do moc_tu.py ghi (dict có khóa 'tu') hoặc danh sách [{w,s,e}] kiểu cũ."""
    phai_co_tep(duong_dan, "tệp mốc từ")
    j = json.loads(Path(duong_dan).read_text(encoding="utf-8"))
    ds = j.get("tu", j.get("words")) if isinstance(j, dict) else j
    if not isinstance(ds, list):
        loi("Tệp mốc từ '%s' không đúng dạng (cần danh sách [{w,s,e}] hoặc đối tượng có khóa 'tu')." % duong_dan)
    return [{"w": str(x["w"]), "s": float(x["s"]), "e": float(x["e"])} for x in ds]


def ghi_json(duong_dan, doi_tuong):
    p = Path(str(duong_dan))
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(doi_tuong, ensure_ascii=False, indent=1), encoding="utf-8")


def sap_xep_tu_nhien(ds):
    def khoa(p):
        return [int(t) if t.isdigit() else t.lower() for t in re.split(r"(\d+)", Path(str(p)).name)]
    return sorted(ds, key=khoa)


def doc_hai_so(s, ten="giá trị"):
    """'1080x1920' hoặc '1080,1920' -> (1080, 1920)."""
    try:
        a, b = re.split(r"[x,X:]", str(s))
        return int(a), int(b)
    except Exception:
        loi("%s phải có dạng RỘNGxCAO, ví dụ 1080x1920 (nhận được '%s')." % (ten, s))


def the_mau_dong_nhat(duong_dan):
    """Kiểm các khung chính (keyframe) của video có cùng thẻ màu (matrix/range/primaries/trc) không. Trả (đồng_nhất, danh_sách_tổ_hợp).

    Master nối từ nhiều clip có thẻ màu khác nhau sẽ làm ffmpeg dựng lại bộ lọc giữa chừng và lớp chữ chồng lên có thể biến mất sau chỗ nối.
    """
    kq = chay(["ffprobe", "-v", "error", "-select_streams", "v:0", "-skip_frame", "nokey", "-show_entries",
               "frame=color_space,color_range,color_primaries,color_transfer", "-of", "csv=p=0", duong_dan], kiem=False)
    to_hop = []
    for dong in kq.stdout.splitlines():
        d = dong.strip().rstrip(",")
        if d and d not in to_hop:
            to_hop.append(d)
    return len(to_hop) <= 1, to_hop


# ----------------------------------------------------------------------------
# Thư viện SFX (thu-vien-sfx/MUC-LUC.csv)
# ----------------------------------------------------------------------------


def thu_muc_thu_vien_sfx(chi_dinh=None):
    """Tìm thư mục thư viện SFX theo thứ tự: tham số chỉ định, biến AUTOVIDEO_SFX_DIR, ~/.autovideo/thu-vien-sfx
    (thư viện riêng của người dùng), rồi thu-vien-sfx cạnh thư mục scripts. Trả Path hoặc dừng với hướng dẫn."""
    ung_vien = []
    if chi_dinh:
        ung_vien.append(Path(chi_dinh))
    if os.environ.get("AUTOVIDEO_SFX_DIR"):
        ung_vien.append(Path(os.environ["AUTOVIDEO_SFX_DIR"]))
    ung_vien.append(Path.home() / ".autovideo" / "thu-vien-sfx")
    ung_vien.append(Path(__file__).resolve().parent.parent / "thu-vien-sfx")
    for p in ung_vien:
        if (p / "MUC-LUC.csv").is_file():
            return p
    loi("Không thấy thư viện SFX (cần thư mục có MUC-LUC.csv). Đã tìm: %s.\n  Thư viện đi kèm gói nằm ở thu-vien-sfx/ cạnh scripts/; nếu bạn đã xóa nó, "
        "dùng hiệu ứng tự tổng hợp của soan_sfx.py (cue có khóa \"f\")." % "; ".join(str(x) for x in ung_vien))


def doc_muc_luc_sfx(thu_muc):
    """Đọc MUC-LUC.csv thành danh sách dict (cột: nhom, file, ten, the_loai, id_mixkit, dai_s, peak_dB, cao_do, the...)."""
    import csv
    with open(Path(thu_muc) / "MUC-LUC.csv", encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))
