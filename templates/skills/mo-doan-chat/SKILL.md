---
name: mo-doan-chat
description: "Dùng ngay khi đội nhân sự vừa được chủ duyệt hoặc thay đổi: lúc dựng xong văn phòng, sau khi bật thêm một vai, lập hay tách phòng, sau khi nâng cấp, khi đầu phiên CEO thấy phòng chưa có đoạn chat, hoặc khi một đoạn chat phòng vừa nhận vai và cần mở đoạn chat con cho thành viên. Tự mở đoạn chat có tên theo cây: thư mục thương hiệu, đoạn chat phòng, đoạn chat con của thành viên."
---

# Mở đoạn chat cho đội

Nguyên tắc ở mục 2 của `CLAUDE.md`, giống thanh bên mẫu `tuvihomnay.com → Phòng Dev → Code → Tác vụ xử lý`:

```
<thư mục thương hiệu>                 thanh bên xếp theo thư mục dự án
├─ CEO                                đoạn chat
├─ Phòng Chiến lược và Nội dung       đoạn chat phòng, chính là trưởng phòng
│  ├─ Nghiên cứu                      đoạn chat con, thành viên
│  │  └─ tác vụ quét nỗi đau          tác vụ của thành viên
│  ├─ Content
│  └─ Social
└─ Phòng Hình ảnh và Video            phòng một người: không có đoạn chat con
```

Đội đã duyệt thì **đoạn chat phải tự mở**, chủ không phải mở tay. Không tạo nhóm tự đặt trên thanh bên: thư mục thương hiệu đã là gốc.

Skill có hai phần. Phần A chạy ở đoạn chat CEO hoặc phiên dựng: mở đoạn chat phòng. Phần B chạy ở đoạn chat phòng: mở đoạn chat con cho thành viên. Phiên mở bằng công cụ mở phiên của app tự nằm lồng dưới phiên đã mở nó: đoạn chat phòng phải được tách ra để nằm ngay dưới thư mục thương hiệu; đoạn chat thành viên thì giữ nguyên chỗ lồng dưới phòng.

## Đầu vào bắt buộc

| Cần có | Lấy ở đâu |
|---|---|
| Phòng, trưởng phòng, thành viên đang `BẬT`, tên đoạn chat phòng | Bảng "Phòng ban" của `ops/bots.md` |
| Tên đoạn chat của thành viên, bộ não | Cột "Đoạn chat", "Bộ não" của bảng vai trong `bots.md` |
| Đoạn chat đã có | `ops/so-phien.md`, dòng `ĐANG DÙNG` |

## Công cụ cần có

Công cụ của app Claude Desktop. Phiên có thể phải tải chúng trước bằng công cụ tìm công cụ (ToolSearch):

| Việc | Công cụ của app |
|---|---|
| Mở phiên mới | `mcp__ccd_session__start_session` |
| Tách phiên ra khỏi phiên đã mở nó | `mcp__ccd_session_mgmt__detach_session` |
| Đặt bộ não cho phiên | `mcp__ccd_session_mgmt__set_session_model` |
| Xem cách thanh bên xếp phiên | `mcp__ccd_sidebar__list_sections`, `mcp__ccd_sidebar__set_view` |

Không có các công cụ đó (chạy bằng dòng lệnh, hoặc app chưa cho phép): làm mục "Làm tay" ở cuối.

Hook của công ty cho phép sẵn các công cụ này khi dùng trong đội: mở đoạn chat trong chính thư mục công ty với tên có trong `ops/bots.md` (CEO, cột "Đoạn chat của phòng", cột "Đoạn chat" của vai `BẬT`); tách, đặt bộ não và nhắn tin tới đoạn chat có trong `so-phien.md` hoặc vừa mở. Chủ không phải bấm cho phép từng lần, nên đừng dừng hỏi chủ trước khi gọi. Ngoài phạm vi đó (thư mục khác, tên lạ, mở trùng một vai đang dùng) app sẽ hỏi chủ như thường. App vẫn hỏi chủ khi đặt bộ não đắt hơn bộ não của đoạn chat đang gọi.

## Phần A: mở đoạn chat phòng (ở đoạn chat CEO hoặc phiên dựng)

1. **Lập danh sách.** Mỗi phòng trong bảng "Phòng ban", trừ `Điều hành`, chưa có dòng `ĐANG DÙNG` cho đoạn chat phòng trong `so-phien.md`. Đang ở phiên dựng mà chưa có đoạn chat CEO: thêm CEO vào đầu danh sách. Danh sách trống: chuyển sang bước 6.
2. **Báo chủ một lần**, bằng một câu biểu mẫu (`AskUserQuestion`): nêu sẽ mở những đoạn chat nào, mỗi đoạn chat phòng sẽ tự mở đoạn chat con cho thành viên, mỗi đoạn chat tốn lượt dùng riêng; lựa chọn `Mở ngay` (Đề xuất), `Để sau`. Không hỏi lại từng cái; đội đã được chủ duyệt.
   **Bỏ câu hỏi này** khi chủ đã bấm Duyệt bản tổng kết phỏng vấn trên web (khối `web_duyet` của chủ đề `tong_ket`, skill `phong-van-web`): cú bấm đó đã đồng ý mở đội. Chủ không ngồi trước Claude Desktop nên câu biểu mẫu sẽ treo cả buổi.
   **App chỉ cho mở phiên mới trong lượt do chủ khởi động** (chủ gõ hoặc bấm nút). Lượt do web hay tin nhắn của đoạn chat khác đánh thức thì app từ chối: ở lượt đó không gọi công cụ mở phiên, mà báo web rồi kết thúc lượt bằng nút "Mở đội ngay" như skill `phong-van-web`. Lượt chủ bấm nút đó thì mở luôn, không hỏi lại, rồi báo danh sách đã mở qua `tra_loi_web`.
3. **Mở từng đoạn chat**, mỗi cái một lần gọi công cụ mở phiên mới:
   - `title`: `Phòng <tên phòng>`, đúng cột "Đoạn chat của phòng"; CEO thì `CEO`.
   - `initiation`: `user_asked`, vì chủ đã duyệt đội và luật công ty yêu cầu mở.
   - `context`: `fresh`. Không dùng worktree: đoạn chat phải ở chính thư mục công ty.
   - `prompt`: đúng một dòng `/nhan-vai Phòng <tên phòng>`. CEO thì `Đọc CLAUDE.md, cho chủ biết bạn là ai và việc tiếp theo.`
   - `background`: "Đoạn chat của công ty AI trong thư mục này. Làm theo skill nhan-vai: đọc hồ sơ vai, ghi sổ phiên (giữ nguyên mã local_ đã có sẵn trong sổ), mở đoạn chat con cho thành viên nếu là trưởng phòng, nhận phiếu đang chờ."
4. **Tách ra.** Ngay sau khi mở, tách phiên vừa mở khỏi phiên hiện tại bằng công cụ tách phiên, để nó nằm ngay dưới thư mục thương hiệu, ngang hàng ＠[CEO]. Phiên đã tách không còn báo về phiên mở nó; mọi báo việc đi bằng tin nhắn ＠[tên].
   **Ghi địa chỉ ngay.** Mỗi lần mở xong một phiên, ghi ngay một dòng vào bảng "Đoạn chat đang dùng" của `so-phien.md`: đoạn chat, nằm dưới, vai, địa chỉ nhắn là mã `local_…` công cụ mở phiên vừa trả về, bộ não, ngày mở, `ĐANG DÙNG`. Không đợi đoạn chat mới tự ghi. Ô mã phiên để đoạn chat mới tự điền.
5. **Đặt bộ não** ngay bằng `set_session_model` với mã `local_…` vừa nhận: `opus`, `sonnet` hoặc `haiku` theo cột "Bộ não" của trưởng phòng. App hỏi chủ khi mô hình đắt hơn. Không đặt được thì ghi vào báo cáo.
6. **Thanh bên xếp theo thư mục.** Xem cách thanh bên đang xếp. Phiên không thuộc nhóm tự đặt nào đang không xếp theo thư mục dự án: hỏi chủ một câu có muốn chuyển sang xếp theo thư mục không. Công ty từng có nhóm `Điều hành` hay `Phòng …` do bản cũ tạo: hỏi chủ một câu có muốn chuyển các đoạn chat ra khỏi nhóm đó không; chủ đồng ý thì chuyển, việc xoá nhóm để chủ tự làm.

## Phần B: mở đoạn chat con cho thành viên (ở đoạn chat phòng)

Chạy ngay sau khi đoạn chat phòng nhận vai, và mỗi khi phòng có thêm thành viên.

1. **Lập danh sách.** Mỗi thành viên đang `BẬT` của phòng chưa có dòng `ĐANG DÙNG` trong `so-phien.md`. Phòng một người: không có ai, dừng.
2. **Mở từng đoạn chat con**: như bước 3 phần A, nhưng `title` là cột "Đoạn chat" của thành viên, ví dụ `Nghiên cứu`, và `prompt` là `/nhan-vai <tên đoạn chat>`.
3. **Ghi địa chỉ ngay** như phần A, ô "Nằm dưới" là `Phòng <tên phòng>`. **Không tách.** Đoạn chat thành viên giữ nguyên chỗ lồng dưới đoạn chat phòng, như `Code` dưới `Phòng Dev`. Nhờ vậy đoạn chat phòng được app báo khi thành viên làm xong một lượt.
4. **Đặt bộ não** bằng `set_session_model` theo cột "Bộ não" của thành viên (`opus`/`sonnet`/`haiku`).

**App từ chối mở phiên.** Lượt đầu của đoạn chat phòng do ＠[CEO] mở chứ không do chủ khởi động, nên app có thể từ chối. Khi đó **không nhắn ＠[CEO] nhờ mở**: lượt của CEO khi nhận tin nhắn cũng bị từ chối. Làm như sau:
1. Ghi vào báo cáo những thành viên chưa có đoạn chat. Trong lúc chờ, việc của họ chạy bằng tác vụ của phòng.
2. Kết thúc lượt bằng ô bước tiếp: câu hỏi "Mở đoạn chat cho thành viên của Phòng <tên phòng>?", nút đầu `Mở ngay`, `blocked=true`.
3. Chủ bấm nút đó thì làm lại bước 2 đến 4 ở trên.

**Dự phòng: đoạn chat phòng không có công cụ mở phiên.** Trước hết tải công cụ bằng ToolSearch (`select:mcp__ccd_session__start_session`). Vẫn không có (chạy bằng dòng lệnh): làm mục "Làm tay" cho phòng này.

## Kiểm và báo

1. Đợi mỗi đoạn chat vừa mở chạy xong lượt đầu, đọc lại `so-phien.md`: mỗi đoạn chat có đúng một dòng `ĐANG DÙNG` kèm địa chỉ nhắn, mã phiên và ô "Nằm dưới" đúng. Đoạn chat cũ mà đoạn chat mới thay thế: chuyển sang bảng "Đoạn chat đã lưu trữ". Thiếu dòng nào: ghi vào báo cáo, không mở lại lần hai.
2. Báo chủ, tối đa 6 dòng: đoạn chat đã mở theo dạng ＠[tên], nằm dưới đâu, cái nào chưa tách hay chưa đặt bộ não, việc chủ cần làm tay.

## Làm tay

Không có công cụ của app: đưa chủ đúng danh sách sau rồi dừng.

1. Cho thanh bên xếp theo thư mục dự án.
2. Mỗi phòng: mở một phiên mới trong thư mục công ty, gõ dòng đầu `/nhan-vai Phòng <tên phòng>`.
3. Thành viên: trong đoạn chat phòng, nhờ phòng mở đoạn chat con; app không cho thì mở phiên mới, gõ `/nhan-vai <tên đoạn chat>`.
4. Chọn bộ não cho từng đoạn chat theo cột "Bộ não".

## Luật cứng

- Chỉ mở đoạn chat cho phòng và vai đang `BẬT`. Không mở hai đoạn chat `ĐANG DÙNG` cho cùng một vai.
- Đoạn chat phòng do CEO hay phiên dựng mở, rồi tách ra. Đoạn chat thành viên do chính đoạn chat phòng mở, không tách. Không đoạn chat thành viên nào mở đoạn chat khác; việc của thành viên chạy bằng tác vụ.
- Không tạo nhóm tự đặt trên thanh bên. Không mở phiên ở thư mục khác (ngoại lệ duy nhất là mục 2a của skill `truc-ban`: mở đoạn chat CEO cho công ty chủ vừa tạo trên web), không dùng worktree, không mở phiên trên đám mây.
- Không đổi tên, không xoá, không lưu trữ phiên đã có của chủ.
- Không dùng skill này để giao việc. Việc tới bằng phiếu và tin nhắn ＠[tên].

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi phòng có đúng một đoạn chat `Phòng <tên phòng>`, nằm ngay dưới thư mục thương hiệu | Đúng đề |
| Mỗi đoạn chat vừa mở có địa chỉ nhắn ghi ngay trong `so-phien.md`, đúng mã công cụ mở phiên trả về | Đúng dữ kiện |
| Mỗi thành viên có đúng một đoạn chat con, nằm dưới đoạn chat phòng của mình | Đúng đề |
| Không mở đoạn chat cho vai `TẮT` hay `DỰ KIẾN`, không tạo nhóm tự đặt | Đúng quyền hạn |
| Báo cáo nêu rõ chỗ chưa làm được và việc chủ cần làm tay | Dùng được ngay |
