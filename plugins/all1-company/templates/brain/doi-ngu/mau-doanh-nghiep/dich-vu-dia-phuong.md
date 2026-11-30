# Mẫu đội: Dịch vụ địa phương

Ví dụ: spa, nha khoa, phòng tập, sửa chữa, giặt là, studio, cho thuê, dịch vụ tận nhà.

## 1. Dấu hiệu nhận diện

- Khách phải tới nơi, hoặc thợ tới nhà khách.
- Phục vụ trong một khu vực địa lý.
- Khách tìm trên Google, bản đồ, hoặc hỏi người quen; có đặt lịch.

## 2. Vai module, theo thứ tự bật

| Thứ tự | Vai | Bật khi hồ sơ có | Chủ cần chuẩn bị |
|---|---|---|---|
| 1 | `web-seo` | Có địa chỉ hoặc khu vực phục vụ; khách tìm trên Google, bản đồ | Quyền quản trị hồ sơ doanh nghiệp trên Google, địa chỉ, giờ mở cửa, ảnh thật |
| 2 | `sale-cskh` | Có tin nhắn, cuộc gọi đặt lịch hằng ngày | File xuất tin nhắn, bảng giá dịch vụ, quy định đặt và huỷ lịch |
| 3 | `seeding` | Có khách cũ sẵn lòng giới thiệu | Danh sách khách đồng ý, chính sách quà giới thiệu |
| Sau 30 ngày | `google-ads` hoặc `facebook-ads`, rồi `so-lieu` | Có ngân sách quảng cáo và người giữ tài khoản | File xuất số liệu, sổ lịch hẹn |

Thường chưa cần: `tiktok-ads`, `san-pham-dao-tao`, `tech`.

### Phòng gợi ý

Điểm xuất phát cho bước "Chia phòng" của skill `de-xuat-doi-hinh`. Chỉ ghi phòng có ít nhất một vai sẽ bật; số phòng tuỳ doanh nghiệp, thêm hay gộp theo hồ sơ.

| Phòng | Trưởng phòng | Thành viên | Người chấm trưởng phòng |
|---|---|---|---|
| Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content`, `social`, `seeding` | `ceo` |
| Hình ảnh và Video | `media` |  | `leader` |
| Khách và Địa phương | `web-seo` | `sale-cskh` | `leader` |
| Quảng cáo và Số liệu, sau 30 ngày | `so-lieu` | `google-ads` hoặc `facebook-ads` | `ceo` |

Vai quảng cáo bật trước `so-lieu` thì tạm ở phòng Chiến lược và Nội dung.

## 3. Skill nên huấn luyện trước

`quet-noi-dau`, `bai-dang-mang-xa-hoi`, `anh-bai-dang-banner`, `phan-loai-binh-luan`. Bật `web-seo` thì thêm `ho-so-google-doanh-nghiep`, `xin-va-tra-loi-danh-gia`.

## 4. Tuyến nội dung gợi ý

- Trước và sau, chỉ khi khách cho phép bằng văn bản và ngành được phép đăng.
- Quy trình làm việc, tiêu chuẩn vệ sinh, tay nghề.
- Câu hỏi thật của khách về giá, thời gian, bảo hành.
- Con người và địa điểm: đội ngũ, không gian, đường tới.

## 5. Khung mục tiêu 6 dòng đầu tiên

1. Mục tiêu: [số lịch hẹn hoặc cuộc gọi] trong [số ngày].
2. Dịch vụ: [một dịch vụ chủ lực].
3. Khách: [nhóm khách], ở [khu vực].
4. Kênh: [hồ sơ Google, Fanpage, Zalo].
5. Ngân sách: [số tiền, hoặc 0đ].
6. Hạn và người duyệt: [ngày], [tên].

## 6. Số đo và file cần xuất

| Số đo | File chủ xuất vào `brain/dau-vao/` |
|---|---|
| Lịch hẹn đã tới và đã trả tiền | Sổ lịch hẹn, sổ thu |
| Cuộc gọi, tin nhắn, lượt xin chỉ đường | File hoặc ảnh chụp số liệu hồ sơ Google |
| Số đánh giá mới và điểm trung bình | Ảnh chụp hoặc file xuất đánh giá |
| Thời gian trả lời tin nhắn đầu tiên | File xuất tin nhắn |

## 7. Phần cài thêm đáng xét

Mục "Web, trang đích, tìm kiếm địa phương" trong `brain/doi-ngu/kho-skill-ngoai.md`.

## 8. Điều dễ sai

- Tên, địa chỉ, số điện thoại ghi khác nhau giữa các nơi. Chỉ lấy từ `ho-so-doanh-nghiep.md`.
- Đánh giá giả, đổi quà lấy đánh giá tốt: không làm, kể cả khi chủ yêu cầu.
- Dịch vụ y tế, thẩm mỹ, sức khoẻ có quy định quảng cáo riêng: `leader` hỏi chủ về giấy phép trước khi duyệt bài.
- Ảnh khách hàng khi chưa có văn bản cho phép.
- Trả lời đánh giá xấu khi đang nóng. Đây là việc thuộc cổng duyệt.
