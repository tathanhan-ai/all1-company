# 31 · Sao lưu bộ nhớ AI lên GitHub cho từng khách (11/12/2026)

Mục đích: VPS của khách hỏng hoặc khách chuyển máy thì dựng lại được đúng công ty, AI nhớ như cũ. Bên cài đặt đọc được
bản sao lưu để cứu hộ và để phát triển sản phẩm. Khách đã đồng ý việc này trong thoả thuận cài đặt.

## Cách bố trí

- Mỗi doanh nghiệp một tài khoản GitHub **đứng tên doanh nghiệp** (email của khách), một kho **riêng tư**.
- Tài khoản GitHub của bên cài đặt được mời vào kho với quyền **Read**.
- Mã truy cập trên VPS là loại phân quyền chi tiết (fine-grained), chỉ ghi được vào đúng kho đó. Lộ mã thì chỉ lộ kho
  của chính khách đó.
- Khi khách ngừng dịch vụ, kho thuộc về khách.

Điều khoản GitHub chỉ cho mỗi người hay pháp nhân một tài khoản miễn phí: không tạo nhiều tài khoản đứng tên bên cài đặt.

## Bản sao lưu gồm gì

Mỗi đêm 03:00 (tác vụ `AI-Office-Backup-03h`, lệnh `ai-office backup-sync`) và mỗi lần bấm **Sao lưu lên GitHub ngay**:

- **Nhánh `main`** (tệp chữ, xem được lịch sử thay đổi): `company.json`, `CLAUDE.md`, `CURRENT_RULES.md`,
  `HUONG-DAN-NGUOI-VAN-HANH.md`, `wiki/`, `ops/`, `nhat-ky/` (30 ngày gần nhất), `.claude/agents/`, `.claude/skills/`,
  `tasks/`, `quyet-dinh/`, `de-xuat/`, `ban-giao/`, `dang-bai/`, `forms/`, `cau-hinh/`, `dau-vao/`, `campaigns/`,
  `thanh-pham/`; cộng phần trích từ bộ nhớ: `company-ledger/` (sổ đơn, vận hành) và `ai-learning/` (bài học đã làm mờ
  thông tin cá nhân).
- **Bản phát hành `latest-backup`**: gói `vps-migrate-<slug>-<giờ>.zip` có nguyên `.memory/office_brain.db` (toàn bộ bộ
  nhớ AI) cùng các tệp trên và khuôn gốc `luu-tru/khuon-goc/`. Gói làm mới mỗi lần; gói cũ chỉ xoá sau khi gói mới lên
  xong.

Không lên kho: ảnh, video, nhạc, phông chữ; tệp chữ lớn hơn 512 KB; mã bí mật (`.env`, khoá, token bị che trong tệp chữ);
`luu-tru/` ngoài khuôn gốc; `.claude/state/`. Thành phẩm video chỉ nằm trên VPS của khách.

## Thiết lập khi cài cho khách

1. Tạo tài khoản GitHub bằng email của doanh nghiệp (khách tự đặt mật khẩu và mã xác minh).
2. Tạo kho mới chế độ **Private**, ví dụ `bo-nho-ai`.
3. **Settings → Collaborators** của kho: mời tài khoản GitHub của bên cài đặt, quyền **Read**. Đăng nhập tài khoản bên
   cài đặt để nhận lời mời.
4. **Settings → Developer settings → Fine-grained tokens** của tài khoản khách: *Only select repositories* → đúng kho
   vừa tạo, quyền **Contents: Read and write**. Chọn thời hạn dài nhất được phép; trang web báo trước khi mã sắp hết hạn.
5. Trên web của văn phòng: **Cài đặt → thẻ Sao lưu** (hoặc bấm **Gắn kho sao lưu** trên dải nhắc ở đầu trang Tổng quan;
   dải này hiện tới khi gắn xong). Dán địa chỉ kho và mã, bấm **Kiểm tra kết nối**, **Lưu cài đặt**, rồi
   **Sao lưu lên GitHub ngay**. Người cài đặt tự dán mã; Claude không gõ hay đọc mã.
6. Mở kho trên GitHub, kiểm: nhánh `main` có `tasks/`, `wiki/`…; mục Releases có `latest-backup` với gói
   `vps-migrate-…zip`.
7. Kiểm Telegram của người cài đặt đã gắn (`installer_chat_ids`): người gác báo vào đó khi sao lưu hỏng.

## Khi sao lưu hỏng

Người gác (tác vụ `AI-Office-Gac`, 30 phút một lần) báo Telegram người cài đặt **một lần mỗi ngày** khi:

- lần đẩy gần nhất lỗi (`failed`), hoặc lỗi một phần (`partial_warning`, thường là gói đầy đủ chưa lên);
- quá 36 giờ chưa có bản mới, tức đã lỡ ít nhất một đêm.

Tin ghi tên công ty, lỗi và giờ bản đầy đủ gần nhất. Trang Tổng quan cũng hiện dải đỏ "Lần sao lưu GitHub gần nhất bị lỗi" cho tới
khi lần sau thành công. Cách chữa hay gặp: mã hết hạn hoặc bị thu hồi → tạo mã mới ở bước 4,
dán lại ở bước 5.

## Khôi phục bộ nhớ khi cài lại hoặc chuyển máy

Cần có: địa chỉ kho bộ nhớ và một mã Token GitHub đọc được kho đó (chủ kho tạo ở bước 4 phía trên; mã cũ còn hạn vẫn dùng
được). Token gõ ẩn, không dán vào đoạn chat nào.

1. Cài VanPhongAI như bình thường (`CAI-DAT-NHANH.cmd`), rồi nhấp đúp `KHOI-DONG-VAN-PHONG.cmd` và **đặt đúng tên công ty cũ**.
2. Câu "Công ty này đã từng sao lưu bộ nhớ lên GitHub ở lần cài trước chưa?": gõ `c`. Đã lỡ bỏ qua câu đó thì lúc nào cũng
   làm được: nhấp đúp **`KHOI-PHUC-BO-NHO.cmd`** trong thư mục cài.
3. Nhập địa chỉ kho, gõ Token. Cửa sổ hiện ngày sao lưu cuối, gói đầy đủ, số trang wiki, số phiếu. Đúng công ty thì gõ
   `KHOI PHUC`.
4. Script tự dừng dịch vụ, cất bản đang có vào `luu-tru/truoc-khoi-phuc-<giờ>/`, nạp bộ nhớ cũ, nâng luật và skill cũ lên
   bản đang cài, bật lại dịch vụ. Máy đang có sẵn đoạn chat thì địa chỉ của chúng được giữ.
5. Mở đoạn chat CEO, gõ `/truc-ban`, rồi nhắn "Mở đội ngay" nếu đội chưa mở. Đoạn chat Claude Desktop của máy cũ không
   chuyển sang được; CEO không phỏng vấn lại các chủ đề đã duyệt.
6. Nhập lại những thứ không nằm trong bản sao lưu: bot Telegram, mở web từ xa, mã Google, kết nối quảng cáo, ảnh và video.
7. Mở trang Lịch, xem bài còn hẹn từ trước; bài nào không đăng nữa thì bỏ.

Chỉ muốn xem kho có gì: `deploy\windows-vps\khoi-phuc-bo-nho.ps1 -ChiXem`.

**Chốt chống mất bản cũ (từ 5.3.62).** Máy chưa từng sao lưu lên kho mà kho đã có bộ nhớ thì mọi lần sao lưu (03:00, nút trên
web) dừng với trạng thái `can_khoi_phuc`, không đổi gì trên GitHub. Trước bản này, lần sao lưu đầu sau khi cài lại sẽ thay
nhánh `main` bằng công ty trống và xoá gói `vps-migrate-*` cũ. Thật sự muốn bỏ bản cũ: `ai-office backup-sync --ghi-de-ban-cu`.
