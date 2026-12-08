---
name: chuan-bi-hinh
description: "Dùng khi phiếu việc giao bảng mô tả hình của một video đã qua chấm chéo, trong đó mới có mô tả hoặc đường dẫn ảnh gốc, và cần các file hình thật đúng cỡ ô hình cùng bảng nguồn và quyền dùng trước khi dựng. Skill của vai Sản xuất video. CEO giao việc này cho san-xuat và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Chuẩn bị hình

Hình nào vào video cũng trả lời được ba câu: từ đâu ra, giấy phép gì, ai cho phép. Không trả lời được thì không dùng.

## Khi nào dùng

- Phiếu ghi `loai_viec: chuan-bi-hinh`, mục "Đầu vào" có `prompt-hinh.md` của phiếu `video-mot-khung-hinh`.
- Không dùng để viết mô tả hình (skill `video-mot-khung-hinh` của Media), làm ảnh bài đăng (skill `anh-bai-dang-banner` của Media), ghép video (skill `dung-video-khung-doc`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| `prompt-hinh.md`, đã qua chấm chéo từ 8 điểm | Thư mục thành phẩm và mục "Chấm chéo" của phiếu Media ghi ở "Đầu vào" |
| Kích thước ô hình | Dòng "Kích thước mỗi hình" của `prompt-hinh.md`; đối chiếu dòng "Hình minh hoạ", mục 4 của `wiki/bo-nhan-dien.md` |
| Màu và phong cách hình | Mục 2 và mục 6 của `wiki/bo-nhan-dien.md`, trang ghi `ĐÃ DUYỆT` |
| Thư mục ảnh thật của thương hiệu | Dòng "Ảnh và video gốc", mục 3 của `wiki/kenh-tai-nguyen.md`, cột "Được dùng thương mại" ghi "có" |
| Chỉ khi dùng hình tạo bằng dịch vụ trả phí: lời duyệt kèm số tiền | Mục "Chủ duyệt" của phiếu này |

Thiếu thì đặt phiếu `KẸT`, ghi thiếu gì, dừng. Hai nơi ghi kích thước ô hình khác nhau: `KẸT`.

## Các bước

Các lệnh dưới đây chạy trong tác vụ con `san-xuat` (đoạn chat giao bằng công cụ `Agent`, mục "Chạy lệnh ở đâu" của hồ sơ vai); đoạn chat không có `Bash`. Gọi `thanh-pham/<mã việc>/` là `T`, chiều ngang và chiều cao ô hình là `W`, `H`. Mọi lệnh chạy với thư mục làm việc là `T`. Cần chữ trên hình (ảnh bài đăng): dùng phông đi kèm `.claude/skills/autovideo/phong-chu/` (Be Vietnam Pro, Noto Sans); không tìm trong `C:\Windows\Fonts`, không tải phông.

1. Kiểm máy: `ai-office video check-env --muc khung-doc` (MCP `video_check_env`, `scope: "khung-doc"`). Còn thiếu: `KẸT THIEU_CONG_CU: <tên phần>`, ví dụ `KẸT THIEU_CONG_CU: video-co-ban`. Không ghi lệnh cài, không tự cài. Lệnh `ffmpeg`, `ffprobe` dưới đây: dùng FFmpeg của bộ cài (thư mục `toolsfmpegin` trong `AI_OFFICE_HOME`) khi PATH của phiên chưa có.
2. Đọc từng dòng của `prompt-hinh.md`. Nếu có prompt tạo ảnh nhân vật/cảnh cần rà trước khi giao người thao tác (Cách C), chạy `ai-office video lint-prompt <file-prompt>` / MCP `video_lint_prompt` (dùng `.claude/skills/autovideo/scripts/kiem_prompt_anh.py` và chuẩn chân thật trong `.claude/skills/autovideo/references/13-anh-nhan-vat-chan-that.md`). Với mỗi hình, đi theo đúng thứ tự A, B, C dưới đây và dừng ở cách đầu tiên làm được.
3. Cách A, ảnh thật của thương hiệu. Cột cuối đã ghi đường dẫn file: dùng file đó. Chưa ghi: tìm bằng Glob trong thư mục ảnh gốc một file khớp cột "Mô tả hình". Mở ảnh bằng Read và nhìn. Ảnh có mặt người, logo hoặc bao bì của bên khác, chữ nằm sẵn trong hình: bỏ, sang cách B. Có mặt người mà phiếu ghi đường dẫn văn bản cho phép của chính người đó: dùng được, chép đường dẫn văn bản vào `nguon-hinh.md`.
4. Đổi cỡ ảnh chọn ở cách A: `ffmpeg -i "<ảnh gốc>" -vf "scale=W:H:force_original_aspect_ratio=increase,crop=W:H" -frames:v 1 hinh/hinh-N.png`. Không ghi đè ảnh gốc.
5. Cách B, hình vẽ bằng mã. Viết `hinh/hinh-N.svg` với `viewBox="0 0 W H"`: vật chính theo cột "Mô tả hình", chỉ dùng 3 màu của mục 2, hình khối đơn giản. Không chữ, không logo, không người, không ảnh nhúng, không link ra ngoài. Đổi sang PNG đúng cỡ ô hình: `ffmpeg -i hinh/hinh-N.svg -vf "scale=W:H" -frames:v 1 hinh/hinh-N.png` (bản FFmpeg của bộ cài đọc được SVG). Lệnh này lỗi: `KẸT`, chép nguyên văn lỗi.
6. Cách C, hình tạo bằng dịch vụ trả phí. Chỉ khi mô tả không vẽ được bằng hình khối và không có ảnh thật. Mục "Chủ duyệt" chưa có lời duyệt kèm số tiền: ghi vào "Kết quả" hình nào cần tạo và câu lệnh tạo hình nguyên văn từ `prompt-hinh.md`, đặt `KẸT`. Vai này không tự gọi dịch vụ tạo ảnh. Khi đã có lời duyệt, người thao tác tạo hình và để file vào `dau-vao/`, tên bắt đầu bằng mã việc; bạn nhìn file bằng Read, rồi đổi cỡ như bước 4.
7. Kiểm từng file PNG: `ffprobe -v error -select_streams v:0 -show_entries stream=width,height -of csv=p=0 hinh/hinh-N.png` phải ra đúng `W,H`. Mở từng file bằng Read, nhìn lại: không mặt người chưa có phép, không chữ, không logo bên khác, vật chính nằm trọn trong khung.
8. Ghi `nguon-hinh.md` theo mẫu, mỗi hình một dòng, không ô nào trống.

## Mẫu đầu ra

Trong `thanh-pham/<mã việc>/`: `hinh/hinh-1.png` tới tối đa `hinh/hinh-5.png` (giữ cả `.svg` của hình vẽ bằng mã), `lenh-da-chay.md`, và `nguon-hinh.md`:

```markdown
# Nguồn hình [mã việc]

- Theo `prompt-hinh.md` của phiếu: [mã việc Media]
- Kích thước ô hình: [W] × [H] px

| Số | File | Dùng cho giây | Cách | Nguồn | Giấy phép | Ai cho phép | Có mặt người |
|---|---|---|---|---|---|---|---|
| 1 | `hinh/hinh-1.png` | 0–[giây] | [A ảnh thật \| B vẽ bằng mã \| C dịch vụ] | [đường dẫn ảnh gốc \| "tự vẽ trong phiếu này" \| tên dịch vụ] | [theo dòng tài nguyên \| của thương hiệu \| điều khoản dịch vụ, chưa kiểm] | [nguồn: wiki/kenh-tai-nguyen.md, mục 3 \| lời duyệt ở phiếu, lúc YYYY-MM-DD HH:mm] | [không \| có, văn bản cho phép: đường dẫn] |

Hình chưa làm được: [số hình, lý do, cần gì từ ai], hoặc "Không có".
Chi phí: [0 đ | số tiền theo lời duyệt]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có 3 đến 5 file hình, số hình và khoảng giây trùng `prompt-hinh.md` | Đúng đề |
| Mỗi file PNG đo bằng ffprobe ra đúng kích thước ô hình | Dùng được ngay |
| `nguon-hinh.md` mỗi hình một dòng, đủ 8 cột, không ô trống | Dùng được ngay |
| Ảnh thật nằm trong thư mục của dòng tài nguyên ghi "có" ở cột "Được dùng thương mại" | Đúng dữ kiện |
| Hình vẽ bằng mã chỉ dùng mã hex có ở mục 2 của trang bộ nhận diện | Đúng thương hiệu |
| Không hình nào có chữ, logo hoặc bao bì của bên khác | Đúng thương hiệu |
| Hình có mặt người thì có đường dẫn văn bản cho phép; không thì cột cuối ghi "không" | Đúng quyền hạn |
| Hình từ dịch vụ trả phí có lời duyệt kèm số tiền; `lenh-da-chay.md` không có lệnh tải file từ mạng | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, phiếu 261129-06, ô hình 1080 × 1056:

| Số | File | Dùng cho giây | Cách | Nguồn | Giấy phép | Ai cho phép | Có mặt người |
|---|---|---|---|---|---|---|---|
| 1 | `hinh/hinh-1.png` | 0–12 | A ảnh thật | Ảnh gói "Sớm Mai" trong thư mục ảnh gốc | của thương hiệu | [nguồn: wiki/kenh-tai-nguyen.md, mục 3] | không |
| 2 | `hinh/hinh-2.png` | 12–30 | B vẽ bằng mã | tự vẽ trong phiếu này: phin cà phê bằng hình khối | của thương hiệu | [nguồn: wiki/kenh-tai-nguyen.md, mục 3] | không |

Đạt vì: ảnh thật đi trước, hình còn lại tự vẽ, hai dòng đủ 8 cột, không có mặt người, chi phí 0 đ.

## Ví dụ không đạt

> Hình 1: ảnh cô gái uống cà phê tải từ một trang ảnh miễn phí. Hình 2: cắt một khung từ video của Mộc Rang. Hình 3: đã gọi dịch vụ tạo ảnh, khoảng vài nghìn đồng nên không cần hỏi. Nguồn: trên mạng.

Không đạt vì: ảnh có mặt người, không có văn bản cho phép, lấy trên mạng; khung hình lấy từ video của bên khác; gọi dịch vụ trả phí khi chưa có lời duyệt kèm số tiền; không có `nguon-hinh.md` đủ cột.

## Luật cứng

- Lệnh lỗi: thử lại đúng một lần, cùng lệnh. Vẫn lỗi: dừng, `KẸT`, chép nguyên văn lỗi. Không thử tham số khác.
- Hình nào chưa làm được (chờ ảnh thật, chờ duyệt tiền): ghi vào "Hình chưa làm được"; phiếu dựng vẫn chạy được với cảnh ô màu (`"nen"`) để chủ xem nhịp, nhưng `final.mp4` chỉ giao khi đủ hình.
- Không tải hình từ mạng. Không lấy hình, khung hình từ video hay trang của người khác.
- Không dùng ảnh có mặt người khi chưa có văn bản cho phép của chính người đó. Không chắc trong ảnh có mặt người hay không: coi là có.
- Không gọi dịch vụ trả phí. Hình cách C do người thao tác tạo sau khi chủ duyệt kèm số tiền.
- Không sửa, không xoá, không ghi đè ảnh gốc của thương hiệu. Mọi file mới nằm trong thư mục của phiếu.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Ảnh này ghi miễn phí, ai cũng dùng" | Không nằm trong tài nguyên của thương hiệu thì không dùng. |
| "Người trong ảnh là nhân viên, chắc đồng ý" | Chưa có văn bản là chưa có phép. Sang cách B. |
| "Tạo ảnh có vài nghìn đồng" | Tiền nào cũng qua cổng duyệt. `KẸT`, ghi số tiền cần duyệt. |

## Sau khi làm xong

- Đặt `CHỜ CHẤM`. `media` chấm theo bộ nhận diện; chủ xem hình.
- Ảnh phải bỏ vì có mặt người hoặc logo bên khác: ghi vào mục "Đề xuất sửa bộ não" của phiếu, gửi `social`.

---
Phỏng theo cách làm của `scenario-skills` của scenario-labs/skills, giấy phép MIT, và `lanshu-create-ai-presenter-video` của cclank/lanshu-create-ai-presenter-video, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
