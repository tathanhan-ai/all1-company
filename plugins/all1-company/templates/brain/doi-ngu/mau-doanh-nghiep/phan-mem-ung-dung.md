# Mẫu đội: Phần mềm và ứng dụng

Ví dụ: phần mềm bán theo tháng, ứng dụng di động, công cụ số, tiện ích trình duyệt.

## 1. Dấu hiệu nhận diện

- Sản phẩm là phần mềm; khách tự dùng thử, tự đăng ký, tự gia hạn.
- Doanh thu lặp lại theo tháng hoặc năm, hoặc bán theo bản quyền.
- Tài liệu hướng dẫn và hỗ trợ ảnh hưởng trực tiếp tới việc khách ở lại.

## 2. Vai module, theo thứ tự bật

| Thứ tự | Vai | Bật khi hồ sơ có | Chủ cần chuẩn bị |
|---|---|---|---|
| 1 | `san-pham-dao-tao` | Có nhiều gói giá, hoặc khách hay hỏi cách dùng | Bảng giá đã chốt, tài liệu hướng dẫn hiện có, chính sách hoàn tiền |
| 2 | `sale-cskh` | Có tin nhắn hỗ trợ hằng ngày | File xuất hội thoại hỗ trợ, đã che thông tin cá nhân |
| 3 | `web-seo` | Khách đến từ website và tìm kiếm | Quyền quản trị website, trang đích hiện có |
| Sau 30 ngày | `google-ads` hoặc `facebook-ads`, `so-lieu`, `tech` | Có ngân sách quảng cáo; cần nối công cụ đo | Số liệu đăng ký, dùng thử, trả tiền |

Thường chưa cần: `seeding`, cho tới khi có nhóm người dùng thật sẵn lòng chia sẻ.

### Phòng gợi ý

Điểm xuất phát cho bước "Chia phòng" của skill `de-xuat-doi-hinh`. Chỉ ghi phòng có ít nhất một vai sẽ bật; số phòng tuỳ doanh nghiệp, thêm hay gộp theo hồ sơ.

| Phòng | Trưởng phòng | Thành viên | Người chấm trưởng phòng |
|---|---|---|---|
| Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content`, `social` | `ceo` |
| Hình ảnh và Video | `media` |  | `leader` |
| Kinh doanh | `san-pham-dao-tao` | `sale-cskh` | `leader` |
| Kỹ thuật, sau 30 ngày | `tech` | `web-seo` | `ceo` |
| Quảng cáo và Số liệu, sau 30 ngày | `so-lieu` | `google-ads` hoặc `facebook-ads` | `ceo` |

Vai quảng cáo bật trước `so-lieu` thì tạm ở phòng Chiến lược và Nội dung. `tech` chưa bật thì `web-seo` tạm ở phòng Kinh doanh.

## 3. Skill nên huấn luyện trước

`chan-dung-khach-hang`, `ho-so-doi-thu`, `kich-ban-video-ngan`, `tai-che-noi-dung`. Bật `san-pham-dao-tao` thì thêm `cau-hoi-thuong-gap-nhap`, `dong-goi-san-pham`.

## 4. Tuyến nội dung gợi ý

- Một việc làm được trong vài phút bằng sản phẩm, quay màn hình thật.
- Trước và sau khi dùng, bằng số của chính khách đã cho phép.
- Bản cập nhật: có gì mới, giải quyết việc gì.
- Câu hỏi thật của người dùng.

## 5. Khung mục tiêu 6 dòng đầu tiên

1. Mục tiêu: [số người dùng thử hoặc số người trả tiền] trong [số ngày].
2. Sản phẩm: [một gói hoặc một tính năng].
3. Khách: [nhóm người dùng trong `khach-hang.md`].
4. Kênh: [tối đa 2 kênh].
5. Ngân sách: [số tiền, hoặc 0đ].
6. Hạn và người duyệt: [ngày], [tên].

## 6. Số đo và file cần xuất

| Số đo | File chủ xuất vào `brain/dau-vao/` |
|---|---|
| Đăng ký, dùng thử, trả tiền, gia hạn | File xuất từ hệ thống bán hàng |
| Tiền đã về theo gói | Sổ thu hoặc file cổng thanh toán |
| Câu hỏi hỗ trợ lặp lại | File xuất hội thoại hỗ trợ |
| Lý do huỷ | Khảo sát khi huỷ, nếu có |

## 7. Phần cài thêm đáng xét

Mục "Web, trang đích, tìm kiếm địa phương" và "Nghiên cứu và nội dung" trong `brain/doi-ngu/kho-skill-ngoai.md`.

## 8. Điều dễ sai

- Quảng bá tính năng chưa phát hành, hoặc mô tả vượt quá điều phần mềm làm được.
- Ảnh chụp màn hình có dữ liệu thật của khách.
- So sánh với đối thủ bằng số không có nguồn.
- Thu thông tin cá nhân của người dùng thử mà không nói rõ dùng làm gì.
- Nhân sự AI tự trả lời khách về lỗi kỹ thuật. Câu trả lời chỉ lấy nguyên văn từ `faq-da-duyet.md`, ngoài ra chuyển người thật.
