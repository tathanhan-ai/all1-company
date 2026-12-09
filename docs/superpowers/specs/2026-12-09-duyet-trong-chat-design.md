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

**Ai ghi lời duyệt.** Hệ thống ghi qua hook (`hooks/office_hook.py`), không qua AI. Bản đầu cho hook `UserPromptSubmit` gọi API ngay. Bản cuối ghi theo hai bước, xác nhận nguồn ở hook `Stop`: xem mục "Điều chỉnh sau khi đo thật". Hook gọi đúng hai đường mà nút web đang gọi, kèm tiêu đề chủ, giống bot Telegram (`owner_telegram.OfficeApi`):
- `/api/decisions/verdict`, với `nguon="chat"`;
- `/api/v4/tasks/{mã}/ceo-verdict`.

Không viết lại logic duyệt. AI không có công cụ nào để tự duyệt.

**Chỉ nhận chữ chủ tự gõ.** Hook bỏ qua:
- prompt mang phần đầu do ứng dụng gắn: tin từ đoạn chat khác (`Another Claude session sent a message:` / `<cross-session-message`) và các thông báo hệ thống (`<task-notification`, `<system-reminder`, `<side-sessions-event` …);
- mọi lượt chạy ẩn `claude -p`: lượt chạy phiếu (`headless_runner`) và làn 1 của chat web. Prompt của các lượt này có thể chứa nội dung do AI viết.

Remote Control (chủ gõ từ điện thoại): bản đầu định tính là chủ gõ. Bản cuối không bảo đảm điều này (xem mục "Điều chỉnh sau khi đo thật").

**Áp dụng cho.**
- Phiếu đang "Chờ anh/chị duyệt" (`awaiting_ceo`).
- Mã quyết định Làn Đỏ/Làn Vàng (`DEC-`, `RED-`, `YEL-`).

**Không áp dụng cho bài Fanpage tuần.** Lời đồng ý của bài Fanpage gắn với mã băm nội dung, nên vẫn bấm nút Đồng ý trên thẻ Tuần này. Gõ `Duyệt <mã bài>` thì nhận câu hướng dẫn đó.

**Phản hồi.**
- Hook `Stop` bắt AI báo kết quả cho chủ: đã ghi, hoặc vì sao không ghi (mã không có, phiếu không chờ duyệt, máy chủ chưa chạy, không xác nhận được chủ gõ).
- Hoạt động của phiếu và dòng quyết định ghi nguyên văn câu chủ gõ. Sổ `owner_approvals` ghi nguồn "chat".
- Chỉ nhận mã đúng dạng hệ thống sinh ra: mã quyết định và mã phiếu.
  - Gõ `Duyệt` kèm mã bài Fanpage hay mã đề nghị quảng cáo thì nhận câu hướng dẫn bấm nút.
  - `Sửa` hay `Bác bỏ` kèm các mã đó là lời dặn thường, không phải lệnh duyệt.

**Luật công ty và skill.** `templates/LUAT-CHUNG.md`, `templates/agents/ceo.md` và skill `dang-da-kenh-tu-dong` sửa cho đúng cách mới:
- Chủ duyệt bằng nút, hoặc bằng gõ `Duyệt <mã>` trong chat.
- AI không tự coi câu nào là lời duyệt. Lời duyệt chỉ có hiệu lực khi hệ thống báo "đã ghi".

## Không làm

- Không cho duyệt bài Fanpage bằng chat.
- Không thêm công cụ MCP để áp lời duyệt.
- Không đổi luật Làn Đỏ. Cổng chỉ được siết lại vì lỗi đọc sai tìm ra khi làm việc này:
  - chỉ nhận ô mở đầu bằng nhãn DUYỆT;
  - chỉ xét dòng đủ 6 cột;
  - AI không được sửa thẳng `ops/DECISIONS.md`.

## Cách đã cân nhắc

1. **Hook bắt prompt của chủ** (chọn).
2. **Công cụ MCP cho AI chép lời chủ rồi áp.** Loại, vì AI có thể gọi bất cứ lúc nào nên giả mạo được.
3. **Chỉ nút bấm.** Chủ dự án không chọn.

## Điều chỉnh sau khi đo thật (09/12, ruling của phiên điều phối)

Đã đo trên máy và thấy:
- **Việc hẹn giờ của Desktop đi vào chat là chữ thô**, không có phần đầu nào. AI tự tạo được việc hẹn giờ, nên chỉ chặn theo phần đầu thì không đủ.
- **Bản ghi phiên đánh dấu nguồn của từng câu.** Câu chủ tự gõ có `origin.kind = "human"`, `turnOrigin = "human"`. Tin từ đoạn chat khác là `peer`, đoạn chat do AI mở là `host_synthetic`, việc hẹn giờ là `scheduled`. Dòng này có cùng mã với `prompt_id` của hook, nhưng **chỉ được ghi sau khi hook `UserPromptSubmit` chạy xong**.

Vì vậy lời duyệt được ghi theo hai bước:
1. **Khi chủ gửi:** hook `UserPromptSubmit` thấy dòng lệnh và ghi một bản chờ. AI được báo: "chưa có hiệu lực, chỉ báo đã nhận".
2. **Khi AI trả lời xong lượt đó:** hook `Stop` đọc dòng bản ghi phiên của đúng câu đó. Chỉ khi nguồn là `human` và chữ khớp, hook mới gọi đường của nút web. Sau đó hook bắt AI báo kết quả cho chủ. Chậm hơn vài giây so với thiết kế đầu, nhưng không còn dựa vào phần đầu.

Thêm một lớp chặn ở `PreToolUse`:
- AI không được đưa dòng lệnh duyệt vào đoạn chat mở mới, vào tin gửi sang đoạn chat khác, hay vào việc hẹn giờ.
- AI không được chạy `claude` từ shell, kể cả khi bọc trong lệnh khác. Chỉ cho vài lệnh con an toàn như `--version` và `mcp`.
- AI không được sửa bản ghi phiên hay thư mục việc hẹn giờ.

Danh sách phần đầu vẫn giữ làm lớp chặn nhanh, nhưng không còn là lớp quyết định.

Nếu Remote Control (chủ gõ từ điện thoại) không mang nguồn `human`, lời duyệt sẽ bị từ chối kèm câu "bấm nút trên Hộp thư". Cách hỏng này an toàn.

## Rủi ro còn lại

**Rủi ro 1: AI cố ý sửa bản ghi phiên.** Một AI cố ý sửa bản ghi phiên bằng cách mà lớp `PreToolUse` không bắt được, ví dụ một tệp script tự viết. Khi đó nó có thể giả nguồn `human`. Muốn làm vậy, AI phải làm theo một chỉ dẫn rõ ràng là có hại. Rủi ro này cùng loại với việc AI tìm cách đọc tệp mã chủ.

**Rủi ro 2: Claude Desktop đổi tên trường.** Nếu Claude Desktop đổi tên các trường `origin`, `turnOrigin`, `promptSource`, `entrypoint` hay `promptId`, mọi lời duyệt qua chat sẽ bị từ chối. Cách hỏng này an toàn, và test hồi quy dùng đúng dạng đã đo.

**Rủi ro 3: lớp `PreToolUse` chỉ là lớp chặn cố gắng tối đa.** Lớp này so chuỗi trong lệnh, nên vừa có thể lọt vừa có thể chặn nhầm.
- Lọt: lệnh tách nhiều bước như `cd ~/.claude; cd projects`, tên lệnh bị chèn ký tự như `cla""ude`, hay script tự viết.
- Chặn nhầm:
  - mọi lệnh có chữ `claude` đứng riêng, trừ khi chữ đó là tên thư mục trong đường dẫn, ví dụ `git commit -m "… claude …"` hay `echo "Hỏi Claude"`;
  - vài lệnh chỉ đọc nhưng nhắc `DECISIONS.md` cùng dấu `>`.

  Chặn nhầm thì AI phải làm cách khác. Cách hỏng này an toàn.

Một AI chạy được mã Python với quyền của máy cũng có thể gọi thẳng các hàm hệ thống dùng mã chủ, như `OfficeApi`. Lỗ này có từ trước tính năng này, giống việc tìm cách đọc tệp mã chủ. Lớp chặn shell bắt các tên hàm và đường duyệt quen thuộc. Chốt thật vẫn là mã chủ nằm ngoài tầm đọc của AI.

**Rủi ro 4: những đường tạo được dòng mang dấu `human` mà không cần mã chủ.** Lớp xác nhận nguồn không chặn được các đường này:
- **AI gõ tự động vào ô chat của Claude Desktop** bằng SendKeys, computer-use hay một tệp script. Lớp chặn shell bắt `SendKeys`, `SendInput`, `keybd_event`, `AppActivate` và liên kết `claude://`, nhưng chỉ là chặn cố gắng tối đa. Computer-use cần chủ cấp quyền cho từng ứng dụng.
- **CLI `claude` tương tác chạy lồng nhau.** Đường này chưa đo được, vì CLI lồng không đăng nhập được trên máy này. Mọi lần gọi `claude` từ shell đều bị chặn, trừ vài lệnh con an toàn.
- **Chữ do AI soạn nhưng chính chủ gửi:** chủ dán bản nháp có sẵn dòng `Duyệt <mã>`, bấm một gợi ý câu, hay mở liên kết điền sẵn. Hệ thống bỏ qua các dòng nằm trong khối ```. Ngoài ra chỉ có thói quen của chủ: đọc kỹ trước khi gửi một dòng duyệt.

**Rủi ro 5: `ops/DECISIONS.md` là tệp chữ.** Cổng Làn Đỏ đọc tệp này. Cài đặt cấm AI sửa thẳng tệp bằng Write/Edit, và lớp chặn shell bắt các lệnh ghi quen thuộc. Một tệp script tự viết vẫn có thể lọt, giống rủi ro 3.
