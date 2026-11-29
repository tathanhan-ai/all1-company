# Danh mục skill của vai Sản xuất video

Vai này biến bộ file dựng của Media thành file thật trên máy của chủ: giọng đọc, phụ đề khớp giọng, hình đúng cỡ, video dọc 1080 × 1920. Bật khi công ty muốn tự dựng video khung cố định thay vì nhờ người thao tác dựng tay. Đây là vai duy nhất có quyền chạy lệnh; cần chủ, hoặc một người rành máy do chủ chỉ định, tự cài phần mềm trước và xem video sau.

Toàn bộ đường dựng dưới đây viết theo tài liệu của các dự án nguồn mở, chưa được ALL1 chạy thử, phải dựng thử một video trên máy yếu nhất trước khi cam kết với khách.

## Cần chuẩn bị trước khi bật

Cài bằng lệnh `/all1-company:cai-dat`: mức 2 cộng phần `zerotts` và `node` (Đường 1), hoặc mức 2 cộng `zerotts` (Đường 2). Chủ đồng ý một lần, máy tự cài. Vai này chỉ kiểm và báo thiếu gì, không tự cài.

Đường 1, HyperFrames dựng hình, ZeroTTS đọc lời:

| Phần mềm | Giấy phép | Dung lượng tải | Ghi chú |
|---|---|---|---|
| Node.js 22 trở lên | MIT, chủ kiểm lại ở trang chính thức | chưa có dữ liệu, xem trang tải chính thức | Kèm `npm` và `npx` |
| FFmpeg, có `ffmpeg` và `ffprobe` trên PATH | LGPL hoặc GPL tuỳ bản dựng, chủ kiểm lại; chỉ dùng như phần mềm cài riêng | chưa có dữ liệu, xem trang tải chính thức | Mở cửa sổ lệnh mới, gõ `ffmpeg -version` phải ra số phiên bản |
| Python 3.9 trở lên | PSF License, chủ kiểm lại | chưa có dữ liệu, xem trang tải chính thức | |
| ZeroTTS: `pip install zerotts` | MIT cho mã và trọng số; bộ giải mã âm thanh đi kèm Apache-2.0 | Khoảng 900 MB trọng số, tải ở lần đọc đầu | Chỉ dùng 8 giọng mẫu. Nguồn gốc giọng mẫu dự án không nêu. Bản đang ghi "Beta" |
| HyperFrames CLI, ghim một phiên bản: `npm install -g hyperframes@<phiên bản>` | Apache-2.0 | chưa có dữ liệu | Tên gói suy từ lệnh `npx hyperframes` trong tài liệu dự án, chưa chạy thử. Không để tự lấy bản mới nhất |
| Chrome không đầu: `npx hyperframes browser ensure` | Theo điều khoản của Chrome, chưa đọc | chưa có dữ liệu; mỗi luồng dựng dùng khoảng 256 MB RAM | Công cụ tự tải, chủ chạy lệnh này một lần |
| Tắt telemetry: `npx hyperframes telemetry disable` | | | Công cụ bật sẵn việc gửi số liệu dùng. Chủ chạy một lần; vai chạy lại trước mỗi lần dựng |

Đường 2, FFmpeg thuần, ZeroTTS đọc lời: chỉ cần ba dòng FFmpeg, Python, ZeroTTS của bảng trên. Không Node, không trình duyệt. Hình thức đơn giản hơn, không có lệnh tự bắt lỗi chữ tràn khung.

Việc khác phải xong trước:

- `brain/wiki/bo-nhan-dien.md` ghi `ĐÃ DUYỆT`; mục "File nguồn" có đường dẫn file phông đủ dấu tiếng Việt của hai phông ở mục 3.
- Mục 3 của `brain/wiki/kenh-tai-nguyen.md`: dòng "Giọng đọc" ghi tên một giọng mẫu của ZeroTTS và "có" ở cột "Được dùng thương mại"; dòng "Ảnh và video gốc" ghi thư mục ảnh thật. Nhờ `social` ghi thêm ở cột "Ghi chú" của dòng "Giọng đọc": đường dựng 1 hay 2, phiên bản HyperFrames đã ghim.
- Chủ biết: mỗi lệnh vai này chạy, app sẽ hỏi xin phép chủ một lần, trừ khi chủ tự thêm quy tắc cho phép vào cài đặt. Plugin không tự thêm quy tắc nào. Nên bấm cho phép từng lệnh trong vài video đầu.
- Muốn dùng giọng trả phí Gemini TTS: chủ tự đặt khoá vào biến môi trường `GEMINI_API_KEY`, không dán vào chat hay file; bật vai `tech` để soạn hướng dẫn gọi dịch vụ; mỗi phiếu có lời duyệt kèm số tiền. Lời đọc khi đó được gửi ra dịch vụ của Google.
- Không đưa cho vai này mẫu giọng của bất kỳ ai. Vai không nhân bản giọng.

## doc-loi-tieng-viet

- **Dùng khi:** `loi-doc.txt` của một video đã có lời duyệt, cần giọng đọc thật và phụ đề theo mốc giờ của giọng.
- **Đầu vào:** `loi-doc.txt`, `phu-de.srt`, `huong-dan-dung.md` của phiếu `video-mot-khung-hinh`; dòng "Giọng đọc" ở mục 3 của `brain/wiki/kenh-tai-nguyen.md`.
- **Đầu ra:** trong `brain/thanh-pham/<mã việc>/`: `giong/cau-NN.wav`, `loi-doc.wav`, `thoi-luong.json`, `phu-de-khop.srt`, `lenh-da-chay.md`.
- **Các bước chính:**
  - Kiểm máy; đọc lời trợ giúp của bản ZeroTTS đang cài để biết cách gọi.
  - Đọc từng câu từ file UTF-8 ra WAV, một giọng cho cả video.
  - Đo thời lượng từng câu bằng ffprobe, nối với khoảng lặng 0,3 giây.
  - Viết lại mốc giờ phụ đề theo giọng thật, giữ nguyên chữ.
  - Tổng lệch số giây của kịch bản quá 3 giây: trả về, không cắt lời.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Số file WAV bằng số dòng lời; đủ 3 file tổng | Đúng đề |
  | Chữ trong `phu-de-khop.srt` trùng từng ký tự với `phu-de.srt` | Đúng dữ kiện |
  | Mốc giờ nối nhau, mốc cuối khớp thời lượng `loi-doc.wav` | Dùng được ngay |
  | Một giọng, trùng dòng "Giọng đọc" của trang kênh và tài nguyên | Đúng thương hiệu |
  | Không lệnh cài, không khoá truy cập trong file; dịch vụ trả phí có lời duyệt kèm số tiền | Đúng quyền hạn |

- **Luật cứng:**
  - Không cắt, không tăng tốc, không đổi chữ của lời đã duyệt.
  - Không nhân bản giọng. Không truyền câu có dấu qua dòng lệnh.
  - Lệnh không khớp bản đang cài: `KẸT`, không đoán.
- **Nguồn phỏng theo:** `any2video`, chanktb/any2video, MIT; tài liệu ZeroTTS, zeroweight-ai/ZeroTTS, MIT.

## chuan-bi-hinh

- **Dùng khi:** `prompt-hinh.md` mới có mô tả hoặc đường dẫn ảnh gốc, cần file hình đúng cỡ ô hình.
- **Đầu vào:** `prompt-hinh.md` của phiếu `video-mot-khung-hinh`; mục 2, 4, 6 của `brain/wiki/bo-nhan-dien.md`; dòng "Ảnh và video gốc" ở mục 3 của `brain/wiki/kenh-tai-nguyen.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/hinh/hinh-N.png` hoặc `.svg`, 3 đến 5 file; `nguon-hinh.md`; `lenh-da-chay.md`.
- **Các bước chính:**
  - Theo thứ tự: ảnh thật của thương hiệu; hình vẽ bằng SVG hoặc CSS; hình từ dịch vụ trả phí do người thao tác tạo sau khi chủ duyệt kèm số tiền.
  - Mở từng ảnh để nhìn: bỏ ảnh có mặt người chưa có văn bản cho phép, có logo bên khác, có chữ.
  - Cắt và đổi cỡ bằng ffmpeg, đo lại bằng ffprobe.
  - Ghi `nguon-hinh.md`: nguồn, giấy phép, ai cho phép.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có 3 đến 5 hình, khoảng giây trùng `prompt-hinh.md` | Đúng đề |
  | Mỗi PNG đúng kích thước ô hình theo ffprobe | Dùng được ngay |
  | Ảnh thật thuộc dòng tài nguyên ghi "có" | Đúng dữ kiện |
  | Hình vẽ chỉ dùng màu của bộ nhận diện; không chữ, không logo bên khác | Đúng thương hiệu |
  | Hình có mặt người kèm văn bản cho phép; hình trả phí kèm lời duyệt và số tiền | Đúng quyền hạn |

- **Luật cứng:**
  - Không tải hình từ mạng, không lấy khung hình từ video của người khác.
  - Vai không tự gọi dịch vụ tạo ảnh.
  - Không sửa, không ghi đè ảnh gốc.
- **Nguồn phỏng theo:** scenario-labs/skills, MIT; cclank/lanshu-create-ai-presenter-video, MIT. Chỉ lấy ý báo giá trước và xác nhận quyền hình.

## dung-video-khung-doc

- **Dùng khi:** đã có giọng, phụ đề khớp, hình và hướng dẫn dựng; cần file MP4.
- **Đầu vào:** `huong-dan-dung.md`; thành phẩm của hai phiếu `doc-loi-tieng-viet` và `chuan-bi-hinh`; file phông ở mục "File nguồn" của `brain/wiki/bo-nhan-dien.md`.
- **Đầu ra:** trong `brain/thanh-pham/<mã việc>/`: `du-an/`, `nhap.mp4`, `final.mp4`, `khung/`, `nghiem-thu.md`, `lenh-da-chay.md`.
- **Các bước chính:**
  - Kiểm máy, tắt telemetry.
  - Đối chiếu khung với vùng an toàn chữ; chỗ trái thì ghi đề xuất gửi `media`, vẫn dựng đúng khung đã duyệt.
  - Đường 1: tạo dự án, viết `index.html` theo khung, `lint`, `check`, `snapshot`, `render` bản nháp rồi bản cuối.
  - Đường 2: phụ đề ASS, một lệnh ffmpeg ghép nền, hình, chữ, thanh tiến trình, tiếng.
  - Nghiệm thu bằng ffprobe, trích khung để nhìn dấu tiếng Việt, đo độ to.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có `nhap.mp4`, `final.mp4`, `nghiem-thu.md`, `du-an/` | Đúng đề |
  | 1080 × 1920, có tiếng, dài bằng giọng cộng tối đa 1 giây | Dùng được ngay |
  | Chữ ở các khung đã trích trùng phụ đề, đủ dấu | Đúng dữ kiện |
  | Vùng, màu, phông trùng `huong-dan-dung.md`; không tự dời vùng | Đúng thương hiệu |
  | Không lệnh `share`, `publish`, lệnh cài; phiếu dừng ở `CHỜ CHẤM` | Đúng quyền hạn |

- **Luật cứng:**
  - Không đổi bộ nhận diện. Không 3D, không WebGL.
  - Không đưa file lên mạng, không đăng nhập, không nạp skill đi kèm công cụ.
  - Đăng video là việc khác, qua cổng duyệt.
- **Nguồn phỏng theo:** `any2video`, chanktb/any2video, MIT; tài liệu `hyperframes`, heygen-com/hyperframes, Apache-2.0. Không chép câu chữ từ tài liệu của lemomo-ai/lemo-opuscar (CC BY-NC) hay mã của OpenMontageInc/OpenMontage (AGPL-3.0).

## Thứ tự huấn luyện

1. `doc-loi-tieng-viet`: giọng là đồng hồ của cả video, và kiểm được bằng số đo.
2. `chuan-bi-hinh`: luyện bằng ảnh thật của thương hiệu trước, hình vẽ sau.
3. `dung-video-khung-doc`: chỉ luyện khi hai loại việc trên đã có bài đạt. Video đầu dựng bằng Đường 2 để biết máy chạy được, rồi mới thử Đường 1.
