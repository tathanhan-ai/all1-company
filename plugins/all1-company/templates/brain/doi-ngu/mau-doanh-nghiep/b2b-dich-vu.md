# Mẫu đội: Dịch vụ cho doanh nghiệp

Ví dụ: agency, tư vấn, kế toán, thiết kế, xây dựng, vận chuyển, cung cấp nguyên liệu, giải pháp cho doanh nghiệp.

## 1. Dấu hiệu nhận diện

- Khách là doanh nghiệp; nhiều người cùng quyết định.
- Chu kỳ bán dài: gặp, báo giá, đàm phán, hợp đồng.
- Số khách ít, giá trị mỗi hợp đồng lớn.

## 2. Vai module, theo thứ tự bật

| Thứ tự | Vai | Bật khi hồ sơ có | Chủ cần chuẩn bị |
|---|---|---|---|
| 1 | `san-pham-dao-tao` | Có nhiều gói dịch vụ, hoặc có người bán cần tài liệu | Mô tả gói, khung giá đã chốt, dự án đã làm được phép nêu |
| 2 | `web-seo` | Khách tìm hiểu qua website trước khi liên hệ | Website hiện có, quyền quản trị, hồ sơ năng lực |
| 3 | `sale-cskh` | Có yêu cầu báo giá đều | File xuất yêu cầu báo giá, câu hỏi và phản đối hay gặp |
| Sau 30 ngày | `google-ads`, `so-lieu` | Khách tìm dịch vụ trên Google; có ngân sách | Số liệu quảng cáo, sổ cơ hội bán hàng |

Thường chưa cần: `tiktok-ads`, `seeding`. `facebook-ads` chỉ khi hồ sơ cho thấy khách đến từ Facebook.

### Phòng gợi ý

Điểm xuất phát cho bước "Chia phòng" của skill `de-xuat-doi-hinh`. Chỉ ghi phòng có ít nhất một vai sẽ bật; số phòng tuỳ doanh nghiệp, thêm hay gộp theo hồ sơ.

| Phòng | Trưởng phòng | Thành viên | Người chấm trưởng phòng |
|---|---|---|---|
| Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content`, `social` | `ceo` |
| Hình ảnh và Video | `media` |  | `leader` |
| Kinh doanh | `san-pham-dao-tao` | `sale-cskh`, `web-seo` | `leader` |
| Quảng cáo và Số liệu, sau 30 ngày | `so-lieu` | `google-ads` | `ceo` |

Vai quảng cáo bật trước `so-lieu` thì tạm ở phòng Chiến lược và Nội dung.

## 3. Skill nên huấn luyện trước

`ho-so-doi-thu`, `chien-luoc-thuong-hieu`, `bai-dang-mang-xa-hoi`, `tai-che-noi-dung`. Bật `san-pham-dao-tao` thì thêm `tai-lieu-cho-nguoi-ban`.

## 4. Tuyến nội dung gợi ý

- Bài toán của khách và cách giải, kể bằng một dự án được phép nêu.
- Kiến thức ngành giúp người mua ra quyết định.
- Cách làm việc: quy trình, cam kết, điều không nhận làm.
- Con người đứng sau dịch vụ.

## 5. Khung mục tiêu 6 dòng đầu tiên

1. Mục tiêu: [số yêu cầu báo giá hoặc cuộc hẹn] trong [số ngày].
2. Dịch vụ: [một gói].
3. Khách: [ngành, quy mô, chức danh người quyết định].
4. Kênh: [website, LinkedIn, Fanpage, Zalo].
5. Ngân sách: [số tiền, hoặc 0đ].
6. Hạn và người duyệt: [ngày], [tên].

## 6. Số đo và file cần xuất

| Số đo | File chủ xuất vào `brain/dau-vao/` |
|---|---|
| Yêu cầu báo giá theo nguồn | Sổ cơ hội bán hàng |
| Hợp đồng đã ký và tiền đã về | Sổ thu |
| Thời gian từ yêu cầu tới báo giá | Sổ cơ hội bán hàng |
| Lý do thua | Ghi chú của người bán |

## 7. Phần cài thêm đáng xét

Mục "Bán hàng, chăm sóc khách, sàn" và "Web, trang đích, tìm kiếm địa phương" trong `brain/doi-ngu/kho-skill-ngoai.md`.

## 8. Điều dễ sai

- Nêu tên, logo, số liệu của khách hàng cũ khi chưa có văn bản cho phép.
- Gửi email hoặc tin nhắn hàng loạt cho người chưa từng liên hệ. Gói không làm việc này.
- Đo bằng lượt thích. Số đo là yêu cầu báo giá và hợp đồng.
- Báo giá, điều khoản hợp đồng: nhân sự AI chỉ soạn nháp, người thật quyết và gửi.
- So sánh hạ thấp đối thủ có nêu tên.
