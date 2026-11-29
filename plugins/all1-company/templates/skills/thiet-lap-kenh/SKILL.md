---
name: thiet-lap-kenh
description: "Dùng khi thương hiệu mở một kênh mới, khi trang kênh và tài nguyên còn trống, hoặc khi cần soát lại hồ sơ các kênh sau khi đổi thương hiệu hay bộ nhận diện. Skill của vai Social. CEO giao việc này cho social và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Thiết lập kênh

Soát kênh bằng thứ người vận hành đã chép lại, không bằng trí nhớ về nền tảng; thay đổi trên kênh chờ chủ duyệt.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: thiet-lap-kenh`: mở kênh mới, mục 1 của trang kênh `brain/wiki/kenh-tai-nguyen.md` còn `chưa có dữ liệu`, hoặc soát lại sau khi thương hiệu, bộ nhận diện đổi.
- Không dùng để viết bài ghim (skill `bai-dang-mang-xa-hoi` của Content) hay làm ảnh đại diện, ảnh bìa (skill `anh-bai-dang-banner` của Media).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Hồ sơ hiện tại của từng kênh | `brain/dau-vao/<YYYY-MM-DD>-ho-so-kenh-<kênh>.md` do người vận hành chép, lấy file mới nhất |
| Tên thương hiệu, bán gì trong một câu | `brain/wiki/ho-so-doanh-nghiep.md`, mục 1 |
| Định vị, xưng hô, từ cấm | `brain/wiki/thuong-hieu.md` |
| Logo, màu | `brain/wiki/bo-nhan-dien.md`, mục 1, 2 |
| Giá, chính sách | `brain/wiki/san-pham.md` |

Thiếu một dòng: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu file hồ sơ kênh: ghi tên file cần có và 7 thứ người vận hành phải chép: tên kênh, mô tả, link, bài ghim, ảnh đại diện, ảnh bìa, giới hạn ký tự của ô mô tả đọc trên nền tảng. Kênh chưa tạo: file ghi "chưa tạo".

## Các bước

1. Đọc file hồ sơ của từng kênh. File có mật khẩu, mã đăng nhập: không chép sang đâu, ghi tên file vào phiếu để CEO báo chủ.
2. Soát 6 dòng của bảng trong mẫu. Mỗi dòng ghi "đạt", "không đạt" hoặc `chưa có dữ liệu`, kèm câu chép từ file hồ sơ. Kênh chưa tạo: cả 6 dòng ghi "không đạt".
3. Con số và quy định của nền tảng (giới hạn ký tự, số hashtag, kích thước ảnh, điều cấm): chỉ ghi khi file hồ sơ kênh hoặc trang kênh có ghi, kèm nguồn. Không có: ghi `chưa có dữ liệu` và đưa vào dòng "Người vận hành cần kiểm trên nền tảng".
4. Viết bản mô tả đề xuất cho từng kênh, tối đa 3 câu: bán gì cho ai; một điểm khác lấy từ mục 1 của `thuong-hieu.md`; một cách liên hệ. Giá, chính sách chép nguyên văn từ `san-pham.md`. Đếm ký tự kể cả dấu cách, ghi số. Đã có giới hạn thì không vượt.
5. Lập quy ước đề xuất đủ 4 cột của mục 2 trang kênh. Con số, điều cấm theo bước 3. Hashtag: tên thương hiệu viết liền không dấu và hashtag kênh đang dùng. Lời mời: cách liên hệ ở dòng soát 3.
6. Lập danh sách thay đổi: mỗi dòng "không đạt" một việc, ghi đang là gì, đổi thành gì. Bài ghim thì ghi "cần mở việc cho `content`", ảnh thì ghi "cần mở việc cho `media`".
7. Ghi vào mục 1, mục 2 của trang kênh những ô file hồ sơ kênh đã xác nhận, kèm `[nguồn: tên file]`. Ô chỉ là đề xuất của bạn: chưa ghi. Không ghi cột "Giờ đăng tốt". Sửa dòng "Cập nhật".
8. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/thiet-lap-kenh.md`:

````markdown
# Thiết lập kênh: [tên các kênh]

- Mã việc: [mã] · File hồ sơ kênh đã đọc: [tên file từng kênh]

## [Tên kênh]

| Số | Soát | Đạt khi | Đang có, chép từ file hồ sơ | Kết quả |
|---|---|---|---|---|
| 1 | Tên kênh | Đủ tên thương hiệu, đúng từng chữ | | |
| 2 | Mô tả | Nói rõ bán gì, cho ai; trong giới hạn ký tự: [số, nguồn; hoặc chưa có dữ liệu] | | |
| 3 | Liên hệ | Có một link hoặc một cách liên hệ | | |
| 4 | Ảnh đại diện, ảnh bìa | Logo, màu trùng `bo-nhan-dien.md` | | |
| 5 | Bài ghim | Có bài ghim giới thiệu thương hiệu | | |
| 6 | Giá, chính sách trong mô tả | Khớp từng chữ `san-pham.md` | | |

Bản mô tả đề xuất, [số] ký tự. Dữ kiện đã dùng: [dữ kiện, nguồn].

```text
[người vận hành chép nguyên khối này sau khi chủ duyệt]
```

| Độ dài chú thích | Hashtag | Lời mời hành động hay dùng | Điều cấm của nền tảng cần nhớ |
|---|---|---|---|
| [số, nguồn; hoặc chưa có dữ liệu] | | | [có nguồn; hoặc chưa có dữ liệu] |

## Thay đổi chờ chủ duyệt

| Số | Kênh | Đổi gì | Đang là | Đổi thành |
|---|---|---|---|---|

## Ghi chú

- Người vận hành cần kiểm trên nền tảng: [con số, quy định còn chưa có dữ liệu, của kênh nào; hoặc "Không có"]
- Đã ghi vào trang kênh: [mục, kênh, ô, nguồn; hoặc "Không có"]
````

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi kênh đủ 6 dòng soát, dòng nào cũng có kết quả và câu chép từ file hồ sơ | Đúng đề |
| Mỗi kênh có một bản mô tả đề xuất kèm số ký tự; câu đầu nói bán gì cho ai | Đúng đề |
| Mỗi con số, quy định của nền tảng có nguồn; không có thì ghi `chưa có dữ liệu` | Đúng dữ kiện |
| Giá, chính sách trong bản mô tả khớp từng chữ `san-pham.md`; khối mô tả không có `[GIẢ ĐỊNH]` | Đúng dữ kiện |
| Bản mô tả đúng xưng hô, không có từ cấm | Đúng thương hiệu |
| Mỗi dòng thay đổi đủ kênh, đổi gì, đang là, đổi thành | Dùng được ngay |
| Ô ghi vào trang kênh đều có nguồn; không file nào có mật khẩu, mã đăng nhập; không có chữ "đã đổi" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, kênh Fanpage Facebook. File hồ sơ không ghi giới hạn ký tự.

- Dòng 2, mô tả đang là "Cà phê sạch cho mọi nhà": không đạt, không nói bán cho ai; giới hạn ký tự `chưa có dữ liệu`.
- Dòng 6, mô tả đang ghi "Giao trong 24 giờ": không đạt, `san-pham.md` ghi "giao trong 48 giờ sau khi rang".

Bản mô tả đề xuất, 174 ký tự:

> Rang Sớm: cà phê rang mới, giao theo tuần cho người pha tại nhà. Rang thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang, nội thành TP.HCM. Nhắn tin cho trang để đặt gói 250g.

Đạt vì: dòng không đạt có câu đang dùng và câu đối chiếu; chính sách chép đúng trang sản phẩm; có số ký tự; giới hạn chưa biết ghi `chưa có dữ liệu`.

## Ví dụ không đạt

> Tên kênh: Rang Sớm Coffee Official. Mô tả: "Cà phê ngon nhất Sài Gòn, cam kết giao 24 giờ". Nền tảng cho mô tả tối đa 100 ký tự, 5 hashtag. Đã đổi mô tả trên Fanpage.

Không đạt vì: tên thêm chữ ngoài tên thương hiệu; "ngon nhất", "cam kết" là từ cấm; "24 giờ" lệch trang sản phẩm; "100 ký tự", "5 hashtag" là con số không có nguồn; báo "đã đổi" khi chưa có lời duyệt.

## Luật cứng

- Không ghi con số, quy định của nền tảng theo trí nhớ. Nguồn chỉ có hai: file hồ sơ kênh, trang kênh.
- Đổi tên, mô tả, link, ảnh, bài ghim là đưa nội dung ra ngoài: dừng ở `CHỜ DUYỆT`. Bạn chỉ đặt `CHỜ CHẤM`, không báo "đã đổi".
- Không ghi mật khẩu, mã đăng nhập, cookie vào bất kỳ file nào.
- Không tạo kênh, không đăng ký tài khoản, không viết bài ghim, không làm ảnh.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Giới hạn mô tả của nền tảng này ai cũng biết" | Nền tảng đổi giới hạn theo thời gian. Ghi `chưa có dữ liệu` để người vận hành kiểm. |
| "Chỉ sửa vài chữ trong mô tả, khỏi duyệt" | Mô tả là thứ mọi khách nhìn thấy. Một chữ cũng là nội dung mới. |

## Sau khi làm xong

- Trả lời CEO: kênh nào có dòng không đạt, con số nào chờ người vận hành kiểm, việc cần mở cho vai nào.
- Phiếu được giao lại kèm lời duyệt của chủ: ghi quy ước đã duyệt vào mục 2 của trang kênh, rồi dùng skill `ban-giao-all1` tạo gói ALL1 Browser. Mỗi kênh một file `mo-ta-<kênh>.txt` chỉ chứa khối mô tả; bảng "Việc cần làm" chép từ danh sách thay đổi.

---
Phỏng theo `11-thiet-lap-kenh` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
