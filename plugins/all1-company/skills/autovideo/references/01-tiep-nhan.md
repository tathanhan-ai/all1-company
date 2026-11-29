# Bước 1: Tiếp nhận yêu cầu và phiếu đầu vào

Mục tiêu: biết đủ để làm mà không hỏi dồn dập. Hỏi **một tin duy nhất**, chỉ những điều thiếu và không suy ra được.

## 0. Tùy chỉnh có sẵn
Trước khi hỏi, kiểm thư mục tùy chỉnh của người dùng (`references/11-tuy-chinh.md` mục 3) và `tuy-chinh.md` của dự án. Điều gì đã có trong đó thì dùng luôn, đừng hỏi lại; chỉ báo một dòng đang áp dụng gì.

## 1. Người dùng đang đứng ở đâu → vào bước nào
| Người dùng có | Vào bước |
|---|---|
| Chỉ có ý ("làm video cho sản phẩm X") | 1 → 3 (chọn dạng) → 5 |
| Có video mẫu ("làm giống cái này") | 1 → 2 (phân tích) → 3 |
| Có sẵn kịch bản / lời thoại | 1 → 4 → 6 (bỏ qua 5, chỉ trau chuốt khi họ muốn) |
| Có sẵn ảnh/clip đã tạo, chỉ cần dựng | 1 → 9 → 10 |
| Chỉ cần prompt cho một công cụ cụ thể | 1 → 6 (rút gọn) → 7 |
| Quay lại dự án dở | Đọc `autovideo-<tên>/tien-do.md`, nói lại trạng thái trong 3 dòng, làm tiếp |

## 2. Phiếu đầu vào
**Bắt buộc** (thiếu thì hỏi):
| Thông tin | Dùng ở | Đề xuất mặc định nếu họ không rõ |
|---|---|---|
| Chủ đề / sản phẩm / thông điệp, mục tiêu (bán hàng, giới thiệu, giải trí, hướng dẫn, truyền cảm hứng) | 3, 5 | Không có mặc định an toàn: hỏi. Tên riêng chưa có (tên quán, tên sản phẩm) thì dùng ký hiệu `<TÊN …>` trong bản nháp và khóa trước Cổng 2 |
| Khán giả mục tiêu và nền tảng đăng (TikTok, Reels, Shorts, Facebook, YouTube, web) | 3, 5, 9 | Suy từ nền tảng |
| Khổ khung hình và độ dài | 3, 6 | Dọc 9:16, 30–60 giây cho mạng xã hội; ngang 16:9 nếu YouTube/web |
| Có lời nói không? Nhân vật nào nói? Ngôn ngữ và giọng | 3, 5, 7 | Đề xuất: có giọng đọc bằng ngôn ngữ của người dùng; hỏi giọng (nam/nữ, vùng miền) |
| Công cụ ảnh/video người dùng đang có + hạn mức còn lại | 6, 8 | Xem mục 3 |
| Gói của công cụ: miễn phí hay trả phí (dấu chìm, quyền dùng thương mại, hạn mức) | 6, 8, 10 | Hỏi. Gói miễn phí thường có dấu chìm và hạn chế thương mại, không hợp video quảng cáo |
| Phong cách hình ảnh: chân thật như điện thoại / điện ảnh / quảng cáo bóng bẩy / kiểu riêng của họ (xem `phong-cach/`) | 4, 7 | Đề xuất: chân thật cho bán hàng, review, giới thiệu; điện ảnh cho phim, teaser; hỏi |
| Mức tự chủ: "duyệt từng cổng" hay "làm một mạch trong phạm vi đã duyệt" + trần chi phí | 6 | Duyệt từng cổng |

**Theo dạng video** (hỏi khi dạng đó cần):
- Video mẫu (file; link mạng xã hội thường không tải được: xin file).
- Ảnh sản phẩm (nhiều mặt, mặt sau nếu có cảnh quay lưng/xoay), ghi chú chữ in/họa tiết/logo trên sản phẩm; file âm thanh/tài liệu mô tả sản phẩm.
- Video về **địa điểm, cửa hàng hay người thật**: xin ảnh thật. Cảnh AI có thể khác thật và gây hiểu lầm, nên dùng ảnh thật làm tham chiếu và xen vài cảnh thật, hoặc gắn nhãn "hình ảnh minh họa" (hỏi họ chọn cách nào).
- Nhân vật: dùng nhân vật có sẵn của họ (ảnh tham chiếu 3–4 góc + dấu nhận dạng) hay tạo nhân vật mới; người thật thì cần chính chủ đồng ý.
- Kịch bản/ý chính + lời kêu gọi hành động (CTA).
- Điều cấm nói/ghi (giá, ngày giờ, số suất, đối thủ, cam kết kết quả).
- Nhạc (họ có sẵn, muốn tự soạn, hay không dùng nhạc).

Cột "đề xuất mặc định" là điều bạn nêu trong tin hỏi để họ chỉ cần đáp "ok". Họ đáp "ok" cho câu không có mặc định thì hỏi lại đúng câu đó một lần; vẫn chưa có thì dùng ký hiệu giữ chỗ và khóa trước Cổng 2.

**Nên có** (không có thì chọn mặc định rồi báo):
- Logo (PNG nền trong suốt), màu thương hiệu, font.
- Điều thích/không thích ở video mẫu (một câu là đủ).
- Mức "giống mẫu": giống cấu trúc/nhịp hay giống cả phong cách hình.
- Bối cảnh muốn tránh (đã dùng ở video cũ), hạn chót.
- Họ có dùng máy trong lúc công cụ chạy không (ảnh hưởng cách điều khiển trình duyệt).

## 3. Hỏi về công cụ
Hỏi: "Bạn đang dùng/có tài khoản công cụ nào để tạo ảnh và video (ví dụ Flow/Veo, Kling, Seedance, Higgsfield, khác)? Còn bao nhiêu hạn mức?" Rồi:
- Nếu họ chưa có công cụ nào: đưa 2–3 lựa chọn phù hợp dạng video (dựa `tools/` + tick-list khả năng ở `formats/<dạng>.md` mục 5), nói ngắn ưu/nhược, để họ chọn.
- Nếu agent điều khiển được trình duyệt/API: kiểm số dư thật (xem `references/08-dieu-khien-cong-cu.md`). Nếu không: lập kế hoạch dạng "gói sản xuất" để họ tự chạy rồi mang clip về.

## 4. Mẫu tin đầu tiên
Ngắn, có cấu trúc:
1. Đã nhận gì (video mẫu/ý/sản phẩm) và đang làm gì ngay (phân tích: không tốn chi phí).
2. Danh sách câu còn thiếu, đánh số, mỗi câu kèm đề xuất mặc định.
3. Nhắc ngắn quy trình có 4 cổng chờ họ và chi phí chỉ phát sinh sau khi họ OK ở cổng 2.

## 5. Việc chỉ người dùng làm được
Đăng nhập công cụ · bấm các hộp đồng ý (điều khoản, quyền hình ảnh/giọng) · cấp ảnh/nhạc/logo/tài liệu sản phẩm · quyết định chi phí và đổi tài khoản khi hết hạn mức · nhận xét video (tốt nhất theo mốc giây).

Còn lại agent tự làm: phân tích, kịch bản, kế hoạch, prompt, điều khiển công cụ, kiểm clip, dựng, đóng gói.

## 6. Ghi lại
Tạo thư mục dự án và file `00-phieu.md` ghi mọi câu trả lời. Tạo `tien-do.md` (xem SKILL.md).
