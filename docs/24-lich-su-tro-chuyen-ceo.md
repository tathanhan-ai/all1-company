# Trò chuyện với CEO trên web: lưu và tải lịch sử

Ngày: 2026-12-06. Người yêu cầu: chủ, trong lần thử cài tay 5.1.5.

## 1. Vấn đề

- Ô "Chỉ đạo nhanh" ở trang Tổng quan gọi `/api/v4/commands/quick`, bộ khớp 6 lệnh mẫu chạy tại máy chủ. Câu không khớp mẫu (ví dụ "Báo cáo hôm nay cho tôi") bị bỏ, nhưng web vẫn báo "đã chuyển cho Ban Điều hành AI" và chỉ đưa nút chép lệnh. CEO không nhận được gì.
- Chủ không đọc lại được mình đã giao gì cho CEO và CEO đã trả lời gì.

## 2. Dữ liệu đã có

Cầu nối web ↔ Trực ban (docs/21) đã lưu đủ hai chiều trong SQLite của công ty:

| Chiều | Bảng | Khoá | Ghi chú |
|---|---|---|---|
| Chủ / hệ thống → CEO | `channel_outbox` (`target_role = 'ceo'`) | `id` tăng dần | `event_kind`: `web_chi_dao`, `web_phong_van`, `web_duyet`, `wiki_approved`, `ceo_task_verdict`…; `delivered_at` = lúc CEO nhận |
| CEO → web | `desktop_replies` | `id` tăng dần | `kind`: `tra_loi`, `de_xuat`, `tien_do`, `loi`, `hoan_tat`; `inbox_id` trỏ về lệnh |

Không cần bảng mới. Mỗi bảng được ghi nối đuôi theo thời gian, nên `id` cũng là thứ tự thời gian trong bảng đó.

## 3. Tìm hiểu: tải lịch sử trò chuyện cho nhanh

- **Phân trang bằng con trỏ (keyset), không dùng OFFSET.** OFFSET bắt cơ sở dữ liệu đọc rồi bỏ mọi dòng phía trước, càng lùi xa càng chậm. Con trỏ lọc `WHERE id < :con_tro ORDER BY id DESC LIMIT n`, đi thẳng tới chỗ cần, nên trang thứ 500 tốn như trang đầu. Nguồn: milanjovanovic.tech "Understanding Cursor Pagination and Why It's So Fast"; blog.masteringbackend.com "Chat Application Database Design"; embedded.gusto.com "API Pagination: Offset vs. Cursor-Based".
- **Dữ liệu luôn có thêm tin mới**, nên con trỏ phải ổn định khi có dòng chèn vào. Trang cũ dùng "trước mã X", tin mới dùng "sau mã Y". Nguồn: systemdesignsandbox.com "Cursor Pagination When the Data Keeps Changing".
- **Giao diện:** mở ra thì tải trang mới nhất và cuộn xuống đáy. Bấm hoặc cuộn lên thì tải trang cũ hơn và chèn lên đầu, giữ nguyên chỗ đang đọc (bù chênh lệch `scrollHeight`). Chỉ tự cuộn theo tin mới khi người đọc đang ở đáy. Danh sách rất dài mới cần ảo hoá (TanStack Virtual có chế độ neo đáy cho chat). Nguồn: tanstack.com/blog/tanstack-virtual-chat; tech.ikas.com "How to Keep Chat Scroll Stable While Loading Older Messages".

## 4. Thiết kế

**Máy chủ:** `GET /api/v5/truc-ban/hoi-thoai`

- Trang mới nhất: không truyền con trỏ. Trang cũ hơn: `truoc_o`, `truoc_r` (mã nhỏ nhất đã thấy của từng bảng). Tin mới: `sau_o`, `sau_r`.
- Mỗi bảng chỉ đọc `n + 1` dòng theo khoá chính (lấy dư một dòng để biết còn trang hay không), rồi trộn theo thời gian và cắt còn `n`. Mã con trỏ của bảng nào không góp dòng nào thì giữ nguyên, nên không sót và không lặp tin.
- Trả về: `tin` (cũ → mới), `con_cu`, `con_moi`, `con_tro`, trạng thái Trực ban.
- Mỗi tin có: `nguon` là `chu` (chỉ đạo, phỏng vấn), `he_thong` (duyệt, wiki, phán quyết…) hoặc `ceo`; nội dung; giờ; `da_nhan_luc` cho tin của chủ.

**Web:** khung "Trò chuyện với CEO" thay ô "Chỉ đạo nhanh" ở trang Tổng quan.

- Gửi qua `POST /api/v5/truc-ban/lenh` (`chi_dao`), đúng hàng lệnh Trực ban đọc. Bốn nút hỏi nhanh gửi cùng đường; riêng "Có gì chờ tôi duyệt?" vẫn mở trang Cần Chủ Duyệt.
- Tin của chủ nằm bên phải, kèm "Đang chờ CEO nhận" hoặc "CEO đã nhận lúc …". Tin CEO nằm bên trái, có nhãn loại. Việc hệ thống là một dòng nhỏ ở giữa.
- Mỗi 4 giây hỏi tin mới. Con trỏ "sau" lùi về tin chưa nhận cũ nhất, để trạng thái "đã nhận" cũng được cập nhật.
- Mỗi trang 30 tin. Ở quy mô một công ty (vài trăm tin mỗi tuần) chưa cần ảo hoá.

**Ngoài phạm vi:** tìm kiếm toàn văn, xoá tin, gộp tin nhắn giữa các đoạn chat phòng.
