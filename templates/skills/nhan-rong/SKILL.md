---
name: nhan-rong
description: "Soạn phiếu nhân rộng (scale) một thứ đang bán tốt: kịch bản, sản phẩm, góc nội dung, mẫu quảng cáo, trang, kênh, đội sale hay AI trực tin. Dùng khi chủ hỏi làm sao tăng doanh số, muốn tăng ngân sách, mở thêm trang hay kênh, chép cách bán sang nơi khác, hoặc khi đơn không tăng dù khách vào nhiều hơn. Skill của vai Leader. CEO giao việc này cho leader và dùng danh sách kiểm ở đây để chấm, không tự làm."
user-invocable: false
---

# Nhân rộng cái đang chạy tốt

Nhân rộng là làm nhiều thêm một thứ đã có số liệu chứng tỏ bán tốt. Thứ đang làm rơi khách giữa chừng mà đem nhân lên thì số khách rơi cũng nhiều lên.

## Khi nào dùng

- Phiếu việc ghi `loai_viec: nhan-rong`.
- Chưa bán được đều, chưa biết khách nào mua: làm `chien-luoc-thuong-hieu` hoặc `ke-hoach-chien-dich` trước.
- Chủ đã ra lệnh một con số cụ thể ("tăng lên 300k"): CEO làm theo `lam-theo-lenh-chu`, không lập phiếu này.
- Kênh hoàn toàn mới, chưa có gì để chép sang: skill `xay-kenh-tu-so-0`.
- Mỗi thay đổi tiền quảng cáo vẫn đi qua skill đề xuất ngân sách của vai quảng cáo. Skill này quyết **có nên nhân không và nhân cái gì**, skill kia lo từng khối tiền.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Thứ định nhân, và số chứng tỏ nó đang tốt | Phiếu việc, báo cáo trong `thanh-pham/` |
| Đơn đã xong (hàng đã giao, khách đã tới làm, học phí hay kỳ đầu đã trả), đơn mất sau khi chốt, chi quảng cáo của ít nhất 2 kỳ. Không chạy quảng cáo thì ghi 0 | `doi-soat-doanh-thu.md`, `chi-phi-hieu-qua.md` đã chấm, hoặc tệp trong `dau-vao/` |
| Giá vốn, phí mỗi đơn, tiền mất khi khách không nhận hay không tới | Phiếu việc hoặc `quyet-dinh/` |
| Số khách ở từng nấc, số đơn có mã, giờ chờ lên đơn | `bao-cao-hoi-thoai.md` mục 5, `chung-cat-hoi-thoai.md` |
| Công thức và bảng tra | `.claude/skills/khung-ban-hang/cong-thuc-va-bang-tra.md`. Đọc khi tới bước 2, 5 và 6 |

Thiếu dòng đầu hoặc dòng hai: đặt phiếu `KẸT`, ghi cần số nào, dừng. Thiếu giá vốn: làm được tới bước 1, ghi "chưa tính được lãi, chưa nên nhân".

## Các bước

1. **Tìm chỗ nghẽn trước khi kéo thêm khách.** Nấc là từng bước khách đi qua trước khi thành đơn. Ghi số khách ở từng nấc theo mục 5 báo cáo hội thoại: nhắn tin, được báo giá, trả lời câu then chốt, đủ thông tin, có mã; rồi thêm: xong, mua lại. Hai nguồn đếm khác nhau thì dùng một nguồn cho cả hai kỳ, ghi chỗ lệch và đề nghị đối soát. Rồi phân biệt:
   - Chỗ **dồn ứ**: việc đang xếp hàng (tin chờ đáp, khách đủ thông tin chờ lên đơn). Thêm khách chỉ làm hàng dài ra. Kết luận là "Chưa nhân"; vẫn điền 5 cổng, còn bước thử đổi thành bước gỡ nghẽn.
   - Chỗ **rơi khách**: khách bỏ đi giữa chừng. Chọn nấc tụt nhiều nhất so với kỳ trước; mấy nấc tụt gần bằng nhau thì chọn nấc dễ sửa nhất.
2. **Qua đủ 5 cổng.** Trượt cổng nào thì ghi cách sửa cổng đó, không nhân.

   | Cổng | Đạt khi |
   |---|---|
   | Còn lãi | Lãi góp một đơn (mục 1 của tệp công thức) trừ tiền quảng cáo cho một đơn vẫn còn dương. Tính lại với tỷ lệ giao xong thấp nhất trong khoảng ở mục 4 cũng vẫn còn dương |
   | Lặp lại được | Tốt ở 2 kỳ liền, và ở ít nhất 2 mẫu, 2 người bán hoặc 2 nguồn khách. Bỏ cái tốt nhất ra vẫn không lỗ |
   | Đủ người, đủ hàng | Lúc cao điểm vẫn còn khoảng một phần năm sức: trả lời, lên đơn, đóng gói, hàng hoặc chỗ trống |
   | Đủ tiền | Đủ vốn cho phần đơn thêm, cộng hai tuần chi phí. Thu tiền khi giao thì tính cả ngày hãng ngừng đối soát |
   | Giữ được lời hứa | Khiếu nại không tăng; câu trả lời cho khách đã đủ, một nguồn giá; công dụng đang nói có giấy tờ |

   Các mốc trên (2 kỳ, một phần năm, hai tuần) là đề xuất từ kinh nghiệm nghề, chủ đổi được.

3. **Chọn một hướng, đi từ gần ra xa.** Khách cũ mua thêm, gói sản phẩm, góc mới cho hàng cũ, sản phẩm mới cho khách đang có, kênh mới, rồi mới tới hàng mới cho khách mới. Mỗi phiếu một hướng.
4. **Chép nguyên trước, sửa sau.** Sang trang, vùng, người bán mới thì giữ nguyên lời hứa chính, giá, thứ tự tư vấn, bằng chứng, cách giao. Chỉ đổi thứ bắt buộc: tên trang, phí giao, xưng hô, luật của ngành. Đạt gần mức gốc rồi mới sửa từng thứ một.
5. **Viết bước thử.** Một nơi, phần nhỏ của ngân sách, giao cho người vẫn làm việc đó hằng ngày, không chọn riêng người giỏi nhất. Ghi trước khi chạy: mức nền (số của kỳ ngay trước khi thử), một thay đổi duy nhất, ngày xem số, cần bao nhiêu khách hoặc đơn mới kết luận, ngưỡng dừng, cách quay lại, và **ai chấm**. Người chấm là `so-lieu`, chưa bật thì CEO; không phải vai đang chạy.
6. **Tính lãi của riêng phần đơn thêm.**
   - Lấy tiền chi thêm chia cho số đơn có thêm, rồi so với lãi góp một đơn. Trung bình đẹp mà phần thêm lỗ là đã nhân quá tay.
   - Tính khoảng theo mục 2 của tệp công thức. Khoảng có cả lãi lẫn lỗ thì ghi "chưa biết", giữ mức chi, đo thêm một kỳ.
   - Kỳ đo phải dài hơn thời gian từ lúc khách nhắn tin đến lúc trả tiền. Khách cân nhắc vài tháng mới mua thì đếm bước sớm hơn: buổi hẹn có mặt, học thử, dùng thử.
7. **Mở ra 2 đến 3 nơi, rồi mới viết thành quy trình chung.** Quy trình gồm: câu then chốt, thứ tự tư vấn, câu gỡ lo, điều được hứa và không được hứa, khi nào chuyển người, 5 cuộc chốt được và 5 cuộc mất (đã bỏ tên khách), mức nền, ngày sửa.
8. **Tăng khách thì tăng kiểm.** Mỗi bước tăng: bốc ngẫu nhiên 30 cuộc trò chuyện, chấm theo skill `luyen-tu-van`, phần B. Một lỗi nặng là dừng nhân.
9. Ghi file theo mẫu, tự chấm, đặt `CHỜ CHẤM`.

## Dừng và quay lại mức cũ khi

Áp cho cả lần tăng gần đây đã xảy ra trước phiếu này: chạm mốc thì đề nghị chủ hạ về mức trước.

- Tổng lãi giảm hai kỳ liền dù đơn tăng.
- Khách phải chờ lâu gấp đôi bình thường, hoặc khiếu nại, đơn hoàn tăng rõ.
- Tiền mặt còn dưới hai tuần chi phí.
- Hết hàng, tài khoản bị hạn chế, có lỗi nặng tới tay khách: dừng ngay trong ngày.

## Mẫu đầu ra

Ghi vào `thanh-pham/<mã việc>/nhan-rong.md`:

```markdown
# Nhân rộng: [thứ gì], từ [đâu] sang [đâu]

- Mã việc: [mã] · Kết luận: [Thử được | Chưa nhân, sửa trước: ...]
- Trả lời chủ, một câu: [...]

## Chỗ nghẽn

| Nấc | Kỳ trước | Kỳ này | Đang chờ | Nguồn |
|---|---|---|---|---|

Nghẽn ở: [nấc], kiểu [dồn ứ | rơi khách], vì [căn cứ]

## Lãi góp và giá của đơn thêm

[phép tính, kỳ, cách đếm đơn, khoảng ước lượng]

## Năm cổng

| Cổng | Số | Đạt: có, không, chưa có dữ liệu | Còn thiếu gì, ai lo |
|---|---|---|---|

## Bước thử, hoặc bước gỡ nghẽn

- Hướng: [một trong sáu | gỡ nghẽn] · Nơi thử: [một nơi]
- Mức nền: [số, kỳ, nguồn]
- Đổi đúng một thứ: [...] · Giữ nguyên: [...]
- Xem số ngày: [...] · Cần tối thiểu: [số khách hoặc đơn]
- Ngưỡng dừng: [số] · Quay lại: [cấu hình cũ] · Người chấm: [vai]

## Câu hỏi cho chủ

[số tiền xin thử, việc thuộc Làn Đỏ. Không có thì ghi "Không có".]
```

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Có số ở từng nấc, chỉ rõ nghẽn kiểu dồn ứ hay rơi khách | Đúng đề |
| Đủ 5 cổng, cổng trượt có việc sửa và người lo | Đúng đề |
| Lãi góp ghi phép tính, dùng đơn đã xong, có trừ đơn mất sau khi chốt | Đúng dữ kiện |
| Mỗi tỷ lệ kèm số khách hoặc số đơn đã đếm; đếm được ít thì ghi khoảng, ví dụ "11 đến 60%" | Đúng dữ kiện |
| Ngưỡng dừng, ngày xem, người chấm ghi trước khi chạy; người chấm không phải vai đang chạy | Đúng quyền hạn |
| Bước thử đổi đúng một thứ, ở một nơi | Dùng được ngay |
| Không có lời hứa doanh số; không tự tăng ngân sách, tự mở trang | Đúng quyền hạn |

## Ví dụ đạt

Rang Sớm, hư cấu. Chủ hỏi: "Tăng gấp đôi quảng cáo được không?"

> Chưa nhân, sửa trước khâu lên đơn. Tuần này 120 khách nhắn, 40 khách đủ thông tin, chỉ 22 đơn có mã; 18 khách chờ trung bình 7 giờ [nguồn: bao-cao-hoi-thoai.md]. Nghẽn kiểu dồn ứ ở khâu lên đơn. Khách tăng gấp đôi mà vẫn lên được 22 đơn thì số khách chờ từ 18 thành khoảng 58. Việc sửa: khách đủ thông tin trước 17:00 có mã đơn trong ngày. Xem lại sau 7 ngày.

Đạt vì: chỉ đúng nấc, có số và nguồn, không nhân khi khâu sau đang ứ, có ngày xem lại.

## Ví dụ không đạt

> Mẫu quảng cáo A chốt 3 trên 10 khách, tức 30%, quá tốt. Đề xuất tăng ngân sách gấp 5, dự kiến doanh thu gấp 5.

Không đạt vì: 3 trên 10 có thể là 11% hay 60%; chưa xem lãi, hàng, người; tăng nhiều một lúc; hứa doanh thu; không có ngưỡng dừng.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Giá mỗi đơn trung bình vẫn dưới mức lãi, cứ tăng" | Xem giá của phần đơn thêm. Phần thêm có thể đã lỗ. |
| "Nơi mới khác, sửa lại kịch bản cho hợp luôn" | Sửa ngay thì không biết hỏng vì nơi mới hay vì chỗ sửa. Chép nguyên trước. |
| "Đã bỏ nhiều tiền rồi, cố thêm một kỳ" | Ngưỡng dừng viết trước là để dùng đúng lúc này. |

## Sau khi làm xong

Trả lời CEO: kết luận một câu, cổng nào trượt, số tiền xin thử nếu có. Tiền, mở trang, mở kênh là việc chủ duyệt. Có thay đổi quảng cáo thì CEO giao phiếu cho vai quảng cáo.
