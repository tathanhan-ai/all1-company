# Sổ Theo Dõi Lỗi Thực Chiến Triển Khai Windows VPS & Claude Desktop (05/12/2026)

- **Phiên bản kiểm thử thực tế:** `VanPhongAI v5.0.0` (`commit 6169549`)
- **Môi trường phát hiện:** Windows Server VPS (Remote Desktop, tài khoản `Administrator`, Node.js `v22.23.5`, Claude Desktop Tiếng Việt bản MSIX `Claude_pzs8sxrjxfjjc`, chưa cài `claude` CLI).
- **Mục đích:** Lưu giữ đầy đủ nguyên nhân gốc rễ, vị trí tệp/dòng code và đặc tả bản vá của toàn bộ 6 vấn đề phát sinh trong phiên cài đặt thực tế để lần lượt khắc phục triệt để.

---

## Tổng Hợp 6 Hạng Mục Cần Khắc Phục Theo Thứ Tự Ưu Tiên

| Mã | Mức độ | Tóm tắt lỗi thực chiến | Tệp cần sửa | Trạng thái |
| :--- | :-: | :--- | :--- | :-: |
| **VPS-01** | **P0** | `ceo.md` dùng danh sách trắng `tools:` chỉ có 5 công cụ file → làm mất `mcp__ccd_session__*`, `ToolSearch`, `Agent` & `mcp__ai-office-memory__*` trên mọi phiên trong công ty | `templates/agents/ceo.md`, `templates/agents/*.md`, `templates/modules/*/agents/*.md`, `templates/skills/mo-doan-chat/SKILL.md`, `templates/skills/nhan-vai/SKILL.md` | Đã vá |
| **VPS-02** | **P0** | `npm --prefix` trên Node `v22.23.5` tìm nhầm `package.json` ở thư mục đang đứng (`ENOENT`) + dễ gọi nhầm `npm.ps1` → thiếu `fastify`, sập ngầm cổng Web `:3100` | `deploy/windows-vps/cai-dat.ps1`, `deploy/windows-vps/cai-dat.sh`, `deploy/windows-vps/khoi-dong-nhanh.ps1`, `deploy/windows-vps/start-office.ps1` | Đã vá |
| **VPS-03** | **P0** | Bản Claude Desktop MSIX (`Claude_pzs8sxrjxfjjc`) ảo hóa `%LOCALAPPDATA%` sang `LocalCache` → `.mcp.json` & `.claude/settings.json` có nguy cơ trượt đường dẫn `python.exe` | `src/ai_office/workspace_manager.py`, `bin/ai-office-python.cmd` | Đã vá |
| **VPS-04** | **P1** | Nút "Tải lên Plugin" của Claude Desktop GUI chỉ nhận tệp `.zip`/`.plugin` có `.claude-plugin/plugin.json` ngay cấp gốc (không nhận thư mục giải nén, và bản `.zip` không sinh `plugin-src`) | `scripts/package_release.py`, `deploy/windows-vps/cai-dat.ps1`, `docs/HUONG-DAN-SETUP-VPS-CLAUDE-DESKTOP-v5.0.pdf` | Đã vá |
| **VPS-05** | **P1** | Bật thêm vai module trên Web `:3100` chỉ cập nhật bảng cuối `ops/bots.md` (`BẬT`) mà để bảng đầu file là `TẮT` → AI dừng lại báo lệch 2 bảng | `src/ai_office/office_ops.py` (`_sync_bots_markdown`) | Đã vá |
| **VPS-06** | **P1** | `khoi-dong-nhanh.ps1` mở `http://127.0.0.1:3100` thiếu `?token=<standalone-token>` khi bật `AI_OFFICE_STRICT_AUTH=1` & chưa tự gắn lịch `register-tasks.ps1 -RunWithoutLogon` chống sập nguồn VPS | `deploy/windows-vps/khoi-dong-nhanh.ps1`, `deploy/windows-vps/start-office.ps1`, `deploy/windows-vps/register-tasks.ps1` | Đã vá |
| **VPS-07** | **P0** | (Thêm ngày 06/12/2026) Lệnh chạy từ đoạn chat Claude Desktop MSIX tạo thư mục mới trong `%LOCALAPPDATA%` thì thư mục đó chỉ nằm trong kho riêng của app → cài `ai-office` từ đoạn chat thì junction Python của uv gãy, task chạy ngoài không thấy bản cài | `src/ai_office/workspace_manager.py`, `deploy/windows-vps/_common.ps1`, `cai-dat.ps1`, `telegram.ps1`, `tu-xa.ps1`, `register-tasks.ps1`, `go-cai-dat.ps1`, `bin/ai-office-python.cmd` | Đã vá (5.1.2) |

---

## Chi Tiết Kỹ Thuật & Phương Án Khắc Phục Từng Lỗi

### 1. [VPS-01] `ceo.md` khóa cứng `tools:` làm mất công cụ mở phiên tự động & MCP bộ nhớ (P0)
- **Hiện tượng:**
  - `.claude/settings.json` của công ty đặt `"agent": "ceo"` cho phiên làm việc chính.
  - Tuy nhiên `templates/agents/ceo.md` (dòng 4) khai báo `tools: Read, Write, Edit, Glob, Grep` (danh sách trắng tĩnh chỉ cho đúng 5 công cụ đọc/ghi file).
  - Hệ quả: Claude Desktop cắt bỏ toàn bộ `ToolSearch`, `Agent` (sinh tác vụ con), `Skill`, `AskUserQuestion`, nhóm công cụ điều khiển phiên `mcp__ccd_session__*` / `mcp__ccd_session_mgmt__*` / `mcp__ccd_sidebar__*`, và cả máy chủ bộ nhớ `mcp__ai-office-memory__*`.
  - Ngoài ra, các phiên con do `start_session` mở ra không được Claude Desktop cấp quyền đẻ tiếp phiên cháu, nên việc `mo-doan-chat` giao Phần B (mở thành viên `Nghiên cứu`, `Content`, `Social`) cho đoạn chat Phòng khiến Phòng báo thiếu công cụ và bắt người dùng gõ tay `/nhan-vai ...`.
- **Cách khắc phục:**
  1. Tại `templates/agents/ceo.md`: xóa dòng `tools: Read, Write, Edit, Glob, Grep`, thay bằng `disallowedTools: Bash, NotebookEdit` để giữ nguyên 100% công cụ hệ thống/MCP/phiên của Claude Desktop mà vẫn chặn chạy shell trực tiếp ở phiên điều hành.
  2. Tại 15 hồ sơ vai còn lại (`templates/agents/*.md`, `templates/modules/*/agents/*.md`): bảo đảm không chặn `mcp__ai-office-memory__*` khi chạy dưới dạng tác vụ con (`Agent`), chỉ cho phép `Bash` ở duy nhất `san-xuat.md`.
  3. Tại `templates/skills/mo-doan-chat/SKILL.md`: sửa quy trình để **chính phiên `CEO` gốc mở trọn gói cả Đoạn chat Phòng lẫn Đoạn chat Thành viên đang `BẬT`**, gọi `set_session_model` đặt đúng model (`opus`/`sonnet`/`haiku`) và ghi ngay mã `local_...` vào `ops/so-phien.md`.
  4. Tại `templates/skills/nhan-vai/SKILL.md` (bước 4): nếu phiên con không có công cụ `get_session` nhưng dòng của vai trong `ops/so-phien.md` đã có sẵn mã `local_...` do `CEO` ghi, bắt buộc giữ nguyên mã `local_...` đó (không ghi đè thành `chưa có dữ liệu`).

---

### 2. [VPS-02] Lỗi `npm --prefix` trên Node `v22.23.5` làm thiếu `node_modules` của `pixel-office` (P0)
- **Hiện tượng:**
  - Trên Windows VPS có Node `v22.23.5`, lệnh `& $npm --prefix "C:\VanPhongAI\pixel-office" install --omit=dev --ignore-scripts --workspaces=false --no-save` báo lỗi `ENOENT: open 'C:\Users\Administrator\package.json'` (tìm `package.json` tại thư mục hiện tại thay vì thư mục `--prefix`).
  - Thêm vào đó, `Get-Lenh 'npm'` trong PowerShell có thể trả về `npm.ps1` thay vì `npm.cmd`.
  - Hệ quả: `pixel-office\node_modules` không có `@fastify/cors` / `fastify` → `start-office.ps1` bật `:8080` thành công nhưng `:3100` thoát sớm với `MODULE_NOT_FOUND` tại `pixel-office\dist\cli.js:13218`.
- **Cách khắc phục:**
  1. Trong `deploy/windows-vps/cai-dat.ps1`: ưu tiên tìm `npm.cmd` (tránh `npm.ps1`), và bọc mọi lệnh `npm install` / `npm run build` trong `Push-Location $pixelDir; try { ... } finally { Pop-Location }` (áp dụng tương tự `cd "$pixel_dir"` bên `cai-dat.sh`).
  2. Trong `deploy/windows-vps/khoi-dong-nhanh.ps1` & `start-office.ps1`: kiểm tra sự tồn tại của `pixel-office\node_modules\fastify` trước khi chạy `cli.js`; nếu thiếu thì tự động `Push-Location` cài runtime ngay lập tức.

---

### 3. [VPS-03] Chống ảo hóa `%LOCALAPPDATA%` khi Claude Desktop cài qua MSIX Windows Store (P0)
- **Hiện tượng:**
  - Trên Windows VPS, Claude Desktop bản MSIX (`Claude_pzs8sxrjxfjjc`) ảo hóa biến `%LOCALAPPDATA%` của tiến trình con sang `AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Local`.
  - Nếu người dùng chưa thoát hẳn tiến trình nền của Claude Desktop dưới System Tray hoặc biến môi trường bị ảo hóa, `bin\ai-office-python.cmd` dò `%LOCALAPPDATA%\ai-office\venv\Scripts\python.exe` sẽ không thấy môi trường Python thật ở `C:\Users\<User>\AppData\Local\ai-office`.
- **Cách khắc phục:**
  1. Trong `bin/ai-office-python.cmd`: thêm nhánh dò `%USERPROFILE%\AppData\Local\ai-office\venv\Scripts\python.exe` (biến `%USERPROFILE%` không bị MSIX chuyển hướng).
  2. Trong `src/ai_office/workspace_manager.py` (`_build_mcp_config` & `_build_claude_settings`): khi dựng công ty mới hoặc chạy `switch` / `restore-github`, tự phân giải đường dẫn tuyệt đối thực của `python.exe`, `AI_OFFICE_HOME`, `AI_OFFICE_PYTHON` và `PYTHONPATH` để ghi thẳng vào `"env"` của `.mcp.json` và `.claude/settings.json`.

---

### 4. [VPS-04] Đóng gói sẵn `vanphong-ai-plugin.zip` phẳng gốc cho giao diện Tải lên Plugin của Claude Desktop (P1)
- **Hiện tượng:**
  - Giao diện **Tải lên Plugin** của Claude Desktop trên Windows mở hộp chọn tệp (`*.zip;*.plugin;*.skill;*.md`) và yêu cầu `.claude-plugin/plugin.json` nằm ngay ở cấp cao nhất bên trong tệp `.zip` (không cho chọn thư mục giải nén, không nhận zip bọc trong thư mục con `VanPhongAI-v5.0.0/`).
  - Mặt khác, khi cài từ `VanPhongAI-v5.0.0.zip`, `cai-dat.ps1` thấy không có `agents/` nên không tạo `%LOCALAPPDATA%\ai-office\plugin-src`, gây lệch với hướng dẫn.
- **Cách khắc phục:**
  1. Trong `scripts/package_release.py` và `deploy/windows-vps/cai-dat.ps1`: tự động tạo sẵn tệp `vanphong-ai-plugin.zip` (chuẩn dấu gạch chéo `/`, `.claude-plugin/plugin.json` ở cấp gốc, gồm `.claude-plugin/`, `templates/lifecycle-skills/`, `templates/skills/autovideo/`, `templates/LUAT-CHUNG.md`) đặt ngay tại `<EngineRoot>\vanphong-ai-plugin.zip`.
  2. Cập nhật thông báo màn hình của `cai-dat.ps1` và Bước 3 trong `docs/HUONG-DAN-SETUP-VPS-CLAUDE-DESKTOP-v5.0.pdf`: hướng dẫn người dùng Claude Desktop chọn thẳng tệp `C:\VanPhongAI\vanphong-ai-plugin.zip` trong hộp thoại `Open`.

---

### 5. [VPS-05] Đồng bộ thống nhất toàn bộ các bảng trong `ops/bots.md` khi bật/tắt vai từ Web `:3100` (P1)
- **Hiện tượng:**
  - Khi chủ doanh nghiệp bật thêm các vai module (`facebook-ads`, `sale-cskh`, `so-lieu`, `tech`, `web-seo`, `san-xuat`) trong Khảo sát thương hiệu trên Web `:3100`, hàm `_sync_bots_markdown()` chỉ cập nhật khối `<!-- AI_OFFICE_ROSTER_SYNC_START -->` ở cuối file `ops/bots.md`, còn bảng `## Phòng ban` và `## Vai module` ở đầu file vẫn giữ `TẮT`.
  - Khi nhân sự AI đọc `ops/bots.md` lúc nhận vai, phát hiện 2 bảng mâu thuẫn nhau nên dừng lại lập phiếu Làn Đỏ xin sửa.
- **Cách khắc phục:**
  - Nâng cấp `_sync_bots_markdown()` trong `src/ai_office/office_ops.py` để đồng bộ khớp 100% bảng `## Phòng ban` (tự mở phòng mới khi trưởng phòng chuyên môn đang `BẬT`, hoặc xếp tạm thành viên vào phòng của `leader` khi trưởng phòng gợi ý đang `TẮT`), cột trạng thái `BẬT`/`TẮT` của bảng `## Vai module`, bảng `## Nấc quyền theo loại việc` và khối đồng bộ cuối file.

---

### 6. [VPS-06] Tự gắn `?token=` khi mở trình duyệt cục bộ `:3100` & tích hợp đăng ký lịch tự khởi động `RunWithoutLogon` (P1)
- **Hiện tượng:**
  - `start-office.ps1` bật `AI_OFFICE_STRICT_AUTH=1` cho `:3100`, nên trình duyệt mở lần đầu cần URL có `?token=<standalone-token>` (lưu tại `%USERPROFILE%\.pixel-agents\standalone-token`) để đổi lấy cookie `pa_session`. Hiện `khoi-dong-nhanh.ps1` mới mở `http://127.0.0.1:3100` không kèm token.
  - Sau khi chạy `KHOI-DONG-VAN-PHONG.cmd` lần đầu, người dùng chưa biết phải chạy riêng `register-tasks.ps1 -RunWithoutLogon`, nên nếu VPS mất điện/reboot sẽ chưa tự bật lại `:8080` & `:3100`.
- **Cách khắc phục:**
  1. Trong `start-office.ps1` và `khoi-dong-nhanh.ps1`: sau khi `:3100` lên cổng, tự đọc `%USERPROFILE%\.pixel-agents\standalone-token` để in và mở trình duyệt với URL đầy đủ `http://127.0.0.1:3100/?token=<TOKEN>`.
  2. Trong `khoi-dong-nhanh.ps1`: ở lần khởi tạo công ty đầu tiên, nếu chưa có tác vụ `AI-Office-Startup` trong Windows Task Scheduler thì hỏi xác nhận 1 chạm `[C/k] (Enter = Có)` (hoặc tự đăng ký kèm fallback `S4U` → `Interactive`) để bảo vệ VPS khỏi mất điện ngay từ ngày đầu.

---

## Ghi Chú Bản Vá P0 (VPS-01..VPS-03)

- **VPS-01:** 16 hồ sơ trong `templates/agents/` (thư mục `templates/modules/*/agents/` không tồn tại) và mẫu `templates/forms/ho-so-nhan-su.md` đổi từ `tools:` sang `disallowedTools:`, giữ nguyên chính sách cũ: chỉ `san-xuat` được `Bash`; chỉ `nghien-cuu`, `seeding`, `tech`, `web-seo` được `WebSearch`/`WebFetch`; mọi vai đều chặn `NotebookEdit`. Nhờ vậy tác vụ con vẫn dùng được `mcp__ai-office-memory__*`. **Không làm theo bước 3 của phương án gốc (CEO mở cả thành viên):** chủ đã chốt giữ cây thanh bên, thành viên phải nằm lồng dưới đoạn chat phòng, mà phiên chỉ lồng dưới phiên đã mở nó. Vì `settings.json` đặt `"agent": "ceo"` cho mọi phiên, dòng `tools:` cũ của `ceo.md` khoá cả đoạn chat phòng; đây nhiều khả năng là lý do phòng không mở được thành viên. Phần B vẫn chạy ở đoạn chat phòng (không tách); thêm mục "Dự phòng": phòng không có công cụ mở phiên thì nhắn ＠[CEO] mở hộ và báo chủ đoạn chat đó chưa lồng đúng chỗ. `mo-doan-chat` thêm `set_session_model` ngay sau khi mở; `nhan-vai` bước 4 giữ nguyên mã `local_…` có sẵn. Đã cập nhật theo: `ceo.md`, `vong-doi-skill`, ví dụ của `soat-cau-hinh`.
- **VPS-02:** `cai-dat.ps1` thêm `Get-Npm` (ưu tiên `npm.cmd`) và `Invoke-NpmTai` (`Push-Location` vào `pixel-office`); `cai-dat.sh` chạy `( cd "$pixel_dir" && npm ... )`. Việc tự cài `fastify` khi thiếu đặt trong `start-office.ps1`, nên `khoi-dong-nhanh.ps1` (gọi `start-office.ps1`) được hưởng luôn.
- **VPS-03:** `bin/ai-office-python.cmd` dò `%USERPROFILE%\AppData\Local\ai-office` trước `%LOCALAPPDATA%`. `workspace_manager.py` thêm `_resolve_runtime_env()` ghi `AI_OFFICE_HOME`, `AI_OFFICE_PYTHON`, `PYTHONPATH` tuyệt đối vào `.mcp.json` và `.claude/settings.json` (lúc dựng và `restore-github`), `refresh_workspace_runtime_env()` cập nhật lại khi `switch`; `resolve_registry_dir()` bỏ qua `%LOCALAPPDATA%` đã bị MSIX ảo hóa.
- **Kiểm thử:** `tests/test_22_vps_p0_fixes.py`. Chưa kiểm thực tế trên VPS có Claude Desktop MSIX; cần xác nhận đoạn chat phòng đã có `start_session` sau khi bỏ `tools:`.

## Ghi Chú Bản Vá P1 (VPS-04..VPS-06)

- **VPS-04:** Module mới `src/ai_office/plugin_bundle.py` dựng `vanphong-ai-plugin.zip` phẳng gốc (`.claude-plugin/plugin.json` ở cấp cao nhất, chỉ dấu `/`, tất định), gồm `.claude-plugin/`, `templates/lifecycle-skills/`, `templates/skills/autovideo/`, `templates/LUAT-CHUNG.md`, kèm tự kiểm tra (đọc `orig_filename` vì Python trên Windows giấu dấu `\`). Đặt trong `src/` nên chạy được cả khi cài từ bản `.zip` phát hành (không có `scripts/`). `scripts/package_release.py` nhét sẵn tệp này vào gốc bản phát hành (và khi `--extract-to`), thêm cờ `--plugin-zip <đường dẫn>`. `cai-dat.ps1` dựng `<EngineRoot>\vanphong-ai-plugin.zip` sau khi cài lõi hoặc khi `-DangKyPlugin`, và in hướng dẫn chọn thẳng tệp đó trong hộp **Tải lên Plugin**. **Chưa làm:** `docs/HUONG-DAN-SETUP-VPS-CLAUDE-DESKTOP-v5.0.pdf` (Bước 3) vì repo không có bản nguồn của PDF.
- **VPS-05:** Module mới `src/ai_office/bots_tables.py` (`sync_bots_tables`), gọi từ `_sync_bots_markdown()`: cột "Trạng thái" của bảng `## Vai lõi` / `## Vai module` (giữ `DỰ KIẾN` khi vai còn tắt); bảng `## Phòng ban` (bỏ vai đã tắt khỏi "Thành viên đang bật", vai mới bật vào phòng đã ghi nó hoặc phòng theo sổ nhân sự, trưởng phòng mới bật thì mở dòng phòng mới và kéo các thành viên đang xếp tạm ở phòng `leader` về, còn lại xếp tạm vào phòng `leader`); bảng `## Nấc quyền theo loại việc` thêm dòng nấc 1 cho skill của vai mới bật. Chỉ sửa đúng các ô cần đổi, chạy lại nhiều lần không đổi thêm gì.
- **VPS-06:** `_common.ps1` thêm `Get-PixelOfficeLocalUrl` (đọc `%USERPROFILE%\.pixel-agents\standalone-token`, chờ tối đa vài giây sau khi `:3100` bật). `start-office.ps1` in liên kết kèm `?token=`; `khoi-dong-nhanh.ps1` mở trình duyệt bằng liên kết đó. Lần tạo công ty đầu tiên, nếu chưa có `AI-Office-Startup`, hỏi `[C/k] (Enter = Có)` rồi chạy `register-tasks.ps1 -RunWithoutLogon`, lỗi thì thử lại kiểu Interactive; bỏ hỏi bằng `-KhongHoiTuKhoiDong`. `register-tasks.ps1` không cần sửa (đăng ký lỗi đã trả mã khác 0).
- **Kiểm thử:** `tests/test_23_vps_p1_fixes.py`. Chưa kiểm thực tế trên VPS: hộp Tải lên Plugin của Claude Desktop, đăng ký lịch S4U.

## VPS-07: thư mục dữ liệu máy rời khỏi `AppData` (06/12/2026, bản 5.1.2)

- **Hiện tượng:**
  - Cài lại từ gói 5.1.1, chạy `cai-dat.ps1` từ đoạn chat Claude Desktop: uv báo "Missing expected target directory for Python minor version link".
  - Trước đó, Python của bản cài cũ cũng hỏng ngay trước lần gỡ thứ hai (uv báo "entity not found").
- **Nguyên nhân (đã kiểm bằng task chạy ngoài app):**
  - Mọi tiến trình bật từ Claude Desktop (lệnh của Claude, hook, máy chủ MCP, terminal trong app) chạy trong vùng chứa MSIX.
  - Thư mục hay file **mới** tạo dưới `%LOCALAPPDATA%` đi vào `AppData\Local\Packages\Claude_pzs8sxrjxfjjc\LocalCache\Local\...`. Tiến trình ngoài app (Task Scheduler, dịch vụ) không thấy. Junction của uv trỏ đường dẫn tuyệt đối nên gãy trong đó.
  - Gốc thư mục người dùng (`%USERPROFILE%\.ai-office`, `.pixel-agents`, `.claude`) **không** bị ảo hoá. Ghi `HKCU\Environment` từ trong app vẫn tới registry thật.
  - **Sửa lại ghi chú VPS-03:** app không đổi biến `%LOCALAPPDATA%`; nó chuyển hướng việc ghi file. Biến môi trường của tiến trình con là biến lúc app khởi động, nên `AI_OFFICE_HOME` trong tiến trình con có thể là giá trị cũ.
- **Cách khắc phục:**
  1. `AI_OFFICE_HOME` mặc định là `%USERPROFILE%\.ai-office`. Máy đã có `%USERPROFILE%\AppData\Local\ai-office` (có `workspaces.json` hoặc venv) thì giữ chỗ cũ. Python (`resolve_registry_dir`), `_common.ps1` (`Get-AiOfficeHome`), `cai-dat.ps1`, `telegram.ps1`, `tu-xa.ps1` theo cùng thứ tự; `bin\ai-office-python.cmd` dò `%USERPROFILE%\.ai-office` trước.
  2. Script bỏ qua `AI_OFFICE_HOME` của tiến trình khi đường dẫn không tồn tại và biến người dùng trong registry đang trống (biến cũ còn sót trong app).
  3. `go-cai-dat.ps1` dời cả `AppData\Local\ai-office` cũ nếu còn và khác thư mục đang dùng.
  4. Dịch vụ `:8080`/`:3100` nên bật qua task `AI-Office-Startup` (chạy ngoài app). Bật từ đoạn chat thì tiến trình nằm trong vùng chứa của app.
- **Kiểm thử:** `tests/test_22_vps_p0_fixes.py` (`test_new_install_home_is_profile_root_not_appdata`, `test_existing_appdata_install_keeps_its_home`, `test_powershell_home_matches_python`). Đã kiểm thật: cài 5.1.2 từ đoạn chat, không còn gì trong `AppData`, task chạy ngoài app bật web bình thường.
