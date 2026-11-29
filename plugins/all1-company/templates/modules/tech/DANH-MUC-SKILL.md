# Danh mục skill của vai Tech

Vai này giữ cho hệ thống chạy đúng: vẽ sơ đồ công cụ, viết hướng dẫn kết nối để chủ tự cài, soát file cấu hình, đề xuất tự động hoá. Bật khi công ty cần nối công cụ, kết nối ALL1, hoặc tự động hoá một việc lặp lại. Vai chỉ đọc và đề xuất; cần chủ, hoặc một người rành máy do chủ chỉ định, tự tay cài đặt và kiểm tra.

## Cần chuẩn bị trước khi bật

- Mục 4 của `brain/wiki/kenh-tai-nguyen.md` đã ghi phần mềm ALL1 đang dùng và người thao tác.
- Mục 6 và 9 của `brain/wiki/ho-so-doanh-nghiep.md` đã ghi công cụ đang dùng và gói Claude của chủ.
- Chủ, hoặc người do chủ chỉ định, sẵn sàng tự cài và tự kiểm theo hướng dẫn.
- Chủ không đưa mật khẩu, khoá truy cập, token cho vai này dưới bất kỳ dạng nào.

## so-do-cong-cu

- **Dùng khi:** cần một bức tranh công ty đang dùng công cụ gì, dữ liệu đi từ đâu tới đâu, khâu nào đang làm tay.
- **Đầu vào:** `brain/wiki/kenh-tai-nguyen.md`, `brain/wiki/ho-so-doanh-nghiep.md`, `brain/dau-vao/README.md`, `brain/ban-giao/README.md`, `brain/doi-ngu/lich-chay.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/so-do-cong-cu.md`.
- **Các bước chính:**
  - Lập bảng công cụ: tên, dùng để làm gì, ai thao tác, vai nào nhận kết quả, đã nối với gì.
  - Lập bảng dòng dữ liệu: thứ gì đi vào `brain/dau-vao/`, thứ gì đi ra `brain/ban-giao/`, ai chuyển, bao lâu một lần.
  - Đánh dấu khâu làm tay lặp lại từ 3 lần mỗi tuần và khâu hay trễ, kèm mã việc làm căn cứ.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi công cụ có nguồn trong bộ não; chưa rõ thì ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Mỗi dòng dữ liệu có điểm đi, điểm đến, người chuyển | Đúng đề |
  | Khâu làm tay được đánh dấu kèm mã việc hoặc lịch làm căn cứ | Đúng dữ kiện |
  | Không ghi tên đăng nhập, mật khẩu, khoá truy cập | Đúng quyền hạn |
  | Chủ đọc xong chỉ ra được khâu muốn sửa trước | Dùng được ngay |

- **Luật cứng:**
  - Chỉ vẽ thứ đang có. Thứ nên có để sang `de-xuat-tu-dong-hoa`.
  - Không suy ra công cụ từ ngành nghề của thương hiệu.
- **Nguồn phỏng theo:** không có nguồn, viết mới.

## huong-dan-ket-noi

- **Dùng khi:** chủ muốn tự nối một công cụ vào công ty và cần hướng dẫn từng bước, ví dụ Notion hoặc công cụ quảng cáo chính thức.
- **Đầu vào:** tên công cụ và mục đích ghi trong phiếu, tài liệu chính thức của nhà làm công cụ (tìm trên web), mục 9 của `brain/wiki/ho-so-doanh-nghiep.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/huong-dan-ket-noi.md`.
- **Các bước chính:**
  - Đọc tài liệu chính thức; ghi link và ngày xem cho từng bước lấy từ đó.
  - Viết phần trước khi cài: cần tài khoản gì, có tốn tiền không, cấp quyền gì, quyền nào nên từ chối.
  - Viết các bước chủ tự làm, mỗi bước một hành động và điều sẽ thấy trên màn hình.
  - Viết 3 phần cuối: kiểm đã chạy bằng một việc thử chỉ đọc, gỡ ra thế nào, báo lỗi thì làm gì.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi bước có link tài liệu chính thức và ngày xem | Đúng dữ kiện |
  | Mỗi bước một hành động, có điều sẽ thấy sau khi làm | Dùng được ngay |
  | Đủ 4 phần: trước khi cài, kiểm đã chạy, gỡ ra, khi báo lỗi | Đúng đề |
  | Quyền đề nghị là mức thấp nhất đủ dùng, ưu tiên chỉ đọc | Đúng quyền hạn |
  | Không có chỗ nào bảo chủ đưa mật khẩu, khoá truy cập cho trợ lý AI hoặc ghi vào file | Đúng quyền hạn |

- **Luật cứng:**
  - Chỉ dẫn nguồn chính thức. Không dẫn file tải từ diễn đàn, kho lạ, bản bẻ khoá.
  - Bước chưa kiểm được bằng tài liệu chính thức thì ghi `[GIẢ ĐỊNH]`.
  - Hướng dẫn là bản đề xuất: chủ duyệt rồi chủ tự làm. Vai không làm thay.
- **Nguồn phỏng theo:** không có nguồn, viết mới.

## soat-cau-hinh

- **Dùng khi:** hệ thống chạy lạ (vai không nhận việc, lịch không chạy, app hỏi quyền liên tục), hoặc CEO cần soát kỹ thuật.
- **Đầu vào:** `CLAUDE.md`, `.claude/settings.json`, `.claude/agents/`, `.claude/skills/`, `brain/doi-ngu/bots.md`, `brain/doi-ngu/lich-chay.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/soat-cau-hinh.md`.
- **Các bước chính:**
  - Đối chiếu: vai `BẬT` trong sổ đội ngũ có file hồ sơ, `name` khớp tên file, skill ghi trong hồ sơ có thư mục chứa `SKILL.md`.
  - Tìm trong hồ sơ nhân sự công cụ ngoài mức cho phép: chạy lệnh, gọi skill, giao việc cho agent khác.
  - Đọc quyền trong file cài đặt; ghi mọi quyền ghi được cho phép sẵn ở ngoài thư mục `brain/` và mọi quyền chạy lệnh.
  - Soát lịch đang bật: đủ 6 thông tin, đã có ngày chạy thử.
  - Tìm chuỗi trông như mật khẩu, khoá truy cập, token trong `brain/` và `.claude/`; chỉ ghi tên file và số dòng.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi chỗ lệch ghi file, dòng, đang là gì, nên là gì | Dùng được ngay |
  | Mỗi chỗ lệch có mức: chặn việc, rủi ro, hoặc gọn gàng | Đúng đề |
  | Mục đã soát mà không lệch được ghi là khớp, không bỏ trống | Đúng đề |
  | Không chép giá trị mật khẩu, khoá truy cập nào vào thành phẩm | Đúng quyền hạn |
  | Mọi dòng là đề xuất; không dòng nào ghi đã sửa | Đúng quyền hạn |

- **Luật cứng:**
  - Chỉ đọc. Thấy lỗi cũng không sửa, kể cả lỗi một chữ.
  - Sửa `CLAUDE.md` và `.claude/` thuộc cổng duyệt: mỗi chỗ sửa là một đề xuất chờ chủ duyệt.
- **Nguồn phỏng theo:** không có nguồn, viết mới.

## de-xuat-tu-dong-hoa

- **Dùng khi:** một việc làm tay lặp lại nhiều lần, chủ muốn biết có tự động được không.
- **Đầu vào:** sơ đồ công cụ đã chấm, các phiếu làm căn cứ trong `brain/tasks/`, `brain/doi-ngu/lich-chay.md`, `brain/forms/lich-6-thong-tin.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/de-xuat-tu-dong-hoa.md`. CEO đưa bản đã chấm vào `brain/de-xuat/` chờ chủ duyệt.
- **Các bước chính:**
  - Tả việc hiện tại: ai làm, mấy lần mỗi tuần, mỗi lần bao lâu, hay sai ở đâu. Số không có nguồn ghi `chưa có dữ liệu`.
  - Đưa 2 phương án, cách ít thay đổi nhất đứng trước: dùng thứ đã có (lịch tự chạy, mẫu sẵn), rồi mới tới nối thêm công cụ.
  - Mỗi phương án đủ 6 ô: thay đổi gì trong hệ thống, quyền cần cấp, chi phí có nguồn, rủi ro, cách quay lại, ai làm.
  - Phương án là lịch tự chạy: viết sẵn đủ 6 thông tin theo mẫu.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Việc hiện tại có số lần và thời gian kèm nguồn, hoặc ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Có 2 phương án, mỗi phương án đủ 6 ô | Đúng đề |
  | Chi phí và giới hạn có link nguồn chính thức và ngày xem | Đúng dữ kiện |
  | Phương án lịch tự chạy có đủ 6 thông tin | Dùng được ngay |
  | Không phương án nào để nhân sự AI tự đăng bài, nhắn khách, chi tiền hay thao tác trên ALL1 | Đúng quyền hạn |

- **Luật cứng:**
  - Không tự động hoá việc thuộc cổng duyệt. Tự động chỉ tới bước soạn sẵn.
  - Không đề xuất cách làm cần đặt mật khẩu hay khoá truy cập của chủ vào file.
  - Đề xuất chưa được chủ duyệt thì không ai cài, không ai bật.
- **Nguồn phỏng theo:** không có nguồn, viết mới.

## Thứ tự huấn luyện

1. `so-do-cong-cu`: phải biết đang có gì trước khi đề xuất thêm.
2. `soat-cau-hinh`: chỉ đọc, kiểm được bằng cách mở đúng file và dòng.
3. `huong-dan-ket-noi`: cần một kết nối chủ thật sự muốn làm để luyện.
4. `de-xuat-tu-dong-hoa`: dựa trên sơ đồ đã chấm và một việc lặp lại có số đếm.
