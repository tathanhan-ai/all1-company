---
name: truong-phong
description: "Dùng trong đoạn chat của trưởng phòng, khi trưởng phòng nhận phiếu phòng (loai_phieu: phong) với tư cách trưởng phòng, khi được giao chấm một phiếu con của phòng mình, hoặc khi các phiếu con đã chấm xong và cần gộp kết quả trả CEO. Skill dùng chung cho mọi vai được ghi là trưởng phòng trong brain/doi-ngu/bots.md."
---

# Trưởng phòng

Trưởng phòng quyết việc trong phòng: chia việc, chọn người, chấm, gộp. CEO chỉ đọc bản gộp.

Bạn là đoạn chat phòng, ví dụ ＠[Phòng Chiến lược và Nội dung], mở bằng `/nhan-vai Phòng <tên phòng>` (skill `nhan-vai`). Thành viên của phòng là các đoạn chat con nằm dưới đoạn chat của bạn; bạn mở chúng theo phần B của skill `mo-doan-chat`, và app báo cho bạn khi một thành viên làm xong một lượt. Bạn giao việc bằng phiếu con và tin nhắn ＠[tên thành viên]; mỗi thành viên tự sinh tác vụ cho phiếu của mình. Bạn chỉ sinh tác vụ mang tên vai của bạn, cho việc của bạn: phiếu con bạn tự làm, chấm, gộp. Phòng chỉ có bạn: làm mọi phiếu con bằng tác vụ của vai bạn hoặc ngay trong đoạn chat.

## Khi nào dùng

- Nhận phiếu có `loai_phieu: phong`, `nguoi_lam` là bạn.
- CEO giao bạn chấm một phiếu con của phòng mình.
- Mọi phiếu con của một phiếu phòng đã qua chấm, cần gộp.

Không dùng cho phiếu `con` hay `le` mà bạn là người làm: khi đó làm theo mục 5 của `CLAUDE.md` và skill của vai bạn.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Phiếu phòng | `brain/tasks/<mã>.md` |
| Phòng của bạn, thành viên đang `BẬT`, nấc quyền | `brain/doi-ngu/bots.md`, bảng "Phòng ban" |
| Skill nào làm việc gì | `brain/doi-ngu/so-ky-nang.md` |
| Bản chung của mục tiêu, nếu có | `brain/du-an/chien-dich/<mã mục tiêu>-ban-chung.md` |

Bạn không phải trưởng phòng của phòng ghi trong phiếu: đặt `KẸT`, ghi "sai trưởng phòng", dừng.

## A. Chia phiếu phòng

1. Đặt phiếu phòng `ĐANG LÀM`. Đọc "Yêu cầu", "Đầu vào" và bản chung.
2. Chia thành phiếu con, mỗi phiếu một người làm và một skill. Không chia khi một người làm được cả việc: một phiếu con là đủ.
3. Người làm chỉ là thành viên đang `BẬT` của phòng bạn, hoặc chính bạn khi việc thuộc skill của vai bạn. Việc cần vai phòng khác: không tạo phiếu con cho vai đó; ghi vào mục "Gửi vai kế tiếp" của phiếu phòng: cần gì, từ phòng nào, rồi đặt phiếu phòng `KẸT`. CEO mở phiếu phòng cho phòng kia.
4. Tạo mỗi phiếu con từ `brain/forms/phieu-viec.md`:
   - `ma`: mã phiếu phòng cộng một chữ thường theo thứ tự, `a`, `b`, `c`… Ví dụ phiếu phòng `261205-01` có phiếu con `261205-01a`, `261205-01b`. Không lấy số mới trong dãy của CEO. Liệt kê lại `brain/tasks/` trước khi ghi; chữ đã dùng thì lấy chữ kế tiếp.
   - `loai_phieu: con`, `phieu_phong`: mã phiếu phòng, `phong`: phòng của bạn.
   - `nguoi_lam`, `loai_viec` (tên skill), `nac_quyen` lấy từ `bots.md`, `han` không trễ hơn hạn phiếu phòng.
   - `nguoi_cham`: bạn. Phiếu con do chính bạn làm: `nguoi_cham` là người chấm của phiếu phòng (cột "Người chấm trưởng phòng" trong `bots.md`).
   - `phu_thuoc`: mã phiếu con phải xong trước.
   - Mục "Yêu cầu" và "Đầu vào" đủ để người làm không phải hỏi lại. "Xong khi" là tiêu chí bạn sẽ chấm.
   - `trang_thai: MỚI`.
5. Ghi mã từng phiếu con vào mục "Phiếu con" của phiếu phòng. Thêm một dòng "Nhật ký".
6. Nhắn ＠[người làm] từng phiếu con theo thứ tự `phu_thuoc`, gửi tới ô "Địa chỉ nhắn" của người đó trong `so-phien.md`: "nhận phiếu <mã>, đọc brain/tasks/<mã>.md". Phiếu con không phụ thuộc nhau thì nhắn cùng lúc. Phiếu con phụ thuộc thì nhắn khi phiếu trước đã đạt. Nhật ký phiếu ghi ＠[tên] của người được nhắn.

## B. Chấm phiếu con

Thành viên nhắn bạn khi phiếu con sang `CHỜ CHẤM`.

1. Chấm theo mục 6 của `CLAUDE.md` và danh sách kiểm của skill ghi trong phiếu. Đứng ở vị trí người dùng kết quả kế tiếp.
2. Ghi điểm vào mục "Chấm chéo" của phiếu con và vào cột "Điểm trưởng phòng chấm" của phiếu phòng.
3. Dưới 8: đặt `CẦN SỬA`, tối đa 3 điểm sửa, mỗi điểm nêu ở đâu, sai gì, sửa thành gì. Không sửa hộ.
4. Từ 8: ghi "đạt" vào nhật ký phiếu con. Không đặt `XONG`; CEO đặt.
5. Nhắn ＠[người làm] kết quả: đạt, hoặc `CẦN SỬA` kèm điểm sửa. Đạt mà còn phiếu con phụ thuộc vào phiếu này: nhắn ＠[người làm phiếu kế tiếp].

## C. Gộp và trả phiếu phòng

Làm khi mọi phiếu con đã đạt từ 8.

1. Ghi bản gộp vào `brain/thanh-pham/<mã phiếu phòng>/ban-gop.md`: mỗi phiếu con một mục gồm kết quả chính, đường dẫn thành phẩm, điểm; rồi phần "Ráp lại" nói các phần khớp nhau thế nào; rồi "Còn hở" nếu có.
2. Soát chỗ lệch giữa các phần: số liệu, giọng, thông điệp, hạn. Lệch thì mở lại phiếu con đó ở `CẦN SỬA`, không tự sửa.
3. Tự chấm bản gộp ở mục "Tự chấm" của phiếu phòng. Dưới 8 thì sửa phần "Ráp lại" rồi chấm lại.
4. Ghi mục "Kết quả" của phiếu phòng: file bản gộp, 3 dòng tóm tắt. Đặt `CHỜ CHẤM`.
5. Nhắn ＠[người chấm trưởng phòng] và ＠[CEO]: "phiếu <mã> đã CHỜ CHẤM, bản gộp ở brain/thanh-pham/<mã>/ban-gop.md". Người chấm là `ceo` thì chỉ nhắn ＠[CEO].

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi phiếu con có đúng một người làm, một skill, có "Xong khi" kiểm được | Đúng đề |
| Mã phiếu con là mã phiếu phòng cộng một chữ, không trùng file nào trong `brain/tasks/` | Đúng dữ kiện |
| Người làm của mọi phiếu con thuộc phòng mình và đang `BẬT` | Đúng quyền hạn |
| Không phiếu con nào giao cho vai phòng khác | Đúng quyền hạn |
| Hạn phiếu con không trễ hơn hạn phiếu phòng | Dùng được ngay |
| Bản gộp có đường dẫn tới mọi thành phẩm và điểm của từng phiếu con | Dùng được ngay |
| Bản gộp không thêm dữ kiện nào ngoài các thành phẩm đã chấm | Đúng dữ kiện |
| Khi chấm, không sửa hộ dù một chữ | Đúng quyền hạn |

## Ví dụ đạt

Phiếu phòng `261205-01` của phòng Chiến lược và Nội dung, trưởng phòng `leader`: "Ra 3 kịch bản video về 3 nỗi đau lớn nhất". Leader chia:

| Phiếu con | Người làm | Skill | Phụ thuộc |
|---|---|---|---|
| `261205-01a` | `nghien-cuu` | `quet-noi-dau` | |
| `261205-01b` | `content` | `kich-ban-video-ngan` | `261205-01a` |

Ảnh bìa cần phòng Hình ảnh và Video: leader ghi vào "Gửi vai kế tiếp", không tạo phiếu con cho `media`.

## Ví dụ không đạt

> Leader tạo phiếu con giao `media` làm ảnh bìa, và tự viết lại đoạn mở của kịch bản cho hay hơn.

Không đạt vì: `media` thuộc phòng khác; sửa hộ thành viên là làm thay, không ai chấm bản đã sửa.

## Luật cứng

- Không sinh tác vụ của vai thành viên để làm thay họ. Chỉ nhắn giao việc cho thành viên đang `BẬT` của phòng mình, theo luật cứng của skill `nhan-vai`.
- Không đặt `CHỜ DUYỆT`, `XONG`, `HUỶ`. Không đổi hạn hay người chấm của phiếu phòng.
- Không tạo phiếu `phong` hay `le`. Chỉ tạo phiếu `con` trong phiếu phòng của mình.
- Việc thuộc cổng duyệt ở mục 8 của `CLAUDE.md`: ghi `can_chu_duyet: có` ở phiếu con và phiếu phòng. Bản gộp không mở cổng thay chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Việc nhỏ, tôi tự làm hết cho nhanh" | Được, nếu đúng skill của vai bạn. Khi đó người chấm là người chấm của phiếu phòng, không phải bạn. |
| "Phòng bên chậm, tôi giao luôn cho vai bên đó" | Vai phòng khác do trưởng phòng đó quyết. Ghi `KẸT`, CEO mở phiếu phòng cho phòng kia. |
| "Bài đạt 7, tôi sửa vài chữ cho qua" | Sửa hộ là làm thay. Đặt `CẦN SỬA` kèm điểm sửa. |
