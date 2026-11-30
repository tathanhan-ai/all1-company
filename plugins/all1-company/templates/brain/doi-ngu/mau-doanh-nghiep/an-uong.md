# Mẫu đội: Ăn uống

Ví dụ: quán cà phê, nhà hàng, tiệm bánh, quán ăn, đồ uống mang đi, bếp bán online trong khu vực.

## 1. Dấu hiệu nhận diện

- Có thực đơn; khách chủ yếu trong bán kính gần.
- Bán tại chỗ, mang đi, hoặc qua ứng dụng giao đồ ăn.
- Hình ảnh món và không gian quyết định phần lớn việc khách tới.

## 2. Vai module, theo thứ tự bật

| Thứ tự | Vai | Bật khi hồ sơ có | Chủ cần chuẩn bị |
|---|---|---|---|
| 1 | `web-seo` | Có địa chỉ quán; khách tìm trên bản đồ | Quyền quản trị hồ sơ doanh nghiệp trên Google, thực đơn, giờ mở cửa, ảnh thật |
| 2 | `seeding` | Có khách quen, người làm nội dung ẩm thực sẵn lòng hợp tác công khai | Danh sách người đồng ý, chính sách mời món, nhãn quảng cáo |
| 3 | `sale-cskh` | Có tin nhắn đặt bàn, đặt bánh, đặt tiệc hằng ngày | File xuất tin nhắn, thực đơn có giá, quy định đặt cọc |
| Sau 30 ngày | `facebook-ads` hoặc `tiktok-ads`, rồi `so-lieu` | Có ngân sách quảng cáo và người giữ tài khoản | Số liệu quảng cáo, doanh thu theo ngày |

Thường chưa cần: `google-ads`, `san-pham-dao-tao`, `tech`.

### Phòng gợi ý

Điểm xuất phát cho bước "Chia phòng" của skill `de-xuat-doi-hinh`. Chỉ ghi phòng có ít nhất một vai sẽ bật; số phòng tuỳ doanh nghiệp, thêm hay gộp theo hồ sơ.

| Phòng | Trưởng phòng | Thành viên | Người chấm trưởng phòng |
|---|---|---|---|
| Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content`, `social`, `seeding` | `ceo` |
| Hình ảnh và Video | `media` |  | `leader` |
| Khách và Địa phương | `web-seo` | `sale-cskh` | `leader` |
| Quảng cáo và Số liệu, sau 30 ngày | `so-lieu` | `facebook-ads` hoặc `tiktok-ads` | `ceo` |

Vai quảng cáo bật trước `so-lieu` thì tạm ở phòng Chiến lược và Nội dung.

## 3. Skill nên huấn luyện trước

`bo-nhan-dien-thuong-hieu`, `kich-ban-video-ngan`, `anh-bai-dang-banner`, `lich-noi-dung-tuan`, `phan-loai-binh-luan`.

## 4. Tuyến nội dung gợi ý

- Món: nguyên liệu, cách làm, món mới, món theo mùa.
- Không gian và con người: bếp, quầy, người pha, người phục vụ.
- Khoảnh khắc của khách, chỉ khi khách cho phép.
- Thông tin thực dụng: giờ mở cửa, chỗ gửi xe, đường tới, cách đặt.

## 5. Khung mục tiêu 6 dòng đầu tiên

1. Mục tiêu: [số khách, số đơn hoặc doanh thu] trong [số ngày], cho [khung giờ hoặc ngày vắng].
2. Sản phẩm: [một món hoặc một gói].
3. Khách: [nhóm khách], quanh [khu vực].
4. Kênh: [tối đa 2 kênh].
5. Ngân sách: [số tiền, hoặc 0đ].
6. Hạn và người duyệt: [ngày], [tên].

## 6. Số đo và file cần xuất

| Số đo | File chủ xuất vào `brain/dau-vao/` |
|---|---|
| Doanh thu theo ngày và khung giờ | File xuất từ máy bán hàng hoặc sổ thu |
| Đơn qua ứng dụng giao đồ ăn | File xuất của ứng dụng |
| Lượt xin chỉ đường, cuộc gọi, đánh giá mới | Ảnh chụp số liệu hồ sơ Google |
| Lượt lưu, lượt chia sẻ, bình luận hỏi địa chỉ | Số liệu kênh |

## 7. Phần cài thêm đáng xét

Mục "Web, trang đích, tìm kiếm địa phương" và "Dựng video và giọng đọc" trong `brain/doi-ngu/kho-skill-ngoai.md`.

## 8. Điều dễ sai

- Ảnh món không phải món thật của quán. Chỉ dùng ảnh trong mục tài nguyên được dùng.
- Giá, giờ mở cửa, khuyến mãi lệch với thực tế tại quán.
- Lời về sức khoẻ, giảm cân, chữa bệnh của món ăn.
- Mời người làm nội dung ăn thử mà bài không gắn nhãn quảng cáo.
- Dùng nhạc đang thịnh hành không có quyền dùng thương mại.
