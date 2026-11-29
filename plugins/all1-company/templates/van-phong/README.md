# Tài nguyên của skill van-phong

Thư mục này chứa hai file mà skill `/all1-company:van-phong` dùng để mở văn phòng Pixel Agents trong app Claude Desktop. Không file nào ở đây là mã chạy được. Gói không đóng kèm Pixel Agents: máy của chủ tự tải nó bằng `npx` sau khi chủ đồng ý.

**Chưa file nào ở đây được chạy thử trên máy thật.** Cả hai được soạn từ tài liệu Claude Desktop và mã nguồn Pixel Agents 1.6.0 (commit `4dd14d6`), rồi kiểm tĩnh. Bố cục chưa từng được nạp vào Pixel Agents.

| File | Chứa gì | Skill dùng thế nào |
|---|---|---|
| `launch.mau.json` | Cấu hình máy chủ xem trước tên `van-phong` cho `.claude/launch.json` | Bước 2. Chưa có `launch.json` thì ghi nguyên file. Đã có thì chỉ thêm đối tượng `van-phong` vào `configurations` |
| `bo-cuc-phong-ban.json` | Bố cục văn phòng 7 khu, 14 bàn, theo định dạng bố cục của Pixel Agents | Bước 4. Chép vào `van-phong/` của thư mục công ty. Chủ nạp bằng **Settings** > **Import Layout** |

## launch.mau.json

Lệnh được chạy: `npx --yes pixel-agents@1.6.0 --port 3100 --no-terminal`.

| Phần | Vì sao |
|---|---|
| `"autoVerify": false` | Thư mục công ty không phải dự án web. Để mặc định thì app tự kiểm, chụp màn hình sau mỗi lần sửa file |
| `--yes` | `npx` không dừng lại hỏi khi tải gói lần đầu. Chủ đã đồng ý trong chat trước đó |
| `pixel-agents@1.6.0` | Ghim đúng bản đã đọc mã. Muốn lên bản mới: đọc ghi chú phát hành, kiểm lại skill, rồi mới đổi số |
| `--port 3100` và `"port": 3100` | Pixel Agents không có cổng mặc định, nó lấy cổng trống ngẫu nhiên. App cần biết cổng |
| `--no-terminal` | Văn phòng chỉ để xem: tắt việc mở agent và terminal từ trình duyệt |
| `"autoPort": true` | Cổng 3100 bận thì app chọn cổng khác và sửa `--port` cho khớp |

Không đặt `cwd`: máy chủ chạy ở thư mục công ty, nên Pixel Agents tự theo dõi các phiên của thư mục này.

## bo-cuc-phong-ban.json

Lưới 26 x 19 ô. Mỗi bàn gồm một bàn `DESK_FRONT`, một máy `PC_FRONT_OFF` và một ghế `CUSHIONED_BENCH`, ghép đúng như bố cục mặc định của Pixel Agents.

| Khu | Vị trí | Số bàn | Mã ghế |
|---|---|---|---|
| Chiến lược | Trên, trái | 2 | `ghe-leader`, `ghe-nghien-cuu` |
| CEO | Trên, giữa | 1 | `ghe-ceo` |
| Sáng tạo | Trên, phải | 2 | `ghe-content`, `ghe-media` |
| Kênh | Giữa, trái | 2 | `ghe-social`, `ghe-seeding` |
| Quảng cáo | Giữa, phải | 3 | `ghe-facebook-ads`, `ghe-tiktok-ads`, `ghe-google-ads` |
| Kinh doanh | Dưới, trái | 2 | `ghe-sale-cskh`, `ghe-san-pham-dao-tao` |
| Vận hành | Dưới, giữa | 2 | `ghe-so-lieu`, `ghe-tech` |

Góc dưới bên phải là góc nghỉ, không thuộc khu nào và không có ghế.

Ba điều phải biết:

- **Mã ghế chỉ là nhãn.** Pixel Agents 1.6.0 không xếp chỗ theo tên vai. Agent con đứng cạnh nhân vật của CEO, không ngồi vào ghế. Mã ghế đặt sẵn theo tên vai để một bản vá sau này dùng.
- **Ghế CEO cố ý không thuộc khu nào.** Phiên chưa được gán khu sẽ ưu tiên ghế không thuộc khu, nên phiên đầu tiên hiện ra sẽ ngồi bàn CEO mà không cần cài đặt gì thêm. Khi bật **Watch All Sessions**, phiên vào trước là phiên được ghế này, kể cả phiên của thư mục khác.
- **Nạp bố cục là thay bố cục đang dùng** của Pixel Agents trên cả máy, lưu ở `%USERPROFILE%\.pixel-agents\layout.json`. Giữ file JSON này để nạp lại khi cần.

Kiểm tĩnh đã làm: JSON đọc được; đủ và đúng kiểu các trường `version`, `cols`, `rows`, `layoutRevision`, `tiles`, `tileColors`, `furniture`, `areas`, `areaTiles`; ba mảng theo ô dài đúng 494 phần tử; mọi mã đồ vật có trong danh mục đi kèm bản 1.6.0; không đồ vật nào đè nhau hay nằm ngoài sàn; 14 ghế đều quay vào bàn, đều có máy trong tầm, đều đi tới được. Chưa kiểm: hình hiển thị thật, chữ tiếng Việt của tên khu, cách nhân vật đi lại.

Màu nền, mã đồ vật và cách ghép bàn, máy, ghế lấy theo bố cục mặc định của Pixel Agents (giấy phép MIT).

## Chủ tự mở địa chỉ có mã

Dùng khi agent không đọc được nhật ký máy chủ.

1. Mở File Explorer, dán `%USERPROFILE%\.pixel-agents` vào thanh địa chỉ, nhấn Enter.
2. Mở file `standalone-token` bằng Notepad, chép dòng mã trong đó.
3. Trong ngăn Browser, gõ `http://localhost:3100/?token=` rồi dán mã ngay sau dấu bằng, nhấn Enter. Cổng khác 3100 thì dùng đúng số cổng đang thấy trên thanh địa chỉ.

Mã này cho phép đổi cài đặt và bố cục văn phòng. Không gửi mã cho người khác, không dán vào chat.

## Khi không chạy, phần thêm

Các cách dưới đây suy ra từ tài liệu và mã nguồn, chưa thử.

| Triệu chứng | Việc làm |
|---|---|
| App không chạy được lệnh `npx` dù `node --version` chạy tốt | Trong `launch.json`, đổi `runtimeExecutable` thành `npm` và `runtimeArgs` thành `["exec", "--yes", "--", "pixel-agents@1.6.0", "--port", "3100", "--no-terminal"]` |
| Nhật ký ghi máy chủ đã chạy nhưng ngăn Browser không kết nối được | Thêm `"url": "http://127.0.0.1:3100"` vào cấu hình và đổi `autoPort` thành `false` |
| Nhật ký ghi `Reusing existing standalone server` | Một văn phòng khác đang chạy trên máy. Dùng văn phòng đó, hoặc dừng nó trong menu **Dev servers** rồi chạy lại |
| Bấm **Import Layout** không mở hộp chọn file | Chủ chép địa chỉ đang mở trong ngăn Browser sang Chrome hoặc Edge, làm Import ở đó |
| Báo `Invalid layout file.` | File bị sửa hỏng. Chép lại từ thư mục này |
| Tên khu hiện thành ô vuông hoặc mất dấu | Phông của Pixel Agents có đủ chữ tiếng Việt theo file phông, nhưng chưa thử trên màn hình. Báo lại cho đội phát triển |
| Nhân vật của CEO ngồi nhầm bàn khác | Một phiên khác đã ngồi bàn CEO trước. Đóng nhân vật đó, hoặc tắt **Watch All Sessions** |

Tài liệu đầy đủ, có nguồn từng điều: `docs/04-van-phong-truc-quan.md` trong kho của gói.
