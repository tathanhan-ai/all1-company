# Danh sách skill, chia theo nhóm

Tổng 93 skill. Bấm tên skill để mở nội dung. Cột "Dùng khi" lấy từ phần mô tả của chính skill.

Bạn chỉ cần nhớ nhóm 1. Các nhóm còn lại do CEO AI giao cho đúng vai: bạn nhắn việc bằng lời thường.

## Chọn nhanh theo việc bạn cần

| Bạn muốn | Làm gì |
|---|---|
| Dựng công ty AI cho một thương hiệu | `/all1-company:khoi-tao` |
| Ra một video ngắn | Nhắn CEO mục tiêu, hoặc `/all1-company:autovideo` |
| Đăng một bài đã duyệt lên nhiều kênh | `/all1-company:dang-da-kenh-tu-dong` |
| Có thêm quảng cáo, sale, web | `/all1-company:them-nhan-su` |
| Nghi công ty thiếu file, lệch sổ | `/all1-company:kiem-tra` |
| Cập nhật bản mới của gói | `/all1-company:nang-cap` |

## 1. Lệnh bạn tự gõ

Gõ `/all1-company:<tên>` trong khung chat.

### Dựng và bảo trì công ty

| Skill | Dùng khi |
|---|---|
| [`cai-dat`](../plugins/all1-company/skills/cai-dat/SKILL.md) | Máy đang thiếu phần mềm để chạy một phần của gói all1-company như Git, Node.js, Python, FFmpeg, khi người dùng mới cài gói trên máy sạch, khi một lệnh báo không tìm thấy chương trình, hoặc ... |
| [`khoi-tao`](../plugins/all1-company/skills/khoi-tao/SKILL.md) | Chủ doanh nghiệp muốn dựng một công ty AI mới cho một thương hiệu trong thư mục đang mở, hoặc muốn làm tiếp việc dựng còn dang dở |
| [`them-nhan-su`](../plugins/all1-company/skills/them-nhan-su/SKILL.md) | Công ty AI đã dựng xong và chủ doanh nghiệp muốn bật thêm một vai module như Seeding, Facebook Ads, TikTok Ads, Google Ads, Sale và CSKH, Sản phẩm và Đào tạo, Số liệu và Ngân sách, Tech ... |
| [`kiem-tra`](../plugins/all1-company/skills/kiem-tra/SKILL.md) | Cần biết một công ty AI đã dựng có đủ và đúng không, gồm lúc vừa dựng xong, sau khi nâng cấp, khi CEO hoặc nhân sự làm sai vai, khi việc bị kẹt không rõ lý do, hoặc trước khi bàn giao công ... |
| [`nang-cap`](../plugins/all1-company/skills/nang-cap/SKILL.md) | Bộ skill all1-company trên máy đã được cập nhật lên bản mới và chủ doanh nghiệp muốn một công ty AI đang chạy nhận luật, hồ sơ, skill và mẫu của bản mới, mà không mất dữ liệu và không mất ... |
| [`van-phong`](../plugins/all1-company/skills/van-phong/SKILL.md) | Chủ doanh nghiệp muốn xem đội nhân sự AI làm việc trong một văn phòng pixel ngay trong app Claude Desktop, hoặc muốn mở lại, tắt, gỡ văn phòng đó |

### Làm việc ngay, không cần dựng công ty

| Skill | Dùng khi |
|---|---|
| [`autovideo`](../plugins/all1-company/skills/autovideo/SKILL.md) | Autovideo là đạo diễn kiêm người lên kế hoạch làm video AI. Nhận yêu cầu, phân tích video mẫu, chọn dạng video, viết kịch bản, lập kế hoạch sản xuất, viết prompt ảnh/video đúng phương ngữ ... |
| [`tta-flow`](../plugins/all1-company/skills/tta-flow/SKILL.md) | Đồng hành cùng người dùng làm video trên app **TTA VideoFlow** qua MCP `tta-videoflow` (đã kèm sẵn trong `plugins/all1-company/mcp/tta-videoflow/`): chọn thể loại theo `autovideo`, chốt kịch bản, nạp bảng cảnh, tạo video và xuất MP4 |
| [`dang-da-kenh-tu-dong`](../plugins/all1-company/skills/dang-da-kenh-tu-dong/SKILL.md) | Người dùng tự gõ lệnh để đăng công khai video hoặc bài đã chuẩn bị lên nhiều kênh mạng xã hội bằng trình duyệt của họ, đăng ngay hoặc đúng giờ đã chọn, hoặc cần soạn gói bàn giao để người ... |

## 2. Điều hành

CEO AI tự dùng khi bạn nhắn.

### CEO AI (vai `ceo`, 14 skill)

| Skill | Dùng khi |
|---|---|
| [`phong-van-thuong-hieu`](../plugins/all1-company/templates/skills/phong-van-thuong-hieu/SKILL.md) | Trang hồ sơ doanh nghiệp chưa có, còn ghi CHƯA DUYỆT, đã quá 90 ngày chưa cập nhật, hoặc chủ báo có thay đổi lớn về sản phẩm, khách hàng, kênh bán |
| [`de-xuat-doi-hinh`](../plugins/all1-company/templates/skills/de-xuat-doi-hinh/SKILL.md) | Cần quyết định công ty bật những vai nào và theo thứ tự nào, gồm lúc mới dựng công ty, lúc chủ muốn thêm hoặc bớt nhân sự, và lúc soát đội thấy có vai trùng việc hoặc không tạo ra giá trị |
| [`mo-doan-chat`](../plugins/all1-company/templates/skills/mo-doan-chat/SKILL.md) | Đội vừa được duyệt hay thay đổi, hoặc phòng chưa có đoạn chat: CEO mở đoạn chat `Phòng <tên phòng>` dưới thư mục thương hiệu; đoạn chat phòng mở đoạn chat con cho thành viên |
| [`dua-doi-vao-viec`](../plugins/all1-company/templates/skills/dua-doi-vao-viec/SKILL.md) | Bước 4, 5 hoặc 6 trong tiến độ dựng công ty chưa XONG: bộ não còn trang chưa được chủ duyệt, một vai lõi chưa có loại việc nào lên nấc 3, hoặc đội chưa qua đủ 3 bài kiểm |
| [`lap-ke-hoach-muc-tieu`](../plugins/all1-company/templates/skills/lap-ke-hoach-muc-tieu/SKILL.md) | Chủ giao một mục tiêu hoặc một việc lớn cần từ hai vai trở lên, khi tới bước 7 chạy thử dây chuyền lõi 3 ngày, hoặc khi một mục tiêu đang chạy tới hạn hay đã xong hết việc và cần đóng |
| [`phoi-hop-doi`](../plugins/all1-company/templates/skills/phoi-hop-doi/SKILL.md) | Bất kỳ việc nào cần từ hai vai trở lên, không đợi chủ nhắc, khi một vai gửi câu hỏi cho vai khác, khi thành phẩm của vai trước làm vai sau không dùng được, khi hai vai làm lệch thông điệp ... |
| [`chon-va-cham-mo-hinh`](../plugins/all1-company/templates/skills/chon-va-cham-mo-hinh/SKILL.md) | Giao một phiếu việc cho nhân sự, khi một phiếu bị chấm dưới 8 điểm, khi soát đội hằng tuần, khi chủ hỏi mô hình nào đang dùng, có tốn quá không, hoặc đổi gói Claude |
| [`dieu-phoi-bang-viec`](../plugins/all1-company/templates/skills/dieu-phoi-bang-viec/SKILL.md) | Tới giờ chạy của lịch quet-bang-viec, khi bắt đầu một phiên làm việc, hoặc khi có phiếu việc KẸT, quá hạn, treo quá một ngày không ai cập nhật, chờ chấm chưa ai nhận, hay chờ chủ duyệt quá ... |
| [`bao-cao-dieu-hanh`](../plugins/all1-company/templates/skills/bao-cao-dieu-hanh/SKILL.md) | Tới giờ chạy của lịch bao-cao-ngay hoặc tong-ket-tuan, khi cuối ngày hay cuối tuần cần gửi chủ báo cáo, hoặc khi chủ hỏi tình hình công ty, việc đang tới đâu, hôm nay hay tuần này làm được ... |
| [`quan-tri-doi`](../plugins/all1-company/templates/skills/quan-tri-doi/SKILL.md) | Soát đội hằng tuần trong lịch tong-ket-tuan, khi xét nâng hoặc hạ nấc quyền của một vai, khi cần tạo, bật, tắt hoặc soát một lịch tự chạy, khi tới bước 9 của tiến độ dựng công ty, hoặc khi ... |
| [`vong-doi-skill`](../plugins/all1-company/templates/skills/vong-doi-skill/SKILL.md) | Có một lỗi cần học do chủ thấy, khách phản ánh hoặc bài bị chấm trượt, khi một việc đã lặp tới lần thứ ba mà chưa có skill, khi cần sửa một skill hay hồ sơ đang dùng, hoặc khi soát skill ... |
| [`tim-skill-bo-sung`](../plugins/all1-company/templates/skills/tim-skill-bo-sung/SKILL.md) | Một vai không làm được một loại việc vì thiếu skill hoặc thiếu công cụ, khi chủ hỏi có skill nào cho một việc cụ thể, khi vừa bật một vai mới, hoặc khi soát đội thấy một việc làm tay lặp ... |
| [`xuat-tai-lieu`](../plugins/all1-company/templates/skills/xuat-tai-lieu/SKILL.md) | Chủ cần một file Word, slide, Excel hoặc PDF dựng từ nội dung đã có trong bộ não hoặc từ thành phẩm đã duyệt, ví dụ báo cáo tuần, kế hoạch chiến dịch, bộ nhận diện, bảng giá, để in, trình ... |
| [`dong-bo-notion`](../plugins/all1-company/templates/skills/dong-bo-notion/SKILL.md) | Chủ đã kết nối Notion và muốn xem bộ não, bảng việc, đội ngũ trên Notion, khi chủ hỏi cách đưa công ty lên Notion, hoặc sau mỗi lượt quét bảng việc khi sổ đồng bộ ... |

### Trưởng phòng (dùng chung, 2 skill)

Vai nào được ghi là trưởng phòng trong bảng "Phòng ban" của `brain/doi-ngu/bots.md` thì dùng skill này.

| Skill | Dùng khi |
|---|---|
| [`truong-phong`](../plugins/all1-company/templates/skills/truong-phong/SKILL.md) | Trong đoạn chat của trưởng phòng: nhận phiếu phòng, chia phiếu con, nhắn thành viên, chấm, gộp kết quả trả CEO |
| [`nhan-vai`](../plugins/all1-company/templates/skills/nhan-vai/SKILL.md) | Chủ tự gõ `/nhan-vai <tên đoạn chat>` trong một phiên mới để biến phiên đó thành đoạn chat của đúng một nhân sự, ví dụ ＠[Nghiên cứu] |

## 3. Chiến lược và nghiên cứu

### Giữ chuẩn thương hiệu (vai `leader`, 6 skill)

| Skill | Dùng khi |
|---|---|
| [`chien-luoc-thuong-hieu`](../plugins/all1-company/templates/skills/chien-luoc-thuong-hieu/SKILL.md) | Trang thương hiệu còn ghi CHƯA DUYỆT hoặc còn chỗ chưa có dữ liệu, hoặc khi chủ đổi định vị, đổi tệp khách khiến định vị, giọng nói, từ cấm phải viết lại |
| [`tuyen-noi-dung`](../plugins/all1-company/templates/skills/tuyen-noi-dung/SKILL.md) | Trang tuyến nội dung còn trống hoặc còn CHƯA DUYỆT, khi lịch nội dung tuần không có căn cứ để chia tỉ lệ, hoặc khi bản đọc KPI cho thấy cần đổi hướng nội dung |
| [`ke-hoach-chien-dich`](../plugins/all1-company/templates/skills/ke-hoach-chien-dich/SKILL.md) | Một mục tiêu của chủ cần một chiến dịch gồm nhiều nội dung trên nhiều kênh trong 1 đến 6 tuần, và CEO cần một bản kế hoạch để từ đó tạo phiếu việc |
| [`cong-kiem-duyet`](../plugins/all1-company/templates/skills/cong-kiem-duyet/SKILL.md) | Leader là người chấm của một phiếu đang ở CHỜ CHẤM mà thành phẩm sẽ đưa ra ngoài: kịch bản, bài đăng, gói đăng, hình, câu trả lời khách |
| [`doc-pheu-kpi`](../plugins/all1-company/templates/skills/doc-pheu-kpi/SKILL.md) | Có báo cáo kênh mới hoặc khi tới mốc kiểm của một chiến dịch, và cần biết nên giữ, sửa hay dừng từng hướng nội dung dựa trên số thật |
| [`xu-ly-khung-hoang`](../plugins/all1-company/templates/skills/xu-ly-khung-hoang/SKILL.md) | Phiếu việc báo một sự việc có thể lan rộng: khách tố sản phẩm gây hại, doạ đưa lên mạng, bài chê được chia sẻ nhiều, báo chí hỏi, nội dung của thương hiệu bị chỉ trích, hoặc bảng phân loại ... |

### Nghiên cứu thị trường và đối thủ (vai `nghien-cuu`, 4 skill)

| Skill | Dùng khi |
|---|---|
| [`quet-noi-dau`](../plugins/all1-company/templates/skills/quet-noi-dau/SKILL.md) | Phiếu việc hoặc lịch quet-noi-dau yêu cầu tìm xem khách đang than gì, hỏi gì, vướng ở đâu quanh sản phẩm và ngành hàng |
| [`quet-xu-huong`](../plugins/all1-company/templates/skills/quet-xu-huong/SKILL.md) | Phiếu việc yêu cầu tìm xu hướng đang nổi mà thương hiệu có thể tham gia: chủ đề, dạng video, cách kể hoặc từ khoá đang được nhiều nơi làm theo |
| [`ho-so-doi-thu`](../plugins/all1-company/templates/skills/ho-so-doi-thu/SKILL.md) | Phiếu việc cần hồ sơ một đối thủ mà khách hay đem ra so sánh, khi hồ sơ một đối thủ trong trang đối thủ đã quá 30 ngày chưa cập nhật, hoặc khi chủ báo đối thủ vừa đổi giá, đổi thông điệp |
| [`chan-dung-khach-hang`](../plugins/all1-company/templates/skills/chan-dung-khach-hang/SKILL.md) | Bảng nỗi đau đã trỏ tới ít nhất 10 dòng trích dẫn mà mục chân dung của trang khách hàng còn trống hoặc đã quá 90 ngày chưa cập nhật, hoặc khi chủ đổi tệp khách |

## 4. Nội dung và hình ảnh

### Viết (vai `content`, 5 skill)

| Skill | Dùng khi |
|---|---|
| [`kich-ban-video-ngan`](../plugins/all1-company/templates/skills/kich-ban-video-ngan/SKILL.md) | Phiếu việc cần kịch bản cho một video dọc dưới 90 giây trên TikTok, Reels hoặc Shorts, kể cả clip quảng cáo ngắn |
| [`bai-dang-mang-xa-hoi`](../plugins/all1-company/templates/skills/bai-dang-mang-xa-hoi/SKILL.md) | Phiếu việc cần một bài đăng dạng chữ cho mạng xã hội, viết mới từ một nỗi đau của khách hoặc từ một kịch bản đã duyệt, chưa chia theo kênh |
| [`ngan-hang-hook`](../plugins/all1-company/templates/skills/ngan-hang-hook/SKILL.md) | Vừa viết xong câu mở đầu cần lưu lại, khi có báo cáo kênh hoặc file số liệu mới cần ghi kết quả cho câu đã đăng, hoặc khi phiếu việc yêu cầu đề xuất câu mở đầu cho một nỗi đau |
| [`tai-che-noi-dung`](../plugins/all1-company/templates/skills/tai-che-noi-dung/SKILL.md) | Phiếu việc yêu cầu biến một nội dung đã được chủ duyệt thành dạng khác: kịch bản video thành bài đăng, thành chữ cho ảnh nhiều trang, thành các câu trích ngắn, hoặc bài đăng thành kịch bản ... |
| [`bien-tap-giong-that`](../plugins/all1-company/templates/skills/bien-tap-giong-that/SKILL.md) | Một bản chữ tiếng Việt đã đủ dữ kiện nhưng đọc lên nghe như máy viết: sáo, đều đều, khen chung chung, mở đầu rào đón, kết bằng khẩu hiệu |

### Hình và video (vai `media`, 3 skill)

| Skill | Dùng khi |
|---|---|
| [`bo-nhan-dien-thuong-hieu`](../plugins/all1-company/templates/skills/bo-nhan-dien-thuong-hieu/SKILL.md) | Trang bộ nhận diện còn ghi CHƯA DUYỆT, khi thương hiệu chưa có logo, màu, phông chữ thống nhất, hoặc khi chủ vừa đưa logo, màu, phông mới cần ghi lại |
| [`video-mot-khung-hinh`](../plugins/all1-company/templates/skills/video-mot-khung-hinh/SKILL.md) | Phiếu việc giao một kịch bản bảng 4 cột đã được chủ duyệt, cần chuẩn bị để người thao tác dựng thành video dọc không lộ mặt theo khung cố định của bộ nhận diện |
| [`anh-bai-dang-banner`](../plugins/all1-company/templates/skills/anh-bai-dang-banner/SKILL.md) | Phiếu việc cần hình cho một bài đăng đã duyệt, ảnh bìa, ảnh nhiều trang hoặc banner, và người thao tác cần một bản mô tả đủ để tạo hình mà không phải hỏi lại |

## 5. Kênh và cộng đồng

### Chăm sóc mạng xã hội (vai `social`, 6 skill)

| Skill | Dùng khi |
|---|---|
| [`thiet-lap-kenh`](../plugins/all1-company/templates/skills/thiet-lap-kenh/SKILL.md) | Thương hiệu mở một kênh mới, khi trang kênh và tài nguyên còn trống, hoặc khi cần soát lại hồ sơ các kênh sau khi đổi thương hiệu hay bộ nhận diện |
| [`lich-noi-dung-tuan`](../plugins/all1-company/templates/skills/lich-noi-dung-tuan/SKILL.md) | Lịch tự chạy lich-noi-dung-tuan mở phiên vào cuối tuần, hoặc khi phiếu việc yêu cầu xếp lịch đăng cho tuần tới trên các kênh đang dùng |
| [`goi-dang-da-kenh`](../plugins/all1-company/templates/skills/goi-dang-da-kenh/SKILL.md) | Phiếu việc giao một nội dung đã duyệt, là bài gốc của Content hoặc video, hình đã có hướng dẫn dựng, và nội dung đó cần được chuẩn bị để đăng trên một hay nhiều kênh |
| [`phan-loai-binh-luan`](../plugins/all1-company/templates/skills/phan-loai-binh-luan/SKILL.md) | Có file bình luận hoặc tin nhắn mới trong brain/dau-vao/ và phiếu việc yêu cầu phân loại, hoặc khi người vận hành dán vào phiếu một bình luận cần xử lý gấp |
| [`bao-cao-kenh`](../plugins/all1-company/templates/skills/bao-cao-kenh/SKILL.md) | Tới kỳ báo cáo tuần của các kênh mạng xã hội, khi phiếu việc yêu cầu số liệu của một chiến dịch hoặc một nhóm bài đã đăng, hoặc khi leader cần số liệu kênh để đọc KPI |
| [`ban-giao-all1`](../plugins/all1-company/templates/skills/ban-giao-all1/SKILL.md) | Một phiếu việc đã có lời duyệt của chủ và thành phẩm cần được người vận hành thao tác trên ALL1 Browser để đăng bài, ALL1 WorkFlow để dựng clip hoặc hình, hay ALL1 Chat để nạp câu trả lời ... |

### Seeding minh bạch (bật khi cần) (vai `seeding`, 5 skill)

| Skill | Dùng khi |
|---|---|
| [`brief-nguoi-sang-tao`](../plugins/all1-company/templates/modules/seeding/skills/brief-nguoi-sang-tao/SKILL.md) | Chủ đã chốt hợp tác với một KOC, KOL, cộng tác viên hoặc một khách thật, và phiếu việc cần bản mô tả công việc để gửi cho đúng người đó trước khi họ làm nội dung |
| [`cham-soc-cong-dong`](../plugins/all1-company/templates/modules/seeding/skills/cham-soc-cong-dong/SKILL.md) | Có người hỏi, khen, chê hoặc khiếu nại về thương hiệu trong một nhóm cộng đồng không phải của thương hiệu, hoặc dưới bài của người đang hợp tác, và người vận hành đã để file bình luận vào ... |
| [`ke-hoach-seeding-minh-bach`](../plugins/all1-company/templates/modules/seeding/skills/ke-hoach-seeding-minh-bach/SKILL.md) | Phiếu việc cần một kế hoạch gieo thảo luận quanh một sản phẩm hoặc một chiến dịch ở các nhóm cộng đồng, bằng người thật có công khai quan hệ với thương hiệu |
| [`theo-doi-ket-qua-seeding`](../plugins/all1-company/templates/modules/seeding/skills/theo-doi-ket-qua-seeding/SKILL.md) | Một đợt seeding đã chạy xong, người vận hành đã để file số liệu seeding vào brain/dau-vao/, và phiếu việc cần biết từng người tham gia đáng mời lại, thử góc khác hay dừng |
| [`tuyen-koc-cong-tac-vien`](../plugins/all1-company/templates/modules/seeding/skills/tuyen-koc-cong-tac-vien/SKILL.md) | Kế hoạch seeding đã được chủ duyệt và phiếu việc cần một danh sách KOC, KOL hoặc cộng tác viên nên mời hợp tác, kèm lời mời nháp cho từng người |

## 6. Quảng cáo (bật khi cần)

### Facebook (vai `facebook-ads`, 4 skill)

| Skill | Dùng khi |
|---|---|
| [`bo-mau-quang-cao-facebook`](../plugins/all1-company/templates/modules/facebook-ads/skills/bo-mau-quang-cao-facebook/SKILL.md) | Kế hoạch quảng cáo Facebook đã được chủ duyệt và phiếu việc cần phần chữ của các mẫu quảng cáo, hoặc khi một mẫu đang chạy cần mẫu thay |
| [`de-xuat-ngan-sach-facebook`](../plugins/all1-company/templates/modules/facebook-ads/skills/de-xuat-ngan-sach-facebook/SKILL.md) | Bản đọc số quảng cáo Facebook đã được chấm và phiếu việc cần đề xuất tăng, giảm, dừng, bật lại hoặc chuyển tiền giữa các chiến dịch, nhóm quảng cáo, mẫu quảng cáo trên Facebook |
| [`doc-so-quang-cao-facebook`](../plugins/all1-company/templates/modules/facebook-ads/skills/doc-so-quang-cao-facebook/SKILL.md) | Người giữ tài khoản đã xuất file số liệu quảng cáo Facebook vào brain/dau-vao/ và phiếu việc cần biết chiến dịch nào giữ nguyên, chiến dịch nào chỉnh, thử thêm hoặc phải soát lại cách đo |
| [`ke-hoach-quang-cao-facebook`](../plugins/all1-company/templates/modules/facebook-ads/skills/ke-hoach-quang-cao-facebook/SKILL.md) | Phiếu việc cần kế hoạch cho một đợt quảng cáo trả tiền trên Facebook, gồm vị trí Instagram và Messenger chung tài khoản quảng cáo Meta, và chủ đã duyệt ngân sách cho đợt đó |

### TikTok (vai `tiktok-ads`, 4 skill)

| Skill | Dùng khi |
|---|---|
| [`bo-mau-quang-cao-tiktok`](../plugins/all1-company/templates/modules/tiktok-ads/skills/bo-mau-quang-cao-tiktok/SKILL.md) | Kế hoạch quảng cáo TikTok đã được chủ duyệt và phiếu việc cần xếp bộ mẫu quảng cáo video để người giữ tài khoản dựng, hoặc khi một video quảng cáo đang chạy đã mỏi và cần mẫu thay |
| [`de-xuat-ngan-sach-tiktok`](../plugins/all1-company/templates/modules/tiktok-ads/skills/de-xuat-ngan-sach-tiktok/SKILL.md) | Bản đọc số quảng cáo TikTok đã được chấm và phiếu việc cần đề xuất tăng, giảm, dừng, bật lại hoặc chuyển tiền giữa các chiến dịch, nhóm quảng cáo và video quảng cáo trên TikTok, kể cả dừng ... |
| [`doc-so-quang-cao-tiktok`](../plugins/all1-company/templates/modules/tiktok-ads/skills/doc-so-quang-cao-tiktok/SKILL.md) | Người giữ tài khoản đã xuất file số liệu quảng cáo TikTok vào brain/dau-vao/ và phiếu việc cần biết chiến dịch nào, video quảng cáo nào giữ nguyên, chỉnh, thay bằng video thử mới hoặc phải ... |
| [`ke-hoach-quang-cao-tiktok`](../plugins/all1-company/templates/modules/tiktok-ads/skills/ke-hoach-quang-cao-tiktok/SKILL.md) | Phiếu việc cần kế hoạch cho một đợt quảng cáo trả tiền chạy bằng tài khoản TikTok Ads, chủ đã duyệt ngân sách cho đợt đó, và kênh TikTok đã có số liệu video tự nhiên để chọn video đem chạy |

### Google (vai `google-ads`, 4 skill)

| Skill | Dùng khi |
|---|---|
| [`doc-so-quang-cao-google`](../plugins/all1-company/templates/modules/google-ads/skills/doc-so-quang-cao-google/SKILL.md) | Đã có file xuất số liệu Google Ads trong brain/dau-vao/ và phiếu việc cần biết chiến dịch tìm kiếm nào giữ, chỉnh, thử hay phải soát cách đo; hoặc khi cần đề xuất đổi ngân sách Google |
| [`ke-hoach-quang-cao-google`](../plugins/all1-company/templates/modules/google-ads/skills/ke-hoach-quang-cao-google/SKILL.md) | Danh sách từ khoá đã được chấm, chủ đã duyệt ngân sách quảng cáo Google, và phiếu việc cần kế hoạch cho một đợt quảng cáo tìm kiếm: tiền chia cho nhóm ý định nào, chiến dịch nào, dẫn tới ... |
| [`mau-quang-cao-tim-kiem`](../plugins/all1-company/templates/modules/google-ads/skills/mau-quang-cao-tim-kiem/SKILL.md) | Kế hoạch quảng cáo Google đã được chủ duyệt và phiếu việc cần mẫu quảng cáo tìm kiếm cho từng nhóm quảng cáo: các tiêu đề ngắn, mô tả và đường dẫn hiển thị để nền tảng tự ghép |
| [`nghien-cuu-tu-khoa`](../plugins/all1-company/templates/modules/google-ads/skills/nghien-cuu-tu-khoa/SKILL.md) | Phiếu việc cần danh sách từ khoá cho quảng cáo tìm kiếm Google, xếp theo ý định của người tìm, trước khi lập kế hoạch hoặc viết mẫu quảng cáo; hoặc khi có báo cáo cụm từ tìm kiếm mới và cần ... |

## 7. Bán hàng và sản phẩm (bật khi cần)

### Sale và chăm sóc khách (vai `sale-cskh`, 5 skill)

| Skill | Dùng khi |
|---|---|
| [`bao-cao-hoi-thoai`](../plugins/all1-company/templates/modules/sale-cskh/skills/bao-cao-hoi-thoai/SKILL.md) | Phiếu việc cần biết trong một kỳ khách đã nhắn những gì, hỏi gì nhiều, từ chối vì đâu và khâu trả lời đang vướng ở chỗ nào, dựa trên các file tin nhắn người vận hành ALL1 Chat để trong ... |
| [`bo-cau-hoi-thuong-gap`](../plugins/all1-company/templates/modules/sale-cskh/skills/bo-cau-hoi-thuong-gap/SKILL.md) | Phiếu việc cần biết khách đang hỏi những gì trong tin nhắn và câu nào chưa có câu trả lời được chủ duyệt, hoặc khi cần một bộ câu hỏi kèm câu trả lời đã duyệt để nạp cho ALL1 Chat, hoặc khi ... |
| [`chuyen-khieu-nai`](../plugins/all1-company/templates/modules/sale-cskh/skills/chuyen-khieu-nai/SKILL.md) | Một tin nhắn của khách có khiếu nại, yêu cầu hoàn tiền, đổi trả, báo hàng lỗi, nhắc tới sức khoẻ hay an toàn, hoặc doạ đăng bài tố, và cần một bản tóm tắt để chủ quyết |
| [`kich-ban-tu-van-chot-don`](../plugins/all1-company/templates/modules/sale-cskh/skills/kich-ban-tu-van-chot-don/SKILL.md) | Phiếu việc cần một kịch bản trả lời tin nhắn riêng của khách, đi từ lúc khách nhắn câu đầu tiên tới lúc chốt đơn hoặc chuyển cho người thật, để người vận hành và ALL1 Chat dùng |
| [`xu-ly-phan-doi`](../plugins/all1-company/templates/modules/sale-cskh/skills/xu-ly-phan-doi/SKILL.md) | Báo cáo hội thoại hoặc file tin nhắn cho thấy khách hay từ chối mua bằng vài lý do lặp lại, ví dụ chê đắt, sợ không hợp, để suy nghĩ thêm, và phiếu việc cần câu gỡ cho từng lý do |

### Sản phẩm và đào tạo (vai `san-pham-dao-tao`, 5 skill)

| Skill | Dùng khi |
|---|---|
| [`bang-gia-va-chinh-sach`](../plugins/all1-company/templates/modules/san-pham-dao-tao/skills/bang-gia-va-chinh-sach/SKILL.md) | Chủ đã chốt hoặc đổi một giá, một chính sách, một khuyến mãi và cần ghi vào trang sản phẩm; hoặc khi cần một bảng giá một trang chép từ trang sản phẩm |
| [`cau-hoi-thuong-gap-nhap`](../plugins/all1-company/templates/modules/san-pham-dao-tao/skills/cau-hoi-thuong-gap-nhap/SKILL.md) | Bảng câu hỏi chưa có câu trả lời được duyệt ở cuối trang FAQ có câu hỏi về sản phẩm, giá hoặc chính sách và cần câu trả lời nháp để chủ duyệt |
| [`dong-goi-san-pham`](../plugins/all1-company/templates/modules/san-pham-dao-tao/skills/dong-goi-san-pham/SKILL.md) | Phiếu việc cần phương án gộp các sản phẩm đang bán thành gói, combo hoặc gói đăng ký để chủ chọn và chốt giá |
| [`tai-lieu-cho-nguoi-ban`](../plugins/all1-company/templates/modules/san-pham-dao-tao/skills/tai-lieu-cho-nguoi-ban/SKILL.md) | Người bán, cộng tác viên hoặc người vận hành ALL1 Chat cần một trang để nói đúng về một sản phẩm |
| [`van-hanh-gian-hang-san`](../plugins/all1-company/templates/modules/san-pham-dao-tao/skills/van-hanh-gian-hang-san/SKILL.md) | Thương hiệu bán trên sàn như Shopee, TikTok Shop, Lazada và cần soát trang sản phẩm trên sàn so với bộ não, chuẩn bị một đợt khuyến mãi của sàn, hoặc soạn câu trả lời cho đánh giá của khách |

## 8. Số liệu và hệ thống (bật khi cần)

### Số liệu và ngân sách (vai `so-lieu`, 4 skill)

| Skill | Dùng khi |
|---|---|
| [`bang-chi-phi-va-hieu-qua`](../plugins/all1-company/templates/modules/so-lieu/skills/bang-chi-phi-va-hieu-qua/SKILL.md) | Cần biết trong một kỳ mỗi kênh đã chi bao nhiêu và thu về bao nhiêu, sau khi bản đối soát doanh thu của cùng kỳ đã được chấm |
| [`canh-bao-lech-ngan-sach`](../plugins/all1-company/templates/modules/so-lieu/skills/canh-bao-lech-ngan-sach/SKILL.md) | Đang giữa kỳ và cần biết chi tiêu có đi lệch ngân sách chủ đã duyệt không, hoặc có khoản chi nào nằm ngoài ngân sách |
| [`doi-soat-doanh-thu`](../plugins/all1-company/templates/modules/so-lieu/skills/doi-soat-doanh-thu/SKILL.md) | Cần con số doanh thu thật của một kỳ từ file đơn hàng, hoặc cần kiểm một con số doanh thu do vai khác hay nền tảng đưa ra |
| [`tinh-chi-tieu-nguoc`](../plugins/all1-company/templates/modules/so-lieu/skills/tinh-chi-tieu-nguoc/SKILL.md) | Chủ đã có một mục tiêu doanh thu và cần biết phải có bao nhiêu đơn, bao nhiêu khách hỏi, và được chi tối đa bao nhiêu cho một đơn, tính từ số thật của các kỳ trước |

### Kỹ thuật (vai `tech`, 4 skill)

| Skill | Dùng khi |
|---|---|
| [`de-xuat-tu-dong-hoa`](../plugins/all1-company/templates/modules/tech/skills/de-xuat-tu-dong-hoa/SKILL.md) | Một việc làm tay lặp lại nhiều lần và chủ muốn biết có tự động được không, tốn gì, rủi ro gì |
| [`huong-dan-ket-noi`](../plugins/all1-company/templates/modules/tech/skills/huong-dan-ket-noi/SKILL.md) | Chủ muốn tự nối một công cụ vào công ty, ví dụ Notion hoặc công cụ quảng cáo chính thức của một nền tảng, và cần hướng dẫn từng bước để tự cài, tự kiểm, tự gỡ |
| [`so-do-cong-cu`](../plugins/all1-company/templates/modules/tech/skills/so-do-cong-cu/SKILL.md) | Cần một bức tranh công ty đang dùng công cụ gì, dữ liệu đi từ đâu tới đâu, ai chuyển, và khâu nào đang làm tay |
| [`soat-cau-hinh`](../plugins/all1-company/templates/modules/tech/skills/soat-cau-hinh/SKILL.md) | Hệ thống chạy lạ, ví dụ một vai không nhận việc, lịch không chạy, app hỏi quyền liên tục, hoặc khi CEO cần soát kỹ thuật các file cấu hình của công ty |

## 9. Web và dựng video (bật khi cần)

### Web và tìm kiếm địa phương (vai `web-seo`, 7 skill)

| Skill | Dùng khi |
|---|---|
| [`dung-trang-dich`](../plugins/all1-company/templates/modules/web-seo/skills/dung-trang-dich/SKILL.md) | Kế hoạch trang đã được chủ chọn hướng, chữ của trang đã được duyệt, và phiếu việc cần file HTML của trang đó |
| [`ho-so-google-doanh-nghiep`](../plugins/all1-company/templates/modules/web-seo/skills/ho-so-google-doanh-nghiep/SKILL.md) | Thương hiệu có hoặc sắp có hồ sơ doanh nghiệp trên Google (Google Business Profile) và phiếu việc cần soát hồ sơ đó, so với doanh nghiệp cùng khu vực, hoặc cần bài đăng Google cho tháng tới |
| [`ke-hoach-trang-dich`](../plugins/all1-company/templates/modules/web-seo/skills/ke-hoach-trang-dich/SKILL.md) | Phiếu việc cần một trang đích hoặc trang giới thiệu mới cho thương hiệu và chưa có kế hoạch trang nào được chủ chọn |
| [`lam-moi-trang-hien-co`](../plugins/all1-company/templates/modules/web-seo/skills/lam-moi-trang-hien-co/SKILL.md) | Thương hiệu đã có một trang web của chính mình và phiếu việc cần báo cáo tình trạng trang đó, hoặc cần bản chỉnh nhẹ hay bản làm lại theo mức chủ đã chọn |
| [`seo-co-ban-trang-thuong-hieu`](../plugins/all1-company/templates/modules/web-seo/skills/seo-co-ban-trang-thuong-hieu/SKILL.md) | Một trang của thương hiệu sắp đưa lên mạng hoặc đang chạy mà chưa có thẻ tiêu đề, thẻ mô tả, dữ liệu có cấu trúc cho doanh nghiệp địa phương, hoặc khi tên, địa chỉ, điện thoại ghi mỗi nơi ... |
| [`soat-trang-truoc-khi-dang`](../plugins/all1-company/templates/modules/web-seo/skills/soat-trang-truoc-khi-dang/SKILL.md) | Một file trang HTML của thương hiệu đã dựng xong và phiếu việc cần một lượt soát trước khi xin chủ duyệt đưa lên mạng |
| [`xin-va-tra-loi-danh-gia`](../plugins/all1-company/templates/modules/web-seo/skills/xin-va-tra-loi-danh-gia/SKILL.md) | Thương hiệu cần cách xin đánh giá Google từ khách thật sau khi mua, hoặc có đánh giá chưa được trả lời và người vận hành đã xuất chúng vào đầu vào |

### Sản xuất video trên máy (vai `san-xuat`, 3 skill)

| Skill | Dùng khi |
|---|---|
| [`chuan-bi-hinh`](../plugins/all1-company/templates/modules/san-xuat/skills/chuan-bi-hinh/SKILL.md) | Phiếu việc giao bảng mô tả hình của một video đã qua chấm chéo, trong đó mới có mô tả hoặc đường dẫn ảnh gốc, và cần các file hình thật đúng cỡ ô hình cùng bảng nguồn và quyền dùng trước ... |
| [`doc-loi-tieng-viet`](../plugins/all1-company/templates/modules/san-xuat/skills/doc-loi-tieng-viet/SKILL.md) | Phiếu việc giao file lời đọc đã tách câu của một video mà kịch bản đã có lời duyệt của chủ, cần file giọng đọc thật và phụ đề có mốc giờ theo đúng giọng đó trước khi dựng |
| [`dung-video-khung-doc`](../plugins/all1-company/templates/modules/san-xuat/skills/dung-video-khung-doc/SKILL.md) | Một video dọc không lộ mặt đã có đủ giọng đọc thật, phụ đề khớp giọng, các file hình và hướng dẫn dựng đều qua chấm chéo, và phiếu việc cần file MP4 1080 × 1920 theo khung cố định của bộ ... |
