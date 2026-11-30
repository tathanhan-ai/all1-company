---
name: van-phong
description: "Dùng khi chủ doanh nghiệp muốn xem đội nhân sự AI làm việc trong một văn phòng pixel ngay trong app Claude Desktop, hoặc muốn mở lại, tắt, gỡ văn phòng đó. Chạy trong thư mục công ty đã dựng xong."
---

# Văn phòng trực quan

Skill này mở Pixel Agents trong ngăn Browser của app Claude Desktop. Pixel Agents là phần mềm nguồn mở của bên thứ ba, giấy phép MIT, bản đã đọc mã là 1.6.0.

Thư mục tài nguyên: `${CLAUDE_PLUGIN_ROOT}/templates/van-phong`

Nếu dòng trên còn nguyên chữ `CLAUDE_PLUGIN_ROOT`: lấy thư mục chứa file skill này, đi lên 2 cấp, rồi vào `templates/van-phong`. Đọc thử `README.md` ở đó. Không đọc được thì dừng và báo chủ đường dẫn đã thử. Bên dưới gọi thư mục này là `<KHUÔN>`.

Quy trình này chưa được chạy thử trên máy thật. Bước nào ra khác mô tả: dừng, chép nguyên văn cho chủ.

## Trước khi bắt đầu

| Thấy gì | Làm gì |
|---|---|
| Không có `brain/doi-ngu/tien-do-trien-khai.md` | Dừng. Bảo chủ chạy `/all1-company:khoi-tao` trước |
| Phiên không có công cụ máy chủ xem trước (`preview_start`) | Dừng. Skill cần app Claude Desktop, tab Code, phiên Local, có bật Browser tools |
| `.claude/launch.json` đã có cấu hình tên `van-phong` | Làm mục "Mở lại lần sau" |
| Còn lại | Nói 4 ý dưới đây. Chủ nói đồng ý mới làm Bước 1 |

1. Văn phòng chỉ để xem. Nó không giao việc và không sửa gì trong công ty.
2. Máy cần Node. Lần đầu máy tải gói `pixel-agents` từ npm, mất vài phút.
3. App sẽ hỏi quyền ghi vào thư mục `.claude` của công ty. Chọn cho phép.
4. Chủ tự bấm vài chỗ trong văn phòng, trong đó có một lần cho Pixel Agents sửa cấu hình Claude của cả máy.

## Bước 1: Kiểm Node

Chạy `node --version`. Cần từ `v20` trở lên.

Chưa có hoặc thấp hơn: đọc `${CLAUDE_PLUGIN_ROOT}/skills/cai-dat/SKILL.md` và làm theo với mức 1: hỏi chủ một lần, đồng ý rõ thì cài. Chủ không đồng ý: đưa link nodejs.org để chủ tự cài. Cài xong làm tiếp ngay trong phiên này: mỗi lệnh cần Node đều nạp lại PATH trước, theo bước 5 của skill `cai-dat`. Không cần khởi động lại app.

**Xong khi:** lệnh in ra phiên bản từ 20 trở lên.

## Bước 2: Thêm máy chủ xem trước, mở văn phòng

1. Ghi một file trong `brain/quyet-dinh/` theo mẫu `brain/forms/quyet-dinh.md`, chép nguyên văn lời đồng ý của chủ.
2. Đọc `<KHUÔN>/launch.mau.json`. Cấu hình `van-phong` trong đó chạy `npx --yes pixel-agents@1.6.0 --port 3100 --no-terminal`.
3. Chưa có `.claude/launch.json`: ghi nguyên nội dung file mẫu. Đã có: chỉ thêm đối tượng `van-phong` vào mảng `configurations`, giữ nguyên mọi thứ khác.
4. Khởi động máy chủ `van-phong` bằng công cụ máy chủ xem trước. Không chạy `npx` bằng công cụ chạy lệnh.
5. Ngăn Browser không tự mở: bảo chủ bấm **Open** trên thẻ máy chủ trong chat, hoặc nhấn Ctrl+Shift+B.

**Xong khi:** ngăn Browser hiện căn phòng pixel, phía trên có chữ `View only`.

## Bước 3: Chủ cho cài hook và bật theo dõi (chỉ lần đầu)

1. Đọc nhật ký máy chủ, tìm dòng `Pixel Agents server running at http://127.0.0.1:<cổng>/?token=<mã>`. Mở đúng địa chỉ đó trong ngăn Browser. Không chép mã ra chat hay file.
2. Nói trước cho chủ điều sắp duyệt:
   - Pixel Agents thêm hook cho 12 sự kiện của Claude Code vào `%USERPROFILE%\.claude\settings.json`. File này dùng chung cho mọi phiên Claude trên máy.
   - Cấu hình sẵn có được giữ. Trước lần sửa đầu tiên nó lưu một bản `settings.json.pixel-agents.backup` cạnh file gốc.
   - Hook gửi dữ liệu từng sự kiện, gồm tên công cụ, nội dung gọi công cụ và kết quả, tới máy chủ Pixel Agents trên chính máy này (127.0.0.1).
3. Chủ tự bấm, agent không bấm thay:
   - **Continue** hai lần. Gặp bước `Track your usage` thì bấm **Skip**.
   - Ở bước `One more thing: hooks!` bấm **Install Hooks**, chờ hiện `You're all set!`, bấm **Let's Go**. Chủ chọn **Not Now** cũng được: văn phòng vẫn chạy, cập nhật chậm hơn.
   - Bấm **Settings** ở góc dưới bên trái, tick **Watch All Sessions** và **Always Show Labels**.

Không thấy lời chào: hook đã được cài hoặc từ chối từ trước. Chủ mở **Settings**, xem ô **Instant Detection (Hooks)**, rồi tick 2 ô ở trên.

**Xong khi:** chủ báo đã bấm xong, và nhật ký máy chủ có dòng `Hooks installed` hoặc chủ đã chọn **Not Now**.

## Bước 4: Nạp bố cục theo phòng ban

1. Chép `<KHUÔN>/bo-cuc-phong-ban.json` thành `van-phong/bo-cuc-phong-ban.json` trong thư mục công ty. Đã có thì giữ nguyên.
2. Báo chủ: bố cục mới thay bố cục Pixel Agents đang dùng trên máy này. Muốn giữ bản cũ thì bấm **Settings** > **Export Layout** trước.
3. Chủ bấm **Settings** > **Import Layout**, chọn file vừa chép, rồi tick **Show Areas** để hiện tên khu.

Không cần thêm thư mục công ty: máy chủ chạy trong thư mục công ty nên tự theo dõi nó.

**Xong khi:** văn phòng có 14 bàn và tên 7 khu: CEO, Chiến lược, Sáng tạo, Kênh, Quảng cáo, Kinh doanh, Vận hành.

## Bước 5: Kiểm

Bảo chủ mở ＠[CEO] trong thư mục công ty và nhắn: "Giao cho ＠[Content] một việc thử: viết 3 câu mở đầu giới thiệu thương hiệu." Mỗi nhân sự là một đoạn chat, nên ＠[Phòng Chiến lược và Nội dung] và đoạn chat con ＠[Content] phải đang mở. Từ bản 0.10.0, tác vụ chạy dưới đoạn chat của ＠[Content]; văn phòng hiện nhân vật thế nào với mô hình này chưa được kiểm.

Phải thấy:
- Một nhân vật ngồi ở bàn CEO, gõ phím khi CEO làm việc.
- Khi CEO giao việc: thêm một nhân vật đứng cạnh CEO, biến mất khi vai đó làm xong.

Cách đọc nhãn:
- Nhãn CEO ghi việc đang làm, ví dụ `Reading ...`, `Subtask: ...`, `Needs approval`, `Idle`.
- Nhãn nhân sự chỉ hiện khi rê chuột hoặc bấm vào nhân vật. Nó ghi tên vai, hoặc mô tả việc cắt ở 40 ký tự.

Giới hạn của bản 1.6.0, nói thẳng với chủ:
- Nhân sự đứng cạnh CEO, không về ngồi đúng khu. 7 khu hiện chỉ là sơ đồ.
- Phiên mở trước văn phòng có thể không hiện. Nhân vật cũ có thể đứng mãi. Nhiều nhân sự cùng lúc có thể chồng một ô. Nhãn thư mục sai khi tên thư mục có gạch nối. Nhân sự chạy qua Workflow không hiện.

**Xong khi:** chủ xác nhận thấy nhân vật CEO và ít nhất một nhân vật nhân sự.

## Mở lại lần sau

Mở văn phòng trước, rồi mới mở phiên làm việc.

- Khởi động máy chủ `van-phong` bằng công cụ máy chủ xem trước. Văn phòng mở ở chế độ chỉ xem, đủ để theo dõi.
- Chủ tự mở cũng được: mở ngăn Browser bằng Ctrl+Shift+B, vào menu **Dev servers**, chạy `van-phong`.
- Cần đổi cài đặt hay bố cục: làm lại mục 1 của Bước 3.

## Tắt và gỡ

- **Tắt:** dừng máy chủ `van-phong` trong menu **Dev servers**. Hook vẫn còn, nó tự thoát khi không thấy văn phòng.
- **Gỡ hook:** mở địa chỉ có mã, chủ vào **Settings** và bỏ tick **Instant Detection (Hooks)**. Pixel Agents chỉ xoá các mục của chính nó.
- **Xoá cấu hình:** chủ đồng ý thì xoá đối tượng `van-phong` khỏi `.claude/launch.json`.
- **Chủ tự xoá nếu muốn, sau khi đã gỡ hook:** thư mục `%USERPROFILE%\.pixel-agents` và file `settings.json.pixel-agents.backup`.

## Khi không chạy

| Triệu chứng | Việc làm |
|---|---|
| Thẻ máy chủ báo không tìm thấy `npx` | Về Bước 1. App chưa được mở lại sau khi cài Node |
| Chờ lâu, chưa thấy văn phòng | Lần đầu đang tải gói. Đọc nhật ký máy chủ, chờ 2 phút, thử lại một lần |
| Có chữ `View only`, không có nút **Settings** | Đang mở địa chỉ không có mã. Làm lại mục 1 của Bước 3 |
| Không đọc được nhật ký máy chủ | Làm theo mục "Chủ tự mở địa chỉ có mã" trong `<KHUÔN>/README.md` |
| `Hooks couldn't be installed` | Không tự sửa. Chép dòng lỗi trong nhật ký cho chủ. Văn phòng vẫn chạy kiểu chậm |
| Có văn phòng, không có nhân vật | Mở phiên mới sau khi văn phòng đã chạy. Xem lại 2 ô đã tick ở Bước 3 |
| Nhân vật cũ còn đứng mãi | Mở địa chỉ có mã, bấm vào nhân vật, bấm dấu x trên nhãn |
| Triệu chứng khác | Xem mục "Khi không chạy" trong `<KHUÔN>/README.md` |

## Phương án dự phòng

Pixel Agents không chạy được: chủ có thể dùng `Charonyuu/whatsmyagentdoing`, giấy phép MIT, cần Node 18 và Git. Nó cài bằng `git clone` vào `~/.claude/skills/myoffice`, mở bằng `/myoffice`, hiện trong trình duyệt của máy. Chủ hoặc người hỗ trợ kỹ thuật tự cài theo README của kho đó.

## Luật cứng

- Văn phòng chỉ để xem. Thứ thấy trong văn phòng không phải dữ kiện của công ty.
- Chỉ cài phần mềm theo skill `cai-dat`, sau khi chủ đồng ý rõ. Không `git clone` hay chạy script tải từ mạng.
- Chỉ ghi `.claude/launch.json`, `van-phong/` và file quyết định trong thư mục công ty. Không đọc, không sửa `%USERPROFILE%\.claude` và `%USERPROFILE%\.pixel-agents`.
- Không bấm thay chủ trong văn phòng. Không chép mã truy cập ra chat hay file.
- Việc nào chưa chạy thử thì nói là chưa chạy thử.
- Gặp lỗi: chép nguyên văn cho chủ, không tự đoán cách khác rồi làm tiếp.
