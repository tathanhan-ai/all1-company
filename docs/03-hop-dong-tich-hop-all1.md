# Chuẩn kết nối ALL1 cho công ty AI

Tài liệu này dành cho đội phát triển ALL1. Nó đề xuất cách ba phần mềm ALL1 Browser, ALL1 WorkFlow và ALL1 Chat nhận việc từ đội nhân sự AI của `all1-company`.

Đây là đề xuất về hình dạng. Người viết chưa đọc mã nguồn hay tài liệu API của ALL1, nên tên lệnh và trường dữ liệu cần đội phát triển chỉnh theo thực tế.

## 1. Hiện trạng và đích đến

| | Hiện nay | Đích đến |
|---|---|---|
| Nhân sự AI giao việc cho ALL1 | Bằng file: gói bàn giao trong `brain/ban-giao/`, người vận hành thao tác tay | Bằng lệnh: mỗi phần mềm mở một máy chủ MCP chạy trên máy |
| ALL1 trả kết quả cho nhân sự AI | Người vận hành dán link, hoặc để file vào `brain/dau-vao/` | Lệnh đọc trả dữ liệu đã che thông tin cá nhân |
| Người duyệt | Chủ duyệt trong chat với CEO AI; người vận hành bấm nút trong ALL1 | Giữ nguyên hai lớp này |

Lý do chọn MCP: Claude Code gắn được máy chủ MCP cho từng nhân sự qua trường `mcpServers` trong hồ sơ, nên mỗi vai chỉ thấy đúng công cụ của mình.

## 2. Bảy nguyên tắc

1. **Bí mật không rời ALL1.** Không lệnh nào trả về mật khẩu, cookie, mã đăng nhập, token. Nhân sự AI chỉ thấy mã kênh và tên hiển thị.
2. **Chỉ kênh chính chủ.** Lệnh chỉ làm việc với các kênh của thương hiệu đã ghi trong `brain/wiki/kenh-tai-nguyen.md`. Không có lệnh tạo tài khoản, nuôi tài khoản, kết bạn hàng loạt, hay điều khiển nhiều tài khoản đóng vai khách. Các tính năng đó của ALL1 Browser nằm ngoài phạm vi kết nối này.
3. **Đọc trước, ghi sau.** Triển khai lệnh đọc trước. Lệnh ghi chỉ mở khi lệnh đọc đã chạy ổn.
4. **Lệnh ghi mặc định là chạy thử.** Mọi lệnh ghi có `dry_run`, mặc định `true`, trả về đúng những gì sẽ xảy ra mà chưa làm gì.
5. **Người bấm nút cuối cùng.** Lệnh ghi thật chỉ tạo một mục chờ trong ALL1. Người vận hành xem và bấm xác nhận trong chính giao diện ALL1. Tham số "đã duyệt" do agent gửi lên không thay được thao tác đó.
6. **Che thông tin cá nhân tại nguồn.** Bình luận, tin nhắn xuất ra đã bỏ tên thật, số điện thoại, địa chỉ. Người nói được thay bằng một mã không truy ngược được.
7. **Ghi vết.** Mỗi lệnh ghi lưu: vai nào gọi, mã phiếu việc, lúc nào, nội dung gì, ai xác nhận.

## 3. ALL1 Browser

Vai dùng: `social`, và `seeding` khi được bật.

| Lệnh đề xuất | Loại | Nhận | Trả |
|---|---|---|---|
| `list_channels` | Đọc | Không | Danh sách kênh: mã kênh, nền tảng, tên hiển thị, link, trạng thái |
| `get_metrics` | Đọc | Mã kênh, từ ngày, đến ngày | Từng bài: link, ngày đăng, lượt xem, tương tác, lượt nhắn tin hoặc bấm link nếu có |
| `list_comments` | Đọc | Mã kênh, từ ngày, đến ngày | Từng bình luận: mã, link bài, nội dung, thời điểm, mã người nói đã che |
| `create_post_draft` | Ghi | Mã kênh, chú thích, đường dẫn file hình hoặc video, giờ đăng, mã phiếu việc, `dry_run` | Mã bản nháp và bản xem trước |
| `get_post_status` | Đọc | Mã bản nháp hoặc mã bài | Trạng thái: chờ người xác nhận, đã hẹn giờ, đã đăng, lỗi; kèm link khi đã đăng |
| `create_reply_draft` | Ghi | Mã bình luận, nội dung, số dòng trong trang câu hỏi thường gặp đã duyệt | Mã bản nháp trả lời, chờ người xác nhận |

Giới hạn an toàn riêng:

- `create_post_draft` không đăng. Bài chỉ đi khi người vận hành xác nhận trong ALL1 Browser.
- Mỗi cặp mã phiếu việc và mã kênh chỉ tạo được một bản nháp. Gọi lại thì trả về bản nháp cũ.
- `create_reply_draft` từ chối nội dung không khớp nguyên văn một câu trả lời đã duyệt.
- Không có lệnh xoá bài, sửa bài đã đăng, nhắn tin riêng, kết bạn, theo dõi.

Trước mắt, bàn giao tay: `brain/ban-giao/all1-browser/<YYYY-MM-DD>/<mã việc>/` gồm `BAN-GIAO.md`, mỗi kênh một file chú thích, và file hình hoặc video. Người vận hành báo lại link. Số liệu và bình luận: người vận hành xuất ra `brain/dau-vao/`.

## 4. ALL1 WorkFlow

Vai dùng: `media`.

| Lệnh đề xuất | Loại | Nhận | Trả |
|---|---|---|---|
| `list_templates` | Đọc | Không | Các khuôn dựng có sẵn: mã, tên, kích thước, các vùng nội dung |
| `create_render_job` | Ghi | Mã khuôn, lời đọc, phụ đề `.srt`, danh sách hình hoặc câu lệnh tạo hình, màu và phông theo bộ nhận diện, thông số xuất, mã phiếu việc, `dry_run` | Mã lệnh dựng, ước tính thời gian và chi phí |
| `get_render_job` | Đọc | Mã lệnh dựng | Trạng thái, tiến độ, đường dẫn bản xem trước, đường dẫn file kết quả, lỗi |
| `list_assets` | Đọc | Loại tài nguyên | Hình, nhạc, giọng đọc có sẵn và quyền dùng thương mại của từng thứ |

Giới hạn an toàn riêng:

- Lệnh dựng có chi phí lớn hơn 0 chỉ chạy khi người vận hành xác nhận trong ALL1 WorkFlow.
- Kết quả dựng là bản nháp. Video chỉ được đăng sau khi qua chấm chéo và chủ duyệt.
- Không nhận hình có người thật khi chưa có ghi nhận cho phép.

Đầu vào đã sẵn dạng: skill `video-mot-khung-hinh` của Media ghi ra đúng bốn file `huong-dan-dung.md`, `loi-doc.txt`, `phu-de.srt`, `prompt-hinh.md`. Lệnh `create_render_job` nên nhận được bốn file này mà không cần chuyển đổi.

Trước mắt, bàn giao tay: `brain/ban-giao/all1-workflow/<mã việc>/` gồm `BAN-GIAO.md` và bốn file trên. Người vận hành dựng, rồi để file video vào `brain/dau-vao/` hoặc báo đường dẫn.

### Phụ lục 4A: Ánh xạ thực tế với TTA VideoFlow MCP (`tta-videoflow`)

Trên nhánh `tich-hop-tta-videoflow`, gói đã kèm sẵn skill `/all1-company:tta-flow` và máy chủ MCP mỏng `plugins/all1-company/mcp/tta-videoflow/` kết nối trực tiếp tới cửa sổ **TTA VideoFlow** qua cổng cục bộ `127.0.0.1` + mã xác thực trong `com.tta.videoflow/automation.json`:

| Nhóm lệnh chuẩn | Tool thực tế của `tta-videoflow` | Loại | Ghi chú |
|---|---|---|---|
| Kiểm tra kết nối & luật | `videoflow_version`, `mcp_rules`, `flow_status` | Đọc | Yêu cầu `mcp.mode == "window"` và người dùng đã tự bật Tự động hóa + đăng nhập Google Flow |
| Đọc bảng cảnh & tài nguyên | `flow_get_plan`, `project_list`, `timeline_read`, `preview_frame` | Đọc | Trả danh sách giọng (`voices`), cảnh, `estimatedCredits`, `creditsLeft`, lỗi và khung xem trước |
| Nạp kế hoạch (0 tín dụng) | `flow_set_plan`, `flow_redo_scene` | Ghi (không tiêu phí) | Ghi bảng cảnh vào `<dự-án>/flow-plan.json`; giữ nguyên video của cảnh không đổi |
| Tạo video & xuất MP4 | `flow_run_plan` (bắt buộc `creditCap`), `flow_wait_plan`, `flow_stop_plan`, `flow_export_project` | Ghi (chờ người dùng xác nhận) | Chạy theo `mcp-rules.md`, chỉ kích hoạt khi người dùng đồng ý rõ |

*Ghi chú đa nền tảng:* `tta-videoflow-mcp` và bộ dựng Timeline/Xuất MP4 hỗ trợ Windows, macOS và Linux (định danh `com.tta.videoflow`). Cửa sổ Google Flow tích hợp hiện hỗ trợ đầy đủ trên Windows (`WebView2`); macOS và Linux chạy đầy đủ dựng/xuất qua MCP.

## 5. ALL1 Chat

Vai dùng: `sale-cskh`, `san-pham-dao-tao`, `nghien-cuu`.

| Lệnh đề xuất | Loại | Nhận | Trả |
|---|---|---|---|
| `push_knowledge` | Ghi | Danh sách câu hỏi và câu trả lời đã duyệt, bảng giá, mỗi mục kèm nguồn và ngày duyệt, `dry_run` | Bảng so sánh: mục nào thêm, sửa, gỡ |
| `list_unanswered` | Đọc | Từ ngày | Các câu khách hỏi mà trợ lý chưa trả lời được, đã che thông tin cá nhân |
| `export_conversations` | Đọc | Từ ngày, đến ngày | File hội thoại đã che thông tin cá nhân |
| `get_chat_stats` | Đọc | Từ ngày, đến ngày | Số hội thoại, số lần chuyển cho người thật, số đơn chốt nếu ALL1 Chat có ghi |

Giới hạn an toàn riêng:

- `push_knowledge` chỉ nhận mục có ngày chủ duyệt. Mục thiếu ngày duyệt bị từ chối cả lô.
- Không có lệnh để agent nhắn trực tiếp cho khách.
- Giá và khuyến mãi quá ngày hết hiệu lực bị gỡ khỏi trợ lý ở lần đẩy kế tiếp.

Trước mắt, bàn giao tay: `brain/ban-giao/all1-chat/<YYYY-MM-DD>/` gồm `BAN-GIAO.md` và nội dung lấy nguyên văn từ `brain/wiki/faq-da-duyet.md`, `brain/wiki/san-pham.md`. Mỗi tuần người vận hành xuất hội thoại đã che thông tin cá nhân vào `brain/dau-vao/`.

## 6. Bộ não và ALL1

Thư mục `brain/` là định dạng trao đổi. Nếu ALL1 có nơi lưu tri thức thương hiệu, đề xuất nhập và xuất đúng cấu trúc `brain/wiki/`: mỗi trang một file Markdown, tiêu đề mục giữ nguyên. Bản đồ đầy đủ ở `plugins/all1-company/templates/brain/README.md`.

File là bản gốc. Mọi nơi khác, gồm cả Notion, là bản soi một chiều.

## 7. Quy ước chung cho mọi lệnh

| Hạng mục | Đề xuất |
|---|---|
| Cách chạy | Mỗi phần mềm ALL1 mở một máy chủ MCP trên máy, chỉ nghe ở địa chỉ nội bộ, cần mã truy cập do ALL1 cấp |
| Gắn cho vai | Khai báo trong `mcpServers` ở hồ sơ từng vai. `social` chỉ có Browser, `media` chỉ có WorkFlow, `sale-cskh` chỉ có Chat |
| Hỏi quyền | Thêm mọi lệnh ghi vào danh sách `ask` trong `.claude/settings.json` của công ty, để app hỏi chủ trước mỗi lần gọi |
| Mã phiếu việc | Mọi lệnh ghi bắt buộc có mã phiếu việc. ALL1 lưu mã này để truy vết |
| Lỗi | Trả về mã lỗi, lời giải thích, và có nên thử lại hay không |
| Giới hạn tần suất | ALL1 tự giới hạn theo kênh. Vượt giới hạn thì trả lỗi, không xếp hàng âm thầm |
| Thời gian | Mọi thời điểm ghi theo giờ Việt Nam, có múi giờ |

## 8. Skill nào sẽ dùng lệnh nào

| Skill trong gói | Hiện làm tay | Khi có lệnh |
|---|---|---|
| `ban-giao-all1` | Tạo thư mục gói bàn giao | Gọi `create_post_draft`, `create_render_job` hoặc `push_knowledge` ở chế độ chạy thử, ghi kết quả vào phiếu, rồi gọi thật sau khi chủ duyệt |
| `bao-cao-kenh` | Đọc file số liệu trong `brain/dau-vao/` | Gọi `get_metrics` |
| `phan-loai-binh-luan` | Đọc file bình luận trong `brain/dau-vao/` | Gọi `list_comments`, rồi `create_reply_draft` cho câu khớp trang câu hỏi thường gặp |
| `quet-noi-dau` | Đọc file tin nhắn trong `brain/dau-vao/` | Gọi `list_unanswered`, `export_conversations` |
| `video-mot-khung-hinh` | Ghi bốn file cho người dựng | Gọi `list_templates`, `list_assets` để chọn đúng khuôn và tài nguyên |

Khi có lệnh, chỉ phần "Đầu vào" và "Sau khi làm xong" của các skill trên đổi. Danh sách kiểm và cổng duyệt giữ nguyên.

## 9. Lộ trình đề xuất

| Chặng | Nội dung | Điều kiện sang chặng sau |
|---|---|---|
| 0 | Bàn giao tay bằng file. Đang ở đây | Dây chuyền lõi chạy ổn với ít nhất một thương hiệu |
| 1 | Lệnh đọc: `list_channels`, `get_metrics`, `list_comments`, `list_unanswered`, `list_templates`, `list_assets` | Số liệu từ lệnh khớp số liệu xuất tay trong hai tuần |
| 2 | Lệnh ghi có người xác nhận trong ALL1: `create_post_draft`, `create_render_job`, `push_knowledge` | Một tháng không có bài nào đi sai kênh, sai nội dung |
| 3 | Lệnh `create_reply_draft` cho câu trả lời khớp nguyên văn câu đã duyệt | Xét sau, theo số liệu chặng 2 |

Chi tiền và đổi ngân sách không nằm trong lộ trình tự động nào.

## 10. Câu hỏi cho đội phát triển

1. ALL1 Browser đã có API nội bộ trên máy chưa? Nếu có, API đó có trả về bí mật của tài khoản không?
2. ALL1 Browser phân biệt kênh chính chủ của thương hiệu với các tài khoản khác bằng cách nào?
3. ALL1 WorkFlow nhận đầu vào dựng ở dạng nào? Có khuôn video dọc cố định chưa?
4. ALL1 Chat lưu câu hỏi chưa trả lời được ở đâu? Có sẵn bước che thông tin cá nhân khi xuất chưa?
5. Ba phần mềm có chung một cơ chế người vận hành xác nhận không, hay mỗi phần mềm một kiểu?
6. Có nhật ký thao tác để đối chiếu với mã phiếu việc không?
