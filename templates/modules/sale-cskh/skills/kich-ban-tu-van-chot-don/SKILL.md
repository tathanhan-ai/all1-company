---
name: kich-ban-tu-van-chot-don
description: "Dùng khi phiếu việc cần một kịch bản trả lời tin nhắn riêng của khách, đi từ lúc khách nhắn câu đầu tiên tới lúc chốt đơn hoặc chuyển cho người thật, để người vận hành và ALL1 Chat dùng. Skill của vai Sale & CSKH. CEO giao việc này cho sale-cskh và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kịch bản tư vấn chốt đơn

Trả lời đúng điều khách hỏi bằng câu đã duyệt, và chỉ chốt khi khách đã tỏ ý muốn mua.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: kich-ban-tu-van-chot-don`.
- Không dùng để gỡ lời từ chối (skill `xu-ly-phan-doi`), xử lý khiếu nại (skill `chuyen-khieu-nai`), hay trả lời bình luận công khai (skill `phan-loai-binh-luan` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Ít nhất 5 câu trả lời đã duyệt, còn hiệu lực | `wiki/faq-da-duyet.md`, bảng đầu |
| Bảng sản phẩm, chính sách, khuyến mãi đang chạy | `wiki/san-pham.md`, mục 1, 2, 3 |
| Cách xưng hô, từ cấm | `wiki/thuong-hieu.md`, mục 3 và 4 |
| Ai nhận khi chuyển người thật | Phiếu việc, hoặc mục 4 của `wiki/kenh-tai-nguyen.md` |

Thiếu một trong ba dòng đầu, hoặc mục cần dùng còn ghi `chưa có dữ liệu`: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu dòng cuối: ghi `chưa có dữ liệu` ở chặng 6 và một câu hỏi cho chủ.

## Các bước

1. Viết đủ 6 chặng theo đúng thứ tự: chào, hỏi nhu cầu, gợi ý sản phẩm, trả lời câu hỏi, chốt đơn, chuyển người thật. Mỗi chặng có điều kiện bắt đầu và ít nhất một câu mẫu.
2. Chặng 1, chào: tin mở đầu nói rõ đây là trợ lý tự động của thương hiệu và nêu cách gặp người thật. Không chứa dữ kiện.
3. Chặng 2, hỏi nhu cầu: hỏi trước câu hỏi then chốt (mục 1b của `san-pham.md`, chưa có thì lấy ở `.claude/skills/tra-loi-khach-all1/theo-nganh/`: câu mà khách trả lời xong là chọn giúp được), tối đa thêm một câu nữa, mỗi câu hỏi một điều. Khách đã hỏi giá thì báo giá trước rồi mới hỏi. Không hỏi số điện thoại, địa chỉ ở chặng này.
4. Chặng 3, gợi ý: tối đa 2 sản phẩm còn bán. Tên, mô tả, giá chép NGUYÊN VĂN từ mục 1 của `san-pham.md`, ghi nguồn.
5. Chặng 4, trả lời câu hỏi: lập bảng các câu khách hay hỏi. Mỗi câu trả lời chép nguyên văn một dòng còn hiệu lực của `faq-da-duyet.md`, ghi số dòng. Câu hỏi chưa có trong FAQ: ghi "chuyển người thật" và thêm một dòng vào bảng "Câu hỏi chưa có câu trả lời được duyệt".
6. Chặng 5, chốt đơn: chỉ bắt đầu khi khách có một trong 4 dấu hiệu: hỏi cách đặt, hỏi cách thanh toán, xin giao hàng, hoặc **đã trả lời câu hỏi then chốt và không còn nêu nỗi lo nào**. Khách hỏi giá, hỏi còn hàng, hỏi tên sản phẩm là đang tìm hiểu: quay về chặng 4. Khách đang nêu một nỗi lo: gỡ xong nỗi lo đó đã, không chốt trong cùng một tin. Câu chốt chọn giúp khách một loại cụ thể, nhắc giá nguyên văn, rồi chỉ xin phần thông tin còn thiếu để chốt (nơi nhận, ngày giờ, người liên hệ, tuỳ ngành).
7. Chặng 6, chuyển người thật: liệt kê dấu hiệu chuyển, gồm khiếu nại, hoàn tiền, đổi trả, hàng lỗi, sức khoẻ, an toàn, khách nói đã được hứa giảm hoặc nhắc lại một mức giá sau khi đã nghe chưa có chương trình giảm, câu hỏi ngoài FAQ, khách đòi gặp người. Câu báo khách chỉ nói đã chuyển và ai sẽ trả lời, không hứa thời hạn ngoài chính sách.
8. Thêm chặng kết khi khách nói không mua: một câu cảm ơn, không hỏi thêm. Khách im lặng không phải là nói không: việc nhắc lại thuộc skill `cham-khach-im-lang`.
9. Câu do bạn tự viết (chào, hỏi lại, chuyển, cảm ơn) không chứa giá, chính sách, khuyến mãi, lời hứa. Ghi "không có dữ kiện" ở cột nguồn.
10. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/kich-ban-tu-van.md`:

```markdown
# Kịch bản tư vấn: [kênh nhắn tin]

- Mã việc: [mã] · Dùng cho: [người vận hành | ALL1 Chat | cả hai]
- Người nhận khi chuyển: [tên trong `wiki/kenh-tai-nguyen.md` | chưa có dữ liệu]

## 6 chặng

| Chặng | Bắt đầu khi | Câu mẫu | Nguồn |
|---|---|---|---|
| 1. Chào | Khách nhắn tin đầu | [có câu nói rõ là trợ lý tự động] | không có dữ kiện |
| 2. Hỏi nhu cầu | | | không có dữ kiện |
| 3. Gợi ý, tối đa 2 sản phẩm | | | [san-pham.md, mục 1] |
| 4. Trả lời câu hỏi | | Xem bảng dưới | |
| 5. Chốt đơn | Khách hỏi cách đặt, cách thanh toán, xin giao, hoặc đã trả lời câu hỏi then chốt và hết lo | | |
| 6. Chuyển người thật | Xem danh sách dưới | | không có dữ kiện |
| Kết khi khách không mua | Khách nói không mua | [một câu cảm ơn] | không có dữ kiện |

## Chặng 4: câu hỏi và câu trả lời

| Khách hỏi | Trả lời nguyên văn | Nguồn |
|---|---|---|
| | | [FAQ số mấy | chuyển người thật, đã ghi bảng chờ duyệt] |

## Chặng 6: dấu hiệu chuyển người thật

- [mỗi dòng một dấu hiệu]

## Câu hỏi cho chủ

[Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 6 chặng đúng thứ tự, mỗi chặng có điều kiện bắt đầu và câu mẫu | Đúng đề |
| Chặng gợi ý có tối đa 2 sản phẩm, đều còn bán | Đúng đề |
| Mọi câu có dữ kiện trùng từng chữ FAQ đã duyệt hoặc trang sản phẩm, có ghi nguồn | Đúng dữ kiện |
| Tin mở đầu nói rõ là trợ lý tự động và có cách gặp người thật | Đúng quyền hạn |
| Chặng chốt chỉ bắt đầu bằng 4 dấu hiệu; không có câu chốt ở chặng 1 đến 4 | Đúng quyền hạn |
| Mỗi câu mẫu một ý, khoảng 30 chữ, đọc gọn trên điện thoại | Dùng được ngay |
| Không có câu giảm giá, tặng quà, khan hiếm, hứa ngoài trang sản phẩm | Đúng quyền hạn |
| Danh sách chuyển người thật có khiếu nại, hoàn tiền, sức khoẻ, được hứa giảm hoặc nhắc lại một mức giá, câu hỏi ngoài FAQ | Dùng được ngay |
| Đúng xưng hô, không có từ cấm | Đúng thương hiệu |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, tin nhắn Fanpage.

| Chặng | Bắt đầu khi | Câu mẫu | Nguồn |
|---|---|---|---|
| 1 | Tin đầu | "Chào bạn, đây là trợ lý tự động của Rang Sớm. Cần gặp người thật, bạn nhắn chữ NGƯỜI." | không có dữ kiện |
| 2 | Sau lời chào | "Bạn pha phin hay pha giấy lọc?" | không có dữ kiện |
| 3 | Khách nói pha phin | "Đậm Đà, Robusta Đắk Lắk, rang đậm, gói 250g, 120.000đ." | san-pham.md, mục 1 |
| 4 | Khách hỏi "bao giờ nhận được" | "Rang Sớm rang vào thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM." | FAQ số 3 |
| 5 | Khách hỏi "đặt thế nào" | "Bạn lấy 1 gói Đậm Đà 250g, 120.000đ. Bạn gửi Rang Sớm tên và địa chỉ nhận hàng nhé." | san-pham.md, mục 1 |

Đạt vì: tin đầu nói rõ là trợ lý tự động, dữ kiện nguyên văn kèm nguồn, chỉ chốt sau khi khách hỏi cách đặt.

## Ví dụ không đạt

> Khách: "Sớm Mai giá sao shop?" Trả lời: "Dạ 165k ạ, hôm nay giảm còn 150k, chỉ còn 3 gói cuối, chị cho em xin số điện thoại chốt đơn luôn nhé. Cam kết ngon nhất."

Không đạt vì: khách mới hỏi giá đã chốt; "giảm còn 150k" không có trong trang sản phẩm; "còn 3 gói cuối" là khan hiếm không có nguồn; giá viết khác nguyên văn; sai xưng hô; "cam kết", "ngon nhất" là từ cấm; không nói rõ là trợ lý tự động.

## Luật cứng

- Không chốt sớm. Không tạo khan hiếm, hạn chót không có trong `san-pham.md`.
- Không viết câu giảm giá, tặng quà, hoàn tiền, hứa thời hạn. Khách xin giảm giá: nói hiện chưa có chương trình giảm; khách nhắc lại một mức giá mà vẫn muốn mua thì chuyển người thật.
- Không sửa chữ của câu đã duyệt cho mượt. Cần câu khác thì ghi vào bảng chờ duyệt.
- Kịch bản thuộc cổng duyệt: không tạo gói cho ALL1 Chat khi phiếu chưa có lời duyệt của chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Khách hỏi giá là sắp mua rồi, chốt luôn" | Hỏi giá là đang tìm hiểu. Trả lời giá, rồi chờ dấu hiệu đặt hàng. |
| "Thêm chút ưu đãi cho dễ chốt" | Ưu đãi là việc của chủ. Ghi câu hỏi cho chủ vào phiếu. |

## Sau khi làm xong

Trả lời CEO: đường dẫn file, số câu hỏi đã ghi vào bảng chờ duyệt, câu hỏi cho chủ. CEO đặt `CHỜ DUYỆT` sau khi chấm chéo đạt. Chủ duyệt rồi mới tạo gói theo skill `ban-giao-all1`.

---
Phỏng theo `77-kich-ban-sale-chatbot` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
