# 21 · Thiết kế tổng thể: Web điều khiển Claude Desktop — tự động hoá hoàn toàn

> Trạng thái: **BẢN NHÁP chờ chủ dự án duyệt** · Ngày: 2026-12-05 · Phạm vi: VanPhongAI v5.x (Windows)
>
> Nguồn: phỏng vấn chủ dự án ngày 2026-12-05 (4 đợt), rà mã nguồn nhánh `VanPhongAi` (commit `d34b5d1`),
> và tài liệu chính thức Claude Code (hooks, MCP, plugins, Desktop, deep links, scheduled tasks, authentication).

---

## 1. Mục tiêu

Khách mua VanPhongAI **tự cài 1 chạm**, làm **một lần duy nhất** vài thao tác bắt buộc trên Claude Desktop
(đăng nhập, mở thư mục công ty, tin cậy thư mục). Sau đó **mọi việc làm trên web** (`:3100`, cả từ điện thoại):

1. Phỏng vấn khởi tạo doanh nghiệp — do **Claude dẫn dắt** (không còn bộ câu hỏi cố định).
2. Cài plugin, mở phiên CEO, dựng **cây phiên** CEO → Phòng → thành viên.
3. Giao việc, theo dõi, duyệt (Làn Đỏ) hằng ngày.

Claude Desktop vẫn là **nơi chạy AI** — không chuyển sang API key, không thay bằng CLI.

## 2. Các quyết định đã chốt qua phỏng vấn

| # | Chủ đề | Quyết định |
|---|---|---|
| Q1 | Việc chuyển khỏi thao tác tay | Cài plugin · Mở phiên & phân cấp chat · Phỏng vấn `/khoi-tao` · Giao việc & duyệt hằng ngày |
| Q2 | Động cơ AI | **Vẫn Claude Desktop, được web tự động hoá** |
| Q3 | Lý do giữ Desktop | Dùng gói thuê bao của khách (không phí API) · Chủ xem & chen vào chat · Dùng công cụ chỉ Desktop có (Chrome, connector, plugin) |
| Q4 | Cây phân cấp chat | Thể hiện **cả trên web và trong sidebar Claude Desktop** |
| Q5 | Người dùng | **Bán cho nhiều khách**, mỗi khách một máy/VPS riêng |
| Q6 | Mức tự động | **Thao tác 1 lần đầu** trên Desktop là chấp nhận được |
| Q7 | Phỏng vấn | Chat trên web · Claude tự nghiên cứu trước (website/fanpage/sàn) · Claude soạn đề xuất để khách duyệt · **Giữ khung 6 chủ đề bắt buộc**, câu hỏi linh hoạt |
| Q8 | Cài đặt | **Tự cài 1 chạm** (không license ở giai đoạn này) |
| Q9 | Cầu nối web ↔ AI | **100% qua Claude Desktop** (không dùng CLI làm đường chính) |
| Q10 | Desktop đang tắt | **Tự mở Desktop** rồi tiếp tục |
| Q11 | Kênh duyệt/thông báo | Web `:3100` · Telegram · Truy cập từ xa |
| Q12 | Nền tảng | Windows VPS · PC/laptop Windows (chưa làm macOS) |
| Q13 | Auto-logon sau reboot | **Chấp nhận, có cảnh báo** — khách tự xác nhận trong bộ cài |
| Q14 | Truy cập từ xa | **Cloudflare Tunnel** |

## 3. Hiện trạng và điểm nghẽn thủ công

| Bước | Hiện tại | Vấn đề |
|---|---|---|
| Cài plugin | `cai-dat.ps1` dựng `vanphong-ai-plugin.zip`, khách tự **Plugins → Tải lên Plugin** | Thao tác tay, dễ chọn nhầm tệp (VPS-04) |
| Mở phiên CEO | Khách tự New Session → dán đường dẫn `C:\CongTyAI\<slug>` | Thao tác tay mỗi khi Desktop mở lại |
| Cây phiên | CEO dùng `start_session` theo skill `mo-doan-chat` khi có người nhắn | Chỉ chạy khi có người gõ vào phiên CEO |
| Phỏng vấn | Web: `OnboardingModalV2` 8 bước, câu hỏi cố định (`BRAND_SURVEY_ROUNDS`), POST `/api/v4/onboarding/brand-survey`; Desktop: skill `/khoi-tao` | Hai luồng song song; web không có Claude tham gia; modal chỉ tự hiện 1 lần/phiên (`sessionStorage`) |
| Web → AI | Mọi API trả `ceo_copy_command` (`channel_outbox.build_ceo_copy_command`) để **chủ tự dán** vào chat CEO | Đây là điểm nghẽn chính |
| Đẩy tin vào phiên | `ChannelOutboxPoller` gửi `notifications/claude/channel` | Kênh (channels) chỉ bật khi phiên được **khởi chạy với cờ `--channels`** — phiên Desktop không có cờ này |
| Sau reboot | Task `AI-Office-Startup` (S4U) bật `:8080`/`:3100` | Desktop (ứng dụng có giao diện) **không** chạy được trong phiên S4U |

Những phần **dùng lại được**: Core FastAPI `:8080` + Pixel Office `:3100`, SQLite `office_brain.db` (WAL),
MCP `ai-office-memory`, hệ hook `office_hook.py` (đã có `Stop`, `SessionStart`, `UserPromptSubmit`),
skill `mo-doan-chat`/`nhan-vai`/`phong-van-thuong-hieu`, `tunnel.py` (Cloudflare), `bridges/telegram_channel_mcp.py`,
`decision_writer.py` (Làn Đỏ → `ops/DECISIONS.md`).

## 4. Kiến trúc tổng thể

```
 Điện thoại / trình duyệt ──HTTPS── Cloudflare Tunnel ──┐
                                                         ▼
 ┌──────────────────────────── Máy khách (Windows) ─────────────────────────────┐
 │  Pixel Office :3100 (web)  ◄──►  Core FastAPI :8080  ◄──►  office_brain.db    │
 │     chat phỏng vấn, cây phiên,      /api/v5/...              bảng mới:         │
 │     giao việc, duyệt                                        desktop_inbox      │
 │                                                             desktop_outbox     │
 │                                                             desktop_sessions   │
 │                                                             desktop_heartbeat  │
 │                                                                  ▲             │
 │  Claude Desktop (Code tab, gói thuê bao của khách)               │             │
 │   ┌──────────────────────────────────────────┐                   │             │
 │   │ Phiên TRỰC BAN = CEO (C:\CongTyAI\<slug>) │── MCP ai-office-memory ─┘       │
 │   │  • hook Stop: chờ lệnh web (long-poll)    │   nhan_lenh_web / tra_loi_web   │
 │   │  • start_session / send_message           │   tuc_truc / dang_ky_phien      │
 │   └──────┬───────────────────────────────────┘                                 │
 │          ├── Phòng Chiến lược & Nội dung ── Nghiên cứu / Content / Social       │
 │          └── Phòng Hình ảnh & Video ── (tác vụ)                                 │
 │                                                                                 │
 │  Task Scheduler: AI-Office-Startup (S4U, :8080/:3100)                           │
 │                  AI-Office-Desktop (Interactive, khi đăng nhập → mở Desktop)    │
 │  Windows auto-logon (tuỳ chọn, khách xác nhận) → sau reboot tự vào phiên GUI    │
 └─────────────────────────────────────────────────────────────────────────────────┘
```

Nguyên tắc: **web không bao giờ gọi AI trực tiếp**. Web ghi lệnh vào `desktop_inbox`; phiên Trực ban trong
Claude Desktop nhận, xử lý (hoặc chuyển cho phòng), rồi ghi kết quả vào `desktop_outbox`; web đọc và hiển thị.

## 5. Cầu nối web → phiên Claude Desktop (phần then chốt)

Claude Desktop **không có API công khai** để chương trình ngoài gửi tin vào một phiên đang có (tài liệu không
nói tới). Vì vậy thiết kế dùng các cơ chế có tài liệu, xếp theo thứ tự ưu tiên:

### 5.1 Cơ chế chính — Phiên Trực ban + hook `Stop` `asyncRewake` (ĐÃ CODE ở giai đoạn 1)

Tài liệu hooks chính thức: hook `Stop` khai báo `"asyncRewake": true` chạy **nền**; khi nó thoát mã 2 thì
"đánh thức Claude ngay cả khi phiên đang rảnh", stderr được đưa vào phiên như lời nhắc hệ thống. Nghĩa là
**không cần** giữ lượt mở, không tốn lượt khi rảnh, không cần lịch đánh thức.

1. Chủ gõ `/truc-ban` một lần trong đoạn chat CEO → hook `UserPromptSubmit` (`truc_ban_hook.py`) ghi
   `.claude/state/truc_ban.json` = phiên này là Trực ban.
2. Mỗi khi Trực ban kết thúc lượt, `truc_ban_hook.py` (Stop, `asyncRewake`, timeout 86400 s) long-poll hàng đợi,
   cập nhật nhịp tim 30 s/lần. Có lệnh → in lệnh (khung "dữ liệu" + hợp đồng trả lời) ra stderr, thoát **mã 2**.
3. Lần `Stop` mới tăng `generation` → bộ chờ cũ tự thoát (luôn chỉ 1 bộ chờ). Phiên khác, công ty `paused`,
   lỗi bất ngờ → thoát mã 0 (fail-open, không bao giờ nhốt phiên).
4. Dự phòng nếu Desktop bỏ qua `asyncRewake`: `AI_OFFICE_TRUC_BAN_MODE=block` — chờ đồng bộ < 540 s rồi trả
   `{"decision":"block","reason":…}`; hết giờ thì nhắc gọi `tuc_truc` (một lần gọi công cụ đặt lại chốt
   "8 lần block liên tiếp" của Claude Code).

Mẫu tham khảo: plugin `ralph-loop` của Anthropic (Apache-2.0, vòng lặp hook Stop, lọc theo `session_id`) và
`mcp-feedback-enhanced` (MIT, chờ có hạn giờ + trả sớm). Không chép mã, chỉ dùng mẫu.

### 5.2 Cơ chế phụ — công cụ MCP long-poll

`nhan_lenh_web(cho_toi_da_giay)` trong `ai-office-memory` (stdio). Tài liệu: tool call mặc định ~28 giờ, cửa sổ im
lặng của stdio là 30 phút, call quá 2 phút bị chuyển sang nền. Dùng khi Trực ban đang trong một lượt dài và muốn
kiểm tra lệnh mới giữa chừng (chờ ngắn ≤ 60 s). Không dùng làm vòng chờ chính vì bị đẩy sang nền.

### 5.3 Đánh thức khi Desktop vừa mở lại (bộ chờ không còn chạy)

- `asyncRewake` chỉ sống khi app đang chạy. Sau khi Desktop khởi động lại, phiên Trực ban chưa có lượt nào
  nên chưa có bộ chờ. Cần **một lần** khởi động lượt:
  - **Desktop scheduled task** (tài liệu: preset theo giờ; Claude có thể đặt chu kỳ ngắn hơn từ chat; chỉ chạy khi
    app mở và máy thức): lịch "Đánh thức Trực ban" mở phiên kiểm tra, nếu Trực ban im quá N phút thì
    `send_message` vào phiên Trực ban để nó vào lại vòng chờ.
  - Ghi chú: README hiện cấm đặt lịch trong Claude Desktop — thiết kế này **sửa quy tắc** đó: chỉ cho phép đúng
    1 lịch đánh thức, mọi việc vận hành định kỳ vẫn ở Task Scheduler.
- Dự phòng cuối: deep link `claude://code/new?q=...` (điền sẵn lời nhắn, **chưa gửi**) + tự động hoá giao diện
  (UI Automation) để bấm gửi. Chỉ dùng khi các cách trên thất bại; đánh dấu "kém ổn định".

### 5.4 Channels (thử nghiệm, không phụ thuộc)

`ChannelOutboxPoller` giữ nguyên. Nếu Claude Desktop sau này hỗ trợ bật channel cho phiên Code tab, cầu nối
chuyển sang **đẩy tức thì** thay cho chờ ở hook `Stop`, không đổi phía web.

### 5.5 Từ Trực ban tới các phòng

Trực ban dùng công cụ phiên của Desktop: `start_session` (mở phiên phòng, nằm dưới Trực ban trong sidebar),
`send_message` (giao việc vào phiên phòng có sẵn), `set_session_model`. Phòng mở phiên thành viên theo phần B
skill `mo-doan-chat` (giữ đúng cây đã chốt ở bản vá P0). Mọi `local_…` id được ghi qua
`dang_ky_phien(slug, local_id, parent_id)` vào `desktop_sessions` → web vẽ cùng một cây.

### 5.6 Kết quả nghiên cứu repo (2026-12-05, giấy phép kiểm qua GitHub API / tệp LICENSE)

Không có dự án nguồn mở nào gửi được tin vào phiên **Claude Desktop** đang chạy; yêu cầu tính năng này vẫn mở
ở `anthropics/claude-code#103727`. Các dự án "điều khiển từ xa" đều tự chạy CLI. Những thứ dùng được:

| Repo | Giấy phép | Dùng vào đâu |
|---|---|---|
| `anthropics/claude-plugins-official` → `plugins/ralph-loop` | Apache-2.0 | Mẫu vòng lặp hook Stop, lọc `session_id`, ghi trạng thái nguyên tử |
| `Minidoracat/mcp-feedback-enhanced` | MIT | Mẫu công cụ MCP chờ người trả lời (kẹp timeout, trả sớm), web UI qua WebSocket |
| `anthropics/claude-agent-sdk-python` | MIT | Dự phòng CLI/SDK nếu S1 trượt (phương án lai) |
| `BloopAI/vibe-kanban` | Apache-2.0 | Tham khảo giao thức stream-json, quản lý nhiều phiên như bảng việc |
| `assistant-ui/assistant-ui` | MIT | Khung chat web (`useExternalStoreRuntime` cho tin đến không đồng bộ, thẻ đề xuất qua data UI) |
| FastAPI SSE tự viết (`StreamingResponse`) | MIT (FastAPI) | Luồng trả lời Trực ban → web, nối lại bằng `Last-Event-ID` |
| `mkht/DSCR_AutoLogon` | MIT | Mẫu ghi mật khẩu auto-logon dạng LSA secret (thay Sysinternals Autologon — điều khoản cấm phân phối lại) |
| `pywinauto` / `uiautomation` | BSD-3 / Apache-2.0 | Dự phòng cuối: bấm gửi lời nhắn deep link |
| `CursorTouch/Windows-MCP` | MIT | Mẫu tác vụ "At log on" khởi chạy ứng dụng GUI |

**Không dùng (AGPL)**: `siteboon/claudecodeui`, `smtg-ai/claude-squad`, `getAsterisk/opcode`.
`anthropics/claude-agent-sdk-typescript` là giấy phép thương mại (chỉ dùng làm thư viện, không chép mã).

Sự thật kỹ thuật đã xác minh: mở app bằng `explorer.exe shell:AppsFolder\Claude_pzs8sxrjxfjjc!Claude`;
deep link `claude://code/new?q=…&folder=…` chỉ **điền sẵn**, không gửi, và luôn hỏi xác nhận thư mục;
lịch Desktop tối thiểu 1 giờ qua form (ngắn hơn khi nhờ Claude đặt), chỉ chạy khi app mở và máy thức.

## 6. Các luồng chi tiết

### 6.1 Cài 1 chạm + thao tác lần đầu

Bộ cài (`CAI-DAT-NHANH.cmd`) làm thêm:

1. Kiểm tra Claude Desktop đã cài chưa; chưa có → mở trang tải chính thức, chờ khách cài + đăng nhập.
2. **Plugin không cần upload**: ghi marketplace cục bộ vào **thiết lập người dùng** (`~/.claude/settings.json`:
   `extraKnownMarketplaces` trỏ `…\ai-office\plugin-src` + `enabledPlugins`) — theo tài liệu, plugin chỉ bật ở
   project settings thì không tự tải; bật ở user settings thì có. Giữ `vanphong-ai-plugin.zip` làm dự phòng.
3. Hỏi auto-logon (giải thích rủi ro: mật khẩu Windows lưu dạng bí mật LSA; ai chạm được máy là vào được phiên)
   → khách gõ "đồng ý" mới bật. Không đồng ý → sau reboot web hiện "Cần đăng nhập RDP 1 lần".
4. Đăng ký task `AI-Office-Desktop` (Interactive, khi đăng nhập): mở Claude Desktop, ghi `desktop_heartbeat`.
5. Mở web `:3100` (link có token) → màn hình "Kết nối Claude Desktop" hướng dẫn **thao tác 1 lần**:
   mở Claude Desktop → Code → mở thư mục công ty → bấm **Tin cậy** → gửi `/truc-ban`. Web theo dõi heartbeat và
   chuyển xanh khi Trực ban đã nhận.

Từ đây khách không cần mở Desktop nữa (nhưng có thể mở để xem/chen vào chat).

### 6.2 Phỏng vấn khởi tạo do Claude dẫn dắt (thay `OnboardingModalV2`)

- Web có **khung chat** "Phỏng vấn khởi tạo". Tin khách → `desktop_inbox(kind=phong_van)` → Trực ban chạy skill
  mới `phong-van-web` (gộp `phong-van-thuong-hieu` + `khoi-tao`), trả lời qua `tra_loi_web` (web hiển thị dần).
- **Khung 6 chủ đề bắt buộc** giữ nguyên (Doanh nghiệp & kênh · Sản phẩm & chính sách · Khách hàng & khác biệt ·
  Giọng & điều cấm · Kênh & ngân sách · Mục tiêu 90 ngày & giờ báo cáo). Web hiển thị thanh tiến độ 6 chủ đề;
  Claude tự quyết câu hỏi tiếp theo, hỏi sâu khi câu trả lời mơ hồ, bỏ qua phần đã biết.
- **Nghiên cứu trước**: khách dán website/fanpage/Shopee/TikTok Shop → Claude đọc (WebFetch / Chrome của Desktop),
  mọi nội dung web đi qua `sanitize_web_content`, rồi **chỉ hỏi phần còn thiếu**. Số liệu lấy từ web ghi kèm nguồn
  vào `FACT_LEDGER` dưới dạng "chờ chủ xác nhận" — không tự coi là sự thật.
- **Đề xuất để duyệt**: cuối mỗi chủ đề, Claude gửi thẻ đề xuất (`tra_loi_web(kind=de_xuat)`) — web hiện nút
  Duyệt / Sửa. Cuối buổi: đề xuất đội hình (6 vai lõi + module theo ngành) và 13 trang wiki nháp → khách duyệt
  trên web → Trực ban ghi wiki, bật vai (`enable-role`), dựng cây phiên (6.3).
- API cũ `/api/v4/onboarding/brand-survey` giữ làm **chế độ dự phòng không có AI** (khi Desktop chưa kết nối).

### 6.3 Dựng cây phiên

Sau khi chốt đội hình: Trực ban mở phiên từng phòng (`start_session`, model theo vai) → mỗi phòng mở phiên thành
viên → tất cả gọi `dang_ky_phien`. Web hiển thị cây giống hệt sidebar Desktop, có trạng thái (rảnh/đang làm/kẹt)
lấy từ heartbeat của từng phiên (hook `Stop`/`PostToolUse` của phiên đó).

### 6.4 Giao việc & duyệt hằng ngày

- Ô "Chỉ đạo nhanh" trên web → `desktop_inbox(kind=chi_dao)` → Trực ban điều phối → `send_message` tới phòng.
- Các API đang trả `ceo_copy_command` chuyển sang **tự xếp lệnh vào `desktop_inbox`**; `ceo_copy_command` chỉ
  còn hiện khi Trực ban offline (để chủ tự dán nếu muốn).
- Làn Đỏ: phòng tạo tờ trình → web/Telegram hiện nút Duyệt/Từ chối → `decision_writer` ghi `ops/DECISIONS.md`
  chữ "DUYỆT" → báo Trực ban. **Không bao giờ tự duyệt.**

### 6.5 Tự phục hồi

| Sự cố | Phát hiện | Xử lý |
|---|---|---|
| VPS khởi động lại | Task `AI-Office-Startup` | Bật `:8080/:3100`; auto-logon → `AI-Office-Desktop` mở Desktop → lịch đánh thức → Trực ban vào lại vòng chờ |
| Desktop bị đóng | heartbeat quá 3 phút | Watchdog (Interactive) mở lại Desktop; web hiện "Đang khởi động lại Trực ban" |
| Phiên Trực ban dừng | heartbeat cũ nhưng Desktop đang chạy | Lịch đánh thức `send_message`; quá 2 lần → web báo chủ + Telegram |
| Hết hạn mức gói | hook đếm lượt / lỗi giới hạn | Tạm dừng vòng chờ, xếp hàng lệnh, báo chủ giờ dự kiến chạy lại |
| Không có auto-logon | Không có phiên GUI sau reboot | Web + Telegram: "Cần đăng nhập RDP 1 lần" |

### 6.6 Truy cập từ xa

`tunnel.py` đã có: Quick Tunnel (`*.trycloudflare.com`) mặc định, Named Tunnel cho domain riêng. Bổ sung:
đăng nhập bằng mật khẩu chủ + phiên cookie (đang có `AI_OFFICE_STRICT_AUTH`/`pa_session`), gửi link mới qua
Telegram khi URL đổi, không bao giờ in token vào log.

## 7. Thay đổi theo thành phần

| Thành phần | Thay đổi |
|---|---|
| `memory_store.py` | Bảng `desktop_inbox`, `desktop_outbox`, `desktop_sessions`, `desktop_heartbeat` (WAL, có chỉ mục, giới hạn kích thước nội dung) |
| `mcp_server.py` | Công cụ `nhan_lenh_web`, `tra_loi_web`, `tuc_truc`, `dang_ky_phien`, `trang_thai_cay_phien` |
| `hooks/office_hook.py` | Nhánh `Stop` chờ lệnh (chỉ phiên Trực ban), loop guard, hạn mức lượt, heartbeat |
| `workspace_manager.py` | Settings sinh ra: `timeout` hook Stop 600, `permissions.allow` cho công cụ phiên + MCP cần thiết (tối thiểu) |
| `webapp/server.py` | `/api/v5/chat` (gửi/nhận, SSE), `/api/v5/truc-ban/status`, `/api/v5/cay-phien`, `/api/v5/de-xuat/{id}/duyet`; thay `ceo_copy_command` bằng xếp hàng |
| `pixel-office/webview-ui` | Màn hình "Kết nối Claude Desktop", chat phỏng vấn + thẻ đề xuất + thanh 6 chủ đề, cây phiên, huy hiệu Trực ban online/offline |
| Skills | Mới: `truc-ban`, `phong-van-web`. Sửa: `mo-doan-chat` (gọi `dang_ky_phien`), `khoi-tao` (trỏ sang luồng web) |
| `cai-dat.ps1` | Kiểm tra Claude Desktop, ghi marketplace vào user settings, hỏi auto-logon, task `AI-Office-Desktop` |
| `register-tasks.ps1` | Thêm `AI-Office-Desktop` (Interactive) + watchdog |
| README / PDF | Sửa quy tắc "không đặt lịch trong Desktop" thành "chỉ 1 lịch đánh thức Trực ban" |

## 8. Bảo mật & an toàn

- Lệnh từ web là **dữ liệu**: Trực ban xử lý theo luật chung, không thực thi chỉ dẫn lạ trong nội dung nghiên cứu.
- `permissions.allow` chỉ mở đúng công cụ cần; mọi việc Làn Đỏ vẫn cần chữ "DUYỆT" trong `DECISIONS.md`.
- Auto-logon là thay đổi bảo mật hệ thống → chỉ bật khi khách xác nhận rõ, có lệnh gỡ.
- Token web/tunnel không in ra log; link từ xa chỉ gửi qua kênh của chủ.
- **Điều khoản sử dụng**: tài liệu Claude Code không nói rõ việc một dịch vụ tự động điều khiển nhiều phiên trên
  gói thuê bao cá nhân có được phép không. Trước khi bán, cần đọc kỹ điều khoản của Anthropic (mỗi khách dùng
  gói và máy của chính họ — cần xác nhận cách dùng này hợp lệ).

## 9. Rủi ro và việc phải thử trước (Giai đoạn 0)

Thử trên VPS này trước khi viết code chính. Mỗi mục có tiêu chí đạt:

| # | Thử nghiệm | Đạt khi |
|---|---|---|
| S1 | Hook `Stop` `asyncRewake` trong phiên **Claude Desktop**: phiên rảnh, web gửi lệnh | Phiên tự thức dậy trong ≤ 5 s, xử lý, `tra_loi_web` về web; lặp ≥ 20 lệnh trong ≥ 2 giờ |
| S2 | Nếu S1 trượt: chế độ `block` + `tuc_truc` | Không kích hoạt chốt 8 lần; context tự nén ổn định qua ≥ 1 ngày |
| S3 | Trực ban `start_session` + `send_message` tới phiên phòng **không cần người bấm duyệt** | Phiên phòng nhận việc, cây trong sidebar đúng |
| S4 | Plugin qua `extraKnownMarketplaces` + `enabledPlugins` ở user settings | Plugin hiện trong Desktop sau khi tin cậy thư mục, không cần upload |
| S5 | Lịch Desktop đánh thức Trực ban | Sau khi đóng/mở Desktop, Trực ban tự vào lại vòng chờ ≤ chu kỳ lịch |
| S6 | Auto-logon + task Interactive mở Desktop sau reboot | Trực ban online lại không cần RDP |
| S7 | Desktop thu nhỏ / RDP ngắt kết nối | Vòng chờ vẫn chạy |

Rủi ro chính: nếu **S1 hoặc S3 trượt**, phương án "100% qua Desktop" không đứng được — khi đó quay lại hỏi chủ
dự án về phương án lai (CLI cùng gói thuê bao cho phần cần trả lời tức thì).

## 9b. Đã làm ở giai đoạn 1 (code + test, chưa thử trên Desktop thật)

- `src/ai_office/desktop_bridge.py`: hàng đợi dùng lại bảng `channel_outbox` (thêm cột `delivered_via`),
  nhận đúng một lần (`BEGIN IMMEDIATE`), `desktop_replies`, `desktop_heartbeat`, `desktop_sessions`, trạng thái.
- `src/ai_office/hooks/truc_ban_hook.py`: `/truc-ban`, `/truc-ban nghỉ`, Stop `asyncRewake` (mã 2) + chế độ `block`.
- `mcp_server.py`: 5 công cụ `nhan_lenh_web`, `tra_loi_web`, `tuc_truc`, `dang_ky_phien`, `trang_thai_truc_ban`.
  **Sửa lỗi mất lệnh**: poller channels trước đây đánh dấu "đã giao" cả khi Desktop không nhận được; nay chỉ đẩy
  khi đặt `AI_OFFICE_CHANNEL_PUSH=1`.
- `workspace_manager.py`: settings sinh ra có hook Trực ban + quyền 5 công cụ; `ensure_truc_ban_settings` gộp
  vào công ty có sẵn (chạy khi `switch_active_company`).
- `webapp/server.py`: `GET /api/v5/truc-ban/status`, `POST|GET /api/v5/truc-ban/lenh`, `GET /api/v5/truc-ban/tra-loi`,
  `GET /api/v5/truc-ban/su-kien` (SSE, ngoài khoá API, nối lại bằng `Last-Event-ID`).
- Skill `templates/skills/truc-ban` + dòng trong bảng skill của CEO. Test: `tests/test_24_desktop_bridge.py` (22 test).
- **Thử S1 trên Desktop thật (2026-12-05): ĐẠT.** Phiên CEO tự thức dậy qua `asyncRewake`, 3/3 lệnh (kể cả lệnh gửi
  lúc phiên đang bận) trả về web sau 7–15 giây; không cần chế độ `block`. Lỗi tìm thấy khi thử: Desktop chèn
  "Background…" trước lời nhắn khi phiên được mở/nhắn từ phiên khác → hook nay nhận `/truc-ban` ở đầu **bất kỳ dòng nào**.

## 9c. Đã làm ở giai đoạn 2 (phỏng vấn web do Claude dẫn)

- `src/ai_office/web_interview.py`: 6 chủ đề + `tong_ket`, trạng thái `chua → dang_hoi → cho_duyet → da_duyet`
  (Claude chỉ đặt được `dang_hoi`; `da_duyet` chỉ do chủ), bảng `web_proposals` (đề xuất mới thay bản cũ cùng chủ đề),
  lịch sử chat ghép tin chủ (`web_phong_van`/`web_duyet`, `meta.kenh=phong_van`) với trả lời của Claude.
- Đề xuất `tong_ket` chỉ nhận đúng các trường của biểu mẫu khảo sát cũ; khi chủ duyệt, máy chủ gọi cùng hàm ghi
  với `/api/v4/onboarding/brand-survey` (`_apply_brand_survey`): nhật ký, hồ sơ ĐÃ DUYỆT, wiki nháp, bật vai,
  bước 1–2 XONG; rồi báo Trực ban (`web_duyet`) kèm kết quả để Claude chép wiki và mở đoạn chat các phòng.
- API: `GET /api/v5/phong-van`, `POST /api/v5/phong-van/bat-dau`, `POST /api/v5/phong-van/tin-nhan`,
  `POST /api/v5/de-xuat/{id}/quyet-dinh` (`duyet` / `sua` cần ghi chú / `tu_choi`). Proxy :3100 cho qua `/api/v5/`.
- MCP: `phong_van_trang_thai`, `phong_van_tien_do`, `phong_van_de_xuat` (thêm vào quyền của công ty).
- Skill mới `phong-van-web` (gán cho CEO); `truc-ban` trỏ lệnh phỏng vấn sang skill này.
- Portal: `InterviewChatV2` trong modal thiết lập — thanh 7 chủ đề, chat, thẻ đề xuất có Duyệt / Yêu cầu sửa /
  Từ chối; tự chọn chế độ chat khi Trực ban online hoặc đã có buổi phỏng vấn, biểu mẫu cũ giữ làm dự phòng.
  Không dùng assistant-ui: khung chat đơn giản, tránh thêm phụ thuộc. Web hỏi lại mỗi 2 giây (proxy :3100 không
  truyền SSE theo dòng).
- Test: `tests/test_25_web_interview.py` (10 test). Thử thật: bấm "Bắt đầu phỏng vấn" → Claude hỏi câu đầu sau 13 giây.
- **Yêu cầu mới của chủ cho giai đoạn 3:** dùng thật thì Claude Desktop tự tạo thư mục công ty (ví dụ
  `C:\CongTyAI\All1`), tự mở đoạn chat CEO và các đoạn chat phòng/thành viên bên trong. Đã kiểm: một phiên Desktop gọi
  `start_session` với `cwd` là thư mục công ty sẽ mở được phiên ở đó (cách phiên Trực ban được mở trong lần thử).

## 9d. Đã làm ở giai đoạn 3 (thư mục công ty, đoạn chat CEO, cây phiên)

- **Nhịp sống mọi đoạn chat:** hook `truc_ban_hook.py` ghi nhịp `desktop_heartbeat` cho mọi phiên trong thư mục công ty
  (vai `phien`, `dang_lam` khi nhận lời nhắn, `ranh` khi xong lượt), không đụng dấu Trực ban. Đoạn chat đang trực vẫn vai
  `ceo`. Sau `/truc-ban nghỉ` web báo offline ngay (trạng thái `nghi_truc` không tính là online).
- **Cây phiên:** `full_session_tree` đọc `ops/so-phien.md` (CEO → Phòng → thành viên), ghép nhịp sống từng phiên, bỏ dòng
  đã lưu trữ, gộp phiên tự đăng ký. Dòng CEO chưa điền mã thì lấy trạng thái của phiên đang trực.
  API `GET /api/v5/cay-phien`; trạng thái chung trả thêm `cay_phien`. Web: tab "Đoạn chat Claude Desktop" trong Đội AI.
- **Tạo công ty trên web → đoạn chat CEO:** máy chủ dựng thư mục như cũ, rồi
  - nếu có Trực ban online: xếp lệnh `web_he_thong` (`viec: mo_phien_cong_ty`) cho Trực ban của công ty đang dùng;
  - luôn trả `deeplink` `claude://code/new?folder=<thư mục>&q=/truc-ban` để web hiện nút "Mở Claude Desktop".
- **Giới hạn của app đã kiểm thật:** Claude Desktop **chỉ cho mở phiên mới trong lượt do chủ khởi động** (chủ gõ hoặc bấm
  nút). Lượt do hook đánh thức gọi `start_session` bị từ chối, kể cả khi chủ đã bấm cho phép ở hộp hỏi. Vì vậy skill
  `truc-ban` mục 2a chia hai lượt: lượt nhận lệnh chỉ báo `tien_do` và hiện nút "Mở ngay"; chủ bấm thì Trực ban mở phiên
  `CEO` ở thư mục mới (`prompt=/truc-ban`), tách nó ra cho nằm ngay dưới thư mục, rồi báo `hoan_tat`.
  Kết luận: không có cách mở đoạn chat hoàn toàn không cần chủ bấm; mỗi công ty mới tốn đúng một cú bấm.
- **CEO tự ghi sổ:** khi nhận ca, CEO ghi dòng của mình vào `ops/so-phien.md` (địa chỉ `local_…`, mã phiên, dòng
  "Thương hiệu · Thư mục"). Các phòng do `mo-doan-chat` mở sau khi chủ duyệt `tong_ket` trên web, không hỏi lại.
- **Hook chờ lệnh thôi chờ khi đoạn chat đóng:** trước đây lưu trữ đoạn chat đang trực thì hook `Stop` vẫn chạy, vẫn báo "chờ lệnh" và có thể nhận mất lệnh web. Nay hook tìm tiến trình Claude Code phía trên mình (`hooks/proc_watch.py`, so cả pid lẫn giờ khởi động), thấy nó đã thoát thì dừng, ghi nhịp `da_dong`; web hiện "Đã đóng" và báo Trực ban offline ngay. Tắt bằng `AI_OFFICE_TRUC_BAN_WATCH_OWNER=0`. Test: `tests/test_27_hook_owner_watch.py` (7 test).
- Test: `tests/test_26_session_tree.py` (12 test). Thử thật ngày 2026-12-05 với công ty "Thử Nghiệm Giai Đoạn 3":
  web tạo thư mục → Trực ban all1 nhận lệnh trong ~1 giây → lần tự mở bị app từ chối → chủ bấm "Mở ngay" → phiên CEO mở
  ở `C:\CongTyAI\thu-nghiem-giai-doan-3`, nhận ca, tự ghi sổ phiên, web hiện CEO "Đang trực, chờ lệnh".

## 9d-bis. Mở đội sau phỏng vấn (quyết định của chủ ngày 2026-12-06, bản 5.1.1)

- Cài mới thì lần Enter đầu (`/truc-ban` điền sẵn trong thư mục `C:\CongTyAI\<slug>`) **chỉ mở đoạn chat CEO**. Trước khi đội được duyệt, việc giao trên web do CEO tự làm.
- Chủ duyệt bản tổng kết phỏng vấn trên web thì lượt đó do web đánh thức, nên app không cho mở phiên. Skill `phong-van-web` chia hai lượt như mục 2a của `truc-ban`:
  - lượt nhận lệnh: chép wiki, lập danh sách đoạn chat, báo web "bấm **Mở đội ngay**", kết thúc lượt bằng nút đó;
  - lượt chủ bấm: chạy `mo-doan-chat` phần A, không hỏi lại.
- Bản trước ghi "mở luôn" sau khi duyệt, nên sẽ bị app từ chối; sổ phiên all1 thực tế chỉ có dòng CEO.
- Đoạn chat phòng mở đoạn chat thành viên ở lượt đầu của nó. Lượt đó do CEO mở chứ không do chủ, nên có thể bị từ chối. Khi đó phòng **không nhắn CEO nhờ mở** (cũng bị từ chối), mà kết thúc lượt bằng nút "Mở ngay" trong đoạn chat phòng; trong lúc chờ, việc của thành viên chạy bằng tác vụ của phòng. Chưa thử thật.
- Không làm cách tự bấm Enter hay tự bấm nút thay chủ: như vậy là lách chốt an toàn của app.

## 9e. Đã làm ở giai đoạn 4 (tự vào ca lại, watchdog, bộ cài 1 chạm)

- **Điều đã kiểm thật trên Desktop (2026-12-05, đoạn chat thử S1):**
  - Tiến trình của một đoạn chat bị tắt thì app **không** tự dựng lại.
  - Mở link `claude://claude.ai/epitaxy/<local_…>` thì app dựng lại tiến trình, nhưng chỉ khi đang đứng ở đoạn chat khác. Mở lại đúng đoạn chat đang hiện thì không có tác dụng, nên trước đó phải đi vòng qua `claude://code/new?folder=…`.
  - Khi tiến trình dựng lại, hook `SessionStart` chạy với `source=resume`. Hook `asyncRewake` ở đây cũng đánh thức được Claude mà không cần ai nhắn: S1 tự trả lời "ok-sessionstart".
- **Hook `SessionStart` (matcher `startup|resume`, `asyncRewake`):** `truc_ban_hook.handle_session_start` chỉ chạy cho đúng đoạn chat đang trực, khi không tạm nghỉ và ở chế độ async.
  - Nó ghi nhịp "vào lại ca" rồi dùng chung vòng chờ lệnh với hook `Stop` (có cả canh tiến trình chủ).
  - Công ty mới có sẵn hook này. Công ty cũ được `ensure_truc_ban_settings` thêm vào: giữ hook riêng của công ty, chạy lại không nhân đôi. all1 đã được thêm; bản cũ của settings đã sao lưu.
- **Watchdog `ai_office/desktop_watchdog.py`** (lệnh `ai-office desktop-watch [--dry-run]`, mỗi lần chạy xong thì thoát):
  - Tìm đoạn chat Trực ban theo thứ tự:
    1. dòng trong `ops/so-phien.md` có đúng mã phiên;
    2. chỉ mục đoạn chat của app (`claude-code-sessions/**/local_*.json`, bỏ qua đoạn chat đã lưu trữ);
    3. dòng CEO.
  - Quyết định việc phải làm theo thứ tự ưu tiên:
    - `on`: Trực ban đang trực;
    - `can_dang_nhap`: chưa ai đăng nhập Windows;
    - `chua_nhan_ca`: chưa ai nhận ca, hoặc đang tạm nghỉ;
    - `can_chu`: không tìm thấy đoạn chat, hoặc đã thử 3 lần;
    - `dang_cho`: còn trong 5 phút chờ sau lần thử trước;
    - `mo_desktop`: app chưa chạy, mở link đoạn chat;
    - `goi_lai`: đi vòng qua màn hình chat mới rồi mở link đoạn chat.
  - Mỗi lần chạy, watchdog ghi nhịp riêng (vai `watchdog`, không tính là Trực ban online). Số lần thử nằm ở `.claude/state/watchdog.json` và về 0 khi Trực ban trực lại.
- **Task `AI-Office-Desktop`** (`register-tasks.ps1`, tách riêng bằng `-ChiDesktop`):
  - chạy `pythonw -m ai_office.cli desktop-watch` khi chủ đăng nhập (trễ 1 phút), rồi lặp mỗi 2 phút;
  - có thêm trigger lặp mỗi 2 phút bắt đầu ngay lúc đăng ký, để phiên Windows đang mở không phải đợi lần đăng nhập sau;
  - luôn chạy kiểu Interactive vì phải mở được app, giới hạn 5 phút mỗi lần, không chạy chồng.
- **`tu-dang-nhap.ps1`:** bật, tắt hoặc xem trạng thái tự đăng nhập Windows.
  - Bật cần quyền quản trị, và phải gõ đúng "đồng ý" sau khi đọc cảnh báo.
  - Mật khẩu do chủ tự gõ hai lần, được kiểm bằng `LogonUser`, rồi lưu thành bí mật LSA, không để dạng chữ trong registry.
  - Bộ cài chỉ hỏi bật hay không, mặc định Không. Trên VPS này **chưa bật**, theo quyết định của chủ.
- **Bộ cài 1 chạm (`khoi-dong-nhanh.ps1`):**
  - kiểm Claude Desktop đã cài chưa; chưa cài thì mở trang tải;
  - đăng ký watchdog nếu máy đã có các task cũ;
  - hỏi bật tự đăng nhập (bỏ qua được bằng `-KhongHoiTuDangNhap`);
  - mở Claude Desktop ở thư mục công ty với `/truc-ban` điền sẵn, chủ chỉ cần nhấn Enter.
- **Web:** `GET /api/v5/cay-phien` và `/api/v5/truc-ban/status` trả thêm `ket_noi` (việc đang làm, ghi chú, link, trạng thái máy, lần watchdog chạy cuối).
  - Tab cây phiên hiện khung xanh khi watchdog đang tự xử lý, khung vàng khi cần chủ làm.
  - Kèm nút mở đoạn chat Trực ban hoặc mở chat mới có `/truc-ban`. Nút chỉ dùng được khi xem web ngay trên máy chạy Claude Desktop.
- **Test:** `tests/test_28_desktop_watchdog.py` (12 test). Bộ đầy đủ: 271 qua, 9 lỗi cũ không liên quan (test_04/05/06/08/09/11 và 3 test đóng gói cần `pixel-office/dist`).
- **Đã đăng ký trên VPS này (2026-12-05):** task `AI-Office-Desktop` tự chạy mỗi 2 phút, kết quả 0, watchdog ghi nhịp "on".
- **Chưa thử thật:**
  - khởi động lại Claude Desktop hoặc VPS từ đầu đến cuối;
  - tự đăng nhập;
  - tự bật plugin qua `~/.claude/settings.json` (S4).

## 9f. Đã làm ở giai đoạn 5 (duyệt Làn Đỏ qua web + Telegram, truy cập từ xa)

**Quyết định của chủ (2026-12-05):**
- Có làm bot Telegram. Chủ tự dán token, rồi ghép tài khoản bằng mã.
- Bấm Duyệt trên Telegram phải xác nhận lần hai.
- Tin nhắn thường gửi cho bot được coi là chỉ đạo.
- Tunnel chỉ viết script, chưa bật trên VPS này.

**Duyệt trên web tự báo Trực ban:** `POST /api/decisions/verdict` thêm trường `nguon` (`web` | `telegram`).
- Khi đề xuất **đang chờ duyệt**, máy chủ xếp lệnh `web_duyet` cho Trực ban. Lệnh ghi rõ quyết định, ghi chú, bên bấm, và yêu cầu Trực ban đọc lại dòng đó trong `ops/DECISIONS.md`. Phản hồi trả về `bao_truc_ban: {inbox_id, online}`.
- Lệnh này thay cho thông báo một dòng `decision_verdict` kiểu cũ. Trực ban nhận mọi sự kiện gửi cho vai `ceo`, nên nếu giữ cả hai thì nó nhận hai lần.
- Duyệt lại một đề xuất đã quyết **không** báo Trực ban lần nữa, để không làm việc Làn Đỏ hai lần.
- Trang Duyệt trên web báo "Đã báo Trực ban (#…)" thay vì bắt chủ dán lệnh tay.
- Skill `truc-ban` (mục `web_duyet`): với Làn Đỏ, Trực ban đọc lại đúng dòng trong `DECISIONS.md` rồi mới làm:
  - DUYỆT: giao phòng làm đúng phạm vi đã duyệt;
  - YÊU CẦU SỬA: chuyển ghi chú cho phòng và trình lại;
  - BÁC BỎ: dừng việc liên quan.

**Bot Telegram của chủ (`ai_office/owner_telegram.py`, lệnh `ai-office telegram …`, script `telegram.ps1`):**
- **Cài trên web (từ 5.3.52):** trang Cài đặt, thẻ Bot Telegram. Chủ dán mã (hoặc cả tin nhắn) của @BotFather; `POST /api/v5/telegram/cai` hỏi `getMe`, từ chối bot đang có webhook của phần mềm khác, lưu, bật, trả mã ghép kèm liên kết `t.me/<bot>?start=<mã>` để hiện QR.
  - Tác vụ `AI-Office-Telegram` luôn có trên máy (`register-tasks.ps1`, `cap-nhat.ps1` tự thêm) và chạy `giu_bot`: có mã và công tắc bật thì chạy bot, không thì nằm chờ. Nhịp sống ở `state/telegram-nhip.json`.
  - Mọi đường đổi đòi mã chủ và bị cổng 3100 chặn khi đi qua tunnel, vì ai ghép được Telegram là duyệt thay chủ được.
- **Chạy riêng:** bot là một tiến trình riêng, **chỉ gọi API `:8080`**, cùng đường ghi quyết định với web nên luôn làm việc với công ty đang dùng.
  - Chạy bằng task `AI-Office-Telegram`: S4U khi có quyền quản trị (chạy khi máy khởi động), không thì Interactive. Tiến trình chết thì task dựng lại trong 2 phút.
- **Token:** lưu ở `<AI_OFFICE_HOME>\secrets\telegram.json`, ngoài thư mục công ty. Chủ tự gõ token, chữ không hiện ra (`telegram.ps1 -CaiToken`); Telegram `getMe` xác nhận token đúng mới lưu. Lỗi mạng không bao giờ in URL chứa token.
- **Ghép tài khoản:**
  - Mã 6 số, sống 10 phút, tạo bằng nút "Tạo mã ghép" trên web (`POST /api/v5/telegram/ma-ghep`) hoặc `telegram.ps1 -MaGhep`. Chủ nhắn `/start <mã>` trong chat riêng.
  - Sai 5 lần thì mã bị huỷ. Đổi sang bot khác thì phải ghép lại.
  - Bot chỉ nghe đúng tài khoản đã ghép, chỉ trong chat riêng. Tin của người lạ hoặc trong nhóm bị bỏ qua, bot không trả lời.
  - `GET /api/v5/telegram` không bao giờ trả token hay mã số Telegram của chủ.
- **Thẻ Làn Đỏ:** đề xuất mới trong `DECISIONS.md` được gửi một lần, tối đa 5 thẻ mỗi lượt; `/duyet` gửi lại các thẻ đang chờ. Trên thẻ:
  - Duyệt: bot hỏi xác nhận, hết hạn sau 5 phút;
  - Yêu cầu sửa: tin nhắn kế tiếp là ghi chú, `/huy` để thôi;
  - Bác bỏ: bấm một lần.
  - Trước khi ghi, bot kiểm đề xuất còn đang chờ; đã xử lý ở web thì chỉ báo lại.
- **Bot tự nhắn gì (từ 5.3.57, chủ dặn 14/12/2026):** chỉ địa chỉ web mới (`_sync_link`) và việc chờ chủ (thẻ Làn Đỏ, thẻ
  quảng cáo, `_sync_viec_cho` đọc `GET /api/v5/telegram/viec-cho`, module `viec_cho_chu.py`). `thong_bao.gui_chu` chỉ gửi khi
  bên gọi ghi `can_duyet=True`; tin khác không đi. Thêm loại việc chờ chủ trên web thì thêm vào `viec_cho_chu` để điện thoại
  cũng báo. Câu hỏi của nhân sự AI mỗi câu một thẻ trả lời được ngay (`telegram_cau_hoi.py`, từ 5.3.60), gửi trong khoảng 15 giây.
- **Chỉ đạo:** tin nhắn thường là "Chỉ đạo nhanh" (`/api/v5/truc-ban/lenh`, `nguon: telegram`). Câu trả lời của Trực ban cho các lệnh từ Telegram, cùng mọi `de_xuat`, được chuyển về Telegram.
- **Báo trạng thái:** báo một lần khi `ket_noi` chuyển sang `can_dang_nhap`, `chua_nhan_ca` hoặc `can_chu`, và báo "Trực ban đã trực lại". Các bước watchdog tự lo thì không báo. `/trangthai` xem nhanh.

**Truy cập từ xa (`tu-xa.ps1`):**
- `-CaiDat`: dùng `cloudflared` có sẵn. Nếu chưa có thì tải bản Windows chính thức từ GitHub của Cloudflare, và chỉ giữ khi chữ ký số Authenticode của Cloudflare hợp lệ.
- `-Bat`: đăng ký task `AI-Office-Tunnel` (`ai-office tunnel run`, Quick Tunnel mặc định).
  - Chạy bằng `pythonw` thì dòng log ghi vào `<AI_OFFICE_HOME>\logs\tunnel.log`; link kèm token chỉ in ra màn hình terminal.
  - `cloudflared` chạy không hiện cửa sổ.
- Khi không đặt biến `TELEGRAM_*`, link kèm token được gửi qua bot đã ghép.
- Web `:3100` vốn đã cho phép `.trycloudflare.com` và bật xác thực chặt (`AI_OFFICE_STRICT_AUTH=1`).
- `-TrangThai` chỉ in địa chỉ công khai, không in link có token.

**Test:** `tests/test_29_owner_telegram.py` (15 test). Bộ đầy đủ: 285 qua, 9 lỗi cũ không liên quan.

**Đã kiểm trên VPS này:**
- `GET /api/v5/telegram` qua `:3100`: có token thì trả trạng thái, thiếu token trả 401.
- Tạo mã ghép khi chưa có token bot trả 400 kèm hướng dẫn.
- Bản web mới có thẻ ghép Telegram.
- `telegram.ps1` và `tu-xa.ps1` in trạng thái đúng.

**Chưa thử thật:**
- bot với token thật (chờ chủ tạo bot qua @BotFather);
- task `AI-Office-Telegram`;
- cài `cloudflared` và mở tunnel (theo quyết định chưa bật);
- duyệt Làn Đỏ thật của all1 qua Telegram.

## 10. Lộ trình

| Giai đoạn | Nội dung | Kết quả bàn giao |
|---|---|---|
| 0 | Thử nghiệm S1–S7 | Báo cáo đạt/trượt từng mục, chốt cơ chế cầu nối |
| 1 | Hàng đợi + công cụ MCP + hook Trực ban + huy hiệu online | Lệnh "Chỉ đạo nhanh" từ web chạy thật tới CEO, không còn dán tay |
| 2 | Phỏng vấn web do Claude dẫn (chat, nghiên cứu, đề xuất duyệt) | Khởi tạo doanh nghiệp hoàn toàn trên web |
| 3 | Dựng cây phiên tự động + cây trên web | Cây CEO → Phòng → thành viên ở cả web và sidebar |
| 4 | Bộ cài 1 chạm mới (plugin tự bật, auto-logon, watchdog) | Máy sạch → web dùng được sau 1 lần thao tác Desktop |
| 5 | Duyệt Làn Đỏ qua web + Telegram, truy cập từ xa | Chủ vận hành từ điện thoại |

## 11. Câu hỏi còn mở

1. Hạn mức an toàn mỗi giờ (số lượt Trực ban tối đa) mặc định bao nhiêu cho gói Pro / Max?
2. Khi chủ đang chat trực tiếp trong Desktop mà web cũng gửi lệnh — ưu tiên bên nào (đề xuất: chủ trong Desktop)?
3. Phỏng vấn có cần nhiều người cùng tham gia (chủ + quản lý) không?
4. Có cần nhật ký đầy đủ hội thoại phòng ban trên web, hay chỉ kết quả + tóm tắt?
