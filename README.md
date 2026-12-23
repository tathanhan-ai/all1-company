# VanPhongAI OS v5.0 — Hệ Điều Hành Văn Phòng AI Đa Phòng Ban Cho Doanh Nghiệp Việt Nam

> **Nền tảng Văn phòng AI v5.0 hoàn toàn tự chủ (`Self-Hosted` / gói `.zip` bàn giao thương mại nội bộ — không phụ thuộc Notion hay GitHub công khai)** dành cho doanh nghiệp Việt Nam chạy trên gói **Claude Pro / Max 20x**. Tích hợp **16 vai mô-đun (6 lõi + 10 module mở rộng + ghế `#17+`)**, **93/93 kỹ năng chuẩn hóa**, **Bộ nhớ SQLite đa thời gian (`VN-FTS5` + `sqlite-vec` ONNX INT8) + 13 trang Wiki + 13 sổ `ops/` & `campaigns/`**, **Văn phòng Sống 2D Flat / 3D Chibi / 3D Pixel Voxel (16+ bàn làm việc)**, **Dây chuyền video `autovideo` + Remotion**, và **Vận hành Lai 24/7 (`Hybrid Worker`)**.

---

## 1. Tổng Quan Kiến Trúc VanPhongAI OS v5.0

```text
┌────────────────────────────────────────────────────────────────────────────────────────────┐
│ TẦNG 5: VĂN PHÒNG SỐNG 2D FLAT / 3D CHIBI / 3D PIXEL VOXEL (`pixel-office/`, `:3100`)     │
│ • 16+ bàn làm việc (6 vai lõi + 10 module + ghế mở rộng #17+), chuyển 2D <-> 3D tức thì   │
│ • Ngăn kéo VnOfficeDrawer: 10 bước triển khai • Đội ngũ mô-đun • Mô hình AI • Chờ duyệt   │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ TẦNG 4: ĐỘI NGŨ 16 VAI MÔ-ĐUN & 93/93 KỸ NĂNG CHUẨN HÓA (`templates/`)                    │
│ • 6 vai lõi (bật sẵn): ceo, leader, nghien-cuu, content, media, social                     │
│ • 10 vai module (bật dần qua /vanphong-ai:them-nhan-su): facebook-ads, google-ads,         │
│   tiktok-ads, web-seo, san-xuat, sale-cskh, san-pham-dao-tao, seeding, so-lieu, ky-thuat  │
│ • Plugin toàn cục (.claude-plugin/) CHỈ lộ đúng 9 lệnh vòng đời & autovideo;               │
│   40 skill lõi + 45 skill module giữ cô lập 100% bên trong từng workspace công ty          │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ TẦNG 3: KỶ LUẬT VẬN HÀNH & DÂY CHUYỀN VIDEO THỰC CHIẾN (`office_ops.py` + `autovideo/`)   │
│ • Thang tin cậy 5 nấc (Lv.1..Lv.5) + Cầu chì hạ cấp ban đêm + Làn Đỏ khóa cứng <= Lv.3    │
│ • Sổ chấm mù mô hình (ops/mo-hinh.md) • Chấm chéo 5×2 = 10 • Đối soát VietQR / SePay       │
│ • Dây chuyền Autovideo (21 script Python, 15 công thức video, 86 SFX, edge-tts/ZeroTTS)    │
│   + Remotion Kit dựng video khung dọc 1080x1920 tự động kiểm QA (ai-office video)          │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ TẦNG 2: BỘ NHỚ ĐA THỜI GIAN TIẾNG VIỆT + 13 WIKI + 13 SỔ VẬN HÀNH (`office_brain.db`)     │
│ • SQLite WAL + VN-FTS5 (đ/Đ -> d/D) + sqlite-vec E5-Small INT8 ONNX (0 GPU, 0 API ngoài)   │
│ • 13 trang wiki/*.md phân tầng VERIFIED vs HYPOTHESIS + tự đồng bộ sang CURRENT_RULES.md   │
│ • 13 sổ ops/ & campaigns/ • Nâng cấp 3 chiều an toàn (ai-office upgrade-company)           │
├────────────────────────────────────────────────────────────────────────────────────────────┤
│ TẦNG 1: CÔ LẬP ĐA DOANH NGHIỆP & VẬN HÀNH LAI 24/7 (`Hybrid Worker`)                       │
│ • Tách biệt tuyệt đối Engine vs Workspace từng công ty + bí mật ngoài workspace (secrets/) │
│ • Ngày 1–14: tương tác qua Claude Desktop • Tự chạy 24/7: Windows Task Scheduler / systemd │
└────────────────────────────────────────────────────────────────────────────────────────────┘
```

### 9 Lệnh Toàn Cục Của Plugin Nội Bộ `vanphong-ai`

Plugin cục bộ tại `.claude-plugin/` chỉ đăng ký đúng **9 lệnh vòng đời & tiện ích** ở phạm vi toàn cục để không làm rối danh sách lệnh khi bạn mở dự án khác:

- `/vanphong-ai:khoi-tao` — Khởi tạo workspace công ty mới (phỏng vấn 6 lượt, duyệt đội hình, hỗ trợ cả chế độ **Đầy đủ SQLite/MCP** lẫn **Nhẹ tức thì thuần Markdown**).
- `/vanphong-ai:cai-dat` — Kiểm tra và cài đặt portable có kiểm mã SHA256 (Node.js, Python 3.12, FFmpeg, Pixel Office, ZeroTTS).
- `/vanphong-ai:van-phong` — Dựng, bật, tắt và chuyển nóng Văn phòng Sống 2D/3D (`http://127.0.0.1:3100`).
- `/vanphong-ai:them-nhan-su` — Bật dần từng vai module trong 10 vai mở rộng sau bước 7.
- `/vanphong-ai:kiem-tra` — Kiểm tra sức khỏe hệ thống và kiểm toán an toàn (`ai-office doctor --audit-safety`).
- `/vanphong-ai:nang-cap` — Nâng cấp workspace lên bản Engine mới bằng so sánh 3 chiều an toàn (bảo toàn 100% `wiki/`, `ops/`, `.memory/` và file đã tự sửa).
- `/vanphong-ai:dang-da-kenh-tu-dong` — Chuẩn bị gói đăng đa kênh & thao tác đăng qua Chrome dưới cổng duyệt Làn Đỏ.
- `/vanphong-ai:xuat-tai-lieu` — Xuất tài liệu thương hiệu đúng nhận diện (`wiki/bo-nhan-dien.md`) vào `thanh-pham/`.
- `/vanphong-ai:autovideo` — Dây chuyền sản xuất video dọc & dài thực chiến tích hợp Remotion và 86 hiệu ứng SFX.

---

## 2. Cách 1 — Cài Đặt Nhanh Từ Gói Bàn Giao `.zip` (Private Local Plugin `vanphong-ai`, 0 Cần GitHub)

Đây là đường triển khai chuẩn cho bản bàn giao thương mại trực tiếp trên Windows 10/11 (hoặc macOS/Linux):

1. **Giải nén gói bàn giao** `VanPhongAI-v5.0.0.zip` vào một thư mục cố định (ví dụ `C:\VanPhongAI` hoặc `D:\VanPhongAI`). Không đặt workspace công ty bên trong thư mục này.
2. **Chạy trình cài đặt 1-click:**
   - **Windows:** Nhấp đúp tệp **`CAI-DAT-NHANH.cmd`** ngay tại thư mục vừa giải nén (tự chạy `deploy\windows-vps\cai-dat.ps1 -Muc 1 -DangKyPlugin` để tự kiểm/cài Node.js LTS >= 20 nếu máy sạch chưa có, cài Git kèm Git Bash cho Claude nếu máy chưa có, dựng môi trường Python bền vững ở `%USERPROFILE%\.ai-office`, cài nhanh gói runtime Fastify cho bản `pixel-office/dist` dựng sẵn, đặt biến `AI_OFFICE_ENGINE_ROOT`, và tự đăng ký Plugin nội bộ `vanphong-ai`; nếu gọi riêng `-Muc 0` thì script vẫn tự động cài Node.js LTS portable nếu máy thiếu `npm`).
   - **macOS / Linux:**
     ```bash
     AI_OFFICE_DANG_KY_PLUGIN=1 bash deploy/windows-vps/cai-dat.sh 1
     ```
   - *Ghi chú khi chưa có lệnh `claude` trên PATH:* Trong **Claude Desktop**, mở **Plugins → Add local marketplace → chọn thư mục giải nén `VanPhongAI-v5.0.0`** để kích hoạt Plugin `vanphong-ai`.
3. **Khởi tạo doanh nghiệp đầu tiên:**
   - Tạo một thư mục trống riêng cho công ty nằm ngoài Engine (ví dụ `D:\CongTyAI\ten-thuong-hieu`).
   - Mở thư mục đó trong **Claude Desktop** và gõ:
     ```text
     /vanphong-ai:khoi-tao
     ```
   - Nếu sau này cần thêm dây chuyền video đầy đủ (FFmpeg + thư viện xử lý ảnh/giọng đọc), chỉ cần chạy `/vanphong-ai:cai-dat` (hoặc `CAI-DAT-NHANH.cmd -Muc 3 -DangKyPlugin`).
4. **Cài lại hoặc chuyển máy, bộ nhớ cũ đã sao lưu lên GitHub:**
   - Chạy `KHOI-DONG-VAN-PHONG.cmd`, đặt đúng tên công ty cũ, rồi trả lời `c` ở câu hỏi lấy bộ nhớ cũ về. Đã qua bước đó thì nhấp đúp **`KHOI-PHUC-BO-NHO.cmd`** lúc nào cũng được.
   - Nhập địa chỉ kho và mã Token GitHub (gõ ẩn), xem ngày sao lưu, gõ `KHOI PHUC`. Bản đang có được cất vào `luu-tru/truoc-khoi-phuc-<giờ>/` trước khi thay.
   - Nhập lại bot Telegram, mở web từ xa, mã Google, kết nối quảng cáo: bí mật, ảnh và video không nằm trong bản sao lưu.
5. **Nâng cấp khi nhận bản `.zip` mới:**
   - Giải nén bản `.zip` mới ra chỗ bất kỳ, nhấp đúp **`CAP-NHAT.cmd`** trong thư mục vừa giải nén, bấm Yes khi Windows hỏi quyền. Tệp tự nhận ra bản đang cài và làm luôn. Từ lần sau có thể nhấp đúp `CAP-NHAT.cmd` ngay trong thư mục đang cài: nó tự tìm gói mới ở Tải xuống và Màn hình nền.
   - Bản mới vào đúng thư mục đang cài (tên thư mục giữ như cũ), luật và skill của công ty được cập nhật theo. Dữ liệu, bot Telegram, truy cập từ xa giữ nguyên; lỗi thì tự quay về bản cũ.
   - Lỡ xoá thư mục cài (hay xoá dở) mà công ty còn: cũng nhấp đúp `CAP-NHAT.cmd` trong gói mới giải nén. Nó cài lại vào đúng chỗ cũ, công ty và bộ nhớ giữ nguyên; cần mạng. `CAI-DAT-NHANH.cmd` chỉ dùng cho máy chưa cài.

> **Thư mục dữ liệu máy (`AI_OFFICE_HOME`):** từ bản 5.1.2 mặc định là `%USERPROFILE%\.ai-office`. Claude Desktop bản MSIX ảo hoá thư mục `AppData` của mọi lệnh chạy từ đoạn chat, nên thư mục tạo trong `%LOCALAPPDATA%` từ Claude chỉ nằm trong kho riêng của app; task và dịch vụ chạy ngoài không thấy (VPS-07). Bản cài cũ đã có `%USERPROFILE%\.ai-office` thì giữ nguyên chỗ cũ.

> **Quy tắc bảo mật bí mật bắt buộc:** Mọi khóa API / token (`CLAUDE_CODE_OAUTH_TOKEN`, `SEPAY_WEBHOOK_API_KEY`, `TELEGRAM_BOT_TOKEN`...) chỉ đặt ngoài workspace tại `%USERPROFILE%\.ai-office\secrets\<slug>.env` (Windows) hoặc `~/.ai-office/secrets/<slug>.env` (macOS/Linux). Tuyệt đối không đặt `.env` bên trong thư mục workspace công ty.

---

## 3. Cách 2 — Triển Khai Windows VPS 24/7 (Private Git + Task Scheduler)

Khi vận hành 24/7 trên **Windows Server 2022 / Windows 11 VPS** theo mô hình Lai (Claude Desktop cho Ngày 1–14 + Windows Task Scheduler cho 7 tác vụ định kỳ & vai `Lv.5` không cần mở RDP):

- Xem hướng dẫn vận hành đầy đủ tại [**`deploy/windows-vps/README.md`**](deploy/windows-vps/README.md).
- Các lệnh vận hành cốt lõi trên Windows VPS:
  ```powershell
  # 1. Kiểm tra chỉ đọc 100% và cài đặt đầy đủ môi trường + Plugin nội bộ
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\cai-dat.ps1 -Muc kiem
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\cai-dat.ps1 -Muc 3 -DangKyPlugin

  # 2. Khởi chạy / dừng sạch dịch vụ nền (:8080 Core API + :3100 Văn phòng 2D/3D)
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\start-office.ps1
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\stop-office.ps1

  # 3. Chuyển nóng sang công ty khác trên cùng VPS (dừng -> checkpoint WAL -> đổi active -> bật lại)
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\switch-company.ps1 -Company <slug>

  # 4. Xem trước và đăng ký 7 tác vụ Windows Task Scheduler 24/7
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\register-tasks.ps1 -DryRun
  powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\register-tasks.ps1
  ```

---

## 4. Cách 3 — Triển Khai Linux VPS Ubuntu 24.04 (24/7 `systemd` + `tmux` — Kho Git Engine)

> **Lưu ý phạm vi gói bàn giao:** Bộ kịch bản Linux VPS tại **`deploy/vps/`** chỉ có trong **kho Git Engine nguồn** (không đóng gói kèm trong file `.zip` bàn giao Windows/desktop cho khách hàng).

Bộ kịch bản triển khai độc lập cho Linux VPS Ubuntu 24.04 LTS nằm tại thư mục **`deploy/vps/`** trong kho Git Engine:

```bash
# 1. Cài đặt trọn gói Python Core (:8080), Build 2D/3D Web Office (:3100), zram & systemd
bash deploy/vps/install-vps.sh

# 2. Nạp OAuth Token gói Claude Max 20x (tự động chặn ANTHROPIC_API_KEY)
sudo bash deploy/vps/setup-claude-20x-token.sh

# 3. Khởi động dịch vụ nền 24/7 (tmux -L ai-office + KillMode=process)
sudo systemctl start ai-office-core ai-office-web ai-office-maintenance.timer ai-office-cron.timer

# 4. Mở truy cập từ xa Zero-Trust (không mở port public trên tường lửa VPS)
bash deploy/vps/zero-trust/tailscale-serve.sh
```

---

## 5. Đóng Gói Bản Phát Hành `.zip` Bàn Giao Doanh Nghiệp (Kho Git Engine)

> **Lưu ý phạm vi gói bàn giao:** Các script phát hành & kiểm thử khuôn mẫu **`scripts/package_release.py`** và **`scripts/validate_templates.py`** nằm trong **kho Git Engine nguồn** dành cho đội phát hành/kỹ thuật (không cần và không đóng gói trong file `.zip` bàn giao khách hàng).

Để xuất gói `.zip` thương mại sạch (tự chạy `scripts/validate_templates.py`, đóng gói sẵn bản dựng `pixel-office/dist/`, tự loại bỏ 100% `.git/`, `.venv/`, `node_modules/`, `.memory/`, `tests/`, `.claude/`, `agents/`, `.mcp.json`, `CLAUDE.md`, `*.map`, `*.env`, `secrets/`, và xuất kèm tệp `.sha256` kiểm chứng):

```bash
# Chạy kiểm thử trước khi đóng gói (không ghi file)
python scripts/package_release.py --dry-run

# Đóng gói bản phát hành chuẩn vào dist/VanPhongAI-v5.0.0.zip + .sha256
python scripts/package_release.py

# Hoặc xuất trực tiếp cây plugin sạch ra thư mục riêng (0 agents/, 0 .mcp.json)
python scripts/package_release.py --extract-to /path/to/clean-plugin
```

---

## 6. Kiểm Chứng Nhanh & Bản Đồ Mã Nguồn

- **Kiểm tra khuôn mẫu (93/93 skills, 16 vai, 13 wiki, UTF-8 NFC/LF — trong kho Git Engine):** `python scripts/validate_templates.py`
- **Kiểm tra sức khỏe & kiểm toán an toàn workspace:** `.\bin\ai-office.cmd --workspace "<ws>" doctor --audit-safety`
- **Kiểm tra môi trường dây chuyền video:** `.\bin\ai-office.cmd video check-env`
- **Các thư mục lõi:**
  - `.claude-plugin/` — Manifest Plugin nội bộ `vanphong-ai` (`marketplace.json`, `plugin.json`).
  - `src/ai_office/` — Lõi Python v5.0: bộ nhớ đa thời gian, quản trị đa workspace, thang tin cậy `Lv.1..Lv.5`, cầu nối `SePay/VietQR` & `Telegram`, nâng cấp 3 chiều, dây chuyền `autovideo` và worker chạy nền.
  - `mcp/office_memory_mcp.py` — Máy chủ MCP kết nối trực tiếp vào `.memory/office_brain.db`, wiki, tác vụ và kiểm tra video.
  - `templates/` — Khuôn mẫu chuẩn v5.0 (16 hồ sơ vai, 13 trang wiki, 13 sổ `ops/` & `campaigns/`, 40+1 skill lõi, 45 skill module, 8 skill vòng đời, 6 mẫu ngành).
  - `pixel-office/` — Văn phòng Sống 2D Flat / 3D Chibi / 3D Pixel Voxel (16+ bàn làm việc + `VnOfficeDrawer`).
  - `deploy/windows-vps/` — Bộ cài đặt SHA256 và vận hành 24/7 cho Windows/macOS/Linux desktop & Windows VPS (có trong cả gói `.zip`).
  - `deploy/vps/` & `scripts/` *(chỉ có trong kho Git Engine)* — Kịch bản Linux VPS Ubuntu 24.04 (`systemd` + `tmux`) và công cụ đóng gói/kiểm định phát hành (`package_release.py`, `validate_templates.py`).
  - `THIRD-PARTY-NOTICES.md` & `LICENSES/` — Thông báo nguồn mở & giấy phép bên thứ ba đầy đủ.
