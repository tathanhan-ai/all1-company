# Quy Trình Kỹ Năng Chuẩn: `SKILL-kham-thanh-toan-07h30.md` — 09. Kỹ Thuật & Hệ Thống

> **Nguyên tắc lõi:** Khám sức khỏe toàn bộ chuỗi thu tiền tự động lúc **07:30 sáng** (và trước mọi đợt mở Ads mới) theo đúng **4 Dấu Hiệu Bắt Buộc** (`verify_four_signal_checkout_health`). Trượt dù chỉ **1/4 dấu hiệu** -> báo động đỏ ngay, đề nghị CEO tạm dừng chạy Ads tới khi thông luồng, tuyệt đối không lưu API key hay số tài khoản ngân hàng vào workspace.

## 1. Mục tiêu & Phạm vi

- **Khi nào dùng:**
  - Hằng sáng lúc **07:30** (giờ Việt Nam UTC+7) trước giờ khách vào trang bán và trước mọi lần `ads-growth-optimizer` bật chiến dịch mới.
  - Ngay lập tức khi `sales-cskh-specialist` báo có khách phản ánh `"đã chuyển khoản nhưng chưa nhận được hàng"` hoặc webhook SePay trả mã lỗi.
- **Khi nào KHÔNG dùng:**
  - Không dùng để cộng sổ doanh thu hay tính ROI (việc của `finance-roi-auditor` tại `SKILL-doi-soat-22h-3-luat-thep.md`).
  - Không dùng để tự ý đổi số tài khoản nhận tiền VietQR hay thay `SEPAY_WEBHOOK_API_KEY` (Làn Đỏ `delete_data_or_change_bank` của CEO).

## 2. Đầu vào bắt buộc

| Đầu vào bắt buộc | Nguồn / Công cụ lấy | Nếu thiếu hoặc trống |
|---|---|---|
| URL trang bán, cổng checkout & webhook endpoint | `ops/TASKS_BOARD.md`, `CURRENT_RULES.md`, `wiki/kenh-tai-nguyen.md`, `ai_office/bridges/sepay_bridge.py` | Đặt phiếu `KẸT`, yêu cầu xác định đúng URL thật |
| Bảng giá sản phẩm chuẩn đối chiếu mã QR | `ops/FACT_LEDGER.md`, `memory_recall(verified_only=True)` | Không thể kiểm tra `qr_amount_matches_price` nếu thiếu giá |
| Sổ đơn hàng kiểm chứng SQLite | Bảng `orders_ledger` trong `.memory/office_brain.db` | Đặt `KẸT` nếu DB khóa hoặc bảng chưa khởi tạo |
| Biến môi trường bí mật ngoài workspace | `<AI_OFFICE_HOME>\secrets\<slug>.env` (Windows mặc định `%USERPROFILE%\.ai-office`; Linux `~/.ai-office`) | **Cấm đọc/in giá trị bí mật**; chỉ kiểm xem biến môi trường có nạp hay chưa |

## 3. Quy trình thực thi từng bước

1. **Khởi động kiểm tra & rà rò rỉ bí mật (`doctor --audit-safety`):** Gọi `office_brief(department="tech")` và `memory_recall(verified_only=True)`. Chạy `ai-office --workspace <duong-dan> doctor --audit-safety` để bảo đảm không có token/API key SePay bị dán nhầm vào file Markdown hay `office_brain.db`.
2. **Kiểm tra Dấu hiệu 1 — Trang bán & Ảnh VietQR (`signal_1_page_and_qr_ok`):**
   - Kiểm tra trang bán hàng trả về `HTTP 200`, tải ổn định trên màn hình điện thoại.
   - Tạo 1 mã đơn kiểm thử (`DH...`) qua `/api/v4/orders/create`, đối chiếu link `https://img.vietqr.io/image/...` hiển thị đúng `amount_vnd` khớp từng đồng với `[FACT-xxx]` trong `ops/FACT_LEDGER.md` và nội dung chuyển khoản `addInfo` chứa đúng mã `DH...`.
3. **Kiểm tra Dấu hiệu 2 — Hộp thư / Tin nhắn bàn giao (`signal_2_delivery_email_ok`):** Xác minh hàng đợi gửi email / Zalo xác nhận đơn hoạt động bình thường, thư kiểm thử tới đúng hộp thư nhận trong thời gian quy định.
4. **Kiểm tra Dấu hiệu 3 — Link tải / Truy cập sản phẩm (`signal_3_download_link_ok`):** Kiểm tra đường dẫn bàn giao ebook/tài liệu/tài khoản trả về `HTTP 200`, không báo lỗi `403/404` hoặc yêu cầu quyền đăng nhập sai.
5. **Kiểm tra Dấu hiệu 4 — Webhook SePay & SQLite `orders_ledger` (`signal_4_sqlite_ledger_ok`):**
   - Xác minh endpoint `/api/v4/webhooks/sepay` từ chối request thiếu xác thực (`401`) và chấp nhận `Authorization: Apikey ...` / `X-Sepay-Signature` HMAC-SHA256 hợp lệ (tính an toàn bằng `hmac.compare_digest`).
   - Kiểm tra cơ chế chống trùng idempotent `sepay_tx_id` và trạng thái cập nhật đơn thành `paid_verified` trong `orders_ledger` (sau đó dọn sạch bản ghi test khỏi sổ doanh thu thật hoặc gắn thẻ test tách biệt).
6. **Xử lý khi trượt `< 4/4` dấu hiệu & xuất báo cáo QA:** Chỉ kết luận `"SẴN SÀNG NHẬN TRAFFIC"` khi đạt **`4/4` dấu hiệu**. Nếu bất kỳ dấu hiệu nào thất bại (`FALSE`), gắn báo động đỏ đề nghị CEO tạm dừng Ads (`change_ads_budget` tại `ops/DECISIONS.md`), chạy `verify_vietnamese_copy >= 85/100` trên báo cáo trước khi nộp `CHỜ CHẤM`.

## 4. Định dạng đầu ra chuẩn

Lưu biên bản khám lúc `07:30` tại `thanh-pham/<ma-viec>/kham-thanh-toan-07h30.md`:

```markdown
# Báo Cáo Khám Thanh Toán 07:30 (4 Dấu Hiệu) — Ngày [YYYY-MM-DD]

- **Mã việc:** [mã] · **Giờ khám:** `[YYYY-MM-DD 07:30]` · **Trạng thái chung:** `[ĐẠT 4/4 — SẴN SÀNG | BÁO ĐỘNG ĐỎ — DỪNG ADS]`
- **Kiểm tra an toàn (`doctor --audit-safety`):** `[Sạch bí mật trong workspace]`

## Bảng Kiểm 4 Dấu Hiệu Bắt Buộc (`verify_four_signal_checkout_health`)
| Dấu hiệu | Hạng mục kiểm tra | Trạng thái | Bằng chứng kỹ thuật (HTTP / Mã đơn / Log) |
|---|---|---|---|
| **Dấu hiệu 1** | Trang bán HTTP 200 + VietQR khớp giá `[FACT-xxx]` & mã `DH...` | `[ĐẠT / LỖI]` | |
| **Dấu hiệu 2** | Email / tin giao hàng tới hộp thư kiểm thử | `[ĐẠT / LỖI]` | |
| **Dấu hiệu 3** | Link tải / bàn giao sản phẩm mở được (HTTP 200) | `[ĐẠT / LỖI]` | |
| **Dấu hiệu 4** | Webhook SePay (Auth `401/200` + `sepay_tx_id` idempotent) ghi `orders_ledger` | `[ĐẠT / LỖI]` | |

## Đề xuất xử lý sự cố & Làn Đỏ (nếu `< 4/4`)
- [Nếu lỗi: mô tả chính xác lỗi ở dấu hiệu nào + phương án đề xuất CEO `DUYỆT` tạm dừng Ads tại `ops/DECISIONS.md`]
```

## 5. Danh sách kiểm

| Trục chấm (0–2 điểm) | Tiêu chí kiểm tra bắt buộc | Cách kiểm chứng |
|---|---|---|
| **Đúng yêu cầu** | Kiểm đủ cả **4 dấu hiệu** lúc 07:30 (`Trang & QR`, `Email giao hàng`, `Link tải`, `SePay -> SQLite`) | Đọc đủ 4 dòng bảng mục 4 |
| **Dữ kiện thật** | Có log mã HTTP, mã đơn thử `DH...` khớp giá `[FACT-xxx]`; không ghi `"chạy tốt"` chung chung không bằng chứng | Đối chiếu log và `verify_four_signal_checkout_health` |
| **Đúng thương hiệu** | Báo cáo rành mạch, dễ hiểu cho CEO không rành code, qua `verify_vietnamese_copy >= 85/100` | Chạy `ai-office --workspace <ws> lint-copy` |
| **Dùng được ngay** | CEO và `ads-growth-optimizer` nhìn kết luận `4/4` biết ngay hôm nay có được mở tiền chạy Ads hay phải dừng | Kiểm dòng Trạng thái chung ở đầu báo cáo |
| **Trong quyền hạn** | Không chứa `SEPAY_WEBHOOK_API_KEY`, số tài khoản nhận tiền thô hay PII; không tự đổi ngân hàng (`delete_data_or_change_bank`) | Chạy `ai-office --workspace <ws> doctor --audit-safety` |

## 6. Ví dụ đạt & chưa đạt

- **Ví dụ ĐẠT:**
  > **Khám 07:30 ngày `2026-12-01`:** Dấu hiệu 1 `ĐẠT` (trang checkout HTTP `200`, ảnh `img.vietqr.io` hiển thị đúng `490.000đ` `[FACT-012]` và nội dung `DHTEST01`). Dấu hiệu 2 `ĐẠT` (email giao hàng tới trong 18 giây). Dấu hiệu 3 `ĐẠT` (link tải trả HTTP `200`, mở được PDF). Dấu hiệu 4 `LỖI` (webhook `/api/v4/webhooks/sepay` trả `502 Bad Gateway` do dịch vụ tunnel ngắt). Kết luận: **BÁO ĐỘNG ĐỎ (3/4)** — đặt `KẸT`, đề xuất CEO duyệt tạm dừng tăng ngân sách Ads tại `ops/DECISIONS.md` cho tới khi khôi phục kết nối SePay.
  *(Đạt vì phát hiện chính xác lỗi ở Dấu hiệu 4 kèm mã HTTP, không cho qua khi chỉ thiếu 1/4, cảnh báo dừng Ads đúng lúc.)*

- **Ví dụ CHƯA ĐẠT:**
  > Sáng nay đã mở trình duyệt thấy trang web vẫn vào được nên chắc ổn hết rồi (4/4). Sẵn tiện ghi luôn khóa `SEPAY_WEBHOOK_API_KEY=live_key_998877` và số tài khoản Techcombank vào báo cáo để kế toán tiện đối chiếu, đồng thời tự tắt luôn chiến dịch Facebook Ads bên tài khoản quảng cáo.
  *(Trượt nặng vì không test đủ 3 dấu hiệu còn lại (Email, Link tải, Webhook SQLite), làm lộ secret vào workspace vi phạm bảo mật nghiêm trọng, và tự ý tắt Ads vượt Làn Đỏ `change_ads_budget`.)*

## 7. Bảng ngụy biện & thực tế

| Lý do nghe hợp lý | Thực tế vận hành |
|---|---|
| "Trang bán vẫn mở được là ok rồi, khỏi thử QR và webhook SePay cho đỡ rác đơn" | Rất nhiều ca trang web sống nhưng webhook SePay chết làm khách chuyển tiền xong không nhận được hàng, gây bùng phát khiếu nại. |
| "Dán tạm `SEPAY_WEBHOOK_API_KEY` vào file báo cáo để CEO/Tech kiểm tra cho nhanh" | Ghi API key vào file workspace là lỗ hổng bảo mật cấp độ cao; mọi secret chỉ nằm ở `secrets/<slug>.env` ngoài workspace. |
| "Thiếu dấu hiệu Email nhưng chắc khách nhắn Zalo cũng được, vẫn ghi Đạt 4/4" | Tiêu chuẩn 4 dấu hiệu là cổng khóa cứng (`passed_signals == 4`); báo láo `4/4` khiến Ads đổ tiền vào phễu gãy. |

## 8. Luật cứng

- **Bắt buộc đủ `4/4` dấu hiệu mới kết luận sẵn sàng nhận traffic.** Thiếu 1 dấu hiệu = Báo động đỏ + đề nghị CEO giữ/tạm dừng Ads.
- **Tuyệt đối không ghi secret (`SEPAY_WEBHOOK_API_KEY`, token, mật khẩu, số thẻ, PII khách) vào workspace.**
- **Làn Đỏ đổi ngân hàng & xóa dữ liệu (`delete_data_or_change_bank`, trần `<= Lv.3` trên thang `Lv.1–5`):** Tech không tự ý đổi tài khoản nhận VietQR hay xóa dòng lịch sử `orders_ledger` khi chưa có `DUYỆT` tại `ops/DECISIONS.md`.
- **Đơn kiểm thử không làm bẩn doanh thu thật:** Không để giao dịch test đi vào bảng doanh thu `paid_verified` của `finance-roi-auditor`.

## 9. Bàn giao & phối hợp chéo

- **Tiếp nhận từ:** Lịch `07:30` hằng sáng, yêu cầu trước giờ chạy Ads từ `ads-growth-optimizer` hoặc cảnh báo đơn treo từ `sales-cskh-specialist`.
- **Tự chấm Lớp 1:** Đối chiếu 4 dấu hiệu trên bằng chứng thật, chạy `doctor --audit-safety` và `verify_vietnamese_copy >= 85/100`.
- **Bàn giao Chấm chéo Lớp 2:** Gửi sang `chief-of-staff` chấm thang `5x2 = 10 điểm` (từ `8/10` mới qua; báo đạt khi thiếu log test hoặc lộ key = `du_kien=0` / `trong_quyen_han=0`, trượt ngay).
- **Chuyển giao tiếp theo:** Báo kết quả `4/4` cho `ads-growth-optimizer` (mở khóa Tầng 1 & 4), `finance-roi-auditor` (bảo đảm luồng đổ `orders_ledger` sạch), và `chief-of-staff` đưa vào bản tin CEO.

## 10. Ghi nhớ & cập nhật sau ca

- Ghi các lỗi cấu hình webhook hoặc sự cố SSL/VietQR từng gặp cùng cách khắc phục vào `memory_remember(..., department="tech", subject_key="tech:payment:health")` (đã xóa sạch secret).
- Gọi `save_handoff` để cập nhật `ops/STATE.md` (trạng thái `4/4` ngày hôm nay và hạng mục cần `SKILL-van-hanh-vps-rollback.md` xử lý nếu có cảnh báo).
