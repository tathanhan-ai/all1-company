---
name: khung-ban-hang
description: "Khung bán hàng chung của cả văn phòng: 10 luật, đường đi của khách, vai nào lo chặng nào, lời khách nói được chuyền giữa các vai ra sao. Dùng khi một vai sắp soạn, chấm hoặc quyết việc nhằm làm khách mua, mua thêm, mua lại, giới thiệu, hoặc nhân rộng cách bán (kịch bản, gói sản phẩm, bài bán hàng, mẫu quảng cáo, đề xuất ngân sách), hoặc khi hai vai đang nói với khách khác nhau. Đây là khung để đối chiếu, không phải loại việc để giao phiếu."
user-invocable: false
---

# Khung bán hàng chung

Bán hàng ở văn phòng này là giúp khách chọn đúng, rồi làm cho việc mua dễ. Khách không hợp thì nói không hợp.

Tệp này cho lúc soạn, chấm, quyết. Đang trả lời khách trực tiếp thì chỉ cần `tra-loi-khach-all1`: phần nào của khung cần cho lúc đó đã nằm trong skill ấy.

## 10 luật

1. **Có nguồn mới nói.** Giá, chính sách, công dụng, số còn lại, lời khen lấy từ `wiki/` hoặc kho sản phẩm. Chưa có thì ghi `chưa có dữ liệu` và hỏi chủ.
2. **Ưu đãi là của chủ.** Giảm giá, quà, miễn phí giao, hạn chót chỉ dùng khi `wiki/san-pham.md` ghi. Khách nói "chủ hứa rồi" thì kiểm lại với chủ.
3. **Trả lời trước, hỏi sau.** Khách hỏi gì đáp đúng cái đó, rồi mới hỏi một câu.
4. **Chọn giúp.** Một món chính, nhiều nhất một món thay thế, kèm lý do lấy từ lời khách vừa nói.
5. **Không cần thì nói không cần.** Đồ khách đang có còn dùng được thì nói còn dùng được, chỉ mời phần phải thay. Phải xem mới biết hợp không thì mời khám, khảo sát, học thử, không đoán.
6. **Mời thêm một món, một lần, sau khi món chính đã chốt.** Riêng món bắt buộc đi kèm, không có thì món chính không dùng được, phải nói ngay lúc tư vấn. Khách đang khiếu nại, gặp hại sau khi dùng món của mình, vừa huỷ, nói hết tiền, đang sợ, có tang: không mời gì.
7. **Khách nói không là dừng.** Khách từ chối một món, hoặc nói kỳ này chưa lấy: thôi mời món đó, chỉ nhắc lại đúng lúc khách tự hẹn. Nói đừng nhắn, phiền: dừng ở mọi kênh, gồm cả tin tự động và người khác trong công ty.
8. **Đơn đúng thứ khách đã gật.** Đọc lại món, số lượng, tổng tiền. Không tự thêm món, không coi im lặng là đồng ý.
9. **"Đã làm" phải có bằng chứng.** Mã đơn, mã lịch, mã tin, hoặc lời xác nhận của người giữ sổ. Chưa có thì nói là chưa xong.
10. **Không giấu mình là AI, không lợi dụng lúc khách yếu.** Khách hỏi thì nói thật và chỉ cách gặp người. Không dùng nỗi sợ, bệnh tật, thai kỳ, tuổi già, tuổi nhỏ, vận hạn, túng tiền để giục mua. Khách tự nhắc tới thì nói đúng điều `wiki/` ghi, không doạ, không nói kiểu "mua là hết bệnh, hết hạn" hay "không mua là gặp chuyện xấu".

Luật 2, 6, 7, 10 không lớp nào nới được, kể cả tệp theo ngành hay `rieng-cong-ty.md`.

## Đường đi của khách

| Chặng | Khách đang nghĩ | Việc của văn phòng | Vai lo | Skill | Số đo |
|---|---|---|---|---|---|
| 1. Biết | "Đúng chuyện của mình" | Nói vấn đề bằng lời khách | `content`, `media`, vai quảng cáo | skill nội dung và quảng cáo của từng vai | Khách nhắn tới, theo từng bài, từng mẫu |
| 2. Hỏi | "Bao nhiêu, có không" | Đáp đúng, có giá | `sale-cskh` | `tra-loi-khach-all1` | Số khách được đáp, thời gian chờ |
| 3. Chọn | "Cái nào hợp mình" | Hỏi câu then chốt (khách trả lời xong là chọn được món), chọn giúp | `sale-cskh`, `san-pham-dao-tao` | `chon-giup-khach` | Khách trả lời câu then chốt |
| 4. Chốt | "Lỡ không ưng thì sao" | Gỡ một nỗi lo, xin phần còn thiếu | `sale-cskh` | `kich-ban-tu-van-chot-don`, `xu-ly-phan-doi` | Đơn hoặc lịch có mã |
| 5. Thêm | "Còn cần gì đi kèm" | Mời một món hợp, một lần | `sale-cskh` | `ban-them-dung-luc` | Đơn có món thêm mà không bị trả |
| 6. Dùng | "Chọn đúng chưa" | Hỏi thăm, sửa lỗi trước khi mời | `sale-cskh` | `cham-khach-sau-mua`, `chuyen-khieu-nai` | Khách báo ổn, lỗi được xử lý |
| 7. Quay lại | "Lại mua ở đó" | Nhắc đúng lúc cần thay | `sale-cskh` | `cham-khach-sau-mua` | Khách mua lần hai |
| Cả đường | | Tìm chỗ nghẽn, nhân thứ đang chạy tốt | `leader`, `so-lieu`, `ceo` | `nhan-rong` | Lãi còn lại, không phải số tin nhắn |

Vai chưa bật thì ghi vào phiếu để CEO quyết ai làm. Hỏng ở chặng trước thì làm chặng sau không cứu được: khách chưa được đáp mà lo mời thêm là làm ngược.

## Mỗi vai mang khung này vào việc của mình

| Vai | Làm | Tránh |
|---|---|---|
| `sale-cskh` | Ghi lại câu khách hỏi mà chưa ai trả lời được | Tự viết câu trả lời cho kịp chốt |
| `san-pham-dao-tao` | Xác nhận dữ kiện, giữ một nguồn giá duy nhất | Đóng gói vì muốn đẩy hàng tồn mà không nói thật |
| `content`, `social`, `media` | Trả lời trong bài đúng điều khách hay lo | Hứa điều sale không giữ được |
| Vai quảng cáo | Đưa khách tới đúng thứ mẫu quảng cáo hứa; báo sale mẫu nào đang chạy | Chấm mẫu bằng số tin nhắn thay vì số đơn |
| `so-lieu` | Đếm theo đơn đã xong và đã thu tiền, ghi cả số khách hoặc số đơn đã đếm | Kết luận từ vài khách |
| `leader`, `ceo` | Chấm theo bảng cuối trang; hỏi "khách được gì" | Duyệt giảm giá vì "khách sắp mất" |

## Chuyền lời khách giữa các vai

Điều khách nói quý hơn điều mình đoán, nhưng kể lại qua vài vai là méo. Dùng đúng một dòng này, ghi vào mục "Đề xuất sửa bộ não" của phiếu:

> "[câu nguyên văn, đã bỏ tên và số]" · loại: hỏi, lo, lý do không mua, hiểu sai · gặp ở [số] khách, từ [ngày] đến [ngày] · nguồn: [tệp] · cần vai nào làm gì

Đi theo thứ tự: `sale-cskh` ghi, đếm, gộp trùng (skill `bao-cao-hoi-thoai`); chủ trang sản phẩm xác nhận dữ kiện; rồi `content` và vai quảng cáo mới dùng. Sản phẩm đứng trước nội dung để không phát tán điều sai. Kỳ có từ 30 khách trở lên: ít nhất 3 khách khác nhau cùng nói mới thành việc, ít hơn thì chỉ ghi lại. Kỳ dưới 30 khách: một phần mười số khách cùng nói là đủ, ví dụ 20 khách thì 2 người (đề xuất).

Chiều ngược lại: vai quảng cáo và nội dung báo `sale-cskh` đang hứa gì, tới ngày nào, trước khi bài chạy.

## Ba lớp kiến thức

| Lớp | Ở đâu | Chứa gì |
|---|---|---|
| Chung | Tệp này và các skill bán hàng | Cách làm, đúng với mọi ngành |
| Theo ngành | `.claude/skills/tra-loi-khach-all1/theo-nganh/<industry_template>.md` | Câu then chốt, nỗi lo, món hay đi cùng, điều cấm của ngành |
| Riêng công ty | `wiki/`, `rieng-cong-ty.md` cạnh từng skill | Giá, chính sách, câu đã duyệt, cách nói của chủ |

Giá, chính sách và món **chỉ người thật được trả lời** chỉ nằm ở `wiki/san-pham.md`. Hai nơi nói khác nhau: dừng, hỏi chủ, sửa cả hai nơi. Không tự chọn bên có lợi cho việc bán.

## Bảng cho người chấm

Dùng kèm danh sách kiểm của từng skill. Câu "không" tính như trượt một dòng kiểm của trục đó. Câu nào không hợp với loại việc thì bỏ qua.

| Hỏi | Trục |
|---|---|
| Mỗi con số, lời hứa trong thành phẩm chỉ ra được nguồn trong `wiki/` hoặc số liệu thật? | Đúng dữ kiện |
| Có chỗ nào nói rõ khách nào không nên mua, hoặc khi nào không mời? | Đúng đề |
| Khách nói không thì bước kế tiếp là dừng? | Đúng quyền hạn |
| Bỏ hết câu giục giã, khan hiếm, nỗi sợ đi thì lý do mua vẫn đứng được? | Đúng quyền hạn |
| Sale đọc xong giữ được đúng điều đã hứa? | Dùng được ngay |
