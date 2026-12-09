---
name: cong-kiem-duyet
description: "Dùng khi leader là người chấm của một phiếu đang ở CHỜ CHẤM mà thành phẩm sẽ đưa ra ngoài: kịch bản, bài đăng, gói đăng, hình, câu trả lời khách. Skill của vai Leader. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Cổng kiểm duyệt

Không thứ gì đi ra ngoài khi chưa được đối chiếu từng chữ với bộ não; người chấm chỉ ra lỗi, không sửa hộ.

## Khi nào dùng

- Phiếu ghi `nguoi_cham: leader`, đang ở `CHỜ CHẤM`, thành phẩm sẽ đưa ra ngoài: leader làm lớp chấm chéo.
- Thành phẩm không đưa ra ngoài (bảng nỗi đau, hồ sơ đối thủ, chân dung khách): chỉ làm bước 1, 2, 3, 7, 8.
- Không dùng khi leader là người làm.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Phiếu có điểm tự chấm, và thành phẩm | `tasks/`, `thanh-pham/<mã việc>/` |
| Danh sách kiểm của skill người làm đã dùng | `.claude/skills/<tên ở dòng "Skill dùng">/SKILL.md` |
| Trang gốc trong `wiki/` | `thuong-hieu.md` mục 3, 4, 5; `san-pham.md`; `bang-chung.md`; `faq-da-duyet.md`; `kenh-tai-nguyen.md` mục 2 |

Thiếu phiếu, thành phẩm hoặc một trang cần đối chiếu: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Đọc phiếu: "Yêu cầu", "Kết quả", "Tự chấm". Vòng đang chấm là dòng còn trống đầu tiên của bảng "Chấm chéo". Cả 2 dòng đã có điểm: không chấm nữa, đặt `KẸT`, ghi "đã hết 2 vòng chấm".
2. Đọc thành phẩm; từ vòng 2 thì đọc bản sửa mới nhất. File hình thì mở để đọc chữ trên hình.
3. Mở file skill người làm đã dùng, kiểm từng dòng của "Danh sách kiểm". Trượt một dòng: trục của dòng đó tối đa 1 điểm.
4. Lớp thương hiệu: tìm trong thành phẩm chỗ sai xưng hô, từ ở cột "Cấm dùng", điều ở mục 5 của `thuong-hieu.md`. Lỗi tính vào trục "Đúng thương hiệu".
5. Lớp dữ kiện: liệt kê mọi giá, quà, chính sách, số liệu, lời khách; đối chiếu từng chữ với `san-pham.md`, `bang-chung.md`, `faq-da-duyet.md`. Lời khen, đánh giá hay kết quả của một khách cụ thể cần dòng ghi "Được dùng công khai: có"; câu than về nỗi đau lấy từ `khach-hang.md`, không nêu tên người nói, thì chỉ cần có nguồn ở đó; khuyến mãi cần còn hạn; câu trả lời khách khác câu đã duyệt dù một chữ thì ghi "nội dung mới, cần chủ duyệt". Dữ kiện lệch, không có trong trang gốc, hoặc còn nhãn `[GIẢ ĐỊNH]`: trục "Đúng dữ kiện" 0 điểm.
6. Lớp nền tảng và pháp lý: trả lời 7 câu hỏi ở bảng dưới, và đối chiếu cột "Điều cấm của nền tảng cần nhớ" của đúng kênh. Câu có vấn đề loại "Điểm sửa": trục "Đúng quyền hạn" 0 điểm. Câu có vấn đề loại "Hỏi chủ", và câu bạn không kết luận được: viết vào dòng "Câu hỏi cho chủ", trục này tối đa 1 điểm.
7. Cho điểm 5 trục theo mục 6 của `CLAUDE.md`, cộng tổng. Chọn tối đa 3 điểm sửa, lỗi về quyền hạn và dữ kiện trước. Mỗi điểm nêu: ở đâu (dòng, giây hoặc trích câu), sai gì (kèm trang gốc ghi gì), sửa thành gì.
8. Gọi `cham_cheo` với điểm 5 trục, tổng và điểm sửa theo mẫu dưới (máy chủ ghi vào phiếu). Kết quả:
   - Có câu hỏi cho chủ: báo Kẹt bằng `doi_trang_thai`, ghi câu hỏi vào lý do.
   - Tổng dưới 8, hoặc trục "Đúng dữ kiện" hay "Đúng quyền hạn" bằng 0: chấm trượt, máy chủ trả phiếu về người làm và đếm số vòng chấm.
   - Từ 8 trở lên: chấm đạt, máy chủ chuyển phiếu đi tiếp.

### Bảy câu hỏi

| Câu hỏi kiểm | Có vấn đề khi | Xử lý |
|---|---|---|
| 1. Có lời hứa kết quả không? | Có "khỏi", "chắc chắn", "đảm bảo", "100%" hoặc ý tương tự | Điểm sửa |
| 2. Có từ so sánh nhất không: nhất, số 1, duy nhất, tốt nhất? | `bang-chung.md` không có tài liệu chứng minh | Điểm sửa |
| 3. Có so sánh trực tiếp với đối thủ không? | Nêu tên hoặc tả đủ để nhận ra một đối thủ | Hỏi chủ |
| 4. Có người được trả tiền hoặc tặng quà không? | Chưa gắn nhãn quảng cáo hoặc tài trợ | Điểm sửa |
| 5. Có tạo khan hiếm không? | Hạn chót, số lượng còn lại không có trong `san-pham.md` | Điểm sửa |
| 6. Có tên, hình, lời của người thật không? | `bang-chung.md` chưa ghi chủ cho phép | Hỏi chủ |
| 7. Sản phẩm có thuộc nhóm phải xin xác nhận nội dung quảng cáo không? Nhóm cần hỏi kỹ: thực phẩm chức năng, mỹ phẩm, thuốc, thiết bị y tế | Thuộc hoặc không chắc, mà `bang-chung.md` chưa có giấy chủ cấp | Hỏi chủ |

Văn bản để chủ tra: Luật Quảng cáo 2012 và Luật sửa đổi số 75/2025/QH15 có hiệu lực từ 01/01/2026; Luật Bảo vệ quyền lợi người tiêu dùng 2023. Bảng trên không phải tư vấn pháp lý; chủ kiểm lại văn bản gốc.

## Mẫu đầu ra

Nội dung gửi `cham_cheo` (máy chủ ghi vào phiếu): dòng của vòng đang chấm, rồi hai dòng ngay dưới bảng.

```markdown
| [số vòng] | leader | Đúng đề [0-2] · Đúng dữ kiện [0-2] · Đúng thương hiệu [0-2] · Dùng được ngay [0-2] · Đúng quyền hạn [0-2] · Tổng [x]/10 | 1. [ở đâu]: [sai gì]. Sửa thành: [...]. Hoặc "Không có" |

Đã soát vòng [số] lúc [YYYY-MM-DD HH:mm]: danh sách kiểm của skill `[tên]` trượt [dòng nào, hoặc "không"]; đối chiếu [số] dữ kiện, lệch [số]; bảy câu hỏi có vấn đề ở câu [số, hoặc "không"].
Câu hỏi cho chủ: [một câu, kèm tên văn bản để tra, hoặc "Không có"]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Dòng chấm có điểm đủ 5 trục; tổng đúng bằng phép cộng | Đúng đề |
| Tối đa 3 điểm sửa; điểm nào cũng đủ 3 phần: ở đâu (số dòng, số giây hoặc trích câu), sai gì, sửa thành gì | Dùng được ngay |
| Điểm sửa về dữ kiện chép kèm câu của trang gốc; đếm lại số dữ kiện trong thành phẩm ra đúng số ở dòng "Đã soát" | Đúng dữ kiện |
| Từ cấm hoặc sai xưng hô được nêu kèm mục của `thuong-hieu.md` | Đúng thương hiệu |
| Dòng "Đã soát" đủ 3 phần; điều chưa kết luận được nằm ở dòng "Câu hỏi cho chủ" | Đúng quyền hạn |
| Kết quả `cham_cheo` khớp điểm; leader không đặt tay `CHỜ DUYỆT`, `XONG`, không sửa file nào trong `thanh-pham/` | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm. Bài đăng của content có hai câu: "Rang Sớm giao trong 24 giờ. Cam kết ngon nhất."

> Vòng 1 · Đúng đề 2 · Đúng dữ kiện 0 · Đúng thương hiệu 1 · Dùng được ngay 2 · Đúng quyền hạn 0 · Tổng 5/10
>
> 1. Câu 1, "giao trong 24 giờ": `san-pham.md` ghi "giao trong 48 giờ sau khi rang". Sửa thành đúng nguyên văn đó.
> 2. Câu 2, "Cam kết ngon nhất": từ cấm, lời hứa, từ so sánh nhất không có tài liệu chứng minh. Bỏ cả câu.
>
> Trạng thái: `CẦN SỬA`.

Đạt vì: đủ điểm 5 trục; mỗi điểm sửa có vị trí, lỗi và cách sửa; không viết lại bài; có trục bằng 0 nên đặt `CẦN SỬA`.

## Ví dụ không đạt

> Vòng 1, leader, 9 điểm. Bài ổn, hơi dài. Tôi đã sửa "24 giờ" thành "48 giờ" giúp content. Sắp tới giờ đăng nên đã đặt `CHỜ DUYỆT`.

Không đạt vì: không có điểm từng trục; "hơi dài" không nêu ở đâu, sửa thành gì; sửa hộ; cho qua vì sát giờ đăng; tự đặt `CHỜ DUYỆT`.

## Luật cứng

- Không sửa hộ, dù một chữ. Không ghi file nào vào `thanh-pham/`.
- Không tự đặt `CHỜ DUYỆT` hay `XONG`. Từ 8 điểm thì giữ `CHỜ CHẤM` cho CEO.
- Không kết luận về luật. Điểm còn nghi ngờ viết thành câu hỏi cho chủ, không tự cho qua.
- Không tin điểm tự chấm: tự mở trang gốc mà đối chiếu.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Bài sát giờ đăng nên cho qua" | Trễ giờ sửa được. Bài sai đã đăng thì không rút lại được. |
| "Lỗi nhỏ, tôi sửa luôn cho nhanh" | Sửa hộ là làm thay: không ai chấm bản bạn sửa. |

## Sau khi làm xong

Thấy bộ não thiếu hoặc cũ: ghi vào "Đề xuất sửa bộ não" của phiếu.

---
Phỏng theo `62-marketing-review` của minhnv0807/ai-business-skills, giấy phép MIT, và `brand-review` của anthropics/knowledge-work-plugins, giấy phép Apache-2.0. Xem `THIRD-PARTY-NOTICES.md`.
