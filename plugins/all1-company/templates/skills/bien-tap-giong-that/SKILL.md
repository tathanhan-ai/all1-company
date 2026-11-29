---
name: bien-tap-giong-that
description: "Dùng khi một bản chữ tiếng Việt đã đủ dữ kiện nhưng đọc lên nghe như máy viết: sáo, đều đều, khen chung chung, mở đầu rào đón, kết bằng khẩu hiệu. Dùng trước khi nộp chấm bài đăng, kịch bản, lời quảng cáo, trang đích, hoặc khi người chấm ghi điểm sửa về giọng văn."
user-invocable: false
---

# Biên tập cho ra giọng người thật

Sửa cách nói, không sửa điều được nói. Mục đích là người đọc hiểu nhanh và tin được, không phải để giấu việc có dùng AI.

## Khi nào dùng

- Bản nháp đủ dữ kiện nhưng câu nào cũng đúng cho mọi thương hiệu.
- Người chấm ghi "nghe như văn mẫu", "dài", "không giống giọng bên mình".
- Không dùng cho: đoạn trích nguyên văn (lời khách, câu trong `faq-da-duyet.md`), nội dung chủ đã duyệt, đánh giá hay bình luận đóng vai khách.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bản nháp | Mục "Đầu vào" của phiếu, hoặc file thành phẩm đang làm |
| Giọng và từ cấm | `brain/wiki/thuong-hieu.md` |
| Dữ kiện gốc | Các trang bộ não mà bản nháp đã dùng |
| Mẫu giọng, nếu có | Bài chủ tự viết hoặc bài mẫu đạt trong `brain/doi-ngu/mau/` |

Trang thương hiệu chưa `ĐÃ DUYỆT`: biên tập theo mẫu giọng, ghi `chưa có dữ liệu` ở dòng giọng thương hiệu.

## Các bước

1. Có mẫu giọng thì đọc trước: độ dài câu, cách xưng hô, cách vào đoạn.
2. Ghi ra danh sách dữ kiện trong bản nháp: giá, con số, tên, lời hứa, điều kiện. Bản sửa phải giữ đúng danh sách này.
3. Đánh dấu dấu hiệu theo bảng dưới.
4. Viết lại từng chỗ bằng thứ cụ thể đã có trong bộ não. Không có gì cụ thể để thay thì cắt câu đó.
5. Đọc thầm như đang nói với một khách. Câu nào không ai nói ngoài đời thì viết lại.
6. Đối chiếu lại danh sách dữ kiện ở bước 2.

| Dấu hiệu | Ví dụ | Sửa thành |
|---|---|---|
| Mở đầu rào đón | "Trong thời đại ngày nay", "Bạn đã bao giờ tự hỏi" | Vào thẳng tình huống của khách |
| Khen chung chung | "chất lượng vượt trội", "trải nghiệm tuyệt vời" | Nêu thứ đo được hoặc nhìn thấy được |
| Phủ định rồi khẳng định | "Không chỉ là cà phê, mà là..." | Nói thẳng điều muốn nói |
| Luôn đủ bộ ba | "nhanh, gọn, hiệu quả" | Giữ ý đúng nhất |
| Từ nghe sang mà rỗng | "nâng tầm", "kiến tạo", "đồng hành", "hành trình" | Động từ thường |
| Nói về việc sắp nói | "Hãy cùng tìm hiểu", "Dưới đây là" | Cắt |
| Gán nguồn mơ hồ | "nhiều chuyên gia cho rằng" | Nêu nguồn trong bộ não, không có thì cắt |
| Câu nào cũng dài bằng nhau | Ba bốn câu cùng một nhịp | Trộn câu ngắn và câu dài |
| Kết bằng khẩu hiệu | "Hãy để hương vị đánh thức bạn!" | Một lời mời làm một việc cụ thể |
| Trang trí quá tay | Biểu tượng đầu mỗi dòng, in đậm khắp nơi, gạch ngang dài | Bỏ, trừ khi kênh vốn dùng vậy |
| Bị động, thiếu chủ thể | "được tin dùng rộng rãi" | Ai làm gì |

Một dấu hiệu đứng riêng chưa phải lỗi. Giữ nguyên chỗ người viết thật vẫn viết vậy: tiếng địa phương, từ khách hay dùng, câu cụt có chủ ý.

## Mẫu đầu ra

Ghi đè bản nháp đang làm (chưa nộp), và thêm vào mục "Kết quả" của phiếu:

```markdown
## Biên tập giọng
| Chỗ | Trước | Sau | Vì sao |
|---|---|---|---|
Dữ kiện đã đối chiếu: [liệt kê]. Câu đã cắt: [số câu].
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Ý chính của bản nháp còn đủ, không đổi thể loại và độ dài mong muốn của phiếu | Đúng đề |
| Danh sách dữ kiện sau khi sửa trùng với trước khi sửa | Đúng dữ kiện |
| Không có trải nghiệm, cảm xúc, câu chuyện hay lời khách nào mới xuất hiện | Đúng dữ kiện |
| Xưng hô và giọng khớp `thuong-hieu.md`, không có từ cấm | Đúng thương hiệu |
| Không còn câu mở đầu rào đón và câu kết khẩu hiệu | Dùng được ngay |
| Bảng "Biên tập giọng" ghi đủ chỗ đã đổi | Dùng được ngay |
| Đoạn trích nguyên văn giữ đúng từng chữ | Đúng quyền hạn |
| Nhãn quảng cáo, nhãn AI nếu có vẫn còn | Đúng quyền hạn |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm.

- Trước: "Trong cuộc sống bận rộn ngày nay, Rang Sớm không chỉ mang đến cà phê mà còn đồng hành cùng bạn trên hành trình đánh thức năng lượng."
- Sau: "Sáng vội, pha phin hết mười phút. Rang Sớm xay sẵn cho phin, mở gói là pha."

Đạt vì: vào thẳng tình huống, bỏ từ rỗng. "Xay sẵn cho phin" phải có trong `san-pham.md` thì mới được giữ.

## Ví dụ không đạt

> "Mình uống Rang Sớm được ba tháng rồi, sáng nào cũng tỉnh hẳn."

Không đạt vì: bịa một người đã dùng và một kết quả. Thêm "cho giống người thật" bằng chuyện không có là lỗi nặng nhất.

## Luật cứng

- Không thêm dữ kiện, ý kiến, trải nghiệm hay cảm xúc của người không có thật.
- Không viết đánh giá, bình luận, lời khách thay cho khách.
- Không sửa nội dung chủ đã duyệt. Muốn sửa thì mở phiếu mới.
- Không dùng skill này để bỏ nhãn nội dung AI hay nhãn quảng cáo, hoặc để qua mặt công cụ phát hiện.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Thêm một câu chuyện cá nhân cho có hồn" | Chuyện không có thật là bịa. Hỏi chủ một chuyện thật. |
| "Câu này hay, cứ giữ dù không có số" | Hay mà áp được cho mọi thương hiệu thì không nói gì cả. |

## Sau khi làm xong

Tự chấm, rồi đi tiếp theo skill của loại việc. Một lỗi giọng lặp lần thứ ba: ghi vào `brain/wiki/so-bai-hoc.md`.

---

Phỏng theo và có sửa đổi `humanizer` của blader/humanizer, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
