---
name: mo-doan-chat
description: "Dùng ngay khi đội nhân sự vừa được chủ duyệt hoặc thay đổi: lúc dựng xong văn phòng, sau khi bật thêm một vai, lập hay tách phòng, sau khi nâng cấp, hoặc khi đầu phiên CEO thấy vai đang BẬT chưa có đoạn chat. Tự tạo nhóm cho từng phòng trên thanh bên, mở đoạn chat có tên cho từng nhân sự, rồi xếp vào đúng nhóm."
---

# Mở đoạn chat cho đội

Nguyên tắc ở mục 2 của `CLAUDE.md`: mỗi phòng là một nhóm trên thanh bên, mỗi nhân sự là một đoạn chat có tên. Đội đã duyệt thì **đoạn chat phải tự mở**, chủ không phải mở tay từng cái. Skill này làm việc đó.

## Khi nào dùng

- `/all1-company:khoi-tao` vừa dựng xong văn phòng.
- `/all1-company:them-nhan-su` vừa bật một vai, lập phòng mới, tách phòng hay chuyển vai.
- `/all1-company:nang-cap` vừa nâng cấp xong.
- Đầu phiên CEO, `brain/doi-ngu/so-phien.md` thiếu đoạn chat `ĐANG DÙNG` của một vai đang `BẬT`.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Vai đang `BẬT`, cột "Đoạn chat", phòng | Bảng vai lõi và vai module của `brain/doi-ngu/bots.md` |
| Nhóm của từng phòng | Cột "Nhóm trên thanh bên" của bảng "Phòng ban" |
| Đoạn chat đã có | `brain/doi-ngu/so-phien.md`, dòng `ĐANG DÙNG` |
| Bộ não của từng vai | Cột "Bộ não" của `bots.md` |

## Công cụ cần có

Công cụ của app Claude Desktop. Phiên có thể phải tải chúng trước bằng công cụ tìm công cụ (ToolSearch):

| Việc | Công cụ của app |
|---|---|
| Xem nhóm đang có | `mcp__ccd_sidebar__list_groups` |
| Tạo nhóm | `mcp__ccd_sidebar__create_group` |
| Mở phiên mới | `mcp__ccd_session__start_session` |
| Tách phiên ra ngang hàng | `mcp__ccd_session_mgmt__detach_session` |
| Chuyển phiên vào nhóm | `mcp__ccd_sidebar__move_sessions` |
| Đặt bộ não cho phiên | `mcp__ccd_session_mgmt__set_session_model` |

Không có các công cụ đó (chạy bằng dòng lệnh, hoặc app chưa cho phép): làm mục "Làm tay" ở cuối.

## Các bước

1. **Lập danh sách cần mở.** Mỗi vai đang `BẬT`, trừ `ceo` nếu phiên đang chạy chính là đoạn chat CEO, mà chưa có dòng `ĐANG DÙNG` trong `so-phien.md`. Danh sách trống: báo chủ một dòng "Đội đã đủ đoạn chat" rồi dừng.
2. **Báo chủ một lần**, tối đa 5 dòng: sẽ tạo những nhóm nào, mở những đoạn chat nào, mỗi đoạn chat tốn lượt dùng riêng. Không hỏi lại từng cái; đội đã được chủ duyệt. Chủ nói dừng thì dừng.
3. **Tạo nhóm.** Xem nhóm đang có. Tạo nhóm `Điều hành` và nhóm `Phòng <tên phòng>` cho mỗi phòng còn thiếu, tên đúng cột "Nhóm trên thanh bên". Nhóm đã có thì dùng lại, không tạo trùng.
4. **Mở từng đoạn chat**, mỗi vai một lần gọi công cụ mở phiên mới:
   - `title`: đúng cột "Đoạn chat", ví dụ `Nghiên cứu`.
   - `initiation`: `user_asked`, vì chủ đã duyệt đội và luật công ty yêu cầu mở.
   - `context`: `fresh`. Không dùng worktree: đoạn chat phải mở trong chính thư mục công ty.
   - `prompt`: đúng một dòng `/nhan-vai <tên đoạn chat>`. Đoạn chat CEO thì `prompt` là `Đọc CLAUDE.md, cho chủ biết bạn là ai và việc tiếp theo.`
   - `background`: "Đoạn chat nhân sự của công ty AI trong thư mục này. Làm theo skill nhan-vai: đọc hồ sơ vai, ghi sổ phiên, nhận phiếu đang chờ. Không làm việc gì khác khi chưa có phiếu."
   Ghi lại mã phiên công cụ trả về.
5. **Tách ra ngang hàng.** Phiên mở bằng công cụ mở phiên nằm lồng dưới phiên đang chạy, tức là thành đoạn chat con; luật công ty cấm điều này. Gọi công cụ tách phiên cho từng phiên vừa mở, ngay sau khi mở. Chưa tách thì công cụ chuyển nhóm sẽ báo lỗi.
6. **Xếp vào nhóm.** Chuyển mỗi phiên vừa mở vào nhóm của phòng của vai; CEO vào `Điều hành`. App có thể hỏi chủ cho phép; chủ từ chối thì để nguyên và nhắc chủ kéo tay.
7. **Đặt bộ não**, nếu công cụ có: đặt mô hình cho từng phiên theo cột "Bộ não". App hỏi chủ khi mô hình đắt hơn; chủ từ chối thì để mặc định và ghi vào báo cáo.
8. **Kiểm.** Đợi mỗi đoạn chat chạy xong lượt đầu, đọc lại `so-phien.md`: mỗi vai vừa mở có một dòng `ĐANG DÙNG` kèm mã phiên. Thiếu dòng nào: ghi tên vai vào báo cáo, không mở lại lần hai.
9. **Báo chủ**, tối đa 6 dòng: các nhóm đã có, các đoạn chat đã mở theo dạng ＠[tên], đoạn chat nào chưa tách, chưa vào nhóm hay chưa đặt bộ não, và việc tiếp theo.

Đoạn chat đã tách thì phiên mở nó không còn được app báo khi đoạn chat đó làm xong. Vì vậy mọi báo việc đều đi bằng tin nhắn ＠[tên], theo bảng "Ai nhắn ai" của skill `nhan-vai`.

## Làm tay

Không có công cụ của app: đưa chủ đúng danh sách sau rồi dừng.

1. Tạo các nhóm trên thanh bên: `Điều hành`, `Phòng <tên phòng>` cho từng phòng.
2. Với mỗi vai trong danh sách: mở một phiên mới trong thư mục công ty, gõ dòng đầu `/nhan-vai <tên đoạn chat>`, rồi kéo phiên vào nhóm của phòng.
3. Chọn bộ não cho từng phiên theo cột "Bộ não".

## Luật cứng

- Chỉ mở đoạn chat cho vai đang `BẬT`. Không mở hai đoạn chat `ĐANG DÙNG` cho cùng một vai.
- Không mở phiên ở thư mục khác, không dùng worktree, không mở phiên trên đám mây.
- Không đổi tên, không xoá, không lưu trữ phiên đã có của chủ.
- Không dùng skill này để giao việc. Đoạn chat mở xong chỉ nhận vai; việc tới bằng phiếu và tin nhắn ＠[tên].

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi vai đang `BẬT` có đúng một đoạn chat `ĐANG DÙNG`, tên đúng cột "Đoạn chat" | Đúng đề |
| Mỗi đoạn chat đã tách ra ngang hàng, không lồng dưới phiên khác, và nằm trong đúng nhóm của phòng | Đúng đề |
| Không mở phiên cho vai `TẮT` hay `DỰ KIẾN`, không tạo nhóm trùng | Đúng quyền hạn |
| Báo cáo nêu rõ chỗ chưa làm được và việc chủ cần làm tay | Dùng được ngay |
