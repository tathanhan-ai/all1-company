---
name: bai-dang-mang-xa-hoi
description: "Dùng khi phiếu việc cần một bài đăng dạng chữ cho mạng xã hội, viết mới từ một nỗi đau của khách hoặc từ một kịch bản đã duyệt, chưa chia theo kênh. Skill của vai Content. CEO giao việc này cho content và dùng danh sách kiểm ở đây để chấm, không tự viết."
user-invocable: false
---

# Bài đăng mạng xã hội

Một bài gốc chỉ mang một nỗi đau, một ý chính và một lời mời, viết một lần ở hai độ dài để Social chỉnh cho từng kênh.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bai-dang-mang-xa-hoi`.
- Không dùng cho chú thích riêng từng kênh, hashtag, giờ đăng (skill `goi-dang-da-kenh` của Social), kịch bản video (skill `kich-ban-video-ngan`), hoặc đổi một nội dung đã duyệt sang dạng khác mà không thêm ý mới (skill `tai-che-noi-dung`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Một nỗi đau kèm câu nguyên văn của khách và nguồn | Phiếu việc, `brain/wiki/khach-hang.md` mục 2, hoặc kịch bản ghi ở mục "Đầu vào" của phiếu |
| Giọng nói, cách xưng hô, từ cấm | `brain/wiki/thuong-hieu.md` |
| Dữ kiện sản phẩm cho lời mời | `brain/wiki/san-pham.md` |
| Câu mở đầu đã có cho nỗi đau này | `brain/wiki/ngan-hang-hook.md`. Chưa có câu nào thì viết mới ở bước 2 |

Thiếu một trong ba dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Phiếu giao viết từ một kịch bản mà phiếu của kịch bản đó chưa có lời duyệt của chủ ở mục "Chủ duyệt": cũng đặt `KẸT`.

## Các bước

1. Viết ý chính thành một câu dưới 15 chữ. Một chữ là một tiếng, cách nhau bằng dấu cách. Phiếu giao viết từ một kịch bản: chép nỗi đau, ý chính và lời mời của kịch bản đó.
2. Chọn câu mở đầu. Tìm trong `brain/wiki/ngan-hang-hook.md` các dòng cùng mã nỗi đau có trạng thái `đã duyệt` hoặc `chưa dùng`.
   - Có: dùng một câu, ghi mã HK của câu đó.
   - Không có: viết mới 2 phương án thuộc 2 kiểu khác nhau trong ba kiểu lời khách, nói ngược, kết quả trước. Đề xuất một, nêu lý do trong một câu.
   - Câu mở đầu tối đa 20 chữ, đứng một mình vẫn hiểu bài nói về gì, không chào hỏi, không mở bằng tên thương hiệu.
3. Viết thân bài 2 đến 3 ý, mỗi ý một đoạn 1 đến 3 câu, các đoạn cách nhau một dòng trống. Thứ tự: vì sao khách gặp nỗi đau này, việc người đọc tự làm được ngay, thương hiệu giải quyết thế nào. Dùng con số có nguồn thay cho tính từ.
4. Viết đúng một lời mời, là một hành động cụ thể. Dữ kiện về sản phẩm chép nguyên từ `brain/wiki/san-pham.md`. Lời khen, số liệu, chứng nhận chỉ lấy dòng trong `brain/wiki/bang-chung.md` có cột "Được dùng công khai" ghi "có".
5. Ghép thành bản đầy đủ, 120 đến 250 chữ. Đếm và ghi số chữ.
6. Rút thành bản ngắn, tối đa 60 chữ: giữ câu mở đầu, ý quan trọng nhất của thân bài và lời mời. Bản ngắn không có ý hoặc dữ kiện nào ngoài bản đầy đủ.
7. Đọc lại cả hai bản và bỏ: hashtag, giờ đăng, lời nhắc riêng một kênh như "link ở bio", biểu tượng dùng làm gạch đầu dòng, lối viết mỗi dòng một câu suốt cả bài, câu kêu gọi tương tác rỗng như "Bạn thấy sao?".
8. Điền bảng "Dữ kiện đã dùng": mọi giá, chính sách, số liệu, lời khách có trong hai bản, kèm nguồn.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/bai-dang.md`:

```markdown
# Bài đăng: [tên ngắn]

- Mã việc: [mã] · Viết từ: [nỗi đau, hoặc kịch bản của mã việc nào]
- Nỗi đau: "[câu nguyên văn của khách]" [nguồn: đường dẫn hoặc link] · Mã nỗi đau: [mã, hoặc chưa có dữ liệu]
- Ý chính: [một câu]
- Lời mời: [một lời mời]

## Câu mở đầu

| Mã | Kiểu | Câu |
|---|---|---|
| [mã HK, hoặc A] | | |
| [B] | | |

Dùng: [mã], vì [một câu].

## Bản đầy đủ ([số] chữ)

[câu mở đầu]

[ý 1]

[ý 2]

[ý 3, hoặc bỏ dòng này]

[lời mời]

## Bản ngắn ([số] chữ)

[câu mở đầu, một ý, lời mời]

## Dữ kiện đã dùng

| Dữ kiện | Nguồn |
|---|---|

## Ghi chú cho Social

[Điều cần giữ khi chỉnh cho từng kênh. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Câu đầu tiên gọi đúng nỗi đau, không chào hỏi, không mở bằng tên thương hiệu | Đúng đề |
| Đủ hai bản có ghi số chữ: bản đầy đủ 120 đến 250 chữ, bản ngắn tối đa 60 chữ | Đúng đề |
| Hai bản cùng câu mở đầu, cùng ý chính, cùng lời mời; bản ngắn không có ý nào ngoài bản đầy đủ | Đúng đề |
| Câu mở đầu có mã HK trong ngân hàng, hoặc có 2 phương án mới thuộc 2 kiểu khác nhau kèm đề xuất | Đúng đề |
| Thân bài 2 đến 3 ý, không đoạn nào quá 3 câu, các đoạn cách nhau một dòng trống | Dùng được ngay |
| Không có hashtag, giờ đăng, lời nhắc riêng một kênh | Dùng được ngay |
| Mọi dữ kiện trong hai bản đều nằm trong bảng "Dữ kiện đã dùng" kèm nguồn | Đúng dữ kiện |
| Đúng cách xưng hô, không có từ cấm | Đúng thương hiệu |
| Đúng một lời mời; không hứa kết quả, không nêu hạn chót hoặc số lượng còn lại khi trang sản phẩm không ghi | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, bản ngắn 55 chữ, câu mở đầu kiểu "Lời khách".

> "Mua cà phê siêu thị về, thơm được ba hôm rồi nhạt như nước lã."
>
> Cà phê rang xong là mùi thơm bay dần từng ngày. Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM.
>
> Muốn thử một gói 250g, nhắn Rang Sớm chữ "MỚI".

Đạt vì: mở bằng lời khách, trong 60 chữ, lịch rang và thời gian giao chép đủ cả điều kiện "nội thành TP.HCM" từ trang sản phẩm, một lời mời, không hashtag.

## Ví dụ không đạt

> Xin chào cả nhà! Rang Sớm tự hào là cà phê ngon nhất, cam kết thơm suốt 30 ngày. Giảm 20% đến hết Chủ nhật, chỉ còn 10 suất! Nhắn tin, bình luận và bấm link ở bio nhé. #caphe #rangsom

Không đạt vì: mở bằng lời chào; "ngon nhất" và "cam kết" là từ cấm; "thơm suốt 30 ngày", "giảm 20%", "chỉ còn 10 suất" không có trong trang sản phẩm; ba lời mời cùng lúc; hashtag và "link ở bio" là việc của Social; không có bản ngắn và bảng dữ kiện.

## Luật cứng

- Không có nỗi đau kèm nguồn thì không viết.
- Giá, quà, chính sách chép nguyên văn từ `brain/wiki/san-pham.md`, kèm cả điều kiện đi theo. Khuyến mãi quá ngày kết thúc thì không nhắc.
- Không tự viết lời chứng thực. Lời khách chỉ lấy từ bộ não và đã bỏ thông tin nhận dạng.
- Không viết chú thích riêng từng kênh, hashtag, giờ đăng. Điều cần dặn Social thì ghi ở "Ghi chú cho Social".
- Bài dừng ở `CHỜ CHẤM`. Không tự chuyển cho Social hoặc Media.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thêm sẵn hashtag cho Social đỡ việc" | Quy ước từng kênh nằm ở `brain/wiki/kenh-tai-nguyen.md`, do Social giữ. Bài gốc có hashtag sẽ phải sửa hai lần. |
| "Chưa đủ 120 chữ, thêm một ưu điểm nữa" | Ưu điểm không có trong `brain/` là bịa. Thêm một việc người đọc tự làm được. |

## Sau khi làm xong

Cập nhật `brain/wiki/ngan-hang-hook.md` theo skill `ngan-hang-hook`: thêm các câu mở đầu vừa viết mới và ghi rõ câu nào được đề xuất; với câu dùng lại từ ngân hàng, ghi thêm mã việc này vào cột "Mã việc" của dòng đó.

---
Phỏng theo `37-caption-social` của minhnv0807/ai-business-skills, giấy phép MIT, và `social` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
