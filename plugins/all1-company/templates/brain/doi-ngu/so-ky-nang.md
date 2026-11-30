# Sổ kỹ năng

Chủ trang: CEO · Cập nhật: chưa có dữ liệu

CEO tra sổ này trước khi giao việc: việc gì dùng skill nào, giao cho vai nào, kết quả nằm ở đâu. Tên skill cũng là tên loại việc ghi trong phiếu (`loai_viec`). Người chấm của từng vai ghi trong `brain/doi-ngu/bots.md`.

Cột "Thân skill" ghi "có" khi skill nằm trong `.claude/skills/`, hoặc "chưa có, làm theo danh mục" với skill của một vai mới do công ty tự tạo. Thành phẩm có file phụ nào thì xem mục "Mẫu đầu ra" của skill đó. Cột "Trạng thái" gồm: đang dùng, cũ, đã cất.

## Skill của CEO

| Skill | Dùng khi | Kết quả nằm ở | Thân skill | Trạng thái |
|---|---|---|---|---|
| `mo-doan-chat` | Đội vừa duyệt hay thay đổi, vai đang `BẬT` chưa có đoạn chat | Đoạn chat phòng dưới thư mục thương hiệu, đoạn chat con cho thành viên, dòng trong `brain/doi-ngu/so-phien.md` | có | đang dùng |
| `phong-van-thuong-hieu` | Hồ sơ doanh nghiệp chưa có, đã cũ, hoặc chủ báo thay đổi lớn | `brain/wiki/ho-so-doanh-nghiep.md` | có | đang dùng |
| `de-xuat-doi-hinh` | Cần quyết bật, tắt vai nào | `brain/doi-ngu/bots.md` | có | đang dùng |
| `dua-doi-vao-viec` | Đang nạp trí nhớ, huấn luyện hoặc kiểm tra đội | `brain/doi-ngu/tien-do-trien-khai.md`, `brain/doi-ngu/mau/` | có | đang dùng |
| `lap-ke-hoach-muc-tieu` | Chủ giao một mục tiêu 6 dòng | `brain/du-an/muc-tieu-okr.md`, các phiếu trong `brain/tasks/` | có | đang dùng |
| `phoi-hop-doi` | Mục tiêu cần từ hai vai, câu hỏi giữa các vai, đóng mục tiêu | `brain/du-an/chien-dich/<mã mục tiêu>-ban-chung.md` | có | đang dùng |
| `dieu-phoi-bang-viec` | Tới giờ quét bảng, hoặc có việc kẹt, quá hạn | Các phiếu trong `brain/tasks/` | có | đang dùng |
| `bao-cao-dieu-hanh` | Cuối ngày, cuối tuần, hoặc chủ hỏi tình hình | `brain/nhat-ky/` | có | đang dùng |
| `chon-va-cham-mo-hinh` | Giao phiếu, phiếu trượt, soát mô hình hằng tuần | `brain/doi-ngu/mo-hinh.md` | có | đang dùng |
| `quan-tri-doi` | Soát đội, nâng hạ nấc, bật tắt lịch, xem chi phí | `brain/doi-ngu/bots.md`, `brain/doi-ngu/lich-chay.md` | có | đang dùng |
| `vong-doi-skill` | Có lỗi cần học, việc lặp lần ba, sửa hoặc soát skill | `brain/wiki/so-bai-hoc.md`, `brain/de-xuat/` | có | đang dùng |
| `dong-bo-notion` | Chủ đã kết nối Notion | `brain/doi-ngu/dong-bo-notion.md` | có | đang dùng |
| `xuat-tai-lieu` | Chủ cần file Word, slide, Excel, PDF hoặc HTML từ nội dung đã có | `brain/thanh-pham/<mã việc>/` | có | đang dùng |
| `tim-skill-bo-sung` | Một vai thiếu skill hoặc công cụ cho một loại việc | `brain/de-xuat/`, `brain/doi-ngu/kho-skill-ngoai.md` | có | đang dùng |

## Skill của nhân sự

| Skill | Vai giữ | Giao khi cần | Kết quả nằm ở | Thân skill | Trạng thái |
|---|---|---|---|---|---|
| `chien-luoc-thuong-hieu` | `leader` | Định vị, giọng nói, từ cấm của thương hiệu | `brain/wiki/thuong-hieu.md` | có | đang dùng |
| `ke-hoach-chien-dich` | `leader` | Kế hoạch một chiến dịch nhiều nội dung, nhiều kênh | `brain/du-an/chien-dich/` | có | đang dùng |
| `cong-kiem-duyet` | `leader` | Chấm chéo mọi nội dung sẽ đưa ra ngoài | Mục "Chấm chéo" của phiếu được chấm | có | đang dùng |
| `doc-pheu-kpi` | `leader` | Quyết giữ, sửa hay dừng một hướng nội dung theo số liệu | `brain/thanh-pham/<mã việc>/doc-kpi.md` | có | đang dùng |
| `tuyen-noi-dung` | `leader` | Chốt các tuyến nội dung và tỉ lệ giữa các tuyến | `brain/wiki/tuyen-noi-dung.md` | có | đang dùng |
| `xu-ly-khung-hoang` | `leader` | Có phản ứng xấu lan rộng, lỗi đã tới tay khách, hoặc bị tố công khai | `brain/thanh-pham/<mã việc>/` | có | đang dùng |
| `quet-noi-dau` | `nghien-cuu` | Ba nỗi đau khách đang nói, có câu nguyên văn và link | `brain/thanh-pham/<mã việc>/noi-dau.md`, `brain/du-an/y-tuong-inbox.md` | có | đang dùng |
| `ho-so-doi-thu` | `nghien-cuu` | Hồ sơ một đối thủ | `brain/wiki/doi-thu.md` | có | đang dùng |
| `chan-dung-khach-hang` | `nghien-cuu` | Chân dung khách dựng từ sổ trích dẫn | `brain/wiki/khach-hang.md` | có | đang dùng |
| `quet-xu-huong` | `nghien-cuu` | Chủ đề, dạng nội dung đang lên trong ngành, có nguồn | `brain/thanh-pham/<mã việc>/`, `brain/du-an/y-tuong-inbox.md` | có | đang dùng |
| `kich-ban-video-ngan` | `content` | Kịch bản video dọc dưới 90 giây | `brain/thanh-pham/<mã việc>/kich-ban.md` | có | đang dùng |
| `bai-dang-mang-xa-hoi` | `content` | Bài đăng gốc dạng chữ | `brain/thanh-pham/<mã việc>/bai-dang.md` | có | đang dùng |
| `ngan-hang-hook` | `content` | Lưu câu mở đầu, ghi kết quả, đề xuất câu mở đầu | `brain/wiki/ngan-hang-hook.md` | có | đang dùng |
| `tai-che-noi-dung` | `content` | Biến một nội dung đã duyệt thành dạng khác | `brain/thanh-pham/<mã việc>/tai-che.md` | có | đang dùng |
| `bien-tap-giong-that` | `content` | Bản chữ đủ dữ kiện nhưng nghe như máy viết | Ghi đè bản nháp, bảng sửa ở mục "Kết quả" của phiếu | có | đang dùng |
| `bo-nhan-dien-thuong-hieu` | `media` | Màu, chữ, logo, khung hình mẫu | `brain/wiki/bo-nhan-dien.md` | có | đang dùng |
| `video-mot-khung-hinh` | `media` | Bộ file chuẩn bị dựng video từ một kịch bản đã duyệt | `brain/thanh-pham/<mã việc>/huong-dan-dung.md` | có | đang dùng |
| `anh-bai-dang-banner` | `media` | Mô tả hình cho bài đăng, ảnh bìa, banner | `brain/thanh-pham/<mã việc>/brief-anh.md` | có | đang dùng |
| `goi-dang-da-kenh` | `social` | Chú thích riêng từng kênh và giờ đăng cho một nội dung đã duyệt | `brain/thanh-pham/<mã việc>/goi-dang.md` | có | đang dùng |
| `lich-noi-dung-tuan` | `social` | Lịch đăng của tuần tới | `brain/du-an/lich-noi-dung.md` | có | đang dùng |
| `phan-loai-binh-luan` | `social` | Phân loại bình luận, tin nhắn do người vận hành đưa vào | `brain/thanh-pham/<mã việc>/phan-loai.md` | có | đang dùng |
| `bao-cao-kenh` | `social` | Số liệu kênh theo kỳ | `brain/thanh-pham/<mã việc>/bao-cao-kenh.md` | có | đang dùng |
| `thiet-lap-kenh` | `social` | Ghi kênh và quy ước từng kênh (mục 1, 2). Mục 3, 4 do CEO điền từ lời chủ | `brain/wiki/kenh-tai-nguyen.md` | có | đang dùng |
| `ban-giao-all1` | `media`, `social`, `ceo`, vai module có nạp | Gói bàn giao cho người thao tác trên ALL1, sau khi chủ đã duyệt | `brain/ban-giao/` | có | đang dùng |
| `truong-phong` | Vai đang là trưởng phòng trong `brain/doi-ngu/bots.md` | Phiếu phòng cần chia, chấm phiếu con, gộp kết quả | Phiếu con trong `brain/tasks/`, `brain/thanh-pham/<mã phiếu phòng>/ban-gop.md` | có | đang dùng |
| `nhan-vai` | Mọi vai, khi dòng đầu của phiên là `/nhan-vai` | Mở đoạn chat có tên riêng cho một vai | Dòng của vai trong `brain/doi-ngu/so-phien.md`; đoạn chat nhận phiếu đang chờ | có | đang dùng |

## Skill của vai module

Thêm dòng vào đây mỗi khi bật một vai module bằng `/all1-company:them-nhan-su`. Skill của vai chưa bật không nằm trong `.claude/skills/`; muốn xem trước thì đọc `brain/doi-ngu/mau-doanh-nghiep/`.

| Skill | Vai giữ | Giao khi cần | Kết quả nằm ở | Thân skill | Trạng thái |
|---|---|---|---|---|---|
| chưa có dữ liệu | | | | | |
