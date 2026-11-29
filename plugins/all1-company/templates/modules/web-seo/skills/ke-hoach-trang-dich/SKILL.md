---
name: ke-hoach-trang-dich
description: "Dùng khi phiếu việc cần một trang đích hoặc trang giới thiệu mới cho thương hiệu và chưa có kế hoạch trang nào được chủ chọn. Dấu hiệu: chiến dịch cần nơi để dẫn khách về, chưa có dòng mã nào. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Kế hoạch trang đích

Trang bắt đầu từ một việc khách đến để làm, không bắt đầu từ một mẫu trang có sẵn.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ke-hoach-trang-dich`.
- Không dùng khi kế hoạch đã được chủ chọn hướng: dùng `dung-trang-dich`.
- Không dùng cho trang đang có: dùng `lam-moi-trang-hien-co`.
- Không viết chữ của trang. Skill này liệt kê chữ cần viết; vai `content` viết.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Trang dùng để làm gì, khách tới từ đâu | Phiếu việc, hoặc file chiến dịch trong `brain/du-an/chien-dich/` ghi ở phiếu |
| Khách là ai, nỗi đau | `brain/wiki/khach-hang.md` |
| Sản phẩm, giá, chính sách | `brain/wiki/san-pham.md` |
| Lời khách, số liệu được dùng công khai | `brain/wiki/bang-chung.md` |
| Ảnh, video có quyền dùng | `brain/wiki/kenh-tai-nguyen.md`, mục 3 |
| Tên, địa bàn, kênh | `brain/wiki/ho-so-doanh-nghiep.md` |

Thiếu dòng 1, hoặc trang khách hàng, trang sản phẩm còn ghi `chưa có dữ liệu`: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Trang bằng chứng hoặc mục tài nguyên trống thì vẫn làm, ghi vào cột "Còn thiếu".

## Các bước

1. Viết việc khách đến để làm bằng đúng một động từ: mua, đăng ký, đặt lịch, ghé cửa hàng, nhắn tin, gọi điện. Phiếu nêu hai việc: chọn việc khớp mục tiêu chiến dịch, việc còn lại thành liên kết phụ.
2. Viết hành động chính: chữ trên nút và nơi nút dẫn tới. Nơi dẫn tới phải là kênh có trong `brain/wiki/kenh-tai-nguyen.md` mục 1, hoặc một biểu mẫu. Chưa có nơi nhận biểu mẫu thì ghi `chưa có dữ liệu`.
3. Lập bảng kiểm kê 3 cột. "Có thật": dữ kiện có nguồn trong bộ não. "Có hình": ảnh, video có dòng "Được dùng thương mại" ghi "có". "Còn thiếu": thứ trang cần mà bộ não chưa có.
4. Liệt kê các phần của trang, 5 đến 8 phần kể cả đầu trang và chân trang. Mỗi phần một ý, lấy từ bảng kiểm kê. Phần nào chỉ dựa vào cột "Còn thiếu" thì bỏ.
5. Viết màn hình đầu: một tiêu đề, một câu, một nút chính. Đây là chỗ đặt chữ, chưa phải chữ cuối.
6. Dựng 2 hướng khung dây khác nhau về cấu trúc. Hai hướng phải khác nhau ở ít nhất 2 trong 4 điểm: thứ tự các phần, vị trí hành động chính, một trang cuộn dài hay chia bước, phần nào mang hình. Đổi màu, đổi phông, đổi kiểu nút không tính là một hướng.
7. Mỗi hướng: một tên ngắn, một câu được gì và mất gì, bảng các phần theo thứ tự trên điện thoại.
8. Thử tráo tên: thay tên thương hiệu bằng tên một thương hiệu cùng ngành. Kế hoạch vẫn đúng y nguyên thì còn chung chung: đưa thêm một thứ chỉ thương hiệu này có từ cột "Có thật" lên màn hình đầu.
9. Lập danh sách chữ cần `content` viết, mỗi phần một dòng, kèm số chữ tối đa. Mỗi màn hình tối đa khoảng 80 chữ.
10. Ghi một câu hỏi cho chủ: chọn hướng A hay B.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/ke-hoach-trang.md`:

```markdown
# Kế hoạch trang: [tên ngắn]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- Khách tới từ: [kênh, chiến dịch]
- Việc khách đến để làm: [một động từ]
- Hành động chính: nút "[chữ]" dẫn tới [kênh hoặc biểu mẫu] [nguồn]
- Liên kết phụ: [có thì ghi, không thì "Không có"]

## Kiểm kê

| Có thật (kèm nguồn) | Có hình (đường dẫn file) | Còn thiếu (ai cấp được) |
|---|---|---|

## Hướng A: [tên]

Được gì, mất gì: [một câu]

| Thứ tự | Phần | Ý duy nhất của phần | Lấy từ | Có nút chính |
|---|---|---|---|---|

## Hướng B: [tên]

Được gì, mất gì: [một câu]

| Thứ tự | Phần | Ý duy nhất của phần | Lấy từ | Có nút chính |
|---|---|---|---|---|

Khác hướng A ở: [ít nhất 2 trong 4 điểm cấu trúc]

## Chữ cần Content viết

| Phần | Cần chữ gì | Tối đa bao nhiêu chữ |
|---|---|---|

## Câu hỏi cho chủ

Chọn hướng A hay B? Đề xuất: [A hoặc B], vì [một câu].
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có đúng một việc khách đến để làm và đúng một hành động chính | Đúng đề |
| Có 2 hướng, khác nhau ở ít nhất 2 trong 4 điểm cấu trúc, có ghi rõ khác ở đâu | Đúng đề |
| Mỗi dòng ở cột "Có thật" có nguồn trong `brain/wiki/` | Đúng dữ kiện |
| Không phần nào dựa vào số liệu, lời khách, logo đối tác chưa có trong bộ não | Đúng dữ kiện |
| Màn hình đầu có một thứ lấy từ cột "Có thật" mà thương hiệu cùng ngành không ghi được | Đúng thương hiệu |
| Mỗi phần có một ý và ghi lấy từ đâu; không ô nào để trống | Dùng được ngay |
| Bảng "Chữ cần Content viết" đủ mọi phần có chữ, có số chữ tối đa | Dùng được ngay |
| Nơi nút dẫn tới là kênh có trong bộ não, hoặc ghi `chưa có dữ liệu` | Đúng quyền hạn |
| Không nhắc tên, không mô phỏng trang của một thương hiệu khác | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, trang cho gói "Mỗi tuần một mẻ".

- Việc khách đến để làm: đăng ký. Hành động chính: nút "Nhắn Rang Sớm để đăng ký" dẫn tới Fanpage Facebook.
- Có thật: rang thứ Ba và thứ Sáu; giao trong 48 giờ sau khi rang, nội thành TP.HCM; 4 gói mỗi tháng, 590.000đ [nguồn: brain/wiki/san-pham.md]. Còn thiếu: ảnh mẻ rang, lời khách được dùng công khai.
- Hướng A "Lịch rang đi trước": mở bằng lịch rang thứ Ba, thứ Sáu, rồi gói đăng ký, rồi nút. Được: khác mọi trang bán cà phê. Mất: giá nằm ở màn hình thứ ba.
- Hướng B "Ba bước": chia 3 bước chọn gu, chọn ngày nhận, nhắn đăng ký; nút ở cuối bước 3. Được: ít chữ. Mất: phải cuộn hết mới thấy nút.

Đạt vì: một việc, một nút, hai hướng khác thứ tự phần và vị trí nút, dữ kiện có nguồn, thứ thiếu được ghi là thiếu.

## Ví dụ không đạt

> Hướng A: nền trắng, nút cam. Hướng B: nền kem, nút nâu. Trang có phần "Hơn 5.000 khách tin dùng", dãy logo báo chí, đồng hồ đếm ngược ưu đãi. Bố cục làm giống trang của một chuỗi cà phê lớn.

Không đạt vì: hai hướng chỉ khác màu; con số khách và logo báo chí không có trong bộ não; đồng hồ đếm ngược không gắn với khuyến mãi nào trong trang sản phẩm; mô phỏng trang của thương hiệu khác.

## Luật cứng

- Phiếu ghi "làm giống thương hiệu X" hoặc dán link trang của người khác làm mẫu: đặt `KẸT`.
- Không đưa vào kế hoạch phần lời khen, con số, dãy logo khi bộ não chưa có. Ghi vào "Còn thiếu".
- Không viết chữ cuối của trang. Chỗ đặt chữ ghi rõ là chỗ đặt chữ.
- Không tự chọn hướng thay chủ. Kế hoạch dừng ở `CHỜ CHẤM`.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Trang nào cũng có phần lời khen, cứ để sẵn" | Để sẵn ô lời khen là mời người sau bịa cho đầy. Chưa có thì không có phần đó. |
| "Hai hướng giống cấu trúc cho chủ dễ chọn" | Chủ cần chọn cách khách đi qua trang, không chọn màu. Màu đã có bộ nhận diện. |

## Sau khi làm xong

Mỗi dòng ở cột "Còn thiếu" ghi vào mục "Đề xuất sửa bộ não" của phiếu: trang nào, cần thêm gì, ai cấp được. Trả lời CEO: cần một phiếu cho `content` viết chữ sau khi chủ chọn hướng.

---
Phỏng theo `hallmark` của Nutlope/hallmark và `html-wireframe` của plannotator/effective-html, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
