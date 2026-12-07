# Kiểm tra & cài môi trường (làm 1 lần trên mỗi máy)

Cần 4 thứ: **Node.js ≥ 18**, **Python 3**, **ffmpeg + ffprobe**, rồi các gói trong dự án (Remotion qua `npm install`, `edge-tts` + `numpy` qua `pip`). Máy phải có mạng (edge-tts đọc giọng qua mạng).

## 1. Kiểm tra

Chạy từng lệnh, lệnh nào KHÔNG in ra số phiên bản = thiếu:

```bash
node --version      # cần v18 trở lên
python --version    # Mac/Linux thử thêm: python3 --version
ffmpeg -version
ffprobe -version
```

⚠️ Windows: `python --version` mà KHÔNG in phiên bản (hoặc mở Microsoft Store) = đó chỉ là lối tắt giả của Windows, Python CHƯA cài thật.

Báo người dùng bằng lời dễ hiểu: "Máy đang thiếu X, Y. Mình cài giúp nhé, bạn chỉ cần bấm đồng ý khi được hỏi." Rồi cài phần thiếu, KHÔNG cài lại phần đã có.

## 2. Cài phần thiếu

**Trong VanPhongAI:** chạy bộ cài `deploy/windows-vps/cai-dat.ps1 -Muc 3` (Windows VPS) hoặc `deploy/windows-vps/cai-dat.sh` (Linux/macOS), rồi kiểm lại bằng `ai-office video check-env`. Script tự tải bản zip chính thức, kiểm SHA256, cài Python 3.12 riêng vào `AI_OFFICE_HOME` (mặc định `%USERPROFILE%\.ai-office`), không cần winget hay quyền quản trị, và tự nạp lại PATH. Có biến `AI_OFFICE_VIDEO_PYTHON` (hoặc `ALL1_PYTHON`) thì chạy Python bằng biến đó. Các lệnh bên dưới chỉ dành cho khi dùng kit ngoài VanPhongAI.


**Windows** (dùng `winget`, có sẵn trong Windows 10/11):
```powershell
winget install -e --id OpenJS.NodeJS.LTS --accept-source-agreements --accept-package-agreements
winget install -e --id Python.Python.3.12 --accept-source-agreements --accept-package-agreements
winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
```
Nếu Windows hiện hộp thoại xin quyền quản trị → dặn người dùng bấm **Yes**.
Máy không có `winget` → hướng dẫn người dùng tải tay: nodejs.org (bản LTS), python.org (tích ô "Add python.exe to PATH"), ffmpeg qua gyan.dev.

**Mac** (dùng Homebrew):
```bash
brew --version || /bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"
brew install node python ffmpeg
```
Cài Homebrew sẽ hỏi mật khẩu máy Mac → người dùng tự gõ, agent KHÔNG gõ hộ.

**Linux (Ubuntu/Debian):**
```bash
sudo apt update && sudo apt install -y nodejs npm python3 python3-pip ffmpeg
```
(Ubuntu cũ có thể ra Node < 18 → cài bản mới từ nodejs.org / NodeSource.)

## 3. Bắt máy nhận phần vừa cài

Cài xong, cửa sổ lệnh CŨ chưa thấy lệnh mới (PATH chưa nạp lại). Hai cách:
- **Cách chắc chắn:** dặn người dùng **tắt hẳn rồi mở lại ứng dụng agent (Claude Code, Codex, Antigravity…)**, rồi nói lại "làm video" → agent kiểm tra lại từ bước 1.
- **Windows, muốn chạy tiếp ngay:** trong PowerShell, đặt dòng này trước lệnh cần dùng:
  ```powershell
  $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User")
  ```
  (ffmpeg cài qua winget đôi khi vẫn phải mở lại app mới nhận.)

Kiểm tra lại bước 1 tới khi đủ cả 4 lệnh ra phiên bản.

## 4. Cài gói cho dự án video

Sau khi đã copy `kit/` về thư mục dự án (xem README-REMOTION.md, Bước 2):
```bash
npm install
pip install edge-tts numpy      # lỗi "pip not found" thì dùng: python -m pip install edge-tts numpy
```

Thử nhanh cho chắc: `npx remotion still Explainer out/test.png --frame=30` ra được ảnh là môi trường OK.

## Lỗi hay gặp

| Triệu chứng | Nguyên nhân / cách xử lý |
|---|---|
| `'node' is not recognized` / `command not found` ngay sau khi cài | Chưa mở lại ứng dụng agent (bước 3) |
| `npm install` báo lỗi mạng / quá lâu | Mạng chặn npm: thử lại, hoặc đổi mạng |
| edge-tts `NoAudioReceived` | Mạng chập chờn: chạy lại script (đã có retry) |
| Lần render đầu rất lâu | Remotion tải Chrome headless lần đầu (~100 MB), chỉ 1 lần |
| Công ty > 3 người dùng Remotion | Cần mua giấy phép công ty tại remotion.dev (cá nhân / công ty ≤ 3 người: miễn phí) — nhắc người dùng |
