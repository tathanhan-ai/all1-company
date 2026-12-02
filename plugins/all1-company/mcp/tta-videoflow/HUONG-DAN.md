# TTA VideoFlow MCP: gói cài đặt

Cho Claude điều khiển ứng dụng TTA VideoFlow đang mở trên máy. Gồm máy chủ MCP và file rules. Dùng cho Windows 64-bit.

## Bộ ba gói (cài theo thứ tự)

| Thứ tự | Gói | Để làm gì |
|---|---|---|
| 1 | Ứng dụng TTA VideoFlow (`TTA-VideoFlow-Setup.exe`) | Tạo video trên Google Flow, dựng, xuất |
| 2 | **`TTA-VideoFlow-MCP` (gói này)** | Cho Claude điều khiển ứng dụng, kèm file rules |
| 3 | `TTA-Flow-Skills` | Dạy Claude quy trình làm video (`/tta-flow`) |

Mỗi người tự đăng nhập Claude và Google Flow bằng tài khoản của mình. Gói không chứa thông tin đăng nhập nào.

## Trong gói có gì

| Thành phần | Tệp | Nguồn |
|---|---|---|
| Máy chủ MCP `tta-videoflow` | `server\tta-videoflow-mcp.exe` | Build từ mã nguồn TTA VideoFlow, bản chỉ nối vào ứng dụng (không tự xử lý video) |
| Rules cho Claude | `mcp-rules.md` | Viết cho TTA VideoFlow, sửa được (mục "Sửa rules") |
| Mở file rules để sửa | `sua-rules.cmd` | |

## Cài

1. Cài ứng dụng TTA VideoFlow trước.
2. Chép **cả thư mục `TTA-VideoFlow-MCP`** sang máy (hoặc file zip rồi giải nén).
3. Thoát hẳn Claude (cả biểu tượng ở khay hệ thống).
4. Bấm đúp `CAI-DAT.cmd`, rồi mở lại Claude.

Trình cài đặt chép máy chủ và rules vào `%USERPROFILE%\TTA-VideoFlow-MCP` (rules đã có thì giữ nguyên) và đăng ký MCP `tta-videoflow` cho Claude Desktop và Claude Code (file cấu hình được sao lưu `.bak` trước khi sửa). Máy chưa mở tab Code lần nào thì trình cài đặt không thấy Claude Code: mở tab Code một lần rồi cài lại.

Tùy chọn: `-InstallDir "D:\TTA-MCP"`, `-NoDesktop`, `-NoClaudeCode`, `-OverwriteRules`.

## Bật Tự động hóa trong ứng dụng

MCP nói chuyện với ứng dụng qua công tắc **Cài đặt > Tự động hóa > Script và ứng dụng**:

```
Claude → tta-videoflow-mcp.exe → cổng nội bộ 127.0.0.1 → cửa sổ TTA VideoFlow đang mở
```

- Bật, ứng dụng mở một cổng **chỉ nhận kết nối từ chính máy này**, và ghi địa chỉ cùng mã kết nối vào `%APPDATA%\com.tta.videoflow\automation.json`. MCP đọc tệp đó để tự tìm ứng dụng.
- Mỗi tài khoản Windows bật một lần; ứng dụng nhớ cho các lần sau.
- Khi dùng: mở ứng dụng và **vào một dự án** (không dừng ở màn hình Bắt đầu). Đóng ứng dụng thì MCP báo "hãy mở ứng dụng".
- Lưu ý: khi bật, chương trình nào trên máy đọc được tệp kết nối cũng điều khiển được ứng dụng thay bạn (đọc, ghi tệp trong thư mục người dùng, dùng Flow bằng tài khoản đang đăng nhập). Không dùng nữa thì tắt.
- Claude không tự bật công tắc này.

## Sửa rules

Gói kèm sẵn bộ rules điều khiển ứng dụng: kết nối, kịch bản, nạp kế hoạch, bấm chạy tạo video (`flow_run_plan`), dựng, xuất, và cấm tuyệt đối đọc mã nguồn/tệp cài đặt của ứng dụng.

- **Trên máy đã cài:** bấm đúp `sua-rules.cmd`, sửa, lưu, rồi mở lại Claude.
- **Mang rules sang máy khác:** sửa `mcp-rules.md` trong thư mục gói trước khi chép. Máy đã cài từ trước muốn nhận bản này thì chạy `install.ps1 -OverwriteRules`.
- **Để file rules ở chỗ khác:** đặt biến môi trường `CONCAT_MCP_RULES` trỏ tới file đó.

Kiểm tra: hỏi Claude "gọi mcp_rules và cho tôi xem rules".

## Đăng ký tay

Thêm vào `claude_desktop_config.json`:

```json
{ "mcpServers": { "tta-videoflow": { "command": "C:\\đường\\dẫn\\tta-videoflow-mcp.exe", "args": ["auto"] } } }
```

Giấy phép và thành phần bên thứ ba: `server\LICENSE`, `server\THIRD_PARTY_NOTICES.md`.
