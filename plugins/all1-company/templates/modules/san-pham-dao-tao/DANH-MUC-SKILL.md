# Danh mục skill của vai Sản phẩm & Đào tạo

Vai này giữ cho cả công ty nói đúng về sản phẩm: đóng gói, bảng giá và chính sách, tài liệu cho người bán, câu trả lời nháp cho câu hỏi thường gặp. Khi được bật, vai là chủ trang `brain/wiki/san-pham.md`. Bật khi có nhiều sản phẩm, bảng giá phức tạp, hoặc có người bán cần tài liệu. Chủ chốt mọi giá và chính sách; vai không tự đặt.

## Cần chuẩn bị trước khi bật

- Chủ đưa bảng giá, chính sách, tài liệu sản phẩm đang dùng vào `brain/dau-vao/`, giữ tên gốc.
- CEO ghi một quyết định trong `brain/quyet-dinh/`: vai này là chủ trang sản phẩm từ ngày nào.
- Chủ cho biết ai sẽ dùng tài liệu: người bán, cộng tác viên, người vận hành ALL1 Chat.
- Bán trên sàn: người vận hành gian hàng xuất nội dung trang sản phẩm và đánh giá vào `brain/dau-vao/`.

## dong-goi-san-pham

- **Dùng khi:** chủ muốn gộp sản phẩm thành gói, combo hoặc gói đăng ký.
- **Đầu vào:** `brain/wiki/san-pham.md`, `brain/wiki/khach-hang.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/goi-san-pham.md`.
- **Các bước chính:**
  - Soạn 2 đến 3 phương án; mỗi gói ghi: tên, cho ai, gồm gì, bớt được việc gì cho khách, dẫn một nỗi đau có nguồn.
  - Món lẻ chép giá đã chốt. Giá của gói ghi `chưa có dữ liệu`, kèm tổng giá lẻ.
  - Ghi câu hỏi cho chủ: giá gói, điều kiện, thời hạn, số lượng bán được thật.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Có 2 đến 3 phương án, mỗi gói đủ 4 ô | Đúng đề |
  | Mỗi gói dẫn một nỗi đau hoặc điều e ngại có nguồn | Đúng dữ kiện |
  | Giá món lẻ khớp nguyên văn trang sản phẩm | Đúng dữ kiện |
  | Không có giá gói, khuyến mãi, quà tặng do vai tự đặt | Đúng quyền hạn |

- **Luật cứng:**
  - Không tạo khan hiếm giả, không ghi giá trị quà tặng khi quà không có giá bán thật.
  - Gói chỉ vào trang sản phẩm sau khi chủ chốt giá.
- **Nguồn phỏng theo:** `offers`, coreyhaines31/marketingskills, MIT.

## bang-gia-va-chinh-sach

- **Dùng khi:** chủ đã chốt hoặc đổi giá, chính sách, khuyến mãi; hoặc cần bảng giá một trang.
- **Đầu vào:** quyết định của chủ trong `brain/quyet-dinh/` hoặc chép trong phiếu, `brain/wiki/san-pham.md`.
- **Đầu ra:** mục 1, 2, 3 của `brain/wiki/san-pham.md`; `brain/thanh-pham/<mã việc>/bang-gia.md`.
- **Các bước chính:**
  - Sửa đúng dòng theo quyết định; mỗi dòng ghi ngày cập nhật và nguồn. Dòng cũ gạch và ghi ngày hết hiệu lực.
  - Khuyến mãi quá ngày kết thúc thì gạch. Khuyến mãi mới phải đủ từ ngày, đến ngày, điều kiện.
  - Chép bảng giá một trang từ trang sản phẩm. Tìm các file khác còn dùng giá cũ, liệt kê trong phiếu.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi dòng sửa có ngày và nguồn là quyết định của chủ | Đúng dữ kiện |
  | Không dòng nào bị xoá; dòng cũ được gạch kèm ngày hết hiệu lực | Đúng quyền hạn |
  | Bảng giá một trang khớp từng số với trang sản phẩm | Đúng dữ kiện |
  | Có danh sách file còn dùng giá cũ | Dùng được ngay |

- **Luật cứng:**
  - Không có quyết định của chủ thì không sửa trang; ghi câu hỏi cho chủ.
  - Không làm tròn, không tự tính giá sau giảm.
- **Nguồn phỏng theo:** viết mới; cách trình bày bậc giá xem `pricing`, coreyhaines31/marketingskills, MIT.

## tai-lieu-cho-nguoi-ban

- **Dùng khi:** người bán hoặc người vận hành ALL1 Chat cần một trang để nói đúng về một sản phẩm.
- **Đầu vào:** `brain/wiki/san-pham.md`, `brain/wiki/bang-chung.md`, `brain/wiki/faq-da-duyet.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/tai-lieu-nguoi-ban.md`.
- **Các bước chính:**
  - Viết một trang, 6 phần: là gì và cho ai, 3 lợi ích kèm bằng chứng, giá và chính sách, 5 câu khách hay hỏi kèm câu trả lời đã duyệt, điều không được nói, khi nào chuyển chủ.
  - Mỗi dữ kiện ghi nguồn; thuộc tính chưa có trong bộ não ghi `chưa có dữ liệu` và gom thành câu hỏi cho chủ.
  - Thêm 3 câu tự kiểm cho người bán.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Đủ 6 phần và 3 câu tự kiểm, dài không quá một trang | Đúng đề |
  | Giá, chính sách, câu trả lời mẫu khớp nguyên văn bộ não | Đúng dữ kiện |
  | Bằng chứng là dòng được dùng công khai | Đúng quyền hạn |
  | Điều không được nói lấy từ mục 4 trang sản phẩm | Đúng thương hiệu |

- **Luật cứng:**
  - Không dạy người bán hứa kết quả hay nói xấu đối thủ.
  - Tài liệu chỉ phát cho người bán sau khi chủ duyệt.
- **Nguồn phỏng theo:** `77-kich-ban-sale-chatbot`, minhnv0807/ai-business-skills, MIT.

## cau-hoi-thuong-gap-nhap

- **Dùng khi:** bảng chờ duyệt ở cuối `brain/wiki/faq-da-duyet.md` có câu hỏi về sản phẩm cần câu trả lời nháp.
- **Đầu vào:** `brain/wiki/san-pham.md`, tài liệu sản phẩm trong `brain/dau-vao/`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/faq-nhap.md`.
- **Các bước chính:**
  - Lấy từng câu trong bảng chờ, giữ nguyên cách khách hỏi.
  - Viết câu trả lời tối đa 3 câu, câu đầu trả lời thẳng, chỉ dùng dữ kiện có nguồn.
  - Câu không đủ dữ kiện: không viết câu trả lời; ghi `chưa có dữ liệu` và điều cần chủ cấp.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi câu trả lời tối đa 3 câu, câu đầu trả lời thẳng | Đúng đề |
  | Mỗi dữ kiện có nguồn trong bộ não | Đúng dữ kiện |
  | Câu thiếu dữ kiện ghi `chưa có dữ liệu`, không trả lời chung chung | Đúng dữ kiện |
  | Không hứa kết quả, không hứa thời hạn ngoài chính sách | Đúng quyền hạn |

- **Luật cứng:**
  - Bản nháp chưa phải câu trả lời đã duyệt: chưa ai được gửi khách.
  - Không tự ghi vào bảng đã duyệt; chủ trang FAQ chép sau khi chủ duyệt.
- **Nguồn phỏng theo:** `kb-article`, anthropics/knowledge-work-plugins, Apache-2.0.

## van-hanh-gian-hang-san

- **Dùng khi:** thương hiệu bán trên sàn, cần soát trang sản phẩm, chuẩn bị đợt khuyến mãi của sàn, hoặc trả lời đánh giá.
- **Đầu vào:** file người vận hành gian hàng xuất vào `brain/dau-vao/`, `brain/wiki/san-pham.md`.
- **Đầu ra:** `brain/thanh-pham/<mã việc>/van-hanh-gian-hang.md`.
- **Các bước chính:**
  - So tên, giá, chính sách trên sàn với trang sản phẩm; ghi mọi chỗ lệch.
  - Đợt khuyến mãi của sàn: lập bảng sản phẩm tham gia, các mã giảm chồng nhau, câu hỏi cho chủ. Lãi lỗ từng đơn ghi cần bảng của `so-lieu`.
  - Soạn câu trả lời nháp cho từng đánh giá, cả khen và chê; đánh giá chê kèm cách khắc phục theo chính sách.
- **Danh sách kiểm:**

  | Kiểm | Trục |
  |---|---|
  | Mỗi chỗ lệch ghi sản phẩm, sàn đang ghi gì, trang sản phẩm ghi gì | Đúng dữ kiện |
  | Mức phí sàn chỉ lấy từ file đối soát, có ngày; không có ghi `chưa có dữ liệu` | Đúng dữ kiện |
  | Không có mã giảm, giá khuyến mãi do vai tự đặt | Đúng quyền hạn |
  | Câu trả lời đánh giá không tranh cãi, không xin đổi đánh giá lấy quà | Đúng quyền hạn |

- **Luật cứng:**
  - Không mua đánh giá, không viết đánh giá giả, không tặng quà đổi 5 sao.
  - Đổi giá, đăng ký chương trình, trả lời đánh giá đều thuộc cổng duyệt.
- **Nguồn phỏng theo:** `76-van-hanh-san-tmdt`, minhnv0807/ai-business-skills, MIT.

## Thứ tự huấn luyện

1. `bang-gia-va-chinh-sach`: trang sản phẩm đúng thì các vai khác mới đúng.
2. `cau-hoi-thuong-gap-nhap`: việc nhỏ, lặp lại, giúp ngay khâu trả lời khách.
3. `tai-lieu-cho-nguoi-ban`: khi trang sản phẩm và FAQ đã ổn.
4. `dong-goi-san-pham`: khi chân dung khách đã duyệt và chủ sẵn sàng chốt giá.
5. `van-hanh-gian-hang-san`: chỉ khi thương hiệu có gian hàng trên sàn.
