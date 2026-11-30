# Bảng việc

Mỗi việc một file trong thư mục này. Không có file thì việc đó không tồn tại.

- Mẫu phiếu: `brain/forms/phieu-viec.md`
- Tên file: `<mã phiếu>-<tên ngắn>.md`, ví dụ `261129-01-kich-ban-ca-phe-mat-mui.md`, phiếu con `261129-01a-quet-noi-dau.md`.
- Mã phiếu: phiếu `phong` và `le` do CEO cấp, dạng `YYMMDD-NN`, ví dụ `261130-09`. Phiếu `con` mang mã phiếu phòng cha cộng một chữ thường theo thứ tự, ví dụ `261130-09a`, `261130-09b`; chỉ trưởng phòng của phiếu cha cấp. Không ai khác lấy số trong dãy của CEO, nên hai đoạn chat tạo phiếu cùng lúc không trùng mã.
- Trước khi ghi một phiếu mới: liệt kê lại `brain/tasks/` ngay lúc đó. Đã có file nào mang mã định dùng: lấy mã kế tiếp, không ghi đè. Ghi xong thì đọc lại ô `ma` của file vừa ghi.
- Mã việc: hai phần đầu của tên file, ví dụ `261129-01`
- Trạng thái và người được đổi trạng thái: mục 5 của `CLAUDE.md`

CEO tạo phiếu phòng (`loai_phieu: phong`) và việc lẻ (`le`), đổi hạn và người chấm. Trưởng phòng tạo phiếu con (`con`) trong phiếu phòng của mình, chọn người làm trong phòng. Ai tạo loại phiếu nào: mục 5 của `CLAUDE.md`.

Phiếu con mang mã phiếu phòng cha cộng một chữ thường, ô `phieu_phong` ghi mã phiếu phòng cha. Phiếu phòng ghi danh sách mã phiếu con ở mục "Phiếu con".

| Ai | Được ghi vào phiếu |
|---|---|
| Trưởng phòng | Trong phiếu phòng: mục "Phiếu con", "Kết quả" (bản gộp), "Tự chấm"; trạng thái `ĐANG LÀM`, `CHỜ CHẤM`, `KẸT`. Trong phiếu con: tạo phiếu ở `MỚI`, nhắn ＠[người làm], và mục "Chấm chéo" khi chấm |
| Người làm | Mục "Kết quả", "Gửi vai kế tiếp", "Tự chấm", "Đề xuất sửa bộ não"; ô `diem_tu_cham`; trạng thái `ĐANG LÀM`, `CHỜ CHẤM`, `KẸT` |
| Người chấm | Mục "Chấm chéo"; ô `diem_cham_cheo`; trạng thái `CẦN SỬA` khi dưới 8 điểm, `KẸT` khi không chấm được |
| CEO | Mọi phần còn lại, gồm ô `vong_cham`, mục "Chủ duyệt", trạng thái `CHỜ DUYỆT`, `CHỜ VẬN HÀNH`, `XONG`, `HUỶ` |

Ai cập nhật cũng thêm một dòng vào "Nhật ký" và sửa `cap_nhat`.

Một việc có tối đa 2 vòng chấm. Bảng "Chấm chéo" vì vậy có đúng 2 dòng.

Phiếu đã `XONG` hoặc `HUỶ` quá 30 ngày: CEO chuyển vào `brain/luu-tru/tasks/`.
