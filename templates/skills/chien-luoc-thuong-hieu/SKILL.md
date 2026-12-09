---
name: chien-luoc-thuong-hieu
description: "Dùng khi trang thương hiệu còn ghi CHƯA DUYỆT hoặc còn chỗ chưa có dữ liệu, hoặc khi chủ đổi định vị, đổi tệp khách khiến định vị, giọng nói, từ cấm phải viết lại. Skill của vai Leader. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Chiến lược thương hiệu

Định vị là một lựa chọn có bằng chứng: nói rõ cho ai, việc gì, khác gì, và chỉ hứa điều chứng minh được.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: chien-luoc-thuong-hieu`.
- `wiki/thuong-hieu.md` còn ghi `CHƯA DUYỆT`, hoặc phiếu ghi chủ đổi định vị, đổi tệp khách.
- Không dùng cho màu, logo, khung hình (skill `bo-nhan-dien-thuong-hieu` của Media) hay kế hoạch một chiến dịch (skill `ke-hoach-chien-dich`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Hồ sơ doanh nghiệp đã duyệt, gồm quy định riêng của ngành ở mục 8 | `wiki/ho-so-doanh-nghiep.md` |
| Lời chủ về xưng hô, giọng nói, từ cấm | Mục "Từ buổi phỏng vấn" của `wiki/thuong-hieu.md` |
| Bảng nỗi đau có ít nhất 1 mã ND | `wiki/khach-hang.md` mục 2 |
| Hồ sơ ít nhất 1 đối thủ | `wiki/doi-thu.md` |
| Sản phẩm, chính sách, điều không được nói về sản phẩm | `wiki/san-pham.md` |
| Bằng chứng hiện có | `wiki/bang-chung.md` |

Thiếu một dòng trong bảng: đặt phiếu `KẸT`, ghi thiếu gì, cần vai nào làm, dừng. Riêng `bang-chung.md` còn trống thì vẫn làm, theo bước 3.

## Các bước

1. Từ đầu vào, chọn ra 3 thứ: nỗi đau có "Số lần gặp" cao nhất; điều khách chê ở đối thủ; điều thương hiệu làm được mà `san-pham.md` hoặc `bang-chung.md` có ghi.
2. Viết mục 1 theo khuôn ở "Mẫu đầu ra": một câu, tối đa 50 tiếng, một điểm khác. Điểm khác phải là điều `san-pham.md` hoặc `bang-chung.md` có ghi; chưa trang nào ghi thì gắn `[GIẢ ĐỊNH]` và nêu cần dữ liệu gì.
3. Viết mục 2, đúng 3 trụ. Mỗi trụ: tên 2 đến 4 tiếng, ý chính một câu đáp một mã ND, và số dòng trong `bang-chung.md`. Chưa có dòng bằng chứng: ghi "chưa có dữ liệu, cần: [bằng chứng gì, ai cấp được]".
4. Viết mục 3. Xưng hô chép nguyên văn lời chủ; chủ chưa nói thì ghi "chưa có dữ liệu" và ghi câu hỏi cho chủ vào phiếu. Chọn 3 tính từ. Bảng "Là | Không là" có 3 đến 5 dòng, mỗi dòng là một cặp cách viết nhìn thấy được trong câu chữ, ví dụ "nêu con số cụ thể | nói 'rất nhiều'".
5. Viết mục 4. Cột "Nên dùng" lấy từ mục 4 của `khach-hang.md`; mục đó còn trống thì lấy từ ngữ trong các câu nguyên văn của bảng nỗi đau. Cột "Cấm dùng" gồm: từ chủ cấm, từ so sánh nhất và lời hứa kết quả chưa có bằng chứng, điều mục 4 của `san-pham.md` cấm. Mỗi từ cấm một lý do.
6. Viết mục 5: lời hứa, lời so sánh, chủ đề không đụng tới, và quy định riêng của ngành chép từ mục 8 hồ sơ doanh nghiệp. Luôn có 3 dòng: không hứa kết quả, không hạ thấp đối thủ, không dùng lời khách chưa được phép.
7. Viết mục 6: 3 cặp câu đạt và không đạt cho 3 tình huống: giới thiệu sản phẩm, đáp một lời chê, mời mua. Giá và chính sách trong câu mẫu chép từ `san-pham.md`.
8. Thử câu định vị: thay tên thương hiệu bằng tên một đối thủ trong `doi-thu.md`. Câu vẫn đúng với họ thì viết lại bước 2.
9. Ghi vào trang. Dòng trạng thái ghi `CHƯA DUYỆT`, dòng "Cập nhật" ghi hôm nay. Trang đã có nội dung cũ: gạch dòng cũ, ghi ngày hết hiệu lực, viết dòng mới bên dưới.

## Mẫu đầu ra

Ghi vào `wiki/thuong-hieu.md`, giữ nguyên 6 mục và các bảng có sẵn. Không sửa mục "Từ buổi phỏng vấn". Hai mục đầu viết đúng dạng sau:

```markdown
## 1. Định vị

Dành cho [ai], đang vướng [việc gì], [thương hiệu] là [loại sản phẩm], khác [lựa chọn khách đang dùng] ở chỗ [một điểm khác]. [nguồn: ...]

Không dành cho: [ai]

## 2. Ba trụ thông điệp

| Trụ | Ý chính | Bằng chứng trong `bang-chung.md` |
|---|---|---|
| [tên] | [một câu], đáp [mã ND] | [số dòng, hoặc: chưa có dữ liệu, cần: ...] |
```

Mục 3 đến 6 điền vào đúng các dòng và bảng có sẵn. Trong mục "Kết quả" của phiếu ghi thêm: mục nào còn "chưa có dữ liệu", bằng chứng nào cần chủ cấp, tối đa 3 câu hỏi cho chủ.

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 6 mục, đúng 3 trụ, ít nhất 3 dòng "Là, Không là", đúng 3 cặp câu mẫu; ô thiếu ghi "chưa có dữ liệu" kèm thứ cần có | Đúng đề |
| Câu định vị là một câu, đủ 3 phần: cho ai, việc gì, khác gì; có dòng "Không dành cho" | Đúng đề |
| Mỗi trụ có số dòng trong `bang-chung.md`, hoặc ghi "chưa có dữ liệu" và nêu cần bằng chứng gì | Đúng dữ kiện |
| Mọi giá, chính sách trong câu định vị và câu mẫu khớp từng chữ với `san-pham.md` | Đúng dữ kiện |
| Thay tên thương hiệu bằng tên một đối thủ trong `doi-thu.md`: câu định vị không còn đúng | Đúng thương hiệu |
| Xưng hô và từ cấm của chủ ở mục "Từ buổi phỏng vấn" có mặt nguyên văn ở mục 3, 4; mỗi từ cấm có lý do | Đúng thương hiệu |
| Mỗi dòng "Là, Không là" tả một cách viết kiểm được bằng mắt trong một câu văn | Dùng được ngay |
| Trang ghi `CHƯA DUYỆT`; "Lịch sử duyệt" và "Từ buổi phỏng vấn" không bị sửa | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, mục 1 và một trụ:

> Dành cho người pha cà phê tại nhà hay gặp cảnh cà phê mua về nhanh nhạt (ND-01), Rang Sớm là cà phê rang mới giao theo tuần, khác cà phê gói lớn ở siêu thị ở chỗ rang thứ Ba và thứ Sáu, giao trong 48 giờ sau khi rang. [nguồn: san-pham.md mục 2]
>
> Không dành cho: người mua một ký để dùng dần.

| Trụ | Ý chính | Bằng chứng trong `bang-chung.md` |
|---|---|---|
| Rang mới | Cà phê tới tay trong 48 giờ sau khi rang, đáp ND-01 | chưa có dữ liệu, cần: ảnh tem ngày rang trên gói, chủ cấp |

Đạt vì: đủ cho ai, việc gì, khác gì; điểm khác chép đúng chính sách; trụ chưa có bằng chứng thì ghi rõ cần gì.

## Ví dụ không đạt

> Rang Sớm là thương hiệu cà phê số 1 dành cho mọi người yêu cà phê, cam kết ngon nhất thị trường. Ba trụ: Chất lượng, Uy tín, Tận tâm.

Không đạt vì: "mọi người" là không chọn ai; "số 1", "cam kết", "ngon nhất" là lời hứa và từ so sánh nhất không có bằng chứng; ba trụ thay tên đối thủ nào vào cũng đúng; thiếu xưng hô, từ cấm, câu mẫu.

## Luật cứng

- Không viết điểm khác biệt mà `san-pham.md` và `bang-chung.md` đều không ghi. Điều mới nghĩ ra là `[GIẢ ĐỊNH]`, viết thành câu hỏi cho chủ.
- Không định vị cho "mọi người". Chọn một nhóm khách, một điểm khác.
- Không tự thêm dòng vào `bang-chung.md` để trụ có bằng chứng. Bằng chứng chỉ vào trang đó khi chủ hoặc người vận hành cấp nguồn thật.
- Không tự ghi `ĐÃ DUYỆT`, không tự ghi "Lịch sử duyệt". Hai thứ đó do CEO ghi sau khi chủ duyệt.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Trụ nào cũng cần bằng chứng, ghi tạm một lời khách cho đủ" | Lời khách tự viết là lời chứng thực giả. Ô ghi "chưa có dữ liệu, cần: ..." mới là đủ. |
| "Chủ chắc thích chữ 'cao cấp', 'hàng đầu'" | Chủ chưa nói thì chưa có. Từ so sánh nhất không có bằng chứng thì vào cột cấm. |

## Sau khi làm xong

- Nộp ở `CHỜ CHẤM`; CEO xin chủ duyệt.
- Chủ duyệt: chủ bấm nút Duyệt trên trang wiki ở web (hoặc ở Hộp thư; phiếu đang chờ chủ duyệt thì chủ gõ được `Duyệt <mã phiếu>`). CEO không tự ghi lời duyệt, không tự đổi trạng thái `ĐÃ DUYỆT`, không tự gọi `approve_wiki_page`; hệ thống ghi trạng thái và "Lịch sử duyệt" khi chủ duyệt. Vai làm trang không tự ghi hai thứ đó.

---
Phỏng theo `58-positioning` và `35-brand-voice` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
