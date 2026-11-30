# Văn phòng trực quan

Tài liệu này dành cho chủ dự án và đội phát triển gói `all1-company`. Nó trả lời: vì sao cần một văn phòng nhìn thấy được, đã xét những phương án nào, bản này dùng gì, nối với app Claude Desktop ra sao, còn thiếu gì, và đi tiếp lên 3D bằng đường nào.

Tình trạng: mọi điều dưới đây lấy từ việc đọc mã nguồn và tài liệu ngày 2026-11-29. **Chưa có gì được chạy thử trên máy thật.** Mục 10 liệt kê từng thứ chưa thử. Mục 11 ghi nơi đã đọc.

Skill tương ứng: `plugins/all1-company/skills/van-phong/SKILL.md`. File đi kèm: `plugins/all1-company/templates/van-phong/`.

## 1. Vì sao cần

- **Chủ chỉ thấy CEO.** Trong chat, chủ nói chuyện với CEO AI. Nhân sự là agent con, chạy khuất phía sau. Chủ không rành kỹ thuật khó hình dung "đội" đang làm gì. (Từ bản 0.10.0, mỗi nhân sự là một đoạn chat có tên trong nhóm của phòng trên thanh bên, và tự sinh tác vụ của mình ngay dưới đoạn chat đó; phần dưới viết cho bản trước và chưa được kiểm lại với mô hình mới.)
- **App đã có danh sách, chưa có không gian.** App Claude Desktop có ngăn Background tasks liệt kê agent con đang chạy. Đó là một danh sách chữ. Văn phòng cho cái nhìn một liếc mắt: ai đang gõ, ai đang chờ duyệt.
- **Dễ giải thích mô hình.** Khi giới thiệu gói cho một doanh nghiệp, một căn phòng có CEO và các phòng ban dễ hiểu hơn sơ đồ agent.
- **Thấy chỗ kẹt sớm.** Nhân vật cần chủ duyệt quyền có bong bóng báo. Chủ không phải lướt lại chat để tìm.

Văn phòng là thứ để xem. Nó không giao việc, không thay bảng việc trong `brain/tasks/`, và không phải nguồn dữ kiện của công ty.

## 2. Các phương án đã xét

Số sao, giấy phép và ngày đẩy mã gần nhất kiểm bằng `gh api repos/<chủ>/<tên>` ngày 2026-11-29. Không kho nào ở trạng thái lưu trữ.

| Phương án | Sao | Giấy phép | Đẩy mã gần nhất | Nối với Claude Code thế nào | Nhận xét |
|---|---|---|---|---|---|
| `pixel-agents-hq/pixel-agents` | 10.457 | MIT | 2026-11-29 | Hook của Claude Code, và đọc file phiên trong `~/.claude/projects/` | 2D pixel. Chạy bằng `npx`. Chạy trên Windows theo README. **Chọn cho bản này** |
| `Charonyuu/whatsmyagentdoing` | 411 | MIT | 2026-11-17 | Chỉ đọc file phiên, không cần hook | 2D và 3D. Cài bằng `git clone` thành skill cá nhân, gõ `/myoffice`. Cần Node 18. **Dự phòng** |
| `iamlukethedev/Claw3D` | 2.497 | MIT | 2026-11-04 | Không nối thẳng. Cần một cổng nối: OpenClaw, Hermes, hoặc một nguồn HTTP tự viết | 3D đẹp, có trình dựng văn phòng. Phải viết phần nối |
| `andyluu98/vn-ai-agent-office` | 6 | MIT | 2026-06-25 | Có bộ nối Claude Code: mỗi agent là một lần gọi `claude -p` | Bản Việt hoá của Claw3D. Kho nhỏ, ít hoạt động. Bộ nối tự chạy Claude Code riêng, không soi phiên của app |
| `JuniorXcoder/hermes-virtual-office` | 176 | MIT | 2026-10-09 | Không. Gắn với nền Hermes qua lệnh `hermes` | 3D, có bàn theo bộ phận, phòng CEO, phòng họp, bảng Kanban. Gần ý tưởng phòng ban nhất, nhưng chỉ dùng được khi công ty chạy trên Hermes |
| Tự viết viewer 3D mỏng bằng React Three Fiber | Không có | Của mình | Không có | Nhận sự kiện hook, đọc `brain/tasks/` | Đúng mô hình công ty nhất. Tốn công viết và nuôi. Chưa làm |

Ba kho đã loại. Tên chủ kho tìm theo tên kho, lấy kết quả nhiều sao nhất:

| Kho | Sao | Giấy phép | Đẩy mã gần nhất | Lý do loại | Nơi thấy |
|---|---|---|---|---|---|
| `Nearcyan/vibecraft` | 1.474 | MIT | 2026-01-18 | Không chạy trên Windows | README của kho, dòng 19: hook cần bash |
| `ringhyacinth/Star-Office-UI` | 7.599 | Mã MIT, hình riêng | 2026-03-11 | Hình vẽ cấm dùng thương mại | README của kho, dòng 248 đến 251 |
| `outworked/outworked` | 395 | GPL-3.0 | 2026-04-01 | Giấy phép GPL-3.0, không hợp để ghép vào gói. Nền chính là macOS | README của kho, dòng 26 và 587 |

Ghi chú về `whatsmyagentdoing`, theo README của kho: nó mở trong trình duyệt của máy, cổng mặc định 4545; có cờ `--no-open`; đọc được phiên của Claude Code từ CLI, app và IDE; tự cập nhật bằng `git pull` trừ khi đặt `WMAD_NO_UPDATE_CHECK=1`. README không nói rõ nó có hiện agent con thành nhân vật riêng hay không: chưa xác minh.

## 3. Pixel Agents: những điều đã xác minh

Bản đã đọc: 1.6.0, commit `4dd14d6` trên nhánh `main`, phát hành 2026-11-10. Bản 1.6.0 cũng là bản mới nhất trên npm.

| Điều | Giá trị | Nơi thấy trong kho |
|---|---|---|
| Lệnh chạy độc lập | `npx pixel-agents` | `README.md:27,76`, `package.json:32-34` |
| Node tối thiểu | 20 | `package.json:18-21`, `README.md:54` |
| Hệ điều hành | Windows, Linux, macOS | `README.md:55` |
| Mọi cờ của lệnh | `--port`, `-p`, `--host`, `--allowed-host`, `--rotate-token`, `--no-terminal`, `--pty-host`, `--pty-host-socket`, `--help` | `server/src/cli.ts:83-157` |
| Cổng mặc định | Không có cổng cố định. Hệ điều hành cấp một cổng trống | `cli.ts:58-60,138`, `httpServer.ts:133` |
| Địa chỉ nghe mặc định | `127.0.0.1` | `cli.ts:85,139` |
| Địa chỉ in ra | `http://127.0.0.1:<cổng>/?token=<mã>` | `cli.ts:505-509` |
| Tự mở trình duyệt | Không. Không có cờ nào về việc này, lệnh chỉ in địa chỉ | `cli.ts:498-509` |
| Thư mục dự án | Không có cờ. Lấy thư mục nơi lệnh được chạy | `cli.ts:487-496`, `hostDirectory.ts:21-25` |
| Mã truy cập | Lưu ở `~/.pixel-agents/standalone-token`, dùng lại qua các lần chạy | `serverToken.ts:35-68`, `constants.ts:195` |
| Mở không có mã | Chỉ xem: không có thanh công cụ, không đổi được gì | `clientMessageHandler.ts:164-170,584`, `App.tsx:718-727` |
| Tắt việc mở agent từ trình duyệt | `--no-terminal` | `cli.ts:124-125,145-146` |
| Tự khởi động cùng máy | Không. Không thấy mã nào đăng ký khởi động cùng máy | `cli.ts` cả file. Tìm mã trong cả kho các từ `schtasks`, `LaunchAgents`, `systemctl`, `autostart`: 0 kết quả |
| Một máy chủ thứ hai cùng kiểu | Không mở cổng mới, dùng lại máy chủ đang chạy | `server.ts:61-124` |

Dữ liệu của nó nằm ở `~/.pixel-agents/`: `layout.json` (bố cục), `config.json` (cài đặt, gán khu), `standalone-token` (mã), `standalone-state.json` (nhân vật và ghế), `characters.json`, `hooks/claude-hook.js`, `servers/` và `server.json` (máy chủ đang sống). Nơi thấy: `constants.ts:192-215`, `fileStateAdapter.ts:4-8`, `server.ts:41-43`.

### 3.1. Hook

| Điều | Giá trị | Nơi thấy |
|---|---|---|
| File bị sửa | `~/.claude/settings.json` | `claudeSettingsFile.ts:31-34` |
| Số sự kiện | 12: `SessionStart`, `SessionEnd`, `Stop`, `PermissionRequest`, `Notification`, `PreToolUse`, `PostToolUse`, `PostToolUseFailure`, `SubagentStart`, `SubagentStop`, `TeammateIdle`, `TaskCompleted` | `providers/hook/claude/constants.ts:35-48` |
| Lệnh ghi vào | `node "<thư mục người dùng>\.pixel-agents\hooks\claude-hook.js"`, bộ lọc rỗng, hạn 5 giây | `claudeHookEntries.ts:101-119`, `bundledScripts.ts:14-17` |
| Sao lưu | Một lần, trước lần sửa đầu tiên: `settings.json.pixel-agents.backup`. Về sau không ghi đè. Bỏ qua khi file chỉ chứa thứ do chính nó ghi | `claudeSettingsFile.ts:136-169,214-229` |
| Cách ghi | Ghi file tạm rồi đổi tên. File không đọc được thì từ chối, không ghi | `claudeSettingsFile.ts:64-77,202-257` |
| Hook của người khác | Được giữ. Nó chỉ thêm và chỉ xoá mục của chính nó | `claudeHookInstaller.ts:143-209,216-254` |
| Hỏi ý người dùng | Hỏi trong giao diện, chỉ với trang mở bằng địa chỉ có mã | `cli.ts:159-166`, `consentGate.ts:35-44` |
| Dữ liệu hook gửi đi | Toàn bộ dữ liệu của sự kiện, tới `127.0.0.1` | `hooks/claude-hook.ts:33-73`, `consentCopy.ts:36-39` |
| Khi văn phòng tắt | Lệnh hook vẫn chạy mỗi sự kiện, không thấy máy chủ thì thoát ngay | `hooks/claude-hook.ts:51-52` |
| Gỡ | **Settings**, bỏ tick **Instant Detection (Hooks)** | `consentCopy.ts:41-43`, `cli.ts:372-379` |

Luồng lần đầu, người dùng thấy gì và bấm gì (`IntroBubble.tsx:136-142,259-265,441-468`):

1. Một nhân vật chào, bong bóng `Welcome to Pixel Agents!`. Bấm **Continue**.
2. `Powered by Claude Code`. Bấm **Continue**.
3. Có thể có bước `Track your usage`. Bấm **Skip**. Bấm **Show Usage** sẽ cho nó bọc lệnh `statusLine` trong `settings.json`, việc văn phòng không cần.
4. `One more thing: hooks!`, kèm ba đoạn nói rõ sẽ sửa gì. Ba nút: **Don't Ask Again**, **Not Now**, **Install Hooks**.
5. `You're all set!`. Bấm **Let's Go**.

Chọn **Not Now** thì văn phòng vẫn chạy theo đường đọc file phiên, chậm hơn (`README.md:154-155`).

### 3.2. Theo dõi phiên

- Phiên của thư mục nơi máy chủ được chạy được theo dõi sẵn, không cần bật gì (`cli.ts:487-496`, `agentRuntime.ts:206-212`). Vì vậy skill cho app chạy máy chủ ngay trong thư mục công ty. Skill vẫn dặn bật **Watch All Sessions** ở lần đầu để có thêm một đường nhận phiên, vì điều này chưa được thử.
- **Watch All Sessions** nằm trong **Settings**, mặc định tắt (`SettingsModal.tsx:212-216`, `configPersistence.ts:94`). Bật lên thì nó nhận thêm phiên của mọi thư mục khác: quét `~/.claude/projects/` 3 giây một lần, nhận file phiên lớn hơn 3 KB và vừa được ghi trong 10 phút (`fileWatcher.ts:1228-1240,1471-1478`, `constants.ts:22,59-61`).
- Thêm một thư mục bằng tay: nút **+**, rồi **+ Directory** (`README.md:79,128`). Khi chạy với `--no-terminal` thì ngăn kéo này không hiện (`BottomToolbar.tsx:63-64,152-190`). Văn phòng của gói không cần bước này.

### 3.3. Nhãn

- Agent con: nhãn là `Subtask: <loại agent>` khi tới từ hook (`hookEventHandler.ts:531-532`), hoặc `Subtask: <mô tả việc>` cắt ở 40 ký tự khi tới từ file phiên (`providers/hook/claude/claude.ts:53-59`, `core/src/constants.ts:22`).
- Nhãn agent con chỉ hiện khi rê chuột hoặc bấm vào nhân vật, kể cả khi đã bật **Always Show Labels** (`ToolOverlay.tsx:217-223`).
- Nhân vật chính: dòng to là việc đang làm, dòng nhỏ là tên thư mục (`ToolOverlay.tsx:51-80,339-343`). Với phiên không do nó mở, tên thư mục lấy từ đoạn cuối sau dấu `-` của tên thư mục đã mã hoá, nên `rang-som` hiện thành `som` (`fileWatcher.ts:1055-1057,1412-1416`).

### 3.4. Bố cục, khu, ghế

- Trình vẽ: nút **Layout**. Công cụ: **Furniture**, **Floor**, **Walls**, **Pets**, **Areas**, **Erase**. Thanh trên có **Undo**, **Redo**, **Save**, **Reset** (`EditorToolbar.tsx:250-300`, `EditActionBar.tsx:20-56`).
- Xuất và nhập: **Settings** > **Export Layout** tải về file `pixel-agents-layout.json`. **Import Layout** mở hộp chọn file, kiểm `version` bằng 1 và hai mảng `tiles`, `furniture`, rồi ghi vào `~/.pixel-agents/layout.json` (`SettingsModal.tsx:102-143`, `App.tsx:468-507`).
- Định dạng file bố cục (`webview-ui/src/office/types.ts:150-168`):

| Trường | Kiểu | Nghĩa |
|---|---|---|
| `version` | số 1 | Bắt buộc |
| `cols`, `rows` | số | Kích thước lưới, tối đa 64 x 64 |
| `tiles` | mảng số, dài `cols * rows` | 0 là tường, 1 đến 9 là mẫu sàn, 255 là khoảng trống |
| `tileColors` | mảng song song | Màu từng ô dạng `{h, s, b, c}`, hoặc `null` |
| `furniture` | mảng `{uid, type, col, row, color?}` | Đồ vật. `type` là mã trong danh mục đồ vật |
| `layoutRevision` | số | Số bản của bố cục mặc định. Bên tiện ích VS Code, bản mặc định mới hơn sẽ thay bố cục đang lưu (`layoutPersistence.ts:55-80`) |
| `areas` | mảng `{label, color}` | Các khu. Tuỳ chọn |
| `areaTiles` | mảng song song, chuỗi hoặc `null` | Ô nào thuộc khu nào. Tuỳ chọn |
| `pets`, `carpetTiles` | mảng | Thú nuôi, thảm. Tuỳ chọn |

- **Ghế** không phải một trường riêng. Mỗi đồ vật loại ghế sinh ra chỗ ngồi, mã chỗ ngồi là `uid` của ghế (`layoutSerializer.ts:167-235`).
- **Khu** có thật, nhưng gán cho thư mục chứ không gán cho agent. Phiên của một thư mục đã gán khu sẽ ưu tiên ghế trong khu đó. Phiên chưa gán khu ưu tiên ghế không thuộc khu nào (`officeState.ts:354-395`). Gán khu làm trong **Layout** > **Areas** > **Add folder…** (`EditorToolbar.tsx:888-914`).
- **Không có việc xếp ghế theo tên agent.** Agent con không có ghế: nó hiện ở ô trống gần ghế của agent cha nhất và mặc đồ giống agent cha (`officeState.ts:775-817`, `CHANGELOG.md:21`).

### 3.5. Phông chữ

Giao diện dùng phông `FS Pixel Sans`, file `webview-ui/public/fonts/FSPixelSansUnicode-Regular.ttf` (`index.css:3-8,76`, `renderer.ts:277-296`). Đã đọc bảng ký tự của file phông: có đủ 134 chữ cái tiếng Việt dựng sẵn, hoa và thường, và 5 dấu thanh rời. Chưa thấy chữ Việt hiển thị trên màn hình thật.

### 3.6. Những điều ghi nhận trước đây cần sửa

| Ghi nhận cũ | Đúng là |
|---|---|
| Lệnh hook dạng `node "~/.pixel-agents/hooks/claude-hook.js"` | Đường dẫn tuyệt đối, không có dấu `~`. Trên Windows: `node "C:\Users\<tên>\.pixel-agents\hooks\claude-hook.js"` |
| Khoảng 12 sự kiện | Đúng 12 sự kiện, danh sách ở mục 3.1 |
| Có cổng mặc định | Không có. Phải truyền `--port` nếu muốn cổng cố định |
| Có cờ không tự mở trình duyệt, cờ chọn thư mục dự án | Không có hai cờ này. Lệnh không bao giờ tự mở trình duyệt, và lấy thư mục nơi nó được chạy |
| Cần Watch All Sessions để nhận phiên không do nó mở | Chỉ cần cho phiên ở thư mục khác. Phiên ở thư mục nơi máy chủ chạy được nhận sẵn. Đọc từ mã nguồn, chưa thử |
| Nhân vật chính lấy nhãn từ tên thư mục | Nhãn chính là việc đang làm. Tên thư mục là dòng phụ, và có thể sai |
| #456 và #417 là lỗi mở | Hai số này là hai bản vá đang chờ gộp. #413, #380, #381, #429 là lỗi hoặc đề xuất đang mở |

## 4. Cách nối với app Claude Desktop

```
Phiên Claude trong app Desktop: CEO và các agent con
        |  mỗi sự kiện, Claude Code chạy lệnh hook ghi trong ~/.claude/settings.json
        v
node ...\.pixel-agents\hooks\claude-hook.js
        |  tìm máy chủ đang sống trong ~/.pixel-agents/servers/, gửi sự kiện tới 127.0.0.1:<cổng>
        v
Máy chủ Pixel Agents, do app chạy theo .claude/launch.json của thư mục công ty
        |  đẩy trạng thái qua kết nối nội bộ
        v
Trang văn phòng trong ngăn Browser của app
```

Ba mảnh ghép, theo tài liệu Claude Desktop:

- **Hook dùng chung.** App và dòng lệnh đọc cùng `~/.claude/settings.json`. Hook đặt ở đó chạy cho cả phiên trong app (`desktop.md:2340-2347`). File này áp dụng cho mọi dự án trên máy (`hooks.md:244`).
- **Máy chủ xem trước.** App đọc `.claude/launch.json` ở gốc thư mục đã chọn và chạy máy chủ tại chính thư mục đó (`desktop.md:687`). Các trường: `version`, `configurations`, và trong mỗi cấu hình là `name`, `runtimeExecutable`, `runtimeArgs`, `port` (mặc định 3000), `cwd`, `env`, `autoPort`, `program`, `args`, `url` (`desktop.md:734-745`). `autoVerify` nằm ở cấp ngoài cùng, mặc định bật (`desktop.md:707-728`).
- **Ngăn Browser.** Mặc định mở `http://localhost:<cổng>` (`desktop.md:755`). Mở ngăn bằng Ctrl+Shift+B (`desktop.md:177`). Bật tắt máy chủ trong menu **Dev servers** ở đầu ngăn (`desktop.md:131`). Ngăn không tự mở thì bấm **Open** trên thẻ máy chủ trong chat (`desktop.md:125`).

Điểm vướng và cách skill xử lý:

- Trường `url` của một địa chỉ localhost không được có đường dẫn hay tham số (`desktop.md:772`). Vì vậy không đặt được mã vào `launch.json`. Ngăn Browser mở ra ở chế độ chỉ xem.
- Chế độ chỉ xem đủ cho việc theo dõi hằng ngày. Chỉ khi cần cài hook, đổi cài đặt hay nạp bố cục mới phải mở địa chỉ có mã. Tài liệu của app cũng nói: muốn tới một trang cụ thể thì nhờ Claude chuyển tới sau khi ngăn mở (`desktop.md:772`). Skill cho agent đọc địa chỉ có mã trong nhật ký máy chủ rồi mở nó, và cấm chép mã ra chat hay file.
- Ghi vào `.claude/` là ghi vào đường dẫn được bảo vệ, app hỏi quyền (`permission-modes.md:756-790`).
- Cài Node xong phải thoát và mở lại app thì app mới thấy `node` (`desktop.md:924,2452-2454`).

Điều chủ dự án nên cân nhắc:

- Luật chung của công ty có câu "không tải và chạy file lạ, không cài phần mềm". Chạy `npx pixel-agents` là tải và chạy mã của bên thứ ba. Skill chỉ làm sau khi chủ nói đồng ý và ghi một file quyết định. Nếu muốn chặt hơn, thêm một ngoại lệ có tên vào luật chung.
- Hook nằm ở cấp máy, không ở cấp công ty. Nó chạy cho mọi phiên Claude trên máy, kể cả dự án khác của chủ.
- Dữ liệu sự kiện gồm cả nội dung gọi công cụ và kết quả. Nó chỉ tới máy chủ trên `127.0.0.1`. Mã truy cập nằm trong một file thường ở thư mục người dùng, chương trình nào chạy dưới tài khoản của chủ cũng đọc được.

## 5. Claude Code cấp dữ liệu gì cho một viewer

Phần này dùng cho việc vá nhãn và cho viewer 3D sau này. Nguồn: `hooks.md`, tải ngày 2026-11-29.

Trường chung của mọi sự kiện (`hooks.md:751-771`): `session_id`, `transcript_path`, `cwd`, `hook_event_name`, có khi thêm `permission_mode`, `prompt_id`. Hai trường nhận diện agent: `agent_id` và `agent_type`. Hook đặt trong file cài đặt cũng chạy bên trong agent con, và khi đó sự kiện mang `agent_id`, `agent_type` của agent con (`hooks.md:256`).

| Sự kiện | Khi nào | Trường riêng | Viewer dùng để |
|---|---|---|---|
| `SubagentStart` | CEO gọi một agent con | `agent_id`, `agent_type` | Cho nhân sự vào chỗ. `hooks.md:2737-2760` |
| `PreToolUse` | Trước mỗi lần gọi công cụ | `tool_name`, `tool_input`, `tool_use_id` | Hiện việc đang làm. `hooks.md:1882-1884` |
| `PostToolUse` | Công cụ chạy xong | `tool_input`, `tool_response`, `tool_use_id`, `duration_ms` | Kết thúc động tác. `hooks.md:2373-2400` |
| `Notification` | Cần duyệt quyền, hoặc đang chờ người | `message`, `title`, `notification_type` | Bong bóng báo chờ. `hooks.md:2720-2733` |
| `SubagentStop` | Agent con trả lời xong | `agent_id`, `agent_type`, `agent_transcript_path`, `last_assistant_message` | Cho nhân sự rời chỗ. `hooks.md:2787-2814` |
| `Stop` | Phiên chính trả lời xong | `last_assistant_message`, `background_tasks`, `session_crons` | CEO nghỉ. `hooks.md:2941-2963` |

Ba điều cần nhớ:

- `agent_type` của agent trong `.claude/agents/` là trường `name` trong hồ sơ, tức đúng `leader`, `content`, `media`. Agent do plugin cấp thì có dạng `tên-plugin:tên-agent` (`hooks.md:2739-2741`). Gói chép hồ sơ vào thư mục công ty nên nhận tên trần.
- Khi CEO gọi công cụ Agent, `tool_input` có `description` và `subagent_type` (`hooks.md:2033-2042`). Pixel Agents lấy nhãn từ `description`.
- Trong app Desktop, `Notification` loại `permission_prompt` bắn ra khoảng 6 giây sau khi Claude xin quyền (`hooks.md:2683-2689`).

Nguồn thứ hai là bảng việc. Mỗi việc là một file trong `brain/tasks/`, phần đầu file có `ma`, `ten`, `trang_thai`, `nguoi_lam`, `nguoi_cham`, `han`, `cap_nhat`. Bảy trạng thái đang chạy: `MỚI`, `ĐANG LÀM`, `CHỜ CHẤM`, `CẦN SỬA`, `KẸT`, `CHỜ DUYỆT`, `XONG`. Luật chung còn trạng thái `HUỶ`.

| Trạng thái | Gợi ý hiển thị trong một viewer riêng |
|---|---|
| `MỚI` | Phiếu trên bảng, chưa ai cầm |
| `ĐANG LÀM` | Phiếu ở bàn của `nguoi_lam` |
| `CHỜ CHẤM` | Phiếu sang bàn của `nguoi_cham` |
| `CẦN SỬA` | Phiếu quay về bàn người làm, có dấu |
| `KẸT` | Cờ đỏ ở bàn, ai nhìn cũng thấy |
| `CHỜ DUYỆT` | Phiếu ở phòng CEO, chờ chủ |
| `XONG` | Phiếu lên kệ |

Pixel Agents không đọc bảng việc. Nó chỉ biết sự kiện hook và file phiên. Muốn có bảng việc trong văn phòng thì phải vá sâu hoặc viết viewer riêng.

## 6. Bố cục theo phòng ban

File: `plugins/all1-company/templates/van-phong/bo-cuc-phong-ban.json`. Lưới 26 x 19, 7 khu, 14 bàn.

| Khu | Vị trí | Bàn | Vai |
|---|---|---|---|
| Chiến lược | Trên, trái | 2 | `leader`, `nghien-cuu` |
| CEO | Trên, giữa | 1 | Phiên chính |
| Sáng tạo | Trên, phải | 2 | `content`, `media` |
| Kênh | Giữa, trái | 2 | `social`, `seeding` |
| Quảng cáo | Giữa, phải | 3 | `facebook-ads`, `tiktok-ads`, `google-ads` |
| Kinh doanh | Dưới, trái | 2 | `sale-cskh`, `san-pham-dao-tao` |
| Vận hành | Dưới, giữa | 2 | `so-lieu`, `tech` |

Cách file được làm: đọc định dạng trong mã nguồn, đọc bố cục mặc định `default-layout-1.json` của kho, rồi ghép lại đúng kiểu bàn, máy, ghế của bố cục mặc định. File đã qua kiểm tĩnh: đủ trường, đúng kiểu, đúng độ dài mảng, mọi mã đồ vật có trong danh mục, không đồ vật nào đè nhau, 14 ghế đều tới được và đều có máy. Bộ kiểm cũng đã chạy trên bố cục mặc định của kho để chắc các luật đặt đồ khớp với mẫu.

Điều bố cục làm được và không làm được trong bản 1.6.0:

- **Làm được:** hiện 7 khu có tên và màu khi bật **Show Areas**. Nhân vật của CEO ngồi bàn CEO: ghế CEO cố ý để ngoài mọi khu, nên phiên đầu tiên hiện ra sẽ nhận ghế này.
- **Không làm được:** đưa nhân sự về đúng khu. Agent con đứng cạnh CEO. Sáu khu còn lại hiện là sơ đồ tổ chức vẽ trên sàn.
- **Đặt sẵn cho bước sau:** mã ghế là `ghe-<tên agent>`, tên khu là tên phòng ban. Một bản vá chỉ cần nối `agent_type` với mã ghế.

## 7. Giới hạn hiện tại

Trạng thái các số dưới đây kiểm ngày 2026-11-29, tất cả đang mở.

| Giới hạn | Số | Loại | Ảnh hưởng tới công ty |
|---|---|---|---|
| Phiên đã chạy trước khi máy chủ bật không có nhân vật | #456 | Bản vá chờ gộp | Mở văn phòng trước, rồi mới mở phiên làm việc |
| Nhân vật cũ không biến mất, nhãn công cụ kẹt | #413 | Lỗi | Văn phòng đông dần sau vài ngày. Đóng tay từng nhân vật |
| Nhiều agent con hiện chồng một ô, nhãn đè nhau | #380 | Lỗi | Khi CEO giao song song cho vài vai, khó phân biệt |
| Tên thư mục trên nhãn sai | #381, bản vá #417 | Lỗi, bản vá chờ gộp | Thư mục `rang-som` hiện thành `som` |
| Agent chạy qua công cụ Workflow không hiện | #429 | Đề xuất | Không ảnh hưởng nếu CEO chỉ dùng công cụ Agent |
| Nhân sự không ngồi theo phòng ban | Không có số | Theo thiết kế | Xem mục 6 |
| Nhãn nhân sự chỉ hiện khi rê chuột | Không có số | Theo thiết kế | Nhìn lướt không biết vai nào đang làm |
| Không có bảng việc | Không có số | Ngoài phạm vi | Trạng thái phiếu vẫn xem trong `brain/tasks/` |
| Giao diện tiếng Anh | Không có số | Chưa có bản dịch | Skill phải đọc tên nút cho chủ |

Ghi chú cho dòng đầu: theo mã nguồn, một phiên đã mở từ trước ở đúng thư mục nơi máy chủ chạy có thể vẫn được nhận sau khi nó ghi tiếp vào file phiên (`fileWatcher.ts:1296-1316`). Chưa thử, nên skill vẫn dặn mở văn phòng trước.

## 8. Phương án vá nhãn

Chưa làm. Ước lượng do chủ dự án đưa ra: nửa ngày đến một ngày cho phần nhãn.

**Cách A, không sửa mã Pixel Agents.** Thêm một dòng vào hồ sơ CEO: khi giao việc bằng công cụ Agent, trường `description` bắt đầu bằng tên vai, ví dụ `content: 3 câu mở đầu`. Nhãn nhân sự lấy từ `description` nên sẽ mở đầu bằng tên vai. Rẻ nhất, thử được ngay. Sửa hồ sơ CEO thuộc cổng duyệt, cần chủ duyệt. Chưa thử.

**Cách B, sửa mã Pixel Agents.** Làm trên một bản sao của kho, hoặc gửi bản vá về kho gốc.

| Việc | Chỗ sửa | Ghi chú |
|---|---|---|
| Nhãn nhân sự lấy từ `agent_type` | `hookEventHandler.ts:497-556`, `useExtensionMessages.ts:534-563` | Máy chủ đã có `agent_type`, trang hiện đang lấy chữ từ mô tả |
| Nhãn nhân sự luôn hiện | `ToolOverlay.tsx:217-223` | Một điều kiện |
| Tên vai tiếng Việt | Một bảng tra nhỏ: `nghien-cuu` thành `Nghiên cứu` | Phông đã có chữ Việt |
| Nhân sự ngồi đúng bàn | `officeState.ts:775-817` | Nối `agent_type` với ghế `ghe-<tên agent>`. Lớn hơn ba việc trên, chưa ước lượng |

Cái giá của cách B: phải tự dựng và tự chạy bản đã vá thay cho `npx pixel-agents@1.6.0`, và phải theo kịp kho gốc. Nếu kho gốc gộp #417 và #456 trong một bản sau, chỉ cần đổi số bản trong `launch.mau.json` sau khi đọc lại ghi chú phát hành.

## 9. Lộ trình văn phòng 3D

| Đợt | Làm gì | Điều kiện để sang đợt sau |
|---|---|---|
| 1, bản này | Pixel Agents nguyên bản, bố cục 7 khu | Chạy thử được trên máy thật, chủ thấy CEO và ít nhất một nhân sự |
| 2 | Vá nhãn theo cách A, rồi cách B nếu cần | Chủ nhìn lướt biết vai nào đang làm |
| 3 | Viewer 3D mỏng, đọc cùng nguồn dữ liệu | Có quyết định rằng 2D không đủ |

Ba đường tới 3D, chưa đường nào được thử:

- **Tự viết viewer mỏng bằng React Three Fiber.** Một cảnh, 14 bàn, tên vai lấy từ `agent_type`, trạng thái lấy từ `brain/tasks/`. Sự kiện tới bằng hook dạng HTTP: Claude Code gửi thẳng dữ liệu sự kiện tới một địa chỉ, không cần lệnh trung gian (`hooks.md:745`). Đúng mô hình công ty nhất, và là đường duy nhất đưa được bảng việc vào văn phòng.
- **Dựa trên Claw3D.** Viết một nguồn dữ liệu kiểu `custom` nhận sự kiện hook. Được sẵn cảnh 3D và trình dựng văn phòng. Phải học giao thức cổng nối của nó.
- **Dùng `hermes-virtual-office`.** Chỉ có nghĩa khi công ty chạy thường trực trên Hermes Agent, việc chưa có trong bản này.

Bản Việt hoá `vn-ai-agent-office` nên để tham khảo cách dịch giao diện, không nên làm nền: kho ít hoạt động, và bộ nối Claude Code của nó tự chạy phiên riêng.

## 10. Chưa chạy thử

Liệt kê thẳng. Mỗi dòng là một việc cho lần thử đầu tiên trên máy thật.

1. Chạy `npx --yes pixel-agents@1.6.0 --port 3100 --no-terminal` trên Windows.
2. App Claude Desktop chạy được `npx` từ `.claude/launch.json` trên Windows. Tài liệu chỉ nêu ví dụ với `npm`, `yarn`, `node`.
3. `"autoVerify": false` có ngăn app tự mở máy chủ sau mỗi lần sửa file hay không. `"autoPort": true` có sửa `--port` đúng như tài liệu nói hay không.
4. Ngăn Browser mở `http://localhost:3100` tới được máy chủ chỉ nghe ở `127.0.0.1`.
5. Agent đọc được nhật ký máy chủ và mở được địa chỉ có mã trong ngăn Browser.
6. Lời chào và hội thoại cài hook hiện đúng các bước, đúng tên nút ở mục 3.1.
7. Hook của Pixel Agents chạy trong một phiên thật của app Desktop, và sống chung được với các hook khác đã có trong `settings.json`.
8. Phiên của app hiện thành nhân vật. Agent con hiện cạnh CEO. Nhãn đúng như mục 3.3.
9. Chữ tiếng Việt trên màn hình: tên khu, mô tả việc có dấu.
10. Nạp bố cục: hộp chọn file trong ngăn Browser, hình hiển thị, nhân vật CEO ngồi đúng bàn CEO.
11. Máy chủ xem trước còn chạy hay dừng khi đổi phiên, đóng phiên, thoát app.
12. Gỡ hook bằng **Settings** trả `settings.json` về đúng như trước.
13. Độ trễ mà hook thêm vào mỗi lần gọi công cụ. Mỗi sự kiện chạy một tiến trình `node`.
14. Phương án dự phòng `whatsmyagentdoing`: chưa cài, chưa chạy.
15. Skill `van-phong` chưa được một agent nào chạy từ đầu đến cuối.

## 11. Nguồn đã đọc

- Kho `pixel-agents-hq/pixel-agents`, commit `4dd14d612fd37d89ffbbc977959f572395c4eec8`, đọc qua `gh api`. Đường dẫn file trong các bảng trên tính từ gốc kho; file máy chủ nằm dưới `server/src/`, file giao diện dưới `webview-ui/src/`.
- Sổ đăng ký npm, gói `pixel-agents`: bản mới nhất 1.6.0, đăng ngày 2026-11-10.
- Sáu số #456, #413, #380, #381, #417, #429 của kho trên, đọc qua `gh api`.
- Tài liệu Claude Desktop `desktop.md` và `permission-modes.md`, bản đã tải sẵn. Tài liệu hook `hooks.md`, tải từ `code.claude.com/docs/en/hooks.md` ngày 2026-11-29. Số dòng tính theo các bản này.
- README của `Charonyuu/whatsmyagentdoing`, `iamlukethedev/Claw3D`, `andyluu98/vn-ai-agent-office`, `JuniorXcoder/hermes-virtual-office`, `Nearcyan/vibecraft`, `ringhyacinth/Star-Office-UI`, `outworked/outworked`, đọc qua `gh api`.
