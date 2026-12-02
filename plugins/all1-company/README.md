# all1-company

Plugin Claude Code để dựng và vận hành một công ty AI xây dựng thương hiệu. Một CEO AI làm việc trực tiếp với chủ doanh nghiệp và điều phối đội nhân sự AI theo vai: Leader, Nghiên cứu, Content, Media, Chăm sóc mạng xã hội, và 10 vai module bật theo nhu cầu. Mọi dữ kiện nằm trong một bộ não chung bằng file Markdown. Mọi việc chi tiền, đăng bài, nhắn khách đều chờ chủ duyệt.

## Chín lệnh

| Lệnh | Dùng khi |
|---|---|
| `/all1-company:khoi-tao` | Dựng công ty cho một thương hiệu, trong một thư mục trống |
| `/all1-company:them-nhan-su` | Bật thêm một vai module cho công ty đang chạy |
| `/all1-company:kiem-tra` | Tự kiểm công ty đã dựng: thiếu file, lệch sổ, 3 bài thử hành vi |
| `/all1-company:nang-cap` | Đưa công ty đang chạy lên bản skill mới; chủ duyệt từng thay đổi |
| `/all1-company:dang-da-kenh-tu-dong` | Soạn caption, hẹn giờ trong chat, đăng đúng bảng đã duyệt bằng Claude in Chrome. Dùng được cả khi chưa dựng công ty |
| `/all1-company:autovideo` | Đạo diễn video AI: phân tích video mẫu, chọn dạng, kịch bản, dự toán, prompt, dựng, kiểm. Dùng được cả khi chưa dựng công ty. Cần cài thêm công cụ theo `skills/autovideo/CAI-DAT.md` |
| `/all1-company:tta-flow` | Đồng hành lên kịch bản theo `autovideo`, nạp bảng cảnh và điều khiển ứng dụng **TTA VideoFlow** qua MCP `tta-videoflow` (đã tích hợp sẵn trong `mcp/tta-videoflow/`) |
| `/all1-company:cai-dat` | Kiểm máy, hỏi bạn một lần chọn mức, tự cài vào thư mục riêng (không cần winget, không cần quyền quản trị), tự kiểm lại. Hỗ trợ thêm `-Phan videoflow` / `phan videoflow` để đăng ký MCP và cài app TTA VideoFlow |
| `/all1-company:van-phong` | Mở văn phòng trực quan trong app Claude Desktop. Tuỳ chọn, cần Node |

## Cài

Chép thư mục này vào `~/.claude/skills/all1-company`, rồi mở một phiên mới. Hoặc cài qua marketplace:

```
claude plugin marketplace add <đường dẫn hoặc chủ-kho/tên-kho>
claude plugin install all1-company@all1
```

## Cần gì

App Claude Desktop hoặc Claude Code, tài khoản gói trả phí. Không cần Node, Python hay Git, trừ lệnh `van-phong` cần Node.

Plugin không có hook, không có máy chủ MCP, không kèm chương trình cài đặt nào. Nó gồm skill, file khuôn, và vài script dựng, nén video của hai lệnh đăng bài và làm video. Các skill của plugin dùng lệnh chép file. Riêng vai module `san-xuat`, nếu chủ bật, có công cụ chạy lệnh để gọi phần mềm dựng do chủ tự cài.

## Thư mục

- `skills/`: chín skill của plugin (gồm cả `tta-flow` nhúng sẵn `references/humanizer.md` và dùng chung `autovideo`).
- `mcp/tta-videoflow/`: gói máy chủ MCP `tta-videoflow` (binary bản mỏng, `mcp-rules.md`, `install.ps1`, `install.sh`) để kết nối Claude với cửa sổ ứng dụng TTA VideoFlow.
- `templates/`: khuôn công ty, được `khoi-tao` chép vào thư mục thương hiệu thành `CLAUDE.md`, `.claude/agents/`, `.claude/skills/` và `brain/`. Skill của vai module nằm trong `templates/modules/<vai>/skills/`, chỉ được chép khi bật vai đó.
- `THIRD-PARTY-NOTICES.md`: nguồn và giấy phép của các skill phỏng theo nguồn mở.

Hướng dẫn chạy thử từng bước nằm ở `HUONG-DAN-MAY-SACH.md` tại thư mục gốc của bộ skill.
