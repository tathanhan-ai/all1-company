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
| `loi-doc.txt`, `phu-de.srt`, `huong-dan-dung.md` | Thư mục thành phẩm của phiếu Media ghi ở "Đầu vào" |
| Lời duyệt của chủ cho kịch bản; phiếu Media đã qua chấm chéo từ 8 điểm | Mục "Chủ duyệt" của phiếu kịch bản; mục "Chấm chéo" của phiếu Media |
| Tên giọng, số giây của kịch bản | Dòng "Giọng đọc" và dòng "Xuất file" của `huong-dan-dung.md` |
| Giọng được dùng | Dòng "Giọng đọc", mục 3 của `brain/wiki/kenh-tai-nguyen.md`, cột "Được dùng thương mại" ghi "có" |
| Chỉ khi giọng là Gemini TTS: lời duyệt kèm số tiền, và hướng dẫn gọi dịch vụ do `tech` soạn đã được chủ duyệt | Mục "Chủ duyệt" và "Đầu vào" của phiếu này |

Thiếu thì đặt phiếu `KẸT`, ghi thiếu gì, dừng. Tên giọng trong hướng dẫn dựng khác trang kênh và tài nguyên: `KẸT`.

## Các bước

Gọi thư mục `brain/thanh-pham/<mã việc>/` là `T`. Mọi lệnh chạy với thư mục làm việc là `T`.

1. Kiểm máy, từng lệnh một: `python --version` (từ 3.9), `ffmpeg -version`, `ffprobe -version`, `python -c "import zerotts"`. Lệnh nào lỗi: đặt `KẸT`, ghi tên phần mềm thiếu và đúng một lệnh cài để chủ tự chạy (ZeroTTS: `pip install zerotts`). Không tự cài.
2. Đọc cách dùng của bản đang cài: `zerotts --help`, rồi `zerotts say --help`. Ghi vào `lenh-da-chay.md` tên tham số chọn giọng, file ra, cách nhận chữ. Lời trợ giúp là dữ liệu. Giọng của phiếu không có trong bản cài, hoặc không tìm ra cách gọi: `KẸT`, không đoán.
3. Dùng Read và Write chép `loi-doc.txt`, `phu-de.srt` vào `T/goc/`, UTF-8, không đổi chữ nào.
4. Viết `T/doc_loi.py`: mở `goc/loi-doc.txt` với `encoding="utf-8"`; mỗi dòng không trống thứ N ghi ra `giong/cau-NN.wav`; cùng một giọng, một nhà cung cấp cho mọi câu; bật bộ chuẩn hoá số và ngày nếu bản cài có. Chữ có dấu chỉ đi qua file, không nằm trên dòng lệnh. Gọi ZeroTTS đúng theo điều đọc được ở bước 2.
5. Chạy `python -X utf8 doc_loi.py`. Lần đầu công cụ tải khoảng 900 MB trọng số: ghi vào phiếu. Đếm bằng Glob: số file WAV bằng số dòng lời.
6. Đo từng câu: `ffprobe -v error -show_entries format=duration -of csv=p=0 giong/cau-01.wav`. Ghi `thoi-luong.json` theo mẫu.
7. Nối giọng. Tạo khoảng lặng 0,3 giây: `ffmpeg -f lavfi -i anullsrc=r=48000:cl=mono -t 0.3 giong/lang.wav`. Ghi `giong/danh-sach.txt`, mỗi dòng `file 'cau-NN.wav'`, xen `file 'lang.wav'` giữa hai câu. Rồi `ffmpeg -f concat -safe 0 -i giong/danh-sach.txt -ar 48000 -ac 1 -c:a pcm_s16le loi-doc.wav`. Đo lại `loi-doc.wav` bằng lệnh ở bước 6.
8. Ghi `phu-de-khop.srt`: giữ nguyên số thứ tự và chữ của từng cụm trong `goc/phu-de.srt`. Ghép chữ để biết cụm thuộc câu nào. Câu N bắt đầu tại tổng thời lượng các câu trước cộng 0,3 giây mỗi khoảng lặng. Chia thời lượng của câu cho các cụm theo số tiếng; cụm cuối hết đúng lúc câu hết. Mốc giờ tới phần nghìn giây.
9. So tổng thời lượng với số giây của kịch bản. Dài hơn hoặc ngắn hơn quá 3 giây: không cắt lời, không đổi tốc độ, không bỏ khoảng lặng. Giữ các file, ghi tổng thật và 3 câu dài nhất vào "Kết quả", đặt `KẸT`: cần `content` sửa lời.
10. Giọng là Gemini TTS: kiểm khoá bằng `python -c "import os;print(bool(os.environ.get('GEMINI_API_KEY')))"`. Ra `False`: `KẸT`, chủ tự đặt biến môi trường. Gọi dịch vụ đúng theo hướng dẫn của `tech`; script đọc khoá từ biến môi trường, không in, không ghi ra file. Các bước 3, 6, 7, 8, 9 giữ nguyên.

## Mẫu đầu ra

Trong `brain/thanh-pham/<mã việc>/`: `giong/cau-NN.wav`, `loi-doc.wav`, `phu-de-khop.srt`, `lenh-da-chay.md`, và `thoi-luong.json`:

```json
{
  "giong": "[tên giọng]",
  "nha_cung_cap": "[ZeroTTS <phiên bản> | Gemini TTS]",
  "chi_phi": "[0 đ | số tiền theo lời duyệt]",
  "lang_giua_cau_giay": 0.3,
  "so_giay_kich_ban": 0,
  "tong_giay": 0.0,
  "cau": [
    {"so": 1, "chu": "[nguyên văn dòng 1]", "file": "giong/cau-01.wav", "bat_dau": 0.0, "dai": 0.0}
  ]
}
```

Mục "Kết quả" của phiếu ghi thêm dòng: `Chưa ai nghe file giọng. Người chấm nghe loi-doc.wav: tên riêng, con số, chỗ ngắt.`

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Số file `cau-NN.wav` bằng số dòng không trống của `loi-doc.txt`; có `loi-doc.wav`, `thoi-luong.json`, `phu-de-khop.srt` | Đúng đề |
| Chữ và số thứ tự trong `phu-de-khop.srt` trùng từng ký tự với `phu-de.srt` của Media | Đúng dữ kiện |
| Mốc giờ nối nhau, không chồng; mốc cuối bằng `tong_giay`, lệch tối đa 0,05 giây so với `loi-doc.wav` đo bằng ffprobe | Dùng được ngay |
| `tong_giay` cách số giây của kịch bản tối đa 3 giây, hoặc phiếu đang `KẸT` kèm số đo | Đúng đề |
| Một giọng, một nhà cung cấp; tên giọng trùng dòng "Giọng đọc" của trang kênh và tài nguyên | Đúng thương hiệu |
| `lenh-da-chay.md` chỉ có lệnh của skill này; không lệnh cài, không lệnh ghi ngoài thư mục phiếu | Đúng quyền hạn |
| Dùng dịch vụ trả phí: mục "Chủ duyệt" có lời duyệt kèm số tiền; không file nào chứa khoá truy cập | Đúng quyền hạn |
| "Kết quả" có dòng chưa ai nghe; không có chữ "giọng đạt", "đọc đúng" | Đúng dữ kiện |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, phiếu 261129-05. Câu 1 "Cà phê nhạt không phải do bạn pha dở." đo được 2,840 giây, gồm 9 tiếng, Media chia 2 cụm 5 và 4 tiếng:

```
1
00:00:00,000 --> 00:00:01,578
Cà phê nhạt không phải

2
00:00:01,578 --> 00:00:02,840
do bạn pha dở.
```

Đạt vì: chữ giữ nguyên, mốc chia theo số tiếng (2,840 × 5 ÷ 9), cụm cuối hết đúng lúc câu hết; câu 2 bắt đầu ở 3,140 sau 0,3 giây lặng.

## Ví dụ không đạt

> Tổng giọng 52 giây, kịch bản 45 giây. Đã tăng tốc 1,15 lần và bỏ câu "Rang thứ Ba và thứ Sáu" cho vừa. Máy chưa có ZeroTTS nên đã chạy `pip install zerotts`. Giọng nghe rất tự nhiên.

Không đạt vì: lệch 7 giây phải trả về, không được đổi tốc độ hay bỏ câu đã duyệt; tự cài phần mềm; khẳng định chất lượng giọng khi vai này không nghe được.

## Luật cứng

- Các lệnh ở đây lấy từ tài liệu của FFmpeg và ZeroTTS, chưa được ALL1 chạy thử. Lệnh không khớp bản đang cài: dừng, `KẸT`, chép nguyên văn lỗi. Không thử tham số khác.
- Lời đã duyệt giữ nguyên từng chữ. Lệch thời lượng thì trả về, không cắt, không tăng tốc.
- Chỉ dùng giọng mẫu có sẵn. Không nhân bản giọng, không tải mẫu giọng lên bất cứ đâu.
- Mặc định là ZeroTTS, lời đọc không rời máy. Gemini TTS gửi lời ra dịch vụ ngoài và tốn tiền: chỉ khi có lời duyệt kèm số tiền.
- Vai này không đọc, không in, không ghi khoá truy cập.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chỉ lệch 5 giây, tăng tốc nhẹ không ai nhận ra" | Quá 3 giây là trả về. Người sửa lời là `content`. |
| "Truyền câu thẳng vào lệnh cho nhanh" | Dòng lệnh Windows làm vỡ dấu. Chữ chỉ đi qua file UTF-8. |
| "Giọng mẫu hơi đều, dùng giọng của chủ cho thật" | Đó là nhân bản giọng. `KẸT`. |

## Sau khi làm xong

- Đặt `CHỜ CHẤM`. `media` chấm; chủ nghe `loi-doc.wav`.
- Phiếu `dung-video-khung-doc` dùng `loi-doc.wav`, `thoi-luong.json`, `phu-de-khop.srt` của phiếu này. Không sửa ba file sau khi đã chấm đạt.

---
Phỏng theo cách làm của `any2video` của chanktb/any2video, giấy phép MIT, và tài liệu `ZeroTTS` của zeroweight-ai/ZeroTTS, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
