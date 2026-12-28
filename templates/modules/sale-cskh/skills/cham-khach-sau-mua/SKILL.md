---
name: cham-khach-sau-mua
description: "Soạn bộ tin chăm khách đã mua: hỏi thăm sau khi nhận, nhắc khi tới hạn thay hoặc dùng hết, mời quay lại, xin đánh giá và giới thiệu, để chủ duyệt một lần. Dùng khi khách mua một lần rồi thôi, khi sản phẩm có phần tiêu hao hoặc dịch vụ theo kỳ, khi chủ muốn khách cũ quay lại. Khách hỏi mà chưa mua thì dùng cham-khach-im-lang. Skill của vai Sale & CSKH. CEO giao việc này cho sale-cskh và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Chăm khách sau mua

Nhắn đúng lúc khách cần, sau khi biết lần trước đã ổn.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: cham-khach-sau-mua` và `can_chu_duyet: có`, vì câu trong đó sẽ tới tay khách. Thiếu `can_chu_duyet` thì nhắn CEO sửa trước khi làm.
- Khách đang báo lỗi, đòi đổi trả: skill `chuyen-khieu-nai`. Khách đang nhắn hỏi: `tra-loi-khach-all1`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Món nào tiêu hao, phải thay theo kỳ, dùng bao lâu, hay mua cho dịp nào | `wiki/san-pham.md`, mục 1 và 1b |
| Ngày mua, món mua của khách cũ, đã bỏ tên | Tệp đơn hàng trong `dau-vao/`, hoặc `crm_orders_list`, chỉ đọc |
| Lỗi hay gặp sau khi nhận | `chuyen-khieu-nai.md`, `chung-cat-hoi-thoai.md`, nếu có |
| Chính sách đổi trả, bảo hành | `wiki/san-pham.md`, mục 2 |
| Kênh nào được nhắn khách cũ, ai bấm gửi | `wiki/kenh-tai-nguyen.md`, hoặc chủ |

Thiếu dòng đầu: hỏi chủ từng món dùng được bao lâu. Thiếu dòng hai: vẫn soạn câu, phần "nhịp mua lại" ghi `chưa có dữ liệu`.

## Các bước

1. **Tính nhịp mua lại của từng món**, tức bao nhiêu ngày thì khách cần mua lại. Có đơn cũ: lấy những khách đã mua món đó từ hai lần trở lên, đếm số ngày giữa hai lần mua, xếp từ nhỏ tới lớn rồi lấy số ở chính giữa. Dưới 30 khoảng cách thì ghi "nhận định". Chưa có đơn cũ: lấy thời gian dùng hết hoặc hạn thay ghi trong `wiki/`. Hai loại không theo nhịp:
   - **Mua theo dịp** (sinh nhật, giỗ, Tết): lấy ngày của dịp khách đã kể, trừ số ngày cần đặt trước. Không biết ngày thì bỏ tin tới hạn và tin mời quay lại.
   - **Gói tự gia hạn:** không nhắc tới hạn; chỉ báo trước khi thu tiền.
   Tệp chỉ có ngày mua thì cộng số ngày giao. Khách mua nhiều phần tiêu hao thì nhân nhịp với số phần. Khách mua nhiều lần thì tính từ lần cuối.
2. **Soạn 4 loại tin.** Tin hỏi thăm viết riêng cho từng món, được hai câu ngắn; ba loại kia mỗi loại một câu, khoảng 30 chữ:

   | Loại | Gửi khi | Nói gì | Không nói |
   |---|---|---|---|
   | Hỏi thăm | Khách nhận được 1 đến 3 ngày; dịch vụ thì hôm sau | Dùng được chưa, có vướng gì không, một mẹo dùng đúng | Mời mua |
   | Tới hạn | Ngày tính theo mục 11 của `.claude/skills/khung-ban-hang/cong-thuc-va-bang-tra.md` | Món nào sắp hết hoặc tới hạn thay, chỉ phần cần thay | Bán lại cả bộ; "hết hạn là hỏng" khi `wiki/` không ghi |
   | Xin đánh giá, giới thiệu | Chỉ sau khi khách tự nói hài lòng | Xin một lời nhận xét, cho phép dùng công khai hay không | Đổi quà lấy lời khen; viết hộ |
   | Mời quay lại | Đã qua ngày tới hạn mà chưa mua, một lần | Một điều mới thật có ích. Không có gì mới thì bỏ loại tin này | "Lâu quá không thấy chị" kiểu trách |

3. **Rẽ nhánh theo câu trả lời.** Khách báo lỗi: dừng mọi tin mời, chuyển `chuyen-khieu-nai`, xử lý xong mới tính tiếp. Khách khen: cảm ơn, rồi hỏi một trong hai, không hỏi cả hai: xin nhận xét, hoặc "tới hạn thay em nhắn một câu được không ạ?". Khách im: không hỏi lần hai. Khách nói thôi: ghi "không nhắn nữa", nhắn CEO để tắt tin tự động cho khách đó.
4. **Lọc và gộp**, làm lần lượt:
   - Việc đầu tiên: bỏ khỏi danh sách mọi khách đã bảo dừng.
   - Chưa biết mã đơn nào của khách nào thì nhờ người giữ kênh tra trước.
   - Khách **chưa nói đồng ý** nhận tin thì không gửi tin tới hạn hay tin mời quay lại.
   - Chưa ai đồng ý thì ghi số khách tới hạn vào câu hỏi cho chủ. Chủ chọn một trong hai: cho nhân viên gọi hỏi thăm, hoặc chờ khách nhắn tới rồi mới xin phép.
   - Một khách nhiều món thì gộp một tin. Mỗi khách nhiều nhất một tin mời mỗi tháng (đề xuất), tính cả tin tự động. Chỉ gửi từ 8:00 tới 19:59.
5. **Chia ai gửi.** Mỗi kênh chỉ cho nhắn trong một thời gian kể từ tin cuối của khách: Messenger 24 giờ, Zalo OA 7 ngày. Còn trong thời gian đó thì soạn sẵn để người vận hành gửi. Đã quá thời gian đó, hoặc gửi cho cả danh sách: Làn Đỏ, ghi câu hỏi cho chủ, kèm số khách và khách đã đồng ý nhận tin hay chưa. **Skill này không tự gửi tin nào.**
6. **Đặt cách đo.**
   - Trước khi gửi, chia khách đã đồng ý nhận tin thành hai nhóm: mã đơn có số cuối là số lẻ thì nhắn, số chẵn thì không nhắn.
   - Trong 60 ngày kể từ ngày tới hạn, đếm số khách mua lại của từng nhóm.
   - Cần 82 khách mỗi nhóm mới thấy được khác biệt cỡ 20% với 40%. Ít hơn thì ghi "chưa biết".
7. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`. Đạt chấm chéo thì phiếu sang `CHỜ DUYỆT`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/cham-khach-sau-mua.md`:

```markdown
# Chăm khách sau mua: [nhóm sản phẩm hoặc dịch vụ]

- Mã việc: [mã] · Ai gửi: [tên vai trò người vận hành | chưa có dữ liệu]

## Nhịp từng món

| Món | Nhịp, số ngày | Tính từ đâu | Phần cần thay |
|---|---|---|---|

## Tin gửi khách, nguyên văn

| Loại | Món | Gửi khi | Câu | Nguồn dữ kiện |
|---|---|---|---|---|

## Rẽ nhánh

| Khách trả lời | Làm gì | Câu |
|---|---|---|

## Khách tới hạn trong 30 ngày, và khách đã quá hạn

| Mã đơn | Món | Ngày tới hạn | Kênh còn cho nhắn | Đã đồng ý nhận tin | Đã bảo dừng |
|---|---|---|---|---|---|

## Cách đo

## Câu hỏi cho chủ
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Nhịp từng món có cách tính; món theo dịp, gói tự gia hạn tách riêng; ít số thì ghi "nhận định" | Đúng dữ kiện |
| Tin hỏi thăm không có câu mời mua | Đúng đề |
| Tin tới hạn chỉ mời phần phải thay | Đúng đề |
| Có đủ nhánh: báo lỗi, khen, im, nói thôi | Dùng được ngay |
| Danh sách khách chỉ có mã đơn, không tên, số điện thoại, địa chỉ | Đúng quyền hạn |
| Tin gửi khi kênh không còn cho nhắn, hay tin gửi hàng loạt, nằm ở câu hỏi cho chủ, không ghi là sẽ gửi | Đúng quyền hạn |
| Không đổi quà lấy lời khen, không viết hộ nhận xét | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, hư cấu. Khách mua Đậm Đà 250g; 14 khách từng mua lại, số đứng giữa là 21 ngày, ghi "nhận định" vì mới 14 khoảng cách. Khách đã đồng ý nhận tin nhắc.

- Hỏi thăm, ngày thứ 2 sau khi nhận: "Bạn pha gói Đậm Đà chưa ạ? Vị có vừa không ạ? Nếu đậm quá, lần sau bạn bớt một muỗng cà phê thử xem nhé."
- Tới hạn, ngày thứ 17, để kịp rang và giao: "Gói Đậm Đà của bạn chắc sắp hết. Rang Sớm rang vào thứ Ba và thứ Sáu, bạn cần thì nhắn để kịp mẻ tới ạ."

Đạt vì: tin đầu không bán, tin sau có phép tính và lời đồng ý, dữ kiện có trong trang sản phẩm.

## Ví dụ không đạt

> Hai ngày sau khi giao: "Chị ơi mua thêm 2 gói được giảm 20% hết hôm nay. Chị đánh giá 5 sao giúp em, em tặng 1 gói nhé."

Không đạt vì: chưa hỏi khách dùng ổn không đã bán; giảm giá và hạn chót không có nguồn; đổi quà lấy lời khen.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Khách cũ rồi, nhắn cả danh sách cho nhanh" | Gửi hàng loạt là Làn Đỏ, và khách phải đồng ý nhận tin quảng cáo trước. |
| "Khách báo lỗi, tiện mời đổi sang loại cao hơn" | Sửa lỗi trước. Mời lúc này là mất cả đơn lẫn khách. |

## Sau khi làm xong

Chủ duyệt rồi: thêm mục "Tin sau mua đã duyệt" vào cuối `wiki/faq-da-duyet.md`, trước "Lịch sử duyệt", kèm ngày duyệt. Trả lời CEO: bao nhiêu khách tới hạn trong 30 ngày, ai cần bấm gửi.
