---
ma: "[YYMMDD-NN cho phiếu phong và le; <mã phiếu phòng><a-z> cho phiếu con, ví dụ 261130-09a]"
ten: "[Tên việc, một dòng, bắt đầu bằng động từ]"
trang_thai: MỚI
loai_phieu: "[phong | con | le]"
phong: "[tên phòng trong brain/doi-ngu/bots.md]"
phieu_phong: "[mã phiếu phòng cha, chỉ với phiếu con; còn lại để trống]"
nguoi_lam: "[tên vai, ví dụ content. Phiếu phòng: trưởng phòng]"
nguoi_cham: "[tên vai, ví dụ leader]"
loai_viec: "[loại việc đúng như ghi trong brain/doi-ngu/bots.md]"
nac_quyen: "[1-5, lấy từ brain/doi-ngu/bots.md]"
han: "[YYYY-MM-DD HH:mm]"
muc_tieu: "[mã mục tiêu hoặc tên chiến dịch, hoặc: việc lẻ]"
phu_thuoc: []
can_chu_duyet: "[có | không]"
diem_tu_cham: ""
diem_cham_cheo: ""
vong_cham: 0
tao_luc: "[YYYY-MM-DD HH:mm]"
cap_nhat: "[YYYY-MM-DD HH:mm]"
---

# [Mã việc] [Tên việc]

## Yêu cầu

- **Kết quả cần có:** [một câu, đo được]
- **Ràng buộc:** [ví dụ: không lộ mặt, dưới 60 giây, đúng bộ nhận diện]
- **Xong khi:** [điều kiện kiểm được]
- **Skill dùng:** [tên skill]

## Đầu vào

- [đường dẫn trang bộ não hoặc thành phẩm của việc trước, mỗi dòng một file]

## Phiếu con

[Chỉ phiếu phòng. Trưởng phòng ghi mỗi dòng một phiếu con. Phiếu khác ghi "Không có".]

| Mã phiếu con | Người làm | Trạng thái | Điểm trưởng phòng chấm |
|---|---|---|---|

## Kết quả

[Người làm ghi: file nào, ở đâu, tóm tắt 3 dòng. Phiếu phòng: bản gộp của trưởng phòng.]

## Gửi vai kế tiếp

[Người làm ghi: giữ nguyên gì, vai sau được đổi gì, còn hỏi vai nào điều gì. Không có thì ghi "Không có".]

## Tự chấm

| Trục | Điểm | Bằng chứng |
|---|---|---|
| Đúng đề | | |
| Đúng dữ kiện | | |
| Đúng thương hiệu | | |
| Dùng được ngay | | |
| Đúng quyền hạn | | |
| **Tổng** | | |

## Chấm chéo

| Vòng | Người chấm | Điểm | Điểm sửa, tối đa 3: ở đâu, sai gì, sửa thành gì |
|---|---|---|---|
| 1 | | | |
| 2 | | | |

## Chủ duyệt

[CEO ghi: sẽ làm gì, ở kênh nào, bao nhiêu tiền, nội dung cuối cùng ở file nào. Sau đó ghi nguyên văn lời duyệt của chủ và thời điểm.]

## Đề xuất sửa bộ não

[Người làm hoặc người chấm ghi: trang nào, nên thêm hoặc sửa gì, nguồn ở đâu. Không có thì ghi "Không có".]

## Nhật ký

- [YYYY-MM-DD HH:mm] ceo: tạo phiếu.
