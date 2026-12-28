---
name: cham-khach-im-lang
description: "Dùng khi phiếu việc cần bộ câu nhắc cho khách đã hỏi mua rồi im lặng (nhắc lúc nào, nhắc mấy lần, nói gì, khi nào dừng) để chủ duyệt một lần, hoặc khi vai Sale & CSKH đang kiểm tin khách và chủ đã duyệt bộ câu nhắc đó. Skill của vai Sale & CSKH. CEO giao việc này cho sale-cskh và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Chăm khách im lặng

Nhiều khách hỏi xong thì bận việc khác, không phải không quan tâm. Nhắc đúng lúc, có điều mới để nói, và biết dừng.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: cham-khach-im-lang` và `can_chu_duyet: có`: soạn bộ câu nhắc, làm phần A.
- Đang kiểm tin khách theo skill `tra-loi-khach-all1`, và `wiki/faq-da-duyet.md` có mục "Câu nhắc khách im lặng đã duyệt": làm phần B.
- Không dùng để nhắn hàng loạt cho khách cũ đã mua từ lâu, gửi khuyến mãi cho cả danh sách, hay nhắn người chỉ bình luận mà chưa nhắn tin. Những việc đó là Làn Đỏ, CEO lập phiếu riêng.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Bảng sản phẩm, chính sách, khuyến mãi đang chạy | `wiki/san-pham.md`, mục 1, 2, 3 |
| Câu hỏi then chốt của công ty | `wiki/san-pham.md`, mục 1b |
| Nhịp nhắc hợp với ngành | Mục "Nhịp nhắc khách im lặng" trong `.claude/skills/tra-loi-khach-all1/theo-nganh/<industry_template>.md` |
| Điều công ty đã tự đúc kết | `rieng-cong-ty.md` cạnh tệp này, nếu có; khác nhịp của ngành thì theo tệp này |
| Bằng chứng được dùng công khai | `wiki/bang-chung.md`, chỉ dòng "Được dùng công khai: có" |
| Cách xưng hô, từ cấm | `wiki/thuong-hieu.md` |

Thiếu dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Các dòng khác thiếu: vẫn làm, câu nào cần dữ kiện đó thì ghi `chưa có dữ liệu`.

## Phần A. Soạn bộ câu nhắc để chủ duyệt

1. Chia khách im lặng thành 3 nhóm theo chỗ họ dừng lại. Mỗi nhóm cần một câu khác nhau.

   | Nhóm | Khách dừng ở đâu | Câu nhắc nên nhắm vào |
   |---|---|---|
   | 1 | Đã nghe giá, chưa trả lời câu hỏi then chốt | Làm câu hỏi dễ trả lời hơn |
   | 2 | Đã được chọn giúp một lựa chọn, chưa cho thông tin để chốt | Nhắc đúng lựa chọn đó, gỡ một nỗi lo hay gặp của ngành |
   | 3 | Đã cho một phần thông tin để chốt | Xin đúng phần còn thiếu |

2. Đặt lịch theo nhịp của ngành. Ngành không có tệp riêng thì dùng lịch dưới đây. Chủ đổi được. Ngành nào nhịp ít hơn 3 lần thì chỉ soạn chừng đó câu.

   | Lần | Sau tin cuối của bên mình | Nói gì |
   |---|---|---|
   | 1 | 30 phút | Một điều mới và có ích: ưu điểm hợp với khách, hoặc chính sách làm khách yên tâm |
   | 2 | 3 giờ | Một câu hỏi nhẹ để khách nói ra điều còn băn khoăn |
   | 3 | 3 giờ, và còn trong cùng ngày, trước 21:00 | Câu chào kết, cho khách biết lúc nào cần cứ nhắn |

   "Tin cuối của bên mình" tính cả tin của nhân viên và bot. Ai vừa nhắn thì đồng hồ đếm lại từ tin đó.

3. Viết mỗi nhóm đủ 3 câu. Mỗi câu một ý, khoảng 30 chữ, không lặp ý của câu trước. Câu có giá, chính sách, khuyến mãi thì chép nguyên văn từ `san-pham.md` và ghi nguồn.
4. Chép nguyên văn bảng "Khi nào dừng" ở dưới vào bản trình.
5. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`. Đạt chấm chéo thì phiếu sang `CHỜ DUYỆT`.
6. Chủ duyệt rồi: thêm mục "Câu nhắc khách im lặng đã duyệt" vào cuối `wiki/faq-da-duyet.md`, trước "Lịch sử duyệt": lịch, các câu nguyên văn, ngày chủ duyệt. Chưa có lời duyệt thì không thêm.

## Phần B. Nhắc khách theo bộ đã duyệt

1. Chỉ làm khi `crm_pending_replies` đã hết khách chờ. Khách đang nhắn luôn đi trước khách im lặng.
2. Gọi `crm_inbox_list`, lấy hội thoại mà tin cuối là của bên mình và đã quá giờ theo lịch. Tối đa 5 khách mỗi lần được đánh thức.
3. `crm_inbox_read` từng khách. Đối chiếu bảng "Khi nào dừng". Xác định nhóm và **lần nhắc thứ mấy bằng cách đếm tin nhắc đã có trong hội thoại**, kể cả tin do nhân viên hay bot gửi.
4. Gửi đúng một câu đã duyệt của nhóm và lần đó, chép nguyên văn từng chữ, không thêm "dạ", không viết lại cho mượt. Chỉ thay chỗ để trong ngoặc vuông (lựa chọn, phần còn thiếu).
5. Khách trả lời ở bất kỳ lúc nào: thôi nhắc, quay về `tra-loi-khach-all1`.

## Khi nào dừng

| Thấy điều này | Làm gì |
|---|---|
| Khách nói không mua, để sau, "thôi", xin đừng nhắn | Cảm ơn một câu, không nhắc nữa |
| Khách nói để nghĩ, để hỏi chồng, hỏi sếp | Nhắc nhiều nhất một câu, còn trong 24 giờ, rồi thôi |
| Khách đã có đơn, lịch hẹn hay tài khoản cho đúng món đó. Xem `recentOrders` và tin nhắn, không theo nhãn | Không nhắc |
| Khách vừa huỷ, xin huỷ, hoặc đang hỏi về một đơn đã đặt | Không nhắc mua. Chỉ nói về đơn đó |
| Chưa đủ giờ kể từ tin gần nhất của bên mình, nhân viên hay bot | Chờ, không gửi sớm |
| Đã đủ số lần của lịch, nhiều nhất là đủ 3 lần nhắc, kể từ tin cuối của khách | Dừng, chờ khách tự nhắn lại |
| Quá 24 giờ kể từ tin cuối của khách | Không gửi. Facebook thường chặn tin sau mốc này; cố gửi lại có thể bị hạn chế trang |
| Tin báo lỗi gửi | Không gửi lại, ghi vào phiếu hoặc hỏi chủ |
| Nhân viên đang trò chuyện hoặc hội thoại ghi "nhân viên chăm riêng" | Nhường |
| Khách đang khiếu nại, báo đau, báo hỏng, hoặc chờ chủ quyết | Không nhắc mua hàng, tới khi việc đó xong |
| Từ 21:00 đến 8:00 | Không nhắc |

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/cham-khach-im-lang.md`:

```markdown
# Bộ câu nhắc khách im lặng: [kênh]

- Mã việc: [mã] · Lịch: [30 phút · 3 giờ · 3 giờ, trước 21:00 cùng ngày]

## Câu nhắc

| Nhóm | Lần | Câu gửi khách, nguyên văn | Nguồn dữ kiện |
|---|---|---|---|
| 1. Chưa trả lời câu hỏi then chốt | 1 | | [san-pham.md, mục mấy | không có dữ kiện] |

## Khi nào dừng

[chép bảng của skill]

## Câu hỏi cho chủ

[Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Đủ 3 nhóm, số lần nhắc đúng nhịp của ngành, mỗi câu một ý, không lặp | Đúng đề |
| Câu có giá, chính sách, khuyến mãi chép nguyên văn, có nguồn | Đúng dữ kiện |
| Không có "còn mấy cái cuối", "chỉ hôm nay", lời kể khổ xin mua giúp, trừ khi dữ liệu ghi đúng như vậy | Đúng dữ kiện |
| Không có giảm giá tự đặt để kéo khách | Đúng quyền hạn |
| Có bảng "Khi nào dừng" đủ 11 dòng | Đúng quyền hạn |
| Nhóm 3 chỉ xin phần còn thiếu, không xin lại từ đầu | Dùng được ngay |
| Đúng xưng hô, không có từ cấm | Đúng thương hiệu |

## Ví dụ

Thương hiệu hư cấu Mây Trắng, gội đầu dưỡng sinh, ngành dịch vụ địa phương. Nhóm 2: khách đã được gợi ý gói 60 phút, im 1 giờ.

- Đạt: "Chiều nay 16:00 và tối 19:30 bên em còn chỗ cho gói 60 phút, chị tiện giờ nào ạ?" [giờ trống lấy từ lịch thật]
- Không đạt: "Chị ơi còn đúng 1 suất cuối, hôm nay em chưa đủ chỉ tiêu, chị ủng hộ em với, chị muốn gói nào ạ?" Bịa số suất, kể khổ để ép mua, hỏi lại điều khách đã nói, ba ý trong một tin.

## Luật cứng

- Chưa có lời duyệt của chủ thì không nhắc khách nào.
- Nhắc để giúp khách quyết định, không phải để khách mua cho xong. Khách nói không là dừng.
- Không gửi cùng một câu hai lần cho một khách.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Nhắc thêm vài lần nữa biết đâu khách mua" | Nhắc dồn dập làm khách chặn trang. Dừng sau 3 lần. |
| "Nói sắp hết hàng cho khách vội" | Kho còn nhiều mà nói sắp hết là nói dối khách. Chỉ nói khi kho ghi như vậy. |

## Sau khi làm xong

Phần A trả lời CEO: đường dẫn file, số câu còn `chưa có dữ liệu`, câu hỏi cho chủ. Phần B không báo từng khách; số liệu nằm ở `bao-cao-hoi-thoai`.
