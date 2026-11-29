# Mẫu lịch tự chạy, 6 thông tin

Một lịch chỉ được bật khi đủ cả 6 thông tin. Thiếu một thông tin là lịch chạy sai mà không ai biết.

```
TÊN LỊCH: [tên ngắn, ví dụ: quet-bang-viec]
1. VAI CHẠY: [tên vai, ví dụ: ceo giao cho nghien-cuu]
2. KHI NÀO: [giờ và ngày, giờ Việt Nam, ví dụ: 08:00 thứ Hai đến thứ Bảy]
3. LẤY DỮ LIỆU TỪ ĐÂU: [file hoặc nguồn, ví dụ: brain/wiki/nguon-nghien-cuu.md]
4. KẾT QUẢ GHI VÀO ĐÂU: [file và dạng, ví dụ: 3 nỗi đau có link vào brain/du-an/y-tuong-inbox.md]
5. RANH GIỚI: [được làm và không được làm, ví dụ: chỉ đề xuất, không đăng, không chi tiền]
6. THIẾU DỮ LIỆU THÌ: [ví dụ: ghi "chưa có dữ liệu" vào nhật ký và báo trong báo cáo ngày, không ước lượng]
```

## Câu lệnh đưa vào lịch của app

Khi tạo lịch trong app Claude Desktop, phần hướng dẫn của lịch viết theo mẫu sau, thư mục làm việc là thư mục công ty:

```
Chạy lịch [TÊN LỊCH] trong brain/doi-ngu/lich-chay.md. Làm đúng 6 thông tin của lịch đó rồi dừng.
Nếu bây giờ đã quá giờ hẹn hơn 6 tiếng: không chạy, ghi một dòng vào brain/nhat-ky/ của hôm nay.
```

## Lưu ý

- Lịch chỉ chạy khi máy đang bật và app Claude Desktop đang mở.
- Mỗi lần chạy tốn một lượt dùng. Việc ngày một lần là đủ thì không đặt mỗi giờ.
- Tạo xong bấm chạy thử một lần, xem kết quả rồi mới để chạy thật.
