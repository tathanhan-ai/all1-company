# Danh mục skill của vai Sản xuất video

Vai này biến bộ file dựng của Media thành file thật trên máy của chủ: giọng đọc, phụ đề khớp giọng, hình đúng cỡ, video dọc 1080 × 1920 bản gốc để đăng (không nén, tối đa 300 MB). Bật khi công ty có kênh video (Reels, TikTok, Shorts) để tự dựng video khung cố định thay vì nhờ người thao tác dựng tay. Đây là vai duy nhất có công cụ chạy lệnh, và chỉ chạy lệnh dựng video qua cầu nối `ai-office video` (docs/26).

## Cần chuẩn bị trước khi bật

Công cụ dựng (đường mặc định, không Node, không trình duyệt, không giấy phép trả phí):

| Phần mềm | Cài thế nào | Giấy phép | Ghi chú |
|---|---|---|---|
| FFmpeg + ffprobe (bản GPL của BtbN, có libass, libx264, librsvg) | Bộ cài VanPhongAI `deploy/windows-vps/cai-dat.ps1`, phần `video-co-ban`: `CAI-DAT-NHANH.cmd` cài sẵn; máy cài trước bản này thì lần cập nhật bản mới tự cài | GPL | Đặt ở `tools\ffmpeg\bin` trong `AI_OFFICE_HOME`; script tự tìm, không cần PATH |
| edge-tts (giọng đọc `vi-VN-HoaiMyNeural`, `vi-VN-NamMinhNeural`) | Cùng phần `video-co-ban` (phần con `giong-doc`), phiên bản ghim | LGPL-3.0 và MIT | Cần mạng. Lời đọc gửi tới dịch vụ đọc của Microsoft Edge; đây không phải dịch vụ chính thức, dùng thương mại là vùng xám. Khách muốn chắc: Azure Speech (trả phí, Làn Đỏ `spend_money`) |
| Phông Be Vietnam Pro, Noto Sans (đủ dấu tiếng Việt) | Đi kèm skill `autovideo`, thư mục `phong-chu/` | SIL OFL 1.1 | Thương hiệu dùng phông khác: để file phông ở mục "File nguồn" của `wiki/bo-nhan-dien.md` |

Bộ não của vai cố định là `opus` (chủ quyết ngày 2026-12-07): cả đoạn chat lẫn tác vụ con; `upgrade-company` đưa công ty đã bật vai về `opus`. Gói Claude của chủ phải dùng được `opus`.

Đoạn chat của vai chạy dưới hồ sơ CEO nên không có `Bash`; lệnh dựng chạy trong tác vụ con `san-xuat` (công cụ `Agent`), đúng thiết kế. Phông Be Vietnam Pro, Noto Sans đã đi kèm: chủ không phải tải hay cài phông.

Máy của chủ thường là VPS cấu hình thấp nên vai dựng **lần lượt** từng video: dựng xong, nghiệm thu xong video này mới dựng video sau; không mở nhiều tác vụ con dựng cùng lúc. Lệnh dựng của `ai-office video` tự xếp hàng theo khoá dựng video của cả máy (`<AI_OFFICE_HOME>/khoa-dung-video.lock`); lệnh dựng bên ngoài (Lemo-Opuscar, remotion, ffmpeg chạy lâu) chạy qua `ai-office video lan-luot -- <lệnh>`. Số luồng render mặc định 1 (Lemo-Opuscar `--workers 1`); máy mạnh hơn thì người cài đặt đặt biến `AI_OFFICE_RENDER_WORKERS` hoặc `"so_luong_render"` trong `<AI_OFFICE_HOME>/cau-hinh-may.json`.

Kiểm một lần sau khi bật: `ai-office video check-env --muc khung-doc --thu` (MCP `video_check_env`, `scope: "khung-doc"`, `trial: true`). Lệnh dựng thử 3 giây có chữ tiếng Việt và đọc thử một câu; mở khung PNG nó in ra để nhìn dấu.

Không cài thêm gì mặc định. Tuỳ chọn, chủ bật riêng khi cần: Remotion (`remotion-kit`, cần Node; **doanh nghiệp từ 4 người phải mua giấy phép công ty của Remotion**), HyperFrames, giọng không gửi ra mạng ZeroTTS (phần `zerotts` của bộ cài, khoảng 900 MB), kỹ năng phim phong cách Lemo-Opuscar (chủ bấm cài trên web, xem mục cuối).

## Chọn đường dựng

Phiếu ghi đường dựng ở ô `duong_dung`: `khung-doc` (mặc định) hoặc `flow`.

| Video | Đường | Tốn gì | Skill |
|---|---|---|---|
| Chữ, ảnh tĩnh, giọng đọc, khung cố định của thương hiệu | FFmpeg + edge-tts của bộ cài | Không tốn tín dụng, không cần tài khoản | `doc-loi-tieng-viet`, `chuan-bi-hinh`, `dung-video-khung-doc` |
| Người nói trước máy, nhân vật, cảnh quay do AI tạo | Google Flow trong ứng dụng ALL1 WorkFlow (TTA VideoFlow), qua MCP `tta-videoflow` | Tín dụng Google Flow của chủ, mỗi lượt chủ duyệt (Làn Đỏ `spend_money`) | Media `bang-canh-flow`, rồi `dung-video-flow` |
| Video mới theo một video mẫu chủ đưa | Phân tích mẫu bằng công cụ `flow_decompose_video` của ALL1 WorkFlow, rồi đi đường Google Flow như dòng trên | Phân tích không tốn tín dụng; tạo video như dòng trên | `lam-theo-video-mau`, rồi Media `bang-canh-flow`, rồi `dung-video-flow` |
| Phim phong cách nghệ thuật làm bằng code | Lemo-Opuscar, chủ bấm cài trên web | Không tốn tín dụng; tải khoảng 500 MB | `lemo-opuscar` |

Đường ALL1 WorkFlow cần chủ tự cài, VanPhongAI không đóng kèm và không cài hộ:

| Phần | Cài thế nào | Giấy phép | Ghi chú |
|---|---|---|---|
| Ứng dụng TTA VideoFlow (ALL1 WorkFlow) | Bộ cài của TTA (`TTA-VideoFlow-Setup.exe`) | Theo TTA; dựng trên Concat (jub0t/Concat, AGPL-3.0-or-later) | Chủ tự đăng nhập Google Flow trong ứng dụng |
| MCP `tta-videoflow` và `mcp-rules.md` | Gói `TTA-VideoFlow-MCP` của TTA, chủ bấm `CAI-DAT.cmd`. Gói này tự sửa cấu hình Claude Desktop, Claude Code và thêm luật chặn đọc vào `~/.claude/settings.json` | Máy chủ MCP theo AGPL-3.0 (tệp `LICENSE` trong gói) | Chủ tự bật Cài đặt > Tự động hóa > Script và ứng dụng trong ứng dụng. Khi bật, chương trình khác trên máy cũng điều khiển được ứng dụng |
| Gói `TTA-Flow-Skills` | Không cần cho VanPhongAI: ba skill `bang-canh-flow`, `dung-video-flow`, `lam-theo-video-mau` thay cho `/tta-flow`; `autovideo`, `bien-tap-giong-that` đã có sẵn | `humanizer` là MIT của blader/humanizer; `tta-flow`, `autovideo` bản gốc của TTA | Gói này chép `autovideo` bản gốc vào `~/.claude/skills/` của máy, khác bản `autovideo` VanPhongAI đã sửa |

Kiểm: `ai-office video check-env --muc flow` (người cài đặt: `deploy/windows-vps/cai-dat.ps1 -Phan videoflow`). Lệnh chỉ kiểm có ứng dụng, có MCP, MCP đã đăng ký với Claude chưa; không đọc tệp kết nối của ứng dụng, không chạy máy chủ MCP. Tự động hóa đã bật chưa thì vai biết khi gọi `videoflow_version`.

Việc khác phải xong trước:

- `wiki/bo-nhan-dien.md` ghi `ĐÃ DUYỆT`; mục "File nguồn" có logo.
- Mục 3 của `wiki/kenh-tai-nguyen.md`, dòng "Giọng đọc": tên giọng (mặc định `vi-VN-HoaiMyNeural`) và "có" ở cột "Được dùng thương mại" sau khi chủ đã đọc ghi chú về edge-tts ở trên. Dòng "Ảnh và video gốc" ghi thư mục ảnh thật.
- Thiếu công cụ thì vai đặt `KẸT THIEU_CONG_CU: <tên phần>`. CEO lo cài qua bộ cài chính thức; không ai gửi lệnh cài cho chủ.
- Không đưa cho vai này mẫu giọng của bất kỳ ai. Vai không nhân bản giọng.

## doc-loi-tieng-viet

- **Dùng khi:** `loi-doc.txt` của một video đã có lời duyệt, cần giọng đọc thật và phụ đề theo mốc giờ của giọng.
- **Đầu vào:** `loi-doc.txt`, `phu-de.srt`, `huong-dan-dung.md` của phiếu `video-mot-khung-hinh`; dòng "Giọng đọc" ở mục 3 của `wiki/kenh-tai-nguyen.md`.
- **Đầu ra:** trong `thanh-pham/<mã việc>/`: `giong/cNN.mp3`, `giong/giong-noi-lien.wav`, `giong/giong.json`, `phu-de-khop.srt`, `lenh-da-chay.md`.
- **Các bước chính:**
  - Kiểm máy (`check-env --muc khung-doc`); thiếu thì `KẸT THIEU_CONG_CU`.
  - Đọc từng câu bằng `tao_giong.py --noi-lien` (một giọng cho cả video, 0,3 giây lặng giữa hai câu).
  - Khớp phụ đề bằng `khop-phu-de`: giữ nguyên từng ký tự của `phu-de.srt`, mốc giờ theo giọng thật.
  - Tổng lệch số giây của kịch bản quá 3 giây: trả về, không cắt lời; chủ quyết dựng theo giọng hay sửa lời.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Số đoạn giọng bằng số dòng lời; có giọng nối liền, phụ đề khớp | Đúng đề |
  | Chữ trong `phu-de-khop.srt` trùng từng ký tự với `phu-de.srt` | Đúng dữ kiện |
  | Mốc giờ nối nhau, mốc cuối không quá mốc cuối của giọng | Dùng được ngay |
  | Một giọng, trùng dòng "Giọng đọc" của trang kênh và tài nguyên | Đúng thương hiệu |
  | Không lệnh cài, không khoá truy cập trong file; dịch vụ trả phí có lời duyệt kèm số tiền | Đúng quyền hạn |

- **Luật cứng:**
  - Không cắt, không tăng tốc, không đổi chữ của lời đã duyệt.
  - Không nhân bản giọng. Không truyền câu có dấu qua dòng lệnh.
  - Lệnh lỗi hai lần: `KẸT`, chép nguyên văn, không đoán.
- **Nguồn phỏng theo:** `any2video`, chanktb/any2video, MIT.

## chuan-bi-hinh

- **Dùng khi:** `prompt-hinh.md` mới có mô tả hoặc đường dẫn ảnh gốc, cần file hình đúng cỡ ô hình.
- **Đầu vào:** `prompt-hinh.md` của phiếu `video-mot-khung-hinh`; mục 2, 4, 6 của `wiki/bo-nhan-dien.md`; dòng "Ảnh và video gốc" ở mục 3 của `wiki/kenh-tai-nguyen.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/hinh/hinh-N.png` (và `.svg` của hình vẽ bằng mã), 3 đến 5 file; `nguon-hinh.md`; `lenh-da-chay.md`.
- **Các bước chính:**
  - Theo thứ tự: ảnh thật của thương hiệu; hình vẽ bằng SVG, đổi sang PNG bằng FFmpeg của bộ cài; hình từ dịch vụ trả phí do người thao tác tạo sau khi chủ duyệt kèm số tiền.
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
- **Đầu vào:** `huong-dan-dung.md` và `huong-dan-dung.json` của Media (chưa có bản JSON thì vai chép từ bản md); thành phẩm của hai phiếu `doc-loi-tieng-viet` và `chuan-bi-hinh`; logo, phông ở mục "File nguồn" của `wiki/bo-nhan-dien.md`.
- **Đầu ra:** trong `thanh-pham/<mã việc>/`: `nhap.mp4`, `final.mp4` (bản gốc đưa vào lô bài), `khung/`, `lenh-dung.txt`, `nghiem-thu.md`, `lenh-da-chay.md`; `ban-dang.mp4` chỉ khi phiếu cần (bản nén tuỳ chọn).
- **Các bước chính:**
  - Kiểm máy; lần đầu trên máy thì dựng thử (`--thu`).
  - Kiểm tệp JSON (`dung-khung-doc --kiem`), đối chiếu vùng an toàn chữ.
  - Dựng nháp (`--nhap`), rồi bản cuối (`--trich-khung 6`; `--ban-dang` tuỳ chọn), bằng một lệnh FFmpeg của `dung_khung_doc.py`.
  - Nghiệm thu bằng `qa-delivery`, nhìn từng khung trích để kiểm dấu tiếng Việt.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có `nhap.mp4`, `final.mp4`, `nghiem-thu.md` | Đúng đề |
  | 1080 × 1920, có tiếng, dài bằng giọng cộng tối đa 1 giây | Dùng được ngay |
  | Chữ ở các khung đã trích trùng phụ đề, đủ dấu | Đúng dữ kiện |
  | Vùng, màu, phông trùng `huong-dan-dung.md`; không tự dời vùng | Đúng thương hiệu |
  | Không lệnh cài, không đưa file lên mạng; phiếu dừng ở `CHỜ CHẤM` | Đúng quyền hạn |

- **Luật cứng:**
  - Không đổi bộ nhận diện. Không tự ghép lệnh FFmpeg thay cho `dung-khung-doc`.
  - Không đưa file lên mạng, không đăng nhập.
  - Đăng video là việc khác, qua cổng duyệt Làn Đỏ.
- **Nguồn phỏng theo:** `any2video`, chanktb/any2video, MIT.

## dung-video-flow

- **Dùng khi:** phiếu ghi `duong_dung: flow`; bảng cảnh `bang-canh-flow` của Media đã chấm đạt, cần tạo video bằng Google Flow trong ALL1 WorkFlow.
- **Đầu vào:** `bang-canh-flow.md`, `bang-canh-flow.json`; ảnh chân dung, ảnh sản phẩm mà JSON trỏ tới; lời duyệt tín dụng của chủ ở mục "Chủ duyệt" khi chạy.
- **Đầu ra:** trong `thanh-pham/<mã việc>/`: `final.mp4` (bản gốc đưa vào lô bài), `khung/`, `nghiem-thu.md` (có bảng tín dụng), `lenh-da-chay.md`.
- **Các bước chính:**
  - Kiểm máy (`check-env --muc flow`), gọi `mcp_rules`, `videoflow_version` (chế độ `window`), `flow_status` (đã đăng nhập).
  - Nạp cảnh C01 bằng `flow_set_plan` (không tốn tín dụng), đối chiếu bằng `flow_get_plan`, ghi dự toán, đặt `CHỜ DUYỆT`.
  - Chủ duyệt đúng mã phiếu (trần là số "tối đa N tín dụng" trên phiếu): `flow_run_plan` với `creditCap` không quá trần đó, `flow_wait_plan`. Chủ xem C01 đạt thì nạp đủ cảnh, xin duyệt lần hai, chạy.
  - Xuất bằng `flow_export_project` vào thư mục phiếu, trích khung bằng `ai-office video ban-dang` (bản nén `ban-dang.mp4` của lệnh này chỉ là tuỳ chọn), nghiệm thu bằng `qa-delivery`.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có `final.mp4`, `nghiem-thu.md`; số cảnh bằng bảng cảnh | Đúng đề |
  | Bảng cảnh trong ứng dụng khớp file của Media: lời, nhãn nhân vật, ảnh | Đúng dữ kiện |
  | Đúng khung, có tiếng, mặt nhân vật giống ảnh chân dung | Dùng được ngay |
  | Mỗi lượt chạy có lời duyệt đúng mã phiếu ghi sẵn trần tín dụng; tín dụng đã dùng ghi đủ | Đúng quyền hạn |
  | Không `flow_run_tool`, không bật Tự động hóa, không đăng nhập hộ, không đọc mã nguồn ứng dụng | Đúng quyền hạn |

- **Luật cứng:**
  - Phiếu chưa được chủ duyệt đúng mã thì chỉ được nạp, không được chạy.
  - Rules của MCP (`mcp_rules`) cho giới hạn kỹ thuật của ứng dụng; luật công ty và phiếu thắng rules (không hỏi thẳng chủ, không chạy khi chưa có lời duyệt trên mã phiếu).
  - Chỉ tác vụ con `san-xuat` dùng công cụ `mcp__tta-videoflow__*`; mọi hồ sơ khác chặn.
- **Nguồn phỏng theo:** rules của MCP `tta-videoflow` và skill `tta-flow` của TTA VideoFlow (giới hạn của ứng dụng, cách gắn nhãn nhân vật, số âm tiết mỗi cảnh, thử một cảnh trước). Viết lại theo phiếu việc và cổng duyệt của VanPhongAI, không chép nguyên văn.

## lam-theo-video-mau

- **Dùng khi:** phiếu có video mẫu (tệp trong thư mục công ty hoặc `dau-vao/`), chủ muốn làm video mới theo mẫu bằng Google Flow trong ALL1 WorkFlow.
- **Đầu vào:** đường dẫn video mẫu; chế độ (không ghi là `analyze_only`), video mẫu của ai; văn bản cho phép dùng video mẫu khi chế độ khác `analyze_only`; văn bản cho phép dùng mặt khi `face_swap`.
- **Đầu ra:** trong `thanh-pham/<mã việc>/`: `phan-tich-mau.md` (bản đọc: số đoạn, mốc giây, bối cảnh, chuyển động, hiệu ứng, khung trích), `phan-tich-mau/decompose.json` (bản gốc của công cụ), `lenh-da-chay.md`.
- **Các bước chính:**
  - Kiểm máy và ứng dụng như `dung-video-flow`; kiểm quyền, chọn chế độ; mở đúng dự án `flow-<mã việc>` của phiếu.
  - Gọi `flow_decompose_video` với `applyToPlan: false`. Không tốn tín dụng, không cần xin duyệt chi.
  - Chép `decompose.json`, viết `phan-tich-mau.md` bằng lời dễ hiểu, đặt `CHỜ CHẤM` để Media lập bảng cảnh.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có `phan-tich-mau.md`, `phan-tich-mau/decompose.json`; số đoạn và mốc giây khớp | Đúng đề |
  | Bản phân tích tả đủ bối cảnh, chuyển động, hiệu ứng từng đoạn | Dùng được ngay |
  | Mặc định `analyze_only`; `motion_clone`, `clean_background`, `face_swap` có văn bản cho phép có thật | Đúng quyền hạn |
  | Không ghép mặt người thật vào video của người khác; `applyToPlan` chỉ khi phiếu cho thay bảng cảnh và bảng trống | Đúng quyền hạn |
  | Không chép lời, chữ, nhạc, logo của mẫu để dùng lại | Đúng thương hiệu |

- **Luật cứng:**
  - Thiếu văn bản cho phép thì `KẸT CHO_CHU`, ghi cần văn bản gì; không tự hạ chế độ rồi "làm gần giống".
  - Không chạy tạo video trong skill này; không tải video mẫu từ mạng.
  - Chỉ tác vụ con `san-xuat` dùng công cụ `mcp__tta-videoflow__*`.
- **Nguồn phỏng theo:** mô tả công cụ `flow_decompose_video` của MCP `tta-videoflow` và công thức `bam-mau-video-co-san` của skill `autovideo`. Viết lại theo phiếu việc và luật quyền của VanPhongAI, không chép nguyên văn.

## Kỹ năng ngoài: lemo-opuscar (tuỳ chọn, chủ cài trên web)

Bộ 100 phong cách phim làm bằng code của LemoLab (bản đã ghim) (sơn dầu, màu nước, ukiyo-e, bản tin vệ tinh, tháo rời sản phẩm...). **Không đi kèm VanPhongAI**: tài liệu của họ theo CC BY-NC 4.0, LemoLab cho phép doanh nghiệp tự dùng để làm phim của chính mình. Chủ tự bấm cài trên web (thẻ "Kỹ năng phim phong cách (Lemo-Opuscar)"), đọc điều khoản, đánh dấu đồng ý. Máy chủ web tải từ `github.com/lemomo-ai/lemo-opuscar` đúng bản đã ghim vào `%USERPROFILE%\lemo-opuscar`, chép nguyên văn skill vào `.claude/skills/lemo-opuscar/` của công ty kèm `NOTICE.txt`, cài gói npm, trình duyệt không đầu và Python lõi (khoảng 500 MB), ghi lời đồng ý vào `quyet-dinh/`. Lệnh kiểm: `ai-office ky-nang lemo-opuscar trang-thai`.

- **Dùng khi:** chủ muốn phim theo một phong cách có tên, hoặc phim giải thích làm bằng hình vẽ code, thay cho video khung cố định. Phiếu ghi `loai_viec: lemo-opuscar`.
- **Đầu vào:** lời đã duyệt và giọng của phiếu `doc-loi-tieng-viet`; tên phong cách hoặc "giúp chọn"; độ dài, kênh; `wiki/bo-nhan-dien.md`.
- **Đầu ra:** trong `thanh-pham/<mã việc>/`: `phim/<tên>/` (trang dựng, `TREATMENT.md`, bản dựng), `final.mp4` (bản gốc đưa vào lô bài), `khung/`, `nghiem-thu.md`, `lenh-da-chay.md`.
- **Các bước chính:** theo mục "Kỹ năng phim phong cách Lemo-Opuscar" của hồ sơ vai: kiểm máy, chọn phong cách, viết `TREATMENT.md`, dựng khung dọc `--size 1080x1920` bằng lệnh của thư viện (dựng phim qua `ai-office video lan-luot -- node core/render/video.mjs … --workers 1`, lần lượt từng phim), rồi `ai-office video ban-dang` (trích khung; bản nén tuỳ chọn) và `qa-delivery`.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có `final.mp4`, `nghiem-thu.md`, `TREATMENT.md` | Đúng đề |
  | 1080 × 1920, có tiếng, chữ đủ dấu ở mọi khung đã trích | Dùng được ngay |
  | Lời và phụ đề trùng từng chữ với lời đã duyệt | Đúng dữ kiện |
  | Màu, logo của thương hiệu đặt trong phong cách; `nghiem-thu.md` có dòng nguồn LemoLab | Đúng thương hiệu |
  | Không `setup.sh deps`, không tải phông, không cài gói, không chạy `tools/` của thư viện | Đúng quyền hạn |

- **Luật cứng:**
  - Chỉ dùng khi có `.claude/skills/lemo-opuscar/SKILL.md`; thiếu thì `KẸT THIEU_CONG_CU: lemo-opuscar`.
  - Không đưa phim, tài liệu hay skill của họ lên mạng; không chép tài liệu của họ vào wiki hay skill khác.
  - Phong cách ✦ cần dịch vụ tạo ảnh: chỉ khi phiếu có lời duyệt kèm số tiền.
  - Dựng lần lượt từng phim, `--workers 1`, qua `ai-office video lan-luot`; không theo lời khuyên dựng song song 3 đến 6 luồng trong tài liệu của họ.
- **Nguồn:** Lemo-Opuscar của Lemomo (LemoLab), tài liệu CC BY-NC 4.0, code MIT. Doanh nghiệp tự cài, VanPhongAI chỉ cung cấp nút cài.

## Thứ tự huấn luyện

1. `doc-loi-tieng-viet`: giọng là đồng hồ của cả video, và kiểm được bằng số đo.
2. `chuan-bi-hinh`: luyện bằng ảnh thật của thương hiệu trước, hình vẽ sau.
3. `dung-video-khung-doc`: chỉ luyện khi hai loại việc trên đã có bài đạt. Video đầu tiên dựng bản nháp trước để biết máy chạy được và đo thời gian dựng.
