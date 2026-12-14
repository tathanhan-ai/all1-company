# Hướng dẫn cho người vận hành

Dành cho người thật giữ tài khoản và thao tác trên ALL1 Browser, ALL1 WorkFlow, ALL1 Chat. Nhân sự AI soạn sẵn mọi thứ; bạn là người bấm nút. Không có bạn, không bài nào được đăng và không số liệu nào quay về.

Bạn không cần biết kỹ thuật. Bạn chỉ làm việc với hai thư mục trong workspace của doanh nghiệp.

| Thư mục | Chiều | Bạn làm gì |
|---|---|---|
| `ban-giao/` | Công ty AI gửi cho bạn | Mở gói, làm đúng từng bước, báo lại |
| `dau-vao/` | Bạn gửi cho công ty AI | Để file bình luận, tin nhắn, số liệu vào |

## Mỗi ngày, khoảng 10 phút

1. Mở `ban-giao/`, tìm gói mới. Mỗi gói là một thư mục có file `BAN-GIAO.md`.
2. Đọc dòng "Chủ đã duyệt lúc". Dòng này trống: **không làm**, báo chủ.
3. Làm lần lượt từng dòng trong bảng "Việc cần làm". Nội dung chép nguyên từ file trong gói, không sửa chữ nào.
4. Trước khi bấm đăng hoặc gửi, tích đủ mục "Kiểm trước khi bấm".
5. Làm xong, điền bảng "Báo lại sau khi làm": giờ làm, link bài hoặc đường dẫn file kết quả (hoặc nộp bằng chứng qua `ai-office complete-ops` / ngăn kéo `Chờ duyệt`).

Thấy nội dung sai, thiếu file, hoặc không làm được: dừng, ghi lý do vào bảng "Báo lại sau khi làm", báo chủ. Không tự sửa cho xong.

## Mỗi tuần, khoảng 20 phút

Để các file sau vào `dau-vao/`. Đặt tên đúng mẫu để nhân sự AI tìm được.

| Loại | Tên file | Lấy ở đâu |
|---|---|---|
| Bình luận của tuần | `<năm-tháng-ngày>-binh-luan-<kênh>.md` | Xuất từ ALL1 Browser hoặc chép từ kênh |
| Số liệu kênh của tuần | `<năm-tháng-ngày>-so-lieu-<kênh>.md` hoặc `.csv` | Trang thống kê của từng kênh |
| Tin nhắn khách của tuần | `<năm-tháng-ngày>-tin-nhan-<kênh>.md` | Xuất từ ALL1 Chat |

Ví dụ: `2026-12-06-so-lieu-tiktok.csv`.

Fanpage Facebook thì không cần làm tay: vai Social tự ghi `<ngày>-so-lieu-fanpage.md` mỗi sáng 06:00 và
`<ngày>-binh-luan-fanpage.md` sáng thứ Năm (qua ALL1 Chat, không được thì đọc Business Suite bằng Claude in Chrome). Bạn
chỉ cần giữ Chrome của Trang mở và đăng nhập. Các kênh khác vẫn để file vào như bảng trên.

Máy tự dọn video lúc 03:30 mỗi đêm để VPS không đầy ổ, xoá hẳn, theo số phận của bài:

- Bài đã lên Fanpage và có link: xoá mọi bản ngay đêm đó, để lại tệp `<tên>.da-dang.md` ghi link. Muốn xem lại thì mở link.
- Bài đã bỏ: xoá mọi bản ngay đêm đó.
- Bài đã hẹn giờ: chỉ giữ đúng bản sẽ đăng; cảnh gốc, bản nháp, bản sao bị xoá.
- Bài chưa hẹn: giữ hết.
- Video đã duyệt mà chưa xếp vào bài nào: giữ tới khi đăng, hay tới khi chủ bấm Bỏ ở trang Video sắp đăng. Máy nhận ra nhờ kết quả
  nộp của phiếu nêu đúng tên tệp, nên khi nộp phải ghi tên tệp.
- Cảnh thử, bản nháp của phiếu đã đóng: xoá (video mới trong 24 giờ thì chưa xoá).

Video cần giữ lâu thì chép ra máy khác trước khi hẹn giờ hay đóng phiếu. Danh sách đã xoá nằm ở `nhat-ky/don-dep/`.

Số liệu kênh cần ít nhất các cột: link bài, ngày đăng, lượt xem, lượt tương tác. Có thêm lượt nhắn tin hoặc lượt bấm link thì càng tốt.

## Trước khi để file vào, che thông tin của khách

Xoá hoặc thay bằng dấu `***`: tên thật, số điện thoại, địa chỉ, số tài khoản, ảnh có mặt khách. Giữ nguyên lời khách nói.

## Năm điều không làm

1. Không đăng, không gửi thứ gì chưa có dòng "Chủ đã duyệt lúc" trong `BAN-GIAO.md`.
2. Không sửa nội dung trong gói. Thấy sai thì báo, để nhân sự AI sửa và chủ duyệt lại.
3. Không ghi mật khẩu, mã đăng nhập, mã xác thực vào bất kỳ file nào trong workspace.
4. Không sửa file ở các thư mục khác của doanh nghiệp (`wiki/`, `ops/`, `tasks/`, `campaigns/`, `.claude/`).
5. Không dùng tài khoản phụ để khen, bình luận hay đánh giá cho thương hiệu.

## Cần hỏi thì hỏi ai

Hỏi chủ doanh nghiệp. Chủ là người duy nhất làm việc với CEO AI.

## Thông tin của tôi

Chủ hoặc CEO điền phần này khi giao việc cho bạn.

| Mục | Nội dung |
|---|---|
| Tên người vận hành | chưa có dữ liệu |
| Kênh phụ trách | chưa có dữ liệu |
| Phần mềm ALL1 đang dùng | chưa có dữ liệu |
| Ngày trong tuần để file số liệu | chưa có dữ liệu |
