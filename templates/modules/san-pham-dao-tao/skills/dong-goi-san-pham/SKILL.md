---
name: dong-goi-san-pham
description: "Dùng khi phiếu việc cần phương án gộp các sản phẩm đang bán thành gói, combo hoặc gói đăng ký để chủ chọn và chốt giá. Dấu hiệu: chủ nói muốn bán theo bộ, muốn khách mua nhiều hơn một món, muốn có gói cho người mới. Skill của vai Sản phẩm & Đào tạo. CEO giao việc này cho san-pham-dao-tao và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Đóng gói sản phẩm

Một gói đáng bán khi nó bớt cho khách một việc có thật. Vai soạn gói, chủ đặt giá.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: dong-goi-san-pham`.
- Không dùng để ghi giá gói chủ đã chốt vào trang sản phẩm (skill `bang-gia-va-chinh-sach`).
- Không dùng cho đợt khuyến mãi của sàn (skill `van-hanh-gian-hang-san`).
- Chỉ muốn AI mời thêm một món lẻ sau khi khách chốt, không có giá gói: skill `ban-them-dung-luc` của Sale & CSKH.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Từ 2 sản phẩm còn bán, có giá, ngày cập nhật và nguồn | Mục 1 của `wiki/san-pham.md` |
| Chính sách giao hàng, đổi trả | Mục 2 của `wiki/san-pham.md` |
| Nỗi đau và điều e ngại có câu nguyên văn, có nguồn | Mục 2 và 3 của `wiki/khach-hang.md` |
| Lý do chủ muốn đóng gói, nhóm khách nhắm tới | Phiếu việc |

Thiếu một dòng trong bảng, hoặc trang còn ghi `chưa có dữ liệu` ở mục cần dùng: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Chép từ trang sản phẩm ra bảng món lẻ: tên, giá, đơn vị, nguồn. Chép nguyên văn từng số.
2. Chọn 2 đến 3 nỗi đau hoặc điều e ngại trong trang khách hàng mà một gói giải được. Chép câu nguyên văn và nguồn.
3. Với mỗi nỗi đau, soạn một phương án gói. Mỗi gói điền đủ 4 ô: tên, cho ai, gồm gì, bớt được việc gì cho khách.
4. Ở ô "bớt được việc gì", chọn đúng một trong bốn kiểu và viết thành một câu: khách đỡ phải chọn, khách có kết quả sớm hơn, khách đỡ công hơn, khách bớt lo mua sai. Câu này chỉ dùng dữ kiện có trong trang sản phẩm.
5. Tính tổng giá lẻ của gói, ghi rõ phép cộng. Ô "Giá gói" ghi `chưa có dữ liệu`. Có giá vốn thì ghi thêm giá sàn theo mục 9 của `.claude/skills/khung-ban-hang/cong-thuc-va-bang-tra.md`, để chủ khỏi chốt dưới mức lỗ.
6. Gói có quà, giới hạn số lượng hoặc thời hạn: chỉ ghi khi trang sản phẩm hoặc phiếu đã có. Chưa có thì đưa thành câu hỏi cho chủ.
7. Ghi câu hỏi cho chủ cho từng gói: giá gói, điều kiện, thời hạn, số lượng bán được thật.
8. Đặt tên gói bằng từ khách dùng (mục 4 trang khách hàng), đúng từ cấm trong `wiki/thuong-hieu.md`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/goi-san-pham.md`:

```markdown
# Phương án gói sản phẩm

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- Lý do đóng gói: [chép từ phiếu]

## Món lẻ đang bán

| Tên | Giá | Đơn vị | Nguồn |
|---|---|---|---|

## Phương án [A, B, C]

| Ô | Nội dung |
|---|---|
| Tên gói | |
| Cho ai | |
| Gồm gì | [món và số lượng] |
| Bớt được việc gì cho khách | [một câu] |
| Nỗi đau dẫn theo | "[câu nguyên văn]" [nguồn] |
| Tổng giá lẻ | [phép cộng] = [tổng] |
| Giá sàn, dưới mức này là lỗ | [phép cộng giá vốn, gói hàng, phí giao; hoặc: chưa có dữ liệu] |
| Giá gói | chưa có dữ liệu |
| Quà, thời hạn, số lượng | [đã chốt kèm nguồn, hoặc: chưa có dữ liệu] |

## Câu hỏi cho chủ

| Gói | Câu hỏi | Vì sao cần |
|---|---|---|
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có 2 đến 3 phương án, mỗi gói đủ 4 ô: tên, cho ai, gồm gì, bớt được việc gì | Đúng đề |
| Mỗi gói dẫn một nỗi đau hoặc điều e ngại có câu nguyên văn và nguồn | Đúng dữ kiện |
| Giá món lẻ khớp nguyên văn trang sản phẩm | Đúng dữ kiện |
| Tổng giá lẻ ghi rõ phép cộng, cộng lại ra đúng | Đúng dữ kiện |
| Tên gói không có từ cấm của thương hiệu | Đúng thương hiệu |
| Mỗi gói có ít nhất một câu hỏi cho chủ về giá gói | Dùng được ngay |
| Không có giá gói, khuyến mãi, quà tặng do vai tự đặt | Đúng quyền hạn |
| Không có câu khan hiếm hay giá trị quà không có nguồn | Đúng quyền hạn |

## Ví dụ đạt

| Ô | Nội dung |
|---|---|
| Tên gói | Thử hai vị |
| Cho ai | Người mới pha tại nhà, chưa biết hợp vị nào |
| Gồm gì | 1 gói Sớm Mai 250g, 1 gói Đậm Đà 250g |
| Bớt được việc gì cho khách | Đỡ phải chọn: thử cả rang vừa và rang đậm trong một lần mua |
| Nỗi đau dẫn theo | "Mua một ký dùng không kịp, để lâu mất mùi" [nguồn: wiki/khach-hang.md, mục 2] |
| Tổng giá lẻ | 165.000đ + 120.000đ = 285.000đ |
| Giá gói | chưa có dữ liệu |

Đạt vì: đủ 4 ô, nỗi đau có nguồn, hai giá lẻ khớp trang sản phẩm, giá gói để chủ chốt.

## Ví dụ không đạt

> Combo Siêu Tiết Kiệm: 2 gói chỉ 249.000đ, tặng phin trị giá 150.000đ. Chỉ còn 20 suất, cam kết ngon nhất.

Không đạt vì: giá gói và quà do vai tự đặt; giá trị quà không có giá bán thật; "chỉ còn 20 suất" là khan hiếm không có nguồn; "cam kết", "ngon nhất" là từ cấm; không nói gói cho ai, không dẫn nỗi đau.

## Luật cứng

- Không ghi giá gói, mức giảm, quà tặng do mình nghĩ ra, kể cả ở dạng gợi ý trong ngoặc.
- Không tạo khan hiếm giả. Không ghi giá trị quà tặng khi quà không có giá bán thật trong trang sản phẩm.
- Không lấy giá của đối thủ làm mốc cho giá gói.
- Gói chỉ vào `wiki/san-pham.md` sau khi chủ chốt giá, qua một phiếu `bang-gia-va-chinh-sach`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Gói thì phải rẻ hơn mua lẻ, ghi giảm 10% cho chủ dễ hình dung" | Con số gợi ý sẽ bị chép thành giá. Ghi tổng giá lẻ và câu hỏi. |
| "Thêm quà cho gói có sức hút" | Quà là chi phí của chủ. Hỏi chủ có quà gì, giá bán bao nhiêu. |

## Sau khi làm xong

Chép các câu hỏi cho chủ vào mục "Kết quả" của phiếu để CEO hỏi. Không sửa trang sản phẩm trong việc này.

---
Phỏng theo `offers` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
