# 35. Nhiều công ty trên một máy, một cửa vào

Chủ chọn ngày 22/12/2026: một người quản lý nhiều công ty thì dùng **một link web, một lần đăng nhập**; phía sau mỗi công ty chạy riêng hoàn toàn. Bot Telegram lúc đầu cũng chung; ngày 23/12/2026 chủ đổi thành **mỗi công ty một bot riêng** (mục 6).

## 1. Vì sao trước đây hai CEO lẫn nhau

Cả máy chỉ có một máy chủ (`:8080`) và một web (`:3100`), phục vụ công ty đang mở. Hook, công cụ và lời duyệt của mọi công ty đều gọi thẳng hai cổng đó, và máy chủ không hỏi lời gọi là của công ty nào. Tái hiện được với hai công ty tạm:

- Câu hỏi của CEO công ty B rơi vào kho của công ty A.
- Gõ `Duyệt <mã>` trong đoạn chat CEO B thì phiếu cùng mã của A được duyệt, phiếu của B vẫn chờ.
- Tạo công ty 2 trên web là công ty 1 bị dừng; bot, lịch chạy và bộ gác chỉ phục vụ công ty đang mở.

Bộ nhớ, phiếu và sổ của từng công ty vốn đã tách riêng, nên lỗi nằm ở đường gọi chứ không ở kho.

## 2. Cách chạy mới

| Thứ | Của riêng từng công ty | Dùng chung cả máy |
|---|---|---|
| Máy chủ, web | Có. Công ty chính giữ `:8080`/`:3100`, công ty khác nhận cặp cổng trong khoảng 8081–8099 và 3101–3119 | Web của công ty chính là cửa vào chung |
| CEO, đội, hàng lệnh, phiếu, kho, skill | Có | |
| Lịch chạy, vòng tuần, dọn dẹp, sao lưu đêm | Chạy lần lượt cho từng công ty; một công ty lỗi không cản công ty khác | Một bộ tác vụ Windows |
| Bộ gác web | Công ty nào tắt thì chỉ bật lại công ty đó | |
| Bot Telegram: mã bot, tài khoản ghép, sổ thẻ | Có (từ 5.3.81). Công ty chưa cài bot thì không nhắn đi đâu | |
| Link, đăng nhập, tunnel | | Có |
| Kết nối ALL1 Chat | Chỉ công ty giữ kết nối được gọi, mặc định công ty chính | Kết nối gắn với tài khoản Claude |
| Chrome | | Có. Hai công ty **xếp hàng**: công ty kia được dùng sau 15 phút không ai dùng |
| Sức máy | | Tối đa 4 nhân sự làm cùng lúc trên cả máy (CEO không tính). Đủ người thì việc mới chờ nhịp sau, không mất. Tin khách không phải chờ |

Mọi lời gọi mang mã công ty. Máy chủ thấy mã khác mã của mình thì từ chối (409), không làm hộ.

Máy chỉ có một công ty thì mọi thứ y như trước: không thêm nhãn, không áp trần, không đổi cổng.

## 3. Chủ dùng thế nào

- **Web:** danh sách công ty ở góc trên trái, mỗi dòng có số việc đang chờ. Bấm công ty nào thì trang mở công ty đó; các công ty khác vẫn làm việc. Bấm công ty đang "Tạm dừng" thì công ty đó được bật lại.
- **Telegram:** mỗi công ty một bot. Vào web, chọn công ty, mở Cài đặt → Bot Telegram, dán mã bot mới của @BotFather rồi quét mã QR. Một bot không dùng được cho hai công ty. Bot của công ty nào chỉ nhắn và chỉ nhận lệnh của công ty đó; link trong tin mở đúng công ty ấy.
- **Claude Desktop:** mỗi công ty một thư mục, một đoạn chat CEO. Công ty nào cũng gõ `/truc-ban` một lần trong thư mục của mình. Tạo công ty mới ngay trên máy chủ thì web tự mở Claude Desktop ở thư mục mới, `/truc-ban` điền sẵn, chủ nhấn Enter.

## 4. Người cài đặt cần biết

| Việc | Lệnh |
|---|---|
| Bật thêm một công ty | `ai-office switch <mã> --song-song` (hoặc bấm trên web) |
| Dừng riêng một công ty song song | `stop-office.ps1 -Company <mã>` (bộ gác để yên, lần khởi động máy sau lại chạy); nghỉ hẳn thì bấm nút tạm dừng trên web |
| Đổi công ty chính | `switch-company.ps1 -Company <mã>`; các công ty đang chạy vẫn chạy sau khi khởi động lại |
| Dừng cả máy | `switch-company.ps1 -PauseOnly` |
| Giao kết nối ALL1 Chat cho công ty khác | khoá `ket_noi_all1_chat` trong `<AI_OFFICE_HOME>\cau-hinh-may.json`: `{"<mã kết nối>": "<mã công ty>"}` |
| Cài bot bằng dòng lệnh cho công ty thêm sau | `ai-office telegram cai-token --cong-ty <mã>` |
| Đổi trần nhân sự | khoá `so_vai_cung_luc` (1–40) trong `<AI_OFFICE_HOME>\cau-hinh-may.json` |

Cổng của từng công ty nằm ở `companies.<mã>.cong` trong `workspaces.json`. PID của công ty song song ở `pids-<mã>.json`.

## 5. Giới hạn

- Công ty chính không tạm dừng riêng được vì web của nó là cửa vào chung. Web đó tắt thì tạm thời không vào được công ty nào trên web (các CEO vẫn làm); bộ gác tự bật lại.
- Mỗi công ty chạy thêm tốn khoảng 550 MB RAM cho máy chủ và web (đo 22/12/2026), chưa kể các đoạn chat.
- Claude Desktop chỉ chạy khoảng 5 đoạn chat cùng lúc cho cả máy. Hai công ty chia nhau số chỗ đó, nên máy 16 GB hợp với 2 đến 3 công ty.
- Các công ty dùng chung một tài khoản Claude, một Chrome và một phiên Windows. Khách của hai chủ khác nhau thì phải đặt ở hai máy khác nhau.
- Chạy song song mới có trên Windows; macOS và Linux vẫn mở từng công ty.

## 6. Lần chạy hai công ty thật đầu tiên (23/12/2026) và những chỗ đã tách thêm

Tạo công ty "test" cạnh All1 trên máy thật, CEO vào ca và mở đội. Thấy bốn chỗ còn lẫn:

| Thấy gì | Vì sao | Đã sửa |
|---|---|---|
| Bot của All1 nhắn việc của "test" | Một bot chung cho cả máy | Mỗi công ty một bot (`owner_telegram.NhaBot`, `giu_moi_bot`). Thẻ cũ của công ty khác còn trong đoạn chat bot thì bấm vào không ghi gì |
| CEO All1 mất tín hiệu 10 phút lúc "test" mở đội | Mỗi đoạn chat tự nạp một mô hình tìm kiếm 450 MB; mở 10 đoạn chat là máy 16 GB cạn RAM. Claude Desktop đóng các đoạn chat rảnh lâu nhất (`CliGovernor`: `memory pressure`), và từ chối gọi lại khi đang có 6 đoạn chat chạy | Đoạn chat mượn mô hình của máy chủ công ty mình (`POST /api/v5/nhung`), còn khoảng 35 MB. Máy chủ chưa trả lời thì lần đó tìm theo chữ. Bộ canh gọi lại CEO ba lần, sau đó mỗi 30 phút một lần |
| "test" gọi được ALL1 Chat của All1 | Kết nối gắn với tài khoản Claude | Hook chặn mọi công cụ `crm_*` ở công ty không giữ kết nối |
| Trình soạn bài mở Trang mặc định của Chrome | Chrome chung | Công ty chưa ghi Trang của mình ở `wiki/kenh-tai-nguyen.md` thì không được đăng, không thu số liệu; đã ghi thì vai Đăng bài so đúng Trang trước khi soạn |

Vẫn dùng chung và chỉ xếp hàng: Chrome, app làm video, tài khoản Claude, sức máy.

## 7. Một công ty, một CEO (28/12/2026)

Mục 1 đến 6 nói về CEO của hai công ty. Mục này nói về hai CEO trong **cùng một** công ty, thấy ở một máy khách chạy bản 5.3.79.

**Vì sao có.** `.claude/settings.json` đặt `"agent": "ceo"`, nên đoạn chat nào mở trong thư mục công ty cũng chạy vai CEO, và hook đặt tên nó là "CEO". Chủ hay nhân viên bấm tạo đoạn chat mới, hoặc việc hẹn giờ của app chạy, là có thêm một "CEO". Máy nhận ra trùng, ghi `doi_ma_phien_bo_qua` vào `ops/phien-tu-dong.jsonl`, nhưng không báo ai.

**Hại gì.** Đoạn thừa không có dòng trong sổ phiên nên không dùng được phiếu, không nhắn được khách qua ALL1 Chat. Chủ nhắn việc vào đó thì việc không chạy, mà chủ tưởng AI hỏng. Câu từ chối cũ còn bảo nó "ghi sổ phiên rồi gọi lại": làm theo là nó giành mất dòng của CEO chính. CEO chính đóng quá 10 phút thì đoạn thừa cũng tự nhận dòng đó, trong khi địa chỉ nhắn vẫn trỏ về đoạn cũ.

**Đã sửa** (`src/ai_office/ceo_phu.py`):

| Lúc nào | Máy làm gì |
|---|---|
| Mở đoạn chat mới khi công ty đã có CEO | Không đặt tên "CEO". Chủ gõ lời đầu thì đoạn đó mang tên `CEO phụ`, và câu trả lời đầu tiên nói CEO chính ở đâu, kèm đường bấm sang |
| CEO phụ định nhắn khách, tạo đơn, dùng phiếu, giao việc, mở đoạn chat | Từ chối, bảo mời chủ sang CEO chính. Bàn giao việc dở cho CEO chính thì được |
| CEO phụ gọi `dang_ky_phien` cho vai `ceo` | Từ chối khi CEO chính còn sống |
| Chủ gõ `/truc-ban` ở đoạn mới | Đoạn đó thành CEO. Đoạn cũ còn mở thì nhắc chủ lưu trữ nó; nhắn tiếp ở đoạn cũ thì nó thành CEO phụ |
| Đoạn chat do việc hẹn giờ hay đoạn chat khác mở | Chỉ nhắc nó làm đúng việc đã ghi, không báo chủ |

Web (thẻ "Claude Desktop đang chờ bạn ở máy") và Telegram báo "Có hai đoạn chat CEO" một lần cho mỗi đoạn thừa, nút mở dẫn về CEO chính. Hai giờ không dùng đoạn thừa thì thẻ tự mất.

**Nhận ra bằng gì.** Địa chỉ đoạn chat (`local_…`) trong dữ liệu của Claude Desktop, so với ô "Địa chỉ nhắn" của sổ phiên. App mở lại CEO chính với mã phiên mới thì địa chỉ vẫn vậy, nên không bị nhận nhầm. Chưa tra được địa chỉ thì chỉ kết luận khi CEO chính đang sống; tra được ở lượt sau thì tự sửa lại.

**Giới hạn.** Dữ liệu của app không phải giao diện có cam kết. App đổi cách ghi thì phần này lùi về cách cũ: nhận theo nhịp tim, có thể chậm một lượt.
