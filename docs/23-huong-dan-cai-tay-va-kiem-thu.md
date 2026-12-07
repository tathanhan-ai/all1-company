# Hướng dẫn cài tay và kiểm thử VanPhongAI trên Windows VPS

- **Áp dụng cho:** gói `VanPhongAI-v5.1.5.zip` trở đi, máy chưa cài VanPhongAI (hoặc đã gỡ bằng `go-cai-dat.ps1`).
- **Người làm:** kỹ thuật viên hoặc chủ, ngồi trước máy (Remote Desktop).
- **Quy tắc quan trọng:** chạy mọi tệp cài bằng cách nhấp đúp trong Explorer, **không** chạy từ một đoạn chat Claude. Lệnh chạy từ đoạn chat nằm trong vùng chứa của Claude Desktop (VPS-07), dịch vụ bật ra sẽ không giống máy khách.

## A. Chuẩn bị (5 phút)

1. Claude Desktop đã cài và đã đăng nhập tài khoản Claude.
2. Muốn thử cả bước cài plugin như máy khách: Claude Desktop → Plugins → gỡ plugin `vanphong-ai` cũ.
3. Kiểm gói không hỏng (tuỳ chọn). Mở PowerShell, chạy:

   ```powershell
   (Get-FileHash "$env:USERPROFILE\Desktop\VanPhongAI-v5.1.5.zip").Hash
   ```

   Kết quả phải trùng dòng trong `VanPhongAI-v5.1.5.zip.sha256` (không phân biệt hoa thường).

## B. Cài đặt

1. **Giải nén:** nhấp phải `VanPhongAI-v5.1.5.zip` → Extract All… → gõ `C:\` → Extract. Được thư mục `C:\VanPhongAI-v5.1.5`. Đổi tên thành `C:\VanPhongAI`.
2. **Chạy bộ cài:** mở `C:\VanPhongAI`, nhấp đúp `CAI-DAT-NHANH.cmd`. Cửa sổ đen hiện các bước `==>`:
   - kiểm/cài Node.js, dựng Python riêng ở `%USERPROFILE%\.ai-office` (cần mạng, vài phút);
   - đóng gói plugin. Máy không có lệnh `claude` nên bộ cài in đường dẫn `C:\VanPhongAI\vanphong-ai-plugin.zip` để tải lên tay (bước C).
3. **Tạo công ty:** cùng cửa sổ hỏi tiếp:
   - "Bạn có muốn đặt tên thương hiệu và mở ngay Văn phòng 2D/3D…?" → Enter (Có).
   - "1. Nhập tên thương hiệu" → gõ tên thử, **khác `all1`** (ví dụ `Thử Nghiệm Cài Tay`). Claude Desktop vẫn nhớ đã tin cậy `C:\CongTyAI\all1`; tên mới thì mới thấy bước "Tin cậy" như máy khách.
   - "2. Chọn mẫu ngành" → gõ số 1–6.
   - "3. Thư mục gốc chứa các công ty" → Enter (`C:\CongTyAI`).
4. Bộ cài bật web và **mở trình duyệt** ở `http://127.0.0.1:3100/?token=…`. Liên kết có mã đăng nhập: không gửi cho ai.
5. "Đăng ký tự bật lại Văn phòng khi VPS khởi động lại…?" → Enter (Có). Bộ cài đăng ký các task chạy nền và watchdog Claude Desktop.
6. "Bật tự đăng nhập Windows?" → Enter (Không). Chỉ bật khi chủ đồng ý rõ ràng.
7. **Claude Desktop tự mở** một đoạn chat mới ở `C:\CongTyAI\<tên-không-dấu>`, ô chat điền sẵn `/truc-ban`:
   - lần đầu app hỏi tin cậy thư mục: bấm **Tin cậy**;
   - nhấn **Enter**. Đây là đoạn chat CEO (Trực ban): từ giờ web gửi việc vào đây.
8. Cửa sổ đen in khung "VĂN PHÒNG AI 2D/3D ĐÃ SẴN SÀNG!". Nhấn phím bất kỳ để đóng.

## C. Tải plugin lên Claude Desktop (tuỳ chọn)

Claude Desktop → Plugins → **Tải lên Plugin** → chọn đúng tệp `C:\VanPhongAI\vanphong-ai-plugin.zip`. Không chọn thư mục, không chọn gói `VanPhongAI-v*.zip`. Plugin thêm các lệnh `/vanphong-ai:...`; luồng phỏng vấn web và Trực ban chạy được cả khi chưa có plugin.

## D. Kiểm thử

### D1. Ngay sau khi cài

| Kiểm | Cách xem | Đạt khi |
|---|---|---|
| Task chạy nền | PowerShell: `Get-ScheduledTask AI-Office-* \| Select TaskName, State` | 8 task: `Backup-03h`, `Daily-07h`, `Daily-08h`, `Daily-21h`, `Daily-22h`, `Desktop`, `Ops-3h`, `Startup`; không cái nào `Disabled` |
| Số phiên bản | PowerShell: `(Invoke-RestMethod http://127.0.0.1:8080/api/overview).version` | `5.1.5` |
| Chỗ dữ liệu máy | Explorer: `%USERPROFILE%\.ai-office` | Có `venv`, `workspaces.json`; trong `workspaces.json` dòng `engine_version` là `5.1.5` |
| Thư mục công ty | Explorer: `C:\CongTyAI\<tên-không-dấu>` | Có `CLAUDE.md`, `ops`, `wiki`, `.claude` |
| Trực ban | Thanh bên Claude Desktop | Thư mục công ty có một đoạn chat CEO, không có đoạn chat phòng nào (đội mở sau phỏng vấn) |

### D2. Phỏng vấn trên web

1. Trang web là cổng CRM. Hộp **"Kể cho Claude về doanh nghiệp của bạn"** tự mở với công ty mới.
   - Thấy "Đang chờ Trực ban vào ca…": đoạn chat CEO chưa nhận ca. Quay lại bước B7 (bấm Tin cậy, nhấn Enter).
2. Claude chào và hỏi câu đầu. Trả lời trong ô "Trả lời Claude, hoặc dán link website / fanpage / bảng giá…" → **Gửi**. Dán thử một link fanpage hay website để xem Claude đọc rồi hỏi ít hơn.
3. Theo dõi khung **"Tiến độ 6 chủ đề"**: doanh nghiệp, sản phẩm, khách hàng, giọng điệu, kênh và ngân sách, mục tiêu.
4. Hết mỗi chủ đề có một thẻ đề xuất: thử đủ ba nút **Duyệt**, **Yêu cầu sửa** (Claude gửi lại bản mới), **Từ chối** (Claude hỏi lại chủ đề đó).
5. Đủ 6 chủ đề: thẻ **tổng kết** (hồ sơ + đội hình đề xuất) → **Duyệt**.
6. Web báo bước cuối: mở Claude Desktop, vào đoạn chat CEO.

Đạt khi: Claude chỉ ghi đúng lời mình nói (không tự bịa số liệu); số chỗ chưa trả lời ghi "chưa có dữ liệu".

### D3. Mở đội

1. Trong đoạn chat CEO trên Claude Desktop, ô bước tiếp hỏi "Mở đoạn chat cho đội vừa duyệt?" → bấm **Mở đội ngay**. App chỉ cho mở đoạn chat mới khi chính chủ bấm, nên bước này luôn làm tay.
2. CEO mở từng đoạn chat **"Phòng …"**. App có thể hỏi khi đặt bộ não đắt hơn (Opus): chủ tự quyết.

Đạt khi:
- Thanh bên: dưới thư mục công ty có CEO và các đoạn chat "Phòng …" nằm ngang hàng.
- Thành viên của phòng nằm lồng dưới đoạn chat phòng đó.
- `C:\CongTyAI\<tên-không-dấu>\ops\so-phien.md` có một dòng `ĐANG DÙNG` cho mỗi đoạn chat.
- Web báo danh sách đoạn chat đã mở.

### D4. Khởi động lại VPS (tuỳ chọn)

1. Khởi động lại VPS, đăng nhập Remote Desktop.
2. Chờ 2–3 phút. Mở lại liên kết web đã lưu (hoặc chạy `C:\VanPhongAI\KHOI-DONG-VAN-PHONG.cmd`).

Đạt khi: web chạy lại mà không phải bấm gì; web không còn báo "Đang chờ Trực ban vào ca…" (watchdog `AI-Office-Desktop` gọi Trực ban vào ca mỗi 2 phút).

## E. Khi gặp lỗi

- Chụp màn hình cửa sổ đen (cuộn lên dòng `LỖI`) hoặc trang web đang lỗi, gửi cho người hỗ trợ kèm bước đang làm (ví dụ "B2" hay "D3").
- Không xoá tay thư mục cài. Muốn làm lại từ đầu thì chạy gỡ đúng cách:

  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\go-cai-dat.ps1 -XoaCaDuLieu
  ```

  Lệnh hỏi gõ "đồng ý"; mọi thứ được dời vào `C:\SaoLuu-VanPhongAI\<giờ>`, không xoá. Đoạn chat Claude Desktop đang đứng trong thư mục công ty làm thư mục bị khoá: lưu trữ (archive) các đoạn chat đó trước.
