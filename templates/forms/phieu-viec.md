Máy chủ sinh tệp này; không viết tay. Đây là khuôn của bản sao `tasks/<mã>.md`: phiếu sống trong bảng của máy chủ, bản sao sinh lại sau mỗi thay đổi, sửa tay sẽ bị khôi phục. Tạo và đổi phiếu bằng công cụ phiếu của `ai-office-memory` (mục 5 của `CLAUDE.md`), không bằng tệp.

---
ban_sao: có
ma: "[YYMMDD-NN do máy chủ cấp; phiếu con là <mã phiếu phòng><a-z>, ví dụ 261130-09a]"
ten: "[tiêu đề phiếu, một dòng]"
trang_thai: "[CHỜ XẾP | MỚI | ĐANG LÀM | CẦN SỬA | CHỜ CHẤM | CHỜ DUYỆT | CHỜ VẬN HÀNH | KẸT | XONG | HUỶ]"
hien_thi: "[trạng thái tiếng Việt kèm bước con, ví dụ: Chờ xem lại · Đang chấm chéo vòng 1]"
uu_tien: "[Khẩn | Cao | Vừa | Thấp]"
loai_phieu: "[phong | con | le]"
phong: "[tên phòng trong ops/bots.md]"
phieu_phong: "[mã phiếu phòng cha, chỉ với phiếu con]"
nguoi_lam: "[tên vai, ví dụ content]"
nguoi_cham: "[tên vai, ví dụ leader]"
nguoi_tao: "[chu, hoặc tên vai đã tạo phiếu]"
loai_viec: "[loại việc đúng như ghi trong ops/bots.md]"
nac_quyen: "[1-5]"
duong_dung: "[khung-doc | flow, chỉ với việc dựng video]"
han: "[YYYY-MM-DD HH:mm]"
muc_tieu: "[tên mục tiêu, hoặc: việc lẻ]"
du_an: "[tên dự án, nếu có]"
phu_thuoc: []
can_chu_duyet: "[có | không]"
decision_id: "[mã quyết định Làn Đỏ, nếu có]"
diem_tu_cham: "[tổng điểm tự chấm]"
diem_cham_cheo: "[điểm chấm chéo]"
vong_cham: 0
tao_luc: "[YYYY-MM-DD HH:mm, giờ Việt Nam]"
cap_nhat: "[YYYY-MM-DD HH:mm, giờ Việt Nam]"
---

# [mã] [tiêu đề]

> Bản sao do máy chủ sinh lại sau mỗi thay đổi. Đừng sửa tệp này: sửa sẽ bị khôi phục. Đổi phiếu bằng công cụ phiếu của ai-office-memory.

## Mô tả

[Mô tả của phiếu, giữ nguyên các dòng như người tạo phiếu viết (`mo_ta` của `tao_viec_con`, hoặc ô mô tả trên web).]

## Yêu cầu

- **Ràng buộc:** [`rang_buoc`]
- **Xong khi:** [`xong_khi`: điều kiện người chấm sẽ kiểm]
- **Skill dùng:** [`skill`, hoặc "Không có"]

## Đầu vào

- [mỗi dòng một tệp hoặc nguồn đầu vào (`dau_vao`)]

## Phiếu con

[Chỉ phiếu phòng: bảng Mã phiếu con, Người làm, Trạng thái, Điểm chấm chéo, máy chủ tự điền. Phiếu khác ghi "Không có."]

## Kết quả

[Kết quả người làm nộp bằng `nop_ket_qua`, rồi "Link vận hành: …" khi đã dán bằng `dan_link_van_hanh`. Chưa nộp thì ghi "Chưa nộp."]

## Gửi vai kế tiếp

[`gui_vai_ke_tiep` của lần nộp: giữ nguyên gì, vai sau được đổi gì, còn hỏi vai nào điều gì. Không có thì ghi "Không có."]

## Tự chấm

[Bảng 5 trục (Đúng đề, Đúng dữ kiện, Đúng thương hiệu, Dùng được ngay, Đúng quyền hạn) và Tổng, kèm "Bằng chứng:", từ `tu_cham` của `nop_ket_qua`. Chưa có thì ghi "Chưa tự chấm."]

## Chấm chéo

[Mỗi vòng một dòng: Vòng, Người chấm, Điểm, Điểm sửa, từ `cham_cheo`. Chưa có thì ghi "Chưa chấm."]

## Chủ duyệt

[Mã quyết định Làn Đỏ và các lần chủ duyệt, yêu cầu sửa hay bác bỏ. Chưa có thì ghi "Chưa có."]

## Nhật ký

[Bình luận (`binh_luan`, lời chủ trên web) và hoạt động của phiếu theo giờ, mỗi dòng `- YYYY-MM-DD HH:mm <tác giả>: <nội dung>`.]
