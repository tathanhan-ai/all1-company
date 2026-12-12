---
name: mo-doan-chat
description: "Dùng ngay khi đội nhân sự vừa được chủ duyệt hoặc thay đổi: lúc dựng xong văn phòng, sau khi bật thêm một vai, lập hay tách phòng, sau khi nâng cấp, khi đầu phiên CEO thấy phòng chưa có đoạn chat, hoặc khi một đoạn chat phòng vừa nhận vai và cần mở đoạn chat con cho thành viên. Mở sẵn một lần đoạn chat cho toàn bộ nhân sự trong bots.md, kể cả vai chưa bật; về sau cần ai thì gọi đúng đoạn chat đã mở."
---

# Mở đoạn chat cho đội

App chỉ cho mở đoạn chat mới khi chính chủ bấm. Nên lúc dựng văn phòng, **mở sẵn một lần đoạn chat cho toàn bộ nhân sự** trong `ops/bots.md`, kể cả vai đang `TẮT`. Về sau cần ai thì gọi đoạn chat đã mở sẵn của người đó, chủ không phải bấm lại.

```
<thư mục thương hiệu>                 mọi đoạn chat nằm ngay dưới thư mục
├─ CEO
├─ Phòng Chiến lược và Nội dung       trưởng phòng, vai BẬT: ĐANG DÙNG
├─ Nghiên cứu                         thành viên, vai BẬT: ĐANG DÙNG
├─ Content
├─ …
├─ Facebook Ads                       vai chưa bật: CHỜ GỌI, không nhận việc
└─ Web
```

Trên web lúc đầu chỉ hiện ＠[CEO]. Một nhân sự hiện ra khi được giao việc lần đầu, hoặc khi chủ bật vai đó trên web.

Không tạo nhóm tự đặt trên thanh bên: thư mục thương hiệu đã là gốc. Ai thuộc phòng nào ghi ở ô "Nằm dưới" của `so-phien.md`, và web vẽ cây theo ô đó.

Phần A chạy một lần ở đoạn chat CEO hoặc phiên dựng: mở sẵn cả đội. Phần B: gọi một đoạn chat đang `CHỜ GỌI` vào việc, hoặc mở bù một đoạn chat còn thiếu.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Phòng, trưởng phòng, thành viên đang `BẬT`, tên đoạn chat phòng | Bảng "Phòng ban" của `ops/bots.md` |
| Tên đoạn chat của từng vai, bộ não, `BẬT` hay `TẮT` | Cột "Đoạn chat", "Bộ não" (hoặc "Bộ não gợi ý"), "Trạng thái" của hai bảng vai trong `bots.md` |
| Đoạn chat đã có | `ops/so-phien.md`, dòng `ĐANG DÙNG` và dòng `CHỜ GỌI` |

## Công cụ cần có

Công cụ của app Claude Desktop. Phiên có thể phải tải chúng trước bằng công cụ tìm công cụ (ToolSearch):

| Việc | Công cụ của app |
|---|---|
| Mở phiên mới | `mcp__ccd_session__start_session` |
| Tách phiên ra khỏi phiên đã mở nó | `mcp__ccd_session_mgmt__detach_session` |
| Đặt bộ não cho phiên | `mcp__ccd_session_mgmt__set_session_model` |
| Xem cách thanh bên xếp phiên | `mcp__ccd_sidebar__list_sections`, `mcp__ccd_sidebar__set_view` |

Không có các công cụ đó (chạy bằng dòng lệnh, hoặc app chưa cho phép): làm mục "Làm tay" ở cuối.

Hook của công ty cho phép sẵn các công cụ này khi dùng trong đội: mở đoạn chat trong chính thư mục công ty với tên có trong `ops/bots.md` (CEO, cột "Đoạn chat của phòng", cột "Đoạn chat" của mọi vai); tách, đặt bộ não và nhắn tin tới đoạn chat có trong `so-phien.md` hoặc vừa mở. Chủ không phải bấm cho phép từng lần, nên đừng dừng hỏi chủ trước khi gọi. Ngoài phạm vi đó (thư mục khác, tên lạ, mở trùng một vai đang dùng) app sẽ hỏi chủ như thường. App vẫn hỏi chủ khi đặt bộ não đắt hơn bộ não của đoạn chat đang gọi.

## Phần A: mở sẵn cả đội (ở đoạn chat CEO hoặc phiên dựng)

1. **Lập danh sách, đủ ba nhóm, đúng thứ tự này:**
   - Phòng trong bảng "Phòng ban", trừ `Điều hành`: tên `Phòng <tên phòng>`.
   - Thành viên đang `BẬT` của các phòng: tên theo cột "Đoạn chat".
   - Vai còn lại (`TẮT`, `DỰ KIẾN`): tên theo cột "Đoạn chat".

   Bỏ ai đã có dòng `ĐANG DÙNG` hay `CHỜ GỌI` trong `so-phien.md`. Đang ở phiên dựng mà chưa có đoạn chat CEO: thêm CEO vào đầu danh sách. Danh sách trống: chuyển sang bước 6.
2. **Báo chủ một lần**, bằng một câu biểu mẫu (`AskUserQuestion`): sẽ mở sẵn mấy đoạn chat, ai vào việc ngay, ai ngồi chờ gọi, mỗi đoạn chat tốn một lượt dùng ngắn lúc mở; lựa chọn `Mở ngay` (Đề xuất), `Chỉ mở vai đang bật`, `Để sau`. Không hỏi lại từng cái; đội đã được chủ duyệt.
   **Bỏ câu hỏi này** khi chủ đã bấm Duyệt bản tổng kết phỏng vấn trên web (khối `web_duyet` của chủ đề `tong_ket`, skill `phong-van-web`): cú bấm đó đã đồng ý mở đội. Chủ không ngồi trước Claude Desktop nên câu biểu mẫu sẽ treo cả buổi.
   **App chỉ cho mở phiên mới trong lượt do chủ khởi động** (chủ gõ hoặc bấm nút). Lượt do web hay tin nhắn của đoạn chat khác đánh thức thì app từ chối: ở lượt đó không gọi công cụ mở phiên, mà báo web rồi kết thúc lượt bằng nút "Mở đội ngay" như skill `phong-van-web`. Lượt chủ bấm nút đó thì mở luôn, không hỏi lại, rồi báo danh sách đã mở qua `tra_loi_web`.
3. **Mở từng đoạn chat, hết danh sách trong cùng lượt này**, mỗi cái một lần gọi công cụ mở phiên mới. Không chờ đoạn chat vừa mở chạy xong, không để dành cho lượt sau: lượt sau chủ lại phải bấm.
   - `title`: đúng tên ở bước 1; CEO thì `CEO`.
   - `initiation`: `user_asked`, vì chủ đã duyệt đội và luật công ty yêu cầu mở.
   - `context`: `fresh`. Không dùng worktree: đoạn chat phải ở chính thư mục công ty.
   - `prompt`: đúng một dòng `/nhan-vai <tên đoạn chat>`. CEO thì `Đọc CLAUDE.md, cho chủ biết bạn là ai và việc tiếp theo.`
   - `background`: "Đoạn chat của công ty AI trong thư mục này. Làm theo skill nhan-vai: vai đang BẬT thì ghi sổ phiên (giữ nguyên mã local_ đã có sẵn) rồi nhận phiếu đang chờ; vai chưa BẬT thì chỉ ghi sổ CHỜ GỌI rồi dừng."
4. **Tách ra và ghi địa chỉ ngay.** Mở xong một phiên thì tách nó khỏi phiên hiện tại bằng công cụ tách phiên, để nó nằm ngay dưới thư mục thương hiệu, rồi ghi ngay một dòng vào bảng "Đoạn chat đang dùng" của `so-phien.md`: đoạn chat, nằm dưới (`thư mục thương hiệu` cho phòng; `Phòng <tên phòng>` cho thành viên; phòng gợi ý trong `bots.md` cho vai chưa bật), vai, địa chỉ nhắn là mã `local_…` công cụ mở phiên vừa trả về, bộ não, ngày mở, trạng thái `ĐANG DÙNG` cho vai `BẬT` và `CHỜ GỌI` cho vai chưa bật. Không đợi đoạn chat mới tự ghi. Ô mã phiên để đoạn chat mới tự điền. Phiên đã tách không còn báo về phiên mở nó; mọi báo việc đi bằng phiếu và tin nhắn ＠[tên].
5. **Đặt bộ não** ngay bằng `set_session_model` với mã `local_…` vừa nhận: `opus`, `sonnet` hoặc `haiku` theo cột bộ não của vai. App hỏi chủ khi mô hình đắt hơn. Không đặt được thì ghi vào báo cáo.
6. **Thanh bên xếp theo thư mục.** Xem cách thanh bên đang xếp. Phiên không thuộc nhóm tự đặt nào đang không xếp theo thư mục dự án: hỏi chủ một câu có muốn chuyển sang xếp theo thư mục không. Công ty từng có nhóm `Điều hành` hay `Phòng …` do bản cũ tạo: hỏi chủ một câu có muốn chuyển các đoạn chat ra khỏi nhóm đó không; chủ đồng ý thì chuyển, việc xoá nhóm để chủ tự làm.

App từ chối giữa chừng: dừng, ghi những cái còn thiếu vào báo cáo, kết thúc lượt bằng ô bước tiếp với câu hỏi "Mở nốt đoạn chat cho đội?", nút đầu `Mở đội ngay`, `blocked=true`. Chủ bấm thì làm lại từ bước 1: ai đã mở rồi tự rơi khỏi danh sách.

## Phần B: gọi đoạn chat đang chờ, hoặc mở bù

Chạy khi một vai vừa được bật, hoặc khi cần giao việc cho vai chưa có dòng `ĐANG DÙNG`.

1. **Vai phải đang `BẬT`.** Bật thêm vai là đổi đội hình, thuộc cổng duyệt: chủ bật trên web, hoặc duyệt theo skill `them-nhan-su`. Đoạn chat mở sẵn không có nghĩa là được giao việc.
2. **Có dòng `CHỜ GỌI`:** nhắn đúng một dòng `/nhan-vai <tên đoạn chat>` tới địa chỉ `local_…` của dòng đó, rồi đổi trạng thái sang `ĐANG DÙNG`; vai làm trưởng phòng thì đổi tên dòng thành `Phòng <tên phòng>` và nhắn theo tên đó. Nhắn được ở mọi lượt, không cần chủ bấm. Không mở đoạn chat mới.
3. **Không có dòng nào:** mở bù như bước 3 đến 5 của phần A. Lượt này không do chủ khởi động thì app từ chối: báo web, kết thúc lượt bằng nút `Mở đội ngay`.

Đoạn chat phòng không tự mở đoạn chat cho thành viên. Thiếu ai thì nhắn ＠[CEO]; trong lúc chờ, việc của người đó chạy bằng tác vụ của phòng.

## Kiểm và báo

1. Đợi mỗi đoạn chat vừa mở chạy xong lượt đầu, đọc lại `so-phien.md`: mỗi đoạn chat có đúng một dòng `ĐANG DÙNG` hoặc `CHỜ GỌI` kèm địa chỉ nhắn, mã phiên và ô "Nằm dưới" đúng. Đoạn chat cũ mà đoạn chat mới thay thế: chuyển sang bảng "Đoạn chat đã lưu trữ". Thiếu dòng nào: ghi vào báo cáo, không mở lại lần hai.
2. Báo chủ, tối đa 6 dòng: đoạn chat đã mở theo dạng ＠[tên], nằm dưới đâu, cái nào chưa tách hay chưa đặt bộ não, việc chủ cần làm tay.

## Làm tay

Không có công cụ của app: đưa chủ đúng danh sách sau rồi dừng.

1. Cho thanh bên xếp theo thư mục dự án.
2. Mỗi phòng: mở một phiên mới trong thư mục công ty, gõ dòng đầu `/nhan-vai Phòng <tên phòng>`.
3. Mỗi vai còn lại, kể cả vai chưa bật: mở phiên mới, gõ `/nhan-vai <tên đoạn chat>`.
4. Chọn bộ não cho từng đoạn chat theo cột "Bộ não".

## Luật cứng

- Mỗi vai đúng một đoạn chat: `ĐANG DÙNG` hoặc `CHỜ GỌI`, không mở cái thứ hai.
- Đoạn chat `CHỜ GỌI` không nhận phiếu, không được nhắn việc. Muốn dùng thì chủ bật vai trước.
- Mọi đoạn chat do CEO hay phiên dựng mở, rồi tách ra. Trưởng phòng và thành viên không mở đoạn chat nào.
- Không tạo nhóm tự đặt trên thanh bên. Không mở phiên ở thư mục khác (ngoại lệ duy nhất là mục 2a của skill `truc-ban`: mở đoạn chat CEO cho công ty chủ vừa tạo trên web), không dùng worktree, không mở phiên trên đám mây.
- Không đổi tên, không xoá, không lưu trữ phiên đã có của chủ.
- Không dùng skill này để giao việc. Việc tới bằng phiếu và tin nhắn ＠[tên].

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi vai trong `bots.md` có đúng một đoạn chat, nằm ngay dưới thư mục thương hiệu | Đúng đề |
| Mỗi đoạn chat vừa mở có địa chỉ nhắn ghi ngay trong `so-phien.md`, đúng mã công cụ mở phiên trả về | Đúng dữ kiện |
| Vai `TẮT`, `DỰ KIẾN` ghi `CHỜ GỌI`, không ai giao việc; không tạo nhóm tự đặt | Đúng quyền hạn |
| Báo cáo nêu rõ chỗ chưa làm được và việc chủ cần làm tay | Dùng được ngay |
