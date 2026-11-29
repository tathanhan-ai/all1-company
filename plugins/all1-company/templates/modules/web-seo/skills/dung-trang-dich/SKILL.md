---
name: dung-trang-dich
description: "Dùng khi kế hoạch trang đã được chủ chọn hướng, chữ của trang đã được duyệt, và phiếu việc cần file HTML của trang đó. Dấu hiệu: phiếu trỏ tới một file kế hoạch trang và một file chữ đã duyệt. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Dựng trang đích

Một file HTML mở lên là chạy, chỉ chứa chữ đã duyệt và dữ kiện có nguồn.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: dung-trang-dich`.
- Chưa có kế hoạch được chủ chọn hướng: dùng `ke-hoach-trang-dich`.
- Sửa một trang đang có: dùng `lam-moi-trang-hien-co`.
- Soát trang đã dựng: dùng `soat-trang-truoc-khi-dang`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kế hoạch trang và hướng chủ đã chọn | `ke-hoach-trang.md` của phiếu ghi ở "Đầu vào", kèm lời chọn hướng trong mục "Chủ duyệt" |
| Chữ của trang, đã duyệt | File thành phẩm của `content` ghi ở "Đầu vào" |
| Màu, phông, logo | `brain/wiki/bo-nhan-dien.md`, mục 1, 2, 3, trạng thái `ĐÃ DUYỆT` |
| Ảnh có quyền dùng | `brain/wiki/kenh-tai-nguyen.md`, mục 3, dòng "Được dùng thương mại" ghi "có" |
| Giá, chính sách | `brain/wiki/san-pham.md` |
| Tên, địa chỉ, điện thoại, giờ mở cửa | `brain/wiki/ho-so-doanh-nghiep.md` |

Thiếu kế hoạch đã chọn, thiếu chữ đã duyệt, hoặc bảng màu còn `chưa có dữ liệu`: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu ảnh, địa chỉ, điện thoại, giờ mở cửa thì vẫn dựng: làm theo bước 6 và bước 7.

## Các bước

1. Tạo một file `trang.html`. CSS nằm trong một thẻ `<style>`. Không file phụ, không bước đóng gói. Trang không cần JavaScript thì không viết JavaScript.
2. Phần đầu file đủ: `<!doctype html>`, `<html lang="vi">`, `<meta charset="utf-8">`, thẻ `viewport`, `<title>`. Thẻ mô tả và JSON-LD để skill `seo-co-ban-trang-thuong-hieu` cấp.
3. Khai màu và phông thành biến ở `:root`, chép mã hex từ mục 2 của bộ nhận diện. Từ đó trở xuống không viết mã màu hay tên phông trực tiếp nào nữa.
4. Phông: dùng chồng phông hệ thống đủ dấu tiếng Việt, ví dụ `system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", Arial, sans-serif`. Bộ nhận diện ghi tên một phông: đặt tên đó đứng đầu chồng phông và ghi vào ghi chú rằng file phông cần chủ cấp kèm quyền dùng. Không dẫn link phông trên mạng.
5. Dựng màn hình đầu trước: tiêu đề, một câu, nút chính, đúng chữ đã duyệt. Rồi dựng từng phần theo đúng thứ tự của hướng đã chọn. Mỗi phần một ý, tối đa khoảng 80 chữ mỗi màn hình.
6. Ảnh: chỉ dùng file có trong mục 3 của trang kênh và tài nguyên, dẫn bằng đường dẫn tương đối, có `alt`, `width`, `height`. Chưa có ảnh: đặt một khung viền nét đứt đúng tỉ lệ, trong khung ghi kích thước và thứ cần đặt vào.
7. Dữ kiện: chép nguyên văn từ bộ não. Giờ mở cửa, địa chỉ, điện thoại, giá, lời khách mà bộ não chưa có: không đưa phần đó lên trang, ghi vào bảng "Còn thiếu". Không để chữ `chưa có dữ liệu` hiện ra với khách.
8. Biểu mẫu: mỗi ô có `<label>`, đúng `type`, có `autocomplete`. Chưa có nơi nhận: để `action` trống, không viết lời "đã gửi thành công", ghi vào bảng "Còn thiếu".
9. Bố cục: viết cho bề rộng 390 px trước, rồi mở rộng bằng `@media (min-width: ...)`. Khối chứa có `max-width` và canh giữa. Ảnh có `max-width: 100%`. Chữ thân từ 16 px.
10. Mỗi liên kết, nút, ô nhập có kiểu `:focus-visible`. Chuyển động, nếu có, chỉ dùng `transform` và `opacity`, và tắt trong `@media (prefers-reduced-motion: reduce)`.
11. Tìm trong file các chuỗi `http://`, `https://`, `//`, `@import`, `url(`. Chỉ được còn các liên kết `<a href>` tới kênh của thương hiệu. Còn thứ gì tải từ mạng thì gỡ.
12. Viết `ghi-chu-dung.md` theo mẫu.

## Mẫu đầu ra

Ghi `brain/thanh-pham/<mã việc>/trang.html`, và `brain/thanh-pham/<mã việc>/ghi-chu-dung.md`:

```markdown
# Ghi chú dựng: [tên trang]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- Kế hoạch: [đường dẫn], hướng [A hoặc B]
- Chữ đã duyệt: [đường dẫn]
- Trạng thái: bản dựng, chưa ai xem trong trình duyệt, chưa đưa lên mạng

## Biến màu và phông

| Biến | Giá trị | Nguồn |
|---|---|---|

## Dữ kiện trên trang

| Dữ kiện | Dòng trong trang.html | Nguồn |
|---|---|---|

## Còn thiếu

| Thứ thiếu | Ở phần nào | Đang xử lý thế nào trên trang | Ai cấp được |
|---|---|---|---|

## Việc người vận hành cần xem

- Mở `trang.html` ở bề rộng 390, 768, 1440 px: không tràn ngang, nút chính thấy ngay ở màn hình đầu.
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Các phần đúng thứ tự của hướng chủ đã chọn; đúng một nút chính lặp lại, không có hành động chính thứ hai | Đúng đề |
| Chữ trên trang khớp từng câu với file chữ đã duyệt | Đúng đề |
| Mỗi giá, chính sách, giờ, địa chỉ, điện thoại, lời khách có dòng trong bảng "Dữ kiện trên trang" kèm nguồn | Đúng dữ kiện |
| Mã màu chỉ xuất hiện trong khối `:root`, khớp mục 2 của bộ nhận diện | Đúng thương hiệu |
| Không có ảnh, logo, phông ngoài mục tài nguyên và bộ nhận diện | Đúng thương hiệu |
| Tìm `http`, `@import`, `url(` trong file: không còn thứ gì tải từ mạng | Dùng được ngay |
| Có `lang="vi"`, thẻ `viewport`, chồng phông hệ thống; mỗi ảnh có `alt` | Dùng được ngay |
| Mỗi thứ thiếu có một dòng ở bảng "Còn thiếu"; trang không hiện chữ giữ chỗ với khách | Dùng được ngay |
| Biểu mẫu chưa có nơi nhận thì không có lời báo đã gửi | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Mã màu là số minh hoạ, lấy từ bộ nhận diện của thương hiệu.

```html
<style>
:root { --nen: #FBF7F0; --chu: #2B1D14; --nhan: #B5532A;
  --phong: system-ui, -apple-system, "Segoe UI", Roboto, "Noto Sans", Arial, sans-serif; }
body { background: var(--nen); color: var(--chu); font-family: var(--phong); }
</style>
<h1>Cà phê rang thứ Ba và thứ Sáu, tới tay bạn trong 48 giờ</h1>
<p>Gói "Mỗi tuần một mẻ": 4 gói mỗi tháng, 590.000đ.</p>
<a class="nut" href="[link Fanpage trong kenh-tai-nguyen.md]">Nhắn Rang Sớm để đăng ký</a>
```

Ghi chú dựng có dòng: "Giờ mở cửa: không đưa lên trang, bộ não chưa có, chủ cấp."

Đạt vì: màu và phông đi qua biến, phông hệ thống, ba dữ kiện có trong trang sản phẩm, một nút, thứ thiếu được ghi lại thay vì bịa.

## Ví dụ không đạt

```html
<link href="https://fonts.googleapis.com/css2?family=Poppins" rel="stylesheet">
<h1 style="color:#6C2BD9">Cà phê ngon nhất Sài Gòn</h1>
<p>Mở cửa 7:00 đến 22:00. Hơn 10.000 khách hài lòng.</p>
<img src="https://images.unsplash.com/photo-1">
```

Không đạt vì: tải phông và ảnh từ mạng; mã màu viết thẳng, không qua biến; "ngon nhất" là từ cấm; giờ mở cửa và con số khách không có trong bộ não; ảnh không có trong mục tài nguyên và thiếu `alt`.

## Luật cứng

- Không bịa giờ mở cửa, giá, địa chỉ, lời khách, con số. Thiếu thì bỏ phần đó và ghi vào "Còn thiếu".
- Không tải gì từ mạng: không phông, script, ảnh, khung nhúng từ tên miền ngoài.
- Không sửa chữ đã duyệt. Thấy lỗi thì ghi vào phiếu.
- Không viết "đã xem trên điện thoại". Bạn không mở được trình duyệt.
- File dừng trong `brain/thanh-pham/`. Đưa lên mạng là việc của người vận hành sau khi chủ duyệt.

## Sau khi làm xong

Trả lời CEO: trang cần hai phiếu kế tiếp, `seo-co-ban-trang-thuong-hieu` rồi `soat-trang-truoc-khi-dang`, trước khi xin chủ duyệt. Dòng nào ở "Còn thiếu" do bộ não thiếu: ghi vào mục "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo `hallmark` của Nutlope/hallmark và `html` của plannotator/effective-html, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
