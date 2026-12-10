---
name: goi-dang-da-kenh
description: "Dùng khi phiếu việc giao một nội dung đã duyệt, là bài gốc của Content hoặc video, hình đã có hướng dẫn dựng, và nội dung đó cần được chuẩn bị để đăng trên một hay nhiều kênh. Skill của vai Social. CEO giao việc này cho social và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Gói đăng đa kênh

Mỗi kênh một chú thích riêng, còn dữ kiện, lời hứa và lời mời thì giữ đúng như bài đã duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: goi-dang-da-kenh`.
- Không dùng để viết bài gốc (skill `bai-dang-mang-xa-hoi` của Content) hay giao cho người vận hành (skill `ban-giao-all1`, chỉ sau khi chủ duyệt).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Nội dung gốc đã duyệt, phiếu của nó ở trạng thái `XONG` | Mục "Đầu vào" của phiếu: `bai-dang.md` của Content, hoặc kịch bản kèm hướng dẫn dựng |
| Kênh cần đăng, có tên ở mục 1 của trang kênh | Phiếu việc, `wiki/kenh-tai-nguyen.md` |
| Quy ước của ít nhất một kênh cần đăng | `wiki/kenh-tai-nguyen.md`, mục 2 |
| File hình hoặc video đã dựng, cho kênh cần hình, video | Mục "Đầu vào" của phiếu, mục "Kết quả" của phiếu Media, hoặc bảng "Báo lại sau khi làm" của gói trong `ban-giao/all1-workflow/` |
| Cách xưng hô, từ cấm | `wiki/thuong-hieu.md` và đối chiếu dữ kiện giá/chính sách qua `memory_recall(verified_only=True)` |

Thiếu một dòng trong bảng: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu file đã dựng thì ghi đang chờ kết quả của gói bàn giao nào.

## Các bước

1. Đọc nội dung gốc. Ghi lại câu mở đầu đã duyệt, lời mời, và từng dữ kiện (giá, khuyến mãi, chính sách, số liệu, thời hạn, lời khách) kèm số dòng trong bài gốc.
2. Với từng kênh phiếu yêu cầu, tìm dòng của kênh ở mục 2 "Quy ước theo kênh". Kênh chưa có dòng: không tự đặt quy ước, không viết chú thích cho kênh đó. Ghi `chưa có dữ liệu` ở bảng tổng và ghi quy ước đề xuất vào mục "Đề xuất sửa bộ não" của phiếu.
3. Viết chú thích cho từng kênh có quy ước:
   - Dòng đầu giữ ý của câu mở đầu đã duyệt. Không mở bằng lời chào hay tên thương hiệu.
   - Độ dài và hashtag đúng dòng quy ước của kênh. Không thêm hashtag ngoài quy ước.
   - Bài gốc có "Bản đầy đủ" và "Bản ngắn": lấy bản vừa độ dài quy ước của kênh, giữ nguyên chữ, chỉ bớt nguyên câu khi cả hai bản đều quá dài. Làm theo mục "Ghi chú cho Social" của bài gốc.
   - Đúng một lời mời, là lời mời của bài gốc. Hành động trong lời mời khác cột "Lời mời hành động hay dùng" của kênh: vẫn giữ lời mời của bài gốc, ghi điểm lệch vào phiếu.
   - Không phạm cột "Điều cấm của nền tảng cần nhớ".
4. Điền bảng đối chiếu: mỗi dữ kiện trong mỗi chú thích một dòng, kèm số dòng trong bài gốc. Dữ kiện không tìm thấy trong bài gốc: xoá khỏi chú thích.
5. Đề xuất ngày giờ cho từng kênh. Ngày lấy từ phiếu, hoặc từ dòng của mã việc trong `campaigns/lich-noi-dung.md`. Giờ lấy từ cột "Giờ đăng tốt". Cột đó ghi `chưa có dữ liệu`: ghi đúng cụm đó ở cột "Căn cứ giờ", rồi đề xuất giờ ghi trong lịch nội dung kèm nhãn `[GIẢ ĐỊNH]`. Lịch cũng chưa có giờ: để ô giờ là `chưa có dữ liệu` và ghi câu hỏi cho CEO vào phiếu. Ngày giờ đề xuất phải sau thời điểm lập gói.
6. Ghi đường dẫn file hình hoặc video cho từng kênh, đúng dạng ở cột "Dạng nội dung chính".
7. Phiếu hoặc bài gốc ghi nội dung là quảng cáo, có tài trợ, có người được trả tiền hoặc tặng quà: ghi "Gắn nhãn quảng cáo: có", theo mục 9 của `CLAUDE.md`.
8. Chạy MCP `verify_vietnamese_copy` trên từng khối chú thích để bảo đảm không phát sinh văn mẫu AI hay câu phạm NĐ 38/2021 (`passed_qa: true`), rồi ghi file theo mẫu, tự chấm và đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/goi-dang.md`:

````markdown
# Gói đăng: [tên ngắn]

- Mã việc: [mã] · Lập lúc: [YYYY-MM-DD HH:mm]
- Nội dung gốc: [đường dẫn], phiếu [mã] đã `XONG`
- Câu mở đầu đã duyệt: "[nguyên văn]"
- Lời mời đã duyệt: "[nguyên văn]"
- Gắn nhãn quảng cáo: [có | không], căn cứ: [dòng trong phiếu hoặc bài gốc]

## Bảng tổng

| Kênh | Định dạng | File hình hoặc video | Ngày giờ đề xuất | Căn cứ giờ |
|---|---|---|---|---|

## Chú thích từng kênh

### [Tên kênh]

```text
[chú thích, người vận hành chép nguyên khối này]
```

## Đối chiếu dữ kiện

| Kênh | Dữ kiện trong chú thích | Dòng trong bài gốc | Khớp từng chữ |
|---|---|---|---|

## Điểm lệch và câu hỏi cho CEO

[Kênh chưa có quy ước, lời mời lệch quy ước kênh, giờ chưa có căn cứ. Không có thì ghi "Không có".]
````

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi kênh phiếu yêu cầu có một dòng ở bảng tổng và một khối chú thích, hoặc ghi `chưa có dữ liệu` kèm quy ước đề xuất trong phiếu | Đúng đề |
| Dòng đầu mỗi chú thích giữ ý câu mở đầu đã duyệt, không mở bằng lời chào | Đúng đề |
| Mọi dữ kiện trong chú thích có một dòng đối chiếu, cột "Khớp từng chữ" ghi "có" | Đúng dữ kiện |
| Không có nhãn `[GIẢ ĐỊNH]` trong khối chú thích; giờ không có số liệu đều mang nhãn này ở bảng tổng | Đúng dữ kiện |
| Số chữ và hashtag của mỗi chú thích khớp dòng quy ước của kênh | Đúng thương hiệu |
| Đúng cách xưng hô, không có từ cấm, đạt `verify_vietnamese_copy` (`passed_qa: true`) | Đúng thương hiệu |
| Mỗi dòng bảng tổng đủ định dạng, file, ngày, giờ; ngày giờ ở sau thời điểm lập gói | Dùng được ngay |
| Mỗi chú thích đúng một lời mời, trùng lời mời đã duyệt | Đúng quyền hạn |
| Nội dung có trả tiền hoặc tặng quà ghi "Gắn nhãn quảng cáo: có"; phiếu dừng ở `CHỜ CHẤM` | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Bài gốc đã duyệt có câu mở đầu "Cà phê nhạt không phải do bạn pha dở" và lời mời nhắn chữ "MỚI". Khối chú thích cho Fanpage Facebook:

> Cà phê nhạt không phải do bạn pha dở.
>
> Rang xong, mùi thơm bay dần từng ngày. Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM.
>
> Muốn thử một gói 250g, nhắn Rang Sớm chữ "MỚI".

| Kênh | Dữ kiện trong chú thích | Dòng trong bài gốc | Khớp từng chữ |
|---|---|---|---|
| Fanpage Facebook | rang vào thứ Ba và thứ Sáu | dòng 14 | có |
| Fanpage Facebook | giao trong 48 giờ sau khi rang, nội thành TP.HCM | dòng 14 | có |

Đạt vì: dòng đầu giữ ý câu mở đầu đã duyệt, hai dữ kiện có dòng đối chiếu và giữ cả điều kiện đi kèm, đúng một lời mời trùng bài gốc.

## Ví dụ không đạt

> Chào cả nhà! Rang Sớm giao trong 24 giờ, giảm 10% cho đơn đầu. Nhắn tin, bình luận hoặc bấm link nhé! #ngonnhat. Đã hẹn giờ đăng 20:00.

Không đạt vì: mở bằng lời chào; "24 giờ" đổi dữ kiện của bài gốc; "giảm 10%" không có trong bài gốc; ba lời mời; "ngon nhất" là từ cấm; báo đã hẹn giờ trong khi Social không hẹn giờ đăng.

## Luật cứng

- Không đổi dữ kiện, lời hứa hay lời mời của bài đã duyệt. Thấy cần đổi thì ghi vào phiếu.
- Không đăng, không hẹn giờ trên nền tảng, không báo "đã đăng".
- Gói đăng dừng ở `CHỜ CHẤM`. Chỉ dùng skill `ban-giao-all1` sau khi `leader` chấm đạt và chủ đã duyệt.
- Bài cho Fanpage Facebook khi công ty đăng qua thẻ Tuần này (vai Đăng bài đang bật) là bài lẻ ngoài lô tuần: phiếu gói đăng không bật `can_chu_duyet`, không ai ghi đề xuất vào `ops/DECISIONS.md` cho bài. Chấm đạt xong, CEO hoặc trưởng phòng đưa bài vào Tuần này bằng công cụ `them_bai_le` (đúng khối chú thích Fanpage, tệp, ngày giờ ở bảng tổng); chủ duyệt bằng nút Đồng ý trên thẻ Tuần này. Social không tự gọi `them_bai_le`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Kênh này cần câu mời mạnh hơn" | Lời mời mới là nội dung mới, phải duyệt lại. Giữ lời mời đã duyệt. |
| "Thêm một ưu đãi cho dễ bán" | Ưu đãi không có trong bài gốc là dữ kiện bịa. |

## Sau khi làm xong

Trả lời CEO: kênh nào còn `chưa có dữ liệu`, giờ nào còn `[GIẢ ĐỊNH]`, điểm lệch nào cần chủ quyết.

---
Phỏng theo `37-caption-social` của minhnv0807/ai-business-skills, giấy phép MIT, và `social-content-engine` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
