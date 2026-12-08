---
name: bo-nhan-dien-thuong-hieu
description: "Dùng khi trang bộ nhận diện còn ghi CHƯA DUYỆT, khi thương hiệu chưa có logo, màu, phông chữ thống nhất, hoặc khi chủ vừa đưa logo, màu, phông mới cần ghi lại. Skill của vai Media. CEO giao việc này cho media và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bộ nhận diện thương hiệu

Ghi đúng thứ thương hiệu đang có trước, đề xuất sau; ít màu, ít phông, một khung cho mọi video.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: bo-nhan-dien-thuong-hieu`: trang `wiki/bo-nhan-dien.md` còn `CHƯA DUYỆT`, hoặc chủ đưa logo, màu, phông mới.
- Không dùng cho giọng nói và từ cấm (skill `chien-luoc-thuong-hieu` của Leader), hình cho một bài (skill `anh-bai-dang-banner`), bộ file dựng một video (skill `video-mot-khung-hinh`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Lời chủ về logo, màu, phông, nơi để file | Mục "Từ buổi phỏng vấn" của trang bộ nhận diện |
| File chủ gửi: logo, bảng màu, phông | `dau-vao/`, tìm bằng Glob |
| Định vị và ba tính từ tả giọng | `wiki/thuong-hieu.md` mục 1 và mục 3 |

Phải đề xuất màu hoặc phông mà mục 1 hoặc mục 3 của trang thương hiệu còn ghi `chưa có dữ liệu`: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Xếp từng thứ trong logo, màu, phông vào "đã có" (chủ nêu ở mục "Từ buổi phỏng vấn" hoặc có file trong `dau-vao/`) hoặc "chưa có".
2. Thứ đã có: chép đúng tên màu, mã hex, tên phông, đường dẫn file. Không đổi sắc độ, không thêm màu, không thay phông. Logo là file `.svg`: đọc mã hex trong file. Chỉ có lời tả màu hoặc logo dạng ảnh: ghi mã hex gần nhất kèm nhãn `[GIẢ ĐỊNH]` và câu hỏi xác nhận vào phiếu.
3. Thứ chưa có: ghi 2 phương án vào file phương án theo mẫu. Mỗi phương án tối đa 3 màu có mã hex (nền, chữ, nhấn) và 2 phông (tiêu đề, nội dung), chọn trong hai phông đi kèm VanPhongAI, đủ dấu tiếng Việt, giấy phép OFL: Be Vietnam Pro, Noto Sans (file ở `.claude/skills/autovideo/phong-chu/`, dựng video không phải tải gì). Phông khác (Roboto, Inter, Lora…) chỉ khi chủ đã có file và để vào `dau-vao/`; không bảo chủ tải, không tải từ mạng. Lý do trích một câu của trang thương hiệu. Hai phương án khác nhau ở màu nền hoặc màu nhấn. Chưa có logo: không vẽ logo, ghi `chưa có dữ liệu` ở mục 1.
4. Có phương án chờ chủ chọn: dừng, tự chấm, đặt `CHỜ CHẤM`. Làm tiếp từ bước 5 khi phiếu được giao ghi phương án chủ đã chọn.
5. Viết đủ 6 mục của trang. Giữ nguyên tiêu đề mục và cột, không sửa mục "Từ buổi phỏng vấn", ô chưa biết ghi `chưa có dữ liệu`.
   - Mục 1 và "File nguồn": đường dẫn file gốc. Chủ chưa có quy định thì vùng trống mỗi phía bằng nửa chiều cao logo. Không được: kéo méo, xoay, đổi màu, đặt trên nền rối.
   - Mục 2: thêm dưới bảng dòng "Cặp màu cần xem thử" theo mẫu.
   - Mục 4: chép bảng "Khung video cố định", ghi thêm màu và phông của từng vùng vào cột "Quy tắc".
   - Mục 5: một dòng cho mỗi tỉ lệ 1:1 (1080 × 1080), 4:5 (1080 × 1350), 9:16 (1080 × 1920). Lề an toàn 54 px mỗi cạnh; tỉ lệ 9:16 thì chữ nằm trong y 288 đến 1248 và x 120 đến 888, vì giao diện nền tảng che phần còn lại (mức tham khảo, người thao tác xem thử). Logo ở cùng một góc cho mọi tỉ lệ.
   - Mục 6: mỗi cột 3 đến 5 dòng. Cột "Không nên" luôn có: hình người thật khi chưa có phép, logo hoặc bao bì của bên khác, hình lấy trên mạng không rõ quyền, chữ nằm sẵn trong hình.
6. Ghi bản phác `thanh-pham/<mã việc>/khung-video.svg` với `viewBox="0 0 1080 1920"`: mỗi vùng của mục 4 một hình chữ nhật đúng toạ độ, tô bằng màu của trang.
7. Đặt dòng trạng thái của trang là `CHƯA DUYỆT`. Sửa "Cập nhật" thành ngày hôm nay.

### Khung video cố định

Khung 1080 × 1920, y tính bằng px từ mép trên.

| Vùng | Vị trí | Nội dung | Quy tắc |
|---|---|---|---|
| Tiêu đề | Trên, y 288 đến 480 | Chữ trên màn hình của câu mở đầu | Hiện từ giây 0, giữ suốt video; tối đa 2 dòng |
| Hình minh hoạ | Giữa, y 480 đến 1056; nền hình được tràn hết khung | Mỗi ý một hình | Phần chính của hình nằm trong vùng; chuyển chậm, phóng nhẹ; không có chữ trong hình |
| Phụ đề | Dưới, y 1056 đến 1200 | Lời đọc | Mỗi lần 3 đến 5 tiếng; chữ từ 60 px, có viền; không che hình chính |
| Tên kênh | Trái, y 1200 đến 1248 | Tên ở mục 1 của `wiki/kenh-tai-nguyen.md` | Chữ nhỏ, đứng yên suốt video |
| Thanh tiến trình | Ngay trên tiêu đề, y 280 đến 288 | Chạy theo thời lượng | Màu nhấn |

## Mẫu đầu ra

Trong `wiki/bo-nhan-dien.md`, dòng thêm dưới bảng của mục 2:

```markdown
Cặp màu cần xem thử trên điện thoại: chữ [mã hex] trên nền [mã hex]; nhấn [mã hex] trên nền [mã hex].
```

File phương án `thanh-pham/<mã việc>/phuong-an-nhan-dien.md`:

```markdown
# Phương án bộ nhận diện [mã việc]

Giữ nguyên vì chủ đã có: [logo, màu, phông nào] [nguồn]

| Thứ | Phương án 1 | Phương án 2 |
|---|---|---|
| Màu nền, chữ, nhấn | [3 tên màu kèm mã hex] | |
| Phông tiêu đề, nội dung | [2 tên phông] | |
| Lý do | "[câu trích]" [nguồn: wiki/thuong-hieu.md, mục] nên [chọn gì] | |

Câu hỏi cho chủ: chọn phương án 1 hay phương án 2?
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Trang đủ 6 mục, giữ nguyên tiêu đề mục và cột, không ô nào để trống | Đúng đề |
| Tối đa 3 màu, màu nào cũng có mã hex 6 ký tự; đúng 2 phông | Đúng đề |
| Mục 4 đủ 5 vùng, toạ độ y trùng với bảng khung cố định: 288, 480, 1056, 1200, 1248 | Dùng được ngay |
| Mục 5 có một dòng cho mỗi tỉ lệ 1:1, 4:5, 9:16, đủ kích thước px, lề an toàn, vị trí logo | Dùng được ngay |
| Thứ chủ đã có trùng từng ký tự với lời chủ hoặc file chủ gửi; không có tỉ lệ tương phản ghi bằng số | Đúng dữ kiện |
| Mỗi phương án đề xuất có một câu trích từ trang thương hiệu làm lý do | Đúng thương hiệu |
| Dòng trạng thái của trang là `CHƯA DUYỆT`; Media không ghi gì vào "Lịch sử duyệt" | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm chưa có màu và phông. Một phương án đề xuất để chủ chọn:

> Phương án 1. Nền kem `#F5EFE6`, chữ nâu đậm `#3B2A20`, nhấn cam đất `#C8553D`. Phông tiêu đề Be Vietnam Pro, phông nội dung Noto Sans.
> Lý do: trang thương hiệu ghi giọng "gần gũi, rõ ràng, không khoa trương" nên chọn nền ấm, chữ đậm và chỉ một màu nhấn.

Đạt vì: 3 màu đều có mã hex, 2 phông nằm trong danh sách đủ dấu, lý do trích từ trang thương hiệu, để chủ chọn.

## Ví dụ không đạt

> Rang Sớm dùng 6 màu: nâu, kem, cam, xanh lá, vàng, đỏ. Phông Poppins cho hiện đại. Độ tương phản đạt 7:1. Đã cập nhật trang và ghi ĐÃ DUYỆT.

Không đạt vì: 6 màu, không có mã hex; phông ngoài danh sách đủ dấu; tỉ lệ 7:1 không ai tính; tự ghi `ĐÃ DUYỆT`, việc chỉ CEO làm sau khi chủ duyệt; không có lý do từ trang thương hiệu.

## Luật cứng

- Thương hiệu đã có logo, màu, phông: chép đúng, không làm mới. Thấy cần đổi thì ghi đề xuất vào phiếu.
- Không khẳng định độ tương phản hoặc độ dễ đọc bằng con số. Người xem trên điện thoại mới kết luận.
- Không ghi `ĐÃ DUYỆT`, không ghi "Lịch sử duyệt": hai chỗ đó chỉ CEO ghi sau khi chủ nói duyệt.
- Không vẽ logo. Bản phác SVG là sơ đồ vị trí, không phải thành phẩm.

## Sau khi làm xong

- Ghi vào mục "Kết quả" của phiếu: cặp màu nào cần người thao tác xem thử trên điện thoại. CEO báo không đạt: đề xuất màu khác qua phiếu.
- Chủ đổi logo, màu, phông sau khi trang đã duyệt: gạch thông tin cũ, ghi ngày hết hiệu lực, đặt trang về `CHƯA DUYỆT`.

---
Phỏng theo `46-brand-guideline` của minhnv0807/ai-business-skills, giấy phép MIT, và `theme-factory` của anthropics/skills, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
