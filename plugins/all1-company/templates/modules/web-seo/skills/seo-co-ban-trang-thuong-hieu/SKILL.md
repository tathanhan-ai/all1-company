---
name: seo-co-ban-trang-thuong-hieu
description: "Dùng khi một trang của thương hiệu sắp đưa lên mạng hoặc đang chạy mà chưa có thẻ tiêu đề, thẻ mô tả, dữ liệu có cấu trúc cho doanh nghiệp địa phương, hoặc khi tên, địa chỉ, điện thoại ghi mỗi nơi một kiểu. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# SEO cơ bản cho trang thương hiệu

Máy tìm kiếm chỉ được đọc đúng những gì bộ não đã ghi: một tên, một địa chỉ, một số điện thoại, ở mọi nơi.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: seo-co-ban-trang-thuong-hieu`.
- Không dùng để soát cả trang: dùng `soat-trang-truoc-khi-dang`.
- Không dùng cho hồ sơ trên Google: dùng `ho-so-google-doanh-nghiep`.
- Không dùng để chọn từ khoá quảng cáo (vai `google-ads`) hay viết bài chuẩn SEO (vai `content`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File HTML của trang | Đường dẫn ghi ở "Đầu vào" của phiếu |
| Tên thương hiệu, bán gì, địa bàn, địa chỉ, điện thoại, giờ mở cửa | `brain/wiki/ho-so-doanh-nghiep.md` |
| Sản phẩm chính | `brain/wiki/san-pham.md`, mục 1 |
| Link các kênh chính thức | `brain/wiki/kenh-tai-nguyen.md`, mục 1 |
| Logo, ảnh đại diện có quyền dùng | `brain/wiki/bo-nhan-dien.md` mục 1; `brain/wiki/kenh-tai-nguyen.md` mục 3 |
| Tên, địa chỉ, điện thoại đang hiện ở nơi khác | File hồ sơ kênh trong `brain/dau-vao/`, nếu phiếu ghi |

Thiếu file trang, hoặc hồ sơ doanh nghiệp chưa có tên thương hiệu: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu địa chỉ, điện thoại, giờ mở cửa thì vẫn làm: bỏ thuộc tính đó khỏi JSON-LD và ghi vào "Còn thiếu".

## Các bước

1. Xác định loại hình từ hồ sơ doanh nghiệp. Có địa chỉ đón khách: cửa hàng. Chỉ giao tận nơi hoặc bán online: phục vụ theo khu vực. Loại thứ hai không ghi địa chỉ đường phố, chỉ ghi khu vực phục vụ.
2. Viết thẻ tiêu đề: tên sản phẩm hoặc dịch vụ chính, khu vực, tên thương hiệu. Mức tham khảo khoảng 60 ký tự. Mỗi từ khoá chỉ xuất hiện 1 lần, không từ cấm.
3. Viết thẻ mô tả: một đến hai câu nói khách nhận được gì, chỉ dùng dữ kiện có nguồn. Mức tham khảo khoảng 155 ký tự.
4. Kiểm trang có đúng một `<h1>`. Thiếu hoặc thừa: ghi đề xuất, không sửa file trang.
5. Viết 4 thẻ chia sẻ: `og:title`, `og:description`, `og:image`, `og:url`. Ảnh phải thuộc mục tài nguyên. Chưa có tên miền: `og:url` và `canonical` ghi `chưa có dữ liệu`.
6. Viết khối JSON-LD loại `LocalBusiness`. Chỉ điền thuộc tính có nguồn trong bộ não: `name`, `url`, `telephone`, `address`, `areaServed`, `openingHoursSpecification`, `image`, `sameAs` (link các kênh). Thuộc tính thiếu nguồn thì bỏ hẳn, không để giá trị giữ chỗ.
7. Lập bảng tên, địa chỉ, điện thoại. Cột đầu là bộ não. Các cột sau là từng nơi đang hiện: trang web, JSON-LD, hồ sơ Google, Fanpage, các kênh khác có file trong `brain/dau-vao/`. So từng ký tự, kể cả cách viết số nhà, tên đường, khoảng trắng trong số điện thoại. Nơi chưa có file: ghi `chưa có dữ liệu`.
8. Mỗi chỗ lệch một dòng việc: nơi nào, đang ghi gì, sửa thành gì, ai sửa.
9. Viết danh sách việc chỉ chủ hoặc người vận hành làm được: xác minh hồ sơ doanh nghiệp trên Google, khai báo trang với công cụ dành cho quản trị trang của Google, dán khối thẻ vào trang.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/seo-trang.md`:

````markdown
# SEO cơ bản: [tên trang]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD] · File trang: [đường dẫn]
- Loại hình: [cửa hàng | phục vụ theo khu vực] [nguồn]
- Trạng thái: bản đề xuất, chưa dán vào trang, chưa đưa lên mạng

## Thẻ đặt trong <head>

```html
<title>[...]</title>
<meta name="description" content="[...]">
<link rel="canonical" href="[...]">
<meta property="og:title" content="[...]">
<meta property="og:description" content="[...]">
<meta property="og:image" content="[...]">
<meta property="og:url" content="[...]">
```

Số ký tự: tiêu đề [số], mô tả [số]. Mức tham khảo, người vận hành xem bản xem trước trên Google.

## JSON-LD

```html
<script type="application/ld+json">
{ "@context": "https://schema.org", "@type": "LocalBusiness", "name": "[...]" }
</script>
```

| Thuộc tính | Giá trị | Nguồn |
|---|---|---|

## Tên, địa chỉ, điện thoại

| Mục | Bộ não | Trang web | JSON-LD | Hồ sơ Google | [kênh khác] |
|---|---|---|---|---|---|
| Tên | | | | | |
| Địa chỉ hoặc khu vực | | | | | |
| Điện thoại | | | | | |

## Việc cần sửa

| Nơi | Đang ghi | Sửa thành | Ai sửa |
|---|---|---|---|

## Còn thiếu

| Thứ thiếu | Dùng cho thuộc tính nào | Ai cấp được |
|---|---|---|

## Việc của chủ hoặc người vận hành
````

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có đủ thẻ tiêu đề, mô tả, 4 thẻ chia sẻ, khối JSON-LD, bảng tên, địa chỉ, điện thoại | Đúng đề |
| Mỗi thuộc tính trong JSON-LD có một dòng nguồn trong `brain/wiki/` | Đúng dữ kiện |
| JSON-LD không có `aggregateRating`, `review`, giá trị giữ chỗ hay dấu ngoặc vuông | Đúng dữ kiện |
| Tên, địa chỉ, điện thoại trong thẻ và JSON-LD khớp từng ký tự với hồ sơ doanh nghiệp | Đúng dữ kiện |
| Tiêu đề và mô tả không có từ cấm, không lặp một từ khoá quá 1 lần | Đúng thương hiệu |
| Mỗi chỗ lệch có nơi, đang ghi gì, sửa thành gì, ai sửa | Dùng được ngay |
| Khối JSON-LD đúng cú pháp: ngoặc đóng đủ, không dấu phẩy thừa | Dùng được ngay |
| Không có câu nào hứa thứ hạng hay lượng khách | Đúng quyền hạn |
| File trang không bị sửa trong phiếu này | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, chỉ giao tận nơi nên là loại phục vụ theo khu vực.

```html
<title>Cà phê rang mới giao theo tuần tại TP.HCM | Rang Sớm</title>
<meta name="description" content="Rang Sớm rang thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM. Gói 250g từ 120.000đ.">
<script type="application/ld+json">
{ "@context": "https://schema.org", "@type": "LocalBusiness",
  "name": "Rang Sớm", "areaServed": "TP.HCM" }
</script>
```

Còn thiếu: điện thoại, link trang, ảnh đại diện. Ba thuộc tính đó không có trong khối.

Đạt vì: mọi dữ kiện có trong trang sản phẩm, không ghi địa chỉ đường phố cho loại giao tận nơi, thuộc tính thiếu thì bỏ và ghi lại.

## Ví dụ không đạt

```html
<title>Cà phê ngon nhất, cà phê rang xay, cà phê nguyên chất, cà phê giá rẻ TP.HCM</title>
"telephone": "0900 000 000", "aggregateRating": { "ratingValue": "4.9", "reviewCount": "320" }
```

Không đạt vì: nhồi từ khoá; "ngon nhất" là từ cấm; số điện thoại giữ chỗ; điểm và số đánh giá không có nguồn.

## Luật cứng

- Không khai điểm đánh giá, số đánh giá, lời khen trong JSON-LD.
- Không ghi giờ mở cửa, địa chỉ, điện thoại mà bộ não chưa có. Bỏ thuộc tính đó.
- Không hứa lên hạng. Dữ liệu có cấu trúc giúp máy đọc đúng, không bảo đảm vị trí.
- Không làm trang so sánh với đối thủ, không nhồi tên khu vực thành danh sách.
- Giới hạn ký tự và loại dữ liệu Google hỗ trợ đổi theo thời gian: ghi là mức tham khảo, người vận hành kiểm trên nền tảng.

## Sau khi làm xong

Hồ sơ doanh nghiệp thiếu địa chỉ, điện thoại hoặc giờ mở cửa: ghi vào mục "Đề xuất sửa bộ não" của phiếu, đề nghị CEO hỏi chủ và thêm vào mục 1 của trang đó. Trả lời CEO: khối thẻ cần một phiếu `dung-trang-dich` để dán vào trang.

---
Phỏng theo `seo-local` và `seo-schema` của AgriciDaniel/claude-seo, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
