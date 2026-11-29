---
name: lam-moi-trang-hien-co
description: "Dùng khi thương hiệu đã có một trang web của chính mình và phiếu việc cần báo cáo tình trạng trang đó, hoặc cần bản chỉnh nhẹ hay bản làm lại theo mức chủ đã chọn. Dấu hiệu: phiếu trỏ tới mã nguồn trang cũ trong đầu vào hoặc link trang của thương hiệu. Skill của vai Web & Tìm kiếm địa phương. CEO giao việc này cho web-seo và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Làm mới trang hiện có

Trang mới được đổi dáng, không được làm rơi một liên kết, một biểu mẫu hay một mã theo dõi nào của trang cũ.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: lam-moi-trang-hien-co`. Phiếu chưa ghi mức: làm lượt 1, báo cáo. Phiếu ghi mức chủ đã chọn và mã phiếu báo cáo: làm lượt 2.
- Trang chưa từng có: dùng `ke-hoach-trang-dich`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Mã nguồn trang cũ | File người vận hành lưu vào `brain/dau-vao/`, ghi ở phiếu. Chưa có file: đọc link trang bằng công cụ đọc web, chỉ khi link đó có ở mục 1 của `brain/wiki/kenh-tai-nguyen.md` |
| Căn cứ trang thuộc về thương hiệu | Link có trong `brain/wiki/kenh-tai-nguyen.md`, hoặc lời chủ xác nhận chép trong phiếu |
| Thứ chủ muốn giữ, điều chủ thấy chưa ổn | Phiếu việc |
| Màu, phông, logo | `brain/wiki/bo-nhan-dien.md` |
| Giá, chính sách hiện hành | `brain/wiki/san-pham.md` |
| Lượt 2: mức chủ đã chọn | Mục "Chủ duyệt" của phiếu báo cáo |

Thiếu mã nguồn và không có link hợp lệ, hoặc không có căn cứ trang thuộc về thương hiệu: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

Lượt 1, báo cáo:

1. Ghi nguồn đã đọc: tên file hoặc link, ngày đọc. Đọc qua link thì ghi "chỉ thấy mã trả về, chưa thấy trang hiển thị".
2. Viết 4 dòng nhận định: trang để làm gì; thứ đang ổn, giữ lại (ít nhất một thứ); dấu hiệu làm ẩu; thứ đang hỏng.
3. Dò dấu hiệu làm ẩu theo 6 nhóm, mỗi dấu hiệu một dòng kèm vị trí trong file: khoảng cách tuỳ tiện không theo một thang; chữ đổ màu chuyển sắc, viền và bóng phát sáng; emoji làm biểu tượng; nhãn viết hoa giãn chữ, quá 4 cỡ chữ; số liệu, lời khen, dãy logo không có nguồn; màu, phông lệch bộ nhận diện.
4. Lập bảng kiểm kê cột "Trước": mọi liên kết, biểu mẫu và từng ô nhập, mã theo dõi và script ngoài, `id` được liên kết trỏ tới. Chép nguyên văn giá trị. Mã theo dõi chỉ ghi tên dịch vụ và số dòng, không chép khoá.
5. So dữ kiện trên trang cũ với bộ não: giá, chính sách, tên, địa chỉ, điện thoại. Mỗi chỗ lệch một dòng.
6. Đề xuất một trong 3 mức, kèm lý do một câu. Không dấu hiệu nào: ghi thẳng "không cần làm mới" và dừng. Dưới 6 dấu hiệu, bố cục đúng việc của khách: chỉnh nhẹ. Từ 6 dấu hiệu hoặc bố cục không dẫn tới hành động chính: làm lại.
7. Dừng, đặt `CHỜ CHẤM`. Không sửa gì trước khi chủ chọn mức.

Lượt 2, sửa theo mức chủ đã chọn:

8. Chỉnh nhẹ: chỉ sửa các dòng báo cáo đã nêu. Giữ bố cục, thứ tự phần, mọi chữ.
9. Làm lại: giữ mọi dữ kiện, chữ, liên kết, biểu mẫu, mã theo dõi; đổi biến màu, phông, bố cục theo bộ nhận diện và theo luật dựng của skill `dung-trang-dich`. Không thêm phần, lời mời hay dữ kiện mà trang cũ không có.
10. Ghi bản mới thành file mới. Không ghi đè file trang cũ.
11. Điền cột "Sau" của bảng kiểm kê: từng dòng "còn nguyên, dòng [số]", "đổi thành [...]", hoặc "bỏ, vì [...]". Dòng "bỏ" phải có trong lời chủ ở phiếu.
12. Chữ sai dữ kiện so với bộ não: không tự sửa. Ghi vào bảng "Dữ kiện lệch" để chủ quyết.

## Mẫu đầu ra

Lượt 1 ghi `brain/thanh-pham/<mã việc>/bao-cao-trang-cu.md`. Lượt 2 ghi thêm `trang-moi.html` cùng thư mục và điền cột "Sau".

```markdown
# Báo cáo trang cũ: [tên trang]

- Mã việc: [mã] · Ngày: [YYYY-MM-DD]
- Nguồn đã đọc: [file hoặc link, ngày đọc]
- Căn cứ trang thuộc về thương hiệu: [nguồn]
- Trạng thái: [báo cáo, chờ chủ chọn mức | bản mới, chưa đưa lên mạng]

## Nhận định

- Trang để làm gì: [...]
- Đang ổn, giữ lại: [...]
- Dấu hiệu làm ẩu: [số] dấu hiệu
- Đang hỏng: [...]

## Dấu hiệu

| Nhóm | Dấu hiệu | File và dòng | Sửa thành gì |
|---|---|---|---|

## Kiểm kê trước và sau

| Loại | Giá trị nguyên văn | Trước: file và dòng | Sau |
|---|---|---|---|
| Liên kết | | | chưa làm |
| Biểu mẫu, ô nhập | | | chưa làm |
| Mã theo dõi | | | chưa làm |

## Dữ kiện lệch với bộ não

| Trang đang ghi | Bộ não ghi | Nguồn |
|---|---|---|

## Đề xuất mức

[Không cần làm mới | Chỉnh nhẹ | Làm lại], vì [một câu]. Câu hỏi cho chủ: chọn mức nào, có thứ gì được bỏ không?
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Lượt 1 không sửa file nào; lượt 2 đúng mức chủ đã chọn | Đúng đề |
| Bảng kiểm kê có đủ mọi `<a href>`, `<form>`, ô nhập, script ngoài của trang cũ | Đúng đề |
| Mỗi dấu hiệu và mỗi dòng kiểm kê có tên file và số dòng | Dùng được ngay |
| Lượt 2: mọi dòng có cột "Sau" đã điền; dòng "bỏ" dẫn được lời chủ | Dùng được ngay |
| Bản mới không có dữ kiện, lời mời, phần nào mà trang cũ không có | Đúng dữ kiện |
| Chỗ lệch với bộ não nằm trong bảng "Dữ kiện lệch", không bị tự sửa | Đúng dữ kiện |
| Màu, phông bản mới khớp `brain/wiki/bo-nhan-dien.md` | Đúng thương hiệu |
| Có căn cứ trang thuộc về thương hiệu; không chép trang của bên khác | Đúng quyền hạn |
| File trang cũ không bị ghi đè; không chép khoá của mã theo dõi | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Tên file, số dòng là số minh hoạ.

| Loại | Giá trị nguyên văn | Trước | Sau |
|---|---|---|---|
| Liên kết | Nút "Nhắn Rang Sớm" tới Fanpage | trang-cu.html:40 | còn nguyên, dòng 31 |
| Biểu mẫu | Ô `name="sdt"` | trang-cu.html:88 | còn nguyên, dòng 70 |
| Mã theo dõi | Mã đo lượt xem, 1 script | trang-cu.html:12 | còn nguyên, dòng 9 |

Dữ kiện lệch: trang ghi "Đậm Đà 115.000đ", bộ não ghi 120.000đ [nguồn: brain/wiki/san-pham.md]. Chờ chủ quyết.

Đạt vì: từng thứ của trang cũ có kết quả rõ ở trang mới, giá lệch được báo chứ không tự đổi.

## Ví dụ không đạt

> Đã làm lại toàn bộ theo phong cách tối giản hiện đại, thêm phần "Khách hàng nói gì" và bộ đếm ưu đãi. Bỏ biểu mẫu cũ vì rườm rà. Tham khảo bố cục trang của Mộc Rang.

Không đạt vì: sửa khi chủ chưa chọn mức; thêm phần và dữ kiện trang cũ không có; bỏ biểu mẫu không có lời chủ; không có bảng trước và sau; lấy trang của bên khác làm mẫu.

## Luật cứng

- Chỉ làm với trang của chính thương hiệu. Link không có trong bộ não và không có lời chủ xác nhận: đặt `KẸT`.
- Không sửa trang đang chạy. Bản mới là một file trong `brain/thanh-pham/`.
- Không lấy trang của bên khác làm mẫu, kể cả để "tham khảo bố cục".
- Phông, ảnh của trang cũ không có trong mục tài nguyên được dùng: ghi vào báo cáo để chủ soát quyền.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Mã theo dõi cũ chắc không ai dùng nữa" | Gỡ là mất số liệu đang đo. Giữ, và hỏi qua phiếu. |
| "Giá trên trang cũ sai, sửa luôn" | Sai ở trang hay ở bộ não thì chủ mới biết. Ghi vào bảng lệch. |

## Sau khi làm xong

Lượt 2 xong: trả lời CEO rằng bản mới cần một phiếu `soat-trang-truoc-khi-dang` trước khi xin duyệt. Dữ kiện lệch do bộ não cũ: ghi vào mục "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo và có sửa đổi từ `unslop` của Damir Sokolovsky (@heydamir), https://github.com/heydamir/unslop, giấy phép CC BY 4.0. Phỏng theo `hallmark` của Nutlope/hallmark, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
