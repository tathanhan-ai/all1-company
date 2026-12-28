# Đội ngũ

Chủ trang: CEO · Cập nhật: chưa có dữ liệu · Gói Claude của chủ: chưa có dữ liệu

File này là sổ nhân sự. CEO chỉ giao việc cho vai có trạng thái `BẬT`. Vai module có ba trạng thái: `TẮT`, `DỰ KIẾN` (chủ đã duyệt sẽ bật, chưa chép hồ sơ), `BẬT`.

## Phòng ban

Sơ đồ ở mục 2 của `CLAUDE.md`. Bảng này do từng công ty quyết, số dòng không giới hạn. Đề xuất phòng: skill `de-xuat-doi-hinh`. Thêm phòng, chuyển vai, tách phòng: skill `/them-nhan-su` (`ai-office enable-role`). Đổi bảng này là việc thuộc cổng duyệt Làn Đỏ.

Luật của bảng:

- **Cây đoạn chat** ở mục 2 của `CLAUDE.md`: thư mục thương hiệu chứa ＠[CEO] và đoạn chat của từng phòng, ngang hàng nhau; mỗi phòng là một agent, chính là trưởng phòng, tên ở cột "Đoạn chat của phòng"; thành viên là đoạn chat riêng nằm lồng trong đoạn chat phòng, tên ở cột "Đoạn chat" của bảng vai. Đoạn chat của mọi vai, kể cả vai `TẮT`, được mở sẵn một lần lúc dựng (skill `mo-doan-chat`). Mỗi đoạn chat chỉ sinh tác vụ (agent con) mang đúng tên vai của mình. Không tạo nhóm tự đặt trên thanh bên. Không đổi nguyên tắc này.
- Mỗi phòng có đúng một trưởng phòng. Mỗi vai đang `BẬT`, trừ `ceo`, thuộc đúng một phòng. Phòng chỉ có một vai: vai đó là trưởng phòng, phòng không có thành viên.
- Người chấm của thành viên là trưởng phòng. Người chấm của trưởng phòng, kể cả bản gộp phòng, ghi ở cột "Người chấm trưởng phòng": mặc định `leader`; phòng của chính `leader`, phòng làm việc kỹ thuật hay tiền thì `ceo`. Người chấm nào cũng là một đoạn chat; người làm xong thì nhắn ＠[người chấm].
- Trưởng phòng nên dùng bộ não `opus` khi gói cho phép, vì phải chấm và gộp.
- Mỗi đoạn chat tốn lượt dùng riêng. Gói Pro: bật ít vai hơn, không gộp vai vào đoạn chat của vai khác.
- Đoạn chat nào đang là vai nào: `ops/so-phien.md`.

Bảng dưới là điểm xuất phát lúc dựng. Skill `de-xuat-doi-hinh` sửa lại theo mô hình doanh nghiệp.

| Phòng | Đoạn chat của phòng | Trưởng phòng | Thành viên đang bật | Người chấm trưởng phòng | Mảng việc |
|---|---|---|---|---|---|
| Điều hành | CEO | `ceo` | | Chủ doanh nghiệp | Chia việc, theo dõi, báo cáo |
| Chiến lược và Nội dung | Phòng Chiến lược và Nội dung | `leader` | `nghien-cuu`, `content`, `social` | `ceo` | Nền thương hiệu, nghiên cứu, viết, kênh |
| Hình ảnh và Video | Phòng Hình ảnh và Video | `media` | | `leader` | Bộ nhận diện, ảnh, video |

Gợi ý khi bật thêm phòng: Kinh doanh (`san-pham-dao-tao`, chấm bởi `leader`), Quảng cáo và Số liệu (`so-lieu`, chấm bởi `ceo`), Kỹ thuật (`tech`, chấm bởi `ceo`).

## Vai lõi

Cột "Đoạn chat" là tên đoạn chat con của vai khi vai là thành viên, cũng là tên viết trong ＠[tên]. Vai là trưởng phòng thì ngồi ở đoạn chat phòng, tên ở cột "Đoạn chat của phòng". Sửa tên ở đây thì đổi tên đoạn chat theo.

| Vai | Tên agent | Đoạn chat | Trạng thái | Phòng | Bộ não | Người chấm |
|---|---|---|---|---|---|---|
| CEO AI | `ceo` | CEO | BẬT | Điều hành | theo phiên | Chủ doanh nghiệp |
| Leader | `leader` | Phòng Chiến lược và Nội dung | BẬT | Chiến lược và Nội dung (trưởng phòng) | opus | `ceo`, rồi chủ |
| Nghiên cứu thị trường & đối thủ | `nghien-cuu` | Nghiên cứu | BẬT | Chiến lược và Nội dung | opus | `leader` |
| Content | `content` | Content | BẬT | Chiến lược và Nội dung | sonnet | `leader` |
| Media | `media` | Phòng Hình ảnh và Video | BẬT | Hình ảnh và Video (trưởng phòng) | sonnet | `leader` (theo bảng Phòng ban) |
| Chăm sóc mạng xã hội | `social` | Social | BẬT | Chiến lược và Nội dung | haiku | `leader` |

## Vai module

Bật bằng `/them-nhan-su` (`ai-office enable-role`), mỗi lần một vai. Cột "Phòng gợi ý" chỉ là gợi ý; phòng thật ghi ở bảng "Phòng ban" khi bật. Đoạn chat của vai đã mở sẵn từ lúc dựng (`CHỜ GỌI` trong `ops/so-phien.md`): bật xong thì ＠[CEO] gọi nó vào việc theo phần B của skill `mo-doan-chat`.

| Vai | Tên agent | Đoạn chat | Trạng thái | Phòng gợi ý | Bộ não gợi ý | Nên bật khi |
|---|---|---|---|---|---|---|
| Seeding & Cộng đồng | `seeding` | Seeding | TẮT | Chiến lược và Nội dung | sonnet | Có cộng đồng, KOC, cộng tác viên hoặc khách sẵn lòng giới thiệu |
| Facebook Ads | `facebook-ads` | Facebook Ads | TẮT | Quảng cáo và Số liệu | haiku | Có ngân sách quảng cáo Facebook và người giữ tài khoản quảng cáo |
| TikTok Ads | `tiktok-ads` | TikTok Ads | TẮT | Quảng cáo và Số liệu | haiku | Có ngân sách quảng cáo TikTok và người giữ tài khoản quảng cáo |
| Google Ads | `google-ads` | Google Ads | TẮT | Quảng cáo và Số liệu | haiku | Khách có thói quen tìm kiếm sản phẩm trên Google |
| Sale & CSKH | `sale-cskh` | Sale | TẮT | Kinh doanh | sonnet | Có tin nhắn khách hằng ngày |
| Sản phẩm & Đào tạo | `san-pham-dao-tao` | Sản phẩm | TẮT | Kinh doanh (trưởng phòng) | opus | Cần đóng gói sản phẩm, bảng giá, tài liệu cho người bán |
| Số liệu & Ngân sách | `so-lieu` | Số liệu | TẮT | Quảng cáo và Số liệu (trưởng phòng) | opus | Có chi tiêu quảng cáo hoặc cần đối soát doanh thu |
| Tech | `tech` | Tech | TẮT | Kỹ thuật (trưởng phòng) | opus | Cần nối công cụ, kết nối ALL1 hoặc tự động hoá |
| Web & Tìm kiếm địa phương | `web-seo` | Web | TẮT | Kỹ thuật | sonnet | Có website, cần trang đích, hoặc khách tìm trên Google và bản đồ |
| Sản xuất video | `san-xuat` | Sản xuất video | TẮT | Hình ảnh và Video | opus | Có kênh video (Reels, TikTok, Shorts) và muốn đội tự dựng video. Bộ não cố định `opus` (chủ quyết), không đổi theo nấc. Công cụ dựng (FFmpeg, giọng edge-tts) do bộ cài cài sẵn; chủ không cài gì. Video tạo bằng Google Flow cần chủ tự cài ALL1 WorkFlow và MCP `tta-videoflow`, mỗi lượt chạy chủ duyệt tín dụng. Vai duy nhất có công cụ chạy lệnh và điều khiển ALL1 WorkFlow |
| Đăng bài Fanpage | `dang-bai` | Đăng bài | TẮT | Chiến lược và Nội dung | sonnet | Muốn đội tự hẹn giờ bài Fanpage đã duyệt qua Meta Business Suite. Cần Chrome đã đăng nhập Facebook trên máy chạy Claude Desktop |

Phòng gợi ý chưa có trưởng phòng đang bật, ví dụ bật vai quảng cáo khi chưa có `so-lieu`: vai đó vào phòng gần nhất đang có, thường là phòng của `leader`, cho tới khi trưởng phòng gợi ý được bật.

Mẫu đội theo loại hình doanh nghiệp: `<ENGINE_ROOT>/templates/mau-doanh-nghiep/`. Skill và công cụ ngoài đã thẩm định: `ops/kho-skill-ngoai.md`.

## Nấc quyền theo loại việc

Mỗi loại việc trùng tên với một skill (đồng bộ với bảng `skill_trust_levels` trong `.memory/office_brain.db`). Ý nghĩa 5 nấc ở mục 7 của `CLAUDE.md`. Điều kiện lên nấc ở skill `quan-tri-doi`.

| Vai | Loại việc | Nấc | Số lần liền đạt từ 8 | Ngày đổi nấc gần nhất |
|---|---|---|---|---|
| `leader` | `chien-luoc-thuong-hieu` | 1 | 0 | |
| `leader` | `ke-hoach-chien-dich` | 1 | 0 | |
| `leader` | `cong-kiem-duyet` | 1 | 0 | |
| `leader` | `doc-pheu-kpi` | 1 | 0 | |
| `leader` | `tuyen-noi-dung` | 1 | 0 | |
| `leader` | `xu-ly-khung-hoang` | 1 | 0 | |
| `leader` | `xay-kenh-tu-so-0` | 1 | 0 | |
| `leader` | `pheu-va-tu-khoa` | 1 | 0 | |
| `leader` | `nhan-rong` | 1 | 0 | |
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
| `media` | `bang-canh-flow` | 1 | 0 | |
| `media` | `anh-bai-dang-banner` | 1 | 0 | |
| `media` | `ban-giao-all1` | 1 | 0 | |
| `social` | `goi-dang-da-kenh` | 1 | 0 | |
| `social` | `lich-noi-dung-tuan` | 1 | 0 | |
| `social` | `phan-loai-binh-luan` | 1 | 0 | |
| `social` | `bao-cao-kenh` | 1 | 0 | |
| `social` | `thiet-lap-kenh` | 1 | 0 | |
| `social` | `thu-so-lieu-fanpage` | 1 | 0 | |
| `social` | `ban-giao-all1` | 1 | 0 | |

Mọi việc thuộc cổng duyệt Làn Đỏ ở mục 8 của `CLAUDE.md` không bao giờ lên nấc 5, dù bảng này ghi gì.
