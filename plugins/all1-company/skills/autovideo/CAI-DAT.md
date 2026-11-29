# Autovideo: cần cài gì để đi từ xem video mẫu đến video hoàn chỉnh

Đọc phần "Bắt đầu nhanh" là đủ cho đa số người. Phần còn lại để tra khi cần.
**Cách nhanh nhất:** gõ `/all1-company:cai-dat`, chọn mức 2 (phân tích mẫu, kiểm clip) hoặc mức 3 (đến video hoàn chỉnh), nhắn "có". Agent tự cài Python 3.12 riêng, FFmpeg, Node.js và mọi thư viện dưới đây vào một thư mục riêng, không cần winget hay quyền quản trị, rồi tự kiểm lại. Các lệnh trong mục 3 chỉ để tra khi cần cài tay.

Mục lục: 1 Bắt đầu nhanh · 2 Cần gì ở từng bước · 3 Lệnh cài theo hệ điều hành · 4 Tài khoản và công cụ tạo ảnh/video · 5 Kiểm lại sau khi cài · 6 Gặp lỗi

## 1. Bắt đầu nhanh
Có ba mức, chọn mức hợp với việc bạn cần:

| Mức | Làm được gì | Cần cài |
|---|---|---|
| **A. Chỉ lập kế hoạch** | Phân tích theo mô tả, kịch bản, kế hoạch, viết prompt | Chỉ cần agent (Claude Code, Codex hoặc Antigravity) và skill Autovideo |
| **B. Phân tích mẫu và kiểm clip** | Đo video mẫu, chép lời, kiểm clip AI, ghép và chuẩn âm | A + **Python, ffmpeg** + thư viện Python (mục 3) |
| **C. Đầy đủ đến video hoàn chỉnh** | B + chữ, phụ đề, hoạt hình, ghép lớp chữ lên video, giọng đọc ngoài | B + **Node.js** (cho Remotion) + bộ dựng trong gói |

Để tạo ảnh và clip bằng AI bạn còn cần **tài khoản công cụ** (mục 4). Cài máy và tài khoản là hai việc khác nhau.

## 2. Cần gì ở từng bước
| Giai đoạn của Autovideo (10 giai đoạn, xem `SKILL.md`) | Việc | Cần |
|---|---|---|
| 1 Tiếp nhận yêu cầu | Hỏi đáp | Agent |
| 2 Xem và phân tích video mẫu | Đếm cảnh, đo nhịp, chép lời, đo màu | ffmpeg, Python, numpy, opencv, faster-whisper. Nên có: khóa Gemini API (hoặc agent tự xem được video) |
| 3–6 Chọn dạng, nhân vật, kịch bản, kế hoạch | Viết tài liệu | Không cần cài gì thêm |
| 7 Viết prompt | Viết chữ | Không cần cài gì thêm |
| 8 Tạo ảnh và clip | Agent điều khiển công cụ | Tài khoản công cụ + trình duyệt (Chrome/Edge) hoặc API/MCP của công cụ; bạn tự đăng nhập |
| Giọng đọc ngoài (khi cần) | Lồng tiếng | edge-tts (miễn phí) hoặc tài khoản dịch vụ giọng |
| 9 Dựng | Cắt, nối, chuẩn âm, ghép chữ, hoạt hình | ffmpeg, Python + numpy, Node.js, bộ dựng `remotion-kit/` |
| 10 Kiểm và giao | Kiểm chữ có che mặt, tiếng, màu, kỹ thuật | opencv, ffmpeg, faster-whisper (đã cài ở mức B) |

## 3. Lệnh cài theo hệ điều hành
Mở cửa sổ lệnh (Terminal / PowerShell). **Cài xong phải đóng và mở lại cửa sổ lệnh và ứng dụng agent**, nếu không máy chưa nhận lệnh mới.

### Windows (PowerShell)
Cài tay chỉ khi không dùng được `/all1-company:cai-dat`. Dùng **Python 3.12**: bản 3.13 trở lên có thể chưa có bản dựng sẵn của thư viện `av` mà faster-whisper cần.
```powershell
winget install Python.Python.3.12
winget install OpenJS.NodeJS.LTS
winget install Gyan.FFmpeg
```
Cài Python từ python.org thì tick ô **"Add python.exe to PATH"** ở màn hình đầu tiên.
### macOS (cần Homebrew: brew.sh)
```bash
brew install python node ffmpeg
```
### Linux (Debian/Ubuntu)
```bash
sudo apt update
sudo apt install -y python3 python3-pip ffmpeg
```
Node.js: cần bản 18 trở lên. Bản trong `apt` thường cũ, nên cài bằng `nvm` hoặc theo hướng dẫn trên nodejs.org.

### Thư viện Python (mọi hệ điều hành)
```bash
python -m pip install numpy opencv-python-headless==4.10.0.84 faster-whisper edge-tts
# resemblyzer (tuỳ chọn): python -m pip install webrtcvad-wheels librosa && python -m pip install --no-deps resemblyzer
```
- Dùng đúng bản `opencv-python-headless==4.10.0.84`: bản 5.x không kèm mô hình dò mặt mà `kiem_chu_mat.py` cần.
- `faster-whisper` tự tải mô hình ở **lần chạy đầu** (cần mạng; khoảng 0,5 GB cho bản `small`, khoảng 1,6 GB cho bản `large-v3-turbo`; con số tra tại thời điểm viết, kiểm lại khi cài).
- `edge-tts` để tạo giọng đọc miễn phí. Gặp lỗi 403 thì chạy `python -m pip install -U edge-tts`.
- Một số máy dùng `python3` và `pip3` thay vì `python` và `pip`; Windows có thể dùng `py`.

### Bộ dựng Remotion (mức C)
Bộ dựng nằm trong `remotion-kit/kit/`. Làm theo hướng dẫn trong `remotion-kit/README-REMOTION.md`:
1. Sao chép thư mục `kit` ra thư mục dự án của bạn (đừng chạy ngay trong thư mục skill).
2. Trong thư mục đã sao chép chạy `npm install` (tải vài trăm MB thư viện).
3. Lần render đầu, Remotion tự tải trình duyệt không giao diện để vẽ hình (cần mạng); phông chữ đẹp tải từ Google Fonts nên cần mạng, hoặc dùng phông của bạn.

### Tùy chọn (chỉ cài khi cần; `kiem_moi_truong.py` liệt kê hết)
| Thứ | Dùng khi | Cài |
|---|---|---|
| Pillow, scipy | vẽ sticker/chữ bằng ảnh, tìm nhịp nhạc | `python -m pip install pillow scipy` |
| Playwright (Python) | agent tự điều khiển trình duyệt (cách nên dùng, xem mục 4) | `python -m pip install playwright` |
| rembg | tách người khỏi nền (dạng thẻ xoay, người đứng trên đồ họa) | `python -m pip install rembg` (tải mô hình ở lần chạy đầu) |
| yt-dlp | tải video mẫu từ đường dẫn, **chỉ khi bạn có quyền dùng video đó** | `python -m pip install yt-dlp` |
| resemblyzer + torch | so giọng giữa các clip (nặng, thường không cần) | `python -m pip install webrtcvad-wheels librosa torch` rồi `python -m pip install --no-deps resemblyzer` (gói `webrtcvad` gốc đòi trình biên dịch C) |
| bộ lọc `rubberband` của ffmpeg | đổi cao độ giữ nguyên độ dài khi chỉnh giọng lồng | có sẵn trong bản ffmpeg "full" (Gyan.FFmpeg, Homebrew) |
| Dịch vụ giọng trả phí (ví dụ ElevenLabs) | giọng chất lượng cao, đúng vùng miền, giọng của chính bạn | tự đăng ký; xem `references/12-long-giong-ngoai.md` |
| Skill/công cụ làm văn tự nhiên (humanizer) | rà lời thoại cho giống người nói | nếu agent của bạn có thì dùng |

### Dung lượng và máy
Chừa ít nhất khoảng 5 GB ổ đĩa trống cho mô hình và tệp trung gian. Máy không có card đồ họa vẫn chạy được (chép lời chậm hơn). Video 1 phút thường tạo ra vài trăm MB tệp tạm.

## 4. Tài khoản và công cụ tạo ảnh/video
Autovideo không kèm công cụ tạo hình. Bạn cần ít nhất **một** trong các công cụ sau (có hồ sơ trong `tools/`), dùng tài khoản của chính bạn:
- Flow (Google), Kling, Seedance, Higgsfield cho video; công cụ ảnh như Nano Banana, GPT Image, Midjourney, FLUX, Seedream (xem `tools/cong-cu-anh.md`).
- Nên có **trình duyệt Chrome hoặc Edge** đã đăng nhập sẵn các công cụ đó để agent điều khiển. **Bạn tự đăng nhập**; agent không nhập mật khẩu hay thông tin thanh toán.
- **Agent điều khiển trình duyệt bằng cách nào?** Bằng công cụ trình duyệt sẵn có của agent (ví dụ tiện ích Claude in Chrome), trên phiên bạn đã tự đăng nhập. Công cụ nào chặn thao tác tự động thì agent giao "gói sản xuất" để bạn tự bấm rồi thả clip về.
- Một số công cụ cho điều khiển bằng **API/MCP/CLI**: cách này ổn định hơn trình duyệt. Khóa API tự đặt vào biến môi trường của bạn, không dán vào cuộc trò chuyện.
- Giọng đọc ngoài (tùy chọn): `edge-tts` miễn phí đã đủ để thử. Dịch vụ giọng trả phí (như ElevenLabs) chỉ cần khi muốn giọng chất lượng cao hoặc giọng của chính bạn.
- **Gemini API key (nên có khi làm từ video mẫu):** cho agent "xem" video mẫu, hiểu cả hình và tiếng (`scripts/xem_video_gemini.py`). Lấy khóa miễn phí: vào Google AI Studio, đăng nhập tài khoản Google, tạo API key. **Đặt vào biến môi trường, đừng dán vào chat:**
  - Windows (PowerShell): `setx GEMINI_API_KEY "khóa-của-bạn"`, rồi mở lại cửa sổ lệnh và ứng dụng agent.
  - macOS/Linux: thêm dòng `export GEMINI_API_KEY="khóa-của-bạn"` vào `~/.zshrc` hoặc `~/.bashrc`.
  - Kiểm khóa: `python "<thư mục skill>/scripts/xem_video_gemini.py" --liet-ke-mo-hinh` (in các model khóa của bạn dùng được).
  - Khóa miễn phí có giới hạn lượt và hay báo quá tải; mức giới hạn đổi theo thời gian (xem trong AI Studio). Video được **tải lên Google** để phân tích rồi tự xóa: chỉ dùng khi chủ video đồng ý. Gemini có thể đếm sai số cú cắt hoặc báo có nhạc nền khi không có, nên luôn đối chiếu bằng số đo của máy.
  - Agent đã có khả năng xem video sẵn thì không cần khóa này. Không có cả hai thì phân tích mẫu bằng số đo của máy (kém phần hiểu nội dung).
- Agent chạy trong môi trường **chặn mạng** (một số chế độ của Codex hay công cụ sandbox khác) cần được cho phép mạng để cài thư viện, tạo giọng và dùng công cụ tạo hình.

## 5. Kiểm lại sau khi cài
Nói với agent: "Kiểm máy giúp tôi". Hoặc tự chạy (thay `<thư mục skill>` bằng đường dẫn thật tới thư mục `autovideo`):
```bash
python "<thư mục skill>/scripts/kiem_moi_truong.py"
```
Kết quả liệt kê từng thứ: `[ OK ]` là đủ, `[THIẾU]` là bắt buộc phải cài, `[chưa có]` nghĩa là chưa cài: mức A không cần; **mức B cần opencv và faster-whisper; mức C cần thêm Node.js**; edge-tts chỉ cần khi tạo giọng đọc; libvpx (đọc lớp chữ dạng webm) và ổ đĩa là để đủ chỗ và ghép được các dạng lớp chữ. Bản kiểm cũng liệt kê ffprobe và các bộ lọc/bộ mã hóa của ffmpeg: đó là phần đi kèm ffmpeg đầy đủ. Dòng cuối cho biết máy đã đủ đồ nghề cho toàn bộ script chưa.

## 6. Gặp lỗi
| Triệu chứng | Nguyên nhân thường gặp | Cách xử lý |
|---|---|---|
| `python` hoặc `node` hoặc `ffmpeg` "is not recognized / command not found" ngay sau khi cài | Chưa mở lại cửa sổ lệnh/ứng dụng agent; chưa vào PATH | Đóng hẳn rồi mở lại; Windows: cài Python tick "Add to PATH" |
| `pip install` báo `externally-managed-environment` (Linux/macOS mới, chưa thử trên máy dự án) | Hệ điều hành không cho cài vào Python hệ thống | Tạo môi trường riêng: `python3 -m venv ~/autovideo-env`, cài bằng `~/autovideo-env/bin/python -m pip install ...` và chạy script bằng `~/autovideo-env/bin/python`; hoặc dùng `pipx` |
| `pip` không có | Dùng sai tên lệnh | Gõ `python -m pip ...` (hoặc `py -m pip ...`, `python3 -m pip ...`) |
| Kiểm máy báo opencv không nạp được mô hình Haar | Cài nhầm bản opencv 5.x | `python -m pip install opencv-python-headless==4.10.0.84` |
| Tạo giọng báo lỗi 403 | Bản `edge-tts` cũ | `python -m pip install -U edge-tts` |
| `faster-whisper` lần đầu chạy rất lâu hoặc báo lỗi tải | Đang tải mô hình, hoặc không có mạng | Chờ; kiểm mạng; dùng mô hình `small` cho nhẹ |
| `npm install` lỗi quyền/mạng | Máy chặn mạng, hoặc cài trong thư mục chỉ đọc | Chạy trong thư mục dự án của bạn; kiểm mạng/proxy |
| Remotion render báo thiếu trình duyệt | Lần đầu chưa tải xong | Chạy lại khi có mạng |
| Hết dung lượng | Tệp trung gian lớn | Dọn thư mục tạm, chừa 5 GB trở lên |
Chi tiết cài đặt kỹ hơn cho từng hệ điều hành (nhất là macOS/Linux): `remotion-kit/references/setup.md`.
