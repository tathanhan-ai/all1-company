# Đội ngũ

Chủ trang: CEO · Cập nhật: chưa có dữ liệu · Gói Claude của chủ: chưa có dữ liệu

File này là sổ nhân sự. CEO chỉ giao việc cho vai có trạng thái `BẬT`. Vai module có ba trạng thái: `TẮT`, `DỰ KIẾN` (chủ đã duyệt sẽ bật, chưa chép hồ sơ), `BẬT`.

## Vai lõi

| Vai | Tên agent | Trạng thái | Bộ não | Người chấm |
|---|---|---|---|---|
| CEO AI | `ceo` | BẬT | theo phiên | Chủ doanh nghiệp |
| Leader | `leader` | BẬT | opus | `ceo`, rồi chủ |
| Nghiên cứu thị trường & đối thủ | `nghien-cuu` | BẬT | sonnet | `leader` |
| Content | `content` | BẬT | sonnet | `leader` |
| Media | `media` | BẬT | sonnet | `social` |
| Chăm sóc mạng xã hội | `social` | BẬT | haiku | `leader` |

## Vai module

Bật bằng `/all1-company:them-nhan-su`, mỗi lần một vai, sau khi dây chuyền lõi đã chạy ổn.

| Vai | Tên agent | Trạng thái | Bộ não gợi ý | Người chấm | Nên bật khi |
|---|---|---|---|---|---|
| Seeding & Cộng đồng | `seeding` | TẮT | sonnet | `leader` | Có cộng đồng, KOC, cộng tác viên hoặc khách sẵn lòng giới thiệu |
| Facebook Ads | `facebook-ads` | TẮT | haiku | `so-lieu`, `leader` | Có ngân sách quảng cáo Facebook và người giữ tài khoản quảng cáo |
| TikTok Ads | `tiktok-ads` | TẮT | haiku | `so-lieu`, `leader` | Có ngân sách quảng cáo TikTok và người giữ tài khoản quảng cáo |
| Google Ads | `google-ads` | TẮT | haiku | `so-lieu`, `leader` | Khách có thói quen tìm kiếm sản phẩm trên Google |
| Sale & CSKH | `sale-cskh` | TẮT | haiku | `san-pham-dao-tao`, hoặc `leader` | Có tin nhắn khách hằng ngày |
| Sản phẩm & Đào tạo | `san-pham-dao-tao` | TẮT | sonnet | `sale-cskh`, hoặc `leader` | Cần đóng gói sản phẩm, bảng giá, tài liệu cho người bán |
| Số liệu & Ngân sách | `so-lieu` | TẮT | haiku | `ceo` | Có chi tiêu quảng cáo hoặc cần đối soát doanh thu |
| Tech | `tech` | TẮT | opus | `ceo` | Cần nối công cụ, kết nối ALL1 hoặc tự động hoá |
| Web & Tìm kiếm địa phương | `web-seo` | TẮT | sonnet | `leader`; phần kỹ thuật `tech` nếu đang bật | Có website, cần trang đích, hoặc khách tìm trên Google và bản đồ |
| Sản xuất video | `san-xuat` | TẮT | sonnet | `media`, rồi chủ xem video | Cần tự dựng video trên máy và chủ đã cài phần mềm dựng. Vai duy nhất có công cụ chạy lệnh |

Mẫu đội theo loại hình doanh nghiệp: `brain/doi-ngu/mau-doanh-nghiep/`. Skill và công cụ ngoài đã thẩm định: `brain/doi-ngu/kho-skill-ngoai.md`.

## Nấc quyền theo loại việc

Mỗi loại việc trùng tên với một skill. Ý nghĩa 5 nấc ở mục 7 của `CLAUDE.md`. Điều kiện lên nấc ở skill `quan-tri-doi`.

| Vai | Loại việc | Nấc | Số lần liền đạt từ 8 | Ngày đổi nấc gần nhất |
|---|---|---|---|---|
| `leader` | `chien-luoc-thuong-hieu` | 1 | 0 | |
| `leader` | `ke-hoach-chien-dich` | 1 | 0 | |
| `leader` | `cong-kiem-duyet` | 1 | 0 | |
| `leader` | `doc-pheu-kpi` | 1 | 0 | |
| `leader` | `tuyen-noi-dung` | 1 | 0 | |
| `leader` | `xu-ly-khung-hoang` | 1 | 0 | |
| `nghien-cuu` | `quet-noi-dau` | 1 | 0 | |
| `nghien-cuu` | `ho-so-doi-thu` | 1 | 0 | |
| `nghien-cuu` | `chan-dung-khach-hang` | 1 | 0 | |
| `nghien-cuu` | `quet-xu-huong` | 1 | 0 | |
| `content` | `kich-ban-video-ngan` | 1 | 0 | |
| `content` | `bai-dang-mang-xa-hoi` | 1 | 0 | |
| `content` | `ngan-hang-hook` | 1 | 0 | |
| `content` | `tai-che-noi-dung` | 1 | 0 | |
| `content` | `bien-tap-giong-that` | 1 | 0 | |
| `media` | `bo-nhan-dien-thuong-hieu` | 1 | 0 | |
| `media` | `video-mot-khung-hinh` | 1 | 0 | |
| `media` | `anh-bai-dang-banner` | 1 | 0 | |
| `media` | `ban-giao-all1` | 1 | 0 | |
| `social` | `goi-dang-da-kenh` | 1 | 0 | |
| `social` | `lich-noi-dung-tuan` | 1 | 0 | |
| `social` | `phan-loai-binh-luan` | 1 | 0 | |
| `social` | `bao-cao-kenh` | 1 | 0 | |
| `social` | `thiet-lap-kenh` | 1 | 0 | |
| `social` | `ban-giao-all1` | 1 | 0 | |

Mọi việc thuộc cổng duyệt ở mục 8 của `CLAUDE.md` không bao giờ lên nấc 5, dù bảng này ghi gì.
