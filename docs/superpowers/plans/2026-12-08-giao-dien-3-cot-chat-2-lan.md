# Giao diện 3 cột kiểu Paperclip và chat 2 làn: Kế hoạch triển khai

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Mỗi nhân sự AI và mỗi phiếu việc có một luồng chat riêng (nhớ phiên Claude, chạy `claude -p … --no-chrome` ở Làn 1, giao Claude Desktop + Chrome ở Làn 2 theo đúng cổng 1a), hiện trong khung quản trị 3 cột tối kiểu Paperclip trên máy tính; trang chủ shop trên điện thoại giữ nguyên.

**Architecture:** Python thêm `src/ai_office/chat_router.py` (bảng `chat_threads`, `chat_messages`, `chat_inbox_links` trong `office_brain.db`; luồng nền chạy CLI và đọc `stream-json`; cổng Làn 2 dùng sổ duyệt 1a) và các đường `/api/v5/chats*` trong `server.py`. Proxy pixel-office chuyển thẳng `text/event-stream`. Web `portal-v2` thêm mô hình điều hướng `PortalView`, thanh bên 5 khối, thanh breadcrumb, cột thuộc tính 320px, màn hình chat và chi tiết phiếu.

**Tech Stack:** Python 3.12 (FastAPI, sqlite3 WAL, pytest), Node/Fastify (proxy, vitest), React 19 + TypeScript + Tailwind 4 (vitest môi trường node, `renderToStaticMarkup`), shadcn/radix có sẵn trong `portal-v2/components/ui`.

**Spec:** `docs/30-giao-dien-3-cot-va-chat-2-lan.md` (Phần A thiết kế đã chốt, Phần B nguyên văn yêu cầu và 5 ruling). Ruling thắng nguyên văn.

## Global Constraints

- Tệp viết UTF-8 không BOM, xuống dòng LF, chữ tiếng Việt chuẩn NFC. Không dùng PowerShell `Set-Content`/`Out-File`.
- Không thêm thư viện npm hay Python. Không `npm install`.
- Mọi đường POST mới dưới `/api/v5/chats/` dùng `dependencies=[Depends(chi_chu)]`.
- Làn 2 đăng Facebook chỉ đi sổ `owner_approvals` → `vong_tuan.chay(root, "hen-gio", now, conn=conn)` → vai `dang-bai` → hook. Không bao giờ kiểm DECISIONS.md cho bài Facebook.
- Lệnh Làn 1 đúng thứ tự cờ: `[claude_bin, "-p", prompt, "--no-chrome", "--agent", role_slug, "--output-format", "stream-json", "--verbose"]`, thêm `["--resume", session_id]` khi có. Không bao giờ có `--chrome`.
- Môi trường tiến trình con lấy từ `build_headless_claude_env(company_slug, workspace_path)`. Không ghi token hay khóa nào vào mã, test, log, tin chat.
- Nội dung lưu vào `chat_messages` (cả `meta_json`) luôn qua `nfc` rồi `redact_secrets`.
- Trang `chu` (ba thẻ, `?the=`, đèn, `MobileBottomNav`) không đổi hành vi; `data-testid` cũ giữ nguyên: `v2-portal-sidebar`, `mobile-sidebar-close-btn`, `crm-pending-questions-btn`, `ceo-chat-msg-owner`, `ceo-chat-msg-ceo`, `ceo-chat-msg-system`, `v2-mobile-bottom-nav`, `mobile-nav-*`.
- Chữ trên giao diện 100% tiếng Việt. Màu tối: vùng đọc `#0b0b0d`, thanh bên và cột thuộc tính `#111114`, viền 1px.
- Python test: `$env:PYTHONPATH='C:\Code\VanPhongAI-paperclip\src'; $env:AI_OFFICE_DISABLE_HTTP_PUSH='1'; C:\Code\VanPhongAI\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider <tệp>`.
- Web test: `cd pixel-office/webview-ui; ..\node_modules\.bin\vitest.cmd run <tệp>`; lint `..\node_modules\.bin\eslint.cmd src`. Kiểu: `..\node_modules\.bin\tsc.cmd -b` trong `pixel-office/webview-ui`.
- Proxy test: `cd pixel-office/server; ..\node_modules\.bin\vitest.cmd run __tests__/<tệp>`.
- Commit đúng tệp của task: `git -c user.name="tathanhan-ai" -c user.email="tathanhan.ai@gmail.com" commit -m "<msg>" -- <tệp>`; thân thông điệp kết thúc bằng `Co-Authored-By: Claude Opus 5.5 <noreply@anthropic.com>`. Tệp mới phải `git add` trước (`git add -f` nếu nằm dưới thư mục `tasks/`). Không push, không `git add .`.

## Review Focus

1. Máy chủ Python khởi động lại khi một luồng đang `running`: luồng đó không được kẹt mãi (409 vĩnh viễn). `ChatRouter.__init__` đổi mọi luồng `running` về `idle` kèm tin hệ thống; kiểm "đang bận" dựa vào luồng nền còn sống, không dựa vào cột DB (test ở Task 2).
2. Chủ bấm Gửi hai lần hoặc mở hai tab: lần hai nhận 409, chỉ một tiến trình CLI được sinh (test ở Task 2 và Task 4).
3. Khóa luồng lạ (`agent:../x`, `agent:`, `issue:A B`, `foo:bar`, chữ hoa trong slug): 400, không tạo dòng nào (test ở Task 1 và Task 4).
4. CLI in ra token hoặc kết quả công cụ rất dài: tin lưu đã che khóa và bị cắt ở 20 000 ký tự; `tool_result` hiển thị tối đa 2 000 ký tự (test ở Task 1 và Task 2).
5. Claude Desktop trả lời một `inbox_id` không gắn luồng nào, hoặc trả lời nhiều lần: không lỗi, không tạo luồng ma; lần sau nối tiếp; tin `tien_do` giữ trạng thái chờ (test ở Task 3).

---

## Cấu trúc tệp

| Tệp | Việc |
|---|---|
| `src/ai_office/chat_router.py` (mới) | Lưu trữ chat, đọc `stream-json`, `ChatRouter` (Làn 1 + Làn 2), đồng bộ ngược |
| `src/ai_office/desktop_bridge.py` | `post_reply` gọi `chat_router.on_desktop_reply` |
| `src/ai_office/office_ops.py` | `complete_ops_handoff` gọi `chat_router.on_ops_completed` |
| `src/ai_office/webapp/server.py` | Đường `/api/v5/chats*`, `/api/v5/lich-tu-chay`, SSE không khóa |
| `tests/test_54_dual_lane_chat_router.py` (mới) | Mọi test Python của đợt này |
| `pixel-office/server/src/vnOfficeBridge.ts` | Proxy chuyển thẳng SSE, chuyển `Last-Event-ID` |
| `pixel-office/server/__tests__/vnChatSseProxy.test.ts` (mới) | Test proxy SSE |
| `pixel-office/webview-ui/src/portal-v2/features/chat/chatApi.ts` (mới) | Kiểu, gọi API, đọc SSE, gộp tin |
| `…/portal-v2/features/chat/useChatThread.ts` (mới) | Hook luồng chat (stream + hỏi lại) |
| `…/portal-v2/features/chat/ChatThreadView.tsx`, `AgentChatView.tsx` (mới) | Màn chat |
| `…/portal-v2/lib/portalNav.ts` (mới) | `PortalView`, ánh xạ `CrmSectionId`, breadcrumb, trang mặc định, chủ đề |
| `…/portal-v2/components/layout/PortalSidebar.tsx` | Thanh bên 5 khối |
| `…/portal-v2/components/layout/BreadcrumbBar.tsx` (đổi tên từ `PortalHeader.tsx`) | Thanh breadcrumb + nút 2D/3D + tìm nhanh |
| `…/portal-v2/components/layout/PropertiesPanel.tsx` (mới) | Cột phải 320px / Sheet |
| `…/portal-v2/features/properties/IssueProperties.tsx`, `AgentProperties.tsx` (mới) | Nội dung cột phải |
| `…/portal-v2/features/issues/IssueDetailView.tsx` (mới) | Đọc phiếu + dòng thời gian + chat |
| `…/portal-v2/features/{inbox,routines,goals,projects,activity,skills}/*Page.tsx` (mới) | Các trang của thanh bên |
| `…/portal-v2/PortalV2App.tsx`, `src/App.tsx` | Nối khung 3 cột, trang mặc định, chủ đề |
| `…/portal-v2/styles/portal-v2.css` | Bảng màu tối mới |
| `pixel-office/webview-ui/test/portalV2ThreeColumn.test.tsx`, `portalV2Chat.test.tsx` (mới) | Test web |

---

### Task 1: Lưu trữ chat (`chat_router.py` phần 1)

**Files:**
- Create: `src/ai_office/chat_router.py`
- Create: `tests/test_54_dual_lane_chat_router.py`

**Interfaces:**
- Consumes: `ai_office.text_vn.nfc`, `ai_office.security.redact_secrets`, bảng `office_tasks`, `peer_reviews` (đã có, xem `office_ops.py:524-578`).
- Produces (mọi hàm nhận `conn: sqlite3.Connection` có `row_factory = sqlite3.Row` hoặc tự đặt):
  - Hằng: `LANES = ("cli_stream", "desktop_chrome")`, `RUN_STATUSES = ("idle", "running", "awaiting_desktop_chrome", "error")`, `SENDER_TYPES = ("owner", "agent", "tool", "system")`, `KINDS = ("text", "tool_use", "tool_result", "status", "chrome_handoff", "error")`, `PAGE_DEFAULT = 40`, `PAGE_MAX = 200`, `CONTEXT_MESSAGES = 8`, `MAX_CONTENT_CHARS = 20000`.
  - `ensure_chat_schema(conn) -> None` — tạo `chat_threads` và `chat_messages` đúng cột ở docs/30 Phần B mục 1.1, index `idx_chat_messages_thread ON chat_messages(thread_key, id)`, và `chat_inbox_links(inbox_id INTEGER PRIMARY KEY, thread_key TEXT NOT NULL, created_at TEXT NOT NULL)`. Chạy lại không lỗi.
  - `parse_thread_key(thread_key: str) -> tuple[str, str]` — `("agent", slug)` với slug khớp `^[a-z0-9][a-z0-9_-]{0,63}$`; `("issue", task_code)` với mã khớp `^[A-Za-z0-9][A-Za-z0-9_.-]{0,63}$`; khác → `ValueError` (thông điệp tiếng Việt).
  - `ensure_thread(conn, thread_key) -> dict` — tạo nếu chưa có. `agent:` → `role_slug` = slug, `title` = slug. `issue:` → `task_code` = mã, `role_slug` = `office_tasks.assignee_slug` (không có phiếu → `"ceo"`), `title` = tiêu đề phiếu (không có → mã).
  - `get_thread(conn, thread_key) -> dict | None`, `list_threads(conn) -> list[dict]` (mới nhất trước theo `last_message_at`). Dict luồng có đủ cột bảng.
  - `public_thread(thread: dict) -> dict` — bỏ `claude_session_id`, thêm `has_session: bool`. Mọi API trả luồng qua hàm này.
  - `virtual_thread(thread_key) -> dict` — dict luồng chưa lưu (trạng thái `idle`, `unread_count` 0) dùng khi GET một luồng chưa có.
  - `add_message(conn, thread_key, *, sender_type: str, content: str, kind: str = "text", lane: str = "cli_stream", sender_slug: str = "", meta: dict | None = None) -> int` — kiểm giá trị thuộc các tuple trên (sai → `ValueError`); `content` qua `nfc` → `redact_secrets` → `strip`, rỗng → `ValueError`, cắt ở `MAX_CONTENT_CHARS`; `meta` dump JSON rồi `redact_secrets`; gọi `ensure_thread`; cập nhật `last_message_at`; `sender_type != "owner"` thì `unread_count + 1`; commit.
  - `list_messages(conn, thread_key, *, before_id: int | None = None, after_id: int | None = None, limit: int = PAGE_DEFAULT) -> dict` — `{"messages": [...] (id tăng dần), "has_more": bool}`; `limit` kẹp 1..`PAGE_MAX`. Không tham số: `limit` tin mới nhất, `has_more` = còn tin cũ hơn. `before_id`: `limit` tin ngay trước id đó, `has_more` = còn cũ hơn. `after_id`: `limit` tin đầu tiên sau id, `has_more` = còn mới hơn. Dict tin: `id, thread_key, sender_type, sender_slug, lane, kind, content, meta (dict), created_at`.
  - `mark_read(conn, thread_key) -> None`.
  - `update_thread(conn, thread_key, *, run_status: str | None = None, active_lane: str | None = None, claude_session_id: str | None | object = KEEP) -> None` — `KEEP` là sentinel của module; truyền `None` để xóa phiên. Kiểm giá trị hợp lệ.
  - `recent_context(conn, thread_key, n: int = CONTEXT_MESSAGES) -> str` — `n` tin cuối (chỉ `kind` `text`/`chrome_handoff`/`error`), mỗi tin một dòng `"<Chủ|<sender_slug>|Hệ thống>: <nội dung cắt 600 ký tự>"`, đầu khối là `"Ngữ cảnh 8 tin gần nhất của luồng này:"` (số theo `n`).
  - `issue_meta(conn, task_code) -> dict | None` — các cột `task_code, title, goal_title, status, assignee_slug, reviewer_slug, delegated_by, skill_name, budget_vnd, deadline_str, review_score, review_round, requires_ceo_approval, ticket_type, parent_task_code, ops_evidence_url, decision_id, self_check_passed, draft_output, created_at, updated_at` (cột thiếu trong bảng thì bỏ qua) và `peer_reviews: [{reviewer_slug, review_round, total_score, passed, created_at}]` tăng dần theo id.
  - `link_inbox(conn, inbox_id: int, thread_key: str) -> None`, `thread_for_inbox(conn, inbox_id: int) -> str | None`.

- [ ] **Step 1: Viết test hỏng** trong `tests/test_54_dual_lane_chat_router.py` (dùng `sqlite3.connect(tmp_path / "b.db")`, `row_factory = sqlite3.Row`, `PRAGMA journal_mode=WAL`; phiếu thật tạo bằng `OfficeMemoryStore(db_path=…, office_root=tmp_path, enable_neural=False)` + `OfficeOperationsEngine(store, roster_preset="modular_v5")` rồi lấy một `task_code` từ `ops.list_tasks()` sau `submit_six_line_goal` như `server.py:822-834`, hoặc `INSERT` thẳng đủ cột NOT NULL):
  - `test_schema_idempotent`: gọi `ensure_chat_schema` hai lần; ba bảng có trong `sqlite_master`; index `idx_chat_messages_thread` có.
  - `test_parse_thread_key`: `parse_thread_key("agent:noi-dung") == ("agent", "noi-dung")`; `parse_thread_key("issue:T-01.2") == ("issue", "T-01.2")`; mỗi giá trị `"agent:"`, `"agent:../x"`, `"agent:CEO"`, `"issue:A B"`, `"foo:bar"`, `""` → `pytest.raises(ValueError)`.
  - `test_issue_thread_takes_assignee_and_title`: luồng `issue:<mã>` có `role_slug == assignee_slug` và `title == tiêu đề phiếu`; `issue:KHONG-CO` có `role_slug == "ceo"`, `title == "KHONG-CO"`.
  - `test_add_message_nfc_and_redacts_secret`: nội dung `unicodedata.normalize("NFD", "Tiếng Việt") + " sk-ant-oat01-" + "a"*30`, meta `{"input": "sk-ant-api03-" + "b"*30}` → `content` là NFC, chứa `«REDACTED_ANTHROPIC_TOKEN»`, không chứa `"a"*30`; `meta` cũng đã che.
  - `test_add_message_rejects_bad_values_and_truncates`: `sender_type="robot"`, `kind="x"`, `lane="y"`, nội dung `"   "` → `ValueError`; nội dung 25 000 ký tự → lưu đúng 20 000.
  - `test_unread_counts_non_owner_and_mark_read`: 1 tin owner + 2 tin agent → `unread_count == 2`; `mark_read` → 0.
  - `test_keyset_paging`: 50 tin; mặc định → 40 tin, id đầu là tin thứ 11, `has_more` True; `before_id` = id tin thứ 11 → 10 tin, `has_more` False; `after_id` = id tin thứ 45 → 5 tin, `has_more` False; `limit=1000` → tối đa 200.
  - `test_recent_context_last_8`: 12 tin text → chuỗi chứa tin thứ 5..12, không chứa tin thứ 4, mở đầu `"Ngữ cảnh 8 tin gần nhất"`.
  - `test_inbox_link_roundtrip`: `link_inbox(conn, 7, "issue:T1")` → `thread_for_inbox(conn, 7) == "issue:T1"`, `thread_for_inbox(conn, 8) is None`.
  - `test_public_thread_hides_session`: luồng có `claude_session_id="abc"` → `public_thread` không có khóa `claude_session_id`, `has_session is True`.
- [ ] **Step 2: Chạy, thấy hỏng** — lệnh pytest ở Global Constraints với `tests/test_54_dual_lane_chat_router.py`; hỏng vì `ModuleNotFoundError: ai_office.chat_router`.
- [ ] **Step 3: Viết `chat_router.py` phần lưu trữ** đúng các chữ ký ở Interfaces. Docstring đầu module ghi: phần đọc `stream-json` và mẫu lỗi phiên phỏng theo Paperclip (MIT, `paperclipai/paperclip`, viết lại).
- [ ] **Step 4: Chạy lại, thấy đạt.**
- [ ] **Step 5: Commit** `feat(chat): kho luồng chat và tin nhắn trong office_brain.db` với hai tệp.

---

### Task 2: Làn 1 `cli_stream` (`ChatRouter`)

**Files:**
- Modify: `src/ai_office/chat_router.py`
- Modify: `tests/test_54_dual_lane_chat_router.py`

**Interfaces:**
- Consumes: Task 1; `ai_office.headless_runner.build_headless_claude_env`, `ai_office.headless_runner._read_company_slug`.
- Produces:
  - `UNKNOWN_SESSION_RE` — biểu thức không phân biệt hoa thường: `no conversation found with session id|unknown session|session .* not found|not a valid UUID|--resume requires a valid session|is not a UUID|does not match any session title`; `is_unknown_session_error(text: str) -> bool`.
  - `build_cli_command(claude_bin: str, prompt: str, role_slug: str, session_id: str | None) -> list[str]` (thứ tự cờ ở Global Constraints).
  - `@dataclass(frozen=True) StreamEvent(type: str, text: str = "", session_id: str = "", tool_name: str = "", tool_input: Any = None, tool_use_id: str = "", is_error: bool = False)`; `parse_stream_line(line: str) -> list[StreamEvent]`: `system/init` → `session`; `assistant` → mỗi khối `text` (bỏ chuỗi rỗng) → `text`, mỗi khối `tool_use` → `tool_use`; `user` → mỗi khối `tool_result` → `tool_result` (`text` = nội dung nối các phần chữ nếu là mảng); `result` → một `result` (`text` = `result`, `is_error` = `is_error`, `session_id`); dòng không phải JSON hoặc kiểu khác → `[]`.
  - `class ChatBusyError(RuntimeError)`.
  - `class ProcLike(Protocol)`: `stdout: Iterable[str]`, `wait() -> int`, `terminate() -> None`, `poll() -> int | None`. `SpawnFn = Callable[[list[str], dict[str, str], Path], ProcLike]`.
  - `class ChatRouter` với `__init__(self, *, db_path: str | Path, office_root: Path, decisions_file: Path, spawn: SpawnFn | None = None, env_builder: Callable[[], dict[str, str]] | None = None, claude_bin: Callable[[dict[str, str]], str | None] | None = None, emit: Callable[..., Any] | None = None, now: Callable[[], datetime] | None = None)`:
    - `send(self, thread_key: str, content: str, *, lane: str = "auto", decision_id: str | None = None) -> dict` — đồng bộ, trả ngay `{"message_id": int, "lane": str, "run_status": str}`; khóa lạ/nội dung rỗng/lane lạ → `ValueError`; luồng có worker còn sống → `ChatBusyError` (không lưu tin). Lưu tin chủ (`sender_type="owner"`, `lane` đã chọn), đặt `running` + `active_lane`, mở `threading.Thread(daemon=True)`. Task 2 chỉ làm nhánh `cli_stream`; nhánh `desktop_chrome` thêm ở Task 3 (tạm thời `resolve_lane` chưa có: lane `"auto"` coi là `cli_stream`).
    - `stop(self, thread_key: str) -> bool` — gọi `terminate()` của tiến trình đang chạy; trả `True` nếu có.
    - `wait_idle(self, thread_key: str, timeout: float = 5.0) -> bool` — join worker (dùng trong test).
    - `is_busy(self, thread_key: str) -> bool` — worker còn sống.
  - Mặc định: `spawn` = `subprocess.Popen(cmd, env=env, cwd=str(cwd), stdin=DEVNULL, stdout=PIPE, stderr=STDOUT, text=True, encoding="utf-8", errors="replace", bufsize=1, creationflags=CREATE_NO_WINDOW trên win32)`; `env_builder` = `build_headless_claude_env(_read_company_slug(office_root), office_root)`; `claude_bin` = `shutil.which("claude", path=env.get("PATH"))`; `emit` = không làm gì; `now` = giờ VN.
  - Mỗi worker mở kết nối SQLite riêng (`timeout=10`, `PRAGMA busy_timeout=10000`) và đóng khi xong. Không dùng `asyncio` (lý do ở docs/30 A3).
  - Lời nhắc lượt đầu của luồng `issue:` (chưa có phiên): `"[Phiếu {mã}] {tiêu đề}\nTrạng thái: {status}\nChỉ đạo của chủ:\n{nội dung}"`; luồng `agent:` hoặc đã có phiên: nội dung nguyên văn.
  - Xử lý dòng: `session` → `update_thread(claude_session_id=…)`; `text` → tin `agent` (`sender_slug` = role); `tool_use` → tin `tool`, `kind="tool_use"`, `content` = `"{tool_name} {json input cắt 400}"`, meta `{"tool_use_id", "input"}`; `tool_result` → tin `tool`, `kind="tool_result"`, `content` cắt 2 000, meta `{"tool_use_id", "is_error"}`; `result` lỗi → ghi nhớ để xét bước sau. Dòng không phải JSON giữ 20 dòng cuối làm "đuôi lỗi".
  - Phiên hết hạn: lượt có `--resume`, mã thoát ≠ 0, và (`result.text` hoặc đuôi lỗi) khớp `UNKNOWN_SESSION_RE`, chưa thử lại → `update_thread(claude_session_id=None)`, tin hệ thống `kind="status"` `"Phiên cũ của {role} không còn; em mở phiên mới kèm 8 tin gần nhất."`, chạy lại một lần không `--resume` với lời nhắc `recent_context(…) + "\n\n" + lời nhắc gốc`.
  - Kết thúc: bị Dừng → tin `status` `"Đã dừng theo lệnh của chủ."`, `idle`; thành công → `idle`; khác → tin `kind="error"` (đuôi lỗi hoặc `result.text`, đã che) và `error`. Không tìm thấy `claude` → tin lỗi `"Máy chủ chưa tìm thấy lệnh claude; nhờ người cài đặt kiểm tra Claude Code."`, `error`. Mọi ngoại lệ trong worker → tin lỗi + `error`, không bao giờ để `running`.
  - Nhịp 2D/3D: `emit(event_type="chat_started" | "chat_tool" | "chat_done" | "chat_error", from_slug=role, bubble_text=…, payload={"thread_key": …})`; `chat_tool` tối đa 1 lần mỗi 5 giây mỗi luồng. Lỗi trong `emit` bị nuốt.
  - Khởi động: `__init__` gọi `ensure_chat_schema`, mọi luồng `running` → `idle` kèm tin `status` `"Máy chủ vừa khởi động lại khi luồng đang chạy; gửi lại nếu cần."`.

- [ ] **Step 1: Viết test hỏng.** Tạo `FakeProc` (thuộc tính `stdout` là iterator qua các dòng kịch bản, có thể chờ `threading.Event` trước dòng cuối; `wait()` trả mã định sẵn; `terminate()` đặt cờ và nhả event) và `FakeSpawner` ghi lại `(cmd, env, cwd)` mỗi lần gọi, chọn kịch bản theo `--agent` và số lần gọi. Router test: `ChatRouter(db_path=…, office_root=tmp_path, decisions_file=tmp_path/"ops"/"DECISIONS.md", spawn=fake, env_builder=lambda: {"PATH": ""}, claude_bin=lambda env: "claude", emit=events.append-like)`.
  - `test_build_cli_command_lane1_flags`: không phiên → đúng danh sách `["claude", "-p", "chào", "--no-chrome", "--agent", "seo", "--output-format", "stream-json", "--verbose"]`; có phiên `"s-1"` → thêm `["--resume", "s-1"]` ở cuối; `"--chrome"` không có.
  - `test_parse_stream_line_events`: dòng `{"type":"system","subtype":"init","session_id":"s-9"}` → `[StreamEvent("session", session_id="s-9")]`; dòng assistant có 1 text + 1 tool_use (`name="Read"`, `id="tu1"`) → 2 sự kiện đúng kiểu; dòng user có `tool_result` → `tool_result` với `tool_use_id="tu1"`; dòng `result` `is_error: true` → `is_error` True; `"xin chào"` → `[]`.
  - `test_session_ids_separate_per_agent`: gửi cho `agent:seo` và `agent:noi-dung` (kịch bản trả `s-seo` / `s-nd`); sau `wait_idle` mỗi luồng giữ đúng id của mình; gửi lần hai cho `agent:seo` → lệnh ghi lại có `["--resume", "s-seo"]` và `"--no-chrome"`.
  - `test_parallel_agents_but_same_thread_busy`: hai luồng khác nhau cùng đang chạy (đều `is_busy`); gửi tiếp vào luồng thứ nhất → `ChatBusyError`, số lần spawn vẫn là 2, số tin chủ của luồng thứ nhất vẫn là 1.
  - `test_unknown_session_recovers_with_context`: luồng có sẵn 3 tin và `claude_session_id="cu"`; lần spawn 1 in `{"type":"result","is_error":true,"result":"No conversation found with session ID: cu"}` và thoát 1; lần 2 in init `s-moi` + text + result thành công → lệnh lần 2 không có `--resume`, lời nhắc (phần tử sau `-p`) chứa `"Ngữ cảnh"` và nội dung một tin cũ; luồng kết thúc `idle` với phiên `s-moi`; có tin `status` chứa `"mở phiên mới"`.
  - `test_stop_terminates_and_sets_idle`: kịch bản treo; `stop` → `True`; sau `wait_idle` trạng thái `idle`, có tin `"Đã dừng theo lệnh của chủ."`.
  - `test_cli_output_secrets_redacted`: text trả về chứa `"sk-ant-oat01-" + "z"*30` → tin lưu không chứa `"z"*30`.
  - `test_missing_claude_binary_sets_error`: `claude_bin=lambda env: None` → `error`, tin lỗi chứa `"chưa tìm thấy lệnh claude"`, không spawn.
  - `test_restart_resets_stale_running`: đặt tay một luồng `running`, tạo `ChatRouter` mới → luồng `idle`, có tin `"khởi động lại"`; `send` vào luồng đó không ném `ChatBusyError`.
  - `test_choreography_started_and_done`: danh sách `emit` nhận `chat_started` rồi `chat_done` với `from_slug` là role.
- [ ] **Step 2: Chạy, thấy hỏng** (thiếu `ChatRouter`).
- [ ] **Step 3: Viết phần Làn 1** đúng Interfaces.
- [ ] **Step 4: Chạy cả tệp test_54, thấy đạt.**
- [ ] **Step 5: Commit** `feat(chat): làn 1 chạy claude -p --no-chrome theo luồng, nhớ phiên, tự mở phiên mới`.

---

### Task 3: Làn 2 `desktop_chrome` và đồng bộ ngược

**Files:**
- Modify: `src/ai_office/chat_router.py`, `src/ai_office/desktop_bridge.py` (`post_reply`), `src/ai_office/office_ops.py` (`complete_ops_handoff`)
- Modify: `tests/test_54_dual_lane_chat_router.py`

**Interfaces:**
- Consumes: Task 1–2; `desktop_bridge.enqueue_web_instruction`, `desktop_bridge.bridge_status`; `so_duyet.bai_cua_phieu`, `so_duyet.trang_thai_bai`, `bai_tuan.content_hash`; `vong_tuan.chay`; `security.require_red_lane_approval`, `RedLaneApprovalRequiredError`.
- Produces:
  - `DANG_DA_KENH = "/dang-da-kenh-tu-dong"`.
  - `resolve_lane(content: str, lane: str) -> str` — `"cli_stream"`/`"desktop_chrome"` giữ nguyên; `"auto"` → `desktop_chrome` khi nội dung (sau `strip`) bắt đầu bằng `DANG_DA_KENH`, còn lại `cli_stream`; khác → `ValueError`.
  - `is_publish_request(content: str) -> bool` — bắt đầu bằng `DANG_DA_KENH`, hoặc (đã `casefold`, NFC) chứa từ nguyên `đăng`, `post`, `publish`, `xuất bản`, `hẹn giờ`, `lên lịch`.
  - `is_facebook_request(content: str, has_posts: bool) -> bool` — `has_posts`, hoặc nội dung chứa từ nguyên `facebook`, `fanpage`, `fb`.
  - `plan_desktop_lane(conn, *, office_root: Path, thread: dict, content: str, decision_id: str | None, decisions_file: Path, now: datetime) -> dict` trả `{"action": "blocked" | "queued" | "noop", "path": "facebook_1a" | "red_lane" | "read_only", "message": str, "inbox_id": int | None}`:
    1. `has_posts` = luồng `issue:` và `bai_cua_phieu(office_root, task_code, now)` khác rỗng.
    2. Lệnh đăng + Facebook: nếu `has_posts` mà không bài nào có `trang_thai_bai(conn, b.ma_bai, content_hash(office_root, b)) == "dong_y"` → `blocked`, message `"Chưa có bài nào của phiếu {mã} được anh/chị bấm Đồng ý ở thẻ Tuần này. Mở trang chính → Tuần này để xem và đồng ý; bài đã đồng ý sẽ được vai Đăng bài hẹn giờ."`. Ngược lại gọi `vong_tuan.chay(office_root, "hen-gio", now, conn=conn)`: `da_gui` → `queued` với `inbox_id` của kết quả, message `"Đã xếp lượt hẹn giờ {so_bai} bài cho vai Đăng bài (lệnh #{inbox_id}). Claude Desktop làm trong Chrome đúng các bài anh/chị đã đồng ý."`; không gửi → `noop`, message theo `ly_do`: `"chưa có bài đủ điều kiện"` → `"Chưa có bài nào đủ điều kiện hẹn giờ: bài cần được đồng ý trước ít nhất 15 phút và còn hơn 30 phút mới tới giờ đăng."`, `"đã xếp"` → `"Lượt hẹn giờ này đã xếp rồi; chờ vai Đăng bài báo kết quả."`, `"đang tạm dừng"` → `"Đăng bài đang tạm dừng; bật lại ở trang chính."`, `"Facebook đang cảnh báo"` → `"Facebook đang cảnh báo nên em chưa hẹn giờ; người cài đặt đã được báo."`, khác → `"Chưa hẹn giờ được: {ly_do}."`. Nhánh này không đọc DECISIONS.md.
    3. Lệnh đăng không phải Facebook: `require_red_lane_approval("dang_da_kenh_qua_chrome", decision_id, decisions_file)`; lỗi → `blocked`, path `red_lane`, message `"Lệnh đăng công khai cần mã quyết định có chữ DUYỆT của chủ trong ops/DECISIONS.md. Chưa duyệt nên em chưa giao Claude Desktop."`; đạt → enqueue.
    4. Không phải lệnh đăng → enqueue, path `read_only`.
    5. Enqueue = `enqueue_web_instruction(conn, text, kind="chi_dao", meta={"thread_key": …, "task_code": task_code or "", "lane": "desktop_chrome", "decision_id": decision_id or ""})`, `text` = `"[Làn 2 · Chrome] Từ luồng {thread_key}:\n{nội dung cắt 7000}\n{ghi chú}"`; ghi chú `read_only`: `"Việc này chỉ cần ĐỌC trên Chrome; vai khác Đăng bài không được bấm hay nhập (hook sẽ chặn). Trả kết quả bằng tra_loi_web."`; ghi chú `red_lane`: `"Chủ đã DUYỆT quyết định [{decision_id}]. Đăng Facebook chỉ qua lượt hẹn giờ của vai Đăng bài; kênh chưa có lượt tự động thì soạn BAN-GIAO-TAY.md."`. Message trả về: `"Đã giao Claude Desktop (lệnh #{inbox_id})."` + `" Claude Desktop chưa online: lệnh nằm trong hàng đợi."` khi `bridge_status(conn)["online"]` là False.
  - `ChatRouter.send` với lane `desktop_chrome`: lưu tin chủ, worker gọi `plan_desktop_lane` (kết nối riêng) rồi: `queued` → tin `system`, `kind="chrome_handoff"`, `lane="desktop_chrome"`, meta `{"inbox_id", "path"}`, `link_inbox`, `run_status="awaiting_desktop_chrome"`; `blocked`/`noop` → tin `system`, `kind="status"`, meta `{"path", "blocked": action == "blocked"}`, `idle`.
  - `on_desktop_reply(conn, *, inbox_id: int | None, content: str, kind: str) -> str | None` — không có `inbox_id` hoặc không có liên kết → `None`, không ghi gì. Có → tin `agent` (`sender_slug="ceo"`, `lane="desktop_chrome"`, `kind="error"` khi `kind == "loi"`, còn lại `"text"`, meta `{"inbox_id", "reply_kind"}`); `kind != "tien_do"` → `idle`; trả `thread_key`.
  - `on_ops_completed(conn, *, task_code: str, evidence_url: str, note: str = "") -> None` — tin `system` vào `issue:{task_code}`: `"Đã nghiệm thu phiếu {mã}: {url}"` (+ `"\nGhi chú: {note}"` khi có), `lane="desktop_chrome"`, meta `{"evidence_url"}`; `idle`.
  - `desktop_bridge.post_reply`: sau `conn.commit()` gọi hàm nội bộ `_sync_chat(conn, inbox_id, clean, kind)` (import trễ `chat_router`, nuốt `sqlite3.Error` và `ValueError`).
  - `OfficeOperationsEngine.complete_ops_handoff`: sau commit, trước `emit_choreography`, gọi `chat_router.on_ops_completed(self.conn, …)` trong `try/except (sqlite3.Error, ValueError)`.

- [ ] **Step 1: Viết test hỏng.** Dựng lô tuần như `tests/test_53_chi_chu_duyet.py:_ws` (tệp `campaigns/tuan-<thứ hai>/lo-bai.json`, bài có `"ma_phieu": "<mã>"`, `"tep": []`) và đồng hồ như `tests/test_50_vong_tuan.py` (monkeypatch `so_duyet.bay_gio`; truyền `now` cố định). Đọc `tests/test_50_vong_tuan.py` để dựng một lượt `hen-gio` hợp lệ (đồng ý trước ≥ 15 phút, giờ đăng sau ≥ 30 phút, `luot-hen-gio.json`).
  - `test_resolve_lane`: `("/dang-da-kenh-tu-dong T1", "auto") → "desktop_chrome"`; `("viết lại tiêu đề", "auto") → "cli_stream"`; `("x", "desktop_chrome") → "desktop_chrome"`; `("x", "chrome") → ValueError`.
  - `test_facebook_post_blocked_without_owner_approval_even_with_decisions_duyet`: phiếu có bài, chưa đồng ý; `ops/DECISIONS.md` có dòng `| D-9 | … | DUYỆT |` và `decision_id="D-9"` → `action == "blocked"`, `path == "facebook_1a"`, message chứa `"Tuần này"`; `channel_outbox` không thêm dòng; không có `.memory/luot-hen-gio.json`.
  - `test_facebook_post_approved_goes_through_hen_gio_round`: bài đã `so_duyet.record(..., hanh_dong="dong_y", ...)` đủ sớm → `queued`, `inbox_id` trỏ tới dòng `channel_outbox` có `meta_json` chứa `"vai": "dang-bai"` và `"buoc": "hen-gio"`; `.memory/luot-hen-gio.json` có mã bài; gọi lần hai → `noop` với message `"đã xếp rồi"`.
  - `test_other_channel_post_needs_red_lane_decision`: luồng `agent:social`, nội dung `"/dang-da-kenh-tu-dong video.mp4 tt"` không có bài: không `decision_id` → `blocked`, `red_lane`; `decision_id` có DUYỆT → `queued`, dòng outbox `event_kind == "web_chi_dao"`, meta có `thread_key`.
  - `test_read_only_task_enqueued_with_thread_meta`: nội dung `"mở trang thống kê fanpage đọc số người theo dõi"` (không có từ đăng) → `queued`, `read_only`, text lệnh chứa `"chỉ cần ĐỌC"`.
  - `test_router_desktop_lane_sets_awaiting_and_reply_syncs_back`: `ChatRouter.send(…, lane="desktop_chrome")` với lệnh đọc → sau `wait_idle` luồng `awaiting_desktop_chrome`, có tin `chrome_handoff`; `desktop_bridge.post_reply(conn, content="Tiến độ 50%", inbox_id=id, kind="tien_do")` → vẫn `awaiting_desktop_chrome`; `post_reply(..., content="Xong rồi", kind="hoan_tat")` → tin `agent` `lane == "desktop_chrome"`, trạng thái `idle`.
  - `test_post_reply_unlinked_inbox_creates_nothing`: `post_reply` với `inbox_id` không liên kết và với `inbox_id=None` → bảng `chat_messages` vẫn rỗng; `post_reply` vẫn trả id dương.
  - `test_complete_ops_handoff_appends_link_to_issue_thread`: phiếu chuyển `status='awaiting_ops'` bằng `UPDATE`, `ops.complete_ops_handoff(mã, evidence_url="https://fb.com/p/1")` → luồng `issue:<mã>` có tin chứa URL, trạng thái `idle`.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết phần Làn 2 và hai móc đồng bộ.**
- [ ] **Step 4: Chạy test_54 và `tests/test_24_desktop_bridge.py tests/test_33_hoi_thoai_ceo.py tests/test_45_lo_bai_tuan.py tests/test_46_so_duyet_va_api_chu.py tests/test_50_vong_tuan.py`, thấy đạt.**
- [ ] **Step 5: Commit** `feat(chat): làn 2 giao Claude Desktop qua sổ duyệt 1a, đồng bộ trả lời về luồng`.

---

### Task 4: Đường API trong `server.py`

**Files:**
- Modify: `src/ai_office/webapp/server.py`
- Modify: `tests/test_54_dual_lane_chat_router.py`

**Interfaces:**
- Consumes: Task 1–3; `chi_chu`; `bridge_status`; `headless_runner.SCHEDULE_CATALOG`; `vong_tuan.BUOC`.
- Produces:
  - Mức module: `_LOCK_FREE_API_PATTERNS: tuple[re.Pattern[str], ...] = (re.compile(r"^/api/v5/chats/[^/]+/stream$"),)` cạnh `_LOCK_FREE_API_PATHS`; `_is_lock_free_api_path(method: str, path: str) -> bool` gom luật hiện có của `_lock_free` (tập đường cố định, `QUESTION_GET_PATH_RE`, `ATTACHMENT_PATH_RE` cho GET) cộng mẫu mới (chỉ GET); `_lock_free(request)` trong `create_app` gọi hàm này.
  - Mức module: `async def _chat_sse_events(db_path: str, thread_key: str, start_id: int, is_disconnected: Callable[[], Awaitable[bool]], *, tick: float = 1.0) -> AsyncIterator[bytes]` — `b"retry: 3000\n\n"` trước; mỗi nhịp đọc bằng kết nối riêng (qua `asyncio.to_thread`) tin `id > last_id` (tối đa 100) và trạng thái luồng; tin → `id: {id}\nevent: tin\ndata: {json}\n\n`; trạng thái đổi → `event: trang_thai\ndata: {"run_status","active_lane","unread_count"}\n\n`; 15 nhịp rảnh → `: ping\n\n`; dừng khi `is_disconnected()` trả True.
  - Trong `create_app`: `ensure_chat_schema(store.conn)`; `app.state.chat_router = ChatRouter(db_path=store.db_path_str, office_root=root, decisions_file=decisions_file, emit=_emit_chat_choreo)`. `_emit_chat_choreo(**kw)` gọi `ops_engine.emit_choreography(**kw)` dưới `api_lock`: lấy event loop lúc `_lifespan` khởi động (`app.state.loop`) rồi `asyncio.run_coroutine_threadsafe(<coroutine: async with api_lock: await asyncio.to_thread(ops_engine.emit_choreography, **kw)>, loop)`; chưa có loop thì gọi thẳng dưới `db_lock`.
  - `class ChatSendRequest(BaseModel): content: str; lane: str = "auto"; decision_id: str | None = None`.
  - `GET /api/v5/chats` → `{"ok": True, "threads": [public_thread…], "desktop_online": bool}`.
  - `GET /api/v5/chats/{thread_key:path}/messages?before_id=&after_id=&limit=40` → `{"ok", "thread": public_thread (luồng chưa có → virtual_thread), "messages", "has_more", "issue": issue_meta hoặc None, "desktop_online"}`; khóa lạ → 400; gọi `mark_read` nếu luồng đã có.
  - `POST /api/v5/chats/{thread_key:path}/send` (`Depends(chi_chu)`) → `{"ok": True, **kết quả send}`; `ValueError` → 400; `ChatBusyError` → 409 `"Luồng này đang chạy; bấm Dừng rồi gửi lại."`; nội dung > 8 000 ký tự → 400.
  - `POST /api/v5/chats/{thread_key:path}/stop` (`Depends(chi_chu)`) → `{"ok": True, "stopped": bool}`; khóa lạ → 400.
  - `GET /api/v5/chats/{thread_key:path}/stream` — `StreamingResponse(_chat_sse_events(...), media_type="text/event-stream", headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})`; điểm bắt đầu = tiêu đề `Last-Event-ID` hoặc `after_id`.
  - `GET /api/v5/lich-tu-chay` → `{"ok": True, "lich": [{"ma", "vai", "ky_nang", "mo_ta"} theo SCHEDULE_CATALOG], "vong_tuan": list(vong_tuan.BUOC)}`.
  - Thứ tự khai báo: các đường `{thread_key:path}/…` sau `GET /api/v5/chats`.

- [ ] **Step 1: Viết test hỏng** (dùng `create_app(office_root=tmp_path/"ws", enable_neural=False, seed_if_empty=False, roster_preset="modular_v5", chu_secret=SECRET)` và `with TestClient(app) as client`; thay router bằng `ChatRouter(..., spawn=FakeSpawner, ...)` gán vào `app.state.chat_router` trước khi gọi):
  - `test_chat_routes_require_owner_header`: POST `/send` và `/stop` không tiêu đề → 403; với `{"X-VanPhong-Chu": SECRET}` → 200.
  - `test_send_then_list_and_messages`: gửi vào `agent:seo` → 200 có `message_id`; `wait_idle`; `GET /api/v5/chats` có luồng `agent:seo` với `has_session`, không có khóa `claude_session_id`; `GET …/messages` trả tin chủ và tin agent, sau đó `unread_count == 0`.
  - `test_send_busy_returns_409`: kịch bản treo, gửi hai lần → lần hai 409; spawn chỉ một lần.
  - `test_bad_thread_key_400`: `GET /api/v5/chats/agent:..%2Fx/messages`, POST `/api/v5/chats/foo:bar/send` có tiêu đề → 400; bảng `chat_threads` rỗng.
  - `test_issue_messages_include_issue_meta`: phiếu có thật → `issue["task_code"] == mã`, có khóa `peer_reviews`.
  - `test_chat_stream_is_lock_free`: `_is_lock_free_api_path("GET", "/api/v5/chats/agent:seo/stream")` True; `("POST", "/api/v5/chats/agent:seo/send")` False; `"/api/v5/truc-ban/su-kien"` vẫn True; `"/api/v5/truc-ban/su-kien" in _LOCK_FREE_API_PATHS`.
  - `test_chat_sse_reads_while_other_connection_writes`: có 1 tin đã commit; một kết nối khác `BEGIN IMMEDIATE` + `INSERT` chưa commit vào `chat_messages`; chạy `_chat_sse_events` với `is_disconnected` trả True sau 2 nhịp, `tick=0.01`, bọc `asyncio.wait_for(..., 3)` → nhận đúng 1 sự kiện `event: tin` (tin đã commit), không treo; rồi rollback.
  - `test_schedule_route_lists_catalog`: `GET /api/v5/lich-tu-chay` có `ma == "doi-soat-22h"` và `"hen-gio" in vong_tuan`.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết các đường và hàm mức module.**
- [ ] **Step 4: Chạy test_54 và `tests/test_24_desktop_bridge.py tests/test_53_chi_chu_duyet.py tests/test_46_so_duyet_va_api_chu.py`, thấy đạt.**
- [ ] **Step 5: Commit** `feat(api): /api/v5/chats (danh sách, tin, gửi, dừng, SSE không khóa) và lịch tự chạy`.

---

### Task 5: Proxy pixel-office chuyển thẳng SSE

**Files:**
- Modify: `pixel-office/server/src/vnOfficeBridge.ts` (hàm `chuyenTiep`, khoảng dòng 1454-1535)
- Create: `pixel-office/server/__tests__/vnChatSseProxy.test.ts`

**Interfaces:**
- Consumes: luồng proxy hiện có (`verifyBridgeHttpPrivilege`, `requestProvesOwner`, `stripTokenQuery`).
- Produces: khi `upstream.headers.get('content-type')` bắt đầu bằng `text/event-stream`: `reply.hijack()`, ghi `writeHead(status, {'content-type': upstreamCt, 'cache-control': 'no-cache', 'x-accel-buffering': 'no', connection: 'keep-alive'})`, chuyển từng khúc của `upstream.body` sang `reply.raw` ngay khi nhận; khi `request.raw` đóng thì `abort()` một `AbortController` đã truyền vào `fetch` (signal). Mọi kiểu nội dung khác giữ đường đệm cũ. Tiêu đề `last-event-id` của trình duyệt được chép sang Python.

- [ ] **Step 1: Viết test hỏng** theo khuôn `server/__tests__/vnOwnerHeaderProxy.test.ts` (máy chủ upstream `http.createServer` thật, app Fastify `listen` trên cổng 0 để đọc luồng bằng `fetch` thật, không dùng `inject`):
  - `streams text/event-stream chunks before upstream ends`: upstream ghi `event: tin\ndata: {"id":1}\n\n`, giữ kết nối; client `fetch('/api/v5/chats/agent%3Aseo/stream', {headers:{authorization:'Bearer TOKEN'}})` đọc được khúc đầu trong 2 giây dù upstream chưa `end()`.
  - `forwards Last-Event-ID and strips token`: upstream thấy `last-event-id: 7` và URL không chứa `token=`.
  - `aborts upstream when the browser disconnects`: client hủy đọc → sự kiện `close` của request upstream xảy ra trong 2 giây.
  - `keeps JSON responses buffered`: GET JSON vẫn trả đủ thân như cũ.
- [ ] **Step 2: Chạy `..\node_modules\.bin\vitest.cmd run __tests__/vnChatSseProxy.test.ts` trong `pixel-office/server`, thấy hỏng.**
- [ ] **Step 3: Sửa `chuyenTiep`.**
- [ ] **Step 4: Chạy lại tệp mới và `__tests__/vnOwnerHeaderProxy.test.ts __tests__/vnAnhChuProxy.test.ts __tests__/vnOfficeBridgeRosterSync.test.ts __tests__/vnQuestionBridge.test.ts`, thấy đạt; chạy `npx tsc --noEmit -p server/tsconfig.test.json` ở `pixel-office` (qua `..\node_modules\.bin\tsc.cmd` tương ứng), thấy sạch.**
- [ ] **Step 5: Commit** `feat(proxy): chuyển thẳng SSE luồng chat, chép Last-Event-ID, hủy khi trình duyệt rời`.

---

### Task 6: Lớp API chat phía web

**Files:**
- Create: `pixel-office/webview-ui/src/portal-v2/features/chat/chatApi.ts`, `useChatThread.ts`
- Create: `pixel-office/webview-ui/test/portalV2Chat.test.tsx`

**Interfaces:**
- Consumes: `getJson`, `postJson`, `normalizeNfc`, `buildStandaloneAuthHeaders` từ `@v2/api/portalApi.js`.
- Produces (`chatApi.ts`):
  - Kiểu `ChatLane = 'cli_stream' | 'desktop_chrome'`, `ChatRunStatus = 'idle' | 'running' | 'awaiting_desktop_chrome' | 'error'`, `ChatThread { thread_key; thread_type: 'agent' | 'issue'; role_slug; task_code: string | null; title; active_lane: ChatLane; run_status: ChatRunStatus; unread_count: number; last_message_at: string; has_session: boolean }`, `ChatMessage { id: number; thread_key; sender_type: 'owner' | 'agent' | 'tool' | 'system'; sender_slug; lane: ChatLane; kind: 'text' | 'tool_use' | 'tool_result' | 'status' | 'chrome_handoff' | 'error'; content; meta: Record<string, unknown>; created_at }`, `PeerReviewRow { reviewer_slug; review_round; total_score; passed; created_at }`, `IssueMeta` (các khóa ở Task 1 `issue_meta`, `peer_reviews: PeerReviewRow[]`), `ChatListResponse { ok; threads: ChatThread[]; desktop_online: boolean }`, `ChatPage { ok; thread: ChatThread; messages: ChatMessage[]; has_more: boolean; issue: IssueMeta | null; desktop_online: boolean }`, `SseEvent { event: string; id: string | null; data: string }`.
  - `CHATS_API = '/api/v5/chats'`; `agentThreadKey(slug)`, `issueThreadKey(code)`; `chatUrl(threadKey, suffix: 'messages' | 'send' | 'stop' | 'stream', query?: Record<string, string | number | undefined>)` → `` `${CHATS_API}/${encodeURIComponent(threadKey)}/${suffix}` `` + query (bỏ giá trị `undefined`).
  - `fetchChatThreads(fetchImpl?)`, `fetchChatPage(threadKey, opts: { beforeId?: number; afterId?: number; limit?: number }, fetchImpl?)` (trả `null` khi lỗi), `sendChatMessage(threadKey, body: { content: string; lane: 'auto' | ChatLane; decision_id?: string }, fetchImpl?) -> Promise<{ ok: boolean; status: number; detail: string }>` (NFC nội dung), `stopChat(threadKey, fetchImpl?)`.
  - `parseSseChunk(buffer: string): { events: SseEvent[]; rest: string }` — tách theo dòng trống (`\n\n`, chấp nhận `\r\n`), gộp nhiều dòng `data:`, bỏ dòng chú thích `:`, phần dở dang trả trong `rest`.
  - `mergeChatMessages(prev, incoming): ChatMessage[]` — bỏ trùng theo `id` (bản mới thắng), sắp `id` tăng dần.
  - `sendErrorText(status: number, detail: string): string` — 409 → `'Luồng này đang chạy, bấm Dừng rồi gửi lại.'`; 403 → `'Chỉ chủ shop gửi được: mở trang bằng link có mã.'`; 0 → `'Không kết nối được máy chủ.'`; khác → `detail` hoặc `'Gửi chưa được, thử lại sau.'`.
- Produces (`useChatThread.ts`): `useChatThread(threadKey: string | null, initialPage?: ChatPage | null)` → `{ thread, messages, issue, desktopOnline, hasMore, loading, error, sending, loadOlder(): Promise<void>, send(content: string, lane: 'auto' | ChatLane, decisionId?: string): Promise<boolean>, stop(): Promise<void> }`. Có `initialPage` thì dùng làm trạng thái đầu và không tải trang đầu. Luồng thời gian thực: `fetch(chatUrl(key, 'stream', { after_id }), { headers: buildStandaloneAuthHeaders({ Accept: 'text/event-stream' }), signal })` + `ReadableStream` reader + `parseSseChunk`; sự kiện `tin` → gộp; `trang_thai` → cập nhật `thread`; lỗi hoặc đóng luồng → hỏi `fetchChatPage(key, { afterId })` mỗi 3 000 ms; hủy hết khi đổi khóa hoặc unmount.

- [ ] **Step 1: Viết test hỏng** trong `test/portalV2Chat.test.tsx`:
  - `chatUrl encodes the thread key`: `chatUrl('agent:seo', 'messages', { after_id: 5, limit: undefined })` === `'/api/v5/chats/agent%3Aseo/messages?after_id=5'`.
  - `parseSseChunk handles partial and multi-line data`: `'id: 3\nevent: tin\ndata: {"a":\ndata: 1}\n\n: ping\n\nevent: trang'` → 1 sự kiện `{ event: 'tin', id: '3', data: '{"a":\n1}' }`, `rest === 'event: trang'`; chuỗi có `\r\n\r\n` cũng tách được.
  - `mergeChatMessages dedupes and sorts`: `[2,1]` gộp `[3,2']` → id `[1,2,3]`, bản 2 là bản mới.
  - `sendErrorText maps statuses`: 409, 403, 0 đúng ba câu trên.
  - `sendChatMessage normalizes NFC and posts lane`: `fetchImpl` giả ghi lại thân → `JSON.parse(body).content` là NFC, `lane === 'desktop_chrome'`, URL `/api/v5/chats/issue%3AT1/send`.
- [ ] **Step 2: Chạy `..\node_modules\.bin\vitest.cmd run test/portalV2Chat.test.tsx`, thấy hỏng.**
- [ ] **Step 3: Viết hai tệp.**
- [ ] **Step 4: Chạy lại, thấy đạt; `..\node_modules\.bin\eslint.cmd src/portal-v2/features/chat` sạch.**
- [ ] **Step 5: Commit** `feat(web): lớp API chat, đọc SSE bằng fetch, tự hỏi lại khi luồng đứt`.

---

### Task 7: Mô hình điều hướng, trang mặc định, chủ đề

**Files:**
- Create: `pixel-office/webview-ui/src/portal-v2/lib/portalNav.ts`
- Modify: `pixel-office/webview-ui/src/App.tsx` (khởi tạo `crmSection`, `crmTheme`, chỗ ghi `vn_v2_theme` nếu có)
- Create: `pixel-office/webview-ui/test/portalV2ThreeColumn.test.tsx`

**Interfaces:**
- Consumes: `CrmSectionId`, `CrmThemeMode` (`src/crm/crmTypes.ts`), `resolvePortalVersion` (`PortalV2App.tsx`).
- Produces (`portalNav.ts`):
  - `type PortalPageId = 'overview' | 'inbox' | 'issues' | 'routines' | 'goals' | 'org' | 'skills' | 'costs' | 'activity' | 'settings'`.
  - `type PortalView = { kind: 'page'; page: PortalPageId } | { kind: 'issue'; taskCode: string } | { kind: 'agent'; roleSlug: string } | { kind: 'project'; taskCode: string }`.
  - `PAGE_TITLES: Record<PortalPageId, string>` = `overview: 'Tổng quan'`, `inbox: 'Hộp thư'`, `issues: 'Phiếu việc'`, `routines: 'Lịch tự chạy'`, `goals: 'Mục tiêu'`, `org: 'Sơ đồ tổ chức'`, `skills: 'Kỹ năng'`, `costs: 'Chi phí & SePay'`, `activity: 'Nhật ký'`, `settings: 'Bộ não & Cài đặt'`.
  - `viewFromSection(section: CrmSectionId): PortalView` — `overview|chu → overview`, `departments → org`, `tasks → issues`, `approvals → inbox`, `reports → costs`, `knowledge_sales → settings`.
  - `sectionForView(view: PortalView): CrmSectionId` — `overview, activity → 'overview'`; `org, skills, agent → 'departments'`; `issues, routines, goals, issue, project → 'tasks'`; `inbox → 'approvals'`; `costs → 'reports'`; `settings → 'knowledge_sales'`.
  - `sameView(a: PortalView, b: PortalView): boolean`.
  - `interface Crumb { label: string; view?: PortalView }`; `breadcrumbsFor(view, lookup: { taskTitle(code: string): string | undefined; roleName(slug: string): string | undefined }): Crumb[]` — trang → `[{ label: PAGE_TITLES[page] }]`; `issue` → `[{ label: 'Phiếu việc', view: issues }, { label: '[MÃ] Tiêu đề' (không có tiêu đề thì chỉ '[MÃ]') }]`; `agent` → `[{ label: 'Nhân sự AI', view: org }, { label: tên hoặc slug }]`; `project` → `[{ label: 'Dự án', view: issues }, { label: '[MÃ] Tiêu đề' }]`.
  - `DESKTOP_MIN_WIDTH = 1024`; `resolveInitialSection(search: string, width: number): CrmSectionId` — `?ui=v1` → `'overview'`; có tham số `the` → `'chu'`; `width < 1024` → `'chu'`; còn lại `'overview'`.
  - `THEME_KEY = 'vn_v2_theme'`, `THEME_CHOSEN_KEY = 'vn_v2_theme_chon'`; `readThemePref(storage: Pick<Storage, 'getItem'> | null): { theme: CrmThemeMode; chosen: boolean }` — chỉ khi `THEME_CHOSEN_KEY === '1'` và giá trị hợp lệ thì `{ theme: giá trị, chosen: true }`, còn lại `{ theme: 'dark', chosen: false }`; lỗi storage → mặc định. `writeThemeChoice(storage: Pick<Storage, 'setItem'> | null, theme): void` ghi cả hai khóa, nuốt lỗi. `useDarkFor(section: CrmSectionId, pref: { theme; chosen }): boolean` — `'chu'` → `pref.chosen && pref.theme === 'dark'`; khác → `pref.theme === 'dark'`.
- `App.tsx`: `crmSection` khởi tạo bằng `resolveInitialSection(window.location.search, window.innerWidth)` (không có `window` → `'chu'`); `crmTheme` khởi tạo bằng `readThemePref(localStorage).theme`; bỏ mọi chỗ tự ghi `vn_v2_theme` khi chưa bấm.

- [ ] **Step 1: Viết test hỏng** trong `test/portalV2ThreeColumn.test.tsx`:
  - `maps every legacy CrmSectionId to a view and back`: với từng `overview, departments, tasks, approvals, reports, knowledge_sales`: `sectionForView(viewFromSection(s)) === s`.
  - `routes new views to the closest legacy section`: `issue → 'tasks'`, `agent → 'departments'`, `routines → 'tasks'`, `activity → 'overview'`, `skills → 'departments'`.
  - `builds breadcrumbs`: issue `T-01` tiêu đề `'Viết bài'` → nhãn `['Phiếu việc', '[T-01] Viết bài']`, phần tử đầu có `view.page === 'issues'`.
  - `chooses the initial section`: `('?the=tuan-nay', 1440) → 'chu'`, `('', 375) → 'chu'`, `('', 1023) → 'chu'`, `('', 1440) → 'overview'`, `('?ui=v1', 375) → 'overview'`.
  - `reads theme preference`: storage rỗng → `{dark, false}`; `{vn_v2_theme: 'light'}` không có cờ → `{dark, false}`; có cờ `'1'` + `'light'` → `{light, true}`; `useDarkFor('chu', {dark,false}) === false`, `useDarkFor('overview', {dark,false}) === true`, `useDarkFor('chu', {dark,true}) === true`.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết `portalNav.ts`, sửa `App.tsx`.**
- [ ] **Step 4: Chạy tệp mới cùng `test/portalV2ChuHome.test.tsx test/portalV2TuanNay.test.tsx test/portalV2NhanAi.test.tsx test/portalV2MotChoDuyet.test.tsx`, thấy đạt.**
- [ ] **Step 5: Commit** `feat(web): mô hình điều hướng PortalView, trang mặc định theo màn hình, chủ đề tối mặc định`.

---

### Task 8: Bảng màu tối và thanh bên 5 khối

**Files:**
- Modify: `pixel-office/webview-ui/src/portal-v2/styles/portal-v2.css` (khối `.vn-v2-portal.dark …` dòng 126-188)
- Modify: `pixel-office/webview-ui/src/portal-v2/components/layout/PortalSidebar.tsx`
- Modify: `pixel-office/webview-ui/test/portalV2ThreeColumn.test.tsx`; test cũ nào render `PortalSidebar` với props cũ (`test/portalV2AdaptiveShell.test.tsx`) thì đổi sang props mới

**Interfaces:**
- Consumes: Task 6 `ChatThread`; Task 7 `PortalView`, `sameView`; `CompanySwitcher`; `collapsible.tsx`; `RosterRoleItem`, `OfficeTaskItem`, `OnboardingStepItem`.
- Produces: `PortalSidebarProps { activeView: PortalView; onNavigate(view: PortalView): void; onNewIssue(): void; onOpenCommand(): void; viewLayout: CrmViewLayout; onViewLayoutChange(next: CrmViewLayout): void; onOpenOnboarding(): void; onOpenCreateCompany?(): void; workspaces; activeCompanySlug; switchingCompany?; onSwitchCompany(slug): void; roster: readonly RosterRoleItem[]; projects: readonly OfficeTaskItem[]; onboarding?: readonly OnboardingStepItem[]; chatThreads: Readonly<Record<string, ChatThread>>; onAddAgent(): void; onAddProject(): void; badges: { inboxCount: number; openTasksCount: number } }`.
  - Bố cục và `data-testid`: Header = `CompanySwitcher` + nút tìm `sidebar-search-btn` (gọi `onOpenCommand`). Khối thao tác nhanh không tiêu đề: `sidebar-new-issue` ("Giao việc mới"), `sidebar-nav-overview` ("Tổng quan"), `sidebar-nav-inbox` ("Hộp thư" + badge `inboxCount`). Nhóm `sidebar-group-work` tiêu đề "CÔNG VIỆC" đóng/mở: `sidebar-nav-issues` ("Phiếu việc" + badge `openTasksCount`), `sidebar-nav-routines` ("Lịch tự chạy" + badge chữ `24/7`), `sidebar-nav-goals` ("Mục tiêu"). Nhóm `sidebar-group-projects` "DỰ ÁN" có nút `+` (`sidebar-add-project`): dòng cố định `sidebar-project-onboarding` ("Khởi tạo công ty", chấm tím, tiến độ `x/10` từ `onboarding` bước `done`; bấm → `onOpenOnboarding`), rồi mỗi phiếu `ticket_type === 'phong'` → `sidebar-project-<mã>` (chấm màu theo trạng thái: `done` xanh lá, `in_progress` xanh dương, `awaiting_*` vàng, còn lại xám) → `onNavigate({kind:'project', taskCode})`. Nhóm `sidebar-group-agents` "NHÂN SỰ AI" có `+` (`sidebar-add-agent`): vai `active !== false` → `sidebar-agent-<slug>` (tên `display_name`), chấm sáng `sidebar-agent-running-<slug>` khi `chatThreads['agent:<slug>']?.run_status === 'running'`, badge `sidebar-agent-unread-<slug>` khi `unread_count > 0` → `onNavigate({kind:'agent', roleSlug})`. Nhóm "CÔNG TY": `sidebar-nav-org` ("Sơ đồ tổ chức"), `sidebar-nav-skills` ("Kỹ năng"), `sidebar-nav-costs` ("Chi phí & SePay"), `sidebar-nav-activity` ("Nhật ký"), `sidebar-nav-settings` ("Bộ não & Cài đặt"). `SidebarFooter`: `sidebar-pip-btn` ("PiP 2D/3D", gọi `onViewLayoutChange(viewLayout === 'crm_pip' ? 'crm' : 'crm_pip')`) và `sidebar-spatial-btn` ("Văn phòng 2D / 3D", gọi `onViewLayoutChange('spatial')`). Giữ dải đóng trên điện thoại với `mobile-sidebar-close-btn` và `data-testid="v2-portal-sidebar"`. Mục đang chọn theo `sameView`. Bấm mục trên điện thoại thì đóng sheet (`setOpenMobile(false)`).
  - CSS tối: `--background: #0b0b0d`; `--card`, `--popover`, `--sidebar: #111114`; `--border` và `--sidebar-border: rgb(255 255 255 / 8%)`; `--input: rgb(255 255 255 / 10%)`; `--muted: #17171b`; `--accent`, `--sidebar-accent: #1c1c21`; `--secondary: #1a1a1f`; `--foreground: #ededef`; `--muted-foreground: #8b8b93`; giữ `--primary` tím và các biến `--org-*`. Bề rộng thanh bên `--sidebar-width: 14.5rem` đặt ở `SidebarProvider` (Task 9).

- [ ] **Step 1: Viết test hỏng** (render `<SidebarProvider><PortalSidebar …/></SidebarProvider>` bằng `renderToStaticMarkup`, roster 2 vai `seo` + `noi-dung` (một vai `active: false` thứ ba), 1 phiếu `phong` mã `P-1`, `chatThreads` có `agent:seo` `running` và `unread_count: 3`):
  - `renders the five Paperclip sidebar blocks`: chứa `v2-portal-sidebar`, `mobile-sidebar-close-btn`, `sidebar-search-btn`, `sidebar-new-issue`, `sidebar-nav-inbox`, `sidebar-group-work`, `sidebar-nav-routines`, `24/7`, `sidebar-group-projects`, `sidebar-project-onboarding`, `sidebar-project-P-1`, `sidebar-group-agents`, `sidebar-agent-seo`, `sidebar-nav-org`, `sidebar-nav-costs`, `sidebar-nav-settings`; theo đúng thứ tự xuất hiện Giao việc mới < CÔNG VIỆC < DỰ ÁN < NHÂN SỰ AI < CÔNG TY.
  - `marks running agents and unread counts`: có `sidebar-agent-running-seo`, `sidebar-agent-unread-seo` kèm `3`; không có `sidebar-agent-running-noi-dung`; vai không hoạt động không hiện.
  - `keeps 2D/3D switches in the footer`: có `sidebar-pip-btn` "PiP 2D/3D" và `sidebar-spatial-btn` "Văn phòng 2D / 3D".
  - `dark tokens follow Paperclip`: đọc `portal-v2.css` → khối dark chứa `--background: #0b0b0d` và `--sidebar: #111114`; `test/portalV2CssIsolation.test.ts` vẫn đạt.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết lại `PortalSidebar.tsx`, sửa CSS.** (Task này chưa nối vào `PortalV2App`; nếu `tsc -b` báo `PortalV2App` gọi props cũ, sửa tạm chỗ gọi cho đủ props mới với giá trị mặc định; Task 9 nối thật.)
- [ ] **Step 4: Chạy tệp mới và `test/portalV2AdaptiveShell.test.tsx test/portalV2CssIsolation.test.ts`, thấy đạt; `tsc -b` sạch.**
- [ ] **Step 5: Commit** `feat(web): thanh bên 5 khối kiểu Paperclip và bảng màu tối #0b0b0d/#111114`.

---

### Task 9: Khung 3 cột: thanh breadcrumb, cột thuộc tính, nối `PortalV2App`

**Files:**
- Rename + modify: `portal-v2/components/layout/PortalHeader.tsx` → `BreadcrumbBar.tsx` (`git mv`)
- Create: `portal-v2/components/layout/PropertiesPanel.tsx`
- Modify: `portal-v2/PortalV2App.tsx`
- Modify: `pixel-office/webview-ui/test/portalV2ThreeColumn.test.tsx`, `test/portalV2AppAndModules.test.tsx` (chỉ đổi kỳ vọng nhãn `'Mini 2D/3D'` thành `'PiP 2D/3D'`), mọi import `PortalHeader` trong `src` và `test`

**Interfaces:**
- Consumes: Task 6 (`fetchChatThreads`, `ChatThread`), Task 7 (`PortalView`, `viewFromSection`, `sectionForView`, `breadcrumbsFor`, `readThemePref`, `writeThemeChoice`, `useDarkFor`), Task 8 (`PortalSidebar`); `Sheet` (`components/ui/sheet.tsx`).
- Produces:
  - `BreadcrumbBar` (props của `PortalHeaderProps` cũ, bỏ `sectionTitle`, thêm `crumbs: Crumb[]`, `onNavigate(view: PortalView): void`, `propertiesAvailable: boolean`, `propertiesOpen: boolean`, `onToggleProperties(): void`). Cao `h-11`, viền dưới 1px. Trái: `SidebarTrigger` + crumbs (`data-testid="breadcrumb-crumb-<i>"`, crumb có `view` là nút gọi `onNavigate`). Phải: các nút cũ giữ `data-testid` (`crm-pending-questions-btn`, `crm-layout-pure-btn`, `crm-layout-pip-btn` nhãn "PiP 2D/3D", `crm-layout-spatial-btn` nhãn "Văn phòng 2D / 3D", `crm-mobile-pip-toggle`), nút Sáng/Tối, Làm mới, `breadcrumb-properties-toggle` (chỉ khi `propertiesAvailable`). Gốc `data-testid="breadcrumb-bar"`. `CommandDialog` và phím Ctrl/Cmd+K giữ nguyên. File cũng `export { BreadcrumbBar as PortalHeader }` và `export type { BreadcrumbBarProps as PortalHeaderProps }`.
  - `PropertiesPanel({ open, onOpenChange, title, docked, children }: { open: boolean; onOpenChange(open: boolean): void; title: string; docked: boolean; children: ReactNode })` — `docked`: `<aside data-testid="properties-panel">` rộng 320px khi mở, 0 khi đóng (`transition-[width] duration-200`), nền `bg-sidebar`, viền trái 1px, đầu cột có tiêu đề và nút × `properties-close-btn`; luôn giữ trong DOM. Không `docked`: `Sheet` bên phải (`SheetContent` rộng `w-[320px] max-w-[92vw]`, `data-testid="properties-sheet"`).
  - `PortalV2Context` thêm hai trường tùy chọn `onOpenIssue?: (taskCode: string) => void` và `onOpenAgentChat?: (roleSlug: string) => void` (không đổi trường cũ). `PortalV2AppProps` không đổi.
  - `PortalV2App`: trạng thái `view: PortalView` (khởi tạo `viewFromSection(activeSection)`); khi `activeSection` đổi từ ngoài và `sectionForView(view) !== activeSection` → `setView(viewFromSection(activeSection))`; `navigate(view)` đặt view và gọi `setActiveSection(sectionForView(view))` khi khác. `refreshAll` thêm `fetchChatThreads()` → `chatThreads: Record<thread_key, ChatThread>` và `desktopOnline`. `SidebarProvider` có `style={{ '--sidebar-width': '14.5rem' }}`. Cột giữa `flex-1 min-w-0`: `BreadcrumbBar` + `<main>` cuộn riêng (giữ `TeamOpenBanner`, `DesktopWaitBanner`, banner lệnh CEO). Cột phải `PropertiesPanel` (`docked` khi `viewport.width >= 1024`; tiêu đề "Thuộc tính"); chỉ có nội dung khi view là `issue`/`agent` (Task 10, 11 cắm vào; task này để chỗ cắm trả `null`). Mở/đóng cột phải nhớ trong state `propertiesOpen` (mặc định mở). Bảng nội dung theo view: trang cũ dùng component cũ (`overview` → `OverviewPage`, `org` → `WorkforcePage`, `issues` → `TasksPage`, `inbox` → `ApprovalsPage` tạm (Task 12 thay), `costs` → `FinanceReportsPage`, `settings` → `KnowledgeBackupPage`); view chưa có màn (routines, goals, skills, activity, project, issue, agent) tạm hiện một khối `data-testid="portal-view-pending"` với tiêu đề crumb cuối (Task 10–12 thay). Trang `chu` giữ y nguyên nhánh hiện có. `MobileBottomNav` giữ nguyên props và vị trí. Lớp `dark` của gốc dùng `useDarkFor(activeSection, pref)`; nút đổi chủ đề gọi `writeThemeChoice` và đặt `chosen = true`; effect chỉ còn đặt thuộc tính `data-vn-v2*` trên `html`/`body` (theme hiệu lực), không ghi storage.

- [ ] **Step 1: Viết test hỏng:**
  - `renders the 3-column desktop shell for admin sections`: `renderToStaticMarkup(<PortalV2App activeSection="tasks" viewLayout="crm" onViewLayoutChange={vi.fn()} onJumpToAgentDesk={vi.fn()} />)` chứa `v2-portal-sidebar`, `breadcrumb-bar`, `Phiếu việc`, `v2-mobile-bottom-nav`, `crm-layout-pip-btn`, `PiP 2D/3D`, `Văn phòng 2D / 3D`.
  - `keeps the owner home page standalone`: `activeSection="chu"` → chứa `chu-home`, không chứa `breadcrumb-bar`, không chứa `v2-portal-sidebar`.
  - `admin shell is dark by default, owner page is not`: `activeSection="overview"` không truyền `theme` → gốc `crm-app-shell` có lớp `dark`; `activeSection="chu"` → không có lớp `dark`.
  - `PropertiesPanel docks at 320px with a close button`: `renderToStaticMarkup(<PropertiesPanel open docked title="Thuộc tính" onOpenChange={vi.fn()}>x</PropertiesPanel>)` chứa `properties-panel`, `width:320px`, `properties-close-btn`; `open={false}` → `width:0px`.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết `BreadcrumbBar.tsx`, `PropertiesPanel.tsx`, nối `PortalV2App.tsx`, sửa import và kỳ vọng nhãn ở test cũ.**
- [ ] **Step 4: Chạy toàn bộ `test/portalV2*.test.tsx test/crm*.test.tsx`, thấy đạt; `tsc -b` và eslint `src/portal-v2` sạch.**
- [ ] **Step 5: Commit** `feat(web): khung 3 cột (breadcrumb mảnh, cột thuộc tính 320px) cho trang quản trị trên máy tính`.

---

### Task 10: Màn chat nhân sự và cột thuộc tính nhân sự

**Files:**
- Create: `portal-v2/features/chat/ChatThreadView.tsx`, `portal-v2/features/chat/AgentChatView.tsx`, `portal-v2/features/properties/AgentProperties.tsx`
- Modify: `portal-v2/PortalV2App.tsx` (cắm view `agent` và cột phải)
- Modify: `pixel-office/webview-ui/test/portalV2Chat.test.tsx`

**Interfaces:**
- Consumes: Task 6 (`useChatThread`, kiểu, `sendErrorText`), Task 9 (chỗ cắm), `extractSeatUid`, `formatRoleDisplayName` (nếu cần), `TrustRosterItem`.
- Produces:
  - `ChatThreadView({ threadKey, initialPage, emptyHint, className }: { threadKey: string; initialPage?: ChatPage | null; emptyHint?: string; className?: string })`: danh sách tin (`data-testid` theo `sender_type`: `chat-msg-owner`, `chat-msg-agent`, `chat-msg-tool`, `chat-msg-system`; tin `kind === 'chrome_handoff'` thêm `chat-msg-chrome`; `kind === 'error'` tô đỏ; `tool_use`/`tool_result` hiện gọn trong `<details>`; nhãn làn "Làn 2 · Chrome" trên tin `lane === 'desktop_chrome'`), nút "Xem tin cũ hơn" khi `hasMore` (`chat-load-older`), dòng trạng thái `chat-run-status` ("Đang chạy…" / "Chờ Claude Desktop làm trong Chrome" / "Lượt trước lỗi"), khung nhập cố định đáy `chat-composer` gồm textarea, công tắc làn `chat-lane-toggle` (hai nút "Làn 1 · CLI" `chat-lane-cli` và "Làn 2 · Chrome" `chat-lane-desktop`; mặc định gửi `lane: 'auto'`, chọn Làn 2 thì gửi `'desktop_chrome'`), nút `chat-send-btn` (tắt khi đang chạy hoặc ô trống), nút `chat-stop-btn` chỉ khi `run_status === 'running'`, câu lỗi `chat-send-error`. Enter gửi, Shift+Enter xuống dòng.
  - `AgentChatView({ roleSlug, role, thread, initialPage })`: đầu trang tên vai + phòng ban + chấm trạng thái, thân là `ChatThreadView` cho `agent:<slug>`. `data-testid="agent-chat-view"`.
  - `AgentProperties({ roleSlug, role, trust, thread, desktopOnline, onJumpToAgentDesk })`: hàng `Trạng thái trực` (Đang chạy / Chờ Desktop / Lỗi / Rảnh theo `thread.run_status`), `Kết nối Claude Desktop` (Online / Chờ bật), `Phòng ban` (`role.department_name`), `Mô hình` (Opus / Sonnet / Haiku suy từ `role.model`, không rõ thì nguyên văn), `Thang tin cậy` (`Lv.${trust.trust_level}` + `trust_label`), `Kỹ năng` (chip từ `role.default_skills`), nút `agent-jump-desk-btn` "Xem bàn làm việc 2D/3D ↗" gọi `onJumpToAgentDesk(roleSlug, extractSeatUid(role?.visual_profile))`. `data-testid="agent-properties"`.
  - `PortalV2App`: view `agent` → `AgentChatView`; cột phải → `AgentProperties` (trust lấy từ `v4State.trust_roster` theo `agent_slug`); `ctx.onOpenAgentChat = (slug) => navigate({kind:'agent', roleSlug: slug})`.

- [ ] **Step 1: Viết test hỏng:**
  - `ChatThreadView renders every sender type and chrome handoff`: `initialPage` có 5 tin (owner text, agent text, tool `tool_use`, system `chrome_handoff` `lane: 'desktop_chrome'`, system `error`), `run_status: 'running'` → chứa `chat-msg-owner`, `chat-msg-agent`, `chat-msg-tool`, `chat-msg-chrome`, `chat-msg-system`, `Làn 2 · Chrome`, `chat-stop-btn`, `chat-composer`, `chat-lane-desktop`, `Đang chạy`.
  - `ChatThreadView hides stop when idle`: `run_status: 'idle'` → không chứa `chat-stop-btn`.
  - `AgentProperties shows desk jump and Claude Desktop state`: role `model: 'claude-opus-…'`, `desktopOnline: false` → chứa `agent-properties`, `Opus`, `Chờ bật`, `Lv.3`, `agent-jump-desk-btn`, `Xem bàn làm việc 2D/3D`.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết ba component, cắm vào `PortalV2App`.**
- [ ] **Step 4: Chạy `test/portalV2Chat.test.tsx test/portalV2ThreeColumn.test.tsx test/portalV2CeoChat.test.tsx`, thấy đạt; `tsc -b`, eslint sạch.**
- [ ] **Step 5: Commit** `feat(web): chat 1-1 với từng nhân sự AI (SSE, dừng, chọn làn) và cột thuộc tính nhân sự`.

---

### Task 11: Chi tiết phiếu ở cột giữa và cột thuộc tính phiếu

**Files:**
- Create: `portal-v2/features/issues/IssueDetailView.tsx`, `portal-v2/features/properties/IssueProperties.tsx`
- Modify: `portal-v2/features/tasks/TasksPage.tsx` (bấm phiếu → `ctx.onOpenIssue` khi có), `portal-v2/components/kanban/KanbanBoard.tsx` nếu thẻ Kanban tự mở Credenza, `portal-v2/PortalV2App.tsx`
- Modify: `pixel-office/webview-ui/test/portalV2Chat.test.tsx`

**Interfaces:**
- Consumes: Task 6, Task 10 (`ChatThreadView`), `ExecutiveMarkdownReader({ markdown, onNavigatePath? })`, `TaskFilesPanel({ files })` + `fetchTaskFiles(code, signal)`, `postJson`, `sendChatMessage`, `extractSeatUid`.
- Produces:
  - `IssueDetailView({ taskCode, task, initialPage, files })` (`files?: TaskFiles | null` để test truyền sẵn; không truyền thì tự `fetchTaskFiles`): `data-testid="issue-detail"`; đầu trang `[MÃ] Tiêu đề` + chip trạng thái; thân `issue-doc` = `ExecutiveMarkdownReader` với `draft_output` (từ `task` hoặc `initialPage.issue`; trống thì câu "Phiếu chưa có bản nháp.") rồi `TaskFilesPanel` (ảnh và `.mp4` hiện ngay trong bài); khối `issue-timeline`: "Giao việc" (`delegated_by` → `assignee_slug`), "Tự chấm" (`self_check_passed`), mỗi dòng `peer_reviews` → `issue-timeline-review-<review_round>` "Chấm chéo vòng N: reviewer · total/10 · Đạt/Chưa đạt"; dưới cùng `ChatThreadView` của `issue:<mã>` (khung nhập cố định đáy).
  - `IssueProperties({ task, issue, thread, desktopOnline, onJumpToAgentDesk, onOpenAgent, onDone })`: hàng `Trạng thái` (chấm màu), `Mức ưu tiên / Làn Đỏ` ("Làn Đỏ" khi `requires_ceo_approval`), `Kỹ năng`, `Phụ trách` (nút `issue-assignee-link` → `onOpenAgent(assignee_slug)`), `Người chấm & Điểm` (`reviewer_slug` + `review_score`/10), `Dự án` (`parent_task_code`), `Ngân sách` (`budget_vnd` định dạng `vi-VN` + " ₫"), `Người tạo` (`delegated_by`), `Bắt đầu` (`created_at`), `Hoàn thành` (`updated_at` khi `status === 'done'`), `Cập nhật` (`updated_at`). Nút: `issue-action-approve` "Duyệt" → `POST /api/v4/tasks/{mã}/ceo-verdict {verdict:'DUYỆT'}`; `issue-action-revise` "Yêu cầu sửa" (cần ghi chú, ô `issue-revise-note`) → `{verdict:'SỬA', note}`; `issue-action-reject` "Bác bỏ" → `{verdict:'BÁC BỎ'}`; `issue-action-chrome` "🌐 Giao Claude Desktop đăng qua Chrome" → `sendChatMessage('issue:<mã>', { content: '/dang-da-kenh-tu-dong <mã>', lane: 'desktop_chrome' })`, cạnh đó `issue-desktop-status` "Claude Desktop: Online"/"Claude Desktop: Chờ bật"; `issue-action-evidence` "Dán link nghiệm thu" → ô `issue-evidence-url` + nút gửi `POST /api/v4/tasks/{mã}/complete-ops {evidence_url, operator_note}` chỉ khi `status === 'awaiting_ops'`, còn lại tắt kèm câu "Phiếu chưa ở bước chờ nghiệm thu."; `issue-jump-desk-btn` "Xem bàn làm việc 2D/3D ↗" → `onJumpToAgentDesk(assignee_slug, seatUid của vai)`. Lỗi API hiện tại chỗ (`issue-action-error`); xong thì `onDone()` (làm mới dữ liệu).
  - `TasksPage`: khi `ctx.onOpenIssue` có, bấm một phiếu (dòng bảng, thẻ Kanban) gọi `ctx.onOpenIssue(task_code)` thay vì mở Credenza; không có thì giữ Credenza cũ.
  - `PortalV2App`: view `issue` → `IssueDetailView`; cột phải → `IssueProperties`; `ctx.onOpenIssue = (code) => navigate({kind:'issue', taskCode: code})`.

- [ ] **Step 1: Viết test hỏng:**
  - `IssueDetailView renders document, timeline and the issue thread`: `initialPage.issue` có `draft_output: '# Bài viết\n\nNội dung'`, 1 `peer_reviews` vòng 1 điểm 9, `files: { ket_qua: [], lam_viec: [], noi_dung: '', thu_muc: '' }` → chứa `issue-detail`, `issue-doc`, `Bài viết`, `issue-timeline-review-1`, `9/10`, `chat-composer`.
  - `IssueProperties offers the owner actions and Chrome hand-off`: `desktopOnline: true`, `status: 'awaiting_ceo'` → chứa `issue-action-approve`, `issue-action-revise`, `issue-action-reject`, `issue-action-chrome`, `Giao Claude Desktop đăng qua Chrome`, `Claude Desktop: Online`, `issue-action-evidence`, `issue-jump-desk-btn`; với `status: 'awaiting_ops'` thì ô `issue-evidence-url` không có thuộc tính `disabled`.
  - `TasksPage opens IssueDetail instead of a modal when the shell provides onOpenIssue`: render `TasksPage` với `ctx.onOpenIssue` → HTML không chứa `data-credenza-mode` (không có Credenza đang mở) và vẫn có danh sách phiếu (kiểm bằng một mã phiếu trong ctx).
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết hai component, sửa `TasksPage`/`KanbanBoard`, cắm vào `PortalV2App`.**
- [ ] **Step 4: Chạy `test/portalV2*.test.tsx`, thấy đạt; `tsc -b`, eslint sạch.**
- [ ] **Step 5: Commit** `feat(web): đọc phiếu toàn trang ở cột giữa, dòng thời gian chấm 5×2=10, cột thuộc tính và nút duyệt`.

---

### Task 12: Các trang còn lại của thanh bên

**Files:**
- Create: `portal-v2/features/inbox/InboxPage.tsx`, `portal-v2/features/routines/RoutinesPage.tsx`, `portal-v2/features/goals/GoalsPage.tsx`, `portal-v2/features/projects/ProjectView.tsx`, `portal-v2/features/activity/ActivityPage.tsx`, `portal-v2/features/skills/SkillsPage.tsx`
- Modify: `portal-v2/PortalV2App.tsx` (thay khối `portal-view-pending`)
- Modify: `pixel-office/webview-ui/test/portalV2ThreeColumn.test.tsx`

**Interfaces:**
- Consumes: `PortalV2Context` (`v4State.tasks`, `pendingQuestions`, `skillsCatalog`, `skillProposals`, `onOpenIssue`, `onOpenSkillDoc`), `ApprovalsPage`, `useWorkFlow` + `WorkFlowFeed`, `getJson`.
- Produces (mỗi trang nhận `{ ctx: PortalV2Context }`, ProjectView thêm `taskCode`):
  - `InboxPage`: `data-testid="inbox-page"`, tiêu đề "Hộp thư" + tổng đếm `inbox-total` = số phiếu `status === 'awaiting_ceo'` + `pending_decisions_count` + `pendingQuestions.length`; khối "Phiếu chờ chủ duyệt" mỗi phiếu `inbox-task-<mã>` → `ctx.onOpenIssue`; bên dưới `<ApprovalsPage ctx />` (giữ trọn Làn Đỏ và câu hỏi). Badge `inboxCount` của thanh bên dùng cùng công thức (xuất `inboxCountOf(ctx-like): number` từ tệp này).
  - `RoutinesPage`: `data-testid="routines-page"`, badge `24/7`; `getJson('/api/v5/lich-tu-chay')` → bảng mỗi dòng `routine-<ma>` (giờ tách từ `mo_ta` nếu có dạng `HH:MM`, vai, kỹ năng, mô tả) và khối "Vòng tuần Fanpage" liệt kê `vong_tuan`; câu ghi chú "Lịch chạy bằng Windows Task Scheduler; sửa lịch chưa làm trên web."
  - `GoalsPage`: `data-testid="goals-page"`; gom `v4State.tasks` theo `goal_title` → mỗi mục tiêu `goal-<chỉ số>` có thanh tiến độ `done/tổng`, danh sách phiếu bấm được (`onOpenIssue`); nút "Giao mục tiêu 6 dòng" → `ctx.onNavigateSection('tasks')`.
  - `ProjectView({ ctx, taskCode })`: `data-testid="project-view"`; phiếu dự án + các phiếu `parent_task_code === taskCode` (bấm → `onOpenIssue`).
  - `ActivityPage`: `data-testid="activity-page"`; dùng `useWorkFlow()` và `WorkFlowFeed` mở sẵn.
  - `SkillsPage`: `data-testid="skills-page"`; bảng kỹ năng từ `ctx.skillsCatalog` (tên, mô tả, vai) với nút mở tài liệu → `ctx.onOpenSkillDoc`; khối đề xuất `rieng-cong-ty.md` đang chờ từ `ctx.skillProposals` với nút "Xem ở Hộp thư" → điều hướng `inbox`.
  - Thanh bên: `onNewIssue` → trang `issues`; `onAddProject` → trang `issues`; `onAddAgent` → trang `org`.

- [ ] **Step 1: Viết test hỏng** (ctx giả như `test/portalV2AppAndModules.test.tsx` dựng):
  - `Inbox gathers awaiting tickets, decisions and questions`: 1 phiếu `awaiting_ceo` mã `T-9`, `pending_decisions_count: 2`, 1 câu hỏi → chứa `inbox-page`, `inbox-task-T-9`, `inbox-total` kèm `4`; `inboxCountOf` trả 4.
  - `Routines, Goals, Project, Activity and Skills pages render`: mỗi trang chứa `data-testid` của mình; Goals có `goal-0` và tỉ lệ dạng `1/2` khi một trong hai phiếu `done`; ProjectView `P-1` liệt kê phiếu con `T-2`.
- [ ] **Step 2: Chạy, thấy hỏng.**
- [ ] **Step 3: Viết sáu trang, cắm vào `PortalV2App`, nối badge `inboxCount`.**
- [ ] **Step 4: Chạy `test/portalV2*.test.tsx test/crm*.test.tsx`, thấy đạt; `tsc -b`, eslint sạch.**
- [ ] **Step 5: Commit** `feat(web): Hộp thư, Lịch tự chạy, Mục tiêu, Dự án, Nhật ký, Kỹ năng trong khung 3 cột`.

---

### Task 13: Tương thích, dựng và kiểm toàn bộ

**Files:**
- Modify (nếu cần): tệp bị test hoặc dựng báo lỗi; `pixel-office/dist` không commit nếu `.gitignore` bỏ qua (kiểm `git status`).

- [ ] **Step 1: Web toàn bộ** — `cd pixel-office/webview-ui; ..\node_modules\.bin\vitest.cmd run` → 0 lỗi (con số trước đợt này: 678 đạt).
- [ ] **Step 2: Lint web** — `..\node_modules\.bin\eslint.cmd src` → 0 lỗi (cảnh báo cũ `App.tsx` được phép).
- [ ] **Step 3: Dựng web** — `npm run build` trong `pixel-office/webview-ui` → 0 lỗi TypeScript/bundler.
- [ ] **Step 4: Dựng gốc** — `npm run build` trong `pixel-office` (asyncapi, check-types, lint, esbuild, webview) → 0 lỗi; `dist/cli.js` mới hơn mọi tệp `server/src` đã sửa.
- [ ] **Step 5: Python toàn bộ chạy nền** — lệnh pytest ở Global Constraints với `tests` (khoảng 10 phút) → 0 lỗi (trước đợt này: 1038 đạt); xong thì `git checkout -- verification/screenshots`.
- [ ] **Step 6: Kiểm tay bằng mắt** — nếu dựng được máy chủ thử: mở cổng ở 1440px thấy 3 cột tối; ở 375px thấy trang `chu` và thanh đáy; ghi kết quả (hoặc lý do không kiểm được) vào báo cáo.
- [ ] **Step 7: Commit** các sửa (nếu có) `fix: giữ tương thích sau khung 3 cột` với đúng tệp.
