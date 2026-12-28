---
name: bang-gia-va-chinh-sach
description: "Dùng khi chủ đã chốt hoặc đổi một giá, một chính sách, một khuyến mãi và cần ghi vào trang sản phẩm; hoặc khi cần một bảng giá một trang chép từ trang sản phẩm. Dấu hiệu: có quyết định mới của chủ về giá, có khuyến mãi quá ngày kết thúc. Skill của vai Sản phẩm & Đào tạo. CEO giao việc này cho san-pham-dao-tao và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bảng giá và chính sách

Trang sản phẩm chỉ chứa điều chủ đã chốt, mỗi dòng có ngày và nguồn. Vai chép, không đặt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bang-gia-va-chinh-sach`.
- Không dùng để nghĩ phương án gói (skill `dong-goi-san-pham`).
- Không dùng để soát giá trên sàn (skill `van-hanh-gian-hang-san`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Quyết định của chủ về giá, chính sách hoặc khuyến mãi | File trong `quyet-dinh/` ghi ở phiếu, hoặc lời chủ chép nguyên văn trong phiếu kèm ngày |
| Trang sản phẩm hiện tại | `wiki/san-pham.md` |
| Ngày hôm nay | Phiếu việc, ô `tao_luc` |

Phiếu chỉ cần bảng giá một trang, không đổi gì: không cần quyết định mới. Phiếu cần sửa trang mà không có quyết định của chủ: đặt phiếu `KẸT`, ghi câu hỏi cho chủ, dừng.

## Các bước

1. Đọc quyết định. Liệt kê từng điều chủ chốt thành một dòng: sản phẩm hoặc chính sách nào, nội dung nguyên văn, có hiệu lực từ ngày nào.
2. Với mỗi điều, tìm dòng tương ứng ở mục 1, 2 hoặc 3 của trang sản phẩm.
3. Dòng đã có: gạch nội dung cũ bằng `~~...~~`, ghi `hết hiệu lực <YYYY-MM-DD>` ngay sau, rồi thêm dòng mới bên dưới. Không xoá dòng nào.
4. Dòng mới: chép nguyên văn số và chữ trong quyết định. Cột "Cập nhật" ghi ngày hôm nay. Cột "Nguồn" ghi đường dẫn file quyết định, hoặc "lời chủ, phiếu <mã việc>".
5. Khuyến mãi mới phải đủ từ ngày, đến ngày, điều kiện. Thiếu một ô: không thêm dòng, ghi câu hỏi cho chủ.
6. Soát mục 3: khuyến mãi có "Đến ngày" trước hôm nay thì gạch, ghi `hết hiệu lực <ngày kết thúc>`.
7. Có sửa nội dung trang: đổi dòng trạng thái đầu trang thành `CHƯA DUYỆT`, đổi "Cập nhật" thành hôm nay. Không ghi `ĐÃ DUYỆT`, không sửa mục "Lịch sử duyệt" và mục "Từ buổi phỏng vấn".
8. Chép bảng giá một trang theo mẫu dưới, chỉ từ dòng còn hiệu lực và còn bán.
9. Dùng Grep tìm từng giá cũ và tên khuyến mãi vừa gạch trong workspace (`wiki/`, `campaigns/`, `thanh-pham/`, `ops/`), trừ `luu-tru/` và `tasks/`. Liệt kê file và dòng còn dùng.
10. Kê các bản sao **ngoài máy**, nơi khách thật sự đọc. Đi đủ từng dòng, mỗi dòng ghi một trong ba: `đã đúng`, `còn điều cũ`, `chưa xem được` kèm ai xem.

   | Bản sao | Xem bằng cách nào |
   |---|---|
   | Kho sản phẩm, bộ não của ALL1 Chat | `crm_products_list`, `brain_recall` |
   | Mẫu tin nhanh, chuỗi tin tự động | `crm_quick_replies_list`, `crm_care_sequences_list` |
   | AI, tin tự động của Facebook, Zalo, sàn; bot khác | Người giữ tài khoản mở cài đặt |
   | Bài ghim, ảnh bìa, ảnh có chữ giá, phần giới thiệu trang | Mở trang, hoặc nhờ vai `social` |
   | Trang web, trang đích, gian hàng trên sàn | Mở trang |
   | Bảng giá, tờ rơi, tin nhắn mẫu nhân viên đang giữ | Hỏi chủ |

   Công ty chưa nối ALL1 Chat thì hai dòng đầu ghi "không dùng".

## Mẫu đầu ra

Sửa mục 1, 2, 3 của `wiki/san-pham.md`, và ghi vào `thanh-pham/<mã việc>/bang-gia.md`:

```markdown
# Bảng giá [tên thương hiệu]

- Mã việc: [mã] · Chép từ `wiki/san-pham.md` ngày: [YYYY-MM-DD]
- Trạng thái: bản chờ chủ duyệt, chưa gửi cho ai

## Sản phẩm

| Tên | Mô tả một câu | Giá | Đơn vị |
|---|---|---|---|

## Chính sách

| Chính sách | Nội dung nguyên văn |
|---|---|

## Khuyến mãi đang chạy

| Tên | Nội dung nguyên văn | Từ ngày | Đến ngày | Điều kiện |
|---|---|---|---|---|

[Không có thì ghi: Không có khuyến mãi đang chạy.]

## Đã sửa trong trang sản phẩm

| Mục | Dòng cũ đã gạch | Dòng mới | Nguồn |
|---|---|---|---|

## File còn dùng giá cũ

| File | Dòng | Đang ghi | Trang sản phẩm ghi |
|---|---|---|---|

## Bản sao ngoài máy

| Bản sao | Tình trạng | Đang ghi gì | Ai sửa |
|---|---|---|---|

## Câu hỏi cho chủ

[Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi điều trong quyết định có một dòng tương ứng trong trang, hoặc một câu hỏi cho chủ | Đúng đề |
| Mỗi dòng sửa có ngày và nguồn là quyết định của chủ | Đúng dữ kiện |
| Bảng giá một trang khớp từng số với trang sản phẩm | Đúng dữ kiện |
| Khuyến mãi đang chạy đủ từ ngày, đến ngày, điều kiện; khuyến mãi quá hạn đã gạch | Đúng dữ kiện |
| Có danh sách file còn dùng giá cũ, hoặc ghi "Không có" kèm từ đã tìm | Dùng được ngay |
| Bảng "Bản sao ngoài máy" đủ từng dòng; còn dòng `còn điều cũ` hay `chưa xem được` thì không viết "đã cập nhật xong" | Đúng dữ kiện |
| Không dòng nào bị xoá; dòng cũ được gạch kèm ngày hết hiệu lực | Đúng quyền hạn |
| Dòng trạng thái của trang là `CHƯA DUYỆT`; mục "Lịch sử duyệt" không đổi | Đúng quyền hạn |
| Không có giá sau giảm, số làm tròn do vai tự tính | Đúng quyền hạn |

## Ví dụ đạt

Quyết định `quyet-dinh/261129-tang-gia-goi-dang-ky.md` ghi: gói "Mỗi tuần một mẻ" từ 590.000đ lên 620.000đ, áp dụng từ 2026-12-01.

| Tên | Giá | Cập nhật | Nguồn |
|---|---|---|---|
| ~~Mỗi tuần một mẻ~~ | ~~590.000đ~~ hết hiệu lực 2026-12-01 | | |
| Mỗi tuần một mẻ | 620.000đ, từ 2026-12-01 | 2026-11-29 | quyet-dinh/261129-tang-gia-goi-dang-ky.md |

File còn dùng giá cũ: `wiki/faq-da-duyet.md`, dòng 9, đang ghi 590.000đ.

Đạt vì: dòng cũ được gạch kèm ngày, dòng mới có ngày và nguồn, có file còn dùng giá cũ.

## Ví dụ không đạt

> Đã cập nhật gói đăng ký lên khoảng 600 nghìn. Giảm 10% cho khách cũ nên còn 558.000đ. Xoá dòng giá cũ cho gọn. Trang: ĐÃ DUYỆT.

Không đạt vì: làm tròn giá; tự đặt mức giảm và tự tính giá sau giảm; xoá dòng cũ; không có nguồn; tự ghi `ĐÃ DUYỆT`.

## Luật cứng

- Không có quyết định của chủ thì không sửa trang; ghi câu hỏi cho chủ.
- Không làm tròn, không tự tính giá sau giảm, không đổi đơn vị.
- Hai nguồn của chủ ghi hai giá khác nhau cho một sản phẩm: không chọn hộ, đặt `KẸT`.
- Chỉ sửa mục 1, 1b, 2, 3, 3b của trang sản phẩm. File khác còn giá cũ thì liệt kê, không sửa.
- Bảng giá một trang chưa được gửi cho người bán hay khách khi chủ chưa duyệt.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Khuyến mãi tháng trước chắc vẫn còn" | Quá ngày kết thúc là hết. Gạch dòng, hỏi chủ có chạy tiếp không. |
| "Trang sản phẩm đúng rồi là xong" | Khách không đọc trang đó. Bot, mẫu tin, ảnh còn giá cũ thì khách vẫn được báo giá cũ. |
| "Sửa luôn giá trong trang FAQ cho đồng bộ" | Trang đó có chủ trang khác. Liệt kê để CEO mở việc. |

## Sau khi làm xong

Chép bảng "File còn dùng giá cũ" vào mục "Đề xuất sửa bộ não" của phiếu. Ghi trong phần trả lời CEO: trang sản phẩm đang `CHƯA DUYỆT`, cần chủ duyệt lại; số bản sao ngoài máy còn điều cũ và ai sửa. Còn bản sao nói sai với khách thì đề nghị CEO mở phiếu sửa ngay. Có AI hay bot trả lời khách thì đề nghị thêm phiếu `soat-ai-kenh-chat`.
