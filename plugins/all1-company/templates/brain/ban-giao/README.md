# Bàn giao cho người thao tác

Nhân sự AI không đăng bài, không dựng video, không nhắn khách. Nhân sự AI chuẩn bị một gói bàn giao; người vận hành dùng phần mềm ALL1 để thao tác. Skill dùng để tạo gói: `ban-giao-all1`. Mẫu: `brain/forms/goi-ban-giao.md`.

| Thư mục | Cho phần mềm | Vai tạo gói | Trong gói có gì | Chỉ tạo khi |
|---|---|---|---|---|
| `all1-browser/<YYYY-MM-DD>/<mã việc>/` | ALL1 Browser | Social | Chú thích từng kênh, đường dẫn file hình hoặc video, giờ đăng; hoặc câu trả lời bình luận công khai | Phiếu gói đăng, hoặc phiếu phân loại bình luận, đã có lời duyệt của chủ |
| `all1-workflow/<mã việc>/` | ALL1 WorkFlow | Media | Hướng dẫn dựng, lời đọc, phụ đề, câu lệnh tạo hình, thông số xuất | Phiếu kịch bản gốc đã có lời duyệt của chủ, và phiếu hướng dẫn dựng đã qua chấm chéo |
| `all1-chat/<YYYY-MM-DD>/` | ALL1 Chat | CEO, hoặc Sale & CSKH khi vai này bật | Câu hỏi thường gặp đã duyệt, bảng giá, câu trả lời tin nhắn riêng | Mọi câu chép nguyên văn từ trang đã duyệt, và phiếu đã có lời duyệt của chủ |

`<YYYY-MM-DD>` trong `all1-browser/` là ngày đăng sớm nhất của gói. Trong `all1-chat/` là ngày tạo gói. Thư mục đã có thì tạo thư mục mới thêm đuôi `-v2`, không ghi đè.

Tạo gói xong, phiếu việc sang `CHỜ VẬN HÀNH`. Người vận hành làm xong thì báo lại link hoặc file kết quả; vai tạo gói ghi vào phiếu việc, rồi CEO đặt `XONG`. File đã dựng, người vận hành để vào `brain/dau-vao/`.

Không gói nào chứa mật khẩu, cookie hay mã đăng nhập.
