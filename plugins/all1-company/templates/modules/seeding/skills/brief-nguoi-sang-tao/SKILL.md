---
name: brief-nguoi-sang-tao
description: "Dùng khi chủ đã chốt hợp tác với một KOC, KOL, cộng tác viên hoặc một khách thật, và phiếu việc cần bản mô tả công việc để gửi cho đúng người đó trước khi họ làm nội dung. Skill của vai Seeding & Cộng đồng. CEO giao việc này cho seeding và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bản mô tả công việc cho người sáng tạo

Đặt hàng rào, không đặt lời vào miệng: người sáng tạo tự nói bằng lời của họ, trong phạm vi dữ kiện thật và điều không được nói.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: brief-nguoi-sang-tao`.
- Không dùng khi chưa chốt người (skill `tuyen-koc-cong-tac-vien`), hay khi cần kịch bản cho kênh của thương hiệu (skill `kich-ban-video-ngan` của Content).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Người đã chốt, định dạng, số nội dung, hạn, tiền hoặc quà, quyền dùng lại nội dung | Mục "Chủ duyệt" hoặc "Yêu cầu" của phiếu, nguyên văn lời chủ |
| Dữ kiện sản phẩm, điều không được nói về sản phẩm | `brain/wiki/san-pham.md`, mục 1, 2 và 4 |
| Giọng, từ cấm, điều không bao giờ nói | `brain/wiki/thuong-hieu.md`, mục 3, 4 và 5 |
| Nỗi đau của khách mà nội dung nhắm tới | `brain/wiki/khach-hang.md`, mục 2 |

Thiếu một dòng, hoặc dòng đầu thiếu một trong 6 điều: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Không tự điền điều chủ chưa chốt.

## Các bước

1. Viết vấn đề sản phẩm giải quyết thành một câu, dùng câu nguyên văn của khách ở mục 2 của `khach-hang.md` kèm nguồn.
2. Chọn tối đa 3 ý chính. Mỗi ý một dòng, không viết thành lời thoại.
3. Viết đúng một lời mời hành động.
4. Chép nguyên văn vào bảng dữ kiện: tên, giá, chính sách liên quan, kèm nguồn. Không làm tròn, không diễn giải.
5. Liệt kê điều không được nói: chép từ mục 5 của `thuong-hieu.md` và mục 4 của `san-pham.md`. Thêm 3 dòng cố định: không hứa kết quả, không nói đã dùng khi chưa dùng, không nhắc tên đối thủ.
6. Ghi 3 yêu cầu bắt buộc: gắn nhãn quảng cáo hoặc tài trợ theo cách nền tảng cho phép; nói rõ có hợp tác ngay đầu nội dung; gửi bản xem trước 2 ngày trước khi đăng.
7. Chép điều chủ đã duyệt vào bảng thoả thuận: định dạng, số nội dung, hạn, tiền hoặc quà, quyền dùng lại. Chép đúng từng chữ, ghi nguồn là phiếu.
8. Phiếu không ghi người này đã dùng sản phẩm chưa: ghi `chưa có dữ liệu` ở ô đó và một câu hỏi cho chủ. Người chưa dùng thì bản mô tả ghi "dùng sản phẩm trước khi làm nội dung".
9. Người đã chốt là khách thật được mời: bỏ mục ý chính, chỉ giữ 3 câu hỏi gợi mở (trước khi dùng gặp gì, dùng thực tế ra sao, sau đó thế nào), bảng dữ kiện, điều không được nói, và câu "có nhận quà thì nói rõ".
10. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/brief-nguoi-sang-tao.md`:

```markdown
# Bản mô tả công việc: [tên kênh của người sáng tạo], [sản phẩm]

- Mã việc: [mã] · Nhóm: [được trả tiền hoặc tặng quà | khách thật được mời]
- Đã dùng sản phẩm: [có, nguồn | chưa | chưa có dữ liệu]
- Vấn đề sản phẩm giải quyết: [một câu] · Lời khách: "[nguyên văn]" [nguồn]

## Ý chính, tối đa 3

1. [một dòng]

## Lời mời hành động

[đúng một lời mời]

## Dữ kiện được dùng, chép nguyên văn

| Dữ kiện | Nguồn |
|---|---|

## Điều không được nói

- [chép từ trang thương hiệu và trang sản phẩm, kèm nguồn]
- Không hứa kết quả. Không nói đã dùng khi chưa dùng. Không nhắc tên đối thủ.

## Yêu cầu bắt buộc

- Gắn nhãn quảng cáo hoặc tài trợ theo cách nền tảng cho phép.
- Nói rõ có hợp tác với [thương hiệu] ngay đầu nội dung.
- Gửi bản xem trước 2 ngày trước khi đăng, tức trước [YYYY-MM-DD].

## Thoả thuận chủ đã duyệt

| Mục | Nội dung nguyên văn | Nguồn |
|---|---|---|
| Định dạng và số nội dung | | |
| Hạn đăng | | |
| Tiền hoặc quà | | |
| Quyền dùng lại nội dung | | |

## Câu hỏi cho chủ

[Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Tối đa 3 ý chính, đúng một lời mời hành động | Đúng đề |
| Không có đoạn lời thoại viết sẵn từng chữ | Đúng quyền hạn |
| Dữ kiện sản phẩm khớp nguyên văn trang sản phẩm, có nguồn | Đúng dữ kiện |
| Điều không được nói có đủ các dòng của mục 5 trang thương hiệu và mục 4 trang sản phẩm | Đúng thương hiệu |
| Có đủ 3 yêu cầu bắt buộc: gắn nhãn, nói rõ hợp tác, bản xem trước có ngày | Đúng quyền hạn |
| Hạn, định dạng, tiền, quyền dùng lại khớp từng chữ điều chủ đã duyệt | Đúng quyền hạn |
| Không có yêu cầu khen điều chưa trải nghiệm | Đúng quyền hạn |
| Người sáng tạo đọc xong làm được, không ô nào còn trống | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, một kênh TikTok pha phin, được tặng 1 gói Sớm Mai (chủ đã duyệt trong phiếu).

- Vấn đề: cà phê mua về thơm vài hôm rồi nhạt. Lời khách: "Mua cà phê siêu thị về, thơm được ba hôm rồi nhạt như nước lã".
- Ý chính: 1. Ngày rang quyết định mùi thơm. 2. Mua vừa đủ dùng. 3. Trải nghiệm thật của bạn với gói đã nhận.
- Lời mời: nhắn Rang Sớm để hỏi lịch rang.
- Dữ kiện: "Sớm Mai", 250g, Arabica Cầu Đất, rang vừa, 165.000đ; rang thứ Ba và thứ Sáu [nguồn: brain/wiki/san-pham.md].
- Không được nói: "số 1", "ngon nhất", "cam kết".
- Bắt buộc: gắn nhãn tài trợ; mở đầu nói rõ được Rang Sớm tặng sản phẩm; gửi bản xem trước trước 2026-12-06.

Đạt vì: 3 ý, một lời mời, dữ kiện nguyên văn có nguồn, đủ 3 yêu cầu bắt buộc, không có lời thoại.

## Ví dụ không đạt

> Bạn đọc đúng đoạn này: "Mình uống Rang Sớm 3 năm rồi, ngon nhất Sài Gòn, uống là tỉnh cả ngày." Đừng nói được tặng, quay như tự mua. Thù lao 1 triệu, Rang Sớm được dùng video mãi mãi.

Không đạt vì: viết lời thoại từng chữ; bắt nói đã dùng 3 năm khi chưa dùng; "ngon nhất" là từ cấm; hứa kết quả; bảo giấu quan hệ; thù lao và quyền dùng lại do vai tự đặt.

## Luật cứng

- Không viết lời thoại từng chữ. Chỉ đặt ý chính và điều không được nói.
- Không yêu cầu khen điều chưa trải nghiệm hay nói đã dùng khi chưa dùng.
- Không bỏ, không làm nhẹ 3 yêu cầu bắt buộc, kể cả khi phiếu yêu cầu. Gặp yêu cầu đó: đặt `KẸT`, ghi lý do.
- Tiền, quà, hạn, quyền dùng lại chỉ chép từ lời chủ đã duyệt. Bản này không phải hợp đồng.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Viết sẵn lời cho họ đỡ nói sai" | Lời viết sẵn là lời của thương hiệu đội tên người khác. Hàng rào là đủ. |
| "Gắn nhãn thì ít người xem" | Nhãn là điều kiện để nội dung được đăng, không phải tuỳ chọn. |

## Sau khi làm xong

Trả lời CEO: đường dẫn file, các câu hỏi cho chủ. Bản mô tả dùng tên một người thật và nêu cam kết hợp tác, nên luôn qua chủ duyệt; người thật gửi sau khi có gói bàn giao.

---
Phỏng theo `06-brief-ugc-egc` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
