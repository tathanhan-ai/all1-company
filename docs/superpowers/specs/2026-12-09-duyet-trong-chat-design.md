# Chủ duyệt bằng gõ chữ trong chat: thiết kế ngắn

Ngày 2026-12-09. Trạng thái: **chủ dự án đã duyệt** ("Làm theo cách này", 09/12).

## Vì sao

Sau kế hoạch 2 của "giao việc kiểu Paperclip" (phán quyết R13), chủ gõ `Duyệt <mã>` trong chat không còn làm phiếu đi tiếp. Lời duyệt chỉ có hiệu lực khi bấm nút trên Hộp thư web hoặc trang điện thoại.

Chủ dự án muốn giữ thói quen duyệt bằng gõ chữ trong chat. Điều kiện: lời duyệt không bị giả mạo bởi AI hay bởi đoạn chat khác. Sự cố "web tự duyệt" ngày 07/12 cho thấy đây là rủi ro có thật.

## Thiết kế đã duyệt

**Cú pháp.** Chủ gõ trong bất kỳ đoạn chat nào của công ty, mỗi lệnh một dòng:
- `Duyệt <mã>`
- `Sửa <mã>: <lý do>`
- `Bác bỏ <mã>`

Không phân biệt hoa thường, có dấu hay không dấu đều được. Dòng phải khớp trọn mẫu, không nhận lệnh nằm giữa câu.

**Ai ghi lời duyệt.** Hook `UserPromptSubmit` (trong `hooks/office_hook.py`) đọc đúng prompt chủ vừa gửi, trước khi AI đọc. Hook gọi đúng hai đường mà nút web đang gọi, kèm tiêu đề chủ, giống bot Telegram (`owner_telegram.OfficeApi`):
- `/api/decisions/verdict`, với `nguon="chat"`;
- `/api/v4/tasks/{mã}/ceo-verdict`.

Không viết lại logic duyệt. AI không có công cụ nào để tự duyệt.

**Chỉ nhận chữ chủ tự gõ.** Hook bỏ qua:
- prompt mang phần đầu do ứng dụng gắn: tin từ đoạn chat khác (`Another Claude session sent a message:` / `<cross-session-message`) và các thông báo hệ thống (`<task-notification`, `<system-reminder`, `<side-sessions-event` …);
- mọi lượt chạy ẩn `claude -p`: lượt chạy phiếu (`headless_runner`) và làn 1 của chat web. Prompt của các lượt này có thể chứa nội dung do AI viết.

Remote Control (chủ gõ từ điện thoại) vẫn được tính là chủ gõ.

**Áp dụng cho.**
- Phiếu đang "Chờ anh/chị duyệt" (`awaiting_ceo`).
- Mã quyết định Làn Đỏ/Làn Vàng (`DEC-`, `RED-`, `YEL-`).

**Không áp dụng cho bài Fanpage tuần.** Lời đồng ý của bài Fanpage gắn với mã băm nội dung, nên vẫn bấm nút Đồng ý trên thẻ Tuần này. Gõ `Duyệt <mã bài>` thì nhận câu hướng dẫn đó.

**Phản hồi.**
- Hook trả `additionalContext` cho AI biết kết quả: đã ghi, hoặc vì sao không ghi (mã không có, phiếu không chờ duyệt, máy chủ chưa chạy).
- Hoạt động của phiếu và dòng quyết định ghi nguyên văn câu chủ gõ, nguồn "chat".

**Luật công ty và skill.** `templates/LUAT-CHUNG.md`, `templates/agents/ceo.md` và skill `dang-da-kenh-tu-dong` sửa cho đúng cách mới:
- Chủ duyệt bằng nút, hoặc bằng gõ `Duyệt <mã>` trong chat.
- AI không tự coi câu nào là lời duyệt. Lời duyệt chỉ có hiệu lực khi hệ thống báo "đã ghi".

## Không làm

- Không cho duyệt bài Fanpage bằng chat.
- Không thêm công cụ MCP để áp lời duyệt.
- Không đổi luật Làn Đỏ.

## Cách đã cân nhắc

1. **Hook bắt prompt của chủ** (chọn).
2. **Công cụ MCP cho AI chép lời chủ rồi áp.** Loại, vì AI có thể gọi bất cứ lúc nào nên giả mạo được.
3. **Chỉ nút bấm.** Chủ dự án không chọn.

## Rủi ro còn lại

Cách chặn dựa vào phần đầu mà ứng dụng gắn vào tin chuyển tới. Phần đầu này đã thấy trong nhật ký chat của all1. Cần đo thật một lần rằng hook nhận đúng chuỗi đó. Nếu ứng dụng đổi định dạng, test hồi quy phải bắt được.
