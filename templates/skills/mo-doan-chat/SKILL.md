---
name: mo-doan-chat
description: "Dùng ngay khi đội nhân sự vừa được chủ duyệt hoặc thay đổi: lúc dựng xong văn phòng, sau khi bật thêm một vai, lập hay tách phòng, sau khi nâng cấp, khi đầu phiên CEO thấy phòng chưa có đoạn chat, hoặc khi một đoạn chat phòng vừa nhận vai và cần mở đoạn chat con cho thành viên. Mở sẵn một lần đoạn chat cho toàn bộ nhân sự trong bots.md, kể cả vai chưa bật; về sau cần ai thì gọi đúng đoạn chat đã mở."
---

# Mở đoạn chat cho đội

App chỉ cho mở đoạn chat mới khi chính chủ bấm. Nên lúc dựng văn phòng, **mở sẵn một lần đoạn chat cho toàn bộ nhân sự** trong `ops/bots.md`, kể cả vai đang `TẮT`. Về sau cần ai thì gọi đoạn chat đã mở sẵn của người đó, chủ không phải bấm lại.

```
<thư mục thương hiệu>
├─ CEO
├─ Phòng Chiến lược và Nội dung          ngang hàng CEO; mỗi phòng là một agent, chính là trưởng phòng
│  ├─ Nghiên cứu                         vai BẬT: ĐANG DÙNG
│  ├─ Content
│  ├─ Seeding                            vai chưa bật: CHỜ GỌI, không nhận việc
│  └─ …
├─ Phòng Hình ảnh và Video
│  └─ Sản xuất video
└─ Số liệu                               trưởng phòng chưa bật: CHỜ GỌI, vẫn chứa thành viên
   ├─ Facebook Ads
   └─ …
```

App lồng một đoạn chat vào đoạn chat đã **mở ra nó**. Vì vậy ＠[CEO] mở các phòng, mỗi phòng mở thành viên của mình, cuối cùng ＠[CEO] tách **riêng các phòng** ra ngang hàng với mình; thành viên vẫn nằm trong phòng. **Không bao giờ tách thành viên**: tách rồi thì không công cụ nào lồng lại được.

Trên web lúc đầu chỉ hiện ＠[CEO]. Một nhân sự hiện ra khi được giao việc lần đầu, hoặc khi chủ bật vai đó trên web.

Không tạo nhóm tự đặt trên thanh bên: thư mục thương hiệu đã là gốc. Ai thuộc phòng nào ghi ở ô "Nằm dưới" của `so-phien.md` (công cụ `dang_ky_phien` tự điền theo `bots.md`), và web vẽ cây theo ô đó.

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
| Tách phòng ra ngang hàng CEO | `mcp__ccd_session_mgmt__detach_session` |
| Ghi dòng vào sổ phiên và cây trên web | `dang_ky_phien` của `ai-office-memory` |
| Đặt bộ não cho phiên | `mcp__ccd_session_mgmt__set_session_model` |
| Xem cách thanh bên xếp phiên | `mcp__ccd_sidebar__list_sections`, `mcp__ccd_sidebar__set_view` |

Không có các công cụ đó (chạy bằng dòng lệnh, hoặc app chưa cho phép): làm mục "Làm tay" ở cuối.

Hook của công ty cho phép sẵn các công cụ này khi dùng trong đội: mở đoạn chat trong chính thư mục công ty với tên có trong `ops/bots.md` (CEO, cột "Đoạn chat của phòng", cột "Đoạn chat" của mọi vai); tách, đặt bộ não và nhắn tin tới đoạn chat có trong `so-phien.md` hoặc vừa mở. Chủ không phải bấm cho phép từng lần, nên đừng dừng hỏi chủ trước khi gọi. Ngoài phạm vi đó (thư mục khác, tên lạ, mở trùng một vai đang dùng) app sẽ hỏi chủ như thường. App vẫn hỏi chủ khi đặt bộ não đắt hơn bộ não của đoạn chat đang gọi.

## Phần A: mở sẵn cả đội (ở đoạn chat CEO hoặc phiên dựng)

1. **Lấy cây từ máy chủ:** gọi `mo_doi()` không tham số. Công cụ đọc `bots.md` và `so-phien.md`, trả `dot`: các phòng còn phải mở, chia theo đợt, mỗi phòng có sẵn `ten`, `vai`, `bo_nao`, `prompt`, `background` và danh sách thành viên. Làm đúng theo đó, không tự xếp lại cây.
   - `can_mo=false` và `phong_thieu_thanh_vien` trống: đội đã đủ, chuyển sang bước 6.
   - `phong_thieu_thanh_vien` có phòng: phòng đó đã mở mà thiếu người. App không cho phòng mở đoạn chat khi chỉ được ＠[CEO] nhắn, nên đưa chủ `cau_chu_go` để chủ tự gõ vào đoạn chat phòng đó.
   - Đang ở phiên dựng mà chưa có đoạn chat CEO: mở CEO trước, rồi để ＠[CEO] chạy phần A.
2. **Báo chủ một lần**, bằng một câu biểu mẫu (`AskUserQuestion`): sẽ mở sẵn mấy đoạn chat, ai vào việc ngay, ai ngồi chờ gọi, mỗi đoạn chat tốn một lượt dùng ngắn lúc mở; lựa chọn `Mở ngay` (Đề xuất), `Chỉ mở vai đang bật`, `Để sau`. Không hỏi lại từng cái; đội đã được chủ duyệt.
   **Bỏ câu hỏi này** khi chủ vừa gõ `/truc-ban` ở công ty chưa mở đội, hoặc gõ "Mở đội ngay", hoặc khi chủ đã bấm Duyệt bản tổng kết phỏng vấn trên web (khối `web_duyet` của chủ đề `tong_ket`, skill `phong-van-web`): cú bấm đó đã đồng ý mở đội. Chủ không ngồi trước Claude Desktop nên câu biểu mẫu sẽ treo cả buổi.
   **App chỉ cho mở phiên mới trong lượt do chủ khởi động** (chủ gõ hoặc bấm nút). Lượt do web hay tin nhắn của đoạn chat khác đánh thức thì app từ chối: ở lượt đó không gọi công cụ mở phiên, mà báo web rồi kết thúc lượt bằng nút "Mở đội ngay" như skill `phong-van-web`. Lượt chủ bấm nút đó thì mở luôn, không hỏi lại, rồi báo danh sách đã mở qua `tra_loi_web`.
3. **Mở các agent phòng trong cùng lượt này, lần lượt từng đợt** của `mo_doi`. App chỉ cho khoảng 5 đoạn chat chạy cùng lúc, tính cả ＠[CEO]. Không để dành cho lượt sau: lượt sau chủ lại phải bấm.
   - Trong một đợt: mở hết các phòng của đợt, làm bước 4 cho từng phòng, rồi gọi `mo_doi(cho_vai=[<vai của phòng và của mọi thành viên trong đợt>])`. Còn `con_cho` thì gọi lại với `con_cho`, tối đa 6 lần. Xong mới sang đợt sau.
   - App từ chối vì đang đủ số đoạn chat chạy: gọi `mo_doi(cho_vai=…)` với các vai vừa mở để chờ, rồi mở lại đúng đoạn chat đó. Không đổi thành thẻ đề xuất.
   - `title`: ô `ten` của phòng.
   - `initiation`: `user_asked`, vì chủ đã duyệt đội và luật công ty yêu cầu mở.
   - `context`: `fresh`. Không dùng worktree: đoạn chat phải ở chính thư mục công ty.
   - `prompt`: ô `prompt`, đúng một dòng `/nhan-vai <tên đoạn chat>`.
   - `background`: chép nguyên ô `background`; trong đó đã có danh sách thành viên phòng phải mở.

   **Không** mở thành viên từ đoạn chat CEO: làm vậy thì thành viên không nằm trong phòng.
4. **Ghi sổ ngay.** Mở xong một phòng thì gọi `dang_ky_phien(local_id=<mã công cụ mở phiên trả về>, vai=<tên agent>, tieu_de=<tên đoạn chat>, phien_cha=<local_… của đoạn chat này>)`. Công cụ ghi cả cây trên web lẫn dòng trong `so-phien.md`. Không sửa tay `so-phien.md`. Trả về `so_phien.ok=false`: đọc `ly_do`, sửa rồi gọi lại.
5. **Đặt bộ não.** Cho mỗi phòng: `set_session_model` với mã `local_…` vừa nhận, `opus`, `sonnet` hoặc `haiku` theo cột bộ não của vai. Thành viên do phòng mở thì app không cho phòng đặt bộ não đắt hơn bộ não của chính phòng (ví dụ phòng `sonnet` mở ＠[Sản xuất video] cần `opus`): khi các phòng báo xong, đọc `so-phien.md` và đặt bộ não cho từng thành viên ở đây. Không đặt được thì ghi vào báo cáo.
5a. **Tách các phòng ra ngang hàng ＠[CEO], làm sau cùng.** Phòng đã tách không còn báo về đoạn chat này, nên chỉ tách khi mọi phòng đã báo mở xong thành viên. Gọi `detach_session` cho từng **phòng** (thử một phòng trước, xem `get_session` của một thành viên vẫn nằm trong phòng, rồi làm nốt). Không gọi cho thành viên. Tách được ở mọi lượt, không cần chủ bấm.
6. **Thanh bên xếp theo thư mục.** Xem cách thanh bên đang xếp. Phiên không thuộc nhóm tự đặt nào đang không xếp theo thư mục dự án: hỏi chủ một câu có muốn chuyển sang xếp theo thư mục không. Công ty từng có nhóm `Điều hành` hay `Phòng …` do bản cũ tạo: hỏi chủ một câu có muốn chuyển các đoạn chat ra khỏi nhóm đó không; chủ đồng ý thì chuyển, việc xoá nhóm để chủ tự làm.

App từ chối giữa chừng: dừng, ghi những cái còn thiếu vào báo cáo, kết thúc lượt bằng ô bước tiếp với câu hỏi "Mở nốt đoạn chat cho đội?", nút đầu `Mở đội ngay`, `blocked=true`. Chủ bấm thì làm lại từ bước 1: ai đã mở rồi tự rơi khỏi danh sách.

## Phần B: gọi đoạn chat đang chờ, hoặc mở bù

Chạy khi một vai vừa được bật, hoặc khi cần giao việc cho vai chưa có dòng `ĐANG DÙNG`.

1. **Vai phải đang `BẬT`.** Bật thêm vai là đổi đội hình, thuộc cổng duyệt: chủ bật trên web, hoặc duyệt theo skill `them-nhan-su`. Đoạn chat mở sẵn không có nghĩa là được giao việc.
2. **Có dòng `CHỜ GỌI`:** nhắn đúng một dòng `/nhan-vai <tên đoạn chat>` tới địa chỉ `local_…` của dòng đó. Đoạn chat nhận vai thì tự gọi `dang_ky_phien`, dòng tự đổi sang `ĐANG DÙNG`; vai làm trưởng phòng thì nhắn theo tên `Phòng <tên phòng>`. Nhắn được ở mọi lượt, không cần chủ bấm. Không mở đoạn chat mới.
3. **Không có dòng nào:** mở bù. Vai là agent phòng thì CEO mở như bước 3 đến 5 của phần A. Vai là thành viên thì nhắn đoạn chat phòng của vai đó mở giúp theo bước 5 của skill `nhan-vai`, để nó nằm đúng trong phòng. Lượt này không do chủ khởi động thì app từ chối: báo web, kết thúc lượt bằng nút `Mở đội ngay`.

Đoạn chat phòng chỉ mở thành viên khi ＠[CEO] liệt kê tên. Tự thấy thiếu ai thì nhắn ＠[CEO]; trong lúc chờ, việc của người đó chạy bằng tác vụ của phòng.

## Kiểm và báo

1. Đợi mỗi đoạn chat vừa mở chạy xong lượt đầu, đọc lại `so-phien.md`: mỗi đoạn chat có đúng một dòng `ĐANG DÙNG` hoặc `CHỜ GỌI` kèm địa chỉ nhắn, mã phiên và ô "Nằm dưới" đúng. Đoạn chat cũ mà đoạn chat mới thay thế: chuyển sang bảng "Đoạn chat đã lưu trữ". Thiếu dòng nào: ghi vào báo cáo, không mở lại lần hai.
2. Báo chủ, tối đa 6 dòng: đoạn chat đã mở theo dạng ＠[tên], nằm trong phòng nào, cái nào chưa đặt được bộ não, việc chủ cần làm tay.

## Làm tay

Không có công cụ của app: đưa chủ đúng danh sách sau rồi dừng.

1. Cho thanh bên xếp theo thư mục dự án.
2. Mỗi phòng: mở một phiên mới trong thư mục công ty, gõ dòng đầu `/nhan-vai Phòng <tên phòng>`.
3. Mỗi vai còn lại, kể cả vai chưa bật: mở phiên mới, gõ `/nhan-vai <tên đoạn chat>`. Muốn lồng vào phòng: trên thanh bên, bấm chuột phải vào đoạn chat, chọn lồng vào đoạn chat phòng (tên mục tuỳ bản app).
4. Chọn bộ não cho từng đoạn chat theo cột "Bộ não".

## Luật cứng

- Mỗi vai đúng một đoạn chat: `ĐANG DÙNG` hoặc `CHỜ GỌI`, không mở cái thứ hai.
- Đoạn chat `CHỜ GỌI` không nhận phiếu, không được nhắn việc. Muốn dùng thì chủ bật vai trước.
- CEO mở phòng, phòng mở đúng các thành viên được liệt kê, thành viên không mở ai. Chỉ ＠[CEO] tách, và chỉ tách phòng; không tách thành viên.
- Không sửa tay bảng "Đoạn chat đang dùng" của `so-phien.md`: chỉ ghi bằng `dang_ky_phien`.
- Lưu trữ một agent phòng thì các đoạn chat nằm bên trong có thể bị lưu trữ theo: nhắc chủ trước khi chủ dọn thanh bên.
- Không tạo nhóm tự đặt trên thanh bên. Không mở phiên ở thư mục khác (ngoại lệ duy nhất là mục 2a của skill `truc-ban`: mở đoạn chat CEO cho công ty chủ vừa tạo trên web), không dùng worktree, không mở phiên trên đám mây.
- Không đổi tên, không xoá, không lưu trữ phiên đã có của chủ.
- Không dùng skill này để giao việc. Việc tới bằng phiếu và tin nhắn ＠[tên].

## Danh sách kiểm

| Kiểm | Trục |
|---|---|
| Mỗi vai trong `bots.md` có đúng một đoạn chat; phòng ngang hàng ＠[CEO], thành viên nằm trong phòng | Đúng đề |
| Mỗi đoạn chat vừa mở có địa chỉ nhắn ghi ngay trong `so-phien.md`, đúng mã công cụ mở phiên trả về | Đúng dữ kiện |
| Vai `TẮT`, `DỰ KIẾN` ghi `CHỜ GỌI`, không ai giao việc; không tạo nhóm tự đặt | Đúng quyền hạn |
| Báo cáo nêu rõ chỗ chưa làm được và việc chủ cần làm tay | Dùng được ngay |
