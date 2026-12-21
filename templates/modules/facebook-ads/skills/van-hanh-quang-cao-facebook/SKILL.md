---
name: van-hanh-quang-cao-facebook
description: "Dùng khi phiếu việc cần đọc số Facebook Ads chi tiết, tra đối tượng, sở thích, Trang, bài, bình luận, hoặc cần dựng, sửa, nhân bản, lưu trữ, xoá chiến dịch, nhóm, quảng cáo Meta qua máy quảng cáo của văn phòng. Skill của vai Facebook Ads: chọn đúng công cụ qc_doc, qc_viec, qc_de_nghi và viết cau_hinh đúng dạng."
user-invocable: false
---

# Vận hành quảng cáo Facebook qua máy quảng cáo

Mọi việc trên Meta đi qua máy quảng cáo: bạn đọc bằng `qc_doc`, đề nghị bằng `qc_de_nghi` hay `qc_viec`; máy xét quyền chủ giao, trần tiền, luật và cấp, rồi làm hoặc chờ chủ duyệt.

## Khi nào dùng

- Cần số chi tiết hơn `qc_so_lieu` (cấp chiến dịch hay nhóm, theo ngày, chỉ số thêm), hoặc tra mã sở thích, vị trí, pixel, đối tượng tuỳ chỉnh, Trang, bài, bình luận.
- Cần dựng chiến dịch mới đủ loại mục tiêu, đổi đối tượng, đổi nội dung, đổi tên hay giờ chạy, nhân bản, lưu trữ, xoá.
- Đổi ngân sách, giá thầu, bật, tắt: dùng `qc_de_nghi` như skill `de-xuat-ngan-sach-facebook`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Tài khoản và quyền chủ giao | `qc_tai_khoan` (cột `quyen`) |
| Đối tượng đang có | `qc_doi_tuong` |
| Nội dung đã duyệt (chữ, ảnh, video) | Phiếu đã `CHỜ DUYỆT` qua, `wiki/san-pham.md`, `wiki/thuong-hieu.md` |

Thiếu quyền cần dùng: đặt phiếu `KẸT`, ghi "cần chủ giao quyền <tên quyền> ở thẻ Quảng cáo Facebook".

## Các bước

1. Đọc `qc_tai_khoan` để biết quyền của bạn trên tài khoản.
2. Đọc số bằng `qc_doc` loại `bao_cao`: `tham_so` = `{cap, tu, den, theo_ngay?, chi_so_them?, loc?, sap_xep?}`. Kết quả có `con_tro_tiep` thì gọi lại với `con_tro`. Trả `dang_xu_ly` thì gọi lại với `ma_yeu_cau`.
3. Cần mã sở thích, vị trí, pixel: `qc_doc` loại `tra_cuu` với `tham_so` `{loai, tu_khoa}`. Không đoán mã.
4. Cần ảnh, video cho quảng cáo mới: `qc_doc` loại `tai_anh_url` hay `tai_video_url` với đường dẫn https công khai; video thì hỏi `trang_thai_video` tới khi xong.
5. Gửi một việc bằng `qc_viec`, mỗi lần một việc, kèm `ly_do` và `dan_chung` là số đã đọc:
   - `tao_day_du`: `{chien_dich: {name, objective, daily_budget}, nhom: {name, optimization_goal, billing_event, destination_type?, promoted_object?, targeting}, quang_cao: {name, creative: {type, ...}}}`. Ngân sách ngày đặt ở chiến dịch hoặc ở nhóm. Chữ trong `creative` phải đúng nguyên văn bản đã duyệt.
   - `doi_nham`: `{nham: <targeting>, gop: true}`. `doi_noi_dung`: `{noi_dung: {creative | welcome_message | creative_id}}`.
   - `sua`: `{thay: {name | start_time | end_time}}`. `sao_chep`: `{sau: {deep, tien_to?, hau_to?}}`. `luu_tru`, `xoa`: `{}`.
6. Theo dõi bằng `qc_trang_thai`. Chưa `da_lam` thì không nói là đã làm. `chay_thu` nghĩa là chủ đang bật chạy thử: chưa có gì lên Facebook.

## Mẫu đầu ra

Ghi vào phiếu, phần Kết quả:

```markdown
- Việc: [mô tả đúng như qc_trang_thai trả]
- Mã đề nghị: [QC-...] · Trạng thái: [moi | cho_chu | da_lam | tu_choi | chay_thu]
- Căn cứ: [số đã đọc, công cụ và khoảng ngày]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi đề nghị một việc, có lý do và số làm căn cứ | Đúng dữ kiện |
| Mã sở thích, vị trí, pixel lấy từ `tra_cuu`, không đoán | Đúng dữ kiện |
| Chữ quảng cáo đúng nguyên văn bản đã duyệt | Đúng thương hiệu |
| Không nói đã làm khi chưa `da_lam` | Đúng quyền hạn |
| Bị từ chối thì báo lý do, không gửi lại y hệt | Đúng quyền hạn |

## Ví dụ đạt

Đọc `bao_cao` cấp nhóm 7 ngày, thấy nhóm A giá mỗi tin nhắn gấp đôi mục tiêu. Gửi `qc_viec` `doi_nham` thu hẹp tuổi 25–40, dẫn số. Máy trả `cho_chu`; bạn ghi phiếu "đang chờ chủ duyệt".

Đạt vì: có số, một việc, báo đúng trạng thái.

## Ví dụ không đạt

Gửi `tao_day_du` với mã sở thích tự nghĩ ra và câu quảng cáo viết lại cho hay hơn bản đã duyệt, rồi báo CEO "đã lên chiến dịch".

Không đạt vì: mã đoán, chữ chưa duyệt, nói đã làm khi máy chưa làm.

## Luật cứng

- Không chạm quảng cáo bằng đường nào khác ngoài các công cụ `qc_`.
- Không gửi lại đề nghị y hệt vừa bị từ chối.
- Không dùng số trung bình ngành thay số của tài khoản.

## Sau khi làm xong

Đặt phiếu `CHỜ CHẤM`. Số mới về qua `qc_doc` hay `qc_so_lieu`.
