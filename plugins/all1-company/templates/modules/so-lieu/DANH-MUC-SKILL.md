# Danh mục skill của vai Số liệu & Ngân sách

Vai này giữ sổ: đối soát doanh thu, lập bảng chi phí và hiệu quả, tính ngược chỉ tiêu, cảnh báo chi lệch ngân sách. Bật khi đã có chi tiêu quảng cáo hoặc chủ cần đối soát doanh thu hằng tuần. Vai chỉ đọc số từ file trong `brain/dau-vao/`; cần người vận hành xuất file đơn hàng và file chi tiêu đều đặn.

## Cần chuẩn bị trước khi bật

- File đơn hàng của từng nơi bán: `brain/dau-vao/<YYYY-MM-DD>-don-hang-<kênh>.csv`, có mã đơn, ngày, số tiền, trạng thái thanh toán, đã che thông tin cá nhân.
- File chi tiêu quảng cáo: `brain/dau-vao/<YYYY-MM-DD>-so-lieu-<kênh>.csv`. Chi phí khác do chủ đưa vào, giữ tên gốc.
- Ngân sách chủ đã duyệt, ghi trong `brain/du-an/muc-tieu-okr.md` hoặc `brain/quyet-dinh/`.
- Chủ cho biết thế nào là tiền đã về với từng nơi bán, và giá vốn, phí từng đơn nếu muốn có điểm hoà vốn.
- File trên 300 dòng: người vận hành xuất thêm bản đã cộng theo ngày.

## doi-soat-doanh-thu

- **Dùng khi:** cần con số doanh thu thật của một kỳ, hoặc cần kiểm một con số doanh thu vai khác đưa ra.
- **Đầu vào:** các file `brain/dau-vao/<YYYY-MM-DD>-don-hang-<kênh>.csv` của kỳ.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/doi-soat-doanh-thu.md`.
- **Các bước chính:**
  - Ghi tên từng file, khoảng ngày, số dòng, cột có và cột thiếu.
  - Xếp mỗi đơn vào đúng một nhóm: đã có tiền về, chờ thanh toán, đã huỷ, đã hoàn. Đơn không rõ trạng thái xếp riêng, không tính.
  - Cộng doanh thu chỉ từ nhóm đã có tiền về, theo từng nơi bán; ghi số đơn đã cộng cạnh mỗi tổng.
  - Số nền tảng tự báo ghi ở cột riêng cạnh số đơn thật, kèm mức lệch. Không cộng, không lấy trung bình hai số.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi tổng có tên file, khoảng ngày, số đơn đã cộng | Đúng dữ kiện |
  | Doanh thu chỉ gồm đơn đã có tiền về | Đúng dữ kiện |
  | Đơn chờ thanh toán, huỷ, hoàn, không rõ trạng thái có số đếm riêng | Đúng đề |
  | Người chấm cộng lại một nơi bán bất kỳ ra đúng tổng | Dùng được ngay |
  | Không có tên thật, số điện thoại, địa chỉ của khách | Đúng quyền hạn |

- **Luật cứng:**
  - Đơn chờ thanh toán không phải doanh thu, kể cả khi khách hứa trả.
  - Lượt xem, lượt thích, số tin nhắn không quy đổi thành tiền.
  - Thiếu cột trạng thái thanh toán, hoặc file trên 300 dòng chưa có bản cộng theo ngày: đặt `KẸT`, không đoán.
- **Nguồn phỏng theo:** viết mới; cách đặt hai con số lệch nhau cạnh nhau xem `ad-manager`, anthropics/knowledge-work-plugins, Apache-2.0.

## bang-chi-phi-va-hieu-qua

- **Dùng khi:** cần biết mỗi kênh đã chi bao nhiêu và thu về bao nhiêu trong một kỳ.
- **Đầu vào:** bản đối soát doanh thu đã chấm của cùng kỳ, file chi tiêu trong `brain/dau-vao/`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/chi-phi-hieu-qua.md`.
- **Các bước chính:**
  - Mỗi kênh một dòng: chi, số đơn đã có tiền về, doanh thu, chi phí mỗi đơn, doanh thu trên mỗi đồng chi.
  - Chỉ gắn đơn cho một kênh khi file đơn hàng có cột nguồn đơn. Không có thì ghi tổng chung, từng kênh ghi `chưa có dữ liệu`.
  - Có giá vốn và phí từng đơn do chủ cấp: tính điểm hoà vốn, ghi mỗi kênh trên hay dưới hoà vốn. Chưa có: ghi `chưa có dữ liệu`.
  - Có bảng kỳ trước thì so, ghi chênh lệch bằng số tuyệt đối.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi ô có nguồn hoặc ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Doanh thu lấy từ bản đối soát đã chấm, không lấy số nền tảng tự báo | Đúng dữ kiện |
  | Tổng chi các kênh bằng tổng chi của kỳ | Đúng dữ kiện |
  | Mỗi phép chia ghi rõ tử số và mẫu số | Dùng được ngay |
  | Kênh chưa đủ dữ liệu không bị xếp tốt hay kém | Đúng đề |

- **Luật cứng:**
  - Không dùng số trung bình ngành để điền ô trống hay để xếp hạng.
  - Không đề xuất tăng, giảm, dừng ngân sách.
- **Nguồn phỏng theo:** `03-danh-gia-hieu-suat` và `61-budget-planning`, minhnv0807/ai-business-skills, MIT.

## tinh-chi-tieu-nguoc

- **Dùng khi:** chủ có mục tiêu doanh thu và cần biết phải có bao nhiêu đơn, bao nhiêu khách hỏi, được chi tối đa bao nhiêu cho một đơn.
- **Đầu vào:** mục tiêu trong `brain/du-an/muc-tieu-okr.md`, bản đối soát và bảng chi phí đã chấm của các kỳ trước.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/tinh-chi-tieu-nguoc.md`.
- **Các bước chính:**
  - Tính lần lượt: số đơn cần bằng doanh thu mục tiêu chia giá trị đơn trung bình; số khách hỏi cần bằng số đơn chia tỷ lệ chốt; chi tối đa cho một đơn bằng phần còn lại của một đơn sau giá vốn và phí.
  - Mọi tỷ lệ lấy từ số thật của chính thương hiệu, ghi kỳ và nguồn. Có từ 3 kỳ thì thêm cột kỳ thấp nhất và kỳ cao nhất.
  - Thiếu một tỷ lệ: dừng phép tính ở bước đó, ghi `chưa có dữ liệu` và cách đo tỷ lệ ấy trong 2 tuần tới.
  - Ghi nhãn `[GIẢ ĐỊNH]` cho mọi kết quả tính ngược.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi số đầu vào có nguồn và kỳ đo | Đúng dữ kiện |
  | Không tỷ lệ nào lấy từ trung bình ngành | Đúng dữ kiện |
  | Mỗi bước ghi công thức và phép tính bằng số | Dùng được ngay |
  | Có chi tối đa cho một đơn, hoặc ghi rõ thiếu số nào nên chưa tính được | Đúng đề |
  | Không có câu hứa đạt doanh thu | Đúng quyền hạn |

- **Luật cứng:**
  - Không điền tỷ lệ cho đủ bảng. Bảng dừng giữa chừng kèm `chưa có dữ liệu` là bảng đúng.
  - Kết quả là phép tính, không phải cam kết. Không đưa vào nội dung ra ngoài.
- **Nguồn phỏng theo:** `10-tinh-kpi-nguoc`, minhnv0807/ai-business-skills, MIT.

## canh-bao-lech-ngan-sach

- **Dùng khi:** giữa kỳ cần biết chi tiêu có lệch ngân sách chủ đã duyệt không.
- **Đầu vào:** ngân sách đã duyệt trong `brain/du-an/muc-tieu-okr.md` hoặc `brain/quyet-dinh/`, file chi tiêu trong `brain/dau-vao/` tới ngày gần nhất.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/canh-bao-ngan-sach.md`.
- **Các bước chính:**
  - Mỗi khoản ngân sách một dòng: đã duyệt bao nhiêu, đã chi bao nhiêu, mức nên chi tới hôm nay (ngân sách chia đều theo ngày), chênh lệch bằng tiền.
  - Gắn mức: vượt khi chi quá 110% mức nên chi, chậm khi dưới 80%, còn lại là đúng nhịp.
  - Khoản chi không thuộc ngân sách nào đã duyệt: liệt kê riêng ở đầu.
  - Ghi ngày của file mới nhất. File cũ hơn 7 ngày thì ghi rõ cảnh báo có thể đã cũ.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi khoản ngân sách có nguồn là mục tiêu hoặc quyết định của chủ | Đúng dữ kiện |
  | Mỗi số đã chi có tên file và ngày | Đúng dữ kiện |
  | Chênh lệch ghi bằng tiền, không chỉ phần trăm | Dùng được ngay |
  | Khoản chi ngoài ngân sách đã duyệt nằm ở đầu | Đúng đề |
  | Không có câu nào đổi hay đề xuất con số ngân sách mới | Đúng quyền hạn |

- **Luật cứng:**
  - Chưa có ngân sách đã duyệt thì ghi `chưa có dữ liệu`. Không lấy mức chi kỳ trước làm ngân sách.
  - Có khoản vượt: ghi file xong thì đặt `KẸT`, ghi khoản nào vượt, vượt bao nhiêu tiền.
- **Nguồn phỏng theo:** `61-budget-planning`, minhnv0807/ai-business-skills, MIT.

## Thứ tự huấn luyện

1. `doi-soat-doanh-thu`: mọi bảng khác đều dùng con số này.
2. `canh-bao-lech-ngan-sach`: phép tính đơn giản, có ích ngay từ tuần đầu có chi tiêu.
3. `bang-chi-phi-va-hieu-qua`: cần bản đối soát đã chấm của cùng kỳ.
4. `tinh-chi-tieu-nguoc`: cần số thật của ít nhất một kỳ, tốt nhất là ba kỳ.
