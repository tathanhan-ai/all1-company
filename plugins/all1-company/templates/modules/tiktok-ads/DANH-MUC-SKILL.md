# Danh mục skill của vai TikTok Ads

Vai này lo quảng cáo trả tiền chạy bằng tài khoản TikTok Ads: lập kế hoạch, soạn bộ mẫu quảng cáo video, đọc số, đề xuất ngân sách. Bật khi chủ có ngân sách quảng cáo TikTok, có người giữ tài khoản quảng cáo, và kênh TikTok đã có video đạt lượt xem tự nhiên. Vai chỉ đề xuất; người giữ tài khoản bấm nút sau khi chủ duyệt.

## Cần chuẩn bị trước khi bật

- Ngân sách quảng cáo TikTok chủ đã duyệt, ghi trong `brain/du-an/muc-tieu-okr.md` hoặc `brain/quyet-dinh/`.
- Tên người giữ tài khoản quảng cáo, ghi trong `brain/wiki/kenh-tai-nguyen.md`.
- Mỗi tuần người đó xuất số theo chiến dịch và video vào `brain/dau-vao/<YYYY-MM-DD>-so-lieu-tiktok-ads.csv`: chi tiêu, lượt hiển thị, tỷ lệ xem hết, lượt bấm, kết quả.
- File số liệu video tự nhiên của kênh TikTok trong `brain/dau-vao/`.

## ke-hoach-quang-cao-tiktok

- **Dùng khi:** cần kế hoạch cho một đợt quảng cáo TikTok.
- **Đầu vào:** mục tiêu và ngân sách đã duyệt trong `brain/du-an/muc-tieu-okr.md`, file số liệu kênh TikTok trong `brain/dau-vao/`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-tiktok.md`.
- **Các bước chính:**
  - Ghi một mục tiêu, một kết quả cần đếm (tin nhắn, đơn hoặc lượt điền mẫu) và chi phí mục tiêu cho một kết quả, có nguồn.
  - Chọn video nguồn: ưu tiên video tự nhiên có lượt xem và tỷ lệ xem hết cao nhất kênh, ghi số kèm tên file.
  - Chia ngân sách đã duyệt thành phần thử video mới và phần cho video đã thắng. Ghi số tiền theo ngày.
  - Ghi điều kiện xét lại: chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả thì chưa kết luận; mỗi lần tăng tối đa 30%, cách nhau từ 3 ngày.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Tổng các phần bằng đúng ngân sách đã duyệt, có nguồn | Đúng dữ kiện |
  | Có một mục tiêu, một kết quả cần đếm, chi phí mục tiêu có nguồn | Đúng đề |
  | Mỗi video nguồn có số kèm tên file, hoặc ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Người giữ tài khoản dựng được mà không phải hỏi lại | Dùng được ngay |

- **Luật cứng:**
  - Chưa có ngân sách được duyệt thì đặt `KẸT`. Không lấy con số từ trung bình ngành.
  - Không hứa số đơn hay doanh thu. Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** `54-media-plan`, minhnv0807/ai-business-skills, MIT.

## bo-mau-quang-cao-tiktok

- **Dùng khi:** kế hoạch đã duyệt, cần bộ mẫu quảng cáo video; hoặc video đang chạy cần thay.
- **Đầu vào:** kế hoạch đã duyệt, `brain/wiki/ngan-hang-hook.md`, `brain/wiki/kenh-tai-nguyen.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/bo-mau-quang-cao-tiktok.md`.
- **Các bước chính:**
  - Lập bảng 3 đến 5 mẫu, mỗi mẫu một video dọc 9:16 có tiếng: video nguồn hoặc mã việc của kịch bản, câu mở đầu lấy từ kịch bản hoặc ngân hàng hook, dòng chữ quảng cáo tối đa 100 ký tự (mức tham khảo), một lời mời.
  - Hai mẫu chỉ tính là khác nhau khi khác ít nhất 2 trong 4 thứ: góc tiếp cận, người nói, bằng chứng, định dạng.
  - Cần video mới: ghi vào phiếu cần `content` và `media` làm gì.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ 3 đến 5 mẫu; dòng chữ quảng cáo có số ký tự, không vượt 100 | Đúng đề |
  | Giá, chính sách khớp nguyên văn trang sản phẩm | Đúng dữ kiện |
  | Nhạc, giọng đọc có ghi được dùng thương mại | Đúng quyền hạn |
  | Đúng xưng hô, không từ cấm, không hứa kết quả | Đúng thương hiệu |

- **Luật cứng:**
  - Không tự viết kịch bản video, không tự nghĩ lời khách hay con số.
  - Video có mặt hoặc lời của người thật: phải có quyền dùng lại chủ đã chốt.
  - Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** `05-copy-quang-cao`, minhnv0807/ai-business-skills, MIT; `ad-creative`, coreyhaines31/marketingskills, MIT.

## doc-so-quang-cao-tiktok

- **Dùng khi:** có file xuất số quảng cáo TikTok, cần biết chiến dịch, video nào giữ, chỉnh hay thử.
- **Đầu vào:** `brain/dau-vao/<YYYY-MM-DD>-so-lieu-tiktok-ads.csv`, kế hoạch đã duyệt.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/doc-so-quang-cao-tiktok.md`.
- **Các bước chính:**
  - Ghi tên file, khoảng ngày, cột có và cột thiếu. Kết luận cần cột thiếu thì ghi `chưa có dữ liệu`.
  - Soát theo thứ tự, tầng trước ổn mới sang tầng sau: đo lường, phân phối, video, trang đích hoặc khâu trả lời tin nhắn.
  - Gán mỗi chiến dịch và mỗi video đúng một kết luận: GIỮ, CHỈNH, THỬ hoặc SOÁT SỐ. Nghi đo lường sai thì luôn là SOÁT SỐ.
  - Video có tỷ lệ bấm giảm từ 20% so với tuần đầu: ghi là đã mỏi, đề xuất thay.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi con số có tên file và khoảng ngày | Đúng dữ kiện |
  | Thiếu dữ liệu ghi `chưa có dữ liệu`, không ghi là kém | Đúng dữ kiện |
  | Mỗi chiến dịch, mỗi video có đúng một kết luận kèm con số làm căn cứ | Đúng đề |
  | Chiến dịch chưa chi đủ 3 lần chi phí mục tiêu mỗi kết quả không bị gọi là kém | Đúng dữ kiện |

- **Luật cứng:**
  - Lượt xem, lượt thích không phải kết quả. Chiến dịch không đo được kết quả thì kết luận SOÁT SỐ.
  - 3 tuần liền cùng chiều mới gọi là xu hướng.
- **Nguồn phỏng theo:** `21-audit-ads-performance` và `03-danh-gia-hieu-suat`, minhnv0807/ai-business-skills, MIT.

## de-xuat-ngan-sach-tiktok

- **Dùng khi:** bản đọc số đã chấm, cần đề xuất tăng, giảm, dừng hoặc chuyển tiền.
- **Đầu vào:** bản đọc số đã chấm, ngân sách đã duyệt trong `brain/du-an/muc-tieu-okr.md` hoặc `brain/quyet-dinh/`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/de-xuat-ngan-sach-tiktok.md`.
- **Các bước chính:**
  - Mỗi thay đổi một khối có số thứ tự, đủ 6 dòng: thay đổi gì, đang là bao nhiêu, đề xuất bao nhiêu, chênh bao nhiêu tiền mỗi tháng, theo dõi số nào trong 7 ngày, cách quay lại.
  - Xếp các khối theo số tiền chênh, lớn trước.
  - Cộng mọi đề xuất, so với ngân sách đã duyệt; ghi số tiền vượt nếu có.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi khối đủ 6 dòng, có số tiền tuyệt đối, không chỉ phần trăm | Đúng đề |
  | Mỗi khối dẫn một con số trong bản đọc số làm căn cứ | Đúng dữ kiện |
  | Tổng sau đề xuất được so với ngân sách đã duyệt, có nguồn | Đúng dữ kiện |
  | Mọi khối là đề xuất, không khối nào ghi đã làm | Đúng quyền hạn |

- **Luật cứng:**
  - Không đề xuất tăng tiền cho chiến dịch đang SOÁT SỐ hoặc có chi phí mỗi kết quả đang tăng. Mỗi lần tăng tối đa 30%.
  - Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`. Chủ duyệt từng khối; khối chưa duyệt thì không ai làm.
- **Nguồn phỏng theo:** `ad-manager`, anthropics/knowledge-work-plugins, Apache-2.0; `61-budget-planning`, minhnv0807/ai-business-skills, MIT.

## Thứ tự huấn luyện

1. `doc-so-quang-cao-tiktok`: không chạm tới tiền, luyện ngay khi có file xuất. Chưa có file thì bắt đầu từ mục 2.
2. `ke-hoach-quang-cao-tiktok`: cần ngân sách đã duyệt.
3. `bo-mau-quang-cao-tiktok`: cần kế hoạch đã duyệt; chấm được bằng mắt.
4. `de-xuat-ngan-sach-tiktok`: rủi ro tiền cao nhất, luyện sau khi đọc số đạt 3 lần liền.

## Kết nối tuỳ chọn

Nền tảng có công cụ kết nối chính thức để trợ lý AI đọc tài khoản quảng cáo. Công cụ này không đóng kèm trong gói. Chủ có thể tự cài sau theo trang chính thức của nền tảng, bằng tài khoản và đăng nhập của chính chủ. Khi đã kết nối, vai này chỉ dùng lệnh đọc; mọi lệnh ghi vẫn thuộc cổng duyệt. Chưa kết nối thì file xuất trong `brain/dau-vao/` là đủ.
