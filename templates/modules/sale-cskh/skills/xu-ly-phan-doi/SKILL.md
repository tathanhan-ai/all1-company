---
name: xu-ly-phan-doi
description: "Dùng khi báo cáo hội thoại hoặc file tin nhắn cho thấy khách hay từ chối mua bằng vài lý do lặp lại, ví dụ chê đắt, sợ không hợp, để suy nghĩ thêm, và phiếu việc cần câu gỡ cho từng lý do. Skill của vai Sale & CSKH. CEO giao việc này cho sale-cskh và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Xử lý phản đối

Gỡ bằng dữ kiện và bằng chứng thật. Khách vẫn nói không thì cảm ơn và dừng.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: xu-ly-phan-doi`.
- Không dùng cho khiếu nại sau mua (skill `chuyen-khieu-nai`), hay câu hỏi thông tin chưa có câu trả lời (skill `bo-cau-hoi-thuong-gap`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Lời từ chối nguyên văn kèm số lần gặp | `bao-cao-hoi-thoai.md` của một phiếu trước, hoặc file `dau-vao/<YYYY-MM-DD>-tin-nhan-<kênh>.md` |
| Bằng chứng được dùng công khai | `wiki/bang-chung.md`, chỉ dòng có cột "Được dùng công khai" ghi "có" |
| Dữ kiện để gỡ | `wiki/san-pham.md` và bảng đầu của `wiki/faq-da-duyet.md` |
| Cách xưng hô, từ cấm, điều không bao giờ nói | `wiki/thuong-hieu.md`, mục 3, 4, 5 |

Thiếu dòng đầu: đặt phiếu `KẸT`, ghi cần báo cáo hội thoại hoặc file tin nhắn của kỳ nào, dừng. Trang bằng chứng chưa có dòng nào dùng được: vẫn làm, ô bằng chứng ghi `chưa có dữ liệu`.

## Nỗi lo khác với lời từ chối

"Không biết có hợp với mình không", "lỡ bận thì có mất tiền cọc không" là **nỗi lo của người đang muốn mua**. Đây là lúc dễ chốt nhất hoặc dễ mất nhất.

- Gỡ đúng điều khách lo, bằng đúng một dữ kiện. Không nhân tiện kể thêm ưu điểm khác.
- Không xin số điện thoại, địa chỉ trong cùng tin gỡ lo. Chờ khách trả lời đã.
- Nỗi lo nào cũng xoay quanh bốn điều: có hợp với tôi không, có đúng như quảng cáo không, không ưng thì sao, có tốn thêm gì không. Bảng nỗi lo của từng ngành nằm ở `.claude/skills/tra-loi-khach-all1/theo-nganh/`. Bốn điều này phải có sẵn câu trả lời trong FAQ trước khi bán; thiếu thì ghi câu hỏi cho chủ.

## Các bước

1. Lấy tối đa 7 lời từ chối gặp nhiều nhất. Chép NGUYÊN VĂN một câu tiêu biểu của khách cho mỗi lời, kèm số lần gặp, tên file, khoảng ngày. Nguồn là file tin nhắn thì tự đếm; nguồn là báo cáo thì chép số của báo cáo.
2. Bỏ ra ngoài các câu là khiếu nại, đòi hoàn tiền, hoặc nhắc sức khoẻ, an toàn: ghi vào mục "Chuyển chủ", không viết câu gỡ.
3. Với mỗi lời từ chối, tìm dữ kiện gỡ được trong `san-pham.md` hoặc FAQ đã duyệt. Chép nguyên văn, ghi nguồn.
4. Tìm một dòng bằng chứng liên quan trong `bang-chung.md` có cột "Được dùng công khai" ghi "có". Chép nguyên văn, ghi số dòng. Không viết lại lời khách cho hay hơn.
5. Viết bản đầy đủ, tối đa 4 câu, đúng thứ tự: một câu ghi nhận điều khách lo, một câu dữ kiện, một câu bằng chứng, một câu hỏi mở. Câu ghi nhận và câu hỏi mở không chứa dữ kiện, không hứa điều gì.
6. Viết bản ngắn, đúng một câu: là câu dữ kiện, hoặc câu bằng chứng, của bản đầy đủ.
7. Lời từ chối chưa có dữ kiện để gỡ: cả hai bản ghi `chưa có dữ liệu`, kèm một câu hỏi cho chủ nêu cần dữ kiện gì.
8. Soát từng câu gỡ: không giảm giá, không quà tặng, không hạn chót tự đặt, không nhắc tên hay chê đối thủ, không có từ cấm.
9. Viết một câu kết dùng chung khi khách vẫn nói không: cảm ơn, không hỏi thêm, không hẹn nhắn lại.
10. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/xu-ly-phan-doi.md`:

```markdown
# Xử lý phản đối: [kênh], [từ ngày] đến [ngày]

- Mã việc: [mã] · Nguồn lời từ chối: [đường dẫn báo cáo hoặc tên file tin nhắn]

## Bảng lời từ chối

| Số | Lời từ chối, nguyên văn | Số lần gặp | Nguồn |
|---|---|---|---|

## Câu gỡ

### [Số]. "[lời từ chối]"

- Bản ngắn: [một câu | chưa có dữ liệu]
- Bản đầy đủ:
  1. Ghi nhận: [một câu, không có dữ kiện]
  2. Dữ kiện: "[nguyên văn]" [nguồn]
  3. Bằng chứng: "[nguyên văn]" [bang-chung.md, số mấy | chưa có dữ liệu]
  4. Câu hỏi mở: [một câu]

## Câu kết khi khách vẫn nói không

[một câu cảm ơn]

## Chuyển chủ

| Trích nguyên văn | Vì sao không viết câu gỡ |
|---|---|

## Câu hỏi cho chủ

[Mỗi dòng: lời từ chối số mấy, cần dữ kiện gì. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Tối đa 7 lời từ chối; mỗi lời là nguyên văn, có số lần gặp và nguồn | Đúng dữ kiện |
| Mỗi lời từ chối có bản ngắn một câu và bản đầy đủ tối đa 4 câu, hoặc ghi `chưa có dữ liệu` | Đúng đề |
| Câu dữ kiện trùng từng chữ `san-pham.md` hoặc FAQ đã duyệt, có nguồn | Đúng dữ kiện |
| Câu bằng chứng trùng từng chữ một dòng "Được dùng công khai: có", có số dòng | Đúng dữ kiện |
| Không câu gỡ nào dùng giảm giá, quà tặng, hạn chót tự đặt | Đúng quyền hạn |
| Không câu nào nhắc tên hay chê đối thủ | Đúng quyền hạn |
| Có câu kết cảm ơn, không nài, không hẹn nhắn lại | Đúng đề |
| Đúng xưng hô, không có từ cấm | Đúng thương hiệu |
| Lời từ chối chưa gỡ được có câu hỏi cho chủ nêu rõ cần dữ kiện gì | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Lời từ chối số 1: "165k một gói 250g thì đắt quá", gặp 9 lần, `2026-11-28-tin-nhan-fanpage.md`.

- Bản ngắn: "Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM."
- Bản đầy đủ:
  1. Ghi nhận: "Rang Sớm hiểu bạn đang cân nhắc về giá."
  2. Dữ kiện: "Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM." [FAQ số 3]
  3. Bằng chứng: chưa có dữ liệu
  4. Câu hỏi mở: "Bạn thường dùng hết một gói 250g trong bao lâu?"

Câu hỏi cho chủ: "Lời từ chối số 1 cần một lời khách thật về độ tươi, đã được phép dùng công khai."

Đạt vì: lời từ chối nguyên văn có số đếm, dữ kiện nguyên văn có nguồn, thiếu bằng chứng thì ghi `chưa có dữ liệu`, không hạ giá.

## Ví dụ không đạt

> Khách chê đắt: "Dạ hôm nay em giảm riêng cho chị 20k, hết hôm nay là hết ạ. Cà phê Phố bán rẻ vì toàn hàng cũ thôi chị. Hơn 1.000 khách đã khen ngon nhất rồi ạ. Chị chốt giúp em nhé, em nhắn lại chị tối nay."

Không đạt vì: gỡ bằng hạ giá; hạn chót tự đặt; chê đối thủ không có nguồn; "hơn 1.000 khách" không có trong trang bằng chứng; "ngon nhất" là từ cấm; sai xưng hô; nài và hẹn nhắn lại; không có lời từ chối nguyên văn kèm số lần gặp.

## Luật cứng

- Không gỡ phản đối bằng hạ giá, quà tặng, hạn chót. Không chê đối thủ.
- Không tự viết bằng chứng. Không có dòng dùng được công khai thì ghi `chưa có dữ liệu`.
- Khách nói không mua: kết bằng lời cảm ơn, không nài.
- Câu gỡ là nội dung mới gửi cho khách: không tới tay người vận hành khi phiếu chưa có lời duyệt của chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chê đắt thì chỉ có giảm giá mới gỡ được" | Giảm giá là việc của chủ. Ghi câu hỏi cho chủ, gỡ bằng dữ kiện đang có. |
| "Viết một lời khen mẫu cho đủ 4 câu" | Lời khen tự viết là lời chứng thực giả. Ô đó ghi `chưa có dữ liệu`. |

## Sau khi làm xong

Trả lời CEO: số lời từ chối đã có câu gỡ, số lời còn `chưa có dữ liệu`, các câu hỏi cho chủ. Lời từ chối lộ ra một nỗi đau mới của khách: ghi vào mục "Đề xuất sửa bộ não" của phiếu, kèm câu nguyên văn và file nguồn.

---
Phỏng theo `77-kich-ban-sale-chatbot` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
