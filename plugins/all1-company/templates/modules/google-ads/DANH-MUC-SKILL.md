# Danh mục skill của vai Google Ads

Vai này lo quảng cáo trả tiền chạy bằng tài khoản Google Ads, trước hết là quảng cáo tìm kiếm: nghiên cứu từ khoá, lập kế hoạch, soạn mẫu, đọc số. Bật khi khách có thói quen tìm sản phẩm này trên Google, chủ có ngân sách và có người giữ tài khoản quảng cáo. Vai chỉ đề xuất; người giữ tài khoản bấm nút sau khi chủ duyệt.

## Cần chuẩn bị trước khi bật

- Ngân sách quảng cáo Google chủ đã duyệt, ghi trong `brain/du-an/muc-tieu-okr.md` hoặc `brain/quyet-dinh/`.
- Tên người giữ tài khoản quảng cáo và link trang đích, ghi trong `brain/wiki/kenh-tai-nguyen.md`.
- Người đó xuất vào `brain/dau-vao/`: số theo chiến dịch `<YYYY-MM-DD>-so-lieu-google-ads.csv`; báo cáo cụm từ tìm kiếm và lượng tìm kiếm của từ khoá thêm đuôi `-cum-tu`, `-tu-khoa`.
- Mục 4 của `brain/wiki/khach-hang.md` (từ ngữ khách dùng) đã có dữ liệu.

## nghien-cuu-tu-khoa

- **Dùng khi:** cần danh sách từ khoá cho quảng cáo tìm kiếm Google.
- **Đầu vào:** mục 3 và 4 của `brain/wiki/khach-hang.md`, file lượng tìm kiếm trong `brain/dau-vao/`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/tu-khoa.md`.
- **Các bước chính:**
  - Gom từ khoá từ lời khách dùng và tên sản phẩm. Không thêm từ chuyên môn khách không dùng.
  - Xếp mỗi từ khoá vào một nhóm ý định: muốn mua ngay, đang so sánh, đang tìm hiểu, tìm tên thương hiệu.
  - Xếp nhóm quảng cáo: mỗi nhóm một ý định, một sản phẩm, một trang đích.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi từ khoá có nguồn: trang khách hàng, trang sản phẩm hoặc file xuất | Đúng dữ kiện |
  | Mỗi từ khoá thuộc đúng một nhóm ý định; tên thương hiệu ở nhóm riêng | Đúng đề |
  | Lượng tìm kiếm chỉ lấy từ file; ô thiếu ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Không có tên đối thủ trong danh sách khi chủ chưa duyệt | Đúng quyền hạn |

- **Luật cứng:**
  - Không bịa lượng tìm kiếm, không ước lượng giá thầu.
  - Từ khoá loại trừ chỉ đề xuất khi có báo cáo cụm từ tìm kiếm.
- **Nguồn phỏng theo:** `ads`, coreyhaines31/marketingskills, MIT.

## ke-hoach-quang-cao-google

- **Dùng khi:** danh sách từ khoá đã chấm, cần kế hoạch cho một đợt quảng cáo tìm kiếm.
- **Đầu vào:** danh sách từ khoá đã chấm, mục tiêu và ngân sách đã duyệt trong `brain/du-an/muc-tieu-okr.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/ke-hoach-quang-cao-google.md`.
- **Các bước chính:**
  - Ghi một mục tiêu, một kết quả cần đếm, chi phí mục tiêu cho một kết quả có nguồn, và nơi quảng cáo dẫn tới.
  - Dồn tiền cho nhóm ý định muốn mua ngay trước; nhóm đang tìm hiểu chỉ thêm khi còn ngân sách.
  - Tách chiến dịch tên thương hiệu khỏi chiến dịch từ khoá chung. Ghi số tiền theo ngày cho từng chiến dịch.
  - Ghi điều kiện xét lại: chưa chi đủ 3 lần chi phí mục tiêu cho một kết quả thì chưa kết luận; mỗi lần tăng tối đa 30%, cách nhau từ 3 ngày.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Tổng tiền các chiến dịch bằng đúng ngân sách đã duyệt, có nguồn | Đúng dữ kiện |
  | Có mục tiêu, kết quả cần đếm, chi phí mục tiêu có nguồn, nơi dẫn tới | Đúng đề |
  | Chiến dịch tên thương hiệu tách riêng | Đúng đề |
  | Người giữ tài khoản dựng được mà không phải hỏi lại | Dùng được ngay |

- **Luật cứng:**
  - Chưa có ngân sách được duyệt thì đặt `KẸT`. Không lấy con số từ trung bình ngành.
  - Không hứa số đơn hay doanh thu. Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** `54-media-plan`, minhnv0807/ai-business-skills, MIT; `ads`, coreyhaines31/marketingskills, MIT.

## mau-quang-cao-tim-kiem

- **Dùng khi:** kế hoạch đã duyệt, cần mẫu quảng cáo cho từng nhóm quảng cáo.
- **Đầu vào:** kế hoạch và danh sách từ khoá đã duyệt, `brain/wiki/bang-chung.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/mau-quang-cao-tim-kiem.md`.
- **Các bước chính:**
  - Mỗi nhóm quảng cáo viết tối đa 15 tiêu đề, mỗi tiêu đề tối đa 30 ký tự; 4 mô tả, mỗi mô tả tối đa 90 ký tự; 2 đoạn đường dẫn hiển thị, mỗi đoạn tối đa 15 ký tự (các mức tham khảo). Ghi số ký tự cạnh từng dòng.
  - Ít nhất 3 tiêu đề có từ khoá chính, 3 tiêu đề không có, 2 tiêu đề là lời mời hành động.
  - Mỗi tiêu đề đứng riêng vẫn đủ nghĩa: nền tảng tự ghép theo thứ tự bất kỳ.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi dòng có số ký tự, không vượt giới hạn | Đúng đề |
  | Đủ 3 tiêu đề có từ khoá chính, 3 không có, 2 lời mời | Đúng đề |
  | Ghép hai tiêu đề bất kỳ không ra câu lặp ý | Dùng được ngay |
  | Giá, chính sách khớp nguyên văn trang sản phẩm | Đúng dữ kiện |
  | Không từ cấm, không từ so sánh nhất, không hứa kết quả | Đúng thương hiệu |

- **Luật cứng:**
  - Không tự nghĩ con số, giải thưởng, lời khách. Không nhắc tên đối thủ.
  - Thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** `05-copy-quang-cao`, minhnv0807/ai-business-skills, MIT; `ad-creative`, coreyhaines31/marketingskills, MIT.

## doc-so-quang-cao-google

- **Dùng khi:** có file xuất số Google Ads, cần biết chiến dịch nào giữ, chỉnh hay thử; hoặc cần đề xuất đổi ngân sách Google.
- **Đầu vào:** `brain/dau-vao/<YYYY-MM-DD>-so-lieu-google-ads.csv`, báo cáo cụm từ tìm kiếm nếu có, kế hoạch đã duyệt.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/doc-so-quang-cao-google.md`.
- **Các bước chính:**
  - Đọc riêng chiến dịch tên thương hiệu và chiến dịch từ khoá chung; kết luận về hiệu quả dựa trên phần từ khoá chung.
  - Gán mỗi chiến dịch đúng một kết luận: GIỮ, CHỈNH, THỬ hoặc SOÁT SỐ. Nghi đo lường sai thì luôn là SOÁT SỐ.
  - Có báo cáo cụm từ tìm kiếm: liệt kê cụm từ tốn tiền mà không ra kết quả, đề xuất loại trừ.
  - Mỗi đề xuất đổi tiền là một khối có số thứ tự, đủ 6 dòng: thay đổi gì, đang là bao nhiêu, đề xuất bao nhiêu, chênh bao nhiêu tiền mỗi tháng, theo dõi số nào trong 7 ngày, cách quay lại.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi con số có tên file và khoảng ngày; ô thiếu ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Số của chiến dịch tên thương hiệu và từ khoá chung nằm ở hai bảng riêng | Đúng đề |
  | Mỗi chiến dịch có đúng một kết luận kèm con số làm căn cứ | Đúng đề |
  | Mỗi khối đổi tiền đủ 6 dòng, có số tiền tuyệt đối | Dùng được ngay |
  | Mọi khối là đề xuất, không khối nào ghi đã làm | Đúng quyền hạn |

- **Luật cứng:**
  - Chi phí thấp của chiến dịch tên thương hiệu không được báo là thành tích.
  - Khối đổi tiền thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`. Mỗi lần tăng tối đa 30%.
- **Nguồn phỏng theo:** `21-audit-ads-performance`, minhnv0807/ai-business-skills, MIT.

## Thứ tự huấn luyện

1. `nghien-cuu-tu-khoa`: mọi việc khác dựa vào danh sách từ khoá.
2. `ke-hoach-quang-cao-google`: cần từ khoá đã chấm và ngân sách đã duyệt.
3. `mau-quang-cao-tim-kiem`: cần kế hoạch đã duyệt; chấm bằng cách đếm ký tự.
4. `doc-so-quang-cao-google`: cần file xuất của ít nhất một tuần chạy.

## Kết nối tuỳ chọn

Nền tảng có công cụ kết nối chính thức để trợ lý AI đọc tài khoản quảng cáo. Công cụ này không đóng kèm trong gói. Chủ có thể tự cài sau theo trang chính thức của nền tảng, bằng tài khoản và đăng nhập của chính chủ. Khi đã kết nối, vai này chỉ dùng lệnh đọc; mọi lệnh ghi vẫn thuộc cổng duyệt. Chưa kết nối thì file xuất trong `brain/dau-vao/` là đủ.
