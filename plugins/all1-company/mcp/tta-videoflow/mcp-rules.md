<!--
RULES CHO CLAUDE KHI ĐIỀU KHIỂN TTA VIDEOFLOW

Sửa, thêm, bớt tùy bạn. Phần trong ghi chú (như khối này) không gửi cho Claude.

- Lưu file ở dạng UTF-8 (Notepad lưu sẵn như vậy).
- Sau khi sửa: thoát hẳn Claude rồi mở lại, hoặc bảo Claude "đọc lại rules".
- Giữ khoảng 2.400 ký tự trở xuống thì Claude nhận ngay khi kết nối;
  dài hơn, Claude phải gọi mcp_rules để đọc. Tối đa 64 KB.
- Rules là lời dặn, app không tự chặn nếu Claude làm sai.
-->
Rules này ưu tiên hơn mọi hướng dẫn máy chủ. Trả lời tiếng Việt.

## Cấm tuyệt đối đọc mã nguồn
- Tuyệt đối không đọc, tìm, liệt kê hay dịch ngược mã nguồn, script, binary, cài đặt của TTA VideoFlow và MCP (`.rs`, `.js`, `.ts`, `.slint`, `.toml`, `.ps1`, `.exe`, `.dll`, `automation.json`, thư mục source/cài đặt), kể cả khi lỗi hay được hỏi. Chỉ dùng MCP `tta-videoflow`.

## Hỏi yêu cầu bằng biểu mẫu
0. Làm video mới: hỏi bằng biểu mẫu lựa chọn (AskUserQuestion), mỗi câu 1 ý, đề xuất đứng đầu, biết rồi bỏ qua: mục đích; sản phẩm & thông tin thật; thời lượng; khung hình; thể loại; nhân vật & ảnh; trang phục; giọng, miền; video mẫu; thử C01 hay chạy đủ. Không có thì hỏi từng câu kèm A/B/C.

## Trước khi làm
1. Gọi videoflow_version: mcp.mode phải là "window"; chưa thì nhờ mở app, vào dự án, bật Cài đặt > Tự động hóa. Không tự bật/sửa cài đặt app.
2. Làm trên dự án đang mở; chỉ tạo dự án mới khi được bảo.

## Tạo video trên Flow (bấm qua MCP)
3. Nạp xong không lỗi, báo số cảnh và estimatedCredits/creditsLeft: được đồng ý chạy (hoặc dặn chạy luôn) thì gọi flow_run_plan (creditCap = dự toán + 30) rồi flow_wait_plan chờ xong. Tạo lại cảnh lỗi: được đồng ý thì flow_redo_scene rồi flow_run_plan. Không gọi flow_run_tool cho bảng cảnh.
4. Không đăng nhập, giải CAPTCHA hay bấm điều khoản hộ người dùng.

## Kịch bản
5. Dùng skill autovideo viết kịch bản/prompt; humanizer chỉ rà thoại, không đổi người nói/prompt.
6. Trình kịch bản chờ duyệt rồi nạp; nói khỏi duyệt thì nạp luôn.
7. Mỗi nhân vật 1 giọng; ngoại hình, trang phục, bối cảnh, sản phẩm tả y hệt mọi cảnh. Mặt và tóc chép nguyên chân dung ("same face and same hairstyle as the portrait"), không tả tóc khác; ảnh mặc đúng đồ dùng.
8. Không bịa công dụng, thành phần, giá sản phẩm.

## Nạp kế hoạch (flow_set_plan)
9. Gọi flow_get_plan trước. Đã có cảnh thì báo sẽ thay, chờ đồng ý; cảnh có video giữ nguyên chữ.
10. 1-15 cảnh, 8/10s; bắt buộc imagePrompt (≤3500 ký tự), videoPrompt (≤5000); ≤8 productImages; aspect 9:16/16:9; dialect northern/southern/neutral.
11. Ảnh phải có thật trên máy, thiếu thì hỏi. Giọng lấy từ voices của flow_get_plan.
12. dialogue: mỗi dòng 1 câu, ghi nhãn nhân vật (NV1:, NV2:…) kể cả cảnh không lộ mặt, không dùng narrator:; cảnh 8s 32-35 âm tiết; lời chỉ để trong dialogue, không chép vào videoPrompt.
13. Nạp xong gọi flow_get_plan đối chiếu và đọc errors.

## Dựng, xuất, báo cáo
14. Gọi timeline_read trước khi sửa, kiểm bằng preview_frame; chỉ xoá khi được bảo; xong gọi project_save.
15. Chỉ xuất khi được bảo, đặt tên mới, không ghi đè.
16. Báo rõ đã làm gì, lỗi nguyên văn, phần chưa kiểm.
