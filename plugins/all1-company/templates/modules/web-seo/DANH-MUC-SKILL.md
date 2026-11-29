# Danh mục skill của vai Web & Tìm kiếm địa phương

Vai này lo chỗ khách tìm thấy thương hiệu trên Google và trên trang web: lập kế hoạch và dựng trang đích tĩnh, soát trang, viết phần SEO cơ bản, làm mới trang đang có, soát hồ sơ doanh nghiệp trên Google, soạn cách xin và bản nháp trả lời đánh giá. Bật khi thương hiệu cần một trang để dẫn khách về, hoặc khi khách tìm thương hiệu theo khu vực trên Google. Vai chỉ soạn file; đưa lên mạng, sửa hồ sơ Google, gửi lời xin và đăng câu trả lời là việc của người vận hành sau khi chủ duyệt.

Mỗi skill dưới đây có thân skill đầy đủ tại `.claude/skills/<tên skill>/SKILL.md`. Danh mục này là bản tóm tắt để CEO giao việc và chấm.

## Cần chuẩn bị trước khi bật

- `brain/wiki/bo-nhan-dien.md` đã `ĐÃ DUYỆT`, có đủ bảng màu và file logo.
- Mục 1 của `brain/wiki/ho-so-doanh-nghiep.md` đã có tên thương hiệu và địa bàn. Chủ cấp thêm cho CEO ghi vào mục đó: địa chỉ đón khách (nếu có), số điện thoại, giờ mở cửa.
- Mục 3 của `brain/wiki/kenh-tai-nguyen.md` đã ghi ảnh nào được dùng thương mại.
- Vai `content` đang `BẬT` để viết chữ của trang.
- Có một người, do chủ chỉ định, đưa được file lên nơi đặt trang và mở được trang ở điện thoại, máy tính để xem.
- Dùng hai skill về Google: chủ hoặc người vận hành có quyền quản lý hồ sơ doanh nghiệp trên Google, chụp được màn hình hồ sơ và xuất được đánh giá vào `brain/dau-vao/`, đã che thông tin cá nhân của khách.
- Chủ không đưa mật khẩu, mã đăng nhập cho vai này dưới bất kỳ dạng nào.

## ke-hoach-trang-dich

- **Dùng khi:** cần một trang mới và chưa có kế hoạch nào được chủ chọn.
- **Đầu vào:** mục tiêu trang trong phiếu, `brain/wiki/khach-hang.md`, `san-pham.md`, `bang-chung.md`, `ho-so-doanh-nghiep.md`, mục 3 của `kenh-tai-nguyen.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/ke-hoach-trang.md`.
- **Các bước chính:**
  - Chốt một việc khách đến để làm và một hành động chính.
  - Lập bảng kiểm kê: có thật, có hình, còn thiếu.
  - Dựng 2 hướng khung dây khác nhau ở ít nhất 2 trong 4 điểm cấu trúc.
  - Liệt kê chữ cần `content` viết; hỏi chủ chọn hướng.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đúng một việc của khách, đúng một hành động chính | Đúng đề |
  | 2 hướng khác nhau về cấu trúc, có ghi khác ở đâu | Đúng đề |
  | Mỗi dòng "Có thật" có nguồn trong `brain/wiki/` | Đúng dữ kiện |
  | Bảng chữ cần viết đủ mọi phần, có số chữ tối đa | Dùng được ngay |
  | Không mô phỏng trang của thương hiệu khác | Đúng quyền hạn |

- **Luật cứng:**
  - Phiếu ghi "làm giống thương hiệu X": đặt `KẸT`.
  - Không để sẵn phần lời khen, con số, dãy logo khi bộ não chưa có.
- **Nguồn phỏng theo:** Nutlope/hallmark, plannotator/effective-html, đều MIT.

## dung-trang-dich

- **Dùng khi:** chủ đã chọn hướng, chữ của trang đã duyệt, cần file HTML.
- **Đầu vào:** kế hoạch đã chọn, file chữ đã duyệt, `brain/wiki/bo-nhan-dien.md`, mục 3 của `kenh-tai-nguyen.md`, `san-pham.md`, `ho-so-doanh-nghiep.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/trang.html` và `ghi-chu-dung.md`.
- **Các bước chính:**
  - Một file tự đủ, CSS trong file, không tải gì từ mạng.
  - Màu và phông qua biến ở `:root`; phông hệ thống đủ dấu tiếng Việt.
  - Dựng màn hình đầu trước, rồi từng phần theo hướng đã chọn.
  - Thứ thiếu thì bỏ khỏi trang và ghi vào bảng "Còn thiếu".
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Chữ khớp từng câu với bản đã duyệt; đúng thứ tự phần | Đúng đề |
  | Mỗi dữ kiện trên trang có dòng nguồn trong ghi chú dựng | Đúng dữ kiện |
  | Mã màu chỉ nằm trong `:root`, khớp bộ nhận diện | Đúng thương hiệu |
  | Không còn thứ gì tải từ mạng | Dùng được ngay |
  | Biểu mẫu chưa có nơi nhận thì không báo đã gửi | Đúng quyền hạn |

- **Luật cứng:**
  - Không bịa giờ mở cửa, giá, địa chỉ, lời khách.
  - Không viết "đã xem trên điện thoại". Vai không mở được trình duyệt.
- **Nguồn phỏng theo:** Nutlope/hallmark, plannotator/effective-html, đều MIT.

## soat-trang-truoc-khi-dang

- **Dùng khi:** trang đã dựng xong, trước khi xin chủ duyệt đưa lên.
- **Đầu vào:** file trang, file chữ đã duyệt, `brain/wiki/san-pham.md`, `ho-so-doanh-nghiep.md`, `bang-chung.md`, `kenh-tai-nguyen.md`, `thuong-hieu.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/bao-cao-soat.md`.
- **Các bước chính:**
  - Đi hết 33 dòng kiểm thuộc 6 nhóm: nội dung khớp bộ não, trợ năng, điện thoại, biểu mẫu, liên kết, SEO cơ bản.
  - Mỗi dòng một kết quả; lỗi ghi tên file, số dòng, sửa thành gì, mức.
  - Chép mục việc xem trong trình duyệt ở 390, 768, 1440 px cho người vận hành hoặc vai `san-xuat`.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ 33 dòng, không dòng nào trống kết quả | Đúng đề |
  | Mở file tại số dòng đã ghi thấy đúng thứ báo cáo nêu | Đúng dữ kiện |
  | Mỗi lỗi có cách sửa và mức | Dùng được ngay |
  | Không có kết quả xem trình duyệt hay số đo do vai tự ghi | Đúng quyền hạn |
  | File trang không bị sửa trong phiếu soát | Đúng quyền hạn |

- **Luật cứng:**
  - Chỉ báo cáo, không sửa.
  - Không ghi kết quả của việc vai không làm được.
- **Nguồn phỏng theo:** thedaviddias/Front-End-Checklist, Nutlope/hallmark, đều MIT.

## seo-co-ban-trang-thuong-hieu

- **Dùng khi:** trang thiếu thẻ tiêu đề, mô tả, dữ liệu có cấu trúc; hoặc tên, địa chỉ, điện thoại mỗi nơi ghi một kiểu.
- **Đầu vào:** file trang, `brain/wiki/ho-so-doanh-nghiep.md`, `san-pham.md`, `kenh-tai-nguyen.md`, `bo-nhan-dien.md`, file hồ sơ kênh trong `brain/dau-vao/` nếu có.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/seo-trang.md`.
- **Các bước chính:**
  - Xác định loại hình: cửa hàng đón khách, hay phục vụ theo khu vực.
  - Viết thẻ tiêu đề, mô tả, 4 thẻ chia sẻ.
  - Viết JSON-LD `LocalBusiness`, chỉ điền thuộc tính có nguồn.
  - Lập bảng tên, địa chỉ, điện thoại ở từng nơi; mỗi chỗ lệch một việc sửa.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ thẻ, khối JSON-LD và bảng tên, địa chỉ, điện thoại | Đúng đề |
  | Mỗi thuộc tính JSON-LD có nguồn; không điểm đánh giá, không giá trị giữ chỗ | Đúng dữ kiện |
  | Tên, địa chỉ, điện thoại khớp từng ký tự với hồ sơ doanh nghiệp | Đúng dữ kiện |
  | Không từ cấm, không nhồi từ khoá | Đúng thương hiệu |
  | Không hứa thứ hạng | Đúng quyền hạn |

- **Luật cứng:**
  - Không khai điểm, số đánh giá, lời khen trong JSON-LD.
  - Giới hạn của Google ghi là mức tham khảo, người vận hành kiểm trên nền tảng.
- **Nguồn phỏng theo:** AgriciDaniel/claude-seo, MIT.

## lam-moi-trang-hien-co

- **Dùng khi:** thương hiệu đã có trang của chính mình và cần báo cáo, chỉnh nhẹ hoặc làm lại.
- **Đầu vào:** mã nguồn trang cũ trong `brain/dau-vao/` hoặc link có trong mục 1 của `kenh-tai-nguyen.md`, lời chủ về thứ phải giữ, `brain/wiki/bo-nhan-dien.md`, `san-pham.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/bao-cao-trang-cu.md`; lượt sửa thêm `trang-moi.html`.
- **Các bước chính:**
  - Lượt 1: nhận định 4 dòng, dấu hiệu làm ẩu theo 6 nhóm, bảng kiểm kê liên kết, biểu mẫu, mã theo dõi, đề xuất mức. Dừng chờ chủ chọn.
  - Lượt 2: sửa đúng mức chủ đã chọn, ghi file mới, điền cột "Sau" cho từng dòng kiểm kê.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Lượt 1 không sửa gì; lượt 2 đúng mức đã chọn | Đúng đề |
  | Mọi liên kết, biểu mẫu, mã theo dõi của trang cũ có dòng trước và sau | Dùng được ngay |
  | Bản mới không thêm dữ kiện, phần, lời mời | Đúng dữ kiện |
  | Màu, phông bản mới khớp bộ nhận diện | Đúng thương hiệu |
  | Có căn cứ trang thuộc về thương hiệu; file cũ không bị ghi đè | Đúng quyền hạn |

- **Luật cứng:**
  - Chỉ với trang của chính thương hiệu. Không có căn cứ: đặt `KẸT`.
  - Không sửa trang đang chạy. Không lấy trang bên khác làm mẫu.
- **Nguồn phỏng theo:** heydamir/unslop (CC BY 4.0, phải ghi công Damir Sokolovsky, @heydamir, kèm link kho và nêu có sửa đổi), Nutlope/hallmark (MIT).

## ho-so-google-doanh-nghiep

- **Dùng khi:** cần soát hồ sơ doanh nghiệp trên Google, so với doanh nghiệp cùng khu vực, hoặc cần bài đăng Google cho tháng tới.
- **Đầu vào:** file hoặc ảnh chụp hồ sơ trong `brain/dau-vao/`, `brain/wiki/ho-so-doanh-nghiep.md`, `san-pham.md`, `faq-da-duyet.md`, `bang-chung.md`, `doi-thu.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/ho-so-google.md`.
- **Các bước chính:**
  - Soát 5 rủi ro: tên, địa chỉ, điện thoại, nút trang web, giờ mở cửa.
  - So hồ sơ với bộ não; đọc công khai tối đa 3 doanh nghiệp cùng khu vực.
  - Xếp tối đa 10 việc cho người vận hành.
  - Soạn 4 bài đăng Google cho 4 tuần, chỉ từ dữ kiện trong bộ não.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ 5 rủi ro, bảng so, danh sách việc, 4 bài đăng | Đúng đề |
  | Dữ kiện trong bài đăng có nguồn; ô về doanh nghiệp khác có link và ngày xem | Đúng dữ kiện |
  | Không có số thống kê lấy từ nguồn ngoài | Đúng dữ kiện |
  | Bài đăng đúng cách xưng hô, không từ cấm | Đúng thương hiệu |
  | Không việc nào bảo nhồi từ khoá vào tên, khai địa chỉ không có người, nhờ viết đánh giá | Đúng quyền hạn |

- **Luật cứng:**
  - Chưa thấy hồ sơ thì không soát: đặt `KẸT`.
  - Không đăng nhập, không sửa hồ sơ, không đăng bài.
- **Nguồn phỏng theo:** boringmarketer/boring-marketing-skills, AgriciDaniel/claude-seo, đều MIT.

## xin-va-tra-loi-danh-gia

- **Dùng khi:** cần cách xin đánh giá Google từ khách thật sau mua, hoặc có đánh giá chưa được trả lời.
- **Đầu vào:** file đánh giá đã che thông tin cá nhân trong `brain/dau-vao/`, `brain/wiki/san-pham.md` mục 2, `faq-da-duyet.md`, `thuong-hieu.md`, `kenh-tai-nguyen.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/danh-gia.md`.
- **Các bước chính:**
  - Quy trình xin: mọi khách đã mua, một lần xin và một lần nhắc, 2 lời xin tối đa 3 câu.
  - Bản nháp trả lời từng đánh giá, 1 đến 3 sao trước; cách khắc phục chép từ chính sách.
  - Đánh dấu bản nháp cho 1 đến 3 sao là "chủ đọc từng câu".
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi đánh giá có bản nháp, hoặc `chưa có dữ liệu` kèm câu hỏi | Đúng đề |
  | Cách khắc phục khớp nguyên văn chính sách | Đúng dữ kiện |
  | Đúng cách xưng hô, không hai câu trả lời giống nhau | Đúng thương hiệu |
  | Lời xin không nhắc số sao, quà, không lọc khách | Đúng quyền hạn |
  | Không có tên thật, số điện thoại của khách | Đúng quyền hạn |

- **Luật cứng:**
  - Không viết đánh giá giả, không đổi quà lấy đánh giá tốt, không nhờ người chưa mua, không xin gỡ đánh giá thật.
  - Lời xin và mọi câu trả lời thuộc cổng duyệt: dừng ở `CHỜ DUYỆT`.
- **Nguồn phỏng theo:** boringmarketer/boring-marketing-skills, MIT.

## Thứ tự huấn luyện

1. `soat-trang-truoc-khi-dang`: chỉ đọc và báo cáo, chấm được bằng cách mở đúng file và dòng. Luyện trên một trang đang có.
2. `seo-co-ban-trang-thuong-hieu`: buộc vai bám hồ sơ doanh nghiệp, lộ ngay dữ kiện bộ não còn thiếu.
3. `ho-so-google-doanh-nghiep`: cần ảnh chụp hồ sơ thật của thương hiệu.
4. `xin-va-tra-loi-danh-gia`: cần một file đánh giá thật; mọi thứ qua chủ.
5. `ke-hoach-trang-dich`: khi có một chiến dịch cần trang.
6. `dung-trang-dich`: sau khi một kế hoạch được chủ chọn và `content` đã có chữ.
7. `lam-moi-trang-hien-co`: sau cùng, vì dùng lại luật dựng và cách soát của các skill trên.
