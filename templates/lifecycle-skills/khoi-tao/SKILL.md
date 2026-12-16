---
name: khoi-tao
description: "Dùng khi chủ doanh nghiệp muốn khởi tạo một workspace công ty AI độc lập trong VanPhongAI v5 cho thương hiệu mới hoặc tiếp tục quy trình dựng còn dang dở (phỏng vấn 6 lượt, duyệt đội hình 6 lõi + module, dựng workspace và chụp bản gốc khuôn mẫu)."
---

# Khởi tạo công ty AI (`/khoi-tao`)

Skill vòng đời này dẫn 3 bước đầu trong 10 bước triển khai doanh nghiệp trên **VanPhongAI v5**: khảo sát thương hiệu, thiết kế đội hình theo 6 mẫu ngành, và dựng workspace độc lập bằng `ai-office init-company`. Xong 3 bước, thư mục công ty trở thành workspace cô lập hoàn toàn khỏi Engine và phiên mở trong thư mục đó là CEO AI.

Thư mục khuôn mẫu của Engine: `<ENGINE_ROOT>/templates`. Thứ tự dò `<ENGINE_ROOT>`:
1. Biến plugin `${CLAUDE_PLUGIN_ROOT}` (khi gọi qua Plugin nội bộ `/vanphong-ai:khoi-tao`).
2. Biến môi trường `AI_OFFICE_ENGINE_ROOT` (do `CAI-DAT-NHANH.cmd` / `cai-dat.ps1` / `cai-dat.sh` ghi sẵn).
3. Thư mục gốc suy ngược từ thư mục chứa skill này (`<thư-mục-skill>/../../..`).

Trước khi bắt đầu, kiểm tra đọc được `<ENGINE_ROOT>/templates/LUAT-CHUNG.md`. Không đọc được thì dừng và báo chủ đường dẫn đã thử.

## Trước khi bắt đầu

Kiểm tra thư mục workspace dự kiến theo đúng thứ tự:

| Thấy gì | Làm gì |
|---|---|
| Có `ops/tien-do-trien-khai.md`, và bước 1, 2 hoặc 3 chưa `XONG` | Đây là lần chạy tiếp. Nhảy tới bước đầu tiên chưa `XONG`. Không ghi đè dữ liệu đã có |
| Có `ops/tien-do-trien-khai.md`, và cả 3 bước đầu đã `XONG` | Dừng. Báo chủ: văn phòng đã dựng xong, các bước 4–10 do CEO dẫn; nhắn `Bắt đầu bước 4` trong phiên CEO |
| Là thư mục gốc ổ đĩa, thư mục Engine `VanPhongAI`, Desktop, Documents hoặc Downloads | Dừng. Yêu cầu chủ chọn một thư mục riêng biệt cho thương hiệu ngoài thư mục Engine |
| Đã có `CLAUDE.md` hoặc `.claude/agents/` mà không có `company.json` và `ops/tien-do-trien-khai.md` | Dừng. Thư mục này đang dùng cho dự án khác; yêu cầu chủ chọn thư mục trống |
| Có tệp khác không thuộc các trường hợp trên | Liệt kê tối đa 5 tệp, hỏi chủ bằng biểu mẫu: `Dùng thư mục này`, `Chọn thư mục khác` (Đề xuất). Chủ đồng ý mới làm tiếp |
| Trống | Làm tiếp |

Sau đó báo chủ trong 4 dòng: sẽ thực hiện 3 bước (khảo sát → thiết kế đội → dựng workspace), mất khoảng 30–40 phút, chủ trả lời 6 lượt câu hỏi (mỗi lượt tối đa 3 câu) và duyệt 2 lần, có thể dừng giữa chừng và tiếp tục lại bất cứ lúc nào.

Mọi câu hỏi và lần duyệt trong skill này hỏi bằng công cụ hỏi có lựa chọn của app (`AskUserQuestion`) nếu phiên có: mỗi lần tối đa 4 câu, mỗi câu 2 đến 4 lựa chọn, phương án đề xuất đứng đầu, app tự thêm ô "Khác". Không gửi dãy câu hỏi dài bằng chữ. Không có công cụ đó thì hỏi từng câu, lựa chọn đánh số.

## Bước 0: Khởi tạo khung workspace độc lập

Trước khi dựng khung, kiểm tra xem lệnh `ai-office` CLI (hoặc môi trường Python bền vững tại `%USERPROFILE%\.ai-office\venv` trên Windows / `~/.ai-office/venv` trên macOS/Linux) đã sẵn sàng trên máy chưa.

- **Nếu máy CHƯA có `ai-office` CLI hoặc `%USERPROFILE%\.ai-office\venv`**, dừng lại và hỏi chủ **ĐÚNG MỘT LẦN** chọn 1 trong 2 phương án:
  1. **Đầy đủ (Khuyên dùng):** Chạy `<ENGINE_ROOT>\CAI-DAT-NHANH.cmd` (hoặc `<ENGINE_ROOT>\deploy\windows-vps\cai-dat.ps1 -Muc 1 -DangKyPlugin` trên Windows; trên macOS/Linux chạy `AI_OFFICE_DANG_KY_PLUGIN=1 bash "<ENGINE_ROOT>/deploy/windows-vps/cai-dat.sh" 1`) để tự kiểm/cài Node.js LTS >= 20 nếu thiếu, dựng Python SQLite/MCP + Pixel Office 2D/3D bền vững ở `%USERPROFILE%\.ai-office` (hoặc `~/.ai-office`), sau đó chạy `ai-office init-company` ngay bên dưới (chế độ `-Muc 0` cũng tự cài Node.js LTS nếu máy chưa có `npm`).
  2. **Nhẹ tức thì (Thuần Markdown, chưa cần cài Python/Node ngay):** Chép thẳng từ `<ENGINE_ROOT>/templates/` vào thư mục workspace: `CLAUDE.md` (từ `LUAT-CHUNG.md`), đủ 13 trang `wiki/*.md`, 11 `forms/*.md`, các sổ `ops/` & `campaigns/`, 6 hồ sơ vai lõi `.claude/agents/*.md` (`ceo`, `leader`, `nghien-cuu`, `content`, `media`, `social`), 40 core + 7 lifecycle skills vào `.claude/skills/`, đồng thời chụp bản gốc vào `luu-tru/khuon-goc/`. Ghi rõ trong `ops/phien-ban.md` là chế độ thuần Markdown và nhắc chủ có thể bổ sung bộ nhớ SQLite/MCP + Văn phòng 2D/3D bất kỳ lúc nào bằng `/vanphong-ai:cai-dat`.

- **Khi máy ĐÃ có `ai-office` CLI (hoặc sau khi chủ chọn phương án 1 Đầy đủ):** Chạy lệnh CLI chuẩn của VanPhongAI để tạo workspace cô lập, đăng ký vào sổ host (`%USERPROFILE%\.ai-office\workspaces.json` trên Windows hoặc `~/.ai-office/workspaces.json` trên Linux/macOS), khởi tạo SQLite `.memory/office_brain.db`, bảng 10 bước `onboarding_steps` và chép khuôn mẫu lõi kèm bản gốc `luu-tru/khuon-goc/`:

```powershell
ai-office init-company --slug <ma-cong-ty> --name "<Tên Thương Hiệu>" --path "<Đường-dẫn-workspace>" --industry <mau-nganh> --preset modular_v5
```

- `<mau-nganh>` chọn từ 6 mẫu trong `templates/mau-doanh-nghiep/`: `an-uong`, `ban-hang-online`, `b2b-dich-vu`, `dich-vu-dia-phuong`, `giao-duc-chuyen-gia`, `phan-mem-ung-dung`.
- **Bảo mật bí mật ngoài workspace:** Lệnh tự tạo tệp bí mật riêng nằm **tuyệt đối ngoài thư mục workspace** tại `%USERPROFILE%\.ai-office\secrets\<slug>.env` (Windows) hoặc `~/.ai-office/secrets/<slug>.env` (POSIX). Tuyệt đối không đặt `.env`, mật khẩu, token hay API key bên trong thư mục workspace.
- Tạo hoặc đồng bộ `ops/tien-do-trien-khai.md` theo 10 bước chuẩn.

**Xong khi:** `CLAUDE.md`, `ops/so-phien.md`, `ops/tien-do-trien-khai.md`, 6 hồ sơ vai lõi `.claude/agents/*.md`, 13 trang `wiki/*.md` (trạng thái `CHƯA DUYỆT`) và `luu-tru/khuon-goc/` đã tồn tại đầy đủ (và ở chế độ Đầy đủ có thêm `company.json`, `CURRENT_RULES.md`, `.mcp.json`, `.claude/settings.json` và `.memory/office_brain.db`).

## Bước 1: Khảo sát thương hiệu (6 lượt)

1. Đọc `.claude/skills/phong-van-thuong-hieu/SKILL.md` (hoặc `<ENGINE_ROOT>/templates/skills/phong-van-thuong-hieu/SKILL.md`).
2. Phỏng vấn chủ doanh nghiệp tối đa 6 lượt, mỗi lượt tối đa 3 câu hỏi rõ ràng, không đoán thay dữ kiện còn thiếu (để `chưa có dữ liệu`).
3. Ghi bản thảo `wiki/ho-so-doanh-nghiep.md` (UTF-8 NFC, LF) và trình chủ đọc duyệt.
4. Chủ duyệt bằng nút Duyệt trên trang wiki ở web (chủ không gõ được lời duyệt trang này nếu chưa có phiếu). Bạn không tự đổi `ĐÃ DUYỆT` và không tự gọi `approve_wiki_page`; hệ thống chuyển trang sang `ĐÃ DUYỆT`, nâng lên `VERIFIED` khi chủ bấm. Thấy thông báo web "Trang wiki … đã được chủ DUYỆT" thì đi tiếp.
5. Cập nhật `ops/tien-do-trien-khai.md`: đặt bước 1 là `XONG`, ghi ngày.

**Xong khi:** `wiki/ho-so-doanh-nghiep.md` có dòng `Trạng thái: ĐÃ DUYỆT` do hệ thống ghi sau khi chủ bấm Duyệt.

## Bước 2: Thiết kế đội hình lõi + module

1. Đọc `.claude/skills/de-xuat-doi-hinh/SKILL.md` và đối chiếu mẫu ngành phù hợp trong `<ENGINE_ROOT>/templates/mau-doanh-nghiep/`.
2. Đề xuất đội hình khởi đầu gồm **6 vai lõi** (`ceo`, `leader`, `nghien-cuu`, `content`, `media`, `social`), danh sách vai module `DỰ KIẾN` theo giai đoạn và bộ não (`opus` / `sonnet` / `haiku`) phù hợp gói Claude của chủ.
3. Trình chủ duyệt đội hình và ghi rõ vào `ops/bots.md` cùng gói Claude đang dùng.
4. Cập nhật `ops/tien-do-trien-khai.md`: đặt bước 2 là `XONG`, ghi ngày.

**Xong khi:** chủ xác nhận duyệt đội hình và `ops/bots.md` phản ánh đúng vai đang `BẬT`, vai `DỰ KIẾN` và mô hình cho từng vai.

## Bước 3: Hoàn tất cấu hình văn phòng & kiểm tra đầu vào

1. Nếu chủ đổi bậc mô hình cho vai lõi so với mặc định, ghi nhận quyết định và cập nhật dòng `model:` trong `.claude/agents/<slug>.md` (cùng `ops/phien-ban.md` mục `Thương hiệu đã tự sửa` để `/nang-cap` bảo toàn).
2. Chỉ giữ 6 vai lõi ở bước dựng ban đầu; mọi vai module bật dần từng vai sau bước 7 bằng `/them-nhan-su` (`ai-office enable-role <slug>`).
3. Khởi tạo `ops/phien-ban.md` ghi phiên bản Engine hiện tại (`5.0.0`), ngày dựng, và đường dẫn bản gốc `luu-tru/khuon-goc/`.
4. Kiểm lại danh mục bắt buộc:

| Hạng mục | Yêu cầu đạt |
|---|---|
| `CLAUDE.md` & `CURRENT_RULES.md` | Có đủ ở thư mục gốc workspace |
| `company.json`, `.mcp.json`, `.claude/settings.json` | Hợp lệ, trỏ đúng `AI_OFFICE_ROOT` và hook `office_hook.py` |
| `.claude/agents/` | Đủ 6 hồ sơ vai lõi (`ceo`, `leader`, `nghien-cuu`, `content`, `media`, `social`) |
| `.claude/skills/` | Đủ bộ skill lõi, chưa cài thừa skill của vai module đang `TẮT` |
| `wiki/` | Đủ 13 trang chuẩn (`ho-so-doanh-nghiep.md` đã `ĐÃ DUYỆT`) |
| `luu-tru/khuon-goc/` | Có bản gốc `CLAUDE.md`, `.claude/agents/`, `.claude/skills/`, `ops/kho-skill-ngoai.md` |
| Bí mật ngoài workspace | Không có `.env` sống trong workspace; tệp `secrets/<slug>.env` nằm ngoài workspace |

5. Chạy `ai-office --workspace "<Đường-dẫn-workspace>" doctor --audit-safety` để xác nhận sức khỏe hệ thống và kiểm toán an toàn sạch.
6. Cập nhật `ops/tien-do-trien-khai.md`: đặt bước 3 là `XONG`, ghi ngày.
7. Báo chủ đúng 3 ý, nhắc đoạn chat theo dạng `＠[tên]`:
   - Workspace công ty đã dựng xong tại `<Đường-dẫn-workspace>` với 6 vai lõi nào.
   - Nếu đang chạy trên Claude Desktop, thực hiện phần A của `.claude/skills/mo-doan-chat/SKILL.md` để mở sẵn đoạn chat `CEO`, các phòng, thành viên và cả vai chưa bật (`CHỜ GỌI`), phòng ngang hàng ＠[CEO], thành viên nằm trong phòng (ghi đúng `local_...` vào `ops/so-phien.md`).
   - Phiên dựng này có thể lưu trữ; mở phiên `＠[CEO]` trong workspace và nhắn `Bắt đầu bước 4` để nạp và duyệt 5 trang bộ não nền.

**Xong khi:** bảng kiểm mục 4 đạt 100%, `ai-office doctor --audit-safety` sạch, và bước 3 trong `ops/tien-do-trien-khai.md` đã ghi `XONG`.

## Luật cứng

- Tuyệt đối không khởi tạo workspace đè lên thư mục Engine `VanPhongAI` và không ghi đè tệp đã tồn tại của thương hiệu.
- Không bỏ qua hai lần duyệt bắt buộc của chủ ở Bước 1 (`wiki/ho-so-doanh-nghiep.md`) và Bước 2 (đội hình + mô hình).
- Không giao việc chuyên môn cho nhân sự trong phiên khởi tạo.
- Tuyệt đối không lưu mật khẩu, API key, cookie, OTP hay thông tin thanh toán vào bất kỳ tệp nào trong workspace; mọi bí mật đi vào `secrets/<slug>.env` bên ngoài workspace.
- Mọi tệp Markdown ghi xuống đĩa phải chuẩn UTF-8 (không BOM), xuống dòng LF và chuẩn hóa Unicode **NFC**.

## Dừng giữa chừng

Khi chủ cần dừng giữa chừng, ghi rõ vào mục `Ghi chú giữa chừng` của `ops/tien-do-trien-khai.md`: đang ở bước nào, lượt phỏng vấn nào, và còn thiếu hạng mục gì. Lần sau chủ gõ lại `/khoi-tao` trong cùng workspace sẽ tự động làm tiếp từ đúng điểm dừng.
