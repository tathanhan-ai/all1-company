---
name: chon-giup-khach
description: "Soạn bảng chọn giúp khách: khách nói điều gì thì chọn món nào, vì sao, khi nào nói thẳng là không hợp hoặc chưa cần mua. Dùng khi khách hay hỏi 'nên lấy loại nào', khi AI liệt kê cả danh mục thay vì tư vấn, hoặc khi vừa có sản phẩm mới. Skill của vai Sale & CSKH. CEO giao việc này cho sale-cskh và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Chọn giúp khách

Khách nhắn hỏi thường vì đang phân vân giữa mấy món. Bảng này giúp bạn nghe khách nói rồi trả lời được một câu "em chọn món này, vì…".

## Khi nào dùng

- Phiếu việc ghi `loai_viec: chon-giup-khach` và `can_chu_duyet: có`, vì câu trong đó sẽ tới tay khách. Thiếu `can_chu_duyet` thì nhắn CEO sửa trước khi làm. Mỗi phiếu một nhóm sản phẩm hoặc dịch vụ.
- Viết cả cuộc trò chuyện từ chào tới chốt: skill `kich-ban-tu-van-chot-don`. Ghi giá, chính sách mới: skill `bang-gia-va-chinh-sach`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Tên, mô tả, giá, còn bán hay không | `wiki/san-pham.md`, mục 1 |
| Các lựa chọn, chọn theo gì, ai không nên dùng | `wiki/san-pham.md`, mục 1b |
| Món chỉ người thật được trả lời, điều không được nói | `wiki/san-pham.md`, mục 4. Món đó không đưa vào bảng, ghi "chuyển người thật" |
| Câu khách thật đã nói khi phân vân | `bao-cao-hoi-thoai.md`, `chung-cat-hoi-thoai.md`, hoặc tệp tin nhắn trong `dau-vao/` |
| Câu hỏi then chốt và nỗi lo gợi ý của ngành | `.claude/skills/tra-loi-khach-all1/theo-nganh/<industry_template>.md` |

Thiếu dòng đầu: đặt phiếu `KẸT`, ghi thiếu gì, dừng. Thiếu dữ kiện để phân biệt hai món: vẫn làm, dòng đó ghi `chưa có dữ liệu` và thêm câu hỏi cho chủ.

## Các bước

1. **Tìm câu hỏi then chốt**, tức câu mà khách trả lời xong là bạn chọn được món cho họ. Mục 1b đã có thì thử câu đó trước; chưa có, hoặc thử không đạt, thì viết 3 câu ứng viên. Với mỗi câu, thử từng câu trả lời khách có thể nói: câu trả lời đó có loại được món nào không? Giữ câu loại được nhiều món nhất và khách trả lời được ngay, không phải đi đo hay đi hỏi. Tối đa thêm một câu thứ hai.
2. **Lập bảng chọn.** Mỗi dòng là một điều khách nói. Một món chính, nhiều nhất một món thay thế, và **một** điểm khác nhau quyết định giữa hai món. Phải xem mới chọn được (khám răng, khảo sát, kiểm tra đầu vào) thì món chính là buổi xem đó, kèm phí của nó. Hai món tên gần giống nhau (cùng tên khác cỡ, khác đời) thì ghi sẵn câu hỏi lại, nêu cả hai tên và giá: khách gọi tên chung chung thì hỏi câu đó, không tự chọn.
3. **Viết lý do.** Một câu, nối điều khách vừa nói với một dữ kiện trong `wiki/`. Lý do dùng được cho mọi khách ("chất lượng tốt", "nhiều người thích") là chưa phải lý do.
4. **Điền đủ 5 dòng dưới đây.** Ngành không có trường hợp nào thì ghi "không áp dụng" và vì sao.
   - Khách **đang có món cũ**: hỏi mua từ khi nào; còn dùng được thì nói còn dùng được; chỉ thay phần phải thay.
   - Khách **mua cho người khác**: hỏi về người dùng, không hỏi về người mua.
   - Khách **có ít tiền hơn**: món rẻ hơn có thật, nói rõ bớt gì. Không có thì nói không có.
   - Khách **chưa cần mua**: dấu hiệu nào, nói câu gì.
   - Khách **không nên dùng**: lấy từ cột "Ai không nên dùng" và các dòng cấm ở mục 1b. Trúng đúng trường hợp của khách thì nói ngay là không nên dùng. Muốn nói là **dùng được** khi khách có bệnh, có thai, là trẻ nhỏ mà `wiki/` chưa ghi rõ thì phải hỏi chủ trước.
5. **Viết tin để khách chuyển cho người khác.** Với món bán nhiều nhất: một tin 4 dòng gồm món gì, giá đã gồm gì, vì sao hợp, đổi trả ra sao. Dùng khi khách nói "để hỏi vợ, hỏi sếp".
6. **Viết câu mẫu** cho mỗi dòng: điều khách nói, món, lý do, giá. Một tin, không quá 40 chữ. Giá và tên món chép nguyên văn; lời dẫn thì bạn viết, chủ duyệt.
7. **Thử bảng trên khách cũ.** Lấy 5 khách thật ở đầu vào. Chỉ đọc câu khách nói lúc phân vân, dùng bảng để chọn món. Chọn xong mới so với món khách đã mua hoặc điều khách nói sau đó. Lỡ biết trước khách mua gì thì ghi "đã biết trước kết quả". Lệch thì sửa dòng ấy hoặc ghi vì sao lệch. Để ý khách mua rồi xin đổi: đó là câu mình đã quên hỏi.
8. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`. Đạt chấm chéo thì phiếu sang `CHỜ DUYỆT`.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/bang-chon.md`:

```markdown
# Bảng chọn giúp khách: [nhóm sản phẩm]

- Mã việc: [mã] · Câu hỏi then chốt: "[câu]" · Câu thứ hai, nếu cần: "[câu | không]"

## Bảng chọn

| Khách nói | Chọn | Vì sao, một câu | Món thay thế và điểm khác | Câu mẫu | Nguồn |
|---|---|---|---|---|---|

## Khi không bán, hoặc bán ít hơn

| Trường hợp | Dấu hiệu | Nói gì | Ai quyết |
|---|---|---|---|
| Đang có món cũ | | | |
| Mua cho người khác | | | |
| Ít tiền hơn | | | |
| Chưa cần mua | | | |
| Không nên dùng | | | [bạn | chuyển người thật] |

## Tin để khách chuyển cho người khác

[4 dòng]

## Thử bảng trên 5 khách cũ

| Khách nói, đã bỏ tên | Bảng chọn | Khách đã lấy | Khớp |
|---|---|---|---|

## Câu hỏi cho chủ
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Câu then chốt có câu trả lời nào cũng loại được ít nhất một món, khách trả lời được ngay | Đúng đề |
| Mỗi dòng một món chính, nhiều nhất một món thay thế, một điểm khác | Đúng đề |
| Lý do nối điều khách nói với một dữ kiện có nguồn | Đúng dữ kiện |
| Đủ 5 dòng "không bán hoặc bán ít hơn", dòng không áp dụng có lý do | Đúng quyền hạn |
| Giá, tên món chép nguyên văn, đều còn bán | Đúng dữ kiện |
| Đã thử bảng trên 5 khách cũ có thật, dòng lệch có giải thích | Dùng được ngay |
| Không cam kết kết quả. Công dụng sức khoẻ, chữ "nhất", "số một" chỉ có khi `wiki/` ghi kèm số giấy tờ | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, hư cấu. Câu then chốt: "Bạn pha phin hay pha giấy lọc?"

| Khách nói | Chọn | Vì sao | Thay thế và điểm khác | Câu mẫu |
|---|---|---|---|---|
| "Pha phin, thích đậm" | Đậm Đà 250g | Robusta rang đậm, hợp phin | Sớm Mai, vị nhẹ hơn | "Bạn pha phin và thích đậm thì lấy Đậm Đà, Robusta rang đậm, gói 250g 120.000đ ạ." |
| "Nhà còn nửa gói, mua sẵn được không" | Chưa mua | Rang thứ Ba và thứ Sáu, giao trong 48 giờ | không | "Nhà còn nửa gói thì bạn cứ dùng gần hết rồi hẵng đặt ạ. Rang Sớm rang mỗi thứ Ba, thứ Sáu, giao trong 48 giờ nên bạn không cần mua trữ." |

Đạt vì: câu then chốt chọn được món ngay, lý do gắn lời khách, có dòng nói khách chưa cần mua.

## Ví dụ không đạt

> Khách hỏi nên lấy loại nào: "Dạ bên em có Sớm Mai, Đậm Đà, Phin Giấy, combo quà tặng, loại nào cũng ngon nhất ạ, chị thích loại nào em lên đơn luôn."

Không đạt vì: đổ cả danh mục, trả câu hỏi về cho khách; "ngon nhất" không có nguồn; chốt khi chưa chọn giúp.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Đưa nhiều loại cho khách có quyền chọn" | Khách nhắn tới vì chưa chọn được. Đưa hai món là đủ, khách muốn xem thêm sẽ hỏi. |
| "Nói khách chưa cần mua là mất đơn" | Đơn không hợp dễ thành đơn trả, đơn khiếu nại. |

## Sau khi làm xong

Chủ duyệt rồi: ghi câu then chốt và bảng chọn vào mục "Đề xuất sửa bộ não" của phiếu để chủ trang đưa vào mục 1b của `wiki/san-pham.md`; câu mẫu thì bạn thêm vào `wiki/faq-da-duyet.md`. Đề nghị CEO giao `luyen-tu-van` trước khi dùng với khách.
