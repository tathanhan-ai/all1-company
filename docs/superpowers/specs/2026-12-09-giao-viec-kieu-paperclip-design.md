# Giao việc kiểu Paperclip cho VanPhongAI: thiết kế

Ngày 2026-12-09. Trạng thái: **chờ chủ dự án duyệt**. Đã qua một lượt đọc thử của người lập kế hoạch; các điểm họ hỏi đã được trả lời trong tài liệu, đánh dấu *(quyết của người thiết kế)* hoặc ghi rõ chủ dự án chốt.

Tài liệu gốc:
- Giao diện 3 cột đã có: [docs/30](../../30-giao-dien-3-cot-va-chat-2-lan.md).
- Fanpage tự chạy: [docs/27](../../27-thiet-ke-fanpage-tu-chay.md), [docs/28](../../28-cai-dat-tai-cho-va-thu-tay.md).

Bản Paperclip dùng để chép (`paperclipai/paperclip`, MIT, Copyright (c) 2025 Paperclip AI) là commit `e77fbbee` (08/12/2026). Bản sao đọc được nằm ở `C:\Users\Administrator\AppData\Local\Temp\claude\s\254976450244\scratchpad\paperclip-ref\repo`. Đó là thư mục tạm; người làm nên clone lại đúng commit này vào chỗ bền.

## 1. Vì sao làm

Người vận hành cần hai việc mà bản hiện tại làm không được:

1. **Nhìn thấy mỗi nhân sự AI đã và đang làm gì.**
   - Paperclip làm điều này ở trang Agent: lượt chạy gần nhất, 4 biểu đồ 14 ngày, danh sách việc gần đây.
   - Ở danh sách Issues và trang một Issue, có chữ "Live" khi nhân sự đang làm.
2. **Giao thẳng một việc cho bất kỳ nhân sự nào.**
   - Paperclip có nút New Issue ở thanh bên (và phím `c`): gõ tiêu đề, mô tả, chọn người nhận rồi bấm tạo. Người nhận được đánh thức ngay.

Chủ dự án quyết định không tự thiết kế giao diện nữa, mà **lấy giao diện Paperclip làm khuôn**. Mã của họ theo giấy phép MIT nên chép được, miễn giữ ghi chú bản quyền. Những gì VanPhongAI đã có được gắn vào khuôn đó.

**Hiện trạng gây vướng** (đọc mã ngày 09/12):

- **Chỉ AI tạo được phiếu.** Phiếu do đoạn chat AI tự viết thành tệp `tasks/<mã>.md`, theo mẫu `templates/forms/phieu-viec.md`. Chỉ CEO được tạo phiếu `phong` và `le`; trưởng phòng tạo phiếu `con` (`templates/LUAT-CHUNG.md` §5). Web không có đường nào tạo một phiếu cho một vai.
- **Có hai bản phiếu.** Bản thứ hai là bảng SQLite `office_tasks` của máy chủ Python, chỉ chép một chiều từ tệp sang bảng (`upsert_markdown_task_file`, chạy ở hook `PostToolUse` và ở mỗi lần đọc `/api/v4/state`). Trạng thái đổi trên web có thể bị tệp ghi đè lại.
- **Không có bình luận.** Chỉ có mục "Nhật ký" trong tệp và luồng chat `issue:<mã>` (chat chủ với AI).
- **Không đánh thức thẳng được.** Mọi lệnh từ web đi vào hàng đợi của Trực ban, tức đoạn chat CEO (`desktop_bridge.enqueue_web_instruction`, `target_role='ceo'`). Trực ban chuyển lời cho vai khác bằng `send_message` tới địa chỉ trong `ops/so-phien.md`.
- **Nút "Giao việc mới" chỉ chuyển trang.** Ở thanh bên, nút này chỉ đưa sang trang Phiếu việc (`PortalV2App.tsx`, `onNewIssue`). Hộp "mục tiêu 6 dòng" chỉ mở được từ nút trên trang đó.

## 2. Mục tiêu, không làm, thất bại

**Mục tiêu**

- G1. Hộp **Giao việc mới** mở được ở mọi trang, giao được cho bất kỳ vai đang bật. Người nhận bắt đầu làm trong vòng 1–2 phút nếu đoạn chat của vai đó đang sống.
- G2. **Trang nhân sự** theo trang Agent của Paperclip: lượt chạy gần nhất, 4 biểu đồ 14 ngày, việc gần đây, các nút Giao việc / Chạy ngay / Tạm dừng.
- G3. **Trang một phiếu** theo trang Issue của Paperclip:
  - mô tả, tệp đính kèm, lượt chạy đang diễn ra;
  - ba thẻ Bình luận / Việc con / Hoạt động;
  - cột Thuộc tính bên phải.
- G4. **Danh sách phiếu** theo Issues của Paperclip: gom theo trạng thái, lọc, sắp xếp, đổi cách gom, chuyển qua lại giữa danh sách và bảng kéo thả.
- G5. **Phiếu chỉ có một nguồn sự thật.** Web và AI đọc ghi cùng một chỗ, không bao giờ lệch.
- G6. **Giữ chất lượng và an toàn** của VanPhongAI: tự chấm, chấm chéo 5 trục, chủ duyệt qua Hộp thư, Làn Đỏ.
- G7. **Phiếu cũ của các công ty đang chạy (all1: 42 phiếu) được chuyển sang**, không mất lịch sử.

**Không làm**

- Không chạy máy chủ Node/Postgres của Paperclip. Không thêm cơ sở dữ liệu thứ hai.
- Không đổi nơi nhân sự làm việc: vẫn là đoạn chat Claude Desktop của từng vai, kèm làn 1 (`claude --agent` chạy ẩn) cho trò chuyện nhanh.
- Không đụng trang điện thoại của chủ shop (`portal-v2/features/chu`) và logic Fanpage tự chạy (`so_duyet`, `vong_tuan`, chốt Chrome).
- Không làm các phần Paperclip ngoài phạm vi:
  - ngân sách có ngắt cứng, các adapter khác ngoài Claude, plugin, workspace;
  - duyệt tuyển nhân sự, thành viên và lời mời, nhãn (labels);
  - sửa lịch tự chạy trên web (vẫn chỉ xem như hiện nay).
- Không tự bám theo bản nâng cấp của Paperclip sau commit `e77fbbee`.

**Thất bại dù chạy được**

- Trạng thái trên web khác trạng thái AI thấy.
- Một việc Làn Đỏ đi tới Xong mà không có lời duyệt của chủ.
- Chủ shop bị nhờ việc kỹ thuật, hoặc thấy chữ kỹ thuật.
- Mã chép từ Paperclip mất ghi chú bản quyền MIT.
- Giao diện lẫn tiếng Anh với tiếng Việt.
- Giao việc xong mà không ai được đánh thức, và giao diện không nói ra điều đó.

## 3. Ràng buộc

**Công nghệ**

- Giao diện: React 19 + Vite + Tailwind + shadcn, trong `pixel-office/webview-ui/src/portal-v2`.
- Máy chủ: Python FastAPI + SQLite (`src/ai_office`). Không thêm máy chủ hay cơ sở dữ liệu nào khác.
- Thư viện riêng của Paperclip chỉ thêm khi thật cần cho phần được chép. Ví dụ: TanStack Query, react-router, lexical/mdxeditor, mermaid. Ưu tiên công cụ đã có trong `webview-ui`.

**Giấy phép**

- Mỗi tệp chép hoặc chuyển thể từ Paperclip ghi ở đầu tệp: `Chuyển thể từ paperclipai/paperclip (MIT) <đường dẫn gốc>@e77fbbee`.
- `THIRD-PARTY-NOTICES.md` đã có mục Paperclip; giữ nguyên văn bản MIT và ghi thêm phạm vi chép mới.

**An toàn** (giữ nguyên, không nới)

- Mọi đường ghi từ web cần header chủ (`Depends(chi_chu)`).
- Làn Đỏ khoá cứng (`RED_LANE_HARD_CAPPED_ACTIONS`).
- Chốt Chrome của vai `dang-bai`.
- `.memory/**` cấm AI ghi.
- Lời duyệt chỉ hợp lệ khi chủ trỏ đúng mã phiếu, hoặc có dòng `owner_approvals` khớp mã băm.

**Môi trường chạy**

- Windows/VPS, Claude Desktop bản MSIX (lệnh chạy từ chat bị ảo hoá `AppData`).
- Python không có tzdata: dùng `VN_TZ` cố định +07:00.
- Bộ cài: cập nhật bằng `cap-nhat.ps1` + `upgrade-company`.
- Công ty của khách có thể đã sửa tay `CLAUDE.md` và hồ sơ vai. `upgrade-company` không ghi đè các tệp đó, nên người cài đặt phải chép tay dòng mới (docs/28 dòng 5a).

**Giữ lại từ giao diện hiện tại**

- `viewLayout` `'crm' | 'crm_pip' | 'spatial'` cùng nút PiP 2D/3D và Văn phòng 2D/3D.
- Các `data-testid` đang có test bám vào; đổi thì sửa test cùng lúc.
- Trên điện thoại, mặc định vẫn mở trang của chủ shop.

## 4. Các hướng đã cân nhắc

1. **Cài nguyên Paperclip làm khu quản trị**, nối với máy chủ Python của VanPhongAI.
   - Được: giống Paperclip 100% ngay, hưởng các bản nâng cấp của họ.
   - Mất:
     - Nhân sự phải chuyển sang chạy Claude Code ẩn theo nhịp, nên đường đăng Facebook qua Chrome và trang chủ shop phải nối lại.
     - Thành hai hệ thống, hai cơ sở dữ liệu; bộ cài nặng hơn.
     - Phải bám theo một dự án đổi rất nhanh (giao diện 2.592 tệp, 544 nghìn dòng).
2. **Lấy giao diện Paperclip về VanPhongAI, làm lại lõi phiếu theo khuôn issue của Paperclip.** Đây là hướng **được chọn**.
   - Được: một hệ thống; giữ đoạn chat Desktop, Chrome, Fanpage, trang chủ shop và các chốt an toàn.
   - Mất: nhiều việc nhất ở máy chủ; mã giao diện của họ gắn với API của họ nên phải sửa từng màn; không tự hưởng nâng cấp.
3. **Chỉ thay vỏ giao diện, giữ phiếu như cũ.** Bỏ, vì vẫn chỉ CEO tạo phiếu và vẫn hai bản lệch nhau, trái với lý do làm.

Chủ dự án chọn hướng 2 (09/12), vì nó giữ được những thứ làm VanPhongAI dùng được cho chủ shop Việt.

## 5. Thiết kế đã chốt

Các dòng ghi *(đề xuất của người thiết kế)* là chỗ chủ dự án chưa nói. Chủ dự án đã thấy các đề xuất này và không phản đối, trừ chỗ có ghi khác.

### 5.1 Phiếu: một nguồn sự thật

- **Nguồn duy nhất là SQLite của công ty.** Tệp `tasks/<mã>.md` thành **bản sao do máy chủ sinh lại** sau mỗi thay đổi, để AI và người đọc bằng mắt. *(đề xuất của người thiết kế, chủ đồng ý ở buổi 09/12)*
  - AI **không sửa tệp phiếu nữa**. Mọi tạo phiếu, đổi trạng thái, bình luận, nộp kết quả và chấm đều đi qua công cụ (mục 5.3).
  - Cấm `Write`/`Edit` vào `tasks/**` trong `.claude/settings.json` của công ty, giống cách đang cấm `.memory/**`.
  - Bỏ đường `upsert_markdown_task_file` (tệp sang bảng), chỉ giữ cho lần chuyển dữ liệu (mục 5.7).
  - Luật cấm đến được cả công ty cũ, vì `upgrade-company` đã gộp `settings.json` (`settings_merged`) chứ không bỏ qua như `CLAUDE.md`. Ngoài ra, máy chủ so mỗi tệp sao với bản vừa sinh. Thấy tệp bị sửa từ ngoài (AI cũ, người sửa tay) thì sinh lại và ghi một dòng Hoạt động "tệp phiếu bị sửa ngoài, đã khôi phục"; người cài đặt nhận tin. Thay đổi trong tệp không bao giờ được đọc vào. *(quyết của người thiết kế)*
- **Mã phiếu** giữ kiểu VanPhongAI: `YYMMDD-NN`; phiếu con là mã cha thêm chữ cái (`261209-03a`).
  - Chỉ còn một hàm sinh mã. Nó xét cả bảng lẫn tệp có sẵn để không trùng.
  - Mã kiểu `T12345-…` của đường mục tiêu 6 dòng cũ thôi sinh mới, phiếu cũ mang mã đó giữ nguyên.
- **Trường của phiếu**, ghép từ khuôn Paperclip và phiếu VanPhongAI:

| Nhóm | Trường |
|---|---|
| Nội dung | mã, tiêu đề, mô tả (Markdown) |
| Trạng thái | trạng thái (mục dưới), ưu tiên |
| Người | người nhận (một vai), người chấm (một vai), người tạo (`chu` hoặc một vai) |
| Quan hệ | dự án, mục tiêu, phiếu cha, chặn bởi (`phu_thuoc`) |
| Loại việc | loại việc (tên skill, `loai_viec`), nấc quyền, đường dựng (`duong_dung`) |
| Duyệt | cần chủ duyệt / Làn Đỏ, `decision_id` |
| Kế hoạch | hạn, ngân sách |
| Chấm | điểm tự chấm, điểm chấm chéo, vòng chấm |
| Kết quả | nháp/kết quả (văn bản), link vận hành |
| Thời điểm | tạo lúc, bắt đầu lúc, xong lúc, cập nhật lúc |

  Các trường mà bộ đọc tệp hiện bỏ qua (`loai_viec`, `nac_quyen`, `phong`, `diem_tu_cham`, `duong_dung`) thành trường thật.
- **Ưu tiên**: `critical / high / medium / low`, hiển thị "Khẩn / Cao / Vừa / Thấp", mặc định "Vừa".
- **Trạng thái**: 7 trạng thái của Paperclip, hiển thị tiếng Việt. Bước con của "Chờ xem lại" hiện thành một dòng phụ ở cột Thuộc tính và trên dòng phiếu: "Đang chấm chéo vòng 1", "Chờ anh/chị duyệt", "Chờ dán link".

| Mã | Hiển thị | Trạng thái cũ trong tệp |
|---|---|---|
| `backlog` | Chờ xếp | (mới) giao nhưng chưa đánh thức |
| `todo` | Cần làm | MỚI |
| `in_progress` | Đang làm | ĐANG LÀM; CẦN SỬA (hiện nhãn "Bị trả về" kèm bình luận của người chấm) |
| `in_review` | Chờ xem lại | CHỜ CHẤM, CHỜ DUYỆT, CHỜ VẬN HÀNH |
| `blocked` | Kẹt | KẸT (cả dạng `KẸT THIEU_CONG_CU: …`, giữ phần lý do) |
| `done` | Xong | XONG |
| `cancelled` | Huỷ | HUỶ |

### 5.2 Hộp Giao việc mới

- **Mở từ:**
  - nút đầu thanh bên;
  - phím `C`, trừ khi đang gõ hoặc đang mở hộp khác;
  - nút trên trang Phiếu việc;
  - nút "Giao việc" ở trang nhân sự (điền sẵn người nhận);
  - "Thêm việc con" ở trang phiếu (điền sẵn phiếu cha).
- **Các ô:**
  - tiêu đề, mô tả;
  - người nhận: các vai đang bật; mặc định là người nhận lần trước, nếu không có thì CEO;
  - ưu tiên, dự án (nhớ dự án lần trước), tệp đính kèm;
  - trạng thái: mặc định "Cần làm"; chọn "Chờ xếp" thì không đánh thức.
- **Giao cho CEO** thì hiện thêm các ô của mục tiêu 6 dòng (không bắt buộc): hạn, ngân sách, ràng buộc, xong khi nào, việc cần chủ duyệt, kèm các mẫu điền nhanh đang có (`GOAL_TEMPLATES`). CEO tự chia việc con như hiện nay. Hộp "mục tiêu 6 dòng" riêng trên trang Phiếu việc bị bỏ.
- **Làn Đỏ tự bật** theo luật đang có: ngân sách > 0, hoặc loại hành động thuộc Làn Đỏ.
- **Bấm Giao:** gọi đường tạo phiếu (có `chi_chu`).
  - Tạo dòng phiếu với người tạo là `chu`, người chấm chọn tự động theo `_resolve_v5_reviewer`, và sinh tệp sao.
  - Đánh thức người nhận, trừ khi trạng thái là Chờ xếp.
  - Báo "Đã giao <mã>".
- **Chủ được giao thẳng cho bất kỳ vai nào.** Các vai AI vẫn chia việc theo sơ đồ: CEO giao trưởng phòng; trưởng phòng giao chuyên viên trong phòng; không tự giao cho mình, không giao chéo phòng. Luật này đã có ở `create_delegated_task`. *(chủ dự án đồng ý 09/12)*

### 5.3 Nhân sự nhận việc và làm việc

**Đánh thức thẳng từng vai.**

- Mỗi vai có hàng việc riêng.
- Đoạn chat Desktop của vai (dòng `ĐANG DÙNG` trong `ops/so-phien.md`) nghe hàng việc của mình bằng hook `Stop` + `SessionStart` có `asyncRewake`, đúng cơ chế Trực ban đang dùng (`hooks/truc_ban_hook.py`, `_wait_for_web`). Hook nhận ra đoạn chat của vai nào nhờ mã phiên trong sổ phiên. *(đề xuất của người thiết kế, chủ đồng ý 09/12)*
- Vai chưa có đoạn chat, hoặc đoạn chat đã chết: lời đánh thức đi đường cũ qua Trực ban.
  - Nếu Trực ban cũng không sống, phiếu hiện cảnh báo "Chưa ai nhận: <vai> chưa có đoạn chat đang mở".
  - Người cài đặt nhận tin qua kênh `thong_bao.gui_nguoi_cai_dat`. Chủ shop không nhận tin kỹ thuật.

**Lý do đánh thức**, mỗi lý do ghi vào lượt chạy để hiện trên giao diện:

| Lý do | Khi nào |
|---|---|
| được giao việc | phiếu mới giao cho vai |
| có bình luận mới của chủ | chủ viết trên phiếu |
| bị trả về | người chấm hoặc chủ trả phiếu |
| việc con đã xong hết | mọi việc con của phiếu xong |
| hết bị chặn | phiếu chặn nó đã xong |
| chủ bấm Chạy ngay | nút trên trang nhân sự |

**Công cụ cho AI**, thêm vào MCP `ai-office-memory`. Mỗi công cụ chỉ cho vai đó làm việc của mình, xác định vai qua mã phiên.

| Công cụ | Làm gì | Gốc ở Paperclip / VanPhongAI |
|---|---|---|
| `phieu_cua_toi` | Liệt kê phiếu của vai: phiếu được giao, phiếu chờ vai chấm | `inbox-lite` |
| `nhan_phieu` | Nhận phiếu, chuyển Đang làm. Từ chối nếu phiếu đang bị chặn hoặc vai khác đang giữ | `checkout` |
| `binh_luan` | Viết bình luận | `comments` |
| `doi_trang_thai` | Chỉ các bước luật cho phép: Kẹt kèm lý do, Huỷ (chỉ người tạo phiếu là vai đó) | `PATCH` |
| `nop_ket_qua` | Nộp nháp kèm điểm tự chấm, chạy `verify_vietnamese_copy`, chuyển Chờ xem lại, đánh thức người chấm | `submit_task_draft_and_self_check` |
| `cham_cheo` | Chấm 5 trục, trượt thì trả về, đạt thì sang bước duyệt | `submit_peer_review` |
| `tao_viec_con` | Tạo phiếu con hoặc phiếu cho vai dưới quyền, theo luật sơ đồ | `create_delegated_task` |
| `dan_link_van_hanh` | Dán link vận hành cho phiếu Chờ dán link | `complete-ops` |

**Đường đi sau khi nộp** (giữ đúng cách `submit_peer_review` đang làm; chủ dự án chọn "giữ chấm chéo" 09/12):

1. `nop_ket_qua`: chuyển sang Chờ xem lại, bước con "Đang chấm chéo vòng 1", và đánh thức người chấm.
2. Người chấm cho kết quả trượt:
   - Vòng 1: trả về Đang làm, nhãn "Bị trả về", đánh thức người làm.
   - Vòng 2: chuyển sang Kẹt.
3. Người chấm cho kết quả đạt, đi theo thứ tự sau:
   - Phiếu cần chủ duyệt (Làn Đỏ, hoặc tích "cần chủ duyệt"): Chờ anh/chị duyệt, phiếu vào Hộp thư.
   - Phiếu cần bàn giao vận hành: Chờ dán link.
   - Các phiếu còn lại: Xong.

CEO AI không còn bước duyệt riêng cho từng phiếu. CEO theo dõi phiếu, chia việc, huỷ hoặc giao lại phiếu do chính mình tạo. Hộp thư chỉ nhận phiếu thật sự cần chủ. *(quyết của người thiết kế, theo đường máy chủ đang có)*

**Chạy ngay** khi vai không có phiếu nào: vai gọi `phieu_cua_toi` và nhận việc theo thứ tự của Paperclip: đang làm, rồi phiếu chờ mình chấm, rồi cần làm. Không có gì thì trả lời "không có việc" rồi dừng; lượt chạy ghi "không có việc". *(quyết của người thiết kế)*

**Tạm dừng một vai** có ba tác dụng:
- Máy chủ không giao lời đánh thức cho vai đó; lời đánh thức nằm chờ trong hàng và chạy khi bỏ tạm dừng.
- Phiếu mới vẫn giao được, kèm dòng "nhân sự đang tạm dừng".
- `nhan_phieu` từ chối.

Tạm dừng không đụng vòng tuần Fanpage, vì vòng tuần có nút tạm dừng riêng trên trang chủ shop. Tạm dừng cũng không chặn chủ gõ thẳng vào đoạn chat của vai. *(quyết của người thiết kế)*

**Lượt chạy** là một đợt làm việc của đoạn chat một vai: từ lúc đoạn chat nhận lời đánh thức hoặc lời chủ gõ, đến lúc dừng (`Stop`).

- Mỗi lượt ghi:
  - vai, mã phiên, phiếu đang giữ (nếu có), lý do;
  - giờ bắt đầu và kết thúc;
  - kết quả: thành công, lỗi, hoặc bị ngắt (đoạn chat đóng giữa chừng);
  - số lần dùng công cụ;
  - một dòng tóm tắt (câu trả lời cuối, cắt ngắn).
- Đang chạy thì phiếu và trang nhân sự hiện "Đang chạy", giống "Live" của Paperclip.
- Nút "Mở đoạn chat" đưa tới `claude://…/<local_id>` của vai.
- Nguồn dữ liệu là hook của công ty và bảng nhịp tim đang có (`desktop_heartbeat`, `touch_heartbeat`). Xem chi tiết lượt chạy sâu tới đâu (từng công cụ, bản ghi trò chuyện) là việc của người làm.

**Biểu đồ 14 ngày** của trang nhân sự và trang Tổng quan:
- lượt chạy theo ngày (thành công / lỗi);
- phiếu theo ưu tiên;
- phiếu theo trạng thái;
- tỉ lệ lượt chạy thành công.

### 5.4 Chủ làm việc với phiếu

- **Bình luận** của chủ (có `chi_chu`) đánh thức người nhận.
  - Phiếu Kẹt mà chủ bình luận thì mở lại thành Cần làm, như Paperclip.
  - Phiếu Xong hoặc Huỷ thì chỉ mở lại khi chủ tích ô "Mở lại phiếu" ở khung bình luận (mặc định không tích). Lý do: việc đã đăng hoặc đã chi thì không nên tự quay lại.
  - Phiếu mở lại giữ nguyên lịch sử điểm và các lời duyệt cũ (chỉ để xem), nhưng phải đi lại từ đầu: nộp, chấm chéo, và chủ duyệt nếu thuộc Làn Đỏ. `decision_id` cũ được tách khỏi phiếu.
  - Lời đồng ý trong `owner_approvals` gắn với mã băm nội dung nên không bị dùng lại cho nội dung mới. Mở lại một phiếu không làm Fanpage đăng lại bài cũ.
  - *(quyết của người thiết kế)*
- **Hộp thư** gom:
  - phiếu "Chờ anh/chị duyệt";
  - thẻ Làn Đỏ (`ops/DECISIONS.md`);
  - câu hỏi đang chờ (`/api/v4/questions`);
  - đề xuất kỹ năng, duyệt wiki;
  - lượt chạy lỗi gần nhất của mỗi vai (giống `failed_run` của Paperclip).
- **Các nút duyệt** là Duyệt / Yêu cầu sửa / Bác bỏ, dùng lại `ceo-verdict`. Duyệt việc Làn Đỏ vẫn ghi `owner_approvals` và đi các chốt đang có.
- **Kéo thả trên bảng** chỉ cho các bước mà `move_task_kanban_status` đang cho phép. Bước không hợp lệ thì thẻ bật về chỗ cũ, kèm câu giải thích.

### 5.5 Giao diện

Theo Paperclip (ảnh chủ dự án gửi 09/12: thanh bên, sơ đồ tổ chức, trang CEO, danh sách Issues, trang một Issue). Toàn bộ chữ là tiếng Việt.

**Thanh bên**, theo thứ tự (chủ dự án chốt 09/12: tên tiếng Việt ngắn, mỗi tên ứng một trang Paperclip):

| Nhóm | Mục (trang Paperclip tương ứng) |
|---|---|
| Đầu thanh | Giao việc mới, Tìm kiếm, Tổng quan (Dashboard, kèm số "đang chạy"), Hộp thư (Inbox, kèm số chờ duyệt) |
| DỰ ÁN | các dự án, nút `+` tạo dự án |
| CÔNG VIỆC | Phiếu việc (Issues), Lịch tự chạy (Routines), Mục tiêu (Goals) |
| NHÂN SỰ AI | từng vai đang bật, chấm "đang chạy" khi có lượt chạy |
| CÔNG TY | Sơ đồ tổ chức (Org), Kỹ năng (Skills), Chi phí (Costs, gồm SePay), Nhật ký (Activity), Cài đặt (Settings, gồm Bộ não) |
| Chân thanh | PiP 2D/3D, Văn phòng 2D/3D |

**Các trang**

- **Tổng quan**: 4 ô số (nhân sự đang bật, việc đang làm, chi tiêu tháng, chờ duyệt) và 4 biểu đồ 14 ngày.
- **Phiếu việc**:
  - nhóm theo trạng thái, có thể thu gọn;
  - mỗi dòng gồm biểu tượng trạng thái, mã, tiêu đề, người nhận, "Đang chạy", ngày;
  - lọc theo trạng thái, ưu tiên, người nhận, dự án;
  - sắp xếp, đổi cách gom (trạng thái / ưu tiên / người nhận / dự án / không gom);
  - chuyển danh sách hoặc bảng kéo thả.
- **Trang một phiếu**: tiêu đề, mô tả, tệp đính kèm (gồm tệp trong `thanh-pham/<mã>/`, đang có ở `/api/v5/phieu/{mã}/tep`), lượt chạy đang diễn ra, ba thẻ:
  - Bình luận: của chủ, của các vai, và dòng hệ thống;
  - Việc con;
  - Hoạt động: dòng thời gian gồm giao việc, đổi trạng thái, tự chấm, các vòng chấm chéo, duyệt, lượt chạy.

  Cột Thuộc tính gồm trạng thái kèm bước con, ưu tiên, người nhận, người chấm, dự án, mục tiêu, phiếu cha, Làn Đỏ, hạn, ngân sách, điểm, các mốc thời gian, cùng các nút Duyệt / Yêu cầu sửa / Bác bỏ khi chờ chủ. Nút "Giao Claude Desktop đăng qua Chrome" đang có được giữ.
- **Nhân sự AI**: danh sách vai, và trang từng vai.
  - Thẻ Tổng quan: lượt chạy gần nhất, 4 biểu đồ, việc gần đây.
  - Thẻ Lượt chạy.
  - Thẻ Trò chuyện, tức `AgentChatView` làn 1 đang có.
  - Các nút Giao việc / Chạy ngay / Tạm dừng. Tạm dừng thì vai không nhận lời đánh thức, và trang ghi "Đang tạm dừng".
- **Sơ đồ tổ chức** theo kiểu Paperclip: thẻ từng vai gồm biểu tượng, tên, chức danh, chấm trạng thái, có phóng to/thu nhỏ/vừa khung.
- **Dự án**: danh sách và trang từng dự án (thẻ Phiếu việc).
- **Mục tiêu**: danh sách và trang từng mục tiêu (các phiếu và dự án thuộc nó).
- **Lịch tự chạy, Kỹ năng, Chi phí, Nhật ký, Cài đặt**: dữ liệu và chức năng đang có, đặt vào khuôn trang của Paperclip.

**Ánh xạ nguồn**

- Dự án là thực thể mới (tên, màu, mô tả, trạng thái). Phiếu `phong` cũ và chiến dịch `campaigns/` được gắn vào dự án khi chuyển dữ liệu.
  - Thư mục `campaigns/<mã>/` vẫn do các phòng ghi như luật hiện nay. Dự án chỉ giữ đường dẫn tới thư mục (nếu có) và hiện các tệp trong đó ở trang dự án.
  - Tạo dự án trên web không tạo thư mục. *(quyết của người thiết kế)*
- Mục tiêu là thực thể mới; mỗi mục tiêu 6 dòng cũ (`goal_title`, `muc_tieu`) thành một mục tiêu.
- Mục "Khởi tạo công ty 0/10" hiện có giữ dạng một dự án đặc biệt mở `OnboardingModalV2`.

**Điện thoại**

- Trang chủ shop vẫn là mặc định trên điện thoại, không đổi.
  - Các đường `/api/v5/chu/*` giữ đúng hình dạng trả về hiện nay, kể cả chữ trạng thái.
  - Chỗ nào bên trong cần đọc phiếu (ví dụ `_dong_phieu_neu_du_bai`, `close_awaiting_ceo_status_only`) thì đổi sang khuôn mới phía sau. Test hiện có của trang chủ shop phải qua nguyên. *(quyết của người thiết kế)*
- Khu quản trị trên điện thoại dùng thanh điều hướng dưới kiểu Paperclip.

**Mã chép từ Paperclip**

- Các phần nên lấy từ `ui/src` của bản Paperclip:
  - hộp tạo việc `NewIssueDialog`;
  - danh sách `IssuesList` và dòng phiếu;
  - biểu tượng trạng thái và ưu tiên;
  - cột thuộc tính `issue-properties/IssueProperties`;
  - khung bình luận;
  - trang Agent và phần biểu đồ;
  - thanh bên `Sidebar.production.tsx`;
  - sơ đồ tổ chức;
  - ô số Dashboard;
  - phím tắt `useKeyboardShortcuts`.
- Bỏ lớp gọi API của họ và nối vào các hàm gọi API của `portal-v2`. Lấy phần nào, viết lại phần nào là việc của người làm.

### 5.6 Luật công ty và mẫu

Viết lại trong `templates/` và đưa ra qua `upgrade-company`:
- `LUAT-CHUNG.md` §5: ai tạo phiếu (chủ, CEO, trưởng phòng); trạng thái mới; AI chỉ đổi phiếu bằng công cụ.
- "7 bước" trong các hồ sơ vai.
- `templates/agents/ceo.md` (mục Giao việc).
- Các skill `nhan-vai`, `truong-phong`, `truc-ban`.
- `forms/phieu-viec.md` thành mẫu của tệp sao.

Công ty đã sửa tay `CLAUDE.md` hoặc hồ sơ vai: docs/28 thêm hướng dẫn chép tay các dòng mới.

### 5.7 Chuyển dữ liệu

- Lần đầu chạy bản mới trên một công ty:
  - Đọc mọi `tasks/*.md` và các dòng `office_tasks` cũ vào khuôn mới, đổi trạng thái theo bảng ở 5.1.
  - Mỗi dòng trong mục "Nhật ký" thành một bình luận, ghi đúng vai và giờ.
  - Mục "Kết quả", "Tự chấm", "Chấm chéo" thành trường, hoặc thành dòng hoạt động.
  - Sau đó sinh lại tệp sao.
- **Trước khi chuyển, sao lưu nguyên `tasks/` vào `luu-tru/truoc-nang-cap-*`.** Chạy lại lần nữa không làm hỏng gì và không nhân đôi bình luận.
- Phiếu không đọc được: giữ tệp gốc, phiếu hiện trạng thái "Kẹt" kèm lý do "chuyển dữ liệu không đọc được", báo người cài đặt.

### 5.8 Tiện tay sửa (đã biết, cùng vùng mã)

- `POST /api/v4/tasks/{code}/complete-ops`, `submit-draft`, `scan-3h` chưa có `chi_chu`. Thêm vào cho đường từ web, còn AI đi bằng công cụ.
- `verify_red_lane_approval` so khớp kiểu chuỗi con ("D-9" khớp "D-90"): sửa thành so khớp đúng mã.

## 6. Để người làm quyết

- Hình dạng bảng: mở rộng `office_tasks` hay tạo bảng mới (phiếu, bình luận, lượt chạy, dự án, mục tiêu). Tên và đường API mới. Có giữ `/api/v4/state` cho phần cũ hay không.
- Hàng việc theo vai: dùng lại `channel_outbox` hay làm bảng riêng. Thời gian chờ và cách hook nhận ra vai.
- Ghi lượt chạy sâu tới đâu. Cách gắn lượt chạy với phiếu khi một đoạn chat làm nhiều phiếu.
- Lấy mã Paperclip phần nào, viết lại phần nào. Có thêm TanStack Query / react-router hay không.
- Cách đặt chữ tiếng Việt (tệp chữ tập trung hay viết thẳng).
- Thứ tự làm và cách chia nhỏ để mỗi phần chạy được và kiểm được.
- Kiểm thử: test Python, test web, chạy thử trên một bản sao của all1 (không chạy trên `C:\CongTyAI`).

## 7. Thời điểm ra mắt

Chủ dự án chốt ngày 09/12: bản này ra **sau khi cài cho khách đầu**.

- Khách đầu (cài khoảng 12–19/12) dùng bản 5.2.0 như hiện nay: bảng 5 cột, phiếu dạng tệp.
- Bản giao việc kiểu Paperclip ra sau, dưới dạng một bản cập nhật mới (số phiên bản do người làm chọn, ví dụ 5.3.0). Nó đi qua `cap-nhat.ps1` + `upgrade-company` như mọi lần.
- Lần đầu chạy, bản mới tự chuyển phiếu (mục 5.7), gồm cả các phiếu khách đầu tạo trong lúc dùng 5.2.0. Không cần chạy song song giao diện cũ và mới. Các đường `/api/v4` cũ chỉ cần giữ tới khi lần chuyển dữ liệu của công ty đó xong.
- Không cần vội: chia thành nhiều phần nhỏ, mỗi phần chạy được và kiểm được, rồi mới gộp.

## 8. Việc cần chủ dự án đồng ý khi tới lúc làm

- Cài thử Paperclip ở một cổng riêng (không phải 3100) để so giao diện khi chép. Việc này tải gói từ mạng (pnpm, embedded-postgres), nên chỉ làm khi chủ dự án đồng ý.
- Cài bản mới vào bản đang chạy và chuyển 42 phiếu của all1: làm khi chủ dự án bảo, sau khi đã thử trên bản sao.
