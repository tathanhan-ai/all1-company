# Lượt rà mỗi giờ

`crm_pending_replies` bỏ qua khách đã có nhân viên nhận và khách đã được trả lời. Lượt này tìm người rơi ra ngoài: đã cho đủ thông tin mà chưa có đơn, đang chờ nhân viên, khiếu nại chưa ai nhận. Máy gọi mỗi giờ một lần, ban ngày.

## Các bước

1. Đọc mục "Việc còn dở của `sales`" trong `ops/STATE.md`: khách nào lượt trước đã hỏi chủ rồi thì lượt này không hỏi lại, trừ khi khách nhắn thêm điều mới.
2. Lấy đủ bốn danh sách. Chỉ xét hội thoại có tin trong 3 ngày gần nhất. Danh sách trả về đúng bằng limit nghĩa là còn nữa: ghi vào phần chưa kiểm.

   | Gọi | Ai ở trong đó |
   |---|---|
   | `crm_pending_replies` (limit 30) | Khách nhắn sau cùng, chưa có nhân viên nhận |
   | `crm_inbox_list` với `state="WAITING"` (limit 50) | Khách đang chờ nhân viên, thường chỉ mới nhận câu chờ |
   | `crm_inbox_list` với `state="OPEN"` (limit 50) | Khách nhân viên đang giữ |
   | `crm_inbox_list` với `state="AI"` (limit 50) | Khách AI đã đáp. Tin cuối của mình là lời cảm ơn, nhận thông tin, hẹn lên đơn hay hẹn báo lại thì phải mở ra: đã có đơn chưa, lời hẹn đã làm chưa |

3. Chọn tối đa 10 hội thoại để mở bằng `crm_inbox_read`, theo thứ tự:
   1. Báo đau, bỏng, hỏng nguy hiểm, đòi hoàn tiền, khiếu nại.
   2. Giờ khách hẹn hay cần sắp tới trong 2 giờ mà chưa ai chốt.
   3. Đã cho đủ thông tin để chốt mà `recentOrders` chưa có đơn cho lần này, chờ lâu nhất trước.
   4. Đã hỏi mà chưa ai trả lời.
   5. Tin lượt trước ghi "chưa rõ" đã tới hay chưa.
4. Làm theo bảng. Khách đã nói thôi hay đổi ý thì theo lời cuối đó, dù trước đó đã cho đủ thông tin. Kết luận từ tin nhắn và đơn, không theo nhãn, thẻ hay trạng thái hội thoại. Việc nào hỏi chủ thì gửi khách một câu chờ như `SKILL.md`, trừ khách nhân viên đang giữ và khách đã nhận câu chờ rồi.

   | Thấy | Làm |
   |---|---|
   | Đủ thông tin, chưa có đơn; chưa có nhân viên giữ, trả tiền khi nhận hàng, giá có sẵn, không thuộc các trường hợp "Chưa lên đơn" của `SKILL.md` | `crm_draft_order`, rồi một câu xác nhận cho khách |
   | Đủ thông tin, chưa có đơn; **nhân viên đang giữ** | Không tạo đơn, không nhắn khách: nhân viên có thể đã lên đơn ở chỗ khác. Hỏi chủ: khách đủ thông tin từ mấy giờ, nhân viên nói gì, đã lên đơn chưa |
   | Đủ thông tin, chưa có đơn; cần chuyển khoản, hoặc công ty lên đơn, xếp lịch ở phần mềm khác | Hỏi chủ: khách đủ thông tin từ mấy giờ, muốn gì, ai lên đơn |
   | Khiếu nại chưa có người thật trả lời | Chưa hỏi chủ thì hỏi ngay, ô tiêu đề ghi `Khiếu nại`, nêu khách đã chờ bao lâu. Đã hỏi rồi thì thôi, máy tự nhắc. Chuyện sức khoẻ mà khách mới chỉ nhận câu chờ thì khuyên thêm: có dấu hiệu nguy hiểm thì tới cơ sở y tế đang mở ngay |
   | Nhân viên đang giữ, khách nhắn sau tin cuối của nhân viên quá 30 phút | Không chen vào. Gom các khách này thành một câu hỏi chủ: "Để em trả lời giúp" hay "Để nhân viên" |
   | Khách hỏi câu thường, chưa ai trả lời, chưa có nhân viên giữ | Trả lời như `SKILL.md` |
   | Khách nói không mua, để sau, và chưa ai đáp lời đó | Cảm ơn một câu, không mời thêm |
   | Đã có lời đáp, đã xong | Bỏ qua |

5. Còn việc dở thì gọi `save_handoff(department="sales")` với `viec_mo`: mỗi khách một dòng, đủ việc gì, đã hỏi chủ chưa, mã hội thoại đầy đủ, hạn mấy giờ. Không ghi tên thật, số điện thoại.
6. Trả lời một dòng, đếm theo khách: "Đã rà [số] khách: [số] lên đơn, [số] hỏi chủ, [số] trả lời. Chưa kiểm: [số, vì sao]". Không có ai sót: "Đã rà, không sót khách."

## Không làm

- Không nhắc khách im lặng ở lượt này: việc đó theo `cham-khach-im-lang`.
- Không đóng, chuyển hay gắn nhãn hội thoại.
- Không ghi "đã rà hết" khi còn danh sách chưa mở.
