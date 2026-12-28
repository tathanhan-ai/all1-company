# Sổ kỹ năng

Chủ trang: CEO · Cập nhật: chưa có dữ liệu

CEO tra sổ này trước khi giao việc: việc gì dùng skill nào, giao cho vai nào, kết quả nằm ở đâu. Tên skill cũng là tên loại việc ghi trong phiếu (`loai_viec`). Người chấm của từng vai ghi trong `ops/bots.md`.

Cột "Thân skill" ghi "có" khi skill nằm trong `.claude/skills/`, hoặc "chưa có, làm theo danh mục" với skill của một vai mới do công ty tự tạo. Thành phẩm có file phụ nào thì xem mục "Mẫu đầu ra" của skill đó. Cột "Trạng thái" gồm: đang dùng, cũ, đã cất.

## Skill của CEO

| Skill | Dùng khi | Kết quả nằm ở | Thân skill | Trạng thái |
|---|---|---|---|---|
| `mo-doan-chat` | Đội vừa duyệt hay thay đổi, vai đang `BẬT` chưa có đoạn chat | Đoạn chat phòng ngang hàng ＠[CEO], đoạn chat thành viên nằm trong phòng, dòng trong `ops/so-phien.md` | có | đang dùng |
| `lam-theo-lenh-chu` | Chủ ra lệnh thẳng một việc bình thường phải chờ duyệt | Việc làm ngay trong lượt, câu "Đã làm theo lệnh" trên web | có | đang dùng |
| `phong-van-thuong-hieu` | Hồ sơ doanh nghiệp chưa có, đã cũ, hoặc chủ báo thay đổi lớn | `wiki/ho-so-doanh-nghiep.md` | có | đang dùng |
| `de-xuat-doi-hinh` | Cần quyết bật, tắt vai nào | `ops/bots.md` | có | đang dùng |
| `dua-doi-vao-viec` | Đang nạp trí nhớ, huấn luyện hoặc kiểm tra đội | `ops/tien-do-trien-khai.md`, `ops/mau/` | có | đang dùng |
| `lap-ke-hoach-muc-tieu` | Chủ giao một mục tiêu 6 dòng | `campaigns/muc-tieu-okr.md`, các phiếu trong `tasks/` | có | đang dùng |
| `phoi-hop-doi` | Mục tiêu cần từ hai vai, câu hỏi giữa các vai, đóng mục tiêu | `campaigns/chien-dich/<mã mục tiêu>-ban-chung.md` | có | đang dùng |
| `dieu-phoi-bang-viec` | Tới giờ quét bảng, hoặc có việc kẹt, quá hạn | Các phiếu trong `tasks/` | có | đang dùng |
| `bao-cao-dieu-hanh` | Cuối ngày, cuối tuần, hoặc chủ hỏi tình hình | `nhat-ky/` | có | đang dùng |
| `chon-va-cham-mo-hinh` | Giao phiếu, phiếu trượt, soát mô hình hằng tuần | `ops/mo-hinh.md` | có | đang dùng |
| `quan-tri-doi` | Soát đội, nâng hạ nấc, bật tắt lịch, xem chi phí | `ops/bots.md`, `ops/lich-chay.md` | có | đang dùng |
| `vong-doi-skill` | Có lỗi cần học, việc lặp lần ba, sửa hoặc soát skill | `wiki/so-bai-hoc.md`, `de-xuat/` | có | đang dùng |
| `dong-bo-notion` | Chủ đã kết nối Notion | `ops/dong-bo-notion.md` | có | đang dùng |
| `xuat-tai-lieu` | Chủ cần file Word, slide, Excel, PDF hoặc HTML từ nội dung đã có | `thanh-pham/<mã việc>/` | có | đang dùng |
| `tim-skill-bo-sung` | Một vai thiếu skill hoặc công cụ cho một loại việc | `de-xuat/`, `ops/kho-skill-ngoai.md` | có | đang dùng |

## Skill của nhân sự

| Skill | Vai giữ | Giao khi cần | Kết quả nằm ở | Thân skill | Trạng thái |
|---|---|---|---|---|---|
| `chien-luoc-thuong-hieu` | `leader` | Định vị, giọng nói, từ cấm của thương hiệu | `wiki/thuong-hieu.md` | có | đang dùng |
| `ke-hoach-chien-dich` | `leader` | Kế hoạch một chiến dịch nhiều nội dung, nhiều kênh | `campaigns/chien-dich/` | có | đang dùng |
| `cong-kiem-duyet` | `leader` | Chấm chéo mọi nội dung sẽ đưa ra ngoài | `cham_cheo` trên phiếu được chấm | có | đang dùng |
| `doc-pheu-kpi` | `leader` | Quyết giữ, sửa hay dừng một hướng nội dung theo số liệu | `thanh-pham/<mã việc>/doc-kpi.md` | có | đang dùng |
| `tuyen-noi-dung` | `leader` | Chốt các tuyến nội dung và tỉ lệ giữa các tuyến | `wiki/tuyen-noi-dung.md` | có | đang dùng |
| `xay-kenh-tu-so-0` | `leader` | Kế hoạch 30 ngày xây một kênh mới: chân dung, 10 kênh cùng lĩnh vực, 2–3 chủ đề, kho bài 20–30 ngày, nhịp đăng, rà soát tuần | `campaigns/xay-kenh/` | có | đang dùng |
| `pheu-va-tu-khoa` | `leader` | Rút bài thắng, bình luận theo giai đoạn phễu, từ khoá khách dùng, 6 hướng bài tuần sau (lịch tự chạy chiều thứ Năm) | `campaigns/pheu-tu-khoa/` | có | đang dùng |
| `nhan-rong` | `leader` | Chủ hỏi làm sao tăng doanh số, muốn chép cách đang bán tốt sang nơi khác, đơn không tăng dù khách vào nhiều hơn | `thanh-pham/<mã việc>/nhan-rong.md` | có | đang dùng |
| `khung-ban-hang` | mọi vai, đọc kèm | Khung đối chiếu cho việc nhằm làm khách mua, mua thêm, mua lại. Không phải loại việc để giao phiếu | không có thành phẩm riêng | có | đang dùng |
| `xu-ly-khung-hoang` | `leader` | Có phản ứng xấu lan rộng, lỗi đã tới tay khách, hoặc bị tố công khai | `thanh-pham/<mã việc>/` | có | đang dùng |
| `quet-noi-dau` | `nghien-cuu` | Ba nỗi đau khách đang nói, có câu nguyên văn và link | `thanh-pham/<mã việc>/noi-dau.md`, `campaigns/y-tuong-inbox.md` | có | đang dùng |
| `ho-so-doi-thu` | `nghien-cuu` | Hồ sơ một đối thủ | `wiki/doi-thu.md` | có | đang dùng |
| `chan-dung-khach-hang` | `nghien-cuu` | Chân dung khách dựng từ sổ trích dẫn | `wiki/khach-hang.md` | có | đang dùng |
| `quet-xu-huong` | `nghien-cuu` | Chủ đề, dạng nội dung đang lên trong ngành, có nguồn | `thanh-pham/<mã việc>/`, `campaigns/y-tuong-inbox.md` | có | đang dùng |
| `kich-ban-video-ngan` | `content` | Kịch bản video dọc dưới 90 giây | `thanh-pham/<mã việc>/kich-ban.md` | có | đang dùng |
| `bai-dang-mang-xa-hoi` | `content` | Bài đăng gốc dạng chữ | `thanh-pham/<mã việc>/bai-dang.md` | có | đang dùng |
| `ngan-hang-hook` | `content` | Lưu câu mở đầu, ghi kết quả, đề xuất câu mở đầu | `wiki/ngan-hang-hook.md` | có | đang dùng |
| `tai-che-noi-dung` | `content` | Biến một nội dung đã duyệt thành dạng khác | `thanh-pham/<mã việc>/tai-che.md` | có | đang dùng |
| `bien-tap-giong-that` | `content` | Bản chữ đủ dữ kiện nhưng nghe như máy viết | Ghi đè bản nháp, bảng sửa ở mục "Kết quả" của phiếu | có | đang dùng |
| `bo-nhan-dien-thuong-hieu` | `media` | Màu, chữ, logo, khung hình mẫu | `wiki/bo-nhan-dien.md` | có | đang dùng |
| `video-mot-khung-hinh` | `media` | Bộ file chuẩn bị dựng video từ một kịch bản đã duyệt | `thanh-pham/<mã việc>/huong-dan-dung.md` | có | đang dùng |
| `anh-bai-dang-banner` | `media` | Mô tả hình cho bài đăng, ảnh bìa, banner | `thanh-pham/<mã việc>/brief-anh.md` | có | đang dùng |
| `goi-dang-da-kenh` | `social` | Chú thích riêng từng kênh và giờ đăng cho một nội dung đã duyệt | `thanh-pham/<mã việc>/goi-dang.md` | có | đang dùng |
| `lich-noi-dung-tuan` | `social` | Lịch đăng của tuần tới | `campaigns/lich-noi-dung.md` | có | đang dùng |
| `phan-loai-binh-luan` | `social` | Phân loại bình luận, tin nhắn do người vận hành đưa vào | `thanh-pham/<mã việc>/phan-loai.md` | có | đang dùng |
| `bao-cao-kenh` | `social` | Số liệu kênh theo kỳ | `thanh-pham/<mã việc>/bao-cao-kenh.md` | có | đang dùng |
| `thu-so-lieu-fanpage` | `social` | Tự thu số liệu từng bài (ALL1 Chat MCP, dự phòng Claude in Chrome) và bình luận Fanpage (lịch tự chạy mỗi sáng 06:00, đầy đủ thứ Năm) | `dau-vao/<ngày>-so-lieu-fanpage.md`, `dau-vao/<ngày>-binh-luan-fanpage.md` | có | đang dùng |
| `thiet-lap-kenh` | `social` | Ghi kênh và quy ước từng kênh (mục 1, 2). Mục 3, 4 do CEO điền từ lời chủ | `wiki/kenh-tai-nguyen.md` | có | đang dùng |
| `ban-giao-all1` | `media`, `social`, `ceo`, vai module có nạp | Gói bàn giao cho người thao tác trên ALL1, sau khi chủ đã duyệt | `ban-giao/` | có | đang dùng |
| `truong-phong` | Vai đang là trưởng phòng trong `ops/bots.md` | Phiếu phòng cần chia, chấm phiếu con, gộp kết quả | Phiếu con trong `tasks/`, `thanh-pham/<mã phiếu phòng>/ban-gop.md` | có | đang dùng |
| `nhan-vai` | Mọi vai, khi dòng đầu của phiên là `/nhan-vai` | Mở đoạn chat có tên riêng cho một vai | Dòng của vai trong `ops/so-phien.md`; đoạn chat nhận phiếu đang chờ | có | đang dùng |

## Skill của vai module

Thêm dòng vào đây mỗi khi bật một vai module bằng `/them-nhan-su` (`ai-office enable-role`). Skill của vai chưa bật không nằm trong `.claude/skills/`; muốn xem trước thì đọc `<ENGINE_ROOT>/templates/mau-doanh-nghiep/` hoặc `ops/danh-muc/<vai>.md` sau khi bật.

| Skill | Vai giữ | Giao khi cần | Kết quả nằm ở | Thân skill | Trạng thái |
|---|---|---|---|---|---|
| chưa có dữ liệu | | | | | |
