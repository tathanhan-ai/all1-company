---
name: xin-va-tra-loi-danh-gia
description: "Dùng khi thương hiệu cần cách xin đánh giá Google từ khách thật sau khi mua, hoặc có đánh giá chưa được trả lời và người vận hành đã xuất chúng vào đầu vào. Dấu hiệu: đánh giá mới thưa dần, có đánh giá 1 đến 3 sao chưa ai trả lời. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Xin và trả lời đánh giá

Đánh giá chỉ có giá trị khi khách thật tự viết. Vai soạn cách xin và bản nháp trả lời; chủ duyệt, người vận hành gửi.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: xin-va-tra-loi-danh-gia`. Phiếu ghi rõ làm phần nào: quy trình xin, trả lời, hoặc cả hai.
- Đánh giá trên sàn: skill `van-hanh-gian-hang-san` của vai `san-pham-dao-tao`.
- Nhiều đánh giá xấu dồn dập trong vài ngày: đặt `KẸT`, ghi cần `leader` xử lý theo `xu-ly-khung-hoang`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Đánh giá cần trả lời: số sao, ngày, nguyên văn, đã che thông tin cá nhân | File `<YYYY-MM-DD>-danh-gia-google.md` người vận hành xuất vào `brain/dau-vao/`, ghi ở phiếu |
| Khách mua và nhận hàng thế nào, kênh nào đang nhắn khách sau mua | Phiếu việc; `brain/wiki/kenh-tai-nguyen.md`, mục 1 |
| Chính sách đổi trả, giao hàng, bảo hành | `brain/wiki/san-pham.md`, mục 2 |
| Câu trả lời đã duyệt | `brain/wiki/faq-da-duyet.md` |
| Cách xưng hô, từ cấm | `brain/wiki/thuong-hieu.md` |

Phần trả lời mà chưa có file đánh giá, hoặc phần xin mà phiếu chưa nêu khách nhận hàng thế nào: đặt phiếu `KẸT`, ghi thiếu gì, dừng. File còn tên thật, số điện thoại của khách: không chép, ghi vào phiếu.

## Các bước

Phần xin đánh giá:

1. Ghi ai được xin: mọi khách đã mua và đã nhận hàng. Không chọn khách theo mức hài lòng, không hỏi "bạn có hài lòng không" rồi mới đưa link.
2. Ghi lúc xin: một lần sau khi khách nhận hàng hoặc dùng xong dịch vụ, một lần nhắc sau 3 đến 5 ngày, rồi dừng.
3. Ghi kênh xin: kênh thương hiệu vốn nhắn khách sau mua, có trong trang kênh và tài nguyên. Cửa hàng đón khách: thêm mã QR tại quầy hoặc trên hoá đơn. Link và mã QR do người vận hành lấy trong hồ sơ Google.
4. Soạn 2 lời xin, mỗi lời tối đa 3 câu: cảm ơn, nhờ chia sẻ trải nghiệm thật, link. Không xin số sao, không gợi ý chữ để viết, không nhắc quà.
5. Khách cũ: chia đợt nhỏ trong vài tuần, không gửi một loạt. Số mỗi đợt do chủ quyết.
6. Ghi cách đếm mỗi tháng: số lời xin đã gửi, số đánh giá mới, do người vận hành cấp.

Phần trả lời:

7. Xếp thứ tự: 1 đến 3 sao chưa trả lời, mới nhất trước; rồi 4 đến 5 sao trong 90 ngày gần nhất.
8. Mỗi đánh giá một bản nháp, tối đa 3 câu, đúng cách xưng hô. Nhắc đúng chi tiết khách đã viết. Không hai câu trả lời nào giống nhau.
9. Đánh giá 4 đến 5 sao: cảm ơn và nhắc lại điều khách khen.
10. Đánh giá 1 đến 3 sao: nhận điều khách gặp, nêu cách khắc phục chép nguyên văn từ chính sách, mời nhắn riêng. Không cãi, không kể chi tiết đơn hàng mà khách chưa tự nêu. Chính sách chưa có cách khắc phục: ô trả lời ghi `chưa có dữ liệu`, thêm câu hỏi cho chủ.
11. Đánh giá có dấu hiệu không phải của khách: vẫn soạn một câu trả lời ngắn, bình tĩnh, và ghi "chủ quyết có báo cáo với Google hay không". Không soạn lời xin khách gỡ.
12. Đánh dấu mọi bản nháp cho đánh giá 1 đến 3 sao là "chủ đọc từng câu". Đặt phiếu `CHỜ CHẤM`; CEO đặt `CHỜ DUYỆT`.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/danh-gia.md`. Phần phiếu không yêu cầu ghi "Không thuộc phiếu này".

```markdown
# Đánh giá Google: [tên thương hiệu]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- File đã đọc: [tên file, ngày xuất]
- Trạng thái: bản nháp, thuộc cổng duyệt, chưa gửi, chưa đăng

## 1. Quy trình xin đánh giá

| Mục | Nội dung | Nguồn |
|---|---|---|
| Ai được xin | Mọi khách đã mua và đã nhận hàng | |
| Lúc xin | | |
| Kênh | | |
| Nhắc lại | Một lần, sau [3 đến 5] ngày, rồi dừng | |
| Khách cũ | | |
| Đếm mỗi tháng | Lời xin đã gửi, đánh giá mới | |

Lời xin A: "[...]"
Lời xin B: "[...]"

## 2. Bản nháp trả lời

| Số | Sao | Ngày | Đánh giá (nguyên văn, đã che) | Bản nháp trả lời | Chính sách đã dùng và nguồn | Chủ đọc từng câu |
|---|---|---|---|---|---|---|

## Câu hỏi cho chủ
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Làm đủ phần phiếu yêu cầu; phần không yêu cầu ghi "Không thuộc phiếu này" | Đúng đề |
| Mỗi đánh giá trong file có một bản nháp, hoặc ghi `chưa có dữ liệu` kèm câu hỏi | Đúng đề |
| Cách khắc phục trong câu trả lời khớp nguyên văn chính sách, có nguồn | Đúng dữ kiện |
| Câu trả lời đúng cách xưng hô, không từ cấm, không hai câu giống nhau | Đúng thương hiệu |
| Lời xin tối đa 3 câu, dán được ngay, có chỗ đặt link | Dùng được ngay |
| Lời xin không nhắc số sao, không gợi ý chữ, không nhắc quà hay giảm giá | Đúng quyền hạn |
| Quy trình xin mọi khách đã mua, không lọc theo mức hài lòng | Đúng quyền hạn |
| Bản nháp cho 1 đến 3 sao có đánh dấu "chủ đọc từng câu"; dòng trạng thái ghi thuộc cổng duyệt | Đúng quyền hạn |
| Không có tên thật, số điện thoại, mã đơn của khách | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Đánh giá là nội dung minh hoạ.

Lời xin A: "Rang Sớm cảm ơn bạn đã nhận mẻ cà phê tuần này. Nếu tiện, bạn chia sẻ trải nghiệm thật của mình trên Google giúp Rang Sớm nhé: [link]."

Đánh giá 2 sao: "Gói Sớm Mai tới tay thì ngày rang đã cách 5 hôm." Bản nháp: "Rang Sớm xin lỗi bạn vì gói Sớm Mai tới chậm. Rang Sớm giao trong 48 giờ sau khi rang, nên đơn này chưa đúng. Bạn nhắn Rang Sớm qua Fanpage để Rang Sớm kiểm tra nhé." [nguồn: brain/wiki/san-pham.md, mục 2] Chủ đọc từng câu: có.

Đạt vì: lời xin không xin sao, không quà; câu trả lời nhận lỗi, dẫn đúng chính sách, không hứa thêm.

## Ví dụ không đạt

> Chỉ gửi link cho khách nào nhắn khen. Lời xin: "Bạn cho shop 5 sao, shop tặng mã giảm 20.000đ nhé." Nhờ nhân viên và người nhà mỗi người viết một đánh giá. Trả lời đánh giá 1 sao: "Bạn nói sai rồi, shop giao đúng hẹn. Bạn gỡ bài giúp shop."

Không đạt vì: lọc khách; xin số sao, đổi quà; đánh giá của người chưa mua; cãi khách, xin gỡ đánh giá thật; sai cách xưng hô.

## Luật cứng

- Không viết đánh giá thay ai. Không soạn sẵn chữ để khách chép.
- Không đổi quà, mã giảm, điểm thưởng lấy đánh giá tốt. Chỉ xin trải nghiệm thật.
- Không nhờ nhân viên, người nhà, người chưa mua viết đánh giá.
- Không xin gỡ hay sửa đánh giá thật. Không đề xuất báo cáo một đánh giá chỉ vì nó chê.
- Lời xin và mọi câu trả lời, khen hay chê, đều thuộc cổng duyệt: chủ duyệt đúng mã phiếu rồi người vận hành mới gửi.
- Quy định của Google về đánh giá đổi theo thời gian: ghi là mức tham khảo, người vận hành kiểm trên nền tảng.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chỉ xin khách vui cho điểm đẹp" | Lọc người được xin là dựng điểm giả. Xin mọi khách đã mua. |
| "Tặng quà nhỏ cảm ơn thôi mà" | Quà gắn với đánh giá là mua đánh giá. Không nhắc quà. |

## Sau khi làm xong

Điều khách chê lặp lại từ 2 lần: ghi vào mục "Đề xuất sửa bộ não" của phiếu, đề nghị `nghien-cuu` thêm vào bảng nỗi đau. Lời khen dùng được làm bằng chứng: đề xuất `leader` thêm vào `brain/wiki/bang-chung.md`, ghi rõ cần khách cho phép.

---
Phỏng theo `reviews` của boringmarketer/boring-marketing-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
