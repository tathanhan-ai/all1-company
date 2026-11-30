# Autovideo: giới thiệu

## Autovideo là gì
Một "đạo diễn" làm video AI nằm trong agent của bạn (Claude Code, Codex, Antigravity). Bạn nói muốn video gì hoặc đưa một video mẫu. Autovideo phân tích, viết kịch bản, lập kế hoạch và chi phí, viết câu mô tả (prompt) cho công cụ tạo ảnh/video (Flow, Kling, Seedance, Higgsfield…), điều khiển công cụ đó để tạo ảnh và clip, rồi dựng thành video hoàn chỉnh bằng Remotion và ffmpeg.
- **Làm được nhiều dạng:** có sẵn 15 công thức (xem `formats/MUC-LUC.md`); dạng chưa có thì học từ video mẫu.
- **Luôn hỏi trước khi tốn credit:** dừng ở 4 cổng (chốt hướng, duyệt lời và chi phí, xem cảnh thử, nhận xét video). Bạn chưa nói "OK làm" thì chưa tốn đồng nào.
- **Không làm thay bạn:** đăng nhập, thanh toán, bấm đồng ý điều khoản, đăng video, lách bộ lọc của công cụ.
- **Theo gu của bạn:** nói "từ nay luôn…" là nó lưu phong cách, nhân vật, luật riêng cho lần sau.

## Công cụ cần có và cần cài

**Dùng trong gói ALL1:** gõ `/all1-company:cai-dat`, chọn mức 2 hoặc 3, nhắn "có". Agent tự cài Python 3.12, ffmpeg, Node.js và thư viện bên dưới, không cần winget hay quyền quản trị, không phải mở lại app. Cột "Cài / lấy ở đâu" chỉ để tra khi dùng Autovideo ngoài gói ALL1.

| Cần | Để làm gì | Cài / lấy ở đâu |
|---|---|---|
| **Agent** (Claude Code, Codex hoặc Antigravity) | Chạy Autovideo | Cài theo trang chính thức của hãng |
| **Tài khoản công cụ tạo ảnh/video** (Flow, Kling, Seedance, Higgsfield…) | Tạo ảnh và clip | Tự đăng ký và đăng nhập trên trình duyệt (Chrome/Edge) |
| **Cách agent điều khiển trình duyệt** | Tự thao tác trên công cụ tạo ảnh/video | **Nên dùng:** Playwright (`python -m pip install playwright`) + Chrome đã cài: agent mở Chrome riêng, bạn đăng nhập một lần, sau đó chạy ngầm, không cần extension (dùng được cả với Codex). Không có thì agent giao "gói sản xuất" cho bạn tự bấm |
| **Gemini API key** (miễn phí, **cần có khi làm theo video mẫu**) | Agent tự cho Gemini xem mẫu ngay khi nhận, hiểu cả hình và tiếng, ra bảng chi tiết theo giây | Tạo ở Google AI Studio, đặt vào biến môi trường `GEMINI_API_KEY` (đừng dán vào chat). Khóa miễn phí giới hạn lượt; video được tải lên Google |
| **Python** | Đo video mẫu, chép lời, kiểm clip | Windows: `winget install Python.Python.3.12` · macOS: `brew install python` |
| **ffmpeg** | Cắt, nối, xử lý âm thanh | Windows: `winget install Gyan.FFmpeg` · macOS: `brew install ffmpeg` · Linux: `sudo apt install ffmpeg` |
| **Node.js** | Dựng chữ, phụ đề, hoạt hình (Remotion) | Windows: `winget install OpenJS.NodeJS.LTS` · macOS: `brew install node` |
| **Thư viện Python** | Chép lời, kiểm chữ có che mặt không, giọng đọc miễn phí | `python -m pip install numpy opencv-python-headless==4.10.0.84 faster-whisper edge-tts` |

- Tùy chọn khi cần: dịch vụ giọng trả phí (ElevenLabs…), Pillow, rembg (tách người khỏi nền), yt-dlp (tải mẫu, chỉ khi bạn có quyền), skill làm văn tự nhiên (humanizer): xem `CAI-DAT.md`.
- Cài tay xong thì **đóng và mở lại** cửa sổ lệnh và agent (cài qua `/all1-company:cai-dat` thì không cần). Chỉ lập kế hoạch và viết prompt thì không cần Python, ffmpeg, Node.js.
- Không muốn dùng Gemini thì agent phân tích mẫu bằng số đo của máy (kém phần hiểu nội dung).
- Nói với agent **"Kiểm máy giúp tôi"** để biết thiếu gì. Lệnh đầy đủ cho từng hệ điều hành, cách lấy và đặt khóa Gemini: `CAI-DAT.md`.
