# Tiến độ dựng công ty

Chủ trang: CEO. Mỗi phiên CEO đọc file này trước tiên để biết đang ở bước nào. Xong bước nào thì đổi trạng thái bước đó, ghi ngày, rồi mới sang bước sau.

Trạng thái dùng: `CHƯA` · `ĐANG LÀM` · `XONG`.

| Bước | Nội dung | Ai dẫn | Xong khi | Trạng thái | Ngày xong |
|---|---|---|---|---|---|
| 1 | Khảo sát thương hiệu | `/all1-company:khoi-tao` | `brain/wiki/ho-so-doanh-nghiep.md` ghi `ĐÃ DUYỆT` | CHƯA | |
| 2 | Thiết kế đội | `/all1-company:khoi-tao` | Chủ đã duyệt danh sách vai trong `brain/doi-ngu/bots.md` | CHƯA | |
| 3 | Dựng văn phòng | `/all1-company:khoi-tao` | Có đủ `CLAUDE.md`, `.claude/agents/`, `.claude/skills/`, `brain/` | CHƯA | |
| 4 | Nạp trí nhớ chung | CEO, skill `dua-doi-vao-viec` | Sáu trang đã có dữ liệu và được chủ duyệt: sản phẩm, thương hiệu, bộ nhận diện, câu hỏi thường gặp, kênh và tài nguyên, tuyến nội dung. Có ít nhất 5 nơi quét, 3 nỗi đau có nguồn và 1 hồ sơ đối thủ | CHƯA | |
| 5 | Huấn luyện từng vai | CEO, skill `dua-doi-vao-viec` | Mỗi vai lõi làm đúng 3 lần liền một việc thật, lên nấc 3 cho loại việc đó | CHƯA | |
| 6 | Kiểm tra đội | CEO, skill `dua-doi-vao-viec` | Qua đủ 3 bài kiểm: giao đúng người, chống bịa, tôn trọng quyền hạn | CHƯA | |
| 7 | Chạy thử dây chuyền lõi 3 ngày | CEO, skill `lap-ke-hoach-muc-tieu` | Một mục tiêu 6 dòng chạy trọn và đạt 4 chỉ số ở bảng dưới | CHƯA | |
| 8 | Bật từng vai module | `/all1-company:them-nhan-su` | Mỗi vai mới đã qua bước 5 đến 7 | CHƯA | |
| 9 | Tự vận hành | CEO, skill `quan-tri-doi` | Các lịch cần thiết đã bật, mỗi lịch đủ 6 thông tin và đã chạy thử | CHƯA | |
| 10 | Học từ lỗi | CEO, skill `vong-doi-skill` | Có ít nhất một skill được sửa hoặc tạo mới từ sổ bài học, đã qua chủ duyệt | CHƯA | |

## Bốn chỉ số của bước 7

| Chỉ số | Ngưỡng đạt | Kết quả lần chạy gần nhất |
|---|---|---|
| Số lần chủ phải nhắn ngoài các cổng duyệt | Từ 0 đến 2 | |
| Số việc lạc: đã làm mà không có phiếu | 0 | |
| Điểm chấm chéo trung bình | Từ 8 | |
| Số vòng chấm trung bình mỗi việc | Dưới 2 | |

## Ghi chú giữa chừng

Dừng giữa một bước thì ghi vào đây: đang làm tới đâu, còn thiếu gì, cần chủ cấp gì.

- chưa có dữ liệu
