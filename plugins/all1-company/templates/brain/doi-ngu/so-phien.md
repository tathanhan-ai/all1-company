# Sổ phiên

Chủ trang: CEO · Cập nhật: chưa có dữ liệu

File này cho biết đoạn chat nào là của ai: đoạn chat ＠[CEO], đoạn chat của từng phòng, và mỗi đoạn chat gọi những nhân sự nào làm agent con.

Nguyên tắc, mục 2 của `CLAUDE.md`: **mỗi phòng là một đoạn chat; trưởng phòng chính là đoạn chat đó; agent con chỉ là thành viên, mang đúng tên vai.** Phòng chỉ có một người: cả phòng nằm trong đoạn chat, cột "Nhân sự (agent con)" ghi "Không gọi agent con". Không có ngoại lệ.

Luật:

- Mỗi phòng trong bảng "Phòng ban" của `brain/doi-ngu/bots.md` có đúng một dòng `ĐANG DÙNG` ở bảng dưới.
- Tên đoạn chat: `CEO` cho đoạn chat CEO, `Phòng <tên phòng>` cho mỗi phòng, viết đúng như bảng "Phòng ban". Hook tự đặt tên khi phiên mới mở và khi chủ gõ `/vao-phong`.
- Đoạn chat phòng tự ghi dòng của mình khi chủ gõ `/vao-phong`. Các ô khác của file do CEO sửa.
- Mã phiên lấy từ dòng "Mã phiên này" do hook in ra, hoặc từ `brain/nhat-ky/phien-tu-dong.jsonl`. Không đoán.
- Đoạn chat cũ không dùng nữa: đổi thành `NGHỈ`, ghi ngày. Không xoá dòng.

## Đoạn chat đang dùng

| Đoạn chat | Mã phiên | Trưởng phòng | Nhân sự (agent con) | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|
| CEO | chưa có dữ liệu | `ceo` | Không gọi agent con; làm việc với các đoạn chat phòng | theo gói | chưa có dữ liệu | chưa có dữ liệu |

## Gọi tên khi điều phối

Mọi tin nhắn cho chủ, tin nhắn giữa các đoạn chat và dòng nhật ký trong phiếu, khi nhắc tới một đoạn chat hay một nhân sự, viết ＠[tên], đúng tên trong bảng trên hoặc tên vai trong `bots.md`:

- Đoạn chat: ＠[CEO], ＠[Phòng Chiến lược và Nội dung].
- Nhân sự: ＠[nghien-cuu], ＠[content].

Ví dụ: "＠[Phòng Chiến lược và Nội dung] nhận phiếu 261205-01. ＠[nghien-cuu] quét nỗi đau trước, ＠[content] viết kịch bản sau."

Nên gom mọi đoạn chat của một thương hiệu vào một nhóm trên thanh bên của app.

## Nhật ký tự động

Hook trong `.claude/settings.json` chạy script `.claude/hooks/ghi-phien.sh` và ghi mỗi sự kiện một dòng vào `brain/nhat-ky/phien-tu-dong.jsonl`:

| `su_kien` | Ghi gì |
|---|---|
| `SessionStart` | Phiên mở lúc nào, vai, tên phiên nếu đã đặt |
| `UserPromptSubmit` | Chỉ khi chủ gõ `/vao-phong`: phiên nào nhận phòng nào |
| `PreToolUse` | Phiên nào gọi vai nào, cho mã phiếu nào |
| `SubagentStop` | Vai nào xong, mã agent con, mã phiếu, đường dẫn nhật ký của agent con |

File này không chứa nội dung tin nhắn. Muốn biết một phiếu do ai làm, ở đoạn chat nào: tìm mã phiếu trong file đó. Muốn đọc lại lời của agent con: mở đường dẫn ở ô `nhat_ky_agent`.

Script cần `sh` (trên Windows là Git Bash, có sẵn khi đã cài Git). Thiếu thì hook báo lỗi nhưng không chặn việc; khi đó chủ tự đổi tên đoạn chat, và sổ tay ở bảng trên vẫn dùng được.
