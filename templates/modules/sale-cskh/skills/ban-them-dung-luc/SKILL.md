---
name: ban-them-dung-luc
description: "Soạn bảng mời thêm (upsell, bán kèm, bán chéo): khách vừa chốt món nào thì mời món gì, câu mời ra sao, khi nào không mời, để chủ duyệt một lần rồi AI dùng khi trả lời khách. Dùng khi chủ muốn khách mua nhiều hơn mỗi đơn, khi khách hay tự hỏi mua món đi kèm, khi AI mời lung tung hoặc không biết giá món kèm. Skill của vai Sale & CSKH. CEO giao việc này cho sale-cskh và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Bán thêm đúng lúc

Mời thêm chỉ đáng làm khi khách dùng món chính tốt hơn nhờ món thêm. Khách thấy bị ép thì dễ trả lại cả đơn.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: ban-them-dung-luc` và `can_chu_duyet: có`, vì câu trong đó sẽ tới tay khách. Thiếu `can_chu_duyet` thì nhắn CEO sửa trước khi làm.
- Gộp nhiều món thành gói có giá riêng: skill `dong-goi-san-pham`. Nhắc khách cũ quay lại: skill `cham-khach-sau-mua`.
- Đang trả lời khách thì chỉ dùng bảng đã duyệt, theo `tra-loi-khach-all1`. Skill này soạn bảng, không nhắn khách.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Món đang bán, giá, còn bán hay không | `wiki/san-pham.md`, mục 1 |
| Món nào đã gồm món nào, phần tiêu hao, phần phải thay; món chỉ người thật được trả lời | `wiki/san-pham.md`, mục 1b và 4 |
| Đơn của 90 ngày gần nhất: món nào hay đi cùng, đơn nào không nhận hay bị trả | Tệp đơn hàng trong `dau-vao/` |
| Câu khách **tự hỏi** mua thêm | `bao-cao-hoi-thoai.md`, tin nhắn trong `dau-vao/` |
| Giá vốn, phí giao | Phiếu việc hoặc `quyet-dinh/` |

Thiếu dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu đơn cũ: dựa vào câu khách tự hỏi, ghi "chưa đo". Thiếu giá vốn: để trống ô lãi, thêm câu hỏi cho chủ.

## Các bước

1. **Gom món có thể mời.** Với mỗi món chính, liệt kê tối đa 3 món để mời kèm. Khách chỉ mua món lẻ, như phần tiêu hao, thì món lẻ đó cũng có một dòng riêng, thường ghi "không mời". Xét lần lượt, gặp món nào có thật thì lấy:
   1. Thiếu thì món chính không dùng được. Món này **nói ngay lúc tư vấn**, trước khi chốt; để khách về mới biết thiếu là lỗi của mình.
   2. Khách đã tự hỏi mua kèm.
   3. Phần tiêu hao hoặc phải thay của món khách mua.
   4. Giúp đúng việc khách đã kể.
   5. Cỡ lớn hơn hoặc bản cao hơn, chỉ khi bản khách chọn không đủ cho nhu cầu khách nói.
2. **Bỏ khỏi danh sách** những món sau:
   - Món không nói được "vì sao khách này cần" trong một câu.
   - Món đã nằm trong bộ khách mua, món phải gửi kiện riêng, món đang có khiếu nại chưa xử lý.
   - Món liên quan sức khoẻ mà `wiki/` chưa có giấy tờ.
   - Món chỉ người thật được trả lời.
   - Sữa cho trẻ dưới 24 tháng, bình bú, rượu, thuốc lá, thuốc kê đơn. Khách hỏi nhóm này thì chỉ đáp, không mời, không ưu đãi.
3. **Chọn nhiều nhất một món** cho mỗi món chính. Không món nào qua được bước 2 thì ghi "không mời", vẫn là bảng đạt. Ưu tiên món rẻ hơn hẳn món chính. Khách đã nói số tiền định chi thì tổng không vượt số đó.
4. **Tính lãi** theo mục 8 của `.claude/skills/khung-ban-hang/cong-thuc-va-bang-tra.md`: lãi thêm, và tỷ lệ khách không nhận đơn có món thêm lên tới bao nhiêu thì bắt đầu lỗ. Lấy các đơn đã đủ 14 ngày.
5. **Viết câu mời**, một tin: tên món, việc nó giúp, giá, `[tổng mới]` (gồm phí giao, AI điền lúc gửi), và một lối từ chối dễ ("mình có cần không ạ?"). Không có lý do chung chung, không giảm giá, không "chỉ còn", không "ai cũng lấy".
6. **Viết hai câu đi kèm:** khách nói không ("Dạ vâng ạ, em lên [món chính] thôi ạ") và khách đồng ý ("Dạ thêm [món] thì tổng [tiền] gồm phí giao ạ. Em đang nhờ thêm vào đơn [mã], xong em báo mình."). Lúc đó đơn chưa đổi, nên không viết như thể đã thêm xong.
7. **Chép nguyên bảng "Không mời"** ở dưới vào bản trình.
8. **Đặt cách đo:** số lần mời, số lần nhận, số đơn có món thêm mà khách không nhận. Dưới 30 lần mời: chỉ ghi. 30 đến 100: chỉ dừng khi thấy hại rõ. Từ 100: báo tỷ lệ kèm khoảng ở mục 4 của tệp công thức. So lãi của nhóm được mời với nhóm không mời cần cỡ hàng nghìn đơn mỗi nhóm; ít hơn thì ghi "chưa biết".
9. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`. Đạt chấm chéo thì phiếu sang `CHỜ DUYỆT`.

## Không mời

| Khách | Làm gì |
|---|---|
| Đang khiếu nại, giao chậm, hàng lỗi, kể cả lỗi vừa sửa xong | Chỉ lo việc đó. Để lần mua sau hãy mời |
| Bị đau, bỏng, dị ứng sau khi dùng món hay dịch vụ của mình; món hỏng nguy hiểm | Chuyển người thật, dừng bán |
| Có bệnh, có thai mà chưa rõ dùng được không | Hỏi chủ trước, chưa mời |
| Vừa huỷ, đòi trả, đòi hoàn tiền | Làm thủ tục |
| Đã nói không, nói hết tiền, định vay để mua, đang sợ, có tang | Không mời, không đổi sang món khác |
| Chưa chốt món chính | Giúp chọn cho xong đã |
| Hàng đã gửi đi | Khách tự hỏi thì lên đơn mới, báo phí giao |
| Đang hỏi về đơn đã đặt | Trả lời về đơn đó |

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/bang-moi-them.md`:

```markdown
# Bảng mời thêm: [nhóm sản phẩm]

- Mã việc: [mã] · Đơn đã đọc: [số], từ [ngày] đến [ngày]

## Bảng để chủ duyệt

| Khách chốt | Mời thêm | Vì sao cần, một câu | Câu mời, nguyên văn | Giá thêm | Căn cứ |
|---|---|---|---|---|---|

- Khách nói không: "[câu]"
- Khách đồng ý: "[câu báo tổng mới và đang nhờ thêm vào đơn]"

## Phải nói ngay khi tư vấn

| Món chính | Thiếu gì thì không dùng được | Giá |
|---|---|---|

## Không mời

[chép bảng của skill]

## Lãi

| Khách chốt | Lãi thêm | Tỷ lệ không nhận tối đa của đơn có món thêm |
|---|---|---|

## Cách đo và câu hỏi cho chủ

[Khâu lên đơn đang ứ, khách đang chờ thì đề nghị gỡ trước khi bật mời thêm.]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi món chính mời nhiều nhất một món, còn bán, có giá; hoặc ghi "không mời" kèm lý do | Đúng đề |
| Lý do nói được khách cần để làm gì, không nói vì shop muốn bán | Đúng đề |
| Có căn cứ: khách tự hỏi mấy lần, hoặc đi cùng ở mấy đơn; chưa có thì ghi "chưa đo" | Đúng dữ kiện |
| Không mời món đã nằm trong bộ khách mua, món chỉ người thật được trả lời | Đúng dữ kiện |
| Câu mời có giá, tổng mới và lối từ chối | Dùng được ngay |
| Có câu khi khách nói không; câu khi khách đồng ý nói đang nhờ thêm, không nói đã thêm xong | Dùng được ngay |
| Không có giảm giá, quà, khan hiếm ngoài `wiki/san-pham.md` | Đúng quyền hạn |
| Bảng "Không mời" chép đủ | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, hư cấu. Đọc 86 đơn, 9 khách tự hỏi mua giấy lọc.

| Khách chốt | Mời thêm | Vì sao cần | Câu mời, nguyên văn | Giá thêm | Căn cứ |
|---|---|---|---|---|---|
| Sớm Mai 250g, khách pha giấy lọc | Giấy lọc 100 tờ | Giấy hay hết trước cà phê | "Bạn còn giấy lọc không ạ? Rang Sớm có tập 100 tờ 45.000đ, gửi cùng đơn này thì tổng là [tổng mới]. Bạn có cần thêm không ạ?" | 45.000đ | 9 khách tự hỏi |

- Khách nói không: "Dạ vâng ạ, Rang Sớm lên 1 gói Sớm Mai 165.000đ thôi ạ."

Đạt vì: món thêm giúp dùng món chính, có căn cứ, có giá, từ chối là dừng.

## Ví dụ không đạt

> Khách vừa chốt 1 gói: "Chị lấy thêm 2 gói nữa em giảm 10%, khách nào cũng lấy combo 3 hết. Không thì lấy phin nhé? Hay ly?"

Không đạt vì: ưu đãi không có nguồn; "khách nào cũng lấy" không có số; mời ba món liền; không có lý do khách cần.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Mời lúc khách đang chọn cho tiện" | Chen vào lúc đó dễ làm khách nghĩ lại cả đơn. Chốt xong đã. |
| "Khách từ chối món này thì thử món khác" | Lần hai là nài. Khách đã nói không. |
| "Thêm luôn vào đơn, khách không thích thì bỏ ra" | Khách không gật là không có trong đơn. Đơn sai làm mất cả đơn đúng. |

## Sau khi làm xong

Chủ duyệt rồi: bảng mời, hai câu đi kèm và bảng "Phải nói ngay khi tư vấn" vào mục "3b. Mời thêm đã duyệt" của `wiki/san-pham.md`, kèm ngày duyệt. Trang đó do `san-pham-dao-tao` giữ, nên bạn ghi vào mục "Đề xuất sửa bộ não" của phiếu, chủ trang chép. Trang cũ chưa có mục 3b thì thêm sau mục 3. Món kèm chưa có ở mục 1 thì mở phiếu `bang-gia-va-chinh-sach`. Trả lời CEO: mấy dòng chờ duyệt, món nào khách hỏi mà chưa có giá.
