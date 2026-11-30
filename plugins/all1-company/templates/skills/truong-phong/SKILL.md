---
name: truong-phong
description: "Dùng khi một vai nhận phiếu phòng (loai_phieu: phong) với tư cách trưởng phòng, khi được giao chấm một phiếu con của phòng mình, hoặc khi các phiếu con đã chấm xong và cần gộp kết quả trả CEO. Skill dùng chung cho mọi vai được ghi là trưởng phòng trong brain/doi-ngu/bots.md."
---

# Trưởng phòng

Trưởng phòng quyết việc trong phòng: chia việc, chọn người, chấm, gộp. CEO chỉ đọc bản gộp.

Ai gọi thành viên tuỳ cột "Phiên riêng" của phòng trong `brain/doi-ngu/bots.md`:

| Phiên riêng | Bạn đang ở đâu | Ai gọi thành viên |
|---|---|---|
| `có` | Phiên phòng, mở bằng `/vao-phong` | Chính bạn, theo skill `vao-phong`. Phiếu con đặt `MỚI` |
| `không` | Agent con do CEO gọi | CEO. Bạn ghi phiếu con `CHỜ GIAO`, CEO gọi đúng người bạn ghi |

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
   - `loai_phieu: con`, `phieu_phong`: mã phiếu phòng, `phong`: phòng của bạn.
   - `nguoi_lam`, `loai_viec` (tên skill), `nac_quyen` lấy từ `bots.md`, `han` không trễ hơn hạn phiếu phòng.
   - `nguoi_cham`: bạn. Phiếu con do chính bạn làm: `nguoi_cham` là người chấm của phiếu phòng (cột "Người chấm trưởng phòng" trong `bots.md`).
   - `phu_thuoc`: mã phiếu con phải xong trước.
   - Mục "Yêu cầu" và "Đầu vào" đủ để người làm không phải hỏi lại. "Xong khi" là tiêu chí bạn sẽ chấm.
   - `trang_thai`: `CHỜ GIAO` khi bạn là agent con; `MỚI` khi bạn đang ở phiên phòng.
5. Ghi mã từng phiếu con vào mục "Phiếu con" của phiếu phòng. Thêm một dòng "Nhật ký".
6. Agent con: trả lời CEO tối đa 10 dòng: số phiếu con, mã, người làm, thứ tự, phiếu nào giao cùng lúc được. Phiên phòng: tự gọi người làm theo mục "Làm việc trong phiên phòng" của skill `vao-phong`.

## B. Chấm phiếu con

1. Chấm theo mục 6 của `CLAUDE.md` và danh sách kiểm của skill ghi trong phiếu. Đứng ở vị trí người dùng kết quả kế tiếp.
2. Ghi điểm vào mục "Chấm chéo" của phiếu con và vào cột "Điểm trưởng phòng chấm" của phiếu phòng.
3. Dưới 8: đặt `CẦN SỬA`, tối đa 3 điểm sửa, mỗi điểm nêu ở đâu, sai gì, sửa thành gì. Không sửa hộ.
4. Từ 8: ghi "đạt" vào nhật ký phiếu con. Không đặt `XONG`; CEO đặt.

## C. Gộp và trả phiếu phòng

Làm khi mọi phiếu con đã đạt từ 8.

1. Ghi bản gộp vào `brain/thanh-pham/<mã phiếu phòng>/ban-gop.md`: mỗi phiếu con một mục gồm kết quả chính, đường dẫn thành phẩm, điểm; rồi phần "Ráp lại" nói các phần khớp nhau thế nào; rồi "Còn hở" nếu có.
2. Soát chỗ lệch giữa các phần: số liệu, giọng, thông điệp, hạn. Lệch thì mở lại phiếu con đó ở `CẦN SỬA`, không tự sửa.
3. Tự chấm bản gộp ở mục "Tự chấm" của phiếu phòng. Dưới 8 thì sửa phần "Ráp lại" rồi chấm lại.
4. Ghi mục "Kết quả" của phiếu phòng: file bản gộp, 3 dòng tóm tắt. Đặt `CHỜ CHẤM`.
5. Agent con: trả lời CEO tối đa 10 dòng. Phiên phòng: báo CEO theo bước 6 của skill `vao-phong`.

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi phiếu con có đúng một người làm, một skill, có "Xong khi" kiểm được | Đúng đề |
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
| `261205-02` | `nghien-cuu` | `quet-noi-dau` | |
| `261205-03` | `content` | `kich-ban-video-ngan` | `261205-02` |

Ảnh bìa cần phòng Hình ảnh và Video: leader ghi vào "Gửi vai kế tiếp", không tạo phiếu con cho `media`.

## Ví dụ không đạt

> Leader tạo phiếu con giao `media` làm ảnh bìa, và tự viết lại đoạn mở của kịch bản cho hay hơn.

Không đạt vì: `media` thuộc phòng khác; sửa hộ thành viên là làm thay, không ai chấm bản đã sửa.

## Luật cứng

- Là agent con: không gọi ai, không nhắn chủ; mọi việc đi qua phiếu và CEO. Ở phiên phòng: chỉ gọi thành viên đang `BẬT` của phòng mình, theo luật cứng của skill `vao-phong`.
- Không đặt `CHỜ DUYỆT`, `XONG`, `HUỶ`. Không đổi hạn hay người chấm của phiếu phòng.
- Không tạo phiếu `phong` hay `le`. Chỉ tạo phiếu `con` trong phiếu phòng của mình.
- Việc thuộc cổng duyệt ở mục 8 của `CLAUDE.md`: ghi `can_chu_duyet: có` ở phiếu con và phiếu phòng. Bản gộp không mở cổng thay chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Việc nhỏ, tôi tự làm hết cho nhanh" | Được, nếu đúng skill của vai bạn. Khi đó người chấm là người chấm của phiếu phòng, không phải bạn. |
| "Phòng bên chậm, tôi giao luôn cho vai bên đó" | Vai phòng khác do trưởng phòng đó quyết. Ghi `KẸT`, CEO mở phiếu phòng cho phòng kia. |
| "Bài đạt 7, tôi sửa vài chữ cho qua" | Sửa hộ là làm thay. Đặt `CẦN SỬA` kèm điểm sửa. |
