# Sổ phiên

Chủ trang: CEO · Cập nhật: chưa có dữ liệu

File này cho biết đoạn chat nào là nhân sự nào, nằm trong nhóm nào trên thanh bên của app.

Nguyên tắc, mục 2 của `CLAUDE.md`: **mỗi nhân sự là một đoạn chat có tên riêng; mỗi phòng là một nhóm trên thanh bên; tác vụ (agent con) gắn với từng nhân sự**, chỉ mang đúng tên vai của đoạn chat sinh ra nó. Không có ngoại lệ.

Luật:

- Mỗi vai đang `BẬT` trong `brain/doi-ngu/bots.md` có đúng một dòng `ĐANG DÙNG` ở bảng dưới.
- Tên đoạn chat đúng cột "Đoạn chat" của `bots.md`. Tên nhóm đúng cột "Nhóm trên thanh bên" của bảng "Phòng ban". Hook đặt tên `CEO` khi phiên mới mở và đặt tên theo chữ chủ gõ sau `/nhan-vai`.
- Đoạn chat của vai tự ghi dòng của mình khi chủ gõ `/nhan-vai`. Các ô khác của file do CEO sửa.
- Mã phiên lấy từ dòng "Mã phiên này" do hook in ra, hoặc từ `brain/nhat-ky/phien-tu-dong.jsonl`. Không đoán.
- Đoạn chat cũ không dùng nữa: đổi thành `NGHỈ`, ghi ngày. Không xoá dòng.

## Đoạn chat đang dùng

| Đoạn chat | Nhóm | Vai | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|
| CEO | Điều hành | `ceo` | chưa có dữ liệu | theo gói | chưa có dữ liệu | chưa có dữ liệu |

## Gọi tên khi điều phối

Mọi tin nhắn cho chủ, tin nhắn giữa các đoạn chat và dòng nhật ký trong phiếu, khi nhắc tới một nhân sự, viết ＠[tên đoạn chat]: ＠[CEO], ＠[Leader], ＠[Nghiên cứu], ＠[Content].

Ví dụ: "＠[Leader] nhận phiếu 261205-01. ＠[Nghiên cứu] quét nỗi đau trước, ＠[Content] viết kịch bản sau."

Nhắc tới một phòng thì viết tên nhóm: nhóm `Phòng Chiến lược và Nội dung`. Tin nhắn luôn gửi tới một đoạn chat, không gửi tới nhóm.

## Nhật ký tự động

Hook trong `.claude/settings.json` chạy script `.claude/hooks/ghi-phien.sh` và ghi mỗi sự kiện một dòng vào `brain/nhat-ky/phien-tu-dong.jsonl`:

| `su_kien` | Ghi gì |
|---|---|
| `SessionStart` | Đoạn chat mở lúc nào, tên nếu đã đặt |
| `UserPromptSubmit` | Chỉ khi chủ gõ `/nhan-vai`: đoạn chat nào nhận vai nào |
| `PreToolUse` | Đoạn chat nào sinh tác vụ của vai nào (`sinh_tac_vu`), cho mã phiếu nào |
| `SubagentStop` | Tác vụ nào xong, mã tác vụ, mã phiếu, đường dẫn nhật ký của tác vụ (`nhat_ky_tac_vu`) |

File này không chứa nội dung tin nhắn. Muốn biết một phiếu do ai làm: xem ô `nguoi_lam` của phiếu, rồi tìm mã phiếu trong `phien-tu-dong.jsonl` để thấy đoạn chat nào sinh tác vụ nào. Muốn đọc lại lời của tác vụ: mở đường dẫn ở ô `nhat_ky_tac_vu`.

Script cần `sh` (trên Windows là Git Bash, có sẵn khi đã cài Git). Thiếu thì hook báo lỗi nhưng không chặn việc; khi đó chủ tự đặt tên đoạn chat, và sổ tay ở bảng trên vẫn dùng được.
