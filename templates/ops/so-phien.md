# Sổ phiên

Chủ trang: CEO · Cập nhật: chưa có dữ liệu

File này cho biết đoạn chat nào là nhân sự nào, nằm dưới đâu trên thanh bên của app, và **nhắn tới nó bằng địa chỉ nào**.

Nguyên tắc, mục 2 của `CLAUDE.md`: **thư mục thương hiệu chứa ＠[CEO] và đoạn chat các phòng ngang hàng nhau; đoạn chat phòng chính là trưởng phòng và chứa đoạn chat thành viên; cả đội mở sẵn một lần; tác vụ nằm dưới từng nhân sự**, chỉ mang đúng tên vai của đoạn chat sinh ra nó.

Luật:

- Mỗi vai đang `BẬT` trong `ops/bots.md` có đúng một dòng `ĐANG DÙNG` ở bảng dưới. Vai chưa bật có một dòng `CHỜ GỌI`: đoạn chat đã mở sẵn, không nhận việc, không ai nhắn việc tới. Chủ bật vai thì ＠[CEO] gọi nó vào việc và dòng đổi sang `ĐANG DÙNG`.
- Tên đoạn chat phòng đúng cột "Đoạn chat của phòng", tên đoạn chat thành viên đúng cột "Đoạn chat" của `ops/bots.md`. Hook `office_hook.py` đặt tên `CEO` cho đoạn chat đầu tiên và đặt tên theo chữ sau `/nhan-vai`. Mỗi công ty một CEO: đoạn chat chủ mở thêm trong thư mục này mang tên `CEO phụ`, chỉ hỏi đáp, không ghi vào sổ.
- Ô "Nằm dưới": `thư mục thương hiệu` cho CEO và đoạn chat phòng; `Phòng <tên phòng>` cho thành viên.
- **Nhắn một đoạn chat luôn gửi tới ô "Địa chỉ nhắn"**, là mã `local_…` của app, không gửi bằng tên. Nhiều thương hiệu trên cùng máy có thể có đoạn chat trùng tên như `Phòng Chiến lược và Nội dung` hay `Social`. ＠[tên] chỉ để người đọc hiểu.
- Địa chỉ nhắn lấy từ kết quả công cụ mở phiên (người mở gọi `dang_ky_phien` ngay khi mở), hoặc từ công cụ xem phiên với `self` (đoạn chat tự ghi khi nhận vai). Phải khớp thư mục công ty ở dòng "Thư mục" dưới đây. Không đoán, không chép từ sổ của thương hiệu khác.
- Ô "Mã phiên" là mã hook ghi trong `ops/phien-tu-dong.jsonl`. Nó khác địa chỉ nhắn; không dùng để nhắn.
- **Không sửa tay bảng "Đoạn chat đang dùng".** Dòng của vai chỉ ghi bằng công cụ `dang_ky_phien` của `ai-office-memory`: nhiều đoạn chat mở cùng lúc mà cùng sửa tệp này thì ghi đè nhau. Công cụ tự lấy tên, phòng, bộ não, trạng thái từ `ops/bots.md` và tự chuyển địa chỉ cũ của vai sang bảng lưu trữ.
- Đoạn chat không dùng nữa: chuyển dòng sang bảng "Đoạn chat đã lưu trữ", ghi ngày và lý do. Không nhắn tới địa chỉ trong bảng đó.

## Đoạn chat đang dùng

Thương hiệu: chưa có dữ liệu · Thư mục: chưa có dữ liệu

| Đoạn chat | Nằm dưới | Vai | Địa chỉ nhắn | Mã phiên | Bộ não | Mở ngày | Trạng thái |
|---|---|---|---|---|---|---|---|
| CEO | thư mục thương hiệu | `ceo` | chưa có dữ liệu | chưa có dữ liệu | theo gói | chưa có dữ liệu | chưa có dữ liệu |

## Đoạn chat đã lưu trữ

| Đoạn chat | Vai | Địa chỉ nhắn | Lưu trữ ngày | Lý do |
|---|---|---|---|---|

## Gọi tên khi điều phối

Mọi tin nhắn cho chủ, tin nhắn giữa các đoạn chat và dòng nhật ký trong phiếu, khi nhắc tới một nhân sự, viết ＠[tên đoạn chat]: ＠[CEO], ＠[Phòng Chiến lược và Nội dung], ＠[Nghiên cứu], ＠[Content]. Gửi tin thì gửi tới ô "Địa chỉ nhắn" của đúng dòng đó.

Ví dụ: "＠[Phòng Chiến lược và Nội dung] nhận phiếu 261205-01. ＠[Nghiên cứu] quét nỗi đau trước, ＠[Content] viết kịch bản sau."

Nhắc tới trưởng phòng là nhắc tới đoạn chat phòng.

## Nhật ký tự động

Hook trong `.claude/settings.json` chạy `src/ai_office/hooks/office_hook.py` (Windows: gọi thẳng Python của văn phòng, không cần Git Bash) và ghi mỗi sự kiện một dòng vào `ops/phien-tu-dong.jsonl`:

| `su_kien` | Ghi gì |
|---|---|
| `SessionStart` | Đoạn chat mở lúc nào, tên nếu đã đặt, khôi phục ngữ cảnh sau nén |
| `UserPromptSubmit` | Chỉ khi chủ gõ `/nhan-vai`: đoạn chat nào nhận vai nào |
| `PreToolUse` | Đoạn chat nào sinh tác vụ của vai nào (`sinh_tac_vu`), cho mã phiếu nào (`Agent` hoặc `Task`) |
| `PostToolUse` | Tự chuẩn hoá NFC và nạp lại trang `wiki/*.md` sau `Edit`/`Write` |
| `SubagentStop` | Tác vụ nào xong, mã tác vụ, mã phiếu, đường dẫn nhật ký của tác vụ (`nhat_ky_tac_vu`) |

File này không chứa nội dung tin nhắn hay bí mật. Muốn biết một phiếu do ai làm: xem ô `nguoi_lam` của phiếu, rồi tìm mã phiếu trong `ops/phien-tu-dong.jsonl` để thấy đoạn chat nào sinh tác vụ nào. Muốn đọc lại lời của tác vụ: mở đường dẫn ở ô `nhat_ky_tac_vu`.
