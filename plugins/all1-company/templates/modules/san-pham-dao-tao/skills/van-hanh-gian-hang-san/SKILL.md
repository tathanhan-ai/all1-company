---
name: van-hanh-gian-hang-san
description: "Dùng khi thương hiệu bán trên sàn như Shopee, TikTok Shop, Lazada và cần soát trang sản phẩm trên sàn so với bộ não, chuẩn bị một đợt khuyến mãi của sàn, hoặc soạn câu trả lời cho đánh giá của khách. Dấu hiệu: người vận hành gian hàng vừa xuất file vào đầu vào. Skill của vai Sản phẩm & Đào tạo. CEO giao việc này cho san-pham-dao-tao và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Vận hành gian hàng trên sàn

Gian hàng phải nói đúng như trang sản phẩm. Vai soát và soạn; người vận hành gian hàng thao tác sau khi chủ duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: van-hanh-gian-hang-san`. Phiếu ghi rõ làm phần nào: soát trang, chuẩn bị đợt khuyến mãi, trả lời đánh giá.
- Không dùng để tính lãi lỗ từng đơn, phí sàn, điểm hoà vốn (vai `so-lieu`).
- Không dùng cho quảng cáo trên sàn (các vai quảng cáo) hay mở gian hàng mới (skill `thiet-lap-kenh` của Social).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Nội dung trang sản phẩm trên sàn: tên, giá, mô tả, chính sách hiển thị | File người vận hành gian hàng xuất vào `brain/dau-vao/`, ghi ở phiếu |
| Đánh giá của khách, đã che thông tin cá nhân | File trong `brain/dau-vao/`, ghi ở phiếu |
| Thông tin đợt khuyến mãi của sàn: tên, ngày, điều kiện tham gia | Phiếu việc hoặc file trong `brain/dau-vao/` |
| Giá, chính sách, khuyến mãi chủ đã chốt | `brain/wiki/san-pham.md` |
| Cách xưng hô, từ cấm | `brain/wiki/thuong-hieu.md` |

Phần nào phiếu yêu cầu mà chưa có file: đặt phiếu `KẸT`, ghi cần file loại nào, của sàn nào, từ ngày nào tới ngày nào, dừng. File còn tên thật, số điện thoại của khách: không chép, ghi vào phiếu.

## Các bước

1. Ghi lên đầu thành phẩm: tên từng file đã đọc, ngày xuất, sàn nào.
2. Soát trang: với mỗi sản phẩm, so tên, giá, đơn vị, chính sách giao hàng và đổi trả trên sàn với trang sản phẩm. Mỗi chỗ lệch một dòng. Sản phẩm khớp hết cũng ghi một dòng "khớp".
3. Sản phẩm có trên sàn mà không có trong trang sản phẩm, hoặc ngược lại: ghi thành chỗ lệch.
4. Đợt khuyến mãi: lập bảng sản phẩm dự kiến tham gia, giá đã chốt của từng món, điều kiện của sàn chép nguyên văn từ file.
5. Liệt kê các mã giảm và khuyến mãi có thể áp cùng lúc lên một đơn: của sàn, của gian hàng, khuyến mãi đang chạy ở mục 3 trang sản phẩm. Không tính giá cuối.
6. Mức phí sàn chỉ ghi khi có trong file đối soát, kèm ngày của file. Không có: ghi `chưa có dữ liệu`. Dòng lãi lỗ từng đơn ghi "cần bảng của `so-lieu`".
7. Ghi câu hỏi cho chủ: sản phẩm nào tham gia, giá khuyến mãi, số lượng, có cho chồng mã không.
8. Đánh giá: soạn câu trả lời nháp cho từng đánh giá, tối đa 3 câu. Đánh giá khen: cảm ơn, nhắc đúng điều khách nói. Đánh giá chê: nhận điều khách gặp, nêu cách khắc phục chép từ chính sách, mời nhắn riêng để xử lý.
9. Đánh giá chê mà chính sách chưa có cách khắc phục: ô câu trả lời ghi `chưa có dữ liệu`, thêm câu hỏi cho chủ.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/van-hanh-gian-hang.md`. Phần phiếu không yêu cầu thì ghi "Không thuộc phiếu này".

```markdown
# Vận hành gian hàng: [sàn]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- File đã đọc: [tên file, ngày xuất]
- Trạng thái: bản chờ chủ duyệt, chưa thao tác gì trên sàn

## 1. Chỗ lệch giữa sàn và trang sản phẩm

| Sản phẩm | Mục | Sàn đang ghi | Trang sản phẩm ghi | Nguồn |
|---|---|---|---|---|

## 2. Đợt khuyến mãi: [tên, từ ngày, đến ngày]

| Sản phẩm | Giá đã chốt | Điều kiện của sàn | Giá khuyến mãi |
|---|---|---|---|
| | | | chưa có dữ liệu |

Mã và khuyến mãi có thể chồng nhau:

| Loại | Nội dung nguyên văn | Nguồn |
|---|---|---|

- Phí sàn: [mức, tên file đối soát, ngày; hoặc: chưa có dữ liệu]
- Lãi lỗ từng đơn: cần bảng của `so-lieu`

## 3. Câu trả lời đánh giá, bản nháp

| Số | Số sao | Đánh giá (nguyên văn, đã che) | Câu trả lời nháp | Chính sách đã dùng và nguồn |
|---|---|---|---|---|

## Câu hỏi cho chủ
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Làm đủ các phần phiếu yêu cầu; phần không yêu cầu ghi "Không thuộc phiếu này" | Đúng đề |
| Mỗi chỗ lệch ghi sản phẩm, sàn đang ghi gì, trang sản phẩm ghi gì | Đúng dữ kiện |
| Mức phí sàn chỉ lấy từ file đối soát, có ngày; không có ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Cách khắc phục trong câu trả lời đánh giá chê khớp nguyên văn chính sách | Đúng dữ kiện |
| Câu trả lời đánh giá đúng cách xưng hô, không có từ cấm | Đúng thương hiệu |
| Mỗi đánh giá có một câu trả lời nháp hoặc ghi `chưa có dữ liệu` kèm câu hỏi | Dùng được ngay |
| Không có mã giảm, giá khuyến mãi do vai tự đặt | Đúng quyền hạn |
| Câu trả lời đánh giá không tranh cãi, không xin đổi đánh giá lấy quà | Đúng quyền hạn |
| Không có tên thật, số điện thoại, địa chỉ của khách | Đúng quyền hạn |

## Ví dụ đạt

| Sản phẩm | Mục | Sàn đang ghi | Trang sản phẩm ghi | Nguồn |
|---|---|---|---|---|
| Đậm Đà 250g | Giá | 125.000đ | 120.000đ | File 2026-11-28-shopee-san-pham.md; brain/wiki/san-pham.md, mục 1 |

Đánh giá 2 sao: "Nhận hàng thấy ngày rang cách 5 hôm." Câu trả lời nháp: "Rang Sớm xin lỗi bạn vì gói cà phê tới chậm hơn lịch. Rang Sớm giao trong 48 giờ sau khi rang, nên đơn này chưa đúng. Bạn nhắn Rang Sớm mã đơn để Rang Sớm kiểm tra nhé."

Đạt vì: chỗ lệch có đủ ba ô và nguồn; câu trả lời nhận lỗi, dẫn đúng chính sách, không hứa đền bù ngoài chính sách.

## Ví dụ không đạt

> Giá trên sàn ổn. Đợt 12.12 nên giảm 20% và tạo mã RANGSOM30. Phí sàn khoảng 10%. Trả lời đánh giá 2 sao: "Bạn sửa lên 5 sao, shop tặng một gói Đậm Đà nhé."

Không đạt vì: không ghi chỗ lệch nào kèm số; tự đặt mức giảm và mã; phí sàn không có file và ngày; đổi quà lấy 5 sao; sai cách xưng hô.

## Luật cứng

- Không mua đánh giá, không viết đánh giá giả, không tặng quà đổi 5 sao, không nhờ người quen đặt đơn để lên hạng.
- Đổi giá, đăng ký chương trình, trả lời đánh giá đều thuộc cổng duyệt. Vai không thao tác trên sàn.
- Không ghi một mức phí sàn nào từ trí nhớ hay từ web. Phí đổi liên tục.
- Không tính giá sau khi chồng mã. Liệt kê mã và hỏi chủ.

## Sau khi làm xong

Chỗ lệch do trang sản phẩm sai, không phải sàn sai: ghi vào mục "Đề xuất sửa bộ não" của phiếu, kèm nguồn. Cần lãi lỗ từng đơn: ghi trong phần trả lời CEO rằng cần một phiếu cho `so-lieu`.

---
Phỏng theo `76-van-hanh-san-tmdt` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
