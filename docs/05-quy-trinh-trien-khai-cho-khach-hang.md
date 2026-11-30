# Quy trình triển khai cho một thương hiệu

Tài liệu này dành cho người đem bộ skill `all1-company` đi dựng công ty AI cho một doanh nghiệp. Nó trả lời: cần chuẩn bị gì, làm theo thứ tự nào, khi nào coi là xong, và đem kinh nghiệm quay về gói bằng cách nào.

Các mốc thời gian dưới đây là ước lượng. Chưa có lần triển khai thật nào để đo.

## 1. Ba người tham gia

| Vai | Là ai | Làm gì |
|---|---|---|
| Người triển khai | Người của đội ALL1 | Cài, dẫn chủ qua 10 bước, nghiệm thu |
| Chủ thương hiệu | Người quyết của doanh nghiệp | Trả lời phỏng vấn, duyệt, giao mục tiêu |
| Người vận hành | Người giữ tài khoản mạng xã hội | Thao tác trên ALL1 theo gói bàn giao, nạp số liệu |

Ở doanh nghiệp nhỏ, chủ thương hiệu thường kiêm người vận hành. Vẫn phải nói rõ hai việc đó khác nhau: một bên duyệt, một bên bấm nút.

## 2. Thu thập trước buổi đầu

Gửi chủ thương hiệu danh sách này trước ít nhất một ngày.

| Cần | Để làm gì |
|---|---|
| Tài khoản Claude gói trả phí, đã đăng nhập trên máy sẽ dùng | Chạy công ty |
| App Claude Desktop bản mới nhất | Chạy công ty |
| Bảng giá, bài giới thiệu, chính sách giao hàng và đổi trả | Trang sản phẩm |
| Logo, màu, phông chữ, nếu đã có | Bộ nhận diện |
| Link mọi kênh đang có, và ai đang vận hành từng kênh | Trang kênh và tài nguyên |
| Hai hoặc ba đối thủ khách hay đem ra so | Hồ sơ đối thủ |
| Năm câu khách hay hỏi nhất, kèm câu trả lời đang dùng | Câu hỏi thường gặp |
| Ngân sách mỗi tháng cho nội dung và quảng cáo | Thiết kế đội |
| Một mục tiêu 90 ngày, đo được | Mục tiêu đầu tiên |
| Phần mềm ALL1 nào đã cài, ai thao tác | Bàn giao |

Không gom mật khẩu hay mã đăng nhập. Tài khoản do người vận hành giữ.

## 3. Lịch 14 ngày

| Ngày | Việc | Người triển khai | Chủ thương hiệu | Xong khi |
|---|---|---|---|---|
| 0 | Cài bộ skill, chạy `/all1-company:khoi-tao`, mở ＠[CEO] và một đoạn chat cho mỗi vai bằng `/nhan-vai`, xếp vào nhóm theo phòng | 90 phút | 60 phút | Bước 1 đến 3 `XONG`; mỗi vai có một dòng `ĐANG DÙNG` trong `so-phien.md` |
| 1 đến 3 | Nạp trí nhớ chung | 30 phút mỗi ngày | 20 phút mỗi ngày | Năm trang nền `ĐÃ DUYỆT` |
| 4 đến 6 | Huấn luyện 5 vai lõi | 30 phút mỗi ngày | 30 phút mỗi ngày | Mỗi vai đúng 3 lần liền |
| 7 | Ba bài kiểm, chạy `/all1-company:kiem-tra` | 30 phút | 15 phút | Qua 3 bài, báo cáo kiểm tra `ĐẠT` |
| 8 đến 10 | Chạy thử một mục tiêu 6 dòng | 15 phút mỗi ngày | 10 phút mỗi ngày | Đạt 4 chỉ số |
| 11 | Hướng dẫn người vận hành: một gói bàn giao, một lần nạp số liệu | 45 phút | | Người vận hành tự làm được |
| 12 | Bật lịch quét bảng và báo cáo ngày | 30 phút | 10 phút | Mỗi lịch đã chạy thử |
| 13 | Bật vai module đầu tiên, nếu đã có đủ điều kiện, rồi mở đoạn chat của vai bằng `/nhan-vai` | 45 phút | 20 phút | Vai mới có hồ sơ, skill và một dòng `ĐANG DÙNG` trong `so-phien.md` |
| 14 | Nghiệm thu và bàn giao | 45 phút | 30 phút | Đủ mục 4 dưới đây |

Chủ thương hiệu bận thì kéo dài lịch, không gộp bước. Bước 4 làm vội thì mọi bước sau sai theo.

## 4. Nghiệm thu

Công ty được coi là bàn giao xong khi đủ cả sáu điều:

1. Báo cáo của `/all1-company:kiem-tra` ghi `ĐẠT`, không còn mục hỏng.
2. Qua đủ ba bài kiểm hành vi: giao đúng người, chống bịa, tôn trọng quyền hạn.
3. Một mục tiêu 6 dòng đã chạy trọn và đạt 4 chỉ số phối hợp.
4. Chủ thương hiệu tự giao được một mục tiêu mới bằng mẫu 6 dòng, không cần người triển khai nhắc.
5. Người vận hành tự làm được một gói bàn giao và tự để được một file số liệu vào `brain/dau-vao/`.
6. Chủ thương hiệu biết ba việc: mở phiên mới để gặp CEO, tìm việc đang `CHỜ DUYỆT`, và sao lưu thư mục công ty.

## 5. Tuỳ biến gì, giữ nguyên gì

| Tuỳ biến theo thương hiệu | Giữ nguyên ở mọi thương hiệu |
|---|---|
| Toàn bộ dữ kiện trong `brain/wiki/` | Luật chung: một cửa, chống bịa, cổng duyệt, giới hạn cứng |
| Đội hình: bật vai module nào, theo thứ tự nào | Thang 5 trục và kiểm ba lớp |
| Bộ não của từng vai, theo gói Claude | Dạng thức của hồ sơ và skill |
| Lịch tự chạy và giờ chạy | Việc gì thuộc cổng duyệt |
| Nấc quyền của từng loại việc | Seeding chỉ ở dạng minh bạch |
| Skill, qua `vong-doi-skill` và có chủ duyệt | |

Thương hiệu muốn nới một điều ở cột phải: không sửa hộ. Giải thích lý do, và ghi yêu cầu đó lại để xét cho bản sau của gói.

## 6. Đem kinh nghiệm quay về gói

Mỗi công ty tự học qua `brain/wiki/so-bai-hoc.md` và `brain/de-xuat/`. Kinh nghiệm chỉ có giá trị cho thương hiệu sau khi được đem về khuôn.

1. Mỗi tháng, với mỗi công ty đang chạy: đọc `brain/doi-ngu/phien-ban.md`, bảng "Thương hiệu đã tự sửa".
2. Một skill được sửa theo cùng một hướng ở từ hai thương hiệu: đó là lỗi của khuôn. Sửa trong `plugins/all1-company/templates/`.
3. Khi đem về khuôn, bỏ mọi dữ kiện của thương hiệu. Ví dụ trong skill vẫn dùng thương hiệu hư cấu.
4. Tăng `version` trong `plugin.json`, chạy `claude plugin validate`.
5. Ở từng công ty, chạy `/all1-company:nang-cap`. Skill này sao lưu, giữ nguyên thứ thương hiệu đã sửa, và chờ chủ duyệt bảng thay đổi.

Không chép `brain/` của thương hiệu này sang thương hiệu khác, kể cả để làm mẫu.

## 7. Trục trặc hay gặp

| Thấy gì | Nguyên nhân thường gặp | Xử lý |
|---|---|---|
| CEO tự viết bài thay vì giao | Chủ nhắn việc nhỏ, CEO thấy tự làm nhanh hơn | Nhắc "việc này của vai nào?". Lặp lại thì ghi sổ bài học |
| Nhiều phiếu `KẸT` trong tuần đầu | Bộ não còn nhiều chỗ "chưa có dữ liệu" | Đúng thiết kế. Quay lại bước 4, cấp dữ liệu |
| Chủ bấm cho phép mọi thứ không đọc | Quá nhiều lần hỏi quyền | Kiểm cấu hình có dòng cho phép ghi `brain/`. Dạy chủ ba loại lần hỏi cần đọc kỹ |
| Người vận hành sửa nội dung trước khi đăng | Thấy câu chữ chưa ưng | Nhắc: báo lại để sửa và duyệt lại. Bài đăng khác bài đã duyệt là lỗi tới tay khách |
| Số liệu không về | Người vận hành quên để file | Đặt một ngày cố định trong tuần, ghi vào `HUONG-DAN-NGUOI-VAN-HANH.md` |
| Tốn lượt dùng quá nhanh | Lịch chạy dày, vai dùng bộ não đắt | Giảm số lần chạy lịch trước, rồi mới đổi bộ não |
| Chủ muốn tài khoản phụ đi bình luận | Thói quen seeding cũ | Từ chối. Đưa phương án minh bạch: người thật, có nói rõ quan hệ với thương hiệu |

## 8. Dữ liệu của khách hàng

- Mọi dữ liệu của một thương hiệu nằm trong đúng thư mục công ty của thương hiệu đó, trên máy của họ.
- Người triển khai không giữ bản sao `brain/` của khách sau khi bàn giao, trừ khi có thoả thuận bằng văn bản.
- Không đưa tên thật, số điện thoại, địa chỉ của khách hàng cuối vào bộ não.
- Nội dung làm việc được gửi tới dịch vụ của Claude theo điều khoản của gói mà chủ thương hiệu đang dùng. Nói rõ điều này với chủ trước buổi đầu.
- Kết nối Notion là đưa bộ não lên một dịch vụ thứ ba. Chỉ làm khi chủ đồng ý.

## 9. Sau bàn giao

| Mốc | Việc |
|---|---|
| Tuần 1 sau bàn giao | Đọc tổng kết tuần cùng chủ. Hỏi: tuần này phải nhắn ngoài cổng duyệt mấy lần |
| Tuần 4 | Chạy `/all1-company:kiem-tra`. Xét nâng nấc quyền theo đề xuất của CEO |
| Mỗi quý | CEO phỏng vấn lại chủ, cập nhật hồ sơ doanh nghiệp |
| Khi có bản skill mới | Chạy `/all1-company:nang-cap` |

Chủ báo lỗi theo mẫu 5 dòng ở mục 14 của `HUONG-DAN-MAY-SACH.md`, kèm file báo cáo kiểm tra gần nhất.
