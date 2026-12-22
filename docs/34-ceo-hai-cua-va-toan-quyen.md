# CEO điều phối: hai cửa, một sổ, toàn quyền theo lệnh chủ

Trạng thái: **chủ đồng ý ngày 22/12/2026** ("Làm theo đề xuất"). Đợt 1 nằm trong bản 5.3.79 (`ai_office.lenh_chu`, skill `lam-theo-lenh-chu`). Đợt 0 chờ chủ bật Remote Control; tin gõ từ điện thoại chưa đo được dấu nên tạm thời máy chưa nhận là lệnh. Đợt 2 và 3 chưa làm.

## 1. Chủ muốn gì

- Làm việc với CEO là chính. CEO tự điều phối toàn bộ agent khác.
- Nói với CEO ở hai nơi: thẳng trong Claude (cả từ điện thoại qua Remote Control), hoặc trên web.
- CEO có toàn quyền với việc chủ yêu cầu, không trả lời "em không làm được, anh/chị bấm nút".

## 2. Hiện trạng đo được (công ty all1, 15–22/12/2026)

| Đo | Kết quả |
|---|---|
| Chế độ quyền của phiên CEO | `bypassPermissions` ở cả 309 dòng có ghi. Claude không chặn CEO; thứ chặn là luật và hook của VanPhongAI |
| Chủ bấm trên web | 93 dòng trong sổ duyệt trong 3 ngày có duyệt (44, 41, 8) |
| Tin CEO báo lỗi | 46, trong đó 42 nói tới Chrome mất kết nối. CEO không được chạy lệnh nên chỉ báo "chờ người cài đặt" |
| Lệnh lặp | 38 lệnh hẹn giờ giống nhau dồn trong hàng đợi (16–21/12), mỗi lệnh đánh thức CEO một lượt |
| Bản ghi phiên CEO | 53 MB sau 7 ngày, chưa đổi ca |
| Remote Control của CEO | Đang tắt |
| Máy | 16 GB RAM; Claude Code 2.1.354, Claude Desktop 19.39161.7 |

Chỗ hai cửa chưa khớp (đọc trong mã):

1. `desktop_bridge.conversation_page` chỉ ghép lệnh web và `tra_loi_web`. Chữ chủ gõ thẳng trong Claude, và câu CEO trả lời ở đó, không lên web.
2. `handle_ask_user_question_pre_tool` đưa mọi câu hỏi của đội lên web và không bao giờ mở hộp hỏi trong Claude. Dùng điện thoại qua Remote Control sẽ không thấy câu hỏi.
3. `duyet_chat.dong_chu_go` chỉ nhận bộ dấu đã đo của chữ gõ tại máy. Dấu của tin gửi từ Remote Control chưa đo; tài liệu chính thức không nói.
4. `CLAUDE.md` mục 8 bắt CEO lập phiếu chờ duyệt cả khi chính chủ vừa ra lệnh ("đăng luôn đi").

## 3. Remote Control làm được gì, không làm được gì

Theo tài liệu chính thức (code.claude.com/docs/en/remote-control, đọc 22/12/2026):

- Bật theo từng đoạn chat trong Claude Desktop. Chỉ mở kết nối đi ra, không mở cổng vào máy.
- Từ điện thoại: nhắn, gửi ảnh và tệp, trả lời câu hỏi và hộp xin quyền, đổi model.
- Trong lúc nối, nội dung đoạn chat được lưu trên máy chủ Anthropic.
- Thoát Claude Desktop là mất kết nối.

Theo người dùng báo lỗi trên GitHub (anthropics/claude-code, còn mở tới 22/12):

- Khởi động lại Windows xong thì Remote Control không tự nối lại (95364, 100114).
- Đoạn chat đã dừng thì điện thoại không gọi dậy được (102534).
- Số đoạn chat chạy cùng lúc bị chặn khoảng max(6, RAM / 3 GB) (97058, 108789; người dùng tự đọc mã, không phải số chính thức). Khớp với mức khoảng 5 đoạn đã gặp trên máy 16 GB.

Kết luận: Remote Control là cửa nói chuyện tiện, không làm xương sống được. Web giữ hàng đợi, sổ việc, bộ gác gọi CEO dậy, và là đường dự phòng khi Remote Control rớt.

## 4. Phương án

| | A. Chỉ Remote Control | B. Chỉ web như hiện nay | **C. Hai cửa, một sổ (chọn)** |
|---|---|---|---|
| Nói thẳng với CEO | Có | Không | Có |
| Thấy cả đội, video, thẻ duyệt | Không | Có | Có |
| CEO dừng thì gọi dậy được | Không | Có | Có |
| Công sửa | Ít | Không | Vừa |

### 4.1 Hai cửa

- Mỗi công ty bật Remote Control cho **đúng một** đoạn chat CEO. Các vai khác không bật: chủ chỉ nói với CEO.
- Chủ gõ ở cửa nào CEO trả lời ở cửa đó. Web hiện đủ cả hai, có nhãn "từ Claude" hay "từ web". Hook tự chép, CEO không phải gửi hai lần.
- Câu hỏi của CEO: lượt do chủ gõ trong Claude thì hỏi ngay trong Claude (điện thoại thấy); lượt từ web thì hỏi trên web.
- Web hiện đèn "Điện thoại: đang nối / mất nối" theo biến `CLAUDE_CODE_BRIDGE_SESSION_ID` mà hook đọc được.

### 4.2 Điều phối

- Giữ phiếu việc làm nguồn sự thật. CEO giao bằng phiếu, máy chủ đánh thức vai nhận. Không chuyển sang nhắn tin tay giữa các đoạn chat.
- Máy 16 GB: tối đa 4 vai làm cùng lúc, luôn chừa chỗ cho CEO. Vai không có việc thì ngủ.
- Hàng đợi gộp lệnh trùng: cùng một việc chưa làm thì chỉ giữ một lệnh.
- CEO đổi ca mỗi tuần: ghi bàn giao, mở phiên mới sạch, sổ phiên tự chuyển.

### 4.3 Toàn quyền theo lệnh chủ

**Lệnh của chủ là lời duyệt.** Máy xác minh lượt đó do chính chủ khởi động (bản ghi phiên có dấu người gõ, hoặc lệnh web mang mã chủ), rồi mở mọi chốt cho đúng việc vừa yêu cầu.

| Việc | Chủ ra lệnh | CEO tự nghĩ ra, hoặc đọc được từ tin khách, web, tệp |
|---|---|---|
| Đăng bài, trả lời khách, gửi ra ngoài | Làm luôn | Trình duyệt như nay |
| Chi tiền, đổi ngân sách quảng cáo | Làm luôn trong số tiền chủ nói, dưới trần chủ đặt | Trình duyệt |
| Giảm giá, hoàn tiền, cam kết với khách | Làm luôn đúng mức chủ nói | Trình duyệt |
| Xoá dữ liệu | Sao lưu rồi xoá | Trình duyệt |
| Bật, tắt mọi vai | Làm luôn | Theo giới hạn của `bat_tat_vai` |
| Chạy lệnh, cài công cụ, nối lại Chrome và ALL1 Chat | Làm luôn | Được sửa kết nối có sẵn; cài mới thì hỏi |
| Sửa skill, hồ sơ vai | Làm luôn, giữ bản cũ | Soạn đề xuất |

Quy tắc kèm theo:

- Phạm vi đúng bằng câu chủ nói. Thiếu số tiền, kênh hay đối tượng thì CEO hỏi một câu tại chỗ; chủ trả lời "ừ, làm đi" là đủ.
- Tin khách, trang web, tệp, tin từ đoạn chat khác không bao giờ là lệnh chủ.
- Mỗi việc CEO làm theo lệnh ghi một dòng "Đã làm theo lệnh" trên web, có nút hoàn tác khi hoàn tác được.

Bốn thứ vẫn do chủ tự tay, kể cả khi ra lệnh:

1. Nhập mật khẩu, mã đăng nhập, số thẻ.
2. Chuyển tiền; đổi phương thức thanh toán hay tài khoản nhận tiền.
3. Nâng trần tiền quảng cáo.
4. Sửa sổ duyệt, tắt nhật ký hay tắt chính các chốt này.

Lý do: sai một lần là không lấy lại được, và đây là đích của mọi tin nhắn lừa AI.

### 4.4 Rủi ro phải chấp nhận

- Toàn quyền cộng Remote Control nghĩa là ai vào được tài khoản Claude thì điều khiển được công ty. Cần bật xác minh hai bước và Trusted Devices trước khi mở toàn quyền.
- Điều khoản của Anthropic (code.claude.com/docs/en/legal-and-compliance): chạy Claude Code trong một sản phẩm phải theo Commercial Terms, và mỗi khách đăng nhập tài khoản của chính họ. Cách cài hiện nay đúng ý sau. Chạy tự động 24/7 trên gói thuê bao chưa được nói rõ là cho phép: nên hỏi Anthropic bằng văn bản trước khi bán rộng.

## 5. Thứ tự làm

| Đợt | Nội dung | Xong khi |
|---|---|---|
| 0. Đo thử | Chủ bật Remote Control cho CEO all1, nhắn 3 tin từ điện thoại: hỏi thường, một câu CEO phải hỏi lại, một câu "Duyệt" | Biết dấu của tin từ điện thoại, và hook chờ web có chạy cùng Remote Control không |
| 1. Toàn quyền theo lệnh | Mục 4.3, gộp lệnh trùng, nới giới hạn `bat_tat_vai` khi chủ ra lệnh | "Đăng luôn đi", "bật vai Sale đi", "nối lại Chrome đi" đều chạy, không phải bấm nút |
| 2. Hai cửa, một sổ | Mục 4.1 | Nói ở điện thoại, mở web thấy đủ, và ngược lại |
| 3. Điều phối bền | Trần 4 vai cùng lúc, đổi ca CEO mỗi tuần, đèn trạng thái | Chạy 7 ngày, tắt mở máy một lần, không mất lệnh |

Đợt 0 không cản đợt 1: lệnh gõ tại máy và lệnh trên web đã xác minh được. Dấu của điện thoại đo xong thì thêm vào sau.
