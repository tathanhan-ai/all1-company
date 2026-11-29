---
name: xuat-tai-lieu
description: "Dùng khi chủ cần một file Word, slide, Excel hoặc PDF dựng từ nội dung đã có trong bộ não hoặc từ thành phẩm đã duyệt, ví dụ báo cáo tuần, kế hoạch chiến dịch, bộ nhận diện, bảng giá, để in, trình bày hoặc gửi cho người ngoài công ty. Skill của CEO."
---

# Xuất tài liệu

Xuất là đổi dạng, không phải viết mới. File xuất ra chỉ chứa những gì đã có trong bộ não hoặc trong một thành phẩm đã duyệt.

## Khi nào dùng

- Chủ nhắn cần một file để in, trình bày hoặc gửi đi, và nội dung đã có sẵn.
- Không dùng khi nội dung chưa có: mở phiếu việc cho đúng vai viết trước, rồi mới xuất.
- Không dùng để tạo hình cho bài đăng: đó là skill `anh-bai-dang-banner` của Media.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| File nguồn | Một trang trong `brain/wiki/`, một báo cáo trong `brain/nhat-ky/`, một kế hoạch trong `brain/du-an/chien-dich/`, hoặc thành phẩm trong `brain/thanh-pham/` |
| Dạng file chủ muốn | Chủ nói: Word, slide, Excel hoặc PDF |
| File này cho ai | Chủ nói: dùng nội bộ, hoặc gửi cho ai bên ngoài |
| Màu, phông, logo | `brain/wiki/bo-nhan-dien.md` |

Thiếu một dòng: hỏi chủ đúng một câu. File nguồn còn ghi `CHƯA DUYỆT`: nói rõ với chủ và hỏi có xuất bản nháp không.

## Các bước

1. Tạo một phiếu việc cho việc xuất, người làm là `ceo`, ghi file nguồn vào "Đầu vào".
2. Đọc file nguồn. Đánh dấu mọi chỗ còn `[GIẢ ĐỊNH]` hoặc "chưa có dữ liệu".
3. Xem trong danh sách skill của phiên có skill tạo đúng dạng file chủ cần hay không. Các skill này thường mang tên `docx`, `pptx`, `xlsx`, `pdf`, có thể có tiền tố đứng trước.
4. Có skill đó: dùng nó để tạo file, theo đúng hướng dẫn của skill đó.
5. Không có skill đó, hoặc skill báo thiếu phần mềm trên máy: tạo một file `.html` tự đủ, không tải gì từ mạng, dùng màu và phông trong bộ nhận diện. Bảng tính thì tạo file `.csv`. Nói với chủ: mở file HTML bằng trình duyệt rồi chọn in thành PDF.
6. Giữ nguyên chữ của nguồn. Chỉ được: đổi bố cục, thêm tiêu đề, mục lục, số trang, ngày xuất, tên thương hiệu.
7. Ghi file vào `brain/thanh-pham/<mã việc>/`, ghi đường dẫn vào phiếu.
8. File gửi cho người ngoài công ty: đặt phiếu `CHỜ DUYỆT`, báo chủ đường dẫn và danh sách chỗ đã đánh dấu ở bước 2. File dùng nội bộ: đặt `XONG`.

## Mẫu đầu ra

File xuất nằm ở `brain/thanh-pham/<mã việc>/<tên-ngắn>.<docx|pptx|xlsx|pdf|html|csv>`. Kèm một file `ghi-chu-xuat.md`:

```markdown
# Ghi chú xuất [mã việc]

- File nguồn: [đường dẫn], trạng thái duyệt của nguồn: [ĐÃ DUYỆT | CHƯA DUYỆT]
- Dạng file: [dạng], tạo bằng: [tên skill đã dùng | HTML tự đủ]
- File này cho: [nội bộ | tên người nhận bên ngoài]
- Phần đã bỏ khi xuất: [ghi chú nội bộ, đường dẫn file, điểm chấm; hoặc "Không có"]
- Chỗ còn `[GIẢ ĐỊNH]` hoặc "chưa có dữ liệu" trong nguồn: [danh sách, hoặc "Không có"]
- Thứ đã thêm ngoài nguồn: [tiêu đề, mục lục, ngày xuất; hoặc "Không có"]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đúng dạng file chủ yêu cầu, mở được | Đúng đề |
| Mọi câu, mọi số trong file xuất đều có trong file nguồn | Đúng dữ kiện |
| File gửi ra ngoài không còn `[GIẢ ĐỊNH]`, không còn "chưa có dữ liệu" bị che đi | Đúng dữ kiện |
| Màu, phông, logo theo `brain/wiki/bo-nhan-dien.md` | Đúng thương hiệu |
| File gửi ra ngoài không chứa ghi chú nội bộ, điểm chấm, tên vai AI | Dùng được ngay |
| Có `ghi-chu-xuat.md` đủ 6 dòng | Dùng được ngay |
| File gửi ra ngoài dừng ở `CHỜ DUYỆT` | Đúng quyền hạn |

## Ví dụ đạt

Chủ Rang Sớm cần bảng giá dạng PDF để gửi một quán cà phê. Nguồn: `brain/wiki/san-pham.md`, đã duyệt.

> Đã xuất `brain/thanh-pham/261203-02/bang-gia-rang-som.html`, 1 trang, 3 sản phẩm với giá chép từ trang sản phẩm. Phiên không có skill tạo PDF, nên anh mở file bằng trình duyệt rồi in thành PDF. File gửi ra ngoài: phiếu 261203-02 đang `CHỜ DUYỆT`.

Đạt vì: giá lấy nguyên từ nguồn, nói rõ cách có PDF, dừng ở cổng duyệt.

## Ví dụ không đạt

> Đã làm bảng giá PDF, em thêm mục "Ưu đãi cho đại lý: giảm 15% từ 20 gói" cho hấp dẫn và gửi luôn cho quán rồi ạ.

Không đạt vì: ưu đãi 15% không có trong nguồn; gửi cho người ngoài khi chưa có lời duyệt; không có ghi chú xuất.

## Luật cứng

- Không thêm dữ kiện, lời hứa, giá hay ưu đãi nào không có trong nguồn.
- Không gửi file cho ai. CEO chỉ tạo file; chủ là người gửi.
- Không cài phần mềm để xuất file. Thiếu thì dùng HTML.
- Thấy nguồn sai hoặc thiếu: không sửa trong file xuất. Mở phiếu cho chủ trang sửa nguồn trước.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thêm một câu giới thiệu cho tròn" | Câu mới là nội dung mới. Mở phiếu cho Content viết, qua chấm chéo. |
| "Nguồn ghi chưa có dữ liệu, bỏ dòng đó đi cho đẹp" | Bỏ đi là che. Báo chủ chỗ thiếu trước khi xuất. |

## Sau khi làm xong

Ghi một dòng vào `brain/nhat-ky/` của hôm nay: đã xuất file gì, từ nguồn nào, cho ai.
