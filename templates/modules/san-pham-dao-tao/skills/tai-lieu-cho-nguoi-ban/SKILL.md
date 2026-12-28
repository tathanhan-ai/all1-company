---
name: tai-lieu-cho-nguoi-ban
description: "Dùng khi người bán, cộng tác viên hoặc người vận hành ALL1 Chat cần một trang để nói đúng về một sản phẩm. Dấu hiệu: có người bán mới, người bán trả lời sai giá hoặc chính sách, sản phẩm vừa đổi giá. Skill của vai Sản phẩm & Đào tạo. CEO giao việc này cho san-pham-dao-tao và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Tài liệu cho người bán

Người bán đọc một lần là nói lại được, và mọi điều họ nói lại đều có trong bộ não.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: tai-lieu-cho-nguoi-ban`.
- Mỗi tài liệu một sản phẩm hoặc một gói. Nhiều sản phẩm thì nhiều phiếu.
- Không dùng cho kịch bản tư vấn theo hội thoại (vai `sale-cskh`).
- Không dùng để soạn câu trả lời mới cho câu hỏi chưa duyệt (skill `cau-hoi-thuong-gap-nhap`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Tên sản phẩm và ai sẽ đọc tài liệu | Phiếu việc |
| Mô tả, giá, chính sách, khuyến mãi còn hạn, điều không được nói | Mục 1 đến 4 của `wiki/san-pham.md` |
| Bằng chứng có cột "Được dùng công khai" ghi "có" | `wiki/bang-chung.md` |
| Câu hỏi và câu trả lời đã duyệt về sản phẩm này | `wiki/faq-da-duyet.md` |
| Giọng, cách xưng hô, từ cấm | `wiki/thuong-hieu.md` |

Sản phẩm không có trong trang sản phẩm, hoặc chưa có giá: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu bằng chứng hoặc thiếu câu đã duyệt thì vẫn viết, ô đó ghi `chưa có dữ liệu`.

## Các bước

1. Viết phần 1, "Là gì và cho ai": tối đa 2 câu, chép mô tả từ trang sản phẩm, nhóm khách lấy từ phiếu.
2. Viết phần 2, đúng 3 lợi ích. Mỗi lợi ích là một điều khách nhận được, kèm một dòng bằng chứng được dùng công khai và số dòng của nó. Không đủ bằng chứng: ghi `chưa có dữ liệu` ở ô bằng chứng.
3. Viết phần 3: chép nguyên văn giá, đơn vị, chính sách, khuyến mãi còn hạn kèm đến ngày. Ghi ngày chép.
4. Viết phần 4: chọn 5 câu khách hay hỏi có trong bảng đã duyệt, chép nguyên văn câu trả lời và số dòng. Chưa đủ 5 câu đã duyệt: dòng thiếu ghi `chưa có dữ liệu`.
5. Viết phần 5, "Điều không được nói": chép từ mục 4 trang sản phẩm và từ cấm trong trang thương hiệu.
6. Viết phần 6, "Khi nào chuyển chủ": khách hỏi điều ngoài tài liệu, nói đã được hứa giảm hoặc nhắc lại một mức giá sau khi đã nghe chưa có chương trình giảm, khiếu nại, hỏi về sức khoẻ hoặc pháp lý.
7. Viết 3 câu tự kiểm, mỗi câu có đáp án nằm trong tài liệu: một câu về giá, một câu về chính sách, một câu về điều không được nói.
8. Gom mọi ô `chưa có dữ liệu` thành câu hỏi cho chủ.
9. Đếm chữ phần gửi người bán (từ phần 1 đến 3 câu tự kiểm). Quá 450 chữ thì cắt câu giải thích, không cắt dữ kiện.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/tai-lieu-nguoi-ban.md`:

```markdown
# Tài liệu người bán: [tên sản phẩm]

- Mã việc: [mã] · Người đọc: [ai] · Chép từ bộ não ngày: [YYYY-MM-DD]
- Trạng thái: bản chờ chủ duyệt, chưa phát cho người bán

## 1. Là gì và cho ai

## 2. Ba lợi ích

| Lợi ích | Bằng chứng nguyên văn | Nguồn |
|---|---|---|

## 3. Giá và chính sách

| Mục | Nội dung nguyên văn | Nguồn |
|---|---|---|

## 4. Năm câu khách hay hỏi

| Khách hỏi | Trả lời nguyên văn đã duyệt | Số dòng trong FAQ |
|---|---|---|

## 5. Điều không được nói

## 6. Khi nào chuyển chủ

## Ba câu tự kiểm

| Câu hỏi | Đáp án | Nằm ở phần |
|---|---|---|

## Câu hỏi cho chủ (không gửi người bán)

[Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 6 phần và 3 câu tự kiểm; phần gửi người bán không quá 450 chữ | Đúng đề |
| Đúng 3 lợi ích và 5 dòng câu hỏi, dòng thiếu ghi `chưa có dữ liệu` | Đúng đề |
| Giá, chính sách, câu trả lời mẫu khớp nguyên văn bộ não | Đúng dữ kiện |
| Mỗi dữ kiện có nguồn; không còn `[GIẢ ĐỊNH]` trong phần gửi người bán | Đúng dữ kiện |
| Điều không được nói lấy từ mục 4 trang sản phẩm; không có từ cấm | Đúng thương hiệu |
| Đáp án của 3 câu tự kiểm tìm được trong tài liệu | Dùng được ngay |
| Bằng chứng là dòng được dùng công khai | Đúng quyền hạn |
| Không có câu hứa kết quả, không có câu nói về đối thủ | Đúng quyền hạn |

## Ví dụ đạt

Trích tài liệu gói "Sớm Mai" của Rang Sớm:

| Mục | Nội dung nguyên văn | Nguồn |
|---|---|---|
| Giá | 165.000đ một gói 250g | wiki/san-pham.md, mục 1 |
| Lịch rang | Rang thứ Ba và thứ Sáu | wiki/san-pham.md, mục 2 |
| Giao hàng | Giao trong 48 giờ sau khi rang, nội thành TP.HCM | wiki/san-pham.md, mục 2 |

Điều không được nói: "số 1", "ngon nhất", "cam kết".
Câu tự kiểm: Khách ở Hà Nội hỏi giao hàng, bạn làm gì? Đáp án: chính sách chỉ ghi nội thành TP.HCM, chuyển chủ (phần 6).

Đạt vì: từng dữ kiện khớp trang sản phẩm và có nguồn, câu tự kiểm có đáp án trong tài liệu.

## Ví dụ không đạt

> Sớm Mai là cà phê ngon nhất tầm giá, uống là tỉnh cả ngày. Giá khoảng 160 nghìn, khách chê đắt thì giảm 10%. Nếu khách nhắc Cà phê Phố, nói hàng bên đó để lâu trên kệ.

Không đạt vì: "ngon nhất" là từ cấm; "tỉnh cả ngày" là hứa kết quả; giá làm tròn sai; dạy người bán tự giảm giá; nói xấu đối thủ không có nguồn; không có phần nào trong 6 phần.

## Luật cứng

- Không dạy người bán hứa kết quả hay nói xấu đối thủ.
- Câu trả lời mẫu chỉ chép nguyên văn từ bảng đã duyệt. Không viết câu trả lời mới trong tài liệu này.
- Không dùng bằng chứng chưa được phép dùng công khai, không viết lại lời khách.
- Tài liệu chỉ phát cho người bán sau khi chủ duyệt. Vai không gửi cho ai.

## Sau khi làm xong

Câu khách hay hỏi mà chưa có câu trả lời đã duyệt: ghi vào mục "Đề xuất sửa bộ não" của phiếu để CEO mở việc `cau-hoi-thuong-gap-nhap`.

---
Phỏng theo `77-kich-ban-sale-chatbot` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
