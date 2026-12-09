# Quy Trình Kỹ Năng Chuẩn: `SKILL-phong-van-khoi-tao.md` — 01. Trợ Lý Điều Hành

> **Nguyên tắc lõi:** Hỏi trước, dựng đội sau. Hồ sơ doanh nghiệp `wiki/ho-so-doanh-nghiep.md` và `CURRENT_RULES.md` chưa được CEO/chủ phê duyệt thì toàn bộ 8 phòng ban không nhận việc chuyên môn.

## 1. Mục tiêu & Phạm vi

- **Khi nào dùng:**
  - Khi mới khởi tạo workspace doanh nghiệp (`ai-office --workspace <duong-dan> init-company`), `wiki/ho-so-doanh-nghiep.md` còn trạng thái `CHƯA DUYỆT`, hoặc `CURRENT_RULES.md` vẫn còn các ô mẫu `[Điền ...]`.
  - Khi quá 90 ngày chưa rà soát lại định vị, hoặc chủ doanh nghiệp thông báo thay đổi lớn về dòng sản phẩm, giá niêm yết hay kênh bán chủ lực.
- **Khi nào KHÔNG dùng:**
  - Không dùng để điều phối mục tiêu chạy hằng ngày (dùng `SKILL-dieu-phoi-6-dong.md`) hay lập báo cáo tối (dùng `SKILL-tong-ket-21h.md`).
  - Không dùng để tự điền dữ kiện thị trường hay phân tích đối thủ chuyên sâu (mở phiếu cho `market-researcher` sau khi hồ sơ gốc được duyệt).

## 2. Đầu vào bắt buộc

| Đầu vào bắt buộc | Nguồn / Công cụ lấy | Nếu thiếu hoặc trống |
|---|---|---|
| Bộ khung khảo sát 6 lượt (18 câu) | `templates/forms/khao-sat-thuong-hieu.md` hoặc `forms/khao-sat-thuong-hieu.md` | Dừng, báo thiếu mẫu khảo sát |
| Hồ sơ & quy tắc hiện có (nếu đang cập nhật) | `CURRENT_RULES.md`, `ops/TASKS_BOARD.md`, `wiki/ho-so-doanh-nghiep.md` | Đọc trước để không hỏi trùng câu chủ đã trả lời |
| Tài liệu chủ gửi (PDF bảng giá, link web, brochure) | `dau-vao/` hoặc link trong phiên chat | Lọc văn bản web qua `sanitize_web_content` trước khi trích |
| Kho sự thật đã xác thực hiện hành | `memory_recall(verified_only=True)` trong `.memory/office_brain.db` | Khởi tạo sạch sau khi chủ xác nhận |

## 3. Quy trình thực thi từng bước

1. **Đọc trước tài liệu sẵn có:** Gọi `office_brief(department="executive")`, đọc mọi file chủ đã đưa vào `dau-vao/` và ghi sẵn những ô đã rõ câu trả lời (tên thương hiệu, sản phẩm, giá niêm yết, kênh đang chạy) để tránh hỏi lặp.
2. **Mở buổi phỏng vấn đúng nhịp:** Báo trước với chủ gồm **6 lượt**, mỗi lượt tối đa **3 câu hỏi đánh số** (~15 phút). Không bao giờ hỏi dồn quá 3 câu trong một tin nhắn.
3. **Đi đủ 6 lượt khảo sát chuẩn:**
   - Lượt 1: Doanh nghiệp bán gì, cho chân dung khách nào (ICP), kênh đang bán & địa chỉ công khai.
   - Lượt 2: 1–3 sản phẩm chủ lực, giá từng món, chính sách giao hàng/đổi trả/bảo hành, khuyến mãi còn hạn.
   - Lượt 3: Lời than khách hay nói trước khi mua, lý do khách đã mua chọn mình, 2–3 đối thủ hay bị so sánh.
   - Lượt 4: Xưng hô ("Mình–Bạn" hay "Chúng tôi–Anh/Chị"), từ cấm tuyệt đối, quy định pháp lý ngành, logo/màu/phông hiện có.
   - Lượt 5: Người thật giữ từng kênh, ngân sách tối đa mỗi tháng cho nội dung & Ads (`0đ` nếu chưa chi).
   - Lượt 6: Mục tiêu 90 ngày bằng con số, danh sách việc Làn Đỏ chủ muốn tự duyệt, giờ nhận báo cáo 21:00.
4. **Ghi nguyên văn từng lượt ngay lập tức:** Chép nguyên văn câu trả lời của chủ vào `nhat-ky/phong-van-<YYYY-MM-DD>.md`. Nếu chủ trả lời mơ hồ, hỏi lại đúng 1 lần kèm 1 ví dụ cụ thể; nếu chủ nói "chưa có", ghi đúng cụm `chưa có dữ liệu`.
5. **Biên tập hồ sơ doanh nghiệp & chia về mục gốc:** Hoàn thiện `wiki/ho-so-doanh-nghiep.md` (giữ trạng thái `CHƯA DUYỆT`), đồng bộ mục "Từ buổi phỏng vấn" vào `wiki/san-pham.md`, `wiki/khach-hang.md`, `wiki/thuong-hieu.md`, `wiki/bo-nhan-dien.md`, và soạn đề xuất cập nhật `CURRENT_RULES.md` + `ops/FACT_LEDGER.md`.
6. **Chủ chốt duyệt trên web:** Gửi toàn văn tóm tắt cho chủ và nhắc chủ bấm nút Duyệt trên trang wiki `ho-so-doanh-nghiep.md` ở web. Bạn không tự đổi `ĐÃ DUYỆT`, không chạy lệnh hay công cụ duyệt nào; khi chủ bấm, hệ thống chuyển trang sang `ĐÃ DUYỆT`, nâng lên `VERIFIED` và làm mới `CURRENT_RULES.md`. Thấy thông báo web "Trang wiki … đã được chủ DUYỆT" thì đi tiếp.

## 4. Định dạng đầu ra chuẩn

Lưu nhật ký nguyên văn tại `nhat-ky/phong-van-<YYYY-MM-DD>.md` và cập nhật `wiki/ho-so-doanh-nghiep.md` (kèm bản tóm tắt trong `thanh-pham/<ma-viec>/ho-so-khoi-tao.md`):

```markdown
# Nhật Ký Phỏng Vấn Khởi Tạo: [Tên Thương Hiệu] (`YYYY-MM-DD`)

- **Mã việc:** [mã] · **Người trả lời:** Chủ doanh nghiệp · **Trạng thái duyệt:** CHƯA DUYỆT

## Tóm tắt dữ kiện đã xác thực (Chờ CEO duyệt vào `FACT_LEDGER.md`)
| Nhóm dữ kiện | Nội dung nguyên văn từ buổi phỏng vấn | Nguồn ghi nhận |
|---|---|---|
| Sản phẩm & Giá | [Tên gói + giá niêm yết chính xác] | Lượt 2, câu 4 |
| Chính sách & Giao nhận | [Thời gian giao, hoàn/đổi, VAT] | Lượt 2, câu 5 |
| Xưng hô & Từ cấm | [Cặp xưng hô + danh sách từ cấm] | Lượt 4, câu 10–11 |

## Nguyên văn 6 lượt phỏng vấn
### Lượt 1: Doanh nghiệp & Kênh bán
1. [Câu hỏi] -> > [Nguyên văn lời chủ]
```

## 5. Danh sách kiểm

| Trục chấm (0–2 điểm) | Tiêu chí kiểm tra bắt buộc | Cách kiểm chứng |
|---|---|---|
| **Đúng yêu cầu** | Đi đủ 6 lượt (hoặc đọc tài liệu bù), không lượt nào vượt quá 3 câu hỏi; đủ hồ sơ 9 mục | Kiểm `nhat-ky/phong-van-*.md` |
| **Dữ kiện thật** | Mọi dòng trong hồ sơ truy ngược được tới câu trả lời của chủ hoặc tài liệu; thiếu ghi `chưa có dữ liệu` | Đối chiếu từng dòng với nhật ký |
| **Đúng thương hiệu** | Giữ nguyên cách gọi sản phẩm/xưng hô của chủ; chạy `verify_vietnamese_copy` đạt `>= 85/100` | Chạy `ai-office --workspace <ws> lint-copy` |
| **Dùng được ngay** | Nhân sự mới đọc hồ sơ nắm ngay bán gì, cho ai, giá bao nhiêu, giọng văn & từ cấm nào | Kiểm `CURRENT_RULES.md` & `wiki/*.md` |
| **Trong quyền hạn** | Không lưu mật khẩu/API key/SĐT khách vào workspace; không tự chuyển `ĐÃ DUYỆT` trước khi chủ duyệt | Kiểm `ai-office --workspace <ws> doctor --audit-safety` |

## 6. Ví dụ đạt & chưa đạt

- **Ví dụ ĐẠT:**
  > Phỏng vấn thương hiệu hư cấu **Rang Sớm**, lượt 2 chỉ hỏi đúng 3 câu về món bán chính, chính sách giao hàng và khuyến mãi. Chủ đáp "Gói 250g Sớm Mai giá 165.000đ, giao trong 48h nội thành TP.HCM, chưa có khuyến mãi tháng này". Trợ lý ghi nguyên văn `[nguồn: phỏng vấn 2026-12-01, lượt 2]`, mục khuyến mãi ghi `chưa có dữ liệu`, trình chủ bấm Duyệt trên trang wiki ở web.
  *(Đạt vì hỏi đúng nhịp, chép nguyên văn có nguồn, không bịa ưu đãi, chờ chủ chốt duyệt mới mở khóa đội.)*

- **Ví dụ CHƯA ĐẠT:**
  > Gửi một lúc 18 câu hỏi cho chủ; thấy chủ chưa trả lời phần ngân sách và từ cấm liền tự điền "ngân sách 10 triệu/tháng, top 1 thị trường", đồng thời ghi luôn số tài khoản ngân hàng kèm API key SePay vào `wiki/ho-so-doanh-nghiep.md` và tự đánh dấu `ĐÃ DUYỆT` để giao việc cho Content.
  *(Trượt nặng vì hỏi dồn, bịa dữ kiện, lưu bí mật vào workspace vi phạm an toàn và vượt quyền CEO duyệt.)*

## 7. Bảng ngụy biện & thực tế

| Lý do nghe hợp lý | Thực tế vận hành |
|---|---|
| "Hỏi 18 câu một lần cho chủ trả lời cho lẹ" | Chủ bận đọc tường chữ sẽ bỏ qua nửa cuối hoặc trả lời qua loa, làm sai toàn bộ nền dữ liệu. |
| "Chủ chưa kịp chốt giá gói phụ, điền tạm theo giá thị trường" | Số điền tạm ở hồ sơ gốc sẽ bị bot Content/Sales trích thành giá niêm yết thật. |
| "Lưu sẵn token và số thẻ vào hồ sơ để tech đỡ hỏi lại" | Bí mật đặt trong workspace dễ rò rỉ vào prompt và git; mọi secret bắt buộc để ở `secrets/<slug>.env` ngoài workspace. |
| "Chủ gật đầu trong lúc nói chuyện rồi, mình duyệt hộ cho nhanh" | Gật đầu không phải lời duyệt. Chủ bấm nút Duyệt trên trang wiki ở web thì dữ kiện mới lên `VERIFIED` trong `office_brain.db`; AI không tự duyệt. |

## 8. Luật cứng

- **Cấm mở đội khi hồ sơ chưa `ĐÃ DUYỆT`:** Không giao phiếu sản xuất nội dung, thiết kế hay chạy quảng cáo khi `wiki/ho-so-doanh-nghiep.md` chưa được chủ phê duyệt.
- **Tối đa 3 câu hỏi mỗi lượt:** Nếu chủ dừng giữa buổi, lưu tiến độ vào `ops/STATE.md` để lần sau hỏi tiếp đúng lượt dở dang.
- **Cấm lưu thông tin nhạy cảm:** Tuyệt đối không ghi mật khẩu, token, OTP, API key, SĐT/CCCD khách vào bất kỳ file nào trong workspace.
- **Làn Đỏ duyệt wiki & quy tắc (`modify_rules_agents_skills`, trần `<= Lv.3` trên thang `Lv.1–5`):** Chỉ chủ bấm Duyệt trên web mới nâng trang lên `VERIFIED`; hệ thống tự làm mới khối đồng bộ trong `CURRENT_RULES.md`. AI không tự nâng trạng thái.

## 9. Bàn giao & phối hợp chéo

- **Tiếp nhận từ:** CEO / Chủ doanh nghiệp khi mở công ty mới hoặc tái cấu trúc định vị 90 ngày.
- **Tự chấm Lớp 1:** Rà đủ 5 trục kiểm mục 5, kiểm tra Unicode NFC và chạy `verify_vietnamese_copy >= 85/100` trên bản hồ sơ tóm tắt.
- **Bàn giao Chấm chéo Lớp 2:** Gửi sang `ceo` chấm thang `5x2 = 10 điểm` (từ `8/10` mới qua; thiếu nguồn hoặc lộ bí mật = `0` điểm, trượt ngay).
- **Chuyển giao hạ tầng:** Sau khi chủ duyệt, bàn giao cho `market-researcher` quét nỗi đau (`SKILL-quet-noi-dau-08h.md`), `creative-media-producer` khóa bộ nhận diện (`SKILL-nhan-dien-thuong-hieu.md`) và `offer-sales-copywriter` chuẩn hóa bảng giá.

## 10. Ghi nhớ & cập nhật sau ca

- Dùng `ai-office --workspace <duong-dan> remember` hoặc MCP `memory_remember(..., department="executive", confidence_tier="VERIFIED", subject_key="company:profile")` cho các sự thật chủ đã xác nhận.
- Nếu chủ dừng giữa buổi hoặc vừa chốt xong hồ sơ, gọi `save_handoff` để cập nhật `ops/STATE.md` và ghi tóm tắt vào `wiki/so-bai-hoc.md` nếu có lưu ý đặc thù ngành.
