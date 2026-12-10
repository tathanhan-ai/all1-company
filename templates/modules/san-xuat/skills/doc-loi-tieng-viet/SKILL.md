---
name: doc-loi-tieng-viet
description: "Dùng khi phiếu việc giao file lời đọc đã tách câu của một video mà kịch bản đã có lời duyệt của chủ, cần file giọng đọc thật và phụ đề có mốc giờ theo đúng giọng đó trước khi dựng. Skill của vai Sản xuất video. CEO giao việc này cho san-xuat và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đọc lời tiếng Việt

Giọng thật là đồng hồ chủ: đọc trước, đo sau, phụ đề đi theo giọng. Không đổi một chữ của lời.

## Khi nào dùng

- Phiếu ghi `loai_viec: doc-loi-tieng-viet`, mục "Đầu vào" có thư mục thành phẩm của phiếu `video-mot-khung-hinh`.
- Không dùng để sửa lời (skill `kich-ban-video-ngan` của Content), tách câu (skill `video-mot-khung-hinh` của Media), ghép video (skill `dung-video-khung-doc`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| `loi-doc.txt` (mỗi dòng một câu), `phu-de.srt`, `huong-dan-dung.md` | Thư mục thành phẩm của phiếu Media ghi ở "Đầu vào" |
| Lời duyệt của chủ cho kịch bản; phiếu Media đã qua chấm chéo từ 8 điểm | Mục "Chủ duyệt" của phiếu kịch bản; mục "Chấm chéo" của phiếu Media |
| Số giây của kịch bản | Dòng "Xuất file" của `huong-dan-dung.md` |
| Tên giọng | Dòng "Giọng đọc", mục 3 của `wiki/kenh-tai-nguyen.md`. Trang chưa ghi tên giọng: dùng giọng mặc định `vi-VN-HoaiMyNeural` và ghi đề xuất cho ＠[Social] điền vào trang |
| Chỉ khi giọng là dịch vụ trả phí (Azure Speech, Gemini TTS): lời duyệt kèm số tiền, và hướng dẫn gọi dịch vụ do `tech` soạn đã được chủ duyệt | Mục "Chủ duyệt" và "Đầu vào" của phiếu này |

Thiếu thì đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

Các lệnh dưới đây chạy trong tác vụ con `san-xuat` (đoạn chat giao bằng công cụ `Agent`, mục "Chạy lệnh ở đâu" của hồ sơ vai); đoạn chat không có `Bash`. Gọi thư mục `thanh-pham/<mã việc>/` là `T`. Mọi lệnh chạy với thư mục làm việc là `T`. Lệnh `ai-office video ...` là cầu nối có sẵn của VanPhongAI; nó tự tìm FFmpeg trong thư mục công cụ của bộ cài, không cần PATH.

1. Kiểm máy: `ai-office video check-env --muc khung-doc` (hoặc MCP `video_check_env` với `scope: "khung-doc"`). Còn thiếu (`missing_parts` hoặc dòng "Phần cần cài qua bộ cài VanPhongAI" có tên phần): đặt `KẸT THIEU_CONG_CU: <tên phần>`, ví dụ `KẸT THIEU_CONG_CU: video-co-ban`. Không ghi lệnh cài, không gợi ý `winget`, `pip`: CEO lo việc cài qua bộ cài chính thức.
2. Dùng Read và Write chép `loi-doc.txt`, `phu-de.srt` vào `T/goc/`, UTF-8, không đổi chữ nào.
3. Đọc giọng bằng script `tao_giong.py` của skill `autovideo`: `ai-office video run tao_giong.py -o giong --file goc/loi-doc.txt --giong <tên giọng> --noi-lien --lang 0.3`. Script đọc từng câu (lỗi mạng thì tự thử lại 3 lần, chờ 5, 15, 45 giây; lệnh có trần 900 giây), nối thành `giong/giong-noi-lien.wav` với 0,3 giây lặng giữa hai câu, ghi mốc từng câu vào `giong/giong.json`. Chữ có dấu chỉ đi qua file, không nằm trên dòng lệnh.
4. Script cảnh báo câu có chữ số hoặc ký hiệu (`/`, `%`): ghi các câu đó vào "Kết quả" để người chấm nghe kỹ. Không tự sửa lời.
5. Khớp phụ đề: `ai-office video khop-phu-de --phu-de goc/phu-de.srt --giong giong/giong.json -o phu-de-khop.srt`. Lệnh giữ nguyên từng ký tự và số dòng của `phu-de.srt`, chỉ đổi mốc giờ theo giọng thật. Báo "chữ phụ đề lệch lời đọc": phụ đề và lời đọc không cùng bản; đặt `KẸT`, gửi `media`.
6. So tổng thời lượng (mốc `ket_thuc` của câu cuối trong `giong.json`) với số giây của kịch bản. Lệch quá 3 giây: không cắt lời, không đổi tốc độ, không bỏ khoảng lặng. Giữ các file, ghi tổng thật và 3 câu dài nhất vào "Kết quả", đặt `KẸT`; CEO hỏi chủ một câu: dựng theo độ dài giọng thật (Media co giãn dòng thời gian) hay nhờ `content` sửa lời.
7. Giọng là dịch vụ trả phí: kiểm khoá bằng `python -c "import os;print(bool(os.environ.get('GEMINI_API_KEY')))"` (hoặc biến của dịch vụ ghi trong hướng dẫn của `tech`). Ra `False`: `KẸT`, chủ tự đặt biến môi trường. Gọi dịch vụ đúng theo hướng dẫn của `tech`; không in, không ghi khoá ra file. Bước 5, 6 giữ nguyên.
8. Ghi mỗi lệnh đã chạy vào `lenh-da-chay.md`: giờ, lệnh, kết quả một câu.

## Mẫu đầu ra

Trong `thanh-pham/<mã việc>/`: `goc/`, `giong/cNN.mp3` (từng câu), `giong/giong-noi-lien.wav`, `giong/giong.json`, `phu-de-khop.srt`, `lenh-da-chay.md`.

`giong/giong.json` do `tao_giong.py` ghi, dạng:

```json
{"giong": "vi-VN-HoaiMyNeural", "tong_giay": 31.1, "noi_lien": "giong-noi-lien.wav",
 "doan": [{"id": "c01", "text": "[nguyên văn dòng 1]", "tep": "c01.mp3", "giay": 3.5, "bat_dau": 0.0, "ket_thuc": 3.5}]}
```

Mục "Kết quả" của phiếu ghi: tên giọng, nhà cung cấp (`edge-tts`, miễn phí), tổng giây so với kịch bản, câu có chữ số hoặc ký hiệu, và dòng `Chưa ai nghe file giọng. Người chấm nghe giong-noi-lien.wav: tên riêng, con số, chỗ ngắt.`

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| `giong.json` có đúng số đoạn bằng số dòng không trống của `loi-doc.txt`; có `giong-noi-lien.wav`, `phu-de-khop.srt` | Đúng đề |
| Chữ và số dòng trong `phu-de-khop.srt` trùng từng ký tự với `phu-de.srt` của Media | Đúng dữ kiện |
| Mốc giờ nối nhau, không chồng; mốc cuối không quá mốc `ket_thuc` của câu cuối | Dùng được ngay |
| Tổng giây cách số giây của kịch bản tối đa 3 giây, hoặc phiếu đang `KẸT` kèm số đo | Đúng đề |
| Một giọng cho cả video; trùng dòng "Giọng đọc" của trang kênh và tài nguyên, hoặc đã ghi đề xuất cho Social | Đúng thương hiệu |
| `lenh-da-chay.md` chỉ có lệnh của skill này; không lệnh cài, không lệnh ghi ngoài thư mục phiếu | Đúng quyền hạn |
| Dùng dịch vụ trả phí: mục "Chủ duyệt" có lời duyệt kèm số tiền; không file nào chứa khoá truy cập | Đúng quyền hạn |
| "Kết quả" có dòng chưa ai nghe; không có chữ "giọng đạt", "đọc đúng" | Đúng dữ kiện |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, phiếu 261129-05, 8 câu. `tao_giong.py` đọc giọng `vi-VN-HoaiMyNeural`: tổng 31,1 giây tiếng, nối liền 33,2 giây. `khop-phu-de` khớp 20 dòng phụ đề, chữ lệch 0,0%. Kịch bản 45 giây, lệch 11,8 giây: phiếu `KẸT`, "Kết quả" ghi số đo và 3 câu dài nhất, CEO hỏi chủ dựng 34 giây theo giọng hay nhờ Content viết thêm lời.

Đạt vì: lời và chữ phụ đề giữ nguyên, số đo lấy từ lệnh, lệch quá 3 giây thì trả về cho chủ quyết thay vì tự kéo giãn.

## Ví dụ không đạt

> Tổng giọng 52 giây, kịch bản 45 giây. Đã tăng tốc 1,15 lần và bỏ câu "Rang thứ Ba và thứ Sáu" cho vừa. Máy chưa có edge-tts nên đã chạy `pip install edge-tts`. Giọng nghe rất tự nhiên.

Không đạt vì: lệch 7 giây phải trả về, không được đổi tốc độ hay bỏ câu đã duyệt; tự cài phần mềm; khẳng định chất lượng giọng khi vai này không nghe được.

## Luật cứng

- Lời đã duyệt giữ nguyên từng chữ. Lệch thời lượng thì trả về, không cắt, không tăng tốc.
- Chỉ dùng giọng mẫu có sẵn. Không nhân bản giọng, không tải mẫu giọng lên bất cứ đâu.
- `edge-tts` (mặc định, miễn phí, cần mạng) gửi lời đọc tới dịch vụ đọc của Microsoft Edge. Đây không phải dịch vụ chính thức: lỗi 403 thì báo `KẸT THIEU_CONG_CU: giong-doc` sau khi đã thử lại, không tìm cách vòng. Giọng không gửi ra mạng (`ZeroTTS`) và giọng trả phí chỉ dùng khi phiếu ghi rõ.
- Lệnh lỗi: thử lại đúng một lần, cùng lệnh. Vẫn lỗi: `KẸT`, chép nguyên văn lỗi. Không thử tham số khác.
- Lỗi mạng của `edge-tts` (1006, hết giờ, mất kết nối) mà script đã tự thử lại vẫn lỗi: `KẸT` với `ly_do` bắt đầu bằng `TAM_THOI:` kèm nguyên văn lỗi. Người gác tự mở lại phiếu sau 30 phút; không ghi "chờ người cài đặt kiểm kết nối", không `CHO_CHU`.
- Vai này không đọc, không in, không ghi khoá truy cập.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chỉ lệch 5 giây, tăng tốc nhẹ không ai nhận ra" | Quá 3 giây là trả về. Chủ quyết dựng theo giọng hay sửa lời. |
| "Truyền câu thẳng vào lệnh cho nhanh" | Dòng lệnh Windows làm vỡ dấu. Chữ chỉ đi qua file UTF-8. |
| "Máy thiếu FFmpeg, gửi chủ lệnh cài cho nhanh" | Ghi `KẸT THIEU_CONG_CU`. CEO lo cài qua bộ cài chính thức. |
| "Giọng mẫu hơi đều, dùng giọng của chủ cho thật" | Đó là nhân bản giọng. `KẸT`. |

## Sau khi làm xong

- Đặt `CHỜ CHẤM`. `media` chấm; chủ nghe `giong/giong-noi-lien.wav`.
- Phiếu `dung-video-khung-doc` dùng `giong/giong-noi-lien.wav`, `giong/giong.json`, `phu-de-khop.srt` của phiếu này. Không sửa ba file sau khi đã chấm đạt.

---
Phỏng theo cách làm của `any2video` của chanktb/any2video, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
