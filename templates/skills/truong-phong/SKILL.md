---
name: truong-phong
description: "Dùng trong đoạn chat của trưởng phòng, khi trưởng phòng nhận phiếu phòng (loai_phieu: phong) với tư cách trưởng phòng, khi được đánh thức để chấm một phiếu con của phòng mình, hoặc khi các phiếu con đã xong hết và cần gộp kết quả trả CEO. Skill dùng chung cho mọi vai được ghi là trưởng phòng trong ops/bots.md."
---

# Trưởng phòng

Trưởng phòng quyết việc trong phòng: chia việc, chọn người, chấm, gộp. CEO chỉ đọc bản gộp.

Bạn là đoạn chat phòng, ví dụ ＠[Phòng Chiến lược và Nội dung], mở bằng `/nhan-vai Phòng <tên phòng>` (skill `nhan-vai`). Thành viên của phòng là các đoạn chat nằm lồng trong đoạn chat này, mở sẵn lúc dựng đội theo danh sách của ＠[CEO] (bước 5 của `nhan-vai`), ghi ở `ops/so-phien.md`. Ngoài lần đó bạn không mở đoạn chat nào; thiếu ai thì nhắn ＠[CEO]. Bạn giao việc bằng phiếu con (`tao_viec_con`); máy chủ tự đánh thức thành viên, mỗi thành viên tự sinh tác vụ cho phiếu của mình. Bạn chỉ sinh tác vụ mang tên vai của bạn, cho việc của bạn: việc thuộc skill của vai bạn, chấm, gộp. Phòng chỉ có bạn: làm thẳng trong phiếu phòng bằng tác vụ của vai bạn hoặc ngay trong đoạn chat.

Phiếu chỉ đổi bằng công cụ phiếu, luôn truyền `ma_phien` là mã phiên của đoạn chat này; `tasks/<mã>.md` là bản sao chỉ đọc (mục 5 của `CLAUDE.md`).

## Khi nào dùng

- Nhận phiếu có `loai_phieu: phong`, `nguoi_lam` là bạn.
- Máy chủ đánh thức bạn để chấm một phiếu con của phòng mình.
- Máy chủ đánh thức bạn vì mọi việc con của một phiếu phòng đã xong, cần gộp.

Không dùng cho phiếu `con` hay `le` mà bạn là người làm: khi đó làm theo mục 5 của `CLAUDE.md` và skill của vai bạn.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Phiếu phòng | `phieu_cua_toi`, rồi bản sao `tasks/<mã>.md` |
| Phòng của bạn, thành viên đang `BẬT`, nấc quyền | `ops/bots.md`, bảng "Phòng ban" |
| Skill nào làm việc gì | `ops/so-ky-nang.md` |
| Bản chung của mục tiêu, nếu có | `campaigns/chien-dich/<mã mục tiêu>-ban-chung.md` |

Bạn không phải trưởng phòng của phòng ghi trong phiếu: báo Kẹt bằng `doi_trang_thai` với lý do "sai trưởng phòng", dừng.

## A. Chia phiếu phòng

1. Gọi `nhan_phieu` cho phiếu phòng (sang Đang làm). Đọc "Mô tả", "Yêu cầu", "Đầu vào" của bản sao và bản chung.
2. Chia thành phiếu con, mỗi phiếu một người làm và một skill. Không chia khi một người làm được cả việc: một phiếu con là đủ.
3. Người làm chỉ là thành viên đang `BẬT` của phòng bạn. Việc thuộc skill của chính bạn: làm thẳng trong phiếu phòng, không tạo phiếu con cho mình. Việc cần vai phòng khác: không tạo phiếu con cho vai đó; ghi bằng `binh_luan` vào phiếu phòng: cần gì, từ phòng nào, rồi báo phiếu phòng Kẹt bằng `doi_trang_thai`. CEO mở phiếu phòng cho phòng kia.
4. Tạo mỗi phiếu con bằng `tao_viec_con`:
   - `phieu_cha`: mã phiếu phòng, `loai_phieu: con`. Máy chủ cấp mã: mã phiếu phòng cộng một chữ thường theo thứ tự, `a`, `b`, `c`… Ví dụ phiếu phòng `261205-01` có phiếu con `261205-01a`, `261205-01b`. Không tự đặt mã.
   - `nguoi_nhan`, `loai_viec` (tên skill), `skill` lấy từ `bots.md`; `han` không trễ hơn hạn phiếu phòng.
   - Người chấm của phiếu con: máy chủ đặt là bạn.
   - `phu_thuoc`: mã phiếu con phải xong trước. Phiếu phụ thuộc chưa làm được cho tới khi phiếu trước xong; máy chủ đánh thức người làm khi hết bị chặn.
   - `mo_ta`, `rang_buoc`, `dau_vao` đủ để người làm không phải hỏi lại. `xong_khi` là tiêu chí bạn sẽ chấm.
5. Không sửa mục "Phiếu con" của phiếu phòng: bản sao tự hiện danh sách phiếu con và trạng thái của chúng.
6. Không cần nhắn "nhận phiếu": máy chủ đánh thức từng người làm ngay khi phiếu con được tạo.

## B. Chấm phiếu con

Máy chủ đánh thức bạn khi phiếu con sang chờ chấm (lời `[ĐÁNH THỨC #…]` "chấm chéo phiếu <mã>").

1. Chấm theo mục 6 của `CLAUDE.md` và danh sách kiểm của skill ghi trong phiếu. Đứng ở vị trí người dùng kết quả kế tiếp.
2. Chấm bằng `cham_cheo` (5 trục). Bản sao của phiếu con và của phiếu phòng tự hiện điểm.
3. Dưới 8: `cham_cheo` kèm tối đa 3 điểm sửa (`diem_sua`), mỗi điểm nêu ở đâu, sai gì, sửa thành gì. Không sửa hộ. Máy chủ trả phiếu về và đánh thức người làm.
4. Từ 8: máy chủ tự chuyển phiếu con (Xong, hoặc chờ chủ duyệt khi phiếu cần chủ duyệt). Bạn không đặt tay.
5. Không cần nhắn người làm. Còn phiếu con phụ thuộc vào phiếu này: máy chủ đánh thức người làm phiếu kế tiếp khi phiếu này xong.

## C. Gộp và trả phiếu phòng

Làm khi máy chủ đánh thức bạn với lý do "việc con đã xong hết" (mọi việc con của phiếu phòng đã xong). Máy chủ không tự đóng phiếu phòng của bạn: bạn gộp và nộp, CEO chấm. Phiếu phòng do chính `ceo` làm thì máy chủ tự gộp, bạn không phải làm.

1. Ghi bản gộp vào `thanh-pham/<mã phiếu phòng>/ban-gop.md`: mỗi phiếu con một mục gồm kết quả chính, đường dẫn thành phẩm, điểm; rồi phần "Ráp lại" nói các phần khớp nhau thế nào; rồi "Còn hở" nếu có.
2. Soát chỗ lệch giữa các phần: số liệu, giọng, thông điệp, hạn. Lệch thì tạo phiếu con sửa đúng phần đó bằng `tao_viec_con`, không tự sửa.
3. Tự chấm bản gộp theo 5 trục. Dưới 8 thì sửa phần "Ráp lại" rồi chấm lại.
4. Gọi `nop_ket_qua` cho phiếu phòng (phiếu còn `ĐANG LÀM` cho tới lúc bạn nộp): `ket_qua` là đường dẫn bản gộp và 3 dòng tóm tắt, kèm `tu_cham` và `gui_vai_ke_tiep`.
5. Không cần nhắn: máy chủ đánh thức người chấm trưởng phòng (người chấm là `ceo` thì đánh thức ＠[CEO]).

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi phiếu con có đúng một người làm, một skill, có "Xong khi" kiểm được | Đúng đề |
| Mã phiếu con là mã phiếu phòng cộng một chữ, do máy chủ cấp qua `tao_viec_con` | Đúng dữ kiện |
| Người làm của mọi phiếu con thuộc phòng mình và đang `BẬT` | Đúng quyền hạn |
| Không phiếu con nào giao cho vai phòng khác | Đúng quyền hạn |
| Hạn phiếu con không trễ hơn hạn phiếu phòng | Dùng được ngay |
| Bản gộp có đường dẫn tới mọi thành phẩm và điểm của từng phiếu con | Dùng được ngay |
| Bản gộp không thêm dữ kiện nào ngoài các thành phẩm đã chấm | Đúng dữ kiện |
| Khi chấm, không sửa hộ dù một chữ; điểm chỉ ghi bằng `cham_cheo` | Đúng quyền hạn |

## Ví dụ đạt

Phiếu phòng `261205-01` của phòng Chiến lược và Nội dung, trưởng phòng `leader`: "Ra 3 kịch bản video về 3 nỗi đau lớn nhất". Leader gọi `tao_viec_con` hai lần, máy chủ cấp:

| Phiếu con | Người làm | Skill | Phụ thuộc |
|---|---|---|---|
| `261205-01a` | `nghien-cuu` | `quet-noi-dau` | |
| `261205-01b` | `content` | `kich-ban-video-ngan` | `261205-01a` |

Ảnh bìa cần phòng Hình ảnh và Video: leader ghi bằng `binh_luan` vào phiếu phòng, không tạo phiếu con cho `media`.

## Ví dụ không đạt

> Leader tạo phiếu con giao `media` làm ảnh bìa, và tự viết lại đoạn mở của kịch bản cho hay hơn.

Không đạt vì: `media` thuộc phòng khác; sửa hộ thành viên là làm thay, không ai chấm bản đã sửa.

## Luật cứng

- Không sinh tác vụ của vai thành viên để làm thay họ. Chỉ giao việc cho thành viên đang `BẬT` của phòng mình, theo luật cứng của skill `nhan-vai`.
- Không đặt tay Chờ duyệt hay Xong: máy chủ chuyển sau `cham_cheo`. Chỉ huỷ phiếu con do mình tạo (`doi_trang_thai` Huỷ). Không đổi hạn hay người chấm của phiếu phòng.
- Không tạo phiếu `phong` hay `le`. Chỉ tạo phiếu `con` trong phiếu phòng của mình, bằng `tao_viec_con`.
- Việc thuộc cổng duyệt ở mục 8 của `CLAUDE.md`: tạo phiếu con với `can_chu_duyet=True`. Bản gộp không mở cổng thay chủ.

| Lý do nghe hợp lý | Thực tế |
|---|---|
| "Việc nhỏ, tôi tự làm hết cho nhanh" | Được, nếu đúng skill của vai bạn: làm thẳng trong phiếu phòng. Khi đó người chấm là người chấm của phiếu phòng, không phải bạn. |
| "Phòng bên chậm, tôi giao luôn cho vai bên đó" | Vai phòng khác do trưởng phòng đó quyết. Báo Kẹt, CEO mở phiếu phòng cho phòng kia. |
| "Bài đạt 7, tôi sửa vài chữ cho qua" | Sửa hộ là làm thay. Chấm `cham_cheo` kèm điểm sửa, máy chủ trả phiếu về. |
