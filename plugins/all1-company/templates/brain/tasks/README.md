# Bảng việc

Mỗi việc một file trong thư mục này. Không có file thì việc đó không tồn tại.

- Mẫu phiếu: `brain/forms/phieu-viec.md`
- Tên file: `<YYMMDD>-<số thứ tự trong ngày>-<tên ngắn>.md`, ví dụ `261129-01-kich-ban-ca-phe-mat-mui.md`
- Mã việc: hai phần đầu của tên file, ví dụ `261129-01`
- Trạng thái và người được đổi trạng thái: mục 5 của `CLAUDE.md`

Chỉ CEO tạo phiếu, đổi người làm, người chấm và hạn.

| Ai | Được ghi vào phiếu |
|---|---|
| Người làm | Mục "Kết quả", "Gửi vai kế tiếp", "Tự chấm", "Đề xuất sửa bộ não"; ô `diem_tu_cham`; trạng thái `ĐANG LÀM`, `CHỜ CHẤM`, `KẸT` |
| Người chấm | Mục "Chấm chéo"; ô `diem_cham_cheo`; trạng thái `CẦN SỬA` khi dưới 8 điểm, `KẸT` khi không chấm được |
| CEO | Mọi phần còn lại, gồm ô `vong_cham`, mục "Chủ duyệt", trạng thái `CHỜ DUYỆT`, `CHỜ VẬN HÀNH`, `XONG`, `HUỶ` |

Ai cập nhật cũng thêm một dòng vào "Nhật ký" và sửa `cap_nhat`.

Một việc có tối đa 2 vòng chấm. Bảng "Chấm chéo" vì vậy có đúng 2 dòng.

Phiếu đã `XONG` hoặc `HUỶ` quá 30 ngày: CEO chuyển vào `brain/luu-tru/tasks/`.
