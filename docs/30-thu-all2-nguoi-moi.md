# 30 · Thử all2 như người mới (10/12/2026)

Chủ dự án duyệt: tạo công ty all2 bằng dữ liệu all1, đóng vai người mới từ lúc tạo công ty tới phỏng vấn, để văn phòng
chạy được 3 clip mỗi ngày (Lemo-Opuscar trên máy, không tín dụng Flow), nội dung mới không trùng all1, đăng lên trang
ALL1 thật (người thử tự bấm Đồng ý từng bài, lệch giờ khỏi lịch all1). Công ty đang hoạt động chuyển sang all2 trong
đợt thử; all1 tạm ngừng tự chạy.

## Sổ chỗ vướng

| # | Lúc | Bước | Vướng gì | Mức | Đã sửa |
|---|---|---|---|---|---|
| 1 | 22:58 | Mở trang quản trị sau khi cập nhật | Trang trắng: trình duyệt giữ `index.html` cũ trỏ tới tệp JS đã bị xoá khi cài bản mới. Phải tải lại bỏ bộ nhớ đệm (Ctrl+Shift+R). Khách sẽ tưởng hỏng. | Cao | 5.3.19: `index.html` gửi kèm `Cache-Control: no-cache` (cổng 3100 và 8080) |
| 2 | 23:05 | Bước 1/8 của khởi tạo | Vừa chọn ngành "Phần mềm & Sản phẩm số" lúc tạo công ty, bước chọn ngành lại mở sẵn "Ăn uống & Chuỗi F&B". | Vừa | 5.3.19: mở sẵn ngành đã lưu của công ty đang mở |
| 3 | 23:06 | Ô chọn công ty | Nhãn "Không gian Doanh nghiệp (SQLite độc lập)" và lời giới thiệu "bộ nhớ SQLite độc lập" là chữ kỹ thuật. | Thấp | 5.3.19: "Các công ty của anh/chị", "Tạo công ty mới" |
