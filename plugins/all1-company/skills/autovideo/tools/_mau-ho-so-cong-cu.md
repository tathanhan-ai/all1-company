# MẪU HỒ SƠ CÔNG CỤ

Mỗi công cụ tạo ảnh/video có một file trong `tools/` theo khung này. Công cụ đổi rất nhanh (model mới, giá mới, giao diện mới), nên hồ sơ chỉ là **điểm xuất phát**: trước khi dùng, agent chạy "khung kiểm khả năng thực tế" ở mục 10 và ghi đè bằng điều quan sát được.

Muốn thêm công cụ mới: sao chép khung này, điền những gì biết, đánh dấu chỗ nào chưa kiểm.

---

```markdown
# <Tên công cụ>
Tra cứu/cập nhật lần cuối: <tháng/năm> · Mức tin cậy: <đã dùng thực tế | chỉ từ tài liệu chính thức | chỉ từ nguồn thứ cấp>

## 1. Là gì, làm được gì
Loại (ảnh / video / cả hai), model chính đang có, điểm mạnh nổi bật, việc nó làm kém.

## 2. Cách điều khiển
Giao diện web / ứng dụng / API / MCP. Agent điều khiển bằng đường nào là thuận nhất, cần đăng nhập gì (người dùng tự đăng nhập, agent không nhập mật khẩu), có hạn mức/giới hạn tốc độ không.

## 3. Đầu vào hỗ trợ
Chữ → video · ảnh → video · khung đầu · khung cuối · nhiều ảnh tham chiếu · nhân vật/chủ thể cố định · video tham chiếu (copy chuyển động) · âm thanh vào.

## 4. Đầu ra
Độ dài mỗi clip (các mức), tỉ lệ khung, độ phân giải, số khung hình/giây, có dấu hiệu ở góc hình không và cách xử lý hợp lệ.

## 5. Âm thanh và thoại
Có tạo tiếng/thoại/nhạc không, đọc tiếng Việt (hoặc ngôn ngữ của người dùng) thế nào, **tốc độ đọc tối đa (chữ/giây)**, đồng bộ khẩu hình, nhiều giọng trong một clip, cách đặt thoại trong prompt. Không hỗ trợ ngôn ngữ thì ghi rõ để agent chuyển sang clip câm + lồng tiếng.

## 6. Nhất quán nhân vật / vật thể
Cách giữ một nhân vật qua nhiều clip (ảnh tham chiếu, "nhân vật" lưu sẵn, seed...), mức chính xác, điểm hay trôi (xăm, nốt ruồi, logo, chữ).

## 7. Giới hạn nội dung và bộ lọc
Loại nội dung hay bị chặn (người nổi tiếng, trẻ em, lửa, nước, thương hiệu, trang phục hở...), thông báo lỗi đặc trưng, cách đổi hướng hợp lệ. Không dạy lách bộ lọc an toàn hay chống bot.

## 8. Cách viết prompt cho công cụ này
Cấu trúc nên theo, độ dài nên giữ, ngôn ngữ nào cho kết quả tốt, có ô negative prompt riêng không (và câu cấm chữ có hiệu lực không), dùng chung khung đầu với nhiều shot được không, cách tả camera/chuyển động/thoại, từ nên dùng/tránh, ví dụ mẫu ngắn.

## 9. Chi phí và hạn mức
Đơn vị tính (tín dụng, giây, lượt, clip cố định), có tính thêm cho âm thanh/độ phân giải không, mức tại thời điểm tra, ảnh có miễn phí không, gói miễn phí có dấu chìm/hạn chế thương mại không. Chỉ ghi số khi chắc; dặn agent đọc số dư thật trước khi chạy.

## 10. Khung kiểm khả năng thực tế (agent chạy trước khi lên kế hoạch)
Danh sách việc kiểm nhanh, ưu tiên 0 chi phí: đọc số dư, xem các chế độ/menu, xem độ dài/tỉ lệ có thể chọn, thử 1 ảnh nhỏ nếu miễn phí. Ghi kết quả thành "bảng khả năng hôm nay".

## 11. Lỗi hay gặp và cách xử lý
Bảng: triệu chứng → nguyên nhân thường gặp → cách xử lý.

## 12. Nguồn
Liên kết/tên tài liệu đã tra, ngày tra.
```
