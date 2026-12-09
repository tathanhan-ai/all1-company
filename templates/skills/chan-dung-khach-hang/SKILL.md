---
name: chan-dung-khach-hang
description: "Dùng khi bảng nỗi đau đã trỏ tới ít nhất 10 dòng trích dẫn mà mục chân dung của trang khách hàng còn trống hoặc đã quá 90 ngày chưa cập nhật, hoặc khi chủ đổi tệp khách. Skill của vai Nghiên cứu. CEO giao việc này cho nghien-cuu và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Chân dung khách hàng

Mỗi dòng trong chân dung là một điều khách đã nói, có số dòng trích dẫn làm căn cứ; không có căn cứ thì ghi "chưa có dữ liệu".

## Khi nào dùng

- Phiếu việc ghi `loai_viec: chan-dung-khach-hang`.
- Mục 1 của `wiki/khach-hang.md` còn "chưa có dữ liệu", hoặc dòng "Cập nhật" của trang đã quá 90 ngày.
- Phiếu việc ghi chủ đổi tệp khách.
- Không dùng để tìm nỗi đau mới hay sửa bảng nỗi đau (skill `quet-noi-dau`), không dùng để viết định vị (skill `chien-luoc-thuong-hieu` của Leader).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Ít nhất 10 dòng trích dẫn khác nhau mà bảng nỗi đau trỏ tới | `wiki/khach-hang.md` mục 2, `wiki/nguon-nghien-cuu.md` mục 2 |
| Lời chủ kể về khách | Mục "Từ buổi phỏng vấn" của `wiki/khach-hang.md` |
| Tên gọi sản phẩm của thương hiệu | `wiki/san-pham.md` mục 1 |

Chưa đủ 10 dòng: đặt phiếu `KẸT`, ghi đang có mấy dòng, còn thiếu mấy, dừng.

## Các bước

1. Đếm số dòng trích dẫn khác nhau ở cột "Nguồn: số dòng trong sổ trích dẫn" của bảng nỗi đau. Dưới 10 thì `KẸT`.
2. Đọc từng dòng trích dẫn đó. Gắn cho mỗi dòng một hoặc nhiều nhãn: việc muốn làm xong, điều cản, câu hỏi hoặc e ngại trước khi mua, từ khách dùng, nơi họ lên mạng (cột "Nền tảng"), họ là ai (chỉ khi chính câu trích nói ra).
3. Gom các dòng thành nhóm theo việc khách muốn làm xong, không theo tuổi hay giới tính. Một nhóm cần ít nhất 5 dòng trích dẫn. Tối đa 3 nhóm. Phần chưa đủ 5 dòng thì không lập nhóm. Không phần nào đủ 5 dòng: đặt `KẸT`, ghi mỗi phần đang có mấy dòng.
4. Viết mục 1, mỗi nhóm một bảng đủ 5 dòng có sẵn. Mỗi ô ghi kèm số dòng trích dẫn trong ngoặc vuông. Ô không có dòng nào làm căn cứ thì ghi "chưa có dữ liệu".
5. Ô "Họ là ai": chỉ ghi điều câu trích tự nói, hoặc lời chủ kể kèm chữ "chủ kể lại". Không đặt tên nhân vật; không gán tuổi, nghề, thu nhập, sở thích.
6. Viết mục 3: mỗi câu hỏi hoặc điều e ngại một dòng, có câu nguyên văn và số dòng trích dẫn.
7. Viết mục 4: cột "Khách gọi là" chép đúng chữ trong câu trích; cột "Thương hiệu đang gọi là" chép từ `san-pham.md`. Chỉ ghi cặp có hai cách gọi khác nhau.
8. Trang đã có nội dung cũ: dòng nào đổi thì gạch dòng cũ, ghi ngày hết hiệu lực, viết dòng mới bên dưới. Không xoá.
9. Ghi dòng trạng thái của trang là `CHƯA DUYỆT`, sửa dòng "Cập nhật" thành hôm nay.

## Mẫu đầu ra

Ghi vào `wiki/khach-hang.md`, giữ nguyên các bảng có sẵn của mục 1, 3, 4:

```markdown
## 1. Chân dung

| Mục | Nhóm [số] |
|---|---|
| Họ là ai | [điều câu trích tự nói] [dòng ...]. Chủ kể lại: [...] |
| Việc họ muốn làm xong | [...] [dòng ...] |
| Điều cản họ | "[câu nguyên văn]" [dòng ...] |
| Họ lên mạng ở đâu | [nền tảng] [dòng ...] |
| Căn cứ: số dòng trong sổ trích dẫn | [ít nhất 5 số dòng] |

## 3. Câu hỏi và điều e ngại trước khi mua

| Khách hỏi hoặc e ngại | Câu nguyên văn | Nguồn |
|---|---|---|
| | "[...]" | [dòng ...] |

## 4. Từ ngữ khách dùng

| Khách gọi là | Thương hiệu đang gọi là |
|---|---|
| "[chữ của khách]" [dòng ...] | [tên trong san-pham.md] |
```

Trong mục "Kết quả" của phiếu việc ghi thêm:

```markdown
- Số nhóm: [1 đến 3] · Số dòng trích dẫn đã dùng: [số]
- Chưa đủ căn cứ để lập nhóm: [phần nào, đang có mấy dòng, hoặc "Không có"]
- Lời chủ kể chưa có trích dẫn xác nhận: [câu nào, hoặc "Không có"]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Tối đa 3 nhóm; mỗi nhóm có ít nhất 5 số dòng ở ô "Căn cứ" | Đúng đề |
| Đã viết đủ mục 1, 3, 4; không ô nào để trống | Đúng đề |
| Mỗi ô của mục 1 có số dòng trích dẫn, hoặc ghi "chưa có dữ liệu" | Đúng dữ kiện |
| Mở 3 số dòng bất kỳ trong sổ trích dẫn: câu ở đó nói đúng điều ô chân dung ghi | Đúng dữ kiện |
| Không có tên nhân vật, tuổi, nghề, thu nhập, sở thích nào mà không câu trích nào nói ra | Đúng dữ kiện |
| Cột "Khách gọi là" chép đúng chữ trong câu trích; cột bên cạnh khớp tên trong `san-pham.md` | Đúng thương hiệu |
| Ô "Điều cản họ" của mỗi nhóm có ít nhất một câu nguyên văn trong ngoặc kép | Dùng được ngay |
| Trang ghi `CHƯA DUYỆT`; mục 2 và mục "Từ buổi phỏng vấn" không bị sửa; không có tên thật, số điện thoại của khách | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, một nhóm:

| Mục | Nhóm 1 |
|---|---|
| Họ là ai | Người pha cà phê tại nhà [dòng 2, 5, 7, 9, 11]. Chủ kể lại: dân văn phòng 25 đến 38 tuổi ở TP.HCM; chưa có câu trích nào xác nhận tuổi |
| Việc họ muốn làm xong | Có cà phê thơm để pha mỗi ngày mà không phải mua nhiều [dòng 2, 9] |
| Điều cản họ | "Mua một ký dùng không kịp, để lâu mất mùi" [dòng 9]; "Pha ở nhà hôm chua hôm đắng, chẳng biết sai ở đâu" [dòng 5] |
| Họ lên mạng ở đâu | chưa có dữ liệu |
| Căn cứ: số dòng trong sổ trích dẫn | 2, 5, 7, 9, 11 |

Đạt vì: mỗi ô có số dòng; tuổi chỉ ghi là lời chủ kể và nói rõ chưa được xác nhận; ô không có căn cứ ghi "chưa có dữ liệu".

## Ví dụ không đạt

> Nhóm 1: "Chị Lan văn phòng", 29 tuổi, độc thân, thu nhập 18 triệu, thích yoga và du lịch, uống cà phê để sống chậm, hay lướt Instagram buổi tối.

Không đạt vì: tên, tuổi, thu nhập, sở thích, kênh đều tự nghĩ ra; không có số dòng trích dẫn nào; không có điều cản; không có lời khách.

## Luật cứng

- Chưa đủ 10 dòng trích dẫn thì không viết. Đặt `KẸT`.
- Không đặt tên nhân vật. Không gán tuổi, nghề, thu nhập, sở thích khi không câu trích nào nói ra.
- Không gộp mọi khách thành một nhóm chung chung. Không lập nhóm khi chưa đủ 5 dòng.
- Lời chủ kể luôn ghi kèm "chủ kể lại" và không tính là dòng trích dẫn.
- Không tự ghi `ĐÃ DUYỆT`, không tự ghi "Lịch sử duyệt". Hai thứ đó do CEO ghi sau khi chủ duyệt.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Chân dung phải có tên tuổi mới sống động" | Chi tiết tự nghĩ sẽ khiến cả đội viết cho một người không có thật. Ô ghi "chưa có dữ liệu" dùng được hơn. |
| "Còn thiếu 2 dòng, viết trước rồi bổ sung sau" | Dưới 10 dòng là chưa đủ để thấy nhóm. Đặt `KẸT`, CEO mở phiếu `quet-noi-dau`. |
| "Ngành này khách thường là nữ 25 đến 35" | Thường là vậy không có nghĩa khách của thương hiệu này là vậy. Không câu trích nào nói thì không ghi. |

## Sau khi làm xong

Chủ duyệt: chủ bấm nút Duyệt trên trang wiki ở web (hoặc ở Hộp thư; phiếu đang chờ chủ duyệt thì chủ gõ được `Duyệt <mã phiếu>`). CEO không tự ghi lời duyệt, không tự đổi trạng thái `ĐÃ DUYỆT`, không tự gọi `approve_wiki_page`; hệ thống ghi trạng thái và "Lịch sử duyệt" khi chủ duyệt. Vai làm trang không tự ghi hai thứ đó.

---
Phỏng theo `09-insight-khach-hang` của minhnv0807/ai-business-skills, giấy phép MIT, và `customer-research` của coreyhaines31/marketingskills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
