# Danh mục skill của vai Facebook Ads

Vai này lo quảng cáo trả tiền chạy bằng tài khoản quảng cáo Meta (Facebook, gồm vị trí Instagram và Messenger): lập kế hoạch, soạn mẫu, đọc số, đề xuất ngân sách. Bật khi chủ có ngân sách quảng cáo hằng tháng và có người giữ tài khoản quảng cáo. Vai chỉ đề xuất. Đã nối tài khoản thì máy quảng cáo làm sau khi chủ duyệt (tắt, bật, ngân sách, giá thầu, dựng quảng cáo mời nhắn tin); chưa nối thì người giữ tài khoản bấm nút.

## Cần chuẩn bị trước khi bật

- Ngân sách quảng cáo Facebook chủ đã duyệt, ghi trong `campaigns/muc-tieu-okr.md` hoặc `quyet-dinh/`.
- Tên người giữ tài khoản quảng cáo, ghi trong `wiki/kenh-tai-nguyen.md`.
- Chưa nối tài khoản quảng cáo với văn phòng: mỗi tuần người đó xuất số theo chiến dịch và mẫu quảng cáo vào `dau-vao/<YYYY-MM-DD>-so-lieu-facebook-ads.csv`: chi tiêu, lượt hiển thị, lượt bấm, kết quả.

## chuan-bi-business-meta

- **Dùng khi:** chủ vừa bấm "Nhờ AI chuẩn bị" ở thẻ Quảng cáo Facebook trên web.
- **Đầu vào:** Chrome đã đăng nhập Facebook của chủ, tên shop và Trang trong `wiki/`.
- **Đầu ra:** ứng dụng Business, người dùng hệ thống, tài sản đã giao, hộp Tạo mã mở sẵn; tin báo CEO.
- **Luật cứng:**
  - Không bấm tạo mã, không đọc hay chép mã truy cập.
  - Hỏi chủ trước mỗi lần tạo hay lưu. Hook chỉ cho bấm trong 2 giờ sau lời nhờ của chủ.

## van-hanh-quang-cao-facebook

- **Dùng khi:** cần đọc số chi tiết, tra mã, hay dựng, sửa, nhân bản, lưu trữ, xoá quảng cáo Meta qua máy quảng cáo.
- **Đầu vào:** `qc_tai_khoan` (quyền), `qc_doi_tuong`, nội dung đã duyệt.
- **Đầu ra:** đề nghị `qc_viec`, `qc_de_nghi`; số đọc bằng `qc_doc`; ghi vào phần Kết quả của phiếu.
- **Luật cứng:**
  - Mã sở thích, vị trí, pixel lấy từ `tra_cuu`, không đoán. Chữ quảng cáo đúng nguyên văn bản đã duyệt.
  - Không nói đã làm khi `qc_trang_thai` chưa báo `da_lam`.

## ke-hoach-quang-cao-facebook

- **Dùng khi:** cần kế hoạch cho một đợt quảng cáo Facebook.
- **Đầu vào:** mục tiêu và ngân sách đã duyệt trong `campaigns/muc-tieu-okr.md`, `wiki/khach-hang.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/ke-hoach-quang-cao-facebook.md`.
- **Các bước chính:**
  - Ghi một mục tiêu, một kết quả cần đếm (tin nhắn, đơn hoặc lượt điền mẫu) và chi phí mục tiêu cho một kết quả, có nguồn.
  - Chia ngân sách đã duyệt thành 3 phần: thử mẫu mới, mẫu đã thắng, nhắc lại người đã tương tác. Ghi số tiền theo ngày.
  - Xếp số chiến dịch, số nhóm quảng cáo; đối tượng từng nhóm lấy từ chân dung khách.
  - Ghi điều kiện xét lại: chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả thì chưa kết luận; mỗi lần tăng tối đa 30%, cách nhau từ 3 ngày.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Tổng các phần bằng đúng ngân sách đã duyệt, có nguồn | Đúng dữ kiện |
  | Có một mục tiêu, một kết quả cần đếm, chi phí mục tiêu có nguồn | Đúng đề |
  | Đối tượng từng nhóm trích từ chân dung khách | Đúng dữ kiện |
  | Người giữ tài khoản dựng được mà không phải hỏi lại | Dùng được ngay |

- **Luật cứng:**
  - Chưa có ngân sách được duyệt thì đặt `KẸT`. Không lấy con số từ trung bình ngành.
  - Không hứa số đơn hay doanh thu. Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** `54-media-plan`, minhnv0807/ai-business-skills, MIT.

## bo-mau-quang-cao-facebook

- **Dùng khi:** kế hoạch đã duyệt, cần phần chữ của quảng cáo; hoặc mẫu đang chạy cần thay.
- **Đầu vào:** kế hoạch đã duyệt, `wiki/khach-hang.md`, `wiki/bang-chung.md`.
- **Đầu ra:** `thanh-pham/<mã việc>/bo-mau-quang-cao-facebook.md`.
- **Các bước chính:**
  - Chọn 3 góc, mỗi góc từ một nỗi đau hoặc điều e ngại có câu nguyên văn của khách.
  - Mỗi góc viết 2 biến thể: dòng mở đầu tối đa 125 ký tự, phần thân, tiêu đề tối đa 40, mô tả tối đa 30 (các mức tham khảo), một lời mời, ghi chú hình hoặc video. Ghi số ký tự cạnh từng ô.
  - Hai mẫu chỉ tính là khác nhau khi khác ít nhất 2 trong 4 thứ: góc tiếp cận, người nói, bằng chứng, định dạng.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ 3 góc, 6 biến thể; không ô nào vượt giới hạn ký tự | Đúng đề |
  | Mỗi góc dẫn một câu nguyên văn của khách kèm nguồn | Đúng dữ kiện |
  | Giá, chính sách khớp nguyên văn trang sản phẩm | Đúng dữ kiện |
  | Bằng chứng là dòng ghi được dùng công khai | Đúng quyền hạn |
  | Đúng xưng hô, không từ cấm, không hứa kết quả | Đúng thương hiệu |

- **Luật cứng:**
  - Không tự nghĩ lời khách, con số, sự khan hiếm. Không có bằng chứng thì bỏ góc đó.
  - Không viết câu chỉ thẳng đặc điểm riêng tư của người xem như bệnh, ngoại hình, tiền bạc.
  - Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** `05-copy-quang-cao`, minhnv0807/ai-business-skills, MIT.

## doc-so-quang-cao-facebook

- **Dùng khi:** có file xuất số quảng cáo Facebook, cần biết chiến dịch nào giữ, chỉnh hay thử.
- **Đầu vào:** `dau-vao/<YYYY-MM-DD>-so-lieu-facebook-ads.csv`, kế hoạch đã duyệt.
- **Đầu ra:** `thanh-pham/<mã việc>/doc-so-quang-cao-facebook.md`.
- **Các bước chính:**
  - Ghi tên file, khoảng ngày, cột có và cột thiếu. Kết luận cần cột thiếu thì ghi `chưa có dữ liệu`.
  - Soát theo thứ tự, tầng trước ổn mới sang tầng sau: đo lường, phân phối, mẫu quảng cáo, trang đích hoặc khâu trả lời tin nhắn.
  - Gán mỗi chiến dịch đúng một kết luận: GIỮ, CHỈNH, THỬ hoặc SOÁT SỐ. Nghi đo lường sai thì luôn là SOÁT SỐ.
  - Mỗi kết luận CHỈNH chỉ đổi một thứ, có ngày xem lại sau 3 đến 7 ngày.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi con số có tên file và khoảng ngày | Đúng dữ kiện |
  | Thiếu dữ liệu ghi `chưa có dữ liệu`, không ghi là kém | Đúng dữ kiện |
  | Mỗi chiến dịch có đúng một kết luận kèm con số làm căn cứ | Đúng đề |
  | Chiến dịch chưa chi đủ 3 lần chi phí mục tiêu mỗi kết quả không bị gọi là kém | Đúng dữ kiện |

- **Luật cứng:**
  - 3 tuần liền cùng chiều mới gọi là xu hướng.
  - Lượt bấm không phải kết quả. Chiến dịch không đo được kết quả thì kết luận SOÁT SỐ.
- **Nguồn phỏng theo:** `21-audit-ads-performance` và `03-danh-gia-hieu-suat`, minhnv0807/ai-business-skills, MIT.

## de-xuat-ngan-sach-facebook

- **Dùng khi:** bản đọc số đã chấm, cần đề xuất tăng, giảm, dừng hoặc chuyển tiền.
- **Đầu vào:** bản đọc số đã chấm, ngân sách đã duyệt trong `campaigns/muc-tieu-okr.md` hoặc `quyet-dinh/`.
- **Đầu ra:** `thanh-pham/<mã việc>/de-xuat-ngan-sach-facebook.md`.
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

1. `doc-so-quang-cao-facebook`: không chạm tới tiền, luyện ngay khi có file xuất. Chưa có file thì bắt đầu từ mục 2.
2. `ke-hoach-quang-cao-facebook`: cần ngân sách đã duyệt.
3. `bo-mau-quang-cao-facebook`: cần kế hoạch đã duyệt; chấm được bằng mắt.
4. `de-xuat-ngan-sach-facebook`: rủi ro tiền cao nhất, luyện sau khi đọc số đạt 3 lần liền.

## Kết nối tuỳ chọn

Nền tảng có công cụ kết nối chính thức để trợ lý AI đọc tài khoản quảng cáo. Công cụ này không đóng kèm trong gói. Chủ có thể tự cài sau theo trang chính thức của nền tảng, bằng tài khoản và đăng nhập của chính chủ. Khi đã kết nối, vai này chỉ dùng lệnh đọc; mọi lệnh ghi vẫn thuộc cổng duyệt. Chưa kết nối thì file xuất trong `dau-vao/` là đủ.
