# Thao tác đăng

## Khoá chống trùng

Mỗi bài một khoá, tạo trước khi mở kênh đầu tiên để đăng. Lệnh dưới thất bại nếu khoá đã có:

```bash
( set -C; echo "bat dau $(date)" > "<thư mục lượt>/DANG-<bài>.lock" )
```

- Khoá đã có: dừng, không đăng. Đọc khoá, `DA-DANG.md` và hồ sơ kênh, báo người dùng. Chỉ tiếp tục kênh còn thiếu khi họ duyệt lại.
- Đăng xong giữ nguyên khoá.
- Chỉ một phiên cầm trình duyệt để đăng. Lịch hẹn phải đặt ở chính phiên đó.

## Trước giờ đăng (khoảng T − 15 phút)

1. Nhiều trình duyệt hoặc hồ sơ cùng nối: hỏi người dùng, chọn đúng hồ sơ.
2. Với mỗi kênh, một tab: kiểm đã đăng nhập và **tên tài khoản hiển thị đúng cấu hình**. Trang có thể mở ở vai tài khoản cá nhân thay vì Trang: đọc nhãn ô soạn trước khi tải tệp.
3. Mở hồ sơ kiểm bài này chưa có. Một số tài khoản tự đăng chéo giữa các nền tảng cùng chủ, kể cả khi ô chia sẻ hiện đang tắt: kênh đã tự có bài thì không đăng nữa, ghi link đó vào sổ. Đăng kênh nguồn trước, chờ vài phút, kiểm kênh đích rồi mới đăng.
4. Tải tệp, ảnh bìa, dán caption, chọn danh sách phát, chủ đề, chế độ hiển thị, nhãn.
5. Đọc lại từng ô (đọc chữ trên trang, không chỉ nhìn), so với bảng đã duyệt: câu đầu, dòng cuối, độ dài, tệp đính kèm, công tắc. Lệch thì sửa và đọc lại. Không khớp thì không bấm Đăng.
6. Dừng ngay trước nút Đăng.

## Lúc đăng

- Xem giờ máy bằng `date` (không đặt biến `TZ` trong Git Bash, giờ trả về có thể sai mà không báo lỗi) hoặc `Get-Date`. Chưa tới giờ thì không bấm.
- Từng kênh: đọc lại lần cuối, bấm Đăng **một lần**, chụp màn hình xem kết quả. Hộp xác nhận tiếp theo của cùng lượt đăng thì đọc kỹ; nếu là cảnh báo, điều khoản hay bản quyền thì dừng kênh và báo.
- Không điều hướng hoặc đóng tab khi còn đang tải lên hay "đang đăng".
- Sau khi bấm, ô soạn có thể chưa trống và bài có thể hiện chậm vài phút. Kiểm ở hồ sơ hoặc trang quản lý nội dung: đúng câu đầu và giờ đăng mới tính. Thông báo "đã đăng" hay bài đầu danh sách có thể là bài cũ hoặc quảng cáo.

## Lỗi giữa chừng

| Tình huống | Xử lý |
|---|---|
| Chưa bấm Đăng, tab treo hoặc mất | Kiểm nền tảng có lưu bản nháp; có thì mở tiếp, đừng tạo bản thứ hai |
| Đã bấm Đăng, trang lỗi hoặc mất kết nối | Coi như có thể đã đăng; kiểm hồ sơ, không bấm lại |
| Mất kết nối trình duyệt, đăng xuất | Báo người dùng; không tự đăng nhập |
| Trễ giờ đã duyệt | Hỏi lại giờ trước khi đăng |
| Bài đăng sai | Báo kèm link; người dùng tự sửa hoặc xoá |

## Bài học chung về giao diện

- Bấm theo phần tử tìm được; toạ độ dễ trượt khi bố cục dịch (một mục mới hiện ra đẩy công tắc quảng bá vào đúng chỗ bấm). Chụp màn hình lại trước khi bấm toạ độ. Kiểm công tắc quảng bá đang tắt trước khi Đăng.
- Ô mô tả có thể tự điền tên tệp, tìm kiếm ra nhầm ô khác (vị trí), hoặc hộp soạn nổi nằm trên một ô soạn thứ hai: tệp và chữ phải cùng một hộp.
- Dán xong đọc lại. Clipboard dùng chung nên có thể bị ứng dụng khác ghi đè và dán ra dữ liệu riêng. Trình soạn có thể mất xuống dòng, nối vào chữ cũ, hoặc làm hỏng dòng sau khi gắn ảnh bìa.
- Hashtag mở danh sách gợi ý che nút; phím Escape có thể đóng cả hộp soạn, bấm ra vùng chữ an toàn hơn.
- Khung cắt video có thể mặc định vuông: chọn tỉ lệ gốc.
- Một số mục (ảnh bìa, chia sẻ) bị khoá cho tới khi video xử lý xong: chờ rồi mới sang bước sau.
- Công cụ tải tệp có thể giới hạn dung lượng tính cộng cả lô (tải mỗi video một lệnh riêng), và chỉ nhận tệp trong thư mục làm việc. Báo lỗi quyền cũng có thể do sai đường dẫn.
- Đóng tab đã đăng xong để video không phát chồng; giữ một tab của phiên tới cuối.

## Mẫu lịch hẹn trong chat

Chỉ đặt sau khi đã được duyệt. Dùng công cụ hẹn giờ của phiên (CronCreate, chạy một lần, giờ đăng − 15 phút). Lịch mất khi phiên đóng hoặc khởi động lại: sau đó kiểm danh sách lịch. Không dùng hẹn giờ của nền tảng.

Lịch không tự gọi được skill này, nên lời nhắc phải tự đủ:

```
ĐĂNG BÀI <bài> lúc <YYYY-MM-DD HH:MM>. Người dùng đã duyệt trong phiên này: xem <đường dẫn>/DUYET.md.
Đọc <đường dẫn đầy đủ tới SKILL.md của skill> (mục Luật cứng, bước 5 và 6) và references/thao-tac-dang.md,
rồi đăng đúng bảng trong DUYET.md, không thêm gì. Có khoá DANG-<bài>.lock thì dừng và báo.
Tệp hoặc caption khác bản đã duyệt, hoặc trễ quá 30 phút: không đăng, hỏi lại.
```

## Mẫu sổ đã đăng

`<thư mục lượt>/DA-DANG.md`. Chỉ nối dòng, không ghi đè dòng của phiên khác.

```markdown
# Đã đăng ngày <YYYY-MM-DD>
| Bài | Kênh | Tài khoản | Giờ bấm Đăng | Trạng thái (đã thấy bài / chờ kiểm / lỗi) | Link | Ghi chú |
|---|---|---|---|---|---|---|
```

## Ghi chú thao tác của thương hiệu

Nằm ở `cau-hinh/ghi-chu-thao-tac.md` trong thư mục đang mở, **không** ghi vào thư mục plugin (bị mất khi cập nhật và lẫn giữa các khách). Chưa có thì tạo theo khung trống này. Không ghi mật khẩu, mã, dữ liệu cá nhân.

```markdown
# Ghi chú thao tác
| Ngày | Kênh | Thấy gì khác | Cách xử lý đã được |
|---|---|---|---|
```
