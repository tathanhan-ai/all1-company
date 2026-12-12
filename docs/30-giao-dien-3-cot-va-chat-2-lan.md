# 30. Giao diện 3 cột kiểu Paperclip và chat 2 làn

Ngày: 08/12/2026. Nhánh `paperclip-3-cot`, cắt từ `VanPhongAi` d29222f (5.2.0, Fanpage tự chạy 1a đã xong).
Phần A là thiết kế đã chốt khi làm. Phần B là nguyên văn yêu cầu của chủ dự án và 5 ruling của phiên chính.
Ruling thắng nguyên văn khi hai bên vênh nhau.

## A. Thiết kế đã chốt

### A1. Mục đích

Người cài đặt và chủ dự án làm việc trên máy tính trong một khung 3 cột tối kiểu Linear/Paperclip: thanh bên 5 khối,
cột giữa đọc phiếu hoặc chat với từng nhân sự AI, cột phải là thuộc tính và nút duyệt. Mỗi nhân sự và mỗi phiếu có
một luồng chat riêng, nhớ phiên Claude của mình. Chủ shop trên điện thoại vẫn thấy trang ba thẻ của 1a, không đổi.

### A2. Không làm / cấm làm

- Không đổi trang `chu` (ba thẻ, đèn trạng thái, `?the=`) và thanh `MobileBottomNav`.
- Không cho Làn 2 đăng Facebook bằng chữ DUYỆT trong `ops/DECISIONS.md`: đăng Facebook chỉ đi đường 1a
  (sổ `owner_approvals` → bước `hen-gio` của vòng tuần → đoạn chat vai `dang-bai` → hook Chrome).
- Không thêm đường POST nào thiếu `Depends(chi_chu)`.
- Không kéo server Node/Postgres của Paperclip; không chép nguyên khối mã. Chỉ lấy bố cục, màu và cách đọc `stream-json`.
- Không thêm thư viện npm hay Python mới.

### A3. Các cách đã cân nhắc

| Chỗ | Cách chọn | Cách bỏ và lý do |
|---|---|---|
| Chạy CLI Làn 1 | `subprocess.Popen` trong một luồng nền cho mỗi lượt, đọc stdout từng dòng | `asyncio.create_subprocess_exec`: trên Windows, vòng lặp Selector (uvicorn dùng khi có `--reload`/nhiều worker) không chạy được tiến trình con; luồng nền chạy được mọi nơi và vẫn không chặn HTTP |
| Nối tin trả lời của Claude Desktop về đúng luồng chat | Bảng nhỏ `chat_inbox_links(inbox_id, thread_key)`; `post_reply` tra bảng này | Đọc `meta_json` của `channel_outbox`: lệnh của bước `hen-gio` do `vong_tuan` xếp không mang `thread_key` |
| SSE qua proxy 3100 | Proxy chuyển thẳng luồng khi Python trả `text/event-stream`; web đọc bằng `fetch` + `ReadableStream` (gửi được tiêu đề `Authorization`), hỏng thì hỏi lại `/messages?after_id=` mỗi 3 giây | `EventSource`: không gửi được tiêu đề, phải đưa mã vào URL |
| Đường SSE không cần khóa API | Giữ `_LOCK_FREE_API_PATHS` (tập đường cố định) và thêm `_LOCK_FREE_API_PATTERNS` (biểu thức cho `/api/v5/chats/<khóa>/stream`) | Liệt kê từng khóa luồng: khóa luồng là động |
| Điều hướng mới | Trạng thái `PortalView` bên trong `PortalV2App`, ánh xạ hai chiều với `CrmSectionId` cũ | Mở rộng `CrmSectionId`: phá `CrmAppShell` (v1) và `App.tsx` |

### A4. Quyết định của người làm (cần chủ dự án xem lại)

> Mục 1 và 2 về trang `chu` hết hiệu lực từ bản 5.3.38: trang đó đã bỏ, xem `docs/27`.

1. **Trang mặc định trên máy tính.** Mở link không có `?the=` trên màn hình ≥ 1024px thì vào Tổng quan trong khung 3 cột;
   điện thoại, máy tính bảng (< 1024px) và mọi link có `?the=` vẫn vào trang `chu`. Bản 1a mở `chu` trên mọi màn hình.
2. **Giao diện tối.** Khung 3 cột mặc định tối. Trang `chu` chỉ tối khi người dùng đã tự bấm nút đổi Sáng/Tối
   (lựa chọn lưu ở `vn_v2_theme` kèm cờ `vn_v2_theme_chon=1`). Giá trị `light` mà bản cũ tự ghi khi mở trang không còn
   được coi là lựa chọn.
3. **Làn 2 phân biệt lệnh đăng và lệnh đọc.** Lệnh đăng = bắt đầu bằng `/dang-da-kenh-tu-dong`, hoặc chứa "hẹn giờ" hay
   "lên lịch", hoặc — sau khi bỏ các cụm chỉ đọc "đăng nhập", "đăng ký", "đăng xuất", "bài đăng", "đã đăng", "lịch đăng",
   "lượt đăng" — còn một trong các từ "đăng", "post", "publish", "xuất bản" đứng nguyên từ (không nằm trong từ dài hơn).
   Nghi thì nghiêng về lệnh đăng (phán quyết R9): "đăng.", "nhớ đăng", "đăng nhập xong thì đăng" là lệnh đăng. Lệnh còn lại
   chỉ đọc trên Chrome, và lời báo trong luồng ghi rõ "chỉ đọc trên Chrome". Dù lời phân loại sai, hook Chrome của 1a vẫn
   chặn mọi thao tác ghi của vai khác `dang-bai`.
4. **Lệnh đăng Facebook** (phiếu có bài trong lô tuần, hoặc lệnh nhắc "facebook", "fanpage", "fb", "meta business suite",
   "business suite" hay "reels"): kiểm sổ
   `owner_approvals` theo mã băm hiện tại. Phiếu có bài mà chưa bài nào được Đồng ý thì chặn và nhắc mở thẻ Tuần này.
   Còn lại gọi đúng bước `vong_tuan.chay(root, "hen-gio", now)`; bước này tự giữ mọi điều kiện của 1a (tạm dừng,
   cảnh báo Facebook, 15 phút sau khi đồng ý, 30 phút trước giờ đăng, kiểm tệp).
5. **Lệnh đăng kênh khác:** giữ luật Làn Đỏ cũ, `require_red_lane_approval` với `decision_id` có chữ DUYỆT. Trong luồng
   phiếu (`issue:<mã>`), chủ không gửi `decision_id` thì dùng `office_tasks.decision_id` của chính phiếu (vẫn phải có dòng
   DUYỆT trong `ops/DECISIONS.md`); cột Thuộc tính hiện dòng "Mã quyết định" khi phiếu có mã. Lệnh đăng Facebook không
   bao giờ dùng mã này.
6. **Một luồng đang chạy thì không nhận tin mới** (409). Chủ bấm Dừng rồi gửi lại.
7. **Nhịp 2D/3D:** chỉ phát `emit_choreography` lúc bắt đầu lượt, lúc xong lượt và tối đa một lần mỗi 5 giây cho bước gọi
   công cụ; mỗi nhịp làm web tải lại 8 API nên không phát theo từng dòng.
8. **Lịch tự chạy** đọc `SCHEDULE_CATALOG` của `headless_runner` và các bước `vong_tuan.BUOC` qua đường chỉ đọc
   `GET /api/v5/lich-tu-chay`; chưa sửa được lịch trên web.
9. **Nút phán quyết của phiếu.** Duyệt / Yêu cầu sửa / Bác bỏ ở cột Thuộc tính chỉ bật khi phiếu ở `awaiting_ceo` hoặc
   `review` (như trang Phiếu việc cũ); trạng thái khác thì tắt kèm lời nhắc "Phiếu chưa ở bước chờ chủ duyệt". Bác bỏ
   cần bấm hai lần ngay trên nút: lần một hiện "Bấm lần nữa để bác bỏ", lần hai mới gửi.

### A5. Cờ Claude CLI đã kiểm

Kiểm bằng `--help` của Claude Code 2.1.335 (bản đi kèm Claude Desktop trên máy này; lệnh `claude` không nằm trong PATH
của phiên làm việc): `--no-chrome`, `--agent <agent>`, `--output-format stream-json` (chỉ đi với `-p/--print`),
`--verbose`, `-r/--resume [value]` đều có thật. Không phải thay cờ nào.

### A6. Bản quyền

Paperclip (`paperclipai/paperclip`, MIT, Copyright (c) 2025 Paperclip AI), bản đọc ở commit `e77fbbe` ngày 08/12/2026.
Lấy: bố cục 3 cột (`Layout.production.tsx`), thanh breadcrumb mảnh, cột Properties 320px có nút đóng
(`PropertiesPanel.tsx`), cách chia nhóm thanh bên, cách đọc `stream-json` (`system/init` → `session_id`, khối `text` /
`tool_use` trong `assistant`, `tool_result` trong `user`, sự kiện `result`) và mẫu nhận biết phiên `--resume` hết hạn
(`isClaudeUnknownSessionError`). Không chép nguyên văn khối mã nào. Ghi tại `THIRD-PARTY-NOTICES.md`.

---

## B. Nguyên văn yêu cầu


Nguyên văn lời chủ dự án: "xong thì chạy task này cho tôi". Nội dung task dán nguyên văn dưới đây.

### Ruling của phiên chính để không gãy 1a (chuyển vào brief khi mở phiên)

1. Trang chủ shop ba thẻ (thẻ `chu`, mặc định trên điện thoại, `MobileBottomNav`) giữ nguyên. Khung 3 cột tối kiểu Paperclip là bố cục desktop cho người cài đặt/chủ dự án; đường `?the=` vẫn mở đúng thẻ.
2. Làn 2 `desktop_chrome` khi đăng Facebook phải đi đúng đường 1a: sổ `owner_approvals` + vòng `hen-gio` + vai `dang-bai` + hook Chrome. Không kiểm "DUYỆT trong DECISIONS.md" thay cho sổ duyệt; không cho vai khác ghi Chrome (hook sẽ chặn).
3. Mọi đường POST mới (`/api/v5/chats/*/send`, `/stop`) là hành động của chủ: bắt buộc `Depends(chi_chu)` (tiêu đề `X-VanPhong-Chu`). SSE đi `_LOCK_FREE_API_PATHS`, đọc DB riêng.
4. Kiểm tra cờ CLI thật trước khi dùng (`--no-chrome`, `--agent`, `--output-format stream-json`, `--resume`) với bản Claude Code đang cài; cờ nào không có thì ghi rõ và dùng cách tương đương.
5. Ghi bản quyền MIT `paperclipai/paperclip` vào `THIRD-PARTY-NOTICES.md`; chỉ lấy kiến trúc/kiểu dáng, không chép nguyên khối mã lớn.

### Nguyên văn task

Thực hiện nâng cấp đồng bộ **Full-Stack (Backend Bộ định tuyến Chat 2 Làn + Frontend Giao diện Quản trị 3 Cột kiểu Linear/Paperclip)** cho VanPhongAI, lấy kiến trúc giao diện và luồng xử lý `stream-json` từ **Paperclip** (`https://github.com/paperclipai/paperclip`, giấy phép MIT), đồng thời **BẮT BUỘC giữ nguyên 2 đặc sản cốt lõi của VanPhongAI**:
1. Các nút chuyển đổi / mở không gian **Văn phòng Sống 2D & 3D** (`viewLayout: 'crm' | 'crm_pip' | 'spatial'` và `onJumpToAgentDesk`).
2. Cầu nối **Claude Desktop (`desktop_bridge.py`)** để điều khiển trình duyệt qua **`Claude in Chrome`** khi cần tự động đăng bài (`/dang-da-kenh-tu-dong`) hoặc thao tác web đã đăng nhập.

Triển khai tuần tự theo **3 Giai đoạn** dưới đây để Backend và Frontend khớp nhau 100%, không làm gãy bất kỳ tính năng hay bài test hiện có nào.

### GIAI ĐOẠN 0: Đọc Mã Nguồn Tham Chiếu Trước Khi Code
1. **Tham chiếu repo `https://github.com/paperclipai/paperclip` (MIT License)** — đọc trực tiếp hoặc `git clone --depth 1 https://github.com/paperclipai/paperclip.git /tmp/paperclip-ref` để lấy đúng CSS tokens, bố cục JSX 3 cột và bộ parser `stream-json`:
   - *Backend CLI Stream Parser:* `packages/adapters/claude-local/src/server/execute.ts`, `packages/adapters/claude-local/src/server/parse.ts`
   - *Frontend Theme & 3-Column Shell:* `ui/src/index.css`, `ui/src/components/primary-sidebar-styles.ts`, `ui/src/components/Layout.production.tsx`, `ui/src/components/BreadcrumbBar.production.tsx`
   - *Frontend Sidebar 5 Khối:* `ui/src/components/Sidebar.production.tsx`, `ui/src/components/Sidebar.tsx`, `ui/src/components/SidebarProjects.tsx`, `ui/src/components/SidebarAgents.production.tsx`
   - *Frontend Issue/Chat/Properties:* `ui/src/components/PropertiesPanel.tsx`, `ui/src/components/IssueProperties.tsx`, `ui/src/pages/IssueDetail.tsx`, `ui/src/components/IssueChatThread.tsx`, `ui/src/pages/AgentChat.tsx`, `ui/src/pages/Inbox.tsx`, `ui/src/pages/Routines.production.tsx`
   *(Chỉ lấy kiến trúc React/Tailwind và logic parser `stream-json`, KHÔNG kéo theo server Node/Postgres của Paperclip. Ghi nhận bản quyền MIT `paperclipai/paperclip` vào `THIRD-PARTY-NOTICES.md`).*
2. **Đọc kỹ các file hiện có của VanPhongAI để tái sử dụng đúng chuẩn:**
   - Backend: `src/ai_office/headless_runner.py` (`build_headless_claude_env`), `src/ai_office/desktop_bridge.py` (`enqueue_web_instruction`, `post_reply`, `bridge_status`), `src/ai_office/security.py` (`redact_secrets`, `require_red_lane_approval`), `src/ai_office/office_ops.py`, `src/ai_office/webapp/server.py` (chú ý middleware `_serialize_sqlite_api_requests` và `_LOCK_FREE_API_PATHS`).
   - Frontend: `pixel-office/webview-ui/src/crm/crmTypes.ts`, `pixel-office/webview-ui/src/portal-v2/PortalV2App.tsx`, `PortalSidebar.tsx`, `PortalHeader.tsx`, `TasksPage.tsx`, `ApprovalsPage.tsx`, `FinanceReportsPage.tsx`, `KnowledgeBackupPage.tsx`, `CeoChatPanel.tsx`.

### GIAI ĐOẠN 1: Backend — Lịch Sử Chat Thống Nhất & Bộ Định Tuyến Thực Thi 2 Làn (`src/ai_office/chat_router.py`)

#### 1.1. Schema SQLite WAL (Trong `office_brain.db`, idempotent migration)
Tạo module `src/ai_office/chat_router.py` quản lý 2 bảng:
- **`chat_threads`:**
  - `thread_key TEXT PRIMARY KEY` — chuẩn hóa `agent:<role_slug>` (cho từng nhân sự trong 16 vai trên Sidebar) và `issue:<task_code>` (cho từng phiếu việc `office_tasks`).
  - `thread_type TEXT NOT NULL` (`'agent'` | `'issue'`), `role_slug TEXT NOT NULL`, `task_code TEXT`, `title TEXT NOT NULL DEFAULT ''`.
  - `claude_session_id TEXT` — lưu `session_id` của Claude CLI để truyền `--resume <claude_session_id>` giữ trí nhớ xuyên suốt cho từng Agent / từng Issue.
  - `active_lane TEXT NOT NULL DEFAULT 'cli_stream'` (`'cli_stream'` | `'desktop_chrome'`).
  - `run_status TEXT NOT NULL DEFAULT 'idle'` (`'idle'` | `'running'` | `'awaiting_desktop_chrome'` | `'error'`).
  - `unread_count INTEGER NOT NULL DEFAULT 0`, `last_message_at TEXT NOT NULL`, `created_at TEXT NOT NULL`.
- **`chat_messages`:**
  - `id INTEGER PRIMARY KEY AUTOINCREMENT`, `thread_key TEXT NOT NULL` (index `(thread_key, id)`).
  - `sender_type TEXT NOT NULL` (`'owner'` | `'agent'` | `'tool'` | `'system'`), `sender_slug TEXT NOT NULL DEFAULT ''`.
  - `lane TEXT NOT NULL DEFAULT 'cli_stream'` (`'cli_stream'` | `'desktop_chrome'`).
  - `kind TEXT NOT NULL DEFAULT 'text'` (`'text'` | `'tool_use'` | `'tool_result'` | `'status'` | `'chrome_handoff'` | `'error'`).
  - `content TEXT NOT NULL` (chuẩn hóa NFC `text_vn.nfc` + lọc khóa bí mật `redact_secrets` trước khi lưu).
  - `meta_json TEXT NOT NULL DEFAULT '{}'`, `created_at TEXT NOT NULL`.

#### 1.2. Bộ Định Tuyến 2 Làn (`Dual-Lane Execution Router`)
1. **Làn 1 — `cli_stream` (Mặc định cho 95% lượt chat 1-1 với 16 Agent, thảo luận/sửa bài trong Issue, Nghiên cứu, Chấm 5x2=10, Kế toán, Dựng Video `autovideo`):**
   - Chạy bất đồng bộ (`asyncio.create_subprocess_exec`) lệnh:
     `claude -p <prompt> --no-chrome --agent <role_slug> --output-format stream-json --verbose` (kèm `--resume <claude_session_id>` nếu đã có).
   - **Bắt buộc truyền `--no-chrome`** ở Làn 1 để không nạp bộ công cụ trình duyệt vào context, tiết kiệm quota gói Claude Pro/Max 20x.
   - Dùng môi trường từ `build_headless_claude_env(company_slug, workspace_path)` (giữ `CLAUDE_CODE_OAUTH_TOKEN`, xóa `ANTHROPIC_API_KEY`, nạp đầy đủ MCP `office_memory_mcp.py`).
   - Khóa đồng thời theo từng `thread_key` (các Agent khác nhau chạy song song được, cùng 1 thread không chạy đè).
   - Bóc tách từng dòng NDJSON thời gian thực: lưu `session_id` từ sự kiện `system/init` vào `chat_threads`, ghi `assistant` text / `tool_use` / `tool_result` vào `chat_messages`, và gọi `emit_choreography` để nhân vật 2D/3D hoạt động tương ứng. Nếu `claude_session_id` hết hạn/không tồn tại, tự động xóa `claude_session_id` cũ, đính kèm ngữ cảnh 8 tin gần nhất từ `chat_messages` và chạy lại phiên mới mượt mà.
2. **Làn 2 — `desktop_chrome` (Dành riêng cho tác vụ cần điều khiển trình duyệt `Claude in Chrome`, ví dụ đăng bài `/dang-da-kenh-tu-dong`):**
   - Kích hoạt khi request truyền `lane="desktop_chrome"` (từ nút **`[Giao Claude Desktop đăng qua Chrome]`** trên UI) hoặc tin nhắn bắt đầu bằng `/dang-da-kenh-tu-dong`.
   - **Chốt chặn Làn Đỏ:** Nếu là lệnh đăng bài công khai, bắt buộc kiểm tra phiếu/quyết định đã được Chủ `DUYỆT` hợp lệ; chưa duyệt thì chặn lại và ghi thông báo nhắc duyệt vào `chat_messages`.
   - **Đẩy qua `desktop_bridge.py` (chỉ cần mở 1 cửa sổ Claude Desktop duy nhất nối sẵn Claude in Chrome):** Ghi dòng `kind="chrome_handoff"`, đặt `run_status="awaiting_desktop_chrome"`, gọi `enqueue_web_instruction(conn, prompt, kind="chi_dao", meta={"thread_key": thread_key, "task_code": task_code or "", "lane": "desktop_chrome"})`.
   - **Đồng bộ ngược về cùng luồng Chat:** Mở rộng `post_reply` (`desktop_bridge.py`) và `complete_ops_handoff` (`office_ops.py`) để khi Claude Desktop phản hồi qua MCP `tra_loi_web` hoặc nộp link bài đã đăng, tin nhắn và link kết quả tự động ghi nối tiếp vào `chat_messages` của đúng `thread_key` (`issue:<task_code>`) và trả `run_status` về `'idle'`.
   - *(Không dùng `CLAUDE_CODE_OAUTH_TOKEN` từ `setup-token` để ép chạy `claude --chrome` ở CLI vì extension Chrome chỉ nhận phiên đăng nhập trực tiếp của Claude Desktop / `/login`).*

#### 1.3. Các Route FastAPI Mới Trong `src/ai_office/webapp/server.py`
- `GET /api/v5/chats` — Danh sách `chat_threads` (`agent:*` và `issue:*`), `run_status`, `unread_count`, `last_message_at`, kèm `desktop_online` từ `bridge_status(conn)`.
- `GET /api/v5/chats/{thread_key:path}/messages` — Phân trang keyset (`before_id`, `after_id`, `limit=40`), tự reset `unread_count = 0`; với `issue:<task_code>` trả kèm metadata phiếu & điểm chấm chéo `5×2=10`.
- `POST /api/v5/chats/{thread_key:path}/send` — Nhận `{ content, lane: "auto" | "cli_stream" | "desktop_chrome", decision_id? }`, lưu tin nhắn Chủ và kích hoạt chạy nền ngay không block HTTP.
- `POST /api/v5/chats/{thread_key:path}/stop` — Dừng tiến trình CLI Làn 1 đang chạy của `thread_key`.
- `GET /api/v5/chats/{thread_key:path}/stream` — SSE `text/event-stream` (`Last-Event-ID` / `after_id`) đẩy tin nhắn, tool call và `run_status` thời gian thực. **BẮT BUỘC đăng ký đường dẫn SSE này vào `_LOCK_FREE_API_PATHS` trong `server.py` và mở kết nối SQLite đọc riêng trong vòng lặp SSE (giống `api_v5_truc_ban_events`) để không bao giờ gây nghẽn `_serialize_sqlite_api_requests`!**
- Giữ nguyên toàn bộ route `/api/v5/truc-ban/*` hiện có để tương thích ngược 100%.

### GIAI ĐOẠN 2: Frontend — Tái Cấu Trúc Giao Diện 3 Cột Kiểu Paperclip (`pixel-office/webview-ui/src/portal-v2/`)

#### 2.1. Khung 3 Cột & Giao Diện Dark Mode (`PortalV2App.tsx`)
- Khởi tạo `vn_v2_theme` mặc định là `'dark'` (vẫn giữ nút đổi Sáng/Tối), áp đúng bảng màu tối sắc nét kiểu Linear/Paperclip (`#0b0b0d` cho vùng đọc chính, `#111114` cho Sidebar trái & Properties phải, viền mảnh `1px`, chữ tương phản cao, 100% tiếng Việt chuẩn NFC).
- Bố cục 3 cột đồng nhất trên Desktop (`>= 1024px`) theo `Layout.production.tsx`:
  - **Cột Trái (`PortalSidebar.tsx`, `~230px`, thu gọn được):** Sidebar 5 khối.
  - **Cột Giữa (`flex-1 min-w-0`):** Thanh `BreadcrumbBar` mảnh trên cùng + Vùng nội dung chính cuộn độc lập (đọc Markdown toàn trang + luồng Lịch sử Chat SSE bên dưới; bỏ kiểu mở popup modal `Credenza` khi xem phiếu việc).
  - **Cột Phải (`PropertiesPanel.tsx`, `320px`, có nút `×` đóng/mở mượt; dưới `< md` tự chuyển thành `Sheet`/`Drawer`):** Thuộc tính ngữ cảnh & thao tác duyệt.

#### 2.2. Cột Trái (`PortalSidebar.tsx`) — Đúng 5 Khối Như Ảnh Mẫu Paperclip
1. **Header:** `CompanySwitcher` (đổi/tạo công ty) + nút `🔍` mở `CommandDialog` (`Ctrl+K` / `Cmd+K`).
2. **Thao tác Nhanh trên cùng (không tiêu đề nhóm):**
   - **`Giao việc mới`** (`New Issue` — mở nhanh form tạo phiếu lẻ hoặc Mục tiêu 6 dòng).
   - **`Tổng quan`** (`Dashboard` — `OverviewPage`).
   - **`Hộp thư`** (`Inbox` — gom toàn bộ Làn Đỏ `DECISIONS.md`, câu hỏi `AskUserQuestion` đang chờ và phiếu `awaiting_ceo`, kèm badge đếm tổng).
3. **Nhóm `CÔNG VIỆC` (`WORK` — đóng/mở được):**
   - **`Phiếu việc`** (`Issues` — danh sách bộ lọc Bảng / Kanban của `office_tasks`; bấm vào 1 dòng mở thẳng `IssueDetailView` ở Cột Giữa + `Properties` ở Cột Phải).
   - **`Lịch tự chạy`** (`Routines` kèm badge `24/7` — quản lý các lịch `07:30`, `08:00`, dựng video & gói đăng đa kênh, `21:00`, `22:00`).
   - **`Mục tiêu`** (`Goals` — quản lý các Mục tiêu 6 dòng).
4. **Nhóm `DỰ ÁN` (`PROJECTS` — có nút `+`):**
   - Dòng cố định **`Khởi tạo công ty`** (chấm tròn tím — tiến độ 10 bước onboarding & phỏng vấn Web 6 chủ đề).
   - Danh sách động các chiến dịch / phiếu phòng (`ticket_type === 'phong'`) kèm chấm màu trạng thái; bấm vào lọc riêng phiếu và tài liệu của dự án đó.
5. **Nhóm `NHÂN SỰ AI` (`AGENTS` — có nút `+` bật thêm vai module từ 16 vai chuẩn):**
   - Liệt kê trực tiếp các vai đang bật từ `fullRoster` (`CEO`, `Trưởng phòng`, `Nghiên cứu`, `Content`, `Sản xuất Video`...) kèm chấm sáng khi `run_status === 'running'` và badge `unread_count` từ `GET /api/v5/chats`.
   - **Click vào bất kỳ Agent nào:** Cột Giữa mở màn hình **`AgentChatView.tsx`** nối thẳng vào `/api/v5/chats/agent:<role_slug>/messages`, `/send`, `/stop` và `/stream` (hiển thị cả tin nhắn lẫn bước gọi tool thời gian thực); Cột Phải hiện `Properties` của Agent đó.
6. **Nhóm `CÔNG TY` (`COMPANY`):**
   - **`Sơ đồ tổ chức`** (`Org` — `OrgChartCanvas` / `SessionTreePanel`).
   - **`Kỹ năng`** (`Skills` — kho 96 kỹ năng & duyệt `rieng-cong-ty.md`).
   - **`Chi phí & SePay`** (`Costs` — giữ trọn vẹn `FinanceReportsPage.tsx`: đối soát VietQR/SePay, CSV sao kê, Kế toán hội thoại & ROI).
   - **`Nhật ký`** (`Activity` — dòng thời gian hoạt động toàn công ty).
   - **`Bộ não & Cài đặt`** (`Settings` — 13 trang `wiki/*.md`, Sao lưu GitHub/ZIP, ghép đôi Bot Telegram).

#### 2.3. BẮT BUỘC Giữ & Nổi Bật Nút Mở Văn Phòng 2D / 3D
- Bảo toàn 100% cơ chế `viewLayout` (`'crm' | 'crm_pip' | 'spatial'`), `onViewLayoutChange` và `SpatialWorkspaceHost.tsx`:
  1. **Tại đáy Sidebar (`SidebarFooter`) VÀ trên góc phải thanh `BreadcrumbBar`:** Đặt cụm nút chuyển nhanh:
     - **`PiP 2D/3D`** (`onViewLayoutChange(viewLayout === 'crm_pip' ? 'crm' : 'crm_pip')` — vừa làm việc trên giao diện 3 cột vừa xem cửa sổ nhỏ Văn phòng 2D/3D).
     - **`Văn phòng 2D / 3D`** (`onViewLayoutChange('spatial')` — mở toàn màn hình không gian 2D Pixel / 3D Chibi / 3D Voxel).
  2. **Trong cột `Properties` bên phải (của cả `Issue` và `Agent`):** Có nút `"Xem bàn làm việc 2D/3D ↗"` gọi `onJumpToAgentDesk(roleSlug, seatUid)`.

#### 2.4. Cột Giữa (`IssueDetailView`) & Cột Phải (`PropertiesPanel` `320px`)
- **`IssueDetailView.tsx` (theo `IssueDetail.tsx` + `IssueChatThread.tsx` của Paperclip):**
  - Đầu trang: Breadcrumb `Phiếu việc > [task_code] Tiêu đề phiếu` + nút đóng/mở cột `Properties`.
  - Phần thân tài liệu: Render toàn văn thành phẩm Markdown qua `ExecutiveMarkdownReader.tsx` (nếu có file ảnh hoặc `.mp4` từ `autovideo`, hiển thị luôn ảnh và trình phát `<video controls>` ngay trong bài).
  - Ngay bên dưới tài liệu là **Luồng Lịch sử Hội thoại & Kiểm duyệt nối tiếp** kết nối SSE tới `/api/v5/chats/issue:<task_code>/stream`: hiển thị dòng thời gian giao việc → tự chấm → chấm chéo `5×2=10` → toàn bộ tin nhắn trao đổi & bước đăng Chrome → khung nhập chat cố định ở đáy (hỗ trợ gõ chỉ đạo sửa bài qua Làn 1 `cli_stream`, nút `Dừng`, và nút chuyển gửi lệnh sang Làn 2 `desktop_chrome`).
- **`PropertiesPanel.tsx` (`320px` bên Phải):**
  - Khi mở `Issue`: Hiển thị gọn từng hàng (`Trạng thái` kèm chấm màu, `Mức ưu tiên / Làn Đỏ`, `Kỹ năng`, `Phụ trách` kèm avatar bấm được, `Người chấm & Điểm /10`, `Dự án`, `Ngân sách VNĐ`, `Người tạo`, `Bắt đầu`, `Hoàn thành`, `Cập nhật`) + Cụm nút hành động 1 chạm: **`Duyệt`**, **`Yêu cầu sửa`**, **`Bác bỏ`**, **`🌐 Giao Claude Desktop đăng qua Chrome`** (bắn `POST /api/v5/chats/issue:<task_code>/send` với `lane="desktop_chrome"`, hiển thị rõ trạng thái Claude Desktop đang Online hay Chờ bật), và **`Dán link nghiệm thu`**.
  - Khi mở `Agent`: Hiển thị `Trạng thái trực`, `Kết nối Claude Desktop`, `Phòng ban`, `Mô hình` (`Opus`/`Sonnet`/`Haiku`), `Thang tin cậy Lv.1..Lv.5` theo skill, danh sách skill và nút nhảy sang bàn `2D/3D`.

### GIAI ĐOẠN 3: Tương Thích Ngược, Kiểm Thử & Build Sạch
1. Giữ nguyên chữ ký `PortalV2AppProps` & `PortalV2Context`, ánh xạ tương thích ngược tất cả `CrmSectionId` cũ (`overview`, `departments`, `tasks`, `approvals`, `reports`, `knowledge_sales`) về các màn hình mới để không làm hỏng `App.tsx` / `CrmAppShell.tsx`.
2. Bảo toàn toàn bộ `data-testid` hiện hữu (`v2-portal-sidebar`, `mobile-sidebar-close-btn`, `crm-pending-questions-btn`, `ceo-chat-msg-owner`, `ceo-chat-msg-ceo`, `ceo-chat-msg-system`) và giao diện di động `360px` (`MobileBottomNav.tsx`).
3. Viết thêm `tests/test_35_dual_lane_chat_router.py` (dùng mock subprocess) kiểm chứng đủ: tách biệt `claude_session_id` giữa nhiều Agent ở Làn 1 (`--no-chrome`), tự khôi phục khi session hết hạn, chặn Làn 2 (`desktop_chrome`) khi chưa duyệt Làn Đỏ, đồng bộ ngược `desktop_bridge.post_reply` vào `chat_messages`, lọc `redact_secrets` và SSE không gây deadlock SQLite.
4. Chạy `pytest` cho toàn bộ test suite Python và chạy `npm run build` trong `pixel-office/` xác nhận `0` lỗi TypeScript / bundler trước khi kết thúc.

---

## C. Giao diện kiểu Paperclip (kế hoạch 3)

Ngày: 09/12/2026. Nhánh `giao-viec-paperclip-ui`. Kế hoạch 3 dựng lại giao diện quản trị `portal-v2` theo giao diện của Paperclip
(MIT, commit `e77fbbee`). Chỉ sửa `pixel-office/`, `THIRD-PARTY-NOTICES.md` và `docs/`; không sửa Python.
Phần dữ liệu do kế hoạch 1 (`/api/v6` phiếu, dự án, mục tiêu) và kế hoạch 2 (lượt chạy, nhân sự, tổng quan) làm.

### C1. Bản đồ trang và nguồn Paperclip

Đường tệp tính từ `pixel-office/webview-ui/src/portal-v2/`. Nguồn là tệp trong `ui/src/` của Paperclip.
Mỗi tệp ghi nguồn ở dòng đầu, đúng mẫu `// Chuyển thể từ paperclipai/paperclip (MIT) ui/src/<đường gốc>@e77fbbee`.
Test `portalV2BanQuyen.test.ts` giữ hai điều: tệp trong bảng phải mở đầu đúng mẫu, tệp có dòng ghi nguồn phải nằm trong bảng.

| Tệp trong `portal-v2` | Nguồn Paperclip |
|---|---|
| `components/phieu/StatusIcon.tsx` | `ui/src/components/StatusIcon.tsx`, `ui/src/components/StatusGlyph.tsx` |
| `components/phieu/PriorityIcon.tsx` | `ui/src/components/PriorityIcon.tsx` |
| `features/giao-viec/GiaoViecDialog.tsx` | `ui/src/components/NewIssueDialog.tsx` |
| `components/phieu/IssueRow.tsx` | `ui/src/components/IssueRow.tsx` |
| `features/issues/IssuesPage.tsx` | `ui/src/components/IssuesList.tsx` |
| `components/phieu/BangKeoTha.tsx` | `ui/src/components/KanbanBoard.tsx` |
| `lib/phimTat.ts` | `ui/src/lib/keyboardShortcuts.ts` |
| `hooks/usePhimTat.ts` | `ui/src/hooks/useKeyboardShortcuts.ts` |
| `features/issues/BinhLuanTab.tsx` | `ui/src/components/CommentThread.tsx` |
| `features/issues/IssueDetailView.tsx` | `ui/src/pages/IssueDetail.tsx` |
| `features/properties/IssueProperties.tsx` | `ui/src/components/issue-properties/IssueProperties.tsx` |
| `components/phieu/BieuDo14Ngay.tsx` | `ui/src/components/ActivityCharts.tsx` |
| `components/phieu/MetricCard.tsx` | `ui/src/components/MetricCard.tsx` |
| `features/overview/TongQuanPage.tsx` | `ui/src/pages/Dashboard.tsx` |
| `features/agents/AgentsPage.tsx` | `ui/src/pages/Agents.tsx` |
| `features/agents/AgentPage.tsx` | `ui/src/pages/AgentDetail.tsx` |
| `features/org/soDoLayout.ts` | `ui/src/pages/org-chart/layout.ts` |
| `components/org-chart/OrgChartControls.tsx` | `ui/src/components/OrgChartControls.tsx` |
| `features/org/SoDoToChucPage.tsx` | `ui/src/pages/OrgChart.tsx` |
| `features/projects/ProjectsPage.tsx` | `ui/src/pages/Projects.tsx`, `ui/src/components/ProjectsToolbar.tsx` |
| `components/phieu/DongThucThe.tsx` | `ui/src/components/EntityRow.tsx` |
| `components/phieu/TrangThaiRong.tsx` | `ui/src/components/EmptyState.tsx` |
| `components/phieu/NhanTrangThai.tsx` | `ui/src/components/StatusBadge.tsx` |
| `features/projects/ProjectView.tsx` | `ui/src/pages/ProjectDetail.tsx` |
| `features/goals/GoalsPage.tsx` | `ui/src/pages/Goals.tsx` |
| `features/goals/GoalView.tsx` | `ui/src/pages/GoalDetail.tsx` |
| `components/layout/PortalSidebar.tsx` | `ui/src/components/Sidebar.production.tsx` |
| `components/layout/MobileBottomNav.tsx` | `ui/src/components/MobileBottomNav.tsx` |

Tệp nào cũng bỏ lớp API, `react-router`, i18n, TanStack Query, cờ tính năng và kiểu `@paperclipai/shared` của Paperclip.
Không thêm gói npm.

### C2. Quyết định của người lập kế hoạch

- Proxy cổng 3100 trước đây chưa chuyển `/api/v6/` và `PATCH`. Nay đã chuyển cả hai, nếu không web không gọi được API của kế hoạch 1.
- Không thêm TanStack Query hay react-router. Hook `useV6` hỏi lại mỗi 8 giây, cùng nhịp với vỏ hiện có. Sau mỗi lần ghi gọi `lamMoiV6()` và `ctx.onRefresh()`.
- Tệp đính kèm trong hộp Giao việc: hoãn. Máy chủ chưa có đường tải tệp lên. Trang phiếu vẫn hiện tệp từ `/api/v5/phieu/{mã}/tep`.
- Hạn và ngân sách chỉ gửi được trong phần 6 dòng của CEO, vì `TaoPhieuRequest` không có hai trường này.
  Mở phần 6 dòng thì các ô điền sẵn giá trị đầu của hộp 6 dòng cũ, trừ ngân sách: mặc định 0.
  Điền sẵn 1.000.000 đ thì mọi việc giao CEO thành Làn Đỏ ngoài ý chủ. Ngân sách lớn hơn 0 thì phiếu có nhãn `giao-viec-lan-do`.
  Phần mô tả ẩn đi, vì `SixLineGoalRequest` không có mô tả.
- Trang phiếu có thẻ thứ tư "Trò chuyện" (luồng `issue:<mã>` đang có), vì nút "Giao Claude Desktop đăng qua Chrome" trả lời vào luồng này.
- Kéo thả đổi trạng thái theo luật của `PATCH /api/v6/phieu` (`kiem_doi_trang_thai` của kế hoạch 1), không theo `move_task_kanban_status`.
- Đã bỏ: nút duyệt trên từng thẻ của bảng 5 cột cũ và chấm chéo tay của chủ trên web. Duyệt nằm ở cột Thuộc tính và Hộp thư; chấm chéo do AI. Giữ nút "Quét phiếu kẹt quá 3 giờ".
- Sơ đồ tổ chức kiểu Paperclip là thẻ mặc định. Trang `WorkforcePage` cũ (luồng giao việc, đoạn chat Desktop, bật/tắt vai, kho vai) giữ nguyên ở thẻ "Luồng giao việc".
- Tổng quan mới (4 ô số, 4 biểu đồ, phiếu gần đây) nằm trên `OverviewPage` cũ (bản tin 21:00, trò chuyện CEO).
- Lượt chạy lỗi hiện trong Hộp thư nhưng không cộng vào số chờ duyệt.
- Trang dự án chỉ hiện đường dẫn thư mục, chưa liệt kê tệp, vì chưa có đường API đọc thư mục. Dự án thuộc một mục tiêu được suy từ các phiếu của mục tiêu đó.
- Loại hoạt động mà kế hoạch 2 có thể thêm (ví dụ nộp kết quả) hiện dạng chung "<tác giả>: <loại>". Nên thêm tên loại vào hợp đồng.
- Thanh dưới điện thoại bỏ nút 2D/3D (vẫn có ở chân thanh bên, mở qua "Thêm") để có chỗ cho nút Giao việc.
- Nút `+` của mục NHÂN SỰ AI mở Sơ đồ tổ chức ở bảng bật/tắt vai cũ (`WorkforcePage`, thẻ "Danh bạ"), vì trang mới không làm lại phần bật/tắt vai.

Các điều chỉnh khi làm, ảnh hưởng cách chạy:

- Test nào nhập mã trong `src` thì đặt tên `.tsx`, không phải `.ts` (cấu hình kiểm kiểu của test không có thư viện DOM).
- Phím `C` mở hộp Giao việc không chạy khi đang mở danh sách chọn hoặc menu (vai `listbox`, `menu`), ngoài các trường hợp đang gõ chữ, đang mở hộp thoại, ở trang chủ shop hay ở Văn phòng 2D/3D toàn màn.
- Test web không dùng jsdom. Luật thuần test trực tiếp, thành phần test bằng `renderToStaticMarkup`. Phần tương tác (thu gọn, lọc) được kiểm khi chạy thử bằng mắt; việc quét phiếu kẹt tách thành hàm `quetPhieuKet(fetchImpl)` để test bằng `fetch` giả.
- Nút ở dải CEO trên Sơ đồ tổ chức mở thẻ "Luồng giao việc" sau khi chuyển trang.
- Thanh bên giữ thêm mục "Tất cả dự án" ở cuối khối DỰ ÁN, vì trang danh sách dự án cần một lối vào.
- Mục "Khởi tạo công ty" luôn hiện, đếm `<n>/10` từ các bước khởi tạo, không phụ thuộc dòng `khoi_tao` của `/api/v6/du-an`, để công ty mới luôn vào được.

### C3. Các đường API mà web dùng

Mọi đường ghi đi qua `postJson` và `patchJson` của `portal-v2`; chữ gửi lên chuẩn hoá NFC. Proxy cổng 3100 tự thêm tiêu đề chủ khi yêu cầu mang mã chủ; web không tự đặt tiêu đề đó.
Lớp gọi nằm ở `src/portal-v2/api/phieuApi.ts`. Lỗi 404 coi là chưa có dữ liệu, không báo lỗi.

Kế hoạch 1 (đã có):

| Đường | Dùng để |
|---|---|
| `GET/POST /api/v6/phieu`, `GET/PATCH /api/v6/phieu/{mã}` | danh sách, tạo, đọc, sửa phiếu (kéo thả, thuộc tính) |
| `GET/POST /api/v6/phieu/{mã}/binh-luan` | bình luận |
| `GET /api/v6/phieu/{mã}/hoat-dong` | nhật ký hoạt động |
| `GET/POST /api/v6/du-an`, `GET /api/v6/du-an/{id}` | dự án |
| `GET/POST /api/v6/muc-tieu` | mục tiêu |
| `GET /api/v6/thong-ke?vai=` | số liệu 14 ngày cho biểu đồ |

Kế hoạch 2 (có thể trả 404 tới khi kế hoạch 2 được gộp; web hiện trạng thái rỗng, ví dụ "Chưa có lượt chạy nào."):

| Đường | Dùng để |
|---|---|
| `GET /api/v6/luot-chay?vai=&ma_phieu=&gioi_han=` | lượt chạy của AI, thẻ trên trang phiếu và trang nhân sự, mục lỗi ở Hộp thư |
| `GET /api/v6/nhan-su`, `GET /api/v6/nhan-su/{slug}` | danh sách và trang một nhân sự, sơ đồ tổ chức |
| `POST /api/v6/nhan-su/{slug}/tam-dung` | tạm dừng hoặc bật lại (thân `{"tam_dung": bool}`) |
| `POST /api/v6/nhan-su/{slug}/chay-ngay` | chạy ngay một lượt (409 khi vai đang tạm dừng) |
| `GET /api/v6/tong-quan` | 4 ô số của Tổng quan; thiếu thì dùng số dự phòng tính từ danh sách phiếu |

`/api/v6/thong-ke` sau kế hoạch 2 có thêm `luot_chay` ở mỗi ngày; ô "Tỉ lệ thành công" do web tự tính.

Đường cũ vẫn dùng: `POST /api/v4/tasks/scan-3h` (quét phiếu kẹt quá 3 giờ), `POST /api/v4/tasks/{mã}/ceo-verdict` (phán quyết của CEO ở cột Thuộc tính), `/api/v5/phieu/{mã}/tep` (tệp của phiếu) và các đường `/api/v4` khác của các trang cũ.

### C4. Bản quyền

Phạm vi chép mới ghi ở `THIRD-PARTY-NOTICES.md`, dòng `paperclipai/paperclip`, kèm commit `e77fbbee`. Bảng kéo thả không còn dùng mã của `usekaneo/kaneo`; dòng và đoạn giấy phép của kho đó đã bỏ.
