# Mẫu đội: Bán hàng online

## 1. Dấu hiệu nhận diện

- Bán sản phẩm có sẵn, giao hàng đi xa.
- Kênh bán là Fanpage, TikTok, sàn thương mại điện tử, hoặc website có giỏ hàng.
- Khách hỏi qua tin nhắn trước khi mua.

## 2. Vai module, theo thứ tự bật

| Thứ tự | Vai | Bật khi hồ sơ có | Chủ cần chuẩn bị |
|---|---|---|---|
| 1 | `sale-cskh` | Tin nhắn khách hằng ngày | File xuất 2 tuần tin nhắn, bảng giá, chính sách đổi trả |
| 2 | `san-pham-dao-tao` | Từ 5 sản phẩm, hoặc có gian hàng trên sàn | Danh sách sản phẩm, giá đã chốt, ảnh gốc |
| 3 | `seeding` | Có khách cũ sẵn lòng giới thiệu, KOC hoặc cộng tác viên | Danh sách người đã đồng ý, ngân sách quà hoặc hoa hồng |
| Sau 30 ngày | `facebook-ads` hoặc `tiktok-ads`, rồi `so-lieu` | Có ngân sách quảng cáo hằng tháng và người giữ tài khoản | File xuất số liệu quảng cáo, doanh thu theo đơn |
| Khi cần | `san-xuat` | Cần ra video đều mà không có người dựng | Máy đã cài phần mềm dựng theo danh mục của vai |

Thường chưa cần: `google-ads`, `web-seo`, `tech`, trừ khi doanh thu chính đến từ website riêng.

### Phòng gợi ý

Điểm xuất phát cho bước "Chia phòng" của skill `de-xuat-doi-hinh`. Chỉ ghi phòng có ít nhất một vai sẽ bật; số phòng tuỳ doanh nghiệp, thêm hay gộp theo hồ sơ.

| Phòng | Trưởng phòng | Thành viên | Người chấm trưởng phòng |
|---|---|---|---|
| Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content`, `social`, `seeding` | `ceo` |
| Hình ảnh và Video | `media` | `san-xuat` khi bật | `leader` |
| Kinh doanh | `san-pham-dao-tao` | `sale-cskh` | `leader` |
| Quảng cáo và Số liệu, sau 30 ngày | `so-lieu` | `facebook-ads` hoặc `tiktok-ads` | `ceo` |

Vai quảng cáo bật trước `so-lieu` thì tạm ở phòng Chiến lược và Nội dung.

## 3. Skill nên huấn luyện trước

`quet-noi-dau`, `kich-ban-video-ngan`, `video-mot-khung-hinh`, `goi-dang-da-kenh`, `phan-loai-binh-luan`. Bật `sale-cskh` thì thêm `bo-cau-hoi-thuong-gap`, `kich-ban-tu-van-chot-don`.

## 4. Tuyến nội dung gợi ý

- Nỗi đau của khách và cách sản phẩm xử lý, kèm bằng chứng đã được phép dùng.
- Cách dùng, cách chọn, cách bảo quản.
- Hậu trường: đóng hàng, nguồn hàng, người làm.
- Trả lời câu hỏi thật của khách.

## 5. Khung mục tiêu 6 dòng đầu tiên

1. Mục tiêu: [số đơn hoặc doanh thu] từ [kênh] trong [số ngày].
2. Sản phẩm: [một sản phẩm chủ lực].
3. Khách: [nhóm khách trong `khach-hang.md`].
4. Kênh: [tối đa 2 kênh].
5. Ngân sách: [số tiền, hoặc 0đ].
6. Hạn và người duyệt: [ngày], [tên].

## 6. Số đo và file cần xuất

| Số đo | File chủ xuất vào `brain/dau-vao/` |
|---|---|
| Đơn đã có tiền về theo kênh | File đơn hàng của sàn hoặc sổ bán hàng |
| Tin nhắn hỏi mua và tỉ lệ thành đơn | File xuất tin nhắn hoặc ALL1 Chat |
| Lượt xem, lượt lưu, bình luận hỏi mua theo bài | Ảnh chụp hoặc file số liệu kênh |

Lượt xem không phải doanh thu. Chỉ tính đơn đã có tiền về.

## 7. Phần cài thêm đáng xét

Xem các mục "Dựng video và giọng đọc" và "Bán hàng, chăm sóc khách, sàn" trong `brain/doi-ngu/kho-skill-ngoai.md`.

## 8. Điều dễ sai

- Viết lời hứa về công dụng mà `san-pham.md` không có. Thực phẩm, mỹ phẩm, thực phẩm chức năng có quy định quảng cáo riêng: `leader` hỏi chủ trước khi duyệt.
- Dùng ảnh, lời khách khi chưa có dòng cho phép trong `bang-chung.md`.
- Giá trên bài lệch giá trên sàn. Giá chỉ lấy từ `san-pham.md`.
- Bật quảng cáo khi chưa có cách đếm đơn theo kênh.
