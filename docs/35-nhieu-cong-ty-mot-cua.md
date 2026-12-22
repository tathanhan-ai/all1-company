# 35. Nhiều công ty trên một máy, một cửa vào

Chủ chọn ngày 22/12/2026: một người quản lý nhiều công ty thì dùng **một link web, một lần đăng nhập, một bot Telegram**; phía sau mỗi công ty chạy riêng hoàn toàn.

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
| Link, đăng nhập, tunnel, bot Telegram | | Có |
| Chrome | | Có. Hai công ty **xếp hàng**: công ty kia được dùng sau 15 phút không ai dùng |
| Sức máy | | Tối đa 4 nhân sự làm cùng lúc trên cả máy (CEO không tính). Đủ người thì việc mới chờ nhịp sau, không mất. Tin khách không phải chờ |

Mọi lời gọi mang mã công ty. Máy chủ thấy mã khác mã của mình thì từ chối (409), không làm hộ.

Máy chỉ có một công ty thì mọi thứ y như trước: không thêm nhãn, không áp trần, không đổi cổng.

## 3. Chủ dùng thế nào

- **Web:** danh sách công ty ở góc trên trái, mỗi dòng có số việc đang chờ. Bấm công ty nào thì trang mở công ty đó; các công ty khác vẫn làm việc. Bấm công ty đang "Tạm dừng" thì công ty đó được bật lại.
- **Telegram:** tin nào cũng ghi tên công ty ở dòng đầu. Nút Duyệt về đúng công ty của tin. Trả lời thẳng vào một tin thì câu đó đi tới công ty của tin; gõ mới thì đi tới công ty đang chọn. `/congty` để chọn. `/duyet` và `/trangthai` trả lời cho mọi công ty.
- **Claude Desktop:** mỗi công ty một thư mục, một đoạn chat CEO. Công ty nào cũng gõ `/truc-ban` một lần trong thư mục của mình.

## 4. Người cài đặt cần biết

| Việc | Lệnh |
|---|---|
| Bật thêm một công ty | `ai-office switch <mã> --song-song` (hoặc bấm trên web) |
| Dừng riêng một công ty song song | `stop-office.ps1 -Company <mã>` (bộ gác để yên, lần khởi động máy sau lại chạy); nghỉ hẳn thì bấm nút tạm dừng trên web |
| Đổi công ty chính | `switch-company.ps1 -Company <mã>`; các công ty đang chạy vẫn chạy sau khi khởi động lại |
| Dừng cả máy | `switch-company.ps1 -PauseOnly` |
| Đổi trần nhân sự | khoá `so_vai_cung_luc` (1–40) trong `<AI_OFFICE_HOME>\cau-hinh-may.json` |

Cổng của từng công ty nằm ở `companies.<mã>.cong` trong `workspaces.json`. PID của công ty song song ở `pids-<mã>.json`.

## 5. Giới hạn

- Công ty chính không tạm dừng riêng được vì web của nó là cửa vào chung. Web đó tắt thì tạm thời không vào được công ty nào trên web (các CEO vẫn làm); bộ gác tự bật lại.
- Mỗi công ty chạy thêm tốn khoảng 550 MB RAM cho máy chủ và web (đo 22/12/2026), chưa kể các đoạn chat.
- Claude Desktop chỉ chạy khoảng 5 đoạn chat cùng lúc cho cả máy. Hai công ty chia nhau số chỗ đó, nên máy 16 GB hợp với 2 đến 3 công ty.
- Các công ty dùng chung một tài khoản Claude, một Chrome và một phiên Windows. Khách của hai chủ khác nhau thì phải đặt ở hai máy khác nhau.
- Chạy song song mới có trên Windows; macOS và Linux vẫn mở từng công ty.
