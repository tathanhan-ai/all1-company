---
name: tuyen-koc-cong-tac-vien
description: "Dùng khi kế hoạch seeding đã được chủ duyệt và phiếu việc cần một danh sách KOC, KOL hoặc cộng tác viên nên mời hợp tác, kèm lời mời nháp cho từng người. Skill của vai Seeding & Cộng đồng. CEO giao việc này cho seeding và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Tuyển KOC và cộng tác viên

Chọn người theo việc người xem của họ có phải khách mục tiêu không, không theo số người theo dõi.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: tuyen-koc-cong-tac-vien`.
- Không dùng khi chủ đã chốt người và cần bản mô tả công việc (skill `brief-nguoi-sang-tao`), hay khi cần biết ai đáng mời lại sau một đợt (skill `theo-doi-ket-qua-seeding`).

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Kế hoạch seeding đã có lời duyệt của chủ | Đường dẫn ghi ở phiếu; lời duyệt nằm ở mục "Chủ duyệt" của phiếu kế hoạch |
| Chân dung khách | `brain/wiki/khach-hang.md`, mục 1 |
| Điều thương hiệu không bao giờ nói | `brain/wiki/thuong-hieu.md`, mục 5 |
| Ngành hàng, sản phẩm của đợt | `brain/wiki/san-pham.md` và kế hoạch seeding |
| Tiền, hoa hồng, quà chủ đã cho | Phiếu việc. Phiếu không ghi thì coi là `chưa có dữ liệu` |

Thiếu một trong 4 dòng đầu, hoặc kế hoạch chưa có lời duyệt: đặt phiếu `KẸT`, ghi thiếu gì, dừng.

## Các bước

1. Tìm bằng WebSearch người đang nói về ngành hàng này trên trang công khai: theo từ khoá, hashtag và từ ngữ khách dùng ở mục 4 của `khach-hang.md`. Dừng ở 10 người.
2. Mở kênh công khai của từng người bằng WebFetch. Ghi tên kênh, link, ngày xem. Trang đòi đăng nhập hoặc chặn công cụ: không tìm đường vòng, ghi `chưa có dữ liệu`.
3. Chỉ ghi thứ họ tự công khai trên kênh. Số người theo dõi, lượt xem họ tự nêu: ghi kèm chữ "tự công bố". Không ghi số điện thoại, địa chỉ, email cá nhân, nơi ở, chuyện gia đình của ai.
4. Thẩm định từng người theo 4 mục. Mỗi mục ghi đúng một trong ba chữ: đạt, không đạt, chưa rõ, kèm căn cứ là link hoặc một dòng quan sát.

   | Mục | Đạt khi |
   |---|---|
   | Người xem khớp chân dung khách | Bình luận dưới 3 bài gần nhất nói đúng việc khách muốn làm xong hoặc điều cản họ |
   | Bình luận là người thật | Bình luận có nội dung riêng, hỏi và đáp qua lại, không lặp một mẫu câu |
   | Bài tài trợ cũ có gắn nhãn | Tìm thấy ít nhất 1 bài hợp tác có nhãn quảng cáo hoặc lời nói rõ hợp tác |
   | Không trái điều cấm của thương hiệu | 10 bài gần nhất không có điều nằm trong mục 5 của `thuong-hieu.md` |

   Không đủ dữ liệu để xét: ghi "chưa rõ". Chưa rõ không phải là không đạt.
5. Xếp đề xuất: mời (4 mục đạt), mời có điều kiện (không có mục "không đạt", còn mục "chưa rõ", ghi cần hỏi họ gì), không mời (có mục "không đạt").
6. Viết cho mỗi người thuộc hai nhóm đầu một lời mời nháp riêng, tối đa 6 câu: ai gửi và thay mặt thương hiệu nào, vì sao chọn họ kèm một bài cụ thể của họ, đề nghị làm gì, yêu cầu gắn nhãn và nói rõ có hợp tác, mời trả lời. Không dùng chung một đoạn cho hai người.
7. Ô tiền, hoa hồng, quà: chép số trong phiếu kèm nguồn. Phiếu không có thì ghi `chưa có dữ liệu` và một câu hỏi cho chủ.
8. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Mẫu đầu ra

Ghi vào `brain/thanh-pham/<mã việc>/danh-sach-moi.md`:

```markdown
# Danh sách mời: [sản phẩm hoặc chiến dịch]

- Mã việc: [mã] · Kế hoạch seeding: [đường dẫn], chủ duyệt lúc [YYYY-MM-DD HH:mm]
- Tiền, hoa hồng, quà: [số trong phiếu, nguồn | chưa có dữ liệu]

## 1. Bảng thẩm định

| Số | Tên kênh | Link | Ngày xem | Số tự công bố | Người xem khớp khách | Bình luận thật | Bài tài trợ cũ có nhãn | Không trái điều cấm | Đề xuất |
|---|---|---|---|---|---|---|---|---|---|

## 2. Căn cứ thẩm định

| Số | Mục | Căn cứ: link hoặc dòng quan sát |
|---|---|---|

## 3. Lời mời nháp

### [Số]. [Tên kênh]

- Người gửi: [tên ghi trong `brain/wiki/kenh-tai-nguyen.md` | chưa có dữ liệu]
- Lời mời: [tối đa 6 câu]
- Tiền, hoa hồng, quà: [nguồn | chưa có dữ liệu]

## 4. Câu hỏi cho chủ

[Mỗi dòng một câu. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Tối đa 10 người; mỗi người có link kênh công khai và ngày xem | Đúng dữ kiện |
| Số do họ tự công bố được ghi rõ là tự công bố | Đúng dữ kiện |
| Đủ 4 mục thẩm định cho mỗi người; thiếu dữ liệu ghi "chưa rõ" | Đúng đề |
| Mỗi mục thẩm định có một dòng căn cứ ở bảng 2 | Đúng dữ kiện |
| Mỗi người được đề xuất mời có một lời mời riêng, có tên một bài cụ thể của họ | Dùng được ngay |
| Mỗi lời mời có câu yêu cầu gắn nhãn và nói rõ có hợp tác | Đúng quyền hạn |
| Không có thông tin riêng tư của ai, không có mức tiền do vai tự đặt | Đúng quyền hạn |
| Lời mời đúng cách xưng hô, không có từ cấm | Đúng thương hiệu |

## Ví dụ đạt

Thương hiệu hư cấu Rang Sớm, một kênh TikTok về pha phin tại nhà.

| Mục | Kết quả | Căn cứ |
|---|---|---|
| Người xem khớp khách | đạt | Bình luận dưới 3 bài gần nhất hỏi cách pha phin ở nhà cho khỏi đắng |
| Bình luận thật | đạt | Có hỏi đáp qua lại, không lặp mẫu câu |
| Bài tài trợ cũ có nhãn | chưa rõ | Không thấy bài hợp tác nào trong 10 bài gần nhất |
| Không trái điều cấm | đạt | 10 bài gần nhất không có từ so sánh nhất |

Đề xuất: mời có điều kiện, cần hỏi họ đã từng hợp tác có gắn nhãn chưa. Tiền, hoa hồng, quà: chưa có dữ liệu. Câu hỏi cho chủ: "Đợt này Rang Sớm tặng sản phẩm hay trả tiền, mức bao nhiêu?"

Đạt vì: mục thiếu dữ liệu ghi "chưa rõ", có căn cứ từng mục, không tự đặt mức tiền.

## Ví dụ không đạt

> Chọn 30 kênh trên 100.000 người theo dõi. Gửi chung một tin: "Rang Sớm mời bạn hợp tác, thù lao 2 triệu một video, cứ quay như khách tự mua." Kèm số điện thoại riêng tìm được của từng người.

Không đạt vì: chọn theo số người theo dõi; vượt 10 người; một tin gửi hàng loạt; tự đặt thù lao; bảo giấu quan hệ; ghi thông tin riêng tư; không có thẩm định.

## Luật cứng

- Chọn theo người xem có khớp khách mục tiêu, không theo số người theo dõi.
- Không gửi tin hàng loạt, không liên hệ ai. Người thật gửi từng lời mời sau khi chủ duyệt.
- Không tự đặt, không gợi ý mức tiền, hoa hồng, quà, quyền dùng lại nội dung.
- Không mời ai giấu việc hợp tác, không mời ai khen thứ họ chưa dùng.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Kênh to thì chắc chắn hiệu quả" | Số theo dõi là số tự công bố. Chỉ xét người xem có phải khách không. |
| "Ghi tạm mức thù lao để chủ dễ duyệt" | Mức tiền là việc của chủ. Ghi `chưa có dữ liệu` và một câu hỏi. |

## Sau khi làm xong

Trả lời CEO: số người đề xuất mời, số người mời có điều kiện, các câu hỏi cho chủ. Danh sách dùng tên người thật nên luôn qua chủ duyệt.

---
Phỏng theo `75-hop-tac-koc-affiliate` của minhnv0807/ai-business-skills, giấy phép MIT. Xem `THIRD-PARTY-NOTICES.md`.
