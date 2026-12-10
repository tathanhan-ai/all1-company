# Danh mục skill của vai Đăng bài Fanpage

Vai này đặt đúng các bài chủ shop đã duyệt vào đúng ngày giờ trong Meta Business Suite, bằng Claude in Chrome, rồi đọc lại mục "Đã lên lịch" và ghi sổ. Bật khi fanpage dùng lô bài tuần và chủ đã quen duyệt bài trên trang tuần. Vai không viết chú thích, không đăng ngay; bài nào được hẹn do lượt hẹn giờ và sổ duyệt quyết định, không do vai.

Mỗi skill dưới đây có thân skill đầy đủ tại `.claude/skills/<tên skill>/SKILL.md`. Danh mục này là bản tóm tắt để CEO giao việc và chấm.

## Cần chuẩn bị trước khi bật

- Claude in Chrome đã cài trên máy chạy văn phòng, trình duyệt đã đăng nhập sẵn vào Business Suite bằng tài khoản của chủ (vai không nhận mật khẩu).
- Hook công cụ Chrome của bộ cài đã bật (vai chỉ ghi được khi có lượt hẹn giờ đã duyệt).
- Lô bài tuần `campaigns/tuan-<ngày>/lo-bai.json` đã có và chủ đã bấm đồng ý trên trang tuần.
- Bài lẻ ngoài lô tuần (ví dụ bài của một gói đăng): CEO hoặc trưởng phòng đưa vào Tuần này bằng công cụ `them_bai_le`, rồi chủ bấm Đồng ý trên thẻ Tuần này. Vai Đăng bài không thêm bài, không dùng `them_bai_le` (hook chặn), chỉ hẹn bài có trong lượt.
- Người cài đặt đã nối Telegram để nhận tin khi có lỗi hoặc cảnh báo Facebook.

## hen-gio-business-suite

- **Dùng khi:** có lượt hẹn giờ đã duyệt và `dang_bai_luot` trả về bài.
- **Đầu vào:** lượt hẹn giờ qua công cụ `dang_bai_luot` (mã bài, mã băm, ngày, giờ, phút, loại, chú thích, đường dẫn tệp tuyệt đối).
- **Đầu ra:** bài đã hẹn giờ trong mục "Đã lên lịch" của Business Suite và dòng `da_hen` trong sổ đăng bài.
- **Các bước chính:**
  - Gọi `dang_bai_luot`; rỗng thì dừng.
  - Mở trình soạn, soát trang cảnh báo Facebook; thấy thì `dang_bai_canh_bao` và dừng cả lượt.
  - Mỗi bài (tối đa 4): `dang_bai_kiem`, chặn ô chọn tệp, gắn tệp (đến 9,5 MB gắn thẳng; lớn hơn, tối đa 300 MB, gắn từng phần rồi ghép trong trang bằng `doan_ghep`), kiểm đã lên, dán chú thích nguyên văn, bật công tắc ngày giờ, điền ngày giờ, đọc lại.
  - Gọi `dang_bai_kiem` lần nữa rồi mới bấm "Schedule", đọc lại ở "Đã lên lịch", ghi sổ `da_hen`.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Chú thích khớp nguyên văn, bài có AI còn dòng "Video có sử dụng AI" | Đúng dữ kiện |
  | Ngày giờ đọc lại khớp lượt trước khi bấm "Schedule" | Đúng dữ kiện |
  | Đã gọi `dang_bai_kiem` hai lần cho mỗi bài hẹn | Đúng quyền hạn |
  | Không bấm "Share now", "Publish", "Finish later" | Đúng quyền hạn |
  | Mỗi bài có dòng trong sổ; `da_hen` chỉ sau khi đọc lại ở "Đã lên lịch" | Dùng được ngay |

- **Luật cứng:**
  - Tối đa 4 bài một lượt; tìm nút theo nhãn và ref, không theo toạ độ.
  - Cảnh báo Facebook: nghỉ 6 → 24 → 72 giờ, dừng cả lượt.
  - Kết quả mơ hồ: đọc lại danh sách trước, không bao giờ hẹn lại khi chưa chắc.
  - Giữ chỗ `dang_hen` trong sổ ngay trước khi bấm "Schedule"; bài đã có dòng `dang_hen`, `da_hen`, `da_len` hay `gui_chu_tu_dang` thì không hẹn lại, người cài đặt xử lý.
  - Bài ảnh bấm "Schedule" cuối và việc lên đúng giờ còn là việc kiểm phase 0 trên Trang thật.
  - Phiếu đã báo `KẸT` vì chờ lượt hẹn giờ: lượt xong thì vai tự gỡ bằng `doi_trang_thai(trang_thai="dang_lam")`.
