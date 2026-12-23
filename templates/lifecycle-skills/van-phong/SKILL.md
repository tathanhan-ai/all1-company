---
name: van-phong
description: "Dùng khi chủ doanh nghiệp muốn dựng, mở, xem, tắt hoặc chuyển công ty trên Văn phòng Sống 2D/3D tích hợp (2D Flat, 3D Chibi, 3D Pixel Voxel với 16+ bàn làm việc và ngăn kéo VnOfficeDrawer) của VanPhongAI v5 tại http://127.0.0.1:3100."
---

# Văn phòng trực quan 2D/3D (`/van-phong`)

Skill này vận hành **Văn phòng Sống tích hợp (`pixel-office/`)** của **VanPhongAI v5** — hiển thị đội ngũ nhân sự AI theo thời gian thực ở cả 3 chế độ **2D Flat**, **3D Chibi** và **3D Pixel Voxel** với **16+ bàn làm việc** (6 vai lõi + 10 vai module + ghế mở rộng `#17+`), nối trực tiếp vào Python FastAPI Core (`http://127.0.0.1:8080/api/overview`) và ngăn kéo điều khiển `VnOfficeDrawer`.

## Trước khi bắt đầu

Kiểm tra trạng thái workspace và bộ dựng giao diện theo thứ tự:

| Thấy gì | Làm gì |
|---|---|
| Chưa có `company.json` hoặc chưa có `ops/tien-do-trien-khai.md` | Dừng. Báo chủ chạy `/khoi-tao` (`ai-office init-company`) trước |
| Chưa có bản dựng `pixel-office/dist/cli.js` hoặc `pixel-office/dist/webview/index.html` | Báo chủ cần dựng gói `pixel-office` (Bước 1 bên dưới), chờ chủ đồng ý rồi mới cài/dựng |
| Dịch vụ đang chạy sẵn trên `:8080` và `:3100` | Kiểm nhanh `http://127.0.0.1:8080/api/overview` và đi thẳng sang Bước 3 (Mở và đọc văn phòng) |
| Chưa khởi chạy dịch vụ | Trình 4 ý ngắn bên dưới; chủ đồng ý rõ mới chạy Bước 1–2 |

Bốn ý bắt buộc nói rõ với chủ trước khi chạy:
1. Văn phòng dùng để **quan sát trực quan trạng thái đội ngũ** và **bấm duyệt qua API an toàn** (mọi hành động Làn Đỏ vẫn cần chủ tự duyệt).
2. Dịch vụ chạy cục bộ trên chính máy/VPS này ở địa chỉ chỉ-nội-bộ (`127.0.0.1:8080` cho Core API và `127.0.0.1:3100` cho giao diện Pixel Office), không mở cổng ra mạng công cộng.
3. Bí mật doanh nghiệp chỉ được nạp vào tiến trình Core `:8080` từ tệp ngoài workspace (`<AI_OFFICE_HOME>/secrets/<slug>.env`), tuyệt đối không gửi sang giao diện trình duyệt hay in ra nhật ký.
4. Một máy chạy được nhiều công ty cùng lúc, mỗi công ty một CEO, một máy chủ và một kho riêng, nhưng chỉ có **một link web, một lần đăng nhập**. Bot Telegram thì mỗi công ty một bot riêng, cài ở trang Cài đặt của công ty đó. Chủ xem công ty nào thì chọn ở danh sách công ty góc trên trái trang web; các công ty kia vẫn làm việc. `switch-company.ps1` chỉ dùng khi đổi **công ty chính** (công ty giữ `:8080`/`:3100`, web của nó là cửa vào chung).

## Bước 1: Kiểm tra & dựng `pixel-office/`

Kiểm tra Node.js (`>= v20`) và sản phẩm dựng tại `<ENGINE_ROOT>/pixel-office/dist/cli.js` cùng `<ENGINE_ROOT>/pixel-office/dist/webview/index.html`:

- Thiếu Node.js hoặc thiếu bản dựng `pixel-office`: đọc `.claude/skills/cai-dat/SKILL.md` và chạy bộ cài chuẩn (sau khi chủ đồng ý):
  - Windows / Windows VPS: `powershell -NoProfile -ExecutionPolicy Bypass -File "<ENGINE_ROOT>\deploy\windows-vps\cai-dat.ps1" -Muc 0` (hoặc `-Muc 1` nếu máy chưa có Node.js LTS, hoặc `-Phan pixel-office`).
  - macOS / Linux: `bash "<ENGINE_ROOT>/deploy/windows-vps/cai-dat.sh" 1` (hoặc `npm --prefix "<ENGINE_ROOT>/pixel-office" run build` khi máy đã có Node.js `>= 20`).
- Có thể chạy nhanh `ai-office doctor` để xác nhận trường `"pixel_2d_3d_office_built": true`.

**Xong khi:** cả `pixel-office/dist/cli.js` và `pixel-office/dist/webview/index.html` đã tồn tại.

## Bước 2: Khởi chạy, dừng và chuyển nóng công ty

### Trên Windows / Windows VPS (bộ script chuẩn `deploy/windows-vps/`)

| Thao tác | Lệnh chuẩn |
|---|---|
| Khởi chạy Core `:8080` + Pixel Office `:3100` cho công ty đang `active` | `powershell -NoProfile -ExecutionPolicy Bypass -File "<ENGINE_ROOT>\deploy\windows-vps\start-office.ps1"` |
| Dừng sạch `:3100` trước, chờ `worker.lock`, dừng `:8080` và checkpoint SQLite WAL | `powershell -NoProfile -ExecutionPolicy Bypass -File "<ENGINE_ROOT>\deploy\windows-vps\stop-office.ps1"` |
| Bật thêm một công ty chạy song song (công ty đang chạy không bị đụng) | Trên web: bấm vào công ty đang ghi "Tạm dừng" ở danh sách góc trên trái. Lệnh tương đương: `ai-office switch <slug> --song-song` |
| Dừng riêng một công ty chạy song song | `powershell -NoProfile -ExecutionPolicy Bypass -File "<ENGINE_ROOT>\deploy\windows-vps\stop-office.ps1" -Company <slug>`. Khởi động lại máy thì công ty đó lại chạy; muốn nghỉ hẳn: chủ bấm nút tạm dừng cạnh tên công ty trên web |
| Đổi công ty chính (dừng → checkpoint WAL → `ai-office switch` → bật lại) | `powershell -NoProfile -ExecutionPolicy Bypass -File "<ENGINE_ROOT>\deploy\windows-vps\switch-company.ps1" -Company <slug>` |
| Tạm dừng toàn bộ doanh nghiệp (`active_company = null`) | `powershell -NoProfile -ExecutionPolicy Bypass -File "<ENGINE_ROOT>\deploy\windows-vps\switch-company.ps1" -PauseOnly` |

### Trên macOS / Linux

1. Khởi chạy Core API: `AI_OFFICE_ROOT="<workspace>" ai-office serve --host 127.0.0.1 --port 8080`
2. Khởi chạy giao diện Pixel Office: `node "<ENGINE_ROOT>/pixel-office/dist/cli.js" --host 127.0.0.1 --port 3100`
3. Chuyển công ty: dừng hai tiến trình trên, chạy `ai-office switch <slug>`, rồi khởi chạy lại với workspace mới.

**Xong khi:** `http://127.0.0.1:8080/api/overview` trả JSON hợp lệ đúng `slug` của công ty đang hoạt động, và `http://127.0.0.1:3100` mở được văn phòng.

## Bước 3: Mở và đọc Văn phòng Sống (`http://127.0.0.1:3100`)

Chủ mở trình duyệt (hoặc ngăn Browser của Claude Desktop) tới địa chỉ:
- Giao diện Văn phòng Sống: `http://127.0.0.1:3100`
- Kiểm tra nhanh sức khoẻ Core API: `http://127.0.0.1:8080/api/overview`

### Ba chế độ hiển thị trực quan (16+ bàn làm việc)

- **2D Flat:** Sơ đồ văn phòng pixel 2D nhìn từ trên xuống, rõ vị trí bàn làm việc theo từng khu phòng ban (`CEO`, `Chiến lược & Nội dung`, `Hình ảnh & Video`, `Quảng cáo & Số liệu`, `Kinh doanh`, `Kỹ thuật` và bàn mở rộng `#17+`).
- **3D Chibi:** Văn phòng 3D góc nhìn diorama với nhân vật GLB mềm mượt, thể hiện trạng thái đang gõ phím, di chuyển bàn giao, chấm chéo hoặc chờ duyệt.
- **3D Pixel Voxel:** Văn phòng 3D phong cách khối voxel sắc nét, đồng bộ 100% cùng bảng đội hình `office_roster` và sự kiện thời gian thực từ hook `office_hook.py`.

### Cách đọc ngăn kéo điều khiển `VnOfficeDrawer`

Mở ngăn kéo `VnOfficeDrawer` trên giao diện để theo dõi và thao tác các bảng chính:

| Khu vực trong `VnOfficeDrawer` | Nội dung hiển thị | Thao tác an toàn của chủ |
|---|---|---|
| **10 bước triển khai** | Tiến độ onboarding 10 bước đồng bộ từ `onboarding_steps` và `ops/tien-do-trien-khai.md` | Theo dõi bước hiện tại, xem bằng chứng hoàn thành |
| **Đội ngũ mô-đun** | Danh sách 6 vai lõi + 10 vai module + vai tùy biến `#17+`, trạng thái `BẬT`/`TẮT`, nấc tin cậy theo kỹ năng | Xem đội hình; bật/tắt vai module khi chủ chủ động bấm hoặc chạy `/them-nhan-su` |
| **Mô hình AI** | Phân bổ `haiku` / `sonnet` / `opus` và đề xuất nâng/hạ bậc từ sổ chấm mù `ops/mo-hinh.md` | Xem đề xuất chấm mù; chỉ đổi bậc khi chủ bấm duyệt kèm mã quyết định |
| **Chờ duyệt** | Danh sách tờ trình Làn Đỏ, trang `wiki/*.md` ở trạng thái `CHƯA DUYỆT`, và việc `CHỜ VẬN HÀNH` (`awaiting_ops`) | Chủ tự đọc, bấm `DUYỆT` / `YÊU CẦU SỬA` / `BÁC BỎ` hoặc nhập link bằng chứng bàn giao |

## Bước 4: Kiểm tra đồng bộ trực tiếp

1. Xác nhận trên `http://127.0.0.1:3100` hiển thị đúng tên công ty đang `active` và đúng số lượng nhân sự đang `BẬT` khớp với `ops/bots.md`.
2. Thử mở một phiên `＠[CEO]` hoặc chạy một lệnh đọc nhanh (`ai-office quick-cmd "Báo cáo nhanh"`) và xác nhận nhân vật CEO cập nhật trạng thái trên văn phòng.
3. Kiểm tra không có lỗi đỏ trong nhật ký runtime tại `<workspace>/nhat-ky/runtime/core-8080.err.log` và `pixel-3100.err.log`.

## Xử lý khi không chạy

| Triệu chứng | Cách xử lý |
|---|---|
| `http://127.0.0.1:3100` không mở được | Kiểm `pixel-office/dist/cli.js` đã dựng chưa (Bước 1) và xem `<workspace>/nhat-ky/runtime/pixel-3100.err.log` |
| Văn phòng mở được nhưng báo mất kết nối Core | Kiểm `http://127.0.0.1:8080/api/overview` và xem `<workspace>/nhat-ky/runtime/core-8080.err.log` |
| Báo công ty đang `paused` hoặc `active_company = null` | Chạy `switch-company.ps1 -Company <slug>` để kích hoạt công ty trước khi khởi chạy |
| Cổng `3100` hoặc `8080` đang bận | Chạy `stop-office.ps1` để dọn tiến trình cũ an toàn rồi chạy lại `start-office.ps1` |
| Nhân sự mới bật chưa hiện ghế mới | Bấm làm mới trên `VnOfficeDrawer` hoặc xác nhận `ai-office enable-role` đã đồng bộ xong với `:3100` |

## Luật cứng

- **Văn phòng chỉ để quan sát và bấm duyệt qua API an toàn.** Thứ nhìn thấy trên hoạt ảnh không thay thế nguồn sự thật trong `wiki/*.md` và `.memory/office_brain.db`.
- **Không bấm thay chủ:** tuyệt đối không tự bấm nút duyệt Làn Đỏ, duyệt wiki, đổi mô hình AI hay bật/tắt vai trên giao diện khi chưa có lời đồng ý rõ ràng của chủ trong chat.
- **Không lộ bí mật:** không in, không chép token, API key, mật khẩu hay nội dung `<AI_OFFICE_HOME>/secrets/<slug>.env` ra chat, tệp workspace hay giao diện trình duyệt.
- **Không cài phần mềm ngoài quy trình:** nếu thiếu Node.js hoặc bản dựng `pixel-office`, chỉ cài qua skill `cai-dat` (`deploy/windows-vps/cai-dat.ps1` hoặc `cai-dat.sh`) sau khi chủ đồng ý.
- **Không giết tiến trình bừa bãi khi đổi công ty:** luôn dùng `stop-office.ps1` / `switch-company.ps1` để chờ `worker.lock` và checkpoint SQLite WAL sạch sẽ.
- **Gặp lỗi:** chép nguyên văn thông báo lỗi và dòng nhật ký liên quan cho chủ, không tự đoán hay che giấu lỗi.
