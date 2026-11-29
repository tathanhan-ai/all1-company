---
name: soat-trang-truoc-khi-dang
description: "Dùng khi một file trang HTML của thương hiệu đã dựng xong và phiếu việc cần một lượt soát trước khi xin chủ duyệt đưa lên mạng. Dấu hiệu: phiếu trỏ tới một file trang trong thư mục thành phẩm hoặc trong đầu vào. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Soát trang trước khi đăng

Mỗi phát hiện chỉ được ghi khi chỉ ra được tên file và số dòng.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: soat-trang-truoc-khi-dang`.
- Không dùng để sửa trang. Sửa là một phiếu `dung-trang-dich` hoặc `lam-moi-trang-hien-co`.
- Không dùng để viết thẻ mô tả, JSON-LD: dùng `seo-co-ban-trang-thuong-hieu`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File trang cần soát | Đường dẫn ghi ở "Đầu vào" của phiếu |
| Chữ đã duyệt của trang | File thành phẩm của `content` ghi ở phiếu |
| Giá, chính sách, khuyến mãi | `brain/wiki/san-pham.md` |
| Tên, địa chỉ, điện thoại, giờ mở cửa | `brain/wiki/ho-so-doanh-nghiep.md` |
| Lời khách được dùng công khai | `brain/wiki/bang-chung.md` |
| Link kênh, ảnh có quyền dùng | `brain/wiki/kenh-tai-nguyen.md`, mục 1 và 3 |
| Từ cấm | `brain/wiki/thuong-hieu.md` |

Thiếu file trang hoặc thiếu chữ đã duyệt: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Đọc cả file trang kèm số dòng. Ghi lên đầu báo cáo: tên file, số dòng, ngày soát.
2. Đi hết 33 dòng kiểm dưới đây, theo thứ tự.
3. Mỗi dòng kiểm ra một kết quả: `ĐẠT`, `LỖI` kèm tên file và số dòng, hoặc `KHÔNG ÁP DỤNG` kèm lý do. Không bỏ dòng nào.
4. Mỗi lỗi ghi mức. `CHẶN`: dữ kiện sai, thứ tải từ mạng, liên kết chết, biểu mẫu không có nơi nhận. `NÊN SỬA`: lỗi trợ năng, điện thoại, SEO. `TUỲ`: gọn gàng.
5. Mỗi lỗi ghi sửa thành gì, cụ thể tới thẻ hoặc thuộc tính.
6. Chép mục việc xem trong trình duyệt cho người vận hành, hoặc vai `san-xuat` khi vai này bật. Bạn không làm phần này.
7. Kết luận một dòng: còn lỗi `CHẶN` thì "chưa đủ điều kiện xin duyệt đưa lên".

### 33 dòng kiểm

Chữ đầu của mã là nhóm: N nội dung khớp bộ não, T trợ năng, D điện thoại, B biểu mẫu, L liên kết, S SEO cơ bản.

| Mã | Kiểm |
|---|---|
| N1 | Mỗi giá, chính sách khớp nguyên văn trang sản phẩm |
| N2 | Khuyến mãi có trong mục 3 trang sản phẩm và còn hạn tính tới ngày soát |
| N3 | Tên, địa chỉ, điện thoại, giờ mở cửa khớp hồ sơ doanh nghiệp; hồ sơ không có thì trang không ghi |
| N4 | Lời khách là dòng "Được dùng công khai: có" của trang bằng chứng, nguyên văn |
| N5 | Chữ khớp từng câu với bản đã duyệt; không có từ cấm |
| N6 | Không còn chữ giữ chỗ: lorem, `[GIẢ ĐỊNH]`, `chưa có dữ liệu`, TODO |
| T1 | Có `<html lang="vi">` |
| T2 | Mỗi `<img>` có `alt`; ảnh trang trí để `alt=""` |
| T3 | Đúng một `<h1>`; cấp tiêu đề không nhảy bậc |
| T4 | Mỗi liên kết, nút có chữ nói rõ dẫn tới đâu; nút chỉ có biểu tượng có `aria-label` |
| T5 | Không có `outline: none` mà thiếu kiểu `:focus-visible` |
| T6 | Có `<header>`, `<main>`, `<footer>`; chuyển động có `prefers-reduced-motion` |
| D1 | Có thẻ `viewport` với `width=device-width, initial-scale=1` |
| D2 | Không khối nào có `width` cố định trên 390 px; không dùng `100vw` |
| D3 | Chữ thân từ 16 px |
| D4 | Ảnh có `max-width: 100%`, có khai `width` và `height` |
| D5 | Nút và liên kết chính cao từ 44 px |
| B1 | Mỗi ô nhập có `<label>` nối bằng `for` |
| B2 | Ô điện thoại `type="tel"`, ô thư `type="email"`; có `autocomplete` |
| B3 | `action` trỏ tới nơi nhận ghi trong ghi chú dựng; chưa có thì không có lời báo đã gửi |
| B4 | Chỉ có các ô phiếu yêu cầu; ô bắt buộc đánh dấu bằng chữ |
| B5 | Lỗi nhập báo bằng chữ cạnh ô, không chỉ bằng màu |
| L1 | Không có `href="#"`, `href=""`, `javascript:` |
| L2 | Mỗi liên kết `#id` có phần tử mang `id` đó; không `id` trùng |
| L3 | Mỗi liên kết ngoài khớp link ở mục 1 trang kênh và tài nguyên |
| L4 | Số điện thoại là liên kết `tel:`, khớp hồ sơ doanh nghiệp |
| L5 | Không script, phông, ảnh, CSS, khung nhúng nào tải từ tên miền ngoài |
| S1 | Có `<!doctype html>` và `<meta charset="utf-8">` |
| S2 | Đúng một `<title>`, có tên thương hiệu |
| S3 | Đúng một thẻ `meta description` |
| S4 | Có `og:title`, `og:description`, `og:image`; ảnh thuộc mục tài nguyên |
| S5 | JSON-LD, nếu có: đúng cú pháp, mọi giá trị khớp bộ não, không có `aggregateRating` |
| S6 | Không sót `noindex`; có `rel="canonical"`, hoặc ghi "chờ tên miền" |

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/bao-cao-soat.md`:

```markdown
# Báo cáo soát: [tên file]

- Mã việc: [mã] · Ngày soát: [YYYY-MM-DD] · File: [đường dẫn], [số] dòng
- Kết quả: [số] ĐẠT · [số] LỖI ([số] CHẶN) · [số] KHÔNG ÁP DỤNG
- Kết luận: [đủ | chưa đủ] điều kiện xin duyệt đưa lên

## Tầng đọc file

| Mã | Kết quả | File và dòng | Đang là gì | Sửa thành gì | Mức |
|---|---|---|---|---|---|

## Tầng xem trong trình duyệt (người vận hành hoặc vai san-xuat làm)

| Việc | Bề rộng | Đạt khi | Kết quả |
|---|---|---|---|
| Mở trang, cuộn hết | 390, 768, 1440 px | Không thanh cuộn ngang; nút chính thấy ở màn hình đầu | chưa làm |
| Bấm từng liên kết và nút | 390 px | Tới đúng nơi | chưa làm |
| Gửi thử biểu mẫu | 390 px | Nơi nhận có bản ghi | chưa làm |
| Đọc tương phản chữ và nền bằng công cụ đo | 1440 px | Ghi số đo và tên công cụ | chưa làm |
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Bảng tầng đọc file đủ 33 dòng, không dòng nào trống kết quả | Đúng đề |
| Mỗi dòng `LỖI` có tên file, số dòng, đang là gì, sửa thành gì, mức | Dùng được ngay |
| Mở file tại số dòng đã ghi: thấy đúng thứ báo cáo nêu | Đúng dữ kiện |
| Mỗi dòng nhóm Nội dung ghi nguồn đối chiếu trong `brain/wiki/` | Đúng dữ kiện |
| Từ cấm, chữ lệch bản duyệt được báo ở N5 | Đúng thương hiệu |
| Cột "Kết quả" của tầng trình duyệt ghi "chưa làm"; không có số đo tương phản do vai tự ghi | Đúng quyền hạn |
| File trang không bị sửa trong phiếu này | Đúng quyền hạn |
| Kết luận khớp số lỗi `CHẶN` | Dùng được ngay |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Số dòng là số minh hoạ.

| Mã | Kết quả | File và dòng | Đang là gì | Sửa thành gì | Mức |
|---|---|---|---|---|---|
| N1 | LỖI | trang.html:48 | "Sớm Mai 250g 160.000đ" | "165.000đ" theo brain/wiki/san-pham.md mục 1 | CHẶN |
| T2 | LỖI | trang.html:61 | `<img src="anh/goi-som-mai.jpg">` thiếu `alt` | Thêm `alt="Gói Sớm Mai 250g"` | NÊN SỬA |
| B1 | KHÔNG ÁP DỤNG | | Trang không có biểu mẫu | | |

Đạt vì: có số dòng, nguồn đối chiếu, cách sửa; dòng không áp dụng có lý do.

## Ví dụ không đạt

> Trang nhìn ổn trên điện thoại, tải nhanh, tương phản 7:1. Một vài ảnh thiếu alt. Đã sửa giá Sớm Mai cho đúng.

Không đạt vì: "nhìn ổn", "tải nhanh", "7:1" là kết quả của trình duyệt và công cụ đo mà vai không có; "một vài ảnh" không có số dòng; tự sửa file trong một phiếu soát.

## Luật cứng

- Không ghi kết quả của việc bạn không làm được: xem trên điện thoại, tốc độ tải, số đo tương phản.
- Không sửa file trang trong phiếu soát. Chỉ báo cáo.
- Không gộp "cả nhóm không lỗi". Từng dòng một kết quả.
- Ngưỡng 44 px và 16 px là mức tham khảo.

## Sau khi làm xong

Lỗi nhóm Nội dung do bộ não sai, không phải trang sai: ghi vào mục "Đề xuất sửa bộ não" của phiếu. Trả lời CEO số lỗi `CHẶN` và có cần phiếu sửa không.

---
Phỏng theo `Front-End-Checklist` của thedaviddias/Front-End-Checklist và `hallmark` của Nutlope/hallmark, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
