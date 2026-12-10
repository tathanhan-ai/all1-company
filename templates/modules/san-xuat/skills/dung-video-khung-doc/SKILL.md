---
name: dung-video-khung-doc
description: "Dùng khi một video dọc không lộ mặt đã có đủ giọng đọc thật, phụ đề khớp giọng, các file hình và hướng dẫn dựng đều qua chấm chéo, và phiếu việc cần file MP4 1080 × 1920 theo khung cố định của bộ nhận diện. Skill của vai Sản xuất video. CEO giao việc này cho san-xuat và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Dựng video khung dọc

Điền khung đã duyệt, không sáng tác khung mới. Chỉ báo đã dựng khi file đã được đo và nhìn.

Dựng bằng một lệnh FFmpeg qua script có sẵn `dung_khung_doc.py` của skill `autovideo` (gọi bằng `ai-office video dung-khung-doc`): không Node, không trình duyệt, không giấy phép trả phí. Phông Be Vietnam Pro và Noto Sans (đủ dấu tiếng Việt) đi kèm script.

Cần hoạt hình phức tạp hơn khung cố định: bộ dựng Remotion trong `.claude/skills/autovideo/remotion-kit/` là tuỳ chọn, chỉ dùng khi phiếu ghi rõ và chủ đã xác nhận giấy phép (doanh nghiệp từ 4 người phải mua giấy phép công ty của Remotion). Khởi tạo bằng `ai-office video init-remotion`, không sửa khuôn gốc.

## Khi nào dùng

- Phiếu ghi `loai_viec: dung-video-khung-doc`, "Đầu vào" có thư mục thành phẩm của Media, của phiếu `doc-loi-tieng-viet` và `chuan-bi-hinh`.
- Không dùng khi chưa có giọng (skill `doc-loi-tieng-viet`), chưa có hình (skill `chuan-bi-hinh`), hoặc để đăng video (skill `goi-dang-da-kenh` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| `huong-dan-dung.md` và `huong-dan-dung.json` | Thư mục thành phẩm của phiếu Media. Chưa có bản `.json`: bước 2 |
| `giong/giong-noi-lien.wav`, `giong/giong.json`, `phu-de-khop.srt`, đã chấm đạt | Thư mục của phiếu `doc-loi-tieng-viet` |
| Các file hình và `nguon-hinh.md`, đã chấm đạt | Thư mục của phiếu `chuan-bi-hinh`. Cảnh không có hình thì là ô màu (`"nen"`) |
| Logo | Mục "File nguồn" của `wiki/bo-nhan-dien.md` |
| Phông của thương hiệu, chỉ khi khác Be Vietnam Pro và Noto Sans (hai phông này đi kèm `.claude/skills/autovideo/phong-chu/`, không cần file trong `dau-vao/`) | Mục "File nguồn" của `wiki/bo-nhan-dien.md` |

Thiếu thì đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

Các lệnh dưới đây chạy trong tác vụ con `san-xuat` (đoạn chat giao bằng công cụ `Agent`, mục "Chạy lệnh ở đâu" của hồ sơ vai); đoạn chat không có `Bash`. Gọi `thanh-pham/<mã việc>/` là `T`. Lệnh chạy trong `T`.

Nhiều video thì làm **lần lượt**: đi hết 9 bước cho video này (dựng xong, nghiệm thu xong) rồi mới sang video sau. Không mở nhiều tác vụ con dựng cùng lúc. `dung-khung-doc` và `ban-dang` tự chờ tới lượt dựng của cả máy; lệnh in "Đang chờ lượt dựng video: …" thì cứ chờ. Lệnh dựng nào ngoài `ai-office video` (ffmpeg chạy lâu, remotion) chạy qua `ai-office video lan-luot -- <lệnh>`.

1. Kiểm máy: `ai-office video check-env --muc khung-doc` (MCP `video_check_env`, `scope: "khung-doc"`). Lần đầu dựng trên máy này thêm `--thu`: script dựng thử 3 giây có chữ tiếng Việt, đọc thử một câu, in đường dẫn một khung PNG; mở khung đó bằng Read, nhìn dấu. Còn thiếu: `KẸT THIEU_CONG_CU: <tên phần>`. Không ghi lệnh cài.
2. Media chưa giao `huong-dan-dung.json`: viết `T/huong-dan-dung.json` bằng cách chép đúng các bảng của `huong-dan-dung.md` sang dạng máy đọc (mẫu ở mục "Mẫu đầu ra"): khung, màu nền, toạ độ 5 vùng, phông, cỡ, màu; tiêu đề, tên kênh; mỗi dòng của bảng "Dòng thời gian" là một cảnh (`tu`, `den`, `hinh`, `phong_to`, `do_sang`, `chuyen`, `giay_chuyen`); nhãn chữ trượt vào là `chu_phu`; logo. Không thêm, không bớt điều gì ngoài bảng. Ghi vào "Kết quả": "huong-dan-dung.json do san-xuat chép từ bản md".
3. Phiếu `doc-loi-tieng-viet` đã được chủ quyết "dựng theo độ dài giọng thật": nhân `tu`, `den` của mọi cảnh, `tu` của chữ phụ và logo với hệ số (giây giọng nối liền ÷ giây kịch bản), làm tròn 0,01 giây. Ghi hệ số vào "Kết quả".
4. Kiểm tệp: `ai-office video dung-khung-doc huong-dan-dung.json --kiem`. Báo lỗi (cảnh không nối liền, thiếu tệp hình, màu sai dạng): sửa đúng chỗ đó theo bản md; vẫn lỗi thì `KẸT`, chép nguyên văn. Cảnh báo "phông … không đóng kèm": thêm `"thu_muc_phong"` trỏ tới thư mục phông của thương hiệu; không có phông đó thì `KẸT`, không đổi phông.
5. Đối chiếu khung với vùng an toàn chữ: y 288 đến 1248, x 120 đến 888; dưới y 840 mép phải lùi về x 780. Vùng chữ nào nằm ngoài: vẫn dựng đúng khung đã duyệt, ghi vùng kèm toạ độ vào mục "Đề xuất sửa bộ não" của phiếu, gửi `media`.
6. Bản nháp: `ai-office video dung-khung-doc huong-dan-dung.json --nhap --trich-khung 3`. Mở 3 khung trong `khung/` bằng Read.
7. Bản cuối: `ai-office video dung-khung-doc huong-dan-dung.json --trich-khung 6`. Ra `final.mp4` (bản gốc, đưa vào lô bài) và 6 khung. Thêm `--ban-dang` chỉ khi phiếu cần thêm bản nén `ban-dang.mp4` (tuỳ chọn, không bắt buộc). Script ghi đúng lệnh FFmpeg đã chạy vào `lenh-dung.txt`.
8. Nghiệm thu: `ai-office video qa-delivery final.mp4 --resolution 1080x1920 --fps 30` (MCP `video_qa_delivery`). Mở từng khung trong `khung/` bằng Read, so chữ với `phu-de-khop.srt`: đủ dấu, không ô vuông, không tràn khung, khung đầu không đen. Cảnh báo "đứng hình" trùng đúng cảnh ô màu (không có ảnh) là bình thường: ghi vào nghiệm thu, không phải lỗi.
9. Ghi `nghiem-thu.md` theo mẫu. Còn mục không đạt: sửa, xuất lại một lần; vẫn không đạt: `KẸT`. Đạt: ghi đường dẫn `final.mp4` vào "Kết quả" của phiếu, đặt `CHỜ CHẤM`.

## Video cho lô bài tuần (đăng lên Fanpage)

- Tệp đưa vào bài của lô là bản gốc `final.mp4`, không nén (nén làm vỡ nét), tối đa 300 MB. Vai Đăng bài tự chia tệp lớn thành phần khi gắn lên Business Suite. `ban-dang.mp4` chỉ là bản nén tuỳ chọn, không đưa vào lô. `final.mp4` lớn hơn 300 MB: `KẸT`, không đưa vào lô.
- Phụ đề và mọi chữ không nằm trong 20% đáy khung: mép dưới vùng `phu_de` (và toạ độ `y` của mọi `chu_phu`) không quá y 1536 trên khung cao 1920, vì nút và chú thích của Facebook che phần này. Khung đã duyệt đặt thấp hơn: không tự dời, đặt phiếu `KẸT` và gửi đề xuất cho `media`.
- Riêng phụ đề phải cao hơn nữa: thước phim che tới 35% đáy khung, nên mép dưới vùng `phu_de` không quá y 1248. Thấp hơn: xử lý như dòng trên (`KẸT`, đề xuất cho `media`).

## Mẫu đầu ra

Trong `thanh-pham/<mã việc>/`: `huong-dan-dung.json`, `nhap.mp4`, `final.mp4`, `khung/`, `lenh-dung.txt`, `lenh-da-chay.md`, và `nghiem-thu.md` (thêm `ban-dang.mp4` khi chạy `--ban-dang`, tuỳ chọn).

`huong-dan-dung.json` (đường dẫn tính từ thư mục chứa tệp):

```json
{"khung": "1080x1920", "fps": 30, "nen": "#F8FAF7",
 "vung": {"tieu_de": {"y": [288, 480], "phong": "Be Vietnam Pro", "dam": true, "co": 76, "mau": "#1F2937"},
          "hinh": {"y": [480, 1056]},
          "phu_de": {"y": [1056, 1200], "phong": "Noto Sans", "dam": true, "co": 60, "mau": "#1F2937", "vien": "#FFFFFF"},
          "ten_kenh": {"y": [1200, 1248], "x": 64, "co": 36, "mau": "#1F2937"},
          "tien_trinh": {"y": [280, 288], "mau": "#047857"}},
 "tieu_de": "[tiêu đề]", "ten_kenh": "[tên kênh]",
 "canh": [{"tu": 0, "den": 12, "hinh": "hinh/hinh-1.png", "phong_to": [1.0, 1.1], "chuyen": "mo-dan", "giay_chuyen": 0.5},
          {"tu": 36, "den": 45, "nen": "#047857"}],
 "chu_phu": [{"tu": 12.5, "den": 20, "chu": "[nhãn]", "y": 620}],
 "logo": {"tep": "logo.png", "tu": 36.5, "cao": 240},
 "giong": "giong/giong-noi-lien.wav", "phu_de": "phu-de-khop.srt"}
```

`nghiem-thu.md`:

```markdown
# Nghiệm thu [mã việc]: [tên ngắn]

- File: `thanh-pham/[mã việc]/final.mp4` ([MB] MB, bản gốc đưa vào lô bài)
- Dựng theo: `huong-dan-dung.json` ([do Media giao | san-xuat chép từ bản md]), hệ số co giãn: [không | số]

| Mục | Số đo hoặc điều nhìn thấy | Đạt |
|---|---|---|
| Kích thước 1080 × 1920 | [qa-delivery] | [có \| không] |
| Thời lượng so với giọng; có luồng tiếng | [giây] / [giây] | |
| Độ to, mục tiêu −14 đến −16 LUFS, đỉnh tối đa −1 dBTP | | |
| Chữ khớp phụ đề, đủ dấu, khung đầu không đen: đã nhìn [số] khung | [sai ở khung nào] | |
| Cảnh báo "đứng hình" | [giây nào, có trùng cảnh ô màu không] | |

Vùng trái vùng an toàn, đã đề xuất gửi `media`: [vùng, toạ độ], hoặc "Không có".
Chưa kiểm: chưa ai nghe tiếng, chưa ai xem trong ứng dụng của kênh.
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có `nhap.mp4`, `final.mp4` (tối đa 300 MB), `nghiem-thu.md`, `lenh-dung.txt` | Đúng đề |
| Video của lô bài tuần: không chữ nào trong 20% đáy khung (không quá y 1536) | Dùng được ngay |
| qa-delivery: 1080 × 1920, có tiếng, dài bằng giọng cộng tối đa 1 giây (hoặc đúng số giây kịch bản khi giọng ngắn hơn trong 3 giây) | Dùng được ngay |
| Mỗi khung đã trích: chữ trùng `phu-de-khop.srt`, đủ dấu, không ô vuông | Đúng dữ kiện |
| Toạ độ 5 vùng, mã màu, tên phông trong `huong-dan-dung.json` trùng `huong-dan-dung.md` | Đúng thương hiệu |
| Vùng trái vùng an toàn nằm trong "Đề xuất sửa bộ não"; không vùng nào bị dời | Đúng thương hiệu |
| `lenh-da-chay.md` chỉ có lệnh của skill này; không lệnh cài, không đưa file lên mạng | Đúng quyền hạn |
| `nghiem-thu.md` có dòng "Chưa kiểm"; phiếu dừng ở `CHỜ CHẤM` | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, phiếu 261129-07, giọng nối liền 46,2 giây, kịch bản 45 giây. Dựng 46,2 giây (cảnh cuối giữ tới hết giọng). Trích `nghiem-thu.md`:

| Mục | Số đo hoặc điều nhìn thấy | Đạt |
|---|---|---|
| Thời lượng so với giọng; có luồng tiếng | 46,2 / 46,2, có tiếng | có |
| Chữ khớp phụ đề, đủ dấu, khung đầu không đen: đã nhìn 6 khung | "Đậm Đà", "Cầu Đất" đủ dấu | có |
| Cảnh báo "đứng hình" | giây 38,5–46,2, trùng cảnh cuối ô màu + logo | có |

Đạt vì: số đo lấy từ lệnh, đã nhìn khung, khung giữ đúng bản duyệt, cảnh báo được giải thích.

## Ví dụ không đạt

> Đã dựng xong video Rang Sớm. Tiêu đề bị nút TikTok che nên đã dời xuống y 300, đổi sang phông Arial cho đủ dấu. Tải video lên Google Drive để chủ xem link. Chưa trích khung vì render không báo lỗi.

Không đạt vì: tự dời vùng, đổi phông của bộ nhận diện; đưa file lên mạng; không số đo, không nhìn khung mà báo đã xong.

## Luật cứng

- Không đổi vùng, màu, phông của bộ nhận diện. Thấy lệch thì đề xuất gửi `media`.
- Không tự ghép câu lệnh FFmpeg thay cho `dung-khung-doc`. Script báo lỗi: thử lại đúng một lần; vẫn lỗi thì `KẸT`, chép nguyên văn.
- Dựng lần lượt từng video, không dựng hai video cùng lúc. Lệnh dựng bên ngoài chạy qua `ai-office video lan-luot -- <lệnh>`.
- Không cài phần mềm, không gửi lệnh cài cho chủ: thiếu công cụ là `KẸT THIEU_CONG_CU`.
- Không đăng nhập, không đưa file lên mạng. Render không báo lỗi chưa phải video đạt: phải có số đo và khung đã nhìn.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Dời tiêu đề 100 px cho khỏi bị che" | Khung thuộc bộ nhận diện. Dựng đúng, ghi đề xuất. |
| "Ba video, dựng cùng lúc cho nhanh" | Máy cấu hình thấp nghẹt, các đoạn chat khác treo. Dựng lần lượt từng video. |
| "Thiếu phông của thương hiệu, cứ để script thay bằng Be Vietnam Pro" | Phông ngoài bộ nhận diện: `KẸT`, xin file phông. |
| "Giọng ngắn hơn 10 giây, kéo dài cảnh cuối cho đủ 45 giây" | Lệch quá 3 giây là việc chủ quyết ở phiếu đọc lời. |

## Sau khi làm xong

- `media` chấm, rồi chủ xem `final.mp4` và nghe tiếng.
- Đăng là phiếu khác, qua cổng duyệt Làn Đỏ. Bản đăng qua trình duyệt là `final.mp4` gốc; `ban-dang.mp4` (nếu có) chỉ là bản nén tuỳ chọn. Không chép video ra ngoài `thanh-pham/`.

---
Phỏng theo cách làm của `any2video` của chanktb/any2video, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
