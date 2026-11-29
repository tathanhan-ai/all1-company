# Phim ngắn gia đình / đời thường chân thật, lồng giọng ngoài

Mục lục: 1 Là gì · 2 Nhận biết · 3 Cấu trúc và nhịp · 4 Chia clip · 5 Khả năng công cụ · 6 Kịch bản · 7 Prompt · 8 Rủi ro · 9 Hậu kỳ · 10 Dự toán
Trạng thái: đã làm bản nháp thật với một công cụ video; bước lồng giọng bị chặn bởi hạn mức dịch vụ giọng nên chưa kiểm hết.

## 1. Dạng này là gì, khi nào dùng
Phim ngắn 20–40 giây về một tình huống gia đình hoặc đời thường (ví dụ con bị sốt, hai vợ chồng lo lắng), **cùng một căn phòng, 2–3 nhân vật**, nhìn như quay bằng điện thoại, giọng vùng miền cụ thể và **lồng giọng bằng dịch vụ giọng** để đúng vùng miền/giọng người dùng muốn. Hợp: phim cảm xúc, truyền thông cộng đồng, nội dung kể chuyện đời thường.

## 2. Nhận biết khi xem video mẫu
Cảnh nhà thật, ánh sáng đèn trần hoặc đèn ngủ phẳng; cận mặt biểu cảm; thoại ngắn tự nhiên; ít hoặc không nhạc; SFX hiện trường (ho, thở, tiếng nhiệt kế).

## 3. Cấu trúc và nhịp
Khoảng 10 clip 4–8 giây, mỗi clip một khoảnh khắc; kịch bản dạng shot list. Thoại ngắn, một ý mỗi câu. Thời lượng thực tế thường dài hơn dự kiến vì thoại dài hơn giờ ghi.

## 4. Cách chia clip
- Bối cảnh cố định: dùng **một ảnh phòng chuẩn** làm tham chiếu cho mọi cảnh; mỗi nhân vật một ảnh chuẩn đã duyệt.
- Mỗi clip một ảnh khung đầu riêng; người lớn và trẻ nhỏ **không nằm chung giường/cận mặt trẻ** (xem mục 8): trẻ ở nền, người lớn ngồi bên cạnh.
- Clip ngắn (4–6 s) cho phản ứng, clip 8 s cho thoại.

## 5. Khả năng cần có ở công cụ
Bắt buộc: ảnh → video · tham chiếu nhân vật và bối cảnh · thoại hoặc clip câm để lồng giọng.
Nên có: tiếng nền hiện trường · xuất 1080p.
Lồng giọng: xem `references/12-long-giong-ngoai.md`. Chủ thể trẻ em là vùng bộ lọc hay chặn.

## 6. Khung kịch bản
Thoại **tự nhiên như người nói**: phản ứng, lý do, hỏi tiếp; không cộc. Người dùng chưa cung cấp câu đủ thì tạm cắt và hỏi. Giọng vùng miền: chọn giọng trong thư viện của dịch vụ giọng (kiểm có giọng trẻ em của vùng đó không; không có thì dùng tiếng nền).

## 7. Khung prompt
- **Nước ảnh**: ảnh điện thoại thật, đèn trần/đèn ngủ phẳng, nền nét; **không** từ khóa kiểu máy quay điện ảnh (f2.8, grain, bokeh): bị chê "lộ AI". Xem `phong-cach/chan-that-dien-thoai.md`.
- Vật có chữ số (đồng hồ, nhiệt kế): làm **ảnh khung riêng** cho vật đó; công cụ hay hiển thị sai giờ ở khung rộng, nên cắt/phóng bỏ.
- Prompt clip chỉ mô tả hình, hành động và âm thanh hiện trường; thoại để lồng sau (hoặc đặt trong ngoặc kép nếu công cụ đọc được ngôn ngữ).

## 8. Rủi ro đã gặp và cách tránh
- **Bộ lọc trẻ em**: thông báo thật đọc ở trang là "có thể vi phạm chính sách… nội dung gây hại liên quan đến trẻ vị thành niên" (hoàn lại phí). Bị chặn: khung người lớn + bé nằm chung giường, cận mặt bé ngủ có thoại. Qua được: bé ở nền, người lớn ngồi bên giường chạm trán bé hoặc đo thân nhiệt. Cách xử lý: **dựng lại khung**, không lách chữ. Script gửi báo lỗi chung chung: đọc nội dung thật trên trang để biết lý do.
- **Lấy nhầm ảnh cũ**: khi công cụ chưa sinh xong, ô đầu lưới vẫn là lô trước. Chụp ô đầu làm mốc, so mã băm, chờ và lấy lại có giới hạn lần thử; nhìn ảnh trước khi gửi cho người dùng.
- **Tiến trình treo chiếm luồng**: việc ảnh cũ chưa dừng vẫn điều khiển cùng trang, làm việc mới báo "không thấy ô khung đầu". Trước khi gửi việc mới, liệt kê và dừng đúng tiến trình của mình (không đụng trình duyệt của phiên khác).
- **Hết hạn mức dịch vụ giọng** giữa chừng: dừng, báo, người dùng nạp hoặc cung cấp tài khoản khác; không tự mua gói.
- Dịch vụ giọng không có giọng trẻ em đúng vùng: bỏ tiếng nói của bé, dùng tiếng ho/rên hiện trường.

## 9. Hậu kỳ
Lồng giọng từng câu (`references/12-long-giong-ngoai.md`), thêm tiếng hiện trường và SFX nhỏ, dựng lại bản nháp, kiểm khớp miệng và rà lặp. Ghi rõ độ dài thực tế so với kịch bản.

## 10. Dự toán thô
~10 clip (4/6/8 s); cộng 20% làm lại; ảnh nhân vật + phòng trước (0 chi phí hoặc rẻ); phần giọng tính theo ký tự của dịch vụ giọng, ước trước bằng chế độ ước tính của dịch vụ (khoảng vài trăm ký tự cho cả phim ngắn).
