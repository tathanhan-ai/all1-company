# Lịch tự chạy

Chủ trang: CEO. Mọi lịch bắt đầu ở trạng thái `TẮT`. CEO chỉ đề xuất bật; chủ quyết. Bật từng lịch một, chạy thử một lần rồi mới để chạy thật. Mẫu 6 thông tin: `brain/forms/lich-6-thong-tin.md`.

Lịch chỉ chạy khi máy đang bật và app Claude Desktop đang mở.

| Tên lịch | Trạng thái | Chạy thử lần cuối | Ghi chú |
|---|---|---|---|
| `quet-bang-viec` | TẮT | | |
| `quet-noi-dau` | TẮT | | |
| `bao-cao-ngay` | TẮT | | |
| `lich-noi-dung-tuan` | TẮT | | |
| `tong-ket-tuan` | TẮT | | |
| `phong-van-lai` | TẮT | | |
| `quet-xu-huong` | TẮT | | |
| `xem-lai-tuyen` | TẮT | | |

## quet-bang-viec

1. VAI CHẠY: `ceo`, skill `dieu-phoi-bang-viec`
2. KHI NÀO: 09:00, 13:00, 17:00 từ thứ Hai đến thứ Bảy
3. LẤY DỮ LIỆU TỪ ĐÂU: `brain/tasks/`
4. KẾT QUẢ GHI VÀO ĐÂU: cập nhật phiếu việc; chỉ nhắn chủ khi có việc `KẸT` cần chủ, việc `CHỜ DUYỆT` hoặc việc quá hạn
5. RANH GIỚI: chỉ mở việc kế tiếp và giao việc bổ sung; không tự duyệt thay chủ
6. THIẾU DỮ LIỆU THÌ: ghi "chưa có dữ liệu" vào phiếu việc và đưa vào báo cáo ngày

## quet-noi-dau

1. VAI CHẠY: `ceo` giao cho `nghien-cuu`, skill `quet-noi-dau`
2. KHI NÀO: 08:00 mỗi ngày
3. LẤY DỮ LIỆU TỪ ĐÂU: các nơi quét trong `brain/wiki/nguon-nghien-cuu.md`
4. KẾT QUẢ GHI VÀO ĐÂU: 3 nỗi đau có câu nguyên văn và link vào `brain/du-an/y-tuong-inbox.md`
5. RANH GIỚI: chỉ đọc và ghi lại; không bình luận, không nhắn ai trên các nền tảng
6. THIẾU DỮ LIỆU THÌ: không có link nguồn thì không ghi; ghi "chưa có dữ liệu" kèm lý do

## bao-cao-ngay

1. VAI CHẠY: `ceo`, skill `bao-cao-dieu-hanh`
2. KHI NÀO: 21:00 mỗi ngày
3. LẤY DỮ LIỆU TỪ ĐÂU: `brain/tasks/`, `brain/nhat-ky/` của hôm nay
4. KẾT QUẢ GHI VÀO ĐÂU: báo cáo 4 mục vào `brain/nhat-ky/<ngày>.md` và gửi chủ
5. RANH GIỚI: chỉ báo cáo; không mở việc mới
6. THIẾU DỮ LIỆU THÌ: mục nào không có gì thì ghi "Không có"

## lich-noi-dung-tuan

1. VAI CHẠY: `ceo` giao cho `social`, skill `lich-noi-dung-tuan`
2. KHI NÀO: 18:00 Chủ nhật
3. LẤY DỮ LIỆU TỪ ĐÂU: `brain/du-an/y-tuong-inbox.md`, `brain/du-an/muc-tieu-okr.md`, `brain/wiki/kenh-tai-nguyen.md`, `brain/wiki/tuyen-noi-dung.md`
4. KẾT QUẢ GHI VÀO ĐÂU: bảng lịch tuần sau trong `brain/du-an/lich-noi-dung.md`, ở trạng thái "nháp", để chủ duyệt qua CEO
5. RANH GIỚI: chỉ xếp lịch nháp; không đăng, không hẹn giờ đăng
6. THIẾU DỮ LIỆU THÌ: ô nào thiếu nội dung thì ghi "chưa có dữ liệu" và nêu cần việc gì để có

## tong-ket-tuan

1. VAI CHẠY: `ceo`, skill `bao-cao-dieu-hanh` rồi `quan-tri-doi`
2. KHI NÀO: 20:00 Chủ nhật
3. LẤY DỮ LIỆU TỪ ĐÂU: `brain/tasks/`, `brain/nhat-ky/` của 7 ngày, `brain/doi-ngu/bots.md`
4. KẾT QUẢ GHI VÀO ĐÂU: `brain/nhat-ky/tuan-<năm>-W<tuần>.md`: tổng kết tuần, kết quả soát đội, đề xuất nâng hạ nấc
5. RANH GIỚI: chỉ đề xuất; không tự đổi nấc, không tự tắt vai hay lịch
6. THIẾU DỮ LIỆU THÌ: số nào không có nguồn thì ghi "chưa có dữ liệu"; không ước lượng

## phong-van-lai

1. VAI CHẠY: `ceo`, skill `phong-van-thuong-hieu`
2. KHI NÀO: 09:00 ngày 1 của tháng 1, 4, 7, 10
3. LẤY DỮ LIỆU TỪ ĐÂU: `brain/wiki/ho-so-doanh-nghiep.md`
4. KẾT QUẢ GHI VÀO ĐÂU: danh sách tối đa 3 câu hỏi cho chủ về những gì đã đổi trong quý
5. RANH GIỚI: chỉ hỏi; chủ trả lời và duyệt thì mới sửa hồ sơ
6. THIẾU DỮ LIỆU THÌ: giữ nguyên hồ sơ cũ, ghi ngày đã hỏi

## quet-xu-huong

1. VAI CHẠY: `ceo` giao cho `nghien-cuu`, skill `quet-xu-huong`
2. KHI NÀO: 08:30 thứ Hai và thứ Năm
3. LẤY DỮ LIỆU TỪ ĐÂU: các nơi quét trong `brain/wiki/nguon-nghien-cuu.md`, file xu hướng trong `brain/dau-vao/`
4. KẾT QUẢ GHI VÀO ĐÂU: `brain/thanh-pham/<mã việc>/xu-huong.md` và `brain/du-an/y-tuong-inbox.md`
5. RANH GIỚI: chỉ đọc và ghi lại; không bình luận, không nhắn ai, không dùng lại hình hay tiếng của bài gốc
6. THIẾU DỮ LIỆU THÌ: không đủ 2 link thì không ghi; ghi "chưa có dữ liệu" kèm lý do

## xem-lai-tuyen

1. VAI CHẠY: `ceo` giao cho `leader`, skill `tuyen-noi-dung`
2. KHI NÀO: 09:00 thứ Hai, 4 tuần một lần
3. LẤY DỮ LIỆU TỪ ĐÂU: `brain/wiki/tuyen-noi-dung.md`, các file `doc-kpi.md` của 4 tuần
4. KẾT QUẢ GHI VÀO ĐÂU: đề xuất đổi tỉ lệ tuyến, chờ chủ duyệt qua CEO
5. RANH GIỚI: chỉ đề xuất; trang tuyến chỉ đổi sau khi chủ duyệt
6. THIẾU DỮ LIỆU THÌ: chưa có `doc-kpi.md` nào thì giữ nguyên tuyến, ghi ngày đã xem
