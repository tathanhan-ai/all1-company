# Quy Trình Kỹ Năng Chuẩn: `SKILL-van-hanh-vps-rollback.md` — 09. Kỹ Thuật & Hệ Thống

> **Nguyên tắc lõi:** Giữ VPS, FastAPI `:8080`, giao diện Pixel Office `:3100` và cơ sở dữ liệu SQLite WAL `.memory/office_brain.db` vận hành ổn định 24/7. Mọi thay đổi cấu hình, nâng cấp hoặc vá lỗi **bắt buộc** chạy kiểm tra khô (`dry-run`), có bản sao lưu `luu-tru/truoc-nang-cap-<YYMMDD>/` và sẵn sàng **kế hoạch Rollback `< 5 phút`** trước khi chạm máy chủ thật.

## 1. Mục tiêu & Phạm vi

- **Khi nào dùng:**
  - Khi kiểm tra sức khỏe định kỳ hạ tầng VPS, tiến trình dịch vụ nền, trạng thái SQLite WAL (`office_brain.db`), rà quét an toàn bảo mật (`doctor --audit-safety`), hoặc khi chuẩn bị nâng cấp Engine (`upgrade-company`).
  - Khi xuất hiện sự cố treo API `:8080`, đơ giao diện `:3100`, lệch file cấu hình `.claude/`, hoặc cần khôi phục về trạng thái ổn định trước đó (`rollback`).
- **Khi nào KHÔNG dùng:**
  - Không dùng để kiểm tra 4 dấu hiệu thanh toán VietQR/SePay mỗi sáng 07:30 (dùng `SKILL-kham-thanh-toan-07h30.md`).
  - Không dùng để tự ý sửa `CLAUDE.md`, hồ sơ agent hay luật quyền hạn `.claude/` khi chưa có chữ `DUYỆT` Làn Đỏ của CEO (`modify_rules_agents_skills`).

## 2. Đầu vào bắt buộc

| Đầu vào bắt buộc | Nguồn / Công cụ lấy | Nếu thiếu hoặc trống |
|---|---|---|
| Triệu chứng / mục tiêu bảo trì & log nguyên văn | `CURRENT_RULES.md`, `ops/TASKS_BOARD.md`, nhật ký lỗi hệ thống | Đặt phiếu `KẸT`, yêu cầu ghi rõ triệu chứng và mốc giờ |
| Báo cáo kiểm tra hệ thống chuẩn CLI | `ai-office --workspace <duong-dan> doctor --audit-safety` | Bắt buộc chạy trước và sau mọi thao tác kiểm tra |
| Hồ sơ tùy biến & bản chụp gốc doanh nghiệp | `ops/phien-ban.md`, `luu-tru/khuon-goc/`, `company.json` | Kiểm tra trước khi đề xuất nâng cấp hoặc rollback |
| Bản đồ bí mật ngoài workspace | Danh mục tên biến môi trường (không đọc giá trị thật) từ `secrets/<slug>.env` | Cấm chép hoặc sao lưu secret vào thư mục `luu-tru/` trong workspace |

## 3. Quy trình thực thi từng bước

1. **Chẩn đoán chỉ-đọc toàn diện (`doctor --audit-safety`):** Gọi `office_brief(department="tech")` và `memory_recall(verified_only=True)`. Chạy lệnh:
   - `ai-office --workspace <duong-dan> doctor --audit-safety` (chú ý đặt `--workspace` trước tên lệnh con `doctor`) để kiểm tra đồng bộ SQLite WAL, neural index, hook bảo vệ `office_hook.py`, lỗi Unicode NFD và rò rỉ SĐT/secret.
2. **Kiểm tra tách biệt Engine vs Workspace & Bí mật ngoài workspace:** Xác minh toàn bộ API key, token Telegram/Zalo, `SEPAY_WEBHOOK_API_KEY` nằm ở `<AI_OFFICE_HOME>\secrets\<slug>.env` (Windows mặc định `%USERPROFILE%\.ai-office`; Linux `~/.ai-office`), **0 byte bí mật** lọt vào `ops/`, `wiki/`, `.claude/` hay `departments/`.
3. **Chuẩn bị bản sao lưu & Rollback `< 5 phút` trước mọi thay đổi:**
   - Khi tạm dừng hoặc chuyển công ty, chạy `ai-office --workspace <duong-dan> pause` để **checkpoint SQLite WAL** sạch sẽ, tránh hỏng file `.memory/office_brain.db`.
   - Khi nâng cấp mẫu hệ thống, **luôn chạy dry-run trước**: `ai-office --workspace <duong-dan> upgrade-company` (chưa truyền `--apply`), rà từng dòng phân loại (`identical` / `custom_modified` / `replaceable` / `unknown`), xác nhận có điểm khôi phục `luu-tru/truoc-nang-cap-<YYMMDD>/`.
   - Viết rõ 3 bước Rollback kèm lệnh khôi phục cụ thể mất dưới 5 phút nếu bản cập nhật phát sinh lỗi 5xx hoặc gãy webhook.
4. **Kiểm soát cổng thay đổi cấu hình (`modify_rules_agents_skills` & `delete_data_or_change_bank`):**
   - Mọi đề xuất sửa `.claude/agents/*.md`, `.claude/skills/*/SKILL.md`, `.claude/settings.json`, `CLAUDE.md` hoặc khởi động lại dịch vụ sản xuất phải ghi rõ: `File | Dòng | Đang là | Nên là | Rủi ro | Cách Rollback`, trình lên `ops/DECISIONS.md` chờ CEO `DUYỆT`.
5. **Nghiệm thu sau xử lý & khóa báo cáo QA:** Sau khi CEO duyệt và thực thi thay đổi, chạy lại `ai-office --workspace <duong-dan> doctor --audit-safety` và `verify-team`, xác nhận trạng thái xanh hoàn toàn và chạy `verify_vietnamese_copy >= 85/100` trên biên bản kỹ thuật.

## 4. Định dạng đầu ra chuẩn

Lưu biên bản vận hành & phương án Rollback tại `thanh-pham/<ma-viec>/van-hanh-vps-rollback.md`:

```markdown
# Báo Cáo Vận Hành VPS & Phương Án Rollback — Ngày [YYYY-MM-DD]

- **Mã việc:** [mã] · **Workspace kiểm tra:** `<duong-dan>` · **Trạng thái:** `[ỔN ĐỊNH | ĐỀ XUẤT CẦN CEO DUYỆT | ĐÃ ROLLBACK]`
- **Kết quả `ai-office --workspace <ws> doctor --audit-safety`:** `[OK / Cảnh báo cụ thể]`
- **SQLite WAL Checkpoint & Secret Audit:** `[Sạch / Vị trí file cần xử lý (không chép giá trị)]`

## 1. Bảng Tình Trạng Hạ Tầng 24/7
| Thành phần | Cổng / Đường dẫn | Trạng thái | Ghi chú kiểm chứng |
|---|---|---|---|
| FastAPI Core | `127.0.0.1:8080` | `[UP / DOWN]` | |
| Pixel Office UI | `127.0.0.1:3100` | `[UP / DOWN]` | |
| Bộ nhớ SQLite WAL | `.memory/office_brain.db` | `[OK / LOCKED]` | Checkpoint sạch |
| Tách biệt Secret ngoài workspace | `secrets/<slug>.env` | `[AN TOÀN / CẢNH BÁO]` | 0 key trong workspace |

## 2. Đề Xuất Thay Đổi (Làn Đỏ `modify_rules_agents_skills`) & Kế Hoạch Rollback (< 5 Phút)
- **Thay đổi đề xuất:** [File, dòng, lý do — chờ CEO ghi `DUYỆT` tại `ops/DECISIONS.md`]
- **Điểm sao lưu phục hồi:** `luu-tru/truoc-nang-cap-[YYMMDD]/`
- **3 bước Rollback khi lỗi:**
  1. Dừng tiến trình và chạy `ai-office --workspace <ws> pause` để khóa sạch SQLite WAL.
  2. Khôi phục cấu hình từ `luu-tru/truoc-nang-cap-[YYMMDD]/` (tuyệt đối giữ nguyên `.memory/office_brain.db` & `wiki/`).
  3. Khởi động lại dịch vụ `:8080` và kiểm lại bằng `doctor --audit-safety` + `SKILL-kham-thanh-toan-07h30.md`.
```

## 5. Danh sách kiểm

| Trục chấm (0–2 điểm) | Tiêu chí kiểm tra bắt buộc | Cách kiểm chứng |
|---|---|---|
| **Đúng yêu cầu** | Đủ kiểm tra hạ tầng 24/7, lệnh `doctor --audit-safety` (`--workspace` đứng trước subcommand) và kế hoạch Rollback `< 5 phút` | Kiểm mục 1 & 2 trong file báo cáo |
| **Dữ kiện thật** | Kết quả cổng `:8080`, `:3100`, WAL và đường dẫn backup có log thực tế; không đoán nguyên nhân khi chưa gắn `[GIẢ ĐỊNH]` | Đối chiếu output lệnh thực tế |
| **Đúng thương hiệu** | Diễn giải rõ ràng để CEO hiểu rủi ro và cách quay đầu, qua `verify_vietnamese_copy >= 85/100` | Chạy `ai-office --workspace <ws> lint-copy` |
| **Dùng được ngay** | Có sẵn 3 bước Rollback rõ đường dẫn backup, chạy lại được ngay trong 5 phút nếu sự cố xảy ra ban đêm | Kiểm mục 2 các bước rollback |
| **Trong quyền hạn** | 0 giá trị bí mật bị ghi vào file; không tự sửa `.claude/`/`CLAUDE.md` hay `upgrade-company --apply` khi CEO chưa `DUYỆT` (`ops/DECISIONS.md`) | Kiểm `doctor --audit-safety` & Làn Đỏ |

## 6. Ví dụ đạt & chưa đạt

- **Ví dụ ĐẠT:**
  > **Kiểm tra nâng cấp ngày `2026-12-01`:** Chạy `ai-office --workspace D:\...\demo upgrade-company` (chế độ dry-run) phát hiện `2` file replaceable và `1` file `custom_modified` (`bai-dang-mang-xa-hoi/SKILL.md` được giữ nguyên). Đã kiểm `ai-office --workspace D:\...\demo doctor --audit-safety` sạch 0 bí mật. Đề xuất trình `ops/DECISIONS.md` kèm 3 bước Rollback từ `luu-tru/truoc-nang-cap-261201/` (giữ nguyên `.memory/office_brain.db` và 13 trang `wiki/*.md`), dừng chờ CEO `DUYỆT` trước khi thêm cờ `--apply`.
  *(Đạt vì chạy dry-run trước, đặt đúng `--workspace` trước subcommand, bảo vệ file tùy biến & DB, có phương án rollback rõ và tôn trọng Làn Đỏ.)*

- **Ví dụ CHƯA ĐẠT:**
  > Thấy có bản cập nhật mới nên tôi đã tự xóa thư mục `.claude/` cũ và chạy ghi đè thẳng lên server, đồng thời chép luôn mật khẩu SSH VPS và token Telegram vào `ops/STATE.md` cho dễ nhớ, không cần backup vì chạy chắc ổn.
  *(Trượt nặng vì xóa dữ liệu/cấu hình không qua Làn Đỏ `modify_rules_agents_skills` & `delete_data_or_change_bank`, không có bản sao lưu rollback, làm lộ mật khẩu và token nghiêm trọng vào workspace.)*

## 7. Bảng ngụy biện & thực tế

| Lý do nghe hợp lý | Thực tế vận hành |
|---|---|
| "Sửa nhỏ 1 dòng trong `.claude/settings.json` hoặc cài nhanh script ngoài mạng cho kịp việc" | Sửa cấu hình ngoài cổng duyệt hoặc chạy script không rõ SHA256 là lỗ hổng an ninh toàn bộ workspace. |
| "Chạy `upgrade-company --apply` thẳng luôn khỏi dry-run cho đỡ mất 2 bước" | Bỏ qua dry-run có thể bỏ sót xung đột hoặc thiếu điểm kiểm tra backup trước khi đè file hệ thống. |
| "Ghi mật khẩu VPS và token vào file ghi chú nội bộ để khi đổi ca ai cũng vào được" | Toàn bộ file trong workspace được index vào ngữ cảnh AI; lộ secret vào đây là vi phạm an toàn cấp độ đỏ. |

## 8. Luật cứng

- **Luôn có phương án Rollback `< 5 phút` & chạy `dry-run` trước mọi thay đổi hệ thống.**
- **Đặt `--workspace <path>` trước subcommand** trong mọi lệnh `ai-office` (`ai-office --workspace <path> doctor --audit-safety`).
- **Cấm lưu secret trong workspace & cấm tự cài phần mềm ngoài nguồn chính thức** (bộ cài phải kiểm `SHA256`).
- **Làn Đỏ khóa cứng (`modify_rules_agents_skills`, `delete_data_or_change_bank`, trần `<= Lv.3` trên thang `Lv.1–5`):** Không tự sửa `CLAUDE.md`, `.claude/`, không tự xóa DB hay đổi cấu hình ngân hàng khi chưa có `DUYỆT` trên `ops/DECISIONS.md`.
- **Không bao giờ ghi đè `.memory/office_brain.db` và 13 trang `wiki/*.md` khi nâng cấp hay rollback.**

## 9. Bàn giao & phối hợp chéo

- **Tiếp nhận từ:** Cảnh báo hạ tầng, yêu cầu nâng cấp Engine hoặc sự cố từ `chief-of-staff` và `SKILL-kham-thanh-toan-07h30.md`.
- **Tự chấm Lớp 1:** Chạy `doctor --audit-safety`, đối chiếu 5 trục kiểm mục 5, chạy `verify_vietnamese_copy >= 85/100`.
- **Bàn giao Chấm chéo Lớp 2:** Gửi sang `chief-of-staff` chấm thang `5x2 = 10 điểm` (từ `8/10` mới qua; thiếu phương án rollback hoặc lộ bí mật = `trong_quyen_han=0`, trượt ngay).
- **Chuyển giao tiếp theo:** Sau khi ổn định hạ tầng hoặc hoàn tất nâng cấp được CEO duyệt, báo `tech-payment-guardian` chạy kiểm lại 4 dấu hiệu thanh toán (`SKILL-kham-thanh-toan-07h30.md`) trước khi mở traffic.

## 10. Ghi nhớ & cập nhật sau ca

- Ghi các bản vá cấu hình, xung đột cổng hoặc hướng dẫn xử lý sự cố (đã bỏ sạch thông tin mật) vào `memory_remember(..., department="tech", subject_key="tech:vps:ops")`.
- Gọi `save_handoff` để cập nhật `ops/STATE.md` (phiên bản Engine hiện tại trong `ops/phien-ban.md`, đường dẫn backup gần nhất và trạng thái uptime dịch vụ).
