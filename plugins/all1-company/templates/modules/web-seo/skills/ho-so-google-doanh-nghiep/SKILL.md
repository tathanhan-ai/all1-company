---
name: ho-so-google-doanh-nghiep
description: "Dùng khi thương hiệu có hoặc sắp có hồ sơ doanh nghiệp trên Google (Google Business Profile) và phiếu việc cần soát hồ sơ đó, so với doanh nghiệp cùng khu vực, hoặc cần bài đăng Google cho tháng tới. Dấu hiệu: khách tìm trên bản đồ không thấy, thông tin trên Google sai hay cũ. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Hồ sơ Google doanh nghiệp

Hồ sơ trên Google phải nói đúng như bộ não, và mỗi việc đề xuất phải có người thật làm được.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ho-so-google-doanh-nghiep`.
- Xin đánh giá và trả lời đánh giá: dùng `xin-va-tra-loi-danh-gia`.
- Thẻ, JSON-LD trên trang web: `seo-co-ban-trang-thuong-hieu`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Hồ sơ Google đang ghi gì: tên, danh mục, địa chỉ hoặc khu vực, giờ, điện thoại, link, dịch vụ, ảnh, bài đăng gần nhất | File `<YYYY-MM-DD>-ho-so-kenh-google.md` hoặc ảnh chụp màn hình trong `brain/dau-vao/` |
| Dữ kiện đúng của thương hiệu | `brain/wiki/ho-so-doanh-nghiep.md`, `brain/wiki/san-pham.md` |
| Tối đa 3 doanh nghiệp cùng khu vực để so | Phiếu việc, `brain/wiki/doi-thu.md`, hoặc ảnh người vận hành chụp kết quả bản đồ |
| Câu hỏi thật của khách, lời khách được dùng công khai | `brain/wiki/faq-da-duyet.md`, `brain/wiki/bang-chung.md` |
| Giọng, từ cấm | `brain/wiki/thuong-hieu.md` |

Chưa có file hay ảnh chụp hồ sơ: đặt phiếu `KẸT`, ghi cần chụp những màn hình nào, dừng. Chưa có tên doanh nghiệp để so: vẫn làm, cột so sánh ghi `chưa có dữ liệu`.

## Các bước

1. Ghi lên đầu thành phẩm: file và ảnh đã đọc, ngày chụp. Mục nào ảnh không cho thấy thì ghi `chưa có dữ liệu`, không đoán.
2. Soát 5 rủi ro trước mọi việc khác. Tên trên hồ sơ trùng tên thật, không gắn thêm từ khoá hay tên khu vực. Địa chỉ là nơi đón khách thật; chỉ giao tận nơi thì ẩn địa chỉ và ghi khu vực phục vụ. Mỗi số điện thoại trên hồ sơ có người nghe. Nút trang web mở đúng trang của thương hiệu. Giờ mở cửa, kể cả ngày lễ, khớp bộ não.
3. So từng mục của hồ sơ với bộ não. Mỗi chỗ lệch một dòng.
4. Đọc công khai tối đa 3 doanh nghiệp cùng khu vực: trang web của họ và thông tin hiện công khai khi tìm tên họ. Không đăng nhập. Mỗi điều ghi link và ngày xem. Trang không đọc được: ghi `chưa có dữ liệu` và nêu cần người vận hành chụp gì.
5. Lập bảng so trên cùng các mục: danh mục chính, dịch vụ liệt kê, ảnh thật và ngày ảnh mới nhất, ngày bài đăng mới nhất, giờ, trang mà nút trang web mở ra. Chỉ ghi điều thấy được.
6. Xếp việc cho người vận hành, tối đa 10 việc, theo thứ tự: rủi ro ở bước 2; chỗ lệch với bộ não; danh mục và dịch vụ còn thiếu so với việc thương hiệu thật sự làm; ảnh thật; thói quen đăng bài. Mỗi việc ghi đang thấy gì, làm gì, lấy dữ kiện ở đâu.
7. Soạn 4 bài đăng Google, mỗi tuần một bài, mỗi bài một loại: một việc thật hoặc sản phẩm; một điều theo mùa hoặc theo chính sách; một câu hỏi thật kèm câu trả lời chép nguyên văn từ FAQ đã duyệt; một ưu đãi, chỉ khi mục 3 trang sản phẩm có khuyến mãi còn hạn. Thiếu nguồn cho loại nào thì thay bằng loại khác và ghi lý do.
8. Mỗi bài: ý chính nằm trong 2 câu đầu, một nút hành động, link tới trang khớp nội dung, mô tả ảnh thật cần chụp. Ảnh có mặt người, biển số, địa chỉ nhà khách: ghi "cần chủ duyệt theo cổng duyệt số 7".
9. Ghi câu hỏi cho chủ về điều chỉ chủ biết: số điện thoại nào còn dùng, giờ ngày lễ, ai nhận thông báo từ Google.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ho-so-google.md`:

```markdown
# Hồ sơ Google: [tên thương hiệu]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- Đã đọc: [file, ngày chụp]
- Trạng thái: bản đề xuất, chưa ai sửa gì trên Google

## 1. Rủi ro

| Mục | Hồ sơ đang ghi | Bộ não ghi | Kết luận |
|---|---|---|---|

## 2. So với doanh nghiệp cùng khu vực

| Mục | [thương hiệu] | [A] | [B] | [C] | Nguồn và ngày xem |
|---|---|---|---|---|---|

## 3. Việc cho người vận hành

| Số | Đang thấy gì | Làm gì | Dữ kiện lấy ở | Căn cứ |
|---|---|---|---|---|

Cột "Căn cứ": khớp bộ não, hoặc mức tham khảo cần kiểm trên nền tảng.

## 4. Bài đăng Google, 4 tuần

| Tuần | Loại | Nội dung nguyên văn | Nút | Link | Ảnh cần chụp | Nguồn dữ kiện |
|---|---|---|---|---|---|---|

## Câu hỏi cho chủ
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 4 mục; mục 1 có đủ 5 rủi ro, mỗi rủi ro một kết luận | Đúng đề |
| Có 4 bài đăng thuộc 4 tuần; loại bị thay có ghi lý do | Đúng đề |
| Mỗi dữ kiện trong bài đăng có nguồn trong `brain/wiki/`; ưu đãi còn hạn tính tới tuần đăng | Đúng dữ kiện |
| Mỗi ô về doanh nghiệp khác có link và ngày xem, hoặc ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Không có con số thống kê, tỉ lệ, "theo nghiên cứu" lấy từ nguồn ngoài | Đúng dữ kiện |
| Bài đăng đúng cách xưng hô, không từ cấm, không nhắc tên doanh nghiệp khác | Đúng thương hiệu |
| Tối đa 10 việc; mỗi việc làm được mà không phải hỏi lại | Dùng được ngay |
| Không việc nào bảo thêm từ khoá vào tên, khai địa chỉ không có người, hay nhờ viết đánh giá | Đúng quyền hạn |
| Mọi giới hạn của Google ghi là mức tham khảo; không hứa lên hạng | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Hồ sơ Google là số minh hoạ.

| Mục | Hồ sơ đang ghi | Bộ não ghi | Kết luận |
|---|---|---|---|
| Tên | "Rang Sớm cà phê rang xay giá tốt TP.HCM" | Rang Sớm | Rủi ro: tên gắn từ khoá. Sửa về "Rang Sớm" |
| Địa chỉ | Hiện một địa chỉ | Chỉ giao tận nơi, nội thành TP.HCM | Hỏi chủ: nơi đó có đón khách không |

Bài tuần 1, loại việc thật: "Rang Sớm rang vào thứ Ba và thứ Sáu. Mẻ nào rang xong cũng giao trong 48 giờ, nội thành TP.HCM. Bạn muốn nhận mẻ thứ Sáu này thì nhắn Rang Sớm nhé." Nút: Tìm hiểu thêm. Ảnh cần chụp: mẻ rang vừa đổ ra khay. [nguồn: brain/wiki/san-pham.md]

Đạt vì: rủi ro đứng đầu, điều chưa rõ thành câu hỏi cho chủ, bài đăng chỉ dùng dữ kiện có nguồn.

## Ví dụ không đạt

> Hồ sơ chắc ổn. Nên đổi tên thành "Rang Sớm - Cà phê ngon nhất quận 1" để dễ lên bản đồ, thêm địa chỉ văn phòng ảo ở trung tâm, nhờ bạn bè viết 20 đánh giá 5 sao. Cà phê Phố ảnh xấu, ít người mua. Bài tuần 1: giảm 30% toàn bộ.

Không đạt vì: soát khi chưa thấy hồ sơ; nhồi từ khoá vào tên; địa chỉ không có người; đánh giá giả; chê đối thủ không có nguồn; ưu đãi không có trong trang sản phẩm.

## Luật cứng

- Không đăng nhập, không sửa hồ sơ, không đăng bài. Mọi thứ là bản đề xuất chờ chủ duyệt.
- Không đề xuất tên có từ khoá, địa chỉ không có người, hồ sơ trùng lặp, đánh giá do người chưa mua viết.
- Không dùng công cụ cào dữ liệu bản đồ. Điều không đọc được công khai thì nhờ người vận hành chụp.
- Giới hạn của Google đổi theo thời gian: ghi là mức tham khảo, người vận hành kiểm trên nền tảng.

## Sau khi làm xong

Hồ sơ doanh nghiệp trong bộ não thiếu địa chỉ, điện thoại, giờ mở cửa: ghi vào mục "Đề xuất sửa bộ não" của phiếu. Số đánh giá mới ít hoặc nhiều đánh giá chưa được trả lời: ghi trong phần trả lời CEO rằng cần một phiếu `xin-va-tra-loi-danh-gia`.

---
Phỏng theo `google-business-profile` của boringmarketer/boring-marketing-skills và `seo-local` của AgriciDaniel/claude-seo, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
