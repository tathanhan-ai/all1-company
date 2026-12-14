# 25. Bản đồ những chỗ Claude Desktop chờ chủ

Mục tiêu: chủ điều hành được trọn trên web (máy tính hoặc điện thoại), không phải ra máy chạy Claude Desktop. Bảng dưới rà
đủ 34 loại hook của Claude Code (danh sách chính thức: <https://code.claude.com/docs/en/hooks>, đọc ngày 2026-12-07) và
các hộp riêng của app Claude Desktop. Mỗi dòng: chỗ chờ, đường lên web, việc còn phải làm ở máy.

## 1. Đã lên web

| Chỗ chờ trong Claude Desktop | Hook | Trên web | Không trả lời kịp |
|---|---|---|---|
| Câu hỏi nhiều lựa chọn (`AskUserQuestion`), kể cả câu chọn nhiều đáp án | `PreToolUse` `AskUserQuestion` | Thẻ "Xin ý kiến Chủ doanh nghiệp"; ô vuông cho câu chọn nhiều | Đoạn chat CEO trực ban: câu ở lại trên web (`cho_web`), trả lời lúc nào thì tới CEO như lệnh mới. Đoạn chat phòng, thành viên có trong sổ đội (có vai và mã đoạn chat): câu cũng ở lại; câu trả lời tới CEO, CEO nhắn lại đoạn chat đó bằng `SendMessage` và làm rõ nếu cần; nút "Giao CEO xử lý" thay cho "Giao quyền Claude tự quyết". Web bận hay tắt: hook ghi thẳng câu hỏi vào kho (`question_watch.ghi_thang`), đoạn chat của đội không bao giờ mở hộp của app. Đoạn chat ngoài sổ: sau 540 giây app tự hỏi, thẻ rời web |
| Hộp "bước tiếp" cuối lượt (câu hỏi + nút) | `PostToolUse` `mcp__ccd_turn__wrap_up` | Thẻ "Hỏi bước tiếp"; bấm thì tới CEO như lệnh; hộp của đoạn chat phòng, thành viên thì CEO chuyển tới đoạn chat đó | Thẻ ở lại; chủ bấm hay gõ trong chính đoạn chat đó ở Desktop thì thẻ tự đóng. Đoạn chat CEO trực ban và đoạn chat có trong sổ đội |
| "Cho phép Claude chạy lệnh / sửa tệp / dùng công cụ?" | `PermissionRequest` `*` | Thẻ "Claude Desktop xin quyền": ai xin, việc gì, câu lệnh nguyên văn; Cho phép một lần / Từ chối (kèm ghi chú); không chọn sẵn | Sau 580 giây app tự hỏi, thẻ rời web |
| Duyệt kế hoạch (`ExitPlanMode`) | `PermissionRequest` | Cùng thẻ trên, có nội dung kế hoạch; Duyệt kế hoạch / Chưa duyệt, sửa lại | Như trên |
| Biểu mẫu của máy chủ MCP (dạng form, tối đa 3 ô: lựa chọn, có/không, chữ hoặc số) | `Elicitation` `*` | Thẻ "Biểu mẫu cần điền": Gửi thông tin / Từ chối, mỗi ô một câu; ô chữ gõ vào ô ghi chú | Sau 580 giây app tự hỏi. Ô bắt buộc để trống hay số gõ sai thì app hỏi lại |
| Lệnh chỉ đọc trong thư mục công ty (`Get-ChildItem`, `Get-Content`, `ls`, `cat`, `find` không ghi…) | `PreToolUse` `Bash\|PowerShell` | Không hỏi nữa: hook cho phép sẵn | Lệnh nối, chuyển hướng, đọc biến môi trường, đọc ngoài thư mục công ty, hay không có trong danh sách chỉ đọc thì vẫn hỏi (lên web như dòng "Cho phép…") |
| Mở đoạn chat, tách, đặt bộ não, nhắn tin trong đội | `PreToolUse` công cụ phiên | Không hỏi nữa trong phạm vi đội (docs/22) | Ngoài phạm vi đội thì hỏi (lên web như dòng "Cho phép…") |
| Hộp còn lại chỉ app trả lời được (xem mục 2) | `Notification` (`permission_prompt`, `elicitation_dialog`, `elicitation_url_dialog`, `agent_needs_input`) | Dải đỏ "Claude Desktop đang chờ bạn ở máy": đoạn chat nào, chờ gì, giờ, nút mở đoạn chat | Dòng tự mất khi đoạn chat chạy tiếp; quá 30 phút thì ẩn |

## 2. Còn phải làm ở máy (giới hạn của app, web chỉ báo)

| Chỗ chờ | Vì sao chưa lên web được |
|---|---|
| "Mở đội ngay": mở sẵn một lần đoạn chat cho cả đội | Claude Desktop chỉ cho mở đoạn chat mới trong lượt do chính chủ gõ trong app; lệnh từ web không tính. Web có dải nhắc và nút mở đoạn chat CEO |
| Đăng nhập theo đường dẫn (MCP `elicitation_url_dialog`) | Phải mở trình duyệt trên máy để đăng nhập; hook trả lời thay thì đường dẫn không bao giờ mở. Web báo bằng dải đỏ |
| Biểu mẫu MCP lớn hoặc lồng nhau (hơn 3 ô, ô dạng đối tượng hay danh sách) | Thẻ web chỉ giữ 4 câu; để app hỏi, web báo bằng dải đỏ |
| Hộp hỏi chi phí khi đặt bộ não đắt hơn (`set_session_model`) | Hộp riêng của app, không qua hook |
| Ghi vào đường dẫn được bảo vệ: `.claude/` (hồ sơ vai, skill, cài đặt), `.git/`, `.mcp.json`, `.gitconfig`… | Claude Code chỉ nhận lời cho phép bấm trong hộp hỏi của app; quy tắc cho phép và lời "allow" của hook đều bị bỏ qua (tài liệu: permission-modes, mục Protected paths). all1 2026-12-08: chủ bấm "Cho phép" trên web 4 lần, app vẫn từ chối mà không hỏi. Hook giờ để những lần ghi này cho hộp hỏi của app; web báo bằng dải đỏ. Đổi hồ sơ vai nên đi qua bản cập nhật VanPhongAI (`upgrade-company` ghi bằng Python, không qua công cụ của Claude) |
| Tin cậy thư mục, đường dẫn `claude://` | Hộp an toàn của app; chỉ chủ bấm trên máy |
| Đăng nhập Facebook, Zalo trên Chrome của chủ | Mật khẩu chỉ chủ nhập; hook và nhân sự AI không bao giờ gõ vào ô mật khẩu |

## 3. Các hook còn lại

Không có chỗ nào chờ chủ: `SessionStart`, `Setup`, `UserPromptSubmit`, `UserPromptExpansion`, `PreSkillShellCommand`,
`PermissionDenied` (chỉ chế độ tự duyệt), `PostToolUse`, `PostToolUseFailure`, `PostToolBatch`, `MessageDisplay`,
`SubagentStart`, `SubagentStop`, `TaskCreated`, `TaskCompleted`, `Stop`, `StopFailure`, `TeammateIdle`,
`InstructionsLoaded`, `ConfigChange`, `CwdChanged`, `DirectoryAdded`, `FileChanged`, `WorktreeCreate`, `WorktreeRemove`,
`PreCompact`, `PostCompact`, `PreModelSwitch`, `PostModelSwitch`, `ElicitationResult`, `SessionEnd`. Công ty đang dùng
`SessionStart`, `UserPromptSubmit`, `PostToolUse`, `SubagentStart/Stop`, `PreCompact/PostCompact`, `Stop` cho trí nhớ,
Trực ban và sơ đồ luồng việc.

## 4. Mã

* Hook: `src/ai_office/hooks/office_hook.py` (`handle_ask_user_question_pre_tool`, `mirror_wrap_up_to_web`,
  `handle_permission_request`, `handle_elicitation`, `handle_notification`, `handle_readonly_shell`), hàm thuần ở
  `src/ai_office/hooks/cho_chu.py`.
* Câu hỏi trên web dùng chung bảng `office_questions` và luồng chờ `_wait_on_web_question` (hỏi trạng thái ngoài khoá
  API, chịu lỗi tạm 45 giây). Dải đỏ: `src/ai_office/desktop_notices.py`, `GET /api/v5/cho-chu`,
  `webview-ui/src/portal-v2/components/decisions/DesktopWaitBanner.tsx`.
* Câu hỏi của đội (`tra_loi_sau`): `_doan_chat_doi` nhận ra đoạn chat, `hoan_sang_web` để câu lại trên web, `luoi_hop_hoi` chặn ở
  `PermissionRequest` khi hook chính bị dừng giữa chừng; hook im quá 30 giây thì web tự chuyển câu sang `cho_web`.
* Cài đặt công ty: `workspace_manager._build_claude_settings`; `upgrade-company` thêm các nhóm hook còn thiếu cho công ty cũ.
* Tệp kèm: hình, video, giọng đọc đã gửi chủ bằng `SendUserFile` trong lượt hiện lên thẻ hỏi và hộp bước tiếp
  (`src/ai_office/question_files.py`, `GET /api/v4/questions/{mã}/tep/{số}`, `QuestionAttachments.tsx`).
* Đoạn chat thành viên hỏi: `_web_asker` (hook) tìm vai và mã đoạn chat trong sổ đội (`work_flow.chat_of_session`);
  máy chủ web nhận câu trả lời thì gửi CEO lệnh `deferred_answer_instruction(..., relay=...)` kèm mã đoạn chat để nhắn lại.
* Test: `tests/test_15`, `test_36_hoi_tren_web.py`, `test_38_cho_chu.py`, `webview-ui/test/portalV2Decisions.test.tsx`,
  `portalV2Video.test.tsx` (thẻ "Giao CEO xử lý").

Chưa thử trên Claude Desktop thật: `PermissionRequest`, `Elicitation`, `Notification` (tài liệu Claude Code nói các hook này
chạy trong mọi phiên Claude Code; app Desktop dùng Claude Code nên dự kiến chạy như nhau).
