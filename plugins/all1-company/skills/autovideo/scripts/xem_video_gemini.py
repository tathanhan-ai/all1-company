# -*- coding: utf-8 -*-
"""Cho Gemini "xem" một video (hiểu cả hình lẫn tiếng) rồi trả lời câu hỏi. Dùng ở bước phân tích video mẫu.

Cần khóa Gemini API MIỄN PHÍ lấy ở Google AI Studio, đặt vào biến môi trường GEMINI_API_KEY (hoặc GOOGLE_API_KEY). Đừng dán khóa vào cuộc trò chuyện hay vào tệp.
Video được TẢI LÊN GOOGLE để phân tích rồi xóa ngay sau khi xong (trừ khi dùng --giu): chỉ dùng khi chủ video đồng ý.
Khóa miễn phí có giới hạn lượt và hay báo quá tải (lỗi 429/503): script tự thử lại khi quá tải; hết lượt thì chờ hoặc dùng cách đo bằng máy.

Ví dụ:
    python xem_video_gemini.py mau.mp4 --tieu-chi -o phan-tich-gemini.md       # 8 tiêu chí + bảng từng cảnh có mốc giây
    python xem_video_gemini.py mau.mp4 --hoi "Ai nói câu nào trong giây 10-20? Nói gì?"
    python xem_video_gemini.py --liet-ke-mo-hinh                              # xem model nào khóa của bạn dùng được

Lưu ý quan trọng: Gemini có thể đếm sai số cú cắt, báo có nhạc nền khi không có, và không phân biệt chắc giọng vùng miền. Luôn đối chiếu bằng số đo
của máy (cat_shot.py, moc_tu.py, to_khung.py, do_mau.py) và nói rõ trong báo cáo điều nào do Gemini quan sát, điều nào máy đo.

Cần: Python (không cần thư viện ngoài); ffmpeg chỉ khi dùng --thu-nho.
Mã thoát: 0 = xong; 1 = lỗi; 2 = sai tham số.
"""
from __future__ import annotations

import json
import os
import re
import sys
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

sys.dont_write_bytecode = True      # không để __pycache__ cạnh script
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _chung as C  # noqa: E402

C.dung_utf8()

GOC = "https://generativelanguage.googleapis.com"
MIME = {".mp4": "video/mp4", ".mov": "video/quicktime", ".webm": "video/webm", ".mpeg": "video/mpeg", ".mpg": "video/mpeg",
        ".avi": "video/x-msvideo", ".flv": "video/x-flv", ".wmv": "video/x-ms-wmv", ".3gp": "video/3gpp"}

CAU_HOI_TIEU_CHI = """Bạn là chuyên gia phân tích video quảng cáo / nội dung ngắn. Xem kỹ video này (cả hình và tiếng) rồi trả lời bằng tiếng Việt, cụ thể, dựa trên điều quan sát được. Ghi mốc thời gian dạng mm:ss.

PHẦN I. 8 tiêu chí (mỗi mục trả lời cụ thể, không chung chung):
1. Lĩnh vực / ngành hàng.  2. Chủ đề / sản phẩm cụ thể.  3. Mục tiêu video (bán hàng, thương hiệu, truyền cảm hứng, giáo dục, giải trí) và vì sao.
4. Đối tượng khán giả.  5. Số cảnh: đếm chính xác và liệt kê mốc bắt đầu từng cảnh.  6. Thời lượng tổng và trung bình mỗi cảnh.
7. Phong cách hình ảnh: màu sắc, ánh sáng, góc quay, tốc độ chuyển cảnh, quay thật hay AI/hoạt hình.
8. Phong cách nhân vật: là ai, phong thái, trang phục, cách nói.

PHẦN II. Chi tiết để làm lại:
- Lời thoại chép gần nguyên văn theo mốc [mm:ss – mm:ss], ghi rõ AI nói câu nào (nhân vật trong hay ngoài khung, nam hay nữ), giọng và cảm xúc.
- Cấu trúc kịch bản: hook (3 giây đầu dùng kỹ thuật gì), thân bài, kết/lời kêu gọi.
- Bảng từng cảnh: mốc | cỡ cảnh và góc | chuyển động camera | hành động | bối cảnh và ánh sáng | lời nói | có mặt người không.
- Chữ và đồ họa trên màn hình (nội dung, kiểu, vị trí), phụ đề kiểu gì.
- Âm thanh: có nhạc nền thật không (thể loại, nhịp), hiệu ứng âm thanh (loại, mốc giây), nhịp cắt.
- Chỗ nối cảnh: được che bằng cách nào (vật/người chắn camera, cửa, quay lưng...).
- Dấu hiệu video do AI tạo (môi, ngón tay, chữ vô nghĩa, nước, chân).
- Điều gì giữ chân người xem và điều gì yếu.
Nếu không chắc một chi tiết thì ghi rõ "không chắc" thay vì đoán."""


def khoa_api():
    k = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if not k:
        C.loi("Chưa có khóa Gemini API. Lấy khóa miễn phí ở Google AI Studio (đăng nhập tài khoản Google, tạo API key), rồi đặt vào biến môi trường:\n"
              "  Windows (PowerShell):  setx GEMINI_API_KEY \"khóa-của-bạn\"   (rồi mở lại cửa sổ lệnh và ứng dụng agent)\n"
              "  macOS/Linux:           thêm dòng  export GEMINI_API_KEY=\"khóa-của-bạn\"  vào ~/.zshrc hoặc ~/.bashrc\n"
              "Đừng dán khóa vào cuộc trò chuyện. Không muốn dùng Gemini: phân tích mẫu bằng số đo của máy (xem references/02-phan-tich-video-mau.md).")
    return k.strip()


def goi(phuong_thuc, url, khoa, du_lieu=None, tieu_de=None, cho=120):
    """Gửi một yêu cầu HTTP. Trả (mã, tiêu đề viết thường, nội dung bytes). Khóa gửi qua tiêu đề, không bao giờ in ra."""
    req = urllib.request.Request(url, data=du_lieu, method=phuong_thuc)
    req.add_header("x-goog-api-key", khoa)
    for k, v in (tieu_de or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=cho) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()
    except urllib.error.URLError as e:
        C.loi("Không kết nối được tới Google (%s). Kiểm mạng; môi trường chặn mạng cần được cho phép truy cập generativelanguage.googleapis.com." % e.reason)
    except TimeoutError:
        C.loi("Hết thời gian chờ khi nói chuyện với Google. Thử lại hoặc dùng video nhỏ hơn (--thu-nho).")


def thong_bao_loi(ma, noi_dung):
    try:
        m = json.loads(noi_dung.decode("utf-8", "replace")).get("error", {}).get("message", "")
    except Exception:
        m = noi_dung[:200].decode("utf-8", "replace")
    goi_y = ""
    if ma in (400, 401, 403) and ("API key" in m or "key" in m.lower()):
        goi_y = " -> Khóa không hợp lệ hoặc chưa bật; kiểm lại khóa trong Google AI Studio."
    elif ma == 429:
        goi_y = " -> Hết lượt (khóa miễn phí có giới hạn theo phút/ngày). Chờ rồi chạy lại, hoặc đo video bằng máy."
    elif ma == 503:
        goi_y = " -> Dịch vụ quá tải; thử lại sau ít phút."
    return "Google trả lỗi %d: %s%s" % (ma, m[:300], goi_y)


def liet_ke_mo_hinh(khoa):
    """Danh sách model dùng được generateContent, sắp từ phù hợp nhất: bản ổn định trước bản thử nghiệm, flash, số phiên bản cao."""
    ma, _, nd = goi("GET", GOC + "/v1beta/models?pageSize=200", khoa)
    if ma != 200:
        C.loi(thong_bao_loi(ma, nd))
    ds = []
    for m in json.loads(nd.decode("utf-8")).get("models", []):
        ten = m.get("name", "").replace("models/", "")
        if "generateContent" not in m.get("supportedGenerationMethods", []):
            continue
        if "flash" not in ten or re.search(r"lite|image|tts|live|audio|embedding|robotics|thinking|exp|computer", ten):
            continue
        v = tuple(int(x) for x in re.findall(r"(\d+)", ten.split("flash")[0])) or (0,)
        ds.append((("preview" not in ten, v), ten))
    ds.sort(reverse=True)
    return [t for _, t in ds]


def chon_mo_hinh(khoa, chi_dinh):
    if chi_dinh:
        return chi_dinh
    if os.environ.get("GEMINI_MODEL"):
        return os.environ["GEMINI_MODEL"]
    ds = liet_ke_mo_hinh(khoa)
    if not ds:
        C.loi("Không tìm được model Gemini phù hợp trên khóa này. Chỉ định tay bằng --mo-hinh <tên> (xem --liet-ke-mo-hinh).")
    return ds[0]


def thu_nho(duong_dan):
    """Giảm video xuống ~480p để tải lên nhanh (Gemini chỉ lấy khoảng 1 khung/giây). Trả đường dẫn tệp tạm."""
    C.can_ffmpeg()
    ra = Path(tempfile.mkdtemp(prefix="av_gem_")) / "nho.mp4"
    C.chay(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(duong_dan), "-vf", "scale=-2:480", "-r", "15",
            "-c:v", "libx264", "-crf", "30", "-preset", "veryfast", "-c:a", "aac", "-b:a", "64k", str(ra)])
    return ra


def tai_len(khoa, duong_dan, mime):
    kich = os.path.getsize(duong_dan)
    meta = json.dumps({"file": {"display_name": Path(duong_dan).name[:80]}}).encode("utf-8")
    ma, th, nd = goi("POST", GOC + "/upload/v1beta/files", khoa, meta,
                     {"X-Goog-Upload-Protocol": "resumable", "X-Goog-Upload-Command": "start",
                      "X-Goog-Upload-Header-Content-Length": str(kich), "X-Goog-Upload-Header-Content-Type": mime,
                      "Content-Type": "application/json"})
    if ma != 200 or "x-goog-upload-url" not in th:
        C.loi(thong_bao_loi(ma, nd))
    with open(duong_dan, "rb") as f:
        du_lieu = f.read()
    ma, _, nd = goi("POST", th["x-goog-upload-url"], khoa, du_lieu,
                    {"Content-Length": str(kich), "X-Goog-Upload-Offset": "0", "X-Goog-Upload-Command": "upload, finalize"}, cho=900)
    if ma != 200:
        C.loi(thong_bao_loi(ma, nd))
    return json.loads(nd.decode("utf-8"))["file"]


def cho_san_sang(khoa, tep):
    ten = tep["name"]
    for _ in range(90):
        ma, _, nd = goi("GET", GOC + "/v1beta/" + ten, khoa)
        if ma != 200:
            C.loi(thong_bao_loi(ma, nd))
        t = json.loads(nd.decode("utf-8"))
        st = t.get("state")
        st = st.get("name") if isinstance(st, dict) else st
        if st == "ACTIVE":
            return t
        if st == "FAILED":
            C.loi("Google không xử lý được video này (định dạng hoặc nội dung bị từ chối). Thử --thu-nho hoặc cắt ngắn.")
        time.sleep(4)
    C.loi("Chờ Google xử lý video quá lâu. Thử video ngắn hơn hoặc --thu-nho.")


def hoi(khoa, mo_hinh, tep, mime, cau_hoi):
    thanh = {"contents": [{"parts": [{"file_data": {"mime_type": mime, "file_uri": tep["uri"]}}, {"text": cau_hoi}]}],
             "generationConfig": {"temperature": 0.2}}
    du_lieu = json.dumps(thanh).encode("utf-8")
    cho_giay = (5, 10, 20, 40)
    for lan in range(len(cho_giay) + 1):
        ma, _, nd = goi("POST", GOC + "/v1beta/models/%s:generateContent" % mo_hinh, khoa, du_lieu,
                        {"Content-Type": "application/json"}, cho=600)
        if ma == 200:
            break
        if ma == 503 and lan < len(cho_giay):
            C.canh_bao("Google quá tải (503), thử lại sau %d giây..." % cho_giay[lan])
            time.sleep(cho_giay[lan])
            continue
        C.loi(thong_bao_loi(ma, nd))
    j = json.loads(nd.decode("utf-8"))
    cs = j.get("candidates") or []
    if not cs:
        ly_do = j.get("promptFeedback", {}).get("blockReason", "không rõ")
        C.loi("Gemini không trả kết quả (lý do: %s). Thử câu hỏi khác." % ly_do)
    return "".join(p.get("text", "") for p in cs[0].get("content", {}).get("parts", [])).strip()


def main():
    ap = C.tao_parser(__doc__)
    ap.add_argument("video", nargs="?", help="tệp video cần phân tích")
    ap.add_argument("--hoi", help="câu hỏi về video")
    ap.add_argument("--tieu-chi", action="store_true", help="dùng bộ câu hỏi có sẵn: 8 tiêu chí + chi tiết từng cảnh")
    ap.add_argument("-o", "--ra", metavar="TEP.md", help="ghi kết quả ra tệp (mặc định chỉ in ra màn hình)")
    ap.add_argument("--mo-hinh", help="tên model Gemini (mặc định tự chọn bản flash mới nhất mà khóa dùng được)")
    ap.add_argument("--thu-nho", action="store_true", help="giảm video xuống ~480p trước khi tải lên (tự bật khi video > 150 MB)")
    ap.add_argument("--giu", action="store_true", help="KHÔNG xóa video khỏi máy chủ Google sau khi xong (mặc định xóa)")
    ap.add_argument("--liet-ke-mo-hinh", action="store_true", help="in danh sách model khóa của bạn dùng được rồi thoát")
    a = ap.parse_args()

    khoa = khoa_api()
    if a.liet_ke_mo_hinh:
        for t in liet_ke_mo_hinh(khoa):
            C.in_("  " + t)
        return
    if not a.video:
        C.loi("Thiếu tệp video. Ví dụ: python xem_video_gemini.py mau.mp4 --tieu-chi")
    if not a.hoi and not a.tieu_chi:
        C.loi("Thiếu câu hỏi: dùng --hoi \"...\" hoặc --tieu-chi.")
    C.phai_co_tep(a.video, "video")
    mime = MIME.get(Path(a.video).suffix.lower())
    duong = Path(a.video)
    if not mime:
        C.loi("Định dạng '%s' chưa hỗ trợ. Dùng mp4/mov/webm/mpeg/avi/flv/wmv/3gp (hoặc đổi sang mp4 bằng ffmpeg)." % duong.suffix)
    if a.thu_nho or os.path.getsize(duong) > 150 * 1024 * 1024:
        C.canh_bao("Giảm video xuống ~480p trước khi tải lên.")
        duong = thu_nho(duong)
        mime = "video/mp4"
    mo_hinh = chon_mo_hinh(khoa, a.mo_hinh)
    C.in_("Model: %s. Tải video lên Google (sẽ %s sau khi xong)..." % (mo_hinh, "giữ lại" if a.giu else "xóa"))
    tep = tai_len(khoa, str(duong), mime)
    try:
        tep = cho_san_sang(khoa, tep)
        kq = hoi(khoa, mo_hinh, tep, mime, CAU_HOI_TIEU_CHI if a.tieu_chi and not a.hoi else a.hoi)
    finally:
        if not a.giu:
            goi("DELETE", GOC + "/v1beta/" + tep["name"], khoa)
    if a.ra:
        Path(a.ra).write_text("# Phân tích video bằng Gemini (%s)\n\nVideo: %s. Đây là quan sát của Gemini, cần đối chiếu với số đo của máy.\n\n%s\n" % (mo_hinh, Path(a.video).name, kq), encoding="utf-8")
        C.in_("Đã ghi %s" % a.ra)
    C.in_("")
    C.in_(kq)


if __name__ == "__main__":
    main()
