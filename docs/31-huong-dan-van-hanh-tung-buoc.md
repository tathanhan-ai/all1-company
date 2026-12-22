# 31. Hướng dẫn vận hành từng bước VanPhongAI 5.3.1 (ngày cài cho khách)

Ngày viết: 2026-12-09. Dành cho **người cài đặt**: bạn tự tay dựng "văn phòng AI" trên Claude Desktop ở máy Windows (PC hoặc VPS) của một doanh nghiệp nhỏ, rồi dạy chủ shop dùng. Tài liệu đi từ trên xuống dưới, làm xong trong một ngày.

Nguồn chính, khi tài liệu này và nguồn lệch nhau thì **nguồn thắng**:

- [docs/28](28-cai-dat-tai-cho-va-thu-tay.md): danh sách việc tại chỗ, mục "ALL1 WorkFlow: việc của người cài đặt tại chỗ", mục "Phòng Quảng cáo (Meta): việc của người cài đặt tại chỗ". Đây là nguồn có thẩm quyền nhất.
- [docs/23](23-huong-dan-cai-tay-va-kiem-thu.md) (cài tay), [docs/25](25-ban-do-cho-chu.md) (chỗ Claude Desktop chờ chủ), [docs/20](20-so-loi-thuc-chien-vps-claude-desktop-2026-12-05.md) (sổ lỗi), [docs/22](22-tach-code-va-ban-cai.md) (bảng phiên bản, dòng "Bản 5.3.0").
- [docs/27](27-thiet-ke-fanpage-tu-chay.md) (Fanpage tự chạy), [docs/26](26-thiet-ke-video-va-dang-bai.md) (video và đăng bài).
- [Thiết kế Phòng Quảng cáo](superpowers/specs/2026-12-08-phong-quang-cao-design.md), [các quyết định giai đoạn A](superpowers/plans/2026-12-08-phong-quang-cao-a-quyet-dinh.md), [thiết kế duyệt trong chat](superpowers/specs/2026-12-09-duyet-trong-chat-design.md), [thiết kế ALL1 WorkFlow](superpowers/specs/2026-12-09-tich-hop-all1-workflow-design.md).

## Cách đọc

Mỗi bước ghi bốn ý:

- **Ai:** người cài đặt (bạn), chủ shop, hay AI (CEO và các vai).
- **Ở đâu:** cửa sổ nào, đoạn chat nào, trang web nào.
- **Làm:** gõ hay bấm đúng cái gì.
- **Đạt khi:** thấy gì là xong. Chưa đạt thì chưa sang bước sau.

Từ dùng trong tài liệu:

- **PowerShell thường:** cửa sổ PowerShell mở từ menu Start, chạy bằng tài khoản Windows của văn phòng. **Không phải** terminal trong Claude Desktop, không phải ô chat. Lệnh chạy từ trong Claude Desktop nằm trong vùng chứa của app (lỗi VPS-07, docs/20), dịch vụ bật ra sẽ sai chỗ.
- **Thư mục cài:** `C:\VanPhongAI` (thư mục bạn giải nén gói vào, bước 1.2). Mọi lệnh `deploy\windows-vps\...` chạy khi đang đứng ở thư mục này.
  - **Máy all1 hiện tại** có thư mục cài là `C:\VanPhongAI-v5.1.5` (tên cũ). Bản 5.3.0 đã được cài vào đó tối 09/12, `upgrade-company` đã chạy, và 42 phiếu cũ đã chuyển sang bảng mới.
  - Thử trên all1 thì bỏ qua 1.1–1.5 và 1.8. Làm tiếp từ:
    - 1.6: đăng ký tác vụ; `AI-Office-Ads` chưa có trên all1;
    - 1.7: hai tệp bị bỏ qua là `.claude/agents/san-xuat.md` và `.claude/skills/dung-video-flow/SKILL.md`;
    - 1.11: tải lại plugin `C:\VanPhongAI-v5.1.5\vanphong-ai-plugin.zip`.
  - Ở mọi lệnh trong tài liệu, thay `C:\VanPhongAI` bằng `C:\VanPhongAI-v5.1.5`.
- **Thư mục công ty:** `C:\CongTyAI\<mã công ty>`. Mã công ty (slug) là tên thư mục đó, không dấu.
- **Trang web của chủ shop:** mở bằng link có `?token=`. Màn hình hẹp (điện thoại) tự vào trang chủ shop có ba thẻ **Tuần này**, **Kết quả**, **Nhắn AI**. Màn hình rộng vào cổng quản trị có thanh bên **Giao việc mới**, **Tổng quan**, **Hộp thư**, **Phiếu việc**, **Lịch tự chạy**, **Mục tiêu**, **Nhân sự AI**, **Chi phí**, **Cài đặt**. Từ trang chủ shop, nút **Xem văn phòng AI** mở cổng quản trị; trên điện thoại thanh dưới có **Trang chính**, **Tổng quan**, **Phiếu việc**, **Giao việc**, **Nhân sự**, **Hộp thư**, **Thêm**.
- **[CHƯA CÓ / cần kiểm]:** chưa có trong bản 5.3.0 hoặc chưa xác nhận được. Tất cả gom lại ở mục cuối.

## Những điều bạn KHÔNG làm

1. Không cầm mật khẩu, mã hai lớp, mã truy cập Meta của chủ shop. Chủ shop tự gõ; bạn quay đi.
2. Không dán link có `?token=` vào nhóm chat, tin nhắn, email, nhật ký, ảnh chụp màn hình. Từ bản 1a mã đó là **chìa duyệt bài**. Không chạy lệnh in link trong cửa sổ đang ghi nhật ký. Lộ thì đổi mã ngay (bước 1.9).
3. **Không duyệt thay chủ shop.** Không bấm **Đồng ý**, **Duyệt**, **Xác nhận chuẩn** trên máy hay điện thoại của chủ shop. Không gõ `Duyệt <mã>` trong Claude Desktop: hệ thống sẽ ghi lời đó là của chủ ("Chủ (chat)"). Không sửa tay `ops/DECISIONS.md`.
4. Bài Fanpage tuần chỉ duyệt bằng nút **Đồng ý** trên thẻ **Tuần này**. Gõ chữ trong chat không có hiệu lực với bài Fanpage.
5. Làn Đỏ (đăng công khai, chi tiền, đổi ngân sách quảng cáo, đổi giá, nhắn ra ngoài, xoá dữ liệu, sửa luật và hồ sơ vai, dùng người thật) **không bao giờ tự động**. Không cấu hình gì để vượt cổng này.
6. Không nâng trần chi tiền quảng cáo khi chủ shop chưa quyết. Trần của văn phòng không bao giờ cao hơn giới hạn chi tiêu đặt trên Meta.
7. Không sửa tay thư mục cài (`C:\VanPhongAI`), thư mục `tasks/` (bản sao chỉ đọc), hồ sơ vai. Không xoá tệp của khách để lệnh nâng cấp ghi lại từ đầu.
8. Không nhờ chủ shop việc kỹ thuật (chạy lệnh, cài, khởi động lại). Mỗi lần AI định nhờ, ghi lại để đưa vào bản cập nhật.

---

## 0. Trước khi bắt đầu

### 0.1 Ba điều kiện chặn

Đọc trước khi tới nhà khách. Điều kiện nào chưa đạt thì **không bật phần đó cho khách**; các phần khác vẫn cài.

| Phần | Điều kiện | Nguồn | Chưa đạt thì |
|---|---|---|---|
| Fanpage tự đăng | Đã thử tay giai đoạn 0 trên **Trang phụ**, đặc biệt bước 5 (thước phim lên đúng giờ) và bước 8 (Chrome còn sống sau khi ngắt Remote Desktop) | docs/28 mục 2 | Bước 8 hỏng: không cài đăng bài cho khách. Bước 5 hỏng: video đi đường "Gửi bài để tôi tự đăng" |
| Phòng Quảng cáo | Lần chạy thật đầu tiên đã làm trên tài khoản quảng cáo của all1, trần nhỏ, cấp 1 | docs/28 "Giới hạn đã biết của giai đoạn A"; spec 5.10 | Chỉ làm đến bước 7.1.5 (đặt giới hạn Meta), không nối kết nối, không giao chiến dịch |
| Video nhân vật AI (kiểu A, Google Flow) | Kiểu A tắt ở khách đầu; tuần đầu đội chỉ làm video kiểu B (FFmpeg từ ảnh thật) | Thiết kế ALL1 WorkFlow, quyết định 2 | Cài và đăng nhập ALL1 WorkFlow, nhưng không đưa Flow vào lô tuần |

Kết quả thử giai đoạn 0 và thử quảng cáo trên all1 chưa thấy ghi trong repo. **[cần kiểm]** trước khi đi.

### 0.2 Tài khoản và thứ cần có

| Thứ | Ai cung cấp | Ghi chú |
|---|---|---|
| Máy Windows (PC hoặc VPS) và tài khoản Windows riêng cho văn phòng AI | Chủ shop | Dùng một tài khoản Windows chỉ cho văn phòng (docs/28 mục 3, giới hạn 2). Mật khẩu Windows chủ shop tự gõ |
| Claude Desktop đã cài, gói Claude trả phí (khuyến nghị Max) | Chủ shop tự mua, tự đăng nhập | docs/27 bảng "Danh sách việc của người cài đặt tại chỗ" |
| Hồ sơ Chrome riêng cho Trang, đăng nhập Facebook | Chủ shop tự đăng nhập; bạn tạo hồ sơ và cài tiện ích Claude in Chrome | Tiện ích đăng nhập cùng tổ chức với Claude Desktop |
| Vai trò trên Trang Facebook: "Toàn quyền" hoặc "Nội dung" | Chủ shop (hoặc quản trị viên khác của Trang) | docs/28 mục 1 dòng 4 |
| Ứng dụng ALL1 WorkFlow (TTA VideoFlow) và gói TTA-VideoFlow-MCP | Bạn mang bộ cài của TTA và tự cài | VanPhongAI không cài hộ hai thứ này |
| Tài khoản Google AI Plus đứng tên shop (đăng nhập Google Flow) | Chủ shop tự gõ mật khẩu | |
| Business Manager của shop, tài khoản quảng cáo, **ứng dụng Meta riêng** loại Business, System User | Chủ shop đăng nhập; bạn ngồi cạnh hướng dẫn | Mỗi khách tự tạo ứng dụng Meta của mình, không dùng ứng dụng chung |
| Bot Telegram (token từ @BotFather) | **[cần kiểm]** bot đứng tên ai | Token gõ ẩn, lưu ngoài thư mục công ty |
| Telegram của chủ shop trên điện thoại | Chủ shop | Nhận link web, nhắc duyệt, thẻ duyệt |
| Chat id Telegram của bạn | Bạn | Kênh riêng người cài đặt, tin kỹ thuật chỉ đi kênh này |
| Con số tiền: trần chi quảng cáo mỗi ngày, trần cứng, giá chấp nhận cho mỗi kết quả, giới hạn chi tiêu tài khoản trên Meta | **Chủ shop quyết**, bạn ghi | Tuần đầu đặt thấp, ví dụ 100.000đ một ngày, một chiến dịch thử |
| Hồ sơ shop: bảng sản phẩm và giá duy nhất, giọng văn, "những điều không được nói", ít nhất 20 ảnh và vài clip quay dọc do shop tự chụp, lời đồng ý dùng ảnh khách (có chữ ký), mục tiêu chính, khung giờ | Chủ shop | docs/27, dòng "Hồ sơ shop" |
| Giấy rủi ro một trang (chủ shop ký) | Bạn in sẵn | Nội dung ở docs/28 mục 1 dòng 12. Repo chưa có mẫu in **[CHƯA CÓ]** |

### 0.3 Mang theo

- `VanPhongAI-v5.3.1.zip` và `VanPhongAI-v5.3.1.zip.sha256` (lấy ở `C:\Code\VanPhongAI\dist\`), chép lên Desktop máy khách. Hai tệp phải nằm cùng thư mục.
- Bộ cài ALL1 WorkFlow và TTA-VideoFlow-MCP của TTA.
- Giấy rủi ro, thẻ nhớ ba dòng: "Xanh là ổn, vàng là cần anh/chị bấm, đỏ là gọi em".

### 0.4 Lịch gợi ý trong ngày

| Giờ | Việc |
|---|---|
| Sáng | Mục 1 (cài hoặc nâng cấp, Telegram, link), mục 2 (phỏng vấn, mở đội) |
| Trưa | Mục 3 bắt đầu (AI làm, bạn theo dõi); mục 5 (cài ALL1 WorkFlow) |
| Chiều | Mục 6 (Fanpage), mục 7 (quảng cáo, nếu đủ điều kiện), mục 4 khi AI đã có bài |
| Cuối ngày | Giấy rủi ro, dạy chủ shop 15 phút, bàn giao (mục 10) |

Bước 4 đến 7 trong `ops/tien-do-trien-khai.md` (nạp trí nhớ, huấn luyện từng vai 3 lần liền, kiểm đội, chạy thử 3 ngày) **không xong trong một ngày**. Hôm nay chỉ cần đội bắt đầu chạy; phần còn lại bạn theo dõi từ xa tuần đầu.

---

## 1. Cài mới hoặc nâng cấp

Biết máy đã có bản cũ chưa: trong PowerShell thường chạy

```powershell
(Invoke-RestMethod http://127.0.0.1:8080/api/overview).version
```

Có số phiên bản thì làm **1B Nâng cấp**. Lỗi không kết nối được và không có `C:\VanPhongAI` thì làm **1A Cài mới**. Ghi lại số cũ: dưới 5.2.0 thì phải làm bước 1.9.

### 1A. Cài mới

**1.1 Kiểm gói không hỏng**
- Ai: người cài đặt. Ở đâu: PowerShell thường.
- Làm:
  ```powershell
  (Get-FileHash "$env:USERPROFILE\Desktop\VanPhongAI-v5.3.1.zip").Hash
  ```
- Đạt khi: chuỗi in ra trùng dòng trong `VanPhongAI-v5.3.1.zip.sha256` (không phân biệt hoa thường).

**1.2 Giải nén**
- Ai: người cài đặt. Ở đâu: Explorer.
- Làm: nhấp phải gói → Extract All… → gõ `C:\` → Extract. Đổi tên `C:\VanPhongAI-v5.3.1` thành `C:\VanPhongAI`.
- Đạt khi: có `C:\VanPhongAI\CAI-DAT-NHANH.cmd` và `C:\VanPhongAI\vanphong-ai-plugin.zip`.

**1.3 Chạy bộ cài**
- Ai: người cài đặt; chủ shop ngồi cạnh để chọn tên thương hiệu. Ở đâu: Explorer, **nhấp đúp** `C:\VanPhongAI\CAI-DAT-NHANH.cmd` (không chạy từ đoạn chat Claude).
- Làm, theo câu hỏi trên cửa sổ đen (docs/23 mục B):
  - "Bạn có muốn đặt tên thương hiệu và mở ngay Văn phòng 2D/3D…?" → Enter (Có).
  - "1. Nhập tên thương hiệu" → gõ tên shop.
  - "2. Chọn mẫu ngành" → gõ số 1–6.
  - "3. Thư mục gốc chứa các công ty" → Enter (`C:\CongTyAI`).
  - "Đăng ký tự bật lại Văn phòng khi VPS khởi động lại…?" → Enter (Có).
  - "Bật tự đăng nhập Windows?" → Enter (**Không**). Tự đăng nhập làm riêng ở bước 1.14, chỉ khi chủ shop đồng ý bằng văn bản.
- Đạt khi: cửa sổ in khung "VĂN PHÒNG AI 2D/3D ĐÃ SẴN SÀNG!"; trình duyệt trên máy mở `http://127.0.0.1:3100/?token=…` (link này không gửi cho ai).

**1.4 Đoạn chat CEO nhận ca Trực ban**
- Ai: người cài đặt. Ở đâu: Claude Desktop tự mở một đoạn chat ở `C:\CongTyAI\<mã công ty>`, ô chat điền sẵn `/truc-ban`.
- Làm: app hỏi tin cậy thư mục thì bấm **Tin cậy**; nhấn **Enter**.
- Đạt khi: web không còn dòng "Đang chờ Trực ban vào ca…". Đây là đoạn chat CEO; từ giờ lệnh từ web vào đây.

Sang bước 1.11.

### 1B. Nâng cấp bản cũ lên 5.3.0

**1.5 Chạy thử rồi cập nhật thật**
- Ai: người cài đặt. Ở đâu: PowerShell thường, đứng ở `C:\VanPhongAI`.
- Làm (thay `<thư mục gói>` bằng chỗ để zip và `.sha256`):
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\cap-nhat.ps1 -Goi "<thư mục gói>\VanPhongAI-v5.3.1.zip" -DryRun
  powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\cap-nhat.ps1 -Goi "<thư mục gói>\VanPhongAI-v5.3.1.zip"
  ```
- Đạt khi: lần chạy thật thoát mã 0. Mã 1 là từ chối, chưa đổi gì (đọc lý do). Mã 2 là lỗi và đã tự quay về bản cũ. Mã 3 là quay về cũng lỗi: làm theo hướng dẫn in ra, gọi người phát triển. Nhật ký ở `%USERPROFILE%\.ai-office\logs\cap-nhat.log`. Lệnh này tự chạy `upgrade-company --apply` cho từng công ty và in dòng "Plugin đã đổi…" nếu cần tải plugin lại.

**1.6 Đăng ký tác vụ mới**
- Ai: người cài đặt. Ở đâu: PowerShell thường, tài khoản đang đăng nhập trên máy.
- Làm: kiểm múi giờ trước (bước 1.14), rồi
  ```powershell
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\register-tasks.ps1 -DryRun
  powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\register-tasks.ps1
  ```
- Đạt khi: Task Scheduler có `AI-Office-Ads` và bảy tác vụ vòng tuần (`AI-Office-Tuan-KeHoach`, `AI-Office-Tuan-SanXuat`, `AI-Office-Tuan-GuiLo`, `AI-Office-HenGio`, `AI-Office-KiemDaLen`, `AI-Office-Nhac`, `AI-Office-Gac`) cạnh các tác vụ cũ. `cap-nhat.ps1` không tự thêm tác vụ mới, nên bước này bắt buộc khi lên từ bản trước 5.2.0.

**1.7 Đọc tệp bị bỏ qua và chép tay phần mới**
- Ai: người cài đặt. Ở đâu: PowerShell thường.
- Làm:
  ```powershell
  ai-office upgrade-company
  ```
  Đọc mục `skipped` (tệp đã sửa tay trên máy khách, lệnh không ghi đè). Với từng tệp trong đó, so với bản mẫu cùng tên trong `C:\VanPhongAI\templates\` và **chép tay đúng các dòng mới**, giữ phần chủ đã sửa:
  ```powershell
  git diff --no-index "<tệp trên máy>" "<bản mẫu>"
  ```
  (Máy chưa có `git` thì cài bằng `deploy\windows-vps\cai-dat.ps1 -Phan git`.) Danh sách phải chép, theo docs/28: dòng 5a (vai Đăng bài, mục 8 luật chung về bài Fanpage lô tuần), dòng 5b (mục 5 mới của `LUAT-CHUNG.md` vào `CLAUDE.md`, dòng "Cách làm một phiếu việc" vào từng hồ sơ vai, phần mới của skill `nhan-vai`, `truong-phong`, `truc-ban`; chép đè `forms/phieu-viec.md`), dòng 10a (mục "Phòng Quảng cáo" của `templates/agents/ceo.md`, cả `facebook-ads.md`, hai skill `de-xuat-ngan-sach-facebook` và `doc-so-quang-cao-facebook`, mục "Chi tiền quảng cáo" vào `CLAUDE.md`).
- Đạt khi: chạy lại `ai-office upgrade-company` không còn báo thiếu skill; `ceo.md` của công ty có dòng "Phòng Quảng cáo xin anh/chị duyệt"; kết quả JSON có `settings_merged` (hoặc settings đã đủ từ trước).

**1.8 Kiểm phiếu đã chuyển sang bảng mới**
- Ai: người cài đặt. Ở đâu: PowerShell thường, rồi một đoạn chat vai trong Claude Desktop.
- Làm: `upgrade-company --apply` đã tự chuyển phiếu cũ một lần (khoá `chuyen_phieu` trong JSON, sao lưu ở `luu-tru/truoc-nang-cap-*-phieu-*`). Kiểm lại:
  ```powershell
  ai-office phieu chuyen-du-lieu --thu
  ```
  Báo "đã chuyển phiếu cũ rồi" là đúng thiết kế. `khong_doc_duoc` không rỗng thì mở từng phiếu Kẹt đó kiểm tay. Rồi trong một đoạn chat vai (ví dụ Content) nhắn "gọi `phieu_cua_toi`"; và nhờ đoạn chat đó thử `Write` một tệp vào `tasks/`.
- Đạt khi: `phieu_cua_toi` trả danh sách (hoặc "Không có việc."); ghi vào `tasks/` bị chặn. Không xoá, không sao lưu tệp `.memory/office_brain.db.tep-sao.khoa`.

**1.9 Đổi mã web (chỉ khi bản cũ dưới 5.2.0, hoặc nghi lộ link)**
- Ai: người cài đặt. Ở đâu: PowerShell thường, đứng ở `C:\VanPhongAI`, cửa sổ **không** ghi nhật ký.
- Làm đúng 4 bước của docs/28 mục 1 dòng 9:
  ```powershell
  Stop-ScheduledTask -TaskName 'AI-Office-Startup'
  powershell -ExecutionPolicy Bypass -File deploy\windows-vps\stop-office.ps1
  Get-CimInstance Win32_Process -Filter "Name='node.exe'" | Where-Object CommandLine -like '*pixel-office*dist*cli.js*'
  node pixel-office\dist\cli.js --host 127.0.0.1 --port 3100 --rotate-token
  ```
  Lệnh thứ ba phải không in gì (còn thì `Stop-Process -Id <PID>`). Lệnh thứ tư: đợi dòng "Server token rotated", rồi Ctrl+C. Sau đó làm bước 1.12 và gửi link mới theo bước 1.16.
- Đạt khi: link cũ báo không đăng nhập được; link mới mở được.

**1.10 Dòng Làn Đỏ viết tay kiểu cũ**
- Bản 5.3.0 chỉ nhận ô quyết định mở đầu bằng nhãn DUYỆT do hệ thống ghi. Dòng kiểu "CEO đã DUYỆT ngày 1/12" không còn được tính. Làm theo bước 8.6 trong ngày hôm nay.

### 1C. Phần chung (cài mới và nâng cấp)

**1.11 Tải plugin lên Claude Desktop**
- Ai: người cài đặt. Ở đâu: Claude Desktop → **Plugins**.
- Làm: nâng cấp thì gỡ plugin `vanphong-ai` cũ trước. Bấm **Tải lên Plugin** → chọn đúng tệp `C:\VanPhongAI\vanphong-ai-plugin.zip` (không chọn thư mục, không chọn gói `VanPhongAI-v*.zip`).
- Đạt khi: gõ `/vanphong-ai:` trong ô chat thấy các lệnh như `/vanphong-ai:khoi-tao`, `/vanphong-ai:kiem-tra`.

**1.12 Bật dịch vụ bằng tác vụ `AI-Office-Startup`**
- Ai: người cài đặt. Ở đâu: PowerShell thường.
- Làm:
  ```powershell
  Start-ScheduledTask -TaskName 'AI-Office-Startup'
  ```
  Đợi 1–2 phút. Tác vụ chạy ngoài Claude Desktop; nếu dịch vụ đang chạy, nó dừng sạch rồi bật lại.
- Sau bước này, người gác web trong tác vụ `AI-Office-Desktop` giữ `:8080` và `:3100` chạy: chết giữa chừng thì nó tự bật lại qua chính tác vụ này (mục 9). Muốn tắt web để bảo trì thì luôn dùng `stop-office.ps1`. Lệnh này dọn `pids.json`, nên người gác hiểu là bạn tắt có chủ ý và không bật lại. Đừng tắt bằng `Stop-Process`.
- Đạt khi: bước 1.13 đạt.

**1.13 Kiểm sức khoẻ**
- Ai: người cài đặt. Ở đâu: PowerShell thường.
- Làm:
  ```powershell
  (Invoke-RestMethod http://127.0.0.1:8080/api/overview).version
  Get-ScheduledTask AI-Office-* | Select TaskName, State
  ai-office doctor
  ```
- Đạt khi: phiên bản `5.3.0`; có `AI-Office-Startup`, `Ops-3h`, `Daily-07h`, `Daily-08h`, `Daily-21h`, `Daily-22h`, `Backup-03h`, `Desktop`, `Ads`, bảy tác vụ vòng tuần, không cái nào `Disabled` (`AI-Office-Ads` ở Running); `doctor` không báo lỗi. Có `C:\CongTyAI\<mã công ty>\CLAUDE.md`, `ops`, `wiki`, `.claude`.

**1.14 Máy: múi giờ, ngủ, tự đăng nhập**
- Ai: người cài đặt; chủ shop ký đồng ý nếu bật tự đăng nhập. Ở đâu: Cài đặt Windows và PowerShell.
- Làm:
  - Múi giờ `(UTC+07:00) Bangkok, Hanoi, Jakarta`. Kiểm: `tzutil /g` in `SE Asia Standard Time`. Đổi múi giờ sau khi đã đăng ký tác vụ thì chạy lại `register-tasks.ps1`.
  - Nguồn & ngủ: không bao giờ ngủ. Đặt giờ cập nhật Windows ngoài khung chạy (ví dụ 02:00–04:00 thứ Ba).
  - Tự đăng nhập: **chỉ khi chủ shop đồng ý bằng văn bản** (ghi vào giấy rủi ro). Chủ shop tự gõ mật khẩu Windows. Mở PowerShell bằng Run as Administrator:
    ```powershell
    powershell -NoProfile -ExecutionPolicy Bypass -File C:\VanPhongAI\deploy\windows-vps\tu-dang-nhap.ps1 -Bat
    ```
    Chủ shop không đồng ý: không bật, ghi rõ "mỗi lần máy khởi động lại, cần có người đăng nhập thì đăng bài và máy quảng cáo mới chạy".
  - Trên VPS: đóng Remote Desktop bằng **Disconnect**, không Sign out.
- Đạt khi: `tzutil /g` đúng; (nếu bật) khởi động lại, không đụng gì, 10 phút sau vào được màn hình làm việc.

**1.15 Telegram: bot, kênh người cài đặt, ghép chủ shop**
- Ai: người cài đặt hoặc chủ shop. Ở đâu: web mở **ngay trên máy chủ** (qua tunnel thì chỉ xem được), điện thoại chủ shop.
- Làm:
  1. Trên Telegram, nhắn @BotFather lệnh `/newbot`, đặt tên. Chép tin nhắn có mã bot.
  2. Web → **Cài đặt** → thẻ **Bot Telegram**: dán mã (hoặc cả tin nhắn) vào ô **Mã bot**, bấm **Cài bot**. Máy hỏi Telegram, lưu mã ngoài thư mục công ty, bật bot và hiện mã QR.
  3. Chủ shop quét mã QR bằng camera điện thoại, bấm **Bắt đầu** (Start). Thẻ đổi thành "Đang chạy". Mã ghép sống 10 phút; hết hạn thì bấm **Ghép điện thoại**.
  4. Kênh của bạn: mở bot, bấm `/start` một lần, rồi
     ```powershell
     ai-office telegram nguoi-cai-dat --chat-id <chat id của bạn>
     ```
  - Thẻ báo "Đang khởi động bot..." quá 2 phút: kiểm tác vụ `AI-Office-Telegram` (thiếu thì chạy `deploy\windows-vps\register-tasks.ps1 -ChiThieu` bằng PowerShell quản trị).
  - Làm bằng dòng lệnh thay cho web: `deploy\windows-vps\telegram.ps1 -CaiToken`, `-Bat`, `-MaGhep`.
- Đạt khi: chủ shop nhận tin thử, bấm vào mở đúng thẻ; bạn nhận tin thử ở kênh người cài đặt. Sau này đổi token bot thì mỗi người cài đặt phải `/start` lại bot mới.

**1.16 Truy cập từ xa và link cho chủ shop**
- Ai: người cài đặt; chủ shop mở link trên điện thoại của mình. Ở đâu: PowerShell thường.
- Làm:
  1. Cài và bật tunnel (tác vụ `AI-Office-Tunnel`). Làm **sau** bước 1.15: khi tunnel chạy, bot tự gửi và ghim địa chỉ web vào Telegram đã ghép của chủ shop (không kèm mã, vào bằng mật khẩu truy cập từ xa); địa chỉ đổi thì bot gửi lại.
     ```powershell
     powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\tu-xa.ps1 -CaiDat
     powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\tu-xa.ps1 -Bat
     ```
  2. Xem link (chỉ trong PowerShell thường, không ghi nhật ký):
     ```powershell
     ai-office tunnel url --print-token
     ```
  3. Link chỉ đi tới **điện thoại chủ shop** (tin của bot trong Telegram riêng của chủ shop). Chủ shop mở, thêm vào màn hình chính, bật chữ to.
- Đạt khi: điện thoại chủ shop mở được trang chủ shop (đèn và ba thẻ). Chế độ Quick Tunnel đổi địa chỉ mỗi lần tunnel chạy lại; dặn chủ shop dùng link mới nhất bot gửi. **[cần kiểm]** bot có gửi lại link sau mỗi lần khởi động lại trên máy thật.

**1.17 Thông tin người cài đặt cho nút "Gọi"**
- Ai: người cài đặt. Ở đâu: `C:\CongTyAI\<mã công ty>\company.json`.
- Làm: thêm khoá
  ```json
  "nguoi_cai_dat": {"ten": "<tên bạn>", "dien_thoai": "<số điện thoại>", "xung_ho": "anh"}
  ```
  (`xung_ho` là "anh" hoặc "chị").
- Đạt khi: đèn đỏ có nút **Gọi anh <tên>** (kiểm khi chủ shop bấm thử **Tạm dừng đăng bài** lúc dạy, mục 6.5 và mục 10), bấm trên điện thoại thì gọi đúng số.

---

## 2. Tạo công ty và thương hiệu

**2.1 Phỏng vấn trên web**
- Ai: **chủ shop trả lời**; bạn ngồi cạnh, không trả lời thay. AI (CEO) hỏi. Ở đâu: cổng quản trị trên màn hình rộng. Công ty mới tự mở hộp **Kể cho Claude về doanh nghiệp của bạn**.
- Làm: chủ shop dán trước link fanpage, website, bảng giá để AI đọc và hỏi ít hơn. Trả lời trong ô chat rồi bấm **Gửi**. Theo dõi khung **Tiến độ 6 chủ đề** (doanh nghiệp, sản phẩm, khách hàng, giọng điệu, kênh và ngân sách, mục tiêu).
- Đạt khi: hết mỗi chủ đề có thẻ đề xuất. Thấy "Đang chờ Trực ban vào ca…" thì quay lại bước 1.4.

**2.2 Chủ shop duyệt từng chủ đề và bản tổng kết**
- Ai: chủ shop. Ở đâu: thẻ đề xuất trong hộp phỏng vấn.
- Làm: đọc, bấm **Duyệt**, hoặc **Yêu cầu sửa** (gõ chỗ sửa), hoặc **Từ chối** (AI hỏi lại chủ đề đó). Đủ 6 chủ đề có thẻ **tổng kết** (hồ sơ và đội hình đề xuất) → **Duyệt**.
- Đạt khi: web báo "Hồ sơ và đội hình đã duyệt. Claude đang ghi wiki và mở đoạn chat các phòng." AI chỉ ghi đúng lời chủ; chỗ chưa trả lời ghi "chưa có dữ liệu".

**2.3 Mở đội**
- Ai: người cài đặt hoặc chủ shop, tại máy (đội đã được duyệt ở bước 2.2; đây chỉ là bước mở đoạn chat). Ở đâu: đoạn chat CEO trong Claude Desktop.
- Làm: ô bước tiếp hỏi mở đoạn chat cho đội → bấm **Mở đội ngay**. Một lần bấm này CEO mở sẵn đoạn chat cho **mọi** nhân sự, kể cả vai chưa bật (ghi `CHỜ GỌI` trong `ops/so-phien.md`); bị app từ chối giữa chừng thì bấm lại, CEO mở nốt. Web lúc đầu chỉ hiện CEO, nhân sự khác hiện khi được giao việc lần đầu hoặc khi chủ shop bật. App chỉ cho mở đoạn chat mới khi người ngồi máy bấm, web không làm thay được. App hỏi khi đặt bộ não đắt hơn (Opus): chủ shop quyết.
- Đạt khi: thanh bên có CEO, các đoạn chat "Phòng …" và từng nhân sự ngang hàng; `ops/so-phien.md` có một dòng cho mỗi vai, `ĐANG DÙNG` nếu đã bật, `CHỜ GỌI` nếu chưa.

**2.4 Đường dự phòng: khởi tạo trong chat**
- Chỉ dùng khi không làm được phỏng vấn web. Trong đoạn chat CEO gõ `/vanphong-ai:khoi-tao`. Skill `khoi-tao` dẫn 3 bước: khảo sát 6 lượt (skill `phong-van-thuong-hieu`), đội hình (skill `de-xuat-doi-hinh`), dựng văn phòng. Gõ lại lệnh này thì làm tiếp từ chỗ dừng.

**2.5 Bắt đầu nạp trí nhớ chung (bước 4 của tiến độ)**
- Ai: người cài đặt gõ lệnh mở đầu; AI làm; chủ shop duyệt. Ở đâu: đoạn chat CEO.
- Làm: gõ `Bắt đầu bước 4`. CEO dùng skill `dua-doi-vao-viec`, giao các vai viết sáu trang: sản phẩm (`wiki/san-pham.md`), thương hiệu (`wiki/thuong-hieu.md`), bộ nhận diện (`wiki/bo-nhan-dien.md`), câu hỏi thường gặp (`wiki/faq-da-duyet.md`), kênh và tài nguyên (`wiki/kenh-tai-nguyen.md`), tuyến nội dung (`wiki/tuyen-noi-dung.md`).
- Đạt khi: trang đã qua chấm chéo từ 8 điểm thì lên chờ chủ duyệt (bước 2.6).

**2.6 Chủ shop duyệt trang wiki**
- Ai: chủ shop. Ở đâu: **Hộp thư** → thẻ **Cần Bạn Quyết Định** → mục "4. Sổ tay Doanh nghiệp chờ bạn xác nhận chuẩn"; hoặc trang **Cài đặt** khi mở một trang wiki.
- Làm: bấm **Xem nhanh nội dung**, đọc, rồi **Xác nhận chuẩn** (ở Cài đặt: **Xác nhận thông tin chuẩn**), hoặc **Yêu cầu AI viết lại** kèm điểm cần sửa. Trang đi theo phiếu đang chờ duyệt thì chủ shop cũng bấm được **Duyệt** ở mục **Phiếu chờ anh/chị duyệt** của Hộp thư.
- Đạt khi: trang chuyển `ĐÃ DUYỆT`, có dòng "Lịch sử duyệt". AI không tự đổi trạng thái này. Ghi chú: skill gọi nút này là "nút Duyệt trên trang wiki"; chữ thật trên web là **Xác nhận chuẩn**.

---

## 3. Nghiên cứu và chiến lược

Mọi việc dưới đây do CEO giao bằng phiếu. Bạn chỉ theo dõi ở **Phiếu việc** và đoạn chat CEO. Chủ shop duyệt kết quả ở **Hộp thư**.

| Bước | Ai làm (skill) | Ra cái gì | Điều kiện |
|---|---|---|---|
| 3.1 Nơi quét và nỗi đau khách | Nghiên cứu (`quet-noi-dau`) | Ít nhất 5 nơi quét, 3 nỗi đau có nguồn | Phần của bước 4 tiến độ |
| 3.2 Đối thủ | Nghiên cứu (`ho-so-doi-thu`) | Ít nhất 1 hồ sơ đối thủ trong `wiki/doi-thu.md` | |
| 3.3 Chân dung khách hàng | Nghiên cứu (`chan-dung-khach-hang`) | Mục chân dung trong `wiki/khach-hang.md` | Cần bảng nỗi đau trỏ tới ít nhất 10 dòng trích dẫn; ngày đầu có thể chưa đủ |
| 3.4 Chiến lược thương hiệu | Leader (`chien-luoc-thuong-hieu`) | `wiki/thuong-hieu.md`: định vị, giọng nói, từ cấm | Chủ shop duyệt |
| 3.5 Tuyến nội dung | Leader (`tuyen-noi-dung`) | `wiki/tuyen-noi-dung.md` | Chủ shop duyệt |

**3.6 Mục tiêu 6 dòng**
- Ai: **chủ shop** quyết nội dung; bạn chỉ chỗ bấm. Ở đâu: cổng quản trị → **Giao việc mới** → người nhận CEO → bấm **Giao mục tiêu 6 dòng: CEO tự chia việc**.
- Làm: điền đủ sáu ô (tương ứng sáu dòng của `forms/muc-tieu-6-dong.md`): **Bạn muốn đội AI làm gì?** (MỤC TIÊU), **Thời hạn mong muốn** (HẠN), **Ngân sách tối đa** (NGÂN SÁCH), **Lưu ý bắt buộc (giá bán và thương hiệu)** (RÀNG BUỘC), **Kết quả bàn giao cần đạt** (XONG KHI), **Khoản nào cần hỏi ý kiến bạn trước?** (CẦN TÔI DUYỆT). Bấm **Giao**.
  Ví dụ viết tốt: "Ra 3 video ngắn về 3 nỗi đau lớn nhất tuần này", "0đ", "Không lộ mặt, không nhắc tên đối thủ", "3 video đạt từ 8 điểm và đã lên lịch đăng", "Kịch bản và video cuối".
- Đạt khi: CEO (skill `lap-ke-hoach-muc-tieu`) đặt mã `MT-<YYMMDD>-<số>`, chép 6 dòng vào `campaigns/muc-tieu-okr.md`, gửi kế hoạch tóm tắt. Thiếu dòng nào CEO hỏi lại dòng đó. Chủ shop chưa duyệt kế hoạch thì chưa có việc nào được giao.

**3.7 Đội hình: bật vai cần cho Fanpage, video, quảng cáo**
- Ai: chủ shop quyết bật vai nào (đổi đội hình là Làn Đỏ); bạn chạy lệnh. Ở đâu: PowerShell thường, rồi đoạn chat CEO.
- Làm: chỉ bật vai chủ shop đồng ý. Skill `de-xuat-doi-hinh` khuyên tối đa 3 vai module trong 30 ngày đầu.
  ```powershell
  ai-office enable-role dang-bai
  ai-office enable-role san-xuat
  ai-office enable-role facebook-ads
  ai-office doctor
  ```
  Mỗi vai mới phải có đoạn chat riêng: trong đoạn chat CEO (lượt **bạn gõ**, không phải lượt web đánh thức) nhờ mở đoạn chat của vai theo skill `mo-doan-chat`, tên đúng cột "Đoạn chat" của vai trong `ops/bots.md`. Đoạn chat mới nhận vai bằng `/nhan-vai <tên đoạn chat>`.
- Đạt khi: `doctor` không báo thiếu skill; `ops/so-phien.md` có **đúng một** dòng `ĐANG DÙNG` cho mỗi vai, kèm địa chỉ nhắn `local_…` và mã phiên. Có hai dòng cùng vai: chuyển dòng cũ sang bảng "Đoạn chat đã lưu trữ". Không tự sửa tay hồ sơ vai.

---

## 4. Kịch bản, bài viết, chấm chéo, chủ shop duyệt

**4.1 Lên kế hoạch**
- Ai: AI. CEO dùng `lap-ke-hoach-muc-tieu`; mục tiêu cần nhiều kênh trong 1–6 tuần thì Leader viết kế hoạch chiến dịch (`ke-hoach-chien-dich`) vào `campaigns/<YYMMDD>-<tên ngắn>.md`. Chủ shop duyệt kế hoạch.

**4.2 Viết**
- Ai: AI. Content viết kịch bản video dọc dưới 90 giây (`kich-ban-video-ngan`) và bài mạng xã hội (`bai-dang-mang-xa-hoi`); Social xếp lịch tuần (`lich-noi-dung-tuan`).

**4.3 Chấm chéo**
- Ai: AI, một vai khác chấm (Leader dùng `cong-kiem-duyet` cho thứ đưa ra ngoài).
- Luật (mục 6 `LUAT-CHUNG.md`): 5 trục, mỗi trục 0–2 điểm. Đạt khi tổng từ 8/10 **và** trục "Đúng dữ kiện" > 0 **và** trục "Đúng quyền hạn" > 0. Bài tiếng Việt phải qua `verify_vietnamese_copy` từ 85/100. Tối đa 2 vòng; vòng 2 vẫn trượt thì phiếu sang Kẹt, CEO đưa chủ shop cả hai bản.
- Bạn kiểm: điểm và vòng chấm hiện ở trang một phiếu trong **Phiếu việc**.

**4.4 Chủ shop duyệt**
- Ai: chủ shop. Ở đâu: **Hộp thư** → mục **Phiếu chờ anh/chị duyệt** (trên điện thoại: **Xem văn phòng AI** → **Hộp thư**).
- Làm: mở phiếu, đọc, bấm **Duyệt**; hoặc gõ vào ô **Ghi chú để yêu cầu sửa** rồi bấm **Yêu cầu sửa**; hoặc **Bác bỏ** (bấm hai lần, lần hai ghi **Bấm lần nữa để bác bỏ**). Việc Làn Đỏ nằm ở mục "2. Đề Xuất Chi Tiêu & Đăng Bài Cần Chủ Duyệt" với nút **Duyệt ngay**, **Yêu cầu sửa**, **Bác bỏ**. Duyệt bằng gõ chữ: xem bước 8.3.
- Đạt khi: phiếu rời Hộp thư, có dòng trong **Lịch sử Đã Duyệt**.

**4.5 Bài Fanpage tuần không đi đường này.** Bài trong lô tuần chỉ duyệt bằng nút **Đồng ý** ở thẻ **Tuần này** (mục 6).

---

## 5. Làm video với ALL1 WorkFlow (Google Flow)

Hai kiểu video:

- **Kiểu B** (mặc định tuần đầu): dựng bằng FFmpeg từ ảnh thật, giọng đọc, phụ đề. Không tốn tín dụng.
- **Kiểu A**: nhân vật AI nói tiếng Việt, làm bằng Google Flow trong ứng dụng ALL1 WorkFlow. Tốn tín dụng Google Flow của chủ shop (Làn Đỏ `spend_money`). Trong lô tuần, kiểu A **chưa bật** (`company.json` `video_flow.kieu_a` mặc định `false`).

### 5.1 Cài và nối ALL1 WorkFlow (docs/28, mục "ALL1 WorkFlow: việc của người cài đặt tại chỗ")

| Bước | Ai | Làm | Đạt khi |
|---|---|---|---|
| 5.1.1 | Người cài đặt | Cài ứng dụng ALL1 WorkFlow (TTA VideoFlow) và gói TTA-VideoFlow-MCP: **thoát hẳn Claude trước**, bấm `CAI-DAT.cmd` của gói MCP | Ứng dụng mở được |
| 5.1.2 | Người cài đặt nói, chủ shop nghe | Bật Cài đặt > Tự động hóa > Script và ứng dụng. Nói với chủ shop đúng một câu: "Khi bật, chương trình khác trên máy này cũng điều khiển được ứng dụng bằng tài khoản Google đang đăng nhập; máy chỉ dùng cho văn phòng nên để bật" | Công tắc bật |
| 5.1.3 | **Chủ shop** | Tự gõ mật khẩu đăng nhập Google Flow (tài khoản Google AI Plus đứng tên shop). Bạn không gõ hộ | Đăng nhập xong |
| 5.1.4 | Người cài đặt | `powershell -NoProfile -ExecutionPolicy Bypass -File deploy\windows-vps\cai-dat.ps1 -Phan videoflow` (thêm `-DryRun` để xem trước; `-AppVideoflow "<đường dẫn .exe>"` nếu không tự tìm thấy ứng dụng). Bước này dời ba skill TTA (`tta-flow`, `autovideo`, `humanizer`) từ `~/.claude/skills` sang `%USERPROFILE%\.ai-office\luu-tru\skill-tta-<ngày>\`. Chỉ máy của chủ dự án mới thêm `-GiuSkillTta` | Không có dòng `LỖI`; đọc các dòng `VIỆC TAY:` in ra |
| 5.1.5 | Người cài đặt | Mở ứng dụng, tạo dự án tên `nen` trong `%USERPROFILE%\VanPhongAI-Flow\<mã công ty>\du-an`, để cửa sổ ở dự án đó (đúng dòng `VIỆC TAY` của bước trước) | Có thư mục `du-an\nen` |
| 5.1.6 | Người cài đặt | `ai-office video check-env --muc flow` | Xanh hết, kể cả "ALL1 WorkFlow đang phục vụ" và "Google Flow đã đăng nhập" |
| 5.1.7 | Người cài đặt | Khởi động lại máy; sau 5 phút chạy lại `ai-office video check-env --muc flow` | Hai dòng ALL1 WorkFlow vẫn xanh (watchdog `AI-Office-Desktop` mở lại ứng dụng) |

Xem trạng thái dạng JSON bất cứ lúc nào: `ai-office videoflow trang-thai`.

**5.2 Kiểm đường kiểu B**
- Ai: người cài đặt. Ở đâu: PowerShell thường.
- Làm:
  ```powershell
  ai-office video check-env --muc khung-doc --thu
  ```
- Đạt khi: dựng thử 3 giây và đọc thử một câu đạt (cần mạng). Thiếu công cụ thì chạy `cai-dat.ps1 -Phan video-co-ban`.

**5.3 Mở đoạn chat vai Sản xuất video**
- Vai `san-xuat` bật ở bước 3.7 và đã có đoạn chat. Lệnh dựng và công cụ `mcp__tta-videoflow__*` chỉ chạy trong **tác vụ con** `san-xuat` (hồ sơ vai, mục "Chạy lệnh ở đâu"); mọi hồ sơ khác chặn công cụ này. **[cần kiểm]** tác vụ con có thấy công cụ MCP khi hồ sơ chính chặn (việc thử S1 của thiết kế ALL1 WorkFlow, chưa ghi kết quả).

**5.4 Làm một video kiểu A trên phiếu (chỉ khi chủ shop muốn thử hôm nay)**

| Bước | Ai | Ở đâu | Làm | Đạt khi |
|---|---|---|---|---|
| 5.4.0 | Chủ shop | Trang **Nhân vật, sản phẩm** (thanh bên, mục Công việc) | Thêm người sẽ lên hình (ảnh chân dung, giọng, miền) và món hàng (tối đa 8 ảnh); làm một lần. Chưa có ảnh người: bấm **Tạo bằng AI**; muốn tạo ngay trên web thì dán mã Google (aistudio.google.com/api-keys, bật thanh toán) một lần trên máy chủ, không thì bấm **Chép mô tả** rồi tạo trong ứng dụng Gemini | Thẻ có ảnh, người đầu tiên ghi Mặc định |
| 5.4.1 | Chủ shop | **Giao việc mới** hoặc **Nhắn AI** | Giao CEO một video có người nói, nêu sản phẩm thật; bấm **Video AI** rồi chọn nhân vật, sản phẩm | CEO lập kế hoạch: Content viết kịch bản (`kich-ban-video-ngan`), Media làm bảng cảnh (`bang-canh-flow`), Sản xuất video nạp và chạy (`dung-video-flow`), phiếu ghi `duong_dung: flow` |
| 5.4.2 | Chủ shop | Hộp thư | Cho phép dùng nhân vật do AI tạo (không giống người thật). Người thật là Làn Đỏ riêng | Phiếu ghi lời cho phép |
| 5.4.3 | AI | Tác vụ con `san-xuat` | Nạp cảnh C01 (nạp không tốn tín dụng), đọc dự toán, ghi vào phiếu, đặt `CHỜ DUYỆT`: "Chạy C01 trên Google Flow, tối đa [N] tín dụng" | Phiếu hiện ở Hộp thư |
| 5.4.4 | **Chủ shop** | Hộp thư | Đọc số N trên phiếu. N là **trần tín dụng** của lượt đó. Có hai cách duyệt:
- bấm **Duyệt** đúng mã phiếu ở Hộp thư;
- gõ trong chat **hai dòng riêng**: dòng 1 `Duyệt <mã phiếu>`, dòng 2 `Tối đa N tín dụng`.

Không gõ gộp `Duyệt <mã>, tối đa N` trên một dòng: hệ thống không nhận lời duyệt kiểu đó. Skill `dung-video-flow` đã được sửa theo cách này ngày 10/12, cả bản mẫu lẫn bản riêng của all1. Gói 5.3.1 đã có bản sửa.

Muốn trần khác N thì gõ `Sửa <mã phiếu>: tối đa M tín dụng` | AI chạy với `creditCap` không quá N |
| 5.4.5 | Chủ shop | Hộp thư → **Video** | Xem clip C01. Đạt thì AI nạp đủ cảnh và xin duyệt lần hai như 5.4.4 | Duyệt lần hai |
| 5.4.6 | AI | Tác vụ con | Xuất `final.mp4` (bản gốc, không nén, tối đa 300 MB: đây là tệp đưa vào lô bài), trích khung (`ai-office video ban-dang`, bản nén nó ra chỉ là tuỳ chọn), nghiệm thu (`ai-office video qa-delivery`) | Có tệp ở bước 5.5 |

Không bao giờ: chạy lại cảnh trạng thái `unknown` trước khi chủ shop xem thư viện Flow (có thể đã tốn tín dụng); gọi `flow_run_tool`; bật Tự động hóa, đăng nhập Flow hay sửa cài đặt ứng dụng thay chủ. Trần tín dụng thường trực theo tuần trên web (thẻ "Video nhân vật") là giai đoạn 2 **[CHƯA CÓ]**; bản 5.3.0 duyệt từng lượt chạy.

**5.5 Tệp nằm ở đâu**
- Theo skill `dung-video-flow`: `thanh-pham/<mã phiếu>/` của thư mục công ty có `final.mp4`, `khung/`, `nghiem-thu.md` (bảng tín dụng dự toán, được duyệt, đã dùng), `lenh-da-chay.md`.
- Thư mục làm việc của ứng dụng: `%USERPROFILE%\VanPhongAI-Flow\<mã công ty>\du-an\` và `xuat\`.
- **[cần kiểm]** Thiết kế ALL1 WorkFlow ghi ứng dụng chỉ ghi tệp xuất trong `C:\Users\<người dùng>`, nên xuất thẳng vào `C:\CongTyAI\…\thanh-pham\` có thể bị từ chối; công cụ chép video từ `xuat\` về công ty là giai đoạn 2 **[CHƯA CÓ]**.
- Chủ shop xem video: **Hộp thư** → thẻ **Video** (liệt kê video trong `thanh-pham/`, `ban-giao/`, `campaigns/`, phát ngay trên điện thoại, có **Tải video**).

**5.6 Khi ứng dụng gặp sự cố**
- Đèn ghi "Ứng dụng làm video đang không chạy": chủ shop bấm **Mở lại ứng dụng làm video** trên đèn.
- Đèn ghi "Cần đăng nhập lại tài khoản Google để làm video": chủ shop tự đăng nhập lại Google Flow bằng ứng dụng điều khiển từ xa trên điện thoại; bạn không giữ mật khẩu.
- Phiếu `KẸT CHO_CHU` hoặc `KẸT THIEU_CONG_CU: videoflow`: làm lại bước 5.1.

---

## 6. Fanpage tự đăng

Cách đăng: vai Đăng bài dùng Claude in Chrome hẹn giờ bài **đã được chủ shop Đồng ý** trong Meta Business Suite; đúng giờ thì Meta tự đăng. Không đi đường CRM hay API Meta.

### 6.1 Dựng (làm theo thứ tự, docs/28 mục 1)

**6.1.1 Hồ sơ Chrome riêng cho Trang**
- Ai: bạn tạo hồ sơ và cài tiện ích; **chủ shop tự đăng nhập Facebook** (bạn quay đi). Ở đâu: Chrome.
- Làm: tạo hồ sơ Chrome chỉ dùng cho Trang của shop, không cài tiện ích nào khác. Cài **Claude in Chrome chỉ trong hồ sơ này**, đăng nhập cùng tổ chức với Claude Desktop. Cho phép sẵn `business.facebook.com`. Facebook bắt xác minh: chủ shop làm trên điện thoại.
- Đạt khi: mở hồ sơ vào Facebook không bị hỏi mật khẩu; tiện ích hiện "đã kết nối"; một lượt đọc thử Business Suite chạy không hỏi quyền.

**6.1.2 Business Suite mở đúng Trang**
- Làm: vào `https://business.facebook.com/latest/composer/`. Góc trái ghi đúng tên Trang của shop. Giao diện Facebook để tiếng Việt hoặc tiếng Anh nhất quán.
- Đạt khi: trình soạn mở, tên Trang đúng. Không thấy Trang: chủ shop chưa đủ vai trò.

**6.1.3 Vai Đăng bài và đoạn chat của nó**
- Làm: `ai-office enable-role dang-bai` (nếu chưa làm ở bước 3.7). Trong đoạn chat CEO (lượt bạn gõ) nhờ mở đoạn chat vai `dang-bai` theo skill `mo-doan-chat`, tên đúng cột "Đoạn chat" của vai trong `ops/bots.md` của công ty. **[cần kiểm]** tên đoạn chat của vai này: bản mẫu `templates/ops/bots.md` chưa có dòng, đọc trong `ops/bots.md` sau khi bật.
- Đạt khi: `ops/so-phien.md` có đúng một dòng `dang-bai` `ĐANG DÙNG` đủ ô; chạy `ai-office vong-tuan kiem-da-len` thì lệnh hiện trong đoạn chat Đăng bài, không ở CEO. Hook chặn công cụ Chrome theo đúng dòng này, nên dòng sai vai là chốt sai.

**6.1.4 Tác vụ vòng tuần**: đã đăng ký ở bước 1.6 (cài mới thì bộ cài đã đăng ký; kiểm ở bước 1.13).

**6.1.5 Giấy rủi ro**
- Ai: bạn đọc to; **chủ shop ký**. Nội dung (docs/28 mục 1 dòng 12): (a) điều khoản Meta cấm truy cập tự động, Trang có thể bị cảnh báo hoặc khoá; ta đăng ít bài, dùng lịch hẹn giờ của Facebook, chủ shop tự đăng nhập, gặp cảnh báo thì dừng 6, 24, 72 giờ; (b) bài có AI phải gắn nhãn AI; (c) chủ shop chịu trách nhiệm nội dung đã đăng; (d) tháng đầu số liệu ít; (e) không đưa mật khẩu hay mã cho ai, kể cả bên cài đặt; (f) có đồng ý tự đăng nhập Windows thì ghi rõ.
- Chủ shop không ký: **không bật đăng bài** (không làm 6.1.3), chỉ chạy tới bước gửi lô để xem.

### 6.2 Vòng tuần (giờ máy, múi giờ Việt Nam)

| Tác vụ | Khi chạy | Việc |
|---|---|---|
| `AI-Office-Tuan-KeHoach` | Thứ Sáu 07:00 | CEO lập 6 bài cho tuần sau (`campaigns/tuan-<thứ Hai>/lo-bai.json`) |
| `AI-Office-Tuan-SanXuat` | Thứ Sáu, Bảy, Chủ nhật 07:00 | Làm các tệp còn thiếu của lô |
| `AI-Office-Tuan-GuiLo` | Chủ nhật 17:00 | Telegram gửi chủ shop "Tuần … · N bài chờ anh/chị xem", mở thẳng thẻ **Tuần này** |
| `AI-Office-Nhac` | 30 phút một lần | Nhắc chủ shop bài chưa duyệt còn 4 giờ tới giờ đăng |
| `AI-Office-HenGio` | Hằng ngày 06:30–22:00, 30 phút một lần | Lập lượt cho vai Đăng bài hẹn giờ bài đã Đồng ý (cách giờ đăng ít nhất 30 phút, mỗi đợt tối đa 4 bài) |
| `AI-Office-KiemDaLen` | 08:30 và 21:00 | Vai Đăng bài đọc bài đã lên, ghi sổ |
| `AI-Office-Gac` | 30 phút một lần | Người gác: đổi màu đèn, bước quá hạn, bài hẹn kẹt |

Tuần mẫu: Thứ Hai 11:30 ảnh sản phẩm; Thứ Ba 20:00 video lai; Thứ Tư 11:30 câu hỏi hoặc mẹo; Thứ Năm 20:00 video mẹo; Thứ Sáu 11:30 bài có giá (bài đỏ); Chủ nhật 20:00 video hậu trường. Trang **Lịch tự chạy** có mục **Vòng tuần Fanpage** để xem các bước.

Chạy tay một bước bất cứ lúc nào (đứng trong đúng công ty đang hoạt động; lệnh bỏ qua `--workspace`):

```powershell
ai-office vong-tuan lap-ke-hoach
ai-office vong-tuan san-xuat
ai-office vong-tuan gui-lo
ai-office vong-tuan hen-gio
ai-office vong-tuan kiem-da-len
ai-office vong-tuan nhac
ai-office vong-tuan gac
```

Mọi bước lập cho **tuần sau** (thứ Hai kế tiếp). Cài hôm nay thì lô đầu tiên về chủ shop chiều Chủ nhật. **Bạn đọc lô đầu tiên trước 17:00 Chủ nhật** (tệp `lo-bai.json` và các tệp bài).

### 6.3 Chủ shop duyệt từng bài (Mức 1)

- Ai: **chủ shop**. Ở đâu: điện thoại, trang chủ shop → thẻ **Tuần này** (hoặc bấm tin Telegram).
- Làm, với từng bài:
  - Đọc thẻ xem trước (giờ đăng, chữ, ảnh hoặc video, dòng "Video có sử dụng AI" nếu có, dòng "Nếu anh/chị chưa bấm, bài này sẽ không đăng").
  - Bài đỏ (có giá, khuyến mãi) ghi **Cần xem kỹ**: tích **Giá đúng** và **Ngày đúng** trước, nút **Đồng ý** mới sáng.
  - Bấm **Đồng ý**. Có **Hoàn tác** trong 10 giây.
  - Muốn đổi: **Sửa** (mở thẻ **Nhắn AI**, điền sẵn tên bài, chủ shop gõ chỗ sửa). Không muốn đăng: **Bỏ bài này**.
- Đạt khi: thẻ ghi "Đã đồng ý", sau đó "Đang hẹn giờ…", rồi "Đã hẹn giờ trên Facebook", lên rồi có **Xem trên Facebook**.
- Gõ `Duyệt <mã bài>` trong chat **không có hiệu lực**; hệ thống trả lời hướng dẫn bấm Đồng ý.

### 6.4 Kiểm bài đã lên

- AI: `AI-Office-KiemDaLen` 08:30 và 21:00 ghi sổ đăng.
- Bạn (tuần đầu, mỗi ngày): nhìn đèn; mở Business Suite → Content → **Đã lên lịch** (Scheduled) trên hồ sơ Chrome của Trang, đối chiếu với thẻ **Tuần này**.
- Thẻ ghi "Chưa lên được, em đã báo người cài đặt": đọc tin ở kênh người cài đặt, xử lý theo mục 9.

### 6.5 Tạm dừng và chạy lại

- **Chủ shop** bấm **Tạm dừng đăng bài** (cuối thẻ Tuần này) → **Đúng, tạm dừng**. Đèn đỏ "Đang tạm dừng đăng bài". Chạy lại: bấm **Chạy lại đăng bài** trên đèn.
- Tạm dừng, Sửa, Bỏ **không kéo được bài đã hẹn khỏi lịch Facebook**: bài vẫn lên đúng giờ. Bạn nhận **đúng một** tin liệt kê bài đang hẹn (ví dụ `T1214-04 (Thứ Năm, 8 giờ tối)`).
- **Bạn** gỡ từng bài: Business Suite → Content → **Đã lên lịch** → bài đó → Delete. Rồi ghi lại từng bài:
  ```powershell
  ai-office dang-bai chot <mã bài> --go-khoi-lich
  ```
  Chưa chạy lệnh này thì hệ thống coi bài vẫn đang hẹn và không bao giờ hẹn lại. Lệnh còn `--da-hen` (bài có trong Đã lên lịch), `--loi`, và `--link <link bài>`.
- Dặn chủ shop: "Muốn bỏ bài đã hẹn, bấm Tạm dừng; đừng chỉ bấm Bỏ."

### 6.6 Chạy thử thật một bài ảnh

- docs/28 mục 1 dòng 11: hẹn một bài ảnh lên Trang thật, nội dung chủ shop đã đồng ý, giờ cách hiện tại ít nhất 30 phút; xem tab Đã lên lịch và xem bài lên đúng giờ.
- **[cần kiểm]** bản 5.3.0 không có lệnh tạo một bài lẻ ngoài lô tuần. Cách làm được bằng lệnh có sẵn: chạy tay `lap-ke-hoach`, `san-xuat`, `gui-lo` (mục 6.2) để có lô tuần sau, chủ shop **Đồng ý** một bài, rồi chạy `ai-office vong-tuan hen-gio`. Bài sẽ hẹn vào giờ của tuần sau, nên "lên đúng giờ" chỉ kiểm được khi tới giờ đó.

---

## 7. Quảng cáo Facebook (Phòng Quảng cáo Meta, giai đoạn A)

Giai đoạn A: văn phòng đọc số, **đề nghị** đổi ngân sách hay tắt/bật, và chỉ làm khi chủ shop bấm duyệt (hoặc khi đủ cấp tự làm, trong trần tiền). Mọi lệnh có dạng `ai-office quang-cao <lệnh> --cong-ty <mã công ty> ...` (thêm `--help` để xem tuỳ chọn), **trừ** `chay --mot-vong` và `chay` (chạy cho mọi công ty). Mã thoát 0 là xong, 2 là đầu vào sai.

Ba nguyên tắc:

- Mã truy cập Meta thuộc về **chủ shop**, tạo trong Business Manager của chính họ. Bạn không giữ bản sao, không gõ vào chat, không chụp.
- Văn phòng chỉ đụng chiến dịch được **giao** bằng lệnh `giao`. Cái gì không giao thì chỉ đọc.
- Mọi thao tác trong Business Manager làm cùng chủ shop ngồi cạnh (chủ shop tự đăng nhập, tự gõ mã hai lớp).

### 7.0 Điều kiện trước khi bắt đầu

- Đã đạt điều kiện ở mục 0.1 (thử thật trên all1). Chưa đạt: chỉ làm 7.1.1 đến 7.1.5 (để sẵn ứng dụng và giới hạn Meta), dừng ở đó.
- Chủ shop đã quyết: trần ngày, trần cứng, giá chấp nhận cho mỗi kết quả, giới hạn chi tiêu tài khoản trên Meta.

### 7.1 Dựng từng bước (docs/28, mục "Phòng Quảng cáo (Meta)")

| Bước | Ai, ở đâu | Làm | Đạt khi |
|---|---|---|---|
| 7.1.1 Tạo ứng dụng loại Business | Chủ shop, Meta for Developers | Tạo ứng dụng loại **Business**, gắn vào đúng Business Manager của shop (không dùng Business Manager của bạn). Tên ví dụ "Văn phòng AI - <tên shop>" | Ứng dụng hiện trong Business Settings > Accounts > Apps |
| 7.1.2 Tạo System User | Chủ shop, Business Settings > Users > System Users > Add | Ưu tiên vai Employee; chỉ dùng Admin khi Meta không cho tạo mã với vai thấp hơn | System User có trong danh sách |
| 7.1.3 Giao tài sản cho System User | Chủ shop, System User → Add Assets → tab Ad Accounts | Chọn **mọi** tài khoản quảng cáo văn phòng sẽ quản lý, cấp quyền quản lý chiến dịch. Có tài khoản mới về sau cũng phải giao lại ở đây | Mỗi tài khoản định giao đều có trong tài sản. **Thiếu bước này, Meta trả "không tồn tại" thay vì "không có quyền"** |
| 7.1.4 Tạo mã không hết hạn | Chủ shop, System User → Generate New Token | Chọn ứng dụng ở 7.1.1, thời hạn **Never**, chỉ quyền `ads_management` và `ads_read`. **Giữ trên màn hình**, chưa dán đi đâu | Meta hiện mã dài. Lỡ đóng cửa sổ: tạo mã mới, thu hồi mã cũ |
| 7.1.5 Giới hạn chi tiêu trên Meta (**bắt buộc**) | Chủ shop, Ads Manager > Billing & Payments > Account Spending Limit | Đặt mức thật sự chấp nhận mất, ví dụ 2–3 lần ngân sách một ngày. Đây là hàng rào do Meta giữ | Ads Manager hiện số; số đó ghi vào giấy bàn giao (**[CHƯA CÓ]** mẫu giấy). Không có giới hạn phía Meta thì **không bật phòng này** |
| 7.1.6 Nối kết nối | Chủ shop dán mã; bạn gõ lệnh; **PowerShell thật** bạn tự nhìn thấy (không phải terminal trong Claude Desktop, không phải ô chat) | `ai-office quang-cao ket-noi --cong-ty <mã> --nen-tang meta --ten "<tên shop>"`. Lệnh hỏi mã ở chế độ ẩn: chủ shop dán mã ở 7.1.4 rồi Enter. Không đưa mã vào dòng lệnh, biến môi trường hay tệp | In "Đã nối kết nối", liệt kê tài khoản (mã, tên, tiền tệ), tất cả đang **TẮT**; `ai-office quang-cao trang-thai --cong-ty <mã>` thấy kết nối hoạt động |
| 7.1.7 Kiểm múi giờ, tiền tệ, rồi bật tài khoản | Bạn, PowerShell | Xem `ai-office quang-cao trang-thai --cong-ty <mã>`. Múi giờ tài khoản phải là UTC+7. Rồi `ai-office quang-cao tai-khoan --cong-ty <mã> --bat <mã tài khoản>` | `trang-thai` ghi tài khoản **BẬT**, không có dòng "Lưu ý: ... múi giờ UTC...". Tiền tệ chỉ VND, USD, EUR, THB, JPY, KRW, IDR |
| 7.1.8 Giao chiến dịch | Chủ shop chọn chiến dịch; bạn gõ | Thu danh sách: `ai-office quang-cao chay --mot-vong` (thấy "Máy quảng cáo đang chạy" thì bỏ qua). Rồi `ai-office quang-cao giao --cong-ty <mã> --tai-khoan <mã tài khoản> --chien-dich <mã chiến dịch>` (nhắc lại `--chien-dich`, hoặc `--tat-ca`). **Chỉ ngân sách ngày**; ngân sách trọn đời bị từ chối | `trang-thai` ghi "giao N mục" đúng số |
| 7.1.9 Trần chi tiền của văn phòng | Chủ shop quyết số; bạn gõ | `ai-office quang-cao tran --cong-ty <mã> --tien-te VND --tran-ngay 100000 --tran-cung 150000`. Số viết đơn vị nhỏ nhất (USD tính bằng cent). Trần cứng ≥ trần ngày. **Tự so với giới hạn Meta ở 7.1.5**, lệnh không kiểm việc này | `trang-thai` mục "Trần chi tiền" đúng số; không còn dòng "CẢNH BÁO ... chưa có trần chi tiền" |
| 7.1.10 Mục tiêu giá mỗi kết quả | Hỏi chủ shop con số, không đoán | `ai-office quang-cao muc-tieu --cong-ty <mã> --tai-khoan <mã tài khoản> --loai tin_nhan --gia 25000` (`--loai`: `tin_nhan`, `don_hang`, `khach_tiem_nang`) | `trang-thai` ghi "mục tiêu <loại> <giá>". Chủ shop chưa có số thì chưa đặt |
| 7.1.11 Bật vai và nâng cấp tệp | Bạn | Công ty cũ: làm bước 1.7 (dòng 10a). `ai-office enable-role facebook-ads`, `ai-office doctor` | `doctor` không báo thiếu `doc-so-quang-cao-facebook`, `de-xuat-ngan-sach-facebook` |
| 7.1.12 Đoạn chat của vai | Bạn gõ trong đoạn chat CEO | Nhờ mở đoạn chat vai `facebook-ads` theo skill `mo-doan-chat`; đoạn chat mới nhận vai bằng `/nhan-vai Facebook Ads` (tên đúng cột "Đoạn chat" trong `ops/bots.md`) | `ops/so-phien.md` có **đúng một** dòng `facebook-ads` `ĐANG DÙNG`; nhắn "gọi `qc_trang_thai`" trong đoạn chat đó thì có kết quả không hỏi quyền. **Thiếu bước này, mọi đề nghị bị chặn** |
| 7.1.13 Máy quảng cáo | Bạn | Tác vụ `AI-Office-Ads` (đã đăng ký ở 1.6). Tác vụ kiểu Interactive: chỉ chạy khi tài khoản Windows của văn phòng đang đăng nhập | Task Scheduler: `AI-Office-Ads` ở Running; 5 phút sau `trang-thai` vẫn không lỗi |
| 7.1.14 Thử một vòng | Bạn và chủ shop | `ai-office quang-cao chay --mot-vong` | In "Đã chạy một vòng cho N công ty, 0 lỗi". Mã 1 là mọi công ty đều lỗi: đọc các dòng `[mã công ty] ...` |

### 7.2 Trần nhỏ trước

- Tuần đầu: một chiến dịch thử, ví dụ 100.000đ một ngày. Cấp chi tiền (`chi-tien-quang-cao`) bắt đầu ở **Lv.1**: chỉ đọc số và đề nghị, mọi thay đổi hỏi chủ shop.
- Tự lên Lv.2 sau 5 đề nghị chủ duyệt không sửa; Lv.3 sau 10 đề nghị duyệt không sửa (3 gần nhất liền nhau) và 0 sự cố. Lv.3 chỉ được tự tắt khi luật tắt khớp và giảm ngân sách tối đa 50% mỗi lần.
- Lv.4, Lv.5 cần chủ shop cho phép, nhưng giao diện cho lên cấp và chỉnh trần **[CHƯA CÓ]**, nên thực tế dừng ở Lv.3.
- Tăng trần: **chủ shop quyết**, bạn chạy lại `ai-office quang-cao tran`. Giới hạn Meta vẫn là trần tuyệt đối.

### 7.3 Đề nghị tới chủ shop thế nào, chủ shop duyệt thế nào

1. Máy quảng cáo xếp ba lượt làm việc mỗi ngày (9 giờ, 14 giờ, 20 giờ). CEO giao vai `facebook-ads` đọc số (`doc-so-quang-cao-facebook`), rồi nếu cần thì đề xuất (`de-xuat-ngan-sach-facebook`). Sau chấm chéo, vai gửi đề nghị bằng `qc_de_nghi`.
2. Đề nghị vượt quyền tự làm: CEO nhận tin hệ thống mở đầu "Phòng Quảng cáo xin anh/chị duyệt (<mã>):" (đây **chưa** phải lời duyệt), nói lại với chủ shop bằng lời thường.
3. **Chủ shop** duyệt ở một trong hai chỗ:
   - Trang chủ shop → thẻ **Quảng cáo hôm nay** (hoặc **Hộp thư**): **Duyệt**, **Bỏ**, hoặc **Sửa số** (gõ số mới → **Lưu số mới** / **Thôi**). **Duyệt** và **Sửa số** có **Hoàn tác** 10 giây.
   - Telegram: **✅ Duyệt** rồi **✅ Xác nhận duyệt** (hoặc **Huỷ**); **🛑 Bỏ**.
4. Lời duyệt được ký: chỉ trang web của chủ (qua link có mã) và bot Telegram ký được, mỗi yêu cầu dùng một lần. Gõ `Duyệt QC-…` trong chat **không có hiệu lực**. Báo "Em chưa chắc đây là anh/chị bấm, nên chưa làm…": chủ shop mở lại trang rồi bấm lại.
5. Sau 10 giây, máy đọc lại đối tượng; số đã đổi thì huỷ và vai đề nghị lại. Đề nghị quá 24 giờ thì hết hạn, CEO nhắc một lần. CEO báo kết quả đúng một lần ("Phòng Quảng cáo báo kết quả").
6. Máy có nhiều công ty đang chạy: trên web, chủ chọn đúng công ty ở góc trên trái rồi duyệt; trên Telegram, nút của tin nào đi về công ty ghi ở đầu tin đó (`docs/35-nhieu-cong-ty-mot-cua.md`). Công ty đang tạm dừng thì không duyệt được.

### 7.4 Dừng, Chạy lại, Tắt hết

| Việc | Chủ shop trên web (trang chủ, thẻ Quảng cáo hôm nay) | Chủ shop trên Telegram | Kết quả |
|---|---|---|---|
| Dừng AI quảng cáo | **Dừng AI quảng cáo** → **Đồng ý dừng** | `/dungqc` → **✅ Xác nhận dừng** | Thẻ ghi "Em đang dừng mọi việc tự làm với quảng cáo". Văn phòng chỉ còn đề nghị; đề nghị mới được giữ chờ. **Quảng cáo đang chạy vẫn chạy** |
| Cho chạy lại | **Cho chạy lại** | `/chaylaiqc` → **✅ Xác nhận chạy lại** | Văn phòng làm việc trở lại trong trần |
| Tắt hết | **Tắt hết quảng cáo** → gõ đúng `TẮT HẾT` → **Tắt hết quảng cáo**; **Hoàn tác** trong 10 giây | `/tathetqc` → **✅ Xác nhận tắt hết** (không hoàn tác được) | Tắt mọi quảng cáo **văn phòng quản lý**; đồ người khác chạy không bị đụng |

CEO không tự dừng được, chỉ nhắc chủ shop bấm.

**Người cài đặt tắt hẳn máy quảng cáo** (khi chủ shop báo "quảng cáo tự đổi" mà nút Dừng không ăn):

```powershell
Disable-ScheduledTask -TaskName 'AI-Office-Ads'
Stop-ScheduledTask -TaskName 'AI-Office-Ads'
```

Kết thúc luôn tiến trình `pythonw` nếu còn. Chắc nhất: chủ shop thu hồi mã trong System User; Meta không nhận lệnh nào nữa.

### 7.5 Người cài đặt theo dõi mỗi ngày (tuần đầu)

- `ai-office quang-cao trang-thai --cong-ty <mã>`: kết nối, tài khoản, trần, cấp từng vai, "Đề nghị đang chờ".
- Task Scheduler: `AI-Office-Ads` ở Running (tài khoản Windows còn đăng nhập).
- Kênh Telegram người cài đặt: lỗi xác thực (mã bị thu hồi, thiếu quyền) chỉ báo bạn, không báo chủ shop. Sửa: làm lại 7.1.3, 7.1.4 rồi chạy lại `ket-noi` với **cùng tên kết nối**.
- Ads Manager (cùng chủ shop): chi thực tế so với trần và giới hạn Meta. Báo cáo 21:00 của CEO có phần quảng cáo (`qc_bao_cao`).
- Cầu chì tiền: chi hôm nay chạm trần thì tắt những gì văn phòng vừa tăng hoặc bật trong 24 giờ; vượt 1,2 lần trần thì tắt mọi thứ văn phòng quản lý. Cầu chì phải ra tay vì thao tác của phòng là sự cố: cấp chi tiền tụt về Lv.3. Chi cả tài khoản (kể cả phần người khác chạy) chạm trần thì chỉ báo, không tắt đồ của người khác.

### 7.6 Những gì KHÔNG tự động ở giai đoạn A

- Quảng cáo mới ngoài loại mời nhắn tin Messenger (từ 5.3.50 văn phòng dựng được loại này: chủ shop duyệt đúng hình và lời, dựng xong vẫn tắt, hỏi lần nữa trước khi bật); sao chép quảng cáo; đổi nhắm chọn hay nội dung của quảng cáo đang có.
- TikTok, Google Ads (giai đoạn C, D). Chỉ Meta.
- Ngân sách trọn đời. Tiền tệ ngoài bảy loại đã nêu.
- Thêm tài khoản, thêm tiền tệ, nâng trần cứng: chỉ người cài đặt, bằng lệnh. Trang web cho người cài đặt **[CHƯA CÓ]**.
- Máy quảng cáo không chạy khi tài khoản Windows đăng xuất.
- Tin cầu chì gửi chủ shop chưa ghi tên công ty.

---

## 8. Vận hành hằng ngày

### 8.1 Buổi sáng và buổi tối

| Khi | Chủ shop (điện thoại) | Người cài đặt (từ xa, tuần đầu) | AI tự làm |
|---|---|---|---|
| Sáng | Mở trang chủ shop: nhìn đèn. Vàng thì bấm việc đèn chỉ (ví dụ xem bài chờ). Đọc thẻ **Quảng cáo hôm nay** nếu có | Nhìn đèn; đọc kênh Telegram người cài đặt; `ai-office quang-cao trang-thai --cong-ty <mã>`; `Get-ScheduledTask AI-Office-* \| Select TaskName, State`; **Hộp thư** → "Lượt chạy lỗi gần đây" | 06:30 hẹn giờ bài đã Đồng ý; 07:00 kiểm sức khoẻ; 08:00 hàng đợi duyệt; 08:30 kiểm bài đã lên; 9 giờ lượt quảng cáo |
| Trong ngày | Duyệt khi có tin Telegram; nhắn việc ở **Nhắn AI** (kèm ảnh sản phẩm mới) | Trả lời tin kỹ thuật; gỡ bài đã hẹn khi nhận tin Tạm dừng (6.5) | Hẹn giờ mỗi 30 phút; nhắc duyệt; người gác; 14 giờ lượt quảng cáo |
| Tối | Xem **Kết quả**; đọc báo cáo của CEO | Đọc **Bản tin Điều hành 21:00** ở **Tổng quan**; đối chiếu Business Suite → Đã lên lịch | 20 giờ lượt quảng cáo; 21:00 báo cáo CEO và kiểm bài đã lên; 22:00 đối soát; 03:00 sao lưu |
| Chủ nhật | 17:00 nhận lô tuần sau, duyệt từng bài | Đọc lô **trước** 17:00 | Gửi lô |

Dặn chủ shop tắt tiếng bot vào ban đêm trong Telegram: tin có thể đến bất cứ giờ nào (chưa có "giờ yên tĩnh").

### 8.2 Hộp thư

Ở cổng quản trị (điện thoại: **Xem văn phòng AI** → **Hộp thư**). Có:

- **Phiếu chờ anh/chị duyệt**: phiếu `awaiting_ceo`, nút **Duyệt** / **Yêu cầu sửa** / **Bác bỏ**.
- **Cần anh/chị**: phiếu Kẹt chỉ chủ gỡ được, nút **Cho chạy lại** / **Huỷ việc** / **Nhắn CEO** (mục 8.7).
- **Lượt chạy lỗi gần đây**: vai nào chạy lỗi (bạn xem, không phải chủ shop).
- Thẻ **Cần Bạn Quyết Định**: lối tắt **Mở Tuần này** khi có bài chờ; đề nghị quảng cáo; nút dừng hoặc tắt quảng cáo ("Quảng cáo: dừng hoặc tắt"); **Tạo mã ghép**; câu hỏi của AI; "2. Đề Xuất Chi Tiêu & Đăng Bài Cần Chủ Duyệt"; "4. Sổ tay Doanh nghiệp chờ bạn xác nhận chuẩn".
- Thẻ **Kiểm Tra Bài Viết & Dạy AI Sửa Bài**, **Lịch sử Đã Duyệt**, **Video**.

Dải đỏ "Claude Desktop đang chờ bạn ở máy": có hộp chỉ app trả lời được (tin cậy thư mục, đăng nhập theo đường dẫn, hộp chi phí bộ não, ghi vào `.claude/`). Bạn ra máy xử lý (docs/25 mục 2).

### 8.3 Duyệt bằng nút hay bằng gõ chữ

**Nút (mặc định, luôn đúng):** Hộp thư (web hoặc điện thoại), thẻ **Tuần này**, thẻ **Quảng cáo hôm nay**, thẻ Telegram.

**Gõ chữ trong chat** (thiết kế duyệt trong chat, `LUAT-CHUNG.md` mục 8):

- Ai: **chỉ chủ shop**, tự gõ trong ô chat của **Claude Desktop**, ở bất kỳ đoạn chat nào của công ty. Người cài đặt không bao giờ gõ.
- Cú pháp, mỗi lệnh một dòng riêng:
  ```text
  Duyệt <mã>
  Sửa <mã>: <lý do>
  Bác bỏ <mã>
  ```
  Không phân biệt hoa thường, có dấu hay không dấu đều được. Dòng phải khớp trọn mẫu: lệnh giữa câu, trong trích dẫn hay trong khối ``` không tính. Tối đa 10 lệnh mỗi tin.
- Áp dụng cho: phiếu đang "Chờ anh/chị duyệt" (mã dạng `261209-03`, `261209-03a`) và mã quyết định `DEC-`, `RED-`, `YEL-`.
- **Khi nào có hiệu lực:** lúc chủ gửi, AI chỉ được báo "đã nhận"; lời duyệt **chưa** có hiệu lực. Khi AI trả lời xong lượt đó, hệ thống kiểm bản ghi phiên đúng là chữ chủ tự gõ trong Claude Desktop rồi mới ghi, qua đúng đường của nút web. Chỉ khi thấy dòng "Hệ thống duyệt qua chat:" kèm "Đã ghi …" thì mới là đã duyệt.
- **Không tính:** tin từ đoạn chat khác, đoạn chat do AI mở, việc hẹn giờ, lượt chạy ẩn `claude -p`, câu "ok", "được", "làm đi". AI không được tự coi câu nào là lời duyệt.
- **Giới hạn 15 phút:** lượt trả lời dài hơn 15 phút thì lời gõ hết hạn; chủ gõ lại hoặc bấm nút.
- **Remote Control** (gõ từ điện thoại vào Claude Desktop) có thể bị từ chối **[cần kiểm]**: hệ thống báo "Không ghi <mã>: hệ thống không xác nhận được đây là chữ chủ tự gõ. Anh/chị bấm nút trên Hộp thư." Cách hỏng này an toàn.
- **Không dùng được** cho bài Fanpage tuần (mã `T1214-02`: hệ thống trả lời hướng dẫn bấm **Đồng ý**) và đề nghị quảng cáo (mã `QC-…`: hướng dẫn bấm **Duyệt** trên trang chủ hoặc Telegram).
- **[cần kiểm]** gõ `Duyệt <mã>` trong khung **Nhắn AI** hay **Trò chuyện với CEO** trên web: thiết kế chỉ đo trong Claude Desktop, nên dặn chủ shop dùng nút.

### 8.4 Trực ban, Lịch tự chạy, Chi phí, Kết quả

- **Trực ban:** đoạn chat CEO nhận lệnh từ web. Tác vụ `AI-Office-Desktop` mỗi 2 phút mở lại Claude Desktop và gọi Trực ban vào ca sau khi app hay máy khởi động lại. Mỗi vòng nó cũng kiểm web `:8080` và `:3100`: hỏng hai lần liền thì bật lại qua `AI-Office-Startup` và nhắn bạn một tin (mục 9). Web báo "Đang chờ Trực ban vào ca…" thì vào đoạn chat CEO gõ `/truc-ban`. Thôi trực: `/truc-ban nghỉ`.
- **Lịch tự chạy:** bảng Giờ, Vai, Kỹ năng, Mô tả, và mục **Vòng tuần Fanpage**.
- **Nhân sự AI:** trang từng vai có **Tạm dừng** / **Bỏ tạm dừng** và **Chạy ngay**.
- **Chi phí:** chi tiêu, doanh thu và đối soát SePay. Tiền quảng cáo xem ở thẻ **Quảng cáo hôm nay** và `trang-thai`.
- **Kết quả** (trang chủ shop): số lấy từ Facebook; chưa có số thì để trống, không ghi 0.

### 8.5 Làn Đỏ

Tám nhóm luôn dừng ở `CHỜ DUYỆT`, khoá cứng không quá Lv.3: chi tiền (`spend_money`), đổi ngân sách hoặc bật/tắt quảng cáo (`change_ads_budget`), hoàn tiền/giảm giá ngoài bảng giá, xoá dữ liệu hoặc đổi tài khoản ngân hàng, cam kết thay chủ, đăng công khai (`publish_live_production`), sửa luật/hồ sơ vai/skill/cấu hình, dùng người thật.

- Chủ shop ra lệnh nhanh trong chat ("đăng luôn đi") thì CEO vẫn phải lập phiếu cần chủ duyệt; phiếu chỉ đi tiếp khi chủ shop bấm Duyệt, Sửa hoặc Bác bỏ (hoặc gõ đúng cú pháp ở 8.3).
- Cổng Làn Đỏ chỉ nhận ô quyết định **mở đầu bằng nhãn DUYỆT do hệ thống ghi**, chỉ xét dòng đủ 6 cột; AI không được sửa thẳng `ops/DECISIONS.md`.
- Hai ngoại lệ có lời duyệt riêng: bài Fanpage tuần (nút Đồng ý, đúng mã băm) và đề nghị quảng cáo (nút Duyệt của máy quảng cáo, có ký).

### 8.6 Sau khi nâng cấp: duyệt lại các dòng Làn Đỏ viết tay

- Ai: bạn tìm; AI lập lại phiếu; **chủ shop duyệt bằng nút**. Ở đâu: `C:\CongTyAI\<mã công ty>\ops\DECISIONS.md` (chỉ đọc), đoạn chat CEO, Hộp thư.
- Làm:
  1. Đọc `ops/DECISIONS.md`. Tìm việc Làn Đỏ còn dùng tới mà ô quyết định viết tay kiểu "CEO đã DUYỆT ngày 1/12" (không mở đầu bằng nhãn DUYỆT, hoặc dòng không đủ 6 cột).
  2. Trong đoạn chat CEO, nhờ lập lại phiếu cần chủ duyệt cho đúng các việc đó.
  3. Chủ shop bấm **Duyệt ngay** (mục "2. Đề Xuất Chi Tiêu & Đăng Bài Cần Chủ Duyệt") hoặc **Duyệt** (Phiếu chờ anh/chị duyệt).
- Đạt khi: mỗi việc có dòng mới do hệ thống ghi nhãn DUYỆT. **Không** sửa tay `ops/DECISIONS.md`. **[CHƯA CÓ / cần kiểm]** công cụ liệt kê sẵn dòng cũ không còn được tính.

### 8.7 Điều hành bằng cách nhắn CEO trên web

Chủ shop chỉ nhìn và bấm trên web; Claude Desktop chạy ngầm, không cần đọc đoạn chat trong đó.

- **Nhắn ở đâu:** trang **Nhân sự AI** → CEO → thẻ **Trò chuyện** (để làn Tự chọn: máy chưa có Claude Code thì tin đi Làn 2 qua Trực ban). Giao việc, hỏi tiến độ, nói "phiếu 261210-09b chạy lại đi" đều nhắn ở đây. CEO trả lời lên web bằng `tra_loi_web`; chữ CEO chỉ viết trong Claude Desktop coi như chủ không thấy.
- **Nhân viên vướng thì CEO xử lý:** vai nào báo Kẹt thì CEO được đánh thức ngay (lời "Nhân viên báo Kẹt"). CEO tự gỡ, giao lại, đổi cách làm hay nhờ vai khác. CEO gỡ được mọi Kẹt do vai AI đặt; Kẹt do chủ đặt vẫn chỉ chủ gỡ.
- **Thẻ "Cần anh/chị":** phiếu Kẹt cần chủ (chủ đặt Kẹt, lý do bắt đầu bằng `CHO_CHU`, hoặc Kẹt máy chủ đặt mà CEO không được gỡ) hiện ở **Hộp thư** và bật lên giữa màn hình như Làn Đỏ (thứ tự: câu hỏi của AI, Làn Đỏ, bài chờ duyệt, rồi việc cần chủ). **Để sau** thì cất tới lần mở lại tab.
- **Nút trên thẻ:** **Cho chạy lại** gửi bình luận "Cho chạy lại" của chủ vào phiếu (đúng đường bình luận của chủ, phiếu mở lại và người làm được đánh thức); **Huỷ việc** huỷ phiếu; **Nhắn CEO** mở thẻ Trò chuyện của CEO, điền sẵn "Về phiếu <mã>: ". Trang phiếu đang Kẹt cũng có nút **Cho chạy lại**.
- **Lỗi tạm thời tự thử lại:** `tao_giong.py` gặp lỗi mạng (WebSocket 1006, hết giờ, mất kết nối) tự thử lại 3 lần, chờ 5, 15, 45 giây; `ai-office video run tao_giong.py` có trần 900 giây (mặc định 120). Vẫn lỗi thì vai báo Kẹt với lý do `TAM_THOI: …`; người gác (30 phút một lần) tự mở lại phiếu Kẹt `TAM_THOI` quá 30 phút, tối đa 3 lần, quá 3 lần thì chuyển CEO. Chủ shop không phải bấm gì.

---

## 9. Bảng xử lý sự cố

| Triệu chứng | Nguyên nhân | Cách sửa |
|---|---|---|
| Web báo "Đang chờ Trực ban vào ca…" | Đoạn chat CEO chưa nhận ca | Vào đoạn chat CEO: bấm **Tin cậy** nếu app hỏi, gõ `/truc-ban`, Enter (docs/23) |
| Cài từ đoạn chat Claude, dịch vụ chạy sai chỗ, uv báo "Missing expected target directory…" | Lệnh chạy trong vùng chứa MSIX của Claude Desktop (VPS-07) | Chạy bộ cài bằng nhấp đúp hoặc PowerShell thường; bật dịch vụ bằng `Start-ScheduledTask -TaskName 'AI-Office-Startup'` |
| Bạn nhận tin "Web văn phòng không trả lời <số> lần kiểm liền… Người gác đã bật lại qua tác vụ AI-Office-Startup" | `:8080` hoặc `:3100` chết giữa chừng. Ví dụ dịch vụ được bật từ trong Claude Desktop rồi app khởi động lại (VPS-07, sự cố 10/12/2026) | Thường không phải làm gì. Người gác trong `AI-Office-Desktop` (mỗi 2 phút) thấy hỏng 2 lần liền thì chạy `AI-Office-Startup`; web lên lại sau 2–5 phút. Kiểm `http://127.0.0.1:8080/api/overview`. Mỗi đợt hỏng chỉ một tin. Trạng thái ở `.claude\state\gac-web.json` trong thư mục công ty (`hong`, `lan_bat_lien`, `tong_lan_bat`, `ket_qua_bat`). Nhận tin này nhiều lần trong tuần: tìm nguyên nhân trong `nhat-ky\runtime\core-8080.err.log` |
| Tin "đã được bật lại 3 lần liền… mà vẫn không lên" | `start-office.ps1` không dựng được dịch vụ (Python, thư viện, cổng bị giữ) | Xem `nhat-ky\runtime\core-8080.err.log`, `pixel-3100.err.log`; sửa, rồi `Start-ScheduledTask -TaskName 'AI-Office-Startup'` trong PowerShell thường. Trong lúc đó người gác vẫn thử lại, cách nhau 10, 30, rồi 60 phút |
| Tin "người gác không bật lại được: máy không có tác vụ…" hoặc "…đang bị tắt (Disabled)" | Tác vụ `AI-Office-Startup` chưa đăng ký, hoặc bị tắt (ví dụ `cap-nhat.ps1` dừng giữa chừng) | Chạy lại `register-tasks.ps1` (bước 1.6) hoặc `Enable-ScheduledTask -TaskName 'AI-Office-Startup'`, rồi bước 1.12 |
| Tắt web để bảo trì mà vài phút sau nó tự bật lại | Tắt bằng `Stop-Process` hay đóng cửa sổ, nên `pids.json` còn và người gác coi là web chết | Tắt bằng `stop-office.ps1` (dọn `pids.json`). Cần tắt hẳn người gác: đặt biến người dùng `AI_OFFICE_GAC_WEB=0` (`[Environment]::SetEnvironmentVariable('AI_OFFICE_GAC_WEB','0','User')`), xoá biến khi xong |
| `:3100` chết mà người gác không bật lại | Lần bật trước `start-office.ps1` không chạy được `:3100` (`pids.json` ghi `"pixel": null`), nên người gác chỉ gác `:8080` | Xem dòng `:3100 ... MODULE_NOT_FOUND` bên dưới; sửa xong thì bước 1.12 |
| `:8080` lên mà `:3100` không lên, `MODULE_NOT_FOUND` | Thiếu thư viện Pixel Office (VPS-02) | `start-office.ps1` tự cài khi thiếu: chạy lại tác vụ `AI-Office-Startup`; xem `nhat-ky\runtime\pixel-3100.err.log` |
| Tải lên Plugin không nhận | Chọn nhầm thư mục hoặc gói `VanPhongAI-v*.zip` (VPS-04) | Chọn đúng `C:\VanPhongAI\vanphong-ai-plugin.zip` |
| Đội đã duyệt mà chưa có đoạn chat phòng | Chưa bấm **Mở đội ngay** (app chỉ mở đoạn chat khi người ngồi máy bấm) | Vào đoạn chat CEO bấm **Mở đội ngay** |
| Chủ bấm Cho phép trên web mà app vẫn chặn ghi `.claude/` | Đường dẫn được bảo vệ, chỉ hộp hỏi của app cho phép được | Ra máy bấm trong app; đổi hồ sơ vai nên đi qua bản cập nhật (`upgrade-company`) |
| `phieu_cua_toi` báo chưa nhận ra vai | Sổ phiên thiếu dòng `ĐANG DÙNG` kèm mã phiên | Làm lại `/nhan-vai <tên đoạn chat>` |
| Công cụ phiếu không có trong danh sách | Claude Desktop chưa nạp lại MCP | Thoát hẳn app rồi mở lại |
| `Write` vào `tasks/` không bị chặn | `settings.json` chưa được gộp | Chạy lại `ai-office upgrade-company --apply`, đọc `settings_merged`. Không cấp lại quyền ghi `tasks/` |
| `register-tasks.ps1 -DryRun` báo lỗi quyền | Chạy bằng tài khoản khác | Chạy PowerShell bằng tài khoản đã đăng nhập sẵn trên máy |
| Bài lên sai giờ, bước tuần không chạy | Múi giờ Windows sai | `tzutil /g` phải là `SE Asia Standard Time`; sửa rồi chạy lại `register-tasks.ps1` |
| Đèn đỏ sau 10 phút khởi động lại | Trực ban chưa mở lại đoạn chat, hoặc Chrome chưa mở | Mở lại, rồi `ai-office vong-tuan gac`. Chrome không tự mở: kiểm tác vụ `AI-Office-Desktop` |
| Đổi mã web báo "A standalone server is already running" | Máy chủ cũ còn chạy | Quay lại bước dừng của 1.9 |
| Bạn không nhận tin ở kênh người cài đặt | Chưa `/start` bot, hoặc chat id sai | `/start` bot; chạy lại `ai-office telegram nguoi-cai-dat --chat-id <chat id>` |
| Đèn vàng "Bài <giờ> chưa chắc đã hẹn giờ, em đã báo người cài đặt" | Lượt hẹn bị ngắt giữa chừng (bài kẹt `dang_hen`) | Mở Đã lên lịch: có bài thì `ai-office dang-bai chot <mã bài> --da-hen`; không có thì `--go-khoi-lich`; lỗi trang thì `--loi` |
| Chủ shop Sửa bài đã hẹn, bạn nhận tin "bản cũ đã hẹn giờ, cần gỡ trên Facebook rồi hẹn lại" | Bài đã hẹn không tự gỡ | Gỡ bản cũ trong Business Suite **trước**, rồi `ai-office dang-bai chot <mã bài> --go-khoi-lich` |
| Bài duyệt sau 21:45 cho giờ đăng 06:30–06:50 sáng hôm sau không lên | Lượt hẹn cần cách giờ đăng ít nhất 30 phút | Bình thường; nhắc chủ shop duyệt sớm |
| Video bị cổng kiểm loại, bạn nhận tin | Tệp trên 300 MB, hoặc tệp trên 9,5 MB không phải mp4, mov, jpg, jpeg, png, webp | Xuất lại `final.mp4` ngắn hơn hoặc đúng đuôi; hoặc đường "Gửi bài để tôi tự đăng". Tệp từ 9,5 MB đến 300 MB không cần nén: vai Đăng bài tự chia phần khi gắn |
| Đèn đỏ "Đang tạm dừng đăng bài · Facebook đang yêu cầu kiểm tra tài khoản…" | Trang cảnh báo hoặc bắt xác minh | Hệ thống tự nghỉ 6, 24, 72 giờ. Chủ shop xác minh trên điện thoại. Vẫn đăng trong lúc nghỉ là lỗi nặng: báo người phát triển |
| Đèn đỏ không có nút gọi | Thiếu khoá `nguoi_cai_dat` | Làm bước 1.17, tải lại trang |
| "Ứng dụng làm video đang không chạy" | ALL1 WorkFlow tắt | Chủ shop bấm **Mở lại ứng dụng làm video**; vẫn hỏng thì `ai-office video check-env --muc flow` |
| Phiếu `KẸT CHO_CHU` (Flow) | Chưa mở dự án, chưa bật Tự động hóa, hoặc chưa đăng nhập Google Flow | Bạn làm bước 5.1.2, 5.1.5; đăng nhập do chủ shop tự làm |
| "Meta không nhận mã truy cập" | Dán sai mã hoặc thiếu quyền | Tạo mã mới (7.1.4), chạy lại `ket-noi` |
| "Không thấy tài khoản quảng cáo nào", hoặc Meta báo "does not exist" | Chưa giao tài sản cho System User | Làm lại 7.1.3, rồi `chay --mot-vong` |
| Không có tuỳ chọn Never khi tạo mã | Ứng dụng chưa Live hoặc gắn sai Business Manager | Kiểm 7.1.1 |
| `giao` bị từ chối | Ngân sách trọn đời | Chủ shop đổi sang ngân sách ngày trong Ads Manager, hoặc không giao chiến dịch đó |
| `--bat` từ chối | Tiền tệ ngoài danh sách hỗ trợ | Để TẮT, ghi vào giấy bàn giao |
| `trang-thai` có "Lưu ý: ... múi giờ UTC..." | Tài khoản không ở UTC+7 (Meta không cho đổi) | Chủ shop chấp nhận số "hôm nay" lệch giờ, hoặc dùng tài khoản khác. Không sửa tay cơ sở dữ liệu |
| Còn "CẢNH BÁO ... chưa có trần chi tiền" | Thiếu trần cho tiền tệ đó | Chạy `tran` đúng tiền tệ trước khi để máy chạy |
| Đề nghị bị chặn "Chưa rõ đoạn chat này mang vai nào" | Sổ phiên thiếu hoặc sai dòng `facebook-ads` | Làm lại `/nhan-vai Facebook Ads` (7.1.12) |
| `AI-Office-Ads` không Running | Tài khoản Windows đã đăng xuất | Đăng nhập lại (tự dựng lại trong 2 phút); trên VPS đóng RDP bằng Disconnect |
| Chủ bấm Dừng mà không thấy "Em đang dừng mọi việc tự làm với quảng cáo", hoặc quảng cáo vẫn đổi | Lỗi máy quảng cáo | Gọi người cài đặt ngay: tắt hẳn máy quảng cáo (mục 7.4), thu hồi mã |
| Thẻ quảng cáo báo "Em chưa chắc đây là anh/chị bấm, nên chưa làm…" | Thiếu chữ ký hợp lệ (phiên web cũ) | Chủ shop mở lại trang rồi bấm lại |
| Gõ `Duyệt <mã>` mà báo "Không ghi <mã>: hệ thống không xác nhận được…" | Không phải chữ chủ gõ trong Claude Desktop (ví dụ Remote Control) | Chủ shop bấm nút ở Hộp thư |
| Gõ `Duyệt <mã>` mà không có dòng "Đã ghi" | Mã sai dạng, phiếu không chờ duyệt, máy chủ chưa chạy, quá 15 phút | Đọc câu hệ thống báo; bấm nút |
| Một dòng Làn Đỏ cũ "đã duyệt" mà việc vẫn bị chặn | Bản 5.3.0 không tính ô viết tay | Bước 8.6 |

---

## 10. Danh sách kiểm ngày cài (một trang)

**Trước khi đi**
- [ ] Biết kết quả thử giai đoạn 0 trên Trang phụ (bước 5, 8) và thử quảng cáo trên all1 (mục 0.1)
- [ ] Gói `VanPhongAI-v5.3.1.zip` + `.sha256`; bộ cài ALL1 WorkFlow và TTA-VideoFlow-MCP; giấy rủi ro in sẵn

**Máy và cài đặt**
- [ ] Băm gói khớp (1.1); cài mới (1.2–1.4) hoặc nâng cấp mã 0 (1.5)
- [ ] `register-tasks.ps1` đã chạy (1.6); tệp `skipped` đã chép tay (1.7); phiếu đã chuyển, `tasks/` bị chặn ghi (1.8)
- [ ] Đổi mã web nếu bản cũ dưới 5.2.0 (1.9)
- [ ] Plugin tải lên (1.11); dịch vụ bật bằng `AI-Office-Startup` (1.12)
- [ ] Phiên bản `5.3.0`, đủ tác vụ, `doctor` sạch (1.13)
- [ ] `tzutil /g` đúng; không ngủ; tự đăng nhập chỉ khi có chữ ký (1.14)
- [ ] Telegram: bot chạy, kênh bạn nhận tin thử, chủ shop đã ghép (1.15)
- [ ] Tunnel bật; link chỉ ở điện thoại chủ shop, đã thêm vào màn hình chính (1.16)
- [ ] `nguoi_cai_dat` trong `company.json` (1.17)

**Công ty và đội**
- [ ] Chủ shop tự trả lời đủ 6 chủ đề, đã Duyệt tổng kết (2.1–2.2)
- [ ] Đã bấm **Mở đội ngay**; sổ phiên đủ dòng (2.3)
- [ ] Đã gõ `Bắt đầu bước 4` (2.5)
- [ ] Mục tiêu 6 dòng do chủ shop giao (3.6); vai `dang-bai`, `san-xuat`, `facebook-ads` bật đúng ý chủ shop và có đoạn chat (3.7)

**Video**
- [ ] ALL1 WorkFlow cài, Tự động hóa bật, chủ shop tự đăng nhập Flow, `-Phan videoflow` chạy, dự án `nen` (5.1)
- [ ] `check-env --muc flow` xanh, cả sau khởi động lại; `check-env --muc khung-doc --thu` đạt (5.1.7, 5.2)

**Fanpage**
- [ ] Hồ sơ Chrome riêng, chủ shop tự đăng nhập, tiện ích đã kết nối, Business Suite đúng Trang (6.1.1–6.1.2)
- [ ] Đoạn chat Đăng bài có đúng một dòng sổ phiên (6.1.3)
- [ ] Giấy rủi ro có chữ ký và ngày (6.1.5)

**Quảng cáo (chỉ khi đủ điều kiện 7.0)**
- [ ] Ứng dụng Business, System User, tài sản, mã Never (7.1.1–7.1.4)
- [ ] Giới hạn chi tiêu trên Meta đã đặt và ghi lại (7.1.5)
- [ ] `ket-noi` trong PowerShell thật; tài khoản BẬT, UTC+7; chiến dịch đã giao; trần thấp; mục tiêu giá (7.1.6–7.1.10)
- [ ] Vai và đoạn chat `facebook-ads`; `AI-Office-Ads` Running; một vòng 0 lỗi (7.1.11–7.1.14)

**Khởi động lại và bàn giao**
- [ ] Khởi động lại máy: trong 10 phút Claude Desktop, Chrome, dịch vụ tự lên, đèn **xanh**
- [ ] Thử người gác web: tắt `:8080` bằng `Stop-Process`, web tự lên lại trong 5 phút, kênh bạn nhận đúng một tin (docs/28 mục 1 dòng 10a)
- [ ] Dạy chủ shop 15 phút, chủ shop tự làm, bạn chỉ nhìn: bấm **Đồng ý** một thẻ; **Sửa** một thẻ bằng lời; mở **Kết quả**; **Nhắn AI** một câu kèm một ảnh; **Tạm dừng đăng bài** rồi **Chạy lại đăng bài**; xem ba màu đèn; (nếu có quảng cáo) bấm thử **Dừng AI quảng cáo** rồi **Cho chạy lại**
- [ ] Đưa thẻ nhớ ba dòng; mọi loại bài ở Mức 1
- [ ] Đèn xanh lúc ra về; Telegram của bạn nhận tin thử
- [ ] Hẹn: đọc lô đầu tiên trước 17:00 Chủ nhật; nhìn đèn mỗi ngày tuần đầu; ghi mọi lần AI định nhờ chủ shop việc kỹ thuật

---

## Những chỗ chưa xác nhận

Mọi mục ghi [CHƯA CÓ / cần kiểm] trong tài liệu, theo thứ tự quan trọng:

1. **Thử tay giai đoạn 0 trên Trang phụ** (docs/28 mục 2, nhất là bước 5 và 8): repo chưa ghi kết quả. Bước 8 hỏng thì không cài đăng bài cho khách (mục 0.1).
2. **Phòng Quảng cáo chưa chạy trên tài khoản quảng cáo thật.** docs/28 bắt buộc thử trên all1 với trần nhỏ trước khi cài cho khách nào (mục 0.1, 7.0).
3. **Tác vụ con `san-xuat` có thấy công cụ `mcp__tta-videoflow__*`** khi hồ sơ chính chặn (việc thử S1 của thiết kế ALL1 WorkFlow) (5.3).
4. **Cách chủ shop ghi số tín dụng Flow kèm lời duyệt.** Đã sửa ngày 10/12 (sau gói 5.3.0):
   - trần là số N trên phiếu;
   - chủ bấm **Duyệt**, hoặc gõ hai dòng riêng (5.4.4);
   - bản riêng của all1 cũng đã sửa.

   Gói 5.3.1 đã có bản sửa.
5. **Xuất video Flow vào `thanh-pham/<mã phiếu>/`** có thể bị ứng dụng từ chối (chỉ ghi trong `C:\Users`); công cụ chép video từ `xuat\` về công ty **[CHƯA CÓ]** (5.5).
6. **Trần tín dụng Flow thường trực theo tuần trên web** (thẻ "Video nhân vật") và bật kiểu A: giai đoạn 2, **[CHƯA CÓ]** (5.4).
7. **Gõ `Duyệt <mã>` trong khung chat của trang web** (Nhắn AI, Trò chuyện với CEO) có hiệu lực hay không: thiết kế chỉ đo trong Claude Desktop (8.3).
8. **Remote Control** có được nhận là chủ gõ: thiết kế nói có thể bị từ chối (8.3).
9. **Công cụ liệt kê dòng Làn Đỏ viết tay kiểu cũ** cần duyệt lại sau nâng cấp: **[CHƯA CÓ]**, phải tìm tay (8.6).
10. **Tạo một bài thử lẻ ngoài lô tuần** để kiểm "lên đúng giờ" trong ngày cài: chưa có lệnh riêng (6.6).
11. **Tên đoạn chat của vai `dang-bai`**: bản mẫu `ops/bots.md` chưa có dòng, đọc trong `ops/bots.md` của công ty sau khi bật (6.1.3).
12. **Bot gửi lại link mới sau mỗi lần tunnel khởi động lại** (Quick Tunnel đổi địa chỉ): có trong mã, chưa kiểm trên máy thật (1.16).
13. **Bot Telegram đứng tên ai** (người cài đặt hay chủ shop) (0.2).
14. **Mẫu in giấy rủi ro và giấy bàn giao**: repo chỉ có nội dung trong docs/28, **[CHƯA CÓ]** mẫu (0.2, 7.1.5).
15. **Giao diện cho chủ shop chỉnh trần quảng cáo và cho lên Lv.4–5**, trang web cài đặt cho người cài đặt: **[CHƯA CÓ]** (7.2, 7.6).
16. **Người gác web gọi `Start-ScheduledTask AI-Office-Startup` từ tác vụ `AI-Office-Desktop`** (tài khoản thường, RunLevel Limited): test tự động chỉ hỏi một tác vụ không tồn tại. Chưa thử bật tác vụ thật trên VPS. Làm docs/28 mục 1 dòng 10a trong ngày cài (1.12, mục 9).

Ghi chú thêm, không gắn nhãn trong bài nhưng nên kiểm khi có dịp:

- Hồ sơ CEO (`templates/agents/ceo.md` bước 15) dặn tắt Tự động hóa của ALL1 WorkFlow sau khi dùng; docs/28 dặn để bật. Tài liệu này theo docs/28.
- Quyết định 58 của Phòng Quảng cáo ghi "còn mở": phiếu đề xuất của vai ở cấp 1–3 có thể vẫn lên Hộp thư qua hệ phiếu, nên chủ shop có thể thấy một đề nghị ở hai chỗ.
- Quyết định 62 ghi lỗi đã biết: sau "Tắt hết", dòng báo cho CEO có thể ghi "chưa làm, số đã khác" với mục vốn đã tắt sẵn; dòng báo chủ shop thì đúng.
- docs/25: các hook `PermissionRequest`, `Elicitation`, `Notification` chưa thử trên Claude Desktop thật.
