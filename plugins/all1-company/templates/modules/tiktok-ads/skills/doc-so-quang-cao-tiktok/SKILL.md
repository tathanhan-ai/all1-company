---
name: doc-so-quang-cao-tiktok
description: "Dùng khi người giữ tài khoản đã xuất file số liệu quảng cáo TikTok vào brain/dau-vao/ và phiếu việc cần biết chiến dịch nào, video quảng cáo nào giữ nguyên, chỉnh, thay bằng video thử mới hoặc phải soát lại cách đo. Skill của vai TikTok Ads. CEO giao việc này cho tiktok-ads và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đọc số quảng cáo TikTok

Lượt xem không phải kết quả: mỗi chiến dịch và mỗi video được xét bằng số kết quả đã đếm, từ file có tên.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: doc-so-quang-cao-tiktok`.
- Không dùng để đề xuất số tiền mới (skill `de-xuat-ngan-sach-tiktok`), hay đọc số video tự nhiên của kênh (skill `bao-cao-kenh` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File xuất số theo chiến dịch và video | `brain/dau-vao/`, tên có `so-lieu-tiktok-ads`; không thấy thì tìm tên có `quang-cao-tiktok` |
| Kết quả cần đếm, chi phí mục tiêu cho một kết quả | `ke-hoach-quang-cao-tiktok.md` đã duyệt, ghi ở "Đầu vào" của phiếu |
| File tuần đầu của từng video, và bản đọc số kỳ trước, nếu có | `brain/dau-vao/`; file `doc-so-quang-cao-tiktok.md` gần nhất trong `brain/thanh-pham/` |

Thiếu file xuất hoặc kế hoạch: đặt phiếu `KẸT`, ghi cần file của khoảng ngày nào, ai xuất, dừng.

## Các bước

1. Ghi tên file, khoảng ngày, cột có, cột thiếu. Cột cần: chi tiêu, lượt hiển thị, tỷ lệ xem hết, lượt bấm, kết quả. Kết luận cần cột thiếu thì ghi `chưa có dữ liệu`.
2. Chỉ tính tỷ số từ hai cột có trong file: tỷ lệ bấm bằng lượt bấm chia lượt hiển thị; chi phí mỗi kết quả bằng chi tiêu chia kết quả.
3. Chỉ dùng số quảng cáo. Số video tự nhiên của kênh không cộng vào, không so chung bảng.
4. Soát 4 tầng theo thứ tự. Tầng trước có vấn đề thì ghi vấn đề và không soát tầng sau cho chiến dịch đó:
   - **Đo lường**: cột kết quả có không; loại kết quả có đúng loại ghi trong kế hoạch không; có chiến dịch nào chi tiền mà kết quả trống suốt kỳ không.
   - **Phân phối**: tiền thực chi dưới 80% tiền kế hoạch của cùng số ngày là phân phối bị nghẽn.
   - **Video**: so tỷ lệ xem hết và tỷ lệ bấm giữa các video trong cùng nhóm. Tỷ lệ xem hết thấp: vấn đề ở phần mở đầu của video. Xem hết cao mà bấm thấp: vấn đề ở lời mời.
   - **Sau cú bấm**: nhiều lượt bấm mà ít kết quả thì ghi việc cần người vận hành kiểm ở trang đích hoặc khâu trả lời tin nhắn.
5. Kiểm video mỏi: lấy tỷ lệ bấm của video ở file tuần đầu nó chạy, so với kỳ này. Giảm từ 20%: ghi "đã mỏi" kèm hai con số và hai tên file. Chưa có file tuần đầu: ghi `chưa có dữ liệu`.
6. Gán đúng một kết luận cho mỗi chiến dịch và cho mỗi video:

   | Kết luận | Khi |
   |---|---|
   | SOÁT SỐ | Nghi đo lường sai, hoặc không đo được kết quả. Luôn ưu tiên kết luận này |
   | GIỮ | Chi phí mỗi kết quả không vượt mục tiêu. Hoặc chưa chi đủ 3 lần chi phí mục tiêu: ghi "chưa đủ chi để kết luận" |
   | CHỈNH | Đã chi đủ, chi phí mỗi kết quả vượt mục tiêu, video chưa mỏi. Nêu đúng một thứ cần đổi và ngày xem lại sau 3 đến 7 ngày |
   | THỬ | Video đã mỏi, hoặc đã CHỈNH một lần mà không đổi chiều. Đề xuất thay bằng video thử mới, nêu số sẽ xem |

7. Xu hướng: chỉ viết "tăng", "giảm" khi 3 file tuần liền cùng chiều. Ít hơn: ghi "chưa đủ 3 tuần".
8. Dòng nào cần đổi tiền, dừng hoặc thay video: ghi "có" ở cột "Cần đề xuất ngân sách", không ghi số tiền mới. Chưa có video thay: ghi cần `content` và `media` làm gì.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/doc-so-quang-cao-tiktok.md`:

```markdown
# Đọc số quảng cáo TikTok: từ [ngày] đến [ngày]

- Mã việc: [mã] · Kế hoạch: [đường dẫn] · Kỳ trước: [đường dẫn, hoặc "kỳ đầu"]
- File nguồn: [tên file trong brain/dau-vao/] · Cột có: [...] · Cột thiếu: [...]
- Kết quả cần đếm: [...] · Chi phí mục tiêu: [số tiền] · Ngưỡng đủ chi: [3 x chi phí mục tiêu]

## 1. Soát 4 tầng

| Chiến dịch | Đo lường | Phân phối | Video | Sau cú bấm |
|---|---|---|---|---|

## 2. Kết luận từng chiến dịch

| Chiến dịch | Chi tiêu | Kết quả | Chi phí mỗi kết quả | Kết luận | Căn cứ là số | Đổi đúng một thứ gì | Ngày xem lại | Cần đề xuất ngân sách |
|---|---|---|---|---|---|---|---|---|

## 3. Kết luận từng video

| Video | Chi tiêu | Tỷ lệ xem hết | Tỷ lệ bấm tuần đầu | Tỷ lệ bấm kỳ này | Kết quả | Kết luận | Căn cứ là số, ghi "đã mỏi" nếu có | Cần đề xuất ngân sách |
|---|---|---|---|---|---|---|---|---|

## 4. Xu hướng

[Số nào, từ 3 file nào. Hoặc "chưa đủ 3 tuần".]

## 5. Thiếu số, việc cần người vận hành kiểm, video cần làm mới

| Thiếu gì hoặc cần làm gì | Ai làm được |
|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đầu file có tên file nguồn, khoảng ngày, cột có và cột thiếu | Đúng dữ kiện |
| Mở file nguồn thấy đúng 3 con số bất kỳ lấy từ bảng 2 và bảng 3 | Đúng dữ kiện |
| Ô thiếu ghi `chưa có dữ liệu`, không ghi là kém, không ghi số 0 | Đúng dữ kiện |
| Chiến dịch, video chi dưới 3 lần chi phí mục tiêu không bị gọi là kém; không kết luận nào chỉ dựa trên lượt xem, lượt thích | Đúng dữ kiện |
| Mỗi chiến dịch và mỗi video có đúng một kết luận trong 4 loại, kèm con số làm căn cứ | Đúng đề |
| Video ghi "đã mỏi" đều kèm hai tỷ lệ bấm và hai tên file; mức giảm từ 20% | Đúng đề |
| Mỗi dòng CHỈNH đổi đúng một thứ và có ngày xem lại cách 3 đến 7 ngày | Dùng được ngay |
| Không có số tiền đề xuất mới; không có chữ "đã tắt", "đã tăng", "đã thay" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Mọi con số là số minh hoạ; chi phí mục tiêu 20.000đ một tin nhắn lấy từ kế hoạch đã duyệt, ngưỡng đủ chi 60.000đ.

| Video | Chi tiêu | Tỷ lệ bấm tuần đầu | Tỷ lệ bấm kỳ này | Kết quả | Kết luận | Căn cứ là số |
|---|---|---|---|---|---|---|
| Không phải do bạn pha dở | 540.000đ | 1,5% | 1,1% | 30 tin nhắn | THỬ | Đã mỏi: tỷ lệ bấm giảm 27% [hai file ngày 12-07 và 12-14]; 18.000đ một tin nhắn |
| Mua một ký dùng không kịp | 45.000đ | chưa có dữ liệu | 0,9% | 1 tin nhắn | GIỮ | Chưa đủ chi để kết luận: 45.000đ, ngưỡng 60.000đ |

Đạt vì: video mỏi có hai số và hai file; video chi ít không bị gọi là kém; kết luận dựa trên tin nhắn.

## Ví dụ không đạt

> Video pha phin đạt 80.000 lượt xem, hiệu quả rất cao, tăng tiền gấp ba. Video một ký mới 1 tin nhắn, tắt. Cộng cả lượt xem tự nhiên thì kênh đang lên mạnh.

Không đạt vì: coi lượt xem là kết quả; kết luận video chưa đủ chi; ra lệnh tăng tiền và tắt; trộn số tự nhiên vào số quảng cáo; không có file nguồn.

## Luật cứng

- Lượt xem, lượt thích không phải kết quả, kể cả khi video lên xu hướng. Chiến dịch không đo được kết quả thì kết luận SOÁT SỐ.
- 3 tuần liền cùng chiều mới gọi là xu hướng. Video mỏi xét riêng, bằng mức giảm 20% so với tuần đầu.
- Không có file thì ghi `chưa có dữ liệu`. Không ước lượng, không lấy trung bình ngành làm mốc so.

- Bản đọc số không đổi tiền, không thay video: mọi thay đổi đi qua `de-xuat-ngan-sach-tiktok` và `CHỜ DUYỆT`.



## Sau khi làm xong

Video có kết luận GIỮ hoặc THỬ: ghi câu mở đầu và số vào "Đề xuất sửa bộ não" của phiếu, để Content cập nhật `brain/wiki/ngan-hang-hook.md`.

---
Phỏng theo `21-audit-ads-performance` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
