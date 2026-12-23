# Triển Khai VanPhongAI 24/7 Trên Windows VPS (Windows Server 2022 / Windows 11)

Bộ công cụ này giúp vận hành **VanPhongAI v5.0** theo **Mô hình Lai 24/7 (Hybrid Runtime)** trên một VPS Windows, tách biệt hoàn toàn **Engine** (`d:\Viet\VanPhongAI`) và **Workspace từng doanh nghiệp** (`D:\CongTyAI\<slug>\`), chuyển đổi nóng chỉ bằng **1 lệnh** mà không rò rỉ dữ liệu hay bí mật.

> Thư mục `deploy/vps/` (Linux Ubuntu 24.04 systemd/tmux) vẫn được giữ nguyên độc lập nếu bạn cần triển khai trên Linux sau này.

---

## 1. Kiến Trúc Vận Hành Lai 24/7

| Lớp vận hành | Công cụ sử dụng | Vai trò & thời điểm dùng |
|---|---|---|
| **Lớp tương tác (Ngày 1–14)** | App **Claude Desktop** mở đúng thư mục `D:\CongTyAI\<slug>\` | Phỏng vấn `/khoi-tao`, duyệt 13 trang `wiki/*.md`, huấn luyện vai từ `Lv.1 → Lv.3`, duyệt tay & đăng đa kênh qua Chrome. **Không đặt lịch `Scheduled` bên trong Claude Desktop.** |
| **Lớp dịch vụ nền Singleton** | `start-office.ps1` / `stop-office.ps1` | Chạy nền Python FastAPI Core (`127.0.0.1:8080`) và Văn phòng 2D/3D Pixel Office (`127.0.0.1:3100`) cho công ty chính (`active_company`). Công ty khác đang bật chạy song song trên cặp cổng riêng (`:8081`/`:3101`…), vào chung qua `:3100`; xem `docs/35-nhieu-cong-ty-mot-cua.md`. |
| **Lớp tự chạy 24/7 (Task Scheduler)** | `register-tasks.ps1` + `run-scheduled-ops.ps1` | Tự sống lại sau reboot / ngắt RDP; chạy việc Python xác định (`07h`, `08h`, `3h`, `21h`, `22h`, `03h`) và gọi `ai-office run-scheduled-agent` cho các vai đã đạt `Lv.5`. |

---

## 2. Cài Đặt Môi Trường (Không Cần Admin, Không Cần `winget`, Kiểm `SHA256`)

Toàn bộ phần mềm nhị phân (`Node.js LTS`, `FFmpeg GPL`, `uv`, `PortableGit`, `GitHub CLI`) được kiểm tra mã băm **SHA256** trước khi giải nén vào `%USERPROFILE%\.ai-office` (hoặc biến môi trường `AI_OFFICE_HOME`):

```powershell
# Bước 1: Kiểm tra chỉ đọc 100% (không tạo file, không sửa PATH)
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\cai-dat.ps1 -Muc kiem

# Bước 2: Cài đặt theo nhu cầu
#   -Muc 0 : Lõi VanPhongAI Python [neural,web,creative] + cài/dựng pixel-office
#   -Muc 1 : Văn phòng 2D/3D (Node.js + VanPhongAI core + pixel-office + Git Bash nếu máy chưa có + công cụ video cơ bản)
#   -Muc 2 : Video cơ bản (FFmpeg + Python autovideo + VanPhongAI core)
#   -Muc 3 : Đầy đủ Video + Văn phòng 2D/3D (khuyên dùng cho VPS vận hành)
#   -Muc 4 : Đầy đủ + PortableGit + GitHub CLI
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\cai-dat.ps1 -Muc 3

# Tùy chọn giọng đọc offline dự phòng (MIT, CPU local) cho vai san-xuat:
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\cai-dat.ps1 -Phan zerotts
```

*(Trên macOS / Linux dùng bản tương đương `bash deploy/windows-vps/cai-dat.sh kiem` hoặc `bash deploy/windows-vps/cai-dat.sh 3`.)*

---

## 3. Quy Tắc Đặt Bí Mật Ngoài Workspace (Bắt Buộc)

**TUYỆT ĐỐI KHÔNG** tạo tệp `.env` hoặc lưu mật khẩu/token bên trong thư mục workspace của doanh nghiệp (`D:\CongTyAI\<slug>\`).

> Từ bản 5.1.2, thư mục dữ liệu máy mặc định là `%USERPROFILE%\.ai-office` thay cho `%LOCALAPPDATA%\ai-office`: Claude Desktop bản MSIX ảo hoá `AppData` của các lệnh chạy từ đoạn chat (VPS-07). Bản cài cũ ở `AppData` giữ nguyên chỗ cũ.

Mọi bí mật đặt tập trung bên ngoài tại `%USERPROFILE%\.ai-office\secrets\` (hoặc `$env:AI_OFFICE_HOME\secrets\`):

1. **Bí mật cấp máy (`%USERPROFILE%\.ai-office\secrets\_runtime.env`):**
   ```dotenv
   # Dùng cho gói Claude Max 20x / Pro khi chạy headless `claude -p` (Lv.5)
   CLAUDE_CODE_OAUTH_TOKEN=sk-ant-oat01-...
   ```
   > **Cấm đặt `ANTHROPIC_API_KEY` cho lịch tự chạy:** Cả `run-scheduled-ops.ps1` và `headless_runner.py` đều chủ động tẩy `ANTHROPIC_API_KEY` khỏi môi trường tiến trình con để tránh phát sinh phí API ngoài gói thuê bao.

2. **Bí mật riêng từng doanh nghiệp (`%USERPROFILE%\.ai-office\secrets\<slug>.env`):**
   ```dotenv
   SEPAY_WEBHOOK_API_KEY=...
   TELEGRAM_BOT_TOKEN=...
   TELEGRAM_ALLOWED_USER_IDS=...
   ```
   Khi `start-office.ps1` chạy, script chỉ nạp `<slug>.env` vào tiến trình Python Core `:8080`, **không bao giờ in giá trị ra stdout/log**, và xóa khỏi biến môi trường trước khi khởi chạy `:3100`.

---

## 4. Khởi Tạo & Chạy Doanh Nghiệp Đầu Tiên

```powershell
# 1. Khởi tạo workspace doanh nghiệp độc lập (tự ghi vào %USERPROFILE%\.ai-office\workspaces.json)
.\bin\ai-office.cmd init-company --slug nha-khoa-a --name "Nha Khoa A" --path "D:\CongTyAI\nha-khoa-a" --industry dich-vu-dia-phuong

# 2. Kiểm tra sức khỏe & kiểm toán an toàn workspace
.\bin\ai-office.cmd --workspace "D:\CongTyAI\nha-khoa-a" doctor --audit-safety

# 3. Khởi động dịch vụ nền (:8080 + :3100)
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\start-office.ps1

# 4. Dừng sạch dịch vụ nền khi bảo trì
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\stop-office.ps1
```

Mở **Claude Desktop** vào đúng thư mục `D:\CongTyAI\nha-khoa-a`, kiểm tra dòng `Thương hiệu · Thư mục` đầu tệp `ops\so-phien.md`, và bắt đầu giai đoạn huấn luyện Ngày 1–14.

---

## 5. Chạy Nhiều Công Ty, Đổi Công Ty Chính & Tạm Dừng

```powershell
# Bật thêm quan-cafe-b chạy cùng lúc với nha-khoa-a (không dừng công ty nào; bấm trên web cũng được)
.\bin\ai-office.cmd switch quan-cafe-b --song-song

# Đổi công ty chính (máy chạy một công ty thì công ty cũ nghỉ; máy đang chạy nhiều công ty thì các công ty kia vẫn chạy) (dừng :3100/:8080 -> checkpoint WAL công ty cũ -> đổi active_company -> bật công ty mới -> kiểm /api/overview)
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\switch-company.ps1 -Company quan-cafe-b

# Hoặc tạm dừng toàn bộ doanh nghiệp (active_company = null; mọi lịch Task Scheduler sẽ tự bỏ qua an toàn)
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\switch-company.ps1 -PauseOnly
```

Sau khi chạy `switch-company.ps1`, mở đúng đường dẫn thư mục vừa in ra trên màn hình trong **Claude Desktop** để tránh nhắn nhầm vào phiên `local_...` của doanh nghiệp cũ.

---

## 6. Đăng Ký Windows Task Scheduler 24/7

```powershell
# Xem trước 7 tác vụ mà KHÔNG thay đổi Task Scheduler hệ thống
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\register-tasks.ps1 -DryRun

# Đăng ký thật 7 tác vụ 24/7 (thêm -RunWithoutLogon trên Windows Server nếu chạy S4U khi đóng RDP)
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\register-tasks.ps1

# Chạy thử thủ công 1 mốc vận hành (thêm -DryRun để không gọi claude -p thật)
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\run-scheduled-ops.ps1 -Job 3h
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\run-scheduled-ops.ps1 -Job 07h -DryRun

# Gỡ sạch toàn bộ 7 tác vụ khi ngừng vận hành
powershell -NoProfile -ExecutionPolicy Bypass -File .\deploy\windows-vps\register-tasks.ps1 -Unregister
```

### Danh sách 7 tác vụ 24/7

| Tên tác vụ | Lịch chạy | Hành động |
|---|---|---|
| `AI-Office-Startup` | Khi Windows khởi động (+30s) | `start-office.ps1` (bật công ty chính ở `:8080` & `:3100`, rồi các công ty chạy song song) |
| `AI-Office-Ops-3h` | Mỗi 3 giờ (`00:00`, `03:00`...) | `run-scheduled-ops.ps1 -Job 3h` — quét im lặng task kẹt >3h |
| `AI-Office-Daily-07h` | Hằng ngày `07:00` | `doctor --audit-safety` + lịch Lv.5 `kham-thanh-toan-07h30` |
| `AI-Office-Daily-08h` | Hằng ngày `08:00` | `quick-cmd "Duyệt gì hôm nay?"` + lịch Lv.5 `quet-noi-dau-08h` (+ Thứ Hai `phan-tich-doi-thu-t2`) |
| `AI-Office-Daily-21h` | Hằng ngày `21:00` | `quick-cmd "Báo cáo nhanh"` + lịch Lv.5 `tong-ket-21h` |
| `AI-Office-Daily-22h` | Hằng ngày `22:00` | `quick-cmd "Tổng kết tuần"` (ROI/doanh thu) + lịch Lv.5 `doi-soat-22h` (+ Chủ Nhật `bao-cao-roi-cn`) |
| `AI-Office-Backup-03h` | Hằng ngày `03:00` | Sao lưu nguyên tử `office_brain.db` (giữ 14 bản) + checkpoint WAL + kiểm toán an toàn đêm |

> **Lưu ý quyền Administrator:** Để đăng ký tác vụ `AI-Office-Startup` (`AtStartup`) hoặc chạy với `-RunWithoutLogon` (`S4U` khi đóng RDP), hãy mở PowerShell bằng **Run as Administrator** và chạy `register-tasks.ps1` một lần trên Windows Server.
>
> Có nhiều công ty đang chạy thì `run-scheduled-ops.ps1` làm lần lượt từng công ty; thêm `-Company <slug>` để chạy riêng một công ty.
>
> Nếu công ty đang ở trạng thái `paused` hoặc `active_company` là `null`, `run-scheduled-ops.ps1` lập tức in `skipped: company paused` và thoát mã `0`.

---

## 7. Khắc Phục Sự Cố Nhanh

- **Tiếng Việt bị lỗi chữ trên PowerShell 5.1:** Mọi tệp `.ps1` trong thư mục này đều lưu dạng **UTF-8 có BOM** chuẩn NFC; không lưu đè lại bằng Notepad/trình soạn thảo bỏ BOM trên Windows PowerShell 5.1.
- **Lệnh `switch-company.ps1` báo SQLite WAL bận:** Chắc chắn bạn đã đóng kết nối đang mở trực tiếp `.memory\office_brain.db` và chạy `stop-office.ps1` trước.
- **Pixel Office `:3100` chưa khởi động:** Chạy `npm --prefix pixel-office run build` hoặc `.\deploy\windows-vps\cai-dat.ps1 -Phan pixel-office` để dựng `pixel-office\dist\cli.js` và `pixel-office\dist\webview\index.html`.
- **Nâng cấp Engine mà giữ nguyên chỉnh sửa doanh nghiệp:** Chạy `.\bin\ai-office.cmd --workspace "<workspace>" upgrade-company` (dry-run 3 chiều mặc định) rồi thêm `--apply` sau khi rà soát.
