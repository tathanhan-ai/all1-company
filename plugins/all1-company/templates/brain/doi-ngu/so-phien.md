# Sổ phiên

Chủ trang: CEO · Cập nhật: chưa có dữ liệu

File này cho biết đoạn chat nào là của ai: phiên CEO, phiên của từng phòng, và mỗi phiên gọi những nhân sự nào. Bảng "Phòng ban" ở `brain/doi-ngu/bots.md` quyết phòng nào có phiên riêng; file này ghi phiên thật đang dùng.

Luật:

- Mỗi phòng có cột "Phiên riêng" là `có` thì có đúng một dòng `ĐANG DÙNG` ở bảng dưới. Phòng `không` thì làm trong phiên CEO, không có dòng.
- Phiên phòng tự ghi dòng của mình khi chủ gõ `/vao-phong`. Các ô khác của file do CEO sửa.
- Mã phiên lấy từ dòng "Mã phiên này" do hook in ra đầu phiên, hoặc từ `brain/nhat-ky/phien-tu-dong.jsonl`. Không đoán.
- Phiên cũ không dùng nữa: đổi thành `NGHỈ`, ghi ngày. Không xoá dòng.

## Phiên đang dùng

| Phiên | Tên phiên trên app | Mã phiên | Vai của phiên | Nhân sự phiên này được gọi | Bộ não đặt cho phiên | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | `[Thương hiệu] · CEO` | chưa có dữ liệu | `ceo` | Trưởng phòng, người chấm trưởng phòng, thành viên của phòng không có phiên riêng | theo gói | chưa có dữ liệu | chưa có dữ liệu |

## Đặt tên phiên

Tên phiên theo khuôn `[Thương hiệu] · CEO` và `[Thương hiệu] · Phòng [tên phòng]`, ví dụ `Rang Sớm · Phòng Chiến lược và Nội dung`. Trên app Claude Desktop: bấm chuột phải vào phiên ở thanh bên, chọn đổi tên. Trên dòng lệnh: `/rename`.

Nên gom mọi phiên của một thương hiệu vào một nhóm trên thanh bên để nhìn bao quát.

## Nhật ký tự động

Hook trong `.claude/settings.json` chạy script `.claude/hooks/ghi-phien.sh` và ghi mỗi sự kiện một dòng vào `brain/nhat-ky/phien-tu-dong.jsonl`:

| `su_kien` | Ghi gì |
|---|---|
| `SessionStart` | Phiên mở lúc nào, vai, tên phiên nếu đã đặt |
| `UserPromptSubmit` | Chỉ khi chủ gõ `/vao-phong`: phiên nào nhận phòng nào |
| `PreToolUse` | Phiên nào gọi vai nào, cho mã phiếu nào |
| `SubagentStop` | Vai nào xong, mã agent con, mã phiếu, đường dẫn nhật ký của agent con |

File này không chứa nội dung tin nhắn. Muốn biết một phiếu do ai làm, ở phiên nào: tìm mã phiếu trong file đó. Muốn đọc lại lời của agent con: mở đường dẫn ở ô `nhat_ky_agent`.

Script cần `sh` (trên Windows là Git Bash, có sẵn khi đã cài Git). Thiếu thì hook báo lỗi nhưng không chặn việc; sổ tay ở bảng trên vẫn dùng được.
